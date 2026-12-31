"""Les Roulottes.   python chemin_roulottes.py models <raw folder> [name ...]

The painted caravans of the Oriel family, star showmen from father to daughter, on a clearing above the sea. They were
to leave the next day; it was so written nine days running. One is still lived in, one has a deck on its roof and a
telescope, one sold postcards through its flank, one went to sleep in the brambles. A long table is laid, a kite has
stayed in a pine, and a tent of dark blue cloth has a sky of its own. Ways up to the deck: the ladder at the back, the
crates and the shafts on its side. Axes: x to the east (the sea), z to the south; the trail crosses from south-east to
north-west and stays free.
"""
import math
import sys

import numpy as np
import shapely

import village_kit as V
from chemin_kit import CELLS_ as S, Lieu, X, Z, blob, ground
from ruinlib import UP, rot, unit, vec
from village_kit import TAU, main
from village_rooms import bench, cushion, jars, rug, table

KEY = "roulottes"
FY, WALL, LONG = 0.92, 1.80, 5.0                 # floor of a caravan, height of its sides, length
LOW, HIGH = 1.02, 1.24                           # half width at the floor and at the eave


def g(x, z):
    return ground(KEY, x, z)


def caravane(m, body, trim, frieze, roof, number, hood=0.55, broken=False, shop=False, deck=False, shut=V.CREAM):
    """A showman's caravan along z, its door at +z. Flared sides, bow roof, carved porch, painted flowers."""
    r = m.rng
    a, b = -LONG / 2, LONG / 2
    lean = unit(vec(HIGH - LOW, WALL, 0))
    h = math.hypot(HIGH - LOW, WALL)
    porch = 0.80
    # Chassis, axles, wheels.
    for s in (-1, 1):
        m.beam((s * 0.62, FY - 0.17, a - 0.05), (s * 0.62, FY - 0.17, b + porch), 0.12, 0.16, V.UMBER)
    for z, q in ((-1.55, 0.62), (1.45, 0.47)):
        m.beam((-LOW - 0.12, q - 0.02, z), (LOW + 0.12, q - 0.02, z), 0.10, 0.11, V.UMBER)
        for s in (-1, 1):
            t = np.linspace(0, math.pi, 9)
            m.tube(np.stack([s * 0.66 + 0 * t, FY - 0.42 + 0.17 * np.sin(t), z + 0.42 * np.cos(t)], 1), 0.024, V.IRON)
            if not (broken and s > 0 and z < 0):
                m.wheel((s * (LOW + 0.16), q - 0.03, z), q, X * s, 12, trim, turn=z * 1.7 + s)
    m.cube((0, FY - 0.05, (a + b + porch) / 2), (2 * LOW, 0.10, LONG + porch), V.PLANK, V.UMBER, bevel=0.01, grain=2, solid=True)
    # Sides.
    for s in (-1, 1):
        U = vec(0, 0, -s)
        O = vec(s * LOW, FY, s * b)
        up = lean * [s, 1, 1]
        n = unit(np.cross(U, up))
        big = shop and s < 0
        cut = [V.opening(x, 0.80, 0.62, 0.86, 0.5) for x in ((1.25, 3.75) if not big else (4.15,))]
        if big:
            cut.append(shapely.box(0.75, 0.78, 3.15, 1.62))
        face = shapely.box(0, 0, LONG, h)
        if broken and s > 0:
            face = face.difference(blob(1.1, h, 1.2, 0.8, 5)).difference(blob(3.6, 0.25, 0.42, 0.42, 8))
        m.wall(face.difference(shapely.union_all(cut)), O, U, up, 0.05, (V.PAINT, body), (V.PLANK, V.HONEY), (V.PAINT, trim), solid=False, inner="wood")
        at = lambda x, y, d=0.0: O + U * x + up * y + n * d
        m.collide_box(at(LONG / 2, 0.9, -0.03), U, up, n, vec(LONG / 2, 0.95, 0.04))
        # Beads, painted band, gilded mouldings.
        for x in np.arange(0.10, LONG, 0.16):
            if not any(q.buffer(0.10).contains(shapely.Point(x, 1.2)) for q in cut) and not (broken and s > 0 and abs(x - 1.1) < 1.2):
                m.beam(at(x, 0.08, 0.004), at(x, 0.70, 0.004), 0.022, 0.012, trim, V.PAINT, up=n, jitter=0, bevel=0.004)
        for y, w in ((0.03, 0.09), (0.74, 0.06), (h - 0.03, 0.10)):
            if y < 1 or not (broken and s > 0):
                m.beam(at(0, y, 0.015), at(LONG, y, 0.015), w, 0.035, trim, V.PAINT, up=n, jitter=0, bevel=0.008)
        for k in range(3):
            c = at((k + 0.5) * LONG / 3, 0.41, 0.012)
            if not (big and k < 0):
                m.ecrit(c, 1.62, 0.405, n, S[frieze], up=up)
        for q in cut[:2 if not big else 1]:
            x = q.centroid.x
            for e in (-1, 1):
                m.beam(at(x + e * 0.345, 0.76, 0.02), at(x + e * 0.345, 1.52, 0.02), 0.06, 0.04, trim, V.PAINT, up=n, jitter=0)
                with m.at(at(x + e * 0.38, 1.18, 0.045), math.atan2(n[0], n[2])):      # louvred shutters, wide open
                    m.cube((e * 0.17, 0, 0.0), (0.30, 0.80, 0.03), V.PAINT, shut, bevel=0.008)
                    for y in np.arange(-0.30, 0.34, 0.09):
                        m.cube((e * 0.17, y, 0.018), (0.22, 0.05, 0.012), V.PAINT, shut, y=unit(vec(0, 1, 0.5)), bevel=0.003, plain=True)
            t = np.linspace(-math.pi / 2, math.pi / 2, 9)
            m.tube(np.stack([at(x + 0.36 * math.sin(k), 1.52 + 0.20 * math.cos(k), 0.02) for k in t]), 0.028, trim, V.PAINT, 6, 1.0)
            m.beam(at(x - 0.40, 0.755, 0.05), at(x + 0.40, 0.755, 0.05), 0.05, 0.10, trim, V.PAINT, up=UP, jitter=0)
            if r.random() < 0.75 and not broken:
                m.quad([at(x - 0.31, 0.80, -0.025), at(x + 0.31, 0.80, -0.025), at(x + 0.31, 1.55, -0.025), at(x - 0.31, 1.55, -0.025)], "glass")
            m.beam(at(x, 0.80, -0.02), at(x, 1.64, -0.02), 0.03, 0.03, trim, V.PAINT, up=n, jitter=0)
            m.beam(at(x - 0.31, 1.25, -0.02), at(x + 0.31, 1.25, -0.02), 0.03, 0.03, trim, V.PAINT, up=n, jitter=0)
        if big:                                  # the shop: counter let down, flap propped up
            m.cube(at(1.95, 0.76, 0.24), (2.40, 0.05, 0.50), V.OAK, V.HONEY, x=U, bevel=0.012)
            p, q = at(1.95, 1.64, 0.02), at(1.95, 1.95, 0.95)
            for f in (0, 1):
                k = [p - U * 1.2, p + U * 1.2, q + U * 1.2, q - U * 1.2]
                m.quad(k[::-1] if f else k, "wall", V.PAINT if f == 0 else V.PLANK, trim if f == 0 else V.HONEY)
            for e in (-1, 1):
                m.tube([at(1.95 + e * 1.15, 1.2, 0.02), q + U * e * 1.12 - n * 0.1], 0.014, V.IRON)
                m.tube([at(1.95 + e * 0.95, 0.40, 0.02), at(1.95 + e * 0.95, 0.73, 0.40)], 0.014, V.IRON)
        # Carved brackets under the eave.
        for x in np.linspace(0.06, LONG - 0.06, 5):
            if not (broken and s > 0 and x < 2.6):
                t = np.linspace(0, math.pi / 2, 5)
                m.tube(np.stack([at(x, h - 0.36 + 0.34 * math.sin(k), 0.02 + 0.20 * (1 - math.cos(k))) for k in t]), 0.024, V.HONEY, V.PAINT, 6, 1.0)
    # Ends: the bow of the roof closes them.
    ye = FY + WALL
    bow = lambda k, d=0.0: ((HIGH + 0.10 + d) * math.sin(k), ye - 0.02 + (hood + d) * math.cos(k))
    t = np.linspace(-math.pi / 2, math.pi / 2, 13)
    arch = [bow(k, -0.05) for k in t]
    prof = shapely.Polygon([(-LOW, FY), (LOW, FY), (HIGH - 0.02, ye - 0.1)] + [q for q in arch[::-1]] + [(-HIGH + 0.02, ye - 0.1)]).buffer(0)
    door = V.opening(0, FY, 1.40, 1.92, 0.35)
    eye = V.opening(0, FY + 0.95, 1.10, 0.95, 0.5)
    m.wall(prof.difference(door), (0, 0, b), X, UP, 0.05, (V.PAINT, body), (V.PLANK, V.HONEY), (V.PAINT, trim), solid=False, inner="wood")
    m.wall(prof.difference(eye), (0, 0, a), -X, UP, 0.05, (V.PAINT, body), (V.PLANK, V.HONEY), (V.PAINT, trim), solid=False, inner="wood")
    for s in (-1, 1):
        m.collide_box(vec(s * 0.94, FY + 0.95, b - 0.03), X, UP, Z, vec(0.22, 0.95, 0.04))
        m.beam((s * 0.74, FY, b + 0.02), (s * 0.74, FY + 1.72, b + 0.02), 0.07, 0.05, trim, V.PAINT, up=Z, jitter=0)
        with m.at((s * 0.72, FY, b + 0.05), 0.0):    # leaves of the door, folded back
            with m.at((0, 0, 0), s * -0.5):
                m.cube((s * 0.34, 0.92, 0.0), (0.64, 1.66, 0.04), V.PAINT, trim, bevel=0.01)
                m.cube((s * 0.34, 0.50, 0.025), (0.46, 0.62, 0.02), V.PAINT, body, bevel=0.008)
                m.cube((s * 0.34, 1.28, 0.025), (0.46, 0.66, 0.02), V.PAINT, body, bevel=0.008)
        for k in range(2):
            m.beam((s * (HIGH - 0.04 - 0.02 * k), FY + 0.02, b + porch - 0.06), (s * (HIGH + 0.0), ye + 0.02, b + porch - 0.06), 0.075, 0.075, trim, V.PAINT, jitter=0) if k == 0 else None
        m.beam((s * (LOW + 0.10), FY + 0.78, b + 0.03), (s * (LOW + 0.12), FY + 0.78, b + porch - 0.08), 0.06, 0.05, trim, V.PAINT, jitter=0)
        for z in np.linspace(b + 0.15, b + porch - 0.18, 4):
            m.turned((s * (LOW + 0.09), FY, z), [(0.020, 0), (0.034, 0.18), (0.018, 0.36), (0.034, 0.56), (0.018, 0.78)], V.HONEY, V.PAINT, 7)
        m.collide_box(vec(s * (LOW + 0.12), FY + 0.4, b + porch / 2), X, UP, Z, vec(0.05, 0.42, porch / 2))
    m.collide_box(vec(0, FY + 0.95, a + 0.03), X, UP, Z, vec(1.05, 1.0, 0.04))
    for e in (-1, 1):
        m.beam((e * 0.20, FY + 0.95, a - 0.01), (e * 0.20, FY + 1.86, a - 0.01), 0.035, 0.04, trim, V.PAINT, up=Z, jitter=0)
    m.quad([(0.55, FY + 0.95, a + 0.01), (-0.55, FY + 0.95, a + 0.01), (-0.55, FY + 1.78, a + 0.01), (0.55, FY + 1.78, a + 0.01)], "glass")
    m.cube((0, FY + 0.92, a - 0.05), (1.24, 0.05, 0.14), V.PAINT, trim, bevel=0.01)
    # Sunburst of battens over the door and the window.
    for z, s in ((b + 0.012, 1), (a - 0.012, -1)):
        for k in np.linspace(-0.95, 0.95, 7):
            p, q = bow(k, -0.10), (0.70 * math.sin(k), FY + 1.92 + 0.05 * math.cos(k))
            m.beam((q[0], q[1], z), (p[0], p[1], z), 0.030, 0.02, trim, V.PAINT, up=Z * s, jitter=0, bevel=0.004)
    # Roof.
    zz = np.linspace(a - 0.32, b + porch + 0.18, 15)
    lost = {(i, k) for i in range(3, 9) for k in range(6, 11)} - {(3, 6), (8, 10), (3, 10), (8, 6)} if broken else set()
    for i in range(len(zz) - 1):
        for k, (u, v) in enumerate(zip(t[:-1], t[1:])):
            if (i, k) in lost:
                continue
            p = [vec(*bow(v), zz[i]), vec(*bow(u), zz[i]), vec(*bow(u), zz[i + 1]), vec(*bow(v), zz[i + 1])]
            m.quad(p[::-1], "wall", V.LINEN if not deck else V.PLANK, roof)
            if not deck:                         # under a deck, the deck itself is the ceiling
                m.collide([[p[0], p[1], p[2]], [p[0], p[2], p[3]]])
    for k, (u, v) in enumerate(zip(t[:-1], t[1:])):         # ceiling: narrow boards, as long as the caravan
        run = [i for i in range(len(zz) - 1) if (i, k) not in lost]
        cuts = [0] + [n for n in range(1, len(run)) if run[n] != run[n - 1] + 1 or (zz[run[n]] >= b - 0.3) != (zz[run[n - 1]] >= b - 0.3)] + [len(run)]
        for n0, n1 in zip(cuts[:-1], cuts[1:]):
            z0_, z1_ = zz[run[n0]], zz[run[n1 - 1] + 1]
            for e in range(2):
                u_, v_ = u + (v - u) * e / 2, u + (v - u) * (e + 1) / 2
                q = [vec(*bow(v_, -0.04), z0_), vec(*bow(v_, -0.04), z1_), vec(*bow(u_, -0.04), z1_), vec(*bow(u_, -0.04), z0_)]
                m.quad(q[::-1], "wood" if zz[run[n0]] < b - 0.3 else "wall", V.PLANK, V.HONEY if e else V.OAK, uv=[[0.12 * (k * 2 + e) + 0.12 * o, y - z0_] for y, o in ((z0_, 0), (z1_, 0), (z1_, 1), (z0_, 1))])
    for i, z in enumerate(np.linspace(a - 0.30, b + porch + 0.16, 8)):
        for u, v in zip(t[:-1], t[1:]):
            m.beam(vec(*bow(u, -0.07), z), vec(*bow(v, -0.07), z), 0.06, 0.05, V.HONEY if i in (0, 7) else V.UMBER, V.OAK, jitter=0)
    for z in (a - 0.33, b + porch + 0.19):       # scalloped barge board
        for u, v in zip(t[:-1], t[1:]):
            m.beam(vec(*bow(u, 0.0), z), vec(*bow(v, 0.0), z), 0.05, 0.13, trim, V.PAINT, jitter=0, up=unit(vec(math.sin((u + v) / 2), math.cos((u + v) / 2), 0)))
        for k in np.linspace(-1.35, 1.35, 13):
            p = bow(k, -0.10)
            m.turned((p[0], p[1], z), [(0.045, -0.02), (0.045, 0.02), (0.001, 0.025)], V.HONEY, V.PAINT, 8, axis=Z)
    # Stovepipe.
    x, z = 0.70, -0.5
    m.tube([(x, ye + 0.20, z), (x, ye + hood + 0.55, z)], 0.055, V.IRON, sides=10, taper=1.0)
    m.turned((x, ye + hood + 0.52, z), [(0.11, 0.05), (0.12, 0.08), (0.001, 0.20)], V.IRON, V.METAL, 10)
    # Steps.
    m.stairs((0, 0.02, b + porch + 1.12), (0, FY, b + porch - 0.02), 1.40, V.UMBER)
    m.part("lanterne@jour", (HIGH - 0.35, ye + 0.05, b + porch - 0.10), 0.3, 0, 0.7)
    m.cube((-0.98, FY + 1.42, b + 0.03), (0.24, 0.24, 0.02), V.METAL, V.IRON, bevel=0.003)
    m.ecrit((-0.98, FY + 1.42, b + 0.043), 0.23, 0.23, Z, S[number])


