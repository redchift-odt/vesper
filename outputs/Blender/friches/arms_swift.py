"""WISP, « Swift carbine » : carabine de tisserande.

Un bâti de laiton ajouré comme un métier à tisser ; dedans, une navette de buis bat à chaque coup et pousse deux
aiguilles d'acier dans le peigne du garde-main. Bobine de soie violette sur le flanc, crosse en harpe tendue de fils,
chargeur courbe de corne blonde où l'on compte les cartouches. Repère : âme du canon en y = 0.
"""
import math

import numpy as np

from arms_kit import TAU, circle, ellipse, flat, rot, rounded, spline, unit

SIGHT = 0.0455
WHO = "wisp"
POSE = {"hip": [0.105, -0.140, -0.33], "turn": [0.015, 0.09, -0.05]}
HOLDS = {
    "fore": {"hand": "L", "part": "Body", "fingers": (0.78, 0.12, -0.62), "palm": (0.45, 0.88, 0.10), "at": (-0.004, -0.0230, -0.240), "thumb": (-0.0225, 0.010, -0.285)},
    "grip": {"hand": "R", "part": "Body", "fingers": (-0.22, -0.20, -0.95), "palm": (-0.92, 0.10, -0.16), "at": (0.0130, -0.0760, 0.052), "thumb": (-0.0170, -0.0460, 0.008),
             "tips": {"index": (0.0, -0.0560, -0.0190)}, "solid": ["Body", "Trigger"]},
    "mag": {"hand": "L", "part": "Mag", "fingers": (0.45, 0.62, -0.64), "palm": (0.86, -0.15, 0.40), "at": (-0.0110, -0.1250, -0.098), "thumb": (-0.0130, -0.1050, -0.075)},
    "bolt": {"hand": "L", "part": "Bolt", "fingers": (0.35, 0.05, -0.93), "palm": (0.75, 0.55, 0.30), "at": (-0.0440, -0.0120, -0.020), "thumb": (-0.0270, 0.0170, -0.047), "press": False,
             "free": {"middle": (0.85, 0.85, 0.45, 0.0), "ring": (0.95, 0.90, 0.45, 0.0), "pinky": (1.0, 0.90, 0.45, 0.0)}, "tips": {"index": (-0.0330, 0.0030, -0.056)}},
}


