"""Sets one of the abandoned places down: what village_plan.py does for Le Refuge, for a place of the paths.

    python chemin_plan.py <raw folder of the places> <raw folder of the village> <key> [key ...]

Reads chemin_<key>.py (MODELS, MOVING, FOOT, CLEAR, SKYLINE) and the raw models, then writes
    models/chemins/<key>/plan.json, pose.bin      tex/chemins/<key>/lampes_0.webp, lampes_1.webp
"""
import importlib
import json
import sys
import zlib
from pathlib import Path

import numpy as np

import village_plan as P
from ruinlib import UP, rot
from village_kit import GAME

RAW, VILLAGE = Path(sys.argv[1]), Path(sys.argv[2])
MARGIN = 7.0                                     # the light goes a little further than the walls
FAR = {"lilas": 0, "vigne": 130, "assiette": 60}
P.RANGE.update(FAR)
P.SHADOW.update(("lilas", "vigne"))


def raw(name, key):
    for folder in (RAW / key, RAW / "commun", VILLAGE):
        if (folder / (name + ".json")).exists():
            return P.raw(name, folder)
    sys.exit(f"ECHEC : modèle absent {name}")


def flat(v):
    if isinstance(v, np.ndarray):
        return [round(float(q), 4) for q in v]
    if isinstance(v, (float, np.floating)):
        return round(float(v), 4)
    if isinstance(v, dict):
        return {k: flat(q) for k, q in v.items()}
    if isinstance(v, (list, tuple)):
        return [flat(q) for q in v]
    return int(v) if isinstance(v, np.integer) else v


# Things too small for a shadow of their own, seen from a few steps only.
SMALL = {"pomme", "citron", "poires", "planche_pain", "bougeoir", "gobelets", "the", "bouteilles", "arrosoir", "seau", "ukulele", "corbeille"}
HEAVY = ("lilas_", "vigne")                      # plants with a light stand-in: name + _loin


