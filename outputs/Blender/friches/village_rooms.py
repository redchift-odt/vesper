"""What fills the houses of Le Refuge: masonry shells, openings, hearths, shelves, counters, beds.
Everything here faces +z; use m.at(...) to turn it."""
import math

import numpy as np
import shapely

import village_kit as V
from ruinlib import UP, unit, vec
from village_kit import TAU, Town, cut_of, opening

X, Z = vec(1, 0, 0), vec(0, 0, 1)


def yaw_of(n):
    return math.atan2(n[0], n[2])


def hole(x, y, w, h, arch=0.0, k=None, **more):
    """Opening of a wall: x from its left corner seen from outside, y from the floor of the storey."""
    return dict(x=x, y=y, w=w, h=h, arch=arch, k=k, **more)


KINDS = {"fen_a": (0.95, 1.35, 0), "fen_b": (1.35, 1.35, 0), "arche_a": (1.25, 1.95, 1), "arche_b": (0.80, 1.55, 1), "oculus": (0.90, 0.90, 1)}


def win(x, y, k="fen_a", tint=V.PETROL, shut=None, box=None, box_tint=None, see=False, **more):
    """A shared window: shut = tint of its shutters, box = kind of flowers under it, see = real glass."""
    w, h, a = KINDS[k]
    return dict(x=x, y=y, w=w, h=h, arch=a, k=k, tint=tint, shut=shut, box=box, box_tint=box_tint if box_tint is not None else tint, see=see, **more)


def fit(m, O, U, q, y0, depth=0.15):
    """Put into an opening what it holds."""
    if not q.get("k") or q["k"] == "vitrail":
        return
    O, U = np.asarray(O, float), np.asarray(U, float)
    N = np.cross(U, UP)
    yaw = yaw_of(N)
    p = O + U * q["x"] + UP * (y0 + q["y"]) - N * depth
    k = q["k"]
    if k == "door":
        m.door(p, q["w"], q["h"], q["arch"], q.get("tint", V.MADDER), yaw, q.get("ajar", 0.0), q.get("glazed", False))
        return
    if k == "oculus":
        m.part("oculus", p + UP * 0.45, yaw, q.get("tint", V.PETROL))
        return
    m.part(k + ("@jour" if q.get("see") else ""), p, yaw, q.get("tint", V.PETROL))
    face = O + U * q["x"] + UP * (y0 + q["y"])
    if q.get("shut") is not None:
        for s in (-1, 1):
            # hinged on the jamb, folded back against the wall, never quite flat
            m.part("volet", face + U * s * (q["w"] / 2 + (0.06 if s > 0 else 0.56)) + N * 0.10, yaw + s * 0.05, q["shut"])
    if q.get("box"):
        m.part("jardiniere_" + q["box"], face - UP * 0.30 + N * q.get("out", 0.10), yaw, q["box_tint"])


def shell(m, w, d, h, holes, stone=(V.RUBBLE, V.RAW), inner=None, z0=0.0, t=0.42, quoin=0, y=0.0, foot=0.7, frames=True, dress=0, tops=None):
    """Masonry box with dressed openings. holes: {side: [hole, ...]}, sides 0 front, 1 right, 2 back, 3 left.
    tops = {side: outline above the wall, right to left} for stone gables."""
    for i, (O, U, l) in enumerate(m.sides(w, d, z0)):
        cut = [cut_of(q, y) for q in holes.get(i, [])]
        g = shapely.Polygon([(0, y - foot), (l, y - foot), (l, y + h), *(tops or {}).get(i, []), (0, y + h)])
        m.wall(g.difference(shapely.union_all(cut)) if cut else g, O, U, UP, t, stone, inner, rim=False)
        for q in holes.get(i, []):
            if frames and q.get("stone", True) and not q.get("round"):
                m.surround(O, U, q["x"], y + q["y"], q["w"], q["h"], q["arch"], tint=dress, sill=q["k"] != "door" and q["y"] > 0.3)
            fit(m, O, U, q, y)
    if quoin is not None:
        for sx in (-1, 1):
            for z, sz in ((z0, 1), (z0 - d, -1)):
                m.quoins(sx * w / 2, z, sx, sz, y - 0.2, y + h, quoin)


