"""Mains gantées : sculpture fine, manche, cuisson sur la version de jeu, squelette, export.

    blender -b --python-exit-code 1 -P arms_gloves.py -- <classe> look|bake [res=1024]
"""
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy
import numpy as np
from mathutils import Matrix, Vector

import arms_build as B
import arms_hands as H
import arms_skins as S
from arms_kit import G2B, RAW, TAU, Kit, args, ellipse, rot, rounded, select, spline, unit, use_gpu
from arms_skins import E, hexa

say = B.say


def normals(V, F):
    n = np.zeros_like(V)
    a = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]])
    for k in range(4):
        np.add.at(n, F[:, k], a)
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


def relax(V, F, times=3, k=0.5):
    e = np.concatenate([np.stack([F[:, i], F[:, (i + 1) % 4]], 1) for i in range(4)])
    for _ in range(times):
        acc, c = np.zeros_like(V), np.zeros(len(V))
        for a, b in ((0, 1), (1, 0)):
            np.add.at(acc, e[:, a], V[e[:, b]])
            np.add.at(c, e[:, a], 1)
        V = V + (acc / c[:, None] - V) * k
    return V


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def detail(V, F, look):
    """Plis, ongles, coutures, bandes : déplacement et masques par sommet."""
    ids, s, dors, side = H.local(V)
    glove = H.dress(V, look)[1]
    skin = 1 - glove
    h, nail, red, seam, stitch, moon = (np.zeros(len(V)) for _ in range(6))
    around, along = V[:, 0].copy(), -V[:, 2].copy()
    for k, n in enumerate(H.NAMES + ["thumb"]):
        m = ids == k
        lens = np.linalg.norm(np.diff(H.THUMB, axis=0), axis=1) if n == "thumb" else np.array(H.FINGERS[n][1])
        r = 0.0103 if n == "thumb" else H.FINGERS[n][3]
        L = lens.sum()
        ang = np.arctan2(side[m] / r, np.clip(dors[m], -1, 1))
        around[m] = ang * r + 0.1 * (k + 1)
        along[m] = s[m] + 0.09
        # Ossature : articulations larges, phalanges creusées entre elles, pulpe du bout.
        e = [0.0, lens[0], lens[0] + lens[1], L]
        big = r / 0.0085
        for j in e[1:3]:
            h[m] += big * 0.00034 * np.exp(-((s[m] - j) / (0.0050 * big)) ** 2) * step(dors[m], -0.35, 0.7)
        for a, b in zip(e[:-1], e[1:]):
            # Dos à peine creusé, coussinets charnus côté paume.
            mid = np.exp(-((s[m] - a * 0.48 - b * 0.52) / (0.30 * (b - a))) ** 2)
            if b < L:
                h[m] += big * mid * (0.00050 * step(-dors[m], 0.0, 0.7) - 0.00034 * step(dors[m], -0.5, 0.4))
        h[m] += big * 0.00055 * np.exp(-((s[m] - (L - 0.0075)) / 0.0052) ** 2) * step(-dors[m], -0.2, 0.6)
        for j, w in ((lens[0], 1.0), (lens[0] + lens[1], 0.75)):
            # Plis du dos : trois ou quatre fronces arquées autour de chaque jointure.
            bow = 0.0016 * (side[m] / r) ** 2 * np.sign(s[m] - j)
            g = np.exp(-((s[m] - j) / 0.0050) ** 2) * step(dors[m], -0.05, 0.55)
            h[m] -= 0.00052 * w * g * np.abs(np.cos((s[m] - bow - j) / 0.0025 * math.pi / 2 + 0.7 * np.sin(side[m] * 700 + k))) ** 4 * skin[m]
            red[m] = np.maximum(red[m], np.exp(-((s[m] - j) / 0.0075) ** 2) * step(dors[m], -0.1, 0.7))
            # Plis de flexion, côté paume, doublés.
            for o in (0.0, 0.0024):
                h[m] -= 0.00062 * np.exp(-((s[m] - j - o) / 0.00075) ** 2) * step(-dors[m], -0.25, 0.4) * skin[m]
        red[m] = np.maximum(red[m], step(s[m], L - 0.013, L - 0.003) * 0.8)
        # Ongle : lame cintrée dans son sillon.
        u = side[m] / (r * 0.70)
        v = (s[m] - (L - 0.0150)) / 0.0150
        top = step(dors[m], 0.25, 0.5)
        base = 0.20 * np.abs(u) ** 2.2
        e = np.minimum(1.0 - np.abs(u) ** 2.4, (v - base) * 2.4) * top
        inside = step(e, 0.02, 0.10) * skin[m]
        nail[m] = inside
        # Bord libre et lunule, plus pâles.
        moon[m] = inside * np.maximum(step(v + 0.10 * np.abs(u) ** 2, 0.86, 0.93), 0.45 * step(0.30 - v - 0.25 * u * u, 0.0, 0.10))
        h[m] += (-0.00065 * np.exp(-((e - 0.03) / 0.07) ** 2) * top + inside * 0.00016) * skin[m] * step(v, -0.25, 0.0)
        if look["kind"] == "leather" and n != "thumb":
            q = np.exp(-((dors[m] - 0.05) / 0.10) ** 2)
            seam[m] = np.maximum(seam[m], q * glove[m])
            h[m] -= 0.00040 * q * glove[m]
    body = ids < 0
    if look["kind"] == "leather":
        # Trois nervures piquées sur le dos, comme sur les beaux gants.
        for a, b in ((0.0175, 0.0075), (-0.0030, -0.0010), (-0.0225, -0.0095)):
            t = np.clip((-0.014 - V[:, 2]) / 0.062, 0, 1)
            x = b + (a - b) * t
            on = body & (V[:, 1] > 0.0) & (V[:, 2] < -0.016) & (V[:, 2] > -0.078)
            q = np.exp(-((V[:, 0] - x) / 0.0011) ** 2) * on
            h += 0.00085 * q
            w = np.exp(-((np.abs(V[:, 0] - x) - 0.0017) / 0.0005) ** 2) * on
            stitch = np.maximum(stitch, w * (np.mod(V[:, 2], 0.0036) < 0.0024))
        # Pièce de renfort sur les phalanges.
        if look.get("patch"):
            for n in H.NAMES:
                b, r = np.array(H.FINGERS[n][0]), H.FINGERS[n][3]
                d = np.linalg.norm((V - b - (0, r, 0)) * (1, 0.6, 0.72), axis=1)
                p = step(d, r * 0.98, r * 0.90)
                h += p * 0.0010
                seam = np.maximum(seam, np.exp(-((d - r * 0.86) / 0.0005) ** 2) * 0.0)
                stitch = np.maximum(stitch, np.exp(-((d - r * 0.80) / 0.00055) ** 2) * (np.mod(np.arctan2(V[:, 2] - b[2], V[:, 0] - b[0]) * r, 0.0032) < 0.0021))
                nail = np.maximum(nail, -p)
    if look["kind"] == "wraps":
        # Bandes de lin croisées sur le dos, puis tours de poignet.
        z, x = V[:, 2], V[:, 0]
        ang = np.arctan2(V[:, 1] * 1.3, V[:, 0])
        def tour(f, w):
            q = np.mod(f, w) / w
            return step(q, 0.0, 0.05) * (1 - 0.62 * q), np.exp(-(np.minimum(q, 1 - q) * w / 0.0009) ** 2)
        a, ea = tour(z + 0.62 * x + 0.0016 * np.sin(x * 160), 0.0175)
        b, eb = tour(z - 0.70 * x + 0.004 + 0.0012 * np.sin(x * 190 + 2), 0.0205)
        c, ec = tour(z + 0.0035 * np.sin(ang + 1.0) + 0.0008 * np.sin(5 * ang), 0.0125)
        wrist = step(z, -0.022, -0.008)
        over = b > a * 0.86
        k = np.where(over, b, a * 0.72)
        seam = np.where(over, eb, ea) * (1 - wrist) + ec * wrist
        k = k * (1 - wrist) + c * wrist
        h += glove * (k - 0.55) * 0.0023
        around, along = np.where(body, x, around), np.where(body, z, along)
    if look["kind"] == "knit":
        a = np.where(body, np.arctan2(V[:, 1] * 1.3, V[:, 0]) * 0.030, around)
        rib = np.abs(np.sin(a / 0.0032 * math.pi))
        v = np.mod(along + 0.0016 * rib, 0.0026) / 0.0026
        h += glove * (rib ** 0.7 * 0.00085 + (np.sin(v * TAU) * 0.5) * 0.00030 * rib)
        around = a
    return h, {"glove": glove, "nail": np.clip(nail, 0, 1), "patch": np.clip(-nail, 0, 1), "moon": moon, "red": red * skin, "seam": seam, "stitch": np.clip(stitch, 0, 1), "palm": step(-dors * (ids >= 0) + (ids < 0) * step(-V[:, 1], 0.0, 0.006), 0.1, 0.6)}


