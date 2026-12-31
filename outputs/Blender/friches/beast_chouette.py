"""La chouette compagnonne (plus/chouette.gd) : chaque plume est une vraie plume.

blender -b --factory-startup -P beast_chouette.py              dessine l'atlas de plumes et bâtit les deux maillages
python beast_chouette.py                                       range l'atlas (Python ordinaire avec Pillow)
blender -b --factory-startup -P beast_chouette.py -- mesh      maillages seuls

Repère : x à droite, y vers la tête, z vers le dos ; la chouette est debout, ses hanches à l'origine, en mètres.
Pas de squelette Godot : le shader chouette.gdshader place les plumes des ailes, de la queue, des pattes et tourne
la tête. Attributs par sommet : COLOR teinte (rgb) + occlusion, CUSTOM2 teinte des marques + pièce, CUSTOM0 et
CUSTOM1 selon la pièce (voir PART). Sortie : models/beasts/chouette.bin/.json, tex/beasts/chouette_*.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[3]
GAME = REPO / "outputs" / "VesperGodot" / "friches"
WORK = REPO / "work" / "cc0" / "beasts"
SIZE = 2048

try:
    import numpy as np
except ImportError:                                                 # second pass, ordinary Python: only pictures
    from PIL import Image
    raw = (WORK / "chouette_atlas.raw").read_bytes()
    n = SIZE * SIZE
    Image.frombytes("RGBA", (SIZE, SIZE), raw[:n * 4]).save(GAME / "tex" / "beasts" / "chouette_plumes.webp", quality=92, method=6, exact=True)
    Image.frombytes("RGB", (SIZE, SIZE), raw[n * 4:]).save(GAME / "tex" / "beasts" / "chouette_normal.jpg", quality=88, subsampling=1)
    for f in sorted((GAME / "tex" / "beasts").glob("chouette_*")):
        print(f.name, "%.2f Mo" % (f.stat().st_size / 1e6))
    sys.exit()

F = np.float32
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def smooth(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


# ================================================================== feathers, drawn barb by barb
# name: (x, y, width, height) in the atlas; root at the top of the cell, tip at the bottom.
CELL = {}
for i, k in enumerate(("p_outer", "p_mid", "p_inner", "sec_a", "sec_b", "tert", "tail_in", "tail_out", "alula", "p_mid2")):
    CELL[k] = (i * 204 + 4, 4, 196, 1016)
for i, k in enumerate(("cov_a", "cov_b", "median", "scap", "under", "back_a", "back_b", "breast_a", "breast_b", "belly")):
    CELL[k] = (i * 204 + 4, 1028, 196, 504)
for i, k in enumerate(("face_a", "face_b", "ruff_a", "ruff_b", "head_a", "head_b", "front", "leg_a", "leg_b", "bristle", "lid", "bib")):
    CELL[k] = (i * 136 + 4, 1540, 128, 248)
CELL["skin"] = (4, 1800, 248, 240)
CELL["horn"] = (260, 1800, 248, 240)
CELL["down"] = (516, 1800, 504, 240)

atlas = np.zeros((SIZE, SIZE, 4), F)
atlas[..., 1] = .5
relief = np.zeros((SIZE, SIZE, 3), F)
relief[...] = (.5, .5, 1)


def line_noise(seed):
    table = np.random.default_rng(seed).random(4096)

    def f(x):
        i = np.floor(x).astype(int)
        t = x - i
        t = t * t * (3 - 2 * t)
        return table[i & 4095] * (1 - t) + table[(i + 1) & 4095] * t
    return f


def grid_noise(shape, cell, seed):
    g = np.random.default_rng(seed).random((int(shape[0] / cell[0]) + 3, int(shape[1] / cell[1]) + 3))
    y, x = np.mgrid[0:shape[0], 0:shape[1]]
    y, x = y / cell[0], x / cell[1]
    j, i = y.astype(int), x.astype(int)
    v, u = y - j, x - i
    v, u = v * v * (3 - 2 * v), u * u * (3 - 2 * u)
    return (g[j, i] * (1 - u) + g[j, i + 1] * u) * (1 - v) + (g[j + 1, i] * (1 - u) + g[j + 1, i + 1] * u) * v


def feather(name, L, W, left, right, marks, shaft=0.0, rag=.05, splits=5, down=.16, fringe=.10, comb=0.0, seed=1, stem=1.0, thin=.7, wisp=0.0):
    """left, right: share of the half cell covered at t (0 root, 1 tip); L, W: size in metres (the cell is W wide)."""
    x, y, w, h = CELL[name]
    S = 2
    H, Q = h * S, w * S
    t = ((np.arange(H) + .5) / H)[:, None]
    d = ((np.arange(Q) + .5) / Q * 2 - 1)[None]
    x0 = shaft * (1 - .25 * t)
    dd = d - x0
    out = dd > 0                                                        # the leading vane is on the right of the cell
    wide = np.maximum(np.where(out, right(t), left(t)), 1e-4)
    a = W / 2 / L * 1.2
    b = t - a * np.abs(dd)**.88
    n1, n2, n3 = line_noise(seed), line_noise(seed + 50), line_noise(seed + 90)
    k = (b + 1) * L / .00105 + np.where(out, 700.3, 0)
    e = np.abs(dd) / wide * (1 + rag * 2 * (n1(k * .35) - .5) + rag * (n2(k * .08) - .5))
    alpha = np.clip((1 - e) * wide * Q / 2 / 1.6 + .5, 0, 1)
    r = np.random.default_rng(seed + 7)
    for _ in range(splits):                                             # where the barbs have come apart
        at, start, wid, s = r.uniform(.25, .97), r.uniform(.35, .8), r.uniform(.006, .020), r.random() < .5
        gap = np.clip((e - start) / (1 - start), 0, 1) * wid
        alpha = np.where((out == s), alpha * (1 - np.clip((gap - np.abs(b - at)) * L / .0012 + .5, 0, 1) * (gap > 0)), alpha)
    strand = n1(k * 1.05)
    if fringe > 0:                                                      # soft edges: that is why nobody hears them
        alpha = alpha * (1 - np.clip((e - (1 - fringe)) / fringe, 0, 1)**.8 * (strand > .42) * .95)
    if comb > 0:                                                        # the comb of the leading primary
        teeth = np.sin(t * L / .0021 * math.pi)**2
        alpha = alpha * np.where(out, 1 - (e > 1 - comb) * (teeth < .55), 1)
    if down > 0:
        loose = np.clip((down - t) / down, 0, 1)
        alpha = alpha * (1 - loose * (n1(k * .8 + 9) > .50 - .2 * e) * .9)
    if wisp > 0:
        alpha = alpha * (1 - (strand > 1.0 - wisp * smooth(.15, .9, e)) * 1.0)
    q = dict(t=t, d=d, dd=dd, e=e, b=b, out=out, n=n2(k * .22), f=n1(k), L=L)
    mark = np.clip(marks(q), 0, 1) * np.ones((H, Q))
    rad = np.abs(dd) * W / 2
    quill = np.clip((stem * .00085 * (1 - .82 * t) - rad) / .0003 + .5, 0, 1)
    detail = .5 + .13 * (n1(k) - .5) + .10 * (n2(k * .22) - .5) + .05 * (n3(k * .05) - .5) + .05 * (e - .5)
    detail = detail * (.42 + .58 * smooth(.02, .55, t)) + quill * .13
    high = .00055 * (1 - np.clip(e, 0, 1)**2) + quill * .00030 + .00006 * n1(k) - .00012 * (e > 1)
    gy, gx = np.gradient(high, L / H, W / Q)
    nx, ny = -gx, -gy
    nz = np.ones_like(nx) * 1.0
    m = np.stack([nx, ny, nz], -1)
    m /= np.linalg.norm(m, axis=-1, keepdims=True)
    see = thin * (1 - quill) * (.75 + .25 * n1(k * .6))
    pack = np.stack([mark, detail, see, alpha], -1).reshape(h, S, w, S, 4).mean((1, 3))
    atlas[y:y + h, x:x + w] = pack
    relief[y:y + h, x:x + w] = m.reshape(h, S, w, S, 3).mean((1, 3)) * .5 + .5


def vane(full, tip=.12, root=.05, power=.5, taper=0.0):
    """Outline of one side: opens near the root, closes round at the tip."""
    return lambda t: full * smooth(0, root, t)**.6 * np.clip((1 - t) / tip, 0, 1)**power * (1 - taper * t)


def bars(n, start, end, thick, wobble=.012, outer=1.0, inner=.7, reach=.9, tip=0.0):
    """Pale bars; on the outer vane they are drops, on the inner one they widen towards the edge."""
    def f(q):
        b = q["t"] * .68 + q["b"] * .32 + wobble * (q["n"] - .5) * 2
        p = (b - start) / (end - start) * n
        near = np.abs(p - np.round(p)) * (end - start) / n
        inside = (p > -.5) & (p < n + .4)
        w = thick * np.where(q["out"], .85 + .5 * smooth(.2, .9, q["e"]), .55 + .9 * smooth(.1, 1, q["e"]))
        m = (1 - smooth(w * .75, w * 1.15, near)) * inside * np.where(q["out"], outer * smooth(.03, .16, q["e"]), inner * smooth(.10, .45, q["e"]))
        m *= 1 - .9 * smooth(reach, reach + .08, q["e"])
        if tip:
            m = np.maximum(m, tip * smooth(.955, .985, q["b"] + .10 * q["e"] * 0 + .01 * q["n"]))
        return m
    return f


def drops(at, long, wide, sides=(1, 1), centre=.5, edge=0.0):
    """Two pale tears near the tip, one on each vane, and a thin pale border."""
    def f(q):
        m = 0
        for s, on in ((False, sides[0]), (True, sides[1])):
            u = (q["t"] - at - .02 * (q["n"] - .5)) / long
            v = (q["e"] - centre) / wide
            m = m + on * (q["out"] == s) * (1 - smooth(.72, 1.05, np.sqrt(u * u + v * v * (1 + .6 * (u < 0)))))
        return m + edge * smooth(.93, .985, q["t"] + .06 * q["e"])
    return f


def streak(at, long, wide, shaft=.05, arrow=0.0):
    """Dark mark of the breast: a line on the shaft that opens into a heart near the tip."""
    def f(q):
        u = (q["t"] - at) / long
        body = 1 - smooth(.7, 1.1, np.sqrt(np.clip(u, -9, 9)**2 + (q["dd"] / wide / (1 + .35 * u))**2) + .22 * (q["n"] - .5))
        line = (1 - smooth(shaft * .5, shaft, np.abs(q["dd"]) + .02 * (q["n"] - .5))) * smooth(.15, .3, q["t"]) * (1 - smooth(at, at + long, q["t"]))
        wings = arrow * (1 - smooth(.022, .040, np.abs(q["t"] - (at - long * 1.6) + .16 * np.abs(q["dd"])))) * (1 - smooth(.45, .7, np.abs(q["dd"])))
        return np.maximum(np.maximum(body, line), wings)
    return f


def paint_atlas():
    # flight feathers: narrow leading vane, broad trailing vane
    feather("p_outer", .225, .032, vane(.98, .10, .05, .5, .10), vane(.30, .16, .04, .6, .15), bars(6, .20, .88, .026, inner=.62, tip=.5), shaft=.50, comb=.30, fringe=.13, seed=11)
    feather("p_mid", .230, .034, vane(.98, .09, .05, .5), vane(.42, .13, .04, .6, .15), bars(6, .18, .87, .027, inner=.60, tip=.6), shaft=.42, fringe=.12, seed=12)
    feather("p_mid2", .220, .034, vane(.98, .09, .05, .5), vane(.44, .13, .04, .6, .12), bars(6, .20, .86, .025, inner=.62, tip=.6), shaft=.40, fringe=.12, seed=22, splits=8)
    feather("p_inner", .185, .036, vane(.96, .09, .05, .45), vane(.58, .11, .04, .5), bars(5, .22, .85, .030, inner=.65, tip=.75), shaft=.30, fringe=.12, seed=13)
    feather("sec_a", .155, .040, vane(.94, .10, .05, .42), vane(.72, .10, .05, .45), bars(4, .26, .84, .036, inner=.62, tip=.85), shaft=.16, fringe=.12, seed=14)
    feather("sec_b", .155, .040, vane(.94, .11, .05, .42), vane(.72, .10, .05, .45), bars(4, .30, .85, .032, inner=.60, tip=.80), shaft=.16, fringe=.12, seed=15, splits=8)
    feather("tert", .140, .040, vane(.92, .14, .05, .45), vane(.82, .14, .05, .45), bars(4, .30, .86, .034, .018, .8, .6, tip=.7), shaft=.06, fringe=.10, seed=16)
    feather("tail_in", .155, .034, vane(.93, .09, .04, .42), vane(.90, .09, .04, .42), bars(6, .22, .90, .017, .014, .85, .85, tip=.9), fringe=.09, seed=17)
    feather("tail_out", .155, .034, vane(.96, .09, .04, .42), vane(.62, .10, .04, .5), bars(6, .20, .90, .021, .012, 1.0, .75, tip=.9), shaft=.22, fringe=.09, seed=18)
    feather("alula", .055, .018, vane(.95, .16, .06, .5), vane(.45, .22, .06, .6), bars(3, .30, .85, .06, inner=.3), shaft=.35, seed=19)
    # coverts and body
    feather("cov_a", .072, .032, vane(.90, .24, .10, .48), vane(.88, .24, .10, .48), drops(.80, .10, .34, (.75, 1), .48, .35), down=.30, seed=31)
    feather("cov_b", .072, .032, vane(.90, .24, .10, .48), vane(.88, .24, .10, .48), drops(.76, .13, .30, (.35, 1), .56, .3), down=.30, seed=32, splits=8)
    feather("median", .046, .026, vane(.90, .30, .12, .5), vane(.90, .30, .12, .5), drops(.80, .12, .42, (.9, .9), .40, .2), down=.34, seed=33)
    feather("scap", .056, .030, vane(.90, .26, .12, .5), vane(.90, .26, .12, .5), lambda q: q["out"] * smooth(.10, .22, q["e"]) * (1 - smooth(.80, .92, q["t"] + .05 * q["n"])) * smooth(.25, .45, q["t"]), down=.30, seed=34)
    feather("under", .060, .030, vane(.90, .26, .12, .5), vane(.90, .26, .12, .5), lambda q: .22 * smooth(.72, .95, q["t"]) * (1 - smooth(.2, .7, q["e"])), down=.35, seed=35, thin=.85)
    feather("back_a", .038, .024, vane(.90, .34, .14, .5), vane(.90, .34, .14, .5), drops(.80, .09, .30, (.85, .85), .30), down=.42, seed=36, rag=.08)
    feather("back_b", .038, .024, vane(.90, .34, .14, .5), vane(.90, .34, .14, .5), streak(.84, .11, .17, .05), down=.42, seed=37, rag=.08)
    feather("breast_a", .036, .024, vane(.92, .36, .14, .5), vane(.92, .36, .14, .5), streak(.78, .15, .24, .08, .75), down=.45, seed=38, rag=.10, fringe=.16)
    feather("breast_b", .036, .024, vane(.92, .36, .14, .5), vane(.92, .36, .14, .5), streak(.80, .20, .13, .07, .0), down=.45, seed=39, rag=.10, fringe=.16)
    feather("belly", .040, .026, vane(.92, .40, .14, .5), vane(.92, .40, .14, .5), streak(.86, .08, .06, .03), down=.6, seed=40, rag=.16, fringe=.3, wisp=.35)
    # head: small, fine, frayed
    none = lambda q: 0 * q["d"]
    feather("face_a", .014, .0050, vane(.85, .5, .1, .7), vane(.85, .5, .1, .7), none, down=0, seed=51, fringe=.55, wisp=.75, stem=.35, splits=9, rag=.25)
    feather("face_b", .014, .0050, vane(.75, .6, .1, .8), vane(.80, .6, .1, .8), none, down=0, seed=52, fringe=.6, wisp=.8, stem=.35, splits=9, rag=.3)
    feather("ruff_a", .013, .0085, vane(.90, .34, .1, .5), vane(.90, .34, .1, .5), lambda q: smooth(.60, .74, q["b"] + .10 * q["n"]), down=.3, seed=53, stem=.5, fringe=.15)
    feather("ruff_b", .013, .0085, vane(.90, .34, .1, .5), vane(.90, .34, .1, .5), lambda q: smooth(.45, .58, q["b"] + .12 * q["n"]) * (1 - smooth(.84, .92, q["b"])), down=.3, seed=54, stem=.5, fringe=.15)
    feather("head_a", .017, .0110, vane(.90, .36, .12, .5), vane(.90, .36, .12, .5), drops(.74, .13, .42, (1, 1), .12), down=.4, seed=55, stem=.5, rag=.10)
    feather("head_b", .017, .0110, vane(.90, .36, .12, .5), vane(.90, .36, .12, .5), lambda q: .8 * smooth(.80, .93, q["b"] + .06 * q["n"]), down=.4, seed=56, stem=.5, rag=.10)
    feather("front", .015, .0060, vane(.82, .5, .1, .7), vane(.82, .5, .1, .7), none, down=0, seed=57, fringe=.5, wisp=.6, stem=.5, rag=.2)
    feather("leg_a", .016, .0090, vane(.88, .45, .1, .6), vane(.88, .45, .1, .6), streak(.7, .1, .12, .05), down=.3, seed=58, fringe=.4, wisp=.5, stem=.4, rag=.2)
    feather("leg_b", .016, .0090, vane(.80, .55, .1, .7), vane(.84, .55, .1, .7), none, down=.3, seed=59, fringe=.5, wisp=.6, stem=.4, rag=.2)
    feather("bristle", .016, .0040, vane(.40, .8, .05, 1.0), vane(.40, .8, .05, 1.0), none, down=0, seed=60, fringe=.6, wisp=.9, stem=.7, rag=.4, splits=9)
    feather("lid", .010, .0080, vane(1.2, .01, .01, .1), vane(1.2, .01, .01, .1), none, down=0, seed=61, fringe=0, splits=0, stem=0)
    feather("bib", .024, .0150, vane(.90, .40, .12, .5), vane(.90, .40, .12, .5), none, down=.4, seed=62, fringe=.3, wisp=.4, stem=.5, rag=.15)
    # bare skin, horn, and what is under the feathers
    for name, scale, deep in (("skin", (12, 15), .00012), ("horn", (60, 7), .00004), ("down", (10, 10), .0004)):
        x, y, w, h = CELL[name]
        a = grid_noise((h, w), scale, 5) * .6 + grid_noise((h, w), (scale[0] / 2.3, scale[1] / 2.3), 6) * .4
        if name == "skin":                                              # small plates of the toes
            yy, xx = np.mgrid[0:h, 0:w]
            a = .35 * a + .65 * np.abs(np.sin(yy / h * math.pi * 11 + 1.4 * np.sin(xx / w * math.pi * 2)))**.35
        gy, gx = np.gradient(a * deep, .00025, .00025)
        m = unit(np.stack([-gx, -gy, np.ones_like(gx)], -1))
        atlas[y:y + h, x:x + w] = np.stack([0 * a, .36 + .28 * a, 0 * a, np.ones_like(a)], -1)
        relief[y:y + h, x:x + w] = m * .5 + .5
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "chouette_atlas.raw").write_bytes((np.clip(atlas, 0, 1) * 255 + .5).astype(np.uint8).tobytes() + (np.clip(relief, 0, 1) * 255 + .5).astype(np.uint8).tobytes())
    print("atlas", SIZE)


# ================================================================== the bird
# pieces: what the shader does with CUSTOM0 (a) and CUSTOM1 (b)
#  BODY  a = part of the neck's turn (0..1), lift of the tip (0..1), throat, seed ; b = outward direction, radius on the face
#  WING  a = place on the arm (0 shoulder, 1 elbow, 2 wrist, 3 end), along, across, height ; b = 0 leading edge..1 bone, shingle, camber, curve
#  TAIL  a = rank (-1..1), along, across, height ; b = shingle, camber, curve, 0
#  LEG   a = place on the leg (0 hip, 1 ankle, 2 foot), sideways, forwards, along ; b = normal, side
#  FOOT  a = angle of the toe, along, sideways, up ; b = normal, side
#  EYE, LID  a = 1, side, blink share, 0 ; b = place on the ball (unit), 0
PART = {"BODY": 0, "WING": 1, "TAIL": 2, "LEG": 3, "FOOT": 4, "EYE": 5, "LID": 6, "HORN": 7}

RING = np.array([  # y, z, half width, front, back
    (-.098, .066, .004, .004, .004), (-.080, .054, .024, .020, .014), (-.052, .034, .046, .042, .028), (-.018, .012, .062, .062, .044),
    (.030, .000, .072, .073, .055), (.080, -.003, .075, .073, .058), (.125, -.001, .070, .063, .056), (.162, .002, .059, .052, .051),
    (.190, .003, .050, .045, .046), (.215, .002, .040, .036, .038), (.235, .0, .010, .010, .010)])


def dense(table, n=200):
    x = table[:, 0]
    xs = np.linspace(x[0], x[-1], n)
    m = np.gradient(table[:, 1:], x, axis=0)
    i = np.clip(np.searchsorted(x, xs) - 1, 0, len(x) - 2)
    h = (x[i + 1] - x[i])[:, None]
    t = ((xs - x[i]) / h[:, 0])[:, None]
    a, b = table[i, 1:], table[i + 1, 1:]
    y = a * (1 + 2 * t) * (1 - t)**2 + m[i] * h * t * (1 - t)**2 + b * t * t * (3 - 2 * t) + m[i + 1] * h * t * t * (t - 1)
    return xs, np.maximum(y, .001 * (np.arange(4) > 0))


RY, RV = dense(RING)
HEAD, HR = np.array((0, .222, .000)), np.array((.0585, .0500, .0530))
EYE = np.array((.0235, .2270, -.0385))
ER = .0128


def field(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    yc = np.clip(y, RY[0], RY[-1])
    c, a, f, b = (np.interp(yc, RY, RV[:, i]) for i in range(4))
    dz = z - c
    deep = np.where(dz < 0, f, b)
    r = (np.abs(x / a)**2.25 + np.abs(dz / deep)**2.25)**(1 / 2.25)
    body = (r - 1) * np.minimum(a, deep) + np.abs(y - yc)
    q = np.abs((p - HEAD) / HR)
    head = ((q**2.3).sum(-1)**(1 / 2.3) - 1) * .050
    flat = -z - .0455 + .06 * np.maximum(np.abs(x) - .02, 0)             # the face is a plate, not a ball
    head = np.maximum(head, flat) + np.maximum(.008 - np.abs(head - flat), 0)**2 / .032
    k = .020
    h = np.maximum(k - np.abs(body - head), 0) / k
    return np.minimum(body, head) - h * h * k * .25


def slope(p, h=2e-4):
    g = np.stack([field(p + np.eye(3)[i] * h) - field(p - np.eye(3)[i] * h) for i in range(3)], -1) / (2 * h)
    return g


def drape(p, steps=5):
    for _ in range(steps):
        g = slope(p)
        p = p - field(p)[..., None] * g / np.maximum((g * g).sum(-1, keepdims=True), .2)
    return p, unit(slope(p))


PIVOT = np.array((0, .196, .004))


class Bird:
    def __init__(s):
        s.rows = [[] for _ in range(8)]                               # pos nor uv color c0 c1 c2 index
        s.n = 0

    def add(s, part, pos, nor, uv, color, c0, c1, mark, tris, dark=1.0):
        n = max(np.atleast_2d(np.asarray(v, float)).shape[0] for v in (pos, uv, c0))
        full = lambda v, k: np.broadcast_to(np.asarray(v, float), (n, k))
        s.rows[0].append(full(pos, 3)); s.rows[1].append(full(nor, 3)); s.rows[2].append(full(uv, 2))
        s.rows[3].append(np.concatenate([full(color, 3), np.broadcast_to(np.asarray(dark, float).reshape(-1, 1), (n, 1))], 1))
        s.rows[4].append(full(c0, 4)); s.rows[5].append(full(c1, 4))
        s.rows[6].append(np.concatenate([full(mark, 3), np.full((n, 1), float(PART[part]))], 1))
        s.rows[7].append(np.asarray(tris).reshape(-1, 3) + s.n)
        s.n += n

    def save(s):
        a = [np.concatenate(r) for r in s.rows]
        head = np.isin(np.floor(a[6][:, 3]), (0, 5, 6, 7))
        w = np.where(head, a[4][:, 0], 0)[:, None]
        a[0] = a[0] + ((a[0] - PIVOT) * .15 + (0, -.014, 0)) * w
        raw = b"".join(np.ascontiguousarray(x, "<f4").tobytes() for x in a[:7]) + np.ascontiguousarray(a[7], "<i4").tobytes()
        return raw, len(a[0]), len(a[7])


def strip(segs, cols=2):
    """Triangles of a card of (segs + 1) x (cols + 1) points, seen from its normal when across = normal x flow."""
    out = []
    for j in range(segs):
        for i in range(cols):
            a = j * (cols + 1) + i
            b, c, d = a + 1, a + cols + 1, a + cols + 2
            out += [(a, b, c), (b, d, c)]
    return np.array(out)


def cell_uv(name, u, v, flip=False):
    x, y, w, h = CELL[name]
    u = np.where(flip, 1 - u, u)
    return np.stack([(x + u * w) / SIZE, (y + v * h) / SIZE], -1)


def tone(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


UMBER, DEEP, RUST, CREAM, IVORY, BUFF, GREY = (tone(c) for c in ("64492f", "3a2a1e", "845231", "e0cfab", "eee3cd", "c9a878", "8b7b68"))


def mixc(a, b, k):
    k = np.asarray(k, float)[..., None]
    return a * (1 - k) + b * k


def plant(bird, root, flow, L, W, names, base, mark, lift, neck, rng, segs=3, sink=.0012, cup=.10, curl=0.0, part="BODY", throat=None, face=None, dark=None, lay=True, normal=None):
    """Cards laid on the skin along `flow`. All arguments may be arrays, one line per feather."""
    n = len(root)
    L, W, lift = (np.broadcast_to(np.asarray(v, float), (n,)) for v in (L, W, lift))
    p = root.copy()
    if lay:
        p, nn = drape(p)
    else:
        nn = unit(normal)
    line, norm = [p], [nn]
    f = flow
    for j in range(segs):
        f = unit(f - (f * nn).sum(-1, keepdims=True) * nn)
        p = p + f * (L / segs)[:, None]
        if lay:
            p, nn = drape(p, 2)
        line.append(p)
        norm.append(nn)
    line, norm = np.stack(line, 1), np.stack(norm, 1)                  # feather, step, xyz
    t = np.linspace(0, 1, segs + 1)[None, :, None]
    along = unit(np.gradient(line, axis=1))
    across = unit(np.cross(norm, along))
    high = -sink + (lift[:, None, None] + sink) * t + curl * t * t
    mid = line + norm * high
    pts, nrm, uv = [], [], []
    flip = rng.random(n) < .5
    names = np.array(names)[rng.integers(0, len(names), n)] if not isinstance(names, np.ndarray) else names
    for i, u in enumerate((-1, 0, 1)):
        pts.append(mid + across * (W[:, None, None] * .5 * u) - norm * (abs(u) * cup * W[:, None, None] * (1 - .3 * t)))
        nrm.append(unit(norm + across * u * cup * 2.2 - along * (lift[:, None, None] / L[:, None, None])))
    pts, nrm = np.stack(pts, 2), np.stack(nrm, 2)                      # feather, step, column, xyz
    tri = strip(segs)
    m = (segs + 1) * 3
    seeds = rng.random(n)
    for i in range(n):
        v = np.repeat(np.linspace(0, 1, segs + 1), 3)
        u = np.tile((0., .5, 1.), segs + 1)
        w = neck[i]
        c0 = np.stack([np.full(m, w), v, np.full(m, throat[i] if throat is not None else 0.), np.full(m, seeds[i])], 1)
        c1 = np.concatenate([np.repeat(norm[i], 3, 0), np.full((m, 1), -1.) if face is None else np.repeat(face[i], 3)[:, None]], 1)
        b = base[i] if base[i].ndim == 1 else np.repeat(base[i], 3, 0)
        bird.add(part, pts[i].reshape(-1, 3), nrm[i].reshape(-1, 3), cell_uv(str(names[i]), u, v, flip[i]), b, c0, c1, mark[i], tri, 1.0 if dark is None else dark[i])


def scatter(count, space, box, keep, rng):
    """Points on the skin, never closer than `space(p)`."""
    lo, hi = box
    c = rng.uniform(lo, hi, (count, 3))
    c = c[np.abs(field(c)) < .02]
    p, n = drape(c)
    ok = (np.abs(field(p)) < 1e-3) & keep(p, n)
    p, n = p[ok], n[ok]
    gap = space(p, n)
    out = []
    grid = {}
    h = float(gap.max())
    for i in range(len(p)):
        k = tuple((p[i] // h).astype(int))
        near = [j for a in (-1, 0, 1) for b in (-1, 0, 1) for c_ in (-1, 0, 1) for j in grid.get((k[0] + a, k[1] + b, k[2] + c_), ())]
        if near and (np.linalg.norm(p[near] - p[i], axis=1) < gap[i]).any():
            continue
        grid.setdefault(k, []).append(i)
        out.append(i)
    return p[out], n[out]


def disc(angle):
    """Radius of the face round the eye: angle 0 outwards, 90 up."""
    return np.interp(np.mod(angle, 360), [0, 45, 90, 137, 180, 236, 270, 315, 360], [.0320, .0325, .0305, .0315, .0240, .0415, .0375, .0335, .0320])


def plate(x, y):
    """Front of the face: a dish round each eye, a ridge between them."""
    ax = np.abs(x)
    d = np.hypot(ax - EYE[0], y - EYE[1])
    a = np.degrees(np.arctan2(y - EYE[1], ax - EYE[0]))
    r = d / disc(a)
    z = -.0455 + .0045 * smooth(.35, 1.0, r) * (ax > EYE[0] * .3) + .011 * smooth(EYE[0], .056, ax)**1.4
    z = z - .0105 * np.exp(-(ax / .0085)**2) * (1 - smooth(.236, .256, y)) * smooth(.190, .206, y)
    return z + .005 * smooth(.243, .262, y) + .004 * (1 - smooth(.188, .204, y)), r


def plate_normal(x, y, h=5e-4):
    zx = (plate(x + h, y)[0] - plate(x - h, y)[0]) / (2 * h)
    zy = (plate(x, y + h)[0] - plate(x, y - h)[0]) / (2 * h)
    return unit(np.stack([zx, zy, -np.ones_like(x)], -1))


def on_plate(p):
    return p[..., 2] < -.030


def build(fine):
    rng = np.random.default_rng(4)
    bird = Bird()
    k = 1.0 if fine else 1.75                                          # the far bird has fewer, larger feathers
    segs = 3 if fine else 1

    # ---- what is under the feathers
    us, vs = (30, 40) if fine else (16, 22)
    ys = np.linspace(-.094, .270, vs)
    pts = []
    for y in ys:
        for a in np.linspace(0, 2 * math.pi, us, endpoint=False):
            c = np.array((0, y, np.interp(y, RY, RV[:, 0]) if y < .2 else 0.))
            pts.append(c + np.array((math.cos(a), 0, math.sin(a))) * .03)
    skin, nn = drape(np.array(pts), 12)
    w = neck_share(skin)
    q = [(j * us + i, j * us + (i + 1) % us, (j + 1) * us + i, (j + 1) * us + (i + 1) % us) for j in range(vs - 1) for i in range(us)]
    tri = np.array([t for a, b, c, d in q for t in ((a, c, b), (b, c, d))])
    front = smooth(.25, -.35, nn[:, 2] / 1.0) if False else 1 - smooth(-.35, .25, nn[:, 2])
    uv = cell_uv("down", np.tile(np.abs(np.linspace(-1, 1, us)), vs), np.repeat(np.linspace(0, 1, vs), us))
    bird.add("BODY", skin - nn * .0035, nn, uv, mixc(UMBER * .62, CREAM * .72, front), np.stack([w, 0 * w, 0 * w, 0 * w], 1), np.concatenate([nn, -np.ones((len(nn), 1))], 1), CREAM, tri, .55)

    # ---- body: breast, belly, back, shoulders
    def space(p, n):
        return k * (.0098 + .0035 * smooth(.02, -.05, p[:, 1]))
    p, n = scatter(60000 if fine else 20000, space, ((-.09, -.10, -.09), (.09, .205, .09)), lambda p, n: (p[:, 1] < .196) & (p[:, 1] > -.092), rng)
    order = np.argsort(p[:, 1])
    p, n = p[order], n[order]
    m = len(p)
    jit = rng.normal(0, .05, m)
    front = 1 - smooth(-.22, .16, n[:, 2] + jit)                        # 1 on the breast
    low = 1 - smooth(-.060, .010, p[:, 1])
    flow = np.tile((0., -1., 0.), (m, 1)) + np.stack([rng.normal(0, .10, m), 0 * jit, .35 * low * (front > .5)], 1)
    shoulder = (front < .5) & (np.abs(n[:, 0]) > .30) & (np.abs(n[:, 0]) < .92) & (p[:, 1] > .045) & (p[:, 1] < .165)
    names = np.where(front > .5, np.where(low > .45, "belly", np.where(rng.random(m) < .62, "breast_a", "breast_b")), np.where(rng.random(m) < .5, "back_a", "back_b")).astype(object)
    names[shoulder & (np.abs(n[:, 0]) > .42)] = "scap"
    cream = mixc(CREAM, IVORY, smooth(.03, -.05, p[:, 1])) * (1 + rng.normal(0, .035, (m, 1)))
    warm = mixc(cream, BUFF, .45 * smooth(.07, .16, p[:, 1]) * rng.random(m))
    dark = mixc(UMBER, DEEP, .55 * rng.random(m)) * (1 + rng.normal(0, .06, (m, 1)))
    dark = mixc(dark, RUST, .35 * rng.random(m))
    base = np.where(front[:, None] > .5, warm, dark)
    base = mixc(base, tone("a98357"), .55 * np.exp(-((front - .5) / .22)**2))
    ink = np.where(front[:, None] > .5, mixc(RUST, DEEP, .25 + .35 * rng.random(m)), CREAM * (1 + rng.normal(0, .04, (m, 1))))
    L = np.where(front > .5, .036, .036) + .010 * low + .014 * shoulder
    W = np.where(shoulder, .026, .0225) * (1 + .12 * rng.normal(0, 1, m).clip(-1, 1))
    collar = np.exp(-((p[:, 1] - .142) / .034)**2) * (front > .5)
    base = mixc(base, mixc(BUFF, tone("a07a4e"), .4), .62 * collar * (.6 + .4 * rng.random(m)))
    ink = np.where(front[:, None] > .5, mixc(ink, DEEP, .55 * collar), ink)
    ink = np.where(front[:, None] > .5, mixc(ink, base, np.clip(rng.random(m) * .62 - .30 * collar, 0, 1)), ink)
    bib = (front > .5) & (p[:, 1] > .179)
    base[bib] = CREAM
    ink[bib] = mixc(CREAM, BUFF, .5)
    neck = neck_share(p)
    throat = np.exp(-((p[:, 1] - .165) / .030)**2) * front
    plant(bird, p, flow, L * k**.5, W * k**.8, names, np.clip(base, 0, 1), np.clip(ink, 0, 1), np.where(front > .5, .0058, .0048) + .003 * shoulder, neck, rng, segs, throat=throat)

    # ---- head: everything flows away from the face, down to the nape
    def bald(p, n):
        z, r = plate(p[:, 0], p[:, 1])
        return (p[:, 1] > .176) & ~((p[:, 2] < -.026) & (r < 1.02))
    p, n = scatter(70000 if fine else 22000, lambda p, n: np.full(len(p), .0056 * k), ((-.07, .17, -.07), (.07, .29, .07)), bald, rng)
    m = len(p)
    away = unit(p - np.array((0, .222, -.075)))
    nape = smooth(-.01, .045, p[:, 2])
    flow = unit(away * (1 - .8 * nape)[:, None] + np.array((0, -1., .1)) * (.15 + nape)[:, None] + rng.normal(0, .06, (m, 3)))
    base = mixc(UMBER, DEEP, .35 + .5 * rng.random(m)) * (1 + rng.normal(0, .05, (m, 1)))
    ink = np.tile(CREAM, (m, 1))
    side = np.abs(p[:, 0])
    spot = np.hypot((side - .0215) / .0125, (p[:, 1] - .2215) / .0105)     # the second face, on the nape: nobody creeps up on her
    behind = p[:, 2] > .02
    base = np.where((behind & (spot < .85))[:, None], DEEP * .8, base)
    halo = behind & (spot >= .85) & (spot < 1.55)
    base = np.where(halo[:, None], mixc(BUFF, UMBER, .25 + .3 * rng.random(m)), base)
    chin = (p[:, 1] < .200) & (p[:, 2] < -.027 + .010 * rng.random(m))
    base = np.where(chin[:, None], IVORY, base)
    ink = np.where(chin[:, None], CREAM, np.where((behind & (spot < 1.55))[:, None], base, ink))
    names = np.where(chin, "bib", np.where(rng.random(m) < .6, "head_a", "head_b")).astype(object)
    L = np.where(chin, .022, .0165)
    plant(bird, p, flow, L * k**.5, np.where(chin, .0135, .0105) * k**.8, names, np.clip(base, 0, 1), np.clip(ink, 0, 1), .0030, neck_share(p), rng, 2 if fine else 1, sink=.0006, cup=.12, throat=chin * .8)

    face(bird, rng, fine, k)
    wings(bird, rng, fine)
    tail(bird, rng, fine)
    legs(bird, rng, fine)
    return bird


def neck_share(p):
    """How much of the head's turn a point follows; the neck twists under the feathers."""
    return smooth(.128, .205, p[:, 1])


