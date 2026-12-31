"""The orchestra of Les Friches: real notes from CC0 libraries (VSCO 2 CE, VCSL and two FreePats
instruments, fetched by sounds_fetch.py into work/cc0/), picked, tuned, cleaned and phrased.

  play(r, "cello", "D3", 3.0, 0.5)    a stereo note: r random source, seconds held, strength 0..1

Every sample is measured once: true pitch, start of the sound, loudness. The strength of a note sets its
colour (soft or strong sample, closed or open tone) as much as its level. Two instruments are modelled
instead of sampled: the steel hang and the distant voices.
"""
import functools, glob, math, os, re
import numpy as np
from scipy import ndimage, signal
from scipy.io import wavfile
import warnings
from sounds import SR, TAU, N, tt, pk, sos, lp, hp, eq, noise, perc, wander, stereo, thump, burst, players, rms1, swell, close

warnings.filterwarnings("ignore", category=wavfile.WavFileWarning)
CC0 = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "work", "cc0"))
STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

# folder; octaves to add to the written name; kind (s = held: may be prolonged, p = plucked or struck);
# soft and strong file marks; tone: low-pass in hertz at strength 0 and 1 (0 = untouched); width of the picture
BOOK = {
	"piano": ("son_vcsl/piano", 1, "p", "_vl1", "_vl1", (1500, 5200), 0.7),
	"harp": ("son_vcsl/harp", 1, "p", "_v3", "_v3", (2600, 8500), 0.8),
	"strumstick": ("son_vcsl/strumstick", 1, "p", "_vl1", "_vl2", (2400, 7000), 0.6),
	"guitar": ("son_fp_nylon", 0, "p", "", "", (1500, 5200), 0.5),
	"squeezebox": ("son_fp_squeezebox", 0, "s", "", "", (1300, 3000), 0.5),
	"psaltery": ("son_vcsl/psaltery", 1, "p", "", "", (4000, 9000), 0.8),
	"psaltery_bow": ("son_vcsl/psaltery_bow", 1, "s", "", "", (2600, 6000), 0.8),
	"kalimba": ("son_vcsl/kalimba", 1, "p", "", "", (1800, 5000), 0.8),
	"marimba": ("son_vcsl/marimba", 1, "p", "", "", (1200, 3500), 0.8),
	"vibes": ("son_vcsl/vibes", 1, "p", "", "", (2500, 6500), 0.8),
	"vibes_bow": ("son_vcsl/vibes_bow", 1, "s", "", "", (3500, 8000), 0.9),
	"glasses": ("son_vcsl/glasses", 1, "s", "", "", (3500, 8000), 0.9),
	"chimes": ("son_vcsl/chimes", 1, "p", "", "", (2500, 7000), 0.8),
	"bells": ("son_vcsl/bells", 1, "p", "", "", (1800, 5000), 0.8),
	"tenor_rec": ("son_vcsl/tenor_rec", 1, "s", "", "", (3500, 8000), 0.4),
	"alto_rec": ("son_vcsl/alto_rec", 1, "s", "", "", (3500, 8000), 0.4),
	"ocarina": ("son_vcsl/ocarina", 1, "s", "", "", (3000, 7000), 0.4),
	"harmonica": ("son_vcsl/harmonica", 1, "s", "", "", (1500, 3200), 0.5),
	"flute": ("son_vsco2/flute", 1, "s", "", "", (3200, 9000), 0.5),
	"clarinet": ("son_vsco2/clarinet", 1, "s", "_v1", "_v2", (2000, 6000), 0.5),
	"oboe": ("son_vsco2/oboe", 1, "s", "", "", (2600, 6500), 0.5),
	"horn": ("son_vsco2/horn", 1, "s", "_v2", "_v3", (900, 6500), 0.6),
	"horn_stac": ("son_vsco2/horn_stac", 1, "p", "_v2", "_v3", (2500, 9000), 0.6),
	"trombone": ("son_vsco2/trombone", 1, "s", "_v2", "_v3", (1100, 7000), 0.6),
	"violin": ("son_vsco2/violin", 0, "s", "", "", (3200, 8000), 0.5),
	"violins": ("son_vsco2/violins", 1, "s", "_v1", "_v2", (2600, 9000), 0.9),
	"viola": ("son_vsco2/viola", 1, "s", "_v1", "_v2", (2200, 8000), 0.9),
	"cello": ("son_vsco2/cello", 1, "s", "_v1", "_v3", (1900, 7000), 0.8),
	"bass": ("son_vsco2/bass", 1, "s", "", "", (900, 3500), 0.4),
	"bass_pizz": ("son_vsco2/bass_pizz", 1, "p", "", "", (900, 3000), 0.4),
	"cello_pizz": ("son_vsco2/cello_pizz", 1, "p", "_v1", "_v2", (1500, 5000), 0.7),
	"cello_spic": ("son_vsco2/cello_spic", 1, "p", "_v1", "_v2", (3000, 11000), 0.8),
	"bass_spic": ("son_vsco2/bass_spic", 1, "p", "_v1", "_v3", (2000, 7000), 0.5),
	"viola_spic": ("son_vsco2/viola_spic", 1, "p", "_v1", "_v2", (3500, 12000), 0.9),
	"violins_spic": ("son_vsco2/violins_spic", 1, "p", "_v1", "_v2", (4000, 13000), 0.9),
	"trem": ("son_vsco2/violins_trem", 1, "s", "_v1", "_v2", (3000, 10000), 0.9),
}


