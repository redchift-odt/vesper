"""La Rue des Lilas.   python chemin_lilas.py models <raw folder> [name ...]

A lane of the old suburb that the lilacs have closed at both ends. North side: a house open to the sky, the house
where somebody sleeps (fresh washing, a made bed, one lamp in the gable), and the tall leaning one whose balcony
looks over the flowers. South side: the barber's, and the wash-house. Ways up: the stairs of both houses, the ivy on
the side of the tall one. Axes: x along the lane, z to the south.
"""
import math
import sys

import numpy as np
import shapely

import village_kit as V
from chemin_gestes import disque, gramophone
from chemin_kit import CELLS_ as S, Lieu, X, Z, bite, blob, crest
from ruinlib import UP, rot, unit, vec
from village_kit import TAU, main
from village_rooms import bed, bench, boards, ceiling, counter, cushion, frame_storey, gable_top, hearth, hole, jars, rug, shell, shelves, table, win

FLOOR = 0.12
NORTH, SOUTH = -2.7, 2.9                         # fronts of the houses


def ouverte(out):
    """Number 1: the roof went first, then the floor; a lilac and a fig keep the walls company."""
    m = Lieu(711)
    w, d = 6.4, 6.6
    r = m.rng
    with m.at((-12.3, 0, NORTH), 0.05):
        lines = [[(0, 5.0), (1.6, 4.4), (3.0, 3.2), (4.8, 3.1), (6.4, 2.2)], [(0, 2.2), (2.0, 1.4), (4.0, 1.7), (6.6, 3.0)], [(0, 3.0), (2.4, 3.4), (4.4, 4.9), (6.4, 5.6)], [(0, 5.6), (2.0, 5.2), (4.2, 5.6), (6.6, 5.0)]]
        cuts = [[V.opening(3.2, FLOOR, 1.5, 2.35, 0.6), V.opening(1.2, 1.0, 0.95, 1.4, 0.3), V.opening(5.2, 1.0, 0.95, 1.4, 0.3), V.opening(1.2, 3.6, 0.85, 1.3)], [], [V.opening(4.6, 1.1, 0.9, 1.3), V.opening(4.8, 3.6, 0.85, 1.3)], [V.opening(2.4, 1.1, 0.9, 1.3), V.opening(3.4, 3.6, 0.85, 1.3)]]
        for (O, U, l), line, cut, k in zip(m.sides(w, d), lines, cuts, range(4)):
            m.wall(crest(l, line, 40 + k).difference(shapely.union_all(cut)) if cut else crest(l, line, 40 + k), O, U, UP, 0.42, (V.RUBBLE, V.RAW), (V.LIME, V.CELADON), (V.STONE, V.RAW))
            for q in cut:
                x0, y0, x1, y1 = q.bounds
                if y1 < np.interp((x0 + x1) / 2, *zip(*line)):
                    m.surround(O, U, (x0 + x1) / 2, y0, x1 - x0, y1 - y0, 0.6 if y0 < 0.3 else (0.3 if k == 0 and y0 < 2 else 0.0), sill=y0 > 0.3)
        m.quoins(-w / 2, 0, -1, 1, -0.2, 4.8, 0)
        m.quoins(-w / 2, -d, -1, -1, -0.2, 5.4, 0)
        m.quoins(w / 2, 0, 1, 1, -0.2, 2.1, 0)
        # What is left of the frame: posts of the upper floor, one truss, beams fallen across.
        wood = V.UMBER
        for a, b in (((-2.75, 3.0, -0.6), (-2.75, 5.6, -0.6)), ((-2.75, 3.0, -3.4), (-2.75, 5.8, -3.4)), ((-2.9, 5.5, -0.3), (-2.9, 5.7, -6.2)), ((-2.75, 3.1, -5.9), (0.6, 3.1, -5.9)), ((-2.9, 5.65, -3.4), (0.3, 8.6, -3.4)), ((-2.9, 5.65, -6.0), (0.4, 8.7, -6.0)), ((0.3, 8.55, -6.4), (0.3, 8.45, -2.9)), ((2.6, 5.6, -6.0), (0.3, 8.7, -6.0)),
                     ((-2.9, 3.0, -2.0), (1.4, 0.4, -2.7)), ((2.6, 2.6, -5.8), (-0.6, 0.25, -4.0)), ((-1.6, 0.22, -1.4), (1.9, 0.35, -4.8))):
            m.beam(a, b, 0.17, 0.20, wood, jitter=0.02)
        for k in range(7):
            y = 0.18 + k * 0.42
            m.beam((-2.72, 3.1 + 0 * y, -0.9 - k * 0.38), (-1.9 - 0.3 * (k % 3), 3.02, -0.9 - k * 0.38), 0.13, 0.15, wood)
        m.stones((1.2, 0, -4.4), 1.7, 22); m.stones((3.6, 0, -2.4), 1.0, 9); m.stones((2.2, 0, 0.6), 0.7, 6)
        m.rect_floor(-w / 2 + 0.4, w / 2 - 0.4, -d + 0.4, -0.4, 0.05, 0.5, (V.STONE, V.CLAY), surf="wall")
        m.number((-1.15, 2.05, 0.02), Z, S["n1"])
        # The hearth of the ground floor still has its cat's cushion.
        with m.at((-w / 2 + 0.42, 0.05, -3.4), math.pi / 2):
            hearth(m, 1.3, 1.15, 0.55, 2.9, fire=False)
        m.bough("lilas_a", (1.3, 0, -3.0), 0.6, 1.25)
        m.bough("lilas_b", (-1.2, 0, -4.9), 2.1, 1.0)
        m.petals((0.8, 0.05, -2.8), 1.9, 1.9, 420)
        m.weeds((0.2, 0.05, -3.0), 2.4, 2.5, 34, ("fern", "nettle", "celandine", "periwinkle", "dock"), 0.5, 1.0)
        m.grow("recolte", (-0.4, 0.06, -4.2), sort="mushroom", item="champignon_bleu")
        m.ivy((-w / 2 - 0.02, 2.2, -d / 2), -X, 5.0, 4.6)
        m.ivy((1.2, 2.0, -d - 0.02), -Z, 3.6, 4.0)
        m.ivy((-2.4, 2.0, 0.03), Z, 1.0, 4.2)
        m.note("anchors", p=vec(0.3, 8.3, -5.0))
        m.grow("but", (0.0, 0.05, -1.6), name="maison ouverte")
    m.finish(out, "ouverte", 36)


