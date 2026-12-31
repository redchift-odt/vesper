"""BRIAR, « Thorn bow » : arc de bois vivant greffé sur des lames de ressort bleuies.

Le bois contourne la flèche par la droite, ses racines étreignent l'acier ; les branches finissent en serpettes de
bronze qui tiennent la corde. Carquois d'arc au flanc droit, anneau de visée en laiton. Repère : poing en (0, 0, 0),
flèche en y = 0.052, corde au repos en z = 0.078.
"""
import math

import numpy as np

from arms_kit import TAU, circle, ellipse, flat, lobes, rot, rounded, spline, unit

WHO = "briar"
ARROW = 0.0520
STRING = 0.0780
SIGHT = (-0.0140, 0.1200)
POSE = {"hip": [0.085, -0.120, -0.42], "turn": [0.03, 0.10, -0.55]}
HOLDS = {
    "fore": {"hand": "L", "part": "Body", "fingers": (0.42, -0.10, -0.90), "palm": (0.90, 0.02, 0.42), "at": (-0.0115, -0.0060, 0.0110), "thumb": (0.0090, 0.0240, 0.0060)},
    "nock": {"hand": "R", "part": "Nock", "fingers": (-0.30, 0.02, -0.95), "palm": (-0.94, 0.05, 0.32), "at": (0.0310, 0.0400, 0.1380), "thumb": (0.0080, 0.0600, 0.1100), "press": False,
             "free": {"index": (0.62, 1.10, 0.62, 0.03), "middle": (0.66, 1.18, 0.64, 0.0), "ring": (0.74, 1.18, 0.62, 0.0), "pinky": (1.05, 1.05, 0.50, 0.0)}},
    "mag": {"hand": "R", "part": "Mag", "fingers": (-0.42, 0.30, -0.86), "palm": (-0.88, -0.10, 0.44), "at": (0.0680, -0.1650, 0.0060), "thumb": (0.0500, -0.1500, 0.0100)},
}


def fletching(k, o, x, y, d, r, length, width, tier=None):
    """Trois plumes collées en triangle. d : vers la pointe."""
    for i in range(3):
        a = TAU * i / 3 + math.pi / 2
        n = x * math.cos(a) + y * math.sin(a)
        m = 10
        V, F, rib = [], [], []
        for j in range(m + 1):
            t = j / m
            h = width * min(1.0, (1 - t) * 3.2) ** 0.7 * (0.55 + 0.45 * min(1, t * 5))
            base = np.asarray(o) + d * length * t + n * r
            lean = np.cross(d, n) * 0.0010 * math.sin(t * 3)
            V += [base, base + n * h * 0.55 + lean * 0.6 - d * 0.0040 * (1 - t), base + n * h + lean - d * 0.0085 * (1 - t)]
            rib += [1.0, 0.35, 0.0]
        for j in range(m):
            for q in range(2):
                F.append((j * 3 + q, j * 3 + q + 1, j * 3 + q + 4, j * 3 + q + 3))
        ob = k.add("vane" if i else "vane_cock", V, F, 80, weld=False)
        at = ob.data.attributes.new("rib", "FLOAT", "POINT")
        at.data.foreach_set("value", rib)
        ob["kind"] = "leaf"


