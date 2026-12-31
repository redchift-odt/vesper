"""Music of Les Friches, played by the recorded instruments of sounds_band.py.

One family: every piece grows from the same little figure, a step down, a leap of a fifth up and a slow
fall (THEME). The village turns it to the light, the forest puts it in the dorian mode, the coast opens it
wide, the foundries let a clarinet remember it, the night breaks it in pieces. Passages have an end: the
game plays one, then leaves a true silence. Only the hunt is a loop (two layers of the same length grid).

Notes are written "C5:1 Bb4:.5 F5:1.5 -:1" (name:beats, - is a rest).
"""
from sounds import *
from sounds import sound
from sounds_band import play as note, hit, hang, voices, midi


REPORT = None                             # a dictionary here receives the loudness of every track


def read_line(text):
	out = []
	for w in text.replace("|", " ").split():
		n, d = w.split(":")
		out.append((n, float(d)))
	return out


def lean(x, pan):
	"""Balance of a stereo note, keeping its width."""
	if x.ndim == 1:
		return stereo(x, pan)
	a = (pan + 1.0) * np.pi / 4.0
	return x * np.array([math.cos(a), math.sin(a)]) * math.sqrt(2.0)


class Score:
	"""Tracks laid on a stereo canvas, one reverb per track; loops wrap their tails around."""

	def __init__(self, r, beats, beat, loop=False, tail=6.0, phrase=12, slow=6):
		"""phrase: beats of a breath (the tempo leans on its start and lingers at its end); slow: beats of the
		last ritardando. Loops keep strict time."""
		self.r, self.beat, self.loop = r, beat, loop
		grid = np.arange(0, beats + 64.25, 0.25)
		pace = np.full(len(grid), beat)
		if not loop:
			pace *= 1.0 + 0.030 * np.cos(TAU * grid / phrase) + 0.012 * np.cos(TAU * grid / (phrase * 4))
			pace *= 1.0 + 0.32 * np.clip((grid - (beats - slow)) / slow, 0, 1) ** 1.4 * (grid <= beats)
		self.grid, self.at = grid, np.concatenate([[0.0], np.cumsum(pace[:-1] * 0.25)])
		self.seconds = beats * beat if loop else float(self.when(beats))
		self.dur = self.seconds + tail
		self.tracks = {}
		self.log = []                       # (track, beat, note, beats, strength): read by the checks

	def when(self, b):
		"""Seconds at a beat."""
		return np.interp(b, self.grid, self.at)

	def lay(self, track, at, x, g=1.0, pan=0.0):
		"""A ready-made sound at a beat."""
		self.tracks.setdefault(track, Mix(self.dur, 2)).add(lean(x, pan), max(0.0, float(self.when(at))), g)

	def on(self, track, inst, at, name, beats, vel=0.5, g=1.0, pan=0.0, loose=0.012, **how):
		"""One note; `loose`: seconds of human imprecision."""
		d = float(self.when(at + beats) - self.when(at)) if at >= 0 else beats * self.beat
		self.log.append((track, at, midi(name), beats, vel))
		if inst == "hang":
			x = hang(self.r, name, max(1.6, min(d + 1.2, 4.0)), vel)
		elif inst.startswith("voice"):
			x = voices(self.r, name, d, vel, inst[-1], **how)
		else:
			x = note(self.r, inst, name, d, vel, **how)
		self.lay(track, at + self.r.normal(0, loose) / self.beat, x, g, pan)

	def tune(self, track, inst, at, text, vel=0.5, g=1.0, pan=0.0, octave=0, over=0.07, **how):
		"""A phrase: legato, louder where it climbs, softer where it ends. Returns the beat after it."""
		line = read_line(text) if isinstance(text, str) else text
		pitches = [midi(n) for n, _ in line if n != "-"]
		low, high = min(pitches), max(pitches)
		for i, (n, d) in enumerate(line):
			if n != "-":
				p = midi(n)
				v = vel * (0.84 + 0.22 * (p - low) / max(high - low, 1)) * (1.0 if d >= 1 else 0.93) * self.r.uniform(0.96, 1.04)
				last = i + 1 == len(line) or line[i + 1][0] == "-"
				k = dict(how)
				k.setdefault("release", 0.45 if last else 0.16)
				self.on(track, inst, at, p + 12 * octave, d + (0 if last else over / self.beat), v, g, pan, 0.010, **k)
			at += d
		return at

	def chord(self, track, inst, at, names, beats, vel=0.4, g=1.0, spread=0.35, roll=0.0, pan=0.0, **how):
		names = names.split() if isinstance(names, str) else names
		for i, n in enumerate(names):
			p = pan + (spread * (2.0 * i / (len(names) - 1) - 1) if len(names) > 1 else 0.0)
			self.on(track, inst, at + i * roll / self.beat, n, beats, vel, g, p, **how)

	def render(self, sends, tilt={}, master=(), swell=()):
		"""sends: track -> (reverb, wet, gain); tilt: track -> equaliser bands (Hz, dB, q);
		swell: the dynamics of the whole, [(beat, dB)]."""
		out = np.zeros((N(self.dur), 2))
		for k, m in self.tracks.items():
			kind, wet, g = sends[k]
			x = m.x * g
			for band in tilt.get(k, ()):
				x = eq(x, *band)
			if wet:
				h = ir(kind)
				w = np.stack([signal.fftconvolve(x[:, c], h[:, c]) for c in (0, 1)], 1)[:len(x)]
				x = x + hp(w, 130) * wet
			if REPORT is not None:
				REPORT[k] = integrated(x)
			out += x
		for band in master:
			out = eq(out, *band)
		if swell:
			b, g = zip(*swell)
			out *= 10.0 ** (np.interp(tt(len(out)), self.when(np.array(b, float)), g) / 20.0)[:, None]
		if not self.loop:
			return out
		n = N(self.seconds)
		y = out[:n].copy()
		rest = out[n:]
		for i in range(0, len(rest), n):
			seg = rest[i:i + n]
			y[:len(seg)] += seg
		return y


# The theme, in bars of three beats.
THEME_A = "A4:1 G4:.5 D5:1.5 | C5:1 A4:2 | A4:1 G4:.5 E5:1.5 | D5:1 C5:2"
THEME_B = "F5:1 E5:.5 C5:1.5 | D5:1 A4:2 | Bb4:1 A4:.5 F4:1.5 | G4:3"
THEME_END = "F5:1 E5:.5 C5:1.5 | D5:1 A4:2 | G4:1 F4:.5 E4:1.5 | D4:3"


