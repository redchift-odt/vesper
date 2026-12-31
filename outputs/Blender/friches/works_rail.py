"""Le Triage: marshalling yard of the rust valley, its signal box, its locomotive under the brambles.

    python works_rail.py <raw folder> [name ...]          then sites/works/bake.gd
"""
import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from ruinlib import BRICK, CONCRETE, FLOOR, PLANKS, RUBBLE, SECTION
from works_lib import *
from works_moor import round_arch
from works_port import WOOD, board

BED = 0.24                 # top of the ballast
RAIL = 0.52                # top of the rails
GAUGE = 1.44
TRACKS = (-3.0, -8.0, -13.0)


class Car:
    """Local frame of a vehicle: u along it, v up from the rails, w to its left side."""

    def __init__(self, m, o, yaw, roll=0.0, pitch=0.0):
        self.m = m
        self.R = rot(UP, np.radians(yaw)) @ rot(Z, np.radians(pitch)) @ rot(X, np.radians(roll))
        self.o = np.asarray(o, float)
        self.x, self.y, self.z = self.R @ X, self.R @ UP, self.R @ Z

    def __call__(self, u, v, w):
        return self.o + self.x * u + self.y * v + self.z * w

    def bar(self, a, b, w, h, layer, tint=0, up=None, **k):
        self.m.bar(self(*a), self(*b), w, h, layer, tint, up=self.y if up is None else up, **k)

    def box(self, c, size, layer, tint=0, **k):
        self.m.box(self(*c), size, layer, tint, x=self.x, y=self.y, **k)

    def side(self, u0, v0, w, sign):
        """Wall along the vehicle seen from outside: origin and direction."""
        return (self(u0, v0, w), self.x) if sign > 0 else (self(-u0, v0, -w), -self.x)

    def axle(self, u, r=0.46, spokes=0, tint=0, solid=False):
        m = self.m
        for s in (-1, 1):
            c = self(u, r, s * GAUGE / 2)
            if spokes:
                m.wheel(c, self.z, r, 0.13, spokes, CAST, tint, rim=0.13, hub=r * 0.24, spoke=0.09, sides=30)
            else:
                m.wheel(c, self.z, r, 0.13, 0, CAST, tint, rim=0.1, hub=r - 0.06, sides=20)
            m.lathe(c - self.z * s * 0.085, [(r + 0.035, -0.02), (r + 0.035, 0.02)], CAST, tint, 30 if spokes else 20, axis=self.z)
        m.pipe([self(u, r, -GAUGE / 2 - 0.2), self(u, r, GAUGE / 2 + 0.2)], 0.075, CAST, tint, 8)
        if solid:
            m.collide_box(self(u, r, 0), self.x, self.y, self.z, vec(r * 0.8, r, GAUGE / 2))

    def chassis(self, L, tint=0, axles=(), wb=2.3):
        """Under-frame with buffers, hooks and axle boxes."""
        m = self.m
        for s in (-1, 1):
            m.girder(self(-L / 2, 1.0, s * 0.92), self(L / 2, 1.0, s * 0.92), 0.26, 0.12, IRON, tint, up=self.y)
            self.bar((s * (L / 2 - 0.07), 1.0, -wb / 2), (s * (L / 2 - 0.07), 1.0, wb / 2), 0.14, 0.32, RIVETED, tint)
            for w in (-0.87, 0.87):
                m.lathe(self(s * L / 2, 1.0, w), [(0.1, 0), (0.1, 0.3), (0.06, 0.32), (0.06, 0.5), (0.23, 0.52), (0.21, 0.57), (0.001, 0.6)], CAST, 0, 14, axis=self.x * s)
            m.rod([self(s * L / 2, 1.02, 0), self(s * (L / 2 + 0.3), 1.0, 0), self(s * (L / 2 + 0.42), 0.86, 0), self(s * (L / 2 + 0.3), 0.76, 0)], 0.03, IRON, 0, 6)
        for u in axles:
            self.axle(u)
            for s in (-1, 1):
                self.box((u, 0.5, s * 1.02), (0.26, 0.3, 0.2), CAST, 0)
                self.bar((u - 0.5, 0.8, s * 1.0), (u + 0.5, 0.8, s * 1.0), 0.08, 0.1, IRON, 0)


def boxcar(m, o, yaw, roll=0.0, tint=OXIDE, L=8.6, gap=(1.0, 1.0), seed=1):
    """Covered wagon: planks between iron ribs, a sliding door on each side, a round roof."""
    c = Car(m, o, yaw, roll)
    rng = np.random.default_rng(seed)
    W, F, H = 1.36, 1.18, 2.25
    c.chassis(L, 0, (-2.3, 2.3))
    with m.on("wall"):
        board(m, rect(-L / 2, -W, L / 2, W), c(0, F, 0), c.x, -c.z, 0.06, us=np.arange(-4, 5, 1.0))
        for s, open_ in zip((1, -1), gap):
            O, U = c.side(-L / 2, F, W, s)
            poly = rect(0, 0, L, H).difference(rect(L / 2 - 1.0, 0.0, L / 2 + 1.0, 2.05))
            board(m, poly, O, U, c.y, 0.045, WOOD[tint], WOOD[SAND], us=np.arange(1, L, 1.2))
            d = L / 2 - 1.05 + 2.0 * open_ * 0.98
            board(m, rect(d, 0.02, d + 2.1, 2.1), O + np.cross(U, c.y) * 0.09, U, c.y, 0.05, WOOD[tint], WOOD[SAND], us=[d + 0.7, d + 1.4])
        for s in (-1, 1):
            U = -c.z * s
            a = np.linspace(0, np.pi, 13)
            arch = Polygon([(0, 0), (2 * W, 0), *np.stack([W + np.cos(a) * W, H + np.sin(a) * 0.42], 1)])
            board(m, arch, c(s * L / 2, F, s * W), U, c.y, 0.045, WOOD[tint], WOOD[SAND], vs=[0.8, 1.6])
    for s in (-1, 1):
        for u in np.linspace(-L / 2 + 0.05, L / 2 - 0.05, 8):
            if abs(u) > 1.0:
                c.bar((u, F, s * (W + 0.035)), (u, F + H, s * (W + 0.035)), 0.09, 0.07, IRON, 0, up=c.z)
        c.bar((-L / 2, F + H, s * (W + 0.03)), (L / 2, F + H, s * (W + 0.03)), 0.09, 0.1, IRON, 0)
        c.bar((-L / 2, F + 0.03, s * (W + 0.05)), (L / 2, F + 0.03, s * (W + 0.05)), 0.07, 0.12, IRON, 0)
        c.bar((-2.4, F + 2.16, s * (W + 0.12)), (L / 2, F + 2.16, s * (W + 0.12)), 0.05, 0.05, IRON, 0)
        c.bar((s * 0.0 + s * (L / 2 + 0.04), F, -0.55), (s * (L / 2 + 0.04), F + H + 0.2, -0.55), 0.07, 0.07, IRON, 0, up=c.x)
        c.bar((s * (L / 2 + 0.04), F, 0.55), (s * (L / 2 + 0.04), F + H + 0.2, 0.55), 0.07, 0.07, IRON, 0, up=c.x)
    a = np.linspace(np.pi + 0.05, -0.05, 11)
    P = np.stack([np.stack([c(u, F + H + np.sin(t) * 0.45, np.cos(t) * (W + 0.1)) for u in np.linspace(-L / 2 - 0.12, L / 2 + 0.12, 9)]) for t in a])
    m.skin(P, CORRODED, 0, back=(CORRODED, 0), solid=True, every=(2, 4), flip=np.cross(P[5, 0] - P[4, 0], P[4, 1] - P[4, 0]) @ c.y < 0)
    m.collide_box(c(0, F - 0.35, 0), c.x, c.y, c.z, vec(L / 2, 0.3, 1.2))
    return c


