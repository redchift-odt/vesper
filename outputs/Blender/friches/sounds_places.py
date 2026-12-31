"""Les Friches: what people and places add to the wind. The village and its clockwork owls, the harbour, the
high moor, the foundries, the drowned glasshouses, the bells of vespers, the inside of the great fallen bell.
Read sounds.py first; recordings used here are CC0 (friches/sfx/CREDITS_SON.md)."""
from sounds import *
from sounds import RECIPES, sound
from sounds_nature import field, circle, tint, tame, slope, level, smooth, two, pool_drop, nasal, singer
from sounds_band import play as note, hit, midi


# ================================================================ the inhabitants of Le Refuge

VOICE_BODY = ([430, 760, 1240, 2100], [1.0, 0.6, 0.35, 0.12], [0.016, 0.010, 0.006, 0.003])     # a chest of thin wood and brass


def hoot(r, points, amps, purr=0.0, airy=0.10, h2=0.16, h3=0.05):
	"""One syllable of a clockwork owl: a soft round tone blown through a small reed, a little breath at its start,
	and for tender words a purr, as if a spring were running down."""
	d = points[-1][0]
	n = N(d)
	f = curve(points, n, True) * (1 + 0.007 * wander(r, n, 9) + 0.004 * np.sin(TAU * r.uniform(5.2, 6.4) * tt(n)))
	a = curve(amps, n)
	x = tone(f) + h2 * (0.6 + 0.8 * a) * tone(f * 2.0) + h3 * a * tone(f * 3.0) + 0.02 * tone(f * 4.02)
	air = noise(r, n, 500, 3600, -3) * (0.35 + 1.4 * np.exp(-tt(n) / 0.035))
	x = x + airy * level(air) * 0.7
	if purr:
		rate = r.uniform(23, 29)
		x = x * (1 - purr * (0.5 + 0.5 * np.sin(TAU * np.cumsum(rate * (1 + 0.05 * wander(r, n, 4))) / SR)) ** 1.6)
	return x * a


def clockwork(r, d, rate=13.0, g=1.0):
	"""The small gears that turn while one of them speaks."""
	m = Mix(d)
	t = 0.0
	tick_ = [pk(modal(0.03, np.array([2300, 3900, 5600]) * r.uniform(0.9, 1.1), [1, 0.7, 0.4], [0.0035, 0.002, 0.0012])) for _i in range(5)]
	while t < d - 0.04:
		m.add(tick_[int(r.integers(5))], t, g * r.uniform(0.4, 1.0))
		t += r.uniform(0.85, 1.15) / rate
	return m.x


def syllable(r, f, kind):
	"""o: open and round; i: small and high; u: long and low; r: purred; ?: rising; !: thrown."""
	if kind == "i":
		d = r.uniform(0.09, 0.13)
		return hoot(r, [(0, f * 1.15), (d * 0.4, f * 1.42), (d, f * 1.30)], [(0, 0), (0.018, 1), (d * 0.6, 0.8), (d, 0)], 0, 0.14)
	if kind == "u":
		d = r.uniform(0.34, 0.46)
		return hoot(r, [(0, f * 0.92), (d * 0.3, f), (d, f * 0.80)], [(0, 0), (0.07, 0.9), (d * 0.55, 1), (d, 0)], 0.12)
	if kind == "r":
		d = r.uniform(0.36, 0.55)
		return hoot(r, [(0, f * 0.9), (d * 0.5, f * 1.02), (d, f * 0.85)], [(0, 0), (0.06, 1), (d * 0.7, 0.9), (d, 0)], 0.75, 0.12)
	if kind == "?":
		d = r.uniform(0.24, 0.32)
		return hoot(r, [(0, f * 0.95), (d * 0.45, f * 1.02), (d, f * 1.52)], [(0, 0), (0.04, 0.9), (d * 0.75, 1), (d, 0)], 0, 0.12)
	if kind == "!":
		d = r.uniform(0.20, 0.28)
		return hoot(r, [(0, f * 1.05), (d * 0.25, f * 1.50), (d, f * 0.98)], [(0, 0), (0.02, 1), (d * 0.5, 0.85), (d, 0)], 0, 0.16, 0.24)
	d = r.uniform(0.14, 0.22)
	return hoot(r, [(0, f * 0.93), (d * 0.35, f * 1.06), (d, f * 0.93)], [(0, 0), (0.028, 1), (d * 0.6, 0.85), (d, 0)], 0, 0.12)


