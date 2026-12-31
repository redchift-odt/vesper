"""Wrecks for the roads of Les Friches: a small round saloon, a lorry with its load, a coach, a sidecar.

    python works_wrecks.py <raw folder> [name ...]        then bake.gd, into models/epaves/

Bodies are true volumes: silhouettes drawn in side, front and top view are intersected with soft edges, then the
panels are cut out of that skin (doors, bonnets, windows) exactly where they are drawn. Nothing is copied from a
real make. Skin "epave" is read by plus/epaves/tole.gdshader: COLOR as in ruinlib.py (r = matter, g = occlusion,
b = wear, a = colour), UV = (moving part, share of moss). Each model comes three times: whole, _m (from 40 m),
_l (from 130 m). x: left side of the car, y: up, z: forwards; the origin is on the ground, in the middle.
"""
from contextlib import contextmanager

import contourpy
import mapbox_earcut as earcut

from camp_models import BOARDS as PLANK, CANVAS, CREAM as LINEN, INDIGO, KILIM, LEATHER as HIDE, MADDER, OCHRE as SAFFRON, RAW, TIMBER, WOOL
from shapely.ops import substring

from ruinlib import _polys
from works_lib import *
from works_track import compose

# Matters of tole.gdshader.
COAT, BARE, CHROME, RUBBER, SEAT, TRIM, LAMP, ENAMEL, FELT = range(9)
# Colours: 0 = tint of the car, 1 = its second tone, then a fixed table.
MAIN, SECOND, C_BLACK, C_CREAM, C_BROWN, C_GREEN, C_RED, C_GREY, C_BLUE, C_STRAW = range(10)
# Moving parts, turned or lost by the shader.
FIXED, DOOR_L, DOOR_R, HOOD_L, HOOD_R, BOOT, BUMP_F, BUMP_B, LAMP_L, LAMP_R, CAP_A, CAP_B, MIRROR, EXTRA_A, EXTRA_B, EXTRA_C = range(16)


# ---------------------------------------------------------------- drawing

