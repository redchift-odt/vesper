"""Le Barrage: a broken arch dam across the gorge, its gallery, its valve tower, the old flume that now
falls into the river; and the footbridge of the trail downstream. Heights are those of the map.

    python works_dam.py <raw folder> [name ...]          then sites/works/bake.gd
"""
import zlib

import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from ruinlib import ASHLAR, FLOOR, PLANKS, RENDER, RUBBLE
from works_lib import *
from works_moor import round_arch

DOWN = unit(vec(0.72, 0, 0.69))              # the river flows towards the south-east
LEFT = np.cross(UP, DOWN)                    # north-eastern bank
R = 34.0                                     # radius of the upstream face
MID = vec(0.0, 0, 2.0) - DOWN * 5.0          # upstream face in the axis of the river
C = MID + DOWN * R
CREST, GALLERY, HEAD = 21.4, 6.0, 8.6
A0, A1 = -25.5, 27.0                         # ends of the arc, u in metres towards the south-western bank
TOWER = 10.8                                 # u of the valve tower


def thick(v):
    return 2.8 + (CREST - np.asarray(v, float)) * 0.16


def out_dir(u):
    """Direction from the centre of the arc to the point u of its upstream face."""
    a = np.asarray(u, float) / R
    return -DOWN * np.cos(a)[..., None] - LEFT * np.sin(a)[..., None]


def on_dam(u, v, depth=0.0):
    """Point of the dam: depth measured from the upstream face."""
    return C + out_dir(u) * (R - np.asarray(depth, float))[..., None] + UP * np.asarray(v, float)[..., None]


def breach(p):
    """Positive where the masonry still stands."""
    rel = p - C
    u = np.arctan2(-(rel @ LEFT), -(rel @ DOWN)) * R
    v = p[:, 1]
    w = 3.0 + np.clip(v + 2.0, 0, 30) * 0.17
    return np.maximum(np.abs(u + 1.5 - 0.05 * v) - w + noise(p * 0.42, 5) * 1.4, -3.6 - v)


def wall(m, F, u0, u1, v0, v1, d0, d1, holes=(), layer=ASHLAR, cell=None, cap=None):
    """Piece of the arch between two depths (functions of the height), built in lengths of 4.4 m."""
    n = max(1, round((u1 - u0) / 4.4))
    edges = np.linspace(u0, u1, n + 1)
    t = float(np.mean(d1(np.array([v0, v1], float)) - d0(np.array([v0, v1], float))))         # true thickness: the broken face keeps its grain

    def warp(uv, depth):
        u, v = uv[:, 0], uv[:, 1]
        a, b = d0(v), d1(v)
        e = out_dir(u)
        p = C + e * (R - (a + (b - a) * depth / t))[:, None] + UP * v[:, None]
        U = np.cross(UP, e)
        lean = np.where(depth < t / 2, (d0(v + 0.1) - d0(v - 0.1)) / 0.2, (d1(v + 0.1) - d1(v - 0.1)) / 0.2)
        N = unit(e + UP * lean[:, None])
        return p, U, np.cross(N, U), N
    for a, b in zip(edges[:-1], edges[1:]):
        poly = rect(a, v0, b, v1)
        for h in holes:
            poly = poly.difference(h)
        if poly.is_empty:
            continue
        joints = shapely.MultiLineString([[(a, v0 - 1), (a, v1 + 1)], [(b, v0 - 1), (b, v1 + 1)]])
        m.plate(poly, C, X, UP, t, layer, back=layer, rim=cap or layer, brk=RUBBLE, field=F, warp=warp, us=np.linspace(a, b, 4)[1:-1], vs=np.arange(np.ceil(v0 / 2.4) * 2.4, v1, 2.4),
                front_cell=cell, back_cell=cell, rebar=0.0, chips=0.5, res=0.6, sealed=joints)


def curved(m, u0, u1, v, depth, h, t, layer, F=None, step=1.5):
    """Low parapet along the crest."""
    for a in np.arange(u0, u1 - 0.1, step):
        p, q = on_dam(np.array([a, min(a + step - 0.02, u1)]), np.array([v, v]), np.array([depth, depth]))
        if F is not None and F(np.array([p, q]) - UP * 0.3, -0.4).min() < 0:
            continue
        s = m.rng.uniform(-0.012, 0.012)
        m.bar(p + UP * (h / 2 + s), q + UP * (h / 2 + s), t, h, layer, 0, solid=True, wear=m.rng.uniform(0.3, 0.8))


