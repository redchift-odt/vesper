"""One place of Le Berceau or Les Serres: meshes sharing a single frame (x east, z south, y above the
ground of its centre) and the plan the game reads (models/wilds/<key>.json).

Built on ruinlib (plates, bars, rods, collapse) and on the timber kit of the camp. Meshes are grouped in
pieces, each with its own reach; small things go to the detail piece of the same name (`with p.fine():`).
Surfaces: wall (masonry and rust of the ruins), wood, cloth, plus those of sites/wilds/skins.gd.
"""
import json
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path

import mapbox_earcut as earcut
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

from camp_models import BARK, BOARDS, CANVAS, CREAM, METAL, OCHRE, RAW, TIMBER, WOOL, Kit
from ruinlib import RUST, UP, _polys, noise, rot, smooth, unit, vec, weld
from ruins_models import IRON
from wilds_kit import GAME, TAU, Land, save_raw

MODELS = GAME / "models" / "wilds"
SHADED = ("wall", "wood", "cloth", "craft")          # these surfaces carry ruinlib's vertex colours


def yaw(deg):
    """Basis (columns x, y, z) turned like Godot's Basis(UP, angle)."""
    return rot(UP, np.radians(deg))


class Place(Kit):
    def __init__(self, key, seed=1):
        super().__init__(seed)
        self.key = key
        self.land = Land(key)
        self.pieces = {}
        self.current = None
        self.target = "wall"
        self.keep = {}            # triangles left to a piece by the simplification of the bake
        self.plan = {"y": self.land.y0, "pieces": [], "clearings": [], "footprints": [], "climb": [], "trunks": [], "walks": [], "anchors": [], "gather": [],
                     "relics": [], "vistas": [], "spots": {}, "lairs": [], "lamps": [], "fires": [], "things": [], "models": [], "plants": [], "water": [], "giants": [], "copies": []}

    def ground(self, x, z):
        return float(self.land(x, z))

    def on_ground(self, x, z, up=0.0):
        return vec(x, self.ground(x, z) + up, z)

    # ------------------------------------------------------------ pieces

    @contextmanager
    def piece(self, name, reach=0.0, shadow=True, **look):
        """look: paint (r, g, b), moss, seed: instance values of the masonry; begin: distance where it appears."""
        old = self.parts, self.solid, self.current
        if name not in self.pieces:
            self.pieces[name] = {"parts": defaultdict(list), "solid": [], "raw": {}, "look": {"reach": reach, "shadow": shadow, **look}}
        box = self.pieces[name]
        self.parts, self.solid, self.current = box["parts"], box["solid"], name
        yield self
        self.parts, self.solid, self.current = old

    @contextmanager
    def fine(self, reach=85.0):
        """Detail drawn from close by only; its collisions stay with the main piece."""
        base = self.current or "corps"
        if base.endswith("_fin"):
            yield self
            return
        solid = self.solid
        with self.piece(base + "_fin", reach, True, **{k: v for k, v in self.pieces.get(base, {"look": {}})["look"].items() if k not in ("reach", "shadow")}):
            self.solid = solid
            yield self

    @contextmanager
    def on(self, surf):
        old, self.target = self.target, surf
        yield self
        self.target = old

    def raw(self, surf, g):
        """Adds a finished group (wilds_kit) to the current piece."""
        self.pieces[self.current]["raw"].setdefault(surf, []).append(g)

    # ------------------------------------------------------------ marks

    def climb(self, center, normal, half_w, half_h, ivy=True, side=None):
        n = unit(vec(normal[0], 0, normal[2]))
        side = unit(np.cross(UP, n)) if side is None else unit(side)
        self.plan["climb"].append({"center": vec(*center), "normal": n, "side": side, "half_w": half_w, "half_h": half_h, "ivy": bool(ivy)})

    def walk(self, name, points):
        """A way meant for the feet: wilds_check.gd goes along it with a body and says where it is stopped."""
        self.plan["walks"].append({"name": name, "points": [vec(*p) for p in points]})

    def anchor(self, *points):
        self.plan["anchors"] += [vec(*p) for p in points]

    def vista(self, p, name, look=None):
        """look: point seen; the cairn stands behind the shoulder of whoever looks there."""
        d = {"at": vec(*p), "name": name}
        if look is not None:
            d["look"] = vec(*look)
        self.plan["vistas"].append(d)

    def relic(self, p, title, text, deg=0.0):
        self.plan["relics"].append({"at": vec(*p), "title": title, "text": text, "yaw": deg})

    def gather(self, kind, *points):
        self.plan["gather"] += [{"kind": kind, "at": vec(*p)} for p in points]

    def spot(self, name, p):
        self.plan["spots"][name] = p if np.isscalar(p) else vec(*p)

    def lair(self, p, radius):
        self.plan["lairs"].append({"at": vec(*p), "radius": radius})

    def clearing(self, x, z, r, strength=1.0):
        self.plan["clearings"].append([x, z, r, strength])

    def footprint(self, x0, z0, w, d):
        self.plan["footprints"].append([x0, z0, w, d])

    def lamp(self, p, energy=1.0, reach=6.0, color=(1.0, 0.77, 0.50), kind="lantern", shadow=False):
        """kind: lantern (brighter at night), fire (flickers), day (follows the sun), glow (steady)."""
        self.plan["lamps"].append({"at": vec(*p), "energy": energy, "reach": reach, "color": list(color), "kind": kind, "shadow": shadow})

    def fire(self, p, width=1.0, height=1.2, bed=0.42):
        self.plan["fires"].append({"at": vec(*p), "width": width, "height": height, "bed": bed})

    def thing(self, name, p, deg=0.0, solid=0.0, scale=1.0, tilt=(0.0, 0.0), reach=90.0):
        """A scanned object of models/props (or one of ours, 'wilds/<name>')."""
        self.plan["things"].append({"name": name, "at": vec(*p), "yaw": deg, "solid": solid, "scale": scale, "tilt": list(tilt), "reach": reach})

    def model(self, name, p, deg=0.0, solid=True, scale=1.0, reach=0.0):
        """A model of the city or of the camp (tente, pont, vigie...), with its collisions."""
        self.plan["models"].append({"name": name, "at": vec(*p), "yaw": deg, "solid": solid, "scale": scale, "reach": reach})

    def copy(self, name, p, deg=0.0, scale=1.0, reach=0.0):
        """One of our own models (models/wilds/<name>), drawn with all its copies at once."""
        self.plan["copies"].append({"name": name, "at": vec(*p), "yaw": deg, "scale": scale, "reach": reach})

    def plant(self, kind, p, **k):
        """curtain(n, w, l) strand(n, l) garden(hx, hz, r[, yaw]) bush(s) tree(s) ivy(n, w, h) seed(name, s) drift(name, r, n, lo, hi)"""
        self.plan["plants"].append({"kind": kind, "at": vec(*p), **k})

    def giant(self, x, z, kind=0, deg=0.0, scale=1.0, sink=0.25, ivy=0.0):
        """A great trunk of wilds_futaie.py; ivy: height of the climbable cloak (metres)."""
        y = min(self.ground(x + dx, z + dz) for dx, dz in ((0, 0), (1.6, 0), (-1.6, 0), (0, 1.6), (0, -1.6))) - sink
        self.plan["giants"].append({"kind": kind, "at": vec(x, y, z), "yaw": deg, "scale": scale})
        r = (1.45, 1.15, 1.6)[kind] * scale
        if ivy > 0:
            self.plan["trunks"].append({"base": vec(x, y, z), "radius": r * 1.02, "height": ivy})
            for k in range(7):
                n = vec(np.cos(k * TAU / 7), 0, np.sin(k * TAU / 7))
                self.plant("carpet", vec(x, y + 0.5 + ivy / 2, z) + n * r * 1.02, n=n, w=TAU * r / 7, h=ivy * float(self.rng.uniform(0.8, 1.1)))
        return vec(x, y, z), r

    def pool(self, poly, y, name="water"):
        """Sheet of still water over a polygon (x, z)."""
        v, tri = self.fill(poly)
        self.plan["water"].append({"points": [vec(a, y, b) for a, b in v], "tri": tri.ravel().tolist(), "name": name})

    # ------------------------------------------------------------ polygons

    @staticmethod
    def fill(poly):
        rings = [np.array(r.coords)[:-1] for r in [poly.exterior, *poly.interiors]]
        v = np.concatenate(rings)
        tri = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
        # Seen from above (+y): x east, z south, so counter-clockwise from above means negative area in (x, z).
        a, b, c = v[tri[:, 0]], v[tri[:, 1]], v[tri[:, 2]]
        area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        return v, np.where((area > 0)[:, None], tri[:, ::-1], tri)

    def slab_solid(self, poly, y, t=0.2):
        """Walkable collision: top at y, t thick."""
        for g in _polys(poly):
            if g.area < 0.02:
                continue
            g = shapely.geometry.polygon.orient(g.simplify(0.04), 1.0)
            v, tri = self.fill(g)
            for h in (y, y - t):
                p = np.stack([v[:, 0], np.full(len(v), h), v[:, 1]], 1)
                self.collide(p[tri])
            for r in [g.exterior, *g.interiors]:
                c = np.array(r.coords)
                a, b = c[:-1], c[1:]
                lo = lambda q, h: np.stack([q[:, 0], np.full(len(q), h), q[:, 1]], 1)
                self.collide(np.stack([lo(a, y), lo(b, y), lo(b, y - t)], 1))
                self.collide(np.stack([lo(a, y), lo(b, y - t), lo(a, y - t)], 1))

    def deck(self, poly, y, along=0.0, width=0.24, t=0.055, layer=BOARDS, tint=RAW, gap=0.02, joists=True, worn=0.04, ragged=0.10, solid=True):
        """Planked floor over a polygon (x, z): boards run at `along` degrees, a few missing, ends uneven."""
        poly = poly.buffer(0)
        c = np.array(poly.centroid.coords[0])
        a = np.radians(along)
        u, v = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        q = np.array(shapely.convex_hull(poly).exterior.coords) - c
        s0, s1, t0, t1 = (q @ v).min(), (q @ v).max(), (q @ u).min() - 1, (q @ u).max() + 1
        with self.on("wood"):
            s = s0 + width / 2
            while s < s1:
                w = width * self.rng.uniform(0.82, 1.08)
                line = LineString([c + v * s + u * t0, c + v * s + u * t1]).intersection(poly)
                for g in getattr(line, "geoms", [line]):
                    if g.is_empty or g.length < 0.25 or self.rng.random() < worn:
                        continue
                    e = np.array(g.coords)[[0, -1]]
                    d = (e[1] - e[0]) / np.linalg.norm(e[1] - e[0])
                    e[0] -= d * self.rng.uniform(-0.02, ragged)
                    e[1] += d * self.rng.uniform(-0.02, ragged)
                    # Long boards are laid in two lengths.
                    L = np.linalg.norm(e[1] - e[0])
                    cuts = [0, L] if L < 4.2 else [0, L * self.rng.uniform(0.35, 0.65), L]
                    for k0, k1 in zip(cuts[:-1], cuts[1:]):
                        p0, p1 = e[0] + d * k0, e[0] + d * (k1 - 0.012)
                        h = y - t / 2 + self.rng.uniform(-0.008, 0.006)
                        self.bar(vec(p0[0], h + self.rng.uniform(-0.006, 0.006), p0[1]), vec(p1[0], h, p1[1]), w - gap, t, layer, tint, wear=self.rng.random())
                s += width
            if joists:
                k = t0 + 0.6
                while k < t1:
                    line = LineString([c + u * k + v * (s0 - 1), c + u * k + v * (s1 + 1)]).intersection(poly.buffer(-0.12))
                    for g in getattr(line, "geoms", [line]):
                        if not g.is_empty and g.length > 0.4:
                            e = np.array(g.coords)[[0, -1]]
                            self.bar(vec(e[0][0], y - t - 0.08, e[0][1]), vec(e[1][0], y - t - 0.08, e[1][1]), 0.11, 0.16, TIMBER, tint, wear=self.rng.random())
                    k += 1.5
        if solid:
            self.slab_solid(poly, y, t + 0.1)

    # ------------------------------------------------------------ timber works

    def rail(self, pts, h=1.0, posts=1.6, rope=True, solid=True, sag=0.09, r=0.045):
        """Handrail of poles along a polyline standing on the floor; ropes or poles between the posts."""
        pts = np.asarray(pts, float)
        with self.on("wood"):
            tops = []
            for a, b in zip(pts[:-1], pts[1:]):
                n = max(1, int(round(np.linalg.norm(b - a) / posts)))
                for k in range(n):
                    tops.append(a + (b - a) * k / n)
            tops.append(pts[-1])
            for p in tops:
                lean = vec(self.rng.normal() * 0.02, 0, self.rng.normal() * 0.02)
                self.log(p - UP * 0.25, p + UP * (h + 0.08) + lean, r, TIMBER, RAW, 6, 0.02, solid=False)
            for a, b in zip(tops[:-1], tops[1:]):
                for q, s in ((h, 1.0), (h * 0.52, 0.7)):
                    if rope:
                        self.rope(a + UP * q, b + UP * q, sag * s * self.rng.uniform(0.7, 1.4), 0.017, 6)
                    elif q == h or self.rng.random() < 0.8:
                        self.log(a + UP * q, b + UP * q, r * 0.75, TIMBER, RAW, 5, 0.02, solid=False)
        if solid:
            for a, b in zip(pts[:-1], pts[1:]):
                self.fence(a, b, h)

    def fence(self, a, b, h=1.0, t=0.05):
        """Thin collision under a handrail."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        if L < 0.05:
            return
        d = (b - a) / L
        side = unit(np.cross(d, UP))
        self.collide_box((a + b) / 2 + UP * h / 2, d, np.cross(side, d), side, vec(L / 2, h / 2, t))

    def flight(self, a, b, width=1.3, rails=(True, True), step=0.21, strings=True, layer=BOARDS):
        """Straight wooden stair from a (foot) to b (head), treads between two strings; a ramp to walk on."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        flat = vec(b[0] - a[0], 0, b[2] - a[2])
        run, rise = np.linalg.norm(flat), b[1] - a[1]
        d = flat / run
        side = np.cross(d, UP)
        n = max(2, int(round(abs(rise) / step)))
        with self.on("wood"):
            for i in range(n):
                p = a + d * run * (i + 0.5) / n + UP * rise * (i + 1) / n
                if 1 < i < n - 1 and self.rng.random() < 0.03:
                    continue
                w = width + self.rng.uniform(-0.05, 0.12)
                self.bar(p - side * w / 2 - UP * 0.025, p + side * w / 2 - UP * 0.025, max(0.24, run / n * 0.96), 0.05, layer, RAW, wear=self.rng.random())
            if strings:
                for s in (-1, 1):
                    o = side * s * (width / 2 - 0.06) - UP * 0.16
                    self.bar(a + o - d * 0.1, b + o, 0.08, 0.22, TIMBER, RAW, wear=0.6)
        L = np.hypot(run, rise)
        self.walk("volée", [a, b])
        x = (d * run + UP * rise) / L
        y = np.cross(side, x)
        self.collide_box((a + b) / 2 + UP * 0.02 - y * 0.10, x, y, side, vec(L / 2 + 0.08, 0.10, width / 2))
        for s, on in zip((-1, 1), rails):
            if on:
                o = side * s * (width / 2 + 0.04)
                self.rail([a + o + UP * 0.05, b + o + UP * 0.05], 0.95, 1.9)

    def ladder(self, foot, head, out, width=0.5, step=0.32):
        """Ladder against something; `out` points to the climber. Marked as climbable."""
        foot, head = np.asarray(foot, float), np.asarray(head, float)
        z = unit(vec(out[0], 0, out[2]))
        x = np.cross(UP, z)
        with self.on("wood"):
            for s in (-1, 1):
                self.log(foot + x * s * width / 2, head + x * s * width / 2 + UP * 0.9, 0.045, TIMBER, RAW, 6, 0.008, solid=False)
            L = np.linalg.norm(head - foot)
            for k in range(int(L / step) + 1):
                p = foot + (head - foot) * (k * step + 0.2) / L
                self.rod([p - x * width * 0.56, p + x * width * 0.56], 0.026, TIMBER, RAW, 5)
        c = (foot + head) / 2
        self.collide_box(c, x, unit(head - foot), np.cross(x, unit(head - foot)), vec(width / 2 + 0.05, L / 2, 0.04))
        self.climb(c + UP * 0.4, z, max(0.6, width), (head[1] - foot[1]) / 2 + 0.5, ivy=False, side=x)

    def bridge(self, a, b, width=1.3, sag=0.6, missing=(), hand=1.05, plank=0.21):
        """Rope bridge between two points of floor."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        d = unit(vec(b[0] - a[0], 0, b[2] - a[2]))
        side = np.cross(d, UP)
        at = lambda t: a + (b - a) * t - UP * sag * 4 * t * (1 - t)
        n = int(L / (plank + 0.035))
        with self.on("wood"):
            for i in range(n):
                if i in missing or self.rng.random() < 0.025:
                    continue
                t = (i + 0.5) / n
                w = width * self.rng.uniform(0.94, 1.12)
                tilt = UP * self.rng.normal() * 0.012
                p = at(t) - UP * 0.025
                self.bar(p - side * w / 2 - tilt, p + side * w / 2 + tilt, plank * self.rng.uniform(0.8, 1.05), 0.045, BOARDS, RAW, up=unit(np.cross(side, at(t + 0.01) - at(t - 0.01))) * 1.0, wear=self.rng.random())
            ts = np.linspace(0, 1, max(9, int(L / 1.1)))
            for s in (-1, 1):
                self.rod([at(t) + side * s * width * 0.47 - UP * 0.06 for t in ts], 0.032, CANVAS, OCHRE, 6)
                self.rod([at(t) + side * s * (width * 0.5 + 0.06) + UP * (hand - 0.12 * np.sin(np.pi * t)) for t in ts], 0.026, CANVAS, OCHRE, 5)
                for t in ts[1:-1]:
                    self.rod([at(t) + side * s * width * 0.48 - UP * 0.05, at(t) + side * s * (width * 0.5 + 0.06) + UP * (hand - 0.12 * np.sin(np.pi * t))], 0.011, CANVAS, OCHRE, 3)
                for t in (0.0, 1.0):
                    p = at(t) + side * s * (width * 0.5 + 0.1)
                    self.log(p - UP * 0.7, p + UP * (hand + 0.25), 0.075, TIMBER, RAW, 7, 0.01)
        self.walk("pont", [at(t) for t in np.linspace(0, 1, 13)])
        m = max(4, int(L / 1.6))
        for i in range(m):
            p, q = at(i / m), at((i + 1) / m)
            z = unit(q - p)
            y = np.cross(z, np.cross(UP, z))
            y = y * np.sign(y[1])
            self.collide_box((p + q) / 2 - y * 0.05, np.cross(y, z), y, z, vec(width / 2, 0.05, np.linalg.norm(q - p) / 2 + 0.03))
            for s in (-1, 1):
                self.collide_box((p + q) / 2 + side * s * (width / 2 + 0.05) + y * 0.45, np.cross(y, z), y, z, vec(0.03, 0.45, np.linalg.norm(q - p) / 2 + 0.03))

    def helix(self, center, inner, y0, y1, deg0, turn, width=1.5, rise=0.21, rails=True, brace=1.4, wall=None, skip=(), root=None):
        """Stair of thick boards winding round a trunk. center(y) -> (x, z); inner(deg, y) -> radius where the
        boards enter the wood; turn: degrees travelled, signed. Returns the point of arrival on the axis of the steps."""
        n = int(round((y1 - y0) / rise))
        rim, feet = [], []
        with self.on("wood"):
            for i in range(n + 1):
                t = i / n
                y = y0 + (y1 - y0) * t
                deg = deg0 + turn * t
                a = np.radians(deg)
                o = vec(np.cos(a), 0, np.sin(a))
                c = center(y)
                r = inner(deg, y)
                p = vec(c[0], y, c[1]) + o * r
                feet.append((p, o))
                rim.append(p + o * (width + 0.02))
                if i in skip:
                    continue
                w = 0.30 * self.rng.uniform(0.9, 1.1)
                j = self.rng.normal() * 0.02
                self.bar(p - o * (root(deg, y) if root else 0.5) + UP * (j * 0.2 - 0.04), p + o * (width + self.rng.uniform(-0.05, 0.1)) - UP * 0.04, w, 0.08, BOARDS, RAW, wear=self.rng.random())
                if i % 3 == 0:
                    self.log(p + o * width * 0.78 - UP * 0.10, p - o * 0.35 - UP * brace, 0.055, TIMBER, RAW, 6, 0.02, solid=False)
            if rails:
                step = 4
                tops = []
                for i in range(0, n + 1, step):
                    q = rim[i] - feet[i][1] * 0.08
                    self.log(q - UP * 0.2, q + UP * 1.05, 0.042, TIMBER, RAW, 6, 0.02, solid=False)
                    tops.append(q + UP * 0.98)
                for p, q in zip(tops[:-1], tops[1:]):
                    self.rope(p, q, 0.06, 0.018, 5)
                    self.rope(p - UP * 0.46, q - UP * 0.46, 0.05, 0.013, 5)
        self.walk("vis", [(p + q) / 2 for (p, _), q in zip(feet, rim)][::2])
        # A smooth ramp under the feet, one metre high rail at the rim.
        for i in range(n):
            if i in skip:
                continue
            (p, o), (q, u) = feet[i], feet[i + 1]
            a0, a1, b0, b1 = p - o * 0.3, p + o * width, q - u * 0.3, q + u * width
            lo = UP * 0.16
            deck = [[a0, a1, b1], [a0, b1, b0], [a0 - lo, b1 - lo, a1 - lo], [a0 - lo, b0 - lo, b1 - lo], [a1, a1 - lo, b1 - lo], [a1, b1 - lo, b1]]
            # Floor upwards whichever way the stair turns.
            self.collide([t[::-1] for t in deck] if np.cross(a1 - a0, b1 - a0)[1] < 0 else deck)
            if rails:
                self.collide([[a1, b1, b1 + UP], [a1, b1 + UP, a1 + UP]])
        return feet[-1][0] + feet[-1][1] * width / 2

    def perch(self, foot, r, y, R, along=0.0, open_at=(), rail=True, squash=1.0, brace=2.6, sides=14, gap=26.0):
        """Round floor hugging a trunk, on raking struts; open_at: degrees where the rail lets people through."""
        x, z = foot[0], foot[2]
        disc = ring(x, z, R, sides, 0.05, self.rng, squash)
        self.deck(disc.difference(ring(x, z, r * 0.93, 12)), y, along=along)
        pol = lambda d, q, h: vec(x + np.cos(np.radians(d)) * q, h, z + np.sin(np.radians(d)) * q)
        with self.on("wood"):
            for d in np.arange(0, 360, 45) + 12:
                self.log(pol(d, R * 0.86, y - 0.18), pol(d, r * 0.92, y - brace), 0.10, TIMBER, RAW, 7, 0.02, solid=False)
        if rail:
            with self.fine():
                run, ds = [], np.arange(0, 361, 15)
                for d in ds:
                    shut = all(abs((d - o + 180) % 360 - 180) > gap / 2 for o in open_at)
                    if shut:
                        run.append(pol(d, R * 0.96, y))
                    if (not shut or d == ds[-1]) and run:
                        if len(run) > 1:
                            self.rail(run, 1.0, 1.7)
                        run = []
        return pol

    # ------------------------------------------------------------ iron and stone

    def iron_stair(self, center, r, y0, y1, turns, layer, tint, tread=0.055, steps=None, core=0.07, rail=True, start=0.0):
        """Cast-iron spiral stair around a newel."""
        n = steps or int(round((y1 - y0) / 0.2))
        x, z = center
        self.rod([vec(x, y0 - 0.1, z), vec(x, y1 + 1.0, z)], core, layer, tint, 10)
        prev = None
        self.walk("vis de fer", [vec(x + np.cos(a) * r * 0.62, y0 + (y1 - y0) * t, z + np.sin(a) * r * 0.62) for t in np.linspace(0, 1, 40) for a in (start + turns * TAU * t,)])
        with self.fine(120.0):
            for i in range(n):
                y = y0 + (y1 - y0) * (i + 1) / n
                a0, a1 = start + turns * TAU * i / n, start + turns * TAU * (i + 1.12) / n
                P = [vec(x, y, z) + vec(np.cos(a), 0, np.sin(a)) * q for a, q in ((a0, core), (a0, r), (a1, r), (a1, core))]
                up = np.cross(P[1] - P[0], P[2] - P[0])
                order = [0, 1, 2, 3] if up[1] > 0 else [3, 2, 1, 0]
                top = np.array([P[k] for k in order])
                uv = top[:, [0, 2]]
                self.add(top, UP, uv, layer, [[0, 1, 2], [0, 2, 3]], 0.7, tint)
                self.add(top[::-1] - UP * tread, -UP, uv[::-1], layer, [[0, 1, 2], [0, 2, 3]], 0.3, tint)
                for k in range(4):
                    e0, e1 = top[k], top[(k + 1) % 4]
                    nn = unit(np.cross(e1 - e0, UP) + 1e-9)
                    q = [e0 - UP * tread, e1 - UP * tread, e1, e0]
                    tri = [[0, 1, 2], [0, 2, 3]]
                    if np.cross(q[1] - q[0], q[2] - q[0]) @ nn < 0:
                        tri = [[0, 2, 1], [0, 3, 2]]
                    self.add(q, nn, [[0, 0], [1, 0], [1, tread], [0, tread]], layer, tri, 0.6, tint)
                m = (a0 + a1) / 2
                foot = vec(x + np.cos(m) * (r - 0.04), y, z + np.sin(m) * (r - 0.04))
                if rail:
                    self.rod([foot, foot + UP * 1.0], 0.011, layer, tint, 4)
                    if prev is not None:
                        self.rod([prev, foot + UP * 1.0], 0.022, layer, tint, 5)
                    prev = foot + UP * 1.0
        for i in range(n):
            y = y0 + (y1 - y0) * i / n
            h = (y1 - y0) / n
            a0, a1 = start + turns * TAU * i / n, start + turns * TAU * (i + 1) / n
            p = lambda a, q, yy: vec(x + np.cos(a) * q, yy, z + np.sin(a) * q)
            A, B, C, D = p(a0, core, y), p(a0, r, y), p(a1, r, y + h), p(a1, core, y + h)
            self.collide([[A, B, C], [A, C, D], [A - UP * 0.1, C - UP * 0.1, B - UP * 0.1], [A - UP * 0.1, D - UP * 0.1, C - UP * 0.1]])
            if rail:
                self.collide([[B, C, C + UP * 0.95], [B, C + UP * 0.95, B + UP * 0.95]])

    def ladder_iron(self, foot, y1, out, width=0.42, layer=RUST, tint=IRON):
        """Rungs of iron between two rails, standing 15 cm from what carries them."""
        foot, z = np.asarray(foot, float), unit(out)
        x = np.cross(UP, z)
        top = vec(foot[0], y1, foot[2])
        with self.on("wall"):
            for s in (-1, 1):
                self.rod([foot + x * s * width / 2, top + x * s * width / 2 + UP * 0.95], 0.022, layer, tint, 6)
            for y in np.arange(foot[1] + 0.3, y1 + 0.1, 0.3):
                self.rod([vec(foot[0], y, foot[2]) - x * width / 2, vec(foot[0], y, foot[2]) + x * width / 2], 0.014, layer, tint, 5)
        c = (foot + top) / 2
        self.collide_box(c, x, UP, z, vec(width / 2, (y1 - foot[1]) / 2, 0.03))
        self.climb(c + UP * 0.4, z, 0.6, (y1 - foot[1]) / 2 + 0.5, ivy=False, side=x)

    def wall(self, a, b, poly, t, layer, field=None, **k):
        """Upright plate from a to b (x, z), outer face on the right hand of a -> b seen from above; poly in (metres along, height)."""
        a, b = vec(a[0], 0, a[1]), vec(b[0], 0, b[1])
        u = unit(b - a)
        with self.on("wall"):
            return self.plate(poly, a, u, UP, t, layer, field=field, **k)

    def turret(self, x, z, r, y0, y1, t, layer, gaps=(), slits=(), sides=14, field=None, bias=0.0, course=0.31):
        """Round tower of blocks; gaps: doors [(degrees, half width in degrees, y0, y1)]; slits: [(degrees, y)]."""
        step = 360 / sides
        y, row = y0, 0
        with self.on("wall"):
            while y < y1 - 0.05:
                h = min(course, y1 - y)
                for k in range(sides):
                    d = (k + 0.5 * (row % 2)) * step
                    p = vec(x + np.cos(np.radians(d)) * (r - t / 2), y + h / 2, z + np.sin(np.radians(d)) * (r - t / 2))
                    if any(abs((d - e + 180) % 360 - 180) < w and q0 < y + h / 2 < q1 for e, w, q0, q1 in gaps):
                        continue
                    if any(abs((d - e + 180) % 360 - 180) < max(step * 0.52, 7.5) and abs(y + h / 2 - q) < 0.52 for e, q in slits):
                        continue
                    if field is not None and field(p[None], bias)[0] < 0:
                        continue
                    out = vec(np.cos(np.radians(d)), 0, np.sin(np.radians(d)))
                    w = 2 * r * np.tan(np.radians(step / 2)) * 1.01
                    self.box(p + out * self.rng.uniform(-0.008, 0.008), (w, h - 0.008, t), layer, x=vec(-out[2], 0, out[0]), wear=float(self.rng.uniform(0.1, 0.4)), solid=True)
                y += h
                row += 1

    def stones(self, centers, size, layer, spread=0.25, solid=True, moss=0.0):
        """Loose worn blocks, half sunk."""
        for x, z in centers:
            s = np.asarray(size) * self.rng.uniform(1 - spread, 1 + spread, 3)
            self.chunk((x, self.ground(x, z) + s[1] * 0.22, z), s, layer, flat=True, solid=solid)

    # ------------------------------------------------------------ output

    def save(self, folder, rays=40, only=None):
        """Occlusion takes the whole place and its relief into account."""
        g = np.arange(-60, 60.1, 4.0)
        x, z = np.meshgrid(g, g, indexing="ij")
        q = np.stack([x, self.land(x, z), z], -1)
        a, b, c, d = q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]
        caster = [np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])]
        merged = {}
        for name, box in self.pieces.items():
            self.parts = box["parts"]
            for surf in list(box["parts"]):
                m = self.merged(surf)
                if m is None:
                    continue
                merged[name, surf] = m
                if surf in SHADED and not name.endswith("_fin"):
                    caster.append(m["pos"][m["tri"]])
            for surf, groups in box["raw"].items():
                if surf == "bark":
                    caster += [k["pos"][k["tri"]] for k in groups]
        caster = np.concatenate(caster)
        for name, box in self.pieces.items():
            if only and name not in only:
                continue
            out = {}
            for (owner, surf), m in merged.items():
                if owner != name:
                    continue
                if surf in SHADED:
                    ao = self.bake_ao(m, caster, rays, ground=False) * m["occ"]
                    if surf == "cloth":
                        ao = np.maximum(ao, self.bake_ao({**m, "nrm": -m["nrm"]}, caster, rays, ground=False))
                    col = np.stack([(m["layer"] * 8 + 4) / 255, ao, m["wear"], (m["tint"] * 8 + 4) / 255], 1)
                else:
                    # Other surfaces: r = tone, g = own light or age, b = random, a = spare.
                    col = np.stack([m["layer"] / 31, m["wear"], m["occ"], m["tint"] / 31], 1)
                pos, nrm, tan, uv, col, tri = weld(m["pos"], m["nrm"], m["tan"], m["uv"], col, m["tri"])
                out[surf] = {"pos": pos, "nrm": nrm, "tan": tan, "uv": uv, "col": col, "tri": tri}
            for surf, groups in box["raw"].items():
                from wilds_kit import merge
                out[surf] = merge(groups)
            solid = None
            if box["solid"]:
                s = np.round(np.concatenate(box["solid"]), 2)
                s = s[np.linalg.norm(np.cross(s[:, 1] - s[:, 0], s[:, 2] - s[:, 0]), axis=1) > 4e-3]
                solid = s
                print(f"  {name}: {len(s)} triangles de collision")
            if out:
                save_raw(folder, f"{self.key}_{name}", out, solid=solid, lod_over=30000, keep=self.keep.get(name, 0))
        self.plan["pieces"] = [{"name": f"{self.key}_{n}", **b["look"]} for n, b in self.pieces.items() if b["raw"] or any(len(v) for v in b["parts"].values())] + self.plan["pieces"]
        self.write_plan()

    def write_plan(self):
        MODELS.mkdir(parents=True, exist_ok=True)

        def plain(o):
            if isinstance(o, np.ndarray):
                return [round(float(v), 3) for v in o] if o.ndim == 1 else [plain(v) for v in o]
            return float(o)
        p = dict(self.plan)
        # The plants, by far the longest part, are read apart on another thread.
        (MODELS / f"{self.key}_plants.json").write_text(json.dumps(p.pop("plants"), default=plain, ensure_ascii=False), "utf-8")
        (MODELS / f"{self.key}.json").write_text(json.dumps(p, default=plain, ensure_ascii=False), "utf-8")
        p = self.plan
        print(f"  {self.key}.json : {len(p['pieces'])} morceaux, {len(p['anchors'])} prises, {len(p['climb'])} murs, {len(p['things'])} objets, {len(p['plants'])} plantes")


def ring(cx, cz, r, n=24, jag=0.0, rng=None, squash=1.0, turn=0.0):
    """Irregular disc as a polygon (x, z)."""
    a = np.arange(n) * TAU / n + np.radians(turn)
    q = r * (1 + (rng.uniform(-jag, jag, n) if rng is not None else 0))
    return Polygon(np.stack([cx + np.cos(a) * q, cz + np.sin(a) * q * squash], 1))


__all__ = ["Place", "ring", "yaw", "BARK", "BOARDS", "CANVAS", "CREAM", "METAL", "OCHRE", "RAW", "TIMBER", "WOOL", "noise", "smooth"]