def frame_storey(m, w, d, y0, y1, holes, infill, wood=V.UMBER, style="arc", inner=None, z0=0.0, tops=None, skip=()):
    """Timber-framed storey, four sides; tops = {side: outline above the wall} for the gables."""
    for i, (O, U, l) in enumerate(m.sides(w, d, z0)):
        if i in skip:
            continue
        hs = holes.get(i, [])
        m.timber(O, U, l, y0, y1, hs, infill, wood, style if i % 2 == 0 or callable(style) else "slant", inner, top=(tops or {}).get(i))
        for q in hs:
            fit(m, O, U, q, y0, 0.09)
        if i:       # wall plate: no daylight between the masonry and the storey it carries
            N = np.cross(U, UP)
            m.beam(O + UP * (y0 - 0.09) - N * 0.10, O + U * l + UP * (y0 - 0.09) - N * 0.10, 0.34, 0.26, wood)


def gable_face(m, w, y, rise, z, wood=V.UMBER, eyes=True, tint=V.PETROL, brow=True, hoist=True, spread=1.05, up=1.15, beams=True):
    """The face of a house: two round windows for eyes, raised brows, a hoist beam for a beak. The panel itself comes with the storey."""
    N = vec(0, 0, 1)
    if eyes:
        for s in (-1, 1):
            m.part("oculus", (s * spread, y + up, z - 0.05), 0.0, tint)
            if brow:
                m.beam((s * 0.34, y + up + 0.62, z + 0.06), (s * (spread + 0.62), y + up + 1.02 - 0.12, z + 0.06), 0.14, 0.16, wood, up=N)
    if beams:
        m.beam((0, y + up + 1.0, z + 0.03), (0, y + rise - 0.3, z + 0.03), 0.17, 0.12, wood, up=N)
        k = up + 0.95
        half = (w / 2) * (1 - k / rise) - 0.05
        if half > 0.4:
            m.beam((-half, y + k, z + 0.03), (half, y + k, z + 0.03), 0.17, 0.12, wood, up=N)
    if hoist:
        q = y + up + 0.22
        m.beam((0, q, z - 0.5), (0, q, z + 0.95), 0.15, 0.17, wood)
        m.beam((0, q - 0.62, z + 0.03), (0, q - 0.1, z + 0.72), 0.10, 0.10, wood)
        m.turned((-0.05, q - 0.14, z + 0.80), [(0.07, 0), (0.085, 0.02), (0.06, 0.05), (0.085, 0.08), (0.07, 0.10)], V.BRASS, V.METAL, 12, axis=vec(1, 0, 0))
        m.rope((0, q - 0.2, z + 0.80), (0, q - 1.35, z + 0.80), 0, 0.012, 3)
        m.turned((0, q - 1.5, z + 0.80), [(0.001, 0), (0.05, 0.03), (0.045, 0.11), (0.02, 0.15)], V.IRON, V.METAL, 8)


def gable_top(l, y1, rise, sag=0.0):
    """Outline of a gable above the wall, from right to left (see Town.timber)."""
    k = (rise - 0.10) / (l / 2)
    return [(l, y1 + 0.02), (l / 2, y1 + rise - 0.12)] if k > 0 else []


def eyes(l, y0, y1, spread=1.05, up=1.15):
    """Holes of the two round windows of a gable; gable_face() puts the windows in."""
    return [dict(x=l / 2 + s * spread, y=y1 - y0 + up - 0.45, w=0.90, h=0.90, arch=1.0, k=None, round=True) for s in (-1, 1)]


# ---------------------------------------------------------------- inside

def boards(m, x0, x1, z0, z1, y, layer=V.PARQUET, tint=V.RAW, t=0.14, holes=()):
    """Floor of a room (top at y)."""
    m.rect_floor(x0, x1, z0, z1, y, t, (layer, tint), None, holes, surf="wood", grid=1.0)


