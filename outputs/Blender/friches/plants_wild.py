"""Petites plantes propres aux régions de la grande carte : bruyère, ajonc, oyat, massette, nénuphar,
champignons, marguerites, gazanias, héliophiles, coquelicots, bleuets, reines-des-prés, iris, trèfle,
solidages, plumets, hortensias, tournesols, liserons.

    blender -b --factory-startup --python-exit-code 1 -P plants_wild.py -- sprigs     brins de bruyère et d'ajonc photographiés
    python pack_plants.py wild                                                        une image par plante (couches 10 et suivantes de « under »)
    blender -b --factory-startup --python-exit-code 1 -P plants_wild.py -- meshes [bake]   wild.glb + atlas lointain « wild »
    python pack_plants.py atlas wild

Conventions de plants_under.py : <plante><n>_near et <plante><n>_far, UV2.x = couche de la texture.
"""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plants_kit as kit  # noqa: E402
import plants_under as base  # noqa: E402

FIRST = 10                # layers 0..9 belong to plants_under.py
LAYERS = ["heather", "gorse", "cattail", "lily", "mushroom", "daisy", "gazania", "glade", "posy", "verge"]
POSY = ["poppy", "cornflower", "meadowsweet", "iris", "clover", "marram"]        # six plants drawn on one layer
VERGE = ["goldenrod", "plume", "hydrangea", "sunflower", "bindweed"]    # five more on the next
GLADE = ["bluebell", "foxglove", "lupin", "thrift", "wrack", "shell", "sedge"]    # woods, hills and the strand
SCANS = {                 # scan, objects, scale, triangles kept
    "gazania": ("flower_gazania", ["flower_gazania_a_LOD0", "flower_gazania_c_LOD0", "flower_gazania_f_LOD0"], 1.6, 700),
}
SHEET = 8, 8, 256         # far atlas: two views per plant
UP = np.array([0.0, 0.0, 1.0])


class Build:
    """Pieces of a plant with everything the shader wants: soup, normals, (light, sway, chance, tip)."""

    def __init__(self):
        self.v, self.t, self.uv, self.nor, self.col, self.n = [], [], [], [], [], 0

    def add(self, v, t, uv, normal, light=1.0, sway=0.0, chance=0.5, tip=1.0):
        v, t = np.asarray(v, float), np.asarray(t)
        c = np.empty((len(v), 4))
        for k, value in enumerate((light, sway, chance, tip)):
            c[:, k] = value
        self.v.append(v)
        self.t.append(t + self.n)
        self.uv.append(np.asarray(uv, float)[t])
        self.nor.append(kit.norm(np.broadcast_to(np.asarray(normal, float), v.shape))[t])
        self.col.append(np.clip(c, 0, 1)[t])
        self.n += len(v)

    def out(self):
        s = kit.Soup(np.concatenate(self.v), np.concatenate(self.t), np.concatenate(self.uv))
        return s, np.concatenate(self.nor), np.concatenate(self.col)


def at(box, s, t):
    """Point of a box of the layer (fractions, y down): s to the right, t upwards."""
    x0, y0, x1, y1 = box
    return np.stack([x0 + np.asarray(s) * (x1 - x0), 1 - y1 + np.asarray(t) * (y1 - y0)], -1)


def strip(b, line, widths, side, box, normal, light, sway, chance, tip):
    """A ribbon along a line."""
    n = len(line)
    t = np.linspace(0, 1, n)
    v = np.stack([line - side * widths[:, None] / 2, line + side * widths[:, None] / 2], 1).reshape(-1, 3)
    uv = np.stack([at(box, np.zeros(n), t), at(box, np.ones(n), t)], 1).reshape(-1, 2)
    tri = [q for j in range(n - 1) for q in ((2 * j, 2 * j + 1, 2 * j + 3), (2 * j, 2 * j + 3, 2 * j + 2))]
    two = lambda a: np.repeat(np.broadcast_to(a, n), 2)
    b.add(v, tri, uv, normal, two(light), two(sway), chance, two(tip))


def lathe(b, foot, axis, rings, sides, box, chance, light=(1.0, 1.0), sway=(0.0, 0.0), tip=(1.0, 1.0), radial=False, down=False):
    """Turn a profile [(radius, height)] around an axis. radial: the picture is seen from above."""
    axis = axis / np.linalg.norm(axis)
    side = kit.norm(np.cross(axis, [0.2, 0.97, 0.1]))
    other = np.cross(axis, side)
    a = np.arange(sides) * 2 * np.pi / sides
    ring = np.cos(a)[:, None] * side + np.sin(a)[:, None] * other
    rings = np.asarray(rings, float)
    v = (foot + axis * rings[:, 1:2])[:, None] + ring[None] * rings[:, 0][:, None, None]
    m = len(rings)
    far = rings[:, 0].max()
    if radial:
        rr = rings[:, 0][:, None] / far * 0.49
        uv = at(box, 0.5 + rr * np.cos(a)[None], 0.5 + rr * np.sin(a)[None])
    else:
        uv = at(box, np.broadcast_to(np.abs(np.linspace(-1, 1, sides))[None], (m, sides)), np.broadcast_to(np.linspace(0, 1, m)[:, None], (m, sides)))
    slope = np.gradient(rings[:, 0]), np.gradient(rings[:, 1])
    normal = ring[None] * slope[1][:, None, None] - axis * slope[0][:, None, None]
    if down:
        normal = -np.abs(normal * [0, 0, 1]) - ring[None] * 0.2
    tri = []
    for j in range(m - 1):
        for k in range(sides):
            p, q = j * sides + k, j * sides + (k + 1) % sides
            tri += [(p, q, q + sides), (p, q + sides, p + sides)]
    grade = lambda pair: np.repeat(np.linspace(pair[0], pair[1], m), sides)
    b.add(v.reshape(-1, 3), tri, uv.reshape(-1, 2), normal.reshape(-1, 3), grade(light), grade(sway), chance, grade(tip))


# ------------------------------------------------------------------ sprigs, photographed

SWATCH = {"stem": 0, "green": 1, "pale": 2, "mauve": 3, "rose": 4, "yellow": 5, "amber": 6, "dry": 7}
TONES = [(0.20, 0.13, 0.08), (0.17, 0.25, 0.09), (0.34, 0.40, 0.18), (0.52, 0.27, 0.53), (0.70, 0.44, 0.62), (0.86, 0.66, 0.06), (0.80, 0.46, 0.05), (0.42, 0.31, 0.19)]


def palette():
    path = kit.BAKE / "wild_palette.png"
    r = np.random.default_rng(2)
    px = np.ones((32, 256, 4), np.float32)
    for i, c in enumerate(TONES):
        px[:, i * 32:(i + 1) * 32, :3] = np.array(c) * r.uniform(0.75, 1.25, (32, 32, 1))
    im = bpy.data.images.new("palette", 256, 32)
    im.pixels.foreach_set(px.ravel())
    im.filepath_raw, im.file_format = str(path), "PNG"
    im.save()
    return path


