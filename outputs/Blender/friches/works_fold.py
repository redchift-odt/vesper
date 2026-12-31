"""La Bergerie (sheepfold of the high moors, an outpost) and La Lande aux vents (three wind turbines and
their standing stones).

    python works_fold.py <raw folder> [name ...]          then sites/works/bake.gd
"""
import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from camp_models import BOARDS, INDIGO, KILIM, MADDER, MOSS, RAW, TIMBER, WOOL
from camp_models import OCHRE as SAFFRON
from ruinlib import CONCRETE, SECTION
from works_lib import *


# ================================================================ dry stone

def drywall(m, path, h, t, g, seed=0, coping=True, ruin=0.25, step=0.55, deep=0.5, ends=True):
    """Wall of flat stones along a path [(x, z), ...]; g(x, z) = the ground."""
    pts = np.array([[p[0], 0, p[1]] for p in path], float)
    pts = bend(pts, 1.6, 6) if len(pts) > 2 else pts
    run_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    n = max(3, int(run_[-1] / step))
    s = np.linspace(0, run_[-1], n + 1)
    p = np.stack([np.interp(s, run_, pts[:, 0]), 0 * s, np.interp(s, run_, pts[:, 2])], 1)
    d = unit(np.gradient(p, axis=0))
    side = np.cross(UP, d)
    p[:, 1] = [g(a, b) for a, _, b in p]
    low = noise(p * [0.33, 0, 0.33] + seed * 11.3, seed)
    H = h * (1 - ruin * np.clip(low + 0.25, 0, 1) ** 1.5 * 1.7) + noise(p * [1.7, 0, 1.7], seed + 2) * 0.05
    rows = np.array([0.0, 0.33, 0.66, 1.0])
    faces = []
    for e in (1, -1):
        P = np.zeros((4, n + 1, 3))
        for i, v in enumerate(rows):
            half = t / 2 * (1.12 - 0.24 * v)
            bump = noise(np.stack([s * 1.9, 0 * s + v * 3.7 + e, 0 * s], 1), seed + 3) * 0.05
            P[i] = p + side * (e * (half + bump))[:, None] + UP * (-deep + (H + deep) * v)[:, None]
        uv = np.stack([np.broadcast_to(s, (4, n + 1)), P[..., 1]], -1)
        m.skin(P, DRYSTONE, 0, uv=uv, flip=e < 0, solid=True, every=(3, 2), wear=0.3)
        faces.append(P)
    top = np.stack([faces[0][3], (faces[0][3] + faces[1][3]) / 2 + UP * 0.05, faces[1][3]])
    m.skin(top, DRYSTONE, 0, flip=True, solid=True, every=(1, 2), wear=0.7)
    if ends:
        for k, sg in ((0, -1), (-1, 1)):
            c = p[k] + UP * (H[k] / 2 - deep / 2)
            m.box(c, (0.36, H[k] + deep, t * 1.02), DRYSTONE, 0, x=d[k], wear=0.7)
    if coping:                                  # stones set on edge along the top
        with m.steel(170):
            u = 0.1
            while u < run_[-1] - 0.1:
                w = m.rng.uniform(0.14, 0.27)
                k = min(int(u / run_[-1] * n), n)
                if low[k] < 0.22 and m.rng.random() < 0.93:
                    c = vec(np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1]) + np.interp(u, s, H), np.interp(u, s, p[:, 2]))
                    hh = m.rng.uniform(0.2, 0.32)
                    R = rot(UP, m.rng.uniform(-0.12, 0.12)) @ rot(np.cross(UP, d[k]), m.rng.uniform(-0.1, 0.32))
                    m.box(c + UP * (hh / 2 - 0.04), (w * 0.9, hh, t * m.rng.uniform(0.82, 1.08)), DRYSTONE, 0, x=R @ d[k], y=R @ UP, wear=m.rng.uniform(0.3, 1.0))
                u += w


def capitelle(m, c, r, h, door, steps):
    """Round hut of corbelled stone with steps that jut out of its flank up to the top."""
    c = np.asarray(c, float)
    v = np.linspace(-0.5, 1, 15)
    prof = lambda t: r * np.where(t < 0.38, 1.0 - 0.05 * np.clip(t, 0, 1), 0.981 * np.sqrt(np.clip(1 - ((np.clip(t, 0.38, 1) - 0.38) / 0.62) ** 1.9, 0.02, 1)))
    n = 34
    a = np.linspace(0, TAU, n + 1)
    da = (a[1:] + a[:-1]) / 2
    for k, (lay, back) in enumerate(((0.0, False), (0.62, True))):
        P = np.stack([ring(c, prof(np.array([t]))[0] - lay * (1 if t < 0.85 else 0.55), a, t * h - (0.35 if back and t > 0.8 else 0)) for t in v])
        P[..., [0, 2]] += (np.stack([np.cos(a), np.sin(a)], -1)[None] * (noise(P.reshape(-1, 3) * 1.6, 4 + k).reshape(P.shape[:2]) * 0.06)[..., None])
        P[:, -1] = P[:, 0]
        tm, am = np.meshgrid((v[1:] + v[:-1]) / 2 * h, da, indexing="ij")
        off = np.abs((am - door + np.pi) % TAU - np.pi) * r
        keep = ~((off < 0.55) & (tm < 1.75))
        uv = np.stack([np.broadcast_to(a * r, P.shape[:2]), P[..., 1]], -1)
        m.skin(P, DRYSTONE, 0, uv=uv, flip=back, keep=keep, solid=True, every=(1, 1), wear=0.35, close=True)
    # Door: jambs, lintel, threshold.
    e = vec(np.cos(door), 0, np.sin(door))
    s = np.cross(UP, e)
    for k in (-1, 1):
        for i in range(5):
            m.box(c + e * (r - 0.28) + s * k * (0.66 + 0.04 * (i % 2)) + UP * (0.2 + i * 0.36), (0.8, 0.345, 0.36), DRYSTONE, 0, x=e, solid=True, wear=0.8)
    m.box(c + e * (r - 0.26) + UP * 1.96, (0.86, 0.26, 2.1), PALE, 0, x=e, solid=True, wear=0.8)
    m.box(c + e * (r + 0.1) + UP * 0.04, (0.8, 0.16, 1.3), PALE, 0, x=e, wear=0.9)
    # Jutting steps: a spiral stair for whoever has to lay the top stones again.
    for i in range(steps):
        t = (i + 0.7) / steps
        q = door + 0.75 + 3.9 * t
        y = 0.28 + (h - 0.5) * t
        o = vec(np.cos(q), 0, np.sin(q))
        rr = prof(np.array([y / h]))[0]
        m.box(c + o * (rr + 0.16) + UP * y, (1.05, 0.13, 0.62), PALE, 0, x=o, solid=True, wear=0.7)
    m.lathe(c + UP * (h - 0.22), [(r * 0.36, 0), (r * 0.36, 0.2), (r * 0.3, 0.26), (0.001, 0.28)], PALE, 0, 14)
    m.collide_ring(c + UP * (h - 0.3), r * 0.36, 0.34, 12, lid=0.02)


