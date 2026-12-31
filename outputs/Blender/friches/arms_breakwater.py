"""ROOK, « Breakwater » : fusil à pompe d'un fondeur de cloches et d'un charpentier de marine.

Canon de bronze tourné posé dans une petite étrave sculptée, platine émaillée de vagues, pompe de chêne
cerclée de bronze, hublot de visée, bonnets turcs, crosse bordée comme une coque. Repère : âme du canon en y = 0.
"""
import math

import numpy as np

from arms_kit import TAU, circle, ellipse, flat, rot, round_support, rounded, spline, unit

TUBE_Y = -0.037
TEAL = "2f9c92"
WHO = "rook"
HOLDS = {
    # Main gauche sous la pompe, pouce le long du bois ; main droite au col de la crosse, index sur la détente.
    "fore": {"hand": "L", "part": "Pump", "fingers": (0.80, 0.10, -0.60), "palm": (0.42, 0.90, 0.10), "at": (-0.004, TUBE_Y - 0.022, -0.268), "thumb": (-0.026, TUBE_Y + 0.010, -0.312)},
    "grip": {"hand": "R", "part": "Body", "fingers": (-0.14, -0.36, -0.92), "palm": (-0.90, 0.30, 0.10), "at": (0.017, -0.0440, 0.099), "thumb": (-0.0170, -0.0040, 0.040), "nail": (-0.40, 0.75, 0.52), "wrap": ("middle",),
             "tips": {"index": (0.0, -0.0600, -0.0215)}, "solid": ["Body", "Trigger"]},
    "aim": {"hand": "R", "part": "Body", "fingers": (-0.14, -0.30, -0.94), "palm": (-0.90, 0.30, 0.10), "at": (0.017, -0.0440, 0.099), "thumb": (0.0220, -0.0060, 0.045),
            "tips": {"index": (0.0, -0.0600, -0.0215)}, "solid": ["Body", "Trigger"]},
    "shell": {"hand": "L", "part": "Shell", "fingers": (0.10, 0.10, -1.0), "palm": (0.10, 1.0, 0.05), "at": (0.013, -0.0075, 0.060), "thumb": (-0.003, 0.0105, 0.004), "press": False,
              "free": {"index": (0.10, 0.10, 0.10, 0.0), "middle": (0.18, 0.20, 0.12, 0.0), "ring": (0.75, 0.75, 0.4, 0.0), "pinky": (0.85, 0.80, 0.4, 0.0)}},
}
POSE = {"hip": [0.118, -0.150, -0.30], "turn": [0.015, 0.075, 0.0]}