def smax(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * k * 0.25


def smin(a, b, k):
    return -smax(-a, -b, k)


def curve(pts, n=6, closed=True):
    """Smooth line through the points. A point given with a third value 1 is a sharp corner."""
    P = np.array([p[:2] for p in pts], float)
    sharp = np.array([len(p) > 2 and p[2] for p in pts], bool)
    k = len(P)
    out = []
    for i in range(k if closed else k - 1):
        p1, p2 = P[i], P[(i + 1) % k]
        p0 = P[(i - 1) % k] if closed or i > 0 else 2 * p1 - p2
        p3 = P[(i + 2) % k] if closed or i + 2 < k else 2 * p2 - p1
        d = np.linalg.norm(p2 - p1)
        t1 = (p2 - p0) / max(np.linalg.norm(p1 - p0) + d, 1e-9) * d
        t2 = (p3 - p1) / max(np.linalg.norm(p3 - p2) + d, 1e-9) * d
        if sharp[i]:
            t1 = p2 - p1
        if sharp[(i + 1) % k]:
            t2 = p2 - p1
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append((2 * t ** 3 - 3 * t ** 2 + 1) * p1 + (t ** 3 - 2 * t ** 2 + t) * t1 + (-2 * t ** 3 + 3 * t ** 2) * p2 + (t ** 3 - t ** 2) * t2)
    if not closed:
        out.append(P[-1:])
    return np.concatenate(out)


class Shape:
    """Signed distance to a closed drawing, negative inside."""
    known = {}

    def __init__(self, pts, n=6, mirror=False, h=0.009):
        """mirror: the points are the right half (first coordinate >= 0), from bottom to top or front to back."""
        if mirror:
            half = [tuple(p) for p in pts]
            pts = half + [(-p[0], *p[1:]) for p in half[::-1] if abs(p[0]) > 1e-6]
        self.p = curve(pts, n)
        # Read once on a fine grid, then interpolated: thousands of rays cross every drawing.
        self.lo, self.h = self.p.min(0) - 0.5, h
        key = (self.p.tobytes(), h)
        if key not in self.known:
            nu, nv = (np.ceil((np.ptp(self.p, axis=0) + 1.0) / self.h)).astype(int) + 1
            g = np.stack(np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij"), -1) * self.h + self.lo
            self.known[key] = self.exact(g[..., 0], g[..., 1])
        self.grid = self.known[key]

    def __call__(self, u, v):
        x, y = (np.asarray(u) - self.lo[0]) / self.h, (np.asarray(v) - self.lo[1]) / self.h
        nu, nv = self.grid.shape
        cx, cy = np.clip(x, 0, nu - 1.001), np.clip(y, 0, nv - 1.001)
        i, j = cx.astype(int), cy.astype(int)
        s, t = cx - i, cy - j
        g = self.grid
        d = (g[i, j] * (1 - s) + g[i + 1, j] * s) * (1 - t) + (g[i, j + 1] * (1 - s) + g[i + 1, j + 1] * s) * t
        return d + (np.abs(x - cx) + np.abs(y - cy)) * self.h

    def exact(self, u, v):
        q = np.stack([np.ravel(u), np.ravel(v)], 1)
        a, b = self.p, np.roll(self.p, -1, 0)
        out = np.empty(len(q))
        for i in range(0, len(q), 6000):
            c = q[i:i + 6000, None]
            e, w = (b - a)[None], c - a[None]
            t = np.clip((w * e).sum(-1) / np.maximum((e * e).sum(-1), 1e-12), 0, 1)
            d = np.sqrt((((w - e * t[..., None]) ** 2).sum(-1)).min(1))
            up = (a[None, :, 1] <= c[..., 1]) != (b[None, :, 1] <= c[..., 1])
            x = a[None, :, 0] + (c[..., 1] - a[None, :, 1]) / np.where(np.abs(e[..., 1]) < 1e-12, 1e-12, e[..., 1]) * e[..., 0]
            inside = (up & (x > c[..., 0])).sum(1) % 2 == 1
            out[i:i + 6000] = np.where(inside, -d, d)
        return out.reshape(np.shape(u))


class Hull:
    """Rounded volume F(p) < 0 seen from an axis: each point of its skin has two coordinates, a along the axis
    (going over its rounded ends) and b around it, both about in metres. Panels are polygons (a, b)."""

    def __init__(self, F, o, axis, e1, s0, s1, R, reach=2.4):
        self.F, self.o, self.ax, self.e1 = F, np.asarray(o, float), unit(axis), unit(e1)
        self.e2 = np.cross(self.e1, self.ax)
        self.s0, self.s1, self.R, self.reach = s0, s1, R, reach
        self.a0, self.a1 = s0 - R * np.pi / 2, s1 + R * np.pi / 2

    def ray(self, c, d, far=None):
        """Outermost crossing of the skin along c + d r."""
        far = self.reach if far is None else far
        r = np.linspace(0, far, 41)
        f = np.stack([self.F(c + d * x) for x in r], 1) < 0
        hit = f.any(1)
        last = np.where(hit, len(r) - 1 - np.argmax(f[:, ::-1], 1), 0)
        lo, hi = r[last], r[np.minimum(last + 1, len(r) - 1)]
        for _ in range(16):
            m = (lo + hi) / 2
            inside = self.F(c + d * m[:, None]) < 0
            lo, hi = np.where(inside, m, lo), np.where(inside, hi, m)
        return c + d * ((lo + hi) / 2)[:, None], hit

    def normal(self, p, e=0.010):
        return unit(np.stack([self.F(p + v * e) - self.F(p - v * e) for v in np.eye(3)], 1))

    def at(self, ab, depth=0.0):
        ab = np.asarray(ab, float).reshape(-1, 2)
        sc = np.clip(ab[:, 0], self.s0, self.s1)
        fi, th = np.clip((ab[:, 0] - sc) / self.R, -1.5607, 1.5607), ab[:, 1] / self.R
        rad = np.cos(th)[:, None] * self.e1 + np.sin(th)[:, None] * self.e2
        d = np.cos(fi)[:, None] * rad + np.sin(fi)[:, None] * self.ax
        p, _ = self.ray(self.o + sc[:, None] * self.ax, d)
        n = self.normal(p)
        u = np.cos(fi)[:, None] * self.ax - np.sin(fi)[:, None] * rad
        u = unit(u - n * (u * n).sum(1, keepdims=True))
        return p - n * np.broadcast_to(depth, (len(p),))[:, None], u, np.cross(n, u), n

    def find(self, p):
        """(a, b) of points of the skin."""
        q = np.asarray(p, float) - self.o
        s, u, v = q @ self.ax, q @ self.e1, q @ self.e2
        sc = np.clip(s, self.s0, self.s1)
        return np.stack([sc + np.arctan2(s - sc, np.hypot(u, v)) * self.R, np.arctan2(v, u) * self.R], 1)

    def view(self, pts, plane, step=0.03, closed=True):
        """Drawing made in side view "zy" (from the left, "ZY" from the right), front "xy", back "XY", top "xz"."""
        q = np.asarray([p[:2] for p in pts], float)
        q2 = np.concatenate([q, q[:1]]) if closed else q
        out = []
        for a, b in zip(q2[:-1], q2[1:]):
            k = max(1, int(np.ceil(np.linalg.norm(b - a) / step)))
            out.append(a + (b - a) * np.linspace(0, 1, k, endpoint=False)[:, None])
        q = np.concatenate(out + ([] if closed else [q2[-1:]]))
        o = np.zeros(len(q))
        if plane in ("zy", "ZY"):
            c, d = np.stack([o, q[:, 1], q[:, 0]], 1), X * (1 if plane == "zy" else -1)
        elif plane in ("xy", "XY"):
            c, d = np.stack([q[:, 0], q[:, 1], o], 1), Z * (1 if plane == "xy" else -1)
        else:
            c, d = np.stack([q[:, 0], o + 0.4, q[:, 1]], 1), UP
        p, hit = self.ray(c, np.broadcast_to(d, c.shape), 5.0)
        if not hit.all():
            p = p[hit]
        return self.find(p)

    def poly(self, pts, plane, r=0.0, slim=0.0025, **more):
        """Closed drawing as a polygon of the skin; r rounds its corners."""
        g = Polygon([p[:2] for p in pts])
        if r:
            g = g.buffer(-r, 4).buffer(r * 2, 4).buffer(-r, 4)
        return shapely.make_valid(Polygon(self.view(np.array(g.exterior.coords)[:-1], plane, **more))).buffer(0).simplify(slim)

    def end(self, pts, plane, r=0.0, slim=0.0025):
        """Closed drawing round the front (or back) pole of the skin."""
        g = Polygon([p[:2] for p in pts])
        if r:
            g = g.buffer(-r, 4).buffer(r * 2, 4).buffer(-r, 4)
        q = self.view(np.array(g.exterior.coords)[:-1], plane, 0.02)
        q = q[np.argsort(q[:, 1])]
        e = np.pi * self.R
        far = self.a1 if q[:, 0].mean() > (self.a0 + self.a1) / 2 else self.a0
        y = (q[0, 0] + q[-1, 0]) / 2
        return Polygon(np.concatenate([[[far, -e], [y, -e]], q, [[y, e], [far, e]]])).buffer(0).simplify(slim)

    def region(self, fn, step=0.04):
        """Polygon of the skin where fn(points) > 0."""
        e = np.pi * self.R
        a, b = np.linspace(self.a0, self.a1, int((self.a1 - self.a0) / step) + 1), np.linspace(-e, e, int(2 * e / step) + 1)
        g = np.stack(np.meshgrid(a, b), -1)
        f = fn(self.at(g.reshape(-1, 2))[0]).reshape(g.shape[:2])
        f = np.pad(f, 1, constant_values=-1.0)
        a2, b2 = np.concatenate([[a[0] - 1e-4], a, [a[-1] + 1e-4]]), np.concatenate([[b[0] - 1e-4], b, [b[-1] + 1e-4]])
        gen = contourpy.contour_generator(a2, b2, f, fill_type="OuterOffset")
        out = []
        for pts, off in zip(*gen.filled(0.0, 1e9)):
            rings = [pts[i:j] for i, j in zip(off[:-1], off[1:])]
            out.append(shapely.make_valid(Polygon(rings[0], [r for r in rings[1:] if len(r) > 3])))
        return shapely.union_all(out)


# ---------------------------------------------------------------- the kit

class Wreck(Works):
    """level: 0 whole, 1 from 40 m, 2 from 130 m."""

    def __init__(self, seed, level=0):
        super().__init__(seed)
        self.level = level
        self.target = "epave"
        self.meta = {"seeds": [], "hinges": [], "boxes": [], "climbs": [], "spots": {}}
        self.moss = 0.3
        self.part = FIXED

    def pick(self, *v):
        return v[self.level]

    @contextmanager
    def piece(self, part=None, moss=None):
        """Everything made inside belongs to a moving part, or holds more or less moss."""
        old = self.part, self.moss
        self.part = self.part if part is None else part
        self.moss = self.moss if moss is None else moss
        yield self
        self.part, self.moss = old

    def add(self, pos, nrm, uv, layer, tris, wear=0.0, tint=0, tan=None, surf=None, occ=1.0):
        super().add(pos, nrm, uv, layer, tris, wear, tint, tan, surf, occ)
        if self.target == "epave" and len(self.parts["epave"]):
            q = self.parts["epave"][-1]
            q["ab"], q["uv"] = q["uv"] * [1, -1], np.broadcast_to([self.part + 0.5, self.moss], q["uv"].shape).copy()

    def _face(self, at, face, depth, sign, layer, cell, tint, us, vs, uv0, fract, occ):
        """As in ruinlib.py, but every point of the panel is thrown on the hull at once."""
        x0, y0, x1, y1 = face.bounds
        gu = np.concatenate([[x0 - 1], us[(us > x0) & (us < x1)], [x1 + 1]])
        gv = np.concatenate([[y0 - 1], vs[(vs > y0) & (vs < y1)], [y1 + 1]])
        bx, by = np.meshgrid(np.arange(len(gu) - 1), np.arange(len(gv) - 1))
        bx, by = bx.ravel(), by.ravel()
        valid = face if face.is_valid else shapely.make_valid(face)
        points, tris, n = [], [], 0
        for c in shapely.intersection(shapely.box(gu[bx], gv[by], gu[bx + 1], gv[by + 1]), valid):
            for g in _polys(c):
                if g.area < 1e-5:
                    continue
                rings = [np.array(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
                v = np.concatenate(rings)
                tri = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3).astype(int)
                if not len(tri):
                    continue
                a, b = v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]]
                area = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
                points.append(v)
                tris.append(np.where((area * sign > 0)[:, None], tri, tri[:, ::-1]) + n)
                n += len(v)
        if points:
            v = np.concatenate(points)
            p, U, V, N = at(v, depth)
            self.add(p, N * sign, v * [sign, 1], layer, np.concatenate(tris), 0.0, tint, tan=U * sign, occ=occ)

    def merged(self, surf):
        for q in self.parts[surf]:
            q.pop("ab", None)
        return super().merged(surf)

    @contextmanager
    def pose(self, R, t):
        """What is made inside is then turned by R and moved by t, with its marks."""
        n = {k: len(v) for k, v in self.parts.items()}
        s, h, c = len(self.meta["seeds"]), len(self.meta["hinges"]), len(self.solid)
        b, w = len(self.meta["boxes"]), len(self.meta["climbs"])
        yield self
        for q in self.meta["boxes"][b:]:
            B = R @ (np.stack(q[2], 1) if len(q) > 2 else np.eye(3))
            q[:] = [R @ q[0] + t, q[1], [B[:, 0], B[:, 1], B[:, 2]]]
        for q in self.meta["climbs"][w:]:
            q["c"], q["n"], q["s"] = R @ q["c"] + t, R @ q["n"], R @ q["s"]
        for k, v in self.parts.items():
            for q in v[n.get(k, 0):]:
                q["pos"], q["nrm"], q["tan"] = q["pos"] @ R.T + t, q["nrm"] @ R.T, q["tan"] @ R.T
        for q in self.meta["seeds"][s:]:
            q["p"], q["n"] = R @ q["p"] + t, R @ q["n"]
        for q in self.meta["hinges"][h:]:
            q["p"], q["axis"] = R @ q["p"] + t, R @ q["axis"]
        for i in range(c, len(self.solid)):
            self.solid[i] = self.solid[i] @ R.T + t

    @contextmanager
    def twice(self, swap=None):
        """What is made inside is made again on the right side. swap: moving parts of the left -> of the right."""
        n = {k: len(v) for k, v in self.parts.items()}
        s = len(self.meta["seeds"])
        yield self
        flip = np.array([-1.0, 1, 1])
        for k, v in list(self.parts.items()):
            for q in v[n.get(k, 0):]:
                w = {a: b.copy() for a, b in q.items()}
                w["pos"], w["nrm"], w["tan"], w["tri"] = q["pos"] * flip, q["nrm"] * flip, q["tan"] * flip, q["tri"][:, ::-1]
                if swap and k == "epave":
                    for a, b in swap.items():
                        w["uv"][:, 0] = np.where(np.abs(q["uv"][:, 0] - a - 0.5) < 0.1, b + 0.5, w["uv"][:, 0])
                self.parts[k].append(w)
        for q in self.meta["seeds"][s:]:
            self.meta["seeds"].append({**q, "p": q["p"] * flip, "n": q["n"] * flip})

    def hinge(self, part, p, axis, lo, hi, odds, lost=0.0):
        """The part turns round p (radians, between lo and hi) on a share `odds` of the wrecks, and is gone on `lost`."""
        self.meta["hinges"].append({"part": part, "p": np.asarray(p, float), "axis": unit(axis), "lo": lo, "hi": hi, "odds": odds, "lost": lost})

    def block(self, x0, y0, z0, x1, y1, z1, R=None):
        """Box that stops the hunter and what he shoots."""
        q = [vec((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), vec(x1 - x0, y1 - y0, z1 - z0)]
        self.meta["boxes"].append(q if R is None else q + [[R[:, 0], R[:, 1], R[:, 2]]])

    def seed(self, kind, p, n=UP, s=1.0):
        """Where something may grow. kind: moss, grass, fern, vine (hangs) or flower."""
        self.meta["seeds"].append({"k": kind, "p": np.asarray(p, float), "n": unit(n), "s": float(s)})

    def panel_of(self, hull, poly, layer=COAT, tint=MAIN, t=0.016, back=None, du=0.11, dv=0.10, bevel=0.010, rust=0.5, depth=0.0, holes=0.0, rim=None, min_area=0.0004, slim=0.0022, hidden=None):
        """A pressed sheet cut out of a hull."""
        if poly.is_empty:
            return
        k = self.pick(1.0, 2.3, 2.9)
        poly = poly.simplify(self.pick(slim, 0.012, 0.022))
        x0, y0, x1, y1 = poly.bounds
        first = len(self.parts[self.target])
        self.plate(poly, vec(0, 0, 0), X, UP, t, layer, back=back[0] if back else None, back_tint=back[1] if back else None, tint=tint, rim=rim,
                   warp=lambda ab, d: hull.at(ab, np.asarray(d) + depth), us=np.arange(np.floor(x0 / du / k) * du * k, x1, du * k), vs=np.arange(np.floor(y0 / dv / k) * dv * k, y1, dv * k),
                   bevel=bevel if self.level == 0 else 0.0, chips=holes if self.level == 0 else 0.0, rough=0.02, back_face=bool(back) and self.level < 1, solid=False, min_area=min_area,
                   hidden=hidden if self.level == 0 else poly.boundary)
        # Rust starts from the edges.
        edge = poly.boundary
        for q in self.parts[self.target][first:]:
            if (q["wear"] < 0.01).all():
                d = shapely.distance(shapely.points(np.abs(q["ab"]) * np.sign(q["ab"])), edge)
                q["wear"] = np.clip(1 - d / 0.13, 0, 1) * rust

    def ribbon(self, pts, nrm, w, layer, tint=0, wear=0.3):
        """Flat strip along a line, facing nrm."""
        pts, nrm = np.asarray(pts, float), np.asarray(nrm, float)
        side = unit(np.cross(unit(np.gradient(pts, axis=0)), nrm)) * w / 2
        n = len(pts)
        i = np.arange(n - 1)
        self.add(np.concatenate([pts - side, pts + side]), np.concatenate([nrm, nrm]), np.zeros((2 * n, 2)), layer,
                 np.concatenate([np.stack([i, i + n, i + n + 1], 1), np.stack([i, i + n + 1, i + 1], 1)]), wear, tint)

    def bead(self, pts, r, layer=RUBBER, tint=C_BLACK, sides=4, step=0.06):
        """Round moulding along a line of points."""
        pts = np.asarray(pts, float)
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        k = max(3, int(run[-1] / (step * self.pick(1, 2.4, 5))) + 1)
        s = np.linspace(0, run[-1], k)
        self.rod(np.stack([np.interp(s, run, pts[:, i]) for i in range(3)], 1), r, layer, tint, sides)

    def cushion(self, c, size, R=np.eye(3), layer=SEAT, tint=C_BROWN, soft=0.35, worn=0.6, sag=0.02, n=5):
        """Padded block, sunken and torn. size = whole width, height, depth."""
        n = self.pick(n, 2, 1)
        h = np.asarray(size, float) / 2
        g = np.linspace(-1, 1, n + 1)
        for ax in range(3):
            for s in (-1, 1):
                u, v = np.meshgrid(g, g, indexing="ij")
                q = np.zeros(u.shape + (3,))
                q[..., ax], q[..., (ax + 1) % 3], q[..., (ax + 2) % 3] = s, u, v
                # From the cube towards the ball, only near the edges.
                e = np.abs(q)
                b = q * np.sqrt(np.maximum(1 - np.roll(e, 1, -1) ** 2 / 2 - np.roll(e, 2, -1) ** 2 / 2 + np.roll(e, 1, -1) ** 2 * np.roll(e, 2, -1) ** 2 / 3, 0))
                p = (q * (1 - soft) + b * soft) * h
                p = p + fbm(p.reshape(-1, 3) * 7.0 + c, 3, 2).reshape(u.shape)[..., None] * 0.014 * (q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-6))
                if ax == 1 and s > 0:
                    p[..., 1] -= sag * np.clip(1 - u ** 2, 0, 1) * np.clip(1 - v ** 2, 0, 1) * 2
                P = p @ R.T + c
                self.skin(P, layer, tint, flip=s < 0, wear=worn)

    def tyre(self, c, axis, r, w, flat, tint=C_BLACK, rim=0.64, ground=0.0):
        """Tyre gone flat: it spreads where it meets the ground. axis points outwards."""
        a = np.linspace(0, TAU, self.pick(19, 11, 8))[:, None]
        q = np.linspace(-0.92, 0.92, self.pick(5, 4, 3))[None, :] * np.pi / 2 * 1.12
        ax = unit(axis)
        e1 = unit(UP - ax * ax[1])
        e2 = np.cross(ax, e1)
        h = r * (1 - rim)
        rr = r * rim + h * np.clip(np.cos(q), 0, 1) ** 0.55
        wide = w / 2 * np.sign(np.sin(q)) * np.abs(np.sin(q)) ** 0.7
        P = np.asarray(c, float) + (np.cos(a)[..., None] * e1 + np.sin(a)[..., None] * e2) * rr[..., None] + ax * wide[..., None]
        low = np.maximum(ground + 0.004 - P[..., 1], 0)
        P = P + ax * (np.sign(np.sin(q)) * np.minimum(low, 0.10) * flat)[..., None]
        P[..., 1] += low
        self.skin(P, RUBBER, tint, close=True, split=False, wear=0.2, flip=False)

    def disc(self, c, axis, r, layer=COAT, tint=MAIN, cap=CAP_A, holes=True):
        """Pressed steel wheel, dished, with its cap."""
        s = self.pick(14, 9, 6)
        prof = [(r * 1.03, 0.035), (r * 0.94, 0.040), (r * 0.86, 0.005), (r * 0.62, 0.030), (r * 0.40, 0.012)]
        self.lathe(c, prof if self.level == 0 else [prof[0], prof[2], prof[4]], layer, tint, s, axis)
        for q in self.parts[self.target][-1:]:
            q["wear"][:] = 0.55
        if self.level < 2:
            with self.piece(cap, 0.0):
                self.lathe(np.asarray(c, float) + unit(axis) * 0.012, [(r * 0.42, 0.0), (r * 0.36, 0.034), (0.001, 0.052)], CHROME, 0, self.pick(12, 7, 5), axis)

    def export(self, folder, name, rays=28):
        self.meta["hinges"].sort(key=lambda q: q["part"])
        Works.finish(self, folder, name + ("", "_m", "_l")[self.level], rays=self.pick(rays, 12, 8), ground=True, cell=0, reach=1.3)


def tilt(roll, pitch, yaw=0.0):
    """Small rotation of a body on its dead springs, degrees."""
    return rot(UP, np.radians(yaw)) @ rot(X, np.radians(pitch)) @ rot(Z, np.radians(roll))


def three(build):
    def run_(out):
        for level in range(3):
            build(out, level)
    return run_


# ---------------------------------------------------------------- shared pieces of coachwork

def mudguard(pts, k, end=None):
    """Volume of a mudguard: a drawing in side view, thick from the body to x = k(z), its edge well rounded.
    end: how far it goes along z for each x, so that it comes back to the body."""
    side = Shape(pts, 6)
    if end is None:
        return lambda p: smax(side(p[:, 2], p[:, 1]), p[:, 0] - np.interp(p[:, 2], *k), 0.24)
    way = np.sign(end[1][-1])
    return lambda p: smax(smax(side(p[:, 2], p[:, 1]), p[:, 0] - np.interp(p[:, 2], *k), 0.24), way * p[:, 2] - way * np.interp(p[:, 0], *end), 0.10)


def flipped(g):
    """The same drawing on the other side of the car."""
    return shapely.transform(g, lambda q: q * [1, -1])


def hole_of(hull, mouth):
    """The mouth, taken past the tip of the skin: nothing is left there."""
    return mouth.union(rect(hull.a1 - 2e-3, -9.0, hull.a1 + 1.0, 9.0)).buffer(0.001)


def bonnet(hull, mouth, lid):
    """Left half of a bonnet: from its lower edge, drawn in side view from back to front, to the ridge."""
    lid = hull.view(lid, "zy", 0.05, False)
    g = Polygon(np.concatenate([lid, [[lid[-1, 0], 0.0], [lid[0, 0], 0.0]]])).buffer(0).difference(hole_of(hull, mouth).buffer(0.03))
    return max(_polys(g), key=lambda q: q.area)


def grille(m, hull, mouth, half, bars, r=0.014, deep=0.10, flat=False):
    """Chromed lip and bars in the mouth, upright or level (flat). Gives the top of the lip."""
    q = np.asarray(mouth.boundary.coords)
    q = q[(np.abs(q[:, 1]) < np.pi * hull.R - 1e-3) & (q[:, 0] < hull.a1 - 1e-3)]
    q = q[np.argsort(q[:, 1])]
    lip = hull.at(q, -0.002)[0]
    lip = lip[np.concatenate([[True], np.linalg.norm(np.diff(lip, axis=0), axis=1) > 0.004])]
    with m.piece(moss=0.0):
        m.bead(np.concatenate([lip, lip[:1]]), m.pick(r, r * 1.15, r * 1.5), CHROME, 0, m.pick(5, 3, 3), 0.055)
        lo, hi = lip[:, 1].min(), lip[:, 1].max()
        for y in np.linspace(lo, hi, m.pick(bars, 5, 3) + 2)[1:-1] if flat else ():
            near = np.abs(lip[np.abs(lip[:, 1] - y).argsort()[:6], 0]).max()
            xs = np.linspace(-near, near, m.pick(7, 5, 3))
            p, _ = hull.ray(np.stack([xs, 0 * xs + y, 0 * xs], 1), np.broadcast_to(Z, (len(xs), 3)), 5.0)
            m.rod(p - Z * 0.010, m.pick(r * 0.5, r * 0.7, r * 1.2), CHROME, 0, m.pick(4, 3, 3))
        for x in np.linspace(-half, half, m.pick(bars, 5, 3)) if not flat else ():
            near = lip[np.abs(lip[:, 0] - x).argsort()[:14]]
            y1, y0 = near[:, 1].max(), near[:, 1].min()
            ys = np.linspace(y0, y1, m.pick(6, 4, 3))
            p, _ = hull.ray(np.stack([0 * ys + x, ys, 0 * ys], 1), np.broadcast_to(Z, (len(ys), 3)), 5.0)
            m.rod(p - Z * 0.012, m.pick(r * 0.46, r * 0.7, r * 1.3), CHROME, 0, 3)
        back = lip - Z * deep
        i = np.arange(len(back))
        m.add(np.concatenate([back, [back.mean(0)]]), Z, np.zeros((len(back) + 1, 2)), BARE, np.stack([i, np.roll(i, -1), 0 * i + len(back)], 1), 0.8, C_BLACK)
    return lip[lip[:, 1].argmax()]


def vents(m, hull, z0, dz, n, y0, y1, w=0.034):
    """Louvres on both sides of the bonnet."""
    with m.twice({HOOD_L: HOOD_R}), m.piece(HOOD_L, 0.0):
        for k in range(n):
            z = z0 + k * dz
            p, u, v, n_ = hull.at(hull.view([(z, y0), (z + dz * 0.3, y1)], "zy", 1, False), -0.007)
            m.ribbon(p, unit(n_ + u * 0.55), w, COAT, MAIN, 0.7)


def wiper(m, hull, x, y, a, long=0.24):
    p, u, v, n = hull.at(hull.view([(x, y)], "xy", 1, False), -0.012)
    d = unit(X * np.cos(a) + UP * np.sin(a) * 0.8 - n[0] * (np.cos(a) * n[0][0] + np.sin(a) * 0.8 * n[0][1]))
    m.rod([p[0], p[0] + d * long], 0.004, BARE, C_BLACK, 3)


def wing(m, core, F, o, arch, sill, s0=0.0, R=0.34, tint=SECOND, moss=0.35, name="", inner=0.012, cut=None, reach=1.6):
    """Mudguard on the left side: the skin of F round the wheel, open over it, stopped by the body."""
    h = Hull(F, o, X, UP, s0, s0 + 0.12, R, reach)
    keep = h.region(lambda p: np.minimum(p[:, 1] - sill, core.F(p) + inner), m.pick(0.035, 0.06, 0.10))
    z, y, r = arch
    a = np.linspace(0, TAU, m.pick(40, 20, 12), endpoint=False)
    hole = h.end(np.stack([z + np.cos(a) * r, y + np.sin(a) * r], 1), "zy")
    e = np.pi * h.R
    keep = keep.difference(hole).difference(rect(h.a0 - 1, -e - 1, s0 - 0.35, e + 1))
    if cut is not None:
        keep = keep.difference(cut(h))
    keep = max(_polys(keep.buffer(-0.004).buffer(0.004)), key=lambda g: g.area)
    with m.piece(moss=moss):
        m.panel_of(h, keep.simplify(0.004), COAT, tint, t=0.028, du=0.075, dv=0.095, rust=0.75, holes=0.5)
    if m.level == 0:                                   # the piping of the joint
        line = [np.asarray(g.coords) for g in shapely.get_parts(shapely.line_merge(keep.boundary))]
        for q in line:
            p = h.at(q)[0]
            on = (np.abs(core.F(p) + inner) < 0.010) & (p[:, 1] > sill + 0.02)
            if on.sum() > 6:
                k = np.nonzero(on)[0]
                runs = np.split(k, np.nonzero(np.diff(k) > 1)[0] + 1)
                for u in runs:
                    if len(u) > 5:
                        m.bead(p[u] + core.normal(p[u]) * (inner + 0.002), 0.0065, step=0.08)
    return h, keep


def lamp(m, p, r, part, d=Z, deep=0.16, tint=SECOND):
    """Round eye on its shell, looking along d."""
    s = m.pick(14, 9, 6)
    with m.piece(part, 0.1):
        m.lathe(p, [(0.004, -deep), (r * 0.45, -deep * 0.86), (r * 0.80, -deep * 0.55), (r * 0.97, -deep * 0.18), (r, 0.0)][:: m.pick(1, 2, 2)], COAT, tint, s, d)
        m.lathe(p, [(r * 1.0, -0.012), (r * 1.10, 0.004), (r * 1.03, 0.020), (r * 0.93, 0.016)][:: m.pick(1, 1, 3)], CHROME, 0, s, d)
        m.lathe(p, [(r * 0.94, 0.012), (r * 0.62, 0.030), (0.001, 0.042)], LAMP, 0, s, d)


def bumper(m, part, z, y, half, bow, h=0.085, d=0.035, horns=0.34, back=False):
    """Chromed blade, bowed, with two horns."""
    s = -1.0 if back else 1.0
    u = np.linspace(-1, 1, m.pick(13, 7, 3))
    v = np.linspace(-1, 1, m.pick(4, 2, 2))
    P = np.zeros((len(u), len(v), 3))
    P[..., 0] = (u * half)[:, None]
    P[..., 1] = y + v[None] * h / 2
    P[..., 2] = z - s * (bow * np.abs(u) ** 2.6)[:, None] - s * (d * np.abs(v) ** 2)[None]
    with m.piece(part, 0.15):
        m.skin(P, CHROME, 0, flip=not back, wear=0.45)
        if m.level < 2:
            for x in (-horns, horns):
                m.lathe(vec(x, y - 0.09, z + s * 0.010), [(0.012, 0.0), (0.030, 0.02), (0.033, 0.10), (0.026, 0.165), (0.004, 0.185)][:: m.pick(1, 2, 2)], CHROME, 0, m.pick(8, 5, 4))
                m.bar(vec(x * 0.9, y, z - s * 0.02), vec(x * 0.9, y + 0.02, z - s * 0.30), 0.03, 0.045, BARE, 0, wear=0.6, caps=False)


def steering(m, c, axis, r=0.185):
    """Thin wheel, three spokes, its column."""
    ax = unit(axis)
    e1 = unit(np.cross(X, ax))
    e2 = np.cross(ax, e1)
    a = np.linspace(0, TAU, m.pick(21, 11, 7))[:, None]
    m.rod(c + (np.cos(a) * e1 + np.sin(a) * e2) * r, 0.013, ENAMEL, C_CREAM, m.pick(5, 3, 3))
    if m.level == 0:
        for k in range(3):
            t = TAU * (k / 3 + 0.25)
            m.rod([c - ax * 0.03, c + (np.cos(t) * e1 + np.sin(t) * e2) * r], 0.007, CHROME, 0, 3)
        m.rod([c - ax * 0.02, c - ax * 0.60], 0.018, BARE, C_BLACK, 5)


def armchair(m, c, w=0.50, tint=C_BROWN, yaw=0.0, back=0.52, lean=16.0, deep=0.50):
    """Front seat: two worn cushions on bent tubes."""
    Q = rot(UP, np.radians(yaw))
    B = Q @ rot(X, np.radians(-lean))
    with m.piece(moss=0.95):
        m.cushion(c + UP * 0.20, (w, 0.14, deep), Q, tint=tint, sag=0.03, n=4)
        m.cushion(c + Q @ vec(0, 0.24, -deep * 0.5) + B @ vec(0, back * 0.5, 0), (w * 0.96, back, 0.12), B, tint=tint, sag=0.0, n=3)
    if m.level == 0:
        for s in (-1, 1):
            x = s * (w / 2 - 0.02)
            m.rod(bend([c + Q @ vec(x, 0.0, 0.18), c + Q @ vec(x, 0.13, 0.22), c + Q @ vec(x, 0.13, -deep * 0.45), c + Q @ vec(x, 0.0, -deep * 0.5)], 0.06, 3), 0.012, BARE, C_BLACK, 4)
    m.seed("moss", c + UP * 0.28, UP, 0.5)


def plate_of(m, c, n, w=0.36, h=0.10, text="", tint=C_BLACK, ink=C_CREAM):
    """Number plate with its invented mark."""
    U = unit(np.cross(UP, n))
    V = np.cross(n, U)
    m.plate(soft(-w / 2, -h / 2, w / 2, h / 2, 0.012), c, U, V, 0.006, ENAMEL, tint=tint, bevel=0.0, chips=0.0, solid=False, min_area=0.0)
    if text and m.level == 0:
        words(m, text, c + n * 0.003, U, V, h * 0.62, ink)


def words(m, text, O, U, V, h, tint, layer=ENAMEL, gap=0.16):
    glyphs, width = compose(text, gap, 0.5)
    for g, _ in glyphs:
        g = shapely.transform(g.simplify(0.045), lambda c: (c + [-width / 2, -0.5]) * h)
        m.plate(g, O, U, V, 0.002, layer, tint=tint, bevel=0.0, chips=0.0, back_face=False, solid=False, min_area=0.0, hidden=g.boundary)
    return width * h


def words_on(m, hull, text, start, direction, h, tint, plane="zy", gap=0.16, layer=COAT, lift=0.004, slim=0.03):
    """Painted letters that follow the coachwork. start: middle of the line in that view, direction: +1 or -1 along it."""
    glyphs, width = compose(text, gap, 0.5)
    for g, _ in glyphs:
        g = shapely.transform(g.simplify(0.05), lambda c: (c + [-width / 2, -0.5]) * h)
        for q in _polys(g):
            rings = [hull.view(np.asarray(r.coords)[:-1] * [direction, 1] + start, plane, 0.09) for r in (q.exterior, *q.interiors)]
            q = shapely.make_valid(Polygon(rings[0], rings[1:])).buffer(0)
            m.plate(q, vec(0, 0, 0), X, UP, 0.002, layer, tint=tint, warp=lambda ab, d: hull.at(ab, np.asarray(d) - lift),
                    bevel=0.0, chips=0.0, back_face=False, solid=False, min_area=0.0, hidden=q.boundary)
    return width * h


def shards(m, hull, hole, share=0.35, seed=1, depth=0.008, big=1.0):
    """What is left of a pane in its frame: a few triangles along the rubber."""
    rng = np.random.default_rng(seed)
    if m.level > 0:
        return
    out = []
    for g in _polys(hole):
        ring_ = g.exterior.simplify(0.008)
        c = np.array(g.centroid.coords[0])
        s = 0.0
        while s < ring_.length - 0.03:
            w = min(rng.uniform(0.07, 0.42) * big, ring_.length - s)
            if rng.random() < share:
                arc_ = np.array(substring(ring_, s, s + w).coords)
                k = rng.uniform(0.10, 0.55) * min(1.0, 0.45 + w)
                tip = arc_[rng.integers(len(arc_))] * (1 - k) + c * k + rng.uniform(-0.05, 0.05, 2) * big
                out.append(Polygon([*arc_, tip]))
            s += w
    if out:
        pane = shapely.union_all([shapely.make_valid(g).buffer(0) for g in out])
        with m.on("glass"):
            for g in _polys(pane):
                m.plate(g, vec(0, 0, 0), X, UP, 0.003, 0, warp=lambda ab, d: hull.at(ab, np.asarray(d) + depth), bevel=0.0, chips=0.0, back_face=False, solid=False, min_area=0.0, us=np.arange(-5, 5, 0.20), hidden=g.boundary)


def frame_of(m, hull, hole, r=0.008, layer=RUBBER, tint=C_BLACK, depth=0.004, step=0.10):
    """Rubber or chrome round an opening."""
    if m.level > 1:
        return
    for g in _polys(hole):
        q = np.asarray(g.exterior.simplify(m.pick(step * 0.07, 0.02, 0.03)).segmentize(step * 3).coords)
        m.rod(hull.at(q, depth)[0], r, layer, tint, 3)


# ---------------------------------------------------------------- the small saloon

def berline(out, level):
    m = Wreck(501, level)
    AX_F, AX_B, TRACK, RR = 1.16, -1.20, 0.655, 0.305
    HUB = 0.245                                        # the tyres are flat: the rims nearly touch the road

    # -- volumes, before the springs gave way
    cab_side = Shape([(0.70, 0.93), (0.54, 1.02), (0.30, 1.36), (0.13, 1.455), (-0.25, 1.50), (-0.68, 1.455), (-1.08, 1.27), (-1.42, 0.99), (-1.70, 0.70), (-1.84, 0.46), (-1.78, 0.30), (-1.2, 0.26), (0.5, 0.26), (0.74, 0.30)], 7)
    cab_front = Shape([(0.0, 0.26), (0.56, 0.27), (0.645, 0.42), (0.675, 0.70), (0.665, 0.92), (0.62, 1.12), (0.55, 1.32), (0.44, 1.46), (0.25, 1.545), (0.0, 1.57)], 5, True)
    cab_plan = Shape([(0.0, 0.80), (0.42, 0.79), (0.585, 0.62), (0.655, 0.25), (0.675, -0.25), (0.645, -0.85), (0.545, -1.35), (0.37, -1.74), (0.17, -1.90), (0.0, -1.92)], 5, True)
    nose_side = Shape([(0.40, 0.985), (0.80, 0.985), (1.15, 0.945), (1.42, 0.875), (1.60, 0.775), (1.705, 0.62), (1.725, 0.45), (1.68, 0.32), (0.40, 0.30)], 7)
    nose_front = Shape([(0.0, 0.28), (0.30, 0.30), (0.405, 0.44), (0.430, 0.62), (0.395, 0.78), (0.30, 0.905), (0.16, 0.975), (0.0, 1.005)], 5, True)
    nose_plan = Shape([(0.0, 1.76), (0.13, 1.72), (0.235, 1.58), (0.315, 1.35), (0.395, 1.00), (0.50, 0.66), (0.54, 0.30), (0.0, 0.30)], 5, True)

    def F(p):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        cab = smax(smax(cab_side(z, y), cab_front(x, y), 0.13), cab_plan(x, z), 0.13)
        nose = smax(smax(nose_side(z, y), nose_front(x, y), 0.07), nose_plan(x, z), 0.09)
        return smin(cab, nose, 0.09)
    core = Hull(F, (0, 0.66, 0), Z, UP, -1.42, 1.34, 0.55)

    front = mudguard([(1.665, 0.36), (1.675, 0.52), (1.60, 0.70), (1.42, 0.835), (1.17, 0.875), (0.93, 0.81), (0.74, 0.64), (0.58, 0.45), (0.42, 0.355), (0.36, 0.25), (1.0, 0.16), (1.6, 0.22)],
                    ([0.3, 0.6, 1.0, 1.4, 1.7], [0.745, 0.770, 0.800, 0.785, 0.70]), ([0.0, 0.16, 0.28, 0.42, 0.6], [1.30, 1.46, 1.60, 1.68, 1.70]))
    rear = mudguard([(-0.66, 0.30), (-0.70, 0.52), (-0.82, 0.71), (-1.02, 0.835), (-1.25, 0.865), (-1.50, 0.79), (-1.72, 0.62), (-1.88, 0.42), (-1.90, 0.30), (-1.2, 0.16)],
                   ([-1.9, -1.6, -1.2, -0.6], [0.60, 0.735, 0.790, 0.765]), ([0.0, 0.15, 0.27, 0.42, 0.6], [-1.40, -1.55, -1.72, -1.86, -1.90]))

    SILL = 0.335
    body = core.region(lambda p: p[:, 1] - SILL, m.pick(0.035, 0.06, 0.10))

    # -- drawings
    door = core.poly([(0.505, 0.375), (0.535, 0.62), (0.53, 0.95), (0.44, 1.115), (0.29, 1.325), (0.10, 1.395), (-0.17, 1.41), (-0.31, 1.385), (-0.345, 1.0), (-0.345, 0.375)], "zy", 0.045)
    pane = core.poly([(0.375, 0.995), (0.235, 1.225), (0.09, 1.315), (-0.16, 1.33), (-0.255, 1.30), (-0.270, 0.985)], "zy", 0.045)
    quarter = core.poly([(-0.435, 0.985), (-0.435, 1.315), (-0.66, 1.285), (-0.875, 1.165), (-0.985, 1.005), (-0.97, 0.985)], "zy", 0.05)
    screen = core.poly([(0.016, 1.045), (0.455, 1.035), (0.470, 1.10), (0.415, 1.315), (0.33, 1.365), (0.016, 1.385)], "xy", 0.028)
    oval = core.poly([(-0.27, 1.10), (0.27, 1.10), (0.30, 1.20), (0.24, 1.315), (-0.24, 1.315), (-0.30, 1.20)], "XY", 0.075)

    mouth = core.end([(0.0, 0.905), (0.085, 0.86), (0.150, 0.72), (0.155, 0.56), (0.105, 0.43), (0.0, 0.395), (-0.105, 0.43), (-0.155, 0.56), (-0.150, 0.72), (-0.085, 0.86)], "xy", 0.03)
    mirror = flipped
    hood = bonnet(core, mouth, [(0.70, 0.80), (1.10, 0.775), (1.45, 0.71), (1.60, 0.66)])
    gap = 0.0045
    windows = shapely.union_all([pane, mirror(pane), quarter, mirror(quarter), screen, mirror(screen), oval])
    doors = shapely.union_all([door, mirror(door)])
    hoods = shapely.union_all([hood, mirror(hood)])
    shell = body.difference(hole_of(core, mouth)).difference(windows).difference(doors.buffer(gap, join_style=2)).difference(hoods.buffer(gap, join_style=2))
    # The wheels need room inside.
    for z, y, r in ((AX_F, 0.33, 0.36), (AX_B, 0.33, 0.36)):
        a = np.linspace(0, TAU, 24, endpoint=False)
        well = core.poly(np.stack([z + np.cos(a) * r, np.maximum(y + np.sin(a) * r, SILL + 0.005)], 1), "zy")
        shell = shell.difference(well).difference(mirror(well))
    if m.level == 2:
        shell = shell.union(doors.buffer(0.02)).union(hoods.buffer(0.02)).buffer(0.01).buffer(-0.01).difference(windows).difference(hole_of(core, mouth))

    HINGE = [vec(0.672, 0.6, -0.350)]
    with m.pose(tilt(2.2, -1.3), vec(0.0, -0.095, 0.0)):
        for g in _polys(shell):
            if g.area > 0.004:
                with m.piece(moss=0.45):
                    m.panel_of(core, g, COAT, MAIN, du=0.17, dv=0.135, rust=0.6, bevel=0.0, slim=0.005, hidden=g.boundary.difference(doors.union(hoods).buffer(0.03)))
        if m.level < 2:
            with m.twice({DOOR_L: DOOR_R, HOOD_L: HOOD_R}):
                with m.piece(DOOR_L, 0.12):
                    m.panel_of(core, door.difference(pane), COAT, MAIN, t=0.042, back=(TRIM, C_STRAW), du=0.12, dv=0.11, rust=0.85, holes=0.35)
                    if m.level == 0:
                        p, u, v, n = core.at(core.view([(-0.245, 0.905), (-0.12, 0.905)], "zy", 1, False), -0.022)
                        m.rod([p[0] - n[0] * 0.022, p[0], p[-1], p[-1] - n[0] * 0.01], 0.0085, CHROME, 0, 5)
                        p, u, v, n = core.at(core.view([(0.10, 0.80)], "zy", 1, False), 0.052)
                        m.rod([p[0], p[0] - n[0] * 0.02, p[0] - n[0] * 0.022 + UP * 0.075], 0.006, CHROME, 0, 4)      # window crank
                        shards(m, core, pane, 0.30, 4, 0.02)
                with m.piece(HOOD_L, 0.5):
                    m.panel_of(core, hood, COAT, MAIN, t=0.016, du=0.10, dv=0.09, rust=0.6)
        # openings
        for i, h_ in enumerate((screen, mirror(screen), oval, quarter, mirror(quarter))):
            frame_of(m, core, h_, 0.0085)
            shards(m, core, h_, (0.55, 0.2, 0.85, 0.35, 0.6)[i], 10 + i)
        # the nose
        top_ = grille(m, core, mouth, 0.13, 9)
        if m.level == 0:
            # vents of the bonnet, a badge, the wipers
            vents(m, core, 0.80, 0.072, 7, 0.835, 0.905)
            m.lathe(top_ + UP * 0.010, [(0.018, -0.02), (0.022, 0.0), (0.012, 0.012), (0.010, 0.035), (0.020, 0.050), (0.0, 0.060)], CHROME, 0, 8)
            wiper(m, core, 0.20, 1.03, 0.5)
            wiper(m, core, -0.17, 1.03, 1.9)
        # mudguards, their boards, the eyes
        with m.twice({LAMP_L: LAMP_R}):
            wing(m, core, front, (0.42, 0.40, AX_F), (AX_F, 0.335, 0.350), 0.345)
            wing(m, core, rear, (0.42, 0.40, AX_B), (AX_B, 0.335, 0.345), 0.345)
            lamp(m, vec(0.445, 0.795, 1.545), 0.098, LAMP_L, unit(vec(0.10, 0.02, 1)), 0.20)
            u = np.linspace(-0.80, 0.70, m.pick(9, 4, 2))
            v = np.array([[0.56, 0.352], [0.70, 0.352], [0.755, 0.346], [0.768, 0.325], [0.755, 0.300], [0.56, 0.292]])[m.pick(slice(None), slice(None, None, 1), [0, 2, 4])]
            P = np.stack([np.broadcast_to(v[None, :, 0], (len(u), len(v))), np.broadcast_to(v[None, :, 1], (len(u), len(v))), np.broadcast_to(u[:, None], (len(u), len(v)))], -1)
            with m.piece(moss=0.7):
                m.skin(P, COAT, SECOND, wear=0.6)
            if m.level == 0:
                for x in (0.60, 0.635, 0.67, 0.705):
                    m.bar(vec(x, 0.356, -0.70), vec(x, 0.356, 0.58), 0.016, 0.010, RUBBER, C_BLACK, caps=False)
                m.lathe(vec(0.60, 0.665, -1.70), [(0.030, 0.012), (0.034, 0.0), (0.026, -0.03), (0.0, -0.042)], LAMP, C_RED, 8, -Z)
        bumper(m, BUMP_F, 1.815, 0.44, 0.74, 0.16)
        bumper(m, BUMP_B, -1.965, 0.44, 0.70, 0.15, back=True)
        plate_of(m, vec(0.0, 0.415, -1.985), unit(vec(0, 0.10, -1)), text="214 F 8")
        # The spare wheel rides on the tail, strapped.
        p, _, _, n = core.at(core.view([(0.0, 0.79)], "XY", 1, False), -0.075)
        with m.piece(BOOT, 0.6):
            m.tyre(p[0], n[0], RR * 0.98, 0.125, 0.0, ground=-9.0)
            m.disc(p[0] + n[0] * 0.018, n[0], RR * 0.66, COAT, SECOND, BOOT)
        m.seed("moss", p[0] + n[0] * 0.03 + UP * 0.20, n[0], 0.5)
        m.hinge(BOOT, p[0], n[0], 0.0, 3.0, 1.0, 0.30)

        # inside
        if m.level < 2:
            floor = Polygon([(-0.57, -1.05), (0.57, -1.05), (0.60, 0.40), (0.52, 0.64), (-0.52, 0.64), (-0.60, 0.40)])
            with m.piece(moss=0.9):

                g = shapely.transform(floor, lambda q: q * [1, -1])
                m.plate(g, vec(0, SILL + 0.012, 0), X, -Z, 0.010, BARE, back=BARE, tint=C_BLACK, bevel=0.0, chips=0.0, solid=False, vs=np.arange(-1, 1.2, 0.35), us=(-0.3, 0.0, 0.3))
            wall = Polygon([(-0.50, 0.34), (0.50, 0.34), (0.55, 0.62), (0.48, 0.90), (0.30, 0.965), (-0.30, 0.965), (-0.48, 0.90), (-0.55, 0.62)])
            m.plate(wall, vec(0, 0, 0.665), X, UP, 0.012, BARE, back=BARE, tint=C_BLACK, bevel=0.0, chips=0.0, solid=False)
            shelf = Polygon([(-0.46, 0.35), (0.46, 0.35), (0.50, 0.80), (-0.50, 0.80)])
            m.plate(shelf, vec(0, 0, -1.10), X, UP, 0.012, TRIM, back=BARE, tint=C_STRAW, bevel=0.0, chips=0.0, solid=False)
            m.plate(Polygon([(-0.50, 1.10), (0.50, 1.10), (0.36, 1.50), (-0.36, 1.50)]), vec(0, 0.80, 0), X, -Z, 0.010, TRIM, back=BARE, tint=C_STRAW, bevel=0.0, chips=0.0, solid=False)
            armchair(m, vec(0.29, 0.345, -0.03), tint=C_BROWN, yaw=-3)
            armchair(m, vec(-0.29, 0.345, -0.07), tint=C_BROWN, yaw=6, lean=30)
            with m.piece(moss=1.0):
                m.cushion(vec(0, 0.50, -0.80), (1.02, 0.17, 0.46), tint=C_BROWN, sag=0.03, n=4)
                m.cushion(vec(0, 0.80, -1.02), (1.00, 0.46, 0.13), rot(X, np.radians(-14)), tint=C_BROWN, sag=0.0, n=4)
            m.seed("fern", vec(-0.2, 0.60, -0.78), UP, 0.8)
            m.seed("moss", vec(0.25, 0.60, -0.78), UP, 0.7)
            # dashboard
            dash = np.array([[0.0, 0.70], [0.055, 0.72], [0.065, 0.80], [0.055, 0.905], [-0.02, 0.945]])
            u = np.linspace(-0.50, 0.50, m.pick(7, 3, 2))
            P = np.stack([np.broadcast_to(u[:, None], (len(u), 5)), np.broadcast_to(dash[None, :, 1], (len(u), 5)), 0.62 - dash[None, :, 0] - 0.05 * (1 - (u / 0.5) ** 2)[:, None] * 0.4], -1)
            m.skin(P, COAT, MAIN, wear=0.4, flip=True)
            if m.level == 0:
                for x, r in ((0.29, 0.055), (0.155, 0.040), (0.42, 0.034)):
                    m.lathe(vec(x, 0.82, 0.550), [(r, 0.0), (r * 1.1, 0.010), (r * 0.98, 0.016)], CHROME, 0, 10, -Z)
                    m.lathe(vec(x, 0.82, 0.550), [(r, 0.006), (0.0, 0.007)], ENAMEL, C_CREAM, 10, -Z)
                m.rod(bend([vec(0.02, 0.35, 0.30), vec(0.02, 0.45, 0.30), vec(0.05, 0.63, 0.16)], 0.05, 3), 0.010, CHROME, 0, 4)
                m.lathe(vec(0.05, 0.625, 0.162), [(0.012, 0.0), (0.024, 0.018), (0.018, 0.036), (0.0, 0.044)], ENAMEL, C_CREAM, 7)
            steering(m, vec(0.29, 0.90, 0.33), unit(vec(0, 0.62, -0.78)))
        # engine, seen when the bonnet is gone or open
        if m.level == 0:
            with m.piece(moss=0.8):
                m.box(vec(0, 0.58, 1.05), (0.24, 0.30, 0.50), BARE, C_BLACK, wear=0.8)
                m.box(vec(0, 0.76, 1.05), (0.18, 0.07, 0.44), BARE, C_GREY, wear=0.8)
                m.lathe(vec(0.03, 0.79, 1.12), [(0.075, 0.0), (0.095, 0.02), (0.095, 0.08), (0.06, 0.10), (0.0, 0.10)], BARE, C_BLACK, 10)
            m.rod(bend([vec(0.12, 0.70, 0.9), vec(0.22, 0.66, 0.95), vec(0.24, 0.45, 0.8)], 0.06, 3), 0.022, BARE, 0, 5)
            m.seed("grass", vec(-0.22, 0.62, 1.05), UP, 0.9)
            m.seed("fern", vec(0.24, 0.62, 0.95), UP, 0.7)
        # where things may grow
        for q in ((0.0, 1.12), (0.16, 1.32), (-0.2, 0.86)):
            p, _, _, n = core.at(core.view([q], "xz", 1, False))
            m.seed("moss", p[0], n[0], 0.7)
        for q in ((0.1, -0.2), (-0.25, -0.5), (0.0, -0.9)):
            p, _, _, n = core.at(core.view([q], "xz", 1, False))
            m.seed("moss", p[0], n[0], 1.0)
        m.hinge(DOOR_L, HINGE[0], UP, 0.40, 1.20, 1.0)
        m.hinge(DOOR_R, HINGE[0] * [-1, 1, 1], UP, -0.95, -0.10, 0.35, 0.10)
        m.hinge(HOOD_L, vec(0, 0.985, 0.70), unit(vec(0, -0.10, 1)), 0.75, 1.25, 0.22, 0.14)
        m.hinge(HOOD_R, vec(0, 0.985, 0.70), unit(vec(0, -0.10, 1)), -1.25, -0.75, 0.14, 0.14)
        m.hinge(BUMP_F, vec(0.66, 0.44, 1.72), Z, 0.02, 0.17, 0.45, 0.10)
        m.hinge(BUMP_B, vec(-0.62, 0.44, -1.86), Z, 0.03, 0.20, 0.35, 0.20)
        m.hinge(LAMP_L, vec(0.44, 0.72, 1.40), X, 0.25, 0.75, 0.20, 0.08)
        m.hinge(LAMP_R, vec(-0.44, 0.72, 1.40), X, 0.25, 0.75, 0.20, 0.18)
    # chassis and wheels stand on the road
    if m.level < 2:
        for s in (-1, 1):
            m.bar(vec(s * 0.36, 0.215, -1.70), vec(s * 0.36, 0.215, 1.60), 0.05, 0.09, BARE, C_BLACK, wear=0.7)
        for z in (AX_F, AX_B):
            m.rod([vec(-TRACK, HUB, z), vec(TRACK, HUB, z)], 0.032, BARE, C_BLACK, 5)
    for i, (x, z, a) in enumerate(((1, AX_F, 13.0), (-1, AX_F, 13.0), (1, AX_B, 0.0), (-1, AX_B, 0.0))):
        ax = rot(UP, np.radians(a)) @ vec(x, 0, 0)
        c = vec(x * TRACK, HUB, z)
        m.tyre(c, ax, RR, 0.135, 0.8)
        m.disc(c + ax * 0.030, ax, RR * 0.66, COAT, C_CREAM if m.level < 3 else MAIN, CAP_A if i % 3 else CAP_B)
    m.hinge(CAP_A, vec(0, 0, 0), UP, 0, 0, 0.0, 0.25)
    m.hinge(CAP_B, vec(0, 0, 0), UP, 0, 0, 0.0, 0.55)
    for i in range(10):
        a = TAU * i / 10
        m.seed("grass", vec(np.cos(a) * 0.95, 0.0, np.sin(a) * 2.05), UP, 1.0)
    m.meta["boxes"] += [[vec(0, 0.48, 0), vec(1.50, 0.80, 3.70)], [vec(0, 1.10, -0.30), vec(1.16, 0.56, 1.50)]]
    m.meta["size"] = vec(1.62, 1.42, 3.95)
    m.export(out, "epave_berline")


# ---------------------------------------------------------------- luggage

def suitcase(m, c, size, R=np.eye(3), tint=C_BROWN, straps=2):
    """Boiled cardboard or leather, its corners and its handle. size: long, thick (up), deep; the handle is on +z."""
    w, h, d = size
    with m.pose(R, np.asarray(c, float)), m.piece(moss=0.6):
        m.box(vec(0, h / 2, 0), (w, h, d), SEAT, tint, wear=0.4)
        if m.level == 0:
            m.box(vec(0, h * 0.52, 0), (w + 0.006, 0.010, d + 0.006), BARE, C_BLACK, wear=0.5)
            for k in range(straps):
                x = (k - (straps - 1) / 2) * w * 0.52
                m.box(vec(x, h / 2, 0), (0.030, h + 0.010, d + 0.010), SEAT, C_BLACK if tint == C_BROWN else C_BROWN, wear=0.4)
            m.rod(bend([vec(-0.06, h * 0.52, d / 2), vec(-0.05, h * 0.52, d / 2 + 0.035), vec(0.05, h * 0.52, d / 2 + 0.035), vec(0.06, h * 0.52, d / 2)], 0.02, 2), 0.008, SEAT, C_BLACK, 3)


def trunk(m, c, size, R=np.eye(3), hoops=3):
    """Travelling trunk of planks with a rounded lid."""
    w, h, d = size
    a = np.linspace(0, np.pi, m.pick(6, 4, 3))
    lid = np.stack([0 * a, h + np.sin(a) * d * 0.22, np.cos(a) * d / 2], 1)
    with m.pose(R, np.asarray(c, float)), m.piece(moss=0.7):
        with m.on("wood"):
            m.box(vec(0, h / 2, 0), (w, h, d), PLANK, RAW, wear=0.4)
            P = np.stack([lid + X * x for x in (-w / 2, w / 2)])
            m.skin(P, PLANK, RAW, uv=np.stack(np.meshgrid(np.array([0, w]), a / np.pi * d * 1.2, indexing="ij"), -1))
            for s in (-1, 1):
                q = lid + X * s * w / 2
                i = np.arange(1, len(a) - 1)
                t = np.stack([0 * i, i, i + 1], 1)
                m.add(q, X * s, q[:, [2, 1]], PLANK, t if s < 0 else t[:, ::-1], 0.3, RAW)
        if m.level == 0:
            for k in range(hoops):
                x = (k / (hoops - 1) - 0.5) * w * 0.90
                q = np.concatenate([[vec(0, 0.0, d / 2)], lid, [vec(0, 0.0, -d / 2)]]) + X * x
                n = np.concatenate([[Z], np.stack([0 * a, np.sin(a), np.cos(a)], 1), [-Z]])
                m.ribbon(q + n * 0.005, n, 0.035, BARE, C_BLACK, 0.7)
            m.box(vec(0, h * 0.86, d / 2 + 0.008), (0.07, 0.10, 0.016), CHROME, 0, wear=0.6)


def bedding(m, c, r, w, R=np.eye(3), layer=CANVAS, tint=INDIGO):
    """Rolled mattress tied with string. It lies along x."""
    s = m.pick(11, 7, 5)
    a = np.linspace(0, TAU, s + 1)
    x = np.linspace(-w / 2, w / 2, m.pick(5, 3, 2))
    fat = r * (1 - 0.10 * np.exp(-((np.abs(x) - w * 0.25) / 0.05) ** 2))
    with m.pose(R, np.asarray(c, float)):
        with m.on("cloth"):
            P = np.stack([np.broadcast_to(x[:, None], (len(x), s + 1)), r * 0.93 + np.cos(a)[None] * fat[:, None], np.sin(a)[None] * fat[:, None]], -1)
            uv = np.stack([np.broadcast_to(x[:, None], (len(x), s + 1)), np.broadcast_to(a[None] * r, (len(x), s + 1))], -1)
            m.skin(P, layer, tint, uv=uv, flip=True)
            for k in (0, -1):
                q = P[k]
                o = q[:-1].mean(0) + X * (0.03 if k == 0 else -0.03)
                i = np.arange(s)
                t = np.stack([i, i + 1, 0 * i + s + 1], 1)
                p = np.concatenate([q, [o]])
                m.add(p, X * (-1 if k == 0 else 1), p[:, [2, 1]], layer, t[:, ::-1] if k == 0 else t, 0.4, LINEN)
        if m.level == 0:
            for e in (-0.25, 0.25):
                b = np.linspace(0, TAU, 9)
                m.rod(np.stack([0 * b + e * w, r * 0.93 + np.cos(b) * r * 0.92, np.sin(b) * r * 0.92], 1), 0.007, TRIM, C_STRAW, 3)


def chair(m, c, R=np.eye(3), tint=RAW):
    """Kitchen chair, straw seat."""
    with m.pose(R, np.asarray(c, float)), m.piece(moss=0.4):
        n = m.level
        with m.on("wood"):
            for x in (-0.19, 0.19):
                m.bar(vec(x, 0, 0.18), vec(x, 0.44, 0.18), 0.032, 0.032, TIMBER, tint, caps=False)
                m.bar(vec(x, 0, -0.18), vec(x * 0.95, 0.90, -0.25), 0.032, 0.032, TIMBER, tint, caps=False)
                if n == 0:
                    m.bar(vec(x, 0.20, 0.18), vec(x, 0.20, -0.18), 0.020, 0.020, TIMBER, tint, caps=False)
            for y in ((0.62, 0.74, 0.86) if n == 0 else (0.80,)):
                z = -0.18 - 0.07 * y / 0.90
                m.bar(vec(-0.19, y, z), vec(0.19, y, z), 0.018, 0.055 if n == 0 else 0.14, TIMBER, tint, caps=False)
        m.box(vec(0, 0.45, 0), (0.42, 0.045, 0.40), TRIM, C_STRAW, wear=0.5)


def birdcage(m, c, h=0.42, r=0.15):
    """Its door is open: the bird has gone too."""
    if m.level > 0:
        return
    for k in range(9):
        a = TAU * k / 9
        t = np.linspace(0, 1, 4)
        rad = r * np.array([1.0, 1.0, 0.80, 0.0])
        y = h * np.array([0.0, 0.55, 0.85, 1.0])
        m.rod(np.stack([c[0] + np.cos(a) * rad, c[1] + y, c[2] + np.sin(a) * rad], 1), 0.0035, CHROME, 0, 3)
    a = np.linspace(0, TAU, 10)
    for y in (0.0, 0.55):
        m.rod(np.stack([c[0] + np.cos(a) * r, 0 * a + c[1] + h * y, c[2] + np.sin(a) * r], 1), 0.005, CHROME, 0, 3)
    m.lathe(c, [(r * 1.02, 0.0), (r * 1.02, 0.03), (0.0, 0.031)], TRIM, C_GREEN, 9)
    b = np.linspace(0, TAU, 8)
    m.rod(np.stack([c[0] + np.cos(b) * 0.03, c[1] + h + 0.03 + np.sin(b) * 0.03, c[2] + 0 * b], 1), 0.004, CHROME, 0, 3)


def bear(m, c, R=np.eye(3)):
    """Somebody has been left behind, and keeps the seat."""
    if m.level > 0:
        return
    with m.pose(R, np.asarray(c, float)), m.piece(moss=0.1):
        for q, s in (((0, 0.11, 0), (0.17, 0.21, 0.15)), ((0, 0.275, 0.01), (0.155, 0.145, 0.14)), ((0.062, 0.345, 0), (0.055, 0.055, 0.035)), ((-0.062, 0.345, 0), (0.055, 0.055, 0.035)),
                     ((0.10, 0.15, 0.04), (0.055, 0.06, 0.14)), ((-0.10, 0.15, 0.04), (0.055, 0.06, 0.14)), ((0.06, 0.035, 0.11), (0.07, 0.07, 0.16)), ((-0.06, 0.035, 0.11), (0.07, 0.07, 0.16)),
                     ((0, 0.255, 0.075), (0.07, 0.055, 0.05))):
            m.cushion(np.asarray(q, float), s, layer=FELT, tint=C_STRAW, soft=0.95, worn=0.2, sag=0.0, n=2)
        for x in (-0.03, 0.03):
            m.lathe(vec(x, 0.295, 0.077), [(0.009, 0.0), (0.0, 0.006)], ENAMEL, C_BLACK, 5, Z)


# ---------------------------------------------------------------- the coach

def autobus(out, level):
    m = Wreck(640, level)
    AX_F, AX_B, RR, HUB, FLOOR = 3.02, -2.45, 0.43, 0.352, 0.60
    side = Shape([(3.02, 0.95), (2.99, 1.34), (2.84, 1.80), (2.62, 2.22), (2.30, 2.46), (1.75, 2.60), (0.6, 2.675), (-1.3, 2.68), (-2.7, 2.58), (-3.55, 2.32), (-4.02, 1.86), (-4.21, 1.30), (-4.22, 0.80), (-4.12, 0.46), (-3.2, 0.36), (2.6, 0.36), (3.0, 0.50)], 7, h=0.014)
    front = Shape([(0.0, 0.34), (0.95, 0.35), (1.09, 0.50), (1.145, 0.90), (1.15, 1.40), (1.12, 1.90), (1.03, 2.27), (0.82, 2.53), (0.46, 2.655), (0.0, 2.685)], 6, True, h=0.012)
    plan = Shape([(0.0, 3.06), (0.50, 3.01), (0.86, 2.80), (1.07, 2.30), (1.145, 1.30), (1.155, -0.8), (1.13, -2.6), (1.03, -3.5), (0.78, -4.02), (0.38, -4.20), (0.0, -4.23)], 6, True, h=0.014)
    ns = Shape([(2.4, 1.36), (3.1, 1.345), (3.6, 1.275), (3.94, 1.14), (4.13, 0.93), (4.17, 0.70), (4.09, 0.53), (2.4, 0.49)], 7)
    nf = Shape([(0.0, 0.47), (0.33, 0.49), (0.47, 0.66), (0.50, 0.90), (0.45, 1.12), (0.31, 1.27), (0.15, 1.345), (0.0, 1.37)], 6, True)
    np_ = Shape([(0.0, 4.22), (0.16, 4.17), (0.29, 4.00), (0.38, 3.70), (0.47, 3.20), (0.56, 2.40), (0.0, 2.40)], 6, True)
    F = lambda p: smax(smax(side(p[:, 2], p[:, 1]), front(p[:, 0], p[:, 1]), 0.22), plan(p[:, 0], p[:, 2]), 0.26)
    N = lambda p: smax(smax(ns(p[:, 2], p[:, 1]), nf(p[:, 0], p[:, 1]), 0.08), np_(p[:, 0], p[:, 2]), 0.10)
    core = Hull(F, (0, 1.20, 0), Z, UP, -3.0, 1.9, 1.15, 3.2)
    snout = Hull(N, (0, 0.92, 0), Z, UP, 2.55, 3.55, 0.50)
    both = Hull(lambda p: np.minimum(F(p), N(p)), (0, 1.2, 0), Z, UP, -3.0, 3.0, 1.15, 3.2)
    wing_f = mudguard([(3.80, 0.50), (3.80, 0.72), (3.66, 0.93), (3.38, 1.08), (3.02, 1.12), (2.72, 1.03), (2.50, 0.86), (2.35, 0.64), (2.26, 0.50), (2.34, 0.34), (3.0, 0.22), (3.7, 0.34)],
                      ([2.2, 2.6, 3.0, 3.4, 3.8], [1.13, 1.18, 1.20, 1.15, 1.00]), ([0.0, 0.30, 0.45, 0.62, 0.9], [3.2, 3.50, 3.70, 3.80, 3.84]))
    wing_b = mudguard([(-1.74, 0.50), (-1.79, 0.74), (-1.98, 0.95), (-2.28, 1.06), (-2.62, 1.04), (-2.98, 0.91), (-3.30, 0.71), (-3.50, 0.50), (-3.3, 0.34), (-2.4, 0.22), (-1.8, 0.34)],
                      ([-3.5, -3.0, -2.4, -1.75], [1.13, 1.235, 1.265, 1.22]))
    SILL, gap = 0.46, 0.006
    # Benches: two places on the left, one on the right; the way between them is 0.92 m wide. One is missing.
    rows = (0.86, 0.04, -0.78, -1.60, -2.42, -3.24)
    seats = [(i, x, w) for i in range(6) for x, w in (((0.655, 0.78) if i < 5 else (0.61, 0.62)), (-0.85, 0.40)) if not (x > 0 and i == 3) and not (x < 0 and i == 5)]

    # -- drawings
    def rounded(z0, y0, z1, y1, k=0.09, y1b=None):
        return core.poly([(z0, y0), (z1, y0), (z1, y1b or y1), (z0, y1)], "zy", k)
    sides = [rounded(z - 0.39, 1.45, z + 0.39, 2.10) for z in (0.74, -0.20, -1.14, -2.08)] + [core.poly([(-3.37, 1.45), (-2.63, 1.45), (-2.63, 2.09), (-3.24, 1.98)], "zy", 0.09)]
    driver = core.poly([(1.50, 1.45), (2.52, 1.45), (2.34, 2.03), (1.50, 2.10)], "zy", 0.09)
    door = flipped(core.poly([(1.36, 0.47), (2.30, 0.47), (2.30, 2.20), (1.36, 2.26)], "zy", 0.05))
    pane = flipped(core.poly([(1.47, 1.30), (2.19, 1.30), (2.19, 2.08), (1.47, 2.13)], "zy", 0.09))
    screen = core.poly([(0.028, 1.46), (0.80, 1.44), (0.90, 1.52), (0.855, 2.02), (0.72, 2.15), (0.028, 2.19)], "xy", 0.05)
    coves = [soft(z - 0.30, 0.70, z + 0.30, 0.90, 0.08) for z in (0.74, -0.20, -1.14, -2.08)]
    tail = core.end([(-0.43, 0.50), (0.43, 0.50), (0.43, 1.90), (0.33, 2.03), (-0.33, 2.03), (-0.43, 1.90)], "XY", 0.04)
    ports = core.poly([(0.53, 1.45), (0.80, 1.45), (0.80, 1.86), (0.55, 1.90)], "XY", 0.09)
    windows = shapely.union_all(sides + [flipped(g) for g in sides] + coves + [flipped(g) for g in coves] + [driver, screen, flipped(screen), ports, flipped(ports)])
    a = np.linspace(0, TAU, 28, endpoint=False)
    wells = [core.poly(np.stack([z + np.cos(a) * r, np.maximum(0.44 + np.sin(a) * r, SILL + 0.004)], 1), "zy") for z, r in ((AX_F - 0.05, 0.46), (AX_B, 0.50))]
    wells = shapely.union_all(wells + [flipped(g) for g in wells])
    body = core.region(lambda p: np.minimum(p[:, 1] - SILL, N(p) + 0.01), m.pick(0.05, 0.08, 0.14))
    tail_cut = tail.union(rect(core.a0 - 1, -9, core.a0 + 2e-3, 9)).buffer(gap, join_style=2)
    if m.level < 2:
        shell = body.difference(windows).difference(wells).difference(door.buffer(gap, join_style=2)).difference(tail_cut)
    else:
        shell = body.difference(windows).difference(tail_cut)
    # Two tones: the line runs level, then falls behind the last window.
    belt = lambda z: 1.36 - 0.50 * np.clip((-2.2 - z) / 1.9, 0, 1) ** 1.6
    upper = core.region(lambda p: p[:, 1] - belt(p[:, 2]), m.pick(0.05, 0.08, 0.14))
    mouth = snout.end([(0.0, 1.27), (0.11, 1.22), (0.20, 1.06), (0.21, 0.84), (0.15, 0.66), (0.0, 0.61), (-0.15, 0.66), (-0.21, 0.84), (-0.20, 1.06), (-0.11, 1.22)], "xy", 0.03)
    nose = snout.region(lambda p: np.minimum(np.minimum(F(p) + 0.01, p[:, 1] - 0.50), p[:, 2] - 2.6), m.pick(0.03, 0.05, 0.09)).difference(hole_of(snout, mouth))
    hood = bonnet(snout, mouth, [(3.02, 1.06), (3.40, 1.04), (3.75, 0.98), (3.95, 0.92)]).intersection(nose)
    hood = max(_polys(hood), key=lambda g: g.area)
    hoods = shapely.union_all([hood, flipped(hood)])

    Q, T = tilt(2.5, -0.7), vec(0.0, -0.10, 0.0)
    with m.pose(Q, T):
        open_ = door.buffer(0.05)
        for g, tint in ((shell.intersection(upper), SECOND), (shell.difference(upper), MAIN)):
            for h_ in _polys(g):
                if h_.area > 0.01:
                    with m.piece(moss=0.42):
                        m.panel_of(core, h_, COAT, tint, t=0.022, du=0.29, dv=0.19, rust=0.45, bevel=0.0, slim=0.005, hidden=h_.boundary.difference(open_))
        for g in _polys(nose.difference(hoods.buffer(gap, join_style=2))) if m.level < 2 else _polys(nose):
            if g.area > 0.004:
                m.panel_of(snout, g, COAT, MAIN, du=0.12, dv=0.10, rust=0.6, bevel=0.0, slim=0.004, hidden=g.boundary)
        if m.level < 2:
            with m.twice({HOOD_L: HOOD_R}), m.piece(HOOD_L, 0.5):
                m.panel_of(snout, hood, COAT, MAIN, t=0.018, du=0.13, dv=0.10, rust=0.6)
            with m.piece(DOOR_R, 0.10):
                m.panel_of(core, door.difference(pane), COAT, MAIN, t=0.045, back=(TRIM, C_STRAW), du=0.24, dv=0.2, rust=0.8, holes=0.2)
                frame_of(m, core, pane, 0.010, depth=0.0)
                shards(m, core, pane, 0.25, 31, 0.02)
            # the door at the back, one flat leaf that hangs outside
            with m.piece(BOOT, 0.15):
                back = lambda uv, d: seen(core, uv, d, -Z, 3.4)
                leaf = Polygon([(-0.42, 0.51), (0.42, 0.51), (0.42, 1.89), (0.32, 2.02), (-0.32, 2.02), (-0.42, 1.89)]).buffer(-0.03).buffer(0.03, 3)
                light_ = soft(-0.27, 1.40, 0.27, 1.84, 0.10)
                first = len(m.parts["epave"])
                m.plate(leaf.difference(light_), vec(0, 0, 0), X, UP, 0.040, COAT, back=TRIM, tint=MAIN, back_tint=C_STRAW, warp=back, us=np.arange(-0.5, 0.6, 0.25), vs=np.arange(0.4, 2.2, 0.2),
                        bevel=0.0, chips=0.0, solid=False, back_face=m.level == 0, min_area=0.0)
                for q in m.parts["epave"][first:]:
                    q["wear"][:] = 0.35
                if m.level == 0:
                    p = seen(core, np.array([[0.33, 1.20], [0.33, 1.06]]), np.array([-0.045, -0.045]), -Z, 3.4)[0]
                    m.rod([p[0] + Z * 0.04, p[0], p[1], p[1] + Z * 0.04], 0.010, CHROME, 0, 4)
        # openings
        if m.level < 2:
            for i, h_ in enumerate([screen, flipped(screen), driver] + sides + [flipped(g) for g in sides]):
                frame_of(m, core, h_, 0.011, step=0.15)
                shards(m, core, h_, (0.5, 0.2, 0.4, 0.2, 0.6, 0.1, 0.45, 0.5, 0.3, 0.1, 0.5, 0.2, 0.6)[i], 40 + i, big=1.5)
            for g in coves + [flipped(g) for g in coves] + [ports, flipped(ports)]:
                frame_of(m, core, g, 0.009, step=0.17)
        if m.level < 2:
            z = np.linspace(2.36, -4.0, m.pick(26, 12, 5))                 # moulding between the two tones
            for s in (1, -1):
                q = np.stack([z if s > 0 else z[z < 1.33], belt(z if s > 0 else z[z < 1.33])], 1)
                p, _, _, n = core.at(core.view(q, "zy" if s > 0 else "ZY", 9, False), -0.004)
                m.rod(p, 0.013, CHROME, 0, 3)
        top_ = grille(m, snout, mouth, 0.175, 11, 0.017, 0.12)
        if m.level == 0:
            vents(m, snout, 3.10, 0.078, 8, 1.09, 1.18, 0.040)
            m.lathe(top_ + UP * 0.012, [(0.022, -0.02), (0.027, 0.0), (0.014, 0.014), (0.012, 0.045), (0.026, 0.065), (0.0, 0.080)], CHROME, 0, 8)
            wiper(m, core, 0.36, 1.44, 0.6, 0.36)
            wiper(m, core, -0.30, 1.44, 2.0, 0.36)
            for d_, plane, z0 in ((-1, "zy", -0.55), (1, "ZY", -0.40)):
                words_on(m, core, "CARS DU LITTORAL", vec(z0, 1.02), d_, 0.20, SECOND, plane)
        with m.twice({LAMP_L: LAMP_R}):
            wing(m, both, wing_f, (0.62, 0.48, AX_F), (AX_F, 0.44, 0.50), 0.50, R=0.36)
            wing(m, both, wing_b, (0.70, 0.48, AX_B), (AX_B, 0.44, 0.50), 0.50, R=0.36)
            lamp(m, vec(0.60, 1.10, 3.66), 0.128, LAMP_L, unit(vec(0.06, 0.02, 1)), 0.24)
            if m.level == 0:
                m.lathe(vec(0.86, 0.98, -4.02), [(0.045, 0.012), (0.050, 0.0), (0.036, -0.035), (0.0, -0.05)], LAMP, C_RED, 8, unit(vec(0.5, 0, -1)))
        bumper(m, BUMP_F, 4.32, 0.52, 1.02, 0.24, h=0.12, d=0.045, horns=0.42)
        bumper(m, BUMP_B, -4.36, 0.52, 0.98, 0.30, h=0.11, d=0.04, horns=0.60, back=True)
        plate_of(m, vec(0.0, 0.52, -4.40), -Z, 0.40, 0.11, "48 A 124")

        # -- the roof: destination board, rails, slats, what everybody took along
        y = lambda z: float(core.ray(np.array([[0.0, 1.2, z]]), np.array([[0.0, 1.0, 0.0]]))[0][0, 1])
        with m.pose(rot(X, np.radians(-7)), vec(0, y(2.10) + 0.13, 2.14)), m.piece(moss=0.25):
            m.plate(soft(-0.82, -0.15, 0.82, 0.15, 0.14), vec(0, 0, 0), X, UP, 0.07, ENAMEL, tint=C_CREAM, bevel=0.0, chips=0.0, solid=False, back_face=True)
            if m.level < 2:
                m.bead(np.asarray(soft(-0.82, -0.15, 0.82, 0.15, 0.14).exterior.coords) @ np.array([[1.0, 0, 0], [0, 1, 0]]) + Z * 0.004, 0.014, CHROME, 0, 3, 0.12)
            if m.level == 0:
                words(m, "QUAI DES GRUES", vec(0, 0, 0.004), X, UP, 0.128, C_BLACK)
        rack = 2.70
        with m.on("wood"):
            for x in np.linspace(-0.66, 0.66, m.pick(8, 5, 3)):
                m.bar(vec(x, rack, 1.66), vec(x, rack, -2.96), m.pick(0.085, 0.13, 0.30), 0.022, TIMBER, RAW, caps=m.level == 0)
        r_, k = m.pick(0.014, 0.018, 0.028), m.pick(4, 3, 3)
        loop = [vec(0.76, 0, 1.75), vec(0.76, 0, -3.06), vec(-0.76, 0, -3.06), vec(-0.76, 0, 1.75), vec(0.76, 0, 1.75)]
        m.rod(np.array(loop) + UP * (rack + 0.20), r_, CHROME, 0, k)
        if m.level < 2:
            m.rod(np.array(loop) + UP * (rack + 0.10), r_ * 0.8, BARE, C_BLACK, k)
            for z in np.linspace(1.6, -2.9, m.pick(6, 3, 2)):
                m.bar(vec(-0.78, rack - 0.025, z), vec(0.78, rack - 0.025, z), 0.035, 0.03, BARE, C_BLACK, caps=False)
                for s in (-1, 1):
                    m.rod([vec(s * 0.76, rack - 0.12, z), vec(s * 0.76, rack + 0.20, z)], r_ * 0.8, BARE, C_BLACK, k)
        h = rack + 0.012
        trunk(m, vec(0.34, h, 1.18), (0.74, 0.36, 0.44), rot(UP, 0.10))
        suitcase(m, vec(0.40, h, 0.56), (0.62, 0.20, 0.42), rot(UP, 1.48), C_BROWN)
        suitcase(m, vec(0.36, h + 0.205, 0.58), (0.54, 0.17, 0.36), rot(UP, 1.75), C_RED)
        bedding(m, vec(0.36, h, -0.18), 0.17, 0.74, rot(UP, 0.12))
        suitcase(m, vec(0.52, h, -0.74), (0.60, 0.44, 0.17), rot(UP, 1.62), C_GREEN)
        suitcase(m, vec(0.27, h, -0.78), (0.52, 0.36, 0.15), rot(UP, 1.50) @ rot(Z, 0.0), C_BROWN, 1)
        trunk(m, vec(0.28, h, -2.42), (0.86, 0.40, 0.48), rot(UP, 1.62))
        chair(m, vec(-0.36, h + 0.25, -2.85), rot(UP, 0.35) @ rot(X, -np.pi / 2), MADDER)
        birdcage(m, vec(0.30, h + 0.53, -2.34))
        m.seed("moss", vec(-0.3, rack + 0.02, -0.6), UP, 1.4)
        m.seed("grass", vec(-0.2, rack + 0.02, 0.9), UP, 1.0)
        m.seed("fern", vec(0.55, rack + 0.02, -1.5), UP, 1.0)
        m.seed("flower", vec(-0.45, rack + 0.02, -1.4), UP, 0.8)
        for s, z in ((1, 0.27), (1, -1.6), (-1, -0.66), (-1, -2.6)):       # what hangs over the windows
            p, _, _, n = core.at(core.view([(z, 2.28)], "zy" if s > 0 else "ZY", 1, False))
            m.seed("vine", p[0], n[0], 1.0)

        # the ladder to the roof, on the left of the back door
        lx = 0.74
        zs = np.array([[-4.36, 0.52], [-4.36, 1.55], [-4.20, 2.15], [-3.86, 2.60], [-3.40, 2.86], [-3.06, 2.90]])
        for x in (lx - 0.17, lx + 0.17):
            m.rod(np.stack([0 * zs[:, 0] + x, zs[:, 1], zs[:, 0]], 1), m.pick(0.015, 0.018, 0.03), BARE, C_BLACK, m.pick(4, 3, 3))
        if m.level < 2:
            run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(zs, axis=0), axis=1))])
            for s in np.arange(0.12, run[-1] - 0.15, m.pick(0.28, 0.56, 1)):
                q = vec(0, np.interp(s, run, zs[:, 1]), np.interp(s, run, zs[:, 0]))
                m.rod([q + X * (lx - 0.17), q + X * (lx + 0.17)], 0.012, BARE, C_BLACK, 3)
            for z0, y0, z1 in ((-4.36, 0.75, -4.0), (-4.36, 1.50, -3.95)):
                m.rod([vec(lx, y0, z0), vec(lx, y0, z1)], 0.012, BARE, C_BLACK, 3)

        # -- inside
        if m.level < 2:
            planks = Polygon([(-1.02, 1.36), (-1.02, -3.2), (-0.86, -3.76), (-0.42, -4.10), (0.42, -4.10), (0.86, -3.76), (1.02, -3.2), (1.02, 2.0), (0.80, 2.60), (-0.60, 2.60), (-0.60, 1.36)])
            with m.on("wood"):
                g = shapely.transform(planks, lambda q: q * [1, -1])
                m.plate(g, vec(0, FLOOR, 0), X, -Z, 0.03, PLANK, tint=RAW, bevel=0.0, chips=0.0, solid=False, back_face=False, us=(-0.7, 0.0, 0.7), vs=np.arange(-2.5, 4.2, m.pick(0.8, 2.0, 9)))
                m.plate(rect(-1.08, -2.32, -0.60, -1.36), vec(0, 0.40, 0), X, -Z, 0.03, PLANK, tint=RAW, bevel=0.0, chips=0.0, solid=False)
            m.box(vec(-0.60, 0.50, 1.86), (0.02, 0.20, 1.0), BARE, C_BLACK, wear=0.7)
            m.box(vec(-0.84, 0.50, 1.36), (0.50, 0.20, 0.02), BARE, C_BLACK, wear=0.7)
            wall = Polygon([(-1.02, 0.47), (1.02, 0.47), (1.06, 1.0), (1.02, 1.38), (-1.02, 1.38), (-1.06, 1.0)])
            m.plate(wall, vec(0, 0, 2.64), X, UP, 0.02, COAT, back=COAT, tint=MAIN, bevel=0.0, chips=0.0, solid=False, us=(-0.5, 0, 0.5), vs=(0.8, 1.1))
            for s in (-1, 1):                                              # boxes of the back wheels
                m.box(vec(s * 0.86, 0.76, AX_B), (0.36, 0.34, 0.94), BARE, C_BLACK, wear=0.6)
            # dashboard, the driver's place
            u = np.linspace(-0.98, 0.98, m.pick(7, 3, 2))
            dash = np.array([[0.02, 1.05], [0.20, 1.10], [0.24, 1.24], [0.14, 1.36], [-0.10, 1.40]])
            P = np.stack([np.broadcast_to(u[:, None], (len(u), 5)), np.broadcast_to(dash[None, :, 1], (len(u), 5)), 2.62 - dash[None, :, 0] - 0.0 * u[:, None]], -1)
            m.skin(P, COAT, SECOND, wear=0.35, flip=True)
            armchair(m, vec(0.56, FLOOR + 0.10, 1.80), 0.52, C_BROWN, yaw=-8, back=0.56, lean=14)
            steering(m, vec(0.56, 1.32, 2.26), unit(vec(0, 0.80, -0.60)), 0.235)
            if m.level == 0:
                for x, r in ((0.56, 0.062), (0.38, 0.045), (0.74, 0.045)):
                    m.lathe(vec(x, 1.22, 2.385), [(r, 0.0), (r * 1.1, 0.010), (r * 0.98, 0.016)], CHROME, 0, 9, -Z)
                    m.lathe(vec(x, 1.22, 2.385), [(r, 0.006), (0.0, 0.007)], ENAMEL, C_CREAM, 9, -Z)
                m.rod(bend([vec(0.16, FLOOR, 2.10), vec(0.16, FLOOR + 0.25, 2.10), vec(0.24, FLOOR + 0.62, 1.95)], 0.08, 3), 0.013, CHROME, 0, 4)
                m.lathe(vec(0.24, FLOOR + 0.62, 1.95), [(0.014, 0.0), (0.028, 0.02), (0.020, 0.042), (0.0, 0.05)], ENAMEL, C_BLACK, 7)

            for i, x, w in seats:
                bench(m, vec(x, FLOOR + (0.12 if i == 4 else 0), rows[i]), w, (C_BROWN, C_GREEN)[int(x < 0 and i == 2)], lean=(9, 9, 24, 9, 9, 9)[i] if x > 0 else 9)
            m.seed("fern", vec(0.62, FLOOR, -1.62), UP, 1.3)
            m.seed("grass", vec(0.85, FLOOR, -1.30), UP, 1.0)
            for q in ((-0.2, 1.9), (-0.25, 0.4), (-0.1, -1.2), (-0.2, -2.9)):
                m.seed("moss", vec(q[0], FLOOR, q[1]), UP, 1.0)
            m.seed("fern", vec(-0.84, 0.41, 1.55), UP, 0.8)
            bear(m, vec(-0.83, FLOOR + 0.50, -0.78), rot(UP, -0.5))
            # nets over the seats, bars to hold on to, lamps of the ceiling
            for s in (-1, 1):
                for k_, (x, y_) in enumerate(((0.66, 2.20), (0.80, 2.175), (0.94, 2.19))[:: m.pick(1, 2, 2)]):
                    m.rod([vec(s * x, y_, z) for z in (1.05, -1.0, -3.1)], 0.010, CHROME, 0, 3)
                if m.level == 0:
                    for z in (1.0, 0.06, -0.88, -1.82, -2.76):
                        m.rod([vec(s * 1.03, 2.30, z), vec(s * 0.94, 2.19, z), vec(s * 0.66, 2.20, z), vec(s * 0.60, 2.55, z)], 0.008, CHROME, 0, 3)
            suitcase(m, vec(0.80, 2.21, -0.42), (0.52, 0.16, 0.30), rot(UP, 1.5), C_RED, 1)
            m.rod([vec(-0.56, FLOOR, 1.34), vec(-0.56, 2.60, 1.34)], 0.016, CHROME, 0, m.pick(6, 3, 3))
            if m.level == 0:
                for z in (1.5, -0.67, -2.55):
                    m.lathe(vec(0, 2.645 if z > -2 else 2.565, z), [(0.115, 0.0), (0.120, 0.015), (0.085, 0.045), (0.0, 0.062)], LAMP, C_CREAM, 10, -UP)
        if m.level == 0:                                                   # under the bonnet
            with m.piece(moss=0.8):
                m.box(vec(0, 0.80, 3.20), (0.30, 0.42, 0.90), BARE, C_BLACK, wear=0.8)
                m.box(vec(0, 1.05, 3.20), (0.22, 0.09, 0.80), BARE, C_GREY, wear=0.8)
            m.seed("fern", vec(-0.25, 0.95, 3.2), UP, 0.9)
            m.seed("grass", vec(0.25, 0.95, 3.4), UP, 0.8)
        for q in ((0.0, 3.2), (0.2, 3.6)):
            p, _, _, n = snout.at(snout.view([q], "xz", 1, False))
            m.seed("moss", p[0], n[0], 0.8)
        for q in ((0.95, 2.6), (-0.95, 2.95), (0.9, 3.3)):
            m.seed("moss", vec(q[0], 1.10, q[1]), UP, 0.6)

        # -- what stops the hunter: floor, walls with their windows open, roof, seats
        b = m.block
        b(-1.06, 0.10, -4.14, 1.06, FLOOR, 1.36)
        b(-0.60, 0.10, 1.36, 1.06, FLOOR, 2.66)
        b(-1.10, 0.10, 1.36, -0.60, 0.40, 2.32)
        for s in (1, -1):
            x0, x1 = sorted((s * 1.06, s * 1.15))
            b(x0, FLOOR, -3.75, x1, 1.44, 2.62 if s > 0 else 1.36)
            b(x0, 2.11, -3.65, x1, 2.52, 2.50 if s > 0 else 1.36)
            for z in (1.25, 0.27, -0.67, -1.61, -2.55, -3.55):
                b(x0, 1.44, z - 0.09, x1, 2.11, z + 0.09)
            u0, u1 = sorted((s * 0.52, s * 1.02))
            b(u0, FLOOR, -4.16, u1, 2.2, -3.98)
        for i, x, w in seats:
            x0, x1 = x - w / 2 + (0.05 if x > 0 else 0), x + w / 2 - (0.05 if x < 0 else 0)
            b(x0, FLOOR, rows[i] - 0.26, x1, FLOOR + 0.46, rows[i] + 0.22)
            b(x0 + (0.04 if x > 0 else 0), FLOOR, rows[i] - 0.34, x1 - (0.04 if x < 0 else 0), FLOOR + 0.86, rows[i] - 0.20)
        b(-1.10, 0.20, 2.62, 1.10, 1.42, 2.96)
        b(-1.00, 1.42, 2.70, 1.00, 2.30, 2.80)
        b(-0.46, 0.25, 2.96, 0.46, 1.32, 4.16)
        b(-1.18, 0.25, 2.36, -0.40, 1.08, 3.78)
        b(0.40, 0.25, 2.36, 1.18, 1.08, 3.78)
        b(-0.80, 2.62, -3.06, 0.80, 2.715, 1.75)
        b(0.80, 2.36, -3.2, 1.04, 2.50, 2.1)
        b(-1.04, 2.36, -3.2, -0.80, 2.50, 2.1)
        b(-0.80, 2.50, 1.75, 0.80, 2.58, 2.15)
        b(-0.90, 2.34, 2.15, 0.90, 2.42, 2.55)
        b(-0.90, 2.46, -3.70, 0.90, 2.54, -3.06)
        b(0.30, 0.70, 1.55, 0.82, 1.10, 2.02)
        b(0.02, 2.71, 0.95, 0.72, 3.14, 1.42)
        b(0.10, 2.71, -0.98, 0.66, 3.08, 0.90)
        b(0.04, 2.71, -2.86, 0.54, 3.20, -1.98)
        m.meta["climbs"].append({"c": vec(lx, 1.55, -4.42), "n": -Z, "s": X, "hw": 0.32, "hh": 1.25})
        m.hinge(DOOR_R, vec(-1.135, 1.2, 2.31), UP, 1.45, 1.95, 1.0)
        m.hinge(BOOT, vec(0.43, 1.2, -4.17), UP, -1.62, -1.20, 1.0)
        m.hinge(HOOD_L, vec(0, 1.36, 3.0), Z, 0.7, 1.15, 0.35, 0.12)
        m.hinge(HOOD_R, vec(0, 1.36, 3.0), Z, -1.15, -0.7, 0.25, 0.12)
        m.hinge(BUMP_F, vec(0.8, 0.52, 4.2), Z, 0.02, 0.10, 0.5, 0.05)
        m.hinge(BUMP_B, vec(-0.8, 0.52, -4.25), Z, 0.02, 0.12, 0.5, 0.15)
        m.hinge(LAMP_L, vec(0.60, 1.0, 3.55), X, 0.2, 0.6, 0.25, 0.10)
        m.hinge(LAMP_R, vec(-0.60, 1.0, 3.55), X, 0.2, 0.6, 0.25, 0.15)
    if m.level < 2:
        for s in (-1, 1):
            m.bar(vec(s * 0.42, 0.30, -4.1), vec(s * 0.42, 0.30, 4.05), 0.07, 0.14, BARE, C_BLACK, wear=0.7)
        for z in (AX_F, AX_B):
            m.rod([vec(-0.95, HUB, z), vec(0.95, HUB, z)], 0.05, BARE, C_BLACK, 5)
        m.box(vec(0.72, 0.36, 0.2), (0.44, 0.30, 0.95), BARE, C_BLACK, wear=0.8)
    for i, (x, z, a_, w) in enumerate(((1, AX_F, 9.0, 0.19), (-1, AX_F, 9.0, 0.19), (1, AX_B, 0.0, 0.27), (-1, AX_B, 0.0, 0.27))):
        ax = rot(UP, np.radians(a_)) @ vec(x, 0, 0)
        c = vec(x * (0.94 if w < 0.2 else 0.93), HUB, z)
        m.tyre(c, ax, RR, w, 0.7)
        m.disc(c + ax * w * 0.22, ax, RR * 0.66, COAT, SECOND, CAP_A if i % 3 else CAP_B)
    m.hinge(CAP_A, vec(0, 0, 0), UP, 0, 0, 0.0, 0.20)
    m.hinge(CAP_B, vec(0, 0, 0), UP, 0, 0, 0.0, 0.50)
    for i in range(16):
        a_ = TAU * i / 16
        m.seed("grass", vec(np.clip(np.cos(a_) * 1.7, -1.35, 1.35), 0.0, np.sin(a_) * 4.4), UP, 1.1)
    m.meta["size"] = vec(2.5, 3.2, 8.75)
    m.meta["low_line"] = 0.80
    m.meta["lined"] = 1.0
    m.export(out, "epave_autobus", 24)


