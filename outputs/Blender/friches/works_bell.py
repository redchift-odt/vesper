"""La Grande Cloche (70, 805): the bell that called the whole country home, lying in the tall grass where it
rolled. Thirty metres of bronze on its side, the mouth towards the sea and held by a rose window of brambles,
a breach in its north flank, and inside a nave with a mirror of water, the last founders' scaffold, and the
clapper they had hoisted and never let go.

    python works_bell.py <raw folder> [name ...]          then sites/works/bake.gd

Everything is written in the bell's own measures: v metres from the mouth along the axis, a degrees round it
(0 = the belly on the ground, 90 = north flank, 180 = the crest, 270 = south flank).
"""
import numpy as np
import shapely
import shapely.affinity
from mapbox_earcut import triangulate_float64
from shapely.geometry import LineString, Point, Polygon, box as rect

from camp_models import BOARDS, CANVAS, TIMBER
from ruinlib import _polys
from works_letters import compose
from works_lib import *

LAND = Land("cloche")
PSI, DIP = np.radians(14.0), np.radians(9.0)             # the crown points west-south-west and dips a little
RM, KV, RU = 17.0, 18.4, 13.0                            # radius of the mouth, length per unit, radius that measures u
K = vec(-np.cos(PSI) * np.cos(DIP), -np.sin(DIP), np.sin(PSI) * np.cos(DIP))
KH = vec(-np.cos(PSI), 0, np.sin(PSI))
N0 = vec(-np.sin(PSI), 0, -np.cos(PSI))                  # sideways, towards the village
U0 = unit(UP - K * K[1])
M = vec(13.4, 15.9, 0.66)                                # centre of the mouth
V1 = 27.6                                                # where the flank ends and the head begins
LEVEL = 3.2                                              # water inside
SILL = 3.75

PROFILE = np.array([(0, 1.0), (0.06, 0.985), (0.13, 0.942), (0.2, 0.895), (0.32, 0.84), (0.45, 0.79), (0.7, 0.715), (0.95, 0.665), (1.15, 0.64), (1.3, 0.622), (1.40, 0.59), (1.47, 0.54), (1.5, 0.515)]) * [KV, RM]
HEAD = np.array([(0, 29.72), (2.0, 29.68), (4.8, 29.38), (7.1, 28.72), (8.1, 28.18), (8.76, 27.6)])      # (distance from the axis, v)
TOMB, RAW = 0, 1                                         # tints of the bronze: weathered, struck and handled


def _slopes(x, y):
    d = np.diff(y) / np.diff(x)
    m = np.concatenate([[d[0]], np.where(d[1:] * d[:-1] > 0, 2 * d[1:] * d[:-1] / np.where(d[1:] + d[:-1] == 0, 1, d[1:] + d[:-1]), 0), [d[-1]]])
    return m


