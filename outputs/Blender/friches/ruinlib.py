"""Geometry kit for the ruins of Les Friches: plates with fractured edges, bars, rods, rubble.

Every wall, floor and roof is a polygon cut by a noisy collapse field, then extruded with a
worn bevel on the clean edges and a rough section on the broken ones.  Vertex colours carry
r = material layer, g = ambient occlusion, b = wear, a = palette index (see concrete.gdshader).

Needs numpy, shapely, contourpy, mapbox_earcut and embreex (pip install in a scratch venv).
"""
import json
import struct
from contextlib import contextmanager
from pathlib import Path

import contourpy
import mapbox_earcut as earcut
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import MultiPolygon, Polygon, box as rect

# Material layers, in the order of tex/walls/.
(CONCRETE, CRACKED, RENDER, PLASTER, SECTION, ASHLAR, WALLPAPER, PEELING, TILES, FLOOR, RUST,
 SHUTTER, PLANKS, SLATE, RUBBLE, MOSS, GRIME, BRICK, DRIPS) = range(19)

UP = np.array([0.0, 1.0, 0.0])


def vec(*a):
    return np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


# ---------------------------------------------------------------- noise

def _hash(i, j, k, seed):
    h = (i * 374761393 + j * 668265263 + k * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFFFF) / 0xFFFFFF


def noise(p, seed=0):
    """Smooth value noise in [-1, 1] at points p (N, 3)."""
    p = np.asarray(p, float)
    i = np.floor(p).astype(np.int64)
    f = p - i
    u = f * f * (3 - 2 * f)
    out = 0.0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = ((u[..., 0] if a else 1 - u[..., 0]) * (u[..., 1] if b else 1 - u[..., 1])
                     * (u[..., 2] if c else 1 - u[..., 2]))
                out = out + w * _hash(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c, seed)
    return out * 2 - 1


def fbm(p, seed=0, octaves=3):
    s, a, t = 0.0, 1.0, 0.0
    for o in range(octaves):
        s = s + a * noise(np.asarray(p) * 2.03 ** o + 7.7 * o, seed + o)
        t += a
        a *= 0.5
    return s / t


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- collapse field

class Collapse:
    """Signed field: positive where the building still stands."""

    def __init__(self, seed=0):
        self.ops = []
        self.seed = seed

    def add(self, fn):
        self.ops.append(fn)
        return self

    def slope(self, direction, start, end, top, low, power=1.0, rough=1.2):
        """Standing height falls from `top` to `low` between start and end along `direction`."""
        d = unit(np.array([direction[0], 0, direction[1]], float))
        s = self.seed + len(self.ops) * 17

        def fn(p):
            t = np.clip((p @ d - start) / (end - start), 0, 1) ** power
            h = top + (low - top) * t
            h = h + noise(np.stack([p[:, 0] * 0.28, p[:, 2] * 0.28, p[:, 0] * 0], 1), s) * rough
            return (h - p[:, 1]) * 0.8
        return self.add(fn)

    def bite(self, center, radii, rough=0.25):
        c, r = np.asarray(center, float), np.asarray(radii, float)
        s = self.seed + len(self.ops) * 31

        def fn(p):
            q = (p - c) / r
            return (np.linalg.norm(q, axis=1) - 1 + noise(p * 0.55, s) * rough) * r.min()
        return self.add(fn)

    def cut(self, point, normal, rough=1.0):
        """Everything on the side of `normal` is gone."""
        n, o = unit(normal), np.asarray(point, float)
        s = self.seed + len(self.ops) * 13
        return self.add(lambda p: (o - p) @ n + noise(p * 0.35, s) * rough)

    def __call__(self, p, bias=0.0, jag=1.0):
        p = np.atleast_2d(np.asarray(p, float))
        if not self.ops:
            return np.full(len(p), 9.0)
        v = np.min([f(p) for f in self.ops], axis=0)
        v = v + (noise(p * 1.1, self.seed + 5) * 0.35 + noise(p * 3.1, self.seed + 6) * 0.14) * jag
        return v + bias


# ---------------------------------------------------------------- mesh accumulator