def lay(key):
    here = importlib.import_module("chemin_" + key)
    P.rng = np.random.default_rng(sum(map(ord, key)))
    groups, tiles, walls, extra, blocks = P.Groups(), 0, [], [], []
    lists = {k: [] for k in ("lamps", "marks", "anchors", "climb", "ivy")}
    objects = VILLAGE / "props"
    told = getattr(here, "TOLD", ())             # moving or loose models whose marks count all the same
    for name in here.MODELS:
        if name in told:
            lists["marks"] += raw(name, key)[0].get("marks", [])
        if name in here.MOVING or name in getattr(here, "LOOSE", ()):
            continue
        meta, solid = raw(name, key)
        if solid is not None:
            walls.append(solid)
        for e in meta.get("parts", []):
            m, _, v = e["m"].partition("@")
            p, R = np.asarray(e["p"], float), rot(UP, e["yaw"])
            custom = [P.tint_code(e["t"]), P.rng.random(), 0, 1]
            if m.startswith(HEAVY):              # small squares: only the nearest are drawn leaf by leaf; shadows and distance go to the stand-in
                for q in (m, m + "_loin"):
                    groups.loose.setdefault(("part", q, v, (int(p[0] // 11), int(p[2] // 11))), []).append(np.concatenate([np.column_stack([R * e["s"], p]).ravel(), custom]))
                groups.loose.setdefault(("part", m + "_loin_ombre", v, (0, 0)), []).append(np.concatenate([np.column_stack([R * e["s"], p]).ravel(), custom]))
            else:
                groups.one(("part", m, v), R * e["s"], p, custom)
            own = raw(m, key)[1]
            if own is not None:
                extra.append(own * e["s"] @ R.T + p)
        for e in meta.get("props", []):
            p = np.asarray(e["p"], float)
            if e.get("on"):
                p = p + UP * P.raw(e["on"], objects)[0]["high"][1]
            groups.one(("object", e["m"], "in" if e["inside"] else ""), rot(UP, e["yaw"]) * e["s"], p, [0, P.rng.random(), 0, 1])
            if e["solid"] > 0:
                blocks.append([e["m"], *p, e["yaw"], e["s"], e["solid"]])
        for e in meta.get("roofs", []):
            rows = P.round_tiles(e) if e.get("round") else P.flat_tiles(e)
            tiles += len(rows)
            if len(rows):
                groups.many({"kind": "part", "m": "tuile", "v": "", "far": P.RANGE["tuile"], "shadow": False}, rows)
        for k in lists:
            lists[k] += meta.get(k, [])
    groups.close()
    for h in groups.heads:
        if h["m"].endswith("_ombre"):                # one shadow for the whole kind, whatever stands in front of it
            h.update({"m": h["m"][:-6], "far": 0, "shadow": "seule"})
        elif h["m"].startswith(HEAVY):
            h.update({"far": 0, "from": -9, "shadow": False} if h["m"].endswith("_loin") else {"far": -9, "shadow": False})
        elif h["kind"] == "object" and h["m"] in SMALL and h["shadow"]:
            h.update({"far": 44, "shadow": False})
    rows = np.concatenate(groups.rows) if groups.rows else np.zeros((0, 16))
    rows[:, :12] = np.round(rows[:, :12] * 3072) / 3072
    rows[:, 12:] = np.round(rows[:, 12:] * 255) / 255
    solid = np.round(np.concatenate(extra), 2) if extra else np.zeros((0, 3, 3))
    data = rows.astype(np.float32).tobytes() + solid.astype(np.float32).tobytes()
    out = GAME / "models" / "chemins" / key
    out.mkdir(parents=True, exist_ok=True)
    (GAME / "tex" / "chemins" / key).mkdir(parents=True, exist_ok=True)
    pack = zlib.compress(data, 9)
    (out / "pose.bin").write_bytes(pack)
    dim = getattr(here, "DIM", 1.0)              # how much of its evening lamps a place keeps
    lamps = [{**e, "p": np.asarray(e["p"], float), "e": e["e"] * (1.0 if e["inside"] else dim)} for e in lists["lamps"]]
    zone = [-1.0, -1.0, 1.0, 1.0]
    if lamps:
        r = P.REACH[0]
        lo, hi = np.min([e["p"] for e in lamps], 0) - r, np.max([e["p"] for e in lamps], 0) + r
        zone = [float(q) for q in (np.floor(lo[0]), np.floor(lo[2]), np.ceil(hi[0]), np.ceil(hi[2]))]
        P.lamplight(lamps, np.concatenate(walls + ([solid] if len(solid) else [])), zone, "chemins/" + key)
    loose = getattr(here, "LOOSE", ())           # read with the rest, set down by a script
    single = [n for n in here.MODELS if n not in here.MOVING and n not in loose]
    doc = {
        "size": len(data), "instances": len(rows), "groups": groups.heads,
        "models": [[q, 0, 0, 0, 0] for n in single for q in (n, n + "_in") if q == n or (RAW / key / (q + ".json")).exists()],
        "moving": [[n, *p, a] for n, (p, a) in here.MOVING.items()],
        "footprints": here.FOOT, "clearings": here.CLEAR, "skyline": here.SKYLINE, "zone": zone,
        "lamps": [[*e["p"], e["e"], int(e["inside"])] for e in lamps], "marks": lists["marks"], "anchors": [e["p"] for e in lists["anchors"]],
        "loose": list(loose),
        "climb": [{k: e[k] for k in ("p", "n", "x", "w", "h")} for e in lists["climb"]], "ivy": lists["ivy"], "blocks": blocks,
    }
    path = out / "plan.json"
    path.write_text(json.dumps(flat(doc), separators=(",", ":"), ensure_ascii=False), "utf-8")
    kinds = [m["kind"] for m in lists["marks"]]
    print(f"{key} : {len(rows)} instances dont {tiles} tuiles, pose.bin {len(pack) // 1024} Ko, plan.json {path.stat().st_size // 1024} Ko, zone {zone}, repères { {k: kinds.count(k) for k in sorted(set(kinds))} }")
    for need in getattr(here, "NEEDS", ("relique", "vue", "recolte", "depart")):
        if need not in kinds:
            sys.exit(f"ECHEC {key} : repère absent {need}")


if __name__ == "__main__":
    for k in sys.argv[3:]:
        lay(k)