def barrel(k):
    # Canon d'acier bleui, frettes de bronze, bouche évasée comme une cloche.
    o = (0, 0, -0.150)
    tube = [(0.0, 0.0180), (0.10, 0.0168), (0.150, 0.0162), (0.262, 0.0158), (0.330, 0.0150), (0.386, 0.0150)]
    for t, s in (("0", "steel_worn"), ("1", "steel_dark"), ("2", "bronze_deep")):
        with k.tier(t):
            ob = k.lathe(s, tube, o, caps=False, sides=48)
            if t != "0":
                k.engrave(ob, "rinceau_long", (0, 0.02, -0.232), (0, 1, 0), (1, 0, 0), (0.104, 0.024), mode="gold", reach=0.03)
    # Culasse du canon et frettes.
    k.lathe("bronze", [(0.0, 0.0205), (0.010, 0.0205), (0.012, 0.0188), (0.016, 0.0184), (0.018, 0.0198), (0.022, 0.0198), (0.024, 0.0174)], o, sides=48)
    for z in (0.152, 0.262):
        with k.tier("012" if z < 0.2 else "12"):
            k.lathe("bronze", [(z, 0.0150), (z, 0.0176), (z + 0.001, 0.0184), (z + 0.004, 0.0192), (z + 0.007, 0.0184), (z + 0.008, 0.0174), (z + 0.010, 0.0168), (z + 0.0106, 0.0176), (z + 0.0124, 0.0176), (z + 0.013, 0.0150)], o, caps=False, sides=48)
    bell = [(0.346, 0.0146), (0.3465, 0.0166), (0.348, 0.0174), (0.352, 0.0178), (0.356, 0.0174), (0.3575, 0.0164), (0.375, 0.0160), (0.390, 0.0168), (0.404, 0.0188), (0.4135, 0.0212), (0.4165, 0.0216), (0.4175, 0.0224), (0.4200, 0.0232), (0.4260, 0.0234), (0.4290, 0.0222), (0.4296, 0.0196), (0.4275, 0.0155), (0.4215, 0.0114), (0.405, 0.0096), (0.33, 0.0094)]
    mouth = k.lathe("bronze", bell, o, caps=False, sides=52)
    k.engrave(mouth, "frise_vague", (0, 0.02, -0.5335), (0, 1, 0), (0, 0, -1), (0.115, 0.0125), reach=0.03)
    with k.tier("0"):
        # La seconde frette est perdue : un tour de corde goudronnée la remplace.
        k.helix("cord_tar", lambda z: ((0, 0), 0.0158, 0.0158), -0.4030, -0.4230, 9, 0.0013, seg=30)
    with k.tier("12"):
        k.pearls("brass_bright", 0.0190, 0.0011, (0, 0, -0.3165), count=34)
        k.pearls("brass_bright", 0.0222, 0.0011, (0, 0, -0.5655), count=38)
    # Rustine rivetée et ligature de cuir : l'arme a déjà servi.
    with k.tier("0"):
        a = np.linspace(0.35, 1.95, 14)
        V, F = [], []
        zs = (-0.342, -0.3435, -0.3815, -0.383)
        for i, q in enumerate(a):
            for j, z in enumerate(zs):
                r = 0.0158 + (0.0011 if 0 < i < 13 and 0 < j < 3 else -0.0004) + 0.0002 * math.sin(i * 1.7 + j)
                V.append((r * math.cos(q), r * math.sin(q), z))
        for i in range(13):
            for j in range(3):
                F.append((i * 4 + j, i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4))
        k.add("copper", V, F, 30)
        for q in (0.50, 1.80):
            for z in (-0.3475, -0.3625, -0.3775):
                n = (math.cos(q), math.sin(q), 0)
                k.screw("copper", np.array(n) * 0.0168 + (0, 0, z), n, 0.0019, "rivet")
    # Lunette de fixation entre canon et magasin.
    for z in (-0.3905,):
        out = rounded([(-0.0205, 0.004, 0.010), (-0.0165, 0.0175, 0.010), (0.0165, 0.0175, 0.010), (0.0205, 0.004, 0.010), (0.0165, TUBE_Y - 0.004, 0.012), (0, TUBE_Y - 0.0175, 0.010), (-0.0165, TUBE_Y - 0.004, 0.012)], n=6)
        k.slab("bronze", [out, circle(0.0153, 28), circle(0.0125, 24, (0, TUBE_Y))], 0.010, (0, 0, z), (1, 0, 0), (0, 1, 0), 0.0014, 3)
        k.screw("steel_dark", (-0.0190, -0.012, z), (-1, 0, 0), 0.0030)
        k.screw("steel_dark", (0.0190, -0.012, z), (1, 0, 0), 0.0030)


