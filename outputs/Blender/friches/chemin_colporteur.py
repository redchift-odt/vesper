"""Ulysse, the pedlar owl.   python chemin_colporteur.py models <raw folder> [name ...]

A covered cart that stands somewhere else every day by a road of the great map: a patched canvas on hoops, a board that
folds down as a counter, chestnuts on a brazier, a lantern on a long pole, and a kite with two eyes that is seen from
one hill to the next. The donkey is a sheep (fauna.gd lends it) and nobody has told it.
Belongs to plus/colporteur.gd alone.

Axes: x along the cart (+x its shafts), z towards the road, where the customers stand; y = 0 is the ground.
"""
import math

import numpy as np

import village_kit as V
import village_people as O
from chemin_kit import Lieu, X, Z
from ruinlib import UP, rot, unit, vec
from village_kit import TAU, main
from village_rooms import cushion, dried_herbs, jars, rug

BED = 0.78                                       # floor of the cart
W, L = 0.68, 1.35                                # half width, half length
WOOD, PAINT, TRIM = V.UMBER, V.PETROL, V.SAFFRON
POLE = vec(-1.62, 0, -0.55)


def hoop(x, a, r=0.0):
    """Profile of the canvas at angle a (0 = the road side, pi = the far side)."""
    c, s = math.cos(a), math.sin(a)
    return vec(x, 1.30 + (0.98 + r) * (abs(s) ** 0.85), (W + 0.10 + r) * math.copysign(abs(c) ** 0.8, c))


