"""Le Relais du carrefour, a coaching inn.   python chemin_relais.py models <raw folder> [name ...]

An L around a paved court, turned towards the trail: the inn with its gallery under the wisteria, its table still
laid and the one lamp that people keep filled; the stable, its hayloft and the dovecote; the last coach under the
ivy. Ways up: the gallery stairs, the stable ladder, the ivy of the dovecote. Top: the dovecote.
"""
import math
import sys

import numpy as np
import shapely

import village_kit as V
from chemin_gestes import cor, crochet
from chemin_kit import CELLS_, Lieu, X, Z, bite, blob, crest  # noqa: F401
from ruinlib import UP, rot, unit, vec
from village_kit import TAU, main
from village_rooms import bed, bench, boards, ceiling, counter, cushion, frame_storey, gable_top, hearth, hole, jars, rug, shell, shelves, table, win

YAW = math.radians(135)                          # its front looks at the trail
T = lambda p: rot(UP, YAW) @ np.asarray(p, float)
S = CELLS_
FLOOR, UPPER = 0.10, 3.36


def auberge(out):
    m = Lieu(701)
    w, d, y1, rise = 12.4, 7.6, 5.96, 4.2
    ix, iz = w / 2 - 0.42, -d + 0.42
    see = dict(see=True)
    with m.at((0, 0, 0), YAW), m.at((-2.0, 0, -3.2)):
        shell(m, w, d, 3.1, {0: [hole(6.7, FLOOR, 1.75, 2.45, 0.5, "door", tint=V.MADDER, ajar=1.9), win(9.7, 0.95, "fen_b", V.FIR, V.FIR, **see), win(3.7, 0.95, "fen_a", V.FIR, None, **see), win(1.7, 0.95, "fen_a", V.FIR, V.FIR, **see)],
                             1: [win(1.5, 0.95, "fen_a", V.FIR, **see)], 2: [win(2.6, 0.95, "fen_a", V.FIR, V.FIR, **see), win(9.4, 0.95, "fen_a", V.FIR, None, **see)], 3: [win(4.0, 0.95, "fen_b", V.FIR, V.FIR, **see)]},
              inner=(V.LIME, V.CREAM), quoin=0)
        m.stone((0.5, 0.05, 0.35), (2.4, 0.14, 0.7), 0, bevel=0.04, solid=True)
        up = lambda x, k="fen_a", **q: win(x, 0.85, k, V.FIR, **q)
        frame_storey(m, w, d, UPPER, y1, {0: [up(1.4, shut=V.FIR), hole(3.6, 0.02, 1.7, 2.12), up(6.3, shut=V.FIR), hole(8.9, 0.02, 1.7, 2.12), up(11.1), bite(5.2, 1.75, 0.33, 0.4), bite(7.4, 0.55, 0.3)],
                                          1: [up(2.2), up(5.4), bite(3.8, 1.5, 0.75, 0.95), bite(1.1, 0.6, 0.3)], 2: [up(2.0, shut=V.FIR), up(5.0), up(9.0, shut=V.FIR), bite(3.5, 1.5, 0.6, 0.7), bite(7.0, 1.0, 0.45)],
                                          3: [up(2.2, shut=V.FIR), up(5.4), bite(6.8, 1.9, 0.3)]},
                     (V.LIME, V.OCHRE), V.UMBER, "cross", inner=(V.LIME, V.CREAM), tops={1: gable_top(d, y1, rise), 3: gable_top(d, y1, rise)})
        m.gable_roof(w, d, y1, rise, 0.0, "x", 0.75, 0.55, (V.RUST, V.CLAY, V.UMBER), sag=0.26, finial=False,
                     holes=([(3.9, 0.60, 2.0, 0.34, 1.0), (-3.9, 0.22, 0.6, 0.10, 4.0)], [(3.6, 0.62, 1.7, 0.30, 2.0), (-1.5, 0.35, 0.5, 0.12, 5.0)]))
        m.chimney((-w / 2 + 1.0, 8.4, -d / 2 - 0.5), 3.2, (1.0, 0.8), 2, False)
        m.chimney((w / 2 - 0.62, 5.0, -d / 2), 6.0, (1.5, 0.9), 3, False, layer=V.RUBBLE)
        # The gallery along the court, its posts down to the paving.
        m.balcony(-w / 2, w / 2 + 2.4, UPPER, 0.0, 1.95, "bois", V.UMBER, False, (True, False), gate=(-2.35, -0.55))
        for x in (-w / 2 + 0.1, -2.45, -0.45, 3.0, w / 2 - 0.1):
            m.beam((x, 0, 1.78), (x, 5.62, 1.78), 0.17, 0.17, V.UMBER)
            m.collide_box(vec(x, 2.8, 1.78), X, UP, Z, vec(0.09, 2.8, 0.09))
            m.stone((x, 0.10, 1.78), (0.36, 0.28, 0.36))
            for s in (-1, 1):
                if abs(x + s * 0.7) < w / 2:
                    m.beam((x + s * 0.05, 2.55, 1.78), (x + s * 0.66, 3.12, 1.78), 0.11, 0.11, V.UMBER)
                    m.beam((x + s * 0.05, 5.0, 1.78), (x + s * 0.56, 5.5, 1.78), 0.09, 0.09, V.UMBER)
        m.beam((-w / 2, 5.6, 1.78), (w / 2, 5.6, 1.78), 0.17, 0.18, V.UMBER)
        m.slope((0, 5.72, 0), X, w + 0.7, Z, [(2.30, -0.18), (1.78, 0.0), (0.0, 0.62)], (V.RUST, V.CLAY), holes=[(4.6, 0.5, 1.2, 0.5, 3.0), (-5.0, 0.8, 0.5, 0.3, 7.0)], rafters=True)
        for x, k in ((-5.4, 0.95), (-3.6, 1.05), (1.2, 1.0), (2.6, 0.9), (4.2, 1.1), (5.5, 0.95)):
            m.part("glycine", (x, 5.55, 1.72), m.rng.uniform(-0.2, 0.2), 0, k * 1.25)
        for x in (-6.0, 2.9):                     # its trunks climb the posts
            t = np.linspace(0, 1, 14)
            m.tube(np.stack([x + 0.14 * np.cos(t * 9), t * 5.5, 1.78 + 0.14 * np.sin(t * 9)], 1), 0.05, V.SILVER, V.OAK, 7, 0.6)
        # Stairs from the court; their head opens on the gallery.
        m.stairs((-7.0, 0.02, 2.85), (-2.4, UPPER, 2.85), 1.75, V.UMBER, rail="bois", side=(1,))
        m.rect_floor(-2.42, -0.45, 1.93, 3.75, UPPER, 0.10, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER))
        m.railing((-2.4, UPPER, 3.70), (-0.5, UPPER, 3.70), "bois")
        m.railing((-0.5, UPPER, 3.70), (-0.5, UPPER, 1.95), "bois")
        for x in (-2.3, -0.6):
            m.beam((x, 0, 3.6), (x, UPPER - 0.1, 3.6), 0.15, 0.15, V.UMBER, solid=True)
        for k, c in enumerate(((-6.0, 0.95), (-3.2, 2.35))):
            m.beam((c[0], 0, 3.55), (c[0], c[1] - 0.2, 3.55), 0.12, 0.12, V.UMBER)
        # ------------------------------------------------------------ the common room
        boards(m, -ix, ix, iz, -0.42, FLOOR, V.PLANK, V.UMBER)
        ceiling(m, -ix, ix, iz, -0.42, UPPER - 0.16)
        with m.at((ix, FLOOR, -d / 2), -math.pi / 2):
            hearth(m, 1.9, 1.35, 0.72, UPPER - 0.3, fire=False)
        table(m, 4.4, 1.05, 0.78, V.UMBER, (2.1, FLOOR, -5.15), 0.0)
        for z in (-5.95, -4.35):
            bench(m, 3.9, (2.1, FLOOR, z))
        r = m.rng
        for i in range(4):
            for s in (-1, 1):
                if (i, s) != (3, 1):
                    m.part("assiette", (0.45 + i * 1.08 + r.uniform(-0.05, 0.05), FLOOR + 0.78, -5.15 + s * 0.33), (0 if s > 0 else math.pi) + r.uniform(-0.2, 0.2), int((V.IVORY, V.CELADON, V.ASHBLUE)[i % 3]))
        for name, x, z, a, s in (("bougies", 1.6, -5.15, 0.4, 1.0), ("cruche", 2.7, -5.2, 1.0, 1.0), ("planche_pain", 3.55, -5.1, 0.3, 1.0), ("bouteilles", 0.35, -5.15, 0.2, 0.9)):
            m.prop(name, (x, FLOOR + 0.78, z), a, s, inside=True)
        m.ecrit((4.02, FLOOR + 0.787, -4.80), 0.26, 0.195, UP, S["mot"], up=vec(0.2, 0, -1), inside=True)
        # The one lamp, over the table.
        m.tube([(2.1, UPPER - 0.4, -5.15), (2.1, 2.30, -5.15)], 0.010, V.IRON, sides=4)
        m.part("lanterne@dedans", (2.1, 2.32, -5.15), 0.3, 0, 1.25)
        m.lamp((2.1, 1.92, -5.15), 2.3, True)
        m.lamp((2.1, 1.92, -5.15), 2.1)
        # The evening the horn has called: lanterns along the gallery, a lamp in each room (sites/relais.gd).
        for x, y in ((-4.3, 2.98), (-1.45, 2.98), (1.25, 2.98), (4.6, 2.98), (-5.0, 5.44), (-1.45, 5.44), (1.3, 5.44), (4.4, 5.44)):
            m.part("lanterne", (x, y, 1.78), x, 0, 0.95)
            m.lamp((x, y - 0.45, 1.86), 1.25)
        for x, y, z, e in ((-3.6, 2.35, -3.4, 1.7), (-3.4, UPPER + 1.75, -4.0, 1.7), (3.3, UPPER + 1.9, -3.4, 1.2)):
            m.part("lanterne", (x, y, z), x, 0, 1.0)
            m.lamp((x, y - 0.42, z), e)
        crochet(m, vec(-0.45, 1.98, 1.78 + 0.135), Z)
        # Counter, keys, prices, the shelves of the last bottles.
        with m.at((-4.1, FLOOR, -5.0), 0.0):
            counter(m, 2.6, tint=V.FIR)
            m.ecrit((0.35, 1.095, 0.02), 0.62, 0.465, UP, S["registre"], up=vec(0.12, 0, -1), inside=True)
            m.cube((0.35, 1.068, 0.02), (0.66, 0.035, 0.49), V.LEATHER, V.MADDER, x=vec(1, 0, 0.12), bevel=0.006, plain=True)
            m.grow("relique", (0.35, 1.12, 0.1), id="registre", title="Registre du Relais", text="« Famille Oriel, 4, et un ours en bois. Une dame et son métronome. Un monsieur pressé (resté neuf jours). » Dernière page, une autre main : « La malle du soir n’est pas venue. On garde la table mise. La lampe, on la remplit chacun son tour. »")
            m.prop("lampe_huile", (-0.85, 1.09, 0.0), 0.5, 0.9, inside=True)
        with m.at((-4.1, FLOOR, iz)):
            shelves(m, 2.7, 2.2, 4, things=0.8, full=0.5)
        m.ecrit((-1.95, 1.95, iz + 0.03), 0.62, 0.83, Z, S["tarif"], inside=True)
        m.cube((-1.95, 1.95, iz + 0.012), (0.70, 0.91, 0.03), V.OAK, V.UMBER, bevel=0.006)
        with m.at((-ix, 0, -2.2), math.pi / 2):
            m.ecrit((0, 1.75, 0.04), 0.30, 1.20, Z, S["cles"], inside=True)
            m.cube((0, 1.75, 0.02), (0.36, 1.26, 0.035), V.OAK, V.UMBER, bevel=0.006)
        for name, x, z, a, s, q in (("tonneau", -5.2, -6.6, 0.3, 0.95, 0.9), ("chaise_paille", 5.0 - 0.6, -2.0, 2.4, 1.0, 0.6), ("berceuse", 3.6, -6.55, 0.5, 1.0, 0.5), ("horloge", -0.6, iz + 0.25, 0.0, 1.0, 0.8), ("valise", -2.4, -1.0, 0.6, 1.0, 0)):
            m.prop(name, (x, FLOOR, z), a, s, q, inside=True)
        m.weeds((3.8, FLOOR, -1.6), 1.6, 0.7, 7, ("fern", "nettle", "dock"), 0.35, 0.7)
        # ------------------------------------------------------------ upstairs: one room kept, one room given back
        g = shapely.box(-ix - 0.2, 0.2, ix + 0.2, d - 0.2).difference(blob(4.7, 5.3, 0.75, 0.8, 3))
        m.slab(g, UPPER, 0.14, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER), surf="wood")
        cut = shapely.box(-d + 0.2, UPPER, -0.2, y1 + rise - 0.3).intersection(shapely.Polygon([(-d, UPPER), (0, UPPER), (0, y1), (-d / 2, y1 + rise - 0.35), (-d, y1)]))
        cut = cut.difference(shapely.box(-2.9, UPPER, -1.1, UPPER + 2.15)).difference(blob(-5.6, 6.9, 1.0, 1.3, 8))
        with m.into("wood"):
            m.wall(cut, (0.95, 0, 0), (0, 0, 1), UP, 0.14, (V.LIME, V.OCHRE), (V.LIME, V.CREAM), (V.OAK, V.UMBER))
            for z in (-7.3, -5.2, -2.98, -1.02, -0.3):
                m.beam((0.88, UPPER, z), (0.88, y1 - 0.1, z), 0.18, 0.16, V.UMBER)
            m.beam((0.88, UPPER + 2.23, -2.98), (0.88, UPPER + 2.23, -1.02), 0.18, 0.16, V.UMBER)
        with m.at((-ix + 0.1, UPPER, -5.7), math.pi / 2):
            bed(m, 1.15, 2.05, quilt=(V.TWEED, V.RAW), alcove=False)
        for name, x, z, a, s, q in (("armoire", -3.2, iz + 0.32, 0.0, 0.95, 0.9), ("gueridon", -4.9, -3.9, 0.2, 1.0, 0.6), ("chaise_paille", -1.0, -6.3, -0.8, 1.0, 0.6), ("valise", -4.55, -6.9, 1.1, 1.0, 0)):
            m.prop(name, (x, UPPER, z), a, s, q, inside=True)
        m.prop("bougeoir", (-4.9, UPPER, -3.9), 0.0, 1.0, on="gueridon", inside=True)
        rug(m, (-3.2, UPPER, -4.2), 1.9, 2.6, 0.1)
        m.drape((-ix + 0.05, 5.45, -1.6), (-ix + 0.05, 5.45, -2.9), 1.5, V.MADDER, V.FELT, 0.05, 4, 0.5, out=X)
        # The other one: its roof came down, a birch took the bed.
        m.grow("pousse", (3.3, UPPER - 0.1, -4.6), what="birch", s=0.52)
        m.weeds((3.6, UPPER, -4.4), 1.9, 2.4, 30, ("fern", "fern", "celandine", "nettle", "dock", "periwinkle"), 0.5, 1.0)
        for k in range(5):
            a, b = vec(1.9 + k * 0.62, UPPER + 0.10, -6.6 + 0.5 * r.random()), vec(2.4 + k * 0.7, UPPER + r.uniform(0.1, 1.5), -3.6 + 1.2 * r.random())
            m.beam(a, b, 0.09, 0.12, V.UMBER)
        for k in range(26):
            q = vec(r.uniform(1.6, 5.3), UPPER + 0.03, r.uniform(-6.9, -1.0))
            m.cube(q, (0.24, 0.03, 0.34), V.SLATE, V.CLAY, x=unit(vec(1, r.uniform(-0.2, 0.2), r.uniform(-1, 1))), bevel=0.004, plain=True)
        # What climbs outside.
        m.ivy((w / 2 + 0.02, 3.0, -4.3), X, 4.6, 6.0)
        m.ivy((-w / 2 - 0.02, 1.9, -6.4), -X, 1.9, 3.6)
        m.ivy((3.6, 2.2, -d - 0.02), -Z, 4.4, 5.0)
        m.grow("rideau", (4.6, UPPER - 0.1, 1.98), n=Z, w=2.6, h=1.9)
        m.grow("rideau", (5.2, 5.75, 2.2), n=Z, w=1.8, h=1.6)
        m.part("rosier", (1.75, 0, 0.03), 0, 0, 1.45)
        m.part("rosier", (5.6, 0, 0.03), 0, 0, 1.3)
        for x, k in ((2.6, "pot_a"), (-6.0, "pot_b")):
            m.part(k, (x, 0.05, 0.7), 0.4, 0, 1.2)
        m.note("anchors", p=vec(-w / 2 + 1.0, 11.6, -d / 2 - 0.5))
        m.grow("but", (2.0, UPPER, -2.4), name="chambre rendue")
        m.grow("but", (-3.0, UPPER, -2.6), name="chambre gardée")
        m.grow("but", (0.2, FLOOR, -3.0), name="salle commune")
    m.finish(out, "auberge", 40)