def sights(k):
    # Mire : aileron de bronze, perle claire au sommet.
    o = rounded([(0.0, 0.0145, 0), (0.030, 0.0145, 0), (0.0285, 0.0165, 0.001), (0.017, 0.0195, 0.006), (0.0105, 0.0300, 0.003), (0.0050, 0.0318, 0.0015), (0.0065, 0.0230, 0.006)], n=5)
    k.slab("bronze", o, 0.0036, (0, 0, -0.505), (0, 0, -1), (0, 1, 0), 0.0009)
    k.ball("ivory", 0.0021, (0, 0.0335, -0.5125), n=14)
    k.mark("front", (0, 0.0335, -0.5125))
    # Hublot : quatre écrous minuscules, le verre a disparu.
    k.lathe("brass", [(0, 0.0086), (0, 0.0113), (0.0008, 0.0121), (0.0030, 0.0121), (0.0036, 0.0114), (0.0046, 0.0109), (0.0052, 0.0102), (0.0052, 0.0091), (0.0040, 0.0086)], (0, 0.0335, 0.020), caps=False, sides=36)
    for i in range(6):
        a = TAU * i / 6 + 0.52
        with k.tier("012" if i in (1, 4) else "12"):
            k.screw("steel_dark", (0.0116 * math.cos(a), 0.0335 + 0.0116 * math.sin(a), 0.0205), (0, 0, 1), 0.0010, "rivet", 0.0009)
    k.box("brass", (0.0110, 0.0060, 0.0050), (0, 0.0205, 0.0175), bevel=0.0012)
    k.mark("rear", (0, 0.0335, 0.0175))


