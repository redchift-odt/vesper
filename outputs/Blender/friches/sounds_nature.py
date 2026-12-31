"""Les Friches: weather, wind, water, the night and its animals. Read sounds.py first.

Beds are loops of forty seconds to a minute. Those of the forest, the surf, the high moor, the rain, the canal and
the crickets start from field recordings given to the public domain (CC0, list in friches/sfx/CREDITS_SON.md,
fetched by sounds_fetch.py into work/cc0); everything else is made here."""
import functools, glob, math, os, subprocess
import numpy as np
from scipy import ndimage, signal
from sounds import *
from sounds import RECIPES, sound

FIELD = os.path.normpath(os.path.join(HERE, "..", "..", "..", "work", "cc0"))


@functools.lru_cache(8)
def field(path, at, d, ch=2):
	"""Seconds `at` to `at + d` of a recording, as floats."""
	found = glob.glob(os.path.join(FIELD, path))
	if not found:
		raise FileNotFoundError("%s: run sounds_fetch.py" % path)
	raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(at), "-t", str(d + 0.2), "-i", found[0], "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
	x = np.frombuffer(raw, "<f4").astype(float)
	return (x.reshape(-1, 2) if ch == 2 else x)[:N(d)]


def circle(x, fade):
	"""Bend a recording into a loop: its last seconds melt into its first ones, at constant power."""
	k = N(fade)
	n = len(x) - k
	t = np.linspace(0, np.pi / 2, k)
	a, b = np.sin(t), np.cos(t)
	if x.ndim == 2:
		a, b = a[:, None], b[:, None]
	y = x[:n].copy()
	y[:k] = y[:k] * a + x[n:] * b
	return y


def tint(x, points):
	"""Static equaliser on the circle: (Hz, dB) points joined on a log axis."""
	n = len(x)
	f = np.maximum(np.fft.rfftfreq(n, 1.0 / SR), 1.0)
	g = 10 ** (np.interp(np.log(f), np.log([p[0] for p in points]), [p[1] for p in points]) / 20)
	return np.fft.irfft(np.fft.rfft(x, axis=0) * (g if x.ndim == 1 else g[:, None]), n, axis=0)


def calm_peaks(x, db_over=9.0, window=0.4):
	"""Hold back what stands far above the rest (a car door, a bird on the microphone)."""
	p = (x ** 2).reshape(len(x), -1).mean(1)
	e = np.sqrt(ndimage.uniform_filter1d(p, N(window), mode="wrap") + 1e-12)
	top = np.median(e) * 10 ** (db_over / 20)
	g = ndimage.uniform_filter1d(np.minimum(1.0, top / e), N(window), mode="wrap")
	return x * (g if x.ndim == 1 else g[:, None])


def smooth(x, seconds):
	"""Slow outline of a signal on the circle: three moving averages."""
	for _i in range(3):
		x = ndimage.uniform_filter1d(x, N(seconds), axis=0, mode="wrap")
	return x


def level(x):
	return x / np.sqrt(np.mean(x ** 2) + 1e-15)


def tame(x, crest=15.0):
	"""A bed has no surprises: nothing rises more than `crest` dB above its mean power."""
	k = N(0.01)
	top = np.sqrt(np.mean(x ** 2)) * 10 ** (crest / 20)
	return limiter(np.concatenate([x[-k:], x, x[:k]]), top)[k:-k]


def slope(r, n, lo, hi, tilt=-3.0, edge=1):
	"""Coloured noise with soft shoulders, as air and distance make them. `noise` alone stops dead at its limits."""
	x = np.pad(noise(r, n, lo * 0.25, min(hi * 2.5, 18000), tilt), (N(0.2), 0), mode="wrap")
	return hp(lp(x, hi, edge), lo, edge)[N(0.2):]


def two(make):
	return np.stack([make(), make()], 1)


def drops(r, m, rate, bank, sec, size=(0.05, 0.9), spread=0.9, pulse=None):
	"""Rain falling one drop at a time: random moments, few big ones. pulse: strength over time (array)."""
	for _i in range(int(sec * rate)):
		t = r.uniform(0, sec)
		if pulse is not None and r.random() > pulse[int(t * SR) % len(pulse)]:
			continue
		m.add(bank[int(r.integers(len(bank)))], t, min(size[0] + r.pareto(2.6) * 0.16, size[1]), r.uniform(-spread, spread))


def leaf_drop(r):
	f = r.uniform(900, 3200)
	return pk(burst(r, 0.05, r.uniform(0.002, 0.006), f * 0.6, f * 2.6, 0.0004, -2) + 0.5 * modal(0.05, [f * 0.45, f * 0.8], [1, 0.5], [0.006, 0.004]))


def pool_drop(r, f=None):
	f = f or 500 * 4 ** r.random()
	return pk(0.35 * np.pad(burst(r, 0.02, 0.002, 2500, 9000, 0.0002), (0, N(0.14)))[:N(0.16)] + np.pad(bubble(r, f, 0.1, r.uniform(0.4, 1.0)), (N(0.006), N(0.2)))[:N(0.16)])


# ================================================================ beds: the seven lands

@sound("amb_forest", 1, -30, True, 3)
def _(r, v):
	"""The mother forest: a high slow breath, trunks that lean on each other, leaves letting go."""
	sec = 54
	n = N(sec)
	x = calm_peaks(circle(field("son_oga_australwaves/*/08_*.mp3", 24, sec + 6), 6))
	x = level(tint(x, [(40, -30), (90, -16), (220, -5), (600, 0), (2500, 4), (6000, 7), (9000, 3), (14000, -8)]))
	g = gusts(r, n, 0.35, 0.10)
	canopy = np.stack([level(noise(r, n, 380, 7000, -3.5)) * g ** 1.5 * (1 + 0.15 * wander(r, n, 1.2)) for _c in range(2)], 1)
	m = ring_mix(sec)
	creak_ = field("son_oga_creak/tree_creak.flac", 0, 4, 1)
	for k, (a, b) in enumerate(((0.55, 1.7), (3.05, 3.5), (0.1, 0.75), (2.9, 3.5))):
		y = hp(creak_[N(a):N(b)], 160) * np.hanning(N(b) - N(a)) ** 0.3
		y = signal.resample_poly(y, int(r.integers(12, 19)), 10)
		m.add(lp(pk(y), 1900), sec * (k + r.uniform(0.2, 0.8)) / 4, r.uniform(0.25, 0.55), r.uniform(-0.9, 0.9))
	for t in r.uniform(0, sec, 26):                 # a leaf comes down through the others
		pan, at = r.uniform(-0.9, 0.9), t
		for _i in range(int(r.integers(2, 6))):
			m.add(leaf_drop(r), at, r.uniform(0.03, 0.12), pan)
			at += r.uniform(0.08, 0.4)
	return tame(0.75 * tame(x, 11) + 0.5 * canopy + wrap_space(m.x, "forest", 0.9) * 1.2)


