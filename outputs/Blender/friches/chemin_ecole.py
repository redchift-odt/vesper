"""L'École du talus.   python chemin_ecole.py models <raw folder> [name ...]

A village school among the flowers: a stone house with a tall bell turret astride the ridge, a covered playground, a
yard with its hopscotch, its swing and its pump. An ash has grown in the classroom and nobody had the heart to move it.
Somebody keeps the master's lamp alight. Ways up: the stairs of the hall; the ladder of the playground roof, then the
dormer; a ladder goes on to the bell. Axes of the building: x along the front, z towards the yard; YAW turns it all.
"""
import math
import sys

import numpy as np
import shapely

import village_kit as V
from chemin_kit import CELLS_ as S, Lieu, X, Z, bite, blob, crest
from ruinlib import UP, rot, unit, vec
from village_kit import TAU, main
from village_rooms import bench, boards, ceiling, cushion, frame_storey, gable_top, hole, jars, rug, shell, shelves, table, win

YAW = math.radians(40)                           # the yard looks south-east, the bank rises behind
FLOOR = 0.15
Z0, D, W, H, RISE = -4.0, 7.6, 16.6, 3.6, 4.6    # the main house: front, depth, width, wall, roof
RIDGE = Z0 - D / 2
ATTIC = 3.72
TX, TW = -1.3, 3.6                               # bell turret: middle, width
DECK, PLATE = 8.45, 11.1                         # its floor, the head of its posts
PX, PW, PL = -5.8, 5.0, 9.0                      # covered playground: ridge, width, length


def T(p):
    return rot(UP, YAW) @ np.asarray(p, float)


def bell(m, c, r=0.38, h=0.60):
    m.turned(c, [(r, 0), (r * 1.02, 0.03), (r * 0.86, 0.12), (r * 0.66, 0.30), (r * 0.60, h * 0.82), (r * 0.48, h * 0.95), (0.05, h), (0.001, h + 0.01)], V.VERDIGRIS, V.METAL, 22)
    m.turned(c, [(r, 0), (r * 0.90, 0.02), (r * 0.78, 0.12), (r * 0.56, 0.32), (r * 0.48, h * 0.86), (0.001, h * 0.9)], V.IRON, V.METAL, 22)
    for y in (0.06, 0.34):
        m.turned(np.asarray(c, float) + UP * y, [(r * (0.97 if y < 0.1 else 0.66), 0), (r * (1.01 if y < 0.1 else 0.70), 0.012), (r * (0.95 if y < 0.1 else 0.65), 0.026)], V.BRASS, V.METAL, 22)


