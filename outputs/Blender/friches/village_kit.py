"""Building kit of Le Refuge: hewn beams, cut stone, limewashed panels, tiled roofs, windows, stairs.

Used by village_houses.py, village_quays.py and village_people.py. Local axes of a house: x to the
right when you look at its front, y up from the quay, z towards the canal (the front stands at z = 0).

Surfaces of a model
    wall    everything outside (village.gdshader)
    wood    everything inside a visitable house (same shader, lit by the lamps of the room)
    cloth   both sides visible, moves with the wind (etoffe.gdshader)
    pane    window with a painted room behind it (vitre.gdshader)
    glass   real, see-through glass        stain   stained glass saved from the city
    leaf    leaves and petals (verdure.gdshader)
COLOR: r = layer, g = baked occlusion, b = random tone of the piece (cloth, leaf: how freely it moves),
a = tint. UV in metres. Meta "parts", "roofs", "lamps"... are read by sites/refuge.gd.
"""
import math
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon

from camp_models import Kit
from ruinlib import UP, _polys, rot, unit, vec

HERE = Path(__file__).resolve().parent
GAME = HERE.parent.parent / "VesperGodot" / "friches"
TAU = 2 * math.pi

# Layers of the texture array, in the order of LAYERS in sites/refuge/look.gd.
(LIME, RUBBLE, STONE, BRICK, OAK, PLANK, PAINT, PARQUET, COBBLE, FAN, METAL, SLATE, FELT, TWEED, KILIM, LINEN,
 SIGN, PAPER, LEATHER, MOSS) = range(20)

# Tints: name -> sRGB. The same table is written for the shaders by write_palette().
PALETTE = [
    ("RAW", "ffffff"), ("CREAM", "d9c7a3"), ("OCHRE", "cc9c58"), ("ROSE", "c68a72"), ("CELADON", "9db299"), ("ASHBLUE", "8ca4b0"),
    ("SAFFRON", "cf9c40"), ("CHALK", "d6d0c0"), ("CLAY", "ab6749"), ("PETROL", "2f6c75"), ("FIR", "41644d"), ("MADDER", "8f3c36"),
    ("ORANGE", "b66a31"), ("NIGHT", "2d4b62"), ("PLUM", "634b6c"), ("RUST", "8b4732"), ("AZURE", "3f7690"), ("HONEY", "a27431"),
    ("INDIGO", "35425f"), ("IRON", "2e2c2a"), ("BRASS", "c89c4e"), ("COPPER", "b86c42"), ("VERDIGRIS", "6b9f90"), ("FLAX", "cfc09c"),
    ("INK", "272b36"), ("UMBER", "5a4331"), ("SILVER", "8d877b"), ("LEAFY", "5e7440"), ("IVORY", "e4d8bb"), ("SOOT", "1c1a18"),
    ("GLOW", "ffc680"), ("OWN", "ffffff"),
]
for _i, (_n, _) in enumerate(PALETTE):
    globals()[_n] = _i
METALS = ("IRON", "BRASS", "COPPER", "VERDIGRIS", "SOOT")


def write_palette(path):
    """Shader include with the tints in linear light, so that Python and the shaders never disagree."""
    def lin(h):
        return ["%.4f" % (((int(h[k:k + 2], 16) / 255 + 0.055) / 1.055) ** 2.4) for k in (0, 2, 4)]
    rows = ",\n".join("\tvec3(%s)" % ", ".join(lin(h)) for _, h in PALETTE)
    names = "\n".join(f"const int {n} = {i};" for i, (n, _) in enumerate(PALETTE))
    Path(path).write_text("// Written by village_kit.py: tints of the village, linear.\nconst vec3 TINTS[%d] = {\n%s\n};\n%s\n" % (len(PALETTE), rows, names), "utf-8", newline="\n")


# ---------------------------------------------------------------- soft box topology

def _soft_box():
    """24 vertices (4 per face, pulled in from the arrises), faces + bevels + corners, outward."""
    corner = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    index = {tuple(c): n for n, c in enumerate(corner)}
    faces, tri = [], []
    for axis, (e1, e2) in ((0, (1, 2)), (1, (0, 2)), (2, (0, 1))):
        for side in (0, 1):
            ring = []
            for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                c = [0, 0, 0]
                c[axis], c[e1], c[e2] = side, a, b
                ring.append(index[tuple(c)])
            faces.append((axis, side, e1, e2, ring))
    vert = {}
    for f, (axis, side, e1, e2, ring) in enumerate(faces):
        for q, c in enumerate(ring):
            vert[(f, c)] = f * 4 + q
    center = np.array([0.5, 0.5, 0.5])

    def push(a, b, c, pts):
        n = np.cross(pts[b] - pts[a], pts[c] - pts[a])
        m = (pts[a] + pts[b] + pts[c]) / 3 - center
        tri.append((a, b, c) if n @ m > 0 else (a, c, b))
    # Vertices of a unit box with a bevel, only to orient the triangles.
    pts = np.zeros((24, 3))
    for f, (axis, side, e1, e2, ring) in enumerate(faces):
        for q, c in enumerate(ring):
            p = corner[c].astype(float)
            for e in (e1, e2):
                p[e] = 0.1 if p[e] == 0 else 0.9
            pts[f * 4 + q] = p
    for f in range(6):
        push(f * 4, f * 4 + 1, f * 4 + 2, pts)
        push(f * 4, f * 4 + 2, f * 4 + 3, pts)
    for f in range(6):
        for g in range(f + 1, 6):
            both = [c for c in faces[f][4] if c in faces[g][4]]
            if len(both) == 2:
                p, q = both
                push(vert[(f, p)], vert[(f, q)], vert[(g, q)], pts)
                push(vert[(f, p)], vert[(g, q)], vert[(g, p)], pts)
    for c in range(8):
        a, b, d = [vert[(f, c)] for f in range(6) if c in faces[f][4]]
        push(a, b, d, pts)
    return faces, np.array(tri)


FACES, SOFT = _soft_box()
PLAIN = SOFT[:12]


def names_of(tint):
    """Tints of a roof as text: bake.gd would turn a list of three numbers into a Vector3."""
    return ",".join(str(int(t)) for t in (tint if hasattr(tint, "__len__") else [tint]))


def arc(fn, n):
    return np.array([fn(i / (n - 1)) for i in range(n)], float)


def opening(cx, y0, w, h, arch=0.0, n=10):
    """Outline of a door or window: flat (arch = 0), segmental or round-headed (arch = 1)."""
    if arch <= 0:
        return Polygon([(cx - w / 2, y0), (cx + w / 2, y0), (cx + w / 2, y0 + h), (cx - w / 2, y0 + h)])
    c, r, a = arch_of(w, arch)
    s = y0 + h - (r - c)            # springing
    top = [(cx + r * math.sin(t), s - c + r * math.cos(t)) for t in np.linspace(a, -a, n)]
    return Polygon([(cx - w / 2, y0), (cx + w / 2, y0), *top])


def arch_of(w, arch):
    """Circle of an arch of span w rising arch * w / 2: (drop of the centre, radius, half angle)."""
    rise = max(1e-3, arch * w / 2)
    r = (w * w / 4 + rise * rise) / (2 * rise)
    return r - rise, r, math.asin(min(1.0, w / 2 / r))


def cut_of(q, y=0.0):
    """Shape cut in a wall by a hole {x, y, w, h, arch, round}; y = floor of its storey."""
    if q.get("round"):
        return shapely.Point(q["x"], y + q["y"] + q["h"] / 2).buffer(q["w"] / 2, 6)
    return opening(q["x"], y + q["y"], q["w"], q["h"], q.get("arch", 0))


def fallen(holes, u, s, margin=0.0):
    """Is this point of a slope (metres along the ridge, share of the way up) in one of its holes?"""
    gone = np.zeros(np.broadcast(u, s).shape, bool)
    for h in holes:
        a, b = (u - h[0]) / h[2], (s - h[1]) / h[3]
        k = 0.17 * np.sin(u * 4.7 + h[4]) + 0.13 * np.sin(s * 23.0 + u * 2.6 + h[4] * 2.3)
        gone |= np.hypot(a, b) + k < 1.0 + margin / h[2]
    return gone


