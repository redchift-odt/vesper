"""Les Fonderies: the blast furnace, the marshalling yard, the gasholder and the quarry.

    python works_rust.py <raw folder> [name ...]          then sites/works/bake.gd
"""
import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from ruinlib import BRICK, CONCRETE, CRACKED, FLOOR, PEELING, PLANKS, RUBBLE, SECTION, UP
from works_lib import *

RUSTY = BROWN                       # structure
C = vec(14, 0, -10)                 # axis of the furnace, from the centre of the place
STEP = 7.5                          # height between the platforms of the tower
LEVELS = [STEP * k for k in range(1, 8)]


def furnace_radius(y):
    """Outline of the furnace shell."""
    return float(np.interp(y, [0, 7.0, 7.6, 9.6, 13.0, 14.5, 34.0, 38.0, 42.5, 44.0], [5.6, 5.4, 5.0, 5.0, 6.5, 6.5, 4.3, 4.3, 1.9, 1.9]))


def furnace(m):
    """The furnace proper: hearth, tuyeres, bosh, stack, throat, gas uptakes and the great downcomer."""
    prof = [(5.6, -0.4), (5.4, 7.0), (5.0, 7.6), (5.0, 9.6), (6.5, 13.0), (6.5, 14.5), (4.3, 34.0), (4.3, 38.0), (1.9, 42.5), (1.9, 47.0), (2.5, 48.2), (2.5, 50.6), (2.2, 51.4), (0.01, 51.5)]
    m.lathe(C, prof[:4], RIVETED, 0, 40)
    m.lathe(C, prof[3:6], RIVETED, 0, 40)
    m.lathe(C, prof[5:8], RIVETED, RUSTY, 40)
    m.lathe(C, prof[7:], RIVETED, 0, 32)
    for y in (2.4, 4.8, 15.6, 18.4, 21.2, 24.0, 26.8, 29.6, 32.4):                 # hoops round the shell
        r = furnace_radius(y)
        m.lathe(C + UP * y, [(r - 0.05, -0.16), (r + 0.16, -0.14), (r + 0.16, 0.14), (r - 0.05, 0.16)], CAST, 0, 40)
    for lo, hi in ((0, 7.5), (7.5, 14.5), (14.5, 22), (22, 30), (30, 38), (38, 51.4)):
        a = np.arange(17) * TAU / 16
        q = [C + np.stack([np.cos(a) * furnace_radius(min(y, 44)), 0 * a + y, np.sin(a) * furnace_radius(min(y, 44))], 1) for y in (lo, hi)]
        m.collide_grid(np.stack(q))
    # Bustle pipe and tuyeres.
    a = np.linspace(0, TAU, 41)
    m.pipe(C + np.stack([np.cos(a) * 8.0, 0 * a + 10.4, np.sin(a) * 8.0], 1), 0.78, RIVETED, TEAL, 14, radius=0)
    for k in range(14):
        q = TAU * (k + 0.5) / 14
        d = vec(np.cos(q), 0, np.sin(q))
        m.pipe([C + d * 8.0 + UP * 9.9, C + d * 7.7 + UP * 8.6, C + d * 5.2 + UP * 8.2], 0.24, CAST, 0, 8, radius=0.5)
        m.box(C + d * 5.15 + UP * 8.2, (0.5, 1.1, 1.0), CAST, 0, x=d)
        m.bar(C + d * 5.62 + UP * 0.0, C + d * 5.5 + UP * 7.4, 0.32, 0.3, IRON, 0, up=d)
    # Tapping arch, facing the hall.
    s = vec(0, 0, 1)
    m.cut(Polygon([(-1.5, 0), (1.5, 0), (1.5, 2.1), (0.9, 2.9), (-0.9, 2.9), (-1.5, 2.1)]).difference(rect(-0.7, 0, 0.7, 1.6)), C + s * 5.95, X, UP, 0.7, CAST, 0, solid=False)
    m.box(C + s * 5.3 + UP * 0.8, (1.6, 1.8, 0.5), CORRODED, BLACK)
    # Uptakes joining above the top, then the downcomer to the dust catcher.
    top = C + UP * 59.0
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.pipe([C + vec(sx * 3.0, 36.6, sz * 3.0), C + vec(sx * 4.6, 40.0, sz * 4.4), C + vec(sx * 4.6, 52.0, sz * 4.4), C + vec(sx * 3.2, 57.0, sz * 1.0)], 0.82, RIVETED, 0, 14, radius=2.4, flanges=6.0)
        m.pipe([C + vec(sx * 3.2, 55.0, 0), C + vec(sx * 3.2, 64.5, 0)], 0.95, RIVETED, 0, 16, flanges=4.5, open_end=True)
        m.lathe(C + vec(sx * 3.2, 64.5, 0), [(0.95, 0), (1.35, 0.1), (1.35, 0.5), (0.9, 0.55)], CAST, 0, 16)
    m.pipe([C + vec(-4.4, 59.0, 0), C + vec(5.4, 59.0, 0)], 1.25, RIVETED, 0, 18, flanges=3.4)
    m.pipe([C + vec(4.6, 59.0, 0), C + vec(9.5, 58.4, -1.0), vec(37.0, 26.0, -20.0), vec(37.0, 21.0, -20.0)], 1.5, RIVETED, 0, 20, radius=5.5, flanges=5.0, solid=True)
    return top


def tower(m):
    """Steel tower round the furnace: seven platforms, stairs on the east side, the hoist landing on the west."""
    R = 10.4
    for sx in (-1, 1):
        for sz in (-1, 1):
            p = C + vec(sx * 9.4, -0.5, sz * 9.4)
            m.lattice(p, p + UP * 53.4, 1.15, 1.15, 1.5, 0.24, 0.11, IRON, 0, up=X)
            m.box(p + UP * 0.6, (2.0, 0.9, 2.0), CAST, 0, solid=True)
    for k, y in enumerate(LEVELS):
        r = furnace_radius(y) + 0.55
        plate = rect(C[0] - R, C[2] - R, C[0] + R, C[2] + R)
        hole = shapely.Point(C[0], C[2]).buffer(r if y < 44 else 3.4, 6)
        plate = plate.difference(hole)
        if k in (1, 3, 4):                         # part of the grating has gone down
            q = C + vec(*[(-6.5, 0, -6.0), (5.5, 0, -7.0), (-6.0, 0, 6.5)][(1, 3, 4).index(k)])
            a = np.linspace(0, TAU, 9)[:-1]
            plate = plate.difference(Polygon(np.stack([q[0] + np.cos(a) * m.rng.uniform(1.2, 2.4, 8), q[2] + np.sin(a) * m.rng.uniform(1.2, 2.4, 8)], 1)).buffer(0))
        g = [C[0] - 5.2, C[0], C[0] + 5.2]
        m.floor(plate, y, 0.06, GRATE, 0, back=GRATE, us=g, zs=[C[2] - 5.2, C[2], C[2] + 5.2])
        for s in (-1, 1):                          # edge girders and joists
            for o in (9.4, 5.2):
                if y > 46 and o < 9:
                    continue
                m.girder(C + vec(-R, y - 0.4, s * o), C + vec(R, y - 0.4, s * o), 0.66 if o > 9 else 0.4, 0.3, IRON, 0)
                m.girder(C + vec(s * o, y - 0.42, -R), C + vec(s * o, y - 0.42, R), 0.62 if o > 9 else 0.36, 0.28, IRON, 0)
        # Braces, every other panel.
        lo = y - STEP
        for f, (d, n) in enumerate(((X, Z), (Z, X), (X, -Z), (Z, -X))):
            if f == 1 or (f == 0 and k == 0):
                continue                           # stairs, and the way into the hall
            a, b = C + n * 9.4 + d * 8.8 * (1 if (k + f) % 2 else -1), C + n * 9.4 + d * 8.8 * (-1 if (k + f) % 2 else 1)
            m.lattice(a + UP * (lo + 0.4), b + UP * (y - 0.9), 0.34, 0.34, 0.9, 0.09, 0.045, IRON, 0, up=n, faces=4, solid=False)
        # Stair flights in two lanes, east side.
        up = 1 if k % 2 == 0 else -1
        lane = C[0] + (11.2 if k % 2 == 0 else 12.6)
        m.flight(vec(lane, lo + (0 if k else -0.1), C[2] - 4.7 * up), vec(lane, y, C[2] + 4.7 * up), 1.15, OCHRE)
        z0, z1 = C[2] + 4.7 * up, C[2] + 6.2 * up
        m.floor(rect(C[0] + R - 0.05, min(z0, z1), C[0] + 13.3, max(z0, z1)), y - 0.004, 0.06, GRATE, 0, back=GRATE)
        x1 = C[0] + 13.24
        m.rail([vec(C[0] + R, y, z1), vec(x1, y, z1), vec(x1, y, z0)] if up > 0 else [vec(x1, y, z0), vec(x1, y, z1), vec(C[0] + R, y, z1)], tint=OCHRE, broken=0.0)
        for zz in (z0, z1):
            m.bar(vec(C[0] + 9.6, y - 1.6, zz), vec(C[0] + 13.2, y - 0.1, zz), 0.1, 0.12, IRON, 0, caps=False)
        # Guard rails, open at the landing and where bridges arrive.
        e = 10.32
        gaps = {("w", 45.0): (2.1, 3.4), ("n", 30.0): (-8.4, -6.6)}
        for side, p, q in (("s", (-e, e), (e, e)), ("n", (e, -e), (-e, -e)), ("w", (-e, -e), (-e, e)), ("e", None, None)):
            if side == "e":
                a, b = sorted((z0, z1))
                m.rail([vec(C[0] + e, y, C[2] - e), vec(C[0] + e, y, a - 0.02)], tint=OCHRE, broken=0.08)
                m.rail([vec(C[0] + e, y, b + 0.02), vec(C[0] + e, y, C[2] + e)], tint=OCHRE, broken=0.08)
                continue
            p, q = C + vec(p[0], y, p[1]), C + vec(q[0], y, q[1])
            gap = gaps.get((side, y))
            if gap is None:
                m.rail([p, q], tint=OCHRE, broken=0.1)
            else:
                ax = 2 if side == "w" else 0
                t = sorted((C[ax] + g - p[ax]) / (q[ax] - p[ax]) for g in gap)
                m.rail([p, p + (q - p) * t[0]], tint=OCHRE)
                m.rail([p + (q - p) * t[1], q], tint=OCHRE)
    # Head frame above the throat, and its lookout.
    y = LEVELS[-1]
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.girder(C + vec(sx * 6.0, y, sz * 6.0), C + vec(sx * 3.2, y + 9.2, sz * 2.4), 0.4, 0.34, IRON, 0, up=X)
        m.girder(C + vec(sx * 3.2, y + 9.2, -2.6), C + vec(sx * 3.2, y + 9.2, 2.6), 0.34, 0.26, IRON, 0)
    deck = y + 9.5
    m.floor(rect(C[0] - 3.4, C[2] - 2.8, C[0] + 3.4, C[2] + 2.8).difference(shapely.union_all([shapely.Point(C[0] + s * 3.2, C[2]).buffer(1.02, 5) for s in (-1, 1)])), deck, 0.06, GRATE, 0, back=GRATE)
    m.rail([vec(C[0] + 1.2, deck, C[2] + 2.7), vec(C[0] + 3.3, deck, C[2] + 2.7), vec(C[0] + 3.3, deck, C[2] - 2.7), vec(C[0] - 3.3, deck, C[2] - 2.7),
            vec(C[0] - 3.3, deck, C[2] + 2.7), vec(C[0] + 0.2, deck, C[2] + 2.7)], tint=OCHRE)
    m.ladder(vec(C[0] + 0.7, y + 0.05, C[2] + 3.05), vec(C[0] + 0.7, deck + 0.05, C[2] + 2.92), Z, 0.6, OCHRE)
    m.pipe([vec(C[0], deck, C[2] - 2.4), vec(C[0], deck + 5.2, C[2] - 2.4)], 0.06, IRON, 0, 6)
    m.anchor(C + vec(-3.4, 64.8, 0))
    m.anchor(C + vec(3.4, 64.8, 0))
    for k in (1, 2, 4, 5):
        m.anchor(C + vec(-10.6, LEVELS[k] - 0.4, 9.8))
        m.anchor(C + vec(-10.6, LEVELS[k] - 0.4, -9.8))
    m.anchor(C + vec(10.4, LEVELS[2] - 0.4, 10.4))
    m.spot("vista", vec(C[0] - 1.2, deck + 0.05, C[2] + 1.6))
    m.spot("top", vec(C[0], y + 0.05, C[2] + 6.6))


