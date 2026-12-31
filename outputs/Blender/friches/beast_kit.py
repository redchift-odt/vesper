"""Sculpture des créatures des Friches, en ligne de commande dans Blender 4.5.

Chaque espèce est décrite dans beast_<nom>.py : os, masses musculaires et peau sont des volumes
fusionnés dans un champ de distance (Field), maillés, puis enrichis de détails par tampons
(écailles, plis, plaques) et de matières scannées CC0. On en tire un maillage de jeu décimé, ses
cartes cuites (couleur, normales, occlusion/rugosité/masque), un squelette et un GLB.

    blender -b --factory-startup --python-exit-code 1 -P beast_broussard.py -- [preview] [dossier d'images]

Repère : celui de Godot (x droite, y haut, avant = -z), en mètres. Conversion vers Blender dans to_b().
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
import openvdb
from mathutils import Vector

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
CC0 = REPO / "work" / "cc0"
GAME = REPO / "outputs" / "VesperGodot" / "friches"
WORK = REPO / "work" / "cc0" / "beasts"          # hors du dépôt : cartes brutes
BIG = 9.0
F = np.float32

_t0 = time.time()


def log(*a):
    print("[%6.1f s]" % (time.time() - _t0), *a, flush=True)


def argv():
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def to_b(v):
    """Godot (x, y, z) -> Blender (x, -z, y)."""
    v = np.asarray(v, dtype=F)
    return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)


def unit(v):
    v = np.asarray(v, dtype=F)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def smooth(a, b, x):
    t = np.clip((np.asarray(x, dtype=F) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def spline(pts, n):
    """Catmull-Rom through pts (any width), n samples."""
    p = np.asarray(pts, dtype=F)
    if p.ndim == 1:
        p = p[:, None]
    m = len(p)
    e = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, m - 1, n)
    i = np.minimum(t.astype(int), m - 2)
    f = (t - i)[:, None]
    a, b, c, d = e[i], e[i + 1], e[i + 2], e[i + 3]
    return (0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f**2 + (3 * b - a - 3 * c + d) * f**3)).astype(F)


# ------------------------------------------------------------------ primitives

class Ball:
    """Ellipsoid, optionally oriented: `axis` is the direction of its third radius."""
    def __init__(s, c, r, axis=None, up=(0, 1, 0)):
        s.c = np.array(c, dtype=F)
        s.r = np.array(r if np.ndim(r) else (r, r, r), dtype=F)
        s.m = None
        if axis is not None:
            w = unit(np.array(axis, dtype=F))
            u = np.cross(np.array(up, dtype=F), w)
            u = unit(u if np.linalg.norm(u) > 1e-4 else np.cross((1, 0, 0), w))
            s.m = np.stack([u, np.cross(w, u), w])

    def bounds(s):
        e = np.full(3, s.r.max()) if s.m is not None else s.r
        return s.c - e, s.c + e

    def __call__(s, x, y, z):
        x, y, z = x - s.c[0], y - s.c[1], z - s.c[2]
        if s.m is not None:
            m = s.m
            x, y, z = (m[0, 0] * x + m[0, 1] * y + m[0, 2] * z, m[1, 0] * x + m[1, 1] * y + m[1, 2] * z,
                       m[2, 0] * x + m[2, 1] * y + m[2, 2] * z)
        r = s.r
        k0 = np.sqrt((x / r[0])**2 + (y / r[1])**2 + (z / r[2])**2)
        k1 = np.sqrt((x / r[0]**2)**2 + (y / r[1]**2)**2 + (z / r[2]**2)**2)
        return np.where(k0 < 1e-3, -r.min(), k0 * (k0 - 1) / np.maximum(k1, 1e-6)).astype(F)


class Tube:
    """Swept ellipse along a Catmull-Rom spline.

    pts: control points; rx, ry: half width and half height (ry may be (up, down) pairs);
    up: reference vector (constant or per control point); p: superellipse exponent (2 = ellipse).
    """
    def __init__(s, pts, rx, ry=None, up=(0, 1, 0), n=None, p=2.0):
        pts = np.asarray(pts, dtype=F)
        n = n or max(10, 6 * (len(pts) - 1))
        s.c = spline(pts, n)
        s.rx = np.maximum(spline(rx, n)[:, 0], 0.004)
        ry = rx if ry is None else ry
        ry = np.asarray(ry, dtype=F)
        if ry.ndim == 1:
            ry = np.stack([ry, ry], -1)
        s.ry = np.maximum(spline(ry, n), 0.004)
        up = np.asarray(up, dtype=F)
        s.up = spline(up, n) if up.ndim == 2 else np.repeat(up[None], n, 0)
        s.p = p
        s.n = n

    def segs(s):
        for i in range(s.n - 1):
            a, b = s.c[i], s.c[i + 1]
            r = max(s.rx[i], s.rx[i + 1], s.ry[i].max(), s.ry[i + 1].max())
            yield i, np.minimum(a, b) - r, np.maximum(a, b) + r

    def bounds(s):
        lo = [q[1] for q in s.segs()]
        hi = [q[2] for q in s.segs()]
        return np.min(lo, 0), np.max(hi, 0)

    def seg(s, i, x, y, z, want_t=False):
        a, b = s.c[i], s.c[i + 1]
        ab = b - a
        L2 = max(float(ab @ ab), 1e-9)
        px, py, pz = x - a[0], y - a[1], z - a[2]
        t = np.clip((px * ab[0] + py * ab[1] + pz * ab[2]) / L2, 0, 1)
        w = ab / math.sqrt(L2)
        up = s.up[i] - w * float(s.up[i] @ w)
        nu = np.linalg.norm(up)
        up = up / nu if nu > 1e-3 else unit(np.cross(w, (1, 0, 0)))
        side = np.cross(up, w)
        ox, oy, oz = px - t * ab[0], py - t * ab[1], pz - t * ab[2]
        lx = ox * side[0] + oy * side[1] + oz * side[2]
        ly = ox * up[0] + oy * up[1] + oz * up[2]
        lz = ox * w[0] + oy * w[1] + oz * w[2]
        rx = s.rx[i] + (s.rx[i + 1] - s.rx[i]) * t
        ru = s.ry[i, 0] + (s.ry[i + 1, 0] - s.ry[i, 0]) * t
        rd = s.ry[i, 1] + (s.ry[i + 1, 1] - s.ry[i, 1]) * t
        ry = np.where(ly > 0, ru, rd)
        rz = np.minimum(rx, ry)
        if s.p == 2.0:
            k0 = np.sqrt((lx / rx)**2 + (ly / ry)**2 + (lz / rz)**2)
        else:
            q = (np.abs(lx / rx)**s.p + np.abs(ly / ry)**s.p + 1e-12)**(1 / s.p)
            k0 = np.sqrt(q * q + (lz / rz)**2)
        k1 = np.sqrt((lx / rx**2)**2 + (ly / ry**2)**2 + (lz / rz**2)**2)
        d = np.where(k0 < 1e-2, -rz, k0 * (k0 - 1) / np.maximum(k1, 1e-6)).astype(F)
        return (d, (i + t) / (s.n - 1)) if want_t else d

    def __call__(s, x, y, z):
        out = None
        for i in range(s.n - 1):
            d = s.seg(i, x, y, z)
            out = d if out is None else np.minimum(out, d)
        return out

    def param(s, v):
        """Distance and 0..1 position along the tube for points v (N, 3)."""
        d = np.full(len(v), BIG, F)
        t = np.zeros(len(v), F)
        for i in range(s.n - 1):
            e, u = s.seg(i, v[:, 0], v[:, 1], v[:, 2], True)
            m = e < d
            d[m] = e[m]
            t[m] = u[m]
        return d, t

    def tangent(s, t):
        g = unit(np.gradient(s.c, axis=0))
        i = np.clip((np.asarray(t) * (s.n - 1)).astype(int), 0, s.n - 1)
        return g[i]


def mirror(prim):
    """The same primitive on the left side (x -> -x), callable on points."""
    return lambda x, y, z: prim(-x, y, z)


class Field:
    """Signed distance grid. sym: only x >= 0 is computed, then mirrored."""
    def __init__(s, lo, hi, h, sym=True):
        s.h, s.sym = h, sym
        lo, hi = np.array(lo, float), np.array(hi, float)
        if sym:
            lo[0] = -4 * h
        n = np.ceil((hi - lo) / h).astype(int) + 1
        s.lo = lo
        s.ax = [(lo[i] + np.arange(n[i]) * h).astype(F) for i in range(3)]
        s.d = np.full(n, BIG, F)
        s.prims = {}
        log("grille", tuple(n), "= %.1f M" % (n.prod() / 1e6))

    def cells(s, lo, hi):
        sl = []
        for i in range(3):
            a = int(np.clip(math.floor((lo[i] - s.lo[i]) / s.h), 0, s.d.shape[i]))
            b = int(np.clip(math.ceil((hi[i] - s.lo[i]) / s.h) + 1, 0, s.d.shape[i]))
            sl.append(slice(a, b))
        x, y, z = s.ax[0][sl[0]][:, None, None], s.ax[1][sl[1]][None, :, None], s.ax[2][sl[2]][None, None, :]
        return tuple(sl), x, y, z

    def sample(s, prim, pad):
        lo, hi = prim.bounds()
        sl, x, y, z = s.cells(lo - pad, hi + pad)
        shape = s.d[sl].shape
        if 0 in shape:
            return sl, None
        if not isinstance(prim, Tube):
            return sl, np.broadcast_to(prim(x, y, z), shape)
        d = np.full(shape, BIG, F)
        base = [q.start for q in sl]
        for i, a, b in prim.segs():
            q, x, y, z = s.cells(a - pad, b + pad)
            loc = tuple(slice(q[k].start - base[k], q[k].stop - base[k]) for k in range(3))
            if 0 in d[loc].shape:
                continue
            d[loc] = np.minimum(d[loc], prim.seg(i, x, y, z))
        return sl, d

    def add(s, prim, k=0.08, name=None):
        """Smooth union; k is the width of the fillet between the masses."""
        sl, d = s.sample(prim, k + 0.10)
        if d is not None:
            a = s.d[sl]
            if k > 0:
                h = np.clip(0.5 + 0.5 * (a - d) / k, 0, 1)
                s.d[sl] = a + (d - a) * h - k * h * (1 - h)
            else:
                s.d[sl] = np.minimum(a, d)
        if name:
            s.prims.setdefault(name, []).append(prim)
        return prim

    def cut(s, prim, k=0.04, name=None):
        """Smooth subtraction (mouths, sockets, folds)."""
        sl, d = s.sample(prim, k + 0.10)
        if d is not None:
            a = s.d[sl]
            h = np.clip(0.5 - 0.5 * (a + d) / k, 0, 1)
            s.d[sl] = a + (-d - a) * h + k * h * (1 - h)
        if name:
            s.prims.setdefault(name, []).append(prim)
        return prim

    def fold(s, prim, depth=0.03, width=0.05):
        """Soft crease: pushes the surface in along a thin tube, without cutting."""
        sl, d = s.sample(prim, width * 3)
        if d is not None:
            s.d[sl] += depth * np.exp(-np.maximum(d, 0)**2 / (width * width)) * (np.abs(s.d[sl]) < 0.4)

    def eye(s, pos, r, look, up=(0, 1, 0), width=1.12, opening=0.52, lid=1.30, k=0.03):
        """Eyelids around an eyeball of radius r: a hood pierced by an almond opening."""
        pos, look = np.array(pos, F), unit(np.array(look, F))
        s.add(Ball(pos, r * lid), k, "lid")
        s.cut(Ball(pos, r * 1.03), 0.004, "socket")
        s.cut(Ball(pos + look * r * 0.95, (r * width, r * opening, r * 0.9), axis=look, up=up), 0.012, "slit")

    def mesh(s, blur=1):
        d = np.clip(s.d, -0.16, 0.16)
        for _ in range(blur):
            for ax in range(3):
                d = 0.25 * np.roll(d, 1, ax) + 0.5 * d + 0.25 * np.roll(d, -1, ax)
        lo = s.lo.copy()
        if s.sym:
            d = np.concatenate([d[:4:-1], d[4:]], 0)
            lo[0] = -s.ax[0][-1]
        g = openvdb.FloatGrid(0.16)
        g.copyFromArray(np.ascontiguousarray(d))
        v, q = g.convertToQuads(isovalue=0.0)
        v = (v * s.h + lo).astype(F)
        q = q.astype(np.int64)
        a, b, c = v[q[:, 0]], v[q[:, 1]], v[q[:, 2]]
        if np.einsum("ij,ij->i", a, np.cross(b, c)).sum() < 0:
            q = q[:, ::-1]
        m = Mesh(v, q)
        m.keep_main()
        log("maillage", len(m.v), "sommets")
        return m

    def near(s, name, v, both=True):
        """Distance from points to the named primitives (and their mirror images)."""
        out = np.full(len(v), BIG, F)
        for p in s.prims[name]:
            out = np.minimum(out, p(v[:, 0], v[:, 1], v[:, 2]))
            if both and s.sym:
                out = np.minimum(out, p(-v[:, 0], v[:, 1], v[:, 2]))
        return out


# ------------------------------------------------------------------ noise

_rng = np.random.default_rng(7)
_JIT = _rng.random((32, 32, 32, 4)).astype(F)
_GRAD = unit(_rng.normal(size=(32, 32, 32, 3)))


def vnoise(p):
    """Gradient noise, about -1..1 (no axis-aligned blocks, unlike value noise)."""
    i = np.floor(p).astype(np.int64)
    f = (p - i).astype(F)
    u = f * f * f * (f * (f * 6 - 15) + 10)
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                g = _GRAD[(i[:, 0] + a) & 31, (i[:, 1] + b) & 31, (i[:, 2] + c) & 31]
                w = (u[:, 0] if a else 1 - u[:, 0]) * (u[:, 1] if b else 1 - u[:, 1]) * (u[:, 2] if c else 1 - u[:, 2])
                r = r + w * (g[:, 0] * (f[:, 0] - a) + g[:, 1] * (f[:, 1] - b) + g[:, 2] * (f[:, 2] - c))
    return r * 1.7


_ROT = np.array([[0.36, 0.48, -0.80], [-0.80, 0.60, 0.0], [0.48, 0.64, 0.60]], F) * 2.03


def fbm(p, freq=1.0, octaves=4, gain=0.5, offset=0.0):
    p = np.asarray(p, dtype=F) * freq + offset
    s, a, tot = 0, 1.0, 0.0
    for _ in range(octaves):
        s = s + a * vnoise(p)
        tot += a
        p = p @ _ROT + 11.7
        a *= gain
    return s / tot


def ridged(p, freq=1.0, octaves=4, offset=0.0):
    p = np.asarray(p, dtype=F) * freq + offset
    s, a, tot = 0, 1.0, 0.0
    for _ in range(octaves):
        s = s + a * (1 - np.abs(vnoise(p)))
        tot += a
        p = p @ _ROT + 5.3
        a *= 0.5
    return s / tot


def cells(p, freq=1.0, offset=0.0):
    """Worley noise: F1, F2 - F1 and a random value per cell."""
    p = np.asarray(p, dtype=F) * freq + offset
    i = np.floor(p).astype(np.int64)
    f = (p - i).astype(F)
    d1 = np.full(len(p), 9, F)
    d2 = np.full(len(p), 9, F)
    cid = np.zeros(len(p), F)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                j = _JIT[(i[:, 0] + a) & 31, (i[:, 1] + b) & 31, (i[:, 2] + c) & 31]
                d = np.sqrt((a + j[:, 0] - f[:, 0])**2 + (b + j[:, 1] - f[:, 1])**2 + (c + j[:, 2] - f[:, 2])**2)
                n = d < d1
                d2 = np.where(n, d1, np.minimum(d2, d))
                cid = np.where(n, j[:, 3], cid)
                d1 = np.where(n, d, d1)
    return d1, d2 - d1, cid


# ------------------------------------------------------------------ high mesh

class Mesh:
    """Sculpted surface as arrays: v (N, 3), quads or triangles f, attributes a[name]."""
    def __init__(s, v, f):
        s.v, s.f, s.a = np.asarray(v, F), np.asarray(f, np.int64), {}
        s._cells = None

    def edges(s):
        k = s.f.shape[1]
        e = np.concatenate([s.f[:, [i, (i + 1) % k]] for i in range(k)])
        e = np.sort(e, 1)
        key = np.unique(e[:, 0] * len(s.v) + e[:, 1])
        return key // len(s.v), key % len(s.v)

    def keep_main(s):
        """Drops floating crumbs: keeps the largest connected component."""
        i, j = s.edges()
        lab = np.arange(len(s.v))
        while True:
            m = np.minimum(lab[i], lab[j])
            new = lab.copy()
            np.minimum.at(new, i, m)
            np.minimum.at(new, j, m)
            new = new[new]
            if (new == lab).all():
                break
            lab = new
        ids, cnt = np.unique(lab, return_counts=True)
        if len(ids) > 1:
            ok = lab == ids[cnt.argmax()]
            remap = np.cumsum(ok, dtype=np.int64) - 1
            s.f = remap[s.f[ok[s.f].all(1)]]
            s.v = s.v[ok]

    def refine(s, mask):
        """Splits in four the quads whose corners are all in mask, for finer stamps on heads and paws."""
        pick = mask[s.f].all(1)
        q, rest_ = s.f[pick], s.f[~pick]
        n = len(s.v)
        e = np.concatenate([np.sort(q[:, [k, (k + 1) % 4]], 1) for k in range(4)])
        key, inv = np.unique(e[:, 0] * n + e[:, 1], return_inverse=True)
        a, b = key // n, key % n
        k = len(q)
        mid = [n + inv[i * k:(i + 1) * k] for i in range(4)]
        cen = n + len(key) + np.arange(k)
        for name, val in list(s.a.items()):
            s.a[name] = np.concatenate([val, (val[a] + val[b]) / 2, val[q].mean(1)])
        s.v = np.concatenate([s.v, (s.v[a] + s.v[b]) / 2, s.v[q].mean(1)]).astype(F)
        s.f = np.concatenate([rest_] + [np.stack([q[:, i], mid[i], cen, mid[i - 1]], 1) for i in range(4)])
        s._cells = None
        log("raffiné", len(s.v), "sommets")

    def normals(s):
        f = s.f
        n = np.cross(s.v[f[:, 2]] - s.v[f[:, 0]], s.v[f[:, -1]] - s.v[f[:, 1]])
        out = np.zeros_like(s.v)
        for c in range(3):
            acc = np.zeros(len(s.v))
            for k in range(f.shape[1]):
                acc += np.bincount(f[:, k], n[:, c], len(s.v))
            out[:, c] = acc
        return unit(out)

    def relax(s, x, steps=5, keep=0.0):
        """Laplacian smoothing of a per-vertex quantity."""
        i, j = s.edges()
        deg = np.bincount(i, minlength=len(s.v)) + np.bincount(j, minlength=len(s.v))
        x = np.asarray(x, F)
        one = x.ndim == 1
        y = x[:, None] if one else x
        o = y.copy()
        for _ in range(steps):
            z = np.stack([np.bincount(i, y[j, c], len(s.v)) + np.bincount(j, y[i, c], len(s.v)) for c in range(y.shape[1])], 1)
            y = (0.5 * y + 0.5 * z / np.maximum(deg, 1)[:, None]) * (1 - keep) + o * keep
        y = y.astype(F)
        return y[:, 0] if one else y

    def cavity(s, steps=6):
        """Signed curvature: > 0 in hollows, < 0 on ridges (metres of offset)."""
        n = s.normals()
        return np.einsum("ij,ij->i", s.relax(s.v, steps) - s.v, n)

    def push(s, amount):
        s.v = (s.v + s.normals() * np.asarray(amount, F)[:, None]).astype(F)
        s._cells = None

    # -- stamps

    def _index(s, size):
        if s._cells and s._cells[0] == size:
            return s._cells
        lo = s.v.min(0) - size
        c = np.floor((s.v - lo) / size).astype(np.int64)
        dim = c.max(0) + 3
        key = (c[:, 0] * dim[1] + c[:, 1]) * dim[2] + c[:, 2]
        order = np.argsort(key, kind="stable")
        k = key[order]
        start = np.searchsorted(k, np.arange(dim.prod() + 1)) if dim.prod() < 4e6 else None
        s._cells = (size, lo, dim, order, k, start)
        return s._cells

    def around(s, p, r):
        size, lo, dim, order, k, start = s._cells
        a = np.maximum(np.floor((p - r - lo) / size).astype(int), 0)
        b = np.minimum(np.floor((p + r - lo) / size).astype(int), dim - 1)
        out = []
        for x in range(a[0], b[0] + 1):
            for y in range(a[1], b[1] + 1):
                base = (x * dim[1] + y) * dim[2]
                if start is not None:
                    i, j = start[base + a[2]], start[base + b[2] + 1]
                else:
                    i, j = np.searchsorted(k, base + a[2]), np.searchsorted(k, base + b[2] + 1)
                if j > i:
                    out.append(order[i:j])
        return np.concatenate(out) if out else np.empty(0, np.int64)

    def scatter(s, spacing, mask=None, seed=1, jitter=0.0, limit=60000):
        """Blue-noise points on the surface. spacing: scalar or per-vertex array. Returns vertex indices."""
        rng = np.random.default_rng(seed)
        sp = np.broadcast_to(np.asarray(spacing, F), (len(s.v),))
        ok = np.ones(len(s.v), bool) if mask is None else mask
        cand = np.flatnonzero(ok)
        if len(cand) == 0:
            return cand
        cell = float(sp[cand].max())
        grid = {}
        out = []
        cand = rng.permutation(cand)
        # about 14 tries per kept point are enough for a tight packing
        area = float(np.mean((s.v[s.f[:, 0]] - s.v[s.f[:, 1]])**2) ** 0.5) ** 2
        want = int(min(len(cand), 16 * (area / sp[cand].astype(np.float64)**2).sum() + 50, limit * 16))
        v, spl = s.v, sp
        for i in cand[:want]:
            p = v[i]
            r2 = float(spl[i])**2
            c = (int(p[0] // cell), int(p[1] // cell), int(p[2] // cell))
            hit = False
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        for q in grid.get((c[0] + dx, c[1] + dy, c[2] + dz), ()):
                            if (q[0] - p[0])**2 + (q[1] - p[1])**2 + (q[2] - p[2])**2 < r2:
                                hit = True
                                break
                        if hit:
                            break
                    if hit:
                        break
                if hit:
                    break
            if not hit:
                grid.setdefault(c, []).append((float(p[0]), float(p[1]), float(p[2])))
                out.append(i)
                if len(out) >= limit:
                    break
        return np.array(out, np.int64)

    def stamp(s, idx, flow, radius, shape, reach=1.0, seed=3):
        """Presses `shape(u, v, rnd) -> (height, edge)` at each vertex of idx.

        u runs along the flow, v across, both in units of the stamp radius. Overlapping stamps keep the
        highest one, like roof tiles. Returns height (in radius units scaled by radius), edge, random id.
        """
        rng = np.random.default_rng(seed)
        nrm = s.normals()
        rad = np.broadcast_to(np.asarray(radius, F), (len(s.v),))
        s._index(float(np.max(rad[idx])) * 1.01 if len(idx) else 0.1)
        H = np.zeros(len(s.v), F)
        E = np.zeros(len(s.v), F)
        R = np.zeros(len(s.v), F)
        for i in idx:
            r = float(rad[i])
            q = s.around(s.v[i], r * reach)
            if len(q) == 0:
                continue
            d = s.v[q] - s.v[i]
            n = nrm[i]
            w = flow[i] - n * float(flow[i] @ n)
            l = np.linalg.norm(w)
            w = w / l if l > 1e-5 else unit(np.cross(n, (0.3, 1, 0.2)))
            side = np.cross(n, w)
            u, v, z = d @ w / r, d @ side / r, d @ n / r
            ok = (u * u + v * v < reach * reach) & (np.abs(z) < 0.8 * reach) & (nrm[q] @ n > 0.1)
            if not ok.any():
                continue
            q, u, v = q[ok], u[ok], v[ok]
            rnd = rng.random(4)
            h, e = shape(u, v, rnd)
            h = h * r
            m = h > H[q]
            q = q[m]
            H[q], E[q], R[q] = h[m], np.broadcast_to(e, h.shape)[m], rnd[0]
        return H, E, R

    # -- Blender

    def object(s, name, collection=None, smooth_shade=True):
        me = bpy.data.meshes.new(name)
        k = s.f.shape[1]
        me.vertices.add(len(s.v))
        me.vertices.foreach_set("co", to_b(s.v).ravel())
        me.loops.add(len(s.f) * k)
        me.loops.foreach_set("vertex_index", s.f.ravel().astype(np.int32))
        me.polygons.add(len(s.f))
        me.polygons.foreach_set("loop_start", np.arange(0, len(s.f) * k, k, dtype=np.int32))
        me.update(calc_edges=True)
        if smooth_shade:
            me.shade_smooth()
        for key, val in s.a.items():
            val = np.asarray(val, F)
            if val.ndim == 1:
                me.attributes.new(key, "FLOAT", "POINT").data.foreach_set("value", val)
            elif val.shape[1] == 3:
                me.attributes.new(key, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", val.ravel())
            else:
                me.attributes.new(key, "FLOAT_COLOR", "POINT").data.foreach_set("color", val.ravel())
        ob = bpy.data.objects.new(name, me)
        (collection or bpy.context.scene.collection).objects.link(ob)
        return ob


def join_meshes(meshes):
    """Concatenates Mesh objects of the same face size; missing attributes become 0."""
    keys = sorted({k for m in meshes for k in m.a})
    off, vs, fs = 0, [], []
    tri = len({m.f.shape[1] for m in meshes}) > 1
    for m in meshes:
        vs.append(m.v)
        f = np.concatenate([m.f[:, [0, 1, 2]], m.f[:, [0, 2, 3]]]) if tri and m.f.shape[1] == 4 else m.f
        fs.append(f + off)
        off += len(m.v)
    out = Mesh(np.concatenate(vs), np.concatenate(fs))
    for k in keys:
        w = max((m.a[k].ndim for m in meshes if k in m.a))
        col = next(m.a[k].shape[1:] for m in meshes if k in m.a)
        out.a[k] = np.concatenate([np.asarray(m.a.get(k, np.zeros((len(m.v),) + col, F)), F) for m in meshes])
    return out


def tube_mesh(pts, radius, sides=12, rings=None, flat=1.0, up=(0, 1, 0), cap=True, twist=0.0, wobble=0.0, seed=0):
    """Tapered tube for tusks, horns, claws, teeth, branches. Returns Mesh with uv (u around, v along 0..1)."""
    rings = rings or max(6, 5 * len(pts))
    c = spline(pts, rings)
    r = np.maximum(spline(radius, rings)[:, 0], 0.0008)
    g = unit(np.gradient(c, axis=0))
    up = np.array(up, F)
    u = up - g[0] * float(up @ g[0])
    if np.linalg.norm(u) < 1e-2:
        u = np.cross(g[0], (1, 0, 0))
    u = unit(u)
    vs, uv = [], []
    if wobble:
        rng = np.random.default_rng(seed)
        ph = rng.random((3, 2)) * 6.28
    for i in range(rings):
        u = unit(u - g[i] * float(u @ g[i]))
        w = np.cross(g[i], u)
        a = np.arange(sides + 1) / sides * 2 * np.pi + twist * i / rings
        rr = r[i]
        if wobble:
            t = i / rings
            rr = rr * (1 + wobble * (np.sin(a * 2 + ph[0, 0] + t * 5) * 0.5 + np.sin(a * 3 + ph[1, 0] - t * 9) * 0.35 + np.sin(t * 23 + ph[2, 0]) * 0.4))
        vs.append(c[i] + (np.cos(a) * rr)[:, None] * w + (np.sin(a) * rr * flat)[:, None] * u)
        uv.append(np.stack([np.arange(sides + 1) / sides, np.full(sides + 1, i / (rings - 1))], 1))
    v = np.concatenate(vs)
    uv = np.concatenate(uv)
    k = sides + 1
    f = []
    for i in range(rings - 1):
        for j in range(sides):
            a, b = i * k + j, i * k + j + 1
            f.append((a, b, b + k, a + k))
    m = Mesh(v, np.array(f))
    m.uv = uv.astype(F)
    n = m.normals()
    if np.einsum("ij,ij->i", n, m.v - np.repeat(c, k, 0)).sum() < 0:
        m.f = m.f[:, ::-1]
    return m


# ------------------------------------------------------------------ scanned surfaces and node materials

def scan(name):
    """Paths of a CC0 surface: colour, normal, displacement, roughness/arm."""
    for kind in ("textures", "acg"):
        for d in (CC0 / kind).glob(f"{name}_1[kK]"):
            out = {}
            for f in d.iterdir():
                n = f.name.lower()
                if n.endswith("_diffuse.jpg") or n.endswith("_color.jpg"):
                    out["color"] = f
                elif "displacement" in n:
                    out["height"] = f
                elif n.endswith("nor_gl.jpg") or n.endswith("normalgl.jpg"):
                    out["normal"] = f
                elif "roughness" in n:
                    out["rough"] = f
                elif n.endswith("_arm.jpg"):
                    out["arm"] = f
                elif "opacity" in n:
                    out["alpha"] = f
            return out
    raise FileNotFoundError(name)


_mean = {}


def image(path, linear=False):
    im = bpy.data.images.load(str(path), check_existing=True)
    if linear:
        im.colorspace_settings.name = "Non-Color"
    return im


def image_mean(path):
    if path not in _mean:
        im = image(path)
        px = np.empty(len(im.pixels), F)
        im.pixels.foreach_get(px)
        c = px.reshape(-1, 4)[::7, :3]
        lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055)**2.4)
        _mean[path] = lin.mean(0)
    return _mean[path]


class Nodes:
    """Small builder for the sculpt materials. Every method returns an output socket."""
    def __init__(s, name):
        s.mat = bpy.data.materials.new(name)
        s.mat.use_nodes = True
        s.t = s.mat.node_tree
        s.t.nodes.clear()
        s.coord = s.new("ShaderNodeTexCoord").outputs["Object"]
        s.out = s.new("ShaderNodeOutputMaterial")

    def new(s, kind, **kw):
        n = s.t.nodes.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def link(s, a, b):
        if isinstance(a, bpy.types.NodeSocket):
            s.t.links.new(a, b)
        elif a is not None:
            if np.ndim(a) and len(b.default_value) == 4 and len(a) == 3:
                a = (*a, 1.0)
            b.default_value = a
        return b

    def attr(s, name, out="Fac"):
        return s.new("ShaderNodeAttribute", attribute_name=name).outputs[out]

    def math(s, op, a, b=0.0, c=None, clamp=False):
        n = s.new("ShaderNodeMath", operation=op, use_clamp=clamp)
        s.link(a, n.inputs[0])
        s.link(b, n.inputs[1])
        if c is not None:
            s.link(c, n.inputs[2])
        return n.outputs[0]

    def mul(s, a, b): return s.math("MULTIPLY", a, b)
    def add(s, a, b): return s.math("ADD", a, b)
    def sub(s, a, b): return s.math("SUBTRACT", a, b)

    def step(s, x, a, b, lo=0.0, hi=1.0):
        n = s.new("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        s.link(x, n.inputs[0])
        for i, v in enumerate((a, b, lo, hi)):
            n.inputs[i + 1].default_value = v
        return n.outputs[0]

    def mix(s, a, b, f, mode="MIX"):
        n = s.new("ShaderNodeMix", data_type="RGBA", blend_type=mode, clamp_factor=True)
        s.link(f, n.inputs[0])
        s.link(a, n.inputs[6])
        s.link(b, n.inputs[7])
        return n.outputs[2]

    def mixf(s, a, b, f):
        n = s.new("ShaderNodeMix", data_type="FLOAT", clamp_factor=True)
        s.link(f, n.inputs[0])
        s.link(a, n.inputs[2])
        s.link(b, n.inputs[3])
        return n.outputs[0]

    def noise(s, scale, detail=6.0, rough=0.55, offset=0.0, distortion=0.0, vector=None):
        n = s.new("ShaderNodeTexNoise")
        m = s.new("ShaderNodeMapping")
        s.link(vector or s.coord, m.inputs[0])
        m.inputs["Location"].default_value = (offset, offset * 0.7, -offset)
        s.link(m.outputs[0], n.inputs["Vector"])
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = distortion
        return n.outputs["Fac"]

    def place(s, size, rot=(0, 0, 0), warp=0.0, vector=None):
        """Texture space where one tile measures `size` metres."""
        m = s.new("ShaderNodeMapping")
        v = vector or s.coord
        if warp:
            n = s.new("ShaderNodeTexNoise")
            s.link(v, n.inputs["Vector"])
            n.inputs["Scale"].default_value = 1.3
            a = s.new("ShaderNodeVectorMath", operation="MULTIPLY_ADD")
            s.link(n.outputs["Color"], a.inputs[0])
            a.inputs[1].default_value = (warp, warp, warp)
            s.link(v, a.inputs[2])
            v = a.outputs[0]
        s.link(v, m.inputs[0])
        q = size if np.ndim(size) else (size,) * 3
        m.inputs["Scale"].default_value = tuple(1.0 / x for x in q)
        m.inputs["Rotation"].default_value = tuple(math.radians(a) for a in rot)
        return m.outputs[0]

    def tex(s, path, vec, linear=False, blend=0.35):
        n = s.new("ShaderNodeTexImage", image=image(path, linear), projection="BOX", projection_blend=blend)
        s.link(vec, n.inputs[0])
        return n.outputs["Color"]

    def bw(s, c):
        n = s.new("ShaderNodeRGBToBW")
        s.link(c, n.inputs[0])
        return n.outputs[0]

    def surface(s, name, size, tint=None, keep=0.35, amount=1.0, rot=(0, 0, 0), warp=0.0):
        """Scanned surface. tint: recolours it (keep = share of the scan's own hue). Returns colour, height."""
        p = scan(name)
        vec = s.place(size, rot, warp)
        c = s.tex(p["color"], vec)
        h = s.bw(s.tex(p["height"], vec, True)) if "height" in p else s.bw(c)
        if tint is not None:
            mean = image_mean(p["color"])
            lum = float(mean @ (0.2126, 0.7152, 0.0722))
            grey = s.math("DIVIDE", s.bw(c), lum)
            if amount != 1.0:
                grey = s.math("POWER", grey, amount)
            comb = s.new("ShaderNodeCombineColor")
            for i in range(3):
                s.link(grey, comb.inputs[i])
            t = s.mix(comb.outputs[0], tint, 1.0, "MULTIPLY")
            own = s.mix(c, tuple(float(x) for x in np.array(tint) / np.maximum(mean, 1e-3)), 1.0, "MULTIPLY")
            c = s.mix(t, own, keep)
        return c, h

    def finish(s, color, height=None, rough=0.7, glow=0.0, bump=0.01, normal=None):
        """Keeps the sockets needed by the bakes and wires a preview shader."""
        s.color, s.rough, s.glow = color, rough, glow
        b = s.new("ShaderNodeBsdfPrincipled")
        s.link(color, b.inputs["Base Color"])
        s.link(rough, b.inputs["Roughness"])
        b.inputs["Specular IOR Level"].default_value = 0.35
        if height is not None:
            n = s.new("ShaderNodeBump")
            n.inputs["Strength"].default_value = 1.0
            n.inputs["Distance"].default_value = bump
            s.link(height, n.inputs["Height"])
            s.link(n.outputs[0], b.inputs["Normal"])
        s.bsdf = b
        s.emit = s.new("ShaderNodeEmission")
        s.t.links.new(b.outputs[0], s.out.inputs[0])
        return s.mat

    def show(s, what):
        """Switches the output: 'lit', 'color' or 'data' (0, roughness, mask)."""
        for l in list(s.out.inputs[0].links):
            s.t.links.remove(l)
        if what == "lit":
            s.t.links.new(s.bsdf.outputs[0], s.out.inputs[0])
            return
        for l in list(s.emit.inputs[0].links):
            s.t.links.remove(l)
        if what == "color":
            s.link(s.color, s.emit.inputs[0])
        else:
            c = s.new("ShaderNodeCombineColor")
            s.link(0.0, c.inputs[0])
            s.link(s.rough, c.inputs[1])
            s.link(s.glow, c.inputs[2])
            s.t.links.new(c.outputs[0], s.emit.inputs[0])
        s.t.links.new(s.emit.outputs[0], s.out.inputs[0])


# ------------------------------------------------------------------ scene, previews

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    try:
        p.compute_device_type = "HIP"
        p.get_devices()
        for d in p.devices:
            d.use = d.type == "HIP" and "9070" in d.name
        sc.cycles.device = "GPU"
    except TypeError:
        sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.68, 0.72, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 3.4
    sun.data.color = (1.0, 0.92, 0.8)
    sun.data.angle = 0.02
    sun.rotation_euler = (math.radians(50), math.radians(8), math.radians(-38))
    sc.collection.objects.link(sun)
    fl = bpy.data.objects.new("floor", bpy.data.meshes.new("floor"))
    fl.data.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("floor")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.26, 0.26, 0.22, 1)
    fl.data.materials.append(m)
    sc.collection.objects.link(fl)
    return sc


