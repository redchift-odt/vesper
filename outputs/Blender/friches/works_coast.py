"""The coast of Port Azur: Le Phare (lighthouse on its cliff), La Criée (tiled fish market, flooded), La Grève
(beach of the old bones, an arena).

    python works_coast.py <raw folder> [name ...]          then sites/works/bake.gd
"""
import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from ruinlib import ASHLAR, BRICK, CONCRETE, FLOOR, PLANKS, RENDER, SECTION, TILES
from works_fold import drywall
from works_lib import *
from works_moor import round_arch, voussoirs
from works_port import WOOD, board, buoy, coil, skiff, trawler


# ================================================================ the lighthouse

T0 = vec(10.1, 0, 1.0)               # axis of the tower
WATCH = 34.0                         # floor of the watch room, level of the gallery
TURNS = 4.9
BANDS = (0.0, 11.7, 19.0, 26.4)      # limewash: white, a red girdle, white again


def girth(v):
    return 3.0 + 2.35 * np.clip(1 - np.asarray(v, float) / 35.0, 0, 1) ** 1.6


def stair_angle(y):
    """Azimuth (from +x towards +z) of the spiral stair at the height y."""
    return np.pi + 0.55 + TAU * TURNS * np.asarray(y, float) / WATCH


def tower_of_light(b):
    m = b.m
    c = T0
    high = 12.65                                             # the window by which the ivy enters
    wa = float(stair_angle(high - 0.9))
    to_u = lambda az: around(-np.degrees(az), float(girth(-1.2)))
    door = to_u(np.pi)
    hatch = np.pi / 10                                       # azimuth of the way out to the gallery, one pane wide
    k_ = float(girth(-1.2)) / 3.0
    holes = [round_arch(door, 0.0, 1.25, 2.4), round_arch(to_u(wa), high, 1.7, 2.3), rect(to_u(hatch) - 0.52 * k_, WATCH, to_u(hatch) + 0.52 * k_, WATCH + 2)]
    for y in (5.2, 9.0, 18.4, 24.0, 29.2):
        a = float(stair_angle(y - 1.1))
        holes.append(round_arch(to_u(a), y, 0.7, 1.5))
    with m.on("wall"):
        # Steps built into the wall.
        n = 137
        for i in range(n):
            y = WATCH * (i + 1) / n
            a = float(stair_angle(y))
            e = vec(np.cos(a), 0, np.sin(a))
            r = float(girth(y)) - 0.62
            m.box(c + e * (r - 0.52) + UP * (y - 0.11), (1.24, 0.22, max(0.5, TAU * TURNS / n * (r - 0.35) + 0.03)), ASHLAR, 0, x=e, solid=True, wear=0.7)
        r = float(girth(WATCH)) - 0.6
        a1 = float(stair_angle(WATCH))
        a = np.linspace(a1 - 2.0, a1 + 0.02, 12)
        well = Polygon([(np.cos(t) * (r - 1.2), np.sin(t) * (r - 1.2)) for t in a] + [(np.cos(t) * (r + 0.4), np.sin(t) * (r + 0.4)) for t in a[::-1]]).buffer(0)
        disc = shapely.Point(0, 0).buffer(r + 0.1, 10).difference(well)
        m.plate(shapely.transform(disc, lambda q: (q + [c[0], c[2]]) * [1, -1]), vec(0, WATCH, 0), X, -Z, 0.28, FLOOR, back=CONCRETE)
        m.plate(shapely.transform(shapely.Point(0, 0).buffer(3.4, 10), lambda q: (q + [c[0], c[2]]) * [1, -1]), vec(0, 0.04, 0), X, -Z, 0.3, FLOOR)
        # Corbels and stone of the outer gallery, broken on the landward side.
        for k in range(20):
            t = TAU * k / 20
            e = vec(np.cos(t), 0, np.sin(t))
            R = float(girth(WATCH - 0.6))
            m.bar(c + e * (R - 0.1) + UP * (WATCH - 0.75), c + e * (R + 1.0) + UP * (WATCH - 0.32), 0.24, 0.32, ASHLAR, 0, wear=0.5)
    with m.steel():
        # Limewash over the courses: white, with a girdle of old red that the sailors knew.
        m.shell(c, girth, -1.2, WATCH + 0.9, 0.62, LIMEWASH, WHITE, holes=holes, metal=False, back=LIMEWASH, back_tint=WHITE, brk=BLOCKS, rim=PALE, vs=sorted([*np.arange(0, WATCH, 2.4), *BANDS[1:3]]),
                front_cell=lambda u, v: (LIMEWASH, BRICKRED if BANDS[1] < v < BANDS[2] else WHITE), bevel=0.03, step=0.55, sides=24)
        for y, h, k in ((0.0, 1.1, 0.22), (BANDS[1] - 0.16, 0.3, 0.12), (BANDS[2] - 0.14, 0.3, 0.12), (WATCH - 0.45, 0.45, 0.12)):
            r = float(girth(y))
            m.lathe(c + UP * y, [(r, -0.8 if y == 0 else -0.06), (r + k, -0.8 if y == 0 else 0), (r + k, h), (r, h + 0.1)], PALE, 0, 40)
        R = float(girth(WATCH))
        m.gallery(c, R - 0.05, 1.45, WATCH + 0.02, 28, CREAM, brackets=0, layer=FLAGS, rough=0.1)
        m.lathe(c + UP * (WATCH - 0.3), [(R, 0), (R + 1.42, 0.0), (R + 1.46, 0.26), (R + 1.4, 0.3)], PALE, 0, 40)
        q = np.linspace(0.02, 1, 100)
        with m.steel(120):                                        # inner hand rail
            pts = []
            for t in q:
                y = WATCH * t
                rad = float(girth(y)) - 0.62 - 1.1
                pts.append(c + vec(np.cos(float(stair_angle(y))) * rad, y + 1.0, np.sin(float(stair_angle(y))) * rad))
            m.rod(pts, 0.025, BRASS, 0, 6)
            for p in pts[::2]:
                m.rod([p - UP * 1.0, p], 0.014, IRON, 0, 4)
        # Lantern: a low iron wall, ten tall panes in their astragals, a ribbed cupola, half of it blown away.
        y0, H, rl = WATCH + 0.9, 3.6, 2.35
        am = np.linspace(0, TAU, 41)
        P = np.stack([ring(c, r, am, y0 + y) for r, y in ((R - 0.05, 0), (rl + 0.1, 0.02), (rl, 0.1), (rl, 0.75), (rl + 0.08, 0.8), (rl - 0.08, 0.8))])
        shut = np.broadcast_to((am[1:] + am[:-1]) / 2 > TAU / 10, (5, 40))
        m.skin(P, RIVETED, SAGE, back=(PAINT, CREAM), keep=shut, solid=True, every=(1, 2), close=True)
        for s_ in (0.02, TAU / 10 - 0.02):                          # jambs, and the leaf left open
            m.bar(ring(c, rl, s_, WATCH), ring(c, rl, s_, y0 + 0.8), 0.1, 0.16, IRON, SAGE, up=vec(np.cos(s_), 0, np.sin(s_)))
        h0 = ring(c, rl + 0.05, 0.0, WATCH + 0.06)
        m.panel(h0, unit(vec(1, 0, -0.35)), UP, 1.0, 1.6, RIVETED, SAGE, 0.04, solid=False)
        m.panel(h0 + unit(vec(1, 0, -0.35)) * 1.0, -unit(vec(1, 0, -0.35)), UP, 1.0, 1.6, RIVETED, CREAM, 0.01, solid=False)
        for k in range(10):
            a0, a1_ = TAU * k / 10, TAU * (k + 1) / 10
            p, q_ = ring(c, rl, a0, y0 + 0.8), ring(c, rl, a1_, y0 + 0.8)
            m.bar(p, p + UP * H, 0.08, 0.12, IRON, SAGE, up=unit(p - c - UP * (y0 + 0.8)))
            m.bar(p + UP * H, q_ + UP * H, 0.14, 0.16, IRON, SAGE)
            m.bar(p + UP * H * 0.5, q_ + UP * H * 0.5, 0.05, 0.06, IRON, SAGE, caps=False)
            U = unit(q_ - p)
            f = Flat(p, U) if np.cross(U, UP) @ (p - c) > 0 else Flat(q_, -U)
            w = np.linalg.norm(q_ - p)
            for j in range(1 if k == 0 else 0, 2):
                b.glass(f, 0.06, H * 0.5 * j + 0.05, w - 0.06, H * 0.5 * (j + 1) - 0.05, 0.0, state=[0.2, 0.5, 0.9, 0.55, 0.95, 0.15, 0.6, 0.9, 0.45, 0.8][(k * 3 + j) % 10])
        yt = y0 + 0.8 + H
        t = np.linspace(0, np.pi / 2, 9)
        P = np.stack([ring(c, (rl + 0.18) * np.cos(q2), am, yt + 0.08 + (rl * 0.72) * np.sin(q2)) for q2 in t[:-1]])
        P[:, -1] = P[:, 0]
        mid = (am[1:] + am[:-1]) / 2
        keep = np.array([[abs((x - 5.4 + np.pi) % TAU - np.pi) > 0.75 - 0.08 * i or i > 5 for x in mid] for i in range(len(t) - 2)])
        m.skin(P, COPPER, 0, back=(CORRODED, 0), keep=keep, solid=True, every=(2, 3), wear=0.4, close=True)
        for k in range(10):
            a0 = TAU * k / 10
            m.rod([ring(c, (rl + 0.12) * np.cos(q2), a0, yt + 0.08 + rl * 0.72 * np.sin(q2)) for q2 in t[:-1]], 0.045, IRON, SAGE, 5)
        m.lathe(c + UP * (yt + rl * 0.72 - 0.05), [(0.42, 0), (0.42, 0.12), (0.22, 0.2), (0.34, 0.5), (0.3, 0.75), (0.05, 0.95), (0.03, 2.6)], COPPER, 0, 18)
        m.bar(c + UP * (yt + 3.2) - X * 0.7, c + UP * (yt + 3.2) + X * 0.7, 0.03, 0.05, IRON, 0)
        m.anchor(c + UP * (yt + 1.2))
        # The lens: brass cage, rings of glass, three of them on the floor.
        o = c + UP * (y0 + 0.5)
        m.lathe(o - UP * 1.36, [(0.75, 0), (0.75, 0.12), (0.4, 0.2), (0.32, 0.9), (0.62, 1.05), (0.62, 1.2)], CAST, SAGE, 20)
        m.collide_ring(c + UP * WATCH, 0.62, 3.0, 10, lid=0)
        for k in range(6):
            e = vec(np.cos(TAU * k / 6), 0, np.sin(TAU * k / 6))
            m.rod([o - UP * 0.16 + e * 0.5, o + UP * 0.6 + e * 0.72, o + UP * 1.4 + e * 0.72, o + UP * 2.2 + e * 0.42], 0.022, BRASS, 0, 6)
        for y, r2 in ((-0.16, 0.5), (0.6, 0.72), (1.4, 0.72), (2.2, 0.42)):
            m.lathe(o + UP * y, [(r2 - 0.03, -0.03), (r2 + 0.04, -0.03), (r2 + 0.04, 0.03), (r2 - 0.03, 0.03), (r2 - 0.03, -0.03)], BRASS, 0, 30)
        with m.on("glass"):
            for j in range(9):
                if j in (2, 6):
                    continue
                y, r2 = 0.02 + j * 0.24, np.interp(0.02 + j * 0.24, [0, 0.6, 1.4, 2.2], [0.5, 0.69, 0.69, 0.42])
                m.lathe(o + UP * y, [(r2 - 0.05, 0), (r2 + 0.03, 0.1), (r2 - 0.05, 0.2)], 0, 0, 30)
            for p, r2, tilt in ((c + vec(1.2, WATCH + 0.12, -0.95), 0.5, 0.2), (c + vec(-0.7, WATCH + 0.1, -1.35), 0.42, 0.12)):
                m.lathe(p, [(r2 - 0.05, 0), (r2 + 0.03, 0.08), (r2 - 0.05, 0.16)], 0, 0, 26, axis=unit(vec(tilt, 1, 0.1)))
    # Ivy from the ground to the high window.
    e = vec(np.cos(wa), 0, np.sin(wa))
    ymid = (high + 0.1) / 2
    lean = (float(girth(0.5)) - float(girth(high))) / high
    m.climb(c + e * (float(girth(ymid)) + 0.03) + UP * ymid, unit(e + UP * lean), np.cross(UP, e), 0.6, ymid * 1.004, "ivy", r=float(girth(ymid)))
    m.leaves(c + e * (float(girth(4.0)) + 0.03) + UP * 4.0, unit(e + UP * lean), np.cross(UP, e), 1.9, 4.0, r=float(girth(4.0)))
    for az, y, w, h in ((wa + 0.62, 7.4, 0.8, 7.0), (wa - 0.55, 5.6, 0.7, 5.4), (4.5, 5.0, 1.5, 5.0), (4.9, 9.0, 0.7, 9.0), (5.5, 2.6, 1.2, 2.6)):
        e2, r2 = vec(np.cos(az), 0, np.sin(az)), float(girth(y))
        l2 = (float(girth(0.5)) - float(girth(2 * y))) / (2 * y)
        m.leaves(c + e2 * (r2 + 0.03) + UP * y, unit(e2 + UP * l2), np.cross(UP, e2), w, h, r=r2)
    for az in np.linspace(3.4, 6.0, 9):
        e2 = vec(np.cos(az), 0, np.sin(az))
        m.fringe(c + e2 * (R + 1.4) + UP * (WATCH - 0.1) - np.cross(UP, e2) * 0.7, c + e2 * (R + 1.4) + UP * (WATCH - 0.1) + np.cross(UP, e2) * 0.7, e2, 4.5, 0.5, 0.3)
    m.glow(c + UP * (WATCH + 1.8), 0.7, 5.0, (1.0, 0.94, 0.84))
    for y in (3.0, 9.5, 16.0, 22.5, 29.0):
        m.glow(c + UP * y, 0.55, 7.0, (0.92, 0.94, 1.0))
    m.spot("lens", c + UP * (y0 + 1.5))
    m.curtain(c + vec(np.cos(2.2), 0, np.sin(2.2)) * (R + 1.42) + UP * (WATCH - 0.2), vec(np.cos(2.2), 0, np.sin(2.2)), 2.6, 5.0)
    m.spot("watch", c + UP * (WATCH + 0.02))
    m.spot("vista", c + vec(np.cos(0.6), 0, np.sin(0.6)) * (R + 0.7) + UP * (WATCH + 0.05))
    return rl