def flesh(g, look):
    """Matière de la main : peau, ongle, gant, fil."""
    n = g.noise(55, 5)
    big = g.noise(22, 3)
    fine = g.noise(900, 3, 0.7)
    cav = g.cavity(0.0030)
    vein = ((g.noise(30, 2, 0.4, stretch=(1.0, 1.0, 0.45)) - 0.5) * 2.0)
    vein = (1.0 - (vein * vein * 130.0)).clip()
    tone = hexa(look["skin"])
    red, palm = g.attr("red"), g.attr("palm")
    c = g.mix(tone, tuple(t * k for t, k in zip(tone, (1.06, 0.80, 0.76))), red * 0.40 + (n - 0.5) * 0.25)
    light = tuple(min(0.75, t * 0.55 + 0.22 * k) for t, k in zip(tone, (1.0, 0.62, 0.48)))
    c = g.mix(c, light, palm * 0.30) * (0.62 + big * 0.50)
    # Hâle inégal, veines à peine bleues sur le dos, taches, travail resté dans les plis.
    vein = vein * (1.0 - palm) * (1.0 - red * 0.8)
    c = g.mix(c, c * (0.80, 0.92, 0.98), vein * 0.40)
    c = g.mix(c, c * (0.66, 0.54, 0.46), g.noise(260, 2).step(0.66, 0.80) * 0.38)
    c = g.mix(c, c * (0.46, 0.36, 0.33), cav.step(0.06, 0.55) * 0.85)
    soot = (cav * 0.8 + g.noise(26, 5, 0.65) * 0.7).step(0.62, 0.95)
    c = g.mix(c, hexa("2c211a"), soot * 0.38)
    r = 0.70 + (n - 0.5) * 0.18 + palm * 0.05 + soot * 0.10
    h = fine * 0.00008 + g.cells(620).step(0.0, 0.7) * 0.00011 + vein * 0.00016 + n * 0.00012
    nail = g.attr("nail")
    c = g.mix(c, g.mix(c * 1.16, (0.52, 0.30, 0.25), 0.22), nail)
    c = g.mix(c, (0.50, 0.41, 0.32), g.attr("moon") * 0.55)
    r = g.mix(r, 0.46, nail)
    glove, stitch = g.attr("glove"), g.attr("stitch")
    kind = look["kind"]
    if kind == "wraps":
        gc, gr, _, gh = S.SKINS_BASE["cloth"](g, tint="93866a", scan="hessian_230", size=0.055, relief=0.00030, gain=0.55, dirt=0.9)
        gc = g.mix(gc, hexa("5f5138"), g.noise(34, 5).step(0.52, 0.78) * 0.45)
        gc = g.mix(gc, gc * (0.42, 0.36, 0.30), g.attr("seam") * 0.75)
    elif kind == "knit":
        gc, gr, _, gh = S.SKINS_BASE["cloth"](g, tint=look["glove"], scan="caban", size=0.06, relief=0.0002, gain=0.4, dirt=0.4)
        gc = gc * (0.70 + g.noise(500, 2) * 0.6)
    else:
        gc, gr, _, gh = S.SKINS_BASE["leather"](g, tint=look["glove"], size=0.075, gloss=0.50, worn=0.9)
        if look.get("patch"):
            pc = S.SKINS_BASE["leather"](g, tint=look["patch"], size=0.06, gloss=0.46, worn=1.0)[0]
            gc = g.mix(gc, pc, g.attr("patch").step(0.3, 0.7))
        gc = g.mix(gc, gc * 0.45, g.attr("seam") * 0.8)
        gh = gh + g.noise(120, 5, 0.6, stretch=(1.0, 0.35, 1.0)) * 0.00045
    gc = g.mix(gc, gc * 0.35, cav.step(0.12, 0.7) * 0.75)
    if look.get("seam"):
        gc = g.mix(gc, hexa(look["seam"]), stitch)
        gh = gh + stitch * 0.0003
    k = glove.step(0.4, 0.6)
    return g.mix(c, gc, k), g.mix(r, gr, k), 0.0, g.mix(h, gh, k)


