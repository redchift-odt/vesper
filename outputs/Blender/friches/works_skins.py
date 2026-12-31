"""Packs the scanned metals and stones of the port, the steelworks and the high moors.

    python works_skins.py            (needs Pillow and numpy; scans come from fetch_assets.py)
tex/works/NN_a.webp = albedo + height in alpha, NN_n.jpg = normal x, normal y, roughness, read by
sites/works/steel.gdshader. The order matches the layers of works_lib.py.
"""
from pathlib import Path

from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
CC0 = HERE.parents[2] / "work" / "cc0" / "textures"
OUT = HERE.parent.parent / "VesperGodot" / "friches" / "tex" / "works"
LAYERS = ["rusty_metal_02", "rusty_metal_05", "rust_coarse_01", "rusty_metal_grid", "rusty_painted_metal", "worn_corrugated_iron",
          "metal_grate_rusty", "castle_wall_slates", "marble_cliff_03", "white_sandstone_blocks_02", "large_sandstone_blocks_01",
          "roof_slates_03", "metal_plate_02", "floor_tiles_02"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    total, size = 0, (1024, 1024)
    for i, name in enumerate(LAYERS):
        base = CC0 / f"{name}_1k" / name
        color = Image.open(f"{base}_Diffuse.jpg").convert("RGB").resize(size, Image.LANCZOS)
        height = Image.open(f"{base}_Displacement.jpg")
        if height.mode.startswith("I"):
            height = height.point(lambda v: v / 256).convert("L")
        color.putalpha(ImageOps.autocontrast(height.convert("L").resize(size, Image.LANCZOS), cutoff=0.5))
        a = OUT / f"{i:02d}_a.webp"
        color.save(a, quality=73, alpha_quality=45, method=6, exact=True)
        nx, ny, _ = Image.open(f"{base}_nor_gl.jpg").convert("RGB").resize(size, Image.LANCZOS).split()
        rough = Image.open(f"{base}_arm.jpg").convert("RGB").resize(size, Image.LANCZOS).split()[1]
        n = OUT / f"{i:02d}_n.jpg"
        Image.merge("RGB", (nx, ny, rough)).save(n, quality=74, optimize=True)
        total += a.stat().st_size + n.stat().st_size
        print(f"{i:02d} {name}: {a.stat().st_size // 1024} + {n.stat().st_size // 1024} Ko, moyenne {[round((sum(c.getdata()) / 1048576 / 255) ** 2.2, 3) for c in color.split()[:3]]}")
    print(f"total {total / 1048576:.1f} Mo")


if __name__ == "__main__":
    main()
