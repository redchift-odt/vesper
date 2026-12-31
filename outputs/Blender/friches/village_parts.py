"""Pieces shared by the whole village, drawn by the game as instances: windows, shutters, lanterns, painted
signs, window boxes, washing, boats, vegetables, tiles.   python village_parts.py models <raw> [name ...]
"""
import math
import sys

import numpy as np
from shapely.geometry import Polygon

import village_kit as V
from ruinlib import UP, rot, unit, vec
from village_kit import *  # noqa: F401,F403
from village_kit import TAU, Town, arch_of, main, opening


def tuile(out):
    """One scale tile: x across, y out of the roof, z down the slope. Origin at its hidden top edge."""
    m = Town(1)
    w, l, t = 0.224, 0.34, 0.017
    q = np.linspace(0, math.pi, 6)
    edge = [(-w / 2, 0.0), *[(-math.cos(a) * w / 2, l - 0.105 + math.sin(a) * 0.105) for a in q], (w / 2, 0.0)]
    P = np.array([[x, t + 0.004 * math.cos(x / w * math.pi), z] for x, z in edge])
    n = np.array([unit(vec(x * 1.1, 1, max(0.0, z - 0.25) * 2.0)) for x, z in edge])
    uv = np.array([[x / w + 0.5, -z / l] for x, z in edge])
    k = len(edge)
    m.add(P, n, uv, V.LIME, [[0, i, i + 1] for i in range(1, k - 1)], 0.5, 0, tan=vec(1, 0, 0))
    for i in range(1, k - 2):
        a, b = P[i], P[i + 1]
        d = unit(np.cross(UP, b - a))
        d = d if d @ (a + b - 2 * vec(0, 0, l / 2)) > 0 else -d
        c = [a, b, b - UP * t * 1.3, a - UP * t * 1.3]
        m.add(c, d, [uv[i], uv[i + 1], uv[i + 1], uv[i]], V.LIME, [[0, 1, 2], [0, 2, 3]], 0.5, 0, tan=b - a)
    m.finish(out, "tuile", 4, False)


def frame_leaf(m, x0, x1, y0, y1, cols, rows, z=0.0, tint=V.OWN, bar=0.05, thin=0.022, top=None):
    """Glazed leaf; `top(x)` bends its head under an arch."""
    top = top or (lambda x: y1)
    for x in (x0 + bar / 2, x1 - bar / 2):
        m.beam((x, y0, z), (x, top(x), z), bar, 0.045, tint, V.PAINT, up=vec(0, 0, 1), bevel=0.008, jitter=0)
    m.beam((x0, y0 + bar * 0.7, z), (x1, y0 + bar * 0.7, z), bar * 1.4, 0.045, tint, V.PAINT, up=vec(0, 0, 1), bevel=0.008, jitter=0)
    xs = np.linspace(x0 + bar / 2, x1 - bar / 2, 5)
    for a, b in zip(xs[:-1], xs[1:]):
        m.beam((a, top(a) - bar / 2, z), (b, top(b) - bar / 2, z), bar, 0.045, tint, V.PAINT, up=vec(0, 0, 1), bevel=0.006, jitter=0, plain=True)
    for i in range(1, cols):
        x = x0 + (x1 - x0) * i / cols
        m.beam((x, y0, z), (x, top(x) - bar / 2, z), thin, 0.035, tint, V.PAINT, up=vec(0, 0, 1), bevel=0.004, jitter=0, plain=True)
    for i in range(1, rows):
        y = y0 + (y1 - y0) * i / rows
        m.beam((x0, y, z), (x1, y, z), thin, 0.035, tint, V.PAINT, up=vec(0, 0, 1), bevel=0.004, jitter=0, plain=True)


def pane(m, outline, z=-0.012, surf="pane"):
    """Glass seen from the front; UV in metres from the middle of the sill (the painted room behind reads them)."""
    q = np.array(Polygon(outline).exterior.coords)[:-1]
    if Polygon(outline).exterior.is_ccw is False:
        q = q[::-1]
    c = q.mean(0)
    p = np.concatenate([[c], q])
    n = len(q)
    m.add(np.stack([p[:, 0], p[:, 1], np.full(n + 1, z)], 1), vec(0, 0, 1), p, 0, [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)], 0.5, 0, tan=vec(1, 0, 0), surf=surf)


def casement(name, w, h, leaves, cols, rows, arch=0.0):
    def make(out):
        m = Town(len(name) + int(w * 100))
        c, r, a = arch_of(w, arch) if arch else (0, 0, 0)
        head = (lambda x: h - (r - c) - c + math.sqrt(max(0.0, r * r - x * x))) if arch else (lambda x: h)
        # Fixed frame, then the leaves.
        for s in (-1, 1):
            m.beam((s * (w / 2 - 0.03), 0, 0.01), (s * (w / 2 - 0.03), head(w / 2 - 0.03), 0.01), 0.06, 0.10, V.OWN, V.PAINT, up=vec(0, 0, 1), jitter=0)
        xs = np.linspace(-w / 2, w / 2, 9 if arch else 2)
        for p, q in zip(xs[:-1], xs[1:]):
            m.beam((p, head(p) - 0.03, 0.01), (q, head(q) - 0.03, 0.01), 0.06, 0.10, V.OWN, V.PAINT, up=vec(0, 0, 1), jitter=0)
        m.beam((-w / 2, 0.03, 0.03), (w / 2, 0.03, 0.03), 0.06, 0.16, V.OWN, V.PAINT, up=vec(0, 0, 1), jitter=0)
        step = (w - 0.12) / leaves
        for i in range(leaves):
            x0 = -w / 2 + 0.06 + step * i
            frame_leaf(m, x0 + 0.004, x0 + step - 0.004, 0.06, h - 0.06, cols, rows, 0.005, top=lambda x: head(x) - 0.06)
        for i in range(1, leaves):
            x = -w / 2 + 0.06 + step * i
            m.turned((x + 0.05, h * 0.45, 0.03), [(0.012, 0), (0.012, 0.03), (0.022, 0.045), (0.001, 0.06)], V.BRASS, V.METAL, 6, axis=vec(0, 0, 1))
        pane(m, opening(0, 0.05, w - 0.1, h - 0.1, arch).exterior.coords[:-1])
        m.finish(out, name, 32, False)
    return make


