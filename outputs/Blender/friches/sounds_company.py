"""Les Friches: Vepre, the owl who follows the hunter; the crab and the filings lizard; two great beasts that
collide; the chord of the walking hill; chestnuts on the embers. Read sounds.py first. All synthesised, but the
chord, played by the instruments of sounds_band.py."""
from sounds import *
from sounds import RECIPES, sound
from sounds_nature import nasal, slope, level
from sounds_places import hoot
from sounds_beasts import claw
from sounds_gestures import chink, small_note
from sounds_music import phrase


# ================================================================ Vepre

def hou(r, f, d, g=1.0, fall=0.90):
	"""One round syllable: it opens, holds, and sinks a little."""
	return g * hoot(r, [(0, f * 0.90), (d * 0.22, f * 1.01), (d * 0.65, f), (d, f * fall)], [(0, 0), (min(0.09, d * 0.3), 0.75), (d * 0.5, 1), (d * 0.8, 0.6), (d, 0)], 0.0, 0.12, 0.20, 0.06)


@sound("owl_hoot", 3, -21, q=4)
def _(r, v):
	"""She has found something. Low and soft, around D: it must carry without ever being an alarm."""
	m = Mix(2.6)
	f = 293.7
	for t, k, d, g in (
		((0.0, 1.0, 0.62, 0.9), (0.98, 1.0, 0.24, 0.6), (1.30, 0.943, 0.80, 1.0)),
		((0.0, 0.943, 0.30, 0.7), (0.46, 1.0, 0.95, 1.0)),
		((0.0, 1.0, 0.26, 0.65), (0.40, 1.0, 0.26, 0.75), (0.84, 1.122, 0.34, 0.9), (1.30, 0.943, 0.85, 1.0)),
	)[v - 1]:
		m.add(hou(r, f * k, d, g), t)
	return space(lp(m.x, 2600), "valley", 0.34, 2.0)


@sound("owl_trill", 3, -25, q=4)
def _(r, v):
	"""Pleased: a purr that runs along one soft note, with a small question at the end."""
	m = Mix(1.7)
	d = (0.72, 0.95, 0.60)[v - 1]
	f = (470, 440, 523)[v - 1]
	n = N(d)
	y = hoot(r, [(0, f * 0.88), (d * 0.35, f), (d * 0.8, f * 1.10), (d, f * 1.02)], [(0, 0), (0.08, 0.7), (d * 0.6, 1), (d, 0)], 0.0, 0.10, 0.16, 0.05)
	beat = np.cumsum(curve([(0, 13), (d * 0.5, 17), (d, 14)], n)) / SR
	m.add(y * (0.22 + 0.78 * (0.5 - 0.5 * np.cos(TAU * beat)) ** 1.3), 0, 0.9)
	if v != 3:
		e = 0.20
		m.add(hoot(r, [(0, f * 1.0), (e * 0.5, f * 1.22), (e, f * 1.34)], [(0, 0), (0.05, 0.8), (e * 0.7, 0.8), (e, 0)], 0.15, 0.12), d + 0.10, 0.55)
	else:
		m.add(y[:N(0.38)] * close(N(0.38), 0.4) * (0.22 + 0.78 * (0.5 - 0.5 * np.cos(TAU * beat[:N(0.38)])) ** 1.3), d + 0.09, 0.6)
	return space(lp(m.x, 4200), "room", 0.10, 0.3)


@sound("owl_screech", 2, -17, q=4)
def _(r, v):
	"""She throws herself at something forty times her size: torn silk, hoarse, very short."""
	d = (0.52, 0.66)[v - 1]
	n = N(d)
	f = (1180, 1040)[v - 1]
	a = [(0, 0), (0.03, 0.8), (d * 0.45, 1), (d * 0.8, 0.55), (d, 0)]
	m = Mix(d + 0.1)
	m.add(beast_voice(r, d, [(0, f * 0.8), (d * 0.3, f * 1.18), (d, f * 0.72)], a, 0.06, [(0, 0.4), (d * 0.3, 1), (d, 0.4)], 1.4, 1.5, 0.7, 2.4, (1.0,), 6500), 0, 0.75)
	tear = noise(r, n, 1500, 7000, -4) * (1 + 0.8 * np.maximum(wander(r, n, 95), -1.1))
	m.add(pk(morph(tear, lambda t, q: band_gain(t, q, [(0, 1900), (d * 0.3, 3300), (d, 2000)], 1.6), 840) * curve(a, n)), 0, 0.6)
	return space(lp(m.x, 6800, 1), "valley", 0.16, 1.1)