def cascade(m, a, b, w, speed, land, seed=1, layers=2):
    """Sheet of water that leaves the lip a-b at `speed` and falls to the height `land`."""
    a, b, speed = np.asarray(a, float), np.asarray(b, float), np.asarray(speed, float)
    T = np.sqrt(2 * (a[1] - land) / 9.8)
    t = np.linspace(0, 1, 22) ** 0.8 * T
    u = np.linspace(0, 1, 9)
    for k in range(layers):
        s = 1.0 + 0.16 * k
        P = np.zeros((len(t), len(u), 3))
        for i, q in enumerate(t):
            wide = 1 + 0.5 * q / T                       # it spreads and frays as it falls
            x = 0.5 + (u - 0.5) * wide
            P[i] = a + (b - a) * x[:, None] + speed * q * s - UP * 4.9 * q * q
            P[i] += unit(speed) * (noise(np.stack([u * 5 + seed, 0 * u + q * 1.3 + k * 5, 0 * u], 1), seed) * 0.5 * q / T)[:, None]
        run_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 4], axis=0), axis=1))])
        uv = np.stack([np.broadcast_to(u * w + k * 3.7, P.shape[:2]), np.broadcast_to(t[:, None] * 6.0, P.shape[:2])], -1)
        with m.on("fall"):
            m.skin(P, 0, 0, uv=uv, wear=np.broadcast_to((t / T)[:, None], P.shape[:2]))
    return P[-1].mean(0)


