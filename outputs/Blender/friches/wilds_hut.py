"""Timber works shared by the outposts of Le Berceau and Les Serres: huts, pontoons, awnings, nets, boats."""
import numpy as np
import shapely
from shapely.geometry import Polygon

from camp_models import BARK, BOARDS, CANVAS, CREAM, OCHRE, RAW, TIMBER
from ruinlib import UP, noise, unit, vec


class Local:
    """Frame of a hut: x to the right, z towards the front (the way it looks), y above its floor."""

    def __init__(self, o, deg):
        a = np.radians(deg)
        self.o = np.asarray(o, float)
        self.x, self.z = vec(np.cos(a), 0, -np.sin(a)), vec(np.sin(a), 0, np.cos(a))

    def __call__(self, x, y, z):
        return self.o + self.x * x + UP * y + self.z * z

    def poly(self, pts):
        return Polygon([(p[0], p[2]) for p in (self(x, 0, z) for x, z in pts)]).buffer(0)


def planks(m, L, a, b, y0, y1, holes=(), thick=0.045, layer=BOARDS, width=0.21, top=None, skip=0.02, tint=RAW):
    """Wall of upright boards from a to b (x, z), holes = [(u0, v0, u1, v1)]; top(u) replaces y1."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    W = np.linalg.norm(b - a)
    d = (b - a) / W
    out = L(0, 0, 0) * 0 + np.cross(L.x * d[0] + L.z * d[1], UP)
    at = lambda u, v: L(a[0] + d[0] * u, v, a[1] + d[1] * u)
    u = 0.0
    with m.on("wood"):
        while u < W - 0.02:
            w = min(width * m.rng.uniform(0.8, 1.15), W - u)
            c = u + w / 2
            hi = y1 if top is None else top(c)
            spans = [(y0, hi)]
            for h0, v0, h1, v1 in holes:
                if h0 < c < h1:
                    spans = [s for lo, up in spans for s in ((lo, min(up, v0)), (max(lo, v1), up)) if s[1] - s[0] > 0.05]
            for lo, up in spans:
                if m.rng.random() < skip:
                    continue
                lift = out * m.rng.uniform(-0.008, 0.008)
                m.bar(at(c, lo - m.rng.uniform(0, 0.03) * (lo == y0)) + lift, at(c, up + m.rng.uniform(-0.02, 0.03)) + lift, w - 0.012, thick, layer, tint, up=out, wear=m.rng.random())
            u += w
    # Collision: the wall without its openings.
    cuts = sorted({0.0, W, *[h[0] for h in holes], *[h[2] for h in holes]})
    for u0, u1 in zip(cuts[:-1], cuts[1:]):
        if u1 - u0 < 0.02:
            continue
        mid = (u0 + u1) / 2
        hi = y1 if top is None else min(top(u0), top(u1))
        spans = [(y0, hi)]
        for h0, v0, h1, v1 in holes:
            if h0 < mid < h1:
                spans = [s for lo, up in spans for s in ((lo, min(up, v0)), (max(lo, v1), up)) if s[1] - s[0] > 0.05]
        for lo, up in spans:
            m.collide_box((at(u0, lo) + at(u1, up)) / 2, unit(at(1, 0) - at(0, 0)), UP, out, vec((u1 - u0) / 2, (up - lo) / 2, 0.05))


def gable_roof(m, L, w, d, eave, rise, over=0.45, layer=BOARDS, rows=6, along="x", moss=0.5):
    """Two slopes of overlapping boards or bark sheets; the ridge runs along `along`."""
    P = (lambda u, y, v: L(u, y, v)) if along == "x" else (lambda u, y, v: L(v, y, u))
    half, run = d / 2 + over, w / 2 + over
    slope = rise / (d / 2)
    with m.on("wood"):
        m.log(P(-run - 0.1, eave + rise - 0.08, 0), P(run + 0.1, eave + rise - 0.08, 0), 0.075, TIMBER, RAW, 7, 0.01, solid=False)
        for s in (-1, 1):
            for u in np.linspace(-w / 2, w / 2, max(3, int(w / 0.9) + 1)):
                m.log(P(u, eave + rise - 0.03, 0), P(u, eave - over * slope + 0.02, s * half), 0.05, TIMBER, RAW, 6, 0.01, solid=False)
            step = np.hypot(half, half * slope) / rows
            c, k = 1 / np.hypot(1, slope), slope / np.hypot(1, slope)
            n = P(0, c, s * k) - P(0, 0, 0)
            for r in range(rows):
                q0, q1 = r * step - 0.05, (r + 1) * step + 0.10
                u = -run
                while u < run - 0.02:
                    b = min(m.rng.uniform(0.22, 0.42), run - u)
                    if m.rng.random() > 0.035:
                        lift = 0.055 + 0.03 * (r % 2) + m.rng.uniform(0, 0.02)
                        a0 = P(u + b / 2, eave + rise - q0 * k + lift * c - 0.045 * 0, s * q0 * c + s * lift * k)
                        a1 = P(u + b / 2 + m.rng.normal() * 0.012, eave + rise - q1 * k + (lift + 0.035) * c, s * q1 * c + s * (lift + 0.035) * k)
                        m.bar(a0, a1, b - 0.01, 0.028, layer, RAW, up=n, wear=m.rng.random())
                    u += b
            e0, e1 = P(-run, eave + rise + 0.06, 0), P(run, eave - over * slope + 0.06, s * half)
            x = unit(P(1, 0, 0) - P(0, 0, 0))
            y = unit(n)
            z = np.cross(x, y)
            m.collide_box((e0 + e1) / 2, x, y, z, vec(run, 0.06, np.hypot(half, half * slope) / 2))


def hut(m, o, deg, w=3.4, d=2.8, h=2.15, windows=("front",), door="right", rise=0.95, along="x", roof=BOARDS, floor=False):
    """Small cabin on a floor that already exists: frame, plank walls, one door, square windows, mossy roof."""
    L = Local(o, deg)
    sides = {"front": ((-w / 2, d / 2), (w / 2, d / 2)), "back": ((w / 2, -d / 2), (-w / 2, -d / 2)),
             "right": ((w / 2, d / 2), (w / 2, -d / 2)), "left": ((-w / 2, -d / 2), (-w / 2, d / 2))}
    with m.on("wood"):
        for x in (-1, 1):
            for z in (-1, 1):
                m.log(L(x * w / 2, -0.1, z * d / 2), L(x * w / 2, h + 0.05, z * d / 2), 0.075, TIMBER, RAW, 7, 0.01)
            m.log(L(-w / 2 - 0.2, h, x * d / 2), L(w / 2 + 0.2, h, x * d / 2), 0.06, TIMBER, RAW, 6, 0.01, solid=False)
            m.log(L(x * w / 2, h, -d / 2 - 0.2), L(x * w / 2, h, d / 2 + 0.2), 0.06, TIMBER, RAW, 6, 0.01, solid=False)
    for key, (a, b) in sides.items():
        W = np.linalg.norm(np.subtract(b, a))
        holes = []
        if key == door:
            holes.append((W / 2 - 0.55, -0.1, W / 2 + 0.55, 1.98))
        if key in windows:
            holes.append((W / 2 - 0.5, 0.95, W / 2 + 0.5, 1.72))
        gable = (key in ("left", "right")) == (along == "x")
        top = (lambda u, W=W: h + rise * (1 - abs(u / W * 2 - 1)) - 0.04) if gable else None
        planks(m, L, a, b, 0.0, h, holes, top=top)
        with m.on("wood"):
            u = np.subtract(b, a) / W
            q = lambda s, v: L(a[0] + u[0] * s, v, a[1] + u[1] * s)
            for h0, v0, h1, v1 in holes:
                for e0, e1 in (((h0, max(v0, 0)), (h0, v1)), ((h1, max(v0, 0)), (h1, v1)), ((h0 - 0.08, v1), (h1 + 0.08, v1)), ((h0 - 0.08, v0), (h1 + 0.08, v0))):
                    if e0[1] == e1[1] and e0[1] < 0.2:
                        continue
                    m.bar(q(*e0), q(*e1), 0.09, 0.11, TIMBER, RAW, up=np.cross(q(1, 0) - q(0, 0), UP), wear=m.rng.random())
            if key in windows:
                # A shutter propped open by a stick.
                n = np.cross(q(1, 0) - q(0, 0), UP)
                n = n if n @ (q(W / 2, 0) - L(0, 0, 0)) > 0 else -n
                for k in range(4):
                    s0 = W / 2 - 0.5 + 0.25 * k + 0.125
                    m.bar(q(s0, 1.76) + n * 0.05, q(s0, 1.46) + n * 0.62, 0.235, 0.03, BOARDS, RAW, up=UP, wear=m.rng.random())
                m.rod([q(W / 2, 0.98) + n * 0.05, q(W / 2, 1.47) + n * 0.58], 0.018, TIMBER, RAW, 5)
    gable_roof(m, L, w, d, h + 0.08, rise, along=along, layer=roof)
    m.lamp(L(0, h * 0.62, 0), 0.5, 4.2, (0.92, 0.96, 1.0), "day")      # what comes in by the door and the gaps
    return L


def pontoon(m, a, b, width=1.8, y=None, bed=None, rail=None, piles=2.6, low=-3.2):
    """Walkway on piles between two points (x, z) at height y; bed(x, z) gives the ground."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d)
    d /= L
    n = np.array([-d[1], d[0]])
    poly = Polygon([a + n * width / 2, b + n * width / 2, b - n * width / 2, a - n * width / 2])
    m.deck(poly, y, along=np.degrees(np.arctan2(n[1], n[0])), layer=BOARDS, joists=False, worn=0.03, ragged=0.09)
    with m.on("wood"):
        for s in (-1, 1):
            o = n * s * (width / 2 - 0.18)
            m.bar(vec(a[0] + o[0], y - 0.15, a[1] + o[1]), vec(b[0] + o[0], y - 0.15, b[1] + o[1]), 0.12, 0.18, TIMBER, RAW, wear=m.rng.random())
        k = max(1, int(round(L / piles)))
        for i in range(k + 1):
            c = a + d * (0.2 + (L - 0.4) * i / k)
            for s in (-1, 1):
                p = c + n * s * (width / 2 + 0.04)
                g = max(low, (bed(p[0], p[1]) if bed else low) - 0.6)
                up = 0.95 if (rail == "both" or rail == ("left" if s > 0 else "right")) else m.rng.choice([0.12, 0.2, 0.75], p=[0.5, 0.35, 0.15])
                m.log(vec(p[0] + m.rng.normal() * 0.05, g, p[1] + m.rng.normal() * 0.05), vec(p[0], y + up, p[1]), 0.085, TIMBER, RAW, 7, 0.01, solid=y - g < 6)
            m.log(vec(*(lambda q: (q[0], y - 0.28, q[1]))(c - n * (width / 2 + 0.15))), vec(*(lambda q: (q[0], y - 0.28, q[1]))(c + n * (width / 2 + 0.15))), 0.06, TIMBER, RAW, 6, 0.01, solid=False)
    if rail:
        for s in (-1, 1):
            if rail == "both" or rail == ("left" if s > 0 else "right"):
                o = n * s * (width / 2 + 0.04)
                with m.fine():
                    m.rail([vec(a[0] + o[0], y, a[1] + o[1]), vec(b[0] + o[0], y, b[1] + o[1])], 0.95, 2.2)


