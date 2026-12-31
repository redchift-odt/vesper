"""Les Fonderies, the two open places: Le Gazomètre (cage of cast iron round an arena, the bell stuck half
way up) and La Carrière (white steps cut in the hill, turquoise water, a bucket-wheel excavator).

    python works_pit.py <raw folder> [name ...]          then sites/works/bake.gd
"""
import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from ruinlib import ASHLAR, BRICK, FLOOR, PLANKS, RENDER, _polys
from works_lib import *


def zigzag(m, o, u, v, run_, y0, y1, n, tint, stops=(), w=1.1, post=True, end=True):
    """Stair of n flights between y0 and y1 above o: two lanes side by side along v, landings at both ends
    along u.  stops: numbers of flights after which the landing opens towards -v (a gallery is there).
    end: False if another stair goes on above the last landing."""
    lane = w + 0.14
    H = (y1 - y0) / n
    corner = [o + u * a + v * b for a in (-1.35, run_ + 1.35) for b in (-w / 2, lane + w / 2)]
    if post:
        for p in corner:
            m.bar(p + UP * (y0 - 0.5), p + UP * (y1 + 1.05), 0.13, 0.13, IRON, tint, up=u, solid=False)
        for p, q in ((0, 1), (2, 3), (0, 2), (1, 3)):
            for k in range(0, n):
                a, b = corner[p] + UP * (y0 + H * k), corner[q] + UP * (y0 + H * (k + 1))
                if (p, q) in ((0, 1), (2, 3)):
                    m.bar(a, b, 0.05, 0.05, IRON, tint, caps=False)
                m.bar(corner[p] + UP * (y0 + H * (k + 1) - 0.1), corner[q] + UP * (y0 + H * (k + 1) - 0.1), 0.07, 0.12, IRON, tint, caps=False)
    for k in range(n):
        far = k % 2 == 0
        s = v * lane * (k % 2)
        a, b = o + s + u * (0 if far else run_), o + s + u * (run_ if far else 0)

        m.flight(a + UP * (y0 + H * k), b + UP * (y0 + H * (k + 1)), w, tint)
        y = y0 + H * (k + 1)
        u0, u1 = (run_, run_ + 1.35) if far else (-1.35, 0.0)
        P = lambda a_, b_: o + u * a_ + v * b_ + UP * y
        v0, v1 = -w / 2, lane + w / 2
        V = -v if np.cross(u, -v)[1] > 0 else v
        m.cut(rect(u0, min(v0 * (V @ v), v1 * (V @ v)), u1, max(v0 * (V @ v), v1 * (V @ v))), o + UP * y, u, V, 0.05, GRATE, tint, back=GRATE)
        e = u1 if far else u0
        i = u0 if far else u1
        m.rail([P(i, v1), P(e, v1), P(e, v0)], tint=tint)
        if (k + 1) not in stops:
            m.rail([P(e, v0), P(i, v0)], tint=tint)
        if k == n - 1 and end:                       # nothing goes on above the last flight
            m.rail([P(i, v0), P(i, v0 + w + 0.07)], tint=tint)


# ================================================================ the gasholder

R, N = 25.0, 16
TIER = (0.0, 11.2, 22.4, 33.6)
az = lambda k: np.radians(11.25 + 22.5 * k)
STUMP = {7: 25.6, 8: 16.3}                    # columns broken by the wind, on the side of the setting sun
RB, YB, RISE = 21.8, 21.3, 2.9                # the bell, stuck where its rollers rusted
BLUE = SKY


def cap(r):
    return YB + RISE * (1 - (np.asarray(r, float) / RB) ** 2)


def cage(m, g):
    top = [STUMP.get(k % N, TIER[3]) for k in range(N + 1)]
    for k in range(N):
        a = az(k)
        e = vec(np.cos(a), 0, np.sin(a))
        c = e * R
        y0 = g(c[0], c[2])
        m.box(c + UP * (y0 + 0.2), (2.3, 1.2, 2.3), BLOCKS, 0, x=e, solid=True, wear=0.5)
        m.box(c + UP * (y0 + 0.95), (1.8, 0.34, 1.8), PALE, 0, x=e, solid=True, wear=0.7)
        m.lattice(c + UP * (y0 + 1.1), c + UP * top[k], 0.82, 0.82, 1.38, 0.12, 0.055, IRON, BLUE, up=e)
        for y in TIER[1:]:
            if y > top[k]:
                continue
            m.box(c + UP * (y - 1.32), (1.15, 0.12, 1.15), CAST, BLUE, x=e)
            m.box(c + UP * (y - 0.04), (1.24, 0.16, 1.24), CAST, BLUE, x=e, solid=True)
            for s in (-1, 1):                    # brackets like stems, under the girder
                t = np.cross(UP, e) * s
                m.rod(bezier(c + t * 0.42 + UP * (y - 3.4), c + t * 0.6 + UP * (y - 1.5), c + t * 2.6 + UP * (y - 1.24), 9), 0.055, CAST, BLUE, 6)
                m.lathe(c + t * 0.98 + UP * (y - 1.95), [(0.24, -0.03), (0.31, -0.03), (0.31, 0.03), (0.24, 0.03), (0.24, -0.03)], CAST, BLUE, 16, axis=e)
        if top[k] >= TIER[3]:
            m.lathe(c + UP * TIER[3], [(0.5, 0), (0.42, 0.25), (0.2, 0.4), (0.16, 0.8), (0.3, 0.95), (0.36, 1.2), (0.3, 1.45), (0.1, 1.6), (0.05, 2.1), (0.01, 2.9)], CAST, CREAM, 14)
            if k % 2:
                m.anchor(c + UP * (TIER[3] + 0.6))
        else:
            m.anchor(c + UP * (top[k] - 0.2))
            t = np.cross(UP, e)
            for q in range(4):                   # torn feet of the part that fell
                p = c + UP * top[k] + e * (0.41 if q % 2 else -0.41) + t * (0.41 if q < 2 else -0.41)
                m.bar(p, p + UP * m.rng.uniform(0.3, 1.4) + e * m.rng.uniform(-0.3, 0.1) + t * m.rng.uniform(-0.4, 0.4), 0.11, 0.11, CORRODED, 0)
        if k in (2, 6, 11, 13):
            m.anchor(c + UP * (TIER[1] + 3.0) - e * 0.5)
    for i in (1, 2, 3):
        for k in range(N):
            p, q = ring((0, 0, 0), R, az(k)), ring((0, 0, 0), R, az(k + 1))
            d = unit(q - p)
            if min(top[k], top[k + 1]) < TIER[i]:
                if i == 2 and k in (7, 8):         # one end still holds
                    hold, z = (p, d) if k == 7 else (q, -d)
                    m.lattice(hold + z * 0.45 + UP * (TIER[2] - 0.7), hold + z * 6.0 + UP * (TIER[2] - 6.6), 0.7, 1.1, 1.2, 0.1, 0.045, IRON, BLUE)
                continue
            m.lattice(p + d * 0.45 + UP * (TIER[i] - 0.64), q - d * 0.45 + UP * (TIER[i] - 0.64), 0.7, 1.2, 1.6, 0.1, 0.05, IRON, BLUE)
    for i in range(3):
        for k in range(N):
            if min(top[k], top[k + 1]) < TIER[i + 1] or (i == 0 and k not in (2, 5, 9, 12)):
                continue
            p, q = ring((0, 0, 0), R, az(k)), ring((0, 0, 0), R, az(k + 1))
            y0, y1 = TIER[i] + (1.3 if i == 0 else 0.2), TIER[i + 1] - 1.35
            loose = m.rng.random() < 0.16
            m.rod([p + UP * y0, q + UP * y1], 0.034, IRON, BLUE, 6)
            if not loose:
                m.rod([q + UP * y0, p + UP * y1], 0.034, IRON, BLUE, 6)
            c = (p + q) / 2
            m.lathe(c + UP * (y0 + y1) / 2 - unit(c) * 0.05, [(0.26, 0), (0.36, 0), (0.36, 0.1), (0.26, 0.1), (0.26, 0)], CAST, BLUE, 20, axis=unit(c))


