"""Le Vélodrome (Les Friches): a ring of planks for Sunday racers, given back to the meadow. One bend lies open
where the bank fell in, the trestles of the other show their lace, the grass has the terraces, and the stand
still has its glass awning, its clock made of a wheel and its painted board. Drawn for the game, after no real
track.  python works_track.py <raw folder> [name ...]
"""
from shapely.geometry import LineString, Polygon, box as rect

from camp_models import BOARDS, CANVAS, CREAM as RAWCREAM, INDIGO, MADDER, OCHRE as SAFFRON, TIMBER
from works_letters import compose
from works_lib import *

LAND = Land("velodrome")
HALF, RI = 9.0, 18.5                                     # half length of a straight, radius of the bends at the foot
ARC = np.pi * RI
LOOP = 4 * HALF + 2 * ARC
WIDE, NB = 7.0, 24                                       # the track across, and its planks
PLANK = WIDE / NB
S1, S2, S3, S4 = HALF, HALF + ARC, 3 * HALF + ARC, 3 * HALF + 2 * ARC


def ground(x, z):
    return LAND(x, z) - LAND.y


def path(u):
    """Foot of the track, metres from the middle of the north straight, eastwards: point, way out, depth in the bend."""
    u = np.mod(np.asarray(u, float), LOOP)
    e, w = (u - S1) / RI - np.pi / 2, (u - S3) / RI + np.pi / 2
    c = [u < S1, u < S2, u < S3, u < S4]
    o = np.zeros_like(u)
    x = np.select(c, [u, HALF + RI * np.cos(e), HALF - (u - S2), -HALF + RI * np.cos(w)], u - LOOP)
    z = np.select(c, [o - RI, RI * np.sin(e), o + RI, RI * np.sin(w)], -RI)
    nx = np.select(c, [o, np.cos(e), o, np.cos(w)], 0.0)
    nz = np.select(c, [o - 1, np.sin(e), o + 1, np.sin(w)], -1.0)
    t = np.select(c, [u - S1, np.minimum(u - S1, S2 - u), np.maximum(S2 - u, u - S3), np.minimum(u - S3, S4 - u)], S4 - u)
    return x, z, nx, nz, t


def bank(u):
    return 13.0 + 27.0 * smooth(-4.0, 13.0, path(u)[4])


def deck(u, w, h=0.0):
    """Point of the boards, w metres up the slope, h above them; its normal; the way riders go."""
    u, w, h = np.broadcast_arrays(np.asarray(u, float), np.asarray(w, float), np.asarray(h, float))
    x, z, nx, nz, _ = path(u)
    b = np.radians(bank(u))
    a, k = 0.72 * b, 0.32 * b / WIDE
    out, up = (np.sin(a + k * w) - np.sin(a)) / k, (np.cos(a) - np.cos(a + k * w)) / k
    n, t = vec(0, 0, 0) + np.stack([nx, 0 * nx, nz], -1), np.stack([-nz, 0 * nx, nx], -1)
    q = (a + k * w)[..., None]
    nrm = UP * np.cos(q) - n * np.sin(q)
    y = 0.26 + ground(x, z) + up
    p = np.stack([x, y, z], -1) + n * out[..., None] + nrm * h[..., None]
    return p, nrm, t


def bend_u(deg):
    """u of a direction seen from the middle of a bend: 0 east, 90 south, 180 west, 270 north."""
    q = np.radians(deg)
    return S1 + RI * (q + np.pi / 2) if deg <= 90 else S3 + RI * (q - np.pi / 2)


GAPS = [(bend_u(24), bend_u(60), 0), (bend_u(192), bend_u(223), 11)]      # (from, to, first plank that is gone)


def torn(k):
    """The two gaps as plank k knows them."""
    out = []
    for i, (a, b, k0) in enumerate(GAPS):
        if k >= k0:
            j = noise(np.array([[k * 0.45, i * 7.0, 1.0], [k * 0.45, i * 7.0, 9.0], [k * 1.9, i * 7.0, 4.0], [k * 1.9, i * 7.0, 14.0]]), 5)
            inn = (0.5 * (k - k0) / 2 if k0 else 0.0)
            lean = min(1.0, (k - k0 + 1) / 6.0) if k0 else 1.0
            out.append((a - (j[0] * 2.0 + j[2] * 1.2 + inn) * lean + (1 - lean) * 2.5, b + (j[1] * 2.0 + j[3] * 1.2 + inn) * lean - (1 - lean) * 2.5))
    return out


# ================================================================ the ring

def boards(m):
    """Every plank of the ring, laid one by one: the light plays on them as on the real thing."""
    rng = m.rng
    with m.on("wood"):
        for k in range(NB):
            w0, w1 = k * PLANK + 0.004, (k + 1) * PLANK - 0.004
            start = -rng.uniform(0, 4)
            u = start
            holes = torn(k)
            while u < start + LOOP - 0.05:
                L = min(rng.choice([2.9, 4.35, 5.8]), start + LOOP - u)
                a, b = u + 0.004, u + L - 0.004
                u += L
                cut = 0
                for ga, gb in holes:
                    for s in (0.0, LOOP):
                        A, B = ga - s, gb - s
                        if a < A < b:
                            b, cut = A, 1
                        elif a < B < b:
                            a, cut = B, -1
                        elif A <= a and b <= B:
                            b = a
                near = min(abs((a + b) / 2 - e) for g in holes for e in g) if holes else 99.0
                if b - a < 0.4 or rng.random() < 0.012 + 0.10 * np.exp(-near / 2.5):
                    continue
                n = max(2, int(np.ceil((b - a) / 1.45)) + 1) + (2 if cut else 0)
                s = np.linspace(a, b, n)
                h = np.full(n, rng.uniform(-0.004, 0.005))
                if cut:                                  # what lost its trestle hangs down
                    d = (b - s) if cut > 0 else (s - a)
                    h = h - rng.uniform(0.05, 0.75) * np.clip(1 - d / rng.uniform(1.2, 2.6), 0, 1) ** 2
                elif rng.random() < 0.05:                # a warped end
                    h = h + rng.uniform(0.02, 0.09) * np.clip(1 - (s - a) / 1.2, 0, 1) ** 2
                (p, nr, t), (q, _, _) = deck(s, w0, h), deck(s, w1, h)
                x = np.cross(nr, t)
                pos = np.concatenate([p, q])
                nrm = np.concatenate([unit(nr + x * 0.16), unit(nr - x * 0.16)]) if (q[0] - p[0]) @ x[0] < 0 else np.concatenate([unit(nr - x * 0.16), unit(nr + x * 0.16)])
                along = s - a + rng.uniform(0, 9)
                off = rng.uniform(0, 3)
                uv = np.concatenate([np.stack([0 * s + off, along], 1), np.stack([0 * s + off + PLANK, along], 1)])
                i = np.arange(n - 1)
                tri = np.concatenate([np.stack([i, i + 1, i + 1 + n], 1), np.stack([i, i + 1 + n, i + n], 1)])
                if np.cross(pos[tri[0, 1]] - pos[tri[0, 0]], pos[tri[0, 2]] - pos[tri[0, 0]]) @ nr[0] < 0:
                    tri = tri[:, ::-1]
                ax = unit(q[0] - p[0])
                m.add(pos, nrm, uv, TIMBER if rng.random() < 0.10 else BOARDS, tri, rng.uniform(0.05, 0.98), 0, tan=np.concatenate([np.broadcast_to(ax, p.shape)] * 2))
                if cut or k == 0:                        # the thickness of what is broken
                    for e, sg in ((a, -1), (b, 1)):
                        if cut and (sg > 0) == (cut > 0):
                            c, cn, ct = deck(e, (w0 + w1) / 2, h[-1] if sg > 0 else h[0])
                            for _ in range(3):
                                f = c + ax * rng.uniform(-0.11, 0.11) - cn * 0.03
                                m.limb([f - ct * sg * 0.15, f + ct * sg * rng.uniform(0.1, 0.45)], [0.045, 0.006], TIMBER, 0, 4, wear=rng.uniform(0, 1))
        # The dark side, seen through the trestles and the gate.
        us, ws = np.linspace(0, LOOP, 81), np.linspace(0, WIDE, 5)
        P = deck(us[:, None], ws[None], -0.05)[0]
        keep = whole(us, ws)
        m.skin(P, BOARDS, 0, uv=np.stack(np.broadcast_arrays(us[:, None] * 0 + ws[None], us[:, None]), -1), flip=not up_is_front(P), keep=keep, wear=0.35)
    with m.steel():                                      # painted lines: the blue foot, the black, the red
        for w, half, c in ((0.36, 0.33, SKY), (1.62, 0.055, BLACK), (2.55, 0.055, BRICKRED), (6.86, 0.10, CREAM)):
            us = np.linspace(0, LOOP, 131)
            mid = (us[1:] + us[:-1]) / 2
            keep = np.array([all(not (a - 0.6 - s < u < b + 0.6 - s) for a, b in torn(int(w / PLANK)) for s in (0, LOOP)) for u in mid]) & (noise(np.stack([mid * 0.31, 0 * mid + w, 0 * mid], 1), 6) > -0.52)
            P = np.stack([deck(us, w - half, 0.006)[0], deck(us, w + half, 0.006)[0]], 1)
            m.skin(P, PWOOD, c, flip=up_is_front(P), keep=keep[:, None], wear=0.8)
    us, ws = np.linspace(0, LOOP, 81), np.array([0.0, 2.3, 4.7, WIDE])
    m.collide_grid(deck(us[:, None], ws[None])[0], whole(us, ws))
    m.collide_grid(np.stack([deck(us, WIDE)[0], deck(us, WIDE)[0] - UP * 0.5], 1), whole(us, ws)[:, -1:])


def up_is_front(P):
    return bool(np.cross(P[1, 0] - P[0, 0], P[0, 1] - P[0, 0])[1] < 0)


def whole(us, ws):
    """Cells of a grid of the ring where the planks are still there."""
    mu, mw = (us[1:] + us[:-1]) / 2, (ws[1:] + ws[:-1]) / 2
    return np.array([[all(not (a - s - 0.2 < u < b - s + 0.2) for a, b in torn(min(NB - 1, int(w / PLANK))) for s in (0, LOOP)) for w in mw] for u in mu])