def dam(m, land):
    F = Collapse(31)
    F.add(breach)
    F.bite(on_dam(np.array(-19.5), np.array(CREST + 0.4), np.array(1.0)), (3.4, 1.7, 3.4), 0.3)
    zero = lambda v: 0.0 * v
    mid = (GALLERY + HEAD) / 2
    # Under the gallery, both walls of the gallery, above it.
    wall(m, F, A0, A1, -8.0, GALLERY, zero, thick, cap=FLOOR)
    door = round_arch(TOWER, GALLERY - 0.1, 1.3, 2.3)
    wall(m, F, A0, A1, GALLERY, HEAD, zero, lambda v: 0.0 * v + 1.35, holes=[door])
    bays = [-15.2, -11.4, -7.8, 6.2, 9.8, 12.6]              # the rock closes the gallery beyond them
    gaps = [round_arch(u, GALLERY - 0.1, 1.5, 2.25) for u in bays]
    wall(m, F, A0, A1, GALLERY, HEAD, lambda v: thick(v) - 1.1, thick, holes=gaps)
    wall(m, F, A0, A1, HEAD, CREST, zero, thick, cap=FLOOR)
    for u in (-17.8, 14.4):                                # the gallery ends against the rock
        a, b = on_dam(np.array([u, u]), np.array([mid, mid]), np.array([1.2, float(thick(mid)) - 0.9]))
        m.bar(a, b, 0.4, HEAD - GALLERY, ASHLAR, 0, solid=True)
    # String courses at both floors of the gallery, corbels under the walk.
    for v, h, out in ((GALLERY - 0.22, 0.34, 0.16), (HEAD + 0.2, 0.34, 0.16), (CREST - 0.2, 0.4, 0.42)):
        curved(m, A0, A1, v - h / 2, float(thick(v)) + out / 2 - 0.1, h, out + 0.2, ASHLAR, F, step=2.2)
    for u in np.arange(A0 + 0.5, A1, 1.1):
        v = CREST - 0.66
        p, q = on_dam(np.array([u, u]), np.array([v, v]), np.array([float(thick(v)) - 0.1, float(thick(v)) + 0.36]))
        if F(np.array([p, q]), -0.5).min() > 0:
            m.bar(p, q, 0.42, 0.52, ASHLAR, 0, wear=m.rng.uniform(0.3, 0.7))
    # Crest: kerbs, parapet upstream, iron railing downstream.
    curved(m, A0, TOWER - 1.35, CREST, 0.2, 0.95, 0.34, ASHLAR, F)
    curved(m, TOWER + 1.35, A1, CREST, 0.2, 0.95, 0.34, ASHLAR, F)
    for u in np.arange(A0, A1 - 2.2, 2.2):
        p, q = on_dam(np.array([u, u + 2.2]), np.array([CREST, CREST]), np.array([2.62, 2.62]))
        if F(np.array([p, q]) - UP * 0.4, -0.5).min() > 0:
            with m.steel():
                m.rail([p, q], tint=SAGE, broken=0.12)
    for u in bays:                                         # rail at the windows of the gallery, half of them gone
        if u in (-15.2, 6.2, 12.6):
            v = GALLERY + 0.02
            p, q = on_dam(np.array([u - 0.72, u + 0.72]), np.array([v, v]), np.array([1.0, 1.0]) * (float(thick(v)) - 0.4))
            with m.steel():
                m.rail([p, q], tint=SAGE, broken=0.3)
    # Pipes and cables of the gallery.
    with m.steel(160):
        for v, d, r in ((GALLERY + 2.2, 1.6, 0.13), (GALLERY + 1.85, 1.52, 0.07)):
            for a, b in ((-17.4, -6.6), (4.6, 14.0)):
                us = np.linspace(a, b, 12)
                m.pipe(on_dam(us, 0 * us + v, 0 * us + d), r, CORRODED, 0, 8, radius=0, flanges=5.0)
    # Weeping cracks: rust and lime under a few joints, thin jets.
    for u, v in ((-9.6, 3.4), (7.6, 2.2), (-6.6, 4.9)):
        p = on_dam(np.array(u), np.array(v), np.array(float(thick(v)) + 0.02))
        n = -out_dir(np.array(u))
        s = np.cross(UP, n)
        cascade(m, p - s * 0.16, p + s * 0.16, 0.32, n * 1.9 + UP * 0.6, WATER, seed=int(u) + 40, layers=1)
    # Ways up from the river: ivy to a window of the gallery on each bank, rungs further on.
    slope = 0.158
    for u, look_ in ((bays[4], "ivy"), (bays[1], "ivy")):
        top, bottom = GALLERY + 0.05, -1.9
        v = (top + bottom) / 2
        c = on_dam(np.array(u), np.array(v), np.array(float(thick(v))))
        n = unit(-out_dir(np.array(u)) + UP * slope)
        m.climb(c, n, np.cross(UP, n), 1.5, (top - bottom) / 2 / 0.98, look_)
    u = bays[2]
    foot, head = (on_dam(np.array(u), np.array(v), np.array(float(thick(v)) + 0.14)) for v in (-2.2, GALLERY + 0.04))
    with m.steel():
        m.ladder(foot, head, unit(-out_dir(np.array(u)) + UP * slope), 0.5, SAGE, cage=False)
    for u, w, l in ((-12.4, 3.6, 6.0), (15.8, 4.2, 6.0), (20.0, 3.2, 3.6), (-19.6, 3.0, 5.0)):
        p = on_dam(np.array(u), np.array(CREST - 0.05), np.array(2.85))
        m.curtain(p, -out_dir(np.array(u)), w, l)
    for u, v, hw, hh in ((-15.0, 12.5, 2.6, 3.6), (12.4, 13.0, 2.4, 3.8)):
        c = on_dam(np.array(u), np.array(v), np.array(float(thick(v))))
        n = unit(-out_dir(np.array(u)) + UP * slope)
        m.leaves(c, n, np.cross(UP, n), hw, hh)
    # Blocks of the breach lying in the river.
    for k, (a, b, size) in enumerate(((-1.5, 10.0, (5.0, 3.6, 3.4)), (3.5, 13.0, (3.4, 2.6, 2.8)), (-6.0, 14.5, (4.2, 3.0, 2.4)), (-1.0, 19.5, (2.6, 2.4, 2.0)), (5.5, 20.0, (3.0, 2.2, 2.6)))):
        p = MID + DOWN * b - LEFT * a
        m.chunk(vec(p[0], -3.2 + size[1] * 0.45, p[2]), size, RUBBLE, face=ASHLAR, flat=True, solid=True)
    # The runway of the gate hoist has come down across the breach: the only way over.
    a, b = on_dam(np.array(-11.0), np.array(CREST + 0.5), np.array(1.3)), on_dam(np.array(9.3), np.array(CREST + 0.52), np.array(1.8))
    with m.steel():
        m.lattice(a, b, 1.25, 0.95, 1.2, 0.1, 0.05, RIVETED, OCHRE)
        m.slab(a + UP * 0.5, b + UP * 0.5, 1.0, 0.04, GRATE, 0, solid=True)
        for t in (0.04, 0.96):
            p = a + (b - a) * t
            for s in (-1, 1):
                m.wheel(p + unit(np.cross(UP, b - a)) * s * 0.75 - UP * 0.3, np.cross(UP, b - a), 0.24, 0.12, 0, CAST, 0, rim=0.08, hub=0.2, sides=14)
        p = a + (b - a) * 0.42
        m.cable(p - UP * 0.4, p - UP * 9.0 + DOWN * 0.8, 0.0, 0.03, n=6)
        m.box(p - UP * 9.4 + DOWN * 0.8, (0.6, 0.9, 0.4), CAST, OCHRE)
        m.anchor(p - UP * 0.7)
    # Ramps from the crest to either bank.
    for u, s in ((A0 + 0.2, -1), (A1 - 0.2, 1)):
        p = on_dam(np.array(u), np.array(CREST), np.array(1.4))
        q = p + np.cross(UP, out_dir(np.array(u))) * s * 6.5
        q[1] = float(land(q[0], q[2])) - 0.1
        m.slab(p, q, 2.6, 0.5, ASHLAR, 0)


