"""Fabrique d'une arme : aperçu, cuisson des planches, export.

    blender -b --python-exit-code 1 -P arms_build.py -- <arme> look tier=0 views=fps,left [px=960]
    blender -b --python-exit-code 1 -P arms_build.py -- <arme> bake res=2048
"""
import importlib
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy
import numpy as np
from mathutils import Matrix, Vector

import arms_skins as S
from arms_kit import CC0, G2B, RAW, B2G, Kit, args, select, use_gpu

T0 = time.time()


def say(*a):
    print("[%5.1f s]" % (time.time() - T0), *a, flush=True)


def paint(kit):
    """Pose les matériaux des recettes."""
    for ob in kit.items:
        ob.data.materials.clear()
        name = ob["skin"]
        ob.data.materials.append(S.clear(name, *S.CLEAR[name]) if name in S.CLEAR else S.material(kit, name, ob["decals"]))


def visible(kit, tier):
    for ob in kit.items:
        ob.hide_render = tier not in ob["tiers"]
        ob.hide_viewport = False


def world(sun=3.2):
    s = bpy.context.scene
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(CC0 / "hdris" / "kloofendal_38d_partly_cloudy_puresky_4k.hdr"))
    nt.links.new(env.outputs[0], nt.nodes["Background"].inputs[0])
    nt.nodes["Background"].inputs[1].default_value = 0.9
    # Un sol clair renvoie la lumière par-dessous.
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -1.6))
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.24, 0.22, 0.13, 1)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    bpy.context.object.data.materials.append(m)
    l = bpy.data.lights.new("sun", "SUN")
    l.energy = sun
    l.angle = 0.01
    l.color = (1.0, 0.94, 0.85)
    o = bpy.data.objects.new("sun", l)
    o.rotation_euler = (math.radians(38), math.radians(-28), 0)
    bpy.context.collection.objects.link(o)


def camera(view, pose, aim=None):
    cam = bpy.data.cameras.new(view)
    ob = bpy.data.objects.new(view, cam)
    bpy.context.collection.objects.link(ob)
    cam.clip_start = 0.02
    cam.sensor_fit = "VERTICAL"
    if view == "fps":
        cam.angle = math.radians(56)
        r, p = pose["turn"], pose["hip"]
        Rx = np.array([[1, 0, 0], [0, math.cos(r[0]), -math.sin(r[0])], [0, math.sin(r[0]), math.cos(r[0])]])
        Ry = np.array([[math.cos(r[1]), 0, math.sin(r[1])], [0, 1, 0], [-math.sin(r[1]), 0, math.cos(r[1])]])
        R = Ry @ Rx                      # arme -> œil
        eye, B = -R.T @ np.array(p), R.T
        fwd, up = B @ (0, 0, -1), B @ (0, 1, 0)
    else:
        c = {"left": (-0.55, 0.25, 0.10), "right": (0.55, 0.28, 0.05), "front": (-0.32, 0.12, -0.80), "top": (-0.10, 0.75, -0.05),
             "lock": (-0.26, 0.12, 0.05), "nose": (-0.20, 0.14, -0.33), "rear": (-0.13, 0.13, 0.28)}[view]
        t = {"lock": (0, -0.015, -0.055), "nose": (0, -0.012, -0.52), "rear": (0, -0.01, 0.02)}.get(view, (0, -0.03, -0.12))
        cam.angle = math.radians({"lock": 30, "nose": 34, "rear": 40}.get(view, 46))
        eye, up = np.array(c, float), np.array((0, 1, 0))
        fwd = np.array(t) - eye
    fwd = fwd / np.linalg.norm(fwd)
    x = np.cross(fwd, up)
    x /= np.linalg.norm(x)
    y = np.cross(x, fwd)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = G2B(x), G2B(y), G2B(-fwd), G2B(eye)
    ob.matrix_world = Matrix(M.tolist())
    return ob


def look(kit, mod, opt):
    paint(kit)
    world()
    s = bpy.context.scene
    s.cycles.samples = int(opt.get("spp", 40))
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPENIMAGEDENOISE"
    s.view_settings.view_transform = "AgX"
    s.view_settings.exposure = float(opt.get("exposure", 0.0))
    px = int(opt.get("px", 1100))
    s.render.resolution_x, s.render.resolution_y = px, px * 9 // 16
    s.render.image_settings.file_format = "JPEG"
    s.render.image_settings.quality = 92
    for tier in opt.get("tier", "0"):
        visible(kit, tier)
        for ob in kit.items:
            if ob["part"] in ("Shell", "Loader"):
                ob.hide_render = True
        for v in opt.get("views", "fps,left").split(","):
            s.camera = camera(v, mod.POSE)
            s.render.filepath = str(RAW / "look" / f"{kit.name}_{tier}_{v}.jpg")
            bpy.ops.render.render(write_still=True)
            say("image", s.render.filepath)


# ---------------------------------------------------------------- cuisson

def join_copy(obs, name):
    """Copie fondue en un seul maillage (mêmes UV) : une seule passe de cuisson."""
    bpy.ops.object.select_all(action="DESELECT")
    dup = []
    for o in obs:
        c = o.copy()
        c.data = o.data.copy()
        bpy.context.collection.objects.link(c)
        dup.append(c)
    select(dup)
    if len(dup) > 1:
        bpy.ops.object.join()
    dup[0].name = name
    return dup[0]


