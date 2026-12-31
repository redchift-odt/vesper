"""La Chapelle verte: a small roofless nave given back to the forest. Three windows still hold their glass
and lay it, in light, on the moss.

    python wilds_chapelle.py <raw folder> [piece ...]

Frame: the choir looks east (+x), the porch opens west.
"""
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box as rect

from camp_models import BOARDS, RAW, TIMBER
from ruinlib import ASHLAR, MOSS, RENDER, RUST, UP, Collapse, _polys, noise, smooth, unit, vec
from ruins_models import IRON, SAGE, arch
from wilds_kit import TAU
from wilds_place import Place

FLOOR = 0.24
W, X0, X1 = 3.7, -8.2, 6.4                # half width inside, west and east ends of the nave
T, H = 0.85, 7.2                          # walls: thickness, height
GABLE = 12.4


def lancet(c, w, y0, y1):
    """Pointed window: centre, width, sill, apex."""
    h = w * 0.98
    a = np.linspace(0, np.pi / 3, 7)
    r = w
    left = [(c + w / 2 - r * np.cos(t), y1 - h * 0.885 + r * np.sin(t)) for t in a]
    right = [(c - w / 2 + r * np.cos(t), y1 - h * 0.885 + r * np.sin(t)) for t in a[::-1]]
    return Polygon([(c - w / 2, y0), *left, *right[1:], (c + w / 2, y0)]).buffer(0)