def valve_tower(b):
    m = b.m
    r, u = 2.35, TOWER
    o = on_dam(np.array(u), np.array(0.0), np.array(-1.75))
    back = -out_dir(np.array(u))                       # towards the dam
    deg = np.degrees(np.arctan2(-back[2], back[0]))
    d = around(deg, r)
    top = CREST + 3.1
    windows = [soft(around(deg + a, r) - 0.45, CREST + 1.0, around(deg + a, r) + 0.45, CREST + 2.4, 0.2) for a in (75, 125, 180, 235, 285)]
    slots = [soft(around(deg + a, r) - 0.2, v, around(deg + a, r) + 0.2, v + 1.1, 0.12) for a, v in ((150, 10.0), (210, 14.0), (150, 17.5))]
    with m.on("wall"):
        m.shell(o, r, -8.0, top, 0.36, ASHLAR, holes=[round_arch(d, GALLERY - 0.05, 1.2, 2.25), round_arch(d, CREST - 0.02, 1.2, 2.2), *windows, *slots], metal=False, back=ASHLAR, brk=RUBBLE, vs=np.arange(-6, top, 2.4), bevel=0.02)
        for v, k in ((GALLERY, 0.16), (CREST - 0.3, 0.2), (top - 0.1, 0.24)):
            m.lathe(o + UP * v, [(r, -0.18), (r + k, -0.1), (r + k, 0.1), (r, 0.18)], ASHLAR, 0, 28)
        # Floors; the shaft goes down along the river side.
        e = -back
        s = np.cross(UP, e)
        hole = Polygon([(p[0], p[2]) for p in (o + e * (r + 0.2) + s * 0.55, o + e * (r + 0.2) - s * 0.55, o + e * 0.95 - s * 0.55, o + e * 0.95 + s * 0.55)])
        disc = shapely.Point(o[0], o[2]).buffer(r - 0.3, 8)
        for v, h in ((GALLERY, None), (13.8, hole), (CREST, hole)):
            poly = disc if h is None else disc.difference(h)
            m.plate(shapely.transform(poly, lambda q: q * [1, -1]), vec(0, v, 0), X, -Z, 0.25, FLOOR, back=ASHLAR)
    with m.steel():
        a = o + e * 0.98                                # rungs along the edge of the hatch, their back to the wall
        for lo, hi in ((GALLERY, 13.8), (13.8, CREST)):
            m.ladder(a + UP * lo, a + UP * (hi + 0.04), e, 0.5, SAGE, cage=False)
        # Winch of the gates: pedestal, great wheel, gears.
        c = o + back * 0.1 + s * 1.05 + UP * CREST
        m.box(c + UP * 0.45, (0.5, 0.9, 0.7), CAST, SAGE, x=e, solid=True)
        m.wheel(c + UP * 1.15 - s * 0.35, s, 0.62, 0.07, 6, CAST, BRICKRED, rim=0.07, hub=0.12, spoke=0.05, sides=26)
        m.gear(c + UP * 1.0 + s * 0.05, s, 0.4, 0.08, 34, CAST, 0)
        m.pipe([c + UP * 0.9, c - UP * 0.2], 0.06, BRASS, 0, 8)
        # Conical roof of sheet, broad eave, ball on top; ivy goes over it on the bank side.
        m.lathe(o + UP * top, [(r + 0.12, -0.04), (r + 0.12, 0.04), (1.0, 1.15), (0.5, 1.35), (0.001, 1.45)], ZINC, 0, 28)
        m.collide_ring(o + UP * top, r + 0.1, 1.2, 16, lid=0.2, top=0.9)
        m.lathe(o + UP * (top + 1.4), [(0.05, 0), (0.05, 0.8), (0.16, 0.95), (0.001, 1.15)], BRASS, 0, 10)
    n = back * 0.866 + np.cross(UP, back) * 0.5          # beside the door of the crest
    m.climb(o + n * r + UP * (CREST + 1.6), n, np.cross(UP, n), 0.5, 1.7, "ivy", r=r)
    m.anchor(o + UP * (top + 2.3))
    m.spot("vista", o + UP * (top + 1.5) + back * 0.4)
    m.glow(o + UP * (CREST + 1.9), 0.8, 5.5, (1.0, 0.94, 0.84))
    m.spot("room", o + UP * (CREST + 0.01))
    m.spot("winch", c + UP * 0.92)