def face(bird, rng, fine, k):
    # the plate itself
    g = np.linspace(-1, 1, 21 if fine else 13)
    n = len(g)
    X, Y = np.meshgrid(g * .055, .2215 + g * .043)
    X, Y = X.ravel(), Y.ravel()
    z, r = plate(X, Y)
    Z = z + .0016 + .02 * smooth(1.0, 1.25, r)
    nn = plate_normal(X, Y)
    tri = []
    for j in range(n - 1):
        for i in range(n - 1):
            a = j * n + i
            if min(r[a], r[a + 1], r[a + n], r[a + n + 1]) < 1.06:
                tri += [(a, a + 1, a + n), (a + 1, a + n + 1, a + n)]
    one = np.ones(len(X))
    bird.add("BODY", np.stack([X, Y, Z], 1), nn, cell_uv("down", (g[None] * .5 + .5).repeat(n, 0).ravel(), (g[:, None] * .5 + .5).repeat(n, 1).ravel()),
             mixc(IVORY * .8, UMBER, smooth(.8, 1.05, r)), np.stack([one, 0 * one, 0 * one, 0 * one], 1), np.concatenate([nn, r[:, None]], 1), CREAM, tri, .8)

    # rays of the disc, ring after ring from the eye to the edge
    rows = [(.0104, 30), (.0140, 38), (.0178, 44), (.0216, 50), (.0252, 54)] if fine else [(.0104, 14), (.0165, 18), (.0225, 22)]
    root, flow, rr, L = [], [], [], []
    for r0, count in rows:
        for s in (-1, 1):
            for i in range(count):
                a = 360 * (i + rng.uniform(-.3, .3)) / count
                c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
                grow = disc(a) / .032
                rad = .0098 + (r0 - .0098) * grow
                x, y = EYE[0] + rad * c, EYE[1] + rad * q
                if x < .0030:
                    continue
                f = np.array((c, q))
                near = 1 - smooth(.004, .016, x)                        # along the ridge they part, up or down
                f = f * (1 - near) + near * np.array((.35, 1.0 if q > -.15 else -1.0))
                root.append((s * x, y)); flow.append((s * f[0], f[1])); L.append((.0135 if fine else .0165) * (.85 + .3 * grow) * rng.uniform(.88, 1.12)); rr.append(rad)
    root, flow, L = np.array(root), unit(np.array(flow)), np.array(L)
    m = len(root)
    z, r = plate(root[:, 0], root[:, 1])
    nn = plate_normal(root[:, 0], root[:, 1])
    p3 = np.concatenate([root, z[:, None]], 1)
    f3 = np.concatenate([flow, np.zeros((m, 1))], 1)
    steps = 3 if fine else 1
    tip = root + flow * L[:, None]
    f3[:, 2] = (plate(tip[:, 0], tip[:, 1])[0] - z) / L
    t = np.linspace(0, 1, steps + 1)
    ring = np.stack([plate(*(root + flow * L[:, None] * q).T)[1] for q in t], 1)
    tint = mixc(IVORY, CREAM, .5 * rng.random(m))[:, None] * np.ones((1, steps + 1, 1))
    inner = np.stack([1 - smooth(.30, .50, ring[:, i]) for i in range(steps + 1)], 1)
    tint = mixc(tint, tone("7a5a42"), .75 * inner)
    plant(bird, p3, unit(f3), L, (.0046 if fine else .0085), ["face_a", "face_b"], tint, np.tile(CREAM, (m, 1)), .0022, np.ones(m), rng, steps, sink=.0004, cup=.05, face=ring, lay=False, normal=nn)

    # the ruff that closes the disc
    root, flow, nor = [], [], []
    count = 74 if fine else 30
    for s in (-1, 1):
        for row in (0, 1):
            for i in range(count):
                a = -124 + 261 * (i + rng.uniform(-.3, .3)) / (count - 1)
                rad = disc(a) * (1.0 + .055 * row)
                c, q = math.cos(math.radians(a)), math.sin(math.radians(a))
                x, y = EYE[0] + rad * c, EYE[1] + rad * q
                if x < 0:
                    continue
                root.append((s * x, y, plate(np.array([x]), np.array([y]))[0][0] - .0006 + .0022 * row))
                flow.append((s * c, q, .55 + .45 * row)); nor.append((s * c * .45, q * .45, -1.))
    root, flow = np.array(root), unit(np.array(flow))
    nor = np.array(nor)
    nor = unit(nor - (nor * flow).sum(-1, keepdims=True) * flow)
    m = len(root)
    up = smooth(.215, .245, root[:, 1])
    base = mixc(mixc(CREAM, BUFF, .6), tone("b08a5e"), up)
    plant(bird, root, flow, .0125 * (1 if fine else 1.25), .0080 * (1 if fine else 1.9), ["ruff_a", "ruff_b"], base, mixc(DEEP * .8, UMBER, .5 * rng.random(m)), .0012, np.ones(m), rng, 2 if fine else 1, sink=.0003, cup=.14, lay=False, normal=nor)

    # brows and whiskers: the white cross that gives her her look
    root, flow, L, W, col = [], [], [], [], []
    for s in (-1, 1):
        for i in range(20 if fine else 8):                             # brow
            t = (i + .5) / (20 if fine else 8)
            x, y = .0035 + .0225 * t, .2335 + .0145 * math.sin(t * 1.7) + rng.uniform(-.0012, .0012)
            root.append((s * x, y, plate(np.array([x]), np.array([y]))[0][0] - .0014 - .0022 * (1 - t)))
            flow.append((s * (.55 + .7 * t), .95 - .75 * t, .10)); L.append(.0150); W.append(.0052 if fine else .010); col.append(IVORY)
        for i in range(26 if fine else 9):                             # whiskers, over the sides of the beak
            t = (i + .5) / (26 if fine else 9)
            x, y = .0022 + .0030 * (i % 3) / 2, .2320 - .0185 * t
            root.append((s * x, y, plate(np.array([x]), np.array([y]))[0][0] - .0010))
            flow.append((s * (.50 + .35 * rng.random()), -.9 + .35 * rng.random(), .16)); L.append(.0165 - .003 * t); W.append(.0036 if fine else .008); col.append(mixc(IVORY, CREAM, .5 * rng.random()))
    root, flow = np.array(root), unit(np.array(flow))
    nor = np.tile((0., .15, -1.), (len(root), 1))
    nor = unit(nor - (nor * flow).sum(-1, keepdims=True) * flow)
    plant(bird, root, flow, np.array(L), np.array(W), ["front", "bristle", "front"], np.array(col), np.array(col), .0020, np.ones(len(root)), rng, 3 if fine else 1, sink=.0004, cup=.05, curl=-.002, lay=False, normal=nor)

    # beak: a hook, half hidden
    curve = np.array([(.2235, -.0530, .0048, .0052), (.2185, -.0592, .0046, .0050), (.2120, -.0628, .0040, .0044), (.2060, -.0634, .0029, .0034), (.2010, -.0612, .0015, .0020), (.1985, -.0590, .0003, .0004)])
    sides = 10 if fine else 6
    pos, nor, uv = [], [], []
    for j, (y, z, a, b) in enumerate(curve):
        d = unit(np.array((0, *(curve[min(j + 1, 5), :2] - curve[max(j - 1, 0), :2]))))
        out = np.array((0, d[2], -d[1])); out = out * (-1 if out[2] > 0 else 1)
        for i in range(sides):
            an = 2 * math.pi * i / sides
            v = np.array((math.sin(an) * a, 0, 0)) + out * math.cos(an) * b
            pos.append(np.array((0, y, z)) + v)
            nor.append(np.array((math.sin(an) / a, 0, 0)) + out * math.cos(an) / b)
            uv.append((i / sides, j / 5))
    tri = [t for j in range(5) for i in range(sides) for a, b in (((j * sides + i), (j * sides + (i + 1) % sides)),) for t in ((a, a + sides, b), (b, a + sides, b + sides))]
    pos, nor, uv = np.array(pos), unit(np.array(nor)), np.array(uv)
    tri = np.array(tri)
    c = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
    if (c * nor[tri[:, 0]]).sum() > 0:                                 # clockwise fronts, as Godot wants
        tri = tri[:, ::-1]
    horn = mixc(tone("c9b27a"), tone("6d5a3c"), smooth(.4, 1, uv[:, 1]))
    o = np.ones(len(pos))
    bird.add("HORN", pos, nor, cell_uv("horn", uv[:, 0], uv[:, 1]), horn, np.stack([o, 0 * o, 0 * o, 0 * o], 1), np.concatenate([nor, -o[:, None]], 1), CREAM, tri)

    # eyes, the dark skin round them, and the lids
    for s in (-1, 1):
        look = unit(np.array((s * .20, .02, -1.)))
        right = unit(np.cross(look, (0, 1, 0)))
        up = np.cross(right, look)
        M = np.stack([right, up, -look], 1)                            # columns: the ball looks along -z of its own space
        c = np.array((s * EYE[0], EYE[1], EYE[2]))
        la, lo = (11, 24) if fine else (6, 12)

        def ball(a0, a1, rad, part, blink, tint, mark, name, hood=False):
            pos, nor, uv, own = [], [], [], []
            for j in range(la + 1):
                a = a0 + (a1 - a0) * j / la
                for i in range(lo + 1):
                    b = 2 * math.pi * i / lo if not hood else math.pi * i / lo
                    if hood:                                            # half a ball, open downwards: hinge along x
                        v = np.array((math.cos(b), math.sin(b) * math.sin(a), -math.sin(b) * math.cos(a)))
                    else:
                        v = np.array((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), -math.cos(a)))
                    own.append(v); pos.append(c + M @ v * rad); nor.append(M @ v); uv.append((i / lo, j / la))
            tri = [t for j in range(la) for i in range(lo) for q in ((j * (lo + 1) + i),) for t in ((q, q + 1, q + lo + 1), (q + 1, q + lo + 2, q + lo + 1))]
            pos, nor, own, uv = np.array(pos), np.array(nor), np.array(own), np.array(uv)
            tri = np.array(tri)
            n_ = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
            if (n_ * nor[tri[:, 0]]).sum() > 0:
                tri = tri[:, ::-1]
            o = np.ones(len(pos))
            bird.add(part, pos, nor, cell_uv(name, uv[:, 0], uv[:, 1]), tint, np.stack([o, s * o, blink * o, uv[:, 1]], 1), np.concatenate([own, o[:, None]], 1), mark, tri)
        ball(0, math.radians(88), ER, "EYE", 0, tone("d98a1e"), tone("7c3a08"), "horn")
        ball(math.radians(-32), math.radians(52), ER * 1.045, "LID", 1, mixc(mixc(IVORY, BUFF, .35), UMBER, .30), DEEP, "lid", True)
        ball(math.radians(-128), math.radians(-52), ER * 1.035, "LID", -1, mixc(mixc(IVORY, BUFF, .3), UMBER, .22), DEEP, "lid", True)
        # rim of bare dark skin
        a = np.linspace(0, 2 * math.pi, 25 if fine else 13)
        ring = []
        for rad, h in ((.0089, -.0100), (.0104, -.0092), (.0122, -.0060)):
            ring.append(np.stack([np.cos(a) * rad, np.sin(a) * rad * 1.02, np.full(len(a), h)], 1))
        own = np.concatenate(ring)
        pos = c + own @ M.T
        nr = unit(np.concatenate([np.stack([np.cos(a) * q, np.sin(a) * q, np.full(len(a), -1.)], 1) for q in (-.6, .3, 1.0)])) @ M.T
        n = len(a)
        tri = np.array([t for j in range(2) for i in range(n - 1) for t in ((j * n + i, (j + 1) * n + i, j * n + i + 1), (j * n + i + 1, (j + 1) * n + i, (j + 1) * n + i + 1))])
        n_ = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
        if (n_ * nr[tri[:, 0]]).sum() > 0:
            tri = tri[:, ::-1]
        o = np.ones(len(pos))
        bird.add("HORN", pos, nr, cell_uv("skin", np.tile(np.linspace(0, 1, n), 3), np.repeat((0, .5, 1), n)), tone("2a1d18"), np.stack([o, 0 * o, 0 * o, 0 * o], 1), np.concatenate([nr, -o[:, None]], 1), CREAM, tri)


