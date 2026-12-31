"""Prises des mains : ferme chaque doigt sur l'arme jusqu'au contact, comme une vraie main.

    blender -b --python-exit-code 1 -P arms_grasp.py -- <arme>[,<arme>] [only=fore,grip]

Chaque arme décrit ses prises (HOLDS) : main, pièce tenue, direction des doigts, face de la paume, point visé.
Sortie : work/arms/bake/<arme>_holds.json, avec le repère de la main (repère de la pièce) et 21 angles.
"""
import importlib
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import arms_build as B
import arms_hands as H
from arms_kit import B2G, RAW, Kit, args, unit

MIRROR = np.diag([-1.0, 1.0, 1.0])
PALM = np.array([0.002, -0.0135, -0.056])       # creux de la paume, repère de la main
# Points de la paume qui portent (centre, rayon).
PADS = [((0.021, -0.0030, -0.078), 0.0135), ((0.004, -0.0010, -0.080), 0.0140), ((-0.013, -0.0025, -0.076), 0.0135), ((-0.027, -0.0062, -0.060), 0.0125),
        ((0.028, -0.0130, -0.030), 0.0140), ((-0.022, -0.0070, -0.028), 0.0140), ((0.002, 0.0010, -0.050), 0.0150)]
LIMIT = np.array([1.62, 1.86, 1.25])            # flexion totale de chaque articulation


class Solid:
    """Surface tenue ; distances signées dans le repère de la main gauche (miroir pour la droite)."""

    def __init__(self, objects, mirror):
        V, F, base = [], [], 0
        for ob in objects:
            me = ob.data
            co = np.empty(len(me.vertices) * 3)
            me.vertices.foreach_get("co", co)
            p = B2G(co.reshape(-1, 3))
            V += [tuple(q) for q in p]
            F += [tuple(base + i for i in f.vertices) for f in me.polygons]
            base += len(me.vertices)
        self.tree = BVHTree.FromPolygons(V, F)
        self.mirror = mirror

    def gap(self, P):
        out = np.empty(len(P))
        for i, p in enumerate(P):
            q = Vector((-p[0], p[1], p[2]) if self.mirror else p)
            at, n, _, d = self.tree.find_nearest(q, 0.12)
            if at is None:
                out[i] = 0.12
            else:
                out[i] = -d if (q - at).dot(n) < 0 and d < 0.030 else d
        return out


def frame(fingers, palm):
    """Repère de la main : -z vers les doigts, -y vers ce que regarde la paume."""
    z = -unit(fingers)
    y = -np.asarray(palm, float)
    y = unit(y - z * (y @ z))
    return np.stack([np.cross(y, z), y, z], 1)


def samples(q, r, link):
    a, b = q[link], q[link + 1]
    n = 5
    k = np.linspace(0.12, 1.0, n)[:, None]
    taper = (1.03, 0.95, 0.88)[link]
    pts = a + (b - a) * k
    if link == 2:
        pts[-1] = b - unit(b - a) * r * 0.85
    return pts, r * taper


