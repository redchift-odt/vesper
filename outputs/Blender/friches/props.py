"""Prépare les objets scannés (CC0, Poly Haven) des Friches : tri des pièces, réduction, repère, matières.

    blender -b --factory-startup --python-exit-code 1 -P props.py -- <dossier brut> [nom ...]   maillages réduits
    python props.py textures                                                                     matières (Pillow, numpy)

Les maillages bruts passent ensuite par bake.gd, qui écrit models/props/<nom>.res. Chaque surface
porte le nom de sa matière : tex/props/<matière>_a.webp (couleur, alpha = métal ou découpe) et
tex/props/<matière>_n.jpg (relief x, relief y, rugosité).
"""
import json
import math
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = HERE.parents[2] / "work" / "cc0" / "models"
OUT = HERE.parent.parent / "VesperGodot" / "friches" / "tex" / "props"

# nom: (ressource, pièces retenues (regex) ou None, triangles visés, échelle, taille des textures)
PROPS = {
    # Rues
    "lampadaire": ("street_lamp_01", None, 3200, 1.5, 512),
    "voiture": ("covered_car", None, 5200, 1.0, 1024),
    "bloc_a": ("concrete_road_barrier", None, 900, 1.15, 512),
    "bloc_b": ("concrete_road_barrier_02", None, 900, 1.1, 512),
    "coffret_a": ("utility_box_01", None, 1800, 1.0, 512),
    "coffret_b": ("utility_box_02", None, 2200, 1.0, 512),
    "poteau_a": ("modular_electricity_poles", r"^preset_02", 3600, 1.35, 512),
    "poteau_b": ("modular_electricity_poles", r"^preset_01", 3000, 1.35, 512),
    "climatiseur": ("exterior_aircon_unit", r"_rusted$", 1500, 1.0, 512),
    "pneu": ("old_tyre", None, 900, 1.0, 512),
    "poubelle": ("metal_trash_can", r"_rust", 1900, 1.0, 512),
    "banc": ("painted_wooden_bench", None, 630, 1.0, 512),
    "escalier_fer": ("modular_fire_escape", r"(platform_middle|railing_middle|platform_railing|stairs)$", 6500, 1.0, 512),
    "escalier_bas": ("modular_fire_escape", r"(platform_bottom|railing_bottom)$", 2000, 1.0, 512),
    "echelle_fer": ("modular_fire_escape", r"ladder_bottom$", 900, 1.0, 512),
    "roc_a": ("rock_moss_set_01", r"rock01$", 1500, 1.0, 768),
    "roc_b": ("rock_moss_set_01", r"rock02$", 1500, 1.0, 768),
    "roc_c": ("rock_moss_set_01", r"rock04$", 1300, 1.0, 768),
    "roc_d": ("rock_moss_set_01", r"rock05$", 1500, 1.0, 768),
    "caillou_a": ("rock_moss_set_02", r"rock08$", 420, 1.0, 1024),
    "caillou_b": ("rock_moss_set_02", r"rock12$", 480, 1.0, 1024),
    "cheval": ("horse_statue_01", None, 7000, 13.5, 768),
    "buste": ("marble_bust_01", None, 3500, 1.0, 512),
    "ponton": ("modular_wooden_pier", r"section_02$", 3200, 1.0, 1024),
    "jante": ("rusted_wheel_rim_01", None, 1100, 1.0, 512),
    # Intérieurs abandonnés
    "televiseur": ("Television_01", None, 1100, 1.0, 512),
    "fauteuil": ("ArmChair_01", None, 1900, 1.0, 512),
    "canape": ("Sofa_01", None, 1900, 1.0, 512),
    "buffet": ("painted_wooden_cabinet", None, 1500, 1.0, 512),
    "chaise": ("painted_wooden_chair_01", None, 724, 1.0, 512),
    "valise": ("vintage_suitcase", r"_01_", 1600, 1.0, 512),
    # Campement
    "caisse_a": ("wooden_crate_01", None, 1500, 1.0, 512),
    "caisse_b": ("wooden_crate_02", None, 1500, 1.0, 512),
    "coffre": ("wooden_military_crate", r"crate$", 3600, 1.15, 512),
    "coffre_couvercle": ("wooden_military_crate", r"_(lid|latch)$", 1800, 1.15, 512),
    "tonneau": ("wine_barrel_01", None, 2000, 1.0, 512),
    "tonneau_b": ("wooden_barrels_01", r"barrel01$", 2000, 1.0, 512),
    "foyer": ("stone_fire_pit", None, 3000, 1.25, 512),
    "poele": ("barrel_stove", None, 2600, 1.15, 512),
    "etau": ("bench_vice_01", None, 1500, 1.15, 512),
    "marteau": ("cross_pein_hammer", None, 700, 1.0, 512),
    "masse": ("sledgehammer_01", None, 800, 1.0, 512),
    "hache": ("wooden_axe", None, 900, 1.0, 512),
    "souche": ("tree_stump_01", None, 2200, 0.62, 512),
    "etabli": ("WoodenTable_01", None, 952, 1.0, 1024),
    "tablette": ("small_wooden_table_01", None, 1200, 1.0, 512),
    "tabouret": ("folding_wooden_stool", None, 1700, 1.0, 512),
    "echelle": ("wooden_ladder", None, 1500, 1.0, 512),
    "seau": ("wooden_bucket_01", None, 1300, 1.0, 512),
    "panier": ("wicker_basket_02", None, 2600, 1.6, 512),
    "marmite": ("brass_pot_01", None, 1200, 1.0, 512),
    "bol": ("wooden_bowl_02", None, 500, 1.0, 512),
    "bidon": ("metal_jerrycan_green", None, 1500, 1.0, 512),
    "lanterne": ("Lantern_01", None, 3200, 1.15, 512),
    "lanterne_bois": ("wooden_lantern_01", None, 2200, 1.0, 512),
    "lit_camp": ("vintage_day_bed", None, 1900, 1.0, 512),
    "crane": ("bull_head", None, 3200, 1.5, 512),
    "etagere": ("worn_metal_rack", None, 1600, 1.0, 512),
}