@sound("mus_village", 1, -20, q=4, passage=True)
def _(r, v):
	"""Le Refuge: a small dance in three on a market morning. Strumstick, harp and plucked cello under a
	wooden recorder, a fiddle in the middle, a squeezebox that breathes behind. F major, 46 bars."""
	s = Score(r, 46 * 3, 60 / 92.0)
	a = [("F2", "F3 C4 F4 A4", "A4 C5"), ("Bb2", "F3 D4 F4 Bb4", "Bb4 D5"), ("A2", "F3 C4 F4 A4", "A4 C5"), ("C3", "G3 C4 E4 G4", "G4 C5"),
		("D3", "F3 D4 F4 A4", "A4 D5"), ("Bb2", "F3 D4 F4 Bb4", "Bb4 D5"), ("C3", "G3 C4 E4 Bb4", "G4 Bb4"), ("F2", "F3 C4 F4 A4", "A4 C5")]
	b = [("D3", "F3 D4 F4 A4", "F4 A4"), ("A2", "E3 C4 E4 A4", "E4 A4"), ("Bb2", "F3 D4 F4 Bb4", "F4 Bb4"), ("A2", "F3 C4 F4 A4", "F4 A4"),
		("G2", "G3 D4 G4 Bb4", "G4 Bb4"), ("D3", "F3 D4 F4 A4", "F4 A4"), ("Bb2", "F3 D4 F4 Bb4", "F4 Bb4"), ("C3", "G3 C4 E4 G4", "E4 G4")]
	c = [b[2], b[3], ("G2", "G3 D4 F4 Bb4", "F4 Bb4"), a[3], b[2], b[3], ("G2", "G3 D4 F4 Bb4", "F4 Bb4"), ("C3", "G3 C4 F4 Bb4", "F4 Bb4"), a[0], a[0]]
	bars = [a[0], a[1], a[0], a[3]] + a + a + b + a + c
	for i, (root, arp, up) in enumerate(bars):
		t = i * 3
		arp = arp.split()
		full = 4 <= i < 36
		for k, (n, at, vel) in enumerate(((0, 0, .5), (1, .5, .3), (2, 1, .38), (3, 1.5, .42), (2, 2, .32), (1, 2.5, .28))):
			if i == 45 or (i == 44 and k > 3) or (r.random() < 0.09 and k in (1, 4, 5)):
				continue
			s.on("strum", "strumstick", t + at, arp[n], 1.6, vel * r.uniform(0.88, 1.1), 1.0, -0.38, release=0.5)
		if i >= 2 and i < 45:
			s.on("low", "cello_pizz", t, root, 2.6, 0.42 if full else 0.3, 1.0, 0.08, release=0.5)
			if full and i % 2:
				s.on("low", "cello_pizz", t + 2, midi(root) + 7 if midi(root) < 46 else midi(root) - 5, 0.9, 0.24, 1.0, 0.08, release=0.3)
		if full and i % 8 != 7:
			for at in (1, 2):
				s.chord("harp", "harp", t + at, up, 1.4, 0.2 * r.uniform(0.85, 1.1), 1.0, 0.25, 0.012, 0.4, release=0.5)
		if 12 <= i < 20 or 28 <= i < 36:         # a palm on a skin, a pinch of seeds
			s.lay("skin", t + r.normal(0, .015), hit(r, "son_vcsl/frame_drum", "HDrumL_Hand|HDrumL_Hit_v2", 0.34, 1.2, 1.0, 1400), 1.0, 0.12)
			s.lay("skin", t + 1.5 + r.normal(0, .015), hit(r, "son_vcsl/frame_drum", "HDrumS_HitMuted_v2|HDrumS_Hand", 0.16, 0.5, 1.0, 2600), 1.0, 0.2)
			for k in range(6):
				s.lay("seeds", t + k * .5 + r.normal(0, .012), hit(r, "son_vcsl/shaker", "LowFaster_(Down|Up)" if k % 2 else "ShakerDouble", 0.10 if k % 2 else 0.055, 0.25), 1.0, -0.3)
	sing = "C5:1 Bb4:.5 F5:1.5 | D5:1 C5:2 | A4:1 Bb4:.5 C5:1.5 | A4:1 G4:2 | F5:1 G5:.5 A5:1.5 | G5:1 F5:2 | "
	s.tune("rec", "tenor_rec", 12, sing + "E5:1 D5:.5 C5:1.5 | A4:1 F4:1.7", 0.5, 1.0, -0.06)
	s.tune("rec", "tenor_rec", 36, sing + "E5:1 D5:.5 G4:1.5 | F4:2.7", 0.55, 1.0, -0.06)
	s.tune("fiddle", "violin", 60, "D5:1.5 E5:.5 F5:1 | E5:2 C5:1 | D5:1.5 C5:.5 Bb4:1 | C5:2.7 -:.3 | Bb4:1 C5:.5 D5:1.5 | F5:1 E5:.5 A4:1.5 | D5:1 C5:.5 Bb4:1.5 | G4:1 C5:1.8", 0.5, 1.0, 0.28, over=0.1, attack=0.05)
	s.tune("rec", "tenor_rec", 84, sing + "E5:1 D5:.5 C5:1.5 | A4:1 F4:1.7", 0.58, 1.0, -0.06)
	s.tune("fiddle", "violin", 84, "A4:3 | F4:3 | F4:3 | E4:3 | A4:3 | Bb4:3 | G4:3 | F4:2.7", 0.32, 0.8, 0.28, over=0.15, attack=0.25)
	for i in list(range(12, 20)) + list(range(20, 28)) + list(range(28, 37)) + [38, 40, 42, 43]:     # the squeezebox draws one breath a bar
		s.chord("box", "squeezebox", i * 3 + 0.02, "E4 A4" if i == 21 else {"F2": "F4 A4", "Bb2": "F4 Bb4", "A2": "F4 A4", "C3": "E4 G4", "D3": "F4 A4", "G2": "G4 Bb4"}[bars[i][0]] if i != 43 else "F4 Bb4", 2.75, 0.24 if i < 28 else 0.3, 1.0, 0.12, pan=0.22, attack=0.22, release=0.4, shape=0.5)
	s.tune("rec", "tenor_rec", 108, "D5:1 C5:.5 F5:1.5 | C5:2.6 -:.4 | Bb4:1 A4:.5 D5:1.5 | C5:2.6", 0.44, 1.0, -0.06)
	s.tune("fiddle", "violin", 120, "D5:1 C5:.5 F5:1.5 | C5:2.6 -:.4 | Bb4:1 A4:.5 D5:1.5 | C5:1 Bb4:2 | A4:3.2", 0.34, 1.0, 0.28, over=0.1, attack=0.08)
	for t, n, vel in ((23, "C6", .3), (35, "A5", .3), (59, "C6", .28), (84, "F5", .3), (92, "C6", .28), (107, "A5", .3), (132, "C6", .3), (133, "F5", .28), (134.5, "A5", .24)):
		s.on("chimes", "chimes", t, n, 4, vel, 1.0, 0.45, release=1.5)
	s.chord("harp", "harp", 135, "F2 C3 A3 C4 G4 A4 C5 F5", 6, 0.36, 1.0, 0.4, 0.085, release=2.0)
	return s.render({"strum": ("chamber", 0.12, 0.45), "low": ("chamber", 0.10, 0.8), "harp": ("chamber", 0.2, 0.55), "skin": ("chamber", 0.12, 0.55), "seeds": ("chamber", 0.1, 0.8),
		"rec": ("hall", 0.14, 0.95), "fiddle": ("hall", 0.18, 1.1), "box": ("chamber", 0.2, 0.42), "chimes": ("hall", 0.3, 0.36)},
		{"strum": ((900, -2, 0.8),), "rec": ((3200, -2, 1.0),)}, (), ((0, -3), (12, -1), (36, 0), (58, -1), (62, -2), (84, 1), (107, 1), (126, -2), (138, -4)))


@sound("mus_camp", 1, -20, q=4, passage=True)
def _(r, v):
	"""An outpost, embers and a kettle: the theme by the fire. Harp and nylon guitar, felt piano, then a flute."""
	s = Score(r, 30 * 3, 60 / 72.0)
	chords = [("Bb2", "F3 A3 D4"), ("A2", "F3 C4 F4"), ("C3", "G3 E4 G4"), ("D3", "A3 C4 F4"), ("A2", "F3 C4 F4"), ("Bb2", "F3 D4 F4"), ("G2", "D3 Bb3 F4"), ("C3", "G3 Bb3 E4")]
	ending = chords[:6] + [("A2", "G3 C#4 E4"), ("D3", "A3 D4 F4")]
	bars = chords[4:8] + chords + chords[4:8] + ending + [("Bb2", "F3 A3 D4"), ("G2", "D3 Bb3 F4"), ("D3", "A3 E4 F4"), ("D3", "A3 E4 F4")]
	bars = bars[:27] + [bars[27]]
	for i, (root, up) in enumerate(bars):
		t, up = i * 3, up.split()
		if i == 27:
			s.chord("harp", "harp", t, ["D2", "A2"] + up + ["A4", "D5"], 6, 0.36, 1.0, 0.4, 0.11, release=2.0)
			break
		s.on("harp", "harp", t, root, 3, 0.42, 1.0, 0.1, release=0.9)
		for k, (n, at, vel) in enumerate(((0, .5, .3), (1, 1, .36), (2, 1.5, .4), (1, 2, .3), (0, 2.5, .26))):
			if (i < 2 and k in (0, 4)) or r.random() < 0.08:
				continue
			s.on("strum", "guitar", t + at, up[n], 1.8, vel * r.uniform(0.86, 1.1), 1.0, -0.3 + 0.1 * n, release=0.6)
		if i >= 8:
			s.on("pad", "cello", t, root, 3.0, 0.22, 1.0, -0.15, attack=0.7, release=0.8, shape=0.5)
			s.on("pad", "viola", t, up[1], 3.0, 0.18, 1.0, 0.25, attack=0.8, release=0.8, shape=0.5)
	s.tune("piano", "piano", 12, THEME_A + " " + THEME_B, 0.42, 1.0, 0.1, over=0.6, release=0.7)
	for t, line in ((17, "F4:.5 C5:.5"), (23, "E4:.5 G4:.5"), (29, "F4:.5 D4:.5")):
		s.tune("piano", "piano", t, line, 0.2, 1.0, 0.1, over=0.9, release=0.9)
	for t, line in ((36, "A4:1 C5:1 F5:1"), (42, "D5:1 Bb4:1 A4:1")):
		s.tune("piano", "piano", t, line, 0.28, 1.0, 0.1, over=0.9, release=0.9)
	s.tune("flute", "flute", 48, THEME_A + " " + THEME_END, 0.42, 1.0, -0.12)
	for t, line in ((52, "F4:1 A4:1"), (58, "A4:1 F4:1"), (64, "F4:1 D4:1"), (73, "A4:1 D5:2"), (76, "Bb4:1 A4:2"), (79.5, "F5:1.5")):
		s.tune("piano", "piano", t, line, 0.24, 1.0, 0.1, over=0.9, release=1.2)
	return s.render({"harp": ("chamber", 0.16, 0.65), "strum": ("chamber", 0.14, 0.42), "pad": ("hall", 0.3, 0.42), "piano": ("chamber", 0.2, 1.1), "flute": ("hall", 0.24, 0.68)},
		{"strum": ((900, -2, 0.8),)}, ((3600, 3, 0.5),), ((0, -4), (12, -1), (36, -2.5), (48, 1), (72, 0), (84, -4)))