def ceiling(m, x0, x1, z0, z1, y, step=0.95, wood=V.UMBER, plate=(V.PLANK, V.UMBER), holes=(), solid=False, big=True):
    """Boards and beams seen from below: underside of the boards at y."""
    with m.into("wood"):
        g = shapely.box(x0, z0, x1, z1)
        for h in holes:
            g = g.difference(shapely.box(h[0], h[2], h[1], h[3]))
        m.wall(g, (0, y, 0), (1, 0, 0), (0, 0, 1), 0.05, plate, solid=solid, rim=bool(holes))
        if big:
            n = max(1, round((x1 - x0) / 3.2))
            for i in range(1, n):
                x = x0 + (x1 - x0) * i / n
                m.beam((x, y - 0.24, z0), (x, y - 0.24, z1), 0.24, 0.26, wood)
        n = max(2, round((z1 - z0) / step))
        for i in range(n):
            z = z0 + (z1 - z0) * (i + 0.5) / n
            if not any(h[2] - 0.05 < z < h[3] + 0.05 for h in holes):
                m.beam((x0, y - 0.07, z), (x1, y - 0.07, z), 0.12, 0.14, wood)


def panelling(m, x0, x1, z, h=1.15, tint=V.PETROL, y=0.0, gaps=()):
    """Painted boards along a wall whose inner face is at z, room towards +z."""
    with m.into("wood"):
        n = max(1, round((x1 - x0) / 0.34))
        for i in range(n):
            a = x0 + (x1 - x0) * (i + 0.5) / n
            if any(g0 < a < g1 for g0, g1 in gaps):
                continue
            m.cube((a, y + h / 2, z + 0.012), ((x1 - x0) / n - 0.008, h, 0.024), V.PAINT, tint, bevel=0.008, grain=1)
        spans, a = [], x0
        for g0, g1 in sorted(gaps):
            spans.append((a, g0))
            a = g1
        for a, b in spans + [(a, x1)]:
            if b - a > 0.1:
                m.beam((a, y + h + 0.02, z + 0.03), (b, y + h + 0.02, z + 0.03), 0.07, 0.05, tint, V.PAINT, jitter=0)
                m.beam((a, y + 0.07, z + 0.03), (b, y + 0.07, z + 0.03), 0.045, 0.14, tint, V.PAINT, jitter=0)


COVERS = (V.MADDER, V.FIR, V.NIGHT, V.UMBER, V.PLUM, V.HONEY, V.PETROL, V.RUST, V.INK, V.INDIGO)


def books(m, x0, x1, y, z, depth=0.20, full=0.9, tall=0.30):
    """A row of books standing at height y, backs at z facing +z."""
    r = m.rng
    x = x0 + 0.01
    last = (0.0, z - 1.0)                                # height and front of the book on the left
    with m.into("wood"):
        while x < x1 - 0.06:
            if r.random() > full:
                x += r.uniform(0.06, 0.22)
                if r.random() < 0.4 and x < x1 - 0.32:       # a few lying flat
                    for k in range(int(r.integers(2, 5))):
                        w = r.uniform(0.20, 0.26)
                        m.cube((x + 0.14, y + 0.02 + k * 0.036, z - depth / 2), (w, 0.032, r.uniform(0.15, 0.19)), V.LEATHER, int(r.choice(COVERS)), bevel=0.004, plain=True, grain=0, x=unit(vec(1, 0, r.uniform(-0.2, 0.2))))
                    x += 0.32
                last = (0.0, z - 1.0)
                continue
            w, h, d = r.uniform(0.024, 0.058), tall * r.uniform(0.66, 1.0), depth * r.uniform(0.72, 0.95)
            inset = r.uniform(0.0, 0.025)
            # Back, top and both boards; what the shelf hides is not made.
            f, b, cover = z - inset, z - inset - d, int(r.choice(COVERS))
            left = h > last[0] + 0.004 or f > last[1] + 0.006
            last = (h, f)
            for p, n in (([(x, y, f), (x + w, y, f), (x + w, y + h, f), (x, y + h, f)], Z), ([(x, y + h, f), (x + w, y + h, f), (x + w, y + h, b), (x, y + h, b)], UP),
                         ([(x, y, b), (x, y, f), (x, y + h, f), (x, y + h, b)], -X), ([(x + w, y, f), (x + w, y, b), (x + w, y + h, b), (x + w, y + h, f)], X)):
                if n[0] < 0 and not left:
                    continue
                m.add(p, n, [[0, 0], [w, 0], [w, h], [0, h]], V.PAPER if n is UP else V.LEATHER, [[0, 1, 2], [0, 2, 3]], 0.5, V.CREAM if n is UP else cover, tan=X)
            k = int(r.integers(0, 32))
            m.card((x + w / 2, y + h / 2, z - inset + 0.0015), w * 0.96, h * 0.97, (0, 0, 1), (4 + k * 0.125, 0, 0.125, 2), V.PAPER)
            x += w + 0.001


