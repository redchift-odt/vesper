"""La halte de Haut-Val, que le Berce-Colline a emportée en se levant (Les Friches).
python colosse_halte.py <raw folder>      then sites/works/bake.gd packs it in models/colosse/
Drawn along x (the line), the platform looking towards +z; on the creature x runs to the tail's front (-z of the
body) and z to its right (see FRAME in plus/colosse/corps.gd). y = 0 is the grass at the foot of the platform.
"""
from shapely.geometry import Polygon, box as rect

import colosse_forme as cf
from camp_models import BOARDS, CANVAS, MADDER, TIMBER
from works_halt import bench, lamp_post, trunk
from works_letters import compose
from works_lib import *
from works_track import lettering, up_is_front

FLOOR = 0.55
OZ = -0.5                       # z of the body where x = 0
RAILZ = cf.RAIL_X
X0, X1, Z0, Z1 = -9.0, 9.0, cf.QUAY[0], cf.QUAY[1]


def ground(x, z):
    """Grass of the back, in this frame."""
    return float(cf.land(z, OZ - x)) - cf.QUAY_Y


def g3(x, z, up=0.0):
    return vec(x, ground(x, z) + up, z)


def rail_height(x):
    """The line keeps its level, then has nothing under it and droops, one end higher than the other."""
    return 0.0 + (0.035 * max(x - 11.0, 0) ** 2 if x > 0 else -0.05 * max(-x - 12.2, 0) ** 2)


def line(m):
    rng = m.rng
    with m.on("wood"):
        for x in np.arange(-15.6, 14.6, 0.68):
            far = max(x - 11.5, -x - 12.0, 0)
            if rng.random() < 0.05 + 0.16 * far:
                continue
            y = rail_height(x) + (0.03 if far <= 0 else 0.055)
            if far > 0.4 and rng.random() < 0.35:      # one fixing left: it hangs
                d = unit(Z * 0.5 - UP * 1.0 + X * rng.normal(0, 0.2))
                c = vec(x, y + 0.06, RAILZ - 0.5) + d * 0.8
            else:
                d, c = unit(Z + X * rng.normal(0, 0.03 + 0.05 * far) + UP * rng.normal(0, 0.02 * far)), vec(x, y, RAILZ + rng.normal(0, 0.03))
            m.bar(c - d * 0.92, c + d * 0.92, 0.21, 0.13, TIMBER, wear=rng.uniform(0, 1))
    with m.steel():
        for s in (-0.5, 0.5):
            xs = np.concatenate([np.linspace(-16.6 + 1.3 * (s > 0), -12, 7), np.linspace(-10.5, 10.5, 12), np.linspace(11.5, 15.2 - 1.1 * (s > 0), 8)])
            pts = np.array([vec(x, 0.205 + rail_height(x), RAILZ + s + 0.02 * max(abs(x) - 12, 0) ** 2 * (1 if s > 0 else -0.4)) for x in xs])
            for a, b in zip(pts[:-1], pts[1:]):
                m.bar(a, b, 0.055, 0.03, CORRODED, 0, wear=0.9, caps=False)
                m.bar(a - UP * 0.06, b - UP * 0.06, 0.02, 0.10, CORRODED, 0, caps=False)
                m.bar(a - UP * 0.115, b - UP * 0.115, 0.11, 0.02, CORRODED, 0, caps=False)
    m.collide_box(vec(0, 0.06, RAILZ), X, UP, Z, vec(12.0, 0.06, 0.9))
    n = 900
    x, z = rng.uniform(-14, 13, n), rng.normal(0, 0.85, n)
    f = noise(np.stack([x * 0.22, 0 * x, z * 0.10], 1), 13)
    for i in range(n):
        if z[i] < -1.35:
            continue
        p = g3(x[i], RAILZ + z[i], -0.03)
        if p[1] < -0.9:
            continue
        k = int(np.clip((f[i] + 0.55) * 4.6, 0, 4))
        if rng.random() < 0.45:
            m.tuft(p, rng.uniform(0.4, 0.8))
        elif abs(z[i]) < 0.62:
            m.bloom(["daisy", "clover", "daisy", "thrift", "poppy"][k], p, rng.uniform(0.7, 1.0))
        else:
            m.bloom(["lupin", "poppy", "bluebell", "lupin", "daisy"][k], p, rng.uniform(0.7, 1.1))


