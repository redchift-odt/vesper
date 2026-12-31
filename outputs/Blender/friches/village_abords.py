"""Around the houses of Le Refuge: hedges, dry stone walls, borders, orchards, hives, and the hearth of the square.
   python village_abords.py models <raw folder> [name ...]

Small parts (hedge, wall, fence, border, tuft) are drawn once and repeated by village_plan.py. "abords" lays them out,
in village axes (origin in the middle of the village, x east, z south, y = altitude). What grows for real, trees and
drifts of flowers, is only marked here (marks "pousse", "semis", "ivy"): sites/refuge.gd plants it with the flora.
"""
import math
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon

import village_kit as V
import village_quays as Q
from ruinlib import UP, rot, unit, vec
from village_kit import TAU, Town, main
from village_parts import bouquet
from village_quays import HOUSES, PLACED, QUAY, bank, ground, local, paved, pave_height
from village_rooms import bench, books, canopy, cushion, jars

X, Z = vec(1, 0, 0), vec(0, 0, 1)
FIRE = (-35.2, -15.3)                          # the hearth of the square
X = vec(1, 0, 0)
PIECE = {"haie": 1.5, "muret": 1.6, "piquets": 1.6}


# ---------------------------------------------------------------- shared parts

def blade(m, p, d, h, w, tint, move=0.8, bend=0.35):
    """One blade of grass or one long leaf: root, height, bending over towards d."""
    x = unit(np.cross(UP, d)) * w
    q = [p + UP * h * t * (1 - 0.12 * t) + d * h * bend * t * t for t in (0, 0.4, 0.75, 1.0)]
    n = unit(UP * 0.55 - d)
    P = [q[0] - x, q[0] + x, q[1] - x * 0.95, q[1] + x * 0.95, q[2] - x * 0.6, q[2] + x * 0.6, q[3]]
    m.add(P, n, [[0, 0], [1, 0], [0.05, 0.4], [0.95, 0.4], [0.2, 0.75], [0.8, 0.75], [0.5, 1]], int(m.rng.integers(0, 4)), [[0, 1, 3], [0, 3, 2], [2, 3, 5], [2, 5, 4], [4, 5, 6]],
          np.array([0, 0, 0.35, 0.35, 0.7, 0.7, 1]) * move, tint, tan=x, surf="leaf")


def haie(kind):
    """A metre and a half of hedge along x. Nobody has clipped it for years: hawthorn, hazel and bramble in uneven heads,
    wands that shoot up, hollows one can look through. a, b: thick; c: tall, in flower; d: low and thin; e: a hole, mended with a hurdle."""
    HEADS = {"a": 5, "b": 5, "c": 6, "d": 4, "e": 2}
    TALL = {"a": (0.70, 1.12), "b": (0.55, 1.28), "c": (0.85, 1.62), "d": (0.40, 0.78), "e": (0.34, 0.62)}

    def make(out):
        m = Town(300 + ord(kind))
        r = m.rng
        lo, hi = TALL[kind]
        heads = []
        n = HEADS[kind]
        for i in range(n):
            x = (-0.72 + 1.44 * (i + 0.5) / n if kind != "e" else (-0.68, 0.70)[i]) + r.uniform(-0.10, 0.10)
            top = r.uniform(lo, hi)
            rx, rz = r.uniform(0.27, 0.40), r.uniform(0.24, 0.40)
            ry = top * r.uniform(0.40, 0.52)
            heads.append((vec(x, top - ry, r.uniform(-0.12, 0.12)), vec(rx, ry, rz)))
        lump = lambda d, k: 1 + 0.16 * np.sin(d[..., 0] * 5 + k) * np.cos(d[..., 1] * 4.3 - k) + 0.10 * np.sin(d[..., 2] * 9 + d[..., 1] * 7 + 2 * k)
        # What is behind the leaves, and what is left of them from far away: dark heads as uneven as they are.
        for k, (c, q) in enumerate(heads):
            a, e = np.meshgrid(np.linspace(0, TAU, 10), np.linspace(-0.45 * math.pi, 0.5 * math.pi, 6), indexing="ij")
            d = np.stack([np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)], -1)
            P = c + d * q * 0.80 * lump(d, k)[..., None]
            P[..., 1] = np.maximum(P[..., 1], -0.10)
            N = unit((d / q).reshape(-1, 3) + r.normal(0, 0.55, (60, 3)))
            tri = [t for i in range(9) for j in range(5) for t in ((i * 6 + j, i * 6 + j + 1, (i + 1) * 6 + j + 1), (i * 6 + j, (i + 1) * 6 + j + 1, (i + 1) * 6 + j))]
            m.add(P.reshape(-1, 3), N, np.tile([[0.2, 0.5]], (60, 1)), 0, np.array(tri), 0.05, V.LEAFY, tan=np.broadcast_to(X, (60, 3)), surf="leaf")
        # The leaves, thick on the heads, rarer below where the stems show.
        total = {"a": 520, "b": 500, "c": 560, "d": 330, "e": 170}[kind]
        for k, (c, q) in enumerate(heads):
            w = total // n
            d = unit(r.normal(size=(w, 3)) + UP * 0.35)
            p = c + d * q * lump(d, k)[:, None] * r.uniform(0.88, 1.12, w)[:, None]
            ok = (p[:, 1] > 0.02) & ((p[:, 1] > 0.24) | (r.random(w) < 0.35))
            for o, (c2, q2) in enumerate(heads):     # not inside the neighbour
                if o != k:
                    ok &= np.sum(((p - c2) / q2) ** 2, 1) > 0.62
            p, d = p[ok], d[ok]
            pick = r.random(len(p))
            tint = np.where(pick < 0.60, V.LEAFY, np.where(pick < 0.84, V.FIR, np.where(pick < 0.95, V.HONEY, V.UMBER)))
            m.leaves(p, d / q + r.normal(0, 0.9, p.shape), tint, 0.098, 0.25, slim=0.78)
        # Stems at the foot.
        for i in range(7 if kind != "e" else 4):
            c, q = heads[int(r.integers(n))]
            x, z = c[0] + r.uniform(-0.22, 0.22), c[2] + r.uniform(-0.14, 0.14)
            m.log((x, -0.12, z), (x + r.uniform(-0.12, 0.12), c[1], z + r.uniform(-0.08, 0.08)), r.uniform(0.011, 0.021), V.OAK, V.UMBER, 5, 0.012, False)
        # Wands of the year, straight up or falling over the lane, with their leaves by twos.
        for i in range({"a": 6, "b": 8, "c": 9, "d": 6, "e": 4}[kind]):
            k = int(r.integers(n))
            c, q = heads[k]
            a = r.uniform(0, TAU)
            root = c + vec(math.cos(a) * q[0] * 0.5, q[1] * 0.72, math.sin(a) * q[2] * 0.5)
            long, out_ = r.uniform(0.28, 0.68), r.uniform(0.05, 0.42)
            path = [root + UP * long * t * (1 - 0.35 * out_ * t) + vec(math.cos(a), 0, math.sin(a)) * out_ * long * t * t for t in np.linspace(0, 1, 5)]
            m.tube(np.stack(path), 0.0055, V.UMBER, V.OAK, 3)
            t = np.linspace(0.12, 1.0, 9)
            p = np.stack([root + UP * long * u * (1 - 0.35 * out_ * u) + vec(math.cos(a), 0, math.sin(a)) * out_ * long * u * u for u in t])
            p = np.concatenate([p, p + r.normal(0, 0.012, p.shape)])
            m.leaves(p, r.normal(0, 0.8, p.shape) + UP * 0.7, np.where(r.random(len(p)) < 0.8, V.LEAFY, V.HONEY), 0.078, 0.6, slim=0.62)
        # Hawthorn in flower by handfuls, never everywhere; a few dog roses; hips here and there.
        for i in range({"a": 2, "b": 3, "c": 5, "d": 1, "e": 1}[kind]):
            k = int(r.integers(n))
            c, q = heads[k]
            d0 = unit(vec(r.normal(0, 0.7), r.uniform(0.1, 1.0), r.choice([-1, 1]) * r.uniform(0.4, 1.0)))
            w = int(r.integers(4, 9))
            d = unit(d0 + r.normal(0, 0.24, (w, 3)))
            m.flowers(c + d * q * lump(d, k)[:, None] * 1.08, d, V.IVORY if i % 3 != 1 else V.ROSE, 0.046 if i % 3 != 1 else 0.066, 5, 0.3)
        if kind == "e":                              # the hole: hazel stakes and what is left of the weaving
            for x in (-0.42, -0.14, 0.15, 0.44):
                m.log((x, -0.25, 0.02), (x + r.uniform(-0.03, 0.03), r.uniform(0.62, 0.86), r.uniform(-0.03, 0.03)), 0.020, V.OAK, V.SILVER, 6, 0.008, False)
            for j in range(7):
                y = 0.09 + j * 0.075
                t = np.linspace(-0.60 + 0.10 * (j % 3), 0.62 - 0.24 * (j > 4), 13)
                m.tube(np.stack([t, y + 0.012 * np.sin(t * 7 + j), 0.026 * np.cos(t * 10.8 + math.pi * (j % 2))], 1), 0.010, (V.SILVER, V.UMBER, V.HONEY)[j % 3], V.OAK, 5)
        m.finish(out, "haie_" + kind, 24, False)
    return make