def receiver(k):
    B = "bronze"
    # Corps : bronze coulé, ventre plein, dos étroit.
    st = [((0, -0.008, 0.052), 0.030, 0.040, 4.5), ((0, -0.0105, 0.036), 0.033, 0.052, 5), ((0, -0.0135, 0.0), 0.035, 0.066, 5), ((0, -0.0140, -0.060), 0.0370, 0.069, 5),
          ((0, -0.0140, -0.120), 0.0385, 0.069, 4.6), ((0, -0.0150, -0.1385), 0.0400, 0.071, 4.2), ((0, -0.0155, -0.1470), 0.0400, 0.072, 4.0)]
    body = k.loft(B, st, 34, 44, smooth=40)
    # Fenêtre d'éjection, ouverte vers le haut et la droite : la culasse se voit battre.
    R = rot((0, 0, 1), -0.62)
    k.cut(body, k.box(B, (0.030, 0.0200, 0.062), R @ np.array([0.0, 0.0265, 0.0]) + (0.0, 0.0, -0.066), R, 0.003))
    # Trappe d'alimentation.
    k.cut(body, k.box(B, (0.0215, 0.020, 0.070), (0, -0.0485, -0.080), None, 0.004))
    k.box("steel_dark", (0.019, 0.0020, 0.066), (0, -0.0445, -0.080), rot((1, 0, 0), 0.05), 0.0008)
    k.engrave(body, "frise_vague", (0, 0.02, 0.004), (0, 1, 0), (1, 0, 0), (0.115, 0.0115), reach=0.012)
    # Platines : acier bleui bordé de bronze, cartouche d'émail aux vagues.
    out = rounded([(-0.040, -0.0100, 0.006), (-0.020, -0.034, 0.012), (0.060, -0.0385, 0.012), (0.120, -0.0360, 0.010), (0.1335, -0.0150, 0.010), (0.1240, 0.0060, 0.010), (0.045, 0.0105, 0.014), (-0.028, 0.0070, 0.010)], n=6)
    for s in (-1, 1):
        x = s * 0.0188
        plate = k.slab("steel_dark", out, 0.0030, (x, 0, 0), (0, 0, -1), (0, 1, 0), 0.0009)
        rim = k.sweep("brass", [(x + s * 0.0014, p[1], -p[0]) for p in out], 0.0011, 7, closed=True, up=(1, 0, 0))
        if s < 0:
            cart = rounded([(0.012, -0.0300, 0.006), (0.108, -0.0300, 0.006), (0.116, -0.0140, 0.007), (0.106, 0.0010, 0.006), (0.014, 0.0010, 0.006), (0.004, -0.0140, 0.007)], n=6)
            with k.tier("0", 1.25):
                # L'émail a éclaté : la tôle rouille, deux tessons tiennent encore.
                k.slab("steel_rust", cart, 0.0012, (x + s * 0.0020, 0, 0), (0, 0, -1), (0, 1, 0), 0.0004)
                for shard in ([(0.0060, -0.0140), (0.0145, 0.0002), (0.0430, 0.0004), (0.0350, -0.0062), (0.0425, -0.0122), (0.0290, -0.0186), (0.0345, -0.0292), (0.0132, -0.0292)],
                              [(0.0790, -0.0292), (0.1070, -0.0292), (0.1142, -0.0140), (0.1088, -0.0042), (0.0955, -0.0088), (0.0905, -0.0178), (0.0745, -0.0212)]):
                    e = k.slab("enamel_old", shard, 0.0022, (x + s * 0.0021, 0, 0), (0, 0, -1), (0, 1, 0), 0.0003, 1)
                    k.engrave(e, "vagues", (x + s * 0.003, -0.0145, -0.060), (s, 0, 0), (0, 1, 0), (0.112, 0.0360), mode="enamel", tint="1f746d", depth=0.0003)
            for t, wear, tint in (("1", "enamel_new", "177f77"), ("2", "enamel_new", "177f77")):
                with k.tier(t, 1.25):
                    e = k.slab(wear, cart, 0.0024, (x + s * 0.0020, 0, 0), (0, 0, -1), (0, 1, 0), 0.0009, 3)
                    k.engrave(e, "vagues", (x + s * 0.003, -0.0145, -0.060), (s, 0, 0), (0, 1, 0), (0.112, 0.0360), mode="enamel", tint=tint, depth=0.0003)
            k.sweep("brass", [(x + s * 0.0030, p[1], -p[0]) for p in cart], 0.00085, 6, closed=True, up=(1, 0, 0))
        else:
            k.engrave(plate, "rinceau_long", (x + s * 0.0015, -0.0140, -0.050), (s, 0, 0), (0, 1, 0), (0.140, 0.034), mode="gold")
        for z, y in ((0.0265, -0.0050), (-0.1255, -0.0145), (0.0030, -0.0290)):
            k.screw("brass", (x + s * 0.0014, y, z), (s, 0, 0), 0.0032)
    # Culasse mobile.
    with k.part("Bolt", (0, 0, -0.066)):
        k.lathe("steel_new", [(0, 0.0118), (0.002, 0.0124), (0.040, 0.0124), (0.0405, 0.0114), (0.046, 0.0114), (0.047, 0.0124), (0.058, 0.0124), (0.060, 0.0112)], (0, 0, -0.036), sides=30)
        for z in (-0.047, -0.052, -0.057):
            k.lathe("steel_dark", [(0, 0.0126), (0.0014, 0.0126)], (0, 0, z), sides=30)
        k.box("steel_dark", (0.0050, 0.0040, 0.030), (0.0072, 0.0098, -0.074), rot((0, 0, 1), -0.62), 0.0008)
    # Pontet et détente.
    guard = spline([(0, -0.0480, -0.034), (0, -0.0560, -0.030), (0, -0.0730, -0.020), (0, -0.0775, 0.002), (0, -0.0735, 0.018), (0, -0.0620, 0.0295), (0, -0.0480, 0.0370), (0, -0.0330, 0.0420)], 40)
    k.sweep("brass", guard, 1.0, prof=flat(0.0100, 0.0030, 3, 12), up=(1, 0, 0), fixed=True)
    k.volute("brass", (0, -0.0560, -0.0435), (0, 0.6, 1), (0, 1, -0.6), 0.0058, 1.25, 0.0021, n=36)
    with k.part("Trigger", (0, -0.0400, -0.002)):
        k.sweep("steel_new", spline([(0, -0.0390, -0.004), (0, -0.0480, -0.0035), (0, -0.0560, -0.0070), (0, -0.0625, -0.0130)], 14), [1.0, 1.0, 0.9, 0.6], prof=flat(0.0058, 0.0040, 2.4, 12), up=(1, 0, 0))


