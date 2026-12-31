"""The ten houses of Le Refuge.   python village_houses.py models <raw folder> [name ...]

Each has its own silhouette, roof pattern and trade; all share the same face: a gable with two round
windows, raised brows and a hoist beam, which reads like an owl. Four are entered (cartes, bibliotheque,
veillee, forge). Local axes: see village_kit.py. Floors stand at 0.08, one low step above the quay.
"""
import math
import sys

import numpy as np
import shapely

import village_kit as V
from ruinlib import UP, rot, unit, vec
from village_kit import TAU, Town, main, opening
from village_rooms import (bed, bench, boards, books, canopy, ceiling, counter, cushion, dried_herbs, eyes, fit, frame_storey, gable_face, gable_top,
                           hearth, hole, jars, panelling, picture, rug, shell, shelves, shopfront, step_stone, table, win)

FLOOR = 0.08
X, Z = vec(1, 0, 0), vec(0, 0, 1)


def front(m, w, d, z0=0.0):
    return m.sides(w, d, z0)[0][:2]


def ball_lamp(m, p, drop=0.6, power=1.6):
    """Lantern hung from a ceiling, always lit."""
    p = np.asarray(p, float)
    m.tube([p, p - UP * drop], 0.008, V.IRON, sides=4)
    m.part("lanterne@dedans", p - UP * drop, 0.0, s=1.15)
    m.lamp(p - UP * (drop + 0.35), power, True)


def lining(m, w, d, y, rise, z1, along="z"):
    """Boards under the slopes of a room open to the roof."""
    half = (w if along == "z" else d) / 2
    k = math.hypot(half, rise)
    with m.into("wood"):
        for s in (-1, 1):
            u = unit(vec(-s * half, rise, 0))
            m.wall(shapely.box(0, 0, k, d), vec(s * half, y - 0.16, z1 if s > 0 else z1 - d), u, vec(0, 0, -1) if s > 0 else vec(0, 0, 1), 0.02, (V.PLANK, V.UMBER), solid=False, rim=False)


# ================================================================ west bank

def cartes(out):
    """La maison des cartes: blue limewash, round corner turret, brass armillary sphere, balcony of the lost city."""
    m = Town(101)
    w, d, G = 9.4, 8.6, 3.15
    see = dict(see=True)
    shell(m, w, d, G, {0: [hole(4.9, FLOOR, 1.55, 2.55, 1, "door", tint=V.PETROL, ajar=1.5), win(7.9, 0.75, "arche_a", V.PETROL, **see), win(1.95, 0.75, "arche_a", V.PETROL, **see)],
                      1: [win(2.4, 1.0, "fen_b", V.PETROL, V.NIGHT, "b", **see), win(5.9, 1.0, "fen_b", V.PETROL, V.NIGHT, "a", **see)],
                      3: [win(3.0, 1.0, "fen_a", V.PETROL, **see), win(6.1, 1.0, "fen_a", V.PETROL, **see)]}, inner=(V.LIME, V.CREAM))
    step_stone(m, 0.2, 0.26, 2.1)
    m.joists((-w / 2, 0, 0.5), X, w, 3.18, 0.5)
    y0, y1, rise = 3.32, 5.9, 5.4
    frame_storey(m, w, d + 0.5, y0, y1, {0: [win(2.75, 0.85, "fen_a", V.PETROL, V.NIGHT), hole(4.9, 0.12, 1.05, 2.12, 0, "door", tint=V.PETROL, glazed=True), win(7.2, 0.85, "fen_a", V.PETROL, V.NIGHT), *eyes(w, y0, y1)],
                                         1: [win(2.2, 0.85, "fen_b", V.PETROL, V.NIGHT, "a"), win(6.4, 0.85, "fen_b", V.PETROL, V.NIGHT, "a")], 2: [win(2.2, 0.85, "fen_a", V.PETROL, V.NIGHT, "c"), win(4.7, 0.85, "fen_b", V.PETROL), win(7.2, 0.85, "fen_a", V.PETROL, V.NIGHT, "c"), *eyes(w, y0, y1)], 3: [win(4.5, 0.85, "fen_b", V.PETROL, V.NIGHT)]},
                 (V.LIME, V.ASHBLUE), V.UMBER, "arc", z0=0.5, tops={0: gable_top(w, y1, rise), 2: gable_top(w, y1, rise)})
    gable_face(m, w, y1, rise, 0.5, tint=V.PETROL)
    with m.at((0, 0, -d), math.pi):
        gable_face(m, w, y1, rise, 0, tint=V.PETROL, hoist=False)
    m.gable_roof(w, d + 0.5, y1, rise, 0.5, "z", tint=(V.NIGHT, V.AZURE, V.VERDIGRIS), pattern="losange")
    m.balcony(-1.6, 3.4, 3.42, 0.5, 1.15, "fer")
    m.part("jardiniere_c", (1.9, 3.95, 1.62), 0, V.PETROL)
    m.part("jardiniere_c", (-0.75, 3.95, 1.62), 0, V.PETROL)
    # Corner turret, corbelled out of the wall.
    c = vec(-w / 2 + 0.1, 0, 0.35)
    m.turned(c, [(0.10, 1.55), (0.42, 1.85), (0.50, 2.05), (0.95, 2.55), (1.02, 2.72), (1.40, 3.12), (1.46, 3.34), (1.38, 3.36)], 0, V.STONE, 24)
    m.lathe(c, [(1.34, 3.36), (1.34, 7.35)], V.LIME, V.CREAM, 24, solid=True)
    for y in (3.42, 5.35, 7.28):
        m.turned(c, [(1.33, y - 0.09), (1.42, y - 0.09), (1.42, y + 0.09), (1.33, y + 0.09)], V.UMBER, V.OAK, 24)
    for k in range(8):
        a = k * TAU / 8 + TAU / 16
        q = c + vec(math.sin(a), 0, math.cos(a)) * 1.36
        m.beam(q + UP * 3.4, q + UP * 7.3, 0.13, 0.08, V.UMBER, up=vec(math.sin(a), 0, math.cos(a)))
    for a in (-2.36, -1.57, -0.785, 0.0, 0.785):
        n = vec(math.sin(a), 0, math.cos(a))
        for y in (3.95, 5.55):
            m.part("arche_b", c + n * 1.37 + UP * y, a, V.PETROL, 0.86)
    m.cone(c, [(1.86, 7.10), (1.62, 7.42), (1.10, 8.55), (0.52, 10.3), (0.0, 12.0)], (V.NIGHT, V.AZURE), pattern="spirale")
    # Armillary sphere above the turret.
    s = c + UP * 12.75
    m.turned(c + UP * 11.9, [(0.10, 0), (0.05, 0.10), (0.04, 0.30), (0.08, 0.36), (0.02, 0.42)], V.BRASS, V.METAL, 10)
    t = np.linspace(0, TAU, 25)
    for n, r in ((vec(0, 1, 0), 0.44), (vec(1, 0.2, 0), 0.46), (vec(0.2, 0.3, 1), 0.46), (unit(vec(0.5, 1, 0.25)), 0.38)):
        n = unit(n)
        x = unit(np.cross(n, vec(0.31, 0.2, 0.9)))
        y = np.cross(n, x)
        m.tube(s + (np.cos(t)[:, None] * x + np.sin(t)[:, None] * y) * r, 0.017, V.BRASS, sides=5)
    m.turned(s - UP * 0.10, [(0.001, 0), (0.08, 0.04), (0.10, 0.10), (0.08, 0.16), (0.001, 0.2)], V.COPPER, V.METAL, 10)
    m.tube([s - UP * 0.45, s + UP * 0.75], 0.012, V.BRASS, sides=4)
    m.note("anchors", p=c + UP * 12.0)
    m.chimney((2.6, 8.4, -6.6), 3.6)
    m.sign((w / 2 - 0.35, 3.05, 0.02), 0)
    m.lantern((-0.95, 2.6, 0.04), 0, 0.5)
    m.lantern((1.35, 2.6, 0.04), 0, 0.5)
    # ---------------- inside: everything the hunters know of the valley
    ix, iz = w / 2 - 0.42, -d + 0.42
    boards(m, -ix, ix, iz, -0.42, FLOOR)
    ceiling(m, -ix, ix, iz, -0.42, 3.10)
    with m.at((0, 0, iz)):
        panelling(m, -ix, ix, 0, 1.0, V.PETROL)
        picture(m, (-0.6, 2.02, 0.02), 1.85, 1.85, Z, (0, 0, 4, 4), V.HONEY)
        with m.at((2.75, 0, 0)):
            shelves(m, 2.3, 2.45, 6, things=0.12)
        # Pigeonholes full of rolled maps.
        with m.at((-3.15, 0, 0)), m.into("wood"):
            for i in range(6):
                m.cube((-0.75 + i * 0.30, 1.05, 0.17), (0.03, 2.1, 0.34), V.OAK, V.UMBER, bevel=0.004, grain=1)
            for j in range(8):
                m.cube((0, 0.02 + j * 0.295, 0.17), (1.55, 0.03, 0.34), V.OAK, V.UMBER, bevel=0.004, grain=0)
            for i in range(5):
                for j in range(7):
                    for k in range(int(m.rng.integers(1, 4))):
                        q = vec(-0.60 + i * 0.30 + (k - 1) * 0.075, 0.09 + j * 0.295 + 0.07 * (k == 1), 0.03)
                        m.lathe(q, [(0.001, 0.0), (0.033, 0.0), (0.033, 0.36 + m.rng.uniform(0, 0.05)), (0.001, 0.36)], V.PAPER, V.CREAM if k else V.IVORY, 7, axis=Z)
            m.collide_box(vec(0, 1.05, 0.17), X, UP, Z, vec(0.78, 1.05, 0.17))
    # The great table: a relief of the valley under the lamp.
    table(m, 2.7, 1.9, 0.86, V.UMBER, (-0.1, FLOOR, -4.3))
    with m.into("wood"):
        m.cube((-0.1, FLOOR + 0.885, -4.3), (1.86, 0.05, 1.70), V.OAK, V.HONEY, bevel=0.012, grain=0)
        n = 25
        u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n), indexing="ij")
        hill = 0.10 * np.clip(np.sin(u * 9 + 1) * np.sin(v * 7) + 0.5 * np.sin(u * 21) * np.sin(v * 17 + 2), 0, 2) * np.minimum(1, 8 * np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)))
        P = np.stack([-0.95 + u * 1.7, FLOOR + 0.913 + hill, -5.1 + v * 1.6], -1)
        m.sheet(P[::-1], V.PAPER, V.RAW, 0.0, np.stack([0.01 + u[::-1] * 0.48, -(0.01 + v[::-1] * 0.48)], -1), surf="wood")
        for x, z, t in ((-0.5, -4.6, V.MADDER), (0.2, -4.1, V.MADDER), (0.45, -4.75, V.BRASS), (-0.2, -3.8, V.BRASS)):
            m.turned((x, FLOOR + 0.94, z), [(0.003, 0), (0.003, 0.13), (0.018, 0.14), (0.022, 0.16), (0.001, 0.18)], t, V.METAL, 6)
    for name, x, z, a, s in (("compas", 1.05, -4.0, 0.4, 1), ("loupe", 1.0, -4.6, 1.0, 1), ("lampe_huile", -1.2, -4.95, 0, 1), ("gobelets", 1.0, -5.0, 0.3, 0.8)):
        m.prop(name, (x, FLOOR + 0.86, z), a, s, inside=True)
    for x, z, a in ((-0.8, -2.95, 0.2), (0.7, -2.9, -0.3), (1.75, -4.5, 1.4)):
        m.prop("tabouret_haut", (x, FLOOR, z), a, 1.15, 0.8, inside=True)
    rug(m, (-0.1, FLOOR, -4.2), 3.7, 3.1, 0.03)
    # Celestial and terrestrial globes, ship, desk, stove.
    for x, z, r, uv in ((-3.3, -1.35, 0.34, 0.0), (3.35, -6.9, 0.27, 0.0)):
        with m.into("wood"):
            m.turned((x, FLOOR, z), [(0.26, 0), (0.28, 0.04), (0.07, 0.10), (0.05, 0.45), (0.10, 0.52), (0.04, 0.60)], V.UMBER, V.OAK, 14)
            q = np.linspace(0, math.pi, 13)
            m.lathe((x, FLOOR + 0.62, z), [(max(0.001, r * math.sin(a)), r * (1 - math.cos(a))) for a in q], V.PAPER, V.RAW, 20, axis=unit(vec(0.35, 1, 0.1)))
            g = m.parts["wood"][-1]
            g["uv"] = np.stack([0.02 + np.tile(np.linspace(0, 1, 21), 13) * 0.46, 0.04 + np.repeat(np.linspace(0, 1, 13), 21) * 0.42 - 0.5], 1)
            t = np.linspace(-1.75, 1.75, 17)
            m.tube(np.stack([x + np.cos(t) * (r + 0.03), FLOOR + 0.62 + r + np.sin(t) * (r + 0.03), z + 0 * t], 1), 0.012, V.BRASS, sides=5)
        m.collide_box(vec(x, 0.5, z), X, UP, Z, vec(0.26, 0.5, 0.26))
    with m.at((ix, 0, -5.9), -math.pi / 2):
        m.prop("bureau", (0, FLOOR, 0.38), 0, 1, 0.95, inside=True)
        m.prop("navire", (0.0, FLOOR, 0.36), 1.57, 1, on="bureau", inside=True)
        picture(m, (0, 2.2, 0.02), 0.62, 0.62, Z, (0, 4, 2, 2))
    m.prop("poele_faience", (-3.45, FLOOR, -4.9), math.pi / 2, 0.92, 0.9, inside=True)
    m.prop("chaise_paille", (-2.7, FLOOR, -2.9), 2.6, 1, 0.7, inside=True)
    picture(m, (-ix + 0.02, 1.9, -6.6), 0.7, 0.7, X, (2, 4, 2, 2))
    m.cube((0.15, FLOOR + 0.15, -5.62), (1.2, 0.30, 0.66), V.OAK, V.UMBER, bevel=0.02, grain=0, solid=True, surf="wood")       # step of the map maker
    ball_lamp(m, (-0.1, 3.1, -4.3), 0.55, 2.2)
    ball_lamp(m, (2.6, 3.1, -1.9), 0.45, 1.1)
    m.note("marks", kind="maps", p=vec(-0.1, FLOOR, -2.35), yaw=math.pi)
    m.finish(out, "cartes")


