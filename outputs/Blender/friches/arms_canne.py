"""La canne à pêche : bambou refendu à six pans, poignée de liège, moulinet de laiton et de noyer, bouchon.

Même fabrique que les armes (arms_build.py, arms_grasp.py) ; arms_pack.gd (out=res://friches/plus/peche/) range le tout.
Origine au milieu de la poignée, pointe vers -Z, moulinet dessus. Pièces : Body (poignée, bâti), Blank (le scion,
plié par canne.gdshader), Spool (tambour), Crank (manivelle), Gear (pignon), Float (bouchon, ligne d'eau en y = 0).
"""
import math

import numpy as np

import arms_skins as S
from arms_kit import TAU, circle, ellipse, rounded, spline, unit

S.variant("cane", "wood", scan="Wood092", size=0.16, tint=(1.12, 0.80, 0.42), sat=1.05, gloss=0.20, relief=0.00015, light=0.98)
S.variant("cane_node", "wood", scan="Wood092", size=0.10, tint=(0.72, 0.44, 0.20), sat=1.0, gloss=0.22, relief=0.0002, light=0.72)
S.variant("silk_green", "cord", tint="1f4a38", dirt=0.15, fuzz=0.5)
S.variant("silk_red", "cord", tint="8f2a1c", dirt=0.15, fuzz=0.5)
S.variant("line_silk", "cord", tint="d9d2b4", dirt=0.25, fuzz=0.5)
S.variant("lacquer_red", "enamel", tint="b4281a", wear=0.35, gloss=0.10)
S.variant("lacquer_cream", "enamel", tint="e6dcc0", wear=0.30, gloss=0.12)
S.variant("agate", "glassy", tint="b5471f", rough=0.06)
S.variant("feather", "vane", tint="3f6f6a", dark="1f2c2a") if "vane" in S.SKINS_BASE else None

WHO = "rook"
POSE = {"hip": [0.150, -0.150, -0.36], "turn": [0.30, 0.10, 0.0]}
AXIS = np.array([0.0, 0.0470, -0.1060])          # axe du moulinet
KNOB = 0.0300                                     # bras de la manivelle
END = -2.05
HOLDS = {
    "grip": {"hand": "R", "part": "Body", "fingers": (-0.16, -0.44, -0.88), "palm": (-0.90, 0.32, 0.08), "at": (0.0150, -0.0060, 0.0500), "thumb": (-0.0060, 0.0150, -0.0300), "nail": (-0.30, 0.90, 0.30), "tier": "1", "solid": ["Body"]},
    "fore": {"hand": "L", "part": "Body", "fingers": (0.82, 0.10, -0.56), "palm": (0.40, 0.90, 0.10), "at": (-0.0040, -0.0100, -0.2050), "thumb": (-0.0130, 0.0050, -0.2450), "tier": "1", "solid": ["Body"]},
    "crank": {"hand": "L", "part": "Crank", "fingers": (0.62, 0.10, -0.78), "palm": (0.55, -0.78, 0.30), "at": (-0.0480, 0.0470 + KNOB + 0.0060, -0.1040), "thumb": (-0.0470, 0.0470 + KNOB - 0.0010, -0.0975), "press": False, "tier": "1", "solid": ["Crank"],
              "tips": {"index": (-0.0470, 0.0470 + KNOB + 0.0010, -0.1150)},
              "free": {"middle": (0.55, 0.55, 0.30, 0.0), "ring": (0.75, 0.70, 0.40, 0.0), "pinky": (0.85, 0.75, 0.40, 0.0)}},
}
GUIDES = [(-0.420, 0.0088), (-0.640, 0.0072), (-0.850, 0.0060), (-1.045, 0.0052), (-1.235, 0.0045), (-1.420, 0.0039), (-1.595, 0.0034), (-1.755, 0.0030), (-1.900, 0.0027)]


def radius(z):
    return float(np.interp(z, [END, -1.6, -1.10, -0.60, -0.23], [0.0011, 0.0022, 0.0036, 0.0050, 0.0063]))


