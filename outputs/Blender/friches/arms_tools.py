"""Petits outils tenus en main : fiole, bombe de cuivre, couteau de dépeçage, barre de planeur, lance-grappin.

Chaque outil est une pièce à part, posée loin des autres pour la cuisson ; son origine est le creux du poing.
"""
import math

import numpy as np

from arms_kit import TAU, circle, ellipse, flat, lobes, rot, rounded, spline, unit

WHO = "rook"
POSE = {"hip": [0.0, -0.05, -0.45], "turn": [0.2, 0.5, 0.0]}
HOLDS = {}


def flask(k, o):
    """Fiole de verre soufflé, sanglée de cuir, bouchon de liège ciré."""
    with k.part("Flask", o):
        body = [(-0.0330, 0.0), (-0.0326, 0.0120), (-0.0300, 0.0190), (-0.0200, 0.0275), (-0.0060, 0.0312), (0.0080, 0.0290), (0.0200, 0.0215), (0.0280, 0.0140), (0.0340, 0.0110), (0.0500, 0.0104), (0.0540, 0.0126), (0.0560, 0.0126)]
        z = np.linspace(-0.0330, 0.0560, 40)
        r = np.interp(z, *zip(*body))
        for _ in range(3):
            r[1:-1] = (r[:-2] + 2 * r[1:-1] + r[2:]) / 4
        k.lathe("potion", list(zip(z, r)), o, (0, 1, 0), 34, caps=False, smooth=80)
        k.lathe("brass", [(0.0300, 0.0122), (0.0304, 0.0140), (0.0330, 0.0148), (0.0360, 0.0140), (0.0364, 0.0118)], o, (0, 1, 0), 34, caps=False)
        k.lathe("cork", [(0.0480, 0.0098), (0.0560, 0.0104), (0.0720, 0.0118), (0.0735, 0.0100), (0.0738, 0.0)], o, (0, 1, 0), 24)
        k.lathe("wax", [(0.0700, 0.0119), (0.0722, 0.0126), (0.0746, 0.0112), (0.0756, 0.0070), (0.0750, 0.0)], o, (0, 1, 0), 24)
        for i in range(4):
            a = TAU * i / 4 + 0.4
            u = np.array([math.cos(a), 0, math.sin(a)])
            P = [np.array(o) + (0, q, 0) + u * (float(np.interp(q, z, r)) + 0.0009) for q in np.linspace(-0.0325, 0.0330, 16)]
            k.sweep("leather_dark", P, 1.0, prof=ellipse(0.0068, 0.0020, 3, 8), up=np.cross((0, 1, 0), u), smooth=60)
        k.lathe("leather_dark", [(-0.0110, 0.0312), (-0.0108, 0.0328), (-0.0020, 0.0330), (-0.0018, 0.0312)], o, (0, 1, 0), 40, caps=False)
        k.ring("brass_bright", 0.0066, 0.0011, np.array(o) + (0.0, -0.0064, 0.0338), (0, 0, 1), 24, 7)


