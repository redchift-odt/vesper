"""Télécharge des ressources CC0 (Poly Haven, ambientCG) dans work/cc0/, hors du dépôt.

    python fetch_assets.py list models|textures [mot ...]     cherche dans Poly Haven
    python fetch_assets.py list acg [mot ...]                 cherche dans ambientCG
    python fetch_assets.py model <id> [1k|2k|4k]              glTF + textures
    python fetch_assets.py texture <id> [1k|2k|4k]            Diffuse, nor_gl, arm, Displacement (jpg)
    python fetch_assets.py acg <id> [1K|2K]                   archive JPG décompressée (LeafSet, Foliage…)

Chaque ressource va dans son propre dossier ; une ressource déjà présente n'est pas reprise.
Seuls les fichiers préparés pour le jeu (réduits, recadrés) entrent dans le dépôt.
"""
import hashlib
import io
import json
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

CACHE = Path(__file__).resolve().parents[3] / "work" / "cc0"
AGENT = {"User-Agent": "asset-fetcher/1.0"}
MAPS = ("Diffuse", "nor_gl", "arm", "Displacement")


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120) as r:
        return r.read()


def inside(folder, relative):
    """Resolve a path named by a remote file and refuse anything outside its folder."""
    parts = PurePosixPath(relative.replace("\\", "/"))
    target = (folder / parts).resolve()
    if parts.is_absolute() or not target.is_relative_to(folder.resolve()):
        raise ValueError(f"chemin refusé : {relative}")
    return target


def save(folder, relative, info):
    target = inside(folder, relative)
    if target.exists():
        return
    data = get(info["url"])
    if info.get("md5") and hashlib.md5(data).hexdigest() != info["md5"]:
        raise ValueError(f"somme de contrôle incorrecte : {relative}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def model(name, res="1k"):
    entry = json.loads(get(f"https://api.polyhaven.com/files/{name}"))["gltf"][res]["gltf"]
    folder = CACHE / "models" / f"{name}_{res}"
    jobs = [(f"{name}.gltf", entry)] + list(entry["include"].items())
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda j: save(folder, *j), jobs))
    return folder


def texture(name, res="1k"):
    files = json.loads(get(f"https://api.polyhaven.com/files/{name}"))
    folder = CACHE / "textures" / f"{name}_{res}"
    jobs = [(f"{name}_{m}.jpg", files[m][res]["jpg"]) for m in MAPS if m in files]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda j: save(folder, *j), jobs))
    return folder


def acg(name, res="1K"):
    folder = CACHE / "acg" / f"{name}_{res}"
    if folder.exists():
        return folder
    data = get(f"https://ambientcg.com/get?file={name}_{res}-JPG.zip")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for item in z.namelist():
            if item.lower().endswith((".jpg", ".png")):
                target = inside(folder, item)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(item))
    return folder


def search(kind, words):
    if kind == "acg":
        q = "+".join(words) or "leaf"
        found = json.loads(get(f"https://ambientcg.com/api/v2/full_json?q={q}&limit=100"))["foundAssets"]
        for a in found:
            print(a["assetId"], a.get("dataType", ""))
        return
    for name, a in sorted(json.loads(get(f"https://api.polyhaven.com/assets?type={kind}")).items()):
        tags = " ".join([name, *a.get("categories", []), *a.get("tags", [])]).lower()
        if all(w.lower() in tags for w in words):
            print(name, a.get("polycount", ""), "|", ", ".join(a.get("tags", [])[:8]))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    command, first, rest = sys.argv[1], sys.argv[2], sys.argv[3:]
    if command == "list":
        search(first, rest)
    else:
        print({"model": model, "texture": texture, "acg": acg}[command](first, *rest))
