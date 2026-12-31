"""La Grande Serre: a palace of glass and cast iron, nave of 72 m and rotunda of 36 m, its eastern half
fallen into the water, its palms gone through the roof.

    python wilds_orangerie.py <raw folder> [piece ...]

Frame: x east, z south, y above the ground of the place. The nave runs along x, the entrance looks south.
"""
import sys

import numpy as np
import shapely
from shapely.geometry import Point, Polygon, box as rect

from ruinlib import ASHLAR, BRICK, CONCRETE, MOSS, RENDER, RUST, SECTION, UP, Collapse, noise, smooth, unit, vec
from ruins_models import IRON, SAGE, arch
from wilds_kit import TAU, save_raw
from wilds_place import Place
from wilds_plants import banana, citrus, fruit, monstera, palm, tall_fig, tree_fern

FLOOR = 0.30                     # paving, above the ground of the centre
HALF, INNER = 11.0, 6.5          # half widths of the nave: outer wall, row of columns
EAVE, GALLERY, CLERE, TOP = 3.4, 7.4, 9.4, 14.0
ROT, DRUM = 15.0, 10.8           # rotunda: outer wall, ring of columns
SPRING = 14.0                    # floor of the high gallery, where the dome starts
WEST, EAST = -36.0, 36.0
CANAL, BROOK = (22.5, 37.0), 0.42  # long basin of the entrance: ends, level of its water
BAY = 3.0
DOME = np.array([(10.8, 14.0), (11.0, 16.0), (10.75, 18.2), (10.0, 20.6), (8.7, 23.0), (6.8, 25.2), (4.5, 27.0), (2.1, 28.2)])
AISLE = np.array([(HALF, 1.1), (HALF, EAVE), *[(INNER + (HALF - INNER) * np.cos(a), EAVE + (GALLERY - EAVE) * np.sin(a)) for a in np.linspace(0, np.pi / 2, 6)[1:]]])
VAULT = np.array([(INNER, GALLERY), (INNER, CLERE), *[(INNER * np.cos(a), CLERE + (TOP - CLERE) * np.sin(a)) for a in np.linspace(0, np.pi / 2, 7)[1:]]])


