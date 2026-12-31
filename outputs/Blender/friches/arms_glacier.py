"""RIME, « Glacier rifle » : fusil de souffleuse de verre.

Un canon d'argent prisonnier d'un manchon de verre soufflé à trois renflements, une ampoule de givre lumineux pour
chargeur, un corps d'argent ciselé, une crosse de bouleau pâle en col de cygne. La lunette est une goutte de verre
sertie, tenue par un arc d'argent. Repère : âme du canon en y = 0.
"""
import math

import numpy as np

from arms_kit import TAU, circle, ellipse, flat, rot, rounded, spline, unit

WHO = "rime"
SIGHT = 0.0600
POSE = {"hip": [0.105, -0.135, -0.35], "turn": [0.012, 0.09, -0.05]}
HOLDS = {
    "fore": {"hand": "L", "part": "Body", "fingers": (0.79, 0.12, -0.60), "palm": (0.44, 0.89, 0.10), "at": (-0.0040, -0.0390, -0.2300), "thumb": (-0.0230, -0.0020, -0.2750)},
    "grip": {"hand": "R", "part": "Body", "fingers": (-0.14, -0.34, -0.93), "palm": (-0.92, 0.26, 0.10), "at": (0.0150, -0.0660, 0.0900), "thumb": (-0.0180, -0.0300, 0.0480),
             "tips": {"index": (0.0, -0.0590, -0.0060)}, "solid": ["Body", "Trigger"]},
    "mag": {"hand": "L", "part": "Mag", "fingers": (0.60, 0.20, -0.77), "palm": (0.72, 0.46, 0.52), "at": (-0.0190, -0.1020, -0.0720), "thumb": (-0.0220, -0.0780, -0.0960)},
    "bolt": {"hand": "L", "part": "Bolt", "fingers": (0.35, 0.05, -0.93), "palm": (0.75, 0.55, 0.30), "at": (-0.0440, -0.0080, 0.0300), "thumb": (-0.0270, 0.0210, 0.0030), "press": False,
             "free": {"middle": (0.85, 0.85, 0.45, 0.0), "ring": (0.95, 0.90, 0.45, 0.0), "pinky": (1.0, 0.90, 0.45, 0.0)}, "tips": {"index": (-0.0330, 0.0070, -0.0060)}},
}

SILVER = (("0", "silver_old"), ("12", "silver_new"))


def silver(k, make):
    for t, s in SILVER:
        with k.tier(t):
            make(s)


