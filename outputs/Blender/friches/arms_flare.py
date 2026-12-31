"""CINDER, « Flare cannon » : gueule de fonderie portative.

Une gueule de cuivre rouge à lèvre de bronze, un foyer grillagé où dort une braise, un barillet de quatre fusées, et pour
crosse le soufflet qui ranime le feu. La main gauche porte l'arme par une anse de bois, loin du métal chaud.
Repère : âme du canon en y = 0.
"""
import math

import numpy as np

from arms_kit import TAU, circle, ellipse, flat, rot, rounded, spline, unit

WHO = "cinder"
SIGHT = 0.0740
DRUM = np.array([0.0, -0.0240, -0.0560])
POSE = {"hip": [0.112, -0.135, -0.36], "turn": [0.012, 0.10, -0.06]}
HOLDS = {
    "fore": {"hand": "L", "part": "Body", "fingers": (0.55, 0.30, -0.78), "palm": (0.80, 0.42, 0.42), "at": (-0.0720, -0.0560, -0.2180), "thumb": (-0.0560, -0.0360, -0.2500)},
    "grip": {"hand": "R", "part": "Body", "fingers": (-0.16, -0.32, -0.93), "palm": (-0.96, 0.10, 0.14), "at": (0.0150, -0.0860, 0.0560), "thumb": (-0.0170, -0.0560, 0.0200),
             "tips": {"index": (0.0, -0.0680, -0.0020)}, "solid": ["Body", "Trigger", "Board"]},
    "drum": {"hand": "L", "part": "Loader", "fingers": (0.55, 0.20, -0.81), "palm": (0.70, 0.10, 0.70), "at": (-0.0080, -0.0300, 0.0360), "thumb": (-0.0160, -0.0060, 0.0180), "press": False,
             "free": {"index": (0.62, 0.80, 0.45, 0.05), "middle": (0.70, 0.85, 0.45, 0.0), "ring": (0.80, 0.90, 0.45, 0.0), "pinky": (0.95, 0.95, 0.45, 0.0)}},
}


