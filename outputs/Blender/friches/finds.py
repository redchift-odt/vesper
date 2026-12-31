"""Things the hunter picks up: herbs, mushrooms, copper, crystals, honey, and the keepsakes left
by the last inhabitants. Vertex colours only (linear rgb, alpha = own light); UV.x tells the
shader what it is made of: 0 plant, 1 crystal, 2 metal, 3 honey, 4 paper and leather.
usage: python finds.py <raw folder> [name ...]   then bake.gd"""
import sys
import time

import numpy as np

from camp_models import Kit
from ruinlib import SECTION, UP, fbm, noise, unit, vec

TAU = 2 * np.pi
PLANT, CRYSTAL, METAL, HONEY, PAPER, BARK = range(6)


class Finds(Kit):
    def __init__(self, seed):
        super().__init__(seed)
        self.parts["glow"] = []
        self.target = "wall"

    def lit(self, pos, nrm, tri, color, light=0.0, stuff=PLANT):
        n = len(pos)
        c = np.broadcast_to(np.asarray(color, float), (n, 3))
        a = np.broadcast_to(np.asarray(light, float), (n,))
        tri = np.asarray(tri)
        p = np.asarray(pos, float)
        nr = np.broadcast_to(np.asarray(nrm, float), (n, 3))
        # Outward winding, whatever the caller did.
        f = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
        flip = (f * nr[tri].mean(1)).sum(1) < 0
        tri = np.where(flip[:, None], tri[:, ::-1], tri)
        self.add(p, nr, np.stack([np.full(n, stuff + 0.5), p[:, 1]], 1), np.clip(a * 255, 0, 255), tri, np.clip(c[:, 1], 0, 1), np.clip(c[:, 2] * 255, 0, 255), surf="glow", occ=np.clip(c[:, 0], 0, 1))

    def grid(self, P, color, light=0.0, stuff=PLANT, outward=None):
        P = np.asarray(P, float)
        nu, nv = P.shape[:2]
        nr = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
        if outward is not None and np.sum(nr * outward) < 0:
            nr = -nr
        i = (np.arange(nu - 1)[:, None] * nv + np.arange(nv - 1)[None]).ravel()
        tri = np.concatenate([np.stack([i, i + nv, i + nv + 1], 1), np.stack([i, i + nv + 1, i + 1], 1)])
        c = np.broadcast_to(np.asarray(color, float), (nu, nv, 3)).reshape(-1, 3)
        a = np.broadcast_to(np.asarray(light, float), (nu, nv)).ravel()
        self.lit(P.reshape(-1, 3), unit(nr.reshape(-1, 3) + 1e-12), tri, c, a, stuff)

    def tube(self, pts, radii, color, light=0.0, stuff=PLANT, sides=6):
        pts = np.asarray(pts, float)
        n = len(pts)
        d = unit(np.gradient(pts, axis=0))
        x = unit(np.cross(d, vec(0.23, 0.11, 0.96)))
        y = np.cross(d, x)
        q = np.linspace(0, TAU, sides + 1)
        ring = np.cos(q)[None, :, None] * x[:, None] + np.sin(q)[None, :, None] * y[:, None]
        P = pts[:, None] + ring * np.broadcast_to(radii, (n,))[:, None, None]
        c = np.asarray(color, float)
        c = c[:, None] if c.ndim == 2 else c
        a = np.asarray(light, float)
        self.grid(P, np.broadcast_to(c, P.shape), a[:, None] if a.ndim else a, stuff, ring)

    def turned(self, base, profile, color, light=0.0, stuff=PLANT, sides=14, axis=UP, bump=0.0, seed=0, squash=1.0):
        """Surface of revolution; profile = [(radius, height)…], colours per profile point."""
        pr = np.asarray(profile, float)
        z = unit(np.asarray(axis, float))
        x = unit(np.cross(z, vec(0.3, 0.2, 0.93)))
        y = np.cross(z, x)
        q = np.linspace(0, TAU, sides + 1)
        ring = np.cos(q)[None, :, None] * x + np.sin(q)[None, :, None] * y * squash
        r = pr[:, 0][:, None, None] * (1 + bump * noise((ring * 2.1 + pr[:, 1][:, None, None] * 5 + seed).reshape(-1, 3), seed).reshape(len(pr), -1)[..., None])
        P = np.asarray(base, float) + ring * r + pr[:, 1][:, None, None] * z
        c = np.asarray(color, float)
        c = np.broadcast_to(c[:, None] if c.ndim == 2 else c, P.shape)
        a = np.asarray(light, float)
        slope = np.gradient(pr, axis=0)
        out = ring * slope[:, 1][:, None, None] - z * slope[:, 0][:, None, None]
        self.grid(P, c, a[:, None] if a.ndim else a, stuff, out)

    def leaf(self, base, way, length, width, color, tip, curl=0.5, fold=0.25, light=0.0, n=6):
        way = unit(np.asarray(way, float))
        side = unit(np.cross(way, UP) + 1e-6)
        t = np.linspace(0, 1, n)
        up = unit(np.cross(side, way))
        spine = np.asarray(base, float) + way * (t * length)[:, None] - UP * (curl * length * t ** 2)[:, None] + up * (0.18 * length * np.sin(t * np.pi))[:, None]
        w = width * np.sin(np.clip(t * 0.94 + 0.06, 0, 1) ** 0.75 * np.pi) + 0.002
        P = np.stack([spine - side * w[:, None] + up * (w * fold)[:, None], spine, spine + side * w[:, None] + up * (w * fold)[:, None]], 1)
        c = np.asarray(color) + (np.asarray(tip) - np.asarray(color)) * t[:, None]
        c = np.stack([c, c * 1.25, c], 1)
        self.grid(P, c, light, PLANT, UP)


