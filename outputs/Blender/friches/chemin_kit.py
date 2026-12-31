"""What the abandoned places along the paths share: roofs with holes, limewash fallen off its laths, crumbled
walls, cart wheels, lilacs, painted letters. Built with the kit of Le Refuge (village_kit.py, village_rooms.py).

    python chemin_kit.py models <raw folder> [name ...]      the pieces the five places have in common

Axes of a place: x east, z south, origin at its centre, y = 0 the ground there. One script per place
(chemin_relais.py, chemin_lilas.py...), each with MODELS, FOOT, CLEAR and what chemin_plan.py hands to the game.
"""
import json
import math
import zlib

import numpy as np
import shapely
from shapely.geometry import Polygon

import village_kit as V
from ruinlib import UP, rot, unit, vec
from village_kit import TAU, Town, main

X, Z = vec(1, 0, 0), vec(0, 0, 1)
from chemin_cells import CELLS as CELLS_  # noqa: E402

SHEET = 2048                                     # side of the sheet of writings (chemin_tex.py), pixels
_land = None


def place(key):
    """The place as the great map knows it: {at, radius, y}."""
    doc = json.loads((V.GAME / "atlas" / "plan.json").read_text("utf-8"))
    return next(p for p in doc["places"] if p["key"] == key)


def ground(key, x, z):
    """Altitude of the land from the centre of a place, its own ground being 0."""
    global _land
    if _land is None:
        raw = (V.GAME / "atlas" / "height.bin").read_bytes()
        try:
            raw = zlib.decompress(raw)
        except zlib.error:
            raw = zlib.decompressobj(-15).decompress(raw)
        _land = np.frombuffer(raw, np.float32)
        _land = _land.reshape(int(len(_land) ** 0.5), -1)
    p = place(key)

    def h(u, v):
        i, j = int(math.floor(u)), int(math.floor(v))
        a, b = u - i, v - j
        q = _land
        return (q[j, i] * (1 - a) + q[j, i + 1] * a) * (1 - b) + (q[j + 1, i] * (1 - a) + q[j + 1, i + 1] * a) * b
    c = [q + 1024 for q in p["at"]]
    return float(h(c[0] + x, c[1] + z) - h(*c))


def blob(x, y, rx, ry=None, seed=0, n=13):
    """Ragged round shape: where plaster fell or a roof gave way."""
    r = np.random.default_rng(abs(seed * 77 + int(x * 31) + int(y * 17)))
    a = np.arange(n) * TAU / n + r.uniform(-0.12, 0.12, n)
    k = r.uniform(0.72, 1.12, n)
    return Polygon(np.stack([x + np.cos(a) * rx * k, y + np.sin(a) * (ry or rx) * k], 1)).buffer(0)


def bite(x, y, r, ry=None):
    """Hole in the infill of a timber panel, down to its laths (x from the left corner, y above the storey)."""
    return dict(x=x, y=y, w=2 * r, h=2 * (ry or r), k=None, bite=True)


def crest(l, line, seed=0, y0=-0.7, step=0.46, course=0.21):
    """Outline of a stone wall that lost its top: line = [(x, height)], broken along the courses."""
    r = np.random.default_rng(seed + 900)
    xs = np.concatenate([[0], np.arange(step, l - 0.2, step) + r.uniform(-0.13, 0.13, len(np.arange(step, l - 0.2, step))), [l]])
    px, py = zip(*line)
    top = np.interp((xs[:-1] + xs[1:]) / 2, px, py) + r.uniform(-0.16, 0.16, len(xs) - 1)
    top = np.maximum(np.round(top / course) * course, y0 + 0.2)
    pts = [(0, y0), (l, y0)]
    for i in range(len(top) - 1, -1, -1):
        pts += [(xs[i + 1], top[i]), (xs[i], top[i] - r.uniform(0, 0.05))]
    return Polygon(pts).buffer(0)