def wild_tower(m):
    """What the wind has sown on the platforms, and the vines that took the legs of the tower."""
    R = 10.4
    for k, y in enumerate(LEVELS):
        for z in (-8.6, 8.6):
            for x in np.arange(-7.8, 8.0, 3.1):
                if m.rng.random() < 0.72 and not (k in (0,) and z > 0 and abs(x) < 3):
                    m.meadow(vec(C[0] + x, y + 0.03, C[2] + z), 1.55, 1.5, m.rng.uniform(0.75, 1.25))
        for x in (-8.6, 7.4):
            for z in np.arange(-4.6, 5.0, 3.1):
                if m.rng.random() < 0.6:
                    m.meadow(vec(C[0] + x, y + 0.03, C[2] + z), 1.3, 1.5, m.rng.uniform(0.7, 1.15))
        l = [5.5, 6.5, 5.0, 6.0, 4.5, 4.5, 3.2][k]
        m.fringe(C + vec(-R, y - 0.1, R + 0.05), C + vec(R, y - 0.1, R + 0.05), Z, l, 0.7, 0.42)
        m.fringe(C + vec(-R - 0.05, y - 0.1, -R), C + vec(-R - 0.05, y - 0.1, R), -X, l, 0.7, 0.42)
        m.fringe(C + vec(-R, y - 0.1, -R - 0.05), C + vec(R, y - 0.1, -R - 0.05), -Z, l * 0.8, 0.9, 0.5)
    for sx, sz, top in ((-1, 1, 24.0), (-1, -1, 15.0), (1, 1, 11.0), (1, -1, 19.0)):          # ivy up the legs
        p = C + vec(sx * 9.4, 0, sz * 9.4)
        m.leaves(p + vec(sx * 0.62, top / 2, 0), X * sx, Z, 0.75, top / 2)
        m.leaves(p + vec(0, top * 0.42, sz * 0.62), Z * sz, X, 0.75, top * 0.42)
    a = np.radians(np.arange(0, 360, 40))
    for q in a:                                                                              # creepers hanging round the bustle pipe
        d = vec(np.cos(q), 0, np.sin(q))
        m.fringe(C + d * 8.8 + UP * 10.6 + np.cross(UP, d) * 1.6, C + d * 8.8 + UP * 10.6 - np.cross(UP, d) * 1.6, d, 4.0, 0.6, 0.35)
    m.leaves(C + vec(-5.2 * 0.707, 23.0, 5.2 * 0.707), vec(-1, 0, 1), vec(1, 0, 1), 2.4, 8.0, r=5.4)


def water_tower(m):
    """Old water tank on its legs, a tree grown out of its roof."""
    c = vec(-47.0, 0, 20.0)
    H, r = 25.0, 4.7
    feet = [(4.6, 4.6), (4.6, -4.6), (-4.6, -4.6), (-4.6, 4.6)]
    for i, (x, z) in enumerate(feet):
        a, b = c + vec(x, -0.4, z), c + vec(x * 0.62, H, z * 0.62)
        m.lattice(a, b, 0.62, 0.62, 1.3, 0.16, 0.07, IRON, 0, up=X)
        m.box(a + UP * 0.6, (1.5, 0.8, 1.5), CAST, 0, solid=True)
        x2, z2 = feet[(i + 1) % 4]
        for lo, hi in ((0.0, 0.33), (0.33, 0.66), (0.66, 1.0)):
            f = lambda x, z, t: c + vec(x * (1 - 0.38 * t), H * t, z * (1 - 0.38 * t))
            m.rod([f(x, z, lo), f(x2, z2, hi)], 0.035, IRON, 0, 5)
            m.rod([f(x2, z2, lo), f(x, z, hi)], 0.035, IRON, 0, 5)
            m.bar(f(x, z, hi), f(x2, z2, hi), 0.18, 0.2, IRON, 0, caps=False)
    m.lathe(c + UP * H, [(0.01, -1.9), (1.6, -1.7), (3.4, -0.9), (r, 0.5), (r, 6.6)], RIVETED, 0, 34)
    for y in (0.5, 3.4, 6.5):
        m.lathe(c + UP * (H + y), [(r, -0.12), (r + 0.12, -0.1), (r + 0.12, 0.1), (r, 0.12)], CAST, 0, 34)
    m.lathe(c + UP * (H + 6.6), [(r + 0.5, -0.25), (r + 0.5, 0.0), (0.9, 2.5), (0.9, 3.3), (1.3, 3.4), (0.01, 4.3)], ZINC, 0, 24)
    m.collide_ring(c + UP * (H - 1.0), r, 7.5, 14, lid=2.0)
    disc = shapely.Point(c[0], c[2])
    m.floor(disc.buffer(r + 1.35, 8).difference(disc.buffer(r - 0.05, 8)), H + 0.55, 0.06, GRATE, 0, back=GRATE)
    m.rail([c + vec(np.cos(q), 0, np.sin(q)) * (r + 1.28) + UP * (H + 0.55) for q in np.radians(np.arange(8, 353, 22.5))], tint=OCHRE, broken=0.12)
    m.ladder(c + vec(r + 1.42, 0.1, 0), c + vec(r + 1.42, H + 0.6, 0), X, 0.55, OCHRE)
    for q in np.arange(3.5, H, 5.2):
        for s in (-1, 1):
            m.bar(c + vec(r + 1.42, q, 0.28 * s), c + vec(4.6 * (1 - 0.38 * q / H), q, 0.28 * s), 0.06, 0.08, IRON, 0, caps=False)
    m.pipe([c + UP * (H - 1.8), c + UP * 0.2], 0.42, CAST, 0, 14, flanges=4.0)
    m.collide_ring(c, 0.45, H - 2, 8)
    m.anchor(c + UP * (H + 0.4) + vec(-r - 1.3, 0, 0))
    m.anchor(c + UP * (H + 10.6))
    q = np.radians(np.arange(0, 361, 30))
    for a, b in zip(q[:-1], q[1:]):
        e = vec(np.cos((a + b) / 2), 0, np.sin((a + b) / 2))
        m.fringe(c + vec(np.cos(a), 0, np.sin(a)) * (r + 1.36) + UP * (H + 0.45), c + vec(np.cos(b), 0, np.sin(b)) * (r + 1.36) + UP * (H + 0.45), e, 7.0, 0.55, 0.25)
        m.meadow(c + e * (r + 0.7) + UP * (H + 0.58), 0.9, 0.9, 1.0)
    m.leaves(c + UP * (H + 3.4) + vec(-1, 0, 1) * r * 0.707, vec(-1, 0, 1), vec(1, 0, 1), 2.6, 3.0, r=r)
    m.leaves(c + vec(-4.0, 6.5, 4.0 + 0.45), Z, X, 0.7, 6.5)
    m.tree(c + UP * (H + 0.5) + vec(2.4, 0, r + 0.6), 0.6)
    m.spot("water", c + vec(-r - 0.7, H + 0.6, 0))