@sound("mus_explore", 1, -21, q=4, passage=True)
def _(r, v):
	"""The city under the leaves: wide air, the theme on a felt piano, then strings and flute take it up."""
	s = Score(r, 40 * 3, 0.9, tail=8)
	loop = [("Bb1", "Bb2 F3", "D4 A4"), ("A1", "A2 F3", "C4 F4"), ("C2", "C3 G3", "E4 G4"), ("D2", "D3 A3", "C4 F4"), ("A1", "A2 F3", "C4 A4"), ("Bb1", "Bb2 F3", "D4 F4"), ("G1", "G2 D3", "Bb3 F4"), ("C2", "C3 G3", "C4 E4")]
	end = loop[:6] + [("A1", "A2 E3", "C#4 G4"), ("D2", "D3 A3", "D4 F4")]
	bars = [loop[0], loop[0], loop[4], loop[4], loop[6], loop[7]] + loop + [loop[5], loop[4], loop[6], loop[3], loop[5], loop[7]] + loop + [loop[5], loop[4]] + end + [end[7]] * 2
	for i in range(0, 38, 1):
		root, mid_, up = bars[i]
		t = i * 3
		loud = 0.24 if i < 20 else 0.4 if i < 28 else 0.26
		same = i + 1 < len(bars) and bars[i + 1] is bars[i]
		if i and bars[i - 1] is bars[i]:
			continue
		d = 6.0 if same else 3.0
		s.on("low", "bass", t, midi(root) + 12 if midi(root) < 29 else root, d + 0.2, loud, 0.8, 0.0, attack=0.6, release=0.9, shape=0.3)
		for k, n in enumerate(mid_.split()):
			s.on("low", "cello", t, n, d + 0.25, loud * 0.9, 1.0, -0.2 + 0.3 * k, attack=0.7, release=1.0, shape=0.35)
		for k, n in enumerate(up.split()):
			s.on("high", "viola" if k == 0 else "violins", t + 0.05, n, d + 0.3, loud * 0.85, 1.0, 0.35 - 0.7 * k, attack=0.9, release=1.1, shape=0.35)
	for i in range(6, 38):                       # the harp lets a few drops fall
		if i in (20, 21, 22, 23, 24, 25, 26, 27) or i % 2 == 0:
			root, mid_, up = bars[i]
			ns = (mid_ + " " + up).split()
			for k, at in enumerate((0, .5, 1, 1.5) if 20 <= i < 28 else (0.5, 1.5)):
				s.on("harp", "harp", i * 3 + at, ns[k] if 20 <= i < 28 else ns[2 + k], 2.5, 0.26, 1.0, 0.4, release=1.0)
	s.tune("piano", "piano", 4, "A4:1.5 G4:.5 D5:2 -:1 C5:1 A4:3", 0.3, 1.0, 0.05, over=1.4, release=1.4)
	s.tune("piano", "piano", 18, THEME_A + " " + THEME_B, 0.4, 1.0, 0.05, over=0.7, release=0.9)
	s.tune("piano", "piano", 18, "D3:3 | F3:3 | C3:3 | D3:3 | F3:3 | Bb2:3 | D3:3 | C3:3", 0.22, 1.0, -0.05, over=0.5, release=0.9)
	s.tune("flute", "flute", 42, "D5:1.5 C5:.5 F5:1 | C5:3 | Bb4:1.5 A4:.5 D5:1 | A4:3 | F4:1 A4:1 D5:1 | E5:2.6", 0.36, 1.0, 0.25)
	s.tune("lead", "violins", 60, THEME_A + " " + THEME_B, 0.56, 1.0, -0.15, over=0.12, attack=0.1)
	s.tune("lead", "cello", 60, THEME_A + " " + THEME_B, 0.42, 0.9, 0.15, octave=-1, over=0.12, attack=0.1)
	s.tune("flute", "flute", 72, THEME_B.replace("G4:3", "G4:2.6"), 0.4, 0.9, 0.25)
	s.tune("piano", "piano", 84, "D5:1 C5:1 A4:4", 0.26, 1.0, 0.05, over=1.0, release=1.4)
	s.tune("piano", "piano", 90, THEME_A + " " + THEME_END, 0.36, 1.0, 0.05, over=0.8, release=1.6)
	s.tune("piano", "piano", 115, "A4:1 D5:4", 0.2, 1.0, 0.05, over=1.0, release=3.0)
	return s.render({"low": ("hall", 0.26, 0.42), "high": ("hall", 0.32, 0.42), "harp": ("hall", 0.3, 0.6), "piano": ("hall", 0.24, 1.25), "flute": ("hall", 0.36, 0.7), "lead": ("hall", 0.28, 0.95)},
		{"low": ((180, -2.5, 0.8),)}, ((3600, 4, 0.5), (9000, 2, 0.6)), ((0, -5), (18, -3), (42, -4), (58, -1), (72, 0.5), (84, 1), (96, -1), (112, -3), (120, -6)))


@sound("mus_night", 1, -22, q=4, passage=True)
def _(r, v):
	"""Night walk: a few piano notes, bowed glass and metal, a cello that hums the theme to itself."""
	s = Score(r, 22 * 4, 60 / 52.0, tail=9)
	bars = [("D3 A3 E4 F4", "D2", "A4 E5"), ("Bb2 F3 D4 A4", "Bb1", "A4 D5"), ("F2 C3 A3 G4", "F2", "G4 C5"), ("E3 G3 C4 D4", "C2", "G4 E5"),
		("G2 D3 Bb3 F4", "G2", "A4 D5"), ("F3 A3 D4 E4", "F2", "A4 F5"), ("Eb3 Bb3 D4 G4", "Eb2", "Bb4 D5"), ("A2 E3 D4 -", "A1", "A4 E5")]
	order = [0, 1, 0, 1] + list(range(8)) + list(range(8)) + [1, 0]
	for i, b in enumerate(order):
		fig, low, halo = bars[b]
		t = i * 4
		ns = fig.split()
		if i == 21:
			s.chord("piano", "piano", t, "D2 A2 F3 A3 E4", 7, 0.26, 1.0, 0.2, 0.16, release=4.0)
		else:
			for k, at in enumerate((0, .5, 1, 2)):
				if ns[k] != "-" and not (i in (2, 3) and k == 3):
					s.on("piano", "piano", t + at, ns[k], 4.2 - at, (0.3, 0.22, 0.24, 0.26)[k] * r.uniform(0.9, 1.08), 1.0, -0.15 + 0.1 * k, 0.02, release=1.4)
			if b == 7:                              # the suspension gives way
				s.on("piano", "piano", t + 3, "C#4", 1.4, 0.2, 1.0, 0.05, release=1.2)
		if i % 2 == 0:                             # a halo that comes and goes
			for k, n in enumerate(halo.split()):
				s.on("halo", "vibes_bow" if k else "glasses", t + 0.5 * k, n, 6.2, 0.3, 1.0, -0.6 + 1.2 * k, attack=2.2, release=2.8, shape=0.8)
		if 4 <= i < 20:
			s.on("deep", "bass", t, midi(low) + (12 if midi(low) < 28 else 0), 3.8, 0.2, 1.0, 0.0, attack=0.8, release=1.2, shape=0.5)
	s.tune("hand", "piano", 16, "A4:1.5 G4:.5 D5:2 | C5:1 A4:3 | A4:1.5 G4:.5 C5:2 | E4:1 G4:3 | Bb4:1.5 A4:.5 F5:2 | E5:1 D5:3 | D5:1.5 C5:.5 Bb4:2 | A4:4", 0.36, 1.0, 0.12, over=1.2, release=1.4)
	s.tune("cello", "cello", 48, "A3:1.5 G3:.5 D4:2 | C4:1 A3:2.6 -:.4 | A3:1.5 G3:.5 C4:2 | E3:1 G3:2.6 -:.4 | Bb3:1.5 A3:.5 F4:2 | E4:1 D4:2.6 -:.4 | D4:1.5 C4:.5 Bb3:2 | A3:3.6", 0.42, 1.0, -0.12, over=0.14, attack=0.12)
	for t, n, d in ((48, "A4", 7), (56, "G4", 6.5), (64, "D5", 7), (72, "Bb4", 3.7), (76, "A4", 3.6)):
		s.on("far", "voice_u", t, n, d, 0.4, 1.0, 0.3, attack=2.4, release=2.6)
	for t, n in ((51, "E5"), (59, "C5"), (67, "A5"), (75, "D5"), (81, "A5"), (82, "D5"), (83, "E5")):
		s.on("hand", "piano", t, n, 4, 0.17, 1.0, 0.25, 0.03, release=2.0)
	return s.render({"piano": ("hall", 0.26, 0.75), "hand": ("hall", 0.32, 1.2), "halo": ("hall", 0.5, 0.26), "deep": ("hall", 0.25, 0.55), "cello": ("hall", 0.3, 0.7), "far": ("hall", 0.9, 0.22)},
		{"cello": ((250, 1.5, 1.0),), "halo": ((3300, -12, 0.5),)}, ((3200, 5, 0.5), (8000, 3, 0.6)), ((0, -3), (16, -1), (46, -2), (48, 0), (72, 1.5), (80, -2), (88, -5)))