def magazine(k):
    k.lathe("steel_dark", [(0, 0.0122), (0.268, 0.0122)], (0, TUBE_Y, -0.140), sides=30)
    k.lathe("bronze", [(0, 0.0150), (0.004, 0.0162), (0.010, 0.0162), (0.012, 0.0148), (0.014, 0.0128)], (0, TUBE_Y, -0.146), sides=30)
    # Barres d'action, de part et d'autre.
    with k.part("Pump", (0, TUBE_Y, -0.275)):
        for s in (-1, 1):
            k.box("steel_new", (0.0026, 0.0085, 0.110), (s * 0.0150, TUBE_Y + 0.004, -0.182), bevel=0.0006)
        sup = lambda z: ((0, TUBE_Y - 0.001), 0.0250 + 0.0015 * math.cos((z + 0.275) * 40), 0.0230 + 0.0015 * math.cos((z + 0.275) * 40))
        st = [((0, TUBE_Y - 0.001, z), 2 * sup(z)[1], 2 * sup(z)[2], 2.5) for z in np.linspace(-0.217, -0.333, 9)]
        for t, s in (("0", "oak_old"), ("1", "oak"), ("2", "oak_dark")):
            with k.tier(t):
                g = k.loft(s, st, 90, 40, bump=lambda t_, a: 0.0)
                k.warp(g, lambda P: _flute(P, t))
        for z, e in ((-0.217, 1), (-0.333, -1)):
            r = [(0, 0.0128), (0, 0.0226), (0.0010, 0.0250), (0.0050, 0.0262), (0.0088, 0.0256), (0.0100, 0.0238), (0.0100, 0.0128)]
            for t, s in (("0", "steel_rust"), ("12", "brass")):
                with k.tier(t):
                    k.lathe(s, r, (0, TUBE_Y - 0.001, z + 0.005), squash=(1.03, 0.96), sides=40, caps=False)
            with k.tier("12"):
                k.pearls("brass_bright", 0.0262, 0.0010, (0, TUBE_Y - 0.001, z), count=44, squash=1)
        with k.tier("0"):
            # Ligature : le bois a fendu un jour.
            k.helix("cord_tar", lambda z: (sup(z)[0], sup(z)[1] + 0.0002, sup(z)[2] + 0.0002), -0.302, -0.326, 11, 0.0011, seg=30)
        with k.tier("1"):
            k.turk("cord", sup, -0.3225, 0.0090, 0.0019, 7, 3, 190)
        with k.tier("2"):
            for a in np.linspace(0, TAU, 5, endpoint=False) + 1.2:
                P = [((sup(z)[1] + 0.0006) * math.cos(a + w), TUBE_Y - 0.001 + (sup(z)[2] + 0.0006) * math.sin(a + w), z) for z, w in zip(np.linspace(-0.233, -0.318, 24), np.linspace(0, 0.7, 24))]
                k.sweep("ivory", P, [0.3, 1, 1.15, 1, 0.3], prof=ellipse(0.0050, 0.0022, 2, 9))


def _flute(P, tier):
    """Cannelures de prise, comme une gorge de cordage."""
    z = P[:, 2]
    on = np.clip(np.minimum(z + 0.330, -0.220 - z) / 0.012, 0, 1)
    k = 1 - 0.050 * on * (0.5 - 0.5 * np.cos((z + 0.275) * TAU / 0.0125)) ** 0.7
    c = np.array([0, TUBE_Y - 0.001])
    Q = P.copy()
    Q[:, :2] = c + (P[:, :2] - c) * k[:, None]
    return Q


