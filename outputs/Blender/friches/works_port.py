"""Port Azur: the wreck, the cranes of the quay, the lighthouse, the fish market and the beach.

    python works_port.py <raw folder> [name ...]          then sites/works/bake.gd
"""
import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from ruinlib import BRICK, CONCRETE, CRACKED, FLOOR, PLANKS, RUBBLE, RUST, SECTION, SLATE, TILES
from works_lib import *

# Paints of the works kit -> the nearest ones of the masonry skin (ruin.gdshader), for painted wood.
WOOD = {OWN: 0, CREAM: 6, OXIDE: 4, NAVY: 14, TEAL: 2, OCHRE: 3, SAGE: 1, GREY: 13, BLACK: 8, WHITE: 9, ORANGE: 11, BROWN: 12, BRICKRED: 15, SKY: 10, OLIVE: 1, SAND: 6}


# ================================================================ the wreck

class Ship:
    """Lines of an old freighter. x from the stern (0) to the bow (L), y up from the keel, z to starboard."""
    L, B, D, R = 138.0, 23.0, 13.0, 1.9
    BOOT, BUL = 6.4, 1.15          # top of the red paint, height of the bulwark

    def __init__(self, m, hull=TEAL):
        self.m, self.hull = m, hull
        self.s1 = self.B / 2 - self.R
        self.s2 = self.s1 + self.R * np.pi / 2
        self.s3 = self.s2 + self.D - self.R
        self.S = self.s3 + self.BUL
        side = np.array([self.BOOT, self.BOOT + 0.4, 3.4, 4.9, 8.2, 9.7, 11.3, self.D])
        half = [self.s1 * 0.33, self.s1 * 0.66, self.s1, self.s1 + 0.75, self.s1 + 1.5, self.s1 + 2.25, self.s2, *(self.s2 + side - self.R)]
        self.rows = np.array(sorted([0.0] + half + [-v for v in half]))
        self.field = Collapse(3)

    # ---- lines
    def half(self, u, y):
        """Half breadth at the girth line of height y (u = station before the rake of stem and stern)."""
        h = np.clip(np.asarray(y, float) / self.D, 0, 1.12)
        u = np.asarray(u, float)
        ent = 36 - 13 * h
        t = np.clip((u - (self.L - ent)) / ent, 0, 1)
        bow = 1 - t ** (1.7 + 0.9 * h)
        aft = 27 - 11 * h
        k = 0.05 + 0.75 * smooth(0.40, 0.82, h)
        stern = 1 - (1 - k) * np.clip((aft - u) / aft, 0, 1) ** 2.1
        return self.B / 2 * bow * stern

    def along(self, u, y):
        h = np.clip(np.asarray(y, float) / self.D, 0, 1.3)
        u = np.asarray(u, float)
        stem = self.L - 8.5 * np.sign(1 - h) * np.abs(1 - h) ** 1.25
        end = 9.0 * (1 - smooth(0.38, 0.66, h))
        a, b = self.L - 34.0, 26.0
        x = np.where(u > a, a + (u - a) * (stem - a) / 34.0, u)
        return np.where(u < b, b - (b - u) * (b - end) / b, x)

    def shape(self, u, s):
        u, s = np.broadcast_arrays(np.asarray(u, float), np.asarray(s, float))
        a, side = np.abs(s), np.where(s < 0, -1.0, 1.0)
        ang = np.clip((a - self.s1) / (self.s2 - self.s1), 0, 1) * np.pi / 2
        y = np.where(a < self.s2, self.R * (1 - np.cos(ang)), self.R + a - self.s2)
        w, wr = self.half(u, np.maximum(y, self.R)), self.half(u, self.R)
        flat = np.maximum(wr - self.R, wr * 0.25)
        z = np.where(a <= self.s1, flat * a / self.s1, np.where(a < self.s2, flat + (wr - flat) * np.sin(ang), w))
        return np.stack([self.along(u, y), y, z * side], -1)

    def warp(self, uv, depth):
        e, u, s = 0.06, uv[:, 0], uv[:, 1]
        U = unit(self.shape(u + e, s) - self.shape(u - e, s))
        V = unit(self.shape(u, s + e) - self.shape(u, s - e))
        N = unit(np.cross(U, V))
        return self.shape(u, s) - depth[:, None] * N, U, np.cross(N, U), N

    def stands(self, p, bias=0.0):
        return self.field(np.atleast_2d(np.asarray(p, float)), bias, 0.4).min() > 0

    # ---- plating
    def plating(self, u0, u1):
        m = self.m

        def cell(u, v):
            a = abs(v)
            if a < self.s2 + self.BOOT - self.R:
                return HULL, OXIDE
            if a < self.s2 + self.BOOT - self.R + 0.4:
                return PAINT, WHITE
            return (HULL, self.hull) if a < self.s3 else (PAINT, self.hull)
        m.cut(rect(u0, -self.S, u1, self.S), vec(0, 0, 0), X, UP, 0.05, HULL, self.hull, back=CORRODED, warp=self.warp, field=self.field,
              us=np.arange(0, self.L, 1.5), vs=self.rows, front_cell=cell, solid=False, rough=0.05, min_area=2.0, bias=0.0, jag=1.0)
        # Collisions on a coarser grid.
        u = np.linspace(u0, u1, max(2, int((u1 - u0) / 3) + 1))
        s = np.array(sorted([0, self.s1, self.s1 + 1.5, self.s2, self.s2 + 5.5, self.s3, self.S] + [-self.s1, -self.s1 - 1.5, -self.s2, -self.s2 - 5.5, -self.s3, -self.S]))
        P = self.shape(u[:, None], s[None])
        mid = self.shape((u[:-1, None] + u[1:, None]) / 2, (s[None, :-1] + s[None, 1:]) / 2)
        m.collide_grid(P, self.field(mid.reshape(-1, 3), 0.0, 0.4).reshape(mid.shape[:2]) > 0)
        # Rail cap of the bulwark, rubbing strake, bilge keel.
        for s in (-1, 1):
            for girth, lift, w, h, layer, tint in ((self.S, 0.02, 0.24, 0.07, PAINT, self.hull), (self.s3 - 0.35, 0.0, 0.16, 0.2, PAINT, self.hull)):
                q = self.shape(np.arange(u0, u1 + 0.1, 2.0), s * girth)
                for a, b in zip(q[:-1], q[1:]):
                    if self.stands([a, b], -0.4):
                        m.bar(a + UP * lift, b + UP * lift, w, h, layer, tint, wear=0.5, caps=False)
            q = self.shape(np.arange(max(u0, 34), min(u1, 104) + 0.1, 3.0), s * (self.s1 + 1.5))
            for a, b in zip(q[:-1], q[1:]):
                if self.stands([a, b]):
                    out = unit(vec(0, -1, s))
                    m.bar(a + out * 0.2, b + out * 0.2, 0.04, 0.45, CORRODED, OXIDE, up=out, caps=False)

    def bones(self, u0, u1, step=2.5, skip=()):
        """Frames, stringers and deck beams seen from the holds."""
        m = self.m
        for x in np.arange(np.ceil(u0 / step) * step, u1, step):
            for s in (-1, 1):
                g = np.array([self.s2 - 0.9, self.s2, self.s2 + 3.6, self.s2 + 7.4, self.s3 - 0.1]) * s
                p, U, V, N = self.warp(np.stack([np.full(5, x), g], 1), np.full(5, 0.24))
                for i in range(4):
                    if self.stands([p[i], p[i + 1]], 0.7):
                        m.bar(p[i], p[i + 1], 0.05, 0.4, CORRODED, 0, up=N[i], caps=False)
                        m.bar(p[i] - N[i] * 0.2, p[i + 1] - N[i] * 0.2, 0.2, 0.04, CORRODED, 0, up=N[i], caps=False)
        for s in (-1, 1):
            for y in (4.7, 7.6, 10.4):
                g = s * (self.s2 + y - self.R)
                us = np.arange(u0, u1 + 0.1, step)
                p, U, V, N = self.warp(np.stack([us, np.full(len(us), g)], 1), np.full(len(us), 0.15))
                for a, b, n in zip(p[:-1], p[1:], N):
                    if self.stands([a, b], 0.5):
                        m.bar(a, b, 0.05, 0.22, CORRODED, 0, up=n, caps=False)

    def deck(self, u0, u1, hatches, y=None, layer=RIVETED, tint=0):
        m, y = self.m, self.D if y is None else y
        us = np.linspace(u0, u1, max(2, int((u1 - u0) / 1.5)))
        w = self.half(us, y) - 0.02
        xs = self.along(us, y)
        poly = Polygon(np.concatenate([np.stack([xs, -w], 1), np.stack([xs, w], 1)[::-1]])).buffer(0)
        for h in hatches:
            poly = poly.difference(rect(*h))
        m.floor(poly, y, 0.09, layer, tint, field=self.field, us=np.arange(0, self.L, 6.0), rough=0.18, bias=0.25)

    def tanktop(self, u0, u1, y=1.75):
        us = np.linspace(u0, u1, max(2, int((u1 - u0) / 2)))
        w = self.half(us, y + 0.15) - 0.05
        poly = Polygon(np.concatenate([np.stack([us, -w], 1), np.stack([us, w], 1)[::-1]])).buffer(0)
        self.m.floor(poly, y, 0.1, CORRODED, 0, field=self.field, us=np.arange(0, self.L, 6.0), rough=0.2, bias=0.5)

    def bulkhead(self, x, y0, y1, hole=None, face=1, tint=0, layer=CORRODED):
        """Corrugated wall across the ship; face = side its normal points to (+1 bow); hole = (z, y, half sizes)."""
        ys = np.linspace(y0, y1, 6)
        w = self.half(np.full(6, x), ys) - 0.04
        ring = np.concatenate([np.stack([-w, ys], 1), np.stack([w, ys], 1)[::-1]])
        poly = Polygon(ring).buffer(0)
        if hole is not None:
            a = np.linspace(0, TAU, 15)[:-1]
            r = self.m.rng.uniform(0.75, 1.2, 14)
            poly = poly.difference(Polygon(np.stack([-hole[0] * face + np.cos(a) * r * hole[2], hole[1] + np.sin(a) * r * hole[3]], 1)).buffer(0))
        U = -Z * face

        def warp(uv, depth):
            k = uv[:, 0] * TAU / 1.5
            sl = np.cos(k) * 0.17 * TAU / 1.5
            p = vec(x, 0, 0) + uv[:, :1] * U + uv[:, 1:] * UP + X * face * (np.sin(k) * 0.17 - depth)[:, None]
            n = unit(X * face - U * sl[:, None])
            return p, np.cross(UP, n), np.broadcast_to(UP, p.shape), n
        self.m.cut(poly, vec(x, 0, 0), U, UP, 0.04, layer, tint, warp=warp, us=np.arange(-15, 15, 0.25), vs=[y0 + 0.01], rough=0.08, solid=True)

    def coaming(self, h, height=1.25, tint=None):
        """Raised edge of a hatch, with its stays, where the deck still stands."""
        m, tint = self.m, self.hull if tint is None else tint
        x0, z0, x1, z1 = h
        for a, b in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
            a, b = vec(a[0], self.D, a[1]), vec(b[0], self.D, b[1])
            L = np.linalg.norm(b - a)
            d = (b - a) / L
            out = np.cross(d, UP)
            out = -out if out @ (a + b - vec(x0 + x1, 0, z0 + z1)) < 0 else out
            n = max(1, round(L / 2.4))
            for k in range(n):
                p, q = a + d * L * k / n, a + d * L * (k + 1) / n
                if not self.stands([p, q], 0.3):
                    continue
                m.bar((p + UP * height / 2), (q + UP * height / 2), 0.05, height, PAINT, tint, caps=False, solid=True)
                m.bar(p + UP * height, q + UP * height, 0.3, 0.07, PAINT, tint, wear=0.6, caps=False)
                m.bar(p + out * 0.42, p + out * 0.04 + UP * (height - 0.1), 0.03, 0.18, PAINT, tint, up=out, caps=False)

    def cowl(self, x, z, h=1.8, r=0.42, yaw=0.0, tint=CREAM, y=None):
        """Ventilator with its mouth."""
        m, y = self.m, self.D if y is None else y
        d = vec(np.cos(yaw), 0, np.sin(yaw))
        b = vec(x, y, z)
        m.pipe([b, b + UP * h, b + UP * (h + r * 1.1) + d * r * 1.2], r, PAINT, tint, 12, radius=r * 1.3)
        m.lathe(b + UP * (h + r * 1.1) + d * r * 1.1, [(r, 0), (r * 1.55, r * 0.7), (r * 1.6, r * 0.75), (r * 1.4, r * 0.7), (r * 0.8, 0)], PAINT, tint, 14, axis=d)
        m.collide_box(b + UP * h / 2, X, UP, Z, vec(r, h / 2, r))

    def bitts(self, x, z, y=None):
        m, y = self.m, self.D if y is None else y
        m.box((x, y + 0.06, z), (1.5, 0.12, 0.6), CAST, 0)
        for k in (-0.45, 0.45):
            m.lathe(vec(x + k, y + 0.1, z), [(0.19, 0), (0.19, 0.62), (0.25, 0.66), (0.25, 0.74), (0.001, 0.78)], CAST, 0, 12)
        m.collide_box(vec(x, y + 0.45, z), X, UP, Z, vec(0.7, 0.45, 0.25))

    def greens(self, u0, u1, holes, rich=1.0, y=None, edge=1.0):
        """Meadow on the deck, everywhere but over the hatches."""
        m, y, step = self.m, self.D if y is None else y, 2.6
        for x in np.arange(u0 + step / 2, u1, step):
            for z in np.arange(-10.4, 10.5, step):
                w = float(self.half(x, y)) - edge
                if abs(z) > w or any(h[0] - 0.6 < x < h[2] + 0.6 and h[1] - 0.9 < z < h[3] + 0.9 for h in holes):
                    continue
                if self.stands([vec(x - 1, y, z), vec(x + 1, y, z)], 0.35):
                    m.meadow(vec(x, y + 0.02, z), step / 2, min(step / 2, w - abs(z) + 0.6), rich * m.rng.uniform(0.75, 1.15))

    def drape(self, u, w, depth, side=1):
        """Ivy spilling over the bulwark and down the flank, following its curve."""
        g, k = self.S + 0.1, 0
        while depth > 0:
            q = np.array([[u, side * (g - 0.55)]])
            p, U, V, N = self.warp(q, np.zeros(1))
            if not self.stands(p, 0.2):
                return
            self.m.leaves(p[0] + U[0] * self.m.rng.uniform(-0.3, 0.3), N[0], U[0], w / 2 * (1 - 0.35 * smooth(0.3, 1.0, 1.15 / max(depth, 0.1))), 0.6)
            g -= 1.05
            depth -= 1.05

    def torn(self, x, face, count=16):
        """Bent bars, pipes and cables hanging out of the break."""
        m, rng = self.m, self.m.rng
        with m.steel(140):
            for _ in range(count):
                s = rng.uniform(self.s1, self.s3) * rng.choice([-1, 1])
                p = self.shape(x - face * 1.5, s) * vec(1, 1, 0.985)
                d = vec(face, rng.normal() * 0.25, rng.normal() * 0.25)
                q = [p]
                for k in range(4):
                    q.append(q[-1] + unit(d) * rng.uniform(0.5, 1.1))
                    d = d + vec(0, -0.35, rng.normal() * 0.3)
                m.rod(q, rng.choice([0.03, 0.05, 0.09]), CORRODED, 0, 5)
            for _ in range(5):
                z = rng.uniform(-8, 8)
                p = vec(x - face * 1.0, self.D - 0.4, z)
                m.rod([p, p + vec(face * 1.4, -0.4, 0.1), p + vec(face * 1.9, -2.0, 0.3), p + vec(face * 2.0, -rng.uniform(3, 6), 0.2)], 0.025, IRON, BLACK, 4)