def muret(kind):
    def make(out):
        """Dry stone wall, 1.6 m along x: three uneven courses and stones on edge above."""
        m = Town(310 + ord(kind))
        r = m.rng
        y = -0.22
        for row, h in enumerate((0.36, 0.24, 0.20)):
            x = -0.80
            while x < 0.78:
                l = min(r.uniform(0.24, 0.56), 0.80 - x)
                if 0.80 - x - l < 0.16:
                    l = 0.80 - x
                deep = 0.46 - row * 0.03
                g = h * r.uniform(0.90, 1.06)
                m.stone((x + l / 2, y + g / 2, r.uniform(-0.02, 0.02)), (l - 0.014, g, deep), 0, V.RUBBLE if r.random() < 0.55 else V.STONE, jitter=0.022, bevel=0.035)
                x += l
            y += h
        x = -0.78
        while x < 0.76:
            l = r.uniform(0.11, 0.20)
            a = r.uniform(-0.16, 0.22)
            m.stone((x + l / 2, y + 0.10, 0), (l, r.uniform(0.20, 0.30), 0.40), 0, V.STONE, x=(math.cos(a), math.sin(a), 0), y=(-math.sin(a), math.cos(a), 0), jitter=0.018, bevel=0.03)
            x += l + 0.012
        m.finish(out, "muret_" + kind, 32)
    return make


def piquets(kind):
    def make(out):
        """Painted fence, 1.6 m along x, one post at its left end; b carries a sweet pea."""
        m = Town(320 + ord(kind))
        r = m.rng
        m.beam((-0.80, -0.25, 0), (-0.80, 1.02, 0), 0.085, 0.085, V.OWN, V.PAINT)
        m.turned((-0.80, 1.02, 0), [(0.055, 0), (0.06, 0.02), (0.03, 0.05), (0.05, 0.09), (0.001, 0.14)], V.OWN, V.PAINT, 8)
        for y in (0.24, 0.68):
            m.beam((-0.80, y, -0.025), (0.80, y, -0.025), 0.035, 0.075, V.OWN, V.PAINT, jitter=0.002)
        for i in range(9):
            x = -0.66 + i * 0.168
            h = 0.84 + 0.07 * math.sin((i + 0.5) / 9 * math.pi) + r.uniform(-0.01, 0.01)
            m.hexa([(x + sx * 0.043, yy, 0.012 + sz * 0.011) for sx in (-1, 1) for yy in (0.04, h) for sz in (-1, 1)], V.PAINT, V.OWN, 0.004)
            m.hexa([(x + sx * (0.043 if yy == h else 0.006), yy, 0.012 + sz * 0.011) for sx in (-1, 1) for yy in (h, h + 0.07) for sz in (-1, 1)], V.PAINT, V.OWN, 0.003)
        if kind == "b":
            k = 190
            x = r.normal(0.1, 0.36, k).clip(-0.8, 0.8)
            y = r.random(k) ** 0.8 * (1.05 - 0.5 * np.abs(x - 0.1))
            m.leaves(np.stack([x, y, r.normal(0.02, 0.07, k)], 1), np.stack([r.normal(0, 0.5, k), 0.4 + 0 * x, r.normal(0.6, 0.8, k)], 1), np.where(r.random(k) < 0.6, V.LEAFY, V.CELADON), 0.075, 0.4, slim=0.7)
            for i in range(20):
                u = float(r.normal(0.1, 0.32))
                m.flowers([(u, r.uniform(0.3, 1.02 - 0.4 * abs(u)), 0.09)], [(r.normal(0, 0.4), 0.3, 1)], (V.PLUM, V.ROSE, V.IVORY)[i % 3], 0.034, 4, 0.4)
        m.finish(out, "piquets_" + kind, 24, False)
    return make


def massif(kind):
    def make(out):
        """1.4 m of flower border along x, half a metre deep: a lavender, b foxgloves, c daisies and poppies, d peonies."""
        m = Town(330 + ord(kind))
        r = m.rng
        if kind == "a":
            for i in range(105):
                b = vec(r.uniform(-0.70, 0.70), -0.02, r.uniform(-0.22, 0.22))
                d = unit(vec(b[0] * 0.3 + r.normal(0, 0.16), 1, b[2] * 1.4 + r.normal(0, 0.14)))
                l = r.uniform(0.34, 0.56)
                blade(m, b, unit(vec(d[0], 0, d[2]) + 1e-4), l * 0.62, 0.008, V.CELADON, 0.5, 0.45)
                m.leaves([b + d * l * t for t in (0.66, 0.74, 0.82, 0.90, 0.98)], r.normal(size=(5, 3)) + UP, V.PLUM if i % 4 else V.ASHBLUE, 0.036, 0.7, slim=0.8)
                m.parts["leaf"][-1]["layer"][:] = 8
        elif kind == "b":
            bouquet(m, vec(0, 0, 0), (0.72, 0.26), 0.30, 150, 0, V.LEAFY, (V.ROSE,), 0, 0.12)
            for i in range(11):
                b = vec(-0.62 + i * 0.124 + r.uniform(-0.04, 0.04), 0, r.uniform(-0.15, 0.10))
                l = r.uniform(0.75, 1.25)
                lean = vec(r.normal(0, 0.06), 1, r.normal(0.04, 0.05))
                m.tube([b, b + lean * l], 0.008, V.LEAFY, V.MOSS, 4)
                for k in range(17):
                    t = 0.38 + 0.6 * k / 17
                    a = k * 2.4
                    s = 0.036 * (1.25 - t)
                    m.flowers([b + lean * l * t + vec(math.cos(a), 0, math.sin(a)) * 0.030], [vec(math.cos(a), -0.25, math.sin(a))], (V.ROSE, V.PLUM, V.IVORY)[i % 3], s + 0.010, 4, 0.5)
        elif kind == "c":
            for i in range(90):
                blade(m, vec(r.uniform(-0.7, 0.7), -0.02, r.uniform(-0.24, 0.24)), unit(vec(r.normal(), 0, r.normal())), r.uniform(0.25, 0.48), 0.007, V.LEAFY if i % 3 else V.CELADON, 0.7)
            for i in range(44):
                p = vec(r.uniform(-0.68, 0.68), r.uniform(0.26, 0.50), r.uniform(-0.22, 0.24))
                if i % 3:
                    m.flowers([p], [vec(r.normal(0, 0.25), 1, r.normal(0.25, 0.25))], V.IVORY, 0.036, 7, 0.6)
                else:
                    m.flowers([p + UP * 0.05], [vec(r.normal(0, 0.35), 1, r.normal(0.3, 0.3))], V.MADDER if i % 2 else V.ORANGE, 0.046, 4, 0.7, V.INK)
        else:
            bouquet(m, vec(0, 0, 0), (0.70, 0.26), 0.42, 330, 0, V.FIR, (V.ROSE,), 0, 0.095)
            for i in range(17):
                p = vec(-0.62 + (i % 9) * 0.155 + r.uniform(-0.04, 0.04), r.uniform(0.32, 0.47), r.uniform(-0.12, 0.22))
                d = vec(r.normal(0, 0.3), 1, r.normal(0.4, 0.25))
                hue = (V.ROSE, V.IVORY, V.PLUM, V.ROSE)[i % 4]
                for s, k in ((0.078, 7), (0.056, 6), (0.034, 5)):
                    m.flowers([p], [d], hue, s, k, 0.3, hue)
                    p = p + unit(d) * 0.012
        m.finish(out, "massif_" + kind, 24, False)
    return make