@sound("mus_forest", 1, -21, q=4, passage=True)
def _(r, v):
	"""Le Berceau and Les Serres: steel pan and harp turning slowly in six, a recorder among the trunks,
	low strings like moss. Dorian on A, 46 bars."""
	s = Score(r, 46 * 6, 0.4, tail=8)
	C = {"Am": ("A2", "A3 E4 A4 B4", "A2 E3 C4"), "D": ("F#2", "A3 D4 E4 A4", "F#2 D3 A3"), "F": ("F2", "A3 C4 E4 A4", "F2 C3 A3"), "C": ("E2", "G3 C4 E4 G4", "E2 C3 G3"), "Em": ("E2", "G3 B3 E4 G4", "E2 B2 G3")}
	verse = ["Am", "Am", "D", "D", "F", "F", "C", "C", "Am", "Am", "Em", "Em", "D", "F", "Am", "Am"]
	bars = ["Am", "Am", "D", "Am"] + verse + ["F", "F", "C", "C", "D", "D", "Am", "Am"] + verse[:14] + ["Am"] * 4
	for i, c in enumerate(bars):
		t = i * 6
		root, pan, low = C[c]
		ns = pan.split()
		if i < 44:
			for k, (n, at, vel) in enumerate(((0, 0, .46), (1, 2, .3), (2, 3, .4), (3, 5, .26))):
				if (20 <= i < 24 and k % 2) or (r.random() < 0.12 and k):
					continue
				if i % 4 == 3 and k == 3:
					n, at = 1, 4
				s.on("pan", "hang", t + at, ns[n], 4, vel * r.uniform(0.85, 1.12), 1.0, -0.35 + 0.22 * n, 0.014)
		if i % 2 == 0 and i < 44:
			s.on("harp", "harp", t, root, 8 if bars[i + 1] == c else 5.6, 0.34, 1.0, 0.15, release=1.0)
			if i % 4 == 2:
				for k, n in enumerate(low.split()[1:]):
					s.on("harp", "harp", t + 1 + k, n, 6, 0.24, 1.0, 0.25, release=1.2)
		if i >= 4 and i < 44 and (i == 0 or bars[i - 1] != c or i in (4, 28)):
			run = 1
			while i + run < 44 and bars[i + run] == c and run < 2:
				run += 1
			for k, n in enumerate(low.split()):
				s.on("moss", ("bass", "cello", "viola")[k] if midi(n) >= 28 else "cello", t, n, 6 * run + 0.3, 0.26 if i < 28 else 0.34, 1.0, (0.0, -0.25, 0.3)[k], attack=1.0, release=1.4, shape=0.45)
	one = "E5:2 D5:1 A5:3 | G5:2 E5:3.6 -:.4 | F#5:2 E5:1 D5:5.6 -:3.4 | C5:2 B4:1 E5:3 | D5:2 C5:3.6 -:.4 | D5:2 C5:1 G4:5.6 -:3.4 | E5:2 D5:1 A5:3 | C6:2 B5:3.6 -:.4 | G5:2 F#5:1 E5:5.6 -:3.4 | F#5:2 E5:1 A4:3 | C5:2 B4:1 A4:3 | A4:8"
	s.tune("rec", "alto_rec", 24, one, 0.46, 1.0, 0.1)
	s.tune("reed", "clarinet", 120, "A3:3 C4:3 | E4:5.6 -:.4 | G4:2 E4:1 D4:3 | C4:5.6 -:.4 | A3:2 D4:1 F#4:3 | A4:2 F#4:3.6 -:.4 | E4:9", 0.4, 1.0, -0.22, over=0.1)
	s.tune("song", "viola", 168, "E4:2 D4:1 A4:3 | G4:2 E4:3.6 -:.4 | F#4:2 E4:1 D4:5.6 -:3.4 | C4:2 B3:1 E4:3 | D4:2 C4:3.6 -:.4 | D4:2 C4:1 G3:5.6 -:3.4 | E4:2 D4:1 A4:3 | C5:2 B4:3.6 -:.4 | G4:2 F#4:1 E4:5.6 -:3.4 | F#4:2 E4:1 A3:3 | C4:2 B3:1 A3:3 | A3:8", 0.44, 1.0, -0.2, over=0.12, attack=0.12)
	for t, line in ((186, "D6:1 A5:1 F#5:1"), (210, "G5:1 E5:1 C5:1"), (234, "B5:1 G5:1 E5:1"), (252, "E5:2 A5:4")):      # echoes higher up
		s.tune("echo", "ocarina" if t < 250 else "alto_rec", t, line.replace("D6", "D5") if t == 186 else line, 0.3, 1.0, 0.45)
	for t, n, d in ((120, "A4", 12), (132, "G4", 12), (144, "F#4", 12), (156, "E4", 11), (216, "A4", 11), (228, "B4", 11)):
		s.on("far", "voice_o", t, n, d, 0.36, 1.0, 0.25, attack=2.0, release=2.4)
	for t, n in ((9, "E5"), (22, "A4"), (57, "B4"), (69, "G4"), (123, "E5"), (128, "A5"), (136, "G5"), (141, "D5"), (147, "F#5"), (158, "E5"), (164, "A4"), (249, "E5"), (258, "B4"), (262, "E5")):
		s.on("tines", "kalimba", t, n, 6, 0.3, 1.0, 0.5, release=0.8)
	s.chord("harp", "harp", 264, "A2 E3 A3 B3 E4 A4", 12, 0.32, 1.0, 0.4, 0.12, release=3.0)
	return s.render({"pan": ("hall", 0.2, 0.5), "harp": ("hall", 0.24, 0.6), "moss": ("hall", 0.28, 0.42), "rec": ("hall", 0.32, 0.95), "reed": ("hall", 0.3, 0.75), "song": ("hall", 0.28, 1.1), "echo": ("hall", 0.6, 0.45), "far": ("hall", 0.9, 0.26), "tines": ("hall", 0.35, 0.5)},
		{"moss": ((200, -2, 0.8),)}, ((3200, 5, 0.5), (8000, 4, 0.6)), ((0, -4), (24, -1), (72, 1), (96, -1), (120, -3.5), (164, -2), (168, 1), (216, 2), (252, -2), (276, -6)))


