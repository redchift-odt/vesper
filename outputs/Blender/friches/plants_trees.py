"""Arbres de jeu des Friches, à partir des arbres scannés de Poly Haven.

    blender -b --factory-startup --python-exit-code 1 -P plants_trees.py -- <espèce> [bake]

Le tronc et les branches maîtresses sont simplifiés ; les dizaines de milliers de feuilles sont regroupées
en rameaux, et chaque rameau devient quelques cartes orientées comme lui. Les images des cartes sont des
rendus des vrais rameaux du même arbre. Trois niveaux de détail : <espèce>_wood0..2 et <espèce>_leaf0..2.
"""
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plants_kit as kit  # noqa: E402

# height: metres at scale 1. twigs: clusters per level. shrink: leaf size on the cards against the scan.
SPECIES = {
    "plane": dict(model="jacaranda_tree", trunk="jacaranda_tree_trunk", limb="jacaranda_tree_branches",
                  leaf="jacaranda_tree_leaves", tex=("jacaranda_tree_trunk", "jacaranda_tree_branches", "jacaranda_tree_leaves"),
                  height=15.0, sink=0.35, twigs=(1000, 620, 200), shrink=0.8, size=1.25, trunk_tris=(5200, 1500, 260),
                  limb_len=(0.10, 0.22, 0.5), limb_tris=(7000, 1200, 160), seed=3, depth=0.14, cover=0.5),
    "ash": dict(model="tree_small_02", trunk="tree_small_02_trunk", limb="tree_small_02_branches",
                leaf="tree_small_02_leaves", tex=("tree_small_02", "tree_small_02_branch", "tree_small_02_leaves"),
                height=12.5, sink=0.3, twigs=(850, 560, 180), shrink=0.8, size=1.2, trunk_tris=(4600, 1300, 220),
                limb_len=(0.09, 0.16, 0.5), limb_tris=(4500, 900, 0), seed=5, zoom=0.8, depth=0.4, cover=0.42),
    "fig": dict(model="island_tree_02", trunk="island_tree_02", limb="island_tree_02_branches",
                leaf="island_tree_02_leaves", tex=("island_tree_02", "island_tree_02_branches", "island_tree_02_leaves"),
                height=9.0, sink=0.35, twigs=(850, 540, 170), shrink=0.52, size=1.2, trunk_tris=(6000, 1700, 300),
                limb_len=(0.10, 0.2, 0.5), limb_tris=(5000, 900, 0), seed=7, cover=0.42),
    "giant": dict(model="island_tree_01", trunk="island_tree_01", limb="island_tree_01_branches",
                  leaf="island_tree_01_leaves", tex=("island_tree_01", "island_tree_01_branches", "island_tree_01_leaves"),
                  height=20.0, sink=0.5, twigs=(2400, 1300, 380), shrink=0.42, size=1.2, trunk_tris=(16000, 5000, 900),
                  limb_len=(0.05, 0.12, 0.3), limb_tris=(16000, 3000, 0), seed=9, cover=0.45),
}
COLS, ROWS, CELL = 4, 2, 512


def frame(d, r):
    """Card axes of a spray growing along d: side, up, normal (leaves lie flat, the normal looks up)."""
    up = kit.norm(d)
    n = np.array([0.0, 0.0, 1.0]) - up * up[2]
    if np.linalg.norm(n) < 0.25:
        n = r.normal(size=3)
        n -= up * n.dot(up)
    n = kit.norm(n)
    return np.cross(up, n), up, n


def spin(side, n, angle):
    c, s = np.cos(angle), np.sin(angle)
    return side * c + n * s, n * c - side * s


