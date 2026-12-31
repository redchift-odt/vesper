"""Mains gantées de la vue subjective des Friches (friches/models/player/hands.glb).

    blender -b --python-exit-code 1 -P outputs/Blender/friches/hands.py

Main GAUCHE, paume vers le bas, doigts vers -Z, pouce vers +X (repère de Godot) ; la droite est son
miroir dans viewmodel.gd. Deux poses : Grip (serre une barre de 3 cm) et Open (paume ouverte).
La chair du gant est un champ de distance (phalanges fondues) extrait en maillage, l'occlusion est
cuite dans la couleur de sommet, comme sur les modèles FieldN.
"""
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT = Path(__file__).resolve().parents[2] / "VesperGodot" / "friches" / "models" / "player" / "hands.glb"
SCALE = 1.95          # mètres réels -> unités des modèles FieldN
STEP = 0.0016
rng = np.random.default_rng(7)


def round_cone(p, a, b, r1, r2):
    a, b = np.array(a, float), np.array(b, float)
    ba = b - a
    l2 = ba @ ba
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pa = p - a
    y = pa @ ba
    z = y - l2
    x2 = ((pa * l2 - y[..., None] * ba) ** 2).sum(-1)
    y2 = y * y * l2
    z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    d = (np.sqrt(x2 * a2 * il2) + y * rr) * il2 - r1
    c1 = np.sign(z) * a2 * z2 > k
    c2 = np.sign(y) * a2 * y2 < k
    d = np.where(c2, np.sqrt(x2 + y2) * il2 - r1, d)
    return np.where(c1, np.sqrt(x2 + z2) * il2 - r2, d)


def smin(a, b, k):
    h = np.clip(k - np.abs(a - b), 0.0, None) / k
    return np.minimum(a, b) - h * h * k * 0.25


FINGERS = {
    # base, longueurs, écart (rad), rayon
    "index": ((0.0275, 0.003, -0.091), (0.045, 0.027, 0.021), 0.07, 0.0113),
    "middle": ((0.0065, 0.0055, -0.095), (0.050, 0.031, 0.022), 0.01, 0.0115),
    "ring": ((-0.0145, 0.0035, -0.090), (0.046, 0.029, 0.021), -0.06, 0.0111),
    "pinky": ((-0.0335, -0.001, -0.080), (0.036, 0.021, 0.019), -0.15, 0.0100),
}
POSES = {
    "Grip": {
        "index": (46, 76, 44), "middle": (50, 78, 46), "ring": (54, 78, 46), "pinky": (58, 78, 44), "spread": 0.3,
        "thumb": [(0.041, -0.017, -0.050), (0.038, -0.042, -0.072), (0.022, -0.057, -0.090)],
    },
    "Open": {
        "index": (4, 16, 10), "middle": (6, 14, 9), "ring": (9, 17, 11), "pinky": (12, 21, 12), "spread": 1.35,
        "thumb": [(0.046, -0.013, -0.046), (0.067, -0.017, -0.068), (0.080, -0.021, -0.090)],
    },
}


def joints(pose, name):
    base, lengths, spread, radius = FINGERS[name]
    pts = [np.array(base)]
    total = 0.0
    side = spread * pose["spread"]
    for angle, length in zip(pose[name], lengths):
        total += np.radians(angle)
        d = np.array([np.sin(side) * np.cos(total * 0.5), -np.sin(total), -np.cos(total) * np.cos(side)])
        pts.append(pts[-1] + d / np.linalg.norm(d) * length)
    return pts, radius