def awning(m, corners, tint=CREAM, sag=0.28, n=11):
    """Canvas stretched between four points."""
    c = np.asarray(corners, float)
    u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n), indexing="ij")
    P = (c[0] * ((1 - u) * (1 - v))[..., None] + c[1] * (u * (1 - v))[..., None] + c[2] * (u * v)[..., None] + c[3] * ((1 - u) * v)[..., None])
    P[..., 1] -= sag * 16 * u * (1 - u) * v * (1 - v) * 0.5 + sag * 0.5 * (4 * u * (1 - u) * (1 - 4 * v * (1 - v)) + 4 * v * (1 - v) * (1 - 4 * u * (1 - u)))
    P[..., 1] += noise(P.reshape(-1, 3) * 1.7, 4).reshape(u.shape) * 0.03
    m.sheet(P, CANVAS, tint, 0.35 * 4 * u * (1 - u) * np.ones_like(v) * 0.6 + 0.2)


def net(m, corners, sag=0.5, cell=0.32):
    """Fishing net hung to dry between four points: only threads."""
    c = np.asarray(corners, float)

    def at(u, v):
        p = c[0] * (1 - u) * (1 - v) + c[1] * u * (1 - v) + c[2] * u * v + c[3] * (1 - u) * v
        return p - UP * sag * (4 * u * (1 - u)) * (0.35 + 0.65 * v)
    W, H = np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[3] - c[0])
    nu, nv = int(W / cell), int(H / cell)
    with m.on("wood"):
        for i in range(nu + nv):
            for flip in (False, True):
                pts = []
                for j in range(nv + 1):
                    u = (i - j if flip else i - nv + j) / nu
                    if 0 <= u <= 1:
                        pts.append(at(u, j / nv))
                if len(pts) > 1:
                    m.rod(pts, 0.006, CANVAS, OCHRE, 3)
        for v in (0, 1):
            m.rod([at(t, v) for t in np.linspace(0, 1, 9)], 0.016, CANVAS, OCHRE, 4)
        for t in np.linspace(0.06, 0.94, max(3, int(W / 0.7))):
            m.lathe(at(t, 1) - UP * 0.06, [(0.0, 0), (0.05, 0.02), (0.06, 0.06), (0.04, 0.11), (0.0, 0.12)], BARK, RAW, 7)