def main(folder, only):
    m = Place("orangerie", 23)
    rng = m.rng
    F = Collapse(5)
    # The east end has been going down for years; a bite in the dome, another in the southern aisle.
    F.slope((1, 0.12), 13.0, 35.0, 22.0, 2.4, 0.8, 1.6)
    F.bite((7.0, 25.0, -8.0), (5.5, 7.0, 5.0), 0.35)
    F.bite((-22.0, 7.5, 12.0), (4.2, 5.0, 4.0), 0.3)
    F.bite((2.0, 9.0, -15.0), (4.6, 11.0, 3.6), 0.3)
    ok = leans = lambda p, bias=0.0: bool(np.min(F(np.atleast_2d(p), bias)) > 0)
    D = Collapse(5)                  # the dome: only its bite
    D.bite((7.0, 25.0, -8.0), (5.5, 7.0, 5.0), 0.35)
    sound = lambda p, bias=0.0: bool(np.min(D(np.atleast_2d(p), bias)) > 0)
    stump = lambda p: p[1] < 1.2
    VISIT = np.radians(311)          # the ladder of the glaziers, across the bite

    # ---------------------------------------------------------------- iron and glass

    def rib(pts, normal, w=0.10, h=0.22, bias=0.9, tint=IRON):
        """Main rib along a profile; stops where the building has fallen, with a bent end."""
        pts = np.asarray(pts, float)
        for a, b in zip(pts[:-1], pts[1:]):
            if ok((a + b) / 2, bias):
                m.bar(a, b, w, h, RUST, tint, up=normal((a + b) / 2), caps=False)
            elif ok(a, bias):
                e = a + (b - a) * rng.uniform(0.2, 0.6)
                m.bar(a, e, w, h, RUST, tint, up=normal(a), caps=True)

    def sheet(P, cu, cv, algae=0.45, broken=0.18, bias=0.0, solid=True):
        """Glazed panel over a grid of points P[u, v]; cu, cv panes across and along. Two surfaces share it:
        the bars and the glass."""
        P = np.asarray(P, float)
        nu, nv = P.shape[0] - 1, P.shape[1] - 1
        seed = rng.random()
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[0], axis=0), axis=1))])
        run = run / run[-1] * cv
        for i in range(nu):
            for j in range(nv):
                q = np.array([P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]])
                c = q.mean(0)
                edge = float((D if ok is sound else F)(c[None], bias)[0])
                if edge < 0:
                    continue
                n = unit(np.cross(q[1] - q[0], q[3] - q[0]))
                gone = np.clip(broken + 0.8 * smooth(2.2, 0.0, edge), 0, 0.97)
                wet = np.clip(algae + 0.30 * smooth(4.0, 1.0, c[1]) + 0.18 * noise(c[None] * 0.12, 9)[0] - 0.25 * abs(n[1]), 0.02, 1)
                uv = [[i / nu * cu, run[j]], [(i + 1) / nu * cu, run[j]], [(i + 1) / nu * cu, run[j + 1]], [i / nu * cu, run[j + 1]]]
                for surf in ("lattice", "pane"):
                    m.add(q, n, uv, 0, [[0, 1, 2], [0, 2, 3]], seed, int(round(gone * 31)), tan=unit(q[1] - q[0]), surf=surf, occ=wet)
                if solid and gone < 0.6:
                    m.collide([[q[0], q[1], q[2]], [q[0], q[2], q[3]]])

    def column(x, z, y0, y1, r=0.13, bias=1.0):
        """Cast-iron column with its brackets."""
        if not ok((x, (y0 + y1) / 2, z), bias):
            return False
        L = y1 - y0
        m.lathe((x, y0, z), [(r * 2.1, 0), (r * 2.1, 0.14), (r * 1.5, 0.3), (r * 1.15, 0.55), (r, 0.8), (r * 0.86, L - 0.75), (r * 1.25, L - 0.7), (r * 1.25, L - 0.62), (r * 0.95, L - 0.55), (r * 1.7, L - 0.14), (r * 1.9, L - 0.1), (r * 1.9, L)], RUST, IRON, 12)
        m.collide_box(vec(x, (y0 + y1) / 2, z), vec(1, 0, 0), UP, vec(0, 0, 1), vec(r * 1.3, L / 2, r * 1.3))
        return True

    def bracket(p, d, size=1.0):
        """Scrolled spandrel under a beam."""
        d = unit(d)
        with m.fine(110.0):
            a = np.linspace(0, np.pi / 2, 7)
            m.rod([p + d * size * (1 - np.cos(t)) - UP * size * (1 - np.sin(t)) for t in a], 0.028, RUST, IRON, 5)
            t = np.linspace(0, TAU * 1.35, 13)
            m.rod([p + d * (0.30 + 0.17 * np.cos(q) * (1 - q / 11)) * size - UP * (0.30 + 0.17 * np.sin(q) * (1 - q / 11)) * size for q in t], 0.016, RUST, IRON, 4)

    def railing(pts, h=1.0, bias=0.5):
        """Cast railing: rings under the rail, one bar every 16 cm."""
        pts = np.asarray(pts, float)
        for a, b in zip(pts[:-1], pts[1:]):
            if not ok((a + b) / 2, bias) or rng.random() < 0.06:
                continue
            L = np.linalg.norm(b - a)
            d = (b - a) / L
            m.bar(a + UP * h, b + UP * h, 0.06, 0.04, RUST, IRON)
            m.bar(a + UP * 0.08, b + UP * 0.08, 0.035, 0.035, RUST, IRON)
            with m.fine(60.0):
                m.bar(a + UP * (h - 0.2), b + UP * (h - 0.2), 0.03, 0.03, RUST, IRON)
                k = max(1, int(L / 0.17))
                for i in range(k):
                    p = a + d * L * (i + 0.5) / k
                    if rng.random() > 0.05:
                        m.rod([p + UP * 0.08, p + UP * (h - 0.2)], 0.009, RUST, IRON, 3)
                    if i % 2 == 0:
                        t = np.linspace(0, TAU, 9)
                        m.rod([p + d * np.cos(q) * 0.075 + UP * (h - 0.1 + np.sin(q) * 0.075) for q in t], 0.007, RUST, IRON, 3)
            m.fence(a, b, h)

    def nave(side):
        """West (side -1) or east (+1) wing: columns, galleries, ribs, glass."""
        x1 = 34.4
        xs = np.arange(9.6, x1 + 0.1, BAY) * side
        for s in (-1, 1):
            Z = lambda q, x: vec(x, q[1], q[0] * s)
            for k, x in enumerate(xs):
                rib([Z(q, x) for q in AISLE], lambda p: vec(0, 0.4, s))
                if abs(x) > 11.0:
                    rib([Z(q, x) for q in VAULT], lambda p: vec(0, 0.4, s), 0.11, 0.26)
                    with m.fine(110.0):
                        # Second chord and lacing.
                        c = [Z(q * np.array([0.93, 1.0]) - np.array([0, 0.33]), x) for q in VAULT[1:]]
                        o = [Z(q, x) for q in VAULT[1:]]
                        for a, b, e, g in zip(c[:-1], c[1:], o[:-1], o[1:]):
                            if ok(np.array([a, b]), 0.9):
                                m.bar(a, b, 0.06, 0.07, RUST, IRON, caps=False)
                                m.bar(a, g, 0.03, 0.03, RUST, IRON, caps=False)
                                m.bar(e, a, 0.03, 0.03, RUST, IRON, caps=False)
                if column(x, INNER * s, FLOOR, GALLERY - 0.1):
                    bracket(vec(x, GALLERY - 0.16, INNER * s), vec(side, 0, 0))
                    bracket(vec(x, GALLERY - 0.16, INNER * s), vec(-side, 0, 0))
                    bracket(vec(x, GALLERY - 0.16, INNER * s), vec(0, 0, -s), 1.15)
            for a, b in zip(xs[:-1], xs[1:]):
                mid = (a + b) / 2
                m_ok = lambda y, z, bias=0.6: ok((mid, y, z), bias)
                # Purlins.
                for q, w in ((AISLE[1], 0.12), (AISLE[4], 0.07), (AISLE[-1], 0.16), (VAULT[1], 0.12), (VAULT[4], 0.07), (VAULT[-1], 0.14)):
                    if (abs(a) > 11 or q[0] >= INNER) and m_ok(q[1], q[0] * s):
                        m.bar(vec(a, q[1], q[0] * s), vec(b, q[1], q[0] * s), w, w * 1.3, RUST, IRON, caps=False)
                g = lambda prof, u0=a, u1=b: np.stack([[vec(u, q[1], q[0] * s) for q in prof] for u in np.linspace(u0, u1, 3)])
                sheet(g(AISLE), 6, 14, algae=0.55, broken=0.16)
                sheet(g(VAULT[:2]), 6, 3, algae=0.35, broken=0.2, solid=False)
                if abs(a) > 11:
                    sheet(g(VAULT[1:]), 6, 13, algae=0.40, broken=0.22)
                # Gallery along the columns.
                d = rect(min(a, b), min(INNER * s, (INNER - 1.45) * s), max(a, b), max(INNER * s, (INNER - 1.45) * s))
                if m_ok(GALLERY, (INNER - 0.7) * s, 0.4):
                    flat(d, GALLERY, 0.07, RUST, IRON)
                    railing([vec(a, GALLERY, (INNER - 1.40) * s), vec(b, GALLERY, (INNER - 1.40) * s)])

    def flat(poly, y, t, layer, tint=0, solid=True, under=None, wear=0.3, us=2.0):
        """Horizontal slab, top at y. Splits its faces in squares so that the occlusion has vertices to live on."""
        from ruinlib import _polys
        for g in _polys(poly):
            x0, z0, x1, z1 = g.bounds
            for i in np.arange(np.floor(x0 / us) * us, x1, us):
                for j in np.arange(np.floor(z0 / us) * us, z1, us):
                    for c in _polys(g.intersection(rect(i, j, i + us, j + us))):
                        if c.area < 0.004:
                            continue
                        v, tri = m.fill(shapely.geometry.polygon.orient(c, 1.0))
                        p = np.stack([v[:, 0], np.full(len(v), y), v[:, 1]], 1)
                        m.add(p, UP, v * [1, -1], layer, tri, wear, tint, tan=vec(1, 0, 0))
                        if under is not False:
                            m.add(p - UP * t, -UP, v, layer if under is None else under, tri[:, ::-1], wear, tint, tan=vec(1, 0, 0))
            for r in [g.exterior, *g.interiors]:
                q = np.array(r.coords)
                run = 0.0
                c = np.array(g.representative_point().coords[0])
                for a, b in zip(q[:-1], q[1:]):
                    L = np.linalg.norm(b - a)
                    if L < 1e-3:
                        continue
                    n = np.array([(b - a)[1], -(b - a)[0]]) / L
                    inside = g.contains(Point((a + b) / 2 + n * 0.02))
                    n = -n if inside else n
                    P = [vec(a[0], y - t, a[1]), vec(b[0], y - t, b[1]), vec(b[0], y, b[1]), vec(a[0], y, a[1])]
                    tri = [[0, 1, 2], [0, 2, 3]]
                    N = vec(n[0], 0, n[1])
                    if np.cross(P[1] - P[0], P[2] - P[0]) @ N < 0:
                        tri = [[0, 2, 1], [0, 3, 2]]
                    m.add(P, N, [[run, 0], [run + L, 0], [run + L, t], [run, t]], layer, tri, 0.6, tint, tan=vec(*(b - a), 0)[[0, 2, 1]] / L)
                    run += L
        if solid:
            m.slab_solid(poly, y, max(t, 0.12))

    angles = np.arange(24) * TAU / 24 + TAU / 48
    pol = lambda a, r, y: vec(np.cos(a) * r, y, np.sin(a) * r)

    def rotunda():
        """Ambulatory, columns, gallery, drum: open to the wings along x."""
        def free(a, r, w):          # is this sector taken by a wing?
            return abs(np.sin(a)) * r < w
        outer = np.array([(ROT, q[1]) if q[0] > HALF - 1e-6 else (DRUM + (ROT - DRUM) * (q[0] - INNER) / (HALF - INNER), q[1]) for q in AISLE])
        for a in angles:
            if not free(a, ROT, HALF + 0.4):
                rib([pol(a, q[0], q[1]) for q in outer], lambda p: vec(p[0], 4, p[2]))
            if column(*(pol(a, DRUM, 0)[[0, 2]]), FLOOR, GALLERY - 0.1, 0.16):
                t = vec(-np.sin(a), 0, np.cos(a))
                for d in (t, -t, -pol(a, 1, 0)):
                    bracket(pol(a, DRUM, GALLERY - 0.16), d, 1.1)
            rib([pol(a, DRUM, GALLERY), pol(a, DRUM, CLERE), pol(a, DRUM, SPRING)], lambda p: vec(p[0], 0, p[2]), 0.14, 0.2)
        for a, b in zip(angles, np.roll(angles, -1)):
            b = b if b > a else b + TAU
            c = (a + b) / 2
            fan = lambda prof, n=2: np.stack([[pol(u, q[0], q[1]) for q in prof] for u in np.linspace(b, a, n + 1)])
            if not free(c, ROT, HALF):
                door = np.sin(c) > 0.97
                if not door:
                    sheet(fan(outer), 8, 14, algae=0.55, broken=0.15)
            wing = free(c, DRUM, INNER)
            if not wing:
                sheet(fan([(DRUM, GALLERY), (DRUM, CLERE)]), 6, 3, 0.35, 0.2, solid=False)
                sheet(fan([(DRUM, CLERE), (DRUM, (CLERE + SPRING) / 2), (DRUM, SPRING)]), 6, 7, 0.35, 0.2)
            for r, y, w in ((DRUM, GALLERY - 0.06, 0.20), (DRUM, CLERE, 0.12), (DRUM, SPRING, 0.24)):
                if ok(pol(c, r, y), 0.7) and not (wing and y == CLERE):
                    m.bar(pol(a, r, y), pol(b, r, y), w, w * 1.3, RUST, IRON, caps=False)
            if not free(c, ROT, HALF) and ok(pol(c, ROT, EAVE), 0.7):
                m.bar(pol(a, ROT, EAVE), pol(b, ROT, EAVE), 0.12, 0.16, RUST, IRON, caps=False)
            # Two galleries: the lower one runs round, the high one crowns the drum.
            for y, r0, bias in ((GALLERY, DRUM - 1.45, 0.4), (SPRING, DRUM - 1.75, 0.3)):
                if not ok(pol(c, (r0 + DRUM) / 2, y), bias):
                    continue
                flat(Polygon([tuple(pol(q, r, 0)[[0, 2]]) for q, r in ((a, r0), (b, r0), (b, DRUM), (a, DRUM))]).buffer(0.005), y, 0.07, RUST, IRON, us=1.5)
                if not any(abs(np.angle(np.exp(1j * (c - g)))) < 0.20 for g, yy in GAPS if yy == y):
                    railing([pol(a, r0 + 0.05, y), pol(c, r0 + 0.05, y), pol(b, r0 + 0.05, y)])
                for q in (a,):
                    m.bar(pol(q, r0, y - 0.13), pol(q, DRUM, y - 0.13), 0.07, 0.14, RUST, IRON, caps=True)

    # Where the spiral stairs reach each gallery (angle, height).
    GAPS = [(np.radians(128), GALLERY), (np.radians(222), SPRING), (np.radians(222), GALLERY)]

    def dome():
        nonlocal ok
        ok = sound
        for k, a in enumerate(angles):
            rib([pol(a, q[0], q[1]) for q in DOME], lambda p: vec(p[0], 6, p[2]), 0.13, 0.28)
            with m.fine(120.0):
                inner = [pol(a, q[0] - 0.42 * (1 - 0.3 * i / 7), q[1] - 0.12 * i / 7) for i, q in enumerate(DOME)]
                o = [pol(a, q[0], q[1]) for q in DOME]
                for p, q, r, s in zip(inner[:-1], inner[1:], o[:-1], o[1:]):
                    if sound((p + q) / 2, 0.9):
                        m.bar(p, q, 0.06, 0.07, RUST, IRON, caps=False)
                        m.bar(p, s, 0.03, 0.03, RUST, IRON, caps=False)
        for a, b in zip(angles, np.roll(angles, -1)):
            b = b if b > a else b + TAU
            fan = np.stack([[pol(u, q[0], q[1]) for q in DOME] for u in np.linspace(b, a, 3)])
            sheet(fan, 6, 22, algae=0.28, broken=0.17)
            for i in range(1, len(DOME)):
                q = DOME[i]
                if sound(pol((a + b) / 2, *q), 0.8):
                    m.bar(pol(a, *q), pol(b, *q), 0.07, 0.10, RUST, IRON, caps=False)
        ok = leans
        # Lantern: a small temple of glass, a cap of zinc, a pineapple.
        y0, y1, r = DOME[-1][1], 31.4, 1.75
        flat(Point(0, 0).buffer(3.0, 6).difference(Point(0, 0).buffer(1.9, 5)), y0 + 0.05, 0.08, RUST, IRON)
        railing([pol(q, 2.92, y0 + 0.05) for q in VISIT + np.linspace(0.32, TAU - 0.32, 13)], 0.9)
        # The glaziers' ladder: up the inside of the glass, out through the bite, then along the curve to the lantern.
        run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(DOME, axis=0).T))])
        curve = lambda s: vec(np.interp(s, run, DOME[:, 0]) - 0.32, np.interp(s, run, DOME[:, 1]), 0)
        at = lambda s, w=0.0: pol(VISIT, curve(s)[0], curve(s)[1]) + side * w
        side = pol(VISIT + np.pi / 2, 1, 0)
        s = np.arange(0.05, run[-1] - 0.5, 0.5)
        for w in (-0.25, 0.25):
            m.rod([at(q, w) for q in s], 0.030, RUST, IRON, 5)
        for q in np.arange(0.35, run[-1] - 0.6, 0.31):
            m.rod([at(q, -0.27), at(q, 0.27)], 0.017, RUST, IRON, 4)
        inner = float(np.interp(20.0, DOME[:, 1], run))
        for q in np.arange(0.9, run[-1] - 0.5, 1.4):
            p, t = at(q), unit(at(q + 0.1) - at(q - 0.1))
            out = np.cross(side, t)
            m.collide_box(p, side, t, out, vec(0.3, 0.72, 0.03))
            h = 0.5 + 0.7 * t[1]
            if q < inner + 0.4:
                m.climb(p, -pol(VISIT, 1, 0), 0.7, h, ivy=False)
            if q > inner - 0.6:
                m.climb(p, pol(VISIT, 1, 0), 0.7, h, ivy=False)
        step = [pol(VISIT + d, r, 0) for d, r in ((-0.09, 10.1), (0.09, 10.1), (0.09, 11.35), (-0.09, 11.35))]
        flat(Polygon([(p[0], p[2]) for p in step]), 19.6, 0.05, RUST, IRON, us=1.0)
        for d in (-0.08, 0.08):
            m.rod([pol(VISIT + d, 11.3, 19.55), pol(VISIT + d, 10.5, 18.0)], 0.03, RUST, IRON, 4)
        for k in range(8):
            a = k * TAU / 8 + 0.2
            m.bar(pol(a, r, y0), pol(a, r, y1), 0.10, 0.10, RUST, IRON)
            sheet(np.stack([[pol(q, r, y) for y in (y0, y1 - 0.4)] for q in (a + TAU / 8, a)]), 3, 4, 0.3, 0.3, solid=False)
            m.bar(pol(a, r, y1), pol(a + TAU / 8, r, y1), 0.14, 0.18, RUST, IRON)
        m.lathe((0, y1, 0), [(2.2, -0.05), (2.25, 0.05), (1.9, 0.35), (1.2, 0.85), (0.55, 1.15), (0.28, 1.5), (0.22, 1.7), (0.34, 1.85), (0.42, 2.15), (0.30, 2.5), (0.08, 2.75), (0.03, 3.6), (0.0, 3.65)], RUST, SAGE, 16)
        m.collide_box(vec(0, (y0 + y1) / 2 + 0.6, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(1.3, (y1 - y0) / 2 + 0.6, 1.3))

    # ---------------------------------------------------------------- stone

    def base():
        """Plinth, floor, beds, pools, porch, western pavilion."""
        def block(x0, x1, z0, z1, y0, y1, layer=ASHLAR, cap=True):
            c = vec((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
            m.box(c, (x1 - x0, y1 - y0, z1 - z0), layer, solid=True, wear=0.25)
            if cap:
                m.box((c[0], y1 + 0.05, c[2]), (x1 - x0 + 0.14, 0.12, z1 - z0 + 0.14), ASHLAR, wear=0.6)
        for s in (-1, 1):
            for x0 in np.arange(-34.4, 34.4, BAY):
                if abs(x0 + BAY / 2) < 11.5 - 1.0:
                    continue
                if x0 > 24 and rng.random() < 0.35:
                    continue
                block(x0, x0 + BAY - 0.01, s * HALF - 0.26, s * HALF + 0.26, -0.9, 1.02 if x0 < 25 else rng.uniform(0.3, 1.0), cap=x0 < 25)
        for a, b in zip(angles, np.roll(angles, -1)):
            b = b if b > a else b + TAU
            c = (a + b) / 2
            if abs(np.sin(c)) * ROT < HALF or np.sin(c) > 0.97:
                continue
            p, q = pol(a, ROT, 0), pol(b, ROT, 0)
            m.bar(p + UP * 0.06, q + UP * 0.06, 0.52, 1.92, ASHLAR, solid=True)
            m.bar(p + UP * 1.07, q + UP * 1.07, 0.66, 0.12, ASHLAR, wear=0.6)
        hall = shapely.union_all([rect(WEST + 1.6, -HALF, 14.0, HALF), Point(0, 0).buffer(ROT, 24)])
        low = rect(14.0, -HALF, 34.4, HALF).difference(Point(0, 0).buffer(ROT, 24))
        # Basin round an island, beds along the aisles.
        basin = Point(0, 0).buffer(7.2, 20).difference(Point(0, 0).buffer(3.9, 14))
        beds = [rect(x0, s * 7.5 - 1.15 if s > 0 else -8.65, x0 + 5.0, s * 7.5 + 1.15 if s > 0 else -6.35 - 0.0) for s in (-1, 1) for x0 in (-32.5, -26.5, -20.5)]
        beds = [rect(b.bounds[0], min(b.bounds[1], b.bounds[3]) + (0.9 if b.bounds[1] > 0 else -0.9), b.bounds[2], max(b.bounds[1], b.bounds[3]) + (0.9 if b.bounds[1] > 0 else -0.9)) for b in beds]
        beds += [rect(-31.0, -2.0, -25.0, 2.0), rect(-21.0, -2.0, -15.5, 2.0)]
        holes = shapely.union_all([basin, *beds, Point(0, 0).buffer(3.9, 14)])
        flat(hall.difference(holes), FLOOR, 0.35, ASHLAR, under=False, us=2.5, wear=0.75)
        flat(low, FLOOR - 0.02, 0.35, ASHLAR, under=False, us=2.5, wear=0.9)
        # In front of the porch, a long basin and its kerb, two rows of empty plinths.
        z0, z1 = CANAL
        for s in (-1, 1):
            g = [float(m.ground(s * 2.7, z)) for z in np.linspace(z0, z1, 7)]
            for k, z in enumerate(np.linspace(z0, z1, 7)[:-1]):
                L = (z1 - z0) / 6
                m.box((s * 2.75, BROOK - 0.10, z + L / 2), (0.55, 0.9, L - 0.015), ASHLAR, solid=True, wear=0.7)
            for z in (z0 + 2.0, (z0 + z1) / 2, z1 - 2.0):
                y = float(m.ground(s * 5.2, z))
                m.box((s * 5.2, y + 0.42, z), (0.72, 1.1, 0.72), ASHLAR, solid=True, wear=0.6)
                m.box((s * 5.2, y + 1.02, z), (0.92, 0.14, 0.92), ASHLAR, wear=0.7)
        for z in (z0, z1):
            m.box((0, BROOK - 0.10, z), (6.05, 0.9, 0.55), ASHLAR, solid=True, wear=0.7)
        flat(rect(-2.6, z0, 2.6, z1), BROOK - 0.75, 0.1, MOSS, under=False, us=1.5)
        for b in beds:
            edge = b.difference(b.buffer(-0.24))
            flat(edge, FLOOR + 0.42, 0.7, ASHLAR, under=False, us=1.5)
            flat(b.buffer(-0.22), FLOOR + 0.33, 0.1, MOSS, under=False, us=1.0)
        for r0, r1, h in ((7.2, 6.72, 0.52), (3.9, 3.42, 0.52)):
            flat(Point(0, 0).buffer(r0, 24).difference(Point(0, 0).buffer(r1, 24)), FLOOR + h, 0.95, ASHLAR, under=False, us=1.2)
        flat(Point(0, 0).buffer(3.45, 14), FLOOR + 0.44, 0.1, MOSS, under=False, us=1.0)
        flat(basin, -0.02, 0.1, MOSS, under=False, us=1.5)
        # Two slabs to the island.
        for k in range(3):
            m.box((-4.4 - k * 1.0, FLOOR + 0.46, 1.0 + rng.uniform(-0.08, 0.08)), (0.94, 0.16, 1.2), ASHLAR, solid=True, wear=0.6)
        # Porch: a triumphal arch of pale stone, bitten by the ivy.
        zf = ROT + 3.4
        front = rect(-4.4, -0.9, 4.4, 8.4).union(Polygon([(-4.7, 8.4), (4.7, 8.4), (0, 10.3)]))
        gate = arch(-1.85, -1.2, 1.85, 5.6)
        m.plate(front.difference(gate), vec(0, 0, zf), vec(1, 0, 0), UP, 0.9, ASHLAR, rim=ASHLAR, brk=SECTION, us=np.arange(-4, 4.1, 2), vs=np.arange(0, 10, 2), chips=0.5, bevel=0.03)
        m.plate(rect(-4.4, -0.9, 4.4, 7.4).difference(arch(-1.85, -1.2, 1.85, 5.6)), vec(0, 0, ROT + 0.2), vec(1, 0, 0), UP, 0.7, ASHLAR, us=np.arange(-4, 4.1, 2), vs=np.arange(0, 8, 2), chips=0.4)
        for s in (-1, 1):
            m.plate(rect(0, -0.9, 3.2, 7.6), vec(s * 4.4, 0, zf - (0.2 if s > 0 else 3.4)), vec(0, 0, -s), UP, 0.6, ASHLAR, us=[1.6], vs=[2, 4, 6], chips=0.4)
            for x in (2.35, 4.0):
                m.box((s * x, 3.9, zf + 0.10), (0.62, 7.6, 0.34), ASHLAR, wear=0.35)
                m.box((s * x, 7.75, zf + 0.14), (0.84, 0.3, 0.46), ASHLAR, wear=0.6)
                m.box((s * x, 0.15, zf + 0.16), (0.84, 0.7, 0.5), ASHLAR, wear=0.5)
        m.box((0, 8.25, zf + 0.12), (9.3, 0.42, 0.62), ASHLAR, wear=0.6)
        for i in range(11):
            t = np.pi * (i + 0.5) / 11
            r = vec(-np.cos(t), np.sin(t), 0)
            m.box(vec(0, 5.6 - 1.85, zf + 0.06) + r * 2.13, (0.56, 0.52, 0.3 if i != 5 else 0.5), ASHLAR, x=np.cross(r, vec(0, 0, 1)), y=r, wear=0.5)
        roof = rect(-4.4, ROT - 0.4, 4.4, zf - 0.1)
        flat(roof, 7.45, 0.35, CONCRETE, under=RENDER, us=2.0)
        for k in range(3):
            g = FLOOR - 0.12 * (k + 1)
            m.box((0, g - 0.3, zf + 0.35 + 0.42 * k), (6.0 + 0.8 * k, 0.6, 0.5), ASHLAR, solid=True, wear=0.7)
        flat(rect(-3.6, ROT - 0.6, 3.6, zf + 0.2), FLOOR, 0.5, ASHLAR, under=False, wear=0.8)
        # Western pavilion: three tall arches of stone, a stair on each side of the middle one.
        xw = WEST + 1.6
        poly = rect(-HALF - 0.4, -0.9, HALF + 0.4, 8.0)
        cuts = [arch(c - 1.6, -1.2 if c == 0 else 1.0, c + 1.6, 6.2) for c in (-6.4, 0, 6.4)]
        m.plate(poly.difference(shapely.union_all(cuts)), vec(xw, 0, 0), vec(0, 0, 1), UP, 0.8, ASHLAR, back=RENDER, field=F, bias=2.0, us=np.arange(-9, 10, 3), vs=[2, 4, 6], chips=0.4, bevel=0.03)
        for z in (-9.6, -3.2, 3.2, 9.6):
            m.box((xw - 0.12, 4.0, z), (0.36, 7.6, 0.8), ASHLAR, wear=0.35)
        m.box((xw - 0.12, 7.9, 0), (0.6, 0.45, 2 * HALF + 1.4), ASHLAR, wear=0.6)
        for c in (-6.4, 6.4):
            sheet(np.stack([[vec(xw + 0.35, y, z) for y in (1.0, 4.6)] for z in (c + 1.6, c - 1.6)]), 6, 5, 0.6, 0.3)
        # Glass over the pavilion, up to the vault.
        for s in (-1, 1):
            cols = np.linspace(0, INNER, 6)
            for z0, z1 in zip(cols[:-1], cols[1:]):
                h = lambda z: CLERE + (TOP - CLERE) * np.sqrt(max(0, 1 - (z / INNER) ** 2))
                P = [[vec(xw + 0.4, 8.0, s * z), vec(xw + 0.4, max(8.05, h(z)), s * z)] for z in ((z1, z0) if s < 0 else (z0, z1))]
                sheet(np.array(P), 2, 8, 0.4, 0.22, solid=False)
                m.bar(vec(xw + 0.4, 8.0, s * z0), vec(xw + 0.4, h(z0), s * z0), 0.07, 0.12, RUST, IRON)

    def fallen():
        """What came down in the east: ribs planted in the mud, rubble, sheets of glass on edge."""
        for k in range(11):
            x, z, d = rng.uniform(20, 38), rng.uniform(-10, 10), rng.uniform(0, TAU)
            n = 7
            a = np.linspace(0.1, rng.uniform(1.0, 1.7), n)
            R = rng.uniform(5.0, 7.5)
            tilt = rng.uniform(0.2, 1.0)
            u, v = vec(np.cos(d), 0, np.sin(d)), unit(vec(-np.sin(d) * tilt, 1.0, np.cos(d) * tilt))
            pts = [vec(x, -0.5, z) + u * R * (np.cos(q) - 1) * 0.9 + v * R * np.sin(q) * rng.uniform(0.7, 0.75) for q in a]
            for p, q in zip(pts[:-1], pts[1:]):
                m.bar(p, q, 0.11, 0.24, RUST, IRON, up=np.cross(u, v))
                if k % 2:
                    m.collide_box((p + q) / 2, unit(q - p), unit(np.cross(np.cross(u, v), q - p)), np.cross(u, v), vec(np.linalg.norm(q - p) / 2, 0.12, 0.06))
            with m.fine():
                for i in range(1, n - 1, 1):
                    e = pts[i] + np.cross(u, v) * rng.uniform(0.6, 2.2) * rng.choice([-1, 1])
                    m.rod([pts[i], (pts[i] + e) / 2 + UP * rng.uniform(-0.15, 0.1), e], 0.022, RUST, IRON, 4)
        for x, z, r, h in ((30.5, -6.5, 3.2, 1.0), (33.0, 5.0, 3.8, 1.2), (24.5, 9.0, 2.2, 0.8), (3.0, -17.0, 3.4, 1.1)):
            m.heap((x, z), (r, r * 0.8), h, seed=int(x * 3), yaw=rng.uniform(0, 3))
        for _ in range(60):
            x, z = (rng.uniform(17, 37), rng.uniform(-11.5, 11.5)) if rng.random() < 0.75 else (rng.uniform(-1, 7), rng.uniform(-18, -13))
            s = rng.uniform(0.25, 0.8)
            m.chunk((x, m.ground(x, z) + s * 0.12, z), (s, s * 0.6, s * 0.8), rng.choice([ASHLAR, SECTION, BRICK]), flat=True, solid=s > 0.5)
        with m.fine():
            for _ in range(70):
                # Splinters of glass, lying or planted.
                x, z = rng.uniform(12, 36), rng.uniform(-11, 11)
                y = max(FLOOR + 0.02, m.ground(x, z) + 0.03)
                s, d, e = rng.uniform(0.10, 0.28), rng.uniform(0, TAU), rng.uniform(0.02, 0.45)
                u = vec(np.cos(d), 0, np.sin(d))
                w = unit(vec(-np.sin(d) * np.cos(e), np.sin(e), np.cos(d) * np.cos(e)))
                q = np.array([vec(x, y, z), vec(x, y, z) + u * s, vec(x, y, z) + u * s * rng.uniform(0.2, 0.9) + w * s * rng.uniform(0.7, 1.7)])
                m.add(q, unit(np.cross(q[1] - q[0], q[2] - q[0])), [[0.2, 0.2], [0.8, 0.2], [0.5, 0.8]], 0, [[0, 1, 2]], rng.random(), 0, tan=u, surf="pane", occ=0.75)

    # ---------------------------------------------------------------- plants

    def grow():
        bark, fronds, leaf, wood, fruits, figs = [], [], [], [], [], []
        # The two that went through the dome, and their court.
        for x, z, h, lean, L in ((-1.2, -0.9, 25.0, (1.2, -4.6), 4.6), (1.4, 1.1, 18.0, (-2.4, 2.0), 4.3), (0.4, -1.8, 11.5, (3.4, -1.0), 3.9), (-0.9, 1.9, 7.6, (-2.2, 1.8), 3.4)):
            b, f = palm((x, FLOOR + 0.4, z), h, int(h * 10), lean, 0.22 + h * 0.006, 26, L)
            bark.append(b), fronds.append(f)
            m.collide_box(vec(x + lean[0] * 0.15, FLOOR + h * 0.25, z + lean[1] * 0.15), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.24, h * 0.25, 0.24))
        for x, z, h, lean in ((-28.0, -0.4, 9.5, (1.5, 0.6)), (-18.0, 0.3, 12.8, (-0.8, 1.9)), (-30.0, 8.6, 6.0, (0.6, 1.4)), (-18.6, -8.2, 5.4, (1.0, -0.6)), (24.0, -3.0, 8.0, (3.0, -1.5)), (30.0, 2.5, 5.0, (-1.6, 2.6)), (41.0, -7.0, 7.4, (1.5, 1.2)), (-9.0, 21.0, 8.8, (-1.2, 1.6)), (9.5, 22.0, 6.6, (1.8, 0.8))):
            y = FLOOR + 0.3 if x < 0 and abs(z) < 12 else m.ground(x, z) - 0.1
            b, f = palm((x, y, z), h, int(h * 17), lean, 0.2, 22, 3.5)
            bark.append(b), fronds.append(f)
            m.collide_box(vec(x, y + h * 0.3, z), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.2, h * 0.3, 0.2))
        for x, z, h in ((-24.0, 8.4, 3.0), (-22.0, -8.2, 2.4), (-29.0, -8.4, 3.6), (2.9, 0.2, 2.2), (-2.8, 0.6, 1.8), (17.0, -8.5, 2.6), (19.5, 7.0, 3.0), (13.0, -17.0, 2.5)):
            b, f = tree_fern((x, FLOOR + 0.3 if x < 14 and abs(z) < 12 else m.ground(x, z), z), h, int(h * 31))
            wood.append(b), fronds.append(f)
        for x, z, h in ((-31.2, -8.4, 4.4), (-26.6, 8.5, 4.8), (-19.6, 8.4, 4.2), (-24.8, -8.5, 5.0), (-16.6, -1.2, 5.6), (-11.5, 9.0, 4.0), (-29.6, 1.0, 4.4), (17.5, 9.0, 4.6)):
            b, f, o = citrus((x, FLOOR + 0.3, z), h, int(h * 13 + x), 1.7)
            wood.append(b), leaf.append(f), fruits.append(o)
            for _ in range(7):
                q = vec(x + rng.normal() * 1.2, FLOOR + 0.045, z - np.sign(z) * abs(rng.normal()) * 1.5)
                fruits.append(fruit(q, 0.038, rng, (0.42, 0.15, 0.02)))
        # What the gardeners called "the small ones".
        for x, z, h in ((-32.0, 6.9, 2.6), (-27.4, 6.9, 3.2), (-21.2, 7.4, 2.9), (-17.2, 7.0, 3.4), (-32.2, -7.2, 3.0), (-23.0, -6.8, 2.7), (-17.4, -8.8, 3.3), (-15.8, 1.2, 2.8), (-20.6, -1.4, 3.1), (-26.0, 1.4, 2.7), (-30.6, -1.2, 3.0),
                        (2.2, -2.4, 2.6), (-2.6, -1.7, 3.0), (2.5, 2.0, 2.4), (9.0, -9.4, 3.2), (-8.6, -10.2, 3.0), (9.8, 9.6, 3.4), (-10.4, 9.6, 2.7), (15.5, -7.2, 2.9), (16.8, 3.6, 3.1), (21.5, 8.2, 2.6), (20.0, 14.5, 2.6), (-20.0, 13.6, 2.8), (6.9, 19.6, 2.5), (-7.0, 19.3, 2.9)):
            inside = abs(z) < 11 and x < 14 or np.hypot(x, z) < 14
            y = FLOOR + (0.42 if np.hypot(x, z) < 3.6 or (x < -15 and (abs(z) < 2 or abs(z) > 6.3)) else -0.02) if inside else m.ground(x, z) - 0.05
            m.copy(f"orangerie_banane{int(abs(x) * 7) % 3}", (x, y, z), float(rng.uniform(0, 360)), h / 3.0, 90.0)
        for k in range(46):
            bed = [(-30, 8.0), (-24, 8.0), (-18, 8.0), (-30, -8.0), (-24, -8.0), (-18, -8.0), (-28, 0), (-18, 0), (0, 0), (0, 0), (0, 0)][k % 11]
            x, z = bed[0] + rng.uniform(-2.6, 2.6), bed[1] + rng.uniform(-1.2, 1.2)
            y = FLOOR + 0.36
            if bed == (0, 0):
                a = rng.uniform(0, TAU)
                x, z, y = np.cos(a) * rng.uniform(1.5, 3.3), np.sin(a) * rng.uniform(1.5, 3.3), FLOOR + 0.44
            m.copy(f"orangerie_monstera{k % 3}", (x, y, z), float(rng.uniform(0, 360)), float(rng.uniform(0.7, 1.15)), 60.0)
        # And those that took the columns for trees.
        for x, z, h in ((-30.6, 6.5, 5.0), (-24.6, -6.5, 6.0), (-18.6, 6.5, 6.6), (-12.6, -6.5, 5.6), (-15.6, 6.5, 4.0), (-27.6, -6.5, 4.4), *[(*pol(angles[i], DRUM, 0)[[0, 2]], h) for i, h in ((2, 6.6), (5, 5.0), (8, 6.9), (13, 6.0), (16, 6.8), (20, 5.5))]):
            m.copy("orangerie_liane", (x, FLOOR, z), float(rng.uniform(0, 360)), h / 6.0, 80.0)
        # The fig that lifted the vault, and the one the ruin lets breathe.
        for x, z, h, w in ((-12.9, 1.6, 17.0, 4.4), (24.5, 4.0, 11.5, 4.6)):
            b, f = tall_fig((x, FLOOR - 0.1, z), h, int(abs(x) * 10), w)
            wood.append(b), figs.append(f)
            m.collide_box(vec(x, h * 0.22, z), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.32, h * 0.22, 0.32))
        for g in figs:
            m.raw("leaf_fig", g)
        for g in bark:
            m.raw("palm_bark", g)
        for g in wood:
            m.raw("bark", g)
        for g in fronds:
            m.raw("leaf_palm", g)
        for g in leaf:
            m.raw("leaf_citrus", g)
        for g in fruits:
            m.raw("glow", g)

    # ---------------------------------------------------------------- assembly

    look = {"paint": (0.62, 0.60, 0.52), "moss": 1.35}
    with m.piece("pierre", **look):
        base()
    with m.piece("ouest", gi=False, **look):
        nave(-1)
    with m.piece("est", gi=False, **look):
        nave(1)
    with m.piece("rotonde", gi=False, **look):
        rotunda()
    with m.piece("dome", gi=False, **look):
        dome()
    with m.piece("chute", **look):
        fallen()
    m.keep = {"jardin": 22000}
    with m.piece("jardin", gi=False):
        grow()
    with m.piece("escaliers", **look):
        a0, a1 = GAPS[0][0], GAPS[1][0]
        r = DRUM - 1.45 - 1.42
        for ang, y0, y1, turns in ((a0, FLOOR, GALLERY, 2.0), (a1, GALLERY, SPRING, 2.0)):
            c = pol(ang, r if y0 < 1 else DRUM - 1.75 - 1.42, 0)
            start = ang - turns * TAU
            m.iron_stair((c[0], c[2]), 1.45, y0, y1, turns, RUST, IRON, start=start)
            # The landing that joins it to the gallery.
            flat(Polygon([tuple((c + pol(ang + q, w, 0))[[0, 2]]) for q, w in ((-0.55, 1.15), (0.55, 1.15), (0.32, 2.05), (-0.32, 2.05))]), y1, 0.07, RUST, IRON, us=1.0)
        # The upper flight starts from the lower gallery: a small balcony carries it.
        c = pol(a1, DRUM - 1.75 - 1.42, 0)
        flat(Point(c[0], c[2]).buffer(1.95, 8), GALLERY - 0.005, 0.08, RUST, IRON, us=1.0)
        for d in (-0.8, 0.8):
            m.rod([vec(c[0], GALLERY - 0.1, c[2]) + pol(a1 + np.pi + d, 1.2, 0), pol(a1 + d * 0.12, DRUM - 0.05, GALLERY - 2.2)], 0.05, RUST, IRON, 6)

    # ---------------------------------------------------------------- what the game reads

    m.footprint(-36, -12, 73, 24)
    m.footprint(-15, -16, 30, 35)
    m.clearing(0, 26, 12, 0.8)
    m.pool(shapely.geometry.polygon.orient(Point(0, 0).buffer(6.8, 20).difference(Point(0, 0).buffer(3.8, 14)), 1.0), FLOOR + 0.36, "bassin")
    m.pool(rect(14.2, -HALF + 0.25, 35.0, HALF - 0.25).difference(Point(0, 0).buffer(ROT + 0.05, 24)), FLOOR + 0.15, "nappe")
    for a in np.radians([60, 105, 150, 200, 250, 295, 340]):
        m.plant("curtain", pol(a, DRUM - 1.5, GALLERY - 0.08), n=-pol(a, 1, 0), w=1.8, l=float(rng.uniform(1.4, 4.2)))
        m.plant("curtain", pol(a + 0.2, DRUM - 1.35, SPRING - 0.08), n=-pol(a, 1, 0), w=1.6, l=float(rng.uniform(1.6, 5.0)))
    for x in np.arange(-32, -11, 4.2):
        for s in (-1, 1):
            m.plant("curtain", vec(x, GALLERY - 0.08, s * (INNER - 1.5)), n=vec(0, 0, -s), w=2.2, l=float(rng.uniform(1.2, 4.0)))
    m.pool(rect(-2.5, CANAL[0] + 0.25, 2.5, CANAL[1] - 0.25), BROOK, "canal")
    # Ivy over the glass, the plinths and the pavilion; roots of it hanging from every ring.
    for s in (-1, 1):
        for x in np.arange(-33.0, -11.0, 3.0):
            k = rng.random()
            if k < 0.45:
                m.plant("carpet", vec(x + 1.5, rng.uniform(1.4, 2.2), s * (HALF + 0.14)), n=vec(0, 0, s), w=2.9, h=float(rng.uniform(2.4, 4.0)))
            elif k < 0.85:
                m.plant("ivy", vec(x + 1.5, 0.4, s * (HALF + 0.30)), n=vec(0, 0, s), w=2.8, h=1.5)
    for z, h in ((-9.8, 7.0), (-3.4, 5.6), (9.4, 7.4)):
        m.plant("carpet", vec(WEST + 1.1, h / 2, z), n=vec(-1, 0, 0), w=2.4, h=h)
    m.plant("carpet", vec(3.4, 4.2, ROT + 3.92), n=vec(0, 0, 1), w=1.9, h=8.0)
    m.plant("carpet", vec(4.98, 3.8, ROT + 1.9), n=vec(1, 0, 0), w=3.0, h=7.4)
    m.plant("curtain", vec(-0.6, 5.5, ROT + 3.95), n=vec(0, 0, 1), w=2.6, l=2.2)
    m.plant("curtain", vec(1.2, 8.3, ROT + 4.15), n=vec(0, 0, 1), w=4.2, l=2.8)
    for k in range(34):
        a = rng.uniform(0, TAU)
        r, y = [(DRUM - 0.3, SPRING), (DRUM - 1.45, SPRING - 0.1), (DRUM - 1.45, GALLERY - 0.1), (8.7, 22.8)][k % 4]
        if ok(pol(a, r, y), 1.0):
            m.plant("strand", pol(a, r, y), n=-pol(a, 1, 0), l=float(rng.uniform(1.8, 4.8)))
    for x in np.arange(-33.0, -11.0, 1.5):
        for s in (-1, 1):
            if rng.random() < 0.55:
                t = rng.uniform(0.15, 1.2)
                m.plant("strand", vec(x, CLERE + (TOP - CLERE) * np.sin(t) - 0.3, s * INNER * np.cos(t) * 0.94), n=vec(0, 0, -s), l=float(rng.uniform(1.5, 4.6)))
    for k in range(120):
        x, z = rng.uniform(-33, 33), rng.uniform(-10.4, 10.4)
        if np.hypot(x, z) < 7.4 or (abs(z) < 1.4 and x < 0) or (x > 14 and rng.random() < 0.5):
            continue
        m.plant("set", vec(x, FLOOR - 0.01, z), n=UP, name=str(rng.choice(["fern", "fern", "hogweed", "dock", "nettle", "empodium"])), s=float(rng.uniform(0.6, 1.3)))
    for s in (-1, 1):
        for z in np.arange(CANAL[0], CANAL[1] + 1, 2.4):
            m.plant("drift", m.on_ground(s * 4.2, z), name="fern" if rng.random() < 0.5 else "hogweed", r=1.4, n=5, lo=0.8, hi=1.4)
        for z in (24.5, 29.0, 34.5):
            m.plant("bush", m.on_ground(s * (7.6 + rng.uniform(-0.6, 1.4)), z), s=float(rng.uniform(0.7, 1.2)))
    for x, z in ((-31, 0), (-27, -0.8), (-19, 0.8), (-16.5, 0.6)):
        m.plant("garden", (x, FLOOR + 0.34, z), hx=1.4, hz=1.4, r=1.0)
    for s in (-1, 1):
        for x in (-30, -24, -18):
            m.plant("garden", (x, FLOOR + 0.34, s * 8.4), hx=2.2, hz=0.9, r=1.0)
    m.plant("garden", (0, FLOOR + 0.45, 0), hx=2.3, hz=2.3, r=1.0)
    for x, z, s in ((20, -13, 1.3), (27, 12.5, 1.5), (36, 0, 1.2), (34, -9, 1.0), (-13, 15.5, 1.1), (14, 14.5, 1.2), (4.5, -17.5, 1.4), (-6, 21, 0.8), (6.5, 21.5, 0.9), (-37.5, 8, 1.2), (-37.5, -8.5, 1.0)):
        m.plant("bush", m.on_ground(x, z), s=s)
    # Around the walls: what came out through them, and flower beds that sow themselves every year.
    for k in range(64):
        a = rng.uniform(0, TAU)
        side = rng.choice([-1, 1])
        x, z = rng.uniform(-38, 36), side * (HALF + rng.uniform(1.2, 6.5))
        if np.hypot(x, z) < ROT + 1.4 or (abs(x) < 8 and z > 0):
            continue
        y = m.ground(x, z)
        if k % 3 == 0:
            m.copy(f"orangerie_banane{k % 2}", (x, y, z), float(rng.uniform(0, 360)), float(rng.uniform(0.7, 1.15)))
        elif k % 3 == 1:
            m.copy(f"orangerie_monstera{k % 3}", (x, y, z), float(rng.uniform(0, 360)), float(rng.uniform(1.0, 1.5)))
        else:
            m.plant("bush", (x, y, z), s=float(rng.uniform(0.8, 1.4)))
    for k in range(90):
        a, r = rng.uniform(0, TAU), rng.uniform(16, 44)
        x, z = np.cos(a) * r * 1.15, np.sin(a) * r * 0.85
        if abs(z) < 14 and abs(x) < 38 or abs(x) < 4.5 and z > 0:
            continue
        m.plant("drift", m.on_ground(x, z), name=["gazania", "daisy", "amaranth", "heliophila", "hogweed", "fern"][k % 6], r=2.6, n=13, lo=0.8, hi=1.4)
    for s in (-1, 1):
        for z in np.arange(CANAL[0], CANAL[1] + 5, 1.6):
            m.plant("drift", m.on_ground(s * 3.7, z), name="gazania" if int(z) % 2 else "daisy", r=0.9, n=9, lo=0.8, hi=1.3)
    # Ivy that can be climbed: the northern bite, the porch, the western pavilion.
    m.climb((-3.3, 4.0, ROT + 3.45), (0, 0, 1), 1.0, 4.2)
    m.climb((WEST + 1.45, 4.0, -9.6), (-1, 0, 0), 1.3, 4.3)
    m.climb((3.2, 3.9, -ROT - 0.0), (0.2, 0, -1), 1.3, 3.8)
    for a in (30, 100, 170, 240, 310):
        m.anchor(pol(np.radians(a), DRUM - 1.3, SPRING + 1.0))
    m.anchor((0, 28.9, 2.9), (0, 28.9, -2.9), (-22, TOP + 0.3, 0), (-32, TOP + 0.3, 0), (0, 10.6, ROT + 3.4), (18, GALLERY + 0.9, -5.1), (WEST + 1.6, 8.6, 0), (-14, GALLERY + 0.9, 5.1))
    m.vista(pol(a1 + 0.5, DRUM - 0.7, SPRING), "Couronne de la Grande Serre", vec(0, 8, 0))
    m.vista(vec(0, DOME[-1][1] + 0.05, 2.4), "Lanternon de la Grande Serre", vec(60, 5, -20))
    m.relic(vec(-33.0, FLOOR + 0.80, 3.4), "Registre des boutures",
            "« Oranger de Lise, greffé le jour de la naissance. Palmier du bassin : a touché le verre cette nuit, je n’ai pas dormi. » — Dernière page : « J’ai ouvert tous les châssis. Qu’ils aillent où ils veulent. »", 90)
    m.relic(pol(a1 + 0.9, DRUM - 0.8, SPRING + 0.01), "Billet plié sous la coupole",
            "D’ici on voit le bal, disait-elle. Il n’y a plus de bal, mais il y a encore d’ici.", 40)
    m.thing("etabli", (-33.0, FLOOR, 3.4), 90, 0.9)
    m.thing("tabouret", (-31.9, FLOOR, 3.7), 40, 0.7)
    m.thing("etagere", (-34.0, FLOOR, 5.6), 90, 0.8)
    m.thing("lanterne", (-33.0, FLOOR + 0.80, 2.7), 0)
    m.lamp((-33.0, FLOOR + 1.0, 2.7), 0.8, 5.5)
    for n, x, z, d in (("wilds/arrosoir", -33.1, 2.2, 40), ("wilds/pot", -32.2, 5.0, 0), ("wilds/pot", -31.8, 5.4, 80), ("wilds/jardiniere", -10.6, 5.2, 15), ("wilds/semis", -33.0, 4.1, 5), ("wilds/beche", -34.2, 1.6, 0), ("wilds/pot", 8.9, 3.6, 20), ("wilds/pot", -8.7, -3.9, 0), ("wilds/pot", 8.8, -3.2, 130), ("wilds/jardiniere", -12.0, -5.4, 170)):
        m.thing(n, (x, FLOOR + (0.8 if n in ("wilds/semis", "wilds/arrosoir") else 0.0), z), d, 0.7 if "pot" in n or "jard" in n else 0.0)
    m.thing("banc", (-8.6, FLOOR, 2.0), 90, 0.9)
    m.thing("banc", (2.0, FLOOR, 8.7), 0, 0.9)
    m.thing("buste", (-14.2, FLOOR + 0.95, 0), 90)
    for s, k in ((-1, 0), (1, 1), (1, 2)):
        z = np.array([CANAL[0] + 2.0, sum(CANAL) / 2, CANAL[1] - 2.0])[k]
        m.thing("wilds/pot", (s * 5.2, m.ground(s * 5.2, z) + 1.09, z), 30 * k, 0.0)
    with m.piece("pierre", **look):
        m.box((-14.2, FLOOR + 0.45, 0), (0.62, 1.0, 0.62), ASHLAR, solid=True, wear=0.6)
    m.gather("herb", (-29.0, FLOOR + 0.35, 1.2), (-20.0, FLOOR + 0.35, -1.0), (-23.5, FLOOR + 0.35, 8.2))
    m.gather("mushroom", (4.6, m.ground(4.6, -16.2), -16.2), (-14.0, FLOOR, 9.6))
    m.gather("crystal", (21.0, FLOOR + 0.05, -4.2), (28.0, FLOOR + 0.05, 6.0), (3.0, FLOOR + 0.44, -2.1))
    m.gather("honey", pol(np.radians(75), DRUM - 0.5, SPRING + 1.7))
    m.gather("copper", (26.0, FLOOR + 0.02, -8.0))
    m.lamp((0, 6.0, 0), 0.8, 17.0, (0.62, 1.0, 0.55), "day")
    m.lamp((-22, 6.0, 0), 0.7, 14.0, (0.62, 1.0, 0.55), "day")
    if "loin" in only or not only:
        far(folder)
        small(folder)
    m.save(folder, only=only or None)