def maison(out):
    m = Lieu(801)
    r = m.rng
    ix, iz0, iz1 = W / 2 - 0.42, Z0 - 0.42, Z0 - D + 0.42
    see = dict(see=True)
    q = lambda x: x + W / 2                      # along the front, from its left corner
    b = lambda x: W / 2 - x                      # along the back
    with m.at((0, 0, 0), YAW):
        pane = dict(tint=V.FIR, see=True)
        shell(m, W, D, H, {0: [hole(q(TX), FLOOR, 1.9, 2.5, 0.5), win(q(-5.6), 0.95, "fen_b", V.FIR, V.FIR, **see), *[win(q(x), 0.95, "arche_a", **pane) for x in (2.5, 4.7, 6.9)]],
                           1: [win(2.1, 1.05, "fen_b", V.FIR, **see), win(5.6, 1.05, "fen_b", V.FIR, **see), dict(x=3.8, y=5.0, w=0.90, h=0.90, arch=1.0, k="oculus", tint=V.FIR, stone=False)],
                           2: [win(b(2.7), 1.0, "arche_a", **pane), win(b(6.3), 1.0, "arche_a", **pane), hole(b(-0.4), FLOOR, 1.5, 2.25, 0, "door", tint=V.FIR, ajar=1.8), win(b(-5.6), 0.95, "fen_a", V.FIR, V.FIR, **see)],
                           3: [hole(3.8, ATTIC + 0.02, 1.3, 1.9, 0.6)]},
              inner=(V.LIME, V.CREAM), z0=Z0, tops={1: gable_top(D, H, RISE), 3: gable_top(D, H, RISE)})
        # ------------------------------------------------------------ roofs: two halves, the turret between them
        prof = m.pitch(D / 2, RISE, 0.7)
        mid = vec(0, H, RIDGE)
        tl, tr, end = TX - TW / 2, TX + TW / 2, W / 2 + 0.5
        tint = (V.CLAY, V.RUST, V.OCHRE)
        cut = [(a, y) for a, y in prof if a > TW / 2 + 0.05]
        cut.append((TW / 2 + 0.02, float(np.interp(-(TW / 2 + 0.02), [-a for a, _ in prof], [y for _, y in prof]))))
        for s in (1, -1):
            holes = [(4.75 - (tr + end) / 2, 0.76, 1.7, 0.42, 1.0)] if s > 0 else [(4.9 - (tr + end) / 2, 0.80, 1.3, 0.30, 2.0), (1.9 - (tr + end) / 2, 0.35, 0.5, 0.12, 5.0)]
            m.slope(mid + X * (tr + end) / 2, X, end - tr, Z * s, prof, tint, 0.10, holes, board=(V.PLANK, V.SILVER))
            c = (tl - end) / 2
            holes = [(PX - c, 0.38, 0.86, 0.13, 0.0), (PX - c, 0.52, 0.86, 0.15, 0.0)] if s > 0 else [(-4.9 - c, 0.58, 1.05, 0.24, 4.0), (-7.2 - c, 0.34, 0.45, 0.11, 2.0)]
            m.slope(mid + X * c, X, end + tl, Z * s, prof, tint, 0.06, holes, board=(V.PLANK, V.SILVER))
            m.slope(mid + X * TX, X, TW, Z * s, cut, tint, 0.0)
        for a, e in ((tr, end), (-end, tl)):
            n = int((e - a) / 0.36)
            for i in range(n):
                x = a + (e - a) * (i + 0.5) / n
                if abs(x - 4.8) > 1.35 and r.random() > 0.07:
                    m.half_tile(mid + UP * (RISE + 0.045 - (0.08 if a > 0 else 0.05) * (1 - ((i + 0.5) / n * 2 - 1) ** 2)) + X * x, X, tint[0] if i % 5 else tint[-1])
        for e in (-1, 1):
            for s in (-1, 1):
                k = [mid + X * e * (end - 0.02) + Z * s * a + UP * (y - 0.13) for a, y in prof]
                for u, v in zip(k[:-1], k[1:]):
                    m.beam(u, v + unit(v - u) * 0.03, 0.055, 0.26, V.UMBER, bevel=0.01, up=unit(np.cross(X, v - u)) * s)
            m.spike(mid + X * e * (end - 0.05) + UP * (RISE + 0.1), 0.75)
        for x in (tl - 0.02, tr + 0.02, 3.4, 6.2, -5.8):       # trusses
            k = RISE * (1 - 2.05 / 3.8)
            m.beam((x, H + k, RIDGE - 2.12), (x, H + k, RIDGE + 2.12), 0.18, 0.22, V.UMBER)
            for s in (-1, 1):
                m.beam((x, H - 0.1, RIDGE + s * 3.55), (x, H + RISE - 0.35, RIDGE + s * 0.08), 0.16, 0.20, V.UMBER)
        m.chimney((-7.0, 6.3, -9.6), 3.0, smoke=False)
        # ------------------------------------------------------------ the dormer that gives on the playground roof
        f, yt = -4.62, 6.28
        back = RIDGE + 3.8 * (1 - (yt - H) / RISE)
        for s in (-1, 1):
            x = PX + s * 0.78
            m.wall(shapely.Polygon([(0, H + 0.62), (0, yt), (f - back, yt)]) if s > 0 else shapely.Polygon([(f - back, H + 0.62), (f - back, yt), (0, yt)]), (x, 0, f if s > 0 else back), -Z if s > 0 else Z, UP, 0.10, (V.PLANK, V.SILVER), (V.LIME, V.CREAM), solid=False)
            m.collide_box(vec(x - s * 0.05, 5.3, (f + back) / 2 + 0.3), X, UP, Z, vec(0.06, 0.95, 0.5))
            m.beam((x, 4.1, f + 0.02), (x, yt + 0.05, f + 0.02), 0.14, 0.14, V.UMBER)
            top = RIDGE + 3.8 * (1 - (yt + 0.75 - H) / RISE)
            l0, l1, l2 = f + 0.42, back - 0.15, top - 0.1
            c = (l0 + l2) / 2
            m.slope((PX, yt, c), Z, l0 - l2, X * s, [(1.12, -0.20), (0.78, 0.05), (0, 0.80)], tint, clip=[(0, l1 - c, l0 - c), (1, l2 - c, l0 - c)], rafters=False, solid=False)
        m.beam((PX - 0.95, yt, f + 0.03), (PX + 0.95, yt, f + 0.03), 0.16, 0.16, V.UMBER)
        m.beam((PX, yt + 0.1, f + 0.03), (PX, yt + 0.72, f + 0.03), 0.12, 0.12, V.UMBER)
        for i in range(8):
            m.half_tile((PX, yt + 0.86, f + 0.25 - i * 0.36), Z, tint[-1], 0.10)
        m.beam((PX - 0.7, H + 0.66, f + 0.05), (PX + 0.7, H + 0.66, f + 0.05), 0.16, 0.10, V.UMBER, solid=True)
        with m.at((PX + 0.80, 4.35, f + 0.06), 0.35):           # its shutter, folded back
            m.cube((0.36, 0.92, 0.02), (0.66, 1.75, 0.04), V.PAINT, V.FIR, bevel=0.01)
        # ------------------------------------------------------------ front: canopy, wisteria, name
        m.stone((TX, 0.05, Z0 + 0.42), (2.7, 0.16, 0.85), 0, bevel=0.04, solid=True)
        for s in (-1, 1):
            m.beam((TX + s * 1.25, 2.35, Z0 + 0.02), (TX + s * 1.25, 3.02, Z0 + 0.95), 0.11, 0.11, V.UMBER)
            m.beam((TX + s * 1.25, 3.02, Z0 - 0.05), (TX + s * 1.25, 3.02, Z0 + 1.15), 0.12, 0.12, V.UMBER)
        for i in range(3):
            m.part("glycine", (2.6 + i * 1.9, 3.22, Z0 + 0.10), 0.05 * i, 0, 1.25)
        m.part("rosier", (0.95, 0, Z0 + 0.04), 0, 0, 1.3)
        m.part("lanterne@jour", (TX, 2.98, Z0 + 0.85), 0.2, 0, 0.9)
        # Two leaves pushed back for good, a fanlight above them.
        m.door((TX - 0.46, FLOOR, Z0 - 0.24), 0.92, 2.0, 0, V.MADDER, 0.0, 2.35)
        m.door((TX + 0.46, FLOOR, Z0 - 0.24), 0.92, 2.0, 0, V.MADDER, math.pi, -1.75)
        m.beam((TX - 0.95, FLOOR + 2.06, Z0 - 0.24), (TX + 0.95, FLOOR + 2.06, Z0 - 0.24), 0.09, 0.09, V.MADDER, V.PAINT)
        for a in (0.42, 1.0, math.pi / 2, math.pi - 1.0, math.pi - 0.42):
            m.beam((TX, FLOOR + 2.08, Z0 - 0.24), (TX + math.cos(a) * 0.86, FLOOR + 2.08 + math.sin(a) * 0.40, Z0 - 0.24), 0.035, 0.035, V.MADDER, V.PAINT)
        # ------------------------------------------------------------ hall
        with m.into("wood"):
            for x, front, bk, door in ((0.70, V.CELADON, V.CREAM, 1.25), (-3.12, V.CREAM, V.OCHRE, 1.15)):
                g = shapely.box(0, 0, D - 0.84, H).difference(V.opening(door, FLOOR, 1.5, 2.3))
                m.wall(g, (x, 0, iz0), -Z, UP, 0.16, (V.LIME, front), (V.LIME, bk), (V.OAK, V.UMBER))
                for z in (iz0 - door - 0.78, iz0 - door + 0.78):
                    m.beam((x - 0.08, FLOOR, z), (x - 0.08, FLOOR + 2.36, z), 0.24, 0.11, V.UMBER, up=Z)
                m.beam((x - 0.08, FLOOR + 2.36, iz0 - door - 0.85), (x - 0.08, FLOOR + 2.36, iz0 - door + 0.85), 0.24, 0.11, V.UMBER)
        m.rect_floor(-3.2, 0.62, iz1, iz0, FLOOR, 0.14, (V.FAN, V.RAW), surf="wood")
        st = (-3.12, -1.34, -10.72, -6.48)
        m.stairs((-2.23, FLOOR, -10.70), (-2.23, ATTIC, -6.50), 1.74, V.UMBER, surf="wood")
        # The rope of the bell, worn bright at a child's height; a bigger knot, higher, for the tall ones.
        rope = vec(0.10, 0, -9.05)
        m.rope(rope + UP * 1.02, rope + UP * (PLATE - 0.2), 0, 0.017, 4)
        for y in (1.02, 1.55):
            with m.into("wood"):
                m.turned(rope + UP * (y - 0.05), [(0.018, 0), (0.042, 0.03), (0.042, 0.07), (0.018, 0.10)], V.HONEY, V.LINEN, 8)
        m.grow("cloche", rope + UP * 1.25)
        m.ecrit((0.52, 1.72, -7.6), 1.30, 0.617, -X, S["regle"], inside=True)
        m.cube((0.532, 1.72, -7.6), (0.02, 0.70, 1.40), V.OAK, V.UMBER, bevel=0.006, surf="wood")
        with m.at((0.52, FLOOR, -8.0), -math.pi / 2):
            m.prop("tabouret_bas", (1.4, 0, 0.35), 0.3, 1.0, inside=True)
        for k in range(5):                       # clogs, in pairs, smallest first
            for s in (-1, 1):
                z = -10.95 + 0.0
                m.cube((-1.05 + k * 0.30 + s * 0.055, FLOOR + 0.045, z + 0.06), (0.075, 0.08, 0.20 + k * 0.016), V.OAK, V.HONEY, x=vec(1, 0, 0.12 * s), bevel=0.03, surf="wood")
        # ------------------------------------------------------------ the master's study: the lamp is still lit
        boards(m, -ix, -3.2, iz1, iz0, FLOOR)
        m.prop("bureau", (-5.6, FLOOR, -5.05), 0.0, 1.0, 0.8, inside=True)      # under the window: the whole yard sees the lamp
        m.prop("lampe_huile", (-5.25, FLOOR, -5.0), 0.4, 1.0, on="bureau", inside=True)
        m.part("lanterne@dedans", (-5.95, 2.35, -4.95), 0.3, 0, 0.95)
        m.tube([(-5.95, 2.35, -4.95), (-5.95, ATTIC - 0.1, -4.95)], 0.008, V.IRON, sides=4)
        m.lamp((-5.95, 2.05, -4.95), 2.4, True)
        m.lamp((-5.60, 1.90, Z0 + 0.35), 2.2)
        m.prop("chaise_paille", (-5.5, FLOOR, -6.05), 3.0, 1.0, 0.5, inside=True)
        with m.at((-ix, FLOOR, -8.5), math.pi / 2):
            shelves(m, 3.4, 2.35, 5, things=0.25, full=0.75)
        m.prop("poele_faience", (-5.4, FLOOR, -10.75), 0.0, 0.9, 0.8, inside=True)
        m.prop("berceuse", (-4.0, FLOOR, -9.1), -1.9, 1.0, 0.5, inside=True)
        rug(m, (-5.4, FLOOR, -7.6), 2.0, 2.9, 0.06)
        m.prop("chat", (-5.3, FLOOR + 0.02, -7.3), 0.8, 1.0, inside=True)
        m.ecrit((-3.29, 1.75, -9.2), 0.62, 0.93, -X, S["chouette"], up=vec(0, 1, 0.02), inside=True)
        m.grow("but", (-5.2, FLOOR, -6.6), name="bureau du maître")
        # ------------------------------------------------------------ classroom
        gap = blob(4.9, 7.95, 0.80, 0.72, 3, 15)
        m.slab(shapely.box(0.62, -iz0, ix, -iz1).difference(gap), FLOOR, 0.14, (V.PARQUET, V.RAW), None, grid=1.0, surf="wood")
        for k in range(9):                       # boards lifted by the roots
            a = k * TAU / 9 + r.uniform(-0.2, 0.2)
            d = vec(math.cos(a), 0, math.sin(a))
            m.cube(vec(4.9, FLOOR + 0.07, -7.95) + d * 0.92, (0.62, 0.03, 0.14), V.PARQUET, V.RAW, x=unit(d - UP * 0.42), bevel=0.006, surf="wood")
            m.tube([vec(4.9, 0.32, -7.95) + d * 0.15, vec(4.9, 0.24, -7.95) + d * 0.6, vec(4.9, 0.17, -7.95) + d * 1.0, vec(4.9, 0.10, -7.95) + d * 1.5], 0.055, V.SILVER, V.OAK, 6, 0.4)
        m.weeds((4.9, 0.10, -7.95), 0.7, 0.6, 16, ("fern", "celandine", "daisy", "periwinkle"), 0.5, 0.9)
        m.weeds((4.9, FLOOR, -7.95), 1.6, 1.5, 12, ("clover", "sorrel", "empodium"), 0.4, 0.7)
        # Board, platform, the alphabet above.
        m.cube((1.42, FLOOR + 0.09, -8.75), (1.42, 0.18, 4.6), V.PLANK, V.UMBER, bevel=0.015, solid=True, surf="wood")
        with m.into("wood"):
            m.cube((0.735, 2.02, -8.8), (0.05, 1.98, 3.78), V.OAK, V.UMBER, bevel=0.015)
            m.cube((0.80, 1.02, -8.8), (0.12, 0.03, 3.6), V.OAK, V.UMBER, bevel=0.008)
            for k, z in enumerate((-7.6, -8.4, -9.5)):
                m.cube((0.80, 1.045, z), (0.02, 0.018, 0.07), V.LIME, (V.CHALK, V.ROSE, V.CELADON)[k], x=vec(1, 0, 0.4), bevel=0.004)
            m.cube((0.80, 1.07, -10.1), (0.06, 0.06, 0.16), V.FELT, V.UMBER, bevel=0.015)
        m.ecrit((0.768, 2.02, -8.8), 3.60, 1.80, X, S["tableau"], inside=True)
        m.ecrit((0.722, 3.25, -8.8), 3.40, 0.425, X, S["abc"], inside=True)
        m.prop("bureau", (1.60, FLOOR + 0.18, -9.9), -math.pi / 2, 0.95, 0.8, inside=True)
        m.prop("pomme", (1.55, FLOOR + 0.18, -9.6), 0.4, 1.0, on="bureau", inside=True)
        m.grow("relique", (1.75, FLOOR + 1.05, -9.95), id="appel", title="Cahier d’appel", text="« Lundi. Présents : onze. Absents : un, Tom, qui pêche. Mardi. Présents : douze, le frêne compris. Il pousse à la place de Tom. On l’a laissé faire : il ne bavarde pas et il tend toutes ses feuilles. »")
        for x, z, a, book in ((3.3, -5.75, 0.0, 1), (3.35, -10.35, 0.04, 0), (3.5, -7.6, 0.16, 2), (5.2, -5.7, -0.03, 0), (5.15, -10.4, -0.05, 3), (7.0, -5.8, 0.03, 2), (7.05, -10.3, 0.0, 1)):
            with m.at((x, FLOOR, z), -math.pi / 2 + a):
                pupitre(m, book)
        with m.at((6.75, FLOOR, -8.55), 0.75, turn=None):
            pupitre(m, 0)
        # Stove and its pipe.
        with m.into("wood"):
            c = vec(7.45, FLOOR, -7.35)
            m.turned(c, [(0.20, 0), (0.24, 0.05), (0.20, 0.12), (0.25, 0.18), (0.27, 0.45), (0.24, 0.78), (0.28, 0.82), (0.26, 0.88), (0.08, 0.95), (0.07, 1.0)], V.IRON, V.METAL, 18)
            m.tube([c + UP * 0.95, c + UP * 2.75, c + vec(0.10, 2.95, 0), c + vec(0.55, 3.0, 0)], 0.065, V.IRON, sides=10, taper=1.0)
            m.cube(c + vec(-0.255, 0.42, 0), (0.03, 0.20, 0.24), V.METAL, V.SOOT, bevel=0.01)
            m.collide_box(c + UP * 0.5, X, UP, Z, vec(0.26, 0.5, 0.26))
        m.ecrit((4.5, 1.95, iz1 + 0.012), 0.86, 1.29, Z, S["feuilles"], up=vec(-0.015, 1, 0), inside=True)
        m.cube((4.5, 2.61, iz1 + 0.03), (0.96, 0.035, 0.035), V.OAK, V.UMBER, bevel=0.01, surf="wood")
        m.ecrit((0.722, 1.12, -4.62), 0.32, 1.92, X, S["toise"], inside=True) if False else m.ecrit((3.75, 1.10, iz0 - 0.012), 0.42, 1.26, -Z, S["toise"], inside=True)
        m.ecrit((ix - 0.012, 1.55, -7.8), 0.62, 0.93, -X, S["chouette"], inside=True)
        line = [vec(3.0, 2.95, iz1 + 0.25), vec(7.6, 2.95, iz1 + 0.35)]
        t = np.linspace(0, 1, 9)
        m.tube(np.stack([line[0] * (1 - k) + line[1] * k - UP * 0.35 * 4 * k * (1 - k) for k in t]), 0.006, V.FLAX, V.LINEN, 4)
        for k, d in ((0.25, "dessin_0"), (0.42, "dessin_1"), (0.60, "dessin_2"), (0.78, "dessin_3")):
            p = line[0] * (1 - k) + line[1] * k - UP * (0.35 * 4 * k * (1 - k) + 0.19)
            m.ecrit(p, 0.36, 0.36, Z, S[d], up=vec(0.12 * math.sin(k * 20), 1, 0), inside=True, both=True)
        m.prop("etagere_vieille", (6.4 - 0.1, FLOOR, iz0 - 0.22), math.pi, 0.9, 0.6, inside=True) if False else None
        m.grow("but", (2.6, FLOOR, -6.6), name="salle de classe")
        m.grow("pousse", (4.9, 0.0, -7.95), what="ash", s=0.80)
        m.grow("recolte", (6.2, FLOOR + 0.03, -7.1), sort="mushroom", item="champignon_bleu")
        # ------------------------------------------------------------ loft
        loft = shapely.box(-ix - 0.1, -iz0 - 0.05, 0.92, -iz1 + 0.05).difference(shapely.box(st[0], -st[3], st[1], -st[2]))
        m.slab(loft, ATTIC, 0.12, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER), grid=1.0, surf="wood")
        for x in np.arange(-7.4, 0.9, 0.92):
            if x < st[0] or x > st[1]:
                m.beam((x, ATTIC - 0.20, iz1 - 0.1), (x, ATTIC - 0.20, iz0 + 0.1), 0.14, 0.17, V.UMBER, surf="wood")
        m.railing((st[1] + 0.05, ATTIC, st[2]), (st[1] + 0.05, ATTIC, st[3]), "croix")
        m.railing((st[0], ATTIC, st[2] - 0.03), (st[1] + 0.05, ATTIC, st[2] - 0.03), "croix")
        m.railing((st[0] - 0.05, ATTIC, st[2]), (st[0] - 0.05, ATTIC, st[3]), "croix")
        m.railing((0.86, ATTIC, iz1 + 1.3), (0.86, ATTIC, iz0 - 1.3), "croix")
        m.ladder((-0.25, ATTIC, -8.02), DECK - ATTIC, 0.0, 0.55)
        with m.into("wood"):                     # a step under the dormer
            m.cube((PX, ATTIC + 0.17, -5.45), (1.1, 0.34, 0.6), V.LEATHER, V.UMBER, bevel=0.03, solid=True)
        # Toy theatre: a frame, two curtains, a paper moon.
        with m.at((-6.9, ATTIC, -8.9), 1.05):
            with m.into("wood"):
                for s in (-1, 1):
                    m.beam((s * 0.72, 0, 0), (s * 0.72, 1.75, 0), 0.10, 0.10, V.MADDER, V.PAINT)
                m.cube((0, 0.45, 0), (1.44, 0.9, 0.05), V.PAINT, V.MADDER, bevel=0.01)
                m.cube((0, 1.72, 0.02), (1.70, 0.24, 0.07), V.PAINT, V.NIGHT, bevel=0.02)
                m.collide_box(vec(0, 0.9, 0), X, UP, Z, vec(0.8, 0.9, 0.08))
            for s in (-1, 1):
                m.drape((s * 0.68, 1.60, -0.02), (s * 0.28, 1.60, -0.02), 0.68, V.SAFFRON, V.FELT, 0.0, 3, 0.05, puff=0.04)
        for name, x, z, a, s_, qd in (("coffre_bas", -4.1, -9.6, 0.4, 1.0, 0.8), ("navire", -7.2, -6.4, 0.9, 1.0, 0), ("rouet", -4.4, -7.0, 1.2, 1.0, 0.4)):
            m.prop(name, (x, ATTIC, z), a, s_, qd, inside=True)
        m.ecrit((-ix + 0.012 + 0.0, 5.55, -9.3), 0.4, 0.4, X, S["dessin_1"], inside=True) if False else None
        m.grow("recolte", (-6.3, ATTIC + 0.02, -9.7), sort="crystal", item="cristal_eau") if False else m.grow("recolte", (-4.9, ATTIC + 0.02, -9.6), sort="herb", item="herbe_soin")
        m.grow("but", (-5.8, ATTIC, -7.0), name="grenier")
        # ------------------------------------------------------------ what climbs outside
        m.ivy((-W / 2 - 0.02, 2.9, RIDGE), -X, 3.0, 5.6)
        m.ivy((W / 2 + 0.02, 2.3, -9.6), X, 3.0, 4.4)
        m.ivy((4.6, 1.7, Z0 - D - 0.02), -Z, 1.6, 3.4)
        m.ivy((-3.4, 1.8, Z0 - D - 0.02), -Z, 2.4, 3.6)
        m.ivy((8.0, 1.9, Z0 + 0.03), Z, 0.5, 3.4)
        for x, w in ((6.6, 2.4), (-6.6, 1.6)):
            m.grow("toit", T((x, H + 1.3, Z0 - 0.55)) if False else (x, H + 0.9, Z0 - 0.45), w=w, d=0.4, yaw=YAW, rich=0.8)
        m.grow("vue", (TX - 0.9, DECK + 0.05, RIDGE + 0.4), name="Le clocher de l’École")
        turret(m)
    m.finish(out, "maison", 40)


