"""Shared tools of the places of Le Berceau and Les Serres: relief of the great map, raw meshes,
giant trees drawn as distance fields (trunk, roots, limbs, hollows), sprays of leaves.

Needs numpy, scipy, scikit-image, shapely, contourpy, mapbox_earcut, embreex and Pillow, in a scratch venv.
The raw meshes go through friches/sites/wilds/bake.gd.
"""
import json
import struct
import zlib
from pathlib import Path

import numpy as np

from ruinlib import UP, noise, rot, smooth, unit, vec  # noqa: F401

HERE = Path(__file__).resolve().parent
GAME = HERE.parent.parent / "VesperGodot" / "friches"
ATLAS = GAME / "atlas"
CC0 = HERE.parents[2] / "work" / "cc0"
TAU = 2 * np.pi


# ================================================================ the land

class Land:
    """Relief around a place, in its own frame: x east, z south, y above the ground of its centre."""

    def __init__(self, key):
        self.h = np.frombuffer(zlib.decompress((ATLAS / "height.bin").read_bytes()), np.float32).reshape(2049, 2049)
        plan = json.loads((ATLAS / "plan.json").read_text("utf-8"))
        self.place = next(p for p in plan["places"] if p["key"] == key)
        self.at = np.array(self.place["at"], float)
        self.y0 = 0.0
        self.y0 = float(self(0.0, 0.0))

    def __call__(self, x, z):
        from scipy.ndimage import map_coordinates
        x, z = np.broadcast_arrays(np.asarray(x, float) + self.at[0] + 1024, np.asarray(z, float) + self.at[1] + 1024)
        q = map_coordinates(self.h, [z.ravel(), x.ravel()], order=1, mode="nearest") - self.y0
        return q.reshape(x.shape)


# ================================================================ raw meshes