def main():
    name = sys.argv[sys.argv.index("--") + 1]
    baking = "bake" in sys.argv
    cfg = SPECIES[name]
    r = np.random.default_rng(cfg["seed"])
    (soup, mats), = kit.load(cfg["model"]).values()
    top = soup.v[:, 2].max()
    k = cfg["height"] / top
    trunk = soup.pick(soup.mat == mats.index(cfg["trunk"]))
    limb = soup.pick(soup.mat == mats.index(cfg["limb"]))
    leaf = soup.pick(soup.mat == mats.index(cfg["leaf"]))
    foot = trunk.v[trunk.v[:, 2] < trunk.v[:, 2].min() + 0.12 * top]
    base = np.array([*np.median(foot[:, :2], 0), 0.0])
    for s in (trunk, limb, leaf):
        s.v = (s.v - base) * k - np.array([0, 0, cfg["sink"]])
        s.mat[:] = 0
    H = cfg["height"]

    leaf_label = kit.components(leaf)
    leaf_at, leaf_area, _ = kit.piece_stats(leaf, leaf_label)
    limb_label = kit.components(limb)
    limb_at, limb_area, limb_len = kit.piece_stats(limb, limb_label)
    print(name, "leaves", len(leaf_at), "limbs", len(limb_at), "median leaf area", np.median(leaf_area), flush=True)

    # Points of the wood that is kept: every spray grows away from the closest one.
    big = limb_len > cfg["limb_len"][0] * H
    kept = limb.pick(big[limb_label])
    wood = np.concatenate([trunk.v[::7], kept.v[::5]])
    wood = wood[wood[:, 2] > 0.15 * H]
    crown = np.average(leaf_at, axis=0, weights=leaf_area)
    spread = np.percentile(np.abs(leaf_at - crown), 92, axis=0)

    def clusters(count, seed):
        c, own = kit.kmeans(leaf_at, count, leaf_area, seed=seed)
        n = len(c)
        w = np.bincount(own, leaf_area, n)
        d2 = ((leaf_at - c[own]) ** 2).sum(1)
        radius = np.sqrt(np.bincount(own, leaf_area * d2, n) / w) * 1.5
        near = wood[kit.nearest(c, wood)[0]]
        out = kit.norm(c - near) + 0.55 * kit.norm((c - crown) / spread) + np.array([0, 0, 0.15])
        return c, radius, kit.norm(out), w

    # Eight typical sprays, rendered from above; the picture covers 1/shrink times the ground of a card.
    c, radius, out, weight = clusters(cfg["twigs"][0], 11)
    span = np.median(radius)
    if baking:
        # Real sprays that let the sky through: thin slices of the crown, neither solid nor empty.
        half = span / cfg["shrink"] * 1.05 / cfg.get("zoom", 1.0)
        depth, target = cfg.get("depth", 0.75), cfg.get("cover", 0.4)
        middle = leaf.v[leaf.t].mean(1)
        tried = []
        for i in r.permutation(np.flatnonzero(c[:, 2] > 0.3 * H))[:140]:
            side, up, n = frame(out[i], r)
            axes = np.stack([side, up, n])
            q = (leaf_at - c[i]) @ axes.T / half
            wide = 0.86 * np.sqrt(np.clip(1 - np.clip(q[:, 1] * 0.95 + 0.1, -1, 1) ** 2, 0.0, 1))
            keep = (np.abs(q[:, 0]) < wide * (0.75 + 0.25 * r.random(len(q)))) & (np.abs(q[:, 1]) < 0.86) & (np.abs(q[:, 2]) < depth)
            if keep.sum() < 6:
                continue
            spot = (middle[keep[leaf_label]] - c[i]) @ axes.T / half
            grid = np.histogram2d(spot[:, 0], spot[:, 1], bins=40, range=((-1, 1), (-1, 1)))[0]
            covered = (grid > 0).mean() / 0.62
            balance = np.abs(spot[:, :2].mean(0)).sum()
            tried.append((abs(covered - target) * 3 + balance, i, axes, keep))
        tried.sort(key=lambda t: t[0])
        picks = []
        for t in tried:
            if len(picks) < COLS * ROWS and all(np.linalg.norm(c[t[1]] - c[o[1]]) > half for o in picks):
                picks.append(t)
        cells = []
        for _, i, axes, keep in picks:
            part = leaf.pick(keep[leaf_label])
            part.mat[:] = 0
            q = (limb_at - c[i]) @ axes.T / half
            keep = (np.linalg.norm(q[:, :2] * (1.05, 0.95), axis=1) < 0.72) & (np.abs(q[:, 2]) < max(depth, 0.3)) & (limb_len < 1.5 * half) & ~big
            twig = limb.pick(keep[limb_label]) if keep.any() else None
            pieces = [part]
            if twig is not None and len(twig.t):
                twig.mat[:] = 1
                pieces.append(twig)
            piece = kit.join(pieces)
            piece.v = (piece.v - c[i]) @ axes.T / half * 0.98
            cells.append(piece)
        kit.bake(name, cells, COLS, ROWS, CELL,
                 [kit.images_of(cfg["model"], cfg["tex"][2]), kit.images_of(cfg["model"], cfg["tex"][1])])

    kit.reset()
    objects = []
    # Wood: the scanned trunk and the limbs that carry the crown.
    for lod in range(3):
        parts = [kit.decimate(trunk, cfg["trunk_tris"][lod])]
        parts[0].mat[:] = 0
        if cfg["limb_tris"][lod]:
            some = limb.pick((limb_len > cfg["limb_len"][lod] * H)[limb_label])
            some = kit.decimate(some, cfg["limb_tris"][lod])
            some.mat[:] = 1
            parts.append(some)
        s = kit.join(parts)
        col = np.ones((len(s.t), 3, 4))
        p = s.v[s.t]
        e = np.linalg.norm((p - crown) / (spread * 1.25), axis=2)
        col[..., 0] = np.where(p[..., 2] > crown[2] - spread[2], 0.5 + 0.5 * np.clip(e, 0, 1), 1.0)
        col[..., 1] = np.clip((p[..., 2] / H) ** 1.5, 0, 1)
        col[..., 2] = 0.5
        objects.append(kit.add_object(f"{name}_wood{lod}", kit.make_mesh(f"{name}_wood{lod}", s, normals=kit.smooth_normals(s), colors=col, mats=len(parts))))

    # Leaves: three crossed cards per spray up close, one or two far away.
    for lod, count in enumerate(cfg["twigs"]):
        c, radius, out, weight = clusters(count, 11 + lod)
        boughs, own = kit.kmeans(c, 14 if name != "giant" else 30, weight, seed=4)
        above = np.zeros(len(c))
        reach = 0.16 * H
        for i in range(len(c)):
            d = c - c[i]
            dist = np.linalg.norm(d, axis=1)
            cone = (dist > 0.01) & (dist < reach) & ((d[:, 2] / np.maximum(dist, 1e-6)) > 0.35)
            above[i] = weight[cone].sum()
        ao = 1.0 / (1.0 + 1.3 * above / np.percentile(above, 80))
        rim = np.clip(np.linalg.norm((c - crown) / (spread * 1.15), axis=1), 0, 1.1)
        ao = np.clip(0.35 + 0.45 * ao + 0.35 * rim ** 2, 0.4, 1.0)
        V, T, UV, N, C, n = [], [], [], [], [], 0
        med = np.median(radius)
        for i in range(len(c)):
            size = 2.0 * np.clip(radius[i], 0.7 * med, 1.45 * med) * cfg["size"] * (1.0, 1.05, 1.1)[lod]
            d = kit.norm(out[i] + r.normal(size=3) * 0.22)
            side, up, nn = frame(d, r)
            first = r.uniform(-0.35, 0.35)
            turns = ([first, first + r.uniform(0.9, 1.3), first - r.uniform(0.9, 1.3)], [first, first + 1.45], [first + 0.4, first - 1.1])[lod]
            for a, turn in enumerate(turns):
                s2, n2 = spin(side, nn, turn)
                shift = up * r.uniform(-0.12, 0.12) * size
                v, t, uv = kit.card(c[i] + shift, up, s2, n2, size * r.uniform(0.92, 1.08), size, kit.cell_uv(int(r.integers(COLS * ROWS)), COLS, ROWS),
                                    bend=0.28 if lod < 2 else 0.0, rows=2 if lod < 1 else 1, flip=bool(r.integers(2)))
                puff = kit.norm(v - boughs[own[i]]) * 0.55 + kit.norm((v - crown) / spread) * 0.45 + np.array([0, 0, 0.25]) + kit.norm(v - c[i]) * 0.35
                V.append(v)
                T.append(t + n)
                UV.append(uv[t])
                N.append(kit.norm(puff)[t])
                col = np.empty((len(v), 4))
                inner = np.linspace(0.82, 1.0, len(v) // 2).repeat(2)
                col[:, 0] = np.clip(ao[i] * inner, 0, 1)
                col[:, 1] = np.clip((v[:, 2] / H) ** 1.5, 0, 1)
                col[:, 2] = (i * 0.618034) % 1.0
                col[:, 3] = np.linspace(0, 1, len(v) // 2).repeat(2)
                C.append(col[t])
                n += len(v)
        s = kit.Soup(np.concatenate(V), np.concatenate(T), np.concatenate(UV))
        objects.append(kit.add_object(f"{name}_leaf{lod}", kit.make_mesh(f"{name}_leaf{lod}", s, normals=np.concatenate(N), colors=np.concatenate(C))))
    kit.export(objects, name)

    # Trunk outline for collisions, climbing ivy and the grapple.
    rings = []
    for z in np.arange(0.0, 0.75 * H, 0.5):
        p = trunk.v[np.abs(trunk.v[:, 2] - z) < 0.3]
        row = []
        if len(p) > 12:
            a = np.arctan2(p[:, 1], p[:, 0])
            rad = np.hypot(p[:, 0], p[:, 1])
            for q in range(24):
                want = -np.pi + (q + 0.5) * np.pi / 12
                close = np.abs((a - want + np.pi) % (2 * np.pi) - np.pi) < 0.2
                row.append(round(float(np.percentile(rad[close], 85)), 3) if close.any() else 0.0)
        rings.append(row)
    kit.save_json(name, {"height": H, "step": 0.5, "rings": rings, "crown": [round(float(x), 2) for x in crown], "spread": [round(float(x), 2) for x in spread]})


main()