def arrow(k, o, d, length=0.52, full=True, feather=0.090):
    """Flèche : encoche en o, pointe vers d. Bout ferré en épine de ronce."""
    o, d = np.asarray(o, float), unit(d)
    x = unit(np.cross(d, (0.13, 0.2, 1.0) if abs(d[2]) < 0.9 else (0, 1, 0)))
    y = np.cross(d, x)
    side = 9 if full else 7
    k.lathe("shaft", [(0.004, 0.0031), (0.10, 0.0034), (length * 0.6, 0.0035), (length - 0.045, 0.0031)], o, d, side, caps=False)
    k.lathe("tusk", [(-0.0045, 0.0022), (-0.0040, 0.0034), (0.0040, 0.0037), (0.0085, 0.0037), (0.0095, 0.0031)], o, d, side)
    fletching(k, o + d * 0.016, x, y, d, 0.0030, feather, 0.0150)
    for s, n in ((0.0125, 3), (0.018 + feather, 3), (length - 0.056, 4)):
        for i in range(n):
            k.ring("cord_moss", 0.0037, 0.0007, o + d * (s + i * 0.0012), d, 9, 4)
    # Pointe : épine noire, deux barbelures.
    b = o + d * (length - 0.048)
    k.sweep("thorn", [b, b + d * 0.014, b + d * 0.034, b + d * 0.056], [0.75, 1.0, 0.62, 0.05], prof=ellipse(0.0092, 0.0070, 1.5, 8), up=x, smooth=30)
    if full:
        for s in (-1, 1):
            k.sweep("thorn", [b + d * 0.024 + x * s * 0.0030, b + d * 0.013 + x * s * 0.0070, b + d * 0.001 + x * s * 0.0115], [1, 0.75, 0.1], prof=ellipse(0.0052, 0.0034, 2, 6), up=y, smooth=40)


def riser_path(n=70):
    return spline([(0.0010, -0.1900, -0.0080), (0.0005, -0.1450, -0.0050), (0, -0.0700, 0.0000), (0, 0.0, 0.0010), (0.0010, 0.0220, 0.0005), (0.0140, 0.0480, -0.0020), (0.0205, 0.0900, -0.0060), (0.0190, 0.1350, -0.0090), (0.0060, 0.1750, -0.0100), (0.0005, 0.2050, -0.0120)], n)