def simples(out):
    """Le jardin des simples: Mira's shop, low and wide under a green roof, half hidden by a wisteria pergola."""
    m = Town(102)
    w, d, G = 8.6, 7.2, 2.95
    shell(m, w, d, G, {0: [hole(2.75, 0.78, 3.0, 1.85, 0.25), hole(6.6, FLOOR, 1.15, 2.2, 0.5, "door", tint=V.FIR, glazed=True)],
                      1: [win(2.2, 0.95, "fen_a", V.FIR, V.FIR, "b"), win(5.0, 0.95, "fen_a", V.FIR, V.FIR, "c")], 3: [win(2.2, 0.95, "fen_b", V.FIR, V.FIR, "a")],
                      2: [win(2.0, 0.95, "fen_b", V.FIR, V.FIR, "a"), hole(4.6, FLOOR, 1.05, 2.15, 0.5, "door", tint=V.FIR, glazed=True), win(6.9, 0.95, "fen_a", V.FIR, V.FIR, "c")]}, stone=(V.RUBBLE, V.RAW))
    O, U = front(m, w, d)

    def goods(m, w, h, deep):
        for k, y in enumerate((0.0, h * 0.42 + 0.02, h * 0.72 + 0.02)):
            jars(m, -w / 2 + 0.05, w / 2 - 0.05, y, -deep + 0.16, 0.30)
        m.prop("chimie", (-0.55, 0.0, -0.42), 0.1, 0.9, inside=True)
        m.prop("microscope", (0.75, 0.0, -0.40), -0.6, 1, inside=True)
    shopfront(m, O, U, 2.75, 0.78, 3.0, 1.85, V.FIR, goods=goods, wall=V.CELADON)
    m.stone((2.75 - w / 2, 0.71, 0.12), (3.5, 0.13, 0.62), 0, solid=True)
    step_stone(m, 6.6 - w / 2, 0.24, 1.5)
    m.joists((-w / 2, 0, 0.35), X, w, 2.96, 0.35, corbel=False)
    y0, y1, rise = 3.08, 5.15, 4.3
    frame_storey(m, w, d + 0.35, y0, y1, {0: [win(1.6, 0.55, "fen_a", V.FIR, V.CREAM, "c", V.FIR), win(4.3, 0.55, "fen_b", V.FIR, V.CREAM, "a", V.FIR), win(7.0, 0.55, "fen_a", V.FIR, V.CREAM, "c", V.FIR)],
                                          2: [win(1.9, 0.55, "fen_a", V.FIR, V.CREAM, "c", V.FIR), win(4.3, 0.55, "fen_a", V.FIR, V.CREAM), win(6.7, 0.55, "fen_a", V.FIR, V.CREAM, "c", V.FIR)],
                                          1: eyes(d + 0.35, y0, y1, 0.95, 0.95), 3: eyes(d + 0.35, y0, y1, 0.95, 0.95)},
                 (V.LIME, V.CELADON), V.UMBER, "cross", z0=0.35, tops={1: gable_top(d + 0.35, y1, rise), 3: gable_top(d + 0.35, y1, rise)})
    for s in (-1, 1):
        with m.at((s * w / 2, 0, 0.35 - (d + 0.35) / 2), s * math.pi / 2):
            gable_face(m, d + 0.35, y1, rise, 0, tint=V.FIR, spread=0.95, up=0.95, hoist=False)
    m.gable_roof(w, d + 0.35, y1, rise, 0.35, "x", tint=(V.FIR, V.LEAFY, V.PETROL), pattern="ecailles")
    for x in (-2.1, 2.1):
        m.dormer((x, y1 + 0.85, 0.35 + 0.05), 1.45, 1.15, 2.4, 0.8, (V.LIME, V.CELADON), tint=(V.FIR, V.CELADON), frame=V.CREAM)
    m.chimney((-3.1, 6.6, -4.4), 3.3)
    # Pergola over the quay, heavy with wisteria; dried herbs below.
    for x in (-w / 2 + 0.2, -0.05, w / 2 - 0.2):
        m.beam((x, -0.1, 2.35), (x, 2.75, 2.35), 0.15, 0.15, V.SILVER, solid=True)
        m.beam((x, 2.80, 0.0), (x, 2.80, 2.75), 0.13, 0.16, V.SILVER)
        for s in (-1, 1):
            m.beam((x + s * 0.02, 2.1, 2.35), (x + s * 0.62, 2.72, 2.35), 0.09, 0.09, V.SILVER)
        m.stone((x, 0.05, 2.35), (0.34, 0.22, 0.34))
    for z in (0.55, 1.15, 1.75, 2.35):
        m.beam((-w / 2 - 0.25, 2.93, z), (w / 2 + 0.25, 2.93, z), 0.10, 0.12, V.SILVER)
    for i in range(8):
        m.part("glycine", (-w / 2 + 0.5 + i * 1.08, 2.92 + 0.05 * (i % 2), 2.15 + 0.12 * (i % 3)), 0.15 * (i % 3 - 1), 0, 1.1)
    for i in range(5):
        m.part("glycine", (-w / 2 + 0.9 + i * 1.7, 2.98, 1.0 + 0.2 * (i % 2)), 0.3 * (i % 3 - 1), 0, 1.0)
    dried_herbs(m, -w / 2 + 0.3, -0.2, 2.62, 1.0, 8)
    m.part("rosier", (w / 2 - 0.45, 0, 0.03), 0, 0, 1.25)
    m.sign((3.4, 2.75, 0.02), 1, 0, 0.9, 1.15)
    m.lantern((1.25, 2.35, 0.04), 0, 0.45)
    m.lamp((-1.4, 2.2, 1.4), 0.8)
    m.part("lanterne", (-1.4, 2.72, 1.4))
    for x, z, k, s in ((-3.9, 0.55, "pot_b", 1), (0.35, 0.55, "pot_a", 1), (0.95, 0.50, "pot_b", 1.1), (3.95, 2.0, "pot_c", 1)):
        m.part(k, (x, 0, z), x, 0, s)
    m.prop("arrosoir", (-0.2, 0, 1.2), 0.8)
    m.prop("corbeille", (-3.2, 0.78, 0.18), 0.2, 0.9)
    m.note("marks", kind="herbs", p=vec(-1.55, 0, 1.55), yaw=math.pi)
    m.finish(out, "simples")