def stop(m):
    """The buffers at the end of the line, with their red lamp: past them there is only the valley."""
    x = -11.6
    with m.steel():
        for s in (-0.5, 0.5):
            m.girder(vec(x, 0.2, RAILZ + s), vec(x, 1.25, RAILZ + s), 0.2, 0.14, IRON, 0, up=X)
            m.bar(vec(x + 1.3, 0.24, RAILZ + s), vec(x + 0.05, 1.0, RAILZ + s), 0.1, 0.12, IRON, 0)
            m.lathe(vec(x + 0.18, 1.02, RAILZ + s * 1.1), [(0.07, 0.0), (0.06, 0.2), (0.17, 0.22), (0.17, 0.26), (0.001, 0.29)], CAST, 0, 14, axis=X)
    with m.on("wood"):
        m.bar(vec(x + 0.06, 1.02, RAILZ - 1.05), vec(x + 0.06, 1.02, RAILZ + 1.05), 0.2, 0.34, TIMBER, wear=0.5)
    with m.steel():
        c = vec(x + 0.05, 1.19, RAILZ)
        m.lathe(c, [(0.09, 0), (0.10, 0.03), (0.075, 0.05), (0.08, 0.22), (0.11, 0.24), (0.05, 0.31), (0.001, 0.33)], PAINT, BRICKRED, 12)
        for s in (-1, 1):
            m.lathe(c + vec(0.06 * s, 0.14, 0), [(0.065, 0), (0.06, 0.03), (0.001, 0.04)], PAINT, BRICKRED, 12, axis=X * s)
        m.spot("stop_lamp", c + UP * 0.14)
    m.collide_box(vec(x + 0.1, 0.65, RAILZ), X, UP, Z, vec(0.25, 0.65, 1.0))


