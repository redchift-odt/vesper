"""Quays, bridges, clock tower, water wheel, market, orangery, tea house and gardens of Le Refuge.

    python village_quays.py models <raw folder> [name ...]

The canal is read from the real river of atlas/plan.json: it bends, and the village bends with it.
Models named in VILLAGE are in village axes (origin = centre of the place, y = altitude); the others have
their own axes and are set down by village_plan.py from PLACED and SINGLES.
"""
import json
import math
import sys
import zlib

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

import village_kit as V
from ruinlib import UP, rot, unit, vec
from village_kit import GAME, TAU, Town, main, opening
from village_rooms import bench, boards, canopy, counter, cushion, fit, frame_storey, hole, jars, rug, table, win

CENTER = np.array([30.0, 420.0])
WATER, QUAY = -1.6, 1.06
EDGE, DECK, FRONT = 5.2, 8.0, 11.3        # from the axis of the canal: edge of the deck, its back, house fronts
X, Z = vec(1, 0, 0), vec(0, 0, 1)

_river = None
_land = None


def axis(z):
    """x of the middle of the canal at a given z (world), smooth."""
    global _river
    if _river is None:
        r = np.array(json.loads((GAME / "atlas" / "plan.json").read_text("utf-8"))["river"])
        _river = r[r[:, 1] > 300]
    r = _river
    i = int(np.clip(np.searchsorted(r[:, 1], z) - 1, 1, len(r) - 3))
    t = (z - r[i, 1]) / (r[i + 1, 1] - r[i, 1])
    p = r[i - 1:i + 3, 0]
    return float(0.5 * (2 * p[1] + (p[2] - p[0]) * t + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t ** 2 + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * t ** 3))


def bank(z, d, y=0.0):
    """Point at the distance d from the axis (d < 0: west), in village axes, and the yaw of a front facing the water."""
    k = (axis(z + 0.5) - axis(z - 0.5))
    t = unit(vec(k, 0, 1))                     # down the canal, southwards
    n = vec(t[2], 0, -t[0])                    # east
    p = vec(axis(z) - CENTER[0], y, z - CENTER[1]) + n * d
    look = -n if d > 0 else n
    return p, math.atan2(look[0], look[2])


def ground(x, z):
    """Altitude of the land in village axes."""
    global _land
    if _land is None:
        raw = (GAME / "atlas" / "height.bin").read_bytes()
        try:
            raw = zlib.decompress(raw)
        except zlib.error:
            raw = zlib.decompressobj(-15).decompress(raw)
        _land = np.frombuffer(raw, np.float32)
        _land = _land.reshape(int(len(_land) ** 0.5), -1)
    u, v = np.asarray(x, float) + CENTER[0] + 1024, np.asarray(z, float) + CENTER[1] + 1024
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    h = _land
    return (h[j, i] * (1 - a) + h[j, i + 1] * a) * (1 - b) + (h[j + 1, i] * (1 - a) + h[j + 1, i + 1] * a) * b


# ---------------------------------------------------------------- the plan

# house: (z along the canal, side, width, depth)
HOUSES = {"cartes": (458.5, -1, 9.4, 8.6), "simples": (445.0, -1, 8.6, 7.2), "bibliotheque": (427.0, -1, 11.2, 10.4), "veillee": (388.0, -1, 13.4, 9.8), "marees": (366.0, -1, 8.6, 7.6),
          "lutherie": (461.0, 1, 7.4, 7.8), "forge": (447.0, 1, 11.4, 8.4), "poste": (429.5, 1, 7.0, 7.0), "taillerie": (414.0, 1, 10.0, 7.6), "etoiles": (397.0, 1, 8.8, 8.8)}
BELFRY, SOUTH, TIMBER, IRON = 377.0, 472.0, 437.0, 393.5
TREE = (-38.4, -3.6)                           # the great tree of the square
SQUARE = (400.5, 420.5, -34.0)                 # z from, z to, how far west of the axis
GARLANDS = (384.5, 401.5, 421.5, 431.5, 443.5, 451.5, 465.5)


def local(name, x, y, z):
    """Point of a house or of a placed model, in village axes."""
    p, yaw = PLACED[name]
    return p + rot(UP, yaw) @ vec(x, y, z)


PLACED = {}
for _n, (_z, _s, _w, _d) in HOUSES.items():
    PLACED[_n] = bank(_z, _s * FRONT, QUAY)
PLACED["beffroi"] = (bank(BELFRY, 0, QUAY)[0], bank(BELFRY, 1)[1] + math.pi / 2)       # its x axis crosses the canal
PLACED["pont_pierre"] = (bank(SOUTH, 0, QUAY)[0], bank(SOUTH, 1)[1] + math.pi / 2)
PLACED["pont_lanternes"] = (bank(TIMBER, 0, QUAY)[0], bank(TIMBER, 1)[1] + math.pi / 2)
PLACED["roue"] = (local("taillerie", 1.7, -0.30, 6.05 + 0.75), PLACED["taillerie"][1])
PLACED["tram"] = (bank(434.6, -(FRONT + 4.6), QUAY)[0], bank(434.6, -1)[1])
PLACED["lavoir"] = (bank(437.2, FRONT + 8.0, QUAY)[0], bank(437.2, 1)[1])
PLACED["orangerie"] = (vec(-41.0, float(ground(-41.0, -56.0)) + 0.14, -59.0), 0.12)
PLACED["the"] = (bank(487.0, -7.6, QUAY)[0], bank(484.0, -1)[1] - math.pi / 2)
PLACED["tableau"] = (vec(-33.0, QUAY, -8.5), 1.45)
PLACED["arche"] = (vec(-54.5, 0.0, -30.5), 0.30)
PLACED["puits"] = (vec(-26.0, QUAY, -11.0), 0.0)
PLACED["brasero"] = (vec(-35.2, QUAY, -15.3), 0.0)
PLACED["charrette"] = (vec(-31.0, QUAY, -21.4), 0.35)
PLACED["cabine"] = (vec(-37.0, QUAY, 1.9), math.pi - 0.2)


# What stands on its own: model -> list of (point, yaw).

SINGLES = {
    "etal_a": [(vec(-27.4, QUAY, -1.3), math.pi)], "etal_b": [(vec(-31.9, QUAY, -1.3), math.pi)],
    "etal_c": [(vec(-42.2, QUAY, -14.4), math.pi / 2)], "etal_d": [(vec(-42.4, QUAY, -8.6), math.pi / 2 - 0.08)],
    "ratelier": [(local("forge", -5.7 - 0.42, 0, -2.5), PLACED["forge"][1] - math.pi / 2)],
}


# ---------------------------------------------------------------- quays

def ribbon(z0, z1, d0, d1, step=1.0):
    """Strip of land between two distances of the axis, as a polygon (x, -z) in village axes."""
    zs = np.arange(z0, z1 + 0.01, step)
    a = [bank(z, d0)[0] for z in zs]
    b = [bank(z, d1)[0] for z in zs[::-1]]
    return Polygon([(p[0], -p[2]) for p in a + b]).buffer(0)


def paved():
    """Paving: two quays, the square, the lanes between the houses, up to the roads."""
    west = ribbon(357, 482, -DECK + 0.1, -FRONT - 1.0)
    east = ribbon(366, 482, DECK - 0.1, FRONT + 1.0)
    square = ribbon(SQUARE[0] - 3.0, SQUARE[1], -DECK, SQUARE[2])
    lane = lambda pts, w: LineString([(x, -z) for x, z in pts]).buffer(w / 2, cap_style=2, join_style=1)
    P = lambda z, d: tuple(bank(z, d)[0][[0, 2]])
    lanes = [lane([P(451.6, -9), P(451.6, -20), (-52, 20)], 3.4), lane([P(422.5, 9), P(422.5, 22), (30, 6), (52, 10)], 4.6), lane([P(437, 9), P(437, 13)], 6.5),
             lane([P(377, 9), P(377, 19)], 5.0), lane([P(377, -9), P(377, -19)], 5.0), lane([(-41.5, -18), (-41.2, -34), (-40.0, -51.5)], 3.0), lane([(-34, -20), (-46, -20), (-52, -20.5)], 6.0),
             lane([P(437, -9), P(438.6, -20)], 2.8), lane([P(454.6, 9), P(454.6, 24)], 2.6), lane([P(405, 9), P(405, 24)], 3.0)]
    body = shapely.union_all([west, east, square, *lanes]).buffer(0.6).buffer(-0.6)
    canal = ribbon(336, 510, -DECK + 0.1, DECK - 0.1)
    return body.difference(canal), square


def pave_height(body):
    """Altitude of the paving: level near the houses, sinking to the grass at its outer edge."""
    line = body.boundary.difference(ribbon(336, 510, -DECK - 0.6, DECK + 0.6))

    def y(x, z):
        d = shapely.distance(shapely.points(np.asarray(x, float), -np.asarray(z, float)), line)
        k = np.clip(d / 2.6, 0, 1)
        k = k * k * (3 - 2 * k)
        return (ground(x, z) - 0.05) * (1 - k) + (QUAY + 0.02 * np.sin(np.asarray(x) * 0.7) * np.sin(np.asarray(z) * 0.6)) * k
    return y


def quais(out):
    """Timber decks over the banks, their piles, the paving behind."""
    import mapbox_earcut as earcut
    m = Town(201)
    body, square = paved()
    height = pave_height(body)
    step = 0.9
    x0, y0, x1, y1 = body.bounds
    shapely.prepare(body)
    fan = square.buffer(-0.35)
    for layer, area in ((V.COBBLE, body.difference(fan)), (V.FAN, body.intersection(fan))):
        gx, gy = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step))
        cells = shapely.intersection(shapely.box(gx.ravel(), gy.ravel(), gx.ravel() + step, gy.ravel() + step), area)
        P, T, base = [], [], 0
        for c in cells:
            for g in V._polys(c):
                if g.area < 1e-4:
                    continue
                rings = [np.array(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
                v = np.concatenate(rings)
                t = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
                P.append(v)
                T.append(t + base)
                base += len(v)
        v, t = np.concatenate(P), np.concatenate(T)
        x, z = v[:, 0], -v[:, 1]
        p = np.stack([x, height(x, z), z], 1)
        e = 0.2
        n = unit(np.stack([height(x - e, z) - height(x + e, z), np.full(len(x), 2 * e), height(x, z - e) - height(x, z + e)], 1))
        a = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])[:, 1]
        t = np.where((a > 0)[:, None], t, t[:, ::-1])
        m.add(p, n, v, layer, t, 0.4, V.RAW, tan=X)
        m.collide(p[t])
    # Kerb of worn stones between boards and cobbles, then the boards themselves.
    gaps = [(-1, 403.5, 411.5)]              # wide steps down to the water, on the square
    r = m.rng
    for s, z0, z1 in ((-1, 357.0, 482.0), (1, 366.0, 482.0)):
        z = z0
        while z < z1:
            if not any(g[0] == s and g[1] < z < g[2] for g in gaps):
                w = 0.204
                (a, _), (b, _) = bank(z + w / 2, s * (EDGE - r.uniform(0.0, 0.06)), QUAY - 0.025), bank(z + w / 2, s * (DECK + 0.05), QUAY - 0.025)
                m.part("planche_" + "abc"[r.integers(3)], (a + b) / 2, math.atan2(b[0] - a[0], b[2] - a[2]) + math.pi * r.integers(2), V.SILVER if r.random() < 0.90 else V.UMBER)
                z += w
            else:
                z += 0.2
        for q in np.arange(z0, z1, 0.94):
            if not any(g[0] == s and g[1] - 0.4 < q < g[2] for g in gaps):
                (a, _), (b, _) = bank(q, s * (DECK + 0.16), QUAY - 0.02), bank(q + 0.93, s * (DECK + 0.16), QUAY - 0.02)
                m.stone((a + b) / 2, (np.linalg.norm(b - a) - 0.012, 0.16, 0.26), x=unit(b - a))
        # Beams, piles, a few of them standing above the deck with a rope between.
        for d in (EDGE + 0.12, DECK - 0.35):
            pts = [bank(q, s * d, QUAY - 0.19)[0] for q in np.arange(z0, z1 + 0.1, 2.5)]
            for q, a, b in zip(np.arange(z0, z1, 2.5), pts[:-1], pts[1:]):
                if not any(g[0] == s and g[1] - 1.5 < q < g[2] for g in gaps):
                    m.beam(a, b, 0.20, 0.26, V.UMBER)
        for k, q in enumerate(np.arange(z0 + 0.3, z1, 2.5)):
            if any(g[0] == s and g[1] - 0.3 < q < g[2] + 0.3 for g in gaps):
                continue
            for d in (EDGE + 0.12, DECK - 0.35):
                p, _ = bank(q, s * d)
                top = QUAY - 0.30
                tall = d < 6 and k % 3 == 0
                foot = min(-2.2, float(ground(p[0], p[2])) - 0.3)
                m.log(vec(p[0], foot, p[2]), vec(p[0] + r.uniform(-0.03, 0.03), QUAY + 0.78 if tall else top, p[2]), 0.135 + r.uniform(-0.015, 0.02), V.OAK, V.UMBER if d < 6 else V.SOOT, 8 if d < 6 else 5, 0.0, tall, 0.94)
                if tall:
                    m.turned((p[0], QUAY + 0.76, p[2]), [(0.15, 0), (0.16, 0.05), (0.10, 0.10), (0.001, 0.13)], V.COPPER, V.METAL, 9)
            if k % 2 == 0:
                a, b = bank(q, s * (EDGE + 0.1), -1.75)[0], bank(q, s * (DECK - 0.6), QUAY - 0.35)[0]
                m.beam(a, b, 0.12, 0.14, V.UMBER)
        # Walkable deck.
        zs = sorted({*np.arange(z0, z1 + 0.01, 1.0), *(e for g in gaps if g[0] == s for e in g[1:])})
        for a, b in zip(zs[:-1], zs[1:]):
            if any(g[0] == s and g[1] - 0.01 <= a < g[2] for g in gaps):
                continue
            q = [bank(a, s * EDGE, QUAY)[0], bank(b, s * EDGE, QUAY)[0], bank(b, s * (DECK + 0.3), QUAY)[0], bank(a, s * (DECK + 0.3), QUAY)[0]]
            g = [c - UP * 0.3 for c in q]
            m.collide([[q[0], q[1], q[2]], [q[0], q[2], q[3]], [g[0], g[1], g[2]], [g[0], g[2], g[3]], [q[0], q[1], g[1]], [q[0], g[1], g[0]]])
    # Great steps of the square, from the paving down under the water.
    n = 13
    for i in range(n):
        d0 = DECK + 0.35 - i * 0.36
        y = QUAY - i * 0.235
        for z in np.arange(403.5, 411.4, 1.0):
            (a, _), (b, _) = bank(z, -d0 + 0.0, y - 0.13), bank(z + 1.0, -d0, y - 0.13)
            m.stone((a + b) / 2 + unit(np.cross(UP, b - a)) * 0.0, (np.linalg.norm(b - a) - 0.012, 0.27, 0.46), x=unit(b - a), jitter=0.012)
    a0, a1 = bank(403.5, -(DECK + 0.55), QUAY)[0], bank(411.5, -(DECK + 0.55), QUAY)[0]
    b0, b1 = bank(403.5, -(DECK + 0.55 - n * 0.36), QUAY - n * 0.235)[0], bank(411.5, -(DECK + 0.55 - n * 0.36), QUAY - n * 0.235)[0]
    m.collide([[a0, a1, b1], [a0, b1, b0]])
    for z in (403.3, 411.7):
        for i in range(8):
            p, yaw = bank(z, -(DECK + 0.3 - i * 0.46), 0)
            h = QUAY + 0.12
            m.stone((p[0], (h - 3.2) / 2, p[2]), (0.40, h + 3.2, 0.48), x=(math.sin(yaw + math.pi / 2), 0, math.cos(yaw + math.pi / 2)))
        (a, _), (b, _) = bank(z, -(DECK + 0.5), QUAY + 0.05), bank(z, -(EDGE - 0.3), QUAY + 0.05)
        m.collide_box((a + b) / 2 - UP * 1.5, unit(b - a), UP, np.cross(unit(b - a), UP), vec(np.linalg.norm(b - a) / 2, 1.6, 0.2))
        m.part("lanterne", bank(z, -(EDGE + 0.2), QUAY + 0.63)[0])
        m.lamp(bank(z, -(EDGE + 0.2), QUAY + 0.5)[0], 1.0)
    # Lamp posts, benches, ladders, moorings.
    for z, s in ((361, -1), (373, -1), (398.5, -1), (415.5, -1), (433, -1), (441.5, -1), (452, -1), (463, -1), (479, -1), (370, 1), (385, 1), (402.5, 1), (421.5, 1), (425, 1), (440.5, 1), (453.5, 1), (467, 1), (479, 1)):
        post(m, bank(z, s * (DECK + 0.45), QUAY)[0], bank(z, s)[1])
    for z, s in ((416.8, -1), (448, -1), (424.2, 1), (455.5, 1), (388, 1)):
        p, yaw = bank(z, s * (DECK - 0.25), QUAY)
        bench(m, 1.9, p, yaw, V.SILVER, "wall", True)
    for z, s in ((383.0, 1), (405.0, 1), (424.0, -1), (433.0, 1), (450.0, -1), (456.0, 1), (467.0, -1), (479.5, -1)):
        p, yaw = bank(z, s * (EDGE - 0.03), -3.0)
        m.ladder(p, QUAY + 3.0 + 0.1, yaw)
    # Masts of the garlands.
    for z in GARLANDS:
        for s in (-1, 1):
            p, yaw = bank(z, s * (EDGE + 0.28), QUAY)
            m.log(p - UP * 0.3, p + UP * 4.75, 0.085, V.OAK, V.UMBER, 8, 0.006, True, 0.75)
            m.turned(p + UP * 4.7, [(0.08, 0), (0.10, 0.04), (0.05, 0.12), (0.07, 0.20), (0.001, 0.28)], V.COPPER, V.METAL, 8)
            m.tube([p + UP * 4.55, bank(z + 1.7, s * (DECK - 0.4), QUAY)[0]], 0.010, V.FLAX, V.LINEN, 4)
    # Garlands across the canal: a rope, nine blown-glass globes, their light on the water.
    for z in GARLANDS:
        a, b = bank(z, -EDGE - 0.25, QUAY + 4.55)[0], bank(z, EDGE + 0.25, QUAY + 4.55)[0]
        at = lambda t: a + (b - a) * t - UP * 0.95 * 4 * t * (1 - t)
        m.tube([at(t) for t in np.linspace(0, 1, 25)], 0.011, V.FLAX, V.LINEN, 4)
        for i in range(9):
            t = (i + 0.7) / 9.4
            m.part("lampion", at(t), i * 0.7, 0, 1.25 if i % 3 else 1.6)
        for t in (0.2, 0.5, 0.8):
            m.lamp(at(t) - UP * 0.25, 1.1)
    m.finish(out, "quais", 32)