def frame(k):
    out = rounded([(-0.056, 0.0080, 0.010), (-0.048, 0.0260, 0.012), (0.030, 0.0310, 0.05), (0.150, 0.0270, 0.012), (0.1700, 0.0130, 0.006), (0.1700, -0.0130, 0.006), (0.150, -0.0260, 0.010),
                   (0.112, -0.0400, 0.010), (0.056, -0.0430, 0.010), (0.010, -0.0350, 0.02), (-0.030, -0.0350, 0.012), (-0.056, -0.0170, 0.010)], n=7)
    slot = rounded([(-0.034, -0.0010, 0.005), (-0.034, 0.0170, 0.007), (0.020, 0.0205, 0.03), (0.142, 0.0175, 0.006), (0.142, -0.0010, 0.005)], n=6)
    eye1 = rounded([(0.080, -0.0100, 0.004), (0.146, -0.0085, 0.004), (0.146, -0.0165, 0.005), (0.112, -0.0300, 0.006), (0.092, -0.0320, 0.004)], n=6)
    eye2 = circle(0.0052, 20, (-0.0420, 0.0040))
    for s in (-1, 1):
        x = s * 0.0135
        plate = k.slab("brass", [out, slot, eye1, eye2], 0.0026, (x, 0, 0), (0, 0, -1), (0, 1, 0), 0.0008)
        k.engrave(plate, "frise_losange", (x + s * 0.0013, 0.0243, -0.052), (s, 0, 0), (0, 1, 0), (0.170, 0.0075), reach=0.01)
        k.sweep("steel_dark", [(x + s * 0.0010, p[1], -p[0]) for p in slot], 0.0009, 6, closed=True, up=(1, 0, 0))
        for z, y in ((0.0450, 0.0170), (0.0440, -0.0160), (-0.1560, 0.0195), (-0.1590, -0.0130), (-0.0600, 0.0243 - 0.0660), (-0.0560, -0.0350)):
            if y > -0.040:
                k.screw("steel_dark", (x + s * 0.0013, y, z), (s, 0, 0), 0.0027)
        # Médaillon d'émail lilas, côté regard.
        if s < 0:
            with k.tier("0", 1.3):
                # Le médaillon est perdu : un bouton de corne cousu à sa place, à quatre trous.
                c = np.array((x - 0.0006, -0.0215, -0.0310))
                k.lathe("walnut_old", [(0, 0.0104), (0.0010, 0.0112), (0.0026, 0.0110), (0.0030, 0.0098), (0.0022, 0.0080), (0.0020, 0.0)], c, (-1, 0, 0), 34)
                for a, b in (((-1, -1), (1, 1)), ((-1, 1), (1, -1))):
                    P = [c + np.array([-h, a[0] * q[0], a[1] * q[0]]) if q[0] else c + np.array([-h, 0, 0]) for h, q in ((0.0016, (0.0034, 0)), (0.0032, (0.0026, 0)), (0.0036, (0.0, 0)))]
                    P += [c + np.array([-h, b[0] * w, b[1] * w]) for h, w in ((0.0032, 0.0026), (0.0016, 0.0034))]
                    k.sweep("silk", spline(P, 14), 0.0009, 6)
                # Rustine de cuivre sur la joue fendue, un point de fil de laiton.
                k.patch("copper", [(-0.0480, -0.0050), (-0.0180, -0.0070), (-0.0140, -0.0220), (-0.0220, -0.0310), (-0.0460, -0.0290), (-0.0520, -0.0160)], (x - 0.0013, 0, 0), (0, 0, -1), (0, 1, 0), 0.0012)
            for t, sk in (("1", "lilac_new"), ("2", "lilac_new")):
                with k.tier(t, 1.3):
                    e = k.lathe(sk, [(0, 0.0118), (0.0014, 0.0118), (0.0024, 0.0100), (0.0028, 0.0055), (0.0029, 0.0)], (x - 0.0008, -0.0215, -0.0450 + 0.014), (-1, 0, 0), 36)
                    k.engrave(e, "rinceau", (x - 0.003, -0.0215, -0.0310), (-1, 0, 0), (0, 1, 0), (0.0215, 0.0215), mode="enamel", tint="7a52b8", depth=0.0002)
            with k.tier("12"):
                k.ring("brass_bright", 0.0121, 0.0011, (x - 0.0014, -0.0215, -0.0310), (-1, 0, 0), 36, 8)
            with k.tier("2", 1.3):
                # Trophée : un panneau d'émail cloisonné court derrière le médaillon.
                loop = rounded([(-0.0165, -0.0085), (0.0180, -0.0110), (0.0500, -0.0215), (0.0250, -0.0325), (-0.0165, -0.0325), (-0.0140, -0.0205)][::-1], 0.0030)
                e = k.slab("lilac_new", loop, 0.0012, (x - 0.0018, 0, 0.0), (0, 0, 1), (0, 1, 0), 0.0004)
                k.engrave(e, "rinceau", (x - 0.0030, -0.0210, 0.0120), (-1, 0, 0), (0, 1, 0), (0.0520, 0.0230), mode="gold", reach=0.006)
                k.sweep("brass_bright", [(x - 0.0020, p[1], p[0]) for p in loop], 0.0009, 7, closed=True, up=(1, 0, 0))
        else:
            k.engrave(plate, "rinceau_nu", (x + 0.0013, -0.0235, -0.0320), (1, 0, 0), (0, 1, 0), (0.052, 0.018), mode="gold", reach=0.01)
    # Âme : bloc d'acier en bas, entretoises tournées en haut.
    k.loft("steel_dark", [((0, -0.0140, 0.046), 0.0230, 0.0130, 6), ((0, -0.0215, 0.028), 0.0236, 0.0230, 6), ((0, -0.0230, 0.0), 0.0236, 0.0250, 6), ((0, -0.0240, -0.075), 0.0236, 0.0290, 6)], 8, 24)
    for z, y, r in ((0.0420, 0.0040, 0.0042), (0.0360, 0.0225, 0.0030), (-0.0300, 0.0262, 0.0026), (-0.1000, 0.0246, 0.0026), (-0.1500, 0.0205, 0.0032), (-0.1520, -0.0210, 0.0032), (-0.1050, -0.0340, 0.0028)):
        k.lathe("brass_bright", [(-0.0125, r), (-0.0110, r * 1.4), (-0.0095, r), (-0.004, r * 0.8), (0, r * 1.15), (0.004, r * 0.8), (0.0095, r), (0.0110, r * 1.4), (0.0125, r)], (0, y, z), (1, 0, 0), 14, caps=False)
    # Rail de la navette, poli par le va-et-vient.
    k.box("steel_new", (0.0190, 0.0022, 0.180), (0, -0.0050, -0.055), bevel=0.0006)
    # Nez du bâti : bague où le canon se visse.
    k.lathe("brass", [(0, 0.0150), (0.002, 0.0168), (0.010, 0.0168), (0.013, 0.0150), (0.016, 0.0142), (0.018, 0.0150), (0.021, 0.0150), (0.023, 0.0125)], (0, 0, -0.158), sides=36)
    k.box("brass", (0.0270, 0.0400, 0.0040), (0, 0.0020, -0.1660), bevel=0.0012)


