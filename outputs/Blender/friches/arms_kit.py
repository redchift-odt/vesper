"""Atelier des armes des Friches : géométrie, matières, cuisson et export (Blender 4.5, sans interface).

Tout est écrit dans le repère de Godot (x à droite, y en haut, canon vers -z), en mètres réels.
Une arme est une liste de pièces (nœuds animés) faites d'objets ; chaque objet porte une recette
(arms_skins.py). Les recettes sont cuites dans deux planches : A (commun + état 0), B (états 1 et 2).
"""
import json
import math
import sys
from contextlib import contextmanager
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CC0 = ROOT / "work" / "cc0"
RAW = ROOT / "work" / "arms"          # fichiers intermédiaires, hors du dépôt
TAU = 2 * math.pi
rng = np.random.default_rng(5)


def G2B(p):
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)


def B2G(p):
    p = np.asarray(p, float)
    return np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def rot(axis, a):
    x, y, z = unit(axis)
    c, s = math.cos(a), math.sin(a)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def across(d, hint=(0, 1, 0)):
    """Deux axes perpendiculaires à d."""
    d = unit(d)
    h = np.asarray(hint, float)
    if abs(d @ unit(h)) > 0.95:
        h = np.array([1.0, 0, 0])
    x = unit(np.cross(h, d))
    return x, np.cross(d, x)


