"""Les Friches: the voices of the two great beasts of the wide map, and the small life that runs from them.
Read sounds.py first: throats, creaks, flames and falls come from there. All synthesised."""
from sounds import *
from sounds import RECIPES, sound
from sounds_nature import nasal, slope, level, pool_drop
from sounds_places import clink


# ================================================================ Porte-Epave: a hermit crab in a wheelhouse

def planks(r, d, rate, base, g=1.0):
	"""Old timber under load, and the iron bolted to it."""
	wood_ = creak(r, d, [(0, rate * 0.4), (d * 0.45, rate), (d, rate * 0.35)], base * np.array([1, 1.83, 2.9, 4.4, 6.3]), 0.022, 0.3)
	iron_ = creak(r, d, [(0, rate * 0.3), (d * 0.55, rate * 0.8), (d, rate * 0.25)], base * 0.42 * np.array([1, 2.13, 3.41, 5.23, 7.7, 11.3]), 0.12, 0.3)
	return (pk(wood_) + 0.7 * pk(iron_)) * g


def claw(r, size=1.0):
	"""The great pincer shuts: a shell as thick as a door."""
	f = 330 / size
	x = modal(0.4, f * np.array([1, 1.72, 2.61, 3.9, 5.8, 8.3]) * r.uniform(0.95, 1.05, 6), [1, 0.9, 0.7, 0.5, 0.35, 0.2], np.array([0.030, 0.022, 0.015, 0.010, 0.006, 0.004]) * size)
	m = Mix(0.45).add(pk(x), 0.012, 1.0).add(burst(r, 0.1, 0.004, 900, 9000, 0.0003), 0.012, 0.7)
	m.add(drive(thump(170 / size, 58 / size, 0.3, 0.02, 0.06, 0.001), 2.0), 0.012, 0.8)
	return m.x


def froth(r, d, env, density=60):
	"""Water and air at the mouth parts."""
	m = Mix(d + 0.1)
	bank = [bubble(r, 240 * 7 ** r.random()) for _i in range(24)]
	for t in np.sort(r.uniform(0, d, int(d * density))):
		if r.random() < env[min(len(env) - 1, int(t * SR))]:
			m.add(bank[int(r.integers(24))], t, r.uniform(0.1, 0.7))
	return m.x


def conch(r, d, f0, s=1.0):
	"""Air forced through the whole wreck: a hoarse horn, deep in the shell."""
	return beast_voice(r, d, [(0, f0 * 0.8), (d * 0.22, f0 * 1.12), (d * 0.6, f0), (d, f0 * 0.62)], [(0, 0), (d * 0.12, 0.7), (d * 0.3, 1), (d * 0.68, 0.8), (d, 0)], 0.95,
		[(0, 0.15), (d * 0.3, 0.75), (d * 0.7, 0.55), (d, 0.1)], 0.35 * s, 0.35, 0.5, 2.4, (1.0, 1.503, 0.5), 3400)


@sound("beast_roar.porte_epave", 3, -11, q=5)
def _(r, v):
	d = 3.1
	n = N(d)
	m = Mix(d + 0.4)
	m.add(conch(r, d - 0.2, r.uniform(66, 76)), 0.12, 1.0)
	m.add(planks(r, d, r.uniform(34, 48), r.uniform(175, 230)), 0, 0.42)
	m.add(pk(froth(r, d, hump(n, 0, 0.9, d))), 0, 0.26)
	for t in ((0.02, 0.16), (0.05, 0.62, 0.78), (0.03, 0.18, 2.3))[v - 1]:
		m.add(claw(r, r.uniform(0.95, 1.15)), t, r.uniform(0.45, 0.7))
	m.add(pk(slope(r, n, 900, 5200, -3, 2) * hump(n, 0, 1.0, d, 1.6)), 0, 0.10)
	return report_wide(m.x, 0.16, 0.36, 1.9)


@sound("beast_flinch.porte_epave", 3, -14)
def _(r, v):
	d = 0.95
	m = Mix(d + 0.2)
	m.add(claw(r, r.uniform(0.8, 1.0)), 0, 0.9)
	m.add(planks(r, 0.7, 70, r.uniform(240, 330)), 0.03, 0.55)
	m.add(conch(r, 0.8, r.uniform(120, 150), 1.6), 0.02, 0.75)
	m.add(pk(froth(r, 0.8, np.ones(N(0.8)), 90)), 0.08, 0.3)
	return report_wide(m.x, 0.14, 0.14, 0.8)