@sound("amb_marsh", 1, -31, True, 3)
def _(r, v):
	"""The drowned glasshouses: still water, reeds that brush, bubbles from the mud, drops from the frames."""
	sec = 52
	n = N(sec)
	g = gusts(r, n, 0.12, 0.13)
	out = np.zeros((n, 2))
	for c in range(2):
		gc = np.clip(g * (1 + 0.2 * wander(r, n, 0.7)), 0, 2)
		stems = morph(noise(r, n, 700, 9000, -2), lambda t, f: np.exp(-0.5 * ((np.log2(np.maximum(f, 20)) - np.log2(2200 + 1800 * np.interp(t, tt(n)[::441], gc[::441]))) / 0.7) ** 2), 1260, True)
		grain = np.clip(1 + 0.8 * ndimage.gaussian_filter1d(r.standard_normal(n), 60, mode="wrap") * 15, 0, 4)
		out[:, c] += level(stems) * gc ** 2.0 * grain * 0.32 + level(noise(r, n, 120, 700, -4)) * (0.22 + 0.10 * gc)
	still = circle(field("son_oga_park/park_ambience_river.wav", 60, sec + 5), 5)
	out += level(tint(still, [(60, -30), (180, -8), (500, 0), (1200, -4), (3000, -14), (9000, -30)])) * 0.28
	m = ring_mix(sec)
	bank = [pool_drop(r) for _i in range(18)]
	for _k in range(7):                              # each leak keeps its own clock
		period, pan, b, vol = r.uniform(1.7, 6.5), r.uniform(-0.95, 0.95), bank[int(r.integers(18))], r.uniform(0.15, 0.7)
		t = r.uniform(0, period)
		while t < sec:
			m.add(b, t, vol * r.uniform(0.7, 1.0), pan)
			t += period * r.uniform(0.9, 1.1)
	for t in r.uniform(0, sec, 8):                   # marsh gas
		pan = r.uniform(-0.8, 0.8)
		for i in range(int(r.integers(3, 9))):
			m.add(bubble(r, 190 * 2.6 ** r.random(), None, 0.8), t + i * r.uniform(0.05, 0.12), r.uniform(0.1, 0.4), pan)
	for t in r.uniform(0, sec, 9):                   # small swell against a wall
		d = r.uniform(1.2, 2.4)
		w = noise(r, N(d), 200, 1500, -4) * hump(N(d), 0, d * 0.4, d, 1.4)
		m.add(pk(w), t, r.uniform(0.1, 0.3), r.uniform(-0.8, 0.8))
	return out + wrap_space(m.x, "hollow", 0.35) * 1.1


@sound("amb_surf_near", 1, -27, True, 4)
def _(r, v):
	"""Port Azur, at the water's edge: waves break, spread and draw the shingle back."""
	sec = 58
	x = circle(field("son_oga_australwaves/*/05_*.mp3", 96, sec + 6), 6)
	x = tint(x, [(35, -24), (80, -8), (200, 0), (4000, 0), (9000, 2), (15000, -4)])
	e = np.sqrt(ndimage.uniform_filter1d((x ** 2).mean(1), N(0.9), mode="wrap"))
	e = np.clip(e / e.mean(), 0.3, 2.2)
	return level(x) * (e ** 0.55)[:, None]            # a little more life between two waves


@sound("amb_surf_far", 1, -30, True, 2)
def _(r, v):
	"""The same sea from the hills: a long low breath, no detail."""
	sec = 56
	n = N(sec)
	x = circle(field("son_oga_australwaves/*/05_*.mp3", 250, sec + 7), 7)
	x = level(tint(x, [(35, -20), (70, -4), (160, 0), (420, 0), (900, -9), (2000, -20), (6000, -42)]))
	y = wrap_space(x * 0.6, "valley", 0.9)
	slow = 1 + 0.38 * np.sin(TAU * 6 * tt(n) / sec + 0.5 * wander(r, n, 0.05)) + 0.15 * wander(r, n, 0.14)
	return y * np.clip(slow, 0.3, 2)[:, None]


@sound("amb_moor", 1, -29, True, 2)
def _(r, v):
	"""The high moor: long wind with nothing to stop it, dry grass combed flat, a wire that hums at times."""
	sec = 58
	n = N(sec)
	x = circle(field("son_oga_arwen/*.flac", 64, sec + 7), 7)
	x = level(tint(x, [(40, -26), (90, -10), (200, -2), (500, 0), (2000, 3), (6000, 4), (14000, -6)]))
	g = np.sqrt(smooth((x ** 2).mean(1), 0.6))
	g = np.clip(g / g.mean(), 0.2, 2.5)
	out = x * 0.8
	for c in range(2):
		hiss = level(noise(r, n, 1800, 9500, -2.5)) * np.clip(np.roll(g, N(0.12 * (c + 1))) - 0.45, 0, 2) ** 1.7
		out[:, c] += 0.20 * hiss * (1 + 0.25 * wander(r, n, 5))
	for f0 in (212.0, 331.0):                        # fence wires: a breathy band, never a tone
		bend = wander(r, n, 0.15)
		y = morph(noise(r, n, 100, 1800, 0), lambda t, f: np.exp(-0.5 * ((f - f0 * (1 + 0.06 * np.interp(t, tt(n)[::441], bend[::441]))) / (0.07 * f0)) ** 2), 4200, True)
		out += stereo(level(y) * np.clip(g - 0.9, 0, 1.5) ** 1.5 * 0.16, r.uniform(-0.7, 0.7))
	return tame(out, 14)