def shuttle(k):
    """La navette : barque de buis aux pointes d'acier, sa canette de soie au milieu."""
    with k.part("Bolt", (0, 0.0062, -0.060)):
        st = [((0, 0.0062, -0.0150), 0.0030, 0.0040, 2), ((0, 0.0062, -0.0230), 0.0100, 0.0105, 2.2), ((0, 0.0062, -0.0360), 0.0158, 0.0150, 2.6), ((0, 0.0062, -0.0600), 0.0170, 0.0158, 2.8),
              ((0, 0.0062, -0.0840), 0.0158, 0.0150, 2.6), ((0, 0.0062, -0.0970), 0.0100, 0.0105, 2.2), ((0, 0.0062, -0.1050), 0.0030, 0.0040, 2)]
        for t, sk in (("0", "box_old"), ("12", "box")):
            with k.tier(t):
                hull = k.loft(sk, st, 40, 28)
                k.cut(hull, k.box(sk, (0.030, 0.0074, 0.034), (0, 0.0068, -0.060), None, 0.0030))
        for z, d in ((-0.0230, 1), (-0.0970, -1)):
            k.lathe("steel_new", [(0, 0.0056), (0.002, 0.0056), (0.006, 0.0040), (0.013, 0.0012), (0.0135, 0.0)], (0, 0.0062, z), (0, 0, d), 18)
        k.lathe("brass", [(-0.0155, 0.0030), (-0.0145, 0.0030), (-0.0140, 0.0012), (0.0140, 0.0012), (0.0145, 0.0030), (0.0155, 0.0030)], (0, 0.0066, -0.060), sides=14)
        k.helix("silk", lambda z: ((0, 0.0066), 0.0012, 0.0012), -0.0470, -0.0730, 13, 0.0011, seg=12)
        # Bouton d'armement.
        k.lathe("steel_new", [(0, 0.0020), (0.0100, 0.0020)], (-0.0070, 0.0090, -0.0480), (-1, 0, 0), 12)
        k.lathe("brass_bright", [(0, 0.0024), (0.001, 0.0040), (0.004, 0.0052), (0.0085, 0.0052), (0.0110, 0.0036), (0.0118, 0.0)], (-0.0165, 0.0090, -0.0480), (-1, 0, 0), 20)