def loom(m, o, yaw):
    """Upright loom with a blanket half woven."""
    c = np.asarray(o, float)
    x = rot(UP, yaw) @ X
    z = np.cross(x, UP)
    q = lambda u, v, w: c + x * u + UP * v + z * w
    with m.on("wood"):
        for s in (-1, 1):
            m.bar(q(s * 0.85, 0, 0.1), q(s * 0.85, 1.95, 0), 0.09, 0.11, TIMBER, up=x, wear=0.3)
            m.bar(q(s * 0.85, 0.05, -0.4), q(s * 0.85, 0.05, 0.5), 0.09, 0.09, TIMBER, wear=0.6)
            m.bar(q(s * 0.85, 0.06, -0.36), q(s * 0.85, 1.0, 0.03), 0.06, 0.06, TIMBER, up=x, wear=0.5)
        for v, r in ((1.82, 0.06), (0.42, 0.075), (1.2, 0.03)):
            m.rod([q(-1.0, v, 0.04), q(1.0, v, 0.04)], r, TIMBER, 0, 8)
    with m.on("cloth"):
        P = np.array([[q(u, v, 0.055 + 0.008 * np.sin(u * 9)) for u in np.linspace(-0.68, 0.68, 7)] for v in np.linspace(0.44, 1.12, 6)])
        uv = np.array([[(u + 0.7, 1.7 - v) for u in np.linspace(-0.68, 0.68, 7)] for v in np.linspace(0.44, 1.12, 6)])
        m.skin(P, KILIM, RAW, uv=uv, wear=0.0, flip=False)
        for u in np.linspace(-0.68, 0.68, 24):
            m.rod([q(u, 1.1, 0.05), q(u, 1.8, 0.05)], 0.004, WOOL, RAW, 3)
    m.collide_box(q(0, 0.95, 0.03), x, UP, z, vec(0.95, 0.95, 0.12))


def fleece(m, p, r, dye=RAW, squash=0.6):
    """Heap of wool."""
    a, b = np.meshgrid(np.linspace(0, TAU, 17), np.linspace(0, np.pi / 2, 7))
    L = np.stack([np.cos(a) * np.cos(b), np.sin(b) * squash, np.sin(a) * np.cos(b)], -1)
    n = noise(L.reshape(-1, 3) * 3.0 + r * 9, 7).reshape(a.shape)
    n[:, -1] = n[:, 0]
    with m.on("cloth"):
        m.skin(np.asarray(p, float) + L * (r * (1 + 0.16 * n))[..., None], WOOL, dye, wear=0.0, close=True)


def skein(m, p, l, dye, along=Z):
    p = np.asarray(p, float)
    with m.on("cloth"):
        for k in range(3):
            o = p + along * (k - 1) * 0.05
            m.rod([o + UP * 0.02, o + along * 0.07 - UP * 0.1, o + along * 0.085 - UP * l * 0.6, o + along * 0.03 - UP * l, o - along * 0.03 - UP * l, o - along * 0.085 - UP * l * 0.6, o - along * 0.07 - UP * 0.1, o + UP * 0.02], 0.034, WOOL, dye, 6)


# ================================================================ the sheepfold

HOUSE = (-26.0, -5.0, -12.5, 2.2)        # x0, z0, x1, z1


