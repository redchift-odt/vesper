"""What moves when somebody lends a hand (Les Friches): the great lamp of glass floats of the crane, the jet of the
dam, the singing stones of the quarry, the strings of lamps of the stranded ship, the start of the velodrome.

    python works_deeds.py <raw folder> [name ...]          then sites/works/bake.gd
"""
import numpy as np
from shapely.geometry import Polygon, box as rect

from camp_models import BOARDS, CANVAS, CREAM as LINEN, MADDER, OCHRE as SAFFRON, TIMBER
from works_lib import *
from works_track import lettering


def bulb(m, p, r, c):
    """A lamp of place.gd bulbs(): place, radius, colour."""
    m.meta.setdefault("bulbs", []).append({"p": np.asarray(p, float), "r": float(r), "c": vec(*c)})


HONEY, AMBER, RUBY, SEA, LEAF = (1.0, 0.72, 0.36), (1.0, 0.50, 0.16), (1.0, 0.24, 0.12), (0.30, 0.82, 0.72), (0.62, 0.86, 0.30)


# ================================================================ the quay

def lustre(out):
    """Net floats of blown glass on three hoops: hung from the crane, it is the lamp of the whole port. Origin: its hook."""
    m = Works(401)
    rng = m.rng
    hoops = ((2.7, -4.3, 20), (1.9, -3.2, 14), (1.05, -2.2, 8))
    with m.steel():
        m.lathe(vec(0, -0.42, 0), [(0.10, 0.0), (0.14, 0.05), (0.14, 0.12), (0.05, 0.2), (0.05, 0.36)], CAST, 0, 10)
        q = np.linspace(0, TAU, 13)
        m.rod([vec(np.cos(t) * 0.11, np.sin(t) * 0.11, 0) for t in q], 0.03, CAST, 0, 6)
        for r, y, n in hoops:
            sides = max(18, int(r * 14))
            m.lathe(vec(0, y, 0), [(r - 0.02, -0.05), (r + 0.02, -0.05), (r + 0.02, 0.05), (r - 0.02, 0.05), (r - 0.02, -0.05)], CORRODED, BROWN, sides)
            for k in range(3):
                d = vec(np.cos(k * np.pi / 3), 0, np.sin(k * np.pi / 3))
                m.bar(vec(0, y, 0) - d * r, vec(0, y, 0) + d * r, 0.05, 0.03, IRON, 0, caps=False)
            m.lathe(vec(0, y - 0.06, 0), [(0.001, 0), (0.16, 0.0), (0.16, 0.12), (0.001, 0.12)], CAST, 0, 10)
    with m.on("cloth"):
        for i, (r, y, n) in enumerate(hoops):
            up = hoops[i + 1] if i < 2 else (0.10, -0.40, 0)
            for k in range(6):                               # ropes from hoop to hoop
                a = TAU * k / 6 + i * 0.26
                d = vec(np.cos(a), 0, np.sin(a))
                m.rod([d * r + UP * y, d * up[0] + UP * up[1]], 0.022, CANVAS, SAFFRON, 5)
            for k in range(n):
                a = TAU * (k + 0.5) / n
                drop = (0.42, 0.72, 0.55, 0.95)[k % 4] + rng.uniform(-0.05, 0.05)
                size = rng.uniform(0.18, 0.29)
                p = vec(np.cos(a) * r, y, np.sin(a) * r)
                c = p - UP * (drop + size)
                m.rod([p, c + UP * size], 0.012, CANVAS, SAFFRON, 4)
                for t in (0.0, np.pi / 3, 2 * np.pi / 3):    # the net round the float
                    e = vec(np.cos(t), 0, np.sin(t))
                    m.rod([c + (e * np.cos(w) + UP * np.sin(w)) * size * 1.06 for w in np.linspace(0, TAU, 11)], 0.008, CANVAS, SAFFRON, 3)
                bulb(m, c, size, [SEA, AMBER, LEAF, HONEY, SEA, HONEY][rng.integers(6)])
        for k in range(12):                                  # ribbons of the port
            a = TAU * k / 12 + 0.1
            d, t = vec(np.cos(a), 0, np.sin(a)), vec(-np.sin(a), 0, np.cos(a))
            p = d * 2.71 - UP * 4.3
            L = rng.uniform(0.8, 1.5)
            P = np.array([[p + t * s * 0.06 - UP * L * v + d * 0.10 * np.sin(v * 4 + k) for s in (-1, 1)] for v in np.linspace(0, 1, 5)])
            m.skin(P, CANVAS, [MADDER, SAFFRON, LINEN][k % 3], back=(CANVAS, [MADDER, SAFFRON, LINEN][k % 3]))
    m.finish(out, "quai_lustre", rays=14, ground=False, cell=0, reach=2.0)