def sentence(r, words, base, pace=1.0):
	"""words: syllables, space between words, each with its height in semitones: 'o0 i4 u-3 | ?2'."""
	m = Mix(4.5)
	t = 0.05
	for w in words.split():
		if w == "|":
			t += r.uniform(0.16, 0.26) * pace
			continue
		x = syllable(r, base * 2 ** ((float(w[1:] or 0) + r.normal(0, 0.35)) / 12), w[0])
		m.add(x, t, r.uniform(0.8, 1.0) * (0.8 if w[0] == "i" else 1.0))
		t += len(x) / SR * r.uniform(0.86, 0.98) * pace + r.uniform(0.0, 0.03)
	x = m.x[:N(t + 0.15)]
	k = clockwork(r, len(x) / SR, 14.0) * np.clip(ndimage.uniform_filter1d(np.abs(x), N(0.12)) * 2.5, 0.12, 1)[:len(x)]
	body = pk(ring(x, *VOICE_BODY))
	y = pk(x) * 0.75 + body * 0.32 + pk(k) * 0.07
	return hp(lp(y, 5600, 1), 170)


TALK = ("o0 i4 | u-1 o2 u-3", "o2 o0 ?1", "u-2 | i5 i6 o3 u0", "r-4 | o0 o-1 u-4", "o0 o2 i6 o3 | o1 u-2", "!3 | i6 i7 i6 o2", "o-1 i3 o1 i4 | ?2", "u0 o-2 r-5", "o0 i3 o0 | o-2 i2 u-4", "?0 | o3 u-1")


@sound("talk", 10, -19)
def _(r, v):
	"""An inhabitant says a few words: greeting, question, laugh, a long story in brief. The game keeps one pitch each."""
	return space(sentence(r, TALK[v - 1], r.uniform(395, 425), r.uniform(0.95, 1.08)) * 0.8, "room", 0.12, 0.3)


@sound("owl_murmur", 6, -27)
def _(r, v):
	"""Two of them chat at the other end of the square."""
	m = Mix(4.6)
	a = sentence(r, TALK[int(r.integers(10))], r.uniform(300, 360), 1.05)
	b = sentence(r, TALK[int(r.integers(10))], r.uniform(430, 520), 0.95)
	m.add(a, 0.0, 1.0)
	m.add(b, len(a) / SR * r.uniform(0.75, 1.0), 0.8)
	return space(lp(m.x, 2600, 1) * 0.55, "street", 0.45, 1.2)


# ================================================================ village: hands at work

def clink(r, f, tau, bright=1.0):
	"""Glazed clay or glass touched by another."""
	k = 7
	fs = f * np.array([1.0, 1.73, 2.68, 3.77, 4.9, 6.2, 7.9]) * r.uniform(0.97, 1.03, k)
	return pk(modal(tau * 8, fs, np.array([1, 0.8, 0.55, 0.4, 0.3, 0.2, 0.1]) * r.uniform(0.5, 1.2, k) * bright ** np.arange(k), tau * np.array([1, 0.75, 0.5, 0.35, 0.25, 0.18, 0.12])) + 0.0)


@sound("dishes", 5, -27)
def _(r, v):
	"""Bowls stacked in a kitchen, a spoon, a lid."""
	m = Mix(2.6)
	t = 0.0
	for _i in range(int(r.integers(4, 9))):
		m.add(clink(r, r.uniform(900, 2300), r.uniform(0.012, 0.045), 0.9), t, r.uniform(0.25, 1.0))
		if r.random() < 0.4:
			m.add(clink(r, r.uniform(900, 2300), 0.02, 0.9), t + r.uniform(0.02, 0.06), 0.4)
		t += r.exponential(0.22) + 0.07
	if v % 2:
		m.add(pk(modal(0.5, [310, 640, 1080, 1760], [1, .7, .5, .3], [0.05, 0.035, 0.02, 0.01])), t, 0.7)
	return space(lp(m.x, 6500, 1) * 0.7, "room", 0.9)


@sound("tool_tap", 5, -26)
def _(r, v):
	"""Someone mends something: hammer on a peg, a file, a plane on a plank."""
	m = Mix(3.4)
	if v <= 3:                                       # hammer, four to seven blows
		f, t = r.uniform(420, 760), 0.0
		metal = v == 2
		for _i in range(int(r.integers(4, 8))):
			x = wood_tap(r, f * r.uniform(0.97, 1.03), 0.016, 0.4) if not metal else modal(0.4, f * 2.4 * np.array([1, 2.32, 3.87, 5.1]), [1, .6, .4, .2], np.array([0.06, 0.04, 0.02, 0.01]))
			m.add(pk(x), t, r.uniform(0.6, 1.0))
			t += r.uniform(0.30, 0.40)
	else:                                            # strokes
		t = 0.0
		lo, hi = ((1800, 6500), (700, 3200))[v - 4]
		for _i in range(int(r.integers(3, 6))):
			d = r.uniform(0.28, 0.42)
			x = slope(r, N(d), lo, hi, -2, 2) * hump(N(d), 0, d * 0.6, d, 0.8) * (1 + 0.5 * wander(r, N(d), 70))
			m.add(pk(x), t, r.uniform(0.6, 1.0))
			t += d + r.uniform(0.14, 0.28)
	return space(lp(m.x, 5200, 1) * 0.7, "street", 0.3, 0.9)


