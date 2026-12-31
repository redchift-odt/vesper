"""Sounds of the gestures of the paths, of the pedlar, of the hunter's home and of the village that grows.

    python sounds_chemins.py [name ...]        writes friches/sites/chemins/sons/<name>.ogg, one file each

Same tools as sounds.py; notes come from the CC0 libraries listed in friches/sfx/CREDITS_SON.md. The music is
ours: the waltz of the gramophone is the theme of the game, as if it had always been an old record.
"""
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import sounds_music as music
from sounds import *
from sounds import TAU, SR
from sounds_band import play as note, hit, midi, voices
from sounds_music import THEME_A, THEME_B, THEME_END, Score
from sounds_places import bronze, clockwork, hoot, sentence, syllable, TALK

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "VesperGodot", "friches", "sites", "chemins", "sons"))
BOOK = {}


def son(name, loud, loop=False, q=3, passage=False):
	def deco(fn):
		BOOK[name] = (fn, loud, loop, q, passage)
		return fn
	return deco


def mono(x):
	return x.mean(1) if x.ndim == 2 else x


# ================================================================ Le Relais: the horn of the mail

def call(r, line, beat, vel):
	"""A call blown in one breath: [(note, beats)]."""
	m = Mix(sum(d for _, d in line) * beat + 1.2, 2)
	t = 0.0
	for n, d in line:
		if n != "-":
			m.add(note(r, "horn", n, d * beat * 0.94, vel, release=0.18), t, 1.0)
			m.add(note(r, "trombone", n, d * beat * 0.90, vel * 0.7, release=0.14), t, 0.30)
		t += d * beat
	return m.x


CALL = [("C4", .5), ("F4", .5), ("A4", .5), ("C5", 1.5), ("A4", .5), ("C5", .5), ("F5", 2.6)]
ANSWER = [("F4", .5), ("A4", .5), ("C5", 1.4), ("A4", .6), ("F4", .5), ("C4", 2.8)]


@son("cor", -15)
def _(r):
	x = call(r, CALL, 0.36, 0.72)
	return mono(space(eq(x, 1500, 3, 0.8), "valley", 0.42, 3.2))


@son("cor_loin", -26)
def _(r):
	"""Somebody, on the other side of the valley, had been waiting for that."""
	x = lp(call(r, ANSWER, 0.40, 0.45), 1500, 2)
	return mono(space(x * 0.5, "valley", 1.5, 4.5))


@son("envol", -21)
def _(r):
	"""Forty pairs of wings leave a roof."""
	m = Mix(5.2, 2)
	for k in range(46):
		t = 0.02 + 1.5 * r.random() ** 1.5
		d = r.uniform(0.9, 2.6)
		rate = r.uniform(8.5, 12.5)
		n = N(d)
		s = tt(n)
		beat_ = np.maximum(0.0, np.sin(TAU * rate * s * (1 - 0.06 * s / d))) ** 3
		x = noise(r, n, r.uniform(180, 340), r.uniform(1500, 4200), -4) * beat_ * np.exp(-s / (d * 0.42)) * np.minimum(1, s / 0.02)
		m.add(x, t, r.uniform(0.2, 1.0) * (1 - 0.35 * t), r.uniform(-0.9, 0.9))
	for k in range(9):
		t = 0.3 + 3.4 * r.random()
		f = r.uniform(2600, 3900)
		d = r.uniform(0.05, 0.10)
		x = tone(curve([(0, f), (d * 0.4, f * 1.22), (d, f * 0.86)], N(d), True)) * hump(N(d), 0, d * 0.3, d)
		for j in range(int(r.integers(1, 4))):
			m.add(x, t + j * 0.11, 0.05 * r.uniform(0.5, 1.0), r.uniform(-0.8, 0.8))
	return mono(space(m.x, "street", 0.25, 1.0))


# ================================================================ La Rue des Lilas: an old record