def herbe(out):
    """Silver sage: felted leaves in a rosette, spikes of pale gold florets."""
    m = Finds(5)
    r = m.rng
    dark, pale = np.array([0.09, 0.15, 0.06]), np.array([0.24, 0.32, 0.17])
    for k in range(26):
        a, ring = k * 2.399, k / 26
        d = vec(np.cos(a), 1.5 - 1.25 * (1 - ring), np.sin(a))
        m.leaf(vec(np.cos(a), 0, np.sin(a)) * 0.03, d, r.uniform(0.20, 0.32) * (1.15 - 0.3 * ring), r.uniform(0.028, 0.042), dark, pale, curl=0.65 - 0.4 * ring)
    for k in range(6):
        a = k * TAU / 6 + r.uniform(-0.3, 0.3)
        h = r.uniform(0.42, 0.66)
        lean = r.uniform(0.08, 0.2)
        t = np.linspace(0, 1, 8)
        pts = np.stack([np.cos(a) * lean * t ** 1.6, h * t, np.sin(a) * lean * t ** 1.6], 1)
        m.tube(pts, 0.007 * (1.2 - t), [0.16, 0.20, 0.10], sides=5)
        for j in range(4):
            s = 0.22 + j * 0.1
            p = pts[0] + (pts[-1] - pts[0]) * s
            b = a + j * 2.4
            m.leaf([np.interp(s, t, pts[:, i]) for i in range(3)], vec(np.cos(b), 0.7, np.sin(b)), 0.10, 0.016, dark, pale, curl=0.5, n=4)
        for j in range(34):
            s = 0.50 + 0.50 * j / 33
            p = vec(*[np.interp(s, t, pts[:, i]) for i in range(3)])
            b = j * 2.399
            d = unit(vec(np.cos(b), 0.55, np.sin(b)))
            size = 0.0165 * (1.3 - 0.85 * (s - 0.5) / 0.5)
            gold = np.array([0.85, 0.56, 0.13]) * r.uniform(0.8, 1.1)
            m.turned(p + d * 0.004, [(0.001, 0), (size * 0.45, size * 0.35), (size * 0.62, size * 1.0), (size * 0.3, size * 1.25), (0.001, size * 1.1)],
                     [gold * 0.35, gold * 0.7, gold, gold * 1.1, gold * 0.6], [0, 0.1, 0.32, 0.42, 0.2], sides=5, axis=d)
    m.write(out, "herbe")