def platform(m):
    rng = m.rng
    with m.steel():
        P = np.array([[vec(x, FLOOR + 0.012 * np.sin(x * 1.3 + z * 2), z) for z in np.linspace(Z0, Z1 - 0.32, 4)] for x in np.linspace(X0, X1, 13)])
        m.skin(P, FLAGS, 0, flip=up_is_front(P), wear=0.4)
        for x in np.arange(X0, X1 - 0.1, 1.38):
            m.bar(vec(x + 0.01, FLOOR - 0.07 + rng.uniform(-0.015, 0.01), Z1 - 0.17), vec(x + 1.37, FLOOR - 0.07 + rng.uniform(-0.015, 0.01), Z1 - 0.17), 0.36, 0.2, PALE, 0, wear=rng.uniform(0.3, 0.9))
        m.stone(rect(X0, -0.9, X1, FLOOR - 0.12), vec(0, 0, Z1 - 0.04), X, UP, 0.3, DRYSTONE, back_face=False, solid=False)
        m.stone(rect(-X1, -0.9, -X0, FLOOR), vec(0, 0, Z0), -X, UP, 0.3, DRYSTONE, back_face=False, solid=False)
        for x, s in ((X0, -1), (X1, 1)):
            a, b = sorted((-Z0 * s, -Z1 * s))
            m.stone(rect(a, -0.9, b, FLOOR), vec(x, 0, 0), -Z * s, UP, 0.3, DRYSTONE, back_face=False, solid=False)
            p, q = vec(x, FLOOR, (Z0 + Z1) / 2), g3(x + s * 2.4, (Z0 + Z1) / 2, -0.05)
            m.slab(p, q, 2.2, 0.2, FLAGS, 0, wear=0.5)
    m.collide_box(vec((X0 + X1) / 2, FLOOR - 0.6, (Z0 + Z1) / 2), X, UP, Z, vec((X1 - X0) / 2, 0.6, (Z1 - Z0) / 2))
    lamp_post(m, vec(7.6, FLOOR, 6.5))
    m.spot("lamp_a", vec(7.6, FLOOR + 2.82, 6.5))
    lamp_post(m, vec(-6.4, FLOOR, 6.5))
    m.spot("lamp_b", vec(-6.4, FLOOR + 2.82, 6.5))
    bench(m, vec(5.2, FLOOR, 5.3))
    m.spot("bench", vec(5.2, FLOOR, 5.45))
    for o, s, d in ((vec(3.55, FLOOR + 0.22, 5.35), vec(0.8, 0.44, 0.5), 0.2), (vec(3.5, FLOOR + 0.55, 5.36), vec(0.56, 0.22, 0.38), 0.45)):
        with m.on("wood"):
            trunk(m, o, s, d)
    m.collide_box(vec(3.55, FLOOR + 0.33, 5.35), X, UP, Z, vec(0.4, 0.33, 0.25))
    for _ in range(110):
        p = vec(rng.uniform(X0, X1), FLOOR - 0.01, rng.choice([rng.uniform(Z1 - 0.5, Z1), rng.uniform(Z0, Z0 + 0.4), rng.uniform(Z0, Z1)]))
        if -3.6 < p[0] < 2.2 and p[2] < 5.6:
            continue
        m.tuft(p, rng.uniform(0.25, 0.5)) if rng.random() < 0.7 else m.bloom(["daisy", "clover", "fern", "sorrel"][rng.integers(4)], p, rng.uniform(0.5, 0.8))


