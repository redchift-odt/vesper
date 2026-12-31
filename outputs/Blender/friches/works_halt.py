"""La Halte (Les Friches): a country station nobody closed. Two wooden carriages wait at the platform, the line
has become a bed of flowers, and the crossing still rings when somebody passes. Our own small railway: metre
gauge, painted planks, oil lamps.  python works_halt.py <raw folder> [name ...]
Everything is drawn along x (the line), with the platform on the side of the station; sites/halte.gd turns it.
"""
from shapely.geometry import Polygon, box as rect

from camp_models import BOARDS, CANVAS, MADDER, OCHRE as SAFFRON, TIMBER
from works_letters import compose
from works_lib import *
from works_track import arch_hole, lettering, up_is_front

LAND = Land("halte")
YAW = np.radians(-127.0)                                 # +z, where the platform looks, points west-north-west
CO, SI = np.cos(YAW), np.sin(YAW)
FLOOR = 0.55                                             # platform and rooms
RAILZ, GAUGE = 4.0, 1.0
X0, X1, Z0, Z1 = -9.8, -0.6, -6.4, -0.2                  # the house
WALL = 4.05
RIDGE, RZ = 6.35, (Z0 + Z1) / 2


def ground(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    return LAND(CO * x + SI * z, -SI * x + CO * z) - LAND.y


def g3(x, z, up=0.0):
    return vec(x, float(ground(x, z)) + up, z)


# ================================================================ the line

def line(m):
    rng = m.rng
    L = 27.0
    sink = lambda x: 0.30 * float(smooth(19.0, 27.0, abs(x)))              # its ends go under the meadow
    with m.on("wood"):
        for x in np.arange(-L, L, 0.68):
            if rng.random() < 0.05 or 13.4 < x < 17.0:
                continue
            c = g3(x + rng.uniform(-0.05, 0.05), RAILZ, 0.03 - sink(x))
            d = unit(Z + X * rng.normal(0, 0.03))
            m.bar(c - d * 0.92, c + d * 0.92, 0.21, 0.13, TIMBER, wear=rng.uniform(0, 1))
        for k in range(8):                               # planks of the crossing
            z = RAILZ - 1.28 + 0.366 * k
            if abs(abs(z - RAILZ) - GAUGE / 2) > 0.09:
                m.bar(g3(13.5, z, 0.20), g3(16.9, z, 0.20), 0.33, 0.09, BOARDS, wear=rng.uniform(0, 1))
    with m.steel():
        for s in (-0.5, 0.5):
            xs = np.linspace(-L, L, 28)
            pts = np.array([g3(x, RAILZ + s * GAUGE, 0.205 - sink(x)) for x in xs])
            for a, b in zip(pts[:-1], pts[1:]):
                m.bar(a, b, 0.055, 0.03, CORRODED, 0, wear=0.9, caps=False)
                m.bar(a - UP * 0.06, b - UP * 0.06, 0.02, 0.10, CORRODED, 0, caps=False)
    # What the trains let grow: one colour after the other along the line, low between the rails.
    n = 3400
    x, z = rng.uniform(-L - 3, L + 3, n), rng.normal(0, 1.9, n)
    f = noise(np.stack([x * 0.15, 0 * x, z * 0.10], 1), 13)
    for i in range(n):
        if abs(z[i]) > 5.2 or 13.2 < x[i] < 17.2 or (-17.6 < x[i] < 9.6 and z[i] < -1.45):
            continue
        under = -13.2 < x[i] < 8.4 and abs(z[i]) < 1.35
        if under and rng.random() < 0.8:
            continue
        p = g3(x[i], RAILZ + z[i], -0.03)
        low = abs(z[i]) < 0.62
        k = int(np.clip((f[i] + 0.55) * 4.6, 0, 4))
        if rng.random() < 0.22:
            m.tuft(p, rng.uniform(0.4, 0.9))
        elif low:
            m.bloom(["daisy", "gazania", "clover", "thrift", "daisy"][k], p, rng.uniform(0.7, 1.0))
        else:
            m.bloom(["lupin", "foxglove", "bluebell", "lupin", "gazania"][k], p, rng.uniform(0.75, 1.2))


def platform(m):
    rng = m.rng
    x0, x1 = -17.4, 9.4
    with m.steel():
        z1 = 2.42
        P = np.array([[vec(x, FLOOR + 0.012 * np.sin(x * 1.3 + z * 2), z) for z in np.linspace(Z1 - 0.1, z1 - 0.32, 4)] for x in np.linspace(x0, x1, 15)])
        m.skin(P, FLAGS, 0, flip=up_is_front(P), wear=0.4)
        for x in np.arange(x0, x1 - 0.1, 1.34):          # coping
            m.bar(vec(x + 0.01, FLOOR - 0.07 + rng.uniform(-0.015, 0.01), z1 - 0.17), vec(x + 1.33, FLOOR - 0.07 + rng.uniform(-0.015, 0.01), z1 - 0.17), 0.36, 0.2, PALE, 0, wear=rng.uniform(0.3, 0.9))
        m.stone(rect(x0, -0.6, x1, FLOOR - 0.12), vec(0, 0, z1 - 0.04), X, UP, 0.3, DRYSTONE, back_face=False, solid=False)
        for x, s in ((x0, -1), (x1, 1)):
            a, b = sorted((-Z1 * s, -z1 * s))
            m.stone(rect(a, -0.6, b, FLOOR), vec(x, 0, 0), -Z * s, UP, 0.3, DRYSTONE, back_face=False, solid=False)
        m.stone(rect(-X0, -0.6, -x0, FLOOR), vec(0, 0, Z1 - 0.1), -X, UP, 0.3, DRYSTONE, back_face=False, solid=False)
        m.stone(rect(-x1, -0.6, -X1, FLOOR), vec(0, 0, Z1 - 0.1), -X, UP, 0.3, DRYSTONE, back_face=False, solid=False)
        m.collide_box(vec((x0 + x1) / 2, FLOOR - 0.5, (Z1 + z1) / 2), X, UP, Z, vec((x1 - x0) / 2, 0.5, (z1 - Z1) / 2 + 0.04))
        for s, x in ((1, x1), (-1, x0)):                 # ramps at both ends
            a, b = vec(x, FLOOR, 1.1), vec(x + s * 2.6, float(ground(x + s * 2.6, 1.1)) - 0.05, 1.1)
            m.slab(a, b, 2.3, 0.2, FLAGS, 0, wear=0.5)
        for x in (-14.6, 6.6):                           # oil lamps on their posts
            lamp_post(m, vec(x, FLOOR, 1.5))
            m.spot("lamp_a" if x < 0 else "lamp_b", vec(x, FLOOR + 2.82, 1.5))
    bench(m, vec(-12.6, FLOOR, 0.35))
    bench(m, vec(2.2, FLOOR, 0.35))
    # The porter's barrow and trunks that were never claimed.
    with m.on("wood"):
        c = vec(4.9, FLOOR, 0.6)
        for z in (-0.28, -0.09, 0.1, 0.28):
            m.bar(c + vec(-0.8, 0.42, z), c + vec(0.75, 0.42, z), 0.15, 0.04, BOARDS, wear=rng.uniform(0, 1))
        for z in (-0.33, 0.33):
            m.limb([c + vec(-1.35, 0.72, z), c + vec(-0.8, 0.44, z), c + vec(0.8, 0.40, z)], [0.032, 0.036, 0.034], TIMBER, 0, 6)
        for o, s, d in ((vec(-0.28, 0.66, 0), vec(0.8, 0.44, 0.5), 0.2), (vec(0.42, 0.60, 0.02), vec(0.44, 0.32, 0.42), 0.7), (vec(-0.25, 1.0, 0.02), vec(0.56, 0.22, 0.38), 0.45)):
            trunk(m, c + o, s, d)
    with m.steel():
        for z in (-0.4, 0.4):
            m.wheel(vec(5.35, FLOOR + 0.24, 0.6 + z), Z, 0.24, 0.05, 6, CAST, 0, rim=0.04, hub=0.05, spoke=0.025, sides=16)
        m.rod([vec(5.35, FLOOR + 0.24, 0.2), vec(5.35, FLOOR + 0.24, 1.0)], 0.018, IRON, 0, 5)
    m.collide_box(vec(4.85, FLOOR + 0.5, 0.6), X, UP, Z, vec(0.75, 0.55, 0.35))
    for _ in range(150):
        p = vec(rng.uniform(x0, x1), FLOOR - 0.01, rng.choice([rng.uniform(1.9, 2.4), rng.uniform(-0.1, 0.25), rng.uniform(0, 2.4)]))
        if X0 < p[0] < X1 and p[2] < 0.5 and rng.random() < 0.8:
            continue
        m.tuft(p, rng.uniform(0.25, 0.5)) if rng.random() < 0.7 else m.bloom(["daisy", "clover", "fern", "sorrel"][rng.integers(4)], p, rng.uniform(0.5, 0.8))


def trunk(m, c, s, wear):
    m.bar(c - X * s[0] / 2, c + X * s[0] / 2, s[2], s[1], CANVAS, 0, wear=wear)
    for e in (-0.32, 0.32):
        m.bar(c + X * e * s[0] - UP * (s[1] / 2 + 0.004), c + X * e * s[0] + UP * (s[1] / 2 + 0.004), s[2] + 0.012, 0.05, TIMBER, up=X, wear=0.3)


def bench(m, c, back=-1):
    with m.on("wood"):
        for k in range(3):
            m.bar(c + vec(-0.95, 0.44, 0.03 + 0.14 * k), c + vec(0.95, 0.44, 0.03 + 0.14 * k), 0.125, 0.035, BOARDS, wear=0.2 + 0.25 * k)
        for y in (0.66, 0.83):
            m.bar(c + vec(-0.95, y, -0.06 - (y - 0.66) * 0.3), c + vec(0.95, y, -0.06 - (y - 0.66) * 0.3), 0.03, 0.12, BOARDS, wear=y % 0.7)
    with m.steel():
        for x in (-0.78, 0.78):
            m.rod([c + vec(x, 0, 0.36), c + vec(x, 0.40, 0.33), c + vec(x, 0.42, -0.02), c + vec(x, 0.92, -0.13)], 0.018, PAINT, TEAL, 5)
            m.rod([c + vec(x, 0, -0.14), c + vec(x, 0.42, -0.02)], 0.018, PAINT, TEAL, 5)
    m.collide_box(c + vec(0, 0.23, 0.16), X, UP, Z, vec(0.95, 0.23, 0.22))


def lamp_post(m, c):
    m.lathe(c, [(0.13, 0), (0.13, 0.12), (0.07, 0.2), (0.055, 0.7), (0.07, 0.75), (0.04, 0.85), (0.034, 2.5), (0.06, 2.55), (0.02, 2.6)], PAINT, TEAL, 10)
    m.collide_box(c + UP * 1.3, X, UP, Z, vec(0.07, 1.3, 0.07))
    for q in (0, 1, 2, 3):
        d = X * np.cos(q * np.pi / 2 + 0.785) + Z * np.sin(q * np.pi / 2 + 0.785)
        m.rod([c + UP * 2.58 + d * 0.10, c + UP * 2.98 + d * 0.17], 0.010, PAINT, TEAL, 4)
        e = X * np.cos(q * np.pi / 2 + 2.356) + Z * np.sin(q * np.pi / 2 + 2.356)
        if q != 1:
            P = np.array([c + UP * 2.6 + d * 0.10, c + UP * 2.6 + e * 0.10, c + UP * 2.97 + e * 0.168, c + UP * 2.97 + d * 0.168])
            n = unit(np.cross(P[1] - P[0], P[3] - P[0]))
            s = 1 if n @ (d + e) > 0 else -1
            m.add(P, n * s, [[0, 0], [0.2, 0], [0.24, 0.4], [0, 0.4]], 0, [[0, 1, 2], [0, 2, 3]] if s > 0 else [[0, 2, 1], [0, 3, 2]], 0, 0, tan=unit(P[1] - P[0]), surf="glass")
    m.lathe(c + UP * 2.98, [(0.25, 0.0), (0.12, 0.13), (0.05, 0.17), (0.05, 0.22), (0.001, 0.25)], PAINT, TEAL, 8)


# ================================================================ the house

def house(m):
    rng = m.rng
    y0 = FLOOR
    south = [("door", -5.2, 0.0, 1.35, 2.65), ("w", -8.1, 0.95, 1.15, 1.65), ("w", -2.2, 0.95, 1.15, 1.65)]
    north = [("door", -5.2, 0.0, 1.15, 2.45), ("w", -8.1, 0.95, 1.05, 1.55), ("w", -2.2, 0.95, 1.05, 1.55)]
    T = 0.36
    with m.steel():
        for z, U, n_, holes in ((Z1, X, 1, south), (Z0, -X, -1, north)):
            poly = rect(X0, -0.7, X1, WALL) if n_ > 0 else rect(-X1, -0.7, -X0, WALL)
            cut_ = [arch_hole(x * n_, y0 + a - (0.3 if k == "door" else 0), w, h + (0.3 if k == "door" else 0)) for k, x, a, w, h in holes]
            m.stone(poly.difference(shapely.union_all(cut_)), vec(0, 0, z), U, UP, T, LIMEWASH, OCHRE, back=LIMEWASH, back_tint=CREAM, us=np.arange(-9, 10, 2.4), vs=(y0,), chips=0.2)
            for (k, x, a, w, h), hole in zip(holes, cut_):
                c = vec(x, y0 + a, z)
                N = Z * n_
                ring_ = hole.buffer(0.17, join_style=2).difference(hole).difference(rect(-20, -2, 20, y0 + a - (0 if k == "door" else 0.12)))
                m.stone(ring_, vec(0, 0, z) + N * 0.035, U, UP, 0.08, BLOCKS, BRICKRED, back_face=False, solid=False, chips=0.0, bevel=0.015)
                if k == "w":
                    m.bar(c - U * (w / 2 + 0.2) + N * 0.06 - UP * 0.05, c + U * (w / 2 + 0.2) + N * 0.06 - UP * 0.05, 0.3, 0.1, PALE, 0, wear=0.6)
                    f = N * -0.12
                    for e in (-0.5, 0.0, 0.5):
                        m.bar(c + U * e * (w - 0.05) + f, c + U * e * (w - 0.05) + f + UP * (h - (0.02 if e == 0 else w / 2 - 0.02)), 0.05, 0.05, PAINT, TEAL, caps=False)
                    for t in (0.02, 0.5):
                        m.bar(c - U * w / 2 + f + UP * h * t, c + U * w / 2 + f + UP * h * t, 0.05, 0.05, PAINT, TEAL, caps=False)
                    if rng.random() < 0.8:
                        m.pane(Flat(vec(0, 0, z) + f, U), hole.intersection(rect(x * n_ - w / 2, y0 + a + (h / 2 if rng.random() < 0.5 else 0), x * n_ + w / 2, 9)))
                    for s in (-1, 1):                    # shutters folded on the wall
                        if rng.random() < 0.15:
                            continue
                        o = c + U * s * (w / 2 + 0.19) + N * 0.03
                        u_ = unit(U * s + N * rng.uniform(0.02, 0.5))
                        q0 = o if s > 0 else o + u_ * w * 0.5
                        m.panel(q0, u_ * s, UP, w * 0.5, h - w * 0.36, PWOOD, TEAL, 0.04, wear=0.5, tops=True)
        for x, U, n_ in ((X1, -Z, 1), (X0, Z, -1)):      # gables
            a, b = sorted((Z0 * U[2], Z1 * U[2]))
            mid = (a + b) / 2
            poly = Polygon([(a + T, -0.7), (b - T, -0.7), (b - T, WALL + 0.18), (mid, RIDGE - 0.12), (a + T, WALL + 0.18)])
            eye = shapely.Point(mid, 5.0).buffer(0.42, 5)
            m.stone(poly.difference(eye), vec(x, 0, 0), U, UP, T, LIMEWASH, OCHRE, back=LIMEWASH, back_tint=CREAM, vs=(y0, WALL), chips=0.2)
            m.stone(eye.buffer(0.15).difference(eye), vec(x + n_ * 0.035, 0, 0), U, UP, 0.08, BLOCKS, BRICKRED, back_face=False, solid=False, chips=0.0, bevel=0.015)
        for x in (X0, X1):                               # quoins of brick
            for z in (Z0, Z1):
                sx, sz = np.sign(x - (X0 + X1) / 2), np.sign(z - RZ)
                for k in range(9):
                    y = y0 + 0.02 + 0.385 * k
                    if y + 0.3 > WALL:
                        break
                    l = 0.46 if k % 2 else 0.28
                    o = 0.74 - l
                    m.box(vec(x + sx * 0.03 - sx * l / 2, y + 0.18, z + sz * 0.012), (l, 0.35, 0.05), BLOCKS, BRICKRED)
                    m.box(vec(x + sx * 0.012, y + 0.18, z + sz * 0.03 - sz * o / 2), (0.05, 0.35, o), BLOCKS, BRICKRED)
        m.floor(rect(X0 + T, Z0 + T, X1 - T, Z1 - T), y0, 0.2, FLAGS, 0)
        m.floor(rect(-5.2 - 0.67, Z1 - T - 0.02, -5.2 + 0.67, Z1 + 0.02), y0, 0.2, PALE, 0)
        m.floor(rect(-5.2 - 0.57, Z0 - 0.02, -5.2 + 0.57, Z0 + T + 0.02), y0, 0.2, PALE, 0)
        for k in range(2):                               # steps of the back door
            m.box(vec(-5.2, y0 - 0.27 * (k + 1) - 0.05, Z0 - 0.22 - 0.36 * k), (1.7, 0.26, 0.42), PALE, 0, solid=True, wear=0.7)
        # Partition with the ticket window.
        px = -3.7
        wicket = arch_hole(1.55, y0 + 1.0, 0.75, 0.95)
        door = arch_hole(4.6, y0 - 0.1, 1.05, 2.35)
        m.stone(rect(-Z1 + T, y0 - 0.1, -Z0 - T, WALL).difference(wicket).difference(door), vec(px + 0.08, 0, 0), -Z, UP, 0.16, LIMEWASH, CREAM, back=LIMEWASH, back_tint=SAGE, chips=0.0)
    with m.on("wood"):
        m.bar(vec(px - 0.25, y0 + 0.97, -2.1), vec(px - 0.25, y0 + 0.97, -1.0), 0.5, 0.05, BOARDS, up=UP, wear=0.6)
        for x in np.linspace(X0 + 0.5, X1 - 0.5, 7):     # tie beams
            m.bar(vec(x, WALL - 0.08, Z0 + 0.1), vec(x, WALL - 0.08, Z1 - 0.1), 0.16, 0.2, TIMBER, wear=rng.uniform(0, 1), caps=False)
        for z in np.arange(Z0 + 0.5, Z1 - 0.4, 0.31):    # ceiling of the office, half of it over the waiting room
            m.bar(vec(px, WALL + 0.05, z), vec(X1 - T, WALL + 0.05, z), 0.3, 0.035, BOARDS, wear=rng.uniform(0, 1))
            if z < -4.2 or rng.random() < 0.3:
                m.bar(vec(X0 + T, WALL + 0.05, z), vec(px - rng.uniform(0, 1.2), WALL + 0.05, z), 0.3, 0.035, BOARDS, wear=rng.uniform(0, 1))
    m.collide_box(vec((px + X1) / 2, WALL + 0.04, RZ), X, UP, Z, vec((X1 - px) / 2, 0.04, 2.8))
    # Roof: slates on rafters, wide over the platform on brackets of wood; it has let the sky into the waiting room.
    run_ = (RIDGE - WALL) / (Z1 - RZ)
    top = lambda z: RIDGE - abs(z - RZ) * run_ + 0.10
    E0, E1 = Z0 - 0.55, Z1 + 1.55
    with m.steel():
        xs = np.linspace(X0 - 0.55, X1 + 0.55, 15)
        cx = (xs[1:] + xs[:-1]) / 2
        for a, b, k in ((E0, RZ, 6), (RZ, E1, 8)):
            zs = np.linspace(a, b, k)
            P = np.array([[vec(x, top(z) - 0.03 * np.sin((x - X0) / (X1 - X0) * np.pi) * (1 if abs(z - RZ) > 0.1 else 2), z) for x in xs] for z in zs])
            cz = (zs[1:] + zs[:-1]) / 2
            keep = np.array([[not (((x + 7.9) / 1.5) ** 2 + ((z + 2.0) / 1.25) ** 2 < 1 + 0.35 * np.sin(x * 5 + z * 7)) for x in cx] for z in cz])
            m.skin(P, SLATES, 0, flip=up_is_front(P), keep=keep, wear=0.4, solid=True, split=False)
            Q = P - UP * 0.09
            m.skin(Q, BONE, 0, flip=not up_is_front(Q), keep=keep, wear=0.4, split=False)
        for z in (E0, E1):
            m.bar(vec(xs[0], top(z) - 0.05, z), vec(xs[-1], top(z) - 0.05, z), 0.04, 0.16, PAINT, TEAL)
        m.bar(vec(xs[0], RIDGE + 0.12, RZ), vec(xs[-1], RIDGE + 0.12, RZ), 0.3, 0.08, ZINC, 0)
        for x in (xs[0], xs[-1]):
            for a, b in ((E0, RZ), (RZ, E1)):
                m.bar(vec(x, top(a) - 0.04, a), vec(x, top(b) - 0.04, b), 0.05, 0.2, PAINT, TEAL)
        # Lace board under the eave.
        n = 26
        for i in range(n):
            if rng.random() < 0.1:
                continue
            w = (xs[-1] - xs[0]) / n
            pts = [(0, 0), (w, 0), (w, -0.12), *[(w / 2 + w * 0.42 * np.cos(q), -0.14 - 0.15 * np.sin(q)) for q in np.linspace(0, np.pi, 6)], (0, -0.12)]
            m.cut(Polygon(pts).buffer(0), vec(xs[0] + w * i, top(E1) - 0.12, E1 + 0.01), X, UP, 0.02, PWOOD, CREAM, back=PWOOD, solid=False)
        # Chimney.
        m.box(vec(-3.0, 6.2, -4.3), (0.62, 2.6, 0.62), BLOCKS, BRICKRED, solid=True, wear=0.5)
        m.box(vec(-3.0, 7.55, -4.3), (0.78, 0.14, 0.78), PALE, 0, wear=0.6)
        for e in (-0.14, 0.14):
            m.lathe(vec(-3.0 + e, 7.62, -4.3), [(0.12, 0), (0.09, 0.3), (0.11, 0.34), (0.08, 0.34)], BLOCKS, BRICKRED, 10)
        # Name of the place, over the door and at the end of the platform.
        O = vec(-5.2, 3.72, Z1 + 0.05)
        m.panel(O - X * 1.55 - UP * 0.27, X, UP, 3.1, 0.54, PWOOD, NAVY, 0.04, wear=0.5, tops=True)
        with m.on("steel@160"):
            lettering(m, "LA HALTE", O + Z * 0.01, X, UP, 0.36, CREAM)
    with m.on("wood"):
        for x in np.linspace(X0 - 0.4, X1 + 0.4, 6):     # brackets
            a, b = vec(x, 2.45, Z1 + 0.02), vec(x, top(Z1 + 1.25) - 0.2, Z1 + 1.25)
            m.rod(bezier(a, vec(x, top(Z1) - 0.5, Z1 + 0.25), b, 5), 0.05, TIMBER, 0, 5)
            m.bar(vec(x, 2.3, Z1 + 0.06), vec(x, WALL - 0.1, Z1 + 0.06), 0.12, 0.12, TIMBER, wear=rng.uniform(0, 1), caps=False)
            m.bar(vec(x, top(Z1) - 0.17, Z1), vec(x, top(E1) - 0.17, E1), 0.1, 0.13, TIMBER, wear=rng.uniform(0, 1), caps=False)
        for x in np.linspace(X0, X1, 9):                 # rafters seen through the hole
            for z in (Z0, Z1):
                m.bar(vec(x, top(z) - 0.2, z), vec(x, RIDGE - 0.1, RZ), 0.09, 0.14, TIMBER, wear=rng.uniform(0, 1), caps=False)
        # Slates that fell, planks, in the waiting room.
    with m.steel():
        for _ in range(16):
            p = vec(-7.9 + rng.normal(0, 0.8), y0 + 0.02, -2.4 + rng.normal(0, 0.6))
            if X0 + 0.6 < p[0] < -4.2 and Z0 + 0.6 < p[2] < Z1 - 0.6:
                d = unit(vec(rng.normal(), rng.uniform(0, 0.3), rng.normal()))
                m.bar(p, p + d * 0.28, 0.2, 0.012, SLATES, 0, wear=rng.uniform(0, 1))
        # Clock on its bracket, readable from both ends of the platform.
        c = vec(-0.9, 3.15, Z1 + 0.62)
        m.rod(bezier(vec(-0.9, 3.0, Z1), vec(-0.9, 3.55, Z1 + 0.1), vec(-0.9, 3.5, Z1 + 0.62), 6), 0.022, PAINT, TEAL, 5)
        for s in (-1, 1):
            m.lathe(c + X * s * 0.02, [(0.30, 0.0), (0.31, 0.07), (0.27, 0.09), (0.26, 0.07), (0.001, 0.07)], PAINT, TEAL, 20, axis=X * s)
            m.lathe(c + X * s * 0.055, [(0.255, 0.0), (0.255, 0.045), (0.001, 0.045)], PAINT, WHITE, 20, axis=X * s)
            m.spot("clock_%s" % ("a" if s > 0 else "b"), c + X * s * 0.112)              # its hands are set by sites/halte.gd
            for k in range(12):
                d = Z * np.sin(k * TAU / 12) + UP * np.cos(k * TAU / 12)
                m.bar(c + X * s * 0.104 + d * 0.2, c + X * s * 0.104 + d * 0.235, 0.018, 0.008, PAINT, BLACK, up=X * s)
    rooms(m, y0, px)
    # Greenery: ivy up the back, a vine along the eave, a garden where the roof has gone.
    m.climb(vec(-8.7, (WALL + 0.3) / 2, Z0 - 0.03), -Z, X, 0.95, WALL / 2 - 0.1, "ivy")
    m.leaves(vec(X1 + 0.03, 2.3, -4.6), X, Z, 1.2, 2.4)
    m.leaves(vec(X0 - 0.03, 2.0, -1.8), -X, Z, 1.3, 2.1)
    m.curtain(vec(-9.2, top(E1) - 0.1, E1 + 0.02), Z, 1.8, 1.7)
    m.fringe(vec(-8.0, top(E1) - 0.1, E1), vec(-1.0, top(E1) - 0.1, E1), Z, 0.7, 0.8, 0.5)
    m.garden(vec(-7.9, y0, -2.6), 1.3, 1.2, 0.95)
    for _ in range(60):
        x, z = rng.uniform(X0 - 0.4, X1 + 0.4), rng.uniform(E0, E1)
        if noise(np.array([[x * 0.5, 0, z * 0.5]]), 17)[0] > 0.02 and ((x + 7.9) / 1.7) ** 2 + ((z + 2.0) / 1.45) ** 2 > 1:
            m.tuft(vec(x, top(z), z), rng.uniform(0.22, 0.42))
    for k in range(30):                                  # the station master's border, at the back and the sides
        x, z = rng.uniform(X0 - 1.0, X1 + 1.0), Z0 - rng.uniform(0.3, 1.2)
        if abs(x + 5.2) > 1.1:
            m.bloom(["foxglove", "daisy", "lupin", "fern"][rng.integers(4)], g3(x, z, -0.03), rng.uniform(0.7, 1.1))
    m.spot("ridge", vec(-5.4, RIDGE + 0.16, RZ))
    m.anchor(vec(-3.0, 7.7, -4.3))


def rooms(m, y0, px):
    rng = m.rng
    with m.on("wood"):                                   # waiting room: benches round the wall, a table with the timetable
        for a, b in ((vec(X0 + 0.62, 0, Z0 + 0.75), vec(X0 + 0.62, 0, -3.6)), (vec(-9.0, 0, Z0 + 0.62), vec(-6.1, 0, Z0 + 0.62))):
            d = unit(b - a)
            n = np.cross(d, UP)
            n = n * np.sign(n @ (vec(-6.5, 0, RZ) - a))
            for k in range(3):
                m.bar(a + UP * (y0 + 0.44) + n * (0.13 * k - 0.1), b + UP * (y0 + 0.44) + n * (0.13 * k - 0.1), 0.12, 0.035, BOARDS, wear=rng.uniform(0, 1))
            for t in (0.06, 0.94):
                c = a + (b - a) * t + UP * y0
                m.bar(c + n * 0.03 + UP * 0.21, c + n * 0.03 + UP * 0.215 + d * 0.05, 0.36, 0.42, TIMBER, wear=0.4)
            m.collide_box((a + b) / 2 + UP * (y0 + 0.23), d, UP, n, vec(np.linalg.norm(b - a) / 2, 0.23, 0.2))
        # Office: the desk at the window, pigeonholes full of tickets.
        for k in range(3):
            m.bar(vec(-3.2, y0 + 0.78, -0.75 - 0.24 * k), vec(-1.1, y0 + 0.78, -0.75 - 0.24 * k), 0.23, 0.04, BOARDS, wear=rng.uniform(0, 1))
        for x in (-3.1, -1.2):
            for z in (-0.68, -1.3):
                m.bar(vec(x, y0, z), vec(x, y0 + 0.76, z), 0.07, 0.07, TIMBER, wear=0.4, caps=False)
        O = vec(X1 - T_, y0 + 1.1, -4.1)
        for i in range(6):
            m.bar(O + Z * (i * 0.32) - X * 0.11, O + Z * (i * 0.32) - X * 0.11 + UP * 1.0, 0.02, 0.22, BOARDS, up=X, wear=0.5, caps=False)
        for j in range(5):
            m.bar(O + UP * j * 0.25 - X * 0.11, O + UP * j * 0.25 - X * 0.11 + Z * 1.6, 0.22, 0.02, BOARDS, wear=0.5)
        for i in range(5):
            for j in range(4):
                if rng.random() < 0.7:
                    h = rng.uniform(0.05, 0.17)
                    m.bar(O + Z * (i * 0.32 + 0.16) + UP * (j * 0.25 + 0.01) - X * 0.12, O + Z * (i * 0.32 + 0.16) + UP * (j * 0.25 + 0.01 + h) - X * 0.12, 0.15, 0.2, BOARDS, up=Z, wear=rng.uniform(0, 1))
        c = vec(-2.2, y0, -1.75)                          # stool
        m.lathe(c, [(0.17, 0.43), (0.17, 0.46), (0.001, 0.46)], TIMBER, 0, 12)
        for q in range(3):
            d = X * np.cos(q * TAU / 3) + Z * np.sin(q * TAU / 3)
            m.rod([c + UP * 0.44 + d * 0.1, c + d * 0.19], 0.017, TIMBER, 0, 5)
    m.collide_box(vec(-2.15, y0 + 0.4, -1.0), X, UP, Z, vec(1.05, 0.4, 0.36))
    with m.steel():
        c = vec(-4.40, y0, -5.68)                        # iron stove
        m.lathe(c, [(0.24, 0.0), (0.27, 0.06), (0.21, 0.12), (0.25, 0.2), (0.27, 0.45), (0.24, 0.72), (0.28, 0.76), (0.28, 0.80), (0.10, 0.84), (0.001, 0.86)], CAST, 0, 14, solid=False)
        m.collide_box(c + UP * 0.42, X, UP, Z, vec(0.26, 0.43, 0.26))
        m.pipe([c + UP * 0.8 + Z * 0.0, c + UP * 2.7, c + UP * 3.0 + vec(1.2, 0.2, 0.6), c + UP * 3.4 + vec(1.44, 0.4, 0.8)], 0.07, CAST, 0, 8)
        c = vec(-2.75, y0 + 0.80, -1.0)                  # telegraph
        m.box(c + UP * 0.02, (0.34, 0.04, 0.2), DOORS, BROWN)
        m.wheel(c + vec(-0.08, 0.13, 0), Z, 0.085, 0.02, 5, BRASS, 0, rim=0.012, hub=0.02, spoke=0.008, sides=16)
        m.lathe(c + vec(0.08, 0.04, 0), [(0.035, 0), (0.035, 0.09), (0.015, 0.1), (0.001, 0.12)], BRASS, 0, 10)
        m.rod([c + vec(0.0, 0.05, 0.06), c + vec(0.14, 0.07, 0.06)], 0.007, BRASS, 0, 4)
        c = vec(-1.35, y0 + 0.80, -0.9)                  # hand bell of departures
        m.lathe(c, [(0.07, 0), (0.066, 0.02), (0.045, 0.07), (0.03, 0.11), (0.012, 0.12), (0.012, 0.21), (0.001, 0.22)], BRASS, 0, 12)
        O = vec(px - 0.085, y0 + 2.3, -1.55)
        m.panel(O - Z * 0.55 - UP * 0.13, Z, UP, 1.1, 0.26, PWOOD, NAVY, 0.02, wear=0.4)
        with m.fine():
            lettering(m, "BILLETS", O - X * 0.004, Z, UP, 0.16, CREAM, t=0.004)
    comfort(m, y0, px)
    m.glow(vec(-7.0, y0 + 2.2, -3.0), 2.1, 6.0, (1.0, 0.96, 0.82))
    m.glow(vec(-2.2, y0 + 2.0, -2.8), 1.3, 4.5, (1.0, 0.92, 0.74))
    m.spot("desk", vec(-2.0, y0 + 0.80, -0.95))
    m.spot("relic", vec(-2.0, y0 + 0.95, -1.9))
    m.spot("table", vec(-6.0, y0, -5.4))


T_ = 0.36


def framed(m, c, U, w, h, tint, wood=0.05):
    """Picture on a wall: a painted sheet in its wooden frame. c = middle, U = to the right of who looks at it."""
    N = np.cross(U, UP)
    m.panel(c - U * w / 2 - UP * h / 2 + N * 0.02, U, UP, w, h, PAINT, tint, 0.015, wear=0.0)
    with m.on("wood"):
        for s in (-1, 1):
            m.bar(c + U * s * w / 2 - UP * (h / 2 + wood / 2) + N * 0.02, c + U * s * w / 2 + UP * (h / 2 + wood / 2) + N * 0.02, wood, 0.05, TIMBER, up=N, wear=0.3)
            m.bar(c - U * w / 2 + UP * s * h / 2 + N * 0.02, c + U * w / 2 + UP * s * h / 2 + N * 0.02, wood, 0.05, TIMBER, up=N, wear=0.6)
    return N


def comfort(m, y0, px):
    """What made people come early for their train."""
    rng = m.rng
    xw, zn, zs, xe = X0 + T_, Z0 + T_, Z1 - T_, px - 0.085
    with m.steel():
        # Wainscot of painted boards, its rail, all round the waiting room and the office.
        runs = [(vec(xw, 0, zn), X, xw, -5.86, TEAL), (vec(xe, 0, zn), X, -4.54, xe, TEAL), (vec(xw, 0, zs), -X, -5.96, xw, TEAL), (vec(xe, 0, zs), -X, xe, -4.44, TEAL),
                (vec(xw, 0, 0), -Z, zs, zn, TEAL), (vec(xe, 0, 0), Z, -4.0, zs, TEAL), (vec(xe, 0, 0), Z, zn, -5.2, TEAL),
                (vec(0, 0, zn), X, px + 0.09, X1 - T_, SAGE), (vec(0, 0, zs), -X, X1 - T_, px + 0.09, SAGE), (vec(X1 - T_, 0, 0), Z, zn, -4.2, SAGE), (vec(X1 - T_, 0, 0), Z, -2.4, zs, SAGE)]
        for c, U, a, b, tint in runs:
            ax = 0 if abs(U[0]) > 0.5 else 2
            p, q = np.array(c, float), np.array(c, float)
            p[ax], q[ax] = a, b
            if (q - p) @ U < 0:
                p, q = q, p
            N = np.cross(U, UP)
            l = float(np.linalg.norm(q - p))
            if l < 0.1:
                continue
            m.panel(p + UP * y0 + N * 0.03, U, UP, l, 0.90, PWOOD, tint, 0.02, wear=0.25)
            m.bar(p + UP * (y0 + 0.91) + N * 0.02, q + UP * (y0 + 0.91) + N * 0.02, 0.07, 0.05, PAINT, BROWN, caps=False)
        # Map of the line on the gable: a river, the track, its stations.
        c = vec(xw, y0 + 1.72, -3.9)
        U = -Z
        N = framed(m, c, U, 1.7, 1.15, CREAM)
        f = c + N * 0.022
        river = [f + U * a + UP * b for a, b in ((-0.85, 0.20), (-0.5, 0.08), (-0.25, 0.16), (0.05, -0.02), (0.35, -0.12), (0.6, -0.05), (0.85, -0.2))]
        for a, b in zip(river[:-1], river[1:]):
            m.bar(a, b, 0.05, 0.004, PAINT, SKY, up=N, caps=False)
        stops = [(-0.72, -0.30), (-0.42, -0.22), (-0.10, -0.30), (0.20, -0.33), (0.48, 0.10), (0.70, 0.22)]
        pts = [f + N * 0.002 + U * a + UP * b for a, b in stops]
        for a, b in zip(pts[:-1], pts[1:]):
            m.bar(a, b, 0.016, 0.004, PAINT, BRICKRED, up=N, caps=False)
        for p in pts:
            m.lathe(p, [(0.026, 0.0), (0.026, 0.004), (0.001, 0.004)], PAINT, BLACK, 8, axis=N)
        with m.fine():
            lettering(m, "LIGNE DES COTEAUX", f + UP * 0.43, U, UP, 0.105, BRICKRED, t=0.002)
            lettering(m, "LA HALTE", pts[2] + UP * 0.075, U, UP, 0.05, NAVY, t=0.002)
            lettering(m, "LA MER", pts[0] - UP * 0.08 + U * 0.02, U, UP, 0.05, NAVY, t=0.002)
        # Departures: only one, and always the same.
        c = vec(-4.12, y0 + 2.62, zn)
        # Poster of the seaside, where the line used to end.
        c = vec(-6.55, y0 + 1.62, zn)
        N = framed(m, c, X, 0.78, 1.08, OCHRE, 0.035)
        f = c + N * 0.022
        m.panel(f - X * 0.39 - UP * 0.30, X, UP, 0.78, 0.36, PAINT, TEAL, 0.002, wear=0.0)
        m.panel(f - X * 0.39 - UP * 0.54 + N * 0.001, X, UP, 0.78, 0.25, PAINT, SAND, 0.002, wear=0.0)
        m.lathe(f + vec(0.16, 0.24, 0), [(0.10, 0.0), (0.10, 0.003), (0.001, 0.003)], PAINT, CREAM, 18, axis=N)
        for s, w_, col in ((-0.1, 0.17, CREAM), (0.02, 0.10, BRICKRED)):       # a sail
            m.cut(Polygon([(0, 0), (w_, 0), (0, 0.30 if w_ > 0.12 else 0.24)] if s < 0 else [(0, 0), (0.0, 0.24), (-0.0 - w_, 0)]), f + X * (s * 0.6 + (0.0 if s < 0 else -0.09)) - UP * 0.12 + N * 0.004, X, UP, 0.002, PAINT, col, back_face=False)
        m.bar(f + vec(-0.19, -0.14, 0.004), f + vec(0.15, -0.14, 0.004), 0.05, 0.004, PAINT, BROWN, up=N)
        with m.fine():
            lettering(m, "LA MER", f - UP * 0.415 + N * 0.003, X, UP, 0.12, NAVY, t=0.002)
        # Board of departures over the back door.
        c = vec(-5.2, y0 + 2.93, zn)
        m.panel(c - X * 0.75 - UP * 0.26 + N * 0.05, X, UP, 1.5, 0.52, PWOOD, NAVY, 0.03, wear=0.2, tops=True)
        with m.fine():
            lettering(m, "DÉPARTS", c + UP * 0.12 + N * 0.053, X, UP, 0.14, CREAM, t=0.002)
            lettering(m, "8 H 12", c - X * 0.36 - UP * 0.12 + N * 0.053, X, UP, 0.12, OCHRE, t=0.002)
            lettering(m, "8 H 12", c + X * 0.36 - UP * 0.12 + N * 0.053, X, UP, 0.12, OCHRE, t=0.002)
        # Lamp hung from the beam, with its white shade.
        c = vec(-6.4, y0 + 2.45, -3.7)
        m.rod([c, vec(c[0], WALL - 0.1, c[2])], 0.008, BRASS, 0, 4)
        m.lathe(c - UP * 0.02, [(0.27, 0.0), (0.16, 0.10), (0.05, 0.15), (0.03, 0.2)], PAINT, TEAL, 16)
        m.lathe(c - UP * 0.02, [(0.03, 0.19), (0.05, 0.145), (0.155, 0.095), (0.265, 0.0)], PAINT, CREAM, 16)
        m.lathe(c - UP * 0.10, [(0.001, 0), (0.05, 0.03), (0.06, 0.09), (0.03, 0.15)], PAINT, CREAM, 10)
        m.spot("hall", c - UP * 0.15)
        # Table with an unfinished game of draughts.
        c = vec(-6.35, y0, -4.35)
        m.lathe(c, [(0.24, 0.0), (0.22, 0.03), (0.05, 0.06), (0.035, 0.68), (0.12, 0.70)], CAST, 0, 12)
        s = 0.05
        for i in range(8):
            for j in range(8):
                if (i + j) % 2:
                    p = c + vec((i - 3.5) * s, 0.744, (j - 3.5) * s)
                    m.bar(p - X * s / 2, p + X * s / 2, s, 0.002, PAINT, BROWN, caps=False)
        for i, j, k in ((1, 2, 0), (3, 2, 0), (2, 1, 0), (6, 3, 0), (4, 5, 1), (5, 6, 1), (2, 5, 1), (7, 6, 1), (1, 6, 1)):
            m.lathe(c + vec((i - 3.5) * s, 0.745, (j - 3.5) * s), [(0.02, 0), (0.02, 0.012), (0.001, 0.012)], PAINT, BLACK if k else CREAM, 9)
    m.collide_box(vec(-6.35, y0 + 0.37, -4.35), X, UP, Z, vec(0.3, 0.37, 0.3))
    with m.on("wood"):
        m.lathe(vec(-6.35, y0 + 0.70, -4.35), [(0.38, 0.0), (0.39, 0.02), (0.38, 0.04), (0.001, 0.041)], BOARDS, 0, 20)
        for x, z in ((-6.95, -4.2), (-5.72, -4.05)):     # two stools
            q0 = vec(x, y0, z)
            m.lathe(q0, [(0.16, 0.42), (0.165, 0.45), (0.001, 0.455)], BOARDS, 0, 12)
            for q in range(3):
                d = X * np.cos(q * TAU / 3 + x) + Z * np.sin(q * TAU / 3 + x)
                m.rod([q0 + UP * 0.43 + d * 0.09, q0 + d * 0.18], 0.016, TIMBER, 0, 5)
    with m.on("cloth"):                                  # curtains of the office
        for x, z, n_ in ((-2.2, Z1 - T_ - 0.05, -1), (-2.2, Z0 + T_ + 0.05, 1)):
            for s in (-1, 1):
                a, t = np.meshgrid(np.linspace(0, 1, 6), np.linspace(0, 1, 5), indexing="ij")
                tie = 1 - 0.55 * np.sin(np.clip(t * 1.5, 0, 1) * np.pi / 2) ** 2 + 0.25 * np.clip(t - 0.66, 0, 1) * 3
                P = np.stack([x + s * (0.70 - a * 0.42 * tie), y0 + 2.72 - 1.85 * t, z + n_ * (0.03 * np.sin(a * 17) + 0.03)], -1)
                m.skin(P, CANVAS, MADDER if n_ < 0 else SAFFRON, back=(CANVAS, MADDER if n_ < 0 else SAFFRON), wear=0.0)
    m.spot("bed", vec(-1.55, y0, -5.35))


# ================================================================ the carriages

def running_gear(m, x0, x1, tint):
    """Frame, four wheels, buffers and springs."""
    z = RAILZ
    y = 0.95
    for s in (-0.62, 0.62):
        m.girder(vec(x0, y - 0.12, z + s), vec(x1, y - 0.12, z + s), 0.24, 0.1, IRON, 0)
    for x in (x0, x1):
        m.bar(vec(x, y - 0.12, z - 1.2), vec(x, y - 0.12, z + 1.2), 0.12, 0.26, PAINT, tint, wear=0.6)
        d = 1 if x == x1 else -1
        for s in (-0.72, 0.72):
            m.lathe(vec(x, y - 0.12, z + s), [(0.07, 0.0), (0.06, 0.26), (0.17, 0.28), (0.17, 0.32), (0.001, 0.35)], CAST, 0, 12, axis=X * d)
        m.rod([vec(x, y - 0.16, z), vec(x + d * 0.2, y - 0.18, z), vec(x + d * 0.24, y - 0.42, z)], 0.028, IRON, 0, 5)
    for x in (x0 + (x1 - x0) * 0.2, x0 + (x1 - x0) * 0.8):
        r = 0.36
        yy = 0.215 + r
        for s in (-1, 1):
            c = vec(x, yy, z + s * 0.52)
            m.wheel(c, Z, r, 0.09, 8, CAST, 0, rim=0.06, hub=0.09, spoke=0.045, sides=22)
            q = np.linspace(-0.55, 0.55, 5)
            m.rod([vec(x + t, 0.93 - 0.14 * (1 - (t / 0.55) ** 2), z + s * 0.66) for t in q], 0.035, IRON, 0, 4)
        m.rod([vec(x, yy, z - 0.62), vec(x, yy, z + 0.62)], 0.05, IRON, 0, 8)


def carriage(m):
    """Third class: benches of slats, a balcony at each end."""
    rng = m.rng
    x0, x1, z, w = -12.6, -3.2, RAILZ, 1.28
    y0, y1 = 1.05, 3.12
    b0, b1 = x0 + 0.95, x1 - 0.95
    with m.steel():
        running_gear(m, x0, x1, BRICKRED)
        n = 7
        bay = (b1 - b0) / n
        for s in (-1, 1):                                # sides: panelled below, windows above
            U = X * s
            O = vec(0, 0, z + s * w)
            lo, hi = sorted((b0 * s, b1 * s))
            wins = [rect(lo + bay * (k + 0.5) - 0.40, 2.02, lo + bay * (k + 0.5) + 0.40, 2.84) for k in range(n)]
            wall = rect(lo, y0 - 0.12, hi, y1).difference(shapely.union_all(wins))
            m.cut(wall, O, U, UP, 0.06, PWOOD, BRICKRED, back=PWOOD, back_tint=OCHRE, us=np.arange(lo + bay, hi - 0.1, bay), vs=(1.9,), front_cell=lambda u, v: (PWOOD, CREAM if v > 1.9 else BRICKRED), solid=True)
            for y in (1.9, y1 - 0.1, y0 - 0.06):
                m.bar(O + U * lo + UP * y + Z * s * 0.02, O + U * hi + UP * y + Z * s * 0.02, 0.05, 0.07, PAINT, BROWN, caps=False)
            for k in range(n + 1):
                u = lo + bay * k
                m.bar(O + U * u + UP * (y0 - 0.1) + Z * s * 0.02, O + U * u + UP * y1 + Z * s * 0.02, 0.05, 0.06, PAINT, BROWN, up=U, caps=False)
            for k, q in enumerate(wins):
                if rng.random() < 0.6:
                    half = rng.random() < 0.35
                    a, b_, c_, d_ = q.bounds
                    m.pane(Flat(O - Z * s * 0.03, U), rect(a, b_, c_, b_ + (d_ - b_) * (0.5 if half else 1)))
                    m.bar(O - Z * s * 0.03 + U * a + UP * (b_ + (d_ - b_) * 0.5), O - Z * s * 0.03 + U * c_ + UP * (b_ + (d_ - b_) * 0.5), 0.03, 0.03, PAINT, BROWN, caps=False)
            with m.on("steel@160"):
                lettering(m, "III", O + U * (lo + bay * 1.5) + UP * 1.46 + Z * s * 0.012, U, UP, 0.42, CREAM)
                lettering(m, "III", O + U * (lo + bay * 5.5) + UP * 1.46 + Z * s * 0.012, U, UP, 0.42, CREAM)
        for x, d in ((b0, -1), (b1, 1)):                 # ends with their door, left open
            U = Z * -d
            wall = rect(-w + 0.03, y0 - 0.12, w - 0.03, y1 + 0.28).intersection(Polygon([(-w, 0), (w, 0), (w, y1), (w * 0.5, y1 + 0.24), (-w * 0.5, y1 + 0.24), (-w, y1)])).difference(rect(-0.42, y0 - 0.2, 0.42, 2.98))
            m.cut(wall, vec(x, 0, z), U, UP, 0.06, PWOOD, BRICKRED, back=PWOOD, back_tint=OCHRE, vs=(1.9,), front_cell=lambda u, v: (PWOOD, CREAM if v > 1.9 else BRICKRED), solid=True)
            e = x + d * 0.92
            for s in (-1, 1):                            # balcony: rails, posts, steps down to the platform
                m.rod([vec(e, y0, z + s * (w - 0.05)), vec(e, y1 + 0.1, z + s * (w - 0.05))], 0.026, PAINT, TEAL, 6)
            for h in (0.35, 0.68, 0.98):
                m.rod([vec(e, y0 + h, z - w + 0.05), vec(e, y0 + h, z + w - 0.05)], 0.016 if h < 0.9 else 0.024, PAINT, TEAL, 5)
            m.collide_box(vec(e, y0 + 0.5, z), Z, UP, X, vec(w, 0.5, 0.03))
            m.bar(vec(x + d * 0.12, y0 - 0.30, z - w - 0.12), vec(x + d * 0.85, y0 - 0.30, z - w - 0.12), 0.26, 0.04, GRATE, 0)
        # Roof: canvas painted white once, over boards.
        q = np.linspace(-1, 1, 9)
        xs = np.linspace(x0 - 0.08, x1 + 0.08, 9)
        P = np.array([[vec(x, y1 + 0.34 * np.sqrt(1 - (0.93 * t) ** 2) - 0.02 * np.sin(x * 2.1) * (1 - t * t), z + t * (w + 0.16)) for t in q] for x in xs])
        m.skin(P, ZINC, 0, flip=up_is_front(P), wear=0.5, solid=True, split=False)
        m.skin(P - UP * 0.05, PWOOD, CREAM, flip=not up_is_front(P), wear=0.3, split=False)
        for s in (-1, 1):
            m.bar(vec(x0 - 0.08, y1 + 0.10, z + s * (w + 0.15)), vec(x1 + 0.08, y1 + 0.10, z + s * (w + 0.15)), 0.04, 0.12, PAINT, BROWN)
        for x in (-10.0, -7.9, -5.8):                    # lamp vents
            m.lathe(vec(x, y1 + 0.32, z), [(0.09, 0), (0.09, 0.12), (0.15, 0.13), (0.11, 0.2), (0.001, 0.24)], ZINC, 0, 10)
        for s in (-1, 1):                                # luggage racks
            for y, o in ((2.92, 0.10), (2.90, 0.34)):
                m.rod([vec(b0 + 0.1, y, z + s * (w - o)), vec(b1 - 0.1, y, z + s * (w - o))], 0.010, BRASS, 0, 4)
    m.collide_box(vec((x0 + x1) / 2, y0 - 0.05, z), X, UP, Z, vec((x1 - x0) / 2, 0.05, w))
    with m.on("wood"):
        for k in range(9):
            zz = z - w + 0.03 + (2 * w - 0.06) * (k + 0.5) / 9
            m.bar(vec(x0, y0 - 0.025, zz), vec(x1, y0 - 0.025, zz), 0.275, 0.05, BOARDS, wear=rng.uniform(0, 1))
        for k in range(1, n):                            # benches back to back, an aisle between
            x = b0 + bay * k
            for s in (-1, 1):
                a, b = z + s * (w - 0.08), z + s * 0.36
                for i in range(4):
                    m.bar(vec(x - 0.36 + 0.10 * i + (0.0 if i < 2 else 0.24), y0 + 0.43, a), vec(x - 0.36 + 0.10 * i + (0.0 if i < 2 else 0.24), y0 + 0.43, b), 0.085, 0.03, BOARDS, wear=rng.uniform(0, 1))
                for h in (0.62, 0.78, 0.94):
                    m.bar(vec(x, y0 + h, a), vec(x, y0 + h, b), 0.03, 0.11, BOARDS, wear=rng.uniform(0, 1))
                m.bar(vec(x, y0, b), vec(x, y0 + 1.02, b), 0.05, 0.05, TIMBER, wear=0.4)
                m.bar(vec(x, y0 + 0.21, (a + b) / 2 - 0.01), vec(x, y0 + 0.21, (a + b) / 2 + 0.01), 0.5, 0.4, TIMBER, wear=0.4)
                m.collide_box(vec(x, y0 + 0.5, (a + b) / 2), X, UP, Z, vec(0.06, 0.5, abs(a - b) / 2))
                m.collide_box(vec(x, y0 + 0.22, (a + b) / 2), X, UP, Z, vec(0.38, 0.22, abs(a - b) / 2))
        trunk(m, vec(-10.9, 3.04, z - w + 0.22), vec(0.55, 0.2, 0.26), 0.5)
        trunk(m, vec(-6.2, 3.03, z + w - 0.22), vec(0.42, 0.18, 0.26), 0.8)
    with m.on("cloth"):                                  # curtains still drawn on the sunny side
        for k, s in ((0, 1), (2, 1), (3, 1), (5, 1), (6, -1), (1, -1)):
            x = b0 + bay * (k + 0.5)
            a, t = np.meshgrid(np.linspace(-0.44, rng.uniform(-0.1, 0.05), 6), np.linspace(0, 1, 3), indexing="ij")
            P = np.stack([x + a * (1 - 0.18 * t * (1 - t) * 4), 2.88 - 0.86 * t, z + s * (w - 0.10) + 0.022 * np.sin(a * 34)], -1)
            m.skin(P, CANVAS, SAFFRON, back=(CANVAS, SAFFRON), wear=0.0)
    m.glow(vec(-10.0, 2.3, z), 1.1, 4.2, (1.0, 0.93, 0.76))
    m.glow(vec(-6.0, 2.3, z), 1.1, 4.2, (1.0, 0.93, 0.76))
    for _ in range(40):
        p = vec(rng.uniform(x0, x1), 0, z + rng.uniform(-1, 1) * 1.1)
        p[1] = y1 + 0.33 * np.sqrt(1 - (0.93 * (p[2] - z) / (w + 0.16)) ** 2)
        if noise((p * 0.6)[None], 23)[0] > 0.0:
            m.tuft(p, rng.uniform(0.2, 0.38))
    m.curtain(vec(-4.4, y1 + 0.1, z + w + 0.16), Z, 1.6, 1.9)
    m.anchor(vec(x0 + 0.2, y1 + 0.5, z))


def van(m):
    """Goods van, its door open on the platform: somebody keeps bees in it."""
    rng = m.rng
    x0, x1, z, w = -1.9, 5.6, RAILZ, 1.28
    y0, y1 = 1.05, 3.05
    d0, d1 = 1.0, 2.9                                    # the door
    with m.steel():
        running_gear(m, x0, x1, SAGE)
        for s in (-1, 1):
            for x in (x0 + 0.02, d0 - 0.05, d1 + 0.05, x1 - 0.02):
                m.bar(vec(x, y0 - 0.1, z + s * (w + 0.03)), vec(x, y1, z + s * (w + 0.03)), 0.07, 0.05, PAINT, SAGE, up=X, wear=0.6)
            for a, b in ((x0 + 0.05, d0 - 0.1), (d1 + 0.1, x1 - 0.05)):
                m.bar(vec(a, y0, z + s * (w + 0.035)), vec(b, y1 - 0.1, z + s * (w + 0.035)), 0.05, 0.07, PAINT, SAGE, wear=0.6)
        m.rod([vec(x0, y1 - 0.02, z - w - 0.10), vec(x1 - 1.0, y1 - 0.02, z - w - 0.10)], 0.02, IRON, 0, 5)      # rail of the sliding door
        with m.on("steel@160"):                          # what it carries, painted on the side of the meadows
            lettering(m, "LIGNE DES COTEAUX", vec((x0 + x1) / 2, 2.42, z + w + 0.022), X, UP, 0.36, CREAM, t=0.004)
            lettering(m, "8 VACHES OU 40 RUCHES", vec((x0 + x1) / 2, 1.72, z + w + 0.022), X, UP, 0.20, CREAM, t=0.004)
    with m.on("wood"):
        for s in (-1, 1):
            n = 26
            step = (x1 - x0) / n
            for k in range(n):
                x = x0 + step * (k + 0.5)
                if s < 0 and d0 < x < d1:
                    continue
                if rng.random() < 0.05:
                    continue
                m.bar(vec(x, y0 - 0.1 + rng.uniform(0, 0.05), z + s * w), vec(x, y1 + 0.16, z + s * w), step * 0.985, 0.04, TIMBER, up=Z, wear=rng.uniform(0, 1))
            if s > 0:
                m.collide_box(vec((x0 + x1) / 2, (y0 + y1) / 2, z + s * w), X, UP, Z, vec((x1 - x0) / 2, (y1 - y0) / 2, 0.04))
            else:
                for a, b in ((x0, d0), (d1, x1)):
                    m.collide_box(vec((a + b) / 2, (y0 + y1) / 2, z + s * w), X, UP, Z, vec((b - a) / 2, (y1 - y0) / 2, 0.04))
        m.bar(vec(d0 - 0.05, y1 + 0.06, z - w), vec(d1 + 0.05, y1 + 0.06, z - w), 0.05, 0.2, TIMBER, wear=0.4)
        for k in range(7):                               # the door, slid aside
            x = d0 - 1.95 + 0.275 * (k + 0.5)
            m.bar(vec(x, y0 - 0.02, z - w - 0.10), vec(x, y1 - 0.05, z - w - 0.10), 0.262, 0.035, TIMBER, up=Z, wear=rng.uniform(0, 1))
        for y in (y0 + 0.25, y1 - 0.35):
            m.bar(vec(d0 - 1.95, y, z - w - 0.14), vec(d0 - 0.03, y, z - w - 0.14), 0.04, 0.12, TIMBER, wear=0.5)
        for x in (x0, x1):
            for k in range(9):
                zz = z - w + 2 * w * (k + 0.5) / 9
                t = (zz - z) / (w + 0.16)
                m.bar(vec(x, y0 - 0.1, zz), vec(x, y1 + 0.30 * np.sqrt(1 - (0.93 * t) ** 2), zz), 0.27, 0.04, TIMBER, up=X, wear=rng.uniform(0, 1))
            m.collide_box(vec(x, (y0 + y1) / 2 + 0.1, z), Z, UP, X, vec(w, (y1 - y0) / 2 + 0.1, 0.04))
        for k in range(9):
            zz = z - w + 0.03 + (2 * w - 0.06) * (k + 0.5) / 9
            m.bar(vec(x0, y0 - 0.025, zz), vec(x1, y0 - 0.025, zz), 0.275, 0.05, BOARDS, wear=rng.uniform(0, 1))
    m.collide_box(vec((x0 + x1) / 2, y0 - 0.05, z), X, UP, Z, vec((x1 - x0) / 2, 0.05, w))
    with m.steel():
        q = np.linspace(-1, 1, 9)
        xs = np.linspace(x0 - 0.12, x1 + 0.12, 7)
        P = np.array([[vec(x, y1 + 0.32 * np.sqrt(1 - (0.93 * t) ** 2), z + t * (w + 0.16)) for t in q] for x in xs])
        m.skin(P, ZINC, 0, flip=up_is_front(P), back=(CORRODED, 0), wear=0.6, solid=True, split=False)
        # Rungs at the end, up to the roof.
        for e in (-0.2, 0.2):
            m.rod([vec(x1 + 0.12, y0 - 0.45, z - 0.7 + e), vec(x1 + 0.12, y1 + 0.32, z - 0.7 + e), vec(x1 - 0.25, y1 + 0.42, z - 0.7 + e)], 0.016, IRON, 0, 5)
        for k in range(9):
            y = y0 - 0.35 + 0.29 * k
            m.rod([vec(x1 + 0.12, y, z - 0.9), vec(x1 + 0.12, y, z - 0.5)], 0.013, IRON, 0, 4)
    m.climb(vec(x1 + 0.08, (y0 - 0.5 + y1 + 0.2) / 2, z - 0.7), X, Z, 0.5, (y1 + 0.7 - y0) / 2, "rungs")
    # Straw hives on a plank, crates, frames.
    with m.on("wood"):
        m.bar(vec(3.2, y0 + 0.42, z + 0.72), vec(5.4, y0 + 0.42, z + 0.72), 0.5, 0.05, BOARDS, wear=0.6)
        for x in (3.35, 5.25):
            m.bar(vec(x, y0 + 0.2, z + 0.70), vec(x, y0 + 0.2, z + 0.74), 0.4, 0.4, TIMBER, wear=0.4)
        for x, k in ((3.65, 1.0), (4.35, 1.1), (5.0, 0.94)):
            c = vec(x, y0 + 0.445, z + 0.72)
            prof = []
            for i in range(9):                           # rolls of straw
                r = 0.235 * np.sqrt(max(0.02, 1 - (i / 9.4) ** 2.4)) * k
                prof += [(r * 0.955, i * 0.052 * k), (r, (i + 0.5) * 0.052 * k)]
            prof += [(0.02, 0.475 * k)]
            m.lathe(c, prof, CANVAS, 3, 14)
            m.bar(c + UP * 0.03 - Z * 0.215 * k, c + UP * 0.03 - Z * 0.245 * k, 0.09, 0.04, TIMBER, wear=0.1)
    m.collide_box(vec(4.3, y0 + 0.4, z + 0.72), X, UP, Z, vec(1.1, 0.4, 0.27))
    m.pick("honey", 4.35, y0 + 0.02, z - 0.05)
    m.glow(vec(2.0, 2.4, z), 1.2, 4.5, (1.0, 0.92, 0.72))
    m.garden(vec(-0.6, y0, z), 0.9, 0.8, 0.5)
    m.fringe(vec(x0, y1 + 0.1, z - w - 0.16), vec(x1, y1 + 0.1, z - w - 0.16), -Z, 0.8, 0.9, 0.55)
    m.curtain(vec(x1 - 0.5, y1 + 0.12, z + w + 0.16), Z, 1.0, 1.5)
    m.curtain(vec(x0 + 0.4, y1 + 0.12, z + w + 0.16), Z, 0.9, 0.8)
    m.spot("van", vec(0.2, y0, z + 0.3))
    for _ in range(26):
        t = rng.uniform(-1, 1)
        m.tuft(vec(rng.uniform(x0, x1), y1 + 0.32 * np.sqrt(1 - (0.93 * t) ** 2) - 0.01, z + t * (w + 0.1)), rng.uniform(0.2, 0.4))


# ================================================================ the signal and the crossing

def signal(m):
    rng = m.rng
    c = vec(11.6, 0, 1.3)
    c[1] = float(ground(c[0], c[2]))
    H = 7.4
    with m.steel():
        m.box(c + UP * 0.12, (1.0, 0.5, 1.0), PALE, 0, solid=True, wear=0.7)
        m.lattice(c + UP * 0.3, c + UP * (H + 1.9), 0.52, 0.52, 0.85, 0.055, 0.028, PAINT, CREAM, taper=0.62)
        # Lookout for the lamp man, half way round the mast.
        m.floor(rect(c[0] - 0.95, c[2] - 1.25, c[0] + 0.95, c[2] - 0.24).union(rect(c[0] - 0.95, c[2] - 0.3, c[0] - 0.3, c[2] + 0.6)), H, 0.05, GRATE, 0, solid=False)
        m.collide_box(vec(c[0], H - 0.04, c[2] - 0.75), X, UP, Z, vec(0.95, 0.04, 0.5))
        m.collide_box(vec(c[0] - 0.62, H - 0.04, c[2] + 0.17), X, UP, Z, vec(0.33, 0.04, 0.45))
        for e in (-0.6, 0.6):
            m.rod([vec(c[0] + e, H - 0.05, c[2] - 1.2), vec(c[0] + e * 0.35, H - 1.1, c[2] - 0.24)], 0.02, PAINT, CREAM, 5)
        m.rail([vec(c[0] + 0.95, H, c[2] - 0.35), vec(c[0] + 0.95, H, c[2] - 1.22), vec(c[0] - 0.25, H, c[2] - 1.22)], 0.95, CREAM, broken=0.0, mid=1)
        m.ladder(vec(c[0] - 0.62, c[1] + 0.05, c[2] - 1.34), vec(c[0] - 0.62, H, c[2] - 1.34), -Z, 0.42, CREAM, cage=False)
        # The arm, raised for a train that is allowed in; its spectacle of coloured glass.
        p = c + UP * (H + 1.55) + Z * 0.24
        d = unit(X + UP * 0.75)
        up_ = np.cross(Z, d)
        m.panel(p - d * 0.25 - up_ * 0.13, d, up_, 1.95, 0.26, PWOOD, BRICKRED, 0.03, wear=0.4, tops=True)
        m.panel(p + d * 1.25 - up_ * 0.13 + Z * 0.004, d, up_, 0.2, 0.26, PAINT, CREAM, 0.002, wear=0.4)
        for s, col in ((-0.42, 1), (-0.72, 2)):
            q = p + d * s
            m.lathe(q, [(0.13, -0.02), (0.15, 0.0), (0.13, 0.02), (0.11, 0.0)], PAINT, BLACK, 14, axis=Z)
            a = np.linspace(0, TAU, 9)[:-1]
            for n_ in (1, -1):
                m.add([q + X * np.cos(t) * 0.12 + UP * np.sin(t) * 0.12 for t in a], Z * n_, np.stack([np.cos(a), np.sin(a)], 1) * 0.12, 0, [[0, i, i + 1] if n_ > 0 else [0, i + 1, i] for i in range(1, 7)], 0, 0, tan=X, surf="glass")
        m.lathe(c + UP * (H + 1.95), [(0.03, 0), (0.09, 0.08), (0.10, 0.18), (0.05, 0.30), (0.012, 0.36), (0.001, 0.62)], PAINT, BRICKRED, 10)
    m.spot("signal", vec(c[0] - 0.1, H, c[2] - 0.75))
    m.spot("lantern", c + UP * (H + 1.5) - X * 0.35 + Z * 0.3)
    m.anchor(c + UP * (H + 2.1))
    m.leaves(vec(c[0] + 0.27, c[1] + 1.7, c[2]), X, Z, 0.4, 1.5)


def crossing(m):
    """The gates of the little road, its two warning crosses, and the bell on its post."""
    rng = m.rng
    x = 15.2
    with m.steel():
        # Post of the bell: two brass gongs under a zinc hat.
        c = g3(12.6, 7.1)
        m.lathe(c, [(0.16, 0), (0.16, 0.18), (0.07, 0.3), (0.06, 2.5), (0.09, 2.54), (0.05, 2.62)], PAINT, CREAM, 10)
        m.collide_box(c + UP * 1.3, X, UP, Z, vec(0.08, 1.3, 0.08))
        for s in (-1, 1):                                # their hollows face each other, the hammer swings between
            m.lathe(c + UP * 2.86 + X * s * 0.11, [(0.165, 0.0), (0.17, 0.012), (0.15, 0.045), (0.09, 0.075), (0.03, 0.085), (0.03, 0.11), (0.001, 0.115)], BRASS, 0, 16, axis=X * s)
            m.lathe(c + UP * 2.86 + X * s * 0.11, [(0.001, 0.07), (0.08, 0.062), (0.14, 0.035), (0.165, 0.0)], BRASS, 0, 16, axis=X * s)
        m.rod([c + UP * 2.86 - X * 0.2, c + UP * 2.86 + X * 0.2], 0.012, IRON, 0, 5)
        m.rod([c + UP * 2.6, c + UP * 3.16], 0.032, PAINT, CREAM, 6)
        m.rod([c + UP * 2.62 + Z * 0.05, c + UP * 2.78 + Z * 0.12], 0.008, IRON, 0, 4)
        m.lathe(c + UP * 2.78 + Z * 0.12, [(0.001, 0), (0.026, 0.02), (0.026, 0.045), (0.001, 0.065)], IRON, 0, 7)
        hat = [(0.33, 0.0), (0.22, 0.10), (0.04, 0.17), (0.02, 0.24), (0.001, 0.26)]
        m.lathe(c + UP * 3.10, hat, ZINC, 0, 12)
        m.lathe(c + UP * 3.095, [(r, y) for r, y in hat[::-1]], CORRODED, 0, 12)
        for q in range(4):
            d = X * np.cos(q * TAU / 4) + Z * np.sin(q * TAU / 4)
            m.rod([c + UP * 3.0, c + UP * 3.13 + d * 0.2], 0.009, IRON, 0, 4)
        m.spot("gong", c + UP * 2.86)
        m.spot("ringer", c + vec(0.0, 0.9, 0.55))
        m.rod([c + vec(0.1, 2.5, 0.0), c + vec(0.16, 1.2, 0.05)], 0.008, IRON, 0, 4)      # its chain
        m.lathe(c + vec(0.16, 1.12, 0.05), [(0.001, 0), (0.03, 0.03), (0.03, 0.07), (0.001, 0.1)], DOORS, BRICKRED, 8)
        # Posts of the gates: (x, z of the hinge); the arms are models of their own.
        for i, (px, pz, d) in enumerate(((13.0, 7.4, 1), (17.4, 0.9, -1))):
            p = g3(px, pz)
            for e in (-0.16, 0.16):
                m.bar(p + Z * e + UP * -0.2, p + Z * e + UP * 1.12, 0.1, 0.14, CAST, 0, up=X)
            m.collide_box(p + UP * 0.55, X, UP, Z, vec(0.12, 0.6, 0.22))
            m.spot(f"gate_{i}", p + UP * 0.98)
        for px, pz, s in ((12.4, 9.3, 1), (18.0, -1.0, -1)):      # warning crosses
            p = g3(px, pz)
            m.bar(p - UP * 0.2, p + UP * 2.9, 0.11, 0.11, PAINT, CREAM)
            q = p + UP * 2.45 + Z * s * 0.07
            for a in (0.62, -0.62):
                d = X * np.cos(a) + UP * np.sin(a)
                n_ = np.cross(d, unit(np.cross(Z * s, d)))
                m.bar(q - d * 0.72 + Z * s * (0.02 if a > 0 else 0.045), q + d * 0.72 + Z * s * (0.02 if a > 0 else 0.045), 0.19, 0.025, PAINT, CREAM, up=Z)
                for e in (-1, 1):
                    m.bar(q + d * e * 0.55 + Z * s * (0.021 if a > 0 else 0.046), q + d * e * 0.73 + Z * s * (0.021 if a > 0 else 0.046), 0.192, 0.028, PAINT, BRICKRED, up=Z)
    for k in range(120):                                 # the road is a green lane now
        a, b = x + rng.normal(0, 1.5), rng.uniform(-9, 14)
        if abs(a - x) > 1.1 or rng.random() < 0.25:
            m.tuft(g3(a, b, -0.02), rng.uniform(0.3, 0.7)) if rng.random() < 0.7 else m.bloom(["daisy", "clover", "gazania"][rng.integers(3)], g3(a, b, -0.02), rng.uniform(0.6, 1.0))


def gate(out):
    """Arm of the crossing, along +x from its hinge, with its counterweight and the little lantern."""
    m = Works(103)
    with m.steel():
        n = 9
        for k in range(n):
            a, b = 0.35 + 3.9 * k / n, 0.35 + 3.9 * (k + 1) / n
            r = 0.13 - 0.045 * k / n
            m.bar(vec(a, 0, 0), vec(b, 0, 0), 0.05, r, PAINT, BRICKRED if k % 2 else CREAM, wear=0.5)
        m.bar(vec(-0.95, 0, 0), vec(0.4, 0, 0), 0.09, 0.15, CAST, 0)
        m.lathe(vec(-0.92, 0, -0.13), [(0.24, 0), (0.26, 0.04), (0.26, 0.22), (0.24, 0.26), (0.001, 0.26)], CAST, 0, 14, axis=Z)
        m.lathe(vec(-0.92, 0, -0.13), [(0.24, 0), (0.001, 0.0)], CAST, 0, 14, axis=Z)
        m.lathe(vec(3.2, -0.24, 0), [(0.05, 0), (0.06, 0.02), (0.055, 0.13), (0.02, 0.17), (0.001, 0.19)], BRASS, 0, 8)
        for x in np.arange(0.8, 4.1, 0.55):              # curtain of little rods
            m.rod([vec(x, -0.05, 0), vec(x, -0.62, 0)], 0.008, IRON, 0, 4)
        m.rod([vec(0.8, -0.60, 0), vec(4.0, -0.60, 0)], 0.010, IRON, 0, 4)
    m.finish(out, "halte_barriere", rays=16, ground=False, cell=0, reach=1.5)


def halte(out):
    m = Works(101)
    line(m)
    platform(m)
    house(m)
    carriage(m)
    van(m)
    signal(m)
    crossing(m)
    for k, x, z in (("herb", -15.8, 6.8), ("herb", 8.2, 7.2), ("mushroom", -9.9, -7.6)):
        m.pick(k, *g3(x, z))
    m.pick("copper", -3.2, FLOOR, -5.7)
    m.finish(out, "halte", rays=28, ground=True, cell=24.0, reach=3.0)


def loin(out):
    m = Works(104)
    with m.steel():
        m.bar(vec(X0, 1.9, RZ), vec(X1, 1.9, RZ), Z1 - Z0, 4.3, LIMEWASH, OCHRE)
        a, b = Z1 + 1.55, Z0 - 0.55
        r = (RIDGE - WALL) / (Z1 - RZ)
        m.pitch(vec(X0 - 0.5, RIDGE - (a - RZ) * r + 0.1, a), vec(X1 + 0.5, RIDGE - (a - RZ) * r + 0.1, a), vec(X1 + 0.5, RIDGE + 0.1, RZ), vec(X0 - 0.5, RIDGE + 0.1, RZ), SLATES, 0, n=(2, 2), solid=False)
        m.pitch(vec(X1 + 0.5, RIDGE - (RZ - b) * r + 0.1, b), vec(X0 - 0.5, RIDGE - (RZ - b) * r + 0.1, b), vec(X0 - 0.5, RIDGE + 0.1, RZ), vec(X1 + 0.5, RIDGE + 0.1, RZ), SLATES, 0, n=(2, 2), solid=False)
        m.bar(vec(-3, 5, -4.3), vec(-3, 7.6, -4.3), 0.62, 0.62, BLOCKS, BRICKRED)
        for x0, x1, t in ((-12.6, -3.2, BRICKRED), (-1.9, 5.6, SAGE)):
            m.bar(vec(x0, 2.0, RAILZ), vec(x1, 2.0, RAILZ), 2.6, 2.0, PAINT, t)
            m.bar(vec(x0, 3.2, RAILZ), vec(x1, 3.2, RAILZ), 2.4, 0.4, ZINC, 0)
        m.bar(vec(11.6, 0, 1.3), vec(11.6, 9.3, 1.3), 0.45, 0.45, PAINT, CREAM)
    m.finish(out, "halte_loin", rays=12, ground=True, cell=0, reach=6.0)


MODELS = {"halte": halte, "halte_barriere": gate, "halte_loin": loin}

if __name__ == "__main__":
    run(MODELS)
