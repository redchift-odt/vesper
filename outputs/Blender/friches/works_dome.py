"""La Coupole: an observatory on the edge of the high moor, its split copper dome, its brass telescope.

    python works_dome.py <raw folder> [name ...]          then sites/works/bake.gd
"""
import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from ruinlib import ASHLAR, CONCRETE, PLANKS, RENDER, SECTION
from works_lib import *
from works_moor import round_arch, voussoirs
from works_port import WOOD, board

RD = 8.2                    # dome
RW = 8.0                    # drum
BASE = 7.0                  # level of the gallery, foot of the dome
NORTH = -np.pi / 2          # azimuths run from +x (east) towards +z (south)
SLIT = 1.15                 # half width of the opening
EXIT = np.radians(200)      # door from the stair to the gallery


def on_dome(th, az, r=RD):
    th, az = np.asarray(th, float), np.asarray(az, float)
    return np.stack(np.broadcast_arrays(np.cos(th) * np.cos(az) * r, BASE + 0.15 + np.sin(th) * r, np.cos(th) * np.sin(az) * r), -1)


def standing(th, az):
    """What is left of the copper: the slit to the north, a torn quarter to the north-east, the exit."""
    p = on_dome(th, az, 1.0)
    x, z = p[..., 0] * RD, p[..., 2] * RD
    slit = (np.abs(x) < SLIT) & (z < 0) & (th > np.radians(9)) & (th < np.radians(80))
    n = noise(on_dome(th, az, 2.6).reshape(-1, 3), 21).reshape(np.shape(th))
    y = np.sin(th)
    tear = ((az - np.radians(-38) + np.pi) % TAU - np.pi) ** 2 / 0.34 + (y - 0.42) ** 2 / 0.17 + n * 0.75 < 1
    off = np.abs((az - EXIT + np.pi) % TAU - np.pi) * RD * np.cos(th)
    exit_ = (off < 0.62) & (y * RD < 2.05)
    return ~(slit | tear | exit_)


