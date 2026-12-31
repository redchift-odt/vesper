"""Le Terminus.   python chemin_terminus.py models <raw folder> [name ...]

Where line 7 gave up: a yellow tram asleep along its platform, a vine that has taken the pergola and then the tram, a
newspaper kiosk, the little station with its green onion roof. Somebody sleeps on the rear bench and has put their
shoes to dry. Ways up: the outside stairs of the station; the ladder at the back of the tram, its roof, then a plank.
Axes: x to the east, z to the south; the rails come from the east, the land falls to the west, towards the light.
"""
import math
import sys

import numpy as np
import shapely

import village_kit as V
from chemin_gestes import boite, manivelle, tableau
from chemin_kit import CELLS_ as S, Lieu, X, Z, bite, blob, ground
from ruinlib import UP, rot, unit, vec
from village_kit import TAU, main
from village_rooms import bench, boards, ceiling, counter, cushion, frame_storey, hearth, hole, jars, rug, shell, shelves, table, win

KEY = "terminus"
QUAY = 0.36                                      # height of the platform
TZ, TX, TL, TW = -1.62, -2.4, 9.2, 2.45          # the tram: axis, middle, length, width
SX, SZ, SW, SD = 5.8, 3.3, 5.6, 5.8              # the station: front (faces west), axis, width, depth
UPPER = 3.45
BX = -4.25                                       # middle of the board of departures


def g(x, z):
    return ground(KEY, x, z)