def oculus(out):
    """Round window, eight spokes: the eyes of the houses. Origin at its centre."""
    m = Town(4)
    r = 0.44
    q = np.linspace(0, TAU, 21)
    for a, b in zip(q[:-1], q[1:]):
        for rr, w, d, t in ((r + 0.07, 0.15, 0.13, V.UMBER), (r - 0.02, 0.05, 0.10, V.OWN)):
            P = [(math.cos(t2) * k, math.sin(t2) * k, z) for t2 in (a, b) for k in (rr - w / 2, rr + w / 2) for z in (-d / 2, d / 2)]
            m.hexa(P, V.OAK if t == V.UMBER else V.PAINT, t, 0.010, 0)
    for k in range(8):
        a = k * TAU / 8
        m.beam((math.cos(a) * 0.12, math.sin(a) * 0.12, 0), (math.cos(a) * r, math.sin(a) * r, 0), 0.028, 0.04, V.OWN, V.PAINT, up=vec(0, 0, 1), bevel=0.005, jitter=0)
    for a, b in zip(q[:-1], q[1:]):
        m.beam((math.cos(a) * 0.13, math.sin(a) * 0.13, 0), (math.cos(b) * 0.13, math.sin(b) * 0.13, 0), 0.03, 0.045, V.BRASS, V.METAL, up=vec(0, 0, 1), bevel=0.005, jitter=0)
    pane(m, [(math.cos(t) * r, math.sin(t) * r) for t in q[:-1]])
    m.finish(out, "oculus", 32, False)


def volet(out):
    """Shutter leaf, hinged side at x = 0, 0.50 x 1.35, with a crescent cut in the boards."""
    m = Town(5)
    w, h = 0.50, 1.36
    n = 4
    for i in range(n):
        m.cube((w * (i + 0.5) / n, h / 2, 0), (w / n - 0.006, h, 0.032), V.PAINT, V.OWN, bevel=0.007, jitter=0.002, grain=1)
    for y in (0.17, h - 0.17):
        m.cube((w / 2, y, 0.026), (w - 0.03, 0.10, 0.026), V.PAINT, V.OWN, bevel=0.007, grain=0)
        m.cube((w * 0.38, y, 0.043), (w * 0.72, 0.034, 0.010), V.METAL, V.IRON, bevel=0.003, grain=0)
    m.beam((0.05, 0.24, 0.026), (w - 0.05, h - 0.24, 0.026), 0.09, 0.024, V.OWN, V.PAINT, up=vec(0, 0, 1), bevel=0.006)
    t = np.linspace(0.6, TAU - 0.6, 12)
    o = np.stack([0.062 * np.cos(t), 0.062 * np.sin(t)], 1)
    q = np.linspace(TAU - 1.05, 1.05, 9)
    inner = np.stack([0.026 + 0.050 * np.cos(q), 0.050 * np.sin(q)], 1)
    moon = np.concatenate([o, inner]) + [w / 2, h * 0.70]
    import mapbox_earcut as earcut
    tri = earcut.triangulate_float64(moon, np.array([len(moon)], np.uint32)).reshape(-1, 3)
    for z, s in ((0.0172, 1), (-0.0172, -1)):
        p = np.column_stack([moon, np.full(len(moon), z)])
        a, b = moon[tri[0][1]] - moon[tri[0][0]], moon[tri[0][2]] - moon[tri[0][0]]
        k = tri if (a[0] * b[1] - a[1] * b[0]) * s > 0 else tri[:, ::-1]
        m.add(p, vec(0, 0, s), moon, V.METAL, k, 0.5, V.SOOT)
    m.finish(out, "volet", 32, False)