def solve(spec, solid, look):
    s = look["scale"]
    skin = look["thick"] * 0.8
    mirror = spec["hand"] == "R"
    M = MIRROR if mirror else np.eye(3)
    f, palm, at = (M @ np.asarray(spec[k], float) for k in ("fingers", "palm", "at"))
    R = frame(f, palm)
    n = -R[:, 1]                                   # direction de la paume
    t = at - R @ (PALM * s)
    t = t - n * 0.070
    pads = np.array([p for p, _ in PADS]) * s
    rad = np.array([r for _, r in PADS]) * s + skin
    if spec.get("press", True):
        # La paume avance jusqu'à toucher.
        for _ in range(400):
            if (solid.gap(t + pads @ R.T) - rad).min() < 0.0002:
                break
            t = t + n * 0.0004
    else:
        t = at - R @ (PALM * s)
    t = t + n * spec.get("sink", 0.0012)
    pose = np.zeros(21)
    world = lambda q: t + q @ R.T
    start = spec.get("start", {})
    for k, name in enumerate(H.NAMES):
        if name in spec.get("free", {}):
            pose[k * 4:k * 4 + 4] = spec["free"][name]
            continue
        if name in spec.get("tips", {}):
            pose[k * 4:k * 4 + 4] = reach(k, name, M @ np.asarray(spec["tips"][name], float), solid, world, pose, s, skin)
            continue
        a = np.array(start.get(name, start.get("all", (-0.35, -0.45, -0.25))), float)
        first = a.copy()
        spread = spec.get("spread", {}).get(name, 0.0)
        live = [True, True, True]
        rate = np.array(spec.get("rate", (1.0, 1.0, 0.62)))
        step = 0.02
        for _ in range(260):
            b = a + step * rate * np.array(live)
            b = np.minimum(b, LIMIT - np.array(H.REST))
            if np.allclose(a, b):
                break
            pose[k * 4:k * 4 + 4] = (*b, spread)
            q, r = H.pose_points(pose, s)[name]
            touch = -1
            for link in range(3):
                P, rr = samples(q, r, link)
                if (solid.gap(world(P)) - rr - skin).min() < -0.0004:
                    touch = link
            if touch >= 0:
                for j in range(touch + 1):
                    live[j] = False
                if touch == 2:
                    break
                continue
            a = b
        if (a - first).sum() < 0.35 or name in spec.get("wrap", ()):
            a = wrap(k, name, solid, world, pose, s, skin, spread)
        pose[k * 4:k * 4 + 4] = (*a, spread)
    if "thumb" in spec.get("free", {}):
        pose[16:21] = spec["free"]["thumb"]
    else:
        pose[16:21] = thumb(M @ np.asarray(spec["thumb"], float), solid, world, pose, s, skin, spec.get("thumb_start"), None if "nail" not in spec else R.T @ (M @ unit(np.asarray(spec["nail"], float))))
    A = M @ R @ M
    return A, M @ t, pose


def search(cost, x0, spread, lo, hi, rounds=1400, seed=4):
    q = np.random.default_rng(seed)
    best, val = np.array(x0, float), cost(x0)
    sig = np.array(spread, float)
    for i in range(rounds):
        x = np.clip(best + q.normal(0, 1, len(best)) * sig * (0.25 + 0.75 * (1 - i / rounds)), lo, hi)
        v = cost(x)
        if v < val:
            best, val = x, v
    return best, val


def wrap(k, name, solid, world, pose, s, skin, spread):
    """Doigt coincé au départ : on cherche la meilleure enveloppe."""
    def cost(x):
        p = pose.copy()
        p[k * 4:k * 4 + 4] = (*x, spread)
        q, r = H.pose_points(p, s)[name]
        bad = hug = 0.0
        for link in range(3):
            P, rr = samples(q, r, link)
            g = solid.gap(world(P)) - rr - skin
            bad += np.clip(-g - 0.0006, 0, None).sum()
            hug += np.clip(g, 0, None).min() * (1, 1, 1.4)[link]
        return bad * 6 + hug + 0.002 * (x[2] - 0.62 * x[1]) ** 2
    hi = LIMIT - np.array(H.REST)
    best = min((search(cost, x, (0.3, 0.3, 0.2), (-0.5, -0.6, -0.3), hi, 420) for x in ((0.3, 0.5, 0.3), (0.7, 0.8, 0.5), (1.0, 1.1, 0.7))), key=lambda q: q[1])
    print("   ", name, "enveloppe %.4f" % best[1])
    return best[0]


