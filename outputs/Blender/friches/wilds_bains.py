"""Les Bains du col: a hot spring that built its own terraces of stone, a wooden inn that never closed, a
copper organ the steam plays, a barrel on stilts for the evening sun.

    python wilds_bains.py <raw folder> [piece ...]
"""
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as rect

import wilds_craft as cr
from camp_models import BOARDS, CANVAS, CREAM, INDIGO, MADDER, OCHRE, RAW, TIMBER
from ruinlib import ASHLAR, BRICK, RUBBLE, SLATE, UP, noise, smooth, unit, vec
from wilds_craft import (AZUR, BLEU, BRUN, CIEL, CREME, CUIVRE, DORE, EMAIL, FER, GRENAT, GRIS, IVOIRE, LAITON, METAL, MIEL, NOIR, OCRE, OR, OUTREMER, PAPIER, PECHE,
                         PEINT, ROSE, ROUGE, SAUGE, TURQUOISE, VERT, VITRE, board, festoon, globe, quad, tiles)
from wilds_hut import Local, lantern_line, planks
from wilds_kit import TAU, merge, occlusion, save_raw
from wilds_place import Place, ring

W = Local((0.0, 0.0, 0.0), 0.0)                    # plain frame, for the timber kit
E, S = vec(1, 0, 0), vec(0, 0, 1)
X0, X1, Z0, Z1, ZC = -13.0, 0.0, 10.0, 17.0, 13.5  # walls of the inn
F0, F1, EAVE, RIDGE = 0.35, 3.35, 5.85, 10.25      # floors, foot and top of the roof
TOWER, TX0, TX1 = 8.75, -7.65, -5.35               # floor of the lantern and its sides
TUB = 2.4                                          # deck of the barrel
# Terraces, from the spring down: centre, radii, level of the water, depth, spread of the foot
SPRINGS = [(9.5, -16.5, 1.9, 1.9, 5.30, 0.70, 2.3), (4.6, -11.2, 2.9, 2.4, 2.75, 0.90, 0), (10.8, -9.4, 2.5, 2.5, 2.15, 0.90, 0), (-1.6, -7.7, 3.3, 2.4, 1.75, 0.90, 0),
           (5.4, -6.0, 3.0, 2.4, 1.38, 0.90, 0), (-0.8, -1.3, 5.2, 3.8, 0.98, 0.90, 0), (7.4, -0.9, 3.0, 2.6, 0.80, 0.70, 0)]


def main(folder, only):
    m = Place("bains", 91)
    rng, g = m.rng, m.on_ground
    outlines = terraces(m, rng)
    inn(m, rng)
    inside(m, rng)
    flume(m, rng)
    tub(m, rng)
    organ(m, rng)
    dressing(m, rng, outlines)
    far(folder)
    # ================================================================ what is found there
    m.vista(vec(-6.5, TOWER, 12.75), "Le lanterneau de l’auberge", vec(-60, 4, 40))
    m.vista(vec(12.4, 5.27, -15.6), "La source", vec(-20, 0, 20))
    m.relic(vec(-3.45, F0 + 1.10, 12.5), "Registre de l’auberge",
            "« Chambre 1 : un voyageur. Chambre 2 : le même, qui préfère le matin. Chambre 3 : la vapeur, arrivée sans bagages, reste jusqu’au printemps. »", 80)
    m.relic(vec(-19.0, TUB + 0.02, 11.8), "Ardoise du tonneau",
            "« Restée une heure. Restée deux heures. Fripée. Recommandé. » Dessous, une autre main : « Pareil, mais trois. »", 30)
    m.relic(vec(11.9, 5.27, -18.4), "Carnet de la source",
            "« Elle respire toutes les minutes ou presque. J’ai réglé la pendule sur elle, puis la gare du bas, puis les trains. »", -60)
    m.gather("herb", g(-11.5, -6.0), g(13.8, -3.0), g(-3.0, 22.0))
    m.gather("mushroom", g(-15.2, 17.8), g(3.5, 18.5))
    m.gather("copper", vec(5.6, 0.05, 9.7))
    m.gather("crystal", g(6.0, -18.6), g(14.6, -13.6))
    m.spot("bain", vec(-3.4, 1.10, 2.2))
    m.spot("tonneau", vec(-20.4, TUB + 0.9, 9.2))
    m.spot("orgue", vec(3.6, 1.2, 8.2))
    m.spot("source", vec(9.5, 5.30, -16.5))
    m.anchor(vec(-6.5, 13.9, 13.5), vec(X0 - 0.8, RIDGE + 0.1, ZC), vec(X1 + 0.8, RIDGE + 0.1, ZC), vec(7.4, 5.6, -16.3), vec(-15.5, 5.0, -11.5), vec(-22.2, 6.2, 8.8), vec(-5.4, 5.3, -16.4))
    for x, z, r, s in ((0, -6, 14, 1.0), (-6.5, 13.5, 11, 1.0), (-20, 8, 6, 0.9), (0, 0, 27, 0.42), (-9.5, -14, 5, 0.9)):
        m.clearing(x, z, r, s)
    m.footprint(X0 - 1.6, Z0 - 2.2, X1 - X0 + 3.4, Z1 - Z0 + 4.4)
    for x, z, rx, rz, *_ in SPRINGS:
        m.footprint(x - rx, z - rz, 2 * rx, 2 * rz)
    m.save(folder, only=only)


# ---------------------------------------------------------------- the terraces