def caps(m, spots, hue, stem, glow):
    r = m.rng
    for x, z, h, cap, lean in spots:
        a = r.uniform(0, TAU)
        t = np.linspace(0, 1, 7)
        pts = np.stack([x + np.cos(a) * lean * t ** 2, h * t - 0.02, z + np.sin(a) * lean * t ** 2], 1)
        m.tube(pts, cap * (0.20 - 0.07 * np.sin(t * np.pi)), stem[None] * (0.55 + 0.45 * t[:, None]), 0.05 + 0.25 * t ** 3 * glow, sides=8)
        axis = unit(pts[-1] - pts[-2] + UP * 0.1)
        dome = [(0.001, 0.62), (0.30, 0.58), (0.60, 0.44), (0.85, 0.22), (0.99, 0.02), (1.0, -0.06), (0.93, -0.09)]
        c = hue[None] * np.array([1.25, 1.1, 0.85, 0.62, 0.8, 1.35, 1.2])[:, None] + np.array([0.05, 0.05, 0.05])[None] * np.array([1, 0.6, 0.2, 0, 0, 1, 0])[:, None]
        m.turned(pts[-1], np.array(dome) * cap, c, np.array([0.10, 0.07, 0.05, 0.10, 0.35, 0.65, 0.6]) * glow, sides=16, axis=axis, bump=0.06, seed=int(h * 999))
        # Gills: a pleated disc that carries most of the light.
        q = np.linspace(0, TAU, 41)
        X = unit(np.cross(axis, vec(0.3, 0.2, 0.93)))
        Y = np.cross(axis, X)
        ring = np.cos(q)[:, None] * X + np.sin(q)[:, None] * Y
        rows = []
        for rr, dy in ((0.94, -0.07), (0.6, 0.02), (0.14, 0.10)):
            pleat = np.where(np.arange(41) % 2 == 0, 0.03, -0.03) * (rr > 0.2)
            rows.append(pts[-1] + ring * rr * cap + axis * ((dy + pleat) * cap)[:, None])
        shade = np.where(np.arange(41) % 2 == 0, 1.2, 0.55)[None, :, None] * np.array([1.0, 0.9, 0.7])[:, None, None]
        m.grid(np.stack(rows), stem * 1.1 * shade, np.array([0.8, 0.65, 0.35])[:, None] * glow, PLANT, -axis)
        for k in range(int(cap * 90)):
            b, s = r.uniform(0, TAU), r.uniform(0.2, 0.85)
            y = np.interp(s, [0, 0.3, 0.6, 0.85], [0.62, 0.58, 0.44, 0.22])
            p = pts[-1] + (X * np.cos(b) + Y * np.sin(b)) * s * cap + axis * y * cap
            n = unit(p - pts[-1])
            m.turned(p - n * 0.002, [(0.001, cap * 0.05), (cap * 0.05, cap * 0.03), (cap * 0.065, 0)], [0.62, 0.68, 0.72], 0.12 * glow, sides=6, axis=n)


def champignon(out):
    """Blue caps in a clump, light seeping from the gills."""
    m = Finds(8)
    caps(m, [(0, 0, 0.27, 0.125, 0.05), (0.15, 0.07, 0.19, 0.09, 0.06), (-0.13, 0.09, 0.15, 0.075, 0.05), (-0.09, -0.13, 0.21, 0.085, 0.07), (0.10, -0.12, 0.11, 0.055, 0.03),
             (0.22, -0.03, 0.09, 0.04, 0.02), (-0.21, -0.02, 0.10, 0.045, 0.03), (0.02, 0.19, 0.08, 0.035, 0.02)], np.array([0.035, 0.12, 0.33]), np.array([0.36, 0.48, 0.56]), 1.0)
    m.write(out, "champignon")


def lueur(out):
    """Small sea-green caps, scattered: the night lights of damp corners."""
    m = Finds(9)
    r = m.rng
    spots = []
    for k in range(13):
        a, d = k * 2.399, 0.10 + 0.17 * np.sqrt(k)
        s = r.uniform(0.5, 1.0) * (1.1 - 0.05 * k)
        spots.append((np.cos(a) * d, np.sin(a) * d, 0.13 * s + 0.03, 0.055 * s, 0.03))
    caps(m, spots, np.array([0.05, 0.24, 0.20]), np.array([0.34, 0.50, 0.44]), 0.8)
    m.write(out, "lueur")