def barrel(k):
    k.lathe("steel_blue", [(0, 0.0078), (0.10, 0.0074), (0.40, 0.0066), (0.505, 0.0064)], (0, 0, -0.1150), caps=False, sides=28)
    # Fil d'argent en hélice sur l'âme, visible dans le verre.
    k.helix("silver_new", lambda z: ((0, 0), 0.0078, 0.0078), -0.1500, -0.5500, 17, 0.0008, seg=22)
    # Manchon soufflé : trois renflements inégaux.
    q = [(0.0, 0.0132), (0.010, 0.0150), (0.040, 0.0196), (0.075, 0.0212), (0.110, 0.0192), (0.136, 0.0150), (0.150, 0.0138), (0.164, 0.0148), (0.190, 0.0176), (0.222, 0.0188), (0.252, 0.0172), (0.276, 0.0140), (0.288, 0.0130), (0.300, 0.0138), (0.322, 0.0158), (0.346, 0.0164), (0.370, 0.0148), (0.390, 0.0122), (0.398, 0.0114)]
    z = np.linspace(0, 0.398, 90)
    r = np.interp(z, [a for a, _ in q], [b for _, b in q])
    for _ in range(4):
        r[1:-1] = (r[:-2] + 2 * r[1:-1] + r[2:]) / 4
    k.lathe("blown", list(zip(z, r)), (0, 0, -0.1600), caps=False, sides=44, smooth=80)
    # Colliers d'argent à griffes, aux étranglements.
    for zc, rr, n in ((-0.1600, 0.0138, 7), (-0.3090, 0.0144, 6), (-0.4470, 0.0136, 6), (-0.5560, 0.0122, 5)):
        skin_r = lambda q: float(np.interp(-(q + 0.1600), z, r))
        ring = [(-0.0050, 0.0080), (-0.0050, rr + 0.0010), (-0.0036, rr + 0.0030), (-0.0014, rr + 0.0020), (0.0014, rr + 0.0020), (0.0036, rr + 0.0030), (0.0050, rr + 0.0010), (0.0050, 0.0080)]
        lost = n == 6
        for t, s in SILVER:
            with k.tier(t):
                if t == "0" and lost:
                    # Collier perdu : le verre fêlé est tenu par une ligature de lin ciré.
                    k.helix("cord", lambda q: ((0, 0), skin_r(q) + 0.0004, skin_r(q) + 0.0004), zc - 0.0110, zc + 0.0110, 13, 0.0010, seg=30)
                else:
                    k.lathe(s, ring, (0, 0, zc), caps=False, sides=38)
        for i in range(n):
            a = TAU * (i + 0.5) / n
            u = np.array([math.cos(a), math.sin(a), 0])
            for s in (-1, 1):
                if (zc > -0.17 and s > 0) or (zc < -0.55 and s < 0):
                    continue
                at = lambda d: u * (skin_r(zc + s * d) + 0.0012) + (0, 0, zc + s * d)
                with k.tier("12" if lost or i % 3 == 1 else "012"):
                    k.sweep("silver_new", spline([u * (rr + 0.0012) + (0, 0, zc + s * 0.003), at(0.010), at(0.018), at(0.024)], 12), [1.3, 1.0, 0.7, 0.25], prof=ellipse(0.0042, 0.0020, 2.4, 8), up=u, smooth=60)
    # Bouche : fleur de givre à six pointes.
    zc = -0.6120
    silver(k, lambda s: k.lathe(s, [(0, 0.0064), (0.002, 0.0100), (0.006, 0.0112), (0.012, 0.0104), (0.030, 0.0092), (0.040, 0.0100), (0.046, 0.0116), (0.049, 0.0112), (0.050, 0.0084), (0.040, 0.0048), (0.0, 0.0046)], (0, 0, -0.5660), caps=False, sides=36))
    for i in range(6):
        a = TAU * i / 6 + math.pi / 2
        u, v = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        c = u * 0.0106 + np.array([0, 0, -0.6060])
        with k.tier("012" if i in (0, 1, 3) else "12"):
            k.sweep("silver_new", [c, c + u * 0.0050 + (0, 0, -0.0030), c + u * 0.0110 + (0, 0, -0.0100)], [1.2, 1.0, 0.15], prof=ellipse(0.0046, 0.0024, 2, 8), up=v, smooth=50)
            for s in (-1, 1):
                b = c + u * 0.0042 + (0, 0, -0.0024)
                k.sweep("silver_new", [b, b + (u * 0.4 + v * s) * 0.0040 + (0, 0, -0.0028)], [1.0, 0.2], prof=ellipse(0.0026, 0.0018, 2, 6), up=u, smooth=50)


def forend(k):
    """Fût de bouleau sous le verre, en gouttière."""
    st = [((0, -0.0250, -0.1280), 0.0300, 0.0240, 3), ((0, -0.0275, -0.1700), 0.0330, 0.0250, 2.8), ((0, -0.0300, -0.2300), 0.0340, 0.0240, 2.6), ((0, -0.0275, -0.2900), 0.0310, 0.0210, 2.6), ((0, -0.0235, -0.3400), 0.0240, 0.0150, 2.5), ((0, -0.0200, -0.3640), 0.0140, 0.0080, 2.3)]
    for t, s in (("0", "birch_old"), ("12", "birch")):
        with k.tier(t):
            g = k.loft(s, st, 44, 30)
            for sg in (-1, 1):
                k.engrave(g, "frise_givre", (sg * 0.016, -0.0260, -0.2300), (sg, -0.2, 0), (0, 1, 0), (0.150, 0.0120), mode="carve" if t == "0" else "gold", depth=0.0005, reach=0.02)
    silver(k, lambda s: k.lathe(s, [(0, 0.0040), (0.002, 0.0064), (0.006, 0.0070), (0.011, 0.0058), (0.016, 0.0030), (0.018, 0.0)], (0, -0.0200, -0.3600), (0, 0.10, -1), 22, squash=(1.1, 0.8)))
    for z, w, h, y in ((-0.1350, 0.0330, 0.0270, -0.0252), (-0.3080, 0.0300, 0.0204, -0.0262)):
        silver(k, lambda s: k.slab(s, [ellipse(w + 0.0024, h + 0.0026, 2.8, 34) + (0, y), ellipse(w - 0.0010, h - 0.0010, 2.8, 34) + (0, y)], 0.0080, (0, 0, z), (1, 0, 0), (0, 1, 0), 0.0012, 3))
    with k.tier("0"):
        k.helix("cord_tar", lambda z: ((0, -0.0290), 0.0170, 0.0124), -0.1960, -0.1840, 9, 0.0010, seg=26)