def gare(out):
    """The station: ticket hall in brick, the collector's room upstairs, a gallery that watches the sun go."""
    m = Lieu(901)
    r = m.rng
    see = dict(see=True)
    w, d, y1, y2 = SW, SD, UPPER, 5.85
    ix, iz0, iz1 = w / 2 - 0.42, -0.42, -d + 0.42
    with m.at((SX, 0, SZ), -math.pi / 2):        # local z looks west, local x goes south
        f = QUAY
        shell(m, w, d, y1 - 0.1, {0: [hole(2.05, f, 2.0, 2.45, 0.6, "door", tint=V.FIR, glazed=True, ajar=1.95), win(4.35, f + 0.85, "arche_a", V.FIR, see=True)],
                                 1: [win(1.7, f + 0.85, "fen_b", V.FIR, **see), win(4.2, f + 0.85, "fen_a", V.FIR, **see)],
                                 2: [win(2.8, f + 0.85, "fen_b", V.FIR, **see)], 3: [win(3.9, f + 0.85, "arche_a", V.FIR, see=True), win(1.9, f + 0.85, "arche_a", V.FIR, see=True)]},
              stone=(V.BRICK, V.RAW), inner=(V.LIME, V.CELADON), quoin=0)
        m.joists((-w / 2, 0, 0.0), X, w, y1 - 0.02, 0.28)
        frame_storey(m, w, d, y1, y2, {0: [hole(1.75, 0.04, 1.7, 2.1), win(4.2, 0.75, "fen_a", V.FIR, V.FIR, **see), bite(3.2, 1.5, 0.35, 0.45)], 1: [win(2.0, 0.75, "fen_a", V.FIR, V.FIR, **see), bite(4.6, 1.2, 0.5, 0.6)], 2: [win(2.8, 0.75, "fen_b", V.FIR, **see)], 3: [win(3.6, 0.75, "fen_a", V.FIR, **see), bite(1.2, 1.1, 0.4)]},
                     (V.LIME, V.CELADON), V.UMBER, "fan", inner=(V.LIME, V.CREAM))
        # An onion of green tiles, square at the eave, round at heart; a lantern of glass on top.
        with m.at((0, y2, -d / 2), math.pi / 4):
            k = math.sqrt(2)
            m.cone((0, 0, 0), [(3.65 * k, -0.28), (3.05 * k, 0.12), (2.72 * k, 0.80), (2.40 * k, 1.55), (1.85 * k, 2.20), (1.10 * k, 2.72), (0.62 * k, 3.15)], (V.VERDIGRIS, V.FIR, V.LEAFY), 4, "ecailles")
        c = vec(0, y2 + 3.1, -d / 2)
        m.cube(c + UP * 0.05, (1.05, 0.14, 1.05), V.OAK, V.UMBER)
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.beam(c + vec(sx * 0.42, 0, sz * 0.42), c + vec(sx * 0.42, 1.05, sz * 0.42), 0.09, 0.09, V.FIR, V.PAINT)
        for a in range(4):
            q = rot(UP, a * math.pi / 2)
            p = [c + q @ vec(sx * 0.38, y, 0.42) for sx, y in ((-1, 0.14), (1, 0.14), (1, 0.98), (-1, 0.98))]
            if a != 1:
                m.quad(p, "glass")
            m.beam(c + q @ vec(0, 0.1, 0.42), c + q @ vec(0, 1.0, 0.42), 0.04, 0.04, V.FIR, V.PAINT)
            m.beam(c + q @ vec(-0.42, 1.03, 0.42), c + q @ vec(0.42, 1.03, 0.42), 0.09, 0.09, V.FIR, V.PAINT)
        with m.at(c + UP * 1.05, math.pi / 4):
            m.cone((0, 0, 0), [(0.95, -0.05), (0.72, 0.12), (0.50, 0.50), (0.18, 0.92), (0.02, 1.20)], (V.VERDIGRIS, V.FIR), 4, "ecailles", solid=False)
        m.spike(c + UP * 2.2, 0.9)
        m.chimney((1.6, 7.0, -4.4), 2.7, smoke=False)
        # Gallery along the front, turning to meet the stairs on the south side.
        reach = 1.75
        m.balcony(-w / 2, w / 2 + 1.95, y1 + 0.02, 0.0, reach, "fer", V.UMBER, ends=(False, True))
        m.railing((-w / 2 + 0.05, y1 + 0.02, 0.05), (-w / 2 + 0.05, y1 + 0.02, 0.35), "fer", posts=False)
        xs = w / 2 + 1.0
        for x in (-w / 2 + 0.1, 0.0, w / 2 + 1.85):
            m.turned((x, QUAY - 0.05, reach - 0.12), [(0.15, 0), (0.15, 0.10), (0.09, 0.18), (0.075, 0.6), (0.06, 2.55), (0.11, 2.62), (0.14, 2.72), (0.14, 2.84)], V.FIR, V.PAINT, 12)
            m.collide_box(vec(x, 1.7, reach - 0.12), X, UP, Z, vec(0.09, 1.5, 0.09))
            for s in (-1, 1):
                if abs(x + s * 0.7) < w / 2 + 2.2:
                    t = np.linspace(0, math.pi / 2, 7)
                    m.tube(np.stack([x + s * (0.06 + 0.62 * np.sin(t)), 2.45 + 0.72 * (1 - np.cos(t)), 0 * t + reach - 0.12], 1), 0.020, V.IRON)
        m.rect_floor(w / 2 + 0.05, w / 2 + 1.95, -0.75, 0.02, y1 + 0.02, 0.10, (V.OAK, V.UMBER), (V.PLANK, V.UMBER))
        m.stairs((xs, 0.02, -5.15), (xs, y1 + 0.02, -0.72), 1.78, V.UMBER, rail="fer", side=(1,))
        for z in (-0.72,):
            m.beam((w / 2 + 1.9, 0, z), (w / 2 + 1.9, y1 - 0.08, z), 0.14, 0.14, V.UMBER, solid=True)
        # Name boards, clock between the windows.
        for s, x in ((1, -0.2),):
            m.cube((x, y1 - 0.42 + 0.02, reach + 0.03), (2.7, 0.66, 0.05), V.METAL, V.IRON, bevel=0.006)
            m.ecrit((x, y1 - 0.40, reach + 0.057), 2.6, 0.65, Z, S["terminus"])
        # ------------------------------------------------------------ ticket hall
        m.rect_floor(-ix, ix, iz1, iz0, f, 0.4, (V.FAN, V.RAW), surf="wood")
        ceiling(m, -ix, ix, iz1, iz0, y1 - 0.16, big=False)
        with m.at((0.9, f, -3.75), 0.0):
            counter(m, 2.6, 1.05, 0.55, V.FIR)
        with m.into("wood"):                     # brass bars of the ticket window
            for x in np.arange(-0.28, 2.1, 0.13):
                m.tube([(x, f + 1.05, -3.70), (x, f + 1.95, -3.70)], 0.009, V.BRASS, sides=5)
            m.beam((-0.38, f + 1.98, -3.70), (2.2, f + 1.98, -3.70), 0.09, 0.10, V.FIR, V.PAINT)
            m.beam((-0.38, f, -3.70), (-0.38, f + 2.0, -3.70), 0.09, 0.09, V.FIR, V.PAINT)
        for cell, x, wd, h, n, z in (("horaires", -ix + 0.012, 1.0, 1.5, X, -1.35),):
            pass
        m.ecrit((ix - 0.014, f + 1.55, -3.05), 1.04, 1.56, -X, S["ligne"], inside=True)
        bench(m, 1.9, (-1.15, f, iz1 + 0.32), 0.0, V.UMBER, "wood", True)
        with m.at((ix, f, -1.3), -math.pi / 2):
            bench(m, 1.3, (0, 0, 0.30), back=True)
        m.prop("horloge", (-ix + 0.32, f, -4.7), math.pi / 2, 1.0, 0.7, inside=True)
        for name, x, z, a, s, q in (("coffre_bas", 1.6, iz1 + 0.45, 0.0, 0.9, 0.7), ("tabouret_haut", 0.7, -4.55, 0.4, 1.0, 0.4)):
            m.prop(name, (x, f, z), a, s, q, inside=True)
        m.weeds((-1.0, f, -2.2), 1.4, 1.5, 12, ("fern", "celandine", "empodium", "clover"), 0.35, 0.7)
        m.grow("recolte", (-1.6, f + 0.02, -3.4), sort="metal", item="cuivre_rouille")
        m.grow("but", (-0.6, f, -1.7), name="salle d'attente")
        # ------------------------------------------------------------ the collector's room
        m.rect_floor(-ix - 0.2, ix + 0.2, iz1 - 0.2, -0.12, y1, 0.12, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER), surf="wood")
        ceiling(m, -ix - 0.2, ix + 0.2, iz1 - 0.2, -0.15, y2 - 0.03, holes=((0.4, 2.0, -4.6, -3.0),), big=False)
        with m.at((-ix - 0.15, y1, -3.8), math.pi / 2):
            shelves(m, 1.9, 1.9, 4, things=0.5, full=0.55)
        table(m, 1.5, 0.8, 0.77, V.UMBER, (1.5, y1, -1.7), 0.05)
        m.prop("compas", (1.3, y1 + 0.77, -1.7), 0.5, 1.0, inside=True); m.prop("bougeoir", (2.05, y1 + 0.77, -1.5), 0.2, 1.0, inside=True)
        m.ecrit((1.72, y1 + 0.783, -1.95), 0.34, 0.34, UP, S["journal"], up=vec(0.2, 0, -1), inside=True)
        m.prop("chaise_paille", (1.4, y1, -2.6), 0.1, 1.0, 0.5, inside=True)
        m.prop("armoire", (0.2, y1, iz1 + 0.12), 0.0, 0.95, 0.8, inside=True)
        m.ecrit((ix + 0.17, y1 + 1.35, -3.25), 0.85, 0.85, -X, S["cartes"], inside=True)
        # His cap on its hook, his whistle.
        m.turned((-1.2, y1 + 1.62, iz1 - 0.08), [(0.001, 0.0), (0.09, 0.0), (0.115, 0.03), (0.12, 0.09), (0.06, 0.12), (0.001, 0.12)], V.NIGHT, V.FELT, 14, axis=unit(vec(0, 0.3, 1)))
        m.weeds((1.2, y1, -3.8), 0.9, 0.8, 9, ("fern", "sorrel", "empodium"), 0.4, 0.7)
        m.grow("recolte", (-0.7, y1 + 0.02, -4.4), sort="herb", item="herbe_soin")
        m.grow("but", (-0.6, y1, -1.8), name="chambre du receveur")
        m.grow("vue", (-1.6, y1 + 0.05, 1.0), name="La galerie du Terminus")
        m.part("salon_jardin", (0, 0, 0)) if False else None
        with m.at((-2.0, y1 + 0.03, 0.42), 0.35):
            m.prop("berceuse", (0, 0, 0), 0.0, 1.0, 0.4)
        # ------------------------------------------------------------ what climbs
        m.ivy((0.6, 2.4, -d - 0.02), -Z, 3.6, 5.2)
        m.ivy((-w / 2 - 0.02, 1.9, -4.6), -X, 2.0, 4.0)
        m.ivy((w / 2 + 0.02, 1.5, -5.0), X, 1.4, 3.0)
        for i in range(4):
            m.part("glycine", (-2.1 + i * 1.35, y1 - 0.12, reach + 0.02), 0.03 * i, 0, 1.15)
        m.grow("rideau", (w / 2 + 1.2, y1 - 0.05, reach + 0.06), n=Z, w=1.4, h=1.5)
        m.grow("toit", (1.7, y2 + 0.10, 0.15), w=1.3, d=0.4, yaw=-math.pi / 2, rich=0.8)
        m.note("anchors", p=vec(0, y2 + 4.4, -d / 2))
        m.note("anchors", p=vec(0, y1 + 1.2, reach))
    m.finish(out, "gare", 40)