class Lieu(Town):
    """The kit of the village, a century later."""

    def __init__(self, seed):
        super().__init__(seed)
        self.eaten = None
        self.bare = None
        self.distant = lambda c: c[1] > 6.0

    # ------------------------------------------------------------ walls

    def timber(self, O, U, l, y0, y1, holes=(), infill=(V.LIME, V.CREAM), wood=V.UMBER, *rest, **kw):
        bites = [q for q in holes if q.get("bite")]
        self.eaten = [blob(q["x"], y0 + q["y"], q["w"] / 2, q["h"] / 2, k) for k, q in enumerate(bites)]
        full = super().timber(O, U, l, y0, y1, [q for q in holes if not q.get("bite")], infill, wood, *rest, **kw)
        self.eaten = None
        O, U = np.asarray(O, float), np.asarray(U, float)
        N = np.cross(U, UP)
        r = self.rng
        for q in bites:                          # hazel laths left bare, some snapped
            for x in np.arange(q["x"] - q["w"] / 2, q["x"] + q["w"] / 2, 0.115):
                if r.random() < 0.72:
                    a, b = y0 + q["y"] - q["h"] / 2 - 0.05, y0 + q["y"] + q["h"] / 2 + 0.05
                    if r.random() < 0.35:
                        b = a + (b - a) * r.uniform(0.25, 0.6)
                    p = O + U * x - N * 0.10
                    self.tube([p + UP * a, p + UP * (a + b) / 2 + N * r.uniform(-0.02, 0.02), p + UP * b + U * r.uniform(-0.04, 0.04)], 0.012, V.SILVER, V.OAK, 4)
            for y in np.arange(q["y"] - q["h"] * 0.4, q["y"] + q["h"] * 0.45, 0.17):
                if r.random() < 0.8:
                    s, e = q["x"] - q["w"] / 2 - 0.05, q["x"] + q["w"] / 2 + 0.05
                    if r.random() < 0.4:
                        e = s + (e - s) * r.uniform(0.3, 0.8)
                    p = O - N * 0.085 + UP * (y0 + y)
                    self.tube([p + U * s, p + U * (s + e) / 2 + N * 0.025, p + U * e], 0.010, V.HONEY, V.OAK, 4)
        return full

    def wall(self, poly, *rest, **kw):
        if self.eaten:
            gone, self.eaten = shapely.union_all(self.eaten), None
            poly = poly.difference(gone)
        super().wall(poly, *rest, **kw)

    def stones(self, c, r, n, big=0.34, tint=0, sink=0.1, layer=V.STONE):
        """Blocks fallen at the foot of a wall."""
        for _ in range(n):
            a, q = self.rng.uniform(0, TAU), r * math.sqrt(self.rng.random())
            s = big * self.rng.uniform(0.45, 1.15)
            size = vec(s * self.rng.uniform(1.0, 1.6), s * self.rng.uniform(0.6, 0.9), s)
            t = rot(unit(self.rng.normal(size=3)), self.rng.uniform(0, 0.5)) @ rot(UP, self.rng.uniform(0, TAU))
            p = np.asarray(c, float) + vec(math.cos(a) * q, size[1] / 2 - sink * s, math.sin(a) * q)
            self.stone(p, size, tint, layer, x=t[:, 0], y=t[:, 1], jitter=0.03, bevel=0.03, solid=s > 0.24)

    # ------------------------------------------------------------ roofs

    def gable_roof(self, w, d, y, rise, z0=0.0, along="z", over=0.7, ends=0.55, *rest, holes=((), ()), **kw):
        mid = vec(0, y, z0 - d / 2)
        ax = Z if along == "z" else X
        self.bare = lambda p: any(len(h) and V.fallen(h, (np.asarray(p, float) - mid) @ ax, 1.0, 0.05) for h in holes)
        prof = super().gable_roof(w, d, y, rise, z0, along, over, ends, *rest, holes=holes, **kw)
        self.bare = None
        return prof

    def half_tile(self, p, *rest, **kw):
        if self.bare is None or not (self.bare(p) or self.rng.random() < 0.06):
            super().half_tile(p, *rest, **kw)

    def slope(self, o, x, w, out, prof, tint, sag=0.0, holes=(), clip=None, base=True, board=(V.PLANK, V.UMBER), solid=True, thick=0.05, pattern="plain", rafters=True):
        """An old slope. holes = [(metres along the ridge, share of the slope, half width in metres, half height as a share, seed)]:
        the tiles go first, then the boards; the rafters stay, a few of them snapped."""
        holes = [tuple(float(v) for v in h) for h in holes]
        if not holes or clip is not None:
            super().slope(o, x, w, out, prof, tint, sag, (), clip, base, board, solid, thick, pattern, rafters)
            self.meta["roofs"][-1]["worn"] = 1.0
            return
        super().slope(o, x, w, out, prof, tint, sag, holes, None, False, pattern=pattern)
        self.meta["roofs"][-1]["worn"] = 1.0
        o, x, out = (np.asarray(q, float) for q in (o, x, out))
        P = np.array([out * a + UP * b for a, b in prof])
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        L = run[-1]

        def spot(s, u, down=0.0):
            c = np.array([np.interp(s * L, run, P[:, k]) for k in range(3)])
            return o + c + x * u - UP * (sag * (1 - (2 * u / w) ** 2) * s + down)
        ns, nc = max(10, round(L / 0.34)), max(8, round(w / 0.36))
        S, U_ = np.linspace(0, 1, ns + 1), np.linspace(-w / 2, w / 2, nc + 1)
        A = np.array([[spot(s, u) for u in U_] for s in S])
        n = unit(np.cross(np.gradient(A, axis=1), np.gradient(A, axis=0)).reshape(-1, 3)).reshape(A.shape)
        if n[..., 1].sum() < 0:
            n = -n
        keep = np.array([[not V.fallen(holes, (U_[j] + U_[j + 1]) / 2, (S[i] + S[i + 1]) / 2) for j in range(nc)] for i in range(ns)])
        i, j = np.nonzero(keep)
        q = i * (nc + 1) + j
        tri = np.concatenate([np.stack([q, q + 1, q + nc + 2], 1), np.stack([q, q + nc + 2, q + nc + 1], 1)])
        uv = np.stack(np.meshgrid(U_, S * L), -1).reshape(-1, 2)[:, ::-1]      # boards run along the ridge
        flat = A.reshape(-1, 3)
        m = n.reshape(-1, 3)
        if np.sum(np.cross(flat[tri[:, 1]] - flat[tri[:, 0]], flat[tri[:, 2]] - flat[tri[:, 0]]) * m[tri[:, 0]]) < 0:
            tri = tri[:, ::-1]
        for d, s, t in ((0.03, 1, tri), (0.03 + thick, -1, tri[:, ::-1])):
            self.add(flat - m * d, m * s, uv, board[0], t, self.rng.random(), V.SILVER if s > 0 else board[1], tan=np.broadcast_to(np.cross(m[0], x), flat.shape))
        for i, j in zip(*np.nonzero(keep)):      # edges of the boards along the holes and the eave
            for di, dj, a, b in ((-1, 0, (0, 0), (0, 1)), (1, 0, (1, 0), (1, 1)), (0, -1, (0, 0), (1, 0)), (0, 1, (0, 1), (1, 1))):
                k, l = i + di, j + dj
                if not (0 <= k < ns and 0 <= l < nc and keep[k, l]):
                    p, r = A[i + a[0], j + a[1]], A[i + b[0], j + b[1]]
                    up = n[i, j]
                    away = unit(np.cross(r - p, up))
                    if away @ ((p + r) / 2 - (A[i, j] + A[i + 1, j + 1]) / 2) < 0:
                        p, r, away = r, p, -away
                    self.add([p - up * 0.03, r - up * 0.03, r - up * (0.03 + thick), p - up * (0.03 + thick)], away, [[0, 0], [0.3, 0], [0.3, 0.05], [0, 0.05]], V.OAK, [[0, 2, 1], [0, 3, 2]], 0.4, board[1], tan=unit(r - p))
        if solid:
            step = 2
            for i in range(0, ns, step):
                for j in range(0, nc, step):
                    if keep[i:i + step, j:j + step].mean() >= 0.5:
                        a, b = min(i + step, ns), min(j + step, nc)
                        c = [A[i, j], A[i, b], A[a, b], A[a, j]]
                        self.collide([[c[0], c[1], c[2]], [c[0], c[2], c[3]]])
        cut = [0.0, max(0.12, run[min(3, len(run) - 1)] / L), 1.0]
        m = max(2, round(w / 0.66))
        for k in range(m + 1):
            u = -w / 2 + 0.06 + (w - 0.12) * k / m
            deep = 0.03 + thick + 0.07
            stop = 1.0
            for h in holes:
                if abs(u - h[0]) < h[2] * 0.8 and self.rng.random() < 0.38:
                    stop = max(0.15, h[1] + self.rng.uniform(-0.4, 0.2) * h[3])
            for a, b in zip(cut[:-1], cut[1:]):
                if a < stop:
                    self.beam(spot(a, u, deep), spot(min(b, stop), u, deep), 0.09, 0.13, board[1], jitter=0.006)
        for s in (0.45, 0.97):                   # purlin and ridge beam
            a, b = spot(s, -w / 2 + 0.05, 0.03 + thick + 0.22), spot(s, w / 2 - 0.05, 0.03 + thick + 0.22)
            self.beam(a, b, 0.15, 0.18, board[1])

    # ------------------------------------------------------------ things

    def wheel(self, c, r, axis=X, spokes=12, tint=V.UMBER, wide=0.075, rim=0.085, iron=True, turn=0.0, hub=V.IRON):
        """Cartwright's wheel standing around `c`."""
        c, axis = np.asarray(c, float), unit(np.asarray(axis, float))
        u = unit(np.cross(axis, UP)) if abs(axis[1]) < 0.9 else X
        v = np.cross(axis, u)
        at = lambda a, q, d=0.0: c + (u * math.cos(a) + v * math.sin(a)) * q + axis * d
        n = 20
        for k in range(n):
            a, b = turn + k * TAU / n, turn + (k + 1) * TAU / n
            for lo, hi, w, layer, t in ((r - rim, r - 0.012, wide, V.OAK, tint), *(((r - 0.012, r, wide + 0.012, V.METAL, V.IRON),) if iron else ())):
                self.hexa([at(q, e, s * w / 2) for e in (lo, hi) for s in (-1, 1) for q in (a, b)], layer, t, 0, plain=True)
        for k in range(spokes):
            a = turn + (k + 0.5) * TAU / spokes
            self.beam(at(a, 0.07), at(a, r - rim + 0.01), 0.045, 0.034, tint, up=axis, bevel=0.006)
        self.turned(c - axis * (wide * 1.3), [(0.001, 0), (0.05, 0.0), (0.085, 0.03), (0.105, wide), (0.105, wide * 1.6), (0.085, wide * 2.4), (0.05, wide * 2.6), (0.001, wide * 2.6)], tint, V.OAK, 12, axis=axis)
        self.turned(c + axis * (wide * 1.25), [(0.055, 0), (0.05, 0.05), (0.001, 0.06)], hub, V.METAL, 10, axis=axis)

    def ecrit(self, c, w, h, n, cell, up=UP, inside=False, both=False):
        """Something written or painted: cell = (x, y, width, height) in pixels on the sheet of chemin_tex.py."""
        n = unit(np.asarray(n, float))
        x = unit(np.cross(np.asarray(up, float), n))
        y = np.cross(n, x)
        c = np.asarray(c, float)
        u0, v0, u1, v1 = (cell[0] + 2) / SHEET, (cell[1] + 2) / SHEET, (cell[0] + cell[2] - 2) / SHEET, (cell[1] + cell[3] - 2) / SHEET
        for s in ((1, -1) if both else (1,)):
            q = c + n * 0.002 * s
            p = np.array([q - x * s * w / 2 - y * h / 2, q + x * s * w / 2 - y * h / 2, q + x * s * w / 2 + y * h / 2, q - x * s * w / 2 + y * h / 2])
            self.add(p, n * s, [[u0, -v1], [u1, -v1], [u1, -v0], [u0, -v0]], 0, [[0, 1, 2], [0, 2, 3]], 1.0 if inside else 0.0, 0, tan=x * s, surf="stain")

    def drape(self, a, b, drop, tint, layer=V.LINEN, sag=0.12, folds=5, move=0.5, n=(13, 6), out=Z, puff=0.04):
        """Cloth hung between two points."""
        a, b, out = (np.asarray(q, float) for q in (a, b, out))
        P = np.array([[a + (b - a) * u - UP * (sag * 4 * u * (1 - u) * (1 - 0.6 * v) + drop * v) + out * puff * math.sin(u * folds * TAU + 0.6) * (0.35 + v) for v in np.linspace(0, 1, n[1])] for u in np.linspace(0, 1, n[0])])
        self.sheet(P, layer, tint, np.linspace(0.04, move, n[1])[None, :] * np.ones((n[0], 1)))

    def paving(self, g, layer=V.COBBLE, tint=V.RAW, y=0.05, bites=14, seed=0, clip=None, size=(0.12, 0.45)):
        """Old paving gone in places: outline in (x, -z), as Town.slab wants it."""
        r = np.random.default_rng(seed + 31)
        x0, y0, x1, y1 = g.bounds
        for k in range(bites):
            g = g.difference(blob(r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(*size), None, k + seed * 50, 9))
        if clip is not None:
            g = g.intersection(clip)
        # Cobbles never end on a straight line.
        parts = []
        for q in (g.geoms if hasattr(g, "geoms") else [g]):
            if q.area > 0.05:
                e = np.array(q.segmentize(0.21).exterior.coords)[:-1]
                parts.append(Polygon(e + r.normal(0, 0.055, e.shape), [h for h in q.interiors]).buffer(0))
        g = shapely.union_all(parts)
        self.slab(g.buffer(-0.02).buffer(0.02), y, 0.4, (layer, tint), None, side=(V.STONE, V.RAW))

    def quilt(self, x0, x1, z0, z1, y, drop, layer=V.KILIM, tint=V.RAW, surf=None, puff=0.012):
        """Blanket laid on a bed along x, falling over its edge z1."""
        line = [(z, y) for z in np.linspace(z0, z1, 8)] + [(z1 + 0.035, y - 0.03)] + [(z1 + 0.045 + 0.012 * k, y - drop * k / 4) for k in range(1, 5)]
        P = np.array([[vec(x0 + (x1 - x0) * u, h + puff * (1 + math.sin(u * 13 + z * 9)), z + (0.012 * math.sin(u * 17) if h < y - 0.05 else 0)) for z, h in line] for u in np.linspace(0, 1, 9)])
        self.sheet(P[::-1], layer, tint, 0.0, **({"surf": surf} if surf else {}))        # right side up

    def number(self, p, n, cell, s=0.24):
        self.ecrit(np.asarray(p, float) + unit(np.asarray(n, float)) * 0.03, s, s, n, cell)

    def hearts(self, c, n, tint, size=0.10, move=0.3, wide=1.0, lobes=False):
        """Heart-shaped leaves (lilac, lime, bindweed), folded along the vein; lobes = vine leaves."""
        c, n = np.asarray(c, float).reshape(-1, 3), unit(np.asarray(n, float).reshape(-1, 3))
        k, r = len(c), self.rng
        s = np.broadcast_to(np.asarray(size, float), (k,)) * r.uniform(0.7, 1.25, k)
        d = unit(np.cross(n, r.normal(size=(k, 3))) - UP * 0.45)
        x = unit(np.cross(d, n))
        up = np.cross(x, d)
        form = np.array([[0, 0.05, 0], [-0.27, -0.05, 0.10], [-0.47, 0.20, 0.17], [-0.36, 0.55, 0.12], [0, 1.0, -0.16], [0.36, 0.55, 0.12], [0.47, 0.20, 0.17], [0.27, -0.05, 0.10], [0, 0.42, 0]])
        if lobes:
            form = np.array([[0, 0.10, 0], [-0.20, -0.08, 0.05], [-0.46, 0.10, 0.12], [-0.33, 0.30, 0.10], [-0.56, 0.58, 0.05], [-0.22, 0.62, 0.09], [0, 1.0, -0.14], [0.22, 0.62, 0.09], [0.56, 0.58, 0.05], [0.33, 0.30, 0.10], [0.46, 0.10, 0.12], [0.20, -0.08, 0.05], [0, 0.40, 0]])
        q = len(form)
        p = c[:, None] + s[:, None, None] * (x[:, None] * form[None, :, :1] * wide + d[:, None] * form[None, :, 1:2] + up[:, None] * form[None, :, 2:])
        nn = unit(up[:, None] - x[:, None] * np.sign(form[None, :, :1]) * -0.42)
        tri = (np.arange(k)[:, None, None] * q + np.array([[q - 1, i, (i + 1) % (q - 1)] for i in range(q - 1)])[None]).reshape(-1, 3)
        uv = np.tile(np.stack([form[:, 0] + 0.5, np.clip(form[:, 1], 0, 1)], 1), (k, 1))
        tn = np.repeat(np.broadcast_to(np.asarray(tint), (k,)), q)
        self.add(p.reshape(-1, 3), nn.reshape(-1, 3), uv, np.repeat(r.integers(0, 4, k), q), tri, np.tile(np.clip(form[:, 1], 0, 1), k) * move, tn, tan=np.repeat(x, q, 0), surf="leaf")

    def florets(self, c, n, tint, size=0.045, move=0.5):
        """Small four-petalled flowers, one square each: what lilac and wisteria are made of."""
        c, n = np.asarray(c, float).reshape(-1, 3), unit(np.asarray(n, float).reshape(-1, 3))
        k, r = len(c), self.rng
        s = size * r.uniform(0.7, 1.2, k)[:, None]
        x = unit(np.cross(n, r.normal(size=(k, 3))))
        y = np.cross(n, x)
        p = np.stack([c + x * s, c + y * s, c - x * s, c - y * s], 1) * 1.0
        p[:, ::2] += (n * s * 0.25)[:, None]
        q = np.arange(k)[:, None, None] * 4 + np.array([[0, 1, 2], [0, 2, 3]])[None]
        self.add(p.reshape(-1, 3), np.repeat(n, 4, 0), np.tile([[0.5, 0], [1, 0.5], [0.5, 1], [0, 0.5]], (k, 1)), 11, q.reshape(-1, 3), move, np.full(4 * k, tint), tan=np.repeat(x, 4, 0), surf="leaf")

    def petals(self, c, rx, rz, n, white=False, y=0.0):
        """What a lilac drops when the wind has been by."""
        r = self.rng
        a, q = r.uniform(0, TAU, n), r.random(n) ** 0.7
        p = np.stack([np.cos(a) * q * rx, np.full(n, 0.012) + r.random(n) * 0.012, np.sin(a) * q * rz], 1) + [c[0], c[1] + y, c[2]]
        self.leaves(p, r.normal(0, 0.16, (n, 3)) + UP, V.CHALK if white else V.PLUM, 0.055, 0.0, 0.1, slim=0.9)
        self.parts["leaf"][-1]["layer"][:] = 11

    def bough(self, name, p, yaw=0.0, s=1.0):
        """A shrub made here (lilacs), rooted at p."""
        self.part(name, p, yaw, 0, s)

    # ------------------------------------------------------------ what grows (sites/chemins/lieu.gd plants it)

    def ivy(self, p, n, w, h):
        """Ivy climbing a wall: p = middle of the covered part."""
        self.note("ivy", p=np.asarray(p, float), n=np.asarray(n, float), w=float(w), h=float(h))

    def grow(self, kind, p, **more):
        self.note("marks", kind=kind, p=np.asarray(p, float), **more)

    def weeds(self, c, rx, rz, n, kinds, lo=0.6, hi=1.1):
        """Plants rooted where nothing should be: floors, steps, gutters."""
        for _ in range(n):
            a, q = self.rng.uniform(0, TAU), math.sqrt(self.rng.random())
            self.grow("brin", np.asarray(c, float) + vec(math.cos(a) * q * rx, 0, math.sin(a) * q * rz), what=str(self.rng.choice(kinds)), s=float(self.rng.uniform(lo, hi)))