def curve(q, x, y, m):
    """Monotone cubic through points: no wave where the bell is straight."""
    q = np.asarray(q, float)
    i = np.clip(np.searchsorted(x, q) - 1, 0, len(x) - 2)
    h = x[i + 1] - x[i]
    t = (q - x[i]) / h
    return y[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * h * t * (1 - t) ** 2 + y[i + 1] * t * t * (3 - 2 * t) + m[i + 1] * h * t * t * (t - 1)


PM = _slopes(PROFILE[:, 0], PROFILE[:, 1])
HM = _slopes(HEAD[:, 0], HEAD[:, 1])


def radius(v):
    return curve(np.clip(v, 0, V1), PROFILE[:, 0], PROFILE[:, 1], PM)


def head(r):
    return curve(np.clip(r, 0, HEAD[-1, 0]), HEAD[:, 0], HEAD[:, 1], HM)


def thick(v):
    return 0.62 + 0.75 * np.exp(-((np.asarray(v, float) - 2.0) / 1.7) ** 2)


def spoke(a):
    """Direction away from the axis, and the way a grows."""
    a = np.radians(np.asarray(a, float))[..., None]
    return -U0 * np.cos(a) + N0 * np.sin(a), U0 * np.sin(a) + N0 * np.cos(a)


def skin_at(v, a, h=0.0):
    """Point of the outer skin (h metres above it) and its normal."""
    v, a, h = np.broadcast_arrays(np.asarray(v, float), np.asarray(a, float), np.asarray(h, float))
    e, _ = spoke(a)
    n = unit(e - K * ((radius(v + 0.05) - radius(v - 0.05)) / 0.1)[..., None])
    return M + K * v[..., None] + e * radius(v)[..., None] + n * h[..., None], n


def inner(v, a, h=0.0):
    """Same, on the inner skin; h goes towards the axis."""
    p, n = skin_at(v, a)
    return p - n * (thick(v) + h)[..., None], -n


def ua(a):
    return np.radians(270.0 - np.asarray(a, float)) * RU


def au(u):
    return 270.0 - np.degrees(np.asarray(u, float) / RU)


def warp(uv, depth):
    v = uv[:, 1]
    a = au(uv[:, 0])
    p, n = skin_at(v, a)
    _, t = spoke(a)
    return p - n * (np.asarray(depth) * thick(v))[:, None], -t, np.cross(n, -t), n


def raised(h):
    """Reliefs standing h above the outer skin."""
    def f(uv, depth):
        p, n = skin_at(uv[:, 1], au(uv[:, 0]))
        _, t = spoke(au(uv[:, 0]))
        return p + n * (h - np.asarray(depth))[:, None], -t, np.cross(n, -t), n
    return f


def raised_in(h):
    """Same on the inner skin, read from inside: u runs the other way (a = u / RU)."""
    def f(uv, depth):
        a = np.degrees(uv[:, 0] / RU)
        p, n = inner(uv[:, 1], a)
        _, t = spoke(a)
        return p + n * (h - np.asarray(depth))[:, None], t, np.cross(n, t), n
    return f


def W3(L, y, q=0.0):
    """Point given along the nave (from the mouth), by its height and to the side (north > 0)."""
    L, y, q = np.broadcast_arrays(np.asarray(L, float), np.asarray(y, float), np.asarray(q, float))
    return vec(M[0], 0, M[2]) + KH * L[..., None] + UP * y[..., None] + N0 * q[..., None]


def belly(L, q, inside=True, top=False):
    """Height of the wall under (or above) a point of the nave; nan outside the bell."""
    L, q = np.broadcast_arrays(np.asarray(L, float), np.asarray(q, float))
    s = -1.0 if top else 1.0
    v = L / np.cos(DIP)
    for _ in range(12):
        r = radius(v) - (thick(v) if inside else 0)
        w = np.sqrt(np.maximum(r * r - q * q, 0))
        v = np.clip((L + s * w * np.sin(DIP)) / np.cos(DIP), 0, V1)
    r = radius(v) - (thick(v) if inside else 0)
    w = np.sqrt(np.maximum(r * r - q * q, 0))
    y = M[1] - v * np.sin(DIP) - s * w * np.cos(DIP)
    return np.where(np.abs(q) < r, y, np.nan), v


def ground(x, z):
    return LAND(x, z) - LAND.y


# ================================================================ the wounds

def blade(pts, width, seed, rough=0.16, step=0.34, saw=1.0):
    """Jagged opening along a path [(a, v), ...]; width in metres at each point."""
    p = np.array([(ua(a), v) for a, v in pts], float)
    w = np.broadcast_to(np.asarray(width, float), len(p))
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    n = max(4, int(d[-1] / step))
    s = np.linspace(0, d[-1], n + 1)
    c = np.stack([np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], 1)
    c = c + np.stack([noise(np.stack([s * 0.9, 0 * s, 0 * s + seed + k * 9.1], 1), seed + k) for k in range(2)], 1) * min(0.45, w.max() * 0.35)
    t = np.gradient(c, axis=0)
    nrm = np.stack([-t[:, 1], t[:, 0]], 1) / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
    out = []
    for k, sgn in enumerate((1, -1)):
        j = noise(np.stack([s * 2.3, 0 * s + 5.0 * k, 0 * s + seed], 1), seed + 20) * 1.5 + noise(np.stack([s * 6.1, 0 * s + 5.0 * k, 0 * s + seed], 1), seed + 21) * 0.8 * saw
        j = j + np.where(noise(np.stack([s * 0.8, 0 * s + 3.0 * k, 0 * s + seed + 9], 1), seed + 22) > 0.12, 1.6, 0) * (1.0 - saw)
        half = np.interp(s, d, w) / 2
        out.append(c + nrm * (sgn * (half + np.minimum(rough, half * 0.9) * j))[:, None])
    g = Polygon(np.concatenate([out[0], out[1][::-1]])).buffer(0)
    return max(_polys(g), key=lambda q: q.area)


def bite(a, v, ra, rv, seed, n=22, rough=0.22):
    """Rough round hole; radii in metres."""
    q = np.linspace(0, TAU, n, endpoint=False)
    k = 1 + noise(np.stack([np.cos(q) * 1.7, np.sin(q) * 1.7, 0 * q + seed], 1), seed) * rough * 2.2 + noise(np.stack([np.cos(q) * 5, np.sin(q) * 5, 0 * q + seed], 1), seed + 3) * rough
    return Polygon(np.stack([ua(a) + np.cos(q) * ra * k * RU / radius(v), v + np.sin(q) * rv * k], 1)).buffer(0)


EXIT = (197.0, 15.9)                                     # (a, v) of the hole where the scaffold comes out
BREACH = blade([(22, 15.6), (32, 15.4), (48, 15.5), (66, 15.2), (84, 14.8), (98, 15.0), (112, 14.4)], [5.2, 5.8, 6.4, 6.0, 4.9, 3.2, 1.1], 3, 0.36, 0.42, 0.55)
CRACK = [
    blade([(108, 14.5), (122, 14.2), (136, 14.9), (150, 15.3), (166, 15.0), (180, 15.6), (193, 15.8)], [1.0, 0.62, 0.66, 0.5, 0.62, 0.8, 1.0], 5, 0.2),
    blade([(201, 15.9), (214, 16.9), (228, 16.6), (243, 15.6), (256, 15.9)], [0.9, 0.62, 0.5, 0.32, 0.04], 6, 0.16),
    blade([(149, 15.3), (158, 18.2), (163, 20.8), (171, 23.4)], [0.5, 0.42, 0.3, 0.03], 7, 0.12),
    blade([(188, 15.6), (183, 12.4), (189, 9.6), (185, 6.9)], [0.62, 0.4, 0.26, 0.03], 8, 0.12),
    blade([(214, 16.8), (222, 20.0), (219, 22.6)], [0.55, 0.36, 0.03], 9, 0.12),
    blade([(120, 14.2), (126, 11.6), (123, 9.0)], [0.5, 0.28, 0.03], 10, 0.1),
]
DOOR = bite(EXIT[0], EXIT[1], 1.15, 1.12, 12, rough=0.12)
SHOTS = [bite(a, v, r, r * k, 30 + i) for i, (a, v, r, k) in enumerate([
    (236, 24.3, 0.52, 1.0), (222, 25.6, 0.40, 0.9), (205, 24.4, 0.62, 0.8), (176, 25.9, 0.40, 1.0), (247, 21.4, 0.42, 1.2), (262, 24.6, 0.34, 1.0), (236, 10.4, 0.44, 0.9), (252, 7.0, 0.36, 1.2), (150, 24.9, 0.42, 0.9)])]
CHIP = bite(158, -0.6, 3.3, 3.5, 44, 30, 0.13)           # what the lip lost when it struck the ground
HOLES = shapely.union_all([BREACH, *CRACK, DOOR, *SHOTS, CHIP])
BOLTS = [(4.9 * np.cos(q), 4.9 * np.sin(q), r) for q, r in ((0.35, 0.36), (1.35, 0.30), (2.45, 0.42), (3.5, 0.33), (4.45, 0.36), (5.5, 0.28))] + [(0.5, 0.9, 0.52), (-6.6, 2.4, 0.3)]


def free(uv, reach=0.0):
    """Is the bronze still there?"""
    g = HOLES.buffer(reach) if reach else HOLES
    uv = np.atleast_2d(uv)
    return ~shapely.contains_xy(g, uv[:, 0], uv[:, 1])


# ================================================================ the bronze

def collide_shell(m):
    """Both skins and the edges of the wounds, in panes of ten degrees."""
    wide = TAU * RU
    solid = rect(0, 0, wide, V1).difference(HOLES).simplify(0.1)
    us, vs = np.linspace(0, wide, 37), np.array([0, 1.1, 2.4, 4.0, 6.0, 8.4, 11, 13.6, 16.2, 18.8, 21.4, 23.6, 25.2, 26.5, V1])
    for i in range(len(us) - 1):
        for j in range(len(vs) - 1):
            cell = rect(us[i], vs[j], us[i + 1], vs[j + 1]).intersection(solid)
            for g in _polys(cell):
                if g.area < 0.02:
                    continue
                rings = [np.array(r.coords)[:-1] for r in [g.exterior, *g.interiors]]
                p = np.concatenate(rings)
                tri = triangulate_float64(p, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3)
                m.collide(warp(p, np.zeros(len(p)))[0][tri])
                m.collide(warp(p, np.ones(len(p)))[0][tri])
    for g in _polys(solid):
        for r in [g.exterior, *g.interiors]:
            c = np.array(shapely.segmentize(LineString(r.coords), 1.6).coords)
            mid = (c[1:] + c[:-1]) / 2
            c0, c1 = c[:-1], c[1:]
            ok = (mid[:, 0] > 0.02) & (mid[:, 0] < wide - 0.02)
            z, o = np.zeros(ok.sum()), np.ones(ok.sum())
            a0, a1, b0, b1 = warp(c0[ok], z)[0], warp(c1[ok], z)[0], warp(c0[ok], o)[0], warp(c1[ok], o)[0]
            m.collide(np.stack([a0, a1, b1], 1))
            m.collide(np.stack([a0, b1, b0], 1))


def moulding(m, v, w, h, tint=TOMB, inside=False):
    """Ring standing out of the skin."""
    a = np.linspace(-90, 270, 73)
    prof = [(-w / 2, -0.02), (-w / 2 + w * 0.12, h * 0.72), (-w * 0.16, h), (w * 0.16, h), (w / 2 - w * 0.12, h * 0.72), (w / 2, -0.02)]
    P = np.stack([(inner if inside else skin_at)(v + x, a, y)[0] for x, y in prof])
    mid = np.stack([ua((a[1:] + a[:-1]) / 2) % (TAU * RU), np.full(72, v)], 1)
    keep = np.broadcast_to(free(mid, 0.25), (len(prof) - 1, 72))
    m.skin(P, BRONZE, tint, flip=inside, keep=keep, wear=0.4, close=True, split=False)


def emboss(m, g, h, inside=False, lines=True):
    """Letters and figures cast in relief: g in (u, v)."""
    g = g if inside else g.difference(HOLES.buffer(0.12))
    if g.is_empty:
        return
    u0, v0, u1, v1 = g.bounds
    us = np.arange(np.ceil(u0 / 1.5), u1 / 1.5) * 1.5 if lines else ()
    vs = np.arange(np.ceil(v0 / 1.5), v1 / 1.5) * 1.5 if lines else ()
    m.plate(g, vec(0, 0, 0), X, UP, h + 0.02, BRONZE, rim=BRONZE, tint=RAW, warp=(raised_in if inside else raised)(h), us=us, vs=vs, bevel=0.0 if inside else min(0.035, h * 0.35), chips=0.0, back_face=False, solid=False, min_area=0.004)


def write(m, text, v, h, a, relief=0.13, inside=False, gap=0.13, arc=None):
    """A line of text round the bell, its middle at angle a; arc: degrees it must fill."""
    letters, width = compose(text, gap)
    c = RU / (radius(v + h / 2) - (thick(v) if inside else 0))
    k = h if arc is None else np.radians(arc) * RU / c / width
    mid = np.radians(a) * RU if inside else ua(a)
    for g, _ in letters:
        g = g.simplify(0.022 if inside else 0.011)
        q = shapely.affinity.affine_transform(g, [k * c, 0, 0, h, mid - width * k * c / 2, v])
        if not inside:                                # the line may run over the seam
            wide = TAU * RU
            x = q.centroid.x
            q = shapely.affinity.translate(q, -np.floor(x / wide) * wide, 0)
        emboss(m, q, relief, inside, lines=h > 1.0)


def disc(x, y, r, n=9):
    return Point(x, y).buffer(r, max(2, n // 4 + 1))


def house(x, w, h, roof, seed=0):
    g = Polygon([(x, 0), (x + w, 0), (x + w, h), (x + w / 2, h + roof), (x, h)])
    rng = np.random.default_rng(seed)
    for i in range(max(1, int(w / 0.85))):
        for j in range(max(1, int(h / 0.95))):
            if rng.random() < 0.85:
                cx, cy = x + w * (i + 0.5) / max(1, int(w / 0.85)), 0.42 + 0.95 * j
                g = g.difference(rect(cx - 0.14, cy, cx + 0.14, cy + 0.42))
    return g


def arcade(x, w, h, n):
    g = rect(x, 0, x + w, h)
    s = w / n
    for i in range(n):
        c = x + s * (i + 0.5)
        g = g.difference(rect(c - s * 0.32, 0.0, c + s * 0.32, h * 0.45).union(disc(c, h * 0.45, s * 0.32, 12)))
    return g


def curl(x, y, r, turns=1.4, t=0.13, flip=1):
    q = np.linspace(0, turns * TAU, 18)
    k = r * (1 - q / q[-1] * 0.82)
    return LineString(np.stack([x + np.cos(q) * k * flip, y + np.sin(q) * k], 1)).buffer(t / 2)


def quarters():
    """The seven quarters whose bells answered: skylines 11 m wide, 4 m tall."""
    u = shapely.union_all
    halles = u([arcade(0.2, 7.0, 1.7, 5), Polygon([(0, 1.62), (7.4, 1.62), (6.4, 2.75), (1.0, 2.75)]), rect(3.2, 2.7, 4.2, 3.3), Polygon([(3.0, 3.25), (4.4, 3.25), (3.7, 4.05)]), house(7.6, 1.5, 2.1, 0.8, 1), house(9.2, 1.7, 1.5, 0.9, 2)])
    refuge = u([house(0.1, 1.7, 1.4, 0.9, 3), house(1.9, 1.4, 2.0, 0.9, 4), rect(3.5, 0, 4.4, 2.7), Polygon([(3.35, 2.65), (4.55, 2.65), (3.95, 3.9)]), house(4.6, 1.8, 1.6, 0.8, 5), house(6.5, 1.3, 1.9, 0.8, 6),
                Polygon([(8.1, 0.35), (10.9, 0.35), (10.5, 0.0), (8.5, 0.0)]), rect(9.35, 0.3, 9.48, 2.3), Polygon([(9.55, 0.6), (9.55, 2.2), (10.6, 0.6)])])
    def dome(x, r):
        g = disc(x, 0, r, 26).intersection(rect(x - r, 0, x + r, r))
        ribs = [LineString([(x, -0.1), (x + np.cos(q) * r, np.sin(q) * r)]).buffer(0.035) for q in np.linspace(0.35, np.pi - 0.35, 6)] + [Point(x, 0).buffer(r * 0.55, 8).boundary.buffer(0.035)]
        return u([g.difference(u(ribs)), disc(x, r + 0.12, 0.16)])
    serres = u([dome(2.0, 1.8), dome(5.6, 2.8), dome(9.2, 1.7)])
    wave = [LineString([(x, y + 0.11 * np.sin(x * 4.4 + y * 9)) for x in np.linspace(0.1, 10.9, 45)]).buffer(0.055, cap_style="flat") for y in (0.12, 0.45)]
    azur = u([*wave, Polygon([(1.0, 0.75), (5.4, 0.75), (6.1, 1.6), (0.6, 1.6)]), rect(1.5, 1.6, 2.7, 2.4), rect(1.9, 2.4, 2.3, 3.1), rect(4.4, 1.6, 4.54, 3.4), LineString([(4.5, 3.3), (5.9, 1.6)]).buffer(0.04), LineString([(4.5, 3.3), (2.8, 2.4)]).buffer(0.04),
              Polygon([(8.5, 0.6), (9.7, 0.6), (9.4, 2.9), (8.8, 2.9)]), rect(8.6, 2.95, 9.6, 3.08), rect(8.85, 3.08, 9.35, 3.55), Polygon([(8.7, 3.55), (9.5, 3.55), (9.1, 4.0)]),
              *[LineString([(9.1 + c * 0.7, 3.32 + s * 0.45), (9.1 + c * 1.7, 3.32 + s * 1.0)]).buffer(0.05) for c, s in ((1, 0), (-1, 0), (0.9, 0.5), (-0.9, 0.5), (0.9, -0.5), (-0.9, -0.5))]])

    def crown(x, y, r, seed):
        q = np.linspace(0, TAU, 28, endpoint=False)
        k = r * (1 + 0.11 * np.sin(q * 7 + seed))
        g = Polygon(np.stack([x + np.cos(q) * k, y + np.sin(q) * k], 1))
        cut = [LineString([(x, y - r * 0.7), (x + np.sin(d) * r * 0.62, y - r * 0.7 + np.cos(d) * r * 1.15)]).buffer(0.035) for d in (-0.8, -0.25, 0.3, 0.85)]
        return u([g.difference(u(cut)), Polygon([(x - r * 0.16, 0), (x + r * 0.16, 0), (x + r * 0.09, y - r * 0.6), (x - r * 0.09, y - r * 0.6)])])
    berceau = u([crown(1.4, 1.9, 1.1, 1), crown(3.7, 1.5, 0.95, 2), crown(6.4, 2.45, 1.7, 3), crown(9.4, 1.8, 1.15, 5)])
    rust = u([rect(0.8, 0, 1.5, 3.0), curl(1.75, 3.35, 0.5), rect(2.5, 0, 3.1, 2.4), curl(3.3, 2.75, 0.42), Polygon([(3.7, 0), (3.7, 1.2), (4.7, 2.0), (4.7, 1.2), (5.7, 2.0), (5.7, 1.2), (6.7, 2.0), (6.7, 0)]),
              Polygon([(7.3, 0), (10.1, 0), (9.6, 1.5), (9.5, 3.1), (7.9, 3.1), (7.8, 1.5)]).difference(u([rect(8.3, 0.0, 9.1, 0.8), rect(8.2, 1.6, 9.2, 1.75)])), curl(8.7, 3.5, 0.45, flip=-1)])
    hill = Polygon([(x, 0) for x in (11.0, 0.0)] + [(x, 0.55 + 0.42 * np.sin(x * 0.75 + 0.4)) for x in np.linspace(0, 11, 24)])
    moor = u([hill, rect(3.1, 0.6, 4.5, 3.1).difference(disc(3.8, 2.45, 0.46, 16)), disc(3.8, 2.45, 0.32, 14).difference(u([LineString([(3.8, 2.45), (3.8, 2.72)]).buffer(0.03), LineString([(3.8, 2.45), (3.98, 2.35)]).buffer(0.03)])),
              Polygon([(2.95, 3.1), (4.65, 3.1), (3.8, 4.05)]), *[u([disc(x, y + 0.32, 0.27, 10), disc(x + 0.3, y + 0.42, 0.13), rect(x - 0.17, y - 0.05, x - 0.09, y + 0.2), rect(x + 0.08, y - 0.05, x + 0.16, y + 0.2)]) for x, y in ((6.6, 0.95), (7.7, 0.62), (9.3, 0.5))],
              rect(9.95, 0.3, 10.07, 2.6), *[LineString([(10.01, 2.6), (10.01 + np.cos(q) * 0.95, 2.6 + np.sin(q) * 0.95)]).buffer(0.06) for q in (0.5, 0.5 + TAU / 3, 0.5 + 2 * TAU / 3)]])
    return [moor, refuge, halles, berceau, serres, rust, azur]


def frieze(m, v0):
    """Seven quarters round the waist, a small bell between each."""
    c = RU / radius(v0 + 2.0)
    pitch = TAU * RU / 7
    k = (pitch - 1.1) / 11.2
    for i, g in enumerate(quarters()):
        x = ua(64) - pitch / 2 + i * pitch + 0.55
        x = x % (TAU * RU)
        q = shapely.affinity.affine_transform(g, [k, 0, 0, k / c * 1.02, x, v0])
        emboss(m, q, 0.15)
        b = Polygon([(-0.34, 0.0), (0.34, 0.0), (0.24, 0.32), (0.18, 0.72), (0.0, 0.86), (-0.18, 0.72), (-0.24, 0.32)]).union(disc(0, 1.02, 0.12)).union(disc(0, -0.1, 0.09))
        emboss(m, shapely.affinity.affine_transform(b, [c * 1.3, 0, 0, 1.3, (x - 0.55) % (TAU * RU), v0 + 1.1]), 0.15)


NAMES = ["ADÈLE · ANSELME · AUBE · BASILE · CLOVIS", "COLETTE · EDMÉE · FÉLICIE · FIRMIN · GASTON", "HONORINE · IRÈNE · JOSSE · LÉONIE · LUCIEN",
         "MARGOT · MAXENCE · NOÉ · ODILE · OSCAR", "PERRINE · QUENTIN · ROSE · SIMÉON · THÉO", "URSULE · VICTOIRE · YVON · ZÉLIE · ET LE CHIEN"]


def cloche(out):
    m = Works(81)
    wide = TAU * RU
    with m.steel():
        lap = 0.05
        body = rect(-lap, 0, wide + lap, V1).difference(HOLES)
        seam = shapely.MultiLineString([[(x, -9), (x, V1 + 9)] for x in (-lap, wide + lap)] + [[(-9, V1), (wide + 9, V1)]])
        vs = [0.45, 0.95, 1.5, 2.1, 2.8, 3.6, 4.6, 5.7, 6.9, 8.2, 9.6, 11.1, 12.7, 14.3, 15.9, 17.5, 19.1, 20.6, 22.0, 23.1, 24.0, 24.7, 25.3, 25.8, 26.3, 26.8, 27.2]
        m.plate(body, vec(0, 0, 0), X, UP, 1.0, BRONZE, back=BRONZE, rim=COPPER, tint=TOMB, back_tint=2, warp=warp, us=np.linspace(0, wide, 73), vs=vs, bevel=0.05, chips=0.0, solid=False, sealed=seam)
        collide_shell(m)
        for v, w, h in ((3.75, 0.55, 0.17), (4.45, 0.26, 0.1), (7.45, 0.30, 0.12), (7.85, 0.16, 0.07), (12.75, 0.16, 0.07), (13.1, 0.30, 0.12), (18.75, 0.24, 0.09), (19.2, 0.46, 0.16), (22.05, 0.46, 0.16), (22.5, 0.22, 0.08), (27.35, 0.62, 0.42)):
            moulding(m, v, w, h)
        for v, w, h in ((3.4, 0.5, 0.12), (12.4, 0.35, 0.1), (21.8, 0.4, 0.12)):
            moulding(m, v, w, h, 2, inside=True)
        write(m, "J'ATTENDS LES AUTRES", 5.05, 1.95, 90, 0.17)
        write(m, "QUAND VIENT LE SOIR · JE COMPTE LES RENTRÉS ·", 5.05, 1.95, 257, 0.17, arc=205)
        write(m, "JE SONNE LE SOIR", 19.85, 1.55, 90, 0.14)
        write(m, "SEPT QUARTIERS M'ONT FAITE · VESPER M'A NOMMÉE ·", 19.85, 1.55, 257, 0.14, arc=218)
        frieze(m, 8.25)
        for i, line in enumerate(NAMES):
            write(m, line, [6.2, 7.7, 9.2][i % 3], 0.92, 78 if i < 3 else 282, 0.07, inside=True, arc=70)
        hood(m)
        crown(m)
        staples(m)
        shard(m)
    yoke(m)
    scaffold(m)
    tackle(m)
    camp(m)
    greenery(m)
    water(m)
    lights(m)
    m.finish(out, "cloche", rays=40, ground=False, cell=26.0, reach=6.0)


def hood(m):
    """The head of the bell, a shallow dome pierced where the bolts were torn out."""
    q = np.linspace(0, TAU, 73)[:-1]
    R = HEAD[-1, 0]
    shape = Polygon(np.stack([np.cos(q) * R, np.sin(q) * R], 1))
    wounds = []
    for i, (x, y, r) in enumerate(BOLTS):
        t = np.linspace(0, TAU, 14, endpoint=False)
        k = r * (1 + noise(np.stack([np.cos(t) * 2, np.sin(t) * 2, 0 * t + i], 1), i + 60) * 0.5)
        wounds.append(Polygon(np.stack([x + np.cos(t) * k, y + np.sin(t) * k], 1)))
    for i, (x0, y0, x1, y1, w) in enumerate(((0.5, 0.9, 1.7, 4.8, 0.20), (0.5, 0.9, -3.8, 3.1, 0.16), (-3.8, 3.1, -6.6, 2.4, 0.14), (0.5, 0.9, 1.0, -4.7, 0.13))):
        n = 9
        t = np.linspace(0, 1, n)
        c = np.stack([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t], 1)
        d = unit(vec(-(y1 - y0), x1 - x0, 0))[:2]
        z = noise(np.stack([t * 6, 0 * t, 0 * t + i], 1), 70 + i) * 0.4 * np.sin(np.pi * t)
        c = c + d * z[:, None]
        wounds.append(Polygon(np.concatenate([c + d * w / 2, (c - d * w / 2)[::-1]])).buffer(0.01))
    shape = shape.difference(shapely.union_all(wounds))

    def dome(p, depth):
        r = np.maximum(np.linalg.norm(p, axis=1), 1e-6)
        s = (head(r + 0.03) - head(r - 0.03)) / 0.06
        e = (-N0 * p[:, :1] + U0 * p[:, 1:]) / r[:, None]
        n = unit(K - e * s[:, None])
        u = unit(-N0 - n * (n @ -N0)[:, None])
        return M + K * head(r)[:, None] + e * r[:, None] - n * (np.asarray(depth) * 0.62)[:, None], u, np.cross(n, u), n
    edge = LineString(np.stack([np.cos(np.linspace(0, TAU, 73)) * R, np.sin(np.linspace(0, TAU, 73)) * R], 1))
    lines = np.linspace(-8.4, 8.4, 15)
    m.plate(shape, vec(0, 0, 0), X, UP, 1.0, BRONZE, back=BRONZE, rim=COPPER, tint=TOMB, back_tint=2, warp=dome, us=lines, vs=lines, bevel=0.03, chips=0.0, solid=False, sealed=edge)
    r, t = np.meshgrid(np.array([0.01, 3.0, 5.6, 7.4, R]), np.linspace(0, TAU, 25), indexing="ij")
    flat = np.stack([(r * np.cos(t)).ravel(), (r * np.sin(t)).ravel()], 1)
    for d in (0.0, 1.0):
        m.collide_grid(dome(flat, np.full(len(flat), d))[0].reshape(r.shape + (3,)))


HUB = M + K * 29.6


def crown(m):
    """The loops it hung by: three are gone, their stumps are left."""
    rng = m.rng
    m.limb([HUB + K * s for s in (-0.2, 1.2, 2.6, 3.9, 4.9, 5.25)], [1.75, 1.35, 1.15, 1.35, 1.2, 0.05], BRONZE, TOMB, 14, solid=True, rough=0.04)
    for i in range(8):
        q = i * TAU / 8 + 0.2
        e = N0 * np.cos(q) + U0 * np.sin(q)
        pts = bend([HUB + e * 4.35 - K * 0.35, HUB + e * 4.3 + K * 2.2, HUB + e * 3.0 + K * 3.9, HUB + e * 0.8 + K * 4.2], 1.6, 5)
        if i in (0, 3, 6):                          # torn loops
            k = {0: 3, 3: 5, 6: 2}[i]
            pts = pts[:k + 1]
            r = np.append(np.full(len(pts) - 1, 0.52), 0.42)
            m.limb(np.concatenate([pts, [pts[-1] + (pts[-1] - pts[-2]) * 0.12]]), np.append(r, 0.02), BRONZE, TOMB, 10, flat=0.72, solid=True, rough=0.1)
        else:
            m.limb(pts, 0.5, BRONZE, TOMB, 10, flat=0.72, solid=True)
        m.limb([HUB + e * 4.35 - K * 0.45, HUB + e * 4.35 - K * 0.12, HUB + e * 4.33 + K * 0.12], [0.95, 0.86, 0.5], BRONZE, TOMB, 12, rough=0.03)
    m.anchor(HUB + K * 4.6 + UP * 1.6)


def yoke(m):
    """The oak beam that carried it, broken in two: one half still strapped to the crown, the other fallen."""
    rng = m.rng
    C = HUB + K * 5.4
    d = unit(N0 * -0.86 + U0 * 0.52 + K * 0.06)

    def beam(a, b, w, h, up, torn, solid=True):
        a, b = np.asarray(a, float), np.asarray(b, float)
        z = unit(b - a)
        L = np.linalg.norm(b - a)
        x = unit(np.cross(up, z))
        y = np.cross(z, x)
        with m.on("wood"):
            s = np.linspace(0, 1, 9)
            sec = np.array([(-1, -0.86), (-1, 0.86), (-0.86, 1), (0.86, 1), (1, 0.86), (1, -0.86), (0.86, -1), (-0.86, -1), (-1, -0.86)]) * [w / 2, h / 2]
            P = np.array([[a + z * L * t + x * u * (1 + 0.03 * np.sin(t * 9 + v)) + y * v * (1 + 0.04 * np.sin(t * 7 + u)) for u, v in sec] for t in s])
            m.skin(P, TIMBER, 0, uv=np.stack([np.broadcast_to(np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(sec, axis=0), axis=1))]), P.shape[:2]), np.broadcast_to((s * L)[:, None], P.shape[:2])], -1), flip=True, wear=0.4, close=True, split=False)
            for e, sg in ((a, -1), (b, 1)):
                if (sg > 0) == torn:                 # splinters
                    for _ in range(26):
                        u, v = rng.uniform(-0.46, 0.46) * w, rng.uniform(-0.46, 0.46) * h
                        q = e + x * u + y * v - z * sg * 0.3
                        l = rng.uniform(0.4, 1.7) * (1 - abs(u) / w * 0.8)
                        m.limb([q, q + z * sg * l * 0.6 + rng.normal(0, 0.03, 3), q + z * sg * l], [0.16, 0.09, 0.008], TIMBER, 0, 4, wear=rng.uniform(0, 1))
                m.add(e + np.array([x * u + y * v for u, v in sec[:-1]]), z * sg, sec[:-1], TIMBER, [[0, i, i + 1] if sg > 0 else [0, i + 1, i] for i in range(1, 7)], 0.9, 0, tan=x)
        if solid:
            m.collide_box((a + b) / 2, x, y, z, vec(w / 2, h / 2, L / 2))
        return x, y, z

    a, b = C - d * 3.4, C + d * 6.6
    x, y, z = beam(a, b, 1.7, 1.55, K, True)
    with m.steel():
        for s in (-2.4, -1.0, 1.0, 2.4):                 # forged straps down to the loops
            c = C + d * s
            for e in (-1, 1):
                m.bar(c + x * e * 0.9 - K * 3.2, c + x * e * 0.9 + K * 0.85, 0.09, 0.42, IRON, 0, up=d)
            m.bar(c - x * 0.98 + K * 0.86, c + x * 0.98 + K * 0.86, 0.42, 0.1, IRON, 0, up=K)
            for e in (-1, 1):
                m.lathe(c + x * e * 0.55 + K * 0.9, [(0.001, 0.16), (0.12, 0.13), (0.14, 0.0)], IRON, 0, 6, axis=K)
    # The other half: from the grass up to the head of the bell, wide enough to walk on.
    foot = vec(-32.0, 0, -4.2)
    foot[1] = ground(foot[0], foot[2]) - 0.35
    e = HUB + N0 * 5.4 + K * 0.75
    e[1] = 9.2
    x, y, z = beam(foot, e, 1.5, 1.7, UP, False)
    with m.steel():
        for t in (0.22, 0.5, 0.83):
            c = foot + (e - foot) * t
            for s in (-1, 1):
                m.bar(c + x * s * 0.77 - y * 0.88, c + x * s * 0.77 + y * 0.88, 0.05, 0.3, IRON, 0, up=z)
            m.bar(c - x * 0.8 + y * 0.88, c + x * 0.8 + y * 0.88, 0.3, 0.05, IRON, 0, up=y)
    m.spot("yoke_foot", foot + UP * 1.3)
    m.spot("yoke_top", e + UP * 0.95)
    for t in np.linspace(0.08, 0.92, 15):                # moss and sprouts along its back
        c = foot + (e - foot) * t + y * 0.86
        m.tuft(c + x * rng.uniform(-0.6, 0.6), rng.uniform(0.35, 0.8))
        if rng.random() < 0.35:
            m.bloom("fern", c + x * rng.choice([-1, 1]) * 0.6 - UP * 0.05, rng.uniform(0.5, 0.8))
    m.climb(HUB + N0 * 5.3 + U0 * 3.0 + K * 0.22, K, N0, 1.5, 4.5, "ivy")
    m.leaves(HUB - N0 * 5.6 + U0 * 0.5 + K * 0.1, K, N0, 1.6, 5.5)