def trestles(m):
    """Timber legs, rafters and braces, one frame every three metres."""
    rng = m.rng
    n = 54
    with m.on("wood"):
        for i in range(n):
            u = i * LOOP / n
            t = float(path(u)[4])
            gone = [g for g in GAPS if g[0] < u < g[1]]
            low = bool(gone) and gone[0][2] > 0
            if gone and not low:
                if rng.random() < 0.75:                  # stumps of the fallen bend
                    c = deck(u, rng.uniform(2, 6.6), 0)[0]
                    g = float(ground(c[0], c[2]))
                    m.limb([vec(c[0], g - 0.3, c[2]), vec(c[0], g + rng.uniform(0.4, 1.7), c[2]) + rng.normal(0, 0.12, 3) * [1, 0, 1]], [0.12, 0.09], TIMBER, 0, 5, wear=rng.uniform(0, 1), solid=True)
                continue
            east = 9 < path(u)[0] and t > 1.0 and float(path(u)[1]) < 9.0
            top = 3.1 if low else WIDE - 0.05
            cut = [0.05, min(3.4, top), top] if top > 3.4 else [0.05, top]
            for a, b in zip(cut[:-1], cut[1:]):
                p, q = deck(u, a, -0.16)[0], deck(u, b, -0.16)[0]
                m.bar(p, q, 0.13, 0.2, TIMBER, up=deck(u, a)[1], wear=rng.uniform(0, 1), caps=False)
            side = deck(u, 0)[2]
            for w in ((2.5, 4.7, 6.75) if not east else (2.5,)):
                if w > top:
                    continue
                p = deck(u, w, -0.24)[0] + side * 0.1
                g = float(ground(p[0], p[2]))
                if p[1] - g < 0.35:
                    continue
                m.bar(vec(p[0], g - 0.2, p[2]), p, 0.16, 0.16, TIMBER, up=side, wear=rng.uniform(0, 1), caps=False)
                if w > 4 and p[1] - g > 1.2:
                    m.collide_box((p + vec(p[0], g, p[2])) / 2, X, UP, Z, vec(0.1, (p[1] - g) / 2, 0.1))
            if not east and top > 6 and t > 3:
                p, q = deck(u, 4.7, -0.3)[0], deck(u, 6.75, -0.3)[0]
                gp, gq = float(ground(p[0], p[2])), float(ground(q[0], q[2]))
                m.bar(vec(p[0], gp + 0.15, p[2]) + side * 0.22, q - UP * 0.35 + side * 0.22, 0.07, 0.15, TIMBER, wear=rng.uniform(0, 1), caps=False)
                m.bar(vec(q[0], gq + 0.15, q[2]) - side * 0.04, p - UP * 0.2 - side * 0.04, 0.07, 0.15, TIMBER, wear=rng.uniform(0, 1), caps=False)
        # Along the rim: the beam that holds them all, and crosses where the wind pushes.
        us = np.linspace(0, LOOP, n + 1)
        ok = whole(us, np.array([6.4, WIDE]))[:, 0]
        for i in range(n):
            if not ok[i]:
                continue
            a, b = deck(us[i], WIDE + 0.03, -0.12)[0], deck(us[i + 1], WIDE + 0.03, -0.12)[0]
            m.bar(a, b, 0.09, 0.28, TIMBER, wear=rng.uniform(0, 1), caps=False)
            p = path((us[i] + us[i + 1]) / 2)
            if p[0] < -9 and p[4] > 2:
                a, b = deck(us[i], 6.75, -0.45)[0], deck(us[i + 1], 6.75, -0.45)[0]
                ga, gb = vec(a[0], ground(a[0], a[2]) + 0.1, a[2]), vec(b[0], ground(b[0], b[2]) + 0.1, b[2])
                out = vec(p[2], 0, p[3]) * 0.12
                if i % 2:
                    m.bar(ga + out, b + out, 0.06, 0.16, TIMBER, wear=rng.uniform(0, 1), caps=False)
                    m.bar(gb + out * 1.7, a + out * 1.7, 0.06, 0.16, TIMBER, wear=rng.uniform(0, 1), caps=False)
                else:
                    m.bar((a + ga) / 2 + out, (b + gb) / 2 + out, 0.06, 0.16, TIMBER, wear=rng.uniform(0, 1), caps=False)
        # Kerb at the foot of the boards.
        us = np.linspace(0, LOOP, 97)
        P = np.stack([deck(us, 0.0, 0.0)[0], deck(us, 0.0, 0.0)[0] * [1, 0, 1] + UP * (ground(path(us)[0], path(us)[1]) - 0.15)[:, None]], 1)
        m.skin(P, TIMBER, 0, uv=np.stack([np.broadcast_to([0, 0.4], (97, 2)), np.broadcast_to(us[:, None], (97, 2))], -1), flip=False, back=(TIMBER, 0), keep=whole(us, np.array([0, 0.3])), wear=0.3)
    # The fallen bend: planks and beams in the grass, on both sides of the way in.
    with m.on("wood"):
        for _ in range(58):
            u = rng.uniform(GAPS[0][0] - 1.0, GAPS[0][1] + 1.0)
            c = deck(u, rng.uniform(1.0, 9.5), 0)[0]
            mid = (GAPS[0][0] + GAPS[0][1]) / 2
            if abs(u - mid) < 2.2 and rng.random() < 0.9:
                continue
            d = unit(rng.normal(0, 1, 3) * [1, 0, 1] + deck(u, 0)[2] * 1.2)
            l = rng.uniform(0.8, 2.6)
            a, b = c - d * l / 2, c + d * l / 2
            lift = rng.uniform(0.02, 0.10)
            a[1], b[1] = float(ground(a[0], a[2])) + lift, float(ground(b[0], b[2])) + lift + max(0.0, rng.normal(0, 0.16))
            m.bar(a, b, rng.choice([0.28, 0.28, 0.16]), rng.choice([0.04, 0.04, 0.14]), TIMBER, wear=rng.uniform(0, 1), up=unit(UP + rng.normal(0, 0.12, 3)))
        a, b = deck(bend_u(66), 5.6, -0.2)[0], deck(bend_u(50), 7.6, 0)[0]
        b[1] = float(ground(b[0], b[2])) + 0.1
        m.bar(a, b, 0.2, 0.24, TIMBER, wear=0.3, solid=True)
        a, b = deck(bend_u(18), 6.2, -0.2)[0], deck(bend_u(33), 8.4, 0)[0]
        b[1] = float(ground(b[0], b[2])) + 0.1
        m.bar(a, b, 0.2, 0.24, TIMBER, wear=0.7, solid=True)


def lettering(m, text, O, U, V, h, tint, layer=PWOOD, t=0.018, gap=0.16):
    """Painted capitals: h tall, centred on O."""
    glyphs, width = compose(text, gap, 0.5)
    for g, _ in glyphs:
        g = shapely.transform(g.simplify(0.028), lambda c: (c + [-width / 2, -0.5]) * h)
        m.plate(g, O, U, V, t, layer, tint=tint, bevel=0.0, chips=0.0, back_face=False, solid=False, min_area=0.0)
    return width * h


ADS = [(-62, "SIROP DE SUREAU", BRICKRED, CREAM), (-36, "CIRAGE MERLUCHE", CREAM, NAVY), (-10, "LAMPES GRILLON", TEAL, CREAM), (14, "", OCHRE, CREAM),
       (74, "RAYONS TOUPIN", OCHRE, NAVY), (113, "BISCUITS DU CANAL", CREAM, BRICKRED), (138, "BRETELLES HARDI", NAVY, CREAM), (162, "SIROP DE SUREAU", BRICKRED, CREAM), (184, "", CREAM, CREAM),
       (232, "TISANES D'HIVER", SAGE, CREAM), (255, "CIRAGE MERLUCHE", CREAM, NAVY)]


def hoardings(m):
    """Painted panels round the rim, read from the grass."""
    rng = m.rng
    for i, (deg, text, paint, ink) in enumerate(ADS):
        u = float(bend_u(deg if deg <= 90 else deg))
        half = 3.05
        fall = 0.35 if text == "" else rng.uniform(-0.03, 0.05)
        c, _, t = deck(u, WIDE - 0.02)
        n = vec(path(u)[2], 0, path(u)[3])
        V = unit(UP + n * fall)
        U = unit(t)
        N = np.cross(U, V)
        sag = RI + 6.4 - np.sqrt((RI + 6.4) ** 2 - half ** 2)
        O = c - n * sag * 0.35 + UP * 0.05
        w = half * 2 if text else half * 1.1
        with m.steel():
            m.panel(O - U * w / 2, U, V, w, 0.98, PWOOD, paint, 0.035, wear=0.45, tops=True)
            m.collide_box(O + V * 0.5, U, V, N, vec(w / 2, 0.5, 0.05))
            for e in (0.05, 0.93):
                m.bar(O - U * w / 2 + V * e + N * 0.012, O + U * w / 2 + V * e + N * 0.012, 0.03, 0.05, PWOOD, ink if text else paint, up=V, caps=False)
            if text:
                with m.on("steel@160"):
                    lettering(m, text, O + V * 0.5 + N * 0.016, U, V, min(0.52, 5.5 / compose(text, 0.16, 0.5)[1]), ink)
        with m.on("wood"):
            for e in (-0.92, 0.0, 0.92):
                p = O + U * w / 2 * e - N * 0.09
                m.bar(p - V * 0.35, p + V * 0.96, 0.09, 0.09, TIMBER, up=U, wear=rng.uniform(0, 1), caps=False)
                m.bar(p + V * 0.72, p - N * 0.62 - V * 0.25, 0.06, 0.06, TIMBER, up=U, wear=rng.uniform(0, 1), caps=False)
        if rng.random() < 0.6:
            for s in np.linspace(-0.95, 0.95, 9):
                if rng.random() < 0.6:
                    m.clump(O + U * s * w / 2 + V * rng.uniform(0.7, 1.02) + N * 0.05, N + UP * 0.4, rng.uniform(0.45, 0.8))


# ================================================================ earth, benches

R1 = 25.1                                                # where the terraces begin, from the middle of the bend


def slope(R, q):
    """Height of the east terraces: R and q (degrees) from the middle of the bend."""
    R, q = np.broadcast_arrays(np.asarray(R, float), np.asarray(q, float))
    x, z = HALF + R * np.cos(np.radians(q)), R * np.sin(np.radians(q))
    g = ground(x, z)
    ends = smooth(-88, -66, q) * (1 - smooth(4, 19, q))
    r = R - R1
    step = np.clip(np.floor((r - 1.5) / 1.15) + smooth(0.72, 1.0, np.mod((r - 1.5) / 1.15, 1.0)), 0, 5)
    y = 3.62 - 0.60 * step
    y = np.where(r > 1.5 + 5 * 1.15, 0.62 - (r - 7.25) * 0.55, y)
    rough = noise(np.stack([x * 0.5, 0 * x, z * 0.5], -1).reshape(-1, 3), 9).reshape(np.shape(x)) * 0.14
    y = np.where(r < 0.0, 3.62 + r * 0.7, y)
    return g - 0.16 + np.maximum(y + rough, 0) * ends * 0.98, ends, (x, z)


