"""Le Verger clos: a walled orchard. Pears and apples trained along the walls have gone wild over the top;
in the middle, crooked trees in rows, hives that still hum, a stone basin, and the gardener's shed as they left it.

    python wilds_verger.py <raw folder> [piece ...]
"""
import sys

import numpy as np
import shapely
from shapely.geometry import Point, Polygon, box as rect

from camp_models import BOARDS, OCHRE, RAW, TIMBER
from ruinlib import ASHLAR, BRICK, PLANKS, RENDER, RUST, SECTION, SLATE, UP, Collapse, noise, unit, vec
from ruins_models import CREAM as BUTTER, GREY, IRON, OCHRE as YELLOW, SAGE, SLATEBLUE, TURQUOISE, WHITE, arch
from wilds_hut import Local, planks, gable_roof
from wilds_kit import TAU, save_raw
from wilds_place import Place, ring
from wilds_plants import citrus, espalier

X, Z = 25.0, 19.0                # half sizes inside the walls
T, H = 0.55, 3.3


def trees(folder):
    """Models repeated over the orchard: three standard trees, three trained ones."""
    reds, golds, plums = (0.30, 0.040, 0.018), (0.42, 0.27, 0.04), (0.08, 0.025, 0.07)
    for i, (h, s, n, c) in enumerate(((4.6, 2.0, 60, reds), (5.4, 2.3, 50, golds), (4.0, 1.8, 70, reds))):
        bark, leaves, balls = citrus((0, 0, 0), h, 70 + i, s, n, c, 0.05)
        save_raw(folder, f"verger_arbre{i}", {"bark": bark, "leaf_citrus": leaves, "glow": balls}, lod_over=2000)
    for i, (l, h, c) in enumerate(((5.2, 3.0, golds), (4.6, 3.3, reds), (5.6, 2.7, plums))):
        bark, leaves, balls = espalier(l, h, 80 + i, color=c)
        save_raw(folder, f"verger_palmette{i}", {"bark": bark, "leaf_citrus": leaves, "glow": balls}, lod_over=2000)