def mouth(k):
    """Gueule de cuivre : corps martelé, frettes, lèvre de bronze."""
    prof = [(0.0, 0.0300), (0.004, 0.0318), (0.020, 0.0312), (0.060, 0.0305), (0.095, 0.0312), (0.120, 0.0345), (0.142, 0.0405), (0.155, 0.0452), (0.160, 0.0462)]
    z0 = -0.1700
    for t, s in (("0", "redcopper_old"), ("12", "redcopper")):
        with k.tier(t):
            ob = k.lathe(s, prof, (0, 0, z0), caps=False, sides=56)
            if t != "0":
                for n in ((0, 1, 0), (-1, 0.2, 0), (1, 0.2, 0)):
                    k.engrave(ob, "rinceau_long", (np.array(n) * 0.03) + (0, 0, z0 - 0.052), n, np.cross((0, 0, 1), n), (0.086, 0.034), mode="engrave", depth=0.0004, reach=0.04)
    k.lathe("bronze", [(0.153, 0.0440), (0.154, 0.0478), (0.157, 0.0500), (0.161, 0.0506), (0.166, 0.0500), (0.170, 0.0478), (0.171, 0.0450), (0.168, 0.0410), (0.150, 0.0330), (0.110, 0.0270), (0.030, 0.0250)], (0, 0, z0), caps=False, sides=60)
    with k.tier("12"):
        k.pearls("bronze", 0.0500, 0.0016, (0, 0, z0 - 0.1550), count=44)
    with k.tier("0"):
        # Gueule fendue un jour de grand feu : tôle rivetée par-dessus.
        k.sheet("steel_rust", lambda z: float(np.interp(-z, [0.120, 0.142, 0.155], [0.0347, 0.0407, 0.0454])), 1.15, 2.65, -0.1500, -0.1215, (0, 0, z0), 0.0012, rows=2)
    # Âme noircie, lueur au fond.
    k.lathe("soot", [(0.1100, 0.0268), (0.0300, 0.0246), (0.0120, 0.0240)], (0, 0, z0), caps=False, sides=40)
    k.lathe("embers", [(0.0140, 0.0), (0.0140, 0.0238)], (0, 0, z0), caps=False, sides=30)
    for z, r, w in ((-0.1760, 0.0316, 0.0100), (-0.2380, 0.0304, 0.0080), (-0.2820, 0.0332, 0.0070)):
        k.lathe("bronze", [(-w / 2, r - 0.0010), (-w / 2, r + 0.0022), (-w / 2 + 0.0012, r + 0.0032), (w / 2 - 0.0012, r + 0.0032), (w / 2, r + 0.0022), (w / 2, r - 0.0010)], (0, 0, z), caps=False, sides=52)
        for i in range(10):
            a = TAU * (i + 0.5) / 10
            n = np.array([math.cos(a), math.sin(a), 0])
            k.screw("copper", n * (r + 0.0030) + (0, 0, z), n, 0.0018, "rivet")
    # Frise de flammes émaillée derrière la lèvre.
    for t, s, wear in (("0", "ember_old", 0), ("12", "ember_new", 0)):
        with k.tier(t):
            ob = k.lathe(s, [(0.0980, 0.0312), (0.0984, 0.0326), (0.1100, 0.0344), (0.1180, 0.0360), (0.1184, 0.0346)], (0, 0, z0), caps=False, sides=52)
            for i in range(6):
                a = TAU * i / 6 + 0.52
                n = np.array([math.cos(a), math.sin(a), 0])
                k.engrave(ob, "frise_flamme", n * 0.035 + (0, 0, z0 - 0.1082), n, (0, 0, -1), (0.0400, 0.0190), mode="gold", reach=0.02)
    # Chaleur : manchon de cuir lacé à mi-gueule.
    for t, s in (("0", "leather_dark"), ("1", "leather_dark"), ("2", "leather_ember")):
        with k.tier(t):
            k.band(s, lambda z: ((0, 0), 0.0305, 0.0305), -0.2080, 0.0440, 0.0022, seg=60, bulge=0.05, seed=2)
    q = []
    for i in range(9):
        a = 0.55 + (0.10 if i % 2 else -0.10)
        q.append((0.0338 * math.sin(-a), 0.0338 * math.cos(a), -0.1900 - i * 0.0045))
    k.sweep("cord", spline(q, 70), 0.0010, 6)
    for s in (-0.10, 0.10):
        k.stitches("cord", [(-0.0336 * math.sin(0.55 + s * 1.7), 0.0336 * math.cos(0.55 + s * 1.7), z) for z in np.linspace(-0.189, -0.227, 12)], 0.0040, 0.0006, normal=(-0.5, 0.85, 0))


def firebox(k):
    """Le foyer : cage de fonte ajourée, braise dedans."""
    z0, z1 = -0.1120, -0.1690
    k.ball("embers", 0.0262, (0, 0, (z0 + z1) / 2), (1.0, 1.0, 1.06), 22)
    for z in (z0, z1):
        k.lathe("castiron", [(-0.0035, 0.0235), (-0.0035, 0.0330), (-0.0022, 0.0345), (0.0022, 0.0345), (0.0035, 0.0330), (0.0035, 0.0235)], (0, 0, z), caps=False, sides=44)
    n = 12
    for i in range(n):
        a = TAU * (i + 0.5) / n
        q = np.array([math.cos(a), math.sin(a), 0])
        P = [q * 0.0312 + (0, 0, z0 - 0.002), q * 0.0340 + (0, 0, (z0 * 0.7 + z1 * 0.3)), q * 0.0340 + (0, 0, (z0 * 0.3 + z1 * 0.7)), q * 0.0312 + (0, 0, z1 + 0.002)]
        k.sweep("castiron", spline(P, 12), [1.25, 0.85, 0.85, 1.25], prof=ellipse(0.0058, 0.0044, 3, 8), up=q, smooth=50)
    k.lathe("castiron", [(-0.0018, 0.0330), (-0.0018, 0.0362), (0.0018, 0.0362), (0.0018, 0.0330)], (0, 0, (z0 + z1) / 2), caps=False, sides=44)
    # Cheminée : trois ouïes de bronze sur le dessus.
    for i in range(3):
        k.lathe("bronze", [(0.0330, 0.0052), (0.0385, 0.0052), (0.0400, 0.0066), (0.0430, 0.0066), (0.0436, 0.0048), (0.0400, 0.0036)], (0.0, 0, z0 - 0.0140 - i * 0.0150), (0, 1, 0), 18, caps=False)