def terraces(out):
    m = Works(92)
    rng = m.rng
    with m.steel():
        q = np.linspace(-90, 21, 58)
        r = np.concatenate([[-1.0, 0.0, 1.45], *[[1.5 + 1.15 * k + 0.82, 1.5 + 1.15 * k + 1.13] for k in range(5)], [8.3, 9.6]]) + R1
        y, _, (x, z) = slope(r[:, None], q[None])
        P = np.stack([x, y, z], -1)
        m.skin(P, ROCK, OLIVE, flip=not up_is_front(P) ^ True, wear=0.2, solid=True, every=(1, 3))
        for k in range(5):                               # kerbs of stone, and planks for whoever came early
            R = R1 + 1.5 + 1.15 * k + 0.86
            for a in np.arange(-70, 9, 5.2):
                if rng.random() < 0.18:
                    continue
                b = a + 5.0
                pa, pb = (np.array([HALF + R * np.cos(np.radians(d)), float(slope(R - 0.35, d)[0]) + 0.01, R * np.sin(np.radians(d))]) for d in (a, b))
                m.bar(pa, pb, 0.36, 0.3, BLOCKS, 0, wear=rng.uniform(0.2, 0.9))
    with m.on("wood"):
        for k in range(5):
            R = R1 + 1.5 + 1.15 * k + 0.30
            for a in np.arange(-66, 6, 7.4):
                if rng.random() < 0.5:
                    continue
                pts = [vec(HALF + R * np.cos(np.radians(d)), float(slope(R, d)[0]) + 0.40, R * np.sin(np.radians(d))) for d in (a, a + 6.4)]
                tilt = rng.uniform(-0.08, 0.02) if rng.random() < 0.7 else -0.3
                pts[1] = pts[1] + UP * tilt
                m.bar(pts[0], pts[1], 0.34, 0.055, BOARDS, wear=rng.uniform(0, 1))
                for f in (0.08, 0.92):
                    c = pts[0] + (pts[1] - pts[0]) * f
                    m.bar(c - UP * 0.5, c - UP * 0.02, 0.09, 0.24, TIMBER, wear=rng.uniform(0, 1), caps=False)
    n = 5200
    R, a = R1 + rng.uniform(-0.6, 9.4, n), rng.uniform(-88, 18, n)
    y, ends, (x, z) = slope(R, a)
    f = noise(np.stack([x * 0.16, 0 * x, z * 0.16], 1), 33)
    for i in range(n):
        if ends[i] < 0.08 or rng.random() > 0.80:
            continue
        p = vec(x[i], y[i] - 0.03, z[i])
        o = rng.random()
        if o < 0.72:
            m.tuft(p, rng.uniform(0.55, 1.15))
        elif o < 0.985:
            k = int(np.clip((f[i] + 0.55) * 4.4, 0, 4))
            m.bloom([["daisy", "clover"], ["foxglove", "fern"], ["daisy", "gazania"], ["lupin", "clover"], ["bluebell", "daisy"]][k][rng.integers(2)], p, rng.uniform(0.7, 1.15))
        else:
            m.bush(p, rng.uniform(0.45, 0.8))
    m.finish(out, "velodrome_terre", rays=16, ground=False, cell=0, reach=3.0)


# ================================================================ the stand

F, ROWS, TREAD, RISE = -27.2, 8, 0.8, 0.45
Y0, QUAY = -0.05, 1.5                                    # floor below, boards behind the track
WX = 15.0
BACK = -35.6
PROM = QUAY + 0.5 + RISE * (ROWS - 1)                    # the promenade behind the last row
EAVE = 9.45


def row(i):
    return QUAY + 0.5 + RISE * i, F - TREAD * i          # height of the tread, its front edge