@sound("owl_wings", 3, -23, q=3)
def _(r, v):
	"""An owl's feathers are combed so as not to be heard: only the air that is pushed."""
	d = 0.75
	m = Mix(d)
	t = 0.02
	for i in range((2, 1, 2)[v - 1]):
		e = r.uniform(0.24, 0.30)
		m.add(whoosh(r, e, [(0, 150), (e * 0.4, 430), (e, 190)], hump(N(e), 0, e * 0.42, e, 1.3), 1.3, 60, 1900), t, (1.0, 0.7)[i])
		m.add(pk(rustle(r, e, hump(N(e), 0, e * 0.5, e), 260, 900, 3400, (0.001, 0.004), 0.05)), t, 0.07)
		t += r.uniform(0.27, 0.33)
	return lp(m.x, 2600)


@sound("owl_land", 3, -21, q=3)
def _(r, v):
	"""Eight claws close on bark or on leather, then the feathers settle."""
	d = 0.62
	m = Mix(d)
	t = 0.05
	soft = (0, 0, 1)[v - 1]                       # the third one is mostly glove
	for i in range((5, 6, 4)[v - 1]):
		f = r.uniform(900, 1700)
		m.add(pk(modal(0.04, f * np.array([1, 1.9, 3.1]), [1, 0.5, 0.25], [0.005, 0.003, 0.002]) + 0.3 * burst(r, 0.04, 0.0012, 1200, 6000)), t, r.uniform(0.25, 0.6) * (0.45 if soft else 1.0))
		t += r.uniform(0.008, 0.045)
	m.add(pk(thump(290, 170, 0.10, 0.012, 0.016, 0.004)), 0.05, 0.34)
	m.add(creak(r, 0.20, [(0, 80), (0.2, 42)], [420, 860, 1500], 0.006, 0.2), 0.10, 0.42 if soft else 0.18)
	m.add(whoosh(r, 0.34, [(0, 420), (0.12, 700), (0.34, 300)], hump(N(0.34), 0, 0.10, 0.34, 1.3), 1.2, 80, 3000), 0.16, 0.24)
	return space(m.x, "room", 0.05, 0.12)


@sound("owl_whistle", 2, -21, q=4)
def _(r, v):
	"""The hunter calls her: two notes between the teeth, D then A, or A then D."""
	low, high = 1174.7, 1760.0
	a, b = ((low, high), (high * 0.998, low))[v - 1]
	m = Mix(1.2)
	d = 0.19
	m.add(whistle(r, [(0, a * 0.90), (0.05, a), (d, a * 1.01)], [(0, 0), (0.035, 0.85), (d * 0.7, 0.8), (d, 0)], 0.055, 0.035, 0.006, 6), 0.0, 0.8)
	e = 0.46
	m.add(whistle(r, [(0, (a + b) * 0.5), (0.06, b * 1.01), (e * 0.7, b), (e, b * 0.955)], [(0, 0), (0.05, 0.9), (e * 0.6, 1), (e, 0)], 0.055, 0.035, 0.008, 5.5), d + 0.035, 1.0)
	lip = noise(r, N(0.10), 700, 4500, -3) * hump(N(0.10), 0, 0.03, 0.10)
	m.add(pk(lip), 0, 0.06)
	return space(lp(m.x, 5200), "valley", 0.13, 1.1)