class Town(Kit):
    LISTS = ("parts", "roofs", "lamps", "smoke", "anchors", "props", "climb", "ivy", "ladders", "marks")

    def __init__(self, seed):
        super().__init__(seed)
        self.parts |= {"pane": [], "stain": [], "leaf": []}
        self.target = "wall"
        self.distant = lambda c: c[1] > 7.2       # pieces nobody sees from near keep sharp arrises: 12 triangles instead of 44
        self.meta = {k: [] for k in self.LISTS}

    # ------------------------------------------------------------ frames

    @contextmanager
    def into(self, surf):
        old, self.target = self.target, surf
        yield
        self.target = old

    @contextmanager
    def at(self, origin, yaw=0.0, turn=None):
        """Everything built inside is moved to `origin`, turned by `yaw` around the vertical."""
        seen = {k: len(v) for k, v in self.parts.items()}
        rocks, metas = len(self.solid), {k: len(self.meta[k]) for k in self.LISTS}
        yield
        R = rot(UP, yaw) if turn is None else np.asarray(turn, float)
        o = np.asarray(origin, float)
        for k, v in self.parts.items():
            for p in v[seen[k]:]:
                p["pos"], p["nrm"], p["tan"] = p["pos"] @ R.T + o, p["nrm"] @ R.T, p["tan"] @ R.T
                if "sharp" in p:
                    p["sharp"] = p["sharp"] @ R.T + o
        for i in range(rocks, len(self.solid)):
            self.solid[i] = self.solid[i] @ R.T + o
        for k, n in metas.items():
            for e in self.meta[k][n:]:
                for f in ("p", "a", "b"):
                    if f in e:
                        e[f] = R @ np.asarray(e[f], float) + o
                for f in ("n", "x", "out"):
                    if f in e:
                        e[f] = R @ np.asarray(e[f], float)
                if "yaw" in e:
                    e["yaw"] = e["yaw"] + yaw

    def note(self, kind, /, **entry):
        self.meta[kind].append(entry)

    def part(self, name, p, yaw=0.0, tint=0, s=1.0, **more):
        """Shared model drawn by the game in one go for the whole village. tint replaces OWN."""
        self.note("parts", m=name, p=np.asarray(p, float), yaw=float(yaw), t=int(tint), s=float(s), **more)

    def prop(self, name, p, yaw=0.0, s=1.0, solid=0.0, on="", inside=False):
        """Scanned object. on = object it stands on: the game adds its height. solid = share of its box that blocks."""
        self.note("props", m=name, p=np.asarray(p, float), yaw=float(yaw), s=float(s), solid=float(solid), on=on, inside=bool(inside))

    def lamp(self, p, power=1.0, inside=False, hue=None):
        """A light: the glow on the walls and one of the few real lights that follow the player."""
        self.note("lamps", p=np.asarray(p, float), e=float(power), inside=bool(inside), **({"hue": hue} if hue else {}))

    # ------------------------------------------------------------ solids

    def hexa(self, corners, layer, tint=0, bevel=0.012, jitter=0.0, solid=False, uv0=None, wear=None, surf=None, plain=False):
        """Six-sided piece from its eight corners, ordered as [x][y][z]; the grain runs along z."""
        P = np.asarray(corners, float).reshape(8, 3)
        if jitter:
            P = P + self.rng.uniform(-jitter, jitter, (8, 3))
        rng = self.rng
        pos, nrm, tan, uv = np.empty((24, 3)), np.empty((24, 3)), np.empty((24, 3)), np.empty((24, 2))
        base = rng.random(2) * 4 if uv0 is None else np.asarray(uv0, float)
        mid = P.mean(0)
        for f, (axis, side, e1, e2, ring) in enumerate(FACES):
            c = P[ring]
            a, b, a2, b2 = c[1] - c[0], c[3] - c[0], c[2] - c[3], c[2] - c[1]
            la, lb, la2, lb2 = (max(1e-6, math.sqrt(v @ v)) for v in (a, b, a2, b2))
            n = np.cross(a / la + a2 / la2, b / lb + b2 / lb2)
            n = n / max(1e-9, math.sqrt(n @ n))
            if n @ (c.mean(0) - mid) < 0:
                n = -n
            k = min(bevel, 0.3 * min(la, lb, la2, lb2))
            pos[f * 4:f * 4 + 4] = [c[0] + a / la * k + b / lb * k, c[1] - a / la * k + b2 / lb2 * k,
                                    c[2] - a2 / la2 * k - b2 / lb2 * k, c[3] + a2 / la2 * k - b / lb * k]
            nrm[f * 4:f * 4 + 4] = n
            tan[f * 4:f * 4 + 4] = a / la
            d = pos[f * 4:f * 4 + 4] - c[0]
            along, across = d @ (b / lb), d @ (a / la)
            if layer == STONE:      # courses of the scan are laid flat: the length of a block follows u
                along, across = across, along
                tan[f * 4:f * 4 + 4] = b / lb
            uv[f * 4:f * 4 + 4] = np.stack([across + base[0] + f * 0.37 * (uv0 is None), along + base[1]], 1)
        tri = PLAIN if plain else SOFT
        t = tri
        if np.linalg.det(np.stack([P[4] - P[0], P[2] - P[0], P[1] - P[0]])) < 0:
            t = tri[:, ::-1]
        self.add(pos, nrm, uv, layer, t, rng.random() if wear is None else wear, tint, tan=tan, surf=surf)
        if not plain:
            self.parts[surf or self.target][-1]["sharp"] = np.concatenate([P[ring] for *_, ring in FACES])
        if solid:
            self.collide(P[np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])])

    def cube(self, c, size, layer, tint=0, x=(1, 0, 0), y=(0, 1, 0), bevel=0.012, jitter=0.0, grain=None, **kw):
        """Soft box from its centre. The grain follows the longest side unless told otherwise (0, 1, 2)."""
        x, y = unit(np.asarray(x, float)), unit(np.asarray(y, float))
        ax = [x, y, np.cross(x, y)]
        g = int(np.argmax(size)) if grain is None else grain
        o = [(1, 2, 0), (2, 0, 1), (0, 1, 2)][g]
        A = [ax[i] * size[i] / 2 for i in o]
        c = np.asarray(c, float)
        self.hexa([c + A[0] * i + A[1] * j + A[2] * k for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], layer, tint, bevel, jitter, **kw)

    def beam(self, a, b, w=0.18, h=0.18, tint=UMBER, layer=OAK, up=UP, bevel=0.014, bow=0.0, jitter=0.004, **kw):
        """Hewn beam from a to b: w across, h along `up`. bow > 0 lifts the middle (curved braces, ridges)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        z = unit(b - a)
        up = np.asarray(up, float)
        if abs(z @ unit(up)) > 0.98:
            up = vec(0, 0, 1) if abs(z[2]) < 0.9 else vec(1, 0, 0)
        x = unit(np.cross(up, z))
        y = np.cross(z, x)
        if not bow:
            X, Y = x * w / 2, y * h / 2
            self.hexa([p + X * i + Y * j for i in (-1, 1) for j in (-1, 1) for p in (a, b)], layer, tint, bevel, jitter, **kw)
            return
        n, u0, r = 6, self.rng.random(2) * 4, self.rng.random()
        for i in range(n):
            q = [a + (b - a) * t + y * bow * 4 * t * (1 - t) for t in (i / n, (i + 1) / n)]
            d = [unit((b - a) + y * bow * 4 * (1 - 2 * t)) for t in (i / n, (i + 1) / n)]
            v = [np.cross(e, x) for e in d]
            self.hexa([q[k] + x * w / 2 * i2 + v[k] * h / 2 * j for i2 in (-1, 1) for j in (-1, 1) for k in (0, 1)], layer, tint, bevel if n < 2 else 0.006, 0,
                      uv0=u0 + [0, np.linalg.norm(b - a) * i / n], wear=r, plain=True, **kw)

    def stone(self, c, size, tint=0, layer=STONE, x=(1, 0, 0), y=(0, 1, 0), jitter=0.008, bevel=0.022, **kw):
        """One dressed block; the scan is read inside a single stone, away from its joints."""
        r = self.rng
        self.cube(c, size, layer, tint, x, y, bevel, jitter, uv0=(r.uniform(0.10, 0.5), 1.16 + r.uniform(0, 0.12)), **kw)

    def tube(self, pts, r, tint=IRON, layer=METAL, sides=6, taper=1.0):
        self.rod(pts, r, layer, tint, sides, taper)

    def turned(self, base, profile, tint=UMBER, layer=OAK, sides=12, axis=UP, **kw):
        self.lathe(base, profile, layer, tint, sides, axis, **kw)

    def disc(self, c, r, n, layer, tint=0, sides=24, uv_scale=1.0, uv_at=None, surf=None):
        """Flat disc; uv_at = (u, v, half width, half height) maps it inside a cell of a painted sheet."""
        n = unit(np.asarray(n, float))
        x = unit(np.cross(UP, n)) if abs(n[1]) < 0.98 else vec(1, 0, 0)
        y = np.cross(n, x)
        q = np.arange(sides) * TAU / sides
        ring = np.stack([np.cos(q), np.sin(q)], 1)
        p = np.concatenate([[c], np.asarray(c, float) + (ring[:, :1] * x + ring[:, 1:] * y) * r])
        uv = np.concatenate([[[0, 0]], ring]) * (r * uv_scale)
        if uv_at:
            uv = np.array([uv_at[0], uv_at[1]]) + np.concatenate([[[0, 0]], ring]) * [uv_at[2], uv_at[-1]]
        self.add(p, n, uv, layer, [[0, 1 + k, 1 + (k + 1) % sides] for k in range(sides)], self.rng.random(), tint, tan=x, surf=surf)

    def card(self, c, w, h, n, cell, layer=SIGN, tint=0, up=UP, both=False, surf=None):
        """Flat picture: cell = (column, row, columns wide, rows high) on a 1024 sheet, in units of 128."""
        n = unit(np.asarray(n, float))
        x = unit(np.cross(up, n)) if abs(unit(np.asarray(up, float)) @ n) < 0.98 else vec(1, 0, 0)
        y = np.cross(n, x)
        c = np.asarray(c, float)
        u0, v0, du, dv = (q / 8 for q in cell)
        e = 0.004
        # Sheets are read in 0..1; add() flips v, so the picture rows count downwards from there.
        uv = np.array([[u0 + e, -(v0 + dv - e)], [u0 + du - e, -(v0 + dv - e)], [u0 + du - e, -(v0 + e)], [u0 + e, -(v0 + e)]])
        p = np.array([c - x * w / 2 - y * h / 2, c + x * w / 2 - y * h / 2, c + x * w / 2 + y * h / 2, c - x * w / 2 + y * h / 2])
        self.add(p, n, uv, layer, [[0, 1, 2], [0, 2, 3]], 0.0, tint, tan=x, surf=surf)
        if both:
            q = uv[[1, 0, 3, 2]]
            self.add(p - n * 0.004, -n, q, layer, [[0, 2, 1], [0, 3, 2]], 0.0, tint, tan=-x, surf=surf)

    # ------------------------------------------------------------ walls

    def wall(self, poly, O, U, V, t, front, back=None, reveal=None, grid=0.9, solid=True, inner="wood", rim=True):
        """Wall of thickness t cut by the holes of `poly`; front and back are (layer, tint). O, U, V: plane of the front."""
        O, U, V = (np.asarray(q, float) for q in (O, U, V))
        N = np.cross(U, V)

        def on(uv, depth):
            uv = np.asarray(uv, float).reshape(-1, 2)
            depth = np.broadcast_to(np.asarray(depth, float), (len(uv),))
            k = len(uv)
            return O + uv[:, :1] * U + uv[:, 1:] * V - depth[:, None] * N, np.broadcast_to(U, (k, 3)), np.broadcast_to(V, (k, 3)), np.broadcast_to(N, (k, 3))
        reveal = reveal or front
        for piece in _polys(poly):
            piece = shapely.geometry.polygon.orient(piece, 1.0)
            x0, y0, x1, y1 = piece.bounds
            us, vs = np.arange(x0 + grid, x1 - 0.2, grid), np.arange(y0 + grid, y1 - 0.2, grid)
            self._face(on, piece, 0.0, 1, front[0], None, front[1], us, vs, (0, 0), None, 1.0)
            if back:
                with self.into(inner):
                    self._face(on, piece, t, -1, back[0], None, back[1], us, vs, (0, 0), None, 1.0)
            for ring in ([piece.exterior] if rim else []) + list(piece.interiors):
                q = np.array(ring.coords)[:-1]
                j = np.roll(np.arange(len(q)), -1)
                e = q[j] - q
                l = np.maximum(np.linalg.norm(e, axis=1), 1e-9)
                nn = np.stack([e[:, 1], -e[:, 0]], 1) / l[:, None]
                run = np.concatenate([[0], np.cumsum(l)])
                for k in range(len(q)):
                    p = np.concatenate([on(q[[k, j[k]]], 0.0)[0], on(q[[j[k], k]], t)[0]])
                    n3 = U * nn[k, 0] + V * nn[k, 1]
                    tri = [[0, 1, 2], [0, 2, 3]]
                    if np.cross(p[1] - p[0], p[2] - p[0]) @ n3 < 0:
                        tri = [[0, 2, 1], [0, 3, 2]]
                    self.add(p, n3, [[run[k], 0], [run[k + 1], 0], [run[k + 1], t], [run[k], t]], reveal[0], tri, 0.0, reveal[1], tan=U * e[k, 0] / l[k] + V * e[k, 1] / l[k])
            if solid:
                self._solid(on, piece, t, us, vs, False)

    def slab(self, poly, y, t, top, under=None, grid=1.2, solid=True, surf=None, side=None):
        """Horizontal floor from a polygon in (x, -z): top at y, thickness t."""
        with self.into(surf or self.target):
            self.wall(poly, (0, y, 0), (1, 0, 0), (0, 0, -1), t, top, under, side, grid, solid, inner=surf or self.target)

    def rect_floor(self, x0, x1, z0, z1, y, t, top, under=None, holes=(), **kw):
        g = shapely.box(x0, -z1, x1, -z0)
        for h in holes:
            g = g.difference(shapely.box(h[0], -h[3], h[1], -h[2]))
        self.slab(g, y, t, top, under, **kw)

    def surround(self, O, U, cx, y0, w, h, arch=1.0, proud=0.05, band=0.26, depth=0.34, tint=0, sill=True, key=True):
        """Dressed stones around an opening: alternate jambs, voussoirs, keystone and sill."""
        O, U = np.asarray(O, float), np.asarray(U, float)
        N = np.cross(U, UP)
        c, r, a = arch_of(w, arch) if arch > 0 else (0, 0, 0)
        spring = y0 + h - (r - c)
        mid = lambda x, y, d=0.0: O + U * x + UP * y + N * (proud - depth / 2 + d)
        n = max(2, round((spring - y0) / 0.34))
        for i in range(n):
            b = (spring - y0) / n
            for s in (-1, 1):
                l = band * (1.5 if i % 2 else 1.0)
                self.stone(mid(cx + s * (w / 2 + l / 2), y0 + b * (i + 0.5)), (l, b - 0.012, depth), tint, x=U)
        if arch > 0:
            k = max(5, int(2 * a * r / 0.27) | 1)
            for i in range(k):
                t0, t1 = -a + 2 * a * i / k, -a + 2 * a * (i + 1) / k
                gap = 0.005 / r
                r1 = r + band * (1.28 if key and i == k // 2 else 1.0)
                out = 0.03 if key and i == k // 2 else 0.0
                P = [mid(cx + q * math.sin(t), spring - c + q * math.cos(t)) + N * (z * (depth / 2) + out * (z > 0)) for t in (t0 + gap, t1 - gap) for q in (r, r1) for z in (-1, 1)]
                self.hexa(P, STONE, tint, 0.018, 0.004, uv0=(self.rng.uniform(0.1, 0.6), 1.18))
        else:
            self.stone(mid(cx, y0 + h + 0.13), (w + band * 2.2, 0.26, depth), tint, x=U)
        if sill:
            self.stone(mid(cx, y0 - 0.06, 0.05), (w + band * 1.3, 0.13, depth + 0.1), tint, x=U)

    def quoins(self, x, z, sx, sz, y0, y1, tint=0, proud=0.035, w=0.46, h=0.33):
        """Corner stones, long and short sides by turns. sx, sz: signs of the outside at this corner."""
        n = max(1, round((y1 - y0) / h))
        b = (y1 - y0) / n
        for i in range(n):
            lx, lz = (w, w * 0.6) if i % 2 else (w * 0.6, w)
            self.stone((x - sx * (lx / 2 - proud), y0 + b * (i + 0.5), z - sz * (lz / 2 - proud)), (lx, b - 0.012, lz), tint)

    def course(self, a, b, h, depth, tint=0, step=0.75, out=None, solid=False, layer=STONE):
        """Row of coping stones or a plinth from a to b (centre line of the row)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        l = np.linalg.norm(b - a)
        n = max(1, round(l / step))
        cut = np.concatenate([[0], np.arange(1, n) / n + self.rng.uniform(-0.12, 0.12, n - 1) / n, [1]])
        x = unit(b - a)
        for s, e in zip(cut[:-1], cut[1:]):
            self.stone(a + (b - a) * (s + e) / 2, ((e - s) * l - 0.012, h, depth), tint, layer, x=x)
        if solid:
            y = UP
            self.collide_box((a + b) / 2, x, y, np.cross(x, y), vec(l / 2, h / 2, depth / 2))

    # ------------------------------------------------------------ timber frame

    @staticmethod
    def sides(w, d, z0=0.0):
        """Planes of the four sides of a box w x d whose front stands at z0: front, right, back, left -> (O, U, length)."""
        return [(vec(-w / 2, 0, z0), vec(1, 0, 0), w), (vec(w / 2, 0, z0), vec(0, 0, -1), d),
                (vec(w / 2, 0, z0 - d), vec(-1, 0, 0), w), (vec(-w / 2, 0, z0 - d), vec(0, 0, 1), d)]

    def timber(self, O, U, l, y0, y1, holes=(), infill=(LIME, CREAM), wood=UMBER, style="arc", back=None, t=0.20, gap=1.15, rail=None, corners=True, top=None, solid=True):
        """Panel of a timber-framed storey: limewash between posts, rails and braces.

        holes: dicts x, y (above y0), w, h, arch. style: arc, cross, slant, fan, plain (or a function of the bay number).
        top: outline of the panel above y1 for a gable, as a list of (x, y).
        """
        O, U = np.asarray(O, float), np.asarray(U, float)
        N = np.cross(U, UP)
        poly = Polygon([(0, y0), (l, y0), (l, y1), *(top or []), (0, y1)])
        cut = [cut_of(q, y0) for q in holes]
        holes = [q for q in holes if y0 + q["y"] < y1 - 0.2]        # those of the gable do not touch the posts
        self.wall(poly.difference(shapely.union_all(cut)) if cut else poly, O, U, UP, t, infill, back, (OAK, wood), solid=solid, rim=False)
        P = lambda x, y, d=0.015: O + U * x + UP * y + N * d
        beam = lambda x0, a, x1, b, w=0.17, h=0.10, **kw: self.beam(P(x0, a), P(x1, b), w, h, wood, up=N, **kw)
        beam(-0.02, y0 + 0.11, l + 0.02, y0 + 0.11, 0.24, 0.16)
        beam(-0.02, y1 - 0.10, l + 0.02, y1 - 0.10, 0.22, 0.15)
        posts = [0.09, l - 0.09] if corners else []
        for q in holes:
            posts += [q["x"] - q["w"] / 2 - 0.085, q["x"] + q["w"] / 2 + 0.085]
        posts = sorted(posts)
        if not posts:
            return []
        merged = []
        for p in posts:
            if not merged or p - merged[-1] > 0.16:
                merged.append(p)
        full = []
        for a, b in zip(merged[:-1], merged[1:]):
            full.append(a)
            inside = any(a < q["x"] < b and b - a < q["w"] + 0.4 for q in holes)
            n = 1 if inside else max(1, round((b - a) / gap))
            full += [a + (b - a) * k / n for k in range(1, n)]
        full.append(merged[-1])
        for p in full:
            beam(p, y0 + 0.2, p, y1 - 0.18, 0.17 + self.rng.uniform(-0.015, 0.02))
        rail = y0 + 0.95 if rail is None else rail
        bay = 0
        for a, b in zip(full[:-1], full[1:]):
            hole = next((q for q in holes if a < q["x"] < b), None)
            lo, hi, x0, x1 = y0 + 0.22, y1 - 0.2, a + 0.08, b - 0.08
            if hole:
                s, e = y0 + hole["y"], y0 + hole["y"] + hole["h"]
                if s - lo > 0.15:
                    beam(x0, s - 0.07, x1, s - 0.07, 0.15, 0.13)
                    if s - lo > 0.5:
                        beam((x0 + x1) / 2, lo, (x0 + x1) / 2, s - 0.13, 0.13)
                if hi - e > 0.1:
                    beam(x0, e + 0.07, x1, e + 0.07, 0.15, 0.12)
                continue
            kind = style(bay) if callable(style) else style
            bay += 1
            left = (a + b) / 2 < l / 2
            if kind == "plain" or b - a < 0.5:
                beam(x0, rail, x1, rail, 0.14)
            elif kind == "cross":
                beam(x0, rail, x1, rail, 0.14)
                beam(x0, lo, x1, rail - 0.07, 0.13)
                beam(x0, rail - 0.07, x1, lo, 0.13, 0.085)
            elif kind == "slant":
                beam(x0 if left else x1, lo, x1 if left else x0, hi, 0.15)
            elif kind == "fan":
                beam(x0, rail, x1, rail, 0.14)
                for k in (0.18, 0.5, 0.82):
                    beam((x0 + x1) / 2 + (k - 0.5) * 0.3, lo, x0 + (x1 - x0) * k, rail - 0.07, 0.10)
            else:       # two curved braces rising to the post, like folded wings
                beam(x0, rail, x1, rail, 0.14)
                m = (x0 + x1) / 2
                for s, e in ((x0, m), (x1, m)):
                    pts = [(s + (e - s) * math.sin(q), rail + 0.07 + (hi - rail - 0.07) * (1 - math.cos(q))) for q in np.linspace(0.25, math.pi / 2, 5)]
                    for (xa, ya), (xb, yb) in zip(pts[:-1], pts[1:]):
                        beam(xa, ya, xb, yb, 0.12, 0.085, bevel=0.006)
        return full

    def joists(self, O, U, l, y, reach=0.5, step=0.52, wood=UMBER, size=0.16, corbel=True):
        """Ends of the floor beams under an overhang, each with its rounded nose, some with a carved bracket."""
        O, U = np.asarray(O, float), np.asarray(U, float)
        N = np.cross(U, UP)
        n = max(2, round((l - 0.2) / step))
        for i in range(n + 1):
            p = O + U * (0.1 + (l - 0.2) * i / n) + UP * y
            self.beam(p - N * (reach + 0.3), p + N * 0.09, size, size * 1.15, wood)
            if corbel and i % 3 == 0:
                for k in range(4):
                    s = k / 4 * math.pi / 2
                    e = (k + 1) / 4 * math.pi / 2
                    q = lambda t: p - N * (reach - reach * 0.92 * math.sin(t)) - UP * (size / 2 + reach * 0.9 * math.cos(t) + 0.02)
                    self.beam(q(s), q(e), size * 0.8, 0.13, wood, up=N, bevel=0.006)

    # ------------------------------------------------------------ roofs

    def slope(self, o, x, w, out, prof, tint, sag=0.0, holes=(), clip=None, base=True, board=(PLANK, UMBER), solid=True, thick=0.09, pattern="plain", rafters=True):
        """One tiled side of a roof.

        o: middle of the ridge line projected on the profile origin; x: unit vector along the ridge; w: length;
        out: horizontal direction of the slope; prof: [(distance out, height)] from the eave up to the ridge.
        clip: [(share of the slope, x0, x1)] limits of the rows. The game lays the tiles (sites/refuge/tiles.gd)
        from the same formula. tint: list of up to four tints for the pattern.
        """
        o, x, out = (np.asarray(q, float) for q in (o, x, out))
        prof = [(float(a), float(b)) for a, b in prof]
        P = np.array([out * a + UP * b for a, b in prof])
        run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        if clip is None:
            clip = [(0, -w / 2, w / 2), (1, -w / 2, w / 2)]
        self.note("roofs", p=o.copy(), x=x.copy(), out=out.copy(), w=float(w), prof=prof, sag=float(sag), t=names_of(tint),
                  holes=[[float(v) for v in h] for h in holes], clip=[[float(v) for v in c] for c in clip], pattern=pattern)
        if not base:
            return
        cs, c0, c1 = zip(*clip)
        rows, cols = [], 7
        for s in np.unique(np.concatenate([np.linspace(0, 1, 9), run / run[-1]])):
            c = np.array([np.interp(s * run[-1], run, P[:, k]) for k in range(3)])
            q = []
            for t in np.linspace(0, 1, cols):
                u = np.interp(s, cs, c0) * (1 - t) + np.interp(s, cs, c1) * t
                q.append(o + c + x * u - UP * sag * (1 - (2 * u / w) ** 2) * s)
            rows.append(q)
        A = np.array(rows)
        n = unit(np.cross(np.gradient(A, axis=1), np.gradient(A, axis=0)).reshape(-1, 3)).reshape(A.shape)
        if (n[..., 1].sum() < 0) or (abs(n[..., 1].sum()) < 1 and (n @ out).sum() < 0):
            n = -n
        self._grid(A - n * 0.03, n, SLATE, tint[0] if hasattr(tint, "__len__") else tint, run[-1])
        self._grid(A - n * (0.03 + thick), -n, board[0], board[1], run[-1])
        for line, d in ((0, -1), (-1, 1)):
            e = A[line]
            m = n[line]
            q = np.stack([e - m * 0.02, e - m * (0.04 + thick)])
            v = unit(A[0] - A[1]) if line == 0 else unit(A[-1] - A[-2])
            self._grid(q, np.broadcast_to(v, q.shape), OAK, board[1], 0.12)
        if solid:
            a = A[:, [0, cols // 2, cols - 1]] + n[:, [0, cols // 2, cols - 1]] * 0.02
            for i in range(len(a) - 1):
                for j in range(2):
                    self.collide([[a[i, j], a[i + 1, j], a[i + 1, j + 1]], [a[i, j], a[i + 1, j + 1], a[i, j + 1]]])
        if rafters:
            # Rafter tails under the eave.
            m = max(2, round(w / 0.62))
            for k in range(m + 1):
                t = k / m
                p, q = [np.array([np.interp(t * (cols - 1), range(cols), A[r, :, a]) for a in range(3)]) for r in (0, 3)]
                d = np.array([0, 0.03 + thick + 0.05, 0])
                self.beam(p - d + unit(q - p) * 0.05, q - d, 0.09, 0.11, board[1])

    def _grid(self, A, n, layer, tint, height):
        """Smooth surface through a grid of points [row][column]."""
        nr, nc = A.shape[:2]
        su = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A[nr // 2], axis=0), axis=1))])
        sv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A[:, nc // 2], axis=0), axis=1))])
        i = (np.arange(nr - 1)[:, None] * nc + np.arange(nc - 1)[None]).ravel()
        tri = np.concatenate([np.stack([i, i + 1, i + nc + 1], 1), np.stack([i, i + nc + 1, i + nc], 1)])
        p, m = A.reshape(-1, 3), np.asarray(n, float).reshape(-1, 3)
        if np.sum(np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]) * m[tri[:, 0]]) < 0:
            tri = tri[:, ::-1]
        uv = np.stack(np.meshgrid(su, sv), -1)
        self.add(p, m, uv, layer, tri, self.rng.random(), tint, tan=np.gradient(A, axis=1).reshape(-1, 3))

    @staticmethod
    def pitch(half, rise, over=0.7, flare=0.32, lift=0.16, n=5):
        """Profile of a slope from the eave to the ridge: straight, with a gentle kick at the foot (coyau).
        Heights are measured from the top of the wall; `half` is the distance from the wall to the ridge."""
        k = rise / half
        foot = half + over
        pts = []
        for i in range(n):
            t = i / (n - 1)
            a = foot + (half * (1 - flare) - foot) * t
            y = (half - a) * k
            pts.append((a, y + (lift + over * k * 0.55) * (1 - t) ** 2))
        return pts + [(half * 0.35, half * 0.65 * k), (0.0, rise)]

    def gable_roof(self, w, d, y, rise, z0=0.0, along="z", over=0.7, ends=0.55, tint=(CLAY,), pattern="plain", sag=0.08, wood=UMBER, holes=((), ()), finial=True, barge=True):
        """Two slopes meeting on a ridge. along = "z": the gable faces the canal; "x": the ridge follows the quay."""
        half, length = (w / 2, d) if along == "z" else (d / 2, w)
        prof = self.pitch(half, rise, over)
        mid = vec(0, y, z0 - d / 2)
        ax = vec(0, 0, 1) if along == "z" else vec(1, 0, 0)
        L = length + 2 * ends
        for s, h in zip((1, -1), holes):
            out = (vec(1, 0, 0) if along == "z" else vec(0, 0, 1)) * s
            self.slope(mid, ax, L, out, prof, tint, sag, h, pattern=pattern, board=(PLANK, wood))
        # Ridge tiles and what crowns them.
        n = int(L / 0.36)
        for i in range(n):
            t = (i + 0.5) / n * 2 - 1
            p = mid + UP * (rise + 0.045 - sag * (1 - t * t)) + ax * t * L / 2
            self.half_tile(p, ax, tint[0] if i % 5 else tint[-1])
        side = vec(1, 0, 0) if along == "z" else vec(0, 0, 1)
        if barge:
            for e in (-1, 1):
                for s in (-1, 1):
                    q = [mid + ax * e * (L / 2 - 0.02) + side * s * a + UP * (b - 0.13) for a, b in prof]
                    for a, b in zip(q[:-1], q[1:]):
                        self.beam(a, b + unit(b - a) * 0.03, 0.055, 0.26, wood, bevel=0.01, up=unit(np.cross(ax, b - a)) * s * 1.0)
        if finial:
            for e in ((1,) if along == "z" else (-1, 1)):
                self.spike(mid + ax * e * (L / 2 - 0.05) + UP * (rise + 0.1), 0.75)
        return prof

    def half_tile(self, p, ax, tint, r=0.13, l=0.42):
        """Half-round ridge tile straddling the ridge."""
        x = np.cross(UP, ax)
        q = np.linspace(-0.1, math.pi + 0.1, 7)
        k = self.rng.uniform(-0.012, 0.012)
        rings = []
        for t, rr in ((-0.5, r), (0.5, r * 0.88)):
            rings.append(np.asarray(p, float) + ax * l * t + (np.cos(q)[:, None] * x * 1.25 + np.sin(q)[:, None] * UP) * (rr + k) - UP * 0.03)
        A = np.array(rings)
        n = np.broadcast_to(unit(np.cos(q)[:, None] * x + np.sin(q)[:, None] * UP), A.shape)
        self._grid(A, n, SLATE if tint == 0 else LIME, tint, l)

    def spike(self, p, h=0.8, tint=COPPER, ball=0.10):
        """Turned copper finial."""
        s = h
        self.turned(p, [(0.09, -0.1), (0.10, 0.0), (0.05, 0.05 * s), (0.04, 0.22 * s), (ball * 0.6, 0.26 * s), (ball, 0.36 * s), (ball * 0.6, 0.46 * s), (0.028, 0.5 * s), (0.02, 0.75 * s), (0.003, s)], tint, METAL, 10)

    def cone(self, o, prof, tint, sides=0, pattern="plain", base=True, sag=0.0, solid=True, wood=UMBER, arc=(0.0, 1.0)):
        """Round (sides = 0) or many-sided spire: prof = [(radius, height)] from the eave to the top."""
        self.note("roofs", p=np.asarray(o, float), prof=[(float(a), float(b)) for a, b in prof], round=True, sides=int(sides), t=names_of(tint),
                  pattern=pattern, yaw=0.0, arc=[float(q) for q in arc])
        if not base:
            return
        t0 = tint[0] if hasattr(tint, "__len__") else tint
        n = sides or 36
        low = [(max(0.0, r - 0.03), h - 0.03) for r, h in prof]
        self.lathe(o, low, SLATE, t0, n)
        self.lathe(o, [(0.01, prof[0][1] - 0.10), (max(0.02, prof[0][0] - 0.05), prof[0][1] - 0.10), (prof[0][0] - 0.02, prof[0][1] - 0.02)], PLANK, wood, n)
        if solid:
            q = np.arange(n) * TAU / n
            ring = [np.asarray(o, float) + np.stack([np.cos(q) * r, np.full(n, h), np.sin(q) * r], 1) for r, h in prof]
            for a, b in zip(ring[:-1], ring[1:]):
                j = np.roll(np.arange(n), -1)
                self.collide(np.stack([a, a[j], b[j]], 1))
                self.collide(np.stack([a, b[j], b], 1))

    def dormer(self, p, w, h, depth, roof=0.7, infill=(LIME, CREAM), wood=UMBER, tint=(CLAY,), window="fen_c", frame=PETROL):
        """Small gabled window standing on a slope: p = middle of its sill, facing +z, box running back by depth."""
        with self.at(p):
            g = Polygon([(-w / 2, -0.35), (w / 2, -0.35), (w / 2, h), (0, h + roof), (-w / 2, h)])
            win = opening(0, 0.02, 0.72, 1.0)
            self.wall(g.difference(win), (0, 0, 0), (1, 0, 0), UP, 0.14, infill, reveal=(OAK, wood), solid=False)
            self.part(window, (0, 0.02, -0.10), 0.0, frame)
            for s in (-1, 1):
                self.wall(shapely.box(0, -0.35, depth, h), (s * (w / 2), 0, 0) if s > 0 else (-w / 2, 0, -depth), (0, 0, -1) if s > 0 else (0, 0, 1), UP, 0.1, infill, solid=False)
                self.beam((s * (w / 2 - 0.03), -0.35, 0.03), (s * (w / 2 - 0.03), h, 0.03), 0.12, 0.1, wood)
                self.beam((s * 0.42, -0.02, 0.03), (s * 0.42, 1.06, 0.03), 0.09, 0.1, wood)
            self.beam((-w / 2, -0.05, 0.05), (w / 2, -0.05, 0.05), 0.12, 0.12, wood)
            self.beam((-w / 2, h - 0.02, 0.04), (w / 2, h - 0.02, 0.04), 0.13, 0.11, wood)
            prof = [(w / 2 + 0.28, -0.16), (w / 2, 0.05), (0, roof + 0.05)]
            for s in (-1, 1):
                self.slope((0, h, -depth / 2 + 0.12), (0, 0, 1), depth + 0.45, (s, 0, 0), prof, tint, board=(PLANK, wood), rafters=False, solid=False, thick=0.05)
            for i in range(int((depth + 0.4) / 0.36)):
                self.half_tile(vec(0, h + roof + 0.07, 0.25 - i * 0.36), vec(0, 0, 1), tint[-1], 0.10)
            c = vec(0, h + roof / 2, 0)
            self.collide_box(vec(0, h / 2, -depth / 2), vec(1, 0, 0), UP, vec(0, 0, 1), vec(w / 2, h / 2 + 0.2, depth / 2))
            self.collide([[(-w / 2 - 0.2, h, 0.2), (0, h + roof, 0.2), (0, h + roof, -depth)], [(-w / 2 - 0.2, h, 0.2), (0, h + roof, -depth), (-w / 2 - 0.2, h, -depth)],
                          [(w / 2 + 0.2, h, 0.2), (0, h + roof, 0.2), (0, h + roof, -depth)], [(w / 2 + 0.2, h, 0.2), (0, h + roof, -depth), (w / 2 + 0.2, h, -depth)]])
            self.note("anchors", p=c + UP * roof / 2)

    def chimney(self, p, h, size=(0.9, 0.7), pots=2, smoke=True, tint=0, layer=BRICK):
        """Brick stack with a corbelled head, stone cap and clay pots."""
        x, y, z = p
        w, d = size
        g = shapely.box(-w / 2, 0, w / 2, h)
        with self.at((x, y, z)):
            for O, U, l in self.sides(w, d, d / 2):
                self.wall(shapely.box(0, 0, l, h), O, U, UP, 0.05, (layer, tint), solid=False)
            for k, (e, t) in enumerate(((0.05, 0.10), (0.10, 0.10), (0.04, 0.12))):
                self.cube((0, h - 0.24 + k * 0.11, 0), (w + 2 * e, t, d + 2 * e), layer if k < 2 else STONE, tint if k < 2 else 0, bevel=0.012, grain=0)
            for k in range(pots):
                q = (k - (pots - 1) / 2) * w / max(1, pots) * 0.95
                self.turned((q, h + 0.02, 0), [(0.15, 0), (0.13, 0.1), (0.115, 0.38), (0.14, 0.42), (0.14, 0.47), (0.10, 0.47), (0.09, 0.3)], CLAY, LIME, 10)
                if smoke and k == 0:
                    self.note("smoke", p=vec(q, h + 0.5, 0))
            self.collide_box(vec(0, h / 2, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(w / 2, h / 2, d / 2))
            self.note("anchors", p=vec(0, h + 0.1, 0))

    # ------------------------------------------------------------ stairs, galleries

    def stairs(self, a, b, w, tint=UMBER, layer=OAK, rail=None, side=(1, -1), solid=True, riser=0.185, closed=False, surf=None):
        """Straight flight from a (foot) to b (head), w wide. Walked on as a ramp."""
        with self.into(surf or self.target):
            a, b = np.asarray(a, float), np.asarray(b, float)
            flat = (b - a) * [1, 0, 1]
            run, up = np.linalg.norm(flat), b[1] - a[1]
            f = flat / run
            r = unit(np.cross(f, UP))
            n = max(2, round(up / riser))
            for i in range(n):
                c = a + f * run * (i + 0.5) / n + UP * up * (i + 1) / n
                self.cube(c - UP * 0.03, (w, 0.06 if not closed else 0.10, run / n + 0.05), layer, tint, x=r, bevel=0.012, jitter=0.002, grain=0)
                if closed:
                    self.cube(c - UP * (up / n / 2 + 0.06) - f * run / n * 0.42, (w, up / n, 0.05), layer, tint, x=r, grain=0)
            for s in (-1, 1):
                q = r * s * (w / 2 - 0.03)
                self.beam(a + q - UP * 0.10, b + q - UP * 0.10, 0.07, 0.30, tint, layer)
            if solid:
                p = [a + r * w / 2, a - r * w / 2, b - r * w / 2, b + r * w / 2]
                g = [q - UP * 0.25 for q in p]
                self.collide([[p[0], p[1], p[2]], [p[0], p[2], p[3]], [g[0], g[1], g[2]], [g[0], g[2], g[3]]])
                for i, j in ((0, 3), (1, 2)):
                    self.collide([[p[i], p[j], g[j]], [p[i], g[j], g[i]]])
            if rail:
                for s in side:
                    q = r * s * (w / 2 - 0.05)
                    self.railing(a + q + UP * 0.05, b + q + UP * 0.05, rail, tint)

    def railing(self, a, b, kind="bois", tint=UMBER, h=0.98, solid=True, posts=True):
        """Handrail from a to b (feet of the posts), sloped or flat. kind: bois (turned balusters), croix, fer (salvaged iron)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        l = np.linalg.norm(b - a)
        if l < 0.2:
            return
        d = (b - a) / l
        n = max(1, round(l / 1.5))
        iron = kind == "fer"
        metal, dark = (METAL, IRON) if iron else (OAK, tint)
        if iron:
            self.beam(a + UP * h, b + UP * h, 0.055, 0.035, BRASS if tint == BRASS else IRON, METAL, bevel=0.008, jitter=0)
            self.beam(a + UP * 0.1, b + UP * 0.1, 0.03, 0.03, IRON, METAL, bevel=0.004, jitter=0)
            self.beam(a + UP * (h - 0.16), b + UP * (h - 0.16), 0.02, 0.03, IRON, METAL, bevel=0.004, jitter=0)
        else:
            self.beam(a + UP * h, b + UP * h, 0.11, 0.07, tint, bevel=0.02)
            self.beam(a + UP * 0.12, b + UP * 0.12, 0.07, 0.07, tint)
        if posts:
            for i in range(n + 1):
                p = a + (b - a) * i / n
                if iron:
                    self.turned(p, [(0.045, 0), (0.05, 0.04), (0.022, 0.09), (0.022, h - 0.06), (0.045, h), (0.05, h + 0.05), (0.03, h + 0.10), (0.001, h + 0.12)], IRON, METAL, 8)
                else:
                    self.cube(p + UP * (h / 2 + 0.03), (0.12, h + 0.12, 0.12), OAK, tint, grain=1)
                    self.turned(p + UP * (h + 0.09), [(0.055, 0), (0.07, 0.03), (0.06, 0.09), (0.001, 0.12)], tint, OAK, 8)
        x = unit(np.cross(UP, d))
        for i in range(n):
            p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
            if kind == "croix":
                m = (p + q) / 2
                for s, e in ((p, q), (q, p)):
                    self.beam(s + UP * 0.16, e + UP * (h - 0.05), 0.055, 0.07, tint, bevel=0.006)
                self.cube(m + UP * h * 0.55, (0.13, 0.13, 0.09), OAK, tint, x=d)
            elif iron:
                # Two scrolls around a ring: the balconies of the dead city, brought here by cart.
                s = (q - p) / 2
                for e in (-1, 1):
                    t = np.linspace(0, 1, 15)
                    rr = 0.19 * (1 - 0.72 * t)
                    k = e * (math.pi * 0.5 + 3.3 * math.pi * t)
                    c = p + s + s * e * 0.52 + UP * 0.46
                    self.tube(c + (np.cos(k) * rr)[:, None] * d * e + (np.sin(k) * rr * 1.15)[:, None] * UP * 1.0, 0.011, IRON, sides=4)
                    self.tube([p + s + s * e * 0.96 + UP * 0.12, p + s + s * e * 0.96 + UP * (h - 0.16)], 0.010, IRON, sides=4)
                w = np.linspace(0, TAU, 13)
                self.tube(p + s + UP * 0.46 + np.cos(w)[:, None] * d * 0.12 + np.sin(w)[:, None] * UP * 0.17, 0.012, BRASS, sides=4)
            else:
                m = max(2, round(l / n / 0.21))
                for k in range(1, m):
                    c = p + (q - p) * k / m
                    s = h - 0.2
                    self.turned(c + UP * 0.15, [(0.022, 0), (0.024, 0.08 * s), (0.038, 0.2 * s), (0.044, 0.32 * s), (0.026, 0.5 * s), (0.020, 0.72 * s), (0.034, 0.80 * s), (0.022, 0.86 * s), (0.022, s)], tint, OAK, 6)
        if solid:
            # Leaning like the handrail, but with upright ends: a box square to the slope would bar the foot of the stair.
            self.collide_box((a + b) / 2 + UP * (h / 2 + 0.02), d, UP, x, vec(l / 2, (h + 0.05) / 2, 0.05))

    def balcony(self, x0, x1, y, z, reach=1.1, rail="bois", wood=UMBER, brackets=True, ends=(True, True), gate=None, yaw=None):
        """Boarded balcony carried by curved brackets, along x, sticking out of the wall at z."""
        n = max(3, round((x1 - x0) / 0.19))
        for i in range(n):
            a = x0 + (x1 - x0) * (i + 0.5) / n
            self.cube((a, y - 0.025, z + reach / 2), ((x1 - x0) / n - 0.012, 0.05, reach + self.rng.uniform(0, 0.03)), OAK, wood, bevel=0.008, jitter=0.003, grain=2)
        self.beam((x0, y - 0.13, z + reach - 0.1), (x1, y - 0.13, z + reach - 0.1), 0.13, 0.16, wood)
        self.beam((x0, y - 0.14, z + 0.06), (x1, y - 0.14, z + 0.06), 0.18, 0.18, wood)          # ledger: no daylight along the wall
        self.collide_box(vec((x0 + x1) / 2, y - 0.08, z + reach / 2), vec(1, 0, 0), UP, vec(0, 0, 1), vec((x1 - x0) / 2, 0.08, reach / 2))
        if brackets:
            m = max(1, round((x1 - x0) / 1.9))
            for i in range(m + 1):
                x = x0 + 0.12 + (x1 - x0 - 0.24) * i / m
                self.beam((x, y - 0.24, z - 0.02), (x, y - 0.24, z + reach - 0.04), 0.13, 0.13, wood)
                pts = [(z + 0.02 + (reach - 0.25) * math.sin(q), y - 0.3 - reach * 0.72 * math.cos(q)) for q in np.linspace(0, math.pi / 2 * 0.95, 6)]
                for (za, ya), (zb, yb) in zip(pts[:-1], pts[1:]):
                    self.beam((x, ya, za), (x, yb, zb), 0.10, 0.12, wood, bevel=0.006)
        zf = z + reach - 0.08
        if gate:
            self.railing((x0 + 0.05, y, zf), (gate[0], y, zf), rail, wood)
            self.railing((gate[1], y, zf), (x1 - 0.05, y, zf), rail, wood)
        else:
            self.railing((x0 + 0.05, y, zf), (x1 - 0.05, y, zf), rail, wood)
        for keep, x in zip(ends, (x0 + 0.05, x1 - 0.05)):
            if keep:
                self.railing((x, y, z + 0.05), (x, y, zf), rail, wood, posts=False)

    def ladder(self, p, h, yaw=0.0, w=0.5, tint=UMBER, climb=True):
        """Upright ladder, its foot at p, leaning on a wall behind it (its back is -z before the turn)."""
        with self.at(p, yaw):
            for s in (-1, 1):
                self.beam((s * w / 2, -0.1, 0), (s * w / 2, h + 0.9, 0), 0.07, 0.07, tint)
            for i in range(int(h / 0.28) + 2):
                self.turned((-w / 2, 0.15 + i * 0.28, 0), [(0.02, 0), (0.024, w / 2), (0.02, w)], tint, OAK, 6, axis=vec(1, 0, 0))
            if climb:
                self.note("climb", p=vec(0, h / 2, -0.05), n=vec(0, 0, 1), x=vec(1, 0, 0), w=w / 2 + 0.25, h=h / 2 + 0.3)
                self.collide_box(vec(0, h / 2, -0.03), vec(1, 0, 0), UP, vec(0, 0, 1), vec(w / 2, h / 2, 0.04))

    # ------------------------------------------------------------ doors, windows, signs

    def door(self, p, w, h, arch=0.0, tint=MADDER, yaw=0.0, ajar=0.0, glazed=False, iron=IRON, surf=None):
        """Plank door on strap hinges; p = middle of the threshold. ajar turns the leaf around its left jamb (inwards)."""
        with self.at(p, yaw), self.into(surf or self.target):
            with self.at((-w / 2, 0, 0), ajar):
                n = max(3, round(w / 0.17))
                c, r, a = arch_of(w, arch) if arch > 0 else (0, 0, 0)
                top = lambda x: h if arch <= 0 else h - (r - c) - c + math.sqrt(max(0.0, r * r - (x - w / 2) ** 2))
                for i in range(n):
                    x0, x1 = w * i / n + 0.004, w * (i + 1) / n - 0.004
                    y0 = h * 0.52 if glazed and 0 < i < n - 1 else 0.02
                    P = [(x, y, z) for x in (x0, x1) for z in (0.03, -0.03) for y in (0.02, top(x) - 0.01)]
                    if glazed and 0 < i < n - 1:
                        P = [(x, y, z) for x in (x0, x1) for z in (0.03, -0.03) for y in (0.02, y0)]
                    self.hexa(P, PAINT, tint, 0.008, 0.002)
                if glazed:
                    x0, x1 = w / n, w - w / n
                    self.quad([(x0, h * 0.52, 0), (x1, h * 0.52, 0), (x1, top(x1) - 0.12, 0), (x0, top(x0) - 0.12, 0)], "glass")
                    for x in np.linspace(x0, x1, 3)[1:-1]:
                        self.beam((x, h * 0.5, 0), (x, top(x) - 0.06, 0), 0.035, 0.05, tint, PAINT)
                    self.beam((x0, h * 0.76, 0), (x1, h * 0.76, 0), 0.05, 0.035, tint, PAINT)
                    self.beam((0, h * 0.52, 0), (w, h * 0.52, 0), 0.07, 0.08, tint, PAINT)
                for y in ((0.16, 0.84) if not glazed else (0.1, 0.42)):
                    self.cube((w * 0.42, h * y, 0.036), (w * 0.8, 0.06, 0.012), METAL, iron, bevel=0.004)
                    self.turned((w * 0.84, h * y, 0.036), [(0.05, 0), (0.05, 0.012), (0.001, 0.02)], iron, METAL, 8, axis=vec(0, 0, 1))
                for z in (0.04, -0.04):
                    self.turned((w * 0.88, h * 0.46, z), [(0.035, 0), (0.02, 0.02), (0.03, 0.05), (0.034, 0.07), (0.001, 0.085)], BRASS, METAL, 8, axis=vec(0, 0, 1 if z > 0 else -1))
                self.collide_box(vec(w / 2, h / 2, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(w / 2, h / 2, 0.03))

    def quad(self, P, surf, layer=0, tint=0, uv=None, flip=False):
        P = np.asarray(P, float)
        n = np.cross(P[1] - P[0], P[3] - P[0])
        if uv is None:
            x, y = unit(P[1] - P[0]), unit(np.cross(n, P[1] - P[0]))
            uv = np.stack([(P - P[0]) @ x, (P - P[0]) @ y], 1)
        self.add(P, n, uv, layer, [[0, 1, 2], [0, 2, 3]], self.rng.random(), tint, tan=P[1] - P[0], surf=surf)

    def sign(self, p, cell, yaw=0.0, size=0.95, arm=1.25, y=0.0):
        """Painted board swinging from a wrought bracket. p = where the arm leaves the wall; it sticks out along +z."""
        with self.at(p, yaw):
            t = np.linspace(0, 1, 12)
            self.beam((0, 0, -0.05), (0, 0, arm), 0.035, 0.045, IRON, METAL, bevel=0.006, jitter=0)
            self.tube(np.stack([0 * t, -0.62 * (1 - t) ** 1.5, 0.02 + (arm - 0.15) * t], 1), 0.014, IRON)
            k = np.linspace(0, 3.6 * math.pi, 22)
            self.tube(np.stack([0 * k, 0.17 + np.sin(k) * 0.15 * (1 - k / 14), 0.30 + np.cos(k) * 0.15 * (1 - k / 14)], 1), 0.010, IRON)
            self.turned((0, 0, arm), [(0.03, 0), (0.05, 0.04), (0.03, 0.09), (0.002, 0.16)], BRASS, METAL, 8, axis=vec(0, 0, 1))
        self.part("enseigne_%02d" % cell, np.asarray(p, float) + rot(UP, yaw) @ vec(0, -0.10, arm - size / 2 - 0.10), yaw, 0, size)

    def lantern(self, p, yaw=0.0, arm=0.55, power=1.0, kind="lanterne"):
        """Glass lantern on an iron arm sticking out along +z from a wall point p."""
        with self.at(p, yaw):
            self.beam((0, 0, -0.04), (0, 0, arm), 0.028, 0.035, IRON, METAL, bevel=0.005, jitter=0)
            t = np.linspace(0, 1, 9)
            self.tube(np.stack([0 * t, -0.34 * (1 - t) ** 1.6, 0.01 + arm * 0.8 * t], 1), 0.010, IRON, sides=5)
            self.cube((0, -0.16, 0.0), (0.09, 0.44, 0.025), METAL, IRON, bevel=0.006)
        q = np.asarray(p, float) + rot(UP, yaw) @ vec(0, -0.03, arm - 0.04)
        self.part(kind, q, yaw)
        self.lamp(q - UP * 0.32, power)

    # ------------------------------------------------------------ plants made of real leaves

    def leaves(self, c, n, tint, size=0.09, move=0.3, curl=0.35, slim=0.55):
        """Many small folded leaves: centres c (k, 3), normals n (k, 3)."""
        c, n = np.asarray(c, float).reshape(-1, 3), unit(np.asarray(n, float).reshape(-1, 3))
        k = len(c)
        if k == 0:
            return
        r = self.rng
        s = np.broadcast_to(np.asarray(size, float), (k,)) * r.uniform(0.7, 1.25, k)
        d = unit(np.cross(n, r.normal(size=(k, 3))) - UP * 0.35)
        x = unit(np.cross(d, n))
        up = np.cross(x, d)
        L, W = d * s[:, None], x * (s * slim)[:, None]
        lift = up * (s * curl)[:, None]
        # base, left, tip, right, middle: four triangles folded along the vein
        p = np.stack([c, c + L * 0.45 - W * 0.5 + lift * 0.35, c + L - lift * 0.25, c + L * 0.45 + W * 0.5 + lift * 0.35, c + L * 0.5], 1)
        nl, nr = unit(up - x * 0.45), unit(up + x * 0.45)
        nn = np.stack([up, nl, up, nr, up], 1)
        uv = np.tile([[0.5, 0], [0, 0.45], [0.5, 1], [1, 0.45], [0.5, 0.5]], (k, 1))
        tri = (np.arange(k)[:, None, None] * 5 + np.array([[0, 4, 1], [1, 4, 2], [2, 4, 3], [3, 4, 0]])[None]).reshape(-1, 3)
        tn = np.broadcast_to(np.asarray(tint), (k,))
        self.add(p.reshape(-1, 3), nn.reshape(-1, 3), uv, np.repeat(r.integers(0, 4, k), 5), tri, np.tile([0, 1, 1, 1, 0.5], k) * move, np.repeat(tn, 5), tan=np.repeat(x, 5, 0), surf="leaf")

    def flowers(self, c, n, tint, size=0.05, petals=5, move=0.3, heart=SAFFRON):
        """Open flowers: a cup of petals and a heart. Layer 8 marks petals for the shader, 9 the heart."""
        c, n = np.asarray(c, float).reshape(-1, 3), unit(np.asarray(n, float).reshape(-1, 3))
        for o, m in zip(c, n):
            x = unit(np.cross(m, vec(0.3, 0.9, 0.2)))
            y = np.cross(m, x)
            s = size * self.rng.uniform(0.75, 1.2)
            q0 = self.rng.uniform(0, TAU)
            p, nn, tri, uv = [o], [m], [], [[0.5, 0]]
            for k in range(petals):
                # Round petals, overlapping a little, their edge falling back.
                a = q0 + (k + self.rng.uniform(-0.08, 0.08)) * TAU / petals
                w = TAU / petals * 0.52
                g = self.rng.uniform(0.86, 1.08)
                f = lambda b, r, h: o + (math.cos(b) * x + math.sin(b) * y) * r * g * s + m * h * s
                j = len(p)
                tilt = 0.05 * (k % 2)
                p += [f(a - w, 0.58, 0.20 + tilt), f(a - w * 0.62, 0.94, 0.22 + tilt), f(a, 0.99, 0.27 + tilt), f(a + w * 0.62, 0.94, 0.22 + tilt), f(a + w, 0.58, 0.20 + tilt)]
                out = math.cos(a) * x + math.sin(a) * y
                side = math.cos(a) * y - math.sin(a) * x
                nn += [unit(m - out * 0.1 - side * 0.35), unit(m + out * 0.25 - side * 0.2), unit(m + out * 0.3), unit(m + out * 0.25 + side * 0.2), unit(m - out * 0.1 + side * 0.35)]
                uv += [[0, 0.55], [0.2, 0.95], [0.5, 1], [0.8, 0.95], [1, 0.55]]
                tri += [[0, j + i, j + i + 1] for i in range(4)]
            self.add(p, nn, uv, 8, tri, move, tint, tan=x, surf="leaf")
            self.add([o + (x * math.cos(t) + y * math.sin(t)) * 0.22 * s + m * 0.16 * s for t in (0, 2.1, 4.2)], m, [[0, 0], [1, 0], [0, 1]], 9, [[0, 1, 2]], move, heart, tan=x, surf="leaf")

    # ------------------------------------------------------------ output

    @staticmethod
    def unseen(g, blocks, rays=20):
        """Triangles nobody can ever see, buried in a wall or pressed against another piece, are left out.
        From four points of each, the rays must meet the inside of a solid, or something almost touching."""
        from embreex import rtcore_scene as rtcs
        from embreex.mesh_construction import TriangleMesh
        scene = rtcs.EmbreeScene()
        TriangleMesh(scene, blocks.astype(np.float32))
        way = np.cross(blocks[:, 1] - blocks[:, 0], blocks[:, 2] - blocks[:, 0])
        T = g["pos"][g["tri"]]
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        x = np.cross(n, np.where(np.abs(n[:, 1:2]) < 0.9, [[0.0, 1, 0]], [[1.0, 0, 0]]))
        x = x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-12)
        y = np.cross(n, x)
        hidden = np.arange(len(T))
        for w in ((1 / 3, 1 / 3, 1 / 3), (0.84, 0.08, 0.08), (0.08, 0.84, 0.08), (0.08, 0.08, 0.84)):
            leaks = np.zeros(len(hidden), int)                   # a ray or two may slip out by a crack or an open top
            for r in range(rays):
                if not len(hidden):
                    break
                u, a = (r + 0.5) / rays * 0.97, r * 2.399963
                d = (x[hidden] * math.cos(a) + y[hidden] * math.sin(a)) * math.sqrt(u) + n[hidden] * math.sqrt(1 - u)
                o = np.einsum("k,ikj->ij", np.array(w), T[hidden]) + n[hidden] * 0.004
                hit = scene.run(o.astype(np.float32), d.astype(np.float32), output=True)
                k, far = hit["primID"], hit["tfar"]
                inside = (k >= 0) & ((np.einsum("ij,ij->i", way[np.maximum(k, 0)], d) > 0) | (far < 0.02))
                leaks = leaks + ~inside
                hidden, leaks = hidden[leaks < 3], leaks[leaks < 3]
        keep = np.ones(len(T), bool)
        keep[hidden] = False
        tri = g["tri"][keep]
        used, index = np.unique(tri, return_inverse=True)
        return {**{k: (v[used] if k != "tri" else index.reshape(-1, 3)) for k, v in g.items()}}, len(hidden)

    def finish(self, folder, name, rays=48, ground=True):
        for pieces in self.parts.values():
            for p in pieces:
                sharp = p.pop("sharp", None)
                if sharp is not None and self.distant(sharp.mean(0)):
                    p["pos"], p["tri"] = sharp, p["tri"][:12]
        groups = {k: self.merged(k) for k in ("wall", "wood", "cloth", "pane", "glass", "stain", "leaf")}
        leaf = groups.pop("leaf")
        solid = [g["pos"][g["tri"]] for g in (groups[k] for k in ("wall", "wood", "cloth")) if g is not None]
        blocks = [g["pos"][g["tri"]] for g in (groups["wall"], groups["wood"]) if g is not None]
        for k in ("wall", "wood"):
            if groups[k] is not None and len(groups[k]["tri"]) > 60:
                total = len(groups[k]["tri"])
                groups[k], gone = self.unseen(groups[k], np.concatenate(blocks))
                print(f"  {name}:{k} {gone} faces cachées sur {total}")
        caster = np.concatenate(solid) if solid else np.array([[[0, -99, 0], [0.01, -99, 0], [0, -99, 0.01]]], float)
        self.meta = {k: v for k, v in self.meta.items() if len(v) or isinstance(v, (int, float, dict))}
        if leaf is not None:
            # A plant shades itself: its own depth, cheaper and softer than rays between thousands of leaves.
            lo, hi = leaf["pos"].min(0), leaf["pos"].max(0)
            leaf["occ"] = leaf["occ"] * np.clip(0.55 + 0.6 * (leaf["pos"][:, 1] - lo[1]) / max(0.05, hi[1] - lo[1]), 0, 1)
            groups["leaf"] = leaf
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        # The rooms are a model of their own: from across the village nobody sees them.
        rooms = groups.pop("wood")
        inside = folder / f"{name}_in.json"
        if rooms is not None and len(rooms["tri"]) > 2500:
            self._write(folder, name + "_in", {"wood": rooms}, caster, ground, rays, False)
        else:
            groups["wood"] = rooms
            for f in (inside, inside.with_suffix(".bin")):
                f.unlink(missing_ok=True)
        self._write(folder, name, groups, caster, ground, rays, True)


def main(models, argv):
    """Shared command line: models <raw folder> [name ...], one process per model."""
    import subprocess
    import sys
    import time
    out, names = Path(argv[2]), argv[3:] or list(models)
    if len(names) == 1:
        t = time.time()
        models[names[0]](out)
        print(f"{names[0]} : {time.time() - t:.1f} s")
        return
    # Half the cores: the machine stays usable for everyone else.
    import os
    room, running, bad = max(1, (os.cpu_count() or 4) // 2), [], []
    for n in names:
        while len([p for p in running if p[1].poll() is None]) >= room:
            time.sleep(0.05)
        running.append((n, subprocess.Popen([sys.executable, argv[0], "models", str(out), n])))
    for n, p in running:
        if p.wait():
            bad.append(n)
    if bad:
        sys.exit("ECHEC : " + ", ".join(bad))


if __name__ == "__main__":
    write_palette(GAME / "sites" / "refuge" / "palette.gdshaderinc")
