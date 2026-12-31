"""Les Friches: the small sounds of the hands. Fishing, arms, trails, letters, camera, notebook.
Read sounds.py first. All synthesised, mono: these are close, dry and short; the place answers through the bus."""
from sounds import *
from sounds import RECIPES, sound
from sounds_nature import level, pool_drop
from sounds_places import clink


def slide(r, d, lo=900, hi=6000, peak=0.6, tilt=-2):
	"""One surface along another, metal on oiled metal or paper on wood."""
	n = N(d)
	return pk(noise(r, n, lo, hi, tilt) * hump(n, 0, d * peak, d, 0.8) * (1 + 0.35 * np.maximum(wander(r, n, 60), -1.5)))


def spring(r, d, f=900, g=1.0):
	"""A coil let go: a few loose turns rubbing."""
	f *= r.uniform(0.92, 1.1)
	return pk(modal(d, f * np.array([1, 1.51, 2.32, 3.4, 4.9]), [1, 0.7, 0.6, 0.4, 0.25], np.array([0.05, 0.04, 0.03, 0.02, 0.012]))) * g


def ratchet(r, d, rate, res, tau=0.004, jitter=0.05, start=0.0):
	"""Pawl on a toothed wheel. rate: points (time, teeth a second)."""
	n = N(d)
	ph = np.cumsum(curve(rate, n, True)) / SR
	hits = np.nonzero(np.diff(np.floor(ph), prepend=0) > 0)[0]
	x = np.zeros(n)
	for h in hits:
		k = int(h + r.normal(0, jitter) * SR / 40)
		if N(start) <= k < n:
			x[k] += r.uniform(0.55, 1.0)
	return pk(ring(x, res, [1.0 / (1 + 0.45 * i) for i in range(len(res))], [tau / (1 + 0.3 * i) for i in range(len(res))]))


def paper(r, d, env, stiff=1.0):
	"""A sheet that bends: crackles in bunches over a soft brushing."""
	n = N(d)
	e = env * np.clip(0.55 + 0.6 * wander(r, n, 16), 0.05, 2.0)
	x = pk(rustle(r, d, e, 620 * stiff, 1300, 8800, (0.0006, 0.003), 0.10))
	return pk(x + 0.35 * pk(noise(r, n, 600, 5200, -3) * env))


def chink(r, f, tau=0.12):
	"""A bead, a ring, a token: very small, already gone."""
	return pk(modal(tau * 5, f * np.array([1, 2.71, 4.13, 5.62]) * r.uniform(0.985, 1.015, 4), [1, 0.45, 0.25, 0.12], tau * np.array([1, 0.6, 0.35, 0.2])))


# ================================================================ fishing

@sound("cast_whip", 3, -20, q=3)
def _(r, v):
	d = 1.0
	m = Mix(d)
	t = r.uniform(0.13, 0.17)
	m.add(whoosh(r, 0.42, [(0, 420), (t, r.uniform(1500, 1900)), (0.42, 520)], hump(N(0.42), 0, t, 0.36, 1.5), 2.2), 0, 1.0)
	m.add(whoosh(r, 0.3, [(0, 1600), (t, r.uniform(4200, 5200)), (0.3, 1900)], hump(N(0.3), t * 0.45, t, 0.25, 1.8), 3.0), 0, 0.38)
	line = ratchet(r, 0.78, [(0, 190), (0.2, 150), (0.78, 34)], [2100, 3600, 5900], 0.0016, 0.03)       # the line leaves the reel
	m.add(line * hump(len(line), 0, 0.06, 0.78, 1.2), t + 0.02, 0.17)
	m.add(whoosh(r, 0.7, [(0, 5200), (0.7, 2500)], hump(N(0.7), 0, 0.08, 0.7, 1.3), 1.4), t + 0.03, 0.15)
	m.add(cloth(r, 0.2, hump(N(0.2), 0, 0.07, 0.2)), 0, 0.12)
	return m.x


@sound("float_plop", 3, -22, q=3)
def _(r, v):
	d = 0.75
	f = (430, 520, 370)[v - 1]
	m = Mix(d)
	m.add(burst(r, 0.05, 0.007, 500, 5200, 0.001, -3), 0, 0.35)
	m.add(bubble(r, f, 0.16, 0.9), 0.012, 1.0)
	m.add(bubble(r, f * 1.9, 0.08, 0.6), 0.075 + 0.01 * v, 0.3)
	for _i in range(5):
		m.add(pool_drop(r, r.uniform(900, 2400)), 0.12 + 0.4 * r.random() ** 1.4, r.uniform(0.04, 0.14))
	return space(m.x, "valley", 0.05, 0.4)