def touffe(kind):
    def make(out):
        """What grows at the edge of the stones: a tuft of grass, with daisies (b), with clover and buttercups (c)."""
        m = Town(340 + ord(kind))
        r = m.rng
        for i in range(34):
            a, q = r.uniform(0, TAU), 0.24 * math.sqrt(r.random())
            d = vec(math.cos(a), 0, math.sin(a))
            blade(m, d * q * vec(1.4, 1, 0.8) - UP * 0.03, unit(d + r.normal(0, 0.4, 3) * [1, 0, 1]), r.uniform(0.10, 0.30) * (1.25 - q * 2), 0.006, (V.LEAFY, V.LEAFY, V.FIR, V.CELADON)[i % 4], 0.6, 0.6)
        if kind != "a":
            for i in range(7):
                p = vec(r.normal(0, 0.16), r.uniform(0.09, 0.19), r.normal(0, 0.10))
                m.flowers([p], [vec(r.normal(0, 0.3), 1, r.normal(0, 0.3))], V.IVORY if kind == "b" else V.SAFFRON, 0.020, 6 if kind == "b" else 5, 0.5)
        if kind == "c":
            p = np.stack([r.normal(0, 0.18, 40), r.uniform(0.02, 0.07, 40), r.normal(0, 0.12, 40)], 1)
            m.leaves(p, r.normal(0, 0.3, (40, 3)) + UP, V.FIR, 0.05, 0.2, slim=0.95)
        m.finish(out, "touffe_" + kind, 16, False)
    return make


def tremiere(out):
    """Hollyhocks at the foot of a wall (z = 0): wide leaves below, flowers all the way up."""
    m = Town(350)
    r = m.rng
    for i, (x, l, hue) in enumerate(((-0.34, 1.75, V.ROSE), (-0.05, 2.15, V.MADDER), (0.24, 1.55, V.IVORY), (0.44, 1.95, V.PLUM))):
        b, lean = vec(x, -0.03, 0.16 + 0.05 * (i % 2)), vec(r.normal(0, 0.03), 1, 0.05)
        m.tube([b, b + lean * l], 0.013, V.LEAFY, V.MOSS, 5, 0.5)
        for k in range(26):
            a, t = r.uniform(0, TAU), r.random() ** 1.6
            o = vec(math.cos(a), 0, abs(math.sin(a)) - 0.15)
            m.leaves([b + lean * l * t * 0.8 + o * 0.12 * (1 - t)], [unit(o * 0.8 + UP)], V.LEAFY if k % 3 else V.FIR, 0.24 * (1 - 0.62 * t), 0.25, 0.25, 0.95)
        for k in range(18):
            t, a = 0.34 + 0.64 * k / 18, k * 2.4
            o = unit(vec(math.cos(a), 0.10, 0.5 + abs(math.sin(a))))
            m.flowers([b + lean * l * t + o * 0.045], [o], hue, 0.066 * (1.18 - t * 0.8), 5, 0.35, V.SAFFRON)
    m.finish(out, "tremiere", 24, False)


def bac(out):
    """Raised bed of cut stone, eight sides, brimming with flowers; an apple tree is planted in it by the game."""
    m = Town(351)
    for k in range(8):
        a0, a1 = (k - 0.5) * TAU / 8, (k + 0.5) * TAU / 8
        p0, p1 = vec(math.sin(a0), 0, math.cos(a0)), vec(math.sin(a1), 0, math.cos(a1))
        c, x = (p0 + p1) / 2, unit(p1 - p0)
        for j in range(2):
            for s in (-1, 1):
                m.stone(c * 1.16 + x * s * 0.235 + UP * (0.09 + j * 0.21), (0.46, 0.205, 0.24), x=x)
        m.stone(c * 1.17 + UP * 0.46, (1.02, 0.10, 0.36), x=x, bevel=0.03)
        m.collide_box(c * 1.12 + UP * 0.25, x, UP, unit(c), vec(0.50, 0.27, 0.17))
    m.disc((0, 0.40, 0), 1.06, UP, V.LEATHER, V.UMBER, 16)
    for k in range(6):
        a = k * TAU / 6
        bouquet(m, vec(math.sin(a) * 0.70, 0.40, math.cos(a) * 0.70), (0.36, 0.30), 0.24, 90, 7, V.LEAFY if k % 2 else V.FIR, ((V.ROSE, V.IVORY, V.PLUM, V.SAFFRON, V.ROSE, V.ASHBLUE)[k],), 0, 0.075)
    m.finish(out, "bac", 32)


def ruche(out):
    """Beehive of the village: painted boxes, a zinc roof, a landing board."""
    m = Town(352)
    for x in (-0.2, 0.2):
        for z in (-0.17, 0.17):
            m.beam((x, -0.15, z), (x, 0.26, z), 0.05, 0.05, V.UMBER)
    for k, h in enumerate((0.30, 0.22)):
        y = 0.27 + (0.0 if k == 0 else 0.31)
        m.cube((0, y + h / 2, 0), (0.50, h, 0.44), V.PAINT, V.OWN if k == 0 else V.CREAM, bevel=0.012, grain=0)
        m.cube((0, y + h * 0.55, 0.23), (0.16, 0.035, 0.025), V.PAINT, V.UMBER, bevel=0.006)
    m.cube((0, 0.83, 0), (0.56, 0.05, 0.50), V.METAL, V.SILVER, bevel=0.01)
    m.cube((0, 0.285, 0.30), (0.40, 0.02, 0.16), V.OAK, V.UMBER, bevel=0.004)
    m.cube((0, 0.305, 0.222), (0.30, 0.022, 0.01), V.METAL, V.SOOT, bevel=0.002)
    m.stone((0.08, 0.90, 0.02), (0.20, 0.09, 0.16), jitter=0.02, bevel=0.03)
    m.collide_box(vec(0, 0.45, 0), X, UP, Z, vec(0.26, 0.45, 0.23))
    m.finish(out, "ruche", 24)