def eye(w, y):
    """Hole of the round window of a gable."""
    return dict(x=w / 2, y=y, w=0.90, h=0.90, arch=1.0, k=None, round=True)


def habitee(out):
    """Number 3. Somebody sleeps here: the washing is fresh, the roof is mended with sailcloth, the lamp is filled."""
    m = Lieu(712)
    w, d, y0, y1, rise = 6.8, 7.4, 3.10, 5.15, 3.9
    ix, iz = w / 2 - 0.42, -d + 0.42
    r = m.rng
    see = dict(see=True)
    with m.at((-4.6, 0, NORTH), -0.02):
        shell(m, w, d, y0 - 0.1, {0: [hole(4.75, FLOOR, 1.7, 2.35, 0.5, "door", tint=V.PETROL, ajar=1.9), win(1.95, 0.95, "fen_b", V.PETROL, V.PETROL, "c", V.PETROL, **see)], 1: [win(5.4, 0.95, "fen_a", V.PETROL, V.PETROL, **see)], 2: [win(4.6, 0.95, "fen_a", V.PETROL, **see)], 3: [win(3.6, 0.95, "fen_a", V.PETROL, V.PETROL, **see)]},
              inner=(V.LIME, V.CREAM))
        m.stone((1.35, 0.05, 0.36), (2.1, 0.16, 0.7), 0, bevel=0.04, solid=True)
        m.joists((-w / 2, 0, 0.35), X, w, y0 - 0.02, 0.35)
        frame_storey(m, w, d + 0.35, y0, y1, {0: [win(1.5, 0.75, "fen_a", V.PETROL, V.PETROL, "a", V.PETROL, **see), win(3.4, 0.75, "fen_b", V.PETROL, None, **see), win(5.3, 0.75, "fen_a", V.PETROL, V.PETROL, "a", V.PETROL, **see), bite(0.55, 1.35, 0.24), eye(w, y1 - y0 + 0.80)],
                                              1: [win(4.0, 0.7, "fen_a", V.PETROL, V.PETROL), bite(6.6, 1.0, 0.55, 0.7)], 2: [win(3.4, 0.75, "fen_a", V.PETROL, **see), bite(1.4, 1.2, 0.4)], 3: [bite(2.2, 1.1, 0.4, 0.5)]},
                     (V.LIME, V.ROSE), V.UMBER, "arc", z0=0.35, inner=(V.LIME, V.CREAM), tops={0: gable_top(w, y1, rise), 2: gable_top(w, y1, rise)})
        m.part("oculus", (0, y1 + 1.25, 0.30), 0, V.PETROL)
        for s in (-1, 1):
            m.beam((s * 0.5, y1 + 0.75, 0.40), (s * 1.6, y1 + 1.6, 0.40), 0.13, 0.14, V.UMBER, up=Z)
        m.beam((-2.3, y1 + 0.62, 0.38), (2.3, y1 + 0.62, 0.38), 0.17, 0.12, V.UMBER, up=Z)
        m.gable_roof(w, d + 0.35, y1, rise, 0.35, "z", tint=(V.CLAY, V.RUST, V.OCHRE), sag=0.14, holes=([], [(1.9, 0.55, 0.9, 0.22, 2.0)]))
        # Sailcloth over the hole, sewn in squares, held by battens.
        k = math.hypot(w / 2, rise)
        n = vec(-rise, w / 2, 0) / k
        up = vec(w / 2, rise, 0) / k
        c = vec(-w / 2, y1, 0.35 - (d + 0.35) / 2 + 1.9) + up * k * 0.44 + n * 0.10
        P = np.array([[c + up * (b - 0.5) * 2.4 + Z * (a - 0.5) * 2.7 + n * (0.05 * math.sin(a * 7) * math.sin(b * 6)) for b in np.linspace(0, 1, 7)] for a in np.linspace(0, 1, 8)])
        m.sheet(P, V.LINEN, V.FLAX, 0.05)
        for b in (-1.05, 0.0, 1.05):
            m.beam(c + up * b - Z * 1.4 + n * 0.07, c + up * b + Z * 1.4 + n * 0.07, 0.06, 0.04, V.UMBER, up=n)
        m.chimney((1.9, 6.4, -5.6), 2.9, smoke=False)
        m.ecrit((-2.55, 2.55, 0.03), 1.05, 0.262, Z, S["rue"])
        m.number((0.15, 2.0, 0.0), Z, S["n3"])
        m.part("rosier", (3.05, 0, 0.04), 0, 0, 1.4)
        m.part("glycine", (-0.6, 3.05, 0.36), 0, 0, 1.2); m.part("glycine", (0.7, 3.10, 0.36), 0.1, 0, 1.1)
        # ------------------------------------------------------------ kitchen
        boards(m, -ix, ix, iz, -0.42, FLOOR, V.PLANK, V.UMBER)
        st = (ix - 1.80, ix, -5.35, -1.55)
        ceiling(m, -ix, ix, iz, -0.42, y0 - 0.14, holes=(st,), big=False)
        m.stairs((ix - 0.9, FLOOR, -1.75), (ix - 0.9, y0, -5.30), 1.76, V.UMBER, surf="wood")
        with m.at((-ix, FLOOR, -4.2), math.pi / 2):
            hearth(m, 1.35, 1.2, 0.6, y0 - 0.3, fire=False)
        table(m, 1.7, 0.95, 0.77, V.UMBER, (-0.95, FLOOR, -2.35), 0.12)
        m.part("assiette", (-1.15, FLOOR + 0.77, -2.2), 0.2, V.CELADON)
        for name, x, y, z, a, s, on in (("pomme", -0.55, 0.77, -2.45, 0, 1.0, ""), ("poires", -0.45, 0.77, -2.25, 0.5, 0.9, ""), ("planche_pain", -0.75, 0.77, -2.6, 0.4, 0.9, ""), ("cruche", -1.55, 0.77, -2.5, 0.8, 1.0, "")):
            m.prop(name, (x, FLOOR + y, z), a, s, inside=True)
        m.prop("chaise_paille", (-1.2, FLOOR, -1.45), 3.0, 1.0, 0.5, inside=True)
        m.prop("arrosoir", (-ix + 0.35, FLOOR, -0.85), 0.7, 1.0, inside=True)
        m.prop("balai", (ix - 0.35, FLOOR, -0.65), 0.2, 1.0, inside=True)
        with m.at((-0.9, FLOOR, iz)):
            shelves(m, 2.4, 2.0, 4, things=0.7, full=0.45, solid=True)
        # ------------------------------------------------------------ the room upstairs
        m.rect_floor(-ix - 0.2, ix + 0.2, iz - 0.2, 0.15, y0, 0.10, (V.PLANK, V.UMBER), None, holes=(st,), surf="wood")
        m.railing((st[0] - 0.05, y0, st[2] + 0.1), (st[0] - 0.05, y0, st[3]), "bois")
        m.railing((st[0] - 0.05, y0, st[3] + 0.02), (ix + 0.2, y0, st[3] + 0.02), "bois")
        with m.at((-ix - 0.18, y0, -2.05), math.pi / 2):
            bed(m, 1.25, 2.1, quilt=(V.KILIM, V.RAW), alcove=False)
        m.prop("gueridon", (-1.35, y0, -0.35), 0.2, 1.0, 0.6, inside=True)
        m.part("lanterne@dedans", (-1.35, y0 + 1.12, -0.35), 0.3, 0, 0.95)
        m.tube([(-1.35, y0 + 1.12, -0.35), (-1.35, y1 + 0.35, -0.35)], 0.008, V.IRON, sides=4)
        m.lamp((-1.35, y0 + 0.85, -0.35), 2.0, True)
        m.lamp((-1.35, y0 + 0.85, 0.6), 1.8)
        m.lamp((-1.35, y0 + 0.85, -0.35), 1.0)
        rug(m, (-0.55, y0, -2.1), 1.5, 2.3, 0.05)
        # Boots at the foot of the bed, a coat on its nail, the notebook under the pillow's edge.
        for s in (-1, 1):
            x = -1.35 + s * 0.09
            m.turned((x, y0, -3.45), [(0.05, 0), (0.055, 0.04), (0.052, 0.12), (0.062, 0.30), (0.066, 0.36), (0.055, 0.36), (0.045, 0.12), (0.001, 0.10)], V.RUST, V.LEATHER, 10, surf="wood") if False else m.lathe((x, y0, -3.45), [(0.05, 0), (0.055, 0.04), (0.052, 0.12), (0.062, 0.30), (0.066, 0.36), (0.055, 0.36), (0.045, 0.14)], V.LEATHER, V.RUST, 10)
            m.cube((x, y0 + 0.05, -3.36), (0.09, 0.09, 0.20), V.LEATHER, V.RUST, bevel=0.03, grain=2, surf="wood")
        m.drape((1.0, y1 + 0.1, iz + 0.12), (1.55, y1 + 0.1, iz + 0.12), 1.25, V.NIGHT, V.FELT, 0.03, 2, 0.05, puff=0.07)
        with m.into("wood"):
            m.cube((-0.55, y0 + 0.25, -4.65), (0.95, 0.5, 0.55), V.LEATHER, V.UMBER, bevel=0.03, solid=True)
            m.cube((-0.55, y0 + 0.515, -4.65), (0.58, 0.03, 0.40), V.LEATHER, V.MADDER, bevel=0.005, plain=True)
        m.ecrit((-0.55, y0 + 0.534, -4.65), 0.54, 0.36, UP, S["carnet"], up=vec(0.05, 0, -1), inside=True)
        m.grow("relique", (-0.55, y0 + 0.56, -4.5), id="carnet", title="Carnet de la rue des Lilas", text="« Mardi. Lessive. Le lilas blanc a fleuri avant le mauve : pari perdu. Mercredi. Un voyageur. Il a dormi, il a laissé du pain et un caillou. Joli caillou. » L’encre n’a pas eu le temps de pâlir.")
        for k, c_ in enumerate(("dessin_1", "dessin_2")):
            m.ecrit((0.75 + k * 0.42, y0 + 1.35 + 0.1 * k, iz + 0.05), 0.34, 0.34, Z, S[c_], up=vec(0.04 - 0.1 * k, 1, 0), inside=True)
        m.grow("but", (-0.4, y0, -1.2), name="chambre de quelqu'un")
        m.ivy((-w / 2 - 0.02, 1.8, -5.2), -X, 2.6, 3.6)
        m.ivy((w / 2 + 0.02, 1.6, -1.2), X, 1.6, 3.0)
    m.finish(out, "habitee", 40)