def shoot(path, eye, target, fov=50, size=(960, 600)):
    sc = bpy.context.scene
    cam = bpy.data.objects.get("cam")
    if cam is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    e, t = Vector(to_b(eye)), Vector(to_b(target))
    cam.location = e
    cam.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle = math.radians(fov)
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.image_settings.file_format = "JPEG"
    sc.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    log("image", path)


# ------------------------------------------------------------------ game mesh

def select(*obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[-1]


def decimate(ob, tris, weight=None):
    """Collapse to `tris` triangles. weight: per-vertex 0..1, higher keeps more detail."""
    select(ob)
    count = lambda: sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if weight is not None:
        g = ob.vertex_groups.new(name="keep")
        w = np.clip(np.round(np.asarray(weight) * 10) / 10, 0, 1) * 0.86     # 1 would forbid any collapse
        for q in np.unique(w):
            if q > 0:
                g.add(np.flatnonzero(w == q).tolist(), float(q), "REPLACE")
    for step in range(3):
        now = count()
        if now < tris * 1.06:
            break
        m = ob.modifiers.new("d", "DECIMATE")
        if weight is not None:
            m.vertex_group = "keep"
            m.invert_vertex_group = True
            m.vertex_group_factor = 1.0
        m.ratio = tris / now
        bpy.ops.object.modifier_apply(modifier="d")
    if weight is not None:
        ob.vertex_groups.remove(ob.vertex_groups["keep"])
    ob.modifiers.new("t", "TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier="t")
    ob.data.shade_smooth()
    log(ob.name, "->", len(ob.data.polygons), "triangles")
    return ob


def verts_of(ob):
    """Vertex positions of a Blender object, back in the Godot frame."""
    v = np.empty(len(ob.data.vertices) * 3, F)
    ob.data.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    return np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)


def faces_of(ob):
    f = np.empty(len(ob.data.loops), np.int32)
    ob.data.loops.foreach_get("vertex_index", f)
    return f.reshape(-1, 3).astype(np.int64)


def chart(ob, label, scale=None, smooth_steps=6, method="ANGLE_BASED"):
    """UV unwrap: seams run between faces of different `label(center) -> int`; scale(center) per face."""
    v, f = verts_of(ob), faces_of(ob)
    c = v[f].mean(1)
    lab = np.asarray(label(c), np.int64)
    # face adjacency
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    fid = np.tile(np.arange(len(f)), 3)
    key = e[:, 0] * len(v) + e[:, 1]
    o = np.argsort(key, kind="stable")
    same = key[o][1:] == key[o][:-1]
    a, b = fid[o][:-1][same], fid[o][1:][same]
    pair_key = key[o][:-1][same]
    n = int(lab.max()) + 1
    for _ in range(smooth_steps):                    # majority vote straightens the borders
        votes = np.zeros((len(f), n), F)
        votes[np.arange(len(f)), lab] = 1.5
        np.add.at(votes, (a, lab[b]), 1)
        np.add.at(votes, (b, lab[a]), 1)
        lab = votes.argmax(1)
    comp = np.arange(len(f))                         # connected charts; crumbs join a neighbour
    for _ in range(3):
        comp = np.arange(len(f))
        s = lab[a] == lab[b]
        while True:
            m = np.minimum(comp[a[s]], comp[b[s]])
            new = comp.copy()
            np.minimum.at(new, a[s], m)
            np.minimum.at(new, b[s], m)
            new = new[new]
            if (new == comp).all():
                break
            comp = new
        ids, cnt = np.unique(comp, return_counts=True)
        small = np.isin(comp, ids[cnt < 40])
        t = small[a] & ~small[b]
        lab[a[t]] = lab[b[t]]
        t = small[b] & ~small[a]
        lab[b[t]] = lab[a[t]]
    seam_keys = pair_key[lab[a] != lab[b]]
    ed = np.empty(len(ob.data.edges) * 2, np.int32)
    ob.data.edges.foreach_get("vertices", ed)
    ed = np.sort(ed.reshape(-1, 2).astype(np.int64), 1)
    seam = np.isin(ed[:, 0] * len(v) + ed[:, 1], seam_keys)
    ob.data.edges.foreach_set("use_seam", seam)
    if not ob.data.uv_layers:
        ob.data.uv_layers.new(name="UVMap")
    select(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method=method, margin=0.0)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    if scale is not None:
        k = np.asarray(scale(c), F)
        ids, inv = np.unique(comp, return_inverse=True)
        ks = np.bincount(inv, k) / np.bincount(inv)
        uv = np.empty(len(ob.data.loops) * 2, F)
        ob.data.uv_layers.active.data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 3, 2) * ks[inv][:, None, None]
        ob.data.uv_layers.active.data.foreach_set("uv", uv.ravel())
    log(ob.name, "cartes UV :", len(np.unique(comp)))


