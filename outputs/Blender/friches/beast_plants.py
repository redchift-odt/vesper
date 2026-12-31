"""Plantes qui poussent sur les créatures : modèles scannés CC0 allégés et rameau fleuri composé.

    blender -b --factory-startup -P beast_plants.py

Écrit models/beasts/plants.glb (un maillage par plante, origine au pied, +Y vers le haut ; couleur R = souplesse)
et tex/beasts/p_<nom>.webp (couleur + découpe). Le rameau fleuri est modélisé ici puis photographié en carte.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beast_kit import *

TEX = GAME / "tex" / "beasts"
TEX.mkdir(parents=True, exist_ok=True)
ITEMS = [                   # nom, modèle, objet, triangles, taille finale (m, hauteur ou étendue)
    ("fern_a", "fern_02", "fern_02_b", 1500, 0.62), ("fern_b", "fern_02", "fern_02_a", 700, 0.42),
    ("bush_a", "shrub_02", "shrub_02_a", 4200, 1.55), ("bush_b", "shrub_02", "shrub_02_c", 3600, 1.05),
    ("sorrel_a", "shrub_sorrel_01", "shrub_sorrel_01_d", 800, 0.34), ("sorrel_b", "shrub_sorrel_01", "shrub_sorrel_01_e", 500, 0.26),
    ("star_a", "flower_empodium", "flower_empodium_c_LOD0", 760, 0.42), ("star_b", "flower_empodium", "flower_empodium_a_LOD0", 620, 0.36),
    ("herb_a", "shrub_03", "shrub_03_a", 1300, 0.50),
]


def save_rgba(rgb, a, name, px=None):
    h, w = a.shape
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.alpha_mode = "STRAIGHT"
    im.pixels.foreach_set(np.dstack([rgb, a]).astype(F).ravel())
    if px:
        im.scale(px, px)
    im.filepath_raw = str(TEX / f"p_{name}.webp")
    im.file_format = "WEBP"
    im.save(quality=88)
    log(name, (TEX / f"p_{name}.webp").stat().st_size // 1024, "ko")


def bleed(rgb, a):
    """Spreads the colours under the transparent texels, for clean mipmaps."""
    w = (a > 0.5).astype(F)
    out = rgb * w[..., None]
    for r in (1, 2, 4, 8, 16, 32, 64):
        acc, aw = out.copy(), w.copy()
        for d in ((r, 0), (-r, 0), (0, r), (0, -r)):
            acc += np.roll(out, d, (0, 1))
            aw += np.roll(w, d, (0, 1))
        new = acc / np.maximum(aw, 1e-5)[..., None]
        m = w < 0.5
        out[m] = new[m] * (aw[m] > 0)[..., None]
        w = np.maximum(w, (aw > 0).astype(F))
    return out


def pixels(path):
    im = bpy.data.images.load(str(path))
    p = np.empty(len(im.pixels), F)
    im.pixels.foreach_get(p)
    return p.reshape(im.size[1], im.size[0], 4)


done = set()
obs = []
sc = reset()
for name, model, obj, tris, size in ITEMS:
    folder = CC0 / "models" / f"{model}_1k"
    if model not in done:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(folder / f"{model}.gltf"))
        for o in set(bpy.data.objects) - before:
            o["scan"] = model
        done.add(model)
        t = folder / "textures"
        rgb = pixels(t / f"{model}_diff_1k.jpg")[..., :3]
        alpha = t / f"{model}_alpha_1k.jpg"
        a = pixels(alpha)[..., 0] if alpha.exists() else np.ones(rgb.shape[:2], F)
        save_rgba(bleed(rgb, a), a, model.replace("_01", "").replace("_0", ""), 768)
    src = bpy.data.objects[obj]
    ob = bpy.data.objects.new(name, src.data.copy())
    sc.collection.objects.link(ob)
    ob.matrix_world = src.matrix_world.copy()
    select(ob)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    ob.location = (0, 0, 0)
    n = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if n > tris:
        d = ob.modifiers.new("d", "DECIMATE")
        d.ratio = tris / n
        bpy.ops.object.modifier_apply(modifier="d")
    v = verts_of(ob)
    lo, hi = v.min(0), v.max(0)
    foot = v[v[:, 1] < lo[1] + 0.06 * (hi[1] - lo[1])].mean(0)
    s = size / max((hi - lo).max(), 1e-3)
    v = (v - (foot[0], lo[1], foot[2])) * s
    ob.data.vertices.foreach_set("co", to_b(v).ravel())
    ob.data.materials.clear()
    for a in list(ob.data.color_attributes):
        ob.data.color_attributes.remove(a)
    reach = np.linalg.norm(v, axis=1)
    vcol(ob, np.stack([np.clip(reach / reach.max(), 0, 1)**1.5, np.ones(len(v)), np.zeros(len(v)), np.ones(len(v))], 1))
    log(name, len(ob.data.polygons), "faces", (hi - lo).round(2))
    obs.append(ob)

# ------------------------------------------------------------------ blossom sprig, photographed flat
keep = set(o.name for o in obs)
for o in list(bpy.data.objects):
    if o.name not in keep:
        bpy.data.objects.remove(o)
rng = np.random.default_rng(12)


def flat(name, color, color2=None, tex=None, alpha=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.8
    b.inputs["Specular IOR Level"].default_value = 0.1
    b.inputs["Base Color"].default_value = (*color, 1)
    if color2:
        uv = t.nodes.new("ShaderNodeUVMap")
        sep = t.nodes.new("ShaderNodeSeparateXYZ")
        mix = t.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        t.links.new(uv.outputs[0], sep.inputs[0])
        t.links.new(sep.outputs[1], mix.inputs[0])
        mix.inputs[6].default_value = (*color, 1)
        mix.inputs[7].default_value = (*color2, 1)
        t.links.new(mix.outputs[2], b.inputs["Base Color"])
    if tex:
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = image(tex)
        t.links.new(n.outputs[0], b.inputs["Base Color"])
        q = t.nodes.new("ShaderNodeTexImage")
        q.image = image(alpha, True)
        t.links.new(q.outputs[0], b.inputs["Alpha"])
    return m


petal_m = flat("petal", (0.62, 0.30, 0.27), (0.80, 0.74, 0.70))
stamen_m = flat("stamen", (0.62, 0.46, 0.14))
twig_m = flat("twig", (0.085, 0.060, 0.042))
bud_m = flat("bud", (0.40, 0.13, 0.12))
leaf_scan = scan("LeafSet024")
leaf_m = flat("leaf", (1, 1, 1), tex=leaf_scan["color"], alpha=leaf_scan["alpha"])


def mesh_obj(name, verts, faces, mat, uvs=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(p) for p in verts], [], faces)
    if uvs is not None:
        l = me.uv_layers.new()
        for i, lp in enumerate(me.loops):
            l.data[i].uv = uvs[lp.vertex_index]
    me.materials.append(mat)
    me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    return o


def petal(c, ang, tilt, size, z):
    vs, uv, fs = [], [], []
    for i in range(9):
        t = i / 8
        w = 0.62 * np.sin(np.pi * min(1, t**0.75 * 0.97 + 0.02))**0.8 * (1 - 0.12 * (t > 0.95))
        for j in range(5):
            u = j / 4 * 2 - 1
            r = t * size * (1 - 0.10 * (1 - abs(u)) * (t > 0.9))
            x, y = r, u * w * size * 0.62
            h = 0.35 * size * t * t * np.sin(tilt) + 0.10 * size * u * u
            vs.append((c[0] + np.cos(ang) * x - np.sin(ang) * y, c[1] + np.sin(ang) * x + np.cos(ang) * y, z + h))
            uv.append((u * 0.5 + 0.5, t**0.7))
    for i in range(8):
        for j in range(4):
            a = i * 5 + j
            fs.append((a, a + 1, a + 6, a + 5))
    mesh_obj("petal", vs, fs, petal_m, uv)


def ball(c, r, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=c, segments=12, ring_count=8)
    bpy.context.object.data.materials.append(mat)
    bpy.ops.object.shade_smooth()


stem = spline([(0.5, 0.0, 0), (0.47, 0.25, 0.01), (0.53, 0.5, 0.02), (0.50, 0.78, 0.02)], 40)
side_twigs = [spline([(0.48, 0.28, 0), (0.33, 0.40, 0.02), (0.24, 0.50, 0.02)], 16), spline([(0.525, 0.45, 0), (0.66, 0.54, 0.02), (0.78, 0.62, 0.02)], 16)]
for pts, r in [(stem, 0.013)] + [(q, 0.008) for q in side_twigs]:
    t = tube_mesh([(p[0], p[1], p[2]) for p in pts], [r, r * 0.5], 8, len(pts))
    mesh_obj("twig", t.v, [tuple(f) for f in t.f], twig_m)
spots = [(0.50, 0.80, 0.115), (0.40, 0.70, 0.105), (0.62, 0.74, 0.11), (0.24, 0.52, 0.11), (0.33, 0.58, 0.09), (0.78, 0.64, 0.115), (0.68, 0.55, 0.095), (0.52, 0.60, 0.10), (0.46, 0.44, 0.085), (0.18, 0.42, 0.075), (0.86, 0.54, 0.075)]
for k, (x, y, s) in enumerate(spots):
    a0, z = rng.random() * 6.28, 0.05 + 0.012 * k
    for p in range(5):
        petal((x, y), a0 + p * 2 * np.pi / 5 + rng.normal(0, 0.06), rng.uniform(0.3, 1.1), s * rng.uniform(0.92, 1.06), z + 0.004 * (p % 2))
    for p in range(11):
        a, d = rng.random() * 6.28, s * rng.uniform(0.08, 0.32)
        ball((x + np.cos(a) * d, y + np.sin(a) * d, z + 0.04), s * 0.035, stamen_m)
for x, y in ((0.13, 0.55), (0.88, 0.68), (0.57, 0.92), (0.41, 0.86), (0.30, 0.34)):
    ball((x, y, 0.05), 0.026, bud_m)
# leaves: cells of a scanned atlas (3 x 3)
for k, (x, y, a, s) in enumerate([(0.40, 0.30, 2.5, 0.20), (0.60, 0.34, 0.7, 0.21), (0.30, 0.64, 2.2, 0.19), (0.74, 0.76, 1.0, 0.19), (0.62, 0.90, 1.2, 0.17), (0.15, 0.62, 2.6, 0.17), (0.90, 0.48, 0.1, 0.18), (0.42, 0.93, 1.9, 0.16)]):
    i, j = k % 3, (k // 3) % 3
    vs = [(-0.5, 0), (0.5, 0), (0.5, 1), (-0.5, 1)]
    c, d = np.cos(a - np.pi / 2), np.sin(a - np.pi / 2)
    pts = [(x + (p[0] * c - p[1] * d) * s, y + (p[0] * d + p[1] * c) * s, 0.012 + 0.002 * k) for p in vs]
    mesh_obj("leaf", pts, [(0, 1, 2, 3)], leaf_m, [((i + 0.02 + 0.96 * (p[0] + 0.5)) / 3, (j + 0.01 + 0.98 * p[1]) / 3) for p in vs])
for o in obs:
    o.hide_render = True
cam = bpy.data.objects.new("cam2", bpy.data.cameras.new("cam2"))
sc.collection.objects.link(cam)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 1.0
cam.location = (0.5, 0.5, 3)
sc.camera = cam
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
w = sc.world.node_tree.nodes["Background"]
w.inputs[0].default_value = (1, 1, 1, 1)
w.inputs[1].default_value = 0.92
sc.cycles.samples = 64
sc.render.resolution_x = sc.render.resolution_y = 768
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
raw = WORK / "sprig.png"
WORK.mkdir(parents=True, exist_ok=True)
sc.render.filepath = str(raw)
bpy.ops.render.render(write_still=True)
p = pixels(raw)
save_rgba(bleed(p[..., :3], p[..., 3]), p[..., 3], "sprig")

arm = Rig()
arm.add("root", (0, 0, 0))
out = GAME / "models" / "beasts" / "plants.glb"
select(*obs)
bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", use_selection=True, export_yup=True, export_materials="NONE",
                          export_normals=True, export_texcoords=True, export_vertex_color="ACTIVE", export_animations=False)
log(out, "%.2f Mo" % (out.stat().st_size / 1e6))
