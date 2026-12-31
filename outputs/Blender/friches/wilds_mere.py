"""L'Arbre-mère: a colossal hollow tree, drawn as a distance field on the real relief of its clearing.

    python wilds_mere.py wood <raw folder>       trunk, roots, limbs, twigs, sprays and far silhouette
    python wilds_mere.py works <raw folder>      stairs, platforms, hut (needs the field saved by `wood`)

Frame: x east, z south, y above the ground of the place. Angles turn from east to south.
"""
import json
import sys
import time
from pathlib import Path

import itertools
import numpy as np
import shapely

from wilds_kit import (TAU, UP, Chain, Field, Land, bark_mesh, bough, cut, merge, noise, save_raw, smooth, spline, twig_mesh, unit, vec)

SEED = 71
BOWL = 40.0            # floor of the hollow crown, where the great limbs part
DOOR = 20.0            # degrees: the great crack, towards the huts of the hunters
STAIR = 118.0


def polar(deg, r, y=0.0):
    a = np.radians(deg)
    return vec(np.cos(a) * r, y, np.sin(a) * r)


# Girth of the trunk by height.
GIRTH = np.array([[-4, 9.6], [0, 8.8], [3, 7.9], [8, 7.1], [15, 6.6], [24, 6.3], [32, 6.7], [38, 7.7], [41, 8.0], [43.5, 7.6]])
# Wide enough for a stair along the wall and a well of light one can glide down.
HOLLOW = np.array([[-2, 5.0], [0, 5.2], [3, 5.3], [8, 4.9], [14, 4.2], [20, 3.8], [28, 3.6], [36, 3.6], [44, 3.7]])

# [angle, kind, length, wander]
ROOTS = [(-7, "arch", 25, 10), (47, "arch", 27, -8), (78, "low", 33, 14), (104, "arch", 24, 6), (140, "ramp", 34, 10), (172, "low", 30, -12),
         (203, "arch", 26, 8), (234, "low", 34, 12), (262, "arch", 25, -10), (290, "low", 31, 10), (322, "ramp", 35, -8)]
# Limbs worn into paths: [angle, length, rise, bend in degrees]
PATHS = [(74, 40, 2.2, 16), (356, 38, 3.0, -14), (246, 37, 2.6, 12)]
# Other limbs: [angle, start height, length, elevation, bend]
# Two tiers with sky between them: wide low limbs, then steeper ones.
LIMBS = [(32, 33, 50, 15, 18), (112, 30, 48, 12, -20), (152, 34, 50, 17, 14), (196, 31, 49, 12, 16), (284, 32, 51, 14, 14), (322, 34, 48, 17, -16),
         (222, 38, 54, 33, -10), (52, 38, 53, 35, -8), (172, 39, 51, 37, 10), (300, 39, 54, 34, 8), (8, 38, 51, 31, 10)]
# Leaders around the well of light: [angle, height, lean outwards]
LEADERS = [(96, 101, 18.0), (208, 91, 24.0), (330, 95, 22.0)]
# The old head of the tree, struck and silvered, above the leaves: [angle, height, lean]
SPAR = (268, 110, 19.0)
WATCH, REST, NEST = 57.5, 73.5, 88.0           # floors of the tallest leader
RIBS = 16


def girth(y):
    return np.interp(y, GIRTH[:, 0], GIRTH[:, 1])


def axis_x(y):
    return 0.9 * np.sin(np.clip(y, 0, 60) / 17.0)


def axis_z(y):
    return -0.8 * np.sin(np.clip(y, 0, 60) / 23.0 + 0.4) + 0.31


def braid(c, kind, land, seed):
    """Cords that run along a great root like muscles, then leave it one by one and dive into the ground."""
    rng, out = np.random.default_rng(seed), []
    n = len(c.p)
    lying = [(-14, 0.52, 1), (48, 0.50, 1), (-62, 0.48, -1), (108, 0.42, 1), (-118, 0.42, -1), (168, 0.40, 1)]
    for turn, share, hand in (lying if kind != "ramp" else [(100, 0.42, 1), (-100, 0.42, -1), (140, 0.45, 1), (-140, 0.45, -1), (180, 0.4, 1)]):
        part = rng.uniform(0.42, 0.86) * n              # where it goes its own way
        lean, k0 = rng.uniform(0.5, 1.1), int(rng.integers(0, 3))
        pts = []
        for i in range(k0, n):
            d, r = c.d[i], c.r[i]
            up = unit(UP - d * (d @ UP))
            side = np.cross(d, up)
            s = i * 0.9
            w = noise(np.array([[s * 0.13, turn * 0.1, seed]]), 5)[0]
            a = np.radians(turn + w * (75 if kind != "ramp" else 25))
            away = max(0.0, i - part) * 0.9
            size = r * share * (1 + 0.5 * noise(np.array([[s * 0.21, turn * 0.2, seed + 3]]), 6)[0])
            q = c.p[i] + (np.cos(a) * up + np.sin(a) * side) * r * (0.84 if kind != "ramp" else 0.80)
            q = q + side * hand * lean * away ** 1.15 * (1 + 0.6 * w)
            if away > 0:
                g = float(land(q[0], q[2]))
                q[1] = q[1] * (1 - smooth(0, 5, away)) + (g + size * 0.25 - 0.10 * max(0, away - 4)) * smooth(0, 5, away)
                size *= 1 - 0.75 * smooth(0, 13, away)
            pts.append([*q, max(size, 0.10)])
            if away > 13:
                break
        pts = np.array(pts)
        if len(pts) > 4:
            q = spline(pts[::2], 0.8)
            out.append(Chain(q[:, :3], q[:, 3], blend=0.42, kind="root"))
    return out


def runners(land):
    """Small roots between the great ones, hugging the ground."""
    rng, out = np.random.default_rng(907), []
    great = np.array([r[0] for r in ROOTS])
    for k in range(20):
        deg = k * 18 + rng.uniform(-5, 5)
        if min(abs((deg - d + 180) % 360 - 180) for d in (DOOR, DOOR + 178)) < 15:
            continue
        L, w, bend, pts = rng.uniform(9, 19), rng.uniform(0.5, 0.95), rng.uniform(-22, 22), []
        for u in np.linspace(0, 1, 9):
            a = deg + bend * u + 9 * np.sin(u * 7 + k)
            p = polar(a, 7.2 + L * u)
            g = float(land(p[0], p[2]))
            pts.append([p[0], g + 2.6 * (1 - u) ** 6 + w * 0.35 * np.sin(u * 9 + k * 2) - 0.75 * u ** 4, p[2], w * (1.25 - u)])
        s = spline(np.array(pts), 0.7)
        out.append(Chain(s[:, :3], s[:, 3], blend=0.7, kind="root"))
    return out