def pack(obs, margin=0.004):
    select(*obs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=margin, rotate=True, scale=True, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    log("dépliage rangé")


def bake(pairs, name, size=2048, extrude=0.05, ray=0.14, ao_dist=0.9, ao_extra=()):
    """pairs: [(high object, low object, Nodes)]. Writes raw colour, normal, ao and data PNG in WORK."""
    WORK.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    sc.world.light_settings.distance = ao_dist
    floor = bpy.data.objects.get("floor")
    if floor:
        floor.hide_render = True
    imgs = {}
    for kind in ("color", "normal", "ao", "data"):
        im = bpy.data.images.new(f"{name}_{kind}", size, size, float_buffer=False)
        if kind != "color":
            im.colorspace_settings.name = "Non-Color"
        imgs[kind] = im
    m = bpy.data.materials.new("target")
    m.use_nodes = True
    node = m.node_tree.nodes.new("ShaderNodeTexImage")
    m.node_tree.nodes.active = node
    lows = {p[1] for p in pairs}
    for lo in lows:
        lo.data.materials.clear()
        lo.data.materials.append(m)
    everything = [o for o in bpy.data.objects if o.type == "MESH"]
    for kind in ("color", "data", "normal", "ao"):
        node.image = imgs[kind]
        for k, (hi, lo, nodes) in enumerate(pairs):
            nodes.show({"color": "color", "data": "data"}.get(kind, "lit"))
            for o in everything:
                o.hide_render = o not in (hi, lo) and not (kind == "ao" and o in ao_extra)
            select(hi, lo)
            sc.cycles.samples = {"color": 4, "data": 2, "normal": 4, "ao": 48}[kind]
            sc.cycles.use_denoising = False
            bpy.ops.object.bake(
                type={"color": "EMIT", "data": "EMIT", "normal": "NORMAL", "ao": "AO"}[kind],
                use_selected_to_active=True, cage_extrusion=extrude, max_ray_distance=ray,
                margin=12, margin_type="EXTEND", use_clear=k == 0, normal_space="TANGENT")
        path = WORK / f"{name}_{kind}.png"
        imgs[kind].filepath_raw = str(path)
        imgs[kind].file_format = "PNG"
        imgs[kind].save()
        log("cuisson", kind)
    for o in everything:
        o.hide_render = False
    return imgs


# ------------------------------------------------------------------ rig and export

class Rig:
    """Joints in the Godot frame. Rest rotations are dropped by the game (identity), only positions matter."""
    def __init__(s):
        s.j = []
        s.i = {}

    def add(s, name, pos, parent=None, tail=None):
        s.i[name] = len(s.j)
        s.j.append({"name": name, "pos": np.array(pos, F), "parent": parent, "tail": tail})

    def side(s, name, pos, parent=None, tail=None):
        """Adds name_l (x < 0 in the game: the beast's left) and name_r."""
        for q, k in (("l", -1), ("r", 1)):
            f = np.array([k, 1, 1], F)
            p = parent
            if p and (p + "_" + q) in s.i:
                p = p + "_" + q
            s.add(f"{name}_{q}", np.array(pos, F) * f, p, None if tail is None else np.array(tail, F) * f)

    def pos(s, name):
        return s.j[s.i[name]]["pos"]

    def armature(s):
        ob = bpy.data.objects.new("Armature", bpy.data.armatures.new("Armature"))
        bpy.context.scene.collection.objects.link(ob)
        select(ob)
        bpy.ops.object.mode_set(mode="EDIT")
        eb = ob.data.edit_bones
        for j in s.j:
            b = eb.new(j["name"])
            b.head = Vector(to_b(j["pos"]))
            kids = [k["pos"] for k in s.j if k["parent"] == j["name"]]
            t = j["tail"] if j["tail"] is not None else (np.mean(kids, 0) if kids else None)
            if t is None or np.linalg.norm(np.array(t) - j["pos"]) < 0.02:
                p = s.j[s.i[j["parent"]]]["pos"] if j["parent"] else j["pos"] + np.array([0, 0, 0.3])
                d = unit(j["pos"] - p) * 0.2
                t = j["pos"] + (d if np.linalg.norm(d) > 0.01 else np.array([0, 0, -0.2]))
            b.tail = Vector(to_b(np.asarray(t, F)))
            if j["parent"]:
                b.parent = eb[j["parent"]]
        bpy.ops.object.mode_set(mode="OBJECT")
        return ob

    def weights(s, v, seg, blend, extra=None):
        """Weights from distances to bone segments.

        seg: {bone: [(a, b, ra, rb), ...]}; blend: softness in metres (scalar or per vertex).
        extra(name, v) may return a multiplier per vertex.
        """
        names = [j["name"] for j in s.j]
        W = np.zeros((len(v), len(names)), F)
        D = np.full((len(v), len(names)), BIG, F)
        for name, segs in seg.items():
            k = s.i[name]
            for a, b, ra, rb in segs:
                a, b = np.array(a, F), np.array(b, F)
                ab = b - a
                t = np.clip((v - a) @ ab / max(float(ab @ ab), 1e-9), 0, 1)
                d = np.linalg.norm(v - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)
                D[:, k] = np.minimum(D[:, k], d)
        best = D.min(1, keepdims=True)
        W = np.exp(-(D - best) / np.reshape(np.asarray(blend, F), (-1, 1)))
        W[D > BIG * 0.9] = 0
        if extra is not None:
            for name in seg:
                q = extra(name, v)
                if q is not None:
                    W[:, s.i[name]] *= q
        return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


def limit4(W):
    o = np.argsort(-W, 1)[:, :4]
    q = np.take_along_axis(W, o, 1)
    q[q < 0.02] = 0
    q /= np.maximum(q.sum(1, keepdims=True), 1e-9)
    out = np.zeros_like(W)
    np.put_along_axis(out, o, q, 1)
    return out


def bind(ob, rig, W, arm):
    W = limit4(W)
    ob.vertex_groups.clear()
    for k, j in enumerate(rig.j):
        g = ob.vertex_groups.new(name=j["name"])
        w = np.round(W[:, k], 2)
        for q in np.unique(w):
            if q > 0:
                g.add(np.flatnonzero(w == q).tolist(), float(q), "REPLACE")
    ob.parent = arm
    m = ob.modifiers.new("Armature", "ARMATURE")
    m.object = arm


def rigid(ob, rig, bone, arm):
    W = np.zeros((len(ob.data.vertices), len(rig.j)), F)
    W[:, rig.i[bone]] = 1
    bind(ob, rig, W, arm)


def vcol(ob, rgba):
    """Vertex colour for the game: rgba (N, 4), linear."""
    a = ob.data.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.asarray(rgba, F).ravel())
    ob.data.color_attributes.active_color = a