@sound("reel_tick", 5, -31, q=3)
def _(r, v):
	"""One tooth of the reel. It comes twelve times a second: dry, small, never sharp."""
	f = 1750 * r.uniform(0.94, 1.06)
	x = modal(0.08, f * np.array([1, 1.62, 2.44, 3.3]), [1, 0.6, 0.3, 0.12], [0.0060, 0.0035, 0.002, 0.0012])
	m = Mix(0.08).add(pk(x), 0, 1.0).add(burst(r, 0.03, 0.0011, 1500, 7000, 0.0003), 0, 0.3)
	return m.add(thump(520, 260, 0.08, 0.006, 0.011), 0, 0.4).x


@sound("reel_drag", 3, -22, q=3)
def _(r, v):
	d = 0.66
	n = N(d)
	top = r.uniform(165, 205)
	x = ratchet(r, d, [(0, top * 0.55), (0.07, top), (0.35, top * 0.86), (d, top * 0.42)], [1350, 2500, 3900, 5600], 0.0032, 0.012)
	env = hump(n, 0, 0.07, d, 0.8)
	m = Mix(d).add(lp(x, 6200) * env, 0, 1.0)
	m.add(pk(bp(x, 900, 1700) * env), 0, 0.35)
	m.add(whoosh(r, d, [(0, 1500), (0.1, 2700), (d, 1300)], env, 2.0), 0, 0.22)
	return m.x


@sound("line_sing", 4, -25, q=3)
def _(r, v):
	"""Taut line in the wind. The game raises its pitch with the tension and overlaps it."""
	d = 0.95
	n = N(d)
	f = 560 * r.uniform(0.985, 1.015) * (1 + 0.004 * np.sin(TAU * r.uniform(4.5, 6) * tt(n)) + 0.003 * wander(r, n, 7))
	ph = np.cumsum(f) / SR * TAU
	flow = 0.7 + 0.3 * np.clip(wander(r, n, 6), -1.6, 1.6)
	x = (np.sin(ph) + 0.42 * np.sin(2 * ph + 1) * flow + 0.2 * np.sin(3.01 * ph) * flow ** 2 + 0.08 * np.sin(4.02 * ph)) * flow
	air = whoosh(r, d, [(0, 1100), (d * 0.5, 1700), (d, 1100)], np.ones(n), 5.0)
	return pk(pk(x) + 0.22 * air) * hump(n, 0, d * 0.42, d, 1.2)


@sound("fish_flap", 4, -20, q=3)
def _(r, v):
	d = 0.95
	m = Mix(d)
	t, gap = 0.0, r.uniform(0.085, 0.11)
	for i in range((5, 4, 6, 3)[v - 1]):
		g = (0.75, 1.0, 0.8, 0.6, 0.4, 0.25)[i]
		m.add(burst(r, 0.09, r.uniform(0.010, 0.016), 260, 3600, 0.0012, -3), t, g)
		m.add(thump(r.uniform(190, 240), 95, 0.12, 0.012, 0.022, 0.001), t, g * 0.55)
		m.add(pk(rustle(r, 0.07, hump(N(0.07), 0, 0.012, 0.07), 1900, 3000, 9500, (0.0005, 0.0018), 0.05)), t + 0.004, g * 0.22)   # scales
		for _j in range(3):
			m.add(pool_drop(r, r.uniform(1100, 3000)), t + r.uniform(0.02, 0.2), g * r.uniform(0.05, 0.16))
		t += gap * r.uniform(0.8, 1.25)
		gap *= 1.16
	return m.x


@sound("reel_in", 2, -25, q=3)
def _(r, v):
	"""The rod comes out or goes back: sleeve, cork, a few turns of the handle."""
	d = 0.95
	m = Mix(d)
	m.add(cloth(r, 0.34, hump(N(0.34), 0, 0.12, 0.34)), 0, 0.4)
	m.add(debris(r, 0.12, 2, 0, 0.03, 500, 1300, 0.7, wood=True), 0.08, 0.4)
	x = ratchet(r, 0.6, [(0, 15), (0.3, 24), (0.6, 13)], [1700, 2750, 4200], 0.0045, 0.05)
	m.add(x * hump(len(x), 0, 0.28, 0.62, 0.6), 0.2, 0.55)
	m.add(metal_click(r, 1300, 0.007, 0.5), 0.8 + 0.03 * v, 0.4)
	return m.x


@sound("hook_set", 2, -21, q=3)
def _(r, v):
	d = 0.85
	n = N(d)
	m = Mix(d)
	m.add(whoosh(r, 0.24, [(0, 600), (0.08, 2300), (0.24, 900)], hump(N(0.24), 0, 0.08, 0.24, 1.5), 2.2), 0, 0.5)
	m.add(pk(pluck(r, r.uniform(228, 250), 0.7, 0.5, 0.42, 0.13)), 0.075, 0.5)                              # the line snaps straight
	m.add(creak(r, 0.3, [(0, 70), (0.3, 34)], [310, 640, 1150], 0.012), 0.09, 0.28)                          # cane bends
	m.add(splash(r, 0.6, 0.55, 8), 0.1, 0.5)
	return m.x