def penchee(out):
    """Number 5: three storeys that lean over the lane to smell the flowers."""
    m = Lieu(713)
    w, d = 6.0, 7.4
    ya, yb, yc, rise = 3.10, 6.00, 8.35, 3.6
    ix, iz = w / 2 - 0.40, -d + 0.40
    see = dict(see=True)
    with m.at((4.4, 0, NORTH - 0.35), turn=rot(X, 0.028) @ rot(Z, 0.022)):
        shell(m, w, d, ya - 0.1, {0: [hole(2.1, FLOOR, 1.7, 2.35, 0.5, "door", tint=V.HONEY, ajar=1.9), win(4.4, 0.95, "fen_b", V.HONEY, **see)], 1: [win(2.0, 0.95, "fen_a", V.HONEY, **see)], 2: [win(2.0, 0.95, "fen_a", V.HONEY, **see)]}, inner=(V.LIME, V.CELADON), foot=0.9)
        m.joists((-w / 2, 0, 0.32), X, w, ya - 0.02, 0.32)
        frame_storey(m, w, d + 0.32, ya, yb - 0.1, {0: [win(1.5, 0.8, "fen_a", V.HONEY, V.HONEY, **see), win(4.5, 0.8, "fen_a", V.HONEY, V.HONEY, **see), bite(3.0, 1.75, 0.42, 0.5)], 1: [win(5.4, 0.8, "fen_a", V.HONEY), bite(2.6, 1.3, 0.7, 0.8)], 2: [win(3.0, 0.8, "fen_a", V.HONEY, **see)], 3: [win(3.6, 0.8, "fen_a", V.HONEY, **see), bite(6.4, 0.8, 0.4)]},
                     (V.LIME, V.SAFFRON), V.UMBER, "fan", z0=0.32, inner=(V.LIME, V.CELADON))
        m.joists((-w / 2, 0, 0.62), X, w, yb - 0.02, 0.30)
        frame_storey(m, w, d + 0.62, yb, yc, {0: [hole(3.0, 0.04, 1.8, 2.05), bite(5.2, 1.0, 0.4, 0.55), eye(w, yc - yb + 0.60)], 1: [win(4.0, 0.7, "fen_a", V.HONEY, **see), bite(1.8, 1.1, 0.4)], 2: [win(2.0, 0.7, "fen_a", V.HONEY, **see), bite(4.4, 1.3, 0.5, 0.6)], 3: [win(3.6, 0.7, "fen_a", V.HONEY, V.HONEY, **see)]},
                     (V.LIME, V.SAFFRON), V.UMBER, "cross", z0=0.62, inner=(V.LIME, V.CREAM), tops={0: gable_top(w, yc, rise), 2: gable_top(w, yc, rise)})
        m.part("oculus", (0, yc + 1.05, 0.56), 0, V.HONEY)
        m.beam((0, yc + 1.9, 0.1), (0, yc + 1.9, 1.75), 0.16, 0.18, V.UMBER)
        m.rope((0, yc + 1.8, 1.55), (0.0, yb + 1.1, 1.55), 0, 0.013, 3)
        m.gable_roof(w, d + 0.62, yc, rise, 0.62, "z", tint=(V.PETROL, V.NIGHT, V.VERDIGRIS), sag=0.12, holes=([(-1.6, 0.5, 1.1, 0.26, 1.0)], [(2.2, 0.35, 0.5, 0.12, 3.0)]))
        m.chimney((-1.7, 9.6, -5.6), 3.0, smoke=False)
        m.balcony(-2.2, 2.2, yb + 0.02, 0.62, 1.45, "bois", V.UMBER)
        m.part("jardiniere_c", (-1.3, yb + 0.62, 2.03), 0, V.HONEY)
        m.part("jardiniere_c", (1.3, yb + 0.62, 2.03), 0, V.HONEY)
        m.grow("vue", (0.0, yb + 0.05, 1.25), name="Au-dessus des lilas")
        m.number((0.35, 2.05, 0.0), Z, S["n5"])
        # Inside: two flights, one against each wall.
        boards(m, -ix, ix, iz, -0.40, FLOOR, V.COBBLE, V.RAW)
        s1, s2 = (ix - 1.8, ix, -5.05, -1.6), (-ix, -ix + 1.8, -5.0, -1.5)
        m.rect_floor(-ix - 0.2, ix + 0.2, iz - 0.2, 0.14, ya, 0.12, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER), holes=(s1,), surf="wood")
        m.rect_floor(-ix - 0.2, ix + 0.2, iz - 0.2, 0.44, yb, 0.12, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER), holes=(s2,), surf="wood")
        m.stairs((ix - 0.9, FLOOR, -1.7), (ix - 0.9, ya, -5.02), 1.76, V.UMBER, surf="wood")
        m.stairs((-ix + 0.9, ya, -4.95), (-ix + 0.9, yb, -1.52), 1.76, V.UMBER, surf="wood")
        m.railing((s1[0] - 0.05, ya, -4.6), (s1[0] - 0.05, ya, -1.6), "croix")
        m.railing((s1[0] - 0.05, ya, -1.58), (ix, ya, -1.58), "croix")
        m.railing((s2[1] + 0.05, yb, -4.98), (s2[1] + 0.05, yb, -1.95), "croix")
        m.railing((s2[0], yb, -5.02), (s2[1] + 0.05, yb, -5.02), "croix")
        # Below: the florist who sold nothing but lilac. On top: a chair turned towards the window.
        table(m, 1.9, 0.75, 0.80, V.UMBER, (-0.9, FLOOR, -5.6), 0.0)
        for k, x in enumerate((-1.6, -1.0, -0.35)):
            m.part(("pot_a", "pot_b", "pot_a")[k], (x, FLOOR + 0.80, -5.65), k, 0, 0.75)
        for name, x, y, z, a, s, q in (("baquet", -2.0, FLOOR, -2.0, 0.3, 1.0, 0.8), ("corbeille", -2.05, FLOOR, -3.0, 1.0, 1.0, 0.8), ("berceuse", 1.5, yb, -0.75, 0.35, 1.0, 0.5), ("vase_haut", 0.1, ya, iz + 0.35, 0.0, 1.0, 0), ("commode", 0.9, yb, iz + 0.1, 0.0, 1.0, 0.8)):
            m.prop(name, (x, y, z), a, s, q, inside=True)
        m.weeds((1.0, yb, -4.6), 1.3, 1.4, 14, ("fern", "celandine", "empodium", "sorrel"), 0.4, 0.8)
        m.grow("recolte", (1.7, yb + 0.02, -5.9), sort="herb", item="herbe_soin")
        m.grow("but", (0.2, ya, -5.8), name="premier étage")
        # The ivy ladder on the east side, up to the loft window.
        m.ivy((w / 2 + 0.05, 2.7, -2.6), X, 2.4, 5.6)
        m.ivy((w / 2 + 0.05, 2.0, -5.6), X, 2.6, 4.2)
        m.ivy((-1.0, 2.2, -d - 0.05), -Z, 3.4, 4.6)
        m.grow("rideau", (1.5, yb - 0.1, 2.1), n=Z, w=1.6, h=1.8)
        m.note("anchors", p=vec(0, yc + 1.75, 1.7))
    m.finish(out, "penchee", 40)