def post(m, p, yaw):
    """Lamp post of the quays: an old railing column carrying a lantern."""
    with m.at(p, yaw):
        m.turned((0, 0, 0), [(0.15, -0.1), (0.15, 0.10), (0.10, 0.16), (0.075, 0.5), (0.055, 0.6), (0.045, 2.55), (0.08, 2.62), (0.05, 2.70), (0.03, 2.95), (0.055, 3.0), (0.001, 3.10)], V.IRON, V.METAL, 10)
        t = np.linspace(0, 1, 13)
        a = 1.5 * math.pi * t - 0.3
        m.tube(np.stack([0 * t, 2.62 + 0.30 * np.sin(np.minimum(a, 2.2)) , 0.62 * t], 1), 0.016, V.IRON)
        m.tube(np.stack([0 * t, 2.45 - 0.35 * (1 - t) ** 2, 0.42 * t], 1), 0.011, V.IRON)
        m.part("lanterne", (0, 2.62 + 0.30 * math.sin(2.2), 0.60))
        m.lamp((0, 2.5, 0.60), 1.15)
        m.collide_box(vec(0, 1.3, 0), X, UP, Z, vec(0.08, 1.4, 0.08))


# ---------------------------------------------------------------- bridges

def pont_pierre(out):
    """South bridge: one broad arch of stones from the dead city, worn parapets, four lanterns."""
    m = Town(202)
    half, width, rise = 8.3, 4.6, 1.35
    top = lambda x: rise * (1 - (np.asarray(x) / half) ** 2) ** 1.0 * (np.abs(x) < half)
    xs = np.linspace(-half, half, 29)
    arch = opening(0, -4.8, 10.2, 5.35, 0.55, 18)
    deck = Polygon([(-half, -4.8), (half, -4.8), *[(x, float(top(x)) - 0.02) for x in xs[::-1]]])
    for s in (-1, 1):
        O, U = vec(-half * s, 0, s * width / 2), vec(s, 0, 0)
        g = deck if s > 0 else shapely.affinity.scale(deck, -1, 1, origin=(0, 0))
        g = shapely.affinity.translate(g.difference(arch), half, 0)
        m.wall(g, O, U, UP, 0.4, (V.STONE, V.RAW), rim=False, solid=False, grid=1.1)
        c, r, a = V.arch_of(10.2, 0.55)
        spring = -4.8 + 5.35 - (r - c)
        n = 27
        for i in range(n):
            t0, t1 = -a + 2 * a * i / n, -a + 2 * a * (i + 1) / n
            P = [vec(q * math.sin(t), spring - c + q * math.cos(t), s * (width / 2 + z)) for t in (t0 + 0.002, t1 - 0.002) for q in (r - 0.02, r + 0.55 + 0.14 * (i == n // 2)) for z in (-0.35, 0.09)]
            m.hexa(P, V.STONE, 0, 0.025, 0.006, uv0=(m.rng.uniform(0.1, 0.5), 1.18))
        # Parapet: blocks following the hump, coping above.
        for i in range(22):
            x = -half + (i + 0.5) * 2 * half / 22
            d = unit(vec(1, float(top(x + 0.05) - top(x - 0.05)) / 0.1, 0))
            p = vec(x, float(top(x)), s * (width / 2 - 0.02))
            m.stone(p + UP * 0.38, (2 * half / 22 - 0.012, 0.74, 0.34), x=d, y=unit(np.cross(Z, d)))
            m.stone(p + UP * 0.80, (2 * half / 22 - 0.012, 0.15, 0.48), x=d, y=unit(np.cross(Z, d)))
            m.collide_box(p + UP * 0.40, d, unit(np.cross(Z, d)), Z, vec(half / 22, 0.48, 0.17))
        for x in (-half - 0.3, half + 0.3):
            m.stone((x, 0.55, s * (width / 2 + 0.02)), (0.62, 1.4, 0.62), solid=True)
            m.stone((x, 1.32, s * (width / 2 + 0.02)), (0.78, 0.16, 0.78))
            m.turned((x, 1.38, s * (width / 2 + 0.02)), [(0.20, 0), (0.12, 0.06), (0.05, 0.14), (0.04, 0.85), (0.02, 0.95)], V.IRON, V.METAL, 8)
            m.tube([(x, 2.25, s * (width / 2 + 0.02)), (x - math.copysign(0.12, x), 2.42, s * (width / 2 + 0.02)), (x - math.copysign(0.30, x), 2.36, s * (width / 2 + 0.02))], 0.014, V.IRON)
            m.part("lanterne", (x - math.copysign(0.30, x), 2.36, s * (width / 2 + 0.02)))
            m.lamp((x - math.copysign(0.30, x), 2.1, s * (width / 2 + 0.02)), 1.1)
    # Vault underneath, paving on top, both walked on or swum under.
    c, r, a = V.arch_of(10.2, 0.55)
    spring = -4.8 + 5.35 - (r - c)
    t = np.linspace(-a, a, 19)
    A = np.array([[vec(r * math.sin(q), spring - c + r * math.cos(q), z) for z in np.linspace(-width / 2, width / 2, 5)] for q in t])
    n = np.array([[vec(-math.sin(q), -math.cos(q), 0)] * 5 for q in t])
    m._grid(A, n, V.STONE, V.RAW, 1)
    for i in range(18):
        m.collide([[A[i, 0], A[i, 4], A[i + 1, 4]], [A[i, 0], A[i + 1, 4], A[i + 1, 0]]])
    for x in (-5.1, 5.1):
        m.wall(shapely.box(0, -4.8, width, spring + 0.05), (x, 0, -width / 2 if x > 0 else width / 2), Z if x > 0 else -Z, UP, 0.2, (V.STONE, V.RAW), rim=False)
    zs = np.linspace(-width / 2 + 0.1, width / 2 - 0.1, 6)
    A = np.array([[vec(x, float(top(x)), z) for z in zs] for x in xs])
    n = np.array([[unit(vec(-float(top(x + 0.05) - top(x - 0.05)) / 0.1, 1, 0))] * 6 for x in xs])
    m._grid(A, n, V.COBBLE, V.RAW, 1)
    for i in range(len(xs) - 1):
        m.collide([[A[i, 0], A[i, 5], A[i + 1, 5]], [A[i, 0], A[i + 1, 5], A[i + 1, 0]]])
    m.finish(out, "pont_pierre", 40, False)


def pont_lanternes(out):
    """Pont des Lanternes: a bow of oak and copper, two lantern gates, flower boxes along the rails."""
    m = Town(203)
    half, width, rise = 8.1, 3.0, 1.15
    top = lambda x: rise * math.cos(min(1.0, abs(x) / half) * math.pi / 2) ** 1.35 if abs(x) < half else 0.0
    n = 78
    for i in range(n):
        x0, x1 = -half + 2 * half * i / n, -half + 2 * half * (i + 1) / n
        a, b = vec(x0, top(x0), 0), vec(x1, top(x1), 0)
        d = unit(b - a)
        m.cube((a + b) / 2 - UP * 0.03, (np.linalg.norm(b - a) - 0.012, 0.06, width + m.rng.uniform(-0.03, 0.05)), V.OAK, V.SILVER if m.rng.random() < 0.86 else V.UMBER, x=d, y=unit(np.cross(Z, d)), bevel=0.01, jitter=0.004, grain=2)
    m_ = 24
    pts = [vec(x, top(x), 0) for x in np.linspace(-half, half, m_ + 1)]
    for a, b in zip(pts[:-1], pts[1:]):
        e = Z * width / 2
        m.collide([[a - e, a + e, b + e], [a - e, b + e, b - e]])
        m.collide([[a - e - UP * 0.3, a + e - UP * 0.3, b + e - UP * 0.3], [a - e - UP * 0.3, b + e - UP * 0.3, b - e - UP * 0.3]])
    under = lambda x: -1.15 + (top(0) + 0.75) * math.cos(min(1.0, abs(x) / 5.6) * math.pi / 2) ** 0.9 if abs(x) < 5.6 else -1.15
    xs = np.linspace(-half + 0.1, half - 0.1, 13)
    for s in (-1, 1):
        z = s * (width / 2 - 0.1)
        for a, b in zip(xs[:-1], xs[1:]):
            m.beam((a, top(a) - 0.18, z), (b, top(b) - 0.18, z), 0.16, 0.24, V.UMBER)
            m.beam((a, top(a) + 0.98, z), (b, top(b) + 0.98, z), 0.13, 0.09, V.UMBER, bevel=0.02)
            m.beam((a, top(a) + 0.98 + 0.06, z), (b, top(b) + 0.98 + 0.06, z), 0.16, 0.025, V.COPPER, V.METAL)
            m.beam((a, top(a) + 0.16, z), (b, top(b) + 0.92, z), 0.06, 0.07, V.MADDER, V.PAINT)
            m.beam((a, top(a) + 0.92, z), (b, top(b) + 0.16, z), 0.06, 0.07, V.MADDER, V.PAINT)
            q = (vec(a, top(a), z) + vec(b, top(b), z)) / 2
            d = unit(vec(b - a, top(b) - top(a), 0))
            m.collide_box(q + UP * 0.5, d, unit(np.cross(Z, d)), Z, vec((b - a) / 2 + 0.02, 0.52, 0.06))
        for x in xs:
            m.beam((x, top(x) - 0.3, z), (x, top(x) + 1.06, z), 0.13, 0.13, V.UMBER)
        arc = np.linspace(-5.2, 5.2, 15)
        for a, b in zip(arc[:-1], arc[1:]):
            m.beam((a, under(a), z * 0.92), (b, under(b), z * 0.92), 0.22, 0.28, V.UMBER)
        for x in (-4.0, -2.4, 2.4, 4.0):
            m.beam((x, under(x), z * 0.92), (x, top(x) - 0.2, z), 0.13, 0.13, V.UMBER)
        for i, x in enumerate((-5.1, -2.6, 0.0, 2.6, 5.1)):
            m.part("jardiniere_" + "acb"[i % 3], (x, top(x) + 0.62, s * (width / 2 + 0.02)), 0 if s > 0 else math.pi, V.PETROL, 1.05)
    # Lantern gates over the two ends.
    for x in (-5.6, 5.6):
        y = top(x)
        for s in (-1, 1):
            z = s * (width / 2 + 0.05)
            m.beam((x, y - 1.0, z), (x, y + 3.35, z), 0.20, 0.20, V.MADDER, V.PAINT, solid=True)
            m.beam((x, y + 2.55, z), (x, y + 3.15, z * 0.45), 0.10, 0.10, V.MADDER, V.PAINT)
        m.beam((x, y + 3.30, -width / 2 - 0.55), (x, y + 3.30, width / 2 + 0.55), 0.22, 0.20, V.MADDER, V.PAINT)
        m.beam((x, y + 2.95, -width / 2 - 0.2), (x, y + 2.95, width / 2 + 0.2), 0.12, 0.13, V.MADDER, V.PAINT)
        for s in (-1, 1):
            m.slope((x, y + 3.42, 0), Z, width + 1.7, (s, 0, 0), [(0.62, 0.02), (0.42, 0.10), (0, 0.42)], (V.PETROL, V.NIGHT, V.CREAM), pattern="vagues", rafters=False, solid=True, thick=0.05)
        for k in range(11):
            m.half_tile(vec(x, y + 3.90, -width / 2 - 0.70 + k * 0.44), Z, V.NIGHT, 0.10)
        for z in (-0.85, 0.0, 0.85):
            m.part("lanterne", (x, y + 2.9, z), 0, s=1.1 if z == 0 else 0.9)
        m.lamp((x, y + 2.5, 0), 1.7)
        m.note("anchors", p=vec(x, y + 3.9, 0))
    m.finish(out, "pont_lanternes", 40, False)


def passerelle(out):
    """Iron footbridge taken from a railway station: lattice girders between the gallery of the inn and the observatory."""
    m = Town(204)
    a = local("veillee", -5.5, 3.36 + 0.0, 1.45 - 0.02)
    b = local("etoiles", -3.5, 3.42, 0.17)
    d = b - a
    l = np.linalg.norm(d)
    x = unit(d)
    z = unit(np.cross(x, UP))
    y = np.cross(z, x)
    R = np.stack([x, y, z], 1)
    with m.at(a, turn=R):
        w, n = 1.45, 14
        for i in range(int(l / 0.24)):
            m.cube(((i + 0.5) * 0.24, -0.02, 0), (0.228, 0.045, w), V.OAK, V.SILVER, bevel=0.008, jitter=0.003, grain=2)
        m.collide_box(vec(l / 2, -0.08, 0), X, UP, Z, vec(l / 2, 0.08, w / 2))
        for s in (-1, 1):
            q = s * (w / 2 + 0.03)
            crown = lambda u: 1.10 + 0.34 * math.sin(u * math.pi)
            for i in range(n):
                u, v = i / n, (i + 1) / n
                A, B = u * l, v * l
                m.beam((A, crown(u), q), (B, crown(v), q), 0.09, 0.07, V.IRON, V.METAL, bevel=0.01, jitter=0)
                m.beam((A, 0.08, q), (B, crown(v), q), 0.045, 0.02, V.VERDIGRIS, V.METAL, up=Z, bevel=0.004, jitter=0)
                m.beam((A, crown(u), q), (B, 0.08, q), 0.045, 0.02, V.VERDIGRIS, V.METAL, up=Z, bevel=0.004, jitter=0)
                m.beam((A, -0.2, q), (A, crown(u), q), 0.06, 0.05, V.IRON, V.METAL, up=Z, bevel=0.006, jitter=0)
                c = vec((A + B) / 2, 0.08 + (crown((u + v) / 2) - 0.08) / 2, q)
                m.turned(c - Z * 0.03, [(0.001, 0), (0.07, 0.004), (0.07, 0.056), (0.001, 0.06)], V.BRASS, V.METAL, 10, axis=Z)
            m.beam((0, 0.0, q), (l, 0.0, q), 0.05, 0.26, V.IRON, V.METAL, bevel=0.01, jitter=0)
            m.collide_box(vec(l / 2, 0.55, q), X, UP, Z, vec(l / 2, 0.62, 0.05))
        # Enamel plate of the lost line, hung under the middle.
        for s in (-1, 1):
            m.card((l / 2, -0.52, s * (w / 2 + 0.06)), 3.0, 0.75, (0, 0, s), (0, 6, 4, 1))
        m.cube((l / 2, -0.52, 0), (3.06, 0.80, w + 0.10), V.METAL, V.IRON, bevel=0.01)
        for u in (0.25, 0.75):
            m.part("lanterne", (l * u, -0.16, 0), 0, s=1.0)
            m.lamp((l * u, -0.5, 0), 1.1)
        m.note("anchors", p=vec(l / 2, 1.5, 0))
    m.finish(out, "passerelle", 40, False)


# ---------------------------------------------------------------- belfry

def beffroi(out):
    """The clock tower straddling the canal. x crosses the water; two passages on the quays, a walk above the arch,
    a stair inside the shaft, a clock on four sides, an open bell stage with the finest view of the village."""
    m = Town(205)
    m.distant = lambda c: c[1] > 26.5 or (8.0 < c[1] < 20.2 and max(abs(c[0]), abs(c[2])) > 2.3)
    W, D, H = 18.4, 6.6, 5.5                    # the gatehouse on its three arches
    stone = (V.STONE, V.RAW)
    arch = opening(W / 2, -4.8, 10.0, 9.0, 0.9, 20)
    door = [opening(c, 0.0, 2.35, 3.0, 1.0) for c in (2.35, W - 2.35)]
    face = shapely.box(0, -4.8, W, H).difference(shapely.union_all([arch, *door]))
    for s in (1, -1):
        O, U = vec(-W / 2 * s, 0, s * D / 2), vec(s, 0, 0)
        m.wall(face, O, U, UP, 0.6, stone, rim=False, grid=1.1, solid=False)
        m.surround(O, U, W / 2, -4.8, 10.0, 9.0, 0.9, 0.10, 0.52, 0.5, sill=False)
        for c in (2.35, W - 2.35):
            m.surround(O, U, c, 0.0, 2.35, 3.0, 1.0, 0.07, 0.30, 0.4, sill=False)
            m.lantern(O + U * c + UP * 3.75 + vec(0, 0, s * 0.05), 0 if s > 0 else math.pi, 0.6, 1.3)
        m.course(O + UP * (H - 0.30) + vec(0, 0, s * 0.10), O + U * W + UP * (H - 0.30) + vec(0, 0, s * 0.10), 0.26, 0.36)
    for s in (1, -1):
        m.wall(shapely.box(0, -1.6, D, H), (s * W / 2, 0, s * D / 2), (0, 0, -s), UP, 0.6, stone, rim=False, grid=1.1)
        m.quoins(s * W / 2, D / 2, s, 1, -0.6, H, 0); m.quoins(s * W / 2, -D / 2, s, -1, -0.6, H, 0)
    # Insides of the three vaults: smooth stone, and what the player bumps into.
    prism = shapely.box(0, -4.8, W, H).difference(shapely.union_all([arch, *door]))
    for g, step in [(arch, 1), (door[0], 1), (door[1], 1)]:
        q = np.array(g.exterior.coords)[:-1] - [W / 2, 0]
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([q, q[:1]]), axis=0), axis=1))])
        mid = q.mean(0)
        for i in range(1, len(q)):
            a, b = q[i], q[(i + 1) % len(q)]
            if abs(a[1] - b[1]) < 1e-6 and a[1] < 0.1:
                continue
            n = vec(b[1] - a[1], a[0] - b[0], 0)
            n = n * np.sign(n @ vec(mid[0] - a[0], mid[1] - a[1], 0))
            P = np.array([(a[0], a[1], -D / 2), (b[0], b[1], -D / 2), (b[0], b[1], D / 2), (a[0], a[1], D / 2)])
            t = [[0, 1, 2], [0, 2, 3]]
            if np.cross(P[1] - P[0], P[2] - P[0]) @ n < 0:
                t = [[0, 2, 1], [0, 3, 2]]
            m.add(P, unit(n), [[run[i], 0], [run[i + 1], 0], [run[i + 1], D], [run[i], D]], V.STONE, t, 0.4, V.RAW, tan=P[1] - P[0])
            m.collide(P[np.array(t)])
    for s in (1, -1):
        for piece in V._polys(shapely.constrained_delaunay_triangles(prism) if hasattr(shapely, "constrained_delaunay_triangles") else shapely.MultiPolygon([t for t in shapely.delaunay_triangles(prism).geoms if prism.buffer(1e-6).contains(t)])):
            t = np.array(piece.exterior.coords)[:3]
            m.collide([(p[0] - W / 2, p[1], s * D / 2) for p in t])
    # Walk above the arch, its parapet, a stair on each bank.
    m.rect_floor(-W / 2 - 0.05, W / 2 + 0.05, -D / 2 - 0.05, D / 2 + 0.05, H, 0.30, (V.STONE, V.RAW), None)
    T = 2.75                                     # half width of the shaft
    e = D / 2 - 0.12
    for s in (-1, 1):
        for a, b in ((-W / 2 + 0.2, W / 2 - 0.2),):
            n = 22
            for i in range(n):
                x = a + (b - a) * (i + 0.5) / n
                m.stone((x, H + 0.42, s * e), ((b - a) / n - 0.012, 0.84, 0.30))
                if i % 2 == 0:
                    m.stone((x, H + 0.98, s * e), ((b - a) / n + 0.03, 0.28, 0.36))
            m.collide_box(vec(0, H + 0.5, s * e), X, UP, Z, vec(W / 2 - 0.1, 0.55, 0.15))
        for z0, z1 in ((-e, -1.2), (1.2, e)):
            m.course((s * (W / 2 - 0.15), H + 0.42, z0), (s * (W / 2 - 0.15), H + 0.42, z1), 0.84, 0.30, solid=True)
        # Outer stairs rise from the lane behind towards the tower.
        m.stairs((s * (W / 2 + 6.35), -0.10, 0), (s * (W / 2 + 0.0), H, 0), 2.2, 0, V.STONE, rail="fer", closed=True)
        for k in range(4):
            x = s * (W / 2 + 0.7 + k * 1.45)
            h = H - (k * 1.45 + 0.7) * (H / 6.35) - 0.35
            if h > 0.5:
                m.stone((x, h / 2 - 0.4, 0), (0.55, h + 0.8, 1.95), solid=True)
    # The shaft: stone, then timber and limewash above the clock.
    y0, y1 = H, 21.4
    slits = [win(T, 5.3, "arche_b", V.FIR), win(T, 9.2, "arche_b", V.FIR)]
    # The walk crosses the tower beside the foot of the stairs, not under it.
    cut = {0: slits, 2: slits, 1: [hole(T + 0.35, 0.02, 1.9, 2.75, 1.0), *slits], 3: [hole(T - 0.35, 0.02, 1.9, 2.75, 1.0), *slits]}
    from village_rooms import shell
    shell(m, 2 * T, 2 * T, y1 - y0, cut, (V.RUBBLE, V.RAW), (V.RUBBLE, V.RAW), z0=T, t=0.45, y=y0, foot=0.05)
    for y in (H + 3.6, H + 7.9, y1 - 3.7, y1 - 0.12):
        for s in (-1, 1):
            m.course((-T - 0.05, y, s * (T + 0.05)), (T + 0.05, y, s * (T + 0.05)), 0.20, 0.30)
            m.course((s * (T + 0.05), y, -T - 0.05), (s * (T + 0.05), y, T + 0.05), 0.20, 0.30)
    # Dials: cream enamel, brass ring, twelve strokes, two owl eyes at the hub. The hands move (clock.gd).
    for k in range(4):
        with m.at((0, 0, 0), k * math.pi / 2):
            c = vec(0, y1 - 1.85, T + 0.10)
            m.turned(c - Z * 0.08, [(1.62, 0), (1.62, 0.10), (1.50, 0.16), (1.40, 0.14), (1.38, 0.10)], V.COPPER, V.METAL, 32, axis=Z)
            m.disc(c + Z * 0.03, 1.40, Z, V.LIME, V.IVORY, 32)
            for h in range(12):
                a = h * TAU / 12
                u = vec(math.sin(a), math.cos(a), 0)
                m.beam(c + Z * 0.045 + u * (0.98 if h % 3 else 0.88), c + Z * 0.045 + u * 1.26, 0.10 if h % 3 == 0 else 0.06, 0.02, V.INK, V.METAL, up=Z, bevel=0.004, jitter=0)
            t = np.linspace(0, TAU, 33)
            m.tube(np.stack([np.cos(t) * 1.31, c[1] + np.sin(t) * 1.31, 0 * t + c[2] + 0.045], 1), 0.014, V.BRASS, sides=4)
            m.note("marks", kind="cadran", p=c + Z * 0.075, yaw=0.0)
            for x in (-1.45, 1.45):
                m.beam((x, y1 - 0.2, T), (x, y1 - 0.2, T + 0.75), 0.18, 0.18, V.UMBER)
            m.lamp(c + vec(0, -1.5, 1.1), 2.2)
    # Bell stage: open timber, railing, bell; roofed by a tall spire with four gablets.
    B, y2 = T + 0.75, y1 + 0.12
    m.rect_floor(-B, B, -B, B, y2, 0.16, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER), holes=((-2.30, -0.75, -0.75, 2.30), (-0.76, 1.30, 0.75, 2.30)), side=(V.OAK, V.UMBER), surf="wall")
    for k in range(4):
        with m.at((0, 0, 0), k * math.pi / 2):
            m.joists((-B, 0, B), X, 2 * B, y2 - 0.25, 0.75)
            m.railing((-B + 0.12, y2, B - 0.12), (B - 0.12, y2, B - 0.12), "croix", V.UMBER)
            for x in (-B + 0.15, -1.15, 1.15):
                m.beam((x, y2, B - 0.15), (x, y2 + 3.0, B - 0.15), 0.22, 0.22, V.UMBER, solid=True)
            for x, s in ((-B + 0.15, 1), (-1.15, -1), (-1.15, 1), (1.15, -1), (1.15, 1), (B - 0.15, -1)):
                m.beam((x + s * 0.05, y2 + 2.05, B - 0.15), (x + s * 0.80, y2 + 2.85, B - 0.15), 0.13, 0.13, V.UMBER)
            m.beam((-B, y2 + 2.98, B - 0.15), (B, y2 + 2.98, B - 0.15), 0.24, 0.26, V.UMBER)
            prof = [(B + 0.95, 0.0), (B + 0.45, 0.22), (B - 0.35, 0.95), (B * 0.62, 2.6), (B * 0.40, 5.0), (B * 0.20, 8.0), (0.0, 11.2)]
            c = B + 0.95
            m.slope((0, y2 + 3.12, 0), X, 2 * c, Z, prof, (V.PETROL, V.VERDIGRIS, V.NIGHT), 0.0, clip=[(0, -c, c), *[(float(np.interp(h, *_arc(prof))), -r * 1.0, r * 1.0) for r, h in prof[1:-1]], (1, -0.03, 0.03)], pattern="bandes")
            # Gablet with an eye on each side.
            with m.at((0, y2 + 4.35, B - 0.20)):
                g = Polygon([(-0.85, -0.5), (0.85, -0.5), (0.85, 0.55), (0, 1.65), (-0.85, 0.55)])
                m.wall(g.difference(shapely.Point(0, 0.42).buffer(0.45, 6)), (0, 0, 0.35), X, UP, 0.12, (V.LIME, V.CREAM), solid=False)
                m.part("oculus", (0, 0.42, 0.29), 0, V.FIR)
                for s in (-1, 1):
                    m.wall(shapely.box(0, -0.5, 1.5, 0.55), (s * 0.85, 0, 0.35 if s > 0 else -1.15), (0, 0, -s), UP, 0.08, (V.LIME, V.CREAM), solid=False)
                    m.slope((0, 0.55, -0.45), Z, 2.1, (s, 0, 0), [(1.15, -0.28), (0.85, 0.05), (0, 1.15)], (V.INDIGO, V.CREAM), rafters=False, solid=True, thick=0.05)
                for i in range(6):
                    m.half_tile(vec(0, 1.76, 0.45 - i * 0.36), Z, V.INDIGO, 0.10)
    top = y2 + 3.12 + 11.2
    m.turned((0, top - 0.5, 0), [(0.30, 0), (0.22, 0.25), (0.08, 0.45), (0.06, 0.9), (0.20, 1.05), (0.24, 1.22), (0.18, 1.38), (0.05, 1.5), (0.035, 2.6), (0.001, 2.7)], V.COPPER, V.METAL, 14)
    owl_vane(m, vec(0, top + 1.35, 0))
    m.note("anchors", p=vec(0, top, 0))
    for x, z in ((-B, -B), (B, B), (-B, B), (B, -B)):
        m.note("anchors", p=vec(x, y2 + 3.1, z))
    # A rail around the well of the stairs.
    for a, b in (((-0.69, -0.72), (-0.69, 0.69)), ((-0.69, 0.69), (1.36, 0.69)), ((1.36, 0.69), (1.36, 2.36)), ((1.36, 2.36), (-2.36, 2.36)), ((-2.36, 2.36), (-2.36, -0.72))):
        m.railing((a[0], y2, a[1]), (b[0], y2, b[1]), "croix", V.UMBER)
    # The bell.
    y = y2 + 3.05
    m.beam((-B + 0.2, y, 0), (B - 0.2, y, 0), 0.26, 0.28, V.UMBER)
    m.turned((0, y - 1.45, 0), [(0.60, 0), (0.62, 0.05), (0.50, 0.22), (0.41, 0.50), (0.37, 0.85), (0.33, 1.02), (0.20, 1.12), (0.08, 1.18), (0.08, 1.32)], V.BRASS, V.METAL, 22)
    m.turned((0, y - 1.45, 0), [(0.56, 0.0), (0.44, 0.24), (0.34, 0.85), (0.001, 1.05)], V.SOOT, V.METAL, 18)
    m.turned((0, y - 1.60, 0), [(0.001, 0), (0.09, 0.05), (0.09, 0.14), (0.03, 0.20), (0.02, 1.0)], V.IRON, V.METAL, 10)
    m.collide_box(vec(0, y - 0.8, 0), X, UP, Z, vec(0.42, 0.65, 0.42))
    m.part("lanterne", (1.6, y - 0.12, 1.6)); m.part("lanterne", (-1.6, y - 0.12, -1.6))
    m.lamp((0, y - 0.6, 1.4), 1.8)
    # Stairs winding up the shaft, wide enough for two: landings in the corners, flights along the walls.
    w = 1.62
    q = T - 0.45 - w / 2
    corners = [vec(q, 0, q), vec(-q, 0, q), vec(-q, 0, -q), vec(q, 0, -q)]
    turns, y, first = 14, H + 0.02, 1.78
    lift = (y2 - y - first) / (turns - 1)
    rail = []
    for i in range(turns):
        a, b = corners[i % 4], corners[(i + 1) % 4]
        d = unit(b - a)
        up = lift if i else first
        foot = a + d * w / 2 if i else a - d * 0.02                 # the first flight starts from the floor and runs longer
        m.stairs(foot + UP * y, b - d * w / 2 + UP * (y + up), w, V.UMBER, rail=None, surf="wall")
        if i:
            m.cube(a + UP * (y - 0.04), (w, 0.08, w), V.OAK, V.UMBER, bevel=0.01, grain=0, solid=True)
            k = -np.sign(a)                                            # the inner corner is cut off: nobody steps into the void when turning
            u = a + k * w / 2
            m.slab(Polygon([(u[0] - k[0] * 0.03, -u[2] + k[2] * 0.03), (u[0] + k[0] * 0.42, -u[2] + k[2] * 0.03), (u[0] - k[0] * 0.03, -u[2] - k[2] * 0.42)]), y, 0.07, (V.OAK, V.UMBER), (V.OAK, V.UMBER))
        inner = unit(-(a + b)) * (w / 2 - 0.02)                      # hand rail on the side of the void
        rail.append((foot + inner + UP * (y + 0.92), b - d * w / 2 + inner + UP * (y + up + 0.92)))
        y += up
    m.cube(corners[turns % 4] + UP * (y - 0.05), (w, 0.08, w), V.OAK, V.UMBER, bevel=0.01, grain=0, solid=True)
    for a, b in rail:
        m.beam(a, b, 0.07, 0.06, V.HONEY, jitter=0)
        m.beam(a - UP * 0.45, b - UP * 0.45, 0.04, 0.05, V.UMBER, jitter=0)
    for x in (-1, 1):
        for z in (-1, 1):
            m.beam((x * 0.72, H, z * 0.72), (x * 0.72, y2 - 0.16 if (x, z) != (-1, -1) else y2 + 0.9, z * 0.72), 0.13, 0.13, V.UMBER)
    m.tube([(0, H + 3.0, 0), (0, y2 - 0.2, 0)], 0.010, V.IRON, sides=4)
    for yy in (H + 3.0, H + 7.0, H + 11.0):
        m.part("lanterne@dedans", (0, yy, 0), s=1.3)
        m.lamp((0, yy - 0.4, 0), 1.6)
    m.note("marks", kind="vue_beffroi", p=vec(2.40, y2 + 0.02, 1.7), yaw=0.0)
    m.finish(out, "beffroi", 40, False)