@sound("amb_life", 1, -34, True, 3)
def _(r, v):
	"""A day in the village heard from the bridge: talk, dishes, a hammer, a broom, a pulley. Nothing in front."""
	sec = 56
	m = ring_mix(sec)
	for t in np.arange(9) * sec / 9 + r.uniform(0, 4, 9):
		m.add(sentence(r, TALK[int(r.integers(10))], r.choice([290, 340, 405, 470, 540]) * r.uniform(0.97, 1.03), r.uniform(0.9, 1.15)), t, r.uniform(0.25, 0.7), r.uniform(-0.9, 0.9))
	for name, count, g in (("dishes", 5, 0.5), ("tool_tap", 6, 0.55)):
		for t in np.arange(count) * sec / count + r.uniform(0, sec / count * 0.7, count):
			m.add(pk(RECIPES[name]["fn"](r, int(r.integers(1, 6)))), t, g * r.uniform(0.4, 1.0), r.uniform(-0.9, 0.9))
	for t0 in r.uniform(0, sec, 2):                  # a broom on the quay
		for k in range(6):
			d = 0.42
			m.add(pk(slope(r, N(d), 1500, 6000, -2, 2) * hump(N(d), 0, 0.16, d, 1.0)), t0 + k * r.uniform(0.7, 0.8), 0.18, 0.5)
	for t in r.uniform(0, sec, 3):                   # a dry pulley
		x = creak(r, 1.6, [(0, 20), (0.8, r.uniform(34, 50)), (1.6, 18)], r.uniform(420, 560) * np.array([1, 1.94, 3.05, 4.6]), 0.015, 0.2)
		m.add(lp(pk(x), 2600), t, 0.12, -0.6)
	x = wrap_space(lp_ring(m.x, 3000) * 0.5, "street", 0.75)
	return x + two(lambda: level(slope(r, N(sec), 200, 1600, -4)) * (1 + 0.2 * wander(r, N(sec), 0.3))) * 0.008


def lp_ring(x, f):
	"""Gentle low-pass on the circle."""
	q = np.fft.rfftfreq(len(x), 1.0 / SR)
	return np.fft.irfft(np.fft.rfft(x, axis=0) / np.sqrt(1 + (q / f) ** 2).reshape((-1,) + (1,) * (x.ndim - 1)), len(x), axis=0)


@sound("amb_wheel", 1, -25, True, 4)
def _(r, v):
	"""The water wheel (mono, placed): twelve buckets a turn fill and empty, the axle groans once."""
	sec = 24.0
	turn = 12.0
	n = N(sec)
	run = circle(field("son_oga_australwaves/*/02_*.mp3", 40, sec + 4, 1), 4)
	x = level(tint(run, [(60, -30), (160, -9), (500, 0), (2500, -4), (7000, -12), (14000, -30)])) * 0.20
	m = ring_mix(sec, 1)
	for k in range(24):
		t = k * turn / 12 + r.normal(0, 0.04)
		d = 0.9
		y = slope(r, N(d), 300, 2400, -3, 2) * hump(N(d), 0, 0.2, d, 1.2)
		m.add(pk(y), t, r.uniform(0.35, 0.55))
		for _i in range(9):
			m.add(bubble(r, 260 * 4 ** r.random()), t + 0.1 + r.exponential(0.22), r.uniform(0.08, 0.3))
		m.add(pk(modal(0.25, np.array([118, 236, 395]) * r.uniform(0.96, 1.04), [1, .6, .3], [0.05, 0.03, 0.015])), t + 0.02, r.uniform(0.12, 0.3))
	for k in range(2):
		y = creak(r, 2.0, [(0, 9), (0.9, 24), (2.0, 8)], np.array([182, 365, 610, 930]), 0.03, 0.2)
		m.add(lp(pk(y), 1500), k * turn + 4.2, 0.42)
		y = creak(r, 1.1, [(0, 14), (0.5, 30), (1.1, 12)], np.array([236, 470, 760]), 0.02, 0.2)
		m.add(lp(pk(y), 1700), k * turn + 9.6, 0.25)
	return tame(x + m.x, 15)


# ================================================================ the high moor