@sound("owl_seed", 2, -23, q=4)
def _(r, v):
	"""A seed of light: four felted tongues going up, and a warm grain of glass around each."""
	m = Mix(2.4)
	notes = ((587.3, 698.5, 880.0, 1174.7), (440.0, 587.3, 698.5, 1046.5))[v - 1]
	t = 0.0
	for i, f in enumerate(notes):
		m.add(small_note(r, f, 1.6), t, (0.85, 0.75, 0.75, 0.9)[i])
		m.add(chink(r, f * 2.0, 0.16), t + 0.012, 0.10)
		t += (0.10, 0.10, 0.13)[min(i, 2)]
	n = N(1.4)
	m.add(whoosh(r, 1.4, [(0, 900), (0.5, 1700), (1.4, 1200)], hump(n, 0, 0.35, 1.4, 1.5), 2.2), 0, 0.05)
	return space(lp(m.x, 5600), "valley", 0.20, 1.2)


# ================================================================ two small creatures

@sound("critter_crab", 5, -20.5, q=4)
def _(r, v):
	"""Pinceur: shears that snap, and ten legs over the shingle."""
	d = 0.95
	m = Mix(d)
	t = 0.02
	for i in range((2, 3, 1, 2, 4)[v - 1]):
		m.add(pk(hp(claw(r, r.uniform(0.26, 0.36)), 750)), t, r.uniform(0.65, 1.0))
		t += r.uniform(0.09, 0.15) if i % 2 == 0 else r.uniform(0.17, 0.28)
	at = 0.0
	while at < d - 0.25:                          # legs: pebbles touched two or three at a time
		for _k in range(int(r.integers(1, 4))):
			f = r.uniform(1100, 3600)
			m.add(pk(modal(0.05, f * np.array([1, 1.7, 2.9]), [1, 0.6, 0.3], [0.005, 0.003, 0.002])), at + r.uniform(0, 0.02), r.uniform(0.10, 0.34))
		at += r.uniform(0.05, 0.10)
	return space(m.x, "street", 0.08, 0.5)


@sound("critter_spark", 5, -21.5, q=4)
def _(r, v):
	"""Gresillon: iron filings bristling, an insect made of static."""
	d = r.uniform(0.5, 0.8)
	n = N(d)
	hum = r.uniform(92, 118)
	swell = hump(n, 0, d * (0.3, 0.65, 0.45, 0.8, 0.2)[v - 1], d, 1.1)
	gate = np.maximum(np.sin(TAU * np.cumsum(hum * (1 + 0.05 * wander(r, n, 9))) / SR), 0) ** 3
	chop = np.clip(0.55 + 0.9 * wander(r, n, 26), 0, 1.6)      # it stutters
	x = pk(noise(r, n, 1700, 7800, -4) * gate * chop * swell)
	m = Mix(d + 0.15).add(x, 0, 0.75)
	m.add(pk(ring(gate * swell * chop * (0.4 + 0.6 * r.random(n)), [1450, 2380, 3750], [1, 0.6, 0.35], [0.004, 0.003, 0.002])), 0, 0.35)
	for _k in range(int(r.integers(4, 9))):       # and sparks
		t = d * r.beta(2, 2)
		f = r.uniform(1200, 3000)
		m.add(pk(burst(r, 0.04, r.uniform(0.0008, 0.002), f, f * 4, 0.0002) + 0.4 * modal(0.04, [f * 0.8, f * 1.9], [1, 0.5], [0.004, 0.002])), t, r.uniform(0.3, 0.85))
	return space(lp(m.x, 8500, 1), "street", 0.07, 0.4)


# ================================================================ two great beasts against each other