# ================================================================ arms: one mechanism each

@sound("pump", 3, -22, q=3)
def _(r, v):
	d = 0.3
	m = Mix(d)
	m.add(slide(r, 0.13, 500, 4600, 0.7, -3), 0, 0.42)
	m.add(pk(metal_click(r, 560, 0.018, 1.3) + 0.6 * thump(260, 120, 0.09, 0.012, 0.022)), 0.115, 1.0)
	m.add(metal_click(r, 1250, 0.008, 0.3), 0.137, 0.22)
	m.add(spring(r, 0.14, 820), 0.12, 0.09)
	return space(m.x, "room", 0.06, 0.12)


@sound("pump_home", 3, -21, q=3)
def _(r, v):
	d = 0.3
	m = Mix(d)
	m.add(slide(r, 0.10, 600, 5200, 0.75, -3), 0, 0.34)
	m.add(pk(metal_click(r, 700, 0.020, 1.2) + 0.8 * thump(230, 92, 0.09, 0.012, 0.026)), 0.09, 1.0)
	m.add(metal_click(r, 1700, 0.007, 0.2), 0.104, 0.26)
	return space(m.x, "room", 0.06, 0.12)


# base pitch of the lock, its weight, how much spring is heard
BOLTS = {"wisp": (1500, 0.35, 0.22), "vicar": (980, 0.8, 0.12), "rime": (1900, 0.4, 0.05)}


def bolt(r, key, home):
	f, weight, coil = BOLTS[key]
	d = 0.26
	m = Mix(d)
	m.add(slide(r, 0.085, 1100, 7000 if key != "vicar" else 5200, 0.7), 0, 0.28)
	t = 0.07
	m.add(pk(metal_click(r, f * (0.82 if home else 1.0), 0.014 + 0.004 * weight, 0.5 + weight) + weight * (0.7 if home else 0.35) * thump(280, 120, 0.09, 0.01, 0.018)), t, 1.0)
	if home:
		m.add(metal_click(r, f * 1.7, 0.006, 0.2), t + 0.022, 0.26)
	else:
		m.add(spring(r, 0.15, f * 0.8), t, coil)
	if key == "rime":
		m.add(pk(plate(r, 0.2, r.uniform(2500, 3100), 7, 0.025, 0.7)), t, 0.16)
	return space(m.x, "room", 0.06, 0.12)


for _key in BOLTS:
	sound("bolt." + _key, 2, -23, q=3)(lambda r, v, k=_key: bolt(r, k, False))
	sound("bolt_home." + _key, 2, -22, q=3)(lambda r, v, k=_key: bolt(r, k, True))


@sound("shell_in", 4, -23, q=3)
def _(r, v):
	"""A fat shell pushed past the gate: waxed card, brass rim, the spring gives."""
	m = Mix(0.3)
	m.add(slide(r, 0.11, 380, 3200, 0.7, -4), 0, 0.5)
	m.add(pk(metal_click(r, 1120, 0.008, 0.9) + 0.7 * thump(360, 170, 0.09, 0.008, 0.014)), 0.095, 0.95)
	m.add(spring(r, 0.13, 640), 0.10, 0.12)
	m.add(metal_click(r, 2100, 0.005, 0.2), 0.128 + r.uniform(0, 0.01), 0.24)
	return space(m.x, "room", 0.05, 0.12)


# base pitch, weight, hollow body
MAGS = {"wisp": (1050, 0.45, 520), "vicar": (720, 0.85, 340), "cinder": (520, 1.0, 235)}


def magazine(r, key, inside):
	f, weight, hollow = MAGS[key]
	d = 0.34
	m = Mix(d)
	body = modal(0.14, hollow * np.array([1, 1.7, 2.6]), [1, 0.5, 0.3], [0.022, 0.014, 0.009])
	if inside:
		m.add(slide(r, 0.12, 650, 5000, 0.8), 0, 0.30)
		m.add(pk(metal_click(r, f * 0.8, 0.014, 1.0) + weight * thump(290, 105, 0.09, 0.011, 0.024) + 0.4 * pk(body)[:N(0.09)]), 0.115, 1.0)
		m.add(metal_click(r, f * 2.1, 0.006, 0.2), 0.142, 0.28)
	else:
		m.add(metal_click(r, f * 1.5, 0.007, 0.4), 0, 0.65)
		m.add(slide(r, 0.17, 700, 5600, 0.35), 0.018, 0.42)
		m.add(pk(body), 0.03, 0.6 * weight)
	return space(m.x, "room", 0.05, 0.12)


for _key in MAGS:
	sound("mag_out." + _key, 2, -24, q=3)(lambda r, v, k=_key: magazine(r, k, False))
	sound("mag_in." + _key, 2, -22, q=3)(lambda r, v, k=_key: magazine(r, k, True))