def meule(out):
    """Haystack around its pole."""
    m = Town(353)
    r = m.rng
    prof = [(1.15, -0.1), (1.42, 0.35), (1.45, 0.85), (1.18, 1.45), (0.72, 2.0), (0.25, 2.4), (0.06, 2.5)]
    s = 22
    rows = []
    for q, y in prof:
        w = 1 + r.normal(0, 0.035, s)
        rows.append([(math.cos(a) * q * e, y, math.sin(a) * q * e) for a, e in zip(np.linspace(0, TAU, s + 1), [*w, w[0]])])
    A = np.array(rows)
    N = np.array([[(math.cos(a), 0.45, math.sin(a)) for a in np.linspace(0, TAU, s + 1)] for _ in prof])
    m._grid(A, N, V.LINEN, V.HONEY, 1)
    for i in range(420):
        t, a = r.random() ** 1.3 * 0.94, r.uniform(0, TAU)
        y = -0.05 + t * 2.4
        q = float(np.interp(y, [p[1] for p in prof], [p[0] for p in prof]))
        o = vec(math.cos(a), 0, math.sin(a))
        p = o * q + UP * y
        d = unit(-UP * 0.9 + o * r.uniform(0.15, 0.6) + r.normal(0, 0.25, 3))
        x = unit(np.cross(d, o)) * 0.007
        l = r.uniform(0.14, 0.34)
        m.add([p - x, p + x, p + d * l], o, [[0.3, 0], [0.7, 0], [0.5, 1]], 3, [[0, 1, 2]], 0.15, V.SAFFRON if i % 3 else V.HONEY, tan=x, surf="leaf")
    m.log((0, 2.2, 0), (0.03, 3.0, 0), 0.04, V.OAK, V.UMBER, 6, 0, False)
    m.collide_box(vec(0, 0.9, 0), X, UP, Z, vec(1.0, 1.0, 1.0))
    m.finish(out, "meule", 24)


# ---------------------------------------------------------------- pieces of the square

def wheel(m, c, r, tint=V.MADDER):
    """Spoked cart wheel in the plane x = const."""
    a = np.linspace(0, TAU, 15)
    for s, w in ((r, 0.045), (r + 0.03, 0.03)):
        for t0, t1 in zip(a[:-1], a[1:]):
            m.beam(c + vec(0, math.sin(t0), math.cos(t0)) * s, c + vec(0, math.sin(t1), math.cos(t1)) * s, 0.055, w, tint if s == r else V.IRON, V.PAINT if s == r else V.METAL, up=vec(0, math.sin((t0 + t1) / 2), math.cos((t0 + t1) / 2)), jitter=0, bevel=0.004)
    for k in range(8):
        t = k * TAU / 8
        m.beam(c, c + vec(0, math.sin(t), math.cos(t)) * r, 0.035, 0.045, tint, V.PAINT, up=X, jitter=0, bevel=0.006)
    m.turned(c - X * 0.09, [(0.05, 0), (0.075, 0.03), (0.075, 0.15), (0.05, 0.18)], V.UMBER, V.OAK, 10, axis=X)


def charrette(out):
    """The flower cart: two high wheels, tiers of buckets under a striped roof. It is served from +z."""
    m = Town(354)
    r = m.rng
    m.cube((0, 0.74, 0), (2.0, 0.07, 0.92), V.OAK, V.UMBER, grain=0)
    for s in (-1, 1):
        m.beam((-1.05, 0.70, s * 0.36), (1.75, 0.78, s * 0.36), 0.07, 0.09, V.UMBER)
        m.beam((0.95, 0.72, s * 0.34), (0.95, -0.05, s * 0.34), 0.06, 0.06, V.UMBER)
        for x in (-0.95, 0.95):
            m.beam((x, 0.74, s * 0.42), (x, 2.28 if s > 0 else 2.52, s * 0.42), 0.055, 0.055, V.FIR, V.PAINT)
        m.cube((0, 0.88, s * 0.46), (2.0, 0.22, 0.03), V.PAINT, V.FIR, bevel=0.008, grain=0)
    for s in (-1, 1):
        with m.at((-0.30, 0.62, s * 0.56), math.pi / 2):
            wheel(m, vec(0, 0, 0), 0.58)
    canopy(m, 2.3, 2.62, 1.28, V.ROSE, 0.34, z=-0.62)
    for j, (z, y) in enumerate(((0.24, 0.80), (-0.18, 1.02))):
        if j:
            m.cube((0, 0.92, z), (1.86, 0.20, 0.36), V.OAK, V.UMBER, bevel=0.01, grain=0)
        for i in range(6):
            c = vec(-0.78 + i * 0.312, y, z + r.uniform(-0.02, 0.02))
            m.turned(c, [(0.085, 0), (0.095, 0.01), (0.12, 0.20), (0.128, 0.21), (0.118, 0.21), (0.10, 0.14)], (V.SILVER, V.VERDIGRIS, V.COPPER)[(i + j) % 3], V.METAL, 12)
            hue = (V.ROSE, V.SAFFRON, V.IVORY, V.PLUM, V.MADDER, V.ASHBLUE)[(i * 2 + j) % 6]
            bouquet(m, c + UP * 0.18, (0.17, 0.15), 0.26, 46, 4, V.LEAFY if i % 2 else V.FIR, (hue,), 0, 0.09)
    m.collide_box(vec(0, 0.6, 0), X, UP, Z, vec(1.0, 0.6, 0.5))
    m.part("lanterne", (0.95, 2.28, 0.60), 0, s=0.85)
    m.lamp((0.95, 1.95, 0.60), 0.9)
    m.finish(out, "charrette", 40)


def cabine(out):
    """A telephone box of the dead city, now the smallest library of the village. Door side +z, one takes, one gives."""
    m = Town(355)
    a, h = 0.46, 2.25
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.beam((sx * a, -0.1, sz * a), (sx * a, h, sz * a), 0.09, 0.09, V.MADDER, V.PAINT, jitter=0)
    m.cube((0, 0.06, 0), (1.06, 0.12, 1.06), V.METAL, V.IRON)
    m.cube((0, h + 0.05, 0), (1.10, 0.22, 1.10), V.PAINT, V.MADDER, bevel=0.03)
    m.turned((0, h + 0.15, 0), [(0.62, 0), (0.55, 0.10), (0.30, 0.20), (0.001, 0.24)], V.MADDER, V.PAINT, 16)
    for k in range(4):
        with m.at((0, 0, 0), k * math.pi / 2):
            if k:
                m.cube((0, 0.38, a), (0.84, 0.52, 0.04), V.PAINT, V.MADDER, bevel=0.01)
            for y in (0.66, 1.18, 1.70):
                if k or y > 1.9:
                    m.beam((-a, y, a), (a, y, a), 0.03, 0.035, V.MADDER, V.PAINT, jitter=0)
            if k:
                m.quad([(-a, 0.66, a), (a, 0.66, a), (a, h, a), (-a, h, a)], "glass")
            m.card((0, h + 0.05, a + 0.095), 0.86, 0.16, Z, (0, 6, 4, 0.75))
    # The door stands open against the side.
    with m.at((a, 0, a), 1.95):
        for y in (0.14, 0.66, 1.18, 1.70, 2.2):
            m.beam((-0.0, y, 0), (0.86, y, 0), 0.03, 0.05, V.MADDER, V.PAINT, jitter=0)
        for x in (0.02, 0.86):
            m.beam((x, 0.12, 0), (x, 2.22, 0), 0.035, 0.05, V.MADDER, V.PAINT, jitter=0)
    for y in (0.30, 0.72, 1.14, 1.56):
        m.cube((0, y, -0.16), (0.82, 0.025, 0.50), V.OAK, V.HONEY, bevel=0.004, grain=0)
        moved(m, lambda: books(m, -0.38, 0.38, y + 0.014, 0.05, 0.20, 0.92, 0.30))
    m.collide_box(vec(0, 1.1, -0.1), X, UP, Z, vec(0.52, 1.2, 0.42))
    m.part("lanterne", (0, h - 0.05, 0.12), 0, s=0.6)
    m.lamp((0, 1.9, 0.5), 0.9)
    m.finish(out, "cabine", 40)