def bergerie(out):
    m = Works(91)
    rng = m.rng
    land = Land("bergerie")
    g = lambda x, z: float(land(x, z)) - land.y
    x0, z0, x1, z1 = HOUSE
    FL = g(-19, -1) + 0.12
    W, D, EAVE, RISE = x1 - x0, z1 - z0, 2.45, 2.75
    zm = (z0 + z1) / 2
    with m.steel():
        for key, (f, w) in sides(x0, z0, x1, z1, FL).items():
            if key in "ew":
                poly = Polygon([(0, -2.2), (w, -2.2), (w, EAVE), (w / 2, EAVE + RISE), (0, EAVE)])
                poly = poly.difference(soft(w / 2 - 0.4, EAVE + 0.5, w / 2 + 0.4, EAVE + 1.5, 0.1))
                if key == "e":
                    poly = poly.difference(rect(w / 2 - 1.0, -0.05, w / 2 + 1.0, 2.15))
            else:
                poly = rect(0, -2.2, w, EAVE)
                for u in ((2.0, 5.2, 9.6) if key == "s" else (3.5, 9.0)):
                    poly = poly.difference(rect(u, 1.0, u + 0.75, 1.75))
                if key == "s":
                    poly = poly.difference(rect(6.9, -0.05, 8.1, 2.0))
            m.stone(poly, f.O, f.U, UP, 0.72, DRYSTONE, chips=0.5)
            if key == "s":
                m.box(f.at(7.5, 2.1, 0.3), (1.9, 0.24, 0.8), PALE, 0, wear=0.8)
                for u in (2.0, 5.2, 9.6):
                    m.box(f.at(u + 0.375, 1.84, 0.28), (1.2, 0.18, 0.74), PALE, 0, wear=0.8)
                    m.box(f.at(u + 0.375, 0.95, 0.2), (1.1, 0.12, 0.74), PALE, 0, wear=0.8)
            if key == "e":
                m.box(f.at(w / 2, 2.27, 0.3), (0.8, 0.28, 2.7), PALE, 0, wear=0.8)
        m.floor(rect(x0 + 0.3, z0 + 0.3, x1 - 0.2, z1 - 0.3), FL, 0.3, FLAGS, 0, back=ROCK, us=np.arange(x0 + 2, x1, 2.0), zs=[-3.0, -1.0, 1.0])
        m.box(vec(x1 + 0.4, FL - 0.2, zm), (1.2, 0.36, 3.2), PALE, 0, solid=True, wear=0.8)
        m.box(vec(x1 + 1.3, FL - 0.62, zm + 0.1), (1.3, 0.5, 3.5), PALE, 0, solid=True, wear=0.8)
        m.box(vec(x0 + 7.5, FL - 0.16, z1 + 0.5), (2.2, 0.3, 1.2), PALE, 0, solid=True, wear=0.8)
        # Roof of split stone; the eastern end of the southern slope has fallen in.
        hx = 0.35
        A, B, C, E = vec(x0 - hx, FL + EAVE - 0.05, z1 + 0.3), vec(x1 + hx, FL + EAVE - 0.05, z1 + 0.3), vec(x1 + hx, FL + EAVE - 0.05, z0 - 0.3), vec(x0 - hx, FL + EAVE - 0.05, z0 - 0.3)
        r0, r1 = vec(x0 - hx, FL + EAVE + RISE + 0.12, zm), vec(x1 + hx, FL + EAVE + RISE + 0.12, zm)
        nu, nv = 41, 15
        uu, vv = np.meshgrid((np.arange(nu - 1) + 0.5) / (nu - 1), (np.arange(nv - 1) + 0.5) / (nv - 1))
        hole = ((uu - 0.77) / 0.15) ** 2 + ((vv - 0.6) / 0.46) ** 2 + noise(np.stack([uu * 26, vv * 9, 0 * uu], -1).reshape(-1, 3), 9).reshape(uu.shape) * 0.45 > 1
        for (a, b, c, d), keep in (((A, B, r1, r0), hole), ((C, E, r0, r1), None)):
            up_ = unit(np.cross(b - a, d - a))
            m.pitch(a + up_ * 0.13, b + up_ * 0.13, c + up_ * 0.13, d + up_ * 0.13, SLATES, 0, back=(SLATES, 0), n=(nv, nu), keep=keep)
            m.bar(a + up_ * 0.06, b + up_ * 0.06, 0.12, 0.13, SLATES, 0, up=up_, wear=0.8)
            with m.on("wood"):                        # sarking boards under the stones
                P0 = a - up_ * 0.0
                s, t = np.linspace(0, 1, nv)[:, None, None], np.linspace(0, 1, nu)[None, :, None]
                P = (P0 * (1 - t) + b * t) * (1 - s) + (d * (1 - t) + c * t) * s
                uv = np.stack([(P - a) @ unit(np.cross(up_, b - a)), (P - a) @ unit(b - a)], -1)
                m.skin(P, BOARDS, 0, uv=uv, flip=False, wear=0.5, keep=keep if keep is None else keep | (rng.random(keep.shape) < 0.06))
        for k in range(int(W / 0.62)):
            m.box(vec(x0 + 0.3 + k * 0.62, FL + EAVE + RISE + 0.24, zm) + UP * rng.uniform(-0.02, 0.02), (0.6, 0.12, 0.62), PALE, 0, x=rot(UP, rng.uniform(-0.06, 0.06)) @ X, wear=0.8, solid=k % 3 == 0)
    # Trusses, purlins, rafters.
    with m.on("wood"):
        for x in np.arange(x0 + 2.4, x1 - 1, 2.9):
            y = FL + EAVE - 0.08
            m.bar(vec(x, y, z0 + 0.4), vec(x, y, z1 - 0.4), 0.2, 0.24, TIMBER, wear=rng.uniform(0, 1))
            m.collide_box(vec(x, y, zm), X, UP, Z, vec(0.1, 0.12, D / 2 - 0.4))
            m.bar(vec(x, y, zm), vec(x, y + RISE - 0.1, zm), 0.16, 0.16, TIMBER, up=X, wear=rng.uniform(0, 1))
            for s in (-1, 1):
                m.bar(vec(x, y + 0.05, zm + s * (D / 2 - 0.5)), vec(x, y + RISE - 0.12, zm), 0.14, 0.2, TIMBER, wear=rng.uniform(0, 1))
                m.bar(vec(x, y + 0.5, zm + s * 0.1), vec(x, y + RISE * 0.5, zm + s * D * 0.24), 0.1, 0.12, TIMBER, wear=rng.uniform(0, 1))
        for s in (-1, 0, 1):
            m.bar(vec(x0 + 0.5, FL + EAVE + RISE * (1 - abs(s) * 0.5) - 0.12, zm + s * D * 0.25), vec(x1 - 0.5, FL + EAVE + RISE * (1 - abs(s) * 0.5) - 0.12, zm + s * D * 0.25), 0.16, 0.18, TIMBER, wear=0.4)
        # Mangers along the north wall, a gate of the pen, a hay rack.
        for x in np.arange(x0 + 1.4, x1 - 5.0, 0.22):
            m.bar(vec(x, FL + 0.55, z0 + 1.35), vec(x, FL + 1.35, z0 + 0.86), 0.035, 0.05, TIMBER, up=X, wear=rng.uniform(0, 1), caps=False)
        for y, z in ((0.55, 1.35), (1.36, 0.86), (0.42, 0.9)):
            m.bar(vec(x0 + 1.2, FL + y, z0 + z), vec(x1 - 4.8, FL + y, z0 + z), 0.08, 0.09, TIMBER, wear=0.5)
        m.collide_box(vec((x0 + x1) / 2 - 1.8, FL + 0.7, z0 + 1.05), X, UP, Z, vec((W - 6) / 2, 0.7, 0.32))
        # Rail with the dyed wool.
        m.rod([vec(x0 + 1.4, FL + 2.12, z0 + 1.7), vec(x0 + 7.6, FL + 2.12, z0 + 1.7)], 0.03, TIMBER, 0, 7)
    for k, dye in enumerate((MADDER, SAFFRON, INDIGO, RAW, MOSS, MADDER, RAW, SAFFRON, INDIGO)):
        skein(m, vec(x0 + 1.9 + k * 0.62 + rng.uniform(-0.1, 0.1), FL + 2.12, z0 + 1.7), rng.uniform(0.5, 0.75), dye, X)
    loom(m, vec(x0 + 9.9, FL, z0 + 2.2), 0.35)
    for q, r, dye in (((x0 + 1.7, z1 - 1.7), 0.62, RAW), ((x0 + 2.6, z1 - 1.4), 0.5, RAW), ((x0 + 1.5, z1 - 2.7), 0.45, SAFFRON), ((x0 + 8.4, z0 + 2.6), 0.3, MADDER)):
        fleece(m, vec(q[0], FL, q[1]), r, dye)
    # The pen, its gate on the road, and older walls that run along the hill.
    with m.steel():
        drywall(m, [(x0 + 0.4, z1), (-27.6, 8.0), (-26.4, 17.0), (-19.0, 23.0), (-10.0, 22.4), (-5.6, 17.6)], 1.25, 0.62, g, 3, ruin=0.35)
        drywall(m, [(-5.2, 14.9), (-6.6, 8.2), (-10.6, 5.2), (x1 - 0.4, z1 - 0.2)], 1.2, 0.62, g, 5, ruin=0.3)
        drywall(m, [(4.6, 25.0), (5.8, 15.0), (8.6, 6.0), (10.8, -4.0), (15.0, -14.0), (20.0, -20.0)], 1.05, 0.58, g, 8, ruin=0.6)
        capitelle(m, vec(15.2, g(15.2, 4.0) - 0.05, 4.0), 2.35, 4.3, np.radians(190), 14)
        for x, z, h, a in ((-5.0, 18.0, 1.7, 0.4), (-4.9, 14.6, 1.6, -0.2)):
            m.monolith(vec(x, g(x, z), z), h, 0.5, 0.36, a, (0.05, -0.04), PALE, 0, seed=int(h * 10))
        # Stone trough fed by a spring.
        p = vec(-8.6, g(-8.6, 6.6), 7.9)
        for c, s_ in (((0, 0.12, 0), (2.4, 0.24, 0.9)), ((0, 0.4, 0.36), (2.4, 0.46, 0.18)), ((0, 0.4, -0.36), (2.4, 0.46, 0.18)), ((1.1, 0.4, 0), (0.2, 0.46, 0.6)), ((-1.1, 0.4, 0), (0.2, 0.46, 0.6))):
            m.box(p + vec(*c), s_, PALE, 0, solid=True, wear=0.7)
        m.pipe([p + vec(-1.6, -0.2, 0), p + vec(-1.6, 0.86, 0), p + vec(-0.8, 0.86, 0)], 0.035, CAST, 0, 8, radius=0.12, open_end=True)
        x, z = x1 - 1.6, z0 + 1.15                     # stove pipe, through the northern slope
        m.pipe([vec(x, FL + 0.8, z), vec(x, FL + EAVE + RISE + 0.5, z)], 0.075, CORRODED, 0, 10, open_end=True)
        m.lathe(vec(x, FL + EAVE + RISE + 0.6, z), [(0.2, 0), (0.02, 0.14), (0.001, 0.14)], CORRODED, 0, 10)
        # Weather vane on the gable.
        v = vec(x0 + 0.1, FL + EAVE + RISE + 0.3, zm)
        m.rod([v, v + UP * 1.5], 0.022, IRON, 0, 6)
        m.bar(v + UP * 1.2 - X * 0.45, v + UP * 1.2 + X * 0.45, 0.02, 0.03, IRON, 0)
        m.cut(Polygon([(-0.45, 0), (-0.12, 0.05), (0.2, 0.0), (0.42, 0.2), (0.3, 0.26), (0.14, 0.24), (-0.3, 0.3), (-0.42, 0.2)]), v + UP * 1.23, X, UP, 0.015, IRON, 0, solid=False)
    with m.on("wood"):                               # hurdle left open at the gate of the pen
        a, d = vec(-5.0, g(-5.0, 14.9) + 0.1, 15.1), unit(vec(1.0, 0, 0.9))
        for y in (0.15, 0.5, 0.85, 1.15):
            m.bar(a + UP * y, a + d * 2.2 + UP * (y - 0.06), 0.035, 0.09, TIMBER, wear=rng.uniform(0, 1))
        for u in (0.05, 1.1, 2.15):
            m.bar(a + d * u, a + d * u + UP * 1.3, 0.06, 0.06, TIMBER, up=d, wear=0.5)
        m.collide_box(a + d * 1.1 + UP * 0.65, d, UP, np.cross(d, UP), vec(1.1, 0.65, 0.05))
    m.climb(vec(x0, FL + 1.6, zm), -X, Z, 1.6, 2.4, "ivy")
    m.garden(vec(x0 + 3.5, FL + EAVE + 1.1, z0 + 1.6), 3.0, 0.7, 0.7)
    m.garden(vec(15.2, g(15.2, 4) + 4.25, 4.0), 0.5, 0.5, 0.4)
    m.spot("bed", vec(x0 + 3.6, FL + 0.01, z0 + 2.3))
    m.spot("stove", vec(x1 - 1.6, FL + 0.01, z0 + 1.15))
    m.spot("table", vec(x1 - 2.7, FL + 0.01, z1 - 1.5))
    m.spot("house", vec(x0, FL + 0.01, zm))
    m.spot("vista", vec(15.2, g(15.2, 4) + 4.3, 4.0))
    # A tall stone set on the hut by the last shepherd: a line can be thrown round it.
    m.box(vec(15.2, g(15.2, 4) + 4.75, 4.45), (0.34, 1.0, 0.26), PALE, 0, solid=True, wear=0.9)
    m.anchor(vec(15.2, g(15.2, 4) + 5.2, 4.45))
    for kind, (x, z) in (("herb", (-16.0, 12.0)), ("herb", (-9.0, 19.0)), ("honey", (-22.0, 8.0)), ("mushroom", (18.6, 3.0)), ("herb", (6.0, -13.0))):
        m.pick(kind, x, g(x, z), z)
    m.foot(x0 - 0.4, z0 - 0.4, W + 0.8, D + 0.8)
    m.foot(12.6, 1.4, 5.2, 5.2)
    m.finish(out, "bergerie", rays=36, ground=True, reach=3.0)