def grip(k):
    # Liège tourné : pommeau, creux de la paume, gorge du pouce.
    k.lathe("cork", [(-0.0560, 0.0092), (-0.0556, 0.0112), (-0.0500, 0.0122), (-0.0300, 0.0128), (-0.0050, 0.0140), (0.0250, 0.0146), (0.0600, 0.0136), (0.0900, 0.0136), (0.1200, 0.0152), (0.1420, 0.0158), (0.1480, 0.0150), (0.1490, 0.0120)], (0, 0, 0), (0, 0, 1), 44, caps=False)
    # Rondelles de liège brûlé et pommeau de laiton gravé.
    for z in (0.0040, 0.1080):
        k.lathe("walnut", [(-0.0016, 0.0130), (-0.0014, 0.01475 if z < 0.05 else 0.0148), (0.0014, 0.01475 if z < 0.05 else 0.0148), (0.0016, 0.0130)], (0, 0, z), (0, 0, 1), 44, caps=False)
    cap = k.lathe("brass", [(0.1470, 0.0120), (0.1475, 0.0156), (0.1500, 0.0166), (0.1530, 0.0166), (0.1550, 0.0152), (0.1590, 0.0150), (0.1640, 0.0126), (0.1660, 0.0080), (0.1664, 0.0)], (0, 0, 0), (0, 0, 1), 44, caps=False)
    k.engrave(cap, "cadran", (0, 0, 0.1664), (0, 0, 1), (0, 1, 0), 0.026, mode="engrave", reach=0.012)
    k.pearls("brass_bright", 0.0166, 0.0008, (0, 0, 0.1515), (0, 0, 1), 34)
    # Porte-moulinet : noyer, deux viroles, le sabot du moulinet pris dessous.
    k.lathe("walnut", [(-0.1620, 0.0092), (-0.1616, 0.0108), (-0.1100, 0.0112), (-0.0600, 0.0108), (-0.0556, 0.0100)], (0, 0, 0), (0, 0, 1), 40, caps=False)
    for z in (-0.0660, -0.1500):
        k.lathe("bronze", [(-0.0068, 0.0106), (-0.0068, 0.0122), (-0.0050, 0.0130), (-0.0020, 0.0126), (0.0020, 0.0126), (0.0050, 0.0130), (0.0068, 0.0122), (0.0068, 0.0106)], (0, 0, z), (0, 0, 1), 44, caps=False)
        k.pearls("brass_bright", 0.0128, 0.0006, (0, 0, z), (0, 0, 1), 34)
    k.loft("brass", [((0, 0.0108, -0.0600), 0.0090, 0.0020, 3), ((0, 0.0122, -0.0800), 0.0150, 0.0040, 3), ((0, 0.0130, -0.1060), 0.0200, 0.0060, 3), ((0, 0.0122, -0.1320), 0.0150, 0.0040, 3), ((0, 0.0108, -0.1540), 0.0090, 0.0020, 3)], 30, 24)
    # Avant-poignée, où deux mouches de plume attendent, piquées.
    k.lathe("cork", [(-0.2400, 0.0070), (-0.2396, 0.0084), (-0.2300, 0.0092), (-0.2050, 0.0112), (-0.1800, 0.0120), (-0.1660, 0.0114), (-0.1620, 0.0100)], (0, 0, 0), (0, 0, 1), 44, caps=False)
    k.lathe("brass", [(-0.2500, 0.0060), (-0.2498, 0.0074), (-0.2470, 0.0082), (-0.2430, 0.0086), (-0.2400, 0.0088), (-0.2390, 0.0074)], (0, 0, 0), (0, 0, 1), 36, caps=False)
    for a, z, c in ((0.9, -0.1900, "silk_red"), (2.1, -0.2140, "silk_green")):
        n = np.array([math.cos(a), math.sin(a), 0.0])
        o = n * 0.0110 + (0, 0, z)
        P = spline([o - n * 0.0020, o + n * 0.0040, o + n * 0.0066 + (0, 0, -0.0050), o + n * 0.0060 + (0, 0, -0.0130)], 14)
        k.sweep("steel_dark", P, [0.8, 1.0, 1.0, 0.8], prof=circle(0.00055, 6), up=np.cross((0, 0, 1), n))
        k.sweep(c, P[6:], [0.6, 1.0, 1.0, 0.5], prof=circle(0.0016, 8), up=np.cross((0, 0, 1), n))
        for j in range(5):
            t = (j - 2) * 0.35
            d = unit((np.cross(n, (0, 0, 1)) * math.sin(t) * 1.2 + n * 0.55 + np.array([0, 0, 0.8])))
            k.leaf("vane_cock", P[-2], d, n, 0.0150, 0.0050, 0.15, 0.25, 5)