def brasero(out):
    """The hearth of the square: a bronze bowl cast from the bells of the city, watched by four owls, benches around."""
    m = Town(356)
    for r, h, y in ((1.18, 0.20, 0.0), (0.92, 0.18, 0.18)):
        for k in range(12):
            a = (k + 0.5) * TAU / 12
            m.stone(vec(math.sin(a) * (r - 0.18), y + h / 2, math.cos(a) * (r - 0.18)), (TAU * r / 12 - 0.03, h, 0.42), x=(math.cos(a), 0, -math.sin(a)), bevel=0.03)
        m.disc((0, y + h - 0.01, 0), r - 0.3, UP, V.STONE, V.RAW, 16)
    m.turned((0, 0.36, 0), [(0.34, 0), (0.30, 0.05), (0.17, 0.10), (0.15, 0.18), (0.30, 0.24), (0.58, 0.34), (0.74, 0.50), (0.80, 0.62), (0.84, 0.64), (0.80, 0.67), (0.72, 0.60), (0.55, 0.47), (0.001, 0.42)], V.COPPER, V.METAL, 28)
    m.turned((0, 0.80, 0), [(0.66, 0.02), (0.50, 0.07), (0.25, 0.11), (0.001, 0.13)], V.SOOT, V.LEATHER, 16)
    for k in range(7):
        a = k * TAU / 7 + 0.3
        q = vec(math.cos(a), 0, math.sin(a))
        m.log(q * 0.52 + UP * 0.88, -q * 0.10 + UP * (1.22 + 0.03 * (k % 2)), 0.055, V.OAK, V.SOOT if k % 2 else V.UMBER, 7, 0.02, False)
    for k in range(4):                         # owls of brass, wings closed, looking inwards
        a = k * TAU / 4 + TAU / 8
        o = vec(math.sin(a), 0, math.cos(a))
        c = o * 0.97 + UP * 0.38
        m.turned(c, [(0.075, 0), (0.105, 0.06), (0.110, 0.15), (0.085, 0.22), (0.098, 0.27), (0.085, 0.34), (0.001, 0.38)], V.BRASS, V.METAL, 12)
        s = unit(np.cross(UP, o))
        for e in (-1, 1):
            m.turned(c - o * 0.075 + s * e * 0.045 + UP * 0.285, [(0.034, 0), (0.026, 0.018), (0.001, 0.02)], V.VERDIGRIS, V.METAL, 10, axis=-o)
            m.beam(c + s * e * 0.055 + UP * 0.34, c + s * e * 0.10 + UP * 0.43, 0.03, 0.04, V.BRASS, V.METAL, jitter=0)
    m.collide_box(vec(0, 0.3, 0), X, UP, Z, vec(0.78, 0.55, 0.78))
    m.collide_box(vec(0, 0.3, 0), rot(UP, math.pi / 4) @ X, UP, rot(UP, math.pi / 4) @ Z, vec(0.78, 0.55, 0.78))
    # Curved benches, four gaps between them.
    for k in range(4):
        b = k * TAU / 4
        for j in range(3):
            a0, a1 = b - 0.52 + j * 1.04 / 3, b - 0.52 + (j + 1) * 1.04 / 3
            f = lambda a, q, y: vec(math.sin(a) * q, y, math.cos(a) * q)
            for q in (2.42, 2.57, 2.72):
                m.beam(f(a0 + 0.006, q, 0.46), f(a1 - 0.006, q, 0.46), 0.142, 0.05, V.SILVER if (j + k) % 3 else V.UMBER, V.OAK, bevel=0.012)
            am = (a0 + a1) / 2
            m.collide_box(f(am, 2.57, 0.24), unit(f(a1, 1, 0) - f(a0, 1, 0)), UP, unit(f(am, 1, 0)), vec(0.44, 0.25, 0.22))
        for a in (b - 0.42, b + 0.42):
            m.stone(vec(math.sin(a) * 2.57, 0.20, math.cos(a) * 2.57), (0.24, 0.42, 0.44), x=(math.cos(a), 0, -math.sin(a)))
        if k % 2:
            m.sheet(np.array([[f(b + u, 2.57 + q, y) for q, y in ((-0.25, 0.30), (-0.24, 0.495), (0.0, 0.50), (0.24, 0.495), (0.25, 0.22))] for u in np.linspace(-0.12, 0.12, 5)]), V.TWEED, V.RAW, 0.05)
    # Mosaic of the paving: a compass with sixteen points between two rings.
    disc = lambda r, n=48: Polygon([(math.cos(t) * r, math.sin(t) * r) for t in np.arange(n) * TAU / n])
    star = lambda r, k0, wide: shapely.union_all([Polygon([(0, 0), (math.cos(a - wide) * r * 0.42, math.sin(a - wide) * r * 0.42), (math.cos(a) * r, math.sin(a) * r), (math.cos(a + wide) * r * 0.42, math.sin(a + wide) * r * 0.42)]) for a in k0 + np.arange(4) * TAU / 4])
    core = disc(1.05)
    big, mid = star(3.55, TAU / 4, 0.42), star(3.05, TAU / 8, 0.40)
    slab = lambda g, y, top: m.slab(g, y, 0.12, top, None, 1.2, False, "wall", (V.STONE, V.RAW))
    slab(disc(3.95).difference(disc(3.58)), 0.035, (V.STONE, V.RAW))
    slab(disc(3.58).difference(shapely.union_all([big, mid, core])), 0.022, (V.COBBLE, V.ASHBLUE))
    slab(mid.difference(shapely.union_all([big, core])), 0.036, (V.LIME, V.CLAY))
    slab(big.difference(core), 0.044, (V.LIME, V.IVORY))
    n = 48
    ring = np.array([(math.cos(t) * 3.95, 0.03, math.sin(t) * 3.95) for t in np.arange(n + 1) * TAU / n])
    m.collide([[vec(0, 0.03, 0), ring[i + 1], ring[i]] for i in range(n)])
    m.note("marks", kind="feu", p=vec(0, 0.92, 0), yaw=0.0, s=1.25)
    m.note("marks", kind="etincelles", p=vec(0, 1.35, 0), yaw=0.0)
    a = TAU / 8
    m.note("marks", kind="fire", p=vec(math.sin(a) * 1.95, 0.03, math.cos(a) * 1.95), yaw=a + math.pi)
    m.lamp((0, 2.0, 0), 2.4, hue="feu")
    m.finish(out, "brasero", 40)


# ---------------------------------------------------------------- the lay-out