def stand(m):
    rng = m.rng
    VO = 1.7                                             # half width of the way out of the riders' passage
    with m.on("wood"):
        for x0, x1 in ((-WX - 0.4, -VO), (VO, WX + 0.4)):       # boards between the stand and the ring
            n = 6
            for k in range(n):
                z = F + 1.75 * (k + 0.5) / n
                m.bar(vec(x0, QUAY - 0.03, z), vec(x1, QUAY - 0.03, z), 0.285, 0.06, BOARDS, wear=rng.uniform(0, 1))
            m.collide_box(vec((x0 + x1) / 2, QUAY - 0.05, F + 0.9), X, UP, Z, vec((x1 - x0) / 2, 0.05, 0.95))
            for x in np.arange(x0 + 0.3, x1, 2.8):
                g = float(ground(x, F + 1.5))
                m.bar(vec(x, g - 0.2, F + 1.55), vec(x, QUAY - 0.06, F + 1.55), 0.15, 0.15, TIMBER, wear=rng.uniform(0, 1), caps=False)
    with m.steel():
        # Rows of stone, a plank on each; the first four open on the passage.
        for i in range(ROWS):
            y, z = row(i)
            for x0, x1 in (((-WX, -VO), (VO, WX)) if i < 4 else ((-WX, WX),)):

                deep = TREAD if i < ROWS - 1 else z - BACK
                P = np.array([[vec(x, y - RISE - 0.05, z), vec(x, y - 0.03, z), vec(x, y, z - 0.03), vec(x, y, z - deep)] for x in np.linspace(x0, x1, 7)])
                P[:, 0] += rng.normal(0, 0.006, (7, 3))
                m.skin(P, PALE, 0, flip=True, wear=0.5, split=False, uv=np.stack([np.broadcast_to(np.linspace(x0, x1, 7)[:, None], (7, 4)), np.broadcast_to([0, 0.45, 0.48, 0.48 + deep], (7, 4))], -1))
                m.collide_box(vec((x0 + x1) / 2, y - 0.31, z - deep / 2), X, UP, Z, vec((x1 - x0) / 2, 0.31, deep / 2))
        # Underside of the rows, as the mechanics saw it.
        P = np.array([[vec(x, row(i)[0] - 0.62, row(i)[1]) for i in (3.75, 7)] + [vec(x, PROM - 0.62, BACK)] for x in np.linspace(-WX, WX, 9)])
        m.skin(P, PALE, 1, flip=False, wear=0.2, split=False)
        for x in np.arange(-WX + 2.4, WX, 3.0):
            if abs(x) < VO + 0.3:
                continue
            p, q = vec(x, row(3.8)[0] - 0.72, row(3.8)[1]), vec(x, PROM - 0.72, row(7)[1])
            m.girder(p, q, 0.26, 0.14, IRON, 0)
            m.girder(q, vec(x, PROM - 0.72, BACK), 0.26, 0.14, IRON, 0)
        # Walls: the back with its windows, the sides that follow the rows, the passage.
        holes = []
        for x in (-13.0, -10.4, -7.8, -5.2, 5.2, 7.8, 10.4, 13.0):
            holes.append(arch_hole(x, 1.05, 1.25, 1.9))
            holes.append(arch_hole(x, PROM + 1.0, 1.25, 2.2))
        for x in (-2.6, 0.0, 2.6):
            holes.append(arch_hole(x, PROM + 1.0, 1.25, 2.2))
        gate = arch_hole(0.0, -0.35, 2.9, 3.35)
        wall = rect(-WX, -1.1, WX, EAVE).difference(shapely.union_all([*holes, gate]))
        # Seen from the north: u runs westwards.
        flipx = lambda g: shapely.transform(g, lambda c: c * [-1, 1])
        m.stone(flipx(wall), vec(0, 0, BACK - 0.45), -X, UP, 0.45, LIMEWASH, CREAM, back=LIMEWASH, back_tint=CREAM, chips=0.25, us=np.arange(-14, 15, 2.6), vs=(PROM - 0.42, PROM + 0.2))      # no vertex hidden in the string course
        ledge = rect(-20, -9, 20, 9)
        for g in [*holes, gate]:                         # red bricks round every opening
            w_ = 0.20 if g is not gate else 0.42
            y0 = g.bounds[1]
            frame = g.buffer(w_, join_style=2).difference(g).difference(rect(-20, -9, 20, y0 + (0.02 if g is not gate else 0.1)))
            m.stone(flipx(frame), vec(0, 0, BACK - 0.45 - 0.035), -X, UP, 0.08, BLOCKS, BRICKRED, back_face=False, solid=False, chips=0.0, bevel=0.012)
            if g.bounds[1] > PROM:
                m.stone(frame, vec(0, 0, BACK + 0.03), X, UP, 0.06, BLOCKS, BRICKRED, back_face=False, solid=False, chips=0.0, bevel=0.0)
        for x in (-WX - 0.12, -9.1, 9.1, WX + 0.12):     # brick pilasters
            m.box(vec(x, (EAVE - 1.0) / 2, BACK - 0.47), (0.62, EAVE + 1.0, 0.16), BLOCKS, BRICKRED, wear=0.4)
        with m.on("steel@320"):
            lettering(m, "VÉLODROME", vec(0.15, 4.30, BACK - 0.462), -X, UP, 0.94, NAVY, gap=0.2, t=0.004)
        for x, lines_, paint in ((6.45, ("DIMANCHE", "DEUX HEURES"), OCHRE),):
            O = vec(-x, 4.05, BACK - 0.50)
            m.panel(O + X * 1.3 - UP * 0.62, -X, UP, 2.6, 1.24, PWOOD, paint, 0.03, wear=0.2, tops=True)
            with m.on("steel@160"):
                for i, t in enumerate(lines_):
                    lettering(m, t, O + UP * (0.27 - 0.54 * i) - Z * 0.008, -X, UP, 0.27, NAVY)
        # A little awning of glass over the gate, its two lamps, its doors folded back.
        for x in np.linspace(-2.1, 2.1, 7):
            m.bar(vec(x, 3.62, BACK - 0.45), vec(x, 3.15, BACK - 2.0), 0.04, 0.07, PAINT, TEAL, caps=False)
        for z, y in ((BACK - 0.5, 3.60), (BACK - 2.0, 3.15)):
            m.bar(vec(-2.15, y, z), vec(2.15, y, z), 0.06, 0.10, PAINT, TEAL)
        for i in range(18):                              # its lace
            x_ = -2.14 + 4.28 * i / 18
            m.cut(Polygon([(0, 0), (0.238, 0), (0.238, -0.07), (0.119, -0.20), (0, -0.07)]), vec(x_ + 0.238, 3.11, BACK - 2.03), -X, UP, 0.015, PWOOD, CREAM, back=PWOOD, solid=False)
        for i in range(6):
            if i == 4:
                continue
            x_ = -2.1 + 0.7 * i
            P = np.array([vec(x_ + 0.02, 3.66, BACK - 0.47), vec(x_ + 0.68, 3.66, BACK - 0.47), vec(x_ + 0.68, 3.19, BACK - 1.98), vec(x_ + 0.02, 3.19, BACK - 1.98)])
            nn = unit(np.cross(P[1] - P[0], P[3] - P[0]))
            m.add(P, nn * np.sign(nn[1]), np.array([[x_, 0], [x_ + 0.66, 0], [x_ + 0.66, 1.6], [x_, 1.6]]), 0, [[0, 1, 2], [0, 2, 3]] if nn[1] > 0 else [[0, 2, 1], [0, 3, 2]], 0, 0, tan=X, surf="glass")
        for s in (-1, 1):
            m.rod(bezier(vec(s * 2.1, 2.45, BACK - 0.47), vec(s * 2.1, 2.5, BACK - 1.5), vec(s * 2.1, 3.12, BACK - 1.9), 6), 0.03, PAINT, TEAL, 5)
            m.panel(vec(2.84 if s > 0 else -1.52, -0.18, BACK - 0.52), -X, UP, 1.32, 2.5, PWOOD, TEAL, 0.06, wear=0.5, tops=True)
        for g in holes:
            x, y0, _, y1 = g.bounds
            x += 0.625
            if y0 < PROM:                                # shutters
                for s in (-1, 1):
                    if rng.random() < 0.2:
                        continue
                    u_ = unit(vec(s, 0, -rng.uniform(0.03, 0.5)))
                    q_ = vec(x + s * 0.84, y0, BACK - 0.50)
                    m.panel(q_ + u_ * 0.62 if s > 0 else q_, -X * abs(u_[0]) + Z * u_[2] * (-1 if s > 0 else 1), UP, 0.62, 1.35, PWOOD, TEAL, 0.04, wear=0.5, tops=True)
            with m.on("steel@160"):
                m.bar(vec(x - 0.02, y0, BACK - 0.25), vec(x - 0.02, y1, BACK - 0.25), 0.05, 0.05, PAINT, SAGE, caps=False)
                for t in (0.33, 0.66):
                    m.bar(vec(x - 0.62, y0 + (y1 - y0) * t, BACK - 0.25), vec(x + 0.62, y0 + (y1 - y0) * t, BACK - 0.25), 0.05, 0.04, PAINT, SAGE, caps=False)
            m.bar(vec(x - 0.75, y0 - 0.05, BACK - 0.5), vec(x + 0.75, y0 - 0.05, BACK - 0.5), 0.24, 0.1, PALE, 0, wear=0.6)
            if rng.random() < 0.6:
                m.pane(Flat(vec(0, 0, BACK - 0.24), -X), flipx(g.intersection(rect(x - 0.63, y0 + (y1 - y0) * rng.choice([0, 0.33, 0.66]), x + 0.63, y1))))
        with m.steel():                                  # string course and quoins
            m.bar(vec(-WX - 0.1, PROM - 0.1, BACK - 0.5), vec(WX + 0.1, PROM - 0.1, BACK - 0.5), 0.2, 0.22, PALE, 0, wear=0.5)
        for s in (-1, 1):
            prof = [(BACK, -1.1), (F + 0.3, -1.1), (F + 0.3, QUAY + 1.35)]
            for i in range(1, ROWS):
                prof += [(row(i)[1] + 0.3, row(i)[0] + 0.85)] if i % 2 == 0 else []
            prof += [(row(ROWS - 1)[1], PROM + 0.95), (row(ROWS - 1)[1] - 0.4, PROM + 0.95), (row(ROWS - 1)[1] - 0.4, EAVE), (BACK, EAVE)]
            poly = Polygon([(-z, y) for z, y in prof] if s > 0 else [(z, y) for z, y in prof]).buffer(0)
            w = arch_hole(34.6 * s, PROM + 1.0, 0.9, 2.0)
            m.stone(poly.difference(w), vec(s * (WX + 0.4), 0, 0), -Z * s, UP, 0.4, LIMEWASH, CREAM, back=LIMEWASH, back_tint=CREAM, chips=0.25, vs=(PROM,), us=())
        for s in (-1, 1):                                # sides of the passage
            top = [(BACK, -0.6), (BACK, PROM - 0.6), (row(7)[1], PROM - 0.6), (row(4)[1], row(4)[0] - 0.6), (row(4)[1], row(3)[0] + 0.55), (row(0)[1] + 0.05, QUAY + 1.05), (row(0)[1] + 0.05, -0.6)]
            poly = Polygon([(-z * s, y) for z, y in top]).buffer(0)
            if s < 0:
                poly = poly.difference(rect(-34.6 + 0.0, -0.7, -33.0, 2.15).union(rect(33.0, -0.7, 34.6, 2.15)))
            m.stone(poly, vec(s * VO, 0, 0), Z * s * -1, UP, 0.3, LIMEWASH, SAND, back=LIMEWASH, back_tint=SAND, chips=0.2)
        # Floor of the passage and of the workshop, then the steps up to the light.
        for x0, x1, z0, z1 in ((-VO, VO, BACK - 0.5, -30.0), (-WX, -VO - 0.3, BACK, -30.6)):
            m.floor(rect(x0, z0, x1, z1), Y0, 0.3, FLAGS, 0)
        n = 9
        for k in range(n):
            y, z = Y0 + (QUAY - Y0) * (k + 1) / n, -30.0 + 2.8 * k / n
            m.bar(vec(-VO, y - 0.12, z + 0.17), vec(VO, y - 0.12, z + 0.17), 0.34, 0.24, PALE, 0, wear=0.8)
        d = vec(0, QUAY - Y0, 2.8)
        zz = unit(d)
        yy = np.cross(zz, X)
        yy = yy * np.sign(yy[1])
        m.collide_box(vec(0, (Y0 + QUAY) / 2 + 0.08, -28.6) - yy * 0.05, X, yy, zz, vec(VO, 0.05, np.linalg.norm(d) / 2 + 0.05))
        # Wall that closes the workshop towards the ring.
        h = row(3.9)[0] - 0.65
        m.stone(rect(-WX, -0.6, -VO - 0.3, h), vec(0, 0, -30.5), X, UP, 0.3, LIMEWASH, SAND, chips=0.2)
        m.stone(rect(VO + 0.3, -0.6, WX, h), vec(0, 0, -30.5), X, UP, 0.3, LIMEWASH, SAND, chips=0.2)
    with m.on("wood"):                                   # planks of the seats
        for i in range(ROWS - 1):
            y, z = row(i)
            for x0, x1 in (((-WX + 0.3, -VO - 0.4), (VO + 0.4, WX - 0.3)) if i < 4 else ((-WX + 0.3, WX - 0.3),)):
                x = x0
                while x < x1 - 0.5:
                    l = min(rng.uniform(2.6, 4.2), x1 - x)
                    if rng.random() > 0.24:
                        k = rng.uniform(-0.03, 0.03) if rng.random() < 0.85 else -0.16
                        m.bar(vec(x + 0.03, y + 0.05, z - 0.22), vec(x + l - 0.03, y + 0.05 + max(k, -0.04), z - 0.22 + k), 0.36, 0.05, BOARDS, wear=rng.uniform(0, 1))
                    x += l
    for _ in range(230):                                 # grass in the joints of the rows
        i = rng.integers(0, ROWS)
        y, z = row(i)
        x = rng.uniform(-WX + 0.2, WX - 0.2)
        if i < 4 and abs(x) < VO + 0.3 or noise(np.array([[x * 0.3, 0, z * 0.3]]), 61)[0] < -0.08:
            continue
        p = vec(x, y - 0.02, z - TREAD * rng.uniform(0.72, 1.0))
        m.tuft(p, rng.uniform(0.3, 0.62)) if rng.random() < 0.72 else m.bloom(["fern", "daisy", "periwinkle", "sorrel", "foxglove"][rng.choice(5, p=(0.3, 0.25, 0.2, 0.15, 0.1))], p, rng.uniform(0.5, 0.85))


def border(m):
    """Flowers sown by the caretaker along the way in."""
    rng = m.rng
    n = 520
    x, d = rng.uniform(-17.5, 17.5, n), rng.uniform(0.25, 2.3, n)
    f = noise(np.stack([x * 0.22, 0 * x, d * 0.5], 1), 37)
    for i in range(n):
        if abs(x[i]) < 2.3 or rng.random() < 0.25 * d[i]:
            continue
        z = BACK - 0.5 - d[i]
        p = vec(x[i], float(ground(x[i], z)) - 0.03, z)
        k = int(np.clip((f[i] + 0.55) * 4.5, 0, 4))
        m.bloom(["foxglove", "lupin", "daisy", "goldenrod", "hogweed"][k] if rng.random() < 0.75 else "fern", p, rng.uniform(0.75, 1.2) * (1.1 - 0.12 * d[i]))
    for s in (-1, 1):
        m.bush(vec(s * 3.4, float(ground(s * 3.4, BACK - 1.3)) - 0.05, BACK - 1.3), 0.75)


def arch_hole(u, y, w, h):
    a = np.linspace(0, np.pi, 9)
    return Polygon([(u - w / 2, y), *np.stack([u - np.cos(a) * w / 2, y + h - w / 2 + np.sin(a) * w / 2], 1), (u + w / 2, y)])


COLS = (-14.2, -8.6, -3.0, 3.0, 8.6, 14.2)
RIDGE, FRONT = (10.95, -31.6), (9.75, -28.4)             # (y, z)
TIP = (9.0, -24.9)