def riser(k):
    P = riser_path()
    n = len(P)
    R = np.interp(np.linspace(0, 1, n), [0, 0.10, 0.24, 0.36, 0.52, 0.60, 0.70, 0.80, 0.90, 1.0], [0.0085, 0.0145, 0.0150, 0.0125, 0.0128, 0.0125, 0.0110, 0.0118, 0.0125, 0.0070])
    m = 20
    a = np.linspace(0, TAU, m, endpoint=False)
    prof = []
    for i in range(n):
        t = i / (n - 1)
        hand = max(0.0, 1.0 - abs(t - 0.46) / 0.16)                   # lisse là où l'on tient
        g = (1 - min(1, hand * 1.6)) * (0.16 * np.sin(a * 3 + t * 7) + 0.10 * np.sin(a * 5 - t * 13) + 0.08 * math.sin(t * 41))
        r = R[i] * (1 + g)
        prof.append(np.stack([r * np.cos(a) * 1.16, r * np.sin(a) * 0.92], 1))
    prof = np.stack(prof)
    # If pelé et poli au milieu ; l'écorce reste aux deux bouts, déchirée en languettes.
    for t, s in (("0", "yew_old"), ("12", "yew")):
        with k.tier(t):
            ob = k.sweep(s, P[10:64], 1.0, prof=prof[10:64] * 0.94, up=(1, 0, 0), smooth=60)
            k.engrave(ob, "rinceau", (0.0190, 0.1020, 0.0040), (0, 0, 1), (0, 1, 0), (0.0230, 0.0560), mode="carve" if t == "0" else "gold", depth=0.0006, reach=0.03)
            k.engrave(ob, "rinceau", (0.0002, -0.0980, 0.0080), (0, 0, 1), (0, -1, 0), (0.0260, 0.0560), mode="carve" if t == "0" else "gold", depth=0.0006, reach=0.03)
    for t, s in (("0", "bark_old"), ("12", "bark_live")):
        with k.tier(t):
            for i0, i1, d in ((0, 21, 1), (53, 70, -1)):
                Q = prof[i0:i1].copy()
                rows = i1 - i0
                for j in range(rows):
                    u = (j if d < 0 else rows - 1 - j) / (rows - 1)              # 0 au bord déchiré
                    edge = 0.34 + 0.16 * np.sin(a * 2 + 1.0) + 0.12 * np.sin(a * 5 + 2.0)
                    Q[j] *= np.where(u > edge, 1.10, np.where(u > edge - 0.10, 1.0, 0.80))[:, None]
                k.sweep(s, P[i0:i1], 1.0, prof=Q, up=(1, 0, 0), smooth=60)
    # Poignée : cuir lacé, deux bonnets turcs.
    ip = lambda y, j: float(np.interp(y, P[:, 1], P[:, j]))
    for t, s in (("0", "leather_dark"), ("1", "leather_moss"), ("2", "leather_moss")):
        with k.tier(t):
            Y = np.linspace(-0.0520, 0.0310, 26)
            Q = np.array([(ip(y, 0), y, ip(y, 2)) for y in Y])
            r = np.interp(np.linspace(0, 1, 26), [0, 0.04, 0.5, 0.96, 1], [0.0128, 0.0150, 0.0142, 0.0148, 0.0122])
            k.sweep(s, Q, r / 0.5, prof=flat(0.94, 1.14, 2.1, 24), up=(1, 0, 0), smooth=60)
    lace = []
    for i in range(11):
        y = -0.0470 + i * 0.0072
        lace += [(ip(y, 0) + 0.0134 * (1 if i % 2 else 0.84), y, ip(y, 2) - 0.0050 + (0.0032 if i % 2 else -0.0040))]
    k.sweep("cord", spline(lace, 90), 0.0010, 6)
    for y in (-0.0530, 0.0305):
        ob = k.turk("cord_moss", lambda z: ((0, 0), 0.0138, 0.0164), 0.0, 0.0105, 0.0017, bights=6, leads=3, n=150)
        k.move(ob, (ip(y, 0), y, ip(y, 2)), rot((1, 0, 0), math.pi / 2))
    # Repose-flèche : une épine de bronze et son cuir.
    k.sweep("bronze", spline([(0.0135, 0.0440, -0.0100), (0.0070, 0.0430, -0.0130), (0.0000, 0.0445, -0.0140), (-0.0075, 0.0490, -0.0145), (-0.0098, 0.0540, -0.0145)], 18), [1.4, 1.2, 1.0, 0.8, 0.3], prof=ellipse(0.0040, 0.0030, 2, 10), smooth=70)
    k.box("leather_dark", (0.0110, 0.0016, 0.0100), (0.0000, 0.0468, -0.0140), bevel=0.0006)
    # Ferrures de bronze aux deux bouts.
    for s, y in ((-1, -0.1620), (1, 0.1880)):
        ob = k.lathe("bronze", [(-0.0085, 0.0112), (-0.0085, 0.0136), (-0.0070, 0.0146), (-0.0045, 0.0136), (0.0045, 0.0136), (0.0070, 0.0146), (0.0085, 0.0136), (0.0085, 0.0112)], (0, 0, 0), (0, 0, -1), 34, caps=False, squash=(1.06, 0.92))
        k.move(ob, (ip(y, 0), y, ip(y, 2)), rot((1, 0, 0), math.pi / 2 * -1))
        for t in ("12",):
            with k.tier(t):
                k.engrave(ob, "frise_feuille", (0, y, 0.012), (0, 0, 1), (0, 1, 0), (0.060, 0.0090), mode="gold", reach=0.03)


def limb_path(s, n=60):
    return spline([(0, s * 0.1550, -0.0110), (0, s * 0.2050, -0.0165), (0, s * 0.2600, -0.0080), (0, s * 0.3100, 0.0180), (0, s * 0.3480, 0.0480), (0, s * 0.3800, 0.0730), (0, s * 0.4080, 0.0790)], n)