def abords(out):
    """Everything around the houses, in village axes."""
    m = Town(360)
    r = m.rng
    y_at = lambda x, z: float(ground(x, z))
    taken = []                                 # what a tuft must not grow through
    wild = np.random.default_rng(77)           # the hedges have their own luck: the rest of the gardens does not move

    def line(kind, pts, variants="ab", rare=0.25, gate=(), solid=0.55, tint=0):
        """Pieces end to end along a polyline, following the ground. gate: distances (from, to) left open."""
        l0 = 0.0
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            l = math.hypot(bx - ax, bz - az)
            step = PIECE[kind]
            n = max(1, round(l / step))
            d = vec((bx - ax) / l, 0, (bz - az) / l)
            yaw = math.atan2(-d[2], d[0])
            for i in range(n):
                t0, t1 = l * i / n, l * (i + 1) / n
                mid = l0 + (t0 + t1) / 2
                if any(g0 < mid < g1 for g0, g1 in gate):
                    continue
                p = vec(ax, 0, az) + d * (t0 + t1) / 2
                a, b = (y_at(*(p + d * s * step * 0.45)[[0, 2]]) for s in (-1, 1))
                p[1] = min(a, b) + 0.25 * abs(a - b)
                k = variants[1] if r.random() < rare else variants[0]
                if kind == "haie":                   # never twice the same: other heads, other heights, a little out of line
                    q, side = wild.random(), np.cross(d, UP)
                    k = "abcde"[int(np.searchsorted((0.30, 0.56, 0.76, 0.91), q))]
                    m.part("haie_" + k, p + side * wild.uniform(-0.13, 0.13), yaw + wild.uniform(-0.13, 0.13) + (math.pi if wild.random() < 0.5 else 0), tint, r.uniform(0.96, 1.06) * wild.uniform(0.86, 1.16))
                    m.collide_box(p + UP * 0.42, d, UP, side, vec(step / 2 + 0.02, 0.42, 0.26))
                    continue
                m.part(f"{kind}_{k}", p, yaw + (math.pi if kind == "muret" and r.random() < 0.5 else 0), tint, 1.0 if kind == "piquets" else r.uniform(0.96, 1.06))
                if solid:
                    h = {"haie": 0.62, "muret": 0.46, "piquets": 0.45}[kind]
                    m.collide_box(p + UP * h, d, UP, np.cross(d, UP), vec(step / 2 + 0.02, h, {"haie": 0.30, "muret": 0.22, "piquets": 0.05}[kind]))
            l0 += l

    def border(pts, side, kinds="abcd", step=1.45, skip=()):
        """Flowers along a lane, on one side of it."""
        l0 = 0.0
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            l = math.hypot(bx - ax, bz - az)
            d = vec((bx - ax) / l, 0, (bz - az) / l)
            o = np.cross(UP, d) * side
            n = max(1, round(l / step))
            for i in range(n):
                if any(g0 < l0 + (i + 0.5) * l / n < g1 for g0, g1 in skip):
                    continue
                p = vec(ax, 0, az) + d * l * (i + 0.5) / n
                p[1] = y_at(p[0], p[2])
                m.part("massif_" + kinds[(i + int(l0)) % len(kinds)], p, math.atan2(o[0], o[2]) + r.uniform(-0.08, 0.08), 0, r.uniform(0.92, 1.12))
            l0 += l

    def grow(what, x, z, s, y=None):
        m.note("marks", kind="pousse", what=what, p=vec(x, y_at(x, z) if y is None else y, z), yaw=0.0, s=float(s))

    def sow(what, x, z, radius, n, lo=0.7, hi=1.2):
        m.note("marks", kind="semis", what=what, p=vec(x, y_at(x, z), z), yaw=0.0, r=float(radius), count=int(n), lo=float(lo), hi=float(hi))

    def ivy(house, x, z, n, w, h, y=0.0):
        """Ivy on a wall of a house, in its own axes; y = foot, n = way out."""
        o, yaw = PLACED[house]
        m.note("ivy", p=local(house, x, y + h / 2, z), n=rot(UP, yaw) @ vec(*n), w=float(w), h=float(h))

    # ------------------------------------------------ backs of the houses: flowers at the foot, ivy between the windows
    doors = {"simples": -0.3, "marees": -1.3, "lutherie": -1.2, "taillerie": 0.0}          # x of the back doors
    for name, (_, _, w, d) in HOUSES.items():
        deep = {"poste": 7.0, "etoiles": 8.8}.get(name, d)
        x, k = -w / 2 + 0.75, 0
        while x < w / 2 - 0.5:
            door = doors.get(name)
            clear = (door is None or abs(x - door) > 1.35) and not (name == "etoiles" and x > w / 2 - 2.6)
            if clear:
                p = local(name, x, 0, -deep - 0.32)
                g = y_at(p[0], p[2])
                what = ("massif_d", "tremiere", "massif_b", "massif_c", "tremiere", "massif_a")[(k + len(name)) % 6]
                m.part(what, vec(p[0], g, p[2]), PLACED[name][1] + math.pi, 0, r.uniform(0.9, 1.1))
            x += 1.42
            k += 1
    back = (0, 0, -1)
    ivy("bibliotheque", -3.6, -10.42, back, 3.2, 6.8)
    ivy("bibliotheque", 3.9, -10.42, back, 2.6, 4.4)
    ivy("cartes", 0.2, -8.62, back, 1.9, 2.8)
    ivy("cartes", 4.72, -6.6, (1, 0, 0), 2.2, 4.2)
    ivy("veillee", -2.0, -9.82, back, 3.4, 3.4)
    ivy("veillee", 6.72, -1.2, (1, 0, 0), 1.7, 5.0)
    ivy("forge", -3.4, -8.42, back, 3.4, 3.8)
    ivy("forge", 1.2, -8.42, back, 2.4, 2.6)
    ivy("lutherie", 3.72, -4.0, (1, 0, 0), 1.4, 3.0)
    ivy("poste", 0.0, -7.02, back, 1.5, 3.2)
    ivy("taillerie", 4.4, -7.62, back, 1.5, 5.6)
    ivy("etoiles", 3.6, -8.82, back, 1.5, 3.2)
    ivy("beffroi", 6.0, 3.33, (0, 0, 1), 2.0, 5.2)
    ivy("beffroi", -5.9, 3.33, (0, 0, 1), 1.7, 4.4)
    ivy("beffroi", 5.8, -3.33, (0, 0, -1), 2.2, 5.0)
    ivy("beffroi", -6.0, -3.33, (0, 0, -1), 1.8, 3.8)
    ivy("beffroi", 1.7, 2.78, (0, 0, 1), 1.7, 8.0, 5.5)
    ivy("beffroi", -1.6, -2.78, (0, 0, -1), 1.8, 6.0, 5.5)

    # ------------------------------------------------ the square: hearth, flower cart, raised beds, streamers
    for x, z in ((-29.4, -17.6), (-46.9, -15.8), (-46.6, -24.6), (-45.6, -5.2)):
        g = QUAY if x > -46 else y_at(x, z) + 0.02
        m.part("bac", (x, g, z), r.uniform(0, 1))
        grow("apple", x, z, 0.78, g + 0.38)
    for x, z, kind, a, s in ((-40.2, -13.0, "tonneau", 0.3, 0.8), (-40.4, -16.0, "caisse_a", 0.8, 0.9), (-33.4, -1.6, "caisse_b", 0.4, 0.9), (-29.7, -1.0, "tonneau_b", 0.2, 0.8), (-32.6, -20.8, "panier", 0.4, 0.0), (-29.0, -20.6, "caisse_a", 1.1, 0.9)):
        m.prop(kind, (x, QUAY, z), a, 1.0, s)
    hooks = {"mat_n": vec(-46.0, QUAY + 4.6, -19.4), "mat_s": vec(-46.3, QUAY + 4.6, 0.4), "veillee": local("veillee", -7.2, 4.9, -3.6), "biblio": local("bibliotheque", 5.62, 5.0, -3.4), "quai": bank(400.0, -8.6, QUAY + 4.6)[0], "quai_s": bank(414.2, -8.6, QUAY + 4.6)[0]}
    for p in (hooks["quai"], hooks["quai_s"]):
        q = p - UP * 4.6
        m.log(q - UP * 0.3, q + UP * 4.9, 0.085, V.OAK, V.UMBER, 8, 0.006, True, 0.75)
        m.turned(q + UP * 4.86, [(0.08, 0), (0.10, 0.04), (0.05, 0.12), (0.07, 0.20), (0.001, 0.28)], V.COPPER, V.METAL, 8)
    for a, b in (("veillee", "mat_s"), ("mat_n", "quai"), ("quai", "biblio"), ("quai_s", "mat_n"), ("quai_s", "veillee")):
        streamers(m, hooks[a], hooks[b], 1.0)

    # ------------------------------------------------ reading garden, behind the library
    g = [(-37.6, 15.6), (-47.6, 15.6), (-47.6, 3.6), (-44.0, 3.6)]
    line("haie", g, "ab", 0.35)
    line("haie", [(-41.6, 3.6), (-37.6, 3.6)], "ab", 0.35)
    border([(-46.8, 14.6), (-46.8, 4.8)], 1, "dbca")
    border([(-38.4, 14.7), (-46.0, 14.7)], 1, "bdac")
    m.prop("salon_jardin", (-42.4, y_at(-42.4, 10.4), 10.4), 0.7, 1.0, 0.7)
    grow("apple", -44.4, 11.8, 0.95)
    grow("birch", -46.2, 1.4, 0.55)
    for i, (x, z) in enumerate(((-42.8, 4.2), (-42.7, 5.4), (-42.3, 6.6), (-42.2, 7.8), (-42.3, 9.0))):
        dalle(m, x, z, 0.46, i)
    # ------------------------------------------------ Mira's garden, behind her shop
    m_ = [(-31.0, 20.4), (-43.0, 20.4), (-43.0, 24.2), (-31.0, 30.0)]
    line("piquets", m_, "ab", 0.4, tint=V.CREAM)
    line("piquets", [(-31.0, 30.0), (-31.0, 27.6)], "ab", 0.4, tint=V.CREAM)
    line("piquets", [(-31.0, 25.2), (-31.0, 20.4)], "ab", 0.4, tint=V.CREAM)
    for i in range(4):
        for j in range(2):
            x, z = -33.4 - i * 2.5, 22.0 + j * 2.1
            if z < 20.4 + 9.6 * (x + 43.6) / 12.6 - 0.2:
                m.part("rang_" + "ddcb"[(i + j) % 4], (x, y_at(x, z) + 0.02, z), 0)
    for i, (x, z) in enumerate(((-36.6, 31.8 + 0.0), (-38.2, 31.2), (-39.8, 30.5))):
        m.part("ruche", (x, y_at(x, z), z), math.pi + 0.35, (V.ASHBLUE, V.SAFFRON, V.CELADON)[i])
    sow("daisy", -38.0, 34.0, 4.5, 30)
    # ------------------------------------------------ orchard and stone wall, south-west
    line("muret", [(-49.6, 24.6), (-50.6, 35.5), (-53.4, 48.0), (-52.0, 57.6), (-40.0, 59.4), (-28.6, 57.4)], "ab", 0.5, gate=((10.5, 13.4),))
    for x, z, s in ((-35.0, 38.6, 1.05), (-34.4, 47.4, 0.95), (-41.2, 44.6, 1.1), (-47.2, 41.0, 0.95), (-47.6, 48.6, 1.05), (-41.0, 53.6, 0.9), (-33.6, 53.8, 1.0)):
        grow("apple", x, z, s)
        sow("daisy", x, z, 2.6, 14, 0.7, 1.1)
    m.prop("panier", (-39.8, y_at(-39.8, 45.6), 45.6), 0.4)
    ladder_to(m, -41.2, 44.6, y_at)
    # ------------------------------------------------ the lane to the orangery, and the inn's kitchen garden
    lane = [(-41.4, -24.6), (-41.2, -34.0), (-40.2, -48.6)]
    border([(p[0] - 2.15, p[1]) for p in lane], 1, "adbacd")
    border([(p[0] + 2.10, p[1]) for p in lane], -1, "dabcad", skip=((8.2, 10.6),))
    line("piquets", [(-37.9, -27.4), (-37.9, -31.6)], "ab", 0.35, tint=V.SILVER)
    line("piquets", [(-37.9, -34.2), (-37.9, -41.0), (-34.6, -41.0)], "ab", 0.35, tint=V.SILVER)
    for i in range(7):
        z = -28.6 - i * 1.75
        if abs(z + 33.0) > 0.8:
            m.part("rang_" + "abdcbad"[i], (-36.2, y_at(-36.2, z) + 0.02, z), 0, 0, 0.95)
    # ------------------------------------------------ on both sides of the gate
    line("muret", [(-59.8, -31.9), (-66.0, -34.0), (-73.0, -33.0), (-79.0, -28.6)], "ab", 0.5)
    line("muret", [(-49.6, -28.8), (-47.4, -33.0), (-48.6, -42.0), (-49.8, -52.0), (-49.4, -64.0)], "ab", 0.5, gate=((21.5, 24.0),))
    border([(-50.4, -28.0), (-48.4, -33.0), (-49.6, -42.0)], 1, "cbca")
    for x, z, w, n in ((-62.0, -29.5, "gazania", 26), (-58.5, -14.0, "daisy", 34), (-56.0, 2.0, "heliophila", 34), (-52.0, -38.0, "daisy", 26), (-44.0, -72.0, "heliophila", 26), (-56.0, 12.0, "gazania", 26)):
        sow(w, x, z, 4.6, n)
    grow("birch", -61.5, -38.0, 0.62); grow("birch", -64.5, -40.5, 0.5); grow("birch", -60.0, -42.0, 0.55)
    # ------------------------------------------------ the road to Port Azur, orchard and hay
    road = [(21.0, 1.6), (30.0, 3.2), (41.0, 5.0), (52.0, 7.0), (63.0, 16.6)]
    line("muret", road, "ab", 0.5, gate=((13.6, 16.2),))
    line("muret", [(38.6, 11.6), (51.0, 13.4), (60.0, 21.4)], "ab", 0.5, gate=((3.0, 5.6),))
    border([(9.6, 0.2), (20.0, 2.0)], 1, "cabd")
    line("haie", [(39.0, -26.6), (56.0, -26.6), (56.0, -2.4), (52.0, 1.0)], "ab", 0.45, gate=((26.0, 29.0),))
    for i in range(3):
        for j in range(3):
            if (i, j) != (0, 1):
                x, z = 40.6 + i * 6.0 + r.uniform(-0.5, 0.5), -21.6 + j * 6.8 + r.uniform(-0.5, 0.5)
                grow("apple", x, z, r.uniform(0.9, 1.15))
                sow("daisy", x, z, 2.8, 12, 0.7, 1.1)
    for i, x in enumerate((44.4, 46.2, 48.0, 49.8)):
        m.part("ruche", (x, y_at(x, -25.2), -25.2), 0.05 * i, (V.ASHBLUE, V.MADDER, V.CELADON, V.SAFFRON)[i])
    for x, z, s in ((42.5, 17.5, 1.0), (47.6, 20.2, 0.85)):
        m.part("meule", (x, y_at(x, z), z), x, 0, s)
    for x, z, w, n in ((30.0, -6.0, "daisy", 34), (22.0, -14.0, "heliophila", 34), (56.0, 26.0, "gazania", 30), (18.0, 48.0, "heliophila", 30), (24.0, 38.0, "daisy", 34), (12.0, -56.0, "gazania", 26), (20.0, -52.0, "daisy", 26)):
        sow(w, x, z, 4.6, n)
    # Little gardens of the east bank, between the back doors and the kitchen garden.
    line("piquets", [(12.6, 44.6), (18.4, 44.6), (18.4, 35.4), (12.6, 35.4)], "ab", 0.45, gate=((9.4, 11.8),), tint=V.CREAM)
    for z in (37.2, 39.0, 42.8):
        m.part("rang_" + "dba"[int(z) % 3], (16.4, y_at(16.4, z) + 0.02, z), 0)
    grow("apple", 20.8, 40.6, 0.95)
    border([(6.6, -13.8), (11.8, -13.8)], 1, "bd")
    line("haie", [(11.8, -4.0), (11.8, -13.0)], "ab", 0.4)
    # ------------------------------------------------ tea house: a garden to sit in, weepers over the water
    grow("weeper", -20.4, 66.8, 0.85); grow("weeper", 5.4, 74.0, 0.95); grow("weeper", 6.0, -66.0, 0.9); grow("weeper", -25.5, -70.5, 0.85)
    c = PLACED["the"][0]
    for i in range(10):
        a = 2.35 + i * 0.28
        x, z = c[0] + math.sin(a) * 5.6, c[2] + math.cos(a) * 5.6
        if y_at(x, z) > 0.2:
            m.part("massif_" + "dacb"[i % 4], (x, y_at(x, z), z), a, 0, 1.0)
    for x, z in ((-16.4, 70.6), (-14.6, 75.0)):
        toro(m, vec(x, y_at(x, z), z))
    # ------------------------------------------------ tufts along the stones and at the foot of the walls
    body, _ = paved()
    canal = Q.ribbon(336, 510, -Q.DECK - 0.3, Q.DECK + 0.3)
    foot = shapely.union_all([Polygon([tuple((local(n, sx * (w / 2 + 0.1), 0, q))[[0, 2]] * [1, -1]) for sx, q in ((-1, 0.4), (1, 0.4), (1, -d - 0.1), (-1, -d - 0.1))]) for n, (_, _, w, d) in HOUSES.items()])
    height = pave_height(body)
    edge = body.boundary.difference(canal).difference(foot.buffer(0.3))
    count = 0
    for part in getattr(edge, "geoms", [edge]):
        s = 0.2
        while s < part.length:
            p, q = part.interpolate(s), part.interpolate(min(part.length, s + 0.05))
            d = np.array([q.x - p.x, q.y - p.y])
            o = np.array([d[1], -d[0]]) / (np.linalg.norm(d) + 1e-9)
            if body.contains(Point(p.x + o[0] * 0.2, p.y + o[1] * 0.2)):
                o = -o
            k = r.uniform(-0.10, 0.26)
            x, z = p.x + o[0] * k, -(p.y + o[1] * k)
            m.part("touffe_" + "aabac"[r.integers(5)], (x, y_at(x, z) - 0.02, z), r.uniform(0, TAU), 0, r.uniform(0.75, 1.5))
            count += 1
            s += r.uniform(0.35, 0.95)
    side = foot.buffer(0.22).boundary.difference(body.buffer(0.1))
    for part in getattr(side, "geoms", [side]):
        s = 0.2
        while s < part.length:
            p = part.interpolate(s)
            m.part("touffe_" + "aab"[r.integers(3)], (p.x, y_at(p.x, -p.y) - 0.02, -p.y), r.uniform(0, TAU), 0, r.uniform(0.8, 1.5))
            count += 1
            s += r.uniform(0.5, 1.2)
    print(f"  {count} touffes")
    m.finish(out, "abords", 24, False)