def shelves(m, w, h, rows, depth=0.30, wood=V.UMBER, full=0.92, base=0.0, things=0.0, crown=True, tint=None, solid=True):
    """Bookcase standing at the origin, back at z = 0, open towards +z."""
    layer, tint = (V.OAK, wood) if tint is None else (V.PAINT, tint)
    r = m.rng
    with m.into("wood"):
        m.cube((0, base + h / 2, 0.012), (w, h, 0.024), layer, tint, bevel=0.003, grain=1)
        bays = max(1, round(w / 1.15))
        for i in range(bays + 1):
            x = -w / 2 + w * i / bays
            m.cube((x, base + h / 2, depth / 2), (0.05, h, depth), layer, tint, bevel=0.008, grain=1)
        for j in range(rows + 1):
            y = base + 0.08 + (h - 0.12) * j / rows
            m.cube((0, y, depth / 2 - 0.01), (w, 0.035, depth - 0.02), layer, tint, bevel=0.006, grain=0)
        if crown:
            m.cube((0, base + h + 0.03, depth / 2 + 0.02), (w + 0.12, 0.08, depth + 0.10), layer, tint, bevel=0.02, grain=0)
        if base < 0.1:
            m.cube((0, base + 0.05, depth / 2 + 0.01), (w + 0.03, 0.10, depth), layer, tint, bevel=0.01, grain=0)
    step = (h - 0.12) / rows
    for i in range(bays):
        a, b = -w / 2 + w * i / bays + 0.03, -w / 2 + w * (i + 1) / bays - 0.03
        for j in range(rows):
            y = base + 0.10 + step * j
            if r.random() < things:
                jars(m, a, b, y, depth * 0.5, step - 0.08)
            else:
                books(m, a, b, y, depth - 0.03, depth - 0.07, full, min(0.33, step - 0.05))
    if solid:
        m.collide_box(vec(0, base + h / 2, depth / 2), vec(1, 0, 0), UP, vec(0, 0, 1), vec(w / 2, h / 2, depth / 2))


def jars(m, x0, x1, y, z, room=0.3, tints=(V.CLAY, V.CELADON, V.IVORY, V.HONEY, V.PETROL)):
    """Turned pots, jars and bottles in a row."""
    r = m.rng
    x = x0 + 0.08
    with m.into("wood"):
        while x < x1 - 0.06:
            s, h = r.uniform(0.045, 0.075), min(room, r.uniform(0.13, 0.26))
            t = int(r.choice(tints))
            if r.random() < 0.3:
                prof = [(s * 0.9, 0), (s, 0.02), (s, h * 0.55), (s * 0.35, h * 0.72), (s * 0.3, h * 0.95), (s * 0.4, h)]
            else:
                prof = [(s * 0.7, 0), (s, h * 0.25), (s * 1.02, h * 0.6), (s * 0.7, h * 0.82), (s * 0.8, h * 0.88), (s * 0.78, h * 0.93), (0.001, h * 0.95)]
            m.turned((x, y, z + r.uniform(-0.03, 0.03)), prof, t, V.LIME if t != V.HONEY else V.METAL, 10)
            x += s * 2 + r.uniform(0.02, 0.08)