def deck_crane(m, foot, height, yaw, tint=OCHRE, cab=True):
    """Pedestal of a deck crane and its cabin; returns the hinge of the jib and its direction."""
    foot = np.asarray(foot, float)
    d = vec(np.cos(yaw), 0, np.sin(yaw))
    s = np.cross(UP, d)
    m.lathe(foot, [(1.9, 0), (1.55, 0.5), (1.4, height)], RIVETED, tint, 24)
    m.collide_ring(foot, 1.45, height, 12)
    top = foot + UP * height
    m.lathe(top, [(1.4, -0.1), (2.3, 0.0), (2.3, 0.25), (0.01, 0.3)], PAINT, tint, 24)
    m.collide_ring(top, 2.3, 0.28, 14, lid=0.0)
    hinge = top + d * 2.0 + UP * 0.9
    if cab:
        for k in (-1, 1):
            m.cut(Polygon([(-2.0, 0), (2.1, 0), (2.1, 1.3), (0.4, 5.6), (-0.6, 5.6), (-2.0, 1.2)]), top + UP * 0.25 + s * k * 1.15, d, UP, 0.06, PAINT, tint, solid=False)
        m.box(top + UP * 0.95 - d * 0.7, (2.4, 1.4, 2.1), PAINT, tint, x=d, solid=True)
        m.box(top + UP * 5.7, (1.3, 0.3, 2.6), PAINT, tint, x=d, solid=True)
        c = top + s * 2.0 + UP * 1.35 + d * 0.8
        m.box(c - UP * 0.95, (1.7, 0.1, 1.6), PAINT, tint, x=d, solid=True)
        m.box(c + UP * 1.0, (1.8, 0.1, 1.7), PAINT, tint, x=d)
        for i in (-1, 1):
            for k in (-1, 1):
                m.bar(c + d * i * 0.8 + s * k * 0.75 - UP, c + d * i * 0.8 + s * k * 0.75 + UP, 0.08, 0.08, PAINT, tint, caps=False)
        for a in (0.0, 0.8):
            m.wheel(top + UP * 5.95 + d * a, s, 0.34, 0.12, 0, IRON, 0, rim=0.08, hub=0.3, sides=14)
    return hinge, d


def king_posts(m, ship, x, z, h, tint=CREAM):
    """Pair of posts with their cross-tree, two booms and the stays: the skyline of an old freighter."""
    D = ship.D
    for s in (-1, 1):
        p = vec(x, D, z * s)
        m.lathe(p, [(0.62, 0), (0.5, 0.25), (0.44, 1.2), (0.40, h * 0.7), (0.30, h), (0.36, h + 0.05), (0.36, h + 0.3), (0.001, h + 0.42)], PAINT, tint, 14)
        m.collide_ring(p, 0.5, h, 8)
        m.lathe(p + UP * h, [(0.09, 0.3), (0.05, 3.4), (0.001, 3.5)], PAINT, tint, 7)
        m.anchor(p + UP * (h - 0.6))
        with m.steel(300):
            for dx, dz in ((-4.6, 0.4), (4.8, 0.6), (-1.6, 1.0)):
                e = vec(x + dx, D + 0.1, s * min(z + dz + 2.4, ship.half(x + dx, D) - 0.3))
                if ship.stands([e], 0.2):
                    m.cable(p + UP * (h - 0.4), e, 0.12, 0.028, IRON, 0, n=5, sides=4)
    a, b = vec(x, D + h * 0.86, -z), vec(x, D + h * 0.86, z)
    m.lattice(a, b, 0.7, 0.9, 1.0, 0.1, 0.05, PAINT, tint, solid=True)
    m.box((a + b) / 2 + UP * 0.6, (1.3, 0.08, 2.2), GRATE, 0, solid=True)
    m.anchor((a + b) / 2 - UP * 0.6)
    m.ladder(vec(x + 0.48, D + 0.1, z), vec(x + 0.48, D + h * 0.86 + 0.5, z), X, tint=OCHRE, cage=False)
    return a, b


def boom(m, foot, d, L, head, tint=OCHRE):
    """Derrick boom held by a wire from the cross-tree, its hook hanging."""
    foot, d = np.asarray(foot, float), unit(d)
    tip = foot + d * L
    m.limb([foot, foot + d * L * 0.3, foot + d * L * 0.7, tip], [0.12, 0.2, 0.19, 0.11], PAINT, tint, 10)
    m.wheel(tip - d * 0.2, unit(np.cross(UP, d)), 0.24, 0.12, 0, IRON, 0, rim=0.07, hub=0.2, sides=12)
    with m.steel(300):
        m.cable(head, tip, 0.3, 0.026, IRON, 0, n=6, sides=4)
        m.rod([foot + UP * 0.35, tip - d * 0.3 + UP * 0.2], 0.018, IRON, 0, 4)
    m.anchor(tip)
    return tip