def export(name, obs, arm, info):
    out = GAME / "models" / "beasts"
    out.mkdir(parents=True, exist_ok=True)
    select(*obs, arm)
    bpy.ops.export_scene.gltf(
        filepath=str(out / f"{name}.glb"), export_format="GLB", use_selection=True, export_yup=True,
        export_materials="NONE", export_tangents=True, export_normals=True, export_texcoords=True,
        export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_skins=True, export_animations=False,
        export_morph=False, export_def_bones=False, export_all_influences=False, export_influence_nb=4)
    (out / f"{name}.json").write_text(json.dumps(info, separators=(",", ":"), default=lambda x: np.round(np.asarray(x, float), 4).tolist()), encoding="utf-8")
    log("export", out / f"{name}.glb", "%.2f Mo" % ((out / f"{name}.glb").stat().st_size / 1e6))


def rig_info(rig):
    return [{"n": j["name"], "p": -1 if j["parent"] is None else rig.i[j["parent"]], "at": np.round(j["pos"].astype(float), 4).tolist()} for j in rig.j]


# ------------------------------------------------------------------ from the sculpt to the game mesh

def nearest(src, pts):
    """Index of the closest src vertex for each point."""
    from mathutils.kdtree import KDTree
    kd = KDTree(len(src))
    for i, p in enumerate(src.tolist()):
        kd.insert(p, i)
    kd.balance()
    return np.array([kd.find(p)[1] for p in pts.tolist()], np.int64)