def shelter(m):
    """A shelter of painted boards, open on the platform, with its roof, its clock and its one departure."""
    rng = m.rng
    x0, x1, zb, zf = -3.4, 1.8, Z0 + 0.12, Z0 + 1.75
    y0, wall, front = FLOOR, FLOOR + 2.35, FLOOR + 2.75
    with m.on("wood"):
        for x in (x0, (x0 + x1) / 2, x1):
            for z, h in ((zb, wall), (zf, front)):
                m.bar(vec(x, y0, z), vec(x, h, z), 0.13, 0.13, TIMBER, wear=rng.uniform(0, 1), caps=False)
            m.bar(vec(x, wall - 0.03, zb - 0.45), vec(x, front + 0.24, zf + 0.95), 0.10, 0.14, TIMBER, wear=rng.uniform(0, 1))
            m.rod(bezier(vec(x, front - 0.75, zf + 0.04), vec(x, front - 0.25, zf + 0.18), vec(x, front + 0.10, zf + 0.72), 5), 0.045, TIMBER, 0, 5)
        for z, h in ((zb, wall - 0.06), (zf, front - 0.03)):
            m.bar(vec(x0 - 0.3, h, z), vec(x1 + 0.3, h, z), 0.12, 0.14, TIMBER, wear=0.4)
        for k, x in enumerate(np.linspace(x0 + 0.3, x1 - 0.3, 3)):      # bench along the back wall
            m.bar(vec(x, y0 + 0.21, zb + 0.32), vec(x, y0 + 0.212, zb + 0.37), 0.36, 0.42, TIMBER, wear=0.4)
        for k in range(3):
            m.bar(vec(x0 + 0.1, y0 + 0.44, zb + 0.17 + 0.14 * k), vec(x1 - 1.5, y0 + 0.44, zb + 0.17 + 0.14 * k), 0.125, 0.035, BOARDS, wear=rng.uniform(0, 1))
    with m.steel():
        n = 26
        for i in range(n):                               # boards of the back wall, one is missing
            if i == 7:
                continue
            w = (x1 - x0) / n
            m.panel(vec(x0 + w * i + 0.004, y0 + 0.02, zb + 0.01), X, UP, w - 0.008, wall - y0 - 0.08, PWOOD, TEAL, 0.03, wear=float(rng.uniform(0.2, 0.7)), tops=True)
        for x, s in ((x0, 1), (x1, -1)):
            nn = 8
            for i in range(nn):
                w = (zf - zb) / nn
                z = zb + w * i
                top = wall + (front - wall) * (i + 0.5) / nn - 0.08
                if s > 0:
                    m.panel(vec(x, y0 + 0.02, z + w - 0.004), -Z, UP, w - 0.008, top - y0, PWOOD, CREAM, 0.03, wear=float(rng.uniform(0.2, 0.7)), tops=True)
                else:
                    m.panel(vec(x, y0 + 0.02, z + 0.004), Z, UP, w - 0.008, top - y0, PWOOD, CREAM, 0.03, wear=float(rng.uniform(0.2, 0.7)), tops=True)
        # Roof of zinc, with its lace board.
        a, b = zb - 0.55, zf + 1.05
        sl = (front - wall) / (zf - zb)
        top = lambda z: wall + 0.12 + (z - zb) * sl
        P = np.array([[vec(x, top(z) - 0.015 * np.sin((x - x0) * 1.2), z) for x in np.linspace(x0 - 0.45, x1 + 0.45, 12)] for z in np.linspace(a, b, 6)])
        m.skin(P, ZINC, 0, flip=up_is_front(P), wear=0.5, solid=True, split=False)
        Q = P - UP * 0.05
        m.skin(Q, BONE, 0, flip=not up_is_front(Q), wear=0.4, split=False)
        for x in np.linspace(x0 - 0.45, x1 + 0.45, 12):
            m.bar(vec(x, top(a) + 0.02, a), vec(x, top(b) + 0.02, b), 0.03, 0.035, ZINC, 0, caps=False)
        xs = np.linspace(x0 - 0.45, x1 + 0.45, 19)
        for i in range(18):
            if rng.random() < 0.12:
                continue
            w = xs[1] - xs[0]
            pts = [(0, 0), (w, 0), (w, -0.10), *[(w / 2 + w * 0.42 * np.cos(q), -0.12 - 0.13 * np.sin(q)) for q in np.linspace(0, np.pi, 6)], (0, -0.10)]
            m.cut(Polygon(pts).buffer(0), vec(xs[i], top(b) + 0.0, b + 0.01), X, UP, 0.02, PWOOD, CREAM, back=PWOOD, solid=False)
        # Board of departures inside: only one, always the same.
        c = vec(0.75, y0 + 1.62, zb + 0.05)
        m.panel(c - X * 0.62 - UP * 0.36, X, UP, 1.24, 0.72, PWOOD, NAVY, 0.03, wear=0.2, tops=True)
        with m.fine():
            lettering(m, "DÉPARTS", c + UP * 0.21 + Z * 0.012, X, UP, 0.14, CREAM, t=0.002)
            lettering(m, "LE SUIVANT", c - UP * 0.02 + Z * 0.012, X, UP, 0.10, OCHRE, t=0.002)
            lettering(m, "EST LE BON", c - UP * 0.20 + Z * 0.012, X, UP, 0.10, OCHRE, t=0.002)
        # Hook with the lamp of the station master, and his cap.
        c = vec(1.35, y0 + 1.72, zb + 0.07)
        m.rod([c + Z * -0.03, c + Z * 0.07, c + Z * 0.08 + UP * 0.05], 0.008, BRASS, 0, 4)
        m.lathe(c + Z * 0.07 - UP * 0.05, [(0.13, 0.0), (0.125, 0.05), (0.14, 0.09), (0.12, 0.12), (0.001, 0.125)], PAINT, NAVY, 16)
        m.lathe(c + Z * 0.07 - UP * 0.045, [(0.133, 0.0), (0.131, 0.03)], BRASS, 0, 16)
        c = vec(-0.8, front - 0.28, zf + 0.42)           # hanging lamp of the shelter
        m.rod([c, vec(c[0], front + 0.10, c[2])], 0.008, BRASS, 0, 4)
        m.lathe(c - UP * 0.02, [(0.2, 0.0), (0.12, 0.08), (0.04, 0.12), (0.02, 0.16)], PAINT, TEAL, 14)
        m.lathe(c - UP * 0.09, [(0.001, 0), (0.04, 0.02), (0.05, 0.07), (0.02, 0.12)], PAINT, CREAM, 10)
        m.spot("hall", c - UP * 0.12)
        # Clock hung under the eave, seen from both ends.
        c = vec(1.35, front - 0.22, zf + 0.62)
        m.rod([c + UP * 0.28, c + UP * 0.45], 0.012, PAINT, TEAL, 5)
        for s in (-1, 1):
            m.lathe(c + X * s * 0.02, [(0.25, 0.0), (0.26, 0.06), (0.225, 0.08), (0.215, 0.06), (0.001, 0.06)], PAINT, TEAL, 20, axis=X * s)
            m.lathe(c + X * s * 0.045, [(0.212, 0.0), (0.212, 0.038), (0.001, 0.038)], PAINT, WHITE, 20, axis=X * s)
            m.spot("clock_%s" % ("a" if s > 0 else "b"), c + X * s * 0.093)
            for k in range(12):
                d = Z * np.sin(k * TAU / 12) + UP * np.cos(k * TAU / 12)
                m.bar(c + X * s * 0.087 + d * 0.165, c + X * s * 0.087 + d * 0.195, 0.015, 0.006, PAINT, BLACK, up=X * s)
    m.collide_box(vec((x0 + x1) / 2, y0 + 1.15, zb), X, UP, Z, vec((x1 - x0) / 2, 1.15, 0.05))
    for x in (x0, x1):
        m.collide_box(vec(x, y0 + 1.2, (zb + zf) / 2), X, UP, Z, vec(0.06, 1.2, (zf - zb) / 2))
    m.collide_box(vec((x0 + x1) / 2 - 0.75, y0 + 0.23, zb + 0.3), X, UP, Z, vec((x1 - x0) / 2 - 0.8, 0.23, 0.22))
    m.curtain(vec(-2.9, wall + 0.1, zb - 0.5), -Z, 1.6, 1.6)
    m.fringe(vec(x0, top(b) - 0.1, b), vec(x1, top(b) - 0.1, b), Z, 0.5, 0.9, 0.55)
    m.leaves(vec(x0 - 0.05, y0 + 1.0, (zb + zf) / 2), -X, Z, 0.8, 1.0)
    for _ in range(46):
        x, z = rng.uniform(x0 - 0.3, x1 + 0.3), rng.uniform(a, b - 0.3)
        if noise(np.array([[x * 0.6, 0, z * 0.6]]), 17)[0] > -0.05:
            m.tuft(vec(x, top(z), z), rng.uniform(0.2, 0.4)) if rng.random() < 0.75 else m.bloom("daisy", vec(x, top(z), z), 0.6)