def tram(out):
    """Number 7, yellow and cream, its windows full of leaves. Nose to the west."""
    m = Lieu(902)
    r = m.rng
    L, w, y0, y1, y2 = TL, TW, 0.78, 1.72, 2.98
    low, high, trim = V.SAFFRON, V.CREAM, V.FIR
    fl = y0 - 0.12
    n = 8
    zs = np.linspace(-L / 2, L / 2, n + 1)
    door = (3, 5)                                # bays left open on the platform side
    with m.at((TX, 0, TZ), -math.pi / 2):        # local z = west, local x = south (the platform)
        for s in (-1, 1):
            x = s * w / 2
            U = vec(0, 0, -s)
            at = lambda z: L / 2 - s * z if False else (L / 2 - z if s > 0 else z + L / 2)
            for lo, hi, tint in ((y0 - 0.38, y0 + 0.10, trim), (y0 + 0.10, y1 - 0.06, low), (y2 - 0.10, y2 + 0.24, trim)):
                q = shapely.box(0, lo, L, hi)
                if s > 0 and lo < y1:
                    a, b = sorted((at(zs[door[0]]), at(zs[door[1]])))
                    q = q.difference(shapely.box(a + 0.02, fl if lo > 0.5 else lo + 0.26, b - 0.02, hi + 1))
                m.wall(q, (x, 0, s * L / 2), U, UP, 0.06, (V.PAINT, tint), (V.PAINT, high), solid=False, inner="wall")
            for i in range(n):
                gap = s > 0 and door[0] <= i < door[1]
                if not gap:
                    m.collide_box(vec(x, 1.15, (zs[i] + zs[i + 1]) / 2), X, UP, Z, vec(0.05, 0.62, L / n / 2))
                    m.collide_box(vec(x, 2.3, (zs[i] + zs[i + 1]) / 2), X, UP, Z, vec(0.03, 0.7, L / n / 2))
                    for y in (y0 + 0.10, y1 - 0.06):
                        m.beam((x + s * 0.02, y, zs[i]), (x + s * 0.02, y, zs[i + 1]), 0.05, 0.06, V.BRASS, V.METAL, jitter=0)
                    if (i * 3 + (s > 0)) % 7 != 2:
                        p = [(x, y1, zs[i]), (x, y1, zs[i + 1]), (x, y2 - 0.08, zs[i + 1]), (x, y2 - 0.08, zs[i])]
                        m.quad(p if s < 0 else [p[1], p[0], p[3], p[2]], "glass")
                    m.beam((x, y2 - 0.42, zs[i]), (x, y2 - 0.42, zs[i + 1]), 0.04, 0.045, trim, V.PAINT, jitter=0)
            for i, z in enumerate(zs):
                if not (s > 0 and i == door[0] + 1):
                    m.beam((x, (y1 if not (s > 0 and i in door) else fl) - 0.1, z), (x, y2, z), 0.10, 0.09, trim, V.PAINT, jitter=0)
            z = 2.9 if s > 0 else 0.6
            m.ecrit((x + s * 0.036, y0 + 0.50, z), 0.56, 0.56, X * s, S["sept"])
            m.ecrit((x + s * 0.036, y2 + 0.07, -2.4 * s), 1.45, 0.272, X * s, S["girouette"])
            for z in (-2.9, -1.75, 1.75, 2.9):
                m.turned((x - s * 0.10, 0.34, z), [(0.001, -0.06), (0.34, -0.06), (0.38, -0.04), (0.34, 0.05), (0.001, 0.06)], V.IRON, V.METAL, 18, axis=X)
            for z in (-2.3, 2.3):
                m.cube((x - s * 0.02, 0.44, z), (0.12, 0.20, 1.75), V.METAL, V.IRON, bevel=0.02)
        # Rounded ends, three windows each.
        for s in (-1, 1):
            t = np.linspace(-1, 1, 7)
            C = [vec(a * w / 2, 0, s * (L / 2 + 0.62 * (1 - abs(a) ** 2.4))) for a in t]
            for a, b in zip(C[:-1], C[1:]):
                for lo, hi, tint in ((y0 - 0.38, y0 + 0.10, trim), (y0 + 0.10, y1 - 0.06, low), (y2 - 0.10, y2 + 0.24, trim)):
                    p = [a + UP * lo, b + UP * lo, b + UP * hi, a + UP * hi]
                    m.quad(p if s > 0 else [p[1], p[0], p[3], p[2]], "wall", V.PAINT, tint)
                    m.quad([p[1], p[0], p[3], p[2]] if s > 0 else p, "wall", V.PAINT, high)
                p = [a + UP * y1, b + UP * y1, b + UP * (y2 - 0.1), a + UP * (y2 - 0.1)]
                m.quad(p if s > 0 else [p[1], p[0], p[3], p[2]], "glass")
                m.beam(a + UP * (y1 - 0.06), b + UP * (y1 - 0.06), 0.06, 0.07, V.BRASS, V.METAL, jitter=0)
            for a in (C[2], C[4]):
                m.beam(a + UP * (y1 - 0.06), a + UP * y2, 0.09, 0.09, trim, V.PAINT, jitter=0)
            m.collide_box(vec(0, 1.8, s * (L / 2 + 0.34)), X, UP, Z, vec(w / 2 - 0.15, 1.3, 0.2))
            m.beam((-0.95, 0.52, s * (L / 2 + 0.66)), (0.95, 0.52, s * (L / 2 + 0.66)), 0.12, 0.14, V.IRON, V.METAL)
        nose = L / 2 + 0.62
        m.turned((0, y0 + 0.50, nose - 0.02), [(0.17, 0), (0.19, 0.05), (0.15, 0.10)], V.BRASS, V.METAL, 14, axis=Z)
        m.disc((0, y0 + 0.50, nose + 0.06), 0.15, Z, V.METAL, V.CHALK, 14)
        m.cube((0, y2 + 0.42, nose - 0.35), (1.62, 0.36, 0.10), V.METAL, V.IRON, bevel=0.01)
        m.ecrit((0, y2 + 0.42, nose - 0.295), 1.55, 0.29, Z, S["girouette"])
        # Roof: boards on ribs, tarred canvas, a hole where the vine came down.
        arc = np.linspace(-math.pi / 2, math.pi / 2, 9)
        roof = lambda a, z, d=0.0: vec(math.sin(a) * (w / 2 + 0.08 - d), y2 + 0.22 + (0.42 - d) * math.cos(a), z)
        zz = np.linspace(-L / 2 - 0.42, L / 2 + 0.42, 15)
        for i in range(14):
            for k, (a, b) in enumerate(zip(arc[:-1], arc[1:])):
                if (i, k) in ((9, 5), (9, 6), (10, 5), (10, 4), (8, 5)):
                    continue
                p = [roof(b, zz[i]), roof(a, zz[i]), roof(a, zz[i + 1]), roof(b, zz[i + 1])]
                m.quad(p[::-1], "wall", V.FELT, V.FIR)
                q = [roof(b, zz[i], 0.05), roof(a, zz[i], 0.05), roof(a, zz[i + 1], 0.05), roof(b, zz[i + 1], 0.05)]
                m.quad(q, "wall", V.PLANK, V.HONEY)
                m.collide([[p[0], p[1], p[2]], [p[0], p[2], p[3]]])
        for z in np.linspace(-L / 2, L / 2, 9):
            for a, b in zip(arc[:-1], arc[1:]):
                m.beam(roof(a, z, 0.08), roof(b, z, 0.08), 0.06, 0.06, V.UMBER, jitter=0)
        for s in (-1, 1):                        # gutters, brass handrail
            m.beam((s * (w / 2 + 0.10), y2 + 0.20, -L / 2 - 0.42), (s * (w / 2 + 0.10), y2 + 0.20, L / 2 + 0.42), 0.07, 0.07, trim, V.PAINT, jitter=0)
            m.tube([(s * 0.62, y2 - 0.02, -L / 2 + 0.3), (s * 0.62, y2 - 0.02, L / 2 - 0.3)], 0.014, V.BRASS)
            for k in range(9):
                z = -L / 2 + 0.7 + k * 0.95
                if r.random() < 0.7:
                    m.tube([(s * 0.62, y2 - 0.02, z), (s * 0.62, y2 - 0.26, z)], 0.010, V.UMBER, V.LEATHER, 4)
                    a = np.linspace(0, TAU, 9)
                    m.tube(np.stack([0 * a + s * 0.62, y2 - 0.32 + 0.06 * np.sin(a), z + 0.06 * np.cos(a)], 1), 0.009, V.BRASS, sides=4)
        # Trolley pole, tired.
        b = vec(0, y2 + 0.66, -0.6)
        m.cube(b, (0.7, 0.10, 1.1), V.METAL, V.IRON, bevel=0.02)
        m.tube([b + vec(0, 0.05, 0.3), b + vec(0.1, 0.35, 0.0), b + vec(0.55, 1.30, -3.0)], 0.028, V.IRON)
        m.turned(b + vec(0.55, 1.30, -3.0), [(0.001, 0), (0.07, 0.02), (0.05, 0.05), (0.07, 0.08), (0.001, 0.10)], V.BRASS, V.METAL, 10, axis=X)
        # Floor, seats along the walls, driver's stand.
        m.rect_floor(-w / 2 + 0.03, w / 2 - 0.03, -L / 2 - 0.2, L / 2 + 0.25, fl, 0.10, (V.PLANK, V.SILVER), (V.PLANK, V.UMBER))
        m.cube((w / 2 + 0.16, QUAY + 0.08, 0.0), (0.42, 0.10, 2.1), V.OAK, V.UMBER, bevel=0.015, solid=True)
        for s, a, b in ((-1, -2.35, 3.6), (1, 1.35, 3.6), (1, -2.35, -1.35)):
            x = s * (w / 2 - 0.34)
            c = (a + b) / 2
            for k in range(5):
                m.beam((x - s * 0.02 + (k - 2) * 0.10, fl + 0.45, a), (x - s * 0.02 + (k - 2) * 0.10, fl + 0.45, b), 0.085, 0.03, V.HONEY)
            for k in range(3):
                m.beam((x + s * 0.24, fl + 0.62 + k * 0.13, a), (x + s * 0.24, fl + 0.62 + k * 0.13, b), 0.03, 0.10, V.HONEY)
            for z in np.linspace(a + 0.15, b - 0.15, max(2, round((b - a) / 1.3))):
                m.tube([(x - s * 0.18, fl, z), (x - s * 0.16, fl + 0.42, z), (x + s * 0.22, fl + 0.42, z), (x + s * 0.26, fl + 0.95, z)], 0.017, V.IRON)
            m.collide_box(vec(x, fl + 0.24, c), X, UP, Z, vec(0.26, 0.22, (b - a) / 2))
        m.turned((-0.35, fl, L / 2 - 0.1), [(0.16, 0), (0.14, 0.06), (0.11, 0.10), (0.11, 0.85), (0.17, 0.88), (0.17, 0.98), (0.001, 1.0)], V.IRON, V.METAL, 14)
        m.tube([(-0.35, fl + 1.02, L / 2 - 0.1), (-0.12, fl + 1.05, L / 2 - 0.22)], 0.018, V.BRASS)
        m.turned((-0.12, fl + 1.02, L / 2 - 0.22), [(0.02, 0), (0.028, 0.05), (0.022, 0.11), (0.001, 0.13)], V.HONEY, V.OAK, 8)
        # ------------------------------------------------------------ the bed on the rear bench
        z = -L / 2 + 0.62
        m.cube((0, fl + 0.24, z), (2.20, 0.44, 1.25), V.OAK, V.UMBER, bevel=0.02, solid=True)
        m.cube((0, fl + 0.53, z), (2.14, 0.16, 1.20), V.LINEN, V.FLAX, bevel=0.06)
        m.quilt(-0.60, 1.06, z - 0.55, z + 0.62, fl + 0.625, 0.36)
        cushion(m, (-0.86, fl + 0.68, z - 0.05), (0.40, 0.15, 0.72), V.LINEN, V.CHALK, "wall")
        m.ecrit((0.35, fl + 0.668, z + 0.05), 0.30, 0.20, UP, S["poeme"], up=vec(0.35, 0, 1), inside=False)
        m.grow("relique", (0.35, fl + 0.72, z + 0.45), id="mot", title="Mot du dernier voyageur", text="« Le dernier tram n’est pas en retard, il attend que l’herbe ait fini de monter. Moi non plus, je ne suis pas en retard. J’ai mis mes chaussures à sécher. »")
        for s in (-1, 1):                        # the shoes, hung by their laces
            c = vec(-0.62, y2 - 0.62, -2.62 + s * 0.09)
            m.tube([c + UP * 0.14, c + vec(0, 0.60, -s * 0.09)], 0.004, V.FLAX, V.LINEN, 3)
            m.cube(c, (0.10, 0.10, 0.27), V.LEATHER, V.RUST, y=unit(vec(0.1, 1, 0.5)), bevel=0.035)
            m.lathe(c + vec(0, 0.03, -0.08), [(0.05, 0), (0.055, 0.12), (0.045, 0.12), (0.04, 0.02)], V.LEATHER, V.RUST, 9)
        m.part("lanterne@dedans", (0.62, y2 - 0.02, -2.9), 0.4, 0, 0.8)
        m.lamp((0.62, y2 - 0.32, -2.9), 2.1, True)
        m.lamp((0.62, y2 - 0.32, -2.9), 2.0)
        m.lamp((0.9, 2.0, -1.0), 1.2)
        for name, x, z, a, s in (("bouteilles", -0.86, -1.9, 0.3, 0.7), ("pomme", -0.80, -1.45, 0.4, 1.0), ("ukulele", 0.90, -1.85, 0.2, 0.9)):
            m.prop(name, (x, fl + 0.47, z), a, s)
        # What came in by itself.
        for z, k in ((0.9, 0), (2.0, 1), (3.0, 2)):
            m.part("vigne", (-0.55 + 0.2 * k, y2 - 0.02, z), k * 1.3, 0, 0.8)
        for z in (1.6, 2.4):
            m.part("glycine", (0.5, y2 + 0.1, z), 0.6, 0, 0.8)
        m.weeds((0.0, fl, 1.6), 0.6, 1.9, 14, ("fern", "clover", "sorrel", "empodium"), 0.35, 0.7)
        m.grow("recolte", (0.2, fl + 0.02, 3.1), sort="mushroom", item="champignon_bleu")
        m.grow("but", (0.0, fl, 0.0), name="tramway")
        m.ladder((-0.55, 0.0, -L / 2 - 0.95), y2 + 0.45, math.pi, 0.5)
        m.ivy((-w / 2 - 0.05, 1.5, -1.0), -X, 5.6, 2.8)
        m.ivy((0.75, 1.0, L / 2 + 0.55), Z, 0.7, 1.7)
        for x, z, a, b in ((-0.35, 1.8, 1.7, 3.6), (0.3, -3.3, 1.3, 1.8)):
            m.grow("couverture", (x, y2 + 0.60, z), w=a, d=b, yaw=-math.pi / 2)
        m.grow("rideau", (-w / 2 - 0.12, y2 + 0.18, 2.0), n=-X, w=3.2, h=1.6)
        m.note("anchors", p=vec(0, y2 + 0.8, 1.5))
    m.finish(out, "tram", 40)


