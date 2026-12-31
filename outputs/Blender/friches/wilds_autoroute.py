"""Le Viaduc: two decks of motorway leaving the hill for the valley, given back to the forest. One still
carries its cars, now full of ferns; the other fell, and only its piers stand, each with a garden on its head.

    python wilds_autoroute.py <raw folder> [piece ...]

Frame: the road runs along x; it leaves the hill (west) and crosses the valley (east), ten metres below.
"""
import sys

import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from camp_models import RAW, TIMBER
from ruinlib import CONCRETE, CRACKED, RENDER, RUST, SECTION, UP, Collapse, noise, unit, vec
from ruins_models import GREY, IRON, OCHRE as YELLOW, WHITE
from wilds_place import Place

ROAD = 5.3                                   # top of the deck
A0, A1 = -5.6, 5.0                           # northern deck: edges (z)
B0, B1 = 8.4, 19.0                           # southern deck
PIERS = [-48.0, -30.0, 4.0, 22.0, 40.0, 58.0]


def main(folder, only):
    m = Place("autoroute", 61)
    rng, g = m.rng, m.on_ground
    look = {"paint": (0.66, 0.66, 0.61), "moss": 1.35}
    # Northern deck: the span between the piers of x = 22 and x = 40 came down at its far end.
    N = Collapse(4)
    N.add(lambda p: np.maximum(22.6 - p[:, 0], p[:, 0] - 39.6) + noise(p * 0.6, 3) * 0.9)
    N.add(lambda p: 64.5 - p[:, 0] + noise(p * 0.45, 5) * 1.8)
    N.add(lambda p: p[:, 0] + 66 + noise(p * 0.45, 6) * 1.5)
    N.bite((-11.5, ROAD, 3.2), (3.4, 3.0, 2.3), 0.3)
    N.bite((13.0, ROAD, -5.2), (3.0, 3.0, 2.2), 0.3)
    N.bite((50.0, ROAD, 4.6), (3.6, 3.0, 2.0), 0.3)
    S = Collapse(9)
    S.add(lambda p: 5.5 - p[:, 0] + noise(p * 0.45, 7) * 2.0)
    S.add(lambda p: p[:, 0] + 58 + noise(p * 0.45, 8) * 2.0)
    S.bite((-19.0, ROAD, 17.6), (4.4, 3.0, 3.2), 0.3)
    S.bite((-2.0, ROAD, 9.0), (3.8, 3.0, 2.4), 0.3)
    road = lambda u, v: (CRACKED if noise(np.array([[u * 0.23, v * 0.23, 1.0]]), 4)[0] < 0.25 else SECTION, GREY)

    def slab(x0, x1, z0, z1, field, O=None, U=vec(1, 0, 0), V=vec(0, 0, -1), t=0.42, bias=0.0):
        O = vec(0, ROAD, 0) if O is None else O
        m.plate(rect(x0, -z1, x1, -z0), O, U, V, t, CRACKED, back=CONCRETE, rim=CONCRETE, field=field, bias=bias, us=np.arange(-72, 80, 2.6), vs=np.arange(-20, 8, 2.65),
                chips=0.25, bevel=0.03, front_cell=road, rebar=1.6, res=0.45)

    def girders(x0, x1, z0, z1, field):
        """Four deep beams and their cross walls, where the deck still stands."""
        zs = np.linspace(z0 + 1.3, z1 - 1.3, 4)
        for z in zs:
            x = x0
            while x < x1 - 0.1:
                e = min(x + 3.0, x1)
                c = vec((x + e) / 2, ROAD - 0.42 - 0.62, z)
                if field(np.array([[c[0], ROAD, z]]), -0.5)[0] > 0:
                    m.bar(vec(x, c[1], z), vec(e + 0.01, c[1], z), 0.46, 1.24, CONCRETE, wear=float(rng.uniform(0.02, 0.16)), caps=True, solid=True)
                    m.bar(vec(x, c[1] - 0.68, z), vec(e + 0.01, c[1] - 0.68, z), 0.72, 0.20, CONCRETE, wear=0.12)
                x = e
        for x in np.arange(x0 + 0.6, x1, 6.0):
            if field(np.array([[x, ROAD, (z0 + z1) / 2]]), -0.8)[0] > 0:
                m.bar(vec(x, ROAD - 0.95, zs[0]), vec(x, ROAD - 0.95, zs[-1]), 0.26, 1.0, CONCRETE, wear=0.4)

    def pier(x, z0, z1, crown=True):
        """Hammerhead pier with a tapering shaft."""
        c, w = (z0 + z1) / 2, z1 - z0
        base = min(m.ground(x, c - 2), m.ground(x, c + 2)) - 1.2
        top = ROAD - 1.86
        if top - base < 2.0:
            return
        poly = Polygon([(-2.0, base), (2.0, base), (1.75, top - 1.7), (w / 2 - 0.4, top - 0.55), (w / 2 - 0.4, top), (-w / 2 + 0.4, top), (-w / 2 + 0.4, top - 0.55), (-1.75, top - 1.7)])
        with m.on("wall"):
            m.plate(poly, vec(x + 0.75, 0, c), vec(0, 0, -1), UP, 1.5, CRACKED, back=CRACKED, rim=CRACKED, us=np.arange(-6, 6.1, 1.6), vs=np.arange(-12, 6, 1.5), chips=0.35, bevel=0.06,
                    front_cell=lambda u, v: (CRACKED if noise(np.array([[u, v * 0.3, x]]), 2)[0] > -0.35 else CONCRETE, 0))
            for z in np.linspace(z0 + 1.3, z1 - 1.3, 4):
                m.box((x, top + 0.06, z), (0.9, 0.14, 0.8), RUST, IRON, wear=0.5)

    def parapet(z, side, x0, x1, field, lost=0.15):
        """Low concrete barrier, block by block; a rail of rust above it."""
        x, posts = x0, []
        while x < x1:
            L = rng.uniform(2.2, 3.4)
            c = vec(x + L / 2, ROAD, z)
            if field(np.array([[c[0] - L / 2, ROAD, z], [c[0] + L / 2, ROAD, z]]), -0.25).min() > 0 and rng.random() > lost:
                d = rng.normal(0, 0.012)
                u = unit(vec(1, 0, d))
                m.box(c + UP * 0.36, (0.30, 0.74, L - 0.05), CONCRETE if rng.random() < 0.6 else CRACKED, x=np.cross(UP, u), wear=float(rng.uniform(0.3, 0.7)), solid=True)
                m.box(c + UP * 0.10 - vec(0, 0, side * 0.12), (0.34, 0.24, L - 0.05), CONCRETE, x=np.cross(UP, u), wear=0.6)
                posts += [c - u * L * 0.3, c + u * L * 0.3]
            else:
                posts.append(None)
            x += L
        with m.fine(110.0):
            for p, q in zip(posts[:-1], posts[1:]):
                if p is None:
                    continue
                m.bar(p + UP * 0.70, p + UP * 1.18, 0.05, 0.05, RUST, IRON, up=vec(1, 0, 0))
                if q is not None and rng.random() < 0.8:
                    m.rod([p + UP * 1.16, (p + q) / 2 + UP * (1.16 - rng.uniform(0, 0.06)), q + UP * 1.16], 0.035, RUST, IRON, 6)

    def lines(z0, z1, field, x0, x1):
        with m.fine(70.0):
            for z, dash in ((z0 + 0.75, False), (z0 + 4.2, True), (z0 + 7.7, True), (z1 - 0.65, False)):
                for x in np.arange(x0, x1, 1.0):
                    if dash and int(x) % 7 > 2:
                        continue
                    if field(np.array([[x, ROAD, z], [x + 1, ROAD, z]]), -0.35).min() > 0 and noise(np.array([[x * 0.31, z, 4.0]]), 9)[0] > -0.12:
                        m.bar(vec(x, ROAD + 0.004, z), vec(x + 0.98, ROAD + 0.004, z), 0.15, 0.012, RENDER, WHITE, caps=False, wear=0.9)

    with m.piece("nord", **look):
        slab(-70, 68, A0, A1, N)
        girders(-66, 22.6, A0, A1, N)
        girders(39.4, 64.0, A0, A1, N)
        parapet(A0 + 0.2, -1, -66, 66, N)
        parapet(A1 - 0.2, 1, -66, 66, N, 0.25)
        lines(A0, A1, N, -64, 64)
        # The fallen span, still held by its bars at the pier of x = 22: a slope down to the valley.
        foot = g(41.0, -0.3, 0.25)
        head = vec(22.2, ROAD - 0.05, -0.3)
        d = unit(foot - head)
        L = float(np.linalg.norm(foot - head))
        R = Collapse(14).bite((L * 0.45, 0, -4.6), (3.2, 4.0, 1.8), 0.3)
        n = unit(np.cross(d, vec(0, 0, -1)))
        cut = lambda p, bias=0.0, jag=1.0: R(np.stack([(p - head) @ d, (p - head) @ n, p[:, 2]], 1), bias, jag)
        slab(-0.8, L + 0.6, A0 + 0.15, A1 - 0.15, cut, head, d, vec(0, 0, -1), 0.42, 0.4)
        for z in (-4.0, -1.5, 1.0, 3.5):
            for k in range(6):
                a, b = head + d * (L * k / 6) - n * 1.02 + vec(0, 0, z), head + d * (L * (k + 1) / 6) - n * 1.02 + vec(0, 0, z)
                if b[1] > m.ground(b[0], b[2]) - 0.4:
                    m.bar(a, b, 0.46, 1.2, CONCRETE, wear=0.14, up=n)
        for z in np.arange(A0 + 0.6, A1 - 0.4, 0.42):
            if rng.random() < 0.6:
                q = rng.normal(size=3) * 0.10
                m.rod([vec(21.6, ROAD - 0.2, z), vec(22.3, ROAD - 0.16, z) + q, head + d * 0.7 - n * 0.2 + vec(0, 0, z + 0.3)], 0.014, RUST, 0, 4)
        m.stones([(41 + rng.normal() * 2.2, rng.uniform(-6.5, 6.0)) for _ in range(22)], (1.0, 0.7, 0.8), SECTION, 0.55)
    with m.piece("sud", **look):
        slab(-62, 9, B0, B1, S)
        girders(-58, 5.0, B0, B1, S)
        parapet(B0 + 0.2, -1, -58, 5, S, 0.3)
        parapet(B1 - 0.2, 1, -58, 5, S, 0.2)
        lines(B0, B1, S, -56, 5)
        # Gardens left on the heads of the piers.
        for x, r in ((22.0, 3.4), (40.0, 2.6), (58.0, 3.8)):
            I = Collapse(int(x))
            I.add(lambda p, x=x, r=r: r - np.abs(p[:, 0] - x) + noise(p * 0.7, int(x)) * 1.0)
            I.add(lambda p, x=x: 4.6 - np.abs(p[:, 2] - (B0 + B1) / 2) + noise(p * 0.6, int(x) + 3) * 1.2)
            slab(x - 6, x + 6, B0, B1, I)
            for z in np.linspace(B0 + 1.3, B1 - 1.3, 4):
                m.bar(vec(x - r + 0.5, ROAD - 1.04, z), vec(x + r - 0.7, ROAD - 1.04, z), 0.46, 1.24, CONCRETE, wear=0.14, solid=True)
            m.plant("garden", (x, ROAD + 0.02, (B0 + B1) / 2), hx=r * 0.8, hz=3.6, r=1.0)
            m.plant("tree" if x != 40 else "bush", (x - 0.6, ROAD, (B0 + B1) / 2 + 1.2), s=0.75, **({"ground": False} if x != 40 else {}))
            for z in (B0 + 0.3, B1 - 0.3):
                m.plant("curtain", (x, ROAD - 0.1, z), n=vec(0, 0, -1 if z < 12 else 1), w=2 * r * 0.8, l=float(rng.uniform(2.5, 6.0)))
            m.anchor((x + r * 0.5, ROAD + 0.4, B0 + 0.4))
        # Its spans, broken on the slope: tilted plates half taken by the ground.
        for x, z, w, L, yaw, tilt, roll in ((12.5, 13.4, 8.2, 9.5, 6, 20, 4), (30.5, 14.6, 8.6, 11.0, -8, 13, -9), (49.0, 12.4, 7.4, 10.0, 14, -17, 6), (32.0, 25.5, 5.0, 6.0, 40, 24, 0)):
            a, b, c = np.radians([yaw, tilt, roll])
            U = vec(np.cos(a) * np.cos(b), -np.sin(b), np.sin(a) * np.cos(b))
            V = unit(np.cross(UP, U))
            V = V if V[2] < 0 else -V
            V = unit(V + UP * np.sin(c))
            V = unit(V - U * (V @ U))
            o = vec(x, m.ground(x, z) + 0.75, z)
            T = Collapse(int(x * 3))
            T.add(lambda p, o=o, L=L, w=w: np.minimum(L / 2 - np.abs((p - o) @ U), w / 2 - np.abs((p - o) @ V)) + noise(p * 0.7, int(x)) * 0.7)
            slab(-L / 2 - 1, L / 2 + 1, -w / 2 - 1, w / 2 + 1, T, o, U, V)
        m.stones([(rng.uniform(8, 60), 13.5 + rng.normal() * 5) for _ in range(46)], (1.1, 0.7, 0.9), SECTION, 0.6)
    with m.piece("piles", **look):
        for x in PIERS:
            pier(x, A0, A1)
            pier(x, B0, B1)
    # ---- the gantry, the panels, the emergency post
    def sign(c, right, w, h, px, up=UP, back=True):
        """Painted panel facing right x up; px = rectangle of the sheet."""
        right, up = unit(right), unit(up)
        n = np.cross(right, up)
        p = np.array([c - right * w / 2 - up * h / 2, c + right * w / 2 - up * h / 2, c + right * w / 2 + up * h / 2, c - right * w / 2 + up * h / 2]) + n * 0.03
        x0, y0, x1, y1 = np.array([px[0], px[1], px[0] + px[2], px[1] + px[3]]) / 1024
        G = {"pos": p, "nrm": np.broadcast_to(n, (4, 3)).copy(), "tan": np.broadcast_to(right, (4, 3)).copy(), "uv": np.array([[x0, y1], [x1, y1], [x1, y0], [x0, y0]]),
             "col": np.ones((4, 4)), "tri": np.array([[0, 1, 2], [0, 2, 3]])}
        m.raw("sign", G)
        if back:
            m.box(c, (w, h, 0.04), RUST, IRON, x=right, y=up, wear=0.4)
            for s in (-0.3, 0.3):
                m.bar(c - n * 0.06 + up * h * s - right * w / 2, c - n * 0.06 + up * h * s + right * w / 2, 0.07, 0.05, RUST, IRON, up=up)
    Y, X = ROAD + 6.2, -16.0
    with m.piece("panneaux", **look):
        for z in (A0 + 0.7, B1 - 0.7):
            for dx in (-0.35, 0.35):
                m.rod([vec(X + dx, ROAD - 0.3, z), vec(X + dx, Y + 0.55, z)], 0.10, RUST, GREY, 8)
            for k in range(8):
                y = ROAD + 0.3 + 0.78 * k
                m.bar(vec(X - 0.35, y, z), vec(X + 0.35, y + (0.72 if k % 2 else 0.0), z), 0.05, 0.05, RUST, GREY)
            m.collide_box(vec(X, (ROAD + Y) / 2, z), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.42, (Y - ROAD) / 2, 0.12))
        z0, z1 = A0 + 0.7, B1 - 0.7
        for dx, dy in ((-0.35, -0.45), (0.35, -0.45), (-0.35, 0.45), (0.35, 0.45)):
            m.rod([vec(X + dx, Y + dy, z) for z in np.linspace(z0, z1, 5)], 0.055, RUST, GREY, 6)
        with m.fine(150.0):
            zs = np.linspace(z0, z1, 21)
            for i, (p, q) in enumerate(zip(zs[:-1], zs[1:])):
                s = 1 if i % 2 else -1
                for dx in (-0.35, 0.35):
                    m.rod([vec(X + dx, Y - 0.45 * s, p), vec(X + dx, Y + 0.45 * s, q)], 0.026, RUST, GREY, 4)
                m.rod([vec(X - 0.35, Y + 0.45, p), vec(X + 0.35, Y + 0.45, q)], 0.022, RUST, GREY, 4)
        # Maintenance walk on top of it: grating to stand on.
        m.box((X, Y + 0.50, (z0 + z1) / 2), (0.86, 0.05, z1 - z0), RUST, IRON, wear=0.7, solid=True)
        m.ladder_iron(vec(X - 0.55, ROAD, A0 + 0.7), Y + 0.5, vec(-1, 0, 0))
        # Drivers came from the west: the panels look at them (-x). One of them hangs by a corner.
        west = vec(0, 0, 1)
        sign(vec(X - 0.52, Y + 0.35, -0.4), west, 7.2, 2.11, (0, 0, 1024, 300))
        t = np.radians(17)
        sign(vec(X - 0.52, Y - 0.55, 13.6), vec(0, -np.sin(t), np.cos(t)), 4.6, 1.99, (0, 310, 600, 260), up=vec(0, np.cos(t), np.sin(t)))
        for x, z, w, px, turn in ((-39.0, A0 - 0.7, 2.6, (610, 310, 414, 260), 7), (-27.0, B1 + 0.7, 2.8, (680, 590, 344, 210), -10), (-55.0, A0 - 0.6, 1.15, (10, 590, 210, 210), 4), (12.0, A0 + 0.7, 0.8, (240, 590, 180, 210), -5)):
            h = w * px[3] / px[2]
            a = np.radians(turn)
            r = vec(np.sin(a) * 1.0, 0, np.cos(a))
            base = max(ROAD if A0 < z < B1 else -99, m.ground(x, z))
            c = vec(x, base + 1.9 + h / 2, z)
            sign(c, r, w, h, px)
            for s in ((-0.32, 0.32) if w > 1.5 else (0.0,)):
                m.rod([vec(x + 0.07, base - 0.6, z) + r * w * s, c + r * w * s + UP * h * 0.4 + vec(0.07, 0, 0)], 0.045, RUST, GREY, 7)
        # What those who came after wrote.
        sign(vec(20.6, ROAD + 1.15, 2.2), vec(0.18, 0, 1), 3.2, 0.31, (0, 810, 1024, 100))
        sign(vec(20.55, ROAD + 0.72, 1.6), vec(0.18, 0.05, 1), 1.5, 0.31, (0, 920, 500, 104))
        with m.on("wood"):
            for z in (0.9, 3.4):
                m.log(vec(20.68, ROAD - 0.1, z), vec(20.7, ROAD + 1.5, z), 0.05, TIMBER, RAW, 6, 0.02, solid=False)
        # Orange emergency post.
        c = vec(-7.4, ROAD, A0 + 0.75)
        m.box(c + UP * 0.72, (0.34, 1.44, 0.28), RENDER, YELLOW, wear=0.5, solid=True)
        m.box(c + UP * 1.50, (0.40, 0.14, 0.34), RENDER, YELLOW, wear=0.7)
        m.box(c + UP * 1.02 + vec(0, 0, 0.145), (0.22, 0.30, 0.02), RUST, IRON)
    # ---- the bridge of the hunters, over the missing span, to the last island
    with m.piece("passage"):
        m.bridge(vec(20.4, ROAD + 0.03, -2.6), vec(41.4, ROAD + 0.03, -2.6), 1.25, 1.0, missing=(11, 30))
        # Rough stair from the central gap down to the shade under the decks.
        m.deck(rect(-1.0, A1 - 0.1, 1.6, B0 + 0.1), ROAD + 0.03, along=0)
        # From the top of the hill, over the parapet.
        a = g(-38.6, A0 - 0.72, 0.05)
        m.flight(a, vec(-33.8, ROAD + 0.70, A0 - 0.72), 1.2, rails=(True, False))
        m.deck(rect(-33.9, A0 - 1.35, -32.0, A0 + 0.1), ROAD + 0.76, along=90)
        a = g(9.8, 6.7)
        m.flight(vec(a[0], a[1], 6.7), vec(1.5, ROAD + 0.03, 6.7), 1.2, rails=(True, True), step=0.23)
    # ---- cars, tyres, nests of ferns
    cars = [(-50.0, -2.6, 88, 0), (-34.0, 1.9, 96, 1), (-24.6, -3.3, 84, 1), (-9.0, -1.0, 118, 1), (6.4, 1.2, 80, 1), (15.0, -1.8, 97, 0), (47.5, -1.4, 72, 1), (56.0, 1.8, 95, 0),
            (-42.0, 12.2, -86, 1), (-29.0, 15.7, -98, 0), (-10.5, 12.0, -70, 1)]
    for x, z, d, green in cars:
        m.thing("voiture", (x, ROAD - 0.02, z), d, 0.92, reach=130.0)
        if green:
            m.plant("garden", (x, ROAD + 1.32, z), hx=0.9, hz=0.55, r=1.0, yaw=float(90 - d))
            for s in (-1, 1):
                m.plant("strand", (x + rng.uniform(-1, 1), ROAD + 1.25, z + s * 0.8), n=vec(0, 0, s), l=1.0)
    m.thing("voiture", g(34.0, 9.6, 0.1), 24, 0.9, tilt=(0, 172), reach=130.0)
    m.thing("pneu", (-20.2, ROAD, 1.6), 0, 0.0)
    m.thing("pneu", (-20.0, ROAD + 0.2, 1.7), 40, 0.0)
    m.thing("jante", (-31.0, ROAD, 3.4), 0, 0.0, tilt=(0, 90))
    m.thing("bloc_a", (19.4, ROAD, -4.2), 92, 1.0)
    m.thing("bloc_b", (19.0, ROAD, 4.0), 84, 1.0)
    m.thing("valise", (-8.2, ROAD, 1.4), 40, 0.8)
    for x, z in ((52.0, -4.4), (-44.0, -5.0)):
        m.thing("lampadaire", (x, ROAD, z), 0 if x > 0 else 180, 0.1, tilt=(0, 0) if x < 0 else (6, 9), reach=160.0)
    # ---- the forest on the road
    for x in np.arange(-60, 64, 5.5):
        for z0, z1, F in ((A0, A1, N), (B0, B1, S)):
            for edge, s in ((z0 + 0.1, -1), (z1 - 0.1, 1)):
                if F(np.array([[x, ROAD, edge]]), -0.3)[0] > 0 and rng.random() < 0.72:
                    drop = ROAD - m.ground(x, edge)
                    if drop > 1.5:
                        m.plant("curtain", (x, ROAD + 0.02, edge + s * 0.12), n=vec(0, 0, s), w=float(rng.uniform(3, 5)), l=float(min(drop - 0.6, rng.uniform(1.6, 6.5))))
            z = rng.choice([z0 + 1.1, z1 - 1.1])
            if F(np.array([[x, ROAD, z]]), -0.6)[0] > 0:
                m.plant("garden", (x, ROAD + 0.02, z), hx=2.4, hz=0.9, r=float(rng.uniform(0.6, 1.0)))
    for x, z, s in ((-57.0, 1.0, 0.9), (-17.5, -4.2, 0.8), (1.0, 3.6, 0.7), (60.6, -2.0, 0.85), (-37.0, 16.6, 1.0), (-3.6, 16.8, 0.8)):
        m.plant("tree", (x, ROAD, z), s=s, ground=False)
    # Great trees that came up between the two decks, and around.
    m.giant(-24.0, -16.0, 0, 30, 1.0)
    m.giant(16.0, -15.5, 2, 120, 1.0, ivy=0.0)
    m.giant(31.0, -17.0, 0, 210, 1.05, ivy=12.0)
    m.giant(-6.0, 30.0, 1, 300, 1.1)
    m.giant(47.0, 28.0, 2, 10, 0.95)
    m.giant(-44.0, 29.0, 0, 80, 1.0)
    # ---- ways up, finds
    for x in (40.0, 58.0):
        m.climb((x + 0.79, (ROAD + m.ground(x, 0)) / 2 - 0.6, -0.3), (1, 0, 0), 1.6, (ROAD - m.ground(x, 0)) / 2 + 0.4)
    m.climb((21.21, (ROAD + m.ground(22, 13)) / 2 - 0.6, 13.7), (-1, 0, 0), 1.6, (ROAD - m.ground(22, 13)) / 2 + 0.4)
    m.anchor((22.0, ROAD + 0.5, A0 + 0.3), (40.4, ROAD + 0.8, A0 + 0.3), (40.4, ROAD + 0.8, A1 - 0.3), (X, Y + 0.7, 2.0), (X, Y + 0.7, 13.0), (63.0, ROAD + 0.6, 0.0), (5.0, ROAD + 0.8, B0 + 0.3))
    for x, z, k in ((-7, 2.5, 1.0), (6, 7.0, 1.0), (16, 3.0, 0.8)):
        m.lamp((x, 2.6, z), k, 11.0, kind="day")
    m.vista((61.2, ROAD, 1.6), "Le bout de la route", vec(120, -10, 0))
    m.vista((X, Y + 0.53, 5.4), "Portique de l’autoroute", vec(-60, 10, 5))
    m.relic(vec(-8.7, ROAD + 1.44, -1.0), "Peluche de la banquette arrière",
            "Un ours sans yeux, ceinture bouclée. Sur l’étiquette, une écriture d’enfant : « Ne pas oublier. » La fougère qui pousse par le toit ne l’a pas écrasé : elle a grandi autour.", 60)
    m.relic(vec(-7.4, ROAD + 1.58, A0 + 0.75), "Carnet de la borne 218",
            "« Appel 1 : panne sèche. Appel 2 : panne sèche. Appel 340 : ce n’est plus une panne, monsieur, nous sommes tous à pied. Marchez vers les arbres, il y fait frais. »", 10)
    m.footprint(-66, A0 - 0.5, 132, B1 - A0 + 1)
    m.clearing(32, 0, 12, 0.7)
    m.clearing(-60, 6, 9, 0.6)
    m.gather("copper", (-20.6, ROAD, 2.4), (55.2, ROAD, 3.4), g(34.6, 11.6))
    m.gather("mushroom", g(-31.0, 6.7), g(20.0, 7.0), g(39.0, 17.0))
    m.gather("herb", (0.6, ROAD, -3.6), g(27, -9))
    m.gather("honey", (22.0, ROAD, 16.6))
    for k in range(20):
        x, z = rng.uniform(4, 62), rng.uniform(-12, 24)
        m.plant("drift", g(x, z), name=["fern", "hogweed", "nettle", "fern"][k % 4], r=2.4, n=9, lo=0.8, hi=1.35)
    for x, z in ((14, -9.5), (45, -9), (52, 23), (26, 22), (-14, 24), (-50, -10)):
        m.plant("bush", g(x, z), s=float(rng.uniform(0.8, 1.2)))
    m.save(folder, only=only or None)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