def ecurie(out):
    m = Lieu(702)
    L, d, y0, y1, rise = 9.6, 5.6, 3.2, 5.45, 2.5
    TW = 3.8                                      # side of the dovecote tower
    ix = L / 2 - 0.42
    with m.at((0, 0, 0), YAW), m.at((6.5, 0, -4.6), -math.pi / 2):
        # Local axes: the front faces the court; x runs towards the trail.
        arches = [hole(x, 0, 2.25, 2.62, 0.75) for x in (1.9, 4.8, 7.7)]
        shell(m, L, d, y0 - 0.1, {0: arches, 2: [hole(2.4, 1.5, 0.75, 0.75, 1), hole(6.4, 1.5, 0.75, 0.75, 1)], 3: [hole(2.8, 1.5, 0.75, 0.75, 1)]}, inner=(V.LIME, V.CREAM), quoin=0)
        plank = (V.PLANK, V.SILVER)
        frame_storey(m, L, d, y0, y1, {0: [hole(5.55 - 2.22, 0.02, 1.8, 2.0), hole(8.3, 0.7, 0.9, 1.0), bite(1.2, 1.1, 0.5, 0.7)], 2: [hole(4.6, 0.7, 0.9, 1.0), bite(7.6, 1.2, 0.6, 0.6)], 3: [hole(d / 2, 0.75, 1.2, 1.35)]},
                     plank, V.UMBER, "slant", inner=(V.PLANK, V.UMBER), tops={3: gable_top(d, y1, rise)}, skip=(1,))
        m.gable_roof(L, d, y1, rise, 0.0, "x", 0.6, 0.45, (V.LEAFY, V.CLAY, V.RUST), sag=0.20, finial=False, holes=([(-2.9, 0.45, 1.1, 0.35, 3.0)], [(1.6, 0.5, 1.3, 0.30, 6.0)]))
        m.rect_floor(-ix, ix, -d + 0.42, -0.42, 0.06, 0.6, (V.COBBLE, V.RAW), surf="wood")
        # Hayloft, its trapdoor and ladder.
        trap = (1.95, 3.55, -4.9, -3.35)
        m.rect_floor(-ix - 0.2, L / 2, -d + 0.2, -0.2, y0, 0.12, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER), holes=(trap,), surf="wood")
        with m.into("wood"):
            for x in np.arange(-ix + 0.4, ix, 0.92):
                if not trap[0] - 0.1 < x < trap[1] + 0.1:
                    m.beam((x, y0 - 0.21, -d + 0.4), (x, y0 - 0.21, -0.4), 0.15, 0.18, V.UMBER)
            m.beam((-ix, y0 - 0.42, -2.75), (ix, y0 - 0.42, -2.75), 0.22, 0.24, V.UMBER)
        m.ladder((trap[0] + 0.10, 0.06, (trap[2] + trap[3]) / 2), y0 - 0.06, math.pi / 2, 0.55)
        # Stalls along the back wall.
        with m.into("wood"):
            for x in (-3.9, -1.5, 0.9):
                for k in range(5):
                    if (x, k) != (-1.5, 4):
                        m.cube((x, 0.30 + k * 0.24, -4.15), (0.05, 0.22, 1.9), V.PLANK, V.SILVER, bevel=0.006, jitter=0.006, grain=2)
                m.beam((x, 0, -3.2), (x, 1.85, -3.2), 0.15, 0.15, V.UMBER)
                m.turned((x, 1.85, -3.2), [(0.07, 0), (0.10, 0.05), (0.09, 0.12), (0.001, 0.17)], V.BRASS, V.METAL, 10)
                m.collide_box(vec(x, 0.75, -4.15), X, UP, Z, vec(0.05, 0.75, 0.97))
            for x in (-2.7, -0.3):
                m.cube((x, 0.72, -4.95), (2.2, 0.05, 0.42), V.OAK, V.UMBER); m.cube((x, 0.86, -4.74), (2.2, 0.26, 0.05), V.OAK, V.UMBER)
                for k in range(9):
                    m.beam((x - 1.0 + k * 0.25, 1.35, -5.1), (x - 1.0 + k * 0.25, 2.05, -4.75), 0.03, 0.03, V.UMBER)
                m.beam((x - 1.1, 2.05, -4.74), (x + 1.1, 2.05, -4.74), 0.05, 0.05, V.UMBER)
            m.collide_box(vec(-1.5, 0.5, -4.95), X, UP, Z, vec(2.3, 0.5, 0.25))
            # Harness on its pegs: collars and reins.
            for k, x in enumerate((-3.6, -2.6, 3.9)):
                q = np.linspace(0, TAU, 17)
                c = vec(x, 1.75, -0.50 if k < 2 else -5.05)
                s = -1 if k < 2 else 1
                m.tube(np.stack([c[0] + 0.21 * np.cos(q), c[1] + 0.31 * np.sin(q) - 0.05 * np.sin(q) ** 2, c[2] + s * 0.07 + 0 * q], 1), 0.055, V.UMBER, V.LEATHER, 8)
                m.beam(c + UP * 0.31, c + UP * 0.31 + Z * s * 0.2, 0.04, 0.04, V.UMBER)
        for name, x, y, z, a, s, q in (("seau", 0.3, 0.06, -2.9, 0.4, 1.0, 0), ("baquet", -2.6, 0.06, -3.4, 1.4, 1.1, 0.8), ("balai", 4.15, 0.06, -0.75, 0.6, 1.0, 0), ("corbeille", 3.7, y0, -1.2, 0.5, 1.0, 0.8), ("tonneau", 4.0, 0.06, -4.7, 1.0, 1.0, 0.9)):
            m.prop(name, (x, y, z), a, s, q, inside=True)
        for x in (1.9, 7.7):                      # lit with the others when the horn has called
            m.part("lanterne", (x, 2.95, 0.22), x, 0, 0.95)
            m.tube([(x, 2.95, 0.22), (x, 3.05, 0.0)], 0.010, V.IRON, sides=5)
            m.lamp((x, 2.45, 0.30), 1.35)
        # Hay, slept in more than once.
        for x, y, z, s in ((-3.2, y0, -4.2, 1.15), (-1.9, y0, -4.7, 0.8), (-3.9, 0.06, -4.4, 0.55)):
            n = 420
            q = unit(m.rng.normal(size=(n, 3)) * [1, 0.7, 1])
            q[:, 1] = np.abs(q[:, 1])
            m.leaves(vec(x, y, z) + q * [0.95 * s, 0.62 * s, 0.8 * s] * m.rng.uniform(0.75, 1.05, (n, 1)), q + m.rng.normal(0, 0.5, (n, 3)), np.where(m.rng.random(n) < 0.6, V.HONEY, V.FLAX), 0.24 * s, 0.05, 0.1, slim=0.10)
            m.lathe((x, y, z), [(0.90 * s, 0), (0.80 * s, 0.28 * s), (0.45 * s, 0.52 * s), (0.001, 0.60 * s)], V.LEATHER, V.HONEY, 10, squash=0.85)
            m.collide_box(vec(x, y + 0.2 * s, z), X, UP, Z, vec(0.6 * s, 0.2 * s, 0.5 * s))
        m.grow("recolte", (-1.6, y0 + 0.02, -3.1), sort="herb", item="miel_sauvage")
        m.grow("recolte", (0.6, 0.08, -4.3), sort="mushroom", item="champignon_bleu")
        m.grow("but", (0.5, y0, -2.0), name="fenil")
        m.ivy((-L / 2 - 0.02, 2.4, -d / 2), -X, 4.6, 4.6)
        m.ivy((-2.6, 2.0, -d - 0.02), -Z, 4.0, 4.2)
        # ------------------------------------------------------------ the dovecote, over the last bay towards the trail
        with m.at((L / 2 + TW / 2 - 0.05, 0, -0.35)):
            h = 8.15
            wide, deep = TW, TW + 0.5
            y2 = 5.85
            holes = {0: [hole(TW / 2, 0, 1.6, 2.35, 0.8), hole(TW / 2, 3.95, 0.8, 1.0, 1), hole(TW / 2, y2 + 0.42, 1.5, 0.95, 0.4)], 1: [hole(deep / 2, 3.8, 0.8, 1.0, 1), hole(deep / 2, y2 + 0.42, 1.7, 0.95, 0.4)],
                     2: [hole(TW / 2, y2 + 0.42, 1.5, 0.95, 0.4)], 3: [hole(deep / 2 + 0.3, y0 + 0.02, 1.75, 2.05, 0.3), hole(deep / 2, y2 + 0.42, 1.7, 0.95, 0.4)]}
            shell(m, wide, deep, h, holes, inner=(V.LIME, V.CREAM), quoin=0, t=0.36)
            px, pz = wide / 2 - 0.36, deep - 0.36
            m.rect_floor(-px, px, -pz, -0.36, 0.06, 0.6, (V.COBBLE, V.RAW), surf="wood")
            m.rect_floor(-px, px, -pz, -0.36, y0, 0.14, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER), surf="wood")
            m.rect_floor(-px, px, -pz, -0.36, y2, 0.14, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER), holes=((-px - 0.1, px + 0.1, -pz - 0.1, -2.35),), surf="wood")
            m.ladder((0.55, y0, -2.42), y2 - y0, math.pi, 0.55)
            m.railing((-px, y2, -2.30), (0.10, y2, -2.30), "croix")
            # Nesting holes all around, and the owl who took the lease.
            for O, U, l in ((vec(-px + 0.02, 0, -0.5), vec(0, 0, -1), 3.2),):
                N = -np.cross(U, UP)
                for i in range(6):
                    for j in range(3):
                        c = O + U * (0.35 + i * 0.48) + UP * (y0 + 0.45 + j * 0.42)
                        m.disc(c + N * 0.012, 0.10, N, V.PAINT, V.SOOT, 12, surf="wood")
                        m.cube(c - UP * 0.13 + N * 0.06, (0.24, 0.03, 0.12), V.OAK, V.SILVER, x=U)
            top = [(wide / 2 + 0.55, h - 0.15), (wide / 2 + 0.15, h + 0.10), (0.75, h + 2.1)]
            with m.at((0, 0, -deep / 2), math.pi / 4):       # corners of the slopes over the corners of the walls
                m.cone((0, 0, 0), [(a * 1.414, b) for a, b in top], (V.RUST, V.CLAY), 4, "bandes")
            m.slab(shapely.box(-wide / 2, 0, wide / 2, deep), h + 0.02, 0.10, (V.PLANK, V.UMBER), (V.PLANK, V.UMBER))
            for k in range(8):
                a = k * TAU / 8
                m.beam(vec(math.sin(a) * 0.62, h + 1.9, -deep / 2 + math.cos(a) * 0.62), vec(math.sin(a) * 0.62, h + 2.9, -deep / 2 + math.cos(a) * 0.62), 0.10, 0.10, V.UMBER)
            m.cone((0, 0, -deep / 2), [(1.10, h + 2.75), (0.7, h + 3.05), (0.0, h + 4.0)], (V.RUST, V.CLAY), 0)
            m.spike((0, h + 3.95, -deep / 2), 0.7)
            m.note("anchors", p=vec(0, h + 3.6, -deep / 2 + 1.0))
            m.grow("vue", (0.6, y2 + 0.02, -1.25), name="Le colombier du Relais")
            m.grow("recolte", (-0.9, y0 + 0.02, -1.1), sort="herb", item="herbe_soin")
            m.grow("but", (0.5, y2, -1.2), name="colombier")
            m.ivy((wide / 2 + 0.02, 2.6, -deep / 2), X, 3.6, 5.2)
            m.ivy((-1.45, 2.4, 0.02), Z, 1.2, 4.6)
            m.ivy((0.2, 2.2, -deep - 0.02), -Z, 3.2, 4.4)
    m.finish(out, "ecurie", 40)