def seen(hull, uv, d, look, far):
    """Drawing (x, y) thrown on the hull along `look`: for what lies across its tip."""
    uv = np.asarray(uv, float).reshape(-1, 2)
    p, _ = hull.ray(np.stack([uv[:, 0], uv[:, 1], np.zeros(len(uv))], 1), np.broadcast_to(look, (len(uv), 3)), 5.0)
    n = hull.normal(p)
    s = np.sign(look[2])
    U = unit(X * s - n * (n[:, :1] * s))
    return p - n * np.broadcast_to(d, (len(p),))[:, None], U * s, np.cross(n, U), n


def bench(m, c, w, tint, lean=9.0):
    """Coach seat on its two feet, a rounded back with a rail to hold on to."""
    B = rot(X, np.radians(-lean))
    with m.piece(moss=0.95):
        m.cushion(c + UP * 0.40, (w, 0.13, 0.46), tint=tint, sag=0.025, n=2)
        m.cushion(c + vec(0, 0.46, -0.22) + B @ vec(0, 0.24, 0), (w, 0.50, 0.10), B, tint=tint, sag=0.0, n=3)
    if m.level == 0:
        q = [vec(-w / 2, 0.42, -0.25), vec(-w / 2, 0.98, -0.25), vec(w / 2, 0.98, -0.25), vec(w / 2, 0.42, -0.25)]
        m.rod([c + vec(0, 0.42, -0.25) + B @ (p - vec(0, 0.42, -0.25)) for p in bend(q, 0.09, 2)], 0.012, CHROME, 0, 4)
        for x in (-w * 0.36, w * 0.36):
            m.bar(c + vec(x, 0, -0.04), c + vec(x, 0.34, -0.04), 0.03, 0.26, BARE, C_BLACK, up=Z, caps=False, wear=0.6)
    m.seed("moss", c + UP * 0.48, UP, 0.6)