def frame(k):
    """Corps d'argent : platines ciselées, émail bleu glacier, l'intérieur éclairé par le givre."""
    out = rounded([(-0.0580, -0.0140, 0.012), (-0.0520, 0.0130, 0.016), (-0.0100, 0.0200, 0.02), (0.0800, 0.0200, 0.02), (0.1250, 0.0160, 0.010), (0.1300, 0.0000, 0.010), (0.1250, -0.0320, 0.010), (0.0900, -0.0400, 0.012), (0.0300, -0.0400, 0.012), (-0.0100, -0.0330, 0.02), (-0.0450, -0.0320, 0.014)], n=7)
    eye = rounded([(-0.0180, 0.0020, 0.005), (-0.0100, 0.0110, 0.006), (0.0500, 0.0118, 0.006), (0.0580, 0.0020, 0.006), (0.0500, -0.0020, 0.004), (-0.0100, -0.0020, 0.004)], n=6)
    for s in (-1, 1):
        x = s * 0.0125
        for t, sk in SILVER:
            with k.tier(t):
                pl = k.slab(sk, [out, eye], 0.0030, (x, 0, 0), (0, 0, -1), (0, 1, 0), 0.0009)
                k.engrave(pl, "rinceau_long", (x + s * 0.0015, -0.0200, -0.0400), (s, 0, 0), (0, 1, 0), (0.1060, 0.0280), mode="engrave", depth=0.0004, reach=0.008)
                k.engrave(pl, "frise_givre", (x + s * 0.0015, 0.0158, -0.0350), (s, 0, 0), (0, 1, 0), (0.0960, 0.0064), mode="gold", reach=0.008)
        k.sweep("silver_new", [(x + s * 0.0012, p[1], -p[0]) for p in eye], 0.0009, 6, closed=True, up=(1, 0, 0))
        for z, y in ((0.0400, 0.0080), (0.0420, -0.0220), (-0.1150, 0.0060), (-0.1120, -0.0260), (-0.0660, 0.0080)):
            k.screw("steel_blue", (x + s * 0.0015, y, z), (s, 0, 0), 0.0024)
        for t, sk in (("0", "ice_old"), ("12", "ice_new")):
            with k.tier(t):
                e = k.lathe(sk, [(0, 0.0092), (0.0012, 0.0092), (0.0020, 0.0076), (0.0024, 0.0)], (x + s * 0.0010, -0.0150, 0.0200), (s, 0, 0), 32)
                k.engrave(e, "cristal", (x + s * 0.003, -0.0150, 0.0200), (s, 0, 0), (0, 1, 0), (0.0170, 0.0170), mode="gold", reach=0.01)
        k.ring("silver_new", 0.0096, 0.0010, (x + s * 0.0014, -0.0150, 0.0200), (s, 0, 0), 32, 8)
    k.loft("steel_dark", [((0, -0.0100, 0.0500), 0.0225, 0.0480, 7), ((0, -0.0110, 0.0), 0.0225, 0.0520, 7), ((0, -0.0110, -0.1000), 0.0225, 0.0500, 7), ((0, -0.0080, -0.1200), 0.0225, 0.0400, 6)], 14, 26, smooth=40)
    silver(k, lambda s: k.lathe(s, [(0, 0.0120), (0.002, 0.0150), (0.012, 0.0154), (0.020, 0.0140), (0.026, 0.0110)], (0, 0, -0.1240), sides=36))
    # Tube de givre au cœur de la culasse, vu par la lumière des platines.
    for s in (-1, 1):
        k.lathe("frostlight", [(0, 0.0), (0.001, 0.0046), (0.0660, 0.0046), (0.0670, 0.0)], (s * 0.0118, 0.0050, 0.0130), (0, 0, -1), 16, squash=(0.35, 1.0))