def cour(out):
    m = Lieu(703)
    r = m.rng
    with m.at((0, 0, 0), YAW):
        # Old paving, eaten by the grass from its edges.
        g = shapely.union_all([blob(-1.5, -0.6, 6.4, 2.7, 1, 19), blob(-1.0, -4.6, 1.9, 2.6, 2), blob(4.6, 0.6, 2.2, 3.6, 3, 17), blob(-6.6, 0.6, 2.2, 1.6, 4)])
        for k in range(16):
            g = g.difference(blob(r.uniform(-8, 6.3), r.uniform(-3.6, 2.6), r.uniform(0.12, 0.42), None, k + 20, 9))
        g = g.intersection(shapely.box(-8.4, -5.4, 6.4, 4.0)).buffer(0)
        m.slab(g, 0.05, 0.4, (V.COBBLE, V.RAW), None, side=(V.STONE, V.RAW))
        # Wall towards the trail, and the arch where the coaches turned in.
        z = 5.4
        m.wall(crest(5.0, [(0, 0.5), (1.6, 0.9), (3.4, 2.0), (5.0, 2.7)], 1), (-9.0, 0, z), X, UP, 0.42, (V.RUBBLE, V.RAW), (V.RUBBLE, V.RAW), inner="wall")
        m.wall(crest(3.6, [(0, 2.6), (1.2, 1.7), (2.4, 0.7), (3.6, 0.9)], 2), (1.7, 0, z), X, UP, 0.42, (V.RUBBLE, V.RAW), (V.RUBBLE, V.RAW), inner="wall")
        arch = shapely.box(0, -0.7, 6.1, 4.55).difference(V.opening(3.05, -0.8, 3.9, 4.75, 1.0, 16))
        arch = arch.union(shapely.Polygon([(1.0, 4.5), (5.1, 4.5), (3.05, 5.65)]))
        m.wall(arch, (-4.35, 0, z + 0.1), X, UP, 0.62, (V.RUBBLE, V.RAW), (V.RUBBLE, V.RAW), (V.STONE, V.RAW), inner="wall")
        m.surround((-4.35, 0, z + 0.1), X, 3.05, 0.0, 3.9, 3.95, 1.0, 0.05, 0.34, 0.74, sill=False)
        for a, b in (((-4.45, 4.50, z - 0.2), (-3.2, 4.50, z - 0.2)), ((0.6, 4.50, z - 0.2), (1.85, 4.50, z - 0.2)), ((-3.4, 4.50, z - 0.2), (-1.3, 5.72, z - 0.2)), ((-1.3, 5.72, z - 0.2), (0.8, 4.50, z - 0.2))):
            m.course(a, b, 0.14, 0.82)
        for s in (-1, 1):
            m.stone((-1.3 + s * 2.35, 0.45, z + 0.32), (0.46, 0.9, 0.40), y=unit(vec(-s * 0.12, 1, -0.3)), bevel=0.06)      # guard stones, scraped by the wheels
        m.note("anchors", p=vec(-1.3, 5.9, z - 0.2))
        m.part("lanterne", (-1.3, 4.0, z - 0.2), 0.2, 0, 1.25)
        m.lamp((-1.3, 3.5, z - 0.2), 2.0)
        m.grow("geste", (-2.45, 1.35, -1.05), name="cor")
        m.stones((2.6, 0, 6.2), 1.0, 9); m.stones((-7.6, 0, 6.0), 1.1, 8); m.stones((4.6, 0, 4.9), 0.8, 5)
        m.ivy((-3.65, 2.0, z + 0.12), Z, 1.3, 4.2); m.ivy((1.2, 1.9, z + 0.12), Z, 1.2, 3.8)
        m.grow("rideau", (-1.9, 4.3, z + 0.16), n=Z, w=2.2, h=1.5)
        m.grow("rideau", (-0.4, 4.35, z - 0.56), n=-Z, w=2.4, h=1.7)
        # The post of the sign (the board itself swings: enseigne()).
        q = vec(-6.7, 0, 6.15)
        m.log(q - UP * 0.5, q + UP * 6.0, 0.15, V.OAK, V.UMBER, 10, 0.01, True, 0.75)
        m.stones(q, 0.45, 7, 0.36)
        m.beam(q + vec(0, 5.35, -0.55), q + vec(0, 5.35, 1.85), 0.14, 0.16, V.UMBER)
        m.beam(q + vec(0, 4.35, 0.06), q + vec(0, 5.25, 0.98), 0.10, 0.10, V.UMBER)
        t = np.linspace(0, 1, 26)
        m.tube(np.stack([q[0] + 0 * t, 5.72 + 0.26 * np.sin(t * 9.5) * (1 - 0.7 * t), q[2] + 0.55 + 0.26 * np.cos(t * 9.5) * (1 - 0.7 * t)], 1), 0.016, V.IRON)
        m.tube([q + vec(0, 5.45, 0.15), q + vec(0, 5.80, 1.0), q + vec(0, 5.45, 1.8)], 0.016, V.IRON)
        m.spike(q + UP * 5.98, 0.8)
        m.ivy(q + vec(0, 1.6, 0.16), Z, 0.7, 3.2)
        # Well.
        c = vec(-6.1, 0, 1.55)
        with m.at(c, 0.3):
            for k in range(4):
                n = 11
                for i in range(n):
                    a = (i + 0.5 * (k % 2)) * TAU / n
                    if (k, i) not in ((3, 2), (3, 3)):
                        m.stone((math.sin(a) * 0.78, 0.10 + k * 0.23, math.cos(a) * 0.78), (0.47, 0.22, 0.32), x=vec(math.cos(a), 0, -math.sin(a)), bevel=0.035)
            m.cylinder_solid = None
            for i in range(8):
                a = i * TAU / 8
                m.collide_box(vec(math.sin(a) * 0.78, 0.45, math.cos(a) * 0.78), vec(math.cos(a), 0, -math.sin(a)), UP, vec(math.sin(a), 0, math.cos(a)), vec(0.36, 0.5, 0.17))
            m.disc((0, 0.42, 0), 0.66, UP, V.PAINT, V.SOOT, 14)
            for s in (-1, 1):
                m.beam((s * 0.88, 0.2, 0), (s * 0.88, 2.15, 0), 0.13, 0.13, V.UMBER, solid=True)
            m.turned((-0.95, 1.55, 0), [(0.05, 0), (0.05, 0.2), (0.11, 0.22), (0.11, 1.68), (0.05, 1.7), (0.05, 1.95)], V.UMBER, V.OAK, 10, axis=X)
            m.tube([(1.0, 1.55, 0), (1.12, 1.55, 0), (1.12, 1.30, 0.12), (1.25, 1.30, 0.12)], 0.016, V.IRON)
            for s in (-1, 1):
                m.slope((0, 2.05, 0), X, 2.3, (0, 0, s), [(0.75, 0.05), (0.4, 0.30), (0, 0.62)], (V.CLAY, V.RUST), rafters=False, holes=[(0.5 * s, 0.5, 0.35, 0.3, 2.0)] if s > 0 else ())
            m.prop("seau", (0.45, 1.02, 0.62), 0.5, 0.9)
        m.grow("recolte", (-7.4, 0.03, 2.6), sort="mushroom", item="cristal_eau")
        # Trough under the stable wall.
        with m.at((5.75, 0, -7.35), 0.0):
            pass
        for name, x, z_, a, s, q_ in (("tonneau", 4.9, -2.9, 0.4, 1.0, 0.9), ("tonneau_b", 5.55, -3.3, 1.4, 0.95, 0.9), ("caisse_a", -8.4, -1.2, 0.3, 1.0, 0.95)):
            m.prop(name, (x, 0.04, z_), a, s, q_)
        # ------------------------------------------------------------ the last coach
        with m.at((3.55, -0.04, 0.95), 0.32):
            coach(m)
        m.grow("recolte", (1.6, 0.06, 1.9), sort="metal", item="cuivre_rouille")
        # Life back in the court.
        for x, z_, s in ((-7.9, 3.9, 0.85), (5.6, 4.6, 0.8), (-8.9, -3.6, 1.0), (4.9, -9.6, 1.0), (12.9, -3.0, 0.9)):
            m.grow("buisson", (x, 0, z_), s=s)
        m.weeds((-1.0, 0.04, 0.5), 6.4, 2.6, 46, ("dandelion", "sorrel", "daisy", "clover", "dock", "poppy"), 0.45, 0.9)
        m.weeds((-6.0, 0.02, 3.6), 2.4, 1.3, 20, ("poppy", "cornflower", "daisy", "goldenrod"), 0.7, 1.1)
        m.weeds((4.6, 0.02, 3.9), 1.6, 1.2, 18, ("fern", "nettle", "meadowsweet", "daisy"), 0.7, 1.1)
        m.grow("pousse", (-10.6, 0, -8.5), what="plane", s=0.78)
        m.grow("pousse", (8.0, 0, -13.2), what="ash", s=0.62)
        m.grow("depart", (-1.3, 0.05, 8.6))
    m.finish(out, "cour", 32)