@sound("drum", 2, -22, q=3)
def _(r, v):
	"""The drum of flares swings on its hinge and claps, open or shut."""
	m = Mix(0.4)
	m.add(creak(r, 0.12, [(0, 120), (0.12, 210)], [720, 1490, 2600], 0.012), 0, 0.16)
	m.add(pk(metal_click(r, 400 + 30 * v, 0.030, 1.3) + 0.8 * thump(230, 88, 0.09, 0.012, 0.028)), 0.05, 1.0)
	m.add(metal_click(r, 900, 0.012, 0.4), 0.085, 0.3)
	return space(m.x, "room", 0.08, 0.16)


@sound("vial_out", 2, -25, q=3)
def _(r, v):
	d = 0.5
	m = Mix(d)
	m.add(metal_click(r, 1500, 0.006, 0.3), 0, 0.4)
	x = creak(r, 0.14, [(0, 160), (0.14, 330)], [1900, 3300, 5200], 0.010)
	m.add(x, 0.01, 0.2)
	m.add(chink(r, r.uniform(2150, 2350), 0.05), 0.12, 0.42)
	m.add(pk(noise(r, N(0.34), 2600, 10000, -2) * hump(N(0.34), 0, 0.03, 0.34, 1.6)), 0.13, 0.34)          # cold breath
	return space(m.x, "room", 0.08, 0.2)


@sound("vial_in", 2, -23, q=3)
def _(r, v):
	d = 0.6
	m = Mix(d)
	m.add(slide(r, 0.10, 1400, 7000, 0.75), 0, 0.2)
	m.add(chink(r, (1720, 2060)[v - 1], (0.05, 0.075)[v - 1]), 0.09, 0.75)
	m.add(pk(thump(330, 150, 0.09, 0.01, 0.018)), 0.09, 0.55)
	for i in range(1 + v):
		m.add(bubble(r, r.uniform(600, 1000) * (1, 1.6)[v - 1], 0.07), 0.15 + 0.06 * i + r.uniform(0, 0.03), 0.2)
	m.add(metal_click(r, 1650, 0.008, 0.4), 0.185, 0.5)
	frost = rustle(r, 0.35, hump(N(0.35), 0, 0.06, 0.35, 1.4), 260, 3500, 11000, (0.0004, 0.002), 0.03)
	m.add(pk(frost), 0.2, 0.2)
	return space(m.x, "room", 0.08, 0.2)


@sound("quiver", 3, -25, q=3)
def _(r, v):
	"""A sheaf of arrows leaves its case or drops into it: shafts knocking, feathers."""
	d = 0.5
	m = Mix(d)
	m.add(pk(rustle(r, 0.32, hump(N(0.32), 0, 0.1, 0.32), 700, 1200, 6500, (0.001, 0.004))), 0, 0.42)
	for i in range(5):
		f = r.uniform(620, 1250)
		m.add(pk(modal(0.06, f * np.array([1, 2.3, 3.9]), [1, 0.5, 0.25], [0.009, 0.005, 0.003])), 0.04 + 0.26 * r.random(), r.uniform(0.25, 0.6))
	m.add(cloth(r, 0.3, hump(N(0.3), 0, 0.12, 0.3), 180, 2200), 0.03, 0.25)
	return m.x


@sound("arrow_nock", 4, -25, q=3)
def _(r, v):
	m = Mix(0.3)
	m.add(pk(rustle(r, 0.09, hump(N(0.09), 0, 0.05, 0.09), 700, 1500, 6000, (0.0008, 0.003))), 0, 0.25)
	f = r.uniform(1050, 1300)
	m.add(pk(modal(0.07, f * np.array([1, 1.9, 3.3]), [1, 0.5, 0.3], [0.007, 0.005, 0.003]) + 0.3 * burst(r, 0.07, 0.0015, 1500, 9000)), 0.07, 0.8)
	m.add(pk(pluck(r, r.uniform(104, 116), 0.2, 0.22, 0.25, 0.3)), 0.075, 0.3)                             # the string is touched
	return m.x


@sound("bow_creak", 4, -26, q=3)
def _(r, v):
	d = 0.56
	m = Mix(d)
	f = r.uniform(235, 285)
	m.add(creak(r, d, [(0, 26), (d * 0.6, 62), (d, 95)], f * np.array([1, 2.08, 3.35, 5.1]), 0.014, 0.18), 0, 0.8)
	m.add(creak(r, d, [(0, 60), (d, 150)], [980, 1720, 2900], 0.005, 0.2), 0.03, 0.2)                        # the string's fibres
	m.add(cloth(r, 0.4, hump(N(0.4), 0, 0.2, 0.4), 250, 2600), 0, 0.12)
	return m.x