# ---------------------------------------------------------------- shared pieces

def lilas(kind, light=False):
    """light: the stand-in that throws the shadow up close and shows alone from afar, ten times lighter."""
    def make(out):
        """Lilac in bloom: twisted grey stems from one stool, a round head of heart-shaped leaves, panicles held upright."""
        m = Lieu({"a": 611, "b": 612, "c": 613}[kind])
        r = m.rng
        tall, wide, white, count = {"a": (3.9, 1.65, False, 88), "b": (3.0, 1.40, True, 70), "c": (2.4, 1.30, False, 58)}[kind]
        stems = []
        for i in range(7):
            a = i * 2.399 + r.uniform(-0.3, 0.3)
            lean = r.uniform(0.25, 0.75) * wide
            d, q = vec(math.cos(a), 0, math.sin(a)), vec(-math.sin(a), 0, math.cos(a))
            h = tall * r.uniform(0.62, 0.82)
            t = np.linspace(0, 1, 9)
            w = np.sin(t * r.uniform(4, 8) + r.uniform(0, 6)) * 0.07 * t
            p = np.outer(0.08 + lean * t ** 1.7, d) + np.outer(t * h - 0.12, UP) + np.outer(w, q)
            m.tube(p, (0.052 if kind == "a" else 0.040) * r.uniform(0.7, 1.1), V.UMBER if i % 3 else V.SILVER, V.OAK, 6, 0.35)
            stems.append(p[4:])
        stems = np.concatenate(stems)
        c = vec(0, tall * 0.60, 0)
        for i in range(count):
            # Tips spread over a bumpy ball, denser and fuller on top.
            u = (i + 0.5) / count
            y = 1 - 1.62 * u
            a = i * 2.399963
            k = math.sqrt(max(0.0, 1 - y * y))
            n = vec(math.cos(a) * k, y, math.sin(a) * k)
            bump = 1 + 0.16 * math.sin(a * 3 + y * 4) + r.uniform(-0.12, 0.08)
            e = c + n * vec(wide, tall * 0.40, wide) * bump
            s = stems[np.argmin(np.linalg.norm(stems - (e - n * 0.55), axis=1))]
            if light:
                p = e - n * r.uniform(0.0, 0.40, (4, 1)) + r.normal(0, 0.14, (4, 3))
                m.hearts(p, n * 0.8 + UP * 0.45 + r.normal(0, 0.3, (4, 3)), np.where(r.random(4) < 0.6, V.LEAFY, V.FIR), 0.27, 0.45)
                if y > -0.25:
                    m.florets(e + n * 0.05 + (UP * 0.8 + n * 0.75) * np.array([[0.05], [0.14], [0.22], [0.30]]) + r.normal(0, 0.02, (4, 3)), n + r.normal(0, 0.4, (4, 3)), V.CHALK if white else V.PLUM, 0.085, 0.55)
                continue
            m.tube([s, (s + e) / 2 + UP * 0.06, e], 0.013, V.UMBER, V.OAK, 3, 0.5)
            q = 17
            p = e - n * r.uniform(0.0, 0.46, (q, 1)) + r.normal(0, 0.15, (q, 3))
            m.hearts(p, n * 0.8 + UP * 0.45 + r.normal(0, 0.3, (q, 3)), np.where(r.random(q) < 0.6, V.LEAFY, V.FIR), 0.125, 0.45)
            if y > -0.25 or r.random() < 0.45:
                for side in (-1, 1) if r.random() < 0.6 else (0,):          # panicles come by pairs
                    d = unit(UP * 0.8 + n * 0.75 + np.cross(n, UP) * 0.42 * side + r.normal(0, 0.08, 3))
                    l, f = r.uniform(0.24, 0.38), 62
                    t = np.sort(r.random(f)) ** 1.15
                    b = r.uniform(0, TAU, f)
                    x = unit(np.cross(d, vec(0.3, 0.1, 0.9)))
                    v = np.cross(d, x)
                    w = 0.088 * (1 - t) ** 0.72 + 0.012
                    o = np.cos(b)[:, None] * x + np.sin(b)[:, None] * v
                    m.florets(e + n * 0.05 + d * (t * l)[:, None] + o * w[:, None], o + d * 0.4 + r.normal(0, 0.25, (f, 3)), V.CHALK if white else V.PLUM, 0.024, 0.55)
        k = 70
        a = r.uniform(0, TAU, k)
        m.hearts(np.stack([np.cos(a) * r.uniform(0.1, 0.6, k), r.uniform(0.05, 0.9, k), np.sin(a) * r.uniform(0.1, 0.6, k)], 1), np.stack([np.cos(a), 0.6 + 0 * a, np.sin(a)], 1), V.LEAFY, 0.11, 0.3)
        m.finish(out, "lilas_" + kind + ("_loin" if light else ""), 24, True)
    return make