def barbier(out):
    m = Lieu(714)
    w, d, y1, rise = 7.6, 5.8, 3.15, 3.0
    ix, iz = w / 2 - 0.42, -d + 0.42
    r = m.rng
    with m.at((-6.9, 0, SOUTH), math.pi + 0.03):
        shell(m, w, d, y1, {0: [hole(5.75, FLOOR, 1.75, 2.35, 0, "door", tint=V.PETROL, glazed=True, ajar=1.95), hole(2.35, 0.75, 2.9, 1.75, 0.18, stone=True)], 2: [win(2.3, 1.0, "fen_a", V.PETROL, see=True), win(5.4, 1.0, "fen_a", V.PETROL, see=True)], 1: [bite(0, 0, 0.01) | dict(k=None, stone=False, x=3.0, y=1.4, w=0.02, h=0.02)] if False else []},
              stone=(V.LIME, V.CELADON), inner=(V.LIME, V.CREAM), quoin=0, tops={1: gable_top(d, y1, rise), 3: gable_top(d, y1, rise)})
        m.gable_roof(w, d, y1, rise, 0.0, "x", 0.7, 0.45, (V.NIGHT, V.PETROL, V.CLAY), sag=0.16, finial=False, holes=([(-2.2, 0.62, 0.9, 0.24, 5.0)], [(1.3, 0.5, 1.2, 0.3, 1.0)]))
        m.stone((1.95, 0.05, 0.34), (2.2, 0.16, 0.66), 0, bevel=0.04, solid=True)
        # Shop window, one pane missing.
        O = vec(-w / 2, 0, 0)
        for i in range(5):
            x = -w / 2 + 2.35 - 1.45 + i * 0.725
            m.beam((x, 0.75, -0.2), (x, 2.45, -0.2), 0.06 if 0 < i < 4 else 0.10, 0.08, V.PETROL, V.PAINT, up=Z, jitter=0)
            if i < 4 and i != 2:
                m.quad([(x, 0.8, -0.21), (x + 0.725, 0.8, -0.21), (x + 0.725, 2.42, -0.21), (x, 2.42, -0.21)], "glass")
        for y in (0.78, 1.95):
            m.beam((-w / 2 + 0.9, y, -0.2), (-w / 2 + 3.8, y, -0.2), 0.08, 0.08, V.PETROL, V.PAINT, up=Z, jitter=0)
        m.collide_box(vec(-w / 2 + 2.35, 1.6, -0.2), X, UP, Z, vec(1.45, 0.9, 0.05))
        m.cube((-w / 2 + 2.35, 2.90, 0.06), (3.3, 0.66, 0.08), V.PAINT, V.PETROL, bevel=0.015)
        m.ecrit((-w / 2 + 2.35, 2.90, 0.105), 2.5, 0.625, Z, S["barbier"])
        # The pole, turned in wood, its painted spiral.
        p = vec(0.55, 1.35, 0.28)
        m.turned(p, [(0.03, -0.12), (0.085, -0.06), (0.085, 0.0), (0.06, 0.02), (0.06, 1.0), (0.085, 1.02), (0.085, 1.08), (0.03, 1.12), (0.055, 1.18), (0.05, 1.27), (0.001, 1.30)], V.CHALK, V.PAINT, 14)
        for k, tint in ((0, V.MADDER), (math.pi, V.NIGHT)):
            t = np.linspace(0, 1, 40)
            a = t * TAU * 2.2 + k
            m.tube(np.stack([p[0] + 0.058 * np.cos(a), p[1] + 0.03 + t * 0.96, p[2] + 0.058 * np.sin(a)], 1), 0.021, tint, V.PAINT, 5)
        for y in (1.38, 2.42):
            m.beam((p[0], y, 0.0), (p[0], y, 0.28), 0.03, 0.04, V.IRON, V.METAL, jitter=0)
        # ------------------------------------------------------------ inside
        m.rect_floor(-ix, ix, iz, -0.42, FLOOR, 0.5, (V.FAN, V.RAW), surf="wood")
        ceiling(m, -ix, ix, iz, -0.42, y1 - 0.05, holes=((-1.9, 0.3, -4.0, -2.2),), big=False)
        # Mirrors and shelves on the long wall, two chairs facing them.
        for x in (-2.2, -0.35):
            with m.into("wood"):
                m.cube((x, 1.72, iz + 0.03), (1.0, 1.25, 0.05), V.OAK, V.HONEY, bevel=0.02)
                m.cube((x, 0.93, iz + 0.19), (1.15, 0.05, 0.36), V.STONE, 0, bevel=0.012, grain=0)
                m.turned((x + 0.28, 0.955, iz + 0.22), [(0.05, 0), (0.10, 0.03), (0.13, 0.08), (0.12, 0.08), (0.001, 0.03)], V.IVORY, V.LIME, 14)
            m.quad([(x - 0.42, 1.18, iz + 0.062), (x + 0.42, 1.18, iz + 0.062), (x + 0.42, 2.26, iz + 0.062), (x - 0.42, 2.26, iz + 0.062)], "wood", V.METAL, V.SOOT)
            m.quad([(x - 0.42, 1.18, iz + 0.066), (x + 0.42, 1.18, iz + 0.066), (x + 0.42, 2.26, iz + 0.066), (x - 0.42, 2.26, iz + 0.066)], "glass")
            jars(m, x - 0.5, x + 0.12, 0.955, iz + 0.16, 0.2, (V.CELADON, V.PETROL, V.HONEY))
            with m.at((x, FLOOR, -3.55), 0.25 if x < -1 else 2.6):
                chair(m)
        with m.at((ix, FLOOR, -3.2), -math.pi / 2):
            bench(m, 1.9, (0, 0, 0.32), back=True)
            m.ecrit((0, 1.80, 0.03), 1.45, 0.3625, Z, S["nouvelles"], inside=True)
            m.cube((0, 1.80, 0.014), (1.55, 0.46, 0.03), V.OAK, V.UMBER, bevel=0.006, surf="wood")
        m.ecrit((ix - 0.40, FLOOR + 0.50, -3.75), 0.30, 0.30, UP, S["journal"], up=vec(0.9, 0, 0.4), inside=True)
        m.prop("gueridon", (2.7, FLOOR, -4.9), 0.2, 1.0, 0.6, inside=True)
        m.prop("vase_bleu", (2.7, FLOOR, -4.9), 0.2, 1.0, on="gueridon", inside=True)
        m.prop("balai", (-ix + 0.3, FLOOR, -1.0), 1.2, 1.0, inside=True)
        m.weeds((-0.9, FLOOR, -3.0), 1.0, 0.9, 12, ("fern", "celandine", "nettle"), 0.4, 0.8)
        m.stones((-0.8, FLOOR, -3.0), 0.8, 5, 0.18)
        m.grow("recolte", (2.0, FLOOR + 0.02, -2.0), sort="metal", item="cuivre_rouille")
        m.grow("but", (1.3, FLOOR, -1.6), name="barbier")
        m.ivy((w / 2 + 0.02, 2.2, -d / 2), X, 4.0, 4.0)
        m.ivy((1.2, 1.7, -d - 0.02), -Z, 4.4, 3.2)
        m.grow("toit", (1.9, y1 + 0.75, 0.15), w=1.2, d=0.3, yaw=0.0, rich=0.8)
    m.finish(out, "barbier", 40)