@sound("crank", 2, -26, q=3)
def _(r, v):
	"""The watch's hands wind back: three quarters of a second of fine teeth, then the spring holds."""
	d = 0.85
	x = ratchet(r, 0.7, [(0, 16), (0.3, 34), (0.7, 19)], [2350, 3900, 6100], 0.0035, 0.02)
	low = ratchet(r, 0.7, [(0, 8), (0.3, 17), (0.7, 9)], [760, 1430], 0.008, 0.02)
	m = Mix(d).add(x, 0, 0.6).add(low, 0, 0.4)
	m.add(chink(r, 2900, 0.05), 0.71, 0.3).add(metal_click(r, 1200, 0.008, 0.5), 0.71, 0.45)
	return m.x


@sound("bellows", 4, -23, q=3)
def _(r, v):
	"""Leather folds, a push of air, embers answering."""
	d = 0.72
	n = N(d)
	m = Mix(d)
	m.add(whoosh(r, d, [(0, 260), (0.16, r.uniform(620, 760)), (d, 300)], hump(n, 0.01, 0.15, 0.6, 1.3), 0.9, 90, 7000), 0, 1.0)
	m.add(pk(noise(r, n, 1200, 6500, -3) * hump(n, 0.03, 0.17, 0.5, 1.5)), 0, 0.25)
	m.add(creak(r, 0.3, [(0, 55), (0.3, 24)], [340, 720, 1300], 0.007, 0.25), 0, 0.2)
	m.add(cloth(r, 0.3, hump(N(0.3), 0, 0.1, 0.3), 160, 1700), 0, 0.3)
	for _i in range(7):
		m.add(burst(r, 0.03, r.uniform(0.001, 0.003), 1500, 9000, 0.0003), 0.14 + 0.4 * r.random(), r.uniform(0.05, 0.2))
	return m.x


@sound("charm", 5, -32, q=3)
def _(r, v):
	"""The trinket hung on the arm: two or three specks of brass and bone."""
	m = Mix(0.55)
	base = (2350, 2640, 2100, 2850, 2480)[v - 1]
	t = 0.0
	for i in range(2 + v % 2):
		if (v + i) % 3 == 2:
			m.add(pk(modal(0.06, base * 0.42 * np.array([1, 2.2, 3.7]), [1, 0.5, 0.3], [0.006, 0.004, 0.002])), t, 0.5)        # bone
		else:
			m.add(chink(r, base * r.uniform(0.94, 1.12), 0.05), t, (0.9, 0.55, 0.35)[i])
		t += r.uniform(0.05, 0.12)
	return m.x


# ---------------------------------------------------------------- looking an arm over: one short phrase each

def handled(r, d):
	"""What they share: sleeve and glove."""
	m = Mix(d)
	m.add(cloth(r, 0.42, hump(N(0.42), 0, 0.15, 0.42)), 0, 0.30)
	m.add(cloth(r, 0.3, hump(N(0.3), 0, 0.12, 0.3), 200, 2400), r.uniform(0.35, 0.5), 0.16)
	return m


@sound("inspect.rook", 2, -27, q=3)
def _(r, v):
	m = handled(r, 1.0)
	m.add(creak(r, 0.34, [(0, 30), (0.34, 52)], [290, 610, 1180, 1900], 0.013), 0.12, 0.42)                 # stock against the shoulder
	m.add(metal_click(r, (560, 760)[v - 1], 0.020, 1.0), (0.50, 0.58)[v - 1], 0.42)
	m.add(chink(r, (1500, 1980)[v - 1], 0.07), (0.53, 0.66)[v - 1], 0.22)
	return space(m.x, "room", 0.07, 0.2)


@sound("inspect.wisp", 2, -28, q=3)
def _(r, v):
	m = handled(r, 1.05)
	x = ratchet(r, 0.7, [(0, 30), (0.25, 82), (0.7, 14)], [2500, 4100, 6300], 0.0026, 0.02)                  # the spool runs free
	m.add(x * hump(len(x), 0, 0.2, 0.72, 0.7), 0.22, 0.42)
	m.add(whoosh(r, 0.6, [(0, 700), (0.2, 1500), (0.6, 600)], hump(N(0.6), 0, 0.2, 0.6), 3.0), 0.22, 0.2)
	return m.x


@sound("inspect.vicar", 2, -28, q=3)
def _(r, v):
	m = handled(r, 1.15)
	for i in range(5):                                                                                     # the watch, close to the ear
		m.add(pk(modal(0.05, (2700 if i % 2 else 2250) * np.array([1, 1.7, 2.6]), [1, 0.5, 0.3], [0.004, 0.003, 0.002])), 0.18 + 0.18 * i, 0.5)
	m.add(chink(r, 3300, 0.14), 0.18, 0.12)
	return m.x