@sound("amb_blades", 1, -25, True, 4)
def _(r, v):
	"""A wind turbine that still turns (mono, placed): three heavy blades cut the air, the hub complains."""
	turn = 5.4
	sec = turn * 5
	n = N(sec)
	x = np.zeros(n)
	t = tt(n)
	for k in range(3):
		ph = (t / turn + k / 3.0) % 1.0
		near = np.exp(-0.5 * (((ph - 0.5) / 0.085) ** 2)) * (1 + 0.12 * wander(r, n, 0.3)) * (0.86 + 0.1 * k)
		y = noise(r, n, 60, 5200, -3)
		c = 420 + 900 * near + 260 * (ph - 0.5)
		y = morph(y, lambda tm, f, c=c: np.exp(-0.5 * ((np.log2(np.maximum(f, 20)) - np.log2(np.interp(tm, t[::441], c[::441]))) / 0.8) ** 2), 1260, True)
		x += level(y) * near
	x += level(noise(r, n, 45, 210, -3)) * 0.09
	m = ring_mix(sec, 1)
	for k in range(5):
		y = creak(r, 1.5, [(0, 8), (0.7, r.uniform(16, 26)), (1.5, 7)], r.uniform(92, 104) * np.array([1, 2.0, 3.2, 4.9, 6.8]), 0.09, 0.25)
		m.add(lp(pk(y), 900), k * turn + r.uniform(0.4, 0.9), r.uniform(0.25, 0.5))
	return wrap_space(x * 0.8 + m.x * 0.6, "valley", 0.10)


@sound("amb_fall", 1, -24, True, 4)
def _(r, v):
	"""Water over the dam (mono, placed): a white sheet, heavy at its foot."""
	sec = 26
	n = N(sec)
	x = circle(field("son_oga_australwaves/*/02_*.mp3", 210, sec + 5, 1), 5)
	x = level(tint(x, [(35, -18), (70, -3), (200, 0), (1000, 0), (4000, 3), (9000, 2), (14000, -12)]))
	return x * (1 + 0.10 * wander(r, n, 0.5)) + level(noise(r, n, 40, 150, -2)) * 0.35 * (1 + 0.3 * wander(r, n, 1.5))


@sound("sheep_bell", 6, -26)
def _(r, v):
	"""Bells on the moor, and nobody wearing them any more."""
	m = Mix(4.5)
	speed = r.uniform(1.15, 1.75)
	t = 0.0
	for _i in range(int(r.integers(2, 8))):
		x = hit(r, "son_vcsl/cowbells", "", r.uniform(0.25, 0.7), 1.1, speed * r.uniform(0.996, 1.004), 4200)
		m.add(x.mean(1), t, r.uniform(0.35, 1.0))
		t += r.uniform(0.16, 0.55) + (r.uniform(0.3, 0.9) if r.random() < 0.25 else 0)
	return space(lp(m.x[:N(t + 1.0)], 3800, 1) * 0.6, "valley", 0.35, 1.8)


@sound("vane", 4, -28)
def _(r, v):
	"""A weather vane or a sheet on a roof turns with the wind."""
	d = r.uniform(1.2, 2.2)
	x = creak(r, d, [(0, r.uniform(20, 30)), (d * 0.5, r.uniform(50, 90)), (d, r.uniform(16, 28))], r.uniform(520, 760) * np.array([1, 1.51, 2.42, 3.33, 4.7]), 0.012, 0.18)
	return space(lp(x, 3400) * 0.6, "valley", 0.4, 1.6)


# ================================================================ harbour

@sound("halyard", 5, -27)
def _(r, v):
	"""Ropes slap against a hollow mast."""
	m = Mix(3.4)
	f = r.uniform(620, 1150)
	t = 0.0
	gap = r.uniform(0.17, 0.34)
	for _i in range(int(r.integers(5, 12))):
		y = modal(0.5, f * np.array([1, 2.76, 5.40]) * r.uniform(0.997, 1.003), [1, 0.55, 0.25], [0.10, 0.05, 0.02]) + 0.4 * modal(0.5, [210, 340], [1, .5], [0.02, 0.012])
		m.add(pk(y), t, r.uniform(0.25, 1.0))
		if r.random() < 0.3:
			m.add(pk(y), t + 0.05, 0.3)
		t += gap * r.uniform(0.7, 1.4)
	return space(lp(m.x, 5200, 1) * 0.6, "street", 0.28, 1.0)