def bomb(k, o):
    """Grenade de cuivre rouge, ceinture de bronze ciselée, mèche."""
    o = np.array(o, float)
    with k.part("Bomb", o):
        ob = k.lathe("redcopper", [(-0.0400, 0.0), (-0.0385, 0.0110), (-0.0320, 0.0240), (-0.0200, 0.0346), (0.0, 0.0400), (0.0200, 0.0346), (0.0320, 0.0240), (0.0372, 0.0150)], o, (0, 1, 0), 40, caps=False, smooth=80)
        belt = k.lathe("bronze", [(-0.0090, 0.0388), (-0.0088, 0.0412), (-0.0070, 0.0422), (0.0070, 0.0422), (0.0088, 0.0412), (0.0090, 0.0388)], o, (0, 1, 0), 44, caps=False)
        for i in range(4):
            a = TAU * i / 4
            n = np.array([math.cos(a), 0, math.sin(a)])
            k.engrave(belt, "frise_flamme", o + n * 0.042, n, (0, 1, 0), (0.060, 0.0120), reach=0.02)
        for i in range(6):
            a = TAU * i / 6
            n = np.array([math.cos(a), 0, math.sin(a)])
            P = [o + n * (0.0402 * math.cos(b)) + (0, 0.0402 * math.sin(b), 0) for b in np.linspace(0.24, 1.20, 9)]
            k.sweep("bronze", P, [1, 1, 0.8], prof=ellipse(0.0046, 0.0020, 3, 8), up=np.cross((0, 1, 0), n), smooth=60)
            for b in (0.46, 0.98):
                d = n * math.cos(b) + np.array([0, math.sin(b), 0])
                k.screw("brass_bright", o + d * 0.0408, d, 0.0019, "rivet")
        k.lathe("bronze", [(0.0350, 0.0160), (0.0372, 0.0178), (0.0400, 0.0176), (0.0412, 0.0130), (0.0500, 0.0104), (0.0560, 0.0110), (0.0580, 0.0090), (0.0560, 0.0050)], o, (0, 1, 0), 26, caps=False)
        k.rope("cord", [o + (0, 0.0540, 0), o + (0.001, 0.066, 0.001), o + (0.008, 0.078, 0.002), o + (0.006, 0.090, -0.003)], 0.0024, 26)
        k.ball("embers", 0.0034, o + (0.006, 0.0915, -0.003), n=10)


def knife(k, o):
    """Couteau de dépeçage : lame courbe, mitre de laiton, manche d'os ligaturé."""
    o = np.array(o, float)
    with k.part("Knife", o):
        back = spline([(0.0120, 0.0560), (0.0125, 0.1200), (0.0100, 0.1750), (0.0020, 0.2250), (-0.0120, 0.2560)], 26)
        edge = spline([(-0.0120, 0.2560), (-0.0190, 0.2200), (-0.0215, 0.1700), (-0.0190, 0.1200), (-0.0130, 0.0800), (-0.0110, 0.0560)], 26)
        L = np.concatenate([back[:, :2] if back.ndim > 1 else back, edge[1:-1, :2]]) if back.shape[1] == 2 else None
        n = len(back)
        V, F = [], []
        mid = (back[:, :2] * 0.62 + edge[::-1, :2] * 0.38)
        for i in range(n):
            t = i / (n - 1)
            w = 0.0024 * (1 - t ** 3)
            for q, x in ((back[i], w * 0.75), (mid[i], w), (edge[::-1][i], 0.00012), (mid[i], -w), (back[i], -w * 0.75)):
                V.append((0.0 + x, q[1], q[0]))
        for i in range(n - 1):
            for j in range(5):
                a, b = i * 5 + j, i * 5 + (j + 1) % 5
                F.append((a, b, b + 5, a + 5))
        F.append((4, 3, 2, 1, 0))
        ob = k.add("steel_new", np.array(V) + o, F, 25)
        k.engrave(ob, "rinceau_nu", o + (0.0024, 0.0950, 0.0), (1, 0, 0), (0, 1, 0), (0.0180, 0.0560), mode="engrave", reach=0.01)
        k.engrave(ob, "rinceau_nu", o + (-0.0024, 0.0950, 0.0), (-1, 0, 0), (0, 1, 0), (0.0180, 0.0560), mode="engrave", reach=0.01)
        k.loft("brass", [(tuple(o + (0, 0.0610, 0)), 0.0110, 0.0300, 3), (tuple(o + (0, 0.0560, 0)), 0.0170, 0.0400, 3), (tuple(o + (0, 0.0500, 0)), 0.0190, 0.0300, 2.6), (tuple(o + (0, 0.0470, 0)), 0.0180, 0.0270, 2.4)], 12, 26, up=(0, 0, 1))
        k.loft("tusk", [(tuple(o + (0, 0.0480, 0)), 0.0180, 0.0260, 2.4), (tuple(o + (0, 0.0200, 0.001)), 0.0215, 0.0300, 2.3), (tuple(o + (0, -0.0150, 0)), 0.0205, 0.0280, 2.3), (tuple(o + (0, -0.0450, -0.002)), 0.0225, 0.0330, 2.4), (tuple(o + (0, -0.0560, -0.003)), 0.0180, 0.0270, 2.3)], 36, 26, up=(0, 0, 1))
        k.lathe("brass", [(-0.0040, 0.0100), (0.0, 0.0124), (0.0036, 0.0110), (0.0050, 0.0050), (0.0052, 0.0)], o + (0, -0.0555, -0.003), (0, -1, 0), 24, squash=(0.8, 1.2))
        for s in (-1, 1):
            for y in (0.0300, 0.0, -0.0300):
                k.screw("brass_bright", o + (s * 0.0104, y, 0), (s, 0, 0), 0.0026, "rivet")