def moved(m, fill):
    """What fill() makes for a room, kept with the outside surfaces."""
    before = len(m.parts["wood"])
    fill()
    m.parts["wall"] += m.parts["wood"][before:]
    del m.parts["wood"][before:]


def streamers(m, a, b, sag):
    """A line of little flags, cut from the coats of a whole village."""
    l = np.linalg.norm(b - a)
    at = lambda t: a + (b - a) * t - UP * sag * 4 * t * (1 - t)
    m.tube([at(t) for t in np.linspace(0, 1, 17)], 0.008, V.FLAX, V.LINEN, 4)
    n = int(l / 0.42)
    d = unit((b - a) * [1, 0, 1])
    for i in range(n):
        p = at((i + 0.5) / n)
        w, h = 0.135, 0.34 + m.rng.uniform(-0.03, 0.03)
        P = np.array([[p + d * u * w * (1 - 0.92 * v) - UP * h * v for v in (0, 0.5, 1)] for u in (-1, 0, 1)])
        m.sheet(P, V.LINEN, (V.MADDER, V.CREAM, V.PETROL, V.SAFFRON, V.CREAM, V.ROSE, V.FIR)[i % 7], np.array([0.05, 0.5, 1.0])[None, :] * np.ones((3, 1)))


def dalle(m, x, z, r, k):
    """Stepping stone in the grass."""
    a = k * 1.7
    m.stone((x, float(ground(x, z)) + 0.01, z), (r * 2.0, 0.10, r * 1.5), x=(math.cos(a) * 0.98, 0, math.sin(a)), jitter=0.05, bevel=0.03)