def hoist(m):
    """Inclined skip hoist: the diagonal of the picture, and the long stair to the sixth platform."""
    k = 0.78                                       # slope of the track
    foot, z = -54.0 + 0.0, C[2]
    p0 = vec(foot, 0.0, z)
    at = lambda x: vec(x, (x - foot) * k + (45.0 - (C[0] - 10.4 - foot) * k), z)
    a, b = at(foot), at(C[0] - 3.2)
    d = unit(b - a)
    n = np.cross(Z, d)
    # Trusses on both sides, open above.
    L = np.linalg.norm(b - a)
    bays = 24
    H = 3.0
    for s in (-1, 1):
        o = Z * s * 1.9
        for v in (0, H):
            m.bar(a + o + n * v, b + o + n * v, 0.34, 0.36, IRON, 0, up=n)
        for i in range(bays + 1):
            p = a + d * L * i / bays + o
            m.bar(p, p + n * H, 0.18, 0.2, IRON, 0, up=d, caps=False)
            if i < bays:
                q = a + d * L * (i + 1) / bays + o
                m.bar(p if i % 2 else p + n * H, q + n * H if i % 2 else q, 0.13, 0.15, IRON, 0, up=n, caps=False)
        for g in (0.75,):                          # rail of the skip
            m.bar(a + Z * s * g + n * 0.42, b + Z * s * g + n * 0.42, 0.09, 0.16, CAST, 0, up=n)
    for i in range(bays * 2 + 1):
        p = a + d * L * i / (bays * 2)
        m.bar(p - Z * 1.9 + n * 0.12, p + Z * 1.9 + n * 0.12, 0.16, 0.24, IRON, 0, up=n, caps=False)
        if i % 4 == 0:
            m.bar(p - Z * 1.9 + n * H, p + Z * 1.9 + n * H, 0.12, 0.16, IRON, 0, up=n, caps=False)
    m.collide_box((a + b) / 2 + n * 0.12, d, n, Z, vec(L / 2, 0.16, 1.95))
    for s in (-1, 1):
        m.collide_box((a + b) / 2 + n * H / 2 + Z * s * 1.9, d, n, Z, vec(L / 2, H / 2, 0.12))
    # Trestles.
    for x, spread in ((-37.0, 3.4), (-20.5, 5.0), (-6.0, 6.4)):
        t = at(x) - n * 0.2
        for s in (-1, 1):
            e = vec(x + 0.5, -0.4, z + s * spread)
            m.lattice(e, t + Z * s * 1.7, 0.8, 0.8, 1.2, 0.15, 0.07, IRON, 0, up=X)
            m.box(e + UP * 0.5, (1.8, 0.8, 1.6), CAST, 0, solid=True)
        for f in (0.35, 0.7):
            w = spread + (1.7 - spread) * f
            m.bar(vec(x + 0.5 * (1 - f), t[1] * f, z - w), vec(x + 0.5 * (1 - f), t[1] * f, z + w), 0.2, 0.24, IRON, 0)
    # Stair along the south side.
    o = Z * 2.75
    end = vec(C[0] - 10.4, 45.0, z)

    m.flight(vec(foot, -0.05, z) + o, end + o - X * 1.3, 1.15, OCHRE)
    m.floor(rect(end[0] - 1.35, z + 2.1, end[0] + 0.05, z + 3.4), 45.0 - 0.004, 0.06, GRATE, 0, back=GRATE)
    m.rail([vec(end[0] - 1.35, 45, z + 3.36), vec(end[0], 45, z + 3.36)], tint=OCHRE, broken=0)
    for i in range(1, 26):                         # brackets under the stair
        p = a + d * L * i / 28
        if p[0] < end[0] - 1.5:
            m.bar(p + Z * 1.9, p + Z * 3.3 - n * 0.05, 0.1, 0.14, IRON, 0, up=n, caps=False)
    # The skip stopped half way, and the pit it came from.
    c = at(-15.0) + n * 0.6
    m.cut(Polygon([(-1.9, 0), (1.5, 0), (2.1, 1.9), (-1.9, 1.9)]), c + Z * 1.05, d, n, 0.08, RIVETED, ORANGE, solid=False)
    m.cut(Polygon([(-1.9, 0), (1.5, 0), (2.1, 1.9), (-1.9, 1.9)]), c - Z * 0.97, d, n, 0.08, RIVETED, ORANGE, solid=False)
    m.box(c + n * 0.05, (3.4, 0.1, 2.0), RIVETED, ORANGE, x=d, y=n)
    m.box(c - d * 1.88 + n * 0.95, (0.1, 1.9, 2.0), RIVETED, ORANGE, x=d, y=n)
    for u in (-1.3, 1.0):
        for s in (-1, 1):
            m.wheel(c + d * u + Z * s * 0.75 - n * 0.02, Z, 0.36, 0.14, 0, CAST, 0, rim=0.1, hub=0.32, sides=16)
    m.collide_box(c + n * 0.95, d, n, Z, vec(1.95, 0.95, 1.05))
    m.garden(c + n * 1.7, 1.2, 0.8, 0.9)
    m.tree(c + n * 1.2, 0.5)
    for s in (-1, 1):
        m.fringe(at(-50.0) + Z * s * 1.95, at(-1.0) + Z * s * 1.95, Z * s, 6.5, 0.75, 0.3)
        m.fringe(at(-44.0) + Z * s * 1.95 + n * H, at(-8.0) + Z * s * 1.95 + n * H, Z * s, 2.6, 0.9, 0.5)
    for x, h, s in ((-37.0, 9.0, 1), (-37.0, 6.0, -1), (-20.5, 15.0, 1), (-6.0, 11.0, 1), (-6.0, 17.0, -1)):
        m.leaves(vec(x + 0.5, h / 2, z + s * ({-37.0: 3.4, -20.5: 5.0, -6.0: 6.4}[x] + 0.42)), Z * s, X, 0.7, h / 2)
    for x in np.arange(-50.0, -2.0, 3.2):                       # moss gardens between the sleepers of the track
        m.meadow(at(x) + n * 0.26, 0.9, 1.2, m.rng.uniform(0.5, 1.1))
    m.cable(c + d * 2.0 + n * 0.6, at(C[0] - 3.0) + n * 1.6, 0.4, 0.035)
    top = at(C[0] - 3.4) + n * 1.7
    for s in (-1, 1):
        m.wheel(top + Z * s * 0.6, Z, 1.0, 0.2, 6, CAST, 0, rim=0.14, hub=0.2, sides=26)
    with m.on("wall"):
        for x0, x1, zz in ((foot - 5.5, foot + 1.6, -2.9), (foot - 5.5, foot + 1.6, 2.5)):
            m.plate(rect(0, -1.2, x1 - x0, 1.0), vec(x0, 0, z + zz + 0.4), X, UP, 0.4, CONCRETE, brk=SECTION, field=Collapse(9), chips=0.8)
        m.plate(rect(0, -1.2, 5.0, 1.0), vec(foot - 5.5, 0, z - 2.5), Z, UP, 0.4, CONCRETE, chips=0.8)
    m.anchor(at(-22.0) + n * (H + 0.2) + Z * 1.9)
    m.anchor(at(-40.0) + n * (H + 0.2) + Z * 1.9)


