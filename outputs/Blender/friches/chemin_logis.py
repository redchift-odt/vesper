"""« L'Entre-deux », the hunter's own home.   python chemin_logis.py models <raw folder> [name ...]

A houseboat moored on the canal of Le Refuge, east side, a few steps from the lute maker: one goes down from the quay by
a stair, or straight on to its roof. One room, a stove, a bed under a round window that looks at the Pont de Pierre,
three tall windows on the water. Shelves, frames and rack wait empty; plus/logis.gd fills them as the hunter lives.
Belongs to that addition only: nothing in the village knows about it.

Axes inside at(AT, YAW): x along the boat (+x south, the bow), z towards the middle of the canal, -z the quay.
Heights are those of the world: water -1.6, quay 1.06, floor of the room -1.50, deck on the roof 0.80.
"""
import math

import numpy as np
import shapely

import village_kit as V
from chemin_kit import Lieu, X, Z
from ruinlib import UP, rot, unit, vec
from village_kit import TAU, main
from village_quays import EDGE, QUAY, WATER, bank
from village_rooms import bed, bench, cushion, dried_herbs, jars, rug, shelves, table

MOOR = 462.7                                     # where it lies along the canal (z of the world)
HALF = 1.95                                      # half its beam
_p, YAW = bank(MOOR, EDGE - 0.17 - HALF, 0.0)
AT = (round(float(_p[0]) + 30.0, 2), round(float(_p[2]) + 420.0, 2))      # x, z of the world: what logis.gd gives as `at`
T = lambda p: rot(UP, YAW) @ np.asarray(p, float)

FLOOR, CEIL, ROOF = -1.50, 0.70, 0.80
A, B = -3.2, 3.9                                 # north and south walls of the cabin
WALL = 1.85                                      # its sides, from the middle
L0, L1 = -5.4, 5.5                               # stern and bow
WINDOWS = ((-2.10, 1.45), (-0.15, 1.45), (1.75, 1.45), (3.28, 0.80))
SILL, HIGH = -0.62, 1.14
HULL, BAND, WOOD, FRAME = V.PETROL, V.CREAM, V.HONEY, V.FIR


def half(x):
    """Half width of the deck at x: bluff at both ends."""
    q = max(0.0, abs(x) - 3.3) / (2.1 if x < 0 else 2.2)
    return HALF * math.sqrt(max(0.0, 1.0 - min(1.0, q) ** 3.2))


def sheer(x):
    return -0.86 + 0.34 * (abs(x) / 5.4) ** 3