@sound("hull", 5, -24)
def _(r, v):
	"""The stranded cargo works on its keel: plates that groan, a hold that answers."""
	d = r.uniform(2.6, 4.2)
	b = r.uniform(44, 82)
	x = creak(r, d, [(0, r.uniform(6, 10)), (d * r.uniform(0.35, 0.6), r.uniform(20, 48)), (d, r.uniform(5, 9))], b * np.array([1, 2.09, 3.3, 4.9, 7.2, 10.4]), 0.24, 0.35)
	m = Mix(d + 1.2).add(pk(x), 0, 1.0)
	if v % 2:
		m.add(girder(r, 0.6, b * 1.5, 2.0), d * r.uniform(0.5, 0.8), 0.6)
	m.add(pk(slope(r, N(1.6), 200, 1400, -4, 2) * hump(N(1.6), 0, 0.6, 1.6, 1.4)), r.uniform(0.2, d - 1.0), 0.12)        # water in the bottom
	return space(lp(warp(r, m.x, 0.06, 0.9), 1700), "hollow", 0.8, 3.0)


@sound("buoy", 3, -26)
def _(r, v):
	"""A bell buoy in the fairway, rung by the swell."""
	m = Mix(9.0)
	t = 0.0
	for _i in range(int(r.integers(3, 6))):
		x = hit(r, "son_vcsl/hand_bells", "", r.uniform(0.4, 0.8), 3.0, r.uniform(0.395, 0.402), 2600).mean(1)
		m.add(x, t, r.uniform(0.35, 1.0))
		t += r.choice([0.55, 0.9, 1.5, 2.1]) * r.uniform(0.9, 1.1)
	return space(lp(m.x[:N(min(t + 2.5, 8.9))], 2400) * 0.5, "valley", 0.6, 2.4)


# ================================================================ foundries

@sound("steam", 4, -26)
def _(r, v):
	"""A valve that still holds something back lets go: a long sigh, a spitting one, two puffs, a deep one."""
	d, colour, spit, low = ((2.8, 1.0, 14, 300), (2.0, 1.45, 34, 700), (1.1, 1.2, 18, 450), (3.6, 0.62, 9, 160))[v - 1]
	m = Mix(d * 1.6 + 1.2)
	at = 0.04
	for k in range(2 if v == 3 else 1):
		e = curve([(0, 0), (0.06, 1.0), (0.4, 0.55), (d * 0.7, 0.35), (d, 0)], N(d)) * np.clip(1 + (0.18 if v != 2 else 0.6) * wander(r, N(d), spit), 0, 2)
		c = curve([(0, 1800 * colour), (0.1, 3400 * colour), (d, 2100 * colour)], N(d))
		y = morph(noise(r, N(d), low, 11000, -1), lambda t, f: 1 / (1 + (np.abs(np.log2(np.maximum(f, 20)) - np.log2(np.interp(t, tt(N(d))[::441], c[::441]))) / 0.7) ** 3), 1260)
		m.add(pk(y * e), at, 1.0 - 0.45 * k)
		m.add(pk(modal(0.3, [740 * colour, 1890 * colour, 2980 * colour], [1, .7, .4], [0.03, 0.02, 0.01])), at - 0.04, 0.35)
		at += d + r.uniform(0.25, 0.4)
	return space(lp(m.x, 6000, 1) * 0.6, "hollow", 0.6, 2.2)


@sound("pipe_knock", 5, -25)
def _(r, v):
	"""Heat leaves a pipe: a few knocks run along it."""
	m = Mix(3.0)
	f = r.uniform(130, 330)
	t, gap = 0.0, r.uniform(0.10, 0.26)
	for i in range(int(r.integers(2, 7))):
		y = modal(1.2, f * np.array([1, 2.0, 3.02, 4.6, 6.9]), [1, 0.7, 0.5, 0.35, 0.2], np.array([0.22, 0.16, 0.10, 0.05, 0.02]))
		m.add(pk(pk(y) + 0.3 * burst(r, 1.2, 0.003, 700, 5000, 0.0004)), t, r.uniform(0.4, 1.0) * 0.9 ** i)
		t += gap
		gap *= r.uniform(1.05, 1.5)
	return space(lp(m.x, 2800) * 0.6, "hollow", 0.65, 2.6)


@sound("chimney", 3, -27)
def _(r, v):
	"""A gust plays a stack like a bottle: a low breath that swells and slides away."""
	d = r.uniform(4.0, 5.5)
	n = N(d)
	f0 = (64.0, 88.0, 73.0)[v - 1] * r.uniform(0.97, 1.03)
	bend = curve([(0, 0.94), (d * 0.45, 1.03), (d, 0.92)], n)
	x = morph(noise(r, n, 40, 2200, 0), lambda t, f: sum(a * np.exp(-0.5 * ((f - h * f0 * np.interp(t, tt(n)[::441], bend[::441])) / (0.03 * h * f0 + 3)) ** 2) for h, a in ((1, 1.0), (2, 0.8), (3, 0.55), (4, 0.25), (5, 0.18))), 6300)
	return space(x * hump(n, 0, d * 0.45, d, 1.3), "hollow", 0.6, 3.0)