def bolt(k):
    with k.part("Bolt", (0, 0.0080, 0.0050)):
        k.box("steel_new", (0.0060, 0.0050, 0.0320), (-0.0135, 0.0078, 0.0050), bevel=0.0010)
        k.lathe("steel_new", [(0, 0.0022), (0.0110, 0.0020)], (-0.0150, 0.0080, 0.0050), (-1, 0, 0), 12)
        k.lathe("blown", [(0, 0.0026), (0.0016, 0.0048), (0.0060, 0.0062), (0.0105, 0.0046), (0.0125, 0.0)], (-0.0240, 0.0080, 0.0050), (-1, 0, 0), 22)
        k.ball("frostlight", 0.0028, (-0.0298, 0.0080, 0.0050))


def ampoule(k):
    """Chargeur : ampoule soufflée pleine de givre, tenue par une cage d'argent."""
    c = np.array([0, -0.0380, -0.0720])
    d = unit((0, -1, -0.10))
    with k.part("Mag", c):
        silver(k, lambda s: k.lathe(s, [(0, 0.0118), (0.0040, 0.0128), (0.0110, 0.0132), (0.0130, 0.0150), (0.0170, 0.0154), (0.0190, 0.0146)], c, d, 32, caps=False))
        glass = [(0.0180, 0.0140), (0.0230, 0.0170), (0.0340, 0.0204), (0.0480, 0.0208), (0.0620, 0.0180), (0.0740, 0.0136), (0.0820, 0.0096)]
        z = np.linspace(0.018, 0.082, 30)
        r = np.interp(z, *zip(*glass))
        for _ in range(4):
            r[1:-1] = (r[:-2] + 2 * r[1:-1] + r[2:]) / 4
        k.lathe("blown", list(zip(z, r)), c, d, 36, caps=False, smooth=80)
        z2 = np.linspace(0.021, 0.079, 24)
        k.lathe("frostlight", [(0.0205, 0.0)] + [(a, float(np.interp(a, z, r)) - 0.0034) for a in z2] + [(0.0795, 0.0)], c, d, 30, caps=False, smooth=80)
        silver(k, lambda s: k.lathe(s, [(0.0790, 0.0104), (0.0800, 0.0122), (0.0840, 0.0124), (0.0870, 0.0100), (0.0900, 0.0060), (0.0930, 0.0068), (0.0960, 0.0044), (0.1040, 0.0012), (0.1050, 0.0)], c, d, 26, caps=False))
        x, y = np.array([1.0, 0, 0]), np.cross(d, (1, 0, 0))
        for i in range(4):
            a = TAU * (i + 0.5) / 4
            u = x * math.cos(a) + y * math.sin(a)
            P = [c + d * q + u * (float(np.interp(q, z, r)) + 0.0014) for q in np.linspace(0.017, 0.082, 14)]
            k.sweep("silver_new", P, [1.2, 0.9, 0.8, 0.9, 1.2], prof=ellipse(0.0036, 0.0022, 2.4, 8), up=u, smooth=70)
    # Puits.
    silver(k, lambda s: k.lathe(s, [(-0.0060, 0.0130), (-0.0060, 0.0170), (-0.0040, 0.0182), (0.0020, 0.0182), (0.0040, 0.0168), (0.0040, 0.0140)], c, d, 34, caps=False))


