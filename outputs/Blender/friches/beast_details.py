"""Petites cartes raccordables pour les gros plans, tirées de scans CC0 (Python ordinaire avec Pillow).

    python beast_details.py

Écrit tex/beasts/d_<nom>_c.webp (couleur) et d_<nom>_n.jpg (normales), 512 px.
"""
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[3]
CC0 = REPO / "work" / "cc0"
DST = REPO / "outputs" / "VesperGodot" / "friches" / "tex" / "beasts"
SCANS = {                                   # nom de jeu : (scan, côté en pixels)
    "hide": ("Rock016", 512), "bark": ("jolcham_oak_bark_01", 512), "rock": ("dark_rock_02", 512), "horn": ("Bark012", 512),
}


def find(name):
    for kind in ("textures", "acg"):
        for d in (CC0 / kind).glob(f"{name}_1[kK]"):
            fs = {f.name.lower(): f for f in d.iterdir()}
            c = next(f for n, f in fs.items() if n.endswith(("_diffuse.jpg", "_color.jpg")))
            n = next(f for n, f in fs.items() if n.endswith(("nor_gl.jpg", "normalgl.jpg")))
            return c, n
    raise FileNotFoundError(name)


for name, (scan, px) in SCANS.items():
    c, n = find(scan)
    im = Image.open(c).convert("RGB")
    im = im.crop((0, 0, im.width, im.width)) if im.height > im.width else im
    im.resize((px, px), Image.LANCZOS).save(DST / f"d_{name}_c.webp", quality=88)
    nm = Image.open(n).convert("RGB")
    nm = nm.crop((0, 0, nm.width, nm.width)) if nm.height > nm.width else nm
    nm.resize((px, px), Image.LANCZOS).save(DST / f"d_{name}_n.jpg", quality=90, subsampling=0)
raw = DST / "strands.png"
if raw.exists():
    Image.open(raw).save(DST / "strands.webp", quality=82, alpha_quality=90, method=6, exact=True)
    raw.unlink()
print(sum(f.stat().st_size for f in DST.glob("d_*")) // 1024, "ko")