def cuivre(out):
    """Coil of copper pipe, a valve and its wheel, green with verdigris."""
    m = Finds(12)
    r = m.rng
    raw = np.array([0.36, 0.185, 0.105])
    q = np.linspace(0, TAU * 3.3, 74)
    rad = 0.30 - 0.012 * q / TAU + 0.012 * np.sin(q * 2.3)
    pts = np.stack([np.cos(q) * rad, 0.05 + 0.052 * q / TAU + 0.016 * np.sin(q * 1.7), np.sin(q) * rad], 1)
    pts = np.concatenate([pts, pts[-1] + np.linspace(0, 1, 7)[1:, None] * vec(-0.10, 0.24, 0.40) + np.sin(np.linspace(0, np.pi, 7))[1:, None] * vec(0.05, 0.02, 0)])
    m.tube(pts, 0.028, raw, 0.02, METAL, 9)
    m.turned(pts[-1], [(0.001, 0.03), (0.037, 0.03), (0.041, 0.0), (0.037, -0.05), (0.028, -0.05)], raw * 0.8, 0, METAL, 10, axis=unit(pts[-1] - pts[-2]))
    # Straight length with an elbow and a gate valve.
    a, b, c = vec(-0.42, 0.05, -0.20), vec(0.16, 0.12, -0.38), vec(0.20, 0.52, -0.36)
    t = np.linspace(0, 1, 6)[:, None]
    m.tube(np.concatenate([a + (b - a) * t, b + (c - b) * t * 0.9 + vec(0.03, 0.03, 0)]), 0.034, raw * 0.8, 0.02, METAL, 10)
    p = a + (b - a) * 0.45
    ax = unit(b - a)
    m.turned(p, [(0.034, -0.09), (0.056, -0.08), (0.056, -0.05), (0.045, -0.04), (0.06, 0), (0.045, 0.04), (0.056, 0.05), (0.056, 0.08), (0.034, 0.09)], raw * 0.9, 0, METAL, 8, axis=ax)
    m.tube([p, p + UP * 0.17], 0.014, raw, 0, METAL, 7)
    w = p + UP * 0.17
    q = np.linspace(0, TAU, 21)
    m.tube(np.stack([np.cos(q) * 0.085, np.sin(q * 2) * 0.004, np.sin(q) * 0.085], 1) + w, 0.011, [0.30, 0.06, 0.04], 0, METAL, 7)
    for k in range(4):
        e = vec(np.cos(k * TAU / 4), 0, np.sin(k * TAU / 4)) * 0.085
        m.tube([w, w + e], 0.008, [0.30, 0.06, 0.04], 0, METAL, 5)
    # Torn sheet of roofing copper under it all.
    u, v = np.meshgrid(np.linspace(-0.5, 0.45, 15), np.linspace(-0.45, 0.42, 13), indexing="ij")
    ragged = 1 + 0.10 * noise(np.stack([u * 6, v * 6, u * 0], -1).reshape(-1, 3), 4).reshape(u.shape)
    y = 0.02 + 0.05 * fbm(np.stack([u * 4, v * 4, u * 0], -1).reshape(-1, 3), 9).reshape(u.shape) + 0.35 * np.clip(u - 0.22, 0, 1) ** 1.3
    m.grid(np.stack([u * ragged, y, v * ragged], -1), raw * 0.7, 0.02, METAL, UP)
    m.write(out, "cuivre")


def cristal(out):
    """Quartz points grown on a stone of the shore, clear blue at the tips."""
    m = Finds(14)
    r = m.rng
    m.chunk((0, 0.02, 0), (0.62, 0.26, 0.5), SECTION, face=SECTION, seed=3)
    m.chunk((0.28, 0.0, 0.2), (0.3, 0.18, 0.26), SECTION, face=SECTION, seed=5)
    for k in range(15):
        a = k * 2.399
        d = 0.045 * np.sqrt(k)
        axis = unit(vec(np.cos(a) * d * 4.2, 1.0, np.sin(a) * d * 4.2) + r.normal(0, 0.09, 3))
        h = (0.52 if k == 0 else r.uniform(0.16, 0.40)) * (1.1 - 0.03 * k)
        rad = h * r.uniform(0.12, 0.17)
        x = unit(np.cross(axis, vec(0.3, 0.2, 0.93)))
        y = np.cross(axis, x)
        q = r.uniform(0, 1) + np.arange(6) * TAU / 6 + r.normal(0, 0.1, 6)
        ring = np.cos(q)[:, None] * x + np.sin(q)[:, None] * y
        base = vec(np.cos(a) * d, 0.08, np.sin(a) * d)
        shoulder = h * (0.70 + r.uniform(-0.10, 0.07, 6))
        tip = base + axis * h + ring[0] * rad * 0.25
        low, high = np.array([0.07, 0.13, 0.15]), np.array([0.20, 0.44, 0.54])
        for i in range(6):
            j = (i + 1) % 6
            p = np.array([base + ring[i] * rad * 0.85, base + ring[j] * rad * 0.85, base + ring[j] * rad + axis * shoulder[j], base + ring[i] * rad + axis * shoulder[i], tip])
            n1 = unit(np.cross(p[1] - p[0], p[3] - p[0]))
            n1 = n1 if n1 @ (ring[i] + ring[j]) > 0 else -n1
            m.lit(p[:4], n1, [[0, 1, 2], [0, 2, 3]], np.array([low, low, high, high]) * r.uniform(0.8, 1.15), [0.0, 0.0, 0.14, 0.14], CRYSTAL)
            n2 = unit(np.cross(p[2] - p[3], p[4] - p[3]))
            n2 = n2 if n2 @ (ring[i] + ring[j]) > 0 else -n2
            m.lit(p[2:], n2, [[0, 1, 2]], high * r.uniform(0.9, 1.3), [0.14, 0.14, 0.32], CRYSTAL)
    m.write(out, "cristal")