@sound("beast_topple.porte_epave", 3, -12)
def _(r, v):
	"""The wheelhouse goes over: timber first, then iron, then everything that was still on the shelves."""
	d = 3.0
	n = N(d)
	m = Mix(d)
	m.add(planks(r, 0.9, 58, r.uniform(150, 200)), 0, 0.5)
	t0 = 0.62
	m.add(boom(r, 1.6, 1.0, 1), t0, 1.0)
	for k in range(6):                               # boards give way
		x = modal(0.25, r.uniform(240, 700) * np.array([1, 1.7, 2.7, 4.1]), [1, 0.8, 0.5, 0.3], np.array([0.03, 0.02, 0.012, 0.007]))
		m.add(pk(pk(x) + burst(r, 0.25, 0.006, 700, 7000, 0.0003)), t0 + r.uniform(-0.05, 0.45), r.uniform(0.3, 0.7))
	m.add(debris(r, d - t0, 22, 0.05, 1.5, 260, 1900, 0.55, wood=True), t0)
	m.add(girder(r, 0.8, r.uniform(120, 160), 1.8), t0 + 0.05, 0.4)
	for _i in range(9):
		m.add(clink(r, r.uniform(800, 2600), r.uniform(0.01, 0.03)), t0 + r.uniform(0.1, 1.5), r.uniform(0.05, 0.22))
	m.add(splash(r, 1.2, 1.4, 40), t0 + 0.12, 0.35)
	return report_wide(m.x, 0.16, 0.22, 1.3)


@sound("beast_die.porte_epave", 1, -12.5, q=5)
def _(r, v):
	"""The horn runs out of air, the wreck settles on the sand and lets its water go."""
	d = 5.6
	n = N(d)
	m = Mix(d + 0.4)
	m.add(conch(r, 3.6, 62), 0, 1.0)
	m.add(planks(r, 3.8, 30, 160), 0.5, 0.5)
	m.add(planks(r, 1.7, 12, 120), 3.7, 0.35)
	m.add(pk(froth(r, d, curve([(0, 0.2), (2.6, 0.9), (d, 0)], n), 50)), 0, 0.32)
	m.add(pk(slope(r, N(2.4), 260, 2600, -3, 2) * hump(N(2.4), 0, 0.8, 2.4, 1.2)), 2.7, 0.22)
	t = 2.9
	for k in range(9):                               # the legs, one by one
		m.add(claw(r, 0.6), t, 0.20 * 0.86 ** k)
		t += 0.12 * 1.22 ** k
	return report_wide(m.x, 0.16, 0.36, 1.9)


# ================================================================ Braisard: a salamander of embers

def crackle(r, d, env, density=55, top=1.0):
	"""Sap and slag that burst."""
	m = Mix(d + 0.05)
	for t in np.sort(r.uniform(0, d, int(d * density))):
		if r.random() < env[min(len(env) - 1, int(t * SR))]:
			tau = r.uniform(0.0006, 0.0045)
			f = 800 * 9 ** r.random()
			m.add(burst(r, tau * 7, tau, f * 0.5, min(f * 2.2, 15000), 0.0002), t, min(0.10 + r.pareto(1.9) * 0.16, top))
	return m.x


def cinders(r, d, count, t0=0.0):
	"""Slag tumbling: glassy, light, uneven."""
	m = Mix(d)
	for _i in range(count):
		m.add(clink(r, r.uniform(700, 2400), r.uniform(0.004, 0.016), 0.95), t0 + (d - t0 - 0.2) * r.random() ** 1.8, r.uniform(0.08, 0.6))
	return m.x


def bellows(r, d, env):
	"""Breath of a forge: air through the coals, low and torn."""
	n = N(d)
	b = np.clip(1 + 0.35 * wander(r, n, 7) + 0.25 * wander(r, n, 23), 0.1, 2.4)
	return level(noise(r, n, 55, 420, -2)) * env * b * 0.6 + level(slope(r, n, 380, 5200, -4)) * env ** 1.4 * b * 0.5