def bibliotheque(out):
    """La bibliothèque: ashlar brought from the dead city, its church's rose window, two floors of books."""
    m = Town(103)
    w, d, H, rise = 11.2, 10.4, 6.5, 6.4
    inner = (V.LIME, V.IVORY)
    top = [(w, H), (w / 2, H + rise - 0.15), (0, H)]
    rose = dict(x=w / 2, y=5.05, w=3.3, h=3.3, arch=1, k=None, round=True, stone=False)
    lancet = lambda x, y: hole(x, y, 0.85, 2.35, 1.0, "vitrail")
    shell(m, w, d, H, {0: [hole(w / 2, FLOOR, 2.0, 3.3, 1.0), rose, win(2.1, 0.95, "arche_a", V.MADDER, see=True), win(w - 2.1, 0.95, "arche_a", V.MADDER, see=True), lancet(2.1, 3.75), lancet(w - 2.1, 3.75)],
                      1: [lancet(2.6, 3.6), lancet(5.2, 3.6), lancet(7.8, 3.6)], 3: [lancet(2.6, 3.6), lancet(5.2, 3.6), lancet(7.8, 3.6)],
                      2: [dict(x=w / 2, y=6.55, w=2.1, h=2.1, arch=1, k=None, round=True, stone=False)]},
          stone=(V.STONE, V.RAW), inner=inner, t=0.5, tops={0: top[1:2], 2: top[1:2]})
    # Coloured glass of the lancets and of the rose; its stone wheel.
    sides = m.sides(w, d)
    for i, xs, y in ((0, (2.1, w - 2.1), 3.75), (1, (2.6, 5.2, 7.8), 3.6), (3, (2.6, 5.2, 7.8), 3.6)):
        O, U, _ = sides[i]
        N = np.cross(U, UP)
        for k, x in enumerate(xs):
            q = np.array(opening(0, 0, 0.85, 2.35, 1.0).exterior.coords)[:-1]
            p = O + U * x + UP * y - N * 0.2 + q[:, :1] * U + q[:, 1:] * UP
            c = 0.5 + 0.25 * ((k + i) % 2)
            uv = np.stack([c + 0.02 + (q[:, 0] / 0.85 + 0.5) * 0.21, -(0.98 - q[:, 1] / 2.35 * 0.96)], 1)
            m.add(p, N, uv, 0, [[0, j, j + 1] for j in range(1, len(q) - 1)], 0.5, 0, tan=U, surf="stain")
            for h in (0.8, 1.6):
                m.beam(p[0] + UP * h + N * 0.02, p[1] + UP * h + N * 0.02, 0.03, 0.03, V.IRON, V.METAL, jitter=0)
    c = vec(0, 5.05 + 1.65, -0.18)
    m.disc(c, 1.65, Z, 0, uv_at=(0.25, -0.5, 0.2425, 0.485), surf="stain", sides=36)
    n = 24
    for k in range(n):
        a, b = k * TAU / n + 0.006, (k + 1) * TAU / n - 0.006
        P = [vec(math.cos(t) * r, 6.70 + math.sin(t) * r, z) for t in (a, b) for r in (1.64, 2.02 + 0.10 * (k % 2)) for z in (-0.35, 0.10)]
        m.hexa(P, V.STONE, 0, 0.022, 0.003, uv0=(0.3, 1.18))
    for k in range(12):
        a = k * TAU / 12
        e = vec(math.cos(a), math.sin(a), 0)
        m.beam(c + e * 0.24 + Z * 0.03, c + e * 1.66 + Z * 0.03, 0.055, 0.12, V.IVORY, V.LIME, up=Z, jitter=0)
    for r, t in ((0.25, 0.07), (0.72, 0.045), (1.25, 0.05)):
        q = np.linspace(0, TAU, 25)
        m.tube(np.stack([np.cos(q) * r, 6.70 + np.sin(q) * r, 0 * q - 0.15], 1), t, V.IVORY, V.LIME, 6)
    # A smaller rose in the back gable, towards the gardens.
    c = vec(0, 7.60, -d + 0.20)
    m.disc(c, 1.06, -Z, 0, uv_at=(0.25, -0.5, 0.2425, 0.485), surf="stain", sides=28)
    for k in range(16):
        a, b = k * TAU / 16 + 0.008, (k + 1) * TAU / 16 - 0.008
        P = [c + vec(math.cos(t) * r, math.sin(t) * r, z) for t in (a, b) for r in (1.04, 1.36 + 0.07 * (k % 2)) for z in (-0.30, 0.12)]
        m.hexa(P, V.STONE, 0, 0.02, 0.003, uv0=(0.3, 1.18))
    for k in range(8):
        a = k * TAU / 8
        m.beam(c + vec(math.cos(a), math.sin(a), 0) * 0.16 - Z * 0.03, c + vec(math.cos(a), math.sin(a), 0) * 1.06 - Z * 0.03, 0.05, 0.11, V.IVORY, V.LIME, up=Z, jitter=0)
    for r, t in ((0.17, 0.05), (0.62, 0.04)):
        q = np.linspace(0, TAU, 21)
        m.tube(np.stack([np.cos(q) * r, c[1] + np.sin(q) * r, 0 * q + c[2] - 0.03], 1), t, V.IVORY, V.LIME, 6)
    # Portal: two orders of voussoirs, folding doors open.
    O, U = front(m, w, d)
    m.surround(O, U, w / 2, FLOOR, 2.7, 3.72, 1.0, 0.16, 0.34, 0.5, sill=False)
    for s in (-1, 1):
        m.door((s * 0.5, FLOOR, -0.42), 0.99, 2.3, 0, V.MADDER, 0 if s < 0 else math.pi, -1.7 if s > 0 else 1.7)
        m.beam((s * 1.62, 2.4, 0.2), (s * 1.62, 2.4, 0.62), 0.05, 0.05, V.IRON, V.METAL)
        m.lantern((s * 1.62, 2.75, 0.05), 0, 0.6, 1.2)
    step_stone(m, 0, 0.45, 3.4, d=0.9)
    # String courses, corbel table under the eaves.
    for y in (3.45,):
        for a, b in (((-w / 2 - 0.05, y, 0.05), (-1.75, y, 0.05)), ((1.75, y, 0.05), (w / 2 + 0.05, y, 0.05))):
            m.course(a, b, 0.17, 0.26)
        for s in (-1, 1):
            m.course((s * (w / 2 + 0.05), y, 0), (s * (w / 2 + 0.05), y, -d), 0.17, 0.26)
    for s in (-1, 1):
        for k in range(12):
            m.stone((s * (w / 2 + 0.14), H - 0.22, -0.4 - k * (d - 0.8) / 11), (0.30, 0.30, 0.22))
    m.gable_roof(w, d, H, rise, 0, "z", over=0.6, ends=0.35, tint=(V.INDIGO, V.RUST, V.HONEY), pattern="chevron")
    # Copper lantern turret astride the ridge.
    t = vec(0, H + rise - 0.55, -d / 2)
    m.turned(t, [(0.95, 0), (0.95, 0.5), (1.05, 0.55), (1.05, 0.65), (0.78, 0.70)], V.VERDIGRIS, V.METAL, 8)
    for k in range(8):
        a = (k + 0.5) * TAU / 8
        q = t + vec(math.cos(a), 0, math.sin(a)) * 0.78
        m.beam(q + UP * 0.6, q + UP * 2.0, 0.11, 0.11, V.VERDIGRIS, V.METAL)
        m.part("arche_b", t + vec(math.cos(a + TAU / 16), 0, math.sin(a + TAU / 16)) * 0.66 + UP * 0.68, math.pi / 2 - (a + TAU / 16), V.VERDIGRIS, 0.80)
    m.turned(t, [(1.05, 1.98), (1.08, 2.06), (0.95, 2.15), (0.80, 2.60), (0.45, 3.05), (0.16, 3.35), (0.10, 3.7), (0.16, 3.8), (0.02, 4.0), (0.012, 4.7), (0.001, 4.75)], V.VERDIGRIS, V.METAL, 16)
    m.collide_box(t + UP * 1.4, X, UP, Z, vec(0.8, 1.4, 0.8))
    m.note("anchors", p=t + UP * 2.2)
    m.sign((w / 2 - 0.3, 3.2, 0.12), 2, 0, 0.95, 1.3)
    m.chimney((-3.4, 7.8, -8.6), 4.4)
    # ---------------- inside
    ix, z1, z2 = w / 2 - 0.5, -0.5, -d + 0.5
    boards(m, -ix, ix, z2, z1, FLOOR)
    lining(m, w - 0.9, d - 1.0, H, rise - 0.5, z1)
    with m.into("wood"):
        # Open trusses.
        for z in (-2.3, -5.2, -8.1):
            m.beam((-ix, H - 0.1, z), (ix, H - 0.1, z), 0.24, 0.28, V.UMBER)
            m.beam((0, H, z), (0, H + rise - 0.9, z), 0.20, 0.20, V.UMBER)
            for s in (-1, 1):
                m.beam((s * ix, H, z), (0, H + rise - 0.8, z), 0.18, 0.24, V.UMBER)
                m.beam((0, H + 0.9, z), (s * 2.3, H + 2.5, z), 0.14, 0.14, V.UMBER)
                m.beam((s * ix, H - 1.4, z), (s * (ix - 1.3), H - 0.2, z), 0.16, 0.18, V.UMBER)
    # Gallery on three sides at 3.15, on turned columns.
    g, y = 1.75, 3.15
    ring = shapely.box(-ix, -z1, ix, -z2).difference(shapely.box(-ix + g, -z1 - 0.01, ix - g, -z2 - g))
    m.slab(ring, y, 0.12, (V.PARQUET, V.RAW), (V.PLANK, V.UMBER), surf="wood", side=(V.OAK, V.UMBER))
    with m.into("wood"):
        for s in (-1, 1):
            m.beam((s * (ix - g + 0.08), y - 0.2, z1), (s * (ix - g + 0.08), y - 0.2, z2 + g), 0.18, 0.24, V.UMBER)
            for z in (-1.2, -3.6, -6.0, z2 + g):
                m.turned((s * (ix - g + 0.08), FLOOR, z), [(0.17, 0), (0.17, 0.25), (0.10, 0.32), (0.13, 0.9), (0.10, 2.0), (0.09, 2.55), (0.14, 2.62), (0.17, 2.75), (0.17, 2.87)], V.UMBER, V.OAK, 14)
                m.collide_box(vec(s * (ix - g + 0.08), 1.5, z), X, UP, Z, vec(0.12, 1.5, 0.12))
        m.beam((-ix + g, y - 0.2, z2 + g - 0.08), (ix - g, y - 0.2, z2 + g - 0.08), 0.18, 0.24, V.UMBER)
        m.railing((-ix + g, y, z1), (-ix + g, y, z2 + g), "bois", V.UMBER)
        m.railing((ix - g, y, -2.35), (ix - g, y, z2 + g), "bois", V.UMBER)
        m.railing((-ix + g, y, z2 + g), (ix - g, y, z2 + g), "bois", V.UMBER)
    # Stairs along the right wall, towards the door, landing on the gallery.
    m.stairs((ix - g - 0.98, FLOOR, z2 + g + 0.45), (ix - g - 0.98, y, z1 - 0.05 - 1.35), 1.78, V.UMBER, rail="bois", side=(1,), surf="wood", closed=True)
    m.rect_floor(ix - g - 1.89, ix - g + 0.02, z1 - 1.42, z1, y, 0.12, (V.PARQUET, V.RAW), (V.PLANK, V.UMBER), surf="wood")
    with m.into("wood"):
        m.railing((ix - g - 1.85, y, z1 - 0.05), (ix - g - 1.85, y, z1 - 1.38), "bois", V.UMBER)
    # Books, downstairs then along the gallery (between the lancets).
    with m.at((0, 0, z2)):
        for x in (-3.55, 0.0, 3.55):
            with m.at((x, FLOOR, 0)):
                shelves(m, 3.3, 2.75, 7, 0.32)
            with m.at((x, y, 0)):
                shelves(m, 3.3, 2.3, 6, 0.30)
    for s in (-1, 1):
        for z, l in ((-8.35, 2.0), (-5.6, 2.9), (-2.5, 2.7)):
            with m.at((s * ix, FLOOR, z), -s * math.pi / 2):
                shelves(m, l, 2.7, 7, 0.32, things=0.05)
        for z, l in ((-9.2, 0.9), (-7.0, 1.4), (-4.4, 1.4), (-1.6, 1.4)):
            with m.at((s * ix, y, z), -s * math.pi / 2):
                shelves(m, l, 2.0, 5, 0.28)
    table(m, 2.6, 1.15, 0.80, V.UMBER, (-0.95, FLOOR, -4.6), 0)
    for i, (n_, x, z, a) in enumerate((("livres", -1.75, -4.75, 0.3), ("lampe_huile", -0.75, -4.6, 0), ("loupe", -0.15, -4.4, 0.6), ("bougies", 0.15, -4.75, 0.2))):
        m.prop(n_, (x, FLOOR + 0.80, z), a, inside=True)
    with m.into("wood"):
        m.card((-1.05, FLOOR + 0.812, -4.35), 0.30, 0.30, UP, (0, 4, 2, 2), V.PAPER, up=vec(0.2, 0, -1))
        m.card((-0.35, FLOOR + 0.812, -4.85), 0.34, 0.17, UP, (4, 4, 2, 1), V.PAPER, up=vec(-0.3, 0, -1))
    for x, z, a in ((-1.6, -3.75, math.pi), (-0.3, -3.7, math.pi + 0.3), (-1.5, -5.5, 0.1), (-0.2, -5.5, -0.2)):
        m.prop("chaise_paille", (x, FLOOR, z), a, 0.95, 0.7, inside=True)
    rug(m, (-0.95, FLOOR, -4.6), 3.3, 2.8)
    m.prop("berceuse", (-2.75, FLOOR, -7.6), 0.7, 1, 0.8, inside=True)
    m.prop("gueridon", (-1.9, FLOOR, -8.0), 0.2, 1, 0.9, inside=True)
    m.prop("the", (-1.9, FLOOR, -8.0), 0.4, 0.55, on="gueridon", inside=True)
    m.prop("chat", (2.2, FLOOR, -1.6), -0.6, inside=True)
    # A lectern where the relics are written down.
    with m.at((1.0, FLOOR, -7.4), math.pi), m.into("wood"):
        m.turned((0, 0, 0), [(0.28, 0), (0.28, 0.05), (0.08, 0.12), (0.06, 0.7), (0.12, 0.95), (0.05, 1.0)], V.UMBER, V.OAK, 12)
        m.cube((0, 1.10, 0.0), (0.72, 0.04, 0.50), V.OAK, V.UMBER, y=unit(vec(0, 1, -0.45)), bevel=0.01, grain=0)
        for s in (-1, 1):
            m.card((s * 0.15, 1.145, 0.0), 0.29, 0.38, unit(vec(-s * 0.12, 1, -0.45)), (4 + 2 * (s > 0), 5, 2, 1), V.PAPER, up=vec(0, 0.4, 1))
        m.collide_box(vec(0, 0.55, 0), X, UP, Z, vec(0.2, 0.55, 0.2))
    for z in (-3.0, -6.6):
        m.prop("lustre", (-0.4, H - 1.45, z), 0.4, 1.15, inside=True)
        m.tube([(-0.4, H - 0.2, z), (-0.4, H - 0.46, z)], 0.01, V.IRON, sides=4)
        m.lamp((-0.4, H - 1.4, z), 2.6, True)
    for s in (-1, 1):
        for z in (-3.6, z2 + g):
            m.part("lanterne@dedans", (s * (ix - g + 0.36), y - 0.10, z), 0, s=0.8)
            m.lamp((s * (ix - g + 0.36), y - 0.5, z), 1.2, True)
    m.note("marks", kind="library", p=vec(1.0, FLOOR, -6.35), yaw=math.pi)
    m.note("marks", kind="galerie", p=vec(-ix + 1.0, y, -5.0), yaw=0.0)
    # Relic: the logbook of the first boat, on a small table in the light of the window.
    m.prop("gueridon", (ix - 0.36, y, -3.0), 0.1, 0.85, 0.9, inside=True)
    m.prop("livres", (ix - 0.36, y, -3.0), 1.3, 0.7, on="gueridon", inside=True)
    m.note("marks", kind="relique", p=vec(ix - 0.36, y + 0.62, -3.0), yaw=-math.pi / 2, i=0)
    m.finish(out, "bibliotheque")