def ruche(out):
    """Wild combs hanging from a bough: parallel lobes, cells on the faces, honey at the lips.
    The origin is the lowest third; the combs hang from y = 0.45."""
    m = Finds(16)
    r = m.rng
    def bough(p0, p1, r0, r1, n, seed, wobble):
        t = np.linspace(0, 1, n)
        k = np.random.default_rng(seed).normal(0, 1, (n, 3))
        k = (k + np.roll(k, 1, 0) + np.roll(k, -1, 0)) / 3 * wobble
        k[0] = 0
        pts = np.asarray(p0) + (np.asarray(p1) - np.asarray(p0)) * t[:, None] + k
        knots = 1 + 0.16 * np.sin(t * n * 1.9 + seed) + 0.10 * np.sin(t * n * 3.7)
        m.tube(pts, (r0 + (r1 - r0) * t ** 0.8) * knots, [0.20, 0.155, 0.11], 0, BARK, 9)
        return pts
    main = bough((-0.66, 0.40, 0.0), (0.60, 0.53, 0.05), 0.050, 0.011, 15, 3, 0.017)
    for k, (i, d, L) in enumerate([(5, (0.35, 0.8, 0.5), 0.26), (8, (0.6, 0.45, -0.7), 0.34), (11, (0.8, 0.5, 0.45), 0.28), (14, (1, 0.35, -0.1), 0.18)]):
        twig = bough(main[i], main[i] + unit(vec(*d)) * L, 0.011, 0.003, 7, 20 + k, 0.012)
        for j in range(7):
            at = twig[2 + j % 5]
            u = unit(unit(vec(*d)) * 0.6 + r.normal(0, 0.6, 3) + vec(0, -0.15, 0))
            v = unit(np.cross(u, r.normal(0, 1, 3) * 0.5 + UP))
            w = np.cross(v, u)
            size = r.uniform(0.055, 0.085)
            f = np.linspace(0, 1, 5)
            half = np.array([0.0, 0.30, 0.34, 0.20, 0.0]) * size
            mid = at + u * f[:, None] * size - w * (f[:, None] ** 2) * size * 0.25
            P = np.stack([mid - v * half[:, None] + w * half[:, None] * 0.35, mid, mid + v * half[:, None] + w * half[:, None] * 0.35], 1)
            m.grid(P, np.array([0.13, 0.20, 0.05]) * r.uniform(0.75, 1.3), 0, PLANT, np.broadcast_to(w, P.shape))
    for k in range(6):
        x = (k - 2.5) * 0.085
        size = [0.62, 0.86, 1.0, 0.95, 0.8, 0.55][k]
        wide, tall = 0.24 * size, 0.62 * size
        a = np.linspace(0, TAU, 25)
        rows, cols, lights = [], [], []
        for s in np.linspace(1, 0, 7):
            y = 0.45 - tall / 2 + np.sin(a) * tall / 2 * s
            z = np.cos(a) * wide * s * (0.75 + 0.25 * np.sin(a))
            for_x = 0.028 * (1 - s ** 6) + 0.006
            rows.append((for_x, y, z))
        wax, dark = np.array([0.78, 0.50, 0.17]), np.array([0.34, 0.17, 0.05])
        for side in (1, -1):
            P = np.stack([np.stack([x + side * f + 0.03 * np.sin(z * 9 + k), y, z], -1) for f, y, z in rows])
            cell = 0.5 + 0.5 * np.sin(P[..., 1] * 150 + (np.round(P[..., 2] * 45) % 2) * 3.1) * np.sin(P[..., 2] * 140)
            c = dark + (wax - dark) * (0.35 + 0.65 * cell[..., None]) * (0.6 + 0.4 * np.clip((0.45 - P[..., 1:2]) / tall, 0, 1))
            m.grid(P, c, np.clip((0.12 - P[..., 1]) * 0.6, 0, 0.25), HONEY, vec(side, 0, 0))
        for j in range(3):
            z = r.uniform(-0.4, 0.4) * wide
            y0 = 0.45 - tall / 2 - np.sqrt(1 - (z / wide) ** 2) * tall / 2 + 0.012
            L = r.uniform(0.05, 0.16)
            m.turned((x + 0.03 * np.sin(z * 9 + k), y0, z), [(0.012, 0.01), (0.008, -L * 0.4), (0.005, -L * 0.75), (0.011, -L * 0.93), (0.008, -L), (0.001, -L * 1.04)], [0.85, 0.42, 0.05], [0.1, 0.2, 0.3, 0.5, 0.5, 0.4], HONEY, 7)
    for k in range(22):
        p = vec(r.uniform(-0.3, 0.3), r.uniform(-0.1, 0.42), r.uniform(-0.24, 0.24))
        d = unit(r.normal(0, 1, 3))
        m.turned(p, [(0.001, -0.009), (0.0055, -0.004), (0.006, 0.002), (0.004, 0.008), (0.001, 0.011)], [[0.05, 0.03, 0.02], [0.35, 0.20, 0.04], [0.06, 0.035, 0.02], [0.32, 0.18, 0.04], [0.04, 0.03, 0.02]], 0, PLANT, 5, axis=d)
    m.write(out, "ruche")