@sound("beast_roar.braisard", 3, -11, q=5)
def _(r, v):
	d = 2.9
	n = N(d)
	s = r.uniform(0.94, 1.06)
	e = curve([(0, 0), (0.35, 0.35), (0.62, 0.15), (0.8, 1.0), (1.8, 0.75), (d, 0)], n)
	m = Mix(d + 0.4)
	m.add(beast_voice(r, d - 0.55, [(0, 84 * s), (0.28, 138 * s), (1.1, 118 * s), (d - 0.55, 56 * s)], [(0, 0), (0.14, 0.9), (0.6, 1), (1.4, 0.7), (d - 0.55, 0)], 0.38,
		[(0, 0.2), (0.25, 1.0), (1.3, 0.75), (d - 0.55, 0.15)], 0.9, 1.5, 0.8, 2.8, (1.0, 0.503), 5600), 0.55, 1.0)
	m.add(pk(bellows(r, d, e)), 0, 0.75)             # it draws breath, then the fire answers
	m.add(pk(crackle(r, d, e, 95)), 0, 0.45)
	m.add(pk(cinders(r, d, 16, 0.7)), 0, 0.16)
	return report_wide(m.x, 0.16, 0.32, 1.7)


@sound("beast_flinch.braisard", 3, -14)
def _(r, v):
	d = 0.9
	n = N(d)
	s = r.uniform(0.92, 1.1)
	m = Mix(d + 0.2)
	m.add(beast_voice(r, 0.6, [(0, 170 * s), (0.10, 270 * s), (0.6, 120 * s)], [(0, 0), (0.03, 1), (0.22, 0.75), (0.6, 0)], 0.30, [(0, 0.5), (0.1, 1), (0.6, 0.2)], 1.0, 1.4, 0.7, 2.8, (1.0, 0.503), 6000), 0, 1.0)
	m.add(pk(slope(r, n, 1500, 8000, -2, 2) * perc(n, 0.16, 0.012)), 0.02, 0.35)     # spits steam
	m.add(pk(crackle(r, d, perc(n, 0.3), 150)), 0, 0.5)
	m.add(pk(cinders(r, d, 7, 0.05)), 0, 0.22)
	return report_wide(m.x, 0.14, 0.14, 0.8)


@sound("beast_topple.braisard", 3, -12)
def _(r, v):
	"""A furnace overturned: the weight, the slag that scatters, a breath of fire along the ground."""
	d = 2.9
	n = N(d)
	m = Mix(d)
	t0 = 0.30
	m.add(beast_voice(r, 0.6, [(0, 150), (0.12, 190), (0.6, 80)], [(0, 0), (0.05, 1), (0.6, 0)], 0.38, [(0, 0.6), (0.6, 0.2)], 1.0, 1.4, 0.8, 2.6, (1.0,), 4800), 0, 0.5)
	m.add(boom(r, 1.6, 1.05, 1), t0, 1.0)
	e = curve([(0, 0), (t0, 0.1), (t0 + 0.12, 1.0), (t0 + 0.9, 0.35), (d, 0)], n)
	m.add(pk(bellows(r, d, e)), 0, 0.6)
	m.add(pk(crackle(r, d, e, 130)), 0, 0.42)
	m.add(pk(cinders(r, d - t0, 46)), t0 + 0.04, 0.42)
	m.add(debris(r, d - t0, 12, 0.05, 1.2, 300, 1800, 0.4), t0)
	return report_wide(m.x, 0.16, 0.22, 1.2)


@sound("beast_die.braisard", 1, -12.5, q=5)
def _(r, v):
	"""The fire goes out of it: a long breath, embers that space out, slag that ticks as it cools."""
	d = 6.2
	n = N(d)
	m = Mix(d + 0.3)
	m.add(beast_voice(r, 3.3, [(0, 100), (0.3, 142), (1.3, 104), (2.3, 74), (3.3, 44)], [(0, 0), (0.12, 1), (0.9, 0.8), (1.3, 0.45), (1.7, 0.7), (2.5, 0.35), (3.3, 0)], 0.38,
		[(0, 0.6), (0.3, 1), (1.6, 0.6), (3.3, 0.1)], 0.85, 1.3, 0.8, 2.4, (1.0, 0.503), 5200), 0, 1.0)
	e = curve([(0, 0), (0.2, 0.8), (1.6, 0.5), (3.1, 0.7), (4.6, 0.18), (d, 0)], n)
	m.add(pk(bellows(r, d, e)), 0, 0.55)
	m.add(pk(crackle(r, d, curve([(0, 0.8), (3.0, 0.7), (4.5, 0.25), (d, 0.03)], n), 80)), 0, 0.4)
	m.add(pk(slope(r, N(2.6), 1400, 7000, -2, 2) * hump(N(2.6), 0, 0.5, 2.6, 1.3)), 2.8, 0.14)
	t, gap = 3.3, 0.10
	f = r.uniform(1300, 1700)
	while t < d - 0.3:                               # cooling
		m.add(clink(r, f * r.uniform(0.8, 1.25), r.uniform(0.006, 0.02), 0.9), t, r.uniform(0.06, 0.18))
		t += gap
		gap *= r.uniform(1.05, 1.35)
	return report_wide(m.x, 0.16, 0.34, 1.8)