def _arc(prof):
    """Heights and shares of the length of a roof profile, for np.interp."""
    q = np.array(prof)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    return q[:, 1], run / run[-1]


def owl_vane(m, c):
    """Weather vane: an owl taking off, cut in copper."""
    g = Polygon([(-0.75, 0.25), (-0.42, 0.55), (-0.18, 0.42), (-0.13, 0.62), (-0.04, 0.52), (0.04, 0.52), (0.13, 0.62), (0.18, 0.42), (0.42, 0.55), (0.75, 0.25), (0.52, 0.26), (0.46, 0.10), (0.33, 0.16), (0.24, 0.0), (0.12, 0.05),
                 (0.09, -0.16), (0.0, -0.26), (-0.09, -0.16), (-0.12, 0.05), (-0.24, 0.0), (-0.33, 0.16), (-0.46, 0.10), (-0.52, 0.26)])
    eyes = shapely.union_all([shapely.Point(x, 0.40).buffer(0.035, 4) for x in (-0.065, 0.065)])
    m.wall(g.difference(eyes), c + Z * 0.012, X, UP, 0.024, (V.METAL, V.COPPER), (V.METAL, V.COPPER), solid=False, inner="wall", grid=9)


def aiguille(kind):
    def make(out):
        """Hand of the great clock, pointing up from the origin, face towards +z."""
        m = Town(210)
        l, w = (1.18, 0.055) if kind == "m" else (0.78, 0.085)
        g = Polygon([(-w * 0.6, -0.22), (w * 0.6, -0.22), (w * 0.5, l * 0.55), (w * 1.7, l * 0.68), (w * 0.5, l * 0.80), (0, l), (-w * 0.5, l * 0.80), (-w * 1.7, l * 0.68), (-w * 0.5, l * 0.55)])
        z = 0.03 if kind == "m" else 0.0
        m.wall(g, (0, 0, z + 0.012), X, UP, 0.018, (V.METAL, V.INK), (V.METAL, V.INK), solid=False, inner="wall", grid=9)
        if kind == "m":
            m.turned((0, 0, 0), [(0.10, 0), (0.10, 0.05), (0.06, 0.07), (0.001, 0.08)], V.BRASS, V.METAL, 16, axis=Z)
        m.finish(out, "aiguille_" + kind, 8, False)
    return make