def glazing(win, seed, scene):
    """Cuts a window into pieces of coloured glass between leads. scene(x, y in 0..1, random) -> colour or None."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = win.bounds
    w, h = x1 - x0, y1 - y0
    pts = []
    step = 0.20
    for j in range(int(h / step) + 2):
        for i in range(int(w / step) + 2):
            pts.append((x0 + (i + 0.5 * (j % 2) + rng.uniform(-0.34, 0.34)) * step, y0 + (j + rng.uniform(-0.36, 0.36)) * step * 1.25))
    cells = shapely.voronoi_polygons(MultiPoint(pts), extend_to=win)
    frame = win.boundary.buffer(0.045)
    inner = win.difference(frame)
    out = []
    for c in cells.geoms:
        for g in _polys(c.intersection(inner).buffer(-0.011, join_style=2)):
            if g.area < 0.0012:
                continue
            p = g.representative_point()
            color = scene((p.x - x0) / w, (p.y - y0) / h, rng)
            if color is not None:
                out.append((g, np.clip(np.array(color) * rng.uniform(0.75, 1.2), 0.01, 1.0)))
    leads = win.difference(shapely.union_all([g for g, _ in out])) if out else frame
    return out, leads


def hill(u, v, rng):
    """A great tree against the setting sun, over a river."""
    if rng.random() < 0.07 * (1 + 2 * (v > 0.75)):
        return None
    d = np.hypot((u - 0.5) * 0.9, (v - 0.62) * 2.1)
    if v < 0.16:
        return (0.05, 0.22, 0.52) if rng.random() < 0.7 else (0.10, 0.46, 0.62)
    if abs(u - 0.5 - 0.10 * np.sin(v * 9)) < 0.11 * (1.15 - v) + 0.02 and v < 0.62:
        return (0.42, 0.15, 0.04)
    if d < 0.40 and v > 0.36:
        return [(0.10, 0.42, 0.10), (0.30, 0.52, 0.08), (0.04, 0.30, 0.16), (0.62, 0.55, 0.08)][rng.integers(4)]
    if v < 0.30:
        return (0.14, 0.34, 0.10) if rng.random() < 0.6 else (0.40, 0.36, 0.07)
    if v > 0.82:
        return (0.70, 0.10, 0.06) if rng.random() < 0.4 else (0.10, 0.12, 0.50)
    return [(0.88, 0.48, 0.08), (0.85, 0.28, 0.06), (0.92, 0.68, 0.22)][rng.integers(3)]


def beast(u, v, rng):
    """A horned beast lying at the foot of a night sky."""
    if rng.random() < 0.09:
        return None
    if v < 0.36 and (u - 0.45) ** 2 / 0.16 + (v - 0.17) ** 2 / 0.026 < 1:
        return [(0.48, 0.20, 0.05), (0.58, 0.30, 0.08), (0.36, 0.12, 0.05)][rng.integers(3)]
    if abs(np.hypot((u - 0.66) * 0.9, (v - 0.42) * 1.8) - 0.20) < 0.05 and v > 0.30:
        return (0.92, 0.80, 0.42)
    if v < 0.24:
        return (0.08, 0.32, 0.12)
    if np.hypot((u - 0.32) * 0.9, (v - 0.78) * 2.2) < 0.17:
        return (0.92, 0.86, 0.62)
    return [(0.06, 0.10, 0.46), (0.05, 0.20, 0.50), (0.16, 0.08, 0.42), (0.07, 0.30, 0.46)][rng.integers(4)]


def flood(u, v, rng):
    """Water rising round a small house, a hand of light above."""
    if rng.random() < 0.20 + 0.5 * (v > 0.55) * (u > 0.45):
        return None
    if v < 0.40 + 0.05 * np.sin(u * 12):
        return [(0.04, 0.26, 0.50), (0.06, 0.40, 0.52), (0.05, 0.16, 0.40)][rng.integers(3)]
    if abs(u - 0.5) < 0.22 and v < 0.60:
        return (0.72, 0.14, 0.07) if v > 0.50 else (0.80, 0.62, 0.34)
    return [(0.86, 0.70, 0.30), (0.70, 0.62, 0.52), (0.88, 0.52, 0.16)][rng.integers(3)]


def rose(u, v, rng):
    r, a = np.hypot(u - 0.5, v - 0.5) * 2, np.arctan2(v - 0.5, u - 0.5)
    if rng.random() < 0.12 or (a > 0.4 and a < 1.2 and r > 0.4):
        return None
    if r < 0.22:
        return (0.95, 0.72, 0.20)
    k = int((a / TAU % 1) * 8)
    return ((0.72, 0.09, 0.07) if k % 2 else (0.07, 0.14, 0.52)) if r < 0.72 else [(0.10, 0.40, 0.14), (0.88, 0.52, 0.12)][k % 2]


def main(folder, only):
    m = Place("chapelle", 63)
    rng, g = m.rng, m.on_ground
    F = Collapse(8)
    F.bite((-1.6, 8.0, -4.2), (3.4, 5.2, 2.4), 0.3)               # breach in the northern wall
    F.bite((8.6, 9.4, -3.2), (3.2, 4.0, 3.2), 0.3)
    F.bite((-9.0, 14.2, 1.6), (2.2, 2.2, 1.8), 0.2)
    F.add(lambda p: 8.4 + noise(p * 0.5, 4) * 0.35 - p[:, 1] + 6 * smooth(-7.6, -8.4, p[:, 0]))
    glass = []
    k0 = dict(us=np.arange(-20, 20, 1.6), vs=np.arange(0, 14, 1.2), chips=0.5, bevel=0.03)

    def tracery(a, b, win, scene, seed, depth=0.42):
        """Leads (iron) and glass of one window of the wall a -> b."""
        pieces, leads = glazing(win, seed, scene)
        A, B = vec(a[0], 0, a[1]), vec(b[0], 0, b[1])
        u = unit(B - A)
        n = np.cross(u, UP)
        m.plate(leads, A - n * depth, u, UP, 0.03, RUST, tint=IRON, chips=0, bevel=0.0, solid=False, min_area=0.0002, back_face=True)
        pos, nrm, uv, col, tri, base = [], [], [], [], [], 0
        for poly, c in pieces:
            v, t = m.fill(shapely.geometry.polygon.orient(poly, 1.0))
            P = A - n * (depth + 0.015) + v[:, :1] * u + v[:, 1:] * UP
            if np.cross(P[t[0, 1]] - P[t[0, 0]], P[t[0, 2]] - P[t[0, 0]]) @ n < 0:
                t = t[:, ::-1]
            pos.append(P), nrm.append(np.broadcast_to(n, P.shape)), uv.append(v), tri.append(t + base)
            col.append(np.broadcast_to([*c, rng.random()], (len(P), 4)))
            base += len(P)
        if base:
            G = {"pos": np.concatenate(pos), "nrm": np.concatenate(nrm), "uv": np.concatenate(uv), "col": np.concatenate(col), "tri": np.concatenate(tri)}
            G["tan"] = np.broadcast_to(u, G["pos"].shape).copy()
            glass.append(G)
        # Iron bars that hold it, across the opening.
        x0, y0, x1, y1 = win.bounds
        with m.fine():
            for y in np.arange(y0 + 0.62, y1 - 0.3, 0.62):
                m.bar(A - n * (depth - 0.03) + u * x0 + UP * y, A - n * (depth - 0.03) + u * x1 + UP * y, 0.03, 0.03, RUST, IRON)

    def archivolt(a, b, win, bias=0.2):
        """Worn stones round an opening."""
        A, B = vec(a[0], 0, a[1]), vec(b[0], 0, b[1])
        u = unit(B - A)
        n = np.cross(u, UP)
        q = np.array(win.exterior.coords)
        s = LineString(q)
        L = s.length
        k = int(L / 0.42)
        for i in range(k):
            p, p1 = np.array(s.interpolate(L * (i + 0.5) / k).coords[0]), np.array(s.interpolate(min(L, L * (i + 0.5) / k + 0.05)).coords[0])
            d = unit(p1 - p)
            o = np.array([d[1], -d[0]])
            o = o if not win.contains(Point(p + o * 0.05)) else -o
            c = A + u * (p[0] + o[0] * 0.13) + UP * (p[1] + o[1] * 0.13) - n * 0.015
            if F(c[None], bias)[0] > 0:
                m.box(c, (0.33 if i % 2 else 0.40, L / k * 1.12, 0.18), ASHLAR, x=u * o[0] + UP * o[1], y=u * d[0] + UP * d[1], wear=0.55)

    look = {"paint": (0.56, 0.55, 0.49), "moss": 1.6}
    with m.piece("murs", **look):
        # Southern wall: three tall windows still glazed.
        a, b = (X0 - T, W + T), (X1, W + T)
        L = b[0] - a[0]
        wins = [lancet(c, 1.35, 1.75, 6.0) for c in (4.0, 8.2, 12.4)]
        m.wall(a, b, rect(0, -1.0, L, H).difference(shapely.union_all(wins)), T, ASHLAR, F, bias=0.9, back=RENDER, **k0)
        for win, scene, seed in zip(wins, (flood, hill, beast), (5, 6, 7)):
            tracery(a, b, win, scene, seed)
            archivolt(a, b, win)
        # Northern wall, breached: its windows are empty.
        a, b = (X1, -W - T), (X0 - T, -W - T)
        voids = [lancet(c, 1.35, 1.75, 6.0) for c in (3.05, 7.25, 11.45)]
        m.wall(a, b, rect(0, -1.0, L, H).difference(shapely.union_all(voids)), T, ASHLAR, F, bias=0.0, back=RENDER, rebar=0, **k0)
        for win in voids:
            archivolt(a, b, win, 0.0)
        # Plinth and cornice: courses that catch the light, broken here and there.
        for s in (-1, 1):
            for y, d, h2, bias in ((0.35, 0.16, 0.42, 1.2), (H - 0.12, 0.20, 0.24, 0.25), (1.52, 0.07, 0.12, 1.2)):
                x = X0 - T
                while x < X1 - 0.2:
                    w = float(rng.uniform(0.55, 1.0))
                    c = vec(x + w / 2, y, s * (W + T + d / 2 - 0.03))
                    if F(c[None], bias)[0] > 0 and rng.random() > 0.06:
                        m.box(c, (w - 0.015, h2, d + 0.06), ASHLAR, wear=float(rng.uniform(0.3, 0.8)))
                    x += w
        # Buttresses.
        for s in (-1, 1):
            for x in (X0 + 2.8, X0 + 7.0, X0 + 11.2, X1 - 0.3):
                for y0, y1, d in ((-1.0, 2.6, 1.15), (2.6, 4.9, 0.8), (4.9, 6.1, 0.45)):
                    c = vec(x, (y0 + y1) / 2, s * (W + T + d / 2))
                    if F(c[None], 0.6)[0] > 0:
                        m.box(c, (0.72, y1 - y0, d), ASHLAR, solid=True, wear=0.4)
                        m.box(vec(x, y1 + 0.03, s * (W + T + d / 2)), (0.80, 0.14, d + 0.06), ASHLAR, wear=0.7)
        # Western front: door, rose, bell gable.
        a, b = (X0 - T, -W - T), (X0 - T, W + T)
        S = 2 * (W + T)
        gable = Polygon([(0, -1.0), (S, -1.0), (S, H), (S / 2 + 1.9, 9.2), (S / 2 + 1.7, 11.6), (S / 2, GABLE), (S / 2 - 1.7, 11.6), (S / 2 - 1.9, 9.2), (0, H)])
        door, eye = arch(S / 2 - 1.0, -1.1, S / 2 + 1.0, 3.3), Point(S / 2, 5.6).buffer(1.15, 9)
        bells = [arch(S / 2 + c - 0.48, 9.5, S / 2 + c + 0.48, 11.2) for c in (-0.72, 0.72)]
        m.wall(a, b, gable.difference(shapely.union_all([door, eye, *bells])), T, ASHLAR, F, bias=0.7, back=RENDER, **k0)
        tracery(a, b, eye, rose, 8)
        for w in (door, eye):
            archivolt(a, b, w, 0.6)
        # Choir: five sides of an octagon, three slender windows.
        R = W + T
        pts = [(X1 + R * 0.98 * np.sin(t), -R * np.cos(t)) for t in np.linspace(0, np.pi, 6)]
        for i in range(5):
            a, b = pts[5 - i], pts[4 - i]
            L2 = np.hypot(b[0] - a[0], b[1] - a[1])
            slot = lancet(L2 / 2, 0.86, 1.9, 5.8)
            poly = rect(-0.02, -1.0, L2 + 0.02, H - 0.2)
            m.wall(a, b, poly.difference(slot) if i in (1, 2, 3) else poly, T, ASHLAR, F, bias=0.4, back=RENDER, **k0)
            if i in (1, 2, 3):
                archivolt(a, b, slot, 0.2)
            if i in (1, 2):
                tracery(a, b, slot, (beast, hill)[i - 1], 11 + i)
        # What is left of the vault: two arches and the stumps of the others.
        for x, whole in ((X0 + 2.8, True), (X0 + 7.0, False), (X0 + 11.2, True), (X1, False)):
            ts = np.linspace(0, np.pi, 19)
            for i in range(18):
                t = (ts[i] + ts[i + 1]) / 2
                if not whole and 0.24 < t / np.pi < 0.80:
                    continue
                r = vec(0, np.sin(t) * 1.16, -np.cos(t))
                c = vec(x, 5.3, 0) + r * (W + 0.02)
                m.box(c, (0.52, 0.50, 0.70), ASHLAR, x=vec(1, 0, 0), y=unit(r), wear=0.5, solid=True)
            for s in (-1, 1):
                m.box(vec(x, 2.7, s * (W - 0.08)), (0.46, 5.0, 0.30), ASHLAR, wear=0.4)
                m.box(vec(x, 5.2, s * (W - 0.16)), (0.62, 0.30, 0.46), ASHLAR, wear=0.6)
    with m.piece("sol", **look):
        hall = shapely.union_all([rect(X0 - T, -W - 0.05, X1 + 0.1, W + 0.05), Polygon([(p[0] - 0.4, p[1]) for p in pts])])
        m.plate(Polygon([(x, -z) for x, z in shapely.geometry.polygon.orient(hall, -1.0).exterior.coords]), vec(0, FLOOR, 0), vec(1, 0, 0), vec(0, 0, -1), 0.4, ASHLAR, us=np.arange(-10, 12, 0.9), vs=np.arange(-5, 5, 0.9), chips=0.2, bevel=0.0,
                front_cell=lambda u, v: (MOSS if noise(np.array([[u * 0.55, v * 0.55, 2.0]]), 5)[0] > 0.12 else ASHLAR, 0))
        # Two steps up to the choir, altar of a single block.
        for k, x in enumerate((X1 - 0.6, X1 - 0.2)):
            m.box((x + 1.9, FLOOR + 0.08 + 0.16 * k, 0), (3.8, 0.16, 2 * W - 0.4 - 0.3 * k), ASHLAR, solid=True, wear=0.6)
        m.box((X1 + 1.7, FLOOR + 0.32 + 0.45, 0), (0.80, 0.90, 1.9), ASHLAR, solid=True, wear=0.4)
        m.box((X1 + 1.7, FLOOR + 0.32 + 0.97, 0), (1.05, 0.16, 2.3), ASHLAR, wear=0.7)
        # Threshold.
        for k in range(3):
            m.box((X0 - T - 0.35 - 0.4 * k, FLOOR - 0.15 * (k + 1) - 0.2, 0), (0.5, 0.4, 2.6 + 0.5 * k), ASHLAR, solid=True, wear=0.7)
        h = m.heap((-1.8, -4.8), (3.0, 2.2), 1.5, seed=9)
        for _ in range(34):
            x, z = rng.normal(-1.6, 1.8), rng.normal(-4.2, 1.6)
            s = rng.uniform(0.25, 0.8)
            y = max(FLOOR if abs(z) < W and X0 < x < X1 else m.ground(x, z), float(h(np.array([x]), np.array([z]))[0]))
            m.chunk((x, y + s * 0.12, z), (s, s * 0.62, s * 0.8), ASHLAR, flat=True, solid=s > 0.5)
        for x, z in ((3.4, -2.6), (5.0, 2.4), (-6.2, 1.9)):
            m.chunk((x, FLOOR + 0.16, z), (0.8, 0.5, 0.6), ASHLAR, flat=True, solid=True)
    with m.piece("cloche", **look):
        # The bell came down through the porch and planted itself in the paving.
        c, ax = vec(-5.2, FLOOR + 0.50, -0.7), unit(vec(0.52, 0.62, 0.28))
        prof = [(0.80, 0.0), (0.82, 0.04), (0.76, 0.12), (0.64, 0.30), (0.54, 0.56), (0.48, 0.84), (0.44, 0.98), (0.30, 1.08), (0.0, 1.12)]
        m.lathe(c - ax * 0.55, prof, RUST, SAGE, 26, axis=ax, solid=True)
        m.lathe(c - ax * 0.55, [(0.0, 0.92), (0.38, 0.86), (0.46, 0.56), (0.56, 0.30), (0.70, 0.10), (0.80, 0.0)], RUST, SAGE, 26, axis=ax)
        for q in (0.16, 0.22, 0.90):
            r = np.interp(q, [p[1] for p in prof], [p[0] for p in prof])
            m.lathe(c - ax * 0.55, [(r, q - 0.015), (r + 0.018, q), (r, q + 0.015)], RUST, SAGE, 26, axis=ax)
        side = unit(np.cross(ax, UP))
        for s in (-1, 1):
            t = np.linspace(0, np.pi, 7)
            m.rod([c + ax * (0.55 + 0.20 * np.sin(q)) + side * s * (0.14 - 0.12 * np.cos(q)) for q in t], 0.035, RUST, SAGE, 6)
        m.rod([c - ax * 0.3, c - ax * 0.62 + vec(0.05, -0.05, 0)], 0.05, RUST, IRON, 7)
        with m.on("wood"):
            m.log(vec(-7.4, FLOOR + 0.12, 0.5), vec(-3.7, FLOOR + 0.34, 1.6), 0.15, TIMBER, RAW, 8, 0.02)
            m.log(vec(X0 - 0.42, 11.35, -1.5), vec(X0 - 0.42, 11.30, 1.5), 0.10, TIMBER, RAW, 8, 0.01, solid=False)
            m.rod([vec(X0 - 0.42, 11.3, 0.7), vec(X0 - 0.36, 9.0, 0.72), vec(X0 + 0.1, 6.0, 0.8), vec(X0 + 0.24, 2.2, 0.86)], 0.017, 2, 3, 5)
            # Rafters that did not fall.
            for x in (-6.6, -4.9, 0.6, 2.2):
                for s in (-1, 1):
                    if rng.random() < 0.72:
                        k = rng.uniform(0.45, 1.0)
                        a, b = vec(x, H - 0.1, s * (W + 0.3)), vec(x, H + 3.3, 0)
                        m.log(a, a + (b - a) * k, 0.085, TIMBER, 7 if rng.random() < 0.3 else RAW, 6, 0.02, solid=False)
    with m.piece("tourelle", **look):
        # Stair turret in the corner of the front, up to the wall walk and the bells.
        x, z, top = X0 - 0.7, W + T + 1.15, 9.15
        m.turret(x, z, 1.75, -1.0, top + 0.9, 0.42, ASHLAR, gaps=((-168, 24, -2.0, 2.3), (-82, 30, top - 0.1, top + 2.0)), slits=((110, 3.4), (60, 6.0), (150, 7.6)), field=F, bias=2.0, sides=26)
        m.iron_stair((x, z), 1.34, m.ground(x, z) + 0.1, top, 2.2, ASHLAR, 0, tread=0.17, core=0.13, rail=False, start=np.radians(-90 - 2.2 * 360))
        m.box((X0 - T / 2, top - 0.08, W - 0.35), (T + 0.3, 0.16, 2.6), ASHLAR, solid=True, wear=0.6)
        for k in range(4):
            m.box((X0 - T / 2, top - 0.36 - 0.4 * k, W + 0.62), (T, 0.38, 1.0 - 0.18 * k), ASHLAR, wear=0.5)
    with m.piece("verre", shadow=False, gi=False):
        for G in glass:
            m.raw("stain", G)
    with m.piece("rayons", 70.0, False, gi=False):
        # The same glass, copied along the beam (see shaft.gdshader).
        n = 20
        for G in glass:
            for k in range(1, n + 1):
                m.raw("shaft", {**G, "uv2": np.stack([np.full(len(G["pos"]), k / (n + 1)), np.zeros(len(G["pos"]))], 1)})
    m.plan["planes"] = [{"n": vec(0, 1, 0), "d": FLOOR, "low": vec(X0, FLOOR - 0.1, -W), "high": vec(X1 + 4.0, FLOOR + 0.1, W)},
                        {"n": vec(0, 0, 1), "d": -W, "low": vec(X0, FLOOR, -W - 0.1), "high": vec(X1, H, -W + 0.1)},
                        {"n": vec(-1, 0, 0), "d": -(X1 + 1.24), "low": vec(X1 + 1.1, FLOOR + 0.3, -0.95), "high": vec(X1 + 1.4, FLOOR + 1.3, 0.95)}]
    # ---- the forest inside and out
    m.giant(14.5, -9.5, 0, 40, 1.05, ivy=9.0)
    m.giant(-17.0, -7.0, 1, 170, 1.1)
    m.giant(15.5, 9.0, 2, 260, 0.9)
    m.giant(-5.0, -14.5, 0, 300)
    m.footprint(X0 - 2, -W - 2, X1 - X0 + 7, 2 * W + 4)
    m.clearing(-13, 0, 6, 0.7)
    m.clearing(0, 0, 11, 0.6)
    # A gap in the forest where the afternoon sun comes from (south-west), for the windows.
    for k, r in ((12, 9), (22, 9), (32, 10)):
        m.clearing(-1 - 0.72 * k, 3 + 0.70 * k, r, 1.0)
    m.climb((X0 + 5.0, 3.6, W + T + 0.02), (0, 0, 1), 0.9, 3.8)
    m.climb((X0 - T - 0.02, 4.0, -W + 0.2), (-1, 0, 0), 1.0, 3.6)
    m.climb((X1 - 3.0, 3.4, -W - T - 0.02), (0, 0, -1), 1.1, 3.4)
    m.plant("tree", (1.6, FLOOR, -1.4), s=0.62, ground=False)
    for x, z in ((3.2, -2.2), (-2.6, -2.6), (4.4, 2.2), (-7.0, -2.5)):
        m.plant("garden", (x, FLOOR + 0.02, z), hx=1.2, hz=0.9, r=0.9)
    for x in (-6.0, -1.0, 3.0):
        m.plant("curtain", (x, H - 0.4, W - 0.02), n=vec(0, 0, -1), w=2.0, l=float(rng.uniform(1.6, 3.4)))
        m.plant("curtain", (x + 1.4, H - 0.6, -W + 0.02), n=vec(0, 0, 1), w=2.0, l=float(rng.uniform(1.6, 4.0)))
    for x, z, s in ((-11.5, -5.5, 1.0), (10.5, 5.5, 1.1), (9.5, -6.5, 0.9), (-4, 7.8, 0.9), (4, -7.5, 1.0)):
        m.plant("bush", g(x, z), s=s)
    for k in range(12):
        a = rng.uniform(0, TAU)
        m.plant("drift", g(np.cos(a) * 11.5, np.sin(a) * 8.5), name="fern", r=2.2, n=8, lo=0.8, hi=1.4)
    with m.piece("bancs", 90.0):
        # Pews of grey oak: a few in their rows, one pushed aside, one on its back.
        for x, z, d, L in ((-4.4, 1.95, 1, 2.7), (-3.2, 2.0, -2, 2.6), (-2.0, 1.9, 2, 2.7), (-0.7, 2.05, -5, 2.5), (0.6, 2.2, 14, 2.4), (-3.4, -1.9, -4, 2.5), (3.2, 1.9, 3, 2.6)):
            a = np.radians(d)
            f, s = vec(np.cos(a), 0, np.sin(a)), vec(-np.sin(a), 0, np.cos(a))
            o = vec(x, FLOOR, z)
            with m.on("wood"):
                m.bar(o - s * L / 2 + UP * 0.46, o + s * L / 2 + UP * 0.45, 0.36, 0.045, BOARDS, RAW, wear=float(rng.random()))
                m.bar(o - s * L / 2 - f * 0.20 + UP * 0.86, o + s * L / 2 - f * 0.20 + UP * 0.86, 0.035, 0.22, BOARDS, RAW, wear=float(rng.random()))
                m.bar(o - s * L / 2 - f * 0.21 + UP * 1.0, o + s * L / 2 - f * 0.21 + UP * 1.0, 0.09, 0.05, TIMBER, RAW, wear=float(rng.random()))
                for q in (-L / 2, 0.0, L / 2):
                    m.bar(o + s * q + f * 0.17, o + s * q + f * 0.17 + UP * 0.46, 0.05, 0.10, TIMBER, RAW, wear=float(rng.random()))
                    m.bar(o + s * q - f * 0.19, o + s * q - f * 0.21 + UP * (1.02 if abs(q) > 0.1 else 0.9), 0.05, 0.10, TIMBER, RAW, wear=float(rng.random()))
            m.collide_box(o + UP * 0.24, f, UP, s, vec(0.22, 0.24, L / 2))
    # Ferns, moss and flowers between the slabs, thicker against the walls and where the rain gets in.
    for k in range(150):
        x = rng.uniform(X0 + 0.4, X1 + 3.0)
        z = rng.choice([-1, 1]) * (W - abs(rng.normal()) * 1.1 - 0.15)
        if abs(z) < 0.75 and rng.random() < 0.8 or (x > X1 - 0.6 and rng.random() < 0.6):
            continue
        m.plant("set", vec(x, FLOOR + (0.32 if x > X1 else 0.0), z), n=UP, name=str(rng.choice(["fern", "fern", "periwinkle", "empodium", "celandine", "nettle"])), s=float(rng.uniform(0.45, 1.05)))
    for x, h2, w in ((X0 + 1.2, 6.5, 1.6), (X0 + 5.0, 6.9, 1.7), (X0 + 9.2, 5.4, 1.5), (X1 - 1.2, 6.6, 1.5)):
        m.plant("carpet", (x, h2 / 2 - 0.2, W + T + 0.03), n=vec(0, 0, 1), w=w, h=h2)
    for x, h2, w in ((X0 + 1.4, 6.0, 2.0), (X1 - 3.0, 6.2, 2.2), (X1 - 0.8, 4.6, 1.4)):
        m.plant("carpet", (x, h2 / 2 - 0.2, -W - T - 0.03), n=vec(0, 0, -1), w=w, h=h2)
    for x, h2 in ((X0 + 0.9, 4.4), (X0 + 9.1, 5.0)):
        m.plant("carpet", (x, FLOOR + h2 / 2, W - 0.03), n=vec(0, 0, -1), w=1.3, h=h2)
    m.thing("lanterne", (X1 + 1.6, FLOOR + 1.37, -0.7), 0)
    m.lamp((X1 + 1.5, FLOOR + 1.7, -0.6), 0.8, 6.0)
    for x, k in ((-5.2, 0.8), (0.2, 0.9)):
        m.lamp((x, FLOOR + 3.4, 0.3), k, 7.5, kind="day")
    m.thing("bol", (X1 + 1.6, FLOOR + 1.37, 0.4), 0)
    m.relic((X1 + 1.65, FLOOR + 1.38, 0.0), "Registre des absents",
            "Baptêmes, noces, enterrements ; puis une colonne ajoutée à la règle : « Partis ». Elle tient quarante pages. En bas de la dernière, le sacristain a écrit son propre nom, et la date du jour sans l’année.", 90)
    m.relic((X0 - 0.42, top + 0.01, 2.25), "Inscription de la cloche",
            "« Je m’appelle Alizée. J’appelle les vivants, je berce les morts, je tiens tête à l’orage. » — Gravé après la chute : « Et maintenant j’écoute. »", 0)
    m.vista((X0 - 0.42, top, 3.1), "Clocher de la Chapelle verte", vec(100, 40, -160))
    m.anchor((X0 - 0.4, GABLE + 0.3, 0), (X0 + 2.8, 5.3 + W * 1.16 + 0.3, 0), (X0 + 11.2, 5.3 + W * 1.16 + 0.3, 0), (X1 + 4.2, H, 0))
    m.gather("mushroom", (-0.4, FLOOR, -3.0), g(7.5, -7.6), g(-12.5, 6.4))
    m.gather("herb", g(-14.0, -2.4), g(11.8, 1.8))
    m.gather("copper", (-6.8, FLOOR + 0.02, 1.4))
    m.gather("honey", (X1 + 2.95, 2.3, -2.2))
    m.save(folder, only=only or None)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
