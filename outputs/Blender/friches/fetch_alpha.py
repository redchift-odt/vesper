"""Télécharge les cartes de transparence (et variantes sèches) des plantes Poly Haven déjà présentes.

    python fetch_alpha.py <modèle> [modèle ...]

Le glTF en JPG de Poly Haven perd le canal alpha des feuilles : on le reprend à côté des autres textures.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import fetch_assets as f


def alpha(name, res="1k"):
    files = json.loads(f.get(f"https://api.polyhaven.com/files/{name}"))
    folder = f.CACHE / "models" / f"{name}_{res}" / "textures"
    for key, maps in files.items():
        if key.lower().endswith(("alpha", "dry_diff")):
            info = maps[res]["jpg"]
            prefix = key.lower().rsplit("alpha", 1)[0].strip("_")
            label = f"{name}_{prefix}" if prefix else name
            f.save(folder, f"{label}_alpha_{res}.jpg" if "alpha" in key.lower() else f"{name}_dry_diff_{res}.jpg", info)
            print(name, key)


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(alpha, sys.argv[1:]))