def hopper(m, o, yaw, roll=0.0, pitch=0.0, tint=NAVY, L=7.6):
    """Ore wagon: riveted sides that lean outwards over a hopper bottom."""
    c = Car(m, o, yaw, roll, pitch)
    c.chassis(L, 0, (-2.1, 2.1))
    B, W, F, H = 0.75, 1.42, 1.2, 1.75
    for s in (-1, 1):
        for (w0, v0, w1, v1) in ((B, F, W, F + 0.75), (W, F + 0.75, W, F + 0.75 + H)):
            a, b = c(-L / 2 + 0.2, v0, s * w0), c(L / 2 - 0.2, v0, s * w0)
            if s < 0:
                a, b = b, a
            V = c.y * (v1 - v0) + c.z * s * (w1 - w0)
            m.cut(rect(0, 0, L - 0.4, np.linalg.norm(V)), a, unit(b - a), unit(V), 0.05, RIVETED, tint, us=np.arange(1.2, L, 1.2))
        for u in np.linspace(-L / 2 + 0.3, L / 2 - 0.3, 7):
            c.bar((u, F + 0.7, s * (W + 0.05)), (u, F + 0.75 + H, s * (W + 0.05)), 0.09, 0.1, IRON, tint, up=c.z)
        c.bar((-L / 2 + 0.15, F + 0.75 + H, s * W), (L / 2 - 0.15, F + 0.75 + H, s * W), 0.14, 0.1, IRON, tint)
        O = c(s * (L / 2 - 0.2), F, s * W)
        m.cut(Polygon([(W - B, 0), (W + B, 0), (2 * W, 0.75), (2 * W, 0.75 + H), (0, 0.75 + H), (0, 0.75)]), O, -c.z * s, c.y, 0.05, RIVETED, tint)
        c.bar((s * (L / 2 - 0.2), F + 0.75 + H, -W), (s * (L / 2 - 0.2), F + 0.75 + H, W), 0.14, 0.1, IRON, tint)
    m.cut(rect(-L / 2 + 0.2, -B, L / 2 - 0.2, B), c(0, F, 0), c.x, -c.z, 0.05, CORRODED, 0)
    return c


def tanker(m, o, yaw, roll=0.0, pitch=0.0, tint=GREY, L=8.4):
    """Tank wagon: riveted barrel in its saddles, dome, ladder."""
    c = Car(m, o, yaw, roll, pitch)
    c.chassis(L, 0, (-2.3, 2.3))
    r, y = 1.12, 2.4
    a = np.linspace(0, np.pi / 2, 5)
    prof = [(r * np.sin(t), 0.35 * (1 - np.cos(t))) for t in a] + [(r, L - 0.75), *[(r * np.cos(t), L - 0.75 + 0.35 * np.sin(t)) for t in a[1:]]]
    prof[0], prof[-1] = (0.001, 0.0), (0.001, L - 0.4)
    m.lathe(c(-L / 2 + 0.2, y, 0), prof, RIVETED, tint, 28, axis=c.x)
    for u in (-3.0, -1.0, 1.0, 3.0):
        m.lathe(c(u, y, 0), [(r, -0.05), (r + 0.03, -0.05), (r + 0.03, 0.05), (r, 0.05)], IRON, 0, 28, axis=c.x)
    m.lathe(c(0, y + r - 0.12, 0), [(0.48, 0), (0.48, 0.55), (0.3, 0.68), (0.001, 0.7)], RIVETED, tint, 18, axis=c.y)
    for u in (-2.6, 2.6):
        for s in (-1, 1):
            c.bar((u, 1.1, s * 0.92), (u, y - 0.2, s * 1.08), 0.3, 0.1, IRON, 0, up=c.z)
    with m.fine():
        for s in (-1, 1):
            m.rod([c(-0.25 + 0, 1.1, s * 1.25), c(-0.25, y + 0.3, s * 1.22), c(-0.25, y + r, s * 0.6)], 0.02, PAINT, 0, 5)
            m.rod([c(0.25, 1.1, s * 1.25), c(0.25, y + 0.3, s * 1.22), c(0.25, y + r, s * 0.6)], 0.02, PAINT, 0, 5)
            for v in np.arange(1.3, y + 0.4, 0.3):
                m.rod([c(-0.25, v, s * 1.24), c(0.25, v, s * 1.24)], 0.013, PAINT, 0, 4)
    m.collide_box(c(0, y, 0), c.x, c.y, c.z, vec(L / 2 - 0.3, r * 0.92, r * 0.72))
    m.collide_box(c(0, y, 0), c.x, c.y, c.z, vec(L / 2 - 0.3, r * 0.66, r * 0.98))
    m.collide_box(c(0, 1.0, 0), c.x, c.y, c.z, vec(L / 2, 0.2, 1.1))
    return c


def flatcar(m, o, yaw, L=9.0):
    c = Car(m, o, yaw)
    c.chassis(L, 0, (-2.6, 2.6))
    with m.on("wall"):
        board(m, rect(-L / 2, -1.36, L / 2, 1.36), c(0, 1.2, 0), c.x, -c.z, 0.07, us=np.arange(-4, 5, 0.9))
    for s in (-1, 1):
        for u in (-3.6, -1.2, 1.2, 3.6):
            c.bar((u, 1.0, s * 1.42), (u, 2.2, s * 1.42), 0.08, 0.08, IRON, 0, up=c.z)
    k = 0
    for row, n in ((0, 4), (1, 3), (2, 2)):
        for i in range(n):
            w = (i - (n - 1) / 2) * 0.62
            m.pipe([c(-3.9 + 0.2 * (k % 3), 1.5 + row * 0.535, w), c(3.7 + 0.25 * (k % 2), 1.5 + row * 0.535, w)], 0.3, CORRODED, 0, 14, open_end=True)
            k += 1
    m.collide_box(c(0, 1.0, 0), c.x, c.y, c.z, vec(L / 2, 0.2, 1.36))
    m.collide_box(c(0, 1.55, 0), c.x, c.y, c.z, vec(3.8, 0.35, 1.2))
    m.collide_box(c(0, 2.35, 0), c.x, c.y, c.z, vec(3.8, 0.5, 0.62))
    return c