def bell(m):
    """The departure bell under its little roof, with a worn rope. The bell itself swings (haut_val_cloche)."""
    c = vec(-7.7, FLOOR, 5.1)
    with m.on("wood"):
        m.bar(c, c + UP * 2.15, 0.13, 0.13, TIMBER, wear=0.6)
        m.bar(c + UP * 2.02 - X * 0.2, c + UP * 2.02 + X * 0.72, 0.09, 0.11, TIMBER, wear=0.3)
        m.rod([c + UP * 1.55, c + UP * 1.96 + X * 0.42], 0.035, TIMBER, 0, 5)
    with m.steel():
        for s in (-1, 1):
            m.panel(c + vec(0.25 - 0.55 * s, 2.14, 0.30 * s), X * s, unit(UP * 0.62 - Z * s), 1.1, 0.36, SLATES, 0, 0.03, wear=0.5, tops=True)
        m.panel(c + vec(-0.17, 1.22, 0.075), X, UP, 0.34, 0.44, PWOOD, NAVY, 0.02, wear=0.3, tops=True)      # the plate to read
        with m.fine():
            for k, t in enumerate(("AUX", "VOYAGEURS")):
                lettering(m, t, c + vec(0.0, 1.57 - 0.075 * k, 0.082), X, UP, 0.045, CREAM, t=0.002)
            for k in range(6):
                w = 0.13 - 0.03 * (k % 3 == 2)
                m.bar(c + vec(-w, 1.43 - 0.033 * k, 0.083), c + vec(w, 1.43 - 0.033 * k, 0.083), 0.004, 0.009, PAINT, CREAM, up=Z, caps=False)
    m.spot("bell", c + vec(0.52, 1.96, 0))
    m.spot("plaque", c + vec(0, 1.44, 0.08))
    m.collide_box(c + UP * 1.1, X, UP, Z, vec(0.08, 1.1, 0.08))