# ================================================================ small life of the wide map: short cries

@sound("fauna_deer", 4, -21)
def _(r, v):
	"""A roe deer barks once or twice as it goes: hoarse, short, surprisingly big."""
	m = Mix(2.4)
	t = 0.0
	for k in range((1, 2, 1, 3)[v - 1]):
		d = r.uniform(0.20, 0.30)
		f = r.uniform(300, 380)
		m.add(beast_voice(r, d, [(0, f * 0.85), (d * 0.25, f * 1.2), (d, f * 0.7)], [(0, 0), (0.015, 1), (d * 0.45, 0.7), (d, 0)], 0.19, [(0, 0.4), (d * 0.25, 1), (d, 0.3)], 1.1, 1.0, 0.7, 2.6, (1.0,), 5200), t, 1.0 - 0.18 * k)
		t += d + r.uniform(0.28, 0.5)
	return space(lp(m.x, 5200, 1) * 0.7, "forest", 0.4, 1.1)


@sound("fauna_heron", 4, -22)
def _(r, v):
	"""A heron, put out at being disturbed."""
	m = Mix(1.9)
	t = 0.0
	for _k in range(1 + v % 2):
		d = r.uniform(0.30, 0.46)
		f = r.uniform(235, 310)
		m.add(beast_voice(r, d, [(0, f), (d * 0.3, f * 1.2), (d, f * 0.85)], [(0, 0), (0.02, 1), (d * 0.6, 0.8), (d, 0)], 0.12, [(0, 0.6), (d * 0.4, 1), (d, 0.4)], 1.4, 0.8, 0.8, 3.0), t, 1.0)
		t += d + r.uniform(0.25, 0.4)
	return space(lp(m.x, 4200) * 0.7, "forest", 0.35, 1.0)


@sound("fauna_sheep", 5, -22)
def _(r, v):
	"""A sheep gone wild: the shake in the voice is the whole animal."""
	d = r.uniform(0.6, 1.05)
	n = N(d)
	f = r.uniform(205, 250) if v % 2 else r.uniform(310, 390)          # ewe, lamb
	shake = r.uniform(7.5, 9.5)
	y = nasal(r, [(0, f * 0.86), (d * 0.12, f * 1.06), (d * 0.6, f), (d, f * 0.82)], [(0, 0), (0.05, 0.9), (d * 0.3, 1), (d * 0.8, 0.7), (d, 0)], 0.35, 0.22, 0.10, ((820, 1.0), (1750, 0.85), (2900, 0.4)), 41)
	y = y * (1 - 0.45 * curve([(0, 0.2), (d * 0.3, 1), (d, 1)], n) * (0.5 + 0.5 * np.sin(TAU * shake * tt(n) + r.uniform(0, 6))))
	y = warp(r, y, 0.012, shake * 0.8)
	return space(lp(y, 4800, 1) * 0.7, "valley", 0.16, 1.2)


@sound("fauna_gull", 5, -22)
def _(r, v):
	"""One gull, one word."""
	m = Mix(1.4)
	t = 0.0
	f = r.uniform(820, 1000)
	for k in range((1, 3, 1, 2, 4)[v - 1]):
		d = r.uniform(0.11, 0.17) if v in (2, 5) else r.uniform(0.32, 0.5)
		m.add(nasal(r, [(0, f * 0.85), (d * 0.25, f * 1.3), (d, f * 0.82)], [(0, 0), (0.02, 0.9), (d * 0.35, 1), (d, 0)], 0.75, r.uniform(0.1, 0.4), 0.05, ((1900, 1.0), (3300, 0.6)), r.uniform(55, 95)), t, 1.0 - 0.1 * k)
		t += d + r.uniform(0.04, 0.10)
	return space(lp(m.x, 6500, 1) * 0.7, "street", 0.18, 0.8)