def winch(out):
    """Hand winch bolted to the leg of the crane; its cable goes up to the jib. The wheel is a model of its own (quai_manivelle)."""
    m = Works(402)
    with m.steel():
        m.box(vec(0, 0.06, 0), (1.3, 0.12, 0.9), RIVETED, 0, solid=True)
        for s in (-1, 1):
            m.cut(Polygon([(-0.42, 0), (0.42, 0), (0.16, 1.25), (-0.16, 1.25)]), vec(s * 0.42 - 0.03, 0.12, 0), -Z, UP, 0.06, CAST, OCHRE, solid=False)
            m.lathe(vec(s * 0.42, 1.06, 0) - X * 0.06, [(0.001, 0), (0.12, 0), (0.12, 0.12), (0.001, 0.12)], BRASS, 0, 12, axis=X)
        m.collide_box(vec(0, 0.65, 0), X, UP, Z, vec(0.5, 0.6, 0.3))
        m.lathe(vec(-0.36, 1.06, 0), [(0.30, 0), (0.30, 0.04), (0.17, 0.06), (0.17, 0.66), (0.30, 0.68), (0.30, 0.72)], CAST, 0, 18, axis=X)
        for k in range(9):
            m.lathe(vec(-0.27 + k * 0.06, 1.06, 0), [(0.17, 0), (0.20, 0.03), (0.17, 0.06)], IRON, 0, 14, axis=X)
        m.bar(vec(0.30, 1.36, 0.22), vec(0.30, 1.30, -0.06), 0.03, 0.05, BRASS, 0)               # its pawl
        m.panel(vec(-0.30, 0.32, 0.36), X, UP, 0.6, 0.30, PWOOD, NAVY, 0.03, tops=True)
        with m.on("steel@60"):
            lettering(m, "LUSTRE", vec(0, 0.40, 0.37), X, UP, 0.13, CREAM)
    m.finish(out, "quai_treuil", rays=16, ground=True, cell=0, reach=1.5)


def crank(out):
    """Its great wheel, around x."""
    m = Works(403)
    with m.steel():
        m.wheel(vec(0, 0, 0), X, 0.62, 0.06, 6, CAST, BRICKRED, rim=0.06, hub=0.11, spoke=0.045, sides=26)
        m.lathe(vec(0.02, 0.50, 0), [(0.02, 0), (0.036, 0.03), (0.032, 0.2), (0.001, 0.22)], DOORS, OCHRE, 9, axis=X)
    m.finish(out, "quai_manivelle", rays=10, ground=False, cell=0, reach=1.0)


# ================================================================ the quarry

STONES = (2.05, 1.80, 1.58, 1.38, 1.20)                     # lengths, from the lowest voice to the highest