def frame_of_reel(k):
    c = AXIS
    for s in (-1, 1):
        x = 0.0230 * s
        # Flasques ajourées en roue d'horloge.
        a = np.linspace(0, TAU, 72, endpoint=False)
        rim = np.stack([0.0300 * np.cos(a), 0.0300 * np.sin(a)], 1)
        holes = [circle(0.0036, 14)]
        for i in range(6):
            b0 = TAU * i / 6 + 0.13
            b = np.linspace(b0, b0 + TAU / 6 - 0.26, 9)
            holes.append(np.concatenate([np.stack([0.0225 * np.cos(b), 0.0225 * np.sin(b)], 1), np.stack([0.0105 * np.cos(b[::-1][1:-1]), 0.0105 * np.sin(b[::-1][1:-1])], 1)]))
        ob = k.slab("bronze" if s < 0 else "brass", [rim] + (holes if s < 0 else holes[:1]), 0.0026, c + (x, 0, 0), (0, 0, -1), (0, 1, 0), 0.0006)
        if s > 0:
            k.engrave(ob, "rinceau_nu", c + (x + 0.0013, 0, 0), (1, 0, 0), (0, 1, 0), 0.052, mode="engrave", reach=0.006)
        k.ring("brass_bright", 0.0300, 0.0016, c + (x, 0, 0), (1, 0, 0), 60, 8)
        k.pearls("brass_bright", 0.0266, 0.0007, c + (x + 0.0014 * s, 0, 0), (1, 0, 0), 44)
    for a in (0.55, 2.15, 3.55, 5.05):
        p = c + (0, 0.0262 * math.sin(a), 0.0262 * math.cos(a))
        k.lathe("brass", [(-0.0230, 0.0022), (-0.0180, 0.0030), (-0.0140, 0.0018), (0.0, 0.0024), (0.0140, 0.0018), (0.0180, 0.0030), (0.0230, 0.0022)], p, (1, 0, 0), 14, caps=False)
        for s in (-1, 1):
            k.screw("steel_blue", p + (0.0246 * s, 0, 0), (s, 0, 0), 0.0024)
    # Pied du bâti.
    k.loft("brass", [((0, 0.0130, -0.1060), 0.0300, 0.0190, 3.2), ((0, 0.0180, -0.1060), 0.0380, 0.0130, 3.2), ((0, 0.0215, -0.1060), 0.0440, 0.0110, 3.4)], 12, 26, up=(0, 0, 1))
    # Cliquet sur le flasque droit : un petit bouton d'os et son index d'émail.
    k.lathe("tusk", [(0, 0.0030), (0.0010, 0.0038), (0.0040, 0.0036), (0.0052, 0.0022), (0.0054, 0.0)], c + (0.0246, 0.0110, 0.0120), (1, 0, 0), 18)
    k.lathe("enamel_new", [(0, 0.0052), (0.0014, 0.0052), (0.0024, 0.0040), (0.0028, 0.0)], c + (0.0242, 0, 0), (1, 0, 0), 26)
    k.ring("brass_bright", 0.0054, 0.0008, c + (0.0252, 0, 0), (1, 0, 0), 26, 6)


def spool(k):
    c = AXIS
    with k.part("Spool", c):
        for s in (-1, 1):
            k.slab("brass", [circle(0.0236, 50), circle(0.0028, 12), *[circle(0.0024, 10, (0.0172 * math.cos(q), 0.0172 * math.sin(q))) for q in np.linspace(0, TAU, 8, endpoint=False)]], 0.0014, c + (0.0200 * s, 0, 0), (0, 0, -1), (0, 1, 0), 0.0004)
        # La soie enroulée, spire contre spire, un peu bombée.
        n = 26
        t = np.linspace(0, n * TAU, n * 22)
        x = np.linspace(-0.0188, 0.0188, len(t))
        r = 0.0186 + 0.0012 * np.cos(x / 0.0188 * 1.4) + 0.00025 * np.sin(t * 0.31)
        P = np.stack([x, r * np.sin(t), r * np.cos(t)], 1) + c
        k.sweep("line_silk", P, 0.00092, 5, smooth=80)
        k.lathe("line_silk", [(-0.0194, 0.0180), (0.0, 0.0192), (0.0194, 0.0180)], c, (1, 0, 0), 40, caps=False)
        k.lathe("steel_dark", [(-0.0270, 0.0), (-0.0268, 0.0026), (0.0244, 0.0026), (0.0246, 0.0)], c, (1, 0, 0), 14)