def bell_of_gas(m, way):
    """Dome of plates over radial ribs: half of it has gone, what is left cuts the sky in lozenges."""
    nr, na = 15, 96
    r = np.linspace(RB, 2.6, nr)
    a = np.linspace(0, TAU, na + 1)
    P = np.stack([ring((0, 0, 0), q, a, float(cap(q)) + 0.05) for q in r])
    P[:, -1] = P[:, 0]
    rm, am = (r[1:] + r[:-1]) / 2, (a[1:] + a[:-1]) / 2
    RR, AA = np.meshgrid(rm, am, indexing="ij")
    pts = np.stack([np.cos(AA) * RR, 0 * RR, np.sin(AA) * RR], -1).reshape(-1, 3)
    n = noise(pts * 0.16 + 3.1, 21).reshape(RR.shape) + 0.35 * noise(pts * 0.6, 22).reshape(RR.shape)
    west = np.exp(-((np.angle(np.exp(1j * (AA - np.pi * 1.02)))) / 0.8) ** 2)
    keep = n - 0.55 * west > 0.12
    m.skin(P, RIVETED, GREY, back=(CORRODED, 0), keep=keep, solid=True, every=(1, 2), wear=0.4, close=True)
    ribs = 32
    for k in range(ribs):
        t = TAU * (k + 0.5) / ribs
        main = k % 2 == 0
        inner = 2.4 if main else 9.0
        outer = RB
        if abs(np.angle(np.exp(1j * (t - np.pi * 1.02)))) < 0.42:
            outer = m.rng.uniform(8.0, 12.0)
            if not main:
                continue
        s = np.linspace(outer, inner, 9 if main else 6)
        q = [ring((0, 0, 0), x, t, float(cap(x)) - 0.12) for x in s]
        for x, y in zip(q[:-1], q[1:]):
            m.bar(x, y, 0.14, 0.32 if main else 0.18, IRON, 0, solid=main, caps=False)
        if main:                                     # trussed underneath: post and tie
            e = vec(np.cos(t), 0, np.sin(t))
            foot = e * 11.0 + UP * (float(cap(11.0)) - 2.3)
            m.bar(e * 11.0 + UP * (float(cap(11.0)) - 0.2), foot, 0.09, 0.09, IRON, 0)
            m.rod([UP * (YB + RISE - 2.6) + e * 0.9, foot], 0.026, IRON, 0, 5)
            if outer == RB:
                m.rod([foot, e * (RB - 0.2) + UP * (YB - 0.1)], 0.026, IRON, 0, 5)
    for x in (5.4, 9.0, 13.0, 17.4):
        b = TAU * (np.arange(ribs + 1) + 0.5) / ribs
        for t0, t1 in zip(b[:-1], b[1:]):
            if abs(np.angle(np.exp(1j * ((t0 + t1) / 2 - np.pi * 1.02)))) < 0.46 and x > 8:
                continue
            m.bar(ring((0, 0, 0), x, t0, float(cap(x)) - 0.14), ring((0, 0, 0), x, t1, float(cap(x)) - 0.14), 0.09, 0.16, IRON, 0, caps=False)
    m.lathe(UP * (YB + RISE - 2.75), [(0.001, 0), (1.0, 0), (1.0, 0.3), (0.45, 0.45), (0.45, 2.55), (2.5, 2.6), (2.5, 2.75)], RIVETED, GREY, 24)
    # Curb round the edge, and the skirt that still hangs from it, torn by its own weight.
    b = np.linspace(0, TAU, 65)
    for t0, t1 in zip(b[:-1], b[1:]):
        m.bar(ring((0, 0, 0), RB, t0, YB - 0.12), ring((0, 0, 0), RB, t1, YB - 0.12), 0.62, 0.34, RIVETED, GREY, solid=True, caps=False)
    rows = 15
    drop = 9.2
    v = np.linspace(-drop, -0.2, rows)
    a = np.linspace(0, TAU, 129)
    bulge = 0.12 * noise(np.stack([np.cos(a) * 3, 0 * a, np.sin(a) * 3], 1), 8)
    bulge[-1] = bulge[0]
    P = np.stack([ring((0, 0, 0), RB + bulge * (-y / drop), a, YB + y) for y in v])
    P[:, -1] = P[:, 0]
    am, vm = (a[1:] + a[:-1]) / 2, (v[1:] + v[:-1]) / 2
    circle = np.stack([np.cos(am), 0 * am, np.sin(am)], 1)
    length = np.clip(3.6 + 6.4 * noise(circle * 1.7 + 5.0, 31) + 2.0 * noise(circle * 6.1, 32), 0.7, drop)
    length = np.where(np.abs(np.angle(np.exp(1j * (am - np.pi)))) < 0.5, 0.0, length)
    hole = noise(np.stack([np.cos(am)[None] * 9 + 0 * vm[:, None], np.broadcast_to(vm[:, None] * 0.5, (rows - 1, 128)), np.sin(am)[None] * 9 + 0 * vm[:, None]], -1).reshape(-1, 3), 33).reshape(rows - 1, 128)
    keep = (-vm[:, None] < length[None]) & (hole < 0.42)
    m.skin(P, RIVETED, GREY, back=(CORRODED, 0), keep=keep, solid=True, every=(2, 2), wear=0.35, close=True)
    for k in range(0, 128, 4):
        if length[k] > 1.2:
            m.bar(ring((0, 0, 0), RB + 0.08, am[k], YB - 0.2), ring((0, 0, 0), RB + 0.08, am[k], YB - length[k] + 0.2), 0.12, 0.1, IRON, 0, up=vec(np.cos(am[k]), 0, np.sin(am[k])))
    # Rollers against the columns.
    for k in range(N):
        if STUMP.get(k, 99) < YB + 2:
            continue
        e, t = vec(np.cos(az(k)), 0, np.sin(az(k))), vec(-np.sin(az(k)), 0, np.cos(az(k)))
        for s in (-1, 1):
            m.bar(e * RB + t * s * 0.5 + UP * YB, e * (R - 0.98) + t * s * 0.16 + UP * (YB + 1.5), 0.09, 0.14, IRON, 0)
        m.bar(e * (RB - 1.5) + UP * (float(cap(RB - 1.5)) + 0.05), e * (R - 1.0) + UP * (YB + 1.5), 0.09, 0.12, IRON, 0)
        m.wheel(e * (R - 0.74) + UP * (YB + 1.5), t, 0.3, 0.16, 5, CAST, 0, rim=0.07, hub=0.07, spoke=0.05, sides=18)
    # Crown: a round deck over the vent, and catwalks that follow the dome.
    y = YB + RISE + 0.14
    disc = shapely.Point(0, 0).buffer(2.7, 8)
    m.floor(disc, y, 0.06, GRATE, OCHRE, back=GRATE)
    m.lathe(UP * y, [(0.42, 0), (0.42, 0.9), (0.6, 0.95), (0.6, 1.05), (0.001, 1.3)], CAST, OCHRE, 18, solid=True)
    cuts = sorted(w % TAU for w in way)
    for i, w in enumerate(cuts):
        nxt = cuts[(i + 1) % len(cuts)] + (TAU if i == len(cuts) - 1 else 0)
        m.rail(list(ring(UP * y, 2.62, np.linspace(w + 0.24, nxt - 0.24, 9))), tint=OCHRE)
        s = np.linspace(RB - 0.1, 2.6, 7)
        m.walkway([ring((0, 0, 0), x, w, float(cap(x)) + 0.24 if x > 3 else y) for x in s], 1.15, OCHRE, holes=0.05)
        m.walkway([ring((0, 0, 0), R + 0.55, w, TIER[2] + 0.03), ring((0, 0, 0), RB - 0.05, w, float(cap(RB)) + 0.26)], 1.15, OCHRE)


def valve_house(m, o, g):
    """Little brick house of the valves, with the gauge that everybody used to read."""
    x0, z0, x1, z1 = o[0] - 3.4, o[2] - 2.4, o[0] + 3.4, o[2] + 2.4
    y = g(o[0], o[2]) + 0.12
    H = 3.3
    with m.on("wall"):
        for key, (f, w) in sides(x0, z0, x1, z1, y).items():
            hs = []
            if key == "s":
                hs = [rect(0.8, 0.0, 1.9, 2.3), rect(3.0, 0.9, 5.6, 2.5)]
            elif key in "ew":
                hs = [rect(w / 2 - 0.6, 0.95, w / 2 + 0.6, 2.4)]
            poly = rect(0, -1.0, w, H)
            for h in hs:
                poly = poly.difference(h)
            m.plate(poly, f.O, f.U, UP, 0.34, BRICK, back=RENDER, back_tint=6, rim=ASHLAR, vs=[0.7, H - 0.5], front_cell=lambda u, v: (ASHLAR, 0) if v < 0.7 or v > H - 0.5 else (BRICK, 0))
            for h in hs:
                u0, v0, u1, v1 = h.bounds
                m.bar(f.at(u0 - 0.15, v1 + 0.12, -0.03), f.at(u1 + 0.15, v1 + 0.12, -0.03), 0.2, 0.24, ASHLAR, 0, wear=0.5)
        m.plate(rect(x0 + 0.2, -z1 + 0.2, x1 - 0.2, -z0 - 0.2), vec(0, y, 0), X, -Z, 0.3, FLOOR)
    f, w = sides(x0, z0, x1, z1, y)["s"]
    m.hip(x0 - 0.4, z0 - 0.4, x1 + 0.4, z1 + 0.4, y + H, 1.7, SLATES, 0, back=(PAINT, CREAM), fascia=(PAINT, TEAL))
    for k in range(4):                               # glazing bars of the wide window
        u = 3.0 + 2.6 * k / 3
        m.bar(f.at(u, 0.9, 0.15), f.at(u, 2.5, 0.15), 0.05, 0.08, IRON, TEAL, up=f.N)
    m.bar(f.at(3.0, 1.7, 0.15), f.at(5.6, 1.7, 0.15), 0.05, 0.06, IRON, TEAL)
    for u0, u1, v0, v1 in ((3.0, 3.87, 1.7, 2.5), (4.73, 5.6, 0.9, 1.7), (3.87, 4.73, 1.7, 2.5)):
        m.pane(f, rect(u0, v0, u1, v1), 0.15)
    # The gauge: white enamel, a brass ring, the needle at zero.
    n = f.N
    c = vec(x1 - 1.0, y + 2.9, z1 + 0.04) + UP * 0.0
    c = f.at(6.1, 2.0, -0.02)
    m.lathe(c, [(0.001, 0.06), (0.46, 0.06), (0.46, 0.0)][::-1], PAINT, WHITE, 32, axis=n)
    m.lathe(c, [(0.46, 0), (0.54, 0), (0.54, 0.1), (0.46, 0.1), (0.45, 0.06)], BRASS, 0, 32, axis=n)
    for k in range(25):
        t = np.radians(225 - 270 * k / 24)
        d = f.U * np.cos(t) + UP * np.sin(t)
        m.bar(c + d * (0.33 if k % 4 else 0.29) + n * 0.065, c + d * 0.41 + n * 0.065, 0.018 if k % 4 else 0.03, 0.006, PAINT, BLACK, up=n, caps=False)
    d = f.U * np.cos(np.radians(222)) + UP * np.sin(np.radians(222))
    m.bar(c - d * 0.1 + n * 0.08, c + d * 0.36 + n * 0.08, 0.03, 0.008, PAINT, OXIDE, up=n)
    m.lathe(c + n * 0.06, [(0.05, 0), (0.05, 0.04), (0.001, 0.05)], BRASS, 0, 12, axis=n)
    # Valves inside, and the two mains that dive under the bell.
    for k, x in enumerate((o[0] - 0.4, o[0] + 1.6)):
        p = vec(x, y, o[2] - 1.0)
        m.lathe(p, [(0.36, 0), (0.36, 0.12), (0.28, 0.16), (0.28, 0.7), (0.36, 0.74), (0.36, 0.84), (0.14, 1.0), (0.1, 1.35)], CAST, (OXIDE, TEAL)[k], 20, solid=True)
        m.wheel(p + UP * 1.4, UP, 0.42, 0.05, 5, CAST, (OXIDE, TEAL)[k], rim=0.05, hub=0.06, spoke=0.04)
    return vec(o[0], y, o[2]), c