def coque(out):
    """Hull, decks, stair, cabin seen from outside, terrace on the roof."""
    m = Lieu(4101)
    r = m.rng
    with m.at((0, 0, 0), YAW):
        # Planking: smooth sides, a rubbing strake, a painted band.
        t = np.linspace(-math.pi / 2, math.pi / 2, 41)
        xs = np.array([(-L0 if q < 0 else L1) * math.copysign(abs(math.sin(q)) ** 0.85, q) for q in t])
        side = lambda x, v, s, o=0.0: vec(x * (1 - 0.05 * (1 - v)), -2.35 + (sheer(x) + 2.35) * v, s * max(0.0, half(x) * (0.86 + 0.14 * math.sqrt(v)) - o))
        for s in (-1, 1):
            for v0, v1, tint in ((0.0, 0.70, HULL), (0.70, 0.76, V.SAFFRON), (0.76, 1.0, BAND)):
                P = np.array([[side(x, v, s) for x in xs] for v in np.linspace(v0, v1, 4 if tint == HULL else 2)])
                n = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)).reshape(-1, 3)).reshape(P.shape)
                n = np.where((n[..., 2:] * s + n[..., :1] * np.sign(P[..., :1]) * 0.6) < 0, -n, n)
                m._grid(P, n, V.PAINT, tint, 0.3)
            Q = np.array([[side(x, v, s, 0.07) for x in xs] for v in (0.42, 1.0)])          # inside of the bulwark
            n = np.zeros_like(Q)
            n[..., 2] = -s
            m._grid(Q, n, V.PLANK, V.HONEY, 0.3)
            rail = [side(x, 1.0, s) + UP * 0.02 for x in xs]
            for a, b in zip(rail[:-1], rail[1:]):
                m.beam(a, b + unit(b - a) * 0.01, 0.15, 0.06, WOOD, bevel=0.015, jitter=0)
            belt = [side(x, 0.73, s) for x in xs]
            for a, b in zip(belt[:-1], belt[1:]):
                m.beam(a, b + unit(b - a) * 0.01, 0.07, 0.09, V.UMBER, bevel=0.02, jitter=0)
            for a, b in zip(rail[:-1:2], rail[2::2]):
                q = (a + b) / 2
                d = unit((b - a) * [1, 0, 1])
                m.collide_box(q - UP * 0.75, d, UP, np.cross(d, UP), vec(np.linalg.norm(b - a) / 2, 0.80, 0.07))
        # Rudder, tiller.
        m.cube((L0 - 0.16, -1.35, 0), (0.42, 1.75, 0.07), V.PAINT, BAND, bevel=0.02)
        m.cube((L0 - 0.20, -0.42, 0), (0.34, 0.16, 0.12), V.OAK, V.UMBER, bevel=0.03)
        m.beam((L0 - 0.2, -0.34, 0), (L0 + 0.62, -0.18, 0.35), 0.06, 0.07, WOOD)
        # Bow: deck, bitts, coiled rope, anchor.
        fore = shapely.Polygon([(x, s * (half(x) - 0.05)) for s, xx in ((1, np.linspace(B, L1 - 0.05, 9)), (-1, np.linspace(L1 - 0.05, B, 9))) for x in xx]).buffer(0)
        m.slab(shapely.affinity.scale(fore, 1, -1, origin=(0, 0)), -0.88, 0.05, (V.OAK, V.SILVER), None)
        for s in (-1, 1):
            m.cube((4.75, -0.62, s * 0.22), (0.13, 0.50, 0.13), V.OAK, V.UMBER, bevel=0.02)
        m.beam((4.75, -0.52, -0.45), (4.75, -0.52, 0.45), 0.08, 0.10, V.UMBER)
        a = np.linspace(0, TAU * 3.2, 60)
        m.tube(np.stack([4.45 + np.cos(a) * (0.15 + 0.012 * a), -0.855 + 0.018 * (a % TAU) / TAU + 0.0 * a, 0.95 + np.sin(a) * (0.15 + 0.012 * a)], 1), 0.018, V.FLAX, V.LINEN, 5)
        # Moorings, fenders.
        for (x, z), q in (((4.75, -0.25), 5.35), ((-4.95, -0.9), -6.3)):
            p0, p1 = vec(x, -0.55, z), vec(q, QUAY - 0.55, -HALF - 0.30)
            k = np.linspace(0, 1, 11)
            m.tube(np.stack([p0 * (1 - u) + p1 * u - UP * 0.16 * 4 * u * (1 - u) for u in k]), 0.020, V.FLAX, V.LINEN, 6)
        m.cube((-4.95, -0.66, -0.95), (0.13, 0.34, 0.13), V.OAK, V.UMBER, bevel=0.02)
        for x in (-2.6, 0.2, 3.0):
            for s in (-1, 1):
                c = vec(x, -1.12, s * (HALF + 0.075))
                m.turned(c - UP * 0.17, [(0.001, 0), (0.06, 0.03), (0.088, 0.10), (0.092, 0.17), (0.088, 0.24), (0.06, 0.31), (0.001, 0.34)], V.FLAX, V.LINEN, 9)
                m.tube([c + UP * 0.16, c + vec(0, 0.36, -s * 0.05)], 0.010, V.FLAX, V.LINEN, 4)

        # Well at the stern: boards, the stair from the quay, logs, a tub with oars.
        for i in range(10):
            x = -5.05 + i * 0.205
            w = min(half(x) - 0.12, half(x + 0.1) - 0.12)
            m.cube((x, FLOOR - 0.025, 0), (0.195, 0.05, 2 * w), V.OAK, V.SILVER, bevel=0.008, jitter=0.003, grain=2)
        m.collide_box(vec(-4.2, FLOOR - 0.06, 0), X, UP, Z, vec(1.05, 0.06, 1.85))
        m.stairs((-4.60, FLOOR, 0.72), (-4.60, QUAY + 0.01, -HALF - 0.13), 1.14, V.UMBER, rail=None, riser=0.20)
        for x, tint in ((-5.15, V.UMBER), (-4.05, V.UMBER)):
            foot = 0.72 if x < -4.5 else 0.22       # shorter on the side of the door: one turns there
            m.railing((x, FLOOR + 0.05 + (0.72 - foot) * 0.962, foot), (x, QUAY + 0.05, -HALF + 0.02), "croix", tint)
        for k in range(16):                      # firewood under the stair
            y, z = divmod(k, 6)
            m.log((-4.92, FLOOR + 0.07 + y * 0.115, -1.32 + z * 0.13 + 0.06 * (y % 2)), (-4.26, FLOOR + 0.07 + y * 0.115, -1.32 + z * 0.13 + 0.06 * (y % 2)), 0.058, V.OAK, (V.UMBER, V.HONEY, V.SILVER)[k % 3], 7, 0.02, False)
        for k in range(3):                       # rungs for swimmers
            m.cube((-3.85, -1.70 + k * 0.28, HALF - 0.02), (0.42, 0.05, 0.14), V.OAK, V.UMBER, bevel=0.012)
        m.note("climb", p=vec(-3.85, -1.45, HALF - 0.03), n=Z, x=X, w=0.55, h=1.05)

        # Cabin walls: varnished boards, painted frames.
        top = CEIL + 0.02
        holes = [V.opening(x - A, SILL, w, HIGH, 0.34) for x, w in WINDOWS]
        skin = (V.PLANK, WOOD)
        lining = (V.LIME, V.CHALK)
        m.wall(shapely.box(0, FLOOR - 0.05, B - A, top).difference(shapely.union_all(holes)), (A, 0, WALL), X, UP, 0.07, skin, lining, (V.PAINT, FRAME))
        m.wall(shapely.box(0, FLOOR - 0.05, B - A, top), (B, 0, -WALL), -X, UP, 0.07, skin, lining)
        door = V.opening(0.75 + WALL, FLOOR, 0.95, 1.95, 0.30)
        m.wall(shapely.box(0, FLOOR - 0.05, 2 * WALL, top).difference(door), (A, 0, -WALL), Z, UP, 0.07, skin, lining, (V.PAINT, FRAME))
        eye = shapely.Point(WALL - 0.72, -0.12).buffer(0.42, 10)
        m.wall(shapely.box(0, FLOOR - 0.05, 2 * WALL, top).difference(eye), (B, 0, WALL), -Z, UP, 0.07, skin, lining, (V.PAINT, FRAME))
        for x in (A, B):
            for s in (-1, 1):
                m.beam((x, -1.0, s * WALL), (x, top, s * WALL), 0.12, 0.12, FRAME, V.PAINT, jitter=0)
        for y in (-0.80, top - 0.05):
            m.beam((A, y, WALL + 0.02), (B, y, WALL + 0.02), 0.05, 0.10, FRAME, V.PAINT, jitter=0)
        for x, w in WINDOWS:
            window(m, x, w)
        for x, k in ((-1.12, "a"), (0.80, "c"), (2.68, "b")):       # flowers on the rail, between the windows
            m.part("jardiniere_" + k, (x, -0.80, WALL + 0.13), 0.0, V.MADDER, 0.55)
        # Round window over the bed.
        k = np.linspace(0, TAU, 25)
        m.tube(np.stack([0 * k + B + 0.02, -0.12 + 0.43 * np.sin(k), 0.72 + 0.43 * np.cos(k)], 1), 0.040, V.BRASS, V.METAL, 8)
        m.tube(np.stack([0 * k + B - 0.08, -0.12 + 0.43 * np.sin(k), 0.72 + 0.43 * np.cos(k)], 1), 0.030, V.BRASS, V.METAL, 6)
        m.quad([(B - 0.03, -0.52, 1.12), (B - 0.03, -0.52, 0.32), (B - 0.03, 0.28, 0.32), (B - 0.03, 0.28, 1.12)], "glass")
        for a in (0, math.pi / 2):
            d = vec(0, math.sin(a), math.cos(a)) * 0.42
            m.beam(vec(B - 0.03, -0.12, 0.72) - d, vec(B - 0.03, -0.12, 0.72) + d, 0.028, 0.03, FRAME, V.PAINT, up=X, jitter=0)
        # Door, folded back against the wall; its little lantern.
        m.door((A - 0.03, FLOOR, 0.75), 0.93, 1.93, 0.30, V.MADDER, -math.pi / 2, -2.86, glazed=True)
        for z in (0.24, 1.26):
            m.beam((A - 0.03, FLOOR, z), (A - 0.03, 0.42, z), 0.09, 0.07, FRAME, V.PAINT, up=X, jitter=0)
        m.beam((A - 0.05, 0.50, 0.15), (A - 0.05, 0.50, 1.35), 0.10, 0.14, FRAME, V.PAINT, up=X, jitter=0)
        m.tube([(A, 0.52, 1.52), (A - 0.32, 0.56, 1.52)], 0.012, V.IRON)
        m.part("lanterne", (A - 0.31, 0.54, 1.52), 0.2, 0, 0.8)
        m.lamp((A - 0.42, 0.22, 1.42), 1.0)
        m.part("pot_b", (-3.42, FLOOR, 1.50), 0.4, 0, 0.8)

        # Roof: a deck of its own, level with the quay, open in the middle for the skylight.
        z0, z1, x0, x1 = -HALF - 0.06, HALF + 0.05, A - 0.38, B + 0.32
        sky = (0.15, 1.65, -0.52, 0.52)
        n = 21
        for i in range(n):
            z = z0 + (z1 - z0) * (i + 0.5) / n
            w = (z1 - z0) / n - 0.010
            runs = [(x0, sky[0]), (sky[1], x1)] if sky[2] - 0.08 < z < sky[3] + 0.08 else ([(x0, 0.35), (0.35, x1)] if i % 2 else [(x0, 2.2), (2.2, x1)])
            for a, b in runs:
                m.cube(((a + b) / 2, ROOF - 0.022, z), (b - a - 0.008, 0.044, w), V.OAK, V.SILVER, bevel=0.007, jitter=0.002, grain=0)
        for a, b, c, d in ((x0, x1, z0, sky[2]), (x0, x1, sky[3], z1), (x0, sky[0], sky[2], sky[3]), (sky[1], x1, sky[2], sky[3])):
            m.collide_box(vec((a + b) / 2, ROOF - 0.05, (c + d) / 2), X, UP, Z, vec((b - a) / 2, 0.05, (d - c) / 2))
        for z in (z0, z1):                       # scalloped edge
            m.beam((x0, ROOF - 0.06, z), (x1, ROOF - 0.06, z), 0.05, 0.13, FRAME, V.PAINT, jitter=0)
        for x in (x0, x1):
            m.beam((x, ROOF - 0.06, z0), (x, ROOF - 0.06, z1), 0.05, 0.13, FRAME, V.PAINT, jitter=0)
        skylight(m, sky)
        # Rails on the water side; the quay side stays open.
        w = z1 - 0.07
        m.railing((x0 + 0.08, ROOF, w), (x1 - 0.08, ROOF, w), "croix", V.UMBER)
        m.railing((x1 - 0.08, ROOF, w), (x1 - 0.08, ROOF, -0.55), "croix", V.UMBER)
        m.railing((x0 + 0.08, ROOF, w), (x0 + 0.08, ROOF, -0.55), "croix", V.UMBER)
        # Stovepipe.
        x, z = -0.10, -1.30
        m.turned((x, ROOF, z), [(0.17, 0), (0.17, 0.03), (0.10, 0.10), (0.065, 0.12), (0.065, 1.35), (0.075, 1.37), (0.075, 1.40)], V.COPPER, V.METAL, 12)
        m.turned((x, ROOF + 1.44, z), [(0.15, 0.0), (0.16, 0.03), (0.04, 0.16), (0.001, 0.20)], V.COPPER, V.METAL, 12)
        for a in (0.4, 2.5, 4.6):
            m.tube([(x + 0.06 * math.cos(a), ROOF + 1.36, z + 0.06 * math.sin(a)), (x + 0.12 * math.cos(a), ROOF + 1.47, z + 0.12 * math.sin(a))], 0.007, V.IRON, sides=4)
        m.collide_box(vec(x, ROOF + 0.7, z), X, UP, Z, vec(0.08, 0.7, 0.08))
        # Life on the roof: flowers along the rail, a rocking chair that looks at the canal, two posts and their lantern.
        m.part("jardiniere_a", (-2.55, ROOF, w - 0.16), 0.0, V.PETROL, 0.95)
        m.part("jardiniere_c", (1.95, ROOF, w - 0.16), 0.0, V.PETROL, 0.95)
        m.part("jardiniere_b", (x1 - 0.24, ROOF, 0.6), math.pi / 2, V.PETROL, 0.85)
        m.part("pot_a", (3.72, ROOF, -1.45), 0.3, 0, 0.95); m.part("pot_b", (3.32, ROOF, -1.62), 1.9, 0, 0.75)
        m.part("pot_a", (-3.22, ROOF, 1.45), 2.0, 0, 0.8)
        m.prop("berceuse", (-1.15, ROOF, 0.55), 0.25, 1.0, solid=0.7)
        m.prop("gueridon", (-0.42, ROOF, 0.95), 0.3, 0.8, solid=0.7)
        for p in ((x0 + 0.08, w), (x1 - 0.08, w)):
            m.turned((p[0], ROOF, p[1]), [(0.045, 0), (0.045, 1.0), (0.032, 1.1), (0.028, 2.35), (0.05, 2.38), (0.03, 2.46), (0.001, 2.52)], V.UMBER, V.OAK, 8)
        k = np.linspace(0, 1, 19)
        string = lambda u: vec(x0 + 0.08 + (x1 - x0 - 0.16) * u, ROOF + 2.36 - 0.62 * 4 * u * (1 - u), w)
        m.tube(np.stack([string(u) for u in k]), 0.007, V.FLAX, V.LINEN, 4)
        for i in range(7):
            m.part("lampion", string((i + 0.7) / 7.4), i * 0.9, 0, 0.62)
        for u in (0.2, 0.5, 0.8):
            m.lamp(string(u) - vec(0, 0.35, 0.05), 0.85)
        m.grow("but", (2.7, ROOF, 0.2), name="terrasse")
        m.grow("depart", (-3.7, FLOOR, 0.75))
        m.grow("marche", (-4.58, QUAY, -HALF - 0.45), yaw=0.0)
        m.grow("nom", (L0 + 0.02, -0.72, 0.0), yaw=-math.pi / 2)
        m.grow("nom", (0.8, -0.98, HALF + 0.03), yaw=0.0)
        m.grow("fumee", (x, ROOF + 1.7, z))
        m.note("anchors", p=vec(x1, ROOF + 2.4, w))
    m.finish(out, "coque", 40, False)