def relique(out):
    """A notebook wrapped in oilcloth, held open by a brass key, beside a jar of glow-worms."""
    m = Finds(18)
    r = m.rng
    # Oilcloth.
    u, v = np.meshgrid(np.linspace(-0.30, 0.30, 17), np.linspace(-0.21, 0.21, 13), indexing="ij")
    y = 0.006 + 0.012 * fbm(np.stack([u * 9, v * 9, u * 0], -1).reshape(-1, 3), 3).reshape(u.shape) + 0.05 * np.clip(np.abs(u) - 0.24, 0, 1) + 0.09 * np.clip(np.abs(v) - 0.17, 0, 1)
    c = np.array([0.13, 0.055, 0.03]) * (0.8 + 0.5 * noise(np.stack([u * 14, v * 14, u * 0], -1).reshape(-1, 3), 8).reshape(u.shape)[..., None])
    m.grid(np.stack([u + 0.15 * v, y, v], -1), c, 0, PAPER, UP)
    # Covers and two fanned halves of pages, with lines of faded ink.
    for s in (-1, 1):
        t = np.linspace(0, 1, 9)
        lift = 0.045 * np.sin(np.clip(t * 1.15, 0, 1) * np.pi) ** 0.8 * (1 - 0.35 * t) + 0.016
        zz = np.linspace(-0.115, 0.115, 33)
        X = -0.07 + s * t * 0.155
        P = np.stack([np.broadcast_to(X[:, None], (9, 33)), np.broadcast_to(lift[:, None], (9, 33)), np.broadcast_to(zz, (9, 33))], -1)
        ink = (np.arange(33) % 2 == 0) & (np.arange(33) > 2) & (np.arange(33) < 29)
        paper = np.array([0.56, 0.47, 0.32]) * (0.9 + 0.2 * noise(P.reshape(-1, 3) * 40, 2).reshape(9, 33)[..., None])
        fade = np.where((ink[None] & (t[:, None] > 0.12) & (t[:, None] < 0.9)) & (r.random((9, 33)) > 0.08), 0.55, 1.0)
        m.grid(P, paper * fade[..., None], 0, PAPER, UP)
        for z0 in (-0.115, 0.115):
            Q = np.stack([np.stack([X, np.full(9, 0.010), np.full(9, z0)], -1), np.stack([X, lift, np.full(9, z0)], -1)], 1)
            m.grid(Q, [0.42, 0.34, 0.22], 0, PAPER, vec(0, 0, np.sign(z0)))
        cover = np.array([[[-0.07, 0.012, -0.125], [-0.07, 0.012, 0.125]], [[-0.07 + s * 0.168, 0.012, -0.125], [-0.07 + s * 0.168, 0.012, 0.125]]])
        m.grid(cover, [0.09, 0.03, 0.02], 0, PAPER, UP)
        Q = np.array([[[-0.07 + s * 0.155, 0.010, -0.115], [-0.07 + s * 0.155, 0.010, 0.115]], [[-0.07 + s * 0.155, lift[-1], -0.115], [-0.07 + s * 0.155, lift[-1], 0.115]]])
        m.grid(Q, [0.42, 0.34, 0.22], 0, PAPER, vec(s, 0, 0))
    brass = [0.50, 0.32, 0.10]
    k0 = vec(-0.14, 0.068, 0.04)
    m.tube([k0, k0 + vec(0.13, 0.003, -0.05)], 0.0055, brass, 0, METAL, 6)
    q = np.linspace(0, TAU, 13)
    m.tube(k0 + np.stack([np.cos(q) * 0.02 - 0.02, q * 0, np.sin(q) * 0.02 + 0.006], 1), 0.0045, brass, 0, METAL, 6)
    # Jar: clear glass is suggested by its thick rims; the light inside is what one sees.
    j = vec(0.215, 0.012, -0.06)
    m.turned(j, [(0.001, 0.0), (0.043, 0.0), (0.047, 0.012), (0.047, 0.085), (0.036, 0.105), (0.036, 0.118)], [0.10, 0.20, 0.17], [0.15, 0.25, 0.50, 0.32, 0.18, 0.1], CRYSTAL, 14)
    m.turned(j, [(0.040, 0.114), (0.041, 0.134), (0.036, 0.139), (0.001, 0.139)], brass, 0, METAL, 14)
    q = np.linspace(0.15, np.pi - 0.15, 9)
    m.tube(j + np.stack([np.cos(q) * 0.043, 0.125 + np.sin(q) * 0.075, q * 0], 1), 0.0025, [0.2, 0.13, 0.05], 0, METAL, 4)
    m.write(out, "relique")


