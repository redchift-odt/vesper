"""Outils communs de préparation des plantes des Friches (à importer depuis un script Blender).

Lit les scans CC0 de work/cc0/ comme de simples tableaux numpy, les simplifie, rend des atlas de rameaux
et exporte des maillages légers. Les rendus intermédiaires vont dans work/cc0/bake/ ; pack_plants.py les
assemble ensuite en textures de jeu.
"""
import json
import math
import os
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
CC0 = ROOT / "work" / "cc0"
BAKE = CC0 / "bake"
GAME = Path(os.environ.get("FRICHES_OUT") or ROOT / "outputs" / "VesperGodot" / "friches")      # elsewhere for a trial
MODELS = GAME / "models" / "plants"
BAKE.mkdir(parents=True, exist_ok=True)
MODELS.mkdir(parents=True, exist_ok=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Soup:
    """Welded triangles with a UV per corner and a material index per triangle."""

    def __init__(self, v, t, uv, mat=None):
        self.v, self.t, self.uv = v, t, uv
        self.mat = np.zeros(len(t), np.int32) if mat is None else mat

    def pick(self, mask):
        t = self.t[mask]
        used, inv = np.unique(t, return_inverse=True)
        return Soup(self.v[used], inv.reshape(-1, 3), self.uv[mask], self.mat[mask])

    def moved(self, matrix, offset=(0, 0, 0)):
        return Soup(self.v @ np.asarray(matrix, np.float64).T + np.asarray(offset), self.t, self.uv, self.mat)

    def centers(self):
        return self.v[self.t].mean(1)

    def areas(self):
        a, b, c = (self.v[self.t[:, i]] for i in range(3))
        return np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2


def join(soups):
    v, t, uv, mat, n = [], [], [], [], 0
    for s in soups:
        v.append(s.v)
        t.append(s.t + n)
        uv.append(s.uv)
        mat.append(s.mat)
        n += len(s.v)
    return Soup(np.concatenate(v), np.concatenate(t), np.concatenate(uv), np.concatenate(mat))


def soup_of(mesh, matrix=None, weld=True):
    mesh.calc_loop_triangles()
    n, T = len(mesh.vertices), len(mesh.loop_triangles)
    v = np.empty(n * 3, np.float32)
    mesh.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3).astype(np.float64)
    if matrix is not None:
        m = np.array(matrix)
        v = v @ m[:3, :3].T + m[:3, 3]
    t = np.empty(T * 3, np.int32)
    mesh.loop_triangles.foreach_get("vertices", t)
    loops = np.empty(T * 3, np.int32)
    mesh.loop_triangles.foreach_get("loops", loops)
    mat = np.empty(T, np.int32)
    mesh.loop_triangles.foreach_get("material_index", mat)
    uv = np.zeros((T * 3, 2))
    if mesh.uv_layers.active:
        data = np.empty(len(mesh.loops) * 2, np.float32)
        mesh.uv_layers.active.data.foreach_get("uv", data)
        uv = data.reshape(-1, 2)[loops]
    t = t.reshape(-1, 3)
    if weld:
        size = np.ptp(v, axis=0).max()
        _, first, inv = np.unique(np.round(v / size * 200000).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        v, t = v[first], inv.reshape(-1)[t]
        ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
        return Soup(v, t[ok], uv.reshape(-1, 3, 2)[ok], mat[ok])
    return Soup(v, t, uv.reshape(-1, 3, 2), mat)


def load(name, res="1k"):
    """{object name: (Soup, [material names])} of a Poly Haven model (kept as numpy arrays after the first read)."""
    cache = BAKE / f"{name}.npz"
    if cache.exists():
        d = np.load(cache)
        info = json.loads(str(d["info"]))
        return {o: (Soup(d[f"v{i}"], d[f"t{i}"], d[f"u{i}"], d[f"m{i}"]), mats) for i, (o, mats) in enumerate(info)}
    reset()
    bpy.ops.import_scene.gltf(filepath=str(CC0 / "models" / f"{name}_{res}" / f"{name}.gltf"))
    out = {o.name: (soup_of(o.data, o.matrix_world), [m.name for m in o.data.materials])
           for o in bpy.context.scene.objects if o.type == "MESH"}
    data = {"info": json.dumps([(o, mats) for o, (_, mats) in out.items()])}
    for i, (s, _) in enumerate(out.values()):
        data.update({f"v{i}": s.v, f"t{i}": s.t, f"u{i}": s.uv.astype(np.float32), f"m{i}": s.mat})
    np.savez(cache, **data)
    return out


def image_of(name, key, kind="diff", res="1k"):
    path = CC0 / "models" / f"{name}_{res}" / "textures" / f"{key}_{kind}_{res}.jpg"
    return path if path.exists() else None


def images_of(name, key):
    return tuple(image_of(name, key, kind) for kind in ("diff", "nor_gl", "alpha"))


def components(soup):
    """Label of the connected piece each triangle belongs to (0..n-1)."""
    label = np.arange(len(soup.v))
    while True:
        low = label[soup.t].min(1)
        new = label.copy()
        np.minimum.at(new, soup.t.ravel(), np.repeat(low, 3))
        new = new[new]
        if (new == label).all():
            break
        label = new
    return np.unique(label[soup.t[:, 0]], return_inverse=True)[1]


def piece_stats(soup, label):
    n = label.max() + 1
    area, c = soup.areas(), soup.centers()
    total = np.bincount(label, area, n)
    center = np.stack([np.bincount(label, area * c[:, i], n) for i in range(3)], 1) / np.maximum(total, 1e-12)[:, None]
    lo, hi = np.full((n, 3), 1e9), np.full((n, 3), -1e9)
    np.minimum.at(lo, label, c)
    np.maximum.at(hi, label, c)
    return center, total, np.linalg.norm(hi - lo, axis=1)


def kmeans(p, k, w=None, rounds=10, seed=1):
    r = np.random.default_rng(seed)
    w = np.ones(len(p)) if w is None else w
    k = min(k, len(p))
    c = p[r.choice(len(p), k, replace=False, p=w / w.sum())]
    for _ in range(rounds):
        own = nearest(p, c)[0]
        total = np.bincount(own, w, k)
        moved = np.stack([np.bincount(own, w * p[:, i], k) for i in range(p.shape[1])], 1)
        c = np.where(total[:, None] > 0, moved / np.maximum(total, 1e-12)[:, None], c)
    own = nearest(p, c)[0]
    keep, own = np.unique(own, return_inverse=True)
    return c[keep], own


def nearest(p, c, block=4096):
    idx, dist = np.empty(len(p), np.int64), np.empty(len(p))
    for i in range(0, len(p), block):
        d = ((p[i:i + block, None] - c[None]) ** 2).sum(2)
        idx[i:i + block] = d.argmin(1)
        dist[i:i + block] = np.sqrt(d.min(1))
    return idx, dist


def make_mesh(name, soup, smooth=True, normals=None, colors=None, uv2=None, mats=1):
    me = bpy.data.meshes.new(name)
    me.from_pydata(soup.v.tolist(), [], soup.t.tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", soup.uv.astype(np.float32).ravel())
    if uv2 is not None:
        me.uv_layers.new(name="UV2").data.foreach_set("uv", uv2.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.full(len(soup.t), smooth))
    me.polygons.foreach_set("material_index", soup.mat.astype(np.int32))
    if colors is not None:      # one RGBA per corner
        a = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        a.data.foreach_set("color", colors.astype(np.float32).ravel())
        me.color_attributes.active_color = a
    for i in range(mats):
        me.materials.append(bpy.data.materials.get(f"slot{i}") or bpy.data.materials.new(f"slot{i}"))
    if normals is not None:     # one normal per corner
        me.normals_split_custom_set(norm(normals.reshape(-1, 3)).tolist())
    me.validate()
    return me


def add_object(name, mesh):
    o = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(o)
    return o


def merged(soup, grid):
    """Snap vertices to a grid: a rough first pass for scans that the collapse cannot simplify alone."""
    _, first, inv = np.unique(np.round(soup.v / grid).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    t = inv.reshape(-1)[soup.t]
    ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    _, once = np.unique(np.sort(t, 1), axis=0, return_index=True)
    ok &= np.isin(np.arange(len(t)), once)
    return Soup(soup.v[first], t[ok], soup.uv[ok], soup.mat[ok])


def decimate(soup, target):
    out = collapse(soup, target)
    grid = np.ptp(soup.v, axis=0).max() / 900
    while len(out.t) > 1.25 * target:
        out = collapse(merged(soup, grid), target)
        grid *= 1.5
    return out


def collapse(soup, target):
    if len(soup.t) <= target:
        return soup
    me = make_mesh("tmp", soup, mats=int(soup.mat.max()) + 1)
    o = add_object("tmp", me)
    m = o.modifiers.new("d", "DECIMATE")
    m.ratio = target / len(soup.t)
    out = soup_of(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(), weld=False)
    bpy.data.objects.remove(o)
    return out


def smooth_normals(soup):
    a, b, c = (soup.v[soup.t[:, i]] for i in range(3))
    f = np.cross(b - a, c - a)
    n = np.zeros_like(soup.v)
    for i in range(3):
        np.add.at(n, soup.t[:, i], f)
    return norm(n)[soup.t]


def export(objects, name, folder=None):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objects:
        o.select_set(True)
    path = (folder or MODELS) / f"{name}.glb"
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_tangents=True,
                              export_materials="PLACEHOLDER", export_vertex_color="ACTIVE",
                              export_active_vertex_color_when_no_material=True, export_animations=False, export_skins=False)
    print("EXPORT", path.name, path.stat().st_size // 1024, "Ko",
          {o.name: len(o.data.polygons) for o in objects}, flush=True)


# ------------------------------------------------------------------ atlas rendering

def flat_material(name, kind, diff, normal=None, alpha=None, reach=0.2):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = False
    t = m.node_tree
    t.nodes.clear()
    out = t.nodes.new("ShaderNodeOutputMaterial")
    e = t.nodes.new("ShaderNodeEmission")
    if alpha:
        i = t.nodes.new("ShaderNodeTexImage")
        i.image = bpy.data.images.load(str(alpha), check_existing=True)
        i.image.colorspace_settings.name = "Non-Color"
        clear = t.nodes.new("ShaderNodeBsdfTransparent")
        mix = t.nodes.new("ShaderNodeMixShader")
        t.links.new(i.outputs[0], mix.inputs[0])
        t.links.new(clear.outputs[0], mix.inputs[1])
        t.links.new(e.outputs[0], mix.inputs[2])
        t.links.new(mix.outputs[0], out.inputs[0])
    else:
        t.links.new(e.outputs[0], out.inputs[0])
    if kind == "color":
        i = t.nodes.new("ShaderNodeTexImage")
        i.image = bpy.data.images.load(str(diff), check_existing=True)
        t.links.new(i.outputs[0], e.inputs[0])
    elif kind == "ao":
        i = t.nodes.new("ShaderNodeAmbientOcclusion")
        i.inputs["Distance"].default_value = reach
        i.samples = 4
        t.links.new(i.outputs["AO"], e.inputs[0])
    else:
        if normal:
            i = t.nodes.new("ShaderNodeTexImage")
            i.image = bpy.data.images.load(str(normal), check_existing=True)
            i.image.colorspace_settings.name = "Non-Color"
            g = t.nodes.new("ShaderNodeNormalMap")
            t.links.new(i.outputs[0], g.inputs["Color"])
        else:
            g = t.nodes.new("ShaderNodeNewGeometry")
        a = t.nodes.new("ShaderNodeVectorMath")
        a.operation = "MULTIPLY_ADD"
        a.inputs[1].default_value = (0.5, 0.5, 0.5)
        a.inputs[2].default_value = (0.5, 0.5, 0.5)
        t.links.new(g.outputs["Normal"], a.inputs[0])
        t.links.new(a.outputs[0], e.inputs[0])
    return m


def bake(name, cells, cols, rows, px, textures, reach=0.2):
    """Render soups laid out on a cols x rows board (each cell spans -1..1, camera above) as colour, normal and AO.

    textures: one (diffuse, normal, alpha or None) triple per material index of the soups.
    """
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    parts = []
    for i, s in enumerate(cells):
        x, y = i % cols, rows - 1 - i // cols
        parts.append(s.moved(np.eye(3) * 0.5, (x + 0.5, y + 0.5, 0)))
    board = join(parts)
    mesh = make_mesh("board", board, mats=len(textures))
    add_object("board", mesh)
    s = bpy.context.scene
    cam = bpy.data.cameras.new("c")
    cam.type = "ORTHO"
    cam.sensor_fit = "HORIZONTAL"
    cam.ortho_scale = cols
    cam.clip_end = 100
    o = add_object("c", cam)
    o.location = (cols / 2, rows / 2, 20)
    s.camera = o
    s.render.engine = "CYCLES"
    s.cycles.use_denoising = False
    s.cycles.max_bounces = 0
    s.cycles.transparent_max_bounces = 64
    s.render.film_transparent = True
    s.render.resolution_x, s.render.resolution_y = cols * px, rows * px
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.dither_intensity = 0
    s.world = bpy.data.worlds.new("w")
    for kind in ("color", "normal", "ao"):
        for i, (diff, nor, alpha) in enumerate(textures):
            mesh.materials[i] = flat_material(f"{kind}{i}", kind, diff, nor, alpha, reach)
        s.cycles.samples = 12 if kind == "ao" else 20
        s.view_settings.view_transform = "Raw" if kind != "color" else "Standard"
        s.render.filepath = str(BAKE / f"{name}_{kind}.png")
        bpy.ops.render.render(write_still=True)
    print("BAKE", name, flush=True)


# ------------------------------------------------------------------ foliage cards

def card(center, up, side, normal, w, h, uv, bend=0.0, rows=2, flip=False):
    """A strip of quads: (rows+1)*2 vertices, uv = (u0, v0, u1, v1) with v0 at the base."""
    v, tex = [], []
    for j in range(rows + 1):
        t = j / rows
        for k in (0, 1):
            v.append(center + side * (k - 0.5) * w + up * (t - 0.5) * h - normal * bend * h * (t - 0.35) ** 2)
            u = uv[0] + (uv[2] - uv[0]) * ((1 - k) if flip else k)
            tex.append((u, uv[1] + (uv[3] - uv[1]) * t))
    t = []
    for j in range(rows):
        a = j * 2
        t += [(a, a + 1, a + 2), (a + 1, a + 3, a + 2)]
    return np.array(v), np.array(t), np.array(tex)


def cell_uv(i, cols, rows, inset=0.004):
    x, y = i % cols, rows - 1 - i // cols
    return (x / cols + inset / cols, y / rows + inset / rows, (x + 1) / cols - inset / cols, (y + 1) / rows - inset / rows)


def save_json(name, data):
    (MODELS / f"{name}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")