def stoves(m):
    """Four hot-blast stoves, their mains, their bridge to the tower."""
    xs, z, r, h = [-27.0, -17.4, -7.8, 1.8], -31.5, 3.7, 29.0
    ring = []
    for i, x in enumerate(xs):
        c = vec(x, 0, z)
        with m.on("wall"):
            m.lathe(c - UP * 0.5, [(4.5, 0), (4.5, 1.3), (4.2, 1.5), (3.0, 1.5)], CONCRETE, 0, 28)
        m.collide_ring(c - UP * 0.5, 4.4, 2.0, 16, lid=0.0)
        tint = [GREY, SAGE, GREY, CREAM][i]
        m.lathe(c, [(r, 0.9), (r, h)], RIVETED, tint, 36)
        q = np.linspace(0, np.pi / 2, 8)
        m.lathe(c + UP * h, [(r * np.cos(a), r * 0.72 * np.sin(a)) for a in q], RIVETED, tint, 36)
        for y in (3.4, 9.0, 15.0, 21.0, 26.6):
            m.lathe(c + UP * y, [(r, -0.1), (r + 0.1, -0.08), (r + 0.1, 0.08), (r, 0.1)], CAST, 0, 36)
        m.collide_ring(c + UP * 0.9, r, h - 0.9, 18, lid=r * 0.6)
        ring.append(shapely.Point(x, z).buffer(r + 1.35, 5))
        # Burner, valves, branch to the hot main.
        m.pipe([c + vec(0, 12.6, r - 0.3), c + vec(0, 12.6, 6.4)], 0.62, RIVETED, TEAL, 14, flanges=1.2)
        v = c + vec(0, 12.6, 5.1)
        m.box(v, (1.5, 1.7, 0.5), CAST, 0)
        m.pipe([v + UP * 0.8, v + UP * 2.4], 0.16, CAST, 0, 8)
        m.wheel(v + UP * 2.5, UP, 0.42, 0.06, 5, CAST, 0, rim=0.05, hub=0.08, spoke=0.04, sides=18)
        m.pipe([c + vec(0, 3.2, -r + 0.2), c + vec(0, 3.2, -6.0)], 0.75, RIVETED, 0, 12)
        m.pipe([c + UP * (h + 2.5), c + UP * (h + 4.4)], 0.42, CAST, 0, 10, open_end=True)
    # Ring walkways joined in one gallery.
    y = h - 0.6
    poly = shapely.union_all(ring + [rect(xs[0], z + 1.8, xs[-1], z + 3.6)]).simplify(0.05)
    poly = poly.difference(shapely.union_all([shapely.Point(x, z).buffer(r + 0.03, 9) for x in xs]))
    m.floor(poly, y, 0.06, GRATE, 0, back=GRATE, us=[(a + b) / 2 for a, b in zip(xs[:-1], xs[1:])])
    edge = np.array(shapely.geometry.polygon.orient(Polygon(poly.exterior), 1.0).exterior.coords)
    gate = vec(C[0] - 7.5, 0, z + 4.6)             # towards the tower
    pts, run = [vec(p[0], y, p[1]) for p in edge], []
    foot_l = vec(xs[0] - r - 1.35, 0, z)
    for a, b in zip(pts[:-1], pts[1:]):
        c = (a + b) / 2
        if np.hypot(c[0] - gate[0], c[2] - gate[2]) < 2.2 or np.hypot(c[0] - foot_l[0], c[2] - foot_l[2]) < 0.95:
            continue
        m.rail([a, b], tint=OCHRE, broken=0.05)
    for x in xs:
        for k in range(8):
            q = TAU * (k + 0.5) / 8
            e = vec(np.cos(q), 0, np.sin(q))
            m.bar(vec(x, y - 1.1, z) + e * r, vec(x, y - 0.1, z) + e * (r + 1.25), 0.08, 0.1, IRON, 0, caps=False)
    # Bridge to the fourth platform of the tower.
    a, b = vec(4.6, y, z + 4.0), vec(C[0] - 7.5, 30.0, C[2] - 10.4)
    m.walkway([a, vec(6.5, y, z + 5.6), b], 1.4, OCHRE)
    lx = foot_l[0] - 0.07                          # the ladder stands off, flush with the edge of the gallery
    m.ladder(vec(lx, 0.1, z), vec(lx, y + 0.05, z), -X, 0.55, OCHRE)
    for q in np.arange(3.0, y, 5.0):
        for s in (-1, 1):
            m.bar(vec(lx, q, z + s * 0.28), vec(xs[0] - r * 0.98, q, z + s * 0.28), 0.06, 0.08, IRON, 0, caps=False)
    # Ivy on two of them.
    m.leaves(vec(xs[2] + 2.6, 10.0, z + 2.6), vec(1, 0, 1), vec(1, 0, -1), 1.9, 9.8, r=r)
    m.leaves(vec(xs[0] - 2.6, 6.0, z + 2.6), vec(-1, 0, 1), vec(1, 0, 1), 2.4, 6.0, r=r)
    m.garden(vec(xs[2], y + 0.1, z + r + 0.7), 1.6, 0.5, 0.9)
    # Mains.
    m.pipe([vec(xs[0] - 1.5, 12.6, z + 6.8), vec(4.6, 12.6, z + 6.8), vec(9.6, 11.0, C[2] - 9.6), vec(C[0] - 3.0, 10.4, C[2] - 7.6)], 1.02, RIVETED, TEAL, 18, radius=3.0, flanges=3.2, solid=True)
    m.pipe([vec(xs[0] - 3.5, 3.2, z - 6.2), vec(xs[-1] + 5.0, 3.2, z - 6.2), vec(xs[-1] + 12.0, 3.2, z - 6.2)], 0.95, RIVETED, 0, 16, flanges=4.0, solid=True)
    for x in (-22.2, -12.6, -3.0):
        for s in (-1, 1):
            m.bar(vec(x + s * 0.8, -0.3, z + 6.8), vec(x, 11.7, z + 6.8), 0.22, 0.26, IRON, 0, up=Z, solid=True)
        m.bar(vec(x - 0.55, 5.6, z + 6.8), vec(x + 0.55, 5.6, z + 6.8), 0.12, 0.16, IRON, 0)
    m.anchor(vec(xs[1], h + 4.6, z))
    m.anchor(vec(xs[3], h + 4.6, z))
    m.spot("stoves", vec(xs[1], y + 0.05, z + 2.7 + 1.6))
    m.fringe(vec(xs[0], y - 0.1, z + 3.65), vec(xs[-1], y - 0.1, z + 3.65), Z, 8.0, 0.6, 0.3)
    m.fringe(vec(xs[0] - 1.0, 13.0, z + 7.85), vec(4.0, 13.0, z + 7.85), Z, 5.0, 0.7, 0.4)
    for x in np.arange(xs[0] + 1.0, xs[-1], 2.6):
        m.meadow(vec(x, y + 0.03, z + 2.9), 1.3, 0.6, 1.1)
        m.meadow(vec(x, 13.62, z + 6.8), 1.3, 0.4, 1.0)
    m.tree(vec(xs[1] + 4.8, y, z + 2.6), 0.55)
    m.bush(vec(xs[2] - 1.0, h + r * 0.70, z), 1.1)