def barrel(k):
    for t, sk in (("0", "steel_worn"), ("12", "steel_dark")):
        with k.tier(t):
            k.lathe(sk, [(0, 0.0094), (0.030, 0.0088), (0.140, 0.0080), (0.225, 0.0076)], (0, 0, -0.160), caps=False, sides=32)
    # Bouche en bobine : deux joues de laiton, soie roulée entre elles.
    k.lathe("brass", [(0, 0.0076), (0, 0.0118), (0.0010, 0.0128), (0.0030, 0.0128), (0.0042, 0.0112), (0.0060, 0.0100), (0.0066, 0.0088), (0.0300, 0.0088), (0.0310, 0.0104), (0.0330, 0.0142), (0.0345, 0.0152), (0.0375, 0.0152), (0.0388, 0.0140), (0.0390, 0.0110), (0.0370, 0.0070), (0.0330, 0.0054), (0.0, 0.0052)], (0, 0, -0.374), caps=False, sides=40)
    k.helix("silk", lambda z: ((0, 0), 0.0088, 0.0088), -0.3822, -0.4030, 9, 0.0012, seg=26)
    with k.tier("12"):
        k.pearls("brass_bright", 0.0154, 0.0008, (0, 0, -0.4100), count=34)
    # Peigne du métier : le garde-main, lames fines entre deux couronnes de noyer.
    R = 0.0212
    for z, w in ((-0.1880, 0.0130), (-0.3060, 0.0130)):
        for t, sk in (("0", "walnut_old"), ("12", "walnut")):
            with k.tier(t):
                k.lathe(sk, [(-w / 2, 0.0110), (-w / 2, R - 0.0004), (-w / 2 + 0.0015, R + 0.0012), (0, R + 0.0018), (w / 2 - 0.0015, R + 0.0012), (w / 2, R - 0.0004), (w / 2, 0.0110)], (0, -0.0010, z), caps=False, sides=44)
        k.lathe("brass_bright", [(-0.0012, R + 0.0012), (-0.0010, R + 0.0024), (0.0010, R + 0.0024), (0.0012, R + 0.0012)], (0, -0.0010, z), caps=False, sides=44)
    n = 16
    for i in range(n):
        a = TAU * (i + 0.5) / n
        q = np.array([math.cos(a), math.sin(a), 0])
        T = np.stack([(-q[1], q[0], 0), q, (0, 0, 1)], 1)
        if abs(a - math.pi / 2) < 0.35:
            continue                                  # la place des aiguilles
        k.box("brass" if i % 2 else "steel_new", (0.0036, 0.0013, 0.112), q * (R - 0.0010) + (0, -0.0010, -0.2470), T, 0.0004, 1)
    # Soie tissée entre les lames.
    for z0, turns, sk in ((-0.2960, 5, "silk"), (-0.2010, 3, "silk")):
        m = turns * 64
        t = np.linspace(0, turns * TAU, m)
        r = R - 0.0010 + 0.0019 * np.sign(np.sin(t * n / 2 + math.pi * np.floor(t / TAU))) * np.abs(np.sin(t * n / 2)) ** 0.5
        k.sweep(sk, np.stack([r * np.cos(t), r * np.sin(t) - 0.0010, z0 + t / TAU * 0.0030], 1), 0.00105, 5, smooth=80)
    # Dessous plein, là où la main porte.
    for t, sk in (("0", "walnut_old"), ("12", "walnut")):
        with k.tier(t):
            k.loft(sk, [((0, -0.0225, -0.1840), 0.0180, 0.0090, 2.6), ((0, -0.0255, -0.2100), 0.0230, 0.0120, 2.6), ((0, -0.0260, -0.2470), 0.0240, 0.0130, 2.6), ((0, -0.0250, -0.2850), 0.0230, 0.0120, 2.6), ((0, -0.0220, -0.3100), 0.0180, 0.0085, 2.6)], 30, 26)


def needles(k):
    """Deux longues aiguilles au-dessus du canon ; elles plongent quand la navette recule."""
    with k.part("Needles", (0, 0.0170, -0.240)):
        for x in (-0.0042, 0.0042):
            k.lathe("steel_new", [(0, 0.0016), (0.004, 0.0018), (0.150, 0.0017), (0.182, 0.0011), (0.196, 0.0002)], (x, 0.0172, -0.140), sides=12)
            k.ring("steel_new", 0.0028, 0.0010, (x, 0.0172, -0.1372), (1, 0, 0), 16, 6)
        k.box("brass", (0.0140, 0.0050, 0.0080), (0, 0.0172, -0.1500), bevel=0.0012)
    for z in (-0.1880, -0.3060):
        k.box("brass", (0.0150, 0.0070, 0.0075), (0, 0.0205, z), bevel=0.0016)


def sights(k):
    # Guidon : un chas d'aiguille.
    k.lathe("brass", [(-0.004, 0.0080), (-0.004, 0.0108), (0.004, 0.0108), (0.004, 0.0080)], (0, 0, -0.3620), caps=False, sides=30)
    k.sweep("steel_new", [(0, 0.0095, -0.3620), (0, 0.0220, -0.3620), (0, SIGHT - 0.0050, -0.3620)], [1.25, 1.0, 0.8], prof=flat(0.0044, 0.0030, 2.4, 10), up=(1, 0, 0))
    a = np.linspace(0, TAU, 26, endpoint=False)
    k.sweep("steel_new", np.stack([0.0024 * np.cos(a), SIGHT + 0.0056 * np.sin(a), 0 * a - 0.3620], 1), 0.00085, 7, closed=True, up=(0, 0, 1))
    k.mark("front", (0, SIGHT, -0.3620))
    k.lathe("brass", [(0, 0.0058), (0, 0.0078), (0.0010, 0.0084), (0.0030, 0.0084), (0.0040, 0.0076), (0.0040, 0.0058), (0.0020, 0.0055), (0, 0.0058)], (0, SIGHT, 0.0300), caps=False, sides=32)
    k.sweep("brass", spline([(0, 0.0260, 0.0300), (0, 0.0320, 0.0295), (0, SIGHT - 0.0075, 0.0282)], 10), 1.0, prof=flat(0.0090, 0.0036, 3, 12), up=(1, 0, 0))
    k.box("brass", (0.0180, 0.0036, 0.0160), (0, 0.0272, 0.0290), bevel=0.0010)
    k.mark("rear", (0, SIGHT, 0.0282))