def coach(m):
    """A four-wheeled coach, one wheel gone, its box on the ground there; ivy has the roof. Along z, nose at +z."""
    red, gold = V.MADDER, V.BRASS
    tilt = rot(Z, -0.09) @ rot(X, 0.03)
    with m.at((0, 0, 0), turn=tilt):
        # Body: a curved belly between the wheels.
        prof = [(-1.02, 0.86), (-1.10, 1.25), (-1.12, 1.72), (-1.06, 2.42), (1.06, 2.42), (1.14, 1.72), (1.05, 1.25), (0.72, 0.92), (0.3, 0.80), (-0.6, 0.80)]
        side = shapely.Polygon(prof)
        win_ = [V.opening(x, 1.62, w, 0.62, 0.25, 6) for x, w in ((-0.72, 0.42), (0.72, 0.42))]
        door = shapely.box(-0.36, 0.92, 0.36, 2.28)
        pane = V.opening(0, 1.62, 0.46, 0.58, 0.25, 6)
        for s in (-1, 1):
            x = s * 0.80
            U = Z if s < 0 else -Z
            f = side if s < 0 else shapely.affinity.scale(side, -1, 1, origin=(0, 0))
            m.wall(f.difference(shapely.union_all(win_ + ([door] if s < 0 else [pane]))), (x, 0, 0), U, UP, 0.05, (V.PAINT, red), (V.FELT, V.PLUM), (V.PAINT, V.UMBER), solid=False, inner="wall")
            for a in (-0.38, 0.38):
                m.beam((x + s * 0.02, 0.86, a), (x + s * 0.02, 2.40, a), 0.05, 0.04, V.HONEY, V.PAINT, jitter=0)
            m.beam((x + s * 0.02, 1.50, -1.10), (x + s * 0.02, 1.50, 1.12), 0.04, 0.05, V.HONEY, V.PAINT, jitter=0)
            m.turned((x + s * 0.02, 2.0, 1.02 * -1), [(0.06, 0), (0.06, 0.02), (0.001, 0.03)], gold, V.METAL, 8, axis=X * s)
        m.part("lanterne", (-0.98, 2.35, 1.05), 0, 0, 0.6); m.part("lanterne", (0.98, 2.35, 1.05), 0, 0, 0.6)
        m.lamp((-1.2, 2.15, 1.1), 1.1)
        with m.at((-0.82, 0.92, -0.36), -1.75):       # the door hangs open
            m.wall(shapely.box(0, 0, 0.70, 1.34).difference(V.opening(0.35, 0.70, 0.46, 0.55, 0.25, 6)), (0, 0, 0), Z * -1, UP, 0.045, (V.PAINT, red), (V.PAINT, red), solid=False, inner="wall")
        for z, yb, yt in ((-1.06, 0.95, 2.42), (1.08, 1.15, 2.42)):
            m.wall(shapely.box(-0.80, yb, 0.80, yt), (0, 0, z), X if z > 0 else -X, UP, 0.05, (V.PAINT, red), (V.FELT, V.PLUM), solid=False, inner="wall")
        m.rect_floor(-0.78, 0.78, -1.05, 1.05, 0.90, 0.08, (V.PLANK, V.UMBER), (V.PLANK, V.UMBER), solid=False)
        for z, sz, lo in ((-1.06, -1, 1.02), (1.08, 1, 1.72)):       # mouldings, and a window at each end
            q = z + sz * 0.012
            for x in (-0.76, 0.76):
                m.beam((x, lo, q), (x, 2.38, q), 0.05, 0.04, V.HONEY, V.PAINT, up=Z, jitter=0)
            for y in (lo, 1.60, 2.36):
                if y >= lo:
                    m.beam((-0.76, y, q), (0.76, y, q), 0.05, 0.04, V.HONEY, V.PAINT, up=Z, jitter=0)
            m.quad([(-0.50 * sz, 1.72, q), (0.50 * sz, 1.72, q), (0.50 * sz, 2.24, q), (-0.50 * sz, 2.24, q)], "wall", V.FELT, V.INK)
            for a, b in (((-0.52, 1.72), (0.52, 1.72)), ((-0.52, 2.25), (0.52, 2.25)), ((-0.52, 1.72), (-0.52, 2.25)), ((0.52, 1.72), (0.52, 2.25)), ((0, 1.72), (0, 2.25))):
                m.beam((*a, q + sz * 0.012), (*b, q + sz * 0.012), 0.04, 0.03, V.UMBER, V.PAINT, up=Z, jitter=0)
        for z in (-0.82, 0.82):
            m.cube((0, 1.18, z), (1.5, 0.14, 0.44), V.FELT, V.PLUM, bevel=0.04)
            m.cube((0, 1.62, z + (0.20 if z > 0 else -0.20)), (1.5, 0.62, 0.08), V.FELT, V.PLUM, bevel=0.03)
        # Roof, rail, the trunks nobody unloaded.
        n = 7
        P = np.array([[(u * 0.92, 2.44 + 0.13 * (1 - u * u), v) for v in np.linspace(-1.22, 1.26, 5)] for u in np.linspace(-1, 1, n)])
        m.sheet(P, V.LEATHER, V.UMBER, 0.0, surf="wall")
        m.cube((0, 2.42, 0.02), (1.80, 0.06, 2.46), V.OAK, V.UMBER)
        for s in (-1, 1):
            m.tube([(s * 0.82, 2.74, -1.15), (s * 0.82, 2.74, 0.6)], 0.014, gold)
            for z in (-1.15, -0.56, 0.02, 0.6):
                m.tube([(s * 0.82, 2.46, z), (s * 0.82, 2.74, z)], 0.011, gold)
        for x, y, z, sx, sy, sz, t in ((-0.30, 2.80, -0.75, 0.85, 0.42, 0.55, V.UMBER), (0.42, 2.74, -0.2, 0.55, 0.32, 0.8, V.RUST), (-0.25, 2.72, 0.15, 0.6, 0.26, 0.5, V.HONEY)):
            m.cube((x, y, z), (sx, sy, sz), V.LEATHER, t, bevel=0.03, x=vec(1, 0, 0.1))
            for e in (-0.28, 0.28):
                m.cube((x + e * sx, y, z), (0.05, sy + 0.015, sz + 0.015), V.LEATHER, V.SOOT, bevel=0.004, plain=True)
        # Driver's box and dashboard, springs, undercarriage.
        m.cube((0, 1.72, 1.52), (1.35, 0.10, 0.50), V.LEATHER, V.UMBER, bevel=0.03)
        m.cube((0, 1.45, 1.50), (1.25, 0.46, 0.62), V.PAINT, red, bevel=0.02)
        m.cube((0, 1.12, 1.95), (1.35, 0.05, 0.42), V.OAK, V.UMBER)
        a = np.linspace(0, 1, 6)                      # splashboard: leather on an iron frame, curled forward
        P = np.array([[(x, 1.12 + 0.44 * q, 2.08 + 0.22 * q * q) for q in a] for x in np.linspace(-0.56, 0.56, 4)])
        m.sheet(P, V.LEATHER, V.RUST, 0.0, surf="cloth")
        for x in (-0.58, 0.0, 0.58):
            m.tube([(x, 1.12 + 0.44 * q, 2.085 + 0.22 * q * q) for q in a], 0.014, V.IRON)
        m.tube([(-0.58, 1.56, 2.305), (0.58, 1.56, 2.305)], 0.014, V.IRON)
        for s in (-1, 1):
            m.beam((s * 0.42, 0.62, -1.9), (s * 0.42, 0.62, 1.95), 0.10, 0.12, red, V.PAINT)
            q = np.linspace(0, math.pi, 9)
            for z in (-1.35, 1.35):
                m.tube(np.stack([s * 0.62 + 0 * q, 0.72 + 0.32 * np.sin(q), z + 0.42 * np.cos(q)], 1), 0.026, V.IRON)
        m.cube((0, 1.18, -1.62), (1.3, 0.58, 0.72), V.LEATHER, V.UMBER, bevel=0.04)
        m.collide_box(vec(0, 1.45, 0.1), X, UP, Z, vec(0.86, 1.05, 1.95))
    m.beam((-0.95, 0.62, -1.38), (0.92, 0.74, -1.38), 0.10, 0.12, V.UMBER)
    m.beam((-0.95, 0.40, 1.38), (0.92, 0.55, 1.38), 0.10, 0.12, V.UMBER)
    for x, z, r in ((-0.98, -1.38, 0.66), (0.98, -1.38, 0.68), (0.98, 1.38, 0.50)):
        m.wheel((x, r - 0.05, z), r, X if x > 0 else -X, 12, V.OCHRE, turn=z)
    m.wheel((-1.75, 0.09, 1.55), 0.50, unit(vec(0.18, 1, 0.05)), 12, V.OCHRE)            # the one that gave up
    m.log((0, 0.58, 1.9), (-0.12, 0.10, 4.3), 0.055, V.OAK, V.UMBER, 8, 0.01, False)
    m.grow("couverture", (0.05, 2.60, -0.1), w=1.7, d=2.3, yaw=0.0)
    m.grow("couverture", (0.0, 1.50, -1.62), w=1.2, d=0.6, yaw=0.0)
    m.ivy((0.98, 1.4, -0.2), X, 2.4, 2.6)
    m.ivy((0.0, 1.3, -2.02), -Z, 1.6, 2.2)
    m.grow("rideau", (-0.95, 2.55, -0.75), n=-X, w=1.0, h=1.3)
    m.grow("rideau", (0.98, 2.60, 0.3), n=X, w=1.6, h=1.6)
    m.grow("rideau", (-0.2, 2.62, 1.30), n=Z, w=1.1, h=0.9)