def dome(m):
    nt, na = 27, 144
    th, az = np.linspace(0, np.radians(88), nt + 1), np.linspace(0, TAU, na + 1)
    T, A = np.meshgrid(th, az, indexing="ij")
    tm, am = np.meshgrid((th[1:] + th[:-1]) / 2, (az[1:] + az[:-1]) / 2, indexing="ij")
    keep = standing(tm, am)
    P = on_dome(T, A)
    P = P + (P - vec(0, BASE + 0.15, 0)) * (noise(P.reshape(-1, 3) * 0.9, 3).reshape(T.shape) * 0.006)[..., None]
    P[:, -1] = P[:, 0]
    uv = np.stack([A * RD * 0.6, T * RD], -1)
    m.skin(P, COPPER, 0, uv=uv, back=(PAINT, NAVY), keep=keep, solid=True, wear=0.4, close=True)
    # Meridians: standing seams outside, iron ribs inside that go on where the copper is gone.
    for k in range(24):
        a = TAU * (k + 0.5) / 24
        t = np.linspace(0, np.radians(84), 20)
        inner = on_dome(t, 0 * t + a, RD - 0.13)
        x = np.abs(np.cos(t) * np.cos(a) * RD) < SLIT + 0.1
        cut_ = x & (np.sin(a) < 0) & (t > np.radians(9)) & (t < np.radians(80))
        for i in range(len(t) - 1):
            if not (cut_[i] or cut_[i + 1]):
                n = unit(inner[i] - vec(0, BASE, 0))
                m.bar(inner[i], inner[i + 1], 0.1, 0.16, IRON, 0, up=n, caps=False)
                if standing(np.array((t[i] + t[i + 1]) / 2), np.array(a)):
                    p, q = on_dome(t[i], a, RD + 0.02), on_dome(t[i + 1], a, RD + 0.02)
                    m.bar(p, q, 0.05, 0.07, COPPER, 0, up=n, caps=False, wear=0.6)
    for y in (22, 45, 66):
        a = np.linspace(0, TAU, 49)
        ringp = on_dome(np.radians(y), a, RD - 0.13)
        for i in range(48):
            mid = (ringp[i] + ringp[i + 1]) / 2
            if abs(mid[0]) > SLIT + 0.1 or mid[2] > 0:
                m.bar(ringp[i], ringp[i + 1], 0.09, 0.12, IRON, 0, up=unit(mid - vec(0, BASE, 0)), caps=False)
    # Edges of the slit, and the shutter slid aside to the west.
    t = np.linspace(np.radians(8), np.radians(81), 18)
    for s in (-1, 1):
        x = s * (SLIT + 0.06)
        rr = np.sqrt((RD + 0.06) ** 2 - x * x)
        e = np.stack([0 * t + x, BASE + 0.15 + np.sin(t) * rr, -np.cos(t) * rr], 1)
        for a, b in zip(e[:-1], e[1:]):
            m.bar(a, b, 0.2, 0.34, COPPER, 0, up=unit(a - vec(0, BASE, 0)), caps=False, wear=0.7)
    for y, w in ((8, 0.3), (81, 0.3)):
        q = np.radians(y)
        m.bar(vec(-SLIT - 0.1, BASE + 0.15 + np.sin(q) * RD, -np.cos(q) * RD), vec(SLIT + 0.1, BASE + 0.15 + np.sin(q) * RD, -np.cos(q) * RD), w, 0.34, COPPER, 0, up=vec(0, np.sin(q), -np.cos(q)))
    u = np.linspace(-SLIT - 0.15, SLIT + 0.15, 7) - 2.55
    rr = np.sqrt((RD + 0.26) ** 2 - u[None] ** 2)
    t = np.linspace(np.radians(12), np.radians(74), 18)[:, None]
    S = np.stack([np.broadcast_to(u, (18, 7)), BASE + 0.15 + np.sin(t) * rr, -np.cos(t) * rr], -1)
    m.skin(S, COPPER, 0, back=(CORRODED, 0), wear=0.5, flip=bool(np.cross(S[1, 0] - S[0, 0], S[0, 1] - S[0, 0]) @ (S[0, 0] - vec(0, BASE, 0)) < 0))
    # Ring rail on which the dome used to turn.
    m.lathe(vec(0, BASE, 0), [(RD - 0.45, 0.0), (RD + 0.12, 0.0), (RD + 0.12, 0.2), (RD - 0.45, 0.2)], CAST, 0, 64)
    # Painted sky: brass stars, the lines of a few constellations of its own.
    rng = np.random.default_rng(12)
    with m.steel(110):
        pts = []
        for _ in range(170):
            a, th_ = rng.uniform(0, TAU), np.arcsin(rng.uniform(0.12, 0.97))
            if not standing(np.array(th_), np.array(a)):
                continue
            p = on_dome(th_, a, RD - 0.03)
            n = unit(vec(0, BASE, 0) - p)
            r = 0.035 + 0.07 * rng.random() ** 3
            x = unit(np.cross(n, UP))
            for q in range(2):
                R_ = rot(n, q * np.pi / 4)
                m.box(p, (r * 1.5, r * 1.5, 0.012), BRASS, 0, x=R_ @ x, y=np.cross(n, R_ @ x))
            pts.append(p)
        pts = np.array(pts)
        for start in range(0, 60, 9):
            i = start
            for _ in range(5):
                d = np.linalg.norm(pts - pts[i], axis=1)
                near = np.argsort(d)[1:6]
                j = rng.choice(near)
                if d[j] < 3.0:
                    m.rod([pts[i], (pts[i] + pts[j]) / 2 * 1.0, pts[j]], 0.007, BRASS, 0, 3)
                i = j
    # The way to the top: a ladder that touches the dome, a landing, steps along a rib, a lantern.
    az = np.radians(128)                                     # south-west, in the evening light
    e = vec(np.cos(az), 0, np.sin(az))
    s = np.cross(UP, e)
    lean = np.radians(20)
    foot = e * ((RD + 0.16) / np.cos(lean)) + UP * (BASE + 0.15)
    head = foot + unit(UP * np.cos(lean) - e * np.sin(lean)) * 6.0
    m.ladder(foot, head, unit(e * np.cos(lean) + UP * np.sin(lean)), 0.5, OCHRE, cage=False)
    y0 = head[1] + 0.02
    r0 = head @ e
    m.box(e * (r0 - 0.62) + UP * (y0 - 0.04), (1.15, 0.06, 1.3), GRATE, 0, x=e, solid=True)
    for k in (-1, 1):
        m.bar(e * (r0 - 0.1) + s * k * 0.6 + UP * (y0 - 0.06), on_dome(np.radians(35), az, RD) + s * k * 0.6, 0.06, 0.08, IRON, 0, caps=False)
    n = 0
    y = y0
    while y < BASE + 0.15 + RD - 0.25:
        y += 0.24
        r = np.sqrt(max(RD ** 2 - (y - BASE - 0.15) ** 2, 0))
        m.box(e * (r + 0.05) + UP * (y - 0.05), (0.6, 0.1, 1.0), GRATE, 0, x=e, solid=True, wear=0.4)
        n += 1
    top = BASE + 0.15 + RD
    m.lathe(vec(0, top - 0.35, 0), [(1.7, 0), (1.7, 0.42), (0.01, 0.42)], COPPER, 0, 24)
    m.collide_ring(vec(0, top - 0.35, 0), 1.7, 0.42, 16, lid=0.0)
    q0 = np.arctan2(e[2], e[0])
    m.gallery(vec(0, top + 0.07, 0), 0.3, 1.4, 0, 16, OCHRE, gaps=((q0, 0.6),), brackets=0, layer=GRATE)
    m.lathe(vec(0, top + 0.07, 0), [(0.3, 0), (0.24, 0.3), (0.1, 0.5), (0.08, 2.2), (0.22, 2.35), (0.001, 2.75)], BRASS, 0, 14)
    m.anchor(vec(0, top + 2.6, 0))
    m.spot("vista", e * 1.0 + UP * (top + 0.12))