def pupitre(m, book):
    """Two-seat school desk of oak and cast iron, faces +z."""
    with m.into("wood"):
        y = unit(vec(0, 1, -0.16))
        m.cube((0, 0.74, 0.16), (1.18, 0.035, 0.42), V.OAK, V.HONEY, y=y, bevel=0.01, grain=0)
        m.cube((0, 0.78, 0.40), (1.18, 0.035, 0.10), V.OAK, V.HONEY, bevel=0.008, grain=0)
        m.cube((0, 0.64, 0.18), (1.10, 0.12, 0.36), V.OAK, V.UMBER, bevel=0.008)
        m.cube((0, 0.43, -0.36), (1.18, 0.035, 0.27), V.OAK, V.HONEY, bevel=0.012, grain=0)
        m.cube((0, 0.78, -0.51), (1.18, 0.16, 0.03), V.OAK, V.HONEY, y=unit(vec(0, 1, -0.12)), bevel=0.01, grain=0)
        for s in (-1, 1):
            x = s * 0.50
            m.tube([(x, 0.02, 0.40), (x, 0.30, 0.22), (x, 0.60, 0.20)], 0.018, V.IRON)
            m.tube([(x, 0.02, -0.02), (x, 0.30, 0.16), (x, 0.60, 0.20)], 0.018, V.IRON)
            m.tube([(x, 0.05, 0.30), (x, 0.07, -0.30), (x, 0.40, -0.36)], 0.018, V.IRON)
            m.tube([(x, 0.40, -0.40), (x, 0.60, -0.49), (x, 0.84, -0.53)], 0.014, V.IRON)
            m.turned((s * 0.36, 0.795, 0.40), [(0.030, 0), (0.030, 0.012), (0.020, 0.014), (0.018, 0.004), (0.001, 0.003)], V.CHALK, V.LIME, 10)
        if book:
            m.cube((-0.28 + 0.1 * book, 0.775, 0.14), (0.20, 0.025, 0.27), V.LEATHER, (V.MADDER, V.PETROL, V.HONEY, V.FIR)[book], y=y, x=vec(1, 0, 0.12 * (book - 2)), bevel=0.005)
        if book > 1:
            m.cube((0.30, 0.765, 0.15), (0.24, 0.012, 0.32), V.SLATE, V.INK, y=y, x=vec(1, 0, -0.10), bevel=0.003)
        m.collide_box(vec(0, 0.38, 0.17), X, UP, Z, vec(0.59, 0.42, 0.24))
        m.collide_box(vec(0, 0.24, -0.38), X, UP, Z, vec(0.59, 0.22, 0.14))