def gazometre(out):
    m = Works(171)
    rng = m.rng
    land = Land("gazometre")
    g = lambda x, z: float(land(x, z)) - land.y
    way = [np.radians(337.5 - 7.0), np.radians(101.25 + 11.25)]
    e = vec(np.cos(np.radians(337.5)), 0, np.sin(np.radians(337.5)))
    u = np.cross(UP, e)
    o = e * (R + 1.8 + 0.5) - u * 1.8
    landing = o - u * 0.68
    door = float(np.arctan2(landing[2], landing[0])) % TAU
    with m.steel():
        cage(m, g)
        bell_of_gas(m, way)
        y0 = g(o[0], o[2]) + 0.02
        # Stairs up to each of the three crowns of girders, then the crowns themselves.
        zigzag(m, o + UP * y0, u, e, 3.7, 0.0, TIER[1] + 0.04 - y0, 4, OCHRE, stops=(4,), end=False)
        zigzag(m, o, u, e, 3.7, TIER[1] + 0.04, TIER[2] + 0.04, 4, OCHRE, stops=(4,), end=False)
        zigzag(m, o, u, e, 3.7, TIER[2] + 0.04, TIER[3] + 0.04, 4, OCHRE, stops=(4,))
        gate = (door, 0.72)
        m.gallery((0, 0, 0), R + 0.5, 1.3, TIER[1] + 0.03, 48, OCHRE, gaps=[gate, (np.pi, 1.0)])
        m.gallery((0, 0, 0), R + 0.5, 1.3, TIER[2] + 0.03, 42, OCHRE, gaps=[gate], start=np.radians(202.5), span=np.radians(315))
        m.gallery((0, 0, 0), R + 0.5, 1.3, TIER[3] + 0.03, 20, OCHRE, gaps=[gate], start=np.radians(281.25), span=np.radians(135))
        # The girder that fell from the top makes a ramp to the first crown.
        xa, xb = -44.0, -(R + 1.75)
        a, b = vec(xa, g(xa, 0) - 0.5, 0), vec(xb, TIER[1] + 0.03, 0)
        n = unit(np.cross(Z, b - a))
        n = n if n[1] > 0 else -n
        m.lattice(a - n * 0.66, b - n * 0.66, 1.9, 1.2, 1.5, 0.12, 0.055, CORRODED, 0, solid=False)
        L = np.linalg.norm(b - a)
        k = 0
        while k * 1.5 < L - 0.2:
            p, q = a + (b - a) * (k * 1.5 / L), a + (b - a) * min((k * 1.5 + 1.44) / L, 1)
            if k not in (4, 9):
                m.slab(p, q, 1.7, 0.05, GRATE if k % 3 else CORRODED, 0, solid=False, wear=0.6)
            k += 1
        m.collide_box((a + b) / 2 - n * 0.06, Z, n, unit(b - a), vec(0.9, 0.06, L / 2))
        # Head of the eighth column in the grass, and plates blown from the bell.
        pa, pb = vec(-37.0, 0, -13.0), vec(-27.0, 0, -27.0)
        m.lattice(pa + UP * (g(-37, -13) + 0.5), pb + UP * (g(-27, -27) + 0.75), 0.82, 0.82, 0.98, 0.12, 0.05, IRON, BLUE)
        for x, z, yaw, w, l, curl in ((-17.5, 9.0, 0.4, 3.4, 5.0, 0.7), (-13.0, 16.0, 1.2, 2.6, 4.2, 0.5), (18.8, -7.0, 2.5, 2.4, 3.6, 0.8), (-31.0, 12.0, 2.0, 3.0, 4.4, 0.9)):
            U, V = rot(UP, yaw) @ X, rot(UP, yaw) @ Z
            q, t = np.meshgrid(np.linspace(-0.5, 0.5, 9), np.linspace(-0.5, 0.5, 7), indexing="ij")
            y_ = np.array([[g(*(vec(x, 0, z) + U * i * l + V * j * w)[[0, 2]]) for i, j in zip(r1, r2)] for r1, r2 in zip(q, t)])
            P = vec(x, 0, z) + (q * l)[..., None] * U + (t * w)[..., None] * V + UP * (y_ + 0.05 + curl * (q + 0.5) ** 2.2 * 1.3 + 0.12 * np.sin(t * 7 + q * 5) + 0.12)[..., None]
            up = np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0])[1] > 0
            m.skin(P, RIVETED, GREY, flip=not up, back=(CORRODED, 0), solid=True, every=(2, 2), wear=0.6)
        for s in range(5):
            x, z = rng.uniform(-20, -8), rng.uniform(-9, 9)
            d = unit(vec(rng.normal(), rng.uniform(0.0, 0.25), rng.normal()))
            c = vec(x, g(x, z) + 0.2, z)
            if abs(x) > 15:
                m.bar(c - d * 1.6, c + d * 1.6, 0.14, 0.3, CORRODED, 0, solid=True)
        # Two mains, from the valves to the tank.
        for k in range(2):
            x, z = 14.0 + k * 2.0, -28.2 + k * 0.4
            p = vec(x, 0, z)
            t = unit(vec(-x, 0, -z))
            y = g(x, z)
            m.pipe([p - t * 0.6 + UP * (y - 0.6), p - t * 0.6 + UP * (y + 1.0), p + t * 2.4 + UP * (y + 1.0), p + t * 2.4 + UP * (y - 0.6)], 0.42, CAST, (OXIDE, TEAL)[k], 18, radius=0.8, flanges=1.5, solid=True)
        inside, dial_ = valve_house(m, vec(17.6, 0, -34.2), g)
    # Kerb of the drowned tank: brick under a stone coping, open where the paths go through.
    with m.on("wall"):
        rk = 23.5
        holes = []
        for deg, half in ((-22.5, 4.4), (-247.5, 4.4), (-180, 3.0), (-112.5, 2.4), (-300, 1.6)):
            c = around(deg, rk)
            holes.append(rect(c - half, -0.02, c + half, 9))
        for k in range(7):                            # bites of the frost
            c = rng.uniform(8, TAU * rk - 8)
            holes.append(Polygon([(c - 2.0, 9), (c - rng.uniform(0.8, 1.6), 0.75), (c - 0.4, rng.uniform(0.1, 0.5)), (c + 0.6, rng.uniform(0.2, 0.6)), (c + 1.8, 9)]))
        m.shell((0, 0, 0), rk, -0.9, 1.15, 0.62, BRICK, metal=False, back=BRICK, brk=BRICK, rim=ASHLAR, holes=holes, step=0.9, sides=72)
        for k in range(110):
            t = TAU * (k + 0.5) / 110
            uu = (-t % TAU) * rk
            if any(shapely.Point(uu, 1.1).buffer(0.5).intersects(h) for h in holes) or rng.random() < 0.05:
                continue
            m.box(ring((0, 0, 0), rk - 0.31, t, 1.24), (0.82, 0.2, TAU * rk / 110 * 0.97), ASHLAR, 0, x=vec(np.cos(t), 0, np.sin(t)), solid=True, wear=0.7)
    # Ivy: inside a column up to the first crown, and up the bell from the second.
    for k, hh in ((3, 5.5), (12, 5.5)):
        e_ = vec(np.cos(az(k)), 0, np.sin(az(k)))
        m.climb(e_ * (R - 0.43) + UP * (hh + 0.1), -e_, np.cross(UP, e_), 0.5, hh, "ivy")
    for k in (0, 5, 10, 14):
        e_ = vec(np.cos(az(k)), 0, np.sin(az(k)))
        h = rng.uniform(3.0, 5.0)
        m.leaves(e_ * (R + 0.43) + UP * h, e_, np.cross(UP, e_), 0.5, h)
    for deg, y, w, l in ((40, TIER[1], 4.0, 4.5), (70, TIER[1], 5.0, 6.0), (130, TIER[1], 5.0, 5.0), (215, TIER[1], 4.5, 5.5), (285, TIER[1], 5.0, 4.0), (60, TIER[2], 4.0, 4.0), (120, TIER[2], 4.0, 6.0)):
        e_ = vec(np.cos(np.radians(deg)), 0, np.sin(np.radians(deg)))
        m.curtain(e_ * (R + 1.8) + UP * y, e_, w, l)
    for deg, l in ((15, 7.0), (85, 8.0), (140, 6.0), (300, 7.0), (250, 5.0)):
        e_ = vec(np.cos(np.radians(deg)), 0, np.sin(np.radians(deg)))
        m.curtain(e_ * (RB - 0.35) + UP * (YB - 0.3), -e_, 4.5, l)
    for deg, r in ((60, 13.0), (300, 15.0), (110, 8.0), (25, 16.0), (80, 17.0), (330, 9.0), (265, 14.0)):
        p = ring((0, 0, 0), r, np.radians(deg), float(cap(r)) + 0.06)
        m.garden(p, 2.2, 1.8, 0.8)
    # The vines have climbed to the bell and fall back through its holes, round the arena.
    for i in (1, 2, 3):
        for k in range(N):
            if min(STUMP.get(k, 99), STUMP.get((k + 1) % N, 99)) >= TIER[i] and rng.random() < (0.85, 0.75, 0.55)[i - 1]:
                p, q = ring((0, 0, 0), R - 0.4, az(k)), ring((0, 0, 0), R - 0.4, az(k + 1))
                m.fringe(p + UP * (TIER[i] - 1.25), q + UP * (TIER[i] - 1.25), -unit(p + q), (3.0, 5.0, 6.0)[i - 1], 1.0, 0.4)
    for deg in range(0, 360, 12):
        e_, f_ = np.radians(deg), np.radians(deg + 10)
        if abs(deg - 180) > 40:
            m.fringe(ring((0, 0, 0), RB - 0.3, e_, YB - 0.3), ring((0, 0, 0), RB - 0.3, f_, YB - 0.3), -vec(np.cos(e_), 0, np.sin(e_)), 6.5, 1.0, 0.55)
    for k in range(N):
        e_ = vec(np.cos(az(k)), 0, np.sin(az(k)))
        p = e_ * R
        m.bush(vec(p[0], g(p[0], p[2]) + 0.1, p[2]) + np.cross(UP, e_) * 1.5 * rng.choice([-1, 1]) + e_ * 0.8, rng.uniform(0.5, 0.95)) if k not in (0, 4, 8, 11, 15) else None
        if k % 3 == 1 and k not in (3, 12):
            m.leaves(e_ * (R - 0.43) + UP * 3.0, -e_, np.cross(UP, e_), 0.5, 3.0)
    for kind, (x, z, y) in (("copper", (2.0, 1.2, YB + RISE + 0.16)), ("copper", (-18.0, 11.0, None)), ("mushroom", (20.0, -9.0, None)), ("honey", (15.8, -33.2, inside[1])), ("herb", (-28.0, 18.0, None)), ("herb", (30.0, 26.0, None))):
        m.pick(kind, x, g(x, z) if y is None else y, z)
    m.spot("vista", vec(1.5, YB + RISE + 0.16, 0.9))
    m.spot("top", ring((0, 0, 0), R + 1.15, np.radians(20.0), TIER[3] + 0.05))
    m.spot("house", inside)
    m.spot("gauge", dial_)
    m.foot(-27, -27, 54, 54)
    m.foot(13.6, -37.2, 8, 6)
    m.finish(out, "gazometre", rays=26, ground=True)

    m = Works(5)
    with m.steel():
        for k in range(N):
            c = ring((0, 0, 0), R, az(k))
            m.bar(c, c + UP * STUMP.get(k, TIER[3]), 0.62, 0.62, IRON, BLUE, up=unit(c))
            for i in (1, 2, 3):
                if min(STUMP.get(k, 99), STUMP.get((k + 1) % N, 99)) >= TIER[i]:
                    m.bar(c + UP * (TIER[i] - 0.6), ring((0, 0, 0), R, az(k + 1), TIER[i] - 0.6), 0.5, 0.9, IRON, BLUE)
        a = np.linspace(0, TAU, 33)
        P = np.stack([ring((0, 0, 0), q, a, float(cap(q))) for q in (RB, 14.0, 7.0, 1.0)])
        keep = np.array([[abs(np.angle(np.exp(1j * ((x + y) / 2 - np.pi)))) > 0.6 and (i + j) % 3 > 0 for j, (x, y) in enumerate(zip(a[:-1], a[1:]))] for i in range(3)])
        m.skin(P, RIVETED, GREY, back=(CORRODED, 0), keep=keep, close=True)
        for t0, t1 in zip(a[:-1], a[1:]):
            m.bar(ring((0, 0, 0), RB, t0, YB - 1.4), ring((0, 0, 0), RB, t1, YB - 1.4), 0.3, 2.8, RIVETED, GREY, caps=False)
    m.finish(out, "gazometre_loin", rays=8, ground=True, cell=0)