@sound("mus_coast", 1, -21, q=4, passage=True)
def _(r, v):
	"""Port Azur and the high moors: strings that swell like a slow sea, a lone fiddle, a horn over the
	hills, plucked strings like rigging. G major, 30 bars."""
	s = Score(r, 30 * 4, 60 / 66.0, tail=8)
	A = [("G1", "G2 D3 B3", "D4 G4"), ("F#1", "F#2 D3 A3", "D4 A4"), ("E1", "E2 B2 G3", "D4 G4"), ("C2", "C2 G2 E3", "D4 G4"), ("B1", "B2 D3 G3", "D4 G4"), ("C2", "C3 G3", "E4 G4"), ("A1", "A2 E3 G3", "C4 E4"), ("D2", "D2 A2 F#3", "D4 A4")]
	B = [("E1", "E2 B2 G3", "E4 B4"), ("B1", "B2 F#3", "D4 A4"), ("C2", "C3 G3", "E4 G4"), ("B1", "B2 D3 G3", "D4 G4"), ("A1", "A2 E3 G3", "C4 E4"), ("E1", "E2 B2 G3", "D4 G4"), ("F1", "F2 C3 A3", "C4 F4"), ("D2", "D3 A3", "D4 G4")]
	open_ = ("G1", "G2 D3", "D4 G4")
	bars = [open_] * 4 + A + B + A[:7] + [A[7]] + [open_, open_]
	for i, (root, low, up) in enumerate(bars):
		t = i * 4
		if i in (1, 3, 29):
			continue
		d = 8.0 if i in (0, 2, 28) else 4.0
		wave = (0.22, 0.34)[i % 2] + (0.06 if 12 <= i < 28 else 0.0)
		s.on("low", "bass", t, midi(root) + (12 if midi(root) < 28 else 0), d + 0.2, wave, 0.8, 0.0, attack=0.7, release=1.2, shape=0.4)
		for k, n in enumerate(low.split()):
			s.on("low", "cello", t, n, d + 0.3, wave, 1.0, -0.3 + 0.25 * k, attack=0.8, release=1.3, shape=0.45)
		for k, n in enumerate(up.split()):
			s.on("high", "viola" if k == 0 else "violins", t + 0.1, n, d + 0.3, wave * 0.9, 1.0, 0.35 - 0.7 * k, attack=1.1, release=1.4, shape=0.5)
		if 4 <= i < 12 or 20 <= i < 27:          # each bar a small wave runs up the harp
			ns = (low + " " + up).split()
			for k, n in enumerate(ns[:5]):
				s.on("harp", "harp", t + k * 0.5, n, 3, 0.2 + 0.035 * k, 1.0, -0.4 + 0.2 * k, release=1.0)
	for t, line in ((3, "D5:.5 G5:1.5"), (7, "G5:.5 D5:1.5"), (11, "D5:.5 A5:2"), (14.5, "G5:.5 D6:2"), (30.5, "A5:.5 D5:2"), (46.5, "D5:.5 A5:2"), (62.5, "G5:.5 D5:2"), (74.5, "C6:.5 A5:2"), (113, "D5:.5 G5:.5 D6:3")):
		s.tune("rigging", "psaltery", t, line, 0.26, 1.0, 0.5, over=1.0, release=1.2)
	tune = "D5:1.5 C5:.5 G5:2 | F#5:1 D5:3 | E5:1.5 D5:.5 B5:2 | A5:1 G5:2.7 -:.3 | G5:1.5 F#5:.5 D5:2 | E5:3 C5:1 | B4:1 C5:1 E5:2 | "
	s.tune("fiddle", "violin", 16, tune + "D5:3.6", 0.46, 1.0, -0.12, over=0.12, attack=0.07)
	s.tune("horn", "horn", 48, "B4:3 A4:1 | F#4:3.6 -:.4 | G4:2 A4:1 B4:1 | D4:3.6 -:.4 | C5:3 B4:1 | G4:3.6 -:.4 | A4:2 C5:2 | D5:3.7", 0.42, 1.0, 0.25, over=0.1, attack=0.06)
	s.tune("flute", "flute", 80, tune + "D5:1.5 F#5:.5 A5:2 | G5:5", 0.44, 1.0, 0.28)
	s.tune("fiddle", "violin", 80, tune + "D5:1.5 F#5:.5 A5:2 | G5:6", 0.5, 0.9, -0.12, over=0.12, attack=0.07)
	for t, n, d in ((48, "E4", 7), (56, "G4", 7), (64, "E4", 7), (72, "F4", 3.8), (76, "D4", 3.8)):
		s.on("far", "voice_o", t, n, d, 0.36, 1.0, -0.3, attack=2.0, release=2.2)
	for t, d in ((10, 4), (44, 4), (76, 4)):      # surf in the cymbals
		s.lay("surf", t, hit(r, "son_vcsl/cymbal", r"cresc_4s", 0.3, 9.0, 0.9, 6000), 1.0, 0.0)
	return s.render({"low": ("hall", 0.26, 0.42), "high": ("hall", 0.32, 0.42), "harp": ("hall", 0.26, 0.45), "rigging": ("hall", 0.4, 0.36), "fiddle": ("hall", 0.28, 1.15), "horn": ("hall", 0.42, 0.62), "flute": ("hall", 0.36, 0.58), "far": ("hall", 0.9, 0.24), "surf": ("hall", 0.3, 0.2)},
		{"low": ((190, -2, 0.8),)}, ((3600, 3, 0.5), (9000, 2, 0.6)), ((0, -6), (16, -2), (46, 0), (48, -3.5), (76, 0), (80, 2), (108, 3), (113, 0), (120, -5)))


@sound("mus_rust", 1, -21, q=4, passage=True)
def _(r, v):
	"""Les Fonderies: a machine that forgot why it turns. Plucked bass, wooden bars, bowed iron, and a
	clarinet that remembers the theme. D minor with a phrygian shadow, 28 bars."""
	s = Score(r, 28 * 4, 1.0, tail=9)
	A = [("D2", "D4 A3 F4 A3", "F3 A3"), ("D2", "D4 A3 E4 A3", "F3 A3"), ("Bb1", "D4 A3 F4 A3", "D3 A3"), ("Bb1", "D4 A3 F4 Bb3", "D3 F3"), ("G1", "D4 Bb3 E4 Bb3", "D3 Bb3"), ("G1", "D4 Bb3 E4 G3", "E3 Bb3"), ("Eb2", "D4 Bb3 G4 Bb3", "G3 Bb3"), ("A1", "D4 A3 E4 A3", "E3 A3")]
	bars = [A[0], A[1]] * 2 + A + A + [A[2], A[4], A[6], A[7]] + [A[0]] * 4
	for i, (root, bars_, pad) in enumerate(bars):
		t = i * 4
		low = midi(root) + (12 if midi(root) < 28 else 0)
		if i < 26:
			s.on("pulse", "bass_pizz", t, low, 2.4, 0.46, 1.0, -0.05, release=0.7)
			s.on("pulse", "bass_pizz", t + 2.5, low + (0 if i % 2 else 7), 1.3, 0.3, 1.0, -0.05, release=0.5)
			s.lay("iron", t + 1.5 + r.normal(0, .02), hit(r, "son_vcsl/brake_drum", "YarnM_v1|Susp_v1", 0.22, 2.2, 0.94, 2200), 1.0, 0.45)
			if i % 2:
				s.lay("iron", t + 3.5 + r.normal(0, .02), hit(r, "son_vcsl/brake_drum", "YarnM_v2|Susp_v1", 0.14, 1.8, 1.12, 2600), 1.0, -0.5)
			if i >= 4:
				s.lay("iron", t, hit(r, "son_vcsl/bass_drum", "hit_pp|hit_mp", 0.3, 2.5, 1.0, 500), 1.0, 0.0)
		if 2 <= i < 26 and not 12 <= i < 14:       # wooden bars: a clockwork with a tooth missing
			ns = bars_.split()
			for k in range(8):
				if k == 5 or (k == 7 and i % 2 == 0) or r.random() < 0.06:
					continue
				s.on("wood", "marimba", t + k * .5, ns[k % 4], 0.9, (0.34 if k % 4 == 0 else 0.22) * r.uniform(0.85, 1.12), 1.0, 0.35 - 0.12 * (k % 4), 0.010, release=0.4)
		if i >= 4 and i < 27:
			for k, n in enumerate(pad.split()):
				s.on("pad", "cello" if k == 0 else "viola", t, n, 4.2, 0.24 if i < 12 else 0.32, 1.0, -0.3 + 0.6 * k, attack=1.0, release=1.4, shape=0.4)
	song = "A4:1.5 G4:.5 D5:2 | C5:1 A4:2.7 -:.3 | F4:1.5 A4:.5 D5:2 | C5:1 A4:2.7 -:.3 | Bb4:1.5 A4:.5 G4:2 | E4:3.6 -:.4 | G4:1.5 F4:.5 D4:2 | E4:2 C#4:1.7"
	s.tune("reed", "clarinet", 16, song, 0.46, 1.0, 0.1, over=0.1)
	s.tune("cello", "cello", 48, song, 0.5, 1.0, -0.15, octave=-1, over=0.12, attack=0.1)
	for t, line in ((52, "E5:.5 A5:2"), (60, "D5:.5 F5:2"), (70, "Bb4:.5 E5:2"), (76, "D5:.5 G5:1")):
		s.tune("keys", "piano", t, line, 0.24, 1.0, 0.25, over=1.5, release=1.6)
	s.tune("reed", "clarinet", 80, "D5:1.5 C5:.5 A4:2 | Bb4:1.5 A4:.5 E4:2 | G4:1.5 F4:.5 D4:2 | E4:2 C#4:2 | D4:6", 0.4, 1.0, 0.1, over=0.1)
	for i in (0, 4, 8, 12, 16, 20, 24):           # low octaves on the piano, like a door far below
		s.chord("keys", "piano", i * 4, "D2 D3" if i not in (20,) else "Bb1 Bb2", 6, 0.3, 1.0, 0.1, release=2.5)
	for t, n in ((6, "A4"), (22, "A4"), (38, "D5"), (54, "E5"), (70, "Bb4"), (94, "E5"), (102, "A4")):
		s.on("bowed", "vibes_bow", t, n, 5, 0.34, 1.0, 0.55, attack=1.6, release=2.4, shape=0.7)
	for t in (14, 46, 78):
		s.lay("groan", t, hit(r, "son_vcsl/brake_drum", "Bowed", 0.3, 5.0, 0.8, 2400), 1.0, -0.55)
	s.lay("groan", 100, hit(r, "son_vcsl/gong", "_p|2_mp", 0.4, 11.0, 0.8, 1500), 1.0, 0.0)
	s.chord("keys", "piano", 104, "D2 A2 E3 F3 A3", 8, 0.22, 1.0, 0.2, 0.14, release=4.0)
	return s.render({"pulse": ("chamber", 0.14, 0.62), "iron": ("hollow", 0.22, 0.6), "wood": ("chamber", 0.24, 0.45), "pad": ("hall", 0.3, 0.36), "reed": ("hall", 0.3, 0.8), "cello": ("hall", 0.26, 0.85), "keys": ("hall", 0.34, 0.65), "bowed": ("hall", 0.5, 0.35), "groan": ("hollow", 0.4, 0.16)},
		{"pulse": ((62, -4, 0.9), (700, 3, 0.8)), "bowed": ((3300, -12, 0.5),)}, ((3200, 5, 0.5), (8000, 4, 0.6)), ((0, -5), (16, -2), (46, -1), (48, 1), (76, 2), (80, -2), (96, -3), (112, -6)))