def vigne(out):
    """A square metre of vine on a trellis: big lobed leaves, bunches of dark grapes, tendrils. Hangs from y = 0."""
    m = Lieu(620)
    r = m.rng
    for i in range(3):
        x = -0.4 + i * 0.4
        m.tube([(x, 0.02, -0.55), (x + 0.08, 0.05, -0.1), (x - 0.05, 0.01, 0.55)], 0.014, V.UMBER, V.OAK, 5)
    k = 150
    p = np.stack([r.uniform(-0.62, 0.62, k), 0.05 + r.uniform(-0.12, 0.12, k), r.uniform(-0.62, 0.62, k)], 1)
    m.hearts(p, np.stack([r.normal(0, 0.45, k), 1 + 0 * p[:, 0], r.normal(0, 0.45, k)], 1), np.where(r.random(k) < 0.84, V.LEAFY, np.where(r.random(k) < 0.6, V.FIR, V.HONEY)), 0.165, 0.5, lobes=True)
    for i in range(5):
        c = vec(r.uniform(-0.45, 0.45), -0.06, r.uniform(-0.45, 0.45))
        for j in range(17):
            t = j / 17
            a = j * 2.399
            q = c + vec(math.cos(a) * 0.045 * (1 - t), -0.03 - t * 0.17, math.sin(a) * 0.045 * (1 - t))
            m.lathe(q, [(0.001, -0.017), (0.015, -0.008), (0.015, 0.008), (0.001, 0.017)], 10, V.PLUM, 5)
            m.parts["leaf"].append({**m.parts[m.target].pop()})
    for i in range(6):
        a = r.uniform(0, TAU)
        c = vec(r.uniform(-0.5, 0.5), 0, r.uniform(-0.5, 0.5))
        t = np.linspace(0, 1, 7)
        n = 6
        m.tube(np.stack([c[0] + 0.04 * np.cos(a + t * 5), c[1] - t * 0.45, c[2] + 0.04 * np.sin(a + t * 5)], 1), 0.005, V.LEAFY, V.OAK, 3)
        m.hearts(np.stack([c[0] + r.normal(0, 0.05, n), -np.linspace(0.05, 0.45, n), c[2] + r.normal(0, 0.05, n)], 1), r.normal(size=(n, 3)) + UP * 0.3, V.LEAFY, 0.12, 0.9, lobes=True)
    m.finish(out, "vigne", 16, False)