# ================================================================ the quarry

CELL, FLOOR_, STEP_ = 4.0, 1.9, 2.8
POOL = 5.35                                    # the rain of thirty years: more than three metres under the diving stones
TURN_ = -0.16
QU, QV = vec(np.cos(TURN_), 0, np.sin(TURN_)), vec(-np.sin(TURN_), 0, np.cos(TURN_))
HALF = 20                                      # cells on each side of the centre
EXC = vec(11.0, 0, 5.0)                        # axis of the excavator
AIM = unit(vec(-0.35, 0, -0.94))
DECKS = 6.4                                    # stone left standing above the water
HUT, DERRICK = (51.0, -4.0), (-50.0, -6.0)     # pads cut wider


class Steps:
    """The hill cut in cubes: one height per cell of 4 m, chosen so that the ground never shows through."""

    def __init__(self, land):
        n = 2 * HALF
        c = (np.arange(n) - HALF + 0.5) * CELL
        self.u, self.v = np.meshgrid(c, c, indexing="ij")
        s = np.linspace(-0.5, 0.5, 5) * CELL
        su, sv = np.meshgrid(s, s)
        uu, vv = self.u[..., None] + su.ravel(), self.v[..., None] + sv.ravel()
        self.land = land
        h = land(uu * QU[0] + vv * QV[0], uu * QU[2] + vv * QV[2])
        self.hi, self.lo = h.max(-1), h.min(-1)
        self.x, self.z = self.u * QU[0] + self.v * QV[0], self.u * QU[2] + self.v * QV[2]
        p = np.stack([self.u, 0 * self.u, self.v], -1).reshape(-1, 3)
        n1, n2 = (noise(p * k + s_, s_).reshape(self.u.shape) for k, s_ in ((0.09, 41), (0.31, 42)))
        k = np.ceil((self.hi + 0.12 - FLOOR_) / STEP_)
        k = np.where((k % 2 == 1) & (n1 > -0.12), k + 1, k)                 # tall faces, stairs here and there
        T = FLOOR_ + STEP_ * np.maximum(k, 1)
        d = np.hypot(self.x, self.z)
        T[(T > 25.0) | (d > 78)] = np.nan
        T[(self.z > 26 + 6 * n1)] = np.nan
        bed = self.hi < 2.13
        T[bed] = np.where(n2 > 0.22, 2.62, 2.16)[bed]
        for x, z, a, b in ((HUT[0], HUT[1], 7.0, 6.0), (DERRICK[0], DERRICK[1], 6.5, 7.0)):
            w = (np.abs(self.x - x) < a) & (np.abs(self.z - z) < b)
            T[w] = FLOOR_ + STEP_ * np.ceil((self.hi[w].max() + 0.1 - FLOOR_) / STEP_)
        X_, Z_ = self.x, self.z
        T[(np.abs(X_ - EXC[0]) < 11) & (np.abs(Z_ - EXC[2]) < 10.5)] = DECKS
        way = (np.abs(X_ - 10 - 0.06 * (Z_ - 10)) < 4.0) & (Z_ > 10) & (Z_ < 57) & (self.lo < DECKS - 0.1)
        T[way] = DECKS
        east = (np.abs(Z_ - 1.0) < 2.2) & (X_ > 20) & (X_ < 48) & bed
        idx = np.floor(X_ / CELL).astype(int)
        T[east & (idx % 2 == 0)] = DECKS - 0.5
        for x, z in ((-14.0, 10.0), (-22.0, 2.0), (-30.0, -4.0), (-6.0, 24.0), (-20.0, 26.0), (30.0, 22.0), (22.0, -22.0), (-26.0, -24.0)):
            w = (np.abs(X_ - x) < 2.0) & (np.abs(Z_ - z) < 2.0) & bed
            T[w] = POOL + 0.5 + 0.35 * np.sin(x)
        # A stack of blocks under the counterweight, with a lower one to get onto it.
        x, z = (EXC - AIM * 27.2)[[0, 2]]
        T[(np.abs(X_ - x) < 3.2) & (np.abs(Z_ - z) < 3.2) & bed] = FLOOR_ + 3 * STEP_
        T[(np.abs(X_ - x - 5.0) < 2.4) & (np.abs(Z_ - z) < 3.2) & bed] = FLOOR_ + 2 * STEP_
        self.T = T

    def cell(self, x, z):
        p = vec(x, 0, z)
        return int(np.floor((p @ QU) / CELL)) + HALF, int(np.floor((p @ QV) / CELL)) + HALF

    def top(self, x, z):
        t = self.T[self.cell(x, z)]
        return float(self.land(x, z)) if np.isnan(t) else float(t)

    def runs(self):
        """Vertical faces: (start, direction, outward normal, width, foot, head, foot is a bench or the bed)."""
        T, n = self.T, 2 * HALF
        for axis in (0, 1):
            A, B = (QU, QV) if axis == 0 else (QV, QU)
            G = T if axis == 0 else T.T
            for i in range(1, n):
                j = 0
                while j < n:
                    a, b = G[i - 1, j], G[i, j]
                    big, low, sgn = (a, b, 1) if (np.nan_to_num(a, nan=-9) > np.nan_to_num(b, nan=-9)) else (b, a, -1)
                    if np.isnan(big) or big == low:
                        j += 1
                        continue
                    j1 = j + 1
                    same = lambda q: G[i - 1, q] == a or (np.isnan(a) and np.isnan(G[i - 1, q]))
                    same2 = lambda q: G[i, q] == b or (np.isnan(b) and np.isnan(G[i, q]))
                    while j1 < n and j1 - j < 6 and same(j1) and same2(j1):
                        j1 += 1
                    p0, p1 = A * (i - HALF) * CELL + B * (j - HALF) * CELL, A * (i - HALF) * CELL + B * (j1 - HALF) * CELL
                    if np.isnan(low):
                        q = p0 + (p1 - p0) * np.linspace(0, 1, 9)[:, None]
                        foot, solid = float(self.land(q[:, 0], q[:, 2]).min()) - 0.4, False
                    else:
                        foot, solid = low, True
                    nn = A * sgn
                    D = np.cross(UP, nn)
                    if (p1 - p0) @ D < 0:
                        p0, p1 = p1, p0
                    if big - foot > 0.05:
                        yield p0, D, nn, float(np.linalg.norm(p1 - p0)), foot, float(big), solid
                    j = j1