def turret(m):
    """Astride the ridge: slatted walls, a clock stopped at half past four, the bell under its flared hat."""
    r = m.rng
    y0, y1 = H + RISE * (1 - (TW / 2) / 3.8) - 0.25, DECK - 0.12
    z0 = RIDGE + TW / 2
    with m.at((TX, 0, 0)):
        frame_storey(m, TW, TW, y0, y1, {0: [], 1: [bite(1.8, 1.9, 0.3)], 2: [], 3: []}, (V.LIME, V.CREAM), V.UMBER, "fan", z0=z0, inner=(V.PLANK, V.UMBER))
        # The clock: home time, for ever.
        c = vec(0, (y0 + y1) / 2 + 0.18, z0 + 0.07)
        m.disc(c, 0.66, Z, V.LIME, V.CHALK, 32)
        a = np.linspace(0, TAU, 33)
        m.tube(c + np.stack([np.cos(a) * 0.68, np.sin(a) * 0.68, 0 * a + 0.01], 1), 0.045, V.BRASS, sides=6)
        for k in range(12):
            d = vec(math.sin(k * TAU / 12), math.cos(k * TAU / 12), 0)
            m.beam(c + d * 0.48 + Z * 0.012, c + d * (0.60 if k % 3 else 0.62) + Z * 0.012, 0.05 if k % 3 == 0 else 0.028, 0.012, V.INK, V.PAINT, up=Z, jitter=0, bevel=0.002)
        for ang, l, w in ((4.5 / 12 * TAU, 0.34, 0.055), (0.5 * TAU, 0.50, 0.038)):
            d = vec(math.sin(ang), math.cos(ang), 0)
            m.beam(c - d * 0.10 + Z * 0.030, c + d * l + Z * 0.030, w, 0.012, V.INK, V.PAINT, up=Z, jitter=0, bevel=0.002)
        m.turned(c + Z * 0.02, [(0.045, 0), (0.045, 0.02), (0.001, 0.035)], V.BRASS, V.METAL, 10, axis=Z)
        h = TW / 2
        # Belfry floor with the hole of the ladder.
        g = shapely.box(-h - 0.12, -z0 - 0.12, h + 0.12, -z0 + TW + 0.12).difference(shapely.box(0.62, 6.72, 1.48, 8.0))
        m.slab(g, DECK, 0.12, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER), grid=1.0)
        for s in (-1, 1):
            m.beam((-h - 0.2, DECK - 0.18, RIDGE + s * h), (h + 0.2, DECK - 0.18, RIDGE + s * h), 0.18, 0.18, V.UMBER)
            m.beam((s * h, DECK - 0.18, RIDGE - h - 0.2), (s * h, DECK - 0.18, RIDGE + h + 0.2), 0.18, 0.18, V.UMBER)
            for e in (-1, 1):
                p = vec(s * (h - 0.06), 0, RIDGE + e * (h - 0.06))
                m.beam(p + UP * DECK, p + UP * PLATE, 0.20, 0.20, V.UMBER, solid=True)
                for d in (X * -s, Z * -e):
                    m.beam(p + UP * (PLATE - 0.95), p + d * 0.75 + UP * (PLATE - 0.12), 0.12, 0.12, V.UMBER)
            m.beam((-h - 0.05, PLATE, RIDGE + s * (h - 0.06)), (h + 0.05, PLATE, RIDGE + s * (h - 0.06)), 0.20, 0.22, V.UMBER)
            m.beam((s * (h - 0.06), PLATE, RIDGE - h - 0.05), (s * (h - 0.06), PLATE, RIDGE + h + 0.05), 0.20, 0.22, V.UMBER)
            m.railing((-h + 0.1, DECK, RIDGE + s * (h - 0.06)), (h - 0.1, DECK, RIDGE + s * (h - 0.06)), "croix", posts=False)
            m.railing((s * (h - 0.06), DECK, RIDGE - h + 0.1), (s * (h - 0.06), DECK, RIDGE + h - 0.1), "croix", posts=False)
        m.beam((-h, PLATE + 0.02, RIDGE), (h, PLATE + 0.02, RIDGE), 0.20, 0.24, V.UMBER)
        with m.at((0, PLATE + 0.10, RIDGE), math.pi / 4):
            k = math.sqrt(2)
            m.cone((0, 0, 0), [(2.45 * k, -0.12), (1.95 * k, 0.32), (1.15 * k, 1.35), (0.42 * k, 2.75), (0.02, 3.7)], (V.CLAY, V.RUST, V.OCHRE), 4, sag=0.0)
        m.spike((0, PLATE + 3.75, RIDGE), 0.7)
        # Weathercock cut out of a copper sheet.
        c = vec(0, PLATE + 4.55, RIDGE)
        m.tube([c - UP * 0.35, c + UP * 0.12], 0.016, V.IRON)
        m.tube([c - X * 0.55, c + X * 0.55], 0.012, V.IRON)
        bird = shapely.Polygon([(-0.52, 0.42), (-0.60, 0.62), (-0.48, 0.80), (-0.30, 0.74), (-0.22, 0.46), (0.05, 0.40), (0.20, 0.52), (0.26, 0.74), (0.34, 0.86), (0.36, 0.95), (0.42, 0.88), (0.46, 0.94), (0.50, 0.84), (0.56, 0.78), (0.66, 0.72), (0.54, 0.68), (0.50, 0.44), (0.30, 0.18), (0.10, 0.10), (0.06, 0.0), (0.0, 0.0), (0.0, 0.12), (-0.24, 0.20), (-0.40, 0.34)])
        m.wall(bird, c + vec(0, 0.02, 0.01), X, UP, 0.02, (V.METAL, V.COPPER), (V.METAL, V.COPPER), (V.METAL, V.COPPER), solid=False)
    m.note("anchors", p=vec(TX, PLATE - 0.45, RIDGE))
    m.note("anchors", p=vec(TX, DECK + 0.6, RIDGE + TW / 2))