# ---------------------------------------------------------------- the lorry

def drawers(m, c, R=np.eye(3), w=0.92, h=0.80, d=0.44):
    """Chest of drawers, one of them pulled by the bumps of the road."""
    with m.pose(R, np.asarray(c, float)), m.piece(moss=0.5):
        with m.on("wood"):
            m.box(vec(0, h / 2 + 0.03, -0.01), (w - 0.04, h - 0.06, d - 0.04), PLANK, MADDER, wear=0.4)
            m.box(vec(0, h, 0), (w, 0.035, d), PLANK, MADDER, wear=0.5)
            for k in range(3 if m.level < 2 else 0):
                y, out_ = 0.17 + k * 0.245, (0.02, 0.15, 0.012)[k]
                m.box(vec(0, y, d / 2 - 0.02 + out_ / 2), (w - 0.10, 0.21, out_ + 0.01), PLANK, SAFFRON, wear=0.5)
            for x in (-1, 1):
                for z in (-1, 1):
                    m.box(vec(x * (w / 2 - 0.05), 0.03, z * (d / 2 - 0.05)), (0.05, 0.06, 0.05), TIMBER, MADDER)
        if m.level == 0:
            for k in range(3):
                for x in (-0.24, 0.24):
                    m.lathe(vec(x, 0.17 + k * 0.245, d / 2 - 0.02 + (0.025, 0.155, 0.017)[k]), [(0.010, 0.0), (0.020, 0.012), (0.0, 0.024)], CHROME, 0, 6, Z)