def flume(m, land):
    """Concrete channel that carries a stream out of the hill and has lost its last arches."""
    a, b = vec(44.0, 23.2, -14.0), vec(19.0, 22.4, 1.5)
    d = unit(b - a)
    s = unit(np.cross(UP, d))
    L = np.linalg.norm(b - a)
    F = Collapse(8)
    F.cut(a + d * (L - 0.5), d, 0.9)
    with m.on("wall"):
        m.plate(rect(0, 0, L, 2.2), a - s * 1.1, d, s, 0.35, ASHLAR, field=F, us=np.arange(3, L, 3.0), rebar=0.0, brk=RUBBLE)
        for e in (-1, 1):
            O = a + s * e * 1.1 - UP * 0.35
            U = d if np.cross(d, UP) @ (s * e) > 0 else -d
            m.plate(rect(0, 0, L, 1.35) if U @ d > 0 else rect(-L, 0, 0, 1.35), O, U, UP, 0.3, ASHLAR, back=ASHLAR, field=F, us=np.arange(-27, 30, 3.0), rebar=0.0, brk=RUBBLE)
        for t in (0.22, 0.5, 0.7, 0.87):                   # trestles down to the bank
            p = a + (b - a) * t
            y = float(land(p[0], p[2])) - 1.0
            if p[1] - y > 1.6:
                for e in (-1, 1):
                    m.bar(p + s * e * 0.95 - UP * 0.35, vec(p[0], y, p[2]) + s * e * (0.95 + (p[1] - y) * 0.06), 0.45, 0.5, ASHLAR, 0, up=d, solid=True, wear=0.5)
                m.bar(p - s * 1.3 - UP * 0.55, p + s * 1.3 - UP * 0.55, 0.5, 0.45, ASHLAR, 0, wear=0.5)
                if p[1] - y > 7:
                    m.bar(p - s * 1.15 - UP * 5.0, p + s * 1.15 - UP * 5.0, 0.35, 0.4, ASHLAR, 0, wear=0.5)
    # Its water: a shallow run, then the fall.
    e0, e1 = a, a + d * (L - 1.0)
    n = 24
    P = np.stack([np.stack([e0 + (e1 - e0) * t + s * k * 0.8 + UP * 0.32 for k in (-1, -0.33, 0.33, 1)]) for t in np.linspace(0, 1, n)])
    uv = np.stack([np.broadcast_to(np.array([0, 0.53, 1.07, 1.6]), P.shape[:2]), np.broadcast_to(np.linspace(0, L, n)[:, None], P.shape[:2])], -1)
    with m.on("fall"):
        m.skin(P, 0, 0, uv=uv, wear=0.0, flip=bool(np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0])[1] < 0))
    foot = cascade(m, e1 - s * 0.8 + UP * 0.32, e1 + s * 0.8 + UP * 0.32, 1.6, d * 2.6, WATER, 7, 3)
    m.spot("fall", foot)
    m.spot("lip", e1 + UP * 0.6)
    m.curtain(b - d * 5.0 + s * 1.15 - UP * 0.2, s, 4.0, 4.4)
    m.curtain(b - d * 9.0 - s * 1.15 - UP * 0.2, -s, 4.0, 5.0)
    m.garden(a + d * 6.0 + UP * 0.95 + s * 0.95, 0.2, 2.6, 0.7)


class Trodden(Land):
    """The same relief once the trails are cut into it, as terrain.gd reads it (models/plants/carve.bin)."""
    worn = None

    def __init__(self, key):
        if Trodden.worn is None:
            Land(key)
            raw = (ATLAS.parent / "models" / "plants" / "carve.bin").read_bytes()
            data = zlib.decompress(raw[4:4 + int.from_bytes(raw[:4], "little")])
            k = int.from_bytes(data[:4], "little")
            runs = np.frombuffer(data[4:4 + 8 * k], "<i4").reshape(-1, 2)
            where = np.repeat(runs[:, 0] - np.r_[0, np.cumsum(runs[:-1, 1])], runs[:, 1]) + np.arange(runs[:, 1].sum())
            cut = Land.grid.astype(np.float64).ravel()
            cut[where] += np.frombuffer(data[4 + 8 * k:], "<i2") * 0.01
            Trodden.worn = cut.reshape(Land.grid.shape)
        super().__init__(key)

    def __call__(self, x, z):
        fx, fz = float(x) + self.at[0] + 1024, float(z) + self.at[1] + 1024
        i, j = int(fx), int(fz)
        u, v = fx - i, fz - j
        H = Trodden.worn
        if u + v < 1:
            return H[j, i] + (H[j, i + 1] - H[j, i]) * u + (H[j + 1, i] - H[j, i]) * v
        return H[j + 1, i + 1] + (H[j + 1, i] - H[j + 1, i + 1]) * (1 - u) + (H[j, i + 1] - H[j + 1, i + 1]) * (1 - v)