def bar(k, o):
    """Barre du planeur : frêne tourné, gaines de cuir aux mains, drisses."""
    o = np.array(o, float)
    with k.part("Bar", o):
        prof = [(-0.4500, 0.0), (-0.4495, 0.0120), (-0.4420, 0.0162), (-0.4340, 0.0120), (-0.4260, 0.0128), (-0.2600, 0.0142), (0.0, 0.0158), (0.2600, 0.0142), (0.4260, 0.0128), (0.4340, 0.0120), (0.4420, 0.0162), (0.4495, 0.0120), (0.4500, 0.0)]
        k.lathe("ash", prof, o, (1, 0, 0), 24)
        for s in (-1, 1):
            c = o + (s * 0.2350, 0, 0)
            k.lathe("leather_dark", [(-0.0520, 0.0142), (-0.0515, 0.0168), (-0.0490, 0.0174), (0.0490, 0.0170), (0.0515, 0.0164), (0.0520, 0.0140)], c, (1, 0, 0), 28, caps=False)
            k.stitches("cord", [c + (x, -0.0172, 0) for x in np.linspace(-0.048, 0.048, 24)], 0.0044, 0.0006, normal=(0, -1, 0))
            for e in (-0.0560, 0.0560):
                k.lathe("brass", [(-0.0040, 0.0140), (-0.0040, 0.0172), (-0.0020, 0.0182), (0.0020, 0.0182), (0.0040, 0.0172), (0.0040, 0.0140)], c + (e, 0, 0), (1, 0, 0), 28, caps=False)
            q = o + (s * 0.3250, 0, 0)
            k.ring("brass_bright", 0.0170, 0.0030, q, (1, 0, 0), 28, 8)
            k.rope("cord", [q + (0, 0.0190, 0), q + (s * -0.020, 0.200, 0.010), q + (s * -0.055, 0.500, 0.025), q + (s * -0.100, 0.880, 0.045)], 0.0036, 90)
            k.rope("cord", [q + (0, 0.0190, 0), q + (s * 0.006, 0.0050, 0.0170), q + (0, -0.0190, 0), q + (s * -0.004, 0.0050, -0.0170), q + (0, 0.0240, 0)], 0.0028, 40)