def radius(z, a, wide=1.0, folds=1.0):
    """Manche : plis serrés au poignet, larges vers le coude."""
    r = np.interp(z, [0.030, 0.060, 0.12, 0.22, 0.40, 0.60], [0.0365, 0.0375, 0.0410, 0.0485, 0.060, 0.068]) * wide
    # Plis en croissant : chacun a sa place, sa pente et son pas, aucun ne fait le tour.
    f = 0.0
    for freq, slope, a0, amp, spread, c in ((96, 1.1, 0.4, 0.0040, 1.05, 0.3), (71, -1.6, 2.3, 0.0046, 0.90, 1.9), (118, 0.9, 3.9, 0.0030, 0.85, 4.0), (62, 1.9, 5.2, 0.0050, 1.00, 2.6),
                                            (141, -1.2, 1.4, 0.0022, 0.70, 5.1), (52, -0.8, 4.6, 0.0036, 1.30, 0.9), (83, 2.2, 3.1, 0.0028, 0.80, 3.3)):
        d = np.arctan2(np.sin(a - a0), np.cos(a - a0))
        f = f + amp * np.exp(-(d / spread) ** 2) * ((0.5 + 0.5 * np.sin(z * freq + slope * d + 0.8 * np.sin(z * 23 + c) + c)) ** 2.6 - 0.28)
    folds = folds(np.asarray(z)) if callable(folds) else folds
    return r + folds * f * np.clip((z - 0.045) / 0.05, 0.0, 1.5)