def staples(m):
    """The last founders were sewing the crack: great bronze staples, polished by their hammers, then none."""
    rng = m.rng
    for i, (a, v) in enumerate(((117, 14.3), (126, 14.3), (135, 14.85), (144, 15.15), (153, 15.3), (163, 15.05), (172, 15.2))):
        w = 1.15 + 0.12 * (i % 2)
        P = [skin_at(v - w, a, 0.05)[0], skin_at(v - w, a, 0.30)[0], skin_at(v - w * 0.5, a, 0.36)[0], skin_at(v, a, 0.38)[0], skin_at(v + w * 0.5, a, 0.36)[0], skin_at(v + w, a, 0.30)[0], skin_at(v + w, a, 0.05)[0]]
        n = skin_at(v, a)[1]
        for p, q in zip(P[:-1], P[1:]):
            m.bar(p, q + (q - p) * 0.05, 0.42, 0.2, BRONZE, RAW, up=n, wear=0.6, solid=True)
        for s in (-1, 1):
            c, nn = skin_at(v + s * w, a, 0.30)
            m.lathe(c, [(0.001, 0.24), (0.16, 0.2), (0.24, 0.1), (0.26, 0.0)], BRONZE, RAW, 8, axis=nn)
    m.anchor(skin_at(15.2, 140, 0.6)[0])
    m.anchor(skin_at(15.2, 172, 0.6)[0])
    m.anchor(skin_at(1.0, 180, 0.9)[0])
    m.anchor(skin_at(1.2, 128, 0.7)[0])
    m.anchor(skin_at(24.5, 170, 0.6)[0])