def castle(b, ship, x0=9.0, x1=26.0):
    """Superstructure: five decks of cabins, the wheelhouse, its wings, the mast and the funnel."""
    m, rng = b.m, b.rng
    H, D = 2.75, ship.D
    aft = [9.0, 9.0, 11.0, 13.0, 14.5]
    wide = [9.4, 9.4, 8.6, 8.6, 7.6]
    white = CREAM

    def wall(p, q, y, h, holes, t=0.09):
        f = Flat(vec(p[0], y, p[1]), vec(q[0] - p[0], 0, q[1] - p[1]))
        W = np.hypot(q[0] - p[0], q[1] - p[1])
        poly = rect(0, 0, W, h)
        for g, kind in holes(W) if callable(holes) else holes:
            poly = poly.difference(g)
            m.loop(f, g, 0.035, PAINT, white)
            if kind == "glass" and rng.random() < 0.62:
                b.glass(f, *g.bounds, 0.05)
        m.cut(poly, f.O, f.U, UP, t, HULL, white, back=PAINT, back_tint=SAGE, solid=True, uv0=(p[0] + p[1], y))
        return f

    def cabins(first=1.2, step=2.15, w=0.72, h=0.86, sill=1.05, door=None):
        def fn(W):
            out = []
            u = first
            while u + w < W - 0.6:
                if door is not None and abs(u + w / 2 - door) < 1.2:
                    u = door + 1.0
                    out.append((soft(door - 0.46, 0.22, door + 0.46, 2.12, 0.16), "door"))
                    continue
                out.append((soft(u, sill, u + w, sill + h, 0.14), "glass"))
                u += step
            return out
        return fn
    trunk = 15.6             # inner wall carrying the ladder from deck to deck
    lad = (1.3, 2.7)         # z of the ladder well
    for k in range(5):
        y, a, w = D + H * k + 0.02, aft[k], wide[k]
        door = {0: 4.2, 1: 5.0, 2: 3.2, 3: 2.6, 4: 2.2}[k]
        wall((a, w), (x1, w), y, H, cabins(door=door))                          # starboard
        wall((x1, -w), (a, -w), y, H, cabins(door=(x1 - a) - door))             # port
        front = [(soft(w - z - 0.36, 1.05, w - z + 0.36, 1.91, 0.14), "glass") for z in (2.0, -0.2, -2.4)]        # between the two strips of ivy
        wall((x1, w), (x1, -w), y, H, front if k else [(soft(2 * w - 1.8, 0.22, 2 * w - 0.88, 2.12, 0.16), "door")])
        wall((a, -w), (a, w), y, H, cabins(first=1.6, step=2.7, door=w))
        # Inner wall and its ladder.
        wall((trunk, 6.0), (trunk, -6.0), y, H, [(rect(8.4, 0.02, 9.4, 2.1), "door"), (rect(1.4, 0.02, 2.4, 2.1), "door")], 0.06)
        # Deck above, wider than the cabins: galleries on three sides.
        top = D + H * (k + 1)
        wn, an = (wide[k + 1], aft[k + 1]) if k < 4 else (7.6, 17.0)
        edge = max(w, wn) + 1.25 if k < 4 else 0
        poly = rect(a - 0.9, -edge, x1 - 0.03, edge) if k < 4 else rect(a - 0.6, -7.9, x1 - 0.03, 7.9).union(rect(18.4, -11.6, x1 - 0.03, 11.6))
        poly = poly.difference(rect(trunk + 0.02, lad[0], trunk + 1.35, lad[1]))
        m.floor(poly, top, 0.1, RIVETED, 0, back=PAINT, back_tint=white, us=[12, 18, 24], solid=True)
        if k < 4:
            g = edge - 0.07
            m.rail([vec(x1 - 0.1, top, g), vec(a - 0.83, top, g), vec(a - 0.83, top, -g), vec(x1 - 0.1, top, -g)], tint=white, broken=0.14)
            for s in (-1, 1):              # stanchions under the galleries
                for x in np.arange(a, x1, 4.2):
                    m.bar(vec(x, top - H, s * g), vec(x, top - 0.1, s * g), 0.07, 0.07, PAINT, white, up=X, caps=False)
    m.ladder(vec(trunk + 0.12, D + 0.1, 2.0), vec(trunk + 0.12, D + H * 5 + 0.1, 2.0), X, tint=OCHRE, cage=False)

    # Wheelhouse: a band of windows, set back from the front so that a climber finds a ledge.
    y = D + H * 5
    for z0, z1 in ((-11.5, -7.4), (-3.8, 2.8), (7.2, 11.5)):
        m.rail([vec(x1 - 0.1, y, z0), vec(x1 - 0.1, y, z1)], tint=white, broken=0.1)
    edge, x1 = x1, x1 - 1.5
    band = lambda W: [(soft(u, 1.0, u + 1.12, 2.25, 0.1), "glass") for u in np.arange(0.35, W - 1.2, 1.32)]
    wall((17.0, 7.6), (x1, 7.6), y, 2.85, lambda W: [(soft(1.65, 0.10, 2.95, 2.2, 0.16), "door")] + [(g, k) for g, k in band(W) if g.bounds[0] > 3.2])   # it opens on the wing, past its rail
    wall((x1, -7.6), (17.0, -7.6), y, 2.85, lambda W: [(soft(W - 2.95, 0.10, W - 1.65, 2.2, 0.16), "door")] + [(g, k) for g, k in band(W) if g.bounds[2] < W - 3.2])
    wall((x1, 7.6), (x1, -7.6), y, 2.85, band)
    wall((17.0, -7.6), (17.0, 7.6), y, 2.85, [(soft(2.0, 1.1, 2.9, 2.0), "glass"), (soft(11.6, 1.1, 12.5, 2.0), "glass")])
    roof = y + 2.85
    m.floor(rect(16.5, -8.1, x1 + 0.7, 8.1).difference(rect(16.0, -3.6, 17.0, -2.4)), roof + 0.1, 0.1, RIVETED, 0, back=PAINT, back_tint=white, us=[20, 24], solid=True)
    m.rail([vec(16.6, roof + 0.1, -2.4), vec(16.6, roof + 0.1, 8.0), vec(x1 + 0.6, roof + 0.1, 8.0), vec(x1 + 0.6, roof + 0.1, -8.0),
            vec(16.6, roof + 0.1, -8.0), vec(16.6, roof + 0.1, -3.6)], tint=white, broken=0.1)
    for s in (-1, 1):                                                           # wings
        m.rail([vec(18.5, y, s * 7.9), vec(18.5, y, s * 11.5), vec(edge - 0.1, y, s * 11.5)], tint=white, broken=0.0, h=1.1)
        m.panel(vec(18.5, y, s * 11.5) if s > 0 else vec(edge - 0.1, y, s * 11.5), X * s, UP, edge - 0.1 - 18.5, 1.1, HULL, white, 0.05)
        for x in (19.2, edge - 0.6):
            m.bar(vec(x, y - 0.1, s * 11.3), vec(x, y - H * 1.2, s * 7.7), 0.12, 0.16, PAINT, white, caps=False)
        m.lathe(vec(23.4, y + 1.1, s * 11.0), [(0.07, -1.1), (0.07, 0.0), (0.22, 0.05), (0.22, 0.3), (0.001, 0.34)], BRASS, 0, 10)
    m.ladder(vec(16.86, y + 0.05, -3.0), vec(16.86, roof + 0.15, -3.0), -X, tint=OCHRE, cage=False)
    # Console, wheel and chart table.
    with m.steel(110):
        for z in np.arange(-4.5, 4.6, 1.5):
            m.box((x1 - 1.1, y + 0.55, z), (0.75, 1.1, 1.42), PAINT, SAGE, wear=0.4)
            m.bar(vec(x1 - 1.45, y + 1.1, z - 0.7), vec(x1 - 1.45, y + 1.1, z + 0.7), 0.5, 0.05, PAINT, GREY, up=unit(vec(-0.5, 1, 0)))
        m.lathe(vec(x1 - 2.4, y, 0), [(0.28, 0), (0.2, 0.2), (0.15, 0.95), (0.001, 1.05)], BRASS, 0, 12)
        m.wheel(vec(x1 - 2.55, y + 1.05, 0), X, 0.62, 0.05, 8, BRASS, 0, rim=0.06, hub=0.1, spoke=0.03, sides=24)
        for k in range(8):
            q = TAU * (k + 0.5) / 8
            m.rod([vec(x1 - 2.55, y + 1.05 + np.cos(q) * 0.6, np.sin(q) * 0.6), vec(x1 - 2.55, y + 1.05 + np.cos(q) * 0.82, np.sin(q) * 0.82)], 0.022, BRASS, 0, 5)
        for s in (-1, 1):                                                       # telegraphs
            m.lathe(vec(x1 - 2.2, y, 1.6 * s), [(0.2, 0), (0.1, 0.15), (0.09, 0.95), (0.001, 1.0)], BRASS, 0, 10)
            m.lathe(vec(x1 - 2.2, y + 1.15, 1.6 * s) - Z * 0.09, [(0.001, 0), (0.2, 0), (0.2, 0.18), (0.001, 0.18)], BRASS, 0, 16, axis=Z)
        m.box((18.3, y + 0.9, -4.6), (1.3, 0.09, 2.3), CORRODED, BROWN)
        for i in (-1, 1):
            for j in (-1, 1):
                m.bar(vec(18.3 + 0.55 * i, y, -4.6 + 1.05 * j), vec(18.3 + 0.55 * i, y + 0.88, -4.6 + 1.05 * j), 0.07, 0.07, CORRODED, BROWN, caps=False)
    m.collide_box(vec(x1 - 1.1, y + 0.55, 0), X, UP, Z, vec(0.38, 0.55, 5.2))
    m.collide_box(vec(18.3, y + 0.5, -4.6), X, UP, Z, vec(0.65, 0.45, 1.15))
    m.spot("relic", vec(18.3, y + 0.96, -4.6))
    m.spot("wheelhouse", vec(21.0, y + 0.05, 1.0))
    m.spot("vista", vec(23.0, roof + 0.15, 4.5))

    # Daylight inside, and what grows on the decks.
    m.glow(vec(19.6, y + 1.1, -3.8), 0.75, 9.0)
    m.glow(vec(19.6, y + 1.1, 3.8), 0.75, 9.0)
    for k in range(5):
        m.glow(vec(20.6, D + H * k + 1.3, 0), 0.6, 8.0)
        g = max(wide[k], wide[k + 1] if k < 4 else 7.6) + 1.2
        top = D + H * (k + 1)
        if k < 4:
            m.fringe(vec(x1, top - 0.08, -g), vec(aft[k], top - 0.08, -g), -Z, 4.2, 0.8, 0.3)
            m.fringe(vec(x1, top - 0.08, g), vec(aft[k], top - 0.08, g), Z, 1.6, 1.1, 0.5)
            m.fringe(vec(aft[k] - 0.9, top - 0.08, -g), vec(aft[k] - 0.9, top - 0.08, g), -X, 2.6, 1.0, 0.45)
            m.meadow(vec((aft[k] + x1) / 2 + 2, top + 0.02, g - 0.75), (x1 - aft[k]) / 2 - 2, 0.5, 1.0)
            m.meadow(vec((aft[k] + x1) / 2, top + 0.02, -g + 0.75), (x1 - aft[k]) / 2, 0.5, 1.2)
            m.meadow(vec((aft[k] + aft[k + 1]) / 2 - 0.5, top + 0.02, 0), 0.8 + (aft[k + 1] - aft[k]) / 2, 6.0, 1.1)
    m.meadow(vec(20.4, roof + 0.12, -3.4), 3.4, 4.0, 1.0)
    m.meadow(vec(18.6, roof + 0.12, 4.6), 1.8, 3.0, 1.15)
    for s in (-1, 1):
        m.meadow(vec(22.0, y + 0.02, s * 9.7), 3.0, 1.5, 1.1)
        m.fringe(vec(18.5, y - 0.08, s * 11.55), vec(edge, y - 0.08, s * 11.55), Z * s, 5.0, 0.7, 0.15)
        m.fringe(vec(edge, y - 0.08, s * 7.8), vec(edge, y - 0.08, s * 11.5), X, 3.4, 0.7, 0.3)
    m.fringe(vec(x1 + 0.7, roof, -8.0), vec(x1 + 0.7, roof, 8.0), X, 1.7, 0.9, 0.5)
    m.tree(vec(18.0, roof + 0.05, 6.4), 0.52)
    m.tree(vec(11.4, D + H * 2, -6.4), 0.62)
    m.bush(vec(24.4, roof + 0.08, -6.6), 0.8)
    m.bush(vec(15.4, D + H * 4, 5.2), 0.9)

    # Mast, radar, aerials.
    mast = vec(20.2, roof + 0.1, 0)
    for s in (-1, 1):
        m.pipe([mast + Z * 1.5 * s, mast + UP * 7.5 + Z * 0.15 * s], 0.13, PAINT, white, 8)
    m.pipe([mast - X * 2.0, mast + UP * 7.4], 0.1, PAINT, white, 8)
    m.pipe([mast + UP * 7.2, mast + UP * 14.5], 0.12, PAINT, white, 8)
    m.bar(mast + UP * 11.6 - Z * 2.2, mast + UP * 11.6 + Z * 2.2, 0.09, 0.1, PAINT, white)
    m.wheel(mast + UP * 9.0 + X * 0.35, X, 0.7, 0.09, 6, PAINT, WHITE, rim=0.05, hub=0.08, spoke=0.03, sides=20)
    m.bar(mast + UP * 6.0 - Z * 3.6, mast + UP * 6.0 + Z * 3.6, 0.12, 0.14, PAINT, white)
    m.bar(mast + UP * 4.0 + X * 0.6 - Z * 1.6, mast + UP * 4.05 + X * 0.6 + Z * 1.6, 0.14, 0.4, PAINT, WHITE)
    m.box(mast + UP * 3.66 + X * 0.1, (2.2, 0.08, 2.4), GRATE, 0)
    m.lathe(mast + UP * 3.7 + X * 0.6, [(0.2, 0), (0.2, 0.16)], PAINT, white, 10)
    m.collide_box(mast + UP * 4.0, X, UP, Z, vec(0.25, 4.0, 0.25))
    with m.fine():
        for s in (-1, 1):
            m.rod([mast + UP * 6.05 + Z * 3.4 * s, mast + UP * 8.4 + Z * 3.4 * s], 0.02, IRON, 0, 4)
            m.rod([mast + UP * 11.6 + Z * 2.0 * s, mast + UP * 14.2 + Z * 2.0 * s], 0.018, IRON, 0, 4)
    with m.steel(300):
        for s in (-1, 1):
            m.cable(mast + UP * 11.4, vec(16.8, roof + 0.2, 7.6 * s), 0.25, 0.022, IRON, 0, n=6, sides=4)
            m.cable(mast + UP * 11.4, vec(x1 + 0.5, roof + 0.2, 7.6 * s), 0.25, 0.022, IRON, 0, n=6, sides=4)
    m.anchor(mast + UP * 6.6)
    m.anchor(vec(21.0, y + 0.9, -11.7))

    # Funnel with two bands.
    f = vec(12.0, D + H * 3, 0)
    for lo, hi, tint in ((0, 6.0, ship.hull), (6.0, 7.5, OCHRE), (7.5, 9.0, WHITE), (9.0, 11.2, ship.hull)):
        m.lathe(f, [(2.0 - lo * 0.02, lo), (2.0 - hi * 0.02, hi)], RIVETED, tint, 28, squash=1.3)
    m.lathe(f + UP * 11.2, [(1.78, 0), (1.95, 0.05), (1.95, 0.4), (1.65, 0.45), (1.6, -1.6), (0.01, -1.6)], CORRODED, 0, 28, squash=1.3)
    for k in (-0.8, 0.6):
        m.pipe([f + UP * 9.6 + X * k, f + UP * 12.8 + X * k], 0.38, CORRODED, 0, 12, open_end=True)
    m.collide_ring(f, 2.0, 11.2, 14, lid=-0.4)
    m.anchor(f + UP * 12.2)
    m.bush(f + UP * 10.2 + Z * 0.9, 1.0)
    m.fringe(f + UP * 11.5 - Z * 2.0 - X * 1.2, f + UP * 11.5 - Z * 2.0 + X * 1.2, -Z, 4.5, 0.5, 0.1)

    # Lifeboat still hanging on the high side; empty davits on the other.
    for s in (-1, 1):
        for x in (18.2, 23.4):
            p = vec(x, D + H * 2, s * 9.2)
            m.pipe([p, p + UP * 2.6, p + UP * 3.7 + Z * s * 0.7, p + UP * 3.8 + Z * s * 2.1], 0.11, PAINT, white, 8, radius=1.0)
            with m.fine():
                e = p + UP * 3.7 + Z * s * 2.1
                m.rod([e, e - UP * (1.0 if s > 0 else 3.4) + X * (0 if s > 0 else 0.3)], 0.02, IRON, 0, 4)
    skiff(m, vec(20.8, D + H * 2 + 0.9, 11.2), X, UP, 6.4, 2.1, 1.05, ORANGE, steel=True)
    # The way up seen from the deck: ivy over the front of the castle.
    m.climb(vec(edge + 0.02, D + H * 2.5 + 0.1, 5.0), X, -Z, 2.0, H * 2.5 + 0.2, "ivy")
    m.climb(vec(edge + 0.02, D + H * 2.5 + 0.1, -5.6), X, -Z, 1.6, H * 2.5 + 0.2, "ivy")


def skiff(m, c, x, y, L, B, H, tint, steel=False, broken=0.0, boards=True, seed=0):
    """Open boat: c = middle of the keel, x towards the bow. Wooden unless `steel`."""
    if not steel:
        with m.on("wall"):
            return _skiff(m, c, x, y, L, B, H, WOOD[tint], PLANKS, 0, broken, boards, seed)
    return _skiff(m, c, x, y, L, B, H, tint, PAINT, tint, broken, boards, seed)