def hearth(m, w=2.0, h=1.35, depth=0.75, top=3.0, tint=0, fire=True, mantel=V.UMBER, layer=V.STONE):
    """Great fireplace against a wall at z = 0: jambs, oak mantel, sloping hood, embers."""
    with m.into("wood"):
        for s in (-1, 1):
            for j in range(4):
                m.stone((s * (w / 2 + 0.18), h / 4 * (j + 0.5), depth / 2), (0.36, h / 4 - 0.01, depth), tint, layer)
        m.cube((0, h + 0.13, depth * 0.55), (w + 0.95, 0.28, depth * 1.1 + 0.14), V.OAK, mantel, bevel=0.03, jitter=0.01, grain=0)
        P = [vec(x * a, y, z) for x in (-1, 1) for y, a, zz in ((h + 0.27, w / 2 + 0.34, depth), (top, w / 4 + 0.1, depth * 0.55)) for z in (0.0, zz)]
        m.hexa(P, V.LIME, V.CREAM, 0.03)
        m.cube((0, 0.03, depth * 0.62), (w + 1.0, 0.10, depth * 1.7), V.STONE, tint, bevel=0.02, grain=0)
        m.wall(shapely.box(-w / 2, 0, w / 2, h), (0, 0, 0.03), (1, 0, 0), UP, 0.02, (V.BRICK, V.SOOT), solid=False, rim=False)
        for k in range(5):
            a = m.rng.uniform(-0.5, 0.5)
            m.log((-0.45 + a * 0.3, 0.14 + 0.07 * (k % 3), 0.20 + 0.10 * (k % 3)), (0.45 + a * 0.3, 0.16 + 0.06 * ((k + 1) % 3), 0.30 + 0.08 * (k % 2)), 0.06, V.OAK, V.SOOT, 7, 0.02, False)
        for s in (-1, 1):
            m.turned((s * 0.52, 0.08, 0.55), [(0.05, 0), (0.02, 0.05), (0.018, 0.34), (0.045, 0.38), (0.03, 0.44), (0.001, 0.46)], V.IRON, V.METAL, 8)
            m.beam((s * 0.52, 0.16, 0.12), (s * 0.52, 0.16, 0.56), 0.03, 0.04, V.IRON, V.METAL, jitter=0)
    m.collide_box(vec(0, top / 2, depth * 0.3), vec(1, 0, 0), UP, vec(0, 0, 1), vec(w / 2 + 0.36, top / 2, depth * 0.35))
    if fire:
        m.note("marks", kind="feu", p=vec(0, 0.16, 0.32), s=0.95)
        m.lamp((0, 0.75, depth + 0.35), 2.2, True, "feu")