def keeper(b):
    """The keeper's house at the foot of the tower."""
    m = b.m
    x0, z0, x1, z1, EAVE, RISE = -8.0, -2.6, 5.0, 4.4, 2.9, 2.5
    zm = (z0 + z1) / 2
    with m.on("wall"):
        for key, (f, w) in sides(x0, z0, x1, z1).items():
            if key in "ew":
                poly = Polygon([(0, -1.2), (w, -1.2), (w, EAVE), (w / 2, EAVE + RISE), (0, EAVE)])
                hs = [round_arch(w / 2, EAVE + 0.2, 0.9, 1.3)] if key == "w" else [rect(w / 2 - 0.72, 0.02, w / 2 + 0.52, 2.35)]
                if key == "w":
                    hs += [rect(1.2, 0.95, 2.2, 2.25), rect(w - 2.2, 0.95, w - 1.2, 2.25)]
            else:
                poly = rect(0, -1.2, w, EAVE)
                hs = [rect(u, 0.95, u + 1.05, 2.25) for u in ((1.5, 4.0, 9.8) if key == "s" else (2.4, 6.0, 9.6))]
                if key == "s":
                    hs.append(rect(7.0, 0.02, 8.1, 2.25))
            for h in hs:
                poly = poly.difference(h)
            m.plate(poly, f.O, f.U, UP, 0.5, RENDER, back=RENDER, tint=9, back_tint=1, brk=SECTION, bevel=0.03)
            for h in hs:
                u0, v0, u1, v1 = h.bounds
                m.plate(rect(u0 - 0.2, v0 - (0.16 if v0 > 0.5 else 0), u1 + 0.2, v1 + 0.24).difference(h), f.at(0, 0, -0.05), f.U, UP, 0.12, ASHLAR)
                if 0.5 < v0 < 2:
                    b.window(f, u0, v0, u1, v1, 0.2, cols=2, transom=False, frame=(PLANKS, WOOD[TEAL]))
                    b.shutters(f, u0, v0, u1, v1, WOOD[TEAL], d=-0.08)
            for u in (-0.02, w - 0.4):
                m.plate(rect(u, -1.2, u + 0.42, EAVE - 0.05), f.at(0, 0, -0.045), f.U, UP, 0.1, ASHLAR)
        m.plate(rect(x0 + 0.2, -z1 + 0.2, x1 - 0.2, -z0 - 0.2), vec(0, 0.05, 0), X, -Z, 0.3, TILES, front_cell=lambda u, v: (TILES, 6 if (int(np.floor(u)) + int(np.floor(v))) % 2 else 13), us=np.arange(x0 + 1, x1), vs=np.arange(np.ceil(-z1), -z0, 1.0))
        m.plate(rect(0, 0, z1 - z0 - 0.8, EAVE - 0.05).difference(rect(3.6, -1, 4.8, 2.15)), vec(-1.6, 0.05, z0 + 0.4), Z, UP, 0.2, RENDER, tint=6, back_tint=1)
        # Chimney.
        m.box(vec(x0 + 0.7, EAVE + RISE, zm), (0.8, 2.2, 1.3), BRICK, 0, wear=0.5, solid=True)
        m.box(vec(x0 + 0.7, EAVE + RISE + 1.1, zm), (1.0, 0.16, 1.5), ASHLAR, 0, wear=0.6)
    with m.steel():
        nu, nv = 33, 11
        uu, vv = np.meshgrid((np.arange(nu - 1) + 0.5) / (nu - 1), (np.arange(nv - 1) + 0.5) / (nv - 1))
        n = noise(np.stack([uu * 22, vv * 8, 0 * uu], -1).reshape(-1, 3), 6).reshape(uu.shape)
        south = ((uu - 0.28) / 0.17) ** 2 + ((vv - 0.55) / 0.5) ** 2 + n * 0.5 > 1
        north = ((uu - 0.62) / 0.12) ** 2 + ((vv - 0.7) / 0.35) ** 2 + n * 0.5 > 1
        k = 0.3
        A, B, C_, D = vec(x0 - k, EAVE - 0.02, z1 + k), vec(x1 + 0.1, EAVE - 0.02, z1 + k), vec(x1 + 0.1, EAVE - 0.02, z0 - k), vec(x0 - k, EAVE - 0.02, z0 - k)
        r0, r1 = vec(x0 - k, EAVE + RISE + 0.18, zm), vec(x1 + 0.1, EAVE + RISE + 0.18, zm)
        for (a, b_, c, d), keep in (((A, B, r1, r0), south), ((C_, D, r0, r1), north)):
            m.pitch(a, b_, c, d, SLATES, 0, back=(SLATES, 0), n=(nv, nu), keep=keep)
            m.bar(a, b_, 0.1, 0.12, ZINC, 0)
            with m.on("wall@150"):
                for t in np.linspace(0.02, 0.98, 15):                  # rafters
                    p, q = a + (b_ - a) * t, d + (c - d) * t
                    m.bar(p - UP * 0.12, q - UP * 0.12, 0.09, 0.14, PLANKS, WOOD[BROWN], caps=False)
        m.lathe(vec(x0 - k, EAVE + RISE + 0.2, zm), [(0.12, 0), (0.12, x1 - x0 + k)], ZINC, 0, 8, axis=X)
    m.climb(vec(x0, EAVE / 2 + 0.05, zm + 0.2), -X, Z, 0.75, EAVE / 2 + 0.1, "ivy")
    m.garden(vec(x0 + 4.0, EAVE + 1.0, z0 + 1.0), 2.4, 0.7, 0.7)
    m.garden(vec(-4.6, 0.06, 2.6), 1.6, 0.9, 0.7)
    m.leaves(vec(-2.5, 1.5, z1), Z, X, 1.6, 1.5)
    m.leaves(vec(-5.0, 1.45, z0), -Z, X, 2.4, 1.5)
    m.fringe(vec(x0, EAVE - 0.05, z1 + 0.3), vec(x1, EAVE - 0.05, z1 + 0.3), Z, 1.6, 0.6, 0.3)
    m.fringe(vec(x0, EAVE - 0.05, z0 - 0.3), vec(x1, EAVE - 0.05, z0 - 0.3), -Z, 1.8, 0.6, 0.3)
    m.meadow(vec(x0 + 4.0, EAVE + 1.35, z1 - 1.6), 2.2, 0.5, 0.8)
    m.glow(vec(-5.0, 1.9, zm), 0.8, 6.0)
    m.glow(vec(1.8, 1.9, zm), 0.7, 5.5)
    m.spot("hearth", vec(x0 + 1.0, 0.06, zm))
    m.spot("room", vec(2.0, 0.06, zm))