def fanions(m, a, b, sag=0.7, n=None, tints=(V.MADDER, V.SAFFRON, V.FIR, V.CREAM, V.AZURE)):
    """Line of pennants."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    f = lambda k: a * (1 - k) + b * k - UP * sag * 4 * k * (1 - k)
    m.tube(np.stack([f(k) for k in np.linspace(0, 1, 13)]), 0.007, V.FLAX, V.LINEN, 4)
    l = np.linalg.norm(b - a)
    n = n or int(l / 0.42)
    for i in range(n):
        if m.rng.random() < 0.10:
            continue
        k0, k1 = (i + 0.15) / n, (i + 0.85) / n
        p, q = f(k0), f(k1)
        tip = (p + q) / 2 - UP * 0.34
        P = np.array([[p, p * 0.5 + tip * 0.5, tip], [(p + q) / 2, (p + q) / 4 + tip / 2, tip], [q, q * 0.5 + tip * 0.5, tip + vec(0.001, 0, 0)]])
        m.sheet(P, V.LINEN, tints[i % len(tints)], np.array([0.05, 0.35, 0.8])[None, :] * np.ones((3, 1)))


MAST, NEST = (10.2, 1.1, -math.pi / 2), 12.6      # the star mast (x, z, yaw), height of its nest
BLUE, RED, GREEN, OLD = (8.2, -12.4, 0.12), (15.6, -3.2, -math.pi / 2), (13.2, 6.4, -2.52), (-9.0, 4.2, 1.15)


def bleue(out):
    """The one that is lived in: bed made, stove swept, the lamp lit."""
    m = Lieu(1001)
    x, z, yaw = BLUE
    with m.at((x, g(x, z), z), yaw):
        caravane(m, V.AZURE, V.CREAM, "frise_b", V.FLAX, "n1", shut=V.SAFFRON)
        a, b, f = -LONG / 2, LONG / 2, FY
        with m.into("wood"):
            m.cube((0, f + 0.30, a + 0.62), (2.0, 0.60, 1.12), V.PAINT, V.CREAM, bevel=0.02, solid=True)
            m.cube((0, f + 0.68, a + 0.62), (1.98, 0.17, 1.08), V.LINEN, V.CHALK, bevel=0.06)
            for s in (-1, 1):
                m.cube((s * 0.45, f + 0.30, a + 1.19), (0.62, 0.40, 0.02), V.PAINT, V.AZURE, bevel=0.01)
        m.quilt(-0.98, 0.52, a + 0.10, a + 1.17, f + 0.775, 0.36)
        cushion(m, (0.78, f + 0.84, a + 0.62), (0.36, 0.14, 0.62), V.LINEN, V.CHALK)
        m.drape((-1.10, FY + 1.95, a + 1.24), (-0.62, FY + 2.02, a + 1.24), 1.1, V.MADDER, V.FELT, 0.0, 3, 0.05, puff=0.05)
        m.drape((0.70, FY + 2.02, a + 1.24), (1.10, FY + 1.95, a + 1.24), 1.1, V.MADDER, V.FELT, 0.0, 3, 0.05, puff=0.05)
        # Bench chest on one side, stove and dresser on the other.
        with m.into("wood"):
            m.cube((-0.80, f + 0.22, 0.55), (0.42, 0.44, 1.9), V.PAINT, V.CREAM, bevel=0.015, solid=True)
            m.cube((-0.80, f + 0.48, 0.55), (0.42, 0.09, 1.86), V.FELT, V.FIR, bevel=0.03)
            c = vec(0.74, f, -0.5)
            m.turned(c, [(0.16, 0), (0.18, 0.04), (0.14, 0.10), (0.19, 0.16), (0.20, 0.48), (0.17, 0.62), (0.21, 0.66), (0.06, 0.74), (0.055, 0.80)], V.IRON, V.METAL, 14)
            m.tube([c + UP * 0.76, c + UP * 2.2], 0.055, V.IRON, sides=10, taper=1.0)
            m.collide_box(c + UP * 0.35, X, UP, Z, vec(0.19, 0.35, 0.19))
        with m.at((1.02, f, 0.95), -math.pi / 2):
            with m.into("wood"):
                m.cube((0, 0.40, 0.17), (1.15, 0.80, 0.32), V.PAINT, V.CREAM, bevel=0.015, solid=True)
                m.cube((0, 0.82, 0.19), (1.22, 0.04, 0.38), V.OAK, V.HONEY, bevel=0.01)
                for y in (1.18, 1.48):
                    m.cube((0, y, 0.06), (1.10, 0.03, 0.17), V.OAK, V.HONEY, bevel=0.006)
            jars(m, -0.5, 0.5, 1.195, 0.06, 0.22); jars(m, -0.45, 0.45, 1.495, 0.06, 0.20, (V.AZURE, V.CREAM, V.SAFFRON))
            m.part("assiette", (-0.30, 0.84, 0.20), 0.3, V.AZURE)
        m.prop("cruche", (0.88, f + 0.84, 1.25), 0.5, 0.9, inside=True)
        m.prop("ukulele", (-0.95, f + 0.95, -0.55), 0.2, 0.95, inside=True)
        m.part("lanterne@dedans", (0.05, FY + 2.18, 0.35), 0.2, 0, 0.85)
        m.lamp((0.05, FY + 1.88, 0.35), 2.2, True)
        m.lamp((0.05, FY + 1.85, 0.35), 2.0)
        m.lamp((0.05, FY + 1.55, b + 0.55), 1.5)
        rug(m, (0.0, f, 0.5), 0.95, 2.3)
        m.cube((-0.78, f + 0.56, 1.05), (0.24, 0.04, 0.32), V.LEATHER, V.NIGHT, bevel=0.006, surf="wood")
        m.grow("relique", (-0.72, f + 0.62, 1.05), id="bord", title="Journal de bord de la famille Oriel", text="« Nous repartons demain. » C’est écrit neuf jours de suite, de neuf écritures différentes. Le dixième : « Les tomates ont pris. On verra après la récolte. »")
        m.grow("but", (0.10, f, 0.6), name="roulotte bleue")
        m.part("pot_b", (-1.35, 0.0, b + 1.1), 0.4, 0, 1.1); m.part("pot_a", (-1.15, 0.0, b + 1.65), 1.4, 0, 0.9)
        m.part("jardiniere_b", (HIGH + 0.05, FY + 0.72, 1.25), math.pi / 2, V.SAFFRON, 0.75)
        m.ivy((-HIGH - 0.02, 1.3, -1.6), -X, 1.6, 2.2)
        m.note("anchors", p=vec(0, FY + WALL + 0.75, b + 0.9))
    m.finish(out, "bleue", 40)


def rouge(out):
    """The star watcher's: a deck on the roof, a brass telescope trained on the sea."""
    m = Lieu(1002)
    x, z, yaw = RED
    with m.at((x, g(x, z), z), yaw):
        caravane(m, V.MADDER, V.HONEY, "frise_a", V.SILVER, "n3", hood=0.42, deck=True, shut=V.FIR)
        a, b = -LONG / 2, LONG / 2
        top = FY + WALL + 0.62
        W = HIGH + 0.18
        # Deck.
        z0, z1 = a - 0.25, b + 0.55
        for i in range(24):
            q = z0 + (z1 - z0) * (i + 0.5) / 24
            m.cube((0, top - 0.025, q), (2 * W, 0.05, (z1 - z0) / 24 - 0.012), V.OAK, V.SILVER, bevel=0.008, jitter=0.004, grain=0)
        m.collide_box(vec(0, top - 0.05, (z0 + z1) / 2), X, UP, Z, vec(W, 0.05, (z1 - z0) / 2))
        for s in (-1, 1):
            m.beam((s * (W - 0.15), top - 0.11, z0), (s * (W - 0.15), top - 0.11, z1), 0.10, 0.12, V.UMBER)
            for q in np.linspace(z0 + 0.3, z1 - 0.3, 5):
                m.beam((s * (W - 0.15), FY + WALL - 0.05, q), (s * (W - 0.15), top - 0.1, q), 0.09, 0.09, V.UMBER)
        m.railing((-W + 0.06, top, z0 + 0.06), (-W + 0.06, top, z1 - 0.06), "croix")
        m.railing((W - 0.06, top, z0 + 0.06), (W - 0.06, top, 0.55), "croix")
        m.railing((-W + 0.06, top, z1 - 0.06), (W - 0.06, top, z1 - 0.06), "croix", posts=False)
        m.railing((-W + 0.06, top, z0 + 0.06), (-0.42, top, z0 + 0.06), "croix")
        m.ladder((0.30, 0.0, z0 - 0.10), top + 0.02, math.pi, 0.55)
        # The other way: crates, then a plank stair along the flank.
        m.stairs((W + 0.78, 0.02, 4.55), (W + 0.78, top, 1.15), 1.30, V.UMBER)
        m.rect_floor(W - 0.02, W + 1.46, 0.10, 1.22, top, 0.08, (V.OAK, V.SILVER), (V.PLANK, V.UMBER))
        for q in (0.2, 1.1):
            m.beam((W + 1.36, 0, q), (W + 1.36, top - 0.08, q), 0.11, 0.11, V.UMBER, solid=True)
        m.railing((W + 1.40, top, 0.14), (W + 1.40, top, 1.18), "croix")
        m.railing((W + 0.02, top, 0.14), (W + 1.40, top, 0.14), "croix")
        m.ecrit((0.72, top + 0.012, -0.2), 0.70, 0.70, UP, S["etoiles"], up=vec(0.4, 0, -1))
        cushion(m, (0.70, top + 0.07, 0.75), (0.55, 0.13, 0.55), V.FELT, V.PLUM, "wall"); cushion(m, (0.05, top + 0.07, 0.55), (0.50, 0.12, 0.50), V.FELT, V.SAFFRON, "wall")
        m.prop("tabouret_bas", (-0.75, top, -0.75), 0.4, 1.0)
        for s in (-1, 1):                        # a hoop of lanterns nobody lights
            m.beam((s * (W - 0.06), top, z1 - 0.10), (s * (W - 0.06), top + 2.0, z1 - 0.10), 0.08, 0.08, V.UMBER)
        m.beam((-W + 0.06, top + 2.0, z1 - 0.10), (W - 0.06, top + 2.0, z1 - 0.10), 0.08, 0.08, V.UMBER)
        for q in (-0.7, 0.7):
            m.part("lanterne@jour", (q, top + 1.96, z1 - 0.10), q, 0, 0.75)
        m.grow("but", (-0.2, top + 0.05, -1.45), name="terrasse de la roulotte rouge")
        # Inside: costumes, a paper sun, a hammock never untied.
        with m.into("wood"):
            m.cube((-0.62, FY + 0.27, -1.9), (0.75, 0.54, 0.80), V.LEATHER, V.UMBER, bevel=0.03, solid=True)
            m.turned((0.72, FY + 1.45, 0.2), [(0.001, 0.0), (0.24, 0.0), (0.26, 0.02), (0.001, 0.04)], V.BRASS, V.METAL, 18, axis=-X)
            for k in range(12):
                q = k * TAU / 12
                e = vec(0, math.sin(q), math.cos(q))
                m.beam(vec(0.70, FY + 1.45, 0.2) + e * 0.28, vec(0.70, FY + 1.45, 0.2) + e * (0.44 if k % 2 else 0.36), 0.05, 0.012, V.BRASS, V.METAL, up=X, jitter=0, bevel=0.003)
        m.drape((-1.02, FY + 1.75, -0.9), (-1.02, FY + 1.75, 0.0), 1.2, V.NIGHT, V.FELT, 0.05, 4, 0.05, out=X, puff=0.06)
        m.drape((-1.00, FY + 1.75, 0.1), (-1.00, FY + 1.75, 0.6), 1.0, V.SAFFRON, V.LINEN, 0.05, 3, 0.05, out=X, puff=0.05)
        m.ecrit((0, FY + 0.60, a + 0.062), 0.9, 0.9, Z, S["etoiles"], inside=True)
        m.weeds((0.2, FY, 0.2), 0.7, 1.5, 7, ("fern", "empodium", "sorrel"), 0.3, 0.55)
        m.grow("recolte", (0.35, FY + 0.02, -1.5), sort="metal", item="cuivre_rouille")
        m.grow("but", (0.05, FY, 0.6), name="roulotte rouge")
        m.grow("couverture", (0.4, FY + WALL + 0.35, a - 0.1), w=1.0, d=0.5, yaw=yaw)
        m.ivy((-HIGH - 0.03, 1.5, 0.9), -X, 2.6, 2.6)
        m.note("anchors", p=vec(0, top + 2.0, z1 - 0.1))
    m.finish(out, "rouge", 40)