def stock(k):
    """Crosse en col de cygne : la poignée et l'épaule d'un seul geste, le vide au milieu."""
    grip = [((0, -0.0260, 0.0440), 0.0290, 0.0400, 3.0), ((0, -0.0400, 0.0640), 0.0290, 0.0360, 2.6), ((0, -0.0640, 0.0860), 0.0300, 0.0370, 2.4), ((0, -0.0950, 0.1020), 0.0300, 0.0360, 2.4), ((0, -0.1210, 0.1160), 0.0280, 0.0330, 2.4), ((0, -0.1340, 0.1340), 0.0250, 0.0270, 2.3), ((0, -0.1330, 0.1620), 0.0230, 0.0220, 2.2), ((0, -0.1260, 0.2000), 0.0240, 0.0230, 2.2), ((0, -0.1180, 0.2400), 0.0290, 0.0330, 2.4), ((0, -0.1120, 0.2680), 0.0320, 0.0400, 2.6)]
    top = [((0, -0.0020, 0.0440), 0.0280, 0.0300, 3.0), ((0, -0.0030, 0.0900), 0.0250, 0.0260, 2.4), ((0, -0.0100, 0.1500), 0.0270, 0.0270, 2.3), ((0, -0.0260, 0.2150), 0.0320, 0.0420, 2.4), ((0, -0.0420, 0.2620), 0.0350, 0.0640, 2.6), ((0, -0.0500, 0.2820), 0.0350, 0.0760, 2.8)]
    for t, s in (("0", "birch_old"), ("12", "birch")):
        with k.tier(t):
            g = k.loft(s, grip, 90, 30, up=(0, 0, -1))
            b = k.loft(s, top, 60, 30)
            for sg in (-1, 1):
                k.engrave(g, "quadrillage", (sg * 0.0150, -0.0760, 0.0910), (sg, 0, 0), (0, 1, -0.6), (0.030, 0.050), mode="carve", depth=0.0005, reach=0.012, alpha=0.75)
                k.engrave(b, "rinceau", (sg * 0.0165, -0.0300, 0.2350), (sg, 0, 0), (0, 1, 0.2), (0.0480, 0.0480), mode="carve" if t == "0" else "gold", depth=0.0005, reach=0.015)
    butt = spline([(0, 0.0000, 0.2830), (0, -0.0300, 0.2880), (0, -0.0700, 0.2860), (0, -0.1060, 0.2790), (0, -0.1360, 0.2720)], 34)
    silver(k, lambda s: k.sweep(s, butt, [0.55, 1, 1.05, 1, 0.55], prof=flat(0.0360, 0.0090, 3, 18), up=(1, 0, 0), smooth=60))
    silver(k, lambda s: k.lathe(s, [(-0.0050, 0.0148), (-0.0050, 0.0172), (-0.0030, 0.0180), (0.0030, 0.0180), (0.0050, 0.0172), (0.0050, 0.0148)], (0, -0.0020, 0.0520), (0, 0, 1), 34, caps=False, squash=(0.92, 0.96)))
    # Volutes d'argent dans le vide de la crosse.
    for y0, R, s in ((-0.0560, 0.0230, 1), (-0.0830, 0.0170, -1)):
        with k.tier("012" if s > 0 else "12"):
            k.volute("silver_new", (0, y0, 0.1590 + R), (0, 0, -1), (0, s, 0), R, 1.7, 0.0030)
    k.sweep("silver_new", spline([(0, -0.0190, 0.1650), (0, -0.0420, 0.1560), (0, -0.0800, 0.1640), (0, -0.1240, 0.1900)], 26), [0.8, 1.2, 1.2, 0.8], prof=ellipse(0.0040, 0.0040, 2, 10), smooth=70)
    # Pontet et détente.
    guard = spline([(0, -0.0400, -0.0420), (0, -0.0560, -0.0390), (0, -0.0700, -0.0280), (0, -0.0740, -0.0080), (0, -0.0700, 0.0140), (0, -0.0600, 0.0320), (0, -0.0480, 0.0460)], 38)
    silver(k, lambda s: k.sweep(s, guard, 1.0, prof=flat(0.0090, 0.0028, 3, 12), up=(1, 0, 0), fixed=True))
    with k.part("Trigger", (0, -0.0380, 0.0020)):
        k.sweep("steel_blue", spline([(0, -0.0380, 0.0020), (0, -0.0480, 0.0022), (0, -0.0560, -0.0010), (0, -0.0630, -0.0070)], 14), [1, 1, 0.9, 0.6], prof=flat(0.0054, 0.0038, 2.4, 12), up=(1, 0, 0))
    with k.tier("0"):
        k.helix("cord_tar", lambda z: ((0, -0.0110), 0.0140, 0.0140), 0.1480, 0.1600, 9, 0.0010, seg=26)