def counter(m, w, h=1.02, depth=0.62, tint=V.MADDER, top=V.UMBER, solid=True):
    """Shop counter: panelled front towards +z, thick oak top."""
    with m.into("wood"):
        n = max(2, round(w / 0.62))
        m.cube((0, h / 2, 0), (w - 0.06, h, depth - 0.10), V.PAINT, tint, bevel=0.01, grain=1)
        for i in range(n):
            x = -w / 2 + w * (i + 0.5) / n
            m.cube((x, h * 0.50, depth / 2 - 0.035), (w / n - 0.10, h * 0.66, 0.03), V.PAINT, tint, bevel=0.012, grain=1)
        for i in range(n + 1):
            m.cube((-w / 2 + 0.03 + (w - 0.06) * i / n, h / 2, depth / 2 - 0.03), (0.07, h, 0.05), V.OAK, top, bevel=0.01, grain=1)
        m.cube((0, h + 0.03, 0.02), (w + 0.10, 0.07, depth + 0.12), V.OAK, top, bevel=0.022, jitter=0.004, grain=0)
        m.cube((0, 0.07, depth / 2 - 0.01), (w, 0.14, 0.05), V.OAK, top, bevel=0.01, grain=0)
        m.tube([(-w / 2 + 0.1, 0.24, depth / 2 + 0.12), (w / 2 - 0.1, 0.24, depth / 2 + 0.12)], 0.02, V.BRASS, sides=7)
    if solid:
        m.collide_box(vec(0, h / 2, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(w / 2, h / 2 + 0.03, depth / 2))


def bench(m, w, p=(0, 0, 0), yaw=0.0, tint=V.UMBER, surf="wood", back=False):
    with m.at(p, yaw), m.into(surf):
        m.cube((0, 0.44, 0), (w, 0.055, 0.34), V.OAK, tint, bevel=0.016, jitter=0.005, grain=0)
        for s in (-1, 1):
            m.cube((s * (w / 2 - 0.22), 0.21, 0), (0.06, 0.42, 0.28), V.OAK, tint, bevel=0.012, grain=1)
        m.beam((-w / 2 + 0.2, 0.30, 0), (w / 2 - 0.2, 0.30, 0), 0.05, 0.09, tint)
        if back:
            for y in (0.68, 0.90):
                m.cube((0, y, -0.17), (w, 0.13, 0.03), V.OAK, tint, bevel=0.01, grain=0)
            for s in (-1, 1):
                m.beam((s * (w / 2 - 0.15), 0.40, -0.15), (s * (w / 2 - 0.15), 0.98, -0.20), 0.06, 0.05, tint)
        m.collide_box(vec(0, 0.23, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(w / 2, 0.23, 0.16))


def cushion(m, c, size=(0.42, 0.12, 0.42), layer=V.FELT, tint=V.MADDER, surf="wood"):
    n = 9
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing="ij")
    puff = np.sqrt(np.clip((1 - u ** 4) * (1 - v ** 4), 0, 1))
    for s in (1, -1):
        P = np.stack([u * size[0] / 2 * (1 - 0.06 * v * v), s * puff * size[1] / 2, v * size[2] / 2 * (1 - 0.06 * u * u)], -1) + np.asarray(c, float)
        m.sheet(P if s > 0 else P[::-1], layer, tint, 0.0, surf=surf)


def rug(m, c, w, l, yaw=0.0, layer=V.KILIM, tint=V.RAW, surf="wood"):
    with m.at(c, yaw):
        n = 7
        u, v = np.meshgrid(np.linspace(-0.5, 0.5, n), np.linspace(-0.5, 0.5, n), indexing="ij")
        P = np.stack([u * w, 0.012 + 0.004 * np.sin(u * 9 + v * 5), v * l], -1)
        uv = np.stack([(u + 0.5) * w / 1.6, (v + 0.5) * l / 1.6], -1) if layer == V.KILIM else None
        m.sheet(P[::-1], layer, tint, 0.0, uv, surf=surf)
        for s in (-1, 1):
            for x in np.linspace(-w / 2 + 0.02, w / 2 - 0.02, int(w / 0.05)):
                m.quad([(x - 0.012, 0.008, s * l / 2), (x + 0.012, 0.008, s * l / 2), (x + 0.012, 0.006, s * (l / 2 + 0.07)), (x - 0.012, 0.006, s * (l / 2 + 0.07))][::s], surf, V.LINEN, V.FLAX)


def bed(m, w=1.05, l=2.0, frame=V.UMBER, quilt=(V.TWEED, V.RAW), sheet_tint=V.CHALK, alcove=True, curtain=V.MADDER):
    """Box bed: head at x = -l/2, along x, back wall at z = 0."""
    with m.into("wood"):
        for x in (-l / 2, l / 2):
            m.cube((x, 0.45, w / 2), (0.07, 0.9 if x < 0 else 0.7, w), V.OAK, frame, bevel=0.015, grain=1)
        m.cube((0, 0.30, w - 0.03), (l, 0.26, 0.05), V.OAK, frame, bevel=0.012, grain=0)
        m.cube((0, 0.40, w / 2), (l - 0.10, 0.22, w - 0.10), V.LINEN, sheet_tint, bevel=0.06)
        cushion(m, (-l / 2 + 0.30, 0.58, w / 2), (0.40, 0.16, w * 0.72), V.LINEN, V.IVORY)
        n = 11
        u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n), indexing="ij")
        P = np.stack([-l * 0.18 + u * l * 0.66, 0.535 + 0.02 * np.sin(u * 11 + v * 5) - 0.30 * np.clip(v - 0.86, 0, 1) / 0.14, 0.05 + v * (w + 0.02)], -1)
        m.sheet(P[::-1], quilt[0], quilt[1], 0.0, surf="wood")        # right side up
        if alcove:
            for x in (-l / 2, l / 2):
                m.beam((x, 0, w), (x, 2.05, w), 0.09, 0.09, frame)
            m.cube((0, 2.08, w / 2), (l + 0.14, 0.07, w + 0.1), V.OAK, frame, bevel=0.015, grain=0)
            for x, s in ((-l / 2 + 0.05, 1), (l / 2 - 0.05, -1)):
                k = np.linspace(0, 1, 13)
                Q = np.array([[(x + s * a * 0.34, 2.03 - b * 1.72, w + 0.02 + 0.045 * math.sin(a * 20) * (0.4 + 0.6 * b)) for b in np.linspace(0, 1, 7)] for a in k])
                m.sheet(Q, V.FELT, curtain, 0.0, surf="cloth")
    m.collide_box(vec(0, 0.3, w / 2), vec(1, 0, 0), UP, vec(0, 0, 1), vec(l / 2, 0.3, w / 2))