def drum(k):
    c = DRUM
    L = 0.0780
    with k.part("Drum", c):
        o = c + (0, 0, L / 2)
        outer = 0.0455
        R = 0.0262
        out = []
        for i in range(160):
            a = TAU * i / 160
            f = abs(math.sin(2 * a))                       # quatre cannelures entre les chambres
            out.append(((outer - 0.0085 * f ** 6) * math.cos(a), (outer - 0.0085 * f ** 6) * math.sin(a)))
        holes = [circle(0.0166, 28, (R * math.cos(TAU * i / 4), R * math.sin(TAU * i / 4))) for i in range(4)]
        for t, s in (("0", "bronze"), ("12", "bronze")):
            pass
        k.slab("bronze", [out] + holes, L * 0.20, c + (0, 0, L * 0.40), (1, 0, 0), (0, 1, 0), 0.0012, 2)
        k.slab("bronze", [out] + holes, L * 0.14, c + (0, 0, -L * 0.43), (1, 0, 0), (0, 1, 0), 0.0012, 2)
        inn = [(x * 0.93, y * 0.93) for x, y in out]
        ob = k.slab("redcopper", [inn] + holes, L * 0.70, c + (0, 0, -L * 0.03), (1, 0, 0), (0, 1, 0), 0.0008, 2)
        for i in range(4):
            a = TAU * i / 4
            n = np.array([math.cos(a), math.sin(a), 0])
            k.engrave(ob, "rinceau_nu", c + n * 0.043 + (0, 0, -L * 0.03), n, (0, 0, -1), (0.0300, 0.0360), mode="engrave", depth=0.0004, reach=0.012)
        # Crans du barillet.
        for i in range(4):
            a = TAU * (i + 0.5) / 4
            n = np.array([math.cos(a), math.sin(a), 0])
            k.box("steel_dark", (0.0070, 0.0030, 0.0090), c + n * 0.0372 + (0, 0, L * 0.34), np.stack([(-n[1], n[0], 0), n, (0, 0, 1)], 1), 0.0006)
        k.lathe("steel_dark", [(-0.0470, 0.0080), (0.0440, 0.0080), (0.0450, 0.0070)], c, (0, 0, 1), 20)
    with k.part("Flares", c):
        for i in range(4):
            a = TAU * i / 4
            p = c + np.array([R * math.cos(a), R * math.sin(a), 0])
            back = L / 2
            k.lathe("brass", [(-0.0480, 0.0158), (0.0010, 0.0158), (0.0014, 0.0176), (0.0036, 0.0176), (0.0042, 0.0166), (0.0040, 0.0070), (0.0030, 0.0060), (0.0030, 0.0)], p + (0, 0, back), (0, 0, 1), 28)
            k.lathe("copper", [(0.0030, 0.0056), (0.0040, 0.0050), (0.0042, 0.0)], p + (0, 0, back), (0, 0, 1), 16)
            k.lathe("wax", [(0.0, 0.0154), (0.0060, 0.0152), (0.0110, 0.0110), (0.0125, 0.0)], p + (0, 0, -L / 2 + 0.0060), (0, 0, -1), 24)
    # Anneau de chargement : il porte quatre fusées d'un coup.
    with k.part("Loader", c + (0, 0, L / 2 + 0.0060)):
        q = c + (0, 0, L / 2 + 0.0085)
        k.slab("steel_dark", [circle(0.0410, 40), circle(0.0310, 40)], 0.0045, q, (1, 0, 0), (0, 1, 0), 0.0008)
        for i in range(4):
            a = TAU * i / 4
            k.ring("steel_dark", 0.0186, 0.0024, q + (R * math.cos(a), R * math.sin(a), 0), (0, 0, 1), 26, 8)
        k.lathe("walnut", [(0, 0.0110), (0.0040, 0.0120), (0.0120, 0.0100), (0.0200, 0.0110), (0.0280, 0.0140), (0.0340, 0.0120), (0.0360, 0.0)], q, (0, 0, 1), 24)