def roof(m):
    rng = m.rng
    rise = lambda z: np.interp(z, [BACK - 0.35, RIDGE[1], FRONT[1]], [EAVE + 0.05, RIDGE[0], FRONT[0]])
    with m.steel():
        for x in COLS:                                   # cast columns with leaves for capitals
            z = FRONT[1]
            i = int((F - z) / TREAD)
            y = row(max(0, i))[0]
            m.lathe(vec(x, y, z), [(0.20, 0.0), (0.21, 0.10), (0.15, 0.16), (0.13, 0.5), (0.115, 0.9), (0.13, 0.95), (0.10, 1.0), (0.085, 3.0), (0.078, 5.35), (0.11, 5.42), (0.10, 5.52), (0.17, 5.80), (0.17, 5.88)], PAINT, TEAL, 10)
            top = y + 5.88
            m.bar(vec(x, top, z), vec(x, FRONT[0] - 0.1, z), 0.14, 0.14, PAINT, TEAL, caps=False)
            m.collide_box(vec(x, y + 3, z), X, UP, Z, vec(0.12, 3.0, 0.12))
            for d, l, h in ((Z, 3.0, 0.4), (-Z, 2.6, 0.75), (X, 1.7, 0.1), (-X, 1.7, 0.1)):
                if abs(x + d[0] * l) > WX:
                    continue
                e = vec(x, FRONT[0] - 0.22, z) + d * l + UP * (h if d[2] < 0 else -h if d[2] > 0 else 0)
                a = vec(x, top - 1.5, z) + d * 0.08
                m.rod(bezier(a, vec(x, FRONT[0] - 0.9, z) + d * 0.2, e, 7), 0.035, PAINT, TEAL, 5)
                c = a + (e - a) * 0.45 + UP * 0.42 - d * 0.05
                q = np.linspace(0, TAU * 0.86, 9)
                m.rod([c + UP * np.cos(k) * 0.24 + d * np.sin(k) * 0.24 for k in q], 0.018, PAINT, TEAL, 4)

        for x in COLS:                                   # trusses
            m.girder(vec(x, FRONT[0] - 0.12, FRONT[1]), vec(x, RIDGE[0] - 0.12, RIDGE[1]), 0.22, 0.12, PAINT, TEAL)
            m.girder(vec(x, RIDGE[0] - 0.12, RIDGE[1]), vec(x, EAVE - 0.06, BACK), 0.22, 0.12, PAINT, TEAL)
            m.rod([vec(x, FRONT[0] - 0.2, FRONT[1]), vec(x, EAVE - 0.25, BACK)], 0.022, IRON, 0, 5)
            m.rod([vec(x, RIDGE[0] - 0.2, RIDGE[1]), vec(x, 9.62, RIDGE[1])], 0.018, IRON, 0, 4)
        for z in np.linspace(FRONT[1], BACK + 0.2, 6):
            m.bar(vec(-WX, float(rise(z)) - 0.06, z), vec(WX, float(rise(z)) - 0.06, z), 0.09, 0.11, PAINT, TEAL, caps=False)
        # Zinc, in sheets: the last bay to the east lies on the seats.
        xs = np.linspace(-WX - 0.3, WX + 0.3, 23)
        for a, b in (((BACK - 0.35), RIDGE[1]), (RIDGE[1], FRONT[1] + 0.12)):
            zs = np.linspace(a, b, 5 if a < RIDGE[1] - 1 else 4)
            P = np.array([[vec(x, float(rise(z)) + 0.03, z) for x in xs] for z in zs])
            cx, cz = (xs[1:] + xs[:-1]) / 2, (zs[1:] + zs[:-1]) / 2
            keep = np.array([[not (x > 9.0 + 1.4 * np.sin(z * 2.1)) and noise(np.array([[x * 0.5, 0, z * 0.7]]), 71)[0] > -0.52 for x in cx] for z in cz])
            keep |= np.array([[abs(x - 5.8) < 1.6 or abs(x) < 3.4 for x in cx] for z in cz])
            m.skin(P, ZINC, 0, back=(CORRODED, 0), keep=keep, wear=0.4, flip=up_is_front(P), solid=True, split=False)
        for x in np.arange(-WX, 8.6, 1.37):              # standing seams
            m.bar(vec(x, float(rise(BACK - 0.3)) + 0.05, BACK - 0.3), vec(x, RIDGE[0] + 0.05, RIDGE[1]), 0.03, 0.05, ZINC, 0, caps=False)
        m.bar(vec(-WX - 0.3, RIDGE[0] + 0.06, RIDGE[1]), vec(9.2, RIDGE[0] + 0.06, RIDGE[1]), 0.26, 0.07, ZINC, 0)
        # Awning of glass: ribs, purlins, gutter.
        ribs = np.linspace(-WX, WX, 33)
        at_ = lambda t: vec(0, FRONT[0] - 0.12 + (TIP[0] - FRONT[0] + 0.12) * t, FRONT[1] + (TIP[1] - FRONT[1]) * t)
        for i, x in enumerate(ribs):
            if 9.6 < x < 13.4 and i % 2:
                continue
            m.bar(at_(0) + X * x, at_(1) + X * x, 0.035, 0.07, PAINT, TEAL, caps=False)
        for t in (0.02, 0.5, 1.0):
            m.bar(at_(t) - X * WX, at_(t) + X * WX, 0.07, 0.09, PAINT, TEAL)
        m.rod([at_(1) - X * WX + UP * 0.02 + Z * 0.08, at_(1) + X * WX + UP * 0.02 + Z * 0.08], 0.075, ZINC, 0, 6)
        for i in range(32):
            for j in range(2):
                x0, x1 = ribs[i] + 0.02, ribs[i + 1] - 0.02
                if rng.random() < (0.30 if abs(ribs[i]) < 8 else 0.62):
                    continue
                a, b = at_(j / 2 + 0.02) + UP * 0.04, at_(j / 2 + 0.49) + UP * 0.04
                P = np.array([a + X * x0, a + X * x1, b + X * x1, b + X * x0])
                nn = unit(np.cross(P[1] - P[0], P[3] - P[0]))
                m.add(P, nn * np.sign(nn[1]), np.array([[x0, 0], [x1, 0], [x1, 1.7], [x0, 1.7]]), 0, [[0, 1, 2], [0, 2, 3]] if nn[1] > 0 else [[0, 2, 1], [0, 3, 2]], 0, 0, tan=X, surf="glass")
        c = (at_(0) + at_(1)) / 2
        d = unit(at_(1) - at_(0))
        for x0, x1 in ((-WX, 9.6),):
            m.collide_box(vec((x0 + x1) / 2, c[1], c[2]), X, unit(np.cross(d, X)), d, vec((x1 - x0) / 2, 0.04, np.linalg.norm(at_(1) - at_(0)) / 2))
        # Wooden lace under the gutter.
        for i in range(32):
            if rng.random() < 0.14 or 10.4 < ribs[i] < 12.5:
                continue
            x0, w = ribs[i] + 0.01, ribs[i + 1] - ribs[i] - 0.02
            p = [(0, 0), (w, 0)]
            for k in (2, 1, 0):
                cc, r = (k + 0.5) * w / 3, w / 6
                p += [(cc + r * np.cos(q), -0.32 - (0.12 if k == 1 else 0) - r * np.sin(q)) for q in np.linspace(0.05, np.pi - 0.05, 5)]
            m.cut(Polygon(p).buffer(0), at_(1) + X * x0 + Z * 0.02 + UP * -0.02, X, UP, 0.025, PWOOD, CREAM if i % 2 else BRICKRED, back=PWOOD, solid=False)
        # The board and the clock that is a wheel.
        O = vec(0, 10.42, FRONT[1] + 0.42)
        m.panel(O - X * 4.5 - UP * 0.68, X, UP, 9.0, 1.36, PWOOD, NAVY, 0.06, wear=0.4, tops=True)
        for y in (-0.62, 0.62):
            m.bar(O + UP * y - X * 4.5 + Z * 0.03, O + UP * y + X * 4.5 + Z * 0.03, 0.05, 0.07, PAINT, OCHRE)
        lettering(m, "VÉLODROME", O + Z * 0.012 - UP * 0.02, X, UP, 0.86, CREAM, gap=0.2)
        for x in (-4.3, -1.5, 1.5, 4.3):
            m.bar(vec(x, O[1] + 0.6, O[2] - 0.08), vec(x, 10.4, O[2] - 1.9), 0.07, 0.07, IRON, 0)
        K = vec(0, 12.62, O[2] - 0.05)
        gable = Polygon([(-2.3, -1.6), (2.3, -1.6), (2.3, -1.25), (1.72, -0.95), (1.62, 0.55), *[(1.55 * np.cos(q), 0.35 + 1.45 * np.sin(q)) for q in np.linspace(0.1, np.pi - 0.1, 11)], (-1.62, 0.55), (-1.72, -0.95), (-2.3, -1.25)])
        m.cut(gable, K, X, UP, 0.10, PWOOD, CREAM, back=PWOOD, solid=False)
        m.collide_box(K, X, UP, Z, vec(1.7, 1.6, 0.1))
        m.lathe(K + Z * 0.02, [(1.12, 0.0), (1.14, 0.05), (0.98, 0.06), (0.001, 0.05)], PAINT, WHITE, 28, axis=Z)
        m.wheel(K + Z * 0.13, Z, 1.18, 0.10, 12, PAINT, TEAL, rim=0.08, hub=0.13, spoke=0.025, sides=32)
        for q, l, w in ((TAU * (6 + 50 / 60) / 12, 0.55, 0.075), (TAU * 50 / 60, 0.88, 0.05)):      # ten to seven, for ever
            d = X * np.sin(q) + UP * np.cos(q)
            m.bar(K + Z * 0.2 - d * 0.16, K + Z * 0.2 + d * l, w, 0.02, PAINT, BLACK, up=Z)
        for k in range(12):
            d = X * np.sin(k * TAU / 12) + UP * np.cos(k * TAU / 12)
            m.bar(K + Z * 0.09 + d * 0.78, K + Z * 0.09 + d * 0.93, 0.05, 0.02, PAINT, BLACK, up=Z)
        for x in (-4.4, 4.4):                            # flag poles
            m.rod([vec(x, 10.2, O[2]), vec(x, 15.4, O[2])], 0.045, PAINT, CREAM, 6, taper=0.6)
            m.lathe(vec(x, 15.4, O[2]), [(0.03, 0), (0.09, 0.07), (0.07, 0.15), (0.001, 0.2)], BRASS, 0, 8)
        # The bay that came down: its sheets are a way up.
        P = np.array([[vec(x, y + 0.10 * np.sin(x * 1.7 + z), z) for x in np.linspace(9.6, 14.4, 5)] for y, z in ((2.35, -27.9), (4.35, -30.4), (6.3, -32.4), (8.6, -34.2), (EAVE + 0.05, -35.3))])
        P[:, :, 0] += np.linspace(0.5, 0, 5)[:, None] * 0.8
        m.skin(P, ZINC, 0, back=(CORRODED, 0), wear=0.6, flip=up_is_front(P), solid=True, split=False)
        for x in (9.9, 12.2, 14.3):
            m.bar(vec(x + 0.4, 2.1, -27.9), vec(x, 9.3, -35.2), 0.1, 0.16, PAINT, TEAL)
    with m.on("cloth"):
        for x, dye in ((-4.4, MADDER), (4.4, SAFFRON)):
            s, t = np.meshgrid(np.linspace(0, 1, 7), np.linspace(-1, 1, 3), indexing="ij")
            P = vec(x + 0.05, 14.75, O[2]) + (s * 1.9)[..., None] * unit(X + UP * -0.18) + UP * (t * 0.42 * (1 - s * 0.94))[..., None] + Z * (np.sin(s * 5.5) * 0.16 * s)[..., None]
            m.skin(P, CANVAS, dye, back=(CANVAS, dye), wear=0.0)
    for _ in range(90):                                  # moss cushions, grass in the gutter
        x, z = rng.uniform(-WX, 8.6), rng.choice([rng.uniform(BACK, BACK + 1.2), rng.uniform(RIDGE[1] - 1, RIDGE[1] + 0.6), rng.uniform(FRONT[1] - 0.5, FRONT[1])])
        m.tuft(vec(x, float(rise(z)) + 0.02, z), rng.uniform(0.25, 0.55))
    for x in np.arange(-14.6, 15, 0.8):
        if rng.random() < 0.55:
            m.tuft(at_(1) + X * x + UP * 0.05, rng.uniform(0.3, 0.6))
    m.spot("vista", vec(1.6, RIDGE[0] + 0.05, RIDGE[1] - 0.3))
    # Ivy: the whole north face at the east end, the columns, the awning.
    m.climb(vec(6.9, (EAVE + Y0) / 2, BACK - 0.47), -Z, X, 1.35, (EAVE - Y0) / 2, "ivy")
    m.leaves(vec(11.8, 2.4, BACK - 0.47), -Z, X, 1.3, 2.5)
    m.leaves(vec(-12.8, 2.6, BACK - 0.47), -Z, X, 1.6, 2.7)
    m.leaves(vec(-WX - 0.42, 3.0, -32.6), -X, Z, 2.0, 3.1)
    for x, l in ((-14.2, 3.2), (-8.6, 2.2), (8.6, 3.6), (14.2, 4.0)):
        m.curtain(vec(x, TIP[0] - 0.05, TIP[1] - 0.1), Z, 1.4, l)
    m.fringe(at_(1) - X * 6, at_(1) + X * 9, Z, 1.5, 1.0, 0.45)
    # Ladder of the lamplighter, from the promenade to a hatch of the roof.
    m.climb(vec(-11.7, (PROM + EAVE + 0.4) / 2, BACK + 0.12), Z, X, 0.55, (EAVE + 0.4 - PROM) / 2, "rungs")
    with m.on("wood"):
        for e in (-0.26, 0.26):
            m.limb([vec(-11.7 + e, PROM, BACK + 0.55), vec(-11.7 + e, EAVE + 1.1, BACK + 0.16)], [0.045, 0.04], TIMBER, 0, 6, wear=0.4)
        for k in range(16):
            t = (k + 0.7) / 16.5
            p = vec(-11.7, PROM + (EAVE + 1.1 - PROM) * t, BACK + 0.55 - 0.39 * t)
            m.rod([p - X * 0.29, p + X * 0.29], 0.022, TIMBER, 0, 5)
    m.anchor(vec(0, 14.6, O[2]))
    m.anchor(vec(-WX, 9.4, TIP[1]))
    m.anchor(vec(8.6, 9.3, TIP[1]))