def locomotive(m, o, yaw, tint=TEAL):
    """Six coupled wheels, long boiler, open cab, tender where a garden has replaced the coal."""
    c = Car(m, o, yaw)
    r = 0.88
    wheels = (-1.6, 0.35, 2.3)
    for u in wheels:
        c.axle(u, r, 12, BRICKRED)
    for u in (4.4,):
        c.axle(u, 0.48, 8, BRICKRED)
    # Frames, rods, cylinders.
    for s in (-1, 1):
        c.bar((-4.6, 1.05, s * 0.55), (5.5, 1.05, s * 0.55), 0.06, 0.5, CORRODED, 0)
        w = s * (GAUGE / 2 + 0.17)
        c.bar((wheels[0], r - 0.3, w), (wheels[2], r - 0.3, w), 0.06, 0.14, IRON, 0, up=c.y)
        for u in wheels:
            m.lathe(c(u, r - 0.3, w - s * 0.02), [(0.12, -0.07), (0.12, 0.07), (0.001, 0.07)], CAST, 0, 12, axis=c.z * s)
        m.lathe(c(3.75, r + 0.02, s * 1.12), [(0.001, 0), (0.33, 0), (0.33, 1.15), (0.001, 1.15)], RIVETED, tint, 18, axis=c.x)
        c.bar((0.35, r - 0.3, w + s * 0.12), (3.8, r + 0.02, s * 1.12), 0.06, 0.12, IRON, 0)
        c.box((4.3, 1.66, s * 1.02), (1.2, 0.5, 0.42), RIVETED, tint)
        # Running board and its valance.
        c.bar((-2.9, 1.98, s * 1.08), (5.35, 1.98, s * 1.08), 0.62, 0.05, GRATE, 0)
        c.bar((-2.9, 1.88, s * 1.38), (5.35, 1.88, s * 1.38), 0.04, 0.2, PAINT, tint)
        m.collide_box(c(1.2, 1.96, s * 1.08), c.x, c.y, c.z, vec(4.1, 0.05, 0.32))
        for u in wheels:                                  # splashers
            a = np.linspace(0.25, np.pi - 0.25, 9)
            P = np.stack([np.stack([c(u + np.cos(t) * 1.0, max(2.0, r + np.sin(t) * 1.02 + 0.3), s * k) for k in (0.72, 0.98)]) for t in a])
            m.skin(P, PAINT, tint, back=(PAINT, tint), flip=np.cross(P[5, 0] - P[4, 0], P[4, 1] - P[4, 0]) @ c.y < 0)
        with m.fine():
            m.rod([c(-2.6, 3.42, s * 1.02), c(5.0, 3.42, s * 1.02)], 0.022, BRASS, 0, 6)
            for u in np.linspace(-2.2, 4.8, 6):
                m.rod([c(u, 3.42, s * 1.02), c(u, 3.4, s * 0.92)], 0.018, BRASS, 0, 5)
    # Boiler, smoke box, chimney, domes.
    y = 2.78
    m.lathe(c(-2.6, y, 0), [(0.98, 0), (0.98, 2.0), (0.93, 2.2), (0.9, 6.0)], RIVETED, tint, 30, axis=c.x)
    for u in (-0.7, 0.9, 2.4):
        m.lathe(c(u, y, 0), [(0.96, -0.04), (0.99, -0.04), (0.99, 0.04), (0.96, 0.04)], BRASS, 0, 30, axis=c.x)
    m.lathe(c(3.4, y, 0), [(0.9, 0), (0.98, 0.02), (0.98, 1.55), (0.94, 1.6)], CORRODED, BLACK, 30, axis=c.x)
    m.lathe(c(5.0, y, 0), [(0.94, 0), (0.86, 0.1), (0.5, 0.2), (0.001, 0.24)], CORRODED, BLACK, 30, axis=c.x)
    m.wheel(c(5.27, y, 0), c.x, 0.2, 0.05, 4, BRASS, 0, rim=0.04, hub=0.05, spoke=0.03, sides=16)
    for k in range(10):
        t = TAU * k / 10
        m.box(c(5.03, y + np.sin(t) * 0.88, np.cos(t) * 0.88), (0.1, 0.14, 0.1), CAST, 0, x=c.x, y=c.y * np.sin(t) + c.z * np.cos(t))
    m.lathe(c(4.2, y + 0.9, 0), [(0.36, 0), (0.24, 0.16), (0.24, 0.75), (0.34, 0.85), (0.34, 0.95), (0.24, 0.95)], CORRODED, BLACK, 20, axis=c.y)
    m.lathe(c(1.6, y + 0.84, 0), [(0.42, 0), (0.36, 0.1), (0.36, 0.42), (0.26, 0.6), (0.001, 0.68)], BRASS, 0, 22, axis=c.y)
    m.lathe(c(-0.4, y + 0.84, 0), [(0.4, 0), (0.34, 0.1), (0.34, 0.36), (0.22, 0.5), (0.001, 0.54)], PAINT, tint, 20, axis=c.y)
    m.collide_box(c(1.2, y, 0), c.x, c.y, c.z, vec(3.9, 0.94, 0.62))
    m.collide_box(c(1.2, y, 0), c.x, c.y, c.z, vec(3.9, 0.62, 0.94))
    m.collide_box(c(0.6, 1.1, 0), c.x, c.y, c.z, vec(5.0, 0.85, 0.8))
    # Buffer beam, lamps, guard irons.
    c.box((5.5, 1.1, 0), (0.12, 0.5, 2.6), RIVETED, BRICKRED)
    c.box((5.2, 1.98, 0), (0.75, 0.05, 2.6), RIVETED, tint, solid=True)
    for s in (-1, 1):
        m.lathe(c(5.55, 1.1, s * 0.87), [(0.13, 0), (0.1, 0.3), (0.06, 0.32), (0.06, 0.52), (0.25, 0.54), (0.23, 0.6), (0.001, 0.63)], CAST, 0, 16, axis=c.x)
        m.lathe(c(5.3, 2.28, s * 0.85), [(0.001, 0), (0.12, 0), (0.17, 0.24), (0.15, 0.26), (0.001, 0.2)], BRASS, 0, 14, axis=c.x)
        c.box((5.35, 2.06, s * 0.85), (0.16, 0.14, 0.14), CAST, 0)
    # Cab: open at the back, round windows on the boiler.
    F, H, W = 1.95, 2.35, 1.38
    for s in (-1, 1):
        O, U = c.side(-4.3, F, W, 1) if s > 0 else (c(-2.6, F, -W), -c.x)
        hole = soft(0.35, 1.05, 1.35, 1.95) if s > 0 else soft(0.35, 1.05, 1.35, 1.95)
        m.cut(rect(0, 0, 1.7, H).difference(hole), O, U, c.y, 0.04, PAINT, tint, back=PAINT, back_tint=CREAM)
    front = rect(0, 0, 2 * W, H + 0.12).difference(shapely.Point(W, y - F).buffer(0.99, 8))
    for s in (-1, 1):
        front = front.difference(shapely.Point(W + s * 0.98, 1.92).buffer(0.2, 6))
    m.cut(front, c(-2.6, F, W), -c.z, c.y, 0.04, PAINT, tint, back=PAINT, back_tint=CREAM, solid=False)
    a = np.linspace(np.pi, 0, 9)
    P = np.stack([np.stack([c(u, F + H - 0.05 + np.sin(t) * 0.36, np.cos(t) * (W + 0.12)) for u in np.linspace(-5.0, -2.4, 4)]) for t in a])
    m.skin(P, CORRODED, tint, back=(PAINT, CREAM), solid=True, flip=np.cross(P[5, 0] - P[4, 0], P[4, 1] - P[4, 0]) @ c.y < 0)
    c.box((-3.6, F - 0.04, 0), (2.2, 0.08, 2.7), CORRODED, 0, solid=True)
    m.lathe(c(-2.75, y - 0.2, 0), [(0.86, 0), (0.86, 0.12), (0.001, 0.14)], CAST, 0, 20, axis=-c.x)
    for w, v, k in ((0.0, 2.35, 0.2), (0.5, 3.5, 0.12), (-0.5, 3.5, 0.12), (0.0, 3.62, 0.14)):
        m.lathe(c(-2.88, v, w), [(k, 0), (k, 0.06), (0.001, 0.07)], BRASS, 0, 14, axis=-c.x)
    with m.fine():
        m.rod([c(-2.9, 3.2, -0.55), c(-3.35, 3.25, -0.2), c(-3.35, 3.25, 0.4)], 0.022, IRON, 0, 6)
        for w in (-0.35, -0.15, 0.25, 0.45):
            m.rod([c(-2.86, 3.05, w), c(-3.02, 3.0, w), c(-3.04, 2.86, w)], 0.014, BRASS, 0, 5)
    # Tender.
    t = Car(m, c(-7.6, 0, 0), yaw)
    t.chassis(5.0, 0, (-1.5, 0.0, 1.5))
    for s in (-1, 1):
        O, U = t.side(-2.4, 1.2, 1.34, s)
        m.cut(rect(0, 0, 4.8, 1.55), O, U, t.y, 0.05, RIVETED, tint, us=[1.6, 3.2])
        m.cut(rect(0, 0, 2.68, 1.55 if s < 0 else 1.0), t(s * 2.4, 1.2, s * 1.34), -t.z * s, t.y, 0.05, RIVETED, tint)
        t.bar((-2.4, 2.78, s * 1.36), (2.4, 2.78, s * 1.36), 0.1, 0.07, BRASS if s > 0 else IRON, 0)
    t.box((0, 1.9, 0), (4.7, 0.1, 2.6), CORRODED, 0, solid=True)
    m.garden(t(0, 1.98, 0), 2.1, 1.1, 0.95)
    m.spot("cab", c(-3.5, F + 0.05, 0.4))
    return c