def picture(m, c, w, h, n, cell, frame=V.HONEY, surf="wood", sheet=V.PAPER):
    """Framed picture from a painted sheet, hung on a wall."""
    n = unit(np.asarray(n, float))
    x = unit(np.cross(UP, n))
    c = np.asarray(c, float)
    with m.into(surf):
        m.card(c + n * 0.012, w, h, n, cell, sheet)
        for s in (-1, 1):
            m.beam(c + x * s * (w / 2) - UP * (h / 2 + 0.02) + n * 0.012, c + x * s * (w / 2) + UP * (h / 2 + 0.02) + n * 0.012, 0.045, 0.03, frame, up=n, jitter=0)
            m.beam(c - x * (w / 2 + 0.02) + UP * s * (h / 2) + n * 0.012, c + x * (w / 2 + 0.02) + UP * s * (h / 2) + n * 0.012, 0.045, 0.03, frame, up=n, jitter=0)


def shopfront(m, O, U, cx, y0, w, h, tint=V.PETROL, deep=0.95, wall=V.CREAM, shelf=True, goods=None, awning=None, lampy=True):
    """Deep display window of a house one does not enter: real glass, real shelves, a lamp inside.
    The opening itself must already be cut in the wall (hole(..., k=None))."""
    O, U = np.asarray(O, float), np.asarray(U, float)
    N = np.cross(U, UP)
    with m.at(O + U * cx + UP * y0, yaw_of(N)):
        with m.into("wood"):
            m.wall(shapely.box(-w / 2, 0, w / 2, h), (0, 0, -deep), (1, 0, 0), UP, 0.03, (V.LIME, wall), solid=False, rim=False)
            for s in (-1, 1):
                m.wall(shapely.box(0, 0, deep, h), (s * w / 2, 0, -deep if s > 0 else 0), (0, 0, 1) if s > 0 else (0, 0, -1), UP, 0.03, (V.PAINT, tint), solid=False, rim=False)
            m.cube((0, -0.02, -deep / 2), (w, 0.05, deep), V.OAK, V.UMBER, bevel=0.01, grain=0)
            m.cube((0, h + 0.02, -deep / 2), (w, 0.05, deep), V.OAK, V.UMBER, bevel=0.01, grain=0)
            if shelf:
                for k, y in enumerate((h * 0.42, h * 0.72)):
                    m.cube((0, y, -deep + 0.16), (w - 0.06, 0.03, 0.28), V.OAK, V.UMBER, bevel=0.006, grain=0)
        n = max(2, round(w / 0.62))
        for i in range(n + 1):
            x = -w / 2 + w * i / n
            m.beam((x, 0, -0.10), (x, h, -0.10), 0.055 if 0 < i < n else 0.10, 0.08, tint, V.PAINT, up=N * 0 + vec(0, 0, 1), jitter=0)
        for y, t in ((0.04, 0.12), (h - 0.05, 0.12), (h * 0.78, 0.04)):
            m.beam((-w / 2, y, -0.10), (w / 2, y, -0.10), t, 0.08, tint, V.PAINT, up=vec(0, 0, 1), jitter=0)
        m.quad([(-w / 2, 0.05, -0.11), (w / 2, 0.05, -0.11), (w / 2, h - 0.05, -0.11), (-w / 2, h - 0.05, -0.11)], "glass")
        m.collide_box(vec(0, h / 2, -0.10), vec(1, 0, 0), UP, vec(0, 0, 1), vec(w / 2, h / 2, 0.05))
        if goods:
            goods(m, w, h, deep)
        if lampy:
            m.lamp((0, h - 0.35, -deep * 0.5), 1.3, True)
            m.part("lanterne@dedans", (0, h, -deep * 0.5), 0.0, s=0.75)
        if awning is not None:
            canopy(m, w + 0.5, h + 0.42, 1.25, awning)