# ================================================================ the windy moor

HUB = 43.0                  # height of the hub of the turbine still standing


def blade(m, o, along, chord, L=22.0, tint=WHITE, bent=0.0, cut_=1.0, solid=False, root=0.9):
    """Hollow blade: o = its root, `along` its length, `chord` towards the leading edge."""
    o, z = np.asarray(o, float), unit(along)
    c = unit(np.asarray(chord, float) - z * (np.asarray(chord, float) @ z))
    n = np.cross(z, c)
    t = np.linspace(0, cut_, 15)
    q = np.linspace(0, TAU, 15)
    P = np.zeros((len(t), len(q), 3))
    for i, u in enumerate(t):
        w = np.interp(u, [0, 0.05, 0.2, 0.6, 0.97, 1.0], [root, root, 2.5, 1.5, 0.55, 0.12])
        h = np.interp(u, [0, 0.05, 0.2, 0.6, 1.0], [root, root, 0.72, 0.3, 0.03])
        a = np.interp(u, [0, 0.2, 1.0], [0.5, 0.3, 0.02])
        e, f = c * np.cos(a) + n * np.sin(a), n * np.cos(a) - c * np.sin(a)
        x = np.cos(q) * w / 2 - (w - root) * 0.18
        y = np.sin(q) * h / 2 * (1 + 0.55 * np.cos(q) * min(1, u * 5))
        P[i] = o + z * (u * L) + n * bent * u ** 2 * L + e * x[:, None] + f * y[:, None]
    m.skin(P, PAINT, tint, flip=bool(np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0]) @ (P[0, 0] - o) < 0), back=(PAINT, tint) if cut_ < 1 else None, solid=solid, every=(2, 3), wear=0.25, close=True)
    return o + z * L * cut_ + n * bent * cut_ ** 2 * L