def spline(points, n, closed=False):
    """Catmull-Rom centripète, rééchantillonnée à pas constant."""
    P = np.asarray(points, float)
    if len(P) == 2:
        return P[0] + (P[1] - P[0]) * np.linspace(0, 1, n)[:, None]
    if closed:
        P = np.vstack([P[-1], P, P[0], P[1]])
    else:
        P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-9) ** 0.5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-9) ** 0.5
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-9) ** 0.5
        t = np.linspace(t1, t2, 24, endpoint=False)[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(P[-2][None])
    q = np.vstack(out)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    want = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.stack([np.interp(want, s, q[:, k]) for k in range(q.shape[1])], 1)


def ellipse(w, h, e=2.0, n=28, phase=0.0):
    """Superellipse : e = 2 ovale, 4 et plus : boîte aux coins ronds."""
    a = np.linspace(0, TAU, n, endpoint=False) + phase
    c, s = np.cos(a), np.sin(a)
    return np.stack([np.sign(c) * np.abs(c) ** (2 / e) * w / 2, np.sign(s) * np.abs(s) ** (2 / e) * h / 2], 1)


def flat(w, h, e=2.0, n=28):
    """Section pour un balayage `up=(1, 0, 0)` : w en travers (x), h dans le plan de la courbe."""
    return ellipse(h, w, e, n)


def lobes(r, count=3, depth=0.28, n=15):
    """Section d'un cordage à `count` torons."""
    a = np.linspace(0, TAU, n, endpoint=False)
    q = r * (1 - depth + depth * np.abs(np.cos(a * count / 2)))
    return np.stack([q * np.cos(a), q * np.sin(a)], 1)


def rounded(points, radius=0.003, n=5):
    """Polygone aux coins arrondis ; `points` : (x, y) ou (x, y, rayon)."""
    P = [tuple(p) for p in points]
    out = []
    for i, p in enumerate(P):
        r = p[2] if len(p) > 2 else radius
        c = np.array(p[:2], float)
        a, b = np.array(P[i - 1][:2], float) - c, np.array(P[(i + 1) % len(P)][:2], float) - c
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        ang = math.acos(float(np.clip(a @ b, -1, 1)))
        if r <= 0 or ang > math.pi - 0.02:
            out.append(c)
            continue
        cut = min(r / math.tan(ang / 2), la * 0.49, lb * 0.49)
        p0, p1 = c + a * cut, c + b * cut
        for t in np.linspace(0, 1, n):
            out.append((1 - t) ** 2 * p0 + 2 * t * (1 - t) * c + t * t * p1)
    return np.array(out)


def circle(r, n=24, at=(0, 0)):
    a = np.linspace(0, TAU, n, endpoint=False)
    return np.stack([at[0] + r * np.cos(a), at[1] + r * np.sin(a)], 1)


def gear_outline(r, teeth, depth=0.0016, n=4):
    out = []
    for i in range(teeth):
        a = TAU * i / teeth
        s = TAU / teeth
        for t, q in ((-0.30, r - depth), (-0.16, r), (0.16, r), (0.30, r - depth)):
            out.append(((q) * math.cos(a + s * t), q * math.sin(a + s * t)))
    return np.array(out)


class Kit:
    def __init__(self, name):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.name = name
        self.cur = {"part": "Body", "tiers": "012", "texel": 1.0}
        self.pivots = {"Body": (0.0, 0.0, 0.0)}
        self.marks = {}
        self.touch = []                # (centre, rayon) : zones polies par la main
        self.items = []                # objets
        self.count = 0

    # ------------------------------------------------------------ contexte

    @contextmanager
    def part(self, name, pivot=None, tiers=None, texel=None):
        old = dict(self.cur)
        self.cur["part"] = name
        if pivot is not None:
            self.pivots[name] = tuple(float(x) for x in pivot)
        self.pivots.setdefault(name, (0.0, 0.0, 0.0))
        if tiers is not None:
            self.cur["tiers"] = tiers
        if texel is not None:
            self.cur["texel"] = texel
        yield
        self.cur = old

    def tier(self, tiers, texel=None):
        return self.part(self.cur["part"], None, tiers, texel)

    def mark(self, name, at, look=(0, 0, -1), up=(0, 1, 0)):
        """Repère dans l'espace de l'arme : -Z vers `look`."""
        z = -unit(look)
        x = unit(np.cross(np.asarray(up, float), z))
        self.marks[name] = {"at": [float(v) for v in at], "x": x.tolist(), "y": np.cross(z, x).tolist(), "z": z.tolist()}

    # ------------------------------------------------------------ maillages

    def add(self, skin, verts, faces, smooth=38.0, weld=True, blender=False, uv=None):
        self.count += 1
        me = bpy.data.meshes.new("m%d" % self.count)
        v = np.asarray(verts, float) if blender else G2B(verts)
        me.from_pydata([tuple(p) for p in v], [], [tuple(int(i) for i in f) for f in faces])
        if uv is not None:
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate([np.asarray(q, np.float32) for q in uv]).ravel())
        ob = bpy.data.objects.new("o%03d" % self.count, me)
        bpy.context.collection.objects.link(ob)
        return self.finish(ob, skin, smooth, weld)

    def finish(self, ob, skin, smooth=38.0, weld=True):
        me = ob.data
        if weld:
            bm = bmesh.new()
            bm.from_mesh(me)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-7)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bm.to_mesh(me)
            bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(smooth))
        ob["skin"] = skin
        ob["part"] = self.cur["part"]
        ob["tiers"] = self.cur["tiers"]
        ob["texel"] = self.cur["texel"]
        ob["decals"] = "[]"
        ob["kind"] = "skin"
        self.items.append(ob)
        return ob

    def lathe(self, skin, prof, o=(0, 0, 0), d=(0, 0, -1), sides=36, smooth=38.0, caps=True, squash=(1, 1), hint=(0, 1, 0), arc=None):
        """Révolution : prof = [(position le long de d, rayon)]."""
        x, y = across(d, hint)
        d = unit(d)
        P = [tuple(q) for q in prof]
        if caps and P[0][1] > 1e-6:
            P = [(P[0][0], 0.0)] + P
        if caps and P[-1][1] > 1e-6:
            P = P + [(P[-1][0], 0.0)]
        a = np.linspace(0, TAU, sides, endpoint=False)
        ring = x[None] * (np.cos(a) * squash[0])[:, None] + y[None] * (np.sin(a) * squash[1])[:, None]
        V = np.concatenate([np.asarray(o, float) + d * t + ring * r for t, r in P])
        F, uv = [], []
        # Dépliage : les flancs en bandes, les faces planes en disques.
        s, shift, lone = 0.0, 0.0, None
        for i in range(len(P) - 1):
            (t0, r0), (t1, r1) = P[i], P[i + 1]
            flat = abs(r1 - r0) > 1.6 * abs(t1 - t0)
            if flat != lone:
                shift += 10.0
                lone, s = flat, 0.0
                mean = max(r0, r1)
            ds = math.hypot(t1 - t0, r1 - r0)
            for j in range(sides):
                F.append((i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j))
                a0, a1 = TAU * j / sides, TAU * (j + 1) / sides
                if flat:
                    uv.append([(shift + r * math.cos(q), r * math.sin(q)) for r, q in ((r0, a0), (r0, a1), (r1, a1), (r1, a0))])
                else:
                    uv.append([(shift + a0 * mean, s), (shift + a1 * mean, s), (shift + a1 * mean, s + ds), (shift + a0 * mean, s + ds)])
            s += ds
        ob = self.add(skin, V, F, smooth, uv=uv)
        if not caps and len(P) > 2 and P[0] != P[-1] and skin not in ("lens", "embers", "blown", "frostlight"):
            self.outward(ob, P, o, d)
        return ob

    def outward(self, ob, P, o, d):
        """Une coque ouverte et évasée trompe le calcul des normales : le sens du profil décide."""
        ax, oo = G2B([d])[0], G2B([o])[0]
        P = np.asarray(P, float)
        A, L = P[:-1], P[1:] - P[:-1]
        l2 = np.maximum((L ** 2).sum(1), 1e-14)
        score = 0.0
        for f in ob.data.polygons:
            c = np.array(f.center) - oo
            t = c @ ax
            rad = c - ax * t
            r = np.linalg.norm(rad)
            if r < 1e-7:
                continue
            q = np.array([t, r])
            u = np.clip(((q - A) * L).sum(1) / l2, 0, 1)
            i = np.argmin(np.linalg.norm(A + L * u[:, None] - q, axis=1))
            T = L[i] / math.sqrt(l2[i])
            score += f.area * float((rad / r * T[0] - ax * T[1]) @ np.array(f.normal))
        if score < 0:
            ob.data.flip_normals()

    def tube(self, skin, o, r0, r1, length, d=(0, 0, -1), sides=36, lip=0.0008, back=True):
        """Tube creux : r1 extérieur, r0 intérieur, bords cassés."""
        P = [(0, r0), (0, r1 - lip), (lip, r1), (length - lip, r1), (length, r1 - lip), (length, r0), (length - 0.05 if length > 0.06 else length * 0.4, r0 * 0.98)]
        if not back:
            P = [(0, r1)] + P[2:]
        return self.lathe(skin, P, o, d, sides, caps=False)

    def sweep(self, skin, path, r=0.002, sides=10, prof=None, twist=0.0, caps=True, up=(0, 1, 0), smooth=38.0, closed=False, fixed=False):
        """Balayage : `prof` (M,2) ou (N,M,2) ; r multiplie le profil unité (nombre ou liste)."""
        P = np.asarray(path, float)
        n = len(P)
        if closed:
            T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        else:
            T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        x, y = across(T[0], up)
        X, Y = [x], [y]
        for i in range(1, n):
            if fixed:
                x, y = across(T[i], up)
            else:
                x = X[-1] - T[i] * (X[-1] @ T[i])
                x = unit(x)
                y = np.cross(T[i], x)
            X.append(x)
            Y.append(y)
        X, Y = np.array(X), np.array(Y)
        if closed and not fixed:
            # Referme la torsion accumulée.
            q = X[0] - T[-1] * (X[0] @ T[-1])
            q = unit(q)
            miss = math.atan2(q @ Y[-1], q @ X[-1])
            a = miss * np.arange(n) / n
            X, Y = X * np.cos(a)[:, None] + Y * np.sin(a)[:, None], Y * np.cos(a)[:, None] - X * np.sin(a)[:, None]
        if prof is None:
            prof = circle(1.0, sides)
            scale = np.broadcast_to(np.asarray(r, float), (n,)) if np.ndim(r) == 0 else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r)
        else:
            prof = np.asarray(prof, float)
            scale = np.ones(n) if np.ndim(r) == 0 else np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r)
        if prof.ndim == 2:
            prof = np.broadcast_to(prof, (n, *prof.shape))
        tw = np.linspace(0, twist, n)
        c, s = np.cos(tw)[:, None], np.sin(tw)[:, None]
        u, v = prof[..., 0] * c - prof[..., 1] * s, prof[..., 0] * s + prof[..., 1] * c
        m = prof.shape[1]
        V = (P[:, None] + X[:, None] * (u * scale[:, None])[..., None] + Y[:, None] * (v * scale[:, None])[..., None]).reshape(-1, 3)
        rows = n if closed else n - 1
        F = [(i * m + j, i * m + (j + 1) % m, ((i + 1) % n) * m + (j + 1) % m, ((i + 1) % n) * m + j) for i in range(rows) for j in range(m)]
        ring = prof * scale[:, None, None]
        around = np.linalg.norm(np.roll(ring, -1, 1) - ring, axis=2)
        around = np.concatenate([[0], np.cumsum(around[np.argmax(around.sum(1))])])
        Q = np.vstack([P, P[:1]]) if closed else P
        along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
        # Les longues bandes sont coupées pour bien se ranger.
        piece = max(1, int(np.ceil(along[-1] / 0.16)))
        cut = np.minimum((along[:-1] / along[-1] * piece).astype(int), piece - 1)
        uv = [[(40.0 * cut[i] + around[j], along[i]), (40.0 * cut[i] + around[j + 1], along[i]), (40.0 * cut[i] + around[j + 1], along[i + 1]), (40.0 * cut[i] + around[j], along[i + 1])] for i in range(rows) for j in range(m)]
        if caps and not closed:
            F.append(tuple(range(m))[::-1])
            F.append(tuple((n - 1) * m + j for j in range(m)))
            uv.append([(-9.0 + a, b) for a, b in ring[0][::-1]])
            uv.append([(-5.0 + a, b) for a, b in ring[-1]])
        return self.add(skin, V, F, smooth, uv=uv)

    def loft(self, skin, stations, n=30, m=28, smooth=60.0, up=(0, 1, 0), bump=None, caps=True):
        """Volume doux : stations [(x, y, z), largeur, hauteur, exposant]. bump(t, a, P) déplace la peau."""
        C = np.array([s[0] for s in stations], float)
        path = spline(C, n)
        keys = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
        keys /= keys[-1]
        t = np.linspace(0, 1, n)
        dims = np.array([[s[1], s[2], s[3] if len(s) > 3 else 2.4] for s in stations], float)
        dims = np.stack([_smooth_interp(t, keys, dims[:, k]) for k in range(3)], 1)
        prof = np.stack([ellipse(w, h, e, m) for w, h, e in dims])
        if bump is not None:
            a = np.linspace(0, TAU, m, endpoint=False)
            for i in range(n):
                prof[i] *= (1 + np.array([bump(t[i], q) for q in a]))[:, None]
        return self.sweep(skin, path, 1.0, prof=prof, up=up, smooth=smooth, fixed=True, caps=caps)

    def slab(self, skin, loops, thick, o=(0, 0, 0), u=(0, 0, -1), v=(0, 1, 0), bevel=0.0006, seg=2, smooth=38.0):
        """Tôle ou pièce plate : contour (et trous) dans le plan (u, v), épaisseur centrée sur o."""
        cu = bpy.data.curves.new("slab", "CURVE")
        cu.dimensions = "2D"
        cu.fill_mode = "BOTH"
        bevel = min(bevel, thick * 0.49)
        cu.extrude = max(thick / 2 - bevel, 0.0)
        cu.bevel_depth = bevel
        cu.bevel_resolution = seg - 1
        cu.offset = -bevel
        loops = [loops] if np.ndim(loops[0][0]) == 0 else loops
        for loop in loops:
            sp = cu.splines.new("POLY")
            sp.points.add(len(loop) - 1)
            for q, p in zip(sp.points, loop):
                q.co = (p[0], p[1], 0, 1)
            sp.use_cyclic_u = True
        tmp = bpy.data.objects.new("tmp", cu)
        bpy.context.collection.objects.link(tmp)
        me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(tmp)
        while me.uv_layers:
            me.uv_layers.remove(me.uv_layers[0])
        u, v = unit(u), unit(v)
        w = np.cross(u, v)
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        co = G2B(np.asarray(o, float) + co[:, :1] * u + co[:, 1:2] * v + co[:, 2:] * w)
        me.vertices.foreach_set("co", co.ravel())
        me.update()
        self.count += 1
        ob = bpy.data.objects.new("o%03d" % self.count, me)
        bpy.context.collection.objects.link(ob)
        return self.finish(ob, skin, smooth)

    def box(self, skin, size, o=(0, 0, 0), turn=None, bevel=0.001, seg=2, smooth=38.0):
        """Boîte aux arêtes cassées ; size = (x, y, z)."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        s = np.asarray(size, float)
        for q in bm.verts:
            q.co = Vector((q.co.x * s[0], q.co.y * s[2], q.co.z * s[1]))
        if bevel > 0:
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, s.min() * 0.45), segments=seg, profile=0.5, affect="EDGES")
        me = bpy.data.meshes.new("box")
        bm.to_mesh(me)
        bm.free()
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        p = B2G(co.reshape(-1, 3))
        if turn is not None:
            p = p @ np.asarray(turn, float).T
        me.vertices.foreach_set("co", G2B(p + np.asarray(o, float)).ravel())
        me.update()
        self.count += 1
        ob = bpy.data.objects.new("o%03d" % self.count, me)
        bpy.context.collection.objects.link(ob)
        return self.finish(ob, skin, smooth)

    def ball(self, skin, r, o=(0, 0, 0), squash=(1, 1, 1), n=18):
        a = np.linspace(-math.pi / 2, math.pi / 2, n // 2 + 1)
        ob = self.lathe(skin, [(r * math.sin(q), max(r * math.cos(q), 0)) for q in a], (0, 0, 0), sides=n, caps=False, smooth=80)
        self.move(ob, scale=squash, at=o)
        return ob

    def ring(self, skin, R, r, o=(0, 0, 0), d=(0, 0, -1), sides=28, ring=10, prof=None):
        x, y = across(d)
        a = np.linspace(0, TAU, sides, endpoint=False)
        P = np.asarray(o, float) + R * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y)
        return self.sweep(skin, P, r if prof is None else 1.0, ring, prof=prof, closed=True, up=d, fixed=False)

    def move(self, ob, at=(0, 0, 0), turn=None, scale=(1, 1, 1)):
        me = ob.data
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        p = B2G(co.reshape(-1, 3)) * np.asarray(scale, float)
        if turn is not None:
            p = p @ np.asarray(turn, float).T
        me.vertices.foreach_set("co", G2B(p + np.asarray(at, float)).ravel())
        if np.prod(scale) < 0:
            me.flip_normals()
        me.update()
        return ob

    def cut(self, ob, *cutters):
        for c in cutters:
            m = ob.modifiers.new("b", "BOOLEAN")
            m.operation = "DIFFERENCE"
            m.solver = "EXACT"
            m.object = c
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.modifier_apply(modifier="b")
            self.drop(c)
        ob.data.set_sharp_from_angle(angle=math.radians(35))
        return ob

    def drop(self, ob):
        if ob in self.items:
            self.items.remove(ob)
        bpy.data.objects.remove(ob)

    def warp(self, ob, fn):
        """Déplace les sommets : fn(P (n,3) en repère Godot) -> P."""
        me = ob.data
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        me.vertices.foreach_set("co", G2B(fn(B2G(co.reshape(-1, 3)))).ravel())
        me.update()
        return ob

    # ------------------------------------------------------------ quincaillerie

    def helix(self, skin, support, z0, z1, turns, r, sides=5, seg=18, lift=0.0, wobble=0.0, prof=None):
        """Fil enroulé autour d'un support : support(z) -> (centre xy, demi-largeur, demi-hauteur)."""
        n = int(turns * seg) + 1
        a = np.linspace(0, turns * TAU, n)
        z = np.linspace(z0, z1, n)
        P = []
        for i in range(n):
            (cx, cy), w, h = support(z[i])
            k = r + lift + wobble * math.sin(a[i] * 0.37 + 1.1 * math.sin(a[i] * 0.13))
            P.append((cx + (w + k) * math.cos(a[i]), cy + (h + k) * math.sin(a[i]), z[i]))
        return self.sweep(skin, P, r if prof is None else 1.0, sides, prof=prof, smooth=70)

    def band(self, skin, support, z, width, thick=0.0012, seg=40, bulge=0.3, seed=0):
        """Anneau plat serré autour d'un support (laiton, cuir, corne)."""
        q = np.random.default_rng(seed + 11)
        rows = [(-0.5, -0.0003), (-0.5, thick * 0.55), (-0.40, thick), (0.0, thick * (1 + bulge)), (0.40, thick), (0.5, thick * 0.55), (0.5, -0.0003)]
        ph = q.uniform(0, 6)
        V, F = [], []
        m = len(rows)
        for i in range(seg):
            a = TAU * i / seg
            for dz, up in rows:
                zz = z + dz * width + 0.03 * width * math.sin(a * 2 + ph)
                (cx, cy), w, h = support(zz)
                V.append((cx + (w + up) * math.cos(a), cy + (h + up) * math.sin(a), zz))
        for i in range(seg):
            for j in range(m - 1):
                k = (i + 1) % seg
                F.append((i * m + j, i * m + j + 1, k * m + j + 1, k * m + j))
        return self.add(skin, V, F, 40)

    def screw(self, skin, o, d, r=0.0032, kind="slot", h=0.0016, turn=None):
        d = unit(d)
        o = np.asarray(o, float)
        a = rng.uniform(0, 3) if turn is None else turn
        if kind == "hex":
            ob = self.lathe(skin, [(-0.002, r * 1.12), (0, r * 1.12), (h * 1.5, r * 1.12), (h * 1.8, r * 0.98)], o, d, 6, smooth=20)
            self.spin(ob, o, d, a)
            self.lathe(skin, [(-0.002, r * 1.5), (0.0004, r * 1.5), (0.0006, r * 1.4)], o, d, 18)
            return ob
        if kind == "rivet":
            return self.lathe(skin, [(-0.002, r), (0, r), (h * 0.5, r * 0.92), (h * 0.85, r * 0.65), (h, r * 0.3)], o, d, 14, smooth=60)
        ob = self.lathe(skin, [(-0.002, r), (h * 0.35, r), (h * 0.8, r * 0.82), (h, r * 0.45)], o, d, 18, smooth=50)
        x, y = across(d)
        x, y = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
        R = np.stack([x, y, d], 1)
        self.cut(ob, self.box(skin, (r * 3, r * 0.34, h * 1.1), o + d * h * 1.05, R, 0))
        return ob

    def spin(self, ob, o, d, a):
        R = rot(d, a)
        o = np.asarray(o, float)
        return self.warp(ob, lambda p: (p - o) @ R.T + o)

    def nut(self, skin, o, d, r=0.006, h=0.005, hole=0.45):
        ob = self.lathe(skin, [(0, r * hole), (0, r * 0.94), (h * 0.12, r * 1.1), (h * 0.88, r * 1.1), (h, r * 0.94), (h, r * hole)], o, d, 6, smooth=20, caps=False)
        return self.spin(ob, o, d, rng.uniform(0, 1))

    def coil(self, skin, a, b, R, r, turns, sides=7, seg=16):
        """Ressort de a vers b."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        x, y = across(b - a)
        n = int(turns * seg) + 1
        t = np.linspace(0, 1, n)
        q = t * turns * TAU
        P = a + (b - a) * t[:, None] + R * (np.cos(q)[:, None] * x + np.sin(q)[:, None] * y)
        return self.sweep(skin, P, r, sides, smooth=80)

    def pearls(self, skin, R, r, o=(0, 0, 0), d=(0, 0, -1), count=24, squash=1.0):
        """Rang de perles (perlage d'orfèvre) autour d'un axe."""
        x, y = across(d)
        V, F = [], []
        unit_v, unit_f = _bead(6, 4)
        for i in range(count):
            a = TAU * i / count
            n = math.cos(a) * x + math.sin(a) * y
            t = np.cross(unit(d), n)
            B = np.stack([n * r * squash, t * r, unit(d) * r], 0)
            F += [tuple(q + len(V) for q in f) for f in unit_f]
            V += list(np.asarray(o, float) + n * R + unit_v @ B)
        return self.add(skin, V, F, 80, weld=False)

    def stitches(self, skin, path, step=0.0042, r=0.00055, lift=0.0003, normal=(0, 1, 0), slant=0.0):
        """Points de sellier le long d'un chemin ; `normal` : vecteur ou centre d'éloignement."""
        P = np.asarray(path, float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        n = max(2, int(s[-1] / step))
        at = np.stack([np.interp(np.linspace(0, s[-1], n), s, P[:, k]) for k in range(3)], 1)
        T = np.gradient(at, axis=0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        unit_v, unit_f = _bead(6, 5)
        V, F = [], []
        for q, t in zip(at, T):
            nn = np.asarray(normal(q) if callable(normal) else normal, float)
            nn = unit(nn - t * (nn @ t))
            b = np.cross(t, nn)
            t2 = unit(t + b * slant)
            B = np.stack([np.cross(nn, t2) * r, nn * r * 0.8, t2 * step * 0.36], 0)
            F += [tuple(k + len(V) for k in f) for f in unit_f]
            V += list(q + nn * lift + unit_v @ B)
        return self.add(skin, V, F, 80, weld=False)

    def turk(self, skin, support, z, width, r, bights=5, leads=3, n=150):
        """Bonnet turc : nœud de matelot tressé autour d'un support."""
        t = np.linspace(0, TAU * leads, n, endpoint=False)
        P = []
        for q in t:
            zz = z + width / 2 * math.sin(bights * q / leads)
            (cx, cy), w, h = support(zz)
            k = r * (0.95 + 0.75 * math.cos(2 * bights * q / leads + bights * q))
            P.append((cx + (w + k) * math.cos(q), cy + (h + k) * math.sin(q), zz))
        return self.sweep(skin, P, 1.0, prof=lobes(r, 3, 0.2, 12), twist=TAU * round(n / 8), closed=True, smooth=75)

    def volute(self, skin, o, u, v, R, turns, r, n=60, sides=10, prof=None, back=None):
        """Crosse en spirale dans le plan (u, v) : du bord vers le cœur. `back` : points amont."""
        u, v = unit(u), unit(v)
        a = np.linspace(0, turns * TAU, n)
        q = R * (1 - np.linspace(0, 1, n) ** 0.8 * 0.86)
        P = np.asarray(o, float) + (q * np.cos(a))[:, None] * u + (q * np.sin(a))[:, None] * v
        if back is not None:
            P = np.vstack([spline(np.vstack([back, P[:1]]), 24)[:-1], P])
        k = np.linspace(1.0, 0.35, len(P))
        return self.sweep(skin, P, np.asarray(r) * k if np.ndim(r) == 0 else r, sides, prof=prof, up=np.cross(u, v), smooth=70)

    def leaf(self, skin, base, d, up, length, width, fold=0.25, curl=0.2, n=8):
        """Feuille à deux faces (surface « leaf »), nervure en attribut `rib`."""
        d, up = unit(d), np.asarray(up, float)
        x = unit(np.cross(d, up))
        up = np.cross(x, d)
        V, F, rib = [], [], []
        for i in range(n + 1):
            t = i / n
            w = width / 2 * math.sin(math.pi * min(t * 0.93 + 0.04, 1)) ** 0.8 * (1 - 0.35 * t)
            c = np.asarray(base, float) + d * length * t - up * curl * length * t * t
            for s, k in ((-1, 0.0), (0, 1.0), (1, 0.0)):
                V.append(c + x * s * w + up * abs(s) * w * fold)
                rib.append(k)
        for i in range(n):
            for j in range(2):
                F.append((i * 3 + j, i * 3 + j + 1, i * 3 + j + 4, i * 3 + j + 3))
        ob = self.add(skin, V, F, 80, weld=False)
        at = ob.data.attributes.new("rib", "FLOAT", "POINT")
        at.data.foreach_set("value", rib)
        ob["kind"] = "leaf"
        return ob

    def rope(self, skin, points, r=0.004, n=60, twist_pitch=None, strands=3, closed=False):
        """Cordage toronné."""
        P = spline(points, n, closed)
        length = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
        return self.sweep(skin, P, 1.0, prof=lobes(r, strands), twist=TAU * length / (twist_pitch or r * 9), closed=closed, smooth=70)

    def patch(self, skin, poly, o, x, y, thick=0.0012, rivets=None, r=0.0016, rivet="copper"):
        """Rustine rivetée : `poly` dans le plan (x, y), rivets près des coins."""
        x, y = unit(x), unit(y)
        n = np.cross(x, y)
        q = np.asarray(poly, float)[:, :2]
        self.slab(skin, rounded(poly, n=3), thick, np.asarray(o, float) + n * thick * 0.5, x, y, 0.0004, 2)
        c = q.mean(0)
        for p in (q if rivets is None else np.asarray(rivets, float)):
            p = p if rivets is not None else c + (p - c) * 0.76
            self.screw(rivet, np.asarray(o, float) + x * p[0] + y * p[1] + n * thick, n, r, "rivet")

    def sheet(self, skin, r, a0, a1, z0, z1, o=(0, 0, 0), thick=0.0011, rivet="copper", rows=3):
        """Tôle cintrée rivetée sur un tube : r(z) rayon du support, angles a0..a1, axe z."""
        a = np.linspace(a0, a1, 14)
        zs = np.array([z0, z0 + (z1 - z0) * 0.04, (z0 + z1) / 2, z1 - (z1 - z0) * 0.04, z1])
        V, F = [], []
        for i, q in enumerate(a):
            for j, z in enumerate(zs):
                e = r(z) + (thick if 0 < i < 13 and 0 < j < 4 else -0.0004) + 0.0002 * math.sin(i * 1.7 + j)
                V.append((o[0] + e * math.cos(q), o[1] + e * math.sin(q), o[2] + z))
        for i in range(13):
            for j in range(4):
                F.append((i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5))
        self.add(skin, V, F, 30)
        for q in (a[2], a[-3]):
            for z in np.linspace(z0 + (z1 - z0) * 0.16, z1 - (z1 - z0) * 0.16, rows):
                n = (math.cos(q), math.sin(q), 0)
                self.screw(rivet, np.array(o, float) + np.array(n) * (r(z) + thick) + (0, 0, z), n, 0.0019, "rivet")

    def humble(self):
        """État de récup : ni dorure ni ciselure. Les pièces ornées communes se dédoublent, nues pour l'état 0."""
        plain = {"bronze": "bronze_raw", "brass": "brass_raw", "steel_dark": "steel_worn"}
        keep = lambda q: q["mode"] in ("carve", "enamel") or q["image"] == "cadran"
        for ob in list(self.items):
            deco = json.loads(ob["decals"])
            if "0" not in ob["tiers"] or not deco or all(keep(q) for q in deco):
                continue
            bare = json.dumps([q for q in deco if keep(q)])
            if ob["tiers"] == "0":
                ob["decals"] = bare
                continue
            two = ob.copy()
            two.data = ob.data.copy()
            bpy.context.collection.objects.link(two)
            two["tiers"], two["decals"], two["skin"] = "0", bare, plain.get(ob["skin"], ob["skin"])
            ob["tiers"] = ob["tiers"].replace("0", "")
            self.items.append(two)

    def engrave(self, obs, image, at, normal, up, size, mode="engrave", depth=0.0003, tint="69c8bc", reach=0.02, alpha=1.0):
        """Motif projeté (planche de arms_tex.py) : mode engrave (gravure noircie), carve (bois sculpté),
        enamel (émail champlevé de couleur `tint`), gold (incrustation de laiton)."""
        for ob in obs if isinstance(obs, (list, tuple)) else [obs]:
            q = json.loads(ob["decals"])
            q.append({"image": image, "at": [float(v) for v in at], "n": unit(normal).tolist(), "up": [float(v) for v in up], "size": [float(v) for v in size] if np.ndim(size) else [float(size)] * 2,
                      "mode": mode, "depth": depth, "tint": tint, "reach": reach, "alpha": alpha})
            ob["decals"] = json.dumps(q)


def _bead(m=8, n=6):
    V, F = [], []
    for i in range(n + 1):
        t = math.pi * i / n
        for j in range(m):
            a = TAU * j / m
            V.append((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t)))
    for i in range(n):
        for j in range(m):
            F.append((i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m))
    return np.array(V), F