def veillee(out):
    """La veillée: the long inn of the square. Gallery and stairs outside, one great smoky room inside."""
    m = Town(104)
    w, d, G = 13.4, 9.8, 3.2
    see = dict(see=True)
    shell(m, w, d, G, {0: [win(1.7, 0.85, "fen_b", V.MADDER, V.MADDER, "a", **see), win(4.2, 0.85, "fen_b", V.MADDER, V.MADDER, "c", **see), hole(6.9, FLOOR, 1.6, 2.5, 0.6, "door", tint=V.MADDER, ajar=1.5),
                           win(9.5, 0.85, "fen_b", V.MADDER, V.MADDER, "a", **see), win(12.0, 0.85, "fen_b", V.MADDER, V.MADDER, "c", **see)],
                       1: [win(3.0, 1.0, "fen_a", V.MADDER, V.MADDER, **see), win(6.8, 1.0, "fen_a", V.MADDER, V.MADDER, **see)],
                       3: [hole(6.6, FLOOR, 1.35, 2.35, 0.5, "door", tint=V.MADDER, ajar=1.5), win(3.4, 0.85, "fen_b", V.MADDER, V.MADDER, None, **see)]}, inner=(V.LIME, V.OCHRE), t=0.45)
    step_stone(m, 6.9 - w / 2, 0.26, 2.2)
    y0, y1, rise = 3.34, 5.8, 5.1
    door = lambda x: hole(x, 0.12, 1.0, 2.1, 0, "door", tint=V.MADDER, glazed=True)
    frame_storey(m, w, d, y0, y1, {0: [win(1.6, 0.8, "fen_a", V.MADDER, V.CREAM), door(3.6), win(5.6, 0.8, "fen_a", V.MADDER, V.CREAM), win(7.8, 0.8, "fen_a", V.MADDER, V.CREAM), door(9.8), win(11.8, 0.8, "fen_a", V.MADDER, V.CREAM)],
                                   1: [win(2.8, 0.8, "fen_a", V.MADDER, V.CREAM, "a"), win(7.0, 0.8, "fen_a", V.MADDER, V.CREAM, "a"), *eyes(d, y0, y1)], 3: [win(2.6, 0.8, "fen_a", V.MADDER, V.CREAM), door(6.9), *eyes(d, y0, y1)], 2: [win(1.8, 0.8, "fen_a", V.MADDER, V.CREAM, "a"), win(4.4, 0.8, "fen_a", V.MADDER, V.CREAM), win(7.0, 0.8, "fen_a", V.MADDER, V.CREAM, "a"), win(9.4, 0.8, "fen_a", V.MADDER, V.CREAM), win(11.7, 0.8, "fen_a", V.MADDER, V.CREAM, "a")]},
                 (V.LIME, V.OCHRE), V.UMBER, lambda k: ("arc", "cross", "arc", "fan")[k % 4], tops={1: gable_top(d, y1, rise), 3: gable_top(d, y1, rise)})
    for s in (-1, 1):
        with m.at((s * w / 2, 0, -d / 2), s * math.pi / 2):
            gable_face(m, d, y1, rise, 0, tint=V.MADDER)
    m.gable_roof(w, d, y1, rise, 0, "x", over=1.55, ends=0.7, tint=(V.RUST, V.ORANGE, V.MADDER), pattern="bandes", sag=0.16)
    with_big = ((-4.3, 1.5, 1.15), (0.0, 2.5, 1.5), (4.3, 1.5, 1.15))
    for x, dw, dh in with_big:
        if dw > 2:
            m.dormer((x, y1 + 0.72, 0.15), dw, dh, 3.4, 1.35, (V.LIME, V.OCHRE), tint=(V.RUST, V.ORANGE), frame=V.MADDER)
        else:
            m.dormer((x, y1 + 0.95, -0.25), dw, dh, 2.6, 0.85, (V.LIME, V.OCHRE), tint=(V.RUST, V.ORANGE), frame=V.MADDER)
    # Gallery along the front and the square side, reached by the stairs of the square.
    r, y = 1.45, 3.36
    m.balcony(-w / 2 - r, w / 2, y, 0, r, "bois", brackets=False, ends=(False, True), gate=(-6.25, -4.75))       # the iron footbridge lands here
    with m.at((-w / 2, 0, 0), -math.pi / 2):
        # local: +x runs along the wall towards the canal, +z away from it
        m.balcony(-d + 1.45, 0.0, y, 0, r, "bois", brackets=False, ends=(True, False), gate=(-d + 1.72, -d + 3.32))
        for x in (-d + 1.57, -d + 4.6, -2.4, r - 0.12):
            m.beam((x, 0, r - 0.12), (x, y - 0.18, r - 0.12), 0.18, 0.18, V.UMBER, solid=True)
            m.beam((x, y + 1.0, r - 0.12), (x, 5.62, r - 0.12), 0.12, 0.12, V.UMBER)
            m.stone((x, 0.05, r - 0.12), (0.36, 0.24, 0.36))
        m.stairs((-d + 2.52, -0.03, r + 4.1), (-d + 2.52, y, r + 0.02), 1.6, V.UMBER, rail="bois")
    for x in (-3.9, -1.0, 2.0, 4.6, w / 2 - 0.15):
        m.beam((x, 0, r - 0.12), (x, y - 0.18, r - 0.12), 0.18, 0.18, V.UMBER, solid=True)
        m.beam((x, y + 1.0, r - 0.12), (x, 5.62, r - 0.12), 0.12, 0.12, V.UMBER)
        m.stone((x, 0.05, r - 0.12), (0.36, 0.24, 0.36))
        for s in (-1, 1):
            m.beam((x + s * 0.04, y - 0.85, r - 0.12), (x + s * 0.68, y - 0.22, r - 0.12), 0.11, 0.11, V.UMBER)
            m.beam((x + s * 0.04, 4.95, r - 0.12), (x + s * 0.60, 5.52, r - 0.12), 0.09, 0.09, V.UMBER)
    m.beam((-w / 2 - r, 5.66, r - 0.12), (w / 2, 5.66, r - 0.12), 0.14, 0.18, V.UMBER)
    for i in range(6):
        m.part("jardiniere_" + "ac"[i % 2], (-3.95 + i * 1.95, y + 0.55, r - 0.02), 0, V.MADDER)
    for x in (-2.4, 0.5, 3.3):
        m.part("lanterne", (x, y - 0.22, r - 0.12))
        m.lamp((x, y - 0.6, r - 0.12), 0.9)
    m.chimney((2.2, 7.2, -8.3), 5.0, (1.5, 0.85), 3)
    m.chimney((-4.9, 8.2, -6.4), 3.3)
    m.sign((-w / 2 + 0.3, 2.95, 0.03), 3, 0, 1.0, 1.35)
    for x in (-5.2, 3.5):
        bench(m, 1.7, (x, 0, 0.55), 0, V.UMBER, "wall", True)
    m.part("pot_a", (-0.75, 0, 0.6)); m.part("pot_a", (1.35, 0, 0.6))
    # ---------------- inside
    ix, z1, z2 = w / 2 - 0.45, -0.45, -d + 0.45
    boards(m, -ix, ix, z2, z1, FLOOR, V.PLANK, V.UMBER)
    ceiling(m, -ix, ix, z2, z1, 3.18, 0.85)
    with m.at((0, 0, z2)):
        with m.at((2.2, FLOOR, 0)):
            hearth(m, 2.3, 1.45, 0.85, 3.05)
        panelling(m, -ix, 0.75, 0, 1.15, V.MADDER)
        panelling(m, 3.7, ix, 0, 1.15, V.MADDER)
        picture(m, (-1.3, 2.12, 0.02), 2.3, 1.15, Z, (4, 2, 4, 2), V.HONEY)
        # Two box beds behind their curtains.
        for x, t, q in ((-5.05, V.MADDER, (V.TWEED, V.RAW)), (-2.85, V.PETROL, (V.KILIM, V.RAW))):
            with m.at((x, FLOOR, 0.02)):
                bed(m, 1.10, 2.05, V.UMBER, q, curtain=t)
    # Bar on the canal side of the north wall.
    with m.at((ix, 0, -4.4), -math.pi / 2):
        with m.at((0, FLOOR, 0)):
            shelves(m, 3.4, 2.5, 5, 0.30, things=0.85, full=0.3)
        with m.at((0, FLOOR, 1.75)):
            counter(m, 3.9, 1.05, 0.62, V.MADDER)
        for x in (-1.4, -0.4, 0.7, 1.5):
            m.prop("tabouret_haut", (x, FLOOR, 2.45), x, 1.35, 0.7, inside=True)
        for name, x, a, s in (("bouteilles", -1.3, 0.1, 1.0), ("gobelets", -0.4, 0.4, 0.9), ("cruche", 0.3, -0.5, 1.1), ("lampe_huile", 1.55, 0, 1.0), ("croissant", 0.95, 0.6, 1.0), ("croissant", 1.08, 0.2, 1.0)):
            m.prop(name, (x, FLOOR + 1.12, 1.75), a, s, inside=True)
        m.prop("tonneau", (-2.45, FLOOR, 0.55), 0, 1, 0.9, inside=True)
    # Tables.
    for x, z, a in ((-0.6, -5.6, 0.05), (3.0, -4.7, 1.62), (-3.6, -3.0, -0.04)):
        table(m, 1.9, 0.86, 0.77, V.UMBER, (x, FLOOR, z), a)
        for s in (-1, 1):
            q = rot(UP, a) @ vec(0, 0, s * 0.72)
            bench(m, 1.7, vec(x, FLOOR, z) + q, a, V.UMBER)
    top = FLOOR + 0.77
    for name, x, z, a, s in (("the", -0.6, -5.6, 0.2, 0.8), ("bougies", 3.0, -4.7, 1.4, 1), ("bol", 3.05, -4.1, 0, 1), ("bol", 2.95, -5.3, 0.4, 1), ("echecs", -3.6, -3.0, 0.1, 0.9), ("corbeille", -4.3, -3.0, 0.4, 0.75), ("pomme", -4.35, -2.95, 0, 1),
                             ("pomme", -4.2, -3.05, 1, 1), ("bougeoir", -2.9, -3.05, 0, 1), ("planche_pain", 0.15, -5.5, 0.3, 1), ("croissant", 0.15, -5.5, 0.9, 1.1)):
        m.prop(name, (x, top + (0.05 if name in ("pomme",) or (name == "croissant") else 0), z), a, s, inside=True)
    rug(m, (0.9, FLOOR, -7.6), 2.4, 1.7, 0.1)
    m.prop("berceuse", (0.35, FLOOR, -7.7), 0.75, 1, 0.8, inside=True)
    m.prop("chat", (3.55, FLOOR, -7.9), -0.4, inside=True)
    m.prop("horloge", (4.55, FLOOR, z2 + 0.24), 0, 1, 1, inside=True)
    m.prop("vaisselier", (ix - 0.36, FLOOR, -8.1), -math.pi / 2, 0.92, 1, inside=True)
    m.prop("ukulele", (-1.55, FLOOR + 1.30, z2 + 0.06), 0.2, inside=True)
    m.prop("commode", (-ix + 0.45, FLOOR, -5.5), math.pi / 2, 0.85, 0.9, inside=True)
    m.prop("vase_haut", (-ix + 0.45, FLOOR, -5.5), 0, 0.7, on="commode", inside=True)
    # The great pot on its crane, over the embers.
    m.prop("marmite", (2.2, FLOOR + 0.42, z2 + 0.42), 0.4, 1.1, inside=True)
    with m.into("wood"):
        m.tube([(1.15, FLOOR + 0.1, z2 + 0.3), (1.15, FLOOR + 1.15, z2 + 0.3), (2.2, FLOOR + 1.15, z2 + 0.42), (2.2, FLOOR + 0.75, z2 + 0.42)], 0.018, V.IRON, sides=6)
    for x, z in ((-0.6, -5.6), (3.0, -4.7), (-3.6, -3.0)):
        m.prop("lustre", (x, 1.95, z), 0.3, 0.9, inside=True)
        m.tube([(x, 3.05, z), (x, 2.72, z)], 0.009, V.IRON, sides=4)
        m.part("lampion@dedans", (x, 2.72, z), 0, s=0.42)
        m.lamp((x, 2.15, z), 2.2, True)
    m.lamp((5.0, 2.4, -2.6), 1.2, True)
    m.part("lanterne@dedans", (5.0, 2.9, -2.6))
    m.note("marks", kind="kitchen", p=vec(2.2, FLOOR, z2 + 2.05), yaw=math.pi)
    m.note("marks", kind="tent", p=vec(-3.95, FLOOR, z2 + 2.1), yaw=math.pi)
    m.finish(out, "veillee")


def marees(out):
    """La maison des marées: boarded in deep blue and chalk, on piles, with its slip and its drying nets."""
    m = Town(105)
    w, d, G = 8.6, 7.6, 3.0
    shell(m, w, d, G, {0: [hole(4.3, 0.5, 2.9, 2.05, 0.35), hole(7.35, FLOOR, 1.05, 2.2, 0.4, "door", tint=V.CHALK, glazed=True), hole(1.3, 1.25, 0.90, 0.90, 1, "oculus", round=True, tint=V.CHALK)],
                      1: [win(2.4, 1.0, "fen_b", V.CHALK, V.CHALK), win(5.4, 1.0, "fen_b", V.CHALK, V.CHALK)], 3: [win(3.8, 1.0, "fen_b", V.CHALK, V.CHALK)], 2: [win(2.3, 1.0, "fen_b", V.CHALK, V.CHALK), hole(5.6, FLOOR, 1.05, 2.15, 0, "door", tint=V.CHALK, glazed=True)]}, stone=(V.PAINT, V.NIGHT), quoin=None, frames=False)
    for sx in (-1, 1):
        for z in (0, -d):
            m.beam((sx * w / 2, -0.4, z), (sx * w / 2, G + 0.1, z), 0.26, 0.26, V.CHALK, V.PAINT)
    O, U = front(m, w, d)

    def goods(m, w, h, deep):
        m.prop("navire", (0, 0.02, -0.45), 0.0, 0.95, inside=True)
        for x, k in ((-1.1, "coquillage"), (1.05, "coquillage"), (0.7, "vase_petit")):
            m.prop(k, (x, 0.0, -0.35), x, 1.2, inside=True)
        jars(m, -w / 2 + 0.05, w / 2 - 0.05, h * 0.72 + 0.02, -deep + 0.16, 0.3, (V.PETROL, V.CELADON, V.IVORY))
    shopfront(m, O, U, 4.3, 0.5, 2.9, 2.05, V.CHALK, goods=goods, wall=V.ASHBLUE, awning=V.NIGHT)
    y0, y1, rise = 3.05, 5.35, 5.0
    # Upper storey in chalk weatherboards, balcony right across, looking down the canal.
    for i, (O, U, l) in enumerate(m.sides(w, d)):
        holes = {0: [win(1.9, 0.75, "fen_a", V.NIGHT, V.NIGHT), hole(4.3, 0.12, 1.05, 2.1, 0, "door", tint=V.NIGHT, glazed=True), win(6.7, 0.75, "fen_a", V.NIGHT, V.NIGHT), *eyes(w, y0, y1, 0.95)], 1: [win(3.8, 0.75, "fen_b", V.NIGHT, V.NIGHT, "b")],
                 2: [win(2.5, 0.75, "fen_a", V.NIGHT, V.NIGHT), win(6.1, 0.75, "fen_a", V.NIGHT, V.NIGHT), *eyes(w, y0, y1, 0.95)], 3: [win(3.8, 0.75, "fen_b", V.NIGHT, V.NIGHT, "b")]}[i]
        poly = shapely.Polygon([(0, y0), (l, y0), (l, y1), *(gable_top(l, y1, rise) if i % 2 == 0 else []), (0, y1)])
        m.wall(poly.difference(shapely.union_all([V.cut_of(q, y0) for q in holes])), O, U, UP, 0.16, (V.LIME, V.CHALK), rim=False)
        N = np.cross(U, UP)
        n = int((y1 + (rise if i % 2 == 0 else 0) - y0) / 0.24)
        for k in range(n):
            y = y0 + k * 0.24
            a, b = 0.0, l
            if y > y1:
                s = (y - y1) / (rise - 0.1) * l / 2
                a, b = s + 0.05, l - s - 0.05
            spans = [(a, b)]
            for q in holes:
                if y0 + q["y"] - 0.2 < y < y0 + q["y"] + q["h"]:
                    e = q["w"] / 2 + 0.05
                    spans = [t for p, r in spans for t in ((p, min(r, q["x"] - e)), (max(p, q["x"] + e), r)) if t[1] - t[0] > 0.1]
            for p, r in spans:
                A = O + U * p + UP * y
                B = O + U * r + UP * y
                P = [q + N * z + UP * h for h, z0_, z1_ in ((0.0, 0.0, 0.045), (0.255, 0.0, 0.014)) for z in (z1_, z0_) for q in (A, B)]
                m.hexa([P[0], P[1], P[2], P[3], P[4], P[5], P[6], P[7]], V.PAINT, V.CHALK, 0.004, plain=True)
        for q in holes:
            fit(m, O, U, q, y0, 0.07)
            if not q.get("round") and q["k"] != "door":
                for s in (-1, 1):
                    m.beam(O + U * (q["x"] + s * (q["w"] / 2 + 0.05)) + UP * (y0 + q["y"] - 0.05) + N * 0.05, O + U * (q["x"] + s * (q["w"] / 2 + 0.05)) + UP * (y0 + q["y"] + q["h"] + 0.1) + N * 0.05, 0.10, 0.08, V.NIGHT, V.PAINT, up=N)
    gable_face(m, w, y1, rise, 0.06, V.NIGHT, tint=V.NIGHT, spread=0.95, beams=False)
    with m.at((0, 0, -d), math.pi):
        gable_face(m, w, y1, rise, 0.06, V.NIGHT, tint=V.NIGHT, spread=0.95, beams=False, hoist=False)
    m.gable_roof(w, d, y1, rise, 0, "z", over=0.6, ends=0.9, tint=(V.PETROL, V.AZURE, V.NIGHT), pattern="vagues", wood=V.NIGHT)
    m.balcony(-w / 2, w / 2, 3.12, 0.02, 1.35, "croix", V.CHALK)
    # Nets drying from the balcony, oars, crab pots, buoys.
    for x0, x1 in ((-4.1, -1.9),):
        n = 13
        for i in range(n):
            x = x0 + (x1 - x0) * i / (n - 1)
            for s in (-1, 1):
                t = np.linspace(0, 1, 6)
                m.tube(np.stack([np.clip(x + s * t * 1.1, x0, x1), 3.0 - t * 1.55, 1.36 + 0.10 * np.sin(t * 3 + i)], 1), 0.006, V.FLAX, V.LINEN, 3)
        for i in range(6):
            m.turned((x0 + 0.2 + i * 0.38, 1.38, 1.40), [(0.001, 0), (0.05, 0.04), (0.06, 0.09), (0.04, 0.14), (0.001, 0.16)], V.HONEY if i % 2 else V.MADDER, V.OAK, 8)
    for k in range(3):
        m.beam((3.95 + k * 0.10, 0, 0.55), (3.95 + k * 0.08, 3.1, 0.12), 0.045, 0.045, V.HONEY)
        m.cube((3.95 + k * 0.10, 0.35, 0.52), (0.15, 0.72, 0.025), V.PAINT, (V.MADDER, V.CHALK, V.NIGHT)[k], grain=1)
    m.prop("bouee", (-3.0, 1.0, 0.06), 0, 1)
    m.prop("tonneau_b", (-3.8, 0, 0.75), 0, 1, 0.9)
    m.prop("caisse_a", (-2.9, 0, 0.70), 0.2, 1, 0.9)
    m.sign((3.1, 2.85, 0.05), 4, 0, 0.9, 1.6)
    m.lantern((2.35, 2.3, 0.04), 0, 0.5)
    m.chimney((-2.6, 7.2, -5.6), 3.4)
    # Weather fish.
    c = vec(0, y1 + rise + 0.75, 0.85)
    t = np.linspace(0, TAU, 17)
    m.wall(shapely.Polygon([(-0.52, 0), (-0.30, 0.15), (0.05, 0.19), (0.34, 0.07), (0.58, 0.22), (0.50, 0), (0.58, -0.20), (0.34, -0.06), (0.05, -0.16), (-0.30, -0.13)]), c + Z * 0.012, X, UP, 0.024, (V.METAL, V.COPPER), (V.METAL, V.COPPER), solid=False, inner="wall", grid=9)
    m.finish(out, "marees")