def midi(name):
	"""'Bb3' to a semitone number; A4 = 69 = 440 Hz."""
	if not isinstance(name, str):
		return name
	return STEPS[name[0]] + name.count("#") - name[1:].count("b") + 12 * (int(name.strip("ABCDEFG#b")) + 1)


def read(path):
	sr, x = wavfile.read(path)
	x = x.astype(float) / {np.dtype("int16"): 32768.0, np.dtype("int32"): 2147483648.0}.get(x.dtype, 1.0)
	return sr, (np.stack([x, x], 1) if x.ndim == 1 else x[:, :2])


def true_cents(m, sr, guess):
	"""How far the note is from its written pitch, within 70 cents: harmonics are added up."""
	i = int(np.argmax(np.abs(m) > np.abs(m).max() * 0.3))
	y = m[i + int(0.12 * sr):i + int(1.4 * sr)]
	if len(y) < sr // 4:
		y = m[i:i + sr]
	n = 1 << 18
	s = np.abs(np.fft.rfft(y * np.hanning(len(y)), n))
	c = np.arange(-70, 70.5, 1.0)
	f = 440.0 * 2.0 ** ((guess + c / 100 - 69) / 12)
	total = np.zeros(len(c))
	for k in range(1, 7):
		b = f * k * n / sr
		ok = b < n // 2 - 2
		total[ok] += np.interp(b[ok], np.arange(len(s)), s) / k ** 0.4
	return float(c[int(total.argmax())])


@functools.lru_cache(None)
def folder(name):
	"""[(semitone, mark, path)] of an instrument."""
	where, octave, *_ = BOOK[name]
	out = []
	for p in sorted(glob.glob(os.path.join(CC0, where, "*.wav"))):
		if "_rel" in p:
			continue
		m = re.findall(r"(?:^|_| )([A-G])(#?)(-?\d)(?=[_. ])", os.path.basename(p))
		if m:
			n, s, o = m[0]
			out.append((STEPS[n] + len(s) + 12 * (int(o) + 1 + octave), os.path.basename(p), p))
	if not out:
		raise FileNotFoundError("no samples for %s in %s: run sounds_fetch.py" % (name, CC0))
	return out