def wing_card(bird, s, L, W, name, base, mark, h, c=1.0, shingle=.13, camber=.35, curve=0.0, segs=6, dark=1.0, below=False, cup=.05):
    v = np.repeat(np.linspace(0, 1, segs + 1), 3)
    u = np.tile((-1., 0., 1.), segs + 1)
    m = len(v)
    x = u * W / 2
    c0 = np.stack([np.full(m, s), v * L, x, h - np.abs(u) * cup * W * (-1 if below else 1)], 1)
    c1 = np.tile((c, shingle, camber, curve), (m, 1))
    # rest shape, for the box only
    reach = np.interp(s, [0, 1, 2, 3], [.046, .12, .21, .28])
    pos = np.stack([reach + v * L * smooth(1.8, 3, s), .15 - v * L * (1 - smooth(1.8, 3, s)), np.full(m, .014)], 1)
    tri = strip(segs)
    tri = tri[:, ::-1] if below else tri
    for side in (1, -1):
        bird.add("WING", pos * (side, 1, 1), (0, 0, -1 if below else 1), cell_uv(name, u * .5 + .5, v), base, c0, c1, mark, tri if side > 0 else tri[:, ::-1], side * dark if False else dark)
        bird.rows[6][-1][:, 3] = PART["WING"] + (.25 if side < 0 else 0)     # .25: the left one