def worn(m, land, c, size, x, seed, tip=0.0, solid=True, layer=ROCK, tint=GREY, round=5.0):
    """Block of stone that the weather has rounded: c its middle, x the way of its length. What the
    ground hides is not built."""
    c, size = np.asarray(c, float), np.asarray(size, float)
    x = unit(x)
    z = unit(np.cross(x, UP))
    A = rot(z, tip) @ np.stack([x, UP, z], 1)
    lat = np.radians([-90, -60, -42, -28, 0, 28, 42, 60, 90])
    lon = np.radians([q * 90 + a for q in range(4) for a in (0, 35, 55)] + [360])
    d = np.stack([np.cos(lat)[:, None] * np.cos(lon), np.broadcast_to(np.sin(lat)[:, None], (9, 13)), np.cos(lat)[:, None] * np.sin(lon)], -1)
    r = (np.abs(d) ** round).sum(-1) ** (-1 / round)
    q = d * r[..., None]
    n = noise((q * size).reshape(-1, 3) * 1.5 + seed * 5.3, seed).reshape(r.shape)
    k = noise((q * size).reshape(-1, 3) * 4.2 + seed * 2.9, seed + 3).reshape(r.shape)
    n[:, -1], k[:, -1] = n[:, 0], k[:, 0]
    for g in (n, k):
        g[0], g[-1] = g[0].mean(), g[-1].mean()
    P = c + (q * (1 + n * 0.16 + k * 0.05)[..., None] * size / 2) @ A.T
    deep = np.array([[land(q[0], q[2]) - q[1] for q in row] for row in P])
    deep = np.minimum(np.minimum(deep[1:, 1:], deep[:-1, 1:]), np.minimum(deep[1:, :-1], deep[:-1, :-1]))
    m.skin(P, layer, tint, wear=0.35 + 0.3 * np.abs(k), close=True, flip=False, keep=deep < 0.12)
    if solid:
        m.collide_box(c, A[:, 0], A[:, 1], A[:, 2], size * 0.46)


def mooring(m, land, foot, out, y, seed):
    """Dry stones piled against the rock and half swallowed by it; the last one holds the ring of a cable, at
    the height y. Gives the ring."""
    out = unit(vec(out[0], 0, out[1]))
    side = np.cross(UP, out)
    g = np.random.default_rng(seed)

    def against(h):
        for k in np.arange(0, 3.0, 0.05):
            p = foot + out * k
            if land(p[0], p[2]) >= h:
                break
        return vec(p[0], h, p[2])

    h = land(foot[0], foot[2]) - 0.25
    row = 0
    while h < y - 0.75:
        tall = min(g.uniform(0.46, 0.62), y - 0.45 - h)
        c = against(h + tall * 0.4)
        edge = -1.25 + g.uniform(-0.22, 0.3) + row * 0.1
        while edge < 0.85 - row * 0.1 + g.uniform(-0.1, 0.1):
            w = g.uniform(0.55, 1.15)
            o = c + side * (edge + w / 2) + UP * tall * 0.1 + out * g.uniform(-0.08, 0.22)
            worn(m, land, o, (w + 0.05, tall + 0.07, g.uniform(0.85, 1.1)), side + out * g.uniform(-0.12, 0.12), int(g.integers(99)), g.uniform(-0.05, 0.05))
            edge += w
        h += tall
        row += 1
    c = against(y - 0.2)
    worn(m, land, c, (1.6, 0.95, 1.25), side + out * 0.1, seed, 0.04)
    ring = c - out * 0.65 + UP * 0.12
    with m.steel():
        m.lathe(ring + out * 0.12, [(0.001, 0.1), (0.21, 0.08), (0.23, 0.02), (0.23, -0.12)], CAST, OXIDE, 10, axis=-out)
        a = np.linspace(0, TAU, 15)
        m.rod(ring - out * 0.1 + 0.13 * (np.cos(a)[:, None] * UP - np.sin(a)[:, None] * out), 0.03, CORRODED, 0, 6)
    for e, l in ((-1.0, 0.5), (1.0, 0.7)):
        m.clump(c + side * e * 0.55 + UP * 0.5, unit(UP - out * 0.5), l)
        m.tuft(against(h) + side * e * 1.2, 0.8)
    q = c + side * 0.2 + out * 0.2 + UP * 0.35
    m.leaves(q - out * 0.75 - UP * 1.0 + side * 0.5, -out, side, 0.5, 0.75)
    return ring - out * 0.2