def low_mesh(hi, name, tris, detail=None):
    """Decimated copy of the sculpt. Returns (object, Mesh view, index of the source vertex)."""
    q = Mesh(hi.v, hi.f)
    ob = decimate(q.object(name), tris, detail)
    lm = Mesh(verts_of(ob), faces_of(ob))
    return ob, lm, nearest(hi.v, lm.v)


def soft_weights(lm, W, steps=10):
    """Blurs the weights over the surface so that joints bend like flesh."""
    return np.stack([lm.relax(W[:, k], steps) if W[:, k].max() > 0 else W[:, k] for k in range(W.shape[1])], 1)


def limb(joints, radii):
    """Bone segments of a limb: [(bone, a, b, ra, rb)] from joint positions."""
    return [(joints[i], joints[i + 1], radii[i], radii[i + 1]) for i in range(len(joints) - 1)]


def with_uv(mesh, name, smooth_shade=True):
    """Object from a tube_mesh, keeping its (around, along) UV."""
    uv = mesh.uv
    ob = mesh.object(name, smooth_shade=smooth_shade)
    layer = ob.data.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", uv[mesh.f.ravel()].astype(F).ravel())
    return ob


def join_uv(meshes):
    out = join_meshes(meshes)
    out.uv = np.concatenate([m.uv for m in meshes])
    return out