def scope(k):
    """Goutte de verre et œilleton, reliés par un arc d'argent."""
    y = SIGHT
    # Œilleton.
    silver(k, lambda s: k.lathe(s, [(0, 0.0092), (0, 0.0118), (0.0014, 0.0130), (0.0044, 0.0130), (0.0060, 0.0118), (0.0090, 0.0108), (0.0110, 0.0108), (0.0110, 0.0090)], (0, y, 0.0420), caps=False, sides=42))
    k.lathe("leather_grey", [(-0.0110, 0.0104), (-0.0112, 0.0134), (-0.0095, 0.0146), (-0.0020, 0.0136), (0.0004, 0.0120)], (0, y, 0.0420), caps=False, sides=42)
    k.lathe("lens", [(0.0040, 0.0094), (0.0028, 0.0060), (0.0024, 0.0)], (0, y, 0.0420), caps=False, sides=30)
    # Grande goutte devant, sertie à huit griffes.
    z = -0.0840
    silver(k, lambda s: k.lathe(s, [(-0.0040, 0.0196), (-0.0040, 0.0218), (-0.0026, 0.0230), (0.0026, 0.0230), (0.0040, 0.0218), (0.0040, 0.0196)], (0, y, z), caps=False, sides=52))
    k.lathe("lens", [(-0.0070, 0.0), (-0.0060, 0.0080), (-0.0030, 0.0160), (0.0, 0.0200), (0.0060, 0.0196), (0.0140, 0.0160), (0.0220, 0.0100), (0.0270, 0.0044), (0.0290, 0.0)], (0, y, z), caps=False, sides=44, smooth=80)
    for i in range(8):
        a = TAU * (i + 0.5) / 8
        u = np.array([math.cos(a), math.sin(a), 0])
        with k.tier("12" if i in (1, 4, 6) else "012"):
            k.sweep("silver_new", spline([u * 0.0218 + (0, y, z - 0.003), u * 0.0216 + (0, y, z - 0.009), u * 0.0180 + (0, y, z - 0.0145)], 8), [1.2, 1.0, 0.3], prof=ellipse(0.0040, 0.0022, 2.4, 8), up=u, smooth=60)
    for s in (-1, 1):
        with k.tier("12"):
            k.pearls("silver_new", 0.0229, 0.0009, (0, y, z + s * 0.0030), count=40)
    # Arc d'argent, double, et pieds en rameau.
    for s in (-1, 1):
        P = spline([(s * 0.0090, y - 0.0080, 0.0360), (s * 0.0125, y - 0.0190, 0.0160), (s * 0.0135, y - 0.0230, -0.0200), (s * 0.0150, y - 0.0210, -0.0560), (s * 0.0158, y - 0.0150, z + 0.002)], 34)
        k.sweep("silver_new", P, [1.0, 0.8, 0.8, 0.85, 1.1], prof=ellipse(0.0046, 0.0046, 2, 10), smooth=70)
        for z0, d in ((0.0120, 1), (-0.0560, -1)):
            k.sweep("silver_new", spline([(s * 0.0105, 0.0170, z0), (s * 0.0130, 0.0260, z0 + d * 0.004), (s * 0.0135, 0.0370, z0 + d * 0.001)], 12), [1.5, 0.9, 1.0], prof=ellipse(0.0052, 0.0044, 2.2, 10), smooth=70)
    for z0 in (0.0120, -0.0560):
        silver(k, lambda s: k.box(s, (0.0270, 0.0060, 0.0110), (0, 0.0190, z0), bevel=0.0018))
    k.mark("rear", (0, y, 0.0420))
    k.mark("front", (0, y, z))