def enseigne(out):
    """The board that creaks; hook at the origin, faces along x."""
    m = Lieu(704)
    s = 1.30
    for z in (-0.42, 0.42):
        m.tube([(0, 0, z), (0, -0.16, z)], 0.012, V.IRON)
    m.cube((0, -0.16 - s / 2, 0), (0.055, s, s), V.OAK, V.UMBER, bevel=0.012, grain=1)
    for a, b in (((0, -0.16, -s / 2 - 0.02), (0, -0.16, s / 2 + 0.02)), ((0, -0.16 - s, -s / 2 - 0.02), (0, -0.16 - s, s / 2 + 0.02)), ((0, -0.16, -s / 2), (0, -0.16 - s, -s / 2)), ((0, -0.16, s / 2), (0, -0.16 - s, s / 2))):
        m.beam(a, b, 0.10, 0.07, V.HONEY, V.PAINT, jitter=0)
    for k in (-1, 1):
        m.ecrit((k * 0.030, -0.16 - s / 2, 0), s * 0.95, s * 0.95, X * k, S["enseigne"])
    m.finish(out, "enseigne", 24, False)


MODELS = {"auberge": auberge, "ecurie": ecurie, "cour": cour, "enseigne": enseigne, "cor": cor}
DIM = 0.70
MOVING = {"enseigne": (T((-6.7, 5.27, 7.15)), YAW), "cor": (T((-2.45, 1.98, -1.42 + 0.135)), YAW)}


