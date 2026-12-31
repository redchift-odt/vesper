"""Kit of parts for the works of Les Friches (port, steelworks, high moors), on top of ruinlib.py.

Adds a second skin, "steel" (sites/works/steel.gdshader, layers of works_skins.py): girders, lattice
masts, pipes, tanks, stairs, catwalks, containers, curved plating. A target such as "steel@90" is
drawn only within 90 m. Models are saved raw, then packed by sites/works/bake.gd into one .res per
model, cut in cells that the renderer can cull.

Needs numpy, shapely, contourpy, mapbox_earcut and embreex.
"""
import json
import struct
import sys
import time
import zlib
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from ruinlib import UP, Collapse, Mesh, _polys, fbm, noise, rot, smooth, unit, vec, weld
from ruins_models import Building, Face, arch

# Layers of the steel skin.  16 and more reuse a scan, with riveted or welded seams drawn over it.
(PAINT, CORRODED, IRON, DOORS, CORRUG, ZINC, GRATE, DRYSTONE, ROCK, PALE, BLOCKS, SLATES, CAST, FLAGS) = range(14)
HULL, RIVETED, CLADDING, BONE, BRASS, WHITEROCK, COPPER, LIMEWASH, BRONZE, BRAMBLE, PWOOD = range(16, 27)

# Palette of the steel shader (0 = paint of the instance).
(OWN, CREAM, OXIDE, NAVY, TEAL, OCHRE, SAGE, GREY, BLACK, WHITE, ORANGE, BROWN, BRICKRED, SKY, OLIVE, SAND) = range(16)

X, Z = vec(1, 0, 0), vec(0, 0, 1)
TAU = 2 * np.pi


def planar(p, n):
    """UV and tangents of the points of a roof or a floor seen from above."""
    s = np.where(n[:, 1:2] < 0, -1.0, 1.0)
    t = X * s
    return np.stack([p[:, 0] * s[:, 0], -p[:, 2]], 1), unit(t - n * (t * n).sum(1, keepdims=True))


def bezier(a, b, c, n=8):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * np.asarray(a) + 2 * t * (1 - t) * np.asarray(b) + t ** 2 * np.asarray(c)


def bend(points, radius, n=5):
    """Polyline with its corners rounded, for pipes and rails."""
    pts = [np.asarray(p, float) for p in points]
    out = [pts[0]]
    for a, b, c in zip(pts[:-2], pts[1:-1], pts[2:]):
        r1 = min(radius, np.linalg.norm(b - a) * 0.48)
        r2 = min(radius, np.linalg.norm(c - b) * 0.48)
        out += list(bezier(b + unit(a - b) * r1, b, b + unit(c - b) * r2, n))
    return np.array(out + [pts[-1]])


ATLAS = Path(__file__).resolve().parents[2] / "VesperGodot" / "friches" / "atlas"
WATER = -1.6


class Land:
    """Relief around a place: h(x, z) = height above the sea datum, x and z from the centre of the place."""
    grid = None

    def __init__(self, key):
        if Land.grid is None:
            Land.grid = np.frombuffer(zlib.decompress((ATLAS / "height.bin").read_bytes()), np.float32).reshape(2049, 2049)
        plan = json.loads((ATLAS / "plan.json").read_text("utf-8"))
        self.place = next(p for p in plan["places"] if p["key"] == key)
        self.at = np.array(self.place["at"], float)
        self.y = float(self(0, 0))

    def __call__(self, x, z):
        fx = np.clip(np.asarray(x, float) + self.at[0] + 1024, 0, 2047.99)
        fz = np.clip(np.asarray(z, float) + self.at[1] + 1024, 0, 2047.99)
        i, j = fx.astype(int), fz.astype(int)
        tx, tz = fx - i, fz - j
        H = Land.grid
        return (H[j, i] * (1 - tx) + H[j, i + 1] * tx) * (1 - tz) + (H[j + 1, i] * (1 - tx) + H[j + 1, i + 1] * tx) * tz

    def p(self, x, z, up=0.0):
        return vec(x, float(self(x, z)) + up, z)


class Frame:
    """Where a model stands, from the centre of its place (heights are absolute). Saved with the model."""

    def __init__(self, x=X, y=UP, pin=(0, 0, 0), at=(0, 0, 0)):
        """Local point `at` goes to `pin`."""
        self.x = unit(x)
        self.y = unit(np.asarray(y, float) - self.x * (np.asarray(y, float) @ self.x))
        self.z = np.cross(self.x, self.y)
        self.R = np.stack([self.x, self.y, self.z], 1)
        self.o = np.asarray(pin, float) - self.R @ np.asarray(at, float)

    def out(self, p):
        return np.asarray(p, float) @ self.R.T + self.o

    def into(self, p):
        return (np.asarray(p, float) - self.o) @ self.R

    def turn(self, v):
        """World direction -> local direction."""
        return np.asarray(v, float) @ self.R

    def data(self):
        return {"x": self.x, "y": self.y, "z": self.z, "o": self.o}


class Flat:
    """A wall for the helpers of Building: u along it, v up, d inwards from the outer skin."""

    def __init__(self, O, U, W=0.0, key="s"):
        self.O, self.U, self.W, self.key = np.asarray(O, float), unit(U), W, key
        self.N = np.cross(self.U, UP)

    def at(self, u, v, d=0.0):
        return self.O + self.U * u + UP * v - self.N * d


def sides(x0, z0, x1, z1, y=0.0):
    """The four outer faces of a box, as {"s": (Flat, width), ...}."""
    return {"s": (Flat(vec(x0, y, z1), X, x1 - x0, "s"), x1 - x0), "n": (Flat(vec(x1, y, z0), -X, x1 - x0, "n"), x1 - x0),
            "e": (Flat(vec(x1, y, z1), -Z, z1 - z0, "e"), z1 - z0), "w": (Flat(vec(x0, y, z0), Z, z1 - z0, "w"), z1 - z0)}


def ring(c, r, a, y=0.0):
    """Points at distance r of an axis; angles from +x (east) towards +z (south)."""
    a = np.asarray(a, float)
    return np.asarray(c, float) + np.stack(np.broadcast_arrays(np.cos(a) * r, 0 * a + y, np.sin(a) * r), -1)


def around(deg, r0):
    """Place on a shell() of radius r0 at the foot: deg = 0 east, 90 north, 180 west, 270 south."""
    return np.radians(deg % 360) * r0


def grid_lines(a, more, near=0.16):
    """Lines of a collision grid: the regular ones `a`, plus the edges of the openings."""
    more = np.unique(np.round(more, 3))
    more = more[(more > a[0] + near) & (more < a[-1] - near)]
    if len(more):
        more = more[np.append(True, np.diff(more) > 0.05)]
        mid = a[1:-1][np.abs(a[1:-1, None] - more[None]).min(1) > near]
        a = np.sort(np.concatenate([[a[0]], mid, more, [a[-1]]]))
    return a


def soft(u0, v0, u1, v1, r=0.12):
    """Window with rounded corners."""
    return rect(u0 + r, v0 + r, u1 - r, v1 - r).buffer(r, 3)


def run(models):
    """python works_x.py <raw folder> [name ...]"""
    out = Path(sys.argv[1])
    for n in sys.argv[2:] or list(models):
        t = time.time()
        models[n](out)
        print(f"  {n} : {time.time() - t:.1f} s", flush=True)