def cuff_tube(k, skin, z0, z1, rows, lift, sides=52, wide=1.0, inner=0.0, smooth=75, folds=1.0):
    """Tube de tissu : lift(t, a, z) écarte la peau ; `inner` : profondeur du retour intérieur."""
    a = np.linspace(0, TAU, sides, endpoint=False)
    zs = list(np.linspace(z0, z1, rows))
    rings = []
    if inner:
        r = radius(np.full(sides, z0), a, wide, folds)
        for d, off in ((inner, -0.0040), (0.0015, -0.0030), (-0.0006, -0.0012)):
            rings.append((z0 + d, r + off + np.asarray(lift(0.0, a, z0))))
    for i, z in enumerate(zs):
        rings.append((z, radius(np.full(sides, z), a, wide, folds) + np.asarray(lift(i / (rows - 1), a, z))))
    V = np.concatenate([np.stack([r * 1.05 * np.cos(a), r * 0.88 * np.sin(a), np.full(sides, z)], 1) for z, r in rings])
    F, uv = [], []
    s = 0.0
    for i in range(len(rings) - 1):
        ds = abs(rings[i + 1][0] - rings[i][0]) + 0.001
        for j in range(sides):
            F.append((i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j))
            u0, u1 = j / sides * 0.25, (j + 1) / sides * 0.25
            uv.append([(u0, s), (u1, s), (u1, s + ds), (u0, s + ds)])
        s += ds
    return k.add(skin, V, F, smooth, uv=uv)


def at_sleeve(z, a, lift=0.0, wide=1.0, folds=1.0):
    r = float(radius(np.array([z]), np.array([a]), wide, folds)[0]) + lift
    return np.array([r * 1.05 * math.cos(a), r * 0.88 * math.sin(a), z]), unit((math.cos(a) / 1.05, math.sin(a) / 0.88, 0))