def quarry_walls(m, S):
    rng = m.rng
    T = S.T
    cells = {}
    for i, j in zip(*np.nonzero(~np.isnan(T))):
        cells.setdefault(round(float(T[i, j]), 3), []).append(rect((i - HALF) * CELL, -(j + 1 - HALF) * CELL, (i + 1 - HALF) * CELL, -(j - HALF) * CELL))
    lines = np.arange(-HALF, HALF + 1) * CELL
    for t, boxes in cells.items():
        for poly in _polys(shapely.union_all(boxes)):
            u0, v0, u1, v1 = poly.bounds
            wet = t < POOL
            m.stone(poly, vec(0, t, 0), QU, -QV, 0.3, WHITEROCK, us=lines[(lines > u0) & (lines < u1)][::1 if not wet else 3], vs=lines[(lines > v0) & (lines < v1)][::1 if not wet else 3], back_face=False,
                    front_cell=lambda u, v: (PALE if (int(np.floor(u / 4)) * 7 + int(np.floor(v / 4)) * 3) % 5 == 0 and not wet else WHITEROCK, 0), chips=0.0 if wet else 0.12, bevel=0.0 if wet else 0.05)
    faces = []
    for p, D, n, w, lo, hi, solid in S.runs():
        hh = hi - lo
        o = p + n * rng.uniform(-0.12, 0.02)
        if hi < POOL - 0.6:                              # under the water: the plain step is enough
            a_, b_ = vec(p[0], lo - 0.3, p[2]), vec(p[0], hi, p[2])
            m.add(np.array([a_, a_ + D * w, b_ + D * w, b_]), n, [[0, lo], [w, lo], [w, hi], [0, hi]], WHITEROCK, [[0, 1, 2], [0, 2, 3]], 0.4, 0, tan=D)
            continue
        rows = np.arange(np.ceil(lo / 1.4), hi / 1.4) * 1.4
        cut_ = rng.random()
        m.stone(rect(0, lo - 0.3, w, hi - 0.02), vec(o[0], 0, o[2]), D, UP, 0.4, WHITEROCK, vs=[r for r in rows if lo < r < hi - 0.2] if hh > 2 else [], us=np.arange(2.8, w, 2.8) if hh > 2 else [], back_face=False,
                front_cell=lambda u, v, c=cut_: (PALE, 0) if (np.floor(v / 1.4) * 5 + np.floor(u / 2.8) * 3 + c * 9) % 7 < 1.2 else (WHITEROCK, 0), chips=0.22 if hh > 2 else 0.05, bevel=0.06, sealed=shapely.geometry.LineString([(-0.5, lo - 0.3), (w + 0.5, lo - 0.3)]))
        if hh > 2 and lo > 0:
            faces.append((p, D, n, w, lo, hi, solid))
            if rng.random() < 0.3:                      # halves of the drill holes that split the blocks
                y0 = hi - min(1.4, hh)
                with m.fine():
                    for u in np.arange(0.3, w - 0.2, 0.36):
                        q = vec(p[0], 0, p[2]) + D * u + n * 0.02
                        m.bar(q + UP * y0, q + UP * (hi - 0.08), 0.05, 0.03, ROCK, BLACK, up=n, caps=False)
    return faces


def bucket(m, p, rad, tan, axis, tint):
    """Scoop with teeth: opens in the direction of `tan`."""
    t = np.linspace(-0.5, 1.0, 8) * np.pi * 0.75
    w = np.linspace(-0.72, 0.72, 4)
    P = np.array([[p + rad * (0.55 + 0.62 * np.sin(a + 0.5)) - tan * 0.7 * np.cos(a + 0.5) + axis * x * (1 - 0.12 * np.sin(a + 0.5)) for x in w] for a in t])
    m.skin(P, CORRODED, tint, back=(CORRODED, 0), wear=0.7)
    for s in (0, -1):
        c = P[:, s].mean(0)
        Q = np.stack([P[:, s], np.broadcast_to(c, (8, 3)) * 0.5 + P[:, s] * 0.5, np.broadcast_to(c, (8, 3))])
        m.skin(Q, PAINT, tint, back=(CORRODED, 0), wear=0.6)
    for x in np.linspace(-0.6, 0.6, 5):
        q = P[-1].mean(0) + axis * x
        m.bar(q, q + tan * 0.34 + rad * 0.12, 0.12, 0.07, CAST, 0, up=rad, wear=1.0)