def frame(k):
    # Berceau : deux joues de bronze reliées dessus et dessous, le barillet tourne entre elles.
    for s, o in ((1, (0, 0, -0.1035)), (-1, (0, 0, -0.0045))):
        ring = rounded([(-0.0300, 0.0320, 0.02), (0.0300, 0.0320, 0.02), (0.0430, 0.0040, 0.03), (0.0420, -0.0400, 0.03), (0.0200, -0.0700, 0.02), (-0.0200, -0.0700, 0.02), (-0.0420, -0.0400, 0.03), (-0.0430, 0.0040, 0.03)], n=8)
        ob = k.slab("castiron", [ring], 0.0100, o, (1, 0, 0), (0, 1, 0), 0.0020, 3)
        if s < 0:
            for t, sk in (("0", "bronze"), ("12", "bronze")):
                pass
    # Pont supérieur, ajouré, qui porte la mire.
    top = rounded([(-0.0120, 0.0330, 0.004), (0.1220, 0.0330, 0.006), (0.1220, 0.0400, 0.004), (0.0900, 0.0440, 0.02), (0.0200, 0.0440, 0.02), (-0.0120, 0.0520, 0.010)], n=6)
    k.slab("bronze", [np.array(top) * (1, 1)], 0.0170, (0, -0.0040, 0), (0, 0, -1), (0, 1, 0), 0.0022, 3)
    # Semelle basse.
    k.loft("bronze", [((0, -0.0715, 0.0050), 0.0260, 0.0100, 5), ((0, -0.0745, -0.0400), 0.0220, 0.0090, 5), ((0, -0.0715, -0.1060), 0.0240, 0.0100, 5)], 14, 22)
    for z in (-0.0045, -0.1035):
        for s in (-1, 1):
            k.screw("steel_dark", (s * 0.0330, 0.0120, z + (0.0050 if z > -0.05 else -0.0050)), (0, 0, 1 if z > -0.05 else -1), 0.0036)
            k.screw("steel_dark", (s * 0.0280, -0.0500, z + (0.0050 if z > -0.05 else -0.0050)), (0, 0, 1 if z > -0.05 else -1), 0.0036)
    # Plaque arrière gravée, buse du soufflet.
    pl = k.slab("bronze", [rounded([(-0.0250, 0.0270, 0.012), (0.0250, 0.0270, 0.012), (0.0300, -0.0040, 0.016), (0.0180, -0.0360, 0.012), (-0.0180, -0.0360, 0.012), (-0.0300, -0.0040, 0.016)], n=7)], 0.0070, (0, 0, 0.0020), (1, 0, 0), (0, 1, 0), 0.0016, 3)
    k.engrave(pl, "rinceau", (0, -0.0030, 0.0056), (0, 0, 1), (0, 1, 0), (0.0520, 0.0520), mode="gold")
    k.lathe("redcopper", [(0.0, 0.0140), (0.0100, 0.0125), (0.0300, 0.0100), (0.0420, 0.0105), (0.0440, 0.0130), (0.0500, 0.0130)], (0, 0.0060, 0.0050), (0, 0.10, 1), 26, caps=False)
    for q, r in ((0.0120, 0.0122), (0.0360, 0.0102)):
        k.ring("bronze", r + 0.0004, 0.0016, np.array((0, 0.0060, 0.0050)) + unit((0, 0.10, 1)) * q, (0, 0.10, 1), 28, 8)
    # Tuyau de cuivre : du soufflet au foyer, par le flanc gauche.
    P = spline([(-0.0100, 0.0080, 0.0230), (-0.0300, 0.0180, 0.0200), (-0.0440, 0.0230, -0.0050), (-0.0480, 0.0230, -0.0550), (-0.0460, 0.0210, -0.1020), (-0.0400, 0.0150, -0.1300), (-0.0320, 0.0090, -0.1420)], 60)
    k.sweep("redcopper", P, 0.0042, 14, smooth=80)
    with k.tier("0"):
        i = 39
        d = unit(P[i + 1] - P[i - 1])
        ob = k.helix("cord_tar", lambda z: ((0, 0), 0.0044, 0.0044), -0.0110, 0.0110, 10, 0.0011, seg=18)
        s = unit(np.cross((0, 1, 0), d))
        k.move(ob, P[i], np.stack([s, np.cross(d, s), d], 1))
    for i in (3, 20, 39, 56):
        d = unit(P[i + 1] - P[i - 1])
        with k.tier("12" if i == 39 else "012"):
            k.lathe("bronze", [(-0.0040, 0.0042), (-0.0040, 0.0060), (-0.0025, 0.0066), (0.0025, 0.0066), (0.0040, 0.0060), (0.0040, 0.0042)], P[i], d, 6 if i in (3, 56) else 20, caps=False, smooth=25)


