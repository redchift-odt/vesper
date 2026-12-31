"""Le Beffroi: the clock tower, the sheepfold, the dam, the observatory and the windy moor.

    python works_moor.py <raw folder> [name ...]          then sites/works/bake.gd
"""
import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from ruinlib import BRICK, CONCRETE, CRACKED, FLOOR, PLANKS, RUBBLE, SECTION, UP
from works_lib import *

S = 5.6              # half width of the tower
T = 1.3              # thickness of its walls
RISE, FLIGHTS = 3.94, 8
ROOM = 31.5          # floor of the clock room
DIAL = 36.1          # axis of the dials
BELFRY = 40.6
CORNICE = 48.0


def round_arch(c, y0, w, h, n=11):
    a = np.linspace(0, np.pi, n)
    return Polygon([(c - w / 2, y0), *np.stack([c - np.cos(a) * w / 2, y0 + h - w / 2 + np.sin(a) * w / 2], 1), (c + w / 2, y0)][::-1])


def pointed(c, y0, w, h, n=7):
    """Lancet: two arcs struck from the opposite springers."""
    a = np.linspace(0, np.pi / 3, n)
    k = h - w * np.sin(np.pi / 3)
    left = np.stack([c + w / 2 - np.cos(a) * w, y0 + k + np.sin(a) * w], 1)
    right = np.stack([c - w / 2 + np.cos(a[::-1]) * w, y0 + k + np.sin(a[::-1]) * w], 1)
    return Polygon([(c - w / 2, y0), *left, *right[1:], (c + w / 2, y0)][::-1])