def verte(out):
    """The postcard shop; the flap is up, the drawer is open, it is self-service."""
    m = Lieu(1003)
    x, z, yaw = GREEN
    with m.at((x, g(x, z) - 0.05, z), yaw):
        caravane(m, V.FIR, V.SAFFRON, "frise_a", V.OCHRE, "n5", shop=True, shut=V.MADDER)
        a, b = -LONG / 2, LONG / 2
        # Seen through the flap (on the side x < 0): the rack of cards, jars, a scale.
        with m.at((0.98, FY, -0.05), -math.pi / 2):
            with m.into("wood"):
                m.cube((0, 0.42, 0.16), (2.6, 0.84, 0.30), V.PAINT, V.CREAM, bevel=0.015, solid=True)
            for k in (-0.86, 0.0, 0.86):
                m.ecrit((k, 1.32, 0.10), 0.80, 0.80, unit(vec(0, 0.15, 1)), S["cartes"], up=vec(0, 1, -0.15), inside=True)
            jars(m, -1.2, 1.2, 0.86, 0.17, 0.26, (V.HONEY, V.CELADON, V.MADDER, V.IVORY))
        c = vec(-LOW - 0.36, FY + 0.80, 0.10)
        for k in range(5):
            m.cube(c + vec(0.02 * (k % 2), 0.012, -0.65 + k * 0.30), (0.17, 0.012, 0.24), V.PAPER, (V.RAW, V.AZURE, V.ROSE)[k % 3], x=vec(1, 0, 0.2 * (k - 2)), bevel=0.002, plain=True)
        m.weeds((0.0, FY, 1.2), 0.6, 1.0, 8, ("fern", "clover", "sorrel"), 0.3, 0.6)
        m.grow("but", (-0.1, FY, 1.1), name="roulotte aux cartes")
        m.grow("recolte", (-0.15, FY + 0.02, -1.6), sort="herb", item="miel_sauvage")
        m.grow("couverture", (0.0, FY + WALL + 0.62, -0.9), w=1.9, d=2.6, yaw=yaw)
        m.grow("rideau", (HIGH + 0.18, FY + WALL + 0.02, -0.6), n=X, w=2.8, h=1.4)
        m.ivy((HIGH + 0.02, 1.4, -1.2), X, 2.4, 2.6)
        m.ivy((0.1, 1.4, a - 0.04), -Z, 1.8, 2.4)
    m.finish(out, "verte", 40)