def wings(bird, rng, fine):
    cream = lambda: np.clip(CREAM * (1 + rng.normal(0, .03)), 0, 1)
    tan = lambda: mixc(CREAM, BUFF, .35 + .3 * rng.random())
    brown = lambda a=.5: np.clip(mixc(mixc(UMBER, DEEP, a * rng.random()), RUST, .30 * rng.random()) * (1 + rng.normal(0, .05)), 0, 1)
    n = 7 if fine else 3
    # primaries: ten fingers
    LP = [.168, .176, .186, .197, .208, .218, .226, .228, .216, .182]
    for i in range(10):
        name = "p_inner" if i < 3 else ("p_outer" if i > 7 else ("p_mid" if i % 2 else "p_mid2"))
        wing_card(bird, 2.03 + .097 * i, LP[i], .0360 - .0008 * i, name, mixc(brown(.6), DEEP, .25), tan(), .0010 - .0004 * i, 1.0, .16, .30, -.55 + .10 * i, n, cup=.03)
    LS = np.interp(np.arange(12), [0, 3, 8, 11], [.146, .152, .160, .166])
    for i in range(12):
        wing_card(bird, 1.02 + .083 * i, LS[i], .0410, "sec_a" if i % 2 else "sec_b", brown(.6), tan(), .0022 - .0001 * i, 1.0, .14, .55, -.25, n, cup=.04)
    for i in range(5):
        wing_card(bird, .52 + .10 * i, .118 + .008 * i, .0410, "tert", brown(.5), tan(), .0052 - .0005 * i, 1.0, .12, .7, 0, n, cup=.05)
    seg = 4 if fine else 1
    thick = lambda c: .0025 + .0100 * math.sqrt(max(c, 0)) * (1 - .55 * c)
    if fine:
        for i in range(3):
            wing_card(bird, 2.02 + .03 * i, .058 - .008 * i, .017, "alula", brown(.7), cream(), .0075 + .0012 * i, .25, .10, .4, -.5, 4)
    # upper coverts: long ones over the roots of the quills, then rows up to the leading edge
    for i in range(10):
        wing_card(bird, 2.03 + .095 * i, .088 - .0035 * i, .0270, "cov_b" if i % 2 else "cov_a", brown(.8), cream(), .0050, 1.0, .12, .5, -.2, seg)
    for i in range(13):
        wing_card(bird, 1.00 + .078 * i, .070, .0310, "cov_a" if i % 2 else "cov_b", brown(.55), cream(), .0058, 1.0, .12, .7, 0, seg)
    for i in range(4):
        wing_card(bird, .60 + .10 * i, .066, .0310, "cov_a", brown(.5), cream(), .0070, .95, .12, .7, 0, seg)
    rows = [(.80, 20, .047, .0250, "median"), (.58, 23, .036, .0215, "median"), (.38, 26, .030, .0185, "back_a"), (.20, 28, .025, .0160, "back_b"), (.04, 30, .020, .0140, "back_b"), (-.05, 30, .015, .0125, "back_b")]
    if not fine:
        rows = [(.75, 12, .055, .034, "median"), (.42, 13, .044, .032, "back_a"), (.06, 14, .036, .030, "back_b")]
    for c, count, L, W, name in rows:
        for i in range(count):
            s = .30 + (2.92 - .30) * (i + rng.uniform(-.2, .2)) / (count - 1)
            wing_card(bird, s, L * rng.uniform(.92, 1.08) * (1 - .25 * smooth(2.1, 2.9, s)), W, name, brown(.7), cream() if name != "back_b" else tan(), thick(c) + .0012, c, .07, 1.6 if c > .3 else 3.0, 0, 3 if fine else 1, .95)
    # below: pale, with a dark comma at the wrist
    pale = lambda: mixc(IVORY, CREAM, rng.random())
    if fine:
        low = [(1.0, 24, .068, .029), (.72, 24, .044, .024), (.45, 26, .034, .020), (.20, 28, .026, .017), (.02, 28, .017, .013)]
    else:
        low = [(.9, 14, .07, .034), (.45, 14, .045, .034)]
    for c, count, L, W in low:
        for i in range(count):
            s = .45 + 2.45 * (i + .5) / count
            comma = math.exp(-((s - 2.12) / .16)**2) * (c > .6)
            wing_card(bird, s, L, W, "under", mixc(pale(), RUST, .75 * comma), mixc(RUST, UMBER, .5), -thick(c) * .55 - .0015, c, -.05, .5, 0, 3 if fine else 1, .95, True)
    # the arm itself, so that no daylight passes between the rows
    st, prof = np.linspace(.0, 2.97, 26 if fine else 12), [(1.0, .0035), (.6, .0085), (.25, .0070), (.02, .0025), (-.04, -.0002), (.02, -.0028), (.3, -.0050), (.65, -.0045), (1.0, -.0020)]
    m = len(prof)
    c0, c1, col, nor = [], [], [], []
    for s in st:
        for c, h in prof:
            q = 1 - .6 * smooth(2.2, 2.97, s)
            c0.append((s, 0, 0, h * q)); c1.append((c, 0, 0, 0)); col.append(UMBER * .7 if h > -.001 else CREAM * .85); nor.append((0, 0, 1 if h > -.001 else -1))
    tri = np.array([t for j in range(len(st) - 1) for i in range(m - 1) for a in (j * m + i,) for t in ((a, a + 1, a + m), (a + 1, a + m + 1, a + m))])
    uv = cell_uv("down", np.tile(np.linspace(0, 1, m), len(st)), np.repeat(st / 3, m))
    for side in (1, -1):
        bird.add("WING", (side * .1, .15, .014), np.array(nor), uv, np.array(col), np.array(c0), np.array(c1), CREAM, tri if side > 0 else tri[:, ::-1], .7)
        bird.rows[6][-1][:, 3] = PART["WING"] + (.25 if side < 0 else 0)