def reach(k, name, target, solid, world, pose, s, skin):
    """Doigt dont la pulpe vient se poser sur un point (la détente)."""
    def cost(x):
        p = pose.copy()
        p[k * 4:k * 4 + 4] = x
        q, r = H.pose_points(p, s)[name]
        bad = 0.0
        for link in range(3):
            P, rr = samples(q, r, link)
            g = solid.gap(world(P)) - rr - skin
            bad += np.clip(-g - (0.002 if link == 2 else 0.0008), 0, None).sum()
        tip = world((q[2] * 0.25 + q[3] * 0.75)[None])[0]
        return np.linalg.norm(tip - target) * 1.0 + bad * 6 + 0.0016 * ((x[2] - 0.6 * x[1]) ** 2 + 4 * x[3] ** 2)
    best = min((search(cost, x, (0.35, 0.35, 0.25, 0.08), (-0.6, -0.65, -0.4, -0.30), (1.2, 1.2, 0.8, 0.30), 900) for x in ((0.0, 0.0, 0.0, 0.0), (0.6, 0.3, 0.1, 0.0))), key=lambda q: q[1])
    print("   ", name, "coût %.4f" % best[1])
    return best[0]


def thumb(target, solid, world, pose, s, skin, start=None, nail=None):
    """Pouce : la pulpe se pose près du point visé, sans traverser."""
    def cost(x):
        p = pose.copy()
        p[16:21] = x
        q, r = H.pose_points(p, s)["thumb"]
        bad = 0.0
        for link in range(1, 3):
            P, rr = samples(q, r, link)
            g = solid.gap(world(P)) - rr - skin
            bad += np.clip(-g - 0.0006, 0, None).sum()
            if link == 2:
                hug = abs(g[-2])
        # Le pouce ne traverse pas l'index ni le majeur.
        for other in ("index", "middle"):
            o, ro = H.pose_points(p, s)[other]
            for a in (0.4, 0.9):
                for l in (1, 2):
                    pt = q[l] + (q[l + 1] - q[l]) * a
                    for m in range(3):
                        u = o[m + 1] - o[m]
                        w = np.clip((pt - o[m]) @ u / (u @ u), 0, 1)
                        bad += max(0.0, r * 0.9 + ro * 0.9 - np.linalg.norm(pt - o[m] - u * w)) * 0.8
        tip = world((q[2] * 0.2 + q[3] * 0.8)[None])[0]
        if nail is not None:                   # l'ongle regarde où l'on veut : le pouce se lit d'en haut
            bad += 0.006 * (1.0 - float(H.thumb_nail(p) @ nail))
        return np.linalg.norm(tip - target) * 0.8 + bad * 5 + hug * 1.2 + 0.0022 * float((np.asarray(x) ** 2 * (1.2, 1.2, 1.2, 0.5, 0.5)).sum())
    lo, hi = (-0.9, -0.9, -0.9, -0.5, -0.5), (0.9, 0.9, 0.9, 0.95, 1.1)
    if nail is not None:
        lo, hi = (-1.2, -1.2, -1.5, -0.5, -0.4), (1.2, 1.2, 1.5, 0.95, 1.0)
    begins = [start] if start is not None else [(0, 0, 0, 0, 0), (0.3, 0.4, 0, 0.3, 0.2), (-0.4, -0.3, 0, 0.2, 0.3), (0.0, 0.5, -0.5, 0.4, 0.4)]
    best = min((search(cost, x, (0.3, 0.3, 0.3, 0.25, 0.25), lo, hi, 700) for x in begins), key=lambda q: q[1])
    print("    pouce coût %.4f" % best[1])
    return best[0]