def shard(m):
    """The piece of lip that broke off, standing in the grass on the way in like a sail."""
    rng = m.rng
    c0 = skin_at(1.4, 158)[0]
    e, t = spoke(158.0)
    R = np.stack([K, t, e], 1)                            # old axes in columns: along, around, outwards
    y = unit(vec(0.20, 0.95, -0.12))
    z = vec(-0.86, 0.0, -0.50)
    z = unit(z - y * (z @ y))
    Q = np.stack([np.cross(y, z), y, z], 1)
    at_ = vec(10.5, 2.35, -30.5)
    at_[1] += ground(at_[0], at_[2])
    G = Q @ R.T

    def there(v, a, h=0.0):
        p, n = skin_at(v, a, h)
        return at_ + (p - c0) @ G.T, n @ G.T

    def moved(uv, depth):
        p, u, v, n = warp(uv, depth)
        return at_ + (p - c0) @ G.T, u @ G.T, v @ G.T, n @ G.T
    piece = CHIP.intersection(rect(-99, 0, 99, V1))
    u0, v0, u1, v1 = piece.bounds
    m.plate(piece, vec(0, 0, 0), X, UP, 1.0, BRONZE, rim=COPPER, tint=TOMB, back_tint=2, warp=moved, us=np.arange(u0, u1, 1.1), vs=np.arange(v0, v1, 1.1), bevel=0.05, chips=0.0, solid=True)
    a = np.linspace(136, 180, 45)
    for v, w, h in ((0.42, 0.34, 0.13), (1.05, 0.62, 0.20), (1.62, 0.26, 0.10)):      # the mouldings of the lip, cut where it broke
        ok = shapely.contains_xy(piece.buffer(-0.2), ua(a), np.full(len(a), v))
        b = a[ok]
        P = np.stack([there(v + x, b, y_)[0] for x, y_ in ((-w / 2, -0.02), (-w * 0.38, h * 0.72), (-w * 0.16, h), (w * 0.16, h), (w * 0.38, h * 0.72), (w / 2, -0.02))])
        m.skin(P, BRONZE, TOMB, wear=0.4, split=False)
    for _ in range(46):                                   # ivy and tall flowers have adopted it
        v, a_ = rng.uniform(0.2, 4.4), 158 - 11.5 + 23 * rng.random() ** 2.0
        if shapely.contains_xy(piece.buffer(-0.12), ua(a_), v):
            p, n = there(v, a_, 0.04)
            if p[1] - ground(p[0], p[2]) < 0.6 + 2.6 * rng.random() ** 1.4:
                m.clump(p, n, rng.uniform(0.6, 1.0))
    for _ in range(64):
        q, r = rng.uniform(0, TAU), rng.uniform(0.7, 3.6)
        p = at_ + Q[:, 0] * np.cos(q) * (r + 1.2) + z * np.sin(q) * r
        p[1] = ground(p[0], p[2]) - 0.03
        kind = ("fern", "foxglove", "lupin", "sedge", "daisy", "hogweed")[rng.choice(6, p=(0.26, 0.24, 0.16, 0.18, 0.12, 0.04))]
        m.bloom(kind, p, rng.uniform(0.8, 1.25))
    m.spot("shard", at_)


# ================================================================ the clapper (its own model: it swings)

PIN = M + K * 28.6                                        # it hangs from the middle of the head
REST = np.degrees(np.arctan2(float(radius(4.0) - thick(4.0) - 1.62), 24.6))        # angle to the axis when the ball lies on the bronze


def battant(out):
    """Clapper hanging straight down (-y) from the origin; sites/cloche.gd tilts it along the nave."""
    m = Works(82)
    L = 27.8
    with m.steel():
        a = np.linspace(-0.6, np.pi + 0.6, 12)
        m.limb([vec(np.cos(q) * 0.62, -0.05 + np.sin(q) * 0.62, 0) for q in a], 0.2, CAST, 0, 8, wear=0.5)
        m.limb([vec(0, -y, 0) for y in (0.45, 1.0, 3.0, 9.0, 16.0, 22.0, 25.0, L - 1.5)], [0.46, 0.36, 0.32, 0.36, 0.44, 0.54, 0.62, 0.74], IRON, 0, 14, solid=False)
        ball = [(0.62, 1.75), (0.98, 1.45), (1.36, 0.98), (1.58, 0.42), (1.64, -0.1), (1.56, -0.62), (1.28, -1.1), (0.86, -1.42), (0.62, -1.62), (0.60, -2.1), (0.70, -2.35), (0.60, -2.6), (0.001, -2.68)]
        m.lathe(vec(0, -L, 0), ball[::-1], IRON, 0, 28)
        for y in (2.0, 24.6):
            m.lathe(vec(0, -y, 0), [(0.40, -0.22), (0.60, -0.14), (0.62, 0.0), (0.60, 0.14), (0.40, 0.22)], CAST, 0, 14)
        m.lathe(vec(0, -L + 2.1, 0), [(0.68, -0.2), (0.84, -0.12), (0.84, 0.12), (0.68, 0.2)], IRON, 0, 14)      # collar of the tackle
        m.limb([vec(0.86 * s, -L + 2.1 + 0.42 * k, 0) for s, k in ((-1, 0), (-0.8, 1.6), (0, 2.2), (0.8, 1.6), (1, 0))], 0.09, IRON, 0, 6)
    m.spot("collar", vec(0, -L + 3.05, 0))
    m.spot("ball", vec(0, -L, 0))
    m.meta["frame"] = {"pin": PIN, "rest": float(REST), "k": K, "u": U0, "n": N0}
    m.finish(out, "cloche_battant", rays=24, cell=0, reach=3.0)


# ================================================================ inside

DECKS = (6.3, 9.4, 12.5, 15.5, 18.4, 21.0)
LO, HI, QA, QB = 16.6, 20.8, -1.7, -4.9


def scaffold(m):
    """Six decks of poles and planks along the south wall, up to the hole in the crest."""
    rng = m.rng
    x, z = KH, N0

    def pole(a, b, r=0.11, solid=False):
        a, b = np.asarray(a, float), np.asarray(b, float)
        mid = (a + b) / 2 + rng.normal(0, 0.05, 3)
        with m.on("wood"):
            m.limb([a, mid, b], [r * 1.1, r, r * 0.86], TIMBER, 0, 7, wear=rng.uniform(0, 1), solid=False)
        if solid:
            y = unit(b - a)
            u = unit(np.cross(y, x if abs(y @ x) < 0.8 else z))
            m.collide_box((a + b) / 2, u, y, np.cross(u, y), vec(r, np.linalg.norm(b - a) / 2, r))
    feet = {}
    for L in (LO - 0.15, (LO + HI) / 2, HI + 0.15):
        for q in (QA + 0.12, QB - 0.12):
            lo, hi = float(belly(L, q)[0]), float(belly(L, q, top=True)[0])
            lo = min(lo, 3.3)
            top = min(hi - 0.1, DECKS[-1] + 1.2)
            splice = lo + (top - lo) * rng.uniform(0.45, 0.6)
            pole(W3(L, lo - 0.1, q), W3(L, splice + 0.7, q), 0.13, True)
            pole(W3(L + 0.2, splice - 0.7, q), W3(L + 0.2, top, q), 0.11, True)
            with m.on("wood"):
                for s in (-0.45, 0.0, 0.45):
                    m.lathe(W3(L + 0.1, splice + s, q), [(0.24, -0.09), (0.27, 0), (0.24, 0.09)], CANVAS, 3, 8)
    for i, y in enumerate(DECKS):
        low = i % 2 == 0                                 # end where the ladder comes up
        for L in (LO - 0.15, (LO + HI) / 2, HI + 0.15):
            pole(W3(L, y - 0.18, QA + 0.55), W3(L, y - 0.18, QB - 0.5), 0.085)
        for q in (QA + 0.12, QB - 0.12):
            pole(W3(LO - 0.7, y - 0.33, q), W3(HI + 0.7, y - 0.33, q), 0.085)
        n = 11
        w = (QA - QB) / n
        with m.on("wood"):
            for k in range(n):
                q = QA - w * (k + 0.5)
                a, b = LO - 0.35, HI + 0.35
                if q < -3.35:                            # opening of the ladder
                    a, b = (LO + 1.05, b) if low else (a, HI - 1.05)
                if rng.random() < 0.06 and i > 0:
                    continue
                m.bar(W3(a + rng.uniform(-0.15, 0.1), y - 0.03 + rng.uniform(-0.012, 0.012), q), W3(b + rng.uniform(-0.1, 0.15), y - 0.03, q), w * 0.93, 0.055, BOARDS, wear=rng.uniform(0.1, 0.9))
        a, b = LO - 0.35, HI + 0.35
        m.collide_box(W3((a + b) / 2, y - 0.05, (QA - 3.35) / 2), x, UP, np.cross(x, UP), vec((b - a) / 2, 0.05, (-3.35 - QA) / -2))
        a, b = (LO + 1.05, b) if low else (a, HI - 1.05)
        m.collide_box(W3((a + b) / 2, y - 0.05, (QB - 3.35) / 2), x, UP, np.cross(x, UP), vec((b - a) / 2, 0.05, (-3.35 - QB) / 2))
        for h in (0.55, 1.05):                           # rail towards the nave
            pole(W3(LO - 0.3, y + h, QA + 0.05), W3(HI + 0.3, y + h + rng.uniform(-0.05, 0.05), QA + 0.05), 0.045)
        m.collide_box(W3((LO + HI) / 2, y + 0.55, QA + 0.05), x, UP, np.cross(x, UP), vec((HI - LO) / 2 + 0.3, 0.52, 0.03))
        y0 = DECKS[i - 1] if i else 3.5
        s = 1 if i % 2 else -1                           # braces
        pole(W3(LO, y0 + 0.1, QB - 0.2) if s > 0 else W3(HI, y0 + 0.1, QB - 0.2), W3(HI, y - 0.4, QB - 0.2) if s > 0 else W3(LO, y - 0.4, QB - 0.2), 0.07)
        L = LO + 1.0 if low else HI - 1.0                # climbed inside the opening, planks ahead at the top
        ladder(m, W3(L, y0, -4.12), W3(L, y, -4.12), KH * (-1 if low else 1))
    # Last ladder, out through the crest.
    L = 18.32
    top = float(belly(L + 0.4, -3.55, inside=False, top=True)[0])
    ladder(m, W3(L, DECKS[-1], -3.55), W3(L, top + 0.1, -3.55), -KH, 0.9)
    m.spot("deck", W3(18.9, DECKS[3], -2.6))
    m.spot("loft", W3(19.4, DECKS[4], -2.6))
    m.spot("attic", W3(19.3, DECKS[5], -2.6))
    # What they left: planks, a bucket, wedges, coils of rope.
    with m.on("wood"):
        for c, r in ((W3(20.2, DECKS[1], -2.3), 0.26), (W3(17.4, DECKS[3], -2.2), 0.22)):
            for k in range(4):
                a = np.linspace(0, TAU, 13)
                m.rod([c + UP * (0.035 + 0.055 * k) + X * np.cos(t) * (r - 0.02 * k) + Z * np.sin(t) * (r - 0.02 * k) for t in a], 0.03, CANVAS, 3, 5)
        for k in range(5):
            m.bar(W3(18.2 + 0.02 * k, DECKS[4] + 0.03 + 0.055 * k, -2.0 + rng.uniform(-0.05, 0.05)), W3(20.9, DECKS[4] + 0.03 + 0.055 * k, -1.96 + rng.uniform(-0.05, 0.05)), 0.24, 0.05, BOARDS, wear=rng.uniform(0, 1))