def cone_teeth(items, sides=7, rings=6, bend=(0, 0, -0.12)):
    """Teeth or claws: [(base, tip, radius)] slightly curved."""
    out = []
    for a, b, r in items:
        a, b = np.array(a, F), np.array(b, F)
        mid = (a + b) / 2 - np.array(bend, F) * np.linalg.norm(b - a)
        out.append(tube_mesh([a, mid, b], [r, r * 0.82, r * 0.08], sides, rings))
    return join_uv(out)


def cards(points, normals, flow, length, width, W=None, lift=0.35, droop=0.0, segs=3, columns=8, pick=None, seed=2, sink=0.02, spread=0.5, cup=0.0):
    """Hair, moss and grass strips lying along the flow.

    One strip of `segs` quads per point. UV: a column of the atlas, v = 0 at the root.
    Attribute tint: (tip factor, random, 0, 1). Returns Mesh (quads) with uv, normal override and weights.
    """
    rng = np.random.default_rng(seed)
    n = len(points)
    L = np.broadcast_to(np.asarray(length, F), (n,)) * rng.uniform(0.75, 1.25, n)
    Wd = np.broadcast_to(np.asarray(width, F), (n,)) * rng.uniform(0.8, 1.25, n)
    nr = unit(normals)
    d = flow - nr * np.einsum("ij,ij->i", flow, nr)[:, None]
    d = unit(d + 1e-4)
    a = rng.normal(0, spread, n)
    side0 = np.cross(nr, d)
    d = d * np.cos(a)[:, None] + side0 * np.sin(a)[:, None]
    side = np.cross(nr, d)
    lf = np.broadcast_to(np.asarray(lift, F), (n,)) * rng.uniform(0.6, 1.4, n)
    dr = np.broadcast_to(np.asarray(droop, F), (n,))
    col = rng.integers(0, columns, n) if pick is None else np.asarray(pick)
    vs, uv, nn, tint = [], [], [], []
    p = points - nr * sink
    ang = lf.copy()
    down = np.array([0, -1, 0], F)
    dirv = d
    for k in range(segs + 1):
        t = k / segs
        w = Wd * (1 - 0.15 * t)
        c = p + (nr * (cup * w)[:, None] if cup else 0)
        vs += [p - side * (w * 0.5)[:, None], p + side * (w * 0.5)[:, None]]
        uv += [np.stack([(col + 0.02) / columns, np.full(n, t)], 1), np.stack([(col + 0.98) / columns, np.full(n, t)], 1)]
        nn += [unit(nr - side * 0.35), unit(nr + side * 0.35)]
        r = rng.random(n) if k == 0 else r
        tint += [np.stack([np.full(n, t), r, np.zeros(n), np.ones(n)], 1)] * 2
        if k == segs:
            break
        dirv = unit(d * np.cos(ang)[:, None] + nr * np.sin(ang)[:, None] + down * (dr * (t + 1 / segs))[:, None])
        p = p + dirv * (L / segs)[:, None]
        ang = ang * 0.45
    m = 2 * (segs + 1)
    V = np.stack(vs, 1).reshape(-1, 3)
    f = []
    base = np.arange(n) * m
    for k in range(segs):
        f.append(np.stack([base + 2 * k, base + 2 * k + 1, base + 2 * k + 3, base + 2 * k + 2], 1))
    out = Mesh(V, np.concatenate(f))
    out.uv = np.stack(uv, 1).reshape(-1, 2).astype(F)
    out.nrm = np.stack(nn, 1).reshape(-1, 3).astype(F)
    out.tint = np.stack(tint, 1).reshape(-1, 4).astype(F)
    out.owner = np.repeat(np.arange(n), m)
    if W is not None:
        out.W = W[out.owner]
    return out