def quai(out):
    """The platform and its pergola, the timetable, the sign, the rails that go on without a train."""
    m = Lieu(903)
    r = m.rng
    x0, x1, z0, z1 = -8.6, SX - 0.02, -0.28, 3.75
    y = QUAY
    m.paving(shapely.union_all([shapely.box(x0, -z1, x1, -z0), shapely.box(3.2, -6.4, x1, -3.0)]), V.FAN, V.RAW, y, 6, 31, None, (0.12, 0.35))
    m.rect_floor(x0, x1, z0, z1, y - 0.05, 0.4, (V.STONE, V.RAW), None)
    m.course((x0, y / 2 - 0.02, z0 + 0.10), (x1, y / 2 - 0.02, z0 + 0.10), y + 0.08, 0.42)
    m.course((x0 + 0.1, y / 2 - 0.02, z1 - 0.1), (3.1, y / 2 - 0.02, z1 - 0.1), y + 0.06, 0.36)
    m.course((x0 + 0.1, y / 2 - 0.02, z0 + 0.3), (x0 + 0.1, y / 2 - 0.02, z1 - 0.2), y + 0.06, 0.36)
    for k, (s, h) in enumerate(((0.35, 0.18), )):
        m.stone((-3.0, h / 2, z1 + 0.25), (2.4, h, 0.55), solid=True)
    # The path people wore between the kiosk, the platform and the road.
    path = shapely.union_all([blob(px, -pz, rx, rz, 60 + i) for i, (px, pz, rx, rz) in enumerate(((-3.0, 4.6, 1.7, 0.8), (-1.8, 6.0, 1.3, 1.2), (-3.4, 9.9, 1.9, 0.9), (-0.7, 7.6, 1.3, 1.2), (0.6, 9.1, 1.3, 1.1), (2.0, 10.6, 1.3, 1.1), (3.0, 12.0, 1.3, 1.1), (-2.0, 8.9, 1.3, 1.1), (3.6, 7.0, 1.5, 1.0), (2.0, 7.4, 1.4, 0.8)))])
    m.paving(path, V.FAN, V.RAW, 0.045, 16, 33, None, (0.12, 0.42))
    m.weeds((0.2, 0.03, 8.2), 4.6, 3.6, 44, ("dandelion", "clover", "daisy", "sorrel", "empodium"), 0.35, 0.7)
    # Pergola: iron columns, wooden rafters, and the vine that eats from both.
    top = 3.25
    xs = np.linspace(-7.9, 3.0, 5)
    for x in xs:
        for z in (0.35, 3.25):
            m.turned((x, y, z), [(0.14, 0), (0.14, 0.10), (0.08, 0.18), (0.065, 0.5), (0.05, 2.35), (0.09, 2.42), (0.12, 2.52), (0.12, 2.64)], V.FIR, V.PAINT, 12)
            m.collide_box(vec(x, y + 1.3, z), X, UP, Z, vec(0.08, 1.3, 0.08))
            for s in (-1, 1):
                if xs[0] - 0.1 < x + s * 0.6 < xs[-1] + 0.1:
                    t = np.linspace(0, math.pi / 2, 7)
                    m.tube(np.stack([x + s * (0.05 + 0.60 * np.sin(t)), 2.35 + 0.62 * (1 - np.cos(t)) + 0.0, 0 * t + z], 1), 0.018, V.IRON)
    for z in (0.35, 3.25):
        m.beam((xs[0] - 0.5, top - 0.17, z), (xs[-1] + 0.5, top - 0.17, z), 0.13, 0.16, V.UMBER)
    for k, x in enumerate(np.arange(xs[0] - 0.35, xs[-1] + 0.5, 0.62)):
        if k in (2, 17):                          # clear of the board and of the timetables
            m.beam((x, top, 1.3), (x + 0.15, top - 0.9, 3.9), 0.09, 0.12, V.SILVER)          # the ones that let go
        else:
            m.beam((x, top, -0.35), (x, top, 3.95), 0.09, 0.13, V.UMBER)
    for i in range(12):
        for j in range(4):
            if r.random() < 0.90:
                m.part("vigne", (-8.0 + i * 0.99 + r.uniform(-0.12, 0.12), top + 0.13 + r.uniform(0, 0.10), 0.05 + j * 1.08 + r.uniform(-0.1, 0.1)), r.integers(0, 4) * math.pi / 2 + r.uniform(-0.2, 0.2), 0, r.uniform(1.1, 1.35))
    for i in range(6):                           # and jumps on to the roof of the tram
        m.part("vigne", (-5.8 + i * 1.05 + r.uniform(-0.1, 0.1), 3.50 + r.uniform(0, 0.05), -0.75 - 0.3 * (i % 2)), i * 1.7, 0, 1.15)
    for x, z in ((xs[0], 3.25), (xs[2], 0.35), (xs[3], 3.25)):         # its trunks
        t = np.linspace(0, 1, 22)
        a = t * TAU * 1.6 + x
        m.tube(np.stack([x + np.cos(a) * (0.13 + 0.03 * np.sin(t * 9)), y - 0.2 + t * 3.0, z + np.sin(a) * 0.13], 1), 0.050, V.UMBER, V.OAK, 7, 0.55)
    for x in (-6.6, -1.2, 1.7):
        m.grow("rideau", (x, top + 0.05, 3.95), n=Z, w=1.5, h=1.2)
    # Timetable and map of the line, back to back with nobody.
    for x, cell in ((-0.35, "horaires"), (1.25, "ligne")):
        c = vec(x, y + 1.62, 3.28)
        for s in (-1, 1):
            m.beam(c + vec(s * 0.60, -1.62, 0), c + vec(s * 0.60, 0.98, 0), 0.07, 0.07, V.FIR, V.PAINT)
        m.cube(c, (1.20, 1.80, 0.05), V.METAL, V.IRON, bevel=0.008)
        for s in (-1, 1):
            m.ecrit(c + Z * s * 0.03, 1.14, 1.71, Z * s, S[cell])
        m.collide_box(c, X, UP, Z, vec(0.62, 1.5, 0.05))
        t = np.linspace(-1, 1, 9)
        m.tube(np.stack([c[0] + t * 0.60, c[1] + 0.98 + 0.22 * (1 - t * t), 0 * t + c[2]], 1), 0.018, V.IRON)
    bench(m, 1.8, (-5.6, y, 2.95), math.pi, V.SILVER, "wall", True)
    bench(m, 1.8, (-2.9, y, 2.95), math.pi, V.SILVER, "wall", True)
    with m.at((-3.3, y, 2.75)):                  # a suitcase that missed the last one
        m.cube((-1.05, 0.22, -0.35), (0.62, 0.42, 0.20), V.LEATHER, V.UMBER, x=vec(1, 0, 0.3), bevel=0.03)
        for e in (-0.18, 0.18):
            m.cube((-1.05 + e, 0.22, -0.35 + e * 0.3), (0.04, 0.43, 0.21), V.LEATHER, V.SOOT, x=vec(1, 0, 0.3), bevel=0.004, plain=True)
    # The board of departures under the pergola, its crank within reach of the path.
    tableau(m, (BX, y + 2.10, 3.44), 0.0)
    boite(m, (BX + 1.62, y + 1.16, 3.36), 0.0)
    c = vec(BX + 1.62, y, 3.24)
    m.beam(c, c + UP * 0.98, 0.09, 0.09, V.FIR, V.PAINT, solid=True)
    m.tube([c + vec(-0.10, 1.45, 0), c + vec(-0.10, 1.75, 0), c + vec(-0.22, 1.80, 0.02)], 0.014, V.COPPER, sides=7)
    m.grow("tableau", (BX, y + 2.10, 3.452), yaw=0.0)
    m.grow("geste", (BX + 1.62, y + 1.0, 3.62), name="tableau")
    # Mast: the seven, the name, a clock face without hands.
    c = vec(-8.1, 0, 4.5)
    m.turned(c, [(0.24, 0), (0.24, 0.12), (0.14, 0.24), (0.10, 0.9), (0.075, 1.2), (0.06, 6.0), (0.10, 6.05), (0.04, 6.15), (0.06, 6.3), (0.001, 6.55)], V.FIR, V.PAINT, 12)
    m.collide_box(c + UP * 3, X, UP, Z, vec(0.12, 3, 0.12))
    with m.at(c, 0.75):
        m.turned((0, 5.25, -0.05), [(0.62, 0), (0.66, 0.02), (0.66, 0.08), (0.62, 0.10)], V.BRASS, V.METAL, 28, axis=Z)
        for s in (-1, 1):
            m.disc((0, 5.25, s * 0.052), 0.62, Z * s, V.PAINT, V.SAFFRON, 28)
            m.ecrit((0, 5.25, s * 0.056), 0.82, 0.82, Z * s, S["sept"])
            m.ecrit((0, 4.22, s * 0.072), 2.0, 0.50, Z * s, S["terminus"])
        m.cube((0, 4.22, 0), (2.10, 0.56, 0.13), V.METAL, V.IRON, bevel=0.008)
    m.ivy(c + vec(0, 1.0, 0.12), Z, 0.5, 2.0)
    m.note("anchors", p=c + UP * 5.9)
    # Rails: bright in memory only, swallowed little by little.
    for s in (-1, 1):
        z = TZ + s * 0.72
        xx = np.linspace(-9.2, 15.4, 26)
        P = [vec(x, max(0.055, g(x, z) + 0.06) - 0.10 * max(0, (x - 9) / 6), z) for x in xx]
        for a, b in zip(P[:-1], P[1:]):
            m.beam(a, b + unit(b - a) * 0.02, 0.065, 0.10, V.RUST, V.METAL, jitter=0, bevel=0.012)
    for x in np.arange(-9.0, 14.6, 0.72):
        if r.random() < 0.92:
            m.beam((x, g(x, TZ) + 0.005 - 0.07 * max(0, (x - 8) / 6), TZ - 1.12), (x + r.uniform(-0.05, 0.05), g(x, TZ) + 0.005 - 0.07 * max(0, (x - 8) / 6), TZ + 1.12), 0.22, 0.13, V.SILVER)
    m.stones((-2, 0.0, TZ), 0.2, 2, 0.1)
    # Buffer stop turned flower box.
    c = vec(-9.75, 0, TZ)
    for s in (-1, 1):
        m.beam(c + vec(0, -0.2, s * 0.72), c + vec(0, 1.15, s * 0.72), 0.26, 0.26, V.UMBER, solid=True)
        m.beam(c + vec(-1.1, 0.0, s * 0.72), c + vec(-0.05, 0.92, s * 0.72), 0.18, 0.18, V.UMBER)
        m.turned(c + vec(0.16, 0.82, s * 0.72), [(0.07, 0), (0.07, 0.22), (0.17, 0.24), (0.17, 0.29), (0.001, 0.30)], V.IRON, V.METAL, 12, axis=X)
    m.beam(c + vec(0, 0.82, -1.15), c + vec(0, 0.82, 1.15), 0.26, 0.40, V.MADDER, V.PAINT, solid=True)
    m.part("jardiniere_a", c + vec(0.0, 1.05, 0), math.pi / 2, V.MADDER, 1.3)
    # Poles of the overhead line; the wire came down in one place.
    P = []
    for x, z in ((-8.8, -4.1), (1.6, -4.1), (12.0, -4.1)):
        y_ = g(x, z)
        m.turned((x, y_ - 0.1, z), [(0.16, 0), (0.16, 0.12), (0.10, 0.22), (0.085, 1.0), (0.055, 5.6), (0.09, 5.65), (0.001, 5.95)], V.FIR, V.PAINT, 10)
        m.collide_box(vec(x, y_ + 2.8, z), X, UP, Z, vec(0.1, 2.9, 0.1))
        m.tube([(x, y_ + 5.25, z), (x, y_ + 5.32, TZ + 0.25)], 0.028, V.IRON)
        t = np.linspace(0, 1, 8)
        m.tube(np.stack([0 * t + x, y_ + 4.45 + 0.85 * np.sqrt(t), z + 1.9 * t], 1), 0.014, V.IRON)
        P.append(vec(x, y_ + 5.22, TZ))
        m.note("anchors", p=vec(x, y_ + 5.4, z + 0.8))
    t = np.linspace(0, 1, 14)
    m.tube(np.stack([P[0] * (1 - k) + P[1] * k - UP * 0.35 * 4 * k * (1 - k) for k in t]), 0.009, V.COPPER, sides=4)
    m.tube([P[2], P[2] - vec(0.5, 1.4, 0.1), P[2] - vec(0.8, 3.0, 0.3), P[2] - vec(1.3, 4.3, 0.2), P[2] - vec(2.4, 5.0 - 0.02, -0.3), P[2] - vec(3.4, 5.08, 0.2)], 0.009, V.COPPER, sides=4)
    m.ivy((1.6, 1.6, -4.1 - 0.10), -Z, 0.5, 3.2); m.ivy((12.0, 1.4, -4.0), Z, 0.5, 2.8)
    # The last bench of the line looks at the light.
    bench(m, 1.8, (-12.2, g(-12.2, 2.2) + 0.0, 2.2), -math.pi / 2, V.SILVER, "wall", True)
    # A plank from the roof of the tram to the gallery.
    m.beam((2.05, 3.60, -0.95), (SX - 1.55, UPPER + 0.06, 0.95), 1.05, 0.06, V.SILVER, V.PLANK, solid=True)
    for x, z, rad, what, n in ((5.5, TZ, 1.3, "poppy", 16), (9.0, TZ, 1.5, "daisy", 26), (12.5, TZ, 1.8, "poppy", 26), (-12.0, -3.5, 3.0, "cornflower", 34), (-6.0, 9.5, 3.0, "daisy", 40), (-12.5, 6.8, 2.6, "meadowsweet", 16), (13.5, 6.5, 2.6, "hydrangea", 6), (2.0, -7.0, 3.0, "iris", 18), (8.6, -4.0, 1.6, "hogweed", 5)):
        m.grow("semis", (x, 0, z), what=what, r=float(rad), count=n, lo=0.7, hi=1.15)
    m.weeds((1.0, 0.02, TZ - 1.5), 9.5, 0.35, 46, ("dandelion", "daisy", "fern", "poppy", "celandine", "nettle"), 0.5, 1.0)
    m.weeds((6.5, 0.02, TZ), 5.0, 0.6, 40, ("dandelion", "clover", "daisy", "poppy", "sorrel"), 0.5, 0.95)
    m.weeds((-1.5, y, 1.8), 6.5, 1.5, 34, ("dandelion", "clover", "empodium", "sorrel"), 0.3, 0.6)
    m.weeds((-2.5, 0.0, z1 + 0.35), 5.5, 0.3, 34, ("fern", "daisy", "poppy", "dandelion", "cornflower"), 0.55, 1.0)
    for what, x, z, s in (("ash", -4.0, -9.0, 0.85), ("plane", 9.5, -9.5, 0.75), ("fig", 13.6, 1.0, 0.75), ("apple", -11.8, 11.5, 0.9)):
        m.grow("pousse", (x, 0, z), what=what, s=float(s))
    m.grow("recolte", (-6.8, y + 0.02, 1.2), sort="metal", item="miel_sauvage")
    m.grow("but", (-4.4, y, 1.7), name="quai")
    m.grow("depart", (3.0, 0.03, 11.5))
    m.finish(out, "quai", 32)