def sleeve(k, look):
    o = look["sleeve"]
    zero = lambda t, a, z: 0.0 * a
    S.SKINS["sleeve"] = lambda g: S.SKINS_BASE["cloth"](g, tint=o["tint"], scan=o["cloth"], size=0.055, relief=0.00022, gain=0.8, dirt=0.6) if not o["cloth"].startswith("Leather") else S.SKINS_BASE["leather"](g, tint=o["tint"], scan=o["cloth"], size=0.12, gloss=0.42)
    S.SKINS["cuff"] = lambda g: S.SKINS_BASE["cloth"](g, tint=o["cuff"], scan="hessian_380", size=0.07, relief=0.0004, gain=0.6, dirt=0.7)
    S.SKINS["belt"] = lambda g: S.SKINS_BASE["leather"](g, tint=o.get("bracer", "4a3020"), size=0.08)
    S.SKINS["silver"] = lambda g: S.SKINS_BASE["steel"](g, tint="cfcfca", rough=0.24, rust=0.0, bright="ecebe6")
    start = 0.044
    # Sous un brassard, la manche est plaquée.
    calm = (lambda z: 1.0 - 0.95 * np.clip((z - 0.050) / 0.012, 0, 1) * np.clip((0.192 - z) / 0.012, 0, 1)) if o.get("bracer") else 1.0
    cuff_tube(k, "sleeve", start, 0.36, 66, zero, inner=0.030, folds=calm)
    with k.part("Hand", None, texel=0.45):       # le coude, presque toujours hors champ
        cuff_tube(k, "sleeve", 0.36, 0.60, 20, zero)
    if o.get("lining"):
        # Revers de caban, chemise de lin dessous, deux boutons de laiton.
        S.SKINS["lining"] = lambda g: S.SKINS_BASE["cloth"](g, tint=o["lining"], scan="cotton_jersey", size=0.08, relief=0.0002, gain=0.5)
        cuff_tube(k, "lining", 0.034, 0.0475, 5, lambda t, a, z: -0.0028 + 0.0006 * np.sin(5 * a + z * 90), inner=0.02)
        cuff_tube(k, "sleeve", start - 0.001, 0.104, 14, lambda t, a, z: 0.0034 + 0.0014 * math.sin(math.pi * min(1, t * 1.05)) - 0.0030 * (t > 0.96) + 0.0007 * np.sin(3 * a + 1), inner=0.012)
        # Passepoil de la couleur du sonneur.
        for z, l in ((0.1035, 0.0024), (0.0436, 0.0034)):
            k.sweep("cord_teal", [at_sleeve(z, a, l)[0] for a in np.linspace(0, TAU, 61)[:-1]], 0.0013, 7, closed=True)
        for z in (0.060, 0.086):
            p, n = at_sleeve(z, 2.25, 0.0050)
            k.lathe("brass", [(-0.002, 0.0074), (0.0012, 0.0080), (0.0022, 0.0076), (0.0024, 0.0062), (0.0030, 0.0052), (0.0034, 0.0030), (0.0035, 0.0)], p, n, 26)
    elif o.get("knit"):
        # Poignet de laine côtelée.
        cuff_tube(k, "cuff", 0.022, 0.064, 15, lambda t, a, z: -0.0056 + 0.0030 * t + 0.0010 * np.abs(np.sin(a * 19)) + 0.0014 * math.exp(-(t / 0.10) ** 2) + 0.0007 * math.sin(t * 9), sides=114, inner=0.012)
    elif o.get("beads"):
        cuff_tube(k, "cuff", 0.026, 0.0475, 7, lambda t, a, z: -0.0052 + 0.0025 * t + 0.0008 * np.sin(4 * a + z * 70), inner=0.02)
        cuff_tube(k, "sleeve", start - 0.001, 0.070, 8, lambda t, a, z: 0.0020 - 0.0018 * t + 0.0005 * np.sin(4 * a), inner=0.012)
    elif o.get("bracer"):
        cuff_tube(k, "cuff", 0.024, 0.0475, 7, lambda t, a, z: -0.0050 + 0.0022 * t + 0.0007 * np.sin(5 * a + z * 90), inner=0.02)
        # Brassard de cuir moulé, lacé sur l'avant-bras : il écrase les plis de la manche.
        G = 0.12
        cuff_tube(k, "belt", 0.066, 0.178, 22, lambda t, a, z: 0.0052 + 0.0012 * math.cos((t - 0.5) * 2.6), folds=G, inner=0.010)
        for z in (0.066, 0.178):
            k.sweep("belt", [at_sleeve(z, a, 0.0060, 1.0, G)[0] for a in np.linspace(0, TAU, 61)[:-1]], 0.0015, 8, closed=True)
        for z in np.linspace(0.080, 0.164, 7):
            for s in (-1, 1):
                q = [at_sleeve(z + s * (a - 1.35) * 0.018, a, 0.0074 + 0.0012 * math.cos((a - 1.35) * 5), 1.0, G)[0] for a in np.linspace(1.08, 1.62, 9)]
                k.sweep("cord", q, 0.0011, 6)
                p, n = at_sleeve(z + s * 0.0049, 1.35 + 0.27, 0.0064, 1.0, G)
                k.ring("brass", 0.0020, 0.0006, p, n, 14, 6)
        for z in (0.0705, 0.1735):
            k.stitches("cord", [at_sleeve(z, a, 0.0066, 1.0, G)[0] for a in np.linspace(0, TAU, 80)], 0.0045, 0.0006, normal=lambda q: (q[0], q[1], 0))
    elif o.get("band"):
        S.SKINS["bande"] = lambda g: S.SKINS_BASE["cloth"](g, tint=o["band"], scan="Fabric061", size=0.05, relief=0.0003, gain=0.6, dirt=0.8)
        cuff_tube(k, "belt", 0.030, 0.056, 8, lambda t, a, z: -0.0012 + 0.0006 * np.sin(4 * a), wide=1.06, inner=0.02)
        cuff_tube(k, "sleeve", start + 0.002, 0.084, 9, lambda t, a, z: 0.0030 - 0.0022 * (t > 0.95), wide=1.03, inner=0.012)
        cuff_tube(k, "bande", 0.112, 0.146, 9, lambda t, a, z: 0.0010 + 0.0008 * (0.05 < t < 0.95))
        for z in (0.1150, 0.1430):
            k.stitches("cord", [at_sleeve(z, a, 0.0020)[0] for a in np.linspace(0, TAU, 80)], 0.0052, 0.0006, normal=lambda q: (q[0], q[1], 0))
        p, n = at_sleeve(0.066, 1.9, 0.0040, 1.03)
        k.lathe("brass", [(-0.002, 0.0060), (0.0012, 0.0066), (0.0022, 0.0055), (0.0026, 0.0)], p, n, 22)
    elif o.get("fur"):
        # Poignet de fourrure : mèches courtes en éventail.
        S.SKINS["fur"] = lambda g: (g.mix(hexa("6d6962"), hexa("c4c1b8"), g.noise(70, 4).step(0.25, 0.7)) * (1.0 - g.cavity(0.004) * 0.65), 0.95, 0.0, g.noise(600, 2) * 0.0003)
        cuff_tube(k, "fur", 0.020, 0.062, 9, lambda t, a, z: -0.0010 + 0.0050 * math.sin(math.pi * t) + 0.0009 * np.sin(7 * a + z * 200), inner=0.012)
        q = np.random.default_rng(3)
        V, F = [], []
        for i in range(1500):
            a, t = q.uniform(0, TAU), q.uniform(-0.05, 1.0)
            z = 0.020 + 0.042 * t
            p, n = at_sleeve(max(z, 0.030), a, -0.0014 + 0.0050 * math.sin(math.pi * np.clip(t, 0, 1)))
            p[2] = z
            d = unit(n + np.array([0, 0, -0.55 + q.uniform(-0.5, 0.5)]) + q.normal(0, 0.28, 3))
            w = unit(np.cross(d, q.normal(size=3))) * q.uniform(0.0007, 0.0011)
            l = q.uniform(0.0065, 0.0120)
            m = p + d * l * 0.55
            tip = p + d * l + np.array([0, 0, -1]) * l * 0.35
            b = len(V)
            V += [p - w, p + w, m + w * 0.7, m - w * 0.7, tip]
            F += [(b, b + 1, b + 2, b + 3), (b + 3, b + 2, b + 4)]
        fur = k.add("fur", V, F, 80, weld=False)
        fur["kind"] = "leaf"
        for z in (0.080, 0.128):
            cuff_tube(k, "belt", z, z + 0.017, 6, lambda t, a, zz: 0.0022 + 0.0008 * (0.1 < t < 0.9))
            p, n = at_sleeve(z + 0.0085, 1.75, 0.0052)
            R = np.stack([np.cross((0, 0, 1), n), (0, 0, 1), n], 1)
            for loop in ([rounded([(-0.010, -0.012), (0.010, -0.012), (0.010, 0.012), (-0.010, 0.012)], 0.004), rounded([(-0.0065, -0.0085), (0.0065, -0.0085), (0.0065, 0.0085), (-0.0065, 0.0085)], 0.002)],):
                k.slab("silver", loop, 0.0026, p, R[:, 0], R[:, 1], 0.0009)
            k.sweep("silver", [p + R @ np.array(q) for q in ((-0.009, 0, 0.0008), (0, 0, 0.0020), (0.0085, 0, 0.0014))], 0.0011, 7)
    if o.get("beads"):
        # Chapelet de bois et de laiton du sonneur.
        for i in range(19):
            a = TAU * i / 19
            p = np.array([0.0335 * math.cos(a), 0.0262 * math.sin(a), 0.0135 + 0.004 * math.sin(a * 1.0 + 0.6)])
            k.ball("brass" if i % 6 == 0 else "walnut", 0.0052 if i % 6 else 0.0060, p, n=14)