def workshop(m):
    """Under the rows: the mechanic's bench, wheels on their hooks, oil cans, and the order of the last race."""
    rng = m.rng
    b0, b1 = vec(-11.6, 0, BACK + 0.45), vec(-6.0, 0, BACK + 0.45)
    y = Y0 + 0.92
    with m.on("wood"):
        for k in range(3):
            m.bar(b0 * [1, 0, 1] + vec(0, y, -0.22 + 0.24 * k), b1 * [1, 0, 1] + vec(0, y, -0.22 + 0.24 * k), 0.23, 0.07, BOARDS, wear=rng.uniform(0, 1))
        for x in (-11.4, -8.8, -6.2):
            for z in (-0.25, 0.3):
                m.bar(vec(x, Y0, BACK + 0.45 + z), vec(x, y - 0.03, BACK + 0.45 + z), 0.1, 0.1, TIMBER, wear=rng.uniform(0, 1), caps=False)
        m.bar(vec(-13.6, 2.35, -30.75), vec(-3.0, 2.35, -30.75), 0.05, 0.16, TIMBER, wear=0.4)       # rack along the inner wall
    m.collide_box(vec(-8.8, Y0 + 0.46, BACK + 0.45), X, UP, Z, vec(2.8, 0.47, 0.38))
    with m.steel():
        for i, x in enumerate(np.arange(-13.0, -3.4, 1.02)):
            m.bar(vec(x, 2.35, -30.8), vec(x, 2.35, -31.0), 0.02, 0.03, IRON, 0)
            if i in (2, 6):
                continue
            rim(m, vec(x, 2.02, -30.96 - 0.03 * (i % 2)), unit(Z + X * rng.uniform(-0.2, 0.2)), [BLACK, BRICKRED, CREAM, OLIVE][i % 4], bent=i == 4)
        c = vec(-10.9, y + 0.03, BACK + 0.55)            # the vice
        m.bar(c + UP * 0.1 - Z * 0.12, c + UP * 0.1 + Z * 0.16, 0.12, 0.2, CAST, 0)
        m.bar(c + UP * 0.22 + Z * 0.05, c + UP * 0.22 + Z * 0.22, 0.17, 0.09, CAST, 0)
        m.rod([c + UP * 0.12 + Z * 0.16, c + UP * 0.12 + Z * 0.42], 0.018, IRON, 0, 6)
        m.rod([c + UP * 0.02 + Z * 0.4, c + UP * 0.22 + Z * 0.4], 0.01, IRON, 0, 4)
        for x, h, r in ((-9.9, 0.2, 0.06), (-9.7, 0.14, 0.05), (-7.0, 0.24, 0.07)):       # oil cans with long spouts
            p = vec(x, y + 0.035, BACK + 0.3)
            m.lathe(p, [(r, 0), (r, h * 0.55), (r * 0.25, h * 0.9), (0.012, h * 1.1), (0.008, h * 1.9)], BRASS if x < -9.8 else COPPER, 0, 10)
        for k in range(9):
            p = vec(-9.2 + rng.uniform(-0.35, 1.7), y + 0.045, BACK + 0.5 + rng.uniform(-0.2, 0.2))
            q = rng.uniform(0, np.pi)
            m.bar(p, p + vec(np.cos(q), 0, np.sin(q)) * rng.uniform(0.12, 0.26), 0.025, 0.012, IRON, 0)
        for x0_, x1_ in ((-11.85, -11.0), (-9.55, -8.65), (-7.15, -6.05)):       # shelves between the windows: tins, jars, glue
            m.bar(vec(x0_, 2.05, BACK + 0.13), vec(x1_, 2.05, BACK + 0.13), 0.24, 0.03, PWOOD, SAGE, wear=0.5)
            x = x0_ + 0.1
            while x < x1_ - 0.06:
                r = rng.uniform(0.035, 0.065)
                h = rng.uniform(0.09, 0.2)
                m.lathe(vec(x + r, 2.066, BACK + 0.13), [(r, 0), (r, h), (r * 0.86, h + 0.012), (0.001, h + 0.014)], PAINT, [BRICKRED, TEAL, OCHRE, CREAM, NAVY][rng.integers(5)], 9)
                x += r * 2 + rng.uniform(0.02, 0.09)
        # Slate on the wall: the running order.
        O = vec(-3.4, 1.85, BACK + 0.03)
        m.panel(O - X * 0.9 - UP * 0.55, X, UP, 1.8, 1.1, PAINT, BLACK, 0.03, wear=0.3)
    with m.on("wood"):
        for a, b in ((vec(-4.36, 1.27, BACK + 0.04), vec(-2.44, 1.27, BACK + 0.04)), (vec(-4.36, 2.43, BACK + 0.04), vec(-2.44, 2.43, BACK + 0.04)), (vec(-4.33, 1.27, BACK + 0.04), vec(-4.33, 2.43, BACK + 0.04)), (vec(-2.47, 1.27, BACK + 0.04), vec(-2.47, 2.43, BACK + 0.04))):
            m.bar(a, b, 0.05, 0.07, TIMBER, up=Z, wear=0.5)
    with m.fine():
        for i, t in enumerate(("JOSSE", "SON FRÈRE", "UN CHEVREUIL")):
            lettering(m, t, vec(-3.4, 2.18 - 0.3 * i, BACK + 0.034), X, UP, 0.15, WHITE, t=0.004)
    m.glow(vec(-8.5, 2.0, -33.0), 1.7, 7.0, (1.0, 0.90, 0.72))
    m.glow(vec(0, 2.0, -33.0), 1.2, 6.0, (0.95, 0.95, 0.85))
    m.glow(vec(-4.0, 8.0, -31.0), 0.8, 9.0, (0.95, 0.98, 1.0))
    m.spot("bench", vec(-8.4, y + 0.04, BACK + 0.45))
    m.spot("relic", vec(-8.4, Y0 + 1.1, BACK + 1.3))
    m.spot("stand_a", vec(-12.6, Y0, -32.4))
    m.spot("stand_b", vec(-5.0, Y0, -32.2))
    m.pick("copper", -12.9, Y0, -34.6)


def rim(m, c, axis, tint, r=0.34, bent=False):
    """A bicycle wheel."""
    axis = unit(axis)
    x = unit(np.cross(UP, axis))
    y = np.cross(axis, x)
    q = np.linspace(0, TAU, 23)
    k = 1 + (0.09 * np.sin(q * 2) if bent else 0 * q)
    m.rod([c + (x * np.cos(t) + y * np.sin(t)) * r * s + axis * (0.05 * np.sin(2 * t) if bent else 0) for t, s in zip(q, k)], 0.017, PAINT, tint, 5)
    with m.fine():
        for t in np.linspace(0, TAU, 13)[:-1]:
            m.rod([c + axis * 0.02 * (1 if int(t * 10) % 2 else -1), c + (x * np.cos(t) + y * np.sin(t)) * r * 0.97], 0.003, IRON, 0, 3)
        m.rod([c - axis * 0.05, c + axis * 0.05], 0.018, CAST, 0, 6)


# ================================================================ the judges' tower