def lower(k):
    # Poignée de noyer, soie croisée au milieu.
    st = [((0, -0.0340, 0.0240), 0.0270, 0.0400, 3), ((0, -0.0560, 0.0290), 0.0265, 0.0360, 2.6), ((0, -0.0860, 0.0390), 0.0285, 0.0385, 2.5), ((0, -0.1120, 0.0495), 0.0290, 0.0400, 2.6), ((0, -0.1260, 0.0560), 0.0300, 0.0420, 2.8)]
    for t, sk in (("0", "walnut_old"), ("12", "walnut")):
        with k.tier(t):
            g = k.loft(sk, st, 40, 30, up=(0, 0, -1))
            for s in (-1, 1):
                k.engrave(g, "quadrillage", (s * 0.0145, -0.0800, 0.0370), (s, 0, 0), (0, 1, -0.32), (0.034, 0.052), mode="carve", depth=0.0005, reach=0.012, alpha=0.75)
    k.lathe("brass", [(0, 0.0140), (0.0010, 0.0165), (0.0040, 0.0168), (0.0055, 0.0150)], (0, -0.1245, 0.0555), (0, -1, 0.42), 30, squash=(0.88, 1.26))
    k.lathe("brass_bright", [(0, 0.0042), (0.0020, 0.0040), (0.0034, 0.0020), (0.0036, 0.0)], (0, -0.1298, 0.0578), (0, -1, 0.42), 18)
    # Pontet et détente.
    guard = spline([(0, -0.0410, -0.0420), (0, -0.0560, -0.0400), (0, -0.0680, -0.0290), (0, -0.0710, -0.0100), (0, -0.0660, 0.0060), (0, -0.0560, 0.0140)], 34)
    k.sweep("brass", guard, 1.0, prof=flat(0.0085, 0.0028, 3, 12), up=(1, 0, 0), fixed=True)
    with k.part("Trigger", (0, -0.0370, -0.0080)):
        k.sweep("steel_new", spline([(0, -0.0360, -0.0100), (0, -0.0460, -0.0095), (0, -0.0540, -0.0130), (0, -0.0600, -0.0185)], 14), [1, 1, 0.9, 0.6], prof=flat(0.0054, 0.0038, 2.4, 12), up=(1, 0, 0))
    # Puits du chargeur.
    well = k.loft("brass", [((0, -0.0290, -0.0850), 0.0290, 0.0480, 6), ((0, -0.0420, -0.0862), 0.0290, 0.0480, 6), ((0, -0.0490, -0.0870), 0.0310, 0.0510, 6)], 10, 28, up=(0, 0, -1))
    k.cut(well, k.box("brass", (0.0232, 0.016, 0.0400), (0, -0.0480, -0.0866), rot((1, 0, 0), 0.08), 0.002))