class Works(Mesh):
    def __init__(self, seed=1):
        super().__init__(seed)
        self.parts = defaultdict(list)
        self.meta = {"climb": [], "anchors": [], "curtains": [], "strands": [], "gardens": [], "bushes": [], "trees": [], "spots": {}, "foot": [], "gather": [],
                     "meadows": [], "glows": [], "clumps": [], "tufts": [], "blooms": []}

    @contextmanager
    def on(self, target):
        old, self.target = self.target, target
        yield self
        self.target = old

    def steel(self, reach=0):
        return self.on(f"steel@{reach}" if reach else "steel")

    @contextmanager
    def fine(self):
        old = self.target
        self.target = old.split("@")[0] + "@90"
        yield
        self.target = old

    # ------------------------------------------------------------ marks read by the game

    def anchor(self, *p):
        self.meta["anchors"].append(vec(*p) if len(p) == 3 else np.asarray(p[0], float))

    def climb(self, c, n, s, hw, hh, look="ivy", r=0.0):
        """Wall the hunter can climb; look: ivy (leaves are laid over it), rungs, rope or stone (already
        modelled); r: radius of a round tower, the leaves follow it."""
        self.meta["climb"].append({"c": np.asarray(c, float), "n": unit(n), "s": unit(s), "hw": hw, "hh": hh, "look": look, "r": r})

    def leaves(self, c, n, s, hw, hh, r=0.0):
        """Ivy that only decorates: nothing to climb to."""
        self.climb(c, n, s, hw, hh, "green", r)

    def spot(self, name, p):
        self.meta["spots"][name] = np.asarray(p, float)

    def garden(self, p, hx, hz, rich=0.8):
        self.meta["gardens"].append({"p": np.asarray(p, float), "hx": hx, "hz": hz, "r": rich})

    def meadow(self, p, hx, hz, rich=1.0):
        """Deep grass, weeds and saplings on a floor given back to the wind (denser than a garden)."""
        self.meta["meadows"].append({"p": np.asarray(p, float), "hx": hx, "hz": hz, "r": rich})

    def fringe(self, a, b, n, l, gap=0.9, bare=0.25):
        """Vines hanging here and there under an edge or a beam, from a to b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        k = max(1, int(np.linalg.norm(b - a) / gap))
        for i in range(k):
            if self.rng.random() > bare:
                t = (i + self.rng.uniform(0.1, 0.9)) / k
                self.meta["strands"].append({"p": a + (b - a) * t, "n": unit(n), "l": float(l * self.rng.uniform(0.35, 1.0))})

    def glow(self, p, energy=1.0, reach=9.0, color=(0.80, 0.90, 1.0)):
        """Daylight bounced inside a room; it fades with the night."""
        self.meta["glows"].append({"p": np.asarray(p, float), "e": float(energy), "l": float(reach), "c": vec(*color)})

    def curtain(self, p, n, w, l):
        self.meta["curtains"].append({"p": np.asarray(p, float), "n": unit(n), "w": w, "l": l})

    def tree(self, p, s):
        self.meta["trees"].append({"p": np.asarray(p, float), "s": s})

    def bush(self, p, s):
        self.meta["bushes"].append({"p": np.asarray(p, float), "s": s})

    def clump(self, p, n, s=1.0):
        """One handful of leaves set on a stem or a curved wall, facing n."""
        self.meta["clumps"].append({"p": np.asarray(p, float), "n": unit(n), "s": float(s)})

    def tuft(self, p, s=1.0):
        """One tuft of grass."""
        self.meta["tufts"].append({"p": np.asarray(p, float), "s": float(s)})

    def bloom(self, kind, p, s=1.0):
        """One plant of flora.gd, by the name of its species."""
        self.meta["blooms"].append({"k": kind, "p": np.asarray(p, float), "s": float(s)})

    def foot(self, x0, z0, w, d):
        self.meta["foot"].append([x0, z0, w, d])

    def pick(self, kind, *p):
        """Something to gather: herb, mushroom, copper, crystal or honey."""
        self.meta["gather"].append({"kind": kind, "p": vec(*p)})

    # ------------------------------------------------------------ surfaces

    def skin(self, P, layer, tint=0, uv=None, flip=False, back=None, wear=0.15, solid=False, keep=None, every=(1, 1), close=False, split=True):
        """Smooth surface through a grid of points P (n, m, 3).  `back` = (layer, tint) of the other side.
        keep: (n-1, m-1) mask of the cells that are still there; every: step of the collision grid."""
        P = np.asarray(P, float)
        n, m = P.shape[:2]
        du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
        if close:                       # the last column repeats the first
            dv[:, 0] = dv[:, -1] = (P[:, 1] - P[:, -2]) / 2
        nr = unit(np.cross(du, dv))
        dead = np.linalg.norm(np.cross(du, dv), axis=-1) < 1e-9
        if dead.any():
            for i, j in zip(*np.nonzero(dead)):
                nr[i, j] = nr[min(i + 1, n - 1) if i < n // 2 else i - 1, j]
        if flip:
            nr = -nr
        if uv is None:
            U = np.concatenate([np.zeros((1, m)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)]).mean(1)
            V = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)
            V = V - V[:, m // 2:m // 2 + 1]
            uv = np.stack([V, np.broadcast_to(U[:, None], (n, m))], -1)
        i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing="ij")
        ok = np.ones((n - 1, m - 1), bool) if keep is None else keep
        q = (i * m + j)[ok]
        tri = np.concatenate([np.stack([q, q + m, q + m + 1], 1), np.stack([q, q + m + 1, q + 1], 1)])
        if flip:
            tri = tri[:, ::-1]
        pos, nr = P.reshape(-1, 3), nr.reshape(-1, 3)
        w = np.broadcast_to(np.asarray(wear, float), (n, m)).ravel()
        tan = unit(dv.reshape(-1, 3) + 1e-9)
        side = 1 if flip else -1        # u runs so that (u, up, normal) is right-handed: reliefs lit the right way
        tops = np.zeros(len(tri), bool)
        if close and split:             # near the pole of a dome the scans are laid from above, not wound round it
            tops = np.abs(nr[tri][:, :, 1]).mean(1) > 0.62
        for part, lay in ((tri[~tops], False), (tri[tops], True)):
            if len(part):
                used, part = np.unique(part, return_inverse=True)
                part = part.reshape(-1, 3)
                p_, n_, w_ = pos[used], nr[used], w[used]
                for s_, look, t_ in ((1, (layer, tint), part), (-1, back, part[:, ::-1])):
                    if look is not None:
                        uv_, tan_ = (planar(p_, n_ * s_)) if lay else (uv.reshape(-1, 2)[used] * [side * s_, 1], tan[used] * side * s_)
                        self.add(p_, n_ * s_, uv_, look[0], t_, w_, look[1], tan=tan_)
        if solid:
            self.collide_grid(P, keep, every)

    def lathe(self, base, profile, layer, tint=0, sides=16, axis=UP, solid=False, squash=1.0):
        """Surface of revolution; its flat rings take the scans from above."""
        prof = np.asarray(profile, float)
        first = len(self.parts[self.target])
        super().lathe(base, profile, layer, tint, sides, axis, solid, squash)
        if unit(axis)[1] < 0.99 or prof[:, 0].max() < 0.7:
            return
        flat = np.abs(np.diff(prof[:, 1])) < np.abs(np.diff(prof[:, 0])) * 0.9
        if not flat.any():
            return
        q = self.parts[self.target].pop()
        assert len(self.parts[self.target]) == first
        ring_ = q["tri"].min(1) // (sides + 1)
        for lay in (False, True):
            t = q["tri"][flat[ring_] == lay]
            if not len(t):
                continue
            used, t = np.unique(t, return_inverse=True)
            d = {k: v[used] for k, v in q.items() if k != "tri"}
            d["tri"] = t.reshape(-1, 3)
            if lay:
                e = d["pos"][d["tri"]]
                fn = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0])
                up_ = np.full(len(used), 1.0)
                up_[d["tri"].ravel()] = np.repeat(np.sign(fn[:, 1] + 1e-12), 3)
                d["uv"], d["tan"] = planar(d["pos"], np.where(np.abs(d["nrm"][:, 1:2]) > 0.05, d["nrm"], UP * up_[:, None]))
                d["uv"] = d["uv"] * [1, -1]
            self.parts[self.target].append(d)

    def collide_grid(self, P, keep=None, every=(1, 1)):
        P = np.asarray(P, float)
        n, m = P.shape[:2]
        a, b = np.unique(np.append(np.arange(0, n, every[0]), n - 1)), np.unique(np.append(np.arange(0, m, every[1]), m - 1))
        Q = P[np.ix_(a, b)]
        i, j = np.meshgrid(np.arange(len(a) - 1), np.arange(len(b) - 1), indexing="ij")
        if keep is not None:
            ok = np.array([[keep[a[x]:a[x + 1], b[y]:b[y + 1]].mean() > 0.5 for y in range(len(b) - 1)] for x in range(len(a) - 1)])
        else:
            ok = np.ones(i.shape, bool)
        i, j = i[ok], j[ok]
        if len(i):
            self.collide(np.concatenate([np.stack([Q[i, j], Q[i + 1, j], Q[i + 1, j + 1]], 1), np.stack([Q[i, j], Q[i + 1, j + 1], Q[i, j + 1]], 1)]))

    def cut(self, poly, O, U, V, t, layer, tint=0, back=None, back_tint=None, **more):
        """Steel plate cut to a polygon, both faces and its edges, torn along `field` if given."""
        d = dict(brk=CORRODED, rim=layer, bevel=0.0, chips=0.0, rebar=0.0, rough=0.1, res=0.5)
        d.update(more)
        return self.plate(poly, O, U, V, t, layer, back=CORRODED if back is None else back, tint=tint, back_tint=tint if back_tint is None else back_tint, **d)

    def stone(self, poly, O, U, V, t, layer=None, tint=0, **more):
        """Thick masonry of the steel skin (BLOCKS, PALE, DRYSTONE, ROCK): worn edges, rough breaks."""
        layer = BLOCKS if layer is None else layer
        # A broken wall of cut stone shows its rubble core.
        d = dict(back=layer, rim=layer, brk=DRYSTONE if layer in (BLOCKS, PALE, LIMEWASH) else ROCK, bevel=0.03, chips=0.4, rebar=0.0, rough=0.12, res=0.4)
        d.update(more)
        return self.plate(poly, O, U, V, t, layer, tint=tint, **d)

    def shell(self, c, radius, y0, y1, t, layer, tint=0, field=None, holes=(), step=0.55, vs=(), solid=True, metal=True, sides=20, **more):
        """Round wall: radius = number or function of the height. holes: polygons in (u, height), u running
        from the east (+x) towards the north (-z), measured at the foot (see around())."""
        c = np.asarray(c, float)
        f = radius if callable(radius) else (lambda v: np.full(np.shape(v), float(radius)))
        r0 = float(f(np.array([y0]))[0])
        W = TAU * r0

        def warp(uv, depth):
            a, v = -uv[:, 0] / r0, uv[:, 1]
            r = f(v)
            e = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
            slope = (f(v + 0.05) - f(v - 0.05)) / 0.1
            n = unit(e - UP * slope[:, None])
            U = np.cross(UP, e)
            return c + e * r[:, None] + UP * v[:, None] - n * depth[:, None], U, np.cross(n, U), n
        n = max(12, int(W / step))
        put = self.cut if metal else self.stone if self.target.startswith("steel") else self.plate
        lap = more.get("bevel", 0.03 if put == self.stone else 0.0 if metal else 0.02)      # the two ends meet behind their bevels
        poly = rect(-lap, y0, W + lap, y1)
        for h in holes:
            poly = poly.difference(h)
        opts = dict(warp=warp, us=np.linspace(0, W, n + 1), vs=vs, field=field, solid=False)
        opts.update(more)
        seam = shapely.MultiLineString([[(-lap, y0 - 9), (-lap, y1 + 9)], [(W + lap, y0 - 9), (W + lap, y1 + 9)]])
        opts.setdefault("sealed", seam)
        got = put(poly, c, X, UP, t, layer, tint=tint, **opts)
        if solid:
            us, hs = np.linspace(0, W, sides + 1), np.linspace(y0, y1, max(2, int((y1 - y0) / 2.4) + 1))
            box = np.array([h.bounds for h in holes]).reshape(-1, 4)
            us, hs = grid_lines(us, box[:, [0, 2]].ravel()), grid_lines(hs, box[:, [1, 3]].ravel())
            U, V = np.meshgrid(us, hs)
            P = warp(np.stack([U.ravel(), V.ravel()], 1), np.zeros(U.size))[0].reshape(U.shape + (3,))
            mu, mv = np.meshgrid((us[1:] + us[:-1]) / 2, (hs[1:] + hs[:-1]) / 2)
            keep = np.ones(mu.shape, bool)
            if field is not None:
                keep &= field(warp(np.stack([mu.ravel(), mv.ravel()], 1), np.zeros(mu.size))[0], more.get("bias", 0.0), 0.4).reshape(mu.shape) > 0
            for h in holes:
                keep &= ~shapely.contains_xy(h.buffer(0.05), mu, mv)
            self.collide_grid(P, keep)
        return got

    def floor(self, poly_xz, y, t, layer, tint=0, zs=(), **more):
        """Horizontal plate with its top at height y; polygon in (x, z)."""
        return self.cut(shapely.transform(poly_xz, lambda c: c * [1, -1]), vec(0, y, 0), X, -Z, t, layer, tint, vs=[-z for z in zs], **more)

    def pane(self, face, poly, d=0.03):
        """Glass left in an opening (polygon in the plane of the wall)."""
        import mapbox_earcut as earcut
        c = np.array(poly.exterior.coords)[:-1]
        tri = earcut.triangulate_float64(c, np.array([len(c)], np.uint32)).reshape(-1, 3)
        e = c[tri]
        if ((e[:, 1, 0] - e[:, 0, 0]) * (e[:, 2, 1] - e[:, 0, 1]) - (e[:, 1, 1] - e[:, 0, 1]) * (e[:, 2, 0] - e[:, 0, 0])).sum() < 0:
            tri = tri[:, ::-1]
        self.add([face.at(u, v, d) for u, v in c], face.N, c, 0, tri, 0, 0, tan=face.U, surf="glass")

    def loop(self, face, poly, r=0.03, layer=PAINT, tint=0, d=0.0):
        """Beading around an opening."""
        with self.fine():
            self.rod([face.at(u, v, d) for u, v in poly.exterior.coords], r, layer, tint, 4)

    def cable(self, a, b, sag, r=0.03, layer=IRON, tint=0, n=12, sides=5):
        t = np.linspace(0, 1, n)[:, None]
        p = np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t - UP * sag * 4 * t * (1 - t)
        self.rod(p, r, layer, tint, sides)
        return p

    def wheel(self, c, axis, r, w, spokes=6, layer=CAST, tint=0, rim=0.1, hub=0.18, spoke=0.07, sides=28, solid=False):
        """Spoked wheel: hand wheel, wagon wheel, sheave."""
        c, axis = np.asarray(c, float), unit(axis)
        self.lathe(c - axis * w / 2, [(r - rim, 0), (r, 0), (r, w), (r - rim, w), (r - rim, 0)], layer, tint, sides, axis=axis)
        self.lathe(c - axis * w * 0.7, [(0.001, 0), (hub, 0), (hub, w * 1.4), (0.001, w * 1.4)], layer, tint, 10, axis=axis)
        u = unit(np.cross(axis, UP if abs(axis[1]) < 0.9 else X))
        v = np.cross(axis, u)
        for k in range(spokes):
            d = u * np.cos(TAU * k / spokes) + v * np.sin(TAU * k / spokes)
            self.bar(c + d * hub * 0.8, c + d * (r - rim * 0.6), spoke, w * 0.5, layer, tint, up=axis, caps=False)
        if solid:
            self.collide_box(c, u, v, np.cross(u, v), vec(r * 0.8, r * 0.8, w / 2))

    def gear(self, c, axis, r, w, teeth=36, layer=BRASS, tint=0, spokes=6, phase=0.0, deep=None):
        """Toothed wheel of a clock."""
        c, axis = np.asarray(c, float), unit(axis)
        deep = r * 0.09 if deep is None else deep
        self.wheel(c, axis, r, w, spokes, layer, tint, rim=r * 0.17, hub=r * 0.16, spoke=r * 0.1, sides=min(teeth, 40))
        u = unit(np.cross(axis, UP if abs(axis[1]) < 0.9 else X))
        v = np.cross(axis, u)
        size = TAU * r / teeth * 0.5
        for k in range(teeth):
            q = phase + TAU * k / teeth
            d = u * np.cos(q) + v * np.sin(q)
            self.bar(c + d * (r - 0.005), c + d * (r + deep), size, w * 0.96, layer, tint, up=axis)

    def sheet(self, a, b, up2, h, out, depth=0.036, layer=CORRUG, tint=0, pitch=0.278, inside=True, solid=False):
        """Trapezoidal sheet from a to b (along the waves), h tall along up2, showing its waves on the side of `out`."""
        a, b, up2, out = np.asarray(a, float), np.asarray(b, float), unit(up2), unit(out)
        l = np.linalg.norm(b - a)
        t = (b - a) / l
        n = int(l / pitch)
        us, ds = [0.0], [0.0]
        m0 = (l - n * pitch) / 2
        for k in range(n):
            u = m0 + k * pitch
            us += [u, u + pitch * 0.245, u + pitch * 0.5, u + pitch * 0.75]
            ds += [0.0, depth, depth, 0.0]
        us, ds = np.array(us + [l]), np.array(ds + [0.0])
        keep = np.append(True, np.diff(us) > 1e-6)
        us, ds = us[keep], ds[keep]
        base = a + t * us[:, None] - out * ds[:, None]
        p0, p1 = base[:-1], base[1:]                  # flat facets: each strip owns its vertices
        nn = unit(np.cross(p1 - p0, up2))
        nn *= np.where(nn @ out < 0, -1.0, 1.0)[:, None]
        q = np.stack([p0, p1, p1 + up2 * h, p0 + up2 * h], 1)
        zero = np.zeros(len(p0))
        uv = np.stack([np.stack([us[:-1], zero], 1), np.stack([us[1:], zero], 1), np.stack([us[1:], zero + h], 1), np.stack([us[:-1], zero + h], 1)], 1)
        m = np.arange(len(p0))[:, None] * 4
        tri = np.concatenate([m + [0, 1, 2], m + [0, 2, 3]])
        if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * nn).sum() < 0:
            tri = tri[:, ::-1]
        off = self.rng.uniform(0, 4, 2)
        hand = 1.0 if np.cross(t, up2) @ out > 0 else -1.0
        self.add(q.reshape(-1, 3), np.repeat(nn, 4, 0), uv.reshape(-1, 2) * [hand, 1] + off, layer, tri, 0.2, tint, tan=t * hand)
        if inside:
            self.add(q.reshape(-1, 3), -np.repeat(nn, 4, 0), uv.reshape(-1, 2) * [-hand, 1] + off, CORRODED, tri[:, ::-1], 0.3, tint, tan=-t * hand)
        if solid:
            z = np.cross(t, up2)
            self.collide_box((a + b) / 2 + up2 * h / 2 - out * depth / 2, t, up2, z, vec(l / 2, h / 2, max(depth, 0.08) / 2))

    def slab(self, a, b, w, t, layer, tint=0, up=UP, solid=True, wear=0.3):
        """Plank or plate from a to b: w wide, t thick, its top at the level of a and b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        x = unit(np.cross(up, unit(b - a)))
        y = np.cross(unit(b - a), x)
        self.bar(a - y * t / 2, b - y * t / 2, w, t, layer, tint, up=up, solid=solid, wear=wear)

    def panel(self, O, U, V, w, h, layer, tint=0, t=0.03, wear=0.2, solid=False, cells=1, tops=False):
        """Flat rectangular sheet, both faces and its edges (O is a corner)."""
        O, U, V = np.asarray(O, float), unit(U), unit(V)
        N = np.cross(U, V)
        c = O + U * w / 2 + V * h / 2 - N * t / 2
        off = self.rng.uniform(0, 3, 2)
        for s, d in ((1, 0.0), (-1, t)):
            p = [O - N * d, O + U * w - N * d, O + U * w + V * h - N * d, O + V * h - N * d]
            uv = np.array([[0, 0], [w, 0], [w, h], [0, h]]) * [s, 1] + off
            tri = [[0, 1, 2], [0, 2, 3]] if s > 0 else [[0, 2, 1], [0, 3, 2]]
            self.add(p, N * s, uv, layer, tri, wear, tint, tan=U * s)
        if tops:
            for p, q, n in ((O, O + U * w, -V), (O + U * w, O + U * w + V * h, U), (O + U * w + V * h, O + V * h, V), (O + V * h, O, -U)):
                l = np.linalg.norm(q - p)
                self.add([p, q, q - N * t, p - N * t], n, [[0, 0], [l, 0], [l, t], [0, t]], layer, [[0, 2, 1], [0, 3, 2]] if np.cross(q - p, -N) @ n < 0 else [[0, 1, 2], [0, 2, 3]], 0.6, tint, tan=unit(q - p))
        if solid:
            self.collide_box(c, U, V, N, vec(w / 2, h / 2, max(t, 0.08) / 2))

    # ------------------------------------------------------------ girders

    def girder(self, a, b, h=0.4, w=0.22, layer=IRON, tint=0, up=UP, solid=False, web=0.035):
        """Rolled I section from a to b, h along `up`."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        z = unit(b - a)
        up = np.asarray(up, float)
        if abs(z @ unit(up)) > 0.98:
            up = X if abs(z[0]) < 0.9 else Z
        x = unit(np.cross(up, z))
        y = np.cross(z, x)
        for s in (-1, 1):
            o = y * s * (h / 2 - web / 2)
            self.bar(a + o, b + o, w, web, layer, tint, up=y)
        self.bar(a, b, web * 0.8, h - web * 2, layer, tint, up=y, caps=False)
        if solid:
            self.collide_box((a + b) / 2, x, y, z, vec(w / 2, h / 2, np.linalg.norm(b - a) / 2))

    def lattice(self, a, b, w=1.2, h=1.2, bay=1.4, leg=0.12, brace=0.06, layer=IRON, tint=0, up=UP, taper=1.0, solid=True, faces=4, cross=False):
        """Braced box girder: four chords and zigzag bracing; tapers to `taper` at b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        z = (b - a) / L
        up = np.asarray(up, float)
        if abs(z @ unit(up)) > 0.98:
            up = X if abs(z[0]) < 0.9 else Z
        x = unit(np.cross(up, z))
        y = np.cross(z, x)
        n = max(1, round(L / bay))
        at = lambda k, i, j: a + z * L * k / n + (x * i * w / 2 + y * j * h / 2) * (1 + (taper - 1) * k / n)
        C = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for i, j in C:
            self.bar(at(0, i, j), at(n, i, j), leg, leg, layer, tint, up=y, caps=False)
        for f in range(faces):
            p, q = C[f], C[(f + 1) % 4]
            for k in range(n):
                u, v = (p, q) if (k + f) % 2 else (q, p)
                self.bar(at(k, *u), at(k + 1, *v), brace, brace, layer, tint, up=y, caps=False, wear=0.4)
                if cross:
                    self.bar(at(k, *v), at(k + 1, *u), brace, brace, layer, tint, up=y, caps=False, wear=0.4)
                self.bar(at(k, *p), at(k, *q), brace, brace, layer, tint, up=z, caps=False, wear=0.4)
            self.bar(at(n, *p), at(n, *q), leg, leg, layer, tint, up=z, caps=False)
        if solid:
            m = max(1, int(L / 12))
            for k in range(m):
                p, q = a + z * L * k / m, a + z * L * (k + 1) / m
                s = 1 + (taper - 1) * (k + 0.5) / m
                self.collide_box((p + q) / 2, x, y, z, vec(w / 2 * s, h / 2 * s, L / m / 2))

    def rivets(self, a, b, n, normal, r=0.035, layer=IRON, tint=0):
        """Row of domed heads, for the big joints seen from close by."""
        a, b, nn = np.asarray(a, float), np.asarray(b, float), unit(normal)
        t = unit(b - a)
        s = np.cross(nn, t)
        with self.fine():
            for k in range(n):
                c = a + (b - a) * (k + 0.5) / n
                ring = [c + (t * np.cos(q) + s * np.sin(q)) * r for q in np.arange(6) * TAU / 6]
                p = ring + [c + nn * r * 0.75]
                nr = [unit((q - c) / r + nn * 0.5) for q in ring] + [nn]
                tri = [[i, (i + 1) % 6, 6] for i in range(6)]
                self.add(p, nr, np.zeros((7, 2)), layer, tri, 0.4, tint, tan=t)

    # ------------------------------------------------------------ pipes and tanks

    def pipe(self, points, r, layer=IRON, tint=0, sides=12, radius=None, flanges=0.0, solid=False, open_end=False):
        """Pipe through the points, corners rounded, with a flange every `flanges` metres."""
        pts = bend(points, radius if radius is not None else r * 2.2) if len(points) > 2 and radius != 0 else np.asarray(points, float)
        d = unit(np.gradient(pts, axis=0))
        ref = UP if abs(d[0][1]) < 0.9 else X
        x = unit(np.cross(ref, d[0]))
        ring = np.arange(sides + 1) * TAU / sides
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        rows, nrm, tan = [], [], []
        for i in range(len(pts)):         # parallel transport keeps the section from twisting
            x = unit(x - d[i] * (x @ d[i]))
            y = np.cross(d[i], x)
            q = np.cos(ring)[:, None] * x + np.sin(ring)[:, None] * y
            nrm.append(q)
            tan.append(-np.sin(ring)[:, None] * x + np.cos(ring)[:, None] * y)
            rows.append(pts[i] + q * r)
        P, N, T = np.array(rows), np.array(nrm), np.array(tan).reshape(-1, 3)
        m = sides + 1
        uv = np.stack(np.broadcast_arrays(ring[None] * r, run[:, None]), -1)
        i, j = np.meshgrid(np.arange(len(pts) - 1), np.arange(sides), indexing="ij")
        q = (i * m + j).ravel()
        tri = np.concatenate([np.stack([q, q + 1, q + m + 1], 1), np.stack([q, q + m + 1, q + m], 1)])
        self.add(P.reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2), layer, tri, 0.15, tint, tan=T)
        if open_end:
            self.add(P.reshape(-1, 3), -N.reshape(-1, 3), uv.reshape(-1, 2) * [-1, 1], CORRODED, tri[:, ::-1], 0.3, tint, tan=-T)
        if flanges:
            total = run[-1]
            for s in np.arange(flanges / 2, total, flanges):
                k = min(np.searchsorted(run, s), len(run) - 1)
                k = max(k, 1)
                t = (s - run[k - 1]) / max(run[k] - run[k - 1], 1e-6)
                c = pts[k - 1] * (1 - t) + pts[k] * t
                self.lathe(c - d[k] * 0.05, [(r, 0), (r * 1.16 + 0.03, 0), (r * 1.16 + 0.03, 0.1), (r, 0.1)], layer, tint, sides, axis=d[k])
        if solid:
            s = [0]                       # collision: square section, straight runs only
            for k in range(1, len(pts) - 1):
                if (d[k] @ d[s[-1]]) < 0.97:
                    s.append(k)
            s.append(len(pts) - 1)
            for a, b in zip(s[:-1], s[1:]):
                p, q2 = pts[a], pts[b]
                l = np.linalg.norm(q2 - p)
                if l > 0.05:
                    zz = (q2 - p) / l
                    xx = unit(np.cross(UP if abs(zz[1]) < 0.9 else X, zz))
                    self.collide_box((p + q2) / 2, xx, np.cross(zz, xx), zz, vec(r * 0.86, r * 0.92, l / 2))

    def tube(self, a, b, r0, r1, layer=RIVETED, tint=0, sides=24, rows=8, keep=None, back=(CORRODED, 0), solid=True, every=(2, 2), wear=0.3):
        """Hollow round shell from a to b, lying or leaning.  keep(t, angle) -> bool: what is left of it
        (t 0..1 along the axis, angle from the top of a lying tube)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        ax = unit(b - a)
        x = unit(np.cross(ax, UP if abs(ax[1]) < 0.95 else X))
        top = np.cross(x, ax)
        q = np.linspace(0, TAU, sides + 1)
        t = np.linspace(0, 1, rows + 1)
        e = np.cos(q)[:, None] * top + np.sin(q)[:, None] * x
        P = a + (b - a) * t[:, None, None] + e[None] * (r0 + (r1 - r0) * t)[:, None, None]
        mask = None
        if keep is not None:
            qm, tm = np.meshgrid((q[1:] + q[:-1]) / 2, (t[1:] + t[:-1]) / 2)
            mask = np.asarray(keep(tm, np.where(qm > np.pi, qm - TAU, qm)), bool)
        out = np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]) @ e[0] < 0
        self.skin(P, layer, tint, flip=bool(out), back=back, keep=mask, solid=solid, every=every, wear=wear, close=True)

    def limb(self, pts, radii, layer=BONE, tint=0, sides=10, flat=1.0, solid=False, rough=0.0, wear=0.3):
        """Bone, root or branch: radius given at each point, section flattened by `flat` across its bend."""
        pts = np.asarray(pts, float)
        radii = np.broadcast_to(np.asarray(radii, float), len(pts))
        d = unit(np.gradient(pts, axis=0))
        mid = np.cross(d[0], d[-1])
        x = unit(mid) if np.linalg.norm(mid) > 0.05 else unit(np.cross(d[0], UP if abs(d[0][1]) < 0.9 else X))
        q = np.linspace(0, TAU, sides + 1)
        P = np.zeros((len(pts), sides + 1, 3))
        for i in range(len(pts)):
            x = unit(x - d[i] * (x @ d[i]))
            y = np.cross(d[i], x)
            P[i] = pts[i] + (np.cos(q)[:, None] * x * flat + np.sin(q)[:, None] * y) * radii[i]
        if rough:
            n = noise(P.reshape(-1, 3) * 1.9, 13).reshape(P.shape[:2])
            n[:, -1] = n[:, 0]
            P += (P - pts[:, None]) * (n * rough)[..., None]
        flip = bool(np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]) @ (P[0, 0] - pts[0]) < 0)
        self.skin(P, layer, tint, flip=flip, wear=wear, close=True)
        if solid:
            s = list(range(0, len(pts) - 1, 2)) + [len(pts) - 1]
            for i, j in zip(s[:-1], s[1:]):
                z = pts[j] - pts[i]
                l = np.linalg.norm(z)
                if l > 0.05:
                    z = z / l
                    a = unit(np.cross(UP if abs(z[1]) < 0.9 else X, z))
                    r = max(radii[i], radii[j]) * 0.85
                    self.collide_box((pts[i] + pts[j]) / 2, a, np.cross(z, a), z, vec(r, r, l / 2))

    def monolith(self, p, h, w, t, yaw=0.0, lean=(0.0, 0.0), layer=ROCK, tint=0, seed=0, rough=0.16, solid=True, sink=0.7):
        """Rough standing stone, h tall above p, w wide and t thick at its foot."""
        p = np.asarray(p, float)
        R = rot(UP, yaw) @ rot(Z, lean[0]) @ rot(X, lean[1])
        v = np.concatenate([np.linspace(0, 0.86, 9), [0.95, 0.995, 1.0]])
        shape = np.concatenate([1.0 - 0.32 * np.linspace(0, 0.86, 9) ** 1.6 + 0.08 * np.sin(np.linspace(0, 0.86, 9) * 5 + seed), [0.55, 0.22, 0.0]])
        q = np.linspace(0, TAU, 19)
        c, s = np.cos(q), np.sin(q)
        k = (np.abs(c) ** 3.2 + np.abs(s) ** 3.2) ** (-1 / 3.2)
        L = np.stack([np.outer(shape, c * k) * w / 2, np.broadcast_to((v * (h + sink))[:, None], (len(v), len(q))), np.outer(shape, s * k) * t / 2], -1)
        n = noise(L.reshape(-1, 3) * 1.3 / max(w, 0.8) + seed * 7.1, seed).reshape(L.shape[:2])
        n2 = noise(L.reshape(-1, 3) * 3.1 / max(w, 0.8) + seed * 3.7, seed + 5).reshape(L.shape[:2])
        n[:, -1], n2[:, -1] = n[:, 0], n2[:, 0]
        L[..., [0, 2]] *= (1 + n * rough * 1.6 + n2 * rough * 0.7)[..., None]
        L[-1] = L[-1].mean(0)
        P = p - UP * sink + L @ R.T
        self.skin(P, layer, tint, solid=solid, every=(3, 2), wear=0.3 + 0.3 * np.abs(n2), close=True)

    def tank(self, base, r, h, layer=RIVETED, tint=0, sides=28, dome=0.2, solid=True, hoops=0, inside=False):
        """Vertical cylinder with a low domed top."""
        base = np.asarray(base, float)
        self.lathe(base, [(r, 0), (r, h)], layer, tint, sides)
        if dome:
            t = np.linspace(0, np.pi / 2, 6)
            self.lathe(base + UP * h, [(r * np.cos(a), r * dome * np.sin(a)) for a in t], layer, tint, sides)
        for k in range(hoops):
            y = h * (k + 0.5) / hoops
            self.lathe(base + UP * y, [(r, -0.09), (r + 0.09, -0.07), (r + 0.09, 0.07), (r, 0.09)], layer, tint, sides)
        if solid:
            self.collide_ring(base, r, h, min(sides, 16), lid=r * dome * 0.7 if dome else None)

    def collide_ring(self, base, r, h, sides=16, lid=None, top=None):
        a = np.arange(sides + 1) * TAU / sides
        base = np.asarray(base, float)
        rt = r if top is None else top
        p = base + np.stack([np.cos(a) * r, 0 * a, np.sin(a) * r], 1)
        q = base + np.stack([np.cos(a) * rt, 0 * a + h, np.sin(a) * rt], 1)
        self.collide(np.concatenate([np.stack([p[:-1], p[1:], q[1:]], 1), np.stack([p[:-1], q[1:], q[:-1]], 1)]))
        if lid is not None:
            c = np.broadcast_to(base + UP * (h + lid), (sides, 3))
            self.collide(np.stack([q[:-1], q[1:], c], 1))

    # ------------------------------------------------------------ ways up

    def rail(self, pts, h=1.05, tint=0, solid=True, gap=1.6, layer=PAINT, broken=0.06, mid=2, closed=False):
        """Tubular guard rail along a polyline."""
        pts = [np.asarray(p, float) for p in pts]
        if closed:
            pts.append(pts[0])
        for a, b in zip(pts[:-1], pts[1:]):
            L = np.linalg.norm(b - a)
            if L < 0.05:
                continue
            d = (b - a) / L
            n = max(1, round(L / gap))
            gone = self.rng.random(n) < broken
            for k in range(n):
                p, q = a + d * L * k / n, a + d * L * (k + 1) / n
                with self.on("steel@170"):
                    if not gone[k]:
                        self.rod([p + UP * h, q + UP * h], 0.028, layer, tint, 5)
                with self.fine():
                    if gone[k]:
                        s = self.rng.uniform(-0.9, -0.2)
                        self.rod([p + UP * h, (p + q) / 2 + UP * (h + s * 0.5) + np.cross(d, UP) * s * 0.5, q + UP * (h + s)], 0.024, layer, tint, 4)
                    else:
                        for j in range(1, mid + 1):
                            self.rod([p + UP * h * j / (mid + 1), q + UP * h * j / (mid + 1)], 0.014, layer, tint, 4)
                    self.rod([p, p + UP * h], 0.024, layer, tint, 5)
            with self.fine():
                self.rod([b, b + UP * h], 0.024, layer, tint, 5)
            if solid:
                xx = unit(np.cross(UP, d))
                self.collide_box((a + b) / 2 + UP * h / 2, xx, np.cross(d, xx), d, vec(0.04, h / 2, L / 2))

    def walkway(self, pts, w=1.3, tint=0, rails=(True, True), layer=GRATE, beam=True, solid=True, holes=0.0, closed=False, ends=(False, False)):
        """Grated walkway along a polyline (level or gently sloping): side beams, guard rails on the left and
        on the right (mitred in the turns, so that they never bar the way), and across the ends if asked."""
        pts = [np.asarray(p, float) for p in pts]
        if closed:
            pts.append(pts[0])
        D = [unit(vec(b[0] - a[0], 0, b[2] - a[2])) for a, b in zip(pts[:-1], pts[1:])]
        S = [np.cross(UP, d) for d in D]
        n = len(D)

        def joint(i, e):
            """Corner i of the edge on side e (+1 left, -1 right)."""
            before, after = (i - 1) % n if closed else i - 1, i % n if closed else i
            if not closed and i == 0:
                return pts[0] + S[0] * e * w / 2
            if not closed and i == n:
                return pts[n] + S[-1] * e * w / 2
            m = S[before] + S[after]
            m = m / max(m @ m, 0.3) * 2
            return pts[i] + m * e * w / 2
        for i in range(n):
            a, b, d = pts[i], pts[i + 1], D[i]
            turn = lambda j: np.tan(np.arccos(np.clip(D[(j - 1) % n] @ D[j % n], -0.5, 1)) / 2) * w / 2
            e0 = turn(i) if (i > 0 or closed) else 0.0
            e1 = turn(i + 1) if (i < n - 1 or closed) else 0.0
            z = unit(b - a)
            lift = UP * 0.004 * (i % 2)            # overlapping ends never share a plane
            a2, b2 = a - z * e0 + lift, b + z * e1 + lift
            L = np.linalg.norm(b2 - a2)
            k2 = max(1, round(L / 1.6))
            for k in range(k2):
                if holes and self.rng.random() < holes and 0 < k < k2 - 1:
                    continue
                p, q = a2 + z * L * k / k2, a2 + z * (L * (k + 1) / k2 - 0.02)
                self.slab(p, q, w, 0.04, layer, tint, solid=solid, wear=self.rng.uniform(0.1, 0.5))
            if beam:
                for e in (-1, 1):
                    self.bar(joint(i, e) - UP * 0.14, joint(i + 1, e) - UP * 0.14, 0.06, 0.2, PAINT, tint, caps=False)
        for e, on in zip((1, -1), rails):
            if on:
                self.rail([joint(i, e) for i in range(n + 1)], tint=tint)
        for i, on in zip((0, n), ends):
            if on:
                self.rail([joint(i, 1), joint(i, -1)], tint=tint)

    def gallery(self, c, r, w, y=0.0, n=16, tint=0, gaps=(), layer=GRATE, brackets=0.9, rail=True, start=0.0, span=TAU, rough=0.05):
        """Round catwalk between the radii r and r + w.  gaps: [(angle, half width in metres)] where the guard
        rail stays open.  start, span: part of the circle (whole by default)."""
        c = np.asarray(c, float)
        c = vec(c[0], c[1] + y, c[2])
        a = start + np.linspace(0, span, n + 1)
        R = r + w
        for i in range(n):
            p, q = ring(c, r, a[i:i + 2]), ring(c, R, a[i:i + 2])
            self.floor(Polygon([(p[0][0], p[0][2]), (q[0][0], q[0][2]), (q[1][0], q[1][2]), (p[1][0], p[1][2])]), c[1], 0.04, layer, tint, back=layer, solid=False)
            self.collide([[p[0], q[0], q[1]], [p[0], q[1], p[1]]])
            self.bar(q[0] - UP * 0.12, q[1] - UP * 0.12, 0.05, 0.2, PAINT, tint, caps=False)
        if brackets:
            for t in a[:-1] if span >= TAU - 1e-3 else a:
                o, e = ring(c, 1.0, t) - c, ring(c, R - 0.06, t)
                self.bar(c + o * r - UP * brackets, e - UP * 0.1, 0.07, 0.09, IRON, 0, up=UP, caps=False)
                self.bar(c + o * r - UP * 0.08, e - UP * 0.08, 0.06, 0.1, IRON, 0, caps=False)
        if rail:
            whole = span >= TAU - 1e-3
            cuts = sorted(((g - start) % TAU, h / R) for g, h in gaps)
            if whole and not cuts:
                self.rail(list(ring(c, R - 0.05, a[:-1])), tint=tint, closed=True, broken=rough)
            else:
                if whole:
                    lows = [g + h for g, h in cuts]
                    highs = [g - h for g, h in cuts[1:]] + [cuts[0][0] - cuts[0][1] + TAU]
                else:
                    lows = [0.0] + [g + h for g, h in cuts]
                    highs = [g - h for g, h in cuts] + [span]
                step = span / n
                for lo, hi in zip(lows, highs):
                    if hi - lo > 0.02:
                        t = [lo] + [k * step for k in range(int(lo / step), int(hi / step) + 2) if lo + 0.02 < k * step < hi - 0.02] + [hi]
                        self.rail(list(ring(c, R - 0.05, start + np.array(t))), tint=tint, broken=rough)

    def pitch(self, a, b, c, d, layer, tint=0, back=(CORRODED, 0), n=(3, 4), solid=True, wear=0.3, **more):
        """Plane of a roof: a-b its eave from left to right seen from outside, d-c the ridge above it."""
        a, b, c, d = (np.asarray(p, float) for p in (a, b, c, d))
        s, t = np.linspace(0, 1, n[0])[:, None, None], np.linspace(0, 1, n[1])[None, :, None]
        P = (a * (1 - t) + b * t) * (1 - s) + (d * (1 - t) + c * t) * s
        U = unit(b - a)
        V = np.cross(unit(np.cross(U, (c + d) / 2 - a)), U)
        self.skin(P, layer, tint, uv=np.stack([(P - a) @ U, (P - a) @ V], -1), flip=True, back=back, solid=solid, wear=wear, **more)

    def hip(self, x0, z0, x1, z1, y, rise, layer, tint=0, back=(CORRODED, 0), fascia=(PAINT, 0), solid=True):
        """Four-sloped roof; its ridge runs along the longer side."""
        w, d = x1 - x0, z1 - z0
        k = min(w, d) / 2
        xm, zm = (x0 + x1) / 2, (z0 + z1) / 2
        r0, r1 = (vec(x0 + k, y + rise, zm), vec(x1 - k, y + rise, zm)) if w >= d else (vec(xm, y + rise, z0 + k), vec(xm, y + rise, z1 - k))
        A, B, C, D = vec(x0, y, z1), vec(x1, y, z1), vec(x1, y, z0), vec(x0, y, z0)
        if w >= d:
            planes = ((A, B, r1, r0), (C, D, r0, r1), (B, C, r1, r1), (D, A, r0, r0))
        else:
            planes = ((A, B, r1, r1), (C, D, r0, r0), (B, C, r0, r1), (D, A, r1, r0))
        for p in planes:
            self.pitch(*p, layer, tint, back, solid=solid)
        for p, q in ((A, B), (B, C), (C, D), (D, A)):
            self.bar(p - UP * 0.07, q - UP * 0.07, 0.05, 0.18, fascia[0], fascia[1])
        for p, q in ((A, r0 if w >= d else r1), (B, r1), (C, r1 if w >= d else r0), (D, r0), (r0, r1)):
            if np.linalg.norm(p - q) > 0.1:
                self.bar(p + UP * 0.02, q + UP * 0.02, 0.2, 0.04, ZINC, 0, caps=False)

    def flight(self, a, b, w=1.1, tint=0, rails=(True, True), layer=GRATE, solid=True):
        """Metal stair from a (foot) to b (head): stringers, open treads, hand rails, and a ramp underfoot."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        run = vec(d[0], 0, d[2])
        L, H = np.linalg.norm(run), d[1]
        f = run / L
        s = unit(np.cross(UP, f))
        n = max(2, round(H / 0.2))
        for e in (-1, 1):
            o = s * e * w / 2
            self.bar(a + o, b + o, 0.05, 0.26, PAINT, tint, up=UP)
        for k in range(n):
            c = a + run * (k + 0.5) / n + UP * H * (k + 1) / n
            self.bar(c - s * (w / 2 - 0.03) - UP * 0.02, c + s * (w / 2 - 0.03) - UP * 0.02, L / n * 1.02, 0.035, layer, tint, wear=0.4)
        for e, on in zip((1, -1), rails):
            if on:
                o = s * e * w / 2
                with self.on("steel@170"):
                    self.rod([a + o + UP * 1.0, b + o + UP * 1.0], 0.026, PAINT, tint, 5)
                m = max(1, round(L / 1.3))
                with self.fine():
                    self.rod([a + o + UP * 0.55, b + o + UP * 0.55], 0.014, PAINT, tint, 4)
                    for k in range(m + 1):
                        p = a + o + d * k / m
                        self.rod([p, p + UP * 1.0], 0.022, PAINT, tint, 4)
                if solid:
                    z = unit(d)
                    y = np.cross(z, s)
                    self.collide_box((a + b) / 2 + o + UP * 0.5, s, y * np.sign(y[1]), z, vec(0.04, 0.42, np.linalg.norm(d) / 2))
        if solid:
            z = unit(d)
            y = np.cross(z, s)
            y = y * np.sign(y[1])
            self.collide_box((a + b) / 2 + UP * (H / n * 0.5) - y * 0.05, s, y, z, vec(w / 2, 0.05, np.linalg.norm(d) / 2 + 0.05))

    def ladder(self, foot, top, out, w=0.5, tint=0, cage=True, climb=True):
        """Rung ladder standing `out` of a wall; can be climbed."""
        foot, top, out = np.asarray(foot, float), np.asarray(top, float), unit(out)
        d = unit(top - foot)
        s = unit(np.cross(d, out))
        L = np.linalg.norm(top - foot)
        with self.on("steel@170"):
            for e in (-1, 1):
                self.bar(foot + s * e * w / 2, top + s * e * w / 2 + d * 0.9, 0.05, 0.025, PAINT, tint, up=out)
        with self.fine():
            for k in range(int(L / 0.3) + 1):
                p = foot + d * (k * 0.3 + 0.15)
                self.rod([p - s * w / 2, p + s * w / 2], 0.013, PAINT, tint, 4)
        if cage and L > 5:
            a = np.linspace(-0.2, np.pi + 0.2, 8)
            with self.fine():
                for k in np.arange(2.4, L + 0.6, 0.9):
                    c = foot + d * k
                    self.rod([c + s * np.cos(q) * 0.36 + out * (np.sin(q) * 0.62 + 0.04) for q in a], 0.014, PAINT, tint, 4)
                for q in a[1:-1:2]:
                    o = s * np.cos(q) * 0.36 + out * (np.sin(q) * 0.62 + 0.04)
                    self.rod([foot + d * 2.4 + o, top + d * 0.6 + o], 0.011, PAINT, tint, 4)
        c = (foot + top) / 2
        self.collide_box(c, s, d, np.cross(s, d), vec(w / 2 + 0.04, L / 2, 0.03))
        if climb:
            self.climb(c + out * 0.03, out, s, w / 2 + 0.3, L / 2, "rungs")

    # ------------------------------------------------------------ containers

    def container(self, frame, tint, length=6.06, doors="closed", solid=True, floor=True, layer=CORRUG):
        """Freight container with real corrugations; frame = (origin of the floor centre, x along it, y up)."""
        o, x, y = np.asarray(frame[0], float), unit(frame[1]), unit(frame[2])
        z = np.cross(x, y)
        W, H, L = 2.44, 2.59, length
        P = lambda u, v, w: o + x * u + y * v + z * w
        hl, hw = L / 2, W / 2
        # Corner posts and rails.
        for i in (-1, 1):
            for k in (-1, 1):
                self.bar(P(i * (hl - 0.08), 0, k * (hw - 0.08)), P(i * (hl - 0.08), H, k * (hw - 0.08)), 0.16, 0.16, PAINT, tint, up=x, wear=0.5)
                for v in (0.06, H - 0.06):
                    self.box(P(i * (hl - 0.09), v, k * (hw - 0.09)), (0.19, 0.125, 0.19), PAINT, tint, x=x, y=y, wear=0.7)
            for v in (0.08, H - 0.05):
                self.bar(P(-hl + 0.1, v, i * (hw - 0.05)), P(hl - 0.1, v, i * (hw - 0.05)), 0.09, 0.14 if v < 1 else 0.09, PAINT, tint, up=y, wear=0.5)
                self.bar(P(i * (hl - 0.05), v, -hw + 0.1), P(i * (hl - 0.05), v, hw - 0.1), 0.09, 0.14 if v < 1 else 0.09, PAINT, tint, up=y, wear=0.5)

        hollow = doors != "closed"
        for k in (-1, 1):
            self.sheet(P(-hl + 0.12, 0.13, k * (hw - 0.01)), P(hl - 0.12, 0.13, k * (hw - 0.01)), y, H - 0.2, z * k, 0.036, layer, tint, inside=hollow)
        self.sheet(P(-hl + 0.03, 0.13, -hw + 0.12), P(-hl + 0.03, 0.13, hw - 0.12), y, H - 0.2, -x, 0.036, layer, tint, inside=hollow)
        self.sheet(P(-hl + 0.05, H - 0.02, -hw + 0.05), P(hl - 0.05, H - 0.02, -hw + 0.05), z, W - 0.1, y, 0.02, layer, tint, inside=hollow)
        floor = floor and hollow
        if floor:
            self.bar(P(-hl + 0.1, 0.12, 0), P(hl - 0.1, 0.12, 0), W - 0.14, 0.05, CORRODED, tint, up=y)
        # Doors: two leaves with their locking bars.
        if doors != "none":
            for k in (-1, 1):
                ang = {"closed": 0.0, "ajar": 0.5 * self.rng.random() + (0.9 if k > 0 else 0.05), "open": self.rng.uniform(1.7, 2.7)}[doors]
                hinge = P(hl - 0.03, 0.16, k * (hw - 0.1))
                along = -z * k * np.cos(ang) + x * np.sin(ang)
                n = np.cross(along, y) * k
                w = hw - 0.13
                self.panel(hinge if np.cross(along, y) @ n > 0 else hinge + along * w, along if np.cross(along, y) @ n > 0 else -along, y, w, H - 0.3, DOORS, tint, 0.05, tops=True)
                with self.fine():
                    for f in (0.3, 0.72):
                        p = hinge + along * w * f + n * 0.05
                        self.rod([p, p + y * (H - 0.3)], 0.02, IRON, 0, 5)
                        self.box(p + y * 1.05 + n * 0.02, (0.3, 0.05, 0.03), IRON, 0, x=along, y=y)
                        for v in (0.12, 0.8, 1.6, 2.15):
                            self.box(p + y * v, (0.1, 0.07, 0.05), PAINT, tint, x=along, y=y)
                if solid and ang > 0.4:
                    self.collide_box(hinge + along * w / 2 + y * (H - 0.3) / 2, along, y, n, vec(w / 2, (H - 0.3) / 2, 0.03))
        if solid:
            if doors == "closed":
                self.collide_box(P(0, H / 2, 0), x, y, z, vec(hl, H / 2, hw))
            else:
                for c, h in ((P(0, H - 0.05, 0), (hl, 0.05, hw)), (P(0, 0.08, 0), (hl, 0.06, hw)), (P(0, H / 2, hw - 0.04), (hl, H / 2, 0.04)),
                             (P(0, H / 2, -hw + 0.04), (hl, H / 2, 0.04)), (P(-hl + 0.04, H / 2, 0), (0.04, H / 2, hw))):
                    self.collide_box(c, x, y, z, vec(*h))

    # ------------------------------------------------------------ output

    def finish(self, folder, name, rays=40, ground=False, cell=48.0, reach=5.0, under=None):
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        self.meta.pop("scree", None)
        for k in [k for k in self.parts if "@" in k]:          # three distances are enough: fewer pieces to draw
            skin, far = k.split("@")
            near = f"{skin}@{90 if int(far) <= 100 else (160 if int(far) <= 200 else 320)}"
            if near != k:
                self.parts[near] += self.parts.pop(k)
        groups = {k: self.merged(k) for k in self.parts if self.parts[k]}
        main = [g["pos"][g["tri"]] for k, g in groups.items() if "@" not in k and k not in ("glass", "cloth", "fall")]
        caster = np.concatenate(main or [g["pos"][g["tri"]] for g in groups.values()])
        blob, cells, count = bytearray(), {}, defaultdict(int)

        def put(kind, arr, dtype=np.float32):
            start = len(blob)
            a = np.ascontiguousarray(arr, dtype)
            comp = {30: 1, 32: 1, 35: 2, 36: 3, 37: 4}[kind]
            blob.extend(struct.pack("<II", kind, a.size // comp) + a.tobytes())
            return [start, len(blob) - start]

        for key, g in groups.items():
            skin, _, far = key.partition("@")
            if skin in ("glass", "fall"):
                ao = np.ones(len(g["pos"]))
            else:
                ao = self.bake_ao(g, caster, rays // 2 if far else rays, reach=reach, ground=ground) * g["occ"]
                if skin == "cloth":
                    ao = np.maximum(ao, self.bake_ao({**g, "nrm": -g["nrm"]}, caster, rays, reach=reach, ground=ground))
            col = np.stack([(g["layer"] * 8 + 4) / 255, ao, g["wear"], (g["tint"] * 8 + 4) / 255], 1)
            if under:                           # relief of the place: what lies deep under it is never seen
                sunk = np.array([under(p[0], p[2]) - p[1] > 0.4 for p in g["pos"]])
                g["tri"] = g["tri"][~sunk[g["tri"]].all(1)]
            cen = g["pos"][g["tri"]].mean(1)
            where = np.floor(cen / cell + 0.5).astype(int) if cell else np.zeros_like(cen, int)
            where[:, 1] = 0                     # a column of the place is one draw
            for c in np.unique(where, axis=0):
                tri = g["tri"][(where == c).all(1)]
                used, inv = np.unique(tri, return_inverse=True)
                pos, nrm, tan, uv, cc, t = weld(g["pos"][used], g["nrm"][used], g["tan"][used], g["uv"][used], col[used], inv.reshape(-1, 3))
                if not len(t):
                    continue
                count[key] += len(t)
                tan4 = np.concatenate([tan, np.ones((len(tan), 1))], 1)
                cells.setdefault((tuple(c), far), []).append({
                    "name": skin, "pos": put(36, pos), "nrm": put(36, nrm), "tan": put(32, tan4), "uv": put(35, uv), "col": put(37, cc),
                    "idx": put(30, t[:, ::-1], np.int32)})
        doc = {"cells": [{"reach": float(far or 0), "surfaces": s} for (_, far), s in cells.items()], "meta": self.meta, "solids": []}
        if self.solid:
            s = np.round(np.concatenate(self.solid), 3)
            s = s[np.linalg.norm(np.cross(s[:, 1] - s[:, 0], s[:, 2] - s[:, 0]), axis=1) > 2e-3]
            total = len(s)
            cen = s.mean(1)
            stack, parts = [s], []
            while stack:                    # halve along the longest side until every shape is light
                q = stack.pop()
                if len(q) <= 900:
                    parts.append(q)
                    continue
                c = q.mean(1)
                ax = np.argmax(np.ptp(c, axis=0))
                o = np.argsort(c[:, ax])
                stack += [q[o[:len(o) // 2]], q[o[len(o) // 2:]]]
            doc["solids"] = [put(36, p) for p in parts]
            count["solid"] = total
        (folder / f"{name}.bin").write_bytes(blob)
        (folder / f"{name}.json").write_text(json.dumps(doc, default=lambda o: o.tolist() if hasattr(o, "tolist") else float(o)), "utf-8")
        print(f"{name}: {dict(count)}, {len(doc['cells'])} cellules")


class Hall(Building):
    """A Building of ruins_models.py (windows, mouldings, railings, stairs...) drawn with the Works kit."""

    def __init__(self, seed):
        super().__init__("works", seed)
        self.m = Works(seed)
        self.rng = self.m.rng
        meta = self.m.meta
        for k in self.meta:
            meta.setdefault(k, self.meta[k] if not self.meta[k] else type(self.meta[k])())
        self.meta = meta