def tower(m):
    rng = m.rng
    x0, x1, z0, z1 = -2.3, 2.3, 26.3, 29.3
    g = 0.0
    A, B, C = 3.0, 6.9, 9.6                              # balcony, lookout, eaves
    with m.on("wood"):
        for x in (x0, x1):
            for z in (z0, z1):
                m.bar(vec(x, g - 0.3, z), vec(x, C, z), 0.2, 0.2, TIMBER, wear=rng.uniform(0, 1), caps=False)
                m.collide_box(vec(x, C / 2, z), X, UP, Z, vec(0.1, C / 2, 0.1))
        for y in (A, B, C):
            for z in (z0, z1):
                m.bar(vec(x0 - 0.25, y - 0.18, z), vec(x1 + 0.25, y - 0.18, z), 0.14, 0.2, TIMBER, wear=rng.uniform(0, 1))
            for x in (x0, x1):
                m.bar(vec(x, y - 0.18, z0 - 0.2), vec(x, y - 0.18, z1 + 0.2), 0.14, 0.2, TIMBER, wear=rng.uniform(0, 1))
        for x in (x0, x1):
            m.bar(vec(x, 0.2, z0), vec(x, A - 0.4, z1), 0.07, 0.15, TIMBER, wear=rng.uniform(0, 1), caps=False)
            m.bar(vec(x, 0.2, z1), vec(x, A - 0.4, z0), 0.07, 0.15, TIMBER, wear=rng.uniform(0, 1), caps=False)
            m.bar(vec(x, A + 0.1, z0), vec(x, B - 0.4, z1), 0.07, 0.15, TIMBER, wear=rng.uniform(0, 1), caps=False)
        for y, zz0, hole in ((A, z0 - 1.1, False), (B, z0 - 0.15, True)):
            n = 14
            for k in range(n):
                z = zz0 + (z1 + 0.15 - zz0) * (k + 0.5) / n
                a, b = x0 - 0.15, x1 + 0.15
                if hole and z > z1 - 1.25:
                    b = x1 - 1.15
                m.bar(vec(a, y - 0.03, z), vec(b, y - 0.03, z), (z1 + 0.15 - zz0) / n * 0.95, 0.05, BOARDS, wear=rng.uniform(0, 1))
            if hole:
                m.collide_box(vec(0, y - 0.05, (zz0 + z1 - 1.25) / 2), X, UP, Z, vec(x1 + 0.15, 0.05, (z1 - 1.25 - zz0) / 2))
                m.collide_box(vec((x0 - 0.15 + x1 - 1.15) / 2, y - 0.05, z1 - 0.55), X, UP, Z, vec((x1 - 1.15 - x0 + 0.15) / 2, 0.05, 0.7))
            else:
                m.collide_box(vec(0, y - 0.05, (zz0 + z1 + 0.15) / 2), X, UP, Z, vec(x1 + 0.15, 0.05, (z1 + 0.15 - zz0) / 2))
        # Stairs from the grass, on the south side.
        a, b = vec(-4.6, 0.0, z1 + 0.85), vec(0.4, A, z1 + 0.85)
        for e in (-0.5, 0.5):
            m.bar(a + Z * e, b + Z * e, 0.07, 0.26, TIMBER, wear=rng.uniform(0, 1))
        for k in range(15):
            p = a + (b - a) * (k + 0.7) / 15
            m.bar(p - Z * 0.5, p + Z * 0.5, 0.30, 0.04, BOARDS, up=UP, wear=rng.uniform(0, 1))
        d = b - a
        yy = unit(np.cross(Z, d))
        yy = yy * np.sign(yy[1])
        m.collide_box((a + b) / 2 + UP * 0.12, Z, yy, unit(d), vec(0.5, 0.05, np.linalg.norm(d) / 2 + 0.1))
        m.bar(vec(0.4, A - 0.03, z1 + 0.85), vec(1.7, A - 0.03, z1 + 0.85), 1.05, 0.06, BOARDS, wear=0.5, solid=True)
        for p, q in (((x0, z0 - 1.05), (x1, z0 - 1.05)), ((x0, z0 - 1.05), (x0, z1)), ((x1, z0 - 1.05), (x1, z1))):
            for h in (0.55, 1.0):
                m.bar(vec(p[0], A + h, p[1]), vec(q[0], A + h, q[1]), 0.06, 0.08, TIMBER, wear=rng.uniform(0, 1))
        for p, q in (((x0, z0), (x1, z0)), ((x0, z0), (x0, z1)), ((x1, z0), (x1, z1)), ((x0, z1), (x1, z1))):
            m.bar(vec(p[0], B + 0.95, p[1]), vec(q[0], B + 0.95, q[1]), 0.06, 0.08, TIMBER, wear=rng.uniform(0, 1))
            m.collide_box(vec((p[0] + q[0]) / 2, B + 0.5, (p[1] + q[1]) / 2), X, UP, Z, vec(abs(p[0] - q[0]) / 2 + 0.03, 0.48, abs(p[1] - q[1]) / 2 + 0.03))
        # Ladder to the lookout.
        L = vec(x1 - 1.18, 0, z1 - 0.55)
        for e in (-0.25, 0.25):
            m.limb([L + UP * A + Z * e, L + UP * (B + 0.9) + Z * e], [0.045, 0.04], TIMBER, 0, 6, wear=0.6)
        for k in range(15):
            p = L + UP * (A + 0.25 + 0.3 * k)
            m.rod([p - Z * 0.28, p + Z * 0.28], 0.022, TIMBER, 0, 5)
        m.collide_box(L + UP * (A + B) / 2, Z, UP, X, vec(0.3, (B - A) / 2, 0.03))
        m.climb(L + UP * (A + B) / 2 + X * 0.03, X, Z, 0.5, (B - A) / 2 + 0.05, "rungs")
    with m.steel():
        # Board of the results, towards the stand; Roman figures, as on clocks.
        O = vec(0, 5.36, z0 - 0.12)
        m.panel(O + X * 2.75 - UP * 1.35, -X, UP, 5.5, 2.7, PWOOD, NAVY, 0.05, wear=0.35, tops=True)
        m.collide_box(O, X, UP, Z, vec(2.75, 1.35, 0.05))
        for y in (-1.32, 0.62, 1.32):
            m.bar(O + UP * y + X * 2.75 - Z * 0.03, O + UP * y - X * 2.75 - Z * 0.03, 0.04, 0.06, PAINT, OCHRE)
        for i, (t, h, c) in enumerate((("DERNIER DIMANCHE", 0.40, OCHRE), ("I  JOSSE", 0.38, CREAM), ("II  SON FRÈRE", 0.38, CREAM), ("III  UN CHEVREUIL", 0.38, CREAM))):
            lettering(m, t, O + UP * (0.97 - i * 0.62 + (0.06 if i else 0)) - Z * 0.012, -X, UP, h, c)
        m.hip(x0 - 0.7, z0 - 0.7, x1 + 0.7, z1 + 0.7, C, 1.5, ZINC, 0, fascia=(PAINT, BRICKRED))
        top = vec(0, C + 1.5, (z0 + z1) / 2)
        m.rod([top, top + UP * 2.6], 0.045, PAINT, CREAM, 6, taper=0.6)
        m.lathe(top + UP * 2.6, [(0.03, 0), (0.09, 0.07), (0.07, 0.15), (0.001, 0.2)], BRASS, 0, 8)
        # Bell of the last lap, under the balcony's bracket.
        c = vec(1.75, A + 1.62, z0 - 1.05)
        m.bar(vec(1.75, A, z0 - 1.05), vec(1.75, A + 2.1, z0 - 1.05), 0.09, 0.09, PAINT, TEAL)
        m.rod(bezier(vec(1.75, A + 1.6, z0 - 1.05), vec(1.75, A + 2.2, z0 - 1.05), vec(1.75, A + 2.05, z0 - 1.75), 6), 0.028, PAINT, TEAL, 5)
        c = vec(1.75, A + 1.48, z0 - 1.72)
        m.lathe(c, [(0.24, 0.0), (0.235, 0.05), (0.18, 0.14), (0.145, 0.30), (0.12, 0.42), (0.06, 0.47), (0.03, 0.56)], BRASS, 0, 16)
        m.lathe(c, [(0.10, 0.4), (0.21, 0.02)][::-1], BRASS, 0, 16)
        m.rod([c + UP * 0.35, c - UP * 0.06], 0.012, IRON, 0, 5)
        m.lathe(c - UP * 0.11, [(0.001, 0), (0.035, 0.03), (0.001, 0.07)], IRON, 0, 8)
    with m.on("wood"):
        m.rod([c - UP * 0.1, c - UP * 0.6 + Z * 0.1, c - UP * 0.95 + Z * 0.45], 0.012, CANVAS, 3, 5)
    m.spot("bell", c)
    m.spot("ringer", vec(1.2, A + 1.0, z0 - 0.55))
    m.spot("lookout", vec(-0.6, B, (z0 + z1) / 2))
    m.anchor(vec(0, C + 1.4, z0 - 0.4))
    m.leaves(vec(x0 - 0.1, 2.6, 27.8), -X, Z, 1.4, 2.8)
    m.curtain(vec(-2.2, A - 0.1, z0 - 1.1), -Z, 1.6, 2.2)
    m.fringe(vec(x0 - 0.6, C, z0 - 0.7), vec(x1 + 0.6, C, z0 - 0.7), -Z, 1.1, 0.8, 0.5)


def bunting(m):
    """Two strings of flags from the clock to the tower."""
    rng = m.rng
    a0 = vec(0, 13.6, FRONT[1] + 0.4)
    dyes = [MADDER, RAWCREAM, INDIGO, SAFFRON]
    for a, b, sag in ((vec(-4.4, 15.2, FRONT[1] + 0.4), vec(-2.3, 9.4, 25.6), 2.6), (vec(4.4, 15.2, FRONT[1] + 0.4), vec(2.3, 9.4, 25.6), 3.1)):
        t = np.linspace(0, 1, 25)[:, None]
        p = a * (1 - t) + b * t - UP * sag * 4 * t * (1 - t)
        with m.on("wood"):
            m.rod(p, 0.012, CANVAS, 3, 3)
        with m.on("cloth"):
            for i in range(24):
                for f in (0.25, 0.75):
                    if rng.random() < 0.30:
                        continue
                    c = p[i] * (1 - f) + p[i + 1] * f
                    d = unit(p[i + 1] - p[i])
                    k = rng.normal(0, 0.12)
                    tri = np.array([c - d * 0.24, c + d * 0.24, c - UP * 0.62 + X * k])
                    n = unit(np.cross(tri[1] - tri[0], tri[2] - tri[0]))
                    dye = dyes[rng.integers(4)]
                    uv = [[0, 0.6], [0.48, 0.6], [0.24, 0]]
                    m.add(tri, n, uv, CANVAS, [[0, 1, 2]], 0.0, dye, tan=d)
                    m.add(tri, -n, uv, CANVAS, [[0, 2, 1]], 0.0, dye, tan=-d)