@sound("amb_rust", 1, -30, True, 3)
def _(r, v):
	"""The valley of rust: wind across chimney mouths, steam leaking far away, plates that cool and tick."""
	sec = 56
	n = N(sec)
	g = gusts(r, n, 0.22, 0.10)
	out = two(lambda: level(noise(r, n, 60, 480, -4)) * (0.22 + 0.30 * g) + level(slope(r, n, 420, 2600, -3.5)) * (0.05 + 0.20 * g ** 1.6))
	for k in range(5):                               # chimneys: open pipes, first and third overtone
		f0 = r.uniform(58, 135)
		bend, e = wander(r, n, 0.10), np.clip(wander(r, n, 0.07) + 0.35, 0, 2.0) * g ** 1.4

		def pipe(t, f, f0=f0, bend=bend):
			c = f0 * (1 + 0.025 * np.interp(t, tt(n)[::441], bend[::441]))
			return sum(a * np.exp(-0.5 * ((f - h * c) / (0.045 * h * f0 + 5)) ** 2) for h, a in ((1, 1.0), (2, 0.5), (3, 0.32), (5, 0.12)))
		y = level(morph(noise(r, n, 40, 1500, 0), pipe, 6300, True))
		out += stereo(y * e * 0.42, -0.85 + 0.42 * k)
	m = ring_mix(sec)
	for t in np.arange(5) * sec / 5 + r.uniform(0, 7, 5):      # steam
		d = r.uniform(2.5, 6.0)
		y = slope(r, N(d), 1300, 5200, -3, 2) * hump(N(d), 0, d * 0.25, d, 1.2) * (1 + 0.25 * wander(r, N(d), 9))
		m.add(level(y), t, r.uniform(0.02, 0.05), r.uniform(-0.9, 0.9))
	for _k in range(5):                              # cooling plates: ticks that space out
		f, pan, t, gap = r.uniform(700, 2100), r.uniform(-0.9, 0.9), r.uniform(0, sec), r.uniform(0.12, 0.3)
		for _i in range(int(r.integers(5, 11))):
			y = modal(0.35, f * np.array([1, 1.52, 2.31, 3.4]) * r.uniform(0.98, 1.02), [1, 0.6, 0.4, 0.2], np.array([0.05, 0.035, 0.02, 0.012]))
			m.add(pk(y), t, r.uniform(0.04, 0.15), pan)
			t += gap
			gap *= r.uniform(1.05, 1.5)
	for t in r.uniform(0, sec, 4):                   # a beam shifts
		b = r.uniform(62, 110)
		y = creak(r, 2.4, [(0, 8), (1.0, r.uniform(18, 34)), (2.4, 7)], b * np.array([1, 2.13, 3.4, 5.2, 7.7]), 0.16, 0.3)
		m.add(lp(y, 900), t, r.uniform(0.2, 0.45), r.uniform(-0.7, 0.7))
	return out * 0.8 + wrap_space(m.x, "hollow", 0.9)


@sound("amb_canal", 1, -30, True, 3)
def _(r, v):
	"""The canal of the village: a small clear current along the quays, a boat that rocks."""
	sec = 48
	x = circle(field("son_oga_park/park_ambience_river.wav", 180, sec + 5), 5)
	x = level(tint(x, [(60, -30), (160, -12), (400, -2), (1500, 0), (5000, -5), (9000, -14), (14000, -30)]))
	n = len(x)
	x = x * np.clip(1 + 0.22 * np.stack([wander(r, n, 0.35), wander(r, n, 0.35)], 1), 0.3, 2)
	m = ring_mix(sec)
	lap = field("son_oga_vistula/*.mp3", 20, 60)
	for _k in range(11):                             # ripples on the quay
		d = r.uniform(1.1, 2.2)
		a = r.uniform(0, 57)
		y = hp(lap[N(a):N(a) + N(d)], 220) * hump(N(d), 0, d * 0.35, d, 1.2)[:, None]
		m.x[(int(r.uniform(0, sec) * SR) + np.arange(len(y))) % n] += pk(y) * r.uniform(0.6, 1.3)
	for t in r.uniform(0, sec, 26):
		m.add(bubble(r, 380 * 4 ** r.random()), t, r.uniform(0.1, 0.5), r.uniform(-0.8, 0.8))
	for t in np.arange(4) * sec / 4 + r.uniform(0, 8, 4):      # mooring rope and hull
		y = creak(r, 1.3, [(0, 14), (0.6, r.uniform(26, 40)), (1.3, 12)], r.uniform(210, 320) * np.array([1, 1.9, 3.1, 4.4]), 0.02, 0.3)
		m.add(lp(y, 1700), t, r.uniform(0.15, 0.35), r.uniform(-0.6, 0.6))
	return x * 0.62 + wrap_space(m.x, "street", 0.25) * 0.9


# ================================================================ night and dawn

@sound("amb_night", 1, -31, True, 3)
def _(r, v):
	"""Night: crickets near and far, each with its own pulse, over a river of small sounds."""
	sec = 57
	n = N(sec)
	out = np.zeros((n, 2))
	base = circle(field("son_oga_australwaves/*/09_*.mp3", 70, sec + 6), 6)
	out += level(tint(base, [(60, -40), (150, -24), (400, -12), (1200, -4), (2400, -4), (3400, -20), (7600, -34), (9500, -30), (15000, -30)])) * 0.42
	one = tint(field("son_oga_crickets/*.wav", 0, 19.5, 1), [(300, -60), (1600, -30), (2600, 0), (6500, 0), (12000, -20)])
	m = ring_mix(sec)
	for k, (g, pan, num, cut) in enumerate(((0.55, -0.7, 100, 9000), (0.38, 0.75, 91, 7000), (0.26, 0.15, 108, 5200), (0.20, -0.25, 97, 4600), (0.16, 0.95, 104, 4300))):
		y = lp(signal.resample_poly(np.roll(one, int(r.integers(len(one)))), num, 100), cut, 1)
		y = np.tile(y, 4)[:n]
		rest = np.clip(smooth((wander(r, n, 0.09) > -0.35).astype(float), 0.8), 0, 1)       # singers rest
		m.add(level(y) * rest, 0, g, pan)
	for _k in range(5):                              # other crickets, lower and drier, in short trills
		f, pan, g = r.uniform(2700, 3500), r.uniform(-0.95, 0.95), r.uniform(0.10, 0.28)
		pulses, rate = int(r.integers(3, 5)), r.uniform(26, 36)
		d = pulses / rate + 0.03
		ph = np.arange(N(d)) / SR * rate
		e = np.where(ph < pulses, np.sin(np.pi * (ph % 1.0)) ** 1.3, 0)
		t, gap = r.uniform(0, 3), r.uniform(0.55, 1.1)
		while t < sec - 0.5:
			y = tone(f * r.uniform(0.996, 1.004) * (1 + 0.006 * np.sin(TAU * rate * tt(N(d))))) + 0.25 * noise(r, N(d), f * 0.85, f * 1.15)
			m.add(y * e, t, g * r.uniform(0.7, 1), pan)
			t += gap * r.uniform(0.9, 1.15) + (r.uniform(2, 7) if r.random() < 0.09 else 0)
	return out + wrap_space(m.x, "forest", 0.35)


@functools.lru_cache(None)
def songs():
	"""Phrases of real birds, cut from one recording."""
	return tuple(hp(field("son_oga_birds/*.ogg", a, b - a, 1), 1500) for a, b in ((1.38, 3.56), (3.56, 4.86), (8.18, 9.7), (12.76, 13.98), (14.84, 17.3), (19.0, 20.32), (25.28, 27.42)))


