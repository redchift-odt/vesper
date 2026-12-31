"""Arbres propres à chaque région de la grande carte, cultivés par le calcul (colonisation de l'espace).

    blender -b --factory-startup --python-exit-code 1 -P plants_grown.py -- <espèce> [bake]
    puis  python pack_plants.py atlas <espèce>   et   python pack_plants.py barks
    puis  godot --headless --path outputs/VesperGodot -s plants_pack.gd -- <espèce...>    (maillages compressés .res)

Les branches poussent vers des points semés dans la forme de la couronne ; leur grosseur suit celle des
branches qu'elles portent. Les cartes de feuillage sont des rendus de rameaux composés avec de vraies
feuilles scannées (ambientCG, CC0). Mêmes conventions que plants_trees.py : <espèce>_wood0..2, _leaf0..2.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plants_kit as kit  # noqa: E402

UP = np.array([0.0, 0.0, 1.0])
COLS, ROWS, CELL = 4, 2, 512


# Scanned leaves: sheet, its width / height, where the tip points in the picture, boxes (fractions, y down).
LEAF = {
    "beech": ("LeafSet024", 1, "up", [(.047, .007, .289, .326), (.391, .004, .609, .321), (.720, .007, .948, .322), (.053, .345, .278, .654), (.390, .353, .614, .659),
                                      (.719, .340, .941, .660), (.051, .676, .276, .986), (.383, .675, .614, .990)]),
    "gold": ("LeafSet007", 1, "right", [(.028, .114, .492, .290), (.505, .104, .964, .288), (.028, .435, .479, .631), (.522, .433, .932, .614), (.071, .742, .496, .895), (.503, .748, .951, .901)]),
    "olive": ("LeafSet006", 1, "right", [(.038, .121, .498, .322), (.037, .427, .495, .615), (.534, .433, .932, .637), (.032, .722, .467, .916), (.515, .726, .950, .919)]),
    "copper": ("LeafSet008", 1, "right", [(.066, .089, .419, .275), (.050, .423, .476, .588), (.526, .427, .956, .590), (.034, .767, .482, .938), (.519, .750, .946, .921)]),
    "willow": ("LeafSet013", 2, "up", [(.042, .275, .112, .818), (.186, .164, .242, .795), (.336, .104, .414, .855), (.500, .117, .586, .861), (.688, .113, .771, .834), (.863, .092, .953, .896)]),
    "lobed": ("LeafSet016", 1, "up", [(.046, .034, .262, .456), (.036, .560, .317, .943), (.382, .571, .625, .934), (.689, .567, .971, .979)]),
    "oval": ("LeafSet014", 1, "up", [(.057, .055, .256, .497), (.387, .028, .620, .463), (.729, .050, .939, .457), (.062, .542, .298, .958), (.406, .527, .634, .963), (.724, .533, .933, .963)]),
    "needle": ("Foliage008", 1, "right", [(.25, .781, .75, .795), (.35, .106, .65, .120), (.28, .911, .58, .921), (.32, .647, .60, .658)]),
}


def slim(name, box):
    """Width of a leaf against its length."""
    _, ratio, points, _ = LEAF[name]
    w, h = (box[2] - box[0]) * ratio, box[3] - box[1]
    return 0.045 if name == "needle" else (w / h if points == "up" else h / w)


# height, radius: metres at size 1. stem: the trunk; stems: other leaders (height where they leave it, points).
# cloud: (middle, radii, points) of the masses of the crown. lobes: rounded masses the crown is made of (number,
# size against the crown), with sky between them. twigs: sprays per level; twig: metres of a spray per level.
# roll: how far a spray tilts off the horizontal. forms: other shapes of the same tree, <name>_b, <name>_c.
SPECIES = {
    # Le Berceau: a bare grey column, then a vault of flat boughs.
    "beech": dict(height=31.0, radius=0.85, sink=0.6, stem=[(0, 0, 0), (0.12, -0.1, 5), (-0.1, 0.15, 10), (0.2, 0.1, 14)],
                  cloud=[((0, 0, 20.5), (9.2, 9.0, 10.6), 6500), ((3.4, -2.2, 13.4), (5.4, 4.6, 1.9), 420), ((-4.2, 2.6, 11.2), (4.2, 3.8, 1.5), 240)], lobes=(13, 0.37), hollow=0.35,
                  step=0.5, reach=6.0, kill=0.82, pull=0.06, wobble=0.18, tip=0.009, power=2.3, flare=(1.05, 1.0, 6), tile=1.5,
                  leaves=("beech",), leaf=0.098, gap=0.046, shoots=13, forks=3, tilt=0.42, spread=46, bark="Bark007_1K",
                  twigs=(3100, 1300, 380), twig=(1.7, 2.6, 4.9), wide=0.88, lift=0.05, roll=0.38, droop=0.2, limbs=(0.0145, 0.045, 0.12), seed=31,
                  forms=[dict(height=28.0, stem=[(0, 0, 0), (0.1, 0.1, 3.5), (0.5, 0.3, 7), (1.6, 0.6, 11), (2.3, 0.9, 15)], stems=[(6.4, [(-0.5, 0.1, 8.5), (-1.9, -0.5, 12), (-2.8, -0.8, 16)])],
                              cloud=[((3.2, 0.9, 19), (6.8, 6.8, 8.4), 3600), ((-3.9, -1.2, 18.6), (6.0, 6.0, 8.0), 3200), ((-3.6, 3.0, 11.0), (4.8, 4.2, 1.6), 330)], lobes=(19, 0.36), seed=131),
                         dict(height=33.0, radius=0.62, stem=[(0, 0, 0), (0.3, 0, 6), (0.7, 0.2, 12), (0.8, 0.5, 18.5)],
                              cloud=[((0.9, 0.5, 23.6), (6.0, 5.6, 9.2), 4300), ((2.9, 1.8, 14.4), (3.4, 3.0, 1.7), 260)], lobes=(12, 0.37), twigs=(2100, 900, 270), seed=231)]),
    # The oak of the old fields: a short trunk, heavy crooked limbs, a dome as wide as it is high.
    "plane": dict(height=15.0, radius=0.52, sink=0.4, stem=[(0, 0, 0), (0.1, 0.06, 1.2), (-0.12, 0.1, 2.7), (0.1, -0.05, 4.0)],
                  cloud=[((0, 0, 8.8), (8.0, 7.6, 6.0), 6000), ((3.0, -2.4, 4.6), (5.2, 4.4, 1.3), 330), ((-4.4, 1.6, 4.2), (3.8, 3.8, 1.2), 220)], lobes=(14, 0.33), hollow=0.35,
                  step=0.34, reach=4.2, kill=0.6, pull=0.0, wobble=0.42, tip=0.008, power=2.25, flare=(0.6, 0.6, 5), tile=1.3,
                  leaves=("lobed",), leaf=0.125, gap=0.062, shoots=11, forks=2, tilt=0.75, spread=50, bark="bark_willow_1k", tufts=True,
                  twigs=(3400, 1500, 420), twig=(1.25, 1.95, 3.6), wide=0.95, lift=0.12, roll=0.62, droop=0.16, limbs=(0.013, 0.034, 0.09), seed=51,
                  forms=[dict(height=13.0, stem=[(0, 0, 0), (0.15, 0.1, 1.0), (0.55, 0.05, 2.2), (0.75, -0.2, 3.2)], stems=[(1.9, [(-0.2, 0.3, 3.0), (-1.3, 0.8, 4.4)])],
                              cloud=[((3.2, -0.8, 7.6), (6.0, 5.6, 5.0), 3300), ((-4.0, 1.6, 6.4), (5.2, 5.2, 4.2), 2700), ((3.2, 2.6, 3.6), (4.4, 3.6, 1.0), 240)], lobes=(18, 0.33), seed=151),
                         dict(height=17.0, radius=0.46, stem=[(0, 0, 0), (0.1, -0.1, 2.0), (-0.1, 0.1, 4.2), (0.25, 0.1, 6.4)],
                              cloud=[((0.2, 0, 10.6), (5.9, 5.4, 6.8), 5000), ((-1.9, 1.3, 5.0), (3.6, 3.4, 1.2), 230)], lobes=(13, 0.35), twigs=(2900, 1250, 350), seed=251)]),
    # Its neighbour of the hedges and groves: lighter, taller than wide, many upright boughs.
    "ash": dict(height=12.5, radius=0.34, sink=0.35, stem=[(0, 0, 0), (0.08, 0.05, 1.6), (-0.06, 0.1, 3.4), (0.1, 0.0, 5.2)],
                cloud=[((0, 0, 7.7), (5.0, 4.7, 5.0), 4600), ((1.6, 1.0, 3.9), (3.0, 2.8, 0.95), 200)], lobes=(13, 0.35), hollow=0.3,
                step=0.3, reach=3.4, kill=0.52, pull=0.16, wobble=0.24, tip=0.007, power=2.25, flare=(0.45, 0.45, 5), tile=1.1,
                leaves=("oval",), leaf=0.105, gap=0.058, shoots=12, forks=2, tilt=0.6, spread=44, bark="bark_brown_02_1k",
                twigs=(2800, 1250, 360), twig=(1.05, 1.62, 3.0), wide=0.9, lift=0.1, roll=0.55, droop=0.24, limbs=(0.009, 0.028, 0.075), seed=61,
                forms=[dict(height=11.0, radius=0.28, stem=[(0, 0, 0), (0.3, 0.1, 1.4), (0.9, 0.2, 3.2), (1.3, 0.2, 5.0)], stems=[(0.3, [(-0.35, 0.2, 1.4), (-1.0, 0.5, 3.2), (-1.4, 0.7, 4.8)]), (0.3, [(0.05, -0.5, 1.5), (0.2, -1.3, 3.4), (0.2, -1.7, 4.6)])],
                            cloud=[((2.0, 0.3, 6.9), (3.5, 3.3, 4.1), 2000), ((-2.0, 0.9, 6.4), (3.3, 3.2, 4.0), 1900), ((0.2, -2.4, 6.0), (3.2, 3.0, 3.6), 1700)], lobes=(20, 0.38), seed=161),
                       dict(height=14.0, radius=0.27, stem=[(0, 0, 0), (-0.15, 0.05, 2.5), (0.1, 0.1, 5.0), (0.1, 0.0, 8.0)],
                            cloud=[((0.1, 0, 8.6), (3.4, 3.2, 5.9), 3700)], lobes=(13, 0.36), twigs=(2200, 950, 280), seed=261)]),
    # Les Fonderies: white stems, small gold leaves that hang.
    "birch": dict(height=16.0, radius=0.2, sink=0.35, stem=[(0, 0, 0), (0.1, 0.05, 4), (-0.05, 0.12, 8), (0.12, 0.05, 11.5), (0.05, 0, 14.2)],
                  cloud=[((0, 0, 9.8), (3.3, 3.2, 6.6), 3900)], lobes=(15, 0.31), hollow=0.15,
                  step=0.32, reach=2.6, kill=0.5, pull=0.2, wobble=0.16, tip=0.005, power=2.2, flare=(0.55, 0.35, 5), tile=0.9,
                  leaves=("gold", "gold", "gold", "copper", "olive"), leaf=0.075, gap=0.052, shoots=12, forks=2, tilt=0.7, spread=36, bark="Bark007_1K",
                  twigs=(2300, 950, 270), twig=(1.0, 1.5, 2.6), wide=0.72, lift=-0.75, roll=0.7, droop=0.42, limbs=(0.006, 0.020, 0.055), seed=33,
                  forms=[dict(height=14.5, radius=0.17, stem=[(0, 0, 0), (0.45, 0.05, 3.5), (0.75, 0.0, 7), (1.15, 0.1, 10.5), (1.2, 0.1, 12.8)], stems=[(0.35, [(-0.4, 0.3, 3.0), (-1.05, 0.6, 6.4), (-1.3, 0.6, 9.4), (-1.6, 0.8, 11.6)])],
                              cloud=[((1.2, 0.1, 9.4), (2.4, 2.4, 5.2), 1900), ((-1.5, 0.7, 8.6), (2.3, 2.3, 4.6), 1700)], lobes=(19, 0.32), seed=133),
                         dict(height=17.0, radius=0.15, stem=[(0, 0, 0), (0.05, 0, 4), (0.35, 0.05, 8), (0.95, 0.1, 12), (1.9, 0.2, 15.2)],
                              cloud=[((0.9, 0.1, 11.3), (2.3, 2.1, 5.4), 2200)], lobes=(14, 0.36), twigs=(1700, 720, 210), seed=233)]),
    # Port Azur: an umbrella laid over by the wind from the sea.
    "pine": dict(height=12.0, radius=0.32, sink=0.35, stem=[(0, 0, 0), (0.25, 0.05, 2.4), (0.95, -0.1, 5), (1.9, 0.1, 7.4), (2.7, 0.1, 9.0)],
                 cloud=[((3.3, 0, 10.7), (5.0, 4.2, 1.15), 1900), ((0.7, 1.7, 9.2), (3.0, 2.5, 0.75), 520), ((5.8, -1.6, 9.2), (2.6, 2.3, 0.7), 420), ((1.2, -2.2, 7.9), (2.2, 1.9, 0.55), 240)],
                 hollow=0.0, step=0.32, reach=4.6, kill=0.46, pull=0.10, wobble=0.34, tip=0.009, power=2.3, flare=(0.5, 0.45, 5), tile=1.3,
                 leaves=("needle",), leaf=0.30, narrow=1.7, gap=0.0, shoots=10, forks=0, tilt=0.4, spread=44, bark="Bark014_1K",
                 twigs=(2300, 950, 270), twig=(0.85, 1.3, 2.4), wide=0.95, lift=0.85, roll=0.7, droop=-0.12, limbs=(0.010, 0.030, 0.075), seed=35,
                 forms=[dict(height=9.0, stem=[(0, 0, 0), (0.6, 0.1, 1.6), (1.7, 0.1, 3.3), (3.1, 0, 4.9), (4.4, 0, 6.0)],
                             cloud=[((5.6, 0, 7.4), (4.6, 3.7, 1.0), 1700), ((2.4, 1.3, 5.9), (2.4, 2.0, 0.6), 380), ((7.4, -1.6, 6.3), (2.2, 1.8, 0.6), 300)], seed=135),
                        dict(height=15.0, radius=0.34, stem=[(0, 0, 0), (0.1, 0.1, 3.4), (0.5, 0.0, 7), (0.8, 0.15, 10.4), (1.1, 0.1, 13.0)],
                             cloud=[((1.4, 0.1, 13.9), (3.9, 3.7, 1.1), 1300), ((0.0, 1.9, 11.6), (2.9, 2.4, 0.75), 460), ((2.7, -1.5, 10.9), (2.8, 2.3, 0.7), 430), ((-0.7, -1.4, 9.0), (2.3, 1.9, 0.6), 280)], seed=235)]),
    # Les Serres: long curtains touching the water.
    "weeper": dict(height=11.0, radius=0.5, sink=0.4, stem=[(0, 0, 0), (0.2, 0.05, 1.4), (0.1, -0.15, 2.9)],
                   cloud=[((0, 0, 7.4), (5.4, 5.3, 3.2), 3000)], hollow=0.45,
                   step=0.36, reach=4.2, kill=0.58, pull=0.16, wobble=0.26, tip=0.009, power=2.4, flare=(0.6, 0.5, 6), tile=1.4,
                   leaves=("willow",), leaf=0.165, narrow=0.74, gap=0.04, shoots=5, tilt=0.5, spread=24, bark="bark_brown_02_1k",
                   twigs=(1250, 760, 330), twig=(0.52, 1.04, 2.1), lift=0.2, hang=True, limbs=(0.017, 0.05, 0.10), seed=37,
                   forms=[dict(height=8.8, stem=[(0, 0, 0), (0.5, 0.05, 1.1), (1.5, 0.1, 2.4), (2.2, 0.0, 3.3)], cloud=[((2.7, 0, 6.1), (5.0, 4.6, 2.6), 2300), ((-1.6, 0.5, 5.4), (3.2, 3.4, 2.0), 1000)], seed=137),
                          dict(height=13.0, radius=0.46, stem=[(0, 0, 0), (-0.1, 0.05, 1.8), (0.1, 0.15, 3.9)], stems=[(2.6, [(0.9, -0.3, 4.4), (1.5, -0.6, 6.2)])],
                               cloud=[((-0.8, 0.6, 9.2), (4.4, 4.3, 3.7), 1900), ((2.4, -1.2, 7.4), (3.9, 3.8, 2.9), 1400)], seed=237)]),
    # Le Beffroi: short, twisted, combed by the wind.
    "thorn": dict(height=5.5, radius=0.2, sink=0.25, stem=[(0, 0, 0), (0.14, 0.1, 0.5), (-0.02, -0.06, 0.95), (0.28, 0.05, 1.45)],
                  cloud=[((1.05, 0, 3.8), (2.7, 2.1, 1.55), 2200)], lobes=(12, 0.40), hollow=0.1,
                  step=0.18, reach=1.8, kill=0.32, pull=0.0, wobble=0.6, tip=0.005, power=2.25, flare=(0.5, 0.3, 4), tile=0.8,
                  leaves=("lobed",), leaf=0.085, gap=0.055, shoots=11, forks=2, tilt=0.8, spread=54, bark="bark_willow_1k",
                  twigs=(1900, 800, 230), twig=(0.62, 0.95, 1.75), wide=0.95, lift=0.1, roll=0.7, droop=0.1, limbs=(0.006, 0.016, 0.04), seed=39),
    # Le Refuge: orchards.
    "apple": dict(height=5.5, radius=0.18, sink=0.25, stem=[(0, 0, 0), (0.06, 0.05, 0.7), (-0.06, 0.02, 1.5)],
                  cloud=[((0, 0, 3.5), (2.6, 2.6, 1.75), 2300)], lobes=(13, 0.40), hollow=0.25,
                  step=0.2, reach=2.0, kill=0.34, pull=0.02, wobble=0.38, tip=0.0055, power=2.3, flare=(0.45, 0.3, 5), tile=0.8,
                  leaves=("oval",), leaf=0.12, gap=0.066, shoots=11, forks=2, tilt=0.7, spread=48, bark="tree_bark_03_1k", fruit=True,
                  twigs=(1900, 800, 230), twig=(0.66, 1.0, 1.9), wide=0.95, lift=0.05, roll=0.65, droop=0.2, limbs=(0.0065, 0.018, 0.042), seed=41),
}


# ------------------------------------------------------------------ skeleton

def smooth_line(points, step):
    """Catmull-Rom through the points, resampled every `step` metres."""
    p = np.asarray(points, float)
    q = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(1, len(q) - 2):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        a, b, c, d = q[i - 1:i + 3]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    line = np.concatenate(out + [p[-1:]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    at = np.linspace(0, s[-1], max(3, int(round(s[-1] / step)) + 1))
    return np.stack([np.interp(at, s, line[:, k]) for k in range(3)], 1)


def cloud_of(cfg, r):
    """Points the branches reach for: the shape of the crown, emptier inside when `hollow`."""
    out = []
    for center, radii, count in cfg["cloud"]:
        d = kit.norm(r.normal(size=(count, 3)))
        rad = (cfg["hollow"] ** 3 + (1 - cfg["hollow"] ** 3) * r.random(count)) ** (1 / 3)
        # Bumps and dents, so that the outline is not an egg.
        bump = 1 + 0.16 * np.sin(d[:, 0] * 5.1 + d[:, 2] * 3.7 + cfg["seed"]) + 0.12 * np.sin(d[:, 1] * 7.3 - d[:, 2] * 4.9)
        p = np.asarray(center) + d * (rad * bump)[:, None] * np.asarray(radii)
        if "lobes" in cfg and radii[2] > 0.25 * max(radii):
            # The crown is a heap of rounded masses with sky between them, not one cloud.
            many = max(4, round(cfg["lobes"][0] * count / sum(c[2] for c in cfg["cloud"])))
            e = kit.norm(r.normal(size=(400, 3)))
            e = e[e[:, 2] > -0.55]
            pick = [0]
            for _ in range(many - 1):            # as far from one another as they can
                pick.append(int(np.min(np.linalg.norm(e[:, None] - e[pick][None], axis=2), axis=1).argmax()))
            hearts = e[pick] * r.uniform(0.46, 0.92, (many, 1))
            hearts = np.concatenate([hearts, [[0, 0, 0.1]]])
            size = cfg["lobes"][1] * r.uniform(0.70, 1.32, len(hearts))
            q = (p - np.asarray(center)) / np.asarray(radii)
            far = np.linalg.norm((q[:, None] - hearts[None]) * (1, 1, 1.25), axis=2) / size
            p = p[far.min(1) < r.uniform(0.86, 1.06, len(p))]
        out.append(p)
    return np.concatenate(out)


def colonise(stem, cloud, step, reach, kill, pull, wobble, r, limit=16000):
    """Space colonisation (Runions et al.): every point pulls the closest branch, until it is reached."""
    P, up, kids = np.empty((limit, 3)), np.full(limit, -1), np.zeros(limit, int)
    n = 0
    for line, root in stem:                  # the trunk, then the leaders that leave it
        m = len(line)
        P[n:n + m] = line
        up[n + 1:n + m] = np.arange(n, n + m - 1)
        kids[n:n + m - 1] += 1
        if root is not None:
            up[n] = root
            kids[root] += 1
        n += m
    best, who = np.full(len(cloud), np.inf), np.zeros(len(cloud), int)

    def look(a, b):
        for s in range(a, b, 256):
            e = min(b, s + 256)
            d = ((cloud[:, None] - P[None, s:e]) ** 2).sum(2)
            k = d.argmin(1)
            m = d[np.arange(len(cloud)), k]
            closer = m < best
            best[closer] = m[closer]
            who[closer] = s + k[closer]

    look(0, n)
    for _ in range(600):
        if len(cloud) == 0:
            break
        near = best < reach ** 2
        if not near.any():
            near = best <= best.min() * 1.02
        d = kit.norm(cloud[near] - P[who[near]])
        ids, inv = np.unique(who[near], return_inverse=True)
        total = np.zeros((len(ids), 3))
        np.add.at(total, inv, d)
        full = kids[ids] >= 3               # a node that keeps failing gives up its points
        heading = kit.norm(kit.norm(total) + UP * pull + r.normal(size=total.shape) * wobble)
        grow = ids[~full]
        if n + len(grow) >= limit:
            break
        P[n:n + len(grow)] = P[grow] + heading[~full] * step
        up[n:n + len(grow)] = grow
        kids[grow] += 1
        lost = np.isin(who, ids[full]) & near
        look(n, n + len(grow))
        n += len(grow)
        keep = (best > kill ** 2) & ~lost
        cloud, best, who = cloud[keep], best[keep], who[keep]
    return P[:n].copy(), up[:n].copy()


def girth(P, up, cfg):
    """Pipe model: a bough is as thick as everything it carries."""
    n, e = len(up), cfg["power"]
    a = np.zeros(n)
    unit = cfg["tip"] ** e
    leafy = np.zeros(n, int)                # nodes to the closest tip, for the leaves
    has = np.zeros(n, bool)
    for i in range(n - 1, -1, -1):
        a[i] += unit * (0.10 if has[i] else 1.0)
        if up[i] >= 0:
            j = up[i]
            a[j] += a[i]
            leafy[j] = min(leafy[j], leafy[i] + 1) if has[j] else leafy[i] + 1
            has[j] = True
    rad = a ** (1 / e)
    breast = rad[np.argmin(np.abs(P[:, 2] - 1.3) + (np.arange(n) > 60) * 99)]
    rad = cfg["tip"] + (rad - cfg["tip"]) * (cfg["radius"] - cfg["tip"]) / (breast - cfg["tip"])
    # Wood never steps: past a fork a bough keeps something of its parent and thins over a few metres.
    heir = np.full(n, -1)
    for i in np.argsort(rad):
        if up[i] >= 0:
            heir[up[i]] = i
    keep = np.exp(-cfg["step"] / (cfg["height"] * 0.16))
    for i in range(1, n):
        j = up[i]
        if j >= 0 and rad[j] > cfg["radius"] * 0.12:
            rad[i] = max(rad[i], rad[j] * keep if heir[j] == i else min(rad[j] * 0.62, rad[i] * 1.6))
    return rad, leafy


def chains(up, rad):
    kids = [[] for _ in up]
    for i, j in enumerate(up):
        if j >= 0:
            kids[j].append(i)
    out, stack = [], [(0, -1)]
    while stack:
        i, origin = stack.pop()
        line = [origin] if origin >= 0 else []
        while True:
            line.append(i)
            if not kids[i]:
                break
            k = sorted(kids[i], key=lambda c: -rad[c])
            stack += [(c, i) for c in k[1:]]
            i = k[0]
        out.append(np.array(line))
    return out


def tube(p, r, sides, tile, flare=None, turn=0.0):
    """Bark around a line. Smooth tangents, texture as dense on the limbs as on the trunk."""
    n = len(p)
    t = kit.norm(np.gradient(p, axis=0))
    side = np.cross(t[0], [0.31, 0.95, 0.08])
    N = np.empty((n, 3))
    N[0] = side / np.linalg.norm(side)
    for i in range(1, n):
        v = N[i - 1] - t[i] * (N[i - 1] @ t[i])
        N[i] = v / max(np.linalg.norm(v), 1e-9)
    B = np.cross(t, N)
    a = np.arange(sides) * 2 * np.pi / sides + turn
    R = np.repeat(np.asarray(r)[:, None], sides, 1)
    if flare:
        # Roots: ridges that open at the foot of the trunk, and faint muscles higher up.
        amount, height, ridges = flare
        z = np.maximum(p[:, 2:3], 0)
        wave = 0.5 + 0.5 * np.cos(ridges * a + 1.3 * np.sin(2 * a + 0.7))[None]
        R = R * (1 + amount * np.exp(-z / height) * (0.25 + 0.95 * wave ** 1.6) + 0.05 * np.cos(3 * a + z * 0.35))
    v = p[:, None] + (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None]) * R[..., None]
    around = max(1, round(2 * np.pi * float(np.max(r)) / tile))
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))] / tile
    i, k = (g.ravel() for g in np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij"))
    k2 = (k + 1) % sides
    A, Bq, C, D = i * sides + k, i * sides + k2, (i + 1) * sides + k, (i + 1) * sides + k2
    u0, u1 = k / sides * around, (k + 1) / sides * around
    tri = np.concatenate([np.stack([A, Bq, D], 1), np.stack([A, D, C], 1)])
    uv = np.concatenate([np.stack([np.stack([u0, along[i]], 1), np.stack([u1, along[i]], 1), np.stack([u1, along[i + 1]], 1)], 1),
                         np.stack([np.stack([u0, along[i]], 1), np.stack([u1, along[i + 1]], 1), np.stack([u0, along[i + 1]], 1)], 1)])
    return kit.Soup(v.reshape(-1, 3), tri, uv)


def wood(P, rad, lines, cfg, lod):
    """The tubes of one level of detail. mat 0: scanned bark, mat 1: thin limbs, plain."""
    least, parts = cfg["limbs"][lod], []
    stride, finest, most, dense = ((1, 4, 18, 26.0), (2, 3, 10, 14.0), (4, 3, 6, 7.0))[lod]
    for c, line in enumerate(lines):
        size = rad[line].copy()
        p = P[line].copy()
        if c > 0:
            size[0] = min(size[0], size[1] * 1.35)           # the collar of a bough, buried in its parent
        thick = size > least
        if thick[1:2].sum() == 0:
            continue
        end = len(line) if thick.all() else max(2, int(np.argmin(thick)) + 1)
        pick = np.unique(np.r_[np.arange(0, end, stride), end - 1])
        if len(pick) < 2:
            continue
        p, size = p[pick], size[pick]
        if end == len(line):
            size[-1] *= 0.4
        sides = int(np.clip(round(finest + size.max() * dense), finest, most))
        s = tube(p, size, sides, cfg["tile"], cfg["flare"] if c == 0 else None, c * 1.7)
        s.mat[:] = 0 if size.max() > cfg["radius"] * 0.16 else 1
        parts.append(s)
    s = kit.join(parts)
    return kit.Soup(s.v, s.t[np.argsort(s.mat, kind="stable")], s.uv[np.argsort(s.mat, kind="stable")], np.sort(s.mat, kind="stable"))


# ------------------------------------------------------------------ sprays to photograph

def leaf_mesh(at, tip, normal, length, width, box, points):
    """A leaf folded along its vein and drooping at the tip; `box` cuts it out of its sheet."""
    tip = tip / np.linalg.norm(tip)
    side = np.cross(tip, normal)
    side /= max(np.linalg.norm(side), 1e-9)
    n = np.cross(side, tip)
    v, uv, t = [], [], []
    x0, y0, x1, y1 = box
    for j in range(4):
        a = j / 3
        for k in range(3):
            s = k / 2
            v.append(at + tip * a * length + side * (s - 0.5) * width + n * (0.16 * width * abs(2 * s - 1) - 0.16 * length * a * a))
            uv.append((x0 + s * (x1 - x0), 1 - y1 + a * (y1 - y0)) if points == "up" else (x0 + a * (x1 - x0), 1 - y0 - s * (y1 - y0)))
    for j in range(3):
        for k in range(2):
            q = j * 3 + k
            t += [(q, q + 1, q + 4), (q, q + 4, q + 3)]
    t = np.array(t)
    return kit.Soup(np.array(v), t, np.array(uv)[t])


def shoot(start, heading, length, r, wobble=0.10, droop=0.0, n=9):
    """A thin twig: a line that wanders a little."""
    p, d, out = np.array(start, float), np.array(heading, float), []
    for _ in range(n):
        out.append(p.copy())
        d = kit.norm(d + r.normal(size=3) * wobble * np.array([1, 1, 0.5]) + np.array([0, -droop, 0]))
        p = p + d * length / (n - 1)
    return np.array(out)


def spray(cfg, r, index):
    """One bough of the crown seen from above, growing upwards in a cell that spans -1..1."""
    names = cfg["leaves"]
    sheets = sorted(set(names), key=names.index)
    twig, parts = len(sheets), []

    def put(at, tip, normal, scale=1.0):
        name = names[int(r.integers(len(names)))]
        _, _, points, boxes = LEAF[name]
        box = boxes[int(r.integers(len(boxes)))]
        length = cfg["leaf"] * scale * r.uniform(0.78, 1.12)
        s = leaf_mesh(at, tip, normal, length, length * slim(name, box) * cfg.get("narrow", 1.0), box, points)
        s.mat[:] = sheets.index(name)
        parts.append(s)

    def stick(line, thick):
        s = tube(line, np.linspace(thick, thick * 0.45, len(line)), 5, 0.3)
        s.mat[:] = twig
        parts.append(s)

    airy = 0.45 if index < COLS and not cfg.get("hang") else 0.06        # the first row is for the rim: lace
    curl = 1.0 if cfg.get("tufts") else 0.0

    def dress(line, start=0.12):
        length = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
        count = max(2, int(length * (1 - start) / cfg["gap"]))
        for k in range(count):
            t = start + (1 - start) * (k + r.uniform(0, 0.6)) / count
            if r.random() < airy * (1.25 - t):
                continue
            t = t ** (1 - 0.45 * curl)              # the oak bears its leaves at the end of its shoots
            i = min(int(t * (len(line) - 1)), len(line) - 2)
            f = t * (len(line) - 1) - i
            d = kit.norm(line[i + 1] - line[i])
            s = np.array([-d[1], d[0], 0.0]) * (1 if k % 2 else -1)
            angle = np.radians(cfg["spread"] * r.uniform(0.7, 1.25))
            tip = d * np.cos(angle) + s * np.sin(angle) + np.array([0, 0, r.normal() * 0.18])
            put(line[i] * (1 - f) + line[i + 1] * f, tip, kit.norm(np.array([0, 0, 1.0]) + r.normal(size=3) * cfg["tilt"]))
        put(line[-1], line[-1] - line[-2], kit.norm(np.array([0, 0, 1.0]) + r.normal(size=3) * cfg["tilt"]))

    if cfg.get("hang"):
        # Falling stems, two strips to a cell. The first four cells run on into themselves, the others end.
        for strip in (-0.5, 0.5):
            for x in (-0.33, -0.12, 0.11, 0.32):
                end = -1.0 if index < 4 else r.uniform(-0.92, 0.35)
                y = np.linspace(1.0, end, 16)
                wave = np.sin((1 - y) * np.pi) * r.uniform(-0.05, 0.05) + (0 if index < 4 else (1 - y) * r.uniform(-0.05, 0.05))
                line = np.stack([strip + x + wave, y, np.full(16, r.uniform(-0.1, 0.1))], 1)
                stick(line, 0.0055)
                dress(line, 0.0)
    elif names == ("needle",):
        # A pine: brushes of needles at the end of every twig.
        axis = shoot((0, -0.95, 0), (r.uniform(-0.1, 0.1), 1, 0), 1.35, r)
        stick(axis, 0.03)
        ends = [axis]
        for k in range(cfg["shoots"]):
            t = 0.22 + 0.72 * k / (cfg["shoots"] - 1)
            at = axis[int(t * (len(axis) - 1))]
            a = np.radians(cfg["spread"] * r.uniform(0.8, 1.3)) * (1 if k % 2 else -1)
            line = shoot(at, (np.sin(a), np.cos(a), r.normal() * 0.25), (0.78 - 0.42 * t) * r.uniform(0.75, 1.15), r, 0.12)
            stick(line, 0.016)
            ends.append(line)
        for line in ends:
            for k in range(58):
                t = 1 - 0.52 * r.random() ** 1.6
                i = min(int(t * (len(line) - 1)), len(line) - 2)
                d = kit.norm(line[i + 1] - line[i])
                s = r.normal(size=3)
                s = kit.norm(s - d * (s @ d))
                a = np.radians(r.uniform(10, 58) + (1 - t) * 26)
                put(line[i] + (line[i + 1] - line[i]) * (t * (len(line) - 1) - i), d * np.cos(a) + s * np.sin(a), kit.norm(np.array([0, 0, 1.0]) + r.normal(size=3) * 0.5))
    else:
        axis = shoot((r.uniform(-0.1, 0.1), -0.95, 0), (r.uniform(-0.12, 0.12), 1, 0), 1.62, r, 0.07 if cfg.get("flat") else 0.14)
        stick(axis, 0.017)
        dress(axis, 0.4)
        n = cfg["shoots"]
        for k in range(n):
            t = 0.1 + 0.8 * k / (n - 1)
            at = axis[int(t * (len(axis) - 1))]
            a = np.radians(cfg["spread"] * r.uniform(0.8, 1.2)) * (1 if k % 2 else -1)
            length = (0.35 + 0.72 * np.sin(np.pi * (0.24 + 0.68 * t))) * r.uniform(0.72, 1.0)
            line = shoot(at, (np.sin(a), np.cos(a), r.normal() * 0.12), length, r, 0.1 if cfg.get("flat") else 0.18)
            stick(line, 0.009)
            dress(line)
            for q in range(cfg["forks"]):
                t2 = 0.28 + 0.52 * q / max(cfg["forks"] - 1, 1) + r.uniform(-0.05, 0.05)
                b = a + np.radians(cfg["spread"] * 0.9) * (1 if (q + k) % 2 else -1)
                fork = shoot(line[int(t2 * (len(line) - 1))], (np.sin(b), np.cos(b), 0), length * r.uniform(0.28, 0.5) * (1.1 - 0.5 * t2), r, 0.12)
                stick(fork, 0.006)
                dress(fork)
    if cfg.get("fruit") and index % 2 == 0:
        apple = kit.decimate(next(iter(kit.load("food_apple_01").values()))[0], 700)
        apple.v = (apple.v - apple.v.mean(0)) / np.ptp(apple.v, axis=0).max()
        for _ in range(4):
            c, s = np.cos(r.uniform(0, 6)), np.sin(r.uniform(0, 6))
            fruit = apple.moved(np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]) * 0.13, (r.uniform(-0.55, 0.55), r.uniform(-0.6, 0.6), 0.12))
            fruit.mat[:] = twig + 1
            parts.append(fruit)
    s = kit.join(parts)
    if cfg.get("hang"):
        # What crosses the foot of a running strip shows again at its top.
        if index < COLS:
            low = s.v[s.t][..., 1].min(1) < -1.0
            s = kit.join([s, s.pick(low).moved(np.eye(3), (0, 2, 0))])
        inside = s.v[s.t][..., 1].max(1) < (1.9 if index < COLS else 1.02)
        return s.pick(inside)
    # Nothing may cross into the neighbouring cell.
    s.v[:, :2] = np.clip(s.v[:, :2], -0.985, 0.985)
    return s


def sheet_images(name):
    f = kit.CC0 / "acg" / f"{name}_1K"
    return tuple(next(f.glob(f"*{k}.jpg")) for k in ("Color", "NormalGL", "Opacity"))


def photograph(name, cfg):
    r = np.random.default_rng(cfg["seed"] + 100)
    cells = [spray(cfg, r, i) for i in range(COLS * ROWS)]
    names = sorted(set(cfg["leaves"]), key=cfg["leaves"].index)
    textures = [sheet_images(LEAF[n][0]) for n in names]
    bark = kit.CC0 / "textures" / "bark_willow_1k"
    textures.append((next(bark.glob("*iff*.jpg")), next(bark.glob("*nor_gl*.jpg")), None))
    if cfg.get("fruit"):
        textures.append(kit.images_of("food_apple_01", "food_apple_01"))
    kit.bake(name, cells, COLS, ROWS, CELL, textures, 0.12)


# ------------------------------------------------------------------ crown

def axes(d, r):
    """Card axes of a bough growing along d: side, up, normal (leaves lie flat, the normal looks up)."""
    up = d / np.linalg.norm(d)
    n = UP - up * up[2]
    if np.linalg.norm(n) < 0.25:
        n = r.normal(size=3)
        n -= up * (n @ up)
    n = n / np.linalg.norm(n)
    return np.cross(up, n), up, n


class Cards:
    def __init__(self):
        self.V, self.T, self.UV, self.N, self.C, self.n = [], [], [], [], [], 0

    def add(self, v, t, uv, normal, color):
        self.V.append(v)
        self.T.append(t + self.n)
        self.UV.append(uv[t])
        self.N.append(kit.norm(normal)[t])
        self.C.append(color[t])
        self.n += len(v)

    def object(self, name):
        s = kit.Soup(np.concatenate(self.V), np.concatenate(self.T), np.concatenate(self.UV))
        return kit.add_object(name, kit.make_mesh(name, s, normals=np.concatenate(self.N), colors=np.concatenate(self.C)))


def blade(base, along, side, normal, wide, long, uv, droop, cols, rows, flip):
    """A spray as a small curved sail: it starts on its twig, arches, and its edges fall like those of a hand."""
    u, t = np.meshgrid(np.linspace(-0.5, 0.5, cols + 1), np.linspace(0, 1, rows + 1))
    u, t = u.ravel(), t.ravel()
    fall = droop * t ** 2 + 0.55 * abs(droop) * (2 * u) ** 2 * (0.35 + 0.65 * t)
    v = base + along * (t * long * (1 - 0.18 * droop * droop))[:, None] + side * (u * wide)[:, None] - normal * (fall * long)[:, None]
    x = 0.5 + (u if not flip else -u)
    tex = np.stack([uv[0] + (uv[2] - uv[0]) * x, uv[1] + (uv[3] - uv[1]) * t], 1)
    i, k = (g.ravel() for g in np.meshgrid(np.arange(rows), np.arange(cols), indexing="ij"))
    q = i * (cols + 1) + k
    w = cols + 1
    return v, np.concatenate([np.stack([q, q + 1, q + w], 1), np.stack([q + 1, q + w + 1, q + w], 1)]), tex, t


def crown(name, cfg, P, up, rad, leafy):
    H = cfg["height"]
    thin = np.flatnonzero((leafy <= 5) & (rad < cfg["radius"] * 0.22) & (np.arange(len(P)) > 3) & (up >= 0))
    at = P[thin]
    grow = P[thin] - P[up[thin]]
    middle = at.mean(0)
    spread = np.maximum(np.percentile(np.abs(at - middle), 92, axis=0), 0.3)
    boughs, bough = kit.kmeans(at, 26 if H > 20 else 17, seed=4)
    # Shade inside the crown: how much foliage stands above, seen from a coarse version of it.
    heap, own = kit.kmeans(at, 700, seed=5)
    mass = np.bincount(own, minlength=len(heap)).astype(float)
    reach = 0.18 * H
    above = np.zeros(len(heap))
    for i in range(len(heap)):
        d = heap - heap[i]
        dist = np.linalg.norm(d, axis=1)
        above[i] = mass[(dist > 0.01) & (dist < reach) & (d[:, 2] > 0.35 * dist)].sum()
    rim = np.clip(np.linalg.norm((at - middle) / (spread * 1.15), axis=1), 0, 1.1)
    ao = np.clip(0.40 + 0.42 / (1.0 + 1.2 * above / max(np.percentile(above, 80), 1e-6))[own] + 0.34 * rim ** 2, 0.45, 1.0)
    out_objects = []
    for lod, count in enumerate(cfg["twigs"]):
        r = np.random.default_rng(cfg["seed"] + 7 * lod)
        cards = Cards()

        def color(shade, sway, chance, tip):
            col = np.empty((len(tip), 4))
            col[:, 0] = np.clip(shade, 0, 1)
            col[:, 1] = np.clip(sway, 0, 1)
            col[:, 2] = chance
            col[:, 3] = tip
            return col

        if cfg.get("hang"):
            c, mine = kit.kmeans(at, count, seed=11 + lod)
            for i in range(len(c)):
                curtain(cards, cfg, c[i], middle, spread, i, lod, r, color)
            out_objects.append(cards.object(f"{name}_leaf{lod}"))
            continue
        # One spray per twig, evenly spread along the wood; when there are more sprays than twigs, twigs bear several.
        turns, left = [], count
        while left > 0:
            if left >= len(at):
                turns.append(np.arange(len(at)))
                left -= len(at)
            else:
                c, mine = kit.kmeans(at, left, seed=11 + lod)
                d = ((at - c[mine]) ** 2).sum(1)
                best = np.lexsort((d, mine))
                turns.append(best[np.r_[True, np.diff(mine[best]) > 0]])
                left = 0
        long, wide = cfg["twig"][lod], cfg["wide"]
        cols, rows = ((2, 2), (1, 2), (1, 1))[lod]
        k = 0
        for turn, nodes in enumerate(turns):
            for i in nodes:
                g = kit.norm(grow[i])
                flat = np.array([-g[1], g[0], 0.0])
                flat = flat / max(np.linalg.norm(flat), 1e-6)
                away = kit.norm((at[i] - middle) / spread)
                hand = 1 if (k + turn) % 2 else -1          # left, right: twigs alternate
                along = kit.norm(g * 0.75 + flat * hand * r.uniform(0.15, 0.95) + away * 0.45 + UP * cfg["lift"] + r.normal(size=3) * 0.22)
                side, along, nn = axes(along, r)
                roll = r.normal(0, cfg["roll"]) if r.random() < 0.72 else hand * r.uniform(0.75, 1.35)
                cs, sn = np.cos(roll), np.sin(roll)
                side, nn = side * cs + nn * sn, nn * cs - side * sn
                size = long * r.uniform(0.72, 1.18)
                lace = rim[i] > r.uniform(0.55, 1.05)       # thin sprays at the rim, thick ones inside
                cell = int(r.integers(COLS)) + (0 if lace else COLS)
                v, t, uv, tip = blade(at[i] - along * 0.16 * size, along, side, nn, size * wide * r.uniform(0.9, 1.1), size, kit.cell_uv(cell, COLS, ROWS),
                                      cfg["droop"] * r.uniform(0.5, 1.5), cols, rows, bool(r.integers(2)))
                puff = kit.norm(v - boughs[bough[i]]) * 0.5 + kit.norm((v - middle) / spread) * 0.4 + UP * 0.25 + nn * (0.35 if nn[2] > 0 else -0.35)
                cards.add(v, t, uv, puff, color(ao[i] * (0.86 + 0.14 * tip), (np.maximum(v[:, 2], 0) / H) ** 1.5, (k * 0.618034) % 1.0, tip))
                k += 1
        out_objects.append(cards.object(f"{name}_leaf{lod}"))
    return out_objects, middle, spread


def curtain(cards, cfg, start, middle, spread, i, lod, r, color):
    """A bundle of stems in one ribbon: it arches out of the crown, falls, turns slowly, and ends in the wind."""
    away = np.array([start[0] - middle[0], start[1] - middle[1], 0.0])
    flat = kit.norm(kit.norm(away) + r.normal(size=3) * (0.55, 0.55, 0))
    wide = cfg["twig"][lod] * r.uniform(0.85, 1.15)
    piece = 1.04 * (1.0, 1.0, 1.55)[lod]              # metres of a strip of the picture, as wide as it is drawn
    low = r.uniform(0.35, 2.2) + (r.uniform(0.8, 3.0) if r.random() < 0.4 else 0.0)
    step = piece / (2 if lod < 2 else 1)
    # A willow is a room: short sprays on the boughs in the middle, and all round a curtain that parts into locks.
    # The locks only depend on the bearing, so that the tree keeps its doors at every distance.
    out_by = np.linalg.norm(away[:2] / spread[:2])
    bearing = np.arctan2(away[1], away[0]) + 0.05 * start[2]
    lock = 0.5 + 0.30 * np.sin(bearing * 7 + cfg["seed"]) + 0.20 * np.sin(bearing * 12 + 1.7 * cfg["seed"])
    if lock < 0.40:
        low = max(low, start[2] * (0.34 + 0.75 * (0.40 - lock)) + r.uniform(-0.5, 0.7))       # a door
    edge = np.clip((out_by - 0.52) / 0.26, 0, 1)
    if r.random() > edge:
        crest = np.clip((start[2] - middle[2]) / (0.55 * spread[2]), 0, 1)                     # the top is thatched
        low = max(low, start[2] - r.uniform(0.7, 1.9) - crest * r.uniform(1.0, 2.4))
    total = max(start[2] - low, 0.7) + 0.5
    many = max(2, int(round(total / step)))
    many += many % 2 if lod < 2 else 0
    p, d = np.array(start, float), kit.norm(flat * 0.85 + UP * r.uniform(0.25, 0.75))
    line, ways = [p.copy()], [d.copy()]
    reach = r.uniform(0.45, 1.0)
    for k in range(many):
        # The bend is short and round, then the stem hangs, leaning out a little.
        pull = np.clip((k + 0.5) * step / (0.9 * reach + 0.35), 0, 1)
        d = kit.norm(d * (1 - 0.72 * pull) + (np.array([flat[0], flat[1], 0]) * 0.07 + np.array([0, 0, -1.0]) + r.normal(size=3) * (0.045, 0.045, 0)) * (0.30 + 0.72 * pull))
        p = p + d * step
        line.append(p.copy())
        ways.append(d.copy())
    line, ways = np.array(line), np.array(ways)
    turn, twist = r.uniform(-1.4, 1.4), r.uniform(-0.22, 0.22) * step
    half = (0, 1)[int(r.integers(2))]
    cell = int(r.integers(COLS))
    x0, x1 = cell / COLS, (cell + 1) / COLS
    if lod == 0:                                       # one of the two strips of the cell; both further away
        x0, x1 = (x0, (x0 + x1) / 2) if half == 0 else ((x0 + x1) / 2, x1)
    inset = 0.004 / COLS
    x0, x1 = x0 + inset, x1 - inset
    if r.random() < 0.5:
        x0, x1 = x1, x0
    V, T, UV, N, C, n = [], [], [], [], [], 0
    chance = (i * 0.618034) % 1.0
    out = np.cross(flat, UP)
    per = 2 if lod < 2 else 1                          # rows of the ribbon to a strip of the picture
    strips = many // per
    drop = np.linspace(0, 1, many + 1)
    for q in range(strips):
        last = q == strips - 1
        y1, y0 = (0.5 - 0.002, 0.002) if last else (1 - 0.0005, 0.5 + 0.0005)
        for j in range(per + 1):
            k = q * per + j
            a = turn + twist * k
            across = kit.norm(out * np.cos(a) + flat * np.sin(a))
            across = kit.norm(across - ways[k] * (across @ ways[k]))
            w = wide * (0.72 + 0.28 * min(1.0, k / 2)) / 2
            f = j / per
            V += [line[k] - across * w, line[k] + across * w]
            UV += [(x0, y1 + (y0 - y1) * f), (x1, y1 + (y0 - y1) * f)]
            normal = flat * 0.8 + UP * (0.45 + 0.5 * (k < 2)) + kit.norm(line[k] - middle) * 0.35
            N += [normal - across * 0.45, normal + across * 0.45]
            C += [(drop[k], line[k][2])] * 2
        for j in range(per):
            e = n + j * 2
            T += [(e, e + 1, e + 2), (e + 1, e + 3, e + 2)]
        n += (per + 1) * 2
    C = np.array(C)
    # The lower a stem hangs, the further the wind takes it; the alpha says how far down the stem we are.
    inner = np.clip(np.linalg.norm(away[:2] / spread[:2]) / 1.2, 0, 1)
    shade = np.clip(0.55 + 0.4 * inner + 0.1 * (1 - C[:, 0]), 0, 1)
    cards.add(np.array(V), np.array(T), np.array(UV), np.array(N), color(shade, 0.30 + 0.55 * C[:, 0], chance, C[:, 0]))


def grow_one(name, cfg):
    r = np.random.default_rng(cfg["seed"])
    lines = [smooth_line([(x, y, z - cfg["sink"] * (z == 0)) for x, y, z in cfg["stem"]], cfg["step"])]
    stems = [(lines[0], None)]
    for z, points in cfg.get("stems", ()):
        root = int(np.argmin(np.abs(lines[0][:, 2] - z)))
        line = smooth_line([lines[0][root]] + list(points), cfg["step"])[1:]
        stems.append((line, root))
    P, up = colonise(stems, cloud_of(cfg, r), cfg["step"], cfg["reach"], cfg["kill"], cfg["pull"], cfg["wobble"], r)
    rad, leafy = girth(P, up, cfg)
    # Take the zigzags of the search out of the boughs; the twisted ones keep some.
    main_child = np.full(len(P), -1)
    for i in np.argsort(rad):
        if up[i] >= 0:
            main_child[up[i]] = i
    for _ in range(1 if cfg["wobble"] > 0.5 else 2):
        k = np.flatnonzero((up >= 0) & (main_child >= 0))
        P[k] = P[k] * 0.5 + (P[up[k]] + P[main_child[k]]) * 0.25
    lines = chains(up, rad)
    print(name, "noeuds", len(P), "branches", len(lines), "rameaux possibles", int(((leafy <= 5) & (rad < cfg["radius"] * 0.22)).sum()),
          "haut %.1f, large %.1f x %.1f" % (P[:, 2].max(), *np.ptp(P[:, :2], axis=0)), flush=True)
    kit.reset()
    leaves, middle, spread = crown(name, cfg, P, up, rad, leafy)
    objects = []
    for lod in range(3):
        s = wood(P, rad, lines, cfg, lod)
        p = s.v[s.t]
        col = np.ones((len(s.t), 3, 4))
        e = np.linalg.norm((p - middle) / (spread * 1.25), axis=2)
        col[..., 0] = np.where(p[..., 2] > middle[2] - spread[2], 0.5 + 0.5 * np.clip(e, 0, 1), 1.0)
        col[..., 1] = np.clip((np.maximum(p[..., 2], 0) / cfg["height"]) ** 1.5, 0, 1)
        col[..., 2] = 0.5
        objects.append(kit.add_object(f"{name}_wood{lod}", kit.make_mesh(f"{name}_wood{lod}", s, normals=kit.smooth_normals(s), colors=col, mats=2)))
    kit.export(objects + leaves, name, kit.BAKE)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    name = args[0]
    cfg = SPECIES[name]
    if "bake" in args:
        photograph(name, cfg)
    if "only" in args:
        return
    grow_one(name, cfg)
    for k, other in enumerate(cfg.get("forms", ())):
        grow_one(f"{name}_{'bcd'[k]}", {**cfg, **other})


main()