def vigne_loin(out):
    """The same square metre in a tenth of the triangles: thrown shadow up close, whole vine from afar."""
    m = Lieu(620)
    r = m.rng
    k = 46
    p = np.stack([r.uniform(-0.60, 0.60, k), 0.05 + r.uniform(-0.10, 0.12, k), r.uniform(-0.60, 0.60, k)], 1)
    m.hearts(p, np.stack([r.normal(0, 0.40, k), 1 + 0 * p[:, 0], r.normal(0, 0.40, k)], 1), np.where(r.random(k) < 0.84, V.LEAFY, np.where(r.random(k) < 0.6, V.FIR, V.HONEY)), 0.275, 0.5)
    for i in range(5):
        c = vec(r.uniform(-0.45, 0.45), -0.05, r.uniform(-0.45, 0.45))
        m.lathe(c - UP * 0.10, [(0.001, -0.12), (0.045, 0.02), (0.05, 0.08), (0.001, 0.11)], 10, V.PLUM, 5)
        m.parts["leaf"].append({**m.parts[m.target].pop()})
    for i in range(6):
        c = vec(r.uniform(-0.5, 0.5), 0, r.uniform(-0.5, 0.5))
        n = 3
        m.hearts(np.stack([c[0] + r.normal(0, 0.05, n), -np.linspace(0.08, 0.42, n), c[2] + r.normal(0, 0.05, n)], 1), r.normal(size=(n, 3)) + UP * 0.3, V.LEAFY, 0.17, 0.9)
    m.finish(out, "vigne_loin", 16, False)