def track(m, z, x0, x1, tint=0, gone=0.08):
    rng = m.rng
    for x in np.arange(x0, x1, 0.62):
        if rng.random() < gone:
            continue
        with m.on("wall@120"):
            m.box(vec(x + rng.uniform(-0.03, 0.03), BED + 0.06, z + rng.uniform(-0.05, 0.05)), (0.24, 0.15, 2.5), PLANKS, 0, x=rot(UP, rng.uniform(-0.05, 0.05)) @ X, wear=rng.uniform(0.3, 1.0))
    for s in (-1, 1):
        for y, w, h in ((RAIL - 0.02, 0.07, 0.04), (RAIL - 0.09, 0.02, 0.1), (RAIL - 0.15, 0.14, 0.025)):
            m.bar(vec(x0, y, z + s * (GAUGE / 2 + 0.035)), vec(x1, y, z + s * (GAUGE / 2 + 0.035)), w, h, CAST if y > RAIL - 0.05 else CORRODED, 0, wear=0.6)


def crossover(m, x0, z0, x1, z1):
    """Curved track from one line to the next."""
    t = np.linspace(0, 1, 19)
    x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * (3 * t ** 2 - 2 * t ** 3)
    mid = np.stack([x, 0 * x, z], 1)
    d = unit(np.gradient(mid, axis=0))
    n = np.cross(UP, d)
    for s in (-1, 1):
        m.rod(mid + n * s * (GAUGE / 2 + 0.035) + UP * (RAIL - 0.05), 0.05, CAST, 0, 4)
    for k in range(1, 18):
        with m.on("wall@120"):
            m.box(mid[k] + UP * (BED + 0.05), (0.24, 0.15, 2.5), PLANKS, 0, x=d[k], wear=m.rng.uniform(0.3, 1.0))


def signal(m, p, h, tint, drop, both=False, facing=X):
    """Semaphore: lattice mast, arm, spectacle plate, ladder."""
    p = np.asarray(p, float)
    m.lattice(p, p + UP * h, 0.42, 0.42, 0.6, 0.05, 0.03, IRON, WHITE, taper=0.6, solid=False)
    m.collide_box(p + UP * h / 2, X, UP, Z, vec(0.16, h / 2, 0.16))
    m.lathe(p + UP * h, [(0.16, 0), (0.06, 0.12), (0.1, 0.24), (0.001, 0.4)], CAST, tint, 10)
    s = unit(np.cross(UP, facing))
    a = p + UP * (h - 0.5) + facing * 0.2
    d = unit(s * np.cos(drop) - UP * np.sin(drop))
    v = np.cross(facing, d)
    m.cut(Polygon([(-0.3, -0.12), (1.5, -0.15), (1.42, 0.0), (1.5, 0.15), (-0.3, 0.12)]), a, d, v, 0.03, PAINT, tint, back=PAINT, back_tint=WHITE, solid=False)
    m.bar(a + d * 1.12 - v * 0.15 + facing * 0.004, a + d * 1.12 + v * 0.15 + facing * 0.004, 0.14, 0.012, PAINT, WHITE, up=facing)
    for k, c in ((0.0, BRICKRED), (0.27, TEAL)):
        m.lathe(a - d * 0.42 - v * k - facing * 0.03, [(0.1, 0), (0.13, 0), (0.13, 0.05), (0.1, 0.05)], IRON, c, 12, axis=facing)
    m.lathe(a - d * 0.42 + facing * -0.22, [(0.001, 0), (0.12, 0), (0.12, 0.18), (0.001, 0.18)], CAST, 0, 10, axis=facing)
    m.anchor(p + UP * (h + 0.2))


BOX = (-13.0, -24.2, -3.0, -19.2)          # signal box: x0, z0, x1, z1
CAB = 3.7                                  # its upper floor