@functools.lru_cache(None)
def take(path, kind, guess):
	"""One recorded note: tuned, cut at its start, its noise floor held down, brought to a common level."""
	sr, x = read(path)
	m = x.mean(1)
	k = int(0.02 * sr)
	e = np.sqrt(ndimage.uniform_filter1d(m * m, k))
	top = e.max()
	first = int(np.argmax(e > top * (0.03 if kind == "p" else 0.05)))
	first = max(0, first - int((0.004 if kind == "p" else 0.02) * sr))
	last = len(e) - int(np.argmax(e[::-1] > top * 10 ** (-52 / 20)))
	x, e = x[first:last], e[first:last]
	floor = np.percentile(e, 2) * 1.5            # hiss of the room between and after the notes
	if kind == "p" and floor < top * 0.05:
		x = x * np.clip(e / (floor * 5.0 + 1e-12), 0.0, 1.0)[:, None]
	cents = true_cents(m[first:last], sr, guess) if guess is not None else 0.0
	w = min(int(0.35 * sr), len(x))
	c = np.concatenate([[0.0], np.cumsum((x ** 2).mean(1))])
	p = (c[w:] - c[:-w]) / w
	return sr, x / max(math.sqrt(p.max()), 1e-9) * 0.1, cents


def stretch(x, ratio):
	"""Resample by a free ratio (cubic): higher ratio, higher and shorter."""
	n = int(len(x) / ratio)
	at = np.arange(n) * ratio
	return np.stack([ndimage.map_coordinates(x[:, c], [at], order=3, mode="nearest") for c in range(x.shape[1])], 1)