def small(folder):
    """Plants stood many times in the beds."""
    def out(name, b, f):
        save_raw(folder, name, {"palm_bark" if "banane" in name else "bark": b, "leaf_palm": f}, lod_over=300)
    for i in range(3):
        out(f"orangerie_banane{i}", *banana((0, 0, 0), 3.0, 71 + i, 11, 2.65))
        out(f"orangerie_monstera{i}", *monstera((0, 0, 0), 900 + i, 11, 0.8))
    out("orangerie_liane", *monstera((0, 0, 0), 77, 42, 0.74, climb=6.0, around=0.17))


def far(folder):
    """Silhouette seen from the other end of the map."""
    m = Place("orangerie", 1)
    pol = lambda a, r, y: vec(np.cos(a) * r, y, np.sin(a) * r)

    def quad(q, seed, algae=0.4, gone=4):
        q = np.asarray(q, float)
        n = unit(np.cross(q[1] - q[0], q[3] - q[0]))
        m.add(q, n, [[0, 0], [6, 0], [6, 10], [0, 10]], 0, [[0, 1, 2], [0, 2, 3]], seed, gone, tan=unit(q[1] - q[0]), surf="pane", occ=algae)
    with m.piece("loin"):
        k = 12
        for i in range(k):
            a, b = i * TAU / k, (i + 1) * TAU / k
            for q0, q1 in zip(DOME[[0, 2, 4, 6]], DOME[[2, 4, 6, 7]]):
                quad([pol(b, *q0), pol(a, *q0), pol(a, *q1), pol(b, *q1)], i / k)
                m.bar(pol(a, *q0), pol(a, *q1), 0.3, 0.3, RUST, IRON, caps=False)
            quad([pol(b, DRUM, 7.4), pol(a, DRUM, 7.4), pol(a, DRUM, 14), pol(b, DRUM, 14)], i / k)
            quad([pol(b, ROT, 0), pol(a, ROT, 0), pol(a, ROT, 3.4), pol(b, ROT, 3.4)], i / k)
            quad([pol(b, ROT, 3.4), pol(a, ROT, 3.4), pol(a, DRUM, 7.4), pol(b, DRUM, 7.4)], i / k)
        m.lathe((0, 28.2, 0), [(1.8, 0), (1.8, 3.2), (2.2, 3.3), (0.6, 4.3), (0.35, 5.2), (0.0, 6.8)], RUST, IRON, 6)
        for x0, x1 in ((-34, -11), (11, 22)):
            for s in (-1, 1):
                prof = [(HALF, 0), (HALF, EAVE), (9.4, 6.2), (INNER, GALLERY), (INNER, CLERE), (4.4, 12.6), (0, TOP)]
                for q0, q1 in zip(prof[:-1], prof[1:]):
                    q = [vec(x0, q0[1], q0[0] * s), vec(x1, q0[1], q0[0] * s), vec(x1, q1[1], q1[0] * s), vec(x0, q1[1], q1[0] * s)]
                    quad(q if s > 0 else q[::-1], 0.3)
        m.box((WEST + 1.8, 3.6, 0), (0.8, 8.6, 2 * HALF), ASHLAR)
        m.box((0, 4.5, ROT + 2), (8.8, 9.4, 4), ASHLAR)
    for name in list(m.pieces):
        m.parts = m.pieces[name]["parts"]
        out = {}
        for surf in m.parts:
            g = m.merged(surf)
            if surf == "wall":
                col = np.stack([(g["layer"] * 8 + 4) / 255, np.full(len(g["pos"]), 0.85), g["wear"], (g["tint"] * 8 + 4) / 255], 1)
            else:
                col = np.stack([g["layer"] / 31, g["wear"], g["occ"], g["tint"] / 31], 1)
            out[surf] = {**{k: g[k] for k in ("pos", "nrm", "tan", "uv", "tri")}, "col": col}
        save_raw(folder, "orangerie_loin", out, lod_over=10 ** 9)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