def crank(k):
    c = AXIS
    x = -0.0330
    with k.part("Crank", c):
        # Bras en S, deux poignées d'os, une étoile de serrage en acier bleui.
        for s in (-1, 1):
            P = spline([c + (x, 0, 0), c + (x, 0.010 * s, 0.0050 * s), c + (x - 0.0010, 0.021 * s, 0.0040 * s), c + (x - 0.0016, KNOB * s, 0)], 22)
            k.sweep("brass", P, [1.35, 1.0, 0.85, 1.15], prof=ellipse(0.0030, 0.0062, 2.6, 14), up=(1, 0, 0), fixed=True)
            e = c + (x - 0.0016, KNOB * s, 0)
            k.lathe("brass", [(-0.0018, 0.0), (-0.0016, 0.0046), (0.0016, 0.0046), (0.0030, 0.0032), (0.0034, 0.0)], e, (-1, 0, 0), 20)
            k.lathe("tusk", [(0.0026, 0.0030), (0.0032, 0.0050), (0.0060, 0.0056), (0.0110, 0.0046), (0.0160, 0.0054), (0.0190, 0.0050), (0.0204, 0.0032), (0.0207, 0.0)], e, (-1, 0, 0), 26)
            k.screw("steel_blue", e + (-0.0205, 0, 0), (-1, 0, 0), 0.0020)
        star = [((0.0106 if i % 2 == 0 else 0.0064) * math.cos(TAU * i / 12), (0.0106 if i % 2 == 0 else 0.0064) * math.sin(TAU * i / 12)) for i in range(12)]
        k.slab("steel_blue", rounded(star, 0.0012), 0.0022, c + (x + 0.0044, 0, 0), (0, 0, -1), (0, 1, 0), 0.0005)
        k.lathe("brass_bright", [(-0.0050, 0.0044), (0.0014, 0.0046), (0.0034, 0.0040), (0.0046, 0.0022), (0.0050, 0.0)], c + (x, 0, 0), (-1, 0, 0), 22)
    # Le rouage qu'on voit tourner contre le flasque gauche.
    from arms_kit import gear_outline
    with k.part("Gear", c + (0, 0.0, -0.0158)):
        k.slab("brass_bright", [gear_outline(0.0082, 14, 0.0016), circle(0.0022, 10)], 0.0022, c + (-0.0272, 0, -0.0158), (0, 0, -1), (0, 1, 0), 0.0003)
        k.lathe("steel_blue", [(0, 0.0030), (0.0016, 0.0026), (0.0022, 0.0)], c + (-0.0282, 0, -0.0158), (-1, 0, 0), 14)
    with k.part("Crank", c):
        k.slab("brass", [gear_outline(0.0088, 15, 0.0016), circle(0.0030, 10)], 0.0022, c + (-0.0272, 0, 0), (0, 0, -1), (0, 1, 0), 0.0003)


def blank(k):
    with k.part("Blank", (0, 0, 0), texel=0.62):
        n = 110
        z = np.linspace(-0.2360, END, n)
        # Six pans collés : arêtes vives, renflement discret aux nœuds.
        nodes = [-0.335, -0.530, -0.745, -0.955, -1.160, -1.330, -1.510, -1.680, -1.830]
        r = np.array([radius(q) * (1 + 0.10 * max(math.exp(-((q - m) / 0.0065) ** 2) for m in nodes)) for q in z])
        hexa = circle(1.0, 6)
        k.sweep("cane", np.stack([0 * z, 0 * z, z], 1), 1.0, prof=hexa[None] * r[:, None, None], smooth=25)
        for m in nodes:
            q = radius(m)
            k.lathe("cane_node", [(-0.0030, q * 1.02), (-0.0010, q * 1.13), (0.0010, q * 1.13), (0.0030, q * 1.02)], (0, 0, m), (0, 0, 1), 6, caps=False, smooth=25)
        # Emmanchement de laiton au milieu.
        q = radius(-1.10)
        k.lathe("brass", [(-0.0420, q), (-0.0415, q * 1.18), (-0.0060, q * 1.24), (-0.0040, q * 1.50), (0.0040, q * 1.50), (0.0060, q * 1.30), (0.0400, q * 1.26), (0.0405, q)], (0, 0, -1.10), (0, 0, 1), 20, caps=False)

        def wrap(at, length, skin, seed=0):
            q = radius(at) * 1.02
            turns = max(6, int(length / 0.00075))
            t = np.linspace(-0.5, 0.5, turns * 2 + 1)
            k.lathe(skin, [(float(a) * length, q * 1.05 + 0.00032 * (i % 2)) for i, a in enumerate(t)], (0, 0, at), (0, 0, 1), 12, caps=False, smooth=70)
            for e in (-0.5, 0.5):
                k.lathe("brass_bright", [(-0.0008, q), (-0.0006, q * 1.05 + 0.0004), (0.0006, q * 1.05 + 0.0004), (0.0008, q)], (0, 0, at + e * length), (0, 0, 1), 12, caps=False)

        for at in (-0.262, -0.285):
            wrap(at, 0.014, "silk_green" if at > -0.27 else "silk_red")
        for i, (at, ro) in enumerate(GUIDES):
            q = radius(at)
            h = q + ro + 0.0045
            wire = 0.00075 if i else 0.0010
            # Deux pattes, un anneau ; agate dans le premier, comme sur les belles cannes.
            k.ring("agate" if i == 0 else "steel_new", ro, wire * (2.2 if i == 0 else 1.2), (0, h, at), (0, 0, 1), 22 if i < 4 else 14, 7 if i < 4 else 5)
            if i == 0:
                k.ring("brass", ro + 0.0022, 0.0009, (0, h, at), (0, 0, 1), 26, 6)
            for s in (-1, 1):
                k.sweep("steel_new", spline([(0, q * 1.0, at + s * 0.0170), (0, q * 1.05 + 0.0006, at + s * 0.0110), (0.0, h - ro * 0.95, at + s * 0.0012)], 7), wire, 5)
                wrap(at + s * 0.0150, 0.0110, "silk_green" if i % 2 == 0 else "silk_red")
        # Anneau de tête.
        k.ring("steel_new", 0.0024, 0.0006, (0, 0.0028, END - 0.0010), (0, 0, 1), 14, 5)
        k.lathe("brass", [(-0.0120, 0.0012), (-0.0118, 0.0018), (0.0030, 0.0017), (0.0034, 0.0)], (0, 0, END + 0.0040), (0, 0, -1), 10)
        # La soie, tendue d'anneau en anneau.
        line = [(0.0, AXIS[1] + 0.0150, AXIS[2] - 0.0180)] + [(0.0, radius(a) + ro + 0.0045 - ro * 0.55, a) for a, ro in GUIDES] + [(0.0, 0.0020, END - 0.0010)]
        P = []
        for a, b in zip(line[:-1], line[1:]):
            m = max(2, int(abs(b[2] - a[2]) / 0.028))
            P += [np.array(a) + (np.array(b) - np.array(a)) * i / m for i in range(m)]
        P.append(np.array(line[-1]))
        k.sweep("line_silk", P, 0.00062, 5, smooth=80)