def build(cls):
    look = H.LOOKS[cls]
    kit = Kit("hand_" + cls)
    kit.touch = []
    V, F = H.shell(look)
    V = relax(V, F, 2)
    h, masks = detail(V, F, look)
    V = V + normals(V, F) * h[:, None]
    V = relax(V, F, 1, 0.25)
    say("main sculptée :", len(V), "sommets")
    S.SKINS["hand"] = lambda g: flesh(g, look)
    kit.cur["part"] = "High"
    high = kit.add("hand", V, F, 180, weld=False)
    for name, v in masks.items():
        a = high.data.attributes.new(name, "FLOAT", "POINT")
        a.data.foreach_set("value", v.astype(np.float32))
    kit.cur["part"] = "Hand"
    sleeve(kit, look)
    return kit, look, high


def rig(low, look):
    """Squelette et poids."""
    bones = H.skeleton()
    arm = bpy.data.armatures.new("rig")
    ob = bpy.data.objects.new("Rig", arm)
    bpy.context.collection.objects.link(ob)
    select([ob])
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (parent, at, _) in bones.items():
        b = arm.edit_bones.new(n)
        b.head = Vector(G2B(at))
        b.tail = b.head + Vector((0, 0, 0.01))
        if parent:
            b.parent = arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    n = len(low.data.vertices)
    co = np.empty(n * 3)
    low.data.vertices.foreach_get("co", co)
    P = np.stack([co[0::3], co[2::3], -co[1::3]], 1)
    W = H.weights(P)
    cloth = np.array([low.data.attributes["cloth"].data[i].value for i in range(n)]) > 0.5
    for name, w in W.items():
        w = np.where(cloth, 1.0 if name == "forearm" else 0.0, w)
        g = low.vertex_groups.new(name=name)
        for i in np.nonzero(w > 0.004)[0]:
            g.add([int(i)], float(w[i]), "REPLACE")
    low.parent = ob
    m = low.modifiers.new("rig", "ARMATURE")
    m.object = ob
    return ob