def phare(out):
    b = Hall(141)
    m = b.m
    land = Land("phare")
    g = lambda x, z: float(land(x, z)) - land.y
    tower_of_light(b)
    keeper(b)
    with m.steel():
        drywall(m, [(16.5, -15.0), (18.6, -8.0), (18.8, 0.0), (17.6, 6.6), (13.6, 11.4), (6.0, 14.4), (-4.0, 14.6), (-13.0, 12.6)], 0.95, 0.6, g, 6, ruin=0.45)
        # White stacks in the sea, one of them pierced.
        sea = -7.0 - land.y
        for x, z, h, w, t, yaw, s in ((44.0, 14.0, 21.0, 11.0, 8.0, 0.4, 61), (58.0, 24.0, 13.0, 8.0, 6.0, 1.2, 62), (37.0, 33.0, 15.0, 7.5, 6.0, 0.2, 64)):
            m.monolith(vec(x, sea, z), h, w, t, yaw, (0.04, -0.05), WHITEROCK, 0, seed=s, rough=0.3)
        m.monolith(vec(41.0, sea + 11.6, 13.5), 15.0, 6.0, 5.0, np.radians(-62), (0, np.radians(84)), WHITEROCK, 0, seed=66, rough=0.24, sink=0)
        for x, z, h, w, s in ((24.0, 12.0, 5.0, 4.6, 71), (27.0, -6.0, 7.0, 5.0, 72), (22.0, 22.0, 6.0, 5.6, 73), (2.0, 27.0, 7.0, 6.0, 74), (-14.0, 26.0, 5.0, 5.0, 75)):
            m.monolith(vec(x, g(x, z) - 1.6, z), h, w, w * 0.7, s * 1.0, (0.12, -0.1), WHITEROCK, 0, seed=s, rough=0.3)
        # Flag mast, bell of the fogs, bench stones.
        m.lathe(vec(14.6, 0, -8.6), [(0.16, -0.4), (0.12, 0.2), (0.07, 8.0), (0.12, 8.05), (0.001, 8.25)], PAINT, WHITE, 12)
        m.bar(vec(14.6, 6.2, -10.2), vec(14.6, 6.2, -7.0), 0.07, 0.07, PAINT, WHITE)
        for z in (-10.1, -7.1):
            m.cable(vec(14.6, 7.9, -8.6), vec(14.6, 6.2, z), 0.02, 0.01, n=4, sides=4)
        for s_ in (-1, 1):
            m.bar(vec(13.4 + s_ * 0.8, 0, 7.8), vec(13.4 + s_ * 0.5, 2.2, 7.8), 0.14, 0.14, IRON, 0, up=Z, solid=True)
        m.bar(vec(12.7, 2.2, 7.8), vec(14.1, 2.2, 7.8), 0.14, 0.18, IRON, 0)
        m.lathe(vec(13.4, 1.25, 7.8), [(0.42, 0), (0.38, 0.05), (0.28, 0.4), (0.24, 0.62), (0.1, 0.74), (0.001, 0.76)], BRASS, 0, 22)
        m.lathe(vec(13.4, 1.25, 7.8), [(0.24, 0.6), (0.36, 0.05), (0.42, 0.0)], CORRODED, 0, 22)
    for kind, (x, z), y in (("herb", (-10.0, 9.0), None), ("herb", (14.0, -12.0), None), ("honey", (-6.0, -4.6), None), ("crystal", (T0[0] - 1.6, 0.3), WATCH + 0.04), ("copper", (3.8, 3.4), 0.07)):
        m.pick(kind, x, g(x, z) if y is None else y, z)
    m.foot(-8.6, -3.2, 14.0, 8.2)
    m.foot(4.4, -4.6, 11.4, 11.2)
    m.finish(out, "phare", rays=32, ground=True)

    m = Works(5)
    with m.on("wall"):
        m.box((-1.5, 1.4, 0.9), (13, 3.2, 7), RENDER, 9)
    with m.steel():
        for y0, y1, tint in ((-1.0, BANDS[1], WHITE), (BANDS[1], BANDS[2], BRICKRED), (BANDS[2], WATCH - 0.4, WHITE)):
            m.lathe(T0, [(float(girth(y)), y) for y in np.linspace(y0, y1, 5)], LIMEWASH, tint, 16)
        m.lathe(T0, [(3.0, WATCH - 0.4), (4.45, WATCH - 0.2), (4.45, WATCH), (3.0, WATCH), (3.0, WATCH + 0.9)], PALE, 0, 14)
        m.lathe(T0 + UP * (WATCH + 0.9), [(2.35, 0), (2.35, 0.8), (2.0, 0.8), (2.0, 4.3), (2.55, 4.4), (1.8, 5.6), (0.4, 6.2), (0.05, 6.5), (0.05, 8.6)], COPPER, 0, 12)
        for s in (-1, 1):
            m.pitch(vec(-8.2 if s > 0 else 5.0, 2.9, 0.9 + s * 3.8), vec(5.0 if s > 0 else -8.2, 2.9, 0.9 + s * 3.8), vec(5.0 if s > 0 else -8.2, 5.5, 0.9), vec(-8.2 if s > 0 else 5.0, 5.5, 0.9), SLATES, 0, n=(2, 2), solid=False)
        for x, z, h, w, t in ((44.0, 14.0, 21.0, 9.0, 7.0), (58.0, 24.0, 13.0, 7.0, 5.0), (37.0, 33.0, 15.0, 6.5, 5.0)):
            m.lathe(vec(x, sea, z), [(w / 2, 0), (w * 0.42, h * 0.7), (w * 0.3, h * 0.94), (0.01, h)], WHITEROCK, 0, 9, squash=t / w)
    m.finish(out, "phare_loin", rays=12, ground=True, cell=0)