def glycine(out):
    """Wisteria of the abandoned galleries: longer clusters than in the village, and nobody ties them up."""
    m = Lieu(622)
    r = m.rng
    k = 170
    x, z = r.uniform(-0.65, 0.65, k), 0.08 + r.uniform(0, 0.34, k)
    m.leaves(np.stack([x, 0.12 - r.random(k) ** 1.6 * 0.5, z], 1), np.stack([r.normal(0, 0.5, k), 0.7 + 0 * x, 0.7 + 0 * x], 1), np.where(r.random(k) < 0.75, V.LEAFY, V.HONEY), 0.14, 0.5, slim=0.40)
    for i in range(12):
        c = vec(-0.60 + i * 0.11 + r.uniform(-0.05, 0.05), -0.08 - 0.12 * r.random(), 0.14 + 0.28 * r.random())
        l, n = r.uniform(0.38, 0.85), 50
        t, a = r.random(n), r.uniform(0, TAU, n)
        w = 0.070 * (1 - t) ** 0.7 + 0.008
        m.leaves(c + np.stack([np.cos(a) * w, -t * l, np.sin(a) * w], 1), np.stack([np.cos(a), 0.1 + 0 * a, np.sin(a)], 1), V.PLUM, 0.050, 0.9, slim=0.9)
        m.parts["leaf"][-1]["layer"][:] = 11
    m.tube([(-0.8, 0.05, 0.12), (-0.3, 0.12, 0.18), (0.2, 0.04, 0.10), (0.8, 0.09, 0.16)], 0.022, V.SILVER, V.OAK, 6)
    m.finish(out, "glycine", 24, False)