# ================================================================ the hunt

E8 = 1.875 / 12.0                         # one eighth note of the hunt, in seconds: bars of 12/8
ROOTS = ["D", "D", "Bb", "Bb", "G", "G", "Eb", "A"]        # two bars each, sixteen bars
FIGURE = {"D": ("D2", "D2", "A2", "D3", "F2", "D3"), "Bb": ("Bb1", "Bb2", "F2", "Bb2", "D2", "Bb2"), "G": ("G1", "G2", "D2", "G2", "Bb1", "G2"),
	"Eb": ("Eb2", "Eb2", "Bb2", "Eb3", "G2", "Eb3"), "A": ("A1", "A2", "E2", "A2", "C#2", "A2")}
UPPER = {"D": ("D4", "F4", "A4"), "Bb": ("D4", "F4", "Bb4"), "G": ("D4", "G4", "Bb4"), "Eb": ("Eb4", "G4", "Bb4"), "A": ("C#4", "E4", "A4")}


def beats_of(pattern):
	return [(i, {"X": 1.0, "x": 0.62, "o": 0.36}[c]) for i, c in enumerate(pattern) if c != "."]


class Bank:
	"""A few versions of every short note, made once: no two in a row alike."""

	def __init__(self, r, size=3):
		self.r, self.size, self.notes, self.turn = r, size, {}, {}

	def get(self, key, make):
		if key not in self.notes:
			self.notes[key] = [make() for _ in range(self.size)]
			self.turn[key] = int(self.r.integers(self.size))
		self.turn[key] = (self.turn[key] + int(self.r.integers(1, max(2, self.size)))) % self.size
		return self.notes[key][self.turn[key]]


def big_drum(r, vel):
	"""A bass drum recorded in a hall, with the skin of a larger one under it."""
	x = hit(r, "son_vcsl/bass_drum", "hit_(f|ff|mf)", 0.85 * vel, 1.6, r.uniform(0.94, 1.0))
	y = taiko(r, 52, vel, 1.0)
	m = max(len(x), len(y))
	out = np.zeros((m, 2))
	out[:len(x)] += x
	out[:len(y)] += 0.55 * y[:, None]
	return out