def wooden_horse(m, c, R=np.eye(3)):
    """On its board with four small wheels."""
    if m.level > 0:
        return
    with m.pose(R, np.asarray(c, float)), m.piece(moss=0.1):
        m.box(vec(0, 0.045, 0), (0.13, 0.018, 0.38), ENAMEL, C_RED, wear=0.6)
        for x in (-0.075, 0.075):
            for z in (-0.14, 0.14):
                m.lathe(vec(x, 0.032, z), [(0.0, 0.008), (0.032, 0.008), (0.032, -0.008), (0.0, -0.008)], ENAMEL, C_BLACK, 8, X)
        for x in (-0.04, 0.04):
            for z, e in ((-0.11, -0.13), (0.10, 0.12)):
                m.bar(vec(x, 0.05, e), vec(x, 0.21, z), 0.022, 0.026, ENAMEL, C_CREAM, caps=False)
        m.cushion(vec(0, 0.245, 0), (0.115, 0.115, 0.30), layer=ENAMEL, tint=C_CREAM, soft=0.9, worn=0.5, sag=0.0, n=3)
        m.cushion(vec(0, 0.335, 0.145), (0.065, 0.20, 0.085), rot(X, 0.45), layer=ENAMEL, tint=C_CREAM, soft=0.8, worn=0.5, sag=0.0, n=2)
        m.cushion(vec(0, 0.415, 0.225), (0.060, 0.070, 0.165), rot(X, 0.35), layer=ENAMEL, tint=C_CREAM, soft=0.9, worn=0.5, sag=0.0, n=2)
        for x in (-0.018, 0.018):
            m.bar(vec(x, 0.44, 0.175), vec(x, 0.485, 0.165), 0.014, 0.014, ENAMEL, C_CREAM)
        m.rod([vec(0, 0.43, 0.13), vec(0, 0.35, 0.085), vec(0, 0.29, 0.075)], 0.017, FELT, C_BROWN, 4)
        m.rod([vec(0, 0.28, -0.14), vec(0, 0.24, -0.19), vec(0, 0.12, -0.20)], 0.016, FELT, C_BROWN, 4, 0.4)