def endormie(out):
    """The one the brambles took: a wheel gone, the roof open, a fern on the bed."""
    m = Lieu(1004)
    x, z, yaw = OLD
    with m.at((x, g(x, z) - 0.10, z), turn=rot(UP, yaw) @ rot(Z, -0.10) @ rot(X, 0.045)):
        caravane(m, V.PLUM, V.FLAX, "frise_b", V.FLAX, "sept", broken=True, shut=V.CELADON)
        a, b = -LONG / 2, LONG / 2
        with m.into("wood"):
            m.cube((0, FY + 0.28, a + 0.60), (1.95, 0.56, 1.08), V.PLANK, V.SILVER, bevel=0.02, solid=True)
            m.cube((0, FY + 0.61, a + 0.60), (1.9, 0.12, 1.0), V.LINEN, V.SILVER, bevel=0.04)
        m.weeds((0.2, FY + 0.66, a + 0.6), 0.7, 0.4, 8, ("fern", "celandine"), 0.6, 0.95)
        m.weeds((0.1, FY, 0.4), 0.8, 1.6, 18, ("fern", "nettle", "celandine", "empodium"), 0.4, 0.85)
        m.grow("recolte", (0.0, FY + 0.02, -0.7), sort="mushroom", item="champignon_bleu")
        m.grow("couverture", (-0.5, FY + WALL + 0.45, 0.2), w=1.2, d=4.0, yaw=yaw)
        m.grow("rideau", (-HIGH - 0.15, FY + WALL, 0.0), n=-X, w=3.6, h=1.7)
        m.ivy((-HIGH - 0.02, 1.3, 0.0), -X, 4.4, 2.6)
        m.ivy((0.0, 1.4, a - 0.04), -Z, 1.9, 2.6)
    with m.at((x, g(x, z), z), yaw):
        m.wheel((2.35, 0.10, -1.3), 0.62, unit(vec(0.15, 1, 0.1)), 12, V.FLAX)
        m.grow("but", (0.0, 0.05, LONG / 2 + 2.6), name="roulotte endormie")
    for dx, dz, s in ((-2.6, 0.8, 0.7), (-1.6, -2.9, 0.85), (1.6, -2.7, 0.65), (3.1, -1.0, 0.55)):
        m.grow("buisson", (x + dx, g(x + dx, z + dz), z + dz), s=s)
    m.finish(out, "endormie", 36)