def signal_box(b):
    """Brick below, glass above: whoever holds it holds the yard."""
    m = b.m
    x0, z0, x1, z1 = BOX
    W, D = x1 - x0, z1 - z0
    # Ground floor.
    for key, (f, w) in sides(x0, z0, x1, z1).items():
        holes = []
        if key == "s":
            holes = [round_arch(1.6, 0.9, 1.1, 1.7), round_arch(4.2, 0.0, 1.25, 2.4), round_arch(6.6, 0.9, 1.1, 1.7), round_arch(8.6, 0.9, 1.1, 1.7)]
        elif key == "n":
            holes = [round_arch(2.5, 0.9, 1.1, 1.7), round_arch(7.0, 0.9, 1.1, 1.7)]
        poly = rect(0, -0.8, w, CAB - 0.25)
        for h in holes:
            poly = poly.difference(h)
        m.plate(poly, f.O, f.U, UP, 0.36, BRICK, back=CONCRETE, rim=BRICK, brk=BRICK, chips=0.3)
        for h in holes:
            u0, v0, u1, v1 = h.bounds
            if v0 > 0.5:
                b.window(f, u0, v0, u1, v1, 0.2, cols=2, transom=True, frame=(PLANKS, WOOD[SAGE]))
                m.plate(rect(u0 - 0.12, v0 - 0.12, u1 + 0.12, v0), f.at(0, 0, -0.07), f.U, UP, 0.2, CONCRETE)
        m.plate(rect(-0.05, CAB - 0.4, w + 0.05, CAB - 0.24), f.at(0, 0, -0.06), f.U, UP, 0.12, CONCRETE)
        m.plate(rect(-0.04, -0.8, w + 0.04, 0.35), f.at(0, 0, -0.05), f.U, UP, 0.1, CONCRETE)
    m.plate(rect(x0, -z1, x1, -z0), vec(0, 0.06, 0), X, -Z, 0.4, FLOOR, back=CONCRETE)
    # Upper floor and its cabin of wood and glass.
    m.plate(rect(x0 - 0.1, -z1 - 0.1, x1 + 0.1, -z0 + 0.1), vec(0, CAB, 0), X, -Z, 0.25, PLANKS, back=PLANKS, us=np.arange(x0 + 1, x1, 1.0), rim=PLANKS, brk=PLANKS)
    H = 2.75
    for key, (f, w) in sides(x0, z0, x1, z1, CAB).items():
        poly = rect(0, 0, w, H)
        if key == "s":
            door = rect(w - 1.55, 0.02, w - 0.6, 2.1)
            wins = [(0.25 + k * 1.62, 0.95, 0.25 + k * 1.62 + 1.5, 2.35) for k in range(5)]
        elif key == "n":
            door, wins = None, [(1.4, 1.2, 2.8, 2.35), (7.2, 1.2, 8.6, 2.35)]
        else:
            door, wins = None, [(0.3 + k * 1.52, 0.95, 0.3 + k * 1.52 + 1.4, 2.35) for k in range(3)]
        for q in wins + ([door.bounds] if door else []):
            poly = poly.difference(rect(*q))
        board(m, poly, f.O, f.U, UP, 0.1, WOOD[SAGE], WOOD[CREAM], vs=[0.92])
        for q in wins:
            b.window(f, *q, 0.05, cols=3, transom=True, frame=(PLANKS, WOOD[WHITE]), t=0.05)
        if door:
            u0, _, u1, v1 = door.bounds
            leaf = f.at(u1, 0.02, -0.02)
            d = unit(-f.U * np.cos(1.9) + f.N * np.sin(1.9))
            board(m, rect(0, 0, 0.93, 2.06).difference(rect(0.18, 1.1, 0.75, 1.9)), leaf, d, UP, 0.045, WOOD[TEAL], WOOD[TEAL], solid=False)
    # Lever frame along the southern windows.
    colours = [BRICKRED, NAVY, BLACK, BRICKRED, WHITE, NAVY, BRICKRED, BLACK, OCHRE, NAVY, BRICKRED, WHITE, BLACK, NAVY]
    with m.steel(90):
        m.box(vec(-9.6, CAB + 0.18, z1 - 0.62), (6.0, 0.36, 0.5), CAST, 0, solid=True)
        for k, tint in enumerate(colours):
            x = -12.3 + k * 0.415
            lean = 0.18 if k not in (3, 8, 9) else -0.34
            a = vec(x, CAB + 0.3, z1 - 0.62)
            e = a + unit(vec(0, 1, lean)) * 1.1
            m.bar(a, e, 0.05, 0.03, PAINT, tint, up=Z)
            m.rod([e, e + unit(vec(0, 1, lean)) * 0.2], 0.022, BRASS, 0, 7)
            m.bar(a + vec(-0.06, 0.2, 0.3), a + vec(0.06, 0.2, 0.3), 0.1, 0.02, BRASS, 0)
        for k in range(7):                       # wires and rods to the points
            x = -11.6 + k * 0.7
            m.rod([vec(x, 0.35, z1 + 0.05), vec(x, 0.35, z1 + 1.6), vec(x + 2 + k * 2.3, 0.3, z1 + 2.2 + k * 0.12), vec(12 + k * 2, 0.3, z1 + 2.6 + k * 0.12)], 0.018, IRON, 0, 4)
        # Diagram of the yard on the back wall.
        g = Flat(vec(-9.6, CAB + 1.0, z0 + 0.16), X)
        m.panel(g.at(0, 0), X, UP, 2.9, 1.15, PAINT, CREAM, 0.03, tops=True)
        for k, v in enumerate((0.25, 0.5, 0.75, 0.95)):
            m.bar(g.at(0.15, v, -0.012), g.at(2.75 - 0.3 * k, v, -0.012), 0.012, 0.03, PAINT, NAVY, up=UP)
            if k:
                m.bar(g.at(0.5 + k * 0.45, v - 0.23, -0.012), g.at(0.9 + k * 0.45, v, -0.012), 0.012, 0.025, PAINT, NAVY, up=UP)
                m.lathe(g.at(1.6 + 0.3 * k, v, -0.02), [(0.035, 0), (0.035, 0.015), (0.001, 0.02)], BRASS, 0, 10, axis=Z)
    with m.steel():
        m.hip(x0 - 0.75, z0 - 0.08, x1 + 0.75, z1 + 0.75, CAB + H - 0.05, 1.5, ZINC, 0, back=(PAINT, CREAM), fascia=(PAINT, TEAL))
        m.pipe([vec(-11.2, CAB + H, z0 + 1.0), vec(-11.2, CAB + H + 2.1, z0 + 1.0)], 0.11, CORRODED, 0, 10, open_end=True)
        # Balcony and its stair.
        m.walkway([vec(-1.75, CAB, z1 + 0.72), vec(x0 - 0.1, CAB, z1 + 0.72)], 1.3, TEAL, rails=(True, False), ends=(False, True))
        m.rail([vec(-1.75, CAB, z1 + 0.09), vec(x1, CAB, z1 + 0.09)], tint=TEAL, broken=0)
        for x in np.arange(x0 + 0.6, x1 + 1.5, 2.25):
            m.bar(vec(x, CAB - 0.2, z1 + 1.32), vec(x, CAB - 1.5, z1), 0.08, 0.1, IRON, 0, up=X, caps=False)
        m.flight(vec(4.3, 0.0, z1 + 0.72), vec(-1.75, CAB, z1 + 0.72), 1.2, TEAL)
        for u in (0.0, 1.0):
            m.bar(vec(-1.8, -0.2, z1 + 0.12 + u * 1.2), vec(-1.8, CAB - 0.05, z1 + 0.12 + u * 1.2), 0.12, 0.12, IRON, 0, up=X)
    m.leaves(vec(x0, 2.6, (z0 + z1) / 2), -X, Z, 1.9, 2.5)
    m.climb(vec(-7.75, 3.3, z0), -Z, X, 1.5, 3.3, "ivy")                   # the back, whose eave is flush: straight to the roof
    m.garden(vec(-8, CAB + H + 0.9, z0 + 0.6), 3.0, 0.8, 0.6)
    m.glow(vec(-10.4, CAB + 1.7, (z0 + z1) / 2), 1.0, 6.5, (1.0, 0.95, 0.86))
    m.glow(vec(-5.6, CAB + 1.7, (z0 + z1) / 2), 0.8, 6.0, (1.0, 0.95, 0.86))
    m.glow(vec(-8.0, 1.8, (z0 + z1) / 2), 0.6, 6.0)
    m.fringe(vec(x0, CAB + H + 0.05, z1 + 0.78), vec(x1, CAB + H + 0.05, z1 + 0.78), Z, 1.5, 0.7, 0.45)
    m.fringe(vec(x0 - 0.78, CAB + H + 0.05, z0), vec(x0 - 0.78, CAB + H + 0.05, z1), -X, 2.6, 0.5, 0.2)
    m.leaves(vec(x1, 2.0, (z0 + z1) / 2), X, Z, 1.2, 2.0)
    m.spot("levers", vec(-9.6, CAB + 0.37, z1 - 0.62))
    m.spot("cabin", vec((x0 + x1) / 2, CAB + 0.01, (z0 + z1) / 2))
    m.foot(x0 - 0.5, z0 - 0.5, W + 1, D + 2)