@sound("chain", 3, -26)
def _(r, v):
	"""A crane chain sways and touches itself."""
	m = Mix(2.6)
	t = 0.0
	for _i in range(int(r.integers(7, 18))):
		m.add(clink(r, r.uniform(520, 1100), r.uniform(0.012, 0.03), 1.0), t, r.uniform(0.2, 1.0))
		t += r.exponential(0.11) + 0.025
	return space(lp(m.x, 3600) * 0.6, "hollow", 0.45, 2.0)


# ================================================================ glasshouses

@sound("glass_chime", 5, -27)
def _(r, v):
	"""Loose panes touch in the wind."""
	m = Mix(3.6)
	base = r.uniform(1050, 1700)
	t = 0.0
	for _i in range(int(r.integers(3, 9))):
		f = base * r.choice([1.0, 1.12, 1.27, 1.5, 1.72]) * r.uniform(0.98, 1.02)
		x = modal(1.4, f * np.array([1, 2.32, 4.25, 6.63]), np.array([1, 0.5, 0.25, 0.1]) * r.uniform(0.6, 1.2, 4), np.array([0.28, 0.14, 0.06, 0.03]) * r.uniform(0.5, 1.1))
		x += 0.12 * burst(r, 1.4, 0.0015, 3500, 11000, 0.0002)
		m.add(pk(x), t, r.uniform(0.2, 1.0))
		t += r.exponential(0.24) + 0.05
	return space(lp(m.x, 7500, 1) * 0.6, "hollow", 0.35, 2.2)


@sound("drip", 6, -28)
def _(r, v):
	"""One drop under the big glass roof, and its echo."""
	m = Mix(1.4)
	m.add(pool_drop(r), 0, 1.0)
	if v % 2:
		m.add(pool_drop(r), r.uniform(0.16, 0.6), r.uniform(0.3, 0.7))
	return space(m.x * 0.6, "hollow", 0.5, 2.4)


@sound("trunk_creak", 5, -26)
def _(r, v):
	"""Two old trees lean on each other."""
	real = field("son_oga_creak/tree_creak.flac", 0, 4, 1)
	a, b = ((0.55, 1.75), (3.05, 3.6), (0.1, 0.8), (0.75, 1.7), (2.95, 3.6))[v - 1]
	x = hp(real[N(a):N(b)], 180)
	x = signal.resample_poly(x, (13, 17, 15, 19, 12)[v - 1], 10)
	x = pk(x * hump(len(x), 0, len(x) / SR * 0.4, len(x) / SR, 0.5))
	d = len(x) / SR
	y = creak(r, d, [(0, 9), (d * 0.5, r.uniform(22, 36)), (d, 8)], r.uniform(130, 210) * np.array([1, 1.9, 2.9, 4.3]), 0.03, 0.25)
	return space(lp(x + 0.5 * pk(y), 2800) * 0.6, "forest", 0.6, 1.3)


@sound("undergrowth", 4, -28)
def _(r, v):
	"""Something small crosses the dead leaves, stops, listens, goes on."""
	d = 2.4
	n = N(d)
	e = np.zeros(n)
	t = 0.05
	while t < d - 0.3:
		k = int(r.integers(3, 8))
		for _i in range(k):
			i = N(t)
			e[i:i + N(0.05)] += np.hanning(N(0.05))[:max(0, n - i)] * r.uniform(0.4, 1)
			t += r.uniform(0.05, 0.09)
			if t > d - 0.3:
				break
		t += r.uniform(0.2, 0.7)
	return space(lp(rustle(r, d, e, 1300, 1400, 7500), 7000, 1), "forest", 0.25, 0.6)


# ================================================================ vespers