def lanterne(out):
    """Six-sided lantern hanging from its ring (origin). The glass carries a flame."""
    m = Town(6)
    r0, r1, y0, y1 = 0.105, 0.145, -0.46, -0.17
    q = np.arange(6) * TAU / 6 + TAU / 12
    ring = lambda r, y: np.stack([np.cos(q) * r, np.full(6, y), np.sin(q) * r], 1)
    lo, hi = ring(r0, y0), ring(r1, y1)
    for i in range(6):
        j = (i + 1) % 6
        m.beam(lo[i], hi[i], 0.018, 0.018, V.BRASS, V.METAL, bevel=0.004, jitter=0)
        m.beam(lo[i], lo[j], 0.026, 0.022, V.BRASS, V.METAL, bevel=0.004, jitter=0)
        m.beam(hi[i], hi[j], 0.030, 0.026, V.BRASS, V.METAL, bevel=0.004, jitter=0)
        n = unit(np.cross(lo[j] - lo[i], hi[i] - lo[i]))
        n = n if n @ lo[i] > 0 else -n
        P = [lo[i], lo[j], hi[j], hi[i]]
        if np.cross(P[1] - P[0], P[2] - P[0]) @ n < 0:
            P = [lo[j], lo[i], hi[i], hi[j]]
        m.add(np.array(P) * [0.97, 1, 0.97], n, [[0, 0], [1, 0], [1, 1], [0, 1]], 0, [[0, 1, 2], [0, 2, 3]], surf="pane")
        top = vec(0, y1 + 0.11, 0)
        k = ring(r1 * 1.22, y1 + 0.005)
        u = unit(np.cross(k[j] - k[i], top - k[i]))
        u = u if u[1] > 0 else -u
        T = [k[i], k[j], top]
        if np.cross(T[1] - T[0], T[2] - T[0]) @ u < 0:
            T = [k[j], k[i], top]
        m.add(T, u, [[0, 0], [0.14, 0], [0.07, 0.16]], V.METAL, [[0, 1, 2]], 0.4, V.COPPER)
        m.add(T[::-1], -u, [[0, 0], [0.14, 0], [0.07, 0.16]], V.METAL, [[0, 1, 2]], 0.4, V.SOOT)
    m.turned((0, y1 + 0.09, 0), [(0.05, 0), (0.035, 0.02), (0.02, 0.04), (0.03, 0.055), (0.012, 0.075)], V.BRASS, V.METAL, 8)
    m.turned((0, y0 - 0.05, 0), [(0.002, 0), (0.024, 0.02), (0.05, 0.04), (0.11, 0.05)], V.BRASS, V.METAL, 8)
    t = np.linspace(0, TAU, 9)
    m.tube(np.stack([np.cos(t) * 0.03, np.sin(t) * 0.03 - 0.03, 0 * t], 1), 0.006, V.IRON, sides=4)
    m.finish(out, "lanterne", 24, False)


def lampion(out):
    """Small blown-glass globe of the garlands, in a net of rope. Origin at its knot."""
    m = Town(7)
    prof = [(0.03, -0.045), (0.075, -0.07), (0.108, -0.125), (0.112, -0.17), (0.085, -0.225), (0.03, -0.255), (0.001, -0.26)]
    m.lathe((0, 0, 0), prof[::-1], 0, 0, 10)
    globe = m.parts["wall"].pop()
    globe["uv"] = np.stack([np.tile(np.linspace(0, 1, 11), len(prof)), np.repeat(np.linspace(0, 1, len(prof)), 11)], 1)
    m.parts["pane"].append(globe)
    m.turned((0, -0.05, 0), [(0.05, -0.012), (0.04, 0.005), (0.018, 0.02), (0.012, 0.05)], V.BRASS, V.METAL, 8)
    for k in range(5):
        a = k * TAU / 5
        m.tube([(math.cos(a) * (r + 0.004), y, math.sin(a) * (r + 0.004)) for r, y in prof], 0.0035, V.UMBER, V.OAK, 3)
    m.turned((0, -0.30, 0), [(0.001, 0), (0.012, 0.012), (0.010, 0.03), (0.02, 0.045)], V.BRASS, V.METAL, 6)
    m.finish(out, "lampion", 16, False)