def singer(r, y, dist):
	"""One bird put at a distance: air eats the highs, the wood answers."""
	y = pk(y) if y.ndim == 1 else pk(y.mean(1))
	k = min(len(y) // 3, N(0.03))
	y = y.copy()
	y[:k] *= np.linspace(0, 1, k)
	y[-k:] *= np.linspace(1, 0, k)
	y = lp(y, 11000 / (1 + 0.9 * dist), 1)
	return space(y / (0.6 + dist), "forest", 0.16 + 0.25 * dist, 1.0)


@sound("bird_song", 6, -23)
def _(r, v):
	"""Small birds of the hedges, recorded."""
	return singer(r, songs()[(0, 1, 2, 4, 5, 6)[v - 1]], 0.8)


@sound("bird_robin", 4, -24)
def _(r, v):
	"""Thin silver phrases that never repeat: high start, trickling end."""
	m = Mix(3.4)
	t = 0.0
	for _i in range(int(r.integers(2, 4))):
		f, d = r.uniform(5200, 7200), r.uniform(0.18, 0.4)
		m.add(whistle(r, [(0, f), (d * 0.4, f * r.uniform(0.96, 1.04)), (d, f * r.uniform(0.8, 0.95))], [(0, 0), (0.05, 0.7), (d * 0.8, 1), (d, 0)], 0.04, 0.02), t, r.uniform(0.35, 0.6))
		t += d + r.uniform(0.01, 0.06)
		rate, f = r.uniform(17, 26), r.uniform(2600, 4400)
		for k in range(int(r.integers(5, 12))):
			d = 0.75 / rate
			a = f * 2 ** r.uniform(-0.25, 0.25)
			m.add(whistle(r, [(0, a * 1.25), (d * 0.5, a), (d, a * r.uniform(0.8, 1.2))], [(0, 0), (d * 0.3, 1), (d, 0)], 0.05, 0.05), t, r.uniform(0.4, 0.9) * (1 - 0.05 * k))
			t += 1.0 / rate
			f *= r.uniform(0.93, 1.02)
		t += r.uniform(0.06, 0.2)
	return far(m.x)


@sound("amb_dawn", 1, -29, True, 3)
def _(r, v):
	"""The chorus before sunrise: some twenty birds, near and far, answering each other from every side."""
	sec = 60
	m = ring_mix(sec)
	air = level(tint(circle(field("son_oga_park/park_ambience_birds.wav", 300, sec + 5), 5), [(300, -60), (900, -34), (1700, -6), (3000, 0), (8000, 0), (12000, -20)]))
	kinds = ["bird_blackbird"] * 4 + ["bird_robin"] * 4 + ["bird_tit"] * 2 + ["bird_warbler"] * 3 + ["bird_dove"] + ["song"] * 6
	for i, kind in enumerate(kinds):
		dist = (0.35, 0.8, 1.5, 2.4)[i % 4] * r.uniform(0.85, 1.2)
		pan = float(np.clip(-1 + 2 * ((i * 0.618) % 1.0) + r.uniform(-0.1, 0.1), -1, 1))
		own = [songs()[(i + k * 3) % 7] if kind == "song" else RECIPES[kind]["fn"](r, 1 + k) for k in range(3)]
		own = [singer(r, y, dist) for y in own]
		own = [y.mean(1) if y.ndim == 2 else y for y in own]
		t, last = r.uniform(0, 5), -1
		while t < sec - 1:
			k = int(r.integers(3))
			k = (k + 1) % 3 if k == last else k
			last = k
			m.add(own[k], t, r.uniform(0.7, 1.0) * (0.4 if kind == "bird_dove" else 0.7 if kind == "song" else 1.0), pan)
			t += len(own[k]) / SR * 0.55 + (r.uniform(1.6, 6.0) if kind != "bird_dove" else r.uniform(7, 14)) + (r.uniform(4, 9) if r.random() < 0.15 else 0)
	return level(m.x) * 0.9 + air * 0.22


# ================================================================ the long summer

def buzz(r, n, f, width, pulses, depth=0.9):
	"""The ribs of a cicada: a narrow burst of noise for every click of its drum. pulses: clicks a second (array)."""
	ph = np.cumsum(np.broadcast_to(pulses, n) * (1 + 0.02 * wander(r, n, 6))) / SR
	am = 1 - depth * (0.5 + 0.5 * np.cos(TAU * ph)) ** 0.7
	return level(noise(r, n, f - width, f + width, 0) + 0.45 * noise(r, n, f * 1.25, f * 1.25 + 2.4 * width, 0) + 0.12 * noise(r, n, f * 0.5, f * 0.5 + width)) * am


def sizzler(r, d, f):
	"""The one that fries in the heat: rises, holds, sinks, all in one rough breath."""
	n = N(d)
	e = curve([(0, 0), (d * 0.22, 0.6), (d * 0.45, 1.0), (d * 0.7, 0.85), (d, 0)], n) ** 1.4
	return buzz(r, n, f, 520, curve([(0, 70), (d * 0.4, 118), (d, 64)], n), 0.6) * e * (1 + 0.12 * wander(r, n, 9))


def sawyer(r, f, count):
	"""The one that saws: a run of slow strokes, then a last long one that falls."""
	stroke = r.uniform(0.62, 0.78)
	d = count * stroke + 2.6
	n = N(d)
	pts, t = [(0, 0)], 0.05
	for k in range(count):
		g = min(1.0, 0.35 + 0.16 * k)
		pts += [(t + 0.05, 0.22 * g), (t + stroke * 0.45, g), (t + stroke * 0.8, 0.30 * g)]
		t += stroke
	pts += [(t + 0.2, 1.0), (t + 0.9, 0.7), (d, 0)]
	e = curve(pts, n)
	fall = curve([(0, 0.97), (0.8, 1.0), (t, 1.0), (d, 0.86)], n)
	x = buzz(r, n, f, 420, 175 * fall, 0.75) * e
	return lp(x, 9000, 1)


def dusk_singer(r, f):
	"""The one of the evening: a quick clear rattle that climbs a little, then dies away, alone among the trunks."""
	count = int(r.integers(16, 26))
	m = Mix(4.0)
	t, gap = 0.0, r.uniform(0.150, 0.170)
	for k in range(count):
		u = k / count
		d = gap * 0.78
		a = f * (0.955 + 0.075 * math.sin(math.pi * min(1, u * 1.25)) - 0.05 * u)
		n = N(d)
		y = (tone(np.linspace(a * 1.012, a * 0.975, n)) + 0.8 * noise(r, n, a * 0.93, a * 1.07) + 0.10 * noise(r, n, a * 1.8, a * 2.2)) * hump(n, 0, d * 0.22, d, 0.8)
		m.add(y, t, math.sin(math.pi * (u * 0.93 + 0.05)) ** 0.8)
		t += gap
		gap *= 0.978
	return m.x


@sound("amb_cicadas", 1, -31, True, 3)
def _(r, v):
	"""Full summer: cicadas in waves. One tree starts, the next one follows, the whole hill joins, then nothing."""
	sec = 60
	n = N(sec)
	m = ring_mix(sec)
	for k in range(11):                              # the hill: far, blurred, in two tides
		tide = (8.0, 38.0)[k % 2] + r.uniform(-5, 7)
		y = lp(sizzler(r, r.uniform(13, 20), r.uniform(4100, 5700)), 6800, 1)
		m.add(y, tide % sec, r.uniform(0.10, 0.24), r.uniform(-1, 1))
	for k, at in enumerate((3.0, 17.0, 26.0, 41.0, 49.0)):      # five neighbours, one after the other
		y = sawyer(r, r.uniform(3900, 4700), int(r.integers(6, 11)))
		m.add(lp(y, 7600 if k % 2 else 5200, 1), at + r.uniform(-1.5, 1.5), (0.34, 0.16, 0.26, 0.13, 0.20)[k], (-0.6, 0.8, 0.25, -0.9, 0.55)[k])
	x = wrap_space(m.x, "forest", 0.55)
	heat = two(lambda: level(slope(r, n, 2500, 8000, -3)) * (1 + 0.3 * wander(r, n, 0.2)))
	return x + heat * 0.010


@sound("cicada", 5, -25, False, 4)
def _(r, v):
	"""One cicada on the next trunk: it notices you a little late."""
	if v <= 3:
		y = sawyer(r, r.uniform(4000, 4800), int(r.integers(5, 9)))
	elif v == 4:
		y = sizzler(r, 8.0, r.uniform(4600, 5600))
	else:                                            # gone: a rattle of wings and a dry cry
		y = Mix(1.2).add(buzz(r, N(0.7), 4300, 700, 210, 0.9) * hump(N(0.7), 0, 0.05, 0.7, 1.5), 0, 1.0).add(pk(burst(r, 0.4, 0.09, 200, 2400, 0.01, -3)), 0.05, 0.5).x
	return space(lp(y, 8500, 1) * 0.6, "forest", 0.3, 0.8)


@sound("amb_evening", 1, -32, True, 3)
def _(r, v):
	"""The sun goes down: the evening cicadas call from tree to tree, each a little apart in pitch, with long rests."""
	sec = 58
	n = N(sec)
	m = ring_mix(sec)
	for k in range(6):
		f = 4150 * 2 ** ((k * 0.23) % 1.0 / 4 - 0.06)
		dist, pan = (0.7, 1.4, 2.2, 1.0, 2.8, 1.8)[k], (-0.5, 0.7, -0.9, 0.2, 0.95, -0.2)[k]
		own = [singer(r, dusk_singer(r, f * r.uniform(0.99, 1.01)), dist) for _i in range(2)]
		t = k * sec / 6 * 0.55 + r.uniform(0, 3)
		end = t + sec - 7
		while t < end:
			y = own[int(r.integers(2))]
			m.add(y if y.ndim == 1 else y.mean(1), t, 1.0, pan)
			t += r.uniform(8.5, 17.0)
	one = tint(field("son_oga_crickets/*.wav", 0, 19.5, 1), [(300, -60), (1600, -30), (2600, 0), (6500, 0), (12000, -20)])
	few = np.tile(lp(one, 5200, 1), 4)[:n] * smooth((wander(r, n, 0.08) > 0.1).astype(float), 1.2)
	return tame(m.x + stereo(level(few), -0.6) * 0.05, 20) + two(lambda: level(slope(r, n, 300, 3000, -4)) * (1 + 0.3 * wander(r, n, 0.2))) * 0.006


# ================================================================ rain

@sound("amb_rain_light", 1, -31, True, 2)
def _(r, v):
	"""Fine rain on leaves: single drops one could count, over a soft veil."""
	sec = 48
	n = N(sec)
	veil = circle(calm_peaks(field("son_oga_rain2/*.ogg", 505, sec + 5), 4), 5)
	veil = level(tint(veil, [(80, -40), (300, -22), (900, -8), (2500, 0), (7000, 3), (12000, -4), (16000, -16)]))
	veil = veil * np.clip(1 + 0.16 * np.stack([wander(r, n, 0.25), wander(r, n, 0.25)], 1), 0.4, 2)
	m = ring_mix(sec)
	drops(r, m, 34, [leaf_drop(r) for _i in range(60)], sec, (0.04, 0.8))
	drops(r, m, 3.5, [pool_drop(r) for _i in range(16)], sec, (0.05, 0.4))
	return tame(veil * 0.5 + wrap_space(m.x, "forest", 0.25) * 0.95, 17)


@sound("amb_rain_heavy", 1, -26, True, 2)
def _(r, v):
	"""The downpour: a wall of water that breathes with the squalls, splashes close by."""
	sec = 54
	n = N(sec)
	x = circle(calm_peaks(field("son_oga_rain2/*.ogg", 330, sec + 6), 5), 6)
	x = level(tint(x, [(40, -26), (100, -9), (300, -2), (1500, 0), (6000, 5), (12000, 4), (16000, -10)]))
	squall = np.clip(1 + 0.30 * wander(r, n, 0.14) + 0.10 * wander(r, n, 0.9), 0.45, 2)
	out = np.zeros((n, 2))
	for c in range(2):
		out[:, c] = x[:, c] * squall + level(noise(r, n, 90, 520, -3)) * 0.22 * squall ** 1.6 + level(noise(r, n, 3500, 13000, -2)) * 0.10 * np.clip(squall - 0.4, 0, 2) ** 2
	m = ring_mix(sec)
	drops(r, m, 60, [leaf_drop(r) for _i in range(50)] + [pool_drop(r) for _i in range(20)], sec, (0.08, 1.2), 0.95, np.clip(squall / 1.6, 0, 1))
	return tame(out * 0.8 + wrap_space(m.x, "forest", 0.15) * 0.75, 14)


@sound("amb_rain_roof", 1, -28, True, 2)
def _(r, v):
	"""Under a roof: drops drum on tiles, boards and concrete, the open air is behind the walls."""
	sec = 46
	n = N(sec)
	squall = np.clip(1 + 0.28 * wander(r, n, 0.16) + 0.12 * wander(r, n, 1.0), 0.4, 2)
	out = two(lambda: level(noise(r, n, 90, 420, -4)) * squall * 0.32 + level(noise(r, n, 300, 1800, -7)) * squall * 0.13)

	def tok():
		f = r.uniform(150, 620)
		y = modal(0.12, f * np.array([1, 1.62, 2.44, 3.7]) * r.uniform(0.94, 1.06, 4), [1, 0.5, 0.3, 0.12], np.array([0.022, 0.014, 0.008, 0.005]) * r.uniform(0.6, 1.3))
		return pk(y + 0.25 * burst(r, 0.12, 0.002, 900, 4200, 0.0004))
	m = ring_mix(sec)
	drops(r, m, 120, [tok() for _i in range(70)], sec, (0.05, 0.9), 0.95, np.clip(squall / 1.7, 0, 1))
	pan, t = 0.6, 0.4                                # one leak, into a bucket
	pail = [pool_drop(r, r.uniform(620, 760)) for _i in range(4)]
	while t < sec:
		m.add(pail[int(r.integers(4))], t, r.uniform(0.35, 0.6), pan)
		t += r.uniform(1.1, 1.5)
	return out + wrap_space(m.x, "room", 0.5) * 0.85 + wrap_space(m.x, "hollow", 0.12) * 0.12


@sound("amb_rain_tin", 1, -28, True, 2)
def _(r, v):
	"""Under sheet iron or glass: bright rattle, gutters that gargle."""
	sec = 44
	n = N(sec)
	g = level(tint(circle(field("son_oga_gutter/*.mp3", 6, sec + 5), 5), [(80, -30), (200, -8), (270, -16), (330, -8), (560, -20), (760, -14), (980, -20), (1150, -8), (2500, 0), (8000, -3), (14000, -16)]))
	squall = np.clip(1 + 0.3 * wander(r, n, 0.17) + 0.1 * wander(r, n, 1.1), 0.4, 2)

	def ping():
		f = r.uniform(420, 1500)
		y = modal(0.2, f * np.sort(r.uniform(1.0, 6.0, 7)), r.uniform(0.3, 1.0, 7) * np.array([1, 1, .8, .7, .5, .4, .3]), r.uniform(0.006, 0.03, 7))
		return pk(y + 0.4 * burst(r, 0.2, 0.0015, 2000, 9000, 0.0002))
	m = ring_mix(sec)
	drops(r, m, 95, [ping() for _i in range(70)], sec, (0.04, 0.8), 0.95, np.clip(squall / 1.7, 0, 1))
	out = two(lambda: level(noise(r, n, 300, 3200, -4)) * squall * 0.16)
	return tame(out + g * 0.26 + wrap_space(m.x, "hollow", 0.22) * 0.85)


@sound("amb_drips", 1, -34, True, 2)
def _(r, v):
	"""After the shower: every leaf and ledge gives back its water, each at its own pace."""
	sec = 45
	m = ring_mix(sec)
	for k in range(26):
		near = r.random() < 0.3
		bank = [(pool_drop(r) if k % 5 == 0 else leaf_drop(r)) for _i in range(3)]
		period, pan, g = r.uniform(0.7, 5.0), r.uniform(-1, 1), r.uniform(0.5, 1.0) if near else r.uniform(0.08, 0.35)
		t = r.uniform(0, period)
		while t < sec:
			m.add(bank[int(r.integers(3))], t, g * r.uniform(0.6, 1.0), pan)
			t += period * r.uniform(0.8, 1.25)
	drops(r, m, 5, [leaf_drop(r) for _i in range(30)], sec, (0.03, 0.4))
	air = two(lambda: level(slope(r, N(sec), 500, 5000, -3)) * (1 + 0.2 * wander(r, N(sec), 0.3)))
	return tame(wrap_space(m.x, "forest", 0.3) + air * 0.012, 20)


# ================================================================ thunder

def channel(r, d, dens, near, dark):
	"""A lightning channel heard from one point: hundreds of small shock waves, each from its own stretch of the
	bolt, arriving when its distance says. dens: (t, strength) points; near: sharpness of the first ones; dark: Hz."""
	out = np.zeros((N(d), 2))
	env = curve(dens, N(d))
	clump = np.clip(1 + 0.9 * wander(r, N(d), 3.2), 0.02, 4) ** 1.8                 # the bolt zigzags: arrivals bunch up
	p = env * clump
	at = r.choice(N(d), 1100, p=p / p.sum())
	for i in at:
		t = i / SR
		w = r.uniform(0.0015, 0.006) * (1 + 5 * t / d) / near
		k = max(8, N(w))
		shock = np.concatenate([np.linspace(0, 1, max(2, k // 14)), np.linspace(1, -1, k), np.linspace(-1, 0, max(2, k // 10))])
		m = min(len(shock), len(out) - i)
		a = math.radians(45 * (1 + float(np.clip(0.55 * math.sin(t * 2.1 + dark) + r.normal(0, 0.25), -1, 1))))
		g = r.pareto(2.2) * 0.4 + 0.2
		out[i:i + m, 0] += shock[:m] * g * math.cos(a) * env[i]
		out[i:i + m, 1] += shock[:m] * g * math.sin(a) * env[i]
	return out


def roll(r, d, points, lo=30, hi=160):
	"""The low body under it all: hills give back the sound in slow waves."""
	n = N(d)
	e = curve(points, n) * np.clip(1 + 0.55 * wander(r, n, 1.7) + 0.2 * wander(r, n, 6), 0.05, 3)
	return np.stack([level(noise(r, n, lo, hi, -2, 0.6)) * e * (1 + 0.15 * wander(r, n, 1.0)) for _c in range(2)], 1)


@sound("thunder.near", 3, -11, False, 4)
def _(r, v):
	"""It struck close: the air tears, breaks, then rolls away over the hills."""
	d = (8.5, 9.5, 8.0)[v - 1]
	tear = (0.10, 0.42, 0.24)[v - 1]
	x = channel(r, d, [(0, 0.2), (tear * 0.6, 0.6), (tear, 1.0), (tear + 0.25, 0.75), (1.4, 0.30), (3.0, 0.16), (5.5, 0.05), (d, 0)], 1.3, v)
	rip = np.zeros((N(d), 2))                        # dry tearing before the blow
	k = N(tear + 0.12)
	e = np.linspace(0.1, 1, k) ** 1.5 * np.clip(1 + 0.9 * wander(r, k, 60), 0, 4) ** 2
	for c in range(2):
		rip[:k, c] = noise(r, k, 700, 11000, -2) * e
	crack = np.zeros((N(d), 2))
	for t0, g in ((tear, 1.0), (tear + 0.07, 0.6), (tear + 0.19, 0.45), (tear + 0.5, 0.25)):
		y = burst(r, 0.5, 0.05, 90, 9000, 0.0006, -3) + 0.9 * np.pad(thump(150, 42, 0.45, 0.05, 0.16, 0.001), (0, N(0.5)))[:N(0.5)]
		i = N(t0)
		crack[i:i + len(y)] += stereo(pk(y), r.uniform(-0.4, 0.4)) * g
	body = roll(r, d, [(0, 0), (tear, 0.3), (tear + 0.15, 1.0), (1.2, 0.6), (3.2, 0.42), (5.5, 0.16), (d - 0.2, 0.02), (d, 0)])
	real = field("son_oga_thunder/*.ogg", 21.4, 9.5, 1)
	real = signal.resample_poly(np.pad(real, (0, N(2))), (10, 11, 9)[v - 1], 10)[:N(d)]
	real = real * curve([(0, 1), (d * 0.6, 0.9), (d, 0)], len(real))
	mix_ = pk(x) * 0.9 + pk(rip) * 0.22 + crack * 0.5 + pk(body) * 0.55
	i = N(max(tear - 0.03, 0))
	mix_[i:] += stereo(pk(real), 0.15 * (v - 2))[:len(mix_) - i] * (0.75, 0.45, 0.6)[v - 1]
	y = space(hp(drive(mix_, 1.25), 34), "valley", 0.35, 2.4)
	y = eq(eq(y, 55, -3, 0.7), 2600, 3, 0.6)
	k = N(1.2)
	y[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
	return y


@sound("thunder.far", 4, -17, False, 4)
def _(r, v):
	"""Behind the hills: no crack left, only the long uneven roll."""
	d = (9.5, 11.0, 8.5, 12.0)[v - 1]
	peak = (1.2, 3.4, 0.7, 2.2)[v - 1]
	line = [(0, 0), (peak * 0.5, 0.35), (peak, 1.0), (peak + 0.9, 0.5), (peak + 2.2, (0.7, 0.35, 0.3, 0.8)[v - 1]), (peak + 4.2, 0.28), (d - 1, 0.05), (d, 0)]
	x = channel(r, d, line, 0.42, v + 3)
	x = np.stack([lp(x[:, c], (420, 300, 520, 260)[v - 1], 2) for c in range(2)], 1)
	body = roll(r, d, line, 36, 190)
	if v in (1, 3):
		real = field("son_oga_thunder/*.ogg", 21.4, 9.5, 1)
		real = lp(signal.resample_poly(np.pad(real, (0, N(3))), 12 if v == 1 else 10, 10), 380)[:N(d)]
		i = N(max(peak - 0.6, 0))
		soft = np.minimum(1, tt(len(real)) / 0.5)
		x[i:] = pk(x)[i:] * 0.8 + stereo(pk(real * soft), 0.2)[:len(x) - i] * 0.6
	y = space(pk(x) * 0.8 + pk(body) * 0.6, "valley", 0.6, 2.6)
	y = eq(hp(y, 34), 170, 3, 0.7)
	k = N(2.5)
	y[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
	return y


# ================================================================ animals of the wide map

def nasal(r, points, amps, bright, rough=0.0, breath_=0.05, form=((1500, 0.5), (3000, 0.7)), rate=70):
	"""Voices with an edge (gulls, buzzards): a rich string of harmonics shaped by two resonances."""
	d = points[-1][0]
	n = N(d)
	f = curve(points, n, True) * (1 + 0.008 * wander(r, n, 30))
	am = 1 - rough * (0.5 + 0.5 * np.sin(TAU * np.cumsum(rate * (1 + 0.1 * wander(r, n, 8))) / SR))
	x = np.zeros(n)
	ph = np.cumsum(f) / SR * TAU
	for h in range(1, 14):
		fh = f * h
		g = h ** -bright * np.where(fh < 11000, 1, 0) * (0.25 + sum(a * np.exp(-0.5 * (np.log2(fh / c) / 0.42) ** 2) for c, a in form))
		x += g * np.sin(ph * h + h)
	return (pk(x) * am + breath_ * noise(r, n, 1000, 7000)) * curve(amps, n)


@sound("bird_gull", 5, -22)
def _(r, v):
	"""Gulls over the harbour: a long laughing call, single mews, a quarrel."""
	m = Mix(3.6)
	t = 0.0
	base = r.uniform(780, 960)
	if v in (1, 4):                                  # the long call: slow, then faster and shorter
		notes = [(0.55, 1.0), (0.5, 1.12)] + [(0.27 - 0.012 * k, 1.18 - 0.03 * k) for k in range(int(r.integers(5, 8)))]
	elif v in (2, 5):                                # mewing
		notes = [(r.uniform(0.5, 0.8), r.uniform(0.95, 1.1)) for _k in range(int(r.integers(1, 4)))]
	else:                                            # two birds arguing
		notes = [(r.uniform(0.14, 0.24), r.uniform(0.9, 1.3)) for _k in range(int(r.integers(6, 9)))]
	for d, k in notes:
		f = base * k * r.uniform(0.98, 1.02)
		y = nasal(r, [(0, f * 0.82), (d * 0.22, f * 1.32), (d * 0.55, f * 1.18), (d, f * 0.80)], [(0, 0), (0.03, 0.8), (d * 0.3, 1), (d * 0.75, 0.6), (d, 0)], 0.75, r.uniform(0.1, 0.4), 0.05, ((1900, 1.0), (3300, 0.6)), r.uniform(55, 95))
		m.add(y, t, r.uniform(0.75, 1))
		t += d + (r.uniform(0.04, 0.09) if d < 0.3 else r.uniform(0.08, 0.3))
	return space(lp(m.x, 6500, 1), "street", 0.22, 1.0)


@sound("bird_lark", 3, -25)
def _(r, v):
	"""A lark hangs over the moor and does not stop for breath."""
	m = Mix(5.0)
	t = 0.0
	while t < 4.2:
		kind = int(r.integers(4))
		f = r.uniform(2700, 5400)
		reps = int(r.integers(2, 9))
		d = r.uniform(0.035, 0.11) if kind != 2 else r.uniform(0.018, 0.03)
		a, b, c = f * r.uniform(0.85, 1.25), f * r.uniform(0.85, 1.2), f * r.uniform(0.8, 1.2)
		for _k in range(reps if kind != 2 else reps * 3):
			m.add(whistle(r, [(0, a), (d * 0.5, b), (d, c)], [(0, 0), (d * 0.25, 1), (d * 0.8, 0.7), (d, 0)], 0.08, 0.08), t, r.uniform(0.5, 1.0))
			t += d * r.uniform(1.1, 1.25)
			if t > 4.4:
				break
		t += r.uniform(0.0, 0.05)
	return space(lp(m.x, 7000, 1) * 0.5, "forest", 0.22, 0.6)


@sound("bird_buzzard", 3, -24)
def _(r, v):
	"""A buzzard circling: a long falling mew."""
	m = Mix(3.2)
	t = 0.0
	for _k in range(1 + v % 2):
		d = r.uniform(0.75, 1.05)
		f = r.uniform(1750, 2050)
		y = nasal(r, [(0, f * 0.9), (d * 0.12, f * 1.2), (d * 0.4, f), (d, f * 0.62)], [(0, 0), (0.05, 1), (d * 0.4, 0.75), (d, 0)], 1.1, 0.18, 0.10, ((2100, 1.0), (4200, 0.35)), 62)
		m.add(y, t, 1.0)
		t += d + r.uniform(0.5, 0.9)
	return space(lp(m.x, 5200, 1), "valley", 0.28, 1.8)


@sound("bird_curlew", 3, -24)
def _(r, v):
	"""A curlew over the flats: slow slurs that rise and gather into a bubbling trill."""
	m = Mix(4.6)
	t = 0.0
	f = r.uniform(1050, 1250)
	for k in range(int(r.integers(2, 4))):
		d = r.uniform(0.36, 0.5)
		m.add(whistle(r, [(0, f * 0.9), (d * 0.45, f), (d, f * r.uniform(1.55, 1.8))], [(0, 0), (0.08, 0.7), (d * 0.8, 1), (d, 0)], 0.05, 0.14), t, 0.6 + 0.12 * k)
		t += d + r.uniform(0.10, 0.22)
		f *= 1.04
	if v != 2:
		rate = r.uniform(8.5, 10.5)
		k_ = int(r.integers(9, 15))
		for k in range(k_):
			d = 0.85 / rate
			a = f * (1.15 + 0.35 * math.sin(math.pi * k / k_))
			m.add(whistle(r, [(0, a), (d * 0.5, a * 1.35), (d, a * 1.1)], [(0, 0), (d * 0.4, 1), (d, 0)], 0.05, 0.12), t, 0.95 - 0.5 * k / k_)
			t += 1.0 / rate
	return space(lp(m.x, 6000, 1) * 0.7, "valley", 0.4, 2.0)


@sound("bird_reed", 4, -25)
def _(r, v):
	"""Reed warbler: chatters in the rushes, everything said two or three times."""
	m = Mix(3.0)
	t = 0.0
	for _i in range(int(r.integers(5, 8))):
		d, f = r.uniform(0.06, 0.12), r.uniform(1900, 4600)
		harsh = r.random() < 0.55
		a, b = f * r.uniform(0.85, 1.2), f * r.uniform(0.85, 1.2)
		y = whistle(r, [(0, a), (d, b)], [(0, 0), (0.01, 1), (d * 0.7, 0.8), (d, 0)], 0.35 if harsh else 0.08, 0.25 if harsh else 0.08, 0.10 if harsh else 0.0, r.uniform(85, 130))
		for _k in range(int(r.integers(2, 5))):
			m.add(y, t, r.uniform(0.6, 1))
			t += d + r.uniform(0.05, 0.08)
			if t > 2.6:
				break
	return far(m.x, 0.6, 0.3)


@sound("owl_wild", 4, -24)
def _(r, v):
	"""A tawny owl in the dark: one long hoot, a silence, then the trembling one. Or the sharp answer."""
	m = Mix(5.2)
	f = r.uniform(680, 800)
	if v == 3:                                       # her answer
		t = 0.0
		for _k in range(int(r.integers(1, 3))):
			d = r.uniform(0.32, 0.42)
			m.add(nasal(r, [(0, f * 1.1), (d * 0.45, f * 1.35), (d * 0.6, f * 2.0), (d, f * 1.5)], [(0, 0), (0.04, 0.6), (d * 0.6, 1), (d, 0)], 1.5, 0.05, 0.10, ((1200, 0.8), (2400, 0.4))), t, 0.8)
			t += d + r.uniform(0.7, 1.1)
	else:
		d = r.uniform(0.65, 0.9)
		m.add(whistle(r, [(0, f * 0.92), (d * 0.3, f), (d * 0.7, f), (d, f * 0.88)], [(0, 0), (0.12, 0.8), (d * 0.6, 1), (d, 0)], 0.10, 0.10), 0, 0.9)
		t = d + r.uniform(1.3, 1.9)
		m.add(whistle(r, [(0, f * 0.9), (0.12, f * 0.95), (0.18, f * 0.88)], [(0, 0), (0.05, 0.5), (0.18, 0)], 0.10, 0.08), t, 0.6)
		t += 0.42
		d = r.uniform(1.1, 1.5)
		n = N(d)
		y = whistle(r, [(0, f * 0.94), (d * 0.5, f * 1.03), (d, f * 0.86)], [(0, 0), (0.1, 0.7), (d * 0.6, 1), (d, 0)], 0.10, 0.10)
		m.add(y * (1 - 0.65 * curve([(0, 1), (d * 0.55, 0.8), (d * 0.8, 0)], n) * (0.5 + 0.5 * np.sin(TAU * 13 * tt(n)))), t, 1.0)
	return space(lp(m.x, 3200), "valley", 0.45, 2.2)


@sound("bird_nightjar", 2, -27)
def _(r, v):
	"""Nightjar: a wooden churr that shifts gear, far across the heath."""
	d = (6.5, 4.2)[v - 1]
	n = N(d)
	rate = np.where(np.sin(TAU * tt(n) / r.uniform(2.2, 3.1) + v) > 0.45, 31.0, 38.0) * r.uniform(0.95, 1.05)
	rate = ndimage.uniform_filter1d(rate, N(0.06))
	ph = np.cumsum(rate) / SR
	pulse = np.clip(np.sin(TAU * ph), 0, 1) ** 1.4
	f = (1750, 1980)[v - 1] + 260 * (rate - 34) / 7 + 30 * wander(r, n, 3)
	x = (tone(f * (1 + 0.06 * pulse)) + 0.4 * noise(r, n, 1300, 2600)) * pulse * hump(n, 0, d * 0.5, d, 0.35)
	return space(lp(x, (4200, 3000)[v - 1]) * 0.6, "valley", (0.42, 0.7)[v - 1], 1.8)


@sound("bird_nightingale", 4, -24)
def _(r, v):
	"""Nightingale: slow pure notes that swell, then a rattle, then something unexpected."""
	m = Mix(4.4)
	t = 0.0
	f = r.uniform(2000, 2600)
	for k in range(int(r.integers(3, 6))):
		d = 0.26
		m.add(whistle(r, [(0, f * 1.12), (0.06, f), (d, f * 0.97)], [(0, 0), (0.07, 0.8), (d * 0.8, 1), (d, 0)], 0.04, 0.05), t, 0.35 + 0.14 * k)
		t += d + 0.10
	rate, f2 = r.uniform(13, 18), r.uniform(1500, 2300)
	for k in range(int(r.integers(7, 13))):
		d = 0.7 / rate
		m.add(whistle(r, [(0, f2 * 2.0), (d * 0.35, f2), (d, f2 * 1.05)], [(0, 0), (d * 0.25, 1), (d, 0)], 0.10, 0.16), t, r.uniform(0.8, 1))
		t += 1.0 / rate
	for _k in range(int(r.integers(1, 4))):
		d = r.uniform(0.08, 0.2)
		m.add(whistle(r, [(0, r.uniform(2500, 6000)), (d, r.uniform(2200, 5000))], [(0, 0), (0.015, 1), (d, 0)], 0.05, 0.05), t, 0.7)
		t += d + 0.03
	return space(lp(m.x, 7500, 1) * 0.6, "forest", 0.4, 1.2)


@sound("frog_tree", 5, -25)
def _(r, v):
	"""Tree frogs on the panes: quick bright croaks that call one another."""
	m = Mix(2.6)
	f, rate = r.uniform(1500, 2300), r.uniform(5.0, 7.5)
	t = 0.0
	for k in range(int(r.integers(4, 13))):
		d = r.uniform(0.06, 0.09)
		n = N(d)
		pulses = np.clip(np.sin(TAU * r.uniform(68, 84) * tt(n)), 0, 1) ** 0.8
		y = (tone(f * r.uniform(0.985, 1.015) * curve([(0, 0.93), (d, 1.03)], n)) + 0.45 * tone(np.full(n, f * 0.5)) + 0.25 * noise(r, n, f * 0.7, f * 1.6)) * pulses * hump(n, 0, d * 0.6, d, 0.7)
		m.add(y, t, 0.5 + 0.5 * min(1, k / 3))
		t += 1.0 / rate * r.uniform(0.93, 1.07)
	return space(lp(m.x, 6000), "hollow", 0.12, 1.0)