def nacelle(m, c, d, open_=False):
    """Machine house: c = axis at the top of the tower, d = towards the rotor."""
    c, d = np.asarray(c, float), unit(d)
    u = UP if abs(d[1]) < 0.9 else X
    s = unit(np.cross(u, d))
    v = np.cross(d, s)
    q = lambda x, y, z: c + d * x + v * y + s * z
    B, F, H, W = -5.0, 2.6, 1.45, 1.55
    prof = np.array([(-W, -H + 0.5), (-W + 0.5, -H), (W - 0.5, -H), (W, -H + 0.5), (W, H - 0.35), (W - 0.35, H), (-W + 0.35, H), (-W, H - 0.35), (-W, -H + 0.5)])
    for (z0, y0), (z1, y1) in zip(prof[:-1], prof[1:]):
        a, b = q(B, y0, z0), q(B, y1, z1)
        U, V = d, unit(b - a)
        w = np.linalg.norm(b - a)
        poly = rect(0, 0, F - B, w)
        out = np.cross(U, V)
        if y0 > H - 0.01 and y1 > H - 0.01:            # roof hatch
            poly = poly.difference(rect(3.78, w / 2 - 0.45, 4.8, w / 2 + 0.45))
        if y0 < -H + 0.01 and y1 < -H + 0.01:
            poly = poly.difference(rect(4.0, w / 2 - 0.95, 6.0, w / 2 + 0.95))
        if out @ (v * (y0 + y1) + s * (z0 + z1)) < 0:
            a, V, poly = b, -V, shapely.transform(poly, lambda k: np.stack([k[:, 0], w - k[:, 1]], 1))
        m.cut(poly, a, U, V, 0.05, PAINT, WHITE, back=CORRODED, us=[2.5, 5.0])
    ends = Polygon([(z, y) for z, y in prof[:-1]])
    m.cut(ends.difference(rect(-0.9, -0.6, 0.9, 0.7)), q(B, 0, 0), s if np.cross(s, v) @ -d > 0 else -s, v, 0.05, PAINT, WHITE)
    m.cut(ends, q(F, 0, 0), -s if np.cross(-s, v) @ d > 0 else s, v, 0.05, PAINT, WHITE)
    for k in range(4):
        m.bar(q(B - 0.02, -0.4 + k * 0.32, -0.9), q(B - 0.02, -0.4 + k * 0.32, 0.9), 0.02, 0.16, ZINC, 0, up=unit(v - d * 0.7))
    # Gearbox and generator, brass and grease.
    m.lathe(q(0.4, -0.2, 0), [(0.3, 0), (0.75, 0.05), (0.75, 0.9), (0.5, 1.1), (0.25, 1.15), (0.25, 2.2)], CAST, 0, 18, axis=d)
    m.lathe(q(-2.9, -0.3, 0.2), [(0.001, 0), (0.55, 0.05), (0.6, 0.1), (0.6, 1.6), (0.3, 1.7), (0.15, 1.75), (0.15, 3.0)], CAST, SAGE, 18, axis=d)
    m.rod([q(-3.6, H, 0.5), q(-3.6, H + 1.3, 0.5)], 0.03, IRON, 0, 6)
    for k in range(3):
        e = s * np.cos(k * 2.1) + d * np.sin(k * 2.1)
        m.rod([q(-3.6, H + 1.2, 0.5), q(-3.6, H + 1.2, 0.5) + e * 0.35], 0.015, IRON, 0, 5)
        m.lathe(q(-3.6, H + 1.14, 0.5) + e * 0.35, [(0.001, 0), (0.09, 0.03), (0.09, 0.1), (0.001, 0.12)], IRON, 0, 8)
    return q