def platform_roof(b):
    """Island platform and what is left of its butterfly canopy."""
    m = b.m
    x0, x1, z0, z1, y = -31.0, 9.0, 2.2, 8.8, 0.95
    F = b.F
    F.bite((x1 - 1, y, z0), (3.4, 2.0, 2.2), 0.3)
    m.plate(rect(x0, -z1, x1, -z0), vec(0, y, 0), X, -Z, 0.4, FLOOR, back=CONCRETE, field=F, us=np.arange(x0 + 4, x1, 4.0), vs=[-5.5], rebar=0.5, chips=0.5, brk=SECTION)
    for f, w in sides(x0, z0, x1, z1).values():
        m.plate(rect(0, -0.8, w, y - 0.3), f.O, f.U, UP, 0.35, BRICK, back=CONCRETE, field=F, brk=BRICK)
        with m.steel():
            for k in range(int(w / 1.4)):
                p = f.at((k + 0.5) * w / int(w / 1.4), y - 0.13, -0.06)
                if F(np.array([p]), 0.2)[0] > 0:
                    m.box(p + UP * m.rng.uniform(-0.01, 0.012), (w / int(w / 1.4) - 0.02, 0.3, 0.75), PALE, 0, x=f.U, wear=0.6, solid=True)
    for x, s in ((x0, -1),):                        # ramp for the trolleys
        m.slab(vec(x, y, 5.5), vec(x - 5.5, -0.1, 5.5), 4.0, 0.3, CONCRETE, 0)
    with m.steel():
        zc, low, high, reach = 5.5, 4.35, 5.0, 3.3
        cols = np.arange(x0 + 3.2, x1 - 1, 5.4)
        for i, x in enumerate(cols):
            m.lathe(vec(x, y, zc), [(0.26, 0), (0.26, 0.22), (0.15, 0.32), (0.11, 0.9), (0.09, 2.7), (0.16, 2.8), (0.16, 2.95), (0.1, 3.0), (0.1, low - y)], CAST, SAGE, 14)
            m.collide_box(vec(x, (y + low) / 2, zc), X, UP, Z, vec(0.12, (low - y) / 2, 0.12))
            for s in (-1, 1):
                m.bar(vec(x, low - 0.05, zc), vec(x, high - 0.05, zc + s * reach), 0.09, 0.16, IRON, SAGE, caps=False)
                m.rod(bezier(vec(x, 2.9 + 0.3, zc + s * 0.1), vec(x, low - 0.3, zc + s * 0.35), vec(x, high - 0.42, zc + s * 2.1), 8), 0.035, CAST, SAGE, 6)
                m.lathe(vec(x, low - 0.42, zc + s * 0.62), [(0.17, -0.02), (0.21, -0.02), (0.21, 0.02), (0.17, 0.02)], CAST, SAGE, 14, axis=X)
        for s in (-1, 1):
            for k, w in ((0.0, 0.1), (0.5, 0.08), (1.0, 0.12)):
                m.bar(vec(cols[0] - 1.6, low + (high - low) * k, zc + s * reach * k), vec(cols[-1] + 1.6, low + (high - low) * k, zc + s * reach * k), w, 0.12, IRON, SAGE)
            # Panels: zinc for the most part, a few of glass, some gone.
            xs = np.arange(cols[0] - 1.6, cols[-1] + 1.6, 1.35)
            for i, x in enumerate(xs):
                r = m.rng.random()
                if r < 0.16 or (s < 0 and 17 < i < 21):
                    continue
                a, e = vec(x, low + 0.08, zc + s * 0.12), vec(x, high + 0.08, zc + s * (reach + 0.1))
                V = unit(e - a)
                L = np.linalg.norm(e - a)
                N = np.cross(V, X) if np.cross(V, X)[1] > 0 else -np.cross(V, X)
                if r < 0.34:
                    m.add([a, a + X * 1.31, e + X * 1.31, e], N, [[0, 0], [1.3, 0], [1.3, L], [0, L]], 0, [[0, 1, 2], [0, 2, 3]] if np.cross(X, V) @ N > 0 else [[0, 2, 1], [0, 3, 2]], 0, 0, tan=X, surf="glass")
                    m.collide_box((a + e) / 2 + X * 0.65, X, N, V, vec(0.66, 0.03, L / 2))
                else:
                    m.sheet(a, a + X * 1.33, V, L, N, 0.03, CORRUG if i % 5 else CORRODED, SAGE if i % 4 else 0, 0.19, solid=True)
        # Name boards with nothing left but the shape of the letters, clock without hands.
        for x in (cols[1] + 2.7, cols[5] + 2.7):
            for q in (-1.3, 1.3):
                m.bar(vec(x + q, y, zc + 1.4), vec(x + q, y + 2.1, zc + 1.4), 0.08, 0.08, IRON, 0, up=X, solid=True)
            m.panel(vec(x - 1.5, y + 1.35, zc + 1.45), X, UP, 3.0, 0.7, PAINT, NAVY, 0.05, tops=True)
        # The lamplighter's ladder, at the western end.
        x = cols[0] - 1.68
        m.ladder(vec(x, y + 0.02, zc), vec(x, low + 0.12, zc), -X, 0.5, SAGE, cage=False)
        m.bar(vec(x + 0.06, low, zc - 1.2), vec(x + 0.06, low, zc + 1.2), 0.08, 0.12, IRON, SAGE)
        m.sheet(vec(cols[0] - 1.6, low + 0.1, zc - 0.3), vec(cols[-1] + 1.6, low + 0.1, zc - 0.3), Z, 0.6, UP, 0.02, ZINC, 0, 0.3, solid=True)       # valley gutter
    for i in (0, 3, 6):
        m.curtain(vec(cols[i] + 2.0, high - 0.05, zc + reach + 0.12), Z, 3.6, 2.0)
    m.curtain(vec(cols[4], high - 0.05, zc - reach - 0.12), -Z, 4.0, 2.4)
    for s in (-1, 1):
        m.fringe(vec(cols[0] - 1.6, high + 0.02, zc + s * (reach + 0.14)), vec(cols[-1] + 1.6, high + 0.02, zc + s * (reach + 0.14)), Z * s, 2.2, 0.8, 0.45)
    m.meadow(vec(x0 + 9, y + 0.02, zc - 1.6), 5.0, 1.2, 0.6)
    m.leaves(vec(cols[2], y + 1.6, zc + 0.12), Z, X, 0.3, 1.6)
    m.leaves(vec(cols[5], y + 1.6, zc - 0.12), -Z, X, 0.3, 1.6)
    m.garden(vec(cols[3], low + 0.2, zc), 4.6, 0.7, 0.9)
    m.garden(vec(x0 + 5, y + 0.02, zc - 2.2), 3.0, 0.7, 0.6)
    m.garden(vec(x1 - 6, y + 0.02, zc + 2.4), 3.0, 0.6, 0.6)
    m.spot("canopy", vec(cols[4], low + 0.15, zc))
    m.foot(x0 - 6, z0 - 0.4, x1 - x0 + 6.4, z1 - z0 + 0.8)


