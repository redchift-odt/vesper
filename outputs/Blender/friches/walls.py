"""Packs the scanned wall materials into the texture array of concrete.gdshader.

    python walls.py <output folder>      (needs Pillow and numpy)
Layer NN: NN_a.webp = albedo + height in alpha, NN_n.jpg = normal x, normal y, roughness.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

CC0 = Path(__file__).resolve().parents[3] / "work" / "cc0"
LAYERS = ["concrete_wall_007", "cracked_concrete_wall", "concrete_wall_003", "damaged_plaster", "concrete_debris",
          "seaworn_sandstone_brick", "decrepit_wallpaper", "peeling_painted_wall", "long_white_tiles", "old_wood_floor",
          "rusty_metal_04", "rusty_metal_shutter", "distressed_painted_planks", "grey_roof_tiles_02", "rubble", "Moss002",
          "worn_mossy_plasterwall", "red_brick_plaster_patch_02", "wet_mossy_concrete_wall"]


def maps(name):
    if name.startswith("Moss"):
        base = CC0 / "acg" / f"{name}_1K" / f"{name}_1K-JPG_"
        return [Image.open(f"{base}{k}.jpg") for k in ("Color", "NormalGL", "Roughness", "Displacement")]
    base = CC0 / "textures" / f"{name}_1k" / name
    arm = Image.open(f"{base}_arm.jpg").convert("RGB").split()
    return [Image.open(f"{base}_Diffuse.jpg"), Image.open(f"{base}_nor_gl.jpg"), arm[1], Image.open(f"{base}_Displacement.jpg")]


def tiling_noise(size, cells, octaves, seed):
    """Periodic value noise, `cells` = (x, y) lattice of the first octave."""
    rng = np.random.default_rng(seed)
    out, amp, total = np.zeros((size, size)), 1.0, 0.0
    for o in range(octaves):
        cx, cy = cells[0] * 2 ** o, cells[1] * 2 ** o
        if max(cx, cy) > size:
            break
        g = rng.random((cy, cx))
        x, y = np.arange(size) * cx / size, np.arange(size) * cy / size
        i, j = x.astype(int), y.astype(int)
        u, v = x - i, y - j
        u, v = (u * u * (3 - 2 * u))[None], (v * v * (3 - 2 * v))[:, None]
        a, b = g[np.ix_(j, i)], g[np.ix_(j, (i + 1) % cx)]
        c, d = g[np.ix_((j + 1) % cy, i)], g[np.ix_((j + 1) % cy, (i + 1) % cx)]
        out += amp * ((a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v)
        total += amp
        amp *= 0.55
    out /= total
    lo, hi = np.percentile(out, [1, 99])
    return (np.clip((out - lo) / (hi - lo), 0, 1) * 255).astype(np.uint8)


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    total = 0
    for i, name in enumerate(LAYERS):
        color, normal, rough, height = maps(name)
        size = (1024, 1024)
        color = color.convert("RGB").resize(size, Image.LANCZOS)
        if height.mode.startswith("I"):
            height = height.point(lambda v: v / 256).convert("L")
        height = ImageOps.autocontrast(height.convert("L").resize(size, Image.LANCZOS), cutoff=0.5)
        color.putalpha(height)
        a = out / f"{i:02d}_a.webp"
        color.save(a, quality=82, alpha_quality=60, method=6, exact=True)
        nx, ny, _ = normal.convert("RGB").resize(size, Image.LANCZOS).split()
        n = out / f"{i:02d}_n.jpg"
        Image.merge("RGB", (nx, ny, rough.convert("L").resize(size, Image.LANCZOS))).save(n, quality=84, subsampling=0, optimize=True)
        total += a.stat().st_size + n.stat().st_size
        print(f"{i:02d} {name}: {a.stat().st_size // 1024} + {n.stat().st_size // 1024} KB")
    # Weathering noise: r broad patches, g rain streaks, b medium, a fine grain.
    grain = [tiling_noise(256, *a) for a in (((4, 4), 5, 1), ((48, 2), 3, 2), ((12, 12), 4, 3), ((40, 40), 3, 4))]
    Image.merge("RGBA", [Image.fromarray(g) for g in grain]).save(out / "noise.png", optimize=True)
    print(f"total {total / 1048576:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1])