def telescope(m, c):
    """Great refractor on its pier, looking north through the slit."""
    c = np.asarray(c, float)
    alt = np.radians(38)
    d = vec(0, np.sin(alt), -np.cos(alt))
    s = X
    n = np.cross(s, d)
    m.lathe(vec(c[0], 0, c[2]), [(1.25, 0.0), (1.25, 0.25), (1.0, 0.4), (0.82, 2.7), (1.0, 2.85), (1.0, 3.05), (0.001, 3.05)], PALE, 0, 24)
    m.collide_ring(vec(c[0], 0, c[2]), 1.1, 3.05, 12, lid=0.0)
    m.bar(vec(c[0], 3.0, c[2] + 0.2), c - n * 0.1 - s * 0.1, 0.55, 0.6, CAST, SAGE, up=Z, wear=0.4)
    m.lathe(c - s * 1.45, [(0.001, 0), (0.42, 0), (0.42, 0.22), (0.16, 0.26), (0.16, 1.1), (0.4, 1.15), (0.4, 1.32)], CAST, SAGE, 20, axis=s)      # declination axis and its weights
    m.gear(c - s * 0.55, s, 0.62, 0.07, 72, BRASS, spokes=5)
    o = c + s * 0.42
    P = lambda u, r=0.0, a=0.0: o + d * u + (s * np.cos(a) + n * np.sin(a)) * r
    m.lathe(P(-3.3), [(0.17, 0), (0.17, 0.35), (0.28, 0.42), (0.34, 0.9), (0.36, 3.0), (0.4, 3.05), (0.4, 3.75), (0.37, 3.8), (0.34, 7.6), (0.42, 7.7), (0.45, 7.85), (0.45, 9.0), (0.41, 9.0), (0.41, 8.2), (0.001, 8.2)], BRASS, 0, 30, axis=d)
    for u in (-2.4, -0.4, 0.62, 2.4, 4.2):
        m.lathe(P(u), [(0.36, -0.04), (0.405, -0.03), (0.405, 0.03), (0.36, 0.04)], CAST, 0, 30, axis=d)
    m.lathe(P(-3.75), [(0.001, 0), (0.06, 0.0), (0.075, 0.03), (0.06, 0.14), (0.11, 0.2), (0.11, 0.46)], CAST, 0, 16, axis=d)
    m.lathe(P(-3.2, 0.5, 1.9), [(0.03, 0), (0.05, 0.2), (0.07, 0.3), (0.07, 1.7), (0.1, 1.75), (0.1, 1.95)], BRASS, 0, 14, axis=d)                # finder
    for a in (0.6, 2.4, 4.0):
        m.wheel(P(-2.7, 0.44, a), d, 0.16, 0.03, 4, BRASS, 0, rim=0.025, hub=0.04, spoke=0.02, sides=16)
        m.rod([P(-2.7, 0.44, a), P(-0.4, 0.44, a)], 0.014, BRASS, 0, 5)
    m.wheel(P(-2.0, 0.0), d, 0.72, 0.05, 6, BRASS, 0, rim=0.04, hub=0.36, spoke=0.03, sides=30)
    for k in range(3):
        a, b = P(-3.0 + 2.8 * k, 0.4), P(-3.0 + 2.8 * (k + 1), 0.4)
        m.collide_box((a + b) / 2 - s * 0.4, s, n, d, vec(0.36, 0.36, 1.4))
    m.anchor(P(5.0, 0.5, np.pi / 2))
    return P(-3.75)


