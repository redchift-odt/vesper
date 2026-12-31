"""Assemble les textures de jeu des plantes et du sol (friches/tex/plants, friches/tex/ground).

    python pack_plants.py leaves      feuilles de lierre et brins d'herbe redressés, à partir des feuilles scannées
    python pack_plants.py atlas       atlas rendus par Blender (work/cc0/bake) : arbres, sous-bois, arbustes, lierre
    python pack_plants.py scans       écorces et feuilles des modèles scannés
    python pack_plants.py wild        petites plantes des régions (plants_wild.py)
    python pack_plants.py barks       écorces des arbres cultivés par plants_grown.py
    python pack_plants.py ground      couches du sol : couleur + hauteur, normale + rugosité
    python pack_plants.py far [arbre] images des arbres lointains (photographiés par friches/impostor_bake.gd)

Dépendances : numpy et Pillow. Les images finales sont en WebP (lu tel quel par Image.load_from_file).
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[3]
CC0 = ROOT / "work" / "cc0"
BAKE = CC0 / "bake"
GAME = Path(os.environ.get("FRICHES_OUT") or ROOT / "outputs" / "VesperGodot" / "friches")      # elsewhere for a trial
PLANTS = GAME / "tex" / "plants"
MODELS = GAME / "models" / "plants"
GROUND = GAME / "tex" / "ground"


def read(path, mode="RGB", size=None):
    im = Image.open(path).convert(mode)
    if size and im.size != size:
        im = im.resize(size, Image.LANCZOS)
    return np.asarray(im, np.float32) / 255.0


def image(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def spread(rgb, alpha):
    """Fill the transparent parts with the surrounding leaf colours (push-pull), so mipmaps never darken."""
    shape = alpha.shape
    pad = [(0, 2 ** int(np.ceil(np.log2(n))) - n) for n in shape]
    rgb, alpha = np.pad(rgb, pad + [(0, 0)], "edge"), np.pad(alpha, pad)
    levels = [(rgb * alpha[..., None], alpha)]
    while min(levels[-1][1].shape) > 1:
        c, a = levels[-1]
        h, w = a.shape[0] // 2, a.shape[1] // 2
        c = c[:h * 2, :w * 2].reshape(h, 2, w, 2, 3).mean((1, 3))
        a = a[:h * 2, :w * 2].reshape(h, 2, w, 2).mean((1, 3))
        levels.append((c, a))
    fill = levels[-1][0] / np.maximum(levels[-1][1][..., None], 1e-4)
    for c, a in levels[-2::-1]:
        up = fill.repeat(2, 0).repeat(2, 1)[:a.shape[0], :a.shape[1]]
        fill = c + up * (1 - a[..., None])
        fill = np.where(a[..., None] > 0, fill, up)
    solid = alpha[..., None] > 0.6
    return np.where(solid, rgb, fill)[:shape[0], :shape[1]]


def grade(rgb, sat=1.0, gain=1.0, tint=(1, 1, 1)):
    lum = (rgb * (0.299, 0.587, 0.114)).sum(-1, keepdims=True)
    return np.clip((lum + (rgb - lum) * sat) * gain * np.asarray(tint), 0, 1)


def save(path, a, quality=88, **extra):
    path.parent.mkdir(parents=True, exist_ok=True)
    image(a).save(path, "WEBP", quality=quality, method=6, exact=True, **extra)
    print(path.relative_to(GAME), path.stat().st_size // 1024, "Ko")


def straight(rgb, alpha):
    """Undo the premultiplied edges Blender writes."""
    return np.clip(rgb / np.maximum(alpha[..., None], 1e-3), 0, 1)


# ------------------------------------------------------------------ scanned leaves

def acg(name):
    f = CC0 / "acg" / f"{name}_1K"
    color = read(next(f.glob("*Color.jpg")))
    return color, read(next(f.glob("*NormalGL.jpg"))), read(next(f.glob("*Opacity.jpg")), "L")


def crop(maps, box, turns=0, size=256):
    """Leaf inside the box (fractions of the sheet), base down, centred in a square cell."""
    c, n, a = maps
    h, w = a.shape
    x0, y0, x1, y1 = (int(b * s) for b, s in zip(box, (w, h, w, h)))
    c, n, a = c[y0:y1, x0:x1], n[y0:y1, x0:x1], a[y0:y1, x0:x1]
    ys, xs = np.nonzero(a > 0.5)
    ys, xs = slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1)
    c, n, a = np.rot90(c[ys, xs], turns), np.rot90(n[ys, xs], turns), np.rot90(a[ys, xs], turns)
    if turns % 4 == 1:
        n = np.stack([1 - n[..., 1], n[..., 0], n[..., 2]], -1)
    s = int(max(a.shape) * 1.04) + 2
    out = np.zeros((s, s, 7), np.float32)
    out[..., 3:6] = (0.5, 0.5, 1.0)
    y, x = s - a.shape[0] - 1, (s - a.shape[1]) // 2
    out[y:y + a.shape[0], x:x + a.shape[1]] = np.concatenate([c, n, a[..., None]], -1)
    out[..., :3] = spread(out[..., :3], out[..., 6])
    parts = [np.asarray(Image.fromarray(np.uint8(out[..., i] * 255)).resize((size, size), Image.LANCZOS), np.float32) / 255 for i in range(7)]
    return np.stack(parts, -1)


def leaves():
    dark, young = acg("LeafSet017"), acg("LeafSet029")
    cells = []
    for box in ((0, 0, .5, .34), (.5, 0, 1, .34), (0, .35, .5, .69), (.5, .35, 1, .69), (0, .68, .5, 1), (.5, .68, 1, 1)):
        leaf = crop(dark, box)
        leaf[..., :3] = grade(leaf[..., :3], 0.92, 0.64, (0.95, 1.0, 0.9))
        cells.append(leaf)
    for j in range(3):
        for i in range(3):
            leaf = crop(young, (i / 3, j / 3, (i + 1) / 3, (j + 1) / 3), 1)
            leaf[..., :3] = grade(leaf[..., :3], 0.62, 0.64, (0.96, 0.95, 0.92)) if j * 3 + i < 7 else grade(leaf[..., :3], 0.6, 0.66, (0.92, 0.98, 1.0))
            cells.append(leaf)
    bark = np.ones((256, 256, 7), np.float32)
    bark[..., :3] = grade(read(CC0 / "textures/bark_willow_02_1k/bark_willow_02_Diffuse.jpg", size=(1024, 1024))[:256, :256], 0.8, 0.55)
    bark[..., 3:6] = (0.5, 0.5, 1.0)
    cells.append(bark)
    sheet = np.concatenate([np.concatenate(cells[r * 4:r * 4 + 4], 1) for r in range(4)], 0)
    image(sheet[..., :3]).save(BAKE / "ivyleaf_color.png")
    image(sheet[..., 3:6]).save(BAKE / "ivyleaf_normal.png")
    image(sheet[..., 6]).save(BAKE / "ivyleaf_alpha.png")
    save(PLANTS / "ivyleaf.webp", np.concatenate([sheet[..., :3], sheet[..., 6:]], -1))
    save(PLANTS / "ivyleaf_n.webp", sheet[..., 3:6], 85)

    # Grass blades, straightened: every strip runs from root (bottom) to tip and fills its column.
    strips = []
    for name, turns, boxes in (
            ("Foliage001", 0, [(a, 0, b, 1) for a, b in ((.03, .1), (.14, .19), (.2, .3), (.33, .38), (.4, .5), (.53, .58), (.62, .71), (.72, .79))]),
            ("Foliage006", 0, [(.07, 0, .12, 1), (.2, .02, .27, .47), (.2, .5, .27, 1), (.51, .5, .565, 1)]),
            ("Foliage005", 1, [(0, .15, 1, .28), (0, .43, 1, .55), (0, .7, 1, .82)])):
        c, _, a = acg(name)
        for x0, y0, x1, y1 in boxes:
            h, w = a.shape
            cc, aa = c[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)], a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
            cc, aa = np.rot90(cc, turns), np.rot90(aa, turns)
            rows = np.flatnonzero((aa > 0.5).sum(1) > 2)
            strip = np.empty((512, 32, 3), np.float32)
            for y in range(512):
                src = rows[int(y / 511 * (len(rows) - 1))]
                xs = np.flatnonzero(aa[src] > 0.7)
                if len(xs) < 2:
                    xs = np.flatnonzero(aa[src] > 0.3)
                lo, hi = xs.min() + 0.5, xs.max() - 0.5
                strip[y] = cc[src, np.clip(np.linspace(lo, max(hi, lo), 32).round().astype(int), 0, aa.shape[1] - 1)]
            strips.append(strip)
    strips.append(grade(strips[14], 0.8, 1.15))
    strips = [grade(b, 0.62 if 8 <= i < 12 else 0.8, 0.8 if 8 <= i < 12 else (1.15 if i < 8 else 0.9), (1.06, 1.0, 0.9) if i < 12 else (1, 1, 1)) for i, b in enumerate(strips)]
    save(PLANTS / "blades.webp", np.concatenate(strips[:16], 1), 92)

    # Seed heads: tall plumes and loose oats.
    cells = []
    for name, xs in (("Foliage002", ((.08, .21), (.37, .46), (.59, .72), (.82, .9))), ("Foliage003", ((.02, .17), (.2, .515), (.517, .745), (.75, .965)))):
        c, _, a = acg(name)
        for lo, hi in xs:
            cc, aa = c[:, int(lo * 1024):int(hi * 1024)], a[:, int(lo * 1024):int(hi * 1024)]
            ys, xx = np.nonzero(aa > .4)
            cc, aa = cc[ys.min():ys.max() + 1, xx.min():xx.max() + 1], aa[ys.min():ys.max() + 1, xx.min():xx.max() + 1]
            cc = spread(cc, aa)
            box = (128, 512)
            cells.append(np.concatenate([np.asarray(image(cc).resize(box, Image.LANCZOS), np.float32) / 255,
                                         np.asarray(image(aa).resize(box, Image.LANCZOS), np.float32)[..., None] / 255], -1))
    save(PLANTS / "seeds.webp", np.concatenate(cells, 1), 90)

    # Fallen leaves: sixteen dry ones, for the ground litter.
    cells = []
    oak, beech = acg("LeafSet030"), acg("LeafSet008")
    for j in range(4):
        for i in range(4):
            cells.append(crop(oak, (i / 4, (0, .25, .5, .82)[j], (i + 1) / 4, (.2, .48, .74, 1)[j]), 3, 128) if i < 2 else
                         crop(beech, ((i - 2) / 2, (0, .33, .66, .66)[j], (i - 1) / 2, (.33, .66, 1, 1)[j]), 1, 128))
    sheet = np.concatenate([np.concatenate(cells[r * 4:r * 4 + 4], 1) for r in range(4)], 0)
    save(PLANTS / "litter.webp", np.concatenate([grade(sheet[..., :3], 0.8, 0.85), sheet[..., 6:]], -1), 88)


# ------------------------------------------------------------------ rendered atlases

GRADES = {"plane": (1.0, 1.0, (1.0, 1.0, 1.0)), "ash": (0.92, 1.0, (0.93, 1.0, 0.86)), "fig": (0.72, 1.05, (0.9, 1.0, 0.98)),
          "giant": (0.76, 1.05, (0.93, 1.0, 0.96)),
          "beech": (0.9, 1.0, (1.0, 1.0, 0.92)), "birch": (0.82, 1.0, (1.0, 0.94, 0.95)), "pine": (0.6, 1.0, (0.92, 1.0, 1.02)),
          "weeper": (0.85, 1.0, (0.88, 1.0, 0.86)), "thorn": (0.62, 1.0, (0.92, 1.0, 0.98)), "apple": (0.75, 1.0, (0.98, 1.0, 0.95))}


GREENS = {"fern": 0.092, "nettle": 0.06, "hogweed": 0.07, "amaranth": 0.07, "dock": 0.065, "celandine": 0.06, "dandelion": 0.065,
          "sorrel": 0.065, "empodium": 0.065, "periwinkle": 0.055, "laurel": 0.05, "willow": 0.075}      # median linear luminance
ALBEDO = {"plane": 0.066, "ash": 0.066, "fig": 0.05, "giant": 0.05,
          "beech": 0.082, "birch": 0.170, "pine": 0.040, "weeper": 0.078, "thorn": 0.044, "apple": 0.058}      # mean linear luminance of the leaves



def calm(rgb, a, target):
    """Bring the leaves down to the albedo of real ones; flowers keep standing out."""
    if (a > 0.6).sum() < 20:
        return rgb
    lum = float(np.median((rgb[a > 0.6] ** 2.2) @ (0.2126, 0.7152, 0.0722)))
    return rgb * min(1.0, target / lum) ** (1 / 2.2)


def tender(rgb, kind):
    """Young fern: the scan is a deep, almost blueless green that turns to ink in the shade of the wood."""
    return grade(rgb, 0.88, 1.0, (1.10, 1.03, 1.35)) if kind == "fern" else rgb


def cells_of(name):
    """(column, row, plant) of every picture on the undergrowth and bush boards (see plants_under.py)."""
    if name == "bush":
        kinds = ["laurel", "willow", "hogweed"]
        return [(i, r, k) for r, k in enumerate(kinds) for i in range(4)] + [(i, 3, k) for i, k in enumerate(kinds)], 4
    counts = json.loads((GAME / "models" / "plants" / "under.json").read_text(encoding="utf-8"))["plants"]
    order = [k for k, n in counts.items() for _ in range(n * 2)]
    return [(i % 8, i // 8, k) for i, k in enumerate(order)], 8


def atlas(names):
    for name in names:
        color, normal, ao = (Image.open(BAKE / f"{name}_{k}.png").convert("RGBA") for k in ("color", "normal", "ao"))
        color, normal, ao = (np.asarray(i, np.float32) / 255 for i in (color, normal, ao))
        a = color[..., 3]
        sat, gain, tint = GRADES.get(name, (1, 1, (1, 1, 1)))
        rgb = grade(color[..., :3], sat, gain, tint)
        shade = 0.5 + 0.5 * np.clip(ao[..., :1], 0, 1)
        rgb = rgb * np.where(a[..., None] > 0, shade, 1)
        lum = ((rgb[a > 0.6] ** 2.2) @ (0.2126, 0.7152, 0.0722)).mean()
        if name in ALBEDO:
            rgb = rgb * (ALBEDO[name] / lum) ** (1 / 2.2)
        print(name, "luminance", round(float(lum), 3))
        if name in ("under", "bush"):
            boxes, n = cells_of(name)
            h, w = a.shape[0] // n, a.shape[1] // n
            for i, j, k in boxes:
                part = np.s_[j * h:(j + 1) * h, i * w:(i + 1) * w]
                rgb[part] = tender(calm(rgb[part], a[part], GREENS[k]), k)
        rgb = spread(rgb, a)
        n = np.where(a[..., None] > 0.02, normal[..., :3], (0.5, 0.5, 1.0))
        n = spread(n, a)
        save(PLANTS / f"{name}.webp", np.concatenate([rgb, a[..., None]], -1), 86)
        save(PLANTS / f"{name}_n.webp", n, 82)


SCANS = {  # texture name: (model, key, colour size, normal map kept)
    "plane_trunk": ("jacaranda_tree", "jacaranda_tree_trunk", 1024),
    "ash_trunk": ("tree_small_02", "tree_small_02", 1024),
    "fig_trunk": ("island_tree_02", "island_tree_02", 1024),
    "giant_trunk": ("island_tree_01", "island_tree_01", 1024),
    "fern": ("fern_02", "fern_02", 1024), "nettle": ("nettle_plant", "nettle_plant", 1024), "hogweed": ("shrub_01", "shrub_01", 1024),
    "amaranth": ("shrub_03", "shrub_03", 1024), "dock": ("weed_plant_02", "weed_plant_02", 1024), "celandine": ("celandine_01", "celandine_01", 1024),
    "dandelion": ("dandelion_01", "dandelion_01", 1024), "sorrel": ("shrub_sorrel_01", "shrub_sorrel_01", 1024),
    "empodium": ("flower_empodium", "flower_empodium", 1024), "periwinkle": ("periwinkle_plant", "periwinkle_plant", 1024),
    "log": ("dead_tree_trunk_02", "dead_tree_trunk_02", 1024), "pole": ("dead_tree_trunk", "dead_tree_trunk", 512),
    "stump": ("tree_stump_01", "tree_stump_01", 1024), "stub": ("tree_stump_02", "tree_stump_02", 1024),
    "branch": ("dry_branches_medium_01", "dry_branches_medium_01", 512), "rock": ("rock_moss_set_01", "rock_moss_set_01", 1024),
    "stone": ("rock_moss_set_02", "rock_moss_set_02", 1024),
    "laurel": ("shrub_04", "shrub_04", 1024), "willow": ("shrub_02", "shrub_02", 1024),
}


def scans(names=()):
    def one(item):
        name, (model, key, size) = item
        folder = CC0 / "models" / f"{model}_1k" / "textures"
        rgb = read(folder / f"{key}_diff_1k.jpg", size=(size, size))
        alpha = folder / f"{key}_alpha_1k.jpg"
        if alpha.exists():
            a = read(alpha, "L", (size, size))
            if name in GREENS:
                rgb = tender(calm(rgb, a, GREENS[name]), name)
            save(PLANTS / f"{name}.webp", np.concatenate([spread(rgb, a), a[..., None]], -1), 86)
        else:
            if name == "plane_trunk":
                rgb = grade(rgb, 0.5, 1.4)
            elif name.endswith("_trunk"):
                rgb = grade(rgb, 0.6, 0.92)
            elif name in ("rock", "pole"):
                rgb = grade(rgb, 0.75, 1.38)       # scanned in the wet: nearly black here
            save(PLANTS / f"{name}.webp", rgb, 86)
        save(PLANTS / f"{name}_n.webp", read(folder / f"{key}_nor_gl_1k.jpg", size=(size, size)), 82)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(one, [i for i in SCANS.items() if not names or i[0] in names]))
    if names:
        return
    bark = CC0 / "textures" / "bark_willow_02_1k"
    save(PLANTS / "furrow.webp", read(bark / "bark_willow_02_Diffuse.jpg", size=(512, 512)), 84)
    save(PLANTS / "furrow_n.webp", read(bark / "bark_willow_02_nor_gl.jpg", size=(512, 512)), 82)


# ------------------------------------------------------------------ small plants of the regions

def bump(h, strength):
    """Normal map (OpenGL) of a height picture."""
    gy, gx = np.gradient(h)
    k = 1 / np.sqrt((gx * strength) ** 2 + (gy * strength) ** 2 + 1)
    return np.stack([-gx * strength * k, gy * strength * k, k], -1) * 0.5 + 0.5


def disc(n):
    """Radius (1 at the edge) and angle of every pixel of a square picture."""
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n * 2 - 1
    return np.hypot(x, y), np.arctan2(-y, x)


def tones(t, *stops):
    """Colour along a ramp: stops = (position, (r, g, b) out of 255)."""
    at = [p for p, _ in stops]
    return np.stack([np.interp(t, at, [c[k] / 255 for _, c in stops]) for k in range(3)], -1).astype(np.float32)


def ramp(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def quarters(cells):
    return np.concatenate([np.concatenate(cells[:2], 1), np.concatenate(cells[2:], 1)], 0)


def lily_layer(n=512):
    rho, ang = disc(n)
    grain = rolled((n, n), (32, 32), 21) * 0.5 + rolled((n, n), (128, 128), 22) * 0.5
    blot = rolled((n, n), (8, 8), 23)
    out = []
    for seed in (0.0, 1.7):
        vein = np.abs(np.sin(ang * 9 + seed + 0.10 * np.sin(rho * 9))) ** 26 * ramp(0.03, 0.2, rho) * (1 - ramp(0.75, 0.97, rho))
        rgb = tones(rho, (0, (112, 124, 62)), (0.12, (76, 98, 44)), (0.8, (66, 90, 40)), (0.93, (96, 88, 44)), (0.965, (168, 152, 92)), (1.0, (150, 118, 74)))
        rgb = rgb * (0.80 + 0.36 * grain[..., None]) + vein[..., None] * (0.09, 0.10, 0.045)
        brown = ramp(0.68, 0.8, blot + 0.12 * rho + 0.06 * np.sin(seed * 9))
        rgb = rgb * (1 - brown[..., None] * 0.6) + np.array((0.33, 0.24, 0.11)) * brown[..., None] * 0.6
        out.append((rgb, (rho < 0.995).astype(np.float32), 0.5 + vein * 0.05 + grain * 0.02))
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n
    line = np.abs(np.sin(x * 46)) ** 3
    petal = tones(1 - y, (0, (214, 196, 170)), (0.25, (236, 226, 214)), (1, (246, 240, 236))) * (0.95 + 0.05 * line[..., None])
    out.append((petal, np.ones((n, n), np.float32), 0.5 + 0.03 * line))
    ray = np.abs(np.sin(ang * 17)) ** 2
    out.append((tones(rho, (0, (176, 120, 20)), (0.5, (226, 164, 34)), (1, (236, 190, 70))) * (0.72 + 0.35 * ray[..., None]), np.ones((n, n), np.float32), 0.5 + 0.08 * ray))
    return out


def mushroom_layer(n=512):
    rho, ang = disc(n)
    grain = rolled((n, n), (16, 16), 31) * 0.5 + rolled((n, n), (128, 128), 32) * 0.5
    solid = np.ones((n, n), np.float32)
    ribs = np.abs(np.sin(ang * 22)) ** 1.5 * ramp(0.35, 0.9, rho)
    bell = tones(rho, (0, (128, 104, 82)), (0.35, (176, 158, 136)), (0.85, (206, 196, 178)), (1, (224, 218, 204))) * (0.86 + 0.2 * grain[..., None]) * (1 - 0.22 * ribs[..., None])
    cap = tones(rho + (grain - 0.5) * 0.12, (0, (120, 62, 30)), (0.6, (142, 80, 40)), (0.9, (170, 112, 64)), (1, (196, 156, 108))) * (0.84 + 0.3 * grain[..., None])
    line = np.abs(np.sin(ang * 60)) ** 0.7
    gills = tones(rho, (0, (150, 128, 104)), (1, (214, 198, 170))) * (0.62 + 0.38 * line[..., None])
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n
    fibre = rolled((n, n), (4, 64), 33)
    stalk = tones(1 - y, (0, (120, 98, 72)), (0.3, (196, 180, 152)), (1, (222, 212, 192))) * (0.8 + 0.3 * fibre[..., None])
    return [(bell, solid, 0.5 - 0.05 * ribs), (cap, solid, 0.5 + 0.06 * grain), (gills, solid, 0.5 + 0.1 * line), (stalk, solid, 0.5 + 0.08 * fibre)]


def straw_ears(n):
    """Four ears of dune grass side by side, foot at the bottom: overlapping spikelets, a beard, a fine tip."""
    r, big, wide = np.random.default_rng(91), 4 * n, n
    y, x = np.mgrid[0:big, 0:wide].astype(np.float32) + 0.5
    x, t = x / wide * 2 - 1, 1 - y / big                    # -1..1 across one ear, 0..1 from foot to tip
    sheets = []
    for k in range(4):
        rgb, a, h = np.zeros((big, wide, 3), np.float32) + np.array((0.62, 0.52, 0.33), np.float32), np.zeros((big, wide), np.float32), np.zeros((big, wide), np.float32)
        def seed(x0, t0, lean, long, thick, tone, high):
            """One scale of the ear, pointed at both ends; t counts five times x: an ear is five times as tall as wide."""
            u, v = (x - x0), (t - t0) * 10.0
            c, s = np.cos(lean), np.sin(lean)
            along, off = (u * s + v * c) / long, np.abs(u * c - v * s)
            half = thick * np.sin(np.clip(along, 0, 1) ** 0.75 * np.pi) ** 0.8
            m = np.clip((half - off) * wide / 4 + 0.5, 0, 1) * (along > 0) * (along < 1)
            shine = 1.12 - 0.55 * (off / np.maximum(half, 1e-3)) ** 2 + 0.14 * np.clip(along, 0, 1)
            rgb[:] = rgb * (1 - m[..., None]) + tone * np.clip(shine, 0.4, 1.2)[..., None] * m[..., None]
            a[:] = np.maximum(a, m)
            h[:] = h * (1 - m) + m * (high * (1 - 0.6 * (off / np.maximum(half, 1e-3)) ** 2))
        spread_at = lambda q: 0.62 * np.sin(np.clip(0.10 + 0.88 * q, 0, 1) * np.pi) ** 0.75
        count = (64, 78, 56, 70)[k]
        for j in range(count):                          # from the tip down, so that each scale covers the foot of the one above
            q = 1 - j / count
            side = -1 if j % 2 else 1
            w = spread_at(q)
            tone = np.array([(0.78, 0.66, 0.42), (0.70, 0.57, 0.35), (0.80, 0.71, 0.50), (0.62, 0.49, 0.29)][int(r.integers(4))]) * r.uniform(0.58, 0.84)
            if r.random() < 0.55:                       # beard
                seed(side * w * r.uniform(0.3, 0.8), 0.04 + 0.80 * q, side * r.uniform(0.16, 0.42), r.uniform(1.3, 1.9), 0.022, tone * 1.05, 0.5)
            seed(side * w * r.uniform(0.0, 0.55), 0.02 + 0.80 * q, side * r.uniform(0.10, 0.34), r.uniform(1.0, 1.5), 0.10 + 0.06 * w, tone, 0.6 + 0.4 * r.random())
        seed(0.0, -0.06, 0.0, 2.6, 0.045, np.array((0.60, 0.58, 0.34)), 0.4)
        sheets.append((rgb, a, h))
    whole = [np.concatenate([s[i] for s in sheets], 1) for i in range(3)]          # 4n x 4n, brought down to n
    small = [np.asarray(m, np.float32).reshape(n, 4, n, 4, -1).mean((1, 3)) for m in (whole[0] * whole[1][..., None], whole[1], whole[2])]
    a = small[1][..., 0]
    return np.where(a[..., None] > 0.02, small[0] / np.maximum(a, 0.02)[..., None], (0.62, 0.52, 0.33)), a, 0.4 + 0.25 * small[2][..., 0]


def posy_layer(n=256):
    """Meadow and marsh flowers, drawn: 4 x 4 cells (plants_wild.py, POSY). Petals stand on their base."""
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n * 2 - 1
    y = -y
    rho, ang = disc(n)
    fine, soft = rolled((n, n), (64, 64), 61), rolled((n, n), (8, 8), 62)
    fibre = rolled((n, n), (4, 64), 63)
    r = np.random.default_rng(64)
    edge = lambda d: np.clip(d * n / 3 + 0.5, 0, 1)
    foot, turn = np.hypot(x, y + 1.0), np.arctan2(x, y + 1.0)          # polar around the base of a petal
    out = []

    def cell(rgb, a, h):
        out.append((np.broadcast_to(np.asarray(rgb, np.float32), (n, n, 3)), np.asarray(a, np.float32), np.broadcast_to(np.asarray(h, np.float32), (n, n))))

    for k in range(2):                     # poppy petal: crumpled silk, black at the heart
        crease = 0.5 + 0.5 * np.sin(turn * (46 + 9 * k) + 3 * soft + 2 * np.sin(foot * 7 + k))
        rim = 1.86 * np.cos(np.clip(turn * 1.18, -1.5, 1.5)) ** 0.28 - 0.05 * np.sin(turn * 21 + k * 2) - 0.06 * soft
        rgb = tones(foot / 1.9, (0, (60, 5, 10)), (0.2, (124, 6, 10)), (0.5, (176, 10, 14)), (1, (200, 20, 20))) * (0.80 + 0.26 * crease[..., None])
        black = (ramp(0.62, 0.42, foot + 0.12 * fine) if k == 0 else np.zeros_like(foot))[..., None]
        cell(rgb * (1 - black) + np.array((0.05, 0.03, 0.06)) * black, edge(rim - foot), 0.5 + 0.10 * crease * foot)
    for k in range(2):                     # cornflower from above: ragged blue trumpets around a violet heart
        rays = 9 + k
        a = np.mod(ang + 0.3 * k, 2 * np.pi) * rays / (2 * np.pi)
        which, off = np.floor(a), np.abs(a - np.floor(a) - 0.5) * 2
        length = 0.90 + 0.09 * np.sin(which * 2.4 + k)
        teeth = length - 0.17 * np.abs(np.mod(off * 2.5 + 0.5, 1) * 2 - 1)
        wide = 0.16 + 0.86 * ramp(0.22, 0.75, rho)
        petal = np.minimum(edge(teeth - rho), edge((wide - off) * 0.5 * rho))
        rgb = tones(rho, (0.2, (70, 60, 178)), (0.6, (52, 84, 214)), (1, (92, 128, 236))) * (0.82 + 0.22 * np.cos(off * 9)[..., None] ** 2)
        heart = ramp(0.40, 0.30, rho + 0.10 * fine)
        spark = (fine > 0.62)[..., None]
        core = np.where(spark, np.array((0.78, 0.62, 0.86)), np.array((0.36, 0.14, 0.52)))
        cell(rgb * (1 - heart[..., None]) + core * heart[..., None], np.maximum(petal, heart), 0.5 + 0.12 * (1 - off) * rho + 0.1 * heart)
    for k in range(2):                     # meadowsweet: a froth of cream buds on forked stalks
        im, up = np.zeros((n, n, 4), np.float32), np.zeros((n, n), np.float32)
        im[..., :3] = np.array((226, 220, 186)) / 255
        for q in range(11):                # stalks
            tx, ty = r.uniform(-0.72, 0.72), r.uniform(0.0, 0.6)
            t = np.clip((y + 1) / (ty + 1), 0, 1)
            d = np.abs(x - tx * t ** 1.6)
            line = np.minimum(edge(0.020 - d), edge(ty - y))
            im[..., :3] = im[..., :3] * (1 - line[..., None]) + np.array((0.42, 0.46, 0.24)) * line[..., None]
            im[..., 3] = np.maximum(im[..., 3], line)
        for q in range(620):
            px, py = r.normal(0, 0.36), r.normal(0.32, 0.30)
            if abs(px) > 0.93 or py > 0.93 or py < -0.35 or abs(px) > 0.35 + 0.75 * (py + 0.45):
                continue
            size = r.uniform(0.026, 0.056)
            d = np.hypot(x - px, y - py) / size
            m = np.clip((1 - d) * 4, 0, 1)[..., None]
            tone = np.array((250, 243, 216) if r.random() < 0.8 else (216, 214, 158)) / 255 * r.uniform(0.62, 0.84)
            im[..., :3] = im[..., :3] * (1 - m) + tone * (1.06 - 0.30 * np.clip(d, 0, 1) ** 2)[..., None] * m
            im[..., 3] = np.maximum(im[..., 3], m[..., 0])
            up = np.maximum(up, m[..., 0] * (1 - 0.5 * np.clip(d, 0, 1) ** 2) * r.uniform(0.6, 1))
        cell(im[..., :3], im[..., 3], 0.4 + 0.3 * up)
    for k in range(2):                     # iris: a fall with its yellow flash and veins, a plain standard
        t = (y + 1) / 2
        half = (0.16 + 0.74 * np.sin(np.clip(t, 0, 1) ** 0.85 * np.pi * 0.86) ** (0.8 if k == 0 else 1.0)) * (1.0 if k == 0 else 0.66)
        half = np.where(t > 0.93, half * np.sqrt(np.clip((1 - t) / 0.07, 0, 1)), half)
        vein = np.abs(np.sin((x / np.maximum(half, 0.05)) * 9 + 0.6 * soft)) ** 6
        rgb = tones(t, (0, (120, 104, 168)), (0.4, (84, 72, 186)), (1, (116, 104, 220))) * (0.86 + 0.2 * soft[..., None]) * (1 - 0.32 * vein * ramp(0.15, 0.45, t))[..., None]
        if k == 0:
            flash = (ramp(0.62, 0.30, t) * ramp(0.42, 0.10, np.abs(x) / np.maximum(half, 0.05)))[..., None]
            pale = (ramp(0.75, 0.40, t) * ramp(0.85, 0.35, np.abs(x) / np.maximum(half, 0.05)))[..., None]
            rgb = rgb * (1 - pale * 0.75) + np.array((0.90, 0.88, 0.86)) * pale * 0.75
            rgb = rgb * (1 - flash) + np.array((0.90, 0.66, 0.10)) * flash
        cell(rgb, edge(half - np.abs(x)), 0.5 + 0.06 * vein)
    for k in range(1):                     # clover: three notched leaflets with their pale chevron
        rgb, a, h = np.zeros((n, n, 3), np.float32), np.zeros((n, n), np.float32), np.full((n, n), 0.5, np.float32)
        for q in range(3):
            w = np.pi / 2 + q * 2 * np.pi / 3 + 0.10 * (k - 0.5)
            u, v = x * np.cos(w) + y * np.sin(w), -x * np.sin(w) + y * np.cos(w)
            s = np.clip(u / 0.93, 0, 1)
            half = 0.47 * np.sin(s ** 0.75 * np.pi * 0.80) ** 0.85
            tip = 0.90 + 0.05 * np.cos(v * 9) - 0.09 * np.exp(-(v / 0.10) ** 2)
            m = np.minimum(edge(half - np.abs(v)), edge(tip - u)) * (u > 0)
            chevron = np.exp(-((u - 0.50 - 0.10 * k + np.abs(v) * 0.75) / 0.055) ** 2) * (0.75 if k == 0 else 0.45)
            vein = np.abs(np.sin((u - np.abs(v) * 1.1) * 30)) ** 5 * 0.10 + np.exp(-(v / 0.018) ** 2) * 0.22
            c = tones(s, (0, (50, 80, 32)), (0.5, (60, 98, 40)), (1, (74, 114, 50))) * (0.84 + 0.26 * fine[..., None]) * (1 + vein[..., None])
            c = c * (1 - chevron[..., None]) + np.array((0.60, 0.72, 0.46)) * chevron[..., None]
            rgb = rgb * (1 - m[..., None]) + c * m[..., None]
            a, h = np.maximum(a, m), h * (1 - m) + (0.5 + 0.10 * (1 - np.abs(v) / 0.5) + 0.05 * vein) * m
        cell(rgb, a, h)
    cell(*straw_ears(n))
    florets = np.abs(np.sin(ang * 13 + np.floor(rho * 5) * 1.3)) ** 0.8      # head of white clover, seen from the side
    ball = np.hypot(x, (y - 0.02) * 1.06)
    rgb = tones((y + 1) / 2, (0, (150, 122, 84)), (0.22, (206, 176, 160)), (0.5, (238, 230, 218)), (1, (248, 246, 236))) * (0.50 + 0.36 * florets[..., None]) * (0.9 + 0.2 * fine[..., None])
    cell(rgb, edge(0.90 - 0.10 * florets * ramp(0.4, 0.9, ball) - ball), 0.5 + 0.2 * florets)
    spokes = np.abs(np.sin(ang * 14)) ** 3 * (rho < 0.92 - 0.2 * fine)       # heart of the poppy: green urn, black stamens
    urn = ramp(0.42, 0.36, rho)
    rgb = np.array((0.055, 0.045, 0.070)) * (1 - urn[..., None]) + tones(np.abs(np.sin(ang * 5)), (0, (128, 142, 84)), (1, (62, 74, 40))) * urn[..., None]
    cell(rgb, np.maximum(np.clip(spokes * 3 - 0.6, 0, 1) * (rho > 0.3), urn), 0.5 + 0.2 * urn)
    stem = tones(fibre, (0, (78, 98, 44)), (1, (116, 138, 66)))
    cell(stem, np.ones((n, n)), 0.5 + 0.06 * fibre)
    t = (y + 1) / 2                        # feathery leaf of the poppies
    lobes = 0.10 + 0.80 * np.sin(np.clip(t * 1.05, 0, 0.999) * np.pi) ** 0.7 * (0.5 + 0.5 * np.cos((t * 1.0 + np.abs(x) * 0.42) * 2 * np.pi * 6)) ** 1.6
    cell(tones(t, (0, (66, 88, 44)), (1, (92, 122, 62))) * (0.82 + 0.3 * fine[..., None]) * (1 + 0.35 * np.exp(-(x / 0.03) ** 2))[..., None], edge(lobes - np.abs(x)) * (t < 0.97), 0.5 + 0.08 * (1 - np.abs(x)))
    oval = 0.86 * np.sin(np.clip(t, 0, 1) ** 0.8 * np.pi) ** 0.75 - 0.05 * np.abs(np.mod(t * 14, 1) * 2 - 1)       # toothed leaf of the meadowsweet
    ribs = np.abs(np.sin((t - np.abs(x) * 0.45) * 24)) ** 7
    cell(tones(t, (0, (58, 82, 34)), (1, (84, 114, 48))) * (0.80 + 0.28 * fine[..., None]) * (1 - 0.25 * ribs)[..., None], edge(oval - np.abs(x)), 0.5 - 0.06 * ribs)
    streak = rolled((n, n), (4, 32), 65)
    cell(tones(t, (0, (110, 124, 84)), (0.25, (74, 104, 62)), (0.85, (82, 116, 66)), (1, (120, 122, 72))) * (0.78 + 0.36 * streak[..., None]), np.ones((n, n)), 0.5 + 0.10 * streak)
    rgb, a, h = (np.concatenate([np.concatenate([out[j * 4 + i][k] for i in range(4)], 1) for j in range(4)], 0) for k in range(3))
    return np.clip(rgb, 0, 1), a, bump(h, 10)


def verge_layer(n=256):
    """Tall flowers of the roadsides, drawn: 4 x 4 cells (plants_wild.py, VERGE)."""
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n * 2 - 1
    y = -y
    rho, ang = disc(n)
    t = (y + 1) / 2
    fine, soft, fibre = rolled((n, n), (64, 64), 71), rolled((n, n), (8, 8), 72), rolled((n, n), (4, 64), 73)
    r = np.random.default_rng(74)
    edge = lambda d: np.clip(d * n / 3 + 0.5, 0, 1)
    out = []

    def cell(rgb, a, h):
        out.append((np.broadcast_to(np.asarray(rgb, np.float32), (n, n, 3)), np.asarray(a, np.float32), np.broadcast_to(np.asarray(h, np.float32), (n, n))))

    def dots(im, up, spots, shades):
        for px, py, size in spots:
            i0, i1 = int((px - size + 1) / 2 * n), int((px + size + 1) / 2 * n) + 2
            j0, j1 = int((1 - py - size) / 2 * n), int((1 - py + size) / 2 * n) + 2
            w = np.s_[max(j0, 0):max(j1, 0), max(i0, 0):max(i1, 0)]
            d = np.hypot(x[w] - px, y[w] - py) / size
            m = np.clip((1 - d) * 4, 0, 1)[..., None]
            tone = np.array(shades[int(r.integers(len(shades)))]) / 255 * r.uniform(0.78, 1.05)
            im[w][..., :3] = im[w][..., :3] * (1 - m) + tone * (1.05 - 0.32 * np.clip(d, 0, 1) ** 2)[..., None] * m
            im[w][..., 3] = np.maximum(im[w][..., 3], m[..., 0])
            up[w] = np.maximum(up[w], m[..., 0] * r.uniform(0.6, 1))

    for k in range(2):                     # goldenrod: arching sprays, all their flowers on the upper side
        im, up = np.zeros((n, n, 4), np.float32), np.zeros((n, n), np.float32)
        im[..., :3] = np.array((200, 160, 40)) / 255
        spots = []
        for q in range(30):
            foot, side = -0.95 + 1.75 * q / 30 + r.normal(0, 0.02), (-1) ** q
            long = (0.90 - 0.66 * q / 30) * r.uniform(0.55, 1.1)
            s = np.linspace(0, 1, 60)
            px, py = side * long * s, foot + r.uniform(0.22, 0.62) * long * np.sin(s * 2.4) + 0.10 * s
            for a, b in zip(px, py):
                w = np.hypot(x - a, y - b) < 0.012
                im[w, :3], im[w, 3] = np.array((0.46, 0.52, 0.22)), 1
                if abs(a) > 0.03 and r.random() < 0.93:
                    spots += [(a + r.normal(0, 0.012), b + r.uniform(0, 0.055), r.uniform(0.018, 0.034)) for _ in range(3)]
        dots(im, up, [p for p in spots if max(abs(p[0]), abs(p[1])) < 0.94], [(204, 150, 20), (214, 166, 34), (182, 128, 16), (150, 132, 44)])
        cell(im[..., :3], im[..., 3], 0.4 + 0.3 * up)
    for k in range(2):                     # plumed grass: a fan of silky threads, silver with a breath of pink
        im = np.zeros((n, n, 4), np.float32)
        im[..., :3] = np.array((214, 196, 176)) / 255
        for q in range(46):
            lean = (q / 45 - 0.5) * 1.9 + r.normal(0, 0.06)
            long = 1.85 * np.cos(lean * 0.55) * r.uniform(0.78, 1.0)
            s = np.linspace(0, 1, 90)
            a = lean * (0.35 + 0.85 * s) + (0.28 if k else 0.12) * s ** 2
            px, py = np.cumsum(np.sin(a)) * long / 90, -0.97 + np.cumsum(np.cos(a)) * long / 90
            tone = np.array(((226, 212, 194), (206, 178, 164), (236, 228, 214), (190, 164, 140))[q % 4]) / 255 * (0.56, 0.49, 0.42)
            for i in range(0, 90):
                w = np.hypot((x - px[i]), (y - py[i])) < (0.007 + 0.026 * np.sin(np.pi * min(s[i] * 1.1, 1)) * (0.35 + 0.9 * fine))
                im[w, :3] = tone * (0.86 + 0.2 * s[i])
                im[w, 3] = 1
        cell(im[..., :3], im[..., 3], 0.5)
    for k in range(3):                     # hydrangea: a ball of four-petalled flowers, blue, violet, faded green
        im, up = np.zeros((n, n, 4), np.float32), np.zeros((n, n), np.float32)
        shades = [((96, 130, 214), (122, 152, 226), (92, 112, 196)), ((150, 120, 206), (178, 146, 220), (122, 104, 200)), ((138, 160, 158), (118, 146, 178), (142, 164, 126))][k]
        im[..., :3] = np.array(shades[0]) / 255 * 0.6
        body = edge(0.80 - rho + 0.06 * soft)
        im[..., 3] = body
        order = sorted([(np.sqrt(r.random()) * 0.84, r.uniform(0, 6.28)) for _ in range(150)], reverse=True)
        for d, a in order:
            px, py, size, turn = d * np.cos(a), d * np.sin(a), r.uniform(0.10, 0.14) * (1.05 - 0.25 * d), r.uniform(0, 1.57)
            u, v = x - px, y - py
            dd, aa = np.hypot(u, v) / size, np.arctan2(v, u) + turn
            petal = 0.45 + 0.55 * np.abs(np.cos(aa * 2)) ** 0.6
            m = np.clip((petal - dd) * 6, 0, 1)[..., None]
            tone = np.array(shades[int(r.integers(3))]) / 255 * r.uniform(0.82, 1.1) * (1.04 - 0.38 * max(0, d * np.cos(a - np.pi / 2) * -1))
            c = tone * (0.72 + 0.34 * np.clip(dd, 0, 1))[..., None]
            c = np.where((dd < 0.13)[..., None], np.array((0.86, 0.86, 0.66)), c)
            im[..., :3] = im[..., :3] * (1 - m) + c * 0.78 * m
            im[..., 3] = np.maximum(im[..., 3], m[..., 0])
            up = np.maximum(up * (1 - m[..., 0]), m[..., 0] * (0.5 + 0.4 * dd))
        cell(im[..., :3], im[..., 3], 0.35 + 0.35 * up)
    turns, face = 13, None                 # sunflower: two rings of rays around a dark spiral
    rgb, a = np.zeros((n, n, 3), np.float32), np.zeros((n, n), np.float32)
    for ring, (long, phase, shade) in enumerate(((0.97, 0.0, 0.80), (0.90, 0.5, 1.0))):
        w = np.mod(ang / (2 * np.pi) * (turns + 6) + phase, 1) - 0.5
        which = np.floor(ang / (2 * np.pi) * (turns + 6) + phase)
        s = rho / (long * (0.93 + 0.07 * np.sin(which * 2.7)))
        half = 0.62 * np.sin(np.clip(s, 0, 1) ** 1.2 * np.pi * 0.94 + 0.12) ** 0.7
        m = (edge((half - np.abs(w)) * 0.33 * np.maximum(rho, 0.05)) * (s < 1))[..., None]
        c = tones(s, (0.3, (206, 128, 16)), (0.6, (240, 176, 22)), (1, (250, 204, 54))) * (shade * (0.86 + 0.16 * np.cos(w * 26)))[..., None]
        rgb, a = rgb * (1 - m) + c * m, np.maximum(a, m[..., 0])
    seeds = 0.5 + 0.5 * np.sin(ang * 21 + rho * 60) * np.sin(ang * -13 + rho * 60)
    core = edge(0.44 + 0.02 * fine - rho)[..., None]
    rgb = rgb * (1 - core) + tones(rho, (0, (96, 92, 40)), (0.14, (70, 48, 26)), (0.32, (58, 36, 22)), (0.42, (120, 78, 28)))[...] * (0.6 + 0.6 * seeds)[..., None] * core
    cell(rgb, np.maximum(a, core[..., 0]), 0.5 + 0.15 * seeds * core[..., 0])
    star = np.abs(np.cos(ang * 2.5)) ** 14        # bindweed from the front: a white trumpet, five pale folds
    cup = 0.90 + 0.035 * np.cos(ang * 5)
    cell(tones(rho, (0, (226, 208, 108)), (0.16, (236, 232, 206)), (0.4, (246, 242, 240)), (1, (240, 226, 236))) * (0.76 + 0.09 * star + 0.03 * fine)[..., None], edge(cup - rho), 0.5 + 0.25 * rho)
    vein = np.exp(-(x / 0.03) ** 2) * 0.35 + np.abs(np.sin((t - np.abs(x) * 0.6) * 17)) ** 14 * 0.22
    heart = np.where(t < 0.16, 0.78 * np.sqrt(np.clip((t + 0.02) / 0.18, 0, 1)) * (np.abs(x) > 0.10 - t), 0.80 * np.cos((t - 0.16) / 0.84 * np.pi / 2) ** 0.72)
    cell(tones(t, (0, (54, 82, 33)), (1, (74, 106, 44))) * (0.80 + 0.28 * fine[..., None]) * (1 + vein)[..., None], edge(heart - np.abs(x)), 0.5 - 0.1 * vein)                # heart-shaped leaf
    oval = 0.80 * np.sin(np.clip(t, 0, 0.999) ** 0.85 * np.pi) ** 0.8 - 0.03 * np.abs(np.mod(t * 22, 1) * 2 - 1)
    cell(tones(t, (0, (44, 72, 30)), (1, (60, 92, 38))) * (0.80 + 0.26 * fine[..., None]) * (1 + vein)[..., None], edge(oval - np.abs(x)), 0.5 - 0.1 * vein)                  # broad toothed leaf
    lance = 0.36 * np.sin(np.clip(t, 0, 0.999) ** 0.7 * np.pi) ** 0.8
    cell(tones(t, (0, (72, 96, 42)), (1, (100, 126, 60))) * (0.80 + 0.26 * fine[..., None]) * (1 + np.exp(-(x / 0.03) ** 2) * 0.4)[..., None], edge(lance - np.abs(x)), 0.5)  # lance
    streak = rolled((n, n), (4, 32), 75)
    blade = tones(t, (0, (120, 132, 78)), (0.2, (88, 116, 54)), (0.8, (104, 130, 62)), (1, (168, 150, 92)))
    cell(blade * (0.80 + 0.30 * streak + 0.35 * np.exp(-(x / 0.10) ** 2))[..., None], np.ones((n, n)), 0.5 + 0.10 * streak)
    cell(tones(fibre, (0, (84, 100, 48)), (1, (124, 142, 72))), np.ones((n, n)), 0.5 + 0.06 * fibre)
    cell(tones(fibre, (0, (96, 72, 48)), (1, (142, 112, 78))), np.ones((n, n)), 0.5 + 0.1 * fibre)
    while len(out) < 16:
        out.append(out[-1])
    rgb, a, h = (np.concatenate([np.concatenate([out[j * 4 + i][k] for i in range(4)], 1) for j in range(4)], 0) for k in range(3))
    return np.clip(rgb, 0, 1), a, bump(h, 10)


def glade_layer(n=256):
    """Tall bells of the woods, lupins, thrift and what the sea throws back: 4 x 4 cells (plants_wild.py, GLADE)."""
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n * 2 - 1
    y = -y
    rho, ang = disc(n)
    t = (y + 1) / 2
    fine, soft, fibre = rolled((n, n), (64, 64), 81), rolled((n, n), (8, 8), 82), rolled((n, n), (4, 64), 83)
    r = np.random.default_rng(84)
    edge = lambda d: np.clip(d * n / 3 + 0.5, 0, 1)
    out = []

    def cell(rgb, a, h):
        out.append((np.broadcast_to(np.asarray(rgb, np.float32), (n, n, 3)), np.asarray(a, np.float32), np.broadcast_to(np.asarray(h, np.float32), (n, n))))

    def sheet(tone):
        im = np.zeros((n, n, 5), np.float32)
        im[..., :3], im[..., 4] = np.array(tone) / 255, 0.4
        return im

    def lay(im, m, rgb, h):
        im[..., :3] = im[..., :3] * (1 - m[..., None]) + rgb * m[..., None]
        im[..., 3], im[..., 4] = np.maximum(im[..., 3], m), im[..., 4] * (1 - m) + h * m

    def bell(im, px, py, way, long, wide, stops, squash, lobes=0.12, spots=0.0):
        """A hanging flower: from its base at (px, py), along `way`; squash: width of the card over its height."""
        u0, v0 = (x - px) * squash, y - py
        u = (u0 * np.sin(way) - v0 * np.cos(way)) / long
        v = (u0 * np.cos(way) + v0 * np.sin(way)) / wide
        half = (0.30 + 0.42 * np.sqrt(np.clip(u, 0, 1)) + 0.30 * np.clip((u - 0.72) / 0.28, 0, 1) ** 2)
        rim = 1.0 - lobes * (0.5 + 0.5 * np.cos(v / np.maximum(half, 0.1) * 7.5))
        px_size = 2.0 / n / wide * max(squash, 0.6)
        m = np.clip((half - np.abs(v)) / px_size + 0.5, 0, 1) * np.clip((rim - u) * long / (2.0 / n) + 0.5, 0, 1) * np.clip(u * long / (2.0 / n) + 0.5, 0, 1)
        if m.max() <= 0:
            return
        round_ = np.sqrt(np.clip(1 - (v / np.maximum(half, 0.1)) ** 2, 0, 1))
        rgb = tones(u, *stops) * (0.62 + 0.40 * round_)[..., None] * r.uniform(0.86, 1.12)
        if spots:
            dark = (np.exp(-((u - 0.86) / 0.12) ** 2) * (np.abs(v) < half * 0.62) * spots)[..., None]
            rgb = rgb * (1 - dark) + np.array((0.92, 0.80, 0.88)) * dark * 0.9
        lay(im, m, rgb, 0.4 + 0.35 * round_)

    def stalk(im, bow, squash, tone, wide=0.022):
        d = np.abs(x - bow(t)) * squash
        lay(im, np.clip((wide * (1.1 - 0.7 * t) - d) * n / 2.0 + 0.5, 0, 1), np.array(tone) / 255 * (0.8 + 0.3 * fine[..., None]), 0.45)

    for k in range(2):                     # bluebell: the stalk nods, the bells hang on one side
        im = sheet((74, 78, 170))
        s = 1 if k == 0 else 0.7
        bow = lambda q: -0.55 + 1.05 * s * np.clip(q, 0, 1) ** 2.4
        stalk(im, bow, 1.0, (92, 104, 96), 0.030)
        for q in range(11):
            z = 0.10 + 0.84 * q / 10
            side = 1 if (q % 3) else -1
            long = 0.42 - 0.20 * z
            bell(im, bow(z) + 0.05 * side, z * 2 - 1 + 0.06, side * (0.75 - 0.35 * z) + r.normal() * 0.1, long, long * 0.40, ((0, (54, 44, 104)), (0.55, (74, 66, 152)), (1, (106, 100, 186))), 1.0, 0.24)
        cell(im[..., :3], im[..., 3], im[..., 4])
    for k in range(2):                     # foxglove: a spire of purple thimbles, green buds at its tip
        im = sheet((150, 60, 120))
        stalk(im, lambda q: 0.05 * np.sin(q * 3 + k), 0.42, (104, 122, 70), 0.030)
        for q in range(46):
            z = 0.02 + 0.95 * (1 - q / 46)      # from the tip down: the lowest bells are the last ones drawn
            size = 0.30 * (1.04 - z) ** 0.55
            side = (-1, 1, 0)[q % 3] * r.uniform(0.5, 1.0)
            bud = np.clip((z - 0.74) / 0.14, 0, 1)
            mix = lambda a, b: tuple(np.array(a) * (1 - bud) + np.array(b) * bud)
            bell(im, side * 0.10, z * 2 - 1 + size * 0.35, side * 0.85, size * (1 - 0.35 * bud), size * 0.42, ((0, mix((90, 44, 76), (82, 102, 54))), (0.4, mix((128, 50, 102), (108, 128, 70))), (1, mix((156, 78, 130), (134, 136, 92)))), 0.42, 0.10, 0.75 * (1 - bud) if abs(side) < 0.9 else 0.4 * (1 - bud))
        cell(im[..., :3], im[..., 3], im[..., 4])
    for k in range(3):                     # lupin: rings of pea flowers, tight at the tip; violet blue, rose, cream
        tone = (((54, 46, 122), (80, 72, 160), (134, 122, 180)), ((108, 42, 78), (152, 74, 112), (180, 132, 152)), ((122, 112, 76), (170, 158, 116), (188, 180, 150)))[k]
        im = sheet(tone[1])
        stalk(im, lambda q: 0.04 * np.sin(q * 4 + k), 0.40, (98, 112, 72), 0.030)
        for ring in range(17):
            z = 0.97 - 0.93 * ring / 16
            size = 0.135 * (1.06 - z) ** 0.42
            spread_ = 0.66 * (1.0 - z) ** 0.62 + 0.05
            for q in range(7):
                a = (q / 6 * 2 - 1) * (1 if ring % 2 else -1)
                bud = np.clip((z - 0.80) / 0.16, 0, 1) * 0.6
                mix = lambda c: tuple(np.array(c) * (1 - bud) + np.array((112, 124, 84)) * bud)
                bell(im, a * spread_ * 0.55, z * 2 - 1 + r.normal() * 0.012, a * 1.25 + 0.55 * np.sign(a), size * 1.35, size * 0.62, ((0, mix(tone[0])), (0.55, mix(tone[1])), (1, mix(tone[2]))), 0.40, 0.05)
        cell(im[..., :3], im[..., 3], im[..., 4])
    florets = np.abs(np.sin(ang * 9 + np.floor(rho * 5) * 1.7)) ** 0.7          # thrift: a round head of pink paper
    head = 0.90 - 0.10 * florets
    cell(tones(rho, (0, (188, 118, 148)), (0.6, (164, 86, 120)), (1, (134, 68, 98))) * (0.56 + 0.40 * florets[..., None]) * (0.9 + 0.2 * fine[..., None]), edge(head - rho), 0.5 + 0.2 * florets)
    ribs = 0.5 + 0.5 * np.cos(x * 34)      # strap leaf of the bluebell: glossy, pale, with parallel veins
    cell(tones(t, (0, (134, 156, 92)), (0.25, (92, 130, 56)), (0.85, (104, 142, 62)), (1, (136, 156, 80))) * (0.80 + 0.12 * ribs + 0.16 * fibre + 0.22 * np.exp(-(x / 0.12) ** 2))[..., None], np.ones((n, n)), 0.5 + 0.06 * ribs - 0.14 * np.exp(-(x / 0.16) ** 2))
    fan, a, h = np.zeros((n, n, 3), np.float32), np.zeros((n, n), np.float32), np.full((n, n), 0.5, np.float32)
    for q in range(8):                     # lupin leaf: eight fingers around a drop of dew
        w = q * np.pi / 4 + 0.2
        u, v = x * np.cos(w) + y * np.sin(w), -x * np.sin(w) + y * np.cos(w)
        half = 0.19 * np.sin(np.clip(u / 0.94, 0, 1) ** 1.25 * np.pi) ** 0.8
        m = edge(half - 0.012 - np.abs(v)) * (u > 0)
        c = tones(np.clip(u, 0, 1), (0, (112, 138, 76)), (0.4, (76, 112, 52)), (1, (90, 124, 62))) * (0.84 + 0.2 * fine + 0.35 * np.exp(-(v / 0.02) ** 2))[..., None]
        fan, a, h = fan * (1 - m[..., None]) + c * m[..., None], np.maximum(a, m), h * (1 - m) + (0.6 - np.abs(v)) * m
    cell(fan, a, h)
    oval = 0.52 * np.sin(np.clip(t, 0, 0.999) ** 0.8 * np.pi) ** 0.75 + 0.05 * (1 - t)       # downy leaf of the foxglove
    net = np.abs(np.sin((t - np.abs(x) * 0.7) * 21)) ** 6
    cell(tones(t, (0, (120, 140, 84)), (0.4, (92, 122, 62)), (1, (104, 134, 72))) * (0.84 + 0.22 * soft - 0.16 * net + 0.30 * np.exp(-(x / 0.05) ** 2))[..., None], edge(oval - np.abs(x)), 0.5 + 0.10 * (1 - net))
    ruff = 0.74 + 0.14 * np.sin(t * 31) + 0.08 * np.sin(t * 53 + 1)               # kelp: a leather ribbon with a ruffled hem
    cell(tones(np.abs(x), (0, (56, 38, 24)), (0.5, (70, 48, 26)), (1, (98, 70, 38))) * (0.62 + 0.45 * soft + 0.2 * np.sin(t * 31 + np.sign(x) * np.abs(x) * 3) * np.abs(x))[..., None], edge(ruff - np.abs(x)), 0.5 + 0.2 * np.sin(t * 31) * np.abs(x))
    im = sheet((84, 74, 30))               # bladder wrack: a forked fan with its air sacs
    tips = [(0.0, -1.0, np.pi / 2, 0)]
    while tips:
        px, py, way, deep = tips.pop()
        long = 0.40 * 0.86 ** deep
        qx, qy = px + np.cos(way) * long, py + np.sin(way) * long
        s = np.clip(((x - px) * np.cos(way) + (y - py) * np.sin(way)) / long, 0, 1)
        d = np.hypot(x - px - np.cos(way) * long * s, y - py - np.sin(way) * long * s)
        lay(im, edge(0.050 - 0.003 * deep - d), np.array((68, 54, 26)) / 255 * (0.70 + 0.35 * soft + 0.35 * np.exp(-(d / 0.014) ** 2))[..., None], 0.5)
        if deep < 5:
            for o in (-1, 1):
                tips.append((qx, qy, way + o * r.uniform(0.22, 0.46), deep + 1))
            for o in (-1, 1):
                d = np.hypot(x - (px + qx) / 2 - o * 0.045 * np.sin(way), y - (py + qy) / 2 + o * 0.045 * np.cos(way))
                lay(im, edge(0.040 - d), np.array((104, 82, 40)) / 255 * (1.15 - 9 * d)[..., None], 0.8 - 6 * d)
    cell(im[..., :3], im[..., 3] * (np.abs(x) < 0.97) * (y < 0.97), im[..., 4])
    turn = np.arctan2(x, y + 0.86)         # cockle: ribs fanning out from the hinge, bands of growth
    far_ = np.hypot(x, y + 0.86)
    ridge = 0.5 + 0.5 * np.cos(turn * 30)
    bands = 0.5 + 0.5 * np.sin(far_ * 23 + 0.5 * soft)
    hull = 1.70 * np.cos(np.clip(turn * 0.92, -1.5, 1.5)) ** 0.42 - 0.03 * (1 - ridge)
    cell(tones(far_ / 1.7, (0, (176, 130, 104)), (0.45, (210, 180, 152)), (1, (222, 208, 188))) * (0.62 + 0.20 * ridge + 0.14 * bands)[..., None], edge(hull - far_) * (np.abs(turn) < 1.45), 0.5 + 0.14 * ridge)
    cell(tones(fibre, (0, (84, 108, 50)), (1, (120, 146, 74))), np.ones((n, n)), 0.5 + 0.06 * fibre)
    im = sheet((84, 112, 62))              # needles of the thrift
    for q in range(46):
        a0 = r.uniform(-1.15, 1.15)
        long, foot = r.uniform(0.9, 1.9) * np.cos(a0 * 0.6), r.uniform(-0.3, 0.3)
        s = np.clip(((x - foot) * np.sin(a0) + (y + 1) * np.cos(a0)) / long, 0, 1)
        d = np.hypot(x - foot - np.sin(a0) * long * s, y + 1 - np.cos(a0) * long * s)
        lay(im, edge(0.030 * (1.1 - 0.8 * s) - d), tones(s, (0, (74, 98, 58)), (1, (116, 144, 88))) * r.uniform(0.75, 1.1), 0.5)
    cell(im[..., :3], im[..., 3], im[..., 4])
    assert len(out) == 16
    rgb, a, h = (np.concatenate([np.concatenate([out[j * 4 + i][k] for i in range(4)], 1) for j in range(4)], 0) for k in range(3))
    return np.clip(rgb, 0, 1), a, bump(h, 10)


def cattail_layer(n=1024):
    blades = read(PLANTS / "blades.webp")
    wide = lambda i: np.asarray(image(blades[:, i * 32:(i + 1) * 32]).resize((n // 4, n), Image.BICUBIC), np.float32) / 255
    y = 1 - (np.mgrid[0:n, 0:n // 4][0].astype(np.float32) + 0.5) / n
    fur = rolled((n, n // 4), (128, 64), 41) * 0.5 + rolled((n, n // 4), (512, 128), 42) * 0.5
    velvet = tones(y, (0, (84, 52, 30)), (0.5, (98, 60, 34)), (1, (76, 48, 30))) * (0.66 + 0.6 * fur[..., None])
    grain = rolled((n, n // 4), (4, 64), 43)
    stalk = tones(y, (0, (92, 104, 52)), (0.6, (124, 124, 70)), (1, (150, 134, 86))) * (0.82 + 0.3 * grain[..., None])
    rgb = np.concatenate([grade(wide(1), 0.8, 0.95), grade(wide(5), 0.75, 1.0), velvet, stalk], 1)
    h = np.concatenate([np.full((n, n // 2), 0.5, np.float32), 0.5 + 0.12 * fur, 0.5 + 0.06 * grain], 1)
    return rgb, np.ones((n, n), np.float32), bump(h, 6)


def daisy_layer(n=1024):
    flowers, teeth = acg("FlowerSet001"), acg("LeafSet020")
    cell, out = n // 3, np.zeros((n, n, 7), np.float32)
    out[..., 3:6] = (0.5, 0.5, 1.0)
    boxes = ((0.04, 0.15, 0.34, 0.44), (0.345, 0.14, 0.645, 0.46), (0.68, 0.15, 0.96, 0.44), (0.02, 0.5, 0.337, 0.85), (0.345, 0.54, 0.64, 0.83), (0.685, 0.55, 0.985, 0.85))
    for i, box in enumerate(boxes):
        leaf = crop(flowers, box, 0, cell - 6)
        leaf[..., :3] = grade(leaf[..., :3], 0.95, 0.76)
        y, x = i // 3 * cell + 3, i % 3 * cell + 3
        out[y:y + cell - 6, x:x + cell - 6] = leaf
    tall, wide = int(0.31 * n), int(0.165 * n)
    for i, (a, b) in enumerate(((0.0, 0.18), (0.18, 0.36), (0.37, 0.55), (0.56, 0.78), (0.78, 1.0))):
        leaf = crop(teeth, (a, 0, b, 1), 0, tall)
        leaf[..., :3] = grade(leaf[..., :3], 0.72, 0.62)
        x = int(i * 0.17 * n)
        out[n - tall:, x:x + wide] = leaf[:, (tall - wide) // 2:(tall - wide) // 2 + wide]
    grain = rolled((n, n), (4, 128), 51)
    green = tones(np.zeros((n, n)), (0, (96, 116, 58)), (1, (96, 116, 58))) * (0.8 + 0.35 * grain[..., None])
    spot = np.s_[int(0.69 * n):, int(0.855 * n):]
    out[spot] = np.concatenate([green, np.broadcast_to(np.array((0.5, 0.5, 1.0), np.float32), (n, n, 3)), np.ones((n, n, 1))], -1)[spot]
    return out[..., :3], out[..., 6], out[..., 3:6]


def wild(names):
    """One 1024 px layer per plant (plants_wild.py), and the same as PNG for Blender."""
    for name in names or ["heather", "gorse", "cattail", "lily", "mushroom", "daisy", "gazania", "glade", "posy", "verge"]:
        if name in ("heather", "gorse"):
            c, n, o = (np.asarray(Image.open(BAKE / f"{name}_{k}.png").convert("RGBA"), np.float32) / 255 for k in ("color", "normal", "ao"))
            a = c[..., 3]
            rgb = c[..., :3] * (0.45 + 0.55 * np.clip(o[..., :1], 0, 1))
            rgb = grade(rgb, 0.86, 1.0, (0.90, 0.92, 1.0)) if name == "heather" else rgb          # violet more than pink
            rgb = rgb * ({"heather": 0.066, "gorse": 0.105}[name] / ((rgb[a > 0.6] ** 2.2) @ (0.2126, 0.7152, 0.0722)).mean()) ** (1 / 2.2)
            rgb, n = spread(rgb, a), spread(np.where(a[..., None] > 0.02, n[..., :3], (0.5, 0.5, 1.0)), a)
        elif name in ("lily", "mushroom"):
            cells = lily_layer() if name == "lily" else mushroom_layer()
            rgb, a, h = (quarters([c[k] for c in cells]) for k in range(3))
            n = bump(h, 14)
        elif name in ("cattail", "daisy", "posy", "verge", "glade"):
            rgb, a, n = {"cattail": cattail_layer, "daisy": daisy_layer, "posy": posy_layer, "verge": verge_layer, "glade": glade_layer}[name]()
            if name in ("posy", "verge", "glade"):
                rgb = spread(rgb, a)
        else:
            model = {"gazania": "flower_gazania"}[name]
            folder = CC0 / "models" / f"{model}_1k" / "textures"
            rgb, n = read(folder / f"{model}_diff_1k.jpg"), read(folder / f"{model}_nor_gl_1k.jpg")
            cut = folder / f"{model}_alpha_1k.jpg"
            a = read(cut, "L") if cut.exists() else np.ones(rgb.shape[:2], np.float32)
            # Without a mask of their own, the sheets are black around the petals.
            drawn = a if cut.exists() else (rgb.max(-1) > 0.08).astype(np.float32)
            rgb = spread(calm(rgb, drawn, 0.065), drawn)
        for kind, picture in (("color", rgb), ("normal", n), ("alpha", a)):
            image(picture).save(BAKE / f"wild_{name}_{kind}.png")
        save(PLANTS / f"{name}.webp", np.concatenate([rgb, a[..., None]], -1), 84)
        save(PLANTS / f"{name}_n.webp", n, 78)


# ------------------------------------------------------------------ barks of the grown trees

BARKS = {  # tree: scan, mean albedo (linear), saturation, tint
    "beech": ("Bark007_1K", 0.115, 0.45, (1.0, 1.0, 0.95)), "pine": ("Bark014_1K", 0.105, 0.95, (1.06, 0.97, 0.9)),
    "weeper": ("bark_brown_02_1k", 0.085, 0.6, (1.0, 1.0, 0.95)), "thorn": ("bark_willow_1k", 0.080, 0.5, (1.0, 1.0, 0.98)),
    "apple": ("tree_bark_03_1k", 0.095, 0.55, (1.0, 0.99, 0.95))}


def scan_files(name):
    folder = next(d for d in (CC0 / "acg" / name, CC0 / "textures" / name) if d.exists())
    find = lambda *keys: next(p for k in keys for p in sorted(folder.glob(f"*{k}*.jpg")))
    return find("Color", "Diffuse"), find("NormalGL", "nor_gl"), find("Displacement")


def level(rgb, mean):
    linear = np.clip(rgb, 0, 1) ** 2.2
    return np.clip(linear * mean / linear.mean(), 0, 1) ** (1 / 2.2)


def rolled(size, cells, seed):
    """Smooth noise that repeats: random values on a small wheel, enlarged."""
    g = np.random.default_rng(seed).random(cells).astype(np.float32)
    big = np.pad(g, ((2, 2), (2, 2)), "wrap")
    k = [size[i] // cells[i] for i in (0, 1)]
    im = Image.fromarray(big).resize((big.shape[1] * k[1], big.shape[0] * k[0]), Image.BICUBIC)
    return np.asarray(im)[2 * k[0]:2 * k[0] + size[0], 2 * k[1]:2 * k[1] + size[1]]


def birch_bark(n=1024):
    """White paper bark: grey veils, fine dark dashes lying across the trunk, black scars where boughs fell."""
    color, normal, _ = scan_files("Bark007_1K")
    grain = read(color, "L", (n, n))
    veil = rolled((n, n), (8, 4), 1) * 0.6 + rolled((n, n), (32, 8), 2) * 0.4
    rgb = np.array((0.80, 0.775, 0.725), np.float32) * (0.74 + 0.22 * veil + 0.16 * (grain - grain.mean()))[..., None]
    rgb = rgb * (1 - 0.16 * np.clip(rolled((n, n), (4, 8), 3) * 2 - 1.1, 0, 1)[..., None] * (0.2, 0.6, 1.0))
    height = 0.5 + 0.25 * (grain - 0.5)
    r = np.random.default_rng(8)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    dark = np.zeros((n, n), np.float32)

    def mark(cx, cy, w, h, power, strength):
        nonlocal dark
        dx = np.abs((xx - cx + n / 2) % n - n / 2) / w
        dy = ((yy - cy + n / 2) % n - n / 2) / h
        dark = np.maximum(dark, strength * np.clip((1 - (dx ** power + np.abs(dy) ** power)) * 3, 0, 1))

    for _ in range(170):            # lenticels
        mark(r.uniform(0, n), r.uniform(0, n), r.uniform(14, 85), r.uniform(1.6, 4.2), 2, r.uniform(0.45, 0.9))
    for _ in range(7):              # scars: a dark eye under two drooping brows
        x, y, s = r.uniform(0, n), r.uniform(0, n), r.uniform(26, 58)
        mark(x, y, s * 0.55, s * 0.42, 2, 0.95)
        for side in (-1, 1):
            for t in np.linspace(0, 1, 16):
                mark(x + side * t * s * 1.9, y + t * t * s * 0.9 - s * 0.3, s * 0.17, s * (0.20 - 0.13 * t), 2, 0.9 - 0.4 * t)
    rough = rolled((n, n), (32, 32), 5) * 0.6 + rolled((n, n), (128, 128), 6) * 0.4
    dark = np.clip(dark * (0.55 + 0.9 * rough), 0, 1)
    rgb = rgb * (1 - dark[..., None]) + np.array((0.115, 0.10, 0.088)) * (0.6 + 0.8 * rough[..., None]) * dark[..., None]
    height = height - 0.35 * dark
    gy, gx = np.gradient(np.pad(height, 1, "wrap"))
    gy, gx = gy[1:-1, 1:-1] * 3.5, gx[1:-1, 1:-1] * 3.5
    k = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1)
    return level(rgb, 0.36), np.stack([-gx * k, gy * k, k], -1) * 0.5 + 0.5


def barks(names):
    for name in names or [*BARKS, "birch"]:
        if name == "birch":
            rgb, n = birch_bark()
        else:
            scan, mean, sat, tint = BARKS[name]
            color, normal, _ = scan_files(scan)
            rgb, n = level(grade(read(color, size=(1024, 1024)), sat, 1.0, tint), mean), read(normal, size=(1024, 1024))
        save(PLANTS / f"{name}_trunk.webp", rgb, 85)
        save(PLANTS / f"{name}_trunk_n.webp", n, 82)


# ------------------------------------------------------------------ pictures of the distant trees

def far(names, tile=160):
    """far_<tree>.webp: colour and shape of 8 x 3 views; far_<tree>_n.webp: normal, occlusion."""
    names = names or sorted(p.name[4:-10] for p in BAKE.glob("far_*_color.png"))
    for name in names:
        color, normal, shade, depth = (Image.open(BAKE / f"far_{name}_{k}.png").convert("RGBA") for k in ("color", "normal", "shade", "depth"))
        k = color.height // 3 // tile
        small = lambda a: a[:a.shape[0] // k * k, :a.shape[1] // k * k].reshape(a.shape[0] // k, k, a.shape[1] // k, k, -1).mean((1, 3))
        c, n, o = (np.asarray(i, np.float32) / 255 for i in (color, normal, shade))
        a = c[..., 3:]
        cover = small(a)
        weight = np.maximum(cover, 1e-4)
        rgb = (small(np.clip(c[..., :3], 0, 1) ** 2.2 * a) / weight) ** (1 / 2.2)
        rel = small(n[..., :3] * a) / weight
        # Hollows between the boughs: what lies behind its surroundings gets less sky and hardly any sun.
        d, half = np.asarray(depth, np.float32)[..., 0] / 255, json.loads((MODELS / "pictures.json").read_text())["trees"][name][1]
        size, metre = color.height // 3, color.height / 3 / (2 * half)
        hollow = np.zeros_like(d)
        for y in range(3):
            for x in range(8):
                s = np.s_[y * size:(y + 1) * size, x * size:(x + 1) * size]
                m = a[s][..., 0]
                for reach, share in ((0.45, 0.45), (1.6, 0.75)):
                    around = gaussian_filter(d[s] * m, reach * metre) / np.maximum(gaussian_filter(m, reach * metre), 1e-3)
                    hollow[s] = np.maximum(hollow[s], share * ((1.5 if reach < 1 else 0.6) if name.startswith("weeper") else 1.0) * np.clip((d[s] - around) * 2 * half / (reach * 1.1), 0, 1))
        occ = small(o[..., :1] * (1 - hollow[..., None]) * a) / weight
        occ = np.clip(occ + 0.5 * (occ - gaussian_filter(occ, (1.5, 1.5, 0))), 0, 1)
        if name.startswith("weeper"):
            # Stems hang side by side, some in front and some behind: too fine for the picture, so they are drawn in.
            r = np.random.default_rng(37).normal(size=occ.shape[:2])
            lock = gaussian_filter(r, (6, 0.6)); lock = lock / lock.std() * 0.9 + (lambda w: w / w.std() * 0.4)(gaussian_filter(r[::-1], (11, 1.8)))
            occ = np.clip(occ * (1.04 + 0.155 * lock[..., None]), 0.2, 1)
            rgb = np.clip(rgb * (1 + 0.07 * lock[..., None]), 0, 1)
        alpha = cover[..., 0]
        solid = np.where(alpha > 0.04, alpha, 0)
        rgb, rel = spread(rgb, solid), spread(rel, solid)
        occ = spread(np.repeat(occ, 3, -1), solid)[..., :1]
        # A thin crown keeps its density when it is only a few pixels wide.
        save(PLANTS / f"far_{name}.webp", np.concatenate([rgb, np.clip(cover * 1.25, 0, 1)], -1), 86)
        save(PLANTS / f"far_{name}_n.webp", np.concatenate([rel, occ], -1), 84)


# ------------------------------------------------------------------ ground layers

LAYERS = [  # file, scan, mean albedo (linear), saturation, tint
    ("asphalt", "asphalt_02", 0.085, 0.7, (1.0, 0.98, 0.94)),
    ("plates", "cracked_concrete", 0.125, 0.6, (1.0, 0.99, 0.95)),
    ("pavers", "overgrown_concrete_pavers", 0.115, 0.5, (0.96, 1.0, 0.94)),
    ("cobble", "mossy_cobblestone", 0.088, 0.55, (1.0, 0.99, 0.96)),
    ("meadow", "Grass004", 0.08, 0.7, (1.0, 1.0, 0.95)),
    ("path", "forest_ground_04", 0.088, 0.5, (1.0, 0.98, 0.94)),
    ("leaves", "leaves_forest_ground", 0.085, 0.7, (1.0, 0.98, 0.94)),
    ("mud", "brown_mud_03", 0.065, 0.8, (1.0, 0.97, 0.9)),
    ("moss", "Moss001", 0.075, 0.75, (1.0, 1.0, 0.95)),
    ("rock", "mossy_rock", 0.13, 0.75, (1.0, 1.0, 0.96)),
    ("sand", "coast_sand_05", 0.300, 0.55, (1.09, 1.0, 0.82)),
    ("cliff", "rock_face_03", 0.150, 0.55, (1.0, 1.0, 0.97)),
    ("gold", "forest_leaves_04", 0.125, 1.05, (1.08, 1.0, 0.72)),
]


def ground(only=()):
    for name, scan, mean, sat, tint in LAYERS:
        if only and name not in only:
            continue
        if (CC0 / "acg" / f"{scan}_1K").exists():
            files = [next((CC0 / "acg" / f"{scan}_1K").glob(f"*_{k}.jpg")) for k in ("Color", "Displacement", "NormalGL", "Roughness")]
        else:
            files = [CC0 / "textures" / f"{scan}_1k" / f"{scan}_{k}.jpg" for k in ("Diffuse", "Displacement", "nor_gl", "arm")]
        rgb = grade(read(files[0]), sat, 1.0, tint)
        linear = rgb ** 2.2
        linear *= mean / linear.mean()
        rgb = np.clip(linear, 0, 1) ** (1 / 2.2)
        h = read(files[1], "L")
        lo, hi = np.percentile(h, [1, 99])
        h = np.clip((h - lo) / (hi - lo), 0, 1)
        n = read(files[2])
        rough = read(files[3])[..., 1]
        if name in ("meadow", "moss", "leaves"):
            rough = 0.78 + 0.22 * rough          # living ground never shines, whatever the scan says
        save(GROUND / f"{name}.webp", np.concatenate([rgb, h[..., None]], -1), 86, alpha_quality=60)
        save(GROUND / f"{name}_n.webp", np.stack([n[..., 0], n[..., 1], rough], -1), 88)


if __name__ == "__main__":
    job, rest = sys.argv[1], sys.argv[2:]
    if job == "atlas":
        atlas(rest or ["plane", "ash", "fig", "giant", "under", "bush", "ivy"])
    elif job in ("far", "barks", "ground", "wild", "scans"):
        {"far": far, "barks": barks, "ground": ground, "wild": wild, "scans": scans}[job](rest)
    else:
        leaves()