def stacks(m):
    """Three chimneys: a tall one of brick, a broken one, a guyed one of steel."""
    c = vec(-43.0, 0, -36.0)
    H = 69.0
    f = lambda v: np.interp(v, [0, 6, H], [3.9, 3.5, 2.05])
    with m.on("wall"):
        m.lathe(c - UP * 0.6, [(4.6, 0), (4.6, 2.6), (4.2, 3.0), (3.7, 3.0)], CONCRETE, 0, 28)
        ys = [2.4, 10, 20, 30, 40, 50, 60, H]
        for a, b in zip(ys[:-1], ys[1:]):
            m.lathe(c, [(float(f(a)), a), (float(f(b)), b)], BRICK, 15 if a < 45 else 12, 32)
        m.lathe(c + UP * H, [(2.05, -2.4), (2.45, -1.8), (2.45, -0.9), (2.7, -0.7), (2.7, 0.0), (1.65, 0.05), (1.55, -3.0)], BRICK, 12, 32)
        m.lathe(c + UP * (H - 3.0), [(1.55, 0), (0.01, 0.0)], CONCRETE, 0, 16)
    m.leaves(c + vec(3.66 * 0.8, 9.5, 3.66 * 0.6), vec(0.8, 0, 0.6), vec(0.6, 0, -0.8), 2.6, 8.5, r=3.62)
    m.leaves(c + vec(3.3 * 0.7, 22.0, 3.3 * 0.7), vec(1, 0, 1), vec(1, 0, -1), 1.5, 5.5, r=3.25)
    for y in np.arange(8, H - 3, 7.5):
        r = float(f(y))
        m.lathe(c + UP * y, [(r - 0.02, -0.12), (r + 0.06, -0.1), (r + 0.06, 0.1), (r - 0.02, 0.12)], CAST, 0, 32)
    m.collide_ring(c - UP * 0.6, 4.5, 3.4, 14, lid=0.0)
    m.collide_ring(c, 3.7, H, 14, top=2.1)
    m.anchor(c + vec(2.2, 30.0, 1.6))
    # Broken one.
    c = vec(-31.0, 0, -46.0)
    F = Collapse(23)
    F.cut((c[0], 27.0, c[2]), (0.35, 1, 0.55), 2.2)
    g = lambda v: np.interp(v, [0, 40], [3.0, 2.3])
    with m.on("wall"):
        m.shell(c, g, -0.6, 33.0, 0.42, BRICK, 15, field=F, metal=False, step=0.8, vs=np.arange(3, 33, 3.0), chips=0.0, bevel=0.0, rough=0.12, res=0.4, back=BRICK, holes=[arch_hole(around(270, 3.0), 0.0, 1.4, 2.3)])
        for _ in range(26):
            a, d = m.rng.uniform(0, TAU), m.rng.uniform(3.4, 9.0)
            s = m.rng.uniform(0.5, 1.7)
            m.chunk(c + vec(np.cos(a) * d + 2.5, s * 0.15, np.sin(a) * d + 3.5), vec(s * 1.3, s * 0.6, s), BRICK, face=BRICK, flat=True, solid=s > 0.8)
    # Steel one with its guys.
    c = vec(41.0, 0, -40.0)
    m.lathe(c, [(2.2, -0.4), (2.0, 0.6), (1.5, 6.0)], RIVETED, 0, 24)
    for a, b, tint in ((6, 26, 0), (26, 44, BROWN), (44, 47.5, WHITE), (47.5, 51, OXIDE), (51, 54.5, WHITE), (54.5, 58, OXIDE)):
        m.lathe(c, [(1.5, a), (1.5, b)], RIVETED, tint, 24)
        m.lathe(c + UP * b, [(1.5, -0.1), (1.62, -0.08), (1.62, 0.08), (1.5, 0.1)], CAST, 0, 24)
    m.lathe(c + UP * 58, [(1.5, 0), (1.7, 0.1), (1.7, 0.5), (1.38, 0.5), (1.3, -2.0), (0.01, -2.0)], CORRODED, 0, 24)
    m.collide_ring(c, 1.6, 58, 12)
    m.ladder(c + vec(0, 0.1, 2.78), c + vec(0, 38.05, 2.78), Z, 0.5, OCHRE)
    for q in np.arange(4.0, 38.0, 5.6):
        for s in (-0.25, 0.25):
            m.bar(c + vec(s, q, 1.3), c + vec(s, q, 2.76), 0.06, 0.08, IRON, 0, caps=False)
    disc = shapely.Point(c[0], c[2])
    m.floor(disc.buffer(2.72, 6).difference(disc.buffer(1.5, 6)), 38.0, 0.06, GRATE, 0, back=GRATE)
    m.rail([c + vec(np.cos(k), 0, np.sin(k)) * 2.62 + UP * 38 for k in np.radians(np.arange(112, 429, 22.5))], tint=OCHRE, broken=0)
    for k in range(3):
        q = np.radians(20 + 120 * k)
        with m.steel(320):
            m.cable(c + UP * 43 + vec(np.cos(q), 0, np.sin(q)) * 1.5, c + vec(np.cos(q) * 24, 0.3, np.sin(q) * 24), 0.7, 0.03, n=8)
        m.box(c + vec(np.cos(q) * 24, 0.2, np.sin(q) * 24), (1.2, 1.0, 1.2), CAST, 0, solid=True)


def arch_hole(u, y, w, h):
    a = np.linspace(0, np.pi, 9)
    return Polygon([(u - w / 2, y), *np.stack([u - np.cos(a) * w / 2, y + h - w / 2 + np.sin(a) * w / 2], 1), (u + w / 2, y)])


def gasworks(m):
    """Dust catcher, scrubber and the great gas main walking away on its trestles."""
    c = vec(37.0, 0, -20.0)
    m.lathe(c, [(0.7, 4.0), (0.8, 4.6), (4.6, 9.4), (4.6, 17.0), (1.5, 21.6)], RIVETED, 0, 32)
    m.pipe([c + UP * 1.6, c + UP * 4.2], 0.6, CAST, 0, 12, open_end=True)
    for k in range(6):
        q = TAU * (k + 0.5) / 6
        e = vec(np.cos(q), 0, np.sin(q))
        m.girder(c + e * 5.1 - UP * 0.4, c + e * 4.75 + UP * 11.0, 0.5, 0.36, IRON, 0, up=e, solid=True)
        q2 = TAU * (k + 1.5) / 6
        e2 = vec(np.cos(q2), 0, np.sin(q2))
        m.bar(c + e * 5.0 + UP * 5.2, c + e2 * 5.0 + UP * 5.2, 0.16, 0.2, IRON, 0)
    m.collide_ring(c + UP * 9.0, 4.6, 8.0, 14, lid=3.0)
    m.lathe(c + UP * 11.0, [(4.6, 0), (5.9, 0), (5.9, 0.06), (4.6, 0.06)], GRATE, 0, 30)
    # Scrubber.
    s = vec(48.0, 0, -4.0)
    m.lathe(s, [(3.5, -0.4), (3.5, 23.0)], RIVETED, SAGE, 32)
    m.lathe(s, [(3.5, 23.0), (1.0, 24.1)], RIVETED, SAGE, 32)
    m.lathe(s, [(1.0, 24.1), (1.0, 28.0)], RIVETED, SAGE, 24)
    for y in (5.5, 11.5, 17.5):
        m.lathe(s + UP * y, [(3.5, -0.1), (3.62, -0.08), (3.62, 0.08), (3.5, 0.1)], CAST, 0, 32)
    m.collide_ring(s, 3.5, 23.0, 16, lid=1.5)
    m.climb(s + vec(-3.5 * 0.7071 - 0.01, 11.0, 3.5 * 0.7071 + 0.01), vec(-1, 0, 1), vec(1, 0, 1), 1.7, 11.4, "ivy", r=3.5)
    m.pipe([c + vec(0, 14.5, 4.4), c + vec(0.5, 14.5, 9.0), s + vec(-3.0, 19.0, -1.0)], 1.15, RIVETED, 0, 18, radius=3.0, flanges=3.0, solid=True)
    m.pipe([s + UP * 27.5, s + vec(0, 31.0, 0), s + vec(4.6, 31.0, 3.0), s + vec(6.0, 12.5, 6.0), vec(56.0, 12.5, 18.0), vec(50.0, 12.5, 48.0)], 1.05, RIVETED, TEAL, 18, radius=3.0, flanges=5.0, solid=True, open_end=True)
    for x, z in ((55.7, 11.0), (54.8, 24.0), (52.2, 37.0)):
        for k in (-1, 1):
            e = vec(x + k * 2.0, -0.4, z)
            m.lattice(e, vec(x + k * 0.9, 11.3, z), 0.5, 0.5, 1.1, 0.12, 0.05, IRON, 0, up=Z)
        m.girder(vec(x - 1.6, 11.3, z), vec(x + 1.6, 11.3, z), 0.4, 0.3, IRON, 0)
    m.anchor(s + vec(2.0, 31.8, 1.5))
    m.fringe(vec(54.9, 12.3, 19.0), vec(49.1, 12.3, 47.5), -X, 6.0, 0.55, 0.3)
    m.fringe(vec(57.0, 12.3, 19.0), vec(51.1, 12.3, 47.5), X, 5.0, 0.7, 0.4)
    for z in np.arange(19.5, 47.0, 2.4):
        m.meadow(vec(56.0 - (z - 18.0) * 0.2, 13.52, z), 0.5, 1.2, 1.15)
    m.tree(vec(53.0, 13.4, 33.0), 0.55)
    q = np.radians(np.arange(0, 361, 36))
    for a, b in zip(q[:-1], q[1:]):                            # the dust catcher wears a skirt of vines
        e = vec(np.cos((a + b) / 2), 0, np.sin((a + b) / 2))
        m.fringe(c + vec(np.cos(a), 0, np.sin(a)) * 5.95 + UP * 11.0, c + vec(np.cos(b), 0, np.sin(b)) * 5.95 + UP * 11.0, e, 6.0, 0.6, 0.3)
        m.meadow(c + e * 5.3 + UP * 11.1, 0.8, 0.8, 1.1)