def bronze(r, f, d, vel=0.6, warmth=1.0, crack=0.0):
	"""A cast bell. f: its strike note. The hum an octave below outlives everything, the third is minor, every
	partial is a pair that beats slowly because no bell is perfectly round."""
	parts = ((0.5, 0.32, 9.0), (1.0, 0.9, 6.0), (1.19, 0.75, 4.6), (1.5, 0.28, 3.0), (2.0, 1.0, 2.6), (2.52, 0.34, 1.5), (2.67, 0.26, 1.3), (3.01, 0.42, 1.1), (4.17, 0.30, 0.7), (5.43, 0.20, 0.42), (6.79, 0.13, 0.28), (8.21, 0.08, 0.18))
	cast = np.random.default_rng(int(f * 100))       # its flaws were fixed in the mould: every stroke has the same
	n = N(d)
	t = tt(n)
	x = np.zeros(n)
	for ratio, a, tau in parts:
		k = f * ratio * (1 + cast.normal(0, 0.0015))
		tau = tau * warmth * (200.0 / f) ** 0.35 * (1 - 0.75 * crack)
		a = a * (0.25 + 0.75 * vel) ** (0.35 * ratio)
		split = cast.uniform(0.25, 0.9) / max(tau, 0.4) * 0.8
		p = cast.uniform(0, 6)
		x += a * np.exp(-t / tau) * (np.sin(TAU * k * t + p) + 0.35 * np.sin(TAU * (k + split) * t + p + r.uniform(-0.6, 0.6)))
	x *= 1 - np.exp(-t / 0.0025)
	clap = burst(r, 0.12, 0.007, 350, 4200, 0.0006, -3)
	x[:len(clap)] += 0.35 * vel * clap
	if crack:                                        # the lips of the crack buzz against each other
		x += crack * 0.5 * lp(np.clip(np.abs(pk(x)) - 0.25, 0, 1) * noise(r, n, 500, 3500, -2), 3000)
	k = min(n // 4, N(0.6))
	x[-k:] *= np.linspace(1, 0, k)
	return x


def toll(r, f, strokes, gap, sec, dark, wet, crack=0.0, warmth=1.0):
	"""A bell rung by hand: the rope is heavy at first, and the last strokes come late and soft."""
	m = Mix(sec)
	t = 0.05
	for i in range(strokes):
		u = i / max(strokes - 1, 1)
		vel = 0.55 + 0.35 * math.sin(math.pi * min(1.0, 0.25 + u * 0.8)) + r.normal(0, 0.04)
		m.add(bronze(r, f, min(9.0, sec - t), vel, warmth, crack), t, vel)
		t += gap * (1 + 0.16 * u ** 3 + r.normal(0, 0.018)) * (1.0 if i % 2 == 0 else 1.035)       # a swing has two sides
	n = len(m.x)
	wind = np.clip(0.80 + 0.30 * wander(r, n, 0.16), 0.25, 1.2)
	soft = lp(m.x, dark * 0.4, 1)
	k = np.clip((1.05 - wind) * 1.2, 0, 1)
	return space((lp(m.x, dark, 1) * (1 - k) + soft * k) * wind * 0.6, "valley", wet, 2.8)


# The three bells ring the first three notes of the theme of the game: A, G, D (sounds_music.py).
@sound("evening_chime.refuge", 1, -20, False, 5, passage=True)
def _(r, v):
	"""Vespers. Eleven slow strokes from the belfry of the Refuge, round and soft."""
	return toll(r, 220.0, 11, 3.5, 47.0, 2600, 0.38, 0.0, 1.0)


@sound("evening_chime.answer", 1, -21, False, 5, passage=True)
def _(r, v):
	"""A lighter bell answers from the woods; somebody is there, or the wind has learned the hour."""
	return toll(r, 293.66, 6, 4.1, 32.0, 1900, 0.6, 0.0, 0.9)


@sound("evening_chime.lost", 1, -22, False, 5, passage=True)
def _(r, v):
	"""The last one is low, cracked and very far. Three strokes, then it forgets."""
	return toll(r, 196.0, 3, 5.6, 22.0, 1200, 0.85, 0.35, 0.9)


# The seven bells that answer the great one, in the order of the ceremony (vespers.gd), 2.8 s apart. Together they
# play the opening of the theme and its last fall: A G D C, F E D. Each one repeats itself two bells later, softly:
# the phrase becomes a round. place: (strike note, darkness, room, crack, warmth)
QUARTERS = {
	"refuge": (220.0, 3000, 0.40, 0.0, 1.0),
	"serres": (196.0, 2100, 0.55, 0.0, 0.8),          # under glass
	"port": (293.66, 3400, 0.45, 0.0, 0.9),
	"berceau": (261.63, 1700, 0.70, 0.0, 1.0),        # at the far end of the woods
	"fonderies": (353.5, 2800, 0.50, 0.22, 0.9),      # a little sharp, a little cracked
	"beffroi": (329.63, 3200, 0.60, 0.0, 1.1),
	"place": (146.83, 2600, 0.45, 0.0, 1.35),         # the last one, and the lowest
}


def quarter(key):
	f, dark, wet, crack, warmth = QUARTERS[key]

	def make(r, v):
		"""One bell of the seven quarters: a full stroke, then its own echo by hand."""
		m = Mix(15.0)
		m.add(bronze(r, f, 9.0, 0.8, warmth, crack), 0.03, 1.0)
		m.add(bronze(r, f, 8.0, 0.4, warmth, crack), 5.63, 0.34)
		return space(lp(m.x, dark, 1) * 0.6, "valley", wet, 2.4)
	return make


for _key in QUARTERS:
	sound("cloche_loin." + _key, 1, -17, False, 4)(quarter(_key))


# ================================================================ inside the fallen bell

@sound("amb_cloche", 1, -29, True, 4)
def _(r, v):
	"""Under the great fallen bell: bronze as thick as a wall. The wind on its lip keeps it humming, a chord
	that turns slowly around itself; drops fall in the pool and the whole bell remembers each of them."""
	sec = 60
	n = N(sec)
	f = 55.0                                         # its strike note, A1; the hum below is felt more than heard
	g = gusts(r, n, 0.30, 0.09)
	out = np.zeros((n, 2))
	for k, (ratio, a) in enumerate(((1.0, 0.8), (1.19, 0.75), (1.5, 0.35), (2.0, 1.0), (2.52, 0.30), (3.01, 0.42), (4.17, 0.26), (5.43, 0.14), (6.79, 0.07))):
		for side, off in ((-0.55, -0.16), (0.55, 0.19)):       # the pair of every partial, left and right: it turns
			fk = f * ratio + off * (1 + 0.3 * k)
			y = level(morph(noise(r, n, fk * 0.7, fk * 1.4, 0), lambda t, q, fk=fk: np.exp(-0.5 * ((q - fk) / (0.8 + 0.008 * fk)) ** 2), 25200, True))
			breath = np.clip(g + 0.45 * wander(r, n, 0.06), 0.05, 2) ** (1.0 + 0.25 * k)
			out += stereo(y * a * breath, side) * 0.30
	lip = [level(morph(noise(r, n, 120, 2600, -3), lambda t, q: np.exp(-0.5 * ((np.log2(np.maximum(q, 20)) - np.log2(330 + 260 * np.interp(t, tt(n)[::441], g[::441]))) / 0.6) ** 2), 1260, True)) * np.clip(g - 0.15, 0.03, 2) ** 1.6 for _c in range(2)]
	out += np.stack(lip, 1) * 0.16
	m = ring_mix(sec)
	bell = [bronze(r, f * 4 * q, 7.0, 0.35, 1.5) for q in (1.0, 1.0)]
	for t in np.sort(r.uniform(0, sec, 11)):         # drops, and the bronze that answers under its breath
		pan = r.uniform(-0.8, 0.8)
		m.add(pool_drop(r), t, r.uniform(0.35, 1.0), pan)
		if r.random() < 0.55:
			m.add(lp(bell[int(r.integers(2))], 900), t + 0.012, r.uniform(0.02, 0.05), -pan * 0.5)
	return tame(out + wrap_space(wrap_space(m.x * 0.22, "hall", 0.8), "hollow", 0.8), 16)


@sound("grande_cloche", 1, -13, False, 5)
def _(r, v):
	"""The Great Bell rings again: one stroke, huge and gentle. The clapper is wrapped in a century of moss, the
	bronze opens slowly, and for a long time only the hum is left, turning around itself. A relief, not a threat."""
	sec = 19.0
	n = N(sec - 0.2)
	t = tt(n)
	sides = []
	for c in range(2):
		x = bronze(r, 82.4, sec - 0.2, 0.6, 1.5)
		x = lp(x, 2400, 1)
		dark = lp(x, 420, 1)                         # felt on the clapper: the high partials bloom after the blow
		k = np.exp(-t / 0.05)
		x = (x * (1 - k) + dark * k) * (1 - np.exp(-t / 0.014))
		for ratio, a, beat in ((0.5, 0.30, 0.21), (1.0, 0.22, 0.34)):       # slow beats of the hum and of the prime
			x += a * np.exp(-t / 7.5) * np.sin(TAU * 82.4 * ratio * t) * np.sin(TAU * beat * t + c * 1.4) ** 2 * (1 - np.exp(-t / 0.4))
		sides.append(x)
	x = np.stack(sides, 1)
	x = x * 0.7 + x[:, ::-1] * 0.3
	m = Mix(sec, 2)
	m.add(x / np.abs(x).max(), 0.12, 1.0)
	m.add(thump(74, 34, 1.0, 0.09, 0.34, 0.012), 0.12, 0.30)
	y = np.stack([eq(eq(m.x[:, c], 42, -4, 0.8), 330, 4, 0.7) for c in range(2)], 1)
	return space(y, "hall", 0.35, 2.0)


@sound("bell_hum", 4, -23)
def _(r, v):
	"""A palm, a stone or a shot on the fallen bell: it wakes from far below."""
	x = bronze(r, (110.0, 110.0, 164.8, 130.8)[v - 1], 8.0, (0.35, 0.6, 0.3, 0.45)[v - 1], 1.4)
	return space(lp(x, 1500, 1) * 0.6, "hall", 0.4, 3.0)