def magazine(k):
    """Une vraie corne blonde, bouchée de laiton : on voit les cartouches au travers."""
    path = [(0, -0.0320, -0.0850), (0, -0.0700, -0.0890), (0, -0.1050, -0.1000), (0, -0.1360, -0.1200), (0, -0.1580, -0.1480), (0, -0.1660, -0.1800)]
    size = [(0.0200, 0.0370, 4.0), (0.0215, 0.0365, 3.2), (0.0220, 0.0345, 2.6), (0.0205, 0.0290, 2.3), (0.0165, 0.0215, 2.1), (0.0105, 0.0130, 2.0)]
    P = spline(path, 48)
    with k.part("Mag", (0, -0.0420, -0.0860)):
        k.loft("horn", [(p, *s) for p, s in zip(path, size)], 34, 26, up=(0, 0, -1), caps=False)
        T = np.gradient(P, axis=0)
        for i in range(3, 33, 2):
            d = unit(T[i])
            f = np.cross((1, 0, 0), d)
            side = 0.0032 if (i // 2) % 2 else -0.0032
            q = 1.0 - 0.30 * max(0, i - 20) / 12
            k.lathe("brass_bright", [(-0.0150 * q, 0.0036), (-0.0146 * q, 0.0040), (0.0060 * q, 0.0040), (0.0080 * q, 0.0030), (0.0130 * q, 0.0029), (0.0155 * q, 0.0010)], P[i] + np.array([side * q, 0, 0]), f if f[2] < 0 else -f, 10)
        w = lambda i, j: float(np.interp(i / 47, np.linspace(0, 1, 6), [s[j] for s in size]))
        for i, e in ((2, 4.0), (23, 2.5), (37, 2.2)):
            d = unit(T[i])
            f = np.cross((1, 0, 0), d)
            k.slab("brass", [ellipse(w(i, 0) + 0.0034, w(i, 1) + 0.0034, e, 34), ellipse(w(i, 0) - 0.0004, w(i, 1) - 0.0004, e, 34)], 0.0060 if i != 23 else 0.0042, P[i], (1, 0, 0), f, 0.0011, 3)
        d = unit(T[-1])
        k.lathe("brass_bright", [(-0.0110, 0.0068), (-0.0100, 0.0080), (-0.0040, 0.0076), (-0.0030, 0.0062), (0.0, 0.0058), (0.0030, 0.0066), (0.0075, 0.0058), (0.0110, 0.0030), (0.0135, 0.0022), (0.0150, 0.0026), (0.0165, 0.0020), (0.0170, 0.0)], P[-1], d, 26)
        # Liseré gravé le long du dos.
        N = np.stack([0 * T[:, 0], -T[:, 2], T[:, 1]], 1) / np.linalg.norm(T, axis=1)[:, None]
        for s in (-1, 1):
            Q = np.array([P[i] + N[i] * s * (w(i, 1) / 2 + 0.0002) for i in range(3, 36)])
            k.sweep("brass", Q, [1, 1, 0.8, 0.5], prof=flat(0.0050, 0.0016, 2.6, 10), up=(1, 0, 0), fixed=True)
        with k.tier("0"):
            ob = k.helix("cord_tar", lambda z: ((0, 0), w(29, 0) / 2, w(29, 1) / 2), 0.0, 0.010, 7, 0.0009, seg=28)
            d = unit(T[29])
            f0 = unit(np.cross((1, 0, 0), d))
            k.move(ob, P[29], np.stack([(1, 0, 0), f0, np.cross((1, 0, 0), f0)], 1))


def stock(k):
    """Crosse en harpe : deux arcs de frêne, la soie tendue entre eux."""
    up = spline([(0, 0.0020, 0.0480), (0, 0.0060, 0.0800), (0, 0.0020, 0.1500), (0, -0.0080, 0.2050), (0, -0.0120, 0.2320)], 46)
    lo = spline([(0, -0.1180, 0.0600), (0, -0.1330, 0.0860), (0, -0.1310, 0.1300), (0, -0.1200, 0.1850), (0, -0.1130, 0.2300)], 46)
    butt = spline([(0, 0.0000, 0.2370), (0, -0.0280, 0.2330), (0, -0.0620, 0.2320), (0, -0.0960, 0.2350), (0, -0.1240, 0.2430)], 34)
    for t, sk in (("0", "walnut_old"), ("12", "walnut")):
        with k.tier(t):
            k.sweep(sk, up, [1.1, 0.95, 0.85, 0.9, 1.05], prof=flat(0.0200, 0.0150, 2.6, 18), up=(1, 0, 0), smooth=60)
            k.sweep(sk, lo, [1.1, 0.9, 0.8, 0.85, 1.05], prof=flat(0.0180, 0.0140, 2.6, 18), up=(1, 0, 0), smooth=60)
            k.sweep(sk, butt, [0.7, 1.0, 1.05, 1.0, 0.75], prof=flat(0.0300, 0.0150, 2.8, 20), up=(1, 0, 0), smooth=60)
    k.sweep("brass", butt[3:-3] + np.array([0, 0, 0.0072]), [0.8, 1, 1, 1, 0.8], prof=flat(0.0260, 0.0030, 3, 14), up=(1, 0, 0), smooth=60)
    for P, at, w, h in ((up, 3, 0.0236, 0.0186), (lo, 3, 0.0214, 0.0176), (up, 40, 0.0214, 0.0168), (lo, 40, 0.0200, 0.0158)):
        d = unit(P[at + 1] - P[at - 1])
        v = np.cross(d, (1, 0, 0))
        k.slab("brass", [ellipse(w, h, 2.6, 28), ellipse(w - 0.0030, h - 0.0030, 2.6, 28)], 0.0070, P[at], (1, 0, 0), v, 0.0010)
    # Fils tendus, comme une chaîne sur le métier.
    held = dict(k.cur)
    for i in range(9):
        u = 17 + i * 2.7
        a, b = up[int(u)], lo[int(u)]
        k.cur["tiers"] = "012" if i in (0, 2, 5, 8) else "12"
        k.sweep("silk", [a + (0, -0.004, 0), (a + b) / 2, b + (0, 0.004, 0)], 0.00095, 6)
        if i == 3:
            # Un fil cassé frise encore à son nœud.
            k.cur["tiers"] = "0"
            t = np.linspace(0, 1, 40)
            k.sweep("silk", a + np.stack([0.006 * np.sin(t * 13) * t, -0.004 - 0.052 * t + 0.004 * np.sin(t * 11), 0.010 * t + 0.006 * np.cos(t * 13) * t], 1), 0.0009, 6)
            k.cur["tiers"] = "12"
        for q in (a, b):
            d = unit(up[int(u) + 1] - up[int(u) - 1]) if q is a else unit(lo[int(u) + 1] - lo[int(u) - 1])
            rx, ry = (0.0098, 0.0076) if q is a else (0.0088, 0.0070)
            n = np.cross(d, (1, 0, 0))
            t = np.linspace(0, TAU, 18, endpoint=False)
            k.sweep("silk", q + np.outer(np.cos(t) * rx, (1, 0, 0)) + np.outer(np.sin(t) * ry, n), 0.0010, 5, closed=True, up=d)
    k.cur = held
    with k.tier("0"):
        k.helix("cord_tar", lambda z: ((0, np.interp(z, [0.08, 0.15], [0.0100, 0.0040])), 0.0096, 0.0072), 0.0920, 0.1060, 9, 0.0009, seg=24)
    with k.tier("2"):
        # Membrane de Vouivre tendue derrière les fils, nervures comprises.
        n, m = 26, 9
        V, F = [], []
        for i in range(n):
            u = 16 + i * 25.0 / (n - 1)
            a, b = up[int(u)] * (1 - u % 1) + up[min(int(u) + 1, 45)] * (u % 1), lo[int(u)] * (1 - u % 1) + lo[min(int(u) + 1, 45)] * (u % 1)
            for j in range(m):
                q = j / (m - 1)
                V.append(a + (b - a) * q + np.array([0.0016 * math.sin(q * math.pi) * math.sin(i * 1.25), 0, 0]))
        for i in range(n - 1):
            for j in range(m - 1):
                F.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j))
        ob = k.add("membrane", V, F, 80, weld=False)
        ob["kind"] = "leaf"