def tente(out):
    """The travelling sky: dark cloth pricked with holes. Step in at noon and it is night."""
    m = Lieu(1005)
    r = m.rng
    cx, cz, R, hw, top, n = -8.6, -8.4, 2.75, 2.12, 4.6, 12
    with m.at((cx, g(cx, cz), cz), 0.35):
        A = [(k - 0.5) * TAU / n + math.pi / 2 for k in range(n + 1)]
        P = [vec(math.sin(a) * R, 0, math.cos(a) * R) for a in A]
        apex = vec(0, top, 0)

        def star(cu, cv, size, points=5, turn=0.0):
            return shapely.Polygon([(cu + math.sin(turn + e * math.pi / points) * size * (0.42 if e % 2 else 1.0), cv + math.cos(turn + e * math.pi / points) * size * (0.42 if e % 2 else 1.0)) for e in range(points * 2)])
        for k in range(n):
            a, b = P[k], P[k + 1]
            u = unit(b - a)
            l = np.linalg.norm(b - a)
            stars = lambda box, count: shapely.union_all([shapely.Point(r.uniform(box[0], box[2]), r.uniform(box[1], box[3])).buffer(r.choice([0.010, 0.014, 0.022, 0.034], p=[0.4, 0.35, 0.18, 0.07]), 2) for _ in range(count)])
            if k not in (0, n - 1) or True:
                if k == 0:                       # way in, curtains tied back
                    for s, p in ((1, a), (-1, b)):
                        m.drape(p + UP * hw, p + UP * hw + u * s * 0.24, hw - 0.05, V.NIGHT, V.FELT, 0.0, 2, 0.12, out=unit(p), puff=0.05)
                    lintel = shapely.box(0, hw - 0.02, l, hw + 0.0)
                else:
                    face = shapely.box(0, 0.02, l, hw)
                    m.wall(face.difference(stars((0.08, 0.5, l - 0.08, hw - 0.08), 9)), a, u, UP, 0.012, (V.LINEN, V.CREAM if k % 2 else V.INK), (V.FELT, V.INK), (V.FELT, V.INK), solid=False, inner="wood", rim=False)
                    m.collide_box((a + b) / 2 + UP * hw / 2, u, UP, unit((a + b) / 2), vec(l / 2, hw / 2, 0.04))
            # Roof gore: a triangle, flat, from the eave to the apex.
            a_, b_ = a * 1.06 + UP * (hw - 0.04), b * 1.06 + UP * (hw - 0.04)
            l_ = np.linalg.norm(b_ - a_)
            mid = (a_ + b_) / 2
            up = unit(apex - mid)
            hh = np.linalg.norm(apex - mid)
            gore = shapely.Polygon([(0, 0), (l_, 0), (l_ / 2, hh)])
            m.wall(gore.difference(stars((0.05, 0.1, l_ - 0.05, hh * 0.9), 34)).buffer(0), a_, u, up, 0.012, (V.FELT, V.INK), (V.FELT, V.INK), (V.FELT, V.INK), solid=False, inner="wood", rim=False)
            m.collide([[a_, b_, apex]])
            # Gold stars sewn on the cloth, a honey braid on every seam, a patch or two.
            out_ = unit(np.cross(u, up))
            for su, sv, size in ((0.50, 0.34, 0.20), (0.27, 0.16, 0.09), (0.74, 0.20, 0.11), (0.42, 0.60, 0.10), (0.60, 0.11, 0.06), (0.53, 0.78, 0.055)):
                size *= r.uniform(0.8, 1.15)
                m.wall(star(l_ * (su + r.uniform(-0.04, 0.04)), hh * sv, size, 8 if size > 0.15 else 5, r.uniform(0, 1)), a_ + out_ * 0.010, u, up, 0.01, (V.LINEN, V.SAFFRON), solid=False, rim=False)
            if k in (4, 9):
                m.wall(shapely.box(l_ * 0.30, hh * 0.40, l_ * 0.52, hh * 0.52), a_ + out_ * 0.007, u, up, 0.01, (V.TWEED, V.MADDER), solid=False, rim=False)
            m.tube([a_ + out_ * 0.012, a_ * 0.5 + apex * 0.5 + out_ * 0.012, apex], 0.016, V.LINEN, V.HONEY, 5)
            # Scalloped valance.
            for e in range(3):
                q0, q1 = a_ + u * l_ * e / 3, a_ + u * l_ * (e + 1) / 3
                Q = np.array([[q0, q0 - UP * 0.16, q0 - UP * 0.18], [(q0 + q1) / 2, (q0 + q1) / 2 - UP * 0.20, (q0 + q1) / 2 - UP * 0.32], [q1, q1 - UP * 0.16, q1 - UP * 0.18]])
                m.sheet(Q, V.FELT, V.SAFFRON if (k * 3 + e) % 2 else V.MADDER, np.array([0.02, 0.12, 0.25])[None, :] * np.ones((3, 1)))
            m.tube([a + UP * -0.1, a + UP * hw, a_ * 1.0 + (apex - a_) * 0.02], 0.030, V.UMBER, V.OAK, 7, 1.0)
            # Guy ropes.
            if k % 2:
                q = a * 1.75
                m.tube([a_, vec(q[0], 0.05, q[2])], 0.009, V.FLAX, V.LINEN, 4)
                m.beam(vec(q[0], -0.2, q[2]), vec(q[0], 0.22, q[2]) + unit(a) * 0.06, 0.05, 0.05, V.UMBER)
        m.log((0, -0.2, 0), (0, top + 0.35, 0), 0.055, V.OAK, V.UMBER, 9, 0.0, True)
        m.spike((0, top + 0.28, 0), 0.7, V.BRASS)
        t = np.linspace(0, TAU, 33)
        m.tube(np.stack([0.24 * np.cos(t), 0 * t + top + 0.95, 0.24 * np.sin(t)], 1), 0.014, V.BRASS) if False else None
        # Ground: rugs and cushions around the pole; an armillary sphere at the height of children.
        for k in range(3):
            q = 0.9 + k * 1.7
            with m.at((math.cos(q) * 1.15, 0.02 + 0.006 * k, math.sin(q) * 1.15), q):
                rug(m, (0, 0, 0), 1.5, 2.1, 0.0)
        for k in range(7):
            q = 2.55 + k * 0.62
            cushion(m, (math.sin(q) * 1.95, 0.11, math.cos(q) * 1.95), (0.50, 0.14, 0.50), V.FELT, (V.SAFFRON, V.MADDER, V.AZURE, V.CREAM)[k % 4])
        with m.into("wood"):
            c = vec(-0.05, 1.25, 0.42)
            for nrm in (vec(0, 1, 0), vec(1, 0.2, 0), vec(0.2, 0.4, 1), unit(vec(1, 1, 0.4))):
                nrm = unit(nrm)
                e = unit(np.cross(nrm, vec(0.3, 0.2, 0.9)))
                f = np.cross(nrm, e)
                m.tube(c + np.outer(np.cos(t), e) * 0.27 + np.outer(np.sin(t), f) * 0.27, 0.010, V.BRASS, sides=5)
            m.turned(c - UP * 0.06, [(0.001, 0), (0.05, 0.02), (0.06, 0.06), (0.05, 0.10), (0.001, 0.12)], V.COPPER, V.METAL, 12)
            m.turned(vec(c[0], 0.02, c[2]), [(0.20, 0), (0.20, 0.03), (0.06, 0.08), (0.03, 0.30), (0.045, 0.60), (0.025, 0.92), (0.02, 0.98)], V.UMBER, V.OAK, 14)
        m.grow("recolte", (-0.9, 0.05, -0.9), sort="crystal", item="cristal_eau")
        m.grow("but", (1.45, 0.05, 0.0), name="tente aux étoiles")
        m.note("anchors", p=vec(0, top + 0.5, 0))
    m.finish(out, "tente", 40)