def gantry(m, x):
    """Signal bridge over the three lines."""
    z0, z1, h = 0.5, -17.0, 6.8
    for z in (z0, z1):
        for s in (-0.55, 0.55):
            m.lattice(vec(x + s, 0, z), vec(x + s, h - 0.6, z), 0.36, 0.5, 0.75, 0.07, 0.04, IRON, 0, solid=False)
        m.collide_box(vec(x, h / 2, z), X, UP, Z, vec(0.75, h / 2 - 0.4, 0.28))
        with m.on("wall"):
            m.box(vec(x, 0.1, z), (1.9, 0.6, 1.0), CONCRETE, 0, solid=True)
    m.lattice(vec(x, h - 0.45, z0 + 0.3), vec(x, h - 0.45, z1 - 0.3), 1.3, 0.8, 1.25, 0.09, 0.05, IRON, 0)
    m.walkway([vec(x, h, z0 + 0.35), vec(x, h, z1 - 0.35)], 1.3, OCHRE, ends=(False, True), holes=0.06)
    zl = z0 + 0.42
    m.ladder(vec(x, 0.35, zl), vec(x, h + 0.05, zl), Z, 0.5, OCHRE)

    for z, tint, drop, hh in ((-4.6, BRICKRED, 0.0, 3.6), (-9.6, BRICKRED, 0.75, 4.4), (-14.6, OCHRE, 0.0, 3.2)):
        signal(m, vec(x + 0.85, h - 0.7, z), hh, tint, drop, facing=X)
        m.bar(vec(x, h - 0.6, z), vec(x + 0.85, h - 0.6, z), 0.3, 0.16, IRON, 0)
    m.curtain(vec(x - 0.68, h - 0.05, -7.0), -X, 5.0, 2.6)
    m.anchor(vec(x, h - 0.9, -5.6))
    m.anchor(vec(x, h - 0.9, -12.0))


def water_tower(b, o):
    """Brick drum, riveted tank, conical cap: the best view of the valley's rails."""
    m = b.m
    o = np.asarray(o, float)
    r, y = 2.7, 8.2
    with m.on("wall"):
        # Eight sides of brick with blind arches, a door towards the tracks.
        a = np.linspace(0, TAU, 9) + TAU / 16
        for k in range(8):
            p, q = ring(o, r, a[k + 1]), ring(o, r, a[k])
            U = unit(q - p)
            w = np.linalg.norm(q - p)
            f = Flat(p, U)
            if f.N @ (p - o) < 0:
                f = Flat(q, -U)
            mid = f.at(w / 2, 0) - o
            poly = rect(0, -0.8, w, y - 0.1)
            if mid[2] > r * 0.8:
                hole = round_arch(w / 2, 0, 1.15, 2.3)
            else:
                hole = round_arch(w / 2, 4.6, 0.7, 1.7)
            m.plate(poly.difference(hole), f.O, f.U, UP, 0.4, BRICK, back=BRICK, brk=BRICK, chips=0.35)
            m.plate(rect(-0.06, y - 0.5, w + 0.06, y - 0.1), f.at(0, 0, -0.14), f.U, UP, 0.2, BRICK, brk=BRICK)
            m.plate(rect(-0.05, -0.8, w + 0.05, 0.5), f.at(0, 0, -0.1), f.U, UP, 0.15, CONCRETE)
    with m.steel():
        m.lathe(o + UP * (y - 0.1), [(0.01, 0), (3.1, 0.0), (3.1, 0.12)], RIVETED, SAGE, 28)
        m.lathe(o + UP * y, [(3.05, 0), (3.05, 4.4), (3.15, 4.4), (3.15, 4.5), (3.0, 4.55)], RIVETED, SAGE, 32)
        for k in (0.2, 2.2, 4.2):
            m.lathe(o + UP * (y + k), [(3.05, -0.08), (3.12, -0.06), (3.12, 0.06), (3.05, 0.08)], IRON, 0, 32)
        m.lathe(o + UP * (y + 4.5), [(3.35, -0.05), (3.35, 0.0), (0.5, 0.75), (0.5, 1.2), (0.001, 1.5)], RIVETED, SAGE, 32)
        m.collide_ring(o + UP * y, 3.08, 4.5, 16, lid=None)
        m.collide_ring(o + UP * (y + 4.5), 3.35, 0.75, 16, lid=0.1, top=0.5)
        t = np.radians(150)                        # both ladders to the south-west
        e = vec(np.cos(t), 0, np.sin(t))
        m.gallery(o, 3.05, 1.15, y, 16, SAGE, gaps=((t, 0.55),), rough=0.08)
        foot = o + e * 4.32
        m.ladder(foot + UP * 0.1, foot + UP * (y + 0.05), e, 0.5, SAGE)
        for k in (2.0, 4.6, 7.0):
            for s in (-0.25, 0.25):
                m.bar(foot + UP * k + np.cross(UP, e) * s, o + e * 2.4 + UP * k + np.cross(UP, e) * s, 0.05, 0.07, IRON, 0, caps=False)
        t2 = np.radians(200)
        e2 = vec(np.cos(t2), 0, np.sin(t2))
        top = o + e2 * 3.42
        m.ladder(top + UP * (y + 0.05), top + UP * (y + 4.5), e2, 0.5, SAGE, cage=False)
        # Spout over the first line.
        s = unit(vec(-0.3, 0, 1))
        m.pipe([o + UP * (y + 0.4) + s * 3.0, o + UP * (y + 0.4) + s * 4.7, o + UP * (y - 2.2) + s * 5.3], 0.17, RIVETED, SAGE, 12, radius=0.7, open_end=True)
        m.lathe(o + UP * (y + 5.9), [(0.02, 0), (0.02, 1.2)], IRON, 0, 6)
    m.garden(o + UP * (y + 0.05) + vec(2.6, 0, 2.6), 0.9, 0.5, 0.8)
    m.garden(o + UP * (y + 4.9) + vec(0.9, 0, 1.2), 1.4, 1.0, 1.0)
    for t0 in np.radians(np.arange(0, 360, 24)):
        e3, e4 = ring(o, 4.15, t0, y), ring(o, 4.15, t0 + 0.4, y)
        if abs((np.degrees(t0) - 150 + 180) % 360 - 180) > 25:
            m.fringe(e3, e4, unit(e3 - o - UP * y), 3.6, 0.7, 0.35)
    m.leaves(o + vec(r * 0.71, 3.8, -r * 0.71), vec(1, 0, -1), vec(1, 0, 1), 1.0, 3.6)
    m.anchor(o + UP * (y + 6.8))
    m.spot("vista", o + UP * (y + 4.95) + e2 * 1.6)
    m.foot(o[0] - 3.6, o[2] - 3.6, 7.2, 7.2)