def blob(center, axis, long, wide, tone, r):
    """An eight-sided grain: floret, bud, needle."""
    axis = kit.norm(axis)
    a = kit.norm(np.cross(axis, r.normal(size=3)))
    c = np.cross(axis, a)
    v = np.array([center - axis * long / 2, center + a * wide, center + c * wide, center - a * wide, center - c * wide, center + axis * long / 2])
    t = np.array([(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (5, 1, 2), (5, 2, 3), (5, 3, 4), (5, 4, 1)])
    uv = np.array([(SWATCH[tone] + 0.2 + 0.6 * r.random()) / 8, r.uniform(0.1, 0.9)])
    return kit.Soup(v, t, np.broadcast_to(uv, (8, 3, 2)).copy())


def sprig(kind, r):
    """A fan of sprigs filling a cell (-1..1), growing up."""
    parts = []
    count = 13 if kind == "heather" else 8
    for k in range(count):
        lean = np.radians((k / (count - 1) - 0.5) * (74 if kind == "heather" else 88) + r.normal() * 6)
        length = (1.72 if kind == "heather" else 1.6) * np.cos(lean * 0.8) * r.uniform(0.68, 1.0)
        n = 26
        t = np.linspace(0, 1, n)
        bend = lean * (0.75 + 0.45 * t)
        x = np.cumsum(np.sin(bend)) * length / n + r.uniform(-0.12, 0.12)
        y = np.cumsum(np.cos(bend)) * length / n - 0.98
        z = np.full(n, r.uniform(-0.25, 0.25))
        line = np.stack([x, y, z], 1)
        d = kit.norm(np.gradient(line, axis=0))
        for i in range(n - 1):
            parts.append(blob((line[i] + line[i + 1]) / 2, d[i], length / n * 1.3, 0.011 * (1.3 - t[i]), "stem", r))
        bloom = r.uniform(0.3, 0.5) if r.random() < 0.85 else 0.9
        for i in range(2, n):
            for q in range(7 if kind == "heather" else 9):
                a = r.uniform(0, 2 * np.pi)
                out = kit.norm(np.array([-d[i][1], d[i][0], 0]) * np.cos(a) + UP * np.sin(a))
                p = line[i] + d[i] * r.uniform(-0.5, 0.5) * length / n
                if t[i] > bloom and r.random() < (0.85 if kind == "heather" else 0.42):
                    if kind == "heather":
                        tone = "mauve" if r.random() < 0.62 else ("rose" if r.random() < 0.8 else "dry")
                        parts.append(blob(p + out * 0.040 * (1.25 - 0.6 * t[i]), out + d[i] * 0.5, 0.058, 0.019, tone, r))
                    else:
                        for side in (-1, 1):
                            parts.append(blob(p + out * 0.07 + d[i] * 0.02 * side, out + d[i] * 0.6 * side, 0.085, 0.032, "yellow" if r.random() < 0.85 else "amber", r))
                elif kind == "heather":
                    parts.append(blob(p + out * 0.022, out * 0.7 + d[i], 0.05, 0.007, "green" if r.random() < 0.7 else "pale", r))
                else:
                    parts.append(blob(p + out * 0.06, out + d[i] * 0.7, 0.15, 0.007, "green" if r.random() < 0.75 else "pale", r))
    s = kit.join(parts)
    s.v[:, :2] = np.clip(s.v[:, :2], -0.985, 0.985)
    s.mat[:] = 0
    return s


def sprigs():
    kit.reset()
    colours = palette()
    for kind in ("heather", "gorse"):
        r = np.random.default_rng(5 if kind == "heather" else 6)
        kit.bake(kind, [sprig(kind, r) for _ in range(4)], 2, 2, 512, [(colours, None, None)], 0.10)


# ------------------------------------------------------------------ plants

def quarter(i):
    x, y = i % 2 * 0.5, i // 2 * 0.5
    return (x + 0.004, y + 0.004, x + 0.496, y + 0.496)


def tufts(r, count, tall, reach, size, lean):
    """Cards showing a fan of sprigs, planted in rings and leaning outwards (heather, gorse)."""
    b = Build()
    for k in range(count):
        u = (k + 0.5) / count
        a = k * 2.39996 + r.uniform(-0.3, 0.3)
        out = np.array([np.cos(a), np.sin(a), 0])
        tilt = lean * u ** 0.8 * r.uniform(0.8, 1.15)
        up = kit.norm(UP * np.cos(tilt) + out * np.sin(tilt))
        turn = a + np.pi / 2 + r.uniform(-0.9, 0.9)
        side = kit.norm(np.cross(up, np.array([np.cos(turn), np.sin(turn), 0.0]) + 1e-6))
        h = size * r.uniform(0.8, 1.12)
        foot = out * reach * u ** 0.7 + UP * (tall * r.uniform(0.0, 1.0) * (1 - u ** 2) - 0.03)
        line = np.array([foot, foot + up * h * 0.5, foot + up * h - UP * h * 0.05 * tilt])
        light = np.array([0.42, 0.75, 1.0])
        height = np.clip(line[:, 2] / (tall + size), 0, 1)
        normal = np.repeat(kit.norm(line - UP * (tall + size) * 0.15) + UP * 0.5, 2, 0)
        strip(b, line, np.full(3, h), side, quarter(int(r.integers(4))), normal, light, height ** 1.5 * 0.6, r.random(), np.linspace(0, 1, 3))
    return b.out()


BLADES = [(0.0, 0.0, 0.25, 1.0), (0.25, 0.0, 0.5, 1.0)]
VELVET, STALK = (0.5, 0.0, 0.75, 1.0), (0.75, 0.0, 1.0, 1.0)


def cattail(r):
    b = Build()
    for k in range(int(r.integers(3, 6))):
        a, d = r.uniform(0, 2 * np.pi), r.uniform(0.02, 0.22)
        foot = np.array([np.cos(a) * d, np.sin(a) * d, -0.15])
        axis = kit.norm(np.array([np.cos(a), np.sin(a), 0]) * r.uniform(0.0, 0.10) + UP)
        h, c = r.uniform(1.55, 2.15), r.random()
        sway = lambda z0, z1: tuple(np.clip(np.array([z0, z1]) / 2.0, 0, 1) ** 1.6 * 0.8)
        lathe(b, foot, axis, [(0.006, 0), (0.005, h)], 4, STALK, c, (0.5, 1.0), sway(0, h))
        head = r.uniform(0.15, 0.22)
        lathe(b, foot + axis * h, axis, [(0.004, 0), (0.0125, 0.012), (0.0145, head * 0.5), (0.0125, head - 0.012), (0.003, head)], 7, VELVET, c, sway=sway(h, h + head))
        lathe(b, foot + axis * (h + head), axis, [(0.0035, 0), (0.0045, 0.05), (0.001, 0.13)], 4, STALK, c, sway=sway(h + head, h + head))
    for k in range(9):
        a, d = r.uniform(0, 2 * np.pi), r.uniform(0.0, 0.2)
        out = np.array([np.cos(a), np.sin(a), 0])
        h, bend, t = r.uniform(1.2, 1.95), r.uniform(0.08, 0.55), np.linspace(0, 1, 5)
        line = out * d + out * (bend * t ** 2.4)[:, None] + UP * (h * (t - 0.22 * bend * t ** 3))[:, None] - UP * 0.15
        turn = a + np.pi / 2 + r.uniform(-0.6, 0.6)
        side = np.array([np.cos(turn), np.sin(turn), 0])
        strip(b, line, 0.021 * np.array([1.0, 1.05, 0.95, 0.7, 0.08]), side, BLADES[k % 2], np.cross(side, UP) + UP * 0.6, 0.45 + 0.55 * t, (t * h / 2.0) ** 1.6 * 0.8, r.random(), t)
    return b.out()


def lily(r, bloom):
    """Pads touching each other's rims, and a white flower now and then."""
    b, spots = Build(), []
    while len(spots) < 13:
        size = r.uniform(0.09, 0.21)
        p = np.array([*(r.normal(size=2) * 0.42), 0.0])
        if all(np.linalg.norm(p - q) > (size + s) * 0.86 for q, s in spots):
            spots.append((p, size))
    for i, (p, size) in enumerate(spots):
        n, turn = 15, r.uniform(0, 2 * np.pi)
        a = np.linspace(0.13, 2 * np.pi - 0.13, n)
        rim = size * (1 + 0.035 * np.sin(a * 5 + turn))
        lift = 0.010 * np.sin(a * 3 + turn * 2).clip(0)
        c, s = np.cos(a + turn), np.sin(a + turn)
        v = np.concatenate([[p + UP * 0.012], p + np.stack([c * rim * 0.62, s * rim * 0.62, np.full(n, 0.010)], 1), p + np.stack([c * rim, s * rim, 0.012 + lift], 1)])
        box = quarter(i % 2)
        ray = lambda k: at(box, 0.5 + 0.485 * k * np.cos(a), 0.5 + 0.485 * k * np.sin(a))
        uv = np.concatenate([at(box, [0.5], [0.5]), ray(0.62), ray(1.0)])
        tri = [(0, 1 + k, 2 + k) for k in range(n - 1)]
        tri += [q for k in range(n - 1) for q in ((1 + k, 1 + n + k, 2 + n + k), (1 + k, 2 + n + k, 2 + k))]
        b.add(v, tri, uv, UP, 1.0, 0.0, r.random(), np.r_[0.0, np.full(n, 0.35), np.ones(n)])
    for k in range(bloom):
        p = spots[k * 4][0] + np.array([0.05, 0.03, 0.02])
        for ring, (count, tilt, long) in enumerate(((9, 0.35, 0.095), (8, 0.75, 0.085), (6, 1.12, 0.065))):
            for q in range(count):
                a = (q + 0.5 * ring) * 2 * np.pi / count + r.uniform(-0.1, 0.1)
                out = np.array([np.cos(a), np.sin(a), 0])
                t = np.linspace(0, 1, 3)
                line = p + out * (0.012 + long * np.cos(tilt) * t)[:, None] + UP * (0.01 + long * np.sin(tilt) * t ** 1.3)[:, None]
                strip(b, line, long * np.array([0.22, 0.42, 0.10]), np.cross(UP, out), quarter(2), UP * 0.8 + out * 0.3, 1.0, 0.0, 0.5, 0.4 + 0.6 * t)
        lathe(b, p + UP * 0.012, UP, [(0.016, 0), (0.02, 0.02), (0.006, 0.032)], 8, quarter(3), 0.5, radial=True)
    return b.out()


def mushroom(r, kind):
    """Bells of the damp wood in troops (kind 0), or a few stout caps (kind 1)."""
    b, spots = Build(), []
    count = 15 if kind == 0 else 4
    while len(spots) < count:
        p = r.normal(size=2) * (0.13 if kind == 0 else 0.16)
        if all(np.hypot(*(p - q)) > (0.034 if kind == 0 else 0.13) for q in spots):
            spots.append(p)
    for p in spots:
        foot = np.array([*p, -0.02])
        axis = kit.norm(np.array([*(p * 1.4 + r.normal(size=2) * 0.12), 1.0]))
        c = r.random()
        if kind == 0:
            h, w = r.uniform(0.06, 0.15), r.uniform(0.018, 0.034)
            cap = [(w, 0.0), (w * 0.93, w * 0.45), (w * 0.72, w * 0.95), (w * 0.38, w * 1.25), (0.001, w * 1.36)]
            stalk = [(0.0042, 0), (0.0032, h * 0.5), (0.0034, h)]
        else:
            h, w = r.uniform(0.06, 0.10), r.uniform(0.045, 0.085)
            cap = [(w * 0.96, -w * 0.08), (w, w * 0.08), (w * 0.86, w * 0.36), (w * 0.5, w * 0.55), (0.001, w * 0.6)]
            stalk = [(w * 0.36, 0), (w * 0.28, h * 0.45), (w * 0.24, h)]
        lathe(b, foot, axis, stalk, 6, quarter(3), c, (0.5, 0.8), tip=(0.0, 0.4))
        head = foot + axis * (h - w * 0.05)
        lathe(b, head, axis, cap, 9, quarter(kind), c, (0.85, 1.0), tip=(0.7, 1.0), radial=True)
        lathe(b, head, axis, [(0.002, w * 0.12), (w * 0.97, 0.001)], 9, quarter(2), c, (0.35, 0.5), tip=(0.9, 0.9), radial=True, down=True)
    return b.out()


def daisy(r):
    b = Build()
    count = int(r.integers(8, 14))
    for k in range(count):
        a, d = k * 2.39996, 0.16 * np.sqrt((k + 0.3) / count)
        out = np.array([np.cos(a), np.sin(a), 0])
        h, lean, c = r.uniform(0.24, 0.46), r.uniform(0.0, 0.35), r.random()
        axis = kit.norm(UP + out * lean + np.array([*(r.normal(size=2) * 0.06), 0]))
        foot = out * d - UP * 0.02
        lathe(b, foot, axis, [(0.0026, 0), (0.0018, h)], 3, (0.86, 0.70, 0.98, 0.98), c, (0.5, 0.9), (0.0, 0.14), (0.0, 0.8))
        top, size = foot + axis * h, r.uniform(0.026, 0.038)
        n = kit.norm(axis + r.normal(size=3) * 0.25 + np.array([0.12, 0.0, 0.2]))
        s = kit.norm(np.cross(n, [0.3, 0.9, 0.1]))
        q = np.cross(n, s)
        i = int(r.integers(6))
        box = (i % 3 / 3, i // 3 / 3, (i % 3 + 1) / 3, (i // 3 + 1) / 3)
        g = [(-1, -1), (0, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]
        v = [top + (s * x + q * y) * size + n * (0.006 * (x * x + y * y) - 0.002) for x, y in g]
        uv = at(box, [0.5 + 0.5 * x for x, _ in g], [0.5 + 0.5 * y for _, y in g])
        tri = [t for y in (0, 1) for x in (0, 1) for t in ((y * 3 + x, y * 3 + x + 1, y * 3 + x + 4), (y * 3 + x, y * 3 + x + 4, y * 3 + x + 3))]
        b.add(v, tri, uv, n + UP * 0.4, 1.0, 0.15, c, 1.0)
    for k in range(16):
        a = k * 2.39996 + 0.5
        out = np.array([np.cos(a), np.sin(a), 0])
        long, t = r.uniform(0.09, 0.19), np.linspace(0, 1, 4)
        line = out * (0.05 + long * 0.75 * t)[:, None] + UP * (long * (0.75 * t - 0.5 * t ** 2) - 0.01)[:, None]
        i = int(r.integers(5))
        strip(b, line, long * np.full(4, 0.24), np.cross(UP, out), (i * 0.17, 0.69, i * 0.17 + 0.165, 1.0), UP + out * 0.25, 0.5 + 0.4 * t, 0.05 * t, r.random(), t)
    return b.out()


def posy(i):
    """A cell of the drawn layer, 4 x 4."""
    x, y = i % 4 / 4, i // 4 / 4
    return (x + 0.003, y + 0.003, x + 0.247, y + 0.247)


def grid(b, center, n, size, box, cup, chance, light=1.0, sway=0.1, turn=0.0):
    """A flower seen from above, on a little cup of nine points."""
    s = kit.norm(np.cross(n, [np.cos(turn), np.sin(turn), 0.1]))
    q = np.cross(n, s)
    g = [(-1, -1), (0, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]
    v = [center + (s * x + q * y) * size + n * cup * (x * x + y * y) for x, y in g]
    uv = at(box, [0.5 + 0.5 * x for x, _ in g], [0.5 + 0.5 * y for _, y in g])
    tri = [t for y in (0, 1) for x in (0, 1) for t in ((y * 3 + x, y * 3 + x + 1, y * 3 + x + 4), (y * 3 + x, y * 3 + x + 4, y * 3 + x + 3))]
    b.add(v, tri, uv, n + UP * 0.4, light, sway, chance, 1.0)


def stems(r, count, reach, low, high, lean):
    """Feet and directions of the stems of a clump: (foot, axis, height, chance)."""
    for k in range(count):
        a, d = k * 2.39996 + r.uniform(-0.3, 0.3), reach * np.sqrt((k + 0.3) / count)
        out = np.array([np.cos(a), np.sin(a), 0])
        yield out * d - UP * 0.02, kit.norm(UP + out * r.uniform(0, lean) + np.array([*(r.normal(size=2) * 0.05), 0])), r.uniform(low, high), r.random()


def foliage(b, r, count, box, reach, long, wide, rise=0.75, bend=0.5):
    """Leaves around the foot of a clump."""
    for k in range(count):
        a = k * 2.39996 + 0.7
        out = np.array([np.cos(a), np.sin(a), 0])
        size, t = r.uniform(*long), np.linspace(0, 1, 4)
        line = out * (reach * r.random() + size * 0.75 * t)[:, None] + UP * (size * (rise * t - bend * t ** 2) - 0.01)[:, None]
        strip(b, line, size * np.full(4, wide), np.cross(UP, out), box, UP + out * 0.25, 0.45 + 0.45 * t, 0.10 * t, r.random(), t)


def poppy(r):
    b = Build()
    for foot, axis, h, c in stems(r, int(r.integers(6, 9)), 0.17, 0.34, 0.62, 0.35):
        lathe(b, foot, axis, [(0.0022, 0), (0.0016, h)], 3, posy(12), c, (0.45, 0.9), (0.0, 0.22), (0.0, 0.8))
        top = foot + axis * h
        if r.random() < 0.18:              # a bud, hanging its head
            lathe(b, top, kit.norm(-UP + axis * 0.4), [(0.003, 0), (0.009, 0.010), (0.008, 0.022), (0.001, 0.030)], 5, posy(12), c, (0.8, 1.0), (0.22, 0.22))
            continue
        n = kit.norm(axis + r.normal(size=3) * 0.28 + np.array([0.1, 0, 0.1]))
        s = kit.norm(np.cross(n, [0.3, 0.9, 0.1]))
        q, long, open_ = np.cross(n, s), r.uniform(0.036, 0.050), r.uniform(0.45, 1.0)
        for k in range(4):
            a = k * np.pi / 2 + r.uniform(-0.12, 0.12)
            out = s * np.cos(a) + q * np.sin(a)
            t = np.linspace(0, 1, 4)
            line = top + out * (long * (0.06 + open_ * t))[:, None] + n * (long * ((1.15 - open_) * t + 0.10 * k % 2 * 0.1 - 0.25 * open_ * t ** 3))[:, None]
            strip(b, line, long * np.full(4, 1.75), np.cross(n, out), posy(int(r.integers(2))), n * 0.7 + out * 0.35 + UP * 0.3, 0.75 + 0.25 * t, 0.22, c, 0.3 + 0.7 * t)
        grid(b, top + n * 0.006, n, 0.014, posy(11), 0.0, c, sway=0.22)
    foliage(b, r, 11, posy(13), 0.10, (0.12, 0.24), 0.42)
    return b.out()


def cornflower(r):
    b = Build()
    for foot, axis, h, c in stems(r, int(r.integers(9, 13)), 0.19, 0.38, 0.72, 0.32):
        lathe(b, foot, axis, [(0.0024, 0), (0.0016, h)], 3, posy(12), c, (0.45, 0.9), (0.0, 0.25), (0.0, 0.8))
        top = foot + axis * h
        lathe(b, top - axis * 0.012, axis, [(0.002, 0), (0.0065, 0.006), (0.0045, 0.016)], 5, posy(12), c, (0.7, 0.8), (0.25, 0.25))
        n = kit.norm(axis + r.normal(size=3) * 0.22 + np.array([0.1, 0, 0.12]))
        grid(b, top + axis * 0.004, n, r.uniform(0.024, 0.034), posy(2 + int(r.integers(2))), 0.008, c, sway=0.25, turn=r.uniform(0, 6))
        for k in range(3):                 # narrow grey-green leaves along the stem
            a, z, long = r.uniform(0, 6.28), h * r.uniform(0.1, 0.7), r.uniform(0.08, 0.15)
            out, t = np.array([np.cos(a), np.sin(a), 0]), np.linspace(0, 1, 3)
            line = foot + axis * z + out * (long * 0.5 * t)[:, None] + UP * (long * (0.9 * t - 0.4 * t ** 2))[:, None]
            strip(b, line, 0.008 * np.array([1.0, 0.9, 0.1]), np.cross(UP, out), posy(15), UP * 0.6 + out * 0.6, 0.6 + 0.35 * t, 0.25 * z / h, c, t)
    return b.out()


def meadowsweet(r):
    b = Build()
    for foot, axis, h, c in stems(r, int(r.integers(5, 8)), 0.16, 0.62, 1.05, 0.22):
        lathe(b, foot, axis, [(0.0036, 0), (0.0022, h)], 3, posy(12), c, (0.4, 0.9), (0.0, 0.4), (0.0, 0.8))
        size, turn = r.uniform(0.13, 0.20), r.uniform(0, np.pi)
        for k in range(2):
            side = np.array([np.cos(turn + k * np.pi / 2), np.sin(turn + k * np.pi / 2), 0])
            line = foot + axis * (h - size * 0.35) + (axis + side * 0.08) * (size * np.linspace(0, 1, 3))[:, None]
            strip(b, line, np.full(3, size), side, posy(4 + int(r.integers(2))), np.cross(side, axis) * 0.25 + UP, np.array([0.7, 0.9, 1.0]), 0.42, c, 1.0)
        for k in range(5):
            a, z, long = k * 2.4 + c * 6, h * (0.12 + 0.15 * k), r.uniform(0.10, 0.19) * (1.15 - 0.12 * k)
            out, t = np.array([np.cos(a), np.sin(a), 0]), np.linspace(0, 1, 4)
            line = foot + axis * z + out * (long * 0.9 * t)[:, None] + UP * (long * (0.45 * t - 0.6 * t ** 2))[:, None]
            strip(b, line, np.full(4, long * 0.55), np.cross(UP, out), posy(14), UP + out * 0.2, 0.5 + 0.4 * t, 0.4 * z / h, c, t)
    return b.out()


def iris(r):
    b = Build()
    for k in range(13):                    # swords
        a, d = k * 2.39996, 0.13 * np.sqrt((k + 0.3) / 13)
        out = np.array([np.cos(a), np.sin(a), 0])
        h, bend, t = r.uniform(0.42, 0.84), r.uniform(0.03, 0.30), np.linspace(0, 1, 5)
        line = out * d + out * (bend * t ** 2.3)[:, None] + UP * (h * (t - 0.18 * bend * t ** 3) - 0.04)[:, None]
        turn = a + np.pi / 2 + r.uniform(-0.8, 0.8)
        side = np.array([np.cos(turn), np.sin(turn), 0])
        strip(b, line, 0.024 * np.array([0.9, 1.05, 1.0, 0.7, 0.06]), side, posy(15), np.cross(side, UP) + UP * 0.5, 0.45 + 0.55 * t, (t * h) ** 1.6 * 0.5, r.random(), t)
    for foot, axis, h, c in stems(r, int(r.integers(3, 6)), 0.10, 0.62, 0.92, 0.22):
        lathe(b, foot, axis, [(0.0045, 0), (0.003, h)], 4, posy(12), c, (0.5, 0.9), (0.0, 0.32), (0.0, 0.8))
        top, long, t = foot + axis * h, r.uniform(0.050, 0.068), np.linspace(0, 1, 5)
        for k in range(3):
            a = c * 6 + k * 2 * np.pi / 3
            out = np.array([np.cos(a), np.sin(a), 0])
            line = top + out * (long * 1.05 * np.sin(t * 1.9))[:, None] + UP * (long * (0.55 * np.sin(t * 2.4) - 0.95 * t ** 2.2))[:, None]
            strip(b, line, np.full(5, long * 0.86), np.cross(UP, out), posy(6), UP * 0.8 + out * 0.5, 0.95, 0.32, c, 0.3 + 0.7 * t)
            out = np.array([np.cos(a + 1.05), np.sin(a + 1.05), 0])
            line = top + out * (long * 0.42 * np.sin(t * 2.6))[:, None] + UP * (long * 1.35 * t)[:, None]
            strip(b, line, np.full(5, long * 0.9), np.cross(UP, out), posy(7), UP * 0.5 + out * 0.8, 0.85 + 0.15 * t, 0.34, c, 0.3 + 0.7 * t)
    return b.out()


def clover(r, heads):
    """A mat of leaves at ankle height, with white heads standing just above."""
    b = Build()
    for k in range(58):
        a, d = k * 2.39996, 0.34 * np.sqrt((k + 0.5) / 58) + r.normal() * 0.015
        z = r.uniform(0.022, 0.075) * (1.15 - 0.5 * d / 0.34)
        n = kit.norm(UP + np.array([*(r.normal(size=2) * 0.30), 0]))
        s = kit.norm(np.cross(n, [np.cos(a * 3), np.sin(a * 3), 0.05]))
        q, size, p = np.cross(n, s), r.uniform(0.019, 0.034), np.array([np.cos(a) * d, np.sin(a) * d, z])
        v = [p - s * size - q * size, p + s * size - q * size, p + s * size + q * size, p - s * size + q * size]
        b.add(v, [(0, 1, 2), (0, 2, 3)], at(posy(8 + 0 * int(r.random() < 0.45)), [0, 1, 1, 0], [0, 0, 1, 1]), n, 0.55 + 0.45 * min(z / 0.06, 1), 0.02, r.random(), 0.6)
    for foot, axis, h, c in stems(r, heads, 0.26, 0.07, 0.13, 0.35):
        lathe(b, foot, axis, [(0.0016, 0), (0.0012, h)], 3, posy(12), c, (0.5, 0.9), (0.0, 0.05), (0.0, 0.5))
        size, top = r.uniform(0.011, 0.016), foot + axis * h
        for k in range(3):
            side = np.array([np.cos(c * 3 + k * np.pi / 3), np.sin(c * 3 + k * np.pi / 3), 0])
            strip(b, top + axis * (size * np.array([-0.8, 1.2]))[:, None], np.full(2, size * 2), side, posy(10), np.cross(side, axis) * 0.3 + UP, np.array([0.8, 1.0]), 0.05, c, 1.0)
        grid(b, top + axis * size * 0.4, axis, size * 0.95, posy(10), -size * 0.3, c, sway=0.05)
    return b.out()


def goldenrod(r):
    b = Build()
    for foot, axis, h, c in stems(r, int(r.integers(6, 10)), 0.20, 0.72, 1.30, 0.26):
        lathe(b, foot, axis, [(0.0045, 0), (0.0025, h)], 3, posy(13), c, (0.4, 0.9), (0.0, 0.4), (0.0, 0.8))
        size, turn = r.uniform(0.24, 0.34), r.uniform(0, np.pi)
        nod = np.array([np.cos(turn), np.sin(turn), 0])
        for k in range(2):
            side = np.array([np.cos(turn + k * np.pi / 2), np.sin(turn + k * np.pi / 2), 0])
            t = np.linspace(0, 1, 4)
            line = foot + axis * (h - size * 0.55) + axis * (size * t)[:, None] + nod * (size * 0.30 * t ** 2)[:, None] - UP * (size * 0.10 * t ** 3)[:, None]
            strip(b, line, np.full(4, size * 0.86), side, posy(int(r.integers(2))), np.cross(side, axis) * 0.25 + UP, 0.7 + 0.3 * t, 0.42, c, 1.0)
        for k in range(11):
            a, z, long = k * 2.4 + c * 6, h * (0.08 + 0.062 * k), r.uniform(0.09, 0.15) * (1.1 - 0.05 * k)
            out, t = np.array([np.cos(a), np.sin(a), 0]), np.linspace(0, 1, 3)
            line = foot + axis * z + out * (long * 0.9 * t)[:, None] + UP * (long * (0.55 * t - 0.6 * t ** 2))[:, None]
            strip(b, line, np.full(3, long * 0.42), np.cross(UP, out), posy(11), UP + out * 0.2, 0.45 + 0.45 * t, 0.4 * z / h, c, t)
    return b.out()


def plume(r):
    """A fountain of blades and silver plumes above it."""
    b = Build()
    for k in range(40):
        a, d = k * 2.39996, 0.16 * np.sqrt((k + 0.5) / 40)
        out = np.array([np.cos(a), np.sin(a), 0])
        h, bend, t = r.uniform(0.75, 1.35), r.uniform(0.25, 0.85), np.linspace(0, 1, 5)
        line = out * d + out * (bend * t ** 1.9)[:, None] + UP * (h * (t - 0.42 * bend * t ** 3) - 0.04)[:, None]
        turn = a + np.pi / 2 + r.uniform(-0.4, 0.4)
        side = np.array([np.cos(turn), np.sin(turn), 0])
        strip(b, line, 0.017 * np.array([0.8, 1.1, 1.0, 0.7, 0.05]), side, posy(12), np.cross(side, UP) * 0.6 + UP * 0.6 + out * 0.2, 0.4 + 0.6 * t, (t * h / 1.6) ** 1.6 * 0.6, r.random(), t)
    for foot, axis, h, c in stems(r, int(r.integers(8, 13)), 0.14, 1.25, 1.85, 0.30):
        lathe(b, foot, axis, [(0.0035, 0), (0.002, h)], 3, posy(13), c, (0.4, 1.0), (0.0, 0.62), (0.0, 0.8))
        size, turn = r.uniform(0.24, 0.36), r.uniform(0, np.pi)
        nod = np.array([np.cos(turn), np.sin(turn), 0])
        for k in range(2):
            side = np.array([np.cos(turn + k * np.pi / 2 + 0.4), np.sin(turn + k * np.pi / 2 + 0.4), 0])
            t = np.linspace(0, 1, 4)
            line = foot + axis * (h - 0.03) + axis * (size * t)[:, None] + nod * (size * 0.42 * t ** 2)[:, None] - UP * (size * 0.16 * t ** 3)[:, None]
            strip(b, line, np.full(4, size * 0.80), side, posy(2 + int(r.integers(2))), np.cross(side, axis) * 0.25 + UP, 0.8 + 0.2 * t, 0.62 + 0.1 * t, c, 1.0)
    return b.out()


def hydrangea(r, tone):
    """A round bush, heads of flowers all over its dome."""
    b = Build()
    wide, tall = r.uniform(0.52, 0.66), r.uniform(0.78, 0.98)
    dome = lambda a, u: np.array([np.cos(a) * wide * np.sin(u), np.sin(a) * wide * np.sin(u), 0.10 + (tall - 0.10) * np.cos(u) ** 0.8])
    for k in range(9):
        a, u = k * 2.39996, r.uniform(0.2, 1.2)
        tip = dome(a, u) * 0.92
        line = np.array([tip * [0.12, 0.12, 0], tip * [0.6, 0.6, 0.5], tip])
        strip(b, line, np.full(3, 0.012), np.array([-np.sin(a), np.cos(a), 0]), posy(14), UP * 0.3 + tip, 0.35, 0.05, 0.5, 0.2)
    for k in range(190):
        a, u = k * 2.39996, np.arccos(1 - 0.98 * (k + 0.5) / 190)
        p = dome(a, u) * r.uniform(0.78, 1.0)
        n = kit.norm(dome(a, u) * [1, 1, 0.8] + UP * 0.25 + r.normal(size=3) * 0.12)
        out = kit.norm(np.array([np.cos(a), np.sin(a), 0]) + r.normal(size=3) * 0.35)
        out = kit.norm(out - n * (out @ n) - UP * 0.25)
        long, t = r.uniform(0.11, 0.17), np.linspace(0, 1, 3)
        line = p + out * (long * t)[:, None] - n * (long * 0.35 * t ** 2)[:, None]
        strip(b, line, np.full(3, long * 0.78), kit.norm(np.cross(n, out)), posy(10), n, 0.45 + 0.5 * p[2] / tall, 0.10 * p[2], r.random(), 0.4 + 0.5 * t)
    for k in range(21):
        a, u = k * 2.39996 + 0.4, np.arccos(1 - 0.80 * (k + 0.4) / 21)
        n = kit.norm(dome(a, u) * [1, 1, 0.9] + UP * 0.2)
        size = r.uniform(0.072, 0.108)
        grid(b, dome(a, u) + n * size * 0.75, n, size, posy(4 + (tone if r.random() < 0.8 else int(r.integers(3)))), -size * 0.42, r.random(), 0.92, 0.10, r.uniform(0, 6))
    return b.out()


def sunflower(r, count):
    b = Build()
    for foot, axis, h, c in stems(r, count, 0.16, 1.25, 2.15, 0.12):
        lathe(b, foot, axis, [(0.013, 0), (0.008, h)], 5, posy(13), c, (0.4, 0.95), (0.0, 0.35), (0.0, 0.8))
        top, size = foot + axis * h, r.uniform(0.105, 0.155)
        n = kit.norm(np.array([0.75, 0.35, 0.42]) + r.normal(size=3) * 0.22)          # they all look towards the morning
        neck = np.array([top - axis * 0.02, top + n * 0.03 + UP * 0.02, top + n * 0.05])
        strip(b, neck, np.array([0.02, 0.02, 0.03]), kit.norm(np.cross(n, UP)), posy(13), n + UP, 0.8, 0.36, c, 0.7)
        grid(b, top + n * 0.055, n, size, posy(7), 0.012, c, 1.0, 0.36, r.uniform(0, 6))
        grid(b, top + n * 0.050, -n, size * 0.52, posy(10), -0.010, c, 0.6, 0.36)
        for k in range(9):
            a, z = k * 2.3 + c * 6, h * (0.14 + 0.088 * k)
            long = r.uniform(0.18, 0.27) * (1.15 - 0.055 * k)
            out, t = np.array([np.cos(a), np.sin(a), 0]), np.linspace(0, 1, 4)
            stalk = foot + axis * z + out * 0.012
            line = stalk + out * (long * (0.25 + 0.95 * t))[:, None] + UP * (long * (0.30 + 0.35 * t - 0.85 * t ** 2))[:, None]
            strip(b, np.array([stalk, line[0]]), np.full(2, 0.008), np.cross(UP, out), posy(13), UP, 0.6, 0.35 * z / h, c, 0.3)
            strip(b, line, np.full(4, long * 0.95), np.cross(UP, out), posy(9), UP + out * 0.35, 0.5 + 0.4 * z / h, 0.35 * z / h + 0.06 * t, c, t)
    return b.out()


def bindweed(r, heads):
    """A creeping mat of arrow leaves, open white trumpets looking up."""
    b = Build()
    hump = lambda p: 0.05 + 0.20 * np.exp(-(p @ p) / 0.10) * (0.8 + 0.4 * np.sin(p[0] * 9) * np.cos(p[1] * 8))
    for k in range(78):
        a, d = k * 2.39996, 0.52 * np.sqrt((k + 0.5) / 78)
        p = np.array([np.cos(a), np.sin(a)]) * d + r.normal(size=2) * 0.02
        out = kit.norm(np.array([*(r.normal(size=2) + p * 3), 0.0]))
        long, t = r.uniform(0.042, 0.075), np.linspace(0, 1, 3)
        line = np.array([*p, hump(p) + r.uniform(-0.02, 0.03)]) + out * (long * t)[:, None] + UP * (long * (0.25 * t - 0.5 * t ** 2))[:, None]
        strip(b, line, np.full(3, long * 0.92), np.cross(UP, out), posy(9), UP + out * 0.2, 0.55 + 0.4 * r.random(), 0.03, r.random(), 0.3 + 0.5 * t)
    for k in range(heads):
        a, d = k * 2.39996 + 1, 0.46 * np.sqrt((k + 0.3) / heads)
        p = np.array([np.cos(a), np.sin(a)]) * d
        axis = kit.norm(UP + np.array([*(p * 1.2 + r.normal(size=2) * 0.25), 0]))
        size = r.uniform(0.024, 0.034)
        lathe(b, np.array([*p, hump(p) + 0.012]), axis, [(0.003, 0), (size * 0.35, size * 0.75), (size * 0.62, size * 1.15), (size, size * 1.38)], 10, posy(8), r.random(), (0.75, 1.0), (0.04, 0.05), (0.6, 1.0), radial=True)
    return b.out()


def spire(b, foot, axis, h, size, wide, box, chance, sway, turn, bow=0.0):
    """Two crossed pictures of a flower spike at the top of its stalk."""
    nod = np.array([np.cos(turn), np.sin(turn), 0])
    t = np.linspace(0, 1, 3)
    for k in range(2):
        side = np.array([np.cos(turn + k * np.pi / 2), np.sin(turn + k * np.pi / 2), 0])
        line = foot + axis * (h - 0.01) + axis * (size * t)[:, None] + nod * (size * bow * t ** 2)[:, None]
        strip(b, line, np.full(3, wide), side, box, np.cross(side, axis) * 0.3 + UP * 0.8, 0.72 + 0.28 * t, sway * (0.8 + 0.3 * t), chance, 1.0)


def bluebell(r):
    """Fine pale leaves in a fountain, stalks that nod under their bells."""
    b = Build()
    for k in range(17):
        a, d = k * 2.39996 + r.uniform(-0.3, 0.3), 0.10 * np.sqrt((k + 0.5) / 17)
        out, t = np.array([np.cos(a), np.sin(a), 0]), np.linspace(0, 1, 4)
        long, bend = r.uniform(0.20, 0.34), r.uniform(0.5, 1.0)
        line = out * d + out * (long * bend * t ** 1.5)[:, None] + UP * (long * (1.0 * t - 0.62 * bend * t ** 2.4) - 0.01)[:, None]
        strip(b, line, r.uniform(0.013, 0.018) * np.array([0.8, 1.0, 0.8, 0.06]), np.cross(UP, out), posy(8), UP * 0.7 + out * 0.4, 0.55 + 0.45 * t, 0.16 * t ** 1.5, r.random(), 0.3 + 0.7 * t)
    for foot, axis, h, c in stems(r, int(r.integers(8, 12)), 0.13, 0.17, 0.30, 0.34):
        lathe(b, foot, axis, [(0.0026, 0), (0.0020, h)], 3, posy(14), c, (0.5, 0.9), (0.0, 0.16), (0.0, 0.8))
        size = r.uniform(0.13, 0.17)
        spire(b, foot, axis, h, size, size, posy(int(r.integers(2))), c, 0.18, r.uniform(0, 6.28))
    return b.out()


def foxglove(r, count):
    """Purple spires as tall as a child over a rosette of downy leaves."""
    b = Build()
    foliage(b, r, 11, posy(10), 0.05, (0.20, 0.34), 0.52, 0.85, 0.62)
    for foot, axis, h, c in stems(r, count, 0.11, 0.46, 0.72, 0.16):
        size = r.uniform(0.46, 0.66)
        lathe(b, foot, axis, [(0.0065, 0), (0.0040, h + size * 0.3)], 4, posy(14), c, (0.5, 1.0), (0.0, 0.30), (0.0, 0.8))
        spire(b, foot, axis, h, size, 0.165, posy(2 + int(r.integers(2))), c, 0.34, r.uniform(0, 6.28), 0.05)
        for k in range(5):
            a, z, long = k * 2.4 + c * 6, h * (0.12 + 0.17 * k), r.uniform(0.12, 0.18) * (1.1 - 0.13 * k)
            out, t = np.array([np.cos(a), np.sin(a), 0]), np.linspace(0, 1, 3)
            line = foot + axis * z + out * (long * 0.85 * t)[:, None] + UP * (long * (0.6 * t - 0.55 * t ** 2))[:, None]
            strip(b, line, np.full(3, long * 0.48), np.cross(UP, out), posy(10), UP + out * 0.2, 0.55 + 0.4 * t, 0.22 * z / h, c, t)
    return b.out()


def lupin(r, tone):
    """Spikes of pea flowers over a cushion of fingered leaves; one colour per variant, now and then a stray."""
    b = Build()
    for k in range(30):
        a, d = k * 2.39996, 0.27 * np.sqrt((k + 0.5) / 30)
        out, z = np.array([np.cos(a), np.sin(a), 0]), r.uniform(0.16, 0.50) * (1.15 - 0.6 * d / 0.27)
        tip = out * d * 1.25 + UP * z
        line = np.array([out * d * 0.4, (out * d * 0.4 + tip) / 2 + out * 0.01, tip])
        strip(b, line, np.full(3, 0.004), np.array([-np.sin(a), np.cos(a), 0]), posy(14), UP * 0.3 + out, 0.5, 0.10, 0.4, 0.3)
        grid(b, tip, kit.norm(UP + out * r.uniform(0.1, 0.7)), r.uniform(0.062, 0.092), posy(9), 0.016, r.random(), 0.55 + 0.45 * z / 0.5, 0.14, r.uniform(0, 6))
    for foot, axis, h, c in stems(r, int(r.integers(7, 11)), 0.22, 0.38, 0.66, 0.22):
        size = r.uniform(0.24, 0.38)
        lathe(b, foot, axis, [(0.0050, 0), (0.0032, h + size * 0.2)], 3, posy(14), c, (0.45, 0.95), (0.0, 0.26), (0.0, 0.8))
        spire(b, foot, axis, h, size, 0.105, posy(4 + (tone if r.random() < 0.86 else int(r.integers(3)))), c, 0.30, r.uniform(0, 6.28), 0.04)
    return b.out()


def fountain(b, r, count, reach, long, bend, wide, box):
    """A tussock: blades that rise together and fall outwards."""
    for k in range(count):
        a, d = k * 2.39996 + r.uniform(-0.3, 0.3), reach * np.sqrt((k + 0.5) / count)
        out, t = np.array([np.cos(a), np.sin(a), 0]), np.linspace(0, 1, 5)
        h, q = r.uniform(*long) * (1.0 - 0.25 * d / reach), r.uniform(*bend) * (0.5 + 0.6 * d / reach)
        line = out * d + out * (h * q * t ** 1.8)[:, None] + UP * (h * (t - 0.45 * q * t ** 2.6) - 0.05)[:, None]
        turn = a + np.pi / 2 + r.uniform(-0.6, 0.6)
        side = np.array([np.cos(turn), np.sin(turn), 0])
        strip(b, line, r.uniform(0.8, 1.2) * wide * np.array([0.8, 1.0, 0.9, 0.6, 0.05]), side, box, np.cross(side, UP) * 0.5 + UP * 0.7 + out * 0.2, 0.42 + 0.58 * t, (t * h) ** 1.6 * 0.45, r.random(), 0.2 + 0.8 * t)


def straw_ear(chance):
    """One of the four ears of dune grass drawn side by side in their cell (pack_plants.py, straw_ears)."""
    x0, y0, x1, y1 = posy(9)
    k = int(chance * 97) % 4
    return (x0 + (x1 - x0) * (k + 0.02) / 4, y0, x0 + (x1 - x0) * (k + 0.98) / 4, y1)


def marram(r):
    """The grass that holds the dunes: stiff grey-green tufts, a few ears of straw."""
    b = Build()
    fountain(b, r, 62, 0.13, (0.55, 1.0), (0.25, 0.75), 0.011, posy(15))
    for foot, axis, h, c in stems(r, int(r.integers(3, 6)), 0.10, 0.62, 0.86, 0.22):
        lathe(b, foot, axis, [(0.0034, 0), (0.0024, h)], 3, posy(12), c, (0.5, 1.0), (0.0, 0.40), (0.0, 0.8))
        spire(b, foot, axis, h, r.uniform(0.17, 0.25), 0.044, straw_ear(c), c, 0.42, r.uniform(0, 6.28), 0.10)
    return b.out()


def sedge(r):
    """Tussocks of the wet woods and the ledges: long blades that hang."""
    b = Build()
    fountain(b, r, 66, 0.11, (0.38, 0.74), (0.7, 1.35), 0.012, posy(8))
    return b.out()


def thrift(r):
    """Sea pink: a cushion of needles, round heads on bare stalks."""
    b = Build()
    for k in range(12):
        a = k * 2.39996
        out = np.array([np.cos(a), np.sin(a), 0])
        up, size = kit.norm(UP + out * 0.9 * np.sqrt(k / 12)), r.uniform(0.075, 0.105)
        side = kit.norm(np.cross(up, [np.cos(a * 3), np.sin(a * 3), 0.1]))
        line = out * 0.07 * np.sqrt(k / 12) + up * (size * np.linspace(-0.1, 1, 2))[:, None]
        strip(b, line, np.full(2, size * 1.3), side, posy(15), UP + out * 0.4, np.array([0.5, 1.0]), np.array([0.0, 0.05]), r.random(), np.array([0.2, 0.8]))
    for foot, axis, h, c in stems(r, int(r.integers(12, 19)), 0.11, 0.09, 0.19, 0.45):
        lathe(b, foot, axis, [(0.0014, 0), (0.0011, h)], 3, posy(14), c, (0.5, 0.9), (0.0, 0.10), (0.0, 0.5))
        size, top = r.uniform(0.013, 0.019), foot + axis * h
        side = kit.norm(np.cross(axis, [np.cos(c * 6), np.sin(c * 6), 0.1]))
        strip(b, top + axis * (size * np.array([-0.7, 1.0]))[:, None], np.full(2, size * 2), side, posy(7), np.cross(side, axis) * 0.3 + UP, np.array([0.75, 1.0]), 0.10, c, 1.0)
        grid(b, top + axis * size * 0.35, axis, size, posy(7), -size * 0.35, c, sway=0.10)
    return b.out()


def wrack(r, spread):
    """Weed left by the tide: ribbons of kelp thrown over one another, forked bladder wrack."""
    b = Build()
    for k in range(13):
        a, d = r.uniform(0, 6.28), spread * np.sqrt(r.random()) * 0.8
        p, way = np.array([np.cos(a) * d * 1.5, np.sin(a) * d * 0.6, 0]), r.uniform(-0.7, 0.7) + np.pi * (k % 2)
        long, n = r.uniform(0.35, 0.9), 7
        path = [p]
        for j in range(n - 1):
            way += r.normal() * 0.34
            path.append(path[-1] + np.array([np.cos(way), np.sin(way), 0]) * long / n)
        line, t = np.array(path), np.linspace(0, 1, n)
        line[:, 2] = 0.010 + 0.030 * r.random() + 0.055 * np.abs(np.sin(t * r.uniform(4, 9) + k)) * np.exp(-(np.hypot(line[:, 0] / 1.5, line[:, 1]) / spread) ** 2)
        ahead = kit.norm(np.gradient(line, axis=0))
        side = kit.norm(np.cross(UP, ahead) + UP * r.uniform(-0.45, 0.45))
        w = r.uniform(0.030, 0.062) * np.array([0.5, 0.9, 1, 1, 1, 0.8, 0.3])
        strip(b, line, w, side, posy(11), np.repeat(UP + ahead * 0.15, 2, 0), 0.55 + 0.45 * np.abs(np.sin(t * 7 + k)), 0.0, r.random(), 0.2)
    for k in range(9):
        a, d = r.uniform(0, 6.28), spread * np.sqrt(r.random())
        n = kit.norm(UP + np.array([*(r.normal(size=2) * 0.32), 0]))
        grid(b, np.array([np.cos(a) * d * 1.5, np.sin(a) * d * 0.6, r.uniform(0.02, 0.06)]), n, r.uniform(0.07, 0.13), posy(12), 0.012, r.random(), r.uniform(0.7, 1.0), 0.0, r.uniform(0, 6))
    return b.out()


def shell(r, count):
    """Cockles the waves have sown."""
    b = Build()
    for k in range(count):
        a, d = k * 2.39996, 0.55 * np.sqrt((k + r.random()) / count)
        size = r.uniform(0.020, 0.036)
        n = kit.norm(UP + np.array([*(r.normal(size=2) * 0.35), 0]))
        grid(b, np.array([np.cos(a) * d, np.sin(a) * d, size * 0.45]), n, size, posy(13), -size * 0.40, r.random(), 1.0, 0.0, r.uniform(0, 6))
    return b.out()


def layer_of(kind):
    return LAYERS.index("posy" if kind in POSY else "verge" if kind in VERGE else "glade" if kind in GLADE else kind)


def layer_images(kind):
    alpha = kit.BAKE / f"wild_{kind}_alpha.png"
    return kit.BAKE / f"wild_{kind}_color.png", kit.BAKE / f"wild_{kind}_normal.png", alpha if alpha.exists() else None


def meshes(baking):
    kit.reset()
    plants = []                                          # name, soup, normals, colours, for the far picture: soup, half
    for kind, (model, parts, scale, tris) in SCANS.items():
        soups = kit.load(model)
        for i, part in enumerate(parts):
            full = base.grounded(soups[part][0], scale)
            near = kit.decimate(full, tris)
            n, c = base.shading(near, full.v[:, 2].max(), (i * 0.618 + 0.2) % 1)
            plants.append((kind, i, near, n, c, full))
    r = np.random.default_rng(12)
    for i in range(3):
        plants.append(("heather", i, *tufts(r, (11, 9, 13)[i], 0.05, (0.20, 0.15, 0.27)[i], 0.36, 1.15), None))
        plants.append(("cattail", i, *cattail(r), None))
        plants.append(("daisy", i, *daisy(r), None))
    for i in range(3):
        plants += [("poppy", i, *poppy(r), None), ("cornflower", i, *cornflower(r), None), ("iris", i, *iris(r), None), ("clover", i, *clover(r, (3, 7, 11)[i]), None)]
        plants += [("goldenrod", i, *goldenrod(r), None), ("plume", i, *plume(r), None), ("hydrangea", i, *hydrangea(r, i), None), ("sunflower", i, *sunflower(r, (1, 2, 4)[i]), None), ("bindweed", i, *bindweed(r, (5, 9, 14)[i]), None)]
    for i in range(3):
        plants += [("bluebell", i, *bluebell(r), None), ("foxglove", i, *foxglove(r, (1, 3, 5)[i]), None), ("lupin", i, *lupin(r, i), None)]
        plants += [("marram", i, *marram(r), None), ("sedge", i, *sedge(r), None)]
    for i in range(2):
        plants += [("thrift", i, *thrift(r), None), ("wrack", i, *wrack(r, (0.30, 0.48)[i]), None), ("shell", i, *shell(r, (6, 11)[i]), None)]
        plants.append(("meadowsweet", i, *meadowsweet(r), None))
        plants.append(("gorse", i, *tufts(r, (34, 26)[i], 0.72, (0.55, 0.42)[i], 0.62, 1.45), None))
        plants.append(("lily", i, *lily(r, i), None))
        plants.append(("mushroom", i, *mushroom(r, i), None))
    cols, rows, px = SHEET
    objects, cells, info = [], [], {}
    for kind, i, s, n, c, full in plants:
        info[kind] = max(info.get(kind, 0), i + 1)
        objects.append((f"{kind}{i}_near", s, n, c, FIRST + layer_of(kind)))
        if kind in ("lily", "mushroom", "clover", "bindweed", "thrift", "wrack", "shell"):
            continue
        turns = (0.0, np.pi / 2) if full else (0.0,)        # one view is enough for a plant that is the same all around
        full = full or s
        h = full.v[:, 2].max()
        half = max(h, 2 * np.abs(full.v[:, :2]).max()) / 2 * 1.04
        slot = len(cells)
        for angle in turns:
            view = base.side_view(full, half, angle)
            view.mat[:] = layer_of(kind)
            cells.append(view)
        far, n, c = base.crossed(h, half, [kit.cell_uv(slot, cols, rows), kit.cell_uv(slot + len(turns) - 1, cols, rows)], (0.0, np.pi / 2), 0.5)
        objects.append((f"{kind}{i}_far", far, n, c, 0))
    assert len(cells) <= cols * rows
    if baking:
        blank = kit.Soup(np.zeros((3, 3)), np.array([[0, 1, 2]]), np.zeros((1, 3, 2)))
        kit.bake("wild", cells + [blank] * (cols * rows - len(cells)), cols, rows, px, [layer_images(k) for k in LAYERS], 0.25)
    kit.reset()
    kit.export([kit.add_object(k, kit.make_mesh(k, s, normals=n, colors=c, uv2=np.full((len(s.t) * 3, 2), layer + 0.5))) for k, s, n, c, layer in objects], "wild")
    kit.save_json("wild", {"plants": info, "layers": LAYERS})


if __name__ == "__main__":
    what = sys.argv[sys.argv.index("--") + 1:]
    if "sprigs" in what:
        sprigs()
    else:
        meshes("bake" in what)