def _skiff(m, c, x, y, L, B, H, tint, layer, inner, broken, boards, seed):
    x = unit(x)
    y = unit(np.asarray(y, float) - x * (np.asarray(y, float) @ x))
    z = np.cross(x, y)
    n, k = 15, 13
    t = np.linspace(-1, 1, n)
    a = np.linspace(-1, 1, k)
    P = np.zeros((k, n, 3))
    for i, q in enumerate(a):              # rows from port gunwale round the keel to starboard
        w = B / 2 * np.clip(1 - np.where(t > 0, t, -t * 0.82) ** 2.4, 0, 1) ** 0.75
        h = H * (1 + 0.42 * np.where(t > 0, t, -t * 0.6) ** 2)
        ang = q * np.pi / 2
        lift = H * 0.42 * np.abs(t) ** 3
        P[i] = c + x * (t * L / 2)[:, None] + z * (w * np.sign(q) * np.abs(np.sin(ang)) ** 0.8)[:, None] + y * (lift + (h - lift) * (1 - np.cos(ang)) ** 1.15)[:, None]
    keep = np.ones((k - 1, n - 1), bool)
    if broken:
        keep = np.random.default_rng(seed + 5).random((k - 1, n - 1)) > broken
        keep[k // 2 - 1:k // 2 + 1] = True
    # du goes from port to starboard through the keel, dv towards the bow: the outside is on -(du x dv).
    m.skin(P, layer, tint, back=(layer, inner), flip=True, wear=0.4, keep=keep, solid=True, every=(2, 3))
    for s in (0, -1):
        for p, q in zip(P[s][:-1], P[s][1:]):
            m.bar(p, q, 0.09, 0.06, layer, tint, up=y, caps=False, wear=0.6)
    if boards:
        for f in (-0.45, 0.0, 0.42):
            w = B / 2 * (1 - abs(f) ** 2.4) ** 0.75 * 0.93
            p = c + x * f * L / 2 + y * H * 0.68
            m.bar(p - z * w, p + z * w, 0.24, 0.04, layer, inner, up=y, wear=0.6)


def containers(m, items):
    """[(centre of the floor), yaw, tilt about x, tilt about its length, tint, length, doors]"""
    for c, yaw, pitch, roll, tint, length, doors in items:
        R = rot(UP, np.radians(yaw)) @ rot(Z, np.radians(pitch)) @ rot(X, np.radians(roll))
        m.container((np.asarray(c, float), R @ X, R @ UP), tint, length, doors)


def frames():
    """Where the two halves lie in the bay, from the centre of the place."""
    axis = unit(vec(-120, 0, -54))
    side = np.cross(axis, UP)                      # starboard, towards the coast

    def lay(yaw, heel, pitch, pin, at):
        a = rot(UP, np.radians(yaw)) @ axis
        s = np.cross(a, UP)
        x = np.cos(np.radians(pitch)) * a + np.sin(np.radians(pitch)) * UP
        up = np.cos(np.radians(heel)) * UP - np.sin(np.radians(heel)) * s
        return Frame(x, up, pin, at)
    stern = lay(0, 26, 2.4, vec(29.5, -13.0, 27.5), (40, 0, -11.5))
    bow = lay(-7, 20, 8.2, vec(-35.0, -7.4, -3.0), (113, 0, -11.5))
    return stern, bow


def cargo(out):
    stern, bow = frames()
    colours = [OXIDE, NAVY, OCHRE, SAGE, BRICKRED, TEAL, GREY, ORANGE, CREAM]

    # ---- stern half
    b = Hall(41)
    m = b.m
    ship = Ship(m)
    ship.field.cut((78.5, 6, 0), (1, 0.16, 0.10), 2.6)
    ship.field.bite((64, 3.0, 11.0), (4.2, 3.0, 3.0), 0.3)            # hole in the flank that faces the coast
    ship.field.bite((43, 13.6, -11.6), (2.2, 1.6, 1.2), 0.2)
    with m.steel():
        ship.plating(0.0, 82.0)
        ship.deck(0.0, 82.0, [(33.0, -7.2, 50.0, 7.2), (57.0, -7.2, 75.0, 7.2), (29.15, 3.9, 30.7, 5.3), (53.15, 5.1, 54.7, 6.5)])      # hatches, manholes
        # Transom, sternpost, rudder.
        ys = np.array([5.4, 6.4, 7.5, 9.0, 11.0, 13.0, 14.15])
        w = ship.half(np.zeros(7), ys)
        xs = ship.along(np.zeros(7), ys)
        P = np.stack([np.stack([xs, ys, w * k], 1) for k in (-1, -0.5, 0, 0.5, 1)], 1)
        m.skin(P, HULL, TEAL, back=(CORRODED, 0), flip=True, solid=True)
        m.bar(vec(8.9, 0.2, 0), vec(3.8, 6.8, 0), 0.4, 0.5, HULL, OXIDE)
        m.cut(Polygon([(0.4, 0.8), (4.6, 0.6), (5.2, 6.6), (1.6, 7.0)]), vec(0, 0, 0.12), X, UP, 0.24, HULL, OXIDE, solid=False)
        ship.tanktop(29.0, 82.0)
        ship.bones(30.0, 80.0)
        ship.bulkhead(29.0, 1.7, ship.D, face=1)
        ship.bulkhead(53.0, 1.7, ship.D, hole=(1.6, 6.4, 2.1, 2.6), face=1)
        for h in ((33.0, -7.2, 50.0, 7.2), (57.0, -7.2, 75.0, 7.2)):
            ship.coaming(h)
        for x in np.arange(30.0, 80.0, 2.5):                         # deck beams beside and between the hatches
            for s in (-1, 1):
                full = 50.0 < x < 57.0 or x < 33.0
                p, q = vec(x, ship.D - 0.3, s * (0.0 if full else 7.2)), vec(x, ship.D - 0.3, s * 11.35)
                if ship.stands([p, q], 0.4):
                    m.bar(p, q, 0.06, 0.42, CORRODED, 0, caps=False)
        castle(b, ship)
        # Poop: winches, bitts, vents, rails.
        for x, z in ((3.0, 6.0), (3.0, -6.0), (30.5, 9.8), (30.5, -9.8), (54.5, 9.8), (54.5, -9.8)):
            ship.bitts(x, z)
        for x, z, yaw in ((27.6, 6.6, 0.3), (29.8, -4.0, -0.4), (56.2, 4.2, 2.5), (52.0, -6.6, 1.0), (6.0, 3.0, 3.1), (6.0, -3.2, 2.6)):
            ship.cowl(x, z, m.rng.uniform(1.4, 2.4), 0.42, yaw)
        # Crane between the holds, its jib still up.
        hinge, d = deck_crane(m, vec(53.6, ship.D, 1.0), 6.4, np.radians(158))
        tip = hinge + unit(d * np.cos(0.62) + UP * np.sin(0.62)) * 24.0
        m.lattice(hinge, tip, 1.5, 1.3, 1.6, 0.14, 0.06, PAINT, OCHRE, taper=0.45)
        m.wheel(tip, np.cross(UP, d), 0.42, 0.16, 0, IRON, 0, rim=0.1, hub=0.36, sides=16)
        head = vec(53.6, ship.D + 6.4 + 6.0, 1.0)
        with m.steel(260):
            for k in (-0.35, 0.35):
                m.cable(head + np.cross(UP, d) * k + d * 0.6, tip + np.cross(UP, d) * k, 0.35, 0.03)
            e = tip - UP * 8.5
            m.cable(tip + d * 0.4, e, 0.0, 0.03, n=3)
            m.box(e - UP * 0.3, (0.5, 0.7, 0.35), PAINT, OCHRE, x=d)
            m.rod([e - UP * 0.6, e - UP * 1.1, e - UP * 1.4 + d * 0.28, e - UP * 1.1 + d * 0.45], 0.06, IRON, 0, 6)
        m.anchor(tip - UP * 0.5)
        m.anchor(hinge + (tip - hinge) * 0.45)
        # Hatch covers pushed to one end, one of them fallen in.
        for i, (x, lean) in enumerate(((50.4, 78), (51.0, 80), (75.4, 74))):
            a = np.radians(lean)
            m.panel(vec(x, ship.D + 1.25, 6.9), -Z, vec(np.cos(a), np.sin(a), 0), 13.8, 2.9, RIVETED, SAGE, 0.12, solid=True, tops=True)
        a = np.radians(-38)
        m.panel(vec(32.8, ship.D + 1.33, 6.6), -Z, vec(np.cos(a), np.sin(a), 0), 13.2, 9.5, RIVETED, SAGE, 0.14, solid=True, tops=True)
        # Cargo gone downhill with the list.
        D = ship.D
        containers(m, [
            ((36.8, D, -9.9), 1, 0, 0, OXIDE, 6.06, "closed"), ((43.4, D, -9.9), -2, 0, 0, SAGE, 6.06, "closed"),
            ((37.6, D + 2.59, -10.4), 5, 0, 9, OCHRE, 6.06, "ajar"), ((61.2, D, -9.8), 0, 0, 0, NAVY, 6.06, "closed"),
            ((68.2, D, -9.9), 3, 0, 0, BRICKRED, 6.06, "open"), ((62.8, D + 2.59, -9.6), -6, 0, 4, CREAM, 6.06, "closed"),
            ((60.0, 1.85, -7.6), 88, 0, 0, OCHRE, 6.06, "closed"), ((62.9, 1.85, -6.9), 84, 0, 0, TEAL, 6.06, "closed"),
            ((60.6, 4.44, -7.2), 60, 0, 6, BRICKRED, 6.06, "open"), ((67.0, 1.85, -7.0), 20, 0, 0, GREY, 6.06, "closed"),
            ((62.5, 7.05, -5.6), 78, 14, 0, NAVY, 6.06, "closed"), ((36.0, 1.85, -7.2), 90, 0, 0, SAGE, 6.06, "closed"),
            ((38.8, 1.85, -6.6), 80, 0, 0, OXIDE, 6.06, "closed"), ((44.0, 1.85, -8.0), 5, 0, 0, OCHRE, 12.19, "closed"),
            ((37.4, 4.44, -6.9), 86, 0, 0, CREAM, 6.06, "ajar"), ((44.6, 4.44, -7.6), 14, 0, 5, NAVY, 6.06, "closed")])
        # Way out of the hold: rungs on the after bulkhead and on the one between the holds.
        m.ladder(vec(29.35, 1.8, 4.6), vec(29.35, D + 0.05, 4.6), X, tint=OCHRE, cage=False)
        m.ladder(vec(53.35, 1.8, 5.8), vec(53.35, D + 0.05, 5.8), X, tint=OCHRE, cage=False)
        ship.torn(78.0, 1)
        m.spot("hold", vec(33.0, 1.9, 6.0))
        m.spot("hatch", vec(31.0, D + 0.1, 5.0))
        m.spot("poop", vec(4.5, D + 0.1, 0.5))
        # Grass, vines and trees have the ship now.
        holds = [(33.0, -7.2, 50.0, 7.2), (57.0, -7.2, 75.0, 7.2)]
        ship.greens(26.5, 80.0, holds + [(29.0, 3.8, 30.8, 5.4), (52.0, -0.6, 55.2, 2.6)], 1.05)
        ship.greens(0.8, 9.0, [], 1.0)
        for c, d in (((26.5, 45.0), 6.0), ((47.0, 74.0), 7.0)):
            m.fringe(ship.shape(c[0], -ship.S), ship.shape(c[1], -ship.S), -Z, d, 0.75, 0.3)
        m.fringe(ship.shape(1.0, -ship.S), ship.shape(9.0, -ship.S), -Z, 6.0, 0.8, 0.3)
        for h in holds:
            m.fringe(vec(h[0] + 0.5, D + 1.2, 7.1), vec(h[2] - 0.5, D + 1.2, 7.1), -Z, 5.0, 0.8, 0.3)
            m.fringe(vec(h[0] + 0.05, D + 1.2, -7.0), vec(h[0] + 0.05, D + 1.2, 7.0), X, 3.4, 0.9, 0.4)
            m.glow(vec((h[0] + h[2]) / 2, 8.5, 1.0), 2.2, 13.0)
            m.glow(vec((h[0] + h[2]) / 2 + 5, 5.5, 8.0), 1.2, 8.0)
        m.fringe(hinge + (tip - hinge) * 0.08, hinge + (tip - hinge) * 0.72, -Z, 3.8, 0.55, 0.2)
        for u, w, depth in ((28.0, 3.4, 5.5), (33.5, 2.6, 3.4), (40.0, 4.6, 8.6), (47.0, 2.4, 3.0), (53.0, 4.0, 6.8), (69.5, 3.4, 4.6), (74.0, 2.4, 3.2), (13.0, 2.6, 4.4), (4.0, 3.2, 4.8)):
            ship.drape(u, w, depth)
        for kind, p in (("copper", (31.6, D + 0.02, 8.6)), ("copper", (24.6, D + 0.05, 1.5)), ("herb", (54.8, D + 0.02, -8.2)), ("honey", (13.6, D + 2.75 * 4 + 0.02, 6.4)),
                        ("mushroom", (17.2, D + 2.76, -3.5)), ("mushroom", (22.5, D + 5.52, 6.5))):
            m.pick(kind, *p)
        for x, z, s in ((52.4, 8.4, 0.92), (55.4, -8.6, 0.6), (4.4, 2.6, 0.72), (75.8, 9.0, 0.6), (43.6, 9.6, 0.5)):
            m.tree(vec(x, D, z), s)
        for x, z, s in ((56.0, -4.8, 0.9), (28.2, 9.4, 1.0), (31.6, 1.0, 0.8), (38.0, 9.6, 0.9), (62.0, 9.4, 1.0), (70.0, 9.8, 0.8), (7.0, -5.4, 0.9), (47.8, 9.0, 1.0)):
            m.bush(vec(x, D, z), s)
        # Posts and booms between the castle and the first hold.
        a, c = king_posts(m, ship, 31.9, 8.3, 14.5)
        boom(m, vec(32.4, D + 1.6, 8.3), vec(0.80, 0.62, -0.20), 17.0, c + UP * 0.4)
        boom(m, vec(32.4, D + 1.6, -8.3), vec(0.62, 0.34, -0.62), 15.0, a + UP * 0.4)
        m.fringe(a - UP * 0.5, c - UP * 0.5, X, 4.0, 0.6, 0.25)
    # Seen by the hunter's compass: the frame is saved with the model.
    m.meta["frame"] = stern.data()
    m.finish(out, "cargo_poupe", rays=36)

    # ---- bow half
    b = Hall(43)
    m = b.m
    ship = Ship(m)
    ship.field.cut((88.0, 6, 0), (-1, 0.12, -0.12), 2.6)
    ship.field.bite((100.2, 14.0, -11.4), (2.4, 1.9, 1.4), 0.25)      # bulwark crushed under the fallen jib
    ship.field.bite((112, 2.6, 11.0), (3.0, 2.4, 2.6), 0.3)
    with m.steel():
        ship.plating(84.0, ship.L - 0.12)
        q = ship.shape(np.full(12, ship.L - 0.1), np.linspace(ship.s2, ship.S + 1.4, 12))
        for a, c in zip(q[:-1], q[1:]):
            m.bar(a, c, 0.32, 0.3, PAINT, TEAL if a[1] > ship.BOOT else OXIDE, up=X, caps=False, solid=True)
        h1, h2 = (84.0, -7.2, 96.0, 7.2), (103.5, -7.0, 118.5, 7.0)
        ship.deck(84.0, 122.5, [h1, h2, (98.2, -4.3, 99.8, -2.5), (119.2, 2.9, 120.9, 4.3)])
        ship.tanktop(84.0, 121.0)
        ship.bones(86.0, 121.0)
        ship.bulkhead(100.0, 1.7, ship.D, hole=(4.6, 5.4, 1.8, 2.2), face=-1)
        ship.bulkhead(121.0, 1.7, ship.D, face=-1)
        ship.coaming(h1)
        ship.coaming(h2)
        for x in np.arange(87.5, 121.0, 2.5):
            for s in (-1, 1):
                full = 96.0 < x < 103.5 or x > 118.5
                w = float(ship.half(x, ship.D)) - 0.15
                p, r = vec(x, ship.D - 0.3, s * (0.0 if full else 7.2)), vec(x, ship.D - 0.3, s * w)
                if w > 7.5 and ship.stands([p, r], 0.4):
                    m.bar(p, r, 0.06, 0.42, CORRODED, 0, caps=False)
        # Forecastle: a deck higher, closed by a wall with two doors.
        top = ship.D + 2.6
        us = np.linspace(122.0, ship.L - 0.2, 16)
        rows = np.array([ship.S, ship.S + 0.8, ship.S + 1.45, ship.S + 2.4])
        for s in (-1, 1):
            m.skin(ship.shape(us[None], s * rows[:, None]), PAINT, TEAL, back=(CORRODED, 0), flip=s > 0, solid=True, every=(3, 3))
            q = ship.shape(us, s * rows[-1])
            for a, c in zip(q[:-1], q[1:]):
                m.bar(a, c, 0.2, 0.08, PAINT, TEAL, caps=False, wear=0.6)
        w = ship.half(us, top) - 0.03
        xs = ship.along(us, top)
        m.floor(Polygon(np.concatenate([np.stack([xs, -w], 1), np.stack([xs, w], 1)[::-1]])).buffer(0), top, 0.09, RIVETED, 0, us=[128, 133], solid=True)
        w0 = float(ship.half(122.0, ship.D))
        f = Flat(vec(122.0, ship.D, -w0), Z)
        W = 2 * w0
        gaps = [soft(W * 0.28 - 0.46, 0.2, W * 0.28 + 0.46, 2.1), soft(W * 0.72 - 0.46, 0.2, W * 0.72 + 0.46, 2.1)]
        m.cut(rect(0, 0, W, 2.6).difference(shapely.union_all(gaps)), f.O, f.U, UP, 0.08, HULL, CREAM, back=PAINT, back_tint=SAGE, solid=True)
        for g in gaps:
            m.loop(f, g, 0.04, PAINT, CREAM)
        m.ladder(vec(121.85, ship.D + 0.1, 0.0), vec(121.85, top + 0.05, 0.0), -X, tint=OCHRE, cage=False)
        # Windlass, chains, anchors.
        c = vec(127.4, top + 0.75, 0)
        m.pipe([c - Z * 2.6, c + Z * 2.6], 0.2, CAST, 0, 12)
        for z in (-2.2, -0.8, 0.8, 2.2):
            m.wheel(c + Z * z, Z, 0.62, 0.34, 0, CAST, 0, rim=0.2, hub=0.5, sides=18)
            m.box(c + Z * (z * 0.72) - UP * 0.4, (0.9, 0.75, 0.2), CAST, 0)
        m.collide_box(c, X, UP, Z, vec(0.6, 0.6, 2.5))
        for s in (-1, 1):
            a = c + Z * 0.8 * s + X * 0.5 + UP * 0.1
            hole = ship.shape(131.2, s * (ship.s3 - 0.8))
            links = [a, vec(130.4, top + 0.25, 1.5 * s), hole * vec(1, 1, 0.75)]
            with m.steel(150):
                chain(m, links)
            m.lathe(hole - Z * 0.25 * s, [(0.32, 0), (0.55, 0.2), (0.6, 0.42), (0.34, 0.5)], CAST, 0, 16, axis=vec(0.35, -0.35, s))
        down = unit(bow.turn(vec(0, -1, 0)))
        a = ship.shape(131.2, -(ship.s3 - 0.8))
        with m.steel(260):
            end = bow.into(Land("cargo").p(-66.0, 4.0, 0.25))
            mid = (a + end) / 2 + down * 1.6
            chain(m, bezier(a, mid, end, 12))
        anchor_iron(m, end, -unit(end - mid), down)
        ship.bitts(125.0, 3.4, top)
        ship.bitts(125.0, -3.4, top)
        m.rail([vec(122.1, top, -7.4), vec(122.1, top, -0.7)], tint=CREAM)
        m.rail([vec(122.1, top, 0.7), vec(122.1, top, 7.4)], tint=CREAM)
        # Foremast with its crow's nest; the stays run to the stem and the sides.
        foot = vec(124.6, top, 0)
        m.lathe(foot, [(0.6, 0), (0.46, 0.3), (0.40, 1.5), (0.32, 10.0), (0.22, 15.0), (0.12, 19.0), (0.001, 19.1)], PAINT, CREAM, 14)
        m.collide_ring(foot, 0.44, 9.6, 8)
        nest = foot + UP * 9.6
        m.lathe(nest, [(0.34, -0.5), (1.05, 0.0), (1.05, 0.08), (0.34, 0.08)], RIVETED, CREAM, 16)
        m.collide_ring(nest - UP * 0.02, 1.05, 0.1, 12, lid=0.0)
        m.rail([nest + UP * 0.08 + vec(np.cos(q), 0, np.sin(q)) for q in np.radians(np.arange(205, 516, 28))], tint=CREAM, broken=0.0, h=1.0)
        m.ladder(foot + UP * 0.1 - X * 0.5, nest - X * 0.5 + UP * 0.12, -X, tint=OCHRE, cage=False)
        m.bar(foot + UP * 14.0 - Z * 3.0, foot + UP * 14.0 + Z * 3.0, 0.13, 0.15, PAINT, CREAM)
        m.anchor(foot + UP * 13.6)
        with m.steel(300):
            m.cable(foot + UP * 15.0, vec(137.0, top + 0.3, 0), 0.4, 0.03, IRON, 0, n=8, sides=4)
            for s in (-1, 1):
                for dx in (-2.0, 1.5):
                    m.cable(foot + UP * 14.0, vec(124.6 + dx, top + 0.1, s * (float(ship.half(124.6 + dx, top)) - 0.3)), 0.15, 0.026, IRON, 0, n=6, sides=4)
                m.cable(foot + UP * 14.6, vec(103.0, ship.D + 0.2, 9.8 * s), 1.6, 0.026, IRON, 0, n=10, sides=4)
        m.fringe(foot + UP * 13.9 - Z * 2.8, foot + UP * 13.9 + Z * 2.8, X, 3.0, 0.5, 0.2)
        m.spot("nest", nest + UP * 0.1 + X * 0.7)
        m.spot("vista", vec(132.4, top + 0.05, 0.0))
        m.spot("fore", vec(124.0, top + 0.05, 1.0))
        # The forward crane has fallen over the low side: its jib is the gangway from the shallows.
        hinge, d = deck_crane(m, vec(101.4, ship.D, 1.6), 3.4, np.radians(-96), cab=False)
        flat = unit(bow.turn(np.cross(UP, bow.x) * -1))
        flat = flat if flat[2] < 0 else -flat
        go = unit(flat * np.cos(np.radians(24)) + down * np.sin(np.radians(24)) + bow.turn(unit(vec(-1, 0, 0.1))) * 0.12)
        a = vec(101.3, ship.D + 1.7, -2.6)
        e = a + go * 27.0
        m.lattice(a, e, 1.7, 1.2, 1.7, 0.15, 0.07, PAINT, OCHRE, up=-down, taper=0.7)
        m.slab(a - down * 0.64, a + go * 26.0 - down * 0.5, 0.95, 0.05, GRATE, OCHRE, up=-down, solid=True)
        m.anchor(a + go * 9.0 - down * 0.7)
        for k in (0.2, 0.5):
            with m.steel(200):
                m.cable(a + go * 27 * k, vec(102.5, ship.D + 0.1, -5.0), 0.5, 0.03)
        D = ship.D
        containers(m, [
            ((107.0, D, -9.4), 2, 0, 0, BRICKRED, 6.06, "closed"), ((114.0, D, -8.6), 12, 0, 0, OCHRE, 6.06, "ajar"),
            ((108.6, D + 2.59, -9.0), -8, 0, 8, TEAL, 6.06, "closed"), ((90.5, D, -9.8), 0, 0, 0, SAGE, 6.06, "closed"),
            ((106.6, 1.85, -6.4), 86, 0, 0, CREAM, 6.06, "closed"), ((109.6, 1.85, -6.0), 92, 0, 0, NAVY, 6.06, "open"), ((107.6, 4.44, -5.4), 70, 0, 0, OXIDE, 6.06, "closed"),
            ((113.4, 1.85, -5.0), 40, 0, 0, OCHRE, 6.06, "closed"), ((110.4, 7.05, -4.0), 80, 18, 0, GREY, 6.06, "closed"), ((92.4, 1.85, -7.2), 90, 0, 0, OXIDE, 6.06, "closed")])
        m.ladder(vec(120.6, 1.8, 3.6), vec(120.6, D + 0.05, 3.6), -X, tint=OCHRE, cage=False)
        m.climb(vec(100 - 0.22, D / 2 + 0.95, -3.4), -X, Z, 0.8, D / 2 - 0.85, "ivy")
        for x, z, yaw in ((101.5, 6.6, 0.4), (97.2, -6.2, 3.0), (120.2, 5.2, 0.2), (120.0, -5.4, 0.7)):
            ship.cowl(x, z, m.rng.uniform(1.3, 2.0), 0.4, yaw)
        for x, z in ((97.6, 9.8), (119.6, 7.6)):
            ship.bitts(x, z)
        ship.torn(88.0, -1)
        ship.greens(85.0, 121.6, [h1, h2, (98.0, -4.4, 100.0, -2.4), (119.0, 2.8, 121.0, 4.4), (99.6, -0.2, 103.2, 3.4)], 1.05)
        ship.greens(122.4, 135.6, [], 1.0, top, 0.7)
        for u0, u1, l in ((89.0, 98.0, 5.0), (103.0, 121.5, 7.0)):
            m.fringe(ship.shape(u0, -ship.S), ship.shape(u1, -ship.S), -Z, l, 0.75, 0.3)
        for s, l in ((-1, 7.0), (1, 3.0)):
            for u in np.arange(122.5, 134.0, 2.3):
                m.fringe(ship.shape(u, s * (ship.S + 2.4)), ship.shape(u + 2.3, s * (ship.S + 2.4)), vec(0.3, 0, s), l, 0.8, 0.35)
        m.fringe(vec(121.9, top, -7.0), vec(121.9, top, 7.0), -X, 2.4, 0.8, 0.35)
        m.fringe(a + go * 3 - down * 0.2, a + go * 20 - down * 0.2, bow.turn(unit(vec(-1, 0, 0))), 3.2, 0.6, 0.3)
        for h in (h1, h2):
            m.fringe(vec(h[0] + 1.5, D + 1.2, h[3] - 0.1), vec(h[2] - 0.5, D + 1.2, h[3] - 0.1), -Z, 5.0, 0.8, 0.3)
            m.fringe(vec(h[2] - 0.05, D + 1.2, -6.8), vec(h[2] - 0.05, D + 1.2, 6.8), -X, 3.4, 0.9, 0.4)
            m.glow(vec((h[0] + h[2]) / 2, 8.5, 1.0), 2.2, 13.0)
        m.glow(vec(111.0, 5.5, 7.5), 1.3, 8.0)
        for u, w, depth in ((92.5, 3.0, 4.6), (97.6, 4.6, 7.6), (105.0, 2.6, 3.6), (116.0, 3.8, 6.4), (120.6, 2.4, 3.0)):
            ship.drape(u, w, depth)
        # The great tree of the second hold: it took root on the high side, its crown comes out of the hatch.
        m.tree(vec(112.6, 1.8, 5.6), 1.55)
        m.meadow(vec(112.0, 1.82, 7.6), 7.0, 1.6, 1.1)
        m.meadow(vec(92.5, 1.82, 8.0), 5.0, 1.4, 1.0)
        for kind, p in (("herb", (98.0, D + 0.02, 5.6)), ("copper", (125.6, top + 0.02, -1.8)), ("mushroom", (115.0, 1.78, 8.6)), ("crystal", (94.0, 1.78, 8.8)), ("honey", (123.2, D + 0.02, 3.8))):
            m.pick(kind, *p)
        for x, z, s in ((98.4, 8.6, 0.94), (120.4, -5.4, 0.55), (97.6, -8.4, 0.52)):
            m.tree(vec(x, D, z), s)
        for x, z, s in ((120.2, 0.8, 0.8), (89.6, 9.6, 0.9), (101.6, 9.4, 1.0), (108.0, 8.8, 0.8)):
            m.bush(vec(x, D, z), s)
        m.tree(vec(127.6, top, 4.4), 0.6)
        m.bush(vec(131.4, top, -1.6), 0.7)
    m.meta["frame"] = bow.data()
    m.finish(out, "cargo_proue", rays=36)
    cargo_spill(out)
    cargo_far(out, stern, bow)


def chain(m, pts, link=0.42):
    pts = np.asarray(pts, float)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    for i, s in enumerate(np.arange(0, run[-1], link * 0.72)):
        p = vec(*[np.interp(s, run, pts[:, k]) for k in range(3)])
        q = vec(*[np.interp(min(s + link, run[-1]), run, pts[:, k]) for k in range(3)])
        d = unit(q - p + 1e-9)
        side = unit(np.cross(d, UP if abs(d[1]) < 0.9 else X))
        side = side if i % 2 else np.cross(d, side)
        w, r = link * 0.26, link * 0.105
        c = p + d * link / 2
        h = link / 2 - w - r * 0.4
        loop = [c + d * (h * np.sign(np.cos(q)) + np.cos(q) * w) + side * np.sin(q) * w for q in np.radians([20, 60, 120, 160, 200, 240, 300, 340, 380])]
        m.rod(loop, r, IRON, 0, 5)


def anchor_iron(m, p, shank, down):
    """Stockless anchor lying where the chain ends."""
    s = unit(np.cross(shank, down))
    m.bar(p, p - shank * 2.2, 0.24, 0.24, CAST, 0, up=-down)
    c = p - shank * 2.2
    m.bar(c - s * 0.95, c + s * 0.95, 0.42, 0.38, CAST, 0, up=-down)
    for k in (-1, 1):
        a = c + s * 0.8 * k
        m.bar(a, a + shank * 1.3 - down * 0.45, 0.2, 0.36, CAST, 0, up=-down)
    m.collide_box(c, s, -down, np.cross(s, -down), vec(1.0, 0.3, 0.4))


def cargo_spill(out):
    """Containers strewn between the wreck and the beach: stepping stones, some of them afloat."""
    land = Land("cargo")
    m = Works(47)
    items = []
    for x, z, yaw, pitch, roll, tint, length, doors, float_ in (
            (-60, 14, 30, 4, 6, OCHRE, 6.06, "closed", None), (-52, 21, -20, -6, 3, OXIDE, 6.06, "closed", 0.9), (-45, 27, 70, 5, -8, SAGE, 6.06, "open", 1.1),
            (-34, 30, 10, 3, 14, CREAM, 6.06, "closed", 0.8), (-22, 36, -35, -9, 5, NAVY, 12.19, "closed", 1.0), (-8, 40, 60, 12, 0, BRICKRED, 6.06, "closed", 0.7),
            (6, 45, 15, 4, -7, TEAL, 6.06, "ajar", 1.0), (-64, -4, 80, 0, 5, GREY, 6.06, "closed", None), (-69, 6, 12, 0, 22, BRICKRED, 6.06, "open", None),
            (-14, -16, 25, 8, 4, OCHRE, 6.06, "closed", 0.6), (2, -10, -50, -10, 9, SAGE, 6.06, "closed", 0.8)):
        y = float(land(x, z)) - 0.35 if float_ is None else WATER - 2.59 + float_
        items.append((vec(x, y, z), yaw, pitch, roll, tint, length, doors))
    with m.steel():
        containers(m, items)
        # A slope of wreckage in the gap between the two halves.
        rng = m.rng
        for _ in range(26):
            x, z = rng.uniform(-14, 4), rng.uniform(2, 24)
            y = float(land(x, z))
            a = vec(x, y + rng.uniform(-0.3, 0.5), z)
            d = unit(vec(rng.normal(), rng.uniform(0.0, 0.7), rng.normal()))
            if rng.random() < 0.5:
                m.girder(a, a + d * rng.uniform(3, 8), 0.45, 0.25, CORRODED, 0)
            else:
                u = unit(np.cross(d, UP))
                m.panel(a, d, unit(np.cross(d, u) + u * 0.5), rng.uniform(2, 4.5), rng.uniform(1.5, 3), HULL, rng.choice([TEAL, OXIDE]), 0.05, solid=True)
    m.finish(out, "cargo_epars", rays=24, ground=False)


def cargo_far(out, stern, bow):
    """Silhouette for the horizon."""
    m = Works(5)
    with m.steel():
        for fr, u0, u1 in ((stern, 0.0, 78.0), (bow, 88.0, Ship.L - 0.1)):
            ship = Ship(m)
            s = np.array([-ship.S, -ship.s2 - 4.5, -ship.s2, -ship.s1, ship.s1, ship.s2, ship.s2 + 4.5, ship.S])
            u = np.linspace(u0, u1, 9)
            P = ship.shape(u[:, None], s[None])
            for a, b, tint in ((0, 2, TEAL), (1, 7, OXIDE), (6, 8, TEAL)):
                m.skin(fr.out(P[:, a:b].transpose(1, 0, 2)), HULL, tint, flip=True)
            w = ship.half(u, ship.D)
            xs = ship.along(u, ship.D)
            deck = np.stack([np.stack([xs, xs * 0 + ship.D, w], 1), np.stack([xs, xs * 0 + ship.D, -w], 1)], 1)
            m.skin(fr.out(deck), RIVETED, OXIDE, flip=False)
        box_ = lambda fr, c, size, layer, tint: m.box(fr.out(c), size, layer, tint, x=fr.x, y=fr.y)
        D = Ship.D
        box_(stern, (17.5, D + 5.5, 0), (17, 11, 18.4), HULL, CREAM)
        box_(stern, (21.0, D + 14.0, 0), (10, 5.6, 15.4), HULL, CREAM)
        box_(stern, (22.5, D + 13.7, 0), (7, 0.8, 23), HULL, CREAM)
        m.lathe(stern.out((11.8, D + 11, 0)), [(2.4, 0), (2.2, 8.4), (0.01, 8.4)], RIVETED, TEAL, 10, axis=stern.y)
        m.bar(stern.out((20.2, D + 16.6, 0)), stern.out((20.2, D + 31.0, 0)), 0.34, 0.34, PAINT, CREAM)
        for z in (-8.3, 8.3):
            m.bar(stern.out((31.9, D, z)), stern.out((31.9, D + 16.5, z)), 0.75, 0.75, PAINT, CREAM)
        m.bar(stern.out((31.9, D + 12.5, -8.3)), stern.out((31.9, D + 12.5, 8.3)), 0.7, 0.8, PAINT, CREAM)
        m.bar(stern.out((32.4, D + 1.6, 8.3)), stern.out(vec(32.4, D + 1.6, 8.3) + unit(vec(0.80, 0.62, -0.20)) * 17), 0.4, 0.4, PAINT, OCHRE)
        m.bar(bow.out((124.6, D + 2.6, 0)), bow.out((124.6, D + 21.0, 0)), 0.5, 0.5, PAINT, CREAM)
        for fr, x, z, r in ((stern, 52.4, 8.4, 4.2), (stern, 31.0, 9.0, 1.6), (bow, 112.6, 2.6, 6.0), (bow, 98.4, 8.6, 4.2)):      # crowns
            c = fr.out((x, D + r * (0.4 if r > 5 else 1.0), z))
            v = np.linspace(0, np.pi, 5)
            m.lathe(c, [(max(0.01, np.sin(q)) * r, -np.cos(q) * r * 0.8) for q in v], FLAGS, OLIVE, 7)
        a = np.radians(158)
        d = vec(np.cos(a), 0, np.sin(a))
        m.bar(stern.out((53.6, D, 1.0)), stern.out((53.6, D + 11.5, 1.0)), 2.6, 2.6, PAINT, OCHRE)
        h = vec(53.6, D + 7.3, 1.0) + d * 2
        m.bar(stern.out(h), stern.out(h + unit(d * np.cos(0.62) + UP * np.sin(0.62)) * 24), 0.8, 0.8, PAINT, OCHRE)
        m.bar(bow.out((100.0, D, 1.6)), bow.out((100.0, D + 3.6, 1.6)), 2.8, 2.8, PAINT, OCHRE)
        for c, t in (((40, D + 1.3, -9.9), OXIDE), ((64, D + 1.3, -9.9), NAVY)):
            box_(stern, c, (12, 2.6, 2.4), CORRUG, t)
    m.finish(out, "cargo_loin", rays=16, cell=0)


# ================================================================ the quay of the cranes

def portal_crane(m, o, yaw, luff, tint, reach=27.0, name=None):
    """Quay crane on its portal: ladder up a leg, platform round the machine house, and the jib as a gangway."""
    o = np.asarray(o, float)
    P = lambda x, y, z: o + vec(x, y, z)
    GX, GZ, DECK = 5.0, 4.6, 11.0
    for sx in (-1, 1):
        for sz in (-1, 1):
            foot, head = P(sx * GX, 1.0, sz * GZ), P(sx * (GX - 0.7), DECK - 0.5, sz * (GZ - 0.5))
            m.bar(foot, head, 0.62, 0.72, RIVETED, tint, up=X, solid=True)
            m.box(P(sx * GX, 0.72, sz * GZ), (2.6, 0.7, 0.5), RIVETED, tint, solid=True)
            for w in (-0.8, 0.8):
                m.wheel(P(sx * GX + w, 0.36, sz * GZ), Z, 0.36, 0.22, 0, CAST, 0, rim=0.1, hub=0.32, sides=16)
        for y in (3.6, 7.4):
            m.bar(P(sx * (GX - 0.07 * y), y, -GZ + 0.05 * y), P(sx * (GX - 0.07 * y), y, GZ - 0.05 * y), 0.2, 0.26, IRON, 0)
        m.bar(P(sx * (GX - 0.25), 3.6, -GZ + 0.2), P(sx * (GX - 0.5), 7.4, GZ - 0.4), 0.14, 0.16, IRON, 0)
    for sz in (-1, 1):
        m.bar(P(-GX + 0.2, 1.1, sz * GZ), P(GX - 0.2, 1.1, sz * GZ), 0.36, 0.5, RIVETED, tint, solid=True)
        m.bar(P(-GX + 1.0, DECK - 1.8, sz * (GZ - 0.4)), P(0, DECK - 0.5, sz * (GZ - 0.4)), 0.2, 0.24, IRON, 0)
        m.bar(P(GX - 1.0, DECK - 1.8, sz * (GZ - 0.4)), P(0, DECK - 0.5, sz * (GZ - 0.4)), 0.2, 0.24, IRON, 0)
        m.girder(P(-GX, DECK - 0.5, sz * (GZ - 0.5)), P(GX, DECK - 0.5, sz * (GZ - 0.5)), 0.85, 0.42, RIVETED, tint)
        m.girder(P(sz * (GX - 0.7), DECK - 0.5, -GZ), P(sz * (GX - 0.7), DECK - 0.5, GZ), 0.8, 0.4, RIVETED, tint)
    m.floor(rect(o[0] - GX - 0.4, o[2] - GZ - 0.4, o[0] + GX + 0.4, o[2] + GZ + 0.4), o[1] + DECK, 0.06, RIVETED, tint, back=RIVETED, us=[o[0]], zs=[o[2]])
    e, g = GX + 0.34, GZ + 0.34
    m.rail([P(-e, DECK, 2.45), P(-e, DECK, g), P(e, DECK, g), P(e, DECK, -g), P(-e, DECK, -g), P(-e, DECK, 1.35)], tint=OCHRE, broken=0.08)
    lx = o[0] - GX - 0.48
    m.ladder(vec(lx, o[1] + 0.1, o[2] + 1.9), vec(lx, o[1] + DECK + 0.05, o[2] + 1.9), -X, 0.5, OCHRE)
    for y in (2.4, 5.6, 8.8):
        for s in (-0.25, 0.25):
            m.bar(vec(lx, o[1] + y, o[2] + 1.9 + s), P(-GX + 0.07 * y, y, 1.9 + s), 0.05, 0.07, IRON, 0, caps=False)
    # The turning part.
    d = vec(np.cos(yaw), 0, np.sin(yaw))
    s = np.cross(UP, d)
    c = P(0, DECK, 0)
    m.lathe(c, [(1.9, 0), (1.7, 0.4), (1.55, 2.7), (2.3, 2.9), (2.3, 3.15)], RIVETED, tint, 28)
    m.collide_ring(c, 1.7, 3.0, 12)
    y = 3.35
    q = lambda u, v, w: c + d * u + UP * v + s * w
    # Platform (u from the back to the front).
    m.cut(rect(-5.2, -2.9, 3.4, 2.9), c + UP * y, d, s, 0.08, RIVETED, tint, us=[-3, 0], solid=True)
    for w in (-1.5, 1.5):
        m.girder(q(-5.2, y - 0.3, w), q(3.4, y - 0.3, w), 0.5, 0.3, RIVETED, tint)
    m.rail([q(-5.1, y, -0.55), q(-5.1, y, -2.82), q(3.3, y, -2.82), q(3.3, y, -1.0)], tint=OCHRE, broken=0.1)
    m.rail([q(-5.1, y, 0.55), q(-5.1, y, 2.82), q(3.3, y, 2.82), q(3.3, y, 1.0)], tint=OCHRE, broken=0.1)
    m.ladder(q(-5.28, 0.05, 0), q(-5.28, y + 0.05, 0), -d, 0.5, OCHRE, cage=False)
    # Machine house: sheets, a door left open, louvres, the driver's cabin out in front.
    W, H, B, F = 1.75, 3.3, -4.0, 1.4
    for k in (-1, 1):
        f = Flat(q(B if np.cross(d, UP) @ (s * k) > 0 else F, y, W * k), d if np.cross(d, UP) @ (s * k) > 0 else -d)
        L = F - B
        gaps = [rect(0.8, 1.1, 1.8, 2.1), rect(3.4, 1.1, 4.4, 2.1)]
        m.cut(rect(0, 0, L, H).difference(shapely.union_all(gaps)), f.O, f.U, UP, 0.05, CLADDING, tint, us=[2.7])
        for g_ in gaps:
            for j in range(5):
                m.bar(f.at(g_.bounds[0], 1.2 + j * 0.2, 0.05), f.at(g_.bounds[2], 1.2 + j * 0.2, 0.05), 0.12, 0.02, PAINT, tint, up=unit(f.N * 0.6 + UP), caps=False)
    for u, sign in ((B, -1), (F, 1)):
        U = np.cross(UP, d * sign)
        f = Flat(q(u, y, 0) - U * W, U)
        poly = rect(0, 0, 2 * W, H)
        if sign > 0:
            poly = poly.difference(rect(0.35, 0.05, 1.25, 2.1))
        m.cut(poly, f.O, f.U, UP, 0.05, CLADDING, tint)
    m.box(q((B + F) / 2, y + H + 0.05, 0), (F - B + 0.5, 0.1, 2 * W + 0.5), RIVETED, tint, x=d, solid=True)
    m.pipe([q(-3.0, y + H, 0.6), q(-3.0, y + H + 1.7, 0.6)], 0.2, CORRODED, 0, 12, open_end=True)
    # Winch drums seen through the door.
    for u in (-0.8, -2.5):
        m.lathe(q(u, y + 0.8, -1.2), [(0.65, 0), (0.65, 0.08), (0.42, 0.1), (0.42, 2.2), (0.65, 2.22), (0.65, 2.3)], CAST, 0, 20, axis=s)
    k = q(2.4, y + 1.35, 2.05)
    m.box(k - UP * 1.3, (1.9, 0.1, 1.6), PAINT, tint, x=d, solid=True)
    m.box(k + UP * 1.05, (2.1, 0.1, 1.8), PAINT, tint, x=d)
    m.box(k - UP * 0.85, (1.86, 0.9, 1.56), PAINT, tint, x=d, solid=True)
    for i in (-1, 1):
        for j in (-1, 1):
            m.bar(k + d * i * 0.9 + s * j * 0.75 - UP * 0.5, k + d * i * 0.9 + s * j * 0.75 + UP, 0.07, 0.07, PAINT, tint, caps=False)
    # A-frame, jib, ropes.
    top = q(-2.4, y + 9.4, 0)
    for w in (-1, 1):
        m.bar(q(0.6, y, w * 1.95), top + s * w * 0.4, 0.28, 0.34, RIVETED, tint, up=d, solid=False)
        m.bar(q(-4.6, y, w * 1.95), top + s * w * 0.4, 0.22, 0.26, RIVETED, tint, up=d)
        m.bar(q(-0.7, y + 4.4, w * 1.22), q(-3.8, y + 4.4, w * 1.22), 0.14, 0.18, IRON, 0)
    m.bar(top - s * 0.7, top + s * 0.7, 0.3, 0.4, RIVETED, tint)
    m.wheel(top, s, 0.5, 0.3, 0, CAST, 0, rim=0.1, hub=0.45, sides=20)
    j = unit(d * np.cos(luff) + UP * np.sin(luff))
    n = np.cross(s, j)
    n = n if n[1] > 0 else -n
    a = q(3.5, y - 0.72, 0)
    b = a + j * reach
    m.lattice(a, b, 1.9, 1.3, 1.9, 0.17, 0.075, RIVETED, tint, up=n, taper=0.72)
    m.slab(a + n * 0.72, b + n * 0.55, 1.0, 0.05, GRATE, 0, up=n)
    e2 = b + n * 0.5
    U = unit(vec(j[0], 0, j[2]))
    m.box(e2 + U * 1.1 - UP * 0.05, (2.4, 0.08, 2.2), GRATE, 0, x=U, solid=True)
    z = np.cross(U, UP)
    m.rail([e2 + U * 0.0 + z * 1.05, e2 + U * 2.25 + z * 1.05, e2 + U * 2.25 - z * 1.05, e2 - z * 1.05], tint=OCHRE, broken=0.0)
    m.wheel(b + j * 0.7 - n * 0.3, s, 0.55, 0.22, 0, CAST, 0, rim=0.12, hub=0.48, sides=20)
    with m.steel(300):
        for w in (-0.45, 0.45):
            m.cable(top + s * w, b + s * w + n * 0.6, 0.5, 0.035)
            m.cable(top + s * w, q(-3.9, y + H, w), 0.1, 0.03, n=4)
        h = b + j * 0.9 - UP * 11.0
        m.cable(b + j * 0.9 - n * 0.3, h, 0.0, 0.03, n=3)
        m.box(h - UP * 0.45, (0.7, 1.0, 0.5), CAST, OCHRE, x=d)
        m.rod([h - UP * 0.9, h - UP * 1.5, h - UP * 1.9 + d * 0.35, h - UP * 1.6 + d * 0.62, h - UP * 1.25 + d * 0.66], 0.08, CAST, 0, 7)
    m.anchor(b - n * 0.6)
    m.anchor(top + UP * 0.4)
    m.anchor(a + j * reach * 0.5 - n * 0.8)
    if name:
        m.spot(name, e2 + U * 1.3 + UP * 0.05)
    return q


def board(m, poly, O, U, V, t, tint=0, back_tint=None, **more):
    """Joinery: painted planks of the masonry skin (call inside m.on("wall"))."""
    return m.plate(poly, O, U, V, t, PLANKS, back=PLANKS, rim=PLANKS, brk=PLANKS, tint=tint, back_tint=tint if back_tint is None else back_tint, bevel=0.0, chips=0.0, rough=0.08, **more)


def trawler(m, o, yaw, heel, tint, seed=3, broken=0.0, L=14.5):
    """Fishing boat left high and dry: hull, deck, wheelhouse, gallows."""
    with m.on("wall"):
        return _trawler(m, o, yaw, heel, tint, seed, broken, L)


def _trawler(m, o, yaw, heel, tint, seed, broken, L):
    white, sage, brown = WOOD[WHITE], WOOD[SAGE], WOOD[BROWN]
    x = rot(UP, yaw) @ X
    y = rot(x, heel) @ UP
    z = np.cross(x, y)
    B, H = L * 0.3, L * 0.155
    o = np.asarray(o, float)
    skiff(m, o, x, y, L, B, H, tint, steel=False, broken=broken, boards=False, seed=seed)
    q = lambda u, v, w: o + x * u + y * v + z * w
    t = np.linspace(-0.93, 0.9, 13)
    w = B / 2 * np.clip(1 - np.where(t > 0, t, -t * 0.82) ** 2.4, 0, 1) ** 0.75 * 0.95
    deck = Polygon(np.concatenate([np.stack([t * L / 2, -w], 1), np.stack([t * L / 2, w], 1)[::-1]]))
    if broken:
        deck = deck.difference(rect(-L * 0.2, -B, L * 0.1, B))
    board(m, deck, q(0, H * 0.78, 0), x, -z, 0.06, us=np.arange(-6, 7, 1.0))
    # Wheelhouse aft.
    if broken < 0.15:
        for u0, u1, w0 in ((-0.34 * L, -0.13 * L, B * 0.27),):
            for sgn in (-1, 1):
                O, U = (q(u0, H * 0.78, w0), x) if sgn > 0 else (q(u1, H * 0.78, -w0), -x)
                board(m, rect(0, 0, u1 - u0, 2.1).difference(shapely.union_all([rect(0.25, 1.05, 1.15, 1.7), rect(1.45, 1.05, 2.4, 1.7)])), O, U, y, 0.05, white, sage)
            board(m, rect(0, 0, 2 * w0, 2.1).difference(shapely.union_all([rect(0.15, 1.05, w0 - 0.1, 1.7), rect(w0 + 0.1, 1.05, 2 * w0 - 0.15, 1.7)])), q(u1, H * 0.78, w0), -z, y, 0.05, white, sage)
            board(m, rect(0, 0, 2 * w0, 2.1).difference(rect(w0 - 0.42, 0.05, w0 + 0.42, 1.9)), q(u0, H * 0.78, -w0), z, y, 0.05, white, sage)
            m.box(q((u0 + u1) / 2, H * 0.78 + 2.15, 0), (u1 - u0 + 0.6, 0.08, 2 * w0 + 0.5), PLANKS, WOOD[tint], x=x, y=y, solid=True)
    m.pipe([q(0.02 * L, H * 0.7, 0), q(0.02 * L, H + 6.2, 0)], 0.1, PLANKS, brown, 8)
    m.pipe([q(0.03 * L, H + 1.4, 0), q(0.36 * L, H + 4.0, 0.9)], 0.07, PLANKS, brown, 7)
    with m.steel(90):
        for e in (q(0.46 * L, H * 1.35, 0), q(-0.44 * L, H * 1.1, 0.8), q(-0.44 * L, H * 1.1, -0.8)):
            m.cable(q(0.02 * L, H + 6.0, 0), e, 0.2, 0.012, IRON, 0, 8, 4)
    m.bar(q(-0.45 * L, 0.02, 0), q(0.4 * L, 0.02, 0), 0.16, 0.34, PLANKS, brown, up=y)
    return q


def buoy(m, p, r, tint, lean=0.4):
    p = np.asarray(p, float)
    ax = unit(vec(np.sin(lean), np.cos(lean), 0.2 * lean))
    m.lathe(p, [(0.001, 0), (r * 0.6, 0.05), (r, r * 0.7), (r, r * 1.3), (r * 0.55, r * 1.9), (r * 0.16, r * 2.2), (r * 0.12, r * 4.2), (0.001, r * 4.3)], RIVETED, tint, 20, axis=ax)
    for k in range(4):
        q = TAU * k / 4
        e = unit(np.cross(ax, X)) * np.cos(q) + np.cross(ax, unit(np.cross(ax, X))) * np.sin(q)
        m.rod([p + ax * r * 1.6 + e * r * 0.75, p + ax * r * 3.9 + e * 0.12], 0.03, IRON, 0, 5)
    m.collide_box(p + ax * r, unit(np.cross(ax, Z)), ax, unit(np.cross(unit(np.cross(ax, Z)), ax)), vec(r * 0.8, r, r * 0.8))


def coil(m, p, r=0.42, turns=5):
    """Rope coiled on the ground."""
    t = np.linspace(0, turns * TAU, turns * 12)
    p = np.asarray(p, float)
    with m.fine():
        m.rod(p + np.stack([np.cos(t) * (r - 0.03 * np.floor(t / TAU % 2)), 0.03 + t / TAU * 0.045, np.sin(t) * (r - 0.03 * np.floor(t / TAU % 2))], 1), 0.026, CORRODED, SAND, 5)


def bollard(m, p):
    m.lathe(p, [(0.34, 0), (0.34, 0.06), (0.24, 0.1), (0.2, 0.45), (0.34, 0.58), (0.36, 0.68), (0.2, 0.78), (0.001, 0.8)], CAST, 0, 16)
    m.collide_box(np.asarray(p, float) + UP * 0.4, X, UP, Z, vec(0.24, 0.4, 0.24))


QUAY = 0.95          # top of the quay above the old basin, now a meadow


def quai(out):
    """The sea has gone from this basin: boats lie in the grass under the coping, two cranes still wait for them."""
    b = Hall(51)
    m = b.m
    rng = m.rng
    land = Land("quai")
    g = lambda x, z: float(land(x, z)) - land.y
    x0, x1, z0, z1 = -41.0, 43.0, -17.0, 9.0
    # Paving: big slabs, each with its own wear, ramps to the west and to the north for the roads.
    F = Collapse(8)
    F.bite((x1 - 3, QUAY, z1), (6.0, 3.0, 4.6), 0.3)
    F.bite((-22.5, QUAY, z1 + 0.6), (3.4, 3.0, 2.2), 0.35)
    look = {}

    def paving(u, v):
        key = (int(np.floor(u / 4)), int(np.floor(v / 3.25)))
        if key not in look:
            look[key] = (rng.choice([CONCRETE, CONCRETE, CRACKED, CRACKED, FLOOR]), 0)
        return look[key]
    m.plate(rect(x0, -z1, x1, -z0), vec(0, QUAY, 0), X, -Z, 0.5, CONCRETE, front_cell=paving, field=F, us=np.arange(-40, 44, 4.0), vs=np.arange(-6.5, 17, 3.25), rebar=0.6, chips=0.6, brk=SECTION, res=0.5)
    for a, c, up_, w in ((vec(x0, QUAY, -4.0), vec(x0 - 7.0, 0, -4.0), X, 8.0), (vec(6.0, QUAY, z0), vec(6.0, 0, z0 - 7.0), Z, 9.0)):
        d = unit(c - a)
        e = c + d * 0.4 - UP * 0.2
        m.slab(a, e, w, 0.5, CONCRETE, 0)
    # Coping stones and the wall under them.
    with m.steel():
        k = x0
        while k < x1 - 0.5:
            l = rng.uniform(1.3, 2.0)
            p = vec(k + l / 2, QUAY - 0.2, z1 + 0.32)
            if F(np.array([p]), 0.3)[0] > 0:
                m.box(p + vec(0, rng.uniform(-0.015, 0.015), rng.uniform(-0.02, 0.02)), (l - 0.02, 0.44, 0.9), PALE, 0, solid=True, wear=0.6)
            k += l
        m.stone(rect(0, -1.6, x1 - x0, QUAY - 0.4), vec(x0, 0, z1 + 0.62), X, UP, 0.5, BLOCKS, field=F, us=np.arange(6, 84, 6.0))
        m.stone(rect(0, -1.2, x1 - x0, QUAY - 0.02), vec(x1, 0, z0 - 0.02), -X, UP, 0.4, BLOCKS, us=np.arange(6, 84, 6.0))
        for x, U in ((x0 - 0.02, Z), (x1 + 0.02, -Z)):
            m.stone(rect(0, -1.2, z1 - z0, QUAY - 0.02), vec(x, 0, z0 if x < 0 else z1), U, UP, 0.4, BLOCKS, field=F)
        for x in np.arange(x0 + 3, x1 - 6, 7.4):
            if abs(x + 22.5) > 3.5:
                bollard(m, vec(x, QUAY + 0.01, z1 - 0.5))
        # Stone steps down to the old basin.
        for k in range(5):
            m.box((-6.0, QUAY - 0.1 - 0.2 * k, z1 + 1.0 + 0.36 * k), (3.0, 0.2, 0.4), PALE, 0, solid=True, wear=0.7)
        # Rails of the cranes and of the wagons.
        for z in (-9.2, 0.0):
            for s in (-0.0,):
                m.bar(vec(x0, QUAY + 0.03, z + s), vec(x1 - 6, QUAY + 0.03, z + s), 0.12, 0.14, CAST, 0)
        for z in (-14.6, -13.16):
            m.bar(vec(x0, QUAY + 0.03, z), vec(x1 - 8, QUAY + 0.03, z), 0.08, 0.12, CAST, 0)
        portal_crane(m, vec(-14.0, QUAY, -4.6), np.radians(48), np.radians(36), TEAL, 27.0, "vista")
        portal_crane(m, vec(24.0, QUAY, -4.6), np.radians(128), np.radians(12), OCHRE, 24.0, "low")
        # Stacks of containers and a few strays.
        D = QUAY
        stack = [((34.0, D, -10.6), 90, 0, 0, OXIDE, 12.19, "closed"), ((37.0, D, -10.6), 90, 0, 0, NAVY, 12.19, "closed"), ((34.2, D + 2.59, -10.0), 88, 0, 0, SAGE, 12.19, "closed"),
                 ((37.2, D + 2.59, -13.4), 92, 0, 0, OCHRE, 6.06, "closed"), ((34.6, D + 5.18, -13.4), 86, 0, 0, CREAM, 6.06, "closed"), ((40.2, D, -9.0), 90, 0, 0, BRICKRED, 6.06, "closed"),
                 ((-29.0, D, -13.6), 0, 0, 0, OCHRE, 12.19, "closed"), ((-31.6, D, -10.6), 2, 0, 0, OXIDE, 6.06, "closed"), ((-29.6, D + 2.59, -13.2), 4, 0, 0, TEAL, 6.06, "closed"),
                 ((-35.8, D + 2.59, -13.6), -3, 0, 0, BRICKRED, 6.06, "open"), ((-38.0, D, 3.4), 78, 0, 0, NAVY, 6.06, "closed"),
                 # The outpost: two boxes with their doors open, face to face.
                 ((13.6, D, -12.2), 196, 0, 0, SAGE, 6.06, "open"), ((13.9, D + 2.59, -12.0), 191, 0, 0, OXIDE, 6.06, "closed"), ((-2.6, D, -12.6), -24, 0, 0, BRICKRED, 6.06, "open"),
                 ((13.4, 0.0, 17.6), 24, 0, 7, GREY, 6.06, "open"), ((38.4, 0.0, 14.8), 132, 12, 4, OXIDE, 6.06, "closed")]
        items = []
        for c, yaw, pitch, roll, tint, length, doors in stack:
            c = vec(*c)
            if c[1] == 0.0:
                c[1] = g(c[0], c[2]) - 0.25
            items.append((c, yaw, pitch, roll, tint, length, doors))
        containers(m, items)
        # Boats in the meadow.
        q = trawler(m, vec(-20.0, g(-20, 20) - 0.35, 20.5), np.radians(14), np.radians(17), TEAL, 3)
        m.spot("boat", q(1.0, 2.0, 0.6))
        trawler(m, vec(24.0, g(24, 23) - 0.4, 24.0), np.radians(158), np.radians(-22), OXIDE, 7, broken=0.12, L=11.5)
        skiff(m, vec(3.0, g(3, 16) - 0.08, 16.0), rot(UP, 0.9) @ X, unit(vec(0.12, 1, 0.2)), 4.6, 1.7, 0.62, SKY)
        skiff(m, vec(-1.8, QUAY + 0.72, 5.6), rot(UP, 0.12) @ X, unit(vec(0.05, -1, 0.06)), 4.2, 1.6, 0.6, WHITE)
        for x, z, r, tint, lean in ((33.0, 13.0, 0.8, OXIDE, 1.2), (-31.0, 14.0, 0.9, OCHRE, 1.0), (30.0, 5.4, 0.55, BRICKRED, 0.3), (31.4, 6.3, 0.5, OCHRE, 1.45)):
            buoy(m, vec(x, (QUAY if z < z1 else g(x, z) - 0.15), z), r, tint, lean)
        for x, z in ((-3.6, 7.6), (15.6, 7.4), (-27.0, 7.4)):
            coil(m, vec(x, QUAY + 0.01, z))
        with m.steel(200):
            end = vec(-13.5, g(-13.5, 18) + 1.6, 18.6)
            m.cable(vec(-11.4, QUAY + 0.5, z1 - 0.5), end, 0.25, 0.03, IRON, SAND)
        chain(m, bezier(vec(33.4, QUAY + 0.05, 4.6), vec(35.0, QUAY + 0.06, 6.0), vec(38.6, 0.1, 13.0), 14), 0.36)
        # Lamp standards of the quay.
        for x in (-33.0, -7.6, 31.0):
            m.lathe(vec(x, QUAY, -10.8), [(0.22, 0), (0.18, 0.3), (0.09, 0.5), (0.07, 7.4)], CAST, 0, 12)
            m.pipe([vec(x, QUAY + 7.3, -10.8), vec(x, QUAY + 8.1, -10.6), vec(x, QUAY + 8.2, -9.6)], 0.05, CAST, 0, 8, radius=0.5)
            m.lathe(vec(x, QUAY + 7.9, -9.6), [(0.32, 0), (0.12, 0.28), (0.06, 0.4)], CAST, SAGE, 14)
            m.collide_box(vec(x, QUAY + 3, -10.8), X, UP, Z, vec(0.1, 3, 0.1))
    # Gardens on the boxes, curtains, a tree through the paving.
    for x, y, z, hx, hz in ((35.4, 5.2, -7.2, 1.0, 2.4), (-29.6, 5.2, -13.2, 2.6, 1.0), (13.9, 5.2, -12.0, 2.6, 1.0), (-2.6, 2.6, -12.6, 2.4, 0.9), (-31.6, 2.6, -10.6, 2.6, 1.0)):
        m.garden(vec(x, QUAY + y, z), hx, hz, 0.95)
    for p, n, w, l in (((32.9, QUAY + 5.1, -12.6), -X, 4.0, 4.4), ((32.7, QUAY + 2.5, -15.0), -X, 3.2, 2.4), ((-29.0, QUAY + 2.5, -12.3), Z, 5.0, 2.3), ((14.6, QUAY + 2.6, -10.7), Z, 3.0, 1.6),
                       ((-14.0, QUAY + 10.4, 0.5), Z, 4.4, 5.0), ((24.0, QUAY + 10.4, 0.5), Z, 5.0, 5.6), ((19.0, QUAY + 10.4, -4.6), -X, 4.0, 4.6)):
        m.curtain(vec(*p), n, w, l)
    for x in np.arange(-36, 36, 9.0):
        m.curtain(vec(x + 2, QUAY + 0.05, z1 + 0.85), Z, 4.0, 1.1)
    m.tree(vec(18.0, QUAY, 3.0), 0.72)
    m.tree(vec(-35.0, QUAY, -5.0), 0.8)
    m.bush(vec(30.0, QUAY, -14.0), 1.0)
    m.bush(vec(-24.0, QUAY, -9.6), 0.8)
    m.climb(vec(32.76, QUAY + 2.6, -7.4), -X, Z, 1.6, 2.7, "ivy")
    for kind, p in (("copper", (-14.0, QUAY + 11.03, -7.8)), ("herb", (-6.0, 0.0, 14.5)), ("herb", (10.0, 0.0, 20.0)), ("honey", (34.6, QUAY + 5.2, -9.2)), ("mushroom", (-35.4, QUAY + 2.62, -13.6)), ("copper", (24.0, QUAY + 11.03, -1.0))):
        m.pick(kind, p[0], p[1] if p[1] > 0 else g(p[0], p[2]), p[2])
    m.spot("ground", vec(3.0, QUAY + 0.01, -4.0))
    m.finish(out, "quai", rays=32, ground=True)

    far = Works(5)
    with far.steel():
        for o, yaw, luff, tint, reach in ((vec(-14, QUAY, -4.6), 48, 36, TEAL, 27.0), (vec(24, QUAY, -4.6), 128, 12, OCHRE, 24.0)):
            for sx in (-1, 1):
                for sz in (-1, 1):
                    far.bar(o + vec(sx * 5, 0, sz * 4.6), o + vec(sx * 4.3, 10.6, sz * 4.1), 0.8, 0.8, RIVETED, tint, up=X)
            far.box(o + UP * 10.6, (10.6, 1.0, 9.8), RIVETED, tint)
            d = vec(np.cos(np.radians(yaw)), 0, np.sin(np.radians(yaw)))
            far.lathe(o + UP * 11, [(1.8, 0), (1.8, 3)], RIVETED, tint, 8)
            far.box(o + UP * 16.0 - d * 1.8, (6.6, 3.4, 3.6), CLADDING, tint, x=d)
            a, e = o + UP * 13.8 + d * 3.5, np.radians(luff)
            tip = a + (d * np.cos(e) + UP * np.sin(e)) * reach
            far.bar(a, tip, 1.2, 1.2, RIVETED, tint)
            t = o + UP * 23.7 - d * 2.4
            far.bar(o + UP * 14 + d * 0.6, t, 1.0, 0.4, RIVETED, tint, up=d)
            far.bar(t, tip, 0.12, 0.12, IRON, 0)
        for c, tint in (((35.5, QUAY + 2.6, -13), OXIDE), ((-30, QUAY + 2.0, -13), OCHRE)):
            far.box(c, (6 if c[0] > 0 else 12, 5.2, 12 if c[0] > 0 else 3), CORRUG, tint)
    far.finish(out, "quai_loin", rays=16, ground=True, cell=0)


MODELS = {"cargo": cargo, "quai": quai}

if __name__ == "__main__":
    run(MODELS)