def handle(k):
    """Anse : deux bras de fer forgé, poignée de frêne tournée."""
    a, b = np.array((-0.0560, -0.0500, -0.1560)), np.array((-0.0560, -0.0500, -0.2800))
    for z, e in ((-0.1760, a), (-0.2820, b)):
        s = 1 if z > -0.2 else -1
        P = spline([(-0.0240, -0.0190, z), (-0.0370, -0.0300, z), (-0.0520, -0.0420, z + s * 0.004), e + (0, 0, s * 0.004), e + (-0.0060, -0.0060, s * 0.006), e + (-0.0100, -0.0020, s * 0.005)], 30)
        k.sweep("castiron", P, [1.3, 1.0, 0.9, 1.0, 0.8, 0.3], prof=ellipse(0.0098, 0.0060, 3, 12), up=(0, 0, 1), smooth=60)
        k.screw("steel_dark", (-0.0250, -0.0140, z), unit((-0.8, -0.6, 0)), 0.0032)
    L = abs(a[2] - b[2])
    prof = [(0, 0.0070), (0.0020, 0.0105), (0.0080, 0.0112), (0.0100, 0.0092), (0.0160, 0.0104), (L * 0.30, 0.0134), (L * 0.52, 0.0144), (L * 0.74, 0.0134), (L - 0.0160, 0.0104), (L - 0.0100, 0.0092), (L - 0.0080, 0.0112), (L - 0.0020, 0.0105), (L, 0.0070)]
    for t, s in (("0", "ash_old"), ("12", "ash")):
        with k.tier(t):
            k.lathe(s, prof, a, (0, 0, -1), 30)
    for q in (0.0055, L - 0.0055):
        k.lathe("bronze", [(-0.0030, 0.0100), (-0.0030, 0.0122), (-0.0015, 0.0130), (0.0015, 0.0130), (0.0030, 0.0122), (0.0030, 0.0100)], a + (0, 0, -q), (0, 0, -1), 28, caps=False)
    with k.tier("0"):
        ob = k.helix("cord_tar", lambda z: ((0, 0), 0.0132, 0.0132), -0.0070, 0.0070, 9, 0.0011, seg=24)
        k.move(ob, a + (0, 0, -L * 0.30))


def pear(z0, z1, w, n=44, bite=0.0):
    """Contour d'une planche de soufflet : pointe devant, large derrière."""
    t = np.linspace(0, 1, n)
    x = w * (0.20 + 0.80 * np.sin(np.clip(t * 1.10, 0, 1) * math.pi / 2) ** 1.7) * np.sqrt(np.clip(1 - np.clip((t - 0.80) / 0.20, 0, 1) ** 2 * 0.95, 0, 1))
    z = z0 + (z1 - z0) * t
    R = np.stack([x, z], 1)
    return np.concatenate([R, R[::-1] * (-1, 1)])


