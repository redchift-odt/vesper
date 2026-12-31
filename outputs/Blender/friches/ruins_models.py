"""Builds the ruined buildings of Les Friches (see ruinlib.py) as raw meshes for bake.gd.

    python ruins_models.py <output folder> [name ...]
"""
import sys
import time

import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from ruinlib import (ASHLAR, BRICK, CONCRETE, CRACKED, FLOOR, GRIME, MOSS, PEELING, PLANKS, PLASTER, RENDER, RUBBLE, RUST,
                     SECTION, SHUTTER, SLATE, TILES, UP, WALLPAPER, Collapse, Mesh, _polys, noise, rot, smooth, unit, vec)

# Palette indices (concrete.gdshader): 0 is the paint of the building itself.
SAGE, TEAL, OCHRE, OXBLOOD, SLATEBLUE, CREAM, PINK, IRON, WHITE, TURQUOISE, MUSTARD, BROWN, GREY, NAVY, RED = range(1, 16)
ROOMS = [(WALLPAPER, CREAM), (WALLPAPER, PINK), (WALLPAPER, SAGE), (WALLPAPER, OCHRE), (PEELING, TURQUOISE), (PEELING, CREAM),
         (PEELING, SAGE), (PEELING, MUSTARD), (PEELING, PINK), (TILES, WHITE), (RENDER, WHITE), (PEELING, SLATEBLUE)]
FLOORS = [(FLOOR, 0), (FLOOR, 0), (FLOOR, 0), (TILES, CREAM), (RUBBLE, 0), (CONCRETE, 0)]


class Face:
    """One side of a box-shaped block: u along the wall, v up, d inwards from the outer skin."""

    def __init__(self, key, x0, z0, w, d):
        self.key = key
        self.O, self.U, self.N, self.W = {
            "s": (vec(x0, 0, z0 + d), vec(1, 0, 0), vec(0, 0, 1), w),
            "n": (vec(x0 + w, 0, z0), vec(-1, 0, 0), vec(0, 0, -1), w),
            "e": (vec(x0 + w, 0, z0 + d), vec(0, 0, -1), vec(1, 0, 0), d),
            "w": (vec(x0, 0, z0), vec(0, 0, 1), vec(-1, 0, 0), d),
        }[key]

    def at(self, u, v, d=0.0):
        return self.O + self.U * u + UP * v - self.N * d