def tail(bird, rng, fine):
    n = 6 if fine else 3
    v = np.repeat(np.linspace(0, 1, n + 1), 3)
    u = np.tile((-1., 0., 1.), n + 1)
    m = len(v)
    for i in range(12):
        a = (i - 5.5) / 5.5
        side = 1 if a > 0 else -1
        L = .150 - .014 * a * a
        W = .0345
        c0 = np.stack([np.full(m, a), v * L, u * W / 2, .0030 - .0032 * abs(a) - np.abs(u) * .03 * W], 1)
        base = mixc(mixc(UMBER, DEEP, .3 + .3 * rng.random()), RUST, .25)
        bird.add("TAIL", np.stack([a * .02 + u * W / 2, -.06 - v * L, .05 + v * .05], 1), (0, 0, 1), cell_uv("tail_in" if abs(a) < .3 else "tail_out", u * .5 + .5, v, side < 0), base, c0, (side * .10, .5, 0, 0), mixc(CREAM, BUFF, .3), strip(n))
    rows = [(.075, .028, .0055, 9), (.050, .026, .0085, 8)] if fine else [(.07, .036, .0065, 5)]
    for L, W, h, count in rows:                                        # coverts over and under its root
        for below in (False, True):
            for i in range(count):
                a = (i / (count - 1) * 2 - 1) * .95
                q = 3 if fine else 1
                v2, u2 = np.repeat(np.linspace(0, 1, q + 1), 3), np.tile((-1., 0., 1.), q + 1)
                hh = (-1 if below else 1) * (h - .003 * a * a - np.abs(u2) * .05 * W)
                c0 = np.stack([np.full(len(v2), a), v2 * L - .012, u2 * W / 2, hh], 1)
                tri = strip(q)
                bird.add("TAIL", np.stack([a * .02 + u2 * W / 2, -.05 - v2 * L, .05 + v2 * .03], 1), (0, 0, -1 if below else 1), cell_uv("belly" if below else "cov_a", u2 * .5 + .5, v2), IVORY if below else mixc(UMBER, DEEP, .3 * rng.random()), c0, (0, .5, 0, 0), RUST if below else CREAM, tri[:, ::-1] if below else tri)


