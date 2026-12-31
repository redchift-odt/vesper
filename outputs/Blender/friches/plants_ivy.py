"""Lierre des Friches : pans muraux, touffes et rideaux suspendus, faits de vraies feuilles pliées sur des tiges.

    blender -b --factory-startup --python-exit-code 1 -P plants_ivy.py -- [bake]

ivy.glb : <module>_near (feuilles et tiges) et <module>_far (cartes rendues depuis le module, atlas « ivy »).
Repère d'un pan : la façade est le plan XZ de Blender, le dehors est -Y (soit +Z dans Godot), 1,5 m de côté.
Repère d'un rideau : il pend de l'origine vers le bas.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plants_kit as kit  # noqa: E402

OUT = np.array([0.0, -1.0, 0.0])
UP = np.array([0.0, 0.0, 1.0])
BARK = 15
DARK, YOUNG, OLD = range(0, 6), range(6, 13), (13, 14)
COLS, ROWS, PX = 4, 2, 512


class Vines:
    def __init__(self, seed):
        self.r = np.random.default_rng(seed)
        self.v, self.t, self.uv, self.n, self.c, self.count = [], [], [], [], [], 0

    def push(self, v, t, uv, n, c):
        self.v.append(v)
        self.t.append(np.asarray(t) + self.count)
        self.uv.append(np.asarray(uv)[t])
        self.n.append(n[t])
        self.c.append(c[t])
        self.count += len(v)

    def leaf(self, at, tip, face, size, shade, sway, cell):
        """Blade folded along its midrib and curled at the tip: 6 vertices, 4 triangles."""
        r = self.r
        face = kit.norm(face)
        tip = kit.norm(tip - face * tip.dot(face))
        side = np.cross(tip, face)
        fold, curl = r.uniform(0.08, 0.22), r.uniform(-0.05, 0.25)
        v, uv = [], []
        x, y = cell % 4, 3 - cell // 4
        for j, along in enumerate((0.0, 1.0)):
            for k in (-0.5, 0.0, 0.5):
                lift = fold * abs(k) * 2 - curl * along
                v.append(at + tip * along * size + side * k * size + face * lift * size * 0.5)
                uv.append(((x + 0.5 + k * 0.98) / 4, (y + 0.01 + along * 0.98) / 4))
        v = np.array(v)
        n = np.array([kit.norm(face + side * k * -0.7 + tip * (0.25 * a)) for a in (0, 1) for k in (-1, 0, 1)])
        c = np.empty((6, 4))
        c[:, 0] = np.clip(shade * np.array((0.85, 0.8, 0.85, 1, 1, 1)), 0, 1)
        c[:, 1] = sway
        c[:, 2] = r.random()
        c[:, 3] = np.array((0.3, 0.3, 0.3, 1, 1, 1))
        self.push(v, [(0, 3, 1), (1, 3, 4), (1, 4, 2), (2, 4, 5)], uv, n, c)

    def stem(self, points, width, sway):
        """Triangular tube through the points."""
        p = np.array(points)
        d = kit.norm(np.gradient(p, axis=0))
        a = kit.norm(np.cross(d, OUT + 0.01))
        b = np.cross(d, a)
        x, y = BARK % 4, 3 - BARK // 4
        v, uv, n, c, t = [], [], [], [], []
        for i in range(len(p)):
            w = width * (1 - 0.7 * i / len(p))
            for k in range(4):
                ang = k * 2 * np.pi / 3
                q = a[i] * np.cos(ang) + b[i] * np.sin(ang)
                v.append(p[i] + q * w)
                n.append(q)
                uv.append(((x + 0.1 + 0.25 * k) / 4, (y + 0.05 + 0.9 * (i / len(p))) / 4))
                c.append((0.7, sway(p[i]), 0.5, 0.0))
        for i in range(len(p) - 1):
            for k in range(3):
                q = i * 4 + k
                t += [(q, q + 1, q + 4), (q + 1, q + 5, q + 4)]
        self.push(np.array(v), t, uv, np.array(n), np.array(c))

    def soup(self):
        return kit.Soup(np.concatenate(self.v), np.concatenate(self.t), np.concatenate(self.uv)), np.concatenate(self.n), np.concatenate(self.c)


def pick(r, young=0.35, old=0.03):
    u = r.random()
    return int(r.choice(OLD) if u < old else (r.choice(YOUNG) if u < old + young else r.choice(DARK)))


def wall(seed, vines, step, half, fill, reach=1.0):
    """Climbing stems on a wall patch. half: half size of the patch; fill: share of stems reaching the top."""
    k = Vines(seed)
    r = k.r
    lumps = r.uniform(-half, half, (5, 2))
    for i in range(vines):
        x = -half + 2 * half * (i + r.uniform(0.1, 0.9)) / vines
        z = -half if r.random() < 0.6 else r.uniform(-half, half * 0.3)
        top = z + (half - z) * (1.0 if r.random() < fill else r.uniform(0.35, 0.8)) * reach
        heading, pts, along = r.uniform(-0.5, 0.5), [], 0.0
        while z < top and abs(x) < half * 1.05:
            depth = 0.012 + 0.01 * r.random()
            pts.append((x, -depth, z))
            heading = np.clip(heading + r.normal() * 0.35, -1.1, 1.1)
            x += np.sin(heading) * step
            z += np.cos(heading) * step
            thick = np.exp(-((lumps - (x, z)) ** 2).sum(1) / 0.09).max()
            for s in (-1, 1):
                if r.random() < 0.12:
                    continue
                away = 0.025 + r.random() ** 1.5 * (0.06 + 0.13 * thick)
                at = np.array([x + s * r.uniform(0.01, 0.07), -away, z + r.uniform(-0.03, 0.05)])
                tip = np.array([s * r.uniform(0.1, 0.9), -r.uniform(0.0, 0.5), -r.uniform(0.35, 1.0)])
                face = OUT + UP * r.uniform(0.15, 0.75) + np.array([r.normal() * 0.35, 0, 0])
                size = r.uniform(0.06, 0.125) * (0.85 + 0.3 * thick)
                k.leaf(at, tip, face, size, 0.35 + 0.65 * min(1, away / 0.12), 0.15 + away, pick(r))
            along += step
        if len(pts) > 3:
            k.stem(pts[::2] + [pts[-1]], r.uniform(0.004, 0.009), lambda p: 0.0)
    return k


def hanging(seed, vines, length, width):
    """Vines falling from a ledge, long in the middle, with leaves all around."""
    k = Vines(seed)
    r = k.r
    for i in range(vines):
        x0, y0 = r.uniform(-0.5, 0.5) * width, -r.uniform(0.0, 0.1)
        own = length * (r.uniform(0.45, 1.0) if i else 1.0) * (1 - 0.5 * abs(x0) / width)
        phase, wander = r.uniform(0, 6.28), r.uniform(0.02, 0.06)
        n = max(6, int(own / 0.16))
        pts = []
        for j in range(n + 1):
            t = j / n
            pts.append((x0 + np.sin(phase + t * 5) * wander * (1 + t), y0 - 0.05 * np.sin(t * 2.5) + np.cos(phase * 2 + t * 4) * wander * 0.6, 0.06 - (own + 0.06) * t))
        k.stem(pts, 0.006, lambda p: min(1, -p[2] / 3))
        pts = np.array(pts)
        z, gap = 0.0, 0.05
        while z < own:
            t = z / own
            p = pts[0] + 0 if t <= 0 else np.array([np.interp(t, np.linspace(0, 1, n + 1), pts[:, a]) for a in range(3)])
            a = r.uniform(0, 6.28)
            out = np.array([np.cos(a), -abs(np.sin(a)) if r.random() < 0.7 else np.sin(a), 0])
            size = r.uniform(0.06, 0.115) * (1.05 - 0.55 * t)
            tip = out * r.uniform(0.3, 0.8) - UP * r.uniform(0.5, 1.0)
            face = out + UP * r.uniform(0.2, 0.7) + r.normal(size=3) * 0.2
            k.leaf(p + out * r.uniform(0.0, 0.035), tip, face, size, 0.6 + 0.4 * r.random(), min(1, z / 3) + 0.05, pick(r, 0.35 + 0.4 * t))
            z += gap * r.uniform(0.6, 1.4) * (1 + 0.4 * t)
    return k


MODULES = {     # name: (generator, half extent of the picture, centre height of the picture)
    "dense0": (lambda: wall(31, 25, 0.066, 0.75, 1.0), 0.9, 0.0),
    "dense1": (lambda: wall(32, 23, 0.066, 0.75, 0.95), 0.9, 0.0),
    "loose0": (lambda: wall(33, 9, 0.068, 0.75, 0.5), 0.9, 0.0),
    "loose1": (lambda: wall(37, 7, 0.07, 0.75, 0.35), 0.9, 0.0),
    "clump": (lambda: wall(35, 9, 0.055, 0.42, 0.8), 0.55, 0.0),
    "strand0": (lambda: hanging(41, 7, 1.5, 0.5), 0.8, -0.72),
    "strand1": (lambda: hanging(42, 8, 2.8, 0.6), 1.45, -1.38),
    "strand2": (lambda: hanging(43, 9, 4.8, 0.7), 2.45, -2.36),
}


def main():
    baking = "bake" in sys.argv
    kit.reset()
    objects, cells = [], []
    for i, (name, (make, half, mid)) in enumerate(MODULES.items()):
        s, n, c = make().soup()
        cells.append(kit.Soup(np.stack([s.v[:, 0], s.v[:, 2] - mid, -s.v[:, 1]], 1) / half, s.t, s.uv))
        objects.append((f"{name}_near", s, n, c))
        uv = kit.cell_uv(i, COLS, ROWS)
        V, T, UV, N, C, count = [], [], [], [], [], 0
        hang = name.startswith("strand")
        turns = (0.0, 1.3) if hang else (0.0,)
        for turn in turns:
            side = np.array([np.cos(turn), -np.sin(turn), 0])
            face = np.array([-np.sin(turn), -np.cos(turn), 0])
            v, t, tex = kit.card(np.array([0, -0.05, mid]), UP, side, face, 2 * half, 2 * half, uv, rows=2)
            V.append(v)
            T.append(t + count)
            UV.append(tex[t])
            N.append(np.broadcast_to(kit.norm(face + UP * 0.25), (len(t), 3, 3)))
            col = np.ones((len(v), 4))
            col[:, 1] = np.clip(-v[:, 2] / 3, 0, 1) if hang else 0.05
            col[:, 2] = 0.5
            C.append(col[t])
            count += len(v)
        far = kit.Soup(np.concatenate(V), np.concatenate(T), np.concatenate(UV))
        objects.append((f"{name}_far", far, np.concatenate(N), np.concatenate(C)))
    if baking:
        kit.bake("ivy", cells, COLS, ROWS, PX, [tuple(kit.BAKE / f"ivyleaf_{k}.png" for k in ("color", "normal", "alpha"))], 0.12)
    kit.reset()
    kit.export([kit.add_object(k, kit.make_mesh(k, s, normals=n, colors=c)) for k, s, n, c in objects], "ivy")


main()