def cloche(out):
    """The bell and its headstock; the axle at the origin, along x."""
    m = Lieu(802)
    m.cube((0, 0.02, 0), (0.95, 0.16, 0.18), V.OAK, V.UMBER, bevel=0.03)
    for s in (-1, 1):
        m.tube([(s * 0.42, 0, 0), (s * 0.60, 0, 0)], 0.028, V.IRON)
        m.beam((s * 0.16, 0.12, 0), (s * 0.12, -0.16, 0), 0.05, 0.012, V.IRON, V.METAL, up=Z)
    bell(m, (0, -0.76, 0), 0.40, 0.62)
    m.beam((0.46, 0.02, 0), (0.46, 0.05, -0.62), 0.05, 0.07, V.UMBER)
    m.tube([(0, -0.25, 0), (0, -0.72, 0)], 0.014, V.IRON)
    m.turned((0, -0.84, 0), [(0.001, 0), (0.05, 0.03), (0.045, 0.10), (0.014, 0.15)], V.IRON, V.METAL, 10)
    m.finish(out, "cloche", 24, False)


def balancoire(out):
    """Seat of the swing on its two ropes; hangs from the origin."""
    m = Lieu(803)
    for s in (-1, 1):
        m.rope((s * 0.24, 0, 0), (s * 0.24, -2.02, 0), 0, 0.013, 3)
        m.turned((s * 0.24, -2.10, 0), [(0.012, 0), (0.028, 0.02), (0.028, 0.045), (0.012, 0.06)], V.HONEY, V.LINEN, 8)
    m.cube((0, -2.02, 0), (0.62, 0.035, 0.22), V.OAK, V.SILVER, bevel=0.012, grain=0)
    m.finish(out, "balancoire", 24, False)