def foot(x, z, w, d, turn=0.0):
    p = T((x, 0, z))
    return [p[0], p[2], YAW + turn, w, d, 0.0]


FOOT = [foot(-2.0, -7.0, 13.2, 8.4), foot(9.3, -4.6, 6.2, 10.2), foot(9.4, 2.0, 5.0, 4.6), foot(-4.6, -0.3, 5.2, 2.2), foot(3.6, 1.0, 2.6, 4.8), foot(-6.1, 1.55, 2.2, 2.2), foot(-6.5, 5.3, 5.0, 0.9), foot(3.4, 5.3, 3.6, 0.9)]
CLEAR = [[*T((-1.0, 0, 0.5))[[0, 2]], 7.5, 0.75], [*T((-1.3, 0, 6.0))[[0, 2]], 3.2, 0.9], [*T((3.8, 0, 0.8))[[0, 2]], 3.5, 0.8]]

SKYLINE = [[*(T((-2.0 + 6.2, 0, -7.0))), YAW + math.pi / 2, 7.6, 12.4, 5.9, 10.1], [*(T((9.3, 0, 0.2))), YAW, 5.6, 9.6, 5.4, 7.9], [*(T((9.4, 0, 4.0))), YAW, 3.8, 4.2, 8.15, 12.05]]

if __name__ == "__main__":
    main(MODELS, sys.argv)