@sound("duel_clash", 3, -12.5, q=4)
def _(r, v):
	"""Tons of hide, horn and bark meeting: no ground in it (beast_slam has that), only bodies."""
	d = 1.3
	m = Mix(d)
	m.add(drive(thump(r.uniform(150, 175), r.uniform(58, 66), 0.7, 0.035, 0.09, 0.003), 2.4), 0, 0.75)
	m.add(burst(r, 0.25, 0.040, 180, 2200, 0.003, -3), 0.004, 1.0)                                          # hide
	f = (330, 262, 405)[v - 1]
	m.add(pk(modal(0.35, f * np.array([1, 1.62, 2.41, 3.7, 5.2]) * r.uniform(0.96, 1.04, 5), [1, 0.8, 0.6, 0.35, 0.2], [0.045, 0.032, 0.020, 0.011, 0.006])), 0.006, 0.95)      # horn, shell, trunk
	m.add(drive(thump(120, 55, 0.5, 0.04, 0.08, 0.004), 1.8), r.uniform(0.13, 0.19), 0.40)                    # the weight arrives after the head
	n = N(0.45)
	m.add(pk(slope(r, n, 180, 1700, -4, 2) * hump(n, 0, 0.12, 0.45, 1.4)), 0.12, 0.20)                       # breath knocked out
	m.add(debris(r, d, 9, 0.05, 0.7, 300, 1600, 0.3, wood=True), 0, 0.5)
	return report_wide(hp(m.x, 48), 0.18, 0.26, 1.4)


# ================================================================ odds and ends

@sound("chapter", 1, -20)
def _(r, v):
	"""The Berce-Colline is climbed: a short arrival. A station chime far off, then the chord sits down."""
	def go(s):
		s.on("g", "vibes_bow", 0, "D4", 3.2, 0.5, 1.0, -0.3, attack=0.5, release=1.6)
		for t, n, vel in ((0.0, "A4", .40), (0.42, "F4", .36), (0.84, "C5", .42)):
			s.on("p", "piano", t, n, 2.0, vel, 1.0, 0.15, release=1.2)
		s.chord("b", "cello", 1.3, "Bb2 F3", 1.9, 0.5, 1.0, attack=0.45, release=1.5)
		s.chord("b", "viola", 1.3, "D4 A4", 1.9, 0.42, 0.75, attack=0.55, release=1.5)
		for i, n in enumerate(("F3", "C4", "D4", "A4", "D5")):
			s.on("h", "harp", 1.3 + i * 0.11, n, 2.0, 0.46, 1.0, (i - 2) * 0.2, release=1.0)
		s.on("g", "glasses", 1.7, "D5", 1.7, 0.36, 0.8, 0.4, attack=0.7, release=1.5)
	return phrase(3.3, 1.0, go, {"g": ("hall", 0.5, 0.4), "p": ("hall", 0.4, 1.0), "b": ("hall", 0.32, 0.7), "h": ("hall", 0.3, 0.8)}, r)


@sound("marrons", 4, -25, q=3)
def _(r, v):
	"""A pan of chestnuts over embers: skins that give way, a shake of the pan now and then."""
	d = 2.6
	n = N(d)
	m = Mix(d)
	bed = pk(noise(r, n, 120, 900, -4) * (1 + 0.6 * np.maximum(wander(r, n, 11), -1.4)))
	m.add(bed * hump(n, 0, 0.7, d, 0.7), 0, 0.09)
	for _i in range(int(r.integers(12, 20))):
		f = r.uniform(900, 3400)
		m.add(burst(r, 0.03, r.uniform(0.0008, 0.0025), f, f * 4, 0.0003), r.uniform(0.05, d - 0.3), r.uniform(0.05, 0.22))
	for i in range((2, 3, 2, 4)[v - 1]):         # a skin bursts: dull, round, a little steam
		t = 0.15 + (d - 0.8) * (i + r.random()) / (2, 3, 2, 4)[v - 1]
		f = r.uniform(380, 640)
		m.add(pk(burst(r, 0.07, 0.006, 260, 2600, 0.0008, -3) + 0.8 * modal(0.07, [f, f * 1.7], [1, 0.4], [0.012, 0.007])), t, r.uniform(0.6, 1.0))
		m.add(pk(noise(r, N(0.28), 1800, 6500, -3) * hump(N(0.28), 0, 0.03, 0.28, 1.8)), t + 0.01, 0.10)
	if v % 2 == 0:                               # the pan is shaken
		for k in range(5):
			f = r.uniform(420, 900)
			m.add(pk(modal(0.09, f * np.array([1, 2.1, 3.6, 5.5]), [1, 0.7, 0.4, 0.2], [0.014, 0.010, 0.006, 0.003])), 1.35 + 0.075 * k + r.uniform(0, 0.03), r.uniform(0.15, 0.34))
	return m.x