def legs(bird, rng, fine):
    """Feathered down to the toes, like the owls of the north."""
    prof = [(0, .021), (.35, .019), (.7, .0135), (1.0, .0098), (1.3, .0080), (1.7, .0074), (1.94, .0080), (2.0, .0055)]
    ss, rr = np.array(prof).T
    sides = 10 if fine else 6
    for side in (1, -1):
        c0, c1, uv = [], [], []
        for j, (s, r) in enumerate(prof):
            for i in range(sides + 1):
                a = 2 * math.pi * i / sides
                c0.append((s, math.cos(a) * r * .86, math.sin(a) * r * .86, 0)); c1.append((math.cos(a), 0, math.sin(a), side)); uv.append((i / sides, j / 7))
        w = sides + 1
        tri = np.array([t for j in range(7) for i in range(sides) for a in (j * w + i,) for t in ((a, a + w, a + 1), (a + 1, a + w, a + w + 1))])
        uv = np.array(uv)
        bird.add("LEG", (side * .025, -.05, 0), (0, 0, -1), cell_uv("down", uv[:, 0], uv[:, 1]), CREAM * .8, np.array(c0), np.array(c1), CREAM, tri if side > 0 else tri, .7)
        rows = np.linspace(.10, 1.90, 15 if fine else 6)
        for j, s in enumerate(rows):
            r = float(np.interp(s, ss, rr))
            count = max(6, int(2 * math.pi * r / (.0048 if fine else .0105)))
            for i in range(count):
                a = 2 * math.pi * (i + .5 * (j % 2) + rng.uniform(-.2, .2)) / count
                L, W = (.0175, .0095) if s > .8 else (.024, .014)
                if not fine:
                    L, W = L * 1.4, W * 1.7
                q = 2 if fine else 1
                v, u = np.repeat(np.linspace(0, 1, q + 1), 3), np.tile((-1., 0., 1.), q + 1)
                ca, sa = math.cos(a), math.sin(a)
                rad = r - .0010 + .0040 * v
                off = u * W / 2
                x, z = ca * rad - sa * off, sa * rad + ca * off
                bird.add("LEG", (side * .025, -.05, 0), (0, 0, -1), cell_uv("leg_a" if rng.random() < .4 else "leg_b", u * .5 + .5, v), mixc(CREAM, BUFF, .5 * rng.random()), np.stack([np.full(len(v), s), x, z, v * L], 1),
                         np.stack([ca - sa * u * .3, 0 * u, sa + ca * u * .3, np.full(len(u), float(side))], 1), RUST, strip(q)[:, ::-1])
        # toes: two in front, two behind; the claw goes on where the toe ends
        for a, long in ((-15, .0290), (17, .0310), (162, .0250), (202, .0235)):
            n = 9 if fine else 5
            sid = 8 if fine else 5
            c0, c1, col, uv = [], [], [], []
            for j in range(n + 5):
                if j <= n:
                    l = long * j / n
                    pad = 1 + .16 * math.sin(j / n * math.pi * 3)**2
                    r, up = (.0052 - .0011 * j / n) * pad, .0050 - .0008 * j / n
                    tint = mixc(tone("b9a27c"), tone("8f7a5a"), j / n)
                else:                                                  # claw
                    f = (j - n) / 4
                    l = long + .0125 * math.sin(f * 1.25)
                    r, up = .0029 * (1 - f)**.8 + .00015, .0050 + .0014 * math.sin(f * 2.2) - .0068 * f * f
                    tint = tone("1c1613")
                for i in range(sid + 1):
                    q = 2 * math.pi * i / sid
                    c0.append((math.radians(a) * side, l, math.cos(q) * r, up + math.sin(q) * r * .92)); c1.append((math.cos(q), 0, math.sin(q), side)); col.append(tint); uv.append((i / sid, l / .045))
            w = sid + 1
            tri = np.array([t for j in range(n + 4) for i in range(sid) for b in (j * w + i,) for t in ((b, b + 1, b + w), (b + 1, b + w + 1, b + w))])
            uv = np.array(uv)
            bird.add("FOOT", (side * .025, -.10, 0), (0, 1, 0), cell_uv("skin", uv[:, 0], uv[:, 1]), np.array(col), np.array(c0), np.array(c1), CREAM, tri)
            if fine:                                                   # down on the back of the toe
                for j in range(5):
                    l = long * (.02 + .15 * j)
                    v, u = np.repeat((0., 1.), 3), np.tile((-1., 0., 1.), 2)
                    c0 = np.stack([np.full(6, math.radians(a) * side), l + v * .0125, u * .0040, .0096 + .0022 * v - .0016 * np.abs(u) - .0004 * j], 1)
                    bird.add("FOOT", (side * .025, -.10, 0), (0, 1, 0), cell_uv("leg_b", u * .5 + .5, v), mixc(CREAM, BUFF, .4 * rng.random()), c0, np.stack([u * .4, 0 * u, 1 + 0 * u, np.full(6, float(side))], 1), CREAM, strip(1)[:, ::-1])


if __name__ == "__main__":
    if "mesh" not in args:
        paint_atlas()
    raws, info = b"", {"levels": [], "cells": CELL, "eye": EYE.tolist(), "eye_radius": ER, "neck": [0, .196, .004]}
    for fine in (True, False):
        r, n, t = build(fine).save()
        info["levels"].append({"at": len(raws), "count": n, "tris": t})
        raws += r
        print("niveau", "proche" if fine else "lointain", n, "sommets", t, "triangles")
    (GAME / "models" / "beasts" / "chouette.bin").write_bytes(raws)
    (GAME / "models" / "beasts" / "chouette.json").write_text(json.dumps(info), encoding="utf-8")
    print("export %.2f Mo" % (len(raws) / 1e6))