def footbridge(m, old, land):
    """Suspension bridge of the trail, from ledge to ledge of the gorge: two gates of iron, four cables moored
    to old stones on either side of the path, planks, one of them missing here and there. The deck lies on the
    path at both ends. `old` takes the stones: they are greener than the planks and the iron."""
    here = lambda x, z, up=0.0: vec(x - land.at[0], land(x - land.at[0], z - land.at[1]) + up, z - land.at[1])
    a, b = here(34.15, -687.13, 0.05), here(59.35, -702.84, 0.05)
    d = unit(vec(b[0] - a[0], 0, b[2] - a[2]))
    s = np.cross(UP, d)
    L = np.linalg.norm(b - a)
    n = int(L / 0.28)
    sag = 1.05
    deck = lambda t: a + (b - a) * t - UP * sag * 4 * t * (1 - t)
    free = [deck(t)[1] - land(deck(t)[0], deck(t)[2]) for t in np.linspace(0, 1, 121)]
    print("  passerelle : %.1f m, de %.2f à %.2f m, au moins %.2f m au-dessus du sol" % (L, a[1], b[1], min(free)))
    with m.on("wall@200"):
        for k in range(n):
            if m.rng.random() < 0.045 and 6 < k < n - 6:
                continue
            t = (k + 0.5) / n
            p = deck(t)
            w = m.rng.uniform(0.92, 1.06)
            x = rot(UP, m.rng.uniform(-0.03, 0.03)) @ s
            m.box(p - UP * 0.03, (1.75 * w, 0.05, 0.25), PLANKS, 0, x=x, y=unit(UP + d * m.rng.uniform(-0.03, 0.03)), wear=m.rng.uniform(0.2, 1.0))
        for p, out in ((a, -d), (b, d)):                     # the beam that the first plank rests on
            m.box(p + out * 0.1 - UP * 0.1, (2.15, 0.17, 0.2), PLANKS, 0, x=s, wear=0.9)
    # What carries the feet is in spans.gd (DECK: these ends, this sag), there before the place is built.
    H = 4.6
    with old.steel():
        for p, out, seed in ((a, -d, 3), (b, d, 8)):
            # Threshold: flat stones sunk in the path, worn hollow by the boots; and the brow that carries the end.
            for k, w in enumerate((1.75, 1.45, 1.6)):
                o = p + out * (0.52 + k * 0.68) + s * old.rng.uniform(-0.14, 0.14)
                worn(old, land, vec(o[0], land(o[0], o[2]) - 0.13, o[2]), (w, 0.36, 0.62), s + d * old.rng.uniform(-0.12, 0.12), seed * 7 + k, solid=False, round=4.0)
            for k in np.arange(0.2, 4.0, 0.05):
                o = p - out * k
                top = deck(k / L if out @ d < 0 else 1 - k / L)[1]
                if top - land(o[0], o[2]) > 0.55:
                    break
            for r in range(2):
                for e in (-0.62, 0.05, 0.68):
                    q = o + s * (e + old.rng.uniform(-0.05, 0.05)) + out * (0.2 - r * 0.12)
                    worn(old, land, vec(q[0], top - 0.42 - r * 0.5, q[2]), (0.72, 0.58, 0.95), s, seed * 11 + r * 3 + int(e * 2), old.rng.uniform(-0.05, 0.05))
        # Moorings: the two of the west lean on the cliff above the path, those of the east on the slopes beside it.
        rings = {(0, 1): mooring(old, land, here(31.0, -686.45), (-0.85, 0.53), 16.35, 21), (0, -1): mooring(old, land, here(33.1, -685.3), (-0.6, 0.8), 16.2, 22),
                 (1, 1): mooring(old, land, here(60.9, -706.0), (0.35, -0.94), 19.75, 23), (1, -1): mooring(old, land, here(63.2, -701.7), (0.95, 0.3), 19.9, 24)}
    with m.steel():
        for e in (-1, 1):
            o = s * e * 0.95
            t = np.linspace(0, 1, 33)
            m.rod(np.array([deck(q) + o - UP * 0.07 for q in t]), 0.03, IRON, 0, 6)
            main = np.array([a + (b - a) * q + o * 1.12 + UP * (H - (H - 0.9 + sag) * 4 * q * (1 - q)) for q in t])
            m.rod(main, 0.045, IRON, 0, 7)
            for i, p in enumerate((a, b)):
                top, g = p + o * 1.12 + UP * H, rings[i, e]
                line = np.array([top + (g - top) * q - UP * 0.35 * q * (1 - q) for q in np.linspace(0, 1, 7)])
                m.rod(line, 0.045, IRON, 0, 7)
                k = unit(line[-1] - line[-2])                # the screw that once kept it tight
                m.lathe(g - k * 0.75, [(0.001, 0), (0.05, 0.02), (0.075, 0.1), (0.075, 0.5), (0.05, 0.6), (0.001, 0.62)], CAST, OXIDE, 8, axis=k)
            with m.steel(150):
                hand = np.array([deck(q) + o + UP * 1.0 for q in t])
                m.rod(hand, 0.02, CORRODED, SAND, 5)
                for k in range(1, 32):
                    m.rod([main[k], deck(t[k]) + o - UP * 0.07], 0.011, IRON, 0, 4)
            for i, p in enumerate((a, b)):
                q = p + o * 1.12
                y = land(q[0], q[2])
                m.lattice(vec(q[0], y - 0.5, q[2]), q + UP * (H + 0.1), 0.42, 0.42, 0.7, 0.07, 0.035, IRON, OXIDE, taper=0.75, solid=False)
                m.collide_box(q + UP * (H / 2 - 0.4), X, UP, Z, vec(0.17, H / 2 + 0.4, 0.17))
                m.lathe(q + UP * (H + 0.08), [(0.22, 0), (0.22, 0.08), (0.08, 0.16), (0.1, 0.3), (0.001, 0.42)], CAST, OXIDE, 12)
                f = q + s * e * 0.16                         # its foot, in the ground
                with old.steel():
                    worn(old, land, vec(f[0], y - 0.05, f[2]), (0.72, 0.5, 0.78), d + s * 0.1 * e, 60 + i * 2 + e, 0.03, solid=False)
                m.tuft(vec(f[0], y, f[2]) + s * e * 0.5, 0.9)
        for p in (a, b):
            m.bar(p - s * 1.05 + UP * H, p + s * 1.05 + UP * H, 0.14, 0.2, IRON, OXIDE)
            m.rod(bezier(p - s * 1.0 + UP * (H - 0.9), p + UP * (H + 0.1), p + s * 1.0 + UP * (H - 0.9), 9), 0.03, CAST, OXIDE, 6)
            m.anchor(p + UP * (H + 0.2))