def excavator(m, S):
    """Wheel, jib, mast and counterweight on two crawlers.  It stopped the day the stone turned white."""
    rng = m.rng
    d, s = AIM, np.cross(UP, AIM)
    q = lambda a, b, c: EXC + d * a + s * b + UP * (DECKS + c)
    YEL = OCHRE
    flat = lambda a0, b0, a1, b1, c, t, layer, tint, **more: m.cut(rect(a0, b0, a1, b1), q(0, 0, c), d, s, t, layer, tint, **more)
    # Crawlers.
    for b in (-4.7, 4.7):
        Lt, r = 9.6, 1.12
        per = 2 * Lt + TAU * r
        n = 46
        for k in range(n):
            x = per * k / n
            if x < Lt:
                p, t, nn = q(-Lt / 2 + x, b, 2 * r), d, UP
            elif x < Lt + np.pi * r:
                f = (x - Lt) / r
                nn = UP * np.cos(f) + d * np.sin(f)
                p, t = q(Lt / 2, b, r) + nn * r, d * np.cos(f) - UP * np.sin(f)
            elif x < 2 * Lt + np.pi * r:
                p, t, nn = q(Lt / 2 - (x - Lt - np.pi * r), b, 0.06), -d, -UP
            else:
                f = (x - 2 * Lt - np.pi * r) / r
                nn = -UP * np.cos(f) - d * np.sin(f)
                p, t = q(-Lt / 2, b, r) + nn * r, -d * np.cos(f) + UP * np.sin(f)
            m.box(p + nn * 0.0, (per / n * 0.94, 0.13, 2.6), CORRODED, 0, x=t, y=nn, wear=0.8)
            m.box(p + nn * 0.1, (0.1, 0.12, 2.5), CORRODED, 0, x=t, y=nn, wear=1.0)
        for e in (-1.0, 1.0):
            m.cut(shapely.LineString([(-Lt / 2, r), (Lt / 2, r)]).buffer(0.86, 8), q(0, b + e * 1.02, 0), d if e * (np.cross(d, UP) @ s) > 0 else -d, UP, 0.1, RIVETED, YEL, solid=False)
        for a in np.linspace(-Lt / 2, Lt / 2, 6):
            m.lathe(q(a, b - 1.2, r if abs(a) > 4 else 0.62), [(0.001, 0), (0.78 if abs(a) > 4 else 0.46, 0), (0.78 if abs(a) > 4 else 0.46, 2.4), (0.001, 2.4)], CAST, 0, 18, axis=s)
        m.collide_box(q(0, b, 1.12), d, UP, s, vec(Lt / 2 + 0.8, 1.14, 1.3))
    for a in (-2.6, 2.6):
        m.bar(q(a, -5.6, 2.9), q(a, 5.6, 2.9), 1.1, 1.3, RIVETED, YEL, solid=True, wear=0.4)
    m.bar(q(-4.0, 0, 2.9), q(4.0, 0, 2.9), 2.2, 1.1, RIVETED, YEL, solid=True)
    m.lathe(q(0, 0, 3.3), [(3.7, 0), (3.7, 0.3), (4.2, 0.34), (4.2, 0.62), (3.6, 0.66), (3.6, 1.16)], CAST, 0, 48)
    m.collide_ring(q(0, 0, 0), 3.8, 4.4, 14)
    # Deck.
    D0 = 4.6
    flat(-10.0, -5.0, 7.0, 5.0, D0, 0.07, CORRODED, YEL, vs=[-2.5, 0, 2.5], us=np.arange(-8, 7, 2.0), front_cell=lambda u, v: (GRATE if abs(v) > 3.3 or u > 0 else CORRODED, YEL))
    for b in (-4.9, -1.8, 1.8, 4.9):
        m.girder(q(-10.0, b, D0 - 0.3), q(7.0, b, D0 - 0.3), 0.46, 0.24, IRON, YEL)
    for a in (-9.8, -4.0, 1.5, 6.8):
        m.girder(q(a, -5.0, D0 - 0.32), q(a, 5.0, D0 - 0.32), 0.4, 0.2, IRON, YEL)
    m.rail([q(1.7, 5.0, D0), q(-10.0, 5.0, D0), q(-10.0, 1.6, D0)], tint=YEL)
    m.rail([q(-10.0, -1.6, D0), q(-10.0, -5.0, D0), q(7.0, -5.0, D0), q(7.0, -1.7, D0)], tint=YEL)
    m.rail([q(7.0, 3.0, D0), q(7.0, 5.0, D0), q(3.4, 5.0, D0)], tint=YEL)
    # Stairs on the flank, over the crawler.
    m.flight(q(-7.2, 6.75, 0), q(-3.4, 6.75, 2.3), 1.1, YEL)
    flat(-3.4, 6.2, -2.0, 7.3, 2.3, 0.05, GRATE, YEL, back=GRATE)
    m.rail([q(-3.4, 7.3, 2.3), q(-2.0, 7.3, 2.3)], tint=YEL)
    m.rail([q(-3.4, 6.2, 2.3), q(-2.0, 6.2, 2.3)], tint=YEL)
    m.flight(q(-2.0, 6.75, 2.3), q(1.8, 6.75, D0), 1.1, YEL)
    flat(1.8, 5.0, 3.3, 7.3, D0, 0.05, GRATE, YEL, back=GRATE)
    m.rail([q(1.8, 7.3, D0), q(3.3, 7.3, D0), q(3.3, 5.0, D0)], tint=YEL)
    for a in (-3.3, -2.1, 1.9, 3.2):
        for b in (6.25, 7.25):
            m.bar(q(a, b, 0), q(a, b, 2.3 if a < 0 else D0), 0.09, 0.09, IRON, YEL, up=d)
    # Engine house.
    a0, a1, b0, b1, H = -7.6, -1.0, -3.3, 3.3, 3.9
    boxes = {"b+": (q(a1, b1, D0), -d, s, a1 - a0), "b-": (q(a0, b0, D0), d, -s, a1 - a0), "a+": (q(a1, b0, D0), s, d, b1 - b0), "a-": (q(a0, b1, D0), -s, -d, b1 - b0)}
    for key, (O, U, n, w) in boxes.items():
        if np.cross(U, UP) @ n < 0:
            O, U = O + U * w, -U
        f = Flat(O, U)
        poly = rect(0, 0, w, H)
        hs = []
        if key == "b+":
            hs = [rect(w - 2.2, 0.02, w - 1.0, 2.2) if U @ d > 0 else rect(1.0, 0.02, 2.2, 2.2), soft(w / 2 - 1.0, 1.3, w / 2 + 0.6, 2.5)]
        elif key == "b-":
            hs = [soft(1.0, 1.2, 2.6, 2.5), soft(4.0, 1.2, 5.6, 2.5)]
        elif key == "a+":
            hs = [rect(w / 2 - 0.65, 0.02, w / 2 + 0.65, 2.3)]
        for h in hs:
            poly = poly.difference(h)
        m.cut(poly, f.O, f.U, UP, 0.07, CLADDING, YEL, back=PAINT, back_tint=CREAM, us=[w / 2], vs=[1.1, 3.0])
        for h in hs:
            m.loop(f, h, 0.04, PAINT, BROWN)
            if h.bounds[1] > 1:
                u0, v0, u1, v1 = h.bounds
                m.bar(f.at((u0 + u1) / 2, v0, 0.03), f.at((u0 + u1) / 2, v1, 0.03), 0.05, 0.05, PAINT, BROWN)
                if rng.random() < 0.7:
                    m.pane(f, rect(u0, v0, (u0 + u1) / 2, v1), 0.03)
        for u in (0.04, w - 0.04):
            m.bar(f.at(u, 0, -0.02), f.at(u, H, -0.02), 0.14, 0.14, PAINT, YEL, up=f.N)
    flat(a0 - 0.04, b0 - 0.3, a1 + 0.3, b1 + 0.3, D0 + H + 0.08, 0.09, RIVETED, YEL, back=PAINT, back_tint=CREAM)
    for b in (b0 - 0.3, b1 + 0.3):
        m.bar(q(a0 - 0.04, b, D0 + H + 0.1), q(a1 + 0.3, b, D0 + H + 0.1), 0.1, 0.2, PAINT, YEL)
    for a, b, r in ((-5.6, -1.2, 0.85), (-3.4, -1.2, 0.85)):                # winches
        m.lathe(q(a, b - 0.9, D0 + 1.1), [(0.001, 0), (r, 0), (r, 0.12), (r * 0.6, 0.14), (r * 0.6, 1.66), (r, 1.68), (r, 1.8), (0.001, 1.8)], CAST, BRICKRED, 24, axis=s)
        m.gear(q(a, b + 1.05, D0 + 1.1), s, r * 1.05, 0.12, 40, CAST, 0)
        m.box(q(a, b, D0 + 0.2), (1.2, 0.4, 2.2), PAINT, BROWN, x=d, solid=True)
        m.collide_box(q(a, b, D0 + 0.95), d, UP, s, vec(0.85, 0.95, 1.05))
    # Mast.
    top = 22.0
    for b in (-1, 1):
        m.lattice(q(0.7, b * 3.9, D0), q(-3.0, b * 1.5, top), 0.95, 0.95, 1.1, 0.12, 0.055, IRON, YEL, up=d, taper=0.72)
        m.lattice(q(-8.6, b * 3.9, D0), q(-3.6, b * 1.5, top - 0.6), 0.6, 0.6, 1.0, 0.09, 0.045, IRON, YEL, up=d, taper=0.8)
    for c in (10.5, 14.5, 18.2):
        k = (c - D0) / (top - D0)
        w = 3.9 + (1.5 - 3.9) * k
        a = 0.7 - 3.7 * k
        m.bar(q(a, -w, c), q(a, w, c), 0.2, 0.26, IRON, YEL)
    flat(-4.9, -1.9, -1.4, 1.9, top, 0.06, GRATE, YEL, back=GRATE)
    for b in (-1.2, 1.2):
        m.girder(q(-4.9, b, top - 0.2), q(-1.4, b, top - 0.2), 0.3, 0.18, IRON, YEL)
    m.rail([q(-4.9, 0.55, top), q(-4.9, 1.9, top), q(-1.4, 1.9, top), q(-1.4, -1.9, top), q(-4.9, -1.9, top), q(-4.9, -0.55, top)], tint=YEL, broken=0.0)
    m.ladder(q(-4.95, 0, D0 + H + 0.1), q(-4.95, 0, top + 0.02), -d, 0.5, YEL)
    for c in (12.0, 16.0, 19.6):
        k = (c - D0) / (top - 0.6 - D0)
        a, w = -8.6 + 5.0 * k, 3.9 - 2.4 * k
        for b in (-1, 1):
            m.bar(q(-4.95, b * 0.27, c), q(a, b * w, c), 0.05, 0.05, IRON, YEL)
    m.ladder(q(a0 - 0.12, 2.2, D0), q(a0 - 0.12, 2.2, D0 + H + 0.1), -d, 0.5, YEL, cage=False)
    for b in (-1.5, 1.5):                                  # sheaves
        m.wheel(q(-3.1, b, top + 0.9), s, 0.7, 0.14, 6, CAST, 0)
        m.bar(q(-3.1, b * 1.12, top), q(-3.1, b * 1.12, top + 1.0), 0.12, 0.2, IRON, YEL, up=d)
    # Jib with its belt and catwalk.
    end = 40.0
    m.lattice(q(6.0, 0, 6.1), q(end, 0, 5.7), 3.0, 2.6, 2.2, 0.17, 0.08, IRON, YEL, cross=False)
    m.lathe(q(5.6, -1.6, 5.4), [(0.45, 0), (0.45, 3.2)], CAST, 0, 16, axis=s)
    m.bar(q(5.0, 0, 5.75), q(end, 0, 5.3), 1.2, 0.04, CORRODED, BLACK)
    m.bar(q(5.0, 0, 5.35), q(end, 0, 4.95), 1.2, 0.03, CORRODED, BLACK, caps=False)
    for a in np.arange(7, end, 1.5):
        m.lathe(q(a, -0.62, 5.64 - 0.0129 * (a - 5)), [(0.07, 0), (0.07, 1.24)], CAST, 0, 7, axis=s)
    stop = 36.4
    pts = [q(7.0, 2.25, D0 + 0.02), q(21.0, 2.25, D0 - 0.08), q(stop, 2.25, D0 - 0.2)]
    m.walkway(pts, 1.25, YEL, rails=(True, False), holes=0.06)
    for a in np.arange(8.5, stop, 3.4):
        c = D0 - 0.2 * (a - 7) / 29.4
        m.bar(q(a, 1.45, c + 0.9), q(a, 2.85, c - 0.05), 0.06, 0.06, IRON, YEL)
        m.bar(q(a, 1.4, c - 0.16), q(a, 2.85, c - 0.16), 0.08, 0.12, IRON, YEL)
    # Cabin beside the wheel.
    c0 = D0 - 0.2
    flat(stop, 1.6, stop + 3.0, 4.2, c0, 0.08, CORRODED, YEL)
    flat(stop - 0.1, 1.5, stop + 3.2, 4.3, c0 + 2.5, 0.08, RIVETED, YEL, back=PAINT, back_tint=CREAM)
    glazed = {"front": (q(stop + 3.0, 4.2, c0), -s, d, 2.6), "side": (q(stop, 4.2, c0), d, s, 3.0), "back": (q(stop, 1.6, c0), s, -d, 2.6)}
    for key, (O, U, n, w) in glazed.items():
        if np.cross(U, UP) @ n < 0:
            O, U = O + U * w, -U
        f = Flat(O, U)
        hole = soft(0.16, 0.95, w - 0.16, 2.2, 0.1)
        poly = rect(0, 0, w, 2.45).difference(hole)
        if key == "back":
            u = 0.65 if (q(stop, 2.25, c0) - O) @ U < w / 2 else w - 0.65
            poly = rect(0, 0, w, 2.45).difference(rect(u - 0.5, 0.02, u + 0.5, 2.1))
        m.cut(poly, f.O, f.U, UP, 0.05, PAINT, YEL, back=PAINT, back_tint=CREAM)
        if key != "back":
            m.bar(f.at(w / 2, 0.95, 0.02), f.at(w / 2, 2.2, 0.02), 0.06, 0.06, PAINT, YEL)
            m.pane(f, rect(0.16, 0.95, w / 2, 2.2) if key == "front" else rect(w / 2, 0.95, w - 0.16, 2.2), 0.02)
    m.box(q(stop + 2.5, 2.9, c0 + 0.45), (0.5, 0.9, 1.6), PAINT, SAGE, x=d, solid=True)
    for k in range(4):
        p = q(stop + 2.45, 2.4 + k * 0.32, c0 + 0.9)
        m.rod([p, p + UP * 0.24 - d * 0.05 * (k % 3)], 0.012, IRON, 0, 5)
        m.lathe(p + UP * 0.24 - d * 0.05 * (k % 3), [(0.001, 0), (0.035, 0.03), (0.001, 0.07)], PAINT, (OXIDE, BLACK, OXIDE, TEAL)[k], 8)
    for b in (1.7, 4.1):
        m.bar(q(stop + 0.2, b, c0 - 0.1), q(stop - 2.6, 1.5, c0 + 0.3), 0.09, 0.14, IRON, YEL)
    m.spot("cab", q(stop + 1.2, 2.9, c0 + 0.02))
    # Wheel.
    hub = q(43.6, 0, 5.4)
    for b in (-1.35, 1.35):
        m.bar(q(end - 0.6, b, 5.6), hub + s * b * 0.9, 0.34, 0.8, RIVETED, YEL, solid=True)
    m.lathe(hub - s * 1.6, [(0.001, 0), (0.4, 0), (0.4, 3.2), (0.001, 3.2)], CAST, 0, 18, axis=s)
    m.wheel(hub, s, 4.3, 1.5, 9, RIVETED, OXIDE, rim=0.5, hub=1.0, spoke=0.4, sides=40)
    m.collide_box(hub, d, UP, s, vec(3.6, 3.6, 0.75))
    m.collide_box(hub, unit(d + UP), unit(UP - d), s, vec(3.6, 3.6, 0.75))
    for k in range(11):
        t = TAU * k / 11 + 0.2
        rad = d * np.cos(t) + UP * np.sin(t)
        bucket(m, hub + rad * 4.1, rad, -d * np.sin(t) + UP * np.cos(t), s, OXIDE)
    # Counterweight.
    m.lattice(q(-9.6, 0, 5.9), q(-24.0, 0, 8.2), 2.6, 2.2, 1.8, 0.14, 0.065, IRON, YEL)
    m.box(q(-25.6, 0, 7.9), (4.4, 4.4, 6.0), BLOCKS, 0, x=d, solid=True, wear=0.6)
    for a in (-27.3, -25.6, -23.9):
        m.box(q(a, 0, 7.9), (0.24, 4.6, 6.2), RIVETED, OXIDE, x=d)
    for b in (-1.5, 1.5):
        for a, c in ((end - 2.0, 7.0), (22.0, 7.3)):
            m.cable(q(-3.1, b, top + 1.55), q(a, b, c), 0.5, 0.05, IRON, 0)
        m.cable(q(-3.1, b, top + 1.55), q(-23.6, b * 0.9, 10.2), 0.35, 0.05, IRON, 0)
        m.bar(q(end - 2.0, b, 6.9), q(end - 2.0, b, 7.3), 0.2, 0.3, IRON, YEL)
    m.anchor(q(-3.1, 0, top + 1.6))
    m.anchor(hub + UP * 5.0)
    m.anchor(q(22.0, 0, 7.4))
    m.anchor(q(-25.6, 0, 10.2))
    m.spot("vista", q(-2.6, 0, top + 0.03))
    m.spot("engine", q(-2.0, 1.6, D0 + 0.03))
    m.spot("wheel", hub)
    for a, b, w, l in ((14.0, -1.6, 5.0, 3.0), (26.0, -1.6, 6.0, 3.6), (33.0, 1.6, 4.0, 2.0), (-16.0, 1.4, 5.0, 4.0), (-25.6, 3.1, 3.4, 3.6)):
        m.curtain(q(a, b, 5.0 if a > 0 else 7.0), s * np.sign(b), w, l)
    m.curtain(hub + s * 0.8 + UP * 0.6, s, 2.4, 3.2)
    m.garden(q(-8.8, -3.0, D0 + 0.02), 1.0, 1.4, 0.7)
    m.garden(q(-25.6, 0, 10.1), 1.8, 2.6, 0.8)
    # The ballast can be climbed: roots have gone round it.
    m.climb(q(-27.8, 0, 7.9), -d, s, 1.6, 2.3, "ivy")