# ================================================================ the fish market

def criee(out):
    b = Hall(151)
    m = b.m
    rng = m.rng
    F = b.F
    X0, X1, Z0, Z1 = -28.0, 12.0, -24.5, -5.0            # the hall
    ZA, ZB = -19.4, -10.1                                 # rows of columns
    DOCK, NAVE, WALL = 0.95, 0.24, 6.3
    BAYS = 10
    W = (X1 - X0) / BAYS
    F.bite((X0 + 1.0, 9.0, -13.0), (7.5, 9.5, 9.0), 0.35)                     # the storm came in by the west
    F.bite((X0 - 1.0, 4.0, Z1), (4.5, 5.0, 4.0), 0.3)
    F.bite((-6.0, 10.5, Z0), (5.0, 3.4, 5.0), 0.35)

    def tiles(u, v):
        if v < DOCK:
            return (ASHLAR, 0)
        if v < 2.1:
            return (TILES, 2)
        if v < 2.35:
            return (TILES, 14)
        if v < 5.55:
            return (TILES, 6)
        return (TILES, 2) if v < 5.85 else (BRICK, 0)
    with m.on("wall"):
        for key, (f, w) in sides(X0, Z0, X1, Z1).items():
            if key in "sn":
                poly = rect(0, -1.2, w, WALL)
                hs = [round_arch(W * (k + 0.5), DOCK, 2.9, 4.2, 15) for k in range(BAYS)]
            else:
                mid = w / 2
                poly = Polygon([(0, -1.2), (w, -1.2), (w, WALL), (w - 4.6, WALL + 1.2), (w - 4.6, 8.7), (mid, 11.8), (4.6, 8.7), (4.6, WALL + 1.2), (0, WALL)])
                hs = [round_arch(mid, DOCK, 5.4, 7.4, 19), round_arch(2.7, DOCK, 2.6, 3.9, 13), round_arch(w - 2.7, DOCK, 2.6, 3.9, 13)]
            for h in hs:
                poly = poly.difference(h)
            m.plate(poly, f.O, f.U, UP, 0.62, TILES, front_cell=tiles, back_cell=tiles, field=F, us=np.arange(W, w, W) if key in "sn" else [w / 2], vs=[DOCK, 2.1, 2.35, 5.55, 5.85], brk=BRICK, rim=ASHLAR, bevel=0.03, chips=0.5)
            for h in hs:
                u0, v0, u1, v1 = h.bounds
                with m.steel():
                    voussoirs(b, f, (u0 + u1) / 2, v0, u1 - u0, v1 - v0, d=0.42, proud=0.08, n=15 if u1 - u0 > 4 else 11)
                if u1 - u0 > 4:                                      # iron fanlight of the great arch
                    r, yc, uc = (u1 - u0) / 2, v1 - (u1 - u0) / 2, (u0 + u1) / 2
                    if b.ok(f.at(uc, v1 - 0.3, 0.3), 0.2):
                        with m.steel():
                            m.bar(f.at(u0, yc, 0.3), f.at(u1, yc, 0.3), 0.12, 0.2, IRON, TEAL)
                            for k in range(1, 9):
                                t = np.pi * k / 9
                                m.bar(f.at(uc + np.cos(t) * 0.7, yc + np.sin(t) * 0.7, 0.3), f.at(uc + np.cos(t) * r, yc + np.sin(t) * r, 0.3), 0.05, 0.08, IRON, TEAL, up=f.N, caps=False)
                            for q in (0.7, r * 0.66):
                                m.rod([f.at(uc + np.cos(t) * q, yc + np.sin(t) * q, 0.3) for t in np.linspace(0, np.pi, 17)], 0.035, IRON, TEAL, 5)
                        for k in range(9):
                            if rng.random() < 0.5:
                                t0, t1 = np.pi * (k + 0.06) / 9, np.pi * (k + 0.94) / 9
                                m.pane(f, Polygon([(uc + np.cos(t) * q, yc + np.sin(t) * q) for t, q in ((t0, 0.75), (t0, r * 0.98), ((t0 + t1) / 2, r * 0.985), (t1, r * 0.98), (t1, 0.75))]), 0.3)
            if key in "sn":
                b.moulding(f, WALL, [(0.02, -0.35), (0.2, -0.28), (0.24, -0.1), (0.34, -0.04), (0.34, 0.1), (-0.66, 0.14)], ASHLAR)
        # Floors: two docks and the flooded nave between them.
        for a, c in ((Z0 + 0.4, ZA + 0.5), (ZB - 0.5, Z1 - 0.4)):
            m.plate(rect(X0 + 0.4, -c, X1 - 0.4, -a), vec(0, DOCK, 0), X, -Z, 0.3, TILES, front_cell=lambda u, v: (TILES, 13) if rng.random() < 0.8 else (FLOOR, 0), us=np.arange(X0 + 2, X1, 2.0), vs=[(-a - c) / 2])
        for z, U in ((ZA + 0.5, X), (ZB - 0.5, -X)):
            f = Flat(vec(X0 + 0.4 if U is X else X1 - 0.4, 0, z), U)
            m.plate(rect(0, -0.6, X1 - X0 - 0.8, DOCK - 0.02), f.O, f.U, UP, 0.3, TILES, tint=2)
        m.plate(rect(X0 + 0.4, -ZB, X1 - 0.4, -ZA), vec(0, NAVE, 0), X, -Z, 0.3, TILES, front_cell=lambda u, v: (TILES, 6 if rng.random() < 0.85 else 2), us=np.arange(X0 + 2, X1, 2.0), vs=np.arange(-ZB + 2, -ZA, 2.0))
        for x in (X1 + 0.55, X0 - 0.55):                          # steps of the great doors
            for k in range(3):
                m.box(vec(x + np.sign(x) * (k * 0.42 + 0.0), DOCK - 0.16 - k * 0.32, (Z0 + Z1) / 2), (0.5, 0.32, 6.4), ASHLAR, 0, solid=True, wear=0.7)
        for k in (1, 4, 7):                                       # and of the southern arches
            for j in range(3):
                m.box(vec(X0 + W * (k + 0.5), DOCK - 0.16 - j * 0.32, Z1 + 0.25 + j * 0.42), (3.0, 0.32, 0.5), ASHLAR, 0, solid=True, wear=0.7)
        for s in (-1, 1):                                         # inner steps down to the nave
            for j in range(2):
                m.box(vec(X1 - 3.0, DOCK - 0.12 - j * 0.24, (ZA + 0.5 if s < 0 else ZB - 0.5) - s * (0.15 + j * 0.32)), (2.4, 0.24, 0.34), ASHLAR, 0, solid=True, wear=0.7)
        # Marble slabs of the sellers on tiled feet.
        for z, xs in ((-22.0, np.arange(X0 + 4.5, X1 - 3, 4.0)), (-7.5, np.arange(X0 + 6.5, X1 - 3, 4.0)), ((ZA + ZB) / 2, (-15.0, -9.6, -4.2, 1.2))):
            y = DOCK if abs(z - (ZA + ZB) / 2) > 1 else NAVE
            for x in xs:
                if rng.random() < 0.14:
                    continue
                for sx in (-0.85, 0.85):
                    m.box(vec(x + sx, y + 0.36, z), (0.24, 0.72, 0.8), TILES, 2, wear=0.4)
                with m.steel():
                    m.box(vec(x, y + 0.78, z), (2.4, 0.09, 1.1), PALE, 0, x=rot(UP, rng.uniform(-0.03, 0.03)) @ X, solid=True, wear=0.5)
                    m.bar(vec(x - 1.2, y + 0.86, z - 0.52), vec(x + 1.2, y + 0.86, z - 0.52), 0.05, 0.12, PALE, 0, wear=0.6)
    top_a, top_e, ridge = 7.5, 8.75, 11.7
    with m.steel():
        xs = X0 + W * np.arange(1, BAYS)
        for x in xs:
            for z, s in ((ZA, 1), (ZB, -1)):
                p = vec(x, DOCK, z)
                if not b.ok(vec(x, 5.0, z), 0.4):
                    m.lathe(p, [(0.26, 0), (0.26, 0.3), (0.15, 0.4), (0.13, rng.uniform(1.0, 2.6))], CAST, TEAL, 12)
                    continue
                m.lathe(p, [(0.27, 0), (0.27, 0.25), (0.2, 0.34), (0.15, 0.46), (0.15, 1.5), (0.17, 1.52), (0.17, 1.6), (0.14, 1.62), (0.115, 4.6), (0.2, 4.72), (0.17, 4.8), (0.26, 5.1), (0.26, 5.2)], CAST, TEAL, 16)
                m.bar(vec(x, 6.1, z), vec(x, top_e, z), 0.18, 0.22, IRON, TEAL, up=X)
                m.collide_box(vec(x, 4.6, z), X, UP, Z, vec(0.14, 3.7, 0.14))
                for d in (X, -X, Z, -Z):
                    m.rod(bezier(p + UP * 5.0 + d * 0.12, p + UP * 6.2 + d * 0.2, p + UP * 6.5 + d * 1.35, 8), 0.04, CAST, TEAL, 6)
                    m.lathe(p + UP * 5.95 + d * 0.62, [(0.13, -0.02), (0.17, -0.02), (0.17, 0.02), (0.13, 0.02)], CAST, TEAL, 12, axis=np.cross(UP, d))
            # Trusses of the nave, half rafters of the aisles.
            zc = (ZA + ZB) / 2
            if b.ok(vec(x, 9.5, zc), 0.4):
                for z, s in ((ZA, 1), (ZB, -1)):
                    m.bar(vec(x, top_e, z), vec(x, ridge, zc), 0.12, 0.2, IRON, TEAL)
                    m.rod([vec(x, top_e, z), vec(x, top_e + 0.5, zc)], 0.025, IRON, 0, 5)
                    m.bar(vec(x, top_e + 0.5, zc + (z - zc) * 0.02), vec(x, top_e + 1.55, zc + (z - zc) * 0.46), 0.06, 0.06, IRON, TEAL)
                m.rod([vec(x, top_e + 0.5, zc), vec(x, ridge, zc)], 0.03, IRON, 0, 5)
            for z, zo in ((ZA, Z0), (ZB, Z1)):
                if b.ok(vec(x, 6.8, (z + zo) / 2), 0.4):
                    m.bar(vec(x, top_a - 0.1, z), vec(x, WALL + 0.05, zo), 0.1, 0.18, IRON, TEAL)
        for z in (ZA, ZB):
            for y in (6.5, top_a - 0.05, top_e):
                for k in range(BAYS):
                    a, c = vec(X0 + W * k, y, z), vec(X0 + W * (k + 1), y, z)
                    if b.ok((a + c) / 2, 0.3):
                        m.bar(a, c, 0.12, 0.2, IRON, TEAL)
            for x in np.arange(X0 + 0.4, X1, 0.8):                     # louvres of the clerestory
                if b.ok(vec(x, 8.2, z), 0.0) and rng.random() < 0.8:
                    for j in range(4):
                        m.bar(vec(x, top_a + 0.2 + j * 0.27, z), vec(x + 0.74, top_a + 0.2 + j * 0.27, z), 0.02, 0.22, PAINT, SAGE, up=unit(vec(0, 1, 0.7 if z == ZB else -0.7)))
        # Roofs: sheets that the wind has taken here and there; a band of glass along the ridge.
        zc = (ZA + ZB) / 2
        for (ya, za), (yb, zb), glassy in (((WALL + 0.16, Z0 - 0.2), (top_a, ZA), 0), ((WALL + 0.16, Z1 + 0.2), (top_a, ZB), 0), ((top_e + 0.12, ZA - 0.45), (ridge + 0.12, zc), 1), ((top_e + 0.12, ZB + 0.45), (ridge + 0.12, zc), 1)):
            V = vec(0, yb - ya, zb - za)
            L = np.linalg.norm(V)
            V = V / L
            N = np.cross(V, X)
            N = N if N[1] > 0 else -N
            rows = 3 if glassy else 2
            for k in range(int((X1 - X0) / 1.0)):
                for j in range(rows):
                    x = X0 + k * 1.0
                    a = vec(x, ya, za) + V * L * j / rows
                    p = a + V * L / rows / 2 + X * 0.5
                    if not b.ok(p, -0.25) or rng.random() < 0.05:
                        continue
                    if glassy and j == 2:
                        if rng.random() < 0.62:
                            e = a + V * (L / rows)
                            m.add([a, a + X * 0.97, e + X * 0.97, e], N, [[0, 0], [1, 0], [1, 1], [0, 1]], 0, [[0, 1, 2], [0, 2, 3]] if np.cross(X, V) @ N > 0 else [[0, 2, 1], [0, 3, 2]], 0, 0, tan=X, surf="glass")
                            m.collide_box((a + e) / 2 + X * 0.5, X, N, V, vec(0.5, 0.03, L / rows / 2))
                    else:
                        m.sheet(a, a + X * 1.02, V, L / rows + 0.08, N, 0.03, CORRUG if rng.random() < 0.3 else ZINC, SAGE if rng.random() < 0.3 else 0, 0.25, solid=True)
        # Hanging scales over the slabs, hooks, a big one by the door.
        for x, z in ((-19.5, -7.5), (-11.5, -22.0), (0.6, -7.5)):
            y = DOCK + 2.5
            m.rod([vec(x, 6.2, z), vec(x, y + 0.25, z)], 0.012, IRON, 0, 5)
            m.lathe(vec(x, y, z - 0.06), [(0.001, 0), (0.24, 0), (0.24, 0.1), (0.2, 0.12), (0.001, 0.12)], BRASS, 0, 24, axis=Z)
            m.lathe(vec(x, y, z + 0.06), [(0.2, 0), (0.2, 0.006), (0.001, 0.008)], PAINT, WHITE, 24, axis=Z)
            m.bar(vec(x, y, z + 0.075), vec(x + 0.1, y + 0.13, z + 0.075), 0.02, 0.006, IRON, 0, up=Z)
            for k in range(3):
                e = vec(np.cos(k * 2.09), 0, np.sin(k * 2.09))
                m.rod([vec(x, y - 0.26, z), vec(x, y - 0.95, z) + e * 0.27], 0.006, IRON, 0, 3)
            m.lathe(vec(x, y - 1.05, z), [(0.001, 0), (0.18, 0.02), (0.3, 0.1), (0.3, 0.12), (0.17, 0.05), (0.001, 0.03)], BRASS, 0, 22)
        # Nets hung to dry thirty years ago, with their floats.
        with m.steel(110):
            for x, z0_, z1_, y in ((-13.9, -18.8, -10.8, 6.0), (2.1, -18.8, -12.0, 5.8)):
                U, V = np.meshgrid(np.linspace(0, 1, 23), np.linspace(0, 1, 9), indexing="ij")
                P = np.stack([x + 0.3 * np.sin(U * 9) * V, y - 0.7 * np.sin(np.pi * U) - V * (1.9 + 0.5 * np.sin(U * 13)), z0_ + (z1_ - z0_) * (U + 0.02 * np.sin(V * 9))], -1)
                for i in range(23):
                    m.rod(P[i], 0.006, CORRODED, SAND, 3)
                for j in range(9):
                    m.rod(P[:, j], 0.006 if j else 0.016, CORRODED, SAND, 3)
                for i in range(1, 23, 3):
                    m.lathe(P[i, 8] - UP * 0.07, [(0.001, 0), (0.06, 0.03), (0.08, 0.08), (0.06, 0.13), (0.001, 0.16)], PAINT, ORANGE if i % 2 else SAND, 8)
    # The auctioneer's turret at the north-eastern corner.
    tx0, tz0, tx1, tz1, H = X1 - 0.2, Z0 - 0.4, X1 + 4.4, Z0 + 4.2, 14.6
    with m.on("wall"):
        def skin_t(u, v):
            return (TILES, 14) if 9.2 < v < 9.6 or 13.6 < v else (TILES, 6) if 9.6 <= v else (BRICK, 0) if v > 1.4 else (ASHLAR, 0)
        for key, (f, w) in sides(tx0, tz0, tx1, tz1).items():
            hs = [round_arch(w / 2, 10.6, 2.0, 2.7, 13), round_arch(w / 2, 6.0, 0.8, 1.6)]
            if key == "s":
                hs.append(round_arch(w / 2, 0.1, 1.2, 2.3))
            poly = rect(0, -1.2, w, H)
            for h in hs:
                poly = poly.difference(h)
            m.plate(poly, f.O, f.U, UP, 0.4, BRICK, front_cell=skin_t, vs=[1.4, 9.2, 9.6, 13.6], brk=BRICK, rim=ASHLAR)
            with m.steel():
                voussoirs(b, f, w / 2, 10.6, 2.0, 2.7, d=0.3, proud=0.08, n=9)
        for y, solid_ in ((0.12, True), (5.2, False), (10.0, False)):
            poly = rect(tx0 + 0.3, tz0 + 0.3, tx1 - 0.3, tz1 - 0.3)
            if y > 1:
                poly = poly.difference(rect(tx0 + 0.3, tz0 + 0.3, tx0 + 1.6, tz0 + 1.6) if y < 6 else rect(tx1 - 1.6, tz0 + 0.3, tx1 - 0.3, tz0 + 1.6))
            m.plate(shapely.transform(poly, lambda q: q * [1, -1]), vec(0, y, 0), X, -Z, 0.24, FLOOR, back=CONCRETE)
    with m.steel():
        # Rungs against the far wall: the hatch is on the side of the climber, the floor behind the rungs.
        m.ladder(vec(tx0 + 0.95, 0.12, tz0 + 1.62), vec(tx0 + 0.95, 5.25, tz0 + 1.62), -Z, 0.5, OCHRE, cage=False)
        m.ladder(vec(tx1 - 0.95, 5.2, tz0 + 1.62), vec(tx1 - 0.95, 10.05, tz0 + 1.62), -Z, 0.5, OCHRE, cage=False)
        m.hip(tx0 - 0.5, tz0 - 0.5, tx1 + 0.5, tz1 + 0.5, H, 2.6, SLATES, 0, back=(PAINT, CREAM), fascia=(PAINT, TEAL))
        o = vec((tx0 + tx1) / 2, 0, (tz0 + tz1) / 2)
        m.lathe(o + UP * (H + 2.5), [(0.12, 0), (0.05, 0.3), (0.03, 1.6)], IRON, 0, 8)
        y = H + 3.7
        fish = [(-0.8, 0.0), (-0.5, 0.16), (0.0, 0.26), (0.4, 0.12), (0.62, 0.02), (0.9, 0.24), (0.84, 0.0), (0.9, -0.22), (0.62, -0.02), (0.4, -0.1), (0.0, -0.2), (-0.5, -0.12)]
        m.cut(Polygon(fish), o + UP * y, unit(vec(1, 0, 0.5)), UP, 0.02, BRASS, 0, solid=False)
        m.lathe(o + UP * 12.4, [(0.42, 0), (0.38, 0.05), (0.28, 0.4), (0.22, 0.6), (0.001, 0.7)], BRASS, 0, 20)
        m.bar(vec(tx0 + 0.3, 13.2, o[2]), vec(tx1 - 0.3, 13.2, o[2]), 0.14, 0.18, IRON, 0)
        m.anchor(o + UP * (H + 3.0))
        for z, r in ((-3.2, 0.7), (-2.2, 0.5)):
            buoy(m, vec(-24.0 - z, -0.1, 1.0 + z), r, ORANGE if r > 0.6 else OCHRE, 1.2)
        coil(m, vec(6.0, DOCK + 0.02, -8.9))
        skiff(m, vec(4.6, 0.02, 1.4), rot(UP, 0.3) @ X, unit(vec(0.1, 1, 0.35)), 4.4, 1.7, 0.62, TEAL)
        skiff(m, vec(-12.6, NAVE + 0.16, -15.2), rot(UP, 0.12) @ X, unit(vec(0.02, 1, 0.05)), 3.9, 1.5, 0.55, SKY, seed=4)
    # Ways up: ivy on the south wall to the aisle, on the clerestory end, and the turret inside.
    for k, look in ((8, "ivy"), (3, "ivy")):
        m.climb(vec(X0 + W * k, 3.3, Z1), Z, X, 0.55, 3.3, look)
    m.climb(vec(X1, 3.3, Z1 - 0.4), X, -Z, 0.4, 0.4, "green")
    m.leaves(vec(X0 + W * 6, 3.0, Z0), -Z, X, 0.6, 3.0)
    m.leaves(vec(tx1, 5.0, (tz0 + tz1) / 2), X, -Z, 1.6, 5.0)
    m.curtain(vec(X0 + W * 5.5, WALL + 0.1, Z1 + 0.36), Z, 5.0, 2.8)
    m.curtain(vec(X0 + W * 1.8, WALL + 0.1, Z1 + 0.36), Z, 4.0, 3.4)
    m.curtain(vec(-6.0, top_a, ZB - 0.2), -Z, 5.0, 3.0)
    for x, z, y, hx, hz in ((-3.0, Z1 - 2.4, 7.0, 4.0, 1.2), (-22.0, -15.0, NAVE + 0.02, 3.4, 2.6), (-14.0, Z0 + 2.4, 7.0, 3.0, 1.2), (6.0, -15.0, NAVE + 0.02, 1.6, 1.4)):
        m.garden(vec(x, y, z), hx, hz, 0.9)
    m.tree(vec(-23.4, NAVE, -13.4), 0.85)
    for kind, p in (("copper", (-19.0, DOCK + 0.85, -22.0)), ("crystal", (1.2, NAVE + 0.02, -12.4)), ("mushroom", (9.4, DOCK + 0.02, -21.6)), ("honey", (-3.0, 7.05, -7.6)), ("herb", (-20.0, 0.0, 4.0)), ("herb", (16.0, 0.0, -14.0))):
        m.pick(kind, *p)
    m.spot("nave", vec((X0 + X1) / 2, NAVE + 0.34, zc))
    m.spot("vista", o + UP * 10.02 + vec(0, 0, 0.9))
    m.spot("desk", vec(9.6, DOCK + 0.01, -7.6))
    m.foot(X0 - 1.2, Z0 - 1, X1 - X0 + 2.4, Z1 - Z0 + 2.2)
    m.foot(tx0, tz0 - 0.4, 5.0, 5.4)
    m.finish(out, "criee", rays=32, ground=True)