def nature(m):
    """What took the ring back: ivy on the trestles, saplings in the gaps, flowers against the kerb."""
    rng = m.rng
    # Ivy wall of the west bend: up the trestles to the rim.
    for deg, hw, look in ((178, 1.5, True), (156, 1.3, False), (240, 1.4, False)):
        u = float(bend_u(deg))
        top, _, t = deck(u, WIDE + 0.12)
        n = vec(path(u)[2], 0, path(u)[3])
        g = float(ground(top[0], top[2]))
        c = vec(top[0], (top[1] + g) / 2, top[2]) + n * 0.12
        if look:
            m.climb(c, n, t, hw, (top[1] - g) / 2, "ivy")
            m.collide_box(c - n * 0.1, t, UP, n, vec(hw, (top[1] - g) / 2, 0.06))
        else:
            m.leaves(c, n, t, hw, (top[1] - g) / 2)
    for deg, w, s in ((203, 5.0, 0.62), (214, 6.2, 0.5), (31, 7.6, 0.6), (56, 8.4, 0.72)):
        p = deck(float(bend_u(deg)), w)[0]
        m.tree(vec(p[0], ground(p[0], p[2]) - 0.1, p[2]), s)
    n = 1500
    u, w = rng.uniform(0, LOOP, n), rng.uniform(0, 1, n)
    x, z, nx, nz, t = path(u)
    for i in range(n):                                   # against the kerb, and under the lace of the west bend
        if w[i] < 0.62:
            d = -rng.uniform(0.05, 0.9)
        elif x[i] < -9 or w[i] < 0.8:
            d = 6.6 + rng.uniform(0, 2.0)
        else:
            continue
        a, b = x[i] + nx[i] * d, z[i] + nz[i] * d
        if d > 0 and (abs(a) < 16 and b < -24 or b > 24 and abs(a) < 6):
            continue
        if noise(np.array([[a * 0.22, 0, b * 0.22]]), 81)[0] < -0.16:
            continue
        p = vec(a, float(ground(a, b)) - 0.03, b)
        z_ = rng.random()
        if z_ < 0.55:
            m.tuft(p, rng.uniform(0.6, 1.2))
        else:
            m.bloom(["fern", "daisy", "foxglove", "nettle", "clover", "lupin", "gazania"][rng.choice(7, p=(0.2, 0.2, 0.18, 0.08, 0.14, 0.12, 0.08))], p, rng.uniform(0.7, 1.15))
    for _ in range(110):                                 # through the boards of the gaps
        a, b, k0 = GAPS[rng.integers(2)]
        c = deck(rng.uniform(a, b), rng.uniform(3.4 if k0 else 0.5, 9.0))[0]
        if not k0 and abs(np.degrees(np.arctan2(c[2], c[0] - 9)) - 42) < 6:
            continue
        p = vec(c[0], float(ground(c[0], c[2])) - 0.03, c[2])
        m.bloom(["fern", "foxglove", "hogweed", "goldenrod", "fern"][rng.integers(5)], p, rng.uniform(0.8, 1.3))
    for _ in range(170):                                 # tufts between the planks
        q = deck(rng.uniform(0, LOOP), rng.uniform(0.1, 6.9))
        if noise((q[0] * 0.2)[None], 91)[0] > 0.12:
            m.tuft(q[0] - UP * 0.04, rng.uniform(0.22, 0.45))
    for k, deg, w in (("herb", 30, 9.0), ("mushroom", 200, 5.5), ("mushroom", 170, 5.6), ("herb", 118, 9.5)):
        c = deck(float(bend_u(deg)), w)[0]
        m.pick(k, c[0], float(ground(c[0], c[2])), c[2])
    m.pick("honey", 13.2, PROM + 0.0, BACK + 0.7)
    for deg in (150, 200, 262, -50, -12):
        m.anchor(deck(float(bend_u(deg)), WIDE, 1.1)[0])


def velodrome(out):
    m = Works(91)
    boards(m)
    trestles(m)
    hoardings(m)
    stand(m)
    border(m)
    roof(m)
    workshop(m)
    tower(m)
    bunting(m)
    nature(m)
    m.foot(-15.5, -36.2, 31.0, 10.0)
    m.foot(-2.6, 25.2, 5.2, 5.2)
    m.finish(out, "velodrome", rays=28, ground=True, cell=30.0, reach=4.0)


def wheel(out):
    """Its wheel alone, around the origin."""
    m = Works(95)
    with m.steel():
        rim(m, vec(0, 0, 0), Z, BLACK)
    m.finish(out, "velo_roue", rays=12, ground=False, cell=0, reach=0.6)


def cranks(m, p):
    q = np.linspace(0, TAU, 17)
    m.rod([p + (X * np.cos(t) + UP * np.sin(t)) * 0.09 + Z * 0.055 for t in q], 0.007, IRON, 0, 4)
    for e, d in ((1, vec(0.12, -0.11, 0)), (-1, vec(-0.12, 0.11, 0))):
        m.rod([p + Z * e * 0.07, p + d + Z * e * 0.08], 0.009, IRON, 0, 5)
        m.bar(p + d + Z * e * 0.09, p + d + Z * e * 0.17, 0.07, 0.018, IRON, 0)


def pedals(out):
    m = Works(96)
    with m.steel():
        cranks(m, vec(0, 0, 0))
        for t in np.linspace(0, TAU, 6)[:-1]:
            m.rod([Z * 0.055, (X * np.cos(t) + UP * np.sin(t)) * 0.09 + Z * 0.055], 0.007, IRON, 0, 4)
    m.finish(out, "velo_pedalier", rays=12, ground=False, cell=0, reach=0.6)


def velo(out, whole_=True):
    """A racing bicycle of the time; its frame takes the paint of the copy (OWN)."""
    m = Works(93)
    with m.steel():
        R = 0.34
        a, b = vec(-0.52, R, 0), vec(0.52, R, 0)
        if whole_:
            rim(m, a, Z, BLACK)
            rim(m, b, Z, BLACK)
        s, h, p = vec(-0.17, 0.82, 0), vec(0.36, 0.80, 0), vec(-0.07, 0.30, 0)
        for q, w, r in ((s, h, 0.014), (h - UP * 0.1, p, 0.016), (s, p, 0.014)):
            m.rod([q, w], r, PAINT, OWN, 6)
        for e in (-0.05, 0.05):
            m.rod([p, a + Z * e], 0.009, PAINT, OWN, 5)
            m.rod([s, a + Z * e], 0.008, PAINT, OWN, 5)
            m.rod([h - UP * 0.16, h - UP * 0.2 + X * 0.03 + Z * e, b + Z * e], 0.010, PAINT, OWN, 5)
        m.rod([h - UP * 0.16, h + UP * 0.09 - X * 0.02], 0.017, PAINT, OWN, 6)
        m.rod([h + UP * 0.09 - X * 0.02, h + UP * 0.10 + X * 0.07], 0.013, BRASS, 0, 6)
        for e in (-1, 1):                                # dropped bars
            c = h + UP * 0.10 + X * 0.07
            m.rod([c, c + Z * e * 0.19, c + Z * e * 0.21 + X * 0.08 - UP * 0.02, c + Z * e * 0.21 + X * 0.07 - UP * 0.13, c + Z * e * 0.21 - X * 0.05 - UP * 0.15], 0.011, BRASS, 0, 5)
        m.rod([s, s + UP * 0.12 - X * 0.02], 0.012, IRON, 0, 6)
        if whole_:
            cranks(m, p)
        for e in (0.085, -0.085):                        # the chain
            m.rod([p + UP * e + Z * 0.055, a + UP * e * 0.4 + Z * 0.055], 0.005, IRON, 0, 3)
    with m.on("wood"):
        c = s + UP * 0.14 - X * 0.02
        m.limb([c - X * 0.13, c - X * 0.06 + UP * 0.012, c + X * 0.05, c + X * 0.15 - UP * 0.01], [0.055, 0.072, 0.035, 0.018], CANVAS, 0, 8, flat=0.42)
    m.finish(out, "velo" if whole_ else "velo_cadre", rays=16, ground=True, cell=0, reach=1.0)


def loin(out):
    m = Works(94)
    with m.steel():
        us, ws = np.linspace(0, LOOP, 41), np.array([0, WIDE])
        P = deck(us[:, None], ws[None])[0]
        m.skin(P, BONE, 0, flip=up_is_front(P), back=(CORRODED, BROWN), keep=whole(us, ws), wear=0.3)
        for x0, x1, y0, y1, z0, z1, l, t in ((-WX, WX, -0.5, EAVE, BACK - 0.4, BACK, LIMEWASH, CREAM), (-WX - 0.4, -WX, -0.5, 7, BACK, F, LIMEWASH, CREAM), (WX, WX + 0.4, -0.5, 7, BACK, F, LIMEWASH, CREAM), (-2.3, 2.3, 3.7, 6.4, 26.2, 26.4, PAINT, NAVY)):
            m.bar(vec(x0, (y0 + y1) / 2, (z0 + z1) / 2), vec(x1, (y0 + y1) / 2, (z0 + z1) / 2), z1 - z0, y1 - y0, l, t)
        m.pitch(vec(-WX, row(0)[0], F), vec(WX, row(0)[0], F), vec(WX, PROM, row(7)[1]), vec(-WX, PROM, row(7)[1]), PALE, 0, back=None, n=(2, 2), solid=False)
        m.pitch(vec(-WX, FRONT[0], FRONT[1]), vec(9, FRONT[0], FRONT[1]), vec(9, *RIDGE), vec(-WX, *RIDGE), ZINC, 0, n=(2, 2), solid=False)
        m.pitch(vec(9, EAVE, BACK - 0.3), vec(-WX, EAVE, BACK - 0.3), vec(-WX, *RIDGE), vec(9, *RIDGE), ZINC, 0, n=(2, 2), solid=False)
        for x in COLS:
            m.bar(vec(x, 2, FRONT[1]), vec(x, 9.7, FRONT[1]), 0.2, 0.2, PAINT, TEAL, caps=False)
        m.panel(vec(-4.5, 9.7, FRONT[1] + 0.4), X, UP, 9.0, 1.4, PAINT, NAVY, 0.06)
        m.panel(vec(-1.6, 11.0, FRONT[1] + 0.4), X, UP, 3.2, 3.0, PAINT, CREAM, 0.06)
        for x in (-2.3, 2.3):
            for z in (26.3, 29.3):
                m.bar(vec(x, -0.2, z), vec(x, 9.6, z), 0.22, 0.22, CORRODED, BROWN, caps=False)
        m.hip(-3.0, 25.6, 3.0, 30.0, 9.6, 1.5, ZINC, 0, solid=False)
        q = np.linspace(-90, 21, 14)
        r = np.array([0.0, 1.5, 7.3, 9.6]) + R1
        y, _, (x, z) = slope(r[:, None], q[None])
        P = np.stack([x, y, z], -1)
        m.skin(P, ROCK, OLIVE, flip=up_is_front(P), wear=0.2)
    m.finish(out, "velodrome_loin", rays=12, ground=True, cell=0, reach=6.0)


MODELS = {"velodrome": velodrome, "velodrome_terre": terraces, "velo": velo, "velodrome_loin": loin, "velo_cadre": lambda out: velo(out, False), "velo_roue": wheel, "velo_pedalier": pedals}

if __name__ == "__main__":
    run(MODELS)
