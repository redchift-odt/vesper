"""Procedural sound effects, ambiences and music for Les Friches. No samples: everything is synthesised.

Usage (needs numpy, scipy and ffmpeg; Godot itself does not need any of them):
  python sounds.py                    render everything into outputs/VesperGodot/friches/sfx
  python sounds.py beast_roar mus_    render the names starting with these prefixes
  python sounds.py --check [names]    decode the files and print measured levels
  python sounds.py --sheet DIR [names]  spectrogram contact sheets to look at (--first 1: one variant each)

File names: name-1.ogg, name-2.ogg... are random variants; name.tag-1.ogg is the version for one
beast (species key) or one hero (class key). `mus_`, `amb_` and `loop_` files are loops, computed on a
circle: the last sample leads into the first, and the file holds exactly one turn.
Seeds derive from the file names, so a rendering is reproducible.
"""
import os
for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
	os.environ.setdefault(_k, "1")
import functools, math, subprocess, sys, time, zlib
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
from scipy import fft, ndimage, signal

SR = 44100
TAU = 2.0 * np.pi
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "VesperGodot", "friches", "sfx"))


# ================================================================ signals

def N(d):
	return max(1, int(round(d * SR)))


def tt(n):
	return np.arange(n) / SR


def curve(points, n, log=False):
	"""Piecewise curve through (seconds, value) points."""
	t, v = zip(*points)
	if log:
		return np.exp(np.interp(tt(n), t, np.log(np.maximum(v, 1e-6))))
	return np.interp(tt(n), t, v)


def perc(n, tau, attack=0.001):
	"""Rounded attack, exponential decay."""
	t = tt(n)
	return (1.0 - np.exp(-t / max(attack / 3.0, 1e-5))) * np.exp(-t / tau)


def hump(n, start, peak, end, power=1.0):
	"""Smooth bump: 0 at start, 1 at peak, 0 at end (seconds)."""
	t = tt(n)
	up = np.clip((t - start) / max(peak - start, 1e-4), 0, 1)
	down = np.clip((end - t) / max(end - peak, 1e-4), 0, 1)
	return (np.sin(up * np.pi / 2) ** 2 * np.sin(down * np.pi / 2) ** 2) ** power


def pk(x, g=1.0):
	p = np.max(np.abs(x)) if len(x) else 0.0
	return x * (g / p) if p > 0 else x


def rms1(x):
	return x / max(np.sqrt(np.mean(x * x)), 1e-9)


def fast(n):
	"""Length for the FFT: loops of whole seconds stay exact (circular), the rest is padded for speed."""
	return n if n % SR == 0 else fft.next_fast_len(max(n, 64), real=True)


def noise(r, n, lo=20.0, hi=20000.0, tilt=0.0, soft=0.35):
	"""Unit-RMS circular noise: band lo..hi with soft edges (octaves), tilt in dB per octave."""
	m = fast(n)
	spec = fft.rfft(r.standard_normal(m))
	lf = np.log2(np.maximum(np.fft.rfftfreq(m, 1.0 / SR), 0.5))
	k = 4.0 / soft
	g = 1.0 / (1.0 + np.exp(np.clip(-(lf - math.log2(lo)) * k, -60, 60)))
	g = g / (1.0 + np.exp(np.clip(-(math.log2(hi) - lf) * k, -60, 60)))
	g = g * 10.0 ** (tilt * (lf - 10.0) / 20.0)
	return rms1(fft.irfft(spec * g, m))[:n]