def _smooth_interp(t, keys, vals):
    """Hermite monotone : pas de rebond entre les stations."""
    k, v = np.asarray(keys, float), np.asarray(vals, float)
    if len(k) == 2:
        return np.interp(t, k, v)
    h = np.diff(k)
    d = np.diff(v) / h
    m = np.zeros(len(k))
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(k) - 1):
        m[i] = 0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i])
    i = np.clip(np.searchsorted(k, t, "right") - 1, 0, len(h) - 1)
    s = (t - k[i]) / h[i]
    return (2 * s ** 3 - 3 * s ** 2 + 1) * v[i] + (s ** 3 - 2 * s ** 2 + s) * h[i] * m[i] + (-2 * s ** 3 + 3 * s ** 2) * v[i + 1] + (s ** 3 - s ** 2) * h[i] * m[i + 1]


def round_support(r, center=(0.0, 0.0)):
    return lambda z: (center, r, r)


# ---------------------------------------------------------------- sortie

def select(obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def use_gpu(on=True):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    if on:
        p = bpy.context.preferences.addons["cycles"].preferences
        p.compute_device_type = "HIP"
        p.get_devices()
        for d in p.devices:
            d.use = d.type == "HIP" and "9070" in d.name
        s.cycles.device = "GPU" if any(d.use for d in p.devices) else "CPU"


def args():
    """Options après `--` : mots et clé=valeur."""
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return [x for x in a if "=" not in x], dict(x.split("=", 1) for x in a if "=" in x)