def chair(m):
    """Barber's chair: cast iron, cracked leather, a footrest with openwork."""
    with m.into("wood"):
        m.turned((0, 0, 0), [(0.30, 0), (0.30, 0.03), (0.12, 0.08), (0.07, 0.14), (0.06, 0.40), (0.10, 0.44)], V.IRON, V.METAL, 16)
        m.cube((0, 0.50, 0), (0.56, 0.13, 0.52), V.LEATHER, V.MADDER, bevel=0.045)
        m.cube((0, 0.86, -0.27), (0.52, 0.62, 0.12), V.LEATHER, V.MADDER, y=unit(vec(0, 1, -0.16)), bevel=0.045)
        m.cube((0, 1.28, -0.37), (0.26, 0.15, 0.09), V.LEATHER, V.MADDER, bevel=0.035)
        m.tube([(0, 1.12, -0.34), (0, 1.25, -0.40)], 0.018, V.BRASS)
        for s in (-1, 1):
            m.beam((s * 0.31, 0.72, -0.24), (s * 0.31, 0.72, 0.24), 0.07, 0.05, V.UMBER)
            m.tube([(s * 0.31, 0.70, 0.18), (s * 0.31, 0.58, 0.20), (s * 0.28, 0.48, 0.10)], 0.018, V.BRASS)
            m.tube([(s * 0.18, 0.44, 0.20), (s * 0.18, 0.22, 0.42), (s * 0.18, 0.16, 0.58)], 0.016, V.IRON)
        m.cube((0, 0.15, 0.56), (0.42, 0.025, 0.22), V.METAL, V.IRON, bevel=0.004)
    m.collide_box(vec(0, 0.45, 0), X, UP, Z, vec(0.30, 0.45, 0.32))