# ================================================================ east bank

def lutherie(out):
    """La lutherie: narrow, honey-coloured, a tall bay window and a scroll where the others have a hoist."""
    m = Town(106)
    w, d, G = 7.4, 7.8, 3.05
    shell(m, w, d, G, {0: [hole(2.35, 0.62, 2.5, 2.05, 0.5), hole(5.75, FLOOR, 1.15, 2.35, 1.0, "door", tint=V.HONEY, glazed=True)], 1: [win(2.4, 0.95, "fen_a", V.HONEY, V.RUST, "b"), win(5.4, 0.95, "fen_a", V.HONEY, V.RUST, "a")],
                      3: [win(3.9, 0.95, "fen_b", V.HONEY, V.RUST, "c")], 2: [win(1.9, 0.95, "fen_b", V.HONEY, V.RUST, "c"), hole(4.9, FLOOR, 1.05, 2.15, 0.5, "door", tint=V.HONEY, glazed=True)]}, stone=(V.BRICK, V.RAW))
    O, U = front(m, w, d)

    def goods(m, w, h, deep):
        for i, x in enumerate((-0.75, -0.05, 0.65)):
            violin(m, (x, h - 0.32, -0.55), 0.95 - 0.12 * i, (V.HONEY, V.RUST, V.UMBER)[i])
        m.prop("ukulele", (0.95, 0.05, -0.55), -0.3, inside=True)
        m.prop("rabot", (-0.4, 0.0, -0.3), 0.5, inside=True)
        m.prop("maillet", (0.3, 0.0, -0.3), 0.5, inside=True)
    shopfront(m, O, U, 2.35, 0.62, 2.5, 2.05, V.HONEY, goods=goods, wall=V.SAFFRON, shelf=False)
    m.joists((-w / 2, 0, 0.55), X, w, 3.08, 0.55)
    y0, y1, rise = 3.22, 5.75, 6.1
    frame_storey(m, w, d + 0.55, y0, y1, {0: [win(1.35, 0.8, "fen_a", V.HONEY, V.RUST), win(6.05, 0.8, "fen_a", V.HONEY, V.RUST), *eyes(w, y0, y1, 0.92, 1.35)], 1: [win(4, 0.8, "fen_b", V.HONEY, V.RUST, "b")], 3: [win(4, 0.8, "fen_b", V.HONEY, V.RUST, "b")],
                                          2: [win(2.0, 0.8, "fen_a", V.HONEY, V.RUST, "a"), win(5.4, 0.8, "fen_a", V.HONEY, V.RUST, "a"), *eyes(w, y0, y1, 0.92, 1.35)]},
                 (V.LIME, V.SAFFRON), V.UMBER, "fan", z0=0.55, tops={0: gable_top(w, y1, rise), 2: gable_top(w, y1, rise)})
    gable_face(m, w, y1, rise, 0.55, tint=V.HONEY, spread=0.92, up=1.35, hoist=False)
    with m.at((0, 0, -d), math.pi):
        gable_face(m, w, y1, rise, 0, tint=V.HONEY, spread=0.92, up=1.35, hoist=False)
    # The scroll of a cello as a beak.
    t = np.linspace(0, 1, 30)
    a = t * 4.6 * math.pi
    r = 0.46 * (1 - t) ** 0.8 + 0.05
    c = vec(0, y1 + 1.35, 0.75)
    pts = np.stack([0 * t, c[1] + 0.05 + np.sin(a + 1.6) * r, c[2] + 0.18 + np.cos(a + 1.6) * r], 1)
    m.rod(np.concatenate([[[0, c[1] - 1.1, 0.6]], [[0, c[1] - 0.6, 0.72]], pts]), 0.105, V.OAK, V.HONEY, 8, taper=0.5)
    m.gable_roof(w, d + 0.55, y1, rise, 0.55, "z", over=0.55, tint=(V.RUST, V.HONEY, V.ORANGE), pattern="ecailles", sag=0.1)
    # Bay window between the two casements, copper-roofed.
    with m.at((0, y0 + 0.35, 0.55)):
        for s, a in ((-1, -0.75), (0, 0.0), (1, 0.75)):
            q = vec(s * 0.80, 0, 0.62 if s == 0 else 0.30)
            m.part("fen_a", q + UP * 0.55, a, V.HONEY, 0.92)
        base = shapely.Polygon([(-1.15, 0), (-0.50, -0.66), (0.50, -0.66), (1.15, 0)])
        m.slab(base, 0.55, 0.55, (V.PAINT, V.HONEY), (V.PAINT, V.HONEY), side=(V.PAINT, V.HONEY), surf="wall")
        m.slab(base.buffer(0.07, join_style=2), 1.98, 0.16, (V.METAL, V.COPPER), (V.PAINT, V.HONEY), side=(V.PAINT, V.HONEY), surf="wall")
        m.hexa([(x * k, y, z) for x in (-1.2, 1.2) for y, k, zz in ((1.98, 1.0, 0.74), (2.45, 0.45, 0.10)) for z in (0.0, zz)], V.METAL, V.COPPER, 0.02)
        for x, z in ((-0.52, 0.64), (0.52, 0.64), (-1.12, 0.04), (1.12, 0.04)):
            m.beam((x, 0.5, z), (x, 1.9, z), 0.09, 0.09, V.HONEY, V.PAINT)
    m.sign((-w / 2 + 0.25, 2.9, 0.05), 8, 0, 0.9, 1.5)
    m.lantern((1.2, 2.5, 0.04), 0, 0.5)
    m.chimney((1.9, 8.2, -5.8), 3.6)
    step_stone(m, 5.75 - w / 2, 0.24, 1.6)
    m.part("pot_b", (0.75, 0, 0.45)); m.part("pot_a", (3.4, 0, 0.5))
    bench(m, 1.5, (-2.3, 0, 0.55), 0, V.HONEY, "wall")
    m.note("anchors", p=vec(0, y1 + rise + 0.1, 0.9))
    m.finish(out, "lutherie")


def violin(m, p, s, tint):
    """A fiddle hung by its scroll, facing +z."""
    k = np.linspace(0, 1, 33)
    half = (0.125 - 0.045 * np.exp(-((k - 0.42) / 0.09) ** 2) + 0.022 * k) * np.sqrt(np.clip(np.sin(math.pi * np.clip(k, 0.001, 0.999)), 0, 1)) ** 0.6
    pts = [(h, -0.30 - t * 0.44) for h, t in zip(half, k)] + [(-h, -0.30 - t * 0.44) for h, t in zip(half[::-1], k[::-1])]
    with m.at(p), m.into("wood"):
        m.wall(shapely.Polygon([(a * s, b * s) for a, b in pts]).buffer(0), (0, 0, 0.03), X, UP, 0.06, (V.OAK, tint), (V.OAK, tint), solid=False, inner="wood", grid=9)
        m.beam((0, 0, 0.035), (0, -0.46 * s, 0.05), 0.035 * s, 0.02, V.SOOT, V.LIME, up=Z, jitter=0)
        m.turned((-0.025 * s, 0.02, 0.03), [(0.028 * s, 0), (0.028 * s, 0.05 * s)], tint, V.OAK, 9, axis=X)
        for x in (-1, 1):
            t = np.linspace(0, 1, 7)
            m.tube(np.stack([x * (0.045 + 0.014 * np.sin(t * 6.3)) * s, (-0.47 - 0.13 * t) * s, 0 * t + 0.032], 1), 0.004, V.SOOT, sides=3)
        m.beam((0, -0.52 * s, 0.045), (0, -0.70 * s, 0.045), 0.028 * s, 0.012, V.SOOT, V.LIME, up=Z, jitter=0)


