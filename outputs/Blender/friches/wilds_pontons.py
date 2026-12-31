"""Les Pontons: the outpost of the drowned gardens, a hamlet on stilts where the bank gives way to the lake.

    python wilds_pontons.py <raw folder> [piece ...]
"""
import sys

import numpy as np
from shapely.geometry import box as rect

from camp_models import CREAM, INDIGO, MADDER, RAW, TIMBER
from ruinlib import UP, unit, vec
from wilds_hut import awning, hut, lantern_line, net, pontoon, skiff
from wilds_place import Place

DECK = 0.55


def main(folder, only):
    m = Place("pontons", 52)
    rng, g = m.rng, m.on_ground
    water = -1.6 - m.land.y0
    low = water + 0.42
    bed = m.ground
    with m.piece("tablier"):
        # The square on stilts, and the way that leaves from it.
        m.deck(rect(7.5, -6.0, 20.5, 5.5), DECK, along=90, worn=0.02)
        with m.on("wood"):
            for x in np.arange(8.2, 20.5, 2.9):
                for z in (-5.6, -1.8, 2.0, 5.1):
                    m.log(vec(x + rng.normal() * 0.05, bed(x, z) - 0.8, z), vec(x, DECK + (1.0 if z in (-5.6, 5.1) and rng.random() < 0.3 else -0.1), z), 0.11, TIMBER, RAW, 8, 0.01)
                m.bar(vec(x, DECK - 0.32, -6.0), vec(x, DECK - 0.32, 5.5), 0.16, 0.22, TIMBER, RAW, wear=rng.random())
        with m.fine():
            for q in ([vec(20.4, DECK, 1.4), vec(20.4, DECK, 5.4), vec(13.6, DECK, 5.4)], [vec(20.4, DECK, -1.4), vec(20.4, DECK, -5.9), vec(16.6, DECK, -5.9)], [vec(12.6, DECK, -5.9), vec(7.6, DECK, -5.9)]):
                m.rail(q, 1.0, 1.9)
        a = g(4.4, 0.3)
        m.flight(vec(a[0], a[1] + 0.02, 0.3), vec(7.6, DECK, 0.3), 2.6, rails=(False, False), step=0.17)
        pontoon(m, (20.4, 0.0), (37.0, 1.6), 2.0, DECK, bed, rail="right")
        pontoon(m, (37.0, -3.4), (37.0, 6.6), 2.3, DECK - 0.004, bed)
        m.flight(vec(41.9, low, 5.4), vec(38.1, DECK, 5.4), 1.3, rails=(True, False))
        pontoon(m, (41.6, 2.5), (41.6, 9.0), 1.7, low, bed)
        # Towards the net maker's house, over the reeds.
        pontoon(m, (14.6, -5.9), (15.4, -14.0), 1.5, DECK + 0.004, bed, rail="left")
        m.deck(rect(11.8, -21.0, 19.8, -13.6), DECK + 0.01, along=0, worn=0.02)
        with m.on("wood"):
            for x in (12.2, 14.6, 17.0, 19.4):
                for z in (-20.6, -17.3, -14.0):
                    m.log(vec(x, bed(x, z) - 0.8, z), vec(x, DECK - 0.1, z), 0.11, TIMBER, RAW, 8, 0.01)
        # Out on the lake.
        pontoon(m, (38.1, -2.6), (44.4, -5.4), 1.5, DECK + 0.003, bed, rail="left")
        m.deck(rect(43.6, -10.4, 51.4, -4.0), DECK + 0.012, along=90, worn=0.02)
        with m.on("wood"):
            for x in (44.0, 46.4, 48.8, 51.0):
                for z in (-10.0, -7.2, -4.4):
                    m.log(vec(x, bed(x, z) - 0.8, z), vec(x + rng.normal() * 0.04, DECK - 0.1, z), 0.12, TIMBER, RAW, 8, 0.01)
        with m.fine():
            m.rail([vec(45.6, DECK, -4.15), vec(51.25, DECK, -4.15), vec(51.25, DECK, -10.25), vec(43.75, DECK, -10.25), vec(43.75, DECK, -6.6)], 1.0, 1.9)
        with m.fine():
            m.rail([vec(16.4, DECK, -13.7), vec(19.7, DECK, -13.7), vec(19.7, DECK, -20.9), vec(11.9, DECK, -20.9), vec(11.9, DECK, -13.7), vec(14.2, DECK, -13.7)], 1.0, 1.9)
    with m.piece("maisons"):
        H = hut(m, vec(16.6, DECK, 2.9), 200, 4.3, 3.1, 2.25, windows=("front", "left"), door="right", rise=1.25)
        N = hut(m, vec(15.3, DECK + 0.01, -17.9), 0, 4.4, 3.4, 2.3, windows=("back", "right"), door="front", rise=1.35)
        P = hut(m, vec(47.4, DECK + 0.012, -8.2), 0, 4.0, 2.9, 2.25, windows=("back", "right"), door="front", rise=1.3)
        awning(m, [P(-2.0, 2.45, 1.5), P(2.0, 2.45, 1.5), P(2.1, 2.0, 3.3), P(-2.1, 2.0, 3.3)], CREAM, 0.16)
        with m.on("wood"):
            for s in (-1, 1):
                m.log(P(s * 2.05, 0, 3.25), P(s * 2.1, 2.05, 3.3), 0.05, TIMBER, RAW, 6, 0.02, solid=False)
        # Lean-to of the main house.
        awning(m, [H(-2.2, 2.55, 1.6), H(2.2, 2.55, 1.6), H(2.4, 2.05, 3.6), H(-2.4, 2.05, 3.6)], INDIGO, 0.2)
        with m.on("wood"):
            for s in (-1, 1):
                m.log(H(s * 2.35, 0, 3.55), H(s * 2.4, 2.1, 3.6), 0.05, TIMBER, RAW, 6, 0.02, solid=False)
    with m.piece("tour"):
        # Lookout over the lake: four leaning legs, a floor at nine metres, a sail for the sun.
        c, top = vec(33.0, 0, -7.0), 9.2
        pontoon(m, (31.2, 1.0), (32.3, -5.4), 1.3, DECK + 0.006, bed, rail="left")
        m.deck(rect(30.9, -9.2, 35.1, -5.0), DECK + 0.01, along=0)
        with m.on("wood"):
            legs = []
            for sx in (-1, 1):
                for sz in (-1, 1):
                    a, b = vec(c[0] + sx * 1.95, bed(c[0] + sx * 1.95, c[2] + sz * 1.95) - 0.8, c[2] + sz * 1.95), vec(c[0] + sx * 1.25, top + 1.0, c[2] + sz * 1.25)
                    m.log(a, b, 0.13, TIMBER, RAW, 8, 0.008)
                    legs.append((a, b))
            at = lambda k, y: legs[k][0] + (legs[k][1] - legs[k][0]) * (y - legs[k][0][1]) / (legs[k][1][1] - legs[k][0][1])
            for y0, y1 in ((0.8, 4.6), (4.6, 8.6)):
                for i, j in ((0, 1), (1, 3), (3, 2), (2, 0)):
                    if (i, j) == (1, 3):
                        continue
                    m.log(at(i, y0), at(j, y1), 0.055, TIMBER, RAW, 6, 0.01, solid=False)
                    m.log(at(j, y0), at(i, y1), 0.055, TIMBER, RAW, 6, 0.01, solid=False)
                    m.log(at(i, y1), at(j, y1), 0.07, TIMBER, RAW, 6, 0.01, solid=False)
        m.ladder(vec(c[0] + 1.98, DECK, c[2]), vec(c[0] + 1.50, top, c[2]), (1, 0, 0), 0.55)
        m.deck(rect(c[0] - 1.75, c[2] - 1.75, c[0] + 1.40, c[2] + 1.75), top, along=90, worn=0.0)
        with m.fine(130):
            m.rail([vec(c[0] + 1.35, top, c[2] + 0.55), vec(c[0] + 1.35, top, c[2] + 1.7), vec(c[0] - 1.7, top, c[2] + 1.7), vec(c[0] - 1.7, top, c[2] - 1.7), vec(c[0] + 1.35, top, c[2] - 1.7), vec(c[0] + 1.35, top, c[2] - 0.55)], 1.0, 1.5)
        with m.on("wood"):
            for sx, sz in ((-1.6, -1.6), (-1.6, 1.6), (1.25, 1.6), (1.25, -1.6)):
                m.log(vec(c[0] + sx, top, c[2] + sz), vec(c[0] + sx, top + (2.9 if sx < 0 else 2.35), c[2] + sz), 0.05, TIMBER, RAW, 6, 0.01, solid=False)
        awning(m, [vec(c[0] - 1.8, top + 2.9, c[2] - 1.8), vec(c[0] + 1.5, top + 2.35, c[2] - 1.8), vec(c[0] + 1.5, top + 2.35, c[2] + 1.8), vec(c[0] - 1.8, top + 2.9, c[2] + 1.8)], MADDER, 0.22)
    m.vista((c[0] - 0.2, top, c[2]), "Vigie des Pontons", vec(-80, 14, 20))
    m.vista((37.0, DECK, -2.6), "Bout des Pontons", vec(80, 0, -10))
    with m.piece("filets"):
        poles = [(9.2, -8.2), (13.2, -9.6), (22.6, 8.0), (27.4, 9.4), (24.6, -4.4), (28.8, -5.2)]
        tops = []
        with m.on("wood"):
            for x, z in poles:
                b = bed(x, z)
                m.log(vec(x, b - 0.8, z), vec(x + rng.normal() * 0.1, DECK + 3.0, z), 0.08, TIMBER, RAW, 7, 0.01)
                tops.append(vec(x, DECK + 2.8, z))
        for a, b in ((0, 1), (2, 3), (4, 5)):
            p, q = tops[a], tops[b]
            n = unit(np.cross(q - p, UP)) * 0.5
            net(m, [p, q, q - UP * 2.2 + n, p - UP * 2.4 + n], 0.35)
        with m.fine():
            net(m, [N(-2.3, 2.2, 1.85), N(-0.8, 2.3, 1.85), N(-0.8, 0.6, 2.5), N(-2.3, 0.5, 2.4)], 0.15, 0.22)
    with m.piece("barques"):
        skiff(m, vec(43.3, water - 0.06, 4.6), 12, roll=0.02)
        skiff(m, vec(40.4, water - 0.08, 0.5), 80, 3.6, 1.1, roll=-0.03)
        skiff(m, vec(53.0, water - 0.07, -6.4), 8, 4.0, 1.15, roll=0.02)
        skiff(m, vec(23.4, water - 0.30, -9.6), 150, 4.4, 1.3, roll=0.22, pitch=-0.10)
        x, z = 5.6, 9.5
        skiff(m, vec(x, m.ground(x, z) + 0.62, z), 60, 4.0, 1.2, roll=np.pi - 0.12)
        with m.on("wood"):
            for a, b in ((vec(42.5, low + 0.1, 5.6), vec(43.2, water + 0.45, 6.3)), (vec(38.2, DECK, -1.9), vec(39.0, water + 0.42, 0.2))):
                m.rope(a, b, 0.25, 0.014, 7)
    # ---- the bank: fire, tent, board
    f = g(-0.8, 1.6)
    m.fire(f + UP * 0.12, 0.95, 1.2, 0.42)
    m.thing("foyer", f, 0, 0.0)
    m.model("trepied", f, 40, solid=False)
    m.thing("marmite", f + UP * 0.70, 0)
    for n, x, z, d in (("rondin_a", -3.2, 0.5, 80), ("rondin_b", -0.2, 4.3, 5), ("rondin_c", 1.6, -0.6, 130)):
        m.model(n, g(x, z), d)
    m.model("tente", g(-7.6, -4.4), 65)
    m.thing("lit_camp", g(-8.4, -5.6, 0.03), 155, 0.8)
    m.lamp(g(-7.6, -4.4, 1.7), 0.9, 5.5)
    m.model("tableau", g(2.6, -5.0), -20)
    m.model("buches", g(-4.4, 6.4), 40)
    m.model("auvent", g(-10.6, 5.4), 110)
    m.thing("etabli", g(-10.6, 5.2), 110, 0.9)
    m.thing("tonneau", g(-9.0, 7.0), 0, 0.8)
    m.thing("panier", g(-9.8, 4.0), 20)
    m.thing("lit_camp", H(-1.1, 0.02, -0.7), 200 + 90, 0.8)
    m.thing("poele", H(1.5, 0.0, -0.9), 200, 0.8)
    m.thing("tablette", H(-1.2, 0.0, 0.9), 220, 0.8)
    m.thing("lanterne", H(-1.2, 0.53, 0.9), 0)
    m.lamp(H(0, 1.8, 0), 1.1, 6.5)
    m.thing("etabli", N(0.9, 0.0, -1.15), 0, 0.9)
    m.thing("tabouret", N(0.7, 0.0, -0.3), 0, 0.6)
    m.thing("etagere", N(-1.8, 0.0, -0.4), 90, 0.8)
    m.thing("panier", N(-1.5, 0.0, 1.1), 0)
    m.thing("lanterne", N(1.4, 0.80, -1.2), 0)
    m.lamp(N(0.4, 1.8, 0), 1.0, 6.5)
    m.relic(N(0.6, 0.80, -1.1), "Pelote de la ravaudeuse",
            "Trois mailles à l’endroit pour ceux qui sont partis vers le nord, une à l’envers pour ceux qui ont dit qu’ils reviendraient. J’ai manqué de fil avant de manquer de noms.", 10)
    m.relic((36.6, DECK + 0.01, 5.8), "Bouteille cirée",
            "« Si le courant te porte jusqu’ici, c’est qu’il n’y a plus d’écluse. Remonte le canal : au Refuge on garde toujours une assiette de trop. »", 120)
    m.thing("lit_camp", P(1.2, 0.02, -0.5), 90, 0.8)
    m.thing("tablette", P(-1.3, 0.0, -0.8), 10, 0.8)
    m.thing("lanterne", P(-1.3, 0.53, -0.8), 0)
    m.lamp(P(-1.0, 1.7, -0.5), 1.0, 6.0)
    m.thing("panier", (45.0, DECK + 0.02, -9.6), 0)
    m.thing("caisse_a", (11.0, DECK, 4.2), 15, 1.0)
    m.thing("caisse_b", (12.2, DECK, 4.5), 95, 1.0)
    m.thing("tonneau", (9.0, DECK, -4.8), 0, 0.8)
    m.thing("coffre", (10.6, DECK, -5.0), 180, 1.0)
    m.thing("seau", (36.0, DECK, 4.0), 40)
    m.thing("panier", (41.2, low, 7.8), 0)
    with m.piece("lignes"):
        lantern_line(m, vec(7.6, 3.4, -5.9), vec(20.4, 3.2, -1.3), 6, 0.6, 0.6, 5.5)
        lantern_line(m, vec(20.4, 3.2, 1.4), vec(37.0, 3.2, 6.4), 7, 0.8, 0.6, 5.5)
        lantern_line(m, vec(37.0, 3.2, 6.4), vec(45.5, 3.3, -4.1), 5, 0.8, 0.6, 5.5)
        with m.on("wood"):
            m.log(vec(45.5, DECK, -4.1), vec(45.5, 3.4, -4.1), 0.05, TIMBER, RAW, 6, 0.01, solid=False)
            for p in (vec(7.6, DECK, -5.9), vec(20.4, DECK, -1.4), vec(20.4, DECK, 1.4), vec(37.0, DECK, 6.4)):
                m.log(p, vec(p[0], 3.45, p[2]), 0.05, TIMBER, RAW, 6, 0.01, solid=False)
    m.anchor((c[0], top + 3.0, c[2]), (16.6, DECK + 4.0, 2.9), (15.3, DECK + 4.1, -17.9), (37.0, 3.3, 6.4), (7.6, 3.4, -5.9))
    m.climb(H(0, 1.3, -1.62), H.z * -1, 1.5, 1.5)
    m.spot("tent", g(-4.9, -3.0))
    m.spot("maps", g(2.0, -3.6))
    m.spot("fire", g(-1.8, 2.8))
    m.spot("spawn", g(-3.4, 4.6))
    m.spot("spawn_yaw", -1.2)
    m.clearing(-2, 0, 13, 0.9)
    m.footprint(7.0, -6.5, 14.0, 12.5)
    m.footprint(-10.6, -7.6, 6.0, 6.2)
    m.gather("herb", g(-14.0, -9.0), g(4.0, 13.0))
    m.gather("crystal", g(12.5, 9.5), g(9.0, -12.0))
    m.gather("copper", vec(41.8, low, 3.2))
    for x, z, s in ((3.5, -9.5, 0.9), (-13, 9.5, 1.1), (-14, -4, 1.0), (6.0, 12.5, 0.9), (0.5, -13, 1.1)):
        m.plant("bush", g(x, z), s=s)
    for k in range(30):
        x = rng.uniform(16, 44)
        z = rng.uniform(-14, 14)
        if abs(z) > 3.5:
            m.plant("drift", g(x, z), name="cattail" if k % 3 else "marram", r=2.6, n=16, lo=0.8, hi=1.35)
    for x, z in ((9, 9), (10, -10), (13, 11), (7, -14), (17, 9), (20, -12), (22, 12), (10, -24), (24, -20)):
        m.plant("drift", g(x, z), name="cattail", r=3.0, n=14, lo=0.8, hi=1.3)
    m.save(folder, only=only or None)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