def put(blob, kind, arr, dtype=np.float32):
    """Appends an array in Godot's own binary form (see bytes_to_var)."""
    start = len(blob)
    a = np.ascontiguousarray(arr, dtype)
    blob.extend(struct.pack("<II", kind, a.size // {30: 1, 32: 1, 35: 2, 36: 3, 37: 4}[kind]) + a.tobytes())
    return [start, len(blob) - start]


def square(nrm, tan):
    """Tangents at right angles with the normals: the compressed meshes of Godot store both as one rotation,
    and a skewed pair comes back with a wrong normal."""
    n = nrm / np.maximum(np.linalg.norm(nrm, axis=1), 1e-9)[:, None]
    q = tan[:, :3] - n * (tan[:, :3] * n).sum(1)[:, None]
    size = np.linalg.norm(q, axis=1)[:, None]
    other = np.cross(np.where(np.abs(n[:, 1:2]) > 0.8, [[1.0, 0, 0]], [[0, 1.0, 0]]), n)
    other /= np.maximum(np.linalg.norm(other, axis=1), 1e-9)[:, None]
    return np.concatenate([np.where(size > 0.05, q / np.maximum(size, 1e-9), other), np.where(tan[:, 3:] < 0, -1.0, 1.0)], 1)


def save_raw(folder, name, surfaces, meta=None, solid=None, solid_triangles=0, lod_over=30000, keep=0):
    """surfaces: {name: dict(pos, nrm, tan(3 or 4), uv, col, tri[, uv2])}, triangles counter-clockwise from outside.
    keep: triangles left by the simplification of the bake (0 = all)."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    blob, out = bytearray(), []
    for key, g in surfaces.items():
        tan = np.asarray(g["tan"], float)
        if tan.shape[1] == 3:
            tan = np.concatenate([tan, np.ones((len(tan), 1))], 1)
        tan = square(np.asarray(g["nrm"], float), tan)
        s = {"name": key, "pos": put(blob, 36, g["pos"]), "nrm": put(blob, 36, g["nrm"]), "tan": put(blob, 32, tan),
             "uv": put(blob, 35, g["uv"]), "col": put(blob, 37, g["col"]), "idx": put(blob, 30, np.asarray(g["tri"])[:, ::-1], np.int32)}
        if "uv2" in g:
            s["uv2"] = put(blob, 35, g["uv2"])
        out.append(s)
        print(f"  {name}:{key} {len(g['pos'])} sommets, {len(g['tri'])} triangles")
    doc = {"surfaces": out, "meta": meta or {}, "solid_triangles": solid_triangles, "lod_over": lod_over, "keep": keep}
    if solid is not None and len(solid):
        doc["solid"] = put(blob, 36, np.asarray(solid, float).reshape(-1, 3))
    (folder / f"{name}.bin").write_bytes(blob)
    (folder / f"{name}.json").write_text(json.dumps(doc, default=lambda o: o.tolist() if hasattr(o, "tolist") else float(o)), "utf-8")


def occlusion(pos, nrm, casters, rays=32, reach=8.0, seed=3):
    """Share of open sky and air around each vertex (0..1), with embree."""
    from embreex import rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    scene = rtcs.EmbreeScene()
    TriangleMesh(scene, np.asarray(casters, np.float32))
    rng = np.random.default_rng(seed)
    ref = np.where(np.abs(nrm[:, 1:2]) > 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]])
    t = unit(np.cross(ref, nrm))
    b = np.cross(nrm, t)
    acc, n = np.zeros(len(pos)), len(pos)
    o = (pos + nrm * 0.08).astype(np.float32)
    for r in range(rays):
        u = (r + rng.random(n)) / rays
        a = TAU * rng.random(n)
        s = np.sqrt(u)
        d = t * (s * np.cos(a))[:, None] + b * (s * np.sin(a))[:, None] + nrm * np.sqrt(1 - u)[:, None]
        dist = scene.run(o, d.astype(np.float32), query="DISTANCE")
        acc += np.clip(np.where(dist > 1e8, reach, dist) / reach, 0, 1) ** 0.6
    return acc / rays


# ================================================================ giant trees

class Chain:
    """A limb: points, radii, and what the bark shader must know of it."""

    def __init__(self, pts, rad, blend=0.8, kind="limb", flat=0.0, start=0.0, bare=0.0):
        self.p = np.asarray(pts, float)
        self.r = np.broadcast_to(np.asarray(rad, float), (len(self.p),)).copy()
        self.blend, self.kind, self.flat, self.bare = blend, kind, flat, bare
        self.run = start + np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(self.p, axis=0), axis=1))])
        d = unit(np.gradient(self.p, axis=0))
        # Frame carried along the limb without twisting: the bark never spins.
        ref = vec(1, 0, 0) if abs(d[0][0]) < 0.8 else vec(0, 0, 1)
        x = unit(ref - d[0] * (ref @ d[0]))
        fx = [x]
        for k in range(1, len(d)):
            x = unit(x - d[k] * (x @ d[k]))
            fx.append(x)
        self.d, self.x = d, np.array(fx)
        self.y = np.cross(self.d, self.x)


def spline(points, step=1.0):
    """Smooth curve through a few points, resampled every `step` metres. Extra columns (radius) follow."""
    from scipy.interpolate import PchipInterpolator, CubicSpline
    q = np.asarray(points, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q[:, :3], axis=0), axis=1))])
    n = max(3, int(s[-1] / step) + 1)
    t = np.linspace(0, s[-1], n)
    out = CubicSpline(s, q[:, :3], bc_type="natural")(t)
    return out if q.shape[1] == 3 else np.concatenate([out, PchipInterpolator(s, q[:, 3:])(t)], 1)


class Field:
    """Signed distance on a regular grid, negative inside the wood."""

    def __init__(self, low, high, h):
        self.low, self.h = np.asarray(low, float), h
        self.n = np.ceil((np.asarray(high, float) - self.low) / h).astype(int) + 1
        self.axes = [(self.low[k] + np.arange(self.n[k]) * h).astype(np.float32) for k in range(3)]
        self.f = np.full(self.n, 6.0, np.float32)

    def window(self, lo, hi):
        a = np.clip(np.floor((np.asarray(lo) - self.low) / self.h).astype(int), 0, self.n)
        b = np.clip(np.ceil((np.asarray(hi) - self.low) / self.h).astype(int) + 1, 0, self.n)
        s = tuple(slice(i, j) for i, j in zip(a, b))
        x = self.axes[0][s[0]][:, None, None]
        y = self.axes[1][s[1]][None, :, None]
        z = self.axes[2][s[2]][None, None, :]
        return s, x, y, z

    @staticmethod
    def smin(a, b, k):
        h = np.maximum(k - np.abs(a - b), 0) / k
        return np.minimum(a, b) - h * h * k * 0.25

    def join(self, s, d, k):
        self.f[s] = self.smin(self.f[s], d.astype(np.float32), k)

    def chain(self, c):
        for i in range(len(c.p) - 1):
            a, b, ra, rb = c.p[i], c.p[i + 1], c.r[i], c.r[i + 1]
            m = max(ra, rb) + c.blend + self.h * 2
            s, x, y, z = self.window(np.minimum(a, b) - m, np.maximum(a, b) + m)
            if self.f[s].size == 0:
                continue
            e = b - a
            px, py, pz = x - a[0], y - a[1], z - a[2]
            t = np.clip((px * e[0] + py * e[1] + pz * e[2]) / (e @ e), 0, 1)
            dx, dy, dz = px - t * e[0], py - t * e[1], pz - t * e[2]
            r = ra + (rb - ra) * t
            d = np.sqrt(dx * dx + dy * dy + dz * dz) - r
            if c.flat > 0:
                # Limb worn into a path: its top is cut at a share of the radius above the axis.
                d = np.maximum(d, (dy - r * c.flat) * 0.9)
            self.join(s, d, c.blend)

    def carve(self, lo, hi, fn, k=0.4):
        """Removes what is inside fn(x, y, z) < 0, with a rounded lip."""
        s, x, y, z = self.window(lo, hi)
        d = -fn(x, y, z)
        self.f[s] = -self.smin(-self.f[s], -d.astype(np.float32), k)

    def add(self, lo, hi, fn, k=0.6):
        s, x, y, z = self.window(lo, hi)
        self.join(s, fn(x, y, z), k)

    def at(self, p):
        from scipy.ndimage import map_coordinates
        p = np.asarray(p, float).reshape(-1, 3)
        return map_coordinates(self.f, ((p - self.low) / self.h).T, order=1, mode="nearest")

    def reach(self, origin, direction, far, near=0.0, step=0.1):
        """Distance from `origin` of the outermost wood met along `direction`, searched from `far` inwards."""
        t = np.arange(near, far, step)
        v = self.at(np.asarray(origin, float) + t[:, None] * unit(direction))
        k = np.nonzero(v < 0)[0]
        return float(t[k[-1]]) if len(k) else None

    def top(self, x, z, y_high, y_low=-5.0):
        """Height of the first wood met going down."""
        t = np.arange(y_high, y_low, -0.08)
        v = self.at(np.stack([np.full(len(t), x), t, np.full(len(t), z)], 1))
        k = np.nonzero(v < 0)[0]
        return float(t[k[0]]) if len(k) else None

    def surface(self):
        from skimage.measure import marching_cubes
        v, t, _, _ = marching_cubes(self.f, 0.0, spacing=(self.h,) * 3, allow_degenerate=False)
        v = v + self.low
        e = self.h * 0.75
        n = np.stack([self.at(v + np.eye(3)[k] * e) - self.at(v - np.eye(3)[k] * e) for k in range(3)], 1)
        n = unit(n)
        c = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
        if (c * n[t[:, 0]]).sum() < 0:
            t = t[:, ::-1]
        return v, n, t


def mitre(p, c, i, t):
    """Place along a limb read between the planes square to it at each of its points: unlike the nearest
    point of the axis it moves without a jump from one length to the next, so the bark never smears."""
    n = len(c.p) - 1
    good, best_i, best_t = np.full(len(p), 1e9), i.copy(), np.clip(t, 0, 1).copy()
    for k in range(-4, 5):
        j = np.clip(i + k, 0, n - 1)
        a = ((p - c.p[j]) * c.d[j]).sum(1)
        b = ((p - c.p[j + 1]) * c.d[j + 1]).sum(1)
        span = np.where(np.abs(a - b) < 1e-6, 1e-6, a - b)
        u = a / span
        inside = ((a >= 0) | (j == 0)) & ((b < 0) | (j == n - 1)) & (span > 0)
        u = np.clip(u, np.where(j == 0, -6, 0), np.where(j == n - 1, 7, 1))
        gap = np.linalg.norm(p - (c.p[j] + (c.p[j + 1] - c.p[j]) * np.clip(u, 0, 1)[:, None]), axis=1)
        ok = inside & (gap < good)
        good[ok], best_i[ok], best_t[ok] = gap[ok], j[ok], u[ok]
    return best_i, best_t


def nearest_limb(v, chains, block=60000):
    """For each point: limb, turn around it (0..1), metres along it, radius there, gap to the second best."""
    from scipy.spatial import cKDTree
    seg, own = [], []
    for ci, c in enumerate(chains):
        for i in range(len(c.p) - 1):
            seg.append((ci, i))
    mids = np.array([(chains[c].p[i] + chains[c].p[i + 1]) / 2 for c, i in seg])
    tree = cKDTree(mids)
    A = np.array([chains[c].p[i] for c, i in seg])
    B = np.array([chains[c].p[i + 1] for c, i in seg])
    RA = np.array([chains[c].r[i] for c, i in seg])
    RB = np.array([chains[c].r[i + 1] for c, i in seg])
    owner = np.array([c for c, _ in seg])
    k = min(24, len(seg))
    best, turn, along, rad, gap = (np.zeros(len(v)) for _ in range(5))
    for s in range(0, len(v), block):
        p = v[s:s + block]
        _, idx = tree.query(p, k=k)
        a, e = A[idx], (B - A)[idx]
        t = np.clip(((p[:, None] - a) * e).sum(-1) / (e * e).sum(-1), 0, 1)
        q = a + e * t[..., None]
        r = RA[idx] + (RB - RA)[idx] * t
        d = np.linalg.norm(p[:, None] - q, axis=-1) - r
        j = d.argmin(1)
        w = np.arange(len(p))
        o = owner[idx]
        other = np.where(o == o[w, j][:, None], 1e9, d).min(1)
        sb, tb = idx[w, j], t[w, j]
        best[s:s + block], rad[s:s + block], gap[s:s + block] = sb, r[w, j], other - d[w, j]
        along[s:s + block] = tb
    best = best.astype(int)
    lim = owner[best]
    out_turn, out_run, axis, side = np.zeros(len(v)), np.zeros(len(v)), np.zeros_like(v), np.zeros_like(v)
    ii = np.array([i for _, i in seg])[best]
    for ci, c in enumerate(chains):
        m = lim == ci
        if not m.any():
            continue
        i, t = mitre(v[m], c, ii[m], along[m])
        t = t[:, None]
        s = np.clip(t, 0, 1)
        d = unit(c.d[i] * (1 - s) + c.d[i + 1] * s)
        x = unit(c.x[i] * (1 - s) + c.x[i + 1] * s)
        y = np.cross(d, x)
        q = v[m] - (c.p[i] * (1 - t) + c.p[i + 1] * t)
        out_turn[m] = np.arctan2((q * y).sum(1), (q * x).sum(1)) / TAU
        out_run[m] = c.run[i] * (1 - t[:, 0]) + c.run[i + 1] * t[:, 0]
        axis[m] = d
        side[m] = np.cross(d, unit(q))
    return lim, out_turn, out_run, rad, gap, axis, side


def bark_mesh(field, chains, furrow=0.22, wave=1.0, dead=None, seed=5, ao_reach=9.0, ground=None, rays=28, keep=None, twist=0.0):
    """Surface of the wood with real furrows, mapped along the grain. COLOR: r = occlusion, g = junction of
    limbs (0..1), b = log2(radius) (-4..4), a = 1 on bark, 0 on the bare wood of the hollows."""
    v, n, t = field.surface()
    if keep is not None:
        ok = keep(v[t].mean(1))
        used, inv = np.unique(t[ok], return_inverse=True)
        v, n, t = v[used], n[used], inv.reshape(-1, 3)
    lim, turn, run, rad, gap, axis, side = nearest_limb(v, chains)
    inner = np.zeros(len(v)) if dead is None else np.clip(dead(v), 0, 1)
    inner = np.maximum(inner, np.array([c.bare for c in chains])[lim])
    # Furrows follow the grain: noise stretched along the limb, read on a cylinder so that it closes on itself.
    a = (turn + twist * run) * TAU
    k = np.maximum(rad, 0.3) / wave
    q = np.stack([np.cos(a) * k, np.sin(a) * k, run * 0.16 / wave + lim * 7.3], 1)
    ridge = 1 - 2 * np.abs(noise(q, seed))
    fine = 1 - 2 * np.abs(noise(q * [2.3, 2.3, 1.9] + 3.1, seed + 1))
    broad = noise(q * [0.4, 0.4, 0.5] + 9.0, seed + 2)
    big = np.clip(rad / 1.6, 0.12, 1.0)
    push = furrow * big * (ridge * 0.75 + fine * 0.35 + broad * 0.7) * (1 - inner * 0.55)
    v = v + n * push[:, None]
    # Normals of the furrowed surface.
    c = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    nn = np.zeros_like(v)
    for i in range(3):
        np.add.at(nn, t[:, i], c)
    nn = unit(nn)
    casters = v[t]
    if ground is not None:
        casters = np.concatenate([casters, ground])
    ao = occlusion(v, nn, casters, rays, ao_reach)
    # Every triangle reads the coordinates of a single limb; those astride the seam get their own corners.
    first = lim[t]
    main = np.where(first[:, 1] == first[:, 2], first[:, 1], first[:, 0])
    tt = turn[t]
    wide = (tt.max(1) - tt.min(1)) > 0.5
    tt = np.where(wide[:, None] & (tt < 0), tt + 1, tt)
    rr, gg = run[t].copy(), gap[t]
    mixed = (first != main[:, None]).any(1)
    # Corners of another limb: take the coordinates of the corner that belongs to the main one.
    if mixed.any():
        m = np.nonzero(mixed)[0]
        for f in m:
            ok = first[f] == main[f]
            tt[f, ~ok], rr[f, ~ok] = tt[f, ok].mean(), rr[f, ok].mean()
    key = np.stack([t.ravel(), np.round(tt.ravel() * 4096), np.round(rr.ravel() * 256)], 1).astype(np.int64)
    _, at, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    src = t.ravel()[at]
    tangent = unit(side[src] - nn[src] * (side[src] * nn[src]).sum(1, keepdims=True))
    sign = np.sign((np.cross(nn[src], tangent) * axis[src]).sum(1))
    seam = np.clip(1 - gg.ravel()[at] / 0.9, 0, 1)
    g = {"pos": v[src], "nrm": nn[src], "tan": np.concatenate([tangent, np.where(sign == 0, 1, sign)[:, None]], 1),
         "uv": np.stack([tt.ravel()[at], rr.ravel()[at]], 1),
         "col": np.stack([ao[src], seam, np.clip(np.log2(np.maximum(rad[src], 0.07)) / 8 + 0.5, 0, 1), 1 - inner[src]], 1),
         "tri": inv.reshape(-1, 3)}
    return g


def twig_mesh(chains, sides=6):
    """Thin limbs as plain tubes, same vertex layout as bark_mesh."""
    out, base = {k: [] for k in ("pos", "nrm", "tan", "uv", "col", "tri")}, 0
    a = np.linspace(0, TAU, sides + 1)
    for c in chains:
        n = len(c.p)
        ring = np.cos(a)[None, :, None] * c.x[:, None] + np.sin(a)[None, :, None] * c.y[:, None]
        p = c.p[:, None] + ring * c.r[:, None, None]
        side = -np.sin(a)[None, :, None] * c.x[:, None] + np.cos(a)[None, :, None] * c.y[:, None]
        sign = np.sign((np.cross(ring, side) * c.d[:, None]).sum(-1, keepdims=True))
        uv = np.stack(np.broadcast_arrays(a[None] / TAU, c.run[:, None]), -1)
        col = np.stack(np.broadcast_arrays(0.8, 0.0, (np.log2(np.maximum(c.r, 0.07)) / 8 + 0.5)[:, None], np.full((n, sides + 1), 1.0 - c.bare)), -1)
        i = (np.arange(n - 1)[:, None] * (sides + 1) + np.arange(sides)[None]).ravel()
        m = sides + 1
        tri = np.concatenate([np.stack([i, i + 1, i + m + 1], 1), np.stack([i, i + m + 1, i + m], 1)])
        f = p.reshape(-1, 3)
        if (np.cross(f[tri[0, 1]] - f[tri[0, 0]], f[tri[0, 2]] - f[tri[0, 0]]) @ ring.reshape(-1, 3)[tri[0, 0]]) < 0:
            tri = tri[:, ::-1]
        for k, w in (("pos", p), ("nrm", ring), ("tan", np.concatenate([side, np.broadcast_to(sign, side.shape[:2] + (1,))], -1)), ("uv", uv), ("col", col)):
            out[k].append(w.reshape(-1, w.shape[-1]))
        out["tri"].append(tri + base)
        base += n * (sides + 1)
    return {k: np.concatenate(v) for k, v in out.items()}


def merge(groups):
    groups = [g for g in groups if g is not None and len(g["tri"])]
    base, tri = 0, []
    for g in groups:
        tri.append(g["tri"] + base)
        base += len(g["pos"])
    return {**{k: np.concatenate([g[k] for g in groups]) for k in groups[0] if k != "tri"}, "tri": np.concatenate(tri)}


def cut(g, mask):
    """Keeps the triangles of a mesh whose mask is true."""
    used, inv = np.unique(g["tri"][mask], return_inverse=True)
    return {**{k: v[used] for k, v in g.items() if k != "tri"}, "tri": inv.reshape(-1, 3)}


# ================================================================ leaves

def spray(center, along, up, size, cell, grid=(4, 2), bow=0.25, nu=2, nv=2, core=None, depth=1.0, wind=0.5, rnd=0.5):
    """One card of leaves, bent, stalk at the foot of the cell. Normals come softly from the heart of the bough."""
    along, up = unit(along), unit(up)
    x = unit(np.cross(along, up))
    nz = np.cross(x, along)
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
    drop = -bow * (v ** 2) - bow * 0.5 * (np.abs(u) * 2) ** 2
    p = np.asarray(center, float) + size * (u[..., None] * x + (v[..., None] - 0.15) * along + drop[..., None] * nz)
    p = p.reshape(-1, 3)
    col, row = cell % grid[0], cell // grid[0]
    m = 0.012
    uv = np.stack([(col + m + (u + 0.5) * (1 - 2 * m)) / grid[0], (row + 1 - m - v * (1 - 2 * m)) / grid[1]], -1).reshape(-1, 2)
    heart = np.asarray(center, float) - up * size if core is None else np.asarray(core, float)
    n = unit(unit(p - heart) * 0.75 + UP * 0.45 + nz * 0.35)
    i = (np.arange(nu)[:, None] * (nv + 1) + np.arange(nv)[None]).ravel()
    tri = np.concatenate([np.stack([i, i + nv + 1, i + nv + 2], 1), np.stack([i, i + nv + 2, i + 1], 1)])
    c = np.stack([np.full(len(p), depth), np.full(len(p), wind), np.full(len(p), rnd), v.ravel()], 1)
    return {"pos": p, "nrm": n, "tan": np.broadcast_to(x, p.shape).copy(), "uv": uv, "col": c, "tri": tri}


def bough(seed, radius=5.0, flat=0.5, cards=70, size=(2.4, 3.2), grid=(4, 2), bow=0.25, nu=2, nv=2, twigs=7, hollow=0.35, cells=8):
    """A mass of leaves around its twigs: a flattened dome, denser on its rim, dark at heart."""
    rng = np.random.default_rng(seed)
    out, wood = [], []
    heart = vec(0, -radius * 0.35, 0)
    for k in range(cards):
        # Fibonacci directions, leaning to the upper half.
        y = 1 - (k + 0.5) / cards * 1.45
        a = k * 2.39996 + rng.uniform(-0.3, 0.3)
        s = np.sqrt(max(0, 1 - y * y))
        d = vec(np.cos(a) * s, y, np.sin(a) * s)
        r = radius * (hollow + (1 - hollow) * rng.random() ** 0.45)
        lump = 1 + 0.22 * noise(d[None] * 1.7, seed + 9)[0]
        p = d * vec(1, flat, 1) * r * lump
        out_dir = unit(vec(d[0], d[1] * 0.35 - 0.12 + rng.normal() * 0.18, d[2]) + rng.normal(size=3) * 0.28)
        up = unit(d * 0.55 + UP * 0.8 + rng.normal(size=3) * 0.32)
        up = unit(up - out_dir * (up @ out_dir))
        depth = np.clip(0.30 + 0.70 * (r / radius) ** 1.6 * (0.62 + 0.38 * np.clip(d[1] + 0.45, 0, 1)), 0, 1)
        out.append(spray(p, out_dir, up, rng.uniform(*size), rng.integers(cells), grid, bow * rng.uniform(0.5, 1.4), nu, nv, heart, depth, 0.35 + 0.65 * r / radius, rng.random()))
    for k in range(twigs):
        a = k * TAU / max(twigs, 1) + rng.uniform(-0.3, 0.3)
        e = vec(np.cos(a), rng.uniform(0.0, 0.5), np.sin(a)) * radius * rng.uniform(0.6, 0.85) * vec(1, flat * 1.3, 1)
        s = vec(0, -radius * 0.28, 0)
        mid = (s + e) / 2 + vec(0, radius * 0.05, 0) + rng.normal(size=3) * radius * 0.05
        q = spline(np.array([[*s, radius * 0.035], [*mid, radius * 0.02], [*e, radius * 0.006]]), radius / 4)
        wood.append(Chain(q[:, :3], q[:, 3]))
    leaves = merge(out)
    return leaves, (twig_mesh(wood, 4) if wood else None)