def forge(out):
    """La forge: three brick arches open on the quay, a copper hood, sparks, the armourer's racks."""
    m = Town(107)
    w, d, G = 11.4, 8.4, 3.75
    big = lambda x: hole(x, 0.0, 2.75, 3.05, 0.72, None)
    shell(m, w, d, G, {0: [big(2.0), big(5.7), big(9.4)], 1: [win(5.4, 1.3, "fen_b", V.RUST, None, None, see=True)], 3: [win(2.2, 1.3, "fen_b", V.RUST, None, None, see=True)], 2: []},
          stone=(V.BRICK, V.RAW), inner=(V.BRICK, V.RAW), t=0.5)
    y0, y1, rise = 3.92, 5.55, 4.7
    m.joists((-w / 2, 0, 0.35), X, w, 3.80, 0.35, corbel=False)
    frame_storey(m, w, d + 0.35, y0, y1, {0: [win(2.0, 0.15, "fen_b", V.RUST, V.RUST), win(5.7, 0.15, "fen_b", V.RUST, V.RUST), win(9.4, 0.15, "fen_b", V.RUST, V.RUST)], 1: eyes(d + 0.35, y0, y1, 1.05, 0.9), 3: eyes(d + 0.35, y0, y1, 1.05, 0.9),
                                          2: [win(2.2, 0.15, "fen_b", V.RUST, V.RUST), win(5.7, 0.15, "fen_b", V.RUST, V.RUST), win(9.2, 0.15, "fen_b", V.RUST, V.RUST)]},
                 (V.BRICK, V.RAW), V.UMBER, "slant", z0=0.35, tops={1: gable_top(d + 0.35, y1, rise), 3: gable_top(d + 0.35, y1, rise)})
    for s in (-1, 1):
        with m.at((s * w / 2, 0, 0.35 - (d + 0.35) / 2), s * math.pi / 2):
            gable_face(m, d + 0.35, y1, rise, 0, tint=V.RUST, up=0.9, hoist=s > 0)
    m.gable_roof(w, d + 0.35, y1, rise, 0.35, "x", tint=(V.INK, V.RUST, V.INDIGO), pattern="bandes", sag=0.12)
    # Smoke vent of copper riding the ridge.
    for x in (-1.6, 0.0, 1.6):
        with m.at((x, y1 + rise - 0.35, 0.35 - (d + 0.35) / 2)):
            for s in (-1, 1):
                m.cube((0, 0.55, s * 0.42), (1.5, 0.62, 0.05), V.METAL, V.COPPER, bevel=0.01, grain=0)
                for k in range(4):
                    m.cube((0, 0.34 + k * 0.13, s * 0.46), (1.4, 0.03, 0.10), V.METAL, V.VERDIGRIS, y=unit(vec(0, 1, s * 0.8)), bevel=0.006, grain=0)
                m.hexa([(a, y, z) for a in (-0.86, 0.86) for y, z in ((0.84, s * 0.68), (0.90, s * 0.68), (1.28, 0.0), (1.34, 0.0))], V.METAL, V.COPPER, 0.006)
    m.chimney((3.4, 5.0, -6.9), 7.2, (1.5, 1.1), 2)
    m.chimney((-3.6, 7.6, -6.2), 3.6)
    m.sign((-3.85, 3.35, 0.05), 6, 0, 1.0, 1.4)
    for x in (-1.85, 1.85):
        m.lantern((x, 2.7, 0.06), 0, 0.5, 1.1)
    # ---------------- inside
    ix, z1, z2 = w / 2 - 0.5, -0.5, -d + 0.5
    m.rect_floor(-w / 2 + 0.05, w / 2 - 0.05, z2 - 0.1, 0.0, 0.03, 0.3, (V.COBBLE, V.UMBER), None, surf="wood", grid=1.0)
    ceiling(m, -ix, ix, z2, z1, 3.72, 0.9, holes=((2.55, 4.25, z2 - 0.01, z2 + 1.15),))
    # Raised hearth of brick under a copper hood, bellows at its side.
    with m.at((3.4, 0.03, z2)), m.into("wood"):
        for O, U, l in m.sides(2.7, 1.5, 1.5):
            m.wall(shapely.box(0, 0, l, 0.82), O, U, UP, 0.1, (V.BRICK, V.RAW), solid=False, rim=False)
        m.collide_box(vec(0, 0.41, 0.75), X, UP, Z, vec(1.35, 0.42, 0.75))
        for k in range(3):
            m.stone((-0.95 + k * 0.95, 0.88, 1.36), (0.93, 0.13, 0.36))
            m.stone((-0.95 + k * 0.95, 0.88, 0.16), (0.93, 0.13, 0.30))
        for s in (-1, 1):
            m.stone((s * 1.22, 0.88, 0.76), (0.36, 0.13, 0.86))
        for k in range(34):
            m.chunk((m.rng.uniform(-0.85, 0.85), 0.86 + m.rng.uniform(0, 0.10), 0.76 + m.rng.uniform(-0.34, 0.34)), m.rng.uniform(0.09, 0.19, 3), V.RUBBLE, tint=V.SOOT)
        prof = [(1.52, 2.05), (1.52, 2.22), (1.40, 2.26), (0.85, 3.0), (0.55, 3.9), (0.50, 4.8)]
        for (r0, h0), (r1, h1) in zip(prof[:-1], prof[1:]):
            q0, q1 = 0.56 + 0.44 * (r0 / 1.52), 0.56 + 0.44 * (r1 / 1.52)
            for s in (-1, 1):
                m.quad([(s * r0, h0, 0), (s * r0, h0, 1.62 * q0), (s * r1, h1, 1.62 * q1 * (r1 / r0) ** 0.2), (s * r1, h1, 0)][:: s], "wood", V.METAL, V.COPPER)
            m.quad([(-r0, h0, 1.62 * q0), (r0, h0, 1.62 * q0), (r1, h1, 1.62 * q1 * (r1 / r0) ** 0.2), (-r1, h1, 1.62 * q1 * (r1 / r0) ** 0.2)], "wood", V.METAL, V.COPPER)
        m.tube([(-1.52, 2.12, 0.05), (-1.52, 2.12, 1.62), (1.52, 2.12, 1.62), (1.52, 2.12, 0.05)], 0.035, V.BRASS, sides=7)
        for x in np.linspace(-1.35, 1.35, 9):
            m.turned((x, 2.12, 1.64), [(0.028, 0), (0.02, 0.018), (0.001, 0.026)], V.BRASS, V.METAL, 6, axis=Z)
        m.note("marks", kind="feu", p=vec(0, 0.98, 0.76), s=1.25)
        m.note("marks", kind="etincelles", p=vec(0, 1.05, 0.76), s=1.0)
        m.lamp((0, 1.55, 1.9), 3.4, True, "feu")
        # Bellows: two boards and pleated leather.
        with m.at((2.05, 0.95, 0.85), -math.pi / 2):
            for k in range(7):
                t = k / 6
                m.hexa([(x * (0.38 - 0.03 * (k % 2)) * (1 if z > 0 else 0.35), -0.25 + 0.5 * t * (1 if z > 0 else 0.4) + y, z * 0.62) for x in (-1, 1) for y in (-0.028, 0.028) for z in (-1, 1)], V.LEATHER, V.UMBER if k % 2 else V.RUST, 0.01)
            m.beam((0, 0.3, 0.5), (0, 0.55, 1.4), 0.05, 0.05, V.UMBER)
            m.turned((0, -0.12, -0.60), [(0.09, 0), (0.05, 0.1), (0.035, 0.45)], V.IRON, V.METAL, 10, axis=-Z)
    m.part("enclume", (1.0, 0.03, -4.0), 0.5)
    m.collide_box(vec(1.0, 0.45, -4.0), X, UP, Z, vec(0.28, 0.45, 0.28))
    m.cube((1.0, 0.18, -4.78), (1.25, 0.30, 0.80), V.OAK, V.UMBER, bevel=0.02, grain=0, solid=True, surf="wood")       # Basile is not tall
    m.prop("baquet", (0.55, 0.03, z2 + 0.9), 0.3, 1.0, 0.9, inside=True)
    table(m, 2.6, 0.85, 0.90, V.UMBER, (-3.9, 0.03, z2 + 0.55))
    for name, x, a in (("etau", -4.85, 0), ("masse", -3.9, 1.2), ("scie", -3.3, 0.5), ("rabot", -4.3, 1.0)):
        m.prop(name, (x, 0.93, z2 + 0.6), a, inside=True)
    # Weapons hung on boards: Basile's pride.
    with m.at((-3.9, 0, z2)), m.into("wood"):
        m.cube((0, 2.15, 0.03), (3.0, 1.15, 0.05), V.PLANK, V.UMBER, bevel=0.01, grain=0)
        for i in range(7):
            x = -1.25 + i * 0.42
            blade(m, (x, 2.62, 0.09), i)
    with m.at((-ix, 0, -3.6), math.pi / 2):
        with m.into("wood"):
            for y in (0.95, 1.9):
                m.beam((-1.5, y, 0.12), (1.5, y, 0.12), 0.10, 0.10, V.UMBER)
            for x in (-1.5, 1.5):
                m.beam((x, 0, 0.12), (x, 2.2, 0.12), 0.12, 0.12, V.UMBER)
            for i in range(8):
                x = -1.25 + i * 0.36
                m.beam((x, 0.04, 0.34), (x, 2.25 + 0.2 * (i % 3), 0.20), 0.04, 0.04, V.HONEY if i % 2 else V.UMBER)
                tip = vec(x, 2.25 + 0.2 * (i % 3), 0.20)
                m.hexa([tip + vec(a * 0.045 * k, y, z * 0.012) for a in (-1, 1) for y, k in ((0.0, 1), (0.34, 0.05)) for z in (-1, 1)], V.METAL, V.BRASS if i % 3 == 0 else V.IRON, 0.003)
    m.prop("tonneau", (-1.2, 0.03, z2 + 0.6), 0, 1, 0.9, inside=True)
    m.prop("caisse_b", (ix - 0.5, 0.03, -2.2), 0.1, 1, 0.9, inside=True)
    ball_lamp(m, (-3.0, 3.6, -3.4), 0.9, 1.8)
    ball_lamp(m, (0.6, 3.6, -2.0), 0.9, 1.4)
    m.note("marks", kind="forge", p=vec(1.0, 0.03, -2.6), yaw=math.pi)
    # Outside: grindstone and ingots.
    m.turned((4.85, 0.62, 0.95), [(0.001, -0.07), (0.42, -0.07), (0.45, -0.05), (0.45, 0.05), (0.42, 0.07), (0.001, 0.07)], V.SILVER, V.LIME, 22, axis=X)
    for s in (-1, 1):
        m.beam((4.85 + s * 0.17, 0, 0.55), (4.85 + s * 0.17, 0.66, 0.95), 0.07, 0.09, V.UMBER)
        m.beam((4.85 + s * 0.17, 0, 1.35), (4.85 + s * 0.17, 0.66, 0.95), 0.07, 0.09, V.UMBER)
    m.collide_box(vec(4.85, 0.5, 0.95), X, UP, Z, vec(0.25, 0.55, 0.45))
    m.finish(out, "forge")


def blade(m, p, kind):
    """Weapon hung point down against a board."""
    p = np.asarray(p, float)
    l = (0.95, 0.70, 1.05, 0.62, 0.88, 0.78, 1.0)[kind % 7]
    w = (0.055, 0.09, 0.045, 0.12, 0.06, 0.075, 0.05)[kind % 7]
    metal = V.IRON if kind % 3 else V.BRASS
    m.turned(p, [(0.026, 0), (0.018, 0.02), (0.021, 0.12), (0.018, 0.2), (0.022, 0.22)], V.RUST, V.LEATHER, 8, axis=-UP)
    m.turned(p, [(0.001, -0.05), (0.03, -0.03), (0.026, 0)], V.BRASS, V.METAL, 8, axis=-UP)
    m.cube(p - UP * 0.24, (0.11 + w, 0.03, 0.035), V.METAL, V.BRASS, bevel=0.008, grain=0)
    q = p - UP * 0.255
    for a, b, wa, wb in ((0, 0.8, 1, 0.92), (0.8, 1.0, 0.92, 0.04)):
        for s in (-1, 1):
            P = [q - UP * l * a + X * s * w * wa / 2, q - UP * l * b + X * s * w * wb / 2, q - UP * l * b + Z * 0.009, q - UP * l * a + Z * 0.009]
            m.quad(P[:: s], "wood", V.METAL, metal)