def lavoir(out):
    """Wash-house: a long basin under a low roof, a spout that still runs, the washing hung to dry beside it."""
    m = Lieu(715)
    w, d = 8.2, 5.4
    bx, bz = 2.7, 1.0
    r = m.rng
    with m.at((5.6, 0, SOUTH + 0.5 + d / 2), 0.0):
        for s in (-1, 1):
            m.course((-bx - 0.2, 0.20, s * (bz + 0.18)), (bx + 0.2, 0.20, s * (bz + 0.18)), 0.50, 0.42, solid=True)
            m.course((s * (bx + 0.18), 0.20, -bz), (s * (bx + 0.18), 0.20, bz), 0.50, 0.42, solid=True)
            for k in range(6):
                if (k, s) != (4, -1):
                    m.stone((-2.2 + k * 0.88, 0.48, s * (bz + 0.16)), (0.74, 0.08, 0.54), y=unit(vec(0, 1, s * -0.22)), bevel=0.03)
        m.note("marks", kind="bassin", p=vec(0, 0.30, 0), s=0.0, x=vec(1, 0, 0), size=[2 * bx, 2 * bz])
        g = shapely.box(-w / 2 - 0.4, -d / 2 - 0.3, w / 2 + 0.4, d / 2 + 0.3).difference(shapely.box(-bx, -bz, bx, bz))
        m.paving(g, V.STONE, V.RAW, 0.06, 5, 9, None, (0.10, 0.24))
        m.rect_floor(-bx, bx, -bz, bz, -0.20, 0.1, (V.COBBLE, V.CELADON), None)
        for x in (-w / 2, -w / 6, w / 6, w / 2):
            for s in (-1, 1):
                if s > 0 and x > w / 2 - 0.1:
                    m.beam((x, 0, s * d / 2), (x + 0.1, 1.1, s * d / 2), 0.18, 0.18, V.UMBER)      # the post that broke
                    continue
                m.beam((x, 0, s * d / 2), (x, 2.60, s * d / 2), 0.18, 0.18, V.UMBER, solid=True)
                m.stone((x, 0.10, s * d / 2), (0.38, 0.28, 0.38))
                for e in (-1, 1):
                    if abs(x + e * 0.6) < w / 2:
                        m.beam((x + e * 0.05, 1.9, s * d / 2), (x + e * 0.66, 2.50, s * d / 2), 0.10, 0.10, V.UMBER)
            m.beam((x, 2.66, -d / 2 - 0.1), (x, 2.66, d / 2 + 0.1), 0.16, 0.18, V.UMBER)
            m.beam((x, 2.7, 0), (x, 4.55, 0), 0.14, 0.14, V.UMBER)
        for s in (-1, 1):
            m.beam((-w / 2 - 0.3, 2.64, s * d / 2), (w / 2 + 0.3, 2.64, s * d / 2), 0.18, 0.20, V.UMBER)
        m.gable_roof(w, d, 2.75, 1.95, d / 2, "x", 0.7, 0.45, (V.RUST, V.CLAY, V.LEAFY), "ecailles", 0.22, finial=False, holes=([(2.9, 0.42, 1.3, 0.40, 2.0)], [(-0.6, 0.55, 0.9, 0.25, 4.0)]))
        # The spout, a stone face worn by the thumb of every child.
        c = vec(-bx - 0.42, 0, 0)
        m.stone(c + UP * 0.65, (0.36, 1.3, 1.0), bevel=0.05, solid=True)
        m.stone(c + UP * 1.36, (0.46, 0.18, 1.2), bevel=0.05)
        m.disc(c + vec(0.19, 0.98, 0), 0.20, X, V.STONE, 0, 18)
        for s in (-1, 1):
            m.turned(c + vec(0.19, 1.05, s * 0.075), [(0.055, 0), (0.05, 0.02), (0.02, 0.03), (0.001, 0.025)], V.VERDIGRIS, V.METAL, 10, axis=X)
        m.tube([c + vec(0.16, 0.92, 0), c + vec(0.34, 0.94, 0), c + vec(0.42, 0.88, 0)], 0.035, V.COPPER, sides=8)
        m.grow("jet", c + vec(0.42, 0.86, 0), out=X)
        m.part("nenuphar", (1.2, 0.31, 0.2), 0.4, 0, 0.62); m.part("nenuphar", (-0.3, 0.31, -0.35), 2.0, 0, 0.45)
        m.ecrit((-w / 6, 1.75, -d / 2 - 0.10), 0.50, 0.50, -Z, S["lavoir"])
        m.cube((-w / 6, 1.75, -d / 2 - 0.095), (0.54, 0.54, 0.02), V.METAL, V.IRON, bevel=0.004)
        for name, x, z, a in (("baquet", -3.4, 1.9, 0.3), ("corbeille", 3.45, -1.75, 0.8), ("seau", 3.3, 0.7, 0.2)):
            m.prop(name, (x, 0.06, z), a, 1.1)
        m.grow("recolte", (2.4, 0.08, 1.75), sort="mushroom", item="cristal_eau")
        m.grow("but", (0.0, 0.06, -1.95), name="lavoir")
        m.weeds((0, 0.06, 0), 4.0, 2.6, 16, ("fern", "empodium", "sorrel"), 0.4, 0.7)
        m.ivy((w / 2 + 0.1, 1.4, -d / 2), X, 0.7, 2.6)
        m.grow("rideau", (2.6, 2.95, d / 2 + 0.75), n=Z, w=2.6, h=1.7)
        m.grow("toit", (-2.2, 4.75, -0.2), w=1.4, d=0.35, yaw=0.0, rich=0.8)
    m.finish(out, "lavoir", 36)