def roots(land, rng):
    out = []
    for deg, kind, length, wander in ROOTS:
        if kind == "arch":
            hs = rng.uniform(8.0, 9.8)
            prof = [(4.0, hs - 1.2, 2.1), (8.0, hs, 2.0), (12.5, hs * 0.86, 1.65), (17.0, hs * 0.50, 1.4), (length - 4.5, 0.75, 1.25), (length, 0.05, 1.0), (length + 5, -0.1, 0.7), (length + 10, -1.4, 0.4)]
        elif kind == "ramp":
            prof = [(4.0, 6.6, 2.2), (8.5, 6.9, 2.1), (13.0, 5.3, 1.8), (18.0, 3.5, 1.55), (23.0, 1.85, 1.35), (28.0, 0.35, 1.2), (length, -0.55, 1.0), (length + 5, -1.7, 0.6)]
        else:
            prof = [(4.0, 3.4, 2.5), (8.5, 2.7, 2.1), (13.0, 1.2, 1.6), (18.0, 0.45, 1.25), (24.0, 0.1, 0.95), (length, -0.2, 0.7), (length + 5, -1.3, 0.4)]
        q = []
        for r, y, w in prof:
            t = max(0.0, r - 7.0) / length
            a = deg + wander * t + (rng.uniform(-3, 3) if r > 9 and kind != "ramp" else 0) * t * 2
            p = polar(a, r)
            q.append([p[0] + axis_x(0), y + (float(land(p[0], p[2])) if r > 14 else 0.0) * smooth(14, 22, r), p[2] + axis_z(0), w])
        s = spline(np.array(q), 0.9)
        s[:, 1] += noise(s[:, :3] * 0.22, SEED + int(deg)) * (0.45 if kind != "ramp" else 0.12) * smooth(9, 14, np.hypot(s[:, 0], s[:, 2]))
        main = Chain(s[:, :3], s[:, 3], blend=1.5 if kind != "low" else 2.0, kind="root", flat=0.45 if kind == "ramp" else 0.0)
        out.append(main)
        out += braid(main, kind, land, int(deg) + 400)
        # Rootlets leaving the big ones close to the ground.
        if kind != "ramp":
            for _ in range(2):
                k = rng.integers(int(len(s) * 0.5), int(len(s) * 0.8))
                d = unit(s[k + 1, :3] - s[k, :3])
                side = np.cross(d, UP) * rng.choice([-1, 1])
                L, w = rng.uniform(5, 10), s[k, 3] * 0.55
                pts = []
                for j, u in enumerate(np.linspace(0, 1, 5)):
                    p = s[k, :3] + d * L * u * 0.7 + side * L * u * 0.75
                    ground = float(land(p[0], p[2]))
                    p[1] = p[1] * (1 - smooth(0, 0.6, u)) + (ground - 0.15 - 1.0 * smooth(0.7, 1, u)) * smooth(0, 0.6, u)
                    pts.append([*p, w * (1 - 0.6 * u)])
                b = spline(np.array(pts), 0.8)
                out.append(Chain(b[:, :3], b[:, 3], blend=0.8, kind="root"))
    # Two roots wound round the spring hold its water.
    for k, (R, r, h) in enumerate(((2.45, 0.36, 0.10), (2.75, 0.27, 0.30))):
        t = np.arange(0, 400, 16.0)
        w = np.stack([noise(np.stack([np.cos(np.radians(t)) * 1.3, np.sin(np.radians(t)) * 1.3, t * 0 + k * 7 + j], 1), 11) for j in range(3)], 1)
        a = np.radians(t + 40 * k)
        rr = R + 0.45 * w[:, 0] + 0.012 * np.maximum(t - 330, 0)
        p = np.stack([0.3 + np.cos(a) * rr, h + 0.35 * w[:, 1] - 0.012 * np.maximum(t - 330, 0), 0.2 + np.sin(a) * rr], 1)
        p[:, 1] += [float(land(x, z)) for x, z in p[:, [0, 2]]]
        out.append(Chain(p, r * (1 + 0.35 * w[:, 2]), blend=0.35, kind="ring"))
    return out + runners(land)


def limb(start, deg, elevation, length, r0, r1, bend, rng, sag=0.0, step=1.4, wave=0.10, lift=0.0):
    """A living limb: leaves along `deg`, bends, wavers, and turns back up to the light at its tip."""
    p, pts = np.asarray(start, float).copy(), []
    n = int(length / step) + 1
    seed = int(rng.integers(1000))
    for i in range(n):
        u = i / max(n - 1, 1)
        pts.append([*p, r0 + (r1 - r0) * u ** 0.85])
        w = noise(np.array([[i * step * 0.11, 3.0, seed], [i * step * 0.11, 9.0, seed + 5]]), 7)
        a = np.radians(deg + bend * u + w[0] * 60 * wave * 2.2)
        e = np.radians(elevation - sag * np.sin(np.pi * u) + lift * u * u + w[1] * 45 * wave * 2.0)
        p = p + step * vec(np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e))
    return np.array(pts)