@sound("fauna_fox", 5, -22)
def _(r, v):
	"""A fox: three thin barks, or the long torn cry that is not a child."""
	m = Mix(2.4)
	if v <= 3:
		t = 0.0
		f = r.uniform(520, 640)
		for k in range(int(r.integers(2, 5))):
			d = r.uniform(0.10, 0.15)
			m.add(beast_voice(r, d, [(0, f * 0.8), (d * 0.3, f * 1.25), (d, f * 0.75)], [(0, 0), (0.012, 1), (d * 0.5, 0.7), (d, 0)], 0.10, [(0, 0.4), (d * 0.3, 1), (d, 0.3)], 0.8, 0.8, 0.5, 2.4, (1.0,), 6500), t, r.uniform(0.75, 1.0))
			t += d + r.uniform(0.12, 0.2)
	else:
		d = r.uniform(0.75, 1.0)
		f = r.uniform(620, 760)
		m.add(beast_voice(r, d, [(0, f * 0.7), (d * 0.3, f * 1.3), (d * 0.7, f * 1.15), (d, f * 0.8)], [(0, 0), (0.08, 0.7), (d * 0.45, 1), (d, 0)], 0.11, [(0, 0.3), (d * 0.4, 1), (d, 0.3)], 1.5, 1.3, 0.9, 3.0, (1.0,), 7000), 0, 1.0)
	return space(lp(m.x, 6000, 1) * 0.7, "forest", 0.45, 1.3)


@sound("fauna_boar", 5, -21)
def _(r, v):
	"""Boars in the thicket: grunts that mean food, a snort that means go."""
	m = Mix(2.2)
	t = 0.0
	if v <= 3:
		for _k in range(int(r.integers(2, 6))):
			d = r.uniform(0.10, 0.22)
			f = r.uniform(58, 88)
			m.add(beast_voice(r, d, [(0, f), (d * 0.4, f * 1.3), (d, f * 0.9)], [(0, 0), (0.02, 1), (d * 0.6, 0.8), (d, 0)], 0.24, [(0, 0.2), (d * 0.4, 0.6), (d, 0.15)], 1.1, 0.8, 0.6, 2.4, (1.0,), 3600), t, r.uniform(0.6, 1.0))
			t += d + r.uniform(0.06, 0.28)
	else:                                            # alarm: a blow through the nose, then a squeal
		n = N(0.35)
		m.add(pk(slope(r, n, 300, 3600, -3, 2) * perc(n, 0.09, 0.01) * (1 + 0.6 * wander(r, n, 60))), 0, 0.8)
		d = r.uniform(0.35, 0.55)
		m.add(beast_voice(r, d, [(0, 420), (d * 0.3, 880), (d, 560)], [(0, 0), (0.03, 1), (d * 0.6, 0.7), (d, 0)], 0.14, [(0, 0.5), (d * 0.3, 1), (d, 0.4)], 1.2, 0.9, 0.7, 2.8, (1.0,), 6000), 0.30, 0.7)
	return space(lp(m.x, 5200, 1) * 0.7, "forest", 0.3, 0.8)


@sound("fauna_flock", 4, -21)
def _(r, v):
	"""A whole flock leaves the ground: first a clap, then a hundred wings, then only air."""
	d = 3.0
	m = Mix(d + 0.2)
	size = (1.0, 0.7, 1.25, 0.85)[v - 1]             # small birds beat faster
	for b in range(22):
		t = 0.02 + r.exponential(0.20)
		rate = r.uniform(9, 14) / size
		life = r.uniform(0.9, 2.4)
		g0 = r.uniform(0.3, 1.0)
		flap = [burst(r, 0.07 * size, 0.009 * size, 240 / size, r.uniform(2400, 5200), 0.004, -3) for _i in range(3)]
		t1 = t
		while t1 < min(t + life, d - 0.1):
			u = (t1 - t) / life
			m.add(flap[int(r.integers(3))], t1, g0 * (1 - u) ** 1.3 * r.uniform(0.6, 1.0))
			t1 += r.uniform(0.92, 1.08) / rate
	n = N(d)
	m.add(level(slope(r, n, 500, 4200, -3)) * curve([(0, 0), (0.15, 1), (0.9, 0.5), (d, 0)], n), 0, 0.12)
	for _i in range(int(r.integers(2, 6))):          # a few of them complain
		f, dd = r.uniform(1700, 3600), r.uniform(0.05, 0.10)
		m.add(whistle(r, [(0, f), (dd * 0.4, f * 1.25), (dd, f * 0.8)], [(0, 0), (0.01, 1), (dd, 0)], 0.15, 0.15), r.uniform(0.05, 1.3), r.uniform(0.3, 0.7))
	return space(lp(m.x, 6500, 1), "forest", 0.22, 0.9)