# ================================================================ the beach of the old bones

def skeleton(m, g):
    """A beast older than the city, lying along the beach: its ribs make a nave, its skull faces the sea."""
    t = np.linspace(0, 1, 60)
    path = np.array([(1 - q) ** 3 * vec(-44, 0, 2) + 3 * q * (1 - q) ** 2 * vec(-40, 0, -40) + 3 * q * q * (1 - q) * vec(4, 0, -52) + q ** 3 * vec(28, 0, -27) for q in t])
    h = np.interp(t, [0, 0.12, 0.3, 0.42, 0.62, 0.78, 0.9, 1.0], [0.1, 0.7, 3.4, 6.2, 9.2, 8.4, 6.0, 4.4])
    path[:, 1] = [g(p[0], p[2]) for p in path] + h
    run_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
    at = lambda s: np.array([np.interp(s, run_, path[:, k]) for k in range(3)])
    L = run_[-1]
    s = 0.6
    k = 0
    while s < L - 0.4:
        u = s / L
        r = np.interp(u, [0, 0.15, 0.4, 0.65, 0.9, 1], [0.2, 0.42, 0.84, 1.02, 0.86, 0.72])
        p, d = at(s), unit(at(min(s + 0.2, L)) - at(max(s - 0.2, 0)))
        side = unit(np.cross(UP, d))
        top = np.cross(d, side)
        n = r * 1.5
        m.lathe(p - d * n / 2, [(0.001, 0), (r * 0.8, 0.0), (r, n * 0.06), (r * 0.94, n * 0.16), (r * 0.76, n * 0.36), (r * 0.76, n * 0.64), (r * 0.94, n * 0.84), (r, n * 0.94), (r * 0.8, n), (0.001, n)], BONE, 0, 14, axis=d)
        if u > 0.1:
            # Spines: worn to stumps on the way up, tall over the shoulders.
            tall_ = np.interp(u, [0, 0.45, 0.60, 0.72, 0.84, 1], [0.5, 0.8, 2.3, 3.0, 1.8, 0.7]) * m.rng.uniform(0.7, 1.1)
            e = top * r * tall_ - d * r * tall_ * 0.45 + side * r * m.rng.uniform(-0.15, 0.15)
            m.limb([p + top * r * 0.6, p + top * r + e * 0.35, p + top * r + e * 0.75, p + top * r + e], [r * 0.46, r * 0.34, r * 0.27, r * 0.16], BONE, 0, 8, 0.38, rough=0.05)
            for sg in (-1, 1):
                if m.rng.random() < 0.85:
                    m.limb([p + side * sg * r * 0.7, p + side * sg * r * 1.5 + top * r * 0.35, p + side * sg * r * m.rng.uniform(1.7, 2.2) + top * r * 0.2], [r * 0.34, r * 0.27, r * 0.13], BONE, 0, 7, 0.55, rough=0.04)
        if k % 2 == 0 or u > 0.86:                               # the last ones lead to the skull without a gap
            m.collide_box(p, side, top, d, vec(r * 0.85, r * 0.85, r * 1.55))
        if 0.33 < u < 0.88 and k % 2 == 0:                       # ribs, some broken, one or two fallen
            size = np.interp(u, [0.33, 0.46, 0.65, 0.88], [4.4, 7.6, 9.4, 6.0])
            m.ribs = getattr(m, "ribs", 0) + 1
            for sg in (-1, 1):
                gone = m.rng.random()
                a = np.linspace(0, 1, 13)
                ground = g(*(p + side * sg * size * 0.7)[[0, 2]]) - 0.6
                q = np.array([(1 - w) ** 3 * p + 3 * w * (1 - w) ** 2 * (p + side * sg * size * 0.75 + top * 0.8) + 3 * w * w * (1 - w) * (p + side * sg * size * 1.05 - d * 0.5 - UP * (p[1] - ground) * 0.55)
                              + w ** 3 * (vec(p[0], ground, p[2]) + side * sg * size * 0.62 - d * 0.9) for w in a])
                stop = 13 if gone < 0.72 else (7 if gone < 0.9 else 4)
                q = q + d * m.rng.uniform(-0.5, 0.5) * a[:, None] ** 2 + side * sg * m.rng.uniform(-0.4, 0.5) * a[:, None] ** 2
                m.limb(q[:stop], np.interp(a, [0, 0.1, 0.35, 0.65, 1], [r * 0.56, r * 0.42, r * 0.47, r * 0.40, r * 0.2])[:stop], BONE, 0, 11, 0.55, solid=True, rough=0.05)
                if stop > 8 and m.rng.random() < 0.55:                # vines in the shelter of the nave
                    i0, i1 = 3, 7
                    m.fringe(q[i0], q[i1], side * sg, 3.8, 0.8, 0.35)
                if stop < 13:                                          # the piece that fell
                    f = q[7] * 0 + vec(q[9][0], 0, q[9][2]) + side * sg * m.rng.uniform(0.6, 2.0)
                    t_ = unit(d * m.rng.uniform(0.6, 1) + side * m.rng.uniform(-0.7, 0.7))
                    pts = [f + t_ * w * size * 0.26 + UP * (1.5 * (1 - w * w)) * 0.3 for w in (-1, -0.5, 0, 0.5, 1)]
                    for z_ in pts:
                        z_[1] += g(z_[0], z_[2]) - 0.05
                    m.limb(pts, [r * 0.2, r * 0.38, r * 0.4, r * 0.36, r * 0.16], BONE, 0, 9, 0.55, solid=True, rough=0.06)
        s += n * 1.12
        k += 1
    # Skull: long wedge, two pairs of sockets, tusks that sweep back like oars.
    p, d = at(L), unit(at(L) - at(L - 2.0))
    d = unit(vec(d[0], -0.16, d[2]))
    side = unit(np.cross(UP, d))
    top = np.cross(d, side)
    GROW = 1.7
    q = lambda a, b, c: p + (d * a + side * b + top * c) * GROW
    NA, NB = 41, 45
    a = np.linspace(0, 1, NA)
    ang = np.linspace(0, TAU, NB)
    soft = lambda k: np.convolve(np.pad(k, 4, mode="reflect", reflect_type="odd"), np.hanning(11)[1:-1] / np.hanning(11).sum(), "valid")
    wide = soft(np.interp(a, [0, 0.10, 0.27, 0.40, 0.55, 0.78, 0.93, 1], [0.75, 1.50, 1.80, 1.42, 1.05, 0.78, 0.62, 0.34]))
    tall = soft(np.interp(a, [0, 0.12, 0.28, 0.42, 0.55, 0.80, 0.93, 1], [0.70, 1.28, 1.38, 1.02, 0.80, 0.60, 0.50, 0.24]))
    P = np.zeros((NA, NB, 3))
    for i in range(NA):
        c, s_ = np.cos(ang), np.sin(ang)
        x = np.sign(c) * np.abs(c) ** 0.8 * wide[i]
        y = np.where(s_ > 0, np.abs(s_) ** 0.75 * tall[i], -np.abs(s_) ** 0.6 * tall[i] * 0.45)
        ridge = 0.16 * np.exp(-(x / 0.28) ** 2) * (s_ > 0) * np.sin(np.pi * min(1, a[i] * 1.3))
        for u0, w0, dp in ((0.3, 0.78, 0.55), (0.45, 0.6, 0.36)):         # sockets
            dist = ((a[i] - u0) * 6.4 / 0.62) ** 2 + ((np.abs(x) - w0 * wide[i]) / 0.42) ** 2
            y = y - dp * np.exp(-dist * 1.2) * np.clip(s_ * 4.0, 0, 1)
            y = y + dp * 0.34 * np.exp(-(np.sqrt(dist) - 1.35) ** 2 * 7.0) * np.clip(s_ * 4.0, 0, 1)          # brows
        cheek = 0.20 * np.exp(-((a[i] - 0.36) / 0.10) ** 2) * np.exp(-((s_ - 0.10) / 0.22) ** 2)                # cheekbones
        x = x * (1 + cheek)
        for u0 in (0.86,):                                                                                     # nostrils
            dist = ((a[i] - u0) * 6.4 / 0.34) ** 2 + ((np.abs(x) - 0.26) / 0.13) ** 2
            y = y - 0.17 * np.exp(-dist) * np.clip(s_ * 4.0, 0, 1)
        P[i] = np.array([q(a[i] * 6.4, u, v) for u, v in zip(x, y + ridge)])
    n = noise((P.reshape(-1, 3) - p) * 0.9, 31).reshape(NA, NB) * 0.10 + noise((P.reshape(-1, 3) - p) * 2.6, 32).reshape(NA, NB) * 0.045
    n[:, -1] = n[:, 0]
    heart = np.array([q(u * 6.4, 0, 0) for u in a])
    P += unit(P - heart[:, None]) * n[..., None] * np.clip(np.sin(np.pi * np.clip(a * 1.1, 0, 1)), 0.2, 1)[:, None, None]
    P[:, -1] = P[:, 0]
    k = NA // 2
    out = np.cross(P[k + 1, 3] - P[k, 3], P[k, 4] - P[k, 3]) @ (P[k, 3] - q(3.2, 0, 0)) < 0
    # The grain runs along the muzzle, the same width everywhere: arcs measured once, at the cheeks.
    around = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[k], axis=0), axis=1))])
    uv = np.stack([np.broadcast_to(around, (NA, NB)), np.broadcast_to((a * 6.4 * GROW)[:, None], (NA, NB))], -1)
    m.skin(P, BONE, 0, uv=uv, flip=bool(out), solid=True, every=(4, 4), wear=0.3, close=True, split=False)
    for sg in (-1, 1):
        for u, w, r in ((1.95, 1.32, 0.3 * GROW), (2.9, 0.86, 0.2 * GROW)):
            m.lathe(q(u, sg * w, 0.26), [(0.001, 0), (r * 0.9, 0.02), (r, 0.10)], ROCK, BLACK, 12, axis=unit(top + side * sg * 0.5))
        base = q(0.9, sg * 1.3, 0.35)
        m.limb([base, base + side * sg * 1.2 + top * 0.7 - d * 0.4, base + side * sg * 2.2 + top * 2.0 - d * 1.8, base + side * sg * 2.4 + top * 3.6 - d * 3.8, base + side * sg * 1.8 + top * 4.6 - d * 6.0],
               [0.42 * GROW, 0.38 * GROW, 0.32 * GROW, 0.2 * GROW, 0.05], BONE, 0, 14, 0.7, solid=True, rough=0.05)
        jaw = np.array([q(0.35, sg * 1.18, 0.05), q(0.75, sg * 1.34, -0.75), q(1.7, sg * 1.36, -1.32), q(3.4, sg * 0.92, -1.50), q(5.0, sg * 0.46, -1.36), q(6.1, sg * 0.12, -1.06)])
        z_ = np.linspace(0, 5, 19)
        bend = np.stack([soft(np.interp(z_, np.arange(6), jaw[:, c])) for c in range(3)], 1)
        m.limb(bend, np.interp(z_, np.arange(6), np.array([0.22, 0.36, 0.40, 0.27, 0.20, 0.13]) * GROW), BONE, 0, 14, 0.5, solid=True, rough=0.06)
        for k in range(12):                                                    # worn, some lost, longer in front
            u = 2.35 + k * 0.33
            if k in ((3, 8) if sg > 0 else (5,)):
                continue
            w = np.interp(u / 6.4, a, wide) * 0.84
            l = (0.30 + 0.26 * (k % 4 == 1) + 0.022 * k) * m.rng.uniform(0.75, 1.1)
            y_ = -0.16 - 0.10 * np.interp(u / 6.4, a, tall)
            m.limb([q(u, sg * w, y_), q(u + 0.02, sg * w * 1.05, y_ - l * 0.35), q(u - 0.02, sg * w * 1.04, y_ - l * 0.75), q(u - 0.09, sg * w * 0.97, y_ - l)], [0.10 * GROW, 0.088 * GROW, 0.055 * GROW, 0.006], BONE, WHITE, 9, 0.72)
        m.fringe(q(1.0, sg * 1.5, 0.2), q(3.6, sg * 1.0, 0.0), side * sg, 3.0, 0.7, 0.3)
    print("  côtes :", m.ribs, "paires ; crâne", np.round(q(6.4, 0, 0) - p, 1))
    m.garden(q(1.7, 0, 1.35), 1.2, 1.2, 0.8)
    for u in np.linspace(0.36, 0.95, 14):
        c = at(L * u)
        m.garden(c + UP * 0.9, 0.7, 0.7, 0.7)
        d_ = unit(at(L * u + 1) - at(L * u - 1))
        s_ = unit(np.cross(UP, d_))
        for sg in (-1, 1):
            m.fringe(c - d_ * 1.6 + s_ * sg * 0.9, c + d_ * 1.6 + s_ * sg * 0.9, s_ * sg, 4.2, 0.7, 0.3)
    m.spot("skull", q(1.6, 0, 1.45))
    m.spot("ribs", vec(at(L * 0.62)[0], g(at(L * 0.62)[0], at(L * 0.62)[2]), at(L * 0.62)[2]))
    m.spot("spine", at(L * 0.62) + UP * 1.1)
    m.anchor(at(L * 0.55) + UP * 3.0)
    m.anchor(at(L * 0.75) + UP * 3.2)
    # A tail climbs out of the sand: walk along it up to the back.
    return at