def floor_lamp(m, c, lean=(0.10, -0.06), h=1.28):
    """Drawing-room lamp, its shade askew."""
    top = np.asarray(c, float) + vec(lean[0], h, lean[1])
    m.lathe(c, [(0.13, 0.0), (0.13, 0.02), (0.05, 0.045), (0.02, 0.07)], CHROME, 0, m.pick(10, 6, 5))
    m.rod([np.asarray(c, float) + UP * 0.05, top], m.pick(0.012, 0.016, 0.025), CHROME, 0, m.pick(5, 3, 3))
    d = unit(vec(0.22, 1, 0.10))
    with m.piece(moss=0.2):
        m.lathe(top - d * 0.10, [(0.225, 0.0), (0.205, 0.05), (0.125, 0.25)], FELT, C_CREAM, m.pick(12, 8, 6), d)
        if m.level == 0:
            m.lathe(top - d * 0.10, [(0.228, -0.030), (0.226, 0.004)], FELT, C_RED, 12, d)


def camionnette(out, level):
    m = Wreck(733, level)
    AX_F, AX_B, RR, HUB, BED = 1.42, -1.30, 0.345, 0.282, 0.80
    cab_side = Shape([(0.90, 1.05), (0.75, 1.16), (0.53, 1.52), (0.36, 1.66), (0.0, 1.71), (-0.32, 1.685), (-0.465, 1.52), (-0.50, 1.05), (-0.50, 0.55), (-0.42, 0.34), (0.7, 0.34), (0.92, 0.42)], 7)
    cab_front = Shape([(0.0, 0.33), (0.60, 0.345), (0.705, 0.50), (0.74, 0.80), (0.725, 1.08), (0.68, 1.32), (0.60, 1.53), (0.46, 1.67), (0.25, 1.74), (0.0, 1.76)], 5, True)
    cab_plan = Shape([(0.0, 0.96), (0.45, 0.945), (0.63, 0.78), (0.715, 0.42), (0.74, 0.0), (0.725, -0.30), (0.64, -0.46), (0.40, -0.51), (0.0, -0.52)], 5, True)
    nose_side = Shape([(0.60, 1.125), (1.0, 1.115), (1.35, 1.08), (1.64, 1.00), (1.83, 0.87), (1.93, 0.70), (1.935, 0.52), (1.88, 0.38), (0.60, 0.36)], 7)
    nose_front = Shape([(0.0, 0.34), (0.34, 0.36), (0.46, 0.52), (0.485, 0.72), (0.45, 0.90), (0.35, 1.03), (0.19, 1.105), (0.0, 1.135)], 5, True)
    nose_plan = Shape([(0.0, 1.97), (0.17, 1.92), (0.29, 1.76), (0.37, 1.50), (0.45, 1.15), (0.56, 0.80), (0.61, 0.50), (0.0, 0.50)], 5, True)

    def F(p):
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        cab = smax(smax(cab_side(z, y), cab_front(x, y), 0.13), cab_plan(x, z), 0.12)
        nose = smax(smax(nose_side(z, y), nose_front(x, y), 0.07), nose_plan(x, z), 0.09)
        return smin(cab, nose, 0.09)
    core = Hull(F, (0, 0.78, 0), Z, UP, -0.10, 1.45, 0.58)
    front = mudguard([(1.905, 0.42), (1.91, 0.58), (1.83, 0.78), (1.66, 0.925), (1.42, 0.97), (1.18, 0.90), (0.97, 0.72), (0.81, 0.53), (0.66, 0.42), (0.60, 0.30), (1.2, 0.18), (1.85, 0.28)],
                     ([0.5, 0.8, 1.2, 1.6, 1.95], [0.80, 0.835, 0.865, 0.85, 0.76]), ([0.0, 0.18, 0.30, 0.45, 0.65], [1.50, 1.68, 1.82, 1.91, 1.93]))
    SILL, gap = 0.40, 0.0045
    body = core.region(lambda p: p[:, 1] - SILL, m.pick(0.035, 0.06, 0.10))
    door = core.poly([(0.66, 0.43), (0.70, 0.70), (0.69, 1.05), (0.585, 1.22), (0.44, 1.47), (0.26, 1.555), (-0.20, 1.575), (-0.335, 1.54), (-0.365, 1.1), (-0.365, 0.43)], "zy", 0.045)
    pane = core.poly([(0.52, 1.11), (0.375, 1.365), (0.22, 1.46), (-0.18, 1.478), (-0.27, 1.445), (-0.28, 1.10)], "zy", 0.045)
    screen = core.poly([(0.018, 1.175), (0.495, 1.16), (0.52, 1.22), (0.46, 1.46), (0.37, 1.53), (0.018, 1.555)], "xy", 0.028)
    light_ = core.poly([(-0.32, 1.17), (0.32, 1.17), (0.32, 1.44), (-0.32, 1.44)], "XY", 0.09)
    mouth = core.end([(0.0, 0.985), (0.13, 0.955), (0.235, 0.86), (0.245, 0.66), (0.17, 0.53), (0.0, 0.495), (-0.17, 0.53), (-0.245, 0.66), (-0.235, 0.86), (-0.13, 0.955)], "xy", 0.03)
    hood = bonnet(core, mouth, [(0.88, 0.90), (1.25, 0.88), (1.60, 0.82), (1.76, 0.77)])
    windows = shapely.union_all([pane, flipped(pane), screen, flipped(screen), light_])
    doors, hoods = shapely.union_all([door, flipped(door)]), shapely.union_all([hood, flipped(hood)])
    shell = body.difference(hole_of(core, mouth)).difference(windows)
    if m.level < 2:
        shell = shell.difference(doors.buffer(gap, join_style=2)).difference(hoods.buffer(gap, join_style=2))
    a = np.linspace(0, TAU, 24, endpoint=False)
    well = core.poly(np.stack([AX_F + np.cos(a) * 0.41, np.maximum(0.38 + np.sin(a) * 0.41, SILL + 0.005)], 1), "zy")
    shell = shell.difference(well).difference(flipped(well))

    with m.pose(tilt(-2.0, 1.0), vec(0.0, -0.085, 0.0)):
        for g in _polys(shell):
            if g.area > 0.004:
                with m.piece(moss=0.42):
                    m.panel_of(core, g, COAT, MAIN, du=0.17, dv=0.135, rust=0.65, bevel=0.0, slim=0.005, hidden=g.boundary.difference(doors.union(hoods).buffer(0.03)))
        if m.level < 2:
            with m.twice({DOOR_L: DOOR_R, HOOD_L: HOOD_R}):
                with m.piece(DOOR_L, 0.12):
                    m.panel_of(core, door.difference(pane), COAT, MAIN, t=0.042, back=(TRIM, C_STRAW), du=0.14, dv=0.12, rust=0.85, holes=0.3)
                    if m.level == 0:
                        p, u, v, n = core.at(core.view([(-0.265, 1.0), (-0.14, 1.0)], "zy", 1, False), -0.022)
                        m.rod([p[0] - n[0] * 0.022, p[0], p[-1], p[-1] - n[0] * 0.01], 0.0085, CHROME, 0, 4)
                with m.piece(HOOD_L, 0.5):
                    m.panel_of(core, hood, COAT, MAIN, t=0.016, du=0.12, dv=0.10, rust=0.6)
        for i, h_ in enumerate((screen, flipped(screen), light_)):
            frame_of(m, core, h_, 0.0085)
            shards(m, core, h_, (0.25, 0.6, 0.4)[i], 60 + i)
        top_ = grille(m, core, mouth, 0.21, 7, 0.016, 0.10, flat=True)
        if m.level == 0:
            vents(m, core, 0.98, 0.080, 6, 0.93, 1.01, 0.038)
            m.lathe(top_ + UP * 0.010, [(0.018, -0.02), (0.022, 0.0), (0.012, 0.012), (0.012, 0.030), (0.0, 0.036)], CHROME, 0, 8)
            wiper(m, core, 0.22, 1.16, 0.5)
            wiper(m, core, -0.18, 1.16, 1.9)
            p, _, _, n = core.at(core.view([(0.40, 1.60)], "zy", 1, False))
        with m.twice({LAMP_L: LAMP_R}):
            wing(m, core, front, (0.48, 0.44, AX_F), (AX_F, 0.385, 0.40), 0.415, R=0.36)
            lamp(m, vec(0.60, 0.945, 1.72), 0.112, LAMP_L, unit(vec(0.08, 0.02, 1)), 0.20)
            u = np.linspace(-0.52, 0.86, m.pick(6, 3, 2))                  # running boards
            v = np.array([[0.58, 0.418], [0.80, 0.418], [0.835, 0.405], [0.83, 0.375], [0.58, 0.36]])[m.pick(slice(None), slice(None), [0, 1, 3])]
            P = np.stack([np.broadcast_to(v[None, :, 0], (len(u), len(v))), np.broadcast_to(v[None, :, 1], (len(u), len(v))), np.broadcast_to(u[:, None], (len(u), len(v)))], -1)
            with m.piece(moss=0.7):
                m.skin(P, COAT, SECOND, wear=0.7)
            # back mudguards: a rolled strip
            t = np.linspace(-0.25, np.pi + 0.10, m.pick(12, 7, 5))
            c_ = np.array([[0.59, 0.0], [0.63, 0.018], [0.80, 0.022], [0.855, 0.004], [0.865, -0.03]])[m.pick(slice(None), [0, 2, 4], [0, 4])]
            r = 0.415 + c_[None, :, 1]
            P = np.stack([np.broadcast_to(c_[None, :, 0], r.shape[:0] + (len(t), len(c_))), 0.375 + np.sin(t)[:, None] * r, AX_B + np.cos(t)[:, None] * r], -1)
            with m.piece(moss=0.6):
                m.skin(P, COAT, SECOND, wear=0.7, flip=True)
        bumper(m, BUMP_F, 2.06, 0.47, 0.80, 0.16, h=0.10, horns=0.36)
        plate_of(m, vec(0.40, 0.60, -2.42), -Z, 0.34, 0.095, "81 C 40")
        m.lathe(vec(-0.60, 0.62, -2.40), [(0.032, 0.012), (0.036, 0.0), (0.026, -0.03), (0.0, -0.042)], LAMP, C_RED, m.pick(8, 6, 4), -Z)

        # -- the bed: planks, posts and rails; the back one hangs open
        W, Z0, Z1 = 0.88, -0.60, -2.38
        with m.on("wood"):
            n = m.pick(7, 4, 1)
            for k in range(n):
                x = -W + (k + 0.5) * 2 * W / n
                if m.level == 0 and k == 5:                                # broken plank
                    m.bar(vec(x, BED - 0.015, Z0), vec(x, BED - 0.015, -1.18), 2 * W / n - 0.014, 0.03, PLANK, RAW)
                    m.bar(vec(x + 0.02, BED - 0.05, -1.52), vec(x, BED - 0.015, Z1), 2 * W / n - 0.014, 0.03, PLANK, RAW)
                    continue
                m.bar(vec(x, BED - 0.015, Z0), vec(x, BED - 0.015, Z1), 2 * W / n - (0.014 if m.level == 0 else 0), 0.03, PLANK, RAW)
            for z in np.linspace(Z0 - 0.10, Z1 + 0.10, m.pick(4, 2, 2)):
                m.bar(vec(-W, BED - 0.07, z), vec(W, BED - 0.07, z), 0.07, 0.08, TIMBER, RAW)
            for s in (-1, 1):
                for z in np.linspace(Z0 - 0.02, Z1 + 0.03, m.pick(5, 3, 2)):
                    m.bar(vec(s * (W + 0.02), BED - 0.12, z), vec(s * (W + 0.03), BED + 0.58, z), 0.045, 0.06, TIMBER, RAW)
                for k, y in enumerate((0.13, 0.32, 0.51)):
                    a_, b_ = vec(s * (W - 0.01), BED + y, Z0), vec(s * (W - 0.01), BED + y, Z1)
                    if s < 0 and k == 2:                                   # one rail has let go
                        b_ = vec(s * (W + 0.10), BED - 0.20, Z1 + 0.10)
                    m.bar(a_, b_, 0.022, 0.115, PLANK, RAW)
            for y in (0.13, 0.32, 0.51, 0.70):                             # behind the cab
                m.bar(vec(-W, BED + y, Z0 + 0.03), vec(W, BED + y, Z0 + 0.03), 0.022, 0.115, PLANK, RAW)
            for x in (-0.5, 0.5):
                m.bar(vec(x, BED - 0.05, Z0 + 0.055), vec(x, BED + 0.78, Z0 + 0.055), 0.05, 0.045, TIMBER, RAW)
            with m.pose(rot(X, np.radians(-14)), vec(0, BED - 0.03, Z1 - 0.02)):
                for y in (-0.10, -0.29, -0.48):
                    m.bar(vec(-W, y, 0), vec(W, y, 0), 0.022, 0.115, PLANK, RAW, up=UP)
                for x in (-0.6, 0.6):
                    m.bar(vec(x, 0.0, -0.022), vec(x, -0.56, -0.022), 0.05, 0.022, TIMBER, RAW)
        # what they were taking away
        h = BED + 0.002
        drawers(m, vec(-0.34, h, -0.90), rot(UP, np.pi + 0.06))
        bedding(m, vec(-0.32, h + 0.82, -0.90), 0.165, 0.86, rot(UP, 0.10))
        trunk(m, vec(0.46, h, -1.12), (0.86, 0.40, 0.50), rot(UP, 1.54))
        wooden_horse(m, vec(0.46, h + 0.505, -1.20), rot(UP, 2.5))
        suitcase(m, vec(-0.52, h, -1.52), (0.62, 0.20, 0.44), rot(UP, 0.2), C_BROWN)
        suitcase(m, vec(-0.50, h + 0.205, -1.50), (0.52, 0.17, 0.38), rot(UP, -0.12), C_GREEN)
        suitcase(m, vec(0.62, h, -1.86), (0.56, 0.42, 0.16), rot(UP, 1.45), C_RED)
        chair(m, vec(0.10, h, -1.90), rot(UP, 2.7), RAW)
        chair(m, vec(-0.52, h + 0.25, -1.80), rot(UP, 0.14) @ rot(X, -np.pi / 2), SAFFRON)
        floor_lamp(m, vec(0.05, h, -1.35))
        if m.level < 2:
            m.lathe(vec(-0.05, h, -2.22), [(0.16, 0.0), (0.20, 0.10), (0.225, 0.20), (0.235, 0.205), (0.215, 0.20), (0.19, 0.10), (0.15, 0.015), (0.0, 0.012)], ENAMEL, C_GREY, m.pick(14, 8, 6))
        if m.level == 0:                                                   # the rope that held it all
            for pts in ([(-0.92, 0.30, -0.84), (-0.80, 0.84, -0.86), (-0.77, 1.10, -0.88), (-0.70, 1.162, -0.90), (-0.30, 1.162, -0.92), (0.06, 1.155, -0.93), (0.13, 1.08, -0.94), (0.22, 0.54, -1.00), (0.46, 0.512, -1.04), (0.72, 0.42, -1.06), (0.93, 0.14, -1.08)],
                        [(-0.92, 0.30, -1.58), (-0.76, 0.385, -1.55), (-0.26, 0.385, -1.52), (-0.18, 0.10, -1.55), (0.10, 0.015, -1.62), (0.42, 0.015, -1.66)]):
                m.rod(bend([vec(p[0], h + p[1], p[2]) for p in pts], 0.03, 2), 0.010, TRIM, C_STRAW, 4)
        m.seed("fern", vec(0.05, h, -1.62), UP, 1.0)
        m.seed("grass", vec(-0.75, h, -1.95), UP, 1.0)
        m.seed("moss", vec(0.70, h, -2.15), UP, 1.0)
        m.seed("moss", vec(-0.34, h + 0.82, -0.72), UP, 0.6)
        m.seed("flower", vec(0.35, h, -2.25), UP, 0.8)
        m.seed("vine", vec(-W - 0.04, BED + 0.55, -1.30), -X, 1.0)

        # -- the cab
        if m.level < 2:
            floor = Polygon([(-0.62, -0.44), (0.62, -0.44), (0.64, 0.50), (0.56, 0.84), (-0.56, 0.84), (-0.64, 0.50)])
            with m.piece(moss=0.9):
                m.plate(shapely.transform(floor, lambda q: q * [1, -1]), vec(0, SILL + 0.012, 0), X, -Z, 0.010, BARE, back=BARE, tint=C_BLACK, bevel=0.0, chips=0.0, solid=False, vs=(-0.4, 0.0), us=(-0.3, 0.3))
            m.plate(Polygon([(-0.55, 0.41), (0.55, 0.41), (0.60, 0.72), (0.52, 1.02), (0.32, 1.09), (-0.32, 1.09), (-0.52, 1.02), (-0.60, 0.72)]), vec(0, 0, 0.86), X, UP, 0.012, BARE, back=BARE, tint=C_BLACK, bevel=0.0, chips=0.0, solid=False)
            with m.piece(moss=1.0):
                m.cushion(vec(0, 0.72, -0.05), (1.16, 0.18, 0.50), tint=C_BROWN, sag=0.035, n=4)
                m.cushion(vec(0, 1.02, -0.36), (1.16, 0.52, 0.12), rot(X, np.radians(-10)), tint=C_BROWN, sag=0.0, n=3)
                m.box(vec(0, 0.53, -0.08), (1.10, 0.22, 0.44), BARE, C_BLACK, wear=0.7)
            m.seed("fern", vec(-0.30, 0.82, -0.05), UP, 0.9)
            m.seed("moss", vec(0.28, 0.82, -0.05), UP, 0.7)
            dash = np.array([[0.0, 0.84], [0.055, 0.86], [0.065, 0.94], [0.055, 1.05], [-0.02, 1.085]])
            u = np.linspace(-0.56, 0.56, m.pick(5, 3, 2))
            P = np.stack([np.broadcast_to(u[:, None], (len(u), 5)), np.broadcast_to(dash[None, :, 1], (len(u), 5)), np.broadcast_to(0.80 - dash[None, :, 0], (len(u), 5))], -1)
            m.skin(P, COAT, MAIN, wear=0.4, flip=True)
            if m.level == 0:
                for x, r in ((0.31, 0.055), (0.16, 0.040)):
                    m.lathe(vec(x, 0.955, 0.735), [(r, 0.0), (r * 1.1, 0.010), (r * 0.98, 0.016)], CHROME, 0, 9, -Z)
                    m.lathe(vec(x, 0.955, 0.735), [(r, 0.006), (0.0, 0.007)], ENAMEL, C_CREAM, 9, -Z)
                m.rod(bend([vec(0.03, 0.42, 0.45), vec(0.03, 0.60, 0.45), vec(0.06, 0.84, 0.30)], 0.05, 3), 0.010, CHROME, 0, 4)
                m.lathe(vec(0.06, 0.835, 0.302), [(0.012, 0.0), (0.024, 0.018), (0.018, 0.036), (0.0, 0.044)], ENAMEL, C_BLACK, 7)
            steering(m, vec(0.31, 1.06, 0.52), unit(vec(0, 0.70, -0.70)), 0.205)
        if m.level == 0:
            with m.piece(moss=0.8):
                m.box(vec(0, 0.68, 1.30), (0.26, 0.34, 0.58), BARE, C_BLACK, wear=0.8)
                m.box(vec(0, 0.885, 1.30), (0.19, 0.08, 0.52), BARE, C_GREY, wear=0.8)
                m.lathe(vec(0.03, 0.92, 1.38), [(0.08, 0.0), (0.10, 0.02), (0.10, 0.08), (0.0, 0.10)], BARE, C_BLACK, 9)
            m.seed("grass", vec(-0.24, 0.70, 1.30), UP, 0.9)
            m.seed("fern", vec(0.26, 0.70, 1.18), UP, 0.8)
        for q in ((0.0, 1.35), (0.18, 1.6), (-0.2, 1.0), (0.1, 0.1), (-0.25, -0.2)):
            p, _, _, n = core.at(core.view([q], "xz", 1, False))
            m.seed("moss", p[0], n[0], 0.8)
        HINGE = vec(0.735, 0.7, -0.370)
        m.hinge(DOOR_L, HINGE, UP, 0.35, 1.15, 0.85, 0.08)
        m.hinge(DOOR_R, HINGE * [-1, 1, 1], UP, -1.10, -0.20, 0.55, 0.10)
        m.hinge(HOOD_L, vec(0, 1.12, 0.86), unit(vec(0, -0.08, 1)), 0.75, 1.25, 0.25, 0.14)
        m.hinge(HOOD_R, vec(0, 1.12, 0.86), unit(vec(0, -0.08, 1)), -1.25, -0.75, 0.18, 0.14)
        m.hinge(BUMP_F, vec(0.70, 0.47, 1.95), Z, 0.02, 0.15, 0.45, 0.10)
        m.hinge(LAMP_L, vec(0.60, 0.86, 1.60), X, 0.25, 0.7, 0.20, 0.10)
        m.hinge(LAMP_R, vec(-0.60, 0.86, 1.60), X, 0.25, 0.7, 0.20, 0.18)
        b = m.block
        b(-0.80, 0.15, -0.50, 0.80, 1.05, 1.95)
        b(-0.62, 1.05, -0.46, 0.62, 1.66, 0.50)
        b(-0.92, 0.15, Z1, 0.92, BED, Z0)
        for s in (-1, 1):
            x0, x1 = sorted((s * 0.86, s * 0.93))
            b(x0, BED, Z1, x1, BED + 0.56, Z0)
        b(-0.82, BED, -1.14, 0.16, BED + 0.98, -0.66)
        b(0.20, BED, -1.56, 0.72, BED + 0.52, -0.68)
        b(-0.84, BED, -1.75, -0.20, BED + 0.37, -1.28)
    if m.level < 2:
        for s in (-1, 1):
            m.bar(vec(s * 0.36, 0.50, -2.30), vec(s * 0.36, 0.34, 1.80), 0.055, 0.10, BARE, C_BLACK, wear=0.7)
        for z in (AX_F, AX_B):
            m.rod([vec(-0.70, HUB, z), vec(0.70, HUB, z)], 0.036, BARE, C_BLACK, 5)
        if m.level == 0:                                                   # leaf springs
            for s in (-1, 1):
                z = np.linspace(-0.45, 0.45, 5)
                m.ribbon(np.stack([0 * z + s * 0.44, 0.34 + (z / 0.45) ** 2 * 0.10, AX_B + z], 1), np.tile(UP, (5, 1)), 0.06, BARE, C_BLACK, 0.7)
    for i, (x, z, a_, w) in enumerate(((1, AX_F, -11.0, 0.155), (-1, AX_F, -11.0, 0.155), (1, AX_B, 0.0, 0.165), (-1, AX_B, 0.0, 0.165))):
        ax = rot(UP, np.radians(a_)) @ vec(x, 0, 0)
        c = vec(x * 0.71, HUB, z)
        m.tyre(c, ax, RR, w, 0.75)
        m.disc(c + ax * 0.034, ax, RR * 0.66, COAT, SECOND, CAP_A if i % 3 else CAP_B)
    m.hinge(CAP_A, vec(0, 0, 0), UP, 0, 0, 0.0, 0.25)
    m.hinge(CAP_B, vec(0, 0, 0), UP, 0, 0, 0.0, 0.55)
    for i in range(12):
        a_ = TAU * i / 12
        m.seed("grass", vec(np.cos(a_) * 1.05, 0.0, np.sin(a_) * 2.3 - 0.15), UP, 1.0)
    m.meta["size"] = vec(1.88, 2.1, 4.55)
    m.export(out, "epave_camionnette", 24)