def canopy(m, w, y, reach, tint, drop=0.52, stripe=V.CHALK, z=0.02):
    """Striped awning on two iron arms, scalloped edge; its back edge at height y on the wall (z)."""
    n = max(6, int(round(w / 0.32)))
    for i in range(n):
        x0, x1 = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
        P = np.array([[(x, y - drop * t - 0.05 * math.sin(t * math.pi), z + reach * t) for t in np.linspace(0, 1, 5)] for x in np.linspace(x0, x1, 3)])
        m.sheet(P, V.LINEN, tint if i % 2 else stripe, np.linspace(0, 0.35, 5)[None, :] * np.ones((3, 1)))
        q = np.linspace(0, math.pi, 5)
        S = np.array([[(x0 + (x1 - x0) * a, y - drop - b * (0.10 + 0.09 * math.sin(a * math.pi)), z + reach + 0.004) for b in (0, 1)] for a in np.linspace(0, 1, 5)])
        m.sheet(S, V.LINEN, tint if i % 2 else stripe, np.array([0.35, 0.8])[None, :] * np.ones((5, 1)))
    for s in (-1, 1):
        m.tube([(s * (w / 2 - 0.05), y - drop - 0.45, z), (s * (w / 2 - 0.05), y - drop - 0.02, z + reach - 0.03)], 0.014, V.IRON, sides=5)
    m.tube([(-w / 2, y - drop, z + reach), (w / 2, y - drop, z + reach)], 0.016, V.IRON, sides=5)
    # One can stand on it for a second, it holds.
    m.collide([[(-w / 2, y, z), (w / 2, y, z), (w / 2, y - drop, z + reach)], [(-w / 2, y, z), (w / 2, y - drop, z + reach), (-w / 2, y - drop, z + reach)]])


def step_stone(m, x, z, w=1.5, y=0.0, h=0.10, d=0.55):
    """Worn threshold."""
    m.stone((x, y + h / 2 - 0.02, z), (w, h + 0.04, d), 0, bevel=0.03, solid=True)


def table(m, w, d, h=0.78, tint=V.UMBER, p=(0, 0, 0), yaw=0.0, surf="wood", top=0.06):
    with m.at(p, yaw), m.into(surf):
        n = max(2, round(d / 0.2))
        for i in range(n):
            m.cube((0, h - top / 2, -d / 2 + d * (i + 0.5) / n), (w, top, d / n - 0.004), V.OAK, tint, bevel=0.012, jitter=0.003, grain=0)
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.cube((sx * (w / 2 - 0.12), (h - top) / 2, sz * (d / 2 - 0.10)), (0.09, h - top, 0.09), V.OAK, tint, bevel=0.014, grain=1)
            m.beam((sx * (w / 2 - 0.12), h - top - 0.07, -d / 2 + 0.1), (sx * (w / 2 - 0.12), h - top - 0.07, d / 2 - 0.1), 0.04, 0.12, tint)
        m.beam((-w / 2 + 0.12, 0.2, 0), (w / 2 - 0.12, 0.2, 0), 0.06, 0.08, tint)
        m.collide_box(vec(0, h / 2, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(w / 2, h / 2, d / 2))


def dried_herbs(m, x0, x1, y, z, count=9):
    """Bunches of herbs hung upside down from a pole."""
    r = m.rng
    m.tube([(x0, y, z), (x1, y, z)], 0.018, V.UMBER, V.OAK, 6)
    for i in range(count):
        x = x0 + (x1 - x0) * (i + 0.5) / count
        tint, bloom = ((V.CELADON, V.PLUM), (V.LEAFY, V.SAFFRON), (V.FIR, V.CHALK), (V.HONEY, V.MADDER))[i % 4]
        k = 26
        t = r.random(k)
        a = r.uniform(0, TAU, k)
        l = r.uniform(0.30, 0.46)
        p = np.stack([x + np.cos(a) * 0.085 * t, y - 0.08 - t * l, z + np.sin(a) * 0.085 * t], 1)
        m.leaves(p, np.stack([np.cos(a), -0.4 + 0 * a, np.sin(a)], 1), np.where(t > 0.72, bloom, tint), 0.075, 0.25, slim=0.45)
        m.tube([(x, y, z), (x, y - 0.10, z)], 0.006, V.FLAX, V.LINEN, 4)