def ladder_to(m, x, z, y_at):
    """Picking ladder leaning in an apple tree."""
    g = y_at(x + 1.2, z + 0.5)
    for s in (-1, 1):
        m.beam((x + 1.2, g - 0.05, z + 0.5 + s * 0.24), (x + 0.3, g + 2.5, z + 0.35 + s * 0.13), 0.05, 0.05, V.HONEY)
    for i in range(7):
        t = (i + 0.8) / 7.6
        w = 0.24 - 0.11 * t
        c = vec(x + 1.2 - 0.9 * t, g + 2.5 * t, z + 0.5 - 0.15 * t)
        m.beam(c - Z * w, c + Z * w, 0.035, 0.035, V.HONEY)


def toro(m, p):
    """Stone lantern of the tea garden."""
    m.stone(p + UP * 0.08, (0.56, 0.22, 0.56))
    m.turned(p + UP * 0.18, [(0.17, 0), (0.13, 0.06), (0.11, 0.50), (0.15, 0.56), (0.27, 0.62), (0.28, 0.70)], 0, V.STONE, 8)
    for a in (0.785, 2.356, 3.927, 5.498):
        m.beam(p + vec(math.sin(a) * 0.19, 0.88, math.cos(a) * 0.19), p + vec(math.sin(a) * 0.19, 1.20, math.cos(a) * 0.19), 0.07, 0.07, 0, V.STONE)
    m.turned(p + UP * 1.18, [(0.42, 0.02), (0.44, 0.07), (0.20, 0.22), (0.08, 0.27), (0.09, 0.36), (0.001, 0.44)], 0, V.STONE, 8)
    m.part("lampion", p + UP * 1.22, 0, s=0.55)
    m.lamp(p + UP * 1.05, 0.9)
    m.collide_box(p + UP * 0.8, X, UP, Z, vec(0.26, 0.8, 0.26))


MODELS = {"abords": abords, "charrette": charrette, "cabine": cabine, "brasero": brasero, "tremiere": tremiere, "bac": bac, "ruche": ruche, "meule": meule}
MODELS |= {"haie_" + k: haie(k) for k in "abcde"} | {"muret_" + k: muret(k) for k in "ab"} | {"piquets_" + k: piquets(k) for k in "ab"}
MODELS |= {"massif_" + k: massif(k) for k in "abcd"} | {"touffe_" + k: touffe(k) for k in "abc"}

if __name__ == "__main__":
    main(MODELS, sys.argv)