def observing_steps(m, eye):
    """Rolling steps under the eyepiece."""
    x0, y, z0 = eye[0], eye[1] - 1.55, eye[2] + 0.35
    with m.on("wall"):
        m.box(vec(x0, y - 0.04, z0), (1.5, 0.07, 1.1), PLANKS, WOOD[BROWN], solid=True)
        n = max(1, int(y / 0.26))
        for k in range(n):
            m.box(vec(x0, y * (k + 0.5) / (n + 0.5) - 0.02, z0 + 0.6 + (n - k) * 0.28), (1.1, 0.05, 0.3), PLANKS, WOOD[BROWN], solid=True, wear=0.8)
        for sx in (-1, 1):
            for z in (-0.45, 0.45):
                m.bar(vec(x0 + sx * 0.68, 0.12, z0 + z), vec(x0 + sx * 0.68, y, z0 + z), 0.08, 0.08, PLANKS, WOOD[BROWN], up=X)
            m.bar(vec(x0 + sx * 0.6, 0.1, z0 + 0.6 + n * 0.28 + 0.1), vec(x0 + sx * 0.6, y, z0 + 0.5), 0.05, 0.16, PLANKS, WOOD[BROWN], up=UP)
    m.rail([vec(x0 - 0.7, y, z0 + 0.5), vec(x0 - 0.7, y, z0 - 0.5), vec(x0 + 0.7, y, z0 - 0.5), vec(x0 + 0.7, y, z0 + 0.5)], tint=OCHRE, broken=0, h=0.9)
    for sx in (-1, 1):
        for z in (-0.45, 0.45):
            m.wheel(vec(x0 + sx * 0.78, 0.13, z0 + z), X, 0.13, 0.05, 0, CAST, 0, rim=0.04, hub=0.1, sides=14)


def chart(m, c, inward, w, h, seed):
    """Map of the sky on the wall: brass circles, stars and threads on night blue."""
    c, N = np.asarray(c, float), unit(inward)
    U = np.cross(UP, N)
    rng = np.random.default_rng(seed)
    at = lambda u, v, d=0.0: c + U * u + UP * v + N * d
    m.panel(at(-w / 2, -h / 2, 0.05), U, UP, w, h, PAINT, NAVY, 0.05, tops=True)
    r = min(w, h) * 0.45
    for q in (1.0, 0.68, 0.36):
        a = np.linspace(0, TAU, 41)
        m.rod([at(np.cos(t) * r * q, np.sin(t) * r * q, 0.06) for t in a], 0.012 if q == 1.0 else 0.007, BRASS, 0, 4)
    for k in range(12):
        a = TAU * k / 12
        m.rod([at(np.cos(a) * r * 0.36, np.sin(a) * r * 0.36, 0.06), at(np.cos(a) * r, np.sin(a) * r, 0.06)], 0.005, BRASS, 0, 3)
    pts = []
    for _ in range(46):
        a, q = rng.uniform(0, TAU), np.sqrt(rng.random()) * r * 0.96
        s = 0.012 + 0.03 * rng.random() ** 3
        p = at(np.cos(a) * q, np.sin(a) * q, 0.065)
        m.box(p, (s, s, 0.012), BRASS, 0, x=rot(N, np.pi / 4) @ U, y=np.cross(N, rot(N, np.pi / 4) @ U))
        pts.append(p)
    pts = np.array(pts)
    for start in (0, 12, 24, 36):
        i = start
        for _ in range(4):
            j = rng.choice(np.argsort(np.linalg.norm(pts - pts[i], axis=1))[1:4])
            m.rod([pts[i], pts[j]], 0.004, BRASS, 0, 3)
            i = j
    for s in (-1, 1):
        m.bar(at(-w / 2 - 0.05, s * (h / 2 + 0.03), 0.05), at(w / 2 + 0.05, s * (h / 2 + 0.03), 0.05), 0.09, 0.08, BRASS, 0, up=UP)
        m.bar(at(s * (w / 2 + 0.03), -h / 2, 0.05), at(s * (w / 2 + 0.03), h / 2, 0.05), 0.09, 0.08, BRASS, 0, up=U)