@sound("inspect.briar", 2, -27, q=3)
def _(r, v):
	m = handled(r, 1.1)
	m.add(creak(r, 0.4, [(0, 18), (0.4, 34)], [250, 540, 910, 1500], 0.016), 0.1, 0.4)
	m.add(pk(pluck(r, (110.0, 98.0)[v - 1], 0.7, 0.55, 0.22, 0.32)), 0.40, 0.42)                              # a thumb on the string
	return m.x


@sound("inspect.cinder", 2, -27, q=3)
def _(r, v):
	d = 1.15
	m = handled(r, d)
	x = ratchet(r, 0.75, [(0, 9), (0.2, 21), (0.75, 7)], [860, 1640, 2700, 4100], 0.008, 0.02)               # the drum turns, slower and slower
	m.add(x * hump(len(x), 0, 0.12, 0.85, 0.5), 0.2, 0.55)
	for _i in range(6):
		m.add(burst(r, 0.03, r.uniform(0.001, 0.003), 1400, 8000, 0.0003), 0.3 + 0.7 * r.random(), r.uniform(0.05, 0.16))
	return space(m.x, "room", 0.06, 0.2)


@sound("inspect.rime", 2, -28, q=3)
def _(r, v):
	d = 1.2
	m = handled(r, d)
	m.add(pk(rustle(r, 0.8, hump(N(0.8), 0, 0.3, 0.8), 130, 3200, 11000, (0.0004, 0.0022), 0.02)), 0.15, 0.3)
	f = (1870, 2100)[v - 1]
	for i, k in enumerate((1.0, 1.335)):
		m.add(chink(r, f * k, 0.13), 0.28 + 0.27 * i, 0.32 - 0.1 * i)
	return space(m.x, "room", 0.1, 0.3)


# ---------------------------------------------------------------- the reload opens on the hands; the arm itself speaks when its parts move

GRIPS = {"rook": (0.42, 300, 0.5), "wisp": (0.30, 520, 0.25), "vicar": (0.40, 380, 0.35), "briar": (0.34, 460, 0.0), "cinder": (0.44, 260, 0.45), "rime": (0.32, 600, 0.2)}


def grip(r, d, f, weight):
	m = Mix(d + 0.1)
	m.add(cloth(r, d, hump(N(d), 0, d * 0.4, d), 220, 3400), 0, 0.5)
	m.add(pk(thump(f, f * 0.55, 0.09, 0.012, 0.018, 0.003)), d * 0.32, 0.35 + 0.4 * weight)                   # palm on the arm
	if weight > 0:
		m.add(metal_click(r, f * 3.2, 0.007, 0.4), d * 0.5, 0.25 * weight + 0.08)
	else:
		m.add(pk(rustle(r, 0.16, hump(N(0.16), 0, 0.06, 0.16), 700, 1500, 6500)), d * 0.4, 0.2)
	return m.x


for _key, (_d, _f, _w) in GRIPS.items():
	sound("reload." + _key, 2, -26, q=3)(lambda r, v, d=_d, f=_f, w=_w: grip(r, d, f, w))


# ================================================================ trails

def small_note(r, f, d=1.5, g=1.0):
	"""A thumb-piano tongue, felted: the trace says something."""
	return pk(modal(d, f * np.array([1, 2.005, 5.4, 8.9]), [1, 0.22, 0.10, 0.03], np.array([0.42, 0.26, 0.05, 0.02]) * d / 1.5)) * g


@sound("trace_read", 4, -24, q=3)
def _(r, v):
	"""Fingers over the earth, a leaf moved aside: as long as the hand stays down."""
	d = 0.8
	m = Mix(d)
	n = N(0.5)
	m.add(pk(noise(r, n, 180, 2600, -4) * hump(n, 0, 0.16, 0.5) * (1 + 0.6 * np.maximum(wander(r, n, 24), -1.4))), 0, 0.36)
	m.add(pk(rustle(r, 0.5, hump(n, 0, 0.18, 0.5), 420, 900, 5200, (0.0008, 0.004), 0.05)), 0, 0.34)          # grit
	m.add(pk(rustle(r, 0.3, hump(N(0.3), 0, 0.08, 0.3), 700, 1800, 8800, (0.001, 0.005), 0.1)), 0.34, 0.34)   # leaves
	return m.x


@sound("trace_note", 4, -25, q=3)
def _(r, v):
	"""The trace is understood: two felted tongues (D minor pentatonic, like the music)."""
	m = Mix(1.6)
	a, b = ((587.3, 880.0), (523.3, 698.5), (440.0, 698.5), (587.3, 784.0))[v - 1]
	m.add(small_note(r, a, 1.4), 0, 0.9)
	m.add(small_note(r, b, 1.4), 0.12, 0.7)
	return space(m.x, "valley", 0.14, 0.8)