def signal(m):
    """Mast at the front end: its arm says that the line is clear."""
    c = vec(9.9, ground(9.9, 6.2) - 0.1, 6.2)
    H = 7.2
    with m.steel():
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            m.bar(c + vec(0.22 * sx, 0, 0.22 * sz), c + vec(0.09 * sx, H, 0.09 * sz), 0.05, 0.05, PAINT, CREAM, caps=False)
        for k in range(12):
            t0, t1 = k / 12, (k + 1) / 12
            r0, r1 = 0.22 - 0.13 * t0, 0.22 - 0.13 * t1
            for q in range(4):
                e = [vec(-1, 0, -1), vec(1, 0, -1), vec(1, 0, 1), vec(-1, 0, 1)]
                a, b = e[q], e[(q + 1) % 4]
                m.bar(c + a * r0 + UP * H * t0, c + b * r1 + UP * H * t1, 0.02, 0.028, PAINT, CREAM, caps=False)
        m.lathe(c + UP * H, [(0.16, 0), (0.16, 0.05), (0.06, 0.12), (0.03, 0.4), (0.06, 0.46), (0.001, 0.56)], PAINT, BRICKRED, 12)
        p = c + UP * (H - 0.55) + X * 0.16               # the arm, lifted: line clear
        d = unit(vec(0, 0.62, 1.0))
        m.bar(p, p + d * 1.5, 0.03, 0.24, PAINT, BRICKRED, up=unit(np.cross(d, X)), wear=0.4)
        m.bar(p + d * 1.12 + X * 0.002, p + d * 1.27 + X * 0.002, 0.034, 0.242, PAINT, CREAM, up=unit(np.cross(d, X)), wear=0.4)
        q = c + UP * (H - 1.05) + vec(0.1, 0, 0.26)
        m.lathe(q, [(0.09, 0), (0.10, 0.03), (0.08, 0.05), (0.085, 0.22), (0.12, 0.24), (0.05, 0.32), (0.001, 0.34)], PAINT, BLACK, 12)
        m.lathe(q + vec(0.07, 0.14, 0), [(0.07, 0), (0.065, 0.03), (0.001, 0.045)], PAINT, TEAL, 12, axis=X)
        m.rod([c + vec(0.16, H - 1.05, 0), q], 0.015, IRON, 0, 4)
        m.spot("signal", q + UP * 0.14)
        for k in range(18):
            y = 0.4 + 0.35 * k
            r = 0.22 - 0.13 * y / H
            m.rod([c + vec(-r, y, -r), c + vec(-r, y, r)], 0.012, IRON, 0, 4)
    m.collide_box(c + UP * H / 2, X, UP, Z, vec(0.2, H / 2, 0.2))
    m.anchor(c + UP * (H + 0.6))