def bake(cls, kit, look, high, res):
    B.paint(kit)
    use_gpu()
    s = bpy.context.scene
    s.world = bpy.data.worlds.new("noir")
    s.render.bake.margin = 6
    low = high.copy()
    low.data = high.data.copy()
    bpy.context.collection.objects.link(low)
    select([low])
    m = low.modifiers.new("d", "DECIMATE")
    m.ratio = 7600 / (2 * len(low.data.polygons))
    bpy.ops.object.modifier_apply(modifier="d")
    low["texel"] = 1.35
    low["part"], low["tiers"], low["skin"], low["kind"] = "Hand", "012", "hand", "skin"
    cloth = [o for o in kit.items if o is not high]
    B.unwrap([low] + cloth, res)
    images = {}
    for what in ("COLOR", "ORM", "LOOK"):
        im = bpy.data.images.new(what, res, res, alpha=False)
        im.colorspace_settings.name = "sRGB" if what == "COLOR" else "Non-Color"
        images[what] = im
    plain = bpy.data.materials.new("plain")
    plain.use_nodes = True
    tex = plain.node_tree.nodes.new("ShaderNodeTexImage")
    plain.node_tree.nodes.active = tex
    low.data.materials.clear()
    low.data.materials.append(plain)
    one = B.join_copy(cloth, "CLOTH")
    first = True
    for what, kind, spp in (("COLOR", "EMIT", 8), ("ORM", "EMIT", 24), ("LOOK", "NORMAL", 8)):
        s.cycles.samples = spp
        # La chair, depuis la sculpture.
        for o in cloth:
            o.hide_render = True
        one.hide_render, low.hide_render, high.hide_render = False, False, False
        S.route(high.data.materials[0], what)
        tex.image = images[what]
        bpy.ops.object.select_all(action="DESELECT")
        high.select_set(True)
        low.select_set(True)
        bpy.context.view_layer.objects.active = low
        bpy.ops.object.bake(type=kind, use_clear=True, use_selected_to_active=True, cage_extrusion=0.0022, max_ray_distance=0.0050)
        # La manche, sur elle-même.
        low.hide_render = True
        for mat in one.data.materials:
            S.route(mat, what)
            t = mat.node_tree.nodes["TARGET"]
            t.image = images[what]
            mat.node_tree.nodes.active = t
        select([one])
        bpy.ops.object.bake(type=kind, use_clear=False, use_selected_to_active=False)
        say("cuit", what)
    out = RAW / "bake"
    out.mkdir(parents=True, exist_ok=True)
    for what, im in images.items():
        im.filepath_raw = str(out / f"{kit.name}_A_{what}.png")
        im.file_format = "PNG"
        im.save()
    bpy.data.objects.remove(one)
    for o, v in [(low, 0.0)] + [(o, 1.0) for o in cloth]:
        for a in [a.name for a in o.data.attributes if a.name in ("glove", "nail", "moon", "patch", "red", "seam", "stitch", "palm")]:
            o.data.attributes.remove(o.data.attributes[a])
        a = o.data.attributes.new("cloth", "FLOAT", "POINT")
        a.data.foreach_set("value", [v] * len(o.data.vertices))
        o.data.materials.clear()
        o.data.materials.append(bpy.data.materials.get("X_skinA") or bpy.data.materials.new("X_skinA"))
    select([low] + cloth)
    bpy.ops.object.join()
    low.name = low.data.name = "Hand"
    arm = rig(low, look)
    low.data.attributes.remove(low.data.attributes["cloth"])
    bpy.data.objects.remove(high)
    select([low, arm])
    path = out / f"{kit.name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_yup=True, export_vertex_color="NONE", export_animations=False, export_skins=True, export_all_influences=False)
    json.dump({"scale": look["scale"]}, open(out / f"{kit.name}.json", "w"))
    say("export", path.name, path.stat().st_size // 1024, "Ko,", sum(p.loop_total - 2 for p in low.data.polygons), "triangles")


def look_at(cls, kit, opt):
    B.paint(kit)
    B.world()
    s = bpy.context.scene
    s.cycles.samples = 48
    s.cycles.use_denoising = True
    s.view_settings.view_transform = "AgX"
    s.render.resolution_x, s.render.resolution_y = 1000, 700
    s.render.image_settings.file_format = "JPEG"
    for v, eye, up in (("dos", (-0.13, 0.30, 0.22), (0, 1, 0)), ("paume", (0.10, 0.02, -0.36), (0, 1, 0))):
        cam = bpy.data.cameras.new(v)
        ob = bpy.data.objects.new(v, cam)
        bpy.context.collection.objects.link(ob)
        cam.angle = math.radians(40)
        cam.clip_start = 0.01
        eye = np.array(eye)
        f = unit(np.array((0.0, -0.01, -0.03 if v == 'paume' else 0.005)) - eye)
        x = unit(np.cross(f, up))
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = G2B(x), G2B(np.cross(x, f)), G2B(-f), G2B(eye)
        ob.matrix_world = Matrix(M.tolist())
        s.camera = ob
        s.render.filepath = str(RAW / "look" / f"main_{cls}_{v}.jpg")
        bpy.ops.render.render(write_still=True)
    say("images main", cls)


if __name__ == "__main__":
    words, opt = args()
    for c in words[0].split(","):
        use = build(c)
        use_gpu()
        if words[1] == "look":
            look_at(c, use[0], opt)
        else:
            bake(c, *use, int(opt.get("res", 1024)))