# Pièces d'un kit remises en place : décalage en hauteur de chaque pièce, étirement en longueur
# (l'escalier passe de 53 à 47 degrés, on peut donc le monter), origine (x, dessus du palier, mur).
KITS = {
    "escalier_fer": ({"platform_middle": -1.0, "railing_middle": -2.1, "platform_railing": -2.0, "stairs": 0.0}, 1.25, (0.0, 3.11, -0.77)),
    "escalier_bas": ({"platform_bottom": 2.0, "railing_bottom": 0.9}, 1.25, (0.0, -0.89, -0.77)),
}


def source(asset):
    folder = next(p for p in sorted(MODELS.glob(asset + "_*k")) if p.name.rsplit("_", 1)[0] == asset)
    return next(folder.glob("*.gltf"))


def slug(name):
    return re.sub(r"[^a-z0-9_]", "", name.lower().split(".")[0])


# ---------------------------------------------------------------- dans Blender

def mesh_props(folder, names):
    import bpy
    import numpy as np
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        asset, keep, target, scale, _ = PROPS[name]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(source(asset)))
        objs = [o for o in bpy.data.objects if o.type == "MESH" and (keep is None or re.search(keep, o.name))]
        if not objs:
            raise RuntimeError(f"{name}: aucune pièce, {[o.name for o in bpy.data.objects]}")
        for o in list(bpy.data.objects):
            o.select_set(o in objs)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if name in KITS:
            for o in objs:
                o.location.z += next(dz for k, dz in KITS[name][0].items() if o.name.endswith(k))
                o.scale.x = KITS[name][1]
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if len(objs) > 1:
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        me = o.data
        me.calc_loop_triangles()
        count = len(me.loop_triangles)
        # Weld the seams of the export so that the reduction does not tear the surface.
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.to_mesh(me)
        bm.free()
        if "custom_normal" in me.attributes:
            me.attributes.remove(me.attributes["custom_normal"])
        if count > target:
            mod = o.modifiers.new("less", "DECIMATE")
            mod.ratio = target / count
            mod.use_collapse_triangulate = True
        tri = o.modifiers.new("tri", "TRIANGULATE")
        tri.quad_method = "BEAUTY"
        dep = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dep))
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(48))
        me.calc_tangents()
        n = len(me.loops)
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        vi = np.empty(n, np.int32)
        me.loops.foreach_get("vertex_index", vi)
        nrm = np.empty(n * 3, np.float32)
        me.corner_normals.foreach_get("vector", nrm)
        tan = np.empty(n * 3, np.float32)
        me.loops.foreach_get("tangent", tan)
        sign = np.empty(n, np.float32)
        me.loops.foreach_get("bitangent_sign", sign)
        uv = np.empty(n * 2, np.float32)
        me.uv_layers.active.data.foreach_get("uv", uv)
        mat = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", mat)
        up = lambda a: a.reshape(-1, 3)[:, [0, 2, 1]] * [1, 1, -1]     # Blender Z up -> Y up
        pos = up(co)[vi] * scale
        nrm, tan = up(nrm), up(tan)
        uv = uv.reshape(-1, 2) * [1, -1] + [0, 1]
        lo, hi = pos.min(0), pos.max(0)
        base = np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
        if name in KITS:
            pos = pos - np.array(KITS[name][2])
        elif name != "coffre_couvercle":
            pos = pos - base
        else:
            pos = pos - LID
        if name == "coffre":
            globals()["LID"] = base
        blob, surfaces = bytearray(), []

        def put(kind, arr, dtype=np.float32):
            start, a = len(blob), np.ascontiguousarray(arr, dtype)
            blob.extend(struct.pack("<II", kind, a.size // {30: 1, 32: 1, 35: 2, 36: 3, 37: 4}[kind]) + a.tobytes())
            return [start, len(blob) - start]
        for k, m in enumerate(me.materials):
            faces = np.nonzero(mat == k)[0]
            if not len(faces):
                continue
            loops = (faces[:, None] * 3 + np.arange(3)).ravel()
            key = np.concatenate([np.round(pos[loops], 4), np.round(nrm[loops], 2), np.round(uv[loops], 4), sign[loops, None]], 1)
            _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            order = np.argsort(first)
            rank = np.empty_like(order)
            rank[order] = np.arange(len(order))
            q, idx = loops[first[order]], rank[inv.ravel()].reshape(-1, 3)
            surfaces.append({"name": slug(m.name), "pos": put(36, pos[q]), "nrm": put(36, nrm[q]), "tan": put(32, np.concatenate([tan[q], sign[q, None]], 1)),
                             "uv": put(35, uv[q]), "col": put(37, np.ones((len(q), 4))), "idx": put(30, idx[:, ::-1], np.int32)})
        lo, hi = pos.min(0), pos.max(0)
        meta = {"low": [float(x) for x in lo], "high": [float(x) for x in hi]}
        (folder / f"{name}.bin").write_bytes(blob)
        (folder / f"{name}.json").write_text(json.dumps({"surfaces": surfaces, "meta": meta}), "utf-8")
        print(f"PROP {name}: {count} -> {len(me.polygons)} tris, {[s['name'] for s in surfaces]}, taille {[round(float(x), 2) for x in hi - lo]}")


# ---------------------------------------------------------------- hors de Blender

def textures(names):
    from concurrent.futures import ThreadPoolExecutor
    import numpy as np
    from PIL import Image
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = {}
    for name in names:
        asset, keep, _, _, size = PROPS[name]
        path = source(asset)
        doc = json.loads(path.read_text("utf-8"))
        image = lambda t, path=path, doc=doc: path.parent / doc["images"][doc["textures"][t["index"]]["source"]]["uri"]
        used = set()
        for n in doc["nodes"]:
            if "mesh" in n and (keep is None or re.search(keep, n["name"])):
                used |= {p["material"] for p in doc["meshes"][n["mesh"]]["primitives"]}
        for i in used:
            m = doc["materials"][i]
            jobs[slug(m["name"])] = (m, image, size, path.parent)

    def pack(item):
        key, (m, image, size, root) = item
        if "glass" in key or "bulb" in key:
            return key, 0
        pbr = m.get("pbrMetallicRoughness", {})

        def read(t, mode):
            p = image(t).resolve()
            assert p.is_relative_to(root.resolve())
            return np.asarray(Image.open(p).convert(mode).resize((size, size), Image.LANCZOS), np.float32) / 255
        col = read(pbr["baseColorTexture"], "RGBA") if "baseColorTexture" in pbr else np.ones((size, size, 4), np.float32) * 0.5
        arm = read(pbr["metallicRoughnessTexture"], "RGB") if "metallicRoughnessTexture" in pbr else np.stack([np.ones((size, size)), np.full((size, size), 0.7), np.zeros((size, size))], -1)
        nor = read(m["normalTexture"], "RGB") if "normalTexture" in m else np.full((size, size, 3), 0.5, np.float32)
        cut = m.get("alphaMode", "OPAQUE") != "OPAQUE"
        rgb = col[..., :3] * (0.45 + 0.55 * arm[..., :1])
        alpha = col[..., 3] if cut else arm[..., 2]
        a = OUT / f"{key}_a.webp"
        Image.fromarray((np.dstack([rgb, alpha]).clip(0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(a, quality=76, method=6, alpha_quality=70, exact=True)
        b = OUT / f"{key}_n.jpg"
        Image.fromarray((np.dstack([nor[..., 0], nor[..., 1], arm[..., 1]]).clip(0, 1) * 255 + 0.5).astype(np.uint8)).save(b, quality=80, optimize=True)
        return key, a.stat().st_size + b.stat().st_size

    with ThreadPoolExecutor(8) as pool:
        done = dict(pool.map(pack, jobs.items()))
    print(f"{len(done)} matières, {sum(done.values()) / 1048576:.2f} Mo")
    print(max(done, key=done.get), max(done.values()) // 1024, "Ko")


if __name__ == "__main__":
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        mesh_props(Path(args[0]), args[1:] or list(PROPS))
    elif sys.argv[1:2] == ["textures"]:
        textures(sys.argv[2:] or list(PROPS))