def bobber(k):
    o = np.array([0.60, 0.0, 0.0])
    with k.part("Float", o, texel=1.0):
        up = (0, 1, 0)
        k.lathe("cork", [(-0.0400, 0.0), (-0.0398, 0.0030), (-0.0340, 0.0092), (-0.0220, 0.0160), (-0.0080, 0.0198), (0.0010, 0.0202)], o, up, 36, caps=False)
        k.lathe("brass", [(0.0004, 0.0196), (0.0004, 0.0207), (0.0024, 0.0208), (0.0024, 0.0196)], o, up, 36, caps=False)
        k.lathe("lacquer_cream", [(0.0024, 0.0200), (0.0080, 0.0192), (0.0130, 0.0174)], o, up, 36, caps=False)
        k.lathe("lacquer_red", [(0.0130, 0.0174), (0.0200, 0.0134), (0.0260, 0.0082), (0.0290, 0.0044), (0.0296, 0.0030)], o, up, 36, caps=False)
        k.lathe("brass_bright", [(0.0286, 0.0030), (0.0286, 0.0050), (0.0310, 0.0052), (0.0330, 0.0036), (0.0340, 0.0026)], o, up, 22, caps=False)
        k.lathe("tusk", [(0.0330, 0.0024), (0.0800, 0.0019), (0.1080, 0.0016)], o, up, 12, caps=False)
        k.lathe("lacquer_red", [(0.0700, 0.0021), (0.0705, 0.0024), (0.1000, 0.0021), (0.1005, 0.0017)], o, up, 12, caps=False)
        k.ball("line_silk", 0.0046, o + (0, 0.1120, 0), n=14)           # la perle de verre : canne.gd y met sa lueur
        k.lathe("brass", [(-0.0480, 0.0), (-0.0478, 0.0016), (-0.0380, 0.0020), (-0.0370, 0.0034), (-0.0360, 0.0034)], o, up, 14, caps=False)
        k.ring("steel_new", 0.0028, 0.0007, o + (0, -0.0505, 0), (1, 0, 0), 12, 5)


def build(k):
    k.touch = [((0.0, 0.010, 0.02), 0.05)]
    with k.tier("1"):
        grip(k)
        frame_of_reel(k)
        spool(k)
        crank(k)
        blank(k)
        bobber(k)
    k.mark("tip", (0, 0.0020, END - 0.0010))
    k.mark("reel", AXIS)
    k.mark("knob", AXIS + np.array([-0.0450, KNOB, 0.0]))
    for m in ("rear", "front", "muzzle", "port"):
        k.mark(m, (0, 0, -0.1 if m == "front" else 0))