def unwrap(obs, res):
    raw = [o for o in obs if not o.data.uv_layers]
    for o in raw:
        o.data.uv_layers.new(name="UVMap")
    select(raw)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=0.0, area_weight=0.6, correct_aspect=False, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    select(obs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in obs:
        if abs(o["texel"] - 1.0) > 0.01:
            uv = o.data.uv_layers[0].data
            a = np.empty(len(uv) * 2, np.float32)
            uv.foreach_get("uv", a)
            uv.foreach_set("uv", a * o["texel"])
    select(obs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", scale=True, margin_method="FRACTION", margin=3.0 / res, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    area = used = 0.0
    for o in obs:
        me = o.data
        uv = np.empty(len(me.loops) * 2, np.float32)
        me.uv_layers[0].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        for p in me.polygons:
            q = uv[p.loop_start:p.loop_start + p.loop_total]
            used += abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - q[:, 1] * np.roll(q[:, 0], -1))) / 2
            area += p.area
    say("planche : %.0f %% remplie, %.2f mm par point" % (used * 100, math.sqrt(area / max(used, 1e-9)) / res * 1000))


def bake(kit, opt):
    paint(kit)
    use_gpu()
    s = bpy.context.scene
    s.render.bake.margin = 6
    s.render.bake.margin_type = "EXTEND"
    s.render.bake.use_selected_to_active = False
    s.world = bpy.data.worlds.new("noir")
    out = RAW / "bake"
    out.mkdir(parents=True, exist_ok=True)
    baked = [o for o in kit.items if o["skin"] not in S.CLEAR]
    sheets = {"A": [o for o in baked if "0" in o["tiers"]], "B": [o for o in baked if "0" not in o["tiers"]]}
    want = opt.get("sheet", "AB")
    for key, obs in sheets.items():
        res = int(opt.get("res", 2048))
        if not obs:
            continue
        for o in obs:
            o["sheet"] = key
        unwrap(obs, res)
        if key not in want:
            continue
        images = {}
        for what in ("COLOR", "ORM", "LOOK"):
            im = bpy.data.images.new(f"{key}_{what}", res, res, alpha=False, float_buffer=False)
            im.colorspace_settings.name = "sRGB" if what == "COLOR" else "Non-Color"
            images[what] = im
        first = True
        for tier in "0" if key == "A" else "12":
            group = [o for o in obs if tier in o["tiers"] and (key == "A" or tier == min(o["tiers"].replace("0", "")))]
            if not group:
                continue
            visible(kit, tier)
            one = join_copy(group, f"BAKE_{key}{tier}")
            for o in group:
                o.hide_render = True
            one.hide_render = False
            for what, kind, spp in (("COLOR", "EMIT", 8), ("ORM", "EMIT", 24), ("LOOK", "NORMAL", 8)):
                s.cycles.samples = spp
                for mat in one.data.materials:
                    S.route(mat, what)
                    t = mat.node_tree.nodes["TARGET"]
                    t.image = images[what]
                    mat.node_tree.nodes.active = t
                select([one])
                bpy.ops.object.bake(type=kind, use_clear=first, normal_space="TANGENT") if kind == "NORMAL" else bpy.ops.object.bake(type=kind, use_clear=first)
                say("cuit", key, tier, what)
            first = False
            bpy.data.objects.remove(one)
        for what, im in images.items():
            im.filepath_raw = str(out / f"{kit.name}_{key}_{what}.png")
            im.file_format = "PNG"
            im.save()
    export(kit, out)


def export(kit, out):
    """Un maillage par pièce, jeu d'états et matière ; pivots et repères à côté."""
    groups = {}
    for o in kit.items:
        mat = o["skin"] if o["skin"] in S.CLEAR else ("leaf" if o["kind"] == "leaf" else "skin") + o.get("sheet", "A")
        groups.setdefault((o["part"], o["tiers"], mat), []).append(o)
    keep = []
    for (part, tiers, mat), obs in groups.items():
        for o in obs:
            o.data.materials.clear()
            if not o.data.uv_layers:
                o.data.uv_layers.new(name="UVMap")
            for a in [a.name for a in o.data.attributes if a.name == "rib"]:
                o.data.attributes.remove(o.data.attributes[a])
        select(obs)
        if len(obs) > 1:
            bpy.ops.object.join()
        ob = obs[0]
        p = Vector(G2B(np.array(kit.pivots[part])))
        ob.data.transform(Matrix.Translation(-p))
        ob.matrix_world = Matrix.Translation(p)
        m = bpy.data.materials.get("X_" + mat) or bpy.data.materials.new("X_" + mat)
        ob.data.materials.append(m)
        ob.name = ob.data.name = f"{part}__{tiers}__{mat}"
        keep.append(ob)
    select(keep)
    path = RAW / "bake" / f"{kit.name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_yup=True, export_apply=True, export_vertex_color="NONE", export_animations=False)
    json.dump({"pivots": kit.pivots, "marks": kit.marks}, open(RAW / "bake" / f"{kit.name}.json", "w"), indent=1)
    tris = {}
    for ob in keep:
        t = ob.name.split("__")[1]
        tris[t] = tris.get(t, 0) + sum(p.loop_total - 2 for p in ob.data.polygons)
    say("export", path.name, path.stat().st_size // 1024, "Ko, triangles par jeu d'états", tris)


def main():
    words, opt = args()
    mod = importlib.import_module("arms_" + words[0])
    kit = Kit(words[0])
    if hasattr(mod, "CLEAR"):
        S.CLEAR.update(mod.CLEAR)
    mod.build(kit)
    kit.humble()
    say("modèle :", len(kit.items), "objets,", sum(sum(p.loop_total - 2 for p in o.data.polygons) for o in kit.items), "triangles")
    use_gpu()
    {"look": lambda: look(kit, mod, opt), "bake": lambda: bake(kit, opt)}[words[1]]()


if __name__ == "__main__":
    main()
