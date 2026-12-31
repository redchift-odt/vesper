"""Les Cabanes: the hunters' outpost, floors hung in the great trunks and tied by rope bridges, a fire below.

    python wilds_cabanes.py <raw folder> [piece ...]
"""
import sys

import numpy as np

from camp_models import BARK, OCHRE, RAW, TIMBER
from ruinlib import UP, unit, vec
from wilds_hut import awning, hut, lantern_line
from wilds_place import Place, ring


def main(folder, only):
    m = Place("cabanes", 41)
    rng = m.rng
    # ---- the trunks that carry the hamlet
    A, ra = m.giant(-9.5, -7.5, 0, 20)
    B, rb = m.giant(8.5, -9.5, 2, 140)
    C, rc = m.giant(12.0, 8.0, 0, 250, ivy=7.6)
    D, rd = m.giant(-8.0, 11.0, 1, 80, 1.1)
    m.giant(1.0, -25.0, 1, 200, 1.05)
    m.giant(27.0, -3.0, 2, 30, 0.95)
    m.giant(-25.0, 3.0, 0, 310)
    m.giant(24.0, 20.0, 1, 90, 1.15)
    yA, yB, yC, yD = 8.2, 11.6, 15.4, 5.6
    top = lambda p, y: vec(p[0], y, p[2])
    toward = lambda p, q: float(np.degrees(np.arctan2(q[2] - p[2], q[0] - p[0])))
    edge = lambda p, d, r, y: vec(p[0] + np.cos(np.radians(d)) * r, y, p[2] + np.sin(np.radians(d)) * r)
    RA, RB, RC, RD = 4.6, 4.0, 3.6, 3.9

    # ---- D: the first floor, reached by the winding stair
    with m.piece("d"):
        arrive = 200.0
        m.perch(D, rd, yD, RD, 30, open_at=(arrive, toward(D, A)))
        y0 = m.ground(D[0], D[2]) + 0.05
        m.helix(lambda y: (D[0], D[2]), lambda d, y: rd * (1.0 + 0.8 * np.exp(-max(y - y0, 0) / 1.7)), y0, yD - 0.02, arrive - 345, 325, width=1.35, rise=0.17, brace=1.0)
    with m.piece("a"):
        m.perch(A, ra, yA, RA, 60, open_at=(toward(A, D), toward(A, B)))
        o = edge(A, 205, 2.95, yA)
        H = hut(m, o, 90 - 205, 3.2, 2.5, 2.1, windows=("front", "right"), door="left", rise=1.0)
    with m.piece("b"):
        m.perch(B, rb, yB, RB, 100, open_at=(toward(B, A), toward(B, C), 285))
    with m.piece("c"):
        m.perch(C, rc, yC, RC, 10, open_at=(toward(C, B),))
        # A half roof of bark against the trunk.
        q = [edge(C, 60, rc * 0.9, yC + 3.0), edge(C, 130, rc * 0.9, yC + 3.0), edge(C, 120, RC + 0.3, yC + 2.2), edge(C, 70, RC + 0.3, yC + 2.2)]
        with m.on("wood"):
            for k in range(9):
                t = (k + 0.5) / 9
                a, b = q[0] + (q[1] - q[0]) * t, q[3] + (q[2] - q[3]) * t
                m.bar(a, b, 0.44, 0.03, BARK, RAW, up=UP, wear=rng.random())
            for p in (q[2], q[3]):
                m.log(vec(p[0], yC - 0.1, p[2]), p + UP * 0.05, 0.06, TIMBER, RAW, 6, 0.02)
    # ---- bridges, from floor to floor
    with m.piece("ponts"):
        for p, rp, y, q, rq, h, w, s in ((D, RD, yD, A, RA, yA, 1.3, 0.35), (A, RA, yA, B, RB, yB, 1.3, 0.7), (B, RB, yB, C, RC, yC, 1.2, 0.45)):
            d = toward(p, q)
            a, b = edge(p, d, rp - 0.1, y), edge(q, d + 180, rq - 0.1, h)
            m.bridge(a, b, w, sag=s, missing=(9,))
    # ---- the nest, high in B: pegs in the bark
    yN = 25.0
    with m.piece("nid"):
        face = 285.0
        m.ladder(edge(B, face, rb * 1.0 + 0.10, yB), edge(B, face, rb * 0.86 + 0.10, yN - 0.1), unit(edge(B, face, 1, 0) - vec(B[0], 0, B[2])), 0.5)
        # Floor open above the ladder.
        x, z = B[0], B[2]
        hole = ring(*edge(B, face, rb * 0.86 + 0.6, 0)[[0, 2]], 0.62, 8)
        m.deck(ring(x, z, 3.0, 12, 0.05, rng).difference(ring(x, z, rb * 0.8, 10)).difference(hole), yN, along=20)
        with m.on("wood"):
            for d in np.arange(0, 360, 60) + 10:
                m.log(edge(B, d, 2.6, yN - 0.18), edge(B, d, rb * 0.8, yN - 2.2), 0.09, TIMBER, RAW, 7, 0.02, solid=False)
        with m.fine(120):
            m.rail([edge(B, d, 2.88, yN) for d in np.arange(0, 361, 24)], 1.05, 1.5)
    m.vista(edge(B, 200, 2.2, yN), "Nid des Cabanes", vec(-100, 45, -40))
    m.vista(edge(C, 30, 2.6, yC), "Plancher du Levant", vec(60, 5, 40))
    # ---- below: the fire and the camp
    g = m.on_ground
    f = g(0.6, 0.4)
    m.fire(f + UP * 0.12, 1.0, 1.25, 0.42)
    m.thing("foyer", f, 12, 0.0)
    m.model("trepied", f, 12, solid=False)
    m.thing("marmite", f + UP * 0.70, 30)
    for n, x, z, d in (("rondin_a", 3.1, -0.8, -64), ("rondin_b", -1.7, 1.9, 62), ("rondin_c", 0.4, -2.3, -10)):
        m.model(n, g(x, z), d)
    m.model("tapis_a", g(-2.6, -0.8, 0.01), 40, solid=False, reach=70)
    m.model("tente", g(-3.6, -13.5), 25)
    m.thing("lit_camp", g(-4.9, -14.6, 0.03), 115, 0.8)
    m.thing("lanterne", g(-2.6, -14.6, 0.03), 0)
    m.lamp(g(-3.6, -13.4, 1.7), 0.9, 5.5)
    m.model("buches", g(5.6, 3.6), -30)
    m.thing("souche", g(4.6, 5.4), 40, 0.6)
    m.model("tableau", g(4.9, -4.2), -60)
    m.model("linge", g(-13.5, 2.0), 75)
    with m.piece("cuisine"):
        c = [g(x, z, 0) for x, z in ((6.2, -0.2), (9.6, 1.4), (8.2, 4.4), (4.8, 2.8))]
        tops = [p + UP * h for p, h in zip(c, (2.7, 2.7, 2.1, 2.1))]
        with m.on("wood"):
            for p, q in zip(c, tops):
                m.log(p - UP * 0.3, q + UP * 0.12, 0.06, TIMBER, RAW, 7, 0.02)
        awning(m, tops, OCHRE)
        with m.on("wood"):
            for p, q in zip(tops, c):
                out = unit(vec(q[0] - 7.2, 0, q[2] - 2.1))
                m.rope(p, q + out * 1.5, 0.02, 0.012, 3)
        # Hides stretched on frames of poles.
        for x, z, d in ((-14.8, -2.6, 70), (-15.4, 0.0, 95)):
            o = g(x, z)
            a = np.radians(d)
            u, n = vec(np.cos(a), 0, -np.sin(a)), vec(np.sin(a), 0, np.cos(a))
            with m.on("wood"):
                for s in (-1, 1):
                    m.log(o + u * s * 0.8 - UP * 0.3, o + u * s * 0.7 + UP * 2.1 - n * 0.3, 0.045, TIMBER, RAW, 6, 0.02)
                for h in (0.45, 1.95):
                    m.log(o - u * 0.95 + UP * h - n * 0.15 * h, o + u * 0.95 + UP * h - n * 0.15 * h, 0.035, TIMBER, RAW, 6, 0.02, solid=False)
            s, t = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(0, 1, 9), indexing="ij")
            wid = 0.60 * (0.72 + 0.28 * np.abs(np.cos(t * np.pi)) ** 0.7)
            P = o + (s * wid)[..., None] * u + (0.55 + 1.32 * t)[..., None] * UP - (0.15 * (0.55 + 1.32 * t) - 0.05 * np.sin(t * 3) * (1 - s * s))[..., None] * n
            m.sheet(P, 2, 6, 0.05 * np.ones_like(s))
    m.thing("etabli", g(7.4, 1.4), -25, 0.9)
    m.thing("panier", g(6.0, 1.9), 30)
    m.thing("tonneau", g(9.4, 2.9), 10, 0.8)
    m.thing("tonneau_b", g(8.9, 3.6), 60, 0.8)
    m.thing("seau", g(2.6, 2.2), 70)
    m.thing("bol", g(7.1, 1.3, 0.79), 0)
    m.thing("caisse_a", g(-6.6, -11.3), 30, 1.0)
    m.thing("caisse_b", g(-7.5, -11.9), 10, 1.0)
    m.thing("coffre", g(-1.3, -11.6), 200, 1.0)
    # Up there: what one keeps dry.
    o = edge(A, 205, 2.95, yA)
    m.thing("lit_camp", o + unit(vec(np.cos(np.radians(295)), 0, np.sin(np.radians(295)))) * -0.7, 205 - 90, 0.8)
    m.thing("tablette", edge(A, 222, 3.5, yA), 30, 0.8)
    m.thing("lanterne", edge(A, 222, 3.5, yA + 0.53), 0)
    m.lamp(edge(A, 215, 3.0, yA + 1.7), 1.1, 6.0)
    m.thing("chaise", edge(D, 60, 2.7, yD), 120)
    m.model("tapis_b", edge(D, 95, 2.6, yD + 0.01), 60, solid=False, reach=70)
    m.thing("panier", edge(D, 130, 2.6, yD), 0)
    m.thing("tonneau", edge(B, 60, 2.9, yB), 0, 0.8)
    m.thing("caisse_a", edge(B, 100, 2.8, yB), 20, 1.0)
    m.thing("chaise", edge(C, 95, 2.4, yC), 200)
    m.thing("tablette", edge(C, 75, 2.6, yC), 10, 0.8)
    m.relic(edge(C, 75, 2.6, yC + 0.535), "Lettre au prochain veilleur",
            "Le bois sec est sous la bâche. La troisième planche du pont chante quand il va pleuvoir. Si tu entends l’Arbre-mère craquer la nuit, ne descends pas : elle s’étire, c’est tout. Laisse la lanterne allumée pour celui d’après.", 20)
    m.relic(edge(A, 238, 2.6, yA + 0.01), "Entailles sur le chambranle",
            "Quatre noms, quatre tailles, trois hivers. Le plus petit a dépassé les autres. Au-dessus, une entaille bien plus haute : « le Broussard, vu à l’affût ».", 60)
    for p, y in ((A, yA), (B, yB), (C, yC), (D, yD)):
        for d in (40, 160, 280):
            q = edge(p, d, 3.3, y + 1.75)
            if rng.random() < 0.55:
                m.thing("lanterne_bois", q - UP * 0.2, d)
                m.lamp(q - UP * 0.1, 0.7, 6.0)
    with m.piece("lignes"):
        for p, y, q, h, k in ((D, 4.6, C, 5.2, 7), (A, 6.0, B, 6.4, 6), (B, 5.6, C, 5.0, 5)):
            u = unit(vec(q[0] - p[0], 0, q[2] - p[2]))
            lantern_line(m, vec(p[0], y, p[2]) + u * 1.6, vec(q[0], h, q[2]) - u * 1.6, k, sag=0.9, energy=0.6, reach=5.5)
    m.anchor(edge(A, 100, RA, yA + 1.1), edge(B, 40, RB, yB + 1.1), edge(C, 300, RC, yC + 1.1), edge(D, 330, RD, yD + 1.1), edge(B, 100, 2.9, yN + 1.0), vec(27, 16, -3), vec(-25, 15, 3), vec(1, 14, -25))
    m.gather("herb", g(-13.0, 8.5), g(15.5, -15.0), g(2.0, 17.0))
    m.gather("mushroom", g(-27.5, 5.5), g(3.5, -27.5), g(26.5, 23.0))
    m.gather("honey", edge(C, 210, rc + 0.45, m.ground(C[0], C[2]) + 1.8))
    m.spot("tent", g(-2.4, -10.4))
    m.spot("maps", g(3.6, -3.4))
    m.spot("fire", g(2.0, 1.6))
    m.spot("spawn", g(-0.6, 5.4))
    m.spot("spawn_yaw", 0.0)
    m.clearing(0, 0, 25, 0.42)
    m.clearing(1, 0, 10, 0.5)
    m.clearing(-22, 22, 13, 0.4)
    for x, z in ((A[0], A[2]), (B[0], B[2]), (C[0], C[2]), (D[0], D[2])):
        m.footprint(x - 1.8, z - 1.8, 3.6, 3.6)
    m.footprint(-6.5, -16.4, 5.8, 5.8)
    for x, z, s in ((-12, -11, 1.0), (12, -12.5, 1.1), (15.4, 10, 1.0), (-11, 14, 0.9), (-22, 6, 1.2), (24, -6, 1.1), (4, -21, 1.0)):
        m.plant("bush", g(x, z), s=s)
    for k in range(16):
        a = rng.uniform(0, 6.283)
        r = rng.uniform(13, 22)
        m.plant("drift", g(np.cos(a) * r, np.sin(a) * r), name="fern", r=2.4, n=8, lo=0.8, hi=1.4)
    for p, r, y in ((A, RA, yA), (B, RB, yB), (C, RC, yC), (D, RD, yD), (B, 3.0, yN)):
        for d in np.arange(0, 360, 60) + rng.uniform(0, 60):
            q = edge(p, d, r, y - 0.05)
            m.plant("curtain", q, n=unit(q - vec(p[0], q[1], p[2])), w=1.5, l=float(rng.uniform(1.2, 3.4)))
    m.save(folder, only=only or None)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