def enseigne(cell):
    def make(out):
        """Swinging board, round-shouldered, painted on both faces; hangs in the plane x = 0."""
        m = Town(30 + cell)
        s, y = 0.80, -0.56
        shape = [(-0.42, -0.42), (0.42, -0.42), (0.46, -0.30), (0.46, 0.30), (0.36, 0.44), (0.12, 0.46), (0, 0.52), (-0.12, 0.46), (-0.36, 0.44), (-0.46, 0.30), (-0.46, -0.30)]
        g = Polygon([(a * s / 0.84, b * s / 0.84) for a, b in shape])
        m.wall(g, (0.022, y, 0), (0, 0, -1), UP, 0.044, (V.OAK, V.UMBER), (V.OAK, V.UMBER), solid=False, inner="wall", grid=9)
        for n in (1, -1):
            m.card((n * 0.0245, y - 0.005, 0), s * 0.93, s * 0.93, (n, 0, 0), (cell % 4 * 2, cell // 4 * 2, 2, 2))
        for z in (-0.28, 0.28):
            t = np.linspace(0, 1, 5)
            m.tube(np.stack([0 * t, -0.16 + 0.17 * t, z + 0 * t], 1), 0.007, V.IRON, sides=4)
        for a, b in zip(shape, shape[1:] + shape[:1]):
            k = s / 0.84
            m.beam((0, y + a[1] * k, -a[0] * k), (0, y + b[1] * k, -b[0] * k), 0.03, 0.058, V.COPPER, V.METAL, up=vec(1, 0, 0), bevel=0.006, jitter=0)
        m.finish(out, "enseigne_%02d" % cell, 24, False)
    return make


BLOOMS = {"a": ((V.MADDER, V.ORANGE), V.LEAFY), "b": ((V.PLUM, V.ASHBLUE, V.CHALK), V.FIR), "c": ((V.IVORY, V.ROSE, V.SAFFRON), V.LEAFY)}


def bouquet(m, c, half, high, count, blooms, leaf, tints, trailing=0.0, size=0.07):
    """Mound of leaves and flowers over an oval bed: c centre, half = (x, z)."""
    r = m.rng
    a, q = r.uniform(0, TAU, count), np.sqrt(r.random(count))
    x, z = np.cos(a) * q * half[0], np.sin(a) * q * half[1]
    y = high * (1 - q ** 2) * r.uniform(0.35, 1.0, count)
    p = np.stack([x, y, z], 1) + c
    n = np.stack([x / half[0] * 0.8, 0.8 + 0 * x, z / half[1] * 0.8], 1) + r.normal(0, 0.35, (count, 3))
    m.leaves(p, n, np.where(r.random(count) < 0.7, leaf, V.LEAFY), size, 0.35)
    if trailing:
        k = count // 2
        x = r.uniform(-half[0], half[0], k)
        d = r.random(k) ** 1.4 * trailing * (0.6 + 0.4 * np.sin(x * 9))
        p = np.stack([x, 0.02 - d, half[1] * (0.95 + 0.25 * r.random(k)) + 0 * x], 1) + c
        m.leaves(p, np.stack([0.2 * r.normal(size=k), 0.35 + 0 * x, 1 + 0 * x], 1), leaf, size * 0.9, 0.6)
    b = blooms
    a, q = r.uniform(0, TAU, b), np.sqrt(r.random(b))
    p = np.stack([np.cos(a) * q * half[0], high * (1.02 - 0.7 * q ** 2), np.sin(a) * q * half[1]], 1) + c
    n = np.stack([np.cos(a) * q, 0.9 + 0 * q, np.sin(a) * q + 0.35], 1)
    def head(o, d, tint):
        """A round head of small florets, as geraniums and phlox carry them."""
        d = unit(d)
        u = unit(np.cross(d, vec(0.3, 0.2, 0.9)))
        w = np.cross(d, u)
        big = r.uniform(0.75, 1.15)
        for k in range(7):
            t, q = k * 2.399, 0.0 if k == 0 else 0.030 + 0.006 * (k % 3)
            e = (u * math.cos(t) + w * math.sin(t)) * q * big
            m.flowers([o + e + d * (0.018 - q * 0.45) * big], [d + e * 22], tint, 0.0205 * big, 5, 0.4)
    for i in range(b):
        head(p[i], n[i], tints[i % len(tints)])
    if trailing:
        k = max(3, b // 3)
        x = r.uniform(-half[0], half[0], k)
        p = np.stack([x, -r.random(k) * trailing * 0.7, half[1] * 1.2 + 0 * x], 1) + c
        for q in p:
            head(q, vec(0, 0.3, 1), tints[0])


def jardiniere(kind):
    def make(out):
        """Window box, 1.0 m wide, back at z = 0; the flowers fall over its front."""
        m = Town(50 + ord(kind))
        w, h, d = 1.0, 0.20, 0.22
        for y in (0.05, 0.145):
            m.cube((0, y, d), (w, 0.092, 0.022), V.PAINT, V.OWN, bevel=0.006, grain=0)
        for s in (-1, 1):
            m.cube((s * (w / 2 - 0.011), h / 2, d / 2), (0.022, h, d), V.PAINT, V.OWN, bevel=0.006, grain=1)
            m.beam((s * 0.34, -0.17, 0.0), (s * 0.34, -0.012, d), 0.03, 0.03, V.IRON, V.METAL, bevel=0.005, jitter=0)
        m.cube((0, 0.15, d / 2), (w - 0.04, 0.02, d - 0.03), V.LEATHER, V.UMBER, bevel=0)
        tints, leaf = BLOOMS[kind]
        bouquet(m, vec(0, 0.16, d * 0.62), (w * 0.52, 0.16), 0.22, 210, 17, leaf, tints, 0.42 if kind != "b" else 0.25, 0.052)
        m.finish(out, "jardiniere_" + kind, 24, False)
    return make


def pot(kind):
    def make(out):
        """Clay pot on the quay: a box ball, a lavender, a small lemon tree."""
        m = Town(70 + ord(kind))
        r = m.rng
        k = {"a": 1.0, "b": 0.9, "c": 1.35}[kind]
        m.turned((0, 0, 0), [(0.13 * k, 0), (0.15 * k, 0.02), (0.195 * k, 0.26 * k), (0.225 * k, 0.28 * k), (0.225 * k, 0.33 * k), (0.195 * k, 0.33 * k), (0.18 * k, 0.28 * k), (0.001, 0.28 * k)], V.CLAY, V.LIME, 18)
        top = 0.30 * k
        if kind == "a":
            n = unit(r.normal(size=(420, 3)))
            m.leaves(n * vec(0.30, 0.30, 0.30) * r.uniform(0.86, 1.03, (420, 1)) + vec(0, top + 0.27, 0), n, V.FIR, 0.05, 0.12)
        elif kind == "b":
            for i in range(46):
                a, q = r.uniform(0, TAU), math.sqrt(r.random())
                d = unit(vec(math.cos(a) * q * 0.55, 1, math.sin(a) * q * 0.55))
                b = vec(math.cos(a) * q * 0.14, top, math.sin(a) * q * 0.14)
                l = r.uniform(0.38, 0.56)
                m.leaves([b + d * l * t for t in (0.15, 0.3, 0.45, 0.6)], [unit(vec(math.cos(a + t), 0.4, math.sin(a + t))) for t in range(4)], V.CELADON, 0.10, 0.4, slim=0.16)
                p = [b + d * l * t for t in np.linspace(0.68, 1.0, 7)]
                m.leaves(p, r.normal(size=(7, 3)) + UP, V.PLUM, 0.035, 0.7, slim=0.8)
        else:
            m.log((0, top - 0.05, 0), (0.04, top + 0.62, 0.02), 0.026, V.OAK, V.UMBER, 7, 0.08, False)
            c = vec(0.04, top + 0.95, 0.02)
            for i in range(9):
                a = i * TAU / 9
                m.tube([c - UP * 0.4, c + vec(math.cos(a) * 0.17, -0.12, math.sin(a) * 0.17), c + vec(math.cos(a) * 0.32, 0.05 + 0.1 * (i % 3), math.sin(a) * 0.32)], 0.010, V.UMBER, V.OAK, 4, 0.4)
            n = unit(r.normal(size=(620, 3)))
            m.leaves(c + n * vec(0.46, 0.40, 0.46) * r.uniform(0.62, 1.04, (620, 1)), n + UP * 0.3, np.where(r.random(620) < 0.6, V.FIR, V.LEAFY), 0.085, 0.35)
            for i in range(17):
                q = c + unit(r.normal(size=3) + vec(0, -0.2, 0)) * vec(0.46, 0.40, 0.46)
                fruit(m, q, 0.040, V.SAFFRON)
        m.finish(out, "pot_" + kind, 24)
    return make


def fruit(m, c, r, tint, long=1.15):
    q = np.linspace(0, math.pi, 6)
    m.lathe(np.asarray(c, float) - UP * r * long, [(max(0.0005, r * math.sin(t)), r * long * (1 - math.cos(t))) for t in q], 10, tint, 8)
    m.parts["leaf"].append({**m.parts[m.target].pop()})


def bucher(out):
    """Winter logs stacked between two posts under a small tiled roof: 1.9 m wide, back at z = 0."""
    m = Town(8)
    r = m.rng
    for s in (-1, 1):
        for z in (0.06, 0.62):
            m.beam((s * 0.95, -0.4, z), (s * 0.95, 1.62 - 0.35 * (z > 0.3), z), 0.10, 0.10, V.UMBER)
    y = 0.10
    row = 0
    while y < 1.02:
        x = -0.84 + (row % 2) * 0.07
        big = 0
        while x < 0.84:
            q = r.uniform(0.055, 0.085)
            m.log((x + q, y + q * 0.7, 0.03 + r.uniform(0, 0.05)), (x + q, y + q * 0.7, 0.60 + r.uniform(-0.03, 0.06)), q, V.OAK, V.UMBER if r.random() < 0.6 else V.HONEY, 7, 0.0, False, 1.0)
            x += 2 * q
            big = max(big, q)
        y += big * 1.62
        row += 1
    m.slope((0, 1.26, 0.30), (1, 0, 0), 2.2, (0, 0, 1), [(0.55, 0.0), (0, 0.24), (-0.36, 0.40)], (V.RUST, V.CLAY), rafters=False, solid=False, thick=0.04)
    m.collide_box(vec(0, 0.75, 0.33), vec(1, 0, 0), UP, vec(0, 0, 1), vec(1.0, 0.85, 0.34))
    m.finish(out, "bucher", 40)


def linge(kind):
    def make(out):
        """Washing on a line of 5 m along x, tied at y = 0 at both ends; one wind for all."""
        m = Town(80 + ord(kind))
        r = m.rng
        L, sag = 5.0, 0.22
        line = lambda x: -sag * (1 - (2 * x / L) ** 2)
        m.tube([(x, line(x), 0) for x in np.linspace(-L / 2, L / 2, 15)], 0.006, V.FLAX, V.LINEN, 4)
        x = -L / 2 + 0.45
        things = [("drap", 1.1, 1.15, V.CHALK), ("chemise", 0.62, 0.72, V.ASHBLUE), ("torchon", 0.42, 0.55, V.SAFFRON), ("drap", 0.95, 0.85, V.ROSE), ("torchon", 0.40, 0.5, V.CHALK)] if kind == "a" else \
                 [("chemise", 0.66, 0.78, V.CHALK), ("kilim", 0.95, 1.25, V.RAW), ("torchon", 0.42, 0.5, V.CELADON), ("chemise", 0.56, 0.66, V.OCHRE), ("drap", 0.95, 1.05, V.FLAX)]
        for what, w, h, tint in things:
            nx, ny = 9, 9
            P = np.zeros((nx, ny, 3))
            ph = r.uniform(0, 6)
            for i in range(nx):
                for j in range(ny):
                    u, v = i / (nx - 1), j / (ny - 1)
                    X = x + w * u
                    if what == "chemise" and v > 0.32:
                        X = x + w * (0.17 + 0.66 * u)
                    P[i, j] = (X, line(x + w * u) - h * v * (1.0 if what != "chemise" or 0.15 < u < 0.85 or v < 0.4 else 0.98), 0.05 * math.sin(u * 7 + ph) * v + 0.03 * math.sin(v * 5 + ph))
            wind = np.linspace(0.05, 0.95, ny)[None, :] * np.ones((nx, 1))
            uv = None
            if what == "kilim":
                uv = np.stack(np.meshgrid(np.linspace(0, 0.6, nx), np.linspace(0, 1, ny), indexing="ij"), -1)
            m.sheet(P, V.KILIM if what == "kilim" else V.LINEN, tint, wind, uv)
            if what == "chemise":
                for s in (0, 1):
                    q = np.zeros((4, 5, 3))
                    for i in range(4):
                        for j in range(5):
                            q[i, j] = (x + w * (s + (0.17 - 0.30 * j / 4) * (1 if s == 0 else -1)) + 0.0, line(x + w * s) - 0.03 - (0.10 + 0.05 * i) * j / 1.6 - 0.05 * i, 0.03 * math.sin(i + ph))
                    m.sheet(q, V.LINEN, tint, 0.6)
            for u in (0.08, 0.92):
                m.cube((x + w * u, line(x + w * u) - 0.005, 0), (0.014, 0.075, 0.018), V.OAK, V.HONEY, bevel=0.002)
            x += w + r.uniform(0.08, 0.16)
        m.finish(out, "linge_" + kind, 16, False)
    return make


def barque(out):
    """Clinker boat of the canal, 4.2 m, along z; the waterline is y = 0. Painted band in OWN."""
    m = Town(9)
    n, L, B, D = 15, 4.2, 0.66, 0.52
    t = np.linspace(-1, 1, n)
    half = lambda s: B * (1 - abs(s) ** 2.6) ** 0.62 * (1.0 if s < 0 else 1.0)
    sheer = lambda s: 0.30 + 0.24 * s * s + 0.10 * max(0.0, s) ** 3
    keel = lambda s: -0.20 + 0.42 * abs(s) ** 4
    planks = 5

    def hull(s, v, off=0.0):
        k = v ** 0.72
        return vec((half(s) - off) * math.sin(k * math.pi / 2) ** 0.85, keel(s) + (sheer(s) - keel(s)) * (1 - math.cos(k * math.pi / 2)) ** 1.05, s * L / 2)
    for side in (-1, 1):
        for p in range(planks):
            v0, v1 = p / planks, (p + 1) / planks + 0.035
            tint, layer = (V.OWN, V.PAINT) if p == planks - 1 else ((V.CHALK, V.PAINT) if p == planks - 2 else (V.UMBER, V.OAK))
            A = np.array([[hull(s, min(v0, 1)) * [side, 1, 1] + vec(side * 0.012, 0, 0) for s in t], [hull(s, min(v1, 1)) * [side, 1, 1] for s in t]])
            nn = np.zeros_like(A)
            e = unit(np.cross(np.gradient(A[0], axis=0), A[1] - A[0]))
            e = np.where((e[:, :1] * side) < 0, -e, e)
            nn[:] = e
            m._grid(A, nn, layer, tint, 0.3)
            q = np.array([[hull(s, min(v0, 1), 0.035) * [side, 1, 1] for s in t], [hull(s, min(v1, 1), 0.035) * [side, 1, 1] for s in t]])
            m._grid(q, -nn, V.OAK, V.HONEY, 0.3)
        g = [hull(s, 1) * [side, 1, 1] for s in t]
        for a, b in zip(g[:-1], g[1:]):
            m.beam(a, b, 0.055, 0.045, V.HONEY, bevel=0.008, jitter=0)
    for s in np.linspace(-0.8, 0.8, 7):
        for side in (-1, 1):
            q = [hull(s, v, 0.05) * [side, 1, 1] for v in (0.05, 0.3, 0.6, 0.95)]
            for a, b in zip(q[:-1], q[1:]):
                m.beam(a, b, 0.05, 0.035, V.HONEY, bevel=0.005, jitter=0)
    for z in (-1.15, 0.05, 1.2):
        w = half(z / (L / 2)) * 1.9
        m.cube((0, 0.13, z), (w, 0.035, 0.27), V.OAK, V.HONEY, grain=0)
    for z in np.linspace(-1.2, 1.2, 9):
        m.cube((0, -0.09, z), (0.62, 0.02, 0.24), V.OAK, V.SILVER, grain=0)
    for s in (-1, 1):
        m.beam((s * 0.28, 0.18, -1.5), (s * 0.40, 0.25, 0.95), 0.04, 0.04, V.HONEY)
        m.cube((s * 0.42, 0.26, 1.25), (0.12, 0.018, 0.55), V.OAK, V.HONEY, x=unit(vec(1, 0, -0.05 * s)), grain=2)
    m.turned((0, 0.18, 1.95), [(0.035, 0), (0.03, 0.12), (0.05, 0.15), (0.001, 0.19)], V.IRON, V.METAL, 8)
    # Walkable floor and gunwales.
    m.collide_box(vec(0, -0.08, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.45, 0.05, 1.7))
    for s in (-1, 1):
        m.collide_box(vec(s * 0.60, 0.10, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.05, 0.22, 1.5))
    m.finish(out, "barque", 40, False)


def planche(k):
    def make(out):
        """Board of the quays, laid along z; its tone comes with each instance."""
        m = Town(90 + k)
        m.beam((0, 0, -1.40), (0, 0, 1.40 + 0.03 * k), (0.192, 0.188, 0.196)[k], 0.05, V.OWN, V.OAK, bevel=0.008, jitter=0.004)
        m.finish(out, "planche_" + "abc"[k], 32, False)
    return make


def rang(kind):
    def make(out):
        """Two metres of a kitchen garden, along x, on its hump of earth."""
        m = Town(90 + ord(kind))
        r = m.rng
        t = np.linspace(-1, 1, 13)
        A = np.array([[(x, -0.10 + 0.24 * max(0.0, 1 - (z / 0.36) ** 2) + r.uniform(-0.012, 0.012), z) for x in t] for z in (0.38, 0.24, 0.08, -0.08, -0.24, -0.38)])
        n = unit(np.cross(np.gradient(A, axis=1), np.gradient(A, axis=0)))
        n = n * np.sign(n[..., 1:2])
        m._grid(A, n, V.LEATHER, V.UMBER, 1)
        if kind in "ab":          # cabbages, then lettuces
            for i in range(4):
                c = vec(-0.76 + i * 0.5 + r.uniform(-0.04, 0.04), 0.13, r.uniform(-0.03, 0.03))
                tint = (V.CELADON if i % 2 else V.PLUM) if kind == "a" else V.LEAFY
                for ring, (count, spread, lift, size) in enumerate(((9, 0.20, 0.10, 0.25), (8, 0.13, 0.17, 0.21), (6, 0.06, 0.22, 0.15))):
                    a = np.arange(count) * TAU / count + ring * 0.4
                    p = c + np.stack([np.cos(a) * spread * 0.35, 0 * a + lift * 0.35, np.sin(a) * spread * 0.35], 1)
                    for q, b in zip(p, a):
                        d = unit(vec(math.cos(b), 0.35 + ring * 0.55, math.sin(b)))
                        x = unit(np.cross(d, UP))
                        u = np.cross(x, d)
                        s = size * r.uniform(0.85, 1.15)
                        P = [q, q + d * s * 0.5 - x * s * 0.42 + u * s * 0.18, q + d * s * 1.0 - x * s * 0.18 + u * s * 0.10, q + d * s * 1.0 + x * s * 0.18 + u * s * 0.10, q + d * s * 0.5 + x * s * 0.42 + u * s * 0.18, q + d * s * 0.55]
                        N = [u, unit(u + x * 0.5), unit(u + d * 0.4), unit(u + d * 0.4), unit(u - x * 0.5), u]
                        m.add(P, N, [[0.5, 0], [0, 0.5], [0.3, 1], [0.7, 1], [1, 0.5], [0.5, 0.5]], int(r.integers(0, 4)), [[0, 5, 1], [1, 5, 2], [2, 5, 3], [3, 5, 4], [4, 5, 0]], 0.10, tint, tan=x, surf="leaf")
        elif kind == "c":         # beans on canes, with red flowers
            for i in range(5):
                x = -0.8 + i * 0.4
                for s in (-1, 1):
                    m.tube([(x, 0, s * 0.28), (x, 1.75, -s * 0.05)], 0.011, V.HONEY, V.OAK, 5)
                    k = 58
                    q = r.random(k) ** 0.8
                    p = np.stack([x + r.normal(0, 0.07, k), 0.12 + q * 1.62, s * (0.28 - 0.33 * q) + r.normal(0, 0.06, k)], 1)
                    m.leaves(p, np.stack([r.normal(0, 0.6, k), 0.5 + 0 * q, s + r.normal(0, 0.4, k)], 1), V.LEAFY, 0.10, 0.5, slim=0.8)
                    m.flowers(p[:4] + [0, 0.02, s * 0.04], [[0, 0.4, s]] * 4, V.MADDER, 0.026, 4, 0.5)
            m.tube([(-1, 1.70, 0), (1, 1.70, 0)], 0.012, V.HONEY, V.OAK, 5)
        else:                     # simples: sage, yarrow, marigolds
            for i in range(7):
                c = vec(-0.86 + i * 0.29, 0.11, r.uniform(-0.05, 0.05))
                tint, bloom = ((V.CELADON, V.PLUM), (V.LEAFY, V.ORANGE), (V.FIR, V.IVORY))[i % 3]
                bouquet(m, c, (0.15, 0.17), 0.30 + 0.12 * (i % 2), 46, 7, tint, (bloom,), 0, 0.075)
        m.finish(out, "rang_" + kind, 24, False)
    return make


def glycine(out):
    """Wisteria: a square metre of leaves with long mauve clusters, hung from y = 0, against z = 0."""
    m = Town(10)
    r = m.rng
    k = 190
    x = r.uniform(-0.6, 0.6, k)
    y = -r.random(k) ** 1.5 * 0.55 + 0.10
    z = 0.10 + r.uniform(0, 0.30, k)
    m.leaves(np.stack([x, y, z], 1), np.stack([r.normal(0, 0.5, k), 0.7 + 0 * x, 0.7 + 0 * x], 1), np.where(r.random(k) < 0.7, V.LEAFY, V.FIR), 0.13, 0.5, slim=0.42)
    for i in range(9):
        c = vec(-0.52 + i * 0.13 + r.uniform(-0.04, 0.04), -0.10 - 0.10 * r.random(), 0.16 + 0.2 * r.random())
        l = r.uniform(0.32, 0.62)
        n = 46
        t = r.random(n)
        a = r.uniform(0, TAU, n)
        w = 0.062 * (1 - t) ** 0.7 + 0.008
        p = c + np.stack([np.cos(a) * w, -t * l, np.sin(a) * w], 1)
        m.leaves(p, np.stack([np.cos(a), 0.1 + 0 * a, np.sin(a)], 1), np.where(t > 0.75, V.PLUM, np.where(r.random(n) < 0.5, V.ASHBLUE, V.PLUM)), 0.045, 0.9, slim=0.85)
        # petals, not leaves: the shader brightens their edge
        m.parts["leaf"][-1]["layer"][:] = 8
    m.tube([(-0.7, 0.05, 0.12), (-0.3, 0.10, 0.16), (0.2, 0.04, 0.10), (0.7, 0.09, 0.14)], 0.018, V.UMBER, V.OAK, 6)
    m.finish(out, "glycine", 24, False)


def rosier(out):
    """Climbing roses on a wall: 1.2 m wide, 1.8 m high, root at the origin, wall at z = 0."""
    m = Town(11)
    r = m.rng
    for i in range(5):
        x = (i - 2) * 0.09
        pts = [(x, 0, 0.09)]
        for s in range(6):
            pts.append((pts[-1][0] + (i - 2) * 0.035 + r.uniform(-0.05, 0.05), pts[-1][1] + 0.29, 0.05 + r.uniform(0, 0.04)))
        m.tube(pts, 0.013, V.UMBER, V.OAK, 5, 0.35)
    k = 330
    y = 0.15 + r.random(k) ** 0.7 * 1.70
    x = r.normal(0, 0.16 + 0.17 * np.minimum(1, y), k)
    m.leaves(np.stack([x, y, 0.05 + r.random(k) * 0.14], 1), np.stack([r.normal(0, 0.5, k), 0.45 + 0 * x, 1 + 0 * x], 1), np.where(r.random(k) < 0.6, V.FIR, V.LEAFY), 0.075, 0.25, slim=0.7)
    for i in range(24):
        y = 0.4 + r.random() * 1.4
        p = vec(r.normal(0, 0.15 + 0.16 * min(1, y)), y, 0.17 + r.random() * 0.04)
        d = vec(r.normal(0, 0.3), 0.3, 1)
        for s, k in ((0.055, 6), (0.036, 5), (0.02, 4)):
            m.flowers([p], [d], V.ROSE if i % 4 else V.IVORY, s, k, 0.25, V.ROSE)
            p = p + unit(d) * 0.008
    m.finish(out, "rosier", 24, False)


def enclume(out):
    """Anvil on its oak block, top at 0.86 m, horn towards +x."""
    m = Town(13)
    m.log((0, -0.05, 0), (0, 0.50, 0), 0.27, V.OAK, V.UMBER, 14, 0.0, True, 0.97)
    for y in (0.10, 0.40):
        m.turned((0, y, 0), [(0.268, 0), (0.279, 0.004), (0.279, 0.045), (0.268, 0.049)], V.IRON, V.METAL, 20)
    lay = [(0.17, 0.115, 0.50), (0.17, 0.115, 0.555), (0.085, 0.060, 0.60), (0.080, 0.055, 0.69), (0.20, 0.075, 0.755), (0.215, 0.078, 0.86)]
    for (x0, z0, y0), (x1, z1, y1) in zip(lay[:-1], lay[1:]):
        m.hexa([(sx * (x0 if y == y0 else x1), y, sz * (z0 if y == y0 else z1)) for sx in (-1, 1) for sz in (-1, 1) for y in (y0, y1)], V.METAL, V.IRON, 0.010)
    m.cube((0, 0.862, 0), (0.42, 0.012, 0.15), V.METAL, V.SILVER, bevel=0.004)
    m.turned((0.20, 0.815, 0), [(0.062, 0), (0.060, 0.05), (0.045, 0.15), (0.022, 0.24), (0.004, 0.285)], V.IRON, V.METAL, 14, axis=vec(1, 0.10, 0))
    m.finish(out, "enclume", 32)


def nenuphar(out):
    """Lily pads around two open lotus flowers; floats at y = 0."""
    m = Town(12)
    r = m.rng
    for i in range(15):
        a, q = r.uniform(0, TAU), 0.25 + 1.15 * math.sqrt(r.random())
        c = vec(math.cos(a) * q, 0.015 + i * 0.0012, math.sin(a) * q)
        s, g = r.uniform(0.14, 0.30), r.uniform(0, TAU)
        t = np.linspace(g + 0.22, g + TAU - 0.22, 13)
        p = np.concatenate([[c], c + np.stack([np.cos(t) * s, 0.016 * np.sin(t * 3 + i) + 0.012, np.sin(t) * s], 1)])
        m.add(p, np.concatenate([[UP], unit(np.stack([np.cos(t) * -0.25, 1 + 0 * t, np.sin(t) * -0.25], 1))]), np.concatenate([[[0.5, 0]], np.stack([0.5 + 0.5 * np.cos(t), 0.6 + 0 * t], 1)]), int(r.integers(1, 4)),
              [[0, j + 1, j] for j in range(1, 13)], 0.0, V.LEAFY if i % 3 else V.FIR, tan=vec(1, 0, 0), surf="leaf")
    for c in (vec(0.1, 0.06, 0.15), vec(-0.75, 0.05, -0.35)):
        for s, k, lift in ((0.17, 8, 0.0), (0.13, 7, 0.02), (0.09, 5, 0.05)):
            for j in range(k):
                a = j * TAU / k + s * 9
                d = unit(vec(math.cos(a), 0.45 + (0.17 - s) * 9, math.sin(a)))
                m.leaves([c + UP * lift + d * s * 0.2], [np.cross(np.cross(d, UP), d)], V.IVORY if s < 0.1 else V.ROSE, s, 0.02, 0.5, 0.5)
                g = m.parts["leaf"][-1]
                g["layer"][:] = 8
                x = unit(np.cross(d, UP))
                u = np.cross(x, d)
                b = c + UP * lift
                g["pos"][:] = [b, b + d * s * 0.5 - x * s * 0.27 + u * 0.02, b + d * s + u * 0.03, b + d * s * 0.5 + x * s * 0.27 + u * 0.02, b + d * s * 0.5]
        fruit(m, c + UP * 0.07, 0.03, V.SAFFRON, 0.7)
    m.finish(out, "nenuphar", 16, False)


MODELS = {"tuile": tuile, "fen_a": casement("fen_a", 0.95, 1.35, 2, 2, 3), "fen_b": casement("fen_b", 1.35, 1.35, 3, 2, 3), "fen_c": casement("fen_c", 0.72, 1.0, 2, 1, 2),
          "arche_a": casement("arche_a", 1.25, 1.95, 2, 2, 4, 1.0), "arche_b": casement("arche_b", 0.80, 1.55, 2, 1, 3, 1.0), "oculus": oculus, "volet": volet, "lanterne": lanterne, "lampion": lampion,
          "bucher": bucher, "barque": barque, "glycine": glycine, "rosier": rosier, "nenuphar": nenuphar, "enclume": enclume}
MODELS |= {"enseigne_%02d" % k: enseigne(k) for k in range(12)}
MODELS |= {"planche_" + "abc"[k]: planche(k) for k in range(3)}
MODELS |= {"jardiniere_" + k: jardiniere(k) for k in "abc"} | {"pot_" + k: pot(k) for k in "abc"} | {"linge_" + k: linge(k) for k in "ab"} | {"rang_" + k: rang(k) for k in "abcd"}

if __name__ == "__main__":
    main(MODELS, sys.argv)