def ladder(m, a, b, out, more=0.85):
    """Pole ladder; climbed on its `out` side."""
    d, s = UP, unit(np.cross(UP, out))
    L = b[1] - a[1]
    with m.on("wood"):
        for e in (-1, 1):
            m.limb([a + s * e * 0.27, (a + b) / 2 + s * e * 0.25, b + s * e * 0.23 + UP * more], [0.05, 0.045, 0.04], TIMBER, 0, 6, wear=0.6)
        for k in range(int((L + more - 0.2) / 0.3)):
            p = a + UP * (0.28 + 0.3 * k)
            m.rod([p - s * 0.3, p + s * 0.3], 0.022, TIMBER, 0, 5)
    m.collide_box((a + b) / 2, s, d, np.cross(s, d), vec(0.3, L / 2, 0.03))
    m.climb((a + b) / 2 + UP * 0.1 + out * 0.03, out, s, 0.55, L / 2 + 0.1, "rungs")



def tackle(m):
    """Winch by the breach, its rope to a wall pulley, and up to the block above the ball."""
    rng = m.rng
    v = 5.4
    up_, n = inner(v, 180.0, 0.0)
    block = up_ + n * 1.9
    m.spot("block", block)
    with m.steel():
        m.limb([up_ - n * 0.2, up_ + n * 0.8, up_ + n * 1.15], [0.16, 0.13, 0.13], IRON, 0, 8)
        m.wheel(block - n * 0.2, N0, 0.62, 0.24, 4, CAST, 0, rim=0.1)
        for s in (-1, 1):
            m.bar(up_ + n * 1.0 + N0 * s * 0.24, block + n * 0.75 + N0 * s * 0.24, 0.05, 0.42, IRON, 0, up=K)
    at_ = W3(11.4, 0, 3.7)
    at_[1] = float(soil(11.4, 3.7)) - 0.02
    f = unit(N0 * 0.25 + KH)                              # the hunter stands on the crown side, facing the sea
    s = unit(np.cross(UP, f))
    pulley, n2 = inner(8.5, 100.0)
    pulley = pulley + n2 * 0.55
    with m.on("wood"):
        for e in (-1, 1):
            c = at_ + s * e * 0.85
            m.bar(c - f * 0.75, c + f * 0.75, 0.2, 0.22, TIMBER, wear=0.6)
            for g in (-1, 1):
                m.bar(c + f * g * 0.62 + UP * 0.05, c + UP * 1.12 + f * g * 0.05, 0.15, 0.17, TIMBER, up=s, wear=rng.uniform(0.2, 0.9))
        for g in (-1, 1):
            m.bar(at_ - s * 0.95 + f * g * 0.6 + UP * 0.12, at_ + s * 0.95 + f * g * 0.6 + UP * 0.12, 0.14, 0.14, TIMBER, wear=0.4)
        drum = at_ + UP * 1.02
        a = np.linspace(0, TAU, 15)
        m.limb([drum - s * 0.7, drum, drum + s * 0.7], 0.2, TIMBER, 0, 12, wear=0.5)
        for k in range(9):                               # turns of rope
            c = drum + s * (-0.52 + 0.115 * k)
            m.rod([c + UP * np.cos(t) * 0.24 + f * np.sin(t) * 0.24 for t in a], 0.04, CANVAS, 3, 5)
        m.rod([drum - f * 0.24, (drum + pulley) / 2 - UP * 0.35, pulley - UP * 0.3], 0.035, CANVAS, 3, 5)
        m.rod([pulley + UP * 0.32, (block + pulley) / 2 - UP * 0.5, block - n * 0.05 + K * 0.6], 0.035, CANVAS, 3, 5)
    with m.steel():
        m.wheel(pulley, unit(np.cross(n2, UP)), 0.32, 0.16, 4, CAST, 0, rim=0.07)
        m.bar(pulley, pulley - n2 * 0.7, 0.1, 0.16, IRON, 0)
        for e in (-1, 1):
            c = drum + s * e * 1.0
            m.wheel(c, s, 0.46, 0.07, 5, CAST, 0, rim=0.05)
            m.rod([c + s * e * 0.05 + f * 0.42, c + s * e * 0.42 + f * 0.42], 0.035, CAST, 0, 6)
    m.spot("winch", at_ + UP * 1.0 - f * -0.9)
    m.spot("drum", drum)
    m.collide_box(at_ + UP * 0.6, s, UP, f, vec(1.0, 0.62, 0.55))