def prolong(x, need):
	"""A held note longer than its recording: its steady part is laid over itself with long cross-fades."""
	n = N(need)
	if len(x) >= n:
		return x
	a, b = int(len(x) * 0.28), int(len(x) * 0.80)
	f = min(N(0.9), (b - a) // 3)
	up = np.sin(np.linspace(0, np.pi / 2, f))[:, None]
	out = x[:b].copy()
	while len(out) < n:
		piece = x[a:b].copy()
		piece[:f] *= up
		out[-f:] = out[-f:] * up[::-1] + piece[:f]
		out = np.concatenate([out, piece[f:]])
	return out


def play(r, name, note, d=2.0, vel=0.5, attack=None, release=None, bend=0.0, shape=0.0, tone=None):
	"""One note. attack, release: seconds; shape: 0 flat .. 1 the bow or breath swells and dies away."""
	where, octave, kind, soft, strong, colour, width = BOOK[name]
	want = midi(note)
	mark = strong if vel > 0.6 else soft
	notes = [f for f in folder(name) if mark in f[1]] or folder(name)
	gap = min(abs(f[0] - want) for f in notes)
	near = [f for f in notes if abs(f[0] - want) <= gap + 0.01]
	have, _, path = near[int(r.integers(len(near)))]
	sr, x, cents = take(path, kind, have)
	rel = release if release is not None else (0.22 if kind == "s" else 0.35)
	ratio = 2.0 ** ((want - have - cents / 100.0 + bend + r.normal(0, 0.018)) / 12.0) * sr / SR
	x = stretch(x[:int((d + rel) * SR * ratio) + 64], ratio)
	if kind == "s":
		x = prolong(x, d + rel)
	n = min(len(x), N(d + rel))
	x = x[:n].copy()
	k = min(n, N(rel))
	x[-k:] *= np.cos(np.linspace(0, np.pi / 2, k))[:, None] ** 2
	if attack:
		k = min(n, N(attack))
		x[:k] *= np.sin(np.linspace(0, np.pi / 2, k))[:, None] ** 1.5
	if shape:
		t = np.linspace(0, 1, n)
		x *= (1 - shape + shape * np.sin(np.pi * np.clip(t * 0.94 + 0.05, 0, 1)) ** 0.8)[:, None]
	mid = x.mean(1, keepdims=True)
	x = mid + (x - mid) * width
	cut = tone or colour[0] * (colour[1] / colour[0]) ** vel
	x = lp(x, max(cut, 440.0 * 2 ** ((want - 69) / 12.0) * 2.2), 1)
	return hp(x, 440.0 * 2 ** ((want - 69) / 12.0) * 0.55, 1) * (0.25 + 0.75 * vel) * 1.6


@functools.lru_cache(None)
def shots(where, mark=""):
	return tuple(p for p in sorted(glob.glob(os.path.join(CC0, where, "*.wav"))) if re.search(mark, os.path.basename(p)))


def hit(r, where, mark="", vel=0.8, d=None, speed=1.0, cut=0):
	"""An unpitched recording (drum, metal, shaker) of a library folder, at a common level."""
	files = shots(where, mark)
	if not files:
		raise FileNotFoundError("%s %s: run sounds_fetch.py" % (where, mark))
	sr, x, _ = take(files[int(r.integers(len(files)))], "p", None)
	x = stretch(x[:int(d * speed * sr) + 64] if d else x, speed * sr / SR)
	if d:
		x = x[:N(d)].copy()
		k = min(len(x), N(min(0.3, d * 0.4)))
		x[-k:] *= np.cos(np.linspace(0, np.pi / 2, k))[:, None] ** 2
	x = x / max(np.abs(x).max(), 1e-9)
	return (lp(x, cut) if cut else x) * vel


# ================================================================ models

def hang(r, note, d=3.0, vel=0.5):
	"""Steel hand pan: fundamental, octave and twelfth tuned by the hammer, each a slightly split pair, and a
	soft palm on the shell."""
	f = 440.0 * 2.0 ** ((midi(note) - 69) / 12.0)
	n = N(d)
	t = tt(n)
	x = np.zeros(n)
	long_ = 1.05 * (220.0 / f) ** 0.35
	for k, a, tau in ((1.0, 1.0, 1.0), (2.0, 0.62 * vel + 0.12, 0.72), (3.0, 0.34 * vel + 0.03, 0.5), (4.02, 0.10 * vel, 0.26), (5.05, 0.06 * vel, 0.16), (6.9, 0.03 * vel, 0.07)):
		fk = f * k * 2 ** (r.normal(0, 3) / 1200)
		s = r.uniform(0.35, 0.9)                    # hertz between the two modes of a dent
		bloom = 1.0 - (0.55 if k > 1 else 0.0) * np.exp(-t / 0.018)      # energy climbs into the partials
		x += a * bloom * (0.62 * np.sin(TAU * fk * t + r.uniform(0, 0.5)) + 0.38 * np.sin(TAU * (fk + s) * t)) * np.exp(-t / (tau * long_))
	x *= 1.0 - np.exp(-t / 0.0022)
	x = pk(x)
	k = min(n, N(0.25))
	x[:k] += 0.10 * vel * burst(r, 0.25, 0.012, 250, 2200, 0.001, -3)[:k] + 0.12 * thump(96, 82, 0.25, 0.02, 0.05)[:k]
	x *= close(n, 0.3)
	side = 0.10 * np.roll(x, N(0.0007))
	return np.stack([x + side, x - side], 1) * vel * 0.55


VOWELS = {
	"u": ((320, 1.0, 60), (720, 0.22, 80), (2250, 0.025, 160), (2900, 0.018, 200)),
	"o": ((400, 1.0, 65), (820, 0.38, 85), (2450, 0.045, 170), (3000, 0.03, 200)),
	"a": ((660, 1.0, 85), (1080, 0.62, 100), (2550, 0.12, 180), (3200, 0.08, 220)),
}


def voices(r, note, d, vel=0.4, vowel="u", attack=1.2, release=1.6, count=9, breathy=0.05):
	"""A few people singing a long way off, each with their own breath, tuning and vibrato."""
	f = 440.0 * 2.0 ** ((midi(note) - 69) / 12.0)
	n = N(d + release)
	x = players(r, f, n, count, 11.0, 17.0, 0.6, 5.2)
	x = lp(x, 900 + 2200 * vel, 1)
	fr = np.fft.rfftfreq(n, 1 / SR)[:, None]
	g = 0.006 + sum(a / (1 + ((fr - c) / w) ** 2) for c, a, w in VOWELS[vowel])
	y = np.fft.irfft(np.fft.rfft(x, axis=0) * g, n, axis=0)
	b = np.stack([noise(r, n, 500, 5000, -4) for _ in (0, 1)], 1) * breathy
	e = swell(n, attack, release)[:, None] * (1 + 0.12 * wander(r, n, 1.2))[:, None]
	return lp(rms1(y) + b, 3800, 1) * e * vel * 0.12