def prow(k):
    """L'étrave : petite coque de bois sous la bouche, brion et liston de bronze."""
    n, m = 40, 26
    t = np.linspace(0, 1, n)
    z = -0.398 - 0.196 * t
    half = 0.0315 * (1 - np.clip((t - 0.10) / 0.90, 0, 1) ** 2.4) ** 0.85 + 0.0016
    half *= 1 - 0.25 * np.clip((0.12 - t) / 0.12, 0, 1) ** 2
    deck = -0.0010 - 0.006 * np.sin(np.pi * np.clip(t * 1.15, 0, 1)) - 0.010 * np.clip((t - 0.70) / 0.30, 0, 1) ** 2
    keel = -0.0600 + 0.0040 * np.sin(np.pi * t) + 0.047 * np.clip((t - 0.60) / 0.40, 0, 1) ** 2.4
    skins = (("0", "oak_old"), ("1", "oak"), ("2", "oak_dark"))
    V = []
    for i in range(n):
        for a in np.linspace(0, math.pi, m):
            q = abs(math.sin(a)) ** 0.62
            V.append((half[i] * math.cos(a) ** 1.0 if abs(math.cos(a)) > 1e-9 else 0.0, deck[i] + (keel[i] - deck[i]) * q, z[i]))
    F = [(i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j) for i in range(n - 1) for j in range(m - 1)]
    F += [(i * m, (i + 1) * m, (i + 1) * m + m - 1, i * m + m - 1) for i in range(n - 1)]
    F += [tuple(range(m)), tuple((n - 1) * m + j for j in range(m))[::-1]]
    for tr, s in skins:
        with k.tier(tr):
            hull = k.add(s, V, F, 50)
            for sg in (-1, 1):
                k.engrave(hull, "bordes", (sg * 0.02, -0.036, -0.485), (sg, 0, 0), (0, 1, 0), (0.200, 0.058), mode="carve", depth=0.0009, reach=0.03)
            if tr != "0":
                for sg in (-1, 1):
                    k.engrave(hull, "rinceau_nu", (sg * 0.02, -0.0235, -0.468), (sg, 0, 0), (0, 1, 0), (0.115, 0.024), mode="gold", reach=0.03)
    # Liston : jonc de laiton le long du bord ; brion : lame de bronze qui se relève en volute.
    for sg in (-1, 1):
        with k.tier("12"):
            k.sweep("brass", np.stack([sg * (half + 0.0004), deck - 0.0008, z], 1)[1:], [1, 1, 1, 0.8], prof=ellipse(0.0032, 0.0040, 2.4, 10), up=(0, 1, 0))
    stem = np.stack([0 * t, keel - 0.0008, z], 1)[8:]
    top = np.array([[0, deck[-1] + 0.002, z[-1] - 0.0015], [0, deck[-1] + 0.0085, z[-1] - 0.0050]])
    P = spline(np.vstack([stem[::4], stem[-1:], top[:1]]), 60)
    k.sweep("bronze", P, [0.6, 1, 1, 1.1, 1.2], prof=ellipse(0.0070, 0.0046, 3, 12), up=(1, 0, 0), fixed=True)
    with k.tier("0"):
        # Brion cassé net, l'étrave tient par une ligature.
        k.box("bronze", (0.0070, 0.0085, 0.0060), (0, deck[-1] + 0.0010, z[-1] - 0.0030), bevel=0.0014)
        for q in (0.46, 0.70):
            i = int(q * (n - 1))
            t2 = np.linspace(-0.25, math.pi + 0.25, 30)
            for w in range(4):
                ring = np.stack([(half[i] + 0.0012) * np.cos(t2), deck[i] + (keel[i] - deck[i] - 0.0016) * np.abs(np.sin(np.clip(t2, 0, math.pi))) ** 0.62, 0 * t2 + z[i] - 0.0030 * w + 0.0006 * np.sin(t2 * 3 + w)], 1)
                k.sweep("cord_tar", ring, 0.0014, 7)
    with k.tier("12"):
        k.volute("bronze", (0, -0.0165, -0.6025), (0, 1, 0.25), (0, -0.25, 1), 0.0098, 1.5, 0.0033, n=60, sides=12)
        k.lathe("brass_bright", [(-0.0052, 0.0022), (-0.0046, 0.0030), (0.0046, 0.0030), (0.0052, 0.0022)], (0, -0.0165, -0.6025), (1, 0, 0), 16)
    # Couples : le canon est assis sur un berceau.
    k.box("bronze", (0.046, 0.0085, 0.0075), (0, -0.0135, -0.500), bevel=0.0018)
    with k.tier("2", 1.2):
        # Défenses de Broussard : elles prolongent les joues de l'étrave.
        for sg in (-1, 1):
            P = spline([(sg * 0.0260, -0.024, -0.400), (sg * 0.0375, -0.0260, -0.450), (sg * 0.0420, -0.0220, -0.515), (sg * 0.0370, -0.0110, -0.575), (sg * 0.0255, 0.0010, -0.622), (sg * 0.0160, 0.0070, -0.645)], 46)
            k.sweep("tusk", P, [0.0082, 0.0100, 0.0098, 0.0082, 0.0055, 0.0012], 20, smooth=80)
            for u, w in ((5, 0.0104), (17, 0.0108)):
                d = P[u + 1] - P[u - 1]
                k.lathe("brass", [(-0.0045, w - 0.0015), (-0.0040, w), (-0.0028, w + 0.0008), (0.0028, w + 0.0008), (0.0040, w), (0.0045, w - 0.0015)], P[u], d, 24, caps=False)
                k.pearls("brass_bright", w + 0.0008, 0.0008, P[u], d, count=26)