def skiff(m, o, deg, L=4.2, W=1.25, H=0.48, roll=0.0, pitch=0.0, half_sunk=False, solid=True):
    """Flat-bottomed boat of planks, pointed at the bow (+z)."""
    F = Local(o, deg)
    cr, sr, cp, sp = np.cos(roll), np.sin(roll), np.cos(pitch), np.sin(pitch)

    def at(x, y, z):
        x, y = x * cr - y * sr, x * sr + y * cr
        y, z = y * cp - z * sp, y * sp + z * cp
        return F(x, y, z)
    t = np.linspace(0, 1, 13)
    z = (t - 0.45) * L
    beam = W / 2 * np.clip(1 - np.clip((t - 0.45) / 0.55, 0, 1) ** 2.2, 0.03, 1) * (0.82 + 0.18 * np.sin(np.clip(t / 0.45, 0, 1) * np.pi / 2))
    rise = 0.30 * np.clip((t - 0.55) / 0.45, 0, 1) ** 2 + 0.06 * (1 - np.clip(t / 0.3, 0, 1)) ** 2
    with m.on("wood"):
        for s in (-1, 1):
            for q in range(2):
                a = [at(s * beam[i] * (0.72 + 0.28 * q / 2 * 1.0), rise[i] + H * q / 2, z[i]) for i in range(13)]
                b = [at(s * beam[i] * (0.72 + 0.28 * (q + 1) / 2) + s * 0.012, rise[i] + H * (q + 1) / 2 + 0.02, z[i]) for i in range(13)]
                for side in (0, 1):
                    n = np.cross(np.array(b[5]) - a[5], np.array(a[6]) - a[5])
                    n = unit(n) * np.sign(n @ (F.x * s)) * (1 if side == 0 else -1)
                    P = np.stack([np.array(a) - n * 0.012 * side, np.array(b) - n * 0.012 * side], 1)
                    run = np.linspace(0, L, 13)
                    uv = np.stack([np.tile([0, H / 2], (13, 1)), np.repeat(run[:, None], 2, 1)], -1)
                    i = np.arange(12)[:, None] * 2
                    tri = np.concatenate([i + [0, 1, 3], i + [0, 3, 2]])
                    p = P.reshape(-1, 3)
                    if np.cross(p[tri[4, 1]] - p[tri[4, 0]], p[tri[4, 2]] - p[tri[4, 0]]) @ n < 0:
                        tri = tri[:, ::-1]
                    m.add(p, n, uv.reshape(-1, 2), BOARDS, tri, 0.3 + 0.2 * q, RAW, tan=np.cross(UP, n))
            m.rod([at(s * beam[i] + s * 0.02, rise[i] + H + 0.03, z[i]) for i in range(13)], 0.028, TIMBER, RAW, 6)
        for i in range(12):
            for y, up in ((0.02, 1), (0.0, -1)):
                p = [at(-beam[i] * 0.72, rise[i] + y, z[i]), at(beam[i] * 0.72, rise[i] + y, z[i]), at(beam[i + 1] * 0.72, rise[i + 1] + y, z[i + 1]), at(-beam[i + 1] * 0.72, rise[i + 1] + y, z[i + 1])]
                n = unit(np.cross(p[1] - p[0], p[2] - p[0]))
                tri = [[0, 1, 2], [0, 2, 3]]
                if n[1] * up < 0:
                    n, tri = -n, [[0, 2, 1], [0, 3, 2]]
                m.add(p, n, [[-W / 2, z[i]], [W / 2, z[i]], [W / 2, z[i + 1]], [-W / 2, z[i + 1]]], BOARDS, tri, 0.35, RAW, tan=F.x)
        for i in (0, 3, 7):
            w = beam[i] * 0.97
            m.bar(at(-w, rise[i] + H * (0.98 if i == 0 else 0.62), z[i]), at(w, rise[i] + H * (0.98 if i == 0 else 0.62), z[i]), 0.24 if i else 0.05, 0.035 if i else H * 1.5, BOARDS, RAW, up=UP, wear=0.6)
        for s in (-1, 1):
            m.rod([at(s * 0.12, H * 0.72, -L * 0.30), at(s * 0.32, H * 0.86, L * 0.30)], 0.02, TIMBER, RAW, 5)
            m.bar(at(s * 0.32, H * 0.86, L * 0.30), at(s * 0.40, H * 0.90, L * 0.44), 0.13, 0.02, BOARDS, RAW, wear=0.4)
    if solid:
        m.collide_box(at(0, H * 0.5, 0.0), unit(at(1, 0, 0) - at(0, 0, 0)), unit(at(0, 1, 0) - at(0, 0, 0)), unit(at(0, 0, 1) - at(0, 0, 0)), vec(W * 0.42, H * 0.5, L * 0.42))


def lantern_line(m, a, b, count, sag=0.7, energy=0.55, reach=5.0, every=2):
    """Rope between two points, lanterns hanging from it; one in `every` really lights."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    at = lambda t: a + (b - a) * t - UP * sag * 4 * t * (1 - t)
    with m.fine(130.0), m.on("wood"):
        m.rod([at(t) for t in np.linspace(0, 1, 17)], 0.012, CANVAS, OCHRE, 4)
    for i in range(count):
        p = at((i + 0.5) / count)
        m.thing("lanterne_bois", p - UP * 0.32, float(m.rng.uniform(0, 360)))
        if i % every == 0:
            m.lamp(p - UP * 0.25, energy, reach)