def preau(out):
    """Covered playground: nine posts, a long roof one can walk on, a wall of coat hooks."""
    m = Lieu(804)
    r = m.rng
    y1, rise = 2.55, 1.72
    z1 = Z0 + PL
    xl, xr = PX - PW / 2, PX + PW / 2
    with m.at((0, 0, 0), YAW):
        g = shapely.box(xl - 0.35, -z1 - 0.45, xr + 0.35, -Z0)
        m.paving(g, V.STONE, V.RAW, 0.10, 7, 21, None, (0.12, 0.3))
        for x in (xl, xr):
            for i, z in enumerate(np.linspace(z1 - 0.1, Z0 + 0.35, 5)):
                if x == xl and i % 2:
                    continue
                m.beam((x, 0.1, z), (x, y1 - 0.1, z), 0.19, 0.19, V.UMBER, solid=True)
                m.stone((x, 0.14, z), (0.36, 0.26, 0.36), solid=False)
                for e in (-1, 1):
                    if Z0 + 0.3 < z + e * 0.7 < z1:
                        m.beam((x, 1.72, z + e * 0.05), (x, 2.42, z + e * 0.72), 0.11, 0.11, V.UMBER)
                k = 1 if x < PX else -1
                m.beam((x + k * 0.05, 1.72, z), (x + k * 0.72, 2.46, z), 0.11, 0.11, V.UMBER)
            m.beam((x, y1 - 0.02, Z0 + 0.02), (x, y1 - 0.02, z1 + 0.35), 0.20, 0.22, V.UMBER)
        for z in np.linspace(z1 - 0.1, Z0 + 0.35, 5):
            m.beam((xl - 0.1, y1 + 0.05, z), (xr + 0.1, y1 + 0.05, z), 0.17, 0.19, V.UMBER)
            m.beam((PX, y1 + 0.1, z), (PX, y1 + rise - 0.25, z), 0.14, 0.14, V.UMBER)
        # Roof: its ridge runs into the slope of the house.
        prof = m.pitch(PW / 2, rise, 0.55, 0.32, 0.10)
        lo, hi = Z0 - 0.62, z1 + 0.5
        c = (lo + hi) / 2
        for s in (-1, 1):
            m.slope((PX, y1 + 0.12, c), Z, hi - lo, X * s, prof, (V.RUST, V.CLAY, V.OCHRE), 0.10, [(2.4, 0.45, 0.8, 0.22, 2.0), (-1.2, 0.28, 0.45, 0.14, 1.0)] if s < 0 else [(3.4, 0.30, 0.55, 0.16, 6.0)], pattern="ecailles")
        n = int((hi - lo) / 0.36)
        for i in range(n):
            if r.random() > 0.06:
                m.half_tile((PX, y1 + 0.12 + rise + 0.045 - 0.10 * (1 - ((i + 0.5) / n * 2 - 1) ** 2), lo + (hi - lo) * (i + 0.5) / n), Z, V.RUST if i % 5 else V.OCHRE)
        for s in (-1, 1):
            k = [vec(PX + s * a, y1 + 0.12 + y - 0.13, hi - 0.02) for a, y in prof]
            for u, v in zip(k[:-1], k[1:]):
                m.beam(u, v + unit(v - u) * 0.03, 0.055, 0.24, V.UMBER, bevel=0.01, up=unit(np.cross(Z, v - u)) * -s)
        m.spike((PX, y1 + rise + 0.2, hi - 0.05), 0.6)
        m.ladder((xr + 0.62, 0.0, 1.2), y1 - 0.12, math.pi / 2, 0.55)
        # West wall: panels of limewash, the hooks, the bench, what was never called for.
        N = X
        g = crest(PL, [(0, 2.5), (3.0, 2.5), (5.6, 2.5), (6.6, 2.1), (7.6, 1.5), (9.0, 1.2)], 7, -0.6)
        m.wall(g, (xl - 0.16, 0, Z0), Z, UP, 0.34, (V.RUBBLE, V.RAW), (V.LIME, V.CELADON), (V.STONE, V.RAW), inner="wall")
        wx = xl - 0.16 + 0.34 + 0.0
        for a, k in ((Z0 + 2.55, 0),):
            m.cube((wx + 0.015, 1.70, a), (0.03, 0.62, 4.6), V.OAK, V.UMBER, bevel=0.008)
            m.ecrit((wx + 0.034, 1.70, a), 4.40, 0.55, X, S["patere"])
            for i in range(5):
                z = a + 2.2 - (i + 0.5) * 0.88
                m.tube([(wx + 0.03, 1.36, z), (wx + 0.12, 1.34, z), (wx + 0.15, 1.40, z)], 0.012, V.BRASS)
                m.turned((wx + 0.15, 1.40, z), [(0.001, -0.02), (0.022, 0.0), (0.001, 0.02)], V.BRASS, V.METAL, 8)
        m.beam((wx + 0.03, 1.37, Z0 + 0.3), (wx + 0.03, 1.37, Z0 + 4.8), 0.03, 0.12, V.UMBER, up=X)
        # A coat, a satchel, a scarf.
        z = lambda i: Z0 + 2.55 + 2.2 - (i + 0.5) * 0.88
        m.drape((wx + 0.14, 1.36, z(1) + 0.16), (wx + 0.14, 1.36, z(1) - 0.16), 0.82, V.NIGHT, V.FELT, -0.05, 2, 0.12, out=X, puff=0.05)
        m.drape((wx + 0.16, 1.38, z(4) + 0.06), (wx + 0.16, 1.38, z(4) - 0.06), 1.05, V.SAFFRON, V.TWEED, 0.0, 1, 0.25, n=(4, 9), out=X, puff=0.03)
        m.cube((wx + 0.13, 1.02, z(2)), (0.12, 0.28, 0.36), V.LEATHER, V.RUST, bevel=0.03)
        m.cube((wx + 0.195, 1.08, z(2)), (0.02, 0.17, 0.37), V.LEATHER, V.UMBER, bevel=0.008)
        m.tube([(wx + 0.12, 1.14, z(2) + 0.15), (wx + 0.13, 1.38, z(2)), (wx + 0.12, 1.14, z(2) - 0.15)], 0.010, V.UMBER, V.LEATHER, 4)
        m.cube((wx + 0.28, 0.50, Z0 + 2.55), (0.42, 0.06, 4.7), V.OAK, V.SILVER, bevel=0.012, grain=2)
        for k in (-2.1, -0.7, 0.7, 2.1):
            m.stone((wx + 0.28, 0.28, Z0 + 2.55 + k), (0.34, 0.40, 0.24))
        m.collide_box(vec(wx + 0.28, 0.32, Z0 + 2.55), X, UP, Z, vec(0.21, 0.22, 2.35))
        # Marbles in a chalk ring, a hoop against a post, a top.
        for i in range(9):
            a = r.uniform(0, TAU)
            q = r.uniform(0.05, 0.42)
            m.turned((PX + 0.5 + math.cos(a) * q, 0.105, 1.6 + math.sin(a) * q), [(0.001, 0), (0.016, 0.008), (0.016, 0.022), (0.001, 0.030)], (V.AZURE, V.MADDER, V.SAFFRON, V.CELADON)[i % 4], V.LIME, 8)
        a = np.linspace(0, TAU, 25)
        hoop = vec(xr - 0.14, 0.52, 0.55)
        m.tube(np.stack([hoop[0] - 0.10 * np.sin(a), hoop[1] + 0.42 * np.sin(a), hoop[2] + 0.42 * np.cos(a)], 1), 0.013, V.HONEY, V.OAK, 6)
        m.grow("recolte", (PX - 1.3, 0.12, 3.9), sort="metal", item="cuivre_rouille")
        m.grow("but", (PX, 0.10, -0.6), name="préau")
        m.weeds((PX, 0.10, 0.5), 2.5, 4.6, 34, ("dandelion", "sorrel", "empodium", "clover", "fern"), 0.35, 0.7)
        m.weeds((xr + 0.35, 0.03, 0.5), 0.3, 4.4, 26, ("daisy", "poppy", "cornflower", "fern", "dandelion"), 0.6, 1.0)
        m.ivy((xl - 0.18, 1.1, 0.8), -X, 5.0, 2.6)
        m.grow("rideau", (PX - 2.0, y1 + 0.35, hi - 0.05), n=Z, w=1.6, h=1.5)
        m.grow("rideau", (xr + 0.45, y1 + 0.02, 3.6), n=X, w=1.6, h=1.3)
        m.grow("toit", (PX - 1.4, y1 + 0.75, -1.6), w=1.6, d=0.5, yaw=YAW, rich=0.9)
        m.note("anchors", p=vec(PX, y1 + rise + 0.7, hi - 0.1))
    m.finish(out, "preau", 36)