def launcher(k, o):
    """Lance-grappin de poignet : tube de laiton, treuil à cliquet, grappin replié, bracelets de cuir."""
    o = np.array(o, float)
    with k.part("Launcher", o):
        k.lathe("brass", [(-0.0400, 0.0), (-0.0398, 0.0090), (-0.0360, 0.0112), (0.0300, 0.0108), (0.0330, 0.0126), (0.0400, 0.0128), (0.0430, 0.0110), (0.0800, 0.0100), (0.0830, 0.0120), (0.0880, 0.0122), (0.0890, 0.0100), (0.0820, 0.0070), (0.0600, 0.0068)], o, (0, 0, -1), 30, caps=False)
        for z in (-0.0140, -0.0600):
            for s in (-1, 1):
                k.screw("steel_blue", o + (s * 0.0106, 0, z), (s, 0, 0), 0.0024)
        # Tête du grappin : trois griffes repliées.
        k.lathe("steel_new", [(0.0820, 0.0050), (0.0960, 0.0056), (0.1060, 0.0046), (0.1180, 0.0010), (0.1190, 0.0)], o, (0, 0, -1), 14)
        for i in range(3):
            a = TAU * i / 3 + math.pi / 2
            u = np.array([math.cos(a), math.sin(a), 0])
            P = spline([o + u * 0.0040 + (0, 0, -0.1060), o + u * 0.0140 + (0, 0, -0.1080), o + u * 0.0200 + (0, 0, -0.0980), o + u * 0.0210 + (0, 0, -0.0840)], 14)
            k.sweep("steel_dark", P, [1.1, 1.0, 0.8, 0.1], prof=ellipse(0.0056, 0.0044, 2, 8), up=np.cross((0, 0, 1), u), smooth=50)
        # Treuil.
        c = o + (0, 0.0060, 0.0420)
        for s in (-1, 1):
            k.slab("brass", [np.array([(0.0225 * math.cos(q), 0.0225 * math.sin(q)) for q in np.linspace(0, TAU, 36, endpoint=False)]), circle(0.0050, 14), *[circle(0.0044, 12, (0.0135 * math.cos(b), 0.0135 * math.sin(b))) for b in np.linspace(0, TAU, 5, endpoint=False)]], 0.0024, c + (s * 0.0130, 0, 0), (0, 0, -1), (0, 1, 0), 0.0006)
        for i, x in enumerate(np.linspace(-0.0100, 0.0100, 7)):
            k.ring("cord", 0.0160 + 0.0008 * (i % 2), 0.0019, c + (x, 0, 0), (1, 0, 0), 26, 6)
        k.lathe("steel_dark", [(-0.0185, 0.0), (-0.0184, 0.0046), (0.0184, 0.0046), (0.0185, 0.0)], c, (1, 0, 0), 14)
        k.sweep("steel_dark", [c + (0.0190, 0, 0), c + (0.0200, 0.0100, 0.0040), c + (0.0200, 0.0180, 0.0070)], 0.0022, 8)
        k.lathe("ash", [(0, 0.0036), (0.0030, 0.0050), (0.0090, 0.0050), (0.0120, 0.0030), (0.0122, 0.0)], c + (0.0200, 0.0180, 0.0070), (1, 0, 0), 14)
        k.box("brass", (0.0220, 0.0050, 0.0560), o + (0, -0.0100, 0.0160), bevel=0.0014)
        # Deux bracelets : ils entourent l'avant-bras, sous l'outil.
        for z in (-0.0040, 0.0400):
            a = np.linspace(0, TAU, 44, endpoint=False)
            P = np.stack([0.0400 * np.cos(a), -0.0440 + 0.0345 * np.sin(a), 0 * a + z], 1) + o
            k.sweep("leather_dark", P, 1.0, prof=ellipse(0.0026, 0.0120, 3, 10), closed=True, up=(0, 0, 1), fixed=True, smooth=60)
            k.slab("brass", [rounded([(-0.0080, -0.0090), (0.0080, -0.0090), (0.0080, 0.0090), (-0.0080, 0.0090)], 0.003), rounded([(-0.0050, -0.0060), (0.0050, -0.0060), (0.0050, 0.0060), (-0.0050, 0.0060)], 0.002)], 0.0022, o + (-0.0385, -0.0360, z), (0, 0, 1), (0.2, 1, 0), 0.0007)


def build(k):
    k.touch = []
    flask(k, (0.0, 0.0, 0.0))
    bomb(k, (0.30, 0.0, 0.0))
    knife(k, (0.60, 0.0, 0.0))
    launcher(k, (0.90, 0.0, 0.0))
    bar(k, (0.0, 1.0, 0.0))
    for m in ("rear", "front", "muzzle", "port"):
        k.mark(m, (0, 0, -0.1 if m == "front" else 0))