def rue(out):
    """The lane itself: paving, lilacs, washing, a cart, whatever flowers between the stones."""
    m = Lieu(716)
    r = m.rng
    g = shapely.union_all([shapely.box(-15.0, -2.6, 9.4, 2.2), blob(-15.4, -0.2, 2.6, 2.0, 5), blob(9.6, -0.2, 3.2, 2.2, 6), shapely.box(-2.6, -3.6, 1.0, -2.0)])
    m.paving(g, V.FAN, V.RAW, 0.04, 34, 3, shapely.box(-18, -4.2, 13, 2.64), (0.12, 0.55))
    # Gutter in the middle.
    for x in np.arange(-15.5, 9.8, 0.62):
        if r.random() < 0.86:
            m.stone((x, 0.035, 0.15 + 0.10 * math.sin(x * 0.4)), (0.58, 0.06, 0.26), V.SILVER, bevel=0.02)
    # Lilacs: both ends of the lane, the corners, the gardens behind.
    for name, x, z, a, s in (("lilas_a", -15.9, -1.9, 0.2, 1.25), ("lilas_a", -15.6, 2.4, 2.0, 1.15), ("lilas_b", -17.3, 0.7, 1.0, 1.05), ("lilas_c", -8.55, -2.35, 1.4, 0.72), ("lilas_c", 0.10, -3.3, 0.3, 0.92), ("lilas_c", 0.10, -5.6, 2.2, 0.95), ("lilas_b", -2.2, 3.7, 0.9, 1.15), ("lilas_a", -1.2, 5.3, 2.6, 1.3),
                             ("lilas_a", 8.9, -3.0, 0.5, 1.25), ("lilas_b", 10.4, -1.7, 1.8, 1.05), ("lilas_a", 11.2, 2.9, 2.9, 1.25), ("lilas_c", 10.0, 3.6, 0.7, 1.2), ("lilas_a", -12.2, 4.0, 1.9, 1.3), ("lilas_c", -10.9, 3.0, 0.4, 1.1), ("lilas_a", -8.4, -13.0, 1.1, 1.3), ("lilas_b", 0.2, -13.4, 2.4, 1.3), ("lilas_a", 8.6, -9.4, 0.8, 1.3), ("lilas_a", 3.4, 9.6, 2.0, 1.2)):
        m.bough(name, (x, 0, z), a, s)
        m.petals((x, 0.045, z + (0.9 if z < 0 else -0.9)), 1.7, 1.3, 170, name.endswith("b"))
    # Fresh washing: one line over the lane, from window to window, one beside the wash-house.
    m.part("linge_a", (-2.2, 3.95, 0.1), math.pi / 2 + 0.04)
    for z in (NORTH + 0.2, SOUTH + 0.1):
        m.turned((-2.2, 3.92, z), [(0.03, 0), (0.05, 0.03), (0.03, 0.06)], V.IRON, V.METAL, 8)
    m.beam((-2.2, 0, SOUTH - 0.3), (-2.2, 4.0, SOUTH - 0.3), 0.12, 0.12, V.UMBER, solid=True)
    m.part("linge_b", (12.6, 1.95, 5.9), -0.5)
    for s in (-1, 1):
        q = vec(12.6, 0, 5.9) + rot(UP, -0.5) @ X * 2.5 * s
        m.log(q - UP * 0.4, q + UP * 2.1, 0.05, V.OAK, V.UMBER, 7, 0.02, True, 0.85)
    m.prop("corbeille", (12.0, 0.02, 4.9), 0.3, 1.15)
    # Handcart left on its shafts.
    with m.at((2.0, 0, 1.55), 0.25):
        m.cube((0, 0.66, 0), (1.5, 0.06, 0.86), V.PLANK, V.SILVER)
        for s in (-1, 1):
            m.cube((0, 0.82, s * 0.42), (1.5, 0.28, 0.04), V.PLANK, V.SILVER)
            m.beam((-0.7, 0.60, s * 0.36), (1.85, 0.30, s * 0.30), 0.06, 0.08, V.UMBER)
            m.wheel((-0.15, 0.48, s * 0.56), 0.48, Z * s, 10, V.UMBER)
        m.beam((-0.15, 0.48, -0.55), (-0.15, 0.48, 0.55), 0.07, 0.07, V.UMBER)
        m.collide_box(vec(0.1, 0.5, 0), X, UP, Z, vec(0.85, 0.45, 0.55))
        for k in range(3):
            m.part(("pot_b", "pot_a", "pot_b")[k], (-0.45 + k * 0.45, 0.69, 0.05), k * 1.3, 0, 0.8)
    bench(m, 1.7, (-9.7, 0.02, -2.15), 0.0, V.SILVER, "wall", True)
    gramophone(m, (-7.05, 0.02, -1.98), 0.30)
    m.grow("geste", (-6.95, 1.0, -1.5), name="gramophone")
    m.grow("danse", (-4.4, 0.05, 0.15))
    # A lamp post without its flame, wrapped in bindweed.
    m.turned((8.0, 0, -2.15), [(0.20, 0), (0.20, 0.10), (0.12, 0.18), (0.07, 0.5), (0.05, 0.9), (0.045, 2.9), (0.09, 2.95), (0.05, 3.05)], V.IRON, V.METAL, 12)
    m.tube([(8.0, 3.0, -2.15), (8.0, 3.35, -2.15), (7.75, 3.55, -2.15), (7.5, 3.40, -2.15)], 0.022, V.IRON)
    m.part("lanterne@jour", (7.5, 3.40, -2.15), 0.2, 0, 1.2)
    m.collide_box(vec(8.0, 1.5, -2.15), X, UP, Z, vec(0.1, 1.5, 0.1))
    m.weeds((-3.0, 0.03, -2.3), 11.5, 0.35, 44, ("dandelion", "daisy", "fern", "celandine", "sorrel", "poppy"), 0.45, 0.95)
    m.weeds((-3.0, 0.03, 2.4), 11.5, 0.35, 40, ("dandelion", "daisy", "fern", "clover", "sorrel", "cornflower"), 0.45, 0.95)
    m.weeds((-3.0, 0.03, 0.1), 12.0, 1.8, 40, ("dandelion", "clover", "daisy", "sorrel"), 0.35, 0.7)
    for what, x, z, rad, n in (("daisy", -13, 8, 4, 40), ("poppy", 11, 8, 3, 30), ("periwinkle", 0.6, -7, 2.5, 34), ("meadowsweet", -2, 9.5, 3, 26), ("cornflower", 13.5, -4, 3, 30)):
        m.grow("semis", (x, 0, z), what=what, r=float(rad), count=n, lo=0.7, hi=1.15)
    m.grow("pousse", (-15.6, 0, -9.0), what="fig", s=0.62)
    m.grow("pousse", (13.6, 0, -8.0), what="plane", s=0.72)
    m.grow("pousse", (-6.5, 0, 12.6), what="apple", s=0.7)
    m.grow("depart", (15.5, 0.03, 0.3))
    m.finish(out, "rue", 28)