def lande(out):
    land = Land("lande")
    g = lambda x, z: float(land(x, z)) - land.y
    m = Works(95)
    rng = m.rng
    with m.steel():
        # 1. Still standing, still turning: door at the foot, ladders and landings inside, hatch on the roof.
        c = vec(-29.0, g(-29, -30), -30.0)
        top = HUB - 1.5
        f = lambda v: 2.15 - 0.85 * np.clip(np.asarray(v, float), 0, top) / top
        door = around(320, 2.15)
        m.shell(c, f, -0.6, top, 0.05, PAINT, WHITE, holes=[soft(door - 0.55, 0.12, door + 0.55, 2.2, 0.2), *[soft(around(a, 2.15) - 0.22, y, around(a, 2.15) + 0.22, y + 0.7, 0.12) for a, y in ((200, 13.0), (30, 15.0), (110, 27.0), (250, 29.0), (330, 37.0))]],
                step=0.62, vs=np.arange(2.8, top, 2.8), back=PAINT, back_tint=CREAM, sides=18)
        for y in (0.0, 14.0, 28.0):
            m.lathe(c + UP * y, [(float(f(y)), -0.1), (float(f(y)) + 0.07, -0.08), (float(f(y)) + 0.07, 0.08), (float(f(y)), 0.1)], IRON, WHITE, 32)
        with m.on("wall"):
            m.lathe(c - UP * 0.7, [(3.4, 0), (3.4, 0.62), (3.2, 0.78), (0.01, 0.78)], 0, 0, 28)
        m.collide_ring(c - UP * 0.7, 3.4, 0.7, 14, lid=0.08)
        levels = [0.1, 14.0, 28.0, 40.2]
        for i, y in enumerate(levels[1:]):
            r = float(f(y)) - 0.06
            q = np.radians([200, 100, 328][i])
            e = vec(np.cos(q), 0, np.sin(q))
            s = np.cross(UP, e)
            hole = Polygon([(p[0], p[2]) for p in (c + e * (r + 0.3) + s * 0.5, c + e * (r + 0.3) - s * 0.5, c + e * (r - 1.0) - s * 0.5, c + e * (r - 1.0) + s * 0.5)])
            m.floor(shapely.Point(c[0], c[2]).buffer(r, 8).difference(hole), c[1] + y, 0.05, GRATE, 0, back=GRATE)
            # The rungs hang in the hatch, their back to the wall; one steps off towards the middle.
            lo = levels[i]
            a = c + e * (r - 0.98)
            m.ladder(a + UP * lo, a + UP * (y + 0.03), e, 0.45, OCHRE, cage=False)
            for k in np.arange(lo + 1.0, y, 3.2):
                for t in (-0.22, 0.22):
                    m.bar(a + s * t + UP * k, a + s * t + e * (float(f(k)) - r + 0.94) + UP * k, 0.03, 0.05, IRON, 0, caps=False)
        d = unit(vec(-0.85, 0, 0.52))                       # into the west wind
        q = nacelle(m, c + UP * HUB, d)
        s = np.cross(UP, d)
        m.ladder(q(-1.25, -1.4, 0), q(-1.25, 1.5, 0), d, 0.45, OCHRE, cage=False)
        m.floor(Polygon([(p[0], p[2]) for p in (q(-4.9, 0, -1.4), q(-4.9, 0, 1.4), q(2.5, 0, 1.4), q(2.5, 0, -1.4))]).difference(Polygon([(p[0], p[2]) for p in (q(-0.1, 0, -0.5), q(-0.1, 0, 0.5), q(1.1, 0, 0.5), q(1.1, 0, -0.5))])), c[1] + HUB - 1.38, 0.05, GRATE, 0, back=GRATE)
        m.rail([q(-4.9, 1.45, -1.3), q(1.6, 1.45, -1.3), q(1.6, 1.45, 1.3), q(-4.9, 1.45, 1.3)], tint=OCHRE, broken=0.12)
        m.spot("vista", q(-2.6, 1.47, 0))
        m.spot("hub", q(3.15, 0, 0))
        m.spot("hub_x", d)
        m.anchor(q(-3.6, 2.7, 0.5))
        m.anchor(c + UP * 14.2 + d * 2.0)
        m.leaves(c + vec(1.6, 5.0, 1.4), vec(0.75, 0, 0.66), vec(0.66, 0, -0.75), 2.0, 5.0, r=2.1)
        # 2. Snapped at a third of its height: the stump, open like a tree struck by lightning.
        c2 = vec(33.0, g(33, -32), -32.0)
        H2 = 15.0
        F = Collapse(12)
        F.add(lambda p: (c2[1] + H2 - 3.0 + 2.6 * np.sin(np.arctan2(p[:, 2] - c2[2], p[:, 0] - c2[0]) * 1.0 + 0.8) + 1.2 * noise(p * 1.1, 3) - p[:, 1]) * 0.8)
        f2 = lambda v: 2.15 - 0.3 * np.clip(np.asarray(v, float), 0, H2) / H2
        d2 = around(230, 2.15)
        m.shell(c2, f2, -0.6, H2, 0.05, PAINT, WHITE, field=F, holes=[soft(d2 - 0.55, 0.12, d2 + 0.55, 2.2, 0.2)], step=0.5, vs=np.arange(1.5, H2, 1.5), back=CORRODED, back_tint=0, sides=18, res=0.35)
        with m.on("wall"):
            m.lathe(c2 - UP * 0.7, [(3.4, 0), (3.4, 0.62), (3.2, 0.78), (0.01, 0.78)], 0, 0, 28)
        m.collide_ring(c2 - UP * 0.7, 3.4, 0.7, 14, lid=0.08)
        m.leaves(c2 + vec(0, 5.2, 2.08), Z, X, 1.1, 5.2, r=2.1)
        m.leaves(c2 + vec(-1.5, 4.0, -1.5), vec(-1, 0, -1), vec(-1, 0, 1), 1.6, 4.0, r=2.1)
        # Its upper part lies towards the ring, crushed where it struck.
        a, b = vec(29.0, 0, -24.0), vec(12.0, 0, -37.0)
        a[1], b[1] = g(a[0], a[2]) + 1.5, g(b[0], b[2]) + 1.0
        m.tube(a, b, 1.85, 1.35, PAINT, WHITE, 24, 16, keep=lambda t, q: (np.abs(q) > 0.75) | (np.abs(t - 0.45) > 0.16), back=(CORRODED, 0), every=(2, 3))
        nac = vec(7.0, g(7, -40.5) + 1.0, -40.5)
        dn = unit(b - a + vec(0, -0.6, 0))
        nacelle(m, nac, unit(vec(dn[0], -0.18, dn[2])))
        h = nac + unit(vec(dn[0], -0.18, dn[2])) * 3.2
        m.lathe(h - dn * 0.4, [(1.0, 0), (1.05, 0.6), (0.9, 1.3), (0.5, 1.8), (0.001, 2.0)], PAINT, WHITE, 24, axis=dn)
        # One blade planted in the moor, one flat in the heather, one in pieces.
        blade(m, vec(-6.0, g(-6, -39) - 2.0, -39.0), unit(vec(-0.2, 1, 0.12)), vec(1, 0, 0.3), 22.0, WHITE, 0.05, 0.92, solid=True)
        blade(m, vec(16.0, g(16, -44) + 0.55, -45.0), unit(vec(1, 0.0, -0.12)), vec(0, 0.35, 1), 22.0, WHITE, 0.0, 0.7, solid=True)
        # 3. Lying whole across the south: its tower is a road above the heather, its blades three arches.
        a, b = vec(41.0, 0, 22.0), vec(4.0, 0, 41.0)
        a[1], b[1] = g(a[0], a[2]) + 1.7, g(b[0], b[2]) + 1.15
        m.tube(a, b, 2.1, 1.35, PAINT, WHITE, 26, 26, keep=lambda t, q: ((np.abs(q - 0.5) > 0.7) | (np.abs(t - 0.62) > 0.07)) & ((np.abs(q + 1.2) > 0.5) | (np.abs(t - 0.2) > 0.05)), back=(PAINT, CREAM), every=(2, 2))
        ax = unit(b - a)
        for t in (0.0, 0.34, 0.67):
            p, r = a + (b - a) * t, 2.1 - 0.75 * t
            m.lathe(p, [(r, -0.1), (r + 0.09, -0.08), (r + 0.09, 0.08), (r, 0.1)], IRON, WHITE, 32, axis=ax)
        # Its foundation, torn out of the ground: a disc of rough concrete with the earth still on it.
        with m.on("wall"):
            side_ = unit(np.cross(ax, UP))
            o_ = a - ax * 0.75 + UP * 0.2
            up3 = np.cross(side_, ax)
            q_ = np.linspace(0, TAU, 27)[:-1]
            rr_ = 3.35 + 0.35 * noise(np.stack([np.cos(q_) * 1.7, 0 * q_, np.sin(q_) * 1.7], 1), 14)
            disc_ = Polygon(np.stack([np.cos(q_) * rr_, np.sin(q_) * rr_], 1))
            V_ = up3 if np.cross(side_, up3) @ ax > 0 else -up3
            m.plate(disc_, o_ + ax * 0.75, side_, V_, 0.8, CONCRETE, back=SECTION, brk=SECTION, rim=SECTION, chips=1.0, rough=0.2)
        m.fringe(o_ + up3 * 3.1 - side_ * 1.6, o_ + up3 * 3.1 + side_ * 1.6, -ax, 2.6, 0.4, 0.2)
        m.garden(o_ + UP * 3.45 + ax * 0.35, 0.35, 1.0, 1.0)
        for s_ in (-1, 1):
            m.bush(vec(*(o_ - ax * 1.2 + side_ * 2.4 * s_)) * vec(1, 0, 1) + UP * g(*(o_ - ax * 1.2 + side_ * 2.4 * s_)[[0, 2]]), 0.8)
        for k in range(16):
            q = TAU * k / 16
            u = unit(np.cross(ax, UP))
            e = u * np.cos(q) + np.cross(u, ax) * np.sin(q)
            p = a + UP * 0.2 - ax * 0.7 + e * rng.uniform(2.2, 3.0)
            m.rod([p, p - ax * rng.uniform(0.5, 1.1) + e * rng.uniform(-0.1, 0.3), p - ax * rng.uniform(1.0, 1.7) + rng.normal(size=3) * 0.3], 0.03, CORRODED, 0, 5)
        m.collide_box(a - ax * 0.4 + UP * 0.2, ax, np.cross(unit(np.cross(ax, UP)), ax), unit(np.cross(ax, UP)), vec(0.36, 2.7, 2.7))
        yaw3 = unit(vec(ax[0], 0, ax[2]))
        n3 = b + yaw3 * 1.8 + UP * 0.25
        nd = unit(np.cross(UP, yaw3))
        nacelle(m, n3, nd)
        hub = n3 + nd * 3.3
        m.lathe(hub - nd * 0.5, [(1.0, 0), (1.05, 0.7), (0.9, 1.4), (0.5, 1.9), (0.001, 2.1)], PAINT, WHITE, 24, axis=nd)
        for ang, bent, c_ in ((0.35, 0.16, 1.0), (0.35 + TAU / 3, 0.0, 0.42), (0.35 + 2 * TAU / 3, 0.0, 0.3)):
            e = yaw3 * np.sin(ang) + UP * np.cos(ang)
            blade(m, hub + e * 0.8, e, nd, 22.0, WHITE, bent, c_, solid=True)
        m.climb(a + (b - a) * 0.14 + unit(np.cross(ax, UP)) * 1.95, unit(np.cross(ax, UP)), vec(ax[0], 0, ax[2]), 2.6, 1.7, "ivy")
        m.spot("log", a + (b - a) * 0.62 - UP * 0.6)
        # The standing stones, older than everything: a ring round the arena, two great ones on the road.
        for k in range(17):
            q = TAU * k / 17 + 0.12
            r = 29.0 + rng.uniform(-0.8, 0.8)
            x, z = np.cos(q) * r, np.sin(q) * r
            if abs(z + 6 + (0.43 if x > 0 else 0.3) * x) < 4.5:
                continue                                    # the road goes through
            h = rng.uniform(3.2, 5.6)
            fallen = k in (4, 11)
            m.monolith(vec(x, g(x, z), z), h, h * rng.uniform(0.36, 0.5), h * rng.uniform(0.2, 0.28), -q + np.pi / 2 + rng.uniform(-0.2, 0.2), (1.35 if fallen else rng.uniform(-0.12, 0.12), rng.uniform(-0.1, 0.1)), ROCK, 0, seed=k + 3)
        for s_ in (-1, 1):
            x, z = 24.6 + s_ * 1.7, -16.6 + s_ * 4.0
            m.monolith(vec(x, g(x, z), z), 7.4, 2.4, 1.3, 0.45, (0.05 * s_, 0.03), ROCK, 0, seed=40 + s_)
        m.monolith(vec(0, g(0, 25), 25.0), 8.6, 3.0, 1.5, 0.1, (0.04, 0.03), ROCK, 0, seed=77)
        x, z = -24.5, 13.0
        for s_ in (-1, 1):                                  # a dolmen: roof of the shepherds in the rain
            m.monolith(vec(x + s_ * 1.25, g(x, z), z), 1.9, 2.6, 0.55, np.pi / 2 + s_ * 0.06, (0, 0), ROCK, 0, seed=50 + s_)
        m.monolith(vec(x, g(x, z), z - 1.5), 1.8, 2.0, 0.5, 0.05, (0, 0), ROCK, 0, seed=53)
        P = vec(x - 2.1, g(x, z) + 2.12, z + 0.1)
        m.monolith(P, 4.2, 3.6, 0.72, np.pi / 2, (0, np.pi / 2 - 0.05), ROCK, 0, seed=54, sink=0.0, rough=0.1)
        m.spot("dolmen", vec(x, g(x, z) + 0.05, z + 0.3))
    for p, hx, hz in ((a + (b - a) * 0.3 + UP * 1.85, 2.0, 0.6), (a + (b - a) * 0.5 + UP * 1.7, 1.6, 0.5)):
        m.garden(p, hx, hz, 0.6)
    for kind, (x, z) in (("herb", (-14.0, 30.0)), ("herb", (20.0, 12.0)), ("herb", (-36.0, 4.0)), ("honey", (0.0, 27.2)), ("copper", (24.0, -35.0)), ("mushroom", (-24.5, 13.6))):
        m.pick(kind, x, g(x, z), z)
    m.foot(-32.6, -33.6, 7.2, 7.2)
    m.foot(29.4, -35.6, 7.2, 7.2)
    m.finish(out, "lande", rays=28, ground=True)

    # The rotor turns: its own model, around its axis (+x towards the wind).
    m = Works(96)
    with m.steel():
        m.lathe(vec(-0.55, 0, 0), [(1.02, 0), (1.08, 0.8), (0.95, 1.5), (0.55, 2.1), (0.001, 2.35)], PAINT, WHITE, 28, axis=X)
        for k in range(3):
            q = TAU * k / 3
            e = UP * np.cos(q) + Z * np.sin(q)
            blade(m, vec(0.3, 0, 0) + e * 0.75, e, np.cross(X, e), 22.0, WHITE, 0.0, 1.0)
            m.lathe(vec(0.3, 0, 0) + e * 0.8, [(0.56, 0), (0.56, 0.25), (0.46, 0.3)], CAST, 0, 18, axis=e)
    m.finish(out, "eolienne_rotor", rays=16, cell=0)

    m = Works(97)
    with m.steel():
        m.lathe(c, [(2.15, 0), (1.3, top)], PAINT, WHITE, 10)
        m.box(c + UP * HUB - d * 1.2, (7.6, 2.9, 3.1), PAINT, WHITE, x=d)
        for k, q in enumerate((0.5, 0.5 + TAU / 3, 0.5 + 2 * TAU / 3)):
            e = UP * np.cos(q) + np.cross(UP, d) * np.sin(q)
            h_ = c + UP * HUB + d * 3.2
            m.bar(h_, h_ + e * 13, 1.6, 0.35, PAINT, WHITE, up=d)
            m.bar(h_ + e * 13, h_ + e * 22.5, 0.8, 0.2, PAINT, WHITE, up=d)
        m.lathe(c2, [(2.15, 0), (1.9, H2 - 2)], PAINT, WHITE, 8)
    m.finish(out, "lande_loin", rays=8, ground=True, cell=0)


MODELS = {"bergerie": bergerie, "lande": lande}

if __name__ == "__main__":
    run(MODELS)