def charrette(out):
    m = Lieu(5101)
    r = m.rng
    # Bed, painted sides, wheels, shafts at rest on a trestle.
    for k in range(9):
        m.cube((0, BED - 0.02, -W + (k + 0.5) * 2 * W / 9), (2 * L, 0.04, 2 * W / 9 - 0.008), V.OAK, WOOD, bevel=0.006, grain=0)
    for s in (-1, 1):
        m.beam((-L, BED - 0.09, s * 0.45), (L, BED - 0.09, s * 0.45), 0.09, 0.11, WOOD)
        m.beam((L - 0.1, BED - 0.09, s * 0.38), (L + 1.55, BED + 0.02, s * 0.33), 0.065, 0.075, WOOD, bow=0.02)
    m.beam((L + 1.10, 0, -0.30), (L + 1.10, BED - 0.02, 0.0), 0.05, 0.05, WOOD)
    m.beam((L + 1.10, 0, 0.30), (L + 1.10, BED - 0.02, 0.0), 0.05, 0.05, WOOD)
    m.beam((L + 1.10, BED - 0.03, -0.42), (L + 1.10, BED - 0.03, 0.42), 0.06, 0.06, WOOD)
    m.beam((-0.15, 0.60, -W - 0.20), (-0.15, 0.60, W + 0.20), 0.09, 0.09, V.IRON, V.METAL)
    for s in (-1, 1):
        m.wheel((-0.15, 0.60, s * (W + 0.13)), 0.60, Z, 12, V.MADDER, 0.07, 0.08, True, 0.2)
    for x in (-L + 0.05, L - 0.05):              # it does not roll away
        for s in (-1, 1):
            m.beam((x, 0, s * 0.5), (x, BED - 0.14, s * 0.5), 0.055, 0.055, WOOD)
    m.cube((0.52, 0.06, W + 0.13), (0.16, 0.12, 0.12), V.OAK, WOOD, bevel=0.02)
    # Far side and both ends: boards, painted, with a scalloped trim.
    for k in range(18):
        x = -L + (k + 0.5) * 2 * L / 18
        m.cube((x, BED + 0.24, -W), (2 * L / 18 - 0.004, 0.48, 0.03), V.LIME, PAINT, bevel=0.004, plain=True)
    for sx in (-1, 1):
        for k in range(9):
            z = -W + (k + 0.5) * 2 * W / 9
            m.cube((sx * L, BED + 0.20, z), (0.03, 0.40, 2 * W / 9 - 0.004), V.LIME, PAINT, bevel=0.004, plain=True)
        m.beam((sx * L, BED + 0.42, -W), (sx * L, BED + 0.42, W), 0.05, 0.05, TRIM, V.LIME, jitter=0)
    m.beam((-L, BED + 0.50, -W), (L, BED + 0.50, -W), 0.05, 0.05, TRIM, V.LIME, jitter=0)
    # Hoops and canvas: patched, lifted on the road side into an awning.
    xs = np.linspace(-L + 0.03, L - 0.03, 5)
    for x in xs:
        m.tube(np.stack([hoop(x, a) for a in np.linspace(0.0, math.pi, 17)]), 0.020, WOOD, V.OAK, 6)
        for s in (0, math.pi):
            m.beam((x, BED - 0.10, hoop(x, s)[2]), hoop(x, s), 0.045, 0.04, WOOD)
    fine = np.linspace(-L - 0.16, L + 0.16, 33)
    slack = lambda x: -0.030 * abs(math.sin((x + L) / (2 * L) * 4 * math.pi))
    angles = np.linspace(0.62, math.pi - 0.02, 21)
    tints = (V.CREAM, V.FLAX, V.CREAM, V.IVORY, V.CREAM, V.FLAX)
    cuts = [0, 6, 13, 17, 22, 28, 32]
    for i, (a, b) in enumerate(zip(cuts[:-1], cuts[1:])):
        P = np.array([[hoop(x, q, 0.026 + slack(x) * math.sin(q)) for q in angles] for x in fine[a:b + 1]])
        m.sheet(P[::-1], V.LINEN, tints[i], 0.02)
        s = P[0] + unit((P[0] - vec(P[0][0][0], 1.30, 0)) * [0, 1, 1]) * 0.004
        for k in range(0, len(s) - 1):           # seams, sewn by hand
            m.tube([s[k] * 0.75 + s[k + 1] * 0.25, s[k] * 0.35 + s[k + 1] * 0.65], 0.0035, V.UMBER, V.LINEN, 3)
    for x, q, w, h, tint, layer in ((-0.80, 1.05, 0.34, 0.30, V.MADDER, V.FELT), (0.20, 1.30, 0.26, 0.34, V.SAFFRON, V.TWEED), (0.88, 0.95, 0.30, 0.24, V.AZURE, V.FELT), (-0.25, 0.80, 0.22, 0.20, V.FIR, V.TWEED), (0.55, 2.0, 0.36, 0.3, V.ROSE, V.FELT)):
        P = np.array([[hoop(x + (u - 0.5) * w, q + (v - 0.5) * h / 0.95, 0.034 + slack(x + (u - 0.5) * w) * math.sin(q)) for v in np.linspace(0, 1, 4)] for u in np.linspace(0, 1, 4)])
        m.sheet(P[::-1], layer, tint, 0.02)
        edge = [P[0, 0], P[-1, 0], P[-1, -1], P[0, -1], P[0, 0]]
        for a, b in zip(edge[:-1], edge[1:]):
            for k in np.arange(0.06, 0.95, 0.16):
                d = unit(np.cross(b - a, vec(0, 1, 1))) * 0.012
                p = a + (b - a) * k
                m.tube([p - d, p + d + UP * 0.002], 0.0026, V.IVORY, V.LINEN, 3)
    top = [hoop(x, 0.62, 0.02) for x in (-L - 0.16, L + 0.16)]
    n = 10
    for i in range(n):                           # the awning, striped, scalloped
        a, b = top[0] + (top[1] - top[0]) * i / n, top[0] + (top[1] - top[0]) * (i + 1) / n
        f = lambda u, v: a + (b - a) * u + vec(0, 0.02 * math.sin(v * math.pi) - 0.10 * v, 0.95 * v)
        P = np.array([[f(u, v) for v in np.linspace(0, 1, 5)] for u in np.linspace(0, 1, 3)])
        tint = V.MADDER if i % 2 else V.CREAM
        m.sheet(P, V.LINEN, tint, np.linspace(0, 0.25, 5)[None] * np.ones((3, 1)))
        S = np.array([[f(u, 1) - UP * v * (0.08 + 0.08 * math.sin(u * math.pi)) for v in (0, 1)] for u in np.linspace(0, 1, 5)])
        m.sheet(S, V.LINEN, tint, np.array([0.25, 0.7])[None] * np.ones((5, 1)))
    for q in top:
        e = q + vec(0, -0.10, 0.94)
        m.tube([(q[0], BED + 0.05, W + 0.02), e], 0.017, WOOD, V.OAK, 6)
    m.tube([top[0] + vec(0, -0.10, 0.94), top[1] + vec(0, -0.10, 0.94)], 0.015, WOOD, V.OAK, 6)
    # The board that folds down, on two chains; a cloth, the scales, a bell.
    y = BED + 0.16
    m.cube((-0.05, y, W + 0.27), (2.20, 0.035, 0.52), V.OAK, V.HONEY, bevel=0.010, grain=0)
    for x in (-1.10, 1.0):
        a, b = vec(x, y + 0.02, W + 0.48), vec(x, y + 0.62, W + 0.06)
        for k in range(13):
            m.tube([a + (b - a) * (k + 0.1) / 13, a + (b - a) * (k + 0.95) / 13], 0.007, V.BRASS, sides=4)
    k = np.linspace(-1.12, -0.18, 9)
    m.sheet(np.array([[(x, y + 0.022 - max(0, v - 0.75) * 0.95, W + 0.03 + 0.51 * min(v, 0.75) / 0.75 + 0.012 * math.sin(x * 21) * max(0, v - 0.75) * 4) for v in np.linspace(0, 1, 7)] for x in k])[::-1], V.KILIM, V.RAW, np.array([0, 0, 0, 0, 0, 0.10, 0.25])[None] * np.ones((9, 1)))
    # Goods. Jars, folded cloth, bottles, a crate of bulbs, pears; nothing that would not fit under a wing.
    jars(m, -1.05, -0.35, y + 0.024, W + 0.20, 0.20, (V.HONEY, V.CELADON, V.MADDER, V.AZURE))
    for i, tint in enumerate((V.MADDER, V.PETROL, V.OCHRE, V.PLUM)):
        m.cube((0.06, y + 0.045 + i * 0.045, W + 0.20), (0.34 - i * 0.02, 0.042, 0.25), (V.FELT, V.TWEED)[i % 2], tint, x=unit(vec(1, 0, 0.12 * math.sin(i * 2))), bevel=0.016, grain=0)
    for i in range(6):
        p = vec(0.34 + 0.085 * (i % 3), y + 0.02, W + 0.14 + 0.13 * (i // 3))
        s = 0.8 + 0.3 * r.random()
        m.turned(p, [(0.026, 0), (0.030, 0.01), (0.030, 0.10 * s), (0.012, 0.135 * s), (0.011, 0.17 * s), (0.015, 0.175 * s), (0.001, 0.178 * s)], (V.AZURE, V.VERDIGRIS, V.SAFFRON, V.CELADON, V.COPPER, V.AZURE)[i], V.METAL, 10)
        m.turned(p + UP * 0.172 * s, [(0.010, 0), (0.009, 0.022), (0.001, 0.024)], V.HONEY, V.OAK, 7)
    c = vec(0.80, y + 0.02, W + 0.27)             # scales
    m.turned(c, [(0.075, 0), (0.075, 0.015), (0.02, 0.03), (0.010, 0.05), (0.010, 0.30), (0.018, 0.31), (0.001, 0.33)], V.BRASS, V.METAL, 12)
    m.tube([c + vec(-0.17, 0.275, 0), c + vec(0, 0.295, 0), c + vec(0.17, 0.285, 0)], 0.006, V.BRASS, sides=5)
    for s, h in ((-1, 0.10), (1, 0.115)):
        q = c + vec(s * 0.17, h, 0)
        for a in range(3):
            e = vec(math.cos(a * TAU / 3) * 0.062, 0.01, math.sin(a * TAU / 3) * 0.062)
            m.tube([q + e, c + vec(s * 0.17, 0.28, 0)], 0.0016, V.BRASS, sides=3)
        m.turned(q, [(0.001, -0.018), (0.045, -0.010), (0.066, 0.010), (0.062, 0.010), (0.001, -0.012)], V.BRASS, V.METAL, 14)
    # Inside the cart: two shelves full, drawers, a lute that is not for sale.
    m.cube((0, BED + 0.28, -W + 0.21), (2.5, 0.03, 0.34), V.OAK, V.HONEY, bevel=0.008, grain=0)
    m.cube((0, BED + 0.72, -W + 0.17), (2.4, 0.03, 0.26), V.OAK, V.HONEY, bevel=0.008, grain=0)
    for i in range(12):
        x = -1.12 + i * 0.204
        m.cube((x, BED + 0.13, -W + 0.37), (0.188, 0.23, 0.02), V.OAK, (V.HONEY, V.UMBER)[i % 2], bevel=0.008, grain=0)
        m.turned((x, BED + 0.13, -W + 0.381), [(0.011, 0), (0.017, 0.012), (0.001, 0.024)], V.BRASS, V.METAL, 8, axis=Z)
    jars(m, -1.15, 0.20, BED + 0.295, -W + 0.20, 0.36, (V.CLAY, V.CELADON, V.IVORY, V.HONEY, V.PETROL))
    jars(m, -0.30, 1.05, BED + 0.735, -W + 0.17, 0.22, (V.MADDER, V.IVORY, V.VERDIGRIS, V.SAFFRON))
    for i in range(9):                           # rolls of cloth standing in a corner
        x = 0.34 + (i % 5) * 0.115
        m.turned((x, BED + 0.295, -W + 0.12 + 0.11 * (i // 5)), [(0.048, 0), (0.050, 0.28 + 0.08 * ((i * 3) % 4) / 3), (0.001, 0.285 + 0.08 * ((i * 3) % 4) / 3)], (V.PLUM, V.SAFFRON, V.FIR, V.ROSE, V.AZURE, V.CREAM, V.MADDER)[i % 7], (V.FELT, V.TWEED)[i % 2], 10)
    for i, x in enumerate(np.linspace(-1.05, -0.45, 5)):         # a row of books on the high shelf
        m.cube((x, BED + 0.735 + 0.11, -W + 0.15), (0.05 + 0.02 * (i % 2), 0.22 - 0.02 * (i % 3), 0.16), V.LEATHER, (V.MADDER, V.FIR, V.INDIGO, V.HONEY, V.PLUM)[i], bevel=0.006)
    # Hung from the hoops: pans, bunches, wooden spoons, a wind chime.
    m.tube([(-L + 0.05, 1.98, 0.42), (L - 0.05, 1.98, 0.42)], 0.012, WOOD, V.OAK, 5)
    for x, s in ((-1.15, 0.12), (-0.88, 0.095), (0.62, 0.075)):
        m.tube([(x, 1.98, 0.42), (x, 1.82, 0.42)], 0.005, V.IRON, sides=4)
        m.turned((x, 1.80 - s, 0.41), [(s * 0.9, 0), (s, 0.01), (s, 0.045), (s * 0.94, 0.045), (s * 0.9, 0.012), (0.001, 0.010)], V.COPPER, V.METAL, 16, axis=Z)
    dried_herbs(m, -0.62, 0.45, 1.98, 0.42, 6)
    for i in range(5):
        x = 0.86 + i * 0.045
        m.tube([(x, 1.97, 0.42), (x, 1.73 + 0.03 * (i % 2), 0.42)], 0.005, V.HONEY, V.OAK, 5)
        m.turned((x, 1.68 + 0.03 * (i % 2), 0.42), [(0.001, 0), (0.017, 0.012), (0.019, 0.035), (0.001, 0.058)], V.HONEY, V.OAK, 7, squash=0.5)
    # Roof rack of the lazy: a rolled rug, a basket and a chair tied on the back.
    m.turned((-L - 0.05, 2.33, 0.0), [(0.001, 0), (0.085, 0.002), (0.088, 2.0), (0.001, 2.002)], V.RAW, V.KILIM, 14, axis=X)
    for x in (-0.9, 0.35):
        m.tube(np.stack([(x + 0 * q, 2.33 + 0.094 * math.sin(q), 0.094 * math.cos(q)) for q in np.linspace(0, TAU, 13)]), 0.008, V.FLAX, V.LINEN, 4)
    # Long pole, its lantern, a line of paper lanterns down to the shafts, the reel of the kite.
    top_ = POLE + UP * 4.15
    m.log(POLE, top_, 0.045, V.OAK, WOOD, 8, 0.012, True)
    m.turned(top_, [(0.05, 0), (0.06, 0.03), (0.03, 0.08), (0.001, 0.12)], V.BRASS, V.METAL, 10)
    m.tube([POLE + UP * 3.75, POLE + vec(0.10, 3.98, 0.26), POLE + vec(0.12, 3.98, 0.46)], 0.016, V.IRON, sides=6)
    m.part("lanterne", POLE + vec(0.12, 3.97, 0.45), 0.4, 0, 1.25)
    m.grow("lanterne", POLE + vec(0.12, 3.66, 0.45))
    m.lamp(POLE + vec(0.12, 3.5, 0.45), 1.0)
    end = vec(L + 1.45, 1.02, 0.33)
    P = np.stack([(top_ - UP * 0.25) * (1 - u) + (vec(L + 0.12, 2.52, 0.55)) * u - UP * 0.38 * 4 * u * (1 - u) for u in np.linspace(0, 1, 17)])
    m.tube(P, 0.006, V.FLAX, V.LINEN, 4)
    for i, u in enumerate((0.22, 0.40, 0.58, 0.76, 0.93)):
        q = (top_ - UP * 0.25) * (1 - u) + vec(L + 0.12, 2.52, 0.55) * u - UP * 0.38 * 4 * u * (1 - u)
        m.part("lampion", q, i, 0, 0.72)
    for k in range(3):                           # streamers at the masthead
        a = 0.5 + k * 0.35
        d = vec(math.cos(a), 0, -math.sin(a))
        Q = np.array([[top_ - UP * (0.03 + 0.11 * k) + d * u * 1.15 - UP * (v - 0.5) * 0.12 * (1 - 0.7 * u) - UP * 0.25 * u * u for v in (0, 0.5, 1)] for u in np.linspace(0, 1, 11)])
        m.sheet(Q, V.LINEN, (V.MADDER, V.SAFFRON, V.PETROL)[k], np.linspace(0, 1.6, 11)[:, None] * np.ones((1, 3)))
    m.turned((-L - 0.10, 1.04, -0.40), [(0.075, 0), (0.075, 0.012), (0.030, 0.016), (0.030, 0.10), (0.075, 0.104), (0.075, 0.116), (0.001, 0.118)], V.HONEY, V.OAK, 14, axis=Z)
    m.grow("bobine", (-L - 0.10, 1.04, -0.34))
    # Brazier of the chestnuts, its pierced pan, a stool, paper cones.
    c = vec(1.95, 0, 1.15)
    for k in range(3):
        a = k * TAU / 3 + 0.4
        m.tube([c + vec(0.27 * math.cos(a), 0, 0.27 * math.sin(a)), c + vec(0.17 * math.cos(a), 0.46, 0.17 * math.sin(a))], 0.016, V.IRON, sides=6)
    m.turned(c + UP * 0.40, [(0.001, 0), (0.17, 0.01), (0.235, 0.09), (0.25, 0.20), (0.235, 0.20), (0.21, 0.12), (0.001, 0.11)], V.IRON, V.METAL, 20)
    for i in range(26):
        a, q = r.uniform(0, TAU), 0.18 * math.sqrt(r.random())
        m.cube(c + vec(q * math.cos(a), 0.535 + 0.02 * r.random(), q * math.sin(a)), (0.05, 0.035, 0.045), V.RUBBLE, V.SOOT, x=unit(r.normal(0, 1, 3)), bevel=0.012)
    m.turned(c + UP * 0.625, [(0.001, 0.004), (0.20, 0.004), (0.245, 0.03), (0.25, 0.03), (0.205, -0.002), (0.001, -0.002)], V.SOOT, V.METAL, 20)
    m.tube([c + vec(0.24, 0.65, 0.02), c + vec(0.72, 0.72, 0.10)], 0.012, WOOD, V.OAK, 6)
    for i in range(30):
        a, q = i * 2.4, 0.19 * math.sqrt((i + 0.5) / 30)
        m.turned(c + vec(q * math.cos(a), 0.632, q * math.sin(a)), [(0.001, 0), (0.020, 0.006), (0.022, 0.016), (0.012, 0.026), (0.001, 0.032)], (V.RUST, V.MADDER, V.UMBER)[i % 3], V.LEATHER, 8)
    m.collide_box(c + UP * 0.33, X, UP, Z, vec(0.22, 0.33, 0.22))
    m.grow("braises", c + UP * 0.56)
    m.grow("fumee", c + UP * 0.9)
    m.grow("marrons", c + UP * 0.62)
    # Around: a rug on the grass, two crates, a basket of apples, a sack, the slate of the day.
    m.prop("caisse_a", (-2.15, 0, 0.55), 0.3, 0.95, solid=0.9)
    m.prop("panier", (-2.10, 0.40, 0.55), 0.8, 0.85)
    m.prop("caisse_b", (1.35, 0, -1.10), -0.2, 0.9, solid=0.9)
    m.prop("tonneau", (0.45, 0, -1.25), 0.4, 0.85, solid=0.85)
    m.turned((1.32, 0, 1.55), [(0.17, 0), (0.18, 0.33), (0.15, 0.345), (0.001, 0.35)], V.HONEY, V.OAK, 14)
    m.collide_box(vec(1.32, 0.17, 1.55), X, UP, Z, vec(0.13, 0.17, 0.13))
    m.part("pot_a", (-1.35, 0, 2.55), 0.2, 0, 0.7)
    q = vec(-1.72, 0, 1.75)                      # folding slate
    with m.at(q, 0.35):
        for s in (-1, 1):
            t = rot(X, -s * 0.20)
            for x in (-0.24, 0.24):
                a, b = vec(x, 0, s * 0.17), vec(x, 0.86, 0)
                m.beam(a, b, 0.035, 0.03, WOOD, up=Z)
        n = unit(vec(0, 0.17, 0.86))
        m.cube(vec(0, 0.50, 0.075), (0.46, 0.62, 0.012), V.SLATE, V.INK, y=unit(vec(0, 0.86, -0.17)), bevel=0.004)
        m.grow("ardoise", vec(0, 0.50, 0.075) + n * 0.012, yaw=0.0)
    # Collision of the cart itself.
    m.collide_box(vec(0, 1.25, -0.02), X, UP, Z, vec(L, 1.25, W + 0.10))
    m.collide_box(vec(-0.05, y - 0.02, W + 0.27), X, UP, Z, vec(1.10, 0.04, 0.26))
    m.collide_box(vec(L + 0.8, 0.7, 0), X, UP, Z, vec(0.8, 0.12, 0.40))
    # Where everyone stands.
    m.grow("ulysse", (-1.55, 0, 1.05), yaw=0.35)
    m.grow("client", (-0.20, 1.05, W + 0.55), yaw=0.0)
    m.grow("baudet", (2.95, 0, -0.95), yaw=2.15)
    m.grow("piquet", (3.35, 0, -0.10))
    m.grow("depart", (0, 0, 3.2))
    m.log((3.35, -0.1, -0.10), (3.35, 0.72, -0.10), 0.035, V.OAK, WOOD, 7, 0.01, True)
    m.finish(out, "charrette_u", 40, True)


def cerf(out):
    """The kite: a moth-owl two metres and a half across, cloth on canes. Origin at the bridle, back to the wind (+z)."""
    m = Lieu(5102)
    span, up, low = 1.35, 0.75, -1.35
    rim = lambda a: vec(span * math.sin(a), (up if math.cos(a) > 0 else -low) * math.cos(a) * (1 - 0.12 * abs(math.sin(2 * a))), 0)
    bow = lambda p: p - Z * 0.16 * (p[0] / span) ** 2
    A = np.linspace(0, TAU, 49)
    rings = (0.0, 0.34, 0.62, 0.84, 1.0)
    for i in range(4):
        for h in range(12):
            q = A[h * 4:h * 4 + 5]
            P = np.array([[bow(rim(a) * (rings[i] + (rings[i + 1] - rings[i]) * v)) for v in (0, 0.5, 1)] for a in q])
            t = (V.CREAM, V.SAFFRON, V.MADDER, V.PETROL)[i] if h % 2 or i % 2 else (V.CREAM, V.ORANGE, V.MADDER, V.PETROL)[i]
            m.sheet(P, V.LINEN, t, 0.05 + 0.04 * i)
    for s in (-1, 1):                            # its two eyes, seen from below as well
        e = vec(s * 0.36, 0.17, 0)
        for rr, tint, o in ((0.23, V.IVORY, 0.012), (0.15, V.SAFFRON, 0.020), (0.085, V.INK, 0.028)):
            for d in (-1, 1):
                P = np.array([[bow(e + vec(math.cos(a), math.sin(a), 0) * rr * v) + Z * o * d for v in (0.02, 1)] for a in np.linspace(0, TAU, 17)])
                m.sheet(P[::d], V.LINEN, tint, 0.05)
    P = [bow(rim(a)) for a in A]
    m.tube(np.stack(P), 0.012, V.HONEY, V.OAK, 5)
    m.tube([(0, low, -0.0), (0, up, -0.0)], 0.014, V.HONEY, V.OAK, 5)
    m.tube(np.stack([bow(vec(x, 0.17, -0.02)) for x in np.linspace(-span, span, 9)]), 0.012, V.HONEY, V.OAK, 5)
    for s in (-1, 1):                            # ears
        Q = np.array([[bow(vec(s * (0.42 + 0.30 * u), 0.62 - 0.10 * u, 0) + vec(s * 0.10, 0.42, 0) * v * (1 - abs(2 * u - 1) * 0.9)) for v in (0, 0.5, 1)] for u in np.linspace(0, 1, 5)])
        m.sheet(Q, V.LINEN, V.MADDER, 0.12)
        for k in range(5):                       # fringe of the wings
            a = math.pi * 0.5 + s * 0 + (0.18 + 0.17 * k)
            p = bow(rim(a if s > 0 else -a))
            R = np.array([[p + vec(s * 0.02 + 0.06 * (u - 0.5), -0.36 * v, -0.10 * v) for v in np.linspace(0, 1, 4)] for u in (0, 1)])
            m.sheet(R, V.LINEN, (V.SAFFRON, V.CREAM)[k % 2], np.linspace(0.05, 0.9, 4)[None] * np.ones((2, 1)))
    tail = np.stack([vec(0.22 * math.sin(k * 0.55), low - 0.02 - k * 0.24, -0.14 * k ** 0.9) for k in range(17)])
    m.tube(tail, 0.008, V.FLAX, V.LINEN, 4)
    for k in range(1, 17):                       # bows on the tail
        for s in (-1, 1):
            p = tail[k]
            Q = np.array([[p + vec(s * 0.17 * u, 0.055 * u * (2 * v - 1), 0.02 * u) for v in (0, 1)] for u in (0, 0.6, 1)])
            m.sheet(Q, V.LINEN, (V.MADDER, V.SAFFRON, V.PETROL, V.CREAM)[k % 4], np.array([0.1, 0.4, 0.7])[:, None] * np.ones((1, 2)))
    m.tube([(0, 0.35, 0.02), (0, 0.0, 0.42), (0, -0.45, 0.02)], 0.004, V.FLAX, V.LINEN, 4)
    m.finish(out, "cerf", 10, False)


def hat_feutre(m, q, c, R):
    """Wide felt hat that has seen every road: a feather, three keys, a sprig that took root."""
    o = c + vec(0, R[1] * 0.80, -0.005)
    a = np.linspace(0, TAU, 37)
    P = np.array([[o + vec(math.sin(t) * (0.105 + (0.215 + 0.018 * math.sin(3 * t + 1)) * v), 0.010 + 0.030 * v * v * math.cos(2 * t) - 0.020 * v, math.cos(t) * (0.100 + (0.215 + 0.015 * math.cos(2 * t)) * v)) for v in np.linspace(0, 1, 6)] for t in a])
    m.sheet(P, V.FELT, V.UMBER, 0.0)
    m.tube(P[:, -1], 0.005, V.HONEY, V.LEATHER, 5)
    m.turned(o, [(0.150, -0.030), (0.152, 0.02), (0.145, 0.09), (0.125, 0.145), (0.075, 0.165), (0.001, 0.150)], V.UMBER, V.FELT, 22)
    m.turned(o, [(0.154, 0.006), (0.158, 0.010), (0.156, 0.042), (0.151, 0.045)], V.MADDER, V.TWEED, 22)
    p = o + vec(0.135, 0.03, 0.055)
    O.feathers(m, p, vec(0.7, 0.2, 0.7), vec(0.25, 1, -0.55), 0.30, 0.055, V.VERDIGRIS, V.OAK, "cloth", move=0.1)
    O.feathers(m, p + vec(-0.012, 0, 0.012), vec(0.6, 0.2, 0.8), vec(0.05, 1, -0.45), 0.20, 0.045, V.SAFFRON, V.OAK, "cloth", move=0.1)
    for k in range(3):
        q_ = o + vec(-0.09 + 0.035 * k, 0.008, 0.135 + 0.006 * k)
        m.tube([q_, q_ - UP * 0.050 + X * 0.004 * k], 0.0035, (V.BRASS, V.COPPER, V.IRON)[k], sides=5)
        m.turned(q_ - vec(0, 0.052, 0.002), [(0.011, 0), (0.012, 0.004), (0.006, 0.005)], (V.BRASS, V.COPPER, V.IRON)[k], V.METAL, 8, axis=Z)
    r = m.rng
    e = o + vec(-0.10, 0.045, -0.06)
    m.leaves(e + r.normal(0, 0.022, (14, 3)), r.normal(0, 1, (14, 3)) + UP, V.LEAFY, 0.034, 0.1)
    m.flowers(e + UP * 0.02 + r.normal(0, 0.02, (3, 3)), r.normal(0, 0.4, (3, 3)) + UP, V.CHALK, 0.020, 5, 0.1)


def dos(out):
    """What he carries on his back even when he stands still: a bundle, rolled maps, a kettle, a small lantern."""
    m = Lieu(5103)
    m.cube((0, 0.22, -0.34), (0.34, 0.40, 0.20), V.LEATHER, V.HONEY, bevel=0.04, grain=2)
    m.cube((0, 0.36, -0.35), (0.35, 0.16, 0.22), V.LEATHER, V.UMBER, bevel=0.045, grain=0)
    for x in (-0.10, 0.10):
        m.cube((x, 0.24, -0.445), (0.030, 0.34, 0.012), V.LEATHER, V.UMBER, bevel=0.004)
        m.turned((x, 0.22, -0.452), [(0.018, 0), (0.017, 0.006), (0.001, 0.007)], V.BRASS, V.METAL, 8, axis=-Z)
    m.turned((-0.24, 0.49, -0.34), [(0.001, 0), (0.070, 0.004), (0.072, 0.48), (0.001, 0.484)], V.MADDER, V.TWEED, 14, axis=X)
    for i, (x, t) in enumerate(((-0.13, 0.05), (-0.07, -0.06), (0.12, 0.10))):
        m.turned((x, 0.30, -0.25 - 0.02 * i), [(0.024, 0), (0.024, 0.42 + 0.05 * i), (0.001, 0.421 + 0.05 * i)], V.CREAM, V.PAPER, 9, axis=unit(vec(t, 1, -0.06)))
    m.turned((0.215, 0.10, -0.30), [(0.035, 0), (0.050, 0.02), (0.047, 0.06), (0.020, 0.08), (0.001, 0.09)], V.COPPER, V.METAL, 12)
    m.tube([(0.215, 0.19, -0.30), (0.19, 0.24, -0.31)], 0.004, V.IRON, sides=4)
    for s in (-1, 1):
        m.tube([(s * 0.13, 0.41, -0.25), (s * 0.165, 0.49, -0.05), (s * 0.165, 0.40, 0.14), (s * 0.185, 0.18, 0.12), (s * 0.17, 0.08, -0.22)], 0.011, V.UMBER, V.LEATHER, 5)
    m.finish(out, "ulysse_dos", 20, False)


def bat(out):
    """Pack saddle, bell collar and straw hat of Baudet, who is a sheep. Axes of the animal: its head is at -z."""
    m = Lieu(5104)
    r = m.rng
    k = np.linspace(-1.95, 1.95, 15)              # blanket over the back
    m.sheet(np.array([[(0.265 * math.sin(a) * (1.0 + 0.04 * math.sin(z * 30)), 0.62 + 0.285 * math.cos(a), 0.05 + z) for z in np.linspace(-0.23, 0.23, 5)] for a in k]), V.KILIM, V.RAW, 0.0)
    for s in (-1, 1):
        for z in (-0.06, 0.16):                  # wooden saddle tree
            m.tube([(0, 0.965, z), (s * 0.13, 0.915, z), (s * 0.245, 0.77, z)], 0.017, V.HONEY, V.OAK, 6)
        m.tube([(s * 0.17, 0.89, -0.10), (s * 0.17, 0.89, 0.20)], 0.013, V.HONEY, V.OAK, 6)
        c = vec(s * 0.36, 0.53, 0.05)            # pannier, woven
        prof = [(0.09, 0), (0.115, 0.03), (0.130, 0.14), (0.142, 0.25), (0.150, 0.255), (0.134, 0.25), (0.118, 0.12), (0.001, 0.10)]
        m.turned(c, prof, V.OCHRE, V.TWEED, 16)
        for y, q in ((0.03, 0.119), (0.14, 0.134), (0.25, 0.150)):
            t = np.linspace(0, TAU, 25)
            m.tube(np.stack([c[0] + q * np.cos(t), c[1] + y + 0.004 * np.sin(12 * t), c[2] + q * np.sin(t)], 1), 0.009, V.HONEY, V.LINEN, 5)
        m.tube([c + vec(-s * 0.13, 0.25, 0.0), (s * 0.17, 0.90, 0.05)], 0.007, V.UMBER, V.LEATHER, 4)
    for i in range(7):                            # leeks and rolls on one side, a cushion of wool on the other
        a = i * TAU / 7
        p = vec(0.36 + 0.07 * math.cos(a), 0.70, 0.05 + 0.07 * math.sin(a))
        m.tube([p, p + vec(0.05 * math.cos(a), 0.26 + 0.03 * (i % 3), 0.06 * math.sin(a))], 0.015, V.IVORY if i % 2 else V.CREAM, V.PAPER, 7)
    cushion(m, (-0.36, 0.80, 0.05), (0.22, 0.13, 0.22), V.FELT, V.MADDER, "wall")
    t = np.linspace(0, TAU, 25)                  # collar and bell
    ring = np.stack([0.150 * np.sin(t), 0.715 + 0.150 * np.cos(t), -0.445 - 0.055 * np.cos(t)], 1)
    m.tube(ring, 0.016, V.MADDER, V.LEATHER, 7)
    for i in range(1, 24, 3):
        m.turned(ring[i] * [1.06, 1, 1], [(0.012, 0), (0.010, 0.006), (0.001, 0.007)], V.BRASS, V.METAL, 7, axis=unit(ring[i] - vec(0, 0.715, -0.445)))
    m.turned((0, 0.490, -0.395), [(0.050, 0), (0.047, 0.01), (0.034, 0.05), (0.020, 0.068), (0.001, 0.072)], V.BRASS, V.METAL, 14)
    o = vec(0, 1.005, -0.655)                    # hat, a little to one side
    with m.at(o, 0.2, rot(Z, 0.10) @ rot(X, -0.10)):
        a = np.linspace(0, TAU, 25)
        m.sheet(np.array([[(math.sin(q) * (0.075 + 0.10 * v), -0.012 * v + 0.010 * v * math.cos(2 * q), math.cos(q) * (0.070 + 0.095 * v)) for v in np.linspace(0, 1, 4)] for q in a]), V.LINEN, V.SAFFRON, 0.0)
        m.turned((0, 0, 0), [(0.082, -0.01), (0.080, 0.03), (0.066, 0.075), (0.001, 0.088)], V.SAFFRON, V.LINEN, 16)
        m.turned((0, 0, 0), [(0.085, 0.002), (0.086, 0.018), (0.082, 0.020)], V.PETROL, V.FELT, 16)
        p = vec(0.075, 0.022, 0.035)
        m.flowers(np.stack([p, p + vec(-0.018, 0.012, 0.022), p + vec(0.006, 0.018, -0.022)]), np.array([(1, 0.5, 0.6)] * 3), V.CHALK, 0.030, 6, 0.0)
        m.leaves(np.stack([p + vec(0.004, -0.012, 0.03), p + vec(0.01, -0.01, -0.035)]), np.array([(1, 0.6, 0.3)] * 2), V.LEAFY, 0.040, 0.0)
    m.finish(out, "bat", 20, False)


def tapis(out):
    """Apart from the cart: the game draws it over the grass."""
    m = Lieu(5120)
    rug(m, (-0.15, 0.012, 1.95), 2.3, 1.25, 0.04, surf="wall")
    m.finish(out, "tapis_u", 4, False)


O.PEOPLE["ulysse"] = dict(coat=V.INDIGO, trim=V.BRASS, dark=V.UMBER, warm=V.OCHRE, face=V.IVORY, scarf=V.MADDER, wide=1.12, tufts=0.55, hat="feutre", hem=0.21, cloth=V.TWEED, bag=True)
O.HATS["feutre"] = hat_feutre
MODELS = {"charrette_u": charrette, "cerf": cerf, "tapis_u": tapis, "bat": bat, "ulysse_dos": dos, "gens_ulysse_corps": O.corps("ulysse"), "gens_ulysse_tete": O.tete("ulysse"), "gens_ulysse_bras_g": O.bras("ulysse", 1), "gens_ulysse_bras_d": O.bras("ulysse", -1)}
MOVING = {"cerf": (vec(0, 20, 0), 0.0)}
LOOSE = ("tapis_u", "ulysse_dos", "bat", "gens_ulysse_corps", "gens_ulysse_tete", "gens_ulysse_bras_g", "gens_ulysse_bras_d")       # put together by people.gd
FOOT, CLEAR, SKYLINE = [], [], []
NEEDS = ("depart", "ulysse", "client", "baudet")
DIM = 0.0                                        # no light baked on the ground: it never stands twice in the same place

if __name__ == "__main__":
    import sys
    main(MODELS, sys.argv)