def crown(rng):
    """Every limb above the bowl: thick ones for the field, thin ones as tubes, and where the leaves sit."""
    thick, thin, tips, walks = [], [], [], []

    def branch_out(q, count, size, first=0.3, up=14.0, leader=False):
        n = len(q)
        for k in range(count):
            u = first + (0.97 - first) * (k + rng.uniform(0.2, 0.8)) / count
            if leader:
                # Whorls: three rounds of branches, with bare wood and sky between them.
                ring_of = min(2, k * 3 // count)
                u = [0.50, 0.72, 0.88][ring_of] + rng.uniform(-0.03, 0.03)
            i = min(int(u * (n - 1)), n - 2)
            d = unit(q[i + 1, :3] - q[i, :3])
            head = np.degrees(np.arctan2(d[2], d[0]))
            turn = (k * 137.5 + rng.uniform(-18, 18) if leader else (1 if k % 2 else -1) * rng.uniform(38, 72))
            L = size * rng.uniform(0.75, 1.2) * (1.12 - 0.55 * u if not leader else [0.85, 0.95, 0.80][ring_of])
            r = min(q[i, 3] * 0.62, 0.62)
            s = limb(q[i, :3], head + turn, rng.uniform(up - 5, up + 7), L, r, 0.13, rng.uniform(-30, 30), rng, step=1.3, wave=0.12, lift=8)
            thin.append(Chain(s[:, :3], s[:, 3], kind="twig"))
            m = len(s)
            for j in range(4):
                v = [0.40, 0.58, 0.76, 0.92][j] + rng.uniform(-0.05, 0.05)
                b = min(int(v * (m - 1)), m - 2)
                e = unit(s[b + 1, :3] - s[b, :3])
                h = np.degrees(np.arctan2(e[2], e[0])) + (1 if j % 2 else -1) * rng.uniform(35, 65)
                t = limb(s[b, :3], h, rng.uniform(-2, 13), L * rng.uniform(0.30, 0.5), s[b, 3] * 0.6, 0.05, rng.uniform(-25, 25), rng, step=1.2, wave=0.14, lift=6)
                thin.append(Chain(t[:, :3], t[:, 3], kind="twig"))
                tips.append([*t[-1, :3], rng.uniform(0.62, 0.95)])
            tips.append([*s[-1, :3], rng.uniform(0.75, 1.05)])

    for deg, length, rise, bend in PATHS:
        p = polar(deg, 2.6, BOWL - 1.05)
        q = limb(p, deg, np.degrees(np.arctan(rise * 1.6 / length)), length, 2.15, 0.95, bend, rng, sag=-3.0, wave=0.05, lift=-9.0)
        q[-4:, 3] *= [0.92, 0.80, 0.68, 0.55]
        # Beyond its floor the limb lives on, in two green arms.
        for side in (-1, 1):
            s = limb(q[-2, :3], deg + bend + side * 24, 16, rng.uniform(11, 14), 0.55, 0.10, side * 16, rng, step=1.3, wave=0.12, lift=12)
            thin.append(Chain(s[:, :3], s[:, 3], kind="twig"))
            for j in (0.55, 0.78, 1.0):
                e = s[int(j * (len(s) - 1)), :3]
                tips.append([*(e + vec(rng.uniform(-2, 2), 0.4, rng.uniform(-2, 2)) * (1.1 - j)), rng.uniform(0.6, 0.85)])
        thick.append(Chain(q[:, :3], q[:, 3], blend=1.6, kind="path", flat=0.45))
        walks.append(q)
        # Leaves well above and below the path, never across it.
        for k in range(6):
            u = 0.34 + k * 0.115
            i = int(u * (len(q) - 1))
            side = 1 if k % 2 else -1
            s = limb(q[i, :3], deg + bend * u + side * rng.uniform(48, 80), rng.uniform(-6, 26), rng.uniform(9, 14), 0.6, 0.12, side * 14, rng, step=1.3, wave=0.12, lift=16)
            thin.append(Chain(s[:, :3], s[:, 3], kind="twig"))
            for j in (0.7, 1.0):
                tips.append([*s[int(j * (len(s) - 1)), :3], rng.uniform(0.7, 0.95)])
    for deg, y, length, elevation, bend in LIMBS:
        q = limb(polar(deg, 3.4, y - 1.5), deg, elevation, length, 1.95, 0.42, bend, rng, sag=8, wave=0.11, lift=12)
        thick.append(Chain(q[:, :3], q[:, 3], blend=1.7, kind="limb"))
        branch_out(q, 8 if elevation < 30 else 6, 15.0, first=0.40 if elevation < 30 else 0.46, up=7.0)
    for deg, top, lean in LEADERS:
        a = polar(deg, 5.6, BOWL - 2.5)
        mid = polar(deg + 12, 5.2 + lean * 0.35, BOWL + (top - BOWL) * 0.45)
        end = polar(deg + 30, lean + 3, top)
        q = spline(np.array([[*a, 2.5], [*(a + vec(0, 7, 0)), 2.0], [*mid, 1.35], [*end, 0.45]]), 1.3)
        q[:, [0, 2]] += np.stack([noise(np.stack([q[:, 1] * 0.10, q[:, 1] * 0 + s, q[:, 1] * 0], 1), 31) for s in (deg, deg + 50)], 1) * 1.4 * smooth(BOWL + 3, BOWL + 14, q[:, 1])[:, None]
        thick.append(Chain(q[:, :3], q[:, 3], blend=1.6, kind="leader"))
        branch_out(q, 17, 26.0, up=8.0, leader=True)
        tips.append([*q[-1, :3], 0.9])
    # The dead head: bare wood forking like antlers.
    deg, top, lean = SPAR
    a = polar(deg, 5.4, BOWL - 2.5)
    q = spline(np.array([[*a, 2.3], [*(a + vec(0, 8, 0) + polar(deg, 1.5)), 1.9], [*polar(deg + 5, 5.4 + lean * 0.42, BOWL + 26), 1.35], [*polar(deg - 3, 5.4 + lean * 0.7, BOWL + 44), 0.85], [*polar(deg + 4, 5.4 + lean, top), 0.12]]), 1.2)
    q[:, [0, 2]] += np.stack([noise(np.stack([q[:, 1] * 0.13, q[:, 1] * 0 + s, q[:, 1] * 0], 1), 37) for s in (3, 60)], 1) * 1.3 * smooth(BOWL + 6, BOWL + 16, q[:, 1])[:, None]
    thick.append(Chain(q[:, :3], q[:, 3], blend=1.3, kind="spar", bare=1.0))
    for k, u in enumerate((0.40, 0.50, 0.58, 0.67, 0.74, 0.82, 0.89, 0.94)):
        i = int(u * (len(q) - 1))
        s = limb(q[i, :3], k * 137 + 20, rng.uniform(18, 40), (15 - 11 * u) * rng.uniform(0.9, 1.3), q[i, 3] * 0.52, 0.05, rng.uniform(-50, 50), rng, step=0.9, wave=0.30, lift=38)
        (thick if u < 0.6 else thin).append(Chain(s[:, :3], s[:, 3], blend=0.5, kind="spar", bare=1.0))
        for j in (0.45, 0.7):
            b = int(j * (len(s) - 1))
            t = limb(s[b, :3], k * 137 + 20 + (60 if j < 0.5 else -50), rng.uniform(25, 55), len(s) * 0.9 * 0.42, s[b, 3] * 0.6, 0.03, rng.uniform(-40, 40), rng, step=0.8, wave=0.3, lift=25)
            thin.append(Chain(t[:, :3], t[:, 3], kind="spar", bare=1.0))
    # Open sky round the crow's nest.
    lead = next(c for c in thick if c.kind == "leader")
    tips = np.array(tips)
    away = np.hypot(tips[:, 0] - lead.p[-1][0], tips[:, 2] - lead.p[-1][2])
    tips = tips[~((tips[:, 1] > NEST - 3.4) & (away < 26)) & ~((tips[:, 1] > NEST - 7) & (away < 6))]
    # Every other bough carries a smaller one, lower or higher: the head is full from afar, never flat.
    more = tips[rng.random(len(tips)) < 0.55]
    turn = rng.uniform(0, TAU, len(more))
    more = more + np.stack([np.cos(turn) * 3.0, rng.uniform(-2.2, 1.6, len(more)), np.sin(turn) * 3.0, more[:, 3] * 0], 1)
    more[:, 3] *= 0.78
    more = more[np.hypot(more[:, 0], more[:, 2]) > 13]
    return thick, thin, np.concatenate([tips, more]), walks


def trunk_shape(root_angles):
    """A trunk made of old stems grown into one another: round ribs, deep creases, burls."""
    lobes = np.radians(np.array(root_angles, float))
    rng = np.random.default_rng(1207)
    # A rib above each root, the others fill the widest gaps.
    ribs = list(np.sort(lobes % TAU))
    while len(ribs) < RIBS:
        gaps = np.diff(ribs + [ribs[0] + TAU])
        k = int(np.argmax(gaps))
        ribs.insert(k + 1, ribs[k] + gaps[k] * rng.uniform(0.42, 0.58))
    kin = [(a, rng.uniform(0.27, 0.37), rng.uniform(0.84, 1.10), rng.uniform(0, TAU, 3)) for a in ribs]
    burls = [(polar(d, g, y) + vec(axis_x(y), 0, axis_z(y)), r) for d, y, r, g in
             ((168, 15.5, 1.5, 6.9), (188, 26.5, 1.9, 6.6), (52, 27.0, 1.6, 6.5), (74, 24.0, 1.0, 6.9), (300, 27.5, 1.4, 6.6), (344, 25.0, 1.9, 6.4), (128, 21.0, 1.7, 6.5),
              (142, 28.5, 1.1, 6.6), (222, 31.0, 1.4, 6.9), (104, 33.0, 1.5, 7.1), (12, 32.5, 1.5, 7.0), (274, 33.5, 1.3, 7.2), (156, 5.5, 1.3, 8.0), (226, 12.0, 1.3, 7.0))]

    def shell(x, y, z):
        dx, dz = x - axis_x(y), z - axis_z(y)
        r = np.sqrt(dx * dx + dz * dz)
        a = np.arctan2(dz, dx) - 0.010 * y
        R = girth(y)
        swell = 0.0
        for k in lobes:
            q = np.angle(np.exp(1j * (a - k)))
            swell = swell + np.exp(-(q / 0.17) ** 2)
        amp = 0.30 * np.exp(-np.maximum(y, 0) / 8.5) + 0.10 * np.exp(-np.maximum(y, 0) / 40)
        best = 0.0
        for a0, half, w, ph in kin:
            q = a - a0 - 0.13 * np.sin(y * 0.105 + ph[0]) - 0.05 * np.sin(y * 0.29 + ph[1])
            q = np.angle(np.exp(1j * q)) / half
            best = np.maximum(best, w * (1 + 0.10 * np.sin(y * 0.21 + ph[2])) * np.sqrt(np.clip(1 - q * q, 0, 1)))
        deep = np.interp(y, [-4, 0, 6, 16, 30, 43], [2.0, 2.2, 1.9, 1.55, 1.6, 1.9])
        R = R * (1 + amp * (swell - 0.45)) + deep * (best - 0.88)
        d = (r - R) * 0.80
        for c, b in burls:
            e = np.sqrt((x - c[0]) ** 2 + ((y - c[1]) * 0.8) ** 2 + (z - c[2]) ** 2)
            e = e - b * (1 + 0.16 * np.sin(x * 2.3 + z * 1.9) * np.sin(y * 2.1 + x))
            h = np.maximum(1.3 - np.abs(d - e), 0) / 1.3
            d = np.minimum(d, e) - h * h * 1.3 * 0.25
        return np.maximum(d, y - 43.0)
    return shell


def hollow(x, y, z):
    dx, dz = x - axis_x(y), z - axis_z(y)
    a = np.arctan2(dz, dx)
    R = np.interp(y, HOLLOW[:, 0], HOLLOW[:, 1])
    R = R * (1 + 0.09 * np.cos(a * 5 + y * 0.21) + 0.06 * np.cos(a * 9 - y * 0.34) + 0.05 * np.sin(y * 0.9 + a * 2))
    return np.maximum(np.sqrt(dx * dx + dz * dz) - R, -1.6 - y)


def crack(deg, half, height, inner=2.5, outer=16.0, bend=0.0):
    """A split in the trunk: tall pointed opening along a radius."""
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))

    def fn(x, y, z):
        along = x * c + z * s
        across = -x * s + z * c - bend * np.sin(np.clip(y, 0, 20) * 0.5)
        w = half * np.clip(1 - np.clip(y, 0, 99) / height, 0, 1) ** 0.62
        return np.maximum(np.maximum((np.abs(across) - w) * 0.8, inner - along), along - outer)
    return fn


