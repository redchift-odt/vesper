"""Range les cartes cuites d'une créature dans tex/beasts (Python ordinaire avec Pillow).

    python beast_pack.py broussard [taille]

<nom>_color.webp  couleur ; <nom>_normal.jpg  normales (4:2:2) ; <nom>_mask.webp  R occlusion, G rugosité, B masque
"""
import sys
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[3]
SRC = REPO / "work" / "cc0" / "beasts"
DST = REPO / "outputs" / "VesperGodot" / "friches" / "tex" / "beasts"

name = sys.argv[1]
size = int(sys.argv[2]) if len(sys.argv) > 2 else 0
DST.mkdir(parents=True, exist_ok=True)


def load(kind):
    im = Image.open(SRC / f"{name}_{kind}.png").convert("RGB")
    return im.resize((size, size), Image.LANCZOS) if size and size != im.width else im


load("color").save(DST / f"{name}_color.webp", quality=86, method=6)
load("normal").save(DST / f"{name}_normal.jpg", quality=84, subsampling=1, optimize=True, progressive=False)
data = load("data").split()
Image.merge("RGB", (load("ao").split()[0], data[1], data[2])).save(DST / f"{name}_mask.webp", quality=78, method=6)
print(name, " ".join("%s %.2f Mo" % (f.name, f.stat().st_size / 1e6) for f in sorted(DST.glob(name + "_*"))))