def kiosque(out):
    """Newspapers and herb teas: eight sides, flaps raised, an onion for a hat."""
    m = Lieu(904)
    r = m.rng
    R = 1.45
    with m.at((-4.6, 0, 7.4), 0.35):
        m.lathe((0, -0.3, 0), [(R + 0.42, 0), (R + 0.42, 0.44), (0.001, 0.44)], V.STONE, 0, 8, solid=True)
        A = [(k + 0.5) * TAU / 8 for k in range(8)]
        P = [vec(math.sin(a) * R, 0.14, math.cos(a) * R) for a in A]
        for k in range(8):                       # side k runs from corner k-1 to corner k; its middle looks at k * 45 degrees
            a, b = P[k - 1], P[k]
            c, n = (a + b) / 2, unit(((a + b) / 2) * [1, 0, 1])
            u = unit(b - a)
            l = np.linalg.norm(b - a)
            m.beam(b, b + UP * 2.62, 0.13, 0.13, V.FIR, V.PAINT)
            back = k in (4,)
            if k == 4:                           # way in, behind
                m.beam(a + UP * 2.15, b + UP * 2.15, 0.10, 0.10, V.FIR, V.PAINT)
                continue
            m.wall(shapely.box(0, 0, l, 0.98), a, u, UP, 0.06, (V.PAINT, V.MADDER), (V.PLANK, V.UMBER), solid=False, inner="wall")
            m.collide_box(c + UP * 0.5, u, UP, n, vec(l / 2, 0.52, 0.06))
            for e in (0.10, 0.88):
                m.beam(a + UP * e + n * 0.02, b + UP * e + n * 0.02, 0.04, 0.05, V.SAFFRON, V.PAINT, jitter=0)
            m.turned(c + UP * 0.49 + n * 0.015, [(0.17, 0), (0.17, 0.02), (0.12, 0.03), (0.001, 0.03)], V.SAFFRON, V.PAINT, 14, axis=n)
            m.cube(c + UP * 1.0 + n * 0.08, (l + 0.12, 0.05, 0.44), V.OAK, V.HONEY, x=u, bevel=0.012)
            m.beam(a + UP * 2.15, b + UP * 2.15, 0.10, 0.10, V.FIR, V.PAINT)
            if k in (3, 5):                      # closed sides: shelves with a pane
                m.quad([a + UP * 1.02, b + UP * 1.02, b + UP * 2.1, a + UP * 2.1], "glass")
                with m.at(c - n * 0.10 + UP * 1.05, math.atan2(-n[0], -n[2])):
                    jars(m, -0.42, 0.42, 0.0, 0.02, 0.24, (V.CLAY, V.CELADON, V.HONEY, V.PETROL))
                    m.cube((0, 0.52, 0), (0.95, 0.03, 0.20), V.OAK, V.UMBER, bevel=0.006)
                    jars(m, -0.42, 0.42, 0.535, 0.02, 0.24, (V.IVORY, V.CLAY, V.HONEY))
            elif k != 7:                         # flap raised on two iron stays
                h, o = c + UP * 2.12 + n * 0.06, c + UP * 2.42 + n * 1.02
                m.quad([h - u * l * 0.48, h + u * l * 0.48, o + u * l * 0.48, o - u * l * 0.48], "wall", V.PAINT, V.FIR)
                m.quad([h + u * l * 0.48, h - u * l * 0.48, o - u * l * 0.48, o + u * l * 0.48], "wall", V.PLANK, V.HONEY)
                for s in (-1, 1):
                    m.tube([c + UP * 1.5 + u * s * l * 0.46 + n * 0.05, o + u * s * l * 0.44 - n * 0.1], 0.012, V.IRON)
            m.wall(shapely.box(0, 2.18, l, 2.62), a - UP * 0.0, u, UP, 0.05, (V.PAINT, V.FIR), (V.PLANK, V.UMBER), solid=False, inner="wall")
        c = vec(0, 3.02, R + 0.70)
        m.cube(c + vec(0, 0.02, -0.04), (2.10, 0.58, 0.05), V.OAK, V.UMBER, bevel=0.01)
        m.ecrit(c + vec(0, 0.02, -0.01), 2.04, 0.51, Z, S["kiosque"])
        with m.at((0, 2.74, 0), TAU / 16):
            m.cone((0, 0, 0), [(R + 0.62, -0.10), (R + 0.30, 0.12), (R + 0.16, 0.42), (R + 0.02, 0.78), (R - 0.35, 1.15), (R - 0.85, 1.42), (0.34, 1.78), (0.20, 2.10)], (V.MADDER, V.CLAY, V.RUST), 8, "ecailles")
        m.turned((0, 4.78, 0), [(0.20, 0), (0.26, 0.06), (0.16, 0.14), (0.20, 0.26), (0.24, 0.40), (0.14, 0.56), (0.04, 0.66)], V.COPPER, V.METAL, 14)
        m.spike((0, 5.42, 0), 0.8)
        # Newspapers on their line, a stool, what is left to drink.
        for k, (dx, cell) in enumerate(((-0.40, "journal"), (0.38, "journal"))):
            m.ecrit(vec(dx, 1.72, R - 0.10), 0.36, 0.36, Z, S[cell], up=vec(0.05 * (1 - 2 * k), 1, 0), both=True)
        m.tube([(-0.6, 1.92, R - 0.10), (0.6, 1.92, R - 0.10)], 0.005, V.FLAX, V.LINEN, 3)
        m.cube((0.1, 1.215, R + 0.02), (0.34, 0.05, 0.26), V.PAPER, V.RAW, x=vec(1, 0, 0.1), bevel=0.004)
        m.ecrit(vec(0.1, 1.243, R + 0.02), 0.25, 0.25, UP, S["journal"], up=vec(0.1, 0, -1))
        m.prop("gobelets", (1.18, 1.165, 0.42), 0.4, 0.9); m.prop("the", (-1.12, 1.165, 0.50), 0.9, 0.9)
        m.prop("tabouret_haut", (0.35, 0.14, 0.2), 0.3, 1.0, 0.4)
        m.weeds((0, 0.14, 0), 1.0, 1.0, 8, ("fern", "celandine", "empodium"), 0.3, 0.6)
        m.ivy((math.sin(3 * TAU / 8) * (R + 0.02), 1.2, math.cos(3 * TAU / 8) * (R + 0.02)), unit(vec(math.sin(3 * TAU / 8), 0, math.cos(3 * TAU / 8))), 1.1, 2.4)
        m.grow("rideau", (-1.25, 2.66, 1.25), n=unit(vec(-1, 0, 1)), w=1.0, h=0.9)
        m.grow("but", (0, 0.05, 2.55), name="kiosque")
        m.note("anchors", p=vec(0, 5.6, 0))
    m.finish(out, "kiosque", 36)