def triage(out):
    b = Hall(81)
    m = b.m
    rng = m.rng
    # Ballast: one low bank for the three lines.
    with m.on("wall"):
        n = 40
        xs = np.linspace(-40, 40, n + 1)
        zs = np.array([-0.6, -1.4, -5.5, -10.5, -14.6, -15.4])
        ys = np.array([-0.15, BED, BED + 0.02, BED + 0.02, BED, -0.15])
        gx, gz = np.meshgrid(xs, zs, indexing="ij")
        P = np.stack([gx, np.broadcast_to(ys, gx.shape) + noise(np.stack([gx * 0.6, 0 * gx, gz * 0.6], -1).reshape(-1, 3), 4).reshape(gx.shape) * 0.07, gz], -1)
        end = np.minimum(1, (40 - np.abs(gx)) / 2.0)
        P[..., 1] = P[..., 1] * end - 0.2 * (1 - end)
        m.skin(P, RUBBLE, 0, flip=np.cross(P[1, 2] - P[0, 2], P[0, 3] - P[0, 2])[1] < 0, solid=True, every=(4, 1), wear=0.4)
    with m.steel():
        for z, x0, x1 in ((TRACKS[0], -37.5, 36.8), (TRACKS[1], -37.0, 37.5), (TRACKS[2], -36.8, 35.0)):
            track(m, z, x0, x1)
        crossover(m, -6.0, TRACKS[0], 7.0, TRACKS[1])
        crossover(m, 13.0, TRACKS[2], 26.0, TRACKS[1])
        for x, z in ((36.9, TRACKS[0]), (-36.9, TRACKS[2])):             # buffer stops
            s = np.sign(x)
            for w in (-0.75, 0.75):
                m.bar(vec(x, 0.2, z + w), vec(x, 1.5, z + w), 0.2, 0.26, RIVETED, BRICKRED, up=X, solid=True)
                m.bar(vec(x - s * -1.6, 0.2, z + w), vec(x, 1.35, z + w), 0.14, 0.2, RIVETED, BRICKRED, up=X)
            m.bar(vec(x - s * 0.1, 1.35, z - 1.2), vec(x - s * 0.1, 1.35, z + 1.2), 0.2, 0.42, RIVETED, WHITE, solid=True)
        locomotive(m, vec(-20.5, RAIL, TRACKS[1]), 180.0)
        boxcar(m, vec(-24.0, RAIL, TRACKS[0]), 0.0, tint=OXIDE, gap=(1.0, 0.1), seed=2)
        q = boxcar(m, vec(20.0, RAIL, TRACKS[2]), 180.0, tint=SAGE, gap=(1.0, 1.0), seed=3)
        m.spot("bunk", q(0, 1.24, 0))
        flatcar(m, vec(1.5, RAIL, TRACKS[1]), 0.0)
        # The derailment, at the eastern end.
        hopper(m, vec(27.0, 0.92, -5.6), 24.0, roll=74.0, tint=NAVY)
        hopper(m, vec(33.4, RAIL - 0.05, TRACKS[1] - 0.8), 12.0, roll=-7.0, pitch=2.0, tint=OXIDE)
        tanker(m, vec(28.0, 0.85, -18.6), -34.0, roll=-84.0, tint=CREAM)
        gantry(m, 12.0)
        water_tower(b, vec(-27.0, 0.0, -21.5))
        # Overhead lamps of the yard.
        for x, z in ((-14.0, -16.3), (30.0, 1.2)):
            m.lattice(vec(x, 0, z), vec(x, 11.0, z), 0.7, 0.7, 0.9, 0.07, 0.035, IRON, 0, taper=0.5)
            for s in (-1, 1):
                m.lathe(vec(x + s * 0.8, 10.7, z), [(0.34, 0), (0.12, 0.3), (0.05, 0.4)], CAST, SAGE, 12)
            m.bar(vec(x - 0.9, 11.05, z), vec(x + 0.9, 11.05, z), 0.06, 0.08, IRON, 0)
            m.anchor(vec(x, 10.9, z))
    with m.on("wall"):
        signal_box(b)
        platform_roof(b)
    # Brambles over the locomotive, trees between the lines.
    for u, w, s in ((-24.5, -9.6, 1.0), (-22.0, -6.4, 0.8), (-19.0, -9.9, 0.9), (-26.0, -7.0, 1.1), (-15.5, -6.2, 0.7), (-11.0, -9.8, 0.8)):
        m.bush(vec(u, 0.1, w), s)
    m.leaves(vec(-21.6, RAIL + 2.6, TRACKS[1] + 0.98), Z, X, 2.4, 1.0)
    m.leaves(vec(-19.0, RAIL + 2.4, TRACKS[1] - 0.98), -Z, X, 2.8, 1.1)
    m.garden(vec(-20.0, RAIL + 3.68, TRACKS[1]), 1.6, 0.3, 0.8)
    m.garden(vec(-24.0, RAIL + 3.85, TRACKS[0]), 3.4, 0.6, 0.8)
    m.garden(vec(33.4, RAIL + 2.2, -8.8), 2.6, 0.8, 1.0)
    m.curtain(vec(-24.0, RAIL + 3.42, TRACKS[0] - 1.45), -Z, 3.6, 1.8)
    m.curtain(vec(19.0, RAIL + 3.42, TRACKS[2] + 1.45), Z, 2.4, 1.0)
    for x in np.arange(-34, 34, 5.0):                            # the lines go under the grass
        for z in TRACKS:
            m.garden(vec(x + rng.uniform(-1, 1), BED + 0.02, z), 2.4, 0.65, rng.uniform(0.5, 1.0))
        for z in (TRACKS[0] - 2.2, (TRACKS[0] + TRACKS[1]) / 2, (TRACKS[1] + TRACKS[2]) / 2):
            m.meadow(vec(x + rng.uniform(-1, 1), BED + 0.02, z), 2.3, 0.55, rng.uniform(0.6, 1.0))
    m.meadow(vec(1.5, RAIL + 1.12, TRACKS[1]), 5.0, 1.0, 0.9)
    m.tree(vec(-31.5, 0.1, TRACKS[1] + 0.2), 0.85)
    m.tree(vec(36.6, 0.1, TRACKS[2]), 0.9)
    m.tree(vec(7.5, 0.1, TRACKS[2] + 0.4), 0.62)
    for kind, p in (("copper", (-24.0, 2.0, TRACKS[0])), ("copper", (12.0, 6.86, -16.2)), ("herb", (-34.0, 0.0, 14.0)), ("herb", (31.0, 0.0, 9.0)), ("mushroom", (-8.0, 0.08, -21.6)), ("honey", (1.4, 4.6, 5.5))):
        m.pick(kind, *p)
    for q in ((-32, -9.6, 22, 3.2), (-28.6, -4.6, 9.2, 3.2), (15.4, -14.6, 9.2, 3.2), (-3.2, -9.6, 9.4, 3.2), (22.5, -8.6, 15, 6), (23, -22, 10, 7)):
        m.foot(*q)                 # only under the vehicles: grass grows between the rails
    m.finish(out, "triage", rays=32, ground=True)


MODELS = {"triage": triage}

if __name__ == "__main__":
    run(MODELS)