# ---------------------------------------------------------------- the sidecar

def spoked(m, c, axis, r, w=0.085, part=FIXED, flat=0.5):
    """Motorcycle wheel, its tyre flat, a few spokes gone."""
    ax = unit(axis)
    c = np.asarray(c, float)
    e1 = unit(UP - ax * ax[1])
    e2 = np.cross(ax, e1)
    m.tyre(c, ax, r, w, flat, rim=0.80)
    s = m.pick(18, 10, 7)
    m.lathe(c, [(r * 0.82, -w * 0.32), (r * 0.76, -w * 0.18), (r * 0.755, w * 0.18), (r * 0.82, w * 0.32)][:: m.pick(1, 1, 3)], CHROME, 0, s, ax)
    m.lathe(c, [(0.0, -0.055), (0.052, -0.052), (0.058, -0.02), (0.058, 0.02), (0.052, 0.052), (0.0, 0.055)][:: m.pick(1, 1, 5) if m.level < 2 else 1], BARE, C_GREY, m.pick(9, 6, 4), ax)
    if m.level < 2:
        n = m.pick(16, 8, 0)
        for k in range(n):
            if k in (5, 11) and m.level == 0:
                continue
            t, q = TAU * k / n, TAU * (k / n + (0.055 if k % 2 else -0.055))
            z = 0.040 * (1 if k % 2 else -1)
            m.rod([c + ax * z + (np.cos(q) * e1 + np.sin(q) * e2) * 0.052, c + (np.cos(t) * e1 + np.sin(t) * e2) * r * 0.775], m.pick(0.0026, 0.004, 0.004), CHROME, 0, 3)