def window(m, x, w):
    """Tall window on the water: painted frame, small panes on top, a flower box outside."""
    y0, y1 = SILL, SILL + HIGH
    c, r, a = V.arch_of(w, 0.34)
    s = y1 - (r - c)
    for z, e in ((WALL + 0.012, 0.075), (WALL - 0.035, 0.05)):
        t = np.linspace(-a, a, 9)
        P = [vec(x + r * math.sin(q), s - c + r * math.cos(q), z) for q in t]
        for p, q in zip(P[:-1], P[1:]):
            m.beam(p, q, e, 0.045, FRAME, V.PAINT, up=Z, jitter=0, bevel=0.008)
        for k in (-1, 1):
            m.beam((x + k * w / 2, y0, z), (x + k * w / 2, s, z), e, 0.045, FRAME, V.PAINT, up=Z, jitter=0, bevel=0.008)
    top = lambda u: s - c + math.sqrt(max(0.0, r * r - u * u))
    n = 3 if w > 1 else 2
    for i in range(1, n):
        u = -w / 2 + w * i / n
        m.beam((x + u, y0, WALL - 0.035), (x + u, top(u), WALL - 0.035), 0.034, 0.04, FRAME, V.PAINT, up=Z, jitter=0, bevel=0.006)
    m.beam((x - w / 2, y0 + HIGH * 0.66, WALL - 0.035), (x + w / 2, y0 + HIGH * 0.66, WALL - 0.035), 0.034, 0.04, FRAME, V.PAINT, up=Z, jitter=0, bevel=0.006)
    m.cube((x, y0 - 0.02, WALL + 0.05), (w + 0.16, 0.045, 0.16), V.PAINT, FRAME, bevel=0.01)
    with m.into("wood"):
        m.cube((x, y0 - 0.02, WALL - 0.14), (w + 0.10, 0.04, 0.18), V.OAK, WOOD, bevel=0.012, grain=0)
    m.quad([(x - w / 2, y0, WALL - 0.035), (x + w / 2, y0, WALL - 0.035), (x + w / 2, y1, WALL - 0.035), (x - w / 2, y1, WALL - 0.035)], "glass")
    m.collide_box(vec(x, y0 + HIGH / 2, WALL - 0.035), X, UP, Z, vec(w / 2, HIGH / 2, 0.03))


def skylight(m, box):
    """Raised lantern of glass over the room: one sees the lamp from the quay."""
    x0, x1, z0, z1 = box
    y0, y1, y2 = CEIL, ROOF + 0.24, ROOF + 0.50
    for z, n in ((z0, -1), (z1, 1)):
        m.beam((x0, (y0 + y1) / 2, z), (x1, (y0 + y1) / 2, z), 0.05, y1 - y0, FRAME, V.PAINT, jitter=0)
        with m.into("wood"):
            m.quad([(x0, y0, z - n * 0.028), (x1, y0, z - n * 0.028), (x1, y1, z - n * 0.028), (x0, y1, z - n * 0.028)][::-1 if n > 0 else 1], "wood", V.LIME, V.CREAM)
        a, b = vec(0, y1, z), vec(0, y2, 0)
        q = [(x0, *a[1:]), (x1, *a[1:]), (x1, *b[1:]), (x0, *b[1:])]
        m.quad(q if n > 0 else q[::-1], "glass")
        for i in range(6):
            x = x0 + (x1 - x0) * i / 5
            m.beam(a + X * x, b + X * x, 0.045, 0.05, FRAME, V.PAINT, jitter=0)
    for x, n in ((x0, -1), (x1, 1)):
        m.beam((x, (y0 + y1) / 2, z0), (x, (y0 + y1) / 2, z1), 0.05, y1 - y0, FRAME, V.PAINT, jitter=0)
        with m.into("wood"):
            m.quad([(x - n * 0.028, y0, z0), (x - n * 0.028, y0, z1), (x - n * 0.028, y1, z1), (x - n * 0.028, y1, z0)][::-1 if n < 0 else 1], "wood", V.LIME, V.CREAM)
        g = [(x, y1, z0), (x, y1, z1), (x, y2, 0)]
        m.wall(shapely.Polygon([(p[2], p[1]) for p in g]), (x, 0, 0), Z * -n, UP, 0.04, (V.PLANK, WOOD), (V.PAINT, V.CREAM), solid=False) if n < 0 else m.wall(shapely.Polygon([(-p[2], p[1]) for p in g]), (x, 0, 0), -Z, UP, 0.04, (V.PLANK, WOOD), (V.PAINT, V.CREAM), solid=False)
    m.beam((x0 - 0.06, y2 + 0.02, 0), (x1 + 0.06, y2 + 0.02, 0), 0.09, 0.05, V.COPPER, V.METAL, jitter=0)
    m.collide_box(vec((x0 + x1) / 2, (y0 + y2) / 2 + 0.06, 0), X, UP, Z, vec((x1 - x0) / 2 + 0.03, (y2 - y0) / 2, (z1 - z0) / 2 + 0.03))