def names(m):
    """Enamel board with the name of the halt, read from the valley side."""
    for x, z_ in ((-5.2, Z0 + 0.25), (8.2, Z0 + 0.35)):
        c = vec(x, FLOOR, z_)
        with m.on("wood"):
            for s in (-0.85, 0.85):
                m.bar(c + X * s, c + X * s + UP * 2.1, 0.09, 0.09, TIMBER, wear=0.5)
        with m.steel():
            m.panel(c + vec(-1.05, 1.5, 0.05), X, UP, 2.1, 0.46, PWOOD, NAVY, 0.03, wear=0.35, tops=True)
            m.panel(c + vec(1.05, 1.5, -0.05), -X, UP, 2.1, 0.46, PWOOD, NAVY, 0.03, wear=0.35, tops=True)
            for z, U in ((0.053, X), (-0.053, -X)):
                lettering(m, "HAUT VAL", c + vec(0, 1.73, z), U, UP, 0.27, CREAM, t=0.004)
                w0, w1 = compose("HAUT", 0.16, 0.5)[1], compose("HAUT VAL", 0.16, 0.5)[1]
                h = c + vec(0, 1.73, z) + U * (w0 + 0.33 - w1 / 2) * 0.27       # the hyphen
                m.bar(h - U * 0.045, h + U * 0.045, 0.006, 0.035, PWOOD, CREAM, up=UP, caps=False)
                for y in (1.53, 1.93):
                    m.bar(c + vec(-1.0, y, z), c + vec(1.0, y, z), 0.004, 0.018, PAINT, CREAM, up=Z, caps=False)
        m.collide_box(c + UP * 1.05, X, UP, Z, vec(0.95, 1.05, 0.05))


def halte(out):
    m = Works(311)
    line(m)
    stop(m)
    platform(m)
    shelter(m)
    bell(m)
    signal(m)
    names(m)
    m.finish(out, "haut_val", rays=32, ground=True, cell=0, reach=3.0)


def cloche(out):
    """The bell, hung by its crown at the origin."""
    m = Works(312)
    with m.steel():
        m.lathe(vec(0, -0.34, 0), [(0.165, 0.0), (0.158, 0.02), (0.128, 0.06), (0.108, 0.14), (0.10, 0.22), (0.075, 0.27), (0.03, 0.29), (0.03, 0.34), (0.001, 0.345)], BRASS, 0, 22)
        m.lathe(vec(0, -0.34, 0), [(0.03, 0.26), (0.09, 0.22), (0.10, 0.14), (0.12, 0.06), (0.150, 0.02), (0.165, 0.0)], BRASS, 0, 22)
    m.finish(out, "haut_val_cloche", rays=16, ground=False, cell=0, reach=1.0)


def battant(out):
    """Clapper and its rope."""
    m = Works(313)
    with m.steel():
        m.rod([vec(0, -0.08, 0), vec(0, -0.33, 0)], 0.009, IRON, 0, 5)
        m.lathe(vec(0, -0.385, 0), [(0.001, 0), (0.026, 0.015), (0.03, 0.035), (0.012, 0.07)], CAST, 0, 10)
    with m.on("wood"):
        m.rod([vec(0, -0.38, 0), vec(0.01, -0.6, 0.004), vec(0, -0.86, 0)], 0.011, CANVAS, 0, 5)
        m.rod([vec(0, -0.84, 0), vec(0, -0.93, 0)], 0.021, CANVAS, 0, 6)
    m.finish(out, "haut_val_battant", rays=8, ground=False, cell=0, reach=1.0)


MODELS = {"haut_val": halte, "haut_val_cloche": cloche, "haut_val_battant": battant}

if __name__ == "__main__":
    run(MODELS)