def limbs(k):
    for s in (-1, 1):
        P = limb_path(s)
        w = np.interp(np.linspace(0, 1, 60), [0, 0.12, 0.45, 0.8, 1], [0.0200, 0.0290, 0.0255, 0.0165, 0.0110])
        th = np.interp(np.linspace(0, 1, 60), [0, 0.5, 1], [0.0064, 0.0046, 0.0036])
        for t, sk in (("0", "steel_blue_old"), ("12", "steel_blue")):
            with k.tier(t):
                ob = k.sweep(sk, P, 1.0, prof=np.stack([flat(a, b, 3.6, 20) for a, b in zip(w, th)]), up=(1, 0, 0), smooth=50)
                if t != "0":
                    k.engrave(ob, "rinceau_long", (0, s * 0.2450, -0.006), (0, -s * 0.25, 1), (1, 0, 0), (0.120, 0.0190), mode="gold", reach=0.05)
        # Lame de bois collée sur le dos : if poli.
        for t, sk in (("0", "yew_old"), ("12", "yew")):
            with k.tier(t):
                Q = P[4:52]
                T = np.gradient(Q, axis=0)
                N = np.stack([0 * T[:, 0], T[:, 2], -T[:, 1]], 1) / np.linalg.norm(T, axis=1)[:, None]
                N *= -np.sign(N[:, 2:3])
                k.sweep(sk, Q + N * 0.0040, np.interp(np.linspace(0, 1, 48), [0, 0.1, 0.8, 1], [0.7, 1, 0.8, 0.25]), prof=flat(0.0220, 0.0062, 2.6, 16), up=(1, 0, 0), smooth=55)
        # Serpette de bronze : elle porte l'encoche de la corde.
        d = unit(P[-1] - P[-3])
        tip = spline([P[-5], P[-1], P[-1] + d * 0.016 + (0, 0, -0.002), (0, s * 0.4400, 0.0660), (0, s * 0.4520, 0.0400), (0, s * 0.4440, 0.0140), (0, s * 0.4300, 0.0000)], 40)
        k.sweep("bronze", tip, [1.0, 1.05, 1.1, 1.15, 1.0, 0.7, 0.06], prof=flat(0.0062, 0.0140, 1.7, 14), up=(1, 0, 0), smooth=40)
        k.lathe("bronze", [(-0.0075, 0.0030), (-0.0065, 0.0050), (-0.0050, 0.0036), (0.0050, 0.0036), (0.0065, 0.0050), (0.0075, 0.0030)], (0, s * 0.3850, 0.0800), (1, 0, 0), 14)
        for q in (0.60, 0.84):
            i = int(q * 59)
            T = unit(P[i + 1] - P[i - 1])
            v = np.cross((1, 0, 0), T)
            k.slab("bronze", [ellipse(w[i] + 0.0052, th[i] + 0.0100, 3, 26), ellipse(w[i] + 0.0006, th[i] + 0.0050, 3, 26)], 0.0060, P[i], (1, 0, 0), v, 0.0010)
        # Racines : elles étreignent l'acier.
        for j, (a0, turns, l, r) in enumerate(((0.2, 1.1, 0.52, 0.0052), (1.9, -0.8, 0.42, 0.0046), (3.4, 0.9, 0.60, 0.0044), (4.9, -1.0, 0.36, 0.0050))):
            m = 34
            t = np.linspace(0, 1, m)
            i = t * l * 59
            c = np.stack([np.interp(i, range(60), P[:, q]) for q in range(3)], 1)
            T = np.gradient(c, axis=0)
            T /= np.linalg.norm(T, axis=1)[:, None]
            v = np.cross((1, 0, 0), T)
            an = a0 + turns * TAU * t * 0.55 + 0.25 * np.sin(t * 9 + j)
            ww, hh = np.interp(i, range(60), w) / 2, np.interp(i, range(60), th) / 2 + 0.0045
            Q = c + (np.cos(an) * (ww + r * 0.35))[:, None] * np.array([1.0, 0, 0]) + (np.sin(an) * (hh + r * 0.4))[:, None] * v
            for tr, sk in (("0", "bark_old"), ("12", "bark_live")):
                with k.tier(tr):
                    k.sweep(sk, Q, r * (1 - t) ** 0.7 + 0.0006, prof=lobes(1.0, 3, 0.18, 9), twist=2.0, smooth=70)
    # Coin de cuivre d'une vieille fêlure, ligaturée (récup).
    with k.tier("0"):
        P = limb_path(1)
        ob = k.helix("cord_tar", lambda z: ((0, 0), 0.0140, 0.0074), -0.0090, 0.0090, 12, 0.0010, seg=26)
        i = 27
        T = unit(P[i + 1] - P[i - 1])
        k.move(ob, P[i] + (0, 0, -0.001), np.stack([(1, 0, 0), np.cross(T, (1, 0, 0)), T], 1))