@sound("pollen_rise", 3, -27, q=3)
def _(r, v):
	d = 2.3
	n = N(d)
	m = Mix(d)
	env = hump(n, 0, 0.8, d, 1.3)
	m.add(whoosh(r, d, [(0, 700), (0.8, r.uniform(1500, 1900)), (d, 2600)], env, 1.6), 0, 0.7)
	scale = np.array([1174.7, 1396.9, 1568.0, 1760.0, 2093.0, 2349.3, 2793.8, 3136.0])
	for i in range(16):
		t = 0.15 + 1.5 * (i + r.random()) / 16
		m.add(chink(r, scale[min(7, int(i * 8 / 16 + r.integers(0, 2)))], r.uniform(0.05, 0.12)), t, r.uniform(0.05, 0.15) * env[N(t)])
	return space(m.x, "valley", 0.2, 1.0)


@sound("ember_crack", 4, -24, q=3)
def _(r, v):
	"""A trunk that still burns inside."""
	d = 1.1
	n = N(d)
	m = Mix(d)
	t = 0.0
	for i in range((4, 3, 5, 4)[v - 1]):
		g = r.uniform(0.35, 1.0)
		f = r.uniform(520, 1500)
		m.add(pk(burst(r, 0.06, r.uniform(0.0015, 0.004), f, f * 7, 0.0003) + 0.6 * modal(0.06, f * np.array([1, 1.8, 2.9]), [1, 0.6, 0.3], [0.007, 0.004, 0.002])), t, g)
		t += r.uniform(0.04, 0.32)
	m.add(pk(noise(r, n, 90, 700, -4) * hump(n, 0, 0.3, d) * (1 + 0.6 * np.maximum(wander(r, n, 12), -1.4))), 0, 0.10)
	m.add(pk(noise(r, N(0.5), 2500, 9000, -2) * hump(N(0.5), 0, 0.05, 0.5, 1.8)), r.uniform(0, 0.2), 0.07)     # sap hisses
	return m.x


# ================================================================ hamlets

def tin(r, f=310, tau=0.05):
	"""Thin sheet: many weak partials, quickly damped by its own rust."""
	k = np.array([1, 1.37, 1.93, 2.55, 3.4, 4.6, 6.1, 8.0])
	return pk(modal(0.4, f * k * r.uniform(0.97, 1.03, 8), 1 / (1 + 0.28 * np.arange(8)), tau / (1 + 0.28 * np.arange(8))))


@sound("mailbox", 3, -22, q=3)
def _(r, v):
	d = 0.95
	m = Mix(d)
	m.add(metal_click(r, 950, 0.008, 0.5), 0, 0.35)
	c = r.uniform(0.92, 1.1)
	m.add(creak(r, 0.36, [(0, 75), (0.2, 150 * c), (0.36, 95)], np.array([830, 1480, 2350, 3900]) * c, 0.016, 0.16), 0.05, 0.34)   # small hinge
	m.add(tin(r, r.uniform(270, 320), 0.06), 0.42, 0.75)
	m.add(pk(thump(210, 120, 0.12, 0.015, 0.03)), 0.42, 0.35)
	m.add(tin(r, r.uniform(330, 400), 0.035), 0.51 + 0.02 * v, 0.22)
	return space(m.x, "street", 0.05, 0.4)


@sound("letter", 4, -26, q=3)
def _(r, v):
	m = Mix(0.7)
	m.add(paper(r, 0.42, hump(N(0.42), 0, 0.10, 0.42) + 0.6 * hump(N(0.42), 0.18, 0.27, 0.42)), 0, 0.85)
	return m.x


@sound("letter_in", 3, -25, q=3)
def _(r, v):
	d = 0.8
	m = Mix(d)
	m.add(paper(r, 0.26, hump(N(0.26), 0, 0.16, 0.26), 0.8), 0, 0.6)
	m.add(slide(r, 0.24, 900, 5200, 0.6, -3), 0.03, 0.3)
	m.add(pk(burst(r, 0.07, 0.008, 300, 3200, 0.0015, -3)), 0.33, 0.45)
	m.add(tin(r, r.uniform(280, 330), 0.035), 0.33, 0.35)
	return m.x


# ================================================================ camera, notebook, parcels, small lights

@sound("shutter", 2, -23, q=3)
def _(r, v):
	"""An old box camera: curtain, mirror, the film moves on."""
	d = 0.8
	m = Mix(d)
	m.add(metal_click(r, 1500, 0.007, 0.5), 0, 0.7)
	m.add(slide(r, 0.045, 1500, 8000, 0.5), 0.006, 0.3)
	m.add(pk(metal_click(r, 880, 0.010, 0.9) + 0.4 * thump(300, 150, 0.09, 0.01, 0.014)), 0.062, 0.95)
	x = ratchet(r, 0.42, [(0, 34), (0.2, 46), (0.42, 26)], [1650, 2900, 4500], 0.003, 0.02)
	m.add(x * hump(len(x), 0, 0.15, 0.46, 0.5), 0.23, 0.24)
	return space(m.x, "room", 0.06, 0.15)