class Mesh:
    def __init__(self, seed=1):
        self.rng = np.random.default_rng(seed)
        self.parts = {"wall": [], "glass": [], "fine": []}
        self.target = "wall"   # "fine" while building railings, frames and reinforcement
        self.solid = []        # collision triangles (N, 3, 3)
        self.meta = {}

    @contextmanager
    def fine(self):
        """Everything built inside goes to the detail mesh, drawn only from up close."""
        old, self.target = self.target, "fine"
        yield
        self.target = old

    def add(self, pos, nrm, uv, layer, tris, wear=0.0, tint=0, tan=None, surf=None, occ=1.0):
        pos = np.asarray(pos, float).reshape(-1, 3)
        n = len(pos)
        if n == 0 or len(tris) == 0:
            return
        nrm = np.broadcast_to(np.asarray(nrm, float), (n, 3)).copy()
        if tan is None:
            ref = np.where(np.abs(nrm[:, 1:2]) > 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]])
            tan = np.cross(ref, nrm)
            flat = np.abs(nrm[:, 1]) > 0.9
            tan[flat] = [1.0, 0, 0]
        tan = np.broadcast_to(np.asarray(tan, float), (n, 3)).copy()
        self.parts[surf or self.target].append({
            "pos": pos, "nrm": unit(nrm), "tan": unit(tan),
            "uv": np.asarray(uv, float).reshape(-1, 2) * [1, -1],
            "layer": np.broadcast_to(np.asarray(layer), (n,)).astype(int).copy(),
            "wear": np.broadcast_to(np.asarray(wear, float), (n,)).copy(),
            "tint": np.broadcast_to(np.asarray(tint), (n,)).astype(int).copy(),
            "occ": np.broadcast_to(np.asarray(occ, float), (n,)).copy(),
            "tri": np.asarray(tris, int).reshape(-1, 3)})

    def collide(self, tri_points):
        t = np.asarray(tri_points, float).reshape(-1, 3, 3)
        if len(t):
            self.solid.append(t)

    # ------------------------------------------------------------ simple solids

    def bar(self, a, b, w, h, layer, tint=0, up=UP, caps=True, solid=False, wear=0.25):
        """Square bar from a to b, w wide and h tall (h along `up`)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        length = np.linalg.norm(d)
        if length < 1e-4:
            return
        z = d / length
        up = np.asarray(up, float)
        if abs(z @ unit(up)) > 0.98:
            up = vec(1, 0, 0) if abs(z[0]) < 0.9 else vec(0, 0, 1)
        x = unit(np.cross(up, z))
        y = np.cross(z, x)
        hw, hh = w / 2, h / 2
        off = self.rng.random() * 3
        for n, s, sn, along in ((x, y, hw, hh), (-x, -y, hw, hh), (y, -x, hh, hw), (-y, x, hh, hw)):
            # s spans the face width, z runs along the bar; (s, z, n) right-handed or flipped.
            c = n * sn
            p = [a + c - s * along, a + c + s * along, b + c + s * along, b + c - s * along]
            uv = [[-along, off], [along, off], [along, off + length], [-along, off + length]]
            tri = [[0, 1, 2], [0, 2, 3]]
            if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), n) < 0:
                tri = [[0, 2, 1], [0, 3, 2]]
            self.add(p, n, uv, layer, tri, wear, tint, tan=s)
        if caps:
            for o, n in ((a, -z), (b, z)):
                p = [o - x * hw - y * hh, o + x * hw - y * hh, o + x * hw + y * hh, o - x * hw + y * hh]
                tri = [[0, 1, 2], [0, 2, 3]]
                if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), n) < 0:
                    tri = [[0, 2, 1], [0, 3, 2]]
                self.add(p, n, [[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]], layer, tri, wear, tint, tan=x)
        if solid:
            self.collide_box((a + b) / 2, x, y, z, vec(hw, hh, length / 2))

    def box(self, c, size, layer, tint=0, x=vec(1, 0, 0), y=UP, solid=False, wear=0.2):
        c, x, y = np.asarray(c, float), unit(x), unit(y)
        z = np.cross(x, y)
        self.bar(c - z * size[2] / 2, c + z * size[2] / 2, size[0], size[1], layer, tint, up=y, solid=solid, wear=wear)

    def collide_box(self, c, x, y, z, half):
        s = np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], float)
        p = c + (s * half) @ np.stack([x, y, z])
        f = [[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]]
        self.collide(p[np.array(f)])

    def rod(self, pts, r, layer=RUST, tint=0, sides=4, taper=1.0):
        """Thin tube along a polyline, smooth normals."""
        pts = np.asarray(pts, float)
        n = len(pts)
        d = unit(np.gradient(pts, axis=0))
        ref = vec(0, 1, 0) if abs(d[0][1]) < 0.9 else vec(1, 0, 0)
        x = unit(np.cross(ref, d))
        y = np.cross(d, x)
        a = np.arange(sides) * 2 * np.pi / sides
        rad = r * np.linspace(1, taper, n)[:, None, None]
        nr = np.cos(a)[None, :, None] * x[:, None] + np.sin(a)[None, :, None] * y[:, None]
        p = pts[:, None] + nr * rad
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        uv = np.stack(np.broadcast_arrays(a[None] * r, run[:, None]), -1)
        tri = []
        for i in range(n - 1):
            for k in range(sides):
                q, s = i * sides + k, i * sides + (k + 1) % sides
                tri += [[q, s, s + sides], [q, s + sides, q + sides]]
        self.add(p.reshape(-1, 3), nr.reshape(-1, 3), uv.reshape(-1, 2), layer, tri, 0.4, tint,
                 tan=np.repeat(d, sides, 0))

    def lathe(self, base, profile, layer, tint=0, sides=16, axis=UP, solid=False, squash=1.0):
        """Surface of revolution: profile = [(radius, height), ...] from bottom to top."""
        axis = unit(axis)
        ref = vec(1, 0, 0) if abs(axis[0]) < 0.9 else vec(0, 0, 1)
        x = unit(np.cross(ref, axis))
        z = np.cross(axis, x)
        prof = np.asarray(profile, float)
        a = np.linspace(0, 2 * np.pi, sides + 1)
        ring = np.cos(a)[:, None] * x + np.sin(a)[:, None] * z * squash
        dp = np.gradient(prof, axis=0)
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
        p = np.asarray(base, float) + prof[:, None, 0:1] * ring[None] + prof[:, None, 1:2] * axis
        nn = dp[:, None, 1:2] * ring[None] - dp[:, None, 0:1] * axis
        uv = np.stack(np.broadcast_arrays(a[None] * prof[:, 0].max(), run[:, None]), -1)
        tri = []
        m = sides + 1
        for i in range(len(prof) - 1):
            for k in range(sides):
                q = i * m + k
                tri += [[q, q + m, q + m + 1], [q, q + m + 1, q + 1]]
        tri = np.array(tri)
        pf = p.reshape(-1, 3)
        # Make every triangle face the way of its normals.
        fn = np.cross(pf[tri[:, 1]] - pf[tri[:, 0]], pf[tri[:, 2]] - pf[tri[:, 0]])
        if (fn * nn.reshape(-1, 3)[tri[:, 0]]).sum() < 0:
            tri = tri[:, ::-1]
        self.add(pf, nn.reshape(-1, 3), uv.reshape(-1, 2), layer, tri, 0.2, tint,
                 tan=np.tile(-np.sin(a)[:, None] * x + np.cos(a)[:, None] * z, (len(prof), 1)))
        if solid:
            self.collide(pf[tri])

    def chunk(self, c, size, layer=SECTION, face=None, seed=None, flat=False, solid=False, tint=0):
        """Broken lump: a box cut by random planes, flat-shaded."""
        rng = self.rng if seed is None else np.random.default_rng(seed)
        size = np.asarray(size, float) / 2
        planes = [(unit(vec(*a)), s) for a, s in (((1, 0, 0), size[0]), ((-1, 0, 0), size[0]), ((0, 1, 0), size[1]),
                                                   ((0, -1, 0), size[1]), ((0, 0, 1), size[2]), ((0, 0, -1), size[2]))]
        for _ in range(rng.integers(4, 8)):
            n = unit(rng.normal(size=3))
            planes.append((n, (np.abs(n) @ size) * rng.uniform(0.55, 0.85)))
        q, _ = np.linalg.qr(rng.normal(size=(3, 3)))
        if flat:
            yaw = rng.uniform(0, 2 * np.pi)
            tilt = rng.uniform(-0.35, 0.35, 2)
            q = rot(UP, yaw) @ rot(vec(1, 0, 0), tilt[0]) @ rot(vec(0, 0, 1), tilt[1])
        if np.linalg.det(q) < 0:
            q[:, 0] *= -1
        c = np.asarray(c, float)
        tris = []
        for i, (n, d) in enumerate(planes):
            t = unit(np.cross(n, vec(0.31, 0.87, 0.38)))
            b = np.cross(n, t)
            poly = [n * d + t * s * 9 + b * r * 9 for s, r in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for j, (m, e) in enumerate(planes):
                if j != i:
                    poly = _clip(poly, m, e)
                    if len(poly) < 3:
                        break
            if len(poly) < 3:
                continue
            p = np.array(poly)
            w = p @ q.T + c
            nw = q @ n
            lay = layer if (face is None or i > 5) else face
            uv = np.stack([p @ t, p @ b], 1)
            tri = [[0, k, k + 1] for k in range(1, len(p) - 1)]
            self.add(w, nw, uv, lay, tri, 0.6 if i > 5 else 0.3, tint, tan=q @ t)
            tris.append(w[np.array(tri)])
        if solid and tris:
            self.collide(np.concatenate(tris))

    # ------------------------------------------------------------ plates

    def plate(self, poly, O, U, V, t, front, back=None, rim=None, brk=SECTION, field=None, bias=0.0, jag=1.0,
              us=(), vs=(), bevel=0.02, chips=0.35, front_cell=None, back_cell=None, tint=0, back_tint=None,
              solid=True, warp=None, rebar=0.0, res=0.35, rough=0.05, uv0=(0.0, 0.0), back_face=True, min_area=0.25, occ=1.0, torn=False,
              hidden=None, sealed=None):
        """Extruded polygon (front at depth 0, back at depth t), fractured by `field`.

        front/back: material layer; front_cell/back_cell(u, v) -> (layer, tint) override per cell.
        us/vs: grid lines that split the faces.  hidden/sealed: lines along which the section
        (and for `sealed` the bevel too) is buried in a neighbour and not built.
        Returns the surviving pieces (shapely polygons).
        """
        O, U, V = np.asarray(O, float), np.asarray(U, float), np.asarray(V, float)
        N = np.cross(U, V)
        back = front if back is None else back
        rim = front if rim is None else rim
        back_tint = tint if back_tint is None else back_tint

        def at(uv, depth):
            uv = np.asarray(uv, float).reshape(-1, 2)
            depth = np.broadcast_to(np.asarray(depth, float), (len(uv),))
            if warp is not None:
                return warp(uv, depth)
            p = O + uv[:, :1] * U + uv[:, 1:] * V - depth[:, None] * N
            k = len(uv)
            return p, np.broadcast_to(U, (k, 3)), np.broadcast_to(V, (k, 3)), np.broadcast_to(N, (k, 3))

        cut = None
        if field is not None:
            cut = self._alive(poly, lambda q: field(at(q, t * 0.5)[0], bias, jag), res)
            if cut is not None:
                poly = poly.intersection(cut)
        pieces = [g for g in _polys(poly) if g.area > min_area]
        if torn:
            cut = poly
        us, vs = np.unique(np.round(us, 4)), np.unique(np.round(vs, 4))
        edge_line = cut.boundary if cut is not None else None
        self.fracture = edge_line
        for piece in pieces:
            piece = shapely.geometry.polygon.orient(piece, 1.0)
            inner_rings = []
            for ring in [piece.exterior, *piece.interiors]:
                pts = np.array(ring.coords)[:-1]
                pts, broken = self._weather(pts, edge_line, chips, rough)
                if len(pts) < 3:
                    continue
                e = np.roll(pts, -1, 0) - pts
                el = np.linalg.norm(e, axis=1)
                keep = el > 1e-5
                pts, broken, e, el = pts[keep], broken[keep], e[keep], el[keep]
                e = np.roll(pts, -1, 0) - pts
                el = np.maximum(np.linalg.norm(e, axis=1), 1e-6)
                en = np.stack([e[:, 1], -e[:, 0]], 1) / el[:, None]      # outward normal per edge
                pn = np.roll(en, 1, 0)
                m = en + pn
                m = m / np.maximum((m * m).sum(1, keepdims=True), 0.35) * 2    # limited miter
                c = np.where(broken | np.roll(broken, 1), 0.0, bevel)
                c = np.minimum(c, np.minimum(el, np.roll(el, 1)) * 0.35)
                inset = pts - m * c[:, None]
                depth_c = np.minimum(c, t * 0.3)
                mid = pts - m * np.where(broken | np.roll(broken, 1), self.rng.uniform(-0.5, 1.6, len(pts)) * rough, 0)[:, None]
                # Grid crossings, inserted on the inner and outer rings alike.
                A, I, M, D, B = [], [], [], [], []
                n = len(pts)
                for k in range(n):
                    k2 = (k + 1) % n
                    ts = [0.0]
                    for lines, ax in ((us, 0), (vs, 1)):
                        a0, a1 = inset[k][ax], inset[k2][ax]
                        if abs(a1 - a0) > 1e-6 and len(lines):
                            s = (lines - a0) / (a1 - a0)
                            ts += list(s[(s > 1e-4) & (s < 1 - 1e-4)])
                    for s in sorted(set(np.round(ts, 6))):
                        A.append(pts[k] * (1 - s) + pts[k2] * s)
                        I.append(inset[k] * (1 - s) + inset[k2] * s)
                        M.append(mid[k] * (1 - s) + mid[k2] * s)
                        D.append(depth_c[k] * (1 - s) + depth_c[k2] * s)
                        B.append(broken[k])
                A, I, M, D, B = map(np.array, (A, I, M, D, B))
                inner_rings.append(I)
                self._rim(at, A, I, M, D, B, t, front, rim, brk, tint, front_cell, occ, hidden, sealed)
            if not inner_rings:
                continue
            face = Polygon(inner_rings[0], inner_rings[1:])
            fract = self._fracture_points(piece, edge_line)
            self._face(at, face, 0.0, 1, front, front_cell, tint, us, vs, uv0, fract, occ)
            if back_face:
                self._face(at, face, t, -1, back, back_cell, back_tint, us, vs, uv0, fract, occ)
            if solid:
                self._solid(at, piece, t, us, vs, warp is not None)
            if rebar > 0 and edge_line is not None:
                self._rebar(at, piece, edge_line, t, rebar)
        return pieces

    def _alive(self, poly, fn, res):
        x0, y0, x1, y1 = poly.bounds
        nx = max(3, int((x1 - x0 + 0.8) / res) + 1)
        ny = max(3, int((y1 - y0 + 0.8) / res) + 1)
        x, y = np.linspace(x0 - 0.4, x1 + 0.4, nx), np.linspace(y0 - 0.4, y1 + 0.4, ny)
        gx, gy = np.meshgrid(x, y)
        f = fn(np.stack([gx.ravel(), gy.ravel()], 1)).reshape(gx.shape)
        if f.min() > 0:
            return None
        if f.max() <= 0:
            return Polygon()
        gen = contourpy.contour_generator(x, y, f, fill_type="OuterOffset")
        polys = []
        for pts, off in zip(*gen.filled(0.0, 1e9)):
            rings = [pts[a:b] for a, b in zip(off[:-1], off[1:])]
            if len(rings[0]) >= 4:
                polys.append(Polygon(rings[0], [r for r in rings[1:] if len(r) >= 4 and Polygon(r).area > 0.12]))
        g = shapely.union_all([shapely.make_valid(p) for p in polys])
        return g.simplify(0.05)

    def _weather(self, pts, line, chips, rough):
        """Subdivide broken edges into jagged ones and knock small chips off the clean ones."""
        rng = self.rng
        nxt = np.roll(pts, -1, 0)
        midp = (pts + nxt) / 2
        broken = np.zeros(len(pts), bool)
        if line is not None:
            broken = shapely.distance(shapely.points(midp), line) < 2e-3
        out, flag = [], []
        for a, b, br in zip(pts, nxt, broken):
            out.append(a)
            flag.append(br)
            d = b - a
            length = np.linalg.norm(d)
            if length < 0.02:
                continue
            n = np.array([d[1], -d[0]]) / length
            if br:
                k = int(length / 0.26)
                for i in range(1, k + 1):
                    s = (i + rng.uniform(-0.3, 0.3)) / (k + 1)
                    out.append(a + d * s + n * rng.uniform(-1.0, 1.0) * rough * 1.3)
                    flag.append(True)
            elif chips > 0 and length > 0.7:
                spots = np.sort(rng.uniform(0.04, 0.96, rng.poisson(length * chips))) * length
                last = 0.05
                for s in spots:
                    w = rng.uniform(0.06, 0.22)
                    if s - w / 2 < last or s + w / 2 > length - 0.05:
                        continue
                    dep = w * rng.uniform(0.2, 0.42)
                    last = s + w / 2 + 0.05
                    out += [a + d / length * (s - w / 2), a + d / length * (s - w * 0.12) - n * dep,
                            a + d / length * (s + w * 0.2) - n * dep * 0.7, a + d / length * (s + w / 2)]
                    flag += [True, True, True, False]
        out = np.array(out)
        # Drop near-duplicate points.
        keep = np.linalg.norm(np.roll(out, -1, 0) - out, axis=1) > 0.012
        return out[keep], np.array(flag, bool)[keep]

    def _fracture_points(self, piece, line):
        if line is None:
            return None
        p = piece.boundary.intersection(line.buffer(0.03))
        return None if p.is_empty else p

    def _rim(self, at, A, I, M, D, B, t, front, rim, brk, tint, front_cell, occ, hidden, sealed):
        n = len(A)
        j = (np.arange(n) + 1) % n
        e = A[j] - A
        el = np.maximum(np.linalg.norm(e, axis=1), 1e-9)
        en = np.stack([e[:, 1], -e[:, 0]], 1) / el[:, None]
        # Smooth the side normal across shallow corners and along every fracture.
        prev, nxt = np.roll(en, 1, 0), np.roll(en, -1, 0)
        pb, nb_ = np.roll(B, 1), np.roll(B, -1)
        na = np.where((((prev * en).sum(1) > 0.8) | (pb & B))[:, None], prev + en, en)
        nb = np.where((((nxt * en).sum(1) > 0.8) | (nb_ & B))[:, None], nxt + en, en)
        na = na / np.maximum(np.linalg.norm(na, axis=1, keepdims=True), 0.2)
        nb = nb / np.maximum(np.linalg.norm(nb, axis=1, keepdims=True), 0.2)
        run = np.concatenate([[0], np.cumsum(el)])
        lay_f, tf = np.full(n, front), np.full(n, tint)
        if front_cell is not None:
            got = [front_cell(u, v) for u, v in (I + I[j]) / 2 - en * 0.05]
            lay_f, tf = np.array([g[0] for g in got]), np.array([g[1] for g in got])
        lay_b, ts = np.where(B, brk, rim), np.where(B, 0, tint)
        middle = shapely.points((A + A[j]) / 2)

        def buried(lines):
            return np.zeros(n, bool) if lines is None else shapely.distance(middle, lines) < 3e-3
        shut = buried(sealed)
        deep = ~(shut | buried(hidden))

        def strip(sel, p0, d0, p1, d1, n0, n1, layer, wear, tnt, v0, v1):
            k = np.nonzero(sel)[0]
            if len(k) == 0:
                return
            kj = j[k]
            q = [at(p0[k], d0[k]), at(p0[kj], d0[kj]), at(p1[kj], d1[kj]), at(p1[k], d1[k])]
            side = [na[k], nb[k], nb[k], na[k]]
            w = [n0, n0, n1, n1]
            nrm = [U * h[:, :1] * (1 - x) + V * h[:, 1:] * (1 - x) + N * x for (_, U, V, N), h, x in zip(q, side, w)]
            tang = [U * -h[:, 1:] + V * h[:, :1] for (_, U, V, _), h in zip(q, side)]
            uv = [np.stack([run[k], v0[k]], 1), np.stack([run[k + 1], v0[k]], 1), np.stack([run[k + 1], v1[k]], 1), np.stack([run[k], v1[k]], 1)]
            m = np.arange(len(k))[:, None] * 4
            self.add(np.stack([x[0] for x in q], 1).reshape(-1, 3), np.stack(nrm, 1).reshape(-1, 3), np.stack(uv, 1).reshape(-1, 2),
                     np.repeat(layer[k], 4), np.concatenate([m + [0, 3, 2], m + [0, 2, 1]]), np.repeat(wear[k], 4), np.repeat(tnt[k], 4),
                     tan=np.stack(tang, 1).reshape(-1, 3), occ=occ)

        zero, half, full = np.zeros(n), np.full(n, t * 0.5), np.full(n, t)
        strip(~shut & (np.maximum(D, D[j]) > 1e-4), I, zero, A, D, 1.0, 0.35, lay_f, np.full(n, 0.75), tf, D, zero)
        rough = B & (t > 0.16)
        wear = np.where(B, 1.0, 0.15)
        strip(deep & rough, A, D, M, half, 0.0, 0.0, lay_b, wear, ts, -D, -half)
        strip(deep & rough, M, half, I, full, 0.0, 0.0, lay_b, wear, ts, -half, -full)
        strip(deep & ~rough, A, D, I, full, 0.0, 0.0, lay_b, wear, ts, -D, -full)

    def _face(self, at, face, depth, sign, layer, cell, tint, us, vs, uv0, fract, occ):
        x0, y0, x1, y1 = face.bounds
        gu = np.concatenate([[x0 - 1], us[(us > x0) & (us < x1)], [x1 + 1]])
        gv = np.concatenate([[y0 - 1], vs[(vs > y0) & (vs < y1)], [y1 + 1]])
        if len(gu) == 2 and len(gv) == 2:
            cells = [face]
        else:
            bx, by = np.meshgrid(np.arange(len(gu) - 1), np.arange(len(gv) - 1))
            bx, by = bx.ravel(), by.ravel()
            boxes = shapely.box(gu[bx], gv[by], gu[bx + 1], gv[by + 1])
            valid = face if face.is_valid else shapely.make_valid(face)
            shapely.prepare(valid)
            cells = [c for c in shapely.intersection(boxes, valid)]
        for c in cells:
            for g in _polys(c):
                if g.area < 1e-5:
                    continue
                rings = [np.array(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
                v = np.concatenate(rings)
                tri = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
                if len(tri) == 0:
                    continue
                area = np.cross(np.append(v[tri[:, 1]] - v[tri[:, 0]], np.zeros((len(tri), 1)), 1),
                                np.append(v[tri[:, 2]] - v[tri[:, 0]], np.zeros((len(tri), 1)), 1))[:, 2]
                tri = np.where((area * sign > 0)[:, None], tri, tri[:, ::-1])
                lay, tnt = layer, tint
                if cell is not None:
                    q = g.representative_point()
                    lay, tnt = cell(q.x, q.y)
                wear = np.zeros(len(v))
                if fract is not None:
                    wear = np.clip(1 - shapely.distance(shapely.points(v), fract) / 0.6, 0, 1) * 0.9
                p, U, V, N = at(v, depth)
                self.add(p, N * sign, (v + uv0) * [sign, 1], lay, tri, wear, tnt, tan=U * sign, occ=occ)

    def _solid(self, at, piece, t, us, vs, warped):
        g = piece.simplify(0.07)
        holes = [h for h in g.interiors if Polygon(h).area > 0.3] if g.geom_type == "Polygon" else []
        if g.geom_type != "Polygon" or g.is_empty:
            return
        g = Polygon(g.exterior, holes)
        cells = [g]
        if warped and len(vs):
            x0, y0, x1, y1 = g.bounds
            gv = np.concatenate([[y0 - 1], vs[(vs > y0) & (vs < y1)], [y1 + 1]])
            cells = [c for a, b in zip(gv[:-1], gv[1:]) for c in _polys(g.intersection(rect(x0 - 1, a, x1 + 1, b)))]
        for c in cells:
            rings = [np.array(r.coords)[:-1] for r in [c.exterior, *c.interiors]]
            v = np.concatenate(rings)
            tri = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
            f, b = at(v, 0.0)[0], at(v, t)[0]
            self.collide(f[tri])
            self.collide(b[tri])
            for r in rings:
                k = np.roll(r, -1, 0)
                a0, a1, b0, b1 = at(r, 0.0)[0], at(k, 0.0)[0], at(r, t)[0], at(k, t)[0]
                self.collide(np.stack([a0, a1, b1], 1))
                self.collide(np.stack([a0, b1, b0], 1))

    def _rebar(self, at, piece, line, t, density):
        rng = self.rng
        pc = shapely.centroid(piece)
        for ring in [piece.exterior, *piece.interiors]:
            c = np.array(ring.coords)
            mid = (c[1:] + c[:-1]) / 2
            d = c[1:] - c[:-1]
            length = np.linalg.norm(d, axis=1)
            br = shapely.distance(shapely.points(mid), line) < 2e-3
            for m, e, l, b in zip(mid, d, length, br):
                if not b or l < 1e-3:
                    continue
                for _ in range(rng.poisson(l * density)):
                    n = np.array([e[1], -e[0]]) / l
                    s = m + e * rng.uniform(-0.5, 0.5)
                    p, U, V, N = at([s - n * 0.08], t * rng.uniform(0.3, 0.7))
                    out = unit(U[0] * n[0] + V[0] * n[1])
                    ln = rng.uniform(0.25, 1.0) * (1.6 if rng.random() < 0.15 else 1.0)
                    bend = rng.normal(size=3) * 0.35 + vec(0, -0.55, 0) * rng.random()
                    q = [p[0]]
                    dr = unit(out + rng.normal(size=3) * 0.12)
                    for _s in range(3):
                        q.append(q[-1] + dr * ln / 3)
                        dr = unit(dr + bend * 0.6)
                    with self.fine():
                        self.rod(q, rng.uniform(0.007, 0.012), RUST, 0, 3)

    # ------------------------------------------------------------ rubble

    def heap(self, center, radii, height, layer=RUBBLE, seed=0, step=0.42, power=1.4, field=None, yaw=0.0, sink=0.5):
        """Mound of debris as a height field; returns a height function (local x, z) -> y."""
        cx, cz = center
        rx, rz = radii
        cy, sy = np.cos(yaw), np.sin(yaw)

        def h(x, z):
            dx, dz = np.asarray(x, float) - cx, np.asarray(z, float) - cz
            lx, lz = (dx * cy + dz * sy) / rx, (-dx * sy + dz * cy) / rz
            r = np.sqrt(lx * lx + lz * lz)
            p = np.stack(np.broadcast_arrays(np.asarray(x, float) * 0.35, 0 * dx, np.asarray(z, float) * 0.35), -1).reshape(-1, 3)
            w = noise(p, seed + 3).reshape(np.shape(dx)) * 0.16
            ridge = 1 - 2 * np.abs(noise(p * 2.6, seed + 4))
            fine = (ridge * 0.22 + noise(p * 6.5, seed + 8) * 0.13).reshape(np.shape(dx))
            k = np.clip(1 - r - w, 0, 1) ** power
            blocks = shards(np.asarray(x, float), np.asarray(z, float), 1.25, seed + 11) * 0.42 + shards(np.asarray(x, float), np.asarray(z, float), 0.6, seed + 12) * 0.2
            return k * height + (fine * 0.6 + blocks) * np.clip(k * 6, 0, 1) - sink * (1 - np.clip(k * 9, 0, 1))
        # Where the game scatters loose stones over the heap: denser towards the foot.
        count = int(rx * rz * 11)
        ang, rad = self.rng.uniform(0, 2 * np.pi, count), self.rng.random(count) ** 0.42 * 1.02
        ux, uz = np.cos(ang) * rad * rx, np.sin(ang) * rad * rz
        px, pz = cx + ux * cy - uz * sy, cz + ux * sy + uz * cy
        py = h(px, pz)
        self.meta.setdefault("scree", []).extend([[round(float(a), 2), round(float(max(b, 0.0)), 2), round(float(c), 2)] for a, b, c in zip(px, py, pz)])
        m = max(rx, rz) * 1.2
        n = int(2 * m / step) + 1
        g = np.linspace(-m, m, n)
        gx, gz = np.meshgrid(cx + g, cz + g)
        jit = self.rng.uniform(-0.25, 0.25, (2,) + gx.shape) * step
        gx, gz = gx + jit[0], gz + jit[1]
        y = h(gx, gz)
        p = np.stack([gx, y, gz], -1).reshape(-1, 3)
        q = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)[None]).ravel()
        tri = np.concatenate([np.stack([q, q + n, q + n + 1], 1), np.stack([q, q + n + 1, q + 1], 1)])
        up = y.ravel()[tri].max(1) > -sink * 0.98
        tri = tri[up]
        # Broken faces, not a cloth: every facet is flat and mapped along its own main axis.
        c = p[tri]
        nr = unit(np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]))
        nr *= np.where(nr[:, 1:2] < 0, -1, 1)
        ax = np.abs(nr * [1, 1.15, 1]).argmax(1)
        flat = c.reshape(-1, 3)
        k = np.repeat(ax, 3)
        uv = np.where((k == 1)[:, None], flat[:, [0, 2]] * [1, -1], np.where((k == 0)[:, None], flat[:, [2, 1]], flat[:, [0, 1]]))
        tan = np.where((k == 0)[:, None], vec(0, 0, 1), vec(1, 0, 0))
        nn = np.repeat(nr, 3, 0)
        tan = unit(tan - nn * (tan * nn).sum(1, keepdims=True))
        self.add(flat, nn, uv, layer, np.arange(len(flat)).reshape(-1, 3), 0.5, 0, tan=tan)
        self.collide(p[tri])
        return h

    # ------------------------------------------------------------ output

    def merged(self, surf):
        parts = self.parts[surf]
        if not parts:
            return None
        out, base = {k: [] for k in ("pos", "nrm", "tan", "uv", "layer", "wear", "tint", "occ", "tri")}, 0
        for p in parts:
            for k in out:
                out[k].append(p[k] + base if k == "tri" else p[k])
            base += len(p["pos"])
        return {k: np.concatenate(v) for k, v in out.items()}

    def bake_ao(self, g, tri, rays=40, reach=5.0, ground=True):
        from embreex import rtcore_scene as rtcs
        from embreex.mesh_construction import TriangleMesh
        own = g["pos"][g["tri"]].mean(1)
        if ground:
            e = 80.0
            tri = np.concatenate([tri, [[[-e, 0, -e], [e, 0, e], [e, 0, -e]], [[-e, 0, -e], [-e, 0, e], [e, 0, e]]]])
        scene = rtcs.EmbreeScene()
        TriangleMesh(scene, tri.astype(np.float32))
        n = len(g["pos"])
        rng = np.random.default_rng(3)
        nr, tn = g["nrm"], g["tan"]
        bt = np.cross(nr, tn)
        acc = np.zeros(n)
        o = g["pos"] + nr * 0.04
        # Pull the ray origins slightly inside their own face to avoid leaking past the edges.
        cen = np.zeros((n, 3))
        cnt = np.zeros(n)
        for k in range(3):
            np.add.at(cen, g["tri"][:, k], own)
            np.add.at(cnt, g["tri"][:, k], 1)
        cen /= np.maximum(cnt, 1)[:, None]
        d = cen - g["pos"]
        dl = np.linalg.norm(d, axis=1, keepdims=True)
        o = o + d / np.maximum(dl, 1e-6) * np.minimum(dl * 0.3, 0.06)
        for r in range(rays):
            u1 = (r + rng.random(n)) / rays
            a = 2 * np.pi * rng.random(n)
            s = np.sqrt(u1)
            dr = tn * (s * np.cos(a))[:, None] + bt * (s * np.sin(a))[:, None] + nr * np.sqrt(1 - u1)[:, None]
            dist = scene.run(o.astype(np.float32), dr.astype(np.float32), query="DISTANCE")
            acc += np.clip(np.where(dist > 1e8, reach, dist) / reach, 0, 1) ** 0.6
        return np.clip(acc / rays, 0, 1)

    def save(self, folder, name, ground=True, rays=40):
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        # The occlusion of the details takes the whole building into account.
        wall, fine = self.merged("wall"), self.merged("fine")
        caster = wall["pos"][wall["tri"]]
        self._write(folder, name, {"wall": wall, "glass": self.merged("glass")}, caster, ground, rays, True)
        if fine is not None:
            self._write(folder, name + "_fine", {"wall": fine}, caster, ground, rays // 2, False)

    def _write(self, folder, name, groups, caster, ground, rays, main):
        surfaces, blob = [], bytearray()

        def put(kind, arr, dtype=np.float32):
            start = len(blob)
            a = np.ascontiguousarray(arr, dtype)
            comp = {30: 1, 32: 1, 35: 2, 36: 3, 37: 4}[kind]
            blob.extend(struct.pack("<II", kind, a.size // comp) + a.tobytes())
            return [start, len(blob) - start]

        for surf, g in groups.items():
            if g is None:
                continue
            ao = self.bake_ao(g, caster, rays, ground=ground) * g["occ"] if surf in ("wall", "wood", "cloth") else g["occ"]
            if surf == "cloth":
                ao = np.maximum(ao, self.bake_ao({**g, "nrm": -g["nrm"]}, caster, rays, ground=ground))
            col = np.stack([(g["layer"] * 8 + 4) / 255, ao, g["wear"], (g["tint"] * 8 + 4) / 255], 1)
            if surf == "glow":     # finds.py: a plain colour, alpha = own light
                col = np.stack([g["occ"], g["wear"], g["tint"] / 255, g["layer"] / 255], 1)
            pos, nrm, tan, uv, col, tri = weld(g["pos"], g["nrm"], g["tan"], g["uv"], col, g["tri"])
            tan4 = np.concatenate([tan, np.ones((len(tan), 1))], 1)
            surfaces.append({"name": surf, "pos": put(36, pos), "nrm": put(36, nrm), "tan": put(32, tan4),
                             "uv": put(35, uv), "col": put(37, col),
                             # Godot front faces are clockwise.
                             "idx": put(30, tri[:, ::-1], np.int32)})
            print(f"  {name}:{surf} {len(pos)} verts {len(tri)} tris")
        doc = {"surfaces": surfaces, "meta": self.meta if main else {}}
        if main and self.solid:
            s = np.round(np.concatenate(self.solid), 2)
            ar = np.linalg.norm(np.cross(s[:, 1] - s[:, 0], s[:, 2] - s[:, 0]), axis=1)
            s = s[ar > 4e-3]
            doc["solid"] = put(36, s)
            print(f"  {name}: {len(s)} collision tris")
        (folder / f"{name}.bin").write_bytes(blob)
        (folder / f"{name}.json").write_text(json.dumps(doc, default=lambda o: o.tolist() if hasattr(o, "tolist") else float(o)), "utf-8")


def shards(x, z, size, seed):
    """Relief of tightly packed slabs: every Voronoi cell is a small tilted plane (-0.5..1)."""
    shape = np.broadcast(x, z).shape
    q = np.stack(np.broadcast_arrays(x, z), -1).reshape(-1, 2) / size
    base = np.floor(q)
    best, out = np.full(len(q), 9e9), np.zeros(len(q))

    def hashed(c, k):
        v = np.sin(c[:, 0] * 127.1 + c[:, 1] * 311.7 + seed * 17.3 + k * 74.7) * 43758.5453
        return v - np.floor(v)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            c = base + [i, j]
            d = q - c - np.stack([hashed(c, 0), hashed(c, 1)], 1)
            r = (d ** 2).sum(1)
            near = r < best
            best[near] = r[near]
            out[near] = (hashed(c, 2) * 0.8 - 0.1 + d[:, 0] * (hashed(c, 3) - 0.5) * 1.5 + d[:, 1] * (hashed(c, 4) - 0.5) * 1.5)[near]
    return out.reshape(shape)


def weld(pos, nrm, tan, uv, col, tri):
    key = np.concatenate([np.round(pos, 3), np.round(nrm, 2), np.round(tan, 1), np.round(uv, 3), np.round(col, 2)], 1)
    key = np.ascontiguousarray(key + 0.0).view([("", key.dtype)] * key.shape[1]).ravel()
    _, first, inv = np.unique(key, return_index=True, return_inverse=True)
    inv = inv.ravel()
    # Keep the original order (better vertex locality).
    order = np.argsort(first)
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    first, t = first[order], rank[inv][tri]
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    return pos[first], nrm[first], tan[first], uv[first], col[first], t[ok]


def rot(axis, angle):
    x, y, z = unit(axis)
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def _clip(poly, n, d):
    out = []
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]
        da, db = a @ n - d, b @ n - d
        if da <= 0:
            out.append(a)
        if (da < 0) != (db < 0) and abs(da - db) > 1e-12:
            out.append(a + (b - a) * da / (da - db))
    return out


def _polys(g):
    if g is None or g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    if g.geom_type in ("MultiPolygon", "GeometryCollection"):
        return [p for q in g.geoms for p in _polys(q)]
    return []