def voussoirs(b, f, c, y0, w, h, d=0.42, proud=0.06, n=11, layer=PALE):
    """Dressed stones round a round-headed opening."""
    m = b.m
    r, ys = w / 2, y0 + h - w / 2
    for i in range(n):
        t = np.pi * (i + 0.5) / n
        p = f.at(c - np.cos(t) * (r + d / 2), ys + np.sin(t) * (r + d / 2), -proud / 2 + 0.06)
        if not b.ok(p, 0.0):
            continue
        rad = unit(f.U * -np.cos(t) + UP * np.sin(t))
        tall = d * (1.35 if i == n // 2 else 1.0)
        m.box(p + rad * (tall - d) / 2 + f.N * b.rng.uniform(-0.01, 0.015), (np.pi * (r + d / 2) / n * 0.985, tall, 0.12 + proud), layer, 0, x=np.cross(rad, f.N), y=rad, wear=0.4)
    k = 0
    y = y0
    while y < ys - 0.1:
        hh = min(0.42, ys - y)
        for s in (-1, 1):
            dd = d * (1.25 if (k + (s > 0)) % 2 else 0.85)
            p = f.at(c + s * (r + dd / 2), y + hh / 2, -proud / 2 + 0.06)
            if b.ok(p, 0.0):
                m.box(p, (dd, hh * 0.98, 0.12 + proud), layer, 0, x=f.U, wear=0.4)
        y += hh
        k += 1


def hand(m, c, U, V, N, a, l, w):
    """Hand of a great clock, at the angle a from the top (clockwise seen from N)."""
    rad, tan = U * np.sin(a) + V * np.cos(a), U * np.cos(a) - V * np.sin(a)
    pts = np.array([-rad * l * 0.2 + tan * w * 0.35, -rad * l * 0.2 - tan * w * 0.35, -tan * w * 0.5, rad * l * 0.62 - tan * w * 0.85, rad * l, rad * l * 0.62 + tan * w * 0.85, tan * w * 0.5])
    m.cut(Polygon(np.stack([pts @ U, pts @ V], 1)), c, U, V, 0.05, IRON, 0, solid=False)


def dial(m, c, U, N, r, clock=(4.78, 0.0), glass=0.7):
    """Skeleton dial: iron rings and numerals over opal panes. Seen from both sides. clock=None: its hands are models."""
    rng = m.rng
    U, N = unit(U), unit(N)
    V = np.cross(N, U)
    at = lambda a, q: c + (U * np.sin(a) + V * np.cos(a)) * q          # a = hour angle, clockwise from the top
    for q, w, d in ((r, 0.16, 0.22), (r * 0.68, 0.09, 0.14), (r * 0.93, 0.05, 0.1), (r * 0.14, 0.2, 0.2)):
        m.lathe(c - N * d / 2, [(q - w / 2, 0), (q + w / 2, 0), (q + w / 2, d), (q - w / 2, d), (q - w / 2, 0)], IRON, 0, 48 if q > 1 else 16, axis=N)
    strokes = {1: "I", 2: "II", 3: "III", 4: "IIII", 5: "V", 6: "VI", 7: "VII", 8: "VIII", 9: "IX", 10: "X", 11: "XI", 12: "XII"}
    for h in range(1, 13):
        a = TAU * h / 12
        rad, tan = at(a, 1) - c, U * np.cos(a) - V * np.sin(a)
        glyphs = strokes[h]
        width = {"I": 0.085, "V": 0.21, "X": 0.21}
        total = sum(width[g] for g in glyphs) * r / 2.6
        x = -total / 2
        lo, hi = r * 0.71, r * 0.9
        for g in glyphs:
            w = width[g] * r / 2.6
            xm = x + w / 2
            pairs = {"I": [(xm, xm)], "V": [(xm - w * 0.36, xm), (xm + w * 0.36, xm)], "X": [(xm - w * 0.36, xm + w * 0.36), (xm + w * 0.36, xm - w * 0.36)]}[g]
            for top, foot in pairs:
                m.bar(c + rad * lo + tan * foot, c + rad * hi + tan * top, 0.055 if g == "I" or top < foot else 0.03, 0.07, IRON, 0, up=N)
            x += w
        m.bar(c + rad * r * 0.2, c + rad * r * 0.66, 0.045, 0.08, IRON, 0, up=N, caps=False)
    for k in range(60):
        a = TAU * k / 60
        m.bar(at(a, r * 0.945), at(a, r * 0.985), 0.05 if k % 5 else 0.1, 0.06, IRON, 0, up=N, caps=False)
    # Panes: one per hour between two rings, some gone.
    for k in range(12):
        for q0, q1 in ((0.16, 0.68), (0.68, 1.0)):
            if rng.random() > glass:
                continue
            a = np.linspace(TAU * k / 12, TAU * (k + 1) / 12, 5) + TAU / 24 * 0
            ring = [at(t, r * q0) for t in a] + [at(t, r * q1) for t in a[::-1]]
            p = np.array(ring) - N * 0.02
            tri = [[i, i + 1, 9 - i] for i in range(4)] + [[i + 1, 8 - i, 9 - i] for i in range(4)]
            t = np.array(tri)
            if np.cross(p[t[0][1]] - p[t[0][0]], p[t[0][2]] - p[t[0][0]]) @ N < 0:
                t = t[:, ::-1]
            m.add(p, N, np.stack([(p - c) @ U, (p - c) @ V], 1), 0, t, 0, 0, tan=U, surf="glass")
    # Hands.
    if clock:
        hand(m, c + N * 0.2, U, V, N, clock[0] / 12 * TAU, r * 0.58, 0.2)
        hand(m, c + N * 0.28, U, V, N, (clock[0] % 1) * TAU, r * 0.9, 0.13)
    m.pipe([c - N * 0.4, c + N * 0.34], 0.09, BRASS, 0, 10)


# The arbors of the clock: (x, y) on the frame, then their wheels (radius, width, teeth, z, layer). sites/beffroi.gd turns them.
ARBORS = [((-1.05, 1.15), [(0.92, 0.1, 64, 0.18, BRASS), (0.36, 0.14, 24, -0.32, CAST)]), ((0.2, 1.42), [(0.52, 0.09, 40, 0.18, BRASS), (0.2, 0.1, 16, -0.1, CAST)]),
          ((1.02, 1.36), [(0.66, 0.08, 52, -0.1, BRASS)]), ((1.5, 2.12), [(0.3, 0.07, 24, -0.1, BRASS)]), ((-0.35, 2.0), [(0.42, 0.07, 36, -0.32, BRASS)])]
MOVEMENT, DEPTH = vec(-0.2, ROOM, -2.35), 1.5


def arbor(i):
    """One axle of the movement and its wheels, around its own axis (z)."""
    def make(out):
        m = Works(780 + i)
        with m.steel():
            for r, w, teeth, z, lay in ARBORS[i][1]:
                m.gear(vec(0, 0, z), Z, r, w, teeth, lay)
            m.pipe([vec(0, 0, -DEPTH / 2 - 0.08), vec(0, 0, DEPTH / 2 + 0.08)], 0.045, CAST, 0, 8)
            if i == 0:                                       # drum and its cable, and the winding handle in front
                m.pipe([vec(0, 0, -DEPTH / 2 + 0.05), vec(0, 0, -0.42)], 0.3, CORRODED, BROWN, 16)
                for k in range(7):
                    m.lathe(vec(0, 0, -DEPTH / 2 + 0.08 + k * 0.036), [(0.3, 0), (0.317, 0.018), (0.3, 0.036)], IRON, 0, 14, axis=Z)
                m.pipe([vec(0, 0, DEPTH / 2 + 0.05), vec(0, 0, DEPTH / 2 + 0.22)], 0.055, BRASS, 0, 8)
                m.bar(vec(0, 0.06, DEPTH / 2 + 0.2), vec(0, -0.42, DEPTH / 2 + 0.2), 0.07, 0.035, CAST, 0, up=Z)
                m.lathe(vec(0, -0.38, DEPTH / 2 + 0.21), [(0.02, 0), (0.034, 0.03), (0.03, 0.2), (0.001, 0.22)], DOORS, BRICKRED, 9, axis=Z)
        m.finish(out, f"beffroi_axe_{i}", rays=16, ground=False, cell=0, reach=1.0)
    return make


def swing(out):
    """The pendulum, hung from the origin: it goes down the whole shaft of the tower."""
    m = Works(790)
    y = 5.6 - (ROOM + 0.4)
    with m.steel():
        m.rod([vec(0, 0, 0), vec(0, y + 0.6, 0)], 0.05, CAST, 0, 8)
        m.lathe(vec(0, y, 0.16), [(0.001, 0), (0.6, 0.02), (0.82, 0.1), (0.82, 0.16), (0.6, 0.26), (0.001, 0.3)], BRASS, 0, 32, axis=-Z)
        m.box((0, y + 0.9, 0), (0.24, 0.5, 0.12), BRASS, 0)
    m.finish(out, "beffroi_balancier", rays=12, ground=False, cell=0, reach=1.0)


def hands(name, l, w):
    def make(out):
        m = Works(791)
        with m.steel():
            hand(m, vec(0, 0, 0), X, UP, Z, 0.0, l, w)
        m.finish(out, name, rays=12, ground=False, cell=0, reach=1.0)
    return make


def movement(m, o):
    """The works of the clock on their iron frame; o = middle of the floor under them."""
    o = np.asarray(o, float)
    L, W, H = 3.6, 1.5, 2.3
    for sz in (-1, 1):
        for sx in (-1, 1):
            m.bar(o + vec(sx * L / 2, 0, sz * W / 2), o + vec(sx * L / 2, H, sz * W / 2), 0.13, 0.13, CAST, 0, up=X)
            m.lathe(o + vec(sx * L / 2, H, sz * W / 2), [(0.1, 0), (0.13, 0.1), (0.08, 0.22), (0.001, 0.26)], BRASS, 0, 10)
        for y in (0.1, 1.1, H - 0.05):
            m.bar(o + vec(-L / 2, y, sz * W / 2), o + vec(L / 2, y, sz * W / 2), 0.09, 0.12, CAST, 0)
        m.bar(o + vec(-L / 2, 0.1, sz * W / 2), o + vec(0, 1.1, sz * W / 2), 0.06, 0.08, CAST, 0)
        m.bar(o + vec(L / 2, 0.1, sz * W / 2), o + vec(0, 1.1, sz * W / 2), 0.06, 0.08, CAST, 0)
    for sx in (-1, 1):
        for y in (0.1, H - 0.05):
            m.bar(o + vec(sx * L / 2, y, -W / 2), o + vec(sx * L / 2, y, W / 2), 0.09, 0.12, CAST, 0)

    # Bevel gears and shafts: up, across to the middle of the room, up again, then out to the four dials.
    a, y = vec(o[0] + 0.2, o[1] + 1.5, o[2]), DIAL - 1.5
    hub = vec(0, DIAL, 0)
    m.pipe([a, vec(a[0], y, a[2])], 0.05, CAST, 0, 8)
    m.pipe([vec(a[0], y, a[2]), vec(0, y, 0)], 0.045, CAST, 0, 8)
    m.pipe([vec(0, y, 0), hub], 0.05, CAST, 0, 8)
    for p, axis in ((vec(a[0], y - 0.28, a[2]), UP), (vec(a[0], y, a[2] + 0.28), Z), (vec(0, y, -0.28), Z), (vec(0, y + 0.28, 0), UP), (hub - UP * 0.3, UP)):
        m.gear(p, axis, 0.3, 0.07, 22, BRASS, spokes=4)
    for d in (X, -X, Z, -Z):
        m.gear(hub + d * 0.3, d, 0.28, 0.07, 22, BRASS, spokes=4)
        m.pipe([hub + d * 0.2, hub + d * (S - 0.8)], 0.04, CAST, 0, 8)
    m.collide_box(o + UP * H / 2, X, UP, Z, vec(L / 2, H / 2, W / 2))


def bell(m, c, r):
    """Bell hanging by its crown at c, mouth down."""
    h = r * 1.62
    prof = np.array([(1.0, 0.0), (0.985, 0.05), (0.9, 0.18), (0.79, 0.4), (0.7, 0.66), (0.64, 0.95), (0.61, 1.2), (0.55, 1.36), (0.4, 1.47), (0.12, 1.54), (0.001, 1.55)])
    m.lathe(c - UP * h, prof * [r, r * 1.62 / 1.55], BRASS, 0, 40)
    m.lathe(c - UP * h, (prof[:-2] * [0.9, 1.0] - [0, 0.02]) * [r, r * 1.62 / 1.55], BRASS, 0, 40)
    for y, k in ((0.22, 0.89), (0.27, 0.87), (1.12, 0.63), (1.18, 0.625)):
        m.lathe(c - UP * h + UP * y * r, [(r * k, -0.03), (r * k + 0.035, 0), (r * k, 0.03)], BRASS, 0, 40)
    m.rod([c - UP * 0.2, c - UP * h * 0.75, c - UP * (h + 0.12) + X * 0.18], 0.05, CAST, 0, 8)
    m.lathe(c - UP * (h + 0.3) + X * 0.2, [(0.001, 0), (0.13, 0.06), (0.15, 0.16), (0.1, 0.28), (0.001, 0.33)], CAST, 0, 14)
    m.collide_ring(c - UP * h, r * 0.86, h, 10, lid=0.0)


def nave(b, land):
    """What is left of the hall the tower stood against: two walls of tall windows running down to nothing, and its gable."""
    m, rng = b.m, b.rng
    x0, x1, zz, base = 6.9, 27.0, 6.0, 1.2
    south, north, gable = Collapse(81), Collapse(82), Collapse(83)
    south.slope((1, 0), 8.0, 24.0, 16.5, 4.2, 0.8, 2.4)
    south.bite((19.5, 6.0, zz), (2.6, 4.0, 2.0), 0.35)
    north.slope((1, 0), 10.0, 27.0, 15.5, 8.5, 1.0, 2.6)
    north.bite((13.5, 13.0, -zz), (3.2, 5.0, 2.0), 0.35)
    gable.slope((0, -1), -4.0, 6.5, 24.0, 9.5, 1.2, 1.8)
    H, T2 = 13.6, 0.95
    W = x1 - x0

    def ok(F, p, bias=0.0):
        return F(np.atleast_2d(p), bias, 0.4).min() > 0.1
    for F, f, s in ((south, Flat(vec(x0, 0, zz), X), 1), (north, Flat(vec(x1, 0, -zz), -X), -1)):
        us = [2.9 + 4.7 * k for k in range(4)]
        us = us if s > 0 else [W - u for u in us][::-1]
        wins = [pointed(u, 4.4, 1.9, 6.6) for u in us]
        if s > 0:
            wins[2] = shapely.union_all([wins[2], round_arch(us[2], -1.0, 1.9, 4.6)])       # the way in, under a broken window
        m.stone(rect(0, -2.2, W, H).difference(shapely.union_all(wins)), f.O, f.U, UP, T2, BLOCKS, back=BLOCKS, rim=PALE, field=F, us=np.arange(2.4, W, 2.4), vs=[4.0, 8.0], front_cell=lambda u, v: (BLOCKS, 0), rough=0.12)
        for u in us:
            keep, b.F = b.F, F
            voussoirs(b, f, u, 4.4, 1.9, 6.0, 0.34, 0.08, n=9)
            b.F = keep
            if ok(F, f.at(u, 9.6), 0.8):                 # stem of the tracery
                m.stone(rect(u - 0.09, 4.4, u + 0.09, 9.4), f.O - f.N * 0.35, f.U, UP, 0.22, PALE, chips=0.3)
        for k in range(5):                                # buttresses between the windows
            u = (0.55 if k == 0 else (us[k - 1] + us[k]) / 2 if k < 4 else W - 0.8)
            for lo, hi, o in ((-2.2, 6.0, 1.25), (6.0, 10.6, 0.75)):
                m.stone(rect(u - 0.5, lo, u + 0.5, hi), f.O + f.N * o, f.U, UP, o + 0.05, PALE, field=F, chips=0.8, back_face=False, bias=0.2)
                if ok(F, f.at(u, hi + 0.8), 0.2):
                    p = [f.at(u - 0.5, hi, -o), f.at(u + 0.5, hi, -o), f.at(u + 0.5, hi + 0.8, -0.02), f.at(u - 0.5, hi + 0.8, -0.02)]
                    n = unit(np.cross(p[1] - p[0], p[3] - p[0]))
                    m.add(p, n, [[0, 0], [1, 0], [1, 1], [0, 1]], SLATES, [[0, 1, 2], [0, 2, 3]], 0.5, 0, tan=f.U)
    # Gable with its great window.
    f = Flat(vec(x1 + 0.3, 0, zz + 0.4), -Z)
    W2 = 2 * zz + 0.8
    c = W2 / 2
    big = pointed(c, 4.2, 5.4, 10.6, 11)
    shape = Polygon([(0, -2.2), (W2, -2.2), (W2, 13.4), (c, 21.0), (0, 13.4)])
    m.stone(shape.difference(big), f.O, f.U, UP, 1.05, BLOCKS, back=BLOCKS, rim=PALE, field=gable, us=np.arange(2.2, W2, 2.2), vs=[4.0, 8.0, 12.0], rough=0.12)
    n = 13
    edge = np.array(big.exterior.coords)[1:-2]
    for p, q in zip(edge[:-1], edge[1:]):                 # moulded arch
        if ok(gable, f.at((p[0] + q[0]) / 2, (p[1] + q[1]) / 2 + 0.3), 0.0):
            m.bar(f.at(*p, 0.1), f.at(*q, 0.1), 0.3, 0.42, PALE, 0, up=f.N, wear=0.5)
    for u, top in ((c - 1.35, 10.2), (c, 9.4), (c + 1.35, 6.4)):
        m.stone(rect(u - 0.12, 4.2, u + 0.12, top), f.O - f.N * 0.4, f.U, UP, 0.28, PALE, chips=0.4)
    a = np.linspace(0.15, np.pi * 1.55, 15)              # half a rose still holds in the head of the window
    ring = [f.at(c - 0.75 - np.cos(t) * 1.15, 11.3 + np.sin(t) * 1.15, 0.52) for t in a]
    for p, q in zip(ring[:-1], ring[1:]):
        m.bar(p, q, 0.2, 0.26, PALE, 0, up=f.N, wear=0.4)
    for s, t0 in ((-1, 10.2), (1, 9.4)):
        m.bar(f.at(c - 1.35 if s < 0 else c, t0, 0.52), f.at(c - 1.95 if s < 0 else c - 0.35, 10.6, 0.52), 0.2, 0.24, PALE, 0, up=f.N, caps=False)
    # Scar of the roof on the tower, stumps of the pillars, drums and blocks in the grass.
    for s in (-1, 1):
        m.bar(vec(S + 0.1, 13.4, s * 6.2), vec(S + 0.1, 21.4, 0), 0.34, 0.36, PALE, 0, up=X, wear=0.7)
    for i, (x, h) in enumerate(((11.6, 6.4), (16.2, 3.1), (20.8, 1.3))):
        for s in (-1, 1):
            h2 = h * (1 if s < 0 else 0.55)
            g = float(land(x, s * 2.9)) - land.y
            p = vec(x, g - 0.5, s * 2.9)
            m.lathe(p, [(0.72, 0), (0.72, 0.8), (0.6, 0.95), (0.46, 1.05), (0.46, 0.5 + h2), (0.001, 0.62 + h2)], PALE, 0, 12)
            m.collide_ring(p, 0.5, 0.5 + h2, 8)
            if h2 > 5:
                m.lathe(p + UP * (0.5 + h2), [(0.46, -0.1), (0.62, 0.15), (0.8, 0.5), (0.8, 0.72), (0.001, 0.75)], PALE, 0, 12)
    for i in range(30):
        x, z = rng.uniform(8, 28), rng.choice([-1, 1]) * rng.uniform(2.0, 11.0)
        s = rng.uniform(0.35, 1.05)
        m.box((x, float(land(x, z)) - land.y + s * 0.16, z), (s * 1.3, s * 0.62, s * 0.8), PALE if i % 3 else BLOCKS, 0, x=unit(vec(rng.normal(), rng.normal() * 0.22, rng.normal())), solid=s > 0.6, wear=0.8)
    # Green: ivy on both faces, grass on the broken tops, thorns where the choir was.
    m.climb(vec(12.2, 6.2, zz + 0.02), Z, X, 1.1, 5.4, "ivy")
    m.leaves(vec(8.9, 7.0, zz + 0.02), Z, X, 1.0, 6.0)
    m.leaves(vec(22.0, 3.6, zz + 0.02), Z, X, 1.4, 2.6)
    m.leaves(vec(12.0, 5.2, -zz - 0.02), -Z, X, 2.0, 4.2)
    m.leaves(vec(17.0, 6.4, -zz + T2 + 0.02), Z, X, 1.1, 5.2)
    m.leaves(vec(24.4, 6.2, -zz + T2 + 0.02), Z, X, 1.5, 5.0)
    m.leaves(vec(x1 + 0.32, 6.6, zz - 0.8), X, Z, 0.9, 6.4)
    m.leaves(vec(x1 + 0.32, 4.6, -zz + 0.6), X, Z, 1.0, 4.4)
    for x in np.arange(8.0, 24.0, 1.3):
        for F, z in ((south, zz - T2 / 2), (north, -zz + T2 / 2)):
            y = next((v for v in np.arange(H, 2.0, -0.25) if F(np.array([[x, v, z]]), 0.0, 0.4)[0] > 0.15), 0)
            if y > 2.5 and rng.random() < 0.8:
                m.meadow(vec(x, y - 0.1, z), 0.6, 0.35, 1.2)
                m.fringe(vec(x - 0.6, y - 0.4, z + 0.55), vec(x + 0.6, y - 0.4, z + 0.55), Z, 3.6, 0.5, 0.45)
                m.fringe(vec(x - 0.6, y - 0.4, z - 0.55), vec(x + 0.6, y - 0.4, z - 0.55), -Z, 3.0, 0.6, 0.55)
    for x, z, s in ((14.0, 0.4, 0.62), (23.6, -3.4, 0.7), (18.6, 9.6, 0.55)):
        m.tree(vec(x, float(land(x, z)) - land.y - 0.05, z), s)
    for x, z in ((9.4, -3.8), (18.0, -4.2), (25.2, 3.6), (11.0, 7.8), (21.6, 7.4)):
        m.bush(vec(x, float(land(x, z)) - land.y - 0.05, z), rng.uniform(0.7, 1.1))
    for x in np.arange(9.0, 27.0, 3.0):
        for z in (-3.6, -0.6, 2.4):
            m.meadow(vec(x, float(land(x, z)) - land.y + 0.02, z), 1.5, 1.5, 1.0)
    m.anchor(vec(x1 - 0.2, 14.6, zz - 2.2))
    m.anchor(vec(x0 + 2.2, 12.6, zz - 0.5))


def beffroi(out):
    land = Land("beffroi")
    b = Hall(71)
    m = b.m
    rng = b.rng
    I = S - T                                   # half width of the shaft inside
    b.F.bite((-S, 18.6, -0.3), (3.4, 6.6, 3.7), 0.30)          # breach that lets the evening in
    b.F.bite((0.7, 36.0, -S - 0.6), (2.9, 3.5, 2.0), 0.22)     # the northern dial went down one winter

    b.F.bite((S + 0.3, 45.5, -S), (2.9, 4.4, 3.3), 0.28)       # corner of the belfry gone
    b.F.bite((3.4, 53.5, -3.6), (3.6, 5.6, 3.6), 0.25)
    faces = {k: Face(k, -S, -S, 2 * S, 2 * S) for k in "snew"}
    corners = shapely.MultiLineString([[(0, -9), (0, 99)], [(2 * S, -9), (2 * S, 99)]])

    with m.steel():
        # ---- shaft and clock storey
        for key, f in faces.items():
            cuts = [pointed(S, 8.2, 1.15, 3.6), pointed(S, 26.8, 1.15, 3.4)]
            if key != "w":
                cuts.append(pointed(S, 17.0, 1.15, 3.6))
            cuts.append(shapely.Point(S, DIAL).buffer(2.62, 12))
            if key == "s":
                cuts = [round_arch(S, -1.0, 2.5, 4.7)] + cuts[1:]
            side = "ns" if key in "ns" else "ew"
            m.stone(rect(0, -2.5, 2 * S, BELFRY).difference(shapely.union_all(cuts)), f.O, f.U, UP, T, BLOCKS, back=BLOCKS, rim=PALE, field=b.F, us=[2.0, 4.2, 7.0, 9.2], vs=[1.4, 6, 13.6, 20, 26, 31.0, ROOM + 1],
                    front_cell=lambda u, v: (PALE, 0) if v > 31.0 or v < 1.4 else (BLOCKS, 0), hidden=corners if side == "ns" else None, sealed=corners if side == "ew" else None)
            # Corner buttresses, stepping back twice.
            for lo, hi, out_, w in ((-2.5, 13.6, 0.95, 2.1), (13.6, 26.0, 0.62, 1.85), (26.0, 39.6, 0.32, 1.6)):
                for u0, u1 in ((-out_, w), (2 * S - w, 2 * S + out_)):
                    m.stone(rect(u0, lo, u1, hi), f.O + f.N * out_, f.U, UP, out_ + 0.05, BLOCKS, field=b.F, vs=np.arange(4, hi, 5.0), front_cell=lambda u, v: (PALE, 0), chips=0.7, bevel=0.045, back_face=False, bias=0.1)
                    # Sloped weathering on each step.
                    p = [f.at(u0, hi, -out_), f.at(u1, hi, -out_), f.at(u1, hi + 0.75, -out_ * 0.3), f.at(u0, hi + 0.75, -out_ * 0.3)]
                    if b.ok(np.array(p), 0.2):
                        n = unit(np.cross(p[1] - p[0], p[3] - p[0]))
                        m.add(p, n, [[u0, 0], [u1, 0], [u1, 1.0], [u0, 1.0]], PALE, [[0, 1, 2], [0, 2, 3]], 0.6, 0, tan=f.U)
                        m.collide(np.array(p)[[[0, 1, 2], [0, 2, 3]]])
            # String courses.
            for v, k in ((1.4, 1.2), (13.6, 1.0), (26.0, 1.0), (31.0, 1.5), (BELFRY - 0.5, 1.7)):
                for u0, u1 in (((1.7, S - 1.85), (S + 1.85, 2 * S - 1.7)) if key == "s" and v < 2 else ((1.7, 2 * S - 1.7),)):
                    b.moulding(f, v, [(0, -0.05), (0.08 * k, 0.03), (0.24 * k, 0.17 * k), (0.24 * k, 0.29 * k), (0, 0.46 * k)], PALE, u0=u0, u1=u1, block=(0.8, 1.7), ends=ROCK)
            # Clock: stone ring, skeleton dial.
            c = f.at(S, DIAL, 0.0)
            for i in range(28):
                t = TAU * (i + 0.5) / 28
                r = f.U * np.cos(t) + UP * np.sin(t)
                if not b.ok(c + r * 2.92, 0.0):
                    continue
                m.box(c + r * 2.92 + f.N * (0.05 + rng.uniform(-0.01, 0.015)), (TAU * 2.92 / 28 * 0.985, 0.6 if i % 7 else 0.8, 0.34), PALE, 0, x=np.cross(r, f.N), y=r, wear=0.4)
            if key != "n":
                dial(m, f.at(S, DIAL, 0.42), f.U, f.N, 2.55, clock=None, glass=0.86 if key in "sw" else 0.6)
                m.spot("dial_" + key, f.at(S, DIAL, 0.42))
            if key != "s":
                voussoirs(b, f, S, 8.2, 1.15, 3.2, 0.3, n=7)
        voussoirs(b, faces["s"], S, 0.0, 2.5, 3.7, 0.55, 0.14, 13)

        # ---- belfry: four great bays under the cornice
        for key, f in faces.items():
            bays = [round_arch(S - 1.95, BELFRY + 1.05, 2.7, 5.6), round_arch(S + 1.95, BELFRY + 1.05, 2.7, 5.6)]
            side = "ns" if key in "ns" else "ew"
            m.stone(rect(0, BELFRY - 0.02, 2 * S, CORNICE).difference(shapely.union_all(bays)), f.O - f.N * 0.12, f.U, UP, 0.85, PALE, rim=ROCK, field=b.F, us=[S], vs=[BELFRY + 1.05, 44, 46.4],
                    hidden=corners if side == "ns" else None, sealed=corners if side == "ew" else None)
            for c in (S - 1.95, S + 1.95):
                g = Flat(f.O - f.N * 0.12, f.U)
                voussoirs(b, g, c, BELFRY + 1.05, 2.7, 5.6, 0.36, n=11)
            b.moulding(f, CORNICE - 0.7, [(-0.12, -0.1), (0.1, 0.0), (0.34, 0.3), (0.6, 0.42), (0.6, 0.62), (0.3, 0.74), (-0.5, 0.74)], PALE, u0=-0.55, u1=2 * S + 0.55, block=(1.0, 1.9), ends=ROCK)
            for u in np.arange(0.4, 2 * S, 0.9):
                p = f.at(u, CORNICE - 0.98, -0.12)
                if b.ok(p, 0.0):
                    m.box(p, (0.34, 0.5, 0.5), PALE, 0, x=f.U, wear=0.5)
        # Gargoyles at the corners, good for a hook.
        for sx in (-1, 1):
            for sz in (-1, 1):
                p = vec(sx * (S + 0.2), 39.9, sz * (S + 0.2))
                d = unit(vec(sx, 0.12, sz))
                if b.ok(p, 0.3):
                    m.bar(p - d * 0.5, p + d * 1.5, 0.42, 0.46, PALE, 0, wear=0.6)
                    m.bar(p + d * 1.4 + UP * 0.12, p + d * 1.95 + UP * 0.2, 0.34, 0.34, PALE, 0, wear=0.8)
                    m.anchor(p + d * 1.4 + UP * 0.1)
                q = vec(sx * (S + 0.7), 25.4, sz * (S + 0.7))
                if (sx, sz) != (-1, 1):
                    m.bar(q - d * 0.6, q + d * 0.9, 0.36, 0.4, PALE, 0, wear=0.7)
                    m.anchor(q + d * 0.8 + UP * 0.1)

        # ---- stairs round the shaft, two flights of them down
        w = 1.35
        run = 2 * I - 2 * w
        turn = [(vec(I, 0, I), -Z, -X), (vec(I, 0, -I), -X, Z), (vec(-I, 0, -I), Z, X), (vec(-I, 0, I), X, -Z)]       # corner, direction, towards the middle
        n = 20
        for k in range(FLIGHTS):
            corner, d, inw = turn[k % 4]
            lo = 0.3 + (ROOM - 0.3) / FLIGHTS * k
            H = (ROOM - 0.3) / FLIGHTS
            a = corner + d * w
            last = {4: 7, 6: 4}.get(k, n)               # steps still there
            pts = [(0, -0.45)]
            for i in range(last):
                pts += [(run * i / n, H * (i + 1) / n), (run * (i + 1) / n, H * (i + 1) / n)]
            e = run * last / n
            pts += [(e, H * last / n - 0.5), (0.0, -0.45)]
            # Plate seen from the middle of the tower: normal = inwards.
            U = d if np.cross(d, UP) @ inw > 0 else -d
            poly = Polygon([(p[0] if U @ d > 0 else -p[0], p[1]) for p in pts]).buffer(0)
            m.stone(poly, a + UP * lo + inw * w, U, UP, w + 0.05, PALE, chips=0.8, bevel=0.02, solid=False, back_face=False)
            z = unit(d * run + UP * H)
            L = np.hypot(run, H) * last / n
            y = np.cross(z, np.cross(UP, d))
            m.collide_box(a + UP * (lo + H / n * 0.5) + inw * w / 2 + z * L / 2 - y * 0.2, np.cross(UP, d), y, z, vec(w / 2, 0.2, L / 2))
            # Landing at the head, on its corbels.
            nc = turn[(k + 1) % 4][0]
            cc = vec(nc[0] - np.sign(nc[0]) * w / 2, lo + H - 0.17, nc[2] - np.sign(nc[2]) * w / 2)
            if k < FLIGHTS - 1:
                m.box(cc, (w + 0.02, 0.34, w + 0.02), PALE, 0, solid=True, wear=0.5)
                m.box(cc - UP * 0.4 + vec(np.sign(nc[0]), 0, np.sign(nc[2])) * 0.25, (w * 0.62, 0.5, w * 0.62), PALE, 0, wear=0.4)
            if k in (4, 6):
                # The pier under the next landing: rough stone and ivy to climb when the steps are gone.
                hh = H + 1.2
                m.box(cc - UP * (0.17 + hh / 2), (w, hh, w), DRYSTONE, 0, solid=True, wear=0.5)
                m.climb(cc - UP * (hh / 2) - d * (w / 2 + 0.02), -d, np.cross(UP, -d) * 1.0, w / 2 - 0.02, hh / 2 + 0.15, "ivy")
                for j in range(4):                       # stumps of steps in the wall
                    i = last + 2 + j * 3
                    if i < n - 1:
                        p = a + d * run * (i + 0.5) / n + UP * (lo + H * (i + 0.5) / n) - inw * 0.05
                        m.box(p + inw * 0.44, (abs(d[0]) * 0.48 + abs(inw[0]) * 1.02, 0.24, abs(d[2]) * 0.48 + abs(inw[2]) * 1.02), PALE, 0, solid=True, wear=0.9)
            elif k > 0:
                p, q = a + inw * (w - 0.06) + UP * (lo + 0.2), a + inw * (w - 0.06) + d * run + UP * (lo + H)
                m.rail([p, q], h=0.95, layer=IRON, tint=0, broken=0.25, gap=1.0, mid=1)

        # ---- floors, beams, clock room
        m.stone(rect(-I - 0.1, -I - 0.1, I + 0.1, I + 0.1), vec(0, 0.33, 0), X, -Z, 0.5, FLAGS, us=[-2, 2], vs=[-2, 2], chips=0.6)

    with m.on("wall"):
        for y, z in ((14.6, 1.7), (12.4, -1.7), (22.6, -1.2), (30.3, 1.4)):          # never less than two metres over the steps
            m.bar(vec(-I - 0.3, y, z), vec(I + 0.3, y, z), 0.34, 0.4, PLANKS, 0, solid=True, wear=0.6)
        for y in (ROOM - 0.32, BELFRY - 0.32):
            for x in np.arange(-3.6, 3.7, 1.2):
                m.bar(vec(x, y, -I - 0.3), vec(x, y, I + 0.3), 0.26, 0.36, PLANKS, 0, wear=0.5)
        # Clock room: planks, open where the stair comes up (south side) and around the weights.
        head = rect(-I, I - 1.4, I - 1.4, I + 0.1)
        well = rect(-0.9, -0.9, 0.9, 0.9).union(rect(-2.6, 0.5, -1.4, 1.7))
        b.slab(rect(-I - 0.05, -I - 0.05, I + 0.05, I + 0.05).difference(head).difference(well), ROOM, 0.12, top=(PLANKS, 0), under=(PLANKS, 0), rim=PLANKS, field=False, us=np.arange(-4, 4.1, 0.8), zs=[-2, 2], rebar=0, chips=0.6)
        hatch = rect(2.2, -2.66, 3.6, -1.3)
        b.slab(rect(-I - 0.4, -I - 0.4, I + 0.4, I + 0.4).difference(hatch), BELFRY, 0.14, top=(PLANKS, 0), under=(PLANKS, 0), rim=PLANKS, field=True, bias=0.6, us=np.arange(-4, 4.1, 0.8), zs=[-2, 2], rebar=0, chips=0.6)
        # Bell frame.
        for z in (-1.7, 1.7):
            for s in (-1, 1):
                m.bar(vec(s * 2.6, BELFRY, z), vec(s * 0.9, BELFRY + 6.0, z), 0.34, 0.34, PLANKS, 0, up=Z, solid=True, wear=0.5)
            m.bar(vec(-2.0, BELFRY + 3.0, z), vec(2.0, BELFRY + 3.0, z), 0.26, 0.3, PLANKS, 0, wear=0.5)
            m.bar(vec(-3.0, BELFRY + 6.1, z), vec(3.0, BELFRY + 6.1, z), 0.32, 0.36, PLANKS, 0, solid=True, wear=0.5)
        m.bar(vec(0, BELFRY + 6.4, -2.4), vec(0, BELFRY + 6.4, 2.4), 0.44, 0.44, PLANKS, 0, solid=True, wear=0.5)
    with m.steel():
        bell(m, vec(0, BELFRY + 6.1, 0), 1.28)
        for z in (-0.4, 0.4):
            m.bar(vec(0, BELFRY + 6.7, z), vec(0, BELFRY + 6.0, z), 0.5, 0.06, CAST, 0, up=Z)
        movement(m, MOVEMENT)
        m.ladder(vec(2.9, ROOM, -2.62), vec(2.9, BELFRY + 0.05, -2.62), Z, 0.5, OCHRE, cage=False)
        # Weights, hanging down the whole shaft like the pendulum (swing(), hung at "pivot").
        m.spot("pivot", vec(0, ROOM + 0.4, 0))
        m.spot("works", MOVEMENT)
        m.spot("crank", MOVEMENT + vec(ARBORS[0][0][0], 1.0, DEPTH / 2 + 0.55))
        m.spot("bell", vec(0, BELFRY + 4.6, 0))
        for x, z, y in ((-2.3, 0.9, 9.5), (-1.8, 1.35, 15.0)):
            m.rod([vec(x, ROOM + 0.5, z), vec(x, y, z)], 0.022, IRON, 0, 5)
            m.lathe(vec(x, y - 1.5, z), [(0.001, 0), (0.26, 0), (0.26, 1.35), (0.18, 1.45), (0.001, 1.5)], CAST, 0, 16)
        # ---- roof: copper over rafters, half of it gone, and a lantern
        rise, slope_in = 8.4, 4.25                 # steep enough to be seen from the foot of the tower
        for key, f in faces.items():
            g = Flat(f.O + f.N * 0.45 + UP * (CORNICE + 0.05), f.U)
            V = unit(UP * rise - f.N * slope_in)
            L = np.hypot(rise, slope_in)
            W = 2 * S
            m.cut(Polygon([(-0.45, 0), (W + 0.45, 0), (W + 0.45 - slope_in, L), (slope_in - 0.45, L)]), g.O, f.U, V, 0.05, COPPER, 0, back=CORRODED, back_tint=BROWN, field=b.F, bias=0.1,
                  us=np.arange(0.4, W, 1.2), vs=[2, 4, 6, 8], rough=0.16, solid=True)
            n = np.cross(f.U, V)
            for u in np.arange(0.2, W, 1.2):               # standing seams, and the rafters below
                k = min(1.0, (min(u, W - u) + 0.45) / slope_in)
                p, q = g.O + f.U * u, g.O + f.U * u + V * L * k
                al = b.F(np.array([p + (q - p) * t for t in np.linspace(0, 1, 6)]), 0.1, 0.4) > 0
                stop = 1.0 if al.all() else np.argmin(al) / 6
                if stop > 0.1:
                    m.bar(p + n * 0.03, p + (q - p) * stop + n * 0.03, 0.05, 0.07, COPPER, 0, up=n)
                with m.on("wall"):
                    al2 = b.F(np.array([p + (q - p) * t for t in np.linspace(0, 1, 6)]), 1.6, 0.4) > 0
                    stop = 1.0 if al2.all() else np.argmin(al2) / 6
                    if stop > 0.1:
                        m.bar(p - n * 0.17, p + (q - p) * stop - n * 0.17, 0.14, 0.2, PLANKS, 0, up=n)
        y = CORNICE + rise
        r = S + 0.45 - slope_in
        for sx in (-1, 1):
            for sz in (-1, 1):
                if (sx, sz) != (1, -1):
                    m.bar(vec(sx * (r - 0.3), y - 0.3, sz * (r - 0.3)), vec(sx * 1.5, y + 3.4, sz * 1.5), 0.24, 0.24, COPPER, 0, up=X)
        m.box((0, y + 3.5, 0), (3.5, 0.24, 3.5), COPPER, 0)
        m.lathe(vec(0, y + 3.6, 0), [(2.0, 0), (1.5, 0.5), (0.7, 1.5), (0.28, 3.0), (0.07, 5.2)], COPPER, 0, 8)
        m.rod([vec(0, y + 8.4, 0), vec(0.12, y + 10.8, 0)], 0.05, IRON, 0, 6)
        m.lathe(vec(0, y + 8.6, 0), [(0.001, 0), (0.24, 0.12), (0.3, 0.3), (0.24, 0.48), (0.001, 0.6)], BRASS, 0, 14)
        cock = Polygon([(-1.0, 0.1), (-0.9, 0.62), (-0.55, 0.3), (0.0, 0.18), (0.3, 0.5), (0.42, 0.76), (0.6, 0.6), (0.75, 0.52), (0.55, 0.3), (0.42, -0.1), (0.1, -0.28), (-0.5, -0.2)])
        m.cut(cock, vec(0.12, y + 10.2, 0), unit(vec(0.8, 0, 0.6)), UP, 0.03, BRASS, 0, solid=False)
        m.anchor(vec(0, y + 5.0, 0))
        m.anchor(vec(-2.0, BELFRY + 6.0, 1.7))
        m.anchor(vec(0, 30.1, 1.4))
        m.anchor(vec(0, 22.4, -1.2))

        # ---- foot of the tower: steps, plinth, fallen stones
        for k in range(9):                              # the hill falls away: the steps go down with it
            e = S + 1.3 + 0.48 * k
            m.box((0, 0.3 - 0.19 * k - 1.7, 0), (2 * e, 3.4, 2 * e), PALE, 0, wear=0.6, solid=True)
        # Slabs of the old path, and the dial that fell, face to the sky.
        for i, p in enumerate(bezier(vec(-5.0, 0, 33.0), vec(9.0, 0, 21.0), vec(0.3, 0, 9.6), 24)):
            q = p + vec(rng.normal() * 0.2, 0, rng.normal() * 0.12)
            m.box((q[0], float(land(q[0], q[2])) - land.y - 0.06, q[2]), (rng.uniform(1.5, 2.1), 0.36, rng.uniform(0.75, 1.0)), PALE, 0, x=unit(vec(1, rng.normal() * 0.05, 0.35 + rng.normal() * 0.12)), solid=True, wear=0.8)
        g = vec(-11.5, float(land(-11.5, 13.0)) - land.y, 13.0)
        tilt = unit(vec(0.18, 0.80, 0.62))
        dial(m, g + UP * 0.95, unit(np.cross(UP, tilt)), tilt, 2.55, clock=(4.78, 0.0), glass=0.35)
        m.collide_box(g + UP * 0.95, unit(np.cross(UP, tilt)), tilt, np.cross(unit(np.cross(UP, tilt)), tilt), vec(2.3, 0.12, 2.3))
        for a in np.radians((200, 235, 262, 300)):
            s = rng.uniform(0.6, 1.0)
            q = g + vec(np.cos(a) * 2.9, 0, np.sin(a) * 2.9)
            m.box((q[0], float(land(q[0], q[2])) - land.y + s * 0.2, q[2]), (s * 1.2, s * 0.6, s * 0.7), PALE, 0, x=unit(vec(rng.normal(), 0.2, rng.normal())), solid=True, wear=0.8)
        m.meadow(g + UP * 0.05, 3.4, 3.0, 1.1)
        nave(b, land)
        h = m.heap((-S - 3.4, -0.6), (4.4, 5.6), 2.2, DRYSTONE, seed=12, sink=4.5)
        for i in range(34):
            a, r = rng.uniform(0, TAU), 6.0 * np.sqrt(rng.random())
            x, z = -S - 3.6 + np.cos(a) * r * 0.8, -0.6 + np.sin(a) * r
            s = rng.uniform(0.4, 1.15)
            m.box((x, max(float(h(x, z)), float(land(x, z)) - land.y) + s * 0.18, z), (s * 1.3, s * 0.62, s * 0.8), PALE if i % 3 else BLOCKS, 0, x=unit(vec(rng.normal(), rng.normal() * 0.25, rng.normal())), solid=s > 0.6, wear=0.7)
        for i in range(9):
            a = rng.uniform(-0.6, 0.6) - 0.8
            r = rng.uniform(9.5, 15.0)
            s = rng.uniform(0.6, 1.3)
            m.box((np.cos(a) * r, float(land(np.cos(a) * r, np.sin(a) * r)) - land.y + s * 0.18, np.sin(a) * r), (s * 1.3, s * 0.62, s * 0.8), PALE, 0, x=unit(vec(rng.normal(), rng.normal() * 0.2, rng.normal())), solid=True, wear=0.7)
        inner = m.heap((-1.6, 0.6), (3.2, 3.4), 1.1, DRYSTONE, seed=15)

    # ---- greenery and marks
    f = faces["w"]
    m.climb(vec(-S - 0.02, 6.7, -0.2), -X, Z, 1.9, 7.0, "ivy")
    for key, u, y, hw, hh, o in (("n", S + 0.4, 12.0, 2.4, 13.0, 0.03), ("n", S - 1.9, 28.0, 1.2, 4.0, 0.03), ("n", 0.4, 17.0, 0.95, 17.0, 0.98), ("s", 2.75, 15.6, 0.85, 11.0, 0.03), ("s", 1.0, 8.0, 0.9, 9.0, 0.98),
                                 ("w", 1.0, 13.0, 0.9, 13.6, 0.98), ("w", 2.5, 27.6, 0.9, 5.0, 0.03), ("w", 2 * S - 1.0, 6.0, 0.8, 6.4, 0.98), ("e", 8.6, 24.0, 0.9, 4.6, 0.03)):
        f = faces[key]
        m.leaves(f.at(u, y, -o), f.N, f.U, hw, hh)
    for key, f in faces.items():
        for y, l, o in ((13.6, 4.0, 0.3), (26.0, 4.6, 0.3), (31.0, 5.5, 0.42), (BELFRY - 0.5, 5.0, 0.46), (CORNICE - 0.6, 3.4, 0.5)):
            for u in np.arange(1.6, 2 * S - 1.7, 1.6):
                if b.ok(f.at(u + 0.8, y - 0.3, 0.2), 0.0):
                    m.fringe(f.at(u, y, -o), f.at(u + 1.6, y, -o), f.N, l, 0.55, {"n": 0.25, "w": 0.3, "s": 0.55, "e": 0.55}[key])
                    if rng.random() < 0.5:
                        m.meadow(f.at(u + 0.8, y + 0.35, -o * 0.5), 0.75 if key in "ns" else 0.16, 0.16 if key in "ns" else 0.75, 1.3)
    m.fringe(vec(-S - 0.1, 25.0, -2.4), vec(-S - 0.1, 25.0, 1.9), -X, 7.0, 0.42, 0.15)
    m.fringe(vec(-2.8, 12.2, 1.6), vec(2.8, 12.2, 1.6), Z, 4.0, 0.7, 0.3)
    m.fringe(vec(-3.0, 21.2, -1.3), vec(3.0, 21.2, -1.3), Z, 4.4, 0.7, 0.3)
    m.fringe(vec(-0.8, ROOM - 0.2, 0.92), vec(0.8, ROOM - 0.2, 0.92), Z, 5.0, 0.4, 0.2)
    m.tree(vec(-S + 0.8, 13.2, 1.0), 0.6)
    m.tree(vec(S - 0.7, 41.8, -S + 1.0), 0.52)
    m.tree(vec(-S + 0.3, CORNICE + 0.2, S - 0.6), 0.42)
    m.bush(vec(-S + 0.6, 12.9, -1.6), 0.9)
    m.bush(vec(1.6, 0.34, 3.0), 0.8)
    for y, e in ((4.0, 1.4), (12.0, 1.7), (19.5, 1.7), (27.0, 1.6)):
        m.glow(vec(0.6, y, 0.4), e, 10.5, (0.93, 0.96, 1.0))
    m.glow(vec(0.4, ROOM + 2.6, 0.8), 1.2, 8.0, (1.0, 0.95, 0.86))
    m.glow(vec(0.0, BELFRY + 1.6, 0.0), 0.9, 7.5, (1.0, 0.95, 0.86))
    m.tree(vec(-1.8, 0.9, 0.9), 0.42)
    m.garden(vec(-1.4, 0.9, 0.8), 2.4, 2.4, 0.7)
    m.garden(vec(-2.6, BELFRY + 0.03, 2.8), 1.2, 1.0, 0.7)
    m.garden(vec(-S + 0.6, 13.5, -0.4), 0.5, 2.0, 0.8)
    for kind, p in (("copper", (-2.6, ROOM + 0.02, 2.0)), ("honey", (3.2, BELFRY + 0.02, 3.2)), ("mushroom", (2.6, 0.32, -2.4)), ("herb", (-9.6, 0.0, 6.0)), ("crystal", (3.4, 0.32, 3.0))):
        m.pick(kind, *p)
    m.spot("relic", vec(3.1, ROOM + 0.03, 1.2))
    m.spot("vista", vec(2.9, BELFRY + 0.03, 3.3))
    m.spot("room", vec(2.6, ROOM + 0.03, 0.4))
    m.foot(-S - 2, -S - 2, 2 * S + 4, 2 * S + 4)
    m.foot(7.0, -7.2, 21.0, 1.9)
    m.foot(7.0, 5.4, 11.5, 1.9)
    m.foot(26.6, -6.6, 1.6, 13.2)
    m.finish(out, "beffroi", rays=40, ground=False)

    m = Works(5)
    with m.steel():
        m.box((0, 19.2, 0), (2 * S + 1.0, 40.5, 2 * S + 1.0), BLOCKS, 0)
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.box((sx * 5.0, 43.0, sz * 5.0), (1.4, 9.0, 1.4), PALE, 0)
                m.box((sx * 5.2, 13.0, sz * 5.2), (2.4, 27.0, 2.4), PALE, 0)
        for d in (X, Z):
            for s in (-1, 1):
                m.box(vec(0, 43.0, 0) + d * s * 5.0, (1.1, 9.0, 1.1), PALE, 0)
        m.box((0, 47.6, 0), (12.4, 1.0, 12.4), PALE, 0)
        m.panel(vec(7, -1, 6), X, UP, 9, 13, BLOCKS, 0, 0.9)
        m.panel(vec(27, -1, -5), -X, UP, 20, 11, BLOCKS, 0, 0.9)
        for z, h in ((5.0, 17.0), (-4.6, 11.0)):
            m.box((27.0, h / 2 - 1, z), (1.0, h, 2.8), BLOCKS, 0)
        m.bar(vec(27, 14.6, 4.6), vec(27, 19.5, 0.6), 1.0, 1.6, BLOCKS, 0, up=X)
        m.lathe(vec(0, CORNICE, 0), [((S + 0.4) * 1.41, 0), (1.8 * 1.41, 8.4)], COPPER, 0, 4)
        m.lathe(vec(0, CORNICE + 8.4, 0), [(1.6, 0), (1.6, 3.4), (2.0, 3.5), (0.7, 5.1), (0.07, 8.8)], COPPER, 0, 6)
        for d in (X, -X, Z, -Z):
            m.lathe(vec(0, DIAL, 0) + d * (S + 0.5), [(2.7, 0), (0.01, 0.05)], PALE, GREY, 20, axis=d)
    m.finish(out, "beffroi_loin", rays=16, ground=True, cell=0)


MODELS = {"beffroi": beffroi, "beffroi_balancier": swing, "beffroi_aiguille_h": hands("beffroi_aiguille_h", 2.55 * 0.58, 0.2), "beffroi_aiguille_m": hands("beffroi_aiguille_m", 2.55 * 0.9, 0.13),
          **{f"beffroi_axe_{i}": arbor(i) for i in range(len(ARBORS))}}

if __name__ == "__main__":
    run(MODELS)