@sound("page_turn", 4, -26, q=3)
def _(r, v):
	d = 0.75
	n = N(d)
	m = Mix(d)
	t = r.uniform(0.2, 0.28)
	m.add(paper(r, d - 0.1, hump(N(d - 0.1), 0, t, d - 0.12, 1.2), 0.7), 0, 0.7)
	m.add(whoosh(r, 0.4, [(0, 500), (0.2, 1500), (0.4, 600)], hump(N(0.4), 0, 0.2, 0.4), 1.2), t - 0.1, 0.35)
	m.add(pk(burst(r, 0.08, 0.012, 160, 1800, 0.002, -3)), t + 0.24, 0.32)                                   # it lies down
	return m.x


@sound("brush_wash", 3, -28, q=3)
def _(r, v):
	"""A wet brush on rough paper, two strokes, and water in the jar."""
	d = 1.3
	m = Mix(d)
	for t, g, l in ((0.0, 0.8, 0.42), (0.46, 0.6, 0.36)):
		e = hump(N(l), 0, l * 0.4, l)
		m.add(pk(noise(r, N(l), 1300, 7500, -3) * e * (1 + 0.5 * np.maximum(wander(r, N(l), 38), -1.5))), t, g)
	for i in range(3):
		m.add(pool_drop(r, r.uniform(900, 1900)), 0.9 + 0.09 * i + r.uniform(0, 0.04), 0.3)
	m.add(chink(r, r.uniform(2500, 2900), 0.06), 0.93, 0.16)
	return m.x


@sound("parcel_open", 2, -23, q=3)
def _(r, v):
	"""String undone, thick paper, a wooden lid."""
	d = 1.35
	m = Mix(d)
	m.add(creak(r, 0.2, [(0, 190), (0.2, 90)], [900, 1600, 2500], 0.004, 0.2), 0, 0.2)
	m.add(paper(r, 0.62, hump(N(0.62), 0, 0.14, 0.4) + 0.8 * hump(N(0.62), 0.25, 0.42, 0.62), 1.4), 0.16, 0.7)
	m.add(creak(r, 0.26, [(0, 38), (0.26, 70)], [340, 720, 1250, 2100], 0.014), 0.74, 0.4)
	m.add(debris(r, 0.3, 3, 0, 0.05, 320, 900, 0.8, wood=True), 0.98, 0.7)
	m.add(pk(thump(190, 100, 0.16, 0.015, 0.03)), 0.98, 0.5)
	return m.x


@sound("wisp_near", 3, -27, q=3)
def _(r, v):
	"""A light that wants to be followed: a breath with a voice in it, far too high to be one."""
	d = 1.9
	n = N(d)
	f = (659.3, 587.3, 784.0)[v - 1]
	pitch = curve([(0, f * 0.94), (0.35, f * 1.06), (0.9, f), (d, f * 1.12)], n, True) * (1 + 0.008 * np.sin(TAU * 5.2 * tt(n)))
	ph = np.cumsum(pitch) / SR * TAU
	env = hump(n, 0, 0.5, d, 1.3)
	x = (np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.06 * np.sin(3 * ph)) * env
	air = whoosh(r, d, [(0, 1300), (0.5, 2300), (d, 1700)], env, 3.0)
	m = Mix(d).add(pk(x), 0, 0.6).add(air, 0, 0.28)
	for _i in range(5):
		m.add(chink(r, f * r.choice([3, 4, 4.5, 6]), 0.08), 0.2 + 1.2 * r.random(), 0.05)
	return space(m.x, "valley", 0.25, 1.1)


@sound("star_fall", 2, -22, q=3)
def _(r, v):
	"""It crosses the whole sky: a long tearing silk, a trail of dust, and a dull touch very far away."""
	d = 2.6
	n = N(d)
	m = Mix(d)
	m.add(whoosh(r, d, [(0, 5200), (1.2, 2400), (1.9, 900), (d, 500)], hump(n, 0, 1.75, 2.1, 1.8), 2.4), 0, 0.8)
	scale = np.array([3520.0, 3136.0, 2793.8, 2349.3, 2093.0, 1760.0, 1396.9, 1174.7])
	for i in range(22):
		t = 0.25 + 1.6 * (i + r.random()) / 22
		m.add(chink(r, scale[min(7, i * 8 // 22)] * r.uniform(0.995, 1.005), r.uniform(0.06, 0.16)), t, r.uniform(0.04, 0.13))
	m.add(pk(thump(88, 42, 0.6, 0.05, 0.14, 0.006)), 1.9, 0.55)            # it lands 1.9 s after it lights up
	return space(m.x, "valley", 0.32, 1.7)