def armillary(m, c, r):
    """Armillary sphere on its stone, facing the mountains."""
    c = np.asarray(c, float)
    m.lathe(c, [(1.5, -0.6), (1.5, 0.18), (1.2, 0.22), (1.2, 0.42), (0.55, 0.5), (0.4, 0.8), (0.36, 1.5), (0.6, 1.62), (0.6, 1.74), (0.001, 1.74)], PALE, 0, 24)
    m.collide_ring(c, 1.2, 0.42, 14, lid=0.0)
    m.collide_ring(c, 0.45, 1.7, 10, lid=0.0)
    o = c + UP * (1.95 + r)
    polar = unit(vec(0, np.sin(0.8), -np.cos(0.8)))
    a = np.linspace(0, TAU, 49)

    def hoop(axis, q, w, t, off=0.0):
        m.lathe(o + axis * (off - w / 2), [(q - t, 0), (q, 0), (q, w), (q - t, w), (q - t, 0)], BRASS, 0, 48, axis=axis)
    hoop(X, r, 0.09, 0.05)
    hoop(UP, r * 1.04, 0.09, 0.05)
    hoop(polar, r * 0.95, 0.07, 0.04)
    for k in (-1, 1):
        hoop(polar, r * 0.95 * np.cos(0.41), 0.05, 0.03, k * r * 0.95 * np.sin(0.41))
    x = unit(np.cross(polar, X))
    for k in range(3):
        hoop(X * np.cos(k * np.pi / 3 + 0.3) + x * np.sin(k * np.pi / 3 + 0.3), r * 0.95, 0.045, 0.03)
    hoop(rot(X, 0.41) @ polar, r * 0.88, 0.16, 0.02)
    m.pipe([o - polar * r * 1.12, o + polar * r * 1.12], 0.025, BRASS, 0, 8)
    m.lathe(o - UP * 0.16, [(0.001, 0), (0.11, 0.05), (0.16, 0.16), (0.11, 0.27), (0.001, 0.32)], BRASS, 0, 16)
    for k in range(4):
        q = TAU * (k + 0.5) / 4
        e = vec(np.cos(q), 0, np.sin(q))
        m.rod(bezier(c + UP * 1.7 + e * 0.3, c + UP * (1.9 + r * 0.3) + e * r * 0.9, o + e * r * 1.02, 8), 0.035, BRASS, 0, 6)