def card_object(mesh, name, rig, arm):
    ob = with_uv(mesh, name)
    vcol(ob, mesh.tint)
    ob.data.normals_split_custom_set_from_vertices(to_b(mesh.nrm).tolist())
    bind(ob, rig, mesh.W, arm)
    return ob


def hit(part, bone, at, r):
    return {"part": part, "bone": bone, "at": [float(x) for x in at], "r": float(r)}


def both(part, bone, at, r):
    """The same hit sphere on both sides (bones end with _l and _r; a part ending with _ gets a side too)."""
    out = []
    for q, k in (("l", -1), ("r", 1)):
        out.append(hit(part + q if part.endswith("_") else part, bone if not bone.endswith("_") else bone + q, (at[0] * k, at[1], at[2]), r))
    return out


def side_only(name, p):
    """Keeps the left limbs from pulling the right half of the body, and the reverse."""
    if name.endswith("_l"):
        return smooth(0.10, -0.10, p[:, 0])
    if name.endswith("_r"):
        return smooth(-0.10, 0.10, p[:, 0])
    return None


def assemble(name, m, hi, nodes, tris, detail, label, uvscale, rig, seg, blend=0.055, relax=9, size=2048, extrude=0.022, ray=0.06, fix=None, vertex=None, ao_dist=0.9):
    """Decimates, unwraps, bakes and skins the sculpt. fix(lm, W) edits the weights; vertex(src) gives COLOR."""
    ob, lm, src = low_mesh(m, "body", tris, detail)
    chart(ob, label, uvscale)
    pack([ob])
    bake([(hi, ob, nodes)], name, size, extrude=extrude, ray=ray, ao_dist=ao_dist)
    arm = rig.armature()
    W = soft_weights(lm, rig.weights(lm.v, seg, blend, side_only), relax)
    if fix is not None:
        W = fix(lm, W)
    bind(ob, rig, W, arm)
    if vertex is not None:
        vcol(ob, vertex(src))
    return ob, lm, W, arm