def show(kit, name, holds, look, views, tier="0"):
    """Aperçu en argile : arme et mains posées."""
    from mathutils import Matrix
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.samples = 8
    s.cycles.use_denoising = True
    s.render.resolution_x, s.render.resolution_y = 640, 390
    s.render.image_settings.file_format = "JPEG"
    B.world(2.5)
    def clay(ob, rgb, rough=0.6):
        m = bpy.data.materials.new("clay")
        m.use_nodes = True
        q = m.node_tree.nodes["Principled BSDF"].inputs
        q["Base Color"].default_value, q["Roughness"].default_value = (*rgb, 1), rough
        ob.data.materials.clear()
        ob.data.materials.append(m)
    for o in kit.items:
        clay(o, (0.12, 0.14, 0.17) if "steel" in o["skin"] else (0.42, 0.28, 0.12) if o["skin"].startswith("br") else (0.25, 0.15, 0.09))
        o.hide_render = tier not in o["tiers"]
    V, F, W = H.cached(look)
    for key, h in holds.items():
        P = H.skinned(V, W, h["pose"]) * H.LOOKS[look]["scale"]
        A = np.stack([h["x"], h["y"], h["z"]], 1)
        if h["hand"] == "R":
            P = P * (-1, 1, 1)
        P = P @ A.T + np.array(h["at"]) + np.array(kit.pivots[h["part"]])
        kit.cur["part"] = "Hold_" + key
        ob = kit.add("hand", P, F if h["hand"] == "L" else F[:, ::-1], 180, weld=False)
        clay(ob, (0.55, 0.33, 0.24) if h["hand"] == "L" else (0.33, 0.42, 0.50))
    for view in views:
        for k, (eye, aim) in {"fps": (None, None), "gauche": ((-0.42, 0.08, -0.05), (0, -0.03, -0.12)), "dessous": ((-0.22, -0.38, -0.12), (0, -0.03, -0.12)), "droite": ((0.42, 0.16, -0.02), (0, -0.03, -0.08)),
                              "prise": ((-0.16, 0.10, 0.02), (0, -0.03, 0.05)), "pres": ((-0.24, 0.08, -0.20), (0, -0.03, -0.27))}.items():
            if k != view:
                continue
            if eye is None:
                s.camera = B.camera("fps", importlib.import_module("arms_" + name).POSE)
            else:
                cam = B.camera("lock", None)
                eye, aim = np.array(eye), np.array(aim)
                f = unit(aim - eye)
                x = unit(np.cross(f, (0, 1, 0)))
                M = np.eye(4)
                from arms_kit import G2B
                M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = G2B(x), G2B(np.cross(x, f)), G2B(-f), G2B(eye)
                cam.matrix_world = Matrix(M.tolist())
                cam.data.angle = math.radians(48)
                s.camera = cam
            s.render.filepath = str(RAW / "look" / f"prise_{name}_{view}.jpg")
            bpy.ops.render.render(write_still=True)
            B.say("image", view)


def main():
    words, opt = args()
    for name in words[0].split(","):
        mod = importlib.import_module("arms_" + name)
        kit = Kit(name)
        mod.build(kit)
        path = RAW / "bake" / f"{name}_holds.json"
        out = json.load(open(path)) if path.exists() and "only" in opt else {}
        for key, spec in mod.HOLDS.items():
            if "only" in opt and key not in opt["only"].split(","):
                continue
            parts = spec.get("solid", [spec["part"]])
            obs = [o for o in kit.items if o["part"] in parts and spec.get("tier", "0") in o["tiers"]]
            A, t, pose = solve(spec, Solid(obs, spec["hand"] == "R"), H.LOOKS[mod.WHO])
            pivot = np.array(kit.pivots[spec["part"]])
            out[key] = {"hand": spec["hand"], "part": spec["part"], "x": A[:, 0].tolist(), "y": A[:, 1].tolist(), "z": A[:, 2].tolist(), "at": (t - pivot).tolist(), "pose": [round(float(v), 4) for v in pose]}
            B.say(name, key, np.round(t, 3), np.round(pose, 2).tolist())
        json.dump(out, open(path, "w"), indent=1)
        if "views" in opt:
            shown = {k: v for k, v in out.items() if k in opt.get("show", "fore,grip").split(",")}
            show(kit, name, shown, mod.WHO, opt["views"].split(","), opt.get("tier", "0"))


if __name__ == "__main__":
    main()