def poste(out):
    """La poste des cimes: a tower for messenger birds, letter racks below, semaphore above."""
    m = Town(108)
    w, G = 7.0, 3.1
    shell(m, w, w, G, {0: [hole(2.15, 0.70, 2.3, 1.75, 0.3), hole(5.35, FLOOR, 1.15, 2.3, 1.0, "door", tint=V.AZURE, glazed=True)], 1: [win(2.1, 1.0, "fen_a", V.AZURE, V.AZURE, "c"), win(4.9, 1.0, "fen_a", V.AZURE, V.AZURE, "a")],
                      3: [win(3.5, 1.0, "fen_b", V.AZURE, V.AZURE, "b")], 2: [win(2.0, 1.0, "fen_b", V.AZURE, V.AZURE, "a"), win(5.0, 1.0, "fen_b", V.AZURE, V.AZURE, "a")]})
    O, U = front(m, w, w)

    def goods(m, w, h, deep):
        # A wall of pigeonholes with letters.
        for i in range(8):
            for j in range(4):
                x, y = -w / 2 + 0.16 + i * (w - 0.3) / 7.4, 0.06 + j * 0.40
                m.cube((x, y + 0.17, -deep + 0.12), (0.235, 0.33, 0.20), V.OAK, V.HONEY, bevel=0.012, grain=0)
                if (i * 3 + j) % 4:
                    m.card((x + 0.01, y + 0.15, -deep + 0.235), 0.18, 0.12, vec(0.1, 0.25, 1), (4 + 2 * (i % 2), 4 + j, 2, 1), V.PAPER)
        m.prop("pendule", (0.6, 0.0, -0.35), -0.2, 1, inside=True)
        m.prop("lampe_huile", (-0.7, 0.0, -0.35), 0, 0.8, inside=True)
    shopfront(m, O, U, 2.15, 0.70, 2.3, 1.75, V.AZURE, goods=goods, shelf=False, awning=V.AZURE)
    step_stone(m, 5.35 - w / 2, 0.24, 1.5)
    m.joists((-w / 2, 0, 0.3), X, w, 3.12, 0.3, corbel=False)
    W = w + 0.3
    y0, y1 = 3.26, 5.75
    see = {0: [win(1.7, 0.75, "fen_a", V.AZURE, V.AZURE), hole(3.65, 0.12, 1.0, 2.1, 0, "door", tint=V.AZURE, glazed=True), win(5.6, 0.75, "fen_a", V.AZURE, V.AZURE)], 1: [win(2.2, 0.75, "fen_a", V.AZURE, V.AZURE, "a"), win(5.1, 0.75, "fen_a", V.AZURE, V.AZURE, "a")],
           3: [win(2.2, 0.75, "fen_a", V.AZURE, V.AZURE, "a"), win(5.1, 0.75, "fen_a", V.AZURE, V.AZURE, "a")], 2: [win(2.2, 0.75, "fen_a", V.AZURE, V.AZURE, "a"), win(5.1, 0.75, "fen_a", V.AZURE, V.AZURE, "a")]}
    frame_storey(m, W, W, y0, y1, see, (V.LIME, V.CHALK), V.UMBER, "cross", z0=0.3)
    m.balcony(-w / 2 + 0.2, w / 2 - 0.2, 3.38, 0.3, 1.2, "fer", gate=(2.2, 3.05))
    m.ladder((2.62, 0, 1.56), 3.38)
    # Loft of the birds: narrower, open arches, walkway all round.
    t, z = 5.0, 0.3 - W / 2
    y2 = 5.95
    m.rect_floor(-W / 2 - 0.55, W / 2 + 0.55, z - W / 2 - 0.55, z + W / 2 + 0.55, y2, 0.14, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER), side=(V.OAK, V.UMBER), surf="wall")
    e = W / 2 + 0.45
    for a, b in (((-e, -e), (e, -e)), ((e, -e), (e, e)), ((e, e), (0.9, e)), ((-0.1, e), (-e, e)), ((-e, e), (-e, -e))):
        m.railing((a[0], y2, z + a[1]), (b[0], y2, z + b[1]), "croix", V.UMBER)
    for k in range(4):
        with m.at((0, 0, z), k * math.pi / 2):
            m.joists((-W / 2, 0, W / 2 + 0.5), X, W, y2 - 0.24, 0.5, corbel=True)
    y3, h3 = y2 + 0.02, 2.5
    with m.at((0, 0, z + t / 2)):
        holes = {i: [hole(1.35, 0.55, 0.8, 1.35, 1.0), hole(3.65, 0.55, 0.8, 1.35, 1.0)] for i in range(4)}
        holes[0] = [hole(1.35, 0.55, 0.8, 1.35, 1.0), hole(3.6, 0.10, 0.95, 2.05, 0.4, "door", tint=V.AZURE)]
        frame_storey(m, t, t, y3, y3 + h3, holes, (V.LIME, V.ASHBLUE), V.UMBER, "plain")
        for O, U, l in m.sides(t, t):
            N = np.cross(U, UP)
            for x in (1.35, 3.65):
                p = O + U * x + UP * (y3 + 0.55) - N * 0.18
                with m.at(p, math.atan2(N[0], N[2])):
                    if not (abs(N[2] - 1) < 0.1 and x > 2):
                        m.wall(shapely.box(-0.42, 0, 0.42, 1.4), (0, 0, -0.45), X, UP, 0.02, (V.PAINT, V.INK), solid=False, rim=False)
                        m.cube((0, -0.03, 0.16), (1.0, 0.05, 0.52), V.OAK, V.UMBER, bevel=0.012, grain=0)
                        bird(m, (0.12, 0, 0.12), 0.4 * x, V.CHALK if x > 2 else V.ASHBLUE)
                        for e in (-0.32, 0.32):
                            m.tube([(e, 0, 0.02), (e, 1.2, 0.02)], 0.008, V.BRASS, sides=4)
        # Hipped roof: four slopes narrowing to a point.
        prof = Town.pitch(t / 2, 4.6, 0.75, 0.3, 0.2)
        for k in range(4):
            with m.at((0, 0, -t / 2), k * math.pi / 2):
                c = t / 2 + 0.75
                m.slope((0, y3 + h3, 0), X, 2 * c, Z, prof, (V.AZURE, V.NIGHT, V.PETROL), 0.0, clip=[(0, -c, c), (1, -0.03, 0.03)], pattern="losange")
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2
            for (r0, h0), (r1, h1) in zip(prof[:-1], prof[1:]):
                q = [vec(math.sin(a) * r * 1.414, y3 + h3 + h + 0.03, -t / 2 + math.cos(a) * r * 1.414) for r, h in ((r0, h0), (r1, h1))]
                l = np.linalg.norm(q[1] - q[0])
                for j in range(max(1, int(l / 0.36))):
                    s = (j + 0.5) / max(1, int(l / 0.36))
                    p = q[0] * (1 - s) + q[1] * s
                    m.beam(p - unit(q[1] - q[0]) * 0.19, p + unit(q[1] - q[0]) * 0.19 + UP * 0.012, 0.20, 0.07, V.AZURE if j % 4 else V.CREAM, V.LIME, bevel=0.03)
        # Semaphore on top: a mast, two arms, pulleys.
        c = vec(0, y3 + h3 + 4.5, -t / 2)
        m.turned(c, [(0.14, 0), (0.07, 0.15), (0.05, 2.1), (0.10, 2.16), (0.03, 2.3), (0.001, 2.45)], V.UMBER, V.OAK, 10)
        for s, a, tint in ((1, 0.75, V.MADDER), (-1, -0.25, V.SAFFRON)):
            u = vec(math.cos(a) * s, math.sin(a), 0)
            q = c + UP * 1.75
            m.beam(q, q + u * 1.05, 0.20, 0.035, tint, V.PAINT, up=Z, bevel=0.006)
            m.beam(q + u * 1.0, q + u * 1.35 + UP * 0.32, 0.17, 0.03, V.CHALK, V.PAINT, up=Z, bevel=0.006)
            m.tube([q + u * 0.95, c + UP * 0.2 + X * s * 0.2], 0.006, V.IRON, sides=3)
        m.note("anchors", p=c + UP * 0.4)
    m.note("marks", kind="vue_poste", p=vec(2.0, y2 + 0.02, -0.04), yaw=0.0)
    m.ladder((w / 2 - 0.85, 3.38, 0.34), y2 - 3.38, 0.0)
    m.sign((-0.2, 2.75, 0.05), 7, 0, 0.9, 1.5)
    m.lantern((0.95, 2.45, 0.04), 0, 0.45)
    m.prop("caisse_a", (3.0, 0, 0.7), 0.2, 0.9, 0.9)
    m.part("pot_c", (-3.0, 0, 0.75))
    m.finish(out, "poste")


def bird(m, p, yaw, tint, s=1.0):
    """Messenger bird, plump, folded wings; 28 cm."""
    with m.at(p, yaw):
        q = np.linspace(0, math.pi, 8)
        m.lathe(vec(0, 0.10, 0.0) * s, [(max(0.001, 0.062 * math.sin(a) ** 0.8) * s, (0.085 * (1 - math.cos(a))) * s) for a in q], V.LIME, tint, 9, axis=unit(vec(0, 0.75, 0.55)))
        m.lathe(vec(0, 0.205, 0.075) * s, [(max(0.001, 0.036 * math.sin(a)) * s, 0.036 * (1 - math.cos(a)) * s) for a in q], V.LIME, tint, 8)
        m.hexa([vec(x * k, y, z) * s for x in (-1, 1) for y in (0.236, 0.248) for z, k in ((0.10, 0.012), (0.140, 0.002))], V.LIME, V.ORANGE, 0.001)
        m.hexa([vec(x * k, y + z * -0.35, z) * s for x in (-1, 1) for y in (0.10, 0.112) for z, k in ((-0.20, 0.030), (-0.04, 0.045))], V.LIME, V.INK, 0.003)
        for e in (-1, 1):
            m.hexa([vec(e * (0.050 + 0.008 * k), y - z * 0.5, z) * s for k in (0, 1) for y in (0.10, 0.185) for z in (-0.12, 0.05)], V.LIME, V.SILVER, 0.006)
            m.turned(vec(e * 0.030, 0.246, 0.090) * s, [(0.007 * s, 0), (0.001, 0.004 * s)], V.SOOT, V.METAL, 6, axis=vec(e, 0, 0.3))
            m.tube([vec(e * 0.02, 0, 0.02) * s, vec(e * 0.022, 0.11, 0.01) * s], 0.004 * s, V.ORANGE, V.LIME, 4)