class Hair:
    """Collects strips over a sculpt and turns them into one skinned object."""
    def __init__(s, m, lm, W):
        s.m, s.lm, s.W, s.n, s.sets = m, lm, W, m.normals(), []

    def add(s, mask, spacing, length, width, lift, droop, flow, seed, cols, segs=3, spread=0.5, sink=0.02):
        idx = s.m.scatter(spacing, mask, seed=seed)
        if len(idx) == 0:
            return
        rng = np.random.default_rng(seed)
        fl = np.asarray(flow, F)
        fl = fl[idx] if fl.ndim == 2 else np.broadcast_to(fl, (len(idx), 3))
        pick = lambda q: q[idx] if np.ndim(q) == 1 else q
        s.sets.append(cards(s.m.v[idx], s.n[idx], fl, pick(length), pick(width), s.W[nearest(s.lm.v, s.m.v[idx])], lift, droop, segs=segs,
                            pick=np.array(cols)[rng.integers(0, len(cols), len(idx))], seed=seed, spread=spread, sink=sink))
        log("mèches", len(idx))

    def object(s, name, rig, arm):
        out = join_uv(s.sets)
        for k in ("nrm", "tint", "W"):
            setattr(out, k, np.concatenate([getattr(q, k) for q in s.sets]))
        return card_object(out, name, rig, arm)


def grow(items, m, lm, W, rig, seed=1, sink=0.03):
    """Plant placements for the game: items = [(kind, vertex indices, size low, size high, lean to the vertical 0..1)]."""
    rng = np.random.default_rng(seed)
    n = m.normals()
    out = []
    for kind, idx, lo, hi, up in items:
        if len(idx) == 0:
            continue
        own = nearest(lm.v, m.v[idx])
        for i, o in zip(idx, own):
            d = unit(n[i] * (1 - up) + np.array([0, 1, 0], F) * up)
            out.append({"k": kind, "b": rig.j[int(W[o].argmax())]["name"], "at": np.round((m.v[i] - n[i] * sink).astype(float), 3).tolist(),
                        "up": np.round(d.astype(float), 3).tolist(), "yaw": round(float(rng.random() * 6.283), 2), "s": round(float(rng.uniform(lo, hi)), 3), "r": round(float(rng.random()), 2)})
    return out


def closest(m, points, normal_min=None):
    """Indices of the sculpt vertices closest to hand-placed points."""
    return nearest(m.v, np.array(points, F))


def eye_ball(pos, r, color=(0.05, 0.022, 0.006)):
    """Dark ball for the Blender previews."""
    m = bpy.data.materials.get("eye") or bpy.data.materials.new("eye")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (*color, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.05
    for k in (1, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=Vector(to_b(np.array(pos, F) * (k, 1, 1))))
        bpy.context.object.data.materials.append(m)
        bpy.ops.object.shade_smooth()


def preview(name, out, views, which):
    for key, (e, t, f) in views.items():
        if which == "all" or key in which.split(","):
            shoot(Path(out) / f"{name}_{key}.jpg", e, t, f)
    sys.exit(0)


def resin(center, radii, seed=1, subdiv=3):
    """Faceted lump of amber or crystal. Returns Mesh with uv."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=1)
    o = bpy.context.object
    v, f = verts_of(o), faces_of(o)
    bpy.data.objects.remove(o)
    d1, d2, cid = cells(v * 1.0, 1.7, offset=seed * 3.1)
    v = v * (0.80 + 0.32 * cid + 0.10 * fbm(v, 2.0, 2, offset=seed))[:, None] * np.array(radii, F) + np.array(center, F)
    m = Mesh(v, f)
    m.uv = np.stack([np.arctan2(v[:, 0] - center[0], v[:, 2] - center[2]) / 6.2832 + 0.5, (v[:, 1] - v[:, 1].min()) / max(np.ptp(v[:, 1]), 1e-3)], 1).astype(F)
    return m


def shard(base, tip, r, sides=6, seed=0, waist=0.62):
    """Cut-glass prism with flat facets (split normals). Returns Mesh with uv (v = 0 at the base)."""
    rng = np.random.default_rng(seed)
    base, tip = np.array(base, F), np.array(tip, F)
    ax = tip - base
    L = float(np.linalg.norm(ax))
    w = ax / L
    u = unit(np.cross(w, (0.31, 0.2, 0.93)))
    q = np.cross(w, u)
    a = np.arange(sides) / sides * 2 * np.pi + rng.normal(0, 0.16, sides) + rng.random() * 6
    flat = rng.uniform(0.6, 0.85)
    rad = r * rng.uniform(0.85, 1.12, sides)
    ring = lambda t, k, sh: base + w * (L * t) + (np.cos(a) * rad * k)[:, None] * u + (np.sin(a) * rad * k * flat)[:, None] * q + w * (L * sh * rng.normal(0, 1, sides))[:, None]
    rings = [ring(-0.06, 0.72, 0), ring(waist * 0.35, 1.0, 0.015), ring(waist, 0.78, 0.045)]
    apex = tip + u * r * rng.normal(0, 0.25)
    vs, fs, uv = [], [], []
    tv = [0.0, waist * 0.35, waist]
    for k in range(sides):
        n = (k + 1) % sides
        for i in range(2):
            b = len(vs)
            vs += [rings[i][k], rings[i][n], rings[i + 1][n], rings[i + 1][k]]
            uv += [(0, tv[i]), (1, tv[i]), (1, tv[i + 1]), (0, tv[i + 1])]
            fs += [(b, b + 1, b + 2), (b, b + 2, b + 3)]
        b = len(vs)
        vs += [rings[2][k], rings[2][n], apex]
        uv += [(0, tv[2]), (1, tv[2]), (0.5, 1)]
        fs += [(b, b + 1, b + 2)]
    m = Mesh(np.array(vs), np.array(fs))
    fn = m.normals()
    if np.einsum("ij,ij->i", fn, m.v - (base + ax * 0.4)).sum() < 0:
        m.f = m.f[:, ::-1]
    m.uv = np.array(uv, F)
    return m