def fender(m, c, axis, r, t0, t1, w, tint=SECOND):
    """Rolled strip over a wheel; angles from the front, going up."""
    ax = unit(axis)
    fwd = unit(np.cross(ax, UP)) * np.sign(np.cross(ax, UP)[2])
    t = np.linspace(np.radians(t0), np.radians(t1), m.pick(12, 7, 4))
    v = np.array([[-0.5, -0.022], [-0.36, 0.004], [0.0, 0.016], [0.36, 0.004], [0.5, -0.022]])[m.pick(slice(None), [0, 2, 4], [0, 4])]
    rr = r + v[None, :, 1]
    P = np.asarray(c, float) + ax * (v[None, :, 0] * w)[..., None] + fwd * (np.cos(t)[:, None] * rr)[..., None] + UP * (np.sin(t)[:, None] * rr)[..., None]
    with m.piece(moss=0.55):
        m.skin(P, COAT, tint, wear=0.55, flip=True)


def moto(out, level):
    m = Wreck(871, level)
    BX, CX, RR, HUB = 0.40, -0.50, 0.335, 0.305
    lean = rot(Z, np.radians(3.0))
    # -- the motorcycle
    with m.pose(lean, vec(BX, 0, 0) - lean @ vec(0, 0, 0)):
        back_, front_ = vec(0, HUB, -0.66), vec(0, HUB, 0.74)
        head, rake = vec(0, 0.86, 0.43), unit(vec(0, 0.86, -0.42))
        spoked(m, back_, X, RR)
        fender(m, back_, X, RR + 0.045, 15, 185, 0.15)
        tube = m.pick(0.017, 0.020, 0.028)
        k = m.pick(6, 4, 3)
        m.rod(bend([head - rake * 0.08, vec(0, 0.24, 0.27), vec(0, 0.20, -0.22), vec(0, 0.60, -0.27)], 0.09, m.pick(3, 2, 2)), tube, COAT, MAIN, k)
        m.rod([head + rake * 0.02, vec(0, 0.80, 0.05), vec(0, 0.60, -0.27)], tube, COAT, MAIN, k)
        for s in (-1, 1):
            m.rod([vec(0, 0.60, -0.27), vec(s * 0.075, HUB, -0.66)], tube * 0.7, COAT, MAIN, k)
            m.rod([vec(0, 0.22, -0.22), vec(s * 0.075, HUB, -0.66)], tube * 0.7, COAT, MAIN, k)
        with m.piece(moss=0.55):                                           # tank, two tones
            m.cushion(vec(0, 0.775, 0.13), (0.235, 0.225, 0.54), rot(X, 0.06), layer=COAT, tint=MAIN, soft=0.92, worn=0.35, sag=0.0, n=5)
        for s in (-1, 1):
            m.lathe(vec(s * 0.100, 0.775, 0.15), [(0.070, 0.0), (0.066, 0.016), (0.0, 0.020)], COAT, SECOND, m.pick(10, 6, 4), X * s)
        m.lathe(vec(0, 0.875, 0.20), [(0.032, 0.0), (0.034, 0.020), (0.0, 0.026)], CHROME, 0, m.pick(9, 6, 4))
        # engine: one upright cylinder with its fins
        with m.piece(moss=0.3):
            m.lathe(vec(-0.085, 0.31, 0.06), [(0.0, 0.0), (0.125, 0.0), (0.140, 0.02), (0.140, 0.15), (0.125, 0.17), (0.0, 0.17)], BARE, C_GREY, m.pick(14, 8, 5), X)
            m.box(vec(0, 0.29, -0.17), (0.14, 0.20, 0.22), BARE, C_GREY, wear=0.6)
            up_ = unit(vec(0, 1, 0.16))
            fins = m.pick(8, 3, 1)
            prof = [(0.05, 0.10)] + [q for i in range(fins) for q in ((0.088 - 0.002 * i, 0.12 + i * 0.030), (0.088 - 0.002 * i, 0.128 + i * 0.030), (0.052, 0.134 + i * 0.030))] + [(0.055, 0.13 + fins * 0.030), (0.0, 0.14 + fins * 0.030)]
            m.lathe(vec(0, 0.31, 0.06), prof if m.level == 0 else [(0.085, 0.10), (0.080, 0.36), (0.0, 0.38)], BARE, C_BLACK, m.pick(10, 7, 5), up_)
        m.rod(bend([vec(0.03, 0.60, 0.14), vec(0.07, 0.60, 0.26), vec(0.11, 0.24, 0.24), vec(0.12, 0.22, -0.30)], 0.09, m.pick(3, 2, 1)), 0.020, CHROME, 0, m.pick(6, 4, 3))
        m.lathe(vec(0.125, 0.225, -0.22), [(0.020, 0.0), (0.042, 0.06), (0.044, 0.46), (0.018, 0.56)], CHROME, 0, m.pick(9, 6, 4), unit(vec(0.02, 0.10, -1)))
        m.lathe(vec(-0.09, 0.36, 0.0), [(0.0, -0.035), (0.075, -0.03), (0.085, 0.0)], COAT, MAIN, m.pick(10, 6, 4), X)
        # saddle on its springs
        with m.piece(moss=0.9):
            m.cushion(vec(0, 0.735, -0.34), (0.27, 0.075, 0.22), rot(X, -0.05), tint=C_BROWN, soft=0.85, sag=0.012, n=4)
            m.cushion(vec(0, 0.735, -0.20), (0.12, 0.055, 0.22), rot(X, 0.10), tint=C_BROWN, soft=0.85, sag=0.0, n=2)
        if m.level == 0:
            for s in (-1, 1):
                t = np.linspace(0, TAU * 3, 16)
                m.rod(np.stack([s * 0.085 + np.cos(t) * 0.022, 0.62 + t / t[-1] * 0.085, -0.40 + np.sin(t) * 0.022], 1), 0.005, CHROME, 0, 3)
            m.rod([vec(0.05, 0.30, -0.10), vec(0.17, 0.27, -0.10)], 0.012, RUBBER, C_BLACK, 5)
            m.rod(bend([vec(-0.10, 0.36, -0.12), vec(-0.13, 0.52, -0.18), vec(-0.20, 0.54, -0.18)], 0.02, 2), 0.009, CHROME, 0, 4)
            m.lathe(vec(0, 0.62, -0.905), [(0.030, 0.010), (0.034, 0.0), (0.024, -0.03), (0.0, -0.04)], LAMP, C_RED, 8, unit(vec(0, 0.5, -0.85)))
        for s in (-1, 1):                                                  # carrier over the back wheel
            m.rod([vec(s * 0.09, 0.74, -0.46), vec(s * 0.10, 0.73, -0.96), vec(0, 0.73, -0.98)], 0.008, CHROME, 0, 3)
        suitcase(m, vec(0, 0.74, -0.74), (0.44, 0.15, 0.30), rot(UP, 0.10), C_BROWN, 2)
        # fork, front wheel, bars, lamp: they turn together
        with m.piece(EXTRA_A):
            spoked(m, front_, X, RR)
            fender(m, front_, X, RR + 0.045, -10, 160, 0.14)
            top = head + rake * 0.06
            for s in (-1, 1):
                m.rod([front_ + X * s * 0.075, vec(s * 0.080, 0.62, 0.62), top + vec(s * 0.075, 0, 0.055)], m.pick(0.013, 0.016, 0.02), COAT, MAIN, m.pick(5, 3, 3))
                m.rod([front_ + X * s * 0.075, front_ + vec(s * 0.075, 0.25, -0.02), front_ + vec(0, 0.375, 0.02)], 0.007, CHROME, 0, 3)
            m.rod([head - rake * 0.10, top + rake * 0.03], 0.026, COAT, MAIN, m.pick(7, 4, 3))
            if m.level == 0:
                t = np.linspace(0, TAU * 4, 22)
                q = head + vec(0, -0.10, 0.10)
                m.rod(np.stack([np.cos(t) * 0.024, q[1] + t / t[-1] * 0.15, q[2] - t / t[-1] * 0.06 + np.sin(t) * 0.024], 1), 0.006, CHROME, 0, 3)
            bars = bend([vec(-0.38, 0.965, 0.20), vec(-0.24, 1.02, 0.36), vec(-0.05, 0.945, 0.40), vec(0.05, 0.945, 0.40), vec(0.24, 1.02, 0.36), vec(0.38, 0.965, 0.20)], 0.06, m.pick(3, 2, 1))
            m.rod(bars, m.pick(0.012, 0.014, 0.02), CHROME, 0, m.pick(5, 3, 3))
            if m.level < 2:
                for s in (-1, 1):
                    e, d = vec(s * 0.38, 0.965, 0.20), unit(vec(s * 0.14, -0.055, -0.16))
                    m.rod([e - d * 0.11, e + d * 0.012], 0.019, RUBBER, C_BLACK, m.pick(6, 4, 3))
                    if m.level == 0:
                        m.rod([e - d * 0.12 + UP * 0.01, e - d * 0.08 + vec(0, 0.0, 0.05), e + d * 0.02 + vec(0, -0.01, 0.055)], 0.005, CHROME, 0, 3)
            lamp(m, vec(0, 0.88, 0.60), 0.098, FIXED if m.level > 1 else EXTRA_A, unit(vec(0, -0.06, 1)), 0.15, MAIN)
        m.hinge(EXTRA_A, head, rake, -0.42, 0.42, 1.0)
        m.seed("moss", vec(0, 0.89, 0.05), UP, 0.4)
        m.seed("moss", vec(0, 0.78, -0.34), UP, 0.4)
        m.seed("grass", vec(0.0, 0.25, -0.05), UP, 0.7)

    # -- the car: a small boat of sheet metal
    side = Shape([(0.99, 0.42), (0.86, 0.555), (0.52, 0.685), (0.12, 0.755), (-0.35, 0.765), (-0.72, 0.655), (-0.97, 0.46), (-0.90, 0.32), (-0.4, 0.235), (0.5, 0.235), (0.88, 0.31)], 6)
    front = Shape([(0.0, 0.215), (0.17, 0.225), (0.265, 0.34), (0.285, 0.50), (0.245, 0.665), (0.145, 0.76), (0.0, 0.79)], 5, True)
    plan = Shape([(0.0, 1.01), (0.10, 0.93), (0.20, 0.68), (0.268, 0.25), (0.285, -0.2), (0.235, -0.65), (0.12, -0.92), (0.0, -0.985)], 5, True)
    F = lambda p: smax(smax(side(p[:, 2], p[:, 1]), front(p[:, 0], p[:, 1]), 0.06), plan(p[:, 0], p[:, 2]), 0.06)
    boat = Hull(F, (0, 0.50, 0), Z, UP, -0.72, 0.72, 0.26, 1.6)
    with m.pose(tilt(-1.5, 2.0, 1.5), vec(CX, -0.02, 0.02)):
        e = np.pi * boat.R
        skin_ = rect(boat.a0, -e, boat.a1, e)
        t = np.linspace(0, TAU, 28, endpoint=False)
        hole = boat.poly(np.stack([np.cos(t) * 0.195, -0.17 + np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.8 * 0.30], 1), "xz")
        low = boat.region(lambda p: 0.47 - p[:, 1], m.pick(0.03, 0.05, 0.09))
        for g, tint in ((skin_.difference(hole).difference(low), MAIN), (skin_.difference(hole).intersection(low), SECOND)):
            for q in _polys(g):
                if q.area > 0.003:
                    m.panel_of(boat, q, COAT, tint, t=0.014, du=0.12, dv=0.085, rust=0.55, bevel=0.0, slim=0.004, hidden=q.boundary.difference(hole.buffer(0.02)))
        q = boat.at(np.asarray(hole.exterior.simplify(m.pick(0.004, 0.012, 0.03)).coords), -0.004)[0]
        m.rod(q, m.pick(0.016, 0.018, 0.02), SEAT, C_BROWN, m.pick(5, 3, 3))                                      # leather roll
        if m.level < 2:
            z = np.linspace(0.93, -0.90, m.pick(14, 7, 3))
            for s, pl in ((1, "zy"), (-1, "ZY")):
                m.rod(boat.at(boat.view(np.stack([z, 0 * z + 0.47], 1), pl, 9, False), -0.003)[0], 0.007, CHROME, 0, 3)
            with m.piece(moss=1.0):
                m.cushion(vec(0, 0.36, -0.20), (0.42, 0.12, 0.40), tint=C_RED, sag=0.02, n=3)
                m.cushion(vec(0, 0.535, -0.385), (0.36, 0.34, 0.10), rot(X, -0.20), tint=C_RED, sag=0.0, n=3)
            m.plate(rect(-0.20, -0.62, 0.20, 0.55), vec(0, 0.262, 0), X, -Z, 0.01, BARE, tint=C_BLACK, bevel=0.0, chips=0.0, solid=False)
        if m.level == 0:
            # low windscreen, half of it left
            u = np.linspace(-0.20, 0.20, 9)
            base = np.stack([u, 0.752 - 0.10 * (u / 0.20) ** 2 * 0.55, 0.175 - 0.10 * (u / 0.2) ** 2], 1)
            rise = np.sqrt(np.maximum(1 - (u / 0.205) ** 4, 0))[:, None] * (UP * 0.19 - Z * 0.075)
            m.rod(np.concatenate([base[:1], (base + rise)[1:-1], base[-1:]]), 0.006, CHROME, 0, 4)
            with m.on("glass"):
                f = np.array([1.0, 1.0, 0.92, 0.55, 0.62, 0.30, 0.18, 0.10, 0.0])[:, None]
                m.skin(np.stack([base, base + rise * f], 1), 0)
            # what the passenger left on the seat: a helmet and its goggles
            with m.pose(rot(UP, 0.5) @ rot(X, -0.2), vec(0.06, 0.425, -0.19)):
                m.lathe(vec(0, 0, 0), [(0.105, 0.0), (0.112, 0.05), (0.095, 0.11), (0.050, 0.145), (0.0, 0.155)], SEAT, C_BROWN, 10)
                for s in (-1, 1):
                    m.lathe(vec(s * 0.042, 0.075, 0.098), [(0.036, 0.0), (0.038, 0.020), (0.030, 0.024)], CHROME, 0, 9, unit(vec(s * 0.35, 0.2, 1)))
                    m.lathe(vec(s * 0.042, 0.075, 0.098), [(0.032, 0.016), (0.0, 0.020)], LAMP, 0, 9, unit(vec(s * 0.35, 0.2, 1)))
            p, _, _, n = boat.at(boat.view([(0.0, 0.62)], "xz", 1, False))
            m.lathe(p[0], [(0.020, 0.0), (0.008, 0.02), (0.018, 0.045), (0.0, 0.055)], CHROME, 0, 7, n[0])
        lamp(m, vec(-0.22, 0.60, 0.70), 0.055, EXTRA_B, unit(vec(-0.03, 0.0, 1)), 0.10, SECOND)
        m.hinge(EXTRA_B, vec(-0.20, 0.58, 0.64), UP, -0.9, 0.9, 0.4, 0.3)
        m.seed("fern", vec(0, 0.44, -0.05), UP, 0.8)
        m.seed("moss", vec(-0.1, 0.45, -0.3), UP, 0.5)
        p, _, _, n = boat.at(boat.view([(0.0, 0.45)], "xz", 1, False))
        m.seed("moss", p[0], n[0], 0.6)
    # its frame and its wheel
    wx = CX - 0.44
    spoked(m, vec(wx, HUB, -0.16), -X, RR)
    fender(m, vec(wx, HUB, -0.16), X, RR + 0.05, 5, 175, 0.17, MAIN)
    k = m.pick(5, 3, 3)
    for z in (0.42, -0.56):
        m.rod([vec(BX - 0.02, 0.26, z * 0.6), vec(CX + 0.20, 0.20, z), vec(CX - 0.20, 0.20, z)], m.pick(0.017, 0.02, 0.025), BARE, C_BLACK, k)
    if m.level < 2:
        for s in (-1, 1):
            m.rod(bend([vec(CX + s * 0.20, 0.36, 0.80), vec(CX + s * 0.20, 0.20, 0.60), vec(CX + s * 0.20, 0.20, -0.85)], 0.08, 2), 0.016, BARE, C_BLACK, k)
        m.rod([vec(wx + 0.02, HUB, -0.16), vec(CX - 0.20, 0.20, -0.16)], 0.018, BARE, C_BLACK, k)
        m.rod([vec(BX - 0.02, 0.58, 0.22), vec(CX + 0.22, 0.24, 0.40)], 0.013, BARE, C_BLACK, k)
    for i in range(9):
        a_ = TAU * i / 9
        m.seed("grass", vec(-0.1 + np.cos(a_) * 1.0, 0.0, np.sin(a_) * 1.25), UP, 0.9)
    m.block(CX - 0.27, 0.10, -0.90, CX + 0.27, 0.72, 0.88)
    m.block(BX - 0.13, 0.05, -0.95, BX + 0.13, 0.78, 1.0)
    m.block(wx - 0.08, 0.0, -0.50, wx + 0.08, 0.66, 0.18)
    m.meta["size"] = vec(1.75, 1.1, 2.1)
    m.meta["low_line"] = 0.42
    m.export(out, "epave_moto", 24)


MODELS = {"epave_berline": three(berline), "epave_autobus": three(autobus), "epave_camionnette": three(camionnette), "epave_moto": three(moto)}

if __name__ == "__main__":
    run(MODELS)