def stars_on(m, a, u, up, n, l, h, r, layer=V.LINEN, tint=V.SAFFRON):
    """Gold stars sewn on a gore of cloth: a, u, up = its plane, l and h = its base and its height."""
    for su, sv, size in ((0.50, 0.32, 0.17), (0.27, 0.15, 0.08), (0.74, 0.18, 0.09), (0.44, 0.60, 0.08), (0.60, 0.10, 0.05)):
        size *= r.uniform(0.8, 1.15) * h / 2.6 * 1.25
        k, turn = (8 if su == 0.50 else 5), r.uniform(0, 1)
        c = (l * su, h * sv)
        star = shapely.Polygon([(c[0] + math.sin(turn + e * math.pi / k) * size * (0.42 if e % 2 else 1.0), c[1] + math.cos(turn + e * math.pi / k) * size * (0.42 if e % 2 else 1.0)) for e in range(k * 2)])
        m.wall(star, a + n * 0.010, u, up, 0.01, (layer, tint), solid=False, rim=False)


def mat(out):
    """The star mast: a ship's top above the pines, under a parasol of painted night. The sea shows from there."""
    m = Lieu(1008)
    r = m.rng
    mx, mz, yaw = MAST
    y0 = g(mx, mz)
    with m.at((mx, y0, mz), yaw):
        m.log((0, -0.4, 0), (0, NEST + 4.05, 0), 0.135, V.OAK, V.UMBER, 12, 0.012, True, 0.62)
        ring = lambda R, k, y=0.0: vec(math.sin((k + 0.5) * TAU / 8) * R, y, math.cos((k + 0.5) * TAU / 8) * R)
        for y in (2.2, 5.0, 7.8, 10.6):                # iron hoops of the splices
            m.turned((0, y, 0), [(0.150, 0), (0.156, 0.01), (0.156, 0.09), (0.150, 0.10)], V.IRON, V.METAL, 14)
        # Floor on eight braces, rail, open on the side of the ladder.
        R = 1.36
        m.slab(shapely.Polygon([(ring(R, k)[0], -ring(R, k)[2]) for k in range(8)]), NEST, 0.09, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER), 1.0)
        for k in range(8):
            a, b = ring(R - 0.04, k, NEST - 0.13), ring(R - 0.04, k + 1, NEST - 0.13)
            m.beam(a, b, 0.10, 0.09, V.UMBER)
            m.beam(ring(0.10, k, NEST - 1.35), ring(R - 0.12, k, NEST - 0.12), 0.085, 0.085, V.UMBER)
            if k != 7:                           # side 7 looks along +z: the ladder
                m.railing(ring(R - 0.07, k, NEST), ring(R - 0.07, k + 1, NEST), "croix", h=0.92, posts=False)
            m.beam(ring(R - 0.07, k, NEST - 0.05), ring(R - 0.07, k, NEST + 2.50), 0.07, 0.07, V.UMBER, V.OAK)
            m.cube(ring(R + 0.01, k, NEST - 0.03), (0.13, 0.20, 0.03), V.PAINT, V.MADDER if k % 2 else V.SAFFRON, x=ring(1, k + 2) - ring(1, k - 2), bevel=0.01)
        m.ladder((0, 0, R - 0.02), NEST, 0.0, 0.52)
        for y in (1.6, 3.6, 5.6, 7.6, 9.6, 11.2):
            for s_ in (-1, 1):
                m.beam((s_ * 0.06, y, 0.08), (s_ * 0.25, y, R - 0.05), 0.045, 0.045, V.IRON, V.METAL)
        # Parasol: painted night, inside as outside.
        E, ye, apex = 1.85, NEST + 2.42, vec(0, NEST + 3.65, 0)
        for k in range(8):
            a, b = ring(E, k, ye), ring(E, k + 1, ye)
            u, l = unit(b - a), np.linalg.norm(b - a)
            up, h = unit(apex - (a + b) / 2), np.linalg.norm(apex - (a + b) / 2)
            n = unit(np.cross(u, up))
            gore = shapely.Polygon([(0, 0), (l, 0), (l / 2, h)])
            m.wall(gore, a, u, up, 0.02, (V.FELT, V.INK), (V.FELT, V.INK), (V.FELT, V.INK), solid=False, inner="wall")
            m.collide([[a, b, apex]])
            stars_on(m, a, u, up, n, l, h, r)
            stars_on(m, b - n * 0.022, -u, up, -n, l, h, r, V.LINEN, V.HONEY)
            m.tube([a + n * 0.012, (a + apex) / 2 + n * 0.012, apex], 0.017, V.LINEN, V.HONEY, 5)
            m.beam(ring(R - 0.07, k, NEST + 2.42), apex - UP * 0.22, 0.05, 0.05, V.UMBER)
            for e in range(2):
                q0, q1 = a + u * l * e / 2, a + u * l * (e + 1) / 2
                Q = np.array([[q0, q0 - UP * 0.09, q0 - UP * 0.11], [(q0 + q1) / 2, (q0 + q1) / 2 - UP * 0.12, (q0 + q1) / 2 - UP * 0.21], [q1, q1 - UP * 0.09, q1 - UP * 0.11]])
                m.sheet(Q, V.FELT, V.SAFFRON if (k * 2 + e) % 2 else V.MADDER, np.array([0.02, 0.12, 0.25])[None, :] * np.ones((3, 1)))
        # Brass star at the very top, and the pennon of the house.
        top = NEST + 4.05
        m.turned((0, top - 0.06, 0), [(0.09, 0), (0.11, 0.05), (0.05, 0.12), (0.03, 0.30), (0.001, 0.34)], V.BRASS, V.METAL, 14)
        pts = [(math.sin(e * math.pi / 8) * (0.15 if e % 2 else 0.36 if e % 4 == 0 else 0.26), 0.62 + math.cos(e * math.pi / 8) * (0.15 if e % 2 else 0.36 if e % 4 == 0 else 0.26)) for e in range(16)]
        m.wall(shapely.Polygon(pts), (0, top, 0.02), X, UP, 0.04, (V.METAL, V.BRASS), (V.METAL, V.BRASS), (V.METAL, V.BRASS), solid=False, inner="wall")
        P = np.array([[vec(-0.05 - 1.9 * u, top + 0.10 + (v - 0.5) * (0.42 * (1 - 0.72 * u)) - 0.18 * u * u, 0.10 * math.sin(u * 5)) for v in np.linspace(0, 1, 3)] for u in np.linspace(0, 1, 12)])
        m.sheet(P, V.LINEN, V.MADDER, np.linspace(0, 1, 12)[:, None] * np.ones((1, 3)) * 0.9)
        # Telescope on the rail, trained on the sea (the side of +x), and the chart it was read with.
        h = vec(1.02, NEST + 1.10, 0.0)
        m.turned((0.98, NEST, 0.0), [(0.12, 0), (0.12, 0.03), (0.045, 0.08), (0.035, 0.60), (0.055, 0.66), (0.030, 0.72), (0.028, 1.06), (0.05, 1.10)], V.BRASS, V.METAL, 14)
        d = unit(vec(1.0, 0.03, 0.17))
        m.turned(h + UP * 0.08 - d * 0.60, [(0.028, 0), (0.034, 0.01), (0.034, 0.10), (0.045, 0.12), (0.045, 0.52), (0.058, 0.54), (0.058, 1.10), (0.075, 1.13), (0.075, 1.26), (0.06, 1.27), (0.055, 1.20)], V.BRASS, V.METAL, 16, axis=d)
        m.turned(h + UP * 0.15 - d * 0.40, [(0.012, 0), (0.014, 0.01), (0.014, 0.22), (0.012, 0.23)], V.COPPER, V.METAL, 8, axis=d)
        m.collide_box((0.98, NEST + 0.55, 0.0), X, UP, Z, vec(0.08, 0.55, 0.08))
        m.ecrit((-0.62, NEST + 0.012, -0.55), 0.62, 0.62, UP, S["etoiles"], up=vec(0.3, 0, -1))
        cushion(m, (-0.80, NEST + 0.07, 0.10), (0.42, 0.12, 0.42), V.FELT, V.PLUM, "wall")
        m.part("lanterne@jour", (0.42, NEST + 2.35, -0.42), 0.4, 0, 0.6)
        m.grow("vue", (0.42, NEST + 0.05, -0.56), name="Le nid des montreurs d’étoiles")
        m.note("anchors", p=ring(R, 1, NEST - 0.1))
        m.note("anchors", p=ring(R, 5, NEST - 0.1))
    # Long lines of pennants from the nest down to each caravan and to the tent.
    turn = rot(UP, yaw)
    at = lambda k: vec(mx, y0, mz) + turn @ ring(R, k, NEST - 0.18)
    near = lambda q: at(min(range(8), key=lambda k: np.linalg.norm((at(k) - q)[[0, 2]])))
    door = lambda q, dz, h: vec(q[0], g(q[0], q[1]) + h, q[1]) + rot(UP, q[2]) @ vec(0, 0, dz)
    for goal, sag in ((door(BLUE, 2.6, 3.20), 0.9), (door(OLD, 2.4, 3.10), 1.5), (door(GREEN, -2.4, 3.30), 0.5), (vec(-8.6, g(-8.6, -8.4) + 4.75, -8.4), 1.7), (door(RED, -2.4, 3.30), 0.6)):
        a = near(goal)
        fanions(m, a, goal, sag, int(np.linalg.norm(goal - a) / 0.62))
    m.finish(out, "mat", 40)