# ---------------------------------------------------------------- mill wheel

def roue(out):
    """Undershot wheel, 5.4 m across; axle along z, centre at the origin."""
    m = Town(206)
    R, w, n = 2.72, 1.15, 16
    m.turned((0, 0, -0.95), [(0.001, 0), (0.17, 0.0), (0.19, 0.05), (0.19, 1.75), (0.17, 1.9), (0.06, 1.92), (0.001, 1.94)], V.UMBER, V.OAK, 14, axis=Z)
    for z in (-w / 2, w / 2):
        for r in (R - 0.20, 1.45):
            for i in range(n * 2):
                a, b = i * TAU / (2 * n), (i + 1) * TAU / (2 * n)
                P = [(math.cos(t) * q, math.sin(t) * q, z + e) for t in (a, b) for q in (r - 0.13, r + 0.13) for e in (-0.05, 0.05)]
                m.hexa(P, V.OAK, V.UMBER, 0.010, uv0=(m.rng.random(), i * r * 0.2))
        for i in range(8):
            a = i * TAU / 8 + 0.1
            u = vec(math.cos(a), math.sin(a), 0)
            m.beam(u * 0.15 + Z * z, u * (R - 0.1) + Z * z, 0.17, 0.10, V.UMBER, up=Z)
        m.turned((0, 0, z - 0.09), [(0.32, 0), (0.34, 0.03), (0.34, 0.15), (0.32, 0.18)], V.IRON, V.METAL, 14, axis=Z)
    for i in range(n):
        a = i * TAU / n
        u, t = vec(math.cos(a), math.sin(a), 0), vec(-math.sin(a), math.cos(a), 0)
        m.cube(u * (R - 0.14), (0.62, 0.035, w + 0.06), V.OAK, V.SILVER if i % 3 else V.UMBER, x=unit(u + t * 0.28), y=unit(np.cross(Z, unit(u + t * 0.28))), bevel=0.008, grain=2)
        m.cube(u * (R - 0.42) + t * 0.16, (0.34, 0.03, w), V.OAK, V.UMBER, x=t, y=u, bevel=0.006, grain=2)
        m.beam(u * 1.45 - Z * w / 2, u * 1.45 + Z * w / 2, 0.10, 0.10, V.UMBER)
    m.finish(out, "roue", 40, False)


# ---------------------------------------------------------------- square

def tableau(out):
    """The great hunting board: a roofed wall of notices on the square, trophies, a bench, a lantern."""
    m = Town(207)
    w = 4.6
    for x in (-w / 2, 0, w / 2):
        m.beam((x, -0.4, 0), (x, 3.05, 0), 0.24, 0.24, V.UMBER, solid=True)
        m.stone((x, 0.06, 0), (0.46, 0.30, 0.46))
    for y in (0.72, 2.62):
        m.beam((-w / 2 - 0.3, y, 0), (w / 2 + 0.3, y, 0), 0.20, 0.20, V.UMBER)
    for s in (-1, 1):
        x = s * w / 4
        for k in range(8):
            m.cube((x, 0.92 + k * 0.215, 0), (w / 2 - 0.25, 0.205, 0.07), V.PLANK, V.UMBER, bevel=0.008, grain=0)
        m.beam((s * w / 2, 2.2, 0), (s * (w / 2 + 0.55), 2.95, 0), 0.12, 0.12, V.UMBER)
    m.collide_box(vec(0, 1.7, 0), X, UP, Z, vec(w / 2, 1.0, 0.08))
    r = m.rng
    # Notices: beasts, maps, letters, one over the other, corners lifted.
    cells = [(2, 6, 2, 2), (0, 0, 4, 4), (2, 6, 2, 2), (4, 4, 2, 1), (0, 4, 2, 2), (2, 6, 2, 2), (2, 4, 2, 2), (6, 5, 2, 1), (4, 6, 2, 1), (2, 6, 2, 2), (0, 6, 2, 2), (6, 7, 2, 1)]
    spots = [(-1.85, 2.1, 0.62), (-1.05, 1.95, 0.95), (-0.42, 2.25, 0.42), (-1.8, 1.32, 0.5), (-1.12, 1.18, 0.46), (-0.5, 1.45, 0.62), (0.55, 2.15, 0.6), (1.25, 2.3, 0.5), (1.9, 2.15, 0.5), (0.6, 1.35, 0.62), (1.3, 1.6, 0.55), (1.9, 1.3, 0.5)]
    for side in (1, -1):
        for k, (x, y, s) in enumerate(spots):
            c = cells[(k + (side < 0) * 5) % len(cells)]
            h = s * c[3] / c[2]
            a = r.uniform(-0.06, 0.06)
            n = 5
            u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n), indexing="ij")
            lift = 0.05 * np.clip(u + (1 - v) - 1.35, 0, 1) * (k % 3 > 0) + 0.004 * k / 12
            P = np.stack([side * (x + (u - 0.5) * s * math.cos(a) - (0.5 - v) * h * math.sin(a)), y + (u - 0.5) * s * math.sin(a) + (0.5 - v) * h * math.cos(a), side * (0.042 + lift)], -1)
            e = 0.004
            uv = np.stack([(c[0] + u * c[2]) / 8 * (1 - 2 * e) + e, -((c[1] + v * c[3]) / 8 * (1 - 2 * e) + e)], -1)
            m.sheet(P, V.PAPER, V.RAW, np.clip(u + (1 - v) - 1.2, 0, 1) * 0.5, uv)
            m.turned((side * x, y + h / 2 - 0.03, side * 0.045), [(0.012, 0), (0.014, 0.008), (0.001, 0.014)], V.BRASS, V.METAL, 6, axis=(0, 0, side))
    for s in (-1, 1):
        m.slope((0, 3.05, 0), X, w + 1.5, (0, 0, s), [(1.0, -0.12), (0.7, 0.10), (0, 0.85)], (V.MADDER, V.RUST, V.HONEY), pattern="chevron")
        with m.at((s * w / 2 + s * 0.02, 0, 0), s * math.pi / 2):
            m.wall(Polygon([(-0.65, 3.05), (0.65, 3.05), (0, 3.80)]), (0, 0, 0), X, UP, 0.08, (V.PLANK, V.UMBER), solid=False)
    for i in range(16):
        m.half_tile(vec(-w / 2 - 0.6 + i * 0.385, 3.96, 0), X, V.MADDER)
    for x in (-w / 2 - 0.65, w / 2 + 0.65):
        m.spike((x, 3.98, 0), 0.6)
    m.prop("crane", (0, 2.95, 0.22), 0, 1.0)
    for x in (-1.15, 1.15):
        m.part("lanterne", (x, 2.98, 0.72))
        m.beam((x, 3.02, 0), (x, 3.02, 0.80), 0.09, 0.10, V.UMBER)
        m.lamp((x, 2.6, 0.72), 1.3)
    bench(m, 2.6, (0, 0, -0.85), math.pi, V.UMBER, "wall")
    m.note("marks", kind="board", p=vec(0, 0, 1.75), yaw=math.pi)
    m.finish(out, "tableau", 48)