MODELS = {"ouverte": ouverte, "habitee": habitee, "penchee": penchee, "barbier": barbier, "lavoir": lavoir, "rue": rue, "disque": disque}
MOVING = {"disque": (vec(-7.05, 0.02 + 0.911, -1.98), 0.30)}
FOOT = [[-12.3, NORTH, 0.05, 7.2, 7.6, -3.3], [-4.6, NORTH, 0.0, 7.6, 8.4, -3.7], [4.4, NORTH - 0.35, 0.0, 6.8, 8.4, -3.7], [-6.9, SOUTH, math.pi, 8.4, 6.8, -2.9], [5.6, 6.1, 0.0, 9.0, 6.0, 0.0], [-2.8, -0.1, 0.0, 24.6, 4.4, 0.0]]
CLEAR = [[-10.0, 0.0, 4.5, 0.9], [-3.0, 0.0, 4.5, 0.9], [4.0, 0.0, 4.5, 0.9], [10.5, 0.0, 4.0, 0.8], [12.6, 5.6, 3.0, 0.7]]
SKYLINE = [[-4.6, 0, NORTH, 0.0, 6.8, 7.4, 5.15, 9.05], [4.4, 0, NORTH, 0.0, 6.0, 7.4, 8.35, 11.95], [-6.9 - 3.8, 0, SOUTH + 2.9, -math.pi / 2, 5.8, 7.6, 3.15, 6.15]]

if __name__ == "__main__":
    main(MODELS, sys.argv)