def crest(k):
    """Trophée : deux nageoires de Vouivre couchées le long du bâti, arêtes d'os et membrane lilas."""
    with k.tier("2"):
        for s in (-1, 1):
            z = np.linspace(0.0160, -0.1120, 7)
            root = np.stack([0 * z + s * 0.0148, np.interp(z, [-0.112, -0.05, 0.016], [0.0225, 0.0290, 0.0300]), z], 1)
            size = np.interp(z, [-0.112, -0.060, 0.016], [0.0120, 0.0230, 0.0300])
            lean = unit((s * 0.86, 0.36, 0.62))
            V, F = [], []
            n, m = 49, 5
            for i in range(n):
                u = i / (n - 1) * 6
                at = np.array([np.interp(u, range(7), root[:, c]) for c in range(3)])
                l = float(np.interp(u, range(7), size)) * (1.0 - 0.24 * math.sin(math.pi * (u % 1.0)))
                for j in range(m):
                    q = j / (m - 1)
                    V.append(at + lean * l * q + np.array([0, 0.0030 * math.sin(q * 1.9) - 0.0012 * math.sin(math.pi * (u % 1.0)) * q, 0]))
            for i in range(n - 1):
                for j in range(m - 1):
                    F.append((i * m + j, i * m + j + 1, (i + 1) * m + j + 1, (i + 1) * m + j))
            ob = k.add("membrane", V, F, 80, weld=False)
            ob["kind"] = "leaf"
            for a, l in zip(root, size):
                q = np.linspace(-0.04, 1.10, 8)[:, None]
                k.sweep("ivory", a + lean * l * q + np.concatenate([0 * q, 0.0030 * np.sin(q * 1.9), 0 * q], 1), [1.25, 1.1, 0.9, 0.7, 0.35], prof=ellipse(0.0021, 0.0021, 2, 8))
            k.sweep("brass_bright", root + np.array([s * 0.0004, -0.0002, 0]), 0.0013, 8)