@sound("mus_combat", 1, -18, True, 4)
def _(r, v):
	"""The hunt, two minutes without a repeat: short bows of cellos and basses, skins and iron, the theme in
	the horns, a stretch where the hunter is the prey, then violins in cross rhythm and everybody together."""
	bars = 64
	s = Score(r, bars * 12, E8, loop=True, tail=5)
	bank = Bank(r)
	bigs = ["X.....x..X..", "X.....x..x.X", "X..x..X.....", "X.....X.x.XX"]
	mids = ["...x..x..x.x", "..xx....x..x", "...x.xx..x..", "..x..x.xXxXX"]
	skins = ["o.xo.xo.xo.x", "oxoo.xo.xoox", "o.xo.xooxo.x", "oxxoxxoxxXXX"]

	def bow(at, inst, n, vel, d=1.4, g=1.0, pan=0.0):
		x = bank.get((inst, n, vel > 0.6, d), lambda: note(r, inst, n, d * E8, 0.9 if vel > 0.6 else 0.5, release=0.12))
		s.log.append((inst, at, midi(n), 1, vel))
		s.lay("low" if inst in ("cello_spic", "bass_spic") else "high", at + r.normal(0, 0.03), x, g * (0.45 + 0.55 * vel), pan)

	def drum(track, at, key, make, vel, pan=0.0):
		s.lay(track, at + r.normal(0, 0.035), bank.get(key, make), vel, pan)
	for bar in range(bars):
		b0, k = bar * 12, bar % 4
		root = ROOTS[(bar // 2) % 8]
		prey = 16 <= bar < 22
		thin = 32 <= bar < 40
		for i, vel in beats_of("X.....o....." if prey or thin and k < 3 else bigs[k]):
			drum("drums", b0 + i, "big", lambda: big_drum(r, 1.0), 0.9 * vel, r.uniform(-0.12, 0.05))
		if not prey and bar >= 2 and not thin:
			for i, vel in beats_of(mids[k]):
				drum("drums", b0 + i, "mid", lambda: hit(r, "son_vcsl/tom_low", "HitM_v[34]", 0.9, 1.0, r.uniform(0.86, 0.92)), 0.6 * vel, 0.3)
		if bar >= 4 and not prey:
			for i, vel in beats_of(skins[k]):
				drum("perc", b0 + i, "skin%d" % (i % 3 > 0), lambda i=i: hit(r, "son_vcsl/frame_drum", "HDrumL_Hit_v[23]" if i % 3 == 0 else "HDrumS_Hit(Muted)?_v[23]", 0.8, 0.7), 0.42 * vel, -0.35)
		if 8 <= bar < 16 or 24 <= bar < 32 or bar >= 40:
			for i in range(12):
				drum("perc", b0 + i, "seed%d" % (i % 3 > 0), lambda i=i: hit(r, "son_vcsl/shaker", "HighFaster_Down" if i % 3 == 0 else "HighFaster_Up", 0.6, 0.2), 0.4 if i % 3 == 0 else 0.2, 0.45)
		fig = FIGURE[root]
		if prey:                                     # hunted: a pulse, held breath, something in the bushes
			for i in (0, 2, 6, 8):
				bow(b0 + i, "bass_spic", fig[0], 0.5, 1.4, 1.0)
			if bar % 2 == 0:
				s.on("trem", "trem", b0, UPPER[root][2], 23, 0.34, 1.0, 0.3, attack=1.6, release=0.8)
				s.on("trem", "trem", b0 + 2, midi(UPPER[root][2]) + 1, 20, 0.26, 1.0, -0.3, attack=1.8, release=0.8)
			for i in ((3, 4.5, 10) if bar % 2 else (7, 9.5)):
				s.lay("perc", b0 + i, hit(r, "son_vcsl/cajon", "hit3_(p|mp)", 0.4, 0.4, r.uniform(0.9, 1.3)), 0.5, r.uniform(-0.8, 0.8))
		else:
			for i in range(12):
				n = fig[i % 6] if not (k == 3 and i >= 9) else fig[(11 - i) * 2 % 6]
				acc = i % 3 == 0
				if thin and i % 2:
					continue
				bow(b0 + i, "cello_spic", midi(n) if midi(n) >= 36 else midi(n) + 12, 0.95 if acc else 0.55, 1.4, 1.0, -0.15)
				if acc or (i % 3 == 2 and not thin):
					bow(b0 + i, "bass_spic", midi(fig[0]), 0.95 if acc else 0.5, 1.4, 0.9, 0.05)
		if bar >= 32 and not prey:                    # violas and violins, three against two
			for j in range(6):
				n = UPPER[root][(j + bar) % 3]
				bow(b0 + j * 2, "viola_spic", n, 0.9 if j % 3 == 0 else 0.5, 1.6, 0.75, 0.35)
				if bar >= 48 or (40 <= bar and j % 3 != 1):
					bow(b0 + j * 2, "violins_spic", midi(n) + 12, 0.9 if j % 3 == 0 else 0.5, 1.6, 0.6, -0.35)
		if bar % 2 == 0 and (8 <= bar < 16 or bar >= 24) and not thin:
			for n in (fig[0], midi(fig[0]) + 7):
				s.on("brass", "trombone", b0, midi(n) + (12 if midi(n) < 34 else 0), 7, 0.62, 0.8, -0.2, release=0.35)
				s.on("brass", "trombone", b0 + 9, midi(n) + (12 if midi(n) < 34 else 0), 2, 0.6, 0.6, -0.2, release=0.25)
		if bar in (7, 15, 21, 31, 39, 47, 55, 63):
			s.lay("iron", b0 + 9, hit(r, "son_vcsl/anvil", "v2|v3", 0.6, 1.6, 0.62), 0.5, r.uniform(-0.6, 0.6))
			s.lay("iron", b0 - 4, hit(r, "son_vcsl/cymbal", "cresc_2s", 0.7, 4.0, 1.0), 0.32, 0.2)
		if bar in (12, 14, 28, 30, 44, 46, 60, 62):     # trembling semitones
			for n in (("A5", "Bb5") if bar % 4 == 2 else ("D5", "Eb5")):
				s.on("trem", "trem", b0, midi(n) - 12 if midi(n) > 84 else n, 23, 0.45, 0.8, 0.25, attack=1.2, release=0.4)

	def theme(bar, line, vel, high=True, low=True):
		"""One beat of the theme lasts eight eighths: broad over the running strings."""
		text = [(n, d * 8) for n, d in read_line(line)]
		s.tune("lead", "horn", bar * 12, text, vel, 1.0, 0.12, octave=-1, over=0.08, release=0.22)
		if low:
			s.tune("lead", "trombone", bar * 12, text, vel * 0.85, 0.5, -0.1, octave=-1, over=0.06, release=0.2)
		if high:
			s.tune("lead", "violins", bar * 12, text, vel, 0.7, -0.2, over=0.08, attack=0.05)
	first = "A4:1 G4:.5 D5:1.5 C5:1 A4:2 Bb4:1 G4:.5 Eb5:1.5 D5:1 C#5:2"
	second = "F5:1 D5:.5 Bb4:1.5 D5:1 G4:2 G5:1 F5:.5 Eb5:1.5 E5:1 C#5:2"
	theme(8, first, 0.8, False)
	theme(24, second, 0.85)
	s.tune("lead", "cello", 32 * 12, [(n, d * 8) for n, d in read_line("D4:3 F4:3 Bb3:2 D4:1 F4:3 G4:3 D4:3 Eb4:2 D4:1 C#4:2.8")][:7], 0.75, 1.0, -0.1, over=0.08, attack=0.06)
	theme(40, first, 0.8, True, False)
	theme(56, second, 0.95)
	return s.render({"drums": ("stage", 0.24, 1.0), "perc": ("stage", 0.2, 0.9), "low": ("stage", 0.2, 1.15), "high": ("stage", 0.24, 0.7), "brass": ("hall", 0.2, 0.7),
		"lead": ("hall", 0.22, 1.35), "trem": ("hall", 0.3, 0.5), "iron": ("hollow", 0.4, 0.5)},
		{"drums": ((50, -9, 0.6), (190, 1, 0.8), (2400, 4, 0.7)), "low": ((62, -5, 0.7), (1500, 4, 0.7))}, ((2800, 3, 0.5), (7000, 3, 0.6), (300, -2, 0.7)))


@sound("mus_rage", 1, -19, True, 4)
def _(r, v):
	"""Second layer of the hunt (32 bars, half its length, same harmony): war drums, low brass, shouted voices."""
	s = Score(r, 32 * 12, E8, loop=True, tail=5)
	bank = Bank(r, 4)
	pats = ["XxxXxxXxxXXX", "X.xXxxX.xXxX", "XxxX.xXxxXxx", "XXXXxXXXXXXX"]
	for bar in range(32):
		b0, k = bar * 12, bar % 4
		root = ROOTS[(bar // 2) % 8]
		for i, vel in beats_of(pats[k]):
			war = bank.get("war%d" % (i % 3 == 0), lambda i=i: hit(r, "son_vcsl/tom_low" if i % 3 == 0 else "son_vcsl/tom", "HitM_v[34]", 0.95, 1.1, r.uniform(0.8, 0.95)))
			s.lay("war", b0 + i + r.normal(0, 0.035), war, vel * 0.72, 0.4 if i % 2 else -0.4)
			if i % 3 == 2 and r.random() < 0.6:
				s.lay("war", b0 + i + 0.5 + r.normal(0, 0.03), war, vel * 0.36, 0.2)
		for i in ((0, 6) if k != 3 else (0, 3, 6, 9)):
			s.lay("war", b0 + i, bank.get("big", lambda: big_drum(r, 1.0)), 0.9)
		for i in (3, 9):
			s.lay("iron", b0 + i + r.normal(0, 0.03), bank.get("anvil", lambda: hit(r, "son_vcsl/anvil", "v2|v3", 0.8, 1.2, r.uniform(0.7, 0.78))), 0.3, 0.3)
		f = midi(FIGURE[root][0])
		for i in (0, 1.5, 3, 6, 7.5, 9):               # low brass grinding in dotted steps
			acc = i in (0, 6)
			x = bank.get(("brass", root, acc), lambda: drive(note(r, "trombone", f + 12 if f < 34 else f, 1.3 * E8, 0.9 if acc else 0.7, release=0.10) * 2.2, 1.7))
			s.lay("brass", b0 + i, x, 0.42 if acc else 0.28, -0.12)
			s.lay("brass", b0 + i, bank.get(("horn", root, acc), lambda: note(r, "horn_stac", f + 12, 0.24, 0.9, release=0.1)), 0.5 if acc else 0.32, 0.25)
		if bar % 2 == 1:                               # shouted voices on the off-beats
			for n in (UPPER[root][0], UPPER[root][2]):
				for at, d in ((6, 0.28), (9, 0.42)):
					s.lay("voices", b0 + at, voices(r, midi(n) - 12, d, 0.95, "a", 0.04, 0.3, 10), 1.15)
		if k == 2:                                     # horns climbing by semitones into the next phrase
			for i, n in enumerate(("D4", "Eb4", "F4", "F#4")):
				s.on("horns", "horn", b0 + i * 6, n, 5.4, 0.8, 0.8, 0.3, release=0.2)
				s.on("horns", "horn", b0 + i * 6, midi(n) + 6, 5.4, 0.7, 0.5, -0.3, release=0.2)
	return s.render({"war": ("stage", 0.22, 1.0), "iron": ("hollow", 0.3, 0.6), "brass": ("stage", 0.14, 1.2), "voices": ("hall", 0.3, 1.0), "horns": ("hall", 0.25, 0.7)},
		{"war": ((50, -5, 0.6), (2600, 4, 0.7)), "brass": ((60, -4, 0.7), (900, 3, 0.8))}, ((2600, 4, 0.5), (7000, 4, 0.6), (120, -2, 0.8)))


@sound("mus_victory", 1, -18, q=5, passage=True)
def _(r, v):
	"""The theme in daylight: major, horns and violins over the harp, one long breath at the end."""
	s = Score(r, 27, 60.0 / 84.0, tail=7, slow=8)
	s.lay("drums", 0, hit(r, "son_vcsl/cymbal", "cresc_1.5s", 0.6, 4.0, 1.0), 0.4)
	for i in range(14):
		s.lay("drums", 0.15 + i * 0.13, hit(r, "son_vsco2/timpani", "Timpani2_Hit_v1", 0.16 + 0.05 * i, 1.0), 0.6)
	tune = "A4:1 G4:.5 D5:1.5 | C#5:1 A4:2 | A4:1 G4:.5 E5:1.5 | D5:1 B4:2 | F#5:1 E5:.5 D5:1.5 | B4:1 D5:2 | E5:1.5 C#5:1.5 | D5:5"
	s.tune("lead", "horn", 2, tune, 0.8, 1.0, 0.1, octave=-1, over=0.08)
	s.tune("lead", "violins", 2, tune, 0.7, 0.8, -0.2, over=0.1, attack=0.06)
	s.tune("lead", "flute", 14, "F#5:1 E5:.5 D5:1.5 | B4:1 D5:2 | E5:1.5 C#5:1.5 | D5:5", 0.6, 0.5, 0.3, octave=0)
	chords = ["G1 G2 D3 B3 D4", "D2 A2 F#3 A3 D4", "A1 A2 E3 G3 C#4", "B1 B2 F#3 B3 D4", "D2 D3 A3 F#4", "G1 G2 D3 B3 D4", "A1 A2 E3 A3 C#4", "D2 A2 D3 A3 F#4"]
	for i, c in enumerate(chords):
		b, last = 2 + i * 3, i == 7
		ns = c.split()
		d = 5.0 if last else 3.0
		s.on("strings", "bass", b, midi(ns[0]) + (12 if midi(ns[0]) < 28 else 0), d, 0.5, 0.8, 0.0, release=0.5 if not last else 2.4)
		for k, n in enumerate(ns[1:]):
			s.on("strings", "cello" if midi(n) < 55 else "viola", b, n, d, 0.55, 0.8, -0.3 + 0.2 * k, attack=0.18, release=0.45 if not last else 2.4)
		up = [midi(n) for n in ns[-3:]]
		for k, m in enumerate(up + [up[1] + 12, up[2] + 12, up[1] + 12] if not last else up + [x + 12 for x in up] + [up[0] + 24]):
			s.on("harp", "harp", b + k * (0.5 if not last else 0.22), m, 2.4, 0.55, 1.0, -0.4 + 0.13 * k, release=1.2)
		s.lay("drums", b, hit(r, "son_vcsl/bass_drum", "hit_mf|hit_f\\.", 0.7, 2.0), 0.7)
		if i in (3, 6):
			for at in (2, 2.5):
				s.lay("drums", b + at, hit(r, "son_vsco2/timpani", "Timpani2_Hit_v3", 0.5, 1.2), 0.6)
	s.lay("drums", 20.9, hit(r, "son_vcsl/cymbal", "cresc_1.5s", 0.6, 5.0, 1.0), 0.36)
	return s.render({"drums": ("hall", 0.26, 0.8), "lead": ("hall", 0.26, 1.2), "strings": ("hall", 0.26, 0.5), "harp": ("hall", 0.28, 0.6)}, {}, ((3200, 3, 0.5), (8000, 2, 0.6)))


# ================================================================ short phrases of the game

def phrase(beats, beat, build, sends, r):
	s = Score(r, beats, beat, tail=4.5, slow=0.01)
	build(s)
	return s.render(sends, {}, ((3400, 3, 0.5),))


@sound("quest_start", 1, -18)
def _(r, v):
	def go(s):
		for t, g in ((0, 0.9), (0.5, 0.45), (1, 0.7), (1.5, 1.0)):
			s.lay("d", t, big_drum(r, g), 0.6)
		s.tune("h", "horn", 0, "A3:1 G3:.5 D4:3.4", 0.85, 1.0, 0.1, over=0.05, release=0.9)
		s.tune("h", "trombone", 0, "A3:1 G3:.5 D4:3.4", 0.7, 0.5, -0.1, octave=-1, over=0.05, release=0.9)
		s.chord("b", "cello", 1.5, "D3 A3 F4", 3.4, 0.5, 0.7, release=1.2, attack=0.2)
	return phrase(5, 0.62, go, {"d": ("stage", 0.25, 0.7), "h": ("hall", 0.26, 1.0), "b": ("hall", 0.3, 0.7)}, r)


@sound("quest_clear", 1, -18)
def _(r, v):
	def go(s):
		for i, n in enumerate(("D3", "A3", "D4", "F#4", "A4", "D5")):
			s.on("p", "harp", i * 0.16, n, 5, 0.6, 1.0, (i - 2.5) * 0.2, release=1.5)
		s.tune("h", "horn", 0, "A3:1 G3:.5 D4:4", 0.7, 1.0, 0.1, over=0.05, release=1.2)
		s.tune("h", "violins", 0, "A4:1 G4:.5 D5:4", 0.62, 0.8, -0.2, over=0.06, attack=0.05, release=1.4)
		s.chord("b", "cello", 1.5, "D3 A3 F#4", 4, 0.5, 0.8, release=1.6, attack=0.2)
		s.lay("d", 1.5, big_drum(r, 0.6), 0.5)
	return phrase(5.8, 0.62, go, {"d": ("stage", 0.25, 0.7), "h": ("hall", 0.26, 1.0), "b": ("hall", 0.3, 0.6), "p": ("hall", 0.28, 0.9)}, r)


@sound("quest_fail", 1, -20)
def _(r, v):
	def go(s):
		s.tune("p", "piano", 0, "A3:1 G3:.5 D3:4", 0.42, 1.0, 0.05, over=1.2, release=2.0)
		s.tune("b", "cello", 0, "A3:1 G3:.5 D3:3.4", 0.42, 0.8, -0.1, over=0.12, attack=0.15, release=1.6)
		s.on("b", "bass", 1.5, "Bb1", 3.4, 0.35, 0.9, 0.0, attack=0.4, release=1.8)
	return phrase(5.4, 0.72, go, {"b": ("hall", 0.34, 0.8), "p": ("hall", 0.32, 1.0)}, r)


@sound("relic", 1, -21)
def _(r, v):
	def go(s):
		s.on("g", "vibes_bow", 0, "D4", 3.2, 0.5, 1.0, -0.4, attack=0.6, release=2.0)
		s.on("g", "glasses", 0.3, "A4", 3.0, 0.5, 1.0, 0.4, attack=0.7, release=2.0)
		for t, n, vel in ((0.1, "D5", .45), (0.75, "E5", .36), (1.4, "A4", .42), (2.4, "F4", .34)):
			s.on("p", "piano", t, n, 3.2, vel, 1.0, 0.1, release=1.5)
	return phrase(4.6, 1.0, go, {"g": ("hall", 0.5, 0.35), "p": ("hall", 0.38, 1.0)}, r)


@sound("vista", 1, -19)
def _(r, v):
	def go(s):
		s.chord("b", "cello", 0, "Bb2 F3", 2.5, 0.5, 1.0, attack=0.7, release=0.9)
		s.chord("b", "viola", 0.1, "D4 A4", 2.4, 0.45, 0.8, attack=0.9, release=0.9)
		s.chord("b", "cello", 2.5, "F2 C3 A3", 3.0, 0.6, 1.0, attack=0.5, release=2.4)
		s.chord("b", "violins", 2.5, "F4 G4 C5", 3.0, 0.5, 0.7, attack=0.6, release=2.4)
		s.tune("f", "flute", 0.4, "A4:1 G4:.5 D5:1.6 | C5:2.6", 0.6, 1.0, -0.12, release=0.8)
		for i, n in enumerate(("F3", "C4", "F4", "A4", "C5", "F5")):
			s.on("h", "harp", 2.5 + i * 0.13, n, 3, 0.5, 1.0, (i - 2.5) * 0.2, release=1.2)
		s.lay("c", 0.55, hit(r, "son_vcsl/cymbal", "cresc_2s", 0.5, 5.0), 0.3)
	return phrase(6.0, 1.0, go, {"b": ("hall", 0.32, 0.7), "f": ("hall", 0.36, 0.9), "h": ("hall", 0.3, 0.8), "c": ("hall", 0.3, 0.6)}, r)


@sound("ultimate_ready", 1, -20)
def _(r, v):
	def go(s):
		for i, n in enumerate(("D4", "A4", "D5", "E5", "A5")):
			s.on("h", "harp", 0.12 + i * 0.075, n, 1.6, 0.6, 1.0, (i - 2) * 0.25, release=0.9)
		s.lay("d", 0.1, big_drum(r, 0.5), 0.5)
		s.on("b", "cello", 0, "D3", 0.9, 0.62, 0.9, 0.0, attack=0.3, release=0.8)
		s.on("b", "horn", 0, "A3", 0.9, 0.62, 0.6, 0.0, attack=0.3, release=0.8)
	return phrase(1.6, 1.0, go, {"h": ("chamber", 0.26, 1.0), "d": ("stage", 0.22, 0.7), "b": ("hall", 0.26, 0.8)}, r)


# ================================================================ the echoes of the last Sunday (plus/echos.gd)

@sound("echo_wake", 2, -23)
def _(r, v):
	"""Amber coming to life: a piano note played backwards into its own beginning, and glass around it."""
	up = (("A4", "E5"), ("D5", "A5"))[v % 2]
	def go(s):
		s.on("g", "vibes_bow", 0.0, "D4" if v % 2 else "A3", 3.6, 0.42, 1.0, -0.4, attack=1.0, release=2.2)
		s.on("g", "glasses", 0.5, up[0], 3.2, 0.42, 1.0, 0.4, attack=0.9, release=2.2)
		back = note(r, "piano", up[0], 1.5, 0.5, release=0.6)[::-1]
		s.lay("p", 0.0, back, 0.55, -0.1)
		first = len(back) / SR
		s.on("p", "piano", first, up[1], 3.0, 0.34, 1.0, 0.15, release=1.8)
		s.on("p", "piano", first + 0.55, up[0], 3.0, 0.26, 1.0, -0.15, release=1.8)
	return phrase(5.0, 1.0, go, {"g": ("hall", 0.6, 0.5), "p": ("hall", 0.55, 0.8)}, r)


@sound("echo_valse", 1, -21)
def _(r, v):
	"""A fiddle alone in an open-air theatre, the evening everybody left: the theme was a waltz all along."""
	s = Score(r, 50, 0.60, tail=5.0, phrase=6, slow=5)
	at = 1.0
	for i, line in enumerate((THEME_A, THEME_B, THEME_A, THEME_END)):
		at = s.tune("v", "violin", at, line, 0.60 + 0.05 * (i == 1), 1.0, -0.12, over=0.05, attack=0.03)
	# The left hand of nobody: harp, one low note and two high ones, bar by bar.
	low = "D3 A2 F3 C3 | Bb2 F3 G2 C3 | D3 A2 F3 C3 | Bb2 F3 A2 D3".replace("|", " ").split()
	high = "F4 A4,E4 A4,A4 C5,G4 C5,F4 Bb4,A4 C5,D4 G4,E4 G4,F4 A4,E4 A4,A4 C5,G4 C5,F4 Bb4,A4 C5,E4 G4,F4 A4".split(",")
	for i, n in enumerate(low):
		b = 1.0 + i * 3
		s.on("h", "harp", b, n, 2.6, 0.42, 1.0, 0.15, release=1.0)
		for k in (1, 2):
			s.chord("h", "harp", b + k, high[i], 0.9, 0.26, 0.7, 0.3, release=0.6)
	return s.render({"v": ("hall", 0.34, 1.0), "h": ("hall", 0.42, 0.42)}, {"v": ((2600, 2.5, 0.8), (7000, 4, 0.6))}, ((180, -3, 0.7), (5200, -4, 0.7)))