def shellac(r, x, start=2.1):
	"""What a steel needle and a brass horn make of music."""
	n = len(x)
	t = tt(n)
	turn = 1.30                                                       # revolutions per second
	speed = 1 + 0.0032 * np.sin(TAU * turn * t) + 0.0016 * wander(r, n, 1.0)
	speed *= 1 - 0.55 * np.exp(-np.maximum(t - start, 0) / 0.16) * (t < start + 1.4)      # it gathers its pace under the first note
	at = np.cumsum(speed) / SR
	x = np.interp(at - at[0], t, x, right=0.0)
	x = hp(lp(x, 3500, 3), 270, 2)
	for f, g, q in ((620, 4, 1.3), (1150, 6, 1.6), (2050, 5, 2.0), (2900, 3, 2.2)):
		x = eq(x, f, g, q)
	x = drive(x / max(np.abs(x).max(), 1e-9) * 0.9, 1.7, 0.12)
	hiss = noise(r, n, 700, 5200, -2) * 0.012 * (1 + 0.35 * np.sin(TAU * turn * t + 1.0))
	m = Mix(n / SR)
	for k in range(int(n / SR * 9)):                                    # dust
		m.add(burst(r, 0.012, r.uniform(0.0006, 0.0022), 700, 5200, 0.0003), r.random() * (n / SR - 0.05), 0.05 + 0.10 * r.random() ** 5)
	for k in range(int(n / SR * turn)):                                 # and one scratch that comes back at each turn
		m.add(burst(r, 0.02, 0.0024, 500, 3600, 0.0004), 1.0 + k / turn, 0.10 * r.uniform(0.7, 1.0))
	return x * 0.8 + hiss + m.x[:n]


WALTZ = [("Bb2", "F3 A3 D4"), ("A2", "F3 C4 F4"), ("C3", "G3 Bb3 E4"), ("D3", "A3 C4 F4"), ("A2", "F3 C4 F4"), ("Bb2", "F3 D4 F4"), ("G2", "D3 Bb3 F4"), ("C3", "G3 Bb3 E4")]
WALTZ_END = WALTZ[:4] + [("A2", "F3 C4 F4"), ("Bb2", "F3 D4 F4"), ("A2", "G3 C#4 E4"), ("D3", "A3 D4 F4")]


@son("valse", -18, passage=True)
def _(r):
	s = Score(r, 38 * 3, 60 / 152.0, tail=4.0)
	bars = WALTZ[6:8] + WALTZ + WALTZ_END + WALTZ + WALTZ_END + [WALTZ_END[-1]] * 2
	bars = [("D3", "A3 D4 F4"), ("A2", "G3 C#4 E4")] + bars
	for i, (root, up) in enumerate(bars[:38]):
		t = i * 3
		if i >= 36:
			if i == 36:
				s.chord("box", "squeezebox", t, "D3 A3 D4 F4", 2.6, 0.45, 1.0, 0.1)
				s.on("low", "bass_pizz", t, "D2", 2.0, 0.6)
			continue
		s.on("low", "bass_pizz", t, midi(root) - 12 if midi(root) > 44 else root, 1.4, 0.62)
		for at in (1, 2):
			s.chord("box", "squeezebox", t + at, up, 0.55, 0.34 if at == 1 else 0.28, 1.0, 0.2, attack=0.02, release=0.10)
			s.chord("guit", "guitar", t + at, up, 0.6, 0.34, 1.0, 0.2, 0.010, release=0.2)
	s.tune("sing", "clarinet", 12, THEME_A + " " + THEME_B, 0.62, 1.0, 0.0, over=0.1)
	s.tune("fid", "violin", 36, THEME_A + " " + THEME_END, 0.60, 1.0, 0.0, over=0.1, attack=0.05)
	s.tune("fid", "violin", 60, THEME_A + " " + THEME_B, 0.66, 1.0, 0.0, octave=1, over=0.1, attack=0.05)
	s.tune("sing", "clarinet", 60, "F4:3 | E4:3 | F4:2 G4:1 | F4:3 | A4:3 | F4:3 | F4:2 D4:1 | E4:3", 0.42, 0.8, 0.0, over=0.15)
	s.tune("sing", "clarinet", 84, THEME_A + " " + THEME_END, 0.64, 1.0, 0.0, over=0.1)
	s.tune("fid", "violin", 84, "F5:3 | E5:3 | G5:3 | F5:3 | A5:2 G5:1 | F5:3 | E5:2 C#5:1 | D5:3.4", 0.42, 0.7, 0.0, over=0.15, attack=0.12)
	x = mono(s.render({"low": ("room", 0.2, 1.0), "box": ("room", 0.2, 0.55), "guit": ("room", 0.2, 0.5), "sing": ("chamber", 0.12, 1.0), "fid": ("chamber", 0.12, 1.0)}))
	lead = 2.2
	x = np.concatenate([np.zeros(N(lead)), x[:N(s.seconds + 1.6)], np.zeros(N(4.0))])
	x = shellac(r, x / np.abs(x).max(), lead - 0.1)
	m = Mix(len(x) / SR + 0.1)
	fade = np.ones(len(x))
	k = N(1.0)
	fade[:k] = 0.0                                                      # nothing before the needle comes down
	fade[k:k + N(0.05)] = np.linspace(0, 1, N(0.05))
	fade[-N(1.6):] *= np.linspace(1, 0, N(1.6)) ** 1.5
	m.add(x * fade, 0, 1.0)
	for i in range(7):                                                  # the crank, seven teeth
		m.add(lp(wood_tap(r, r.uniform(900, 1100), 0.006, 0.4), 4200), i * 0.095, 0.26 * r.uniform(0.7, 1))
	m.add(thump(180, 90, 0.2, 0.02, 0.03), 1.0, 0.5)
	return m.x