def stock(k):
    st = [((0, -0.0100, 0.040), 0.0310, 0.0420, 3.4), ((0, -0.0140, 0.060), 0.0325, 0.0450, 3.0), ((0, -0.0260, 0.090), 0.0330, 0.0430, 2.5), ((0, -0.0380, 0.120), 0.0340, 0.0440, 2.3),
          ((0, -0.0480, 0.160), 0.0370, 0.0620, 2.4), ((0, -0.0590, 0.230), 0.0420, 0.0920, 2.7), ((0, -0.0680, 0.300), 0.0430, 0.1120, 2.9), ((0, -0.0720, 0.345), 0.0420, 0.1180, 3.0)]
    for t, s in (("0", "oak_old"), ("1", "oak"), ("2", "oak_dark")):
        with k.tier(t):
            w = k.loft(s, st, 60, 36)
            for sg in (-1, 1):
                k.engrave(w, "quadrillage", (sg * 0.017, -0.0300, 0.100), (sg, 0, 0), (0, 1, 0), (0.062, 0.030), mode="carve", depth=0.0006, reach=0.02, alpha=0.8)
                if t != "0":
                    k.engrave(w, "rinceau_long", (sg * 0.02, -0.062, 0.245), (sg, 0, 0), (0, 1, 0.12), (0.150, 0.046), mode="carve", depth=0.0010, reach=0.03)
    # Plaque de couche et calotte de bronze.
    k.loft("bronze", [((0, -0.0718, 0.340), 0.0435, 0.1200, 3.0), ((0, -0.0722, 0.348), 0.0440, 0.1210, 3.0), ((0, -0.0726, 0.354), 0.0400, 0.1150, 3.0)], 8, 36)
    sup = lambda z: ((0, np.interp(z, [0.04, 0.06, 0.09, 0.12], [-0.010, -0.014, -0.026, -0.038])), np.interp(z, [0.04, 0.06, 0.09, 0.12], [0.0155, 0.0163, 0.0165, 0.0170]), np.interp(z, [0.04, 0.06, 0.09, 0.12], [0.021, 0.0225, 0.0215, 0.022]))
    k.band("brass", lambda z: (sup(z)[0], sup(z)[1] + 0.0010, sup(z)[2] + 0.0012), 0.0600, 0.0085, 0.0016)
    k.pearls("brass_bright", 1.0, 0.0010, (0, 0, 0), count=2)
    k.drop(k.items[-1])
    with k.tier("0"):
        # Agrafes de cuivre sur une vieille fente.
        for z in (0.075, 0.088):
            k.sweep("copper", spline([(-0.0172, -0.012 - (z - 0.07) * 0.4, z - 0.004), (-0.0182, -0.013 - (z - 0.07) * 0.4, z), (-0.0174, -0.014 - (z - 0.07) * 0.4, z + 0.006)], 8), 0.0009, 6)
    with k.tier("12"):
        k.turk("cord", sup, 0.0690, 0.0100, 0.0020, 7, 3, 190)
    with k.tier("2"):
        # Appui de joue : cuir sang-de-boeuf cousu, lacé sur le flanc que l'on voit.
        cheek = lambda z: ((0, np.interp(z, [0.13, 0.2], [-0.041, -0.054])), np.interp(z, [0.13, 0.2], [0.0178, 0.0205]), np.interp(z, [0.13, 0.2], [0.026, 0.0405]))
        k.band("leather_red", cheek, 0.165, 0.046, 0.0016, bulge=0.1)
        on = lambda a, z, up: np.array([cheek(z)[0][0] + (cheek(z)[1] + up) * math.cos(a), cheek(z)[0][1] + (cheek(z)[2] + up) * math.sin(a), z])
        for z in (0.1465, 0.1835):
            k.stitches("cord", [on(a, z + 0.00138 * math.sin(2 * a), 0.0019) for a in np.linspace(0, TAU, 90)], 0.0044, 0.0006, normal=lambda q: (q[0], (q[1] + 0.05) * 0.3, 0))
        for i in range(5):
            z = 0.1500 + i * 0.0070
            for s in (-1, 1):
                k.sweep("cord", [on(math.pi + s * b, z + 0.0035 * (b / 0.24 + 1), 0.0024 + 0.0006 * math.cos(b * 6)) for b in np.linspace(-0.24, 0.24, 7)], 0.0010, 6)
        for i in range(6):
            for s in (-1, 1):
                k.ring("brass", 0.0019, 0.0006, on(math.pi + s * 0.25, 0.1500 + i * 0.0070, 0.0020), (-1, 0, 0), 12, 6)