def bore(a, b, ra, rb):
    """Round hole left by a fallen limb, from a (inside) to b (outside)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    e = b - a

    def fn(x, y, z):
        px, py, pz = x - a[0], y - a[1], z - a[2]
        t = np.clip((px * e[0] + py * e[1] + pz * e[2]) / (e @ e), 0, 1)
        return np.sqrt((px - t * e[0]) ** 2 + (py - t * e[1]) ** 2 + (pz - t * e[2]) ** 2) - (ra + (rb - ra) * t)
    return fn


LANDING, HUT = 7.95, 22.2          # floors of the two great platforms round the trunk
GATE = 268.0                       # way into the hollow, on the upper one
KNOTS = [(232, 14.5, 1.25, 4.0), (STAIR + 4, LANDING + 1.35, 1.45, 0.3), (GATE, HUT + 1.25, 1.55, 0.3), (60, 31.0, 1.3, 3.0), (330, 13.0, 1.1, 3.0)]


def passage(f, q, r0=4.3, r1=12.6, half=1.0, high=3.3):
    """Way worn through the lip of the crown, from the floor of the bowl up to the back of a great limb."""
    r = np.hypot(q[:, 0], q[:, 2])
    k = int(np.searchsorted(r, r1))
    up = f.top(q[k, 0], q[k, 2], q[k, 1] + 3.0) or q[k, 1] + 1.0
    p = np.array([polar(np.degrees(np.arctan2(q[0, 2], q[0, 0])), r0), *q[(r > r0 + 0.8) & (r < r1), :3], q[k, :3]])
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p[:, [0, 2]], axis=0).T))])
    level = np.interp(run / run[-1], [0, 0.16, 1], [BOWL - 0.02, BOWL + 0.02, up - 0.05])

    def fn(x, y, z):
        best, floor = None, None
        for a, b, ya, yb in zip(p[:-1], p[1:], level[:-1], level[1:]):
            ex, ez = b[0] - a[0], b[2] - a[2]
            t = np.clip(((x - a[0]) * ex + (z - a[2]) * ez) / (ex * ex + ez * ez), 0, 1)
            d = np.sqrt((x - a[0] - t * ex) ** 2 + (z - a[2] - t * ez) ** 2)
            y0 = ya + (yb - ya) * t
            if best is None:
                best, floor = d, y0
            else:
                near = d < best
                best, floor = np.where(near, d, best), np.where(near, y0, floor)
        # An arch rather than a trench: narrower at the top.
        return np.maximum(best - half + 0.30 * np.maximum(y - floor - 1.6, 0), np.maximum(floor - y, y - floor - high))
    lo, hi = p.min(0) - 2, p.max(0) + 2
    f.carve((lo[0], BOWL - 1.5, lo[2]), (hi[0], up + high + 1.5, hi[2]), fn, 0.25)


def lead_stair(thick):
    """The stair round the tallest leader: axis and radius at a height, floor of the steps at an angle."""
    c = next(c for c in thick if c.kind == "leader")
    return lambda y: (np.interp(y, c.p[:, 1], c.p[:, 0]), np.interp(y, c.p[:, 1], c.p[:, 2]), np.interp(y, c.p[:, 1], c.r))


GUET = (-105, -1000)            # first angle and turn of that stair


def build_field(h=0.27):
    land, rng = Land("mere"), np.random.default_rng(SEED)
    rts = roots(land, rng)
    thick, thin, tips, walks = crown(rng)
    f = Field((-54, -4.2, -54), (54, 111, 54), h)
    trunk = Chain(np.stack([axis_x(ys := np.arange(-6.0, 43.1, 1.5)), ys, axis_z(ys)], 1), girth(ys), kind="trunk")
    f.add((-15, -5, -15), (15, 44, 15), trunk_shape([r[0] for r in ROOTS]), 0.5)
    for c in rts + thick:
        if c.kind != "ring":
            f.chain(c)
    # The bowl, then the well under it, then the doors and the knots.
    f.carve((-9, BOWL - 2, -9), (9, BOWL + 12, 9), lambda x, y, z: np.maximum(np.sqrt((x - axis_x(BOWL)) ** 2 + (z - axis_z(BOWL)) ** 2) - (4.9 + 0.35 * np.maximum(y - BOWL, 0)), BOWL - y), 1.2)
    f.carve((-7, -2, -7), (7, BOWL + 4, 7), hollow, 0.7)
    f.carve((-17, -2, -17), (17, 9, 17), crack(DOOR, 2.1, 7.6, bend=0.35), 0.6)
    f.carve((-17, -2, -17), (17, 7, 17), crack(DOOR + 178, 1.35, 4.6, bend=-0.3), 0.5)
    for deg, y, r, tilt in KNOTS:
        o = vec(axis_x(y), 0, axis_z(y))
        a, b = o + polar(deg, 1.0, y), o + polar(deg, 13.0, y + tilt)
        f.carve(np.minimum(a, b) - 3, np.maximum(a, b) + 3, bore(a, b, r, r * 1.35), 0.5)
    for c in rts:
        if c.kind == "ring":
            f.chain(c)
    for q in walks:
        passage(f, q)
    stem = lead_stair(thick)

    def winding(x, y, z):
        cx, cz, r = stem(np.clip(y, BOWL, 70))
        d = np.sqrt((x - cx) ** 2 + (z - cz) ** 2)
        a = (GUET[0] - np.degrees(np.arctan2(z - cz, x - cx))) % 360
        out = np.full(np.broadcast(x, y, z).shape, 9.0)
        for turn in (0, 360, 720):
            floor = BOWL + 0.1 + (WATCH - BOWL - 0.1) * np.clip((a + turn) / -GUET[1], 0, 1)
            out = np.minimum(out, np.maximum(floor - 0.32 - y, y - floor - 2.9))
        return np.maximum(out, np.maximum(d - r - 2.6, r + 0.06 - d))
    c = stem(BOWL + 6)
    f.carve((c[0] - 7, BOWL - 0.5, c[1] - 7), (c[0] + 7, WATCH + 3, c[1] + 7), winding, 0.2)
    return land, f, [trunk] + rts + thick, thin, tips, walks


def ground_faces(land, reach=60, step=3.0):
    g = np.arange(-reach, reach + 0.1, step)
    x, z = np.meshgrid(g, g, indexing="ij")
    p = np.stack([x, land(x, z), z], -1)
    a, b, c, d = p[:-1, :-1], p[1:, :-1], p[1:, 1:], p[:-1, 1:]
    return np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])


def wood(folder):
    t0 = time.time()
    land, f, chains, thin, tips, walks = build_field()
    print(f"champ {f.f.shape} en {time.time() - t0:.0f} s")
    trunk = chains[0]

    def dead(v):
        r = np.hypot(v[:, 0] - axis_x(v[:, 1]), v[:, 2] - axis_z(v[:, 1]))
        R = girth(v[:, 1])
        return smooth(0.90, 0.72, r / R) * (v[:, 1] < BOWL - 0.3)
    g = bark_mesh(f, chains, furrow=0.30, wave=0.95, dead=dead, seed=SEED, ground=ground_faces(land), keep=lambda c: c[:, 1] > land(c[:, 0], c[:, 2]) - 1.2, twist=0.004)
    print(f"écorce {len(g['tri'])} triangles, {time.time() - t0:.0f} s")
    c = g["pos"][g["tri"]].mean(1)
    r = np.hypot(c[:, 0], c[:, 2])
    zone = np.where((c[:, 1] < 13), 0, np.where((r < 12.5) & (c[:, 1] < BOWL + 4), 1, 2 + ((np.arctan2(c[:, 2], c[:, 0]) / TAU % 1) * 4).astype(int)))
    # The foot of the tallest leader apart: one climbs round it, its collisions must be close to the wood.
    cx, cz, rs = lead_stair(chains)(np.clip(c[:, 1], BOWL, WATCH + 3))
    zone = np.where((c[:, 1] > BOWL + 1) & (c[:, 1] < WATCH + 4) & (np.hypot(c[:, 0] - cx, c[:, 2] - cz) < rs + 2.9), 6, zone)
    names = ["mere_pied", "mere_fut", "mere_br0", "mere_br1", "mere_br2", "mere_br3", "mere_guide"]
    for k, name in enumerate(names):
        save_raw(folder, name, {"bark": cut(g, zone == k)}, solid_triangles=[12000, 11000, 4000, 4000, 4000, 4000, 5000][k], keep=[74000, 46000, 16000, 16000, 16000, 16000, 12000][k], lod_over=8000)
    save_raw(folder, "mere_rameaux", {"bark": twig_mesh(thin, 6)}, lod_over=3000, keep=26000)
    # Leaves: a few masses, instanced on every tip with a level of detail.
    for i in range(3):
        leaves, sticks = bough(300 + i, 4.4, 0.40, 104, (1.9, 2.7), nu=2, nv=2, twigs=8)
        save_raw(folder, f"mere_houppe{i}", {"leaf": leaves, "bark": sticks}, lod_over=10 ** 9)
        leaves, _ = bough(300 + i, 4.4, 0.40, 60, (3.0, 4.0), nu=1, nv=1, twigs=0, bow=0.1)
        save_raw(folder, f"mere_houppe{i}_loin", {"leaf": leaves}, lod_over=10 ** 9)
    # Far silhouette: trunk and limbs as plain tubes, a handful of large sprays per tip.
    low = [Chain(c.p[::4] if len(c.p) > 9 else c.p[[0, -1]], c.r[::4] if len(c.p) > 9 else c.r[[0, -1]]) for c in chains[1:] if c.kind in ("limb", "leader", "path", "spar") or (c.kind == "root" and c.blend >= 1.5)]
    ys = np.array([-2, 1, 4, 9, 18, 28, 36, 42.0])
    low.append(Chain(np.stack([axis_x(ys), ys, axis_z(ys)], 1), girth(ys) * np.array([1.35, 1.25, 1.12, 1, 1, 1, 1, 1])))
    tufts = []
    rng = np.random.default_rng(5)
    for x, y, z, s in tips:
        leaves, _ = bough(int(rng.integers(1 << 30)), 4.7 * s, 0.42, 9, (5.2, 6.8), nu=1, nv=1, twigs=0, bow=0.05, hollow=0.2)
        leaves["pos"] = leaves["pos"] + vec(x, y + 0.6, z)
        tufts.append(leaves)
    save_raw(folder, "mere_loin", {"leaf": merge(tufts), "bark": twig_mesh(low, 7)}, lod_over=10 ** 9)
    np.savez_compressed(folder + "/mere_champ.npz", f=f.f[::2, ::2, ::2].astype(np.float16), low=f.low, h=f.h * 2)
    layout = {"tips": np.round(tips, 2).tolist(), "walks": [np.round(w, 2).tolist() for w in walks], "y0": round(land.y0, 3)}
    (Path(folder) / "mere_plan.json").write_text(json.dumps(layout), "utf-8")
    print(f"{len(tips)} houppes, hauteur {tips[:, 1].max():.0f} m, envergure {np.hypot(tips[:, 0], tips[:, 2]).max() * 2:.0f} m, {time.time() - t0:.0f} s")


# ================================================================ what men have added

def works(folder):
    """Platforms, stairs, hut, bridges and nest, fitted on the wood; then the plan of the place."""
    from ruinlib import RUBBLE
    from wilds_place import BOARDS, RAW, TIMBER, Place, ring
    from wilds_hut import hut
    q = np.load(folder + "/mere_champ.npz")
    f = Field.__new__(Field)
    f.f, f.low, f.h = q["f"].astype(np.float32), q["low"], float(q["h"])
    land, rng = Land("mere"), np.random.default_rng(SEED)
    rts = roots(land, rng)
    thick, _, tips, walks = crown(rng)
    m = Place("mere", 71)

    def heart(y):
        return axis_x(y), axis_z(y)

    def crest(p):
        """Where the foot rests on a limb."""
        y = f.top(p[0], p[2], p[1] + 3.0, p[1] - 2.0)
        return vec(p[0], y if y is not None else p[1] + p[3], p[2])

    def outside(deg, y, more=1.9):
        """Radius of the bark seen from outside, ignoring what sticks out too far."""
        r = f.reach(vec(axis_x(y), y, axis_z(y)), polar(deg, 1), girth(y) + more, 3.0)
        return max(girth(y) * 0.86, r or girth(y))

    def inside(deg, y):
        """Radius of the wall of the hollow."""
        t = np.arange(1.0, 7.0, 0.1)
        v = f.at(vec(axis_x(y), y, axis_z(y)) + t[:, None] * polar(deg, 1))
        k = np.nonzero(v < 0)[0]
        return float(t[k[0]]) if len(k) else float(np.interp(y, HOLLOW[:, 0], HOLLOW[:, 1]))

    def free(deg, y):
        """Room left in the hollow to someone standing at this height."""
        return min(inside(deg, y + h) for h in (0.0, 0.5, 1.0, 1.5, 2.0))

    def spot(deg, r, y):
        return vec(axis_x(y), y, axis_z(y)) + polar(deg, r)

    def sector(d0, d1, y, out, back=0.7, step=6):
        """Floor hugging the trunk between two angles; out: width, or f(deg)."""
        a = np.arange(d0, d1 + 0.1, step)
        w = out if callable(out) else (lambda d: out)
        rim = [spot(d, outside(d, y) + w(d), y) for d in a]
        foot = [spot(d, outside(d, y) - back, y) for d in a[::-1]]
        return shapely.Polygon([(p[0], p[2]) for p in rim + foot]).buffer(0), rim

    def props_under(d0, d1, y, out, every=13, low=3.0):
        for d in np.arange(d0 + 4, d1 - 2, every):
            r = outside(d, y)
            m.log(spot(d, r + out * 0.82, y - 0.2), spot(d, outside(d, y - low, 0.6) - 1.0, y - low), 0.12, TIMBER, RAW, 7, 0.02)

    # ---- first landing, at the head of the southern ramp
    with m.piece("bas"), m.on("wood"):
        poly, rim = sector(100, 160, LANDING, lambda d: 3.0 + 0.5 * np.sin(d * 0.2))
        m.deck(poly, LANDING, along=128, layer=BOARDS)
        props_under(100, 160, LANDING, 3.0)
        # Rail everywhere but where the root arrives.
        with m.fine():
            m.rail([p - polar(d, 0.12) for p, d in zip(rim, np.arange(100, 160.1, 6)) if d < 131], 1.0, 1.8)
            m.rail([p - polar(d, 0.12) for p, d in zip(rim, np.arange(100, 160.1, 6)) if d > 151], 1.0, 1.8)
        # Through the knot: a gallery inside, above the spring.
        k = STAIR + 4
        door = shapely.Polygon([(p[0], p[2]) for p in (spot(k - 6, outside(k, LANDING) + 0.4, LANDING), spot(k + 6, outside(k, LANDING) + 0.4, LANDING), spot(k + 13, 4.2, LANDING), spot(k - 13, 4.2, LANDING))])
        a = np.arange(k - 62, k + 78, 7)
        ledge = shapely.Polygon([(p[0], p[2]) for p in [spot(d, inside(d, LANDING) + 0.5, LANDING) for d in a] + [spot(d, inside(d, LANDING) - 1.35, LANDING) for d in a[::-1]]]).buffer(0)
        m.deck(shapely.union_all([door, ledge]).buffer(0.02), LANDING + 0.02, along=k, layer=BOARDS)
        with m.fine():
            m.rail([spot(d, inside(d, LANDING) - 1.25, LANDING + 0.02) for d in a], 0.95, 1.5)
        for d in a[::3]:
            m.log(spot(d, inside(d, LANDING) - 1.1, LANDING - 0.15), spot(d, inside(d, LANDING - 2) + 0.2, LANDING - 1.9), 0.08, TIMBER, RAW, 6, 0.02, solid=False)
    m.lamp(spot(112, outside(112, LANDING) + 2.6, LANDING + 1.9), 1.3, 9.0)
    m.thing("lanterne_bois", spot(112, outside(112, LANDING) + 2.6, LANDING + 1.75))
    m.thing("tonneau", spot(156, outside(156, LANDING) + 1.0, LANDING), 30, 0.8)
    m.thing("caisse_a", spot(151, outside(151, LANDING) + 0.8, LANDING), 70, 1.0)

    # ---- the great stair, over the main door, from one landing to the other
    with m.piece("escalier"):
        m.helix(heart, lambda d, y: outside(d, y) - 0.05, LANDING, HUT, 101, -173, width=1.75, rise=0.205, skip=(37, 58))
    for d, y in ((60, 11.2), (12, 15.0), (326, 18.6)):
        m.lamp(spot(d, outside(d, y) + 1.7, y + 1.7), 1.1, 8.0)
        m.thing("lanterne_bois", spot(d, outside(d, y) + 1.72, y + 1.5))

    # ---- upper landing with the hut of the watchers
    with m.piece("palier"), m.on("wood"):
        wide = lambda d: 3.1 + 2.2 * np.exp(-((d - 238) / 17) ** 2)
        poly, rim = sector(216, 290, HUT, wide)
        m.deck(poly, HUT, along=250, layer=BOARDS)
        for d in np.arange(220, 290, 9):
            r = outside(d, HUT)
            m.log(spot(d, r + wide(d) * 0.85, HUT - 0.2), spot(d, outside(d, HUT - 4, 0.6) - 1.1, HUT - 4.2), 0.14, TIMBER, RAW, 7, 0.02)
        with m.fine():
            ds = np.arange(216, 290.1, 6)
            m.rail([p - polar(d, 0.12) for p, d in zip(rim, ds) if 224 <= d <= 284], 1.0, 1.7)
        # Boards through the gate.
        w = shapely.Polygon([(p[0], p[2]) for p in (spot(GATE - 6.5, outside(GATE, HUT) + 0.5, HUT), spot(GATE + 6.5, outside(GATE, HUT) + 0.5, HUT), spot(GATE + 17, inside(GATE, HUT) - 1.3, HUT), spot(GATE - 17, inside(GATE, HUT) - 1.3, HUT))])
        m.deck(w, HUT + 0.02, along=GATE, layer=BOARDS)
        o = spot(238, outside(238, HUT) + 2.9, HUT)
        H = hut(m, o, 90 - 238, 3.3, 2.7, 2.15, windows=("front", "right"), door="left")
    m.anchor(o + UP * 4.0, spot(300, outside(300, 18) + 1.9, 19.5), spot(20, outside(20, 15) + 1.9, 17.2), spot(110, outside(110, LANDING) + 2.8, LANDING + 2.2))
    m.lamp(o + UP * 1.9, 2.6, 7.0)
    m.thing("lit_camp", o - polar(238, 0.85) + polar(148, 0.35), 90 - 238 + 90, 0.8)
    m.thing("tablette", o + polar(148, 1.0), 20, 0.8)
    m.thing("lanterne", o + polar(148, 1.0) + UP * 0.53, 0)
    m.relic(o + polar(148, 1.0) + polar(238, 0.24) + UP * 0.54, "Carnet des Veilleurs",
            "Nous étions sept à monter vivre dans l’Arbre l’hiver où la vallée s’est vidée. On dormait contre le bois et on l’entendait boire. Au printemps, chacun avait appris à parler plus bas. Aucun de nous n’a voulu redescendre le premier.", 30)

    # ---- inside: the stair of light, from the gate to the bowl
    with m.piece("puits"):
        turn = 663
        n = int(round((BOWL + 0.05 - HUT) / 0.155))
        # The steps hang from the wall of the hollow: outer radius on the wood, inner rim over the well.
        rail, prev = [], None
        with m.on("wood"):
            for i in range(n + 1):
                t = i / n
                y, d = HUT + 0.05 + (BOWL - HUT) * t, GATE + 14 + turn * t
                w, r = inside(d, y), free(d, y)
                a, b = spot(d, w + 0.45, y - 0.04), spot(d, r - 1.62 + m.rng.uniform(-0.06, 0.05), y - 0.04)
                m.bar(a, b, 0.31, 0.075, BOARDS, RAW, wear=m.rng.random())
                if i % 4 == 0:
                    m.log(b + polar(d, 0.12) - UP * 0.05, spot(d, inside(d, y - 1.1) + 0.2, y - 1.1), 0.05, TIMBER, RAW, 6, 0.02, solid=False)
                    m.log(b + polar(d, 0.06) - UP * 0.1, b + polar(d, 0.06) + UP * 1.05, 0.036, TIMBER, RAW, 6, 0.02, solid=False)
                    rail.append(b + polar(d, 0.06) + UP * 0.98)
                now = (spot(d, r + 0.2, y), spot(d, r - 1.62, y))
                if prev is not None:
                    (a0, b0), (a1, b1) = prev, now
                    m.collide([[a0, b0, b1], [a0, b1, a1], [a0 - UP * 0.15, b1 - UP * 0.15, b0 - UP * 0.15], [a0 - UP * 0.15, a1 - UP * 0.15, b1 - UP * 0.15],
                               [b0, b1, b1 + UP * 0.95], [b0, b1 + UP * 0.95, b0 + UP * 0.95]])
                prev = now
            for a, b in zip(rail[:-1], rail[1:]):
                m.rope(a, b, 0.07, 0.018, 5)
    m.walk("escalier de lumière", [spot(GATE + 14 + turn * t, free(GATE + 14 + turn * t, HUT + (BOWL - HUT) * t) - 0.85, HUT + 0.05 + (BOWL - HUT) * t) for t in np.linspace(0, 1, 60)])
    for t in (0.12, 0.42, 0.72):
        y, d = HUT + (BOWL - HUT) * t, GATE + 14 + turn * t
        m.lamp(spot(d, inside(d, y) - 0.25, y + 2.0), 0.9, 6.5)
        m.thing("lanterne_bois", spot(d, inside(d, y) - 0.25, y + 1.85))

    lead = next(c for c in thick if c.kind == "leader")

    def stem(y):
        k = np.interp(y, lead.p[:, 1], np.arange(len(lead.p)))
        i = int(min(k, len(lead.p) - 2))
        return lead.p[i] + (lead.p[i + 1] - lead.p[i]) * (k - i), float(np.interp(y, lead.p[:, 1], lead.r))

    # ---- the bowl: a floor round the well, open to the three great limbs
    with m.piece("coupe"), m.on("wood"):
        a = np.arange(0, 360, 10)
        rim = shapely.Polygon([(p[0], p[2]) for p in [spot(d, 5.6, BOWL) for d in a]])
        well = shapely.Polygon([(p[0], p[2]) for p in [spot(d, 2.55, BOWL) for d in a]])
        head = GATE + 14 + turn
        cut_in = shapely.Polygon([(p[0], p[2]) for p in [spot(head - 88 + k * 5.5, 4.7, BOWL) for k in range(17)] + [spot(head - 88 + k * 5.5, 1.8, BOWL) for k in range(16, -1, -1)]])
        m.deck(rim.difference(well).difference(cut_in).buffer(0), BOWL + 0.06, along=40, layer=BOARDS, worn=0.03)
        with m.fine():
            foot = lead.p[0] * 0 + stem(BOWL)[0] + polar(GUET[0], stem(BOWL)[1] + 0.85)
            line = [spot(d, 2.65, BOWL + 0.06) for d in np.arange(head + 6, head + 271, 12)]
            far_off = [np.hypot(p[0] - foot[0], p[2] - foot[2]) > 1.7 for p in line]
            for go, part in itertools.groupby(zip(far_off, line), lambda e: e[0]):
                part = [p for _, p in part]
                if go and len(part) > 1:
                    m.rail(part, 0.95, 1.5)
    m.thing("coffre", spot(300, 4.6, BOWL + 0.06), 30, 0.9)
    m.lamp(spot(310, 4.6, BOWL + 1.8), 1.2, 9.0)

    # ---- the limbs: nothing but a rope along the worn path, then a floor at the end
    names = {74: "Branche du Midi", 356: "Branche du Levant", 246: "Branche du Nord"}
    ends = {}
    for (deg, length, rise, bend), q in zip(PATHS, walks):
        top = lambda i, q=q: crest(q[i])
        with m.piece(f"branche{deg}"):
            i = len(q) - 5
            e = top(i)
            ends[deg] = (q, e)
            y = e[1] + 0.16
            with m.on("wood"):
                m.deck(ring(e[0], e[2], 2.5, 12, 0.08, m.rng), y, along=deg + bend, layer=BOARDS)
                for k in range(5):
                    s = polar(deg + 72 * k, 1)
                    m.log(vec(e[0], y - 0.15, e[2]) + s * 2.0, top(i) - UP * 1.3 + s * 0.5, 0.08, TIMBER, RAW, 6, 0.02, solid=False)
            with m.fine():
                back = deg + bend + 180
                m.rail([vec(e[0], y, e[2]) + polar(back + d, 2.35) for d in np.arange(28, 333, 25)], 1.0, 1.6)
                for side in (-1, 1):
                    line = [top(k) + np.cross(unit(q[k + 1, :3] - q[k, :3]), UP) * side * (q[k, 3] * 0.80) for k in range(5, i - 1, 3)]
                    if side == 1:
                        m.rail(line, 0.95, 4.0, solid=False, sag=0.2)
            m.anchor(vec(e[0], y + 1.3, e[2]), top(len(q) // 2) + UP * 0.6)
            out = polar(deg + bend, 60)
            m.walk(names[deg], [top(k) for k in range(1, i)])
            m.vista(vec(e[0], y, e[2]), names[deg], vec(e[0], y, e[2]) + out)
    q, e = ends[246]
    m.relic(e + UP * 0.17 + polar(150, 1.2), "Nichoir gravé",
            "Une planchette, un prénom à moitié mangé par la mousse, et dessous : « Ici on ne coupe rien. Ce qui tombe suffit. »", 150)
    m.thing("valise", ends[74][1] + UP * 0.17 + polar(60, 1.5), 20)
    m.gather("honey", ends[74][1] + UP * 0.9 + polar(200, 2.7), spot(268, 5.7, BOWL + 1.5))

    # ---- a rope bridge in two throws, resting on the limb between them
    q0, q1 = ends[356][0], ends[74][0]
    limb32 = min((c for c in thick if c.kind == "limb"), key=lambda c: abs(np.degrees(np.arctan2(c.p[4][2], c.p[4][0])) - 32))
    k = int(np.argmin(np.abs(np.hypot(limb32.p[:, 0], limb32.p[:, 2]) - 24.0)))
    mid = crest([*limb32.p[k], limb32.r[k]]) + UP * 0.05
    a, b = q0[int(len(q0) * 0.63)], q1[int(len(q1) * 0.63)]
    pa, pb = crest(a), crest(b)
    with m.piece("pont"):
        with m.on("wood"):
            m.deck(ring(mid[0], mid[2], 1.7, 9, 0.06, m.rng), mid[1] + 0.05, along=32, layer=BOARDS)
        for p in (pa, pb):
            u = unit(vec(mid[0] - p[0], 0, mid[2] - p[2]))
            m.bridge(p + u * 0.9 + UP * 0.05, mid - u * 1.5 + UP * 0.05, 1.25, sag=0.55, missing=(13, 14, 31))
        # The third one has let go: it hangs from the northern limb.
        c = ends[246][0][int(len(ends[246][0]) * 0.55)]
        o = c[:3] + polar(246 + 90, c[3])
        with m.on("wood"):
            for s in (-0.55, 0.55):
                m.rod([o + polar(246, s) - UP * h + polar(336, 0.25 * np.sin(h * 0.5)) for h in np.linspace(0, 13, 12)], 0.03, 2, 3, 5)
            for h in np.arange(0.8, 12.5, 0.3):
                if m.rng.random() < 0.55:
                    t = UP * m.rng.normal() * 0.12
                    j = o - UP * h + polar(336, 0.25 * np.sin(h * 0.5))
                    m.bar(j + polar(246, -0.62) - t, j + polar(246, 0.62) + t, 0.05, 0.19, BOARDS, RAW, wear=m.rng.random())
    m.anchor(mid + UP * 1.4)

    # ---- up the tallest leader: stair, watch platform, pegs, crow's nest
    def round_stem(d, y):
        c, r = stem(y)
        t = f.reach(c, polar(d, 1), r * 1.5 + 0.4, 0.3)
        return max(r * 0.9, t or r)

    def beside(d, y):
        """Where the steps begin: clear of the wood up to the head, the leader leans."""
        c, u, best = stem(y)[0], polar(d, 1), 0.0
        for h in (0.0, 0.6, 1.2, 1.8):
            e, r = stem(y + h)[0] - c, stem(y + h)[1]
            along, off = e[0] * u[0] + e[2] * u[2], e[0] * u[2] - e[2] * u[0]
            best = max(best, along + np.sqrt(max(r * r - off * off, 0.01)))
        return best + 0.22
    with m.piece("guet"):
        start = GUET[0]
        m.helix(lambda y: stem(y)[0][[0, 2]], beside, BOWL + 0.1, WATCH, start, GUET[1], width=1.25, rise=0.16, root=lambda d, y: beside(d, y) - stem(y)[1] + 0.35)
        c, r = stem(WATCH)
        with m.on("wood"):
            top = ring(c[0], c[2], r + 2.5, 14, 0.06, m.rng).difference(ring(c[0], c[2], r * 0.8, 10))
            gap_deg = start + GUET[1]
            hatch = shapely.Polygon([(c[0] + np.cos(np.radians(gap_deg + 147 - 9 * j)) * R, c[2] + np.sin(np.radians(gap_deg + 147 - 9 * j)) * R) for R, js in ((r + 1.9, range(17)), (r * 0.7, range(16, -1, -1))) for j in js])
            m.deck(top.difference(hatch).buffer(0), WATCH + 0.03, along=20, layer=BOARDS)
            for j in range(7):
                s = polar(j * 51, 1)
                m.log(vec(c[0], WATCH - 0.15, c[2]) + s * (r + 1.9), stem(WATCH - 2.4)[0] + s * r * 0.8, 0.08, TIMBER, RAW, 6, 0.02, solid=False)
        with m.fine():
            m.rail([vec(c[0], WATCH + 0.03, c[2]) + polar(d, r + 2.35) for d in np.arange(0, 361, 24)], 1.0, 1.7)
    m.vista(vec(c[0], WATCH + 0.03, c[2]) + polar(96, r + 1.4), "Plancher des guetteurs", vec(c[0], WATCH, c[2]) + polar(96, 60))
    m.anchor(vec(c[0], WATCH + 1.4, c[2]) + polar(30, r + 2.2), vec(c[0], WATCH + 1.4, c[2]) + polar(210, r + 2.2))
    m.thing("chaise", vec(c[0], WATCH + 0.03, c[2]) + polar(150, r + 1.5), 40)
    # Pegs driven in the wood, on the side of the morning.
    face = 20.0
    with m.piece("nid"):
        with m.on("wood"):
            y = WATCH + 0.5
            while y < NEST + 0.4:
                c, r = stem(y)
                j = int((y - WATCH) / 0.34) % 2 * 2 - 1
                s = polar(face + 90, 0.2 * j)
                m.log(c + s + polar(face, r * 0.6), c + s * 1.5 + polar(face, r + 0.30), 0.034, TIMBER, RAW, 6, 0.0, solid=False)
                y += 0.34
            # Halfway, a ledge to catch one's breath.
            c, r = stem(REST)
            m.deck(ring(c[0], c[2], r + 1.15, 12, 0.05, m.rng).difference(shapely.Point(c[0] + np.cos(np.radians(face)) * (r + 0.55), c[2] + np.sin(np.radians(face)) * (r + 0.55)).buffer(0.62)), REST, along=face, layer=BOARDS)
            for j in range(5):
                s = polar(j * 72 + 50, 1)
                m.log(vec(c[0], REST - 0.12, c[2]) + s * (r + 0.95), stem(REST - 1.5)[0] + s * r * 0.8, 0.07, TIMBER, RAW, 6, 0.02, solid=False)
            c, r = stem(NEST)
            m.deck(ring(c[0], c[2], 1.95, 12, 0.04, m.rng).difference(shapely.Point(c[0] + np.cos(np.radians(face)) * (r + 0.55), c[2] + np.sin(np.radians(face)) * (r + 0.55)).buffer(0.62)), NEST, along=face, layer=BOARDS)
            for j in range(6):
                s = polar(j * 60 + 30, 1)
                m.log(vec(c[0], NEST - 0.12, c[2]) + s * 1.7, stem(NEST - 1.8)[0] + s * r * 0.7, 0.07, TIMBER, RAW, 6, 0.02, solid=False)
        with m.fine(140.0):
            m.rail([vec(c[0], NEST, c[2]) + polar(d, 1.85) for d in np.arange(0, 361, 36)], 1.05, 1.3)
    y = WATCH + 1.6
    while y < NEST + 0.9:
        c, r = stem(y)
        m.climb(c + polar(face, r), polar(face, 1), max(0.8, r * 0.9), 1.7, ivy=False)
        y += 3.0
    c, r = stem(NEST)
    m.vista(vec(c[0], NEST, c[2]) + polar(200, 1.0), "Nid du Guetteur", vec(200, 40, 40))
    m.relic(vec(c[0], NEST + 0.01, c[2]) + polar(110, 1.3), "Table d’orientation",
            "Gravé au couteau sur une planche, une flèche par côté : « la mer », « le Refuge », « la tour qui sonnait », « chez nous ». La quatrième ne montre rien. Elle est tournée vers le ciel.", 90)
    m.anchor(stem(66)[0] + polar(200, 1.6), vec(c[0], NEST + 1.3, c[2]) + polar(200, 1.8), stem(48)[0] + polar(150, 2.8))

    # ---- ivy up the western side, from the roots to the edge of the upper landing
    d = 209.0
    y = 2.0
    while y < HUT + 1.2:
        r = outside(d, y, 1.2)
        m.climb(spot(d, r, y), polar(d, 1), 1.5, 1.35, ivy=True)
        y += 2.5
    for y in (12, 20, 30):
        d2 = {12: 196, 20: 200, 30: 180}[y]
        m.anchor(spot(d2, outside(d2, y) + 0.3, y))
    for c in thick:
        if c.kind == "limb":
            k = int(np.argmin(np.abs(np.hypot(c.p[:, 0], c.p[:, 2]) - 13)))
            m.anchor(c.p[k] - UP * (c.r[k] * 0.7))

    # ---- the spring in the hollow: worn stones, water, what grows by it
    with m.piece("source"), m.on("wall"):
        for d in np.arange(8, 360, 47.0):
            s = m.rng.uniform(0.5, 1.0)
            m.chunk(vec(*polar(d, 3.4 + m.rng.uniform(-0.2, 0.5))) + vec(0.3, m.ground(0, 0) + 0.02, 0.2), (0.7 * s, 0.4 * s, 0.55 * s), RUBBLE, flat=True)
    m.pool(ring(0.3, 0.2, 2.6, 20), 0.55, "source")
    m.lamp(vec(0.3, 1.6, 0.2), 0.7, 8.0, (0.62, 0.95, 0.80), "glow")
    m.gather("crystal", vec(2.9, m.ground(2.9, 1.9), 1.9), vec(-2.6, m.ground(-2.6, -2.2), -2.2))
    m.gather("mushroom", *[m.on_ground(*polar(d, r)[[0, 2]]) for d, r in ((250, 12.5), (300, 11.0), (190, 13.5), (90, 14.0))])
    m.gather("herb", *[m.on_ground(*polar(d, r)[[0, 2]]) for d, r in ((20, 24.0), (60, 27.0), (340, 26.0))])
    m.relic(vec(-1.6, m.ground(-1.6, 3.0) + 0.02, 3.0), "Offrande au creux",
            "Des clés, par dizaines, déposées au bord de l’eau. Chacune porte une étiquette et une adresse. Personne ne les reprendra : les portes n’existent plus, et c’est peut-être pour cela qu’on les a rendues.", 200)
    m.thing("bol", vec(-1.9, m.ground(-1.9, 2.7) + 0.01, 2.7), 20)
    m.thing("lanterne", vec(1.0, 0.62, -2.5), 10)

    # ---- around the foot
    m.clearing(0, 0, 52, 0.42)
    m.clearing(0, 0, 26, 0.4)
    m.footprint(-11, -11, 22, 22)
    m.spot("herbs", m.on_ground(*polar(20, 17)[[0, 2]]))
    for d, r, s in ((40, 13.5, 0.9), (64, 15, 1.1), (120, 15, 1.0), (160, 14, 0.8), (185, 15, 1.2), (218, 13, 0.9), (248, 15, 1.1), (275, 14, 0.9), (310, 14, 1.0), (345, 13, 0.8)):
        m.plant("bush", m.on_ground(*polar(d, r)[[0, 2]]), s=s)
    for d in range(0, 360, 24):
        p = polar(d + 7, 12 + 5 * m.rng.random())
        m.plant("drift", m.on_ground(p[0], p[2]), name="fern", r=2.6, n=9, lo=0.8, hi=1.5)
    # A garden on the backs of the roots and of the lowest limbs: ferns first, small flowers between them.
    walk = [c for c in rts if c.flat > 0]
    for c in rts + [c for c in thick if c.kind == "limb"]:
        if c.flat > 0:
            continue
        s = 0.0
        while s < c.run[-1] - 1.5:
            s += m.rng.uniform(0.5, 1.7) * (1.0 if c.kind == "root" else 2.4)
            k = int(np.searchsorted(c.run, s)) - 1
            if not 0 <= k < len(c.p) - 1 or c.r[k] < 0.30 or np.hypot(*c.p[k][[0, 2]]) < 8.5:
                continue
            side = unit(np.cross(c.d[k], UP)) * m.rng.normal() * 0.45 * c.r[k]
            x, _, z = c.p[k] + side
            y = f.top(x, z, c.p[k][1] + c.r[k] + 1.2, c.p[k][1] - 1)
            if y is None or y < land(x, z) + 0.25 or any(np.linalg.norm(w.p - vec(x, y, z), axis=1).min() < 2.6 for w in walk):
                continue
            e = 0.6
            n = vec(*[float((f.at(vec(x, y, z) + a * e) - f.at(vec(x, y, z) - a * e))[0]) for a in np.eye(3)])
            n = unit(n)
            if n[1] < 0.72:
                continue
            name = m.rng.choice(["fern", "fern", "fern", "periwinkle", "celandine", "empodium"])
            m.plant("set", vec(x, y + 0.10, z), n=n, name=str(name), s=float(m.rng.uniform(0.8, 1.6) * (1.0 if name == "fern" else 0.75)))
    # Ivy hanging from the great limbs and the platforms.
    for c in thick:
        if c.kind in ("limb", "path"):
            for k in range(5, len(c.p) - 5, 5):
                if m.rng.random() < 0.7:
                    s = np.cross(unit(c.p[k + 1] - c.p[k]), UP) * m.rng.choice([-1, 1])
                    m.plant("curtain", c.p[k] + s * c.r[k] * 0.85 - UP * c.r[k] * 0.3, n=unit(s), w=float(m.rng.uniform(1.2, 2.6)), l=float(m.rng.uniform(3.0, 7.5)))
    for d in np.arange(104, 158, 9):
        m.plant("curtain", spot(d, outside(d, LANDING) + 3.05, LANDING - 0.05), n=polar(d, 1), w=1.6, l=float(m.rng.uniform(1.5, 3.6)))
    for d in np.arange(222, 288, 8):
        m.plant("curtain", spot(d, outside(d, HUT) + wide(d), HUT - 0.05), n=polar(d, 1), w=1.7, l=float(m.rng.uniform(2.0, 5.0)))
    m.plan["pieces"] = [{"name": n, "reach": 0.0, "shadow": True} for n in ("mere_pied", "mere_fut", "mere_br0", "mere_br1", "mere_br2", "mere_br3", "mere_guide")] + [{"name": "mere_rameaux", "reach": 260.0, "shadow": True}]
    m.plan["tips"] = [np.round(t, 2) for t in tips]
    m.save(folder)


if __name__ == "__main__":
    {"wood": wood, "works": works}[sys.argv[1]](sys.argv[2])