def faience(m, x, y, z):
    """Hand-painted tiles behind the stove, blue on cream, no two quite the same height; a wooden rail round them."""
    r = m.rng
    s, cols, rows = 0.140, 7, 10
    for i in range(cols):
        for j in range(rows):
            c = vec(x + (i - (cols - 1) / 2) * s, y + (j + 0.5) * s, z + r.uniform(-0.002, 0.002))
            plain = (i + j) % 2 == 0
            m.cube(c, (s - 0.006, s - 0.006, 0.014), V.LIME, V.IVORY if plain else V.CHALK, bevel=0.004)
            if plain:                            # four petals round a dot
                for a in range(4):
                    d = vec(math.cos(a * math.pi / 2 + math.pi / 4), math.sin(a * math.pi / 2 + math.pi / 4), 0)
                    m.turned(c + d * 0.034 + Z * 0.0075, [(0.020, 0), (0.016, 0.0012), (0.001, 0.0016)], V.AZURE, V.LIME, 8, axis=Z)
                m.turned(c + Z * 0.0075, [(0.011, 0), (0.001, 0.002)], V.SAFFRON, V.LIME, 7, axis=Z)
            else:                                # corners
                for a in range(4):
                    d = vec(math.copysign(1, math.cos(a * math.pi / 2 + 0.5)), math.copysign(1, math.sin(a * math.pi / 2 + 0.5)), 0)
                    m.cube(c + d * 0.052 + Z * 0.0075, (0.022, 0.022, 0.002), V.LIME, V.NIGHT, bevel=0.0005, plain=True)
    w, h = cols * s / 2 + 0.02, rows * s
    for k in (-1, 1):
        m.beam((x + k * w, y, z), (x + k * w, y + h + 0.03, z), 0.045, 0.035, WOOD, up=Z, jitter=0)
    m.beam((x - w - 0.03, y + h + 0.02, z + 0.01), (x + w + 0.03, y + h + 0.02, z + 0.01), 0.05, 0.06, WOOD, up=UP, jitter=0)