def bellows(k):
    z0, z1 = 0.0480, 0.2500
    y0 = -0.0060
    # Planche du bas : fixe. Celle du haut bat autour de la charnière.
    O = pear(z0, z1, 0.0470)
    for t, s in (("0", "ash_old"), ("12", "ash")):
        with k.tier(t):
            ob = k.slab(s, [O], 0.0100, (0, y0 - 0.0060, 0), (1, 0, 0), (0, 0, 1), 0.0026, 3)
            k.engrave(ob, "rinceau", (0, y0 - 0.0110, 0.1750), (0, -1, 0), (0, 0, -1), (0.0600, 0.0600), mode="carve", depth=0.0005)
    H = 0.0300                       # écartement au talon
    slope = math.atan2(H, z1 - z0)
    with k.part("Board", (0, y0 + 0.0050, z0)):
        R = rot((1, 0, 0), -slope)
        for t, s in (("0", "ash_old"), ("12", "ash")):
            with k.tier(t):
                ob = k.slab(s, [O - (0, z0)], 0.0100, (0, 0.0050, 0), (1, 0, 0), (0, 0, 1), 0.0026, 3)
                k.move(ob, (0, y0 + 0.0050, z0), R)
                n = R @ np.array([0, 1.0, 0])
                k.engrave(ob, "frise_flamme" if t == "0" else "rinceau", np.array((0, y0 + 0.0050, z0)) + R @ np.array([0, 0.010, 0.128]), n, R @ np.array([0, 0, -1.0]), (0.0700, 0.0350) if t == "0" else (0.0660, 0.0660), mode="carve" if t == "0" else "gold", depth=0.0007)
        E = O - (0, z0)
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))])
        for s in np.arange(0.012, L[-1] - 0.004, 0.0125):
            x, z = np.interp(s, L, E[:, 0]), np.interp(s, L, E[:, 1])
            p = np.array([x * 0.90, 0.0100, z * 0.985 + 0.002])
            with k.tier("12" if int(s * 1000) % 5 in (1, 2) else "012"):
                k.screw("brass_bright", np.array((0, y0 + 0.0050, z0)) + R @ p, R @ np.array([0, 1.0, 0]), 0.0024, "rivet")
        # Poignée du soufflet : un anneau de bronze au talon.
        q = np.array((0, y0 + 0.0050, z0)) + R @ np.array([0, 0.0050, z1 - z0 + 0.0090])
        k.ring("bronze", 0.0105, 0.0024, q, (0, 1, 0), 30, 9)
    # Plis de cuir : trois soufflets, mis à l'échelle quand la planche bat.
    with k.part("Pleats", (0, y0, z0)):
        rows = 13
        O2 = O * (0.985, 1) + (0, 0)
        m = len(O2)
        V, F = [], []
        for t, s in (("0", "leather_dark"), ("1", "leather_red"), ("2", "leather_red")):
            pass
        c = np.array([0, 0.16])
        for j in range(rows):
            q = j / (rows - 1)
            fold = 0.0060 * (0.5 - 0.5 * math.cos(q * TAU * 3)) - 0.0050
            for x, z in O2:
                h = (z - z0) / (z1 - z0) * H + 0.0010
                n = unit(np.array([x, (z - c[1]) * 0.8]))
                w = min(1.0, max(0.0, (z - z0) / 0.03))
                V.append((x + n[0] * fold * w, y0 - 0.0010 + (h + 0.0050) * q, z + n[1] * fold * w * 0.6))
        for j in range(rows - 1):
            for i in range(m):
                F.append((j * m + i, j * m + (i + 1) % m, (j + 1) * m + (i + 1) % m, (j + 1) * m + i))
        for t, s in (("0", "leather_dark"), ("12", "leather_red")):
            with k.tier(t):
                k.add(s, np.array(V), F, 34, weld=False)
    # Bride de bronze à la charnière.
    k.slab("bronze", [rounded([(-0.0150, -0.0160, 0.004), (0.0150, -0.0160, 0.004), (0.0150, 0.0130, 0.004), (-0.0150, 0.0130, 0.004)], n=5)], 0.0120, (0, y0, z0 + 0.0020), (1, 0, 0), (0, 1, 0), 0.0020, 3)
    for s in (-1, 1):
        k.screw("steel_dark", (s * 0.0150, y0, z0 + 0.0020), (s, 0, 0), 0.0036)
    # Crosse de bronze sous le talon.
    P = spline([(0, y0 - 0.0130, 0.2150), (0, y0 - 0.0230, 0.2420), (0, y0 - 0.0100, 0.2620), (0, y0 + 0.0160, 0.2660)], 20)
    k.sweep("bronze", P, [0.6, 1.0, 1.0, 0.7], prof=flat(0.0500, 0.0060, 3, 16), up=(1, 0, 0), smooth=60)