def hall(b):
    """Casting hall south of the furnace, open to the evening sun: frames, torn sheets, travelling crane, gold trees."""
    m = b.m
    x0, x1, z0, bays, step = 1.0, 27.0, 1.2, 6, 7.2
    z1 = z0 + bays * step
    xc, eave, ridge = (x0 + x1) / 2, 13.2, 18.8
    F = Collapse(31)
    F.bite((x0 + 5, 17, z1 - 8), (7, 5, 8), 0.3)
    F.bite((x1 - 3, 15, z0 + 12), (6, 5, 6), 0.3)
    F.bite((x0, 5.0, z1 - 4), (2.5, 6, 5), 0.35)
    lone = m.rng
    with m.steel():
        for k in range(bays + 1):
            z = z0 + step * k
            for x in (x0, x1):
                m.girder(vec(x, -0.4, z), vec(x, eave, z), 0.72, 0.42, IRON, 0, up=X, solid=True)
                m.box((x, 0.15, z), (1.2, 0.5, 1.0), CAST, 0)
                s = 1 if x == x0 else -1
                m.girder(vec(x + s * 0.55, 9.0, z), vec(x + s * 0.55, 0.2, z), 0.4, 0.3, IRON, 0, up=X)
            # Truss.
            pts = [vec(x0, eave, z), vec(xc, ridge, z), vec(x1, eave, z)]
            m.bar(pts[0], pts[1], 0.24, 0.3, IRON, 0)
            m.bar(pts[1], pts[2], 0.24, 0.3, IRON, 0)
            m.bar(pts[0], pts[2], 0.2, 0.26, IRON, 0)
            n = 8
            for i in range(n):
                xa, xb = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
                h = lambda x: eave + (ridge - eave) * (1 - abs(x - xc) / (xc - x0))
                m.bar(vec(xa, eave, z) if i % 2 else vec(xa, h(xa), z), vec(xb, h(xb), z) if i % 2 else vec(xb, eave, z), 0.12, 0.14, IRON, 0, up=Z, caps=False)
            if k < bays:
                for f in (0.0, 0.25, 0.5, 0.75, 1.0):                            # purlins
                    for s in (-1, 1):
                        x = xc + s * (xc - x0) * f
                        p, q = vec(x, h(x) + 0.2, z), vec(x, h(x) + 0.2, z + step)
                        if F(np.array([(p + q) / 2]), 1.2).min() > 0 and not (f == 0 and s > 0):
                            m.bar(p, q, 0.12, 0.2, IRON, 0, caps=False)
                for x, s in ((x0, 1), (x1, -1)):
                    m.girder(vec(x, eave - 0.2, z), vec(x, eave - 0.2, z + step), 0.5, 0.26, IRON, 0)
                    m.girder(vec(x + s * 0.7, 9.35, z), vec(x + s * 0.7, 9.35, z + step), 0.7, 0.34, IRON, 0, solid=True)       # crane way
                    m.bar(vec(x + s * 0.7, 9.76, z), vec(x + s * 0.7, 9.76, z + step), 0.1, 0.12, CAST, 0, caps=False)
                    for y in (4.6, 7.4):
                        m.bar(vec(x - s * 0.3, y, z), vec(x - s * 0.3, y, z + step), 0.14, 0.18, IRON, 0, caps=False)
        # Roof sheets: many are missing, some hang.
        length = np.hypot(xc - x0, ridge - eave)
        for s in (-1, 1):
            d = unit(vec(s * (xc - x0), eave - ridge, 0))
            n = unit(np.cross(d, Z) * s)
            n = n if n[1] > 0 else -n
            for i in range(int(bays * step / 1.05)):
                for j in range(3):
                    z = z0 - 0.3 + i * 1.05
                    a = vec(xc, ridge + 0.34, z) + d * length * j / 3
                    mid = a + d * length / 6
                    f = float(F(mid, 0.0)[0])
                    if 1.5 < (mid[2] - z0) % 14.4 < 2.6 and j == 0:
                        continue
                    ledge = s > 0 and z0 + 21 < mid[2] < z0 + 29        # sound where the ivy brings climbers
                    if not ledge and (f < 0 or lone.random() < 0.05):
                        continue
                    droop = lone.uniform(0.0, 0.06) + (lone.uniform(0.1, 0.5) if f < 0.7 and lone.random() < 0.5 else 0) * (not ledge)
                    v = unit(d - n * droop)
                    zz = Z if np.cross(Z, v) @ n > 0 else -Z
                    o = a + n * (0.02 * (i % 2) + 0.012 * (2 - j)) + (Z * 1.08 if zz[2] < 0 else 0)
                    m.panel(o, zz, v, 1.1, length / 3 * (1.035 if j == 2 else 1.1), ZINC, 0, 0.02, wear=lone.uniform(0.0, 0.5), solid=ledge or (f > 0.7 and droop < 0.07))
        # Lantern along the ridge.
        for k in range(bays * 2):
            z = z0 + step / 2 * k + 0.4
            if F(np.array([vec(xc, ridge, z)]), 0.3).min() < 0:
                continue
            for s in (-1, 1):
                m.bar(vec(xc + s * 1.7, ridge - 0.6, z), vec(xc + s * 1.7, ridge + 1.9, z), 0.1, 0.12, IRON, 0, up=X, caps=False)
            m.panel(vec(xc - 2.1, ridge + 2.0, z + 3.5), X, unit(vec(0, 0.0, -1)), 4.2, 3.5, ZINC, 0, 0.03, solid=True)
        # Walls: brick up to the sill, sheets and tall windows above.
        for x, s, name in ((x0 - 0.42, -1, "w"), (x1 + 0.42, 1, "e")):
            f = Flat(vec(x, 0, z0) if s < 0 else vec(x, 0, z1), Z * -s)
            W = bays * step
            wins = []
            for k in range(bays):
                if s > 0 and k == 2:                   # blind bay under the ivy
                    continue
                for q in range(3):
                    u = step * k + 0.85 + q * 1.95
                    wins.append(rect(u, 4.0, u + 1.6, 8.6))
            poly = rect(0, 3.2, W, eave).difference(shapely.union_all(wins))
            m.cut(poly, f.O, f.U, UP, 0.05, CLADDING, OXIDE, field=F, us=np.arange(step, W, step), vs=[9.4], rough=0.2, solid=True)
            for w in wins:
                u0, v0, u1, v1 = w.bounds
                if F(np.array([f.at((u0 + u1) / 2, 6.3)]), -0.4).min() < 0:
                    continue
                with m.steel(150):
                    for i in range(1, 3):
                        u = u0 + (u1 - u0) * i / 3
                        m.bar(f.at(u, v0, 0.03), f.at(u, v1, 0.03), 0.045, 0.05, IRON, 0, up=f.N, caps=False)
                    for i in range(1, 5):
                        v = v0 + (v1 - v0) * i / 5
                        m.bar(f.at(u0, v, 0.03), f.at(u1, v, 0.03), 0.04, 0.045, IRON, 0, caps=False)
                for i in range(3):
                    for j in range(5):
                        if lone.random() < 0.34:
                            uu, vv = u0 + (u1 - u0) * i / 3 + 0.04, v0 + (v1 - v0) * j / 5 + 0.04
                            b.glass(f, uu, vv, uu + (u1 - u0) / 3 - 0.08, vv + (v1 - v0) / 5 - 0.08, 0.04, state=lone.uniform(0, 0.6))
        # Gable: sheets above the great door.
        f = Flat(vec(x0, 0, z1 + 0.42), X)
        W = x1 - x0
        g = Polygon([(0, 8.2), (0, eave), (W / 2, ridge), (W, eave), (W, 8.2)])
        g = g.difference(shapely.union_all([rect(W / 2 - 5.6 + k * 3.9, 9.6, W / 2 - 5.6 + k * 3.9 + 3.2, 12.6) for k in range(3)]))
        m.cut(g, f.O, f.U, UP, 0.05, CLADDING, OXIDE, field=F, us=[W / 4, W / 2, W * 3 / 4], vs=[eave], rough=0.2)
        for x in (x0 + W * 0.26, x0 + W * 0.74):
            m.girder(vec(x, -0.3, z1 + 0.1), vec(x, eave, z1 + 0.1), 0.5, 0.34, IRON, 0, up=X, solid=True)
        m.girder(vec(x0, 8.2, z1 + 0.1), vec(x1, 8.2, z1 + 0.1), 0.6, 0.34, IRON, 0)
        # Travelling crane with the ladle still on its hook.
        zc = z0 + 24.0
        for s in (-1, 1):
            m.girder(vec(x0 + 0.7, 10.45, zc + s * 1.1), vec(x1 - 0.7, 10.45, zc + s * 1.1), 1.1, 0.42, RIVETED, OCHRE, solid=True)
            for x in (x0 + 0.7, x1 - 0.7):
                m.wheel(vec(x, 10.1, zc + s * 1.7), X, 0.34, 0.16, 0, CAST, 0, rim=0.1, hub=0.3, sides=16)
        t = vec(xc - 3.5, 11.2, zc)
        m.box(t + UP * 0.35, (2.6, 0.7, 2.7), RIVETED, OCHRE, solid=True)
        m.pipe([t + vec(-0.9, 1.1, -0.9), t + vec(-0.9, 1.1, 0.9)], 0.42, CAST, 0, 14)
        lad = t - UP * 6.6
        for s in (-1, 1):
            m.rod([t + vec(0, 0, s * 0.35), lad + vec(0, 1.2, s * 0.35)], 0.03, IRON, 0, 5)
            m.bar(lad + vec(0, 1.0, s * 1.55), lad + vec(0, -1.6, s * 1.62), 0.16, 0.2, CAST, 0, up=X)
        m.bar(lad + vec(0, 1.1, -1.7), lad + vec(0, 1.1, 1.7), 0.3, 0.34, CAST, 0, solid=True)
        ladle(m, lad - UP * 2.9, 0.0)
        ladle(m, vec(xc + 7.4, 0.28, z0 + 31.0), 0.25, tilt=62)
        m.anchor(t + UP * 0.4)
        m.anchor(vec(xc, eave - 0.1, z0 + step * 4))
        m.anchor(vec(xc, eave - 0.1, z0 + step * 2))
        # Way up to the crane, on a column of the west side.
        zl = z0 + step * 3 + 0.9
        m.ladder(vec(x0 + 1.32, 0.3, zl), vec(x0 + 1.32, 9.9, zl), X, 0.5, OCHRE, cage=False)
        for s in (-1, 1):
            for y in (3.0, 6.4):
                m.bar(vec(x0 + 0.1, y, zl + s * 0.25), vec(x0 + 1.32, y, zl + s * 0.25), 0.06, 0.08, IRON, 0, caps=False)
        m.floor(rect(x0 + 0.3, z0, x0 + 1.27, z1), 9.84, 0.05, GRATE, 0, back=GRATE, zs=[z0 + step * k for k in range(1, bays)])
        for p, q in ((z0, zc - 2.0), (zc + 2.0, z1)):
            for u0, u1 in ((p, min(q, zl - 0.45)), (max(p, zl + 0.45), q)):
                if u1 > u0 + 0.3:
                    m.rail([vec(x0 + 1.24, 9.84, u0), vec(x0 + 1.24, 9.84, u1)], tint=OCHRE)
    # Floor: casting runners in the sand, plates over them.
    runners = [rect(xc - 0.55, z0 - 4.0, xc + 0.55, z1 - 9)]
    for k in range(9):
        z = z0 + 5.0 + k * 3.1
        runners.append(rect(xc - 9.0, z, xc - 0.5, z + 0.7) if k % 2 else rect(xc + 0.5, z, xc + 9.0, z + 0.7))
    trench = shapely.union_all(runners)
    b.slab(rect(x0 + 0.1, z0 - 1.2, x1 - 0.1, z1).difference(trench), 0.26, 0.5, top=(CONCRETE, 0), field=False, us=[x0 + 8.7, x0 + 17.3], zs=[z0 + step * k for k in range(1, bays)], rebar=0, chips=0.5)
    b.slab(trench.buffer(0.1), -0.12, 0.3, top=(RUBBLE, 0), field=False, rebar=0, chips=0, solid=True)
    # Brick base of the long walls.
    for x, s in ((x0 - 0.5, -1), (x1 + 0.5, 1)):
        f = Flat(vec(x, 0, z0) if s < 0 else vec(x, 0, z1), Z * -s)
        gaps = [rect(step * k + 1.7, -1, step * k + 5.5, 3.0) for k in ((1, 4) if s < 0 else (0, 4))]
        m.plate(rect(0, -0.5, bays * step, 3.2).difference(shapely.union_all(gaps)), f.O, f.U, UP, 0.42, BRICK, field=F, us=np.arange(step, bays * step, step), chips=0.5)
    # Heaps, pigs of iron, and the trees that took the place.
    h = m.heap((xc - 8.0, z1 - 7.0), (6.0, 6.5), 1.7, RUBBLE, seed=5)
    b.debris(h, (xc - 8.0, z1 - 7.0), 6.0, 26, layers=(BRICK, CONCRETE, SECTION))
    h2 = m.heap((x1 - 4.0, z0 + 12.0), (4.5, 5.0), 1.3, RUBBLE, seed=8)
    b.debris(h2, (x1 - 4.0, z0 + 12.0), 4.5, 16, layers=(BRICK, CONCRETE, SECTION))
    with m.steel():
        for k in range(34):
            q = vec(xc + 5.2 + (k % 6) * 0.62, 0.36 + (k // 12) * 0.2, z0 + 20.0 + (k // 6 % 2) * 1.3)
            m.bar(q, q + Z * 1.15, 0.3, 0.19, CAST, 0, wear=0.6)
        m.collide_box(vec(xc + 6.8, 0.6, z0 + 21.2), X, UP, Z, vec(1.9, 0.35, 1.3))
    for x, z, s in ((xc - 5.5, z0 + 13.0, 0.95), (xc + 6.0, z0 + 25.5, 1.1), (xc - 6.5, z1 - 4.5, 0.85), (xc + 3.0, z1 - 3.0, 0.7), (x1 - 3.2, z0 + 11.5, 0.75)):
        m.tree(vec(x, 0.2, z), s)
    for x, z, s in ((xc - 9.5, z0 + 6, 1.0), (xc + 9, z0 + 17, 0.9), (xc - 3, z0 + 33, 1.0), (xc + 8.5, z1 - 6, 1.1), (x0 + 2.2, z0 + 20, 0.8)):
        m.bush(vec(x, 0.26, z), s)
    m.garden(vec(xc - 6.0, 0.3, z0 + 26.0), 4.5, 6.0, 0.7)
    m.garden(vec(xc + 6.5, 0.3, z0 + 9.0), 4.0, 4.0, 0.7)
    # The roof has turned to meadow; vines fall from its eaves, inside and out.
    slope = (ridge - eave) / (xc - x0)
    for s in (-1, 1):
        for f in np.arange(0.10, 0.99, 0.085):
            for z in np.arange(z0 + 1.6, z1 - 1.0, 3.2):
                p = vec(xc + s * (xc - x0) * f, ridge + 0.42 - (xc - x0) * f * slope, z)
                if F(p, 0.0)[0] > 0.9 and m.rng.random() < 0.62:
                    m.meadow(p, 0.55, 1.6, m.rng.uniform(0.55, 1.15))
        m.fringe(vec(xc + s * (xc - x0 + 0.5), eave - 0.1, z0 + 0.5), vec(xc + s * (xc - x0 + 0.5), eave - 0.1, z1 - 0.5), X * s, 5.5, 0.62, 0.35)
        m.fringe(vec(xc + s * (xc - x0 - 0.7), 9.0, z0 + 1), vec(xc + s * (xc - x0 - 0.7), 9.0, z1 - 1), -X * s, 4.0, 0.8, 0.45)
    m.fringe(vec(xc - 5.0, ridge - 2.6, z0 + 14.5), vec(xc + 5.0, ridge - 2.6, z0 + 14.5), Z, 5.0, 0.6, 0.3)
    m.fringe(vec(x0 + 1, 8.0, z1 + 0.4), vec(x1 - 1, 8.0, z1 + 0.4), Z, 3.4, 0.6, 0.35)
    m.leaves(vec(x0 - 0.5, 5.6, z0 + 16.0), -X, Z, 2.4, 5.8)
    m.leaves(vec(x0 - 0.5, 4.0, z0 + 34.0), -X, Z, 1.8, 4.2)
    m.leaves(vec(x0 + 4.0, 7.2, z1 + 0.5), Z, X, 1.5, 7.0)
    m.leaves(vec(x1 - 3.6, 6.0, z1 + 0.5), Z, X, 1.3, 6.0)
    m.climb(vec(x1 + 0.47, 6.4, z0 + step * 3 + 3.6), X, -Z, 1.7, 6.6, "ivy")
    for kind, p in (("mushroom", (xc - 6.2, 0.27, z0 + 14.6)), ("mushroom", (xc + 5.0, 0.27, z0 + 26.4)), ("copper", (xc + 4.4, 0.27, z0 + 20.0)), ("herb", (xc - 7.0, 0.27, z1 - 14.0)), ("copper", (xc + 8.6, 0.27, z0 + 32.0))):
        m.pick(kind, *p)
    m.spot("cast", vec(xc, 0.3, z0 + 3.0))
    m.foot(x0 - 1, z0 - 1, x1 - x0 + 2, bays * step + 2)


def ladle(m, p, yaw, tilt=0.0):
    """Casting ladle, standing on p (or lying, tilted)."""
    p = np.asarray(p, float)
    ax = rot(UP, yaw) @ X
    up = rot(ax, np.radians(tilt)) @ UP
    base = p + UP * (1.0 * np.sin(np.radians(tilt)))
    m.lathe(base, [(0.01, 0), (0.95, 0), (1.05, 0.12), (1.3, 2.3), (1.42, 2.32), (1.42, 2.5), (1.14, 2.5), (0.95, 0.5), (0.01, 0.42)], CAST, 0, 26, axis=up)
    for s in (-1, 1):
        z = np.cross(ax, up)
        m.lathe(base + up * 1.5 + z * s * 1.15, [(0.3, 0), (0.3, 0.12), (0.17, 0.14), (0.17, 0.55), (0.24, 0.55), (0.24, 0.62), (0.01, 0.62)], CAST, 0, 14, axis=z * s)
    m.collide_box(base + up * 1.25, ax, up, np.cross(ax, up), vec(1.1, 1.25, 1.1))


def cabin(b, o, w, d, tint=TEAL):
    """Control room on a platform; o = corner of its floor. Returns the top of its desk."""
    m = b.m
    x0, y, z0 = o
    H = 2.6
    sides = [(Flat(vec(x0, y, z0 + d), X), w), (Flat(vec(x0 + w, y, z0), -X), w), (Flat(vec(x0 + w, y, z0 + d), -Z), d), (Flat(vec(x0, y, z0), Z), d)]
    with m.steel():
        for i, (f, W) in enumerate(sides):
            poly = rect(0, 0, W, H)
            n = max(1, int((W - 0.5) / 1.25))
            gaps = [rect(0.3 + k * (W - 0.6) / n + 0.06, 0.95, 0.3 + (k + 1) * (W - 0.6) / n - 0.06, 2.15) for k in range(n)]
            if i == 1:
                gaps = [rect(0.4, 0.02, 1.3, 2.1), rect(1.7, 0.95, W - 0.3, 2.15)]
            m.cut(poly.difference(shapely.union_all(gaps)), f.O, f.U, UP, 0.06, PAINT, tint, back=PAINT, back_tint=CREAM)
            for g in gaps:
                m.loop(f, g, 0.03, IRON, 0, 0.03)
                if g.bounds[1] > 0.5:
                    b.glass(f, *g.bounds, 0.03, state=m.rng.uniform(0.1, 0.9))
        m.floor(rect(x0 - 0.35, z0 - 0.35, x0 + w + 0.35, z0 + d + 0.35), y + H + 0.1, 0.1, RIVETED, tint)
        with m.steel(120):
            for k in range(3):
                q = vec(x0 + 0.55, y + 0.5, z0 + 0.8 + k * (d - 1.6) / 2)
                m.box(q, (0.6, 1.0, (d - 1.2) / 2 - 0.05), PAINT, SAGE, wear=0.4)
                m.lathe(q + vec(0.1, 0.62, 0), [(0.13, 0), (0.13, 0.08), (0.01, 0.1)], BRASS, 0, 14, axis=vec(0.6, 0.8, 0))
                for s in (-0.25, 0.25):
                    m.rod([q + vec(0.1, 0.5, s), q + vec(0.22, 0.95, s)], 0.016, CAST, 0, 5)
        m.collide_box(vec(x0 + 0.55, y + 0.5, z0 + d / 2), X, UP, Z, vec(0.3, 0.5, d / 2 - 0.3))
    m.garden(vec(x0 + w / 2, y + H + 0.12, z0 + d / 2), w / 2, d / 2, 0.8)
    return vec(x0 + 0.6, y + 1.02, z0 + d / 2 + 0.55)


def fonderie(out):
    m = Works(61)
    with m.steel():
        furnace(m)
        tower(m)
        hoist(m)
        wild_tower(m)
    b = Hall(62)
    b.m = m
    y = LEVELS[2]
    m.spot("relic", cabin(b, vec(C[0] - 8.6, y + 0.01, C[2] - 8.6), 3.6, 3.2))
    for k, x, z, s in ((1, 7.4, 7.9, 0.62), (3, -8.2, 3.4, 0.72), (6, 7.6, 7.2, 0.8), (6, -7.8, -7.6, 0.6), (4, 8.0, -8.0, 0.55), (0, -8.4, 5.6, 0.6), (5, 2.0, 8.8, 0.52), (2, 8.2, 8.4, 0.5)):
        m.tree(vec(C[0] + x, LEVELS[k], C[2] + z), s)
    for k, x, z, s in ((0, 5.0, -8.8, 1.0), (1, -8.8, -7.0, 0.9), (2, -3.0, 8.9, 0.9), (3, 8.6, 5.0, 0.8), (4, -8.4, 8.2, 1.0), (5, -8.6, -3.0, 0.9), (6, 3.0, -8.4, 0.9)):
        m.bush(vec(C[0] + x, LEVELS[k], C[2] + z), s)
    m.glow(vec(C[0] - 6.8, y + 1.5, C[2] - 7.0), 0.5, 5.0)
    for kind, p in (("copper", (C[0] + 8.4, LEVELS[1] + 0.02, C[2] - 8.0)), ("honey", (C[0] - 8.4, LEVELS[3] + 0.02, C[2] - 8.2)), ("copper", (C[0] + 7.8, LEVELS[4] + 0.02, C[2] + 7.4)), ("honey", (C[0] - 7.4, LEVELS[6] + 0.02, C[2] + 7.4)), ("crystal", (C[0] - 8.6, LEVELS[0] + 0.02, C[2] + 8.2))):
        m.pick(kind, *p)
    m.foot(C[0] - 11, C[2] - 11, 25, 22)
    m.finish(out, "fourneau", rays=36, ground=True)

    m = Works(63)
    with m.steel():
        stoves(m)
        stacks(m)
        gasworks(m)
        water_tower(m)
    for kind, p in (("herb", (-22.2, float(Land("fonderie")(-22.2, -24.0)) - Land("fonderie").y + 0.02, -24.0)), ("copper", (-12.6, 28.42, -27.0)), ("mushroom", (30.0, 0.0, -26.0)), ("herb", (44.0, 0.0, 3.0))):
        m.pick(kind, *p)
    m.foot(-32, -37, 39, 15)
    m.foot(32, -25.5, 10.5, 11)
    m.foot(44, -8, 8, 8)
    m.foot(-47.6, -40.6, 9.2, 9.2)
    m.foot(-52.4, 14.6, 10.8, 10.8)
    m.finish(out, "cowpers", rays=32, ground=True)

    b = Hall(64)
    hall(b)
    b.m.finish(out, "coulee", rays=36, ground=True)
    fonderie_far(out)


def fonderie_far(out):
    m = Works(5)
    with m.steel():
        m.lathe(C, [(5.6, 0), (6.5, 13.5), (4.3, 34.0), (4.3, 38.0), (1.9, 43), (2.4, 51), (0.01, 51.5)], RIVETED, BROWN, 12)
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.bar(C + vec(sx * 9.4, 0, sz * 9.4), C + vec(sx * 9.4, 53, sz * 9.4), 0.7, 0.7, IRON, 0, up=X)
            m.bar(C + vec(sx * 3.2, 40, 0), C + vec(sx * 3.2, 65, 0), 1.7, 1.7, RIVETED, 0, up=X)
        for y in LEVELS:
            m.box(C + UP * (y - 0.35), (21, 0.7, 21), IRON, 0)
        m.bar(C + vec(-4, 59, 0), C + vec(6, 59, 0), 2.4, 2.4, RIVETED, 0)
        m.bar(C + vec(6, 59.0, 0), vec(37, 24, -20), 2.7, 2.7, RIVETED, 0)
        m.bar(vec(-54, 0, C[2]), vec(12, 51.5, C[2]), 4.0, 2.0, IRON, 0)
        for x in (-37.0, -20.5, -6.0):
            m.bar(vec(x, 0, C[2]), vec(x, (x + 54) * 0.78, C[2]), 4.0, 0.7, IRON, 0, up=X)
        for x, t in ((-27.0, GREY), (-17.4, SAGE), (-7.8, GREY), (1.8, CREAM)):
            m.lathe(vec(x, 0, -31.5), [(3.7, 0), (3.7, 29), (2.6, 30.9), (0.01, 31.7)], RIVETED, t, 12)
        m.lathe(vec(37, 0, -20), [(1, 4), (4.6, 9.4), (4.6, 17), (1.5, 21.6)], RIVETED, 0, 10)
        m.lathe(vec(48, 0, -4), [(3.5, 0), (3.5, 23), (1.0, 26)], RIVETED, SAGE, 10)
        m.lathe(vec(41, 0, -40), [(1.8, 0), (1.5, 6), (1.5, 58)], RIVETED, OXIDE, 8)
        w = vec(-47.0, 0, 20.0)
        for x in (-1, 1):
            for z in (-1, 1):
                m.bar(w + vec(x * 4.6, 0, z * 4.6), w + vec(x * 2.9, 25, z * 2.9), 0.55, 0.55, IRON, 0, up=X)
        m.lathe(w + UP * 25, [(0.01, -1.9), (4.7, 0.5), (4.7, 6.6), (0.9, 9.1), (0.01, 10.8)], RIVETED, 0, 12)
        m.box((14, 6.5, 22.8), (26.8, 13, 43.2), CLADDING, OXIDE)
        for s in (-1, 1):
            m.panel(vec(14, 19.1, 1.0) if s < 0 else vec(14, 19.1, 44.6), Z if s < 0 else -Z, unit(vec(s * 13, -5.6, 0)), 43.6, 14.2, ZINC, 0, 0.1)
    with m.on("wall"):
        m.lathe(vec(-43, 0, -36), [(3.9, 0), (3.5, 6), (2.05, 66), (2.6, 68), (2.6, 69), (0.01, 69)], BRICK, 15, 12)
        m.lathe(vec(-31, 0, -46), [(3.0, 0), (2.5, 27), (0.01, 27)], BRICK, 15, 10)
    m.finish(out, "fonderie_loin", rays=16, ground=True, cell=0)


MODELS = {"fonderie": fonderie}

if __name__ == "__main__":
    run(MODELS)