def cour(out):
    """The yard: wall and gate, hopscotch, swing, seesaw, pump."""
    m = Lieu(805)
    r = m.rng
    zg = 8.6
    with m.at((0, 0, 0), YAW):
        # Path from the gate to the door, the hopscotch on its slabs.
        g = shapely.union_all([shapely.box(TX - 1.1, -zg + 0.2, TX + 1.1, 3.3), blob(TX, 2.4, 2.4, 1.3, 3), blob(TX, -zg, 1.9, 1.0, 4)])
        m.paving(g, V.FAN, V.RAW, 0.04, 14, 11, None, (0.12, 0.42))
        m.paving(shapely.box(1.45, -5.0, 3.65, -0.1), V.STONE, V.RAW, 0.06, 0, 12, None)
        m.ecrit((2.55, 0.064, 2.55), 1.75, 4.08, UP, S["marelle"], up=vec(0, 0, -1))
        m.cube((2.75, 0.085, 3.35), (0.09, 0.03, 0.08), V.SLATE, V.INK, x=vec(1, 0, 0.4), bevel=0.008)     # the pebble, on 3
        # Wall and gate.
        for x0, l, line, sd in ((-8.6, 5.55, [(0, 0.5), (1.4, 1.1), (3.0, 1.35), (5.55, 1.4)], 3), (0.45, 9.0, [(0, 1.4), (2.6, 1.35), (4.2, 0.7), (5.2, 0.35), (6.4, 1.0), (9.0, 1.25)], 8)):
            m.wall(crest(l, line, sd), (x0, 0, zg), X, UP, 0.42, (V.RUBBLE, V.RAW), (V.RUBBLE, V.RAW), (V.STONE, V.RAW), inner="wall")
        for x0, z0, l, line, sd in ((9.45, zg, 8.0, [(0, 1.25), (2.0, 1.1), (3.4, 0.3), (5.0, 0.5), (8.0, 1.2)], 5),):
            m.wall(crest(l, line, sd), (x0, 0, z0), -Z, UP, 0.42, (V.RUBBLE, V.RAW), (V.RUBBLE, V.RAW), (V.STONE, V.RAW), inner="wall")
        for s in (-1, 1):
            p = vec(TX + s * 1.42, 0, zg - 0.2)
            for k in range(6):
                m.stone(p + UP * (0.18 + k * 0.38), (0.62, 0.37, 0.62), y=UP, jitter=0.01, solid=True)
            m.stone(p + UP * 2.42, (0.82, 0.18, 0.82), bevel=0.04)
            m.turned(p + UP * 2.50, [(0.16, 0), (0.10, 0.05), (0.20, 0.16), (0.23, 0.28), (0.18, 0.42), (0.001, 0.50)], V.RAW, V.STONE, 14)
        t = np.linspace(0, math.pi, 21)
        for q, w in ((1.40, 0.030), (1.18, 0.020)):
            m.tube(np.stack([TX - np.cos(t) * q, 2.62 + np.sin(t) * q * 0.62, 0 * t + zg - 0.2], 1), w, V.IRON)
        for a in t[2:-2:2]:
            d = vec(-math.cos(a), math.sin(a) * 0.62, 0)
            m.tube([vec(TX, 2.62, zg - 0.2) + d * 1.18, vec(TX, 2.62, zg - 0.2) + d * 1.40], 0.010, V.IRON)
        m.cube((TX, 3.02, zg - 0.2), (2.10, 0.54, 0.035), V.METAL, V.IRON, bevel=0.006)
        for s in (-1, 1):
            m.ecrit((TX, 3.02, zg - 0.2 + s * 0.022), 2.0, 0.50, Z * s, S["ecole"])
        gate(m, vec(TX - 1.08, 0.06, zg - 0.2), 0.0 + 1.35)
        with m.at((TX + 2.9, 0.10, zg + 1.0), 0.5, ):
            with m.at((0, 0, 0), turn=rot(X, -math.pi / 2 + 0.10)):
                gate(m, vec(0, 0, 0), 0.0)
        # Swing: two ladders of poles and a beam.
        c = vec(6.4, 0, 1.6)
        for s in (-1, 1):
            for e in (-1, 1):
                m.log(c + vec(s * 1.45, -0.2, e * 0.85), c + vec(s * 1.25, 2.72, 0), 0.06, V.OAK, V.UMBER, 8, 0.01, True)
            m.beam(c + vec(s * 1.40, 0.9, -0.58), c + vec(s * 1.40, 0.9, 0.58), 0.07, 0.07, V.UMBER)
        m.log(c + vec(-1.65, 2.70, 0), c + vec(1.65, 2.70, 0), 0.075, V.OAK, V.UMBER, 9, 0.012, True)
        for s in (-1, 1):
            m.tube([c + vec(s * 0.24, 2.80, 0), c + vec(s * 0.24, 2.58, 0)], 0.05, V.IRON, sides=8, taper=1.0)
        # Seesaw: a plank on a trunk, one end long won.
        c = vec(5.6, 0, 5.6)
        m.log(c + vec(-0.5, 0.24, 0), c + vec(0.5, 0.24, 0), 0.26, V.OAK, V.UMBER, 12, 0.03, True)
        m.beam(c + vec(0, 0.30, -1.75), c + vec(0, 0.80, 1.75), 0.30, 0.07, V.SILVER, solid=True)
        for z, y in ((-1.35, 0.42), (1.35, 0.80)):
            m.tube([c + vec(-0.17, y - 0.02, z * 0.88), c + vec(-0.17, y + 0.26, z * 0.88), c + vec(0.17, y + 0.26, z * 0.88), c + vec(0.17, y - 0.02, z * 0.88)], 0.016, V.IRON)
        # Pump and trough.
        c = vec(8.3, 0, -1.7)
        m.stone(c + vec(0, 0.24, 0), (0.75, 0.62, 0.62), bevel=0.04, solid=True)
        m.turned(c + UP * 0.55, [(0.14, 0), (0.15, 0.05), (0.09, 0.10), (0.085, 0.70), (0.13, 0.74), (0.13, 0.86), (0.07, 0.95), (0.05, 1.05), (0.001, 1.10)], V.FIR, V.PAINT, 14)
        m.tube([c + vec(0, 1.18, 0.08), c + vec(0, 1.16, 0.34), c + vec(0, 1.04, 0.42)], 0.040, V.FIR, V.PAINT, 8, 1.0)
        m.tube([c + vec(0.05, 1.44, -0.05), c + vec(0.10, 1.52, -0.30), c + vec(0.14, 1.20, -0.62), c + vec(0.15, 0.95, -0.72)], 0.018, V.IRON)
        for s in (-1, 1):
            m.stone(c + vec(s * 0.62, 0.22, 0.95), (0.14, 0.52, 0.80), solid=True)
            m.stone(c + vec(0, 0.22, 0.95 + s * 0.40), (1.36, 0.52, 0.14), solid=True)
        m.stone(c + vec(0, 0.02, 0.95), (1.2, 0.12, 0.75))
        m.note("marks", kind="bassin", p=c + vec(0, 0.36, 0.95), s=0.0, x=vec(1, 0, 0), size=[1.1, 0.66])
        m.grow("jet", c + vec(0, 1.02, 0.43), out=Z * 0.4)
        m.ecrit(c + vec(0, 0.32, 0.315), 0.34, 0.34, Z, S["eau"])
        m.grow("recolte", c + vec(-1.0, 0.03, 1.1), sort="mushroom", item="cristal_eau")
        # Benches, the ball that never came back.
        bench(m, 1.7, (4.0, 0.0, Z0 + 0.62), 0.0, V.SILVER, "wall", True)
        m.turned((7.7, 0.02, 7.7), [(0.001, 0), (0.09, 0.03), (0.13, 0.11), (0.09, 0.20), (0.001, 0.23)], V.MADDER, V.LEATHER, 14)
        m.weeds((TX, 0.03, 2.0), 1.7, 6.4, 46, ("dandelion", "clover", "daisy", "sorrel", "empodium"), 0.35, 0.75)
        m.weeds((2.55, 0.03, 2.55), 1.35, 2.7, 22, ("dandelion", "clover", "daisy"), 0.35, 0.6)
        for what, x, z, rad, n in (("sunflower", 5.2, -2.9, 1.6, 9), ("poppy", 3.5, 11.5, 4.0, 46), ("daisy", 5.5, 3.2, 3.6, 60), ("cornflower", -6.5, 11.5, 3.2, 34), ("hydrangea", 9.8, -9.0, 1.6, 6), ("iris", 8.6, 0.6, 1.4, 12), ("meadowsweet", 0.5, -15.0, 4.0, 30), ("goldenrod", -10.5, -7.0, 2.4, 14)):
            m.grow("semis", (x, 0, z), what=what, r=float(rad), count=n, lo=0.7, hi=1.15)
        for what, x, z, s in (("plane", 12.6, 5.4, 0.72), ("apple", -11.2, 6.8, 0.95), ("apple", 13.4, -4.5, 0.8), ("beech", -8.5, -18.5, 0.42), ("ash", 6.5, -17.5, 0.8), ("thorn", -13.5, -2.5, 0.9)):
            m.grow("pousse", (x, 0, z), what=what, s=float(s))
        m.ivy((-6.2, 0.7, zg + 0.02), Z, 3.0, 1.4)
        m.ivy((7.6, 0.6, zg + 0.02), Z, 2.4, 1.2)
        m.ivy((TX + 1.42 + 0.32, 1.1, zg - 0.2), X, 0.5, 2.2)
        m.grow("depart", (TX, 0.05, zg + 2.2))
    m.finish(out, "cour", 32)