def wander(r, n, rate):
	"""Slow random curve (unit standard deviation, circular), nothing faster than `rate` Hz."""
	k = max(2, int(rate * n / SR) + 1)
	m = min(max(32, k * 16), n)               # drawn on a coarse grid, then interpolated
	k = min(k, m // 2)
	spec = np.zeros(m // 2 + 1, complex)
	spec[1:k + 1] = (r.standard_normal(k) + 1j * r.standard_normal(k)) / np.sqrt(np.arange(1, k + 1))
	x = np.fft.irfft(spec, m)
	x = np.concatenate([x, x[:1]]) / max(x.std(), 1e-12)
	return np.interp(np.arange(n) * (m / n), np.arange(m + 1), x)


def sos(x, kind, f, order=2):
	f = np.minimum(np.asarray(f, float), SR * 0.47)
	return signal.sosfilt(signal.butter(order, f, kind, fs=SR, output="sos"), x, axis=0)


def lp(x, f, order=2):
	return sos(x, "lowpass", f, order)


def hp(x, f, order=2):
	return sos(x, "highpass", f, order)


def bp(x, lo, hi, order=2):
	return sos(x, "bandpass", (lo, hi), order)


def eq(x, f, db, q=1.0):
	"""Peaking equaliser."""
	a = 10.0 ** (db / 40.0)
	w = TAU * f / SR
	al = math.sin(w) / (2.0 * q)
	b = [1 + al * a, -2 * math.cos(w), 1 - al * a]
	c = [1 + al / a, -2 * math.cos(w), 1 - al / a]
	return signal.lfilter(b, c, x, axis=0)


def morph(x, gain, nfft=1260, circular=False):
	"""Time-varying filter: gain(t, f) is evaluated on every frame of a short-time Fourier transform.
	nfft in 420, 840, 1260, 2100, 4200 keeps loops of whole seconds exactly periodic."""
	hop = nfft // 4
	n = len(x)
	win = np.sqrt(signal.get_window("hann", nfft))
	m = int(math.ceil((n + 2 * nfft) / hop)) * hop + nfft
	idx = np.arange(m) - nfft
	if circular:
		y = x[idx % n]
	else:
		y = np.zeros(m)
		y[nfft:nfft + n] = x
	frames = np.lib.stride_tricks.sliding_window_view(y, nfft)[::hop]
	t = (np.arange(len(frames)) * hop - nfft / 2) / SR
	if circular:
		t = t % (n / SR)
	f = np.fft.rfftfreq(nfft, 1.0 / SR)
	g = gain(t[:, None], f[None, :])
	parts = np.fft.irfft(np.fft.rfft(frames * win, axis=1) * g, nfft, axis=1) * win
	out = np.zeros(m + nfft)
	for k in range(4):
		seg = parts[k::4].reshape(-1)
		out[k * hop:k * hop + len(seg)] += seg
	return out[nfft:nfft + n] * 0.5


def band_gain(t, f, points, q=1.2):
	"""Moving band for morph(): points = [(seconds, centre Hz)], q = width in octaves."""
	ts, fs = zip(*points)
	c = np.interp(t, ts, np.log2(fs))
	return np.exp(-0.5 * ((np.log2(np.maximum(f, 10.0)) - c) / (q * 0.5)) ** 2)


def whoosh(r, dur, points, amp, q=1.4, lo=60, hi=14000, nfft=840):
	"""Air rushing past: noise through a moving band, amplitude flutter."""
	n = N(dur)
	k = r.uniform(0.84, 1.19)               # no two gestures are alike
	points = [(t, f * k * r.uniform(0.93, 1.07)) for t, f in points]
	x = noise(r, n, lo, hi, -2.0)
	y = morph(x, lambda t, f: band_gain(t, f, points, q), nfft)
	return pk(rms1(y) * amp * (1.0 + 0.22 * wander(r, n, 28)))


def sweep(n, f0, f1, tau):
	return f1 + (f0 - f1) * np.exp(-tt(n) / tau)


def tone(freq, n=None, phase=0.0):
	p = freq * tt(n) if np.isscalar(freq) else np.cumsum(freq) / SR
	return np.sin(((p + phase) % 1.0).astype(np.float32) * np.float32(TAU)).astype(float)


def saw(freq, phase=0.0):
	"""Band-limited saw (polyBLEP) for a frequency curve."""
	dt = np.maximum(freq, 1.0) / SR
	p = (phase + np.cumsum(dt)) % 1.0
	y = 2.0 * p - 1.0
	a = np.where(p < dt, p / dt, 0.0)
	y -= np.where(p < dt, a + a - a * a - 1.0, 0.0)
	b = np.where(p > 1.0 - dt, (p - 1.0) / dt, 0.0)
	y -= np.where(p > 1.0 - dt, b * b + b + b + 1.0, 0.0)
	return y


def drive(x, g=2.0, asym=0.0):
	"""Soft saturation, oversampled twice."""
	up = signal.resample_poly(x, 2, 1, axis=0) * g
	y = np.tanh(up + asym) - math.tanh(asym)
	return signal.resample_poly(y, 1, 2, axis=0)[:len(x)] / math.tanh(g)


def thump(f0, f1, dur, tau_f=0.03, tau=0.12, attack=0.002, h2=0.15, dirt=0.3):
	"""Pitch-dropping body with earth in it: footfalls, impacts, drums. No bare sine wave."""
	n = N(dur)
	r = np.random.default_rng(zlib.crc32(repr((f0, f1, dur, tau_f, tau)).encode()))
	f = sweep(n, f0, f1, tau_f) * (1 + 0.035 * wander(r, n, 22))
	x = (tone(f) + h2 * tone(f * 2.03) + 0.5 * h2 * tone(f * 1.58, phase=0.3)) * (1 + 0.25 * wander(r, n, 30))
	low = noise(r, n, max(28, f1 * 0.6), max(150, f0 * 1.8), -3)
	return (x + dirt * low * np.exp(-tt(n) / (tau * 1.5))) * perc(n, tau, attack) * close(n, 0.35)


def close(n, part=0.2, longest=0.4):
	"""Fade the end of a layer so that nothing is ever cut short."""
	k = max(8, min(int(n * part), N(longest)))
	w = np.ones(n)
	w[-min(k, n):] = np.cos(np.linspace(0, np.pi / 2, min(k, n))) ** 2
	return w


def warp(r, x, depth=0.03, rate=0.8):
	"""Bend the pitch slowly, as metal does under a changing load."""
	n = len(x)
	at = np.cumsum(1.0 + depth * wander(r, n, rate))
	return np.interp(at * (n - 1) / at[-1], np.arange(n), x)


def burst(r, dur, tau, lo, hi, attack=0.0008, tilt=0.0):
	n = N(dur)
	return pk(noise(r, n, lo, hi, tilt) * perc(n, tau, attack))


def modal(dur, freqs, amps, taus):
	"""Struck object: decaying partials."""
	n = N(dur)
	out = np.zeros(n)
	for f, a, tau in zip(freqs, amps, taus):
		if f > SR * 0.45:
			continue
		m = min(n, N(tau * 8))
		t = tt(m)
		out[:m] += a * np.sin(TAU * f * t) * np.exp(-t / tau)
	return out * close(n, 0.3)


def plate(r, dur, base, count=14, tau=0.3, bright=0.5, spread=1.0):
	"""Random inharmonic metal or stone body; high partials die first."""
	ratio = np.sort(1.0 + np.cumsum(r.uniform(0.18, 0.75, count)) * spread)
	ratio[0] = 1.0
	f = base * ratio * r.uniform(0.985, 1.015, count)
	a = r.uniform(0.4, 1.0, count) * ratio ** (-(1.0 - bright) * 1.6)
	return modal(dur, f, a, tau * r.uniform(0.6, 1.3, count) / ratio ** 0.7)


def ring(x, freqs, amps, taus):
	"""Resonator bank driven by a signal (creaks, bodies)."""
	out = np.zeros(len(x))
	for f, a, tau in zip(freqs, amps, taus):
		if f > SR * 0.45:
			continue
		p = math.exp(-1.0 / (tau * SR))
		w = TAU * f / SR
		out += signal.lfilter([a * math.sin(w)], [1.0, -2.0 * p * math.cos(w), p * p], x)
	return out


def bubble(r, f, dur=None, rise=0.6):
	"""Minnaert bubble: short sine whose pitch rises as it reaches the surface."""
	tau = min(0.05, 9.0 / f) * r.uniform(0.7, 1.5)
	n = N(dur or tau * 6)
	t = tt(n)
	return np.sin(TAU * np.cumsum(f * (1.0 + rise * t / (tau * 6))) / SR) * perc(n, tau, 0.0025)


# ================================================================ mixing

def stereo(x, pan=0.0):
	"""Equal-power pan, -1 left .. 1 right."""
	if x.ndim == 2:
		return x
	a = (pan + 1.0) * np.pi / 4.0
	return np.stack([x * math.cos(a), x * math.sin(a)], 1) * math.sqrt(2.0)


class Mix:
	"""Mono or stereo canvas on which layers are laid at a time, a gain and a pan."""

	def __init__(self, dur, ch=1):
		self.x = np.zeros((N(dur), 2) if ch == 2 else N(dur))

	def add(self, y, at=0.0, g=1.0, pan=0.0):
		if self.x.ndim == 2:
			y = stereo(y, pan)
		elif y.ndim == 2:
			y = y.mean(1)
		i = int(round(at * SR))
		if i < 0:
			y = y[-i:]
			i = 0
		m = min(len(y), len(self.x) - i)
		if m > 0:
			w = min(m, 220)                 # five milliseconds: no layer ends on a step
			self.x[i:i + m - w] += y[:m - w] * g
			k = np.linspace(1, 0, w)
			self.x[i + m - w:i + m] += y[m - w:m] * g * (k if y.ndim == 1 else k[:, None])
		return self


def scatter(r, mix, make, times, gains, spread=0.0, bank=20):
	"""Lay many small grains, taken from a bank of `bank` different ones."""
	grains = [make() for _ in range(min(bank, max(1, len(times))))]
	for t, g in zip(times, gains):
		mix.add(grains[int(r.integers(len(grains)))], t, g, r.uniform(-spread, spread))
	return mix


def rustle(r, dur, env, density=500, lo=2200, hi=9500, size=(0.001, 0.006), hiss=0.12, ch=1, spread=0.6):
	"""Leaves, grass, gravel: a swarm of tiny dry contacts following an envelope (array)."""
	n = N(dur)
	env = np.maximum(env, 0)
	p = env / max(env.sum(), 1e-9)
	count = max(1, int(density * dur * max(env.mean(), 0.02)))
	at = np.sort(r.choice(n, count, p=p)) / SR
	g = r.pareto(2.6, count) * 0.25 + 0.12

	def grain():
		f = lo * (hi / lo) ** r.random()
		tau = r.uniform(*size)
		return burst(r, tau * 5, tau, f * 0.7, min(f * 1.5, 18000), 0.0004)
	m = scatter(r, Mix(dur, ch), grain, at, np.minimum(g, 1.4) * (0.35 + 0.65 * env[(at * SR).astype(int)] / max(env.max(), 1e-9)), spread, 28)
	h = noise(r, n, lo, hi, -2) * env * hiss
	return m.add(h).x


def debris(r, dur, count, t0, t1, lo=350, hi=2600, gain=0.5, ch=1, wood=False):
	"""Falling stones or splinters: knocks that bounce."""
	m = Mix(dur, ch)
	for _ in range(count):
		t = t0 + (t1 - t0) * r.random() ** 1.7
		f = lo * (hi / lo) ** r.random()
		g = gain * r.uniform(0.25, 1.0) * (1.0 - 0.6 * (t - t0) / max(t1 - t0, 1e-3)) * (lo / f) ** 0.25
		k = 3 if wood else 5
		hit = modal(0.09, f * np.sort(r.uniform(1.0, 4.6, k)), r.uniform(0.3, 1.0, k), r.uniform(0.003, 0.012 if not wood else 0.02, k))
		hit = pk(pk(hit) + 0.5 * burst(r, 0.09, 0.003, f, min(f * 6, 15000)))
		gap = r.uniform(0.05, 0.14)
		pan = r.uniform(-0.8, 0.8)
		for _b in range(int(r.integers(1, 5))):
			m.add(hit, t, g, pan)
			t += gap
			gap *= r.uniform(0.5, 0.7)
			g *= r.uniform(0.3, 0.55)
	return m.x


def make_ir(seed, t60, onset=0.01, early=(), pre=0.0, length=None, smear=0.004):
	"""Stereo impulse response. t60: seconds for bands below 200, 500, 1k, 2k, 4k, 8k, 20k Hz.
	early: (delay s, gain, lowpass Hz, pan) reflections."""
	r = np.random.default_rng(seed)
	n = N(length or max(t60) * 1.1)
	edges = [30, 200, 500, 1000, 2000, 4000, 8000, 18000]
	t = tt(n)
	out = np.zeros((n, 2))
	for c in range(2):
		for lo, hi, d in zip(edges, edges[1:], t60):
			out[:, c] += noise(r, n, lo, hi, 0, 0.2) * np.exp(-6.91 * t / d) * math.sqrt((hi - lo) / 18000.0)
	out *= (1.0 - np.exp(-t / onset))[:, None]
	out /= np.sqrt((out ** 2).sum(0).mean())
	for d, g, cut, pan in early:
		k = N(smear * 5)
		tap = hp(lp(r.standard_normal(k) * perc(k, smear, smear), cut), 90)
		tap = stereo(tap / np.sqrt((tap ** 2).sum()), pan)
		i = N(d)
		out[i:i + k] += tap[:max(0, n - i)] * g
	if pre:
		out = np.concatenate([np.zeros((N(pre), 2)), out])
	return out / np.sqrt((out ** 2).sum(0).mean())


@functools.lru_cache(None)
def ir(kind):
	if kind == "street":        # facades eight to forty metres away, open sky above
		return make_ir(1, (0.7, 0.9, 1.0, 0.9, 0.7, 0.45, 0.25), 0.03,
			((0.021, 0.5, 5000, -0.6), (0.034, 0.42, 4200, 0.7), (0.058, 0.4, 3600, 0.2), (0.083, 0.34, 3000, -0.8),
			(0.127, 0.3, 2500, 0.8), (0.19, 0.22, 2000, -0.3), (0.262, 0.14, 1600, 0.4)))
	if kind == "forest":        # foliage scatters early and eats the highs
		return make_ir(2, (0.5, 0.7, 0.9, 0.8, 0.5, 0.3, 0.16), 0.045)
	if kind == "valley":        # far, dark, with two slow echoes off the hills
		return make_ir(3, (1.8, 2.4, 2.3, 1.7, 1.0, 0.5, 0.25), 0.12,
			((0.29, 0.34, 1500, -0.7), (0.45, 0.28, 1100, 0.7), (0.7, 0.16, 800, -0.2)), 0.02, None, 0.06)
	if kind == "hollow":        # concrete shells and stairwells
		return make_ir(4, (2.8, 3.2, 2.9, 2.2, 1.4, 0.7, 0.3), 0.02, (), 0.015)
	if kind == "room":
		return make_ir(5, (0.25, 0.32, 0.34, 0.3, 0.26, 0.2, 0.12), 0.004)
	if kind == "hall":          # music: warm and long
		return make_ir(6, (3.0, 3.6, 3.4, 2.9, 2.1, 1.2, 0.6), 0.03, (), 0.028)
	if kind == "chamber":       # music: intimate
		return make_ir(7, (1.4, 1.7, 1.7, 1.5, 1.2, 0.8, 0.4), 0.012, (), 0.014)
	if kind == "stage":         # music: drums
		return make_ir(8, (1.5, 1.9, 1.8, 1.5, 1.1, 0.6, 0.3), 0.008, ((0.017, 0.4, 5000, -0.5), (0.029, 0.35, 4000, 0.6)), 0.006)
	raise KeyError(kind)


def space(x, kind, wet, tail=None, ch=None):
	"""Dry signal plus reverberation, lengthened by the tail. ch=1 keeps it mono."""
	h = ir(kind)
	if tail:
		k = N(tail)
		h = h[:k] * np.linspace(1, 0, min(k, len(h)))[:, None] ** 0.5
	ch = ch or (2 if x.ndim == 2 else 1)
	n = len(x) + len(h) - 1
	if ch == 1:
		x = x if x.ndim == 1 else x.mean(1)
		out = signal.fftconvolve(x, h[:, 0]) * wet
		out[:len(x)] += x
		return out
	s = stereo(x)
	out = np.stack([signal.fftconvolve(s[:, 0], h[:, 0]), signal.fftconvolve(s[:, 1], h[:, 1])], 1)[:n] * wet
	out[:len(x)] += s
	return out


# ================================================================ levels

def kweight(x):
	"""K-weighting of ITU-R BS.1770 at 44.1 kHz."""
	for f, g, q in ((1681.97, 3.99984, 0.70717), (38.1355, None, 0.50033)):
		k = math.tan(math.pi * f / SR)
		a0 = 1.0 + k / q + k * k
		a = [1.0, 2.0 * (k * k - 1.0) / a0, (1.0 - k / q + k * k) / a0]
		if g is None:
			b = [1.0, -2.0, 1.0]
		else:
			vh = 10.0 ** (g / 20.0)
			vb = vh ** 0.4996667741545416
			b = [(vh + vb * k / q + k * k) / a0, 2.0 * (k * k - vh) / a0, (vh - vb * k / q + k * k) / a0]
		x = signal.lfilter(b, a, x, axis=0)
	return x


def power(x):
	p = kweight(x) ** 2
	return p.sum(1) if p.ndim == 2 else p * 2.0      # a mono file reaches both ears


def loudness(x, window=0.2):
	"""Loudest `window` seconds, in LUFS."""
	p = power(x)
	w = min(N(window), len(p))
	c = np.concatenate([[0.0], np.cumsum(p)])
	best = np.max(c[w:] - c[:-w]) / N(window)
	return -0.691 + 10.0 * math.log10(max(best, 1e-12))


def integrated(x):
	"""Gated programme loudness (LUFS), for loops and music."""
	p = power(x)
	w, h = N(0.4), N(0.1)
	c = np.concatenate([[0.0], np.cumsum(p)])
	i = np.arange(0, max(1, len(p) - w), h)
	b = (c[np.minimum(i + w, len(p))] - c[i]) / w
	b = b[b > 10 ** ((-70 + 0.691) / 10)]
	if len(b) == 0:
		return -99.0
	b = b[b > b.mean() * 0.1]
	return -0.691 + 10.0 * math.log10(b.mean())


def quiet_joint(x):
	"""Turn a background loop so that it closes at its calmest moment (music keeps its bar lines)."""
	e = (x ** 2).reshape(len(x), -1).sum(1)
	e = ndimage.uniform_filter1d(e, N(0.06), mode="wrap") + 0.3 * ndimage.uniform_filter1d(e, N(0.004), mode="wrap")
	return np.roll(x, -int(e.argmin()), axis=0)


def limiter(x, ceiling):
	"""Look-ahead limiter: transparent below the ceiling."""
	a = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
	if a.max() <= ceiling:
		return x
	k = N(0.004) | 1
	g = np.minimum(1.0, ceiling / np.maximum(ndimage.maximum_filter1d(a, k), 1e-9))
	w = signal.get_window("hann", k)
	g = np.minimum(ndimage.convolve1d(g, w / w.sum(), mode="nearest"), 1.0)
	return x * (g if x.ndim == 1 else g[:, None])


def finish(x, loud, ceiling_db=-1.6, loop=False, passage=False):
	"""Remove rumble, bring to the target loudness, tame peaks, close the ends."""
	if loop:
		n = len(x)                          # circular high-pass: no rumble, no offset, seam untouched
		f = np.fft.rfftfreq(n, 1.0 / SR).reshape((-1,) + (1,) * (x.ndim - 1))
		x = fft.irfft(fft.rfft(x, axis=0) * (f / 32.0) ** 4 / (1 + (f / 32.0) ** 4), n, axis=0)
		x = x * 10.0 ** ((loud - integrated(np.concatenate([x, x])[:max(len(x), N(5))])) / 20.0)
		k = N(0.004) + 1
		y = limiter(np.concatenate([x[-k:], x, x[:k]]), 10.0 ** (ceiling_db / 20.0))[k:-k]
		return y
	x = hp(x, 24.0)
	a = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
	alive = np.nonzero(a > a.max() * 10 ** (-58 / 20.0))[0]
	x = x[:min(len(x), alive[-1] + N(0.03))]
	x = x * 10.0 ** ((loud - (integrated(x) if passage else loudness(x))) / 20.0)
	x = limiter(x, 10.0 ** (ceiling_db / 20.0))
	k = min(len(x) // 4, N(3.0 if passage else 0.05))
	f = np.ones(len(x))
	f[-k:] = np.cos(np.linspace(0, np.pi / 2, k)) ** 2
	f[:16] = np.linspace(0, 1, 16)
	return x * (f if x.ndim == 1 else f[:, None])


# ================================================================ registry

RECIPES = {}


def sound(name, variants=1, loud=-20.0, loop=False, q=4, passage=False):
	"""loud: LUFS, of the loudest fifth of a second, or of the whole for loops and passages of music."""
	def deco(fn):
		RECIPES[name] = dict(fn=fn, variants=variants, loud=loud, loop=loop, q=q, passage=passage)
		return fn
	return deco


def everything():
	"""The other notebooks add their recipes when they are imported."""
	import sounds_music, sounds_nature, sounds_places, sounds_beasts, sounds_gestures, sounds_company


def seed(name):
	return np.random.default_rng(zlib.crc32(name.encode()))


def file_list(prefixes=()):
	out = []
	for name, d in RECIPES.items():
		if not prefixes or any(name.startswith(p) for p in prefixes):
			out += [(name, v) for v in range(1, d["variants"] + 1)]
	return out


# ================================================================ player: moving

@sound("step_grass", 6, -21)
def _(r, v):
	d = 0.34
	n = N(d)
	toe = r.uniform(0.085, 0.12)
	env = hump(n, 0, 0.018, 0.10) + r.uniform(0.5, 0.8) * hump(n, toe - 0.02, toe + 0.025, toe + 0.15)
	m = Mix(d)
	m.add(thump(r.uniform(105, 135), r.uniform(58, 70), 0.2, 0.02, 0.028, 0.004), 0, 0.34)
	m.add(burst(r, 0.12, 0.022, 140, 700, 0.004), 0.002, 0.45)
	m.add(burst(r, 0.1, 0.018, 160, 900, 0.004), toe, 0.22)
	m.add(pk(rustle(r, d, env, 1500, 1500, 8500, (0.001, 0.005), 0.16)), 0, 0.62)
	m.add(pk(noise(r, n, 700, 3800, -3) * env ** 1.4), 0, 0.2)
	if r.random() < 0.4:            # a dry twig gives way
		m.add(debris(r, 0.1, 2, 0, 0.03, 900, 2600, 0.5, wood=True), r.uniform(0.02, 0.09), 0.5)
	return m.x


@sound("step_stone", 6, -21)
def _(r, v):
	d = 0.36
	toe = r.uniform(0.075, 0.11)
	m = Mix(d)

	def tap(g, dark):
		f = r.uniform(165, 230)
		x = modal(0.12, f * np.array([1, 2.3, 4.1, 7.2, 12.5, 19]), np.array([1, .7, .5, .32, .2, .1]) * [1, 1, 1, dark, dark, dark], (0.016, 0.011, 0.008, 0.005, 0.003, 0.002))
		return pk(pk(x) + 0.45 * burst(r, 0.12, 0.006, 300, 5200) + 0.5 * thump(130, 62, 0.12, 0.012, 0.022)) * g
	m.add(tap(1.0, 1.0), 0)
	m.add(tap(r.uniform(0.3, 0.5), 0.5), toe)
	n = N(d)
	env = hump(n, 0.004, 0.03, 0.09) * 0.7 + hump(n, toe - 0.03, toe + 0.01, toe + 0.09)
	m.add(pk(rustle(r, d, env, 700, 2000, 9000, (0.0006, 0.003), 0.1)), 0, 0.34)
	return space(m.x, "room", 0.16, 0.25)


def splash(r, d, size=1.0, drops=26, ch=1):
	"""Water: impact slap, collapsing cavity, bubbles, falling drops."""
	n = N(d)
	m = Mix(d, ch)
	body = noise(r, n, 220, 9000, -2.5) * perc(n, 0.075 * size, 0.008 * size)
	body = morph(body, lambda t, f: band_gain(t, f, [(0, 2600), (0.06 * size, 1500), (0.3 * size, 700), (d, 500)], 2.6), 840)
	m.add(pk(body), 0, 0.9)
	m.add(thump(190 / size, 85 / size, d, 0.05 * size, 0.07 * size, 0.006), 0.004, 0.45)
	tail = hump(n, 0.02, 0.10 * size, d, 1.6)
	m.add(pk(noise(r, n, 1800, 9500, -2) * tail * (1 + 0.5 * wander(r, n, 30))), 0, 0.16)
	for _i in range(drops):
		t = 0.03 + (d - 0.12) * r.random() ** 1.5
		f = 380 * (2800 / 380) ** r.random() / size ** 0.4
		m.add(bubble(r, f), t, r.uniform(0.05, 0.26) * (1 - 0.6 * t / d), r.uniform(-0.7, 0.7))
	for _i in range(drops):
		t = 0.08 + (d - 0.12) * r.random()
		m.add(burst(r, 0.02, 0.0025, 2500, 9000), t, r.uniform(0.02, 0.1), r.uniform(-0.9, 0.9))
	return m.x


@sound("step_water", 5, -21)
def _(r, v):
	a = splash(r, 0.5, r.uniform(0.6, 0.8), 14)
	return Mix(0.62).add(a, 0, 1.0).add(pk(splash(r, 0.4, 0.5, 9)), r.uniform(0.1, 0.15), 0.35).x


def cloth(r, d, env, lo=250, hi=3800):
	n = N(d)
	return pk(noise(r, n, lo, hi, -4) * env * (1.0 + 0.55 * np.maximum(wander(r, n, 45), -1.4)))


def breath(r, d, env, tract=0.17, open_=0.5):
	"""Human air: noise through vocal-tract resonances, no voiced tone."""
	n = N(d)
	fs = [(2 * k - 1) * 343 / (4 * tract) for k in range(1, 6)]
	x = noise(r, n, 180, 9000, -3)
	return pk(morph(x, lambda t, f: 0.03 + sum(1.0 / (1 + ((f - c * (0.85 + 0.5 * open_)) / (90 + 0.09 * c)) ** 2) / (1 + 0.45 * k) for k, c in enumerate(fs)), 840) * env)


@sound("jump", 4, -24)
def _(r, v):
	d = 0.42
	n = N(d)
	m = Mix(d)
	m.add(burst(r, 0.1, 0.016, 200, 2600, 0.003), 0, 0.5)
	m.add(thump(120, 60, 0.15, 0.015, 0.03), 0, 0.5)
	m.add(cloth(r, d, hump(n, 0.0, 0.06, 0.26)), 0, 0.55)
	m.add(breath(r, d, hump(n, 0.01, 0.05, 0.2), 0.17, r.uniform(0.3, 0.7)), 0, 0.3)
	m.add(whoosh(r, d, [(0, 350), (0.15, 900), (d, 420)], hump(n, 0.03, 0.14, d)), 0, 0.2)
	return m.x


@sound("land", 4, -18)
def _(r, v):
	d = 0.55
	n = N(d)
	m = Mix(d)
	m.add(drive(thump(130, 44, 0.4, 0.03, 0.07, 0.002), 1.6), 0, 0.9)
	m.add(drive(thump(150, 58, 0.3, 0.02, 0.04, 0.002), 1.6), r.uniform(0.018, 0.04), 0.5)
	m.add(burst(r, 0.25, 0.035, 160, 2400, 0.002, -2), 0, 0.6)
	m.add(pk(rustle(r, d, perc(n, 0.09, 0.004), 1400, 1500, 8000)), 0.004, 0.42)
	m.add(cloth(r, d, hump(n, 0.0, 0.05, 0.3)), 0.01, 0.3)
	return m.x


@sound("dash", 4, -19)
def _(r, v):
	d = 0.55
	n = N(d)
	m = Mix(d, 2)
	for side in (-1, 1):
		c = r.uniform(0.9, 1.15)
		m.add(whoosh(r, d, [(0, 420 * c), (0.09, 1500 * c), (0.28, 620 * c), (d, 300)], hump(n, 0, 0.085, 0.42, 1.3), 1.6), 0, 0.75, side * 0.75)
	m.add(cloth(r, d, hump(n, 0.0, 0.05, 0.24)), 0, 0.5)
	m.add(burst(r, 0.12, 0.02, 180, 1600, 0.003), 0, 0.45)
	m.add(thump(110, 52, 0.2, 0.02, 0.04), 0, 0.5)
	return m.x


@sound("slide", 3, -20)
def _(r, v):
	d = 1.05
	n = N(d)
	env = hump(n, 0.0, 0.05, d, 0.9) * (0.75 + 0.25 * np.abs(wander(r, n, 12)))
	m = Mix(d, 2)
	m.add(rustle(r, d, env, 1700, 900, 7500, (0.001, 0.006), 0.2, 2), 0, 0.7)
	grind = morph(noise(r, n, 120, 5000, -4), lambda t, f: band_gain(t, f, [(0, 1100), (d, 420)], 2.2))
	m.add(pk(grind * env * (1 + 0.4 * wander(r, n, 60))), 0, 0.55)
	m.add(cloth(r, d, env), 0, 0.3)
	m.add(thump(120, 55, 0.25, 0.02, 0.05), 0, 0.5)
	return m.x


@sound("climb", 6, -23)
def _(r, v):
	d = 0.42
	n = N(d)
	m = Mix(d)
	env = hump(n, 0, 0.03, 0.14) + 0.6 * hump(n, 0.1, 0.17, 0.36)
	m.add(pk(rustle(r, d, env, 1100, 1300, 7500, (0.0015, 0.008), 0.18)), 0, 0.65)
	m.add(burst(r, 0.12, 0.02, 160, 1300, 0.004), 0, 0.5)
	m.add(cloth(r, d, hump(n, 0.05, 0.16, 0.38)), 0, 0.35)
	pulses = np.zeros(n)                # the stems strain
	t = 0.05
	while t < 0.3:
		pulses[N(t)] = r.uniform(0.4, 1)
		t += 1.0 / r.uniform(55, 120)
	m.add(pk(ring(pulses, [310, 640, 1150], [1, .7, .4], [0.006, 0.004, 0.003]) * hump(n, 0.04, 0.14, 0.32)), 0, 0.22)
	return m.x


def metal_click(r, base=1500, tau=0.012, body=0.4):
	x = plate(r, 0.09, base * r.uniform(0.86, 1.16), 9, tau, 0.8)
	return pk(pk(x) + 0.7 * burst(r, 0.09, 0.0022, 1500, 12000) + body * thump(420, 190, 0.09, 0.006, 0.012))


@sound("grapple_fire", 3, -17)
def _(r, v):
	d = 0.75
	n = N(d)
	m = Mix(d, 2)
	m.add(drive(thump(260, 70, 0.25, 0.018, 0.045, 0.001), 2.2), 0, 0.8)
	m.add(burst(r, 0.3, 0.05, 700, 9000, 0.001, -2), 0, 0.6)
	m.add(metal_click(r, 1300), 0, 0.5)
	reel = np.zeros(n)                  # cable leaving the drum: accelerating ratchet
	t, k = 0.03, 0
	while t < d - 0.08:
		reel[N(t)] = r.uniform(0.6, 1.0)
		t += 1.0 / (70 + 150 * min(1, t / 0.25)) * r.uniform(0.93, 1.07)
	m.add(pk(ring(reel, [980, 2150, 3700, 5400], [1, .8, .5, .3], [0.004, 0.003, 0.002, 0.0015]) * hump(n, 0.02, 0.18, d - 0.06)), 0, 0.3, 0.2)
	m.add(whoosh(r, d, [(0, 900), (0.2, 2600), (d, 1200)], hump(n, 0.01, 0.14, d - 0.05)), 0, 0.4, -0.2)
	return space(m.x, "street", 0.12, 0.5)


@sound("grapple_hit", 3, -17)
def _(r, v):
	d = 0.9
	n = N(d)
	m = Mix(d)
	m.add(pk(plate(r, 0.7, r.uniform(420, 520), 16, 0.09, 0.6)), 0, 0.5)
	m.add(burst(r, 0.12, 0.012, 500, 9000), 0, 0.7)
	m.add(drive(thump(210, 80, 0.2, 0.015, 0.04), 2), 0, 0.7)
	f = 74 * (1 + 0.5 * np.exp(-tt(n) / 0.05)) * (1 + 0.012 * np.sin(TAU * 6.5 * tt(n)))
	cable = lp(saw(f) * perc(n, 0.16, 0.01), 1300) + 0.4 * bp(saw(f * 2.01) * perc(n, 0.1, 0.01), 900, 2600)
	m.add(pk(cable), 0.03, 0.3)         # the line snaps taut
	m.add(debris(r, 0.7, 7, 0.02, 0.4, 700, 3200, 0.35), 0)
	return space(m.x, "street", 0.2, 0.6)


@sound("glide", 3, -20)
def _(r, v):
	d = 1.1
	n = N(d)
	m = Mix(d, 2)
	m.add(drive(thump(170, 62, 0.35, 0.03, 0.06, 0.004), 1.8), 0.03, 0.75)      # canvas fills
	m.add(burst(r, 0.16, 0.022, 260, 5200, 0.002, -3), 0.03, 0.8)
	for i in range(5):
		m.add(burst(r, 0.12, 0.014, 300, 3000, 0.003, -3), 0.09 + i * r.uniform(0.045, 0.07), 0.4 * 0.7 ** i, r.uniform(-0.6, 0.6))
	for side in (-0.8, 0.8):
		m.add(whoosh(r, d, [(0, 500), (0.15, 1000), (d, 520)], hump(n, 0, 0.14, d, 0.8)), 0, 0.4, side)
	return m.x


# ================================================================ player: weapons

def creak(r, d, rate, res, tau=0.01, wob=0.12, amps=None):
	"""Stick-slip friction exciting a few resonances: wood, hinges, girders."""
	n = N(d)
	rt = curve(rate, n, True) * np.exp(wob * wander(r, n, 9))
	ph = np.cumsum(rt) / SR
	hits = np.nonzero(np.diff(np.floor(ph), prepend=0) > 0)[0]
	x = np.zeros(n)
	x[hits] = r.uniform(0.35, 1.0, len(hits))
	x = x + 0.012 * noise(r, n, 400, 6000) * (0.5 + 0.5 * np.sin(TAU * ph))
	a = amps or [1.0 / (1 + 0.5 * i) for i in range(len(res))]
	taus = [tau / (1 + 0.35 * i) for i in range(len(res))]
	return pk(warp(r, ring(x, res, a, taus), 0.03, 3.0) * hump(n, 0, d * 0.3, d, 0.7))


@sound("dry_fire", 3, -25)
def _(r, v):
	m = Mix(0.2)
	m.add(metal_click(r, 1450, 0.009), 0, 1.0)
	m.add(metal_click(r, 800, 0.008, 0.8), 0.028, 0.4)
	return space(m.x, "room", 0.1, 0.15)


def gunshot(r, d, crack=1.0, body=70, body_tau=0.06, blast=(110, 6000), tau=0.04, sub=0.7, push=2.4, air=0.5):
	"""Dry muzzle report: shock front, blast of gas, chest thump."""
	n = N(d)
	m = Mix(d)
	k = N(0.0011)
	front = np.concatenate([np.linspace(0, 1, 4), np.linspace(1, -0.85, k), np.linspace(-0.85, 0, k // 2)])
	m.add(hp(np.concatenate([front, np.zeros(N(0.02))]), 300, 1), 0, crack)
	m.add(burst(r, 0.05, 0.0045, 2200, 15000, 0.0003), 0.0004, 0.75 * crack)
	bl = noise(r, n, blast[0], blast[1], -2.5) * (0.75 * np.exp(-tt(n) / tau) + 0.25 * np.exp(-tt(n) / (tau * 3.5)))
	bl = morph(bl, lambda t, f: 1.0 / (1 + (f / (700 + blast[1] * np.exp(-np.maximum(t, 0) / (tau * 1.6)))) ** 2), 420)
	m.add(pk(bl), 0.0005, 0.95)
	m.add(thump(body * 3.6, body, d, 0.012, body_tau, 0.0008, 0.3), 0, sub)
	m.add(pk(noise(r, n, 900, 9000, -3) * perc(n, tau * 5, 0.01)), 0.002, 0.07 * air)
	return pk(drive(m.x, push, 0.12))


def report(x, street, valley, tail=1.6, extra=None):
	"""Place a dry report in the ruined streets: facade slaps, then the valley answering."""
	m = Mix(len(x) / SR + tail, 2)
	m.add(stereo(x) * 1.0)
	hs, hv = ir("street"), ir("valley")
	for h, g, cut in ((hs, street, 6500), (hv, valley, 2600)):
		s = lp(x, cut)
		wet = np.stack([signal.fftconvolve(s, h[:, 0]), signal.fftconvolve(s, h[:, 1])], 1)
		m.add(wet, 0, g)
	if extra is not None:
		m.add(extra)
	k = N(tail * 0.5)
	m.x[-k:] *= (np.cos(np.linspace(0, np.pi / 2, k)) ** 2)[:, None]
	return m.x


@sound("shot_shotgun", 4, -12)
def _(r, v):
	x = gunshot(r, 0.5, 0.9, r.uniform(56, 62), 0.085, (80, 5200), 0.055, 1.0, 3.0)
	return report(x, 0.34, 0.26, 1.5)         # the pump has its own sound, when the hand moves it


@sound("shot_carbine", 6, -17)
def _(r, v):
	x = gunshot(r, 0.2, 0.9, r.uniform(98, 112), 0.026, (180, 8000), 0.016, 0.7, 2.2, 0.3)
	n = N(0.09)
	zap = np.sign(np.sin(TAU * np.cumsum(sweep(n, 2600, 700, 0.016)) / SR)) * noise(r, n, 1500, 9000) * perc(n, 0.014)
	e = Mix(0.3, 2)
	e.add(pk(hp(zap, 1200)), 0.001, 0.12, r.uniform(-0.3, 0.3))        # static discharge in the breech
	e.add(metal_click(r, 2100, 0.007, 0.2), 0.034, 0.09, 0.3)
	return report(x, 0.17, 0.07, 0.7, e.x)


@sound("shot_rifle", 4, -11.5)
def _(r, v):
	x = gunshot(r, 0.45, 1.25, r.uniform(64, 72), 0.075, (90, 9000), 0.04, 0.95, 3.0)
	e = Mix(1.3, 2)
	brass = modal(0.3, np.array([3150, 4820, 7300, 9900]) * r.uniform(0.95, 1.06), [1, .7, .5, .3], [0.05, 0.035, 0.02, 0.012])
	t = r.uniform(0.7, 0.8)             # brass thrown by the bolt, which has its own sound
	for i in range(3):
		e.add(pk(brass), t, 0.035 * 0.6 ** i, 0.6)
		t += r.uniform(0.05, 0.15)
	return report(x, 0.36, 0.5, 2.4, e.x)


@sound("shot_revolver", 4, -13)
def _(r, v):
	x = gunshot(r, 0.35, 1.1, r.uniform(80, 90), 0.05, (120, 8000), 0.03, 0.85, 2.7)
	e = Mix(0.4, 2)
	e.add(metal_click(r, 1300, 0.018, 0.6), 0.15, 0.1, 0.1)
	return report(x, 0.32, 0.24, 1.5, e.x)


@sound("shot_bow", 5, -17)
def _(r, v):
	d = 0.8
	n = N(d)
	m = Mix(d, 2)
	f = r.uniform(118, 138)
	st = pluck(r, f, 0.4, 0.16, 0.75, 0.42) + 0.5 * pluck(r, f * 1.51, 0.4, 0.1, 0.6, 0.3)
	m.add(pk(st), 0, 0.55)
	m.add(pk(drive(thump(300, 105, 0.2, 0.012, 0.03, 0.0008), 2)), 0, 0.6)
	m.add(pk(modal(0.15, [430, 910, 1480, 2350, 3600], [1, .8, .6, .4, .2], [0.016, 0.011, 0.008, 0.005, 0.003])), 0.002, 0.55)
	m.add(burst(r, 0.06, 0.005, 1500, 11000), 0, 0.45)
	m.add(whoosh(r, d, [(0, 1900), (0.12, 3600), (0.5, 1500), (d, 900)], perc(n, 0.12, 0.03) , 1.3), 0.006, 0.38, 0.1)
	m.add(pk(rustle(r, 0.3, perc(N(0.3), 0.05, 0.004), 700, 2500, 9000)), 0.02, 0.14, -0.3)
	return space(m.x, "street", 0.1, 0.6)


@sound("shot_cannon", 3, -12.5)
def _(r, v):
	d = 1.0
	n = N(d)
	m = Mix(d)
	m.add(gunshot(r, 0.5, 0.45, 52, 0.11, (70, 2600), 0.07, 1.1, 2.4), 0, 1.0)
	f = r.uniform(128, 142)             # the tube sings: hollow launch
	tube = ring(noise(r, n, 80, 2200) * perc(n, 0.03, 0.002), [f, f * 2.02, f * 3.05, f * 4.1], [1, .6, .35, .2], [0.055, 0.04, 0.025, 0.02])
	m.add(pk(tube), 0, 0.7)
	hiss = morph(noise(r, n, 700, 12000, -1), lambda t, fr: band_gain(t, fr, [(0, 5200), (0.3, 3200), (d, 1500)], 1.8))
	m.add(pk(hiss * perc(n, 0.28, 0.04) * (1 + 0.5 * wander(r, n, 45))), 0.02, 0.3)
	x = drive(m.x, 1.4)
	return report(x, 0.3, 0.3, 1.8)


def ice_burst(r, d, count, lo=1700, hi=7500, tau=0.05, late=0.5, ch=2):
	"""Cracking ice and breaking glass: many small inharmonic bodies."""
	m = Mix(d, ch)
	for i in range(count):
		t = 0.0 if i < count // 4 else late * d * r.random() ** 1.8
		f = lo * (hi / lo) ** r.random()
		k = 5
		x = modal(min(d, tau * 9), f * np.cumprod(np.r_[1.0, r.uniform(1.12, 1.6, k - 1)]), r.uniform(0.3, 1, k), tau * r.uniform(0.25, 1.4) * (lo / f) ** 0.4 * r.uniform(0.5, 1.2, k))
		x = pk(x) + 0.6 * burst(r, len(x) / SR, 0.0015, 2500, 15000)
		m.add(pk(x), t, r.uniform(0.15, 1.0) * (1 - 0.6 * t / d), r.uniform(-0.8, 0.8))
	return pk(m.x)


@sound("shot_frost", 5, -15.5)
def _(r, v):
	x = gunshot(r, 0.35, 0.6, r.uniform(84, 96), 0.045, (200, 9000), 0.028, 0.8, 1.9)
	n = N(0.35)
	air = morph(noise(r, n, 900, 13000), lambda t, f: band_gain(t, f, [(0, 6500), (0.12, 3000), (0.35, 1500)], 1.6))
	x = x + 0.35 * pk(air * perc(n, 0.06, 0.002))
	e = Mix(0.7, 2)
	e.add(ice_burst(r, 0.6, 16, 2100, 8000, 0.035), 0.004, 0.2)
	return report(x, 0.24, 0.14, 1.2, e.x)


@sound("hit_flesh", 6, -19)
def _(r, v):
	d = 0.3
	n = N(d)
	m = Mix(d)
	m.add(drive(thump(r.uniform(170, 220), 68, 0.2, 0.014, 0.032, 0.001), 2), 0, 0.8)
	m.add(burst(r, 0.12, 0.014, 260, 2400, 0.0008, -2), 0, 0.8)
	m.add(burst(r, 0.04, 0.004, 1500, 8000, 0.0006), 0, 0.3)
	wet = morph(noise(r, n, 300, 6000, -3), lambda t, f: band_gain(t, f, [(0, 1900), (0.05, 900), (0.16, 1400)], 1.1), 420)
	m.add(pk(wet * hump(n, 0.004, 0.03, 0.17) * (1 + 0.8 * wander(r, n, 70))), 0, 0.35)
	for _i in range(3):
		m.add(bubble(r, r.uniform(420, 1100)), r.uniform(0.01, 0.08), 0.14)
	return m.x


@sound("hit_weak", 5, -16)
def _(r, v):
	d = 0.55
	m = Mix(d)
	m.add(drive(thump(250, 74, 0.25, 0.014, 0.045, 0.0008), 2.4), 0, 0.85)
	m.add(burst(r, 0.15, 0.012, 350, 7000, 0.0005, -1), 0, 0.85)
	m.add(pk(modal(0.2, np.array([520, 1130, 1720, 2680, 4100]) * r.uniform(0.94, 1.06), [1, .9, .7, .5, .3], [0.018, 0.014, 0.01, 0.007, 0.004])), 0.001, 0.75)
	m.add(debris(r, 0.4, 5, 0.012, 0.16, 900, 3400, 0.4, wood=True), 0)
	n = N(0.4)                          # the wound bursts: sap and air
	jet = morph(noise(r, n, 500, 11000, -2), lambda t, f: band_gain(t, f, [(0, 3600), (0.1, 2100), (0.4, 1100)], 1.3), 420)
	m.add(pk(jet * perc(n, 0.07, 0.006)), 0.008, 0.36)
	return space(m.x, "street", 0.06, 0.3)


@sound("hit_hard", 6, -18)
def _(r, v):
	d = 0.5
	m = Mix(d)
	base = r.uniform(640, 1050)
	m.add(pk(plate(r, 0.4, base, 13, 0.03, 0.75)), 0, 0.7)
	m.add(burst(r, 0.06, 0.004, 1500, 13000, 0.0004), 0, 0.85)
	m.add(thump(260, 105, 0.12, 0.01, 0.02), 0, 0.5)
	m.add(debris(r, 0.45, 6, 0.01, 0.2, 1100, 4200, 0.35), 0)
	if v % 3 == 0:                       # a splinter whirls away
		n = N(0.32)
		w = sweep(n, r.uniform(2700, 3300), 1300, 0.13) * (1 + 0.03 * np.sin(TAU * 38 * tt(n)))
		m.add(pk((tone(w) * 0.5 + 0.5 * tone(w * 1.98) * 0.4) * (0.6 + 0.4 * noise(r, n, 5, 120)) * hump(n, 0.01, 0.05, 0.3)), 0.012, 0.13)
	return space(m.x, "street", 0.1, 0.35)


def boom(r, d, size=1.0, ch=2):
	"""Dry explosion or giant impact."""
	n = N(d)
	m = Mix(d, ch)
	m.add(drive(thump(120 / size, 30, d, 0.05 * size, 0.24 * size, 0.0015, 0.3), 2.6), 0, 1.0)
	x = noise(r, n, 35, 9000, -4) * (0.7 * perc(n, 0.09 * size, 0.0008) + 0.35 * perc(n, 0.38 * size, 0.02))
	x = morph(x, lambda t, f: 1.0 / (1 + (f / (260 + 6500 * np.exp(-np.maximum(t, 0) / (0.09 * size)))) ** 2), 840)
	m.add(pk(drive(pk(x) * (1 + 0.35 * wander(r, n, 18)), 2.4)), 0, 0.95)
	m.add(burst(r, 0.06, 0.006, 1500, 14000, 0.0003), 0, 0.6)
	return m.x


@sound("explosion", 3, -10)
def _(r, v):
	d = 1.9
	m = Mix(d, 2)
	m.add(boom(r, 1.4, 1.0))
	m.add(debris(r, d, 34, 0.15, 1.5, 300, 2600, 0.24, 2))
	m.add(pk(rustle(r, d, hump(N(d), 0.05, 0.3, d, 1.3), 900, 700, 6000, ch=2)), 0, 0.12)
	return report_wide(m.x, 0.3, 0.55, 2.2)


def report_wide(x, street, valley, tail):
	"""Same acoustics as report() for a stereo or mono source; mono in, mono out."""
	mono = x if x.ndim == 1 else x.mean(1)
	m = Mix(len(x) / SR + tail, x.ndim)
	m.add(x)
	for h, g, cut in ((ir("street"), street, 6000), (ir("valley"), valley, 2400)):
		s = lp(mono, cut)
		if x.ndim == 1:
			m.add(signal.fftconvolve(s, h[:, 0]), 0, g)
		else:
			m.add(np.stack([signal.fftconvolve(s, h[:, 0]), signal.fftconvolve(s, h[:, 1])], 1), 0, g)
	k = N(tail * 0.6)
	w = np.cos(np.linspace(0, np.pi / 2, k)) ** 2
	m.x[-k:] *= w if x.ndim == 1 else w[:, None]
	return m.x


@sound("melee", 4, -18)
def _(r, v):
	d = 0.5
	n = N(d)
	m = Mix(d, 2)
	m.add(whoosh(r, d, [(0, 380), (0.09, 1300), (0.2, 700), (d, 300)], hump(n, 0, 0.08, 0.24, 1.3)), 0, 0.55, r.uniform(-0.4, 0.4))
	m.add(drive(thump(190, 70, 0.25, 0.02, 0.05, 0.001), 2.2), 0.085, 0.85)
	m.add(burst(r, 0.12, 0.016, 220, 3000, 0.001, -2), 0.085, 0.7)
	m.add(pk(modal(0.2, [310, 720, 1380, 2250], [1, .7, .5, .25], [0.02, 0.013, 0.008, 0.005])), 0.085, 0.4)
	m.add(cloth(r, 0.3, hump(N(0.3), 0, 0.06, 0.28)), 0, 0.3)
	return m.x


@sound("parry", 4, -15)
def _(r, v):
	d = 1.3
	m = Mix(d, 2)
	base = r.uniform(560, 660)
	m.add(pk(plate(r, d, base, 18, 0.34, 0.7, 0.9)), 0, 0.42, -0.25)
	m.add(pk(plate(r, d, base * 1.37, 16, 0.24, 0.75, 0.9)), 0.002, 0.34, 0.3)
	m.add(burst(r, 0.08, 0.006, 1300, 14000, 0.0003), 0, 0.85)
	m.add(drive(thump(280, 82, 0.25, 0.014, 0.045, 0.0008), 2.2), 0, 0.75)
	sp = scatter(r, Mix(0.5, 2), lambda: burst(r, 0.012, 0.0018, 4000, 14000), 0.45 * r.random(26) ** 2, r.uniform(0.1, 0.5, 26), 0.9)
	m.add(sp.x, 0.004, 0.25)            # sparks
	return space(m.x, "street", 0.16, 0.8)


@sound("hurt", 5, -16)
def _(r, v):
	d = 0.6
	n = N(d)
	m = Mix(d, 2)
	m.add(drive(thump(150, 50, 0.4, 0.024, 0.075, 0.0012), 2.4), 0, 0.95)
	m.add(burst(r, 0.2, 0.024, 150, 2200, 0.001, -3), 0, 0.75)
	m.add(cloth(r, 0.35, perc(N(0.35), 0.06, 0.003)), 0, 0.4)
	m.add(breath(r, 0.45, hump(N(0.45), 0, 0.05, 0.36, 1.2), 0.165, r.uniform(0.4, 0.8)), 0.035, 0.42)     # winded
	return m.x


@sound("faint", 1, -19)
def _(r, v):
	d = 5.0
	n = N(d)
	m = Mix(d, 2)
	for i, t in enumerate((0.05, 1.0, 2.1, 3.4)):       # slowing heart
		for k, g in ((0, 1.0), (0.26, 0.65)):
			m.add(drive(thump(76, 40, 0.5, 0.03, 0.09, 0.008), 1.5), t + k, g * 0.75 * 0.86 ** i)
	m.add(breath(r, 1.6, hump(N(1.6), 0, 0.3, 1.5), 0.17, 0.5), 0.15, 0.2)
	for k, f in enumerate((146.8, 220.0, 349.2)):
		dn = f * curve([(0, 1.0), (1.2, 0.995), (d, 0.89)], n)
		m.add(pk((tone(dn) + 0.3 * tone(dn * 1.004) + 0.18 * tone(dn * 2)) * hump(n, 0, 0.8, d)), 0, 0.16, (k - 1) * 0.6)
	m.add(pk(lp(noise(r, n, 40, 900, -5), 500) * hump(n, 0, 1.0, d)), 0, 0.2)
	return space(m.x, "hall", 0.4, 2.0)


@sound("potion", 3, -22)
def _(r, v):
	d = 1.3
	m = Mix(d, 2)
	m.add(pk(modal(0.12, [560, 1190, 2050], [1, .5, .3], [0.012, 0.008, 0.005]) + 0.6 * burst(r, 0.12, 0.012, 500, 5000)), 0, 0.6)     # cork
	for i in range(3):
		t = 0.2 + i * r.uniform(0.2, 0.23)
		f = r.uniform(300, 380) * (1 - 0.06 * i)
		m.add(bubble(r, f, 0.14, 1.3), t, 0.5)
		m.add(bubble(r, f * 1.9, 0.09, 1.0), t + 0.035, 0.25)
		m.add(burst(r, 0.12, 0.03, 250, 1400, 0.012), t, 0.16)
	m.add(breath(r, 0.5, hump(N(0.5), 0, 0.15, 0.48), 0.17, 0.4), 0.85, 0.16)
	m.add(pk(modal(0.2, [2350, 3900, 6100], [1, .6, .3], [0.03, 0.02, 0.012])), 0.8, 0.09)
	return space(m.x, "room", 0.12, 0.2)


# ================================================================ techniques, one set per hero

def low_swell(r, d, f=55, peak=0.4):
	n = N(d)
	x = lp(saw(np.full(n, f * 1.0)) + saw(np.full(n, f * 1.007), 0.4) + saw(np.full(n, f * 2.003), 0.7) * 0.5, 420)
	return pk((x + 0.4 * noise(r, n, 40, 500, -4)) * hump(n, 0, peak * d, d))


def arcs(r, d, env, density=60):
	"""Electric arcs: irregular bursts of dirty mains hum and hissing sparks."""
	n = N(d)
	gate = (wander(r, n, density) > 0.35).astype(float)
	gate = ndimage.uniform_filter1d(gate, N(0.0015))
	f = 100 * np.exp(0.2 * wander(r, n, 14))
	x = np.tanh(3 * saw(f)) * 0.5 + noise(r, n, 1800, 14000) * 0.7
	return pk(hp(x * gate * env, 260) * close(n, 0.4))


def flames(r, d, env):
	n = N(d)
	x = noise(r, n, 45, 7000, -4.5) * (1 + 0.6 * wander(r, n, 13)) * env
	x = pk(x) + 0.3 * pk(noise(r, n, 1500, 9000, -2) * env * (1 + 0.8 * wander(r, n, 34)))
	c = scatter(r, Mix(d), lambda: burst(r, 0.02, 0.002, 1200, 9000), d * r.random(int(26 * d)), r.pareto(2.5, int(26 * d)) * 0.12, 0)
	return pk(x + c.x * 0.8)


def growth(r, d, env):
	"""Living wood shooting out: creaks, tearing soil, leaves."""
	n = N(d)
	m = Mix(d, 2)
	for i in range(5):
		m.add(creak(r, d * 0.8, [(0, r.uniform(26, 50)), (d * 0.8, r.uniform(80, 170))], np.array([210, 480, 870, 1500]) * r.uniform(0.75, 1.4), 0.009), r.uniform(0, d * 0.18), 0.26, r.uniform(-0.8, 0.8))
	m.add(pk(rustle(r, d, env, 1300, 1200, 8000, ch=2)), 0, 0.42)
	m.add(pk(noise(r, n, 60, 800, -4) * env * (1 + 0.6 * wander(r, n, 24))), 0, 0.5)
	return m.x


def ability(key, slot, r):
	if (key, slot) == ("rook", "a"):            # shockwave
		m = Mix(1.1, 2).add(boom(r, 0.9, 0.7), 0.03, 0.9)
		for s in (-0.8, 0.8):
			m.add(whoosh(r, 0.9, [(0, 300), (0.12, 1100), (0.9, 180)], hump(N(0.9), 0, 0.1, 0.85), 2.0), 0, 0.6, s)
		return report_wide(m.x, 0.25, 0.2, 1.0)
	if (key, slot) == ("rook", "e"):            # iron skin: plates closing
		m = Mix(1.5, 2).add(low_swell(r, 1.3, 58, 0.3), 0, 0.5)
		for i in range(5):
			m.add(pk(metal_click(r, r.uniform(300, 520), 0.03, 1.2)), 0.02 + i * 0.075, 0.45 + 0.1 * i, (-1) ** i * 0.5)
		m.add(pk(plate(r, 1.2, 196, 14, 0.4, 0.35)), 0.38, 0.5)
		return space(m.x, "street", 0.12, 0.6)
	if (key, slot) == ("wisp", "a"):            # chain lightning
		n = N(0.8)
		m = Mix(0.9, 2).add(burst(r, 0.1, 0.008, 900, 15000, 0.0003), 0, 0.9)
		m.add(gunshot(r, 0.3, 0.8, 90, 0.05, (200, 9000), 0.03, 0.8), 0, 0.5)
		for i in range(4):
			m.add(arcs(r, 0.8, perc(n, 0.16, 0.002), 80), i * r.uniform(0.05, 0.08), 0.55 * 0.8 ** i, r.uniform(-0.8, 0.8))
		return report_wide(m.x, 0.28, 0.2, 1.0)
	if (key, slot) == ("wisp", "e"):            # siphon: drawn inwards
		n = N(1.2)
		p = r.uniform(0.68, 0.9)
		rise = curve([(0, 0), (p, 1), (p + 0.1, 0.25), (1.2, 0)], n) ** r.uniform(1.2, 2.2)
		m = Mix(1.3, 2)
		for s in (-0.7, 0.7):
			m.add(whoosh(r, 1.2, [(0, 420), (0.9, 2600), (1.2, 1100)], rise, 1.0), 0, 0.55, s)
			m.add(arcs(r, 1.2, rise, 50), 0, 0.2, -s)
		m.add(low_swell(r, 1.2, 73.4, 0.7), 0, 0.45)
		m.add(thump(150, 60, 0.3, 0.03, 0.07), 0.88, 0.5)
		return space(m.x, "street", 0.15, 0.6)
	if (key, slot) == ("vicar", "a"):           # smite: a struck bell, far below the city
		m = Mix(3.2, 2).add(church(r, 146.8, 3.1), 0, 0.6).add(burst(r, 0.2, 0.02, 600, 9000), 0, 0.4)
		m.add(whoosh(r, 0.7, [(0, 900), (0.3, 3000), (0.7, 1400)], hump(N(0.7), 0, 0.1, 0.65)), 0, 0.3)
		return space(m.x, "hollow", 0.18, 1.6)
	if (key, slot) == ("vicar", "e"):           # renew: breath and low voices
		m = Mix(2.0, 2)
		for f, p in ((146.8, -0.5), (220.0, 0.4), (293.7, 0.0)):
			m.add(choir(r, f, 1.7, 0.35, 0.5, "a"), 0, 0.3, p)
		m.add(church(r, 293.7, 1.6), 0.1, 0.16)
		m.add(whoosh(r, 1.4, [(0, 500), (0.5, 1500), (1.4, 700)], hump(N(1.4), 0, 0.4, 1.4)), 0, 0.2)
		return space(m.x, "hall", 0.25, 1.6)
	if (key, slot) == ("briar", "a"):           # brambles burst out of the ground
		n = N(1.2)
		m = Mix(1.3, 2).add(growth(r, 1.2, perc(n, 0.4, 0.05)), 0, 0.9).add(drive(thump(130, 48, 0.4, 0.03, 0.09), 2), 0, 0.7)
		return space(m.x, "street", 0.08, 0.4)
	if (key, slot) == ("briar", "e"):           # graft: sap rising, leaves unfolding
		n = N(1.4)
		m = Mix(1.6, 2).add(pk(rustle(r, 1.4, hump(n, 0, 0.5, 1.4), 700, 1800, 8500, ch=2)), 0, 0.35)
		for i in range(12):
			m.add(bubble(r, r.uniform(260, 700)), 0.05 + 0.08 * i + r.uniform(0, 0.03), 0.3, r.uniform(-0.6, 0.6))
		for i, f in enumerate((293.7, 440.0, 587.3)):
			m.add(kalimba(r, f, 1.2), 0.08 + i * 0.13, 0.32, (i - 1) * 0.5)
		return space(m.x, "forest", 0.25, 0.8)
	if (key, slot) == ("cinder", "a"):          # firebomb thrown: match, whoosh, flutter
		n = N(1.0)
		m = Mix(1.1, 2).add(flames(r, 1.0, hump(n, 0, 0.12, 1.0)), 0, 0.7)
		m.add(whoosh(r, 0.7, [(0, 400), (0.15, 1300), (0.7, 500)], hump(N(0.7), 0, 0.14, 0.65)), 0, 0.6, 0.2)
		m.add(burst(r, 0.25, 0.05, 2200, 11000, 0.01), 0, 0.4)
		return space(m.x, "street", 0.12, 0.5)
	if (key, slot) == ("cinder", "e"):          # backdraft: rocket jump
		n = N(1.3)
		m = Mix(1.4, 2).add(boom(r, 0.9, 0.8), 0, 0.8).add(flames(r, 1.3, perc(n, 0.35, 0.02)), 0, 0.7)
		m.add(whoosh(r, 1.1, [(0, 260), (0.25, 1500), (1.1, 500)], hump(N(1.1), 0, 0.2, 1.05), 1.8), 0, 0.5)
		return report_wide(m.x, 0.22, 0.25, 1.2)
	if (key, slot) == ("rime", "a"):            # ice shelf spreading
		n = N(1.4)
		m = Mix(1.5, 2).add(ice_burst(r, 1.3, 60, 1100, 6500, 0.05, 0.75), 0, 0.5)
		m.add(pk(noise(r, n, 60, 700, -4) * hump(n, 0, 0.2, 1.3) * (1 + 0.7 * wander(r, n, 30))), 0, 0.6)
		for _i in range(7):
			m.add(creak(r, 0.3, [(0, 180), (0.3, 420)], [700, 1500, 2600], 0.006), r.uniform(0, 0.9), 0.25, r.uniform(-0.8, 0.8))
		m.add(drive(thump(160, 52, 0.4, 0.02, 0.08), 2), 0, 0.6)
		return space(m.x, "street", 0.14, 0.7)
	n = N(1.1)                                  # rime e: blades on ice
	m = Mix(1.2, 2)
	carve = morph(noise(r, n, 500, 13000), lambda t, f: band_gain(t, f, [(0, 2200), (0.25, 5200), (0.55, 2600), (0.8, 4800), (1.1, 2400)], 0.9), 840)
	m.add(pk(carve * hump(n, 0, 0.2, 1.1) * (1 + 0.35 * wander(r, n, 50))), 0, 0.6, 0.2)
	m.add(ice_burst(r, 0.9, 16, 2400, 8500, 0.03, 0.8), 0, 0.2)
	m.add(whoosh(r, 1.0, [(0, 400), (0.2, 1100), (1.0, 450)], hump(N(1.0), 0, 0.15, 1.0)), 0, 0.5, -0.2)
	return space(m.x, "street", 0.14, 0.6)


def ultimate(key, r):
	d = 2.6
	n = N(d)
	m = Mix(d + 0.4, 2)
	pre = 0.32
	m.add(whoosh(r, 0.5, [(0, 250), (0.33, 2200), (0.5, 900)], curve([(0, 0), (0.32, 1), (0.42, 0)], N(0.5)) ** 2, 1.8), 0, 0.5)
	m.add(low_swell(r, d, 36.7 * 2, 0.2), 0, 0.4)
	m.add(boom(r, 1.8, 1.15), pre, 0.75)
	if key == "rook":
		m.add(pk(plate(r, 2.0, 110, 18, 0.7, 0.35)), pre, 0.45)
		m.add(debris(r, 1.8, 26, 0.1, 1.3, 260, 2000, 0.3, 2), pre)
	elif key == "wisp":
		for i in range(5):
			m.add(arcs(r, 1.7, perc(N(1.7), 0.5, 0.01), 70), pre + 0.07 * i, 0.4, (i - 2) * 0.4)
	elif key == "vicar":
		m.add(church(r, 73.4, 2.2), pre, 0.55, -0.2).add(church(r, 146.8, 2.0), pre + 0.01, 0.4, 0.3)
		for f in (146.8, 220.0, 293.7):
			m.add(choir(r, f, 1.9, 0.12, 0.8, "a"), pre - 0.1, 0.22, r.uniform(-0.6, 0.6))
	elif key == "briar":
		m.add(growth(r, 2.0, hump(N(2.0), 0, 0.35, 2.0)), pre - 0.1, 0.9)
		for i, f in enumerate((220.0, 293.7, 440.0, 587.3)):
			m.add(harp(r, f, 1.6), pre + 0.08 * i, 0.22, (i - 1.5) * 0.4)
	elif key == "cinder":
		m.add(flames(r, 2.2, hump(N(2.2), 0, 0.3, 2.2)), pre - 0.1, 0.95)
	else:
		m.add(ice_burst(r, 2.0, 80, 900, 7000, 0.08, 0.8), pre, 0.45)
		m.add(pk(noise(r, N(2.2), 500, 9000, -2) * hump(N(2.2), 0, 0.4, 2.2) * (1 + 0.4 * wander(r, N(2.2), 6))), pre - 0.1, 0.3)
	return report_wide(m.x, 0.25, 0.45, 2.0)


for _key in ("rook", "wisp", "vicar", "briar", "cinder", "rime"):
	sound("ability_a." + _key, 2, -14.5)(lambda r, v, k=_key: ability(k, "a", r))
	sound("ability_e." + _key, 2, -16)(lambda r, v, k=_key: ability(k, "e", r))
	sound("ultimate." + _key, 1, -10.5)(lambda r, v, k=_key: ultimate(k, r))


# ================================================================ beasts

def beast_voice(r, d, f0, amp, tract, mouth, rough=0.6, breathy=0.5, sub=0.6, push=2.2, layers=(1.0,), top=5200):
	"""Large animal voice: unstable vocal folds (jitter, period doubling, flutter) and turbulent air
	through the resonances of a long throat. f0, amp, mouth: curves over seconds; tract in metres."""
	n = N(d)

	def redraw(pts, amount, lift=False):
		out = [pts[0]]
		for (t0, _v), (t, v), (t2, _w) in zip(pts, pts[1:], pts[2:]):
			t = min(max(t * math.exp(r.normal(0, 0.14)), out[-1][0] + 0.2 * (t - t0)), t + 0.6 * (t2 - t))
			out.append((t, v * math.exp(r.normal(0, amount)) if lift else min(1.0, v * math.exp(r.normal(0, amount)))))
		return out + [pts[-1]]
	f0, amp, mouth = redraw(f0, 0.07, True), redraw(amp, 0.16), redraw(mouth, 0.14)
	base = curve(f0, n, True)
	a = curve(amp, n)
	src = np.zeros(n)
	air = np.zeros(n)
	for k, ratio in enumerate(layers):
		f = base * ratio * np.exp(0.028 * rough * wander(r, n, 42) + 0.03 * wander(r, n, 3))
		ph = r.random()
		s = saw(f, ph) + sub * saw(f * 0.5, ph * 0.5) * (0.6 + 0.4 * wander(r, n, 5))
		s = s * np.clip(1.0 + 0.62 * rough * wander(r, n, 55), 0.05, 2.4)
		src += s / (1 + 0.45 * k)
		air += np.maximum(saw(f * 0.5, ph * 0.5), -0.4)
	turb = noise(r, n, 160, 10000, -2.5) * (0.65 + 0.45 * air / max(np.abs(air).max(), 1e-6))
	exc = rms1(signal.lfilter([1.0], [1.0, -0.82], src)) + breathy * turb
	slap = np.maximum(saw(base * 0.5, r.random()), 0) ** 3          # each opening of the folds tears the air
	rasp = pk(noise(r, n, 1100, 7500, -3) * (0.25 + slap) * (1 + 0.5 * wander(r, n, 60)) * a ** 1.5)
	fs = np.array([(2 * k - 1) * 343.0 / (4 * tract) for k in range(1, 9)])
	fs = fs[fs < 7000] * np.exp(r.normal(0, 0.03, len(fs[fs < 7000])))
	mt, mv = zip(*mouth)

	def gain(t, f):
		o = np.interp(t, mt, mv)
		g = 0.02 + 0.55 / (1 + (f / (fs[0] * 0.8)) ** 2)
		for k, c in enumerate(fs):
			c2 = c * ((0.7 + 0.8 * o) if k == 0 else (0.86 + 0.34 * o) if k == 1 else (0.96 + 0.08 * o))
			g = g + (1.0 - 0.055 * k) / (1 + ((f - c2) / (45 + 0.085 * c2)) ** 2)
		return g / (1 + (f / (450 + top * o ** 1.4)) ** 3)
	y = pk(morph(exc * (0.25 + 0.75 * a), gain, 1260)) + 0.2 * min(rough, 1.0) * rasp
	return pk(drive(y * (0.35 + 0.65 * a), push, 0.15) * a)


def roar(key, r, v):
	"""One roar per species, each with its own throat."""
	s = r.uniform(0.94, 1.06)
	if key == "broussard":              # colossal boar: snort, then a chesty bellow
		d = 2.7
		m = Mix(d + 0.3)
		m.add(beast_voice(r, 0.4, [(0, 70 * s), (0.4, 50 * s)], [(0, 0), (0.05, 1), (0.4, 0)], 0.42, [(0, 0.2), (0.4, 0.3)], 1.0, 1.4), 0, 0.45)
		m.add(beast_voice(r, d - 0.3, [(0, 62 * s), (0.4, 104 * s), (1.2, 92 * s), (2.4, 48 * s)], [(0, 0), (0.22, 0.85), (0.7, 1), (1.5, 0.75), (2.4, 0)], 0.46,
			[(0, 0.1), (0.45, 0.95), (1.5, 0.7), (2.4, 0.1)], 0.85, 0.55, 0.9, 2.8, (1.0, 1.49)), 0.3, 1.0)
	elif key == "verrelame":            # glass cat: rasping snarl, resonating shards
		d = 2.3
		x = beast_voice(r, d, [(0, 120 * s), (0.25, 235 * s), (0.9, 205 * s), (d, 95 * s)], [(0, 0), (0.12, 0.8), (0.5, 1), (1.3, 0.7), (d, 0)], 0.27,
			[(0, 0.2), (0.3, 1.0), (1.3, 0.75), (d, 0.15)], 1.0, 0.95, 0.75, 3.0, (1.0, 0.5), 7500)
		g = ring(x, r.uniform(1700, 6800, 12), r.uniform(0.3, 1, 12), r.uniform(0.03, 0.16, 12))
		m = Mix(d + 0.5).add(x, 0, 1.0).add(pk(g), 0.01, 0.2)
	elif key == "couronne":             # ancestral stag: a belling call that climbs, breaks and falls
		d = 3.3
		m = Mix(d + 0.3)
		m.add(beast_voice(r, d, [(0, 74 * s), (0.5, 118 * s), (1.1, 176 * s), (1.9, 160 * s), (d, 62 * s)], [(0, 0), (0.3, 0.6), (1.0, 1), (2.0, 0.85), (d, 0)], 0.58,
			[(0, 0.1), (0.9, 0.85), (2.0, 0.65), (d, 0.1)], 0.5, 0.4, 0.5, 2.0, (1.0, 1.007, 0.5)), 0, 1.0)
		n = N(1.9)
		f = curve([(0, 330 * s), (0.45, 690 * s), (1.1, 640 * s), (1.9, 300 * s)], n, True) * (1 + 0.012 * wander(r, n, 9))
		wh = (tone(f) + 0.45 * tone(f * 2) + 0.25 * tone(f * 3)) * hump(n, 0, 0.6, 1.9) * (1 + 0.35 * wander(r, n, 40))
		m.add(pk(wh + 0.5 * noise(r, n, 500, 3000, -3) * hump(n, 0, 0.6, 1.9)), 0.62, 0.2)
		m.add(creak(r, 2.4, [(0, 18), (1.2, 40), (2.4, 16)], [140, 310, 560, 990], 0.014), 0.4, 0.16)
	elif key == "vouivre":              # storm wyvern: tearing screech over a low rattle
		d = 2.2
		m = Mix(d + 0.4)
		m.add(beast_voice(r, d, [(0, 340 * s), (0.18, 760 * s), (0.8, 690 * s), (1.5, 520 * s), (d, 260 * s)], [(0, 0), (0.08, 0.9), (0.6, 1), (1.5, 0.6), (d, 0)], 0.16,
			[(0, 0.4), (0.2, 1.0), (d, 0.4)], 1.0, 1.1, 0.9, 3.0, (1.0, 1.31), 8500), 0, 0.85)
		m.add(beast_voice(r, d + 0.3, [(0, 58), (0.6, 84), (d, 46)], [(0, 0), (0.3, 0.8), (1.4, 0.7), (d + 0.3, 0)], 0.36, [(0, 0.3), (0.7, 0.6), (d, 0.2)], 1.0, 0.6, 0.8), 0, 0.6)
	else:                               # stone eater: subterranean, with clattering mandibles
		d = 2.9
		n = N(d)
		m = Mix(d + 0.3)
		m.add(beast_voice(r, d, [(0, 30 * s), (0.6, 47 * s), (1.6, 41 * s), (d, 24 * s)], [(0, 0), (0.35, 0.9), (1.2, 1), (2.0, 0.8), (d, 0)], 0.72,
			[(0, 0.2), (0.8, 0.85), (2.0, 0.6), (d, 0.1)], 0.8, 0.7, 0.7, 3.0, (1.0, 1.98), 3600), 0, 1.0)
		m.add(pk(rustle(r, d, hump(n, 0, 1.0, d), 800, 260, 2600, (0.003, 0.014), 0.25)), 0, 0.28)
		t = 0.15
		while t < d - 0.6:
			m.add(debris(r, 0.08, 2, 0, 0.02, 420, 1500, 0.9, wood=True), t, 0.28 * r.uniform(0.5, 1))
			t += r.uniform(0.045, 0.085) if r.random() < 0.8 else r.uniform(0.15, 0.4)
	return report_wide(m.x, 0.16, 0.34, 1.7)


def short_cry(key, r, d=0.75):
	"""Pain: the same throats, startled."""
	s = r.uniform(0.92, 1.08)
	spec = {
		"broussard": ((100, 190, 80), 0.42, 0.9, 0.6, (1.0, 1.49), 5000),
		"verrelame": ((260, 520, 210), 0.24, 1.0, 1.0, (1.0, 0.5), 7500),
		"couronne": ((150, 330, 130), 0.5, 0.6, 0.5, (1.0, 1.01), 4600),
		"vouivre": ((620, 1080, 480), 0.15, 1.0, 1.1, (1.0, 1.31), 8500),
		"mange_pierre": ((48, 88, 38), 0.65, 0.9, 0.8, (1.0, 1.98), 3800),
	}[key]
	(a, b, c), tract, rough, br, layers, top = spec
	x = beast_voice(r, d, [(0, a * s), (0.12, b * s), (d, c * s)], [(0, 0), (0.035, 1), (0.25, 0.75), (d, 0)], tract, [(0, 0.5), (0.1, 1), (d, 0.2)], rough, br, 0.7, 2.8, layers, top)
	m = Mix(d + 0.1).add(x, 0, 1.0)
	if key == "verrelame":
		m.add(pk(ring(x, r.uniform(1900, 6800, 8), np.ones(8), r.uniform(0.02, 0.1, 8))), 0, 0.18)
	if key == "mange_pierre":
		m.add(debris(r, 0.5, 6, 0, 0.3, 400, 1800, 0.4), 0)
	return report_wide(m.x, 0.14, 0.14, 0.8)


def death(key, r):
	"""A long groan that lets go, then the last breath. (The fall itself is beast_topple.)"""
	base = {"broussard": 96, "verrelame": 190, "couronne": 150, "vouivre": 520, "mange_pierre": 44}[key]
	tract = {"broussard": 0.46, "verrelame": 0.27, "couronne": 0.58, "vouivre": 0.18, "mange_pierre": 0.72}[key]
	layers = {"vouivre": (1.0, 0.5), "mange_pierre": (1.0, 1.98)}.get(key, (1.0, 1.005))
	d = 3.6
	m = Mix(d + 1.7)
	m.add(beast_voice(r, d, [(0, base * 0.9), (0.3, base * 1.25), (1.4, base * 0.95), (2.4, base * 0.7), (d, base * 0.42)],
		[(0, 0), (0.12, 1), (0.9, 0.8), (1.25, 0.45), (1.6, 0.7), (2.6, 0.4), (d, 0)], tract, [(0, 0.6), (0.3, 1), (1.6, 0.6), (d, 0.1)], 0.75, 0.6, 0.8, 2.2, layers, 6000), 0, 1.0)
	n = N(1.9)
	sigh = beast_voice(r, 1.9, [(0, base * 0.4), (1.9, base * 0.3)], [(0, 0), (0.4, 1), (1.9, 0)], tract, [(0, 0.5), (1.9, 0.15)], 1.0, 4.0, 0.3, 1.2, (1.0,), 3000)
	m.add(sigh, d - 0.2, 0.22)
	if key in ("verrelame",):
		m.add(ice_burst(r, 2.0, 40, 1500, 6500, 0.09, 0.9, 1), 1.6, 0.16)
	if key == "couronne":
		m.add(creak(r, 2.6, [(0, 30), (2.6, 9)], [120, 280, 520, 900], 0.018), 1.0, 0.2)
	return report_wide(m.x, 0.16, 0.36, 1.8)


for _key in ("broussard", "verrelame", "couronne", "vouivre", "mange_pierre"):
	sound("beast_roar." + _key, 3, -11, q=5)(lambda r, v, k=_key: roar(k, r, v))
	sound("beast_flinch." + _key, 3, -14)(lambda r, v, k=_key: short_cry(k, r))
	sound("beast_die." + _key, 1, -12.5, q=5)(lambda r, v, k=_key: death(k, r))


@sound("beast_step", 6, -15.5)
def _(r, v):
	d = 0.75
	n = N(d)
	m = Mix(d)
	m.add(drive(thump(r.uniform(82, 100), r.uniform(33, 39), 0.6, 0.035, 0.12, 0.004, 0.25), 2.2), 0, 1.0)
	m.add(pk(noise(r, n, 60, 900, -4) * perc(n, 0.07, 0.004)), 0, 0.7)
	m.add(pk(rustle(r, d, perc(n, 0.12, 0.012), 1300, 700, 6000, (0.0015, 0.008))), 0.01, 0.3)
	m.add(debris(r, d, 7, 0.03, 0.4, 420, 2400, 0.25), 0)
	return space(m.x, "street", 0.1, 0.4)


@sound("beast_bite", 4, -14.5)
def _(r, v):
	d = 0.7
	n = N(d)
	m = Mix(d)
	m.add(beast_voice(r, 0.45, [(0, 70), (0.2, 120), (0.45, 60)], [(0, 0), (0.12, 1), (0.45, 0)], 0.36, [(0, 0.3), (0.13, 1), (0.17, 0.1), (0.45, 0.1)], 1.0, 1.2), 0, 0.6)
	jaw = pk(modal(0.2, np.array([240, 530, 960, 1650, 2700, 4100]) * r.uniform(0.9, 1.1), [1, 1, .8, .6, .4, .2], [0.022, 0.016, 0.011, 0.008, 0.005, 0.003]) + 0.4 * modal(0.2, [2200, 3600], [1, .5], [0.003, 0.002]))
	m.add(jaw, 0.15, 1.0).add(burst(r, 0.08, 0.005, 700, 9000), 0.15, 0.6)
	m.add(drive(thump(190, 62, 0.25, 0.018, 0.05), 2), 0.15, 0.7)
	m.add(jaw, 0.15 + r.uniform(0.03, 0.05), 0.3)
	return space(m.x, "street", 0.12, 0.4)


@sound("beast_swipe", 5, -16)
def _(r, v):
	d = 0.75
	n = N(d)
	p = r.uniform(0.17, 0.24)
	m = Mix(d)
	m.add(whoosh(r, d, [(0, 120), (p, r.uniform(520, 760)), (d, 130)], hump(n, 0, p, d * 0.8, 1.6), 2.2, 40, 9000), 0, 1.0)
	m.add(whoosh(r, d, [(0, 700), (p, r.uniform(2200, 3000)), (d, 700)], hump(n, 0.03, p, d * 0.62, 2.4), 1.2), 0, 0.35)
	return space(m.x, "street", 0.08, 0.3)


@sound("beast_charge", 3, -14)
def _(r, v):
	d = 2.0
	m = Mix(d)
	t, k = 0.0, 0
	while t < d - 0.3:                  # gallop closing in
		g = 0.45 + 0.55 * t / d
		m.add(drive(thump(r.uniform(85, 105), 38, 0.35, 0.03, 0.08, 0.003), 2), t, g)
		m.add(burst(r, 0.2, 0.03, 120, 2600, 0.003, -3), t, g * 0.5)
		m.add(debris(r, 0.3, 3, 0.02, 0.2, 500, 2400, 0.3), t, g)
		t += (0.115 if k % 2 == 0 else 0.2) * (1 - 0.25 * t / d) * r.uniform(0.94, 1.06)
		k += 1
	for i in range(3):
		m.add(beast_voice(r, 0.5, [(0, 66), (0.15, 88), (0.5, 52)], [(0, 0), (0.12, 1), (0.5, 0)], 0.42, [(0, 0.3), (0.2, 0.7), (0.5, 0.2)], 1.0, 1.5), 0.05 + i * 0.6, 0.45)
	return space(m.x, "street", 0.12, 0.5)


@sound("beast_slam", 4, -11.5)
def _(r, v):
	d = 1.6
	m = Mix(d)
	m.add(boom(r, 1.0, 0.85, 1), 0, 1.0)
	m.add(pk(plate(r, 0.4, r.uniform(150, 200), 12, 0.05, 0.6)), 0, 0.5)      # paving breaks
	m.add(debris(r, d, 24, 0.03, 1.1, 260, 2400, 0.36), 0)
	m.add(pk(rustle(r, d, hump(N(d), 0, 0.12, d, 1.5), 1100, 600, 6000)), 0, 0.2)
	return report_wide(m.x, 0.22, 0.26, 1.2)


@sound("shockwave", 3, -13)
def _(r, v):
	d = 1.5
	n = N(d)
	m = Mix(d)
	m.add(drive(thump(95, 31, d, 0.09, 0.32, 0.004, 0.3), 2.4), 0, 0.9)
	roll = morph(noise(r, n, 30, 5000, -4), lambda t, f: band_gain(t, f, [(0, 220), (0.25, 620), (d, 90)], 2.4))
	m.add(pk(roll * hump(n, 0, 0.16, d, 1.2) * (1 + 0.45 * np.sin(TAU * np.cumsum(sweep(n, 26, 9, 0.5)) / SR))), 0, 0.9)
	m.add(debris(r, d, 18, 0.08, 1.0, 350, 2200, 0.24), 0)
	return report_wide(m.x, 0.2, 0.2, 1.0)


@sound("roots", 3, -14.5)
def _(r, v):
	d = 1.5
	n = N(d)
	m = Mix(d)
	m.add(growth(r, d, hump(n, 0, 0.22, d, 1.1)), 0, 1.0)
	m.add(drive(thump(120, 40, 0.5, 0.04, 0.12, 0.004), 2.2), 0.05, 0.8)
	m.add(debris(r, d, 14, 0.06, 0.9, 380, 2200, 0.3), 0)
	for _i in range(4):                 # roots snapping free
		m.add(debris(r, 0.12, 3, 0, 0.02, 500, 1700, 1.0, wood=True), r.uniform(0.05, 0.6), 0.6)
	return report_wide(m.x, 0.14, 0.1, 0.7)


@sound("pollen", 3, -19)
def _(r, v):
	d = 1.9
	n = N(d)
	m = Mix(d)
	m.add(beast_voice(r, 1.3, [(0, 90), (1.3, 60)], [(0, 0), (0.12, 1), (0.5, 0.6), (1.3, 0)], 0.5, [(0, 0.5), (0.2, 0.9), (1.3, 0.3)], 0.8, 5.0, 0.2, 1.2), 0, 0.7)
	m.add(whoosh(r, d, [(0, 500), (0.25, 1500), (d, 800)], hump(n, 0, 0.25, d, 1.2), 2.2), 0, 0.6)
	m.add(pk(rustle(r, d, hump(n, 0.1, 0.6, d), 500, 4000, 11000, (0.001, 0.004), 0.05)), 0, 0.14)
	return space(m.x, "forest", 0.2, 0.7)


@sound("crystal_shot", 5, -16)
def _(r, v):
	d = 0.8
	n = N(d)
	m = Mix(d)
	m.add(ice_burst(r, 0.7, 9, 1500, 5200, 0.07, 0.2, 1), 0, 0.5)
	m.add(whoosh(r, d, [(0, 1300), (0.1, 3400), (d, 1000)], hump(n, 0, 0.07, 0.6, 1.3), 1.2), 0, 0.6)
	m.add(drive(thump(210, 80, 0.2, 0.015, 0.04), 2), 0, 0.5)
	return space(m.x, "street", 0.16, 0.5)


@sound("crystal_shatter", 4, -14.5)
def _(r, v):
	d = 1.7
	m = Mix(d)
	m.add(ice_burst(r, 1.6, 75, 1200, 8200, 0.055, 0.8, 1), 0, 0.8)
	m.add(burst(r, 0.12, 0.012, 900, 13000, 0.0003), 0, 0.9)
	m.add(drive(thump(180, 58, 0.3, 0.02, 0.06), 2), 0, 0.6)
	return report_wide(m.x, 0.18, 0.1, 0.7)


@sound("part_break", 4, -12.5)
def _(r, v):
	d = 1.4
	m = Mix(d)
	for i, t in enumerate((0, r.uniform(0.028, 0.045), r.uniform(0.07, 0.1))):      # the crack runs
		x = modal(0.25, np.array([290, 610, 1080, 1790, 2900, 4500]) * r.uniform(0.85, 1.2), [1, 1, .9, .7, .5, .3], [0.03, 0.022, 0.015, 0.01, 0.006, 0.004])
		m.add(pk(pk(x) + 0.9 * burst(r, 0.25, 0.007, 500, 13000, 0.0003)), t, 1.0 * 0.7 ** i)
	m.add(boom(r, 0.7, 0.6, 1), 0, 0.7)
	m.add(debris(r, d, 20, 0.05, 0.95, 420, 3200, 0.36), 0)
	return report_wide(m.x, 0.24, 0.24, 1.2)


@sound("tail_sever", 2, -12.5)
def _(r, v):
	d = 1.5
	n = N(0.7)
	m = Mix(d)
	blade = morph(noise(r, n, 1200, 15000), lambda t, f: band_gain(t, f, [(0, 3000), (0.09, 7000), (0.7, 3500)], 1.0), 420)
	m.add(pk(blade * hump(n, 0, 0.08, 0.35, 1.4)), 0, 0.6)
	m.add(pk(plate(r, 0.7, 1250, 12, 0.12, 0.7)), 0.08, 0.16)
	m.add(pk(splash(r, 0.5, 0.7, 10)), 0.09, 0.6)
	m.add(pk(modal(0.2, [380, 800, 1500, 2600], [1, .9, .6, .3], [0.02, 0.013, 0.009, 0.005]) + burst(r, 0.2, 0.01, 400, 9000)), 0.085, 0.9)
	m.add(boom(r, 0.6, 0.7, 1), 0.62, 0.6)                                       # it falls to the ground
	m.add(debris(r, 0.7, 8, 0.02, 0.4, 420, 2400, 0.25), 0.64)
	return report_wide(m.x, 0.2, 0.2, 1.1)


@sound("beast_topple", 3, -12)
def _(r, v):
	d = 2.1
	n = N(d)
	m = Mix(d)
	m.add(whoosh(r, 0.6, [(0, 90), (0.4, 320), (0.6, 160)], hump(N(0.6), 0, 0.42, 0.6)), 0, 0.4)
	for t, g, s in ((0.38, 1.0, 1.0), (0.66, 0.55, 0.8), (0.95, 0.28, 0.7)):
		m.add(boom(r, 0.9, s, 1), t + r.uniform(-0.03, 0.03), g)
	m.add(debris(r, d, 26, 0.4, 1.7, 280, 2300, 0.28), 0)
	m.add(pk(rustle(r, d, hump(n, 0.36, 0.55, d, 1.4), 1300, 700, 6500)), 0, 0.26)
	return report_wide(m.x, 0.2, 0.28, 1.3)


@sound("beast_snore", 4, -20)
def _(r, v):
	d = 3.4
	s = r.uniform(0.92, 1.08)
	m = Mix(d + 0.2)
	m.add(beast_voice(r, 1.4, [(0, 27 * s), (1.4, 34 * s)], [(0, 0), (0.6, 0.9), (1.2, 0.7), (1.4, 0)], 0.5, [(0, 0.15), (1.0, 0.35), (1.4, 0.2)], 1.0, 1.6, 0.4, 1.6, (1.0,), 3000), 0, 0.8)
	m.add(beast_voice(r, 1.7, [(0, 30 * s), (1.7, 19 * s)], [(0, 0), (0.3, 1), (1.0, 0.6), (1.7, 0)], 0.5, [(0, 0.4), (0.4, 0.55), (1.7, 0.1)], 0.8, 3.0, 0.3, 1.2, (1.0,), 2600), 1.65, 0.75)
	return space(m.x, "forest", 0.12, 0.6)


@sound("splash", 4, -14)
def _(r, v):
	d = 1.7
	m = Mix(d)
	m.add(pk(splash(r, d, 2.3, 60)), 0, 1.0)
	m.add(pk(splash(r, 1.1, 1.3, 40)), r.uniform(0.12, 0.2), 0.5)
	m.add(drive(thump(120, 42, 0.6, 0.05, 0.13, 0.006), 1.8), 0, 0.6)
	return report_wide(m.x, 0.12, 0.08, 0.7)


@sound("wing_flap", 5, -16)
def _(r, v):
	d = 0.65
	n = N(d)
	p = r.uniform(0.11, 0.15)
	m = Mix(d)
	m.add(whoosh(r, d, [(0, 90), (p, 330), (0.3, 150), (d, 90)], hump(n, 0, p, 0.42, 1.5), 2.4, 35, 5000), 0, 1.0)
	m.add(thump(74, 38, 0.4, 0.05, 0.08, 0.02), p * 0.5, 0.7)
	m.add(burst(r, 0.12, 0.016, 400, 4200, 0.003, -3), p, 0.3)                 # leather snaps taut
	m.add(cloth(r, d, hump(n, 0.12, 0.28, d), 200, 2600), 0, 0.28)
	return space(m.x, "street", 0.07, 0.3)


@sound("dive_screech", 3, -12)
def _(r, v):
	d = 1.8
	n = N(d)
	s = r.uniform(0.95, 1.08)
	m = Mix(d)
	m.add(beast_voice(r, d, [(0, 980 * s), (0.25, 1220 * s), (1.1, 860 * s), (d, 420 * s)], [(0, 0), (0.1, 0.7), (0.9, 1), (1.4, 0.7), (d, 0)], 0.14, [(0, 0.7), (0.3, 1), (d, 0.5)], 0.9, 1.2, 0.8, 3.0, (1.0, 0.503), 9000), 0, 0.8)
	m.add(whoosh(r, d, [(0, 500), (1.15, 1900), (d, 380)], curve([(0, 0.05), (1.1, 1), (1.3, 0.8), (d, 0)], n) ** 1.5, 1.8), 0, 0.75)
	return report_wide(m.x, 0.18, 0.3, 1.4)


@sound("burrow", 3, -15)
def _(r, v):
	d = 2.2
	n = N(d)
	env = hump(n, 0, 0.5, d, 0.9) * (0.7 + 0.3 * np.abs(wander(r, n, 7)))
	m = Mix(d)
	m.add(pk(drive(noise(r, n, 28, 420, -4) * env * (1 + 0.5 * wander(r, n, 17)), 0.8)), 0, 1.0)
	m.add(pk(rustle(r, d, env, 1500, 240, 3400, (0.002, 0.014), 0.2)), 0, 0.5)
	m.add(debris(r, d, 26, 0.05, 1.9, 260, 1900, 0.34), 0)
	return space(m.x, "street", 0.1, 0.4)


@sound("erupt", 3, -11.5)
def _(r, v):
	d = 2.3
	m = Mix(d)
	k = N(0.42)
	m.add(pk(noise(r, k, 30, 600, -4) * curve([(0, 0), (0.4, 1), (0.42, 0.9)], k) ** 2.2), 0, 0.6)
	m.add(boom(r, 1.2, 1.1, 1), 0.38, 1.0)
	m.add(debris(r, d, 46, 0.45, 2.0, 240, 2600, 0.4), 0)
	m.add(pk(rustle(r, d, hump(N(d), 0.36, 0.6, d, 1.4), 1500, 500, 6500)), 0, 0.3)
	return report_wide(m.x, 0.22, 0.3, 1.4)


@sound("critter_chirp", 7, -20)
def _(r, v):
	k = int(r.integers(2, 5))
	m = Mix(0.75)
	t = 0.0
	base = r.uniform(330, 560)
	for i in range(k):
		d = r.uniform(0.07, 0.15)
		up = r.uniform(1.2, 1.9)
		x = beast_voice(r, d, [(0, base), (d * 0.45, base * up), (d, base * r.uniform(0.8, 1.2))], [(0, 0), (d * 0.25, 1), (d, 0)], 0.075, [(0, 0.3), (d * 0.4, 1), (d, 0.3)], 0.5, 0.45, 0.35, 1.8, (1.0,), 8000)
		m.add(x, t, r.uniform(0.6, 1))
		t += d + r.uniform(0.02, 0.07)
	return space(m.x, "forest", 0.16, 0.4)


@sound("critter_die", 4, -18.5)
def _(r, v):
	d = 0.8
	base = r.uniform(480, 640)
	m = Mix(d + 0.2)
	m.add(beast_voice(r, 0.6, [(0, base), (0.06, base * 1.7), (0.6, base * 0.5)], [(0, 0), (0.03, 1), (0.3, 0.6), (0.6, 0)], 0.08, [(0, 0.6), (0.08, 1), (0.6, 0.2)], 0.8, 0.8, 0.5, 2.0, (1.0,), 8000), 0, 0.8)
	m.add(pk(thump(150, 62, 0.2, 0.02, 0.04) + 0.7 * burst(r, 0.2, 0.02, 200, 2200)), 0.5, 0.55)
	m.add(pk(rustle(r, 0.3, perc(N(0.3), 0.06, 0.005), 900, 1600, 7500)), 0.5, 0.25)
	return space(m.x, "forest", 0.14, 0.4)


# ================================================================ interface and rewards

def wood_tap(r, f, tau=0.012, soft=0.5):
	x = modal(0.12, f * np.array([1, 2.74, 5.1, 8.3]), [1, 0.45 * (1 - soft * 0.5), 0.2 * (1 - soft), 0.08], [tau, tau * 0.6, tau * 0.35, tau * 0.2])
	return pk(pk(x) + 0.35 * burst(r, 0.12, 0.006, 300, 3500, 0.002, -3))


@sound("ui_move", 5, -31)
def _(r, v):
	m = Mix(0.14, 2)
	m.add(wood_tap(r, r.uniform(430, 520), 0.011, 0.8), 0, 0.8)
	m.add(cloth(r, 0.08, hump(N(0.08), 0, 0.02, 0.08), 700, 5000), 0, 0.3)
	return space(m.x, "room", 0.12, 0.12)


@sound("ui_select", 3, -26)
def _(r, v):
	m = Mix(0.9, 2)
	m.add(wood_tap(r, 330, 0.018, 0.4), 0, 0.8)
	m.add(cloth(r, 0.16, hump(N(0.16), 0, 0.04, 0.16), 500, 4000), 0, 0.25)
	m.add(kalimba(r, 293.7, 0.8), 0.012, 0.34, -0.2).add(kalimba(r, 440.0, 0.8), 0.05, 0.22, 0.25)
	return space(m.x, "chamber", 0.12, 0.6)


@sound("ui_back", 3, -28)
def _(r, v):
	m = Mix(0.5, 2)
	m.add(cloth(r, 0.2, hump(N(0.2), 0, 0.06, 0.2), 300, 3000), 0, 0.5)
	m.add(thump(170, 95, 0.15, 0.02, 0.03), 0.07, 0.6)
	m.add(wood_tap(r, r.uniform(225, 250), 0.02, 0.7), 0.07, 0.6)
	return space(m.x, "room", 0.15, 0.15)


@sound("notify", 1, -26)
def _(r, v):
	m = Mix(1.4, 2)
	m.add(kalimba(r, 440.0, 1.2), 0, 0.6, -0.25).add(kalimba(r, 587.3, 1.2), 0.11, 0.5, 0.25)
	m.add(breath(r, 0.4, hump(N(0.4), 0, 0.12, 0.4), 0.17, 0.5), 0, 0.05)
	return space(m.x, "chamber", 0.22, 0.9)


@sound("chest", 2, -20)
def _(r, v):
	d = 1.5
	m = Mix(d, 2)
	m.add(metal_click(r, 900, 0.02, 0.8), 0, 0.6, 0.1).add(metal_click(r, 700, 0.02, 0.8), 0.13, 0.45, 0.1)
	m.add(creak(r, 0.8, [(0, 42), (0.35, 95), (0.8, 60)], [230, 470, 830, 1420, 2300], 0.011), 0.24, 0.55)
	m.add(pk(thump(150, 70, 0.3, 0.02, 0.05) + 0.6 * burst(r, 0.3, 0.03, 180, 1800)), 1.0, 0.7)
	m.add(cloth(r, 0.4, hump(N(0.4), 0, 0.12, 0.4)), 1.02, 0.25)
	return space(m.x, "room", 0.2, 0.3)


@sound("carve", 4, -18)
def _(r, v):
	d = 0.95
	n = N(d)
	m = Mix(d)
	env = hump(n, 0, 0.14, 0.4) + 0.8 * hump(n, 0.32, 0.5, 0.8)
	hide = morph(noise(r, n, 300, 9000, -3), lambda t, f: band_gain(t, f, [(0, 900), (0.2, 2300), (0.36, 1000), (0.6, 2600), (d, 1100)], 1.3), 840)
	m.add(pk(hide * env * (1 + 0.6 * wander(r, n, 65))), 0, 0.8)
	m.add(pk(rustle(r, d, env, 700, 900, 5000, (0.001, 0.006), 0.05)), 0, 0.25)
	for _i in range(9):
		m.add(bubble(r, r.uniform(320, 1000)), r.uniform(0.08, 0.75), r.uniform(0.08, 0.2))
	m.add(pk(modal(0.15, [420, 930, 1700, 2900], [1, .8, .5, .3], [0.018, 0.012, 0.007, 0.004]) + 0.6 * burst(r, 0.15, 0.01, 400, 7000)), 0.72, 0.6)
	return space(m.x, "forest", 0.06, 0.25)


@sound("gather", 4, -20)
def _(r, v):
	d = 0.8
	n = N(d)
	m = Mix(d)
	env = hump(n, 0, 0.12, 0.34) + 0.5 * hump(n, 0.33, 0.45, 0.72)
	m.add(pk(rustle(r, d, env, 1200, 1400, 8500, (0.001, 0.006), 0.14)), 0, 0.7)
	m.add(debris(r, 0.12, 3, 0, 0.02, 700, 2200, 1.0, wood=True), 0.3, 0.55)      # stem snaps
	m.add(burst(r, 0.1, 0.014, 200, 1500, 0.002), 0.3, 0.35)
	m.add(kalimba(r, (440.0, 587.3, 523.3, 659.3)[(v - 1) % 4], 0.42), 0.34, 0.1)
	return space(m.x, "forest", 0.08, 0.3)


@sound("forge", 3, -15)
def _(r, v):
	d = 2.1
	m = Mix(d, 2)
	base = r.uniform(505, 540)
	state = r.bit_generator.state
	for i, (t, g) in enumerate(((0, 0.8), (0.42, 0.9), (0.86, 1.0))):
		r.bit_generator.state = state          # same anvil, three blows
		p = plate(r, 1.2, base, 15, 0.3 + 0.06 * i, 0.55, 0.95)
		m.add(pk(p), t, 0.38 * g, 0.1)
		m.add(burst(r, 0.07, 0.005, 1100, 12000, 0.0003), t, 0.65 * g)
		m.add(drive(thump(250, 88, 0.25, 0.013, 0.04), 2), t, 0.75 * g)
		k = 16
		m.add(scatter(r, Mix(0.6, 2), lambda: burst(r, 0.012, 0.0016, 4500, 14000), 0.5 * r.random(k) ** 1.6, r.uniform(0.1, 0.5, k), 0.9).x, t + 0.006, 0.14)
	n = N(1.1)
	m.add(pk(noise(r, n, 1800, 11000, -1) * perc(n, 0.3, 0.05) * (1 + 0.5 * wander(r, n, 30))), 0.98, 0.12)      # quench
	return space(m.x, "street", 0.14, 0.8)


@sound("rest", 1, -20)
def _(r, v):
	d = 4.6
	m = Mix(d, 2)
	m.add(cloth(r, 0.9, hump(N(0.9), 0, 0.3, 0.9)), 0, 0.35)
	m.add(breath(r, 1.3, hump(N(1.3), 0, 0.35, 1.3), 0.17, 0.35), 0.5, 0.18)
	m.add(flames(r, 3.6, hump(N(3.6), 0, 1.2, 3.6)), 0.3, 0.2, 0.3)
	for i, f in enumerate((146.8, 220.0, 293.7, 349.2, 440.0)):
		m.add(guitar(r, f, 3.6, 0.6), 0.55 + i * 0.16, 0.34, (i - 2) * 0.25)
	return space(m.x, "chamber", 0.25, 1.4)


# ================================================================ instruments

NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name):
	"""'C#4' or 'Bb3' to hertz."""
	s = NAMES[name[0]] + name.count("#") - name[1:].count("b")
	return 440.0 * 2.0 ** ((s + 12 * (int(name.strip("ABCDEFG#b")) + 1) - 69) / 12.0)


def pluck(r, f, d, t60, bright=0.5, pos=0.2):
	"""Plucked string: waveguide with fractional delay and gentle loop damping."""
	s = 0.5 - 0.32 * bright
	delay = SR / f - s
	k = int(delay) - 1
	x = delay - k
	h = np.array([-(x - 1) * (x - 2) * (x - 3) / 6, x * (x - 2) * (x - 3) / 2, -x * (x - 1) * (x - 3) / 2, x * (x - 1) * (x - 2) / 6])
	taps = np.convolve(h, [1 - s, s]) * 10.0 ** (-3.0 / (f * t60))
	a = np.zeros(k + len(taps))
	a[0] = 1.0
	a[k:] -= taps
	n = N(d)
	e = np.zeros(n)
	m = min(n, max(8, int(SR / f)))
	ex = r.standard_normal(m) * np.sin(np.linspace(0, np.pi, m)) ** 0.5
	e[:m] = lp(ex, min(700 + 8500 * bright, 16000), 1)
	c = max(1, int(m * pos))
	e[c:] -= e[:-c].copy()
	y = signal.lfilter([1.0], a, e)
	k = min(n // 3, N(0.08))
	y[-k:] *= np.linspace(1, 0, k)
	return y


def guitar(r, f, d, vel=0.7):
	"""Nylon string on a small wooden body."""
	x = pk(pluck(r, f, d, 2.6 * (220 / f) ** 0.5, 0.2 + 0.4 * vel, r.uniform(0.2, 0.3)))
	x = x + 0.5 * pluck(r, f * 1.0006, d, 1.4, 0.15 + 0.3 * vel, 0.25) / 3.0
	body = ring(x, [104, 203, 392, 560], [0.9, 0.7, 0.45, 0.3], [0.02, 0.014, 0.008, 0.005])
	x = lp(x + 0.5 * pk(body), 2600 + 3800 * vel)
	k = N(0.03)
	x[:k] += 0.05 * vel * noise(r, k, 700, 5000, -2) * perc(k, 0.006)
	return pk(x, vel)


def harp(r, f, d, vel=0.7):
	x = pk(pluck(r, f, d, 3.6 * (300 / f) ** 0.5, 0.45 + 0.35 * vel, 0.42))
	return pk(x + 0.25 * pk(ring(x, [180, 330, 610], [1, .7, .4], [0.012, 0.009, 0.006])), vel)


def kalimba(r, f, d, vel=0.7):
	x = modal(d, [f, f * 1.003, f * 2.0, f * 5.42, f * 13.1], [1, 0.4, 0.07, 0.11 * vel, 0.03 * vel], np.array([0.42, 0.34, 0.16, 0.05, 0.015]) * (300 / f) ** 0.4)
	x *= 1.0 - np.exp(-tt(len(x)) / 0.0012)
	k = N(0.08)
	x[:k] += 0.16 * thump(210, 130, 0.08, 0.01, 0.014, 0.001)[:k] + 0.05 * burst(r, 0.08, 0.004, 800, 5000)[:k]
	return pk(x, vel)


def felt(r, f, d, vel=0.5):
	"""Felt piano: three slightly detuned strings per note, hammer knock, soft highs."""
	n = N(d)
	t = tt(n)
	x = np.zeros(n)
	inh = 0.00032 * (f / 262.0) ** 1.1
	for k in range(1, 15):
		fk = f * k * math.sqrt(1 + inh * k * k)
		if fk > 9000:
			break
		a = np.exp(-k / (0.95 + 2.1 * vel)) * abs(math.sin(np.pi * k * 0.122)) ** 0.5 * 3.0
		tau = 2.6 * (262.0 / f) ** 0.55 / (1 + 0.42 * (k - 1))
		m = min(n, N(tau * 7))
		tm = t[:m]
		p = r.random(3) * 0.4
		s = sum(np.sin(TAU * (fk * (1 + c) * tm + q)) for c, q in zip((-0.00022, 0.00004, 0.00027), p)) / 3
		x[:m] += a * s * (0.72 * np.exp(-tm / (tau * 0.32)) + 0.28 * np.exp(-tm / tau))
	x *= 1.0 - np.exp(-t / 0.0035)
	x = pk(x)
	k = min(n, N(0.12))
	x[:k] += 0.1 * thump(120, 74, 0.12, 0.02, 0.022, 0.003)[:k] + 0.028 * noise(r, k, 250, 2600, -4) * perc(k, 0.014, 0.003)
	k = min(n // 2, N(0.25))
	x[-k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2
	return x * vel


def players(r, f, n, count, cents, vib=10.0, late=0.35, rate=5.3):
	"""Section of independent players: own tuning, vibrato and drift. Stereo."""
	out = np.zeros((n, 2))
	t = tt(n)
	for k in range(count):
		c = r.normal(0, cents) + vib * np.clip((t - late * r.uniform(0.5, 1.4)) / 0.6, 0, 1) * np.sin(TAU * (rate * r.uniform(0.88, 1.12) * t + r.random()))
		c = c + 3.0 * wander(r, n, 1.5)
		out += stereo(saw(f * 2.0 ** (c / 1200.0), r.random()), (k + 0.5) / count * 1.5 - 0.75) / math.sqrt(count)
	return out


def swell(n, attack, release, hold=None, dip=0.0):
	"""Bowed envelope: attack, sustain, release at the end of the note."""
	t = tt(n)
	e = n / SR
	a = np.sin(np.clip(t / attack, 0, 1) * np.pi / 2) ** 2
	b = np.sin(np.clip((e - t) / release, 0, 1) * np.pi / 2) ** 2
	return a * b


def bowed(r, f, d, attack=0.5, vel=0.6, release=0.7, count=7, tasto=0.0):
	"""String section."""
	n = N(d + release)
	x = players(r, f, n, count, 6.0, 9.0, 0.4)
	e = swell(n, attack, release)[:, None]
	dark = lp(x, min(f * 2.4 + 280, 9000))
	bright = lp(x, 1500 + 4200 * vel)
	y = dark * e + bright * e ** 2 * (0.75 * vel * (1 - tasto))
	for fc, db, q in ((290, 2.5, 1.5), (520, 2, 1.8), (1150, -2.5, 1.2), (2600, 2.5, 1.0)):
		y = eq(y, fc, db, q)
	y += np.stack([noise(r, n, 1800, 7000, -3), noise(r, n, 1800, 7000, -3)], 1) * e * 0.012 * (1 + tasto)
	return hp(y, f * 0.7) * vel * 0.5


def spicc(r, f, vel=0.8, d=0.2):
	"""Short bowed stroke: bite, then the body rings."""
	n = N(d)
	x = players(r, f, n, 5, 7.0, 0.0)
	e = perc(n, d * 0.26, 0.012)[:, None]
	y = lp(x, 900 + 3600 * vel) * e + 0.25 * np.stack([noise(r, n, 900, 6000, -3)] * 2, 1) * perc(n, 0.012, 0.002)[:, None] * vel
	y = eq(eq(y, 240, 4, 1.4), 2300, 3, 1.2)
	return y * vel * 0.8


def horn(r, f, d, vel=0.7, attack=0.09, release=0.3, count=4):
	"""Horn section: brightness follows the breath."""
	n = N(d + release)
	t = tt(n)
	e = np.sin(np.clip(t / attack, 0, 1) * np.pi / 2) * (0.84 + 0.16 * np.exp(-t / 0.3)) * np.sin(np.clip((n / SR - t) / release, 0, 1) * np.pi / 2) ** 1.5
	bend = 1.0 - 0.018 * np.exp(-t / 0.03)
	x = np.zeros((n, 2))
	for k in range(count):
		c = r.normal(0, 5) + 5 * np.clip((t - 0.5) / 0.6, 0, 1) * np.sin(TAU * (r.uniform(4.4, 5.2) * t + r.random())) + 2.5 * wander(r, n, 2)
		x += stereo(saw(f * bend * 2.0 ** (c / 1200.0), r.random()), (k + 0.5) / count * 0.9 - 0.45) / math.sqrt(count)
	e = e[:, None]
	y = lp(x, f * 1.9 + 120) * e + lp(x, f * 4.5 + 400) * e ** 2.2 * 0.6 * vel + lp(x, f * 9 + 900) * e ** 4 * 0.42 * vel ** 2
	y = eq(eq(y, 420, 3, 1.0), 1300, -2, 1.0)
	return y * vel * 0.6


def flute(r, f, d, vel=0.6, release=0.22):
	"""Wooden flute: breath first, tone second."""
	n = N(d + release)
	t = tt(n)
	e = np.sin(np.clip(t / 0.09, 0, 1) * np.pi / 2) ** 2 * np.sin(np.clip((n / SR - t) / release, 0, 1) * np.pi / 2) ** 2
	v = np.clip((t - 0.35) / 0.5, 0, 1) * np.sin(TAU * (4.9 * t + 0.2 * wander(r, n, 1)))
	c = 9 * v - 28 * np.exp(-t / 0.035) + 4 * wander(r, n, 3)
	fr = f * 2.0 ** (c / 1200.0)
	am = e * (1 + 0.14 * v + 0.05 * wander(r, n, 12))
	x = tone(fr) + 0.24 * vel * tone(fr * 2, phase=0.2) + 0.1 * vel * tone(fr * 3, phase=0.6) + 0.03 * tone(fr * 4)
	air = noise(r, n, f * 0.94, f * 1.07, 0, 0.1) * 0.10 + noise(r, n, 1200, 7000, -4) * 0.05
	chiff = noise(r, n, f * 1.5, f * 4) * np.exp(-t / 0.035) * 0.12
	return (x * am + (air + chiff) * e ** 0.6) * vel * 0.6


VOWELS = {"o": ((360, 1.0), (750, 0.32), (2400, 0.05), (3300, 0.03)), "a": ((680, 1.0), (1120, 0.6), (2600, 0.2), (3400, 0.12)), "u": ((310, 1.0), (640, 0.16), (2300, 0.03))}


def choir(r, f, d, attack=0.6, vel=0.5, vowel="o", release=0.8, count=7):
	n = N(d + release)
	x = players(r, f, n, count, 9.0, 16.0, 0.3, 5.0)
	fr = np.fft.rfftfreq(n, 1 / SR)[:, None]
	g = 0.012 + sum(a / (1 + ((fr - c) / (55 + 0.05 * c)) ** 2) for c, a in VOWELS[vowel])
	y = np.fft.irfft(np.fft.rfft(x, axis=0) * g, n, axis=0)
	b = np.stack([noise(r, n, 700, 6000, -4)] * 2, 1) * 0.02
	return (rms1(y) + b) * swell(n, attack, release)[:, None] * vel * 0.25


def glass(r, f, d, attack=2.0, vel=0.4, release=2.5):
	"""Bowed glass: pure partials breathing independently."""
	n = N(d + release)
	out = np.zeros((n, 2))
	for k, a in ((1, 1.0), (2.0, 0.22), (2.76, 0.10), (5.4, 0.035)):
		for side in (-1, 1):
			fr = f * k * 2 ** ((r.normal(0, 2.5) + 2 * wander(r, n, 0.7)) / 1200)
			out += stereo(tone(fr, phase=r.random()) * (1 + 0.35 * wander(r, n, 0.9)), side * 0.6) * a * 0.5
	out += np.stack([noise(r, n, f * 1.9, f * 6, -3) for _ in range(2)], 1) * 0.02
	return out * swell(n, attack, release)[:, None] * vel * 0.5


def church(r, f, d):
	"""Bell with its hum, prime, tierce, quint and nominal."""
	k = np.array([0.5, 1.0, 1.19, 1.5, 2.0, 2.51, 2.66, 3.01, 4.17, 5.43])
	a = np.array([0.5, 0.75, 0.6, 0.35, 0.8, 0.3, 0.25, 0.22, 0.15, 0.08])
	x = modal(d, f * k, a, np.array([1.5, 1.0, .8, .7, .55, .35, .3, .25, .16, .1]))
	x += 0.6 * modal(d, f * k * 1.0016, a, np.array([1.5, 1.0, .8, .7, .55, .35, .3, .25, .16, .1]))
	return pk(x * (1 - np.exp(-tt(len(x)) / 0.002)) * close(len(x), 0.5, 2.0))


def taiko(r, f=58, vel=1.0, size=1.0):
	"""Large drum: membrane modes gliding down, stick, shell."""
	d = 1.3 * size
	n = N(d)
	t = tt(n)
	g = 1 + 0.35 * vel * np.exp(-t / 0.028)
	x = np.zeros(n)
	for k, a, tau in ((1, 1, .34), (1.59, .55, .19), (2.14, .4, .13), (2.65, .26, .09), (3.16, .18, .07), (4.06, .1, .045)):
		x += a * np.sin(TAU * np.cumsum(f * k * g * r.uniform(0.99, 1.01)) / SR) * np.exp(-t / (tau * size))
	x = x * (1 - np.exp(-t / 0.0012))
	x += 0.55 * vel * burst(r, d, 0.018, 180, 2400, 0.0008, -3) + 0.3 * vel ** 2 * burst(r, d, 0.004, 1500, 9000, 0.0004)
	x += 0.12 * modal(d, [410, 690], [1, .6], [0.03, 0.02])
	return pk(drive(x, 1.0 + 0.9 * vel), vel)


def frame(r, f=105, vel=0.7):
	n = N(0.5)
	x = thump(f * 1.35, f, 0.5, 0.02, 0.085, 0.0012, 0.35) + 0.4 * burst(r, 0.5, 0.012, 500, 4500, 0.0006, -2)
	x += 0.2 * modal(0.5, [f * 2.3, f * 3.6, f * 5.2], [1, .7, .4], [0.05, 0.03, 0.02])
	return pk(x, vel)


def girder(r, vel=0.8, base=None, d=2.6):
	"""Hammered steel beam, somewhere in the ruins."""
	x = plate(r, d, base or r.uniform(150, 210), 22, 0.75, 0.5, 0.8)
	x = pk(x) + 0.7 * burst(r, d, 0.008, 500, 9000) + 0.5 * thump(210, 90, d, 0.015, 0.05)
	return pk(x, vel)


def shaker(r, vel=0.4, d=0.12):
	n = N(d)
	return pk(noise(r, n, 3800, 13000, -1) * hump(n, 0, 0.022, d, 1.6), vel)


def cymbal(r, d, attack, vel=0.5):
	"""Bowed or rolled cymbal swell."""
	n = N(d)
	x = noise(r, n, 1800, 14000, -1.5) + 0.6 * ring(noise(r, n, 1500, 12000), r.uniform(1900, 9000, 26), np.ones(26) * 0.4, r.uniform(0.05, 0.25, 26)) / 4
	return pk(x * curve([(0, 0), (attack, 1), (attack + 0.02, 0.9), (d, 0)], n) ** 2 * (1 + 0.15 * wander(r, n, 9)), vel)


# ================================================================ ambiences

def ring_mix(seconds, ch=2):
	"""Canvas for loops: layers running past the end come back at the start."""
	n = N(seconds)

	class Ring:
		x = np.zeros((n, 2) if ch == 2 else n)

		def add(self, y, at=0.0, g=1.0, pan=0.0):
			if ch == 2:
				y = stereo(y, pan)
			i = (int(round(at * SR)) + np.arange(len(y))) % n
			np.add.at(self.x, i, y * g)
			return self
	return Ring()


def wrap_space(x, kind, wet):
	"""Reverberation of a loop, computed on the circle."""
	h = ir(kind)
	n = len(x)
	h = h[:n]
	s = x if x.ndim == 2 else np.stack([x, x], 1)
	w = np.fft.irfft(np.fft.rfft(s, axis=0) * np.fft.rfft(h, n, axis=0), n, axis=0) * wet
	return s + w if x.ndim == 2 else x + w[:, 0]


def gusts(r, n, floor=0.35, rate=0.16):
	"""Wind strength over time: slow waves with lulls."""
	g = 0.5 + 0.34 * wander(r, n, rate) + 0.10 * wander(r, n, rate * 6)
	return floor + (1 - floor) * np.clip(g, 0, 1.4)


@sound("amb_wind", 1, -30, True, 3)
def _(r, v):
	"""Wind through the leaves: air, boughs, and a fine sizzle that only the gusts wake."""
	sec = 47
	n = N(sec)
	g = gusts(r, n, 0.28)
	out = np.zeros((n, 2))
	for c in range(2):
		gc = np.clip(g * (1 + 0.10 * wander(r, n, 0.5)), 0.05, 2)
		air = noise(r, n, 70, 700, -4) * gc * 0.55
		x = noise(r, n, 260, 11000, -2.2)
		sm = ndimage.gaussian_filter(r.standard_normal((sec * 140 + 40, 631)), (2.2, 9), mode="wrap")     # shimmer of the leaves, band by band
		sm = 1.0 + 0.55 * sm / sm.std()

		def gain(t, f, sm=sm, gc=gc):
			w = np.interp(t[:, 0], tt(n), gc)[:, None]
			i = np.round(t[:, 0] * 140).astype(int) % (sec * 140)
			leaves = np.exp(-0.5 * ((np.log2(np.maximum(f, 20)) - math.log2(4300)) / 0.95) ** 2) * w ** 1.9 * np.clip(sm[i], 0.1, 3)
			boughs = np.exp(-0.5 * ((np.log2(np.maximum(f, 20)) - np.log2(420 + 520 * w)) / 0.8) ** 2) * w
			return 0.85 * leaves + 0.6 * boughs
		out[:, c] = air + morph(x, gain, 1260, True) * 1.5
	mid = out.mean(1, keepdims=True)
	return mid * 0.45 + out * 0.75


@sound("amb_ruin", 1, -31, True, 3)
def _(r, v):
	"""The city breathing: hollow air in stairwells, a wavering whistle, girders settling far away."""
	sec = 53
	n = N(sec)
	g = gusts(r, n, 0.25, 0.12)
	out = np.zeros((n, 2))
	for c in range(2):
		out[:, c] += noise(r, n, 55, 300, -2) * g * 0.16 + noise(r, n, 180, 1500, -5) * g ** 1.6 * 0.12 + noise(r, n, 1500, 7000, -3) * g ** 2.5 * 0.012
	for k in range(5):                  # openings that sing, each with its own pitch and moment
		f0 = r.uniform(170, 620)
		w = wander(r, n, 0.12)
		e = np.clip(wander(r, n, 0.09) + 0.1, 0, 2.2) * g ** 1.5
		x = noise(r, n, 100, 1800, 0)
		y = morph(x, lambda t, f: np.exp(-0.5 * ((f - f0 * (1 + 0.05 * np.interp(t, tt(n)[::441], w[::441]))) / (0.045 * f0 + 6)) ** 2), 4200, True)
		out += stereo(rms1(y) * e * 0.12, r.uniform(-0.8, 0.8))
	m = ring_mix(sec)
	for t in np.arange(6) * sec / 6 + r.uniform(0, 5, 6):
		b = r.uniform(70, 140)
		x = creak(r, r.uniform(1.4, 2.6), [(0, r.uniform(9, 16)), (1.2, r.uniform(20, 45)), (2.6, 10)], b * np.array([1, 2.13, 3.4, 5.2, 7.7, 11.3]), 0.13, 0.25)
		m.add(lp(x, 1500), t, r.uniform(0.35, 0.9), r.uniform(-0.8, 0.8))
	return out + wrap_space(m.x * 0.35, "hollow", 0.8)


@sound("amb_insects", 1, -34, True, 4)
def _(r, v):
	"""Late-morning grass: a dozen crickets and grasshoppers, each keeping its own time."""
	sec = 41
	n = N(sec)
	m = ring_mix(sec)
	for k in range(9):                  # crickets: short trills, uneven rests
		f = r.uniform(3900, 5200)
		pulses = int(r.integers(3, 6))
		rate = r.uniform(38, 60)
		d = pulses / rate + 0.03
		nn = N(d)
		ph = np.arange(nn) / SR * rate
		e = np.where(ph < pulses, np.sin(np.pi * (ph % 1.0)) ** 1.5, 0)
		body = tone(f * (1 + 0.004 * np.sin(TAU * rate * tt(nn)))) + 0.12 * noise(r, nn, f * 0.9, f * 1.1)
		t, pan, g = r.uniform(0, 2), r.uniform(-0.95, 0.95), r.uniform(0.05, 0.3) ** 1.2
		gap = r.uniform(0.4, 0.9)
		sing = True
		while t < sec - 0.5:
			if sing:
				m.add(body * e, t, g * r.uniform(0.75, 1), pan)
			t += gap * r.uniform(0.9, 1.12)
			if r.random() < 0.07:
				t += r.uniform(1.5, 5)
	for k in range(6):                  # grasshoppers: rasping swells
		pan, g = r.uniform(-0.9, 0.9), r.uniform(0.03, 0.09)
		t = r.uniform(0, 8)
		while t < sec - 6:
			d = r.uniform(1.4, 4.5)
			nn = N(d)
			rate = r.uniform(17, 27)
			am = (0.5 + 0.5 * np.sin(TAU * np.cumsum(np.full(nn, rate) * (1 + 0.03 * wander(r, nn, 3))) / SR)) ** 2.2
			m.add(noise(r, nn, 6200, 11500, -2) * am * hump(nn, 0, d * 0.75, d), t, g, pan)
			t += d + r.uniform(3, 11)
	for c in range(2):                  # everyone further away
		m.x[:, c] += noise(r, n, 4000, 9500, -4) * (0.012 + 0.004 * wander(r, n, 2.0))
	return lp(np.concatenate([m.x[-N(0.1):], m.x]), 11000)[N(0.1):]


@sound("amb_water", 1, -30, True, 4)
def _(r, v):
	"""Edge of the flooded basin: small waves on concrete, trickles, bubbles."""
	sec = 43
	n = N(sec)
	out = np.zeros((n, 2))
	for c in range(2):
		out[:, c] += noise(r, n, 160, 1400, -3) * (0.035 + 0.012 * wander(r, n, 0.7))
	m = ring_mix(sec)
	t = 0.0
	while t < sec - 0.8:                # lapping
		d = r.uniform(0.9, 1.9)
		nn = N(d)
		c = r.uniform(420, 900)
		w = morph(noise(r, nn, 120, 6000, -3), lambda tm, f: band_gain(tm, f, [(0, c * 0.6), (d * 0.35, c * 1.6), (d, c * 0.7)], 1.7), 1260)
		pan = r.uniform(-0.9, 0.9)
		g = r.uniform(0.2, 0.6)
		m.add(pk(w * hump(nn, 0, d * 0.3, d, 1.3)), t, g, pan)
		for _i in range(int(r.integers(3, 10))):
			m.add(bubble(r, 330 * 5 ** r.random()), t + d * r.uniform(0.2, 0.75), g * r.uniform(0.15, 0.6), pan + r.uniform(-0.1, 0.1))
		t += r.uniform(0.7, 2.3)
	for k in range(3):                  # trickles from the pipes
		pan, f = r.uniform(-0.8, 0.8), r.uniform(700, 1500)
		bank = [bubble(r, f * 3 ** r.uniform(-0.6, 1)) for _i in range(40)]
		tr = np.sort(r.uniform(0, sec, int(sec * r.uniform(9, 17))))
		for tm in tr:
			m.add(bank[int(r.integers(40))], tm, min(r.pareto(3) * 0.09 + 0.03, 0.4), pan + r.uniform(-0.12, 0.12))
	return out + wrap_space(m.x, "street", 0.12)


@sound("amb_fire", 1, -26, True, 4)
def _(r, v):
	"""Camp fire (mono, placed in the world): breathing flames, embers, snapping sap."""
	sec = 31
	n = N(sec)
	b = np.clip(1 + 0.32 * wander(r, n, 1.6) + 0.22 * wander(r, n, 9), 0.2, 2.2)
	x = noise(r, n, 95, 420, -2) * b * 0.15 + noise(r, n, 350, 5000, -4) * b ** 1.6 * 0.055 + noise(r, n, 3000, 11000, -3) * 0.012 * b
	m = ring_mix(sec, 1)
	t = 0.0
	while t < sec:                      # crackle comes in flurries
		k = int(r.integers(1, 9))
		for _i in range(k):
			tau = r.uniform(0.0006, 0.004)
			f = 900 * 9 ** r.random()
			m.add(burst(r, tau * 6, tau, f * 0.6, min(f * 2, 16000), 0.0002), t + r.exponential(0.09), min(r.pareto(1.9) * 0.14 + 0.05, 1.5))
		t += r.exponential(0.33)
	for _i in range(9):
		p = pk(modal(0.12, np.array([480, 1020, 1900]) * r.uniform(0.7, 1.5), [1, .7, .4], [0.012, 0.008, 0.004]) + 1.2 * burst(r, 0.12, 0.004, 600, 9000, 0.0002))
		m.add(p, r.uniform(0, sec), r.uniform(0.6, 1.6))
	return x + m.x * 0.8


@sound("amb_under", 1, -27, True, 7)
def _(r, v):
	"""Head under water: pressure, slow currents, rising bubbles."""
	sec = 17
	n = N(sec)
	out = np.zeros((n, 2))
	for c in range(2):
		out[:, c] = noise(r, n, 30, 240, -4) * (1 + 0.3 * wander(r, n, 0.8)) * 0.5 + noise(r, n, 200, 900, -5) * 0.12 * (1 + 0.4 * wander(r, n, 1.4))
	m = ring_mix(sec)
	for t in r.uniform(0, sec, 9):
		pan = r.uniform(-0.8, 0.8)
		for i in range(int(r.integers(4, 14))):
			m.add(bubble(r, 180 * 3.4 ** r.random(), None, 0.9), t + i * r.uniform(0.03, 0.07), r.uniform(0.1, 0.5), pan + r.uniform(-0.2, 0.2))
	return out + wrap_space(m.x * 0.6, "hollow", 0.25)


@sound("loop_air", 1, -22, True, 3)
def _(r, v):
	"""Speed in the ears: gliding, falling, swinging on the line."""
	sec = 13
	n = N(sec)
	out = np.zeros((n, 2))
	for c in range(2):
		w = np.clip(1 + 0.28 * wander(r, n, 3) + 0.2 * wander(r, n, 11), 0.2, 2)
		x = noise(r, n, 60, 9000, -2)
		y = morph(x, lambda t, f: np.exp(-0.5 * ((np.log2(np.maximum(f, 20)) - np.log2(520 * np.interp(t, tt(n)[::441], w[::441]) ** 0.7)) / 1.15) ** 2), 1260, True)
		out[:, c] = rms1(y) * w + 0.35 * noise(r, n, 40, 180, -2) * w ** 2
	return out


# Birds: whistles whose pitch and loudness never hold still, set back among the trees.

def whistle(r, points, amps, breath_=0.05, h2=0.06, flutter=0.0, rate=60):
	d = points[-1][0]
	n = N(d)
	f = curve(points, n, True) * (1 + 0.006 * wander(r, n, 40))
	if flutter:
		f = f * (1 + flutter * np.sin(TAU * rate * tt(n) + 2 * r.random()))
	a = curve(amps, n)
	x = tone(f) + h2 * tone(f * 2) + 0.5 * h2 * tone(f * 3)
	return (x + breath_ * noise(r, n, 1500, 8000)) * a * (1 + 0.12 * wander(r, n, 25))


def far(x, near=0.55, wet=0.42):
	return space(lp(x, 8500, 1) * near, "forest", wet, 0.9)


@sound("bird_blackbird", 4, -22)
def _(r, v):
	"""Low fluted phrase, scratchy ending."""
	m = Mix(3.0)
	t = 0.0
	for _i in range(int(r.integers(4, 7))):
		d = r.uniform(0.13, 0.34)
		a, b, c = (r.uniform(1650, 2700) for _k in range(3))
		m.add(whistle(r, [(0, a), (d * 0.5, b), (d, c)], [(0, 0), (0.03, 1), (d * 0.75, 0.8), (d, 0)]), t, r.uniform(0.6, 1))
		t += d + r.uniform(0.02, 0.09)
	for _i in range(int(r.integers(3, 7))):
		d = r.uniform(0.03, 0.07)
		m.add(whistle(r, [(0, r.uniform(3200, 5200)), (d, r.uniform(2800, 5600))], [(0, 0), (0.01, 1), (d, 0)], 0.25, 0.1, 0.1, 140), t, r.uniform(0.15, 0.4))
		t += d + 0.015
	return far(m.x)


@sound("bird_warbler", 4, -23)
def _(r, v):
	"""Falling ripple that gathers speed and ends in a flourish."""
	m = Mix(3.0)
	t, k = 0.0, 0
	f = r.uniform(4300, 5000)
	count = int(r.integers(9, 14))
	for k in range(count):
		d = 0.12 - 0.05 * k / count
		m.add(whistle(r, [(0, f * 1.22), (d * 0.6, f * 0.9), (d, f * 0.82)], [(0, 0), (0.012, 1), (d, 0)]), t, 0.4 + 0.6 * k / count)
		t += d * 1.18
		f *= r.uniform(0.94, 0.975)
	for p in ((0, 2700), (0.07, 4200)), ((0, 3900), (0.16, 2500)):
		m.add(whistle(r, list(p), [(0, 0), (0.02, 1), (p[1][0], 0)]), t, 1.0)
		t += p[1][0] + 0.02
	return far(m.x)


@sound("bird_tit", 4, -23)
def _(r, v):
	"""Two-note seesaw, a little out of breath."""
	m = Mix(2.4)
	hi, lo = r.uniform(4300, 5100), r.uniform(3200, 3700)
	t = 0.0
	for _i in range(int(r.integers(3, 6))):
		a, b = hi * r.uniform(0.97, 1.03), lo * r.uniform(0.97, 1.03)
		m.add(whistle(r, [(0, a * 0.82), (0.018, a * 1.1), (0.05, a * 0.98), (0.095, a * 0.86)], [(0, 0), (0.014, 1), (0.05, 0.55), (0.095, 0)], 0.12, 0.14, 0.02, 95), t, r.uniform(0.8, 1))
		m.add(whistle(r, [(0, b * 1.2), (0.03, b * 0.96), (0.08, b * 1.05), (0.13, b * 0.88)], [(0, 0), (0.02, 0.8), (0.07, 1), (0.13, 0)], 0.12, 0.16, 0.025, 80), t + 0.115, r.uniform(0.7, 0.95))
		t += r.uniform(0.27, 0.31)
	return far(m.x)


@sound("bird_dove", 3, -24)
def _(r, v):
	"""Wood dove: soft, throaty, five beats."""
	m = Mix(3.2)
	f = r.uniform(400, 460)
	t = 0.0
	for d, k in ((0.24, 1.0), (0.5, 1.09), (0.42, 1.02), (0.2, 0.96), (0.26, 0.95)):
		m.add(whistle(r, [(0, f * k * 0.93), (d * 0.3, f * k), (d, f * k * 0.92)], [(0, 0), (0.06, 1), (d * 0.7, 0.8), (d, 0)], 0.06, 0.16, 0.012, 24), t, 1.0)
		t += d + r.uniform(0.07, 0.11)
	return far(lp(m.x, 1500), 0.55, 0.5)


@sound("bird_crow", 3, -23)
def _(r, v):
	"""Crows over the towers, far off."""
	m = Mix(2.8)
	t = 0.0
	for _i in range(int(r.integers(2, 4))):
		d = r.uniform(0.24, 0.34)
		f = r.uniform(420, 500)
		m.add(beast_voice(r, d, [(0, f), (d * 0.3, f * 1.15), (d, f * 0.8)], [(0, 0), (0.03, 1), (d * 0.7, 0.8), (d, 0)], 0.09, [(0, 0.5), (d * 0.3, 1), (d, 0.4)], 1.0, 0.7, 0.9, 2.5), t, r.uniform(0.7, 1))
		t += d + r.uniform(0.2, 0.42)
	return space(lp(m.x, 3400), "valley", 0.5, 1.6)


@sound("bird_drum", 2, -25)
def _(r, v):
	"""Woodpecker on a dead trunk."""
	m = Mix(1.2)
	f = r.uniform(620, 860)
	t, gap = 0.0, 0.047
	for i in range(int(r.integers(13, 19))):
		m.add(wood_tap(r, f * r.uniform(0.99, 1.01), 0.016, 0.3), t, 0.4 + 0.6 * math.sin(math.pi * min(1, (i + 2) / 10)))
		t += gap
		gap *= 1.012
	return far(m.x, 0.5, 0.5)


@sound("bird_flutter", 3, -23)
def _(r, v):
	"""Something small leaves a branch."""
	d = 1.1
	m = Mix(d)
	t, i = 0.0, 0
	while t < 0.9:
		g = math.exp(-t / 0.4)
		m.add(burst(r, 0.07, 0.013, 260, 3600, 0.007, -3), t, g * r.uniform(0.7, 1))
		t += r.uniform(0.048, 0.062)
	m.add(pk(rustle(r, 0.5, perc(N(0.5), 0.1, 0.01), 900, 1800, 8500)), 0, 0.5)
	return space(m.x, "forest", 0.2, 0.5)


@sound("far_metal", 4, -24)
def _(r, v):
	"""A girder shifts somewhere in the towers."""
	d = r.uniform(1.8, 3.0)
	b = r.uniform(85, 170)
	x = creak(r, d, [(0, r.uniform(10, 18)), (d * 0.5, r.uniform(26, 60)), (d, r.uniform(8, 20))], b * np.array([1, 2.13, 3.41, 5.23, 7.7, 11.3, 14.9]), 0.12, 0.3)
	m = Mix(d + 0.6).add(x, 0, 1.0)
	if v % 2 == 0:
		m.add(girder(r, 0.4, b * 2, 1.2), d * 0.8, 0.4)
	return space(lp(warp(r, m.x, 0.05, 1.1), 2600), "hollow", 0.55, 2.4)


@sound("far_stone", 4, -25)
def _(r, v):
	"""Concrete crumbling: a few chips, then a slab settles."""
	d = 2.0
	m = Mix(d)
	m.add(debris(r, d, int(r.integers(9, 20)), 0, 1.4, 320, 2400, 0.6), 0)
	if v % 2:
		m.add(pk(lp(boom(r, 0.8, 0.8, 1), 380)), r.uniform(0.2, 0.7), 0.6)
	return space(lp(m.x, 3600), "hollow", 0.4, 1.8)


@sound("frog", 4, -25)
def _(r, v):
	"""Pond voices by the basin."""
	m = Mix(1.6)
	t = 0.0
	f = r.uniform(62, 90)
	for _i in range(int(r.integers(1, 4))):
		d = r.uniform(0.18, 0.32)
		m.add(beast_voice(r, d, [(0, f), (d, f * 1.25)], [(0, 0), (0.03, 1), (d * 0.7, 0.9), (d, 0)], 0.10, [(0, 0.3), (d * 0.6, 0.7), (d, 0.2)], 0.4, 0.2, 0.2, 1.8, (1.0,), 3800), t, 1.0)
		t += d + r.uniform(0.1, 0.24)
	return space(m.x, "street", 0.2, 0.6)


@sound("fish", 3, -25)
def _(r, v):
	return space(splash(r, 0.6, 0.65, 12), "street", 0.2, 0.6)


@sound("bee", 3, -28)
def _(r, v):
	"""A bumblebee passes by."""
	d = r.uniform(1.8, 2.6)
	n = N(d)
	f = r.uniform(175, 215) * curve([(0, 1.05), (d * 0.45, 1.02), (d * 0.6, 0.95), (d, 0.93)], n) * (1 + 0.02 * wander(r, n, 6))
	x = lp(saw(f) + 0.5 * saw(f * 2.01), 2600) * (1 + 0.3 * wander(r, n, 20))
	return pk(hp(x, 180) * hump(n, 0, d * 0.5, d, 1.8))


# ================================================================ rendering

def path_of(name, v, out):
	return os.path.join(out, "%s-%d.ogg" % (name, v))


def encode(x, path, q):
	ch = 1 if x.ndim == 1 else 2
	cmd = ["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(ch), "-i", "-", "-c:a", "libvorbis", "-q:a", str(q), "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", path]
	subprocess.run(cmd, input=x.astype("<f4").tobytes(), check=True)


def decode(path):
	p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=channels", "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
	ch = int(p.stdout.strip().split(",")[0])
	raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
	x = np.frombuffer(raw, "<f4").astype(float)
	return x.reshape(-1, 2) if ch == 2 else x


def render(job):
	name, v, out = job
	t0 = time.time()
	everything()
	d = RECIPES[name]
	x = d["fn"](seed("%s-%d" % (name, v)), v)
	if not np.all(np.isfinite(x)):
		raise ValueError("%s-%d: not finite" % (name, v))
	y = finish(x, d["loud"], loop=d["loop"], passage=d["passage"])
	if d["loop"] and not name.startswith("mus_"):
		y = quiet_joint(y)
	path = path_of(name, v, out)
	encode(y, path, d["q"])
	over = true_peak(decode(path)) + 1.1             # the codec may push a peak above what was given to it
	if over > 0:
		encode(limiter(y, 10.0 ** ((-1.6 - over) / 20.0)), path, d["q"])
	return name, v, time.time() - t0


def db(x):
	return 20 * math.log10(max(x, 1e-9))


def true_peak(x):
	"""dBTP: the peak between the samples, four times oversampled around the loudest places."""
	y = x if x.ndim == 2 else x[:, None]
	a = np.abs(y).max(1)
	best = a.max()
	for i in np.argsort(a[::16])[-40:] * 16 if len(a) > 4096 else [len(a) // 2]:
		seg = y[max(0, i - 1500):i + 1500]
		best = max(best, np.abs(signal.resample_poly(seg, 4, 1, axis=0)).max())
	return db(best)


def measure(job):
	"""Levels of a decoded file: what the player really gets."""
	name, v, out = job
	everything()
	x = decode(path_of(name, v, out))
	d = RECIPES[name]
	m = x if x.ndim == 1 else x.mean(1)
	a = np.abs(x) if x.ndim == 1 else np.abs(x).max(1)
	res = dict(name=name, v=v, sec=len(x) / SR, ch=x.ndim, size=os.path.getsize(path_of(name, v, out)), peak=db(a.max()), true=true_peak(x), rms=db(np.sqrt(np.mean(x ** 2))),
		loud=integrated(x) if d["loop"] or d["passage"] else loudness(x), dc=abs(float(m.mean())), clip=int((a >= 0.999).sum()))
	k = max(8192, 1)
	f, p = signal.welch(m, SR, nperseg=min(k, len(m)))
	res["centroid"] = float((f * p).sum() / p.sum())
	res["tonal"] = float(np.sort(p)[-4:].sum() / p.sum())        # share of the energy in the four strongest bins
	res["onset"] = float(np.nonzero(a > a.max() * 0.1)[0][0] / SR * 1000)
	bands = np.array([p[(f >= lo) & (f < lo * 2 ** 0.5)].sum() for lo in 50 * 2 ** (np.arange(17) * 0.5)])
	res["bands"] = 10 * np.log10(bands / bands.sum() + 1e-6)
	if d["loop"]:
		n = len(m)
		w = N(0.02)
		join = np.concatenate([m[n - w:], m[:w]])
		step = np.abs(np.diff(join))
		usual = np.percentile(np.abs(np.diff(m[:n])), 99.9)
		res["seam"] = float(step[w - 2:w + 1].max() / usual)
		h = N(0.2)
		lev = 10 * np.log10(np.mean(m[:n // h * h].reshape(-1, h) ** 2, axis=1) + 1e-9)
		steps = np.abs(np.diff(lev))
		res["seam_db"] = abs(lev[0] - lev[-1])
		res["seam_rank"] = float((steps < res["seam_db"]).mean())
	return res


def calm():
	"""Stay out of the way of whoever is using the computer."""
	if os.name == "nt":
		import ctypes
		ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)


def workers():
	return max(2, min(5, (os.cpu_count() or 4) // 3))            # the machine is shared


def check(jobs):
	with ProcessPoolExecutor(workers(), initializer=calm) as pool:
		rows = list(pool.map(measure, jobs))
	print("%-26s %6s %2s %6s %7s %7s %7s %6s %7s %6s" % ("file", "sec", "ch", "KB", "dBTP", "rms", "LUFS", "tonal", "centre", "onset"))
	bad = []
	groups = {}
	for m in rows:
		tag = "%s-%d" % (m["name"], m["v"])
		extra = "  seam %.2f, level step %.1f dB (above %.0f %% of the steps inside)" % (m["seam"], m["seam_db"], 100 * m["seam_rank"]) if "seam" in m else ""
		print("%-26s %6.2f %2d %6.1f %7.1f %7.1f %7.1f %6.2f %7.0f %6.1f%s" % (tag, m["sec"], m["ch"], m["size"] / 1024, m["true"], m["rms"], m["loud"], m["tonal"], m["centroid"], m["onset"], extra))
		if m["clip"] or m["true"] > -1.0:
			bad.append(tag + " peak")
		if m["dc"] > 0.003:
			bad.append(tag + " dc")
		if abs(m["loud"] - RECIPES[m["name"]]["loud"]) > 2.0:
			bad.append("%s loudness %.1f (target %.1f)" % (tag, m["loud"], RECIPES[m["name"]]["loud"]))
		if m.get("seam", 0) > 1.0 or m.get("seam_rank", 0) > 0.995:
			bad.append(tag + " seam")
		groups.setdefault(m["name"], []).append(m)
	print("\nvariants: mean spectral distance (dB) and duration spread")
	for name, g in groups.items():
		if len(g) > 1:
			ds = [np.sqrt(np.mean((a["bands"] - b["bands"]) ** 2)) for i, a in enumerate(g) for b in g[i + 1:]]
			print("  %-24s %4.1f dB  %.2f-%.2f s" % (name, np.mean(ds), min(m["sec"] for m in g), max(m["sec"] for m in g)))
			if np.mean(ds) < 0.8:
				bad.append(name + " variants too close")
	total = sum(m["size"] for m in rows)
	print("\n%d files, %.2f MB" % (len(rows), total / 1048576))
	print("PROBLEMS: " + ("; ".join(bad) if bad else "none"))


def picture(job):
	"""Spectrogram tile as an RGB array: 40 Hz to 16 kHz on a log axis, waveform below."""
	name, v, out = job
	w, h, hw = 420, 220, 44
	x = decode(path_of(name, v, out))
	x = x if x.ndim == 1 else x.mean(1)
	img = np.zeros((h + hw, w, 3))
	edges = np.linspace(0, len(x), w + 1).astype(int)
	freqs = np.geomspace(16000, 40, h)
	db_ = np.full((h, w), -120.0)
	for nfft, lo, hi in ((4096, 0, 700), (1024, 700, 20000)):       # fine pitch below, fine time above
		win = signal.get_window("hann", nfft)
		y = np.concatenate([np.zeros(nfft // 2), x, np.zeros(nfft)])
		cols = np.stack([y[c:c + nfft] for c in ((edges[:-1] + edges[1:]) // 2)])
		m = np.abs(np.fft.rfft(cols * win, axis=1)) / win.sum() * 2
		rows = (freqs >= lo) & (freqs < hi)
		k = freqs[rows] * nfft / SR
		i = k.astype(int)
		db_[rows] = 20 * np.log10(np.maximum((m[:, i] * (1 - (k - i)) + m[:, i + 1] * (k - i)).T, 1e-7))
	z = np.clip((db_ + 100) / 80, 0, 1)
	pal = np.array([[0, 0, 4], [60, 15, 110], [150, 40, 120], [235, 90, 80], [253, 175, 110], [252, 253, 190]], float)
	for c in range(3):
		img[:h, :, c] = np.interp(z, np.linspace(0, 1, 6), pal[:, c])
	for f in (100, 1000, 10000):
		img[int(np.argmin(np.abs(freqs - f))), ::6] = 170
	for i in range(w):
		seg = x[edges[i]:max(edges[i + 1], edges[i] + 1)]
		img[h + int(hw / 2 * (1 - min(1, seg.max()))):h + 1 + int((hw - 1) / 2 * (1 + min(1, -seg.min()))), i] = (120, 200, 170)
	return img.astype(np.uint8)


def sheet(jobs, folder):
	"""Contact sheets to look at, sixteen files each."""
	os.makedirs(folder, exist_ok=True)
	with ProcessPoolExecutor(workers(), initializer=calm) as pool:
		tiles = list(pool.map(picture, jobs))
	for i in range(0, len(jobs), 16):
		part, names = tiles[i:i + 16], jobs[i:i + 16]
		rows = (len(part) + 3) // 4
		page = np.zeros((rows * 288, 4 * 430, 3), np.uint8)
		text = []
		for k, (t, j) in enumerate(zip(part, names)):
			y, x = k // 4 * 288, k % 4 * 430
			page[y + 20:y + 20 + t.shape[0], x:x + t.shape[1]] = t
			text.append("drawtext=fontfile='C\\:/Windows/Fonts/consola.ttf':text='%s-%d':fontcolor=white:fontsize=15:x=%d:y=%d" % (j[0], j[1], x + 2, y + 3))
		png = os.path.join(folder, "sheet%02d.png" % (i // 16 + 1))
		subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (page.shape[1], page.shape[0]), "-i", "-", "-vf", ",".join(text), "-frames:v", "1", png], input=page.tobytes(), check=True)
		print(png.replace(os.sep, "/"))


def main():
	args = sys.argv[1:]
	out = OUT
	mode, folder = "render", ""
	names = []
	first = 99
	while args:
		a = args.pop(0)
		if a == "--out":
			out = args.pop(0)
		elif a == "--check":
			mode = "check"
		elif a == "--sheet":
			mode, folder = "sheet", args.pop(0)
		elif a == "--first":
			first = int(args.pop(0))
		else:
			names.append(a)
	everything()
	jobs = [(n, v, out) for n, v in file_list(names) if v <= first]
	if not jobs:
		sys.exit("no such sound: " + " ".join(names))
	if mode == "check":
		return check(jobs)
	if mode == "sheet":
		return sheet(jobs, folder)
	os.makedirs(out, exist_ok=True)
	open(os.path.join(out, ".gdignore"), "a").close()        # raw files, read at run time: no editor import
	t0 = time.time()
	jobs.sort(key=lambda j: (not j[0].startswith("mus_"), not RECIPES[j[0]]["loop"]))
	slow, failed = [], []
	with ProcessPoolExecutor(workers(), initializer=calm) as pool:
		todo = {pool.submit(render, j): j for j in jobs}
		for f in as_completed(todo):
			try:
				slow.append(f.result())
			except Exception as e:
				failed.append("%s-%d: %r" % (todo[f][0], todo[f][1], e))
	slow.sort(key=lambda s: -s[2])
	print("%d files in %.1f s; slowest: %s" % (len(slow), time.time() - t0, ", ".join("%s-%d %.1fs" % s for s in slow[:6])))
	for e in failed:
		print("FAILED", e)
	sys.exit(1 if failed else 0)


if __name__ == "__main__":
	import sounds                    # the module the other notebooks know, not this copy of it
	sounds.main()