def greve(out):
    m = Works(161)
    rng = m.rng
    land = Land("greve")
    g = lambda x, z: float(land(x, z)) - land.y
    with m.steel():
        skeleton(m, g)
        # Wrecks: a whole fleet drawn up one last time, eaten by the sand.
        q = trawler(m, vec(29.0, g(29, 19) - 0.9, 19.0), np.radians(208), np.radians(24), NAVY, 5, L=17.0)
        m.spot("wreck", q(-3.6, 2.35, 0.0))
        trawler(m, vec(-29.0, g(-29, 21) - 0.7, 21.0), np.radians(62), np.radians(-31), TEAL, 9, broken=0.35, L=13.0)
        trawler(m, vec(-13.0, g(-13, 36) - 0.7, 36.0), np.radians(4), np.radians(28), OXIDE, 12, broken=0.5, L=11.0)
        for x, z, yaw, up_, l, tint, br in ((-36.0, 4.0, 1.9, (0.1, 1, 0.5), 5.0, SKY, 0.0), (12.0, 33.0, 0.5, (0.0, -1, 0.3), 4.6, WHITE, 0.0), (37.0, -2.0, 2.4, (0.2, 1, -0.5), 5.4, OCHRE, 0.3), (-20.0, 31.0, 1.2, (0.1, 1, 0.3), 4.2, BRICKRED, 0.45)):
            skiff(m, vec(x, g(x, z) + (0.62 if up_[1] < 0 else -0.14), z), rot(UP, yaw) @ X, unit(vec(*up_)), l, l * 0.37, l * 0.135, tint, broken=br, seed=int(l * 10))
        # Bare frames standing in the sand.
        o, yaw = vec(6.0, 0, 41.0), 0.25
        x, z = rot(UP, yaw) @ X, rot(UP, yaw) @ Z
        with m.on("wall"):
            for k in range(11):
                u = -6 + k * 1.2
                w = 2.3 * (1 - (abs(u) / 8.0) ** 2)
                y = g(*(o + x * u)[[0, 2]])
                for sg in (-1, 1):
                    if rng.random() < 0.85:
                        hh = rng.uniform(1.2, 3.0) * (1 - (abs(u) / 9) ** 2)
                        m.limb([o + x * u + UP * (y - 0.4), o + x * u + z * sg * w * 0.75 + UP * (y + 0.05), o + x * u + z * sg * w * 1.05 + UP * (y + hh * 0.6), o + x * u + z * sg * w * 1.1 + UP * (y + hh)], [0.11, 0.11, 0.09, 0.05], PLANKS, 12, 6, 0.7, solid=True)
            m.bar(o - x * 7 + UP * (g(o[0] - 7, o[2]) + 0.02), o + x * 7 + UP * (g(o[0] + 7, o[2]) + 0.02), 0.26, 0.3, PLANKS, 12, solid=True)
            # Mussel posts in rows towards the open sea.
            for i in range(4):
                for k in range(13):
                    x_, z_ = 46.0 + k * 2.6 + i * 0.8, 4.0 + i * 5.0 + 0.4 * np.sin(k * 1.7)
                    y = g(x_, z_)
                    if y < -6 or rng.random() < 0.16:
                        continue
                    top = max(WATER - land.y + rng.uniform(0.5, 1.5), y + 0.8)
                    p = vec(x_, y - 0.4, z_)
                    m.lathe(p, [(0.13, 0), (0.12, top - y), (0.1, top - y + 0.38), (0.001, top - y + 0.4)], PLANKS, 12, 8, axis=unit(vec(rng.normal() * 0.05, 1, rng.normal() * 0.05)))
        # Dark rocks at the edge of the water.
        for k, (x, z, h) in enumerate(((36.0, 30.0, 3.4), (40.0, 26.0, 2.2), (42.0, 12.0, 1.8), (-40.0, 33.0, 2.6), (44.0, -14.0, 3.0), (47.0, -10.0, 2.0), (20.0, 42.0, 2.4), (-44.0, -8.0, 2.8))):
            m.monolith(vec(x, g(x, z), z), h, h * 1.5, h * 1.1, k * 1.3, (0.15, 0.1), ROCK, 0, seed=80 + k, rough=0.3)
        for x, z, r, tint in ((24.0, 33.0, 0.8, ORANGE), (-33.0, 13.0, 0.6, OCHRE)):
            buoy(m, vec(x, g(x, z) - 0.15, z), r, tint, 1.25)
    for kind, (x, z) in (("copper", (31.0, 23.0)), ("crystal", (22.0, 38.0)), ("crystal", (-38.0, 24.0)), ("herb", (-41.0, -20.0)), ("herb", (20.0, -44.0)), ("honey", (-30.0, -36.0))):
        m.pick(kind, x, g(x, z), z)
    m.finish(out, "greve", rays=30, ground=True)


MODELS = {"phare": phare, "criee": criee, "greve": greve}

if __name__ == "__main__":
    run(MODELS)