def spool(k):
    """La grande bobine du flanc : elle tourne d'un cran à chaque coup."""
    c = np.array([-0.0160, 0.0060, -0.1300 + 0.0060])
    c = np.array([-0.0165, -0.0170, -0.1220])
    with k.part("Spool", c):
        d = (-1, 0, 0)
        k.lathe("brass", [(0, 0.0165), (0.0016, 0.0165), (0.0020, 0.0070), (0.0090, 0.0070), (0.0094, 0.0165), (0.0110, 0.0165), (0.0116, 0.0150), (0.0112, 0.0060), (0.0126, 0.0045), (0.0134, 0.0)], c, d, 40)
        for a in np.linspace(0, TAU, 5, endpoint=False):
            k.lathe("steel_dark", [(0, 0.0027), (0.0004, 0.0027), (0.0005, 0.0)], c + (-0.01125, 0.0110 * math.cos(a), 0.0110 * math.sin(a)), d, 12)
        x = np.linspace(0.0026, 0.0088, 7)
        for lay, r in ((0, 0.0110), (1, 0.0126)):
            for q in x[lay % 2:]:
                k.ring("silk", r, 0.00115, c + (-q, 0, 0), d, 34, 5)
    # Le fil part vers l'avant, passe deux pitons et rejoint les aiguilles.
    P = spline([c + (-0.0058, 0.0128, -0.004), (-0.0205, 0.0040, -0.1480), (-0.0190, 0.0110, -0.1700), (-0.0120, 0.0230, -0.1880), (-0.0042, 0.0200, -0.1980)], 30)
    k.sweep("silk", P, 0.0007, 5)
    for p in ((-0.0200, 0.0052, -0.1520),):
        k.ring("brass_bright", 0.0018, 0.0006, p, (0, 0, 1), 12, 5)


def charm(k):
    """Dé à coudre et pompon de soie."""
    a = np.array([-0.0245, -0.0010, -0.3060])
    k.ring("brass", 0.0034, 0.0008, a + (0.0012, 0.0008, 0), (0, 0, 1), 16, 6)
    with k.part("Charm", a, texel=1.3):
        k.rope("silk", [a, a + (0.0003, -0.008, 0.0002), a + (-0.0002, -0.016, 0)], 0.0009, 14, 0.005)
        b = a + (0, -0.0160, 0)
        th = k.lathe("silver", [(0.0, 0.0), (0.0004, 0.0042), (0.0016, 0.0058), (0.0040, 0.0066), (0.0150, 0.0082), (0.0158, 0.0090), (0.0172, 0.0090), (0.0174, 0.0080), (0.0100, 0.0066)], b, (0, -1, 0), 26, caps=False)
        for i in range(4):
            for j in range(13):
                q = TAU * (j + 0.5 * (i % 2)) / 13
                r = 0.0068 + i * 0.00036
                n = np.array([math.cos(q), 0, math.sin(q)])
                k.lathe("steel_dark", [(0, 0.0008), (0.0002, 0.0)], b + n * (r + 0.0002) + (0, -0.0052 - i * 0.0024, 0), n, 6)
        for i in range(22):
            q = i * 2.4
            r = 0.0062 * math.sqrt((i + 0.5) / 22)
            s = np.array([r * math.cos(q), 0, r * math.sin(q)])
            k.sweep("silk", [b + (0, -0.013, 0) + s * 0.7, b + (0, -0.024, 0) + s, b + (0, -0.0345 - 0.002 * math.sin(i * 5), 0) + s * 1.35], [1, 1, 0.7], prof=ellipse(0.0016, 0.0016, 2, 4))


def build(k):
    k.touch = [((0, -0.024, -0.245), 0.05), ((0, -0.080, 0.036), 0.045), ((-0.02, 0.009, -0.048), 0.015)]
    frame(k)
    shuttle(k)
    barrel(k)
    needles(k)
    sights(k)
    lower(k)
    magazine(k)
    stock(k)
    crest(k)
    spool(k)
    charm(k)
    k.mark("muzzle", (0, 0, -0.4130))
    k.mark("port", (0.0135, 0.010, -0.050), look=(1, 0.4, 0))