def field(p, pose):
    wrist = smin(round_cone(p, (0.013, 0, 0.055), (0.014, 0, -0.004), 0.0215, 0.0190),
                 round_cone(p, (-0.013, 0, 0.055), (-0.013, 0, -0.004), 0.0215, 0.0185), 0.02)
    palm = wrist
    for name in FINGERS:
        base, _, _, r = FINGERS[name]
        root = (base[0] * 0.42, -0.001, -0.010)
        palm = smin(palm, round_cone(p, root, base, 0.0175, r * 1.13), 0.014)
    t = pose["thumb"]
    palm = smin(palm, round_cone(p, (0.014, -0.006, -0.010), t[0], 0.0185, 0.0142), 0.014)
    # Coussinet de la paume, côté petit doigt.
    palm = smin(palm, round_cone(p, (-0.018, -0.008, -0.016), (-0.028, -0.008, -0.055), 0.0135, 0.0125), 0.012)
    body = palm
    tips = None
    for name in FINGERS:
        pts, r = joints(pose, name)
        prox = round_cone(p, pts[0], pts[1], r * 1.08, r * 0.98)
        body = smin(body, prox, 0.007)
        far = smin(round_cone(p, pts[1], pts[2], r * 1.03, r * 0.92), round_cone(p, pts[2], pts[3], r * 0.95, r * 0.83), 0.004)
        # Couture autour de la deuxième phalange.
        finger = smin(far, prox, 0.004)
        axis = (pts[2] - pts[1]) / np.linalg.norm(pts[2] - pts[1])
        s = (p - pts[1]) @ axis - 0.30 * np.linalg.norm(pts[2] - pts[1])
        finger = finger + 0.0011 * np.exp(-(s / 0.0013) ** 2)
        tips = finger if tips is None else np.minimum(tips, finger)
    thumb = smin(round_cone(p, t[0], t[1], 0.0140, 0.0122), round_cone(p, t[1], t[2], 0.0124, 0.0102), 0.004)
    body = smin(body, thumb, 0.009)
    out = smin(body, tips, 0.0022)
    # Ourlet du poignet.
    out = out - 0.0016 * np.exp(-((p[..., 2] - 0.030) / 0.0022) ** 2)
    return out


def surface_nets(pose):
    lo, hi = np.array([-0.075, -0.085, -0.215]), np.array([0.110, 0.045, 0.058])
    n = np.ceil((hi - lo) / STEP).astype(int)
    axes = [lo[i] + STEP * np.arange(n[i]) for i in range(3)]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), -1)
    f = np.concatenate([field(chunk, pose) for chunk in np.array_split(grid, 8, 0)], 0).astype(np.float32)
    inside = f < 0
    corners = np.array([[i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    m = [s - 1 for s in f.shape]
    count = np.zeros(m, int)
    for c in corners:
        count += inside[c[0]:c[0] + m[0], c[1]:c[1] + m[1], c[2]:c[2] + m[2]]
    cells = np.argwhere((count > 0) & (count < 8))
    index = -np.ones(m, int)
    index[tuple(cells.T)] = np.arange(len(cells))
    acc = np.zeros((len(cells), 3))
    hits = np.zeros(len(cells))
    for a in range(8):
        for b in range(a + 1, 8):
            if np.abs(corners[a] - corners[b]).sum() != 1:
                continue
            fa, fb = f[tuple((cells + corners[a]).T)], f[tuple((cells + corners[b]).T)]
            cross = (fa < 0) != (fb < 0)
            t = np.where(cross, fa / np.where(cross, fa - fb, 1), 0)
            acc += np.where(cross[:, None], corners[a] + t[:, None] * (corners[b] - corners[a]), 0)
            hits += cross
    verts = lo + STEP * (cells + acc / hits[:, None])
    faces = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        d = np.zeros(3, int); d[ax] = 1
        du = np.zeros(3, int); du[u] = 1
        dv = np.zeros(3, int); dv[v] = 1
        a = inside[tuple(slice(0, s - d[i]) for i, s in enumerate(f.shape))]
        b = inside[tuple(slice(d[i], None) for i in range(3))]
        for e in np.argwhere(a != b):
            if e[u] == 0 or e[v] == 0 or np.any(e >= m):
                continue
            q = [index[tuple(e - du - dv)], index[tuple(e - dv)], index[tuple(e)], index[tuple(e - du)]]
            if min(q) < 0:
                continue
            faces.append(q if a[tuple(e)] else q[::-1])
    return verts, faces


def make(name, verts, faces, material, smooth=6, ratio=1.0):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(v) for v in verts], [], [tuple(int(i) for i in f) for f in faces])
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    if smooth:
        mod = ob.modifiers.new("s", "SMOOTH")
        mod.iterations = smooth
        mod.factor = 0.5
        bpy.ops.object.modifier_apply(modifier="s")
    if ratio < 1.0:
        mod = ob.modifiers.new("d", "DECIMATE")
        mod.ratio = ratio
        bpy.ops.object.modifier_apply(modifier="d")
    ob.data.materials.append(material)
    for poly in ob.data.polygons:
        poly.use_smooth = True
    ob.select_set(False)
    return ob


def tube(ring, centers, name, material, cap=False):
    """Bande : `ring(i)` donne le profil de chaque tranche."""
    rows = [ring(i) for i in range(len(centers))]
    n = len(rows[0])
    verts = np.concatenate(rows)
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n)]
    return make(name, verts, faces, material, smooth=0)