def frame(out):
    """Beam on two trestles where the five stones hang; a mallet of boxwood on its nail."""
    m = Works(411)
    rng = m.rng
    H, L = 2.75, 2.75
    with m.on("wood"):
        for s in (-1, 1):
            for e in (-1, 1):
                m.bar(vec(s * L + s * 0.12, -0.5, e * 0.95), vec(s * L, H + 0.12, e * 0.06), 0.17, 0.15, TIMBER, wear=rng.uniform(0, 1))
            m.bar(vec(s * L + s * 0.07, 0.75, -0.72), vec(s * L + s * 0.07, 0.75, 0.72), 0.12, 0.13, TIMBER, wear=rng.uniform(0, 1))
            m.collide_box(vec(s * (L + 0.06), 1.2, 0), X, UP, Z, vec(0.14, 1.3, 0.55))
            m.bar(vec(s * (L - 0.75), H + 0.04, 0), vec(s * (L + 0.03), 1.95, 0), 0.10, 0.12, TIMBER, wear=rng.uniform(0, 1))
        m.bar(vec(-L - 0.45, H + 0.16, 0), vec(L + 0.45, H + 0.16, 0), 0.20, 0.24, TIMBER, wear=0.4)
        # Its sign, cut by the quarrymen.
        m.bar(vec(-2.0, H + 0.47, 0.06), vec(2.0, H + 0.47, 0.06), 0.05, 0.36, BOARDS, wear=0.5)
        for s in (-1, 1):
            m.bar(vec(s * 1.62, H + 0.2, 0.03), vec(s * 1.62, H + 0.6, 0.03), 0.07, 0.05, TIMBER, wear=0.4)
        # Mallet.
        p = vec(L + 0.20, 1.25, 0.62)
        m.rod([p, p + vec(0.02, 0.62, -0.12)], 0.018, TIMBER, 0, 6)
        m.bar(p + vec(-0.13, -0.02, 0.0), p + vec(0.13, -0.02, 0.0), 0.12, 0.13, TIMBER, wear=0.9)
    with m.steel():
        with m.on("steel@60"):
            lettering(m, "DE LA GRANDE À LA PETITE", vec(0, H + 0.475, 0.090), X, UP, 0.17, CREAM)
        for s in (-1, 1):
            m.lathe(vec(s * (L + 0.45), H + 0.16, 0) - X * s * 0.02, [(0.001, 0), (0.09, 0.0), (0.09, 0.05), (0.001, 0.06)], CAST, 0, 8, axis=X * s)
    x = -2.15
    for i, l in enumerate(STONES):
        m.spot(f"stone_{i}", vec(x, H - 0.10, 0))
        with m.steel():
            for s in (-1, 1):
                m.rod([vec(x + s * 0.16, H + 0.30, 0.0), vec(x + s * 0.16, H - 0.02, 0.0)], 0.012, IRON, 0, 5)
        x += 1.075
    m.spot("player", vec(0, 0, 1.1))
    for k in range(26):
        p = vec(rng.uniform(-3.4, 3.4), -0.02, rng.uniform(-1.0, 1.0))
        m.bloom(["daisy", "clover", "gazania", "thrift"][rng.integers(4)], p, rng.uniform(0.6, 1.0)) if rng.random() < 0.6 else m.tuft(p, rng.uniform(0.3, 0.6))
    m.finish(out, "carriere_portique", rays=20, ground=True, cell=0, reach=2.0)


def stone(i):
    """Slab of white stone with i + 1 studs of brass, hung from the origin by two ropes."""
    def make(out):
        m = Works(420 + i)
        l, w = STONES[i], 0.50 - 0.025 * i
        rng = m.rng
        # An outline split by hand, never quite straight.
        side = lambda s: [(s * (w / 2 + rng.uniform(-0.018, 0.018)), -0.28 - l * t) for t in np.linspace(0.02, 0.98, 6)]
        poly = Polygon([(-w * 0.36, -0.28), (w * 0.36, -0.28), *side(1), (w * 0.34, -0.28 - l), (-w * 0.34, -0.28 - l), *side(-1)[::-1]]).buffer(0)
        with m.steel():
            m.cut(poly, vec(0, 0, 0.055), X, UP, 0.11, LIMEWASH, 0, back=LIMEWASH, rim=WHITEROCK, bevel=0.018, solid=False)
            for k in range(i + 1):
                c = vec((k - i / 2) * 0.075, -0.28 - l * 0.76, 0.055)
                m.lathe(c, [(0.026, 0.0), (0.024, 0.012), (0.001, 0.016)], BRASS, 0, 8, axis=Z)
        with m.on("cloth"):
            for s in (-1, 1):
                for e in (-1, 1):
                    m.rod([vec(s * 0.16, 0.02, 0), vec(s * 0.16, -0.24, e * 0.06), vec(s * 0.16, -0.40, e * 0.066)], 0.013, CANVAS, SAFFRON, 5)
        m.finish(out, f"carriere_pierre_{i}", rays=14, ground=False, cell=0, reach=1.5)
    return make