def camp(out):
    """Between the caravans: the long table, the cold fire, the board of the family, pennants, tomatoes."""
    m = Lieu(1006)
    r = m.rng
    tx, tz = 8.6, -3.6
    y = g(tx, tz)
    with m.at((tx, y, tz), 0.10):
        table(m, 3.4, 0.95, 0.77, V.UMBER, (0, 0, 0), 0.0, "wall")
        for k in range(6):
            s = 1 if k % 2 else -1
            xx = -1.2 + (k // 2) * 1.2
            m.part("assiette", (xx + 0.05 * s, 0.77, s * 0.28), 0.2 + math.pi * (s > 0) + r.uniform(-0.2, 0.2), (V.CELADON, V.AZURE, V.CREAM, V.SAFFRON)[k % 4])
        # Runner, tureen, bread board, fruit: the chairs do not match, nor did the family.
        P = np.array([[(u, 0.778 if abs(u) < 1.71 else 0.778 - (abs(u) - 1.71) * 0.97, v * 0.21) for v in (-1, 0, 1)] for u in np.linspace(-1.98, 1.98, 12)])
        m.sheet(P, V.LINEN, V.MADDER, 0.02)
        for name, xx, zz, a, s in (("faitout", 0.1, 0.0, 0.4, 0.95), ("planche_pain", -0.75, 0.02, 0.2, 0.9), ("bougeoir", 0.72, 0.0, 0.2, 1.0), ("poires", 1.25, 0.05, 0.2, 1.0), ("citron", -1.35, -0.02, 0.4, 1.0)):
            m.prop(name, (xx, 0.78, zz), a, s)
        for name, xx, zz, a, s, q in (("chaise_paille", -1.2, -1.02, 0.1, 1.0, 0.5), ("tabouret_bas", 0.0, -0.95, 0.4, 1.05, 0.5), ("chaise_paille", 1.15, -1.05, -0.2, 1.0, 0.5), ("tabouret_bas", -1.15, 1.0, 1.2, 1.0, 0.5), ("chaise_paille", 0.1, 1.15, 3.4, 1.0, 0.5)):
            m.prop(name, (xx, 0, zz), a, s, q)
        m.prop("chaise_paille", (1.55, 0.18, 1.35), 2.6, 1.0, 0) if False else None
        m.grow("but", (2.35, 0.03, 0.1), name="table commune")
    # Two poles, a line of lanterns above the table.
    pole = [(5.6, -5.6), (12.2, -7.0), MAST[:2]]
    tops = []
    for px, pz in pole:
        yy = g(px, pz)
        if (px, pz) == MAST[:2]:                 # the third pole is the star mast itself
            tops.append(vec(px, yy + 3.95, pz))
            continue
        m.log((px, yy - 0.3, pz), (px, yy + 4.1, pz), 0.065, V.OAK, V.UMBER, 8, 0.02, True, 0.8)
        m.turned((px, yy + 4.05, pz), [(0.07, 0), (0.09, 0.04), (0.10, 0.10), (0.05, 0.16), (0.001, 0.18)], V.MADDER, V.PAINT, 10)
        m.note("anchors", p=vec(px, yy + 4.0, pz))
        tops.append(vec(px, yy + 3.95, pz))
    door = lambda q, dz, h: vec(q[0], g(q[0], q[1]) + h, q[1]) + rot(UP, q[2]) @ vec(0, 0, dz)
    fanions(m, tops[0], tops[1], 0.6); fanions(m, tops[1], door(RED, 2.6, 3.25), 0.45); fanions(m, tops[2], door(GREEN, 2.9, 3.05), 0.5); fanions(m, tops[0], tops[2], 0.7)
    for k in (0.25, 0.5, 0.75):
        p = tops[1] * (1 - k) + tops[2] * k - UP * 0.5 * 4 * k * (1 - k)
        m.part("lampion", p, k * 3, 0, 0.62)
        m.lamp(p - UP * 0.35, 1.0)
    t = np.linspace(0, 1, 13)
    m.tube(np.stack([tops[1] * (1 - k) + tops[2] * k - UP * 0.5 * 4 * k * (1 - k) for k in t]), 0.008, V.FLAX, V.LINEN, 4)
    # Cold fire, tripod, pot, logs to sit on.
    cx, cz = 5.6, 0.4
    y = g(cx, cz)
    for k in range(11):
        a = k * TAU / 11 + r.uniform(-0.1, 0.1)
        m.stone((cx + math.cos(a) * 0.62, y + 0.07, cz + math.sin(a) * 0.62), (0.30, 0.20, 0.24), 0, x=vec(-math.sin(a), 0, math.cos(a)), y=UP, jitter=0.03, bevel=0.04)
    m.disc((cx, y + 0.025, cz), 0.52, UP, V.FELT, V.SOOT, 16)
    for k in range(5):
        a = k * 1.3
        m.log((cx + math.cos(a) * 0.40, y + 0.05, cz + math.sin(a) * 0.40), (cx - math.cos(a) * 0.05, y + 0.16, cz - math.sin(a) * 0.05), 0.045, V.OAK, V.SOOT, 7, 0.02, False)
    for k in range(3):
        a = k * TAU / 3 + 0.3 + math.pi / 3       # no leg between the fire and the log
        m.beam((cx + math.cos(a) * 0.75, y - 0.05, cz + math.sin(a) * 0.75), (cx - math.cos(a) * 0.04, y + 1.55, cz - math.sin(a) * 0.04), 0.035, 0.035, V.IRON, V.METAL)
    m.tube([(cx, y + 1.5, cz), (cx, y + 0.98, cz)], 0.008, V.IRON)
    m.turned((cx, y + 0.62, cz), [(0.05, 0), (0.18, 0.04), (0.21, 0.14), (0.19, 0.28), (0.21, 0.31), (0.19, 0.31), (0.17, 0.14), (0.001, 0.06)], V.SOOT, V.METAL, 16)
    a = np.linspace(0, math.pi, 9)
    m.tube(np.stack([cx + 0.20 * np.cos(a), y + 0.92 + 0.14 * np.sin(a), 0 * a + cz], 1), 0.008, V.IRON)
    m.grow("feu", (cx, y + 0.10, cz), s=1.0, yaw=0.0)
    m.grow("geste", (cx, y + 0.5, cz), name="feu")
    m.grow("geste", (cx + math.cos(0.3) * 1.75, y + 0.45, cz + math.sin(0.3) * 1.75), name="assis", yaw=0.0)
    m.lamp((cx, y + 0.85, cz), 2.4)
    for a, l in ((0.3, 1.5), (2.2, 1.3)):
        c = vec(cx + math.cos(a) * 1.75, y + 0.18, cz + math.sin(a) * 1.75)
        d = vec(-math.sin(a), 0, math.cos(a)) * l / 2
        m.log(c - d, c + d, 0.20, V.OAK, V.UMBER, 11, 0.03, True)
    # The board of the family beside the trail.
    bx, bz = 4.9, 12.6
    y = g(bx, bz)
    with m.at((bx, y, bz), 0.42):
        for s in (-1, 1):
            m.beam((s * 1.12, -0.3, 0), (s * 1.12, 2.45, 0), 0.13, 0.13, V.UMBER, solid=True)
            m.turned((s * 1.12, 2.45, 0), [(0.05, 0), (0.09, 0.05), (0.09, 0.14), (0.001, 0.22)], V.HONEY, V.PAINT, 10)
        m.cube((0, 1.88, 0), (2.5, 0.66, 0.06), V.OAK, V.UMBER, bevel=0.015)
        for s in (-1, 1):
            m.ecrit((0, 1.88, s * 0.034), 2.40, 0.60, Z * s, S["famille"])
        prof = [(1.5, -0.05), (0.02, 0.42)]
        for s in (-1, 1):
            m.beam((s * 1.45, 2.38, 0), (0, 2.86, 0), 0.30, 0.05, V.MADDER, V.PAINT)
        m.ivy((-1.12, 0.8, 0.08), Z, 0.5, 1.7)
    # Tomatoes, in the end.
    for k in range(2):
        z = -10.6 - k * 1.25
        m.part("rang_b", (14.4, g(14.4, z), z), 0.1, 0, 0.9)
    m.part("piquets_a", (13.0, g(13.0, -11.2), -11.2), 0.1); m.prop("arrosoir", (12.5, g(12.5, -10.0), -10.0), 0.6, 1.0)
    # Shafts and a wash tub, a crate of juggling balls.
    for k, (x, z, a) in enumerate(((11.6, -10.0, 0.4), (12.2, 2.9, 1.1))):
        y = g(x, z)
        d = vec(math.cos(a), 0, math.sin(a))
        m.log(vec(x, y + 0.10, z) - d * 1.4, vec(x, y + 0.12, z) + d * 1.4, 0.05, V.OAK, V.UMBER, 7, 0.02, False) if False else None
    m.prop("baquet", (4.2, g(4.2, -9.8), -9.8), 0.3, 1.1, 0.7)
    x, z = 12.4, -0.4
    y = g(x, z)
    m.cube((x, y + 0.20, z), (0.55, 0.40, 0.42), V.PLANK, V.SAFFRON, x=vec(1, 0, 0.4), bevel=0.012, solid=True)
    for k in range(6):
        c = vec(x + 0.14 * math.cos(k * 1.1), y + 0.44, z + 0.11 * math.sin(k * 1.1)) if k < 4 else vec(x - 0.5 - 0.2 * k, y + 0.04, z + 0.2 * k - 0.6)
        m.turned(c - UP * 0.045, [(0.001, 0), (0.035, 0.012), (0.045, 0.045), (0.035, 0.078), (0.001, 0.09)], (V.MADDER, V.SAFFRON, V.AZURE)[k % 3], V.LEATHER, 10)
    for x, z, rad, what, n in ((2.0, -11.0, 2.2, "daisy", 30), (17.5, 1.5, 2.2, "gazania", 26), (18.5, -8.0, 2.6, "marram", 18), (9.5, 11.8, 2.2, "poppy", 26), (-4.5, 11.5, 3.0, "goldenrod", 14), (-12.5, -3.0, 3.0, "heather", 30), (7.0, -8.0, 2.0, "clover", 22), (4.0, 7.0, 1.5, "cornflower", 16)):
        m.grow("semis", (x, 0, z), what=what, r=float(rad), count=n, lo=0.7, hi=1.15)
    for x, z, s in ((3.2, -15.2, 0.95), (13.4, -14.6, 1.05), (17.8, 9.6, 0.9), (-12.4, -13.0, 0.9), (-13.2, 9.0, 1.0), (12.9, -8.3, 0.86)):
        m.grow("pousse", (x, 0, z), what="pine", s=float(s))
    m.grow("depart", (11.3, 0.05, 18.4))
    m.finish(out, "camp", 32)


def cerf_volant(out):
    """The kite of the pine: a paper owl on hazel sticks, with a long tail. Hangs from the origin."""
    m = Lieu(1007)
    top, bottom, side = vec(0, 0.0, 0), vec(0, -2.10, 0.10), 0.86
    for s in (-1, 1):
        P = np.array([[vec(s * u * side * (1 - abs(v - 0.34) / (0.34 if v < 0.34 else 0.66)) , -2.10 * v, 0.10 * v + 0.07 * u) for v in np.linspace(0, 1, 9)] for u in np.linspace(0, 1, 5)])
        m.sheet(P, V.LINEN, V.SAFFRON if s < 0 else V.MADDER, 0.10)
    m.beam(top, bottom, 0.016, 0.016, V.HONEY)
    m.beam((-side, -0.71, 0.03), (side, -0.71, 0.03), 0.014, 0.014, V.HONEY)
    for s in (-1, 1):                            # the eyes
        m.disc((s * 0.24, -0.68, 0.085), 0.15, Z, V.LINEN, V.CREAM, 16, surf="cloth")
        m.disc((s * 0.24, -0.68, 0.094), 0.075, Z, V.LINEN, V.INK, 12, surf="cloth")
    t = np.linspace(0, 1, 16)
    m.wall(shapely.Polygon([(-0.07, 0), (0.07, 0), (0, -0.16)]), (0, -0.80, 0.10), X, UP, 0.01, (V.LINEN, V.INK), solid=False, rim=False)
    tail = np.stack([0.16 * np.sin(t * 7), -2.10 - 2.5 * t, 0.10 + 0.12 * np.cos(t * 5)], 1)
    m.tube(tail, 0.006, V.FLAX, V.LINEN, 4)
    for k in range(2, 16, 2):
        p = tail[k]
        for s in (-1, 1):
            P = np.array([[p + vec(s * 0.15 * u, 0.045 * u * (1 - 2 * v), 0.01 * k % 0.03) for v in (0, 1)] for u in (0, 0.5, 1)])
            m.sheet(P, V.LINEN, (V.AZURE, V.MADDER, V.SAFFRON)[k // 2 % 3], 0.2)
    m.finish(out, "cerf_volant", 20, False)


KITE = vec(12.2, 0, -7.75)
KITE[1] = g(KITE[0], KITE[2]) + 6.1
MODELS = {"bleue": bleue, "rouge": rouge, "verte": verte, "endormie": endormie, "tente": tente, "camp": camp, "mat": mat, "cerf_volant": cerf_volant}
MOVING = {"cerf_volant": (KITE, -0.75)}
FOOT = [[BLUE[0], BLUE[1], BLUE[2], 3.0, 8.2, 0.9], [RED[0], RED[1], RED[2], 3.0, 8.2, 0.9], [RED[0], RED[1] - 2.1, RED[2], 1.8, 4.8, 2.6], [GREEN[0], GREEN[1], GREEN[2], 3.6, 8.0, 0.9], [OLD[0], OLD[1], OLD[2], 2.8, 7.0, 0.8], [-8.6, -8.4, 0.35, 5.8, 5.8, 0.0], [8.6, -3.6, 0.10, 3.6, 2.6, 0.0], [5.6, 0.4, 0.0, 1.8, 1.8, 0.0], [MAST[0], MAST[1], MAST[2], 1.6, 3.6, 0.0]]
CLEAR = [[8.6, -3.4, 5.0, 0.8], [5.6, 0.6, 3.0, 0.8], [8.6, -8.6, 2.6, 0.7], [-4.6, -7.6, 2.6, 0.7], [4.9, 13.8, 2.2, 0.7], [-5.4, 5.6, 2.4, 0.6]]
SKYLINE = [[BLUE[0], 0, BLUE[1] + 2.5, BLUE[2], 2.6, 5.2, 2.7, 3.3], [RED[0] - 2.5, 0, RED[1], RED[2], 2.6, 5.2, 3.0, 3.4], [MAST[0], 0, MAST[1], 0.0, 0.26, 0.26, 0.0, NEST], [MAST[0], 0, MAST[1], 0.4, 2.4, 2.4, NEST - 0.2, NEST + 0.9], [MAST[0], 0, MAST[1], 0.0, 2.9, 2.9, NEST + 2.3, NEST + 3.6], [-8.6, 0, -8.4, 0.35, 5.0, 5.0, 2.1, 4.4]]

if __name__ == "__main__":
    main(MODELS, sys.argv)