def coupole(out):
    b = Hall(121)
    m = b.m
    rng = m.rng
    door = around(270, RW)                                  # to the south
    passage = around(354, RW)                               # to the library
    wins = [around(a, RW) for a in (30, 58, 122, 160, 202)]
    with m.on("wall"):
        holes = [round_arch(door, -0.02, 2.0, 3.3), round_arch(passage, -0.02, 1.3, 2.5), *[round_arch(u, 1.5, 1.35, 3.4) for u in wins]]
        m.shell(vec(0, 0, 0), RW, -1.4, BASE, 0.7, ASHLAR, holes=holes, metal=False, back=RENDER, back_tint=6, brk=SECTION, vs=np.arange(0, BASE, 2.3), bevel=0.03, step=0.7, sides=32)
        for v, p in ((0.0, [(RW, -1.4), (RW + 0.28, -1.4), (RW + 0.28, 0.7), (RW + 0.14, 0.85), (RW, 0.85)]), (0.0, [(RW, 5.7), (RW + 0.1, 5.75), (RW + 0.1, 5.95), (RW, 6.0)]),
                     (0.0, [(RW, 6.15), (RW + 0.3, 6.35), (RW + 0.36, 6.6), (RW + 1.45, 6.72), (RW + 1.55, 6.8), (RW + 1.55, BASE - 0.01), (RW - 0.75, BASE - 0.01)])):
            m.lathe(vec(0, v, 0), p, ASHLAR, 0, 64)
        for u in wins + [door]:                              # frames of the windows and of the door
            a = -u / RW
            e = vec(np.cos(a), 0, np.sin(a))
            U = np.cross(UP, e)
            f = Flat(e * (RW - 0.02), U)
            if u == door:
                with m.steel():
                    voussoirs(b, f, 0.0, 0.0, 2.0, 3.3, d=0.5, proud=0.16, n=13)
                continue
            with m.steel():
                voussoirs(b, f, 0.0, 1.5, 1.35, 3.4, d=0.34, proud=0.12, n=9)
            b.window(f, -0.64, 1.5, 0.64, 4.4, 0.3, cols=2, transom=True, frame=(PLANKS, WOOD[SAGE]))
        # Pilasters between the windows.
        for a in (44, 78, 102, 140, 181, 222, 250, 284, 316):
            q = np.radians(-a)
            e = vec(np.cos(q), 0, np.sin(q))
            m.box(e * (RW + 0.04) + UP * 3.4, (0.34, 5.2, 0.85), ASHLAR, 0, x=e, wear=0.4)
        for a in np.arange(0, 360, 7.5):                      # modillions under the gallery
            q = np.radians(a)
            e = vec(np.cos(q), 0, np.sin(q))
            m.bar(e * (RW + 0.2) + UP * 6.5, e * (RW + 1.2) + UP * 6.62, 0.2, 0.24, ASHLAR, 0, wear=0.5)
        m.plate(shapely.Point(0, 0).buffer(RW - 0.6, 12), vec(0, 0.05, 0), X, -Z, 0.3, CONCRETE)
        # The stair along the wall.
        n = 27
        for k in range(n):
            a = np.radians(118) + (EXIT - np.radians(118)) * (k + 0.5) / n
            e = vec(np.cos(a), 0, np.sin(a))
            y = 0.05 + (BASE + 0.1) * (k + 1) / n
            m.box(e * 6.62 + UP * (y - 0.14), (1.36, 0.28, 0.5), ASHLAR, 0, x=e, solid=True, wear=0.6)
        for a0, a1 in ((EXIT, EXIT + 0.17),):
            a = np.linspace(a0 - 0.02, a1, 4)
            m.plate(Polygon([(np.cos(t) * 5.94, -np.sin(t) * 5.94) for t in a] + [(np.cos(t) * 8.3, -np.sin(t) * 8.3) for t in a[::-1]]).buffer(0), vec(0, BASE + 0.16, 0), X, -Z, 0.3, ASHLAR)
    with m.steel():
        k = np.linspace(0, 1, 12)
        a = np.radians(118) + (EXIT + 0.17 - np.radians(118)) * k
        m.rail([vec(np.cos(t) * 5.98, 0.05 + (BASE + 0.1) * min(1.0, q * (EXIT + 0.17 - np.radians(118)) / (EXIT - np.radians(118))), np.sin(t) * 5.98) for t, q in zip(a, k)], tint=BLACK, broken=0.05)
        # Mosaic of the floor: compass rose let into the stone.
        for k in range(8):
            q = TAU * k / 8
            e, s = vec(np.cos(q), 0, np.sin(q)), vec(-np.sin(q), 0, np.cos(q))
            l = 5.2 if k % 2 == 0 else 3.4
            for g_, tint in ((1, NAVY), (-1, CREAM)):
                p = [e * 1.5 + UP * 0.056, e * 1.9 + s * g_ * 0.42 + UP * 0.056, e * l + UP * 0.056]
                tri = [[0, 1, 2]] if np.cross(p[1] - p[0], p[2] - p[0])[1] > 0 else [[0, 2, 1]]
                m.add(p, UP, [[x_[0], x_[2]] for x_ in p], PAINT, tri, 0.5, tint, tan=X)
        for r in (1.5, 5.4):
            m.lathe(vec(0, 0.05, 0), [(r - 0.05, 0.0), (r - 0.05, 0.012), (r + 0.05, 0.012), (r + 0.05, 0.0)], BRASS, 0, 48)
        # Outer gallery on the cornice.
        ladder_az, ivy_az = np.radians(128), np.radians(63)
        m.gallery(vec(0, 0, 0), RW + 0.1, 1.4, BASE, 40, OCHRE, gaps=((ivy_az, 0.8), (np.radians(8), 0.8)), layer=FLAGS, brackets=0)
        dome(m)
        eye = telescope(m, vec(-0.2, 4.5, 0.3))
        observing_steps(m, eye)
        for a, w, h in ((90, 2.6, 2.6), (315, 2.2, 3.0), (222, 2.0, 2.4)):
            q = np.radians(-a)
            e = vec(np.cos(q), 0, np.sin(q))
            chart(m, e * (RW - 0.86) + UP * 3.3, -e, w, h, int(abs(a)) + 5)
        # Copper that fell from the torn quarter, inside and outside.
        for x, z, l, yaw in ((3.6, -3.4, 1.8, 0.4), (4.6, -2.2, 1.3, 1.7), (9.8, -8.6, 2.0, 0.9), (11.4, -6.0, 1.4, 2.2)):
            u, v = np.meshgrid(np.linspace(-0.5, 0.5, 7), np.linspace(-0.5, 0.5, 7), indexing="ij")
            R_ = rot(UP, yaw)
            L = np.stack([u * l, 0.12 + 0.35 * (0.25 - v ** 2) * l + 0.08 * np.sin(u * 7 + v * 5), v * l * 0.8], -1) @ R_.T
            m.skin(L + vec(x, 0.05, z), COPPER, 0, back=(PAINT, NAVY), flip=True, solid=True, every=(3, 3), wear=0.7)
    # The library: a low wing to the east with a terrace on its roof.
    x0, z0, x1, z1, H = 6.85, -2.6, 16.6, 3.9, 4.0
    with m.on("wall"):
        for key, (f, w) in sides(x0, z0, x1, z1).items():
            if key == "w":
                continue
            poly = rect(0, -1.4, w, H)
            hs = {"s": [round_arch(3.0, 0.8, 1.2, 2.3), round_arch(5.1, 0.0, 1.3, 2.7), round_arch(7.0, 0.8, 1.2, 2.3)], "n": [round_arch(3.2, 0.8, 1.2, 2.3), round_arch(6.2, 0.8, 1.2, 2.3)], "e": [round_arch(w / 2, 0.8, 1.6, 2.5)]}[key]
            for h in hs:
                poly = poly.difference(h)
            m.plate(poly, f.O, f.U, UP, 0.5, RENDER, back=RENDER, tint=6, back_tint=1, brk=SECTION, bevel=0.03)
            for h in hs:
                u0, v0, u1, v1 = h.bounds
                with m.steel():
                    voussoirs(b, f, (u0 + u1) / 2, v0, u1 - u0, v1 - v0, d=0.28, proud=0.08, n=9)
                if v0 > 0.4:
                    b.window(f, u0, v0, u1, v1 - 0.25, 0.22, cols=2, transom=True, frame=(PLANKS, WOOD[SAGE]))
            m.plate(rect(-0.08, H - 0.12, w + 0.08, H + 0.2), f.at(0, 0, -0.08), f.U, UP, 0.58, ASHLAR)
            m.plate(rect(-0.1, -1.4, w + 0.1, 0.5), f.at(0, 0, -0.1), f.U, UP, 0.2, ASHLAR)
        m.plate(rect(x0 + 0.2, -z1 + 0.2, x1 - 0.2, -z0 - 0.2), vec(0, 0.05, 0), X, -Z, 0.3, PLANKS, us=np.arange(x0 + 1, x1, 1.0))
        m.plate(rect(x0 + 0.45, -z1 + 0.1, x1 - 0.1, -z0 - 0.1), vec(0, H, 0), X, -Z, 0.25, CONCRETE, back=RENDER, back_tint=6, us=np.arange(x0 + 3, x1, 3.0))
    # Small dome of the meridian instrument, to the west.
    o = vec(-14.2, 0, -5.0)
    with m.on("wall"):
        m.shell(o, 2.5, -1.4, 2.9, 0.4, ASHLAR, holes=[round_arch(around(300, 2.5), 0.0, 1.0, 2.1), soft(around(180, 2.5) - 0.4, 1.2, around(180, 2.5) + 0.4, 2.2)], metal=False, back=RENDER, brk=SECTION, sides=16)
        m.lathe(o + UP * 2.9, [(2.5, -0.25), (2.78, -0.15), (2.78, 0.0), (2.2, 0.0)], ASHLAR, 0, 32)
        m.plate(shapely.affinity.translate(shapely.Point(0, 0).buffer(2.2, 8), o[0], -o[2]), vec(0, 0.05, 0), X, -Z, 0.3, CONCRETE)
    with m.steel():
        t = np.linspace(0, np.pi / 2, 9)
        m.lathe(o + UP * 2.9, [(2.6 * np.cos(q), 2.6 * np.sin(q)) for q in t[:-1]] + [(0.3, 2.62), (0.24, 2.9), (0.001, 3.2)], COPPER, 0, 32)
        m.collide_ring(o + UP * 2.9, 2.6, 1.7, 14, lid=0.75, top=1.9)
        for k in range(12):
            q = TAU * k / 12
            e = vec(np.cos(q), 0, np.sin(q))
            m.rod([o + UP * (2.9 + 2.62 * np.sin(a)) + e * 2.62 * np.cos(a) for a in np.linspace(0, 1.45, 9)], 0.03, COPPER, 0, 4)
        armillary(m, vec(1.0, 0.05, -14.2), 1.35)
        # Old paving round the house, broken by the grass.
        F = Collapse(5)
        for x, z, r in ((10.0, 9.0, 3.2), (-9.5, 6.5, 2.4), (-6.0, -11.0, 2.6), (7.6, -11.6, 3.0), (-13.0, 0.0, 2.0)):
            F.bite((x, 0, z), (r, 3, r), 0.5)
        disc = shapely.union_all([shapely.Point(0, 0).buffer(12.4, 12), rect(-2.2, 8, 2.2, 18), shapely.Point(1.0, -14.2).buffer(3.6, 8)]).difference(shapely.union_all([shapely.Point(0, 0).buffer(RW - 0.1, 12), rect(x0, z0 + 0.1, x1 - 0.1, z1 - 0.1)]))
        m.floor(disc, 0.05, 0.4, FLAGS, 0, back=ROCK, field=F, us=np.arange(-12, 13, 3.0), zs=np.arange(-15, 18, 3.0), brk=ROCK, bias=0.4)
        for k in range(3):
            m.box(vec(0, -0.02 - 0.04 * k, 18.3 + k * 0.5), (4.6, 0.2, 0.5), PALE, 0, wear=0.8)
    # Ways up: ivy straight to the gallery, or by the terrace of the library.
    e = vec(np.cos(ivy_az), 0, np.sin(ivy_az))
    m.climb(e * (RW + 0.1) + UP * 3.4, e, np.cross(UP, e), 0.9, 3.4, "ivy", r=RW)
    m.climb(vec(x1 - 0.95, H / 2 + 0.1, z1 + 0.02), Z, X, 0.85, H / 2 + 0.15, "ivy")
    e2 = vec(np.cos(np.radians(8)), 0, np.sin(np.radians(8)))
    m.ladder(e2 * (RW + 1.62) + UP * (H + 0.02), e2 * (RW + 1.62) + UP * (BASE + 0.06), e2, 0.5, OCHRE, cage=False)
    m.leaves(vec(np.cos(2.5), 0, np.sin(2.5)) * (RW + 0.05) + UP * 3.0, vec(np.cos(2.5), 0, np.sin(2.5)), vec(-np.sin(2.5), 0, np.cos(2.5)), 1.5, 3.0, r=RW)
    m.curtain(vec(np.cos(-0.65), 0, np.sin(-0.65)) * (RW + 1.55) + UP * (BASE - 0.1), vec(np.cos(-0.65), 0, np.sin(-0.65)), 5.0, 4.4)
    m.curtain(vec(x1 - 3.0, H + 0.1, z0 - 0.2), -Z, 4.0, 2.8)
    m.garden(vec(12.4, H + 0.02, 0.8), 3.2, 2.2, 0.8)
    m.garden(vec(4.6, 0.06, -3.4), 1.3, 1.6, 0.8)
    m.tree(vec(4.9, 0.05, -3.9), 0.62)                     # it grew under the torn quarter
    for kind, p in (("crystal", (3.4, 0.06, -5.0)), ("copper", (10.6, 0.1, -7.4)), ("herb", (-9.6, 0.0, 9.0)), ("honey", (15.4, H + 0.02, -1.6)), ("mushroom", (-14.2, 0.06, -4.2))):
        m.pick(kind, *p)
    # The sky comes in by the torn quarter and the slit: two soft pools of it, and one in the library.
    m.glow(vec(2.6, 4.2, -3.0), 1.7, 12.0, (0.93, 0.96, 1.0))
    m.glow(vec(-3.2, 2.6, 2.6), 0.8, 8.5, (1.0, 0.94, 0.84))
    m.glow(vec(1.5, 10.4, -1.0), 0.9, 9.0, (0.93, 0.96, 1.0))
    m.glow(vec((x0 + x1) / 2, 2.0, (z0 + z1) / 2), 0.9, 7.0, (1.0, 0.95, 0.86))
    m.spot("library", vec((x0 + x1) / 2 + 0.8, 0.06, (z0 + z1) / 2))
    m.spot("eye", eye)
    m.spot("north", vec(1.0, 0.1, -16.6))
    m.foot(-8.6, -8.6, 17.2, 17.2)
    m.foot(x0, z0 - 0.3, x1 - x0 + 0.3, z1 - z0 + 0.6)
    m.foot(-17.0, -7.8, 5.6, 5.6)
    m.finish(out, "coupole", rays=36, ground=True)

    m = Works(5)
    with m.on("wall"):
        m.lathe(vec(0, 0, 0), [(RW, 0), (RW, 6.2), (RW + 1.5, 6.7), (RW + 1.5, BASE), (RD, BASE)], ASHLAR, 0, 20)
        m.box((11.8, 2, 0.8), (9.6, 4.2, 6.8), RENDER, 6)
    with m.steel():
        t = np.linspace(0, np.pi / 2, 7)
        m.lathe(vec(0, BASE + 0.15, 0), [(max(RD * np.cos(q), 0.01), RD * np.sin(q)) for q in t], COPPER, 0, 20)
        m.box(vec(0, BASE + 4.2, -7.0), (2.3, 7.0, 2.4), IRON, BLACK, x=X, y=unit(vec(0, 0.8, 0.6)))
        m.lathe(o, [(2.5, 0), (2.7, 2.9), (1.9, 4.8), (0.01, 5.5)], COPPER, 0, 10)
    m.finish(out, "coupole_loin", rays=12, ground=True, cell=0)


MODELS = {"coupole": coupole}

if __name__ == "__main__":
    run(MODELS)