def taillerie(out):
    """La taillerie: built over the quay on an arcade, its great wheel in the canal, a crystal window above."""
    m = Town(109)
    w, d, G = 10.0, 7.6, 3.35
    reach = 6.05                    # from the shop front to the canal edge
    shell(m, w, d, G, {0: [hole(3.0, 0.62, 3.2, 2.0, 0.35), hole(7.3, FLOOR, 1.3, 2.4, 1.0, "door", tint=V.PLUM, glazed=True)], 1: [win(3.8, 1.0, "fen_b", V.PLUM, V.PLUM, "b")], 3: [win(3.8, 1.0, "fen_b", V.PLUM, V.PLUM, "b")],
                      2: [win(2.4, 1.0, "fen_b", V.PLUM, V.PLUM, "b"), hole(5.0, FLOOR, 1.1, 2.2, 0.5, "door", tint=V.PLUM, glazed=True), win(7.6, 1.0, "fen_b", V.PLUM, V.PLUM, "b")]}, stone=(V.RUBBLE, V.RAW))
    O, U = front(m, w, d)

    def goods(m, w, h, deep):
        r = m.rng
        for i in range(15):
            x, y = -w / 2 + 0.2 + (i % 5) * (w - 0.4) / 4, (0.0, h * 0.42 + 0.02, h * 0.72 + 0.02)[i // 5]
            gem(m, (x + r.uniform(-0.08, 0.08), y, -deep + 0.18 + (0.4 if i < 5 else 0)), r.uniform(0.07, 0.15) * (1.3 if i < 5 else 0.8), (V.PLUM, V.PETROL, V.MADDER, V.SAFFRON, V.CELADON)[i % 5])
    shopfront(m, O, U, 3.0, 0.62, 3.2, 2.0, V.PLUM, goods=goods, wall=V.INK)
    step_stone(m, 7.3 - w / 2, 0.24, 1.8)
    # Arcade: four stone piers on the canal side, segmental arches, joists overhead.
    n = 3
    poly = shapely.box(0, -4.6, w, G)
    for i in range(n):
        poly = poly.difference(opening((i + 0.5) * w / n, 0.0, w / n - 0.95, 2.75, 0.55))
    m.wall(poly, (-w / 2, 0, reach), X, UP, 0.7, (V.RUBBLE, V.RAW), (V.RUBBLE, V.RAW), inner="wall")
    for i in range(n):
        m.surround((-w / 2, 0, reach), X, (i + 0.5) * w / n, 0.0, w / n - 0.95, 2.75, 0.55, 0.04, 0.30, 0.5, sill=False)
    side = shapely.box(0, -0.7, reach - 0.35, G).difference(opening((reach - 0.35) / 2, 0.0, 3.8, 2.85, 0.75))
    for s in (-1, 1):
        if s > 0:
            m.wall(side, (w / 2, 0, reach - 0.35), -Z, UP, 0.55, (V.RUBBLE, V.RAW), (V.RUBBLE, V.RAW), inner="wall", rim=False)
            m.surround((w / 2, 0, reach - 0.35), -Z, (reach - 0.35) / 2, 0, 3.8, 2.85, 0.75, 0.05, 0.34, 0.6, sill=False)
        else:
            m.wall(side, (-w / 2, 0, 0), Z, UP, 0.55, (V.RUBBLE, V.RAW), (V.RUBBLE, V.RAW), inner="wall", rim=False)
            m.surround((-w / 2, 0, 0), Z, (reach - 0.35) / 2, 0, 3.8, 2.85, 0.75, 0.05, 0.34, 0.6, sill=False)
    for i in range(9):
        x = -w / 2 + 0.6 + i * (w - 1.2) / 8
        m.beam((x, G - 0.10, 0), (x, G - 0.10, reach - 0.5), 0.2, 0.24, V.UMBER)
    m.rect_floor(-w / 2 + 0.05, w / 2 - 0.05, 0, reach - 0.1, G + 0.08, 0.08, (V.PLANK, V.UMBER), (V.PLANK, V.UMBER), solid=False)
    for x in (-2.6, 2.6):
        m.part("lanterne", (x, G - 0.22, reach / 2)); m.lamp((x, G - 0.6, reach / 2), 1.2)
    # Great room above, all along.
    D = d + reach + 0.35
    y0, y1, rise = G + 0.12, 6.15, 4.9
    zf = reach + 0.35
    m.joists((-w / 2, 0, zf), X, w, G + 0.0, 0.35, corbel=False)
    frame_storey(m, w, D, y0, y1, {0: [win(1.4, 0.85, "fen_a", V.PLUM, V.PLUM), win(8.6, 0.85, "fen_a", V.PLUM, V.PLUM), *eyes(w, y0, y1, 1.9, 0.75)],
                                   1: [win(2.4, 0.85, "fen_b", V.PLUM, V.PLUM, "b"), win(5.4, 0.85, "fen_b", V.PLUM, V.PLUM, "a"), win(9.6, 0.85, "fen_b", V.PLUM, V.PLUM, "b")],
                                   3: [win(2.4, 0.85, "fen_b", V.PLUM, V.PLUM, "b"), win(6.4, 0.85, "fen_b", V.PLUM, V.PLUM, "a"), win(11.0, 0.85, "fen_b", V.PLUM, V.PLUM, "b")],
                                   2: [win(2.2, 0.85, "fen_a", V.PLUM, V.PLUM, "a"), win(5.0, 0.85, "fen_b", V.PLUM, V.PLUM), win(7.8, 0.85, "fen_a", V.PLUM, V.PLUM, "a"), *eyes(w, y0, y1, 1.9, 0.75)]},
                 (V.LIME, V.ROSE), V.UMBER, lambda k: "arc" if k % 2 else "cross", z0=zf, tops={0: gable_top(w, y1, rise), 2: gable_top(w, y1, rise)})
    gable_face(m, w, y1, rise, zf, tint=V.PLUM, spread=1.9, up=0.75, hoist=False, beams=False)
    with m.at((0, 0, zf - D), math.pi):
        gable_face(m, w, y1, rise, 0, tint=V.PLUM, spread=1.9, up=0.75, hoist=False)
    # Tall faceted window, five sides, like a cut stone.
    c = vec(0, 0, zf - 0.35)
    q = [vec(math.sin(a) * 1.45, 0, math.cos(a) * 1.05) for a in np.linspace(-math.pi / 2, math.pi / 2, 6)]
    for k, (a, b) in enumerate(zip(q[:-1], q[1:])):
        for lo, hi in ((y0 + 0.25, y1 + 0.15), (y1 + 0.15, y1 + 1.35)):
            p = [c + a + UP * lo, c + b + UP * lo, c + b * (0.60 if hi > y1 + 1 else 1) + UP * hi, c + a * (0.60 if hi > y1 + 1 else 1) + UP * hi]
            l = np.linalg.norm(b - a)
            m.quad(p, "stain", 0, 0, uv=np.array([[0.51 + 0.05 * k, -0.97], [0.56 + 0.05 * k, -0.97], [0.56 + 0.05 * k, -0.35 + 0.3 * (hi < y1 + 1)], [0.51 + 0.05 * k, -0.35 + 0.3 * (hi < y1 + 1)]]))
            m.beam(p[0], p[3], 0.07, 0.07, V.BRASS, V.METAL, jitter=0)
            m.beam(p[0], p[1], 0.07, 0.07, V.BRASS, V.METAL, jitter=0)
            m.beam(p[3], p[2], 0.07, 0.07, V.BRASS, V.METAL, jitter=0)
        m.quad([c + a + UP * (y0 - 0.02), c + b + UP * (y0 - 0.02), c + b + UP * (y0 + 0.25), c + a + UP * (y0 + 0.25)], "wall", V.PAINT, V.PLUM)
        t = c + UP * (y1 + 1.85)
        m.add([c + a * 0.62 + UP * (y1 + 1.33), c + b * 0.62 + UP * (y1 + 1.33), t], unit(np.cross(b - a, t - c - a)), [[0, 0], [0.5, 0], [0.25, 0.6]], V.METAL, [[0, 1, 2]], 0.5, V.COPPER, tan=b - a)
    m.lathe(c, [(0.10, y0 - 0.55), (0.55, y0 - 0.35), (1.30, y0 - 0.02)], V.METAL, V.COPPER, 16)
    m.spike(c + UP * (y1 + 1.80), 0.6)
    m.lamp(c + vec(0, y0 + 1.2, 0.9), 1.4)
    m.gable_roof(w, D, y1, rise, zf, "z", tint=(V.PLUM, V.INDIGO, V.HONEY), pattern="losange", sag=0.14)
    m.chimney((-3.0, 7.7, -5.0), 3.6)
    m.sign((w / 2 - 0.3, 3.0, 0.05), 5, 0, 0.95, 1.4)
    m.lantern((1.35, 2.6, 0.04), 0, 0.5)
    # Bearings of the wheel (the wheel itself turns: see village_quays.roue).
    m.beam((1.7, -0.30, reach - 0.2), (1.7, -0.30, reach + 1.0), 0.30, 0.30, V.UMBER)
    m.note("marks", kind="roue", p=vec(1.7, -0.30, reach + 0.12), yaw=0.0)
    for x in (1.35, 2.05):
        m.stone((x, -0.95, reach + 0.05), (0.42, 1.6, 0.55))
    m.finish(out, "taillerie")


def gem(m, p, s, tint):
    """Raw crystal cluster, cut flat: six-sided prisms with a point."""
    r = m.rng
    p = np.asarray(p, float)
    with m.into("wood"):
        for k in range(3):
            d = unit(vec(r.uniform(-0.45, 0.45), 1, r.uniform(-0.35, 0.35)))
            l, w = s * (2.1 - 0.5 * k), s * (0.42 - 0.07 * k)
            q = np.arange(7) * TAU / 6
            x = unit(np.cross(d, vec(0.2, 0.1, 0.97)))
            y = np.cross(d, x)
            ring = np.cos(q)[:, None] * x + np.sin(q)[:, None] * y
            o = p + vec(r.uniform(-0.3, 0.3), 0, r.uniform(-0.2, 0.2)) * s
            for i in range(6):
                a, b = ring[i] * w, ring[i + 1] * w
                n = unit(a + b)
                m.add([o + b, o + a, o + a + d * l * 0.72, o + b + d * l * 0.72], n, [[0, 0], [0.05, 0], [0.05, 0.1], [0, 0.1]], V.METAL, [[0, 1, 2], [0, 2, 3]], 0.9, tint, tan=a - b)
                m.add([o + b + d * l * 0.72, o + a + d * l * 0.72, o + d * l], unit(n + d * 0.8), [[0, 0], [0.05, 0], [0.02, 0.1]], V.METAL, [[0, 1, 2]], 0.9, tint, tan=a - b)


def etoiles(out):
    """Le cabinet des étoiles: a square base, an eight-sided room, a copper dome slit open for the telescope."""
    m = Town(110)
    w, G = 8.8, 3.3
    shell(m, w, w, G, {0: [hole(2.4, 0.62, 2.6, 1.95, 0.35), hole(6.3, FLOOR, 1.3, 2.45, 1.0, "door", tint=V.INDIGO, glazed=True)], 1: [win(2.6, 1.0, "fen_b", V.INDIGO, V.INDIGO, "b"), win(6.0, 1.0, "fen_b", V.INDIGO, V.INDIGO, "b")], 3: [win(2.6, 1.0, "fen_b", V.INDIGO, V.INDIGO, "b")], 2: [win(4.6, 1.0, "fen_b", V.INDIGO, V.INDIGO, "b"), win(7.2, 1.0, "fen_b", V.INDIGO, V.INDIGO, "b")]})
    O, U = front(m, w, w)

    def goods(m, w, h, deep):
        for i, x in enumerate((-0.8, 0.0, 0.8)):
            r = (0.17, 0.24, 0.15)[i]
            q = np.linspace(0, math.pi, 9)
            m.turned((x, 0, -0.5), [(0.12, 0), (0.03, 0.05), (0.02, 0.18)], V.BRASS, V.METAL, 10)
            m.lathe((x, 0.18, -0.5), [(max(0.001, r * math.sin(a)), r * (1 - math.cos(a))) for a in q], V.PAPER, V.RAW, 14)
            g = m.parts[m.target][-1]
            g["uv"] = np.stack([0.02 + np.tile(np.linspace(0, 1, 15), 9) * 0.21, 0.02 + np.repeat(np.linspace(0, 1, 9), 15) * 0.21 - 0.75], 1)
            t = np.linspace(0, TAU, 17)
            m.tube(np.stack([x + np.cos(t) * (r + 0.05), 0.18 + r + np.sin(t) * (r + 0.05) * 0.4, -0.5 + np.sin(t) * (r + 0.05) * 0.9], 1), 0.006, V.BRASS, sides=4)
        picture(m, (0, h * 0.62, -deep + 0.03), 0.9, 0.9, Z, (0, 4, 2, 2), V.BRASS)
    shopfront(m, O, U, 2.4, 0.62, 2.6, 1.95, V.INDIGO, goods=goods, shelf=False, wall=V.NIGHT)
    step_stone(m, 6.3 - w / 2, 0.24, 1.8)
    # Terrace on the base, parapet of salvaged iron; stairs come up behind, from the garden.
    y, z = G + 0.12, -w / 2
    m.rect_floor(-w / 2 - 0.18, w / 2 + 0.18, -w - 0.18, 0.18, y, 0.22, (V.STONE, V.RAW), (V.STONE, V.RAW), side=(V.STONE, V.RAW), surf="wall")
    for s in (-1, 1):
        for k in range(9):
            m.stone((s * (w / 2 + 0.06), G - 0.22, -0.5 - k * (w - 1.0) / 8), (0.26, 0.26, 0.2))
    for k in range(9):
        m.stone((-w / 2 + 0.5 + k * (w - 1.0) / 8, G - 0.22, 0.06), (0.2, 0.26, 0.26))
    e = w / 2 + 0.08
    for a, b in (((-2.75, e), (e, e)), ((e, e), (e, -e)), ((-e, e), (-e, -e)), ((-e, -e), (e - 2.05, -e))):       # open at x = -3.5: iron footbridge
        m.railing((a[0], y, z + a[1]), (b[0], y, z + b[1]), "fer")
    m.stairs((w / 2 - 0.98, -0.45, -w - 0.2 - 4.6), (w / 2 - 0.98, y, -w - 0.18), 1.92, 0, V.STONE, rail="fer", closed=True)
    # Eight-sided room.
    R, h = 3.15, 2.55
    q = [vec(math.sin(a) * R, 0, z + math.cos(a) * R) for a in (np.arange(9) + 0.5) * TAU / 8]
    l = np.linalg.norm(q[1] - q[0])
    for i in range(8):
        a, b = q[i + 1], q[i]                   # seen from outside, left to right
        U = unit(b - a)
        N = np.cross(U, UP)
        if N @ (a + b - 2 * vec(0, 0, z)) < 0:
            a, b, U = b, a, -U
            N = -N
        hs = [win(l / 2, 0.55, "arche_a", V.INDIGO)] if i != 3 else [hole(l / 2, 0.02, 1.0, 2.1, 0.6, "door", tint=V.INDIGO)]
        m.timber(a, U, l, y, y + h, hs, (V.LIME, V.ASHBLUE), V.UMBER, "plain")
        fit(m, a, U, hs[0], y, 0.09)
    m.lathe((0, 0, z), [(R - 0.25, y + h - 0.02), (R + 0.38, y + h - 0.02), (R + 0.42, y + h + 0.16), (R + 0.10, y + h + 0.22)], V.METAL, V.VERDIGRIS, 32)
    # Dome: copper gores, open along a slit towards the canal (+z).
    base = vec(0, y + h + 0.2, z)
    r = R + 0.02
    slit = 0.17
    lat = np.linspace(0, math.pi / 2, 9)
    gore = np.linspace(slit, TAU - slit, 25)
    A = np.array([[base + vec(math.sin(a) * math.cos(t) * r, math.sin(t) * r * 1.04, math.cos(a) * math.cos(t) * r) for a in gore] for t in lat])
    n = unit((A - base).reshape(-1, 3)).reshape(A.shape)
    m._grid(A, n, V.METAL, V.VERDIGRIS, 1)
    m._grid(A * 1.0 - n * 0.06, -n, V.METAL, V.COPPER, 1)
    for k in range(0, 25, 2):
        m.tube(A[:, k] + n[:, k] * 0.02, 0.028, V.VERDIGRIS if 0 < k < 24 else V.BRASS, sides=5)
    for i in range(len(A) - 1):
        for j in range(0, 24, 2):
            m.collide([[A[i, j], A[i, j + 2], A[i + 1, j + 2]], [A[i, j], A[i + 1, j + 2], A[i + 1, j]]])
    # Telescope of brass, looking out of the slit; lit from below.
    d = unit(vec(0.0, 0.62, 0.78))
    c = base + UP * 0.35 + Z * 0.2
    m.turned(c, [(0.20, -0.9), (0.24, -0.85), (0.24, 0.9), (0.30, 0.95), (0.30, 1.1), (0.34, 1.12), (0.34, 2.9), (0.40, 2.95), (0.40, 3.12), (0.33, 3.12), (0.31, 3.0), (0.001, 2.98)], V.BRASS, V.METAL, 18, axis=d)
    m.turned(c + d * 0.4 + UP * 0.38, [(0.05, -0.3), (0.05, 1.5), (0.07, 1.52), (0.07, 1.7)], V.COPPER, V.METAL, 10, axis=d)
    m.lamp(c + vec(0, 0.6, 1.2), 1.3)
    m.part("lanterne@dedans", c + vec(0.9, 1.5, 0.4))
    m.turned(base + UP * (r * 1.04 - 0.05), [(0.30, 0), (0.32, 0.08), (0.12, 0.2), (0.06, 0.5), (0.13, 0.6), (0.02, 0.75), (0.012, 1.3), (0.001, 1.35)], V.BRASS, V.METAL, 12)
    m.note("anchors", p=base + UP * (r + 0.6))
    m.note("marks", kind="vue_etoiles", p=vec(-3.3, y, -0.75), yaw=0.0)
    # Relic: an instrument left on the terrace, against the rail, by the head of the stairs.
    m.prop("gueridon", (w / 2 - 0.34, y, -w + 1.75), 0.7, 0.85, 0.9)
    m.prop("compas", (w / 2 - 0.34, y, -w + 1.75), 2.2, 1.7, on="gueridon")
    m.note("marks", kind="relique", p=vec(w / 2 - 0.34, y + 0.62, -w + 1.75), yaw=math.pi / 2, i=1)
    m.sign((w / 2 - 0.35, 3.0, 0.04), 9, 0, 0.95, 1.25)
    m.lantern((0.75, 2.55, 0.04), 0, 0.5)
    m.part("pot_a", (0.85, 0, 0.5)); m.part("pot_a", (3.35, 0, 0.5))
    for x, zz in ((-3.6, -0.55), (3.7, -0.55), (-3.7, -7.9)):
        m.part("pot_c", (x, y, zz))
    m.finish(out, "etoiles")


MODELS = {f.__name__: f for f in (cartes, simples, bibliotheque, veillee, marees, lutherie, forge, poste, taillerie, etoiles)}

if __name__ == "__main__":
    main(MODELS, sys.argv)