def gate(m, p, a):
    """One leaf of the iron gate, hinge at p."""
    with m.at(p, a):
        for y in (0.10, 0.95, 1.55):
            m.beam((0, y, 0), (1.0, y, 0), 0.04, 0.03, V.FIR, V.PAINT, jitter=0, bevel=0.004)
        for k in range(8):
            x = 0.02 + k * 0.137
            m.tube([(x, 0.06, 0), (x, 1.72 + 0.14 * math.sin(k / 7 * math.pi / 2), 0)], 0.013, V.FIR, V.PAINT, 6, 1.0)
            if k % 2 == 0:
                m.turned((x, 1.72 + 0.14 * math.sin(k / 7 * math.pi / 2), 0), [(0.013, 0), (0.026, 0.03), (0.001, 0.11)], V.BRASS, V.METAL, 6)
        t = np.linspace(0, TAU, 17)
        for x in (0.30, 0.70):
            m.tube(np.stack([x + 0.13 * np.cos(t), 1.25 + 0.22 * np.sin(t), 0 * t], 1), 0.010, V.FIR, V.PAINT, 5, 1.0)


MODELS = {"maison": maison, "preau": preau, "cour": cour, "cloche": cloche, "balancoire": balancoire}
MOVING = {"cloche": (T((TX, PLATE - 0.20, RIDGE)), YAW), "balancoire": (T((6.4, 2.66, 1.6)), YAW)}


def foot(x, z, w, d):
    p = T((x, 0, z))
    return [p[0], p[2], YAW, w, d, 0.0]


FOOT = [foot(0, RIDGE, W + 0.8, D + 0.8), foot(PX, Z0 + PL / 2, PW + 0.9, PL + 0.8), foot(TX, 2.4, 2.4, 13.0), foot(2.55, 2.55, 2.4, 5.1), foot(6.4, 1.6, 3.4, 1.9), foot(5.6, 5.6, 0.9, 3.4), foot(8.3, -1.2, 1.6, 2.2), foot(-5.8, 8.4, 5.6, 0.7), foot(4.9, 8.4, 9.0, 0.7), foot(9.25, 4.6, 0.7, 8.0)]
CLEAR = [[*T((TX, 0, 2.5))[[0, 2]], 5.5, 0.8], [*T((5.0, 0, 2.5))[[0, 2]], 4.8, 0.7], [*T((TX, 0, 10.0))[[0, 2]], 3.0, 0.9], [*T((0, 0, -13.5))[[0, 2]], 3.5, 0.6]]
SKYLINE = [[*T((W / 2, 0, RIDGE)), YAW + math.pi / 2, D, W, H, H + RISE], [*T((TX, 0, RIDGE + 2.2)), YAW, 4.2, 4.4, PLATE, PLATE + 3.8]]

if __name__ == "__main__":
    main(MODELS, sys.argv)