# ================================================================ the dam

def gate(jet):
    def make(out):
        import works_dam as dam
        land = Land("barrage")
        m = Works(431)
        u, v = 7.6, 3.4
        d = float(dam.thick(v))
        a = dam.on_dam(np.array(u), np.array(v), np.array(d - 0.4))
        way = unit(-dam.out_dir(np.array(u)) * 0.92 + dam.DOWN * 0.25)
        way[1] = 0
        side = np.cross(UP, way)
        lip = a + way * 1.9
        if not jet:                                          # iron mouth with its flange, streaked with rust
            with m.steel():
                m.lathe(a, [(0.95, 0), (0.95, 0.34), (0.66, 0.42), (0.66, 1.75), (0.82, 1.78), (0.82, 1.95), (0.56, 1.95), (0.56, 0.2), (0.001, 0.2)], RIVETED, BROWN, 26, axis=way)
                for k in range(12):
                    q = TAU * k / 12
                    m.lathe(a + (side * np.cos(q) + UP * np.sin(q)) * 0.82 + way * 0.34, [(0.05, 0), (0.05, 0.05), (0.001, 0.06)], CAST, 0, 6, axis=way)
                m.bar(a + way * 1.5 - UP * 0.62, a - UP * 1.7 + way * 0.1, 0.2, 0.22, IRON, 0)
            m.finish(out, "barrage_bouche", rays=20, ground=False, cell=0, reach=3.0)
            return
        # Thick jet that opens like a fan: layers one inside the other, more and more frayed.
        foot = float(land(lip[0] + way[0] * 9, lip[2] + way[2] * 9))
        end = max(foot, WATER)
        speed = way * 8.6
        T = np.sqrt(2 * (lip[1] - end) / 9.8)
        ts = np.linspace(0, 1, 18) ** 0.85 * T
        for k in range(3):
            rad = 0.50 - 0.13 * k
            qs = np.linspace(0, TAU, 15)
            P = np.zeros((len(ts), len(qs), 3))
            for i, t in enumerate(ts):
                f = t / T
                c = lip + speed * t * (1 + 0.05 * (k - 1)) - UP * 4.9 * t * t
                open_ = 1 + 2.3 * f * f + 0.15 * k * f
                fray = 1 + 0.30 * f * noise(np.stack([np.cos(qs) * 2.1 + 7 * k, np.sin(qs) * 2.1, 0 * qs + f * 2.4], 1), 40 + k)
                P[i] = c + (side * np.cos(qs)[:, None] * 1.25 + UP * np.sin(qs)[:, None] * 0.8) * (rad * open_ * fray)[:, None]
            uv = np.stack([np.broadcast_to(qs / TAU * 3.7 * 0.999 + 3.7 * k + 0.001, P.shape[:2]), np.broadcast_to(ts[:, None] * 6.0, P.shape[:2])], -1)
            with m.on("fall"):
                m.skin(P, 0, 0, uv=uv, wear=np.broadcast_to((0.10 + 0.90 * ts / T)[:, None], P.shape[:2]))
        m.spot("mouth", lip)
        m.spot("foot", vec(*(lip + speed * T)[[0]], end, (lip + speed * T)[2]))
        m.finish(out, "barrage_jet", rays=4, ground=False, cell=0)
    return make


# ================================================================ the stranded ship