def sleeve_radius(z, a):
    """Manche : s'évase vers le coude, plis obliques, resserrée sous les sangles."""
    r = np.interp(z, [0.020, 0.040, 0.10, 0.20, 0.34], [0.0365, 0.0385, 0.0425, 0.0505, 0.058])
    fold = 0.0016 * np.sin(z * 210 + 1.5 * np.sin(a + 0.6)) + 0.0013 * np.sin(z * 118 - 2 * a) + 0.0010 * np.sin(3 * a + z * 60)
    r = r + fold * np.clip((z - 0.03) / 0.05, 0.25, 1.5)
    for c in (0.052, 0.112):
        r = r - 0.0022 * np.exp(-((z - c) / 0.007) ** 2)
    return r


def lathe(z0, z1, rows, offset, name, material, sides=44):
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    zs = np.linspace(z0, z1, rows)
    out = []
    for i, z in enumerate(zs):
        lift = offset(i / (rows - 1))
        r = sleeve_radius(z, ang) + lift
        out.append(np.stack([r * 1.06 * np.cos(ang), r * 0.90 * np.sin(ang), np.full(sides, z)], 1))
    return tube(lambda i: out[i], zs, name, material)


def pad(center, axes, size, name, material):
    """Coussinet bombé posé sur le dos de la main."""
    x, y, z = [np.array(v, float) / np.linalg.norm(v) for v in axes]
    verts, faces = [], []
    rows, cols = 9, 18
    for i in range(rows + 1):
        th = np.pi * i / rows
        for j in range(cols):
            ph = 2 * np.pi * j / cols
            q = np.array([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)])
            q = np.sign(q) * np.abs(q) ** 0.75
            verts.append(np.array(center) + x * q[0] * size[0] + y * q[1] * size[1] + z * q[2] * size[2])
    for i in range(rows):
        for j in range(cols):
            faces.append((i * cols + j, i * cols + (j + 1) % cols, (i + 1) * cols + (j + 1) % cols, (i + 1) * cols + j))
    if np.dot(np.cross(x, y), z) < 0:
        faces = [f[::-1] for f in faces]
    return make(name, np.array(verts), faces, material, smooth=0)


def stitches(z, lift, name, material, count=34):
    obs = []
    for j in range(count):
        a = 2 * np.pi * j / count
        r = sleeve_radius(z, a) + lift
        c = np.array([r * 1.06 * np.cos(a), r * 0.90 * np.sin(a), z])
        obs.append(pad(c, ([-np.sin(a), np.cos(a), 0], [np.cos(a), np.sin(a), 0], [0, 0, 1]), (0.0022, 0.0007, 0.0006), name, material))
    return obs