def camp(m):
    """The founders' corner under the crown: a small furnace, moulds, the staples that were never set."""
    rng = m.rng
    c = W3(23.2, 0, 1.6)
    c[1] = float(soil(23.2, 1.6)) - 0.05
    with m.steel():
        m.lathe(c, [(0.92, 0.0), (0.90, 0.7), (0.80, 1.15), (0.56, 1.5), (0.42, 1.58), (0.36, 1.58), (0.36, 1.2), (0.6, 0.7)], DRYSTONE, 0, 14)
        for y, r in ((0.35, 0.93), (0.95, 0.88)):
            m.lathe(c + UP * y, [(r, -0.05), (r + 0.03, 0), (r, 0.05)], IRON, 0, 14)
        # Crucible, its tongs and a ladle.
        k = c + KH * -1.9 + N0 * 0.5
        k[1] = float(soil(21.3, 2.1)) - 0.03
        m.lathe(k, [(0.24, 0.0), (0.33, 0.25), (0.36, 0.55), (0.34, 0.62), (0.29, 0.60), (0.27, 0.3), (0.001, 0.12)], CAST, 0, 14)
        m.limb([k + KH * 0.7 + UP * 0.05, k + KH * 1.3 + UP * 0.12, k + KH * 2.3 + N0 * 0.3 + UP * 0.05], 0.03, IRON, 0, 5)
        # Staples waiting in a pile.
        h = W3(22.0, 0, -1.2)
        h[1] = float(soil(22.0, -1.2))
        for i in range(6):
            a = h + UP * (0.12 + 0.2 * (i // 2)) + N0 * (0.32 * (i % 2) - 0.1 * (i // 2)) + KH * rng.uniform(-0.1, 0.1)
            m.bar(a - KH * 1.1, a + KH * 1.1, 0.24, 0.18, BRONZE, RAW, wear=0.6)
            for e in (-1, 1):
                m.bar(a + KH * e * 1.0, a + KH * e * 1.0 + UP * 0.30, 0.2, 0.2, BRONZE, RAW, up=KH)
        m.collide_box(h + UP * 0.35, KH, UP, np.cross(KH, UP), vec(1.15, 0.35, 0.35))
    m.collide_box(c + UP * 0.75, X, UP, Z, vec(0.75, 0.75, 0.75))
    # Alphabet of pear wood: the letters pressed in the moulds, half of them put back in their case.
    b = W3(20.7, 0, 3.0)
    b[1] = float(soil(20.7, 3.0)) - 0.02
    f = unit(KH + N0 * 0.35)
    s = unit(np.cross(UP, f))
    with m.on("wood"):
        for e in (-1, 1):
            for g in (-1, 1):
                m.bar(b + f * e * 0.95 + s * g * 0.34, b + f * e * 0.88 + s * g * 0.30 + UP * 0.78, 0.09, 0.09, TIMBER, wear=0.4)
        for k_ in range(4):
            m.bar(b - f * 1.15 + s * (-0.31 + 0.205 * k_) + UP * 0.81, b + f * 1.15 + s * (-0.31 + 0.205 * k_) + UP * 0.81, 0.195, 0.05, BOARDS, wear=rng.uniform(0.2, 0.9))
        for i, ch in enumerate("RENTREZ"):
            g, w = compose(ch)[0][0][0], 0.2
            o = b + UP * 0.838 + f * (-0.86 + 0.27 * i) + s * rng.uniform(-0.08, 0.05)
            t = rng.uniform(-0.12, 0.12)
            m.plate(shapely.affinity.rotate(shapely.affinity.scale(g, 0.26, 0.26, origin=(0, 0)), np.degrees(t), origin=(0, 0)), o + UP * 0.05, f, -s, 0.05, TIMBER, rim=TIMBER, bevel=0.004, chips=0.0, back_face=False, solid=False, min_area=1e-4)
    m.collide_box(b + UP * 0.42, f, UP, s, vec(1.15, 0.42, 0.42))
    m.spot("relic", b + UP * 0.86 + f * 0.98)
    m.spot("bench", b)
    m.spot("fire", c + UP * 1.5)


# ================================================================ earth and water

def drift(L, q, k=0.35, seed=0):
    return noise(np.stack([np.asarray(L) * k, 0 * np.asarray(L) + seed, np.asarray(q) * k], -1).reshape(-1, 3), seed).reshape(np.shape(L))


def soil(L, q):
    """Earth that slid in by the breach, and what the rain brought under the crown."""
    L, q = np.broadcast_arrays(np.asarray(L, float), np.asarray(q, float))
    d = np.hypot((L - 13.6) * 0.72, np.minimum(q - 6.6, 0))
    fan = SILL + 0.05 - 0.13 * np.maximum(d - 1.0, 0) ** 1.12
    south = 3.62 - 0.028 * ((L - 18.6) ** 2 * 0.55 + np.maximum(q + 3.4, 0) ** 2 * 6.0)
    west = 3.42 + 0.17 * (L - 21.0) - 0.012 * np.maximum(21.0 - L, 0) ** 2 * 6
    mouth = 3.95 - 2.6 * np.maximum(L - 0.75, 0)
    h = np.maximum(np.maximum(fan, south), np.maximum(west, mouth))
    return h + drift(L, q, 0.6, 3) * 0.16


def bank(L, q):
    """The mound the bell pushed up, from the grass to the bronze."""
    L, q = np.broadcast_arrays(np.asarray(L, float), np.asarray(q, float))
    p = W3(L, 0.0, q)
    g = ground(p[..., 0], p[..., 2])
    # Where the skin meets the mound: half width of the bell at that height.
    top = 2.75 + drift(L, q, 0.16, 5) * 1.3
    door = np.exp(-(((L - 13.6) / 4.4) ** 2)) * (q > 0)
    top = top * (1 - door) + (SILL + 0.02) * door
    mouth = 1 - smooth(-1.0, 3.5, L)
    top = top * (1 - mouth) + 3.95 * mouth
    Lc = np.clip(L, 0.6, 26.5)
    v = (Lc + 10.0 * np.sin(DIP)) / np.cos(DIP)
    r = radius(np.clip(v, 0, V1))
    axis = M[1] - np.clip(v, 0, V1) * np.sin(DIP)
    w = np.sqrt(np.maximum(r * r - np.maximum(axis - top, 0) ** 2, 0.0))
    side = np.maximum(np.abs(q) - w, 0)
    end = np.maximum(np.where(L < 0.6, 0.6 - L, L - 25.5), 0)
    d = np.hypot(side, end)
    reach = 9.0 + 2.5 * drift(L, q, 0.12, 8) - 2.0 * mouth
    h = (top - g) * (1 - smooth(0.0, 1.0, d / reach)) + drift(L, q, 0.5, 11) * 0.28 * smooth(0, 1.5, d) * (1 - smooth(0.75, 1.0, d / reach))
    y = g + h - 0.10 - 0.25 * smooth(0.9, 1.05, d / reach)
    # Under the bell the earth stays hidden in the thickness of the bronze.
    under = belly(np.clip(L, 0.0, 26.8), q, inside=False)[0]
    y = np.where((side <= 0) & (L > 0.35) & (L < 26.5) & ~np.isnan(under), np.minimum(y, np.nan_to_num(under, nan=99.0) + 0.28), y)
    return y, d / reach


def furrow(t):
    """Middle of the trail it left, t = 0 at the breach, 1 at the path; it rolled in a curve, as cones do."""
    t = np.asarray(t, float)
    a, b, c = vec(-4.2, 0, -14.0), vec(-10.5, 0, -40.0), vec(0.5, 0, -63.0)
    return a * ((1 - t) ** 2)[..., None] + b * (2 * t * (1 - t))[..., None] + c * (t * t)[..., None]


def terre(out):
    """Mounds, banks of the furrow and the earth inside, with their grass and flowers."""
    m = Works(83)
    rng = m.rng
    with m.steel():
        L, q = np.meshgrid(np.arange(-13, 39.1, 1.05), np.arange(-26, 26.1, 1.05), indexing="ij")
        y, d = bank(L, q)
        P = W3(L, y, q)
        mid = (d[1:, 1:] + d[:-1, :-1]) / 2
        cy = (y[1:, 1:] + y[:-1, :-1] + y[1:, :-1] + y[:-1, 1:]) / 4
        p = (P[1:, 1:] + P[:-1, :-1]) / 2
        m.skin(P, ROCK, OLIVE, flip=True, keep=mid < 1.03, wear=0.2, solid=True, every=(2, 2))
        # Inside.
        L, q = np.meshgrid(np.arange(0.35, 27.0, 0.7), np.arange(-9.1, 9.2, 0.7), indexing="ij")
        y = soil(L, q)
        wall = belly(L, q)[0]
        wall = np.where(np.isnan(wall), 99.0, wall)
        door = (np.abs(L - 13.6) < 3.6) & (q > 5.0)
        y = np.where(door, y, np.minimum(y, wall + 1.2))
        a = lambda g: np.stack([g[1:, 1:], g[:-1, :-1], g[1:, :-1], g[:-1, 1:]])
        keep = (a(y - wall).max(0) > -0.25) & ((a(y - wall).min(0) < 1.0) & (a(y - wall).max(0) < 1.15) | a(door.astype(float)).min(0).astype(bool)) & (a(y).max(0) > 1.2)
        keep |= (a(y - wall).max(0) > -0.25) & (a(np.abs(q)).max(0) < 6.0) & (a(y).max(0) > 1.2)
        P = W3(L, y, q)
        m.skin(P, ROCK, OLIVE, flip=True, keep=keep & (a(np.abs(q)).max(0) < 7.6), wear=0.15, solid=True, every=(2, 2))
        # Low banks on each side of the furrow.
        t = np.linspace(0, 1, 30)
        c = furrow(t)
        s = unit(np.cross(unit(np.gradient(c, axis=0)), UP))
        for e in (-1, 1):
            w = np.linspace(-1, 1, 7)
            half = 1.5 + 0.5 * noise(np.stack([t * 9, 0 * t, 0 * t + e], 1), 21)
            hgt = (0.95 + 0.5 * noise(np.stack([t * 14, 0 * t, 0 * t + e * 3], 1), 22)) * smooth(0, 0.08, t) * (1 - smooth(0.75, 1.0, t))
            Q = c[:, None] + s[:, None] * (e * (6.6 + 0.6 * np.sin(t * 5))[:, None] + w[None] * half[:, None])[..., None]
            Q[..., 1] = ground(Q[..., 0], Q[..., 2]) - 0.14 + np.cos(w * np.pi / 2) ** 1.3 * hgt[:, None]
            m.skin(Q, ROCK, OLIVE, flip=bool(np.cross(Q[1, 3] - Q[0, 3], Q[0, 4] - Q[0, 3])[1] < 0), wear=0.2, solid=True, every=(2, 1))
    plant_banks(m)
    plant_furrow(m)
    m.finish(out, "cloche_terre", rays=16, ground=False, cell=26.0, reach=3.0)


FIELDS = ["lupin", "foxglove", "daisy", "clover", "bluebell", "gazania"]


def plant_banks(m):
    rng = m.rng
    n = 21000
    L, q = rng.uniform(-13, 38, n), rng.uniform(-26, 26, n)
    y, d = bank(L, q)
    under = belly(np.clip(L, 0.0, 26.8), q, inside=False)[0]
    over = M[1] - L * np.sin(DIP)
    sheltered = np.abs(q) < 11.5
    rich = drift(L, q, 0.22, 31)
    for i in np.nonzero((d < 0.97) & (d > 0.0))[0]:
        if abs(L[i] - 13.8) < 1.1 + 0.05 * q[i] and q[i] > 0 and rng.random() < 0.7:
            continue                                    # the way in
        p = W3(L[i], y[i], q[i]) - UP * 0.03
        z = rng.random()
        if z < 0.90:
            m.tuft(p, rng.uniform(1.0, 1.7) + 0.7 * max(rich[i], 0)) if rng.random() < 0.72 else m.bloom(["sedge", "clover", "fern", "marram"][rng.integers(4)], p, rng.uniform(0.8, 1.2))
        elif z < 0.955:
            m.bloom(["fern", "daisy", "clover", "fern", "hogweed", "periwinkle"][rng.integers(6)], p, rng.uniform(0.8, 1.3))
        elif z < 0.985:
            m.bloom("foxglove" if rich[i] > 0 else "lupin", p, rng.uniform(0.8, 1.25))
        elif z < 0.989 and d[i] > 0.45:
            m.bush(p, rng.uniform(0.6, 1.1))
    # Inside: ferns and grass under the breach, moss flowers under the holes of the crest.
    n = 2600
    L, q = rng.uniform(9.0, 26.0, n), rng.uniform(-6, 7.4, n)
    y, wall = soil(L, q), belly(L, q)[0]
    lit = np.exp(-((L - 13.6) / 3.6) ** 2 - ((q - 4.5) / 3.4) ** 2) + 0.55 * np.exp(-((L - 17.6) / 2.2) ** 2 - ((q + 3.0) / 1.6) ** 2)
    for i in np.nonzero((y > LEVEL + 0.03) & ((y > wall) | (q > 5.4)) & (rng.random(n) < lit * 1.1))[0]:
        if abs(L[i] - 13.8) < 0.9 and rng.random() < 0.85 or np.hypot(L[i] - 11.4, q[i] - 3.7) < 1.7:
            continue
        p = W3(L[i], y[i], q[i]) - UP * 0.03
        m.tuft(p, rng.uniform(0.4, 0.9)) if rng.random() < 0.72 else m.bloom(["fern", "fern", "periwinkle", "sorrel", "bluebell"][rng.integers(5)], p, rng.uniform(0.5, 1.0))


def plant_furrow(m):
    """Drifts of one flower at a time, thick on the edges, thin where people walk."""
    rng = m.rng
    n = 4600
    t, w = rng.uniform(0.0, 1.0, n), rng.uniform(-8.2, 8.2, n)
    c = furrow(t)
    s = unit(np.cross(unit(furrow(t + 0.01) - furrow(t - 0.01)), UP))
    p = c + s * w[:, None]
    near = np.abs(w) < 1.4 + 0.5 * np.sin(t * 17)
    f = noise(np.stack([p[:, 0] * 0.11, 0 * t, p[:, 2] * 0.075], 1), 41)
    g = noise(np.stack([p[:, 0] * 0.3, 0 * t + 7, p[:, 2] * 0.3], 1), 42)
    for i in range(n):
        x, z = p[i, 0], p[i, 2]
        h = float(ground(x, z))
        r = abs(abs(w[i]) - 6.6 - 0.6 * np.sin(t[i] * 5))
        if r < 1.6:
            h += 0.75 * np.cos(r / 1.6 * np.pi / 2) ** 1.3 * float(smooth(0, 0.08, t[i]) * (1 - smooth(0.75, 1.0, t[i])))
        if near[i]:
            if rng.random() < 0.3:
                m.bloom(["daisy", "clover"][int(g[i] > 0)], vec(x, h - 0.03, z), rng.uniform(0.7, 1.0))
            continue
        # Tall spires on the banks, a carpet between them: the furrow reads as an alley.
        k = int(np.clip((f[i] + 0.5) * 4, 0, 3.999))
        kind = ["lupin", "foxglove", "lupin", "foxglove"][k] if r < 1.9 else ["bluebell", "gazania", "daisy", "bluebell"][k]
        if rng.random() < 0.82 - 0.3 * (g[i] < -0.15):
            m.bloom(kind, vec(x, h - 0.03, z), rng.uniform(0.85, 1.3))


def water(m):
    """Outline of the mirror, read by sites/cloche.gd: pairs of points across the nave."""
    L = np.linspace(0.45, 25.5, 30)
    q = np.linspace(0, 12, 400)
    for i, l in enumerate(L):
        b = belly(l, q)[0]
        inside = np.nonzero(b < LEVEL)[0]
        w = float(q[inside[-1]]) + 0.22 if len(inside) else 0.05
        m.spot(f"water_a{i:02d}", W3(l, LEVEL, w))
        m.spot(f"water_b{i:02d}", W3(l, LEVEL, -w))


def lights(m):
    """Daylight that wanders in the nave, and where the sun comes through (slits: centre, way out, width)."""
    for L, y, q, e, r, c in ((4.0, 17.0, 0.0, 2.9, 19.0, (1.0, 0.95, 0.84)), (6.0, 6.0, 0.0, 1.5, 12.0, (0.78, 0.95, 0.86)), (13.0, 8.0, 3.0, 2.9, 13.0, (1.0, 0.98, 0.86)), (17.0, 17.0, 1.0, 2.3, 14.0, (1.0, 0.94, 0.78)), (18.6, 23.6, -1.0, 1.6, 7.0, (1.0, 0.94, 0.80)), (23.0, 9.0, 0.0, 2.3, 12.0, (1.0, 0.90, 0.70))):
        m.glow(W3(L, y, q), e, r, c)
    slits = []

    def slit(p, n, w):
        slits.append({"p": p, "n": n, "w": w})
    for a, v, w in ((126, 14.3, 0.55), (141, 15.0, 0.55), (156, 15.2, 0.5), (170, 15.1, 0.6), (184, 15.6, 0.7), (EXIT[0], EXIT[1], 1.7), (208, 16.4, 0.6), (222, 16.7, 0.5), (236, 16.1, 0.4), (157, 18.0, 0.4), (163, 20.6, 0.35), (184, 12.6, 0.4), (188, 10.0, 0.3), (221, 19.6, 0.36)):
        slit(*skin_at(v, a, -0.3), w)
    for a, v, r in ((236, 24.3, 0.52), (222, 25.6, 0.40), (205, 24.4, 0.62), (176, 25.9, 0.40), (247, 21.4, 0.42), (262, 24.6, 0.34), (236, 10.4, 0.44), (252, 7.0, 0.36), (150, 24.9, 0.42)):
        slit(*skin_at(v, a, -0.3), r * 1.9)
    for x, y, r in BOLTS:
        slit(M + K * 29.2 - N0 * x + U0 * y, K, r * 1.9)
    for a, v in ((60, 15.2), (84, 14.9)):
        slit(*skin_at(v, a, -0.2), 3.0)
    for rr, q, w in ((7.4, 0.3, 1.7), (7.4, 1.35, 1.7), (7.4, 2.4, 1.7), (7.4, 3.6, 1.7), (12.0, 0.8, 1.5), (12.0, 1.9, 1.5), (12.0, 2.8, 1.5), (3.0, 1.0, 1.4), (12.0, 0.0, 1.5)):
        slit(M + K * 0.4 + N0 * np.cos(q) * rr + U0 * np.sin(q) * rr, -K, w)
    m.meta["slits"] = slits
    m.spot("ball_rest", inner(4.0, 0.0, 1.62)[0])
    m.spot("vista", skin_at(1.3, 178)[0])
    m.spot("crest", skin_at(12.0, 180)[0])
    m.spot("sill", W3(13.6, SILL + 0.1, 6.4))
    m.spot("inside", W3(13.4, float(soil(13.4, 3.4)) + 0.05, 3.4))
    m.pick("mushroom", *W3(24.6, float(soil(24.6, -1.0)), -1.0))
    m.pick("mushroom", *W3(24.0, float(soil(24.0, -2.2)), -2.2))
    m.pick("herb", *W3(15.6, float(soil(15.6, 4.6)), 4.6))
    m.pick("copper", *W3(21.7, float(soil(21.7, 0.2)), 0.2))
    m.pick("crystal", *W3(18.7, DECKS[4], -4.1))
    p = vec(8.2, 0, -28.0)
    m.pick("copper", p[0], float(ground(p[0], p[2])), p[2])
    q = furrow(0.45) + vec(4.5, 0, 0)
    m.pick("herb", q[0], float(ground(q[0], q[2])), q[2])
    q = furrow(0.75) - vec(4.8, 0, 0)
    m.pick("herb", q[0], float(ground(q[0], q[2])), q[2])
    for L in np.arange(1.5, 27, 5.0):
        c = W3(L, 0, 0)
        w = 7.5 if L < 20 else 6.0
        m.foot(c[0] - 2.7, c[2] - w, 5.4, 2 * w)


def greenery(m):
    """What grew on the bronze: grass and saplings along its back, ivy down the flanks, moss everywhere."""
    rng = m.rng
    for _ in range(1500):
        v, a = rng.uniform(1.0, 26.5), rng.normal(182, 26)
        if abs(a - 180) > 48 or not free([[ua(a), v]], 0.35)[0]:
            continue
        p, n = skin_at(v, a)
        soil_ = float(noise((p * 0.21)[None], 51)[0]) * 1.7 + 0.35 - abs(a - 180) / 90
        if n[1] < 0.68 or soil_ < rng.uniform(-0.1, 0.35):
            continue
        z = rng.random()
        if z < 0.86:
            m.tuft(p - UP * 0.03, rng.uniform(0.45, 0.9) + max(soil_, 0) * 0.45)
        elif z < 0.985:
            m.bloom(["fern", "daisy", "sorrel", "thrift", "bluebell", "fern"][rng.integers(6)], p - UP * 0.03, rng.uniform(0.6, 1.0))
        elif soil_ > 0.3:
            m.bush(p - UP * 0.1, rng.uniform(0.45, 0.8))
    for v, a, s in ((10.4, 174, 0.42), (21.8, 188, 0.5), (24.0, 176, 0.34)):
        m.tree(skin_at(v, a)[0] - UP * 0.15, s)
    # Curtains hung where the flank turns under.
    for v, a, w, l in ((2.2, 112, 2.2, 7.0), (0.9, 96, 1.6, 6.0), (9.4, 118, 2.0, 5.5), (18.8, 112, 2.6, 8.5), (21.4, 104, 2.4, 9.0), (24.6, 116, 2.2, 8.0), (26.4, 98, 2.0, 7.0), (11.0, 126, 1.6, 4.5),
                       (3.0, 246, 2.4, 8.0), (7.6, 250, 2.6, 7.0), (12.6, 240, 2.4, 8.0), (19.5, 250, 2.8, 9.0), (24.0, 244, 2.4, 8.0)):
        p, n = skin_at(v, a, 0.05)
        m.curtain(p, unit(n * [1, 0, 1]), w, l)
    # Ivy that follows the curve, up from the mound on both sides of the letters.
    for v0, a0, a1, w in ((22.5, 34, 122, 2.2), (25.4, 30, 140, 1.6), (18.0, 38, 74, 1.0), (1.4, 48, 112, 1.1), (24.0, 236, 330, 2.6), (12.0, 250, 320, 2.4), (3.2, 262, 318, 1.8), (17.5, 262, 322, 1.4)):
        a = a0
        while a < a1:
            t = (a - a0) / (a1 - a0) if a0 < 180 else (a1 - a) / (a1 - a0)
            for _ in range(max(1, int(w * 1.9 * (1 - 0.6 * t)))):
                v = v0 + rng.normal(0, w * 0.5 * (1 - 0.55 * t))
                b = a + rng.uniform(-2.5, 2.5)
                if 0.2 < v < 27 and free([[ua(b) % (TAU * RU), v]], 0.3)[0]:
                    p, n = skin_at(v, b, 0.04)
                    m.clump(p, n, rng.uniform(0.75, 1.15))
            a += 4.4
    # Around the wounds, and down through them into the nave.
    c = np.array(BREACH.exterior.coords)
    for i in range(0, len(c) - 1, 2):
        u, v = c[i]
        a = float(au(u))
        if a < 36:
            continue
        p, n = skin_at(v, a, 0.05)
        if rng.random() < 0.55:
            m.clump(p, n, rng.uniform(0.6, 0.95))
        if a > 60 and rng.random() < 0.6:
            m.meta["strands"].append({"p": p, "n": unit(n * [1, 0, 1]), "l": float(rng.uniform(1.0, 3.4))})
    for a in np.arange(116, 252, 5.0):
        k = min(CRACK, key=lambda g: abs(g.centroid.x - ua(a)))
        v = np.interp(a, [116, 136, 166, 193, 214, 243, 256], [14.3, 14.9, 15.0, 15.8, 16.9, 15.6, 15.9])
        if rng.random() < 0.5 and abs(a - EXIT[0]) > 9:
            p, n = inner(v + rng.uniform(-0.3, 0.3), a, 0.05)
            m.meta["strands"].append({"p": p, "n": KH, "l": float(rng.uniform(1.5, 5.0))})


# ================================================================ brambles

def thorns(m, pts, r, gap=0.45, size=0.12, tint=0):
    """Hooked thorns along a stem."""
    pts = np.asarray(pts, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    pos, nrm, tri = [], [], []
    for s in np.arange(gap * m.rng.random(), d[-1] - 0.1, gap):
        c = np.array([np.interp(s, d, pts[:, k]) for k in range(3)])
        z = unit(np.array([np.interp(s + 0.1, d, pts[:, k]) - np.interp(s - 0.1, d, pts[:, k]) for k in range(3)]))
        o = unit(np.cross(z, m.rng.normal(0, 1, 3)))
        w = np.cross(z, o)
        rr = float(np.interp(s, d, r)) * 0.9
        k = size * m.rng.uniform(0.7, 1.4)
        a, b, e, tip = c + o * rr + z * k * 0.6, c + o * rr - z * k * 0.5 + w * k * 0.32, c + o * rr - z * k * 0.5 - w * k * 0.32, c + o * (rr + k * 1.5) - z * k * 0.7
        i = len(pos)
        pos += [a, b, e, tip]
        nrm += [unit(o + z), unit(o + w - z * 0.3), unit(o - w - z * 0.3), o]
        tri += [[i, i + 3, i + 1], [i + 1, i + 3, i + 2], [i + 2, i + 3, i]]
    if pos:
        pos, nrm, tri = np.array(pos), np.array(nrm), np.array(tri)
        f = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
        out = (f * nrm[tri].mean(1)).sum(1) < 0
        tri[out] = tri[out][:, ::-1]
        m.add(pos, nrm, pos[:, :2] * 2.0, BRAMBLE, tri, 0.8, tint)


def stalk(m, pts, r0, r1, tint, sides=6, seed=0, step=0.75, sway=0.22, thorny=0.0, solid=False):
    """Bramble stem along control points, with the wandering of a thing that grows."""
    pts = np.asarray(pts, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    n = max(3, int(d[-1] / step))
    s = np.linspace(0, d[-1], n + 1)
    k = [_slopes(d, pts[:, i]) for i in range(3)]
    q = np.stack([curve(s, d, pts[:, i], k[i]) for i in range(3)], 1)
    q += np.stack([noise(np.stack([s * 0.35, 0 * s + i * 3.7, 0 * s + seed], 1), seed % 97 + i) for i in range(3)], 1) * sway * np.sin(np.pi * np.clip(s / d[-1], 0, 1))[:, None] ** 0.5
    r = r0 + (r1 - r0) * (s / d[-1])
    m.limb(q, r, BRAMBLE, tint, sides, rough=0.12, wear=float(m.rng.uniform(0.1, 0.8)), solid=solid)
    if thorny:
        thorns(m, q, r, thorny, 0.10 + r0 * 0.35, tint)
    return q, r


def polar(rho, phi, w=0.0):
    """Point of the rose window: distance from its middle, angle (0 = north, 90 = up), towards the nave."""
    rho, phi, w = np.broadcast_arrays(np.asarray(rho, float), np.radians(phi), np.asarray(w, float))
    return M + K * (0.55 + w[..., None]) + N0 * (np.cos(phi) * rho)[..., None] + U0 * (np.sin(phi) * rho)[..., None]


def rosace(out):
    """The mouth of the bell, woven shut: a rose window that grew. Twelve petals, three crowns, wild roses."""
    m = Works(84)
    rng = m.rng
    roses = []

    def flowers(q, n, s=1.0):
        for _ in range(n):
            i = rng.integers(1, len(q) - 1)
            p = q[i] + rng.normal(0, 0.16, 3)
            if p[1] > 4.0 or rng.random() < 0.3:
                roses.append({"p": p, "n": unit(-K * rng.choice([1.0, 1.0, -1.0]) + rng.normal(0, 0.45, 3)), "s": float(rng.uniform(0.75, 1.25) * s)})

    def leaves(q, r, gap):
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
        for s in np.arange(rng.random() * gap, d[-1], gap):
            p = np.array([np.interp(s, d, q[:, k]) for k in range(3)])
            if p[1] > 3.9:
                n = K * rng.choice([-1.0, 1.0]) + UP * 0.25 + rng.normal(0, 0.3, 3)
                m.clump(p + unit(n) * (float(np.interp(s, d, r)) + 0.03), n, rng.uniform(0.38, 0.62))
    RR = 15.35
    with m.steel():
        def ring_(rho, amp, waves, phase, r, wob, sides, seed, gap):
            for part in range(3):
                phi = np.linspace(part * 120 - 4, part * 120 + 124, 22)
                x = np.radians(phi) * waves + phase
                pts = polar(rho + amp * np.cos(x), phi, 0)
                pts = pts + K * (wob * np.sin(x))[:, None]
                hidden = pts[:, 1] < 2.6
                if hidden.all():
                    continue
                keep = ~hidden
                for run_ in np.split(np.arange(len(pts)), np.nonzero(np.diff(keep.astype(int)))[0] + 1):
                    if keep[run_[0]] and len(run_) > 3:
                        q, rr = stalk(m, pts[run_], r, r * rng.uniform(0.8, 1.1), 0, sides, seed + part, step=0.95, sway=0.18)
                        leaves(q, rr, gap)
                        flowers(q, int(len(q) * 0.55))
        for i in range(3):
            ring_(RR - 0.35, 0.42, 9, i * TAU / 3, 0.30, 0.34, 7, 100 + 10 * i, 1.3)
        for i in range(2):
            ring_(10.1, 0.34, 8, i * TAU / 2, 0.17, 0.24, 6, 200 + 10 * i, 1.9)
        for i in range(3):
            ring_(4.7, 0.3, 6, i * TAU / 3, 0.15, 0.2, 6, 300 + 10 * i, 1.7)
        for i in range(12):                              # petals: two stems cross from crown to crown
            f = i * 30.0 + 15
            for s in (-1, 1):
                ends = [polar(RR, f - s * 1.0), polar(12.6, f + s * 9.0, 0.16 * s), polar(10.0, f + s * 14.6, 0.1 * s), polar(7.2, f + s * 9.5, -0.12 * s), polar(4.7, f + s * 0.8)]
                y = np.array([p[1] for p in ends])
                if (y < 2.4).sum() > 1:
                    ends = [p for p in ends if p[1] > 1.6]
                    if len(ends) < 3:
                        continue
                q, r = stalk(m, ends, 0.21, 0.11, 0, 6, 400 + i * 2 + s, step=0.9, sway=0.2)
                leaves(q, r, 2.0)
                flowers(q, 8)
            q, r = stalk(m, [polar(RR, f + 15), polar(12.9, f + 15 + rng.uniform(-3, 3)), polar(10.4, f + 15)], 0.13, 0.07, 0, 5, 500 + i, step=0.9)
            flowers(q, 3)
        for i in range(6):                               # the heart: six curls that never quite meet
            f = i * 60.0 + 10
            t = np.linspace(0, 1, 9)
            pts = np.array([polar(4.6 * (1 - 0.82 * x), f + 150 * x, 0.12 * np.sin(x * 9 + i)) for x in t])
            q, r = stalk(m, pts, 0.12, 0.05, 0, 5, 600 + i, step=0.55, sway=0.08)
            leaves(q, r, 1.8)
            flowers(q, 6, 1.25)
        for i in range(9):                               # trunks out of the bank
            phi = 180 + 22 + i * 17.0
            a = polar(13.2 + rng.uniform(-0.6, 0.6), phi, rng.uniform(-1.2, -0.3))
            a[1] = 2.9
            b = polar(RR - 1.0, 180 + (phi - 180) * 0.62 + (0 if phi < 270 else 68), -0.35)
            q, r = stalk(m, [a, a + UP * 1.3 + rng.normal(0, 0.3, 3) - K * 0.3, (a + b) / 2 + UP * 0.6, b], 0.42, 0.2, 0, 8, 700 + i, sway=0.5, thorny=0.7)
            leaves(q, r, 0.8)
            flowers(q, 8)
        for i in range(56):                              # shoots
            rho, phi = rng.choice([RR, 10.1, 4.9]) + rng.uniform(-0.3, 0.3), rng.uniform(-10, 190)
            a = polar(rho, phi)
            if a[1] < 4.0:
                continue
            e = unit(rng.normal(0, 1) * N0 + rng.normal(0.35, 1) * U0) * rng.uniform(1.0, 2.3)
            o = -K * rng.uniform(-0.5, 0.9)
            q, r = stalk(m, [a, a + e * 0.5 + o * 0.5 + UP * 0.25, a + e + o - UP * 0.1], 0.065, 0.02, 0, 4, 800 + i, step=0.5)
            leaves(q, r, 0.7)
            flowers(q, 3, 0.95)
    # Nobody goes through the window: a pane behind the stems.
    q = np.linspace(0, TAU, 25)
    P = np.stack([np.array([polar(r, np.degrees(t)) for t in q]) for r in (0.0, RR + 0.4)])
    m.collide_grid(P)
    m.meta["roses"] = roses
    m.finish(out, "cloche_rosace", rays=20, ground=False, cell=26.0, reach=3.0)


def edge_points(poly, n, rng, lo=30, hi=180):
    """Points on the rim of a wound: (v, a, opposite v, a)."""
    c = np.array(shapely.segmentize(LineString(poly.exterior.coords), 0.5).coords)
    a = au(c[:, 0])
    c, a = c[(a > lo) & (a < hi)], a[(a > lo) & (a < hi)]
    out = []
    mid = poly.centroid
    while len(out) < n:
        i, j = rng.integers(len(c)), rng.integers(len(c))
        if (c[i, 1] - mid.y) * (c[j, 1] - mid.y) < 0 and abs(a[i] - a[j]) < 34:
            out.append((c[i, 1], a[i], c[j, 1], a[j]))
    return out


def ronces(out):
    """Living brambles in the breach and in the hole of the crest: closed until the Couronne-Ronce is gone."""
    m = Works(85)
    rng = m.rng
    with m.steel():
        def weave(poly, n, bulge, r, seed, lo=30, hi=180, gap=0.55):
            for i, (v0, a0, v1, a1) in enumerate(edge_points(poly, n, rng, lo, hi)):
                t = np.linspace(0, 1, 6)
                over = 1.18
                vv, aa = v0 + (v1 - v0) * (t * over - (over - 1) / 2), a0 + (a1 - a0) * t + 7 * np.sin(np.pi * t) * rng.uniform(-1, 1)
                h = -0.25 + (bulge * rng.uniform(0.2, 1.0) + 0.3) * np.sin(np.pi * t)
                k = r * rng.uniform(0.45, 1.15)
                q, rr = stalk(m, skin_at(vv, aa, h)[0], k, k * 0.6, 1, 7 if k > 0.14 else 5, seed + i, step=0.6, sway=0.35, thorny=0.5 if k > 0.12 else 0.7)
                for p in q[1:-1]:
                    if rng.random() < gap:
                        nn = unit(p - (M + K * ((p - M) @ K))) + rng.normal(0, 0.35, 3)
                        m.clump(p + unit(nn) * 0.12, nn, rng.uniform(0.55, 0.95))
        weave(BREACH, 58, 1.25, 0.27, 1000, 27, 112)
        weave(DOOR, 11, 0.45, 0.13, 1200, 150, 250)
        for i in range(9):                               # stems that come out of the mound
            L = 13.6 + rng.uniform(-3.2, 3.2)
            a = W3(L, SILL - 0.4, 7.4 + rng.uniform(0, 1.8))
            b = skin_at(15.2 + rng.uniform(-2.6, 2.6), rng.uniform(58, 98), 0.4)[0]
            q, r = stalk(m, [a, a + UP * 2.0 + N0 * rng.uniform(0.3, 1.4), (a + b) / 2 + N0 * 0.8, b], 0.36, 0.16, 1, 8, 1300 + i, sway=0.5, thorny=0.5)
            for p in q[1:]:
                m.clump(p + rng.normal(0, 0.15, 3), N0 + rng.normal(0, 0.4, 3), rng.uniform(0.6, 1.0))
    v, a = np.meshgrid(np.linspace(11.6, 19.4, 7), np.linspace(24, 114, 10), indexing="ij")
    m.collide_grid(skin_at(v, a, 0.45)[0])
    v, a = np.meshgrid(np.linspace(14.2, 17.6, 3), np.linspace(188, 206, 3), indexing="ij")
    m.collide_grid(skin_at(v, a, 0.1)[0])
    m.finish(out, "cloche_ronces", rays=20, ground=False, cell=0, reach=3.0)


def seches(out):
    """The same brambles once they have let go: grey stems curled back from the opening."""
    m = Works(86)
    rng = m.rng
    with m.steel():
        c = np.array(shapely.segmentize(LineString(BREACH.exterior.coords), 0.6).coords)
        a = au(c[:, 0])
        c, a = c[(a > 38) & (a < 110)], a[(a > 38) & (a < 110)]
        for i in range(24):
            j = rng.integers(len(c))
            s = np.sign(c[j, 1] - 15.2) or 1
            v, b = c[j, 1], a[j]
            f = rng.uniform(1.4, 3.6)
            hang = rng.uniform(-10, 2)
            pts = [skin_at(v + s * 1.6, b + rng.uniform(-6, 6), 0.05)[0], skin_at(v + s * 0.2, b, 0.45)[0], skin_at(v - s * 0.5, b + hang * 0.6, 0.7)[0], skin_at(v - s * 0.15, b + hang - f * 2.5, 0.35)[0] - UP * f * 0.45]
            k = rng.uniform(0.07, 0.24)
            stalk(m, pts, k, k * 0.3, 2, 7 if k > 0.14 else 5, 1400 + i, step=0.45, sway=0.3, thorny=0.6 if k > 0.12 else 0)
        for i in range(8):                               # fallen across the mound, clear of the way in
            side = -1 if i % 2 else 1
            L, q0 = 13.7 + side * rng.uniform(2.4, 4.6), rng.uniform(6.8, 11.5)
            d = rng.uniform(-0.5, 0.5)
            pts = []
            for t in np.linspace(-1, 1, 5):
                l, q = L + np.sin(d) * t * 1.9, q0 + np.cos(d) * t * 1.9
                pts.append(W3(l, float(bank(l, q)[0]) + 0.12 + 0.25 * np.cos(t * 3 + i), q))
            stalk(m, pts, 0.2, 0.07, 2, 6, 1500 + i, step=0.5, sway=0.2, thorny=0.6)
        for i in range(5):
            b = 197 + rng.choice([-1, 1]) * rng.uniform(6, 9)
            stalk(m, [skin_at(EXIT[1] - 1.8, b, 0.06)[0], skin_at(EXIT[1], b + 1, 0.25)[0], skin_at(EXIT[1] + 1.7, b - 2, 0.05)[0]], 0.09, 0.04, 2, 5, 1600 + i, step=0.45)
    m.finish(out, "cloche_seches", rays=20, ground=False, cell=0, reach=3.0)


def loin(out):
    """Silhouette for the horizon."""
    m = Works(87)
    with m.steel():
        a = np.linspace(-90, 270, 29)
        vs = np.array([0, 0.8, 2.0, 3.6, 6.0, 9.0, 13.0, 18.0, 22.0, 24.6, 26.2, V1])
        P = np.stack([skin_at(np.full(len(a), v), a)[0] for v in vs])
        H = np.stack([M + K * float(head(r)) + spoke(a)[0] * r for r in (7.0, 4.0, 0.01)])
        P = np.concatenate([P, H])
        m.skin(P, BRONZE, 0, flip=False, back=(BRONZE, 2), wear=0.3, close=True, split=False)
        C = HUB + K * 5.4
        d = unit(N0 * -0.86 + U0 * 0.52 + K * 0.06)
        m.limb([HUB, HUB + K * 4.9], [3.4, 2.4], BRONZE, 0, 8)
        m.bar(C - d * 3.4, C + d * 7.4, 1.7, 1.55, CORRODED, BROWN, up=K)
        m.bar(vec(-32, 0, -4.2), HUB + N0 * 5.4 + K * 0.75 - UP * 1.2, 1.5, 1.7, CORRODED, BROWN)
        L, q = np.meshgrid(np.arange(-13, 39.1, 4.0), np.arange(-26, 26.1, 4.0), indexing="ij")
        y, e = bank(L, q)
        m.skin(W3(L, y, q), ROCK, OLIVE, flip=True, keep=(e[1:, 1:] + e[:-1, :-1]) / 2 < 1.0, wear=0.2)
        for i in range(12):
            f = i * 30.0 + 15
            if polar(9.0, f)[1] > 3.5:
                m.limb([polar(15.3, f), polar(10.0, f + 14), polar(4.7, f)], 0.3, BRAMBLE, 0, 4)
                m.limb([polar(15.3, f), polar(10.0, f - 14), polar(4.7, f)], 0.3, BRAMBLE, 0, 4)
    m.finish(out, "cloche_loin", rays=16, ground=False, cell=0, reach=8.0)


MODELS = {"cloche": cloche, "cloche_terre": terre, "cloche_battant": battant, "cloche_rosace": rosace, "cloche_ronces": ronces, "cloche_seches": seches, "cloche_loin": loin}

if __name__ == "__main__":
    run(MODELS)