def lower(k):
    st = [((0, -0.0480, 0.0160), 0.0280, 0.0380, 3), ((0, -0.0700, 0.0230), 0.0280, 0.0360, 2.6), ((0, -0.1000, 0.0330), 0.0305, 0.0390, 2.5), ((0, -0.1260, 0.0430), 0.0310, 0.0410, 2.6), ((0, -0.1400, 0.0490), 0.0320, 0.0430, 2.8)]
    for t, sk in (("0", "ash_old"), ("12", "ash_dark")):
        with k.tier(t):
            g = k.loft(sk, st, 40, 30, up=(0, 0, -1))
            for s in (-1, 1):
                k.engrave(g, "quadrillage", (s * 0.0155, -0.0930, 0.0310), (s, 0, 0), (0, 1, -0.32), (0.034, 0.054), mode="carve", depth=0.0005, reach=0.012, alpha=0.75)
    k.loft("bronze", [((0, -0.0400, 0.0080), 0.0300, 0.0420, 4), ((0, -0.0520, 0.0150), 0.0310, 0.0420, 3.4), ((0, -0.0560, 0.0170), 0.0290, 0.0390, 3.2)], 10, 28, up=(0, 0, -1))
    k.lathe("bronze", [(0, 0.0140), (0.0010, 0.0172), (0.0045, 0.0176), (0.0062, 0.0156)], (0, -0.1385, 0.0485), (0, -1, 0.42), 30, squash=(0.88, 1.24))
    k.lathe("castiron", [(0, 0.0060), (0.0040, 0.0058), (0.0056, 0.0030), (0.0060, 0)], (0, -0.1440, 0.0510), (0, -1, 0.42), 20)
    guard = spline([(0, -0.0760, -0.0400), (0, -0.0880, -0.0370), (0, -0.0980, -0.0260), (0, -0.1010, -0.0080), (0, -0.0960, 0.0060), (0, -0.0860, 0.0140)], 34)
    k.sweep("bronze", guard, 1.0, prof=flat(0.0100, 0.0034, 3, 12), up=(1, 0, 0), fixed=True)
    with k.part("Trigger", (0, -0.0560, 0.0010)):
        k.sweep("steel_dark", spline([(0, -0.0560, 0.0000), (0, -0.0700, 0.0000), (0, -0.0800, -0.0035), (0, -0.0880, -0.0100)], 14), [1.0, 1.0, 0.9, 0.6], prof=flat(0.0062, 0.0044, 2.4, 12), up=(1, 0, 0))


def sights(k):
    z = -0.3180
    k.sweep("bronze", spline([(0, 0.0480, z + 0.012), (0, 0.0560, z + 0.004), (0, 0.0650, z)], 10), [1.3, 1.0, 0.8], prof=flat(0.0050, 0.0060, 2.2, 10), up=(1, 0, 0))
    # Guidon en flamme.
    k.sweep("brass_bright", spline([(0, 0.0650, z), (0.0, SIGHT - 0.0030, z), (0.0, SIGHT + 0.0010, z), (0, SIGHT + 0.0060, z)], 12), [0.8, 1.2, 0.9, 0.05], prof=ellipse(0.0044, 0.0030, 2, 10), up=(0, 0, 1), smooth=70)
    # Œilleton ouvert en croissant de lune.
    a = np.linspace(-math.pi * 0.30 - math.pi / 2 - 0.95, math.pi * 0.30 - math.pi / 2 + 0.95, 26)
    P = np.stack([0.0125 * np.cos(a), SIGHT + 0.0125 * np.sin(a), 0 * a + 0.0020], 1)
    k.sweep("bronze", P, [0.15, 0.7, 1.0, 1.15, 1.0, 0.7, 0.15], prof=ellipse(0.0046, 0.0046, 2.2, 10), smooth=70)
    k.sweep("bronze", spline([(0, 0.0440, 0.0040), (0, 0.0540, 0.0040), (0, SIGHT - 0.0130, 0.0020)], 8), [1.5, 1.0, 1.1], prof=flat(0.0080, 0.0050, 3, 10), up=(1, 0, 0))
    k.mark("rear", (0, SIGHT, 0.0020))
    k.mark("front", (0, SIGHT, z))


