"""Le Refuge grows.   python chemin_essor.py models <raw folder> [name ...]

Eight things the village gives itself as the hunter wins, helps and rings the bells: pennants over the canal, a stall,
the pole of the hunts and its ribbons, quays in flower, three owl children, a market boat, a band in the evening,
lanterns on the water and in the sky. plus/essor.gd shows them one by one; nothing in the village knows about them.

Axes: those of the village (origin = its middle, y = altitude), except the loose models, which have their own.
"""
import math

import numpy as np

import village_kit as V
import village_people as O
import village_quays as Q
from chemin_kit import Lieu, X, Z
from ruinlib import UP, rot, unit, vec
from village_kit import TAU, main
from village_rooms import canopy, rug

QUAY = 1.06
STALL, STALL_YAW = vec(-37.5, QUAY, -21.4), 0.06
POLE = vec(-30.6, QUAY, -14.0)
STAGE, STAGE_YAW = vec(-43.4, QUAY, -21.6), 0.80
COLOURS = (V.MADDER, V.SAFFRON, V.PETROL, V.CREAM, V.FIR, V.ROSE)


def line(m, a, b, sag, size=0.42, step=0.62, seed=0, tube=0.010):
    """String of pennants, each cut by hand."""
    r = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = max(4, int(np.linalg.norm(b - a) / step))
    f = lambda u: a + (b - a) * u - UP * sag * 4 * u * (1 - u)
    m.tube(np.stack([f(u) for u in np.linspace(0, 1, max(9, n // 2))]), tube, V.FLAX, V.LINEN, 4)
    side = unit(np.cross(b - a, UP))
    for i in range(n):
        u0, u1 = (i + 0.10) / n, (i + 0.90) / n
        p, q = f(u0), f(u1)
        tip = (p + q) / 2 - UP * size * r.uniform(0.9, 1.15) + side * r.uniform(-0.04, 0.04)
        rows = []
        for v in (0.0, 0.35, 0.7, 1.0):
            w = 1 - v * 0.97
            c = (p + q) / 2 * (1 - v) + tip * v
            rows.append([c + (p - q) / 2 * w, c, c + (q - p) / 2 * w])
        m.sheet(np.array(rows).transpose(1, 0, 2), V.LINEN, COLOURS[(i + seed) % 6], np.array([0.02, 0.35, 0.7, 1.0])[None] * np.ones((3, 1)))


def fanions(out):
    m = Lieu(5201)
    side = lambda z, s, y: Q.bank(z, s * (Q.FRONT - 0.12), y)[0]
    for k, (z0, z1, y0, y1) in enumerate(((425.0, 428.6, 6.3, 5.7), (431.4, 427.6, 6.6, 6.1), (446.8, 443.0, 5.9, 6.6), (442.6, 449.4, 6.2, 6.3), (391.0, 395.4, 6.6, 6.2), (393.5, 399.6, 6.9, 5.9))):
        line(m, side(z0, -1, y0), side(z1, 1, y1), 1.15, 0.44, 0.62, k)
    # Long banners on the houses, each with its sign: moon, sun, leaf, fish, star, owl eyes.
    r = np.random.default_rng(3)
    for k, (z, s, y) in enumerate(((431.6, -1, 6.35), (422.2, -1, 6.35), (447.6, -1, 5.9), (456.0, -1, 6.1), (418.0, 1, 6.5), (409.8, 1, 6.5), (450.8, 1, 6.4), (443.2, 1, 6.4), (393.8, 1, 6.2), (383.8, -1, 6.4))):
        p, yaw = Q.bank(z, s * (Q.FRONT - 0.62), y)
        w, h = 0.92, 2.9
        with m.at(p, yaw):
            m.beam((0, 0.02, -0.62), (0, 0.02, 0.08), 0.045, 0.045, V.UMBER)
            m.tube([(-w / 2 - 0.08, 0, 0), (w / 2 + 0.08, 0, 0)], 0.022, V.HONEY, V.OAK, 7)
            for e in (-1, 1):
                m.turned((e * (w / 2 + 0.08), 0, 0), [(0.028, 0), (0.034, 0.02), (0.001, 0.045)], V.BRASS, V.METAL, 8, axis=X * e)
            tint, ink = ((V.MADDER, V.CREAM), (V.NIGHT, V.SAFFRON), (V.FIR, V.CREAM), (V.PLUM, V.SAFFRON), (V.SAFFRON, V.NIGHT))[k % 5]
            f = lambda u, v, o=0.0: vec((u - 0.5) * w, -h * v - 0.32 * (1 - abs(2 * u - 1)) * max(0.0, v - 0.88) / 0.12, 0.035 * math.sin(v * 5 + u * 2) + o)
            wind = lambda v: 0.03 + 0.75 * v ** 1.5
            V_ = np.linspace(0, 1, 11)
            m.sheet(np.array([[f(u, v) for v in V_] for u in np.linspace(0, 1, 5)]), V.LINEN, tint, np.array([wind(v) for v in V_])[None] * np.ones((5, 1)))
            for e in (0.06, 0.90):               # borders
                for o in (0.006, -0.006):
                    m.sheet(np.array([[f(e + 0.04 * u, v, o) for v in V_ * 0.88] for u in (0, 1)]), V.LINEN, ink, np.array([wind(v) for v in V_ * 0.88])[None] * np.ones((2, 1)))
            shapes = []
            disc = lambda x, y, q, n=18: [(x + q * math.cos(a), y + q * math.sin(a)) for a in np.linspace(0, TAU, n)]
            kind = k % 6
            if kind == 0:                        # moon
                t = np.linspace(0.6, TAU - 0.6, 15)
                shapes.append(([(0.27 * math.cos(a), 0.27 * math.sin(a)) for a in t], [(0.10 + 0.19 * math.cos(a * 0.86 + 0.44), 0.20 * math.sin(a * 0.86 + 0.44)) for a in t]))
            elif kind == 1:                      # sun
                shapes.append((disc(0, 0, 0.15), [(0, 0)] * 18))
                for a in np.arange(8) * TAU / 8:
                    d, e = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
                    shapes.append(([(d[0] * 0.19 - e[0] * 0.04, d[1] * 0.19 - e[1] * 0.04), (d[0] * 0.31, d[1] * 0.31)], [(d[0] * 0.19 + e[0] * 0.04, d[1] * 0.19 + e[1] * 0.04), (d[0] * 0.31, d[1] * 0.31)]))
            elif kind == 2:                      # leaf
                t = np.linspace(0, 1, 11)
                shapes += [([(s_ * 0.17 * math.sin(math.pi * q) ** 0.8, -0.34 + 0.68 * q) for q in t], [(s_ * 0.012, -0.34 + 0.66 * q) for q in t]) for s_ in (-1, 1)]
            elif kind == 3:                      # fish
                t = np.linspace(0, 1, 13)
                shapes.append(([(-0.26 + 0.44 * q, 0.13 * math.sin(math.pi * q) ** 0.7) for q in t], [(-0.26 + 0.44 * q, -0.13 * math.sin(math.pi * q) ** 0.7) for q in t]))
                shapes.append(([(0.15, 0), (0.31, 0.14)], [(0.15, -0.01), (0.31, -0.14)]))
            elif kind == 4:                      # star
                for a in np.arange(6) * TAU / 6:
                    d, e = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
                    shapes.append(([(e[0] * -0.06, e[1] * -0.06), (d[0] * 0.30, d[1] * 0.30)], [(e[0] * 0.06, e[1] * 0.06), (d[0] * 0.30, d[1] * 0.30)]))
            else:                                # two round eyes
                for s_ in (-1, 1):
                    q = np.linspace(0, TAU, 18)
                    shapes.append(([(s_ * 0.16 + 0.15 * math.cos(a), 0.15 * math.sin(a)) for a in q], [(s_ * 0.16 + 0.085 * math.cos(a), 0.085 * math.sin(a)) for a in q]))
                    shapes.append((disc(s_ * 0.16, 0, 0.045, 12), [(s_ * 0.16, 0)] * 12))
            for a, b in shapes:                  # sewn on both faces
                for o in (0.010, -0.010):
                    P = np.array([[f(0.5 + q[0] / w, 0.40 - q[1] / h, o) for q in row] for row in (a, b)])
                    vv = np.array([[0.40 - q[1] / h for q in row] for row in (a, b)])
                    m.sheet(P, V.LINEN, ink, 0.03 + 0.75 * vv ** 1.5)
    m.finish(out, "fanions", 8, False)


def etal(out):
    """The stall that was missing: honey, candles, bouquets. Customers stand at +z."""
    m = Lieu(5202)
    r = m.rng
    w = 2.8
    with m.at(STALL, STALL_YAW):
        for sx in (-1, 1):
            m.beam((sx * w / 2, -0.1, 0.55), (sx * w / 2, 2.30, 0.55), 0.08, 0.08, V.UMBER)
            m.beam((sx * w / 2, -0.55, -0.75), (sx * w / 2, 2.85, -0.75), 0.08, 0.08, V.UMBER)
            m.beam((sx * w / 2, 2.85, -0.80), (sx * w / 2, 2.28, 0.60), 0.06, 0.07, V.UMBER)
        m.beam((-w / 2, 2.83, -0.75), (w / 2, 2.83, -0.75), 0.07, 0.08, V.UMBER)
        canopy(m, w + 0.4, 2.90, 1.85, V.PLUM, 0.75, z=-0.80, stripe=V.SAFFRON)
        for k in range(5):
            m.cube((0, 0.80 + k * 0.055, 0.45 - k * 0.19), (w - 0.1, 0.03, 0.185), V.OAK, V.UMBER, bevel=0.007, grain=0)
        for sx in (-1, 1):
            m.beam((sx * (w / 2 - 0.15), 0, 0.42), (sx * (w / 2 - 0.15), 0.8, 0.42), 0.08, 0.08, V.UMBER)
            m.beam((sx * (w / 2 - 0.15), 0, -0.35), (sx * (w / 2 - 0.15), 1.0, -0.35), 0.08, 0.08, V.UMBER)
        n = 15
        P = np.array([[(x, 0.79 - 0.52 * v, 0.555 + 0.02 * math.sin(x * 11) * v) for v in np.linspace(0, 1, 4)] for x in np.linspace(-w / 2 + 0.06, w / 2 - 0.06, n)])
        m.sheet(P, V.LINEN, V.PLUM, np.linspace(0, 0.4, 4)[None, :] * np.ones((n, 1)))
        for i in range(22):                      # honey, in three rows
            x, k = -1.22 + (i % 8) * 0.115, i // 8
            p = vec(x, 0.82 + k * 0.055, 0.45 - k * 0.19)
            m.turned(p, [(0.040, 0), (0.045, 0.01), (0.045, 0.085), (0.036, 0.095), (0.001, 0.096)], (V.SAFFRON, V.ORANGE, V.HONEY)[(i * 5) % 3], V.METAL, 10)
            m.turned(p + UP * 0.092, [(0.046, -0.012), (0.044, 0.006), (0.030, 0.018), (0.001, 0.021)], (V.MADDER, V.CREAM, V.PETROL)[i % 3], V.LINEN, 9)
        for i in range(11):                      # candles, tied by pairs
            x = -0.20 + (i % 6) * 0.085
            p = vec(x, 0.82 + (i // 6) * 0.055, 0.45 - (i // 6) * 0.19)
            h = 0.16 + 0.05 * ((i * 7) % 3)
            m.turned(p, [(0.017, 0), (0.016, h), (0.004, h + 0.004), (0.001, h + 0.018)], (V.IVORY, V.ROSE, V.CELADON)[i % 3], V.LIME, 8)
        for i in range(7):                       # bouquets in tin pots
            p = vec(0.55 + 0.20 * (i % 4), 0.82 + 0.11 * (i // 4), 0.42 - 0.36 * (i // 4))
            bouquet(m, p, 0.20, (V.ROSE, V.CHALK, V.SAFFRON, V.MADDER, V.AZURE, V.CREAM, V.PLUM)[i], 9)
        for i in range(3):                       # garlands of dried flowers under the awning
            x = -0.95 + i * 0.95
            m.tube([(x, 2.38, 0.35), (x, 2.12, 0.35)], 0.004, V.FLAX, V.LINEN, 4)
            t = np.linspace(0, TAU, 19)
            ring = np.stack([x + 0.16 * np.sin(t), 1.96 + 0.16 * np.cos(t), 0.35 + 0 * t], 1)
            m.tube(ring, 0.016, V.HONEY, V.OAK, 5)
            c = np.repeat(ring[:-1], 3, 0) + r.normal(0, 0.018, (54, 3))
            m.leaves(c, r.normal(0, 1, c.shape) + Z, V.LEAFY, 0.045, 0.1)
            m.flowers(ring[:-1:2] + r.normal(0, 0.012, (9, 3)) + Z * 0.02, r.normal(0, 0.3, (9, 3)) + Z, (V.MADDER, V.SAFFRON, V.CHALK)[i], 0.034, 6, 0.1)
        m.grow("client", (0, 1.0, 1.5))
        m.grow("lanterne", (w / 2 - 0.35, 2.42, 0.25), yaw=0.0, etape="etal", s=0.85)
        m.cube((0.2, 0.10, -1.18), (0.95, 0.74, 0.62), V.OAK, V.HONEY, bevel=0.012, grain=0)      # she stands on the crate of the jars
        for x in (-0.18, 0.18, 0.55):
            m.cube((x, 0.10, -0.865), (0.03, 0.70, 0.012), V.OAK, V.UMBER, bevel=0.003, grain=1)
        m.grow("marchande", (0.2, 0.47, -1.16), yaw=0.0)
        m.grow("corps", (0, 0.5, 0.05), yaw=0.0, etape="etal", w=w - 0.1, h=1.0, d=1.05)
    m.finish(out, "etal", 24, False)


def bouquet(m, p, s, tint, n):
    """A tin pot and its flowers."""
    r = m.rng
    p = np.asarray(p, float)
    m.turned(p, [(0.26 * s, 0), (0.38 * s, 0.75 * s), (0.41 * s, 0.77 * s), (0.36 * s, 0.75 * s), (0.001, 0.70 * s)], V.SILVER, V.METAL, 11)
    a, q = r.uniform(0, TAU, n), 0.62 * s * np.sqrt(r.random(n))
    c = p + np.stack([q * np.cos(a), 1.35 * s - q * 0.45 + r.uniform(-0.1, 0.1, n) * s, q * np.sin(a)], 1)
    d = np.stack([np.cos(a) * q / s, 0.8 + 0 * a, np.sin(a) * q / s], 1)
    m.flowers(c, d, tint, 0.30 * s, 6, 0.25)
    k = n * 3
    a, q = r.uniform(0, TAU, k), 0.60 * s * np.sqrt(r.random(k))
    m.leaves(p + np.stack([q * np.cos(a), 1.0 * s - q * 0.3 + r.uniform(-0.2, 0.15, k) * s, q * np.sin(a)], 1), np.stack([np.cos(a), 0.7 + 0 * a, np.sin(a)], 1), V.LEAFY, 0.36 * s, 0.2)


def mat(out):
    """The pole of the hunts: turned, painted in bands, a copper owl on top, a wheel where ribbons are tied."""
    m = Lieu(5203)
    c = POLE
    m.turned(c, [(0.62, -0.05), (0.62, 0.10), (0.56, 0.14), (0.30, 0.16), (0.26, 0.34), (0.16, 0.40)], V.RAW, V.STONE, 18)
    m.collide_box(c + UP * 0.2, X, UP, Z, vec(0.5, 0.2, 0.5))
    h = 7.6
    y = np.linspace(0.36, h, 25)
    for i, (a, b) in enumerate(zip(y[:-1], y[1:])):      # two colours that climb
        q = 0.115 - 0.055 * (a / h)
        p = 0.115 - 0.055 * (b / h)
        m.turned(c + UP * a, [(q, 0), (p, b - a)], V.CREAM, V.LIME, 14)
    k = np.linspace(0, 1, 121)
    for s in (0, math.pi):
        rad = 0.118 - 0.055 * (0.05 + 0.95 * k)
        P = np.stack([c[0] + rad * np.sin(k * 26 + s), c[1] + 0.40 + (h - 0.4) * k, c[2] + rad * np.cos(k * 26 + s)], 1)
        m.tube(P, 0.020, V.MADDER if s else V.PETROL, V.LIME, 5)
    for yy, rr in ((h - 0.55, 0.62), (h - 0.25, 0.34)):
        t = np.linspace(0, TAU, 33)
        m.tube(np.stack([c[0] + rr * np.cos(t), c[1] + yy + 0 * t, c[2] + rr * np.sin(t)], 1), 0.024, V.HONEY, V.OAK, 6)
        for a in range(6):
            d = vec(math.cos(a * TAU / 6), 0, math.sin(a * TAU / 6))
            m.beam(c + UP * yy, c + UP * yy + d * rr, 0.03, 0.03, V.HONEY)
    m.turned(c + UP * h, [(0.09, 0), (0.11, 0.03), (0.05, 0.08), (0.03, 0.14)], V.BRASS, V.METAL, 12)
    Q.owl_vane(m, c + UP * (h + 0.30))
    t = np.linspace(0, TAU, 49)
    ring = np.stack([c[0] + 0.62 * np.cos(t), c[1] + h - 0.55 + 0.02 * np.sin(6 * t), c[2] + 0.62 * np.sin(t)], 1)
    r = m.rng
    q = np.repeat(ring[:-1], 3, 0) + r.normal(0, 0.035, (144, 3))
    m.leaves(q, r.normal(0, 1, q.shape) + UP * 0.4, V.LEAFY, 0.085, 0.25)
    m.flowers(ring[:-1:3] + r.normal(0, 0.03, (16, 3)), r.normal(0, 0.6, (16, 3)) + UP * 0.4 - (c + UP * h - ring[:-1:3]) * [1, 0, 1], V.CHALK, 0.075, 6, 0.2)
    m.grow("noeuds", c + UP * (h - 0.55), yaw=0.0)
    m.finish(out, "mat", 24, False)


def ruban(out):
    """A ribbon tied to the pole, one for each hunt: hangs from its knot, wide as a hand. Tint given by the game."""
    m = Lieu(5204)
    n = 15
    P = np.array([[(0.050 * (u - 0.5) * 2 * (1 - 0.15 * math.sin(v * 9)), -5.0 * v, 0.95 * v ** 0.7 + 0.10 * math.sin(v * 8 + u)) for v in np.linspace(0, 1, n)] for u in np.linspace(0, 1, 3)])
    m.sheet(P, V.LINEN, V.OWN, np.concatenate([np.linspace(0, 1.5, n - 1), [1.6]])[None] * np.ones((3, 1)))
    for s in (-1, 1):
        L = np.array([[(s * (0.02 + 0.13 * u), 0.035 * math.sin(u * math.pi) * (1 if v else -1) - 0.03 * u, 0.02 + 0.05 * u * (1 - u)) for v in (0, 1)] for u in np.linspace(0, 1, 5)])
        m.sheet(L, V.LINEN, V.OWN, 0.1)
    m.finish(out, "ruban", 6, False)


def cascade(out):
    """Flower box hung on the edge of a quay, spilling towards the water (+z). Two metres."""
    m = Lieu(5205)
    r = m.rng
    m.cube((0, -0.05, 0.13), (1.9, 0.24, 0.24), V.OAK, V.PETROL, bevel=0.012, grain=0)
    for x in (-0.75, 0.75):
        m.beam((x, 0.08, -0.02), (x, 0.08, 0.27), 0.03, 0.02, V.IRON, V.METAL)
        m.beam((x, -0.18, 0.262), (x, 0.09, 0.262), 0.03, 0.015, V.IRON, V.METAL)
    n = 210
    x = r.uniform(-0.97, 0.97, n)
    v = r.random(n) ** 1.15
    long = 0.62 + 0.30 * np.sin(x * 5.1 + 0.6) + 0.12 * np.sin(x * 13)
    c = np.stack([x + r.normal(0, 0.03, n), 0.16 - 0.10 * v - long * v ** 1.4, 0.16 + 0.17 * np.sin(np.minimum(1, v * 1.4) * math.pi * 0.55) + r.normal(0, 0.03, n)], 1)
    m.leaves(c, np.stack([r.normal(0, 0.4, n), 0.7 - 0.5 * v, 0.7 + 0 * v], 1), V.LEAFY, 0.105, 0.35)
    k = 74
    x = r.uniform(-0.95, 0.95, k)
    v = r.random(k) ** 1.3
    long = 0.60 + 0.30 * np.sin(x * 5.1 + 0.6) + 0.12 * np.sin(x * 13)
    c = np.stack([x, 0.22 - 0.10 * v - long * v ** 1.4, 0.22 + 0.17 * np.sin(np.minimum(1, v * 1.4) * math.pi * 0.55)], 1)
    d = np.stack([r.normal(0, 0.35, k), 0.8 - 0.6 * v, 0.8 + 0 * v], 1)
    drift = np.floor((x + 1) * 2.3).astype(int) % 3
    for i, tint in enumerate((V.OWN, V.CHALK, V.ROSE)):
        s = drift == i
        if s.any():
            m.flowers(c[s], d[s], tint, 0.085, 5, 0.35)
    m.finish(out, "cascade", 8, False)


def barque(out):
    """The market boat: three metres of vegetables, an awning on hoops, a lantern at the bow (+z)."""
    m = Lieu(5206)
    r = m.rng
    half = lambda z: 0.74 * max(0.0, 1 - abs(z / 2.75) ** 2.6)
    zs = np.linspace(-2.7, 2.7, 25)
    sheer = lambda z: 0.36 + 0.20 * (abs(z) / 2.7) ** 2.4
    for s in (-1, 1):
        for y0, y1, tint in ((-0.22, 0.62, V.FIR), (0.62, 1.0, V.CREAM)):
            P = np.array([[(s * half(z) * (0.74 + 0.26 * v ** 0.6) + s * 0.02, -0.22 + (sheer(z) + 0.22) * v, z) for z in zs] for v in np.linspace(max(0, y0), y1, 4)])
            n = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)).reshape(-1, 3)).reshape(P.shape)
            n = np.where(n[..., :1] * s < 0, -n, n)
            m._grid(P, n, V.PAINT, tint, 0.3)
        I = np.array([[(s * max(0, half(z) * (0.74 + 0.26 * v ** 0.6) - 0.04), -0.16 + (sheer(z) + 0.16) * v, z) for z in zs] for v in np.linspace(0, 1, 3)])
        n = np.zeros_like(I)
        n[..., 0] = -s
        m._grid(I, n, V.PLANK, V.HONEY, 0.3)
        rail = [vec(s * half(z), sheer(z) + 0.02, z) for z in zs]
        for a, b in zip(rail[:-1], rail[1:]):
            m.beam(a, b, 0.07, 0.045, V.HONEY, bevel=0.01, jitter=0)
    for k in range(9):
        z = -1.9 + k * 0.47
        m.cube((0, 0.0, z), (1.35 * min(1.0, half(z) / 0.74 + 0.05), 0.03, 0.44), V.OAK, V.SILVER, bevel=0.006, grain=0)
    for z in (-2.0, 1.75):
        m.cube((0, 0.30, z), (2 * half(z) - 0.02, 0.04, 0.30), V.OAK, V.HONEY, bevel=0.01, grain=0)
    from village_parts import fruit
    for i in range(8):                           # crates of the garden
        x, z = (-0.33, 0.33)[i % 2], -1.15 + (i // 2) * 0.62
        c = vec(x, 0.09, z)
        for s in (-1, 1):
            m.cube(c + X * s * 0.27 + UP * 0.09, (0.018, 0.20, 0.50), V.OAK, V.HONEY, bevel=0.003, grain=2)
            m.cube(c + Z * s * 0.25 + UP * 0.09, (0.54, 0.20, 0.018), V.OAK, V.HONEY, bevel=0.003, grain=0)
        m.cube(c + UP * 0.02, (0.52, 0.02, 0.48), V.OAK, V.HONEY, bevel=0.003, grain=0)
        kind = i % 4
        if kind == 3:                            # salads
            for q in range(5):
                p = c + vec((-0.14, 0.14, 0, -0.14, 0.14)[q], 0.17, (-0.13, -0.13, 0, 0.13, 0.13)[q])
                k = 26
                a, e = r.uniform(0, TAU, k), r.uniform(0.1, 1.4, k)
                d = np.stack([np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)], 1)
                m.leaves(p + d * 0.06, d, V.LEAFY, 0.11, 0.05)
        else:
            hue = (V.ORANGE, V.MADDER, V.SAFFRON)[kind]
            for q in range(18):
                fruit(m, c + vec(-0.19 + (q % 5) * 0.095, 0.15 + 0.06 * (q > 9), -0.15 + (q // 5 % 4) * 0.10), r.uniform(0.048, 0.062), hue, 0.85 if kind == 0 else 1.1)
    for i in range(4):                           # flowers at both ends
        bouquet(m, (-0.24 + 0.48 * (i % 2), 0.32, 1.72 + 0.10 * (i // 2)) if i < 2 else (-0.2 + 0.4 * (i % 2), 0.03, 2.1), 0.22, (V.ROSE, V.SAFFRON, V.CHALK, V.MADDER)[i], 9)
    for z in (-1.30, -0.05, 1.20):               # hoops and awning
        a = np.linspace(0, math.pi, 15)
        m.tube(np.stack([0.74 * np.cos(a), 0.40 + 1.55 * np.sin(a) ** 0.8, 0 * a + z], 1), 0.018, V.HONEY, V.OAK, 6)
    n = 8
    for i in range(n):
        z0, z1 = -1.45 + 2.8 * i / n, -1.45 + 2.8 * (i + 1) / n
        P = np.array([[(0.77 * math.cos(q), 0.43 + 1.56 * math.sin(q) ** 0.8, z) for z in np.linspace(z0, z1, 3)] for q in np.linspace(0.62, math.pi - 0.62, 13)])
        m.sheet(P, V.LINEN, V.SAFFRON if i % 2 else V.CREAM, 0.05)
    m.log((0, 0.35, 2.25), (0, 1.62, 2.38), 0.026, V.OAK, V.UMBER, 7, 0.01, False)
    m.grow("lanterne", (0, 1.62, 2.52), yaw=0.0, etape="barque", s=0.8)
    m.grow("batelier", (0, 0.32, -2.02), yaw=0.0)
    m.finish(out, "barque_m", 20, False)


def estrade(out):
    """Three planks, a rug, two poles and a string: a ballroom."""
    m = Lieu(5207)
    with m.at(STAGE, STAGE_YAW):
        for k in range(12):
            m.cube((0, 0.20, -1.15 + (k + 0.5) * 0.20), (3.8, 0.045, 0.192), V.OAK, V.HONEY, bevel=0.006, grain=0)
        for x in (-1.75, 0, 1.75):
            m.beam((x, 0.12, -1.15), (x, 0.12, 1.25), 0.10, 0.12, V.UMBER)
            m.beam((x, -0.6, -1.05), (x, 0.12, -1.05), 0.12, 0.12, V.UMBER)
        m.beam((-1.9, 0.10, 1.27), (1.9, 0.10, 1.27), 0.03, 0.22, V.MADDER, V.LIME, jitter=0)
        rug(m, (0, 0.225, -0.05), 2.7, 1.5, 0.02, surf="wall")
        for x in (-2.0, 2.0):
            m.log((x, -0.6, -1.05), (x, 3.0, -1.05), 0.05, V.OAK, V.UMBER, 8, 0.01, False)
            m.turned((x, 3.0, -1.05), [(0.05, 0), (0.065, 0.03), (0.03, 0.08), (0.001, 0.12)], V.BRASS, V.METAL, 9)
        P = np.array([[(x, 2.90 - 0.12 * math.sin((x + 2) / 4 * math.pi) - v * 1.95, -1.08 - 0.05 * math.sin(x * 7) * v) for v in np.linspace(0, 1, 6)] for x in np.linspace(-1.95, 1.95, 25)])
        m.sheet(P, V.FELT, V.NIGHT, np.linspace(0.02, 0.5, 6)[None] * np.ones((25, 1)))
        r = m.rng
        for i in range(16):                      # stars, sewn on
            x, y = r.uniform(-1.7, 1.7), r.uniform(1.35, 2.65)
            s = r.uniform(0.04, 0.085)
            for a in range(5):
                q = a * TAU / 5 + r.uniform(0, 1)
                tip = vec(x + s * math.sin(q), y + s * math.cos(q), -1.005)
                w = vec(math.cos(q), -math.sin(q), 0) * s * 0.26
                m.sheet(np.array([[vec(x, y, -1.005) - w, vec(x, y, -1.005) + w], [tip - w * 0.08, tip + w * 0.08]]), V.LINEN, V.SAFFRON, 0.1)
        f = lambda u: vec(-2.0 + 4.0 * u, 3.02 - 0.50 * 4 * u * (1 - u), -1.02)
        m.tube(np.stack([f(u) for u in np.linspace(0, 1, 17)]), 0.007, V.FLAX, V.LINEN, 4)
        for i in range(5):
            m.grow("lampion", f((i + 0.5) / 5), yaw=i * 1.1, etape="estrade", s=0.75)
        for x, w in ((-1.15, 0.36), (0.0, 0.42), (1.2, 0.36)):   # stools
            m.turned((x, 0.225, -0.35), [(w * 0.45, 0), (w * 0.5, 0.03), (w * 0.42, 0.26), (w * 0.55, 0.29), (w * 0.5, 0.33), (0.001, 0.335)], V.UMBER, V.OAK, 14)
        for i, x in enumerate((-1.1, 0.05, 1.15)):
            m.grow("musicien", (x, 0.225, 0.12), yaw=(0.25, 0.0, -0.25)[i], i=i)
        m.grow("corps", (0, 0.11, 0.05), yaw=0.0, etape="estrade", w=3.8, h=0.23, d=2.4)
    m.finish(out, "estrade", 20, False)


def lanterne_eau(out):
    """Paper lotus with a flame inside, set on the water."""
    m = Lieu(5208)
    for ring, (k, l, w, up) in enumerate(((9, 0.21, 0.13, 0.35), (8, 0.18, 0.12, 0.75), (7, 0.14, 0.10, 1.15))):
        for i in range(k):
            a = (i + 0.5 * (ring % 2)) * TAU / k
            d, t = vec(math.cos(a), 0, math.sin(a)), vec(-math.sin(a), 0, math.cos(a))
            P = np.array([[d * (0.05 + l * v) + UP * (0.02 + l * up * v ** 1.6) + t * w * (u - 0.5) * math.sin(math.pi * (0.22 + 0.76 * v)) for v in np.linspace(0, 1, 5)] for u in (0, 0.5, 1)])
            m.sheet(P, V.PAPER, (V.ROSE, V.IVORY, V.CREAM)[ring], 0.05)
    m.turned((0, -0.015, 0), [(0.001, 0), (0.13, 0.0), (0.13, 0.025), (0.001, 0.027)], V.LEAFY, V.LIME, 14)
    m.finish(out, "lanterne_eau", 8, False)


# ---------------------------------------------------------------- people

def accordeon(out):
    m = Lieu(5210)
    n = 9
    for i in range(n):                           # bellows
        x = -0.115 + 0.23 * (i + 0.5) / n
        m.cube((x, 0, 0), (0.012, 0.235, 0.120), V.LEATHER, V.MADDER, bevel=0.004)
        m.cube((x + 0.013, 0, 0), (0.014, 0.205, 0.100), V.LEATHER, V.CREAM, bevel=0.004)
    for s in (-1, 1):
        m.cube((s * 0.150, 0, 0), (0.060, 0.26, 0.135), V.LIME, V.FIR, bevel=0.012)
        m.cube((s * 0.150, 0, 0.070), (0.050, 0.22, 0.006), V.METAL, V.BRASS, bevel=0.003)
        for k in range(8):
            m.turned((s * 0.182, -0.09 + 0.026 * k, 0.02), [(0.009, 0), (0.008, 0.008), (0.001, 0.010)], V.IVORY, V.LIME, 7, axis=X * s)
    m.finish(out, "gens_accordeon", 16, False)


def violon(out):
    m = Lieu(5211)                               # neck towards +x, top plate towards +y
    t = np.linspace(0, TAU, 33)
    w = lambda a: 0.075 + 0.020 * np.cos(2 * a) - 0.012 * np.cos(a) - 0.010 * np.exp(-((np.abs(np.sin(a)) - 1) / 0.10) ** 2)
    ring = np.stack([0.135 * np.cos(t), 0 * t, w(t) * np.sin(t)], 1)
    for y0, y1, tint in ((-0.018, 0.018, V.ORANGE),):
        P = np.array([ring + UP * y for y in np.linspace(y0, y1, 3)])
        n = np.broadcast_to(unit(ring * [0.5, 0, 1] + 1e-6), P.shape)
        m._grid(P, n, V.OAK, tint, 0.3)
    for s in (-1, 1):
        P = np.array([ring * [k, 1, k] + UP * s * (0.018 + 0.008 * (1 - k * k)) for k in (0.02, 0.5, 0.85, 1.0)])
        n = np.zeros_like(P)
        n[..., 1] = s
        m._grid(P, n, V.OAK, V.ORANGE, 0.3)
        m.cube((-0.005, 0.028, s * 0.034), (0.055, 0.002, 0.004), V.LIME, V.SOOT, bevel=0.0005)
    m.beam((0.05, 0.030, 0), (0.29, 0.030, 0), 0.020, 0.010, V.SOOT, V.OAK)
    m.cube((0.31, 0.024, 0), (0.06, 0.02, 0.024), V.OAK, V.UMBER, bevel=0.006)
    m.cube((-0.03, 0.036, 0), (0.005, 0.020, 0.040), V.OAK, V.HONEY, bevel=0.001)
    for z in (-0.007, 0, 0.007):
        m.tube([(-0.12, 0.030, z), (-0.03, 0.048, z), (0.30, 0.036, z)], 0.0009, V.BRASS, sides=3)
    m.finish(out, "gens_violon", 16, False)


def archet(out):
    m = Lieu(5212)
    m.tube([(0, 0, -0.10), (0, 0.012, 0.16), (0, 0.006, 0.42)], 0.0045, V.UMBER, V.OAK, 5)
    m.tube([(0, -0.018, -0.08), (0, -0.014, 0.41)], 0.0025, V.IVORY, V.LINEN, 4)
    m.cube((0, -0.010, -0.07), (0.008, 0.022, 0.035), V.OAK, V.SOOT, bevel=0.002)
    m.finish(out, "gens_archet", 8, False)


def tambour(out):
    """Frame drum with brass jingles."""
    m = Lieu(5213)
    t = np.linspace(0, TAU, 33)
    for s in (0.150, 0.138):
        P = np.array([np.stack([s * np.cos(t), s * np.sin(t), 0 * t + z], 1) for z in (-0.028, 0.028)])
        n = np.broadcast_to(np.stack([np.cos(t), np.sin(t), 0 * t], 1) * (1 if s > 0.14 else -1), P.shape)
        m._grid(P, n, V.OAK, V.HONEY, 0.3)
    m.disc((0, 0, 0.026), 0.149, Z, V.LEATHER, V.IVORY, 24)
    m.disc((0, 0, 0.022), 0.149, -Z, V.LEATHER, V.IVORY, 24)
    for i in range(7):
        a = i * TAU / 7
        m.turned((0.146 * math.cos(a), 0.146 * math.sin(a), -0.006), [(0.018, 0), (0.016, 0.003), (0.001, 0.004)], V.BRASS, V.METAL, 9, axis=Z)
    m.finish(out, "gens_tambour", 8, False)


def perche(out):
    m = Lieu(5214)
    m.log((0, -2.3, 0), (0, 1.25, 0), 0.018, V.OAK, V.HONEY, 6, 0.012, False)
    m.finish(out, "gens_perche", 6, False)


GUESTS = {
    # three children
    "pia": dict(coat=V.SAFFRON, trim=V.BRASS, dark=V.CLAY, warm=V.CREAM, face=V.IVORY, scarf=V.MADDER, wide=1.05, tufts=0.35, hat="bonnet", hem=0.02, cloth=V.TWEED),
    "noe": dict(coat=V.PETROL, trim=V.BRASS, dark=V.UMBER, warm=V.HONEY, face=V.CHALK, scarf=V.SAFFRON, wide=1.10, tufts=0.7, hat="casquette", hem=0.0, cloth=V.FELT),
    "zelie": dict(coat=V.MADDER, trim=V.BRASS, dark=V.INK, warm=V.SILVER, face=V.IVORY, scarf=V.CELADON, wide=1.0, tufts=0.5, hat="foulard", hem=0.06, cloth=V.FELT),
    # the band
    "gaspard": dict(coat=V.FIR, trim=V.COPPER, dark=V.SILVER, warm=V.CHALK, face=V.IVORY, scarf=V.ORANGE, wide=1.18, tufts=0.9, hat="casquette", hem=0.12, cloth=V.TWEED),
    "odile": dict(coat=V.INDIGO, trim=V.BRASS, dark=V.HONEY, warm=V.CREAM, face=V.CHALK, scarf=V.ROSE, wide=0.92, tufts=0.0, hat="foulard", hem=0.26, cloth=V.FELT),
    "bruno": dict(coat=V.RUST, trim=V.BRASS, dark=V.UMBER, warm=V.OCHRE, face=V.CREAM, scarf=V.PETROL, wide=1.12, tufts=0.6, hat="paille", hem=0.10, cloth=V.TWEED),
    # the market boat
    "perrine": dict(coat=V.CELADON, trim=V.BRASS, dark=V.RUST, warm=V.SAFFRON, face=V.IVORY, scarf=V.MADDER, wide=1.06, tufts=0.4, hat="paille", apron=V.CREAM, hem=0.16, cloth=V.FELT),
}
O.PEOPLE.update(GUESTS)
SETS = {"fanions": fanions, "etal": etal, "mat": mat, "estrade": estrade}
OWN = {"ruban": ruban, "cascade": cascade, "barque_m": barque, "lanterne_eau": lanterne_eau, "gens_accordeon": accordeon, "gens_violon": violon, "gens_archet": archet, "gens_tambour": tambour, "gens_perche": perche}
FOLK = {}
for _w in GUESTS:
    FOLK |= {f"gens_{_w}_corps": O.corps(_w), f"gens_{_w}_tete": O.tete(_w), f"gens_{_w}_bras_g": O.bras(_w, 1), f"gens_{_w}_bras_d": O.bras(_w, -1)}
MODELS = SETS | OWN | FOLK
MOVING = {n: (vec(0, 0, 0), 0.0) for n in SETS}
LOOSE = tuple(OWN) + tuple(FOLK)
FOOT, CLEAR, SKYLINE = [], [], []
TOLD = ("etal", "mat", "estrade", "barque_m")
NEEDS = ("noeuds", "client", "musicien", "batelier")

if __name__ == "__main__":
    import sys
    main(MODELS, sys.argv)