@son("fredonne", -27)
def _(r):
	"""The end of the tune, hummed behind a window by somebody who believes nobody hears."""
	m = Mix(13.5, 2)
	t = 0.1
	for n, d in (("F4", 1), ("E4", .5), ("C4", 1.6), ("D4", 1), ("A3", 2.1), ("G3", 1), ("F3", .5), ("E3", 1.6), ("D3", 3.0)):
		m.add(voices(r, midi(n) + 5, d * 0.72, 0.5, "u", 0.10, 0.20, 2, 0.03), t, 1.0)
		t += d * 0.80
	return mono(space(lp(m.x, 1500, 1), "chamber", 0.30, 1.5))


# ================================================================ Le Terminus: the board and the bell of the tram

@son("palettes", -19)
def _(r):
	"""A hundred and thirty letters fall into place."""
	m = Mix(3.6, 2)

	def flap():
		f = r.uniform(1500, 3400)
		return pk(0.8 * modal(0.05, f * np.array([1, 1.63, 2.71]), [1, 0.6, 0.35], [0.0035, 0.0022, 0.0014]) + 0.7 * burst(r, 0.05, 0.0028, 900, 7000, 0.0004) + 0.35 * modal(0.05, [410 * r.uniform(0.9, 1.1)], [1], [0.007]))
	times, gains = [], []
	for c in range(132):
		stop = 0.55 + (c % 22) * 0.075 + (c // 22) * 0.10 + r.uniform(0, 0.35)
		t = 0.02 + r.uniform(0, 0.10)
		while t < stop:
			times.append(t)
			gains.append(0.16 * r.uniform(0.4, 1.0))
			t += r.uniform(0.060, 0.074)
		times.append(stop)
		gains.append(0.42 * r.uniform(0.6, 1.0))
	scatter(r, m, flap, times, gains, 0.6, 40)
	return mono(space(m.x, "room", 0.22, 0.3))


@son("cliquet", -21)
def _(r):
	"""Four turns of a crank in an iron box."""
	m = Mix(1.7)
	for k in range(26):
		t = 0.02 + k * 0.052 * (1 + 0.10 * math.sin(k * 0.9))
		x = pk(modal(0.06, np.array([1180, 2130, 3410, 5200]) * r.uniform(0.97, 1.03), [1, 0.8, 0.5, 0.25], [0.006, 0.004, 0.003, 0.002]))
		m.add(x, t, 0.5 * r.uniform(0.6, 1.0))
		m.add(thump(210, 160, 0.07, 0.01, 0.012), t, 0.25)
	m.add(noise(r, N(1.4), 260, 900, -4) * 0.02, 0.0, 1.0)
	return space(m.x, "room", 0.2, 0.2)


@son("tram", -17)
def _(r):
	"""Ding, ding: the driver's heel on the gong."""
	m = Mix(3.4)
	for t, g in ((0.0, 1.0), (0.34, 0.85)):
		x = modal(2.8, 1240 * np.array([1.0, 1.007, 2.71, 5.12, 7.9]), [1, 0.7, 0.45, 0.2, 0.08], [0.75, 0.62, 0.30, 0.12, 0.05])
		x[:N(0.01)] += burst(r, 0.01, 0.002, 1500, 9000, 0.0002) * 0.4
		m.add(pk(x), t, g)
	return mono(space(m.x, "street", 0.35, 1.2))


# ================================================================ Les Roulottes: the evening of the Oriels

@son("allumage", -21)
def _(r):
	"""A flint, dry grass, then the wood takes."""
	d = 4.4
	m = Mix(d)
	for t in (0.05, 0.42):
		m.add(burst(r, 0.12, 0.018, 1800, 9000, 0.004), t, 0.6)
	n = N(d - 0.7)
	s = tt(n)
	m.add(noise(r, n, 160, 1500, -4) * np.interp(s, [0, 0.5, 1.2, 2.2, d], [0, 0.5, 1, 0.45, 0.2]) * (1 + 0.4 * wander(r, n, 7)), 0.7, 0.20)
	for k in range(90):
		m.add(burst(r, 0.03, r.uniform(0.001, 0.005), r.uniform(700, 2000), 8000, 0.0003), 0.75 + r.random() ** 0.8 * (d - 0.9), 0.10 + 0.5 * r.random() ** 4)
	return m.x


@son("veillee", -21, loop=True, passage=True)
def _(r):
	"""A guitar that has all night, a harmonica that has left something behind. Loop."""
	s = Score(r, 32 * 3, 60 / 84.0, loop=True)
	a = [("D3", "A3 D4 F4"), ("Bb2", "F3 Bb3 D4"), ("F2", "C4 F4 A4"), ("C3", "G3 C4 E4"), ("G2", "D4 G4 Bb4"), ("D3", "A3 D4 F4"), ("A2", "E3 C#4 E4"), ("D3", "A3 D4 F4")]
	b = [("F2", "C4 F4 A4"), ("C3", "G3 C4 E4"), ("Bb2", "F3 Bb3 D4"), ("F2", "A3 C4 F4"), ("G2", "D4 G4 Bb4"), ("D3", "A3 D4 F4"), ("A2", "E3 C#4 G4"), ("D3", "A3 D4 F4")]
	for i, (root, up) in enumerate(a + b + a + b):
		t, up = i * 3, up.split()
		s.on("guit", "guitar", t, root, 2.8, 0.46, release=0.8)
		for k, (n, at, vel) in enumerate(((0, .5, .26), (1, 1, .32), (2, 1.5, .36), (1, 2, .28), (0, 2.5, .24))):
			if r.random() < 0.12 and k != 2:
				continue
			s.on("guit", "guitar", t + at, up[n], 1.6, vel * r.uniform(0.85, 1.1), release=0.6)
	s.tune("harm", "harmonica", 24, "A4:1.5 G4:.5 F4:1 | G4:2 E4:1 | F4:1.5 E4:.5 D4:1 | C4:2.6 -:.4 | D4:1 G4:1 Bb4:1 | A4:2 F4:1 | E4:1 G4:.5 E4:1.5 | D4:2.6", 0.42, 1.0, 0.0, attack=0.06)
	s.tune("harm", "harmonica", 72, "C5:1.5 Bb4:.5 A4:1 | G4:2 C5:1 | D5:1.5 C5:.5 Bb4:1 | A4:2.6 -:.4 | Bb4:1 A4:1 G4:1 | A4:2 F4:1 | E4:1 G4:.5 E4:1.5 | D4:2.6", 0.40, 1.0, 0.0, attack=0.06)
	return mono(s.render({"guit": ("forest", 0.25, 0.9), "harm": ("forest", 0.35, 0.75)}))


# ================================================================ the pedlar

@son("ritournelle", -20)
def _(r):
	"""How one knows the cart is near: eight notes of an ocarina and a string of little bells."""
	s = Score(r, 12, 60 / 126.0, tail=2.0)
	s.tune("oca", "ocarina", 0, "G5:.5 E5:.5 C5:.5 E5:.5 G5:1 A5:.5 G5:.5 | E5:.5 F5:.5 D5:.5 G5:.5 C5:1.4", 0.55, 1.0, 0.0, over=0.02)
	for k in range(14):
		s.on("bell", "bells", k * 0.5 + r.normal(0, 0.03), ("C6", "G6", "E6")[k % 3], 0.8, 0.12 + 0.10 * (k % 2 == 0), 1.0, 0.0, release=0.4)
	return mono(s.render({"oca": ("street", 0.35, 1.0), "bell": ("street", 0.3, 0.5)}))


def snort(r, long, pitch):
	"""A donkey that is pleased: a breath in through the nose, then the lips let go."""
	d = 0.55 + long + 0.25
	n = N(d)
	t = np.arange(n) / SR
	rise = np.clip(t / 0.40, 0, 1) ** 1.6 * np.clip((0.50 - t) / 0.08, 0, 1)
	x = noise(r, n, 380, 2400, -3) * rise * 0.16
	u = np.clip((t - 0.55) / long, 0, 1)
	on = np.clip((t - 0.55) / 0.03, 0, 1) * (1 - u) ** 0.8
	beat = np.cumsum((pitch - 9.0 * u) * (1 + 0.10 * wander(r, n, 7))) / SR          # the lips slow down
	flap = np.maximum(np.sin(TAU * beat), 0.0) ** 1.7
	x += (noise(r, n, 70, 520, -2) * 0.9 + noise(r, n, 700, 3000, -4) * 0.22) * flap * on
	hum = np.cumsum(118.0 - 26.0 * u) / SR
	x += sum(np.sin(TAU * hum * k) / k ** 1.4 for k in range(1, 7)) * (0.35 + 0.65 * flap) * on * 0.10
	return lp(x, 3600)


for _k in range(1, 4):
	son("baudet_%d" % _k, -20)(lambda r: mono(space(snort(r, r.uniform(0.65, 1.05), r.uniform(23, 29)), "street", 0.12, 0.5)))


# ================================================================ Le Refuge, growing

@son("bal", -20, loop=True, passage=True)
def _(r):
	"""Three musicians on the quay, most evenings: fiddle, strumstick, squeezebox, a foot on a crate. G major, in six. Loop."""
	bars = 32
	s = Score(r, bars * 6, 60 / 200.0, loop=True)
	A = [("G2", "G3 B3 D4"), ("C3", "G3 C4 E4"), ("G2", "G3 B3 D4"), ("D3", "F#3 A3 D4"), ("G2", "G3 B3 D4"), ("C3", "G3 C4 E4"), ("D3", "F#3 C4 D4"), ("G2", "G3 B3 D4")]
	B = [("E3", "G3 B3 E4"), ("C3", "G3 C4 E4"), ("G2", "G3 B3 D4"), ("D3", "F#3 A3 D4"), ("E3", "G3 B3 E4"), ("C3", "G3 C4 E4"), ("D3", "F#3 C4 D4"), ("G2", "G3 B3 D4")]
	for i, (root, up) in enumerate(A + B + A + B):
		t = i * 6
		arp = up.split()
		for at, n, vel in ((0, 0, .5), (1, 1, .28), (2, 2, .34), (3, 0, .42), (4, 1, .28), (5, 2, .32)):
			if r.random() > 0.07 or at in (0, 3):
				s.on("strum", "strumstick", t + at, arp[n], 1.1, vel * r.uniform(0.85, 1.1), release=0.3)
		s.on("low", "cello_pizz", t, root, 2.6, 0.45, release=0.4)
		s.on("low", "cello_pizz", t + 3, midi(root) + 7, 2.2, 0.32, release=0.4)
		if i >= 8:
			s.chord("box", "squeezebox", t + 0.02, up, 2.6, 0.26, 1.0, 0.1, attack=0.05, release=0.12)
			s.chord("box", "squeezebox", t + 3.02, up, 2.2, 0.22, 1.0, 0.1, attack=0.05, release=0.12)
		for at, vel in ((0, .34), (3, .22)):
			s.lay("foot", t + at + r.normal(0, .02), hit(r, "son_vcsl/frame_drum", "HDrumL_Hand|HDrumL_Hit_v2", vel, 0.6, 1.0, 900))
	ta = ("G4:1 B4:1 D5:1 G5:2 F#5:1 | E5:2 D5:1 C5:2 E5:1 | D5:2 B4:1 G4:2 B4:1 | A4:5 -:1 | G4:1 B4:1 D5:1 G5:2 A5:1 | B5:2 G5:1 E5:2 G5:1 | F#5:1 E5:1 D5:1 C5:1 B4:1 A4:1 | G4:5 -:1")
	tb = ("B4:2 E5:1 G5:2 E5:1 | C5:2 E5:1 G5:3 | D5:2 G5:1 B5:2 A5:1 | A5:3 F#5:3 | G5:1 F#5:1 E5:1 B4:2 E5:1 | C5:1 D5:1 E5:1 G5:3 | F#5:2 D5:1 A4:1 B4:1 C5:1 | B4:2 A4:1 G4:3")
	s.tune("fid", "violin", 0, ta, 0.52, 1.0, over=0.05, attack=0.03)
	s.tune("fid", "violin", 48, tb, 0.52, 1.0, over=0.05, attack=0.03)
	s.tune("rec", "tenor_rec", 96, ta, 0.55, 1.0, over=0.04)
	s.tune("fid", "violin", 96, "D4:6 | E4:6 | D4:6 | F#4:6 | D4:6 | G4:6 | F#4:6 | D4:5", 0.32, 0.8, over=0.1, attack=0.2)
	s.tune("fid", "violin", 144, tb, 0.55, 1.0, over=0.05, attack=0.03)
	s.tune("rec", "tenor_rec", 144, "G4:3 B4:3 | E5:3 C5:3 | B4:3 D5:3 | F#4:3 A4:3 | G4:3 B4:3 | E5:3 G4:3 | A4:3 F#4:3 | G4:5", 0.38, 0.8, over=0.05)
	return mono(s.render({"strum": ("street", 0.2, 0.5), "low": ("street", 0.15, 0.9), "box": ("street", 0.2, 0.45), "foot": ("street", 0.2, 0.9), "fid": ("street", 0.25, 0.95), "rec": ("street", 0.25, 0.9)}))


def giggle(r, f):
	"""Small owls at play: high short syllables that tumble over each other."""
	m = Mix(3.4, 2)
	t = 0.05
	for k in range(int(r.integers(7, 11))):
		kind = "iiio!?"[int(r.integers(6))]
		x = syllable(r, f * r.uniform(0.92, 1.25) * (1.0 if k % 5 else 1.2), kind)
		m.add(x, t, r.uniform(0.6, 1.0), r.uniform(-0.4, 0.4))
		t += len(x) / SR * r.uniform(0.7, 1.0) + (0.25 if r.random() < 0.2 else 0.01)
		if t > 2.8:
			break
	return m.x


for _k in range(1, 4):
	son("enfants_%d" % _k, -22)(lambda r: mono(space(giggle(r, r.uniform(720, 860)), "street", 0.35, 0.8)))


@son("poele", -30, loop=True)
def _(r):
	"""The stove of the hunter's home: embers, a kettle that will sing one day. Loop."""
	d = 14.0
	n = N(d)
	x = noise(r, n, 60, 420, -4) * (0.10 + 0.03 * wander(r, n, 2)) + noise(r, n, 2600, 6400, -3) * (0.010 + 0.006 * np.clip(wander(r, n, 0.6), -1, 2))
	m = Mix(d)
	m.x += x
	for k in range(70):
		m.add(burst(r, 0.04, r.uniform(0.001, 0.007), r.uniform(500, 1800), 7000, 0.0004), r.random() * (d - 0.1), 0.05 + 0.45 * r.random() ** 5)
	for k in range(5):
		m.add(lp(wood_tap(r, r.uniform(240, 420), 0.02, 0.6), 1800), r.random() * (d - 0.3), 0.18)
	return m.x


def work(name):
	fn, loud, loop, q, passage = BOOK[name]
	t = time.time()
	x = fn(seed("chemins_" + name))
	if not np.all(np.isfinite(x)):
		raise ValueError(name)
	y = finish(x, loud, loop=loop, passage=passage or loop)
	if loop and name == "poele":
		y = quiet_joint(y)
	path = os.path.join(HERE, name + ".ogg")
	encode(y, path, q)
	return "%-14s %5.1f s  %4d Ko  (%.0f s)" % (name, len(y) / SR, os.path.getsize(path) // 1024, time.time() - t)


if __name__ == "__main__":
	os.makedirs(HERE, exist_ok=True)
	open(os.path.join(HERE, ".gdignore"), "a").close()              # raw files, read at run time
	names = sys.argv[1:] or list(BOOK)
	with ProcessPoolExecutor(2) as pool:
		for f in [pool.submit(work, k) for k in names]:
			try:
				print(f.result())
			except Exception as e:
				print("ECHEC", repr(e))