def trophy(k):
    with k.tier("2", 1.2):
        # Crête du Braisard : lames noires, braise dans les fentes.
        for i in range(5):
            for s in (-1, 1):
                a = math.pi / 2 + s * (0.30 + 0.32 * i)
                n = np.array([math.cos(a), math.sin(a), 0])
                b = n * 0.0440 + (0, 0, -0.3130)
                l = 0.0440 - 0.0050 * i
                P = spline([b + (0, 0, 0.016), b + n * 0.008 + (0, 0, 0.004), b + n * (0.012 + l * 0.35) + (0, 0, -0.002), b + n * (0.010 + l * 0.7) + (0, 0, 0.010), b + n * (0.006 + l) + (0, 0, 0.034)], 18)
                k.sweep("crest", P, [1.2, 1.25, 1.0, 0.62, 0.05], prof=ellipse(0.0150, 0.0064, 1.6, 10), up=n, smooth=45)
                k.sweep("embers", P[2:12] + n * 0.0002, [0.3, 1.0, 0.8, 0.2], prof=ellipse(0.0154, 0.0018, 2, 6), up=n, smooth=60)
        # Cœur de fourneau : trois pierres de feu dans la cage.
        for i in range(3):
            a = math.pi / 2 + (i - 1) * 0.9
            n = np.array([math.cos(a), math.sin(a), 0])
            k.lathe("embers", [(0, 0.0058), (0.0012, 0.0058), (0.0040, 0.0036), (0.0050, 0.0)], n * 0.0355 + (0, 0, -0.1405), n, 8, smooth=20)
            k.ring("bronze", 0.0062, 0.0014, n * 0.0358 + (0, 0, -0.1405), n, 22, 7)


def charm(k):
    """Petite lanterne de cuivre, une braise dedans."""
    a = np.array([-0.0480, -0.0060, -0.3160])
    k.ring("bronze", 0.0036, 0.0010, a + (0.0020, 0.0010, 0), (0, 0, 1), 16, 6)
    with k.part("Charm", a, texel=1.3):
        for i in range(3):
            k.ring("brass_bright", 0.0022, 0.0007, a + (0, -0.0022 - i * 0.0034, 0), (0, 0, 1) if i % 2 else (1, 0, 0), 12, 5)
        b = a + (0, -0.0120, 0)
        k.ring("bronze", 0.0034, 0.0008, b + (0, -0.0010, 0), (0, 0, 1), 16, 6)
        k.lathe("redcopper", [(0.0030, 0.0), (0.0040, 0.0024), (0.0070, 0.0040), (0.0090, 0.0074), (0.0104, 0.0084), (0.0112, 0.0080)], b, (0, -1, 0), 8, smooth=25)
        k.lathe("embers", [(0.0112, 0.0044), (0.0160, 0.0054), (0.0220, 0.0044)], b, (0, -1, 0), 14, caps=False)
        for i in range(4):
            q = TAU * (i + 0.5) / 4
            k.sweep("bronze", [b + (0.0066 * math.cos(q), -0.0108, 0.0066 * math.sin(q)), b + (0.0066 * math.cos(q), -0.0230, 0.0066 * math.sin(q))], 0.0009, 6)
        k.lathe("redcopper", [(0.0226, 0.0076), (0.0234, 0.0084), (0.0250, 0.0080), (0.0262, 0.0040), (0.0280, 0.0024), (0.0290, 0.0)], b, (0, -1, 0), 8, smooth=25)


def build(k):
    k.touch = [((-0.056, -0.052, -0.218), 0.045), ((0, -0.095, 0.033), 0.045)]
    mouth(k)
    firebox(k)
    drum(k)
    frame(k)
    handle(k)
    bellows(k)
    lower(k)
    sights(k)
    trophy(k)
    charm(k)
    k.mark("muzzle", (0, 0, -0.3420))
    k.mark("port", (0.0400, -0.0100, -0.0300), look=(1, 0.4, 0))