def festoon(m, a, b, sag, step, tones, seed=0):
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = max(4, int(np.linalg.norm(b - a) / step))
    m.cable(a, b, sag, 0.014, IRON, 0, n=max(8, n // 2), sides=3)
    for k in range(1, n):
        t = k / n
        p = a * (1 - t) + b * t - UP * sag * 4 * t * (1 - t)
        m.lathe(p - UP * 0.10, [(0.03, 0.0), (0.035, 0.05), (0.012, 0.10)], BRASS, 0, 5)
        bulb(m, p - UP * 0.20, 0.10, tones[int(rng.integers(len(tones)))])


def dress(out):
    """Strings of lamps from the mast to the stern, to the crane and to the broken edge, in the frame of the stern half."""
    from works_port import Ship
    m = Works(441)
    D = Ship.D
    tones = [HONEY, HONEY, AMBER, RUBY, HONEY, SEA]
    with m.on("steel@320"):
        top = vec(20.2, D + 2.75 * 5 + 2.85 + 11.5, 0.0)
        for s in (-1, 1):
            festoon(m, top, vec(2.6, D + 1.4, 7.4 * s), 2.2, 1.25, tones, 3 + s)
        hinge = vec(53.6, D + 12.6, 1.0)
        festoon(m, top, hinge, 2.6, 1.25, tones, 7)
        festoon(m, hinge, vec(77.0, D + 1.6, -9.0), 1.6, 1.25, tones, 8)
        festoon(m, hinge, vec(77.0, D + 1.6, 9.0), 1.6, 1.25, tones, 9)
        rail_lamps(m, 3.0, 76.0, [(41.0, 45.5, -1), (62.0, 67.0, 1)], tones, 11)
    m.finish(out, "cargo_guirlande", rays=4, ground=False, cell=0)


def rail_lamps(m, u0, u1, gaps, tones, seed):
    """A lamp every three metres on the bulwarks: at night they draw the whole ship. gaps: (from, to, side)."""
    from works_port import Ship
    ship = Ship(m)
    rng = np.random.default_rng(seed)
    for s in (-1, 1):
        us = np.arange(u0, u1, 3.0)
        p = ship.shape(us, s * np.where(us > 122.0, ship.S + 2.4, ship.S))         # the forecastle is a deck higher
        last = None
        for u, q in zip(us, p):
            if any(a < u < b and side == s for a, b, side in gaps):
                last = None
                continue
            foot = q - Z * 0.12 * s
            m.rod([foot - UP * 0.1, foot + UP * 0.62], 0.018, IRON, 0, 4)
            if last is not None:
                m.cable(last, foot + UP * 0.60, 0.10, 0.012, IRON, 0, n=5, sides=3)
            last = foot + UP * 0.60
            m.lathe(foot + UP * 0.58, [(0.03, 0.0), (0.035, 0.05), (0.012, 0.10)], BRASS, 0, 5)
            bulb(m, foot + UP * 0.76, 0.12, tones[int(rng.integers(len(tones)))])


def dress_bow(out):
    """The same feast on the bow half: from the foremast to the stem, to the bulwarks and to the broken edge."""
    from works_port import Ship
    m = Works(443)
    D = Ship.D
    tones = [HONEY, HONEY, AMBER, RUBY, HONEY, SEA]
    top = D + 2.6
    with m.on("steel@320"):
        mast = vec(124.6, top + 15.4, 0.0)
        festoon(m, mast, vec(137.0, top + 1.1, 0.0), 1.0, 1.25, tones, 21)
        for s in (-1, 1):
            festoon(m, mast, vec(89.0, D + 1.5, 9.6 * s), 2.4, 1.25, tones, 23 + s)
        rail_lamps(m, 89.0, 133.0, [(97.0, 104.0, -1)], tones, 27)
    m.finish(out, "cargo_guirlande_b", rays=4, ground=False, cell=0)


# ================================================================ the velodrome

def start(out):
    """Striped post of the start, its flag of canvas, a slate for the best time. +z looks at the riders."""
    m = Works(451)
    with m.steel():
        for k in range(8):
            m.lathe(vec(0, 0.1 + k * 0.32, 0), [(0.055, 0), (0.055, 0.32)], PAINT, BRICKRED if k % 2 else CREAM, 10)
        m.lathe(vec(0, 0, 0), [(0.24, 0), (0.24, 0.05), (0.10, 0.12), (0.055, 0.14)], CAST, 0, 14)
        m.lathe(vec(0, 2.66, 0), [(0.055, 0), (0.09, 0.03), (0.09, 0.09), (0.03, 0.16), (0.001, 0.18)], BRASS, 0, 10)
        m.collide_box(vec(0, 1.3, 0), X, UP, Z, vec(0.06, 1.3, 0.06))
        m.panel(vec(-0.62, 1.86, 0.06), X, UP, 1.24, 0.42, PWOOD, NAVY, 0.035, tops=True)
        m.panel(vec(-0.40, 1.02, 0.07), X, UP, 0.80, 0.62, SLATES, 0, 0.03, tops=True)
        for a, b in ((vec(-0.44, 1.0, 0.08), vec(0.44, 1.0, 0.08)), (vec(-0.44, 1.66, 0.08), vec(0.44, 1.66, 0.08)), (vec(-0.42, 1.0, 0.08), vec(-0.42, 1.66, 0.08)), (vec(0.42, 1.0, 0.08), vec(0.42, 1.66, 0.08))):
            m.bar(a, b, 0.05, 0.05, DOORS, BROWN)
        with m.on("steel@90"):
            lettering(m, "UN TOUR", vec(0, 1.97, 0.065), X, UP, 0.20, CREAM)
    m.spot("slate", vec(0, 1.33, 0.095))
    m.finish(out, "velo_depart", rays=16, ground=True, cell=0, reach=1.5)


# ================================================================ the gasometer

def burners(out):
    """Two gas burners on every standing column at each crown, in the order they catch; a stop valve in the arena."""
    from works_pit import R, N, STUMP, TIER, az
    m = Works(461)
    land = Land("gazometre")
    g = lambda x, z: float(land(x, z)) - land.y
    with m.steel(200):
        for j, y in enumerate((TIER[1] + 2.3, TIER[2] + 2.3, TIER[3] - 2.1)):
            for i in range(N):
                k = (13 + i) % N
                if y > STUMP.get(k, TIER[3]):
                    continue
                a = az(k)
                e = vec(np.cos(a), 0, np.sin(a))
                for s in (-1, 1):
                    t = np.cross(UP, e) * s
                    c = e * R + UP * y
                    tip = c + t * 1.18 + UP * 0.16
                    m.rod(bezier(c + t * 0.36 - UP * 0.42, c + t * 0.80 - UP * 0.62, tip - UP * 0.34, 7), 0.034, CAST, NAVY, 6)
                    m.lathe(tip - UP * 0.36, [(0.03, 0), (0.05, 0.04), (0.035, 0.09), (0.09, 0.15), (0.13, 0.17), (0.11, 0.20), (0.04, 0.21), (0.001, 0.22)], BRASS, 0, 10)
                    bulb(m, tip + UP * 0.05, 0.17, (1.0, 0.62, 0.26) if (i + j) % 5 else (0.55, 0.80, 1.0))
        a = az(13)
        e = vec(np.cos(a), 0, np.sin(a))
        c = e * (R - 2.6)
        c[1] = g(c[0], c[2])
        m.box(c + UP * 0.08, (0.62, 0.20, 0.62), PALE, 0, x=e, wear=0.6)
        m.lathe(c + UP * 0.16, [(0.17, 0), (0.17, 0.05), (0.075, 0.08), (0.075, 0.62), (0.13, 0.65), (0.13, 0.74), (0.075, 0.77), (0.075, 0.98), (0.10, 1.0), (0.10, 1.10), (0.02, 1.14)], CAST, OCHRE, 14)
        m.rod([c + UP * 0.86, c + UP * 0.86 - e * 0.18], 0.03, BRASS, 0, 8)
        m.rod(bezier(c + UP * 0.6 + e * 0.06, c + UP * 0.62 + e * 0.9, c + e * 1.15 - UP * 0.1, 9), 0.05, CORRODED, 0, 8)
        d = np.cross(UP, e)
        m.lathe(c + UP * 1.30, [(0.001, -0.03), (0.10, -0.03), (0.115, 0.0), (0.10, 0.03), (0.09, 0.02), (0.001, 0.02)], BRASS, 0, 18, axis=-e)
        m.rod([c + UP * 1.12, c + UP * 1.24], 0.02, BRASS, 0, 6)
        m.bar(c + UP * 1.30 - e * 0.028, c + UP * 1.36 - e * 0.028 + d * 0.05, 0.010, 0.004, PAINT, BLACK)
        m.collide_box(c + UP * 0.7, e, UP, d, vec(0.16, 0.7, 0.16))
        m.spot("wheel", c + UP * 0.86 - e * 0.20)
        m.spot("wheel_n", -e)
    print("  becs :", len(m.meta["bulbs"]))
    m.finish(out, "gazo_becs", rays=6, ground=False, cell=0)


def valve_wheel(out):
    """Wheel of the stop valve, axis +z."""
    m = Works(462)
    with m.steel():
        q = np.linspace(0, TAU, 25)
        m.rod([vec(np.cos(t), np.sin(t), 0) * 0.23 for t in q], 0.018, BRASS, 0, 8)
        for k in range(5):
            t = TAU * k / 5
            m.rod(bezier(vec(0, 0, 0.02), vec(np.cos(t + 0.35), np.sin(t + 0.35), 0) * 0.13, vec(np.cos(t), np.sin(t), 0) * 0.225, 5), 0.011, BRASS, 0, 6)
        m.lathe(vec(0, 0, -0.03), [(0.001, 0), (0.045, 0), (0.05, 0.05), (0.02, 0.08), (0.001, 0.085)], BRASS, 0, 12, axis=Z)
    m.finish(out, "gazo_volant", rays=8, ground=False, cell=0)


def lanterns(out):
    """Strings of lamps over the track, along the flags, and on the edge of the awning: the evenings of the velodrome."""
    from works_track import FRONT, TIP, WX
    m = Works(452)
    tones = [HONEY, AMBER, HONEY, RUBY, HONEY, LEAF]
    with m.on("steel@260"):
        for s, sag in ((-1, 3.5), (1, 4.0)):
            festoon(m, vec(4.4 * s, 14.9, FRONT[1] + 0.4), vec(2.3 * s, 9.2, 25.6), sag, 1.15, tones, 20 + s)
        x = np.linspace(-WX, 9.0, 7)
        for k in range(6):
            festoon(m, vec(x[k], TIP[0] - 0.12, TIP[1] + 0.05), vec(x[k + 1], TIP[0] - 0.12, TIP[1] + 0.05), 0.42, 0.62, tones, 30 + k)
    print("  lampions :", len(m.meta["bulbs"]))
    m.finish(out, "velo_guirlande", rays=4, ground=False, cell=0)


# ================================================================ the marshalling yard, the sheepfold

LIME = (0.36, 1.0, 0.52)


def way_lamps(out):
    """Lamps of the three signals and low lanterns between the tracks, in the order the points are set: from the box to the sea."""
    from works_rail import TRACKS
    m = Works(471)
    land = Land("triage")
    g = lambda x, z: float(land(x, z)) - land.y
    list_ = []
    with m.steel(110):
        for z, drop, hh in ((-4.6, 0.0, 3.6), (-9.6, 0.75, 4.4), (-14.6, 0.0, 3.2)):
            a = vec(12.85, 6.1, z) + UP * (hh - 0.5) + X * 0.2
            c = a - (-Z * np.cos(drop) - UP * np.sin(drop)) * 0.42 + X * 0.07
            list_.append((c[0], c, 0.17))
        for j, z in enumerate((TRACKS[0] + 2.0, (TRACKS[0] + TRACKS[1]) / 2, (TRACKS[1] + TRACKS[2]) / 2, TRACKS[2] - 2.0)):
            for i in range(11):
                x = -33.0 + i * 6.6 + (j % 2) * 3.3
                if abs(x - 27.0) < 5.5 and -9.0 < z < -2.5 or x > 36 or abs(x - 28) < 5 and z < -14 or -14 < x < -2 and z < -14:
                    continue
                p = vec(x, g(x, z), z)
                m.box(p + UP * 0.05, (0.20, 0.14, 0.20), CAST, 0)
                m.rod([p + UP * 0.1, p + UP * 0.42], 0.022, CAST, 0, 6)
                m.lathe(p + UP * 0.40, [(0.001, 0), (0.075, 0.0), (0.075, 0.03), (0.06, 0.04)], CAST, NAVY, 8)
                m.lathe(p + UP * 0.60, [(0.085, 0.0), (0.095, 0.015), (0.03, 0.08), (0.03, 0.11), (0.001, 0.12)], CAST, NAVY, 8)
                for k in range(4):
                    a = TAU * (k + 0.5) / 4
                    e = vec(np.cos(a), 0, np.sin(a)) * 0.066
                    m.bar(p + UP * 0.42 + e, p + UP * 0.61 + e, 0.010, 0.010, CAST, NAVY, caps=False)
                list_.append((x, p + UP * 0.515, 0.074))
    for x, c, r in sorted(list_, key=lambda q: q[0]):
        bulb(m, c, r, LIME)
    print("  feux :", len(list_))
    m.finish(out, "triage_feux", rays=6, ground=True, cell=0)


def bracket(out):
    """Iron arm let into the gate stone of the pen, to hang the bell of the ewes. +x: over the path."""
    m = Works(472)
    with m.steel():
        m.box(vec(-0.02, -0.12, 0), (0.05, 0.42, 0.10), IRON, 0)
        m.rod(bezier(vec(0, 0.02, 0), vec(0.36, 0.10, 0), vec(0.60, 0.02, 0), 8), 0.020, IRON, 0, 6)
        m.rod(bezier(vec(0, -0.26, 0), vec(0.10, -0.02, 0), vec(0.40, 0.035, 0), 8), 0.014, IRON, 0, 6)
        q = np.linspace(0, TAU * 0.8, 9)
        m.rod([vec(0.60 + np.sin(t) * 0.05, -0.03 + np.cos(t) * 0.05, 0) for t in q], 0.012, IRON, 0, 5)
    m.spot("ring", vec(0.60, -0.08, 0))
    m.finish(out, "bergerie_potence", rays=10, ground=False, cell=0)


def ewe_bell(out):
    """The great bell of the flock on its leather collar, with a cord. Origin: where it hangs."""
    m = Works(473)
    with m.steel():
        m.lathe(vec(0, -0.44, 0), [(0.135, 0.0), (0.145, 0.012), (0.125, 0.05), (0.105, 0.16), (0.085, 0.24), (0.05, 0.285), (0.001, 0.295)], BRASS, 0, 22, squash=0.78)
        m.lathe(vec(0, -0.425, 0), [(0.125, 0.0), (0.095, 0.15), (0.07, 0.24), (0.001, 0.27)], CORRODED, BROWN, 18, squash=0.78)
        for y, r in ((-0.36, 0.122), (-0.24, 0.103)):
            m.lathe(vec(0, y, 0), [(r, -0.006), (r + 0.006, 0.0), (r, 0.006)], BRASS, 0, 22, squash=0.78)
        q = np.linspace(-np.pi * 0.5, np.pi * 1.5, 13)
        m.rod([vec(np.cos(t) * 0.045, -0.115 + np.sin(t) * 0.045, 0) for t in q], 0.010, IRON, 0, 6)
        m.lathe(vec(0, -0.50, 0), [(0.001, 0), (0.030, 0.02), (0.022, 0.06), (0.010, 0.12), (0.006, 0.20)], IRON, 0, 8)
    with m.on("cloth"):
        m.rod([vec(0, -0.49, 0), vec(0.02, -0.70, 0.01), vec(0.0, -0.92, 0)], 0.009, CANVAS, SAFFRON, 5)
        m.lathe(vec(0, -0.98, 0), [(0.001, 0), (0.022, 0.01), (0.022, 0.05), (0.008, 0.07)], CANVAS, MADDER, 7)
        m.rod([vec(0, 0.03, 0), vec(0.03, -0.03, 0), vec(0.0, -0.085, 0), vec(-0.03, -0.03, 0), vec(0, 0.03, 0)], 0.011, CANVAS, MADDER, 5)
    m.finish(out, "bergerie_clarine", rays=12, ground=False, cell=0, reach=0.8)


MODELS = {"triage_feux": way_lamps, "bergerie_potence": bracket, "bergerie_clarine": ewe_bell, "velo_guirlande": lanterns, "gazo_becs": burners, "gazo_volant": valve_wheel, "quai_lustre": lustre, "quai_treuil": winch, "quai_manivelle": crank, "carriere_portique": frame, **{f"carriere_pierre_{i}": stone(i) for i in range(5)},
          "barrage_bouche": gate(False), "barrage_jet": gate(True), "cargo_guirlande": dress, "cargo_guirlande_b": dress_bow, "velo_depart": start}

if __name__ == "__main__":
    run(MODELS)