def assiette(out):
    """A place laid and never sat at: plate, bowl, goblet, spoon."""
    m = Lieu(621)
    m.turned((0, 0, 0), [(0.07, 0), (0.075, 0.006), (0.12, 0.018), (0.122, 0.023), (0.08, 0.014), (0.001, 0.012)], V.OWN, V.LIME, 18)
    m.turned((0.17, 0, -0.09), [(0.026, 0), (0.030, 0.004), (0.010, 0.012), (0.009, 0.05), (0.033, 0.075), (0.036, 0.115), (0.032, 0.115), (0.024, 0.075), (0.001, 0.068)], V.BRASS, V.METAL, 10)
    m.cube((0.165, 0.004, 0.03), (0.012, 0.004, 0.15), V.METAL, V.BRASS, bevel=0.001, grain=2)
    m.turned((0.165, 0.002, -0.045), [(0.020, 0), (0.021, 0.003), (0.001, 0.004)], V.BRASS, V.METAL, 8)
    m.finish(out, "assiette", 16, False)


MODELS = {"lilas_" + k: lilas(k) for k in "abc"} | {"lilas_" + k + "_loin": lilas(k, True) for k in "abc"} | {"vigne": vigne, "vigne_loin": vigne_loin, "glycine": glycine, "assiette": assiette}

if __name__ == "__main__":
    import sys
    main(MODELS, sys.argv)