def main(folder, only):
    m = Place("verger", 55)
    rng, g = m.rng, m.on_ground
    look = {"paint": (0.66, 0.58, 0.45), "moss": 1.0}
    F = Collapse(5)
    F.bite((X, 2.6, 6.5), (2.6, 3.6, 3.2), 0.3)               # breach to the east, towards the water
    F.bite((-9.0, 3.6, -Z), (3.6, 1.6, 1.6), 0.3)
    F.bite((14.0, 3.5, Z), (3.0, 1.3, 1.6), 0.3)
    gate = arch(X + T - 1.7, -1.2, X + T + 1.7, 3.0, rise=0.9)
    door = arch(Z + 5.4, -1.2, Z + 6.6, 2.15, rise=0.3)
    corners = [(-X - T, -Z - T), (X + T, -Z - T), (X + T, Z + T), (-X - T, Z + T)]
    k0 = dict(us=np.arange(0, 60, 1.35), vs=np.arange(-1, 6, 0.95), chips=0.5, bevel=0.04, back=BRICK, res=0.4)
    coat = lambda u, v: (RENDER if noise(np.array([[u * 0.21, v * 0.5, 2.0]]), 6)[0] > 0.18 else ASHLAR, 0)
    warm = lambda u, v: (RENDER if noise(np.array([[u * 0.23, v * 0.5, 7.0]]), 6)[0] > 0.26 else BRICK, 0)
    with m.piece("murs", **look):
        # South, east, north, west; the plain faces look out, the brick keeps the heat inside.
        for (a, b), holes in zip(((corners[3], corners[2]), (corners[2], corners[1]), (corners[1], corners[0]), (corners[0], corners[3])), ([gate], [], [], [door])):
            L = float(np.hypot(b[0] - a[0], b[1] - a[1]))
            poly = rect(0, -1.0, L, H)
            for h in holes:
                poly = poly.difference(h)
            m.wall(a, b, poly, T, ASHLAR, F, front_cell=coat, back_cell=warm, **k0)
            # Coping of slate slabs, a few slipped.
            A, B = vec(a[0], 0, a[1]), vec(b[0], 0, b[1])
            u = unit(B - A)
            n = np.cross(u, UP)
            s = 0.0
            while s < L:
                w = rng.uniform(0.7, 1.2)
                c = A + u * (s + w / 2) - n * T / 2 + UP * (H + 0.05)
                if F(c[None], -0.15)[0] > 0 and rng.random() > 0.05:
                    m.box(c + UP * rng.uniform(-0.01, 0.02), (T + 0.26, 0.075, w - 0.015), SLATE, x=n + UP * rng.normal() * 0.03, wear=float(rng.uniform(0.3, 0.8)), solid=True)
                s += w
            for s in np.arange(4.2, L - 2, 6.4):
                c = A + u * s + n * 0.22
                if not any(h.buffer(0.6).contains(Point(s, 1.0)) for h in holes):
                    m.box(c + UP * 0.95, (0.62, 3.9, 0.52), ASHLAR, x=u, wear=0.4, solid=True)
                    m.box(c + UP * 2.95 , (0.70, 0.12, 0.62), ASHLAR, x=u, wear=0.7)
        # Gate: two pillars with stone fruit baskets, one leaf of the grille still up.
        for s in (-1, 1):
            c = vec(s * 2.35, 0, Z + T / 2)
            for y in np.arange(-0.6, 3.9, 0.5):
                m.box(c + UP * (y + 0.25), (0.92 if int(y * 2) % 2 else 0.98, 0.49, 0.92), ASHLAR, wear=float(rng.uniform(0.2, 0.6)), solid=True)
            m.box(c + UP * 4.0, (1.2, 0.2, 1.2), ASHLAR, wear=0.6)
            m.lathe(c + UP * 4.1, [(0.0, 0), (0.24, 0), (0.18, 0.12), (0.16, 0.22), (0.42, 0.42), (0.50, 0.62), (0.44, 0.66), (0.0, 0.70)], ASHLAR, 0, 16)
            for _ in range(7):
                a, r = rng.uniform(0, TAU), rng.uniform(0, 0.3)
                m.chunk(c + vec(np.cos(a) * r, 4.86 + 0.12 * (0.3 - r) / 0.3, np.sin(a) * r), (0.24, 0.22, 0.24), ASHLAR)
        for s, turn in ((-1, 1.9), (1, 0.5)):
            o = vec(s * 1.66, 0.06, Z + T / 2)
            d = vec(-s * np.cos(turn), 0, -np.sin(turn))
            for y in (0.12, 1.15, 2.05):
                m.bar(o + UP * y, o + d * 1.6 + UP * (y - 0.06 * (s > 0)), 0.035, 0.05, RUST, IRON)
            for k in range(12):
                q = o + d * (0.06 + k * 0.137)
                m.rod([q + UP * 0.06, q + UP * (2.05 + 0.42 * np.sin(k / 11 * np.pi / 2))], 0.011, RUST, IRON, 5)
        m.stones([(X + rng.normal() * 1.8 + 0.8, 6.5 + rng.normal() * 1.9) for _ in range(26)], (0.7, 0.45, 0.5), ASHLAR, 0.45)
    # ---- the basin in the middle, four paths of worn slabs
    with m.piece("allees", **look):
        n = 16
        for k in range(n):
            a = (k + 0.5) * TAU / n
            o = vec(np.cos(a), 0, np.sin(a))
            p = o * 2.75
            m.box((p[0], 0.30, p[2]), (0.42, 0.95, 2 * 2.95 * np.tan(np.pi / n) - 0.015), SECTION, x=o, wear=float(rng.uniform(0.3, 0.7)), solid=True)
            m.box((p[0], 0.82, p[2]), (0.60, 0.12, 2 * 3.05 * np.tan(np.pi / n) - 0.01), SECTION, x=o, wear=0.7)
        m.pool(ring(0, 0, 2.6, 20), 0.62, "bassin")
        m.lathe(vec(0, -0.3, 0), [(0.0, 0), (0.42, 0), (0.42, 0.7), (0.24, 0.9), (0.20, 1.5), (0.34, 1.62), (0.95, 1.92), (1.02, 2.06), (0.94, 2.08), (0.30, 1.86), (0.0, 1.84)], SECTION, 0, 24, solid=True)
        for d, L0, L1 in ((90, 3.4, Z - 0.3), (180, 3.4, X - 6), (0, 3.4, X - 1), (270, 3.4, Z - 5.5)):
            a = np.radians(d)
            o, s = vec(np.cos(a), 0, np.sin(a)), vec(-np.sin(a), 0, np.cos(a))
            r = L0
            while r < L1:
                w = rng.uniform(0.7, 1.2)
                for q in (-0.55, 0.55):
                    if rng.random() < 0.82:
                        p = o * (r + w / 2) + s * (q + rng.normal() * 0.05)
                        m.box((p[0], m.ground(p[0], p[2]) + 0.01 + rng.uniform(-0.03, 0.03), p[2]), (w - 0.06, 0.12, 1.02), SECTION, x=unit(o + UP * rng.normal() * 0.03 + s * rng.normal() * 0.05), wear=float(rng.uniform(0.3, 0.8)))
                r += w
    # ---- pigeon tower in the north-west corner
    tx, tz, top = -X + 1.0, -Z + 1.0, 8.6
    with m.piece("pigeonnier", **look):
        m.turret(tx, tz, 2.6, -0.8, top + 0.02, 0.5, ASHLAR, gaps=((45, 20, -1.0, 2.15), (45, 20, 5.7, 7.9)), slits=((160, 3.6), (250, 5.4), (200, 7.4), (340, 3.0)), sides=34)
        m.iron_stair((tx, tz), 1.35, m.ground(tx, tz) + 0.05, top + 0.05, 2.6, SLATE, 0, tread=0.10, core=0.12, rail=True, start=np.radians(-90))
        end = -90 + 2.6 * 360
        # Floor under the lantern, open over the stair.
        hole = Polygon([(tx, tz)] + [(tx + np.cos(np.radians(d)) * 1.5, tz + np.sin(np.radians(d)) * 1.5) for d in np.arange(end - 200, end + 1, 12)])
        m.deck(ring(tx, tz, 3.15, 20).difference(hole), top + 0.08, along=30)
        with m.on("wood"):
            for d in np.arange(0, 360, 30):
                o = vec(np.cos(np.radians(d)), 0, np.sin(np.radians(d)))
                m.log(vec(tx, top - 0.05, tz) + o * 3.0, vec(tx, top - 1.1, tz) + o * 2.45, 0.07, TIMBER, RAW, 6, 0.01, solid=False)
        with m.fine(130):
            m.rail([vec(tx + np.cos(np.radians(d)) * 3.0, top + 0.08, tz + np.sin(np.radians(d)) * 3.0) for d in np.arange(0, 361, 24)], 1.0, 1.4, rope=False)
        # Lantern: six posts and a slate cone with a hole where the birds go in.
        with m.on("wood"):
            for d in np.arange(15, 375, 60):
                o = vec(np.cos(np.radians(d)), 0, np.sin(np.radians(d)))
                m.log(vec(tx, top, tz) + o * 2.1, vec(tx, top + 2.45, tz) + o * 2.1, 0.075, TIMBER, RAW, 7, 0.01)
                m.log(vec(tx, top + 2.4, tz) + o * 2.75, vec(tx, top + 4.7, tz), 0.06, TIMBER, RAW, 6, 0.01, solid=False)
        for r in range(9):
            r0, r1 = 2.95 * (1 - r / 9.6), 2.95 * (1 - (r + 1.25) / 9.6)
            y0, y1 = top + 2.42 + 2.3 * r / 9.6, top + 2.46 + 2.3 * (r + 1.25) / 9.6
            count = max(6, int(TAU * r0 / 0.42))
            for k in range(count):
                a = (k + 0.5 * (r % 2)) * TAU / count
                if rng.random() < 0.06 or (abs((np.degrees(a) - 200 + 180) % 360 - 180) < 26 and 2 < r < 6):
                    continue
                o = vec(np.cos(a), 0, np.sin(a))
                m.bar(vec(tx, y0, tz) + o * r0, vec(tx, y1, tz) + o * max(r1, 0.05), TAU * r0 / count * 0.98, 0.022, SLATE, up=unit(o * 0.6 + UP), wear=float(rng.random()))
    m.vista((tx + 2.45, top + 0.10, tz + 1.4), "Pigeonnier du Verger", vec(60, 2, 60))
    m.climb((tx, 4.6, tz - 2.62), (0, 0, -1), 1.1, 4.4)
    m.climb((tx - 2.62, 4.6, tz), (-1, 0, 0), 1.1, 4.4)
    m.anchor((tx, top + 4.9, tz), (tx + 2.9, top + 0.4, tz + 0.4))
    # ---- the gardener's shed, against the northern wall
    S = Local(vec(8.0, 0.16, -Z + 2.35), 0)
    w, d, h = 6.4, 4.2, 2.5
    with m.piece("cabane", **look):
        m.box(S(0, -0.12, 0), (w + 0.5, 0.26, d + 0.5), ASHLAR, wear=0.6, solid=True)
        # Low walls of rubble, boards above.
        for a, b, holes in (((-w / 2, d / 2), (w / 2, d / 2), [(1.0, -0.1, 2.1, 2.05), (3.0, 0.92, 5.6, 1.95)]), ((w / 2, d / 2), (w / 2, -d / 2), [(1.4, 0.95, 2.8, 1.85)]),
                            ((w / 2, -d / 2), (-w / 2, -d / 2), []), ((-w / 2, -d / 2), (-w / 2, d / 2), [(1.5, 0.95, 2.7, 1.85)])):
            W = float(np.hypot(b[0] - a[0], b[1] - a[1]))
            gable = abs(a[0] - b[0]) < 0.1
            planks(m, S, a, b, 0.0, h, holes, top=(lambda u, W=W: h + 1.5 * (1 - abs(u / W * 2 - 1)) - 0.05) if gable else None)
            u = unit(vec(b[0] - a[0], 0, b[1] - a[1]))
            s = 0.0
            while s < W:
                q = min(rng.uniform(0.35, 0.6), W - s)
                if not any(lo < s + q / 2 < hi and v0 < 0.4 for lo, v0, hi, v1 in holes):
                    for y in (0.14, 0.42):
                        m.box(S(a[0] + u[0] * (s + q / 2), y, a[1] + u[2] * (s + q / 2)) + np.cross(u, UP) * 0.05, (q - 0.02, 0.27, 0.20), ASHLAR, x=u, wear=float(rng.uniform(0.3, 0.8)))
                s += q
            with m.on("wood"):
                at = lambda s, y: S(a[0] + u[0] * s, y, a[1] + u[2] * s)
                for lo, v0, hi, v1 in holes:
                    for p, q in ((at(lo, max(v0, 0)), at(lo, v1)), (at(hi, max(v0, 0)), at(hi, v1)), (at(lo - 0.08, v1), at(hi + 0.08, v1)), (at(lo - 0.08, v0), at(hi + 0.08, v0))):
                        if v0 > 0 or abs(p[1] - q[1]) > 0.1 or p[1] > 1:
                            m.bar(p, q, 0.10, 0.12, TIMBER, RAW, up=np.cross(u, UP), wear=rng.random())
                    if v0 > 0.5:
                        for k in range(1, int((hi - lo) / 0.45)):
                            m.bar(at(lo + (hi - lo) * k / int((hi - lo) / 0.45), v0), at(lo + (hi - lo) * k / int((hi - lo) / 0.45), v1), 0.035, 0.05, TIMBER, RAW, up=np.cross(u, UP))
        gable_roof(m, S, w, d, h + 0.08, 1.5, over=0.55, rows=8)
        with m.on("wood"):
            for x in (-w / 2, 0, w / 2):
                m.log(S(x, h, -d / 2), S(x, h, d / 2), 0.075, TIMBER, RAW, 7, 0.01, solid=False)
            # Shelves of the back wall, bunches of herbs from the beam.
            for y in (1.15, 1.62):
                m.bar(S(-0.6, y, -d / 2 + 0.24), S(2.9, y, -d / 2 + 0.24), 0.34, 0.035, BOARDS, RAW, wear=0.6)
            for k in range(9):
                p = S(0, h - 0.08, -1.7 + k * 0.42) if k % 2 else S(-w / 2 + 0.12, h - 0.2, -1.6 + k * 0.36)
                m.rod([p, p - UP * 0.12], 0.006, CANVAS_DRY, OCHRE, 3)
                for _ in range(7):
                    q = vec(rng.normal() * 0.05, -rng.uniform(0.30, 0.46), rng.normal() * 0.05)
                    m.rod([p - UP * 0.10, p - UP * 0.10 + q], 0.013, CANVAS_DRY, (4, 3)[k % 2], 3, taper=2.2)
    on = lambda name, x, y, z, a=0.0, **k: m.thing(name, S(x, y, z), a, **k)
    on("wilds/etal", 1.7, 0.02, d / 2 - 0.62, 0, solid=0.9)
    on("wilds/etal", -1.9, 0.02, -d / 2 + 0.62, 0, solid=0.9)
    on("poele", 2.6, 0.02, -d / 2 + 0.75, 200, solid=0.8)
    on("fauteuil", 1.5, 0.02, -0.9, 215, solid=0.8)
    on("panier", 2.7, 0.02, 0.7, 30)
    for k, (x, a) in enumerate(((1.1, 0), (1.6, 12), (2.2, -6))):
        on("wilds/semis", x, 0.86, d / 2 - 0.62, a)
    for k in range(6):
        on("wilds/pot", -0.3 + k * 0.42, 1.17, -d / 2 + 0.24, k * 50, scale=0.62)
    for k in range(4):
        on("wilds/pot", 0.2 + k * 0.6, 1.64, -d / 2 + 0.24, k * 70, scale=0.5)
    on("wilds/arrosoir", -2.8, 0.02, 0.9, 60)
    on("wilds/arrosoir", 2.75, 1.64, -d / 2 + 0.24, 20, scale=0.8)
    on("wilds/beche", -2.98, 0.45, 0.2, 90, tilt=(0, 8))
    on("wilds/beche", 3.4, 0.4, 2.45, 10, tilt=(12, 0))
    on("bol", -1.5, 0.82, -d / 2 + 0.55, 0)
    on("lanterne", -2.3, 0.82, -d / 2 + 0.5, 30)
    on("tabouret", -1.7, 0.02, -0.7, 0, solid=0.5)
    m.lamp(S(-2.1, 1.75, -d / 2 + 0.9), 0.7, 6.5)
    m.lamp(S(0.2, 1.6, 0.2), 0.8, 6.0, (0.92, 0.96, 1.0), "day")
    m.lamp(S(2.5, 0.7, -d / 2 + 1.2), 0.7, 3.5, (1.0, 0.45, 0.18), "fire")
    m.relic(S(-1.75, 0.83, -d / 2 + 0.72), "Almanach du jardinier",
            "« 3 mars : taillé les poiriers. 4 mars : ils sont tous partis, j’ai taillé la suite. 12 mai : fleurs. 30 septembre : quatre cents kilos de poires et personne à qui en donner. J’ai laissé le portail ouvert pour les bêtes. »", 10)
    m.climb(S(w / 2 + 0.08, 1.5, 0.9), (1, 0, 0), 0.8, 1.6)
    # ---- hives in a row, in the morning sun
    with m.piece("ruches", **look):
        for k in range(8):
            x, z = -X + 3.0, -6.5 + k * 1.75
            o = g(x, z)
            tilt = rng.normal() * 0.05
            for s in (-1, 1):
                for q in (-1, 1):
                    m.bar(o + vec(s * 0.2, -0.1, q * 0.2), o + vec(s * 0.2, 0.36, q * 0.2), 0.06, 0.06, PLANKS, GREY)
            y, tint = 0.36, (SLATEBLUE, BUTTER, SAGE, WHITE, YELLOW, TURQUOISE)[k % 6]
            for j in range(3 if k % 3 else 2):
                m.box(o + UP * (y + 0.13), (0.54, 0.255, 0.50), PLANKS, tint, x=vec(1, 0, tilt + rng.normal() * 0.02), wear=float(rng.uniform(0.5, 0.95)))
                y += 0.262
            m.box(o + UP * (y + 0.03), (0.64, 0.07, 0.60), RUST, 0, x=unit(vec(1, rng.normal() * 0.05, tilt)), wear=0.6)
            m.box(o + vec(0.33, 0.37, 0), (0.18, 0.02, 0.36), PLANKS, tint, wear=0.8)
            m.collide_box(o + UP * (y / 2), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.3, y / 2, 0.28))
            if k % 3 == 0:
                m.box(o + UP * (y + 0.13), (0.22, 0.14, 0.2), ASHLAR, wear=0.6)
    m.plan["bees"] = [g(-X + 3.6, -6.5 + k * 1.75, 0.7) for k in range(0, 8, 2)]
    m.gather("honey", g(-X + 3.9, -1.3, 0.05), g(-X + 3.9, 3.9, 0.05))
    # ---- trees
    k = 0
    for iz, z in enumerate((-10.5, -4.8, 4.8, 10.5)):
        for ix, x in enumerate((-17.5, -11.6, -5.8, 5.8, 11.6, 17.5)):
            if (ix, iz) in ((3, 0), (4, 0), (1, 2)):
                continue
            x0, z0 = x + rng.normal() * 0.35, z + rng.normal() * 0.35
            s = float(rng.uniform(0.85, 1.2))
            m.copy(f"verger_arbre{k % 3}", g(x0, z0), float(rng.uniform(0, 360)), s)
            with m.piece("allees", **look):
                m.collide_box(g(x0, z0, 1.1), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.16, 1.3, 0.16))
            m.plant("drift", g(x0, z0), name=["dock", "nettle", "periwinkle"][k % 3], r=1.5, n=5, lo=0.6, hi=1.0)
            k += 1
    for (a, b, inward) in (((-X + 5, -Z), (3.6, -Z), 0), ((12.6, -Z), (X - 2, -Z), 0), ((X, -Z + 3), (X, 2.6), -90), ((X, 11.5), (X, Z - 2), -90), ((X - 3, Z), (3.8, Z), 180), ((-3.8, Z), (-X + 3, Z), 180), ((-X, Z - 3), (-X, 9.0), 90), ((-X, 4.0), (-X, -Z + 6), 90)):
        a, b = np.array(a, float), np.array(b, float)
        L = np.linalg.norm(b - a)
        n = max(1, int(L / 5.4))
        for i in range(n):
            p = a + (b - a) * (i + 0.5) / n
            m.copy(f"verger_palmette{k % 3}", g(p[0], p[1]), inward, float(rng.uniform(0.9, 1.1)))
            k += 1
    for x, z, nx, nz, l in ((-12, Z + T, 0, 1, 2.6), (8, Z + T, 0, 1, 2.0), (X + T, -8, 1, 0, 2.4), (-X - T, 10, -1, 0, 2.6), (-15, -Z - T, 0, -1, 2.8), (17, -Z - T, 0, -1, 2.2), (4.5, -Z - T, 0, -1, 2.4)):
        m.plant("curtain", (x, H + 0.05, z), n=vec(nx, 0, nz), w=float(rng.uniform(2.6, 4.5)), l=l)
    m.climb((9.0, 1.7, Z + T + 0.02), (0, 0, 1), 1.6, 1.8)
    m.climb((-X - T - 0.02, 1.7, -4.0), (-1, 0, 0), 1.6, 1.8)
    m.relic((-0.62, 0.90, 2.72), "Collier de noyaux",
            "Des noyaux d’abricot percés, enfilés sur un fil de cuivre. Un par été passé ici. Le fil est noué après le dix-neuvième, et il restait de la place.", 0)
    m.gather("herb", g(-13.0, 7.6), g(15.0, 1.6), g(20.5, -14.5))
    m.gather("mushroom", g(X - 1.2, -Z + 1.4), g(12.4, -Z + 1.1))
    m.gather("copper", S(3.6, 0.02, -1.0))
    m.thing("echelle", g(11.6, 9.5), 24, tilt=(14, 0))
    m.thing("panier", g(10.6, 9.2), 0)
    m.thing("panier", g(-5.0, 3.6), 80)
    m.thing("banc", g(-3.6, -4.2), 35, 0.9)
    m.thing("wilds/jardiniere", g(4.2, -Z + 5.6), 12, 0.9)
    m.thing("wilds/jardiniere", g(11.2, -Z + 5.4), -4, 0.9)
    m.thing("tonneau_b", g(11.7, -Z + 1.0), 0, 0.8)
    for x, z, r in ((4.2, -Z + 5.6, 0.7), (11.2, -Z + 5.4, 0.7)):
        m.plant("garden", g(x, z, 0.42), hx=0.7, hz=0.3, r=1.0)
    m.footprint(3.8, -Z - 0.6, 8.4, 5.6)
    m.footprint(-3.2, -3.2, 6.4, 6.4)
    m.footprint(-X - 0.6, -Z - 0.6, 2 * X + 1.2, 1.2)
    m.footprint(-X - 0.6, Z - 0.6, 2 * X + 1.2, 1.2)
    m.footprint(-X - 0.6, -Z, 1.2, 2 * Z)
    m.footprint(X - 0.6, -Z, 1.2, 2 * Z)
    for x in (-15, 0, 15):
        m.clearing(x, 0, 19, 0.45)
    for k in range(26):
        x, z = rng.uniform(-X + 2, X - 2), rng.uniform(-Z + 2, Z - 2)
        if np.hypot(x, z) > 5 and not (3 < x < 13 and z < -12):
            m.plant("drift", g(x, z), name=["dandelion", "celandine", "dock", "sorrel"][k % 4], r=2.2, n=10, lo=0.7, hi=1.2)
    for x, z, s in ((-28.5, 12, 1.0), (28.5, 1, 1.0), (28, 11, 0.9), (-28.5, -10, 1.1), (6, 22, 0.8), (-9, 22.5, 0.9), (X - 2, Z - 2.4, 0.8)):
        m.plant("bush", g(x, z), s=s)
    m.save(folder, only=only or None)
    if not only or "arbres" in only:
        trees(folder)


CANVAS_DRY = 2                   # raw hemp of the camp's sheet: dried bunches

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