MODELS = {"gare": gare, "tram": tram, "quai": quai, "kiosque": kiosque, "manivelle": manivelle}
MOVING = {"manivelle": (vec(BX + 1.62, QUAY + 1.16, 3.36), 0.0)}
FOOT = [[SX + SD / 2, SZ, 0.0, SD + 0.6, SW + 0.6, 0.0], [SX + 1.8, SZ + SW / 2 + 1.0, 0.0, 7.4, 2.2, 0.0], [TX, TZ, 0.0, TL + 1.8, TW + 0.2, 0.0], [-1.4, 1.75, 0.0, 14.6, 4.2, 0.0], [-4.6, 7.4, 0.0, 4.2, 4.2, 0.0], [-9.9, TZ, 0.0, 1.6, 2.8, 0.0], [-12.2, 2.2, 0.0, 1.2, 2.2, 0.0]]
CLEAR = [[-2.0, 1.5, 7.5, 0.8], [1.5, 7.0, 4.5, 0.8], [-4.6, 8.6, 3.2, 0.8], [-12.6, 2.0, 2.4, 0.8], [3.0, 11.0, 2.6, 0.8]]
SKYLINE = [[SX, 0, SZ, -math.pi / 2, SW + 0.8, SD, 5.6, 9.6], [-4.6, 0, 9.0, 0.35, 3.0, 3.0, 2.7, 5.2]]

if __name__ == "__main__":
    main(MODELS, sys.argv)