def join(obs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join()
    obs[0].name = name
    obs[0].data.name = name
    return obs[0]


def finish(ob):
    """Échelle, UV en projection, occlusion par lancer de rayons, repère Blender (Z en haut)."""
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3) * SCALE
    me.vertices.foreach_set("co", co.ravel()); me.update()
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    tree = BVHTree.FromPolygons([Vector(v) for v in co], [p.vertices[:] for p in me.polygons])
    dirs = rng.normal(size=(40, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]
    ao = np.ones(n)
    for i, v in enumerate(me.vertices):
        nor = np.array(v.normal)
        d = dirs * np.sign(dirs @ nor)[:, None]
        w = d @ nor
        o = v.co + v.normal * 0.0015
        hit = sum(k * (1.0 - min(1.0, (tree.ray_cast(o, Vector(q), 0.10)[3] or 0.10) / 0.10)) for q, k in zip(d, w))
        ao[i] = 1.0 - hit / w.sum()
    ao = np.clip(ao, 0, 1) ** 1.25
    col = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    col.data.foreach_set("color", np.stack([ao, ao, ao, np.ones(n)], 1).ravel())
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        a = int(np.argmax(np.abs(poly.normal)))
        for li in poly.loop_indices:
            c = co[me.loops[li].vertex_index]
            uv.data[li].uv = (c[(a + 1) % 3] * 2.6, c[(a + 2) % 3] * 2.6)
    # Godot (x, y, z) -> Blender (x, -z, y) : l'export glTF remet Y en haut.
    me.vertices.foreach_set("co", np.stack([co[:, 0], -co[:, 2], co[:, 1]], 1).ravel())
    me.update()
    ob.select_set(False)


def material(name, color, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = 0.0
    return m


bpy.ops.wm.read_factory_settings(use_empty=True)
skin = material("Black calfskin", (0.0273, 0.0231, 0.0222), 0.62)
hide = material("Cordovan leather", (0.1529, 0.0409, 0.0296), 0.62)
twill = material("Twill", (0.066, 0.125, 0.058), 0.5)
canvas = material("Canvas", (0.397, 0.376, 0.258), 0.7)
steel = material("Satin", (0.168, 0.178, 0.188), 0.36)
steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.77

for name, pose in POSES.items():
    v, f = surface_nets(pose)
    parts = [make(name, v, f, skin, smooth=3, ratio=min(1.0, 7500 / (2 * len(f))))]
    for finger in FINGERS:
        pts, r = joints(pose, finger)
        fwd = pts[1] - pts[0]
        fwd = fwd / np.linalg.norm(fwd)
        up = np.cross(np.array([1.0, 0, 0]), fwd)
        up = up if up[1] > 0 else -up
        back = np.array([0, 0, 1.0])
        # Renfort sur l'articulation, à mi-chemin entre le dos de la main et le doigt.
        mid = up + np.array([0, 1.0, 0])
        mid /= np.linalg.norm(mid)
        along = np.cross(mid, np.array([1.0, 0, 0]))
        parts.append(pad(pts[0] + mid * r * 0.98, ([1, 0, 0], mid, along), (r * 0.80, 0.0042, r * 1.05), "pad", hide))
        parts.append(pad(pts[0] + (pts[1] - pts[0]) * 0.60 + up * r * 0.94, ([1, 0, 0], up, fwd), (r * 0.62, 0.0026, r * 0.85), "pad", hide))
    # Trois lignes de couture sur le dos, des doigts vers le poignet.
    tree = BVHTree.FromPolygons([Vector(q) for q in v], f)
    for a, b in ((0.0170, 0.0085), (-0.0040, -0.0010), (-0.0240, -0.0105)):
        for i in range(15):
            t = i / 14
            x, z = a + (b - a) * t, -0.074 + 0.056 * t
            hit = tree.ray_cast(Vector((x, 0.06, z)), Vector((0, -1, 0)))
            if hit[0] is None:
                continue
            nor = np.array(hit[1]) * np.sign(hit[1].y or 1)
            fwd = np.cross(np.array([1.0, 0, 0]), nor)
            parts.append(pad(np.array(hit[0]) + nor * 0.0001, (np.cross(nor, fwd), nor, fwd), (0.0006, 0.0007, 0.0014), "stitch", canvas))
    ob = join(parts, name)
    finish(ob)
    print(name, len(ob.data.polygons), "faces")

parts = [lathe(0.022, 0.34, 64, lambda t: 0.0, "Sleeve", twill)]
parts.append(lathe(0.020, 0.026, 5, lambda t: 0.0016 * np.sin(np.pi * t), "hem", twill))
parts.append(lathe(0.098, 0.126, 9, lambda t: 0.0036 * min(1.0, 5 * t, 5 * (1 - t)) + 0.0006, "band", hide))
for z in (0.1015, 0.1225):
    parts += stitches(z, 0.0046, "stitch", canvas)
for z in (0.046, 0.058):
    parts.append(lathe(z, z + 0.0075, 6, lambda t: 0.0030 * min(1.0, 6 * t, 6 * (1 - t)) + 0.0010, "strap", skin))
parts.append(pad((0.010, sleeve_radius(0.0535, 1.3) * 0.90 + 0.0035, 0.0560), ([1, 0, 0], [0, 1, 0], [0, 0, 1]), (0.0085, 0.0022, 0.0120), "buckle", steel))
ob = join(parts, "Sleeve")
finish(ob)
print("Sleeve", len(ob.data.polygons), "faces")

OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT), export_format="GLB", export_yup=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False)
print("ok", OUT, OUT.stat().st_size // 1024, "Ko")