def quarry_hut(m, S):
    x, z = HUT
    y = S.top(x, z)
    o = vec(x, y, z)
    U, V = QU, QV
    x0, x1, z0, z1, H = -2.8, 2.8, -2.2, 2.2, 2.5
    P = lambda a, b, c=0.0: o + U * a + V * b + UP * c
    # Opens to the west, towards the lake.
    for O, D, w, hs in ((P(x0, z0), V, z1 - z0, [rect(1.5, -0.1, 2.7, 2.15)]), (P(x1, z1), -V, z1 - z0, []), (P(x0, z1), U, x1 - x0, [rect(2.2, 0.95, 3.4, 1.95)]), (P(x1, z0), -U, x1 - x0, [rect(2.0, 0.95, 3.0, 1.95)])):
        gable = Polygon([(0, -0.2), (w, -0.2), (w, H), (w / 2, H + 1.5), (0, H)]) if w < 5 else rect(0, -0.2, w, H)
        for h in hs:
            gable = gable.difference(h)
        m.stone(gable, O, D, UP, 0.42, DRYSTONE, rim=PALE, chips=0.8)
        for h in hs:
            u0, v0, u1, v1 = h.bounds
            f = Flat(O, D)
            m.bar(f.at(u0 - 0.25, v1 + 0.13, 0.2), f.at(u1 + 0.25, v1 + 0.13, 0.2), 0.48, 0.26, PALE, 0, wear=0.6)
    k = 0.35
    for s_ in (-1, 1):                          # the southern eave is flush: that is where the ivy goes up
        e = k if s_ < 0 else 0.04
        a, b, c, d = P(x0 - k, s_ * (z1 + e), H + 0.06 - 0.68 * e), P(x1 + k, s_ * (z1 + e), H + 0.06 - 0.68 * e), P(x1 + k, 0, H + 1.62), P(x0 - k, 0, H + 1.62)
        if s_ < 0:
            a, b, c, d = b, a, d, c
        m.pitch(a, b, c, d, SLATES, 0, back=(SLATES, 0), n=(5, 8))
    m.climb(P(0, z1 + 0.02, H / 2), V, U, 0.8, H / 2 + 0.1, "ivy")
    m.spot("hut", o)
    return o