def chambre(out):
    """The room: everything that is there on the first evening."""
    m = Lieu(4102)
    r = m.rng
    zi = WALL - 0.075                            # inner faces
    with m.at((0, 0, 0), YAW):
        m.rect_floor(A + 0.05, B - 0.05, -zi, zi, FLOOR, 0.08, (V.PARQUET, V.RAW), None, surf="wood", grid=1.0)
        # Ceiling: painted boards between beams, open under the skylight.
        with m.into("wood"):
            g = shapely.box(A, -WALL, B, WALL).difference(shapely.box(0.15, -0.52, 1.65, 0.52))
            m.wall(g, (0, CEIL, 0), X, Z, 0.05, (V.LIME, V.CREAM), solid=False, rim=False)
            for x in (-2.45, -1.55, -0.65, 0.09, 1.71, 2.6):
                m.beam((x, CEIL - 0.055, -zi), (x, CEIL - 0.055, zi), 0.10, 0.11, WOOD, jitter=0)
            # Wainscot in celadon, a moulding, battens above.
            for s in (1, -1):
                for x in np.arange(A + 0.10, B - 0.05, 0.155):
                    m.cube((x, FLOOR + 0.42, s * (zi - 0.008)), (0.150, 0.84, 0.016), V.LIME, V.CELADON, bevel=0.004, plain=True)
                m.beam((A + 0.05, FLOOR + 0.86, s * (zi - 0.02)), (B - 0.05, FLOOR + 0.86, s * (zi - 0.02)), 0.05, 0.05, WOOD, jitter=0)
                m.beam((A + 0.05, FLOOR + 0.05, s * (zi - 0.02)), (B - 0.05, FLOOR + 0.05, s * (zi - 0.02)), 0.10, 0.03, WOOD, jitter=0, up=UP)
            for x, n in ((A + 0.075, 1), (B - 0.075, -1)):
                for z in np.arange(-zi + 0.08, zi, 0.155):
                    if not (n > 0 and 0.22 < z < 1.28):
                        m.cube((x + n * 0.008, FLOOR + 0.42, z), (0.016, 0.84, 0.150), V.LIME, V.CELADON, bevel=0.004, plain=True)
                spans = [(-zi, 0.22), (1.28, zi)] if n > 0 else [(-zi, zi)]
                for a, b in spans:
                    m.beam((x + n * 0.02, FLOOR + 0.86, a), (x + n * 0.02, FLOOR + 0.86, b), 0.05, 0.05, WOOD, jitter=0)
        # Window seat by the door.
        with m.into("wood"):
            m.cube((-2.10, FLOOR + 0.21, zi - 0.24), (1.72, 0.42, 0.46), V.LIME, V.PETROL, bevel=0.012, solid=True)
            for k in (-1, 0, 1):
                m.cube((-2.10 + k * 0.56, FLOOR + 0.21, zi - 0.475), (0.48, 0.30, 0.012), V.LIME, V.PETROL, bevel=0.006)
                m.turned((-2.10 + k * 0.56, FLOOR + 0.27, zi - 0.482), [(0.012, 0), (0.02, 0.015), (0.001, 0.03)], V.BRASS, V.METAL, 8, axis=-Z)
            m.cube((-2.10, FLOOR + 0.46, zi - 0.24), (1.74, 0.09, 0.47), V.FELT, V.FIR, bevel=0.035)
        # Galley under the middle window: basin, jug, a pan on its hook.
        with m.into("wood"):
            m.cube((-0.15, FLOOR + 0.40, zi - 0.25), (1.50, 0.80, 0.46), V.LIME, V.PETROL, bevel=0.012, solid=True)
            m.cube((-0.15, FLOOR + 0.825, zi - 0.25), (1.58, 0.05, 0.52), V.OAK, WOOD, bevel=0.014, grain=0)
            for k in (-1, 0, 1):
                m.cube((-0.15 + k * 0.49, FLOOR + 0.41, zi - 0.486), (0.43, 0.64, 0.014), V.LIME, V.PETROL, bevel=0.006)
                m.turned((-0.15 + k * 0.49 + 0.15, FLOOR + 0.46, zi - 0.495), [(0.012, 0), (0.02, 0.015), (0.001, 0.03)], V.BRASS, V.METAL, 8, axis=-Z)
            m.turned((-0.50, FLOOR + 0.852, zi - 0.27), [(0.10, 0), (0.17, 0.05), (0.19, 0.11), (0.20, 0.115), (0.17, 0.09), (0.001, 0.03)], V.CREAM, V.METAL, 18)
        m.prop("cruche", (-0.16, FLOOR + 0.85, zi - 0.30), 0.6, 0.85, inside=True)
        m.prop("planche_pain", (0.32, FLOOR + 0.85, zi - 0.27), 0.2, 0.9, inside=True)
        m.prop("croissant", (0.30, FLOOR + 0.885, zi - 0.27), 0.9, 0.9, inside=True)
        # Table at the last window: where the notebook lies, under the lamp.
        table(m, 1.30, 0.72, 0.75, WOOD, (1.75, FLOOR, zi - 0.40), 0.0)
        m.prop("chaise_paille", (1.62, FLOOR, zi - 1.12), 0.15, 1.0, solid=0.6, inside=True)
        with m.into("wood"):
            y = FLOOR + 0.757
            m.cube((1.60, y + 0.012, zi - 0.42), (0.27, 0.022, 0.36), V.LEATHER, V.MADDER, x=unit(vec(1, 0, 0.18)), bevel=0.005)
            m.cube((1.60, y + 0.026, zi - 0.42), (0.24, 0.010, 0.33), V.PAPER, V.RAW, x=unit(vec(1, 0, 0.18)), bevel=0.002, plain=True)
            m.tube([(1.78, y + 0.012, zi - 0.30), (1.90, y + 0.012, zi - 0.44)], 0.006, V.HONEY, V.OAK, 5)
            m.turned((2.02, y, zi - 0.22), [(0.035, 0), (0.04, 0.03), (0.02, 0.05), (0.022, 0.07), (0.001, 0.07)], V.INK, V.METAL, 10)
        m.prop("compas", (2.18, y, zi - 0.48), 0.7, 1.0, inside=True)
        m.grow("table", (1.62, FLOOR + 0.95, zi - 0.45), yaw=0.0)
        # Its lamp hangs from the beam.
        m.tube([(1.71, CEIL - 0.10, zi - 0.62), (1.71, CEIL - 0.36, zi - 0.62)], 0.008, V.IRON, sides=4)
        m.part("lanterne@dedans", (1.71, CEIL - 0.34, zi - 0.62), 0.2, 0, 0.85)
        m.lamp((1.71, CEIL - 0.72, zi - 0.62), 0.95, True)
        # Stove on its stone, copper behind.
        x, z = -0.10, -1.30
        with m.into("wood"):
            m.cube((x, FLOOR + 0.02, z - 0.04), (0.95, 0.05, 0.98), V.STONE, V.RAW, bevel=0.012, solid=True)
            faience(m, x, FLOOR + 0.05, -zi + 0.030)
            c = vec(x, FLOOR + 0.05, z)
            for k in range(4):
                a = math.pi / 4 + k * math.pi / 2
                m.tube([c + vec(0.17 * math.cos(a), 0.16, 0.15 * math.sin(a)), c + vec(0.23 * math.cos(a), 0.0, 0.21 * math.sin(a))], 0.022, V.IRON, sides=6)
            m.cube(c + UP * 0.44, (0.44, 0.56, 0.40), V.METAL, V.IRON, bevel=0.035)
            m.cube(c + UP * 0.735, (0.50, 0.035, 0.46), V.METAL, V.IRON, bevel=0.012)
            m.cube(c + UP * 0.16, (0.50, 0.035, 0.46), V.METAL, V.IRON, bevel=0.012)
            for sx in (-1, 1):                   # frame of the glass door
                m.cube(c + vec(sx * 0.135, 0.46, 0.205), (0.035, 0.30, 0.02), V.METAL, V.BRASS, bevel=0.005)
            for y in (0.32, 0.60):
                m.cube(c + vec(0, y, 0.205), (0.30, 0.035, 0.02), V.METAL, V.BRASS, bevel=0.005)
            m.turned(c + vec(0.175, 0.46, 0.215), [(0.012, 0), (0.014, 0.03), (0.024, 0.04), (0.001, 0.06)], V.BRASS, V.METAL, 8, axis=Z)
            m.tube([c + UP * 0.74, c + UP * (CEIL - FLOOR - 0.04)], 0.062, V.IRON, sides=12, taper=1.0)
            m.turned(c + UP * 1.05, [(0.066, 0), (0.078, 0.01), (0.078, 0.035), (0.066, 0.045)], V.BRASS, V.METAL, 12)
            m.turned(c + vec(0.12, 0.752, 0.06), [(0.075, 0), (0.095, 0.03), (0.09, 0.10), (0.05, 0.14), (0.02, 0.15), (0.001, 0.17)], V.COPPER, V.METAL, 14)       # kettle
            m.tube([c + vec(0.20, 0.80, 0.06), c + vec(0.27, 0.87, 0.06)], 0.014, V.COPPER, sides=6)
            k = np.linspace(0, math.pi, 9)
            m.tube(np.stack([c[0] + 0.12 + 0.07 * np.cos(k), c[1] + 0.87 + 0.08 * np.sin(k), 0 * k + c[2] + 0.06], 1), 0.007, V.UMBER, V.OAK, 5)
            m.collide_box(c + UP * 0.40, X, UP, Z, vec(0.25, 0.40, 0.23))
            for k in range(7):
                m.log((-0.86, FLOOR + 0.07 + (k // 4) * 0.10, -1.62 + (k % 4) * 0.115 + 0.05 * (k // 4)), (-0.62, FLOOR + 0.07 + (k // 4) * 0.10, -1.60 + (k % 4) * 0.115 + 0.05 * (k // 4)), 0.05, V.OAK, (V.UMBER, V.HONEY)[k % 2], 7, 0.02, False)
        m.grow("poele", c + vec(0, 0.46, 0.17), yaw=0.0)
        m.lamp(c + vec(0, 0.42, 0.62), 0.45, True)
        # Sideboard, and over it two long shelves with nothing on them yet.
        with m.into("wood"):
            m.cube((-2.02, FLOOR + 0.42, -zi + 0.25), (1.80, 0.84, 0.42), V.LIME, V.PETROL, bevel=0.014, solid=True)
            m.cube((-2.02, FLOOR + 0.86, -zi + 0.25), (1.88, 0.045, 0.48), V.OAK, WOOD, bevel=0.014, grain=0)
            for k in range(4):
                q = -2.70 + k * 0.453
                m.cube((q, FLOOR + 0.36, -zi + 0.466), (0.40, 0.56, 0.014), V.LIME, V.CELADON, bevel=0.008)
                m.cube((q, FLOOR + 0.74, -zi + 0.466), (0.40, 0.13, 0.014), V.LIME, V.CELADON, bevel=0.008)
                m.turned((q, FLOOR + 0.74, -zi + 0.472), [(0.012, 0), (0.02, 0.015), (0.001, 0.03)], V.BRASS, V.METAL, 8, axis=Z)
            for y in SHELF:
                m.cube((-2.02, y - 0.018, -zi + 0.15), (1.94, 0.036, 0.29), V.OAK, WOOD, bevel=0.010, grain=0)
                for x in (-2.86, -2.02, -1.18):
                    k = np.linspace(0, math.pi / 2, 5)
                    m.tube(np.stack([0 * k + x, y - 0.24 + 0.21 * np.sin(k), -zi + 0.02 + 0.22 * (1 - np.cos(k))], 1), 0.014, V.IRON, sides=5)
        m.prop("lampe_huile", (-1.28, FLOOR + 0.885, -zi + 0.24), 0.4, 1.0, inside=True)
        m.lamp((-1.28, FLOOR + 1.25, -zi + 0.42), 0.50)
        # Picture rails: battens with brass hooks, the wall between them stays bare.
        with m.into("wood"):
            for y in (0.345, -0.01, -0.365):
                m.beam((0.62, y, -zi + 0.018), (2.62, y, -zi + 0.018), 0.022, 0.02, V.BRASS, V.METAL, jitter=0, bevel=0.004)
        # Low bookcase under the pictures.
        with m.at((1.62, FLOOR, -zi + 0.01), 0.0):
            shelves(m, 1.90, 0.74, 2, 0.27, WOOD, 0.35, 0.0, 0.25, False)
        # Bed, head to the stove, feet towards the water, under the round window.
        with m.at((B - 0.09, FLOOR, 0.72), -math.pi / 2):
            bed(m, 1.08, 1.98, WOOD, (V.TWEED, V.RAW), V.CHALK, False)
        m.prop("gueridon", (B - 0.36, FLOOR, -0.60), 0.4, 1.0, solid=0.7, inside=True)
        m.prop("bougeoir", (B - 0.36, FLOOR, -0.60), 0.4, 1.0, on="gueridon", inside=True)
        m.lamp((B - 0.45, -0.35, -0.50), 0.42)
        m.grow("lit", (B - 0.9, FLOOR + 0.75, 0.55), yaw=0.0)
        m.prop("commode", (B - 0.36, FLOOR, -1.38), -math.pi / 2, 0.9, solid=0.9, inside=True)
        # By the door: the rack for the weapon that rests, the trunk under it, hooks.
        q = A + 0.075
        with m.into("wood"):
            m.cube((q + 0.018, -0.40, -0.80), (0.03, 0.40, 1.60), V.OAK, WOOD, bevel=0.012, grain=2)
            for z in (-1.28, -0.34):
                m.cube((q + 0.09, -0.46, z), (0.15, 0.06, 0.05), V.OAK, V.UMBER, bevel=0.012)
                m.cube((q + 0.155, -0.42, z), (0.03, 0.10, 0.05), V.OAK, V.UMBER, bevel=0.010)
                m.cube((q + 0.09, -0.435, z), (0.12, 0.012, 0.052), V.LEATHER, V.MADDER, bevel=0.004)
        m.grow("ratelier", (q + 0.095, -0.42, -0.81), yaw=math.pi / 2)
        m.prop("coffre_tresor", (A + 0.36, FLOOR, -0.80), math.pi / 2, 0.85, solid=0.85, inside=True)
        m.grow("portraits", (q + 0.02, 0.36, -0.80), yaw=math.pi / 2)
        m.grow("tableaux", (1.62, 0.15, -zi + 0.03), yaw=0.0)
        rug(m, (-1.35, FLOOR, 0.10), 1.25, 0.72, 0.0)
        m.grow("assise", (-2.10, FLOOR + 0.52, zi - 0.30), yaw=0.0)
        m.grow("but", (0.6, FLOOR, 0.0), name="chambre")
        m.grow("but", (2.2, FLOOR, 0.0), name="lit")
        m.grow("plafond", (0.0, CEIL - 0.125, 0.0), yaw=0.0)
        m.grow("mobile", (0.90, ROOF + 0.44, 0.0), yaw=0.0)
    m.finish(out, "chambre", 48, False)


SHELF = (-0.27, 0.16)                            # tops of the two shelves of trophies
SPOTS = [(-2.72, 0), (-2.24, 0), (-1.76, 0), (-1.28, 0), (-2.50, 1), (-1.98, 1), (-1.46, 1)]


def socle(m, r=0.095):
    m.turned((0, 0, 0), [(r, 0), (r, 0.012), (r - 0.008, 0.02), (r - 0.004, 0.030), (0.001, 0.031)], V.UMBER, V.OAK, 18)
    m.cube((0, 0.015, r - 0.004), (0.075, 0.016, 0.012), V.METAL, V.BRASS, bevel=0.002)


def tusk(m, p, d, side, l, r0, tint, layer=V.LIME, bend=0.5, sides=9, n=9):
    """Tapered horn leaving p along d, bending towards side."""
    d, side = unit(np.asarray(d, float)), np.asarray(side, float)
    t = np.linspace(0, 1, n)
    P = np.stack([np.asarray(p, float) + d * l * k + side * l * bend * k * k for k in t])
    m.tube(P, r0, tint, layer, sides, 0.07)
    return P


def tr_broussard(m):
    """A tusk of the moss beast, a tuft of its garden still on it."""
    socle(m)
    P = tusk(m, (-0.075, 0.035, 0), (0.25, 1, 0), (0.62, 0.05, 0), 0.24, 0.032, V.IVORY)
    r = m.rng
    k = 70
    a, h = r.uniform(0, TAU, k), r.uniform(0, 1, k) ** 1.7
    c = np.stack([-0.072 + 0.022 * h + np.cos(a) * (0.040 - 0.012 * h), 0.030 + 0.085 * h, np.sin(a) * (0.040 - 0.012 * h)], 1)
    n = np.stack([np.cos(a), 0.6 + 0 * a, np.sin(a)], 1)
    m.leaves(c, n, V.LEAFY, 0.026, 0.0)
    m.flowers([(-0.045, 0.085, 0.040), (-0.105, 0.060, 0.030), (-0.05, 0.115, 0.025)], [(0.3, 0.6, 1), (-0.6, 0.5, 0.8), (0.4, 0.8, 0.7)], V.CHALK, 0.013, 5, 0.0)


def tr_verrelame(m):
    """Three blades of glass, as they fell."""
    socle(m)
    for p, d, l, w, tint in (((-0.02, 0.03, 0), (-0.10, 1, 0.0), 0.25, 0.042, V.AZURE), ((0.035, 0.03, 0.012), (0.30, 1, 0.12), 0.18, 0.034, V.CELADON), ((-0.055, 0.03, 0.02), (-0.55, 1, 0.1), 0.13, 0.028, V.ASHBLUE)):
        d = unit(np.asarray(d, float))
        x = unit(np.cross(d, Z))
        y = np.cross(d, x)
        o = np.asarray(p, float)
        ring = [x * w, y * w * 0.22, -x * w, -y * w * 0.22]
        mid = [o + d * l * 0.55 + q * 1.08 for q in ring]
        low = [o + q * 0.55 for q in ring]
        tip = o + d * l + x * w * 0.5
        for i in range(4):
            j = (i + 1) % 4
            n = unit(ring[i] / np.linalg.norm(ring[i]) + ring[j] / np.linalg.norm(ring[j]))
            n = unit(n - d * (n @ d))
            m.add([low[i], low[j], mid[j], mid[i]], n, [[0, 0], [0.05, 0], [0.05, 0.1], [0, 0.1]], V.METAL, [[0, 1, 2], [0, 2, 3]], 1.0, tint, tan=x)
            m.add([mid[i], mid[j], tip], unit(n + d * 0.25), [[0, 0], [0.05, 0], [0.02, 0.1]], V.METAL, [[0, 1, 2]], 1.0, tint, tan=x)


def tr_couronne(m):
    """A branch of the ancestral antlers, in flower whatever the season."""
    socle(m)
    r = m.rng
    main_ = tusk(m, (0, 0.03, 0), (-0.15, 1, 0), (0.42, 0.0, 0.1), 0.27, 0.017, V.UMBER, V.OAK, 1.0, 7)
    ends = [main_[-1]]
    for i, (d, s, l) in enumerate((((-1, 0.9, 0.2), (0.2, 0.5, 0), 0.12), ((0.8, 0.8, -0.2), (-0.1, 0.6, 0), 0.10), ((-0.7, 1.0, -0.3), (0.3, 0.3, 0), 0.09), ((0.4, 1, 0.5), (0, 0.4, 0), 0.07))):
        ends.append(tusk(m, main_[2 + i], d, s, l, 0.010, V.UMBER, V.OAK, 0.7, 6, 6)[-1])
    for e in ends:
        c = e + r.normal(0, 0.016, (9, 3))
        m.leaves(c, r.normal(0, 1, (9, 3)) + UP, V.LEAFY, 0.026, 0.0)
        m.flowers(e + r.normal(0, 0.017, (4, 3)), r.normal(0, 1, (4, 3)) + UP + Z, V.ROSE, 0.017, 5, 0.0)


def tr_vouivre(m):
    """A fan of iridescent wing, and the fang that comes with it."""
    socle(m)
    o = vec(0.0, 0.035, -0.01)
    ribs = [o + vec(math.cos(a) * 0.23, math.sin(a) * 0.23, 0.02 * math.sin(a * 3)) for a in np.linspace(math.radians(28), math.radians(150), 6)]
    for q in ribs:
        m.tube([o, (o + q) / 2 + vec(0, 0.006, 0.004), q], 0.0045, V.BRASS, V.METAL, 5, 0.4)
    for i, (a, b) in enumerate(zip(ribs[:-1], ribs[1:])):
        P = np.array([[o + (q - o) * k * (1 - 0.13 * math.sin(math.pi * u) * k) + Z * 0.012 * math.sin(math.pi * u) * k for k in np.linspace(0.08, 1, 6)] for u, q in ((u, a * (1 - u) + b * u) for u in np.linspace(0, 1, 5))])
        for s in (1, -1):
            m.sheet(P[::s], V.METAL, (V.VERDIGRIS, V.AZURE)[i % 2], 0.0, surf="wood")
    tusk(m, (-0.02, 0.03, 0.055), (0.3, 1, 0.3), (-0.4, 0, 0.0), 0.105, 0.014, V.IVORY)


def tr_mange_pierre(m):
    """A stone it did not finish, and what it was looking for inside."""
    socle(m)
    r = m.rng
    c = vec(0, 0.118, -0.012)
    for i in range(30):
        a, e = r.uniform(0, TAU), r.uniform(-1.1, 1.4)
        d = vec(math.cos(a) * math.cos(e), math.sin(e), math.sin(a) * math.cos(e))
        if d @ unit(vec(0.15, 0.30, 1)) < 0.45:
            s = r.uniform(0.045, 0.070)
            m.cube(c + d * 0.062, (s, s * r.uniform(0.6, 0.9), s), V.RUBBLE, V.RAW, x=unit(r.normal(0, 1, 3)), y=unit(np.cross(d, r.normal(0, 1, 3))), bevel=0.010)
    f = unit(vec(0.15, 0.30, 1))
    for i in range(16):
        d = unit(f + r.normal(0, 0.42, 3))
        o = c - f * 0.02 + d * 0.015
        l, w = r.uniform(0.045, 0.075), r.uniform(0.008, 0.013)
        x = unit(np.cross(d, r.normal(0, 1, 3)))
        y = np.cross(d, x)
        ring = [x * math.cos(q) * w + y * math.sin(q) * w for q in np.arange(5) * TAU / 5]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            n = unit(a + b)
            m.add([o + a, o + b, o + b + d * l * 0.75, o + a + d * l * 0.75], n, [[0, 0], [0.05, 0], [0.05, 0.1], [0, 0.1]], V.METAL, [[0, 1, 2], [0, 2, 3]], 1.0, V.SAFFRON if i % 3 else V.ORANGE, tan=a - b)
            m.add([o + a + d * l * 0.75, o + b + d * l * 0.75, o + d * l], unit(n + d), [[0, 0], [0.05, 0], [0.02, 0.1]], V.METAL, [[0, 1, 2]], 1.0, V.SAFFRON, tan=a - b)


def tr_porte_epave(m):
    """The great claw, green with sea, holding a pearl of mist."""
    socle(m)
    tusk(m, (-0.03, 0.03, 0), (-0.55, 1, 0), (0.62, 0.05, 0), 0.24, 0.036, V.VERDIGRIS, V.METAL, 1.0, 9)
    tusk(m, (0.03, 0.03, 0), (0.75, 1, 0), (-0.62, 0.05, 0), 0.17, 0.028, V.COPPER, V.METAL, 1.0, 9)
    for k in range(6):
        a = 0.4 + k * 0.30
        m.turned(vec(-0.088 + 0.085 * (1 - math.cos(a)) * 0.6, 0.05 + 0.030 * k, 0.026 - 0.002 * k), [(0.007, 0), (0.006, 0.004), (0.001, 0.007)], V.BRASS, V.METAL, 6, axis=Z)
    a = np.linspace(0, math.pi, 9)
    m.turned((0.012, 0.115, 0.004), [(0.026 * math.sin(q) + 0.0004, 0.026 - 0.026 * math.cos(q)) for q in a], V.CHALK, V.METAL, 14)


def tr_braisard(m):
    """Slag from its crest. The heart inside keeps the frost away: logis.gd makes it breathe."""
    socle(m)
    r = m.rng
    for i, (x, h, lean) in enumerate(((-0.068, 0.11, -0.5), (-0.036, 0.18, -0.25), (0.0, 0.235, 0.0), (0.036, 0.19, 0.25), (0.068, 0.12, 0.5))):
        tusk(m, (x, 0.028, -0.012), (lean, 1, 0), (-lean * 0.5, 0, -0.10), h, 0.027, V.SOOT, V.RUBBLE, 1.0, 6, 6)
    for i in range(9):
        a = i * TAU / 9
        m.cube((math.cos(a) * 0.05, 0.042, math.sin(a) * 0.045), (0.035, 0.026, 0.03), V.RUBBLE, V.SOOT, x=unit(r.normal(0, 1, 3)), bevel=0.006)


TROPHIES = (tr_broussard, tr_verrelame, tr_couronne, tr_vouivre, tr_mange_pierre, tr_porte_epave, tr_braisard)


def trophee(i):
    def make(out):
        m = Lieu(4200 + i)
        with m.into("wood"):
            TROPHIES[i](m)
        m.finish(out, "trophee_%d" % i, 24, False)
    return make


def curtain(m, x, w, tint):
    """Two short curtains and their rod, drawn back from a window."""
    y = SILL + HIGH + 0.06
    z = WALL - 0.075 - 0.09
    m.tube([(x - w / 2 - 0.16, y, z), (x + w / 2 + 0.16, y, z)], 0.011, V.BRASS, sides=6)
    for s in (-1, 1):
        a, b = x + s * (w / 2 + 0.13), x + s * (w / 2 - 0.10)
        P = np.array([[(a + (b - a) * u * (1 - 0.45 * math.sin(math.pi * min(1.0, v * 1.25) * 0.5) ** 2 * (1 if v < 0.8 else 1)), y - 0.012 - v * (HIGH + 0.10), z + 0.026 * math.sin(u * 5 * TAU / 2 + 0.4)) for v in np.linspace(0, 1, 9)] for u in np.linspace(0, 1, 17)])
        m.sheet(P, V.LINEN, tint, 0.0)
        m.tube([(a - s * 0.0, y - HIGH * 0.72, z - 0.035), (a + (b - a) * 0.62, y - HIGH * 0.70, z - 0.035)], 0.010, V.HONEY, V.LINEN, 5)


def foyer_1(out):
    """After the first great beasts: curtains, cushions, a real rug."""
    m = Lieu(4301)
    zi = WALL - 0.075
    with m.at((0, 0, 0), YAW):
        for x, w in WINDOWS[:3]:
            curtain(m, x, w, V.SAFFRON)
        for x, tint, a in ((-2.76, V.MADDER, 0.2), (-2.45, V.SAFFRON, -0.1), (-1.42, V.PETROL, 0.15)):
            with m.at((x, FLOOR + 0.68, zi - 0.13), 0.0, rot(X, -1.15) @ rot(UP, a)):
                cushion(m, (0, 0, 0), (0.42, 0.15, 0.40), V.FELT, tint)
        rug(m, (0.75, FLOOR + 0.004, -0.25), 1.9, 1.35, 0.03)
        with m.into("wood"):                     # a round pouffe
            m.turned((-0.72, FLOOR, 0.35), [(0.20, 0), (0.25, 0.05), (0.26, 0.17), (0.22, 0.27), (0.10, 0.30), (0.001, 0.29)], V.OCHRE, V.LEATHER, 18)
            for i in range(8):
                a = i * TAU / 8
                m.tube([(-0.72 + s_ * math.cos(a), FLOOR + y_, 0.35 + s_ * math.sin(a)) for s_, y_ in ((0.255, 0.05), (0.265, 0.17), (0.225, 0.272), (0.10, 0.303))], 0.004, V.UMBER, V.LEATHER, 4)
            m.collide_box(vec(-0.72, FLOOR + 0.13, 0.35), X, UP, Z, vec(0.18, 0.13, 0.18))
    m.finish(out, "foyer_1", 32, False)


def foyer_2(out):
    """Books, herbs that dry, jam, a second blanket: somebody lives here."""
    m = Lieu(4302)
    zi = WALL - 0.075
    with m.at((0, 0, 0), YAW):
        from village_rooms import books
        books(m, 0.72, 2.50, FLOOR + 0.745, -zi + 0.25, 0.19, 0.55, 0.26)
        jars(m, -2.88, -1.55, FLOOR + 0.885, -zi + 0.22, 0.24, (V.HONEY, V.MADDER, V.CELADON, V.IVORY))
        dried_herbs(m, 2.75, 3.70, CEIL - 0.13, -1.12, 5)
        with m.at((B - 0.09, 0, 0.72), -math.pi / 2):
            m.quilt(0.05, 0.92, 0.04, 1.075, FLOOR + 0.585, 0.22)
        with m.into("wood"):                     # copper pans over the galley, a string of onions
            for x, s in ((-0.62, 0.11), (-0.36, 0.09), (0.30, 0.075)):
                m.tube([(x, SILL + HIGH + 0.10, zi - 0.10), (x, SILL + HIGH - 0.10, zi - 0.10)], 0.006, V.IRON, sides=4)
                m.turned((x, SILL + HIGH - 0.10 - s, zi - 0.10), [(s * 0.9, 0), (s, 0.01), (s, 0.045), (s * 0.94, 0.045), (s * 0.90, 0.012), (0.001, 0.010)], V.COPPER, V.METAL, 16, axis=-Z)
    m.finish(out, "foyer_2", 32, False)


def foyer_3(out):
    """The evening one realises one says « home »: paper lanterns, plants, a cat's cushion for no cat."""
    m = Lieu(4303)
    zi = WALL - 0.075
    r = m.rng
    with m.at((0, 0, 0), YAW):
        for x in (-1.12, 0.80):                  # hanging plants on the piers
            y = 0.40
            m.tube([(x, CEIL - 0.02, zi - 0.17), (x, y, zi - 0.17)], 0.005, V.FLAX, V.LINEN, 4)
            with m.into("wood"):
                m.turned((x, y - 0.15, zi - 0.17), [(0.055, 0), (0.085, 0.05), (0.095, 0.13), (0.085, 0.135), (0.001, 0.12)], V.CLAY, V.LIME, 12)
            k = 120
            a, d = r.uniform(0, TAU, k), r.random(k) ** 0.7
            c = np.stack([x + np.cos(a) * (0.06 + 0.10 * np.sqrt(d)), y - 0.02 + 0.05 * (1 - d) - 0.62 * np.maximum(0, d - 0.35), zi - 0.17 + np.sin(a) * (0.05 + 0.05 * np.sqrt(d))], 1)
            m.leaves(c, np.stack([np.cos(a), 0.5 + 0 * a, np.sin(a)], 1), V.LEAFY, 0.055, 0.0)
        k = np.linspace(0, 1, 25)                # line of pennants from door to bed
        f = lambda u: vec(A + 0.2 + (B - A - 1.4) * u, CEIL - 0.12 - 0.12 * abs(math.sin(u * math.pi * 3)), 0.62)
        m.tube(np.stack([f(u) for u in k]), 0.005, V.FLAX, V.LINEN, 4)
        for i in range(15):
            u0, u1 = (i + 0.2) / 15, (i + 0.8) / 15
            p, q = f(u0), f(u1)
            tip = (p + q) / 2 - UP * 0.14
            P = np.array([[p, (p + tip) / 2, tip], [(p + q) / 2, ((p + q) / 2 + tip) / 2, tip], [q, (q + tip) / 2, tip + vec(0.001, 0, 0)]])
            m.sheet(P, V.LINEN, (V.MADDER, V.SAFFRON, V.FIR, V.CREAM, V.AZURE)[i % 5], 0.0)
        cushion(m, (0.42, FLOOR + 0.09, -0.92), (0.46, 0.13, 0.40), V.TWEED, V.RAW)
        bench(m, 0.8, (2.05, FLOOR, 0.35), 0.0, WOOD)
        # On the roof, an awning between two poles.
        z0, z1, x0, x1 = -0.95, HALF - 0.10, 2.05, B + 0.20
        for x in (x0, x1):
            for z, h in ((z0, 2.10), (z1, 1.85)):
                m.log((x, ROOF, z), (x, ROOF + h, z), 0.032, V.OAK, V.UMBER, 7, 0.01, False)
        n = 7
        for i in range(n):
            a, b = x0 - 0.12 + (x1 - x0 + 0.24) * i / n, x0 - 0.12 + (x1 - x0 + 0.24) * (i + 1) / n
            P = np.array([[(x, ROOF + 2.12 - 0.26 * u - 0.10 * math.sin(math.pi * u), z0 - 0.12 + (z1 - z0 + 0.24) * u) for u in np.linspace(0, 1, 7)] for x in np.linspace(a, b, 3)])
            m.sheet(P, V.LINEN, V.MADDER if i % 2 else V.CREAM, np.array([0.02, 0.10, 0.18, 0.22, 0.18, 0.10, 0.03])[None, :] * np.ones((3, 1)))
        for x, tint in ((2.45, V.SAFFRON), (2.95, V.PETROL), (3.45, V.MADDER)):
            with m.at((x, ROOF + 0.08, 0.75), 0.3 * x):
                cushion(m, (0, 0, 0), (0.48, 0.15, 0.48), V.FELT, tint, "wall")
    m.finish(out, "foyer_3", 32, False)


def cadre(out):
    """Frame of a picture, one metre high for an image 16:9; the game sets it down where it is needed."""
    m = Lieu(4305)
    w, h, e = 1.7778, 1.0, 0.085
    with m.into("wood"):
        for s in (-1, 1):
            m.beam((-w / 2 - e, s * (h / 2 + e / 2), 0.035), (w / 2 + e, s * (h / 2 + e / 2), 0.035), e, 0.07, WOOD, up=Z, jitter=0, bevel=0.02)
            m.beam((s * (w / 2 + e / 2), -h / 2, 0.035), (s * (w / 2 + e / 2), h / 2, 0.035), e, 0.07, WOOD, up=Z, jitter=0, bevel=0.02)
            m.beam((-w / 2, s * (h / 2 - 0.010), 0.052), (w / 2, s * (h / 2 - 0.010), 0.052), 0.022, 0.02, V.BRASS, V.METAL, up=Z, jitter=0, bevel=0.004)
            m.beam((s * (w / 2 - 0.010), -h / 2, 0.052), (s * (w / 2 - 0.010), h / 2, 0.052), 0.022, 0.02, V.BRASS, V.METAL, up=Z, jitter=0, bevel=0.004)
    m.finish(out, "cadre", 12, False)


def mobile(out):
    """Under the skylight, seven small brass bodies that turn with the air of the stove."""
    m = Lieu(4306)
    with m.into("wood"):
        m.tube([(0, 0.0, 0), (0, -0.16, 0)], 0.003, V.IRON, sides=4)
        k = np.linspace(0, TAU, 33)
        m.tube(np.stack([0.21 * np.cos(k), 0 * k - 0.17, 0.21 * np.sin(k)], 1), 0.004, V.BRASS, sides=5)
        m.tube(np.stack([0.12 * np.cos(k), 0 * k - 0.16, 0.12 * np.sin(k)], 1), 0.003, V.BRASS, sides=5)
        for a in (0, math.pi / 2):
            m.tube([(0.21 * math.cos(a), -0.17, 0.21 * math.sin(a)), (0, -0.155, 0), (-0.21 * math.cos(a), -0.17, -0.21 * math.sin(a))], 0.0025, V.BRASS, sides=4)
        for i in range(7):
            a = i * TAU / 7
            q = 0.21 if i % 2 else 0.12
            p = vec(q * math.cos(a), -0.17, q * math.sin(a))
            d = 0.07 + 0.045 * (i * 3 % 5)
            m.tube([p, p - UP * d], 0.0012, V.FLAX, V.LINEN, 3)
            s = 0.012 + 0.004 * (i % 3)
            g = np.linspace(0, math.pi, 8)
            m.turned(p - UP * (d + 2 * s), [(s * math.sin(t) + 0.0003, s - s * math.cos(t)) for t in g], (V.BRASS, V.COPPER, V.VERDIGRIS, V.CHALK)[i % 4], V.METAL, 12)
            if i == 3:
                m.turned(p - UP * (d + s + 0.001), [(s * 1.4, 0), (s * 2.2, 0.0015), (s * 1.4, 0.002)], V.BRASS, V.METAL, 16)
    m.finish(out, "mobile", 12, False)


MODELS = {"coque": coque, "chambre": chambre, "foyer_1": foyer_1, "foyer_2": foyer_2, "foyer_3": foyer_3, "cadre": cadre, "mobile": mobile} | {"trophee_%d" % i: trophee(i) for i in range(7)}
_shelf = lambda i: T((SPOTS[i][0], SHELF[SPOTS[i][1]], -(WALL - 0.075) + 0.155))
MOVING = {"foyer_1": (vec(0, 0, 0), 0.0), "foyer_2": (vec(0, 0, 0), 0.0), "foyer_3": (vec(0, 0, 0), 0.0), "cadre": (vec(0, 0, 0), 0.0), "mobile": (T((0.90, ROOF + 0.44, 0.0)), YAW)}
MOVING |= {"trophee_%d" % i: (_shelf(i), YAW + 0.12 * ((i * 5) % 3 - 1)) for i in range(7)}
FOOT = [[0.0, 0.0, YAW, 11.0, 4.0, 0.0]]
CLEAR = []
SKYLINE = []
NEEDS = ("depart",)                             # no relic, no view: it is a home, not a place to discover

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "ou":
        print(AT, YAW)
    else:
        main(MODELS, sys.argv)