def barrage(out):
    b = Hall(101)
    m = b.m
    land = Land("barrage")
    with m.on("wall"):
        dam(m, land)
        valve_tower(b)
        flume(m, land)
    for u, v, hx, hz in ((-18.0, CREST, 1.0, 2.4), (20.0, CREST, 1.0, 2.4)):
        p = on_dam(np.array(u), np.array(v + 0.03), np.array(1.4))
        m.garden(p, hx, hz, 0.8)
    m.tree(on_dam(np.array(25.4), np.array(CREST), np.array(0.9)), 0.5)
    g = lambda x, z: float(land(x, z))
    for kind, p in (("crystal", on_dam(np.array(-13.2), np.array(GALLERY + 0.02), np.array(2.4))), ("mushroom", on_dam(np.array(8.0), np.array(GALLERY + 0.02), np.array(2.2))), ("crystal", on_dam(np.array(12.0), np.array(GALLERY + 0.02), np.array(2.2))),
                    ("herb", vec(-24.0, g(-24, 24), 24.0)), ("herb", vec(30.0, g(30, -12), -12.0)), ("honey", on_dam(np.array(TOWER + 3.0), np.array(CREST + 0.02), np.array(1.2)))):
        m.pick(kind, *p)
    m.spot("gallery", on_dam(np.array(TOWER - 1.5), np.array(GALLERY + 0.02), np.array(2.4)))
    m.finish(out, "barrage", rays=32, ground=False, under=Trodden("barrage"))


def bridge(out):
    m, old = Works(103), Works(104)
    footbridge(m, old, Trodden("barrage"))
    m.finish(out, "barrage_pont", rays=24, ground=False, cell=0)
    old.finish(out, "barrage_pierres", rays=24, ground=False, cell=0)


MODELS = {"barrage": barrage, "barrage_pont": bridge}

if __name__ == "__main__":
    run(MODELS)
