"""Sous-bois et arbustes des Friches : maillages scannés allégés (de près) et cartes rendues depuis eux (de loin).

    blender -b --factory-startup --python-exit-code 1 -P plants_under.py -- [bake]

under.glb : <plante>_near (feuilles réelles simplifiées) et <plante>_far (deux cartes croisées, atlas « under »).
bushes.glb : <arbuste>_near, _mid (cartes de branches) et _far (silhouette entière), atlas « bush ».
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plants_kit as kit  # noqa: E402

# scan, objects (or number of plants to split from one object), scale, triangles kept per plant
PLANTS = {
    "fern": ("fern_02", ["fern_02_a", "fern_02_b", "fern_02_c", "fern_02_d"], 1.2, 950),
    "nettle": ("nettle_plant", ["nettle_plant_tall_a_LOD0", "nettle_plant_tall_b_LOD0", "nettle_plant_medium_a_LOD0"], 3.6, 1300),
    "hogweed": ("shrub_01", 9, 2.5, 1500),
    "amaranth": ("shrub_03", ["shrub_03_a", "shrub_03_b", "shrub_03_c", "shrub_03_d"], 2.0, 900),
    "dock": ("weed_plant_02", ["weed_plant_02_a_LOD0", "weed_plant_02_b_LOD0", "weed_plant_02_c_LOD0"], 2.0, 650),
    "celandine": ("celandine_01", ["celandine_01_a_LOD0", "celandine_01_c_LOD0", "celandine_01_d_LOD0"], 1.4, 900),
    "dandelion": ("dandelion_01", ["dandelion_01_a_LOD0", "dandelion_01_b_LOD0", "dandelion_01_c_LOD0"], 1.3, 900),
    "sorrel": ("shrub_sorrel_01", ["shrub_sorrel_01_b", "shrub_sorrel_01_d", "shrub_sorrel_01_e", "shrub_sorrel_01_c"], 2.2, 420),
    "empodium": ("flower_empodium", ["flower_empodium_a_LOD0", "flower_empodium_b_LOD0", "flower_empodium_c_LOD0"], 1.7, 520),
    "periwinkle": ("periwinkle_plant", ["periwinkle_plant_02_LOD0", "periwinkle_plant_03_LOD0", "periwinkle_plant_04_LOD0"], 1.7, 1500),
}
SIDES = 8, 8, 256        # under atlas: two views per plant
BUSH = 4, 4, 512         # bush atlas: 8 branches, 4 whole bushes seen from two sides


def split(soup, k, seed=2):
    """Separate several plants scanned side by side: find the stem feet, then grow each plant piece by piece."""
    label = kit.components(soup)
    at, area, size = kit.piece_stats(soup, label)
    foot = np.full((len(at), 3), 1e9)
    corner = soup.v[soup.t].reshape(-1, 3)
    order = np.argsort(-corner[:, 2])
    foot[label.repeat(3)[order]] = corner[order]          # the lowest corner of each piece wins
    tall = np.ptp(soup.v[:, 2])
    stems = np.flatnonzero((foot[:, 2] < soup.v[:, 2].min() + 0.12 * tall) & (size > 0.3 * size.max()))
    if len(stems) < k:
        stems = np.argsort(-size)[:k * 2]
    c, group = kit.kmeans(foot[stems][:, :2], k, seed=seed, rounds=20)
    own = np.full(len(at), -1)
    own[stems] = group
    pts = [corner[label.repeat(3) == i][::3] for i in range(len(at))]
    reach = 0.004 * tall
    while (own < 0).any():
        free = np.flatnonzero(own < 0)
        done = np.flatnonzero(own >= 0)
        cloud = np.concatenate([pts[i] for i in done])
        tag = np.repeat(own[done], [len(pts[i]) for i in done])
        low = np.array([pts[i][np.argmin(pts[i][:, 2])] for i in free])
        idx, dist = kit.nearest(low, cloud, 512)
        near = dist < reach
        own[free[near]] = tag[idx[near]]
        reach *= 1.6
    return [soup.pick((own == i)[label]) for i in range(len(c))]


def grounded(soup, scale):
    low = soup.v[soup.v[:, 2] < soup.v[:, 2].min() + 0.08 * np.ptp(soup.v[:, 2])]
    base = np.array([*low[:, :2].mean(0), soup.v[:, 2].min()])
    out = soup.moved(np.eye(3) * scale, -base * scale)
    out.mat[:] = 0
    return out


def shading(soup, height, tag, core=0.35):
    """Corner normals puffed away from the heart of the plant, and (occlusion, bend, tag, tip) colours."""
    p = soup.v[soup.t]
    heart = np.array([0, 0, height * 0.25])
    face = kit.smooth_normals(soup)
    face = np.where((face * (p - heart)).sum(2, keepdims=True) < 0, -face, face)
    n = kit.norm(face * 0.7 + kit.norm(p - heart) * 0.5 + np.array([0, 0, 0.35]))
    c = np.empty((len(soup.t), 3, 4))
    r = np.linalg.norm(p[..., :2], axis=2) / max(np.abs(soup.v[:, :2]).max(), 1e-6)
    z = p[..., 2] / height
    c[..., 0] = np.clip(core + 0.5 * np.clip(z, 0, 1) + 0.45 * r, 0.3, 1)
    c[..., 1] = np.clip(z, 0, 1) ** 1.6 * min(height, 1.5) / 1.5
    c[..., 2] = tag
    c[..., 3] = np.clip(z, 0, 1)
    return n, c


def crossed(height, half, uvs, angles, tag):
    V, T, UV, N, C, n = [], [], [], [], [], 0
    for a, uv in zip(angles, uvs):
        side = np.array([np.cos(a), np.sin(a), 0])
        face = np.array([-np.sin(a), np.cos(a), 0])
        v, t, tex = kit.card(np.array([0, 0, half]), np.array([0, 0, 1.0]), side, face, 2 * half, 2 * half, uv, rows=1)
        V.append(v)
        T.append(t + n)
        UV.append(tex[t])
        N.append((kit.norm(v - np.array([0, 0, height * 0.2])) + np.array([0, 0, 0.6]))[t])
        col = np.ones((len(v), 4))
        col[:, 0] = (0.55, 0.55, 1, 1)
        col[:, 1] = np.array((0, 0, 1, 1)) * min(height, 1.5) / 1.5
        col[:, 2] = tag
        col[:, 3] = (0, 0, 1, 1)
        C.append(col[t])
        n += len(v)
    return kit.Soup(np.concatenate(V), np.concatenate(T), np.concatenate(UV)), np.concatenate(N), np.concatenate(C)


def side_view(soup, half, angle):
    """Soup turned for the baking board: up is +Y, the viewer looks along the horizontal direction `angle`."""
    c, s = np.cos(angle), np.sin(angle)
    m = np.array([[c, s, 0], [0, 0, 1], [s, -c, 0]])
    return soup.moved(m / half, (0, -1, 0))


def under(baking):
    kit.reset()
    objects, cells, textures, info = [], [], [], {}
    cols, rows, px = SIDES
    for tag, (kind, (model, parts, scale, tris)) in enumerate(PLANTS.items()):
        soups = kit.load(model)
        plants = [soups[k][0] for k in parts] if isinstance(parts, list) else split(next(iter(soups.values()))[0], parts)
        plants = [grounded(p, scale) for p in plants if len(p.t) > 40]
        if len(plants) > 4:
            plants = sorted(plants, key=lambda p: -np.ptp(p.v[:, 2]))[:4]
        textures.append(kit.images_of(model, model))
        info[kind] = len(plants)
        for i, p in enumerate(plants):
            h = p.v[:, 2].max()
            half = max(h, 2 * np.abs(p.v[:, :2]).max()) / 2 * 1.04
            slot = len(cells)
            for angle in (0.0, np.pi / 2):
                view = side_view(p, half, angle)
                view.mat[:] = tag
                cells.append(view)
            near = kit.decimate(p, tris)
            n, c = shading(near, h, (i * 0.618 + tag * 0.37) % 1)
            objects.append((f"{kind}{i}_near", near, n, c))
            far, n, c = crossed(h, half, [kit.cell_uv(slot, cols, rows), kit.cell_uv(slot + 1, cols, rows)], (0.0, np.pi / 2), 0.5)
            objects.append((f"{kind}{i}_far", far, n, c))
    if baking:
        kit.bake("under", cells, cols, rows, px, textures, 0.25)
    kit.reset()
    layer = list(PLANTS)        # UV2.x: layer of the plant in the texture array
    kit.export([kit.add_object(k, kit.make_mesh(k, s, normals=n, colors=c, uv2=np.full((len(s.t) * 3, 2), layer.index(k.split("_")[0].rstrip("0123456789")) + 0.5)))
                for k, s, n, c in objects], "under")
    kit.save_json("under", {"plants": info})


def lean(source, tilt, turn, length, base):
    """Branch (base at the origin, growing up, 1 m) tilted outwards and turned around the bush."""
    ct, st, ca, sa = np.cos(tilt), np.sin(tilt), np.cos(turn), np.sin(turn)
    rx = np.array([[ct, 0, st], [0, 1, 0], [-st, 0, ct]])
    rz = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]])
    return rz @ rx, base


def bushes(baking):
    r = np.random.default_rng(21)
    laurel = [grounded(p, 1.0) for p in split(kit.load("shrub_04")["shrub_04"][0], 4)]
    willow = [grounded(s, 1.0) for s, _ in kit.load("shrub_02").values()]
    weed = sorted((grounded(p, 1.0) for p in split(next(iter(kit.load("shrub_01").values()))[0], 9)), key=lambda p: -len(p.t))[:4]
    kinds = {
        # source branches, tris per branch, stems, (min tilt, max tilt), branch length, atlas row, texture
        "laurel": (laurel, 950, 13, (0.05, 1.15), 1.25, 0, "shrub_04"),
        "willow": (willow, 1500, 6, (0.0, 0.55), 1.5, 1, "shrub_02"),
        "elder": (weed, 800, 12, (0.0, 0.8), 1.45, 2, "shrub_01"),
    }
    cols, rows, px = BUSH
    objects, cells, textures = [], [None] * (cols * rows), []
    for tag, (name, (source, tris, stems, tilt, length, row, tex)) in enumerate(kinds.items()):
        textures.append(kit.images_of(tex, tex))
        unit = []
        for i, p in enumerate(source[:4]):
            s = p.moved(np.eye(3) / p.v[:, 2].max())
            half = max(1.0, 2 * np.abs(s.v[:, :2]).max()) / 2 * 1.03
            view = side_view(s, half, 0.0)
            view.mat[:] = tag
            cells[row * cols + i] = view
            unit.append((kit.decimate(s, tris), half, row * cols + i))
        near, mid, n0 = [], [], 0
        mv, mt, muv, mn, mc = [], [], [], [], []
        for k in range(stems):
            low, half, cell = unit[k % len(unit)]
            u = (k + 0.5) / stems
            a = k * 2.39996 + r.uniform(-0.3, 0.3)
            size = length * r.uniform(0.75, 1.1) * (1.0 - 0.15 * u)
            m, base = lean(low, tilt[0] + (tilt[1] - tilt[0]) * u ** 0.8, a, size, np.array([np.cos(a), np.sin(a), 0]) * 0.22 * u)
            spin = r.uniform(0, 6.28)
            own = np.array([[np.cos(spin), -np.sin(spin), 0], [np.sin(spin), np.cos(spin), 0], [0, 0, 1]])
            near.append(low.moved(m @ own * size, base - np.array([0, 0, 0.06])))
            for turn in (0.0, 1.5):
                q = m @ own
                side = q @ np.array([np.cos(turn), np.sin(turn), 0])
                face = q @ np.array([-np.sin(turn), np.cos(turn), 0])
                up = q @ np.array([0, 0, 1.0])
                v, t, uv = kit.card(base + up * half * size, up, side, face, 2 * half * size, 2 * half * size, kit.cell_uv(cell, cols, rows), rows=1)
                mv.append(v)
                mt.append(t + n0)
                muv.append(uv[t])
                n0 += len(v)
        full = kit.join(near)
        h = full.v[:, 2].max()
        n, c = shading(full, h, 0.0, 0.25)
        count = len(full.t) // stems + 1
        c[..., 2] = ((np.arange(len(full.t)) // count) * 0.618 % 1)[:, None]
        objects.append((f"{name}_near", full, n, c))
        s = kit.Soup(np.concatenate(mv), np.concatenate(mt), np.concatenate(muv))
        n, c = shading(s, h, 0.0, 0.25)
        n = kit.norm(kit.norm(s.v[s.t] - np.array([0, 0, 0.2 * h])) + np.array([0, 0, 0.35]))
        c[..., 2] = ((np.arange(len(s.t)) // 4) * 0.618 % 1)[:, None]
        objects.append((f"{name}_mid", s, n, c))
        half = max(h, 2 * np.abs(full.v[:, :2]).max()) / 2 * 1.03
        view = side_view(full, half, 0.7)
        view.mat[:] = tag
        cells[12 + tag] = view
        far, n, c = crossed(h, half, [kit.cell_uv(12 + tag, cols, rows)] * 3, (0.2, 1.25, 2.3), 0.5)
        objects.append((f"{name}_far", far, n, c))
    if baking:
        blank = kit.Soup(np.zeros((3, 3)), np.array([[0, 1, 2]]), np.zeros((1, 3, 2)))
        kit.bake("bush", [c or blank for c in cells], cols, rows, px, textures, 0.25)
    kit.reset()
    kit.export([kit.add_object(k, kit.make_mesh(k, s, normals=n, colors=c)) for k, s, n, c in objects], "bushes")


if __name__ == "__main__":
    what = sys.argv[sys.argv.index("--") + 1:]
    if "bushes" in what:
        bushes("bake" in what)
    else:
        under("bake" in what)