def etal(kind):
    def make(out):
        """Market stall, 2.8 m: oak trestle, striped awning, goods. Customers stand at +z."""
        m = Town(220 + ord(kind))
        w, tint = 2.8, {"a": V.FIR, "b": V.MADDER, "c": V.AZURE, "d": V.HONEY}[kind]
        for sx in (-1, 1):
            m.beam((sx * w / 2, -0.1, 0.55), (sx * w / 2, 2.30, 0.55), 0.08, 0.08, V.UMBER)
            m.beam((sx * w / 2, -0.1, -0.75), (sx * w / 2, 2.85, -0.75), 0.08, 0.08, V.UMBER)
            m.beam((sx * w / 2, 2.85, -0.80), (sx * w / 2, 2.28, 0.60), 0.06, 0.07, V.UMBER)
        m.beam((-w / 2, 2.83, -0.75), (w / 2, 2.83, -0.75), 0.07, 0.08, V.UMBER)
        canopy(m, w + 0.4, 2.90, 1.85, tint, 0.75, z=-0.80)
        # Sloping display, then the counter.
        for k in range(5):
            m.cube((0, 0.80 + k * 0.055, 0.45 - k * 0.19), (w - 0.1, 0.03, 0.185), V.OAK, V.UMBER, bevel=0.007, grain=0)
        for sx in (-1, 1):
            m.beam((sx * (w / 2 - 0.15), 0, 0.42), (sx * (w / 2 - 0.15), 0.8, 0.42), 0.08, 0.08, V.UMBER)
            m.beam((sx * (w / 2 - 0.15), 0, -0.35), (sx * (w / 2 - 0.15), 1.0, -0.35), 0.08, 0.08, V.UMBER)
        n = 15
        P = np.array([[(x, 0.79 - 0.52 * v, 0.555 + 0.02 * math.sin(x * 11) * v) for v in np.linspace(0, 1, 4)] for x in np.linspace(-w / 2 + 0.06, w / 2 - 0.06, n)])
        m.sheet(P, V.LINEN, tint, np.linspace(0, 0.4, 4)[None, :] * np.ones((n, 1)))
        m.collide_box(vec(0, 0.5, 0.05), X, UP, Z, vec(w / 2 - 0.05, 0.5, 0.52))
        r = m.rng
        tray = lambda i, k: vec(-w / 2 + 0.36 + i * 0.52, 0.83 + k * 0.055, 0.45 - k * 0.19)
        for i in range(5):
            for k in (0, 2):
                c = tray(i, k) + UP * 0.02
                for s in (-1, 1):
                    m.cube(c + X * s * 0.235 + UP * 0.05, (0.015, 0.11, 0.32), V.OAK, V.HONEY, bevel=0.003, grain=2)
                    m.cube(c + Z * s * 0.155 + UP * 0.05, (0.46, 0.11, 0.015), V.OAK, V.HONEY, bevel=0.003, grain=0)
                item = (i * 2 + k + ord(kind)) % 5
                if kind == "a":           # fruit and roots
                    hue = (V.MADDER, V.SAFFRON, V.LEAFY, V.PLUM, V.ORANGE)[item]
                    from village_parts import fruit
                    for q in range(19):
                        fruit(m, c + vec(-0.17 + (q % 6) * 0.068 + r.uniform(-0.01, 0.01), 0.05 + 0.045 * (q > 11), -0.10 + (q // 6 % 3) * 0.085 + r.uniform(-0.01, 0.01)), r.uniform(0.034, 0.042), hue, 0.9 if item < 3 else 1.2)
                elif kind == "b":         # cloth and wool
                    for q in range(4):
                        m.cube(c + vec(0, 0.045 + q * 0.055, 0), (0.42, 0.052, 0.27), (V.FELT, V.TWEED, V.LINEN, V.FELT)[q], (V.MADDER, V.RAW, V.CREAM, V.PETROL, V.PLUM, V.SAFFRON)[(item + q) % 6], bevel=0.02, grain=0)
                elif kind == "c":         # fish, shells
                    for q in range(5):
                        p = c + vec(-0.16 + q * 0.08, 0.06, r.uniform(-0.02, 0.02))
                        m.hexa([p + vec(x * a, y, z) for x in (-1, 1) for y in (-0.018, 0.018) for z, a in ((-0.11, 0.008), (0.07, 0.030))], V.METAL, V.SILVER if q % 2 else V.ASHBLUE, 0.008)
                        m.hexa([p + vec(x * a, y, z) for x in (-1, 1) for y in (-0.016, 0.016) for z, a in ((0.07, 0.030), (0.125, 0.012))], V.METAL, V.SILVER, 0.008)
                        m.hexa([p + vec(x * a, y, z) for x in (-1, 1) for y in (-0.005, 0.005) for z, a in ((-0.16, 0.034), (-0.11, 0.008))], V.METAL, V.PETROL, 0.002)
                else:                     # bread, cheese, honey
                    for q in range(6):
                        p = c + vec(-0.15 + (q % 3) * 0.15, 0.05, -0.07 + (q // 3) * 0.14)
                        if item % 2:
                            m.turned(p - UP * 0.03, [(0.055, 0), (0.06, 0.02), (0.06, 0.10), (0.05, 0.11), (0.052, 0.13), (0.001, 0.135)], V.SAFFRON if q % 2 else V.ORANGE, V.METAL, 9)
                        else:
                            m.turned(p - UP * 0.04, [(0.001, 0), (0.075, 0.01), (0.085, 0.035), (0.06, 0.075), (0.001, 0.085)], V.HONEY, V.LIME, 10)
        m.part("lanterne", (w / 2 - 0.35, 2.42, 0.25), 0, s=0.85)
        m.lamp((w / 2 - 0.35, 2.0, 0.25), 0.9)
        for x, k in ((-w / 2 - 0.45, "caisse_a"), (w / 2 + 0.5, "panier")):
            m.prop(k, (x, 0, 0.1), x, 0.9)
        m.finish(out, "etal_" + kind, 40)
    return make


def ratelier(out):
    """The rack of the six classes: an oak trestle under a little tiled roof, one cradle per weapon."""
    m = Town(221)
    w, n = 3.1, 6
    for s in (-1, 1):
        m.beam((s * w / 2, -0.1, -0.12), (s * w / 2, 2.35, -0.12), 0.14, 0.14, V.UMBER, solid=True)
        m.beam((s * w / 2, 0.06, -0.20), (s * w / 2, 0.06, 0.55), 0.14, 0.14, V.UMBER)
        m.beam((s * w / 2, 0.12, 0.46), (s * w / 2, 0.80, -0.08), 0.09, 0.09, V.UMBER)
        m.beam((s * (w / 2 - 0.03), 1.75, -0.10), (s * (w / 2 - 0.45), 2.25, -0.10), 0.08, 0.08, V.UMBER)
    m.cube((0, 0.16, 0.18), (w - 0.1, 0.07, 0.46), V.OAK, V.HONEY, bevel=0.015, grain=0)
    m.beam((-w / 2, 1.02, -0.10), (w / 2, 1.02, -0.10), 0.10, 0.14, V.UMBER)
    for k in range(5):
        m.cube((0, 0.42 + k * 0.32, -0.20), (w, 0.31, 0.035), V.PLANK, V.UMBER, bevel=0.008, grain=0)
    m.collide_box(vec(0, 0.6, 0.12), X, UP, Z, vec(w / 2, 0.62, 0.34))
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.48
        m.cube((x, 1.06, 0.02), (0.30, 0.06, 0.20), V.LEATHER, V.MADDER if i % 2 else V.PETROL, bevel=0.02)
        for s in (-1, 1):
            m.turned((x + s * 0.13, 1.06, 0.0), [(0.013, 0), (0.013, 0.13), (0.020, 0.15), (0.001, 0.165)], V.BRASS, V.METAL, 8, axis=unit(vec(0, 0.25, 1)))
        # Owner's plate: a coloured enamel shield.
        m.turned((x, 1.62, -0.180), [(0.075, 0), (0.078, 0.008), (0.062, 0.016), (0.001, 0.020)], (V.SAFFRON, V.AZURE, V.CHALK, V.FIR, V.ORANGE, V.ASHBLUE)[i], V.METAL, 18, axis=Z)
        m.turned((x, 1.62, -0.182), [(0.090, 0), (0.090, 0.010), (0.078, 0.014)], V.BRASS, V.METAL, 18, axis=Z)
        m.note("marks", kind="arme", p=vec(x, 0.20, 0.16), yaw=0.0, i=i)
    m.beam((-w / 2 - 0.2, 2.30, -0.12), (w / 2 + 0.2, 2.30, -0.12), 0.13, 0.13, V.UMBER)
    for s, prof in ((1, [(0.78, -0.10), (0.55, 0.05), (0, 0.50)]), (-1, [(0.42, 0.12), (0.30, 0.20), (0, 0.50)])):
        m.slope((0, 2.36, -0.08), X, w + 0.7, (0, 0, s), prof, (V.PETROL, V.NIGHT, V.CREAM), pattern="ecailles", thick=0.04)
    for i in range(10):
        m.half_tile(vec(-w / 2 - 0.2 + i * 0.39, 2.90, -0.08), X, V.PETROL, 0.10)
    m.part("lanterne", (0, 2.42, 0.45), 0, s=0.9); m.lamp((0, 2.05, 0.45), 1.3)
    m.note("marks", kind="rack", p=vec(0, 0, 1.55), yaw=math.pi)
    m.finish(out, "ratelier", 48)


def puits(out):
    """The fountain of the owl: an eight-sided basin around a column, four spouts, a copper owl on top."""
    m = Town(208)
    R = 1.75
    q = [vec(math.sin(a) * R, 0, math.cos(a) * R) for a in (np.arange(9) + 0.5) * TAU / 8]
    for a, b in zip(q[:-1], q[1:]):
        c, x = (a + b) / 2, unit(b - a)
        l = np.linalg.norm(b - a)
        n = unit(c)
        for k in range(2):
            m.stone(c * (1 - 0.02 * k) + UP * (0.14 + k * 0.30), (l * (1.0 - 0.02 * k), 0.29, 0.26), x=x)
        m.stone(c * 0.98 + UP * 0.64, (l * 1.05, 0.12, 0.40), x=x, bevel=0.035)
        m.collide_box(c + UP * 0.35, x, UP, np.cross(x, UP), vec(l / 2 + 0.05, 0.36, 0.18))
        m.stone(c * 1.22 - UP * 0.02, (l * 1.28, 0.10, 0.50), x=x)
    m.disc((0, 0.50, 0), R - 0.10, UP, 0, 0, 8, surf="pool") if "pool" in m.parts else m.note("marks", kind="bassin", p=vec(0, 0.52, 0), s=R - 0.12)
    m.turned((0, 0, 0), [(0.42, 0), (0.42, 0.35), (0.30, 0.45), (0.24, 1.0), (0.21, 1.55), (0.33, 1.66), (0.38, 1.74), (0.36, 1.82), (0.20, 1.88)], V.SILVER, V.LIME, 18)
    m.collide_box(vec(0, 0.9, 0), X, UP, Z, vec(0.3, 0.95, 0.3))
    for k in range(4):
        a = k * TAU / 4 + 0.4
        u = vec(math.sin(a), 0, math.cos(a))
        m.tube([u * 0.22 + UP * 1.28, u * 0.42 + UP * 1.34, u * 0.52 + UP * 1.26], 0.028, V.COPPER, sides=7)
        m.note("marks", kind="jet", p=u * 0.53 + UP * 1.24, out=u)
    # The owl.
    m.turned((0, 1.86, 0), [(0.16, 0), (0.21, 0.10), (0.225, 0.28), (0.19, 0.45), (0.17, 0.50), (0.215, 0.62), (0.205, 0.74), (0.12, 0.84), (0.001, 0.86)], V.VERDIGRIS, V.METAL, 16)
    for s in (-1, 1):
        m.turned((s * 0.085, 2.50, 0.155), [(0.085, 0), (0.085, 0.03), (0.06, 0.045), (0.045, 0.035), (0.001, 0.05)], V.BRASS, V.METAL, 12, axis=Z)
        m.hexa([(s * (0.09 + 0.05 * k), 2.64 + 0.18 * k + 0.02 * j, 0.03 + 0.06 * z) for k in (0, 1) for j in (0, 1) for z in (0, 1)], V.METAL, V.VERDIGRIS, 0.008)
        m.hexa([(s * (0.19 + 0.05 * j), y, z * k) for j in (0, 1) for y, k in ((1.95, 0.06), (2.30, 0.17)) for z in (-1, 1)], V.METAL, V.VERDIGRIS, 0.012)
    m.hexa([(x * k, y, z) for x in (-1, 1) for y, z0, k in ((2.41, 0.20, 0.008), (2.50, 0.20, 0.03)) for z in (z0 - 0.03, z0 + 0.05 * (y < 2.45) + 0.03)], V.METAL, V.BRASS, 0.004)
    m.finish(out, "puits", 48)


def arche(out):
    """North-west gate over the road: two stone piers, a station arch of iron, the enamel plate of the village."""
    m = Town(209)
    w = 7.2
    for s in (-1, 1):
        x = s * (w / 2 + 0.55)
        for k in range(9):
            m.stone((x, 0.2 + k * 0.40, 0), (1.10 - 0.02 * (k % 2), 0.39, 1.10 - 0.02 * ((k + 1) % 2)), jitter=0.012)
        m.stone((x, 3.88, 0), (1.36, 0.22, 1.36), bevel=0.04)
        m.collide_box(vec(x, 1.9, 0), X, UP, Z, vec(0.55, 2.1, 0.55))
        for q, z in ((-1, 1), (1, 1), (1, -1), (-1, -1)):
            pass
        m.cone((x, 0, 0), [(0.98, 3.95), (0.72, 4.12), (0.34, 4.85), (0.0, 5.7)], (V.PETROL, V.NIGHT), 0, "spirale")
        m.spike((x, 5.65, 0), 0.6)
        m.lantern((x - s * 0.20, 2.95, 0.56), 0, 0.5, 1.2)
        m.lantern((x + s * 0.20, 2.95, -0.56), math.pi, 0.5, 1.0)
        m.note("anchors", p=vec(x, 5.6, 0))
    c, r, a = V.arch_of(w, 0.5)
    y = 3.9
    P = lambda t, q: vec(q * math.sin(t), y - c + q * math.cos(t), 0)
    n = 18
    for z in (-0.32, 0.32):
        for i in range(n):
            t0, t1 = -a + 2 * a * i / n, -a + 2 * a * (i + 1) / n
            for q in (r, r + 0.55):
                m.beam(P(t0, q) + Z * z, P(t1, q) + Z * z, 0.08, 0.08, V.IRON, V.METAL, jitter=0)
            m.beam(P(t0, r if i % 2 else r + 0.55) + Z * z, P(t1, r + 0.55 if i % 2 else r) + Z * z, 0.045, 0.03, V.VERDIGRIS, V.METAL, up=Z, jitter=0)
            if i % 3 == 0:
                m.beam(P(t0, r) - Z * 0.32, P(t0, r) + Z * 0.32, 0.05, 0.05, V.IRON, V.METAL, jitter=0)
    h = y + 0.5 * w / 2 - 0.62
    for s in (-1, 1):
        m.card((0, h, s * 0.40), 3.6, 0.90, (0, 0, s), (0, 7, 4, 1))
    m.cube((0, h, 0), (3.72, 1.0, 0.74), V.METAL, V.IRON, bevel=0.02)
    for x in (-1.5, 1.5):
        m.beam((x, h + 0.4, 0), (x, h + 0.95, 0), 0.05, 0.05, V.IRON, V.METAL)
    for i in range(7):
        t = -a * 0.8 + 1.6 * a * i / 6
        if abs(i - 3) > 1:
            m.part("lampion", P(t, r) - UP * 0.05, 0, s=1.3)
    m.lamp((0, h - 0.9, 0), 1.6)
    for s in (-1, 1):
        for x in (-1, 1):
            m.part("rosier", (s * (w / 2 + 0.55) + x * 0.2, 0, 0.57), 0, 0, 1.5) if x > 0 else m.part("rosier", (s * (w / 2 + 0.55), 0, -0.57), math.pi, 0, 1.4)
    m.finish(out, "arche", 40)


# ---------------------------------------------------------------- orangery, tea house, wash-house, tram

def orangerie(out):
    """The orangery: ribs of green iron under an old station roof of glass, the city's stained glass in its gable, citrus trees."""
    m = Town(211)
    w, L, h = 8.6, 15.0, 2.7
    R = w / 2
    rib = lambda t, r=R: vec(math.sin(t) * r, h + math.cos(t) * r * 0.92, 0)
    n = 9
    # Low wall, ribs, purlins, panes.
    for s in (-1, 1):
        m.course((s * R, 0.30, -L / 2), (s * R, 0.30, L / 2), 0.62, 0.36, solid=True)
        m.course((s * R, 0.66, -L / 2), (s * R, 0.66, L / 2), 0.12, 0.48)
    z_ = np.linspace(-L / 2, L / 2, n)
    t_ = np.linspace(-math.pi / 2, math.pi / 2, 13)
    for i, z in enumerate(z_):
        for s in (-1, 1):
            m.beam((s * R, 0.7, z), (s * R, h, z), 0.12, 0.14, V.FIR, V.METAL, bevel=0.012, jitter=0)
            m.turned((s * R, h - 0.12, z), [(0.09, 0), (0.12, 0.05), (0.09, 0.12)], V.BRASS, V.METAL, 8)
            t = np.linspace(0, 1, 10)
            m.tube(np.stack([s * (R - 0.1 - 0.75 * t), h - 0.7 + 1.05 * np.sin(t * math.pi / 2), 0 * t + z], 1), 0.018, V.FIR)
        for a, b in zip(t_[:-1], t_[1:]):
            m.beam(rib(a) + Z * z, rib(b) + Z * z, 0.10, 0.13, V.FIR, V.METAL, bevel=0.01, jitter=0)
    for a in t_[1:-1]:
        m.beam(rib(a) - Z * L / 2, rib(a) + Z * L / 2, 0.045, 0.06, V.FIR, V.METAL, bevel=0.006, jitter=0)
    for i in range(n - 1):
        for a, b in zip(t_[:-1], t_[1:]):
            if (i * 7 + int(a * 9)) % 23 == 0:
                continue                       # a missing pane, patched with linen
            p = [rib(a) + Z * z_[i], rib(b) + Z * z_[i], rib(b) + Z * z_[i + 1], rib(a) + Z * z_[i + 1]]
            m.quad(p[::-1], "glass")
        for s in (-1, 1):
            m.quad([(s * R, 0.72, z_[i]), (s * R, 0.72, z_[i + 1]), (s * R, h, z_[i + 1]), (s * R, h, z_[i])], "glass")
            m.beam((s * R, 1.7, z_[i]), (s * R, 1.7, z_[i + 1]), 0.05, 0.05, V.FIR, V.METAL, jitter=0)
            m.beam((s * R, h, z_[i]), (s * R, h, z_[i + 1]), 0.12, 0.12, V.FIR, V.METAL, jitter=0)
    for i in range(n - 1):
        for a, b in zip(t_[:-1:2], t_[2::2]):
            m.collide([[rib(a) + Z * z_[i], rib(b) + Z * z_[i], rib(b) + Z * z_[i + 1]], [rib(a) + Z * z_[i], rib(b) + Z * z_[i + 1], rib(a) + Z * z_[i + 1]]])
    for s in (-1, 1):
        m.collide_box(vec(s * R, 1.7, 0), X, UP, Z, vec(0.06, 1.1, L / 2))
    # Two gables: door in front, rosette above.
    for s in (1, -1):
        with m.at((0, 0, s * L / 2), 0 if s > 0 else math.pi):
            for x in (-R, -2.2, -1.05, 1.05, 2.2, R):
                top = h + math.sqrt(max(0.0, 1 - (x / R) ** 2)) * R * 0.92
                m.beam((x, 0, 0), (x, min(top, h + 0.1) if abs(x) < 1.5 else top, 0), 0.13, 0.14, V.FIR, V.METAL, jitter=0)
            m.beam((-R, h, 0), (R, h, 0), 0.14, 0.14, V.FIR, V.METAL, jitter=0)
            for a, b in ((-R, -1.05), (1.05, R)):
                m.course((a, 0.30, 0), (b, 0.30, 0), 0.62, 0.36)
                m.quad([(a, 0.62, 0), (b, 0.62, 0), (b, h, 0), (a, h, 0)], "glass")
                m.collide_box(vec((a + b) / 2, h / 2, 0), X, UP, Z, vec((b - a) / 2, h / 2, 0.06))
            if s < 0:
                m.quad([(-1.05, 0.1, 0), (1.05, 0.1, 0), (1.05, h, 0), (-1.05, h, 0)], "glass")
                m.collide_box(vec(0, h / 2, 0), X, UP, Z, vec(1.05, h / 2, 0.06))
            else:
                for e in (-1, 1):
                    m.door((e * 0.52, 0.02, 0), 1.02, h - 0.12, 0, V.FIR, 0 if e < 0 else math.pi, 1.75 * -e, True)
            c = vec(0, h + 1.95, 0.02)
            half = [vec(math.sin(t) * R * 0.98, h + math.cos(t) * R * 0.90, -0.01) for t in np.linspace(math.pi / 2, -math.pi / 2, 21)]
            m.add([vec(0, h, -0.01), *half], Z, [[p[0], p[1]] for p in [vec(0, h, 0), *half]], 0, [[0, i + 1, i + 2] for i in range(20)], 0.5, 0, tan=X, surf="glass")
            m.disc(c, 1.45, Z, 0, uv_at=(0.25, -0.5, 0.2425, 0.485), surf="stain", sides=32)
            m.turned(c - Z * 0.05, [(1.42, 0), (1.42, 0.12), (1.56, 0.12), (1.56, 0)], V.FIR, V.METAL, 32, axis=Z)
            for k in range(12):
                a = k * TAU / 12
                u = vec(math.cos(a), math.sin(a), 0)
                e = 1.56
                while h + math.sqrt(max(0, 1 - (u[0] * e / R) ** 2)) * R * 0.92 > c[1] + u[1] * e > h and e < 5:
                    e += 0.05
                if e > 1.7:
                    m.beam(c + u * 1.5, c + u * e, 0.05, 0.06, V.FIR, V.METAL, up=Z, jitter=0)
            m.collide_box(vec(0, h + R * 0.45, 0), X, UP, Z, vec(R * 0.75, R * 0.45, 0.05))
    # Floor, beds, trees in tubs, a stove, a table set for whoever comes.
    m.rect_floor(-R, R, -L / 2 - 0.4, L / 2 + 0.6, 0.02, 0.5, (V.FAN, V.CREAM), None, side=(V.STONE, V.RAW), surf="wood")
    m.rect_floor(-1.6, 1.6, L / 2 + 0.5, L / 2 + 1.7, -0.06, 0.4, (V.STONE, V.RAW), None, side=(V.STONE, V.RAW))
    for s in (-1, 1):
        x = s * (R - 0.95)
        with m.into("wood"):
            for q in (x - 0.55, x + 0.55):
                m.cube((q, 0.24, -0.6), (0.10, 0.48, L - 2.6), V.BRICK, V.RAW, bevel=0.01)
            m.cube((x, 0.40, -0.6), (1.05, 0.10, L - 2.7), V.LEATHER, V.UMBER, bevel=0.03)
        m.collide_box(vec(x, 0.24, -0.6), X, UP, Z, vec(0.6, 0.25, L / 2 - 1.3))
        for k in range(6):
            m.part(("rang_d", "rang_b")[k % 2], (x, 0.36, -L / 2 + 1.9 + k * 2.0), math.pi / 2)
        for k in range(4):
            m.part("pot_c", (x, 0.44, -L / 2 + 2.6 + k * 3.3), k * 1.3, 0, 1.55)
    for z in (-4.6, 3.4):
        m.part("lanterne@dedans", (0, h + R * 0.92 - 0.7, z), 0, s=1.3)
        m.tube([(0, h + R * 0.92, z), (0, h + R * 0.92 - 0.7, z)], 0.01, V.IRON, sides=4)
        m.lamp((0, h + R * 0.6, z), 2.2, True)
        m.lamp((0, h, z), 1.6)
    m.prop("poele", (0, 0.02, -L / 2 + 0.9), 0, 1.0, 0.9, inside=True)
    m.prop("salon_jardin", (0.2, 0.02, -1.2), 1.3, 1, 0.8, inside=True)
    m.prop("the", (0.2, 0.74, -1.2), 0.3, 0.45, inside=True)
    m.prop("berceuse", (-1.3, 0.02, -4.9), 0.5, 1, 0.8, inside=True)
    m.prop("arrosoir", (1.5, 0.02, 2.2), 0.6, inside=True)
    m.note("marks", kind="orangerie", p=vec(0, 0.02, 2.0), yaw=0.0)
    m.note("anchors", p=vec(0, h + R * 0.95, 0))
    m.part("enseigne_11", (R + 0.15, 2.6, L / 2 + 0.45), 0)
    m.beam((R + 0.15, 0, L / 2 + 0.45), (R + 0.15, 2.9, L / 2 + 0.45), 0.10, 0.10, V.UMBER)
    m.finish(out, "orangerie", 32)


def the(out):
    """Tea house on piles: a six-sided floor under one wide roof, low tables, the bend of the canal below."""
    m = Town(212)
    R, y = 3.5, 0.16
    q = [vec(math.sin(a) * R, 0, math.cos(a) * R) for a in np.arange(7) * TAU / 6 + TAU / 12]
    floor = Polygon([(p[0], -p[2]) for p in q[:-1]])
    m.slab(floor.buffer(0.7, join_style=2), y, 0.16, (V.PLANK, V.HONEY), (V.PLANK, V.UMBER), side=(V.OAK, V.UMBER), surf="wall")
    for i, (a, b) in enumerate(zip(q[:-1], q[1:])):
        out_ = unit(a + b)
        m.beam(a + UP * (y - 0.5), a + UP * 3.1, 0.18, 0.18, V.MADDER, V.PAINT, solid=True)
        m.log(vec(a[0], -4.4, a[2]), vec(a[0], y - 0.1, a[2]), 0.15, V.OAK, V.UMBER, 8, 0, False, 0.95)
        m.beam(a + UP * (y - 0.27), b + UP * (y - 0.27), 0.18, 0.24, V.UMBER)
        m.beam(a + UP * 3.0, b + UP * 3.0, 0.18, 0.20, V.MADDER, V.PAINT)
        m.beam(a + UP * 2.62, b + UP * 2.62, 0.07, 0.09, V.MADDER, V.PAINT)
        for t in np.linspace(0, 1, 8)[1:-1]:
            p = a + (b - a) * t
            m.beam(p + UP * 2.62, p + UP * 2.92, 0.045, 0.05, V.MADDER, V.PAINT)
        if i not in (2, 3):                    # open towards the quay
            m.railing(a + UP * y, b + UP * y, "croix", V.MADDER, 0.72, posts=False)
            c = (a + b) / 2 * 0.90
            with m.at(c + UP * y, math.atan2(-out_[0], -out_[2])):
                bench(m, 2.7, (0, 0, 0), 0, V.HONEY, "wall")
                for x in (-0.9, 0.0, 0.9):
                    cushion(m, (x, 0.53, 0), (0.5, 0.13, 0.36), V.FELT, (V.MADDER, V.PETROL, V.SAFFRON)[int(x) + 1], surf="cloth")
        # Hanging lanterns of paper colours.
        m.part("lampion", (a + b) / 2 * 0.98 + UP * 2.95, 0, s=1.5)
    m.lamp((0, 2.6, 0), 2.4)
    prof = [(R + 1.35, 2.95), (R + 0.85, 3.08), (R * 0.72, 3.85), (R * 0.40, 4.85), (R * 0.16, 6.0), (0.0, 7.0)]
    m.cone((0, 0, 0), prof, (V.PETROL, V.VERDIGRIS), 0, "ecailles")
    m.spike((0, 6.9, 0), 0.9, V.COPPER, 0.14)
    m.note("anchors", p=vec(0, 6.9, 0))
    # Low table in the middle, cushions, a brazier.
    m.turned((0, y, 0), [(0.35, 0), (0.30, 0.04), (0.12, 0.10), (0.10, 0.34), (0.75, 0.40), (0.78, 0.45), (0.001, 0.46)], V.UMBER, V.OAK, 22, solid=True)
    m.prop("the", (0, y + 0.46, 0), 0.4, 0.8)
    for k in range(5):
        a = k * TAU / 5 + 0.3
        cushion(m, (math.sin(a) * 1.35, y + 0.09, math.cos(a) * 1.35), (0.55, 0.17, 0.55), V.FELT, (V.MADDER, V.SAFFRON, V.PETROL, V.PLUM, V.CELADON)[k], surf="cloth")
    m.part("enseigne_10", (-R - 0.2, 2.7, -R - 1.2), 0.6)
    m.beam((-R - 0.2, -0.3, -R - 1.2), (-R - 0.2, 3.0, -R - 1.2), 0.11, 0.11, V.UMBER)
    m.part("pot_b", (1.0, y, -R - 0.05)); m.part("pot_b", (-1.0, y, -R - 0.05))
    # Boards to the quay.
    m.rect_floor(-1.1, 1.1, -R - 2.6, -R + 0.3, y - 0.05, 0.12, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER), side=(V.OAK, V.UMBER), surf="wall")
    m.note("marks", kind="the", p=vec(0, y, -1.9), yaw=0.0)
    # Relic: a score, held down by a pebble.
    m.card((0.36, y + 0.466, -0.46), 0.26, 0.32, UP, (0, 6, 2, 2), V.PAPER, up=vec(0.3, 0, 1))
    m.turned((0.44, y + 0.465, -0.38), [(0.03, 0), (0.038, 0.012), (0.001, 0.026)], V.SILVER, V.LIME, 9)
    m.note("marks", kind="relique", p=vec(0.36, y + 0.48, -0.46), yaw=0.0, i=2)
    m.finish(out, "the", 48, False)


def lavoir(out):
    """Wash-house of the memories: a long basin under a low roof open to the sky in its middle, beating stones, lilies."""
    m = Town(213)
    w, d = 7.0, 5.4                          # along the quay, away from the water
    bx, bz = 2.1, 1.25
    for s in (-1, 1):
        m.course((-bx - 0.2, 0.16, s * (bz + 0.18)), (bx + 0.2, 0.16, s * (bz + 0.18)), 0.42, 0.40, solid=True)
        m.course((s * (bx + 0.18), 0.16, -bz), (s * (bx + 0.18), 0.16, bz), 0.42, 0.40, solid=True)
        for k in range(5):
            m.stone((-1.7 + k * 0.85, 0.40, s * (bz + 0.16)), (0.72, 0.08, 0.52), y=unit(vec(0, 1, s * -0.22)), bevel=0.03)
    m.note("marks", kind="bassin", p=vec(0, 0.24, 0), s=0.0, x=vec(1, 0, 0), size=[2 * bx, 2 * bz])
    m.rect_floor(-w / 2 - 0.3, w / 2 + 0.3, -d / 2 - 0.3, d / 2 + 0.3, 0.02, 0.6, (V.STONE, V.RAW), None, holes=((-bx, bx, -bz, bz),), side=(V.STONE, V.RAW), surf="wall")
    m.rect_floor(-bx, bx, -bz, bz, -0.28, 0.1, (V.COBBLE, V.CELADON), None)
    e = 0.34                                 # one step all around: the lane lies lower
    m.rect_floor(-w / 2 - 0.3 - e, w / 2 + 0.3 + e, -d / 2 - 0.3 - e, d / 2 + 0.3 + e, -0.22, 0.4, (V.STONE, V.RAW), None, holes=((-w / 2 - 0.25, w / 2 + 0.25, -d / 2 - 0.25, d / 2 + 0.25),), side=(V.STONE, V.RAW), surf="wall")
    for x in (-w / 2, -w / 6, w / 6, w / 2):
        for s in (-1, 1):
            m.beam((x, 0, s * d / 2), (x, 2.55, s * d / 2), 0.17, 0.17, V.UMBER, solid=True)
            m.stone((x, 0.08, s * d / 2), (0.36, 0.24, 0.36))
            for e in (-1, 1):
                if abs(x + e * 0.6) < w / 2:
                    m.beam((x + e * 0.05, 1.9, s * d / 2), (x + e * 0.62, 2.46, s * d / 2), 0.10, 0.10, V.UMBER)
        m.beam((x, 2.62, -d / 2), (x, 2.62, d / 2), 0.15, 0.17, V.UMBER)
    for s in (-1, 1):
        m.beam((-w / 2 - 0.3, 2.60, s * d / 2), (w / 2 + 0.3, 2.60, s * d / 2), 0.17, 0.20, V.UMBER)
        m.slope((0, 2.70, 0), X, w + 1.2, (0, 0, s), [(d / 2 + 0.65, -0.32), (d / 2 + 0.2, -0.05), (0.75, 1.25)], (V.RUST, V.CLAY, V.LEAFY), pattern="ecailles")
        m.beam((-w / 2 - 0.5, 3.86, s * 0.80), (w / 2 + 0.5, 3.86, s * 0.80), 0.14, 0.16, V.UMBER)
    for x in (-1.9, 1.9):
        m.part("lanterne", (x, 2.52, 0)); m.lamp((x, 2.1, 0), 1.2)
    m.part("nenuphar", (0.6, 0.25, 0.1), 0.4, 0, 0.62)
    for name, x, z, a in (("baquet", -2.9, 0.2, 0.3), ("corbeille", 2.85, -0.7, 0.8), ("seau", 2.9, 0.4, 0.2)):
        m.prop(name, (x, 0.02, z), a, 1.1)
    m.note("marks", kind="lavoir", p=vec(-2.75, 0.02, -1.6), yaw=0.0)
    m.finish(out, "lavoir", 48)


def tram(out):
    """Carcass of a city tram turned into the greenhouse of the herb garden. Nose towards the canal (+z)."""
    m = Town(214)
    L, w, y0, y1, y2 = 8.4, 2.45, 0.75, 1.72, 2.95
    n = 7
    zs = np.linspace(-L / 2, L / 2, n + 1)
    for s in (-1, 1):
        x = s * w / 2
        U = vec(0, 0, -s)
        for lo, hi, tint in ((y0 - 0.35, y0 + 0.10, V.PETROL), (y0 + 0.10, y1 - 0.06, V.CREAM), (y2 - 0.10, y2 + 0.22, V.PETROL)):
            m.wall(shapely.box(0, lo, L, hi), (x, 0, s * L / 2), U, UP, 0.06, (V.PAINT, tint), (V.PAINT, V.CREAM), solid=False, inner="wall")
        m.collide_box(vec(x, (y0 + y1) / 2 - 0.2, 0), X, UP, Z, vec(0.05, 0.75, L / 2))
        for z in (y0 + 0.10, y1 - 0.06):
            m.beam((x + s * 0.02, z, -L / 2), (x + s * 0.02, z, L / 2), 0.05, 0.06, V.BRASS, V.METAL, jitter=0)
        for i, z in enumerate(zs):
            m.beam((x, y1 - 0.1, z), (x, y2, z), 0.10, 0.09, V.PETROL, V.PAINT, jitter=0)
            if i < n and (i + (s > 0)) % 4 != 2:
                m.quad([(x, y1, zs[i] if s < 0 else zs[i + 1]), (x, y1, zs[i + 1] if s < 0 else zs[i]), (x, y2 - 0.08, zs[i + 1] if s < 0 else zs[i]), (x, y2 - 0.08, zs[i] if s < 0 else zs[i + 1])], "glass")
        m.card((x + s * 0.036, y0 + 0.42, 0), 2.4, 0.60 * 0.95, (s, 0, 0), (4, 7, 2, 1))
        for z in (-2.5, 2.5):
            m.turned((x - s * 0.10, 0.36, z), [(0.001, -0.06), (0.36, -0.06), (0.40, -0.04), (0.36, 0.05), (0.001, 0.06)], V.IRON, V.METAL, 18, axis=X)
            m.cube((x - s * 0.02, 0.44, z), (0.12, 0.22, 1.05), V.METAL, V.IRON, bevel=0.02)
    # Rounded ends with their three windows; roof: ribs and glass, vines through a broken pane.
    for s in (-1, 1):
        t = np.linspace(-1, 1, 7)
        C = [vec(a * w / 2, 0, s * (L / 2 + 0.55 * (1 - abs(a) ** 2.4))) for a in t]
        for a, b in zip(C[:-1], C[1:]):
            k = np.cross(b - a, UP) @ vec(0, 0, s) > 0
            open_ = s < 0 and abs(a[0] + b[0]) < 1.3          # the back platform, its door gone
            for lo, hi, tint in ((y0 - 0.35, y0 + 0.10, V.PETROL), (y0 + 0.10, y1 - 0.06, V.CREAM), (y2 - 0.10, y2 + 0.22, V.PETROL)):
                if open_ and lo < y1:
                    continue
                p = [a + UP * lo, b + UP * lo, b + UP * hi, a + UP * hi]
                m.quad(p if s > 0 else [p[1], p[0], p[3], p[2]], "wall", V.PAINT, tint)
            if not open_:
                p = [a + UP * y1, b + UP * y1, b + UP * (y2 - 0.1), a + UP * (y2 - 0.1)]
                m.quad(p if s > 0 else [p[1], p[0], p[3], p[2]], "glass")
            if not open_:
                m.beam(a + UP * (y1 - 0.06), b + UP * (y1 - 0.06), 0.06, 0.07, V.PETROL, V.PAINT, jitter=0)
        for a in (C[2], C[4]) if s > 0 else (C[1], C[5]):
            m.beam(a + UP * (y1 - 0.06 if s > 0 else y0 - 0.12), a + UP * y2, 0.09, 0.09, V.PETROL, V.PAINT, jitter=0)
        m.collide_box(vec(0, 1.2, s * (L / 2 + 0.3)), X, UP, Z, vec(w / 2 - 0.2, 0.8, 0.2)) if s > 0 else None
    m.turned((0, y0 + 0.32, L / 2 + 0.53), [(0.17, 0), (0.18, 0.05), (0.14, 0.09)], V.BRASS, V.METAL, 14, axis=Z)
    m.disc((0, y0 + 0.32, L / 2 + 0.60), 0.14, Z, 0, 0, 14, surf="pane")
    arc = np.linspace(-math.pi / 2, math.pi / 2, 9)
    roof = lambda a, z: vec(math.sin(a) * (w / 2 + 0.06), y2 + 0.20 + 0.52 * math.cos(a), z)
    for i, z in enumerate(np.linspace(-L / 2 - 0.35, L / 2 + 0.35, 10)):
        for a, b in zip(arc[:-1], arc[1:]):
            m.beam(roof(a, z), roof(b, z), 0.06, 0.06, V.PETROL, V.PAINT, jitter=0)
    zz = np.linspace(-L / 2 - 0.35, L / 2 + 0.35, 10)
    for i in range(9):
        for k, (a, b) in enumerate(zip(arc[:-1], arc[1:])):
            p = [roof(b, zz[i]), roof(a, zz[i]), roof(a, zz[i + 1]), roof(b, zz[i + 1])]
            if 2 <= k <= 5:
                if (i * 5 + k) % 11:
                    m.quad(p[::-1], "glass")
            else:
                m.quad(p[::-1], "wall", V.PAINT, V.PETROL)
            m.collide([[p[0], p[1], p[2]], [p[0], p[2], p[3]]])
    m.rect_floor(-w / 2 + 0.03, w / 2 - 0.03, -L / 2, L / 2 + 0.2, y0 - 0.12, 0.10, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER))
    m.rect_floor(-0.80, 0.80, -L / 2 - 0.56, -L / 2 + 0.02, y0 - 0.12, 0.10, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER))
    m.stairs((0, -0.45, -L / 2 - 2.35), (0, y0 - 0.12, -L / 2 - 0.55), 1.45, V.UMBER)
    for s in (-1, 1):
        x = s * (w / 2 - 0.36)
        m.cube((x, y0 + 0.62, 0.2), (0.55, 0.06, L - 1.0), V.OAK, V.UMBER, bevel=0.01, grain=2)
        m.collide_box(vec(x, y0 + 0.25, 0.2), X, UP, Z, vec(0.27, 0.42, L / 2 - 0.5))
        for k in range(8):
            z = -L / 2 + 0.95 + k * 0.95
            m.part(("pot_a", "pot_b", "pot_c", "pot_b")[(k + (s > 0)) % 4], (x, y0 + 0.65, z), k * 0.9, 0, (0.62, 0.85, 0.62, 0.9)[(k + (s > 0)) % 4])
    for i in range(5):
        m.part("glycine", (-0.95, y2 + 0.15, -3.2 + i * 1.6), -math.pi / 2, 0, 0.9)
    for z in (-2.2, 2.2):
        m.part("lanterne", (0, y2 + 0.62, z), 0, s=0.85); m.lamp((0, y2 + 0.1, z), 1.4)
    m.note("anchors", p=vec(0, y2 + 0.75, 0))
    m.finish(out, "tram", 40)


# ---------------------------------------------------------------- gardens

def jardins(out):
    """Kitchen gardens behind the houses: wattle fences, beds, scarecrow, gates."""
    m = Town(215)
    r = m.rng

    def wattle(pts, gate=None):
        """Woven hazel fence through the points, following the ground."""
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            l = math.hypot(bx - ax, bz - az)
            n = max(2, round(l / 0.42))
            foot = [vec(ax + (bx - ax) * i / n, 0, az + (bz - az) * i / n) for i in range(n + 1)]
            for p in foot:
                p[1] = float(ground(p[0], p[2]))
            side = unit(np.cross(UP, foot[-1] - foot[0]))
            for p in foot:
                m.tube([p - UP * 0.2, p + UP * (0.95 + r.uniform(-0.04, 0.10))], 0.022, V.UMBER, V.OAK, 6, 0.8)
            for k in range(8):
                y = 0.09 + k * 0.105
                m.tube([p + UP * (y + r.uniform(-0.015, 0.015)) + side * 0.030 * (1 if (i + k) % 2 else -1) for i, p in enumerate(foot)], 0.017, V.HONEY if k % 3 else V.UMBER, V.OAK, 4)
            c = (foot[0] + foot[-1]) / 2
            m.collide_box(c + UP * 0.45, unit(foot[-1] - foot[0]), UP, side, vec(l / 2, 0.5, 0.05))
    # East garden, between the forge and the road; north-east, behind the observatory.
    for x0, z0, x1, z1, kinds in ((21.0, 13.0, 36.5, 30.0, "abcdabd"), (18.5, -44.0, 33.5, -30.0, "dcabda")):
        gx = (x0 + x1) / 2
        wattle([(gx - 1.1, z0), (x0, z0), (x0, z1), (x1, z1), (x1, z0), (gx + 1.1, z0)])
        rows = len(kinds)
        for k, kind in enumerate(kinds):
            z = z0 + 1.7 + k * (z1 - z0 - 3.0) / max(1, rows - 1)
            for side in (0, 1):
                xs = np.arange(x0 + 1.9, gx - 1.4, 2.0) if side == 0 else np.arange(gx + 1.9, x1 - 0.8, 2.0)
                for x in xs:
                    m.part("rang_" + kind, (x, float(ground(x, z)) + 0.02, z))
        m.prop("arrosoir", (gx + 0.4, float(ground(gx, z0 + 2)), z0 + 2.0), 0.6)
        m.prop("beche", (x0 + 0.15, float(ground(x0, z1 - 3)) + 0.55, z1 - 3.0), 1.5)
        m.note("marks", kind="jardin", p=vec(gx, float(ground(gx, z0 + 4)), z0 + 4.0), yaw=0.0)
    # Scarecrow in an old conductor's coat.
    x, z = 25.0, 21.0
    y = float(ground(x, z))
    m.beam((x, y - 0.3, z), (x, y + 1.75, z), 0.06, 0.06, V.UMBER)
    m.beam((x - 0.75, y + 1.38, z), (x + 0.75, y + 1.38, z), 0.05, 0.05, V.UMBER)
    n = 9
    for s in (1, -1):
        P = np.array([[(x + (u - 0.5) * (0.62 + 0.25 * v), y + 1.45 - v * 0.95, z + s * (0.05 + 0.13 * math.sin(u * math.pi) * (0.6 + v))) for v in np.linspace(0, 1, 6)] for u in np.linspace(0, 1, n)])
        m.sheet(P, V.FELT, V.NIGHT, np.linspace(0, 0.7, 6)[None, :] * np.ones((n, 1)))
        for e in (-1, 1):
            Q = np.array([[(x + e * (0.28 + 0.45 * u), y + 1.44 - 0.26 * v - 0.05 * u, z + s * 0.05) for v in np.linspace(0, 1, 4)] for u in np.linspace(0, 1, 4)])
            m.sheet(Q, V.FELT, V.NIGHT, 0.4)
    m.turned((x, y + 1.52, z), [(0.05, 0), (0.12, 0.05), (0.14, 0.14), (0.11, 0.24), (0.001, 0.29)], V.FLAX, V.LINEN, 12)
    m.turned((x, y + 1.74, z), [(0.27, 0.0), (0.26, 0.02), (0.13, 0.05), (0.11, 0.16), (0.001, 0.19)], V.HONEY, V.LINEN, 14)
    # Drying poles for the washing: posts only, the lines are shared parts.
    for (x, z, a) in ((15.5, 41.0, 0.2), (15.8, 43.6, 0.2), (-36.0, 34.6, 0.35), (17.5, -8.0, 0.1), (-33.5, 45.0, 0.9)):
        d = rot(UP, a) @ X
        for s in (-1, 1):
            q = vec(x, 0, z) + d * s * 2.5
            g = float(ground(q[0], q[2]))
            m.log(vec(q[0], g - 0.3, q[2]), vec(q[0], QUAY + 2.05, q[2]), 0.05, V.OAK, V.UMBER, 7, 0, True, 0.8)
        m.part("linge_a" if a < 0.5 else "linge_b", (x, QUAY + 1.95, z), a)
    life(m)
    m.finish(out, "jardins", 24, False)


def life(m):
    """Everything people leave outside: logs, casks, pots, tables, washing across the lanes, nets, a chest."""
    r = m.rng

    def by(house, x, z, name, turn=0.0, s=1.0, solid=0.0, part=False, tint=0, y=0.0):
        """Something set against a house, in its own axes."""
        p, a = local(house, x, y, z), PLACED[house][1] + turn
        m.part(name, p, a, tint, s) if part else m.prop(name, p, a, s, solid)

    def out_(z, d, name, turn=0.0, s=1.0, solid=0.0, part=False, tint=0, y=0.0):
        """Something standing on a quay; it faces the water."""
        p, a = bank(z, d, QUAY + y)
        m.part(name, p, a + turn, tint, s) if part else m.prop(name, p, a + turn, s, solid)
    # Winter wood behind and beside the houses, away from the windows.
    for house, x, z, turn in (("veillee", 6.72, -8.9, math.pi / 2), ("bibliotheque", -5.62, -8.6, -math.pi / 2), ("cartes", -4.72, -6.9, -math.pi / 2), ("forge", 5.72, -7.2, math.pi / 2), ("lutherie", 3.72, -6.9, math.pi / 2), ("marees", 4.32, -6.8, math.pi / 2)):
        by(house, x, z, "bucher", turn, part=True)
    # Flower pots, casks, crates along the quays.
    for z, d, k, s in ((362.5, -8.6, "pot_c", 1.0), (374.6, 10.6, "pot_a", 1.1), (379.9, 10.4, "pot_b", 1.0), (396.4, -8.6, "pot_c", 1.0), (422.6, -9.6, "pot_a", 1.1), (434.2, -8.5, "pot_b", 1.1), (440.6, -8.5, "pot_c", 1.05), (450.9, -9.2, "pot_a", 1.0),
                       (464.8, -9.6, "pot_b", 1.1), (468.6, -8.8, "pot_c", 1.0), (468.4, 8.8, "pot_c", 1.0), (455.7, 10.2, "pot_a", 1.1), (433.6, 9.4, "pot_b", 1.0), (441.0, 9.0, "pot_c", 1.0), (423.2, 9.6, "pot_a", 1.0), (404.5, 9.6, "pot_b", 1.1), (390.8, 9.0, "pot_c", 1.0)):
        out_(z, d, k, z, s, part=True)
    for z, d, k, a, s in ((371.4, -8.8, "tonneau_b", 0.3, 0.9), (372.3, -8.5, "caisse_a", 0.5, 0.9), (406.3, 9.4, "caisse_b", 0.2, 0.9), (407.3, 9.6, "tonneau", 0.0, 0.8), (420.6, 9.0, "caisse_a", 0.4, 0.9), (456.3, 9.9, "tonneau", 0.0, 0.8), (469.6, -9.4, "caisse_b", 0.7, 0.9), (398.9, -10.2, "tonneau", 0.4, 0.8)):
        out_(z, d, k, a, 1.0, s)
    # Terrace of the inn on the square: three tables with their benches, a tea set, a game going on.
    for x, z, a, things in ((-9.6, -1.6, 0.12, (("the", 0.1, 0.0, 0.8), ("croissant", -0.55, 0.1, 1.1))), (-10.2, 2.0, -0.2, (("echecs", 0.0, 0.0, 0.9), ("bougeoir", 0.6, 0.12, 1.0))), (-13.4, 0.6, 0.35, (("corbeille", -0.1, 0.0, 0.7), ("cruche", 0.45, 0.1, 1.0)))):
        with m.at(local("veillee", x, 0.0, z), PLACED["veillee"][1] + a):
            table(m, 1.7, 0.80, 0.76, V.UMBER, surf="wall")
            for s in (-1, 1):
                bench(m, 1.6, (0, 0, s * 0.72), 0, V.UMBER, "wall")
            for k, u, v, q in things:
                m.prop(k, (u, 0.76, v), 0.3, q)
    # A round bench under the great tree of the square, and lanterns hung over the market.
    c = vec(TREE[0], QUAY, TREE[1])
    for k in range(9):
        a0, a1 = k * TAU / 9, (k + 1) * TAU / 9
        f = lambda a, q, y: c + vec(math.sin(a) * q, y, math.cos(a) * q)
        am = (a0 + a1) / 2
        m.stone(f(am, 1.02, 0.12), (0.70, 0.30, 0.26), x=unit(f(a1, 1, 0) - f(a0, 1, 0)))
        if k != 4:
            for q in (1.36, 1.52, 1.68):
                m.beam(f(a0 + 0.012, q, 0.46), f(a1 - 0.012, q, 0.46), 0.145, 0.045, V.SILVER, V.OAK, bevel=0.010)
            m.beam(f(a0, 1.28, 0.40), f(a0, 1.76, 0.40), 0.09, 0.09, V.UMBER)
            m.beam(f(a1, 1.28, 0.40), f(a1, 1.76, 0.40), 0.09, 0.09, V.UMBER)
            m.beam(f(a0, 1.66, 0.0), f(a0, 1.66, 0.40), 0.10, 0.10, V.UMBER)
            m.collide_box(f(am, 1.52, 0.24), unit(f(a1, 1, 0) - f(a0, 1, 0)), UP, unit(f(am, 1, 0) - c), vec(0.58, 0.25, 0.26))
    m.disc(c + UP * 0.16, 0.95, UP, V.LEATHER, V.UMBER, 18)
    m.note("marks", kind="arbre", p=c, yaw=0.0)
    masts = [vec(-46.0, QUAY, -19.4), vec(-46.3, QUAY, 0.4)]
    for p in masts:
        m.log(p - UP * 0.4, p + UP * 5.2, 0.10, V.OAK, V.UMBER, 8, 0.006, True, 0.75)
        m.turned(p + UP * 5.15, [(0.08, 0), (0.10, 0.04), (0.05, 0.12), (0.07, 0.20), (0.001, 0.28)], V.COPPER, V.METAL, 8)
    hooks = [masts[0] + UP * 5.0, masts[1] + UP * 5.0, local("veillee", -6.7 - 1.35, 5.45, -1.2), local("bibliotheque", 5.55, 5.3, -0.4)]
    for a, b, n, sag in ((hooks[0], hooks[2], 10, 0.9), (hooks[1], hooks[3], 10, 1.0), (hooks[0], hooks[3], 13, 1.3)):
        at = lambda t: a + (b - a) * t - UP * sag * 4 * t * (1 - t)
        m.tube([at(t) for t in np.linspace(0, 1, 25)], 0.011, V.FLAX, V.LINEN, 4)
        for i in range(n):
            m.part("lampion", at((i + 0.7) / (n + 0.4)), i * 0.7, 0, 1.1 if i % 3 else 1.45)
        for t in (0.2, 0.5, 0.8):
            m.lamp(at(t) - UP * 0.25, 1.1)
    # Washing over the lanes, high enough to walk under.
    for a, b, k in ((local("bibliotheque", -5.6, 4.35, -4.0), local("simples", 4.3, 4.35, -4.0), "linge_a"), (local("cartes", 4.7, 4.55, -4.6), local("simples", -4.3, 4.55, -4.6), "linge_b"), (local("forge", 5.7, 4.6, -4.4), local("lutherie", -3.7, 4.6, -4.4), "linge_a")):
        d = b - a
        l = math.hypot(d[0], d[2])
        m.part(k, (a + b) / 2, math.atan2(-d[2], d[0]), 0, l / 5.0)
    # The chest of the hunters, on the plaza of the wash-house, under a lantern.
    p, a = bank(433.45, 14.2, QUAY)
    a = PLACED["poste"][1] + math.pi / 2                     # its back to the post office, looking south
    m.note("marks", kind="coffre", p=p, yaw=a)
    m.note("marks", kind="chest", p=p + rot(UP, a) @ vec(0, 0, 1.35), yaw=a + math.pi)
    post(m, p + rot(UP, a) @ vec(1.35, 0, 0.0), a)
    # Salvage: a ticket machine turned letter box, station signs, a bell of the tramway.
    for z, d, cell, w_, h_, tint in ((455.0, 10.9, (0, 6, 4, 1), 2.6, 0.65, V.IRON), (423.4, -10.9, (0, 7, 4, 1), 2.6, 0.65, V.IRON)):
        c, a = bank(z, d, QUAY + 2.55)
        x = rot(UP, a) @ X
        n = rot(UP, a) @ Z
        for s in (-1, 1):
            m.beam(c + x * s * (w_ / 2 + 0.06) - UP * 2.7, c + x * s * (w_ / 2 + 0.06) + UP * 0.45, 0.09, 0.09, V.IRON, V.METAL, solid=True)
            m.turned(c + x * s * (w_ / 2 + 0.06) + UP * 0.45, [(0.07, 0), (0.08, 0.05), (0.001, 0.12)], V.BRASS, V.METAL, 10)
        m.cube(c, (w_, h_ + 0.08, 0.07), V.METAL, tint, x=x, bevel=0.01, grain=0)
        for s in (-1, 1):
            m.card(c + n * s * 0.040, w_ - 0.06, h_, n * s, cell)


VILLAGE = ["quais", "passerelle", "jardins", "abords"]
MODELS = {f.__name__: f for f in (quais, pont_pierre, pont_lanternes, passerelle, beffroi, roue, tableau, puits, arche, orangerie, the, lavoir, tram, jardins, ratelier)}
MODELS |= {"aiguille_h": aiguille("h"), "aiguille_m": aiguille("m")} | {"etal_" + k: etal(k) for k in "abcd"}

if __name__ == "__main__":
    main(MODELS, sys.argv)