def charm(k):
    """Clochette de bronze pendue au bord de l'étrave, bien en vue."""
    a = np.array([-0.0350, -0.0050, -0.4250])
    k.ring("brass", 0.0042, 0.0009, a + (0.0015, 0.0010, 0), (0, 0, 1), 18, 6)
    with k.part("Charm", a, texel=1.3):
        k.rope("cord_teal", [a, a + (0.0003, -0.009, 0.0002), a + (-0.0002, -0.019, 0)], 0.0011, 16, 0.005)
        b = a + (0, -0.0190, 0)
        g = 1.45
        k.ring("brass_bright", 0.0021 * g, 0.0006 * g, b + (0, -0.0010, 0), (0, 0, 1), 14, 6)
        k.lathe("brass_bright", [(z * g, r * g) for z, r in ((0.0022, 0.0), (0.0022, 0.0026), (0.0030, 0.0048), (0.0050, 0.0060), (0.0100, 0.0068), (0.0135, 0.0080), (0.0160, 0.0100), (0.0172, 0.0104), (0.0172, 0.0090), (0.0120, 0.0062), (0.0040, 0.0045))], b, (0, -1, 0), 28, caps=False)
        k.lathe("brass", [(z * g, r * g) for z, r in ((0.0112, 0.0074), (0.0116, 0.0078), (0.0122, 0.0078), (0.0126, 0.0076))], b, (0, -1, 0), 28, caps=False)
        k.ball("steel_dark", 0.0030 * g, b + (0, -0.0178 * g, 0), n=12)


def shell(k):
    """Cartouche : culot de laiton, corps de carton émeraude, poinçon de cloche."""
    with k.part("Shell", (0, 0, 0), texel=1.3):
        k.lathe("brass_bright", [(0, 0.0098), (0.0006, 0.0106), (0.0018, 0.0106), (0.0022, 0.0094), (0.0165, 0.0094), (0.0170, 0.0091)], (0, 0, 0.032), sides=26)
        k.lathe("card_teal", [(0, 0.0090), (0.040, 0.0090), (0.0425, 0.0084), (0.0440, 0.0070), (0.0432, 0.0052), (0.0425, 0.0)], (0, 0, 0.0155), sides=26)


def build(k):
    k.touch = [((0, TUBE_Y, -0.275), 0.055), ((0, -0.032, 0.100), 0.05), ((-0.02, 0.01, 0.02), 0.03)]
    barrel(k)
    sights(k)
    receiver(k)
    magazine(k)
    prow(k)
    stock(k)
    charm(k)
    shell(k)
    k.mark("muzzle", (0, 0, -0.580))
    k.mark("port", (0.012, 0.018, -0.066), look=(0.8, 0.6, 0))
    k.mark("load", (0, -0.0560, -0.080), look=(0, 0.9, -0.35))