def terraces(m, rng):
    done, small = [], []
    shapes = []
    for i, (x, z, rx, rz, level, depth, spread) in enumerate(SPRINGS):
        a = np.linspace(0, TAU, 72, endpoint=False)
        wob = 1 + 0.10 * noise(np.stack([np.cos(a) * 1.3 + i * 7, np.sin(a) * 1.3, a * 0], 1), 5) + 0.05 * noise(np.stack([np.cos(a) * 3.1 + i * 5, np.sin(a) * 3.1, a * 0], 1), 6)
        poly = Polygon(np.stack([x + np.cos(a) * rx * wob, z + np.sin(a) * rz * wob], 1)).buffer(0)
        for k, other in enumerate(done):
            poly = poly.difference(other.buffer(0.45 + 0.30 * max(0.0, SPRINGS[k][4] - level) if k else 0.42))
        poly = max(getattr(poly, "geoms", [poly]), key=lambda q: q.area).buffer(-0.25).buffer(0.25)
        done.append(poly)
        shapes.append((np.array(poly.representative_point().coords[0]) if not poly.contains(Point(x, z)) else np.array([x, z]), poly, level, depth, spread))
    # Small steps all around, a hand deep.
    whole = shapely.union_all(done)
    for _ in range(4000):
        if len(small) > 26:
            break
        x, z, r = rng.uniform(-9.5, 14), rng.uniform(-14, 6.4), rng.uniform(0.6, 1.5)
        p = Point(x, z)
        d = whole.distance(p)
        if d < r * 0.75 or d > r + 1.9 or x < -7.2 + r or z > 6.3 - r or any(np.hypot(x - q[0], z - q[1]) < (r + q[2]) * 0.88 for q in small):
            continue
        near = min(range(len(done)), key=lambda k: done[k].distance(p))
        level = min(SPRINGS[near][4] - 0.28, 0.13 + 0.36 * np.exp(-(d - r) * 0.9) + rng.uniform(-0.03, 0.08) + max(0, m.ground(x, z)))
        if level < 0.10:
            continue
        small.append((x, z, r, level))
    for x, z, r, level in sorted(small, key=lambda q: -q[3]):
        a = np.linspace(0, TAU, 40, endpoint=False)
        wob = 1 + 0.16 * noise(np.stack([np.cos(a) * 1.5 + x, np.sin(a) * 1.5 + z, a * 0], 1), 7)
        poly = Polygon(np.stack([x + np.cos(a) * r * wob, z + np.sin(a) * r * wob], 1)).buffer(0)
        for other in done:
            poly = poly.difference(other.buffer(0.20))
        if poly.is_empty:
            continue
        poly = max(getattr(poly, "geoms", [poly]), key=lambda q: q.area).buffer(-0.08).buffer(0.08)
        if poly.is_empty or poly.geom_type != "Polygon" or poly.area < 0.35:
            continue
        done.append(poly)
        shapes.append((np.array(poly.centroid.coords[0]), poly, level, 0.13, 0))
    groups, falls = [], []
    for i, (c, poly, level, depth, spread) in enumerate(shapes):
        big = i < len(SPRINGS)
        n = 112 if i in (0, 5) else (88 if big else 34)
        th = np.linspace(0, TAU, n + 1)
        R = np.array([reach(poly, c, t) for t in th])
        R = (np.roll(R[:-1], 1) + 2 * R[:-1] + np.roll(R[:-1], -1)) / 4
        R = np.append(R, R[0])
        o = np.stack([np.cos(th), np.zeros(n + 1), np.sin(th)], 1)
        foot = np.array([m.ground(*(c + (r + 0.3) * q[[0, 2]])) for r, q in zip(R, o)]) - 0.30
        drop = np.maximum(level - 0.04 - foot, 0.05)
        lip = 0.055 if big else 0.030
        fat = 1.0 if big else 0.45
        # Where it overflows: towards the lower basins near by.
        wet = np.zeros(n + 1)
        for j, (c2, poly2, level2, *_ ) in enumerate(shapes):
            if level2 < level - 0.12:
                d = np.array([poly2.distance(Point(*(c + (r + 0.2) * q[[0, 2]]))) for r, q in zip(R, o)])
                wet = np.maximum(wet, smooth(1.5 if i else 3.6, 0.25 if i else 1.6, d))
        wet = np.clip(wet * (0.65 + 0.6 * noise(np.stack([th * 2.2 + i, th * 0, th * 0], 1), 8)), 0, 1)
        wet[-1] = wet[0]
        k = np.round(np.pi * R.mean() / (0.42 if big else 0.30))
        flute = np.abs(np.sin(k * th / 2 * 1.0 + 1.2 * np.sin(th * 3 + i)))
        rows, col = [], []

        def row(off, y, inside, t):
            r = np.maximum(R + off, 0.0)
            rows.append(vec(c[0], 0, c[1]) + o * r[:, None] + UP * np.broadcast_to(y, (n + 1,))[:, None])
            col.append(np.stack([wet, np.ones(n + 1), np.full(n + 1, inside), np.full(n + 1, t)], 1))
        for off, y in ((-R, level - depth), (-R * 0.55, level - depth), (-0.42 * fat * np.ones(n + 1), level - depth * 0.96), (-0.20 * fat, level - depth * 0.62), (-0.07 * fat, level - depth * 0.18), (-0.02, level + lip * 0.4)):
            row(off, y + (0.03 * depth * noise(np.stack([th * 5, th * 0 + y, th * 0], 1), 3) if y < level - 0.05 else 0), 1.0, 0.0)
        row(0.05 * fat, level + lip, 0.4, 0.0)
        row(0.13 * fat, level + lip * 0.8, 0.0, 0.02)
        if not spread:
            # A stair of scalloped lips, each one a hand or two lower.
            stairs = max(1, int(round(drop.mean() / 0.40))) if big else 1
            wide = np.clip(0.62 * drop.mean(), 0.35, 1.5) if big else 0.28
            tall = level + lip * 0.8 - foot
            steps = stairs * 6
            for k2 in range(stairs):
                w2 = np.pi * R.mean() / rng.uniform(0.75, 1.25)
                lobes = np.abs(np.sin(np.round(w2) * th / 2 + rng.uniform(0, 6) + 0.9 * np.sin(2 * th + k2)))
                lobes = (0.46 * lobes ** 0.7 + 0.30 * noise(np.stack([np.cos(th) * 2.6 + k2 * 5, np.sin(th) * 2.6, th * 0 + i], 1), 12)) * (0.7 if big else 0.25) * (0.4 + 0.6 * (k2 + 1) / stairs)
                last = k2 == stairs - 1
                for f, (down, out) in enumerate(((0.35, 0.05), (0.78, 0.02), (1.0, 0.16), (1.02, 0.55), (0.93, 0.92), (0.96, 1.0))):
                    if last and f > 2:
                        down, out = 1.0 + 0.25 * (f - 2), 0.16 + 0.1 * (f - 2)
                    t = min(1.0, (k2 + down) / stairs)
                    prev = lobes_before if k2 else 0.0
                    reach_out = (prev * (1 - out) + (lobes if not last else prev) * out)
                    row(0.15 * fat + wide * (k2 + out * (0.0 if last else 1.0)) / stairs + 0.07 * out * last + reach_out + 0.05 * flute * np.minimum(drop, 1.2) * (1 - out), level + lip * 0.8 - tall * (k2 + down) / stairs, 0.0, t)
                lobes_before = lobes
        else:
            steps = 11
        for s in range(1, steps + 1) if spread else ():
            t = s / steps
            y = level + lip * 0.8 - (level + lip * 0.8 - foot) * t
            bulge = 0.10 * np.sin(np.pi * min(1, t * 1.6)) * np.minimum(drop, 1)
            fall = spread * t ** 0.72 if spread else 0.30 * drop ** 0.9 * t ** 1.5
            shelf = 0.06 * noise(np.stack([np.cos(th) * 2 + i, y * 4.0, np.sin(th) * 2], 1), 4) * np.minimum(drop, 1.0)
            # The cone stacked itself in drums.
            drum = 0.16 * np.abs(np.sin(y * 2.7 + 0.8 * np.sin(th * 2))) if spread else 0.0
            row(0.15 * fat + bulge + fall + shelf + drum + 0.09 * flute * np.minimum(drop, 1.2) * t ** 0.4 * (1.5 if spread else 1), y, 0.0, t)
        P = np.stack(rows, 1)                                       # [angle, row]
        du = np.empty_like(P)
        du[1:-1] = P[2:] - P[:-2]
        du[0] = du[-1] = P[1] - P[-2]
        dv = np.gradient(P, axis=1)
        N = np.cross(du, dv)
        N[:, 0] = UP
        N = unit(N + 1e-9 * UP)
        nr = P.shape[1]
        if N[:, 1, 1].mean() < 0:
            N = -N
            N[:, 0] = UP
        v = np.concatenate([np.zeros((n + 1, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)
        U = np.stack([np.broadcast_to((th * R.mean())[:, None], v.shape), v], -1)
        q = (np.arange(n)[:, None] * nr + np.arange(nr - 1)[None]).ravel()
        tri = np.concatenate([np.stack([q, q + nr, q + nr + 1], 1), np.stack([q, q + nr + 1, q + 1], 1)])
        p, nn = P.reshape(-1, 3), N.reshape(-1, 3)
        if (np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]) * nn[tri[:, 1]]).sum() < 0:
            tri = tri[:, ::-1]
        T = unit(np.stack([-o[:, 2], o[:, 1], o[:, 0]], 1))
        groups.append({"pos": p, "nrm": nn, "tan": np.repeat(T, nr, 0), "uv": U.reshape(-1, 2), "col": np.stack(col, 1).reshape(-1, 4), "tri": tri})
        m.pool(poly.buffer(0.03).simplify(0.03), level, f"eau{i}")
        # Collision: floor, lip, skirt.
        pick = np.arange(0, n + 1, 5 if big else 4)
        pick[-1] = n if pick[-1] == n or n - pick[-1] < 3 else pick[-1]
        if pick[-1] != n:
            pick = np.append(pick, n)
        lines = [0, 2, 6, 7, 7 + steps // 2, 7 + steps] if spread else ([0, 2, 6, 7, *[q for k2 in range(steps // 6) for q in (k2 * 6 + 10, k2 * 6 + 12)], 7 + steps] if big else [0, 6, 7 + steps])
        lines = sorted(set(lines))
        C = P[pick][:, lines]
        faces = np.stack([C[:-1, :-1], C[1:, :-1], C[1:, 1:], C[:-1, 1:]], 2)
        with m.piece("terrasses"):
            m.collide(faces[:, :, [0, 1, 2]].reshape(-1, 3, 3))
            m.collide(faces[:, :, [0, 2, 3]].reshape(-1, 3, 3))
        # Sheets of water over the wet parts.
        if big:
            run = wet > 0.38
            a0 = 0
            while a0 < n:
                if not run[a0]:
                    a0 += 1
                    continue
                a1 = a0
                while a1 < n and run[a1]:
                    a1 += 1
                if a1 - a0 >= 4:
                    falls.append(sheet_of_water(P[a0:a1 + 1, 6:], N[a0:a1 + 1, 6:], U[a0:a1 + 1, 6:, 0], level, i))
                a0 = a1 + 1
    e = merge(groups)
    ao = occlusion(e["pos"], e["nrm"], e["pos"][e["tri"]], 32, 3.0)
    e["col"][:, 1] = 0.15 + 0.85 * ao
    with m.piece("terrasses"):
        m.raw("travertin", e)
    with m.piece("ruissellement", 90.0, False, gi=False):
        for f in falls:
            m.raw("fall", f)
    print("bassins", len(shapes), "nappes", len(falls))
    return done


def reach(poly, c, t):
    """Distance from c to the outline in the direction t."""
    line = LineString([c, c + np.array([np.cos(t), np.sin(t)]) * 30]).intersection(poly)
    line = line if line.geom_type == "LineString" else (line.geoms[0] if hasattr(line, "geoms") and len(line.geoms) else line)
    return max(0.25, line.length)


def sheet_of_water(P, N, u, level, seed):
    n, k = P.shape[:2]
    p = P + N * 0.028
    edge = np.minimum(np.arange(n), np.arange(n)[::-1]) / 3.0
    t = np.clip((level - p[..., 1]) / 3.0, 0, 1)
    col = np.stack([np.broadcast_to(np.clip(edge, 0, 1)[:, None], (n, k)), t * 0.35, np.full((n, k), (seed * 0.37) % 1), np.full((n, k), 0.30)], -1)
    uv = np.stack([u, np.sqrt(np.maximum(level + 0.06 - p[..., 1], 0) / 4.9) * 1.6], -1)
    q = (np.arange(n - 1)[:, None] * k + np.arange(k - 1)[None]).ravel()
    tri = np.concatenate([np.stack([q, q + k, q + k + 1], 1), np.stack([q, q + k + 1, q + 1], 1)])
    f, nn = p.reshape(-1, 3), N.reshape(-1, 3)
    if (np.cross(f[tri[:, 1]] - f[tri[:, 0]], f[tri[:, 2]] - f[tri[:, 0]]) * nn[tri[:, 0]]).sum() < 0:
        tri = tri[:, ::-1]
    return {"pos": f, "nrm": nn, "tan": np.broadcast_to(E, f.shape).copy(), "uv": uv.reshape(-1, 2), "col": col.reshape(-1, 4), "tri": tri}


# ---------------------------------------------------------------- the inn

def shingle(m, a, b, w, t, n, layer):
    """One board of the roof: its face, its lower end and its two edges, nothing underneath."""
    d = unit(b - a)
    s = np.cross(d, n) * w / 2
    n = unit(np.cross(s, d))
    n = n if n[1] > 0 else -n
    L = np.linalg.norm(b - a)
    u0, v0, wear = m.rng.random() * 3, m.rng.random() * 3, m.rng.random()
    top = np.array([a - s, a + s, b + s, b - s]) + n * t / 2
    low = top - n * t
    for q, nn, uv in ((top, n, [[u0, v0], [u0 + w, v0], [u0 + w, v0 + L], [u0, v0 + L]]),
                      (np.array([top[3], top[2], low[2], low[3]]), d, [[u0, v0], [u0 + w, v0], [u0 + w, v0 + t], [u0, v0 + t]]),
                      (np.array([top[0], top[3], low[3], low[0]]), -unit(s), [[u0, v0], [u0, v0 + L], [u0 + t, v0 + L], [u0 + t, v0]]),
                      (np.array([top[2], top[1], low[1], low[2]]), unit(s), [[u0, v0 + L], [u0, v0], [u0 + t, v0], [u0 + t, v0 + L]])):
        tri = np.array([[0, 1, 2], [0, 2, 3]])
        if np.cross(q[1] - q[0], q[2] - q[0]) @ nn < 0:
            tri = tri[:, ::-1]
        m.add(q, nn, uv, layer, tri, wear, RAW, tan=unit(s), surf="wood")


def slope(m, x0, x1, a, b, rows, rafters=1.05, layer=BOARDS):
    """Shingles from the line a = (y, z) down to b = (y, z), between x0 and x1; rafters under them."""
    rng = m.rng
    A, B = vec(0, a[0], a[1]), vec(0, b[0], b[1])
    d = unit(B - A)
    L = np.linalg.norm(B - A)
    n = np.cross(d, E)
    n = n if n[1] > 0 else -n
    with m.on("wood"):
        for x in np.linspace(x0 + 0.12, x1 - 0.12, max(2, int((x1 - x0) / rafters) + 1)):
            m.bar(E * x + A - n * 0.09, E * x + B - n * 0.09, 0.10, 0.13, TIMBER, RAW, wear=rng.random())
        for r in range(rows):
            q0, q1 = r * L / rows - 0.04, (r + 1) * L / rows + 0.10
            x = x0
            while x < x1 - 0.03:
                w = min(rng.uniform(0.16, 0.30), x1 - x)
                if rng.random() > 0.015:
                    lift = 0.012 + rng.uniform(0, 0.014)
                    shingle(m, E * (x + w / 2) + A + d * q0 + n * lift, E * (x + w / 2 + rng.normal() * 0.006) + A + d * (q1 + rng.uniform(-0.03, 0.03)) + n * (lift + 0.036), w - 0.010, 0.026, n, layer)
                x += w
    m.collide_box((A + B) / 2 + E * (x0 + x1) / 2 - n * 0.03, E, n, np.cross(E, n), vec((x1 - x0) / 2, 0.08, L / 2))


def balusters(m, a, b, y, hue=CREME, h=0.92):
    """Balustrade of cut boards between two posts."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    D = np.linalg.norm(b - a)
    u = (b - a) / D
    out = np.cross(u, UP)
    k = int(D / 0.205)
    half = [(0.080, 0.0), (0.080, 0.10), (0.045, 0.20), (0.080, 0.34), (0.050, 0.46), (0.080, 0.58), (0.045, 0.70), (0.080, h - 0.10), (0.080, h - 0.06)]
    shape = Polygon([(x, v) for x, v in half] + [(-x, v) for x, v in half[::-1]])
    with m.on("craft"):
        for i in range(k):
            if m.rng.random() < 0.03:
                continue
            o = a + u * (i + 0.5) * D / k + UP * (y + 0.07)
            wear = 0.40 + 0.25 * m.rng.random()
            tiles(m, shape, o + out * 0.012, u, UP, hue, PEINT, wear, 5.0)
            tiles(m, shape, o - out * 0.012, -u, UP, hue, PEINT, wear, 5.0)
        for v, w, t in ((y + 0.05, 0.09, 0.06), (y + h, 0.13, 0.07)):
            m.bar(a + UP * v, b + UP * v, w, t, ROUGE, PEINT, up=UP, wear=0.5)
    m.fence(a + UP * y, b + UP * y, h)


def lambrequin(m, a, b, drop=0.30, hue=ROUGE):
    """Cut board under an eave: a wave of drops."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    D = np.linalg.norm(b - a)
    u = (b - a) / D
    up = np.cross(np.cross(u, UP), u)
    up = unit(up)
    out = np.cross(u, up)
    k = max(1, int(D / 0.42))
    t = np.linspace(0, k, k * 8 + 1)
    f = t - np.floor(t)
    low = -drop * (0.35 + 0.65 * np.sin(np.pi * f) ** 0.6)
    poly = Polygon([(0, 0.06), *zip(t * D / k, low), (D, 0.06)]).buffer(0)
    holes = [Point((i + 0.5) * D / k, -drop * 0.48).buffer(0.045, 3) for i in range(k)]
    poly = poly.difference(shapely.union_all(holes))
    with m.on("craft"):
        tiles(m, poly, a + out * 0.012, u, up, hue, PEINT, 0.46, 3.0)
        tiles(m, shapely.transform(poly, lambda q: q * [-1, 1]), a - out * 0.012, -u, up, hue, PEINT, 0.5, 3.0)


def window(m, a, u, w, y0, y1, out, shutter=TURQUOISE, cols=3, rows=3, box=True):
    """Panes of oiled paper behind bars, painted shutters open against the wall, a box of flowers."""
    rng = m.rng
    a, u, out = np.asarray(a, float), np.asarray(u, float), np.asarray(out, float)
    with m.on("craft"):
        for i in range(cols):
            for j in range(rows):
                if rng.random() < 0.10:
                    continue
                p = lambda x, y: a + u * (w * x / cols) + UP * (y0 + (y1 - y0) * y / rows) - out * 0.02
                own = 0.30 + 0.65 * rng.random()
                q = [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)]
                quad(m, *(q if np.cross(q[1] - q[0], q[3] - q[0]) @ out > 0 else q[::-1]), (IVOIRE, MIEL)[int(rng.random() < 0.3)], VITRE, own, True)
        for i in range(cols + 1):
            m.bar(a + u * w * i / cols + UP * y0, a + u * w * i / cols + UP * y1, 0.045 if 0 < i < cols else 0.10, 0.06, BRUN, PEINT, up=out, wear=0.5)
        for j in range(rows + 1):
            y = y0 + (y1 - y0) * j / rows
            m.bar(a - u * 0.05 + UP * y, a + u * (w + 0.05) + UP * y, 0.045 if 0 < j < rows else 0.10, 0.06, BRUN, PEINT, up=out, wear=0.5)
        for s in (-1, 1):                                            # shutters
            sw = w / 2
            c = a + u * (-sw / 2 - 0.08 if s < 0 else w + sw / 2 + 0.08) + out * 0.10
            swing = unit(u * s + out * rng.uniform(0.02, 0.35))
            for k in range(3):
                x = (k - 1) * sw / 3
                m.bar(c + swing * x + UP * (y0 - 0.02), c + swing * x + UP * (y1 + 0.02), sw / 3 - 0.008, 0.028, shutter, PEINT, up=out, wear=0.35 + 0.3 * rng.random())
            for y in (y0 + 0.16, y1 - 0.16):
                m.bar(c - swing * sw * 0.48 + UP * y + out * 0.026, c + swing * sw * 0.48 + UP * y + out * 0.026, 0.09, 0.025, shutter, PEINT, up=out, wear=0.5)
    if box:
        c = a + u * w / 2 + out * 0.20 + UP * (y0 - 0.20)
        with m.on("wood"):
            m.box(c, (w + 0.05, 0.20, 0.24), BOARDS, RAW, x=u, wear=rng.random())
        m.plant("garden", c + UP * 0.09, hx=w * 0.45, hz=0.10, r=0.35, yaw=float(np.degrees(np.arctan2(-u[2], u[0]))))
        for k in range(3):
            m.plant("set", c + UP * 0.08 + u * (k - 1) * w * 0.3, n=UP, name=str(rng.choice(["periwinkle", "daisy", "bluebell", "poppy", "gazania"])), s=float(rng.uniform(0.7, 1.0)))


def inn(m, rng):
    look = {"paint": (0.60, 0.55, 0.46), "moss": 1.2}
    door = lambda u0, u1, y, h=2.15: (u0, y - 0.1, u1, y + h)
    # Openings along each wall, measured from its first corner.
    north = [door(5.3, 7.7, F0, 2.45), (1.0, F0 + 0.9, 2.5, F0 + 2.1), (3.2, F0 + 0.9, 4.5, F0 + 2.1), (8.5, F0 + 0.9, 9.8, F0 + 2.1), (10.5, F0 + 0.9, 12.0, F0 + 2.1),
             door(2.0, 2.95, F1), door(10.05, 11.0, F1), (4.3, F1 + 0.8, 5.5, F1 + 1.9), (7.5, F1 + 0.8, 8.7, F1 + 1.9)]
    south = [door(0.9, 4.7, F0, 2.40), (10.4, F0 + 0.9, 11.9, F0 + 2.1), (1.2, F1 + 0.8, 2.4, F1 + 1.9), (4.6, F1 + 0.8, 5.8, F1 + 1.9), (10.2, F1 + 0.8, 11.4, F1 + 1.9)]
    west = [door(1.0, 1.95, F1), (3.2, F0 + 0.9, 4.7, F0 + 2.1), (4.0, F1 + 0.8, 5.2, F1 + 1.9), (3.0, EAVE + 1.0, 4.0, EAVE + 2.0)]
    east = [door(1.0, 1.95, F1), (3.2, F0 + 0.9, 4.7, F0 + 2.1), (4.0, F1 + 0.8, 5.2, F1 + 1.9), (3.0, EAVE + 1.0, 4.0, EAVE + 2.0)]
    pitch = lambda u: EAVE + (RIDGE - EAVE) * (1 - abs(u / 3.5 - 1)) - 0.10
    with m.piece("socle", **look), m.on("wall"):
        for a, b, out in (((-14.6, 7.9), (1.6, 7.9), -S), ((1.6, 19.1), (-14.6, 19.1), S), ((-14.6, 19.1), (-14.6, 7.9), -E), ((1.6, 7.9), (1.6, 19.1), E)):
            a, b = vec(a[0], 0, a[1]), vec(b[0], 0, b[1])
            u, D = unit(b - a), np.linalg.norm(b - a)
            k = int(D / 0.62)
            for i in range(k):
                for y, h in ((-0.16, 0.34), (0.12, 0.28)):
                    c = a + u * (i + 0.5 + 0.25 * (y > 0)) * D / k
                    m.chunk((c[0], y + rng.uniform(-0.02, 0.02), c[2]), (D / k * 1.02, h, 0.45), RUBBLE, flat=True, solid=False)
        for x, z in ((-1.6, 15.1),):                                 # chimney
            for k in range(26):
                y = F0 + 0.22 + k * 0.45
                s = 0.95 if y < 9 else 0.80
                m.box(vec(x, y, z), (s + rng.uniform(-0.02, 0.02), 0.445, s + rng.uniform(-0.02, 0.02)), BRICK, wear=float(rng.uniform(0.2, 0.6)))
            m.box(vec(x, F0 + 26 * 0.45 + 0.08, z), (1.15, 0.16, 1.15), ASHLAR, wear=0.5)
            m.collide_box(vec(x, 6.2, z), E, UP, S, vec(0.46, 6.0, 0.46))
    with m.piece("auberge", moss=0.35):
        m.deck(rect(-14.7, 7.8, 1.7, 19.2), F0, along=90, width=0.24, worn=0.012, ragged=0.04, joists=False)
        well = rect(-6.7, 15.5, -2.5, 16.95)
        hatch = rect(-9.5, 15.7, -8.5, 16.8)
        m.deck(rect(-14.4, 8.4, 1.4, Z1 - 0.05).difference(well), F1, along=90, width=0.24, worn=0.006, ragged=0.02)
        m.deck(rect(X0 + 0.1, Z0 + 0.1, X1 - 0.1, Z1 - 0.1).difference(hatch), EAVE - 0.05, along=90, width=0.24, worn=0.05, ragged=0.02)
        with m.on("wood"):
            for x in np.linspace(X0, X1, 5):                         # frame
                for z in (Z0, Z1):
                    m.bar(vec(x, F0 - 0.2, z), vec(x, EAVE, z), 0.24, 0.24, TIMBER, RAW, wear=rng.random())
                m.bar(vec(x, F1 - 0.17, 8.35), vec(x, F1 - 0.17, Z1 + 0.2), 0.18, 0.22, TIMBER, RAW, wear=rng.random())
                m.bar(vec(x, EAVE - 0.17, Z0 - 0.3), vec(x, EAVE - 0.17, Z1 + 0.3), 0.18, 0.20, TIMBER, RAW, wear=rng.random())
            for x in np.linspace(-14.3, 1.3, 6):                     # posts of the balcony, their braces
                m.bar(vec(x, F0 - 0.1, 8.5), vec(x, 5.42, 8.5), 0.17, 0.17, TIMBER, RAW, wear=rng.random(), solid=True)
                for s in (-1, 1):
                    if -14.4 < x + s * 0.8 < 1.4:
                        m.bar(vec(x, F1 - 1.0, 8.5), vec(x + s * 0.8, F1 - 0.2, 8.5), 0.09, 0.11, TIMBER, RAW, up=S, wear=rng.random())
                        m.bar(vec(x, 4.65, 8.5), vec(x + s * 0.7, 5.35, 8.5), 0.08, 0.10, TIMBER, RAW, up=S, wear=rng.random())
            m.bar(vec(-14.5, 5.45, 8.5), vec(1.5, 5.45, 8.5), 0.17, 0.19, TIMBER, RAW, wear=0.4)
            m.bar(vec(-14.5, F1 - 0.17, 8.5), vec(1.5, F1 - 0.17, 8.5), 0.14, 0.24, TIMBER, RAW, wear=0.7)
            for z in np.linspace(9.4, 16.6, 4):
                for x in (-14.3, 1.3):
                    m.bar(vec(x, F0 - 0.1, z), vec(x, F1 + 0.95, z), 0.14, 0.14, TIMBER, RAW, wear=rng.random(), solid=True)
        planks(m, W, (X0, Z0), (X1, Z0), F0, EAVE, north, skip=0.006)
        planks(m, W, (X1, Z1), (X0, Z1), F0, EAVE, [(13 - h[2], h[1], 13 - h[0], h[3]) for h in south], skip=0.006)
        planks(m, W, (X0, Z1), (X0, Z0), F0, EAVE, [(7 - h[2], h[1], 7 - h[0], h[3]) for h in west], top=pitch, skip=0.004)
        planks(m, W, (X1, Z0), (X1, Z1), F0, EAVE, east, top=pitch, skip=0.004)
        # Roof: steep, then nearly flat over the balcony.
        half = [(X0 - 1.0, TX0), (TX1, X1 + 1.0)]
        for s in (-1, 1):
            knee, foot = (EAVE + 0.10, ZC + s * 3.45), (5.36, ZC + s * 5.45)
            for x0, x1 in half:
                slope(m, x0, x1, (RIDGE, ZC + s * 0.02), knee, 15)
            slope(m, TX0, TX1, (TOWER - 0.05, ZC + s * (RIDGE - TOWER + 0.05) / 1.265), knee, 9)
            slope(m, X0 - 1.0, X1 + 1.0, knee, foot, 6)
            with m.on("wood"):
                m.bar(vec(X0 - 1.0, knee[0] - 0.18, knee[1]), vec(X1 + 1.0, knee[0] - 0.18, knee[1]), 0.16, 0.18, TIMBER, RAW, wear=0.5)
            lambrequin(m, vec(X0 - 1.0, 5.36, foot[1]) if s > 0 else vec(X1 + 1.0, 5.36, foot[1]), vec(X1 + 1.0, 5.36, foot[1]) if s > 0 else vec(X0 - 1.0, 5.36, foot[1]))
            for x in (X0 - 1.0, X1 + 1.0):
                p, q = vec(x, RIDGE + 0.05, ZC), vec(x, knee[0] + 0.05, knee[1])
                if (x < -5) == (s > 0):
                    p, q = q, p
                lambrequin(m, p, q)
        with m.on("wood"):
            for x0, x1 in half:
                m.log(vec(x0, RIDGE + 0.03, ZC), vec(x1, RIDGE + 0.03, ZC), 0.11, TIMBER, RAW, 8, 0.01, solid=False)
        # Lantern of the roof: four posts, louvres, a copper bell.
        with m.on("wood"):
            for x in (TX0 + 0.12, TX1 - 0.12):
                for z in (ZC - 1.05, ZC + 1.05):
                    m.bar(vec(x, TOWER - 1.2, z), vec(x, 11.75, z), 0.17, 0.17, TIMBER, RAW, wear=rng.random(), solid=True)
            for y in (TOWER + 0.85, 11.6):
                for z in (ZC - 1.05, ZC + 1.05):
                    m.bar(vec(TX0, y, z), vec(TX1, y, z), 0.12, 0.13, TIMBER, RAW, wear=rng.random())
                for x in (TX0 + 0.12, TX1 - 0.12):
                    if y > 10:
                        m.bar(vec(x, y, ZC - 1.05), vec(x, y, ZC + 1.05), 0.12, 0.13, TIMBER, RAW, wear=rng.random())
            for z in (ZC - 1.05, ZC + 1.05):
                for x in np.arange(TX0 + 0.3, TX1 - 0.2, 0.22):
                    m.bar(vec(x, TOWER - 0.35, z), vec(x, TOWER + 0.8, z), 0.19, 0.035, BOARDS, RAW, up=S, wear=rng.random())
        for z in (ZC - 1.05, ZC + 1.05):
            m.fence(vec(TX0, TOWER, z), vec(TX1, TOWER, z), 0.9)
        m.deck(rect(TX0, ZC - 1.1, TX1, ZC + 1.1).difference(rect(TX0 + 0.1, ZC + 0.05, TX0 + 1.05, ZC + 0.95)), TOWER, along=90, width=0.22, worn=0.0, ragged=0.0, joists=False)
        with m.on("craft"):
            m.lathe(vec(-6.5, 11.62, ZC), [(1.95, 0.0), (1.98, 0.05), (1.70, 0.22), (1.25, 0.55), (0.98, 0.98), (0.74, 1.40), (0.36, 1.72), (0.12, 1.90), (0.10, 2.02)], CUIVRE, METAL, 20)
            m.lathe(vec(-6.5, 11.60, ZC), [(0.0, 0.0), (1.95, 0.0)][::-1], BRUN, PEINT, 20)
            m.lathe(vec(-6.5, 13.60, ZC), [(0.05, 0.0), (0.22, 0.14), (0.27, 0.30), (0.20, 0.46), (0.07, 0.66), (0.0, 0.92)], OR, DORE, 12)
            m.rod([vec(-6.5, 11.5, ZC), vec(-6.5, 11.05, ZC)], 0.02, LAITON, METAL, 5)
            globe(m, vec(-6.5, 10.82, ZC), 0.24, MIEL, 12, 8, 1.15, own=0.8)
        m.lamp(vec(-6.5, 10.7, ZC), 1.3, 9.0)
        # Balustrades.
        for a, b in ((-14.3, -11.18), (-11.18, -8.06), (-8.06, -4.94), (-4.94, -1.82), (-1.82, 1.3)):
            balusters(m, vec(a + 0.09, 0, 8.5), vec(b - 0.09, 0, 8.5), F1)
        balusters(m, vec(-14.3, 0, 16.6), vec(-14.3, 0, 11.8), F1)
        balusters(m, vec(-14.3, 0, 9.4), vec(-14.3, 0, 8.6), F1)
        balusters(m, vec(1.3, 0, 8.6), vec(1.3, 0, 10.4), F1)
        balusters(m, vec(1.3, 0, 11.8), vec(1.3, 0, 16.6), F1)
    m.lamp(vec(-6.5, 1.9, 13.0), 0.9, 7.0)
    for x in (-11.5, -6.5, -1.5):                                  # what the pale stones send back under the porch
        m.lamp(vec(x, 1.3, 7.0), 1.1, 6.5, (1.0, 0.93, 0.80), "day")
    m.lamp(vec(-6.5, 4.7, 12.4), 0.7, 6.0)
    m.lamp(vec(-10.5, 1.7, 17.6), 0.8, 6.0, (0.95, 0.98, 1.0), "day")
    with m.piece("auberge"):
        for h in north[1:5] + north[7:]:
            window(m, vec(X0 + h[0], 0, Z0 - 0.04), E, h[2] - h[0], h[1], h[3], -S, TURQUOISE if h[1] < 3 else ROUGE)
        for h in south[1:]:
            window(m, vec(X0 + h[0], 0, Z1 + 0.04), E, h[2] - h[0], h[1], h[3], S, TURQUOISE if h[1] < 3 else ROUGE)
        for h in west[1:]:
            window(m, vec(X0 - 0.04, 0, Z0 + h[0]), S, h[2] - h[0], h[1], h[3], -E, TURQUOISE if h[1] < 3 else ROUGE, 2 if h[1] > 6 else 3, box=h[1] < 6)
        for h in east[1:]:
            window(m, vec(X1 + 0.04, 0, Z0 + h[0]), S, h[2] - h[0], h[1], h[3], E, TURQUOISE if h[1] < 3 else ROUGE, 2 if h[1] > 6 else 3, box=h[1] < 6)
        with m.on("craft"):
            board(m, "auberge", vec(-6.5, F1 + 0.48, 8.36), -E, UP, 4.2, 0.06)
            for s in (-1, 1):                                        # two halves of a curtain in the doorway
                pass
        u, v = np.meshgrid(np.linspace(0, 1, 23), np.linspace(0, 1, 7), indexing="ij")
        for k in range(4):                                           # short blue curtains: one pushes them with the forehead
            x0 = X0 + 5.36 + k * 0.58
            P = E * (x0 + u * 0.54)[..., None] + UP * (F0 + 2.42 - 0.72 * v)[..., None] + S * (Z0 - 0.02 + 0.035 * np.sin(u * 13 + k) * v)[..., None]
            m.sheet(P, CANVAS, INDIGO, 0.05 + 0.40 * v)
    # Outside stair, on the east end; steps of the two porches.
    with m.piece("auberge"):
        m.flight(vec(2.35, m.ground(2.35, 17.6) + 0.02, 17.6), vec(2.35, F1, 11.9), 1.25, rails=(True, False), step=0.20)
        m.deck(rect(1.35, 10.45, 3.0, 11.95), F1, along=90, width=0.22, worn=0.0, ragged=0.03)
        m.rail([vec(1.5, F1, 10.5), vec(2.95, F1, 10.5), vec(2.95, F1, 11.8)], 0.95, 1.5)
        for x, z in ((2.9, 10.55), (2.9, 11.8)):
            with m.on("wood"):
                m.log(vec(x, -0.3, z), vec(x, F1, z), 0.09, TIMBER, RAW, 7, 0.01)
        for x, z, dz in ((-6.5, 7.15, 1), (-10.4, 19.85, -1), (-1.5, 7.15, 1)):
            m.flight(vec(x, m.ground(x, z) + 0.02, z), vec(x, F0, z + dz * 0.72), 2.2, rails=(False, False), step=0.18)
        lantern_line(m, vec(-14.2, 5.0, 8.2), vec(1.2, 5.0, 8.2), 9, 0.35, 0.5, 4.5, 4)


def inside(m, rng):
    with m.piece("interieur", 60.0, moss=0.1):
        m.flight(vec(-2.1, F0, 16.25), vec(-6.75, F1, 16.25), 1.10, rails=(False, True), step=0.20)
        m.rail([vec(-6.6, F1, 15.45), vec(-2.45, F1, 15.45), vec(-2.45, F1, 16.9)], 0.95, 1.6)
        m.ladder(vec(-9.0, F1, 16.05), vec(-9.0, EAVE - 0.05, 16.55), -S, 0.55)
        m.ladder(vec(-7.05, EAVE - 0.05, 13.75), vec(-7.05, TOWER, 13.98), -S, 0.55)
        # Two rooms upstairs.
        planks(m, W, (-8.2, Z0), (-8.2, 14.6), F1, EAVE - 0.2, [(1.6, F1 - 0.1, 2.5, F1 + 2.0)], skip=0.01)
        planks(m, W, (-4.6, Z0), (-4.6, 14.6), F1, EAVE - 0.2, [(1.6, F1 - 0.1, 2.5, F1 + 2.0)], skip=0.01)
        with m.on("wood"):
            for x, z, d in ((-11.9, 12.4, 0), (-2.0, 12.4, 0), (-0.95, 12.4, 0)):          # box beds
                m.box(vec(x, F1 + 0.28, z), (0.95, 0.10, 2.0), BOARDS, RAW, wear=rng.random())
                for sx in (-0.46, 0.46):
                    m.box(vec(x + sx, F1 + 0.26, z), (0.05, 0.34, 2.05), BOARDS, RAW, wear=rng.random())
                for sz, h in ((-1.0, 0.95), (1.0, 0.55)):
                    m.box(vec(x, F1 + h / 2, z + sz), (0.98, h, 0.05), BOARDS, RAW, wear=rng.random())
                m.collide_box(vec(x, F1 + 0.25, z), E, UP, S, vec(0.48, 0.25, 1.0))
        for k, x in enumerate((-11.9, -2.0, -0.95)):
            u, v = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(-1, 1, 11), indexing="ij")
            P = vec(x, F1 + 0.46, 12.55) + E * (u * 0.47)[..., None] + S * (v * 0.78)[..., None] + UP * (0.05 * (1 - u ** 4) + 0.018 * np.sin(u * 9 + v * 5) - 0.12 * np.abs(u) ** 8)[..., None]
            m.sheet(P, CANVAS, (MADDER, INDIGO, OCHRE)[k], 0.0 * u)
            m.lathe(vec(x - 0.34, F1 + 0.50, 11.62), [(0.0, 0.0), (0.10, 0.02), (0.12, 0.12), (0.12, 0.56), (0.10, 0.66), (0.0, 0.68)], CANVAS, CREAM, 10, axis=E)
        # Desk, keys on their hooks, a rack of slippers, towels.
        with m.on("craft"):
            for k in range(7):
                z = 11.5 + k * 0.31
                m.bar(vec(-3.30, F0 + 0.02, z), vec(-3.30, F0 + 1.0, z), 0.30, 0.03, (TURQUOISE, CREME)[k % 2], PEINT, up=E, wear=0.4 + 0.2 * rng.random())
            m.box(vec(-3.45, F0 + 1.04, 12.43), (0.60, 0.06, 2.35), BRUN, PEINT, wear=0.5)
            m.collide_box(vec(-3.45, F0 + 0.52, 12.43), E, UP, S, vec(0.28, 0.52, 1.15))
            m.lathe(vec(-3.4, F0 + 1.07, 11.6), [(0.09, 0.0), (0.10, 0.02), (0.085, 0.06), (0.03, 0.09), (0.0, 0.10)], LAITON, METAL, 14)
            quad(m, vec(-0.10, F0 + 1.2, 11.4), vec(-0.10, F0 + 1.2, 13.4), vec(-0.10, F0 + 2.1, 13.4), vec(-0.10, F0 + 2.1, 11.4), GRENAT, PEINT, 0.4, True)
            for i in range(6):
                for j in range(2):
                    p = vec(-0.14, F0 + 1.92 - 0.42 * j, 11.6 + i * 0.32)
                    m.rod([p, p - E * 0.05], 0.008, LAITON, METAL, 5)
                    if (i, j) in ((2, 0), (4, 1), (5, 1)):
                        continue
                    m.rod([p - E * 0.03, p - E * 0.03 - UP * 0.13], 0.008, LAITON, METAL, 5)
                    m.lathe(p - E * 0.03 - UP * 0.20, [(0.0, 0.0), (0.028, 0.01), (0.032, 0.035), (0.0, 0.07)], ROUGE, PEINT, 8)
            for k in range(4):
                for j in range(4 - k):
                    m.lathe(vec(-12.7, F0 + 0.55 + k * 0.13, 14.5 + (j + k / 2) * 0.16), [(0.0, 0.0), (0.075, 0.0), (0.078, 0.40), (0.0, 0.40)], (CREME, CIEL, IVOIRE)[(j + k) % 3], PEINT, 12, axis=E)
            # Stove of blue faience, its pipe to the chimney.
            tiles_of = [(vec(-1.2 - 0.45, 0, 13.9), -E, S), (vec(-1.2, 0, 13.9 - 0.45), -S, E), (vec(-1.2 + 0.45, 0, 13.9), E, S), (vec(-1.2, 0, 13.9 + 0.45), S, E)]
            for c, n, u in tiles_of:
                u = u if np.cross(u, UP) @ n > 0 else -u
                tiles(m, rect(-0.45, F0 + 0.12, 0.45, F0 + 1.72).difference(rect(-0.2, F0 + 0.35, 0.2, F0 + 0.75) if n[2] < -0.5 else Polygon()), c, u, UP, AZUR, 2, 0.15)
                tiles(m, rect(-0.48, F0 + 1.72, 0.48, F0 + 1.86), c + n * 0.03, u, UP, OUTREMER, 2, 0.15)
            m.box(vec(-1.2, F0 + 1.86, 13.9), (1.0, 0.05, 1.0), BLEU, EMAIL, wear=0.1)
            m.collide_box(vec(-1.2, F0 + 0.93, 13.9), E, UP, S, vec(0.45, 0.93, 0.45))
            quad(m, vec(-1.4, F0 + 0.35, 13.60), vec(-1.0, F0 + 0.35, 13.60), vec(-1.0, F0 + 0.75, 13.60), vec(-1.4, F0 + 0.75, 13.60), OCRE, PAPIER, 0.9, True)
            m.rod([vec(-1.2, F0 + 1.86, 13.9), vec(-1.2, F0 + 2.4, 13.9), vec(-1.45, F0 + 2.55, 14.65)], 0.075, CUIVRE, METAL, 10)
            # Bunches of herbs drying in the loft.
            for k in range(16):
                x, z = -12.0 + (k % 8) * 0.62, 12.6 + (k // 8) * 1.7
                m.rod([vec(x, EAVE + 1.75, z), vec(x, EAVE + 1.45, z)], 0.006, OCRE, PEINT, 3)
                m.lathe(vec(x, EAVE + 0.95, z), [(0.0, 0.0), (0.12, 0.08), (0.10, 0.25), (0.03, 0.45), (0.05, 0.52)], (SAUGE, VERT, ROSE, OCRE)[k % 4], PEINT, 7)
        with m.on("wood"):
            for z in (12.6, 14.3):
                m.log(vec(-12.6, EAVE + 1.75, z), vec(-7.9, EAVE + 1.75, z), 0.04, TIMBER, RAW, 6, 0.01, solid=False)
    m.lamp(vec(-1.2, F0 + 0.6, 13.1), 0.9, 4.5, (1.0, 0.55, 0.25), "fire")
    m.lamp(vec(-10.0, 4.6, 12.4), 0.5, 4.5)
    m.lamp(vec(-9.5, EAVE + 1.6, 13.4), 0.5, 5.0, (0.95, 0.97, 1.0), "day")
    m.thing("fauteuil", vec(-2.6, F0, 14.9), 215, 0.75)
    m.thing("banc", vec(-9.0, F0, 10.6), 0, 0.9)
    m.thing("tablette", vec(-11.3, F0, 12.6), 90, 0.9)
    m.thing("panier", vec(-12.4, F0, 13.9), 40)
    m.thing("lanterne", vec(-3.5, F0 + 1.07, 13.3), 70)
    m.thing("valise", vec(-4.1, F0, 10.7), 12, 0.8)
    m.thing("chaise", vec(-3.4, F1, 10.9), 200, 0.7)
    m.thing("buffet", vec(-12.6, F1, 14.2), 90, 0.9)
    m.thing("lanterne", vec(-9.0, F1, 11.0), 30)
    m.thing("coffre", vec(-3.2, EAVE - 0.05, 12.6), 12, 0.9)
    m.thing("panier", vec(-4.6, EAVE - 0.05, 14.5), 80)
    m.thing("banc", vec(-3.5, F0, 18.4), 180, 0.9)
    m.thing("fauteuil", vec(-12.6, F0, 18.2), 20, 0.75)


# ---------------------------------------------------------------- water works

def flume(m, rng):
    """Wooden channel on trestles from the spring to the barrel, over the way in."""
    line = [vec(7.75, 5.18, -16.4), vec(-5.4, 4.72, -16.6), vec(-15.5, 4.38, -11.6), vec(-20.6, 3.95, 5.0), vec(-21.7, 3.88, 7.35)]
    with m.piece("canalisation"), m.on("wood"):
        for a, b in zip(line[:-1], line[1:]):
            u = unit(b - a)
            side = unit(np.cross(u, UP))
            D = np.linalg.norm(b - a)
            k = max(1, int(D / 3.2))
            for i in range(k):
                p, q = a + u * D * i / k - u * 0.05, a + u * D * (i + 1) / k + u * 0.05
                m.bar(p - UP * 0.02, q - UP * 0.02, 0.44, 0.05, BOARDS, RAW, wear=rng.random())
                for s in (-1, 1):
                    m.bar(p + side * s * 0.23 + UP * 0.13, q + side * s * 0.23 + UP * 0.13, 0.05, 0.32, BOARDS, RAW, wear=rng.random())
                c = (p + q) / 2
                for s in (-1, 1):
                    m.bar(c + side * s * 0.27 - UP * 0.10, c + side * s * 0.27 + UP * 0.32, 0.06, 0.05, TIMBER, RAW, up=u, wear=rng.random())
                m.bar(c - side * 0.34 - UP * 0.10, c + side * 0.34 - UP * 0.10, 0.08, 0.08, TIMBER, RAW, wear=rng.random())
            m.collide_box((a + b) / 2, u, np.cross(side, u), side, vec(D / 2, 0.05, 0.24))
            v = max(1, int(round(D / 4.4)))
            for i in range(v + 1):
                c = a + u * D * (i / v * 0.96 + 0.02)
                gy = m.ground(c[0], c[2])
                if c[0] > 6 or abs(c[0] + 7.6) < 2.4 and c[2] < -14 or c[1] - gy < 1:
                    continue
                for s in (-1, 1):
                    m.log(vec(*(c + side * s * 0.95)[[0]], gy - 0.3, (c + side * s * 0.95)[2]), c + side * s * 0.25 - UP * 0.14, 0.085, TIMBER, RAW, 7, 0.01)
                m.bar(c - side * 0.45 - UP * 0.18, c + side * 0.45 - UP * 0.18, 0.13, 0.15, TIMBER, RAW, wear=rng.random())
                h = (c[1] + gy) / 2
                m.bar(c * [1, 0, 1] + UP * h - side * 0.72, c * [1, 0, 1] + UP * h + side * 0.72, 0.08, 0.10, TIMBER, RAW, wear=rng.random())
                m.bar(c * [1, 0, 1] + UP * (gy + 0.2) - side * 0.88, c * [1, 0, 1] + UP * h + side * 0.62, 0.06, 0.08, TIMBER, RAW, up=u, wear=rng.random())
                if i % 2:
                    e = c + side * 0.62 - UP * 0.55
                    with m.on("craft"):
                        m.rod([c + side * 0.42 - UP * 0.18, c + side * 0.62 - UP * 0.20, e + UP * 0.2], 0.014, LAITON, METAL, 5)
                        globe(m, e, 0.15, (MIEL, IVOIRE)[i % 4 // 2], 12, 8, 1.15, own=0.6 + 0.3 * rng.random())
                        m.lathe(e + UP * 0.14, [(0.10, 0.0), (0.09, 0.05), (0.03, 0.10), (0.0, 0.11)], LAITON, METAL, 10)
                    m.lamp(e, 0.8, 6.5)
    # What runs in it.
    with m.piece("ruissellement", 90.0, False, gi=False):
        for a, b in zip(line[:-1], line[1:]):
            u = unit(b - a)
            side = unit(np.cross(u, UP)) * 0.205
            D = np.linalg.norm(b - a)
            k = int(D / 1.0) + 2
            t = np.linspace(0, D, k)
            P = np.stack([a + u * s + UP * 0.14 + side * w for s in t for w in (-1, 0, 1)])
            q = (np.arange(k - 1)[:, None] * 3 + np.arange(2)[None]).ravel()
            tri = np.concatenate([np.stack([q, q + 3, q + 4], 1), np.stack([q, q + 4, q + 1], 1)])
            if np.cross(P[tri[0, 1]] - P[tri[0, 0]], P[tri[0, 2]] - P[tri[0, 0]])[1] < 0:
                tri = tri[:, ::-1]
            m.raw("fall", {"pos": P, "nrm": np.broadcast_to(UP, P.shape).copy(), "tan": np.broadcast_to(unit(side), P.shape).copy(), "uv": np.stack([np.tile([-0.2, 0, 0.2], k), np.repeat(t * 0.8, 3)], 1),
                           "col": np.tile([1.0, 0.0, 0.3, 1.0], (len(P), 1)), "tri": tri})
        a = line[-1] + vec(-0.10, 0.12, 0.20)                        # the end of it, into the barrel
        t = np.linspace(0, 1, 9)
        P, U, C = [], [], []
        for s in (-1, -0.3, 0.3, 1):
            P.append(np.stack([a[0] + s * 0.19 - 0.12 * t, a[1] - 0.62 * t ** 1.6, a[2] + 0.42 * t ** 0.8], 1))
            U.append(np.stack([np.full(9, s * 0.2), t * 0.7], 1))
            C.append(np.stack([np.full(9, 1 - abs(s) ** 3), t * 0.3, np.full(9, 0.6), np.full(9, 1.0)], 1))
        q = (np.arange(8)[:, None] * 4 + np.arange(3)[None]).ravel()
        P = np.stack(P, 1).reshape(-1, 3)
        m.raw("fall", {"pos": P, "nrm": np.broadcast_to(unit(vec(0, 0.4, 1)), P.shape).copy(), "tan": np.broadcast_to(E, P.shape).copy(), "uv": np.stack(U, 1).reshape(-1, 2), "col": np.stack(C, 1).reshape(-1, 4),
                       "tri": np.concatenate([np.stack([q, q + 1, q + 5], 1), np.stack([q, q + 5, q + 4], 1)])})
    # Stair and gallery of the spring.
    with m.piece("canalisation"):
        gy = m.ground(18.0, -21.0)
        m.flight(vec(18.0, gy, -21.0), vec(12.6, 5.25, -17.6), 1.3, rails=(True, True), step=0.21)
        a = np.radians(np.linspace(-78, 78, 15))
        poly = Polygon([(9.5 + np.cos(t) * 3.75, -16.5 + np.sin(t) * 3.75) for t in a] + [(9.5 + np.cos(t) * 2.15, -16.5 + np.sin(t) * 2.15) for t in a[::-1]])
        m.deck(poly, 5.25, along=0, width=0.23, worn=0.0, ragged=0.05)
        for t in np.radians((-70, -30, 10, 50, 75)):
            p = vec(9.5 + np.cos(t) * 3.5, 5.15, -16.5 + np.sin(t) * 3.5)
            with m.on("wood"):
                m.log(vec(p[0] + np.cos(t) * 0.4, m.ground(p[0], p[2]) - 0.4, p[2] + np.sin(t) * 0.4), p, 0.10, TIMBER, RAW, 7, 0.01)
        m.rail([vec(9.5 + np.cos(t) * 3.65, 5.25, -16.5 + np.sin(t) * 3.65) for t in np.radians((2, 22, 42, 62, 78))], 0.95, 1.4)
        m.rail([vec(9.5 + np.cos(t) * 3.65, 5.25, -16.5 + np.sin(t) * 3.65) for t in np.radians((-78, -58, -44))], 0.95, 1.4)
    m.climb(vec(5.94, 2.6, -18.09), unit(vec(-0.914, 0, -0.407)), 1.1, 2.7, ivy=False)


def tub(m, rng):
    """Barrel on stilts, for whoever wants the evening to last."""
    c = vec(-22.0, TUB, 9.3)
    with m.piece("tonneau"):
        m.deck(rect(-25.0, 6.2, -17.0, 12.8), TUB, along=0, width=0.24, worn=0.008, ragged=0.08)
        with m.on("wood"):
            for x in (-24.7, -21.0, -17.3):
                for z in (6.5, 9.5, 12.5):
                    m.log(vec(x, m.ground(x, z) - 0.4, z), vec(x, TUB - 0.05, z), 0.12, TIMBER, RAW, 8, 0.01)
                    if z < 12:
                        m.bar(vec(x, TUB - 1.7, z), vec(x, TUB - 0.25, z + 1.5), 0.09, 0.11, TIMBER, RAW, up=E, wear=rng.random())
                m.bar(vec(x, TUB - 0.24, 6.2), vec(x, TUB - 0.24, 12.8), 0.16, 0.20, TIMBER, RAW, wear=rng.random())
            n = 34                                                   # staves
            for k in range(n):
                t = TAU * (k + 0.5) / n
                o = vec(np.cos(t), 0, np.sin(t))
                m.bar(c + o * 1.62, c + o * 1.74 + UP * (1.12 + 0.02 * rng.random()), TAU * 1.70 / n - 0.004, 0.06, BOARDS, RAW, up=o, wear=rng.random())
                m.collide_box(c + o * 1.69 + UP * 0.56, np.cross(UP, o), UP, o, vec(0.17, 0.56, 0.05))
            m.lathe(c + UP * 0.12, [(1.62, 0.0), (0.0, 0.0)], BOARDS, RAW, 24)
            for k in range(10):                                      # bench inside
                t = TAU * (k + 0.5) / 20 + 1.2
                o = vec(np.cos(t), 0, np.sin(t))
                m.box(c + o * 1.32 + UP * 0.52, (0.42, 0.05, 0.42), BOARDS, RAW, x=np.cross(UP, o), wear=rng.random())
        m.slab_solid(ring(c[0], c[2], 1.62, 16), TUB + 0.14, 0.14)
        with m.on("craft"):
            for y, r in ((0.16, 1.70), (0.58, 1.745), (0.98, 1.785)):
                m.lathe(c + UP * y, [(r - 0.02, 0.0), (r + 0.012, 0.0), (r + 0.012, 0.06), (r - 0.02, 0.06)], CUIVRE, METAL, 34)
            board(m, "silence", vec(-17.12, TUB + 1.45, 8.35), S, UP, 1.0)
            m.rod([vec(-17.10, TUB, 8.35), vec(-17.10, TUB + 1.7, 8.35)], 0.03, BRUN, PEINT, 6)
        m.pool(ring(c[0], c[2], 1.64, 26), TUB + 0.95, "tonneau")
        for k in range(3):
            with m.on("wood"):
                m.box(c + vec(1.95 + 0.0 * k, 0.16 + 0.24 * k, -0.9) + E * (0.42 - 0.24 * k), (0.30, 0.06, 0.95), BOARDS, RAW, wear=rng.random())
        m.collide_box(c + vec(2.15, 0.26, -0.9), unit(vec(-0.68, 0.66, 0)), unit(vec(0.66, 0.68, 0)), S, vec(0.45, 0.06, 0.45))
        m.rail([vec(-17.2, TUB, 9.2), vec(-17.2, TUB, 9.35)], 0.95, 1.6)
        m.rail([vec(-17.1, TUB, 11.4), vec(-17.1, TUB, 12.7), vec(-24.9, TUB, 12.7), vec(-24.9, TUB, 6.3), vec(-18.7, TUB, 6.3)], 0.95, 1.8)
        gy = m.ground(-17.8, 2.6)
        m.flight(vec(-17.85, gy + 0.02, 2.6), vec(-17.85, TUB, 6.35), 1.25, rails=(True, True), step=0.2)
        m.flight(vec(-17.05, TUB, 10.4), vec(-14.35, F1, 10.6), 1.2, rails=(True, True), step=0.18)
        # Awning over the towels, a lantern on a crook.
        m.thing("banc", vec(-18.6, TUB, 12.2), 180, 0.9)
        m.thing("panier", vec(-19.7, TUB, 12.2), 40)
        with m.on("wood"):
            m.log(vec(-24.4, TUB, 12.2), vec(-24.3, TUB + 3.3, 12.1), 0.07, TIMBER, RAW, 7, 0.02)
            m.bar(vec(-24.3, TUB + 3.2, 12.1), vec(-22.9, TUB + 3.5, 11.0), 0.07, 0.08, TIMBER, RAW, wear=0.5)
        with m.on("craft"):
            e = vec(-22.95, TUB + 2.95, 11.05)
            m.rod([e + UP * 0.5, e + UP * 0.2], 0.010, LAITON, METAL, 5)
            globe(m, e, 0.24, MIEL, 14, 9, 1.1, own=0.8)
            m.lathe(e + UP * 0.23, [(0.12, 0.0), (0.10, 0.05), (0.03, 0.10), (0.0, 0.11)], LAITON, METAL, 10)
    m.lamp(vec(-22.95, TUB + 2.9, 11.0), 1.3, 8.0)
    m.walk("tonneau", [vec(-17.85, gy, 2.2), vec(-17.85, TUB, 6.6), vec(-19.5, TUB, 7.2)])


def organ(m, rng):
    """Nine copper pipes over a boiler no bigger than a dog: the spring blows in them."""
    pipes = []
    o = vec(4.6, m.ground(4.6, 9.2), 9.2)
    with m.piece("orgue"), m.on("craft"):
        m.box(o + UP * 0.22, (3.3, 0.45, 1.0), BRUN, PEINT, wear=0.5, solid=True)
        m.lathe(o + UP * 0.80 - E * 1.35, [(0.0, 0.0), (0.22, 0.03), (0.36, 0.16), (0.38, 0.4), (0.38, 2.3), (0.36, 2.54), (0.22, 2.67), (0.0, 2.70)], CUIVRE, METAL, 18, axis=E)
        for x in (-0.95, -0.2, 0.55, 1.15):
            m.lathe(o + UP * 0.80 + E * x - E * 0.03, [(0.385, 0.0), (0.40, 0.0), (0.40, 0.06), (0.385, 0.06)], LAITON, METAL, 18, axis=E)
        for x in (-0.9, 0.9):
            m.box(o + E * x + UP * 0.52, (0.12, 0.25, 0.62), FER, METAL, wear=0.4)
        m.collide_box(o + UP * 0.8, E, UP, S, vec(1.4, 0.4, 0.42))
        for k in range(9):
            x = (k - 4) * 0.30
            h = 1.15 + 1.75 * np.cos((k - 3.2) * 0.42) ** 2
            p = o + E * x + UP * 1.10
            m.lathe(p, [(0.030, 0.0), (0.035, 0.12), (0.085, 0.26), (0.085, 0.30), (0.085, h), (0.135, h + 0.20), (0.120, h + 0.20), (0.070, h)], CUIVRE if k % 2 else LAITON, METAL, 14)
            m.box(p + UP * 0.40 - S * 0.075, (0.10, 0.07, 0.03), NOIR, PEINT, wear=0.1)
            pipes.append(p + UP * (h + 0.22))
            m.rod([p - S * 0.42 - UP * 0.42, p - S * 0.30 - UP * 0.30], 0.012, LAITON, METAL, 5)
            globe(m, p - S * 0.44 - UP * 0.44, 0.045, IVOIRE, 8, 6, matter=EMAIL)
        m.bar(o + UP * 1.95 - E * 1.42, o + UP * 1.95 + E * 1.42, 0.05, 0.10, BRUN, PEINT, up=S, wear=0.4)
        for s in (-1, 1):
            m.bar(o + E * s * 1.42 + UP * 0.4, o + E * s * 1.42 + UP * 2.15, 0.09, 0.09, BRUN, PEINT, up=S, wear=0.4)
            globe(m, o + E * s * 1.42 + UP * 2.23, 0.085, OR, 10, 7, matter=DORE)
        # Feed pipe from the last basin, a wheel to open it.
        m.rod([o + E * 1.36 + UP * 0.8, o + E * 1.9 + UP * 0.8, o + E * 2.1 + UP * 0.6, o + E * 2.15 + UP * 0.12, vec(7.4, 0.30, 5.4), vec(7.4, 0.55, 1.9)], 0.07, CUIVRE, METAL, 9)
        w = o + E * 1.75 + UP * 0.98
        m.rod([w - UP * 0.18, w], 0.018, LAITON, METAL, 6)
        m.rod([w + vec(np.cos(t), 0, np.sin(t)) * 0.15 for t in np.linspace(0, TAU, 17)], 0.016, ROUGE, PEINT, 6)
        for t in (0, TAU / 3, TAU * 2 / 3):
            m.rod([w, w + vec(np.cos(t), 0, np.sin(t)) * 0.15], 0.010, ROUGE, PEINT, 5)
    m.plan["pipes"] = pipes


# ---------------------------------------------------------------- plants, lanterns, silhouette

def dressing(m, rng, outlines):
    g = m.on_ground
    whole = shapely.union_all(outlines)
    with m.piece("abords"):
        with m.on("craft"):
            q = g(-8.9, -19.5)
            for s in (-0.9, 0.9):
                m.bar(q + E * s - UP * 0.3, q + E * s + UP * 2.0, 0.10, 0.10, BRUN, PEINT, up=S, wear=0.5)
            board(m, "auberge", q + UP * 1.62 - S * 0.06, -E, UP, 1.9, 0.05)
            # Row of clogs on the edge of the porch.
            for k in range(5):
                for s in (-0.055, 0.055):
                    c = vec(-9.6 + k * 0.34 + s, F0 + 0.03, 7.98)
                    m.lathe(c - S * 0.12, [(0.0, 0.0), (0.035, 0.01), (0.046, 0.07), (0.040, 0.16), (0.034, 0.24), (0.0, 0.26)], (BRUN, OCRE, ROUGE, VERT, BRUN)[k], PEINT, 8, axis=S, squash=0.7)
        # Flat stones from the way in to the porch.
        for k in range(17):
            t = k / 16
            p = g(-9.3 + 0.7 * np.sin(t * 7) + 2.6 * smooth(0.55, 1.0, t), -19 + 25.6 * t)
            m.chunk((p[0], p[1] + 0.02, p[2]), (rng.uniform(0.8, 1.15), 0.16, rng.uniform(0.6, 0.85)), ASHLAR, flat=True, solid=False)
        lantern_line(m, vec(-14.2, 4.9, 8.2), vec(-20.6, 4.6, 6.0), 4, 0.5, 0.5, 5.0, 3)
    # Towels drying between the inn and the spring.
    m.model("linge", g(5.8, 14.2), 20)
    m.thing("seau", g(-7.6, 6.9), 0)
    m.thing("tabouret", vec(-5.8, 0.02, 3.4), 20, 0.7)
    m.thing("panier", vec(-6.6, 0.02, 2.9), 60)
    for name, x, z, d, s in (("roc_a", 13.6, -19.6, 30, 1.5), ("roc_b", 5.9, -20.6, 80, 1.6), ("roc_c", 15.2, -12.4, 10, 1.3), ("roc_d", 1.0, -13.6, 140, 1.1), ("roc_b", -15.4, -17.5, 200, 1.2), ("roc_a", 14.5, 3.6, 110, 0.9), ("roc_c", -13.4, -3.6, 60, 0.7)):
        m.thing(name, g(x, z, -0.15), d, 0.75, s, reach=260.0)
    # Damp ground: ferns, irises, moss flowers; heather and gorse further out.
    for k in range(260):
        x, z = rng.uniform(-10, 16), rng.uniform(-21, 7)
        d = whole.distance(Point(x, z))
        if d < 0.5 or d > 3.2 or -11.2 < x < -7.4 or z > 6.4:
            continue
        m.plant("set", g(x, z), n=UP, name=str(rng.choice(["fern", "fern", "iris", "sedge", "meadowsweet", "celandine", "sorrel", "foxglove"])), s=float(rng.uniform(0.6, 1.15)))
    for k in range(34):
        a, r = rng.uniform(0, TAU), rng.uniform(15, 27)
        x, z = np.cos(a) * r - 2, np.sin(a) * r
        if -16.5 < x < 4.5 and 5.5 < z < 21 or -26 < x < -16 and 1 < z < 14 or -11.5 < x < -4 and z < -10:
            continue
        m.plant("drift", g(x, z), name=str(rng.choice(["heather", "heather", "gorse", "bluebell", "foxglove", "fern", "lupin"])), r=float(rng.uniform(1.4, 2.6)), n=9, lo=0.7, hi=1.25)
    for x, z, s in ((-17.5, -7.0, 1.2), (17.5, -7.5, 1.3), (12.5, 9.0, 1.1), (8.5, 19.0, 1.35), (-17.0, 20.5, 1.2), (-2.0, -24.0, 1.4), (20.0, -15.0, 1.4), (-20.5, -16.0, 1.3), (-26.5, 15.5, 1.1)):
        m.plant("tree", g(x, z), s=s)
    for x, z, s in ((-15.8, 6.6, 0.7), (3.4, 6.9, 0.55), (4.4, 18.8, 0.8), (-16.0, 13.5, 0.8), (13.2, -5.6, 0.7), (-12.8, -12.0, 0.7)):
        m.plant("bush", g(x, z), s=s)
    for x in (-13.6, -9.0, -3.8, 0.6):
        m.plant("drift", g(x, 7.3), name=str(rng.choice(["hydrangea", "lupin", "fern"])), r=0.8, n=4, lo=0.8, hi=1.2)
    for x, w, h in ((-14.3, 0.6, 3.6), (1.3, 0.6, 4.6)):
        m.plant("carpet", vec(x, 2.6, 8.40), n=-S, w=w, h=h)
        m.plant("curtain", vec(x + (0.8 if x < 0 else -0.8), 5.3, 8.40), n=-S, w=1.8, l=0.9)
    for x in np.arange(-12.5, 0.5, 2.3):                              # moss garden on the roof
        for s in (-1, 1):
            if rng.random() < 0.75:
                q = rng.uniform(0.8, 3.2)
                m.plant("garden", vec(x, RIDGE - q * 1.257 + 0.10, ZC + s * q), hx=0.8, hz=0.25, r=0.55)
    for a, b in ((vec(7.0, 5.2, -16.4), vec(-5.4, 4.75, -16.6)), (vec(-5.4, 4.75, -16.6), vec(-15.5, 4.4, -11.6)), (vec(-15.5, 4.4, -11.6), vec(-20.6, 4.0, 5.0))):
        for t in np.linspace(0.08, 0.92, 7):
            m.plant("strand", a + (b - a) * t - UP * 0.1, l=float(rng.uniform(0.4, 1.6)), n=S)


def far(folder):
    q = Place("bains", 6)
    with q.piece("loin"), q.on("craft"):
        for s in (-1, 1):
            quad(q, vec(X0 - 1, RIDGE, ZC), vec(X1 + 1, RIDGE, ZC), vec(X1 + 1, EAVE, ZC + s * 3.5), vec(X0 - 1, EAVE, ZC + s * 3.5), BRUN, PEINT, 0.7, True)
            quad(q, vec(X0 - 1, EAVE, ZC + s * 3.5), vec(X1 + 1, EAVE, ZC + s * 3.5), vec(X1 + 1, 5.36, ZC + s * 5.4), vec(X0 - 1, 5.36, ZC + s * 5.4), BRUN, PEINT, 0.7, True)
        q.box(vec(-6.5, 3.0, ZC), (13.0, 5.8, 7.0), BRUN, PEINT, wear=0.8)
        for x in (X0, X1):
            quad(q, vec(x, EAVE, Z0), vec(x, EAVE, Z1), vec(x, RIDGE, ZC), vec(x, RIDGE, ZC + 0.01), BRUN, PEINT, 0.8, True)
        q.bar(vec(-14.4, F1 + 0.4, 8.5), vec(1.4, F1 + 0.4, 8.5), 0.2, 0.9, CREME, PEINT, wear=0.4)
        q.box(vec(-6.5, 10.2, ZC), (2.2, 3.0, 2.2), BRUN, PEINT, wear=0.6)
        q.lathe(vec(-6.5, 11.62, ZC), [(1.95, 0.0), (1.25, 0.55), (0.74, 1.40), (0.12, 1.90), (0.0, 2.8)], CUIVRE, METAL, 10)
        for x, y in ((-11.2, 1.8), (-9.2, 1.8), (-3.9, 1.8), (-1.8, 1.8), (-8.1, 4.7), (-4.9, 4.7), (-6.5, 1.6)):
            quad(q, vec(x + 0.6, y - 0.6, Z0 - 0.06), vec(x - 0.6, y - 0.6, Z0 - 0.06), vec(x - 0.6, y + 0.6, Z0 - 0.06), vec(x + 0.6, y + 0.6, Z0 - 0.06), MIEL, PAPIER, 0.8, True)
            quad(q, vec(x - 0.6, y - 0.6, Z1 + 0.06), vec(x + 0.6, y - 0.6, Z1 + 0.06), vec(x + 0.6, y + 0.6, Z1 + 0.06), vec(x - 0.6, y + 0.6, Z1 + 0.06), MIEL, PAPIER, 0.8, True)
        globe(q, vec(-6.5, 10.8, ZC), 0.5, MIEL, 8, 6, own=0.8)
        q.lathe(vec(9.5, -0.3, -16.5), [(4.6, 0.0), (3.9, 1.6), (3.1, 3.4), (2.4, 4.8), (2.05, 5.6), (1.8, 5.65), (0.0, 5.5)], OCRE, PEINT, 18)
        for x, z, rx, rz, level, *_ in SPRINGS[1:]:
            q.lathe(vec(x, -0.3, z), [(rx + 0.5, 0.0), (rx + 0.15, level + 0.3), (0.0, level + 0.28)], CREME, PEINT, 16)
        for a, b in ((vec(7.7, 5.2, -16.4), vec(-5.4, 4.8, -16.6)), (vec(-5.4, 4.8, -16.6), vec(-15.5, 4.4, -11.6)), (vec(-15.5, 4.4, -11.6), vec(-20.6, 4.0, 5.0))):
            q.bar(a, b, 0.5, 0.45, BRUN, PEINT, wear=0.8)
            for t in np.linspace(0.1, 0.9, 4):
                p = a + (b - a) * t
                q.bar(vec(p[0], 0, p[2]), p, 0.3, 0.3, BRUN, PEINT, up=S, wear=0.8)
        q.box(vec(-21, TUB, 9.5), (8.0, 0.3, 6.6), BRUN, PEINT, wear=0.8)
        q.lathe(vec(-22, TUB, 9.3), [(1.7, 0.0), (1.8, 1.1), (1.5, 1.0)], BRUN, PEINT, 14)
        for x in (-24.7, -17.3):
            for z in (6.5, 12.5):
                q.bar(vec(x, -0.5, z), vec(x, TUB, z), 0.3, 0.3, BRUN, PEINT, up=S, wear=0.8)
    box = q.pieces["loin"]
    q.parts = box["parts"]
    e = q.merged("craft")
    col = np.stack([(e["layer"] * 8 + 4) / 255, np.full(len(e["pos"]), 0.85), e["wear"], (e["tint"] * 8 + 4) / 255], 1)
    save_raw(folder, "bains_loin", {"craft": {k: e[k] for k in ("pos", "nrm", "tan", "uv", "tri")} | {"col": col}}, lod_over=10 ** 9)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