def trophy(k):
    with k.tier("2", 1.2):
        # Écailles de Verrelame : elles se dressent le long du manchon comme une nageoire de verre.
        for i in range(8):
            z = -0.1880 - 0.0420 * i + (0.012 if i > 2 else 0)
            h = (0.046, 0.054, 0.050, 0.044, 0.040, 0.034, 0.028, 0.022)[i]
            rr = 0.0215 if i < 3 else (0.0190 if i < 6 else 0.0165)
            for s in (-1, 1):
                n = unit((s * 0.55, 1, 0))
                b = n * rr + np.array([0, 0, z])
                P = [b + (0, 0, 0.004), b + n * h * 0.35 + (0, 0, 0.007), b + n * h * 0.72 + (0, 0, 0.020), b + n * h + (0, 0, 0.040)]
                k.sweep("scaleglass", spline(P, 12), [0.8, 1.15, 0.8, 0.05], prof=ellipse(0.0032, 0.0230 - 0.0014 * i, 1.6, 10), up=np.array([0, 0, 1.0]), smooth=40)
                k.lathe("silver_new", [(-0.002, 0.0042), (0.0022, 0.0040), (0.0038, 0.0026)], b, n, 14, squash=(1.0, 2.0), hint=(0, 0, 1))
        # Queue de Verrelame : éperon sous la bouche.
        P = spline([(0, -0.0200, -0.4700), (0, -0.0280, -0.5200), (0, -0.0300, -0.5900), (0, -0.0240, -0.6700), (0, -0.0140, -0.7300)], 30)
        k.sweep("scaleglass", P, [0.5, 1.0, 1.0, 0.7, 0.04], prof=flat(0.0052, 0.0250, 1.5, 12), up=(1, 0, 0), smooth=40)
        for z0, y0 in ((-0.4900, -0.0225), (-0.5500, -0.0290)):
            k.sweep("silver_new", spline([(0.0, -0.0100, z0), (0.0070, y0 + 0.004, z0), (0.0, y0 - 0.0140, z0), (-0.0070, y0 + 0.004, z0), (0.0, -0.0100, z0)], 30), 0.0016, 8, smooth=70)


def charm(k):
    """Larme de verre au bout de sa chaînette d'argent."""
    a = np.array([-0.0190, -0.0330, -0.3080])
    k.ring("silver_new", 0.0034, 0.0009, a + (0.0016, 0.0010, 0), (0, 0, 1), 16, 6)
    with k.part("Charm", a, texel=1.3):
        for i in range(5):
            k.ring("silver_new", 0.0020, 0.0005, a + (0, -0.0020 - i * 0.0030, 0), (0, 0, 1) if i % 2 else (1, 0, 0), 12, 5)
        b = a + (0, -0.0170, 0)
        k.lathe("silver_new", [(0, 0.0010), (0.0008, 0.0030), (0.0026, 0.0036), (0.0040, 0.0028)], b, (0, -1, 0), 16)
        k.lathe("blown", [(0.0030, 0.0022), (0.0080, 0.0032), (0.0150, 0.0062), (0.0200, 0.0074), (0.0250, 0.0062), (0.0285, 0.0030), (0.0292, 0.0)], b, (0, -1, 0), 24, caps=False, smooth=80)
        k.ball("frostdrop", 0.0032, b + (0, -0.0196, 0), n=12)
        for i in range(3):
            q = TAU * i / 3
            k.sweep("silver_new", spline([b + (0.0030 * math.cos(q), -0.0030, 0.0030 * math.sin(q)), b + (0.0048 * math.cos(q), -0.0120, 0.0048 * math.sin(q)), b + (0.0078 * math.cos(q), -0.0200, 0.0078 * math.sin(q))], 10), [1, 0.8, 0.2], prof=ellipse(0.0018, 0.0018, 2, 6))


def build(k):
    k.touch = [((0, -0.030, -0.230), 0.05), ((0, -0.075, 0.090), 0.045)]
    barrel(k)
    forend(k)
    frame(k)
    bolt(k)
    ampoule(k)
    stock(k)
    scope(k)
    trophy(k)
    charm(k)
    k.mark("muzzle", (0, 0, -0.6200))
    k.mark("port", (0.0135, 0.0050, -0.0200), look=(1, 0.4, 0))