def derrick(m, S):
    x, z = DERRICK
    o = vec(x + 2.6, S.top(x, z), z)
    with m.on("wall"):
        m.lathe(o - UP * 0.3, [(0.36, 0), (0.33, 7.0), (0.24, 14.5)], PLANKS, 0, 12, solid=True)
        d = unit(vec(1.0, 0, 0.35))
        a, b = o + UP * 0.9 + d * 0.3, o + UP * 9.6 + d * 11.0
        m.lathe(a, [(0.2, 0), (0.24, 7.0), (0.16, np.linalg.norm(b - a))], PLANKS, 0, 10, axis=unit(b - a))
        m.collide_box((a + b) / 2, np.cross(UP, d), unit(np.cross(unit(b - a), np.cross(UP, d))), unit(b - a), vec(0.2, 0.2, np.linalg.norm(b - a) / 2))
    top = o + UP * 14.1
    m.lathe(top, [(0.3, 0), (0.34, 0.05), (0.34, 0.3), (0.3, 0.35), (0.05, 0.4), (0.05, 1.2)], CAST, 0, 14)
    m.lathe(o, [(0.7, -0.05), (0.7, 0.14), (0.42, 0.2), (0.4, 0.8)], CAST, 0, 20)
    for k in (0.0, 0.1):
        m.cable(top + vec(0, k, 0), b - UP * k, 0.15, 0.025, IRON, 0)
    for t in (2.2, 3.3, 4.4, 5.5):
        e = vec(np.cos(t), 0, np.sin(t))
        p = o + e * 13.0
        y = S.top(p[0], p[2])
        m.cable(top, vec(p[0], y + 0.1, p[2]), 0.35, 0.02, IRON, 0)
        m.rod([vec(p[0], y - 0.2, p[2]), vec(p[0], y + 0.25, p[2])], 0.05, IRON, 0, 6)
    hang = vec(b[0], b[1] - 5.6, b[2])                        # the last block never came down
    m.rod([b, hang + UP * 1.7], 0.022, IRON, 0, 5)
    m.box(hang, (2.3, 1.3, 1.25), WHITEROCK, 0, x=rot(UP, 0.7) @ X, y=unit(vec(0.05, 1, 0.03)), solid=True, wear=0.6)
    for e in (-0.7, 0.7):
        w = rot(UP, 0.7) @ X * e
        for s_ in (-1, 1):
            side = rot(UP, 0.7) @ Z * 0.66 * s_
            m.rod([hang + UP * 1.7, hang + w + side + UP * 0.66, hang + w + side - UP * 0.66], 0.03, IRON, 0, 5)
    m.anchor(b)
    m.anchor(top + UP * 0.4)
    # Winch.
    w = o - vec(2.0, 0, 0)
    for e in (-0.7, 0.7):
        m.cut(Polygon([(-0.7, 0), (0.7, 0), (0.25, 1.2), (-0.25, 1.2)]), w + Z * e + UP * 0.02, X, UP, 0.06, CAST, OXIDE, solid=False)
    m.lathe(w + UP * 0.85 - Z * 0.66, [(0.3, 0), (0.3, 0.06), (0.2, 0.08), (0.2, 1.24), (0.3, 1.26), (0.3, 1.32)], CAST, 0, 18, axis=Z)
    m.gear(w + UP * 0.85 + Z * 0.8, Z, 0.55, 0.08, 40, CAST, 0)
    m.collide_box(w + UP * 0.6, X, UP, Z, vec(0.7, 0.6, 0.85))
    m.spot("derrick", o)


def carriere(out):
    m = Works(181)
    rng = m.rng
    S = Steps(Land("carriere"))
    with m.steel():
        faces = quarry_walls(m, S)
        excavator(m, S)
        quarry_hut(m, S)
        derrick(m, S)
        # Diving stones: tongues left by the saw over the water.
        over = [f for f in faces if f[6] and f[4] < 2.7 and f[5] > 7.0 and f[3] >= 4]
        over.sort(key=lambda f: -f[5])
        used = []
        for p, D, n, w, lo, hi, _ in over:
            c = p + D * w / 2
            if len(used) >= 6 or any(np.linalg.norm(c - q) < 16 for q in used) or (c - hub_of()) @ (c - hub_of()) < 100:
                continue
            used.append(c)
            L, b = rng.uniform(3.4, 4.6), rng.uniform(1.0, 1.4)
            V = np.cross(UP, n)
            tongue = Polygon([(-2.4, -b * 1.2), (L * 0.6, -b), (L, -b * 0.6), (L * 1.03, b * 0.5), (L * 0.7, b), (-2.4, b * 1.2)])
            m.stone(tongue, vec(c[0], hi + 0.06, c[2]), n, V, 0.55, WHITEROCK, chips=1.0, bevel=0.07)
            if len(used) == 1:
                m.spot("dive", c + n * 2.4 + UP * (hi + 0.08))
        # Ivy where the faces are too tall to be jumped, never two side by side.
        tall = [f for f in faces if f[6] and f[5] - f[4] > 3.2]
        order = rng.permutation(len(tall))
        walls = []
        for i in order:
            p, D, n, w, lo, hi, _ = tall[i]
            c = p + D * w / 2
            if len(walls) >= 14 or any(np.linalg.norm(c - q) < 13 for q in walls + used) or w < 3.9:
                continue
            walls.append(c)
            foot = max(lo, POOL - 0.6)
            m.climb(vec(c[0], (foot + hi) / 2, c[2]) + n * 0.03, n, D, min(1.5, w / 2 - 0.3), (hi - foot) / 2 + 0.05, "ivy")
        k = 0
        for i in order[::-1]:
            p, D, n, w, lo, hi, _ = tall[i]
            c = p + D * w / 2
            if k < 16 and all(np.linalg.norm(c - q) > 6 for q in walls + used):
                m.curtain(vec(c[0], hi, c[2]) + n * 0.15, n, min(w, 5.0) * 0.8, rng.uniform(1.8, (hi - lo) * 0.8))
                k += 1
        # Grass and trees that found a crack.
        T = S.T
        ok = [(i, j) for i, j in zip(*np.nonzero(~np.isnan(T))) if T[i, j] > 4.5 and np.hypot(S.x[i, j] - HUT[0], S.z[i, j] - HUT[1]) > 8 and np.hypot(S.x[i, j] - DERRICK[0], S.z[i, j] - DERRICK[1]) > 8]
        for i in rng.permutation(len(ok))[:34]:
            c = vec(S.x[ok[i]], T[ok[i]] + 0.02, S.z[ok[i]])
            m.garden(c, rng.uniform(1.2, 1.9), rng.uniform(1.2, 1.9), rng.uniform(0.5, 0.9))
        for i in rng.permutation(len(ok))[-14:]:
            m.tree(vec(S.x[ok[i]], T[ok[i]] - 0.05, S.z[ok[i]]), rng.uniform(0.55, 0.95))
        # Long vines over the edges of the terraces that look at the water.
        for i in rng.permutation(len(tall))[:60]:
            p, D, n, w, lo, hi, _ = tall[i]
            c = p + D * w / 2
            if all(np.linalg.norm(c - q) > 5 for q in used):
                m.fringe(vec(p[0], hi + 0.02, p[2]) + n * 0.12 + D * 0.2, vec(p[0], hi + 0.02, p[2]) + n * 0.12 + D * (w - 0.2), n, min(4.5, hi - max(lo, POOL) - 0.2), 0.8, 0.35)
        # Blocks ready to leave, on the causeway and the beach.
        for x, z, n_, yaw in ((15.5, 22.0, 3, 0.1), (4.0, -1.0, 2, 0.5), (13.4, 40.0, 3, 0.25), (-2.0, 52.0, 2, -0.3), (22.0, 50.0, 3, 0.4), (19.0, 12.0, 1, 0.0)):
            y = S.top(x, z)
            for k in range(n_):
                R_ = rot(UP, yaw + rng.uniform(-0.08, 0.08))
                w = rng.uniform(2.1, 2.7), rng.uniform(1.2, 1.4), rng.uniform(1.2, 1.5)
                c = vec(x, y + w[1] / 2 - 0.04, z) + R_ @ Z * (1.55 * k if k < 2 else 0.75) + UP * (1.3 if k == 2 else 0)
                m.box(c, w, WHITEROCK, 0, x=R_ @ X, solid=True, wear=0.7)
        for i in range(26):                                     # rubble at the foot of the steps
            p, D, n, w, lo, hi, _ = faces[rng.integers(len(faces))]
            c = p + D * rng.uniform(0.2, 0.8) * w + n * rng.uniform(0.6, 1.6)
            s_ = rng.uniform(0.4, 1.3)
            m.box(vec(c[0], S.top(c[0], c[2]) + s_ * 0.2, c[2]), (s_ * 1.3, s_ * 0.8, s_), WHITEROCK, 0, x=unit(vec(rng.normal(), rng.normal() * 0.25, rng.normal())), solid=s_ > 0.7, wear=0.7)
    hut = S.top(*HUT)
    for kind, p in (("crystal", (4.0, DECKS, 8.0)), ("copper", (EXC[0] + 3.0, DECKS, EXC[2] + 9.0)), ("herb", (-8.0, None, 56.0)), ("herb", (28.0, None, 52.0)), ("honey", (HUT[0] + 4.6, hut, HUT[1] + 2.0)), ("crystal", (-14.0, None, 10.0))):
        m.pick(kind, p[0], S.top(p[0], p[2]) if p[1] is None else p[1], p[2])
    m.finish(out, "carriere", rays=26, ground=False)


def hub_of():
    return EXC + AIM * 43.6


MODELS = {"gazometre": gazometre, "carriere": carriere}

if __name__ == "__main__":
    run(MODELS)