class Building:
    def __init__(self, name, seed):
        self.name = name
        self.m = Mesh(seed)
        self.F = Collapse(seed)
        self.rng = self.m.rng
        self.rooms = {}
        self.meta = self.m.meta
        for k in ("climb", "curtains", "strands", "gardens", "bushes", "trees", "anchors", "roofs", "relics", "furniture", "chunks", "ivy", "foot"):
            self.meta[k] = []

    # ------------------------------------------------------------ fields and rooms

    def ok(self, p, bias=0.0):
        return self.F(np.atleast_2d(p), bias, 0.4).min() > 0.12

    def room(self, ix, iz, f, floor=False):
        key = (ix // 2, iz, f, floor)
        if key not in self.rooms:
            table = FLOORS if floor else ROOMS
            self.rooms[key] = table[self.rng.integers(len(table))]
        return self.rooms[key]

    # ------------------------------------------------------------ slabs

    def slab(self, poly_xz, y, t=0.26, top=None, under=(CONCRETE, 0), rim=CONCRETE, bias=0.7, us=(), zs=(), rebar=1.5, field=True, res=0.35,
             solid=True, torn=False, chips=0.3, hidden=None, min_area=3.0):
        """Horizontal plate with its top at height y; poly in (x, z)."""
        poly = shapely.transform(poly_xz, lambda c: c * [1, -1])
        cell = top if callable(top) else None
        lay = top if isinstance(top, tuple) else (CONCRETE, 0)
        return self.m.plate(poly, vec(0, y, 0), vec(1, 0, 0), vec(0, 0, -1), t, lay[0], back=under[0], tint=lay[1], back_tint=under[1],
                            rim=rim, field=self.F if field else None, bias=bias, us=us, vs=[-z for z in zs],
                            front_cell=(lambda u, v: cell(u, -v)) if cell else None, rebar=rebar, res=res, solid=solid, torn=torn, chips=chips,
                            min_area=min_area, hidden=shapely.transform(hidden, lambda c: c * [1, -1]) if hidden is not None else None)

    def fold(self, x, z, d, width, length, y, angle, t=0.26, top=(FLOOR, 0), under=(CONCRETE, 0), curl=0.7, lift=0.0):
        """Slab still hanging from its reinforcement: hinged at (x, y, z), swung down by `angle`."""
        d = unit(vec(d[0], 0, d[1]))
        s = np.cross(d, UP)
        hinge = vec(x, y, z)
        rng = self.rng
        n = max(3, int(width / 0.5))
        far = [(width / 2 - width * i / n, length * rng.uniform(0.82, 1.05) - (0.5 if i in (0, n) else 0)) for i in range(n + 1)]
        side = [(-width / 2 + rng.uniform(-0.15, 0.15), length * k) for k in (0.66, 0.33)]
        side2 = [(width / 2 + rng.uniform(-0.15, 0.15), length * k) for k in (0.33, 0.66)]
        poly = Polygon([(-width / 2, -0.5), (width / 2, -0.5)] + side2 + far + side).buffer(0)
        table = np.linspace(-1, length * 1.2, 200)
        th = angle * smooth(-0.1, curl, table) - lift * smooth(curl, length, table)
        dv = table[1] - table[0]
        cx = np.cumsum(np.cos(th)) * dv
        cy = -np.cumsum(np.sin(th)) * dv
        k0 = np.interp(0, table, np.arange(200))
        cx, cy = cx - np.interp(k0, np.arange(200), cx), cy - np.interp(k0, np.arange(200), cy)

        def warp(uv, depth):
            v = uv[:, 1]
            a = np.interp(v, table, th)[:, None]
            V = np.cos(a) * d - np.sin(a) * UP
            N = np.cos(a) * UP + np.sin(a) * d
            p = hinge + uv[:, :1] * s + np.interp(v, table, cx)[:, None] * d + np.interp(v, table, cy)[:, None] * UP - depth[:, None] * N
            return p, np.broadcast_to(s, p.shape), V, N
        vs = [0, 0.12, 0.25, 0.4, 0.55, 0.7, 1.2, 2, 3, 4, 5, 6, 7]
        self.m.plate(poly, hinge, s, d, t, top[0], back=under[0], tint=top[1], back_tint=under[1], rim=SECTION, warp=warp, vs=vs, torn=True, rebar=1.6)
        end = hinge + d * np.interp(length, table, cx) + UP * np.interp(length, table, cy)
        return end

    def folds(self, pieces, y, h, count, top=(FLOOR, 0), width=(2.0, 4.5), rest=0.6):
        """Hang folded slabs from the broken edge of a floor; some reach the floor below."""
        line = self.m.fracture
        if line is None:
            return
        spots = []
        for pc in pieces:
            pc = shapely.geometry.polygon.orient(pc, 1.0)
            c = np.array(pc.exterior.coords)
            for a, b in zip(c[:-1], c[1:]):
                l = np.linalg.norm(b - a)
                if l > 0.15 and shapely.distance(shapely.Point((a + b) / 2), line) < 5e-3:
                    spots.append(((a + b) / 2, np.array([b[1] - a[1], a[0] - b[0]]) / l))
        used = []
        for i in self.rng.permutation(len(spots)):
            if count <= 0:
                break
            p, n = spots[i]
            # Average the outward normal over the neighbourhood, snapped towards the building axes.
            near = [q[1] for q in spots if np.linalg.norm(q[0] - p) < 1.6]
            n = unit(np.mean(near, 0) + unit(n) * 0.2)
            ax = np.array([[1, 0], [-1, 0], [0, 1], [0, -1]], float)
            n = unit(n + ax[np.argmax(ax @ n)] * 1.5)
            if any(np.linalg.norm(p - q) < 4.0 for q in used):
                continue
            w = self.rng.uniform(*width)
            below = self.ok(vec(p[0] + n[0] * 2.5, y - h - 0.3, -p[1] - n[1] * 2.5), 0.5)
            if below and self.rng.random() < rest:
                length = h * self.rng.uniform(1.45, 1.8)
                angle = np.arcsin(min(0.97, (h - 0.15) / (length - 0.35)))
            else:
                length = self.rng.uniform(1.6, min(h * 0.95, 3.4))
                angle = self.rng.uniform(0.9, 1.5)
            q = p - n * 0.35
            self.fold(q[0], -q[1], (n[0], -n[1]), w, length, y, angle, top=top)
            used.append(p)
            count -= 1

    # ------------------------------------------------------------ windows

    def glass(self, face, u0, v0, u1, v1, d, state=None):
        roll = self.rng.random() if state is None else state
        if roll > 0.72:
            return
        w, h = u1 - u0, v1 - v0
        g = rect(u0, v0, u1, v1)
        if roll > 0.36:
            c = np.array([u0 + w * self.rng.uniform(0.3, 0.7), v0 + h * self.rng.uniform(0.35, 0.8)])
            k = self.rng.integers(7, 12)
            a = np.sort(self.rng.uniform(0, 2 * np.pi, k))
            r = self.rng.uniform(0.35, 1.0, k) * np.array([w, h]).max() * 0.75
            star = Polygon(c + np.stack([np.cos(a), np.sin(a)], 1) * r[:, None])
            g = g.difference(star.buffer(0))
        import mapbox_earcut as earcut
        for q in _polys(g):
            if q.area < 0.01:
                continue
            rings = [np.array(r.coords)[:-1] for r in [q.exterior, *q.interiors]]
            v = np.concatenate(rings)
            tri = earcut.triangulate_float64(v, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
            self.m.add([face.at(a, b, d) for a, b in v], face.N, v, 0, tri, 0, 0, tan=face.U, surf="glass")

    def window(self, face, u0, v0, u1, v1, d=0.16, cols=2, transom=True, frame=(PLANKS, WHITE), t=0.06, state=None, open_leaf=0.12):
        """Frame set back by d in the opening, with whatever glass is left."""
        if state == "gone" or (state is None and self.rng.random() < 0.1):
            return
        with self.m.fine():
            self._window(face, u0, v0, u1, v1, d, cols, transom, frame, t)

    def _window(self, face, u0, v0, u1, v1, d, cols, transom, frame, t):
        m, (lay, tint) = self.m, frame
        P = lambda u, v, k=0.0: face.at(u, v, d + k)
        m.bar(P(u0, v1 - t / 2), P(u1, v1 - t / 2), t * 1.2, t, lay, tint, caps=False)
        m.bar(P(u0, v0 + t / 2), P(u1, v0 + t / 2), t * 1.4, t, lay, tint, caps=False)
        for k in range(cols + 1):
            u = u0 + t / 2 + (u1 - u0 - t) * k / cols
            m.bar(P(u, v0), P(u, v1), t if k in (0, cols) else t * 0.8, t, lay, tint, up=face.N, caps=False)
        split = v0 + (v1 - v0) * 0.7
        if transom:
            m.bar(P(u0, split), P(u1, split), t, t * 0.8, lay, tint, caps=False)
        cw = (u1 - u0 - t) / cols
        for k in range(cols):
            a, b = u0 + t / 2 + cw * k + t * 0.4, u0 + t / 2 + cw * (k + 1) - t * 0.4
            rows = [(v0 + t, split), (split, v1 - t)] if transom else [(v0 + t, v1 - t)]
            for i, (lo, hi) in enumerate(rows):
                self.glass(face, a, lo, b, hi, d)

    def shutters(self, face, u0, v0, u1, v1, tint, d=-0.03):
        """Wooden shutters: open against the wall, half closed, hanging askew or missing."""
        w, h = (u1 - u0) / 2, v1 - v0
        for s in (-1, 1):
            r = self.rng.random()
            if r < 0.28:
                continue
            hinge = u0 if s < 0 else u1
            ang = self.rng.uniform(2.6, 3.1) if r < 0.75 else self.rng.uniform(0.2, 1.6)
            slip = self.rng.uniform(0.04, 0.22) if self.rng.random() < 0.2 else 0.0
            along = face.U * (-s) * np.cos(ang) + face.N * np.sin(ang)
            c = face.at(hinge, (v0 + v1) / 2, d) + along * w / 2
            up = unit(UP + along * slip)
            x = unit(along - up * (along @ up))
            self.m.box(c, (w - 0.02, h - 0.03, 0.035), PLANKS, tint, x=x, y=up, wear=0.45)
            for k in (-0.32, 0.32):
                self.m.box(c + up * h * k + np.cross(x, up) * 0.03, (w - 0.08, 0.09, 0.03), PLANKS, tint, x=x, y=up, wear=0.5)

    def blind(self, face, u0, v1, u1, drop, d=0.1, tint=GREY):
        """Rolling shutter stuck part of the way down, slightly askew."""
        k = self.rng.uniform(-0.04, 0.04)
        a, b = face.at(u0, v1 - drop / 2, d), face.at(u1, v1 - drop / 2 + k, d)
        self.m.bar(a, b, 0.025, drop, SHUTTER, tint, caps=True, wear=0.5)
        self.m.bar(face.at(u0, v1 - 0.12, d - 0.04), face.at(u1, v1 - 0.12, d - 0.04), 0.2, 0.24, SHUTTER, tint)
        self.m.bar(face.at(u0, v1 - drop - 0.03, d), face.at(u1, v1 - drop - 0.03 + k * 2, d), 0.05, 0.07, RUST, IRON)

    # ------------------------------------------------------------ mouldings, railings

    def moulding(self, face, v, profile, layer, tint=0, u0=0.0, u1=None, bias=-0.1, jitter=0.008, block=(1.5, 3.5), ends=SECTION):
        """Profile [(out, up), ...] (bottom to top) extruded along the wall where it still stands."""
        u1 = face.W if u1 is None else u1
        n = max(2, int((u1 - u0) / 0.3))
        us = np.linspace(u0, u1, n + 1)
        alive = self.F(np.array([face.at(u, v) for u in us]), bias, 0.6) > 0
        prof = np.array(profile, float)
        if prof[0, 0] < -0.2 and prof[-1, 0] < -0.2:      # a coping: closed behind, bedded on the wall
            prof = np.concatenate([prof, prof[:1]])
            v = v - 0.05
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))])
        i = 0
        while i < n:
            if not alive[i]:
                i += 1
                continue
            j = i
            limit = us[i] + self.rng.uniform(*block)
            while j < n and alive[j + 1] and us[j + 1] < limit:
                j += 1
            j = max(j, i + 1) if alive[min(i + 1, n)] else i
            if j == i:
                i += 1
                continue
            a, b = us[i] + 0.004, us[j] - 0.004
            jo, jv = self.rng.uniform(-jitter, jitter, 2)
            pts = [[face.at(u, v + q[1] + jv, -(q[0] + jo)) for q in prof] for u in (a, b)]
            for k in range(len(prof) - 1):
                p = [pts[0][k], pts[1][k], pts[1][k + 1], pts[0][k + 1]]
                nr = unit(np.cross(p[1] - p[0], p[3] - p[0]))
                self.m.add(p, nr, [[a, run[k]], [b, run[k]], [b, run[k + 1]], [a, run[k + 1]]], layer, [[0, 1, 2], [0, 2, 3]], [0.7, 0.7, 0.5, 0.5], tint, tan=face.U)
            tri = [[0, k, k + 1] for k in range(1, len(prof) - 1)]
            self.m.add(pts[1], face.U, prof, ends, tri, 0.8, 0)
            self.m.add(pts[0], -face.U, prof, ends, np.array(tri)[:, ::-1], 0.8, 0)
            i = j

    def railing(self, a, b, h=1.0, tint=IRON, step=0.13, bend=0.0, solid=True, layer=RUST, belly=0.0):
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        d = (b - a) / L
        out = np.cross(d, UP)
        for y in (0.08, h):
            self.m.bar(a + UP * y, b + UP * y, 0.045 if y > 0.5 else 0.03, 0.03, layer, tint)
        n = max(1, int(L / step))
        with self.m.fine():
            for k in range(n + 1):
                if self.rng.random() < 0.07:
                    continue
                p = a + d * L * k / n
                q = p + UP * h
                if self.rng.random() < 0.05:
                    q = q + d * self.rng.uniform(-0.1, 0.1) - UP * 0.1
                r = 0.022 if k in (0, n) else 0.009
                self.m.rod([p, (p + q) / 2 + out * belly, q] if belly else [p, q], r, layer, tint, 3)
        if solid:
            self.m.collide_box((a + b) / 2 + UP * h / 2, d, UP, out, vec(L / 2, h / 2, 0.04))

    def balcony(self, face, u0, u1, v, depth=1.2, kind="rail", tint=IRON, bias=0.1, t=0.18, layer=CONCRETE):
        ends = [face.at(u, v, -depth * k) for u in (u0, u1) for k in (0.05, 1)]
        if not self.ok(np.array(ends), bias):
            return False
        O = face.at(0, v)
        self.m.plate(rect(u0, -depth, u1, 0.05), O, face.U, -face.N, t, layer, bevel=0.025, chips=0.8)
        a, b, c, e = (face.at(u0 + 0.06, v, 0), face.at(u0 + 0.06, v, -depth + 0.07), face.at(u1 - 0.06, v, -depth + 0.07), face.at(u1 - 0.06, v, 0))
        r = self.rng.random()
        if kind == "rail":
            belly = 0.0
            if r > 0.12:
                self.railing(b, c, 0.98, tint, belly=belly)
            self.railing(a, b, 0.98, tint)
            self.railing(c, e, 0.98, tint)
        elif kind == "panel":
            self.railing(a, b, 1.0, tint)
            self.railing(c, e, 1.0, tint)
            if r > 0.15:
                lean = self.rng.uniform(-0.03, 0.1)
                self.m.bar(b + UP * 0.52 + face.N * lean * 0.5, c + UP * 0.52 + face.N * lean * 0.5, 0.05, 0.86, SHUTTER, tint, up=unit(UP + face.N * lean), solid=True)
                self.m.bar(b + UP * 1.0, c + UP * 1.0, 0.07, 0.05, RUST, IRON)
        else:
            for p, q in ((a, b), (b, c), (c, e)):
                d = unit(q - p)
                nn = np.cross(d, UP)
                L = np.linalg.norm(q - p)
                self.m.plate(rect(-0.05, 0, L + 0.05, 0.95), p + nn * 0.05, d, UP, 0.1, layer, tint=tint if kind == "solid" else 0, chips=0.9, bevel=0.02)
        return True

    # ------------------------------------------------------------ frames

    def column(self, x, z, y0, y1, w=0.42, d=None, layer=CONCRETE, bias=1.2, tint=0, solid=True):
        d = d or w
        ys = np.arange(y0, y1 + 0.01, 0.25)
        f = self.F(np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], 1), bias)
        dead = np.nonzero(f < 0)[0]
        top = y1 if len(dead) == 0 else ys[dead[0]]
        if top - y0 < 0.3:
            return top
        broken = len(dead) > 0
        q = [vec(x - w / 2, 0, z + d / 2), vec(x + w / 2, 0, z + d / 2), vec(x + w / 2, 0, z - d / 2), vec(x - w / 2, 0, z - d / 2)]
        jag = self.rng.uniform(-0.12, 0.12, 4) if broken else np.zeros(4)
        c = 0.03
        for k in range(4):
            a, b = q[k], q[(k + 1) % 4]
            u = unit(b - a)
            n = np.cross(u, UP)
            L = np.linalg.norm(b - a)
            a2, b2 = a + u * c, b - u * c
            hs = np.array([y0, max(y0 + 0.1, top - 0.8), top]) if broken else np.linspace(y0, top, max(2, int((top - y0) / 6) + 1))
            for lo, hi in zip(hs[:-1], hs[1:]):
                last = hi == hs[-1]
                ja, jb = (jag[k], jag[(k + 1) % 4]) if last else (0, 0)
                self.m.add([a2 + UP * lo, b2 + UP * lo, b2 + UP * (hi + jb), a2 + UP * (hi + ja)], n, [[c, lo], [L - c, lo], [L - c, hi], [c, hi]],
                           layer, [[0, 1, 2], [0, 2, 3]], [0.1, 0.1, 0.8 * (last and broken), 0.8 * (last and broken)], tint, tan=u)
                # Worn corner
                nb = q[(k + 2) % 4] - b
                b3 = b + unit(nb) * c
                n2 = np.cross(unit(nb), UP)
                self.m.add([b2 + UP * lo, b3 + UP * lo, b3 + UP * (hi + jb), b2 + UP * (hi + jb)], [n, n2, n2, n], [[0, lo], [c, lo], [c, hi], [0, hi]],
                           layer, [[0, 1, 2], [0, 2, 3]], 0.75, tint, tan=unit(b3 - b2))
        if broken:
            p = [q[k] + UP * (top + jag[k]) for k in range(4)] + [vec(x, top + self.rng.uniform(0.02, 0.2), z)]
            for k in range(4):
                tri = np.array([p[k], p[(k + 1) % 4], p[4]])
                self.m.add(tri, unit(np.cross(tri[1] - tri[0], tri[2] - tri[0])), tri[:, [0, 2]], SECTION, [[0, 1, 2]], 1.0)
            for sx in (-1, 1):
                for sz in (-1, 1):
                    s = vec(x + sx * w * 0.32, top - 0.05, z + sz * d * 0.32)
                    dr = unit(vec(*self.rng.normal(size=3) * 0.35) + UP)
                    ln = self.rng.uniform(0.25, 1.0)
                    e = s + dr * ln * 0.5
                    self.m.rod([s, e, e + unit(dr + self.rng.normal(size=3) * 0.5) * ln * 0.5], 0.012, RUST, 0, 3)
        if solid:
            self.m.collide_box(vec(x, (y0 + top) / 2, z), vec(1, 0, 0), UP, vec(0, 0, 1), vec(w / 2, (top - y0) / 2, d / 2))
        return top

    def beam(self, a, b, w=0.3, h=0.45, layer=CONCRETE, bias=0.9, solid=False):
        """Beam under a slab, kept only while both ends stand (else a stub with rebar)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        fa, fb = self.ok(a, bias), self.ok(b, bias)
        if fa and fb:
            if self.ok((a + b) / 2, bias):
                self.m.bar(a, b, w, h, layer, caps=False, solid=solid)
        elif fa or fb:
            if fb:
                a, b = b, a
            e = a + (b - a) * self.rng.uniform(0.15, 0.4)
            self.m.bar(a, e, w, h, layer, wear=0.5)
            d = unit(b - a)
            for k in range(3):
                s = e + vec(0, self.rng.uniform(-0.4, 0.4) * h, 0) + np.cross(d, UP) * self.rng.uniform(-0.4, 0.4) * w
                q = s + d * self.rng.uniform(0.2, 0.5)
                self.m.rod([s - d * 0.05, q, q + unit(d + vec(0, -0.8, 0) + self.rng.normal(size=3) * 0.3) * self.rng.uniform(0.2, 0.6)], 0.011, RUST, 0, 3)

    def stairs(self, x0, z0, w, length, y0, y1, along="z", layer=CONCRETE, bias=0.6, up=1):
        """Dog-leg stair in a w x length well: two flights and a landing."""
        h = (y1 - y0) / 2
        run = length - w / 2
        n = max(5, int(round(h / 0.17)))
        for k in range(2):
            lo = y0 + h * k
            fwd = 1 if k == 0 else -1
            fw = w / 2 - 0.05
            cu = (w * 0.25 if k == 0 else w * 0.75)
            if along == "z":
                a = vec(x0 + cu, lo, z0 + (0 if fwd > 0 else run))
                d = vec(0, 0, fwd)
            else:
                a = vec(x0 + (0 if fwd > 0 else run), lo, z0 + cu)
                d = vec(fwd, 0, 0)
            if not self.ok(np.array([a + UP * 0.2, a + d * run + UP * h]), bias):
                continue
            pts = [(0, 0)]
            for i in range(n):
                pts += [(run * i / n, h * (i + 1) / n), (run * (i + 1) / n, h * (i + 1) / n)]
            pts += [(run, h - 0.22), (0.3, -0.05)]
            side = np.cross(d, UP)
            self.m.plate(Polygon(pts).buffer(0), a + side * fw / 2, d, UP, fw, layer, chips=0.3, bevel=0.012, solid=False)
            tilt = np.arctan2(h, run)
            x = d * np.cos(tilt) + UP * np.sin(tilt)
            y = np.cross(side, x)
            L = np.hypot(run, h)
            self.m.collide_box(a + d * run / 2 + UP * (h / 2 + 0.02) - y * 0.12, x, y, side, vec(L / 2, 0.12, fw / 2))
        # Landing
        if along == "z":
            c = rect(x0, z0 + run - 0.02, x0 + w, z0 + length)
        else:
            c = rect(x0 + run - 0.02, z0, x0 + length, z0 + w)
        self.slab(c, y0 + h, 0.2, bias=bias, rebar=0)

    # ------------------------------------------------------------ surroundings

    def apron(self, x0, z0, w, d, y=0.1, out=1.6, drop=1.0, layer=CONCRETE):
        """Sloped skirt that hides the terrain seam and lets the player walk in."""
        pts = [(x0, z0), (x0 + w, z0), (x0 + w, z0 + d), (x0, z0 + d)]
        rng = self.rng
        for k in range(4):
            a, b = np.array(pts[k]), np.array(pts[(k + 1) % 4])
            L = np.linalg.norm(b - a)
            t = (b - a) / L
            n = np.array([t[1], -t[0]])
            m = int(L / 1.0) + 1
            for i in range(m):
                s0, s1 = L * i / m, L * (i + 1) / m
                e0 = -out if i == 0 else 0
                e1 = out if i == m - 1 else 0
                q = [a + t * s0, a + t * s1, a + t * (s1 + e1) + n * out, a + t * (s0 + e0) + n * out]
                p = np.array([vec(q[0][0], y, q[0][1]), vec(q[1][0], y, q[1][1]), vec(q[2][0], y - drop, q[2][1]), vec(q[3][0], y - drop, q[3][1])])
                nr = unit(np.cross(p[2] - p[0], p[1] - p[0]))
                sg = 1 if nr[1] > 0 else -1
                tri = [[0, 2, 1], [0, 3, 2]] if sg > 0 else [[0, 1, 2], [0, 2, 3]]
                self.m.add(p, nr * sg, p[:, [0, 2]] * [1, -1], layer, tri, 0.35, 0, tan=vec(1, 0, 0))
                self.m.collide(p[np.array(tri)])

    def debris(self, h, center, radius, count, sizes=(0.4, 1.5), layers=(SECTION, CONCRETE, CRACKED, BRICK), solid=0.75):
        """Lumps of masonry half buried in a heap (h is its height function)."""
        for _ in range(int(count * 1.7)):
            a, r = self.rng.uniform(0, 2 * np.pi), radius * np.sqrt(self.rng.random())
            x, z = center[0] + np.cos(a) * r, center[1] + np.sin(a) * r
            y = max(float(h(x, z)), -0.05) if h is not None else 0.0
            s = self.rng.uniform(*sizes) * self.rng.uniform(0.6, 1.0)
            size = vec(s * self.rng.uniform(0.7, 1.5), s * self.rng.uniform(0.25, 0.6), s * self.rng.uniform(0.6, 1.1))
            face = layers[self.rng.integers(len(layers))]
            self.m.chunk((x, y + size[1] * 0.12, z), size, SECTION, face=CONCRETE if face == ASHLAR else face, flat=True, solid=s > solid)

    def slabs_on(self, h, center, radius, count, size=(2.5, 5.0), top=(FLOOR, 0), tilt=(0.15, 0.5)):
        """Torn floor plates resting on a heap."""
        for i in range(count):
            a, r = self.rng.uniform(0, 2 * np.pi), radius * np.sqrt(self.rng.random())
            x, z = center[0] + np.cos(a) * r, center[1] + np.sin(a) * r
            w, l = self.rng.uniform(*size), self.rng.uniform(*size)
            k = 9
            ang = np.sort(self.rng.uniform(0, 2 * np.pi, k))
            poly = Polygon(np.stack([np.cos(ang) * w * 0.6, np.sin(ang) * l * 0.6], 1)).intersection(rect(-w / 2, -l / 2, w / 2, l / 2)).buffer(0)
            if poly.is_empty or poly.area < 1.5 or poly.geom_type != "Polygon":
                continue
            down = unit(vec(x - center[0], 0, z - center[1]) + vec(self.rng.normal() * 0.4, 0, self.rng.normal() * 0.4))
            ax = np.cross(UP, down)
            R = rot(ax, self.rng.uniform(*tilt)) @ rot(UP, self.rng.uniform(0, 6.28))
            y = float(h(x, z)) + self.rng.uniform(0.25, 0.6)
            self.m.plate(poly, vec(x, y, z), R @ vec(1, 0, 0), R @ vec(0, 0, -1), 0.26, top[0], back=CONCRETE, tint=top[1], rim=SECTION, torn=True, rebar=1.2)

    def ivy_column(self, face, u0, u1, v0, v1, roof_d=1.4):
        c = face.at((u0 + u1) / 2, (v0 + v1) / 2)
        self.meta["climb"].append({"c": c, "n": face.N, "s": face.U, "hw": (u1 - u0) / 2, "hh": (v1 - v0) / 2})
        self.meta["roofs"].append(face.at((u0 + u1) / 2, v1, roof_d))
        for k in range(3):
            p, l = face.at(self.rng.uniform(u0, u1), v1 - 0.1, -0.1), self.rng.uniform(1.5, 4.0)
            if self.ok(p, 0.2):       # nothing hangs from a coping that has fallen
                self.meta["strands"].append({"p": p, "n": face.N, "l": l})

    def curtain(self, p, n, w, l):
        self.meta["curtains"].append({"p": p, "n": n, "w": w, "l": l})

    def garden(self, x, y, z, hx, hz, rich=0.8):
        self.meta["gardens"].append({"p": vec(x, y, z), "hx": hx, "hz": hz, "r": rich})

    def foot(self, x0, z0, w, d):
        self.meta["foot"].append([x0, z0, w, d])

    def finish(self, folder, rays=40):
        t = time.time()
        self.m.save(folder, self.name, rays=rays)
        print(f"  {self.name}: saved in {time.time() - t:.1f}s")


def arch(u0, v0, u1, v1, rise=None, n=9):
    """Opening with a segmental or round head."""
    w = u1 - u0
    rise = w / 2 if rise is None else rise
    a = np.linspace(0, np.pi, n)
    top = np.stack([(u0 + u1) / 2 - np.cos(a) * w / 2, v1 - rise + np.sin(a) * rise], 1)
    return Polygon([(u0, v0), *top, (u1, v0)][::-1])


def block(b, x0, z0, nx, bx, nz, bz, y0, hs, wall, opening, inner_faces="snew", thick=0.28, ivy=(), ground=None, partitions=0.75, slab_t=0.26,
          floor_bias=0.7, wall_bias=-0.15, columns=True, holes=None, well=None, folds=(1, 3), top_floor=(CONCRETE, 0), under=(CRACKED, 0),
          base_slab=True, col=0.36, jag=1.0, parapet=0.0, parapet_layer=None, slab_edge=0.0, room_cell=True, top_slab=True, fold_h=None):
    """Body of a building: slabs, frame, partitions and four facades, all cut by the collapse field.

    wall(face, u, v) -> (layer, tint); opening(face, bay, storey, u0, u1, y, h) -> list of
    (polygon, callback or None).  `ivy` holds (face, bay) pairs left blind for climbing.
    """
    w, d = nx * bx, nz * bz
    ys = [y0]
    for h in hs:
        ys.append(ys[-1] + h)
    xs = [x0 + i * bx for i in range(nx + 1)]
    zs = [z0 + i * bz for i in range(nz + 1)]
    nf = len(hs)

    def ixz(x, z):
        return int(np.clip((x - x0) // bx, 0, nx - 1)), int(np.clip((z - z0) // bz, 0, nz - 1))

    # Floors.
    body = rect(x0 + 0.02, z0 + 0.02, x0 + w - 0.02, z0 + d - 0.02)
    inner = rect(x0 + thick * 0.8, z0 + thick * 0.8, x0 + w - thick * 0.8, z0 + d - thick * 0.8)
    hole = None
    if well is not None:
        hole = rect(*well)
    for f in range(nf + 1):
        y = ys[f]
        if f == nf and not top_slab:
            continue
        poly = inner if slab_edge == 0.0 else body
        if slab_edge > 0 and f > 0:
            poly = rect(x0 - slab_edge, z0 - slab_edge, x0 + w + slab_edge, z0 + d + slab_edge)
        if f == 0 and not base_slab:
            continue
        if hole is not None and f > 0:
            poly = poly.difference(hole)

        def top(x, z, f=f):
            if f == nf:
                return top_floor
            return b.room(*ixz(x, z), f, True)
        if f == 0:
            b.slab(poly, y, 0.3, top=(CONCRETE, 0), field=False, us=xs[1:-1], zs=zs[1:-1], rebar=0)
            continue
        # A few holes punched through the floors.
        for _ in range(b.rng.poisson(0.5)):
            c = shapely.Point(b.rng.uniform(x0 + 2, x0 + w - 2), b.rng.uniform(z0 + 2, z0 + d - 2)).buffer(b.rng.uniform(0.7, 1.7), 4)
            poly = poly.difference(affine_jag(c, b.rng))
        got = b.slab(poly, y, slab_t, top=top, under=under, bias=floor_bias, us=xs[1:-1], zs=zs[1:-1],
                     hidden=poly.envelope.boundary if poly is not body and slab_edge == 0 else None)
        n = b.rng.integers(folds[0], folds[1] + 1)
        b.folds(got, y, hs[f - 1], n, top=b.room(0, 0, f, True) if f < nf else top_floor)

    # Frame: columns on the grid, beams under the floors.
    if columns:
        for i, x in enumerate(xs):
            for j, z in enumerate(zs):
                edge = i in (0, nx) or j in (0, nz)
                cx = x + (col / 2 + 0.02 if i == 0 else -col / 2 - 0.02 if i == nx else 0)
                cz = z + (col / 2 + 0.02 if j == 0 else -col / 2 - 0.02 if j == nz else 0)
                b.column(cx, cz, y0, ys[-1], col, bias=1.1 + b.rng.uniform(-0.6, 1.2) * (1 if edge else 0.6))
        for f in range(1, nf + 1):
            yb = ys[f] - slab_t - 0.2
            for i in range(nx + 1):
                cx = xs[i] + (col / 2 + 0.02 if i == 0 else -col / 2 - 0.02 if i == nx else 0)
                for j in range(nz):
                    b.beam(vec(cx, yb, zs[j] + 0.1), vec(cx, yb, zs[j + 1] - 0.1), 0.24, 0.4)

    # Partitions with door openings; each side takes the finish of its own room.
    for f in range(nf):
        lo, hi = ys[f], ys[f + 1] - slab_t
        for i in range(1, nx):
            for j in range(nz):
                if b.rng.random() > partitions or (hole is not None and hole.buffer(0.3).intersects(shapely.Point(xs[i], (zs[j] + zs[j + 1]) / 2).buffer(0.8))):
                    continue
                p = rect(zs[j] + 0.1, lo - 0.02, zs[j + 1] - 0.1 if j < nz - 1 else zs[j + 1] - thick, hi + 0.01)
                if b.rng.random() < 0.7:
                    c = b.rng.uniform(zs[j] + 0.9, zs[j + 1] - 0.9)
                    p = p.difference(rect(c - 0.45, lo - 1, c + 0.45, lo + 2.1))
                a, c = b.room(i, j, f), b.room(i - 1, j, f)
                # Facing +x: u = -z.
                p = shapely.transform(p, lambda q: q * [-1, 1])
                edge = p.envelope.boundary
                b.m.plate(p, vec(xs[i] + 0.06, 0, 0), vec(0, 0, -1), UP, 0.12, a[0], back=c[0], tint=a[1], back_tint=c[1], rim=RENDER,
                          brk=BRICK, field=b.F, bias=-0.35, bevel=0.0, chips=0.15, res=0.4, sealed=edge, min_area=1.0)
        if nz >= 2 and b.rng.random() < 0.9:
            j = nz // 2
            for i in range(nx):
                if b.rng.random() > partitions + 0.1 or (hole is not None and hole.buffer(0.3).intersects(shapely.Point((xs[i] + xs[i + 1]) / 2, zs[j]).buffer(0.8))):
                    continue
                p = rect(xs[i] + 0.1, lo - 0.02, xs[i + 1] - 0.1, hi + 0.01)
                if b.rng.random() < 0.65:
                    c = b.rng.uniform(xs[i] + 0.9, xs[i + 1] - 0.9)
                    p = p.difference(rect(c - 0.45, lo - 1, c + 0.45, lo + 2.1))
                a, c = b.room(i, j, f), b.room(i, j - 1, f)
                b.m.plate(p, vec(0, 0, zs[j] + 0.06), vec(1, 0, 0), UP, 0.12, a[0], back=c[0], tint=a[1], back_tint=c[1], rim=RENDER,
                          brk=BRICK, field=b.F, bias=-0.35, bevel=0.0, chips=0.15, res=0.4, sealed=p.envelope.boundary, min_area=1.0)

    # Facades.
    faces = {}
    for key in inner_faces:
        face = Face(key, x0, z0, w, d)
        faces[key] = face
        nb, span = (nx, bx) if key in "ns" else (nz, bz)
        poly = rect(0.0 if key in "ns" else 0.0, y0 - 0.3, face.W, ys[-1] + (parapet if key else 0))
        units = []
        cuts = []
        for f in range(nf):
            for k in range(nb):
                if (key, k) in ivy:
                    continue
                for op in opening(face, k, f, k * span, (k + 1) * span, ys[f], hs[f]):
                    g, fn = op
                    cuts.append(g)
                    units.append((g, fn))
        if cuts:
            poly = poly.difference(shapely.union_all(cuts))
        extra = None
        if holes:
            blobs = [(face.at(u, v), r) for kk, u, v, r in holes if kk == key]
            if blobs:
                extra = blobs

        def field(p, bias, jg, extra=extra):
            v = b.F(p, bias, jg)
            if extra:
                for c, r in extra:
                    v = np.minimum(v, np.linalg.norm((p - c) * [1, 1, 1], axis=1) - r + noise(p * 0.9, 77) * r * 0.45 + noise(p * 2.7, 78) * 0.2)
            return v

        def back_cell(u, v, face=face):
            f = int(np.clip(np.searchsorted(ys, v) - 1, 0, nf - 1))
            q = face.at(u, v, 1.0)
            return b.room(*ixz(q[0], q[2]), f)
        lines = [k * span for k in range(1, nb)]
        corners = shapely.MultiLineString([[(0, -9), (0, 99)], [(face.W, -9), (face.W, 99)]])
        b.m.plate(poly, face.O, face.U, UP, thick, wall(face, 1, y0 + 1)[0], front_cell=lambda u, v, face=face: wall(face, u, v),
                  back_cell=back_cell if room_cell else None, back=RENDER, rim=wall(face, 1, ys[-1] - 1)[0], field=field, bias=wall_bias, jag=jag,
                  us=lines, vs=ys[1:-1] + [ys[-1]], bevel=0.022, chips=0.3, rebar=0.12, min_area=1.2,
                  hidden=corners if key in "ns" else None, sealed=corners if key in "ew" else None)
        for g, fn in units:
            if fn is None:
                continue
            u0, v0, u1, v1 = g.bounds
            pts = np.array([face.at(u, v) for u in (u0 - 0.1, u1 + 0.1) for v in (v0 - 0.1, v1 + 0.1)])
            if field(pts, wall_bias, 0.5).min() > 0.2:
                fn(face, u0, v0, u1, v1)
    # Parapet coping.
    if parapet > 0:
        for key, face in faces.items():
            b.moulding(face, ys[-1] + parapet, [(-thick - 0.05, 0.0), (0.05, 0.0), (0.05, 0.09), (-thick - 0.05, 0.12)], parapet_layer or CONCRETE, bias=wall_bias)
    return ys, faces


def affine_jag(poly, rng):
    c = np.array(poly.exterior.coords)[:-1]
    o = c.mean(0)
    return Polygon(o + (c - o) * rng.uniform(0.6, 1.25, (len(c), 1))).buffer(0)


def terrace(b, x0, z0, w, d, y, cells=3, rich=0.7):
    """Roof gardens on whatever part of a floor is still standing."""
    n, m = max(1, int(w / 5)), max(1, int(d / 5))
    for i in range(n):
        for j in range(m):
            cx, cz = x0 + (i + 0.5) * w / n, z0 + (j + 0.5) * d / m
            if b.ok(np.array([vec(cx + sx * 1.6, y, cz + sz * 1.6) for sx in (-1, 1) for sz in (-1, 1)]), 0.5):
                b.garden(cx, y, cz, w / n * 0.45, d / m * 0.45, rich * b.rng.uniform(0.5, 1.3))


# ================================================================ archetypes

def barre_a(folder):
    """Housing slab, eight floors, breached in the middle by a cascade of folded floors."""
    b = Building("barre_a", 11)
    x0, z0, nx, bx, nz, bz = -15.0, -5.6, 8, 3.75, 2, 5.6
    hs = [3.3] + [2.85] * 7
    H = 0.12 + sum(hs)
    b.F.bite((2.2, H + 1.0, 1.5), (8.5, 15.0, 9.0), 0.22)
    b.F.bite((14.5, H + 2, -5), (6.0, 7.0, 7.0), 0.2)
    paint = [TURQUOISE, OCHRE, PINK]

    def wall(face, u, v):
        if v < 3.4:
            return (CONCRETE, 0)
        return (CRACKED, 0) if face.key in "ns" else (RENDER, 0)

    def opening(face, k, f, u0, u1, y, h):
        m = (u0 + u1) / 2
        if face.key in "ew":
            if f > 0 and k == 1 and face.key == "e":
                return [(rect(m - 0.5, y + 1.0, m + 0.5, y + 2.2), lambda *a: b.window(*a, cols=1, transom=False))]
            return []
        if f == 0:
            if face.key == "n" and k in (2, 6):
                return [(rect(m - 0.8, y - 1, m + 0.8, y + 2.4), None)]
            if k % 3 == 1:
                return [(rect(u0 + 0.4, y + 0.9, u1 - 0.4, y + 2.5), lambda *a: b.window(*a, cols=3, transom=False, frame=(RUST, 0)))]
            return [(rect(u0 + 0.45, y - 1, u1 - 0.45, y + 2.6), None)]
        if face.key == "s":
            def unit_s(fc, a, c, d, e, k=k, f=f, y=y):
                b.window(fc, a, c, d, e, cols=2, transom=False, state=None)
                r = b.rng.random()
                if r < 0.3:
                    b.blind(fc, a, e, d, b.rng.uniform(0.4, 1.7), 0.06, [GREY, CREAM, SAGE][b.rng.integers(3)])
            loggia = k % 2 == 0
            if loggia:
                return [(rect(u0 + 0.5, y + 0.05, u0 + 2.7, y + 2.25), unit_s)]
            return [(rect(u0 + 0.7, y + 0.05, u0 + 1.6, y + 2.25), unit_s), (rect(u0 + 2.1, y + 0.95, u0 + 3.2, y + 2.25), unit_s)]
        return [(rect(m - 0.75, y + 0.95, m + 0.75, y + 2.2), lambda *a: (b.window(*a, cols=2, transom=False), b.blind(a[0], a[1], a[4], a[3], b.rng.uniform(0.3, 1.2), 0.05) if b.rng.random() < 0.25 else None))]
    ivy = [("s", 0), ("n", 7)]
    holes = [("s", 24.5, 9.0, 1.3), ("n", 9.0, 14.0, 1.5), ("s", 6.0, 19.0, 1.0)]
    ys, faces = block(b, x0, z0, nx, bx, nz, bz, 0.12, hs, wall, opening, ivy=ivy, holes=holes, well=(x0 + 6 * bx + 0.4, z0 + 0.4, x0 + 6 * bx + 2.9, z0 + 5.3), parapet=0.45, folds=(1, 3))
    s = faces["s"]
    for f in range(1, 8):
        b.stairs(x0 + 6 * bx + 0.4, z0 + 0.4, 2.5, 4.9, ys[f - 1], ys[f])
    for f in range(1, 8):
        for k in range(1, 8):
            if b.rng.random() < 0.9:
                kind = "panel" if k % 2 == 0 else "rail"
                u0 = k * bx + 0.1
                if b.balcony(s, u0, u0 + bx - 0.2, ys[f], 1.25, kind, paint[(k // 2 + f // 3) % 3] if kind == "panel" else IRON, bias=-0.1):
                    if b.rng.random() < 0.3:
                        b.meta["bushes"].append({"p": s.at(u0 + 1.8, ys[f], -0.7), "s": b.rng.uniform(0.4, 0.7)})
                    if b.rng.random() < 0.35:
                        b.curtain(s.at(u0 + 1.8, ys[f] + 0.0, -1.28), s.N, 2.6, b.rng.uniform(1.5, 5))
    b.ivy_column(s, 0.05, bx, 0, ys[-1] + 0.45)
    b.ivy_column(faces["n"], 7 * bx, 8 * bx, 0, ys[-1] + 0.45)
    terrace(b, x0, z0, nx * bx, nz * bz, ys[-1])
    h = b.m.heap((2.5, 8.0), (8.5, 6.5), 4.6, seed=4)
    b.slabs_on(h, (2.5, 7.0), 4.5, 7)
    b.debris(h, (2.5, 8.5), 8.0, 42)
    h2 = b.m.heap((3.0, 0.0), (7.0, 5.0), 3.2, seed=9)
    b.debris(h2, (3, 0), 5.0, 14)
    b.apron(x0, z0, nx * bx, nz * bz)
    b.foot(x0, z0, nx * bx, nz * bz)
    b.finish(folder)


def roof_access(b, x, z, y, w=2.8, d=2.6):
    """Small stair housing on a flat roof, door ajar."""
    if not b.ok(np.array([vec(x + i * w / 2, y, z + j * d / 2) for i in (-1, 1) for j in (-1, 1)]), 0.2):
        return
    for key in "snew":
        fc = Face(key, x - w / 2, z - d / 2, w, d)
        p = rect(0, y - 0.05, fc.W, y + 2.5)
        if key == "s":
            p = p.difference(rect(0.8, y - 1, 1.75, y + 2.05))
        b.m.plate(p, fc.O, fc.U, UP, 0.18, CRACKED, back=RENDER, chips=0.6)
    b.slab(rect(x - w / 2 - 0.2, z - d / 2 - 0.2, x + w / 2 + 0.2, z + d / 2 + 0.3), y + 2.68, 0.18, field=False, rebar=0, chips=0.8)
    b.m.box((x - w / 2 + 0.55, y + 1.0, z + d / 2 + 0.35), (0.92, 2.0, 0.05), RUST, SAGE, x=vec(0.35, 0, 1))
    b.meta["anchors"].append(vec(x, y + 2.9, z))


def tank(b, x, z, y, r=1.0, h=2.2):
    if not b.ok(vec(x, y, z), 0.0):
        return
    for i in (-1, 1):
        for j in (-1, 1):
            b.m.bar(vec(x + i * r * 0.7, y, z + j * r * 0.7), vec(x + i * r * 0.7, y + 1.7, z + j * r * 0.7), 0.1, 0.1, RUST)
            b.m.bar(vec(x + i * r * 0.7, y + 0.1, z + j * r * 0.7), vec(x - i * r * 0.7, y + 1.6, z + j * r * 0.7), 0.05, 0.05, RUST)
    b.m.lathe((x, y + 1.7, z), [(0, 0), (r, 0), (r * 1.02, 0.03), (r, 0.06), (r, h * 0.5), (r * 1.02, h * 0.5 + 0.03), (r, h * 0.5 + 0.06), (r, h), (r * 1.06, h), (r * 1.06, h + 0.06), (0, h + 0.55)], PLANKS, GREY, 18, solid=True)
    b.meta["anchors"].append(vec(x, y + h + 2.4, z))


def mast(b, x, z, y, h=6.0):
    if not b.ok(vec(x, y, z), 0.0):
        return
    with b.m.fine():
        tip = vec(x + b.rng.uniform(-0.6, 0.6), y + h, z + b.rng.uniform(-0.6, 0.6))
        b.m.rod([vec(x, y, z), tip], 0.05, RUST, 0, 5, 0.5)
        for k in range(5):
            c = vec(x, y, z) + (tip - vec(x, y, z)) * (0.72 + k * 0.06)
            b.m.rod([c - vec(0.7 - k * 0.1, 0.05, 0), c + vec(0.7 - k * 0.1, 0, 0)], 0.012, RUST, 0, 3)
        for a in range(3):
            q = vec(x + 1.8 * np.cos(a * 2.1), y, z + 1.8 * np.sin(a * 2.1))
            b.m.rod([q, vec(x, y, z) + (tip - vec(x, y, z)) * 0.6], 0.006, RUST, IRON, 3)
    b.meta["anchors"].append(tip)


def drain(b, face, u, y0, y1, tint=GREY):
    ys = np.arange(y0, y1, 0.5)
    f = b.F(np.array([face.at(u, y) for y in ys]), -0.1)
    dead = np.nonzero(f < 0)[0]
    top = y1 if len(dead) == 0 else ys[dead[0]] - 0.3
    if top - y0 > 2:
        pts = [face.at(u, y0 + 0.2, -0.32), face.at(u, y0 + 0.45, -0.1), face.at(u, top, -0.1)]
        b.m.rod(pts, 0.055, RUST, tint, 7)
        with b.m.fine():
            for y in np.arange(y0 + 1.2, top, 2.4):
                b.m.bar(face.at(u - 0.09, y, -0.1), face.at(u + 0.09, y, -0.1), 0.14, 0.05, RUST, IRON)


def shopfront(b, u0, u1, y, h, base=0.0, sign=True):
    """Opening of a shop: frame, transom, shutter or gaping hole, and a blank fascia above."""
    def fn(fc, a, c, d, e):
        r = b.rng.random()
        if r < 0.34:
            b.blind(fc, a + 0.05, e, d - 0.05, b.rng.uniform(0.6, (e - y) * 0.95), 0.12, [GREY, SAGE, SLATEBLUE, BROWN][b.rng.integers(4)])
        elif r < 0.8:
            b.window(fc, a, max(c, y + 0.02), d, e, d=0.2, cols=max(2, int(round((d - a) / 1.5))), transom=True, frame=(PLANKS, [TEAL, OXBLOOD, SAGE, IRON][b.rng.integers(4)]), t=0.08)
        if sign and b.rng.random() < 0.7:
            w = d - a
            tint = [NAVY, RED, TEAL, OCHRE, CREAM, OXBLOOD][b.rng.integers(6)]
            k = b.rng.uniform(-0.03, 0.03) if b.rng.random() < 0.7 else 0.16
            p, q = fc.at(a, e + 0.32 - k * w / 2, -0.08), fc.at(d, e + 0.32 + k * w / 2, -0.08)
            b.m.bar(p, q, 0.09, 0.5, PLANKS, tint, wear=0.45)
            if b.rng.random() < 0.5:
                awning(b, fc, a, d, e + 0.02, tint)
    return [(rect(u0, y - (1 if base == 0 else -base), u1, y + h), fn)]


def awning(b, fc, u0, u1, v, tint):
    """Bare frame of a shop awning with a few rags of cloth."""
    out = b.rng.uniform(1.0, 1.4)
    with b.m.fine():
        for u in np.linspace(u0 + 0.1, u1 - 0.1, max(2, int((u1 - u0) / 1.6) + 1)):
            b.m.rod([fc.at(u, v, 0), fc.at(u, v - 0.55, -out)], 0.014, RUST, IRON, 4)
        b.m.rod([fc.at(u0 + 0.1, v - 0.55, -out), fc.at(u1 - 0.1, v - 0.55, -out)], 0.016, RUST, IRON, 4)


def barre_b(folder):
    """Six-storey slab whose western end slid down into its own rubble."""
    b = Building("barre_b", 23)
    x0, z0, nx, bx, nz, bz = -13.0, -5.4, 7, 3.72, 2, 5.4
    hs = [3.2] + [2.85] * 5
    H = 0.12 + sum(hs)
    b.F.slope((-1, 0.15), 1.5, 12.5, H + 3, 2.2, 0.8, 1.5)
    b.F.bite((9.5, H + 1, 5.0), (3.4, 4.6, 4.0), 0.25)

    def wall(face, u, v):
        if v < 3.3:
            return (CONCRETE, 0)
        return (RENDER, 0) if int(u // bx) % 3 != 1 else (RENDER, SAGE)

    def opening(face, k, f, u0, u1, y, h):
        m = (u0 + u1) / 2
        if face.key in "ew":
            return [] if k == 0 or f == 0 else [(rect(m - 0.45, y + 1.0, m + 0.45, y + 2.1), lambda *a: b.window(*a, cols=1, transom=False))]
        if f == 0:
            return shopfront(b, u0 + 0.35, u1 - 0.35, y, 2.45, base=0 if k % 2 else 0.5) if face.key == "s" else [(rect(m - 1, y + 1.2, m + 1, y + 2.3), None)]
        def unit(*a):
            b.window(*a, cols=3, transom=False)
            if b.rng.random() < 0.35:
                b.blind(a[0], a[1], a[4], a[3], b.rng.uniform(0.3, 1.4), 0.05, [CREAM, GREY][b.rng.integers(2)])
        return [(rect(u0 + 0.55, y + 0.9, u1 - 0.55, y + 2.3), unit)]
    ys, faces = block(b, x0, z0, nx, bx, nz, bz, 0.12, hs, wall, opening, ivy=[("s", 5), ("n", 1)], holes=[("s", 15.5, 11, 1.2), ("n", 12, 8, 1.6)],
                      well=(x0 + 5 * bx + 0.3, z0 + 0.4, x0 + 5 * bx + 2.8, z0 + 5.1), parapet=0.35, folds=(2, 3))
    for f in range(1, 6):
        b.stairs(x0 + 5 * bx + 0.3, z0 + 0.4, 2.5, 4.7, ys[f - 1], ys[f])
        for k in (3, 4, 6):
            if b.rng.random() < 0.75:
                b.balcony(faces["s"], k * bx + 0.3, (k + 1) * bx - 0.3, ys[f], 1.1, "rail" if k != 4 else "solid", IRON if k != 4 else CREAM, bias=0.0)
    for v in ys[2:]:
        b.moulding(faces["s"], v - 0.14, [(0, 0), (0.06, 0.02), (0.06, 0.18), (0, 0.2)], CONCRETE)
    b.ivy_column(faces["s"], 5 * bx, 6 * bx, 0, ys[-1] + 0.35)
    b.ivy_column(faces["n"], bx, 2 * bx, 0, ys[-1] + 0.35)
    drain(b, faces["s"], 7 * bx - 0.3, 0, ys[-1])
    roof_access(b, x0 + 5.35 * bx, z0 + 3.4, ys[-1])
    terrace(b, x0, z0, nx * bx, nz * bz, ys[-1])
    h = b.m.heap((-9.5, 1.5), (9.5, 9.0), 4.2, seed=6)
    b.slabs_on(h, (-8.5, 1.5), 6.0, 9)
    b.debris(h, (-10, 2), 9.0, 46)
    b.apron(x0, z0, nx * bx, nz * bz)
    b.foot(x0 - 2, z0, nx * bx + 2, nz * bz)
    b.finish(folder)


def bureaux_a(folder):
    """Eleven-storey office block, glass skin mostly gone, top sheared off along a diagonal."""
    b = Building("bureaux_a", 31)
    x0, z0, nx, bx, nz, bz = -10.0, -9.5, 4, 5.0, 4, 4.75
    hs = [4.6] + [3.45] * 10
    H = 0.12 + sum(hs)
    b.F.slope((0.5, 0.85), -9, 13, H + 5, H * 0.52, 1.0, 2.2)
    b.F.bite((11, 15.5, 6), (6.5, 6.5, 7.0), 0.22)

    def wall(face, u, v):
        return (CONCRETE, 0) if v < 4.7 else (CRACKED, 0)

    def opening(face, k, f, u0, u1, y, h):
        if f == 0:
            return [(rect(u0 + 0.35, y - 1, u1 - 0.35, y + 3.7), (lambda *a: b.window(a[0], a[1], 0.15, a[3], a[4], d=0.25, cols=3, transom=True, frame=(RUST, IRON), t=0.09)) if b.rng.random() < 0.55 else None)]
        def unit(*a):
            b.window(*a, d=0.2, cols=4, transom=True, frame=(RUST, IRON), t=0.07)
            if b.rng.random() < 0.2:
                b.blind(a[0], a[1], a[4], a[3], b.rng.uniform(0.3, 1.0), 0.3, CREAM)
        return [(rect(u0 + 0.12, y + 0.95, u1 - 0.12, y + 3.0), unit)]
    ys, faces = block(b, x0, z0, nx, bx, nz, bz, 0.12, hs, wall, opening, ivy=[("w", 0), ("n", 3)], thick=0.24, partitions=0.35,
                      holes=[("w", 11.0, 20.5, 2.0), ("s", 6.0, 9.6, 1.6), ("s", 14.5, 27.5, 1.8), ("e", 5.0, 30.0, 2.0)],
                      well=(x0 + bx + 0.3, z0 + 0.4, x0 + bx + 3.1, z0 + 5.6), folds=(1, 3), col=0.5, parapet=0.6)
    for f in range(1, 11):
        b.stairs(x0 + bx + 0.3, z0 + 0.4, 2.8, 5.2, ys[f - 1], ys[f])
    # Projecting fins and floor bands draw the grid of the facade.
    for key in "snew":
        fc = faces[key]
        nb = nx if key in "ns" else nz
        span = fc.W / nb
        for v in ys[1:]:
            b.moulding(fc, v - 0.32, [(0, 0), (0.16, 0.03), (0.16, 0.3), (0, 0.34)], CONCRETE, block=(3, 6))
        for k in range(nb + 1):
            for lo, hi in zip(ys[1:-1], ys[2:]):
                p = np.array([fc.at(min(max(k * span, 0.15), fc.W - 0.15), v, -0.2) for v in (lo, hi)])
                if b.ok(p, 0.0) and b.rng.random() > 0.05:
                    b.m.bar(p[0], p[1] + UP * 0.02, 0.22, 0.34, CONCRETE, up=fc.N, caps=False)
    b.ivy_column(faces["w"], 0.3, bz - 0.2, 0, ys[-1] + 0.6)
    b.ivy_column(faces["n"], 3 * bx + 0.2, 4 * bx - 0.3, 0, ys[-1] + 0.6)
    roof_access(b, x0 + 2.0 * bx - 2.6, z0 + 2.4, ys[-1])
    tank(b, x0 + 2.3, z0 + 8.5, ys[-1])
    mast(b, x0 + 3 * bx, z0 + 2.0, ys[-1], 7)
    terrace(b, x0, z0, nx * bx, nz * bz, ys[-1])
    h = b.m.heap((9.5, 9.5), (9.0, 8.5), 4.0, seed=2)
    b.slabs_on(h, (9, 9), 5.5, 8)
    b.debris(h, (9.5, 10), 8.5, 48)
    b.apron(x0, z0, nx * bx, nz * bz)
    b.foot(x0, z0, nx * bx, nz * bz)
    b.finish(folder)


def bureaux_b(folder):
    """Seven storeys split by a vertical slice: rooms and floors in section above the square."""
    b = Building("bureaux_b", 37)
    x0, z0, nx, bx, nz, bz = -9.0, -10.5, 4, 4.5, 5, 4.2
    hs = [4.4] + [3.3] * 6
    H = 0.12 + sum(hs)
    b.F.cut((-6.2, 0, 0), (-1, 0.10, 0.12), 1.3)
    b.F.slope((-0.4, 1), 0, 11, H + 4, H * 0.62, 1.2, 1.6)

    def wall(face, u, v):
        return (ASHLAR, 0) if v < 4.5 else (RENDER, 0)

    def opening(face, k, f, u0, u1, y, h):
        if f == 0:
            return shopfront(b, u0 + 0.5, u1 - 0.5, y, 3.0, sign=False)
        out = []
        for i in (0, 1):
            a = u0 + 0.35 + i * bx * 0.46 if face.key in "ns" else u0 + 0.3 + i * bz * 0.46
            out.append((rect(a, y + 0.75, a + 1.45, y + 2.75), lambda *q: b.window(*q, d=0.24, cols=2, transom=True, frame=(PLANKS, WHITE))))
        return out
    ys, faces = block(b, x0, z0, nx, bx, nz, bz, 0.12, hs, wall, opening, ivy=[("s", 3), ("e", 4)], thick=0.34, partitions=0.95, floor_bias=0.9,
                      holes=[("s", 9.0, 13.0, 1.4), ("e", 6.0, 17.0, 1.7), ("n", 12.0, 10.0, 1.3)],
                      well=(x0 + 2 * bx + 0.3, z0 + 0.45, x0 + 2 * bx + 3.0, z0 + 5.4), folds=(2, 3), col=0.45, parapet=0.9)
    for f in range(1, 7):
        b.stairs(x0 + 2 * bx + 0.3, z0 + 0.45, 2.7, 4.95, ys[f - 1], ys[f])
    for key in "sne":
        fc = faces[key]
        b.moulding(fc, ys[1] - 0.25, [(0, 0), (0.12, 0.05), (0.3, 0.2), (0.3, 0.32), (0, 0.4)], ASHLAR)
        b.moulding(fc, ys[-1] - 0.1, [(0, 0), (0.15, 0.06), (0.22, 0.2), (0.5, 0.34), (0.5, 0.46), (0, 0.55)], ASHLAR)
        nb = nx if key in "ns" else nz
        for k in range(nb + 1):
            u = min(max(k * fc.W / nb, 0.25), fc.W - 0.25)
            for lo, hi in zip(ys[1:-1], ys[2:]):
                p = np.array([fc.at(u, v, -0.06) for v in (lo + 0.18, hi - 0.1)])
                if b.ok(p, -0.1):
                    b.m.bar(p[0], p[1], 0.5, 0.18, RENDER, up=fc.N)
    b.ivy_column(faces["s"], 3 * bx, 4 * bx - 0.3, 0, ys[-1] + 0.9)
    b.ivy_column(faces["e"], 4 * bz, 5 * bz - 0.2, 0, ys[-1] + 0.9)
    roof_access(b, x0 + 2 * bx + 1.6, z0 + 3.0, ys[-1])
    mast(b, x0 + 3.6 * bx, z0 + 4, ys[-1], 5)
    terrace(b, x0, z0, nx * bx, nz * bz, ys[-1])
    h = b.m.heap((-9.5, 2.0), (7.0, 11.5), 4.4, seed=8)
    b.slabs_on(h, (-9.0, 2.0), 6.0, 9)
    b.debris(h, (-10, 2.5), 9.5, 50)
    b.apron(x0, z0, nx * bx, nz * bz)
    b.foot(x0 - 1.5, z0, nx * bx + 1.5, nz * bz)
    b.finish(folder)


def mansard(b, x0, z0, w, d, y, h1=3.4, inset=1.5, h2=1.3, dormers=(), layer=SLATE):
    """Slate mansard: steep lower slope with dormers, low upper slope, timbers where it has caved in."""
    for key in "snew":
        fc = Face(key, x0, z0, w, d)
        W = fc.W
        V = unit(UP * h1 - fc.N * inset)
        L = np.hypot(h1, inset)
        poly = Polygon([(-0.25, -0.12), (W + 0.25, -0.12), (W - inset, L), (inset, L)])
        for u in dormers:
            if key in "ns":
                poly = poly.difference(rect(u - 0.75, 0.55, u + 0.75, L * 0.86))
        N = np.cross(fc.U, V)
        b.m.plate(poly, fc.at(0, y), fc.U, V, 0.09, layer, back=PLANKS, back_tint=BROWN, rim=PLANKS, brk=PLANKS, field=b.F, bias=-0.5, bevel=0.0, chips=0.7, res=0.3, rough=0.09)
        for u in np.arange(0.4, W - 0.3, 0.9):
            top = 1.0 if inset < u < W - inset else max(0.0, min(u, W - u) / inset)
            p = np.array([fc.at(u, y, 0) + V * s * L * top - N * 0.17 for s in np.linspace(0, 1, 6)])
            alive = b.F(p, 0.6) > 0
            k = int(np.argmin(alive)) if not alive.all() else 6
            if k >= 2:
                b.m.bar(p[0], p[k - 1], 0.09, 0.14, PLANKS, BROWN, up=N)
        if key in "ns":
            for u in dormers:
                o = fc.at(u, y + 0.75, 0.42)
                if not b.ok(np.array([o, o + UP * 2]), -0.4):
                    continue
                with_top = o + UP * 1.75
                for s in (-0.66, 0.66):
                    b.m.box(o + fc.U * s + UP * 0.8 - fc.N * 0.35, (0.16, 1.75, 1.0), PLANKS, WHITE, x=fc.U)
                b.m.bar(with_top - fc.U * 0.95 + fc.N * 0.12, with_top + fc.U * 0.95 + fc.N * 0.12, 0.34, 0.16, ASHLAR)
                for s in (-1, 1):
                    q = unit(fc.U * s + UP * 0.55)
                    b.m.plate(rect(-0.05, -0.2, 1.1, 1.5), with_top + UP * 0.62 * 1.0 - fc.N * -0.18, (fc.U * s * 0.87 - UP * 0.49) * 1.0, (-fc.N if s > 0 else -fc.N), 0.06, layer, chips=0.5, bevel=0.0) if s > 0 else \
                        b.m.plate(rect(-1.1, -0.2, 0.05, 1.5), with_top + UP * 0.62 - fc.N * -0.18, fc.U * 0.87 + UP * 0.49, -fc.N, 0.06, layer, chips=0.5, bevel=0.0)
                fc2 = Face(key, x0, z0, w, d)
                fc2.O = fc.O - fc.N * 0.36
                b.window(fc2, u - 0.58, y + 0.8, u + 0.58, y + 2.35, d=0.0, cols=2, transom=True)
    # Upper slope: two flat hips simplified to a low ridge.
    ya = y + h1
    x1, z1, ww, dd = x0 + inset, z0 + inset, w - 2 * inset, d - 2 * inset
    for s in (-1, 1):
        V = unit(vec(0, h2, -s * dd / 2))
        O = vec(x1 if s > 0 else x1 + ww, ya, z1 + (dd if s > 0 else 0))
        U = vec(1, 0, 0) * s
        b.m.plate(rect(-0.15, -0.15, ww + 0.15, np.hypot(h2, dd / 2)), O, U, V, 0.08, layer, back=PLANKS, back_tint=BROWN, rim=PLANKS, brk=PLANKS, field=b.F, bias=-0.7, bevel=0.0, rough=0.09, res=0.3)
        for u in np.arange(0.3, ww, 1.1):
            a, c = O + U * u - UP * 0.16, O + U * u + V * np.hypot(h2, dd / 2) - UP * 0.16
            if b.ok(np.array([a, c]), 0.4):
                b.m.bar(a, c, 0.09, 0.14, PLANKS, BROWN)
    for x in (x1, x1 + ww):
        sg = 1 if x > x1 else -1
        t = Polygon([(-dd / 2, 0), (dd / 2, 0), (0, h2)])
        b.m.plate(t, vec(x, ya, z1 + dd / 2), vec(0, 0, -sg), UP, 0.1, PLASTER, field=b.F, bias=-0.7)


def chimney(b, x, z, y0, y1, w=0.6, d=1.8, pots=4, brickwork=BRICK):
    if not b.ok(vec(x, y0, z), 0.0):
        return
    for key in "snew":
        fc = Face(key, x - w / 2, z - d / 2, w, d)
        b.m.plate(rect(0, y0, fc.W, y1), fc.O, fc.U, UP, 0.15, brickwork, back_face=False, chips=1.2)
    b.slab(rect(x - w / 2 - 0.08, z - d / 2 - 0.08, x + w / 2 + 0.08, z + d / 2 + 0.08), y1 + 0.12, 0.13, field=False, rebar=0, top=(ASHLAR, 0), min_area=0.1)
    for k in range(pots):
        if b.rng.random() < 0.8:
            b.m.lathe((x, y1 + 0.1, z - d / 2 + d * (k + 0.5) / pots), [(0.13, 0), (0.12, 0.1), (0.1, 0.4), (0.13, 0.44), (0.13, 0.5), (0.09, 0.5)], PLANKS, BROWN, 10)
    b.meta["anchors"].append(vec(x, y1 + 0.5, z))


def ancien(b, x0, z0, nx, bx, nz, bz, gf, floors, ivy, holes, well=None, shutters=SAGE, balconies=(2,), seed_roof=True, dormers=None, chim=()):
    """Nineteenth-century apartment house: ashlar base, stucco floors, cornice, slate mansard."""
    hs = [gf] + [3.25] * floors
    b.meta["style"] = "ancien"

    def wall(face, u, v):
        if face.key in "ew":
            return (PLASTER, 0) if v > gf else (ASHLAR, 0)
        return (ASHLAR, 0) if v < gf + 0.2 else (CRACKED, 0)

    def opening(face, k, f, u0, u1, y, h):
        m = (u0 + u1) / 2
        if face.key in "ew":
            return []
        if f == 0:
            if face.key == "s":
                return [(arch(u0 + 0.45, y - 1, u1 - 0.45, y + gf - 0.75, 0.55), shopfront(b, u0 + 0.45, u1 - 0.45, y, gf - 1.4, sign=b.rng.random() < 0.6)[0][1])]
            return [(rect(m - 0.5, y - 1, m + 0.5, y + 2.2), None)] if k == 1 else [(rect(m - 0.55, y + 1.1, m + 0.55, y + 2.7), lambda *a: b.window(*a))]
        tall = f in balconies

        def unit(fc, a, c, d, e, tall=tall):
            b.window(fc, a, c, d, e, d=0.24, cols=2, transom=True, frame=(PLANKS, CREAM))
            if b.rng.random() < 0.7 and fc.key == "s":
                b.shutters(fc, a, c, d, e, shutters)
            # Moulded surround, sill and lintel.
            for s in (a - 0.1, d + 0.1):
                b.m.bar(fc.at(s, c, -0.015), fc.at(s, e, -0.015), 0.18, 0.08, ASHLAR, up=fc.N, caps=False)
            b.m.bar(fc.at(a - 0.24, e + 0.12, -0.04), fc.at(d + 0.24, e + 0.12, -0.04), 0.16, 0.24, ASHLAR)
            if fc.key == "s" and f % 2 == 0:
                b.moulding(fc, e + 0.24, [(0, 0), (0.1, 0.03), (0.2, 0.1), (0.2, 0.16), (0, 0.2)], ASHLAR, u0=a - 0.3, u1=d + 0.3, block=(9, 10), bias=0)
            if not tall:
                b.m.bar(fc.at(a - 0.14, c - 0.05, -0.05), fc.at(d + 0.14, c - 0.05, -0.05), 0.26, 0.1, ASHLAR)
                with b.m.fine():
                    if fc.key == "s" and b.rng.random() < 0.6:
                        b.railing(fc.at(a, c + 0.02, -0.06), fc.at(d, c + 0.02, -0.06), 0.42, IRON, 0.11, solid=False)
        lo = y + (0.08 if tall else 0.62)
        return [(rect(m - 0.56, lo, m + 0.56, y + 2.55), unit)]
    ys, faces = block(b, x0, z0, nx, bx, nz, bz, 0.12, hs, wall, opening, ivy=ivy, thick=0.42, partitions=0.95, columns=False, holes=holes,
                      well=well, folds=(1, 2), slab_t=0.3, floor_bias=0.55, under=(RENDER, WHITE), top_floor=(FLOOR, 0))
    s, n = faces["s"], faces["n"]
    for f in balconies:
        ok = [k for k in range(nx) if ("s", k) not in ivy]
        for k in ok:
            b.balcony(s, k * bx + 0.02, (k + 1) * bx - 0.02, ys[f], 0.75, "rail", IRON, bias=-0.1, t=0.16, layer=ASHLAR)
            for q in (0.25, 0.75):
                c = s.at((k + q) * bx, ys[f] - 0.42, -0.24)
                if b.ok(c, -0.1):
                    b.m.box(c, (0.2, 0.5, 0.48), ASHLAR, x=s.U)
    for fc in (s, n):
        b.moulding(fc, ys[1] - 0.3, [(0, 0), (0.08, 0.04), (0.22, 0.16), (0.22, 0.28), (0, 0.36)], ASHLAR)
        b.moulding(fc, ys[-1] - 0.62, [(0, 0), (0.1, 0.05), (0.14, 0.24), (0.42, 0.4), (0.46, 0.58), (0, 0.64)], ASHLAR)
        with b.m.fine():
            for u in np.arange(0.3, fc.W, 0.55):
                p = fc.at(u, ys[-1] - 0.38, -0.16)
                if b.ok(p, -0.1) and b.rng.random() > 0.06:
                    b.m.box(p, (0.14, 0.22, 0.2), ASHLAR, x=fc.U)
    for f in range(1, floors + 1):
        if well is not None:
            b.stairs(well[0], well[1], well[2] - well[0], well[3] - well[1], ys[f - 1], ys[f], layer=FLOOR)
    mansard(b, x0, z0, nx * bx, nz * bz, ys[-1], dormers=dormers if dormers is not None else [(k + 0.5) * bx for k in range(nx)])
    for x, z, d in chim:
        chimney(b, x, z, ys[-1] - 0.5, ys[-1] + 6.2, d=d)
    drain(b, s, 0.25, 0, ys[-1] - 0.5)
    drain(b, s, s.W - 0.25, 0, ys[-1] - 0.5)
    return ys, faces


def ancien_a(folder):
    """Six bays on the street, the corner torn away down to the first floor."""
    b = Building("ancien_a", 41)
    x0, z0, nx, bx, nz, bz = -10.8, -6.2, 6, 3.6, 2, 6.2
    H = 0.12 + 4.3 + 3.25 * 4
    b.F.bite((12.5, H + 1.5, 5.5), (9.5, 15.0, 9.5), 0.2)
    b.F.bite((-3.5, H + 5.0, 1.0), (4.0, 4.2, 5.5), 0.3)
    ys, faces = ancien(b, x0, z0, nx, bx, nz, bz, 4.3, 4, [("s", 0), ("n", 5)], [("s", 9.0, 11.5, 1.3), ("n", 9.0, 10.5, 1.6), ("w", 6.0, 13.0, 1.4)],
                       well=(x0 + 3 * bx + 0.3, z0 + 0.6, x0 + 3 * bx + 2.9, z0 + 5.4), balconies=(1, 3), chim=((x0 + 1.0, 0, 2.2), (x0 + 3 * bx, -1.5, 1.8)))
    b.ivy_column(faces["s"], 0.1, bx, 0, ys[-1])
    b.ivy_column(faces["n"], 5 * bx, 6 * bx, 0, ys[-1])
    b.meta["roofs"] = b.meta["roofs"][:0]
    h = b.m.heap((9.5, 7.0), (8.5, 7.0), 4.4, seed=5)
    b.slabs_on(h, (8.5, 6), 5.0, 6)
    b.debris(h, (9.5, 7.5), 8.0, 60, sizes=(0.35, 1.2), layers=(ASHLAR, BRICK, PLASTER, CRACKED))
    b.apron(x0, z0, nx * bx, nz * bz, layer=ASHLAR)
    b.foot(x0, z0, nx * bx, nz * bz)
    b.finish(folder)


def ancien_b(folder):
    """Narrow four-bay house with a caved-in roof; also stands drowned in the basin."""
    b = Building("ancien_b", 43)
    x0, z0, nx, bx, nz, bz = -7.2, -5.8, 4, 3.6, 2, 5.8
    H = 0.12 + 4.0 + 3.25 * 3
    b.F.bite((-3.5, H + 4.5, -3.5), (7.0, 5.5, 6.5), 0.25)
    b.F.bite((8.0, 9.0, -6.5), (4.2, 5.5, 4.0), 0.2)
    ys, faces = ancien(b, x0, z0, nx, bx, nz, bz, 4.0, 3, [("s", 3), ("n", 3)], [("s", 3.5, 8.0, 1.1), ("e", 6.0, 8.0, 1.5)], shutters=OXBLOOD,
                       well=(x0 + 2 * bx + 0.3, z0 + 0.6, x0 + 2 * bx + 2.8, z0 + 5.2), balconies=(1,), chim=((x0 + nx * bx - 1.0, 0.5, 2.0),))
    b.ivy_column(faces["s"], 3 * bx, 4 * bx - 0.1, 0, ys[-1])
    b.ivy_column(faces["n"], 3 * bx, 4 * bx - 0.1, 0, ys[-1])
    b.meta["roofs"] = []
    h = b.m.heap((6.5, -7.0), (6.0, 5.0), 2.8, seed=3)
    b.debris(h, (6.5, -7.5), 5.5, 36, sizes=(0.3, 1.1), layers=(ASHLAR, BRICK, PLASTER, CRACKED))
    b.apron(x0, z0, nx * bx, nz * bz, layer=ASHLAR)
    b.foot(x0, z0, nx * bx, nz * bz)
    b.finish(folder)


def brique(folder):
    """Brick workshop house: gables, relieving arches, roof half fallen in."""
    b = Building("brique", 47)
    x0, z0, nx, bx, nz, bz = -6.0, -7.5, 3, 4.0, 3, 5.0
    hs = [3.9, 3.3, 3.2]
    H = 0.12 + sum(hs)
    b.F.bite((5.0, H + 3.0, 7.0), (6.5, 8.0, 7.5), 0.22)

    def wall(face, u, v):
        return (BRICK, 0) if v > 1.0 else (CONCRETE, 0)

    def opening(face, k, f, u0, u1, y, h):
        m = (u0 + u1) / 2
        if f == 0:
            if (face.key, k) in (("e", 1), ("w", 1)):
                return [(arch(m - 1.4, y - 1, m + 1.4, y + 3.1, 0.6), None)]
            return [(arch(m - 0.8, y + 1.0, m + 0.8, y + 3.0, 0.3), lambda *a: b.window(a[0], a[1], a[2], a[3], a[4] - 0.25, cols=3, transom=True, frame=(RUST, IRON), t=0.045))]
        return [(arch(m - 0.75, y + 0.8, m + 0.75, y + 2.6, 0.25), lambda *a: (b.window(a[0], a[1], a[2], a[3], a[4] - 0.2, cols=3, transom=True, frame=(RUST, IRON), t=0.045),
                                                                               b.m.bar(a[0].at(a[1] - 0.15, a[2] - 0.05, -0.04), a[0].at(a[3] + 0.15, a[2] - 0.05, -0.04), 0.24, 0.1, CONCRETE)))]
    ys, faces = block(b, x0, z0, nx, bx, nz, bz, 0.12, hs, wall, opening, ivy=[("w", 0), ("e", 2)], thick=0.4, partitions=0.4, columns=False, holes=[("w", 9.0, 7.5, 1.2)],
                      well=(x0 + 0.5, z0 + 5.4, x0 + 3.1, z0 + 9.6), folds=(1, 2), under=(PLANKS, BROWN), top_floor=(FLOOR, 0), slab_t=0.24, room_cell=False)
    for f in range(1, 3):
        b.stairs(x0 + 0.5, z0 + 5.4, 2.6, 4.2, ys[f - 1], ys[f], layer=FLOOR)
    y = ys[-1]
    w, d = nx * bx, nz * bz
    rise = 3.4
    for key in "sn":
        fc = Face(key, x0, z0, w, d)
        g = Polygon([(0, y), (w, y), (w, y + 0.3), (w / 2, y + rise + 0.35), (0, y + 0.3)]).difference(shapely.Point(w / 2, y + 1.6).buffer(0.55))
        b.m.plate(g, fc.O, fc.U, UP, 0.4, BRICK, back=BRICK, field=b.F, bias=-0.2, brk=BRICK)
    for s in (-1, 1):
        L = np.hypot(rise, w / 2)
        V = unit(vec(-s * w / 2, rise, 0))
        O = vec(s * w / 2, y + 0.05, z0 + (0 if s < 0 else d))
        U = vec(0, 0, 1) if s < 0 else vec(0, 0, -1)
        b.m.plate(rect(-0.2, -0.35, d + 0.2, L), O, U, V, 0.08, SLATE, back=PLANKS, back_tint=BROWN, brk=PLANKS, rim=PLANKS, field=b.F, bias=-0.4, bevel=0, rough=0.1, res=0.3)
        for u in np.arange(0.5, d, 1.15):
            p = np.array([O + U * u + V * L * k - UP * 0.17 for k in np.linspace(0, 1, 6)])
            al = b.F(p, 0.9) > 0
            k = 6 if al.all() else int(np.argmin(al))
            if k >= 2:
                b.m.bar(p[0], p[k - 1], 0.1, 0.16, PLANKS, BROWN)
    chimney(b, x0 + 3.0, z0 + 5.0, y - 0.3, y + 4.6, d=1.2, pots=2)
    for key in "ew":
        b.moulding(faces[key], y - 0.3, [(0, 0), (0.08, 0.02), (0.08, 0.1), (0.16, 0.12), (0.16, 0.24), (0, 0.3)], BRICK)
        b.moulding(faces[key], ys[1] - 0.15, [(0, 0), (0.05, 0.01), (0.05, 0.16), (0, 0.2)], BRICK)
    b.ivy_column(faces["w"], 0.1, bz - 0.1, 0, y)
    b.meta["roofs"] = []
    h = b.m.heap((5.5, 8.5), (6.5, 5.5), 3.0, seed=12)
    b.debris(h, (5.5, 8.5), 6.0, 44, sizes=(0.25, 0.9), layers=(BRICK, BRICK, PLASTER))
    b.apron(x0, z0, w, d)
    b.foot(x0, z0, w, d)
    b.finish(folder)


def tour_a(folder):
    """Fourteen-storey housing tower with a wound half-way up that lets the sun through."""
    b = Building("tour_a", 53)
    x0, z0, nx, bx, nz, bz = -7.4, -7.4, 4, 3.7, 4, 3.7
    hs = [3.6] + [2.85] * 14
    H = 0.12 + sum(hs)
    b.F.bite((-7.5, 24.0, 5.5), (8.5, 7.5, 7.5), 0.2)
    b.F.bite((6.5, 26.0, -7.0), (4.8, 6.0, 5.0), 0.2)
    b.F.slope((1, 0.35), 0, 9, H + 4, H - 13, 1.0, 1.6)

    def wall(face, u, v):
        k = int(u // 3.7)
        if v < 3.7:
            return (CONCRETE, 0)
        return (CRACKED, 0) if k in (0, 3) else (RENDER, OCHRE if face.key in "ns" else 0)

    def opening(face, k, f, u0, u1, y, h):
        m = (u0 + u1) / 2
        if f == 0:
            return [(rect(u0 + 0.45, y - 1, u1 - 0.45, y + 2.7), None)] if k in (1, 2) else [(rect(m - 0.9, y + 1.3, m + 0.9, y + 2.4), None)]
        def unit(*a):
            b.window(*a, cols=2, transom=False)
            if b.rng.random() < 0.3:
                b.blind(a[0], a[1], a[4], a[3], b.rng.uniform(0.3, 1.3), 0.05, [CREAM, GREY, SAGE][b.rng.integers(3)])
        if k in (0, 3):
            return [(rect(m - 0.8, y + 0.05, m + 0.8, y + 2.2), unit)]
        return [(rect(m - 0.85, y + 0.95, m + 0.85, y + 2.2), unit)]
    ys, faces = block(b, x0, z0, nx, bx, nz, bz, 0.12, hs, wall, opening, ivy=[("s", 2), ("e", 1)], partitions=0.8, parapet=0.7, folds=(0, 2), floor_bias=0.8,
                      holes=[("s", 11.0, 12.0, 1.3), ("n", 6.0, 33.0, 1.6), ("e", 12.0, 9.0, 1.2)], well=(x0 + bx + 0.3, z0 + bz + 0.3, x0 + bx + 2.8, z0 + bz + 5.0))
    for f in range(1, 14):
        b.stairs(x0 + bx + 0.3, z0 + bz + 0.3, 2.5, 4.7, ys[f - 1], ys[f])
        for key in "snew":
            for k in (0, 3):
                if b.rng.random() < 0.86:
                    b.balcony(faces[key], k * bx + 0.15, (k + 1) * bx - 0.15, ys[f], 1.15, "panel" if f % 3 else "rail", [CREAM, TURQUOISE, PINK][f % 3] if f % 3 else IRON, bias=-0.1)
        if b.rng.random() < 0.5:
            fc = faces["snew"[b.rng.integers(4)]]
            b.curtain(fc.at(bx * 0.5, ys[f] + 0.0, -1.18), fc.N, 2.4, b.rng.uniform(2, 6))
    b.ivy_column(faces["s"], 2 * bx + 0.1, 3 * bx - 0.1, 0, ys[-1] + 0.7)
    b.ivy_column(faces["e"], bx + 0.1, 2 * bx - 0.1, 0, ys[-1] + 0.7)
    roof_access(b, x0 + 3.2, z0 + 3.4, ys[-1])
    mast(b, x0 + 2.0, z0 + 6.5, ys[-1], 8)
    terrace(b, x0, z0, nx * bx, nz * bz, ys[-1])
    h = b.m.heap((-9.0, 7.5), (7.5, 7.0), 3.2, seed=15)
    b.slabs_on(h, (-9, 8), 5.0, 6)
    b.debris(h, (-9, 8), 7.5, 40)
    b.apron(x0, z0, nx * bx, nz * bz)
    b.foot(x0, z0, nx * bx, nz * bz)
    b.finish(folder)


def tour_b(folder):
    """Twelve storeys, three of them blown out: the sky shows through the bare frame."""
    b = Building("tour_b", 59)
    x0, z0, nx, bx, nz, bz = -8.0, -6.8, 4, 4.0, 3, 4.55
    hs = [4.2] + [3.05] * 11
    H = 0.12 + sum(hs)
    b.F.slope((-0.9, 0.5), 1, 10, H + 3, H * 0.6, 1.0, 2.0)

    def wall(face, u, v):
        return (CONCRETE, 0) if v < 4.3 or face.key in "ew" else (RENDER, SLATEBLUE if int(u // 4) % 2 else 0)

    def opening(face, k, f, u0, u1, y, h):
        bare = 5 <= f <= 7
        if bare and (face.key, k) not in (("n", 0),):
            return [(rect(u0 + 0.05, y + 0.02 + (0.5 if b.rng.random() < 0.25 else 0), u1 - 0.05, y + 2.8), None)]
        if f == 0:
            return shopfront(b, u0 + 0.4, u1 - 0.4, y, 3.0, sign=face.key == "s")
        m = (u0 + u1) / 2
        if face.key in "ew":
            return [(rect(m - 0.6, y + 0.9, m + 0.6, y + 2.3), lambda *a: b.window(*a, cols=2, transom=False))] if k == 1 else []
        return [(rect(u0 + 0.3, y + 0.9, u1 - 0.3, y + 2.45), lambda *a: b.window(*a, cols=3, transom=False, frame=(RUST, IRON)))]
    ys, faces = block(b, x0, z0, nx, bx, nz, bz, 0.12, hs, wall, opening, ivy=[("n", 0), ("e", 2)], partitions=0.5, parapet=0.8, folds=(1, 2), col=0.46,
                      holes=[("e", 3.0, 28.0, 1.6), ("s", 12.5, 8.0, 1.3)], well=(x0 + 2 * bx + 0.3, z0 + 0.4, x0 + 2 * bx + 3.0, z0 + 5.6))
    for f in range(1, 12):
        b.stairs(x0 + 2 * bx + 0.3, z0 + 0.4, 2.7, 5.2, ys[f - 1], ys[f])
    for v in ys[1:]:
        for key in "sn":
            b.moulding(faces[key], v - 0.2, [(0, 0), (0.1, 0.02), (0.1, 0.22), (0, 0.26)], CONCRETE, block=(3, 5))
    b.ivy_column(faces["n"], 0.1, bx - 0.1, 0, ys[-1] + 0.8)
    b.ivy_column(faces["e"], 2 * bz + 0.1, 3 * bz - 0.2, 0, ys[-1] + 0.8)
    for f in (5, 6, 7):
        for _ in range(3):
            b.curtain(faces["sw"[f % 2]].at(b.rng.uniform(2, 11), ys[f] - 0.05, -0.1), faces["sw"[f % 2]].N, b.rng.uniform(2, 4), b.rng.uniform(1.5, 4))
        b.garden(x0 + 2.2, ys[f], z0 + 9, 1.8, 3, 0.6)
    tank(b, x0 + 14, z0 + 3, ys[-1])
    roof_access(b, x0 + 2.35 * bx, z0 + 3.2, ys[-1])
    terrace(b, x0, z0, nx * bx, nz * bz, ys[-1])
    h = b.m.heap((-8.0, 6.5), (8.0, 7.0), 3.6, seed=18)
    b.slabs_on(h, (-8, 7), 5.0, 7)
    b.debris(h, (-8, 7), 8, 42)
    b.apron(x0, z0, nx * bx, nz * bz)
    b.foot(x0, z0, nx * bx, nz * bz)
    b.finish(folder)


def penchee(folder):
    """Tower built straight, snapped off its base; ruins.gd leans it on its neighbour."""
    b = Building("penchee", 61)
    x0, z0, nx, bx, nz, bz = -7.0, -6.5, 4, 3.5, 3, 4.33
    hs = [3.0] * 13
    H = sum(hs)
    b.F.cut((0, 1.2, 0), (0.42, -1.0, 0.1), 1.1)
    b.F.bite((9.0, 20.0, 7.5), (5.0, 7.0, 5.5), 0.2)
    b.F.bite((2.0, H + 2, 4.0), (6.0, 6.0, 6.0), 0.25)

    # The gables still carry the print of the houses that once leaned on them: one papered,
    # painted or tiled square per vanished room, and bare concrete above the old roofs.
    rooms = [(WALLPAPER, SAGE), (PLASTER, CREAM), (WALLPAPER, PINK), (TILES, WHITE), (PEELING, TEAL), (WALLPAPER, OCHRE), (PLASTER, SLATEBLUE), (BRICK, 0)]

    def wall(face, u, v):
        if face.key in "ew":
            k, f = int(u / bz), int(v / 3.0)
            return rooms[(k * 5 + f * 3 + (f * k) % 4 + (2 if face.key == "e" else 0)) % len(rooms)] if 0 < f < (8, 6, 7)[k % 3] + (face.key == "e") else (CONCRETE, 0)
        return (CRACKED, 0)

    def opening(face, k, f, u0, u1, y, h):
        m = (u0 + u1) / 2
        if face.key == "w":
            return []
        if face.key == "e":
            return [(rect(m - 0.5, y + 1, m + 0.5, y + 2.1), lambda *a: b.window(*a, cols=1, transom=False))] if k == 1 else []
        return [(rect(u0 + 0.35, y + 0.85, u1 - 0.35, y + 2.4), lambda *a: b.window(*a, cols=3, transom=False, frame=(RUST, IRON)))]
    ys, faces = block(b, x0, z0, nx, bx, nz, bz, 0.0, hs, wall, opening, partitions=0.7, base_slab=False, folds=(1, 2), col=0.45, parapet=0.6,
                      holes=[("s", 4.5, 11.0, 1.8), ("s", 11.0, 26.0, 1.5), ("n", 6.0, 18.0, 1.7), ("w", 6.0, 30.0, 1.5)])
    for f in range(1, 13):
        for k in range(nx):
            if b.rng.random() < 0.5:
                b.balcony(faces["s"], k * bx + 0.1, (k + 1) * bx - 0.1, ys[f], 1.1, "rail" if b.rng.random() < 0.5 else "panel", [IRON, SAGE, CREAM][b.rng.integers(3)], bias=-0.1)
    for f in range(4, 13, 2):
        b.curtain(faces["s"].at(b.rng.uniform(2, 12), ys[f], -1.1), faces["s"].N, 3, b.rng.uniform(2, 5))
    b.finish(folder)


def ossature(folder):
    """Bare concrete frame of five floors: stairs in the open, floors folded like cards."""
    b = Building("ossature", 67)
    x0, z0, nx, bx, nz, bz = -9.0, -7.2, 4, 4.5, 3, 4.8
    hs = [3.8] + [3.2] * 4
    H = 0.12 + sum(hs)
    b.F.slope((0.75, 0.65), -1, 13, H + 3, 3.4, 0.9, 1.4)

    def wall(face, u, v):
        return (BRICK, 0) if v < 3.9 else (CONCRETE, 0)

    def opening(face, k, f, u0, u1, y, h):
        if b.rng.random() < (0.72 if f else 0.55):
            return [(rect(u0 + 0.15, y - (1 if f == 0 else -0.02), u1 - 0.15, y + h - 0.5), None)]
        return [(rect((u0 + u1) / 2 - 0.8, y + 0.9, (u0 + u1) / 2 + 0.8, y + 2.3), None)]
    ys, faces = block(b, x0, z0, nx, bx, nz, bz, 0.12, hs, wall, opening, ivy=[("w", 0)], thick=0.2, partitions=0.2, folds=(2, 4), col=0.45, slab_edge=0.0,
                      well=(x0 + 0.4, z0 + bz + 0.3, x0 + 3.2, z0 + bz + 5.4), under=(CONCRETE, 0))
    for f in range(1, 5):
        b.stairs(x0 + 0.4, z0 + bz + 0.3, 2.8, 5.1, ys[f - 1], ys[f])
    b.ivy_column(faces["w"], 0.2, bz - 0.2, 0, ys[-1])
    for f in range(1, 6):
        terrace(b, x0, z0, nx * bx, nz * bz, ys[f], rich=0.55 if f < 5 else 0.9)
        for _ in range(2):
            fc = faces["snew"[b.rng.integers(4)]]
            p = fc.at(b.rng.uniform(1.5, fc.W - 1.5), ys[f] - 0.05, -0.1)
            if b.ok(p, 0.2):
                b.curtain(p, fc.N, b.rng.uniform(2, 4), b.rng.uniform(1.5, 5))
    h = b.m.heap((8.5, 8.0), (8.5, 7.5), 3.6, seed=21)
    b.slabs_on(h, (8, 7.5), 5.5, 8)
    b.debris(h, (8.5, 8), 8, 44)
    b.apron(x0, z0, nx * bx, nz * bz)
    b.foot(x0, z0, nx * bx, nz * bz)
    b.finish(folder)


def parking(folder):
    """Open car park: four decks joined by ramps one can run up, one deck fallen on the next."""
    b = Building("parking", 71)
    x0, z0, nx, bx, nz, bz = -13.5, -8.4, 6, 4.5, 3, 5.6
    h = 2.95
    ys = [0.12 + h * k for k in range(5)]
    w, d = nx * bx, nz * bz
    b.F.bite((13.5, 15.0, 9.0), (10.5, 9.5, 9.5), 0.2)
    ramp = rect(x0 + bx, z0 + 0.3, x0 + 5 * bx, z0 + bz - 0.3)
    b.slab(rect(x0, z0, x0 + w, z0 + d), ys[0], 0.3, field=False, rebar=0)
    xs = [x0 + i * bx for i in range(1, nx)]
    zs = [z0 + bz, z0 + 2 * bz]
    for f in range(1, 5):
        poly = rect(x0, z0, x0 + w, z0 + d)
        poly = poly.difference(ramp) if f < 5 else poly
        got = b.slab(poly, ys[f], 0.32, top=(CONCRETE, 0), under=(CONCRETE, 0), us=xs, zs=zs)
        b.folds(got, ys[f], h, 2, top=(CONCRETE, 0), width=(3, 5))
        # Ramp between two decks, alternating direction would need two wells: one long flight each.
        L = 4 * bx
        a = np.arctan2(h, L)
        up = 1
        o = vec(x0 + bx, ys[f - 1], z0 + bz - 0.3)
        U = vec(np.cos(a), np.sin(a), 0)
        if b.ok(np.array([o, o + U * L / 2, o + U * L / np.cos(a)]), 0.6):
            b.m.plate(rect(-0.1, 0, L / np.cos(a) + 0.15, bz - 0.6), o, U, vec(0, 0, -1), 0.28, CONCRETE, chips=0.4)
    for i in range(nx + 1):
        for j in range(nz + 1):
            b.column(x0 + i * bx + (0.25 if i == 0 else -0.25 if i == nx else 0), z0 + j * bz + (0.25 if j == 0 else -0.25 if j == nz else 0), 0, ys[4], 0.45, bias=1.0)
    for key in "snew":
        fc = Face(key, x0, z0, w, d)
        nb = nx if key in "ns" else nz
        for f in range(0, 5):
            cut = [rect(k * fc.W / nb + 0.6, 0, (k + 1) * fc.W / nb - 0.6, 20) for k in ((2, 3) if f == 0 else ())]
            p = rect(0, ys[f] - 0.42, fc.W, ys[f] + 0.85)
            if cut:
                p = p.difference(shapely.union_all(cut))
            b.m.plate(p, fc.O + fc.N * 0.12, fc.U, UP, 0.16, RENDER if f else CONCRETE, tint=[0, MUSTARD, 0, TURQUOISE, 0][f], back=CONCRETE, field=b.F, bias=0.0, chips=0.7,
                      us=[k * fc.W / nb for k in range(1, nb)], rebar=0.4)
        for f in range(1, 5):
            for _ in range(2):
                u = b.rng.uniform(2, fc.W - 2)
                if b.ok(fc.at(u, ys[f]), 0.0):
                    b.curtain(fc.at(u, ys[f] + 0.85, -0.3), fc.N, b.rng.uniform(2, 4.5), b.rng.uniform(1.5, 4.5))
    blind = Face("w", x0, z0, w, d)
    b.m.plate(rect(d - 4.2, 0, d - 0.2, ys[4] + 0.85), blind.O + blind.N * 0.14, blind.U, UP, 0.3, CONCRETE, chips=0.4)
    fc = Face("w", x0 - 0.14, z0, w, d)
    b.ivy_column(fc, d - 4.1, d - 0.3, 0, ys[4] + 0.85)
    terrace(b, x0, z0 + bz, w, d - bz, ys[4], rich=0.9)
    roof_access(b, x0 + 7.4, z0 + 2 * bz + 2.4, ys[4])
    hh = b.m.heap((13, 9.5), (8.5, 7.0), 2.8, seed=25)
    b.slabs_on(hh, (12.5, 9), 5, 7, top=(CONCRETE, 0))
    b.debris(hh, (13, 9.5), 7.5, 34, layers=(CONCRETE, SECTION))
    b.apron(x0, z0, w, d)
    b.foot(x0, z0, w, d)
    b.finish(folder)


# ================================================================ landmarks

SPAN, SPRING, RADIUS, DECK, WIDE = 20.0, 4.0, 8.3, 14.2, 8.4


def viaduct(b, broken=False, pier=True):
    """One arch of the railway viaduct, from pier centre to pier centre along x."""
    m = b.m
    a = np.linspace(0, np.pi, 25)
    hole = Polygon([(-RADIUS, -9), *np.stack([-np.cos(a) * RADIUS, SPRING + np.sin(a) * RADIUS], 1), (RADIUS, -9)][::-1])
    body = rect(-SPAN / 2, -3, SPAN / 2, DECK).difference(hole)
    F = b.F if broken else None
    z = WIDE / 2
    ends = shapely.MultiLineString([[(-SPAN / 2, -9), (-SPAN / 2, 99)], [(SPAN / 2, -9), (SPAN / 2, 99)]])
    us, vs = [-8, -6, -4, -2, 0, 2, 4, 6, 8], [0, 2, 4, 6, 8, 10, 12]
    # Two skins of stone and the brick barrel between them, in slices so that light can model it.
    d0 = WIDE / 3
    for k in range(3):
        m.plate(body, vec(0, 0, z - k * d0), vec(1, 0, 0), UP, d0, ASHLAR if k == 0 else BRICK, back=ASHLAR if k == 2 else BRICK, rim=BRICK, brk=BRICK, field=F,
                bias=b.rng.uniform(-0.4, 0.8) if broken else 0, us=us, vs=vs, bevel=0.03 if k == 0 else 0.0, chips=0.12, sealed=ends, back_face=k == 2, rough=0.12)
    for side in (1, -1):
        U = vec(side, 0, 0)
        for i in range(27):
            t0 = np.pi * (i + 0.5) / 27
            c = vec(-np.cos(t0) * (RADIUS + 0.42), SPRING + np.sin(t0) * (RADIUS + 0.42), side * (z + 0.0))
            r = unit(vec(-np.cos(t0), np.sin(t0), 0))
            if broken and not b.ok(c, -0.2):
                continue
            tall = 0.95 if i != 13 else 1.35
            m.box(c + r * (tall - 0.95) / 2 + vec(0, 0, side * b.rng.uniform(-0.01, 0.02)), (np.pi * RADIUS / 27 * 1.04, tall, 0.22), ASHLAR, x=np.cross(r, vec(0, 0, 1)), y=r, wear=0.35)
        fc = Face("s" if side > 0 else "n", -SPAN / 2, -z, SPAN, WIDE)
        keep = b.F
        if not broken:
            b.F = Collapse(1)
        b.moulding(fc, DECK - 0.35, [(0, 0), (0.1, 0.05), (0.32, 0.22), (0.32, 0.42), (0, 0.5)], ASHLAR, block=(0.9, 1.9))
        m.plate(rect(0, DECK, SPAN, DECK + 0.95), fc.O + fc.N * 0.1, fc.U, UP, 0.38, ASHLAR, field=b.F if broken else None, bias=-0.3, brk=ASHLAR, us=[5, 10, 15], chips=0.3,
                hidden=shapely.MultiLineString([[(0, 0), (0, 99)], [(SPAN, 0), (SPAN, 99)]]))
        b.moulding(fc, DECK + 0.95, [(-0.34, 0), (0.18, 0), (0.18, 0.1), (-0.05, 0.17), (-0.34, 0.17)], ASHLAR, block=(0.8, 1.7), bias=-0.4)
        for u in np.arange(0.5, SPAN, 1.0):
            p = fc.at(u, DECK - 0.62, -0.12)
            if b.ok(p, -0.2):
                m.box(p, (0.3, 0.5, 0.28), ASHLAR, x=fc.U)
        b.F = keep
    # Track bed: ballast, sleepers, rails.
    b.slab(rect(-SPAN / 2, -z + 0.2, SPAN / 2, z - 0.2), DECK + 0.16, 0.5, top=(RUBBLE, 0), under=(BRICK, 0), field=broken, us=us, zs=[-2, 0, 2], rebar=0, bias=0.2)
    for x in np.arange(-SPAN / 2 + 0.3, SPAN / 2, 0.62):
        if b.ok(vec(x, DECK, 0), 0.4) if broken else True:
            if b.rng.random() > 0.1:
                m.box((x, DECK + 0.2, 0.2), (0.24, 0.16, 2.5), PLANKS, BROWN, x=rot(UP, b.rng.normal() * 0.03) @ vec(1, 0, 0), wear=0.6)
    for zz in (-0.52, 0.92):
        if not broken:
            m.bar(vec(-SPAN / 2, DECK + 0.35, zz), vec(SPAN / 2, DECK + 0.35, zz), 0.07, 0.14, RUST)


def arche(folder):
    b = Building("arche", 81)
    b.F.add(lambda p: np.full(len(p), 9.0))
    viaduct(b)
    b.finish(folder)


def arche_rompue(folder):
    """The broken arch: springers left on both sides, rails bent over the gap, the keystones below."""
    b = Building("arche_rompue", 83)
    b.F.bite((0.6, 13.5, 0), (6.6, 11.5, 40), 0.16)
    viaduct(b, True)
    m = b.m
    for zz, s, reach in ((-0.52, 1, 6.5), (0.92, 1, 4.2), (-0.52, -1, 3.8), (0.92, -1, 7.5)):
        x0 = s * SPAN / 2
        pts = [vec(x0, DECK + 0.35, zz), vec(s * 7.0, DECK + 0.35, zz)]
        t = np.linspace(0, 1, 9)[1:]
        for k in t:
            pts.append(vec(s * (7.0 - reach * k * (1 - 0.35 * k)), DECK + 0.35 - 5.0 * (reach / 7) * k ** 2.2, zz + s * 0.5 * k * k))
        m.rod(pts, 0.06, RUST, 0, 5)
        if reach > 6:
            for i in (3, 5, 7):
                m.box(pts[i] + vec(0, -0.1, 0.72 if zz < 0 else -0.72), (0.24, 0.16, 2.3), PLANKS, BROWN, x=unit(pts[i + 1] - pts[i]), y=UP, wear=0.8)
    h = m.heap((1.0, 0.5), (8.5, 9.0), 3.6, seed=33, layer=RUBBLE)
    for i in range(16):
        a, r = b.rng.uniform(0, 6.28), 7.0 * np.sqrt(b.rng.random())
        x, zc = 1 + np.cos(a) * r, np.sin(a) * r
        s = b.rng.uniform(0.9, 2.4)
        m.chunk((x, float(h(x, zc)) + s * 0.1, zc), (s * 1.3, s * 0.8, s), SECTION if i % 3 else BRICK, face=[CONCRETE, BRICK, SECTION][i % 3], flat=True, solid=True)
    b.debris(h, (1, 0), 8.5, 60, sizes=(0.3, 0.9), layers=(ASHLAR, ASHLAR, BRICK))
    # A whole length of the arch ring, fallen in one piece.
    c = vec(-3.4, 1.2, 3.8)
    R = rot(vec(0, 0, 1), 0.5) @ rot(vec(1, 0, 0), -0.35)
    aa = np.linspace(1.0, 1.75, 8)
    ring = Polygon([*np.stack([np.cos(aa) * 9.6, np.sin(aa) * 9.6 - 8.2], 1), *np.stack([np.cos(aa) * 8.2, np.sin(aa) * 8.2 - 8.2], 1)[::-1]])
    m.plate(ring, c, R @ vec(1, 0, 0), R @ UP, 3.4, ASHLAR, back=BRICK, rim=BRICK, brk=BRICK, torn=True, rough=0.12)
    b.foot(-10, -4.2, 2.2, 8.4)
    b.foot(7.8, -4.2, 2.2, 8.4)
    b.finish(folder)


def pile(folder):
    """Buttress covering the joint between two arches."""
    b = Building("pile", 85)
    z = WIDE / 2
    for side in (1, -1):
        fc = Face("s" if side > 0 else "n", -1.5, -z, 3.0, WIDE)
        for lo, hi, out in ((-3.0, SPRING - 0.3, 0.75), (SPRING - 0.3, DECK - 0.4, 0.5)):
            for f2, w in ((fc, 3.0),):
                m = b.m
                m.plate(rect(0, lo, 3.0, hi), fc.O + fc.N * out, fc.U, UP, out, ASHLAR, vs=[0, 2, 4, 6, 8, 10], chips=0.7, back_face=False)
        b.moulding(fc, SPRING - 0.35, [(0.5, -0.2), (0.78, -0.2), (0.95, 0.0), (0.95, 0.16), (0.5, 0.36)], ASHLAR, block=(1.2, 1.9))
        b.moulding(fc, DECK - 0.42, [(0.0, -0.1), (0.55, 0.0), (0.72, 0.2), (0.72, 0.36), (0, 0.46)], ASHLAR, block=(1.2, 1.9))
        b.m.plate(rect(0.3, DECK, 2.7, DECK + 1.35), fc.O + fc.N * 0.3, fc.U, UP, 0.75, ASHLAR, chips=1.0)
        b.moulding(fc, DECK + 1.35, [(-0.5, 0), (0.42, 0), (0.42, 0.14), (0.1, 0.3), (-0.5, 0.3)], ASHLAR, u0=0.2, u1=2.8, block=(9, 9))
        b.meta["anchors"].append(fc.at(1.5, DECK + 1.8, 0))
        b.meta["climb"].append({"c": fc.at(1.5, (DECK + 1.35) / 2, -0.5), "n": fc.N, "s": fc.U, "hw": 1.45, "hh": (DECK + 1.35) / 2})
    b.foot(-1.8, -z - 0.8, 3.6, WIDE + 1.6)
    b.finish(folder)


def halle(folder):
    """Covered market: brick arcades, iron trusses, a lantern roof with more sky than sheet."""
    b = Building("halle", 91)
    x0, z0, w, d, eave = -13.2, -9.0, 26.4, 18.0, 6.6
    ridge = 4.6
    m = b.m
    b.F.bite((-12.0, 11.5, 9.0), (8.5, 7.0, 8.0), 0.2)
    b.slab(rect(x0, z0, x0 + w, z0 + d), 0.1, 0.4, top=(CONCRETE, 0), field=False, us=np.arange(x0 + 4.4, x0 + w, 4.4), zs=[-3, 3], rebar=0)
    for key in "snew":
        fc = Face(key, x0, z0, w, d)
        nb = 6 if key in "ns" else 4
        sp = fc.W / nb
        poly = rect(0, -0.4, fc.W, eave)
        if key in "ew":
            poly = Polygon([(0, -0.4), (fc.W, -0.4), (fc.W, eave), (fc.W / 2, eave + ridge), (0, eave)])
        cuts, wins = [], []
        for k in range(nb):
            c = (k + 0.5) * sp
            door = (key in "ns" and k in (1, 4)) or (key in "ew" and k in (1, 2))
            g = arch(c - 1.35, -1 if door else 1.15, c + 1.35, 5.1)
            cuts.append(g)
            wins.append((c, door))
        if key in "ew":
            cuts.append(shapely.Point(fc.W / 2, eave + 1.7).buffer(1.15, 10))
        m.plate(poly.difference(shapely.union_all(cuts)), fc.O, fc.U, UP, 0.5, BRICK, back=RENDER, rim=BRICK, brk=BRICK, field=b.F, bias=0.1, us=[k * sp for k in range(1, nb)], vs=[2, 4, 6], chips=0.3)
        for c, door in wins:
            if not b.ok(fc.at(c, 5.3), 0.2):
                continue
            for i in range(11):
                t = np.pi * (i + 0.5) / 11
                r = fc.U * -np.cos(t) + UP * np.sin(t)
                m.box(fc.at(c, 5.1 - 1.35, -0.02) + r * 1.56, (0.41, 0.42, 0.12), ASHLAR if i in (0, 5, 10) else BRICK, x=np.cross(r, fc.N), y=r)
            with m.fine():
                lo = 3.75 if door else 1.2
                b.window(fc, c - 1.33, lo, c + 1.33, 3.8 if not door else 3.86, d=0.25, cols=4, transom=not door, frame=(RUST, IRON), t=0.05)
                for i in range(1, 4):
                    t = np.pi * i / 4
                    m.bar(fc.at(c, 3.8, 0.25), fc.at(c - np.cos(t) * 1.33, 3.8 + np.sin(t) * 1.33, 0.25), 0.045, 0.045, RUST, IRON, up=fc.N)
        for v in (0.95, eave - 0.45):
            if key in "ns" or v < 1:
                b.moulding(fc, v, [(0, 0), (0.1, 0.03), (0.14, 0.16), (0, 0.24)], ASHLAR, bias=0.0) if v > 1 else None
        for k in range(nb + 1):
            u = min(max(k * sp, 0.3), fc.W - 0.3)
            if b.ok(fc.at(u, eave - 0.2), 0.1):
                m.bar(fc.at(u, -0.3, -0.08), fc.at(u, eave - 0.1, -0.08), 0.6, 0.2, BRICK, up=fc.N)
    # Iron frames: two rows of columns, lattice trusses, purlins.
    frames = np.linspace(x0 + 0.6, x0 + w - 0.6, 7)
    pts = lambda x, t: vec(x, eave + ridge * (1 - abs(t)), t * d / 2)
    for i, x in enumerate(frames):
        for zc in (-3.4, 3.4):
            if 0 < i < 6 and b.ok(vec(x, 4, zc), 1.0):
                m.lathe((x, 0.1, zc), [(0.24, 0), (0.24, 0.12), (0.14, 0.3), (0.11, 0.5), (0.095, 3.6), (0.12, 4.4), (0.12, 4.5), (0.2, 4.75), (0.26, 4.8), (0.26, 4.9)], RUST, IRON, 10, solid=True)
                for s in (-1, 1):
                    m.rod([vec(x, 4.6, zc + 0.1 * s), vec(x, 5.4, zc + 0.35 * s), vec(x, 6.3, zc + 1.1 * s)], 0.035, RUST, IRON, 5)
        ts = np.linspace(-1, 1, 13)
        alive = [b.ok(pts(x, t), 0.9) for t in ts]
        for q in range(12):
            if alive[q] and alive[q + 1]:
                a, c = pts(x, ts[q]), pts(x, ts[q + 1])
                m.bar(a, c, 0.09, 0.13, RUST, IRON, caps=False)
                la, lc = vec(x, eave - 0.1 + 0.9 * (1 - abs(ts[q])), a[2]), vec(x, eave - 0.1 + 0.9 * (1 - abs(ts[q + 1])), c[2])
                m.bar(la, lc, 0.07, 0.09, RUST, IRON, caps=False)
                with m.fine():
                    m.bar(la, c, 0.04, 0.04, RUST, IRON, caps=False)
                    m.bar(a, la, 0.05, 0.05, RUST, IRON, caps=False)
        b.meta["anchors"].append(pts(x, 0) + UP * 0.2) if i % 2 == 1 and alive[6] else None
    for t in ts:
        for a, c in zip(frames[:-1], frames[1:]):
            p, q = pts(a, t) + UP * 0.1, pts(c, t) + UP * 0.1
            if b.ok(np.array([p, q]), 0.7) and b.rng.random() > 0.08:
                m.bar(p, q, 0.06, 0.1, RUST, IRON, caps=False)
    # Sheets of corrugated iron left on the slopes, and the glazed strip near the ridge.
    for s in (-1, 1):
        L = np.hypot(ridge, d / 2)
        V = unit(vec(0, ridge, -s * d / 2))
        U = vec(s, 0, 0)
        O = vec(x0 if s > 0 else x0 + w, eave + 0.22, s * d / 2)
        poly = rect(-0.4, -0.5, w + 0.4, L * 0.62)
        for _ in range(9):
            c = shapely.Point(b.rng.uniform(1, w - 1), b.rng.uniform(0, L * 0.6)).buffer(b.rng.uniform(0.7, 1.9), 3)
            poly = poly.difference(affine_jag(c, b.rng))
        m.plate(poly, O, U, V, 0.03, SHUTTER, tint=GREY, field=b.F, bias=0.0, rim=RUST, brk=RUST, bevel=0.0, chips=1.0, rough=0.12, us=np.arange(2, w, 3), solid=True)
        with m.fine():
            for u in np.arange(0.0, w + 0.1, 0.9):
                a, c = O + U * u + V * L * 0.62, O + U * u + V * (L - 0.05)
                if b.ok(np.array([a, c]), 0.4):
                    m.bar(a, c, 0.035, 0.05, RUST, IRON, caps=False)
        fc = Face("s", 0, 0, 1, 1)
        fc.O, fc.U, fc.N, up2 = O, U, np.cross(U, V), V
        fc.at = lambda u, v, dd=0.0, fc=fc, V=V: fc.O + fc.U * u + V * v - fc.N * dd
        for u in np.arange(0.0, w - 0.5, 0.9):
            if b.ok(fc.at(u + 0.4, L * 0.8), 0.3):
                b.glass(fc, u + 0.03, L * 0.62, u + 0.87, L - 0.05, -0.02, state=b.rng.uniform(0.2, 1.3))
    for _ in range(7):
        u, t = b.rng.uniform(x0 + 3, x0 + w - 3), b.rng.uniform(-0.7, 0.7)
        p = pts(u, t)
        if b.ok(p, 0.4):
            b.meta["strands"].append({"p": p, "n": vec(0, 0, 1), "l": b.rng.uniform(1.5, 4.0)})
    # Market stalls in ruins.
    for i in range(5):
        c = vec(x0 + 5 + i * 4.2 + b.rng.uniform(-0.6, 0.6), 0.1, b.rng.choice([-6.0, 0.0, 5.6]))
        for q in range(2):
            m.box(c + vec(0, 0.86 - q * 0.45, 0), (2.4, 0.06, 1.0), PLANKS, [SAGE, OCHRE, BROWN][i % 3], x=rot(UP, 0.15 * (i - 2)) @ vec(1, 0, b.rng.normal() * 0.04), wear=0.6)
        for sx in (-1.05, 1.05):
            for sz in (-0.4, 0.4):
                m.bar(c + vec(sx, 0, sz), c + vec(sx, 0.86, sz), 0.07, 0.07, PLANKS, BROWN)
        m.collide_box(c + vec(0, 0.45, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(1.2, 0.45, 0.5))
    h = m.heap((-11.0, 8.0), (6.5, 5.5), 2.4, seed=41)
    b.debris(h, (-11, 8), 6.5, 42, sizes=(0.25, 0.9), layers=(BRICK, BRICK, RENDER))
    b.garden(-8, 0.1, 4, 3.5, 3.5, 0.8)
    b.apron(x0, z0, w, d)
    b.foot(x0, z0, w, d)
    b.finish(folder)


def beffroi(folder):
    """Clock tower of the drowned quay."""
    b = Building("beffroi", 97)
    s = 3.4
    m = b.m
    b.F.bite((4.0, 22.5, 3.5), (3.4, 5.2, 3.4), 0.25)
    b.F.bite((-4.0, 26.0, -3.0), (3.0, 3.2, 3.0), 0.3)
    top = 19.2
    for key in "snew":
        fc = Face(key, -s, -s, 2 * s, 2 * s)
        poly = rect(0, -4.5, 2 * s, top)
        cuts = [arch(s - 0.55, 8.4, s + 0.55, 10.6), arch(s - 0.45, 4.6, s + 0.45, 6.3)]
        for c in (s - 1.35, s + 1.35):
            cuts.append(arch(c - 0.75, 15.0, c + 0.75, 18.4))
        if key == "s":
            cuts.append(arch(s - 1.1, -5, s + 1.1, 2.6))
        corners = shapely.MultiLineString([[(0, -9), (0, 99)], [(2 * s, -9), (2 * s, 99)]])
        m.plate(poly.difference(shapely.union_all(cuts)), fc.O, fc.U, UP, 0.6, CRACKED, back=BRICK, rim=ASHLAR, brk=BRICK, field=b.F, bias=0, us=[2, 3.4, 5], vs=[0, 4, 7.4, 11, 14.4, 17],
                front_cell=lambda u, v: (ASHLAR, 0) if v < 4 or v > 14.4 else (CRACKED, 0), hidden=corners if key in "ns" else None, sealed=corners if key in "ew" else None, chips=0.4)
        for v, k in ((3.9, 1.0), (7.3, 0.6), (14.2, 1.3), (top - 0.2, 1.8)):
            b.moulding(fc, v, [(0, 0), (0.08 * k, 0.05), (0.2 * k, 0.18 * k), (0.2 * k, 0.3 * k), (0, 0.36 * k)], ASHLAR, u0=-0.18 * k, u1=2 * s + 0.18 * k, block=(0.8, 1.6))
        # Quoins.
        for i, v in enumerate(np.arange(4.4, 14.1, 0.5)):
            wq = 0.85 if i % 2 else 0.55
            for u in (wq / 2, 2 * s - wq / 2):
                if b.ok(fc.at(u, v + 0.2), -0.1):
                    m.bar(fc.at(u - wq / 2, v + 0.22, -0.02), fc.at(u + wq / 2, v + 0.22, -0.02), 0.12, 0.44, ASHLAR)
        # Clock: stone ring, enamelled face, stopped hands.
        c = fc.at(s, 12.5, 0)
        if key != "n":
            a = np.linspace(0, 2 * np.pi, 33)
            disc = Polygon(np.stack([np.cos(a), np.sin(a)], 1) * 1.25)
            if key == "s":
                disc = disc.difference(affine_jag(shapely.Point(0.75, -0.8).buffer(0.5, 3), b.rng))
            m.plate(disc, c + fc.N * 0.06, fc.U, UP, 0.05, PEELING, tint=CREAM, bevel=0, chips=0, solid=False)
            for i in range(24):
                t = 2 * np.pi * i / 24
                r = fc.U * np.cos(t) + UP * np.sin(t)
                m.box(c + fc.N * 0.06 + r * 1.38, (0.37, 0.3, 0.24), ASHLAR, x=np.cross(r, fc.N), y=r)
            for i in range(12):
                t = 2 * np.pi * i / 12
                r = fc.U * np.cos(t) + UP * np.sin(t)
                m.box(c + fc.N * 0.075 + r * 1.02, (0.05 if i % 3 else 0.1, 0.22, 0.03), RUST, IRON, x=np.cross(r, fc.N), y=r)
            for t, l, wd in ((0.95, 0.62, 0.09), (2.6, 0.95, 0.06)):
                r = fc.U * np.cos(t) + UP * np.sin(t)
                m.box(c + fc.N * 0.11 + r * l * 0.4, (wd, l, 0.03), RUST, IRON, x=np.cross(r, fc.N), y=r)
    for y in (4.0, 7.4, 11.0, 14.4):
        b.slab(rect(-s + 0.5, -s + 0.5, s - 0.5, s - 0.5).difference(rect(-s + 0.5, 0.6, -0.4, s - 0.5)), y, 0.2, top=(FLOOR, 0), under=(PLANKS, BROWN), bias=0.4, rebar=0)
    # The bell and its frame.
    m.bar(vec(-2.8, 17.6, 0), vec(2.8, 17.6, 0), 0.25, 0.3, PLANKS, BROWN)
    m.lathe((0, 15.9, 0), [(0.78, 0), (0.72, 0.12), (0.56, 0.5), (0.45, 1.0), (0.3, 1.3), (0.08, 1.42)], RUST, OCHRE, 18)
    # Pyramid roof: slates on rafters.
    hip = 7.5
    for key in "snew":
        fc = Face(key, -s, -s, 2 * s, 2 * s)
        V = unit(UP * hip - fc.N * s)
        L = np.hypot(hip, s)
        m.plate(Polygon([(-0.5, -0.45), (2 * s + 0.5, -0.45), (s + 0.12, L - 0.2), (s - 0.12, L - 0.2)]), fc.at(0, top + 0.25, 0), fc.U, V, 0.08, SLATE, back=PLANKS, back_tint=BROWN, rim=PLANKS,
                brk=PLANKS, field=b.F, bias=0.1, bevel=0, rough=0.09, res=0.25, vs=[2, 4, 6])
        for u in np.arange(0.5, 2 * s, 0.9):
            k = 1 - abs(u - s) / s
            p = np.array([fc.at(u, top + 0.2) + V * L * k * q - np.cross(fc.U, V) * 0.15 for q in np.linspace(0, 1, 6)])
            al = b.F(p, 1.2) > 0
            n = 6 if al.all() else int(np.argmin(al))
            if n >= 2:
                m.bar(p[0], p[n - 1], 0.09, 0.13, PLANKS, BROWN)
    m.rod([vec(0, top + hip - 0.4, 0), vec(0.15, top + hip + 2.2, 0)], 0.05, RUST, IRON, 6)
    m.lathe((0.05, top + hip + 0.5, 0), [(0, 0), (0.16, 0.1), (0.2, 0.22), (0.16, 0.34), (0, 0.44)], RUST, OCHRE, 10)
    b.meta["anchors"] += [vec(0, top + hip + 1.0, 0), vec(2.6, 14.9, 3.4), vec(-2.6, 14.9, 3.4)]
    # Ivy up to the sill of a bay of the belfry, on the side where its floor still holds.
    b.meta["climb"].append({"c": vec(-s, 7.2, -1.35), "n": vec(-1, 0, 0), "s": vec(0, 0, 1), "hw": 1.2, "hh": 7.8})
    for key in "sw":
        fc = Face(key, -s, -s, 2 * s, 2 * s)
        b.curtain(fc.at(1.6, 14.2, -0.25), fc.N, 2.4, 5)
        b.curtain(fc.at(5.4, 7.3, -0.12), fc.N, 1.8, 3.5)
    b.finish(folder)


def passerelle(folder):
    """Raised walkway of the housing estate: slender legs, stairs, one span on the ground as a ramp."""
    b = Building("passerelle", 101)
    m = b.m
    y, w = 5.4, 3.4
    b.F.cut((6.2, y, 0), (1, 0, 0.2), 0.8)
    zz = w / 2
    b.slab(rect(-20, -zz, 20, zz), y, 0.45, top=(CONCRETE, 0), us=np.arange(-18, 20, 3), bias=0.5, rebar=2.5, chips=0.6)
    for x in (-19, -8, 3):
        for s in (-1, 1):
            m.bar(vec(x, -1, s * 0.5), vec(x, y - 0.4, s * 1.35), 0.55, 0.42, CONCRETE, solid=True)
        m.box((x, y - 0.6, 0), (0.7, 0.4, 3.2), CONCRETE)
        b.foot(x - 0.5, -1.4, 1.0, 2.8)
    for s in (-1, 1):
        for a in np.arange(-20, 5.6, 3.2):
            c = min(a + 3.1, 5.4)
            m.bar(vec(a, y + 0.08, s * (zz - 0.1)), vec(c, y + 0.08, s * (zz - 0.1)), 0.16, 0.22, CONCRETE)
            if b.rng.random() < 0.85:
                b.railing(vec(a + 0.05, y + 0.16, s * (zz - 0.1)), vec(c - 0.05, y + 0.16, s * (zz - 0.1)), 0.95, TURQUOISE)
        for a in np.arange(-19, 5, 3.4):
            if b.rng.random() < 0.7:
                b.curtain(vec(a + 1, y - 0.1, s * (zz + 0.03)), vec(0, 0, s), b.rng.uniform(1.5, 3.2), b.rng.uniform(1.2, 3.8))
    # The fallen span: a ramp from the ground to the broken end.
    L = 11.5
    a = np.arcsin((y - 0.05) / L)
    m.plate(rect(0.0, -zz + 0.1, L, zz - 0.1), vec(6.1 + np.cos(a) * L, 0.0, 0), vec(-np.cos(a), np.sin(a), 0), vec(0, 0, 1), 0.4, CONCRETE, us=[3, 6, 9], torn=True, rebar=1.5)
    # Stairs at the west end.
    n = 32
    pts = [(0, 0)]
    run = 9.6
    for i in range(n):
        pts += [(run * i / n, y * (i + 1) / n), (run * (i + 1) / n, y * (i + 1) / n)]
    pts += [(run, y - 0.4), (0.5, -0.1)]
    o = vec(-20 - run, 0, -1.2)
    m.plate(Polygon(pts).buffer(0), o + vec(0, 0, 2.4), vec(1, 0, 0), UP, 2.4, CONCRETE, bevel=0.012, solid=False)
    t = np.arctan2(y, run)
    X = vec(np.cos(t), np.sin(t), 0)
    Y = vec(-np.sin(t), np.cos(t), 0)
    m.collide_box(vec(-20 - run / 2, y / 2 + 0.03, 0) - Y * 0.15, X, Y, vec(0, 0, 1), vec(np.hypot(run, y) / 2, 0.15, 1.2))
    m.box((-20.9, (y - 1) / 2 - 0.6, 0), (0.5, y - 0.4, 2.0), CONCRETE, solid=True)
    b.garden(-10, y, 0, 6, 1.0, 0.7)
    h = m.heap((17.5, 0), (3.2, 3.0), 0.9, seed=6)
    b.debris(h, (17, 0), 3.5, 18, sizes=(0.3, 0.9), layers=(CONCRETE, SECTION))
    b.meta["anchors"] += [vec(5.8, y + 1.2, 1.5), vec(-8, y + 1.3, -1.5)]
    b.foot(5.5, -1.7, 11.5, 3.4)
    b.finish(folder)


def colonnade(folder):
    """Quarter-circle peristyle on the edge of the great square (centre of the arc at the origin)."""
    b = Building("colonnade", 103)
    m = b.m
    R, n = 16.5, 13
    ang = np.linspace(-1.02, 1.02, n)
    h = 5.6
    heights = [h if k not in (3, 8, 9) else b.rng.uniform(1.2, 3.6) for k in range(n)]
    P = lambda t, r, y: vec(np.sin(t) * r, y, -np.cos(t) * r)
    for t, hh in zip(ang, heights):
        c = P(t, R, 0)
        m.box((c[0], -0.3, c[2]), (1.15, 1.3, 1.15), CONCRETE, x=vec(np.cos(t), 0, np.sin(t)), solid=True)
        prof = [(0.5, 0.35), (0.52, 0.45), (0.46, 0.55), (0.43, 0.62)] + [(0.43 - 0.06 * k ** 1.5 - g, 0.62 + (h - 1.1) * k + e) for k in (0.25, 0.5, 0.75) for g, e in ((0, -0.03), (0.022, 0), (0, 0.03))] + [(0.37, h - 0.48)] + [(0.42, h - 0.42), (0.52, h - 0.3), (0.55, h - 0.2)]
        if hh < h:
            prof = [q for q in prof if q[1] < hh] + [(0.41, hh), (0.2, hh + 0.12), (0.0, hh + 0.05)]
        m.lathe(c, prof, CONCRETE, 0, 18, solid=True)
        if hh >= h:
            m.box((c[0], h - 0.1, c[2]), (1.2, 0.2, 1.2), CONCRETE, x=vec(np.cos(t), 0, np.sin(t)))
    for k in range(n - 1):
        if heights[k] < h or heights[k + 1] < h:
            continue
        a, c = P(ang[k], R, 0), P(ang[k + 1], R, 0)
        d = unit(c - a)
        f = a - d * 0.05 + np.cross(d, UP) * -0.0
        L = np.linalg.norm(c - a) + 0.1
        out = np.cross(d, UP)
        m.plate(rect(0, h, L, h + 0.95), f + out * 0.42, d, UP, 0.84, CONCRETE, chips=0.9, bevel=0.03)
        for sgn in (1, -1):
            o2 = f + out * 0.42 * sgn
            for lo, ex, th in ((h + 0.3, 0.05, 0.07), (h + 0.95, 0.3, 0.2)):
                m.bar(o2 + UP * (lo + th / 2) + out * sgn * ex / 2, o2 + d * L + UP * (lo + th / 2) + out * sgn * ex / 2, ex + 0.04 if sgn else ex, th, CONCRETE)
        m.box((f + d * L / 2) + UP * (h + 1.05), (L, 0.2, 0.9), CONCRETE, x=d, solid=True)
        b.meta["anchors"].append((a + c) / 2 + UP * (h + 1.5))
        if b.rng.random() < 0.6:
            b.curtain((a + c) / 2 + UP * h - out * 0.5, -out, 2.5, b.rng.uniform(1.5, 3.2))
    # Fallen drums and lintels.
    for k in (3, 8, 9):
        c = P(ang[k], R - 2.6 - b.rng.random(), 0)
        for i in range(2):
            ax = unit(vec(b.rng.normal(), 0.05, b.rng.normal()))
            q = c + vec(b.rng.uniform(-1.4, 1.4), 0.32, b.rng.uniform(-1.2, 1.2))
            m.lathe(q, [(0.0, 0), (0.38, 0.02), (0.41, 0.06), (0.41, 1.25), (0.38, 1.3), (0.0, 1.32)], CONCRETE, 0, 16, axis=ax, solid=True)
    for i in range(6):
        t = b.rng.uniform(-0.95, 0.95)
        c = P(t, R - b.rng.uniform(-1.5, 2.5), 0.2)
        m.chunk(c, (b.rng.uniform(0.7, 1.9), 0.6, 0.8), CONCRETE, flat=True, solid=True)
    # Two steps along the arc.
    for r0, r1, yy in ((R - 1.4, R + 1.3, 0.22), (R - 1.9, R + 1.8, 0.02)):
        t = np.linspace(-1.1, 1.1, 24)
        ring = Polygon([*(np.stack([np.sin(t) * r1, -np.cos(t) * r1], 1)), *(np.stack([np.sin(t) * r0, -np.cos(t) * r0], 1)[::-1])]).buffer(0)
        b.slab(ring, yy, 0.6, top=(CONCRETE, 0), under=(CONCRETE, 0), rim=CONCRETE, field=False, rebar=0, chips=0.6)
    b.finish(folder)


def vasque(folder):
    """Dry basin around the great tree: moulded kerb, cracked open by the roots."""
    b = Building("vasque", 107)
    m = b.m
    R, n = 7.2, 22
    for k in range(n):
        if k in (4, 13, 14):
            continue
        a0, a1 = 2 * np.pi * k / n, 2 * np.pi * (k + 1) / n
        p, q = vec(np.cos(a0) * R, 0, np.sin(a0) * R), vec(np.cos(a1) * R, 0, np.sin(a1) * R)
        d = unit(p - q)
        out = np.cross(d, UP)
        lift = b.rng.normal() * 0.03 + (0.16 if k in (3, 5, 12, 15) else 0)
        tilt = b.rng.normal() * 0.02 + (0.12 if k in (3, 15) else 0)
        up = unit(UP + out * tilt)
        L = np.linalg.norm(p - q) - 0.015
        c = q + UP * lift
        prof = [(-0.42, -0.4), (0.16, -0.4), (0.16, 0.12), (0.06, 0.2), (0.0, 0.42), (0.14, 0.5), (0.2, 0.56), (0.2, 0.66), (-0.44, 0.68), (-0.42, -0.4)]
        pr = np.array(prof)
        for (o0, h0), (o1, h1) in zip(prof[:-1], prof[1:]):
            v = [c + out * o0 + up * h0, c + d * L + out * o0 + up * h0, c + d * L + out * o1 + up * h1, c + out * o1 + up * h1]
            nr = unit(np.cross(v[1] - v[0], v[3] - v[0]))
            m.add(v, nr, [[0, h0 + o0], [L, h0 + o0], [L, h1 + o1 + 0.01], [0, h1 + o1 + 0.01]], CONCRETE, [[0, 1, 2], [0, 2, 3]], 0.45, 0, tan=d)
        for e, nn in ((c, -d), (c + d * L, d)):
            v = np.array([e + out * o + up * hh for o, hh in prof[:-1]])
            import mapbox_earcut as ec
            tri = ec.triangulate_float64(pr[:-1], np.array([len(pr) - 1], np.uint32)).reshape(-1, 3)
            f = np.cross(v[tri[0][1]] - v[tri[0][0]], v[tri[0][2]] - v[tri[0][0]])
            m.add(v, nn, pr[:-1], SECTION, tri if f @ nn > 0 else tri[:, ::-1], 0.8, 0)
        m.collide_box(c + d * L / 2 + out * -0.12 + up * 0.16, d, up, out, vec(L / 2, 0.52, 0.32))
    for i in range(9):
        a = 2 * np.pi * ([4, 13, 14][i % 3] + b.rng.random()) / n
        r = R + b.rng.uniform(-0.8, 1.4)
        m.chunk((np.cos(a) * r, 0.1, np.sin(a) * r), (b.rng.uniform(0.4, 1.1), 0.4, 0.5), CONCRETE, flat=True, solid=True)
    b.finish(folder)


def socle(folder):
    """Stepped pedestal of the horse in the basin."""
    b = Building("socle", 111)
    m = b.m
    for y0, y1, w, d in ((-3.5, 0.15, 3.6, 3.0), (0.15, 0.5, 2.9, 2.3), (0.5, 1.95, 2.3, 1.7)):
        for k in "snew":
            fc = Face(k, -w / 2, -d / 2, w, d)
            m.plate(rect(0, y0, fc.W, y1), fc.O, fc.U, UP, 0.3, CONCRETE, chips=0.7, bevel=0.03, back_face=False)
        m.box((0, y1 - 0.05, 0), (w - 0.1, 0.1, d - 0.1), CONCRETE)
    for k in "snew":
        fc = Face(k, -1.15, -0.85, 2.3, 1.7)
        b.moulding(fc, 1.95, [(-0.4, 0), (0.05, 0), (0.16, 0.10), (0.16, 0.20), (0.05, 0.26), (-0.4, 0.26)], CONCRETE, u0=-0.16, u1=fc.W + 0.16, block=(50, 60))
    m.box((0, 2.12, 0), (2.3, 0.18, 1.7), CONCRETE)
    m.collide_box(vec(0, 0.2, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(1.2, 2.0, 0.9))
    m.collide_box(vec(0, -1.6, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(1.8, 1.75, 1.5))
    b.meta["anchors"].append(vec(0, 4.6, 0))
    b.finish(folder)


def planche(folder):
    """A loose board, 3.3 m along z, its top at y = 0."""
    b = Building("planche", 113)
    b.m.box((0, -0.03, 0), (0.42, 0.06, 3.3), PLANKS, BROWN, wear=0.55)
    b.finish(folder)


def pont(folder):
    """Rope bridge, 10 m long along z, hung between two roofs."""
    b = Building("pont", 109)
    m = b.m
    L, n = 10.0, 40
    sag = lambda t: -0.55 * 4 * t * (1 - t)
    for i in range(n):
        t = (i + 0.5) / n
        if i in (11, 26):
            continue
        m.box((b.rng.normal() * 0.03, sag(t), t * L), (1.4 + b.rng.uniform(-0.1, 0.1), 0.05, 0.2), PLANKS, BROWN, x=vec(1, b.rng.normal() * 0.02, b.rng.normal() * 0.03), wear=0.7)
    for s in (-1, 1):
        for h, r in ((0, 0.03), (1.0, 0.022)):
            m.rod([vec(s * (0.66 + 0.05 * h), h + sag(t) * (1 - 0.2 * h), t * L) for t in np.linspace(0, 1, 13)], r, PLANKS, OCHRE, 5)
        with m.fine():
            for t in np.linspace(0.05, 0.95, 13):
                m.rod([vec(s * 0.66, sag(t), t * L), vec(s * 0.71, 1.0 + sag(t) * 0.8, t * L)], 0.01, PLANKS, OCHRE, 3)
        for t in (0, 1):
            m.bar(vec(s * 0.72, -0.5, t * L), vec(s * 0.74, 1.15, t * L), 0.13, 0.13, PLANKS, BROWN)
    for i in range(6):
        t0, t1 = i / 6, (i + 1) / 6
        a, c = vec(0, sag(t0), t0 * L), vec(0, sag(t1), t1 * L)
        z = unit(c - a)
        y = np.cross(z, vec(1, 0, 0))
        m.collide_box((a + c) / 2 - y * 0.03, vec(1, 0, 0), y, z, vec(0.72, 0.05, np.linalg.norm(c - a) / 2 + 0.01))
    b.finish(folder)


def tas(folder):
    """Rubble heaps to lay at the foot of any ruin: a broad one with folded slabs, a long one, a small one."""
    for name, seed, r, hh, slabs, lumps in (("tas_a", 301, (6.0, 5.0), 2.3, 6, 70), ("tas_b", 302, (7.5, 3.2), 1.5, 3, 60), ("tas_c", 303, (3.0, 2.4), 0.9, 1, 34)):
        b = Building(name, seed)
        h = b.m.heap((0, 0), r, hh, seed=seed)
        b.slabs_on(h, (0, 0), min(r) * 0.75, slabs, size=(2.0, 4.2) if hh > 1 else (1.4, 2.2))
        b.debris(h, (0, 0), min(r) * 1.05, lumps, sizes=(0.3, 1.2))
        for i in range(int(hh * 5)):
            a, q = b.rng.uniform(0, 6.28), min(r) * 0.8 * b.rng.random()
            x, z = np.cos(a) * q, np.sin(a) * q
            y = float(h(x, z)) - 0.1
            d = unit(vec(b.rng.normal(), 1.6, b.rng.normal()))
            e = unit(d + vec(b.rng.normal(), 0.2, b.rng.normal()) * 0.6)
            l = b.rng.uniform(0.5, 1.3)
            b.m.rod([vec(x, y, z), vec(x, y, z) + d * l, vec(x, y, z) + d * l + e * l * 0.7], 0.014, RUST, 0, 4)
        b.finish(folder)


def gravats(folder):
    """Loose lumps scattered by the thousand around the ruins."""
    kinds = [((0.5, 0.28, 0.4), SECTION, CONCRETE), ((0.36, 0.22, 0.3), SECTION, CRACKED), ((0.24, 0.08, 0.115), BRICK, BRICK), ((0.7, 0.16, 0.5), SECTION, RENDER), ((0.42, 0.3, 0.36), ASHLAR, ASHLAR)]
    for i, (size, lay, face) in enumerate(kinds):
        b = Building(f"gravat{i}", 200 + i)
        for k in range(1 if i != 2 else 3):
            b.m.chunk((k * 0.21 - 0.2 * (i == 2), size[1] * 0.3, (k % 2) * 0.17), size, lay, face=face, flat=True)
        b.m.bake_ao = lambda g, *a, **k: np.clip(0.55 + g["pos"][:, 1] * 2, 0.45, 1)
        b.finish(folder)


def blocs(folder):
    """Bigger pieces for the heaps: slabs snapped off with their bars, a corner of wall, a lintel."""
    rng = np.random.default_rng(77)
    for i, (size, face) in enumerate([((1.35, 0.24, 0.95), CONCRETE), ((0.9, 0.55, 0.7), CRACKED), ((1.5, 0.30, 0.36), CONCRETE), ((0.8, 0.42, 0.62), BRICK)]):
        b = Building(f"bloc{i}", 230 + i)
        b.m.chunk((0, size[1] * 0.25, 0), size, BRICK if face == BRICK else SECTION, face=face, flat=True)
        if i in (0, 2):
            for k in range(5 if i == 0 else 3):
                z = (k / (4 if i == 0 else 2) - 0.5) * size[2] * 0.7
                p = vec(size[0] * 0.42, size[1] * 0.25, z)
                bend = rng.uniform(-0.25, 0.25)
                b.m.rod([p, p + vec(0.22, 0.03, bend * 0.2), p + vec(rng.uniform(0.3, 0.5), rng.uniform(-0.05, 0.22), bend)], 0.011, RUST, 0, 4)
        b.m.bake_ao = lambda g, *a, **k: np.clip(0.6 + g["pos"][:, 1] * 1.2, 0.45, 1)
        b.finish(folder)


HOUSES = ["barre_a", "barre_b", "bureaux_a", "bureaux_b", "ancien_a", "ancien_b", "brique", "tour_a", "tour_b", "penchee", "ossature", "parking"]
LANDMARKS = ["arche", "arche_rompue", "pile", "halle", "beffroi", "passerelle", "colonnade", "vasque", "socle", "planche", "pont", "tas", "gravats", "blocs"]

if __name__ == "__main__":
    for name in sys.argv[2:] or HOUSES + LANDMARKS:
        t = time.time()
        globals()[name](sys.argv[1])
        print(f"{name}: {time.time() - t:.1f}s")