def greens(k):
    """Bourgeons, feuilles, épines ; fleurs de Couronne-Ronce au dernier état."""
    q = np.random.default_rng(5)
    P = riser_path()
    spots = [(0.93, (-0.7, 0.55, 0.45)), (0.10, (-0.65, -0.5, 0.55)), (0.86, (0.8, 0.2, 0.5)), (0.17, (0.7, -0.55, 0.4)), (0.98, (0.45, 0.8, -0.2)), (0.04, (0.3, -0.8, 0.4)), (0.80, (0.9, 0.1, -0.3)), (0.95, (-0.2, 0.75, 0.6))]
    for i, (t, d) in enumerate(spots):
        with k.tier("012" if i < 3 else "12"):
            b = P[int(t * 69)]
            d = unit(d)
            e = b + d * 0.018
            k.sweep("bark_live", spline([b, b + d * 0.010, e + (0, 0.002, 0.002), e + d * 0.010], 8), [1.6, 1.2, 0.8, 0.5], prof=ellipse(0.0022, 0.0022, 2, 6))
            for j in range(3 if i < 3 else 2):
                g = unit(d + q.normal(0, 0.55, 3))
                k.leaf("leafy", e + d * 0.003 * j, g, unit((q.uniform(-0.4, 0.4), 0.3, 1.0)), 0.021 + 0.010 * q.random(), 0.0105 + 0.004 * q.random(), 0.30, 0.30, 6)
            k.lathe("bud", [(0, 0.0012), (0.002, 0.0026), (0.006, 0.0022), (0.0095, 0.0)], e + d * 0.008, d, 8)
    # Épines du bois.
    for t, a, l in ((0.15, 2.6, 0.013), (0.22, -0.9, 0.010), (0.74, 0.2, 0.012), (0.84, -1.2, 0.014), (0.90, 1.0, 0.012), (0.07, 0.4, 0.012)):
        b = P[int(t * 69)]
        n = unit((math.cos(a), 0.25, -abs(math.sin(a)) - 0.2))
        k.sweep("thorn", [b + n * 0.009, b + n * (0.012 + l * 0.4), b + n * (0.012 + l) + (0, 0.004 * (1 if t > 0.5 else -1), 0)], [1, 0.6, 0.04], prof=ellipse(0.0070, 0.0052, 2, 8), up=(0, 1, 0), smooth=60)
    with k.tier("2", 1.2):
        # Ronces de la Couronne : elles courent sur les branches, fleurissent, saignent une sève claire.
        for s in (-1, 1):
            L = limb_path(s)
            m = 60
            t = np.linspace(0, 1, m)
            i = 4 + t * 48
            c = np.stack([np.interp(i, range(60), L[:, j]) for j in range(3)], 1)
            T = np.gradient(c, axis=0)
            T /= np.linalg.norm(T, axis=1)[:, None]
            v = np.cross((1, 0, 0), T)
            an = 0.6 + s * TAU * 1.35 * t
            Q = c + (np.cos(an) * (0.0165 - 0.006 * t))[:, None] * np.array([1.0, 0, 0]) + (np.sin(an) * 0.0115)[:, None] * v
            k.sweep("bramble", Q, 0.0036 * (1 - t) ** 0.5 + 0.0009, prof=lobes(1.0, 4, 0.16, 12), twist=5.0, smooth=70)
            for j in range(3, m - 6, 5):
                n = unit(Q[j] - c[j])
                k.sweep("thorn_red", [Q[j], Q[j] + n * 0.0055, Q[j] + n * 0.0110 + T[j] * 0.004], [1, 0.55, 0.05], prof=flat(0.0044, 0.0030, 2, 6), up=(1, 0, 0), smooth=60)
            for j in (9, 24, 40):
                flower(k, Q[j] + unit(Q[j] - c[j]) * 0.003, unit(unit(Q[j] - c[j]) + np.array([0, 0, 0.9])), 0.0135 - 0.0022 * (j // 16), q)
                k.leaf("leafy", Q[j], unit(-T[j] + np.array([0.4, 0, 0.6])), (0, 0, 1), 0.024, 0.012, 0.3, 0.3, 6)
        for t in (0.13, 0.185, 0.83, 0.89):
            b = P[int(t * 69)]
            k.ball("seve", 0.0046, b + (-0.0095, 0, 0.0070), (0.8, 1.35, 0.8), 14)
            k.ring("bramble", 0.0050, 0.0013, b + (-0.0092, 0, 0.0064), unit((-0.8, 0, 0.6)), 16, 6)


def flower(k, o, n, r, q):
    x = unit(np.cross(n, (0.3, 1, 0.1)))
    y = np.cross(n, x)
    for ring, (c, l, lift) in enumerate(((5, 1.0, 0.25), (5, 0.72, 0.65))):
        for i in range(c):
            a = TAU * (i + 0.5 * ring) / c + q.uniform(-0.1, 0.1)
            d = unit(x * math.cos(a) + y * math.sin(a) + n * lift)
            k.leaf("petal", o + n * 0.0010 * ring, d, n, r * l, r * 0.86 * l, 0.22, 0.10, 5)
    for i in range(9):
        a = i * 2.4
        d = unit(n + (x * math.cos(a) + y * math.sin(a)) * 0.35 * math.sqrt(i / 9))
        k.sweep("brass_bright", [o, o + d * r * 0.42, o + d * r * 0.50], [0.35, 0.35, 1.0], prof=ellipse(0.0016, 0.0016, 2, 4))


def sight(k):
    x, y = SIGHT
    z = -0.0200
    k.lathe("brass", [(-0.0022, 0.0098), (-0.0022, 0.0114), (-0.0012, 0.0122), (0.0012, 0.0122), (0.0022, 0.0114), (0.0022, 0.0098)], (x, y, z), caps=False, sides=40)
    k.lathe("brass_bright", [(-0.0008, 0.0098), (0.0008, 0.0098), (0.0008, 0.0092), (-0.0008, 0.0092), (-0.0008, 0.0098)], (x, y, z), caps=False, sides=40)
    for a in (-math.pi / 2, math.pi / 6, math.pi * 5 / 6):
        q = np.array([math.cos(a), math.sin(a), 0])
        k.sweep("steel_new", [np.array((x, y, z)) + q * 0.0095, np.array((x, y, z)) + q * 0.0026], [1.0, 0.25], prof=ellipse(0.0016, 0.0016, 2, 6))
    arm = spline([(0.0195, 0.1040, -0.0100), (0.0130, 0.1000, -0.0190), (0.0040, 0.1020, z), (x + 0.0040, y - 0.0125, z)], 20)
    k.sweep("brass", arm, [1.5, 1.2, 1.0, 1.0], prof=ellipse(0.0034, 0.0034, 2, 10), smooth=70)
    k.volute("brass", (0.0010, 0.1105, z), (1, 0, 0), (0, 1, 0), 0.0050, 1.4, 0.0012)
    k.screw("steel_blue", (0.0160, 0.1040, -0.0010), (0, 0, 1), 0.0030)
    k.mark("rear", (x, y, STRING))
    k.mark("front", (x, y, z))


def quiver(k):
    x = 0.0560
    for y, z in ((0.0980, -0.0060), (-0.1050, -0.0030)):
        k.sweep("bronze", spline([(0.0120 if y > 0 else 0.0060, y, z), (0.0300, y + 0.002, z - 0.004), (x - 0.0100, y, z - 0.001)], 12), [1.2, 1.0, 1.2], prof=ellipse(0.0080, 0.0040, 3, 12), up=(0, 1, 0), smooth=60)
    # Coiffe de cuir et de bronze : elle garde les pointes.
    for t, s in (("0", "leather_dark"), ("12", "leather_moss")):
        with k.tier(t):
            ob = k.lathe(s, [(-0.0220, 0.0150), (-0.0215, 0.0172), (0.0, 0.0180), (0.0200, 0.0168), (0.0330, 0.0120), (0.0400, 0.0050), (0.0410, 0.0)], (x, 0.1000, -0.0050), (0, 1, 0), 32, squash=(1.15, 0.86))
    k.lathe("bronze", [(-0.0250, 0.0150), (-0.0250, 0.0182), (-0.0236, 0.0190), (-0.0205, 0.0190), (-0.0190, 0.0180)], (x, 0.1000, -0.0050), (0, 1, 0), 34, caps=False, squash=(1.15, 0.86))
    k.lathe("bronze", [(0.0360, 0.0100), (0.0400, 0.0072), (0.0430, 0.0040), (0.0470, 0.0046), (0.0500, 0.0030), (0.0540, 0.0)], (x, 0.1000, -0.0050), (0, 1, 0), 18)
    k.stitches("cord", [(x + 0.0212 * math.cos(a), 0.0830, -0.0050 + 0.0158 * math.sin(a)) for a in np.linspace(0, TAU, 40)], 0.0042, 0.0006, normal=lambda p: p - np.array((x, 0.083, -0.005)))
    # Peigne : une corne fendue où les fûts se clipsent.
    k.slab("bronze", [rounded([(-0.0180, -0.0060, 0.004), (0.0180, -0.0060, 0.004), (0.0205, 0.0060, 0.004), (-0.0205, 0.0060, 0.004)], n=5)], 0.0110, (x, -0.1050, -0.0030), (1, 0, 0), (0, 0, 1), 0.0016, 3)
    with k.part("Mag", (x, -0.0100, -0.0040)):
        for i, (dx, dz) in enumerate(((-0.0120, 0.0040), (-0.0040, 0.0052), (0.0040, 0.0052), (0.0120, 0.0040), (0.0, -0.0045))):
            arrow(k, (x + dx, -0.2550 - 0.004 * (i % 2), -0.0040 + dz), (0, 1, 0), 0.372, False, 0.075)


def string(k):
    with k.part("Nock", (0, ARROW, STRING)):
        k.helix("cord_moss", lambda z: ((0, 0), 0.0013, 0.0013), -0.0110, 0.0110, 13, 0.0009, seg=8)
        ob = k.items[-1]
        k.move(ob, (0, ARROW, STRING), rot((1, 0, 0), math.pi / 2))
        for dy in (0.0060, -0.0060):
            k.lathe("brass_bright", [(-0.0016, 0.0022), (-0.0010, 0.0030), (0.0010, 0.0030), (0.0016, 0.0022)], (0, ARROW + dy, STRING), (0, 1, 0), 12)


def charm(k):
    """Une graine ailée dans sa cage de laiton, et deux plumes."""
    a = np.array([-0.0120, -0.1660, 0.0050])
    k.ring("bronze", 0.0034, 0.0009, a + (0.0012, 0.0010, 0), (0, 0, 1), 16, 6)
    with k.part("Charm", a, texel=1.3):
        k.rope("cord_moss", [a, a + (0.0004, -0.010, 0.0002), a + (0, -0.019, 0)], 0.0011, 16, 0.006)
        b = a + (0, -0.0190, 0)
        k.lathe("brass", [(0, 0.0020), (0.0010, 0.0036), (0.0030, 0.0040), (0.0040, 0.0030)], b, (0, -1, 0), 14)
        k.lathe("yew", [(0.0030, 0.0), (0.0050, 0.0040), (0.0100, 0.0064), (0.0160, 0.0058), (0.0210, 0.0024), (0.0225, 0.0)], b, (0, -1, 0), 18)
        for i in range(4):
            q = TAU * i / 4
            n = np.array([math.cos(q), 0, math.sin(q)])
            k.sweep("brass", spline([b + n * 0.0036 + (0, -0.0030, 0), b + n * 0.0078 + (0, -0.0110, 0), b + n * 0.0060 + (0, -0.0190, 0), b + (0, -0.0250, 0)], 14), 0.0007, 5)
        for s in (-1, 1):
            k.leaf("vane", b + (0, -0.0240, 0), unit((0.18 * s, -1, 0.10 * s)), (0.2, 0, 1), 0.030, 0.0095, 0.12, 0.15 * s, 7)


def build(k):
    k.touch = [((0, -0.01, 0.0), 0.045)]
    riser(k)
    limbs(k)
    greens(k)
    sight(k)
    quiver(k)
    string(k)
    charm(k)
    k.mark("muzzle", (0, ARROW, -0.3000))
    k.mark("port", (0.0200, ARROW, 0.0), look=(1, 0.4, 0))