def plaque(out):
    """Bronze plate screwed to a wall: raised frame, worn letters nobody can read any more."""
    m = Finds(20)
    r = m.rng
    bronze = np.array([0.22, 0.13, 0.055])
    W, H = 0.62, 0.42
    m.grid(np.array([[[-W / 2, -H / 2, 0.012], [-W / 2, H / 2, 0.012]], [[W / 2, -H / 2, 0.012], [W / 2, H / 2, 0.012]]]), bronze * 0.6, 0, METAL, vec(0, 0, 1))
    e = [(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2), (-W / 2, -H / 2)]
    for (x0, y0), (x1, y1) in zip(e, e[1:]):
        m.tube([(x0, y0, 0.012), (x1, y1, 0.012)], 0.017, bronze * 1.5, 0, METAL, 8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.turned((sx * 0.27, sy * 0.17, 0.012), [(0.016, 0), (0.014, 0.008), (0.001, 0.011)], bronze * 2.0, 0, METAL, 8, axis=vec(0, 0, 1))
    for row, (y, h, span) in enumerate(((0.10, 0.045, 0.40), (0.02, 0.026, 0.46), (-0.035, 0.026, 0.44), (-0.09, 0.026, 0.30))):
        x = -span / 2
        while x < span / 2:
            w = h * r.uniform(0.4, 0.75)
            for s in range(r.integers(2, 4)):
                p0 = vec(x + r.choice([0, w * 0.5, w]), y - h / 2 * r.choice([1, 0.1]), 0.014)
                p1 = vec(x + r.choice([0, w * 0.5, w]), y + h / 2 * r.choice([1, 0.1]), 0.014)
                m.tube([p0, p1 + 1e-4], h * 0.085, bronze * 2.4, 0.02, METAL, 5)
            x += w + h * (0.28 if r.random() > 0.16 else 0.8)
    m.write(out, "plaque")


def write(self, out, name):
    from pathlib import Path
    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    groups = {k: self.merged(k) for k in ("wall", "glow")}
    caster = np.concatenate([g["pos"][g["tri"]] for g in groups.values() if g is not None])
    self._write(folder, name, groups, caster, True, 32, True)


Finds.write = write
MODELS = [herbe, champignon, lueur, cuivre, cristal, ruche, relique, plaque]

if __name__ == "__main__":
    for fn in MODELS:
        if not sys.argv[2:] or fn.__name__ in sys.argv[2:]:
            t = time.time()
            fn(sys.argv[1])
            print(f"{fn.__name__}: {time.time() - t:.1f}s")
