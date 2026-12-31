"""Matières des armes : recettes en nœuds Cycles, à partir de textures CC0 (Poly Haven, ambientCG).

Une recette rend (couleur linéaire, rugosité, métal, relief en mètres). L'usure suit la forme : arêtes vives
(occlusion intérieure), creux (occlusion), zones touchées par la main (Kit.touch), rayures et traces scannées.
"""
import json
import math

import bpy
import numpy as np

from arms_kit import CC0, G2B, RAW, across, unit

TEX = RAW / "tex"            # planches dessinées par arms_tex.py


def hexa(h):
    h = h.lstrip("#")
    return tuple(((int(h[k:k + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 if int(h[k:k + 2], 16) > 10 else int(h[k:k + 2], 16) / 255 / 12.92 for k in (0, 2, 4))


class E:
    """Expression : une prise de nœud, scalaire ('f') ou vecteur ('v')."""

    def __init__(self, g, sock, kind="f"):
        self.g, self.sock, self.kind = g, sock, kind

    def _op(self, other, name, swap=False):
        a, b = (other, self) if swap else (self, other)
        return self.g.op(name, a, b)

    def __add__(self, o): return self._op(o, "ADD")
    __radd__ = __add__
    def __mul__(self, o): return self._op(o, "MULTIPLY")
    __rmul__ = __mul__
    def __sub__(self, o): return self._op(o, "SUBTRACT")
    def __rsub__(self, o): return self._op(o, "SUBTRACT", True)
    def __truediv__(self, o): return self._op(o, "DIVIDE")
    def __pow__(self, o): return self.g.op("POWER", self, o)

    def clip(self): return self.g.op("MAXIMUM", self.g.op("MINIMUM", self, 1.0), 0.0)
    def step(self, a, b): return self.g.smooth(self, a, b)
    def lum(self): return self.g.dot(self, (0.30, 0.59, 0.11))
    def inv(self): return 1.0 - self


class Graph:
    def __init__(self, name, kit):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        self.nt.nodes.clear()
        self.kit = kit
        self.cache = {}

    def node(self, kind, **kw):
        n = self.nt.nodes.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if isinstance(v, E):
            self.nt.links.new(v.sock, sock)
        elif np.ndim(v) == 0:
            sock.default_value = float(v) if sock.type == "VALUE" else ((float(v),) * 3 if sock.type == "VECTOR" else (float(v),) * 3 + (1.0,))
        else:
            sock.default_value = tuple(float(x) for x in v) + ((1.0,) if sock.type == "RGBA" else ())

    def is_vec(self, x):
        return x.kind == "v" if isinstance(x, E) else np.ndim(x) > 0

    def op(self, name, a, b):
        if self.is_vec(a) or self.is_vec(b):
            n = self.node("ShaderNodeVectorMath", operation=name)
            for i, x in enumerate((a, b)):
                self.put(n.inputs[i], x)
            return E(self, n.outputs[0], "v")
        n = self.node("ShaderNodeMath", operation=name)
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return E(self, n.outputs[0])

    def dot(self, a, b):
        n = self.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return E(self, n.outputs["Value"])

    def smooth(self, x, a, b):
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and a > b:
            return self.smooth(x, b, a).inv()
        self.put(n.inputs["Value"], x)
        self.put(n.inputs["From Min"], a)
        self.put(n.inputs["From Max"], b)
        return E(self, n.outputs["Result"])

    def mix(self, a, b, f):
        if self.is_vec(a) or self.is_vec(b):
            n = self.node("ShaderNodeMix", data_type="VECTOR")
            self.put(n.inputs[0], f)
            self.put(n.inputs[4], a)
            self.put(n.inputs[5], b)
            return E(self, n.outputs[1], "v")
        n = self.node("ShaderNodeMix", data_type="FLOAT")
        self.put(n.inputs[0], f)
        self.put(n.inputs[2], a)
        self.put(n.inputs[3], b)
        return E(self, n.outputs[0])

    def vec(self, x, y, z):
        n = self.node("ShaderNodeCombineXYZ")
        for s, v in zip(n.inputs, (x, y, z)):
            self.put(s, v)
        return E(self, n.outputs[0], "v")

    # ------------------------------------------------------------ mesures

    def geo(self, name):
        if "geo" not in self.cache:
            self.cache["geo"] = self.node("ShaderNodeNewGeometry")
        return E(self, self.cache["geo"].outputs[name], "v")

    def pos(self):
        return self.geo("Position")

    def attr(self, name, vec=False):
        n = self.node("ShaderNodeAttribute", attribute_name=name)
        return E(self, n.outputs["Color" if vec else "Fac"], "v" if vec else "f")

    def edge(self, r=0.0016):
        """1 sur les arêtes saillantes."""
        k = ("edge", r)
        if k not in self.cache:
            n = self.node("ShaderNodeAmbientOcclusion", inside=True, samples=12)
            n.inputs["Distance"].default_value = r
            self.cache[k] = (1.0 - E(self, n.outputs["AO"])).step(0.10, 0.75)
        return self.cache[k]

    def cavity(self, r=0.012):
        """1 dans les creux et contre les autres pièces."""
        k = ("cav", r)
        if k not in self.cache:
            n = self.node("ShaderNodeAmbientOcclusion", inside=False, samples=16)
            n.inputs["Distance"].default_value = r
            self.cache[k] = 1.0 - E(self, n.outputs["AO"])
        return self.cache[k]

    def hand(self):
        """1 là où la main passe tous les jours."""
        if "hand" not in self.cache:
            out = 0.0
            for at, r in self.kit.touch:
                d = self.node("ShaderNodeVectorMath", operation="DISTANCE")
                self.put(d.inputs[0], self.pos())
                self.put(d.inputs[1], G2B(np.array(at)))
                k = E(self, d.outputs["Value"]).step(r, r * 0.35)
                out = k if isinstance(out, float) else self.op("MAXIMUM", out, k)
            self.cache["hand"] = out
        return self.cache["hand"]

    # ------------------------------------------------------------ textures

    def noise(self, scale, detail=4.0, rough=0.55, warp=0.0, shift=0.0, stretch=None):
        n = self.node("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        n.inputs["Distortion"].default_value = warp
        p = self.pos() + (shift, shift * 0.7, -shift)
        self.put(n.inputs["Vector"], p * stretch if stretch else p)
        return E(self, n.outputs["Fac"])

    def cells(self, scale, feature="F1", out="Distance", rnd=1.0):
        n = self.node("ShaderNodeTexVoronoi", feature=feature)
        n.inputs["Scale"].default_value = scale
        n.inputs["Randomness"].default_value = rnd
        self.put(n.inputs["Vector"], self.pos())
        return E(self, n.outputs[out], "v" if out in ("Color", "Position") else "f")

    def scan(self, name, kind="color", size=0.25, turn=False, shift=0.0, coords=None, blend=0.25):
        """Texture CC0 projetée à l'échelle vraie : `size` mètres pour une image."""
        im = image(name, kind, turn)
        n = self.node("ShaderNodeTexImage", image=im, projection="BOX" if coords is None else "FLAT", projection_blend=blend)
        p = (self.pos() if coords is None else coords) * (1.0 / size) + (shift, shift * 1.7, shift * 0.6)
        self.put(n.inputs["Vector"], p)
        return E(self, n.outputs["Color"], "v")

    def tone(self, name, size, turn=False, shift=0.0, kind="color", gain=1.0):
        """Variation de clarté d'un scan, centrée sur 1."""
        m = mean(name, kind)
        x = self.scan(name, kind, size, turn, shift).lum() * (1.0 / max(m, 1e-3))
        return self.mix(1.0, x, gain) if gain != 1.0 else x

    def height(self, name, size, turn=False, shift=0.0):
        return self.scan(name, "height", size, turn, shift).lum()


_images = {}


def _find(name, kind):
    a, b = CC0 / "acg" / f"{name}_1K", CC0 / "textures" / f"{name}_1k"
    keys = {"color": ("_Color", "_Diffuse"), "height": ("_Displacement",), "rough": ("_Roughness", "_arm")}[kind]
    for d in (a, b):
        if d.exists():
            for f in sorted(d.rglob("*")):
                if f.suffix in (".jpg", ".png") and any(k in f.stem for k in keys):
                    return f
    if kind == "height":
        return _find(name, "color")
    raise FileNotFoundError(f"{name} {kind}")


def image(name, kind="color", turn=False):
    key = (name, kind, turn)
    try:
        _images[key].name                     # la scène a pu être vidée depuis
    except (KeyError, ReferenceError):
        _images.pop(key, None)
    if key not in _images:
        im = bpy.data.images.load(str(_find(name, kind)), check_existing=False)
        im.colorspace_settings.name = "sRGB" if kind == "color" else "Non-Color"
        if turn:
            w, h = im.size
            px = np.empty(w * h * 4, np.float32)
            im.pixels.foreach_get(px)
            im.pixels.foreach_set(np.ascontiguousarray(np.rot90(px.reshape(h, w, 4))).ravel())
            im.update()
            im.pack()
        _images[key] = im
    return _images[key]


_means = {}


def mean(name, kind="color"):
    if (name, kind) not in _means:
        im = image(name, kind)
        w, h = im.size
        px = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(px)
        q = px.reshape(-1, 4)[::7, :3].mean(0)
        if kind == "color":
            q = ((q + 0.055) / 1.055) ** 2.4
        _means[(name, kind)] = float(q @ (0.30, 0.59, 0.11))
    return _means[(name, kind)]


# ---------------------------------------------------------------- recettes

SKINS = {}


def skin(fn):
    SKINS[fn.__name__] = fn
    return fn


def variant(name, base, **kw):
    SKINS[name] = lambda g: SKINS_BASE[base](g, **kw)


SKINS_BASE = {}


def base(fn):
    SKINS_BASE[fn.__name__] = fn
    SKINS[fn.__name__] = lambda g: fn(g)
    return fn


@base
def steel(g, tint="8f8d88", rough=0.36, dark=0.0, rust=0.12, scratch=1.0, grime=0.8, bright="c9c6bf", oil=0.0, deep=("26272b", "3a3733")):
    """Acier nu ou bruni ; dark = 1 : bronzage sombre usé aux arêtes."""
    smear = g.scan("SurfaceImperfections003", "color", 0.17).lum()
    fine = g.tone("Metal009", 0.09)
    lines = g.scan("Scratches003", "color", 0.11).lum().step(0.02, 0.20) * scratch
    n = g.noise(38, 5)
    cav = g.cavity()
    rub = (g.edge() * (0.55 + n) + lines * 0.45 + g.hand() * 0.35).clip()
    c0 = hexa(tint)
    c = g.mix(tuple(x * 0.72 for x in c0), c0, n.step(0.3, 0.7)) * (fine * 0.35 + 0.65)
    if dark:
        deep = g.mix(hexa(deep[0]), hexa(deep[1]), n.step(0.35, 0.7))
        c = g.mix(c, deep, (1.0 - rub * 0.85) * dark)
    c = g.mix(c, hexa(bright), rub * 0.55)
    m = g.mix(1.0, 0.92, cav.step(0.3, 0.8))
    r = rough + (smear * 0.9 - 0.10) + (n - 0.5) * 0.18 - rub * 0.10 - oil
    spots = (g.noise(150, 3, 0.7) * 0.6 + cav * 0.5 + g.noise(22, 4) * 0.35).step(0.86 - rust * 0.5, 1.0 - rust * 0.35) if rust > 0 else 0.0
    if rust > 0:
        rc = g.scan("rust_coarse_01", "color", 0.10) * (0.84, 0.66, 0.52)
        c = g.mix(c, rc, spots * 0.9)
        m = g.mix(m, 0.15, spots)
        r = g.mix(r, 0.85, spots)
    dirt = cav.step(0.25, 0.85) * grime
    c = g.mix(c, hexa("2a2620"), dirt * 0.75)
    m = m * (1.0 - dirt * 0.6)
    r = g.mix(r, 0.72, dirt)
    h = lines * -0.00002 + n * 0.00005 + (spots * 0.00012 if rust > 0 else 0.0)
    return c, r, m, h


variant("steel_dark", "steel", dark=1.0, rough=0.40, rust=0.05)
variant("steel_worn", "steel", dark=0.75, rough=0.46, rust=0.30, scratch=1.3, deep=("2a2622", "40372f"))
variant("steel_rust", "steel", tint="6f665d", dark=0.35, rough=0.56, rust=0.85, scratch=0.8, grime=1.1, deep=("30271f", "4a3c30"))
variant("steel_new", "steel", tint="9a9893", rough=0.27, rust=0.0, scratch=0.45, grime=0.6)
variant("zinc", "steel", tint="a7a9a8", rough=0.40, rust=0.08, bright="d6d6d2")
variant("chrome", "steel", tint="c6c6c3", rough=0.17, rust=0.10, scratch=0.7, bright="e6e4de")
variant("spring_steel", "steel", tint="6f6a62", rough=0.34, dark=0.55, rust=0.18)


@base
def brass(g, tint="ad8447", polish=0.0, patina=1.0, green=0.75, rough=0.32, scratch=1.0, brown=("4a3319", "75552b"), dent=0.0):
    """Laiton : brun et mat dans les creux, clair et doré là où l'on touche."""
    n = g.noise(26, 5, 0.6)
    fine = g.noise(210, 3)
    smear = g.scan("SurfaceImperfections003", "color", 0.15, shift=0.3).lum()
    lines = g.scan("Scratches003", "color", 0.10, shift=0.4).lum().step(0.02, 0.20) * scratch
    cav = g.cavity()
    clean = (g.edge(0.002) * 0.85 + g.hand() * 0.50 + polish + (n - 0.5) * 0.60 - cav * 0.9 - 0.06).clip()
    gold = g.mix(tuple(x * 0.86 for x in hexa(tint)), hexa(tint), fine)
    deep = g.mix(hexa(brown[0]), hexa(brown[1]), n.step(0.3, 0.7))
    c = g.mix(gold, deep, (1.0 - clean) * 0.90 * patina)
    c = g.mix(c, g.mix(hexa(tint), hexa("ecd3a0"), 0.55), (lines * 0.20 + g.edge(0.0012) * 0.55).clip())
    r = rough + (1.0 - clean) * 0.20 * patina + smear * 0.55 - 0.05 - g.hand() * 0.06
    m = 1.0 - (1.0 - clean) * 0.18 * patina
    dirt = (cav.step(0.30, 0.85) * (0.4 + n)).clip()
    c = g.mix(c, hexa("2b2115"), dirt * 0.8)
    m = m * (1.0 - dirt * 0.7)
    if green:
        v = (cav * 1.05 + g.noise(60, 5, 0.65) * 0.62 + g.noise(11, 3) * 0.28 - g.edge() * 0.4).step(0.80, 1.10) * green
        c = g.mix(c, g.mix(hexa("436a58"), hexa("7ba38f"), g.noise(150, 4)), v * 0.85)
        m = m * (1.0 - v)
        r = g.mix(r, 0.85, v)
    r = g.mix(r, 0.7, dirt)
    return c, r, m, lines * -0.00002 + n * 0.00004 - (g.noise(48, 2).step(0.52, 0.75) * 0.0005 * dent if dent else 0.0)


variant("brass_bright", "brass", tint="bb8f4c", polish=0.30, patina=0.85, green=0.35, rough=0.26)
variant("brass_dull", "brass", polish=-0.25, patina=1.0, green=1.0, rough=0.40)
variant("brass_raw", "brass", tint="96743f", polish=-0.30, patina=1.0, green=1.0, rough=0.46, dent=1.0, brown=("3c2b18", "61492a"))
variant("bronze_raw", "brass", tint="7d6040", polish=-0.32, patina=1.0, green=1.0, rough=0.48, dent=1.0, brown=("35281b", "574229"))
variant("copper", "brass", tint="b26a45", polish=0.0, green=0.9, brown=("4a2417", "7c4029"))
variant("bronze", "brass", tint="926e42", polish=-0.14, green=0.9, rough=0.34, brown=("423019", "6b4d2a"))


@base
def enamel(g, tint="4fb8ab", under="b08a4e", wear=0.6, depth=1.0, gloss=0.13):
    """Émail au four : verre coloré, plus sombre où il est épais, fêlures fines, éclats qui montrent le bronze."""
    n = g.noise(14, 5)
    pool = g.noise(70, 3)
    cav = g.cavity(0.006)
    c = hexa(tint) * (0.62 + pool * 0.35 + n * 0.45)
    c = g.mix(c, c * (0.42, 0.50, 0.55), (cav * 1.1).clip() * depth * 0.8)
    crack = g.cells(160, "DISTANCE_TO_EDGE").step(0.035, 0.0) * n.step(0.45, 0.62)
    c = g.mix(c, c * 0.45, crack * 0.6)
    hit = g.edge(0.0020) * (0.35 + n * 0.9) + g.noise(85, 4, 0.7) * 0.42 + g.scan("Scratches003", "color", 0.12).lum() * 0.25
    chip = hit.step(1.04 - 0.36 * wear, 1.08 - 0.36 * wear)
    c = g.mix(c, hexa(under) * (0.6 + n * 0.5), chip)
    r = g.mix(gloss + n * 0.10 + crack * 0.2 + g.scan("SurfaceImperfections003", "color", 0.2).lum() * 0.25, 0.42, chip)
    c = g.mix(c, hexa("2a2117"), cav.step(0.45, 0.95) * 0.6)
    return c, r, chip * 0.95, chip * -0.00022 + pool * 0.00004


@base
def wood(g, scan="Wood026", size=0.22, turn=False, tint=(1.0, 1.0, 1.0), sat=1.0, gloss=0.46, relief=0.0004, light=1.0, crack=0.0, silver=0.0):
    """Bois : veines du scan, arêtes claires, zones tenues lustrées et foncées."""
    s = g.scan(scan, "color", size, turn)
    l = s.lum()
    c = g.mix(g.vec(l, l, l), s, sat) * tuple(x * light for x in tint)
    n = g.noise(14, 4)
    cav = g.cavity()
    if silver:
        c = g.mix(c, g.vec(l, l, l) * (1.12, 1.08, 1.0), (n * 1.2 - 0.1).clip() * silver)
    c = c * (0.80 + n * 0.40)
    c = g.mix(c, c * (1.35, 1.28, 1.18) + (0.02, 0.018, 0.014), g.edge(0.003) * (0.3 + n))
    c = g.mix(c, c * (0.62, 0.52, 0.44), g.hand() * 0.62)
    c = g.mix(c, hexa("2a2018"), cav.step(0.2, 0.8) * 0.7)
    r = gloss + 0.10 + (n - 0.5) * 0.2 - g.hand() * 0.10 + cav * 0.2 + (0.4 - l) * 0.15
    h = g.height(scan, size, turn) * relief
    if crack:
        k = g.noise(9, 5, 0.6, stretch=(9.0, 0.6, 9.0)).step(0.655, 0.70) * crack
        c = g.mix(c, hexa("1d1712"), k * 0.85)
        h = h - k * 0.0009
    dents = g.cells(46, rnd=1.0).step(0.10, 0.0) * g.noise(8, 2).step(0.5, 0.62)
    c = g.mix(c, c * 0.62, dents * 0.6)
    return c, r, 0.0, h - dents * 0.0005


variant("driftwood", "wood", scan="rough_wood", size=0.30, turn=True, tint=(1.12, 1.04, 0.92), sat=0.9, gloss=0.66, relief=0.0016, light=1.75, crack=1.0, silver=0.25)
variant("walnut", "wood", scan="Wood026", size=0.26, tint=(0.95, 0.92, 0.95), gloss=0.36, relief=0.0002)
variant("walnut_old", "wood", scan="Wood026", size=0.24, tint=(0.80, 0.82, 0.85), sat=0.85, gloss=0.42, relief=0.0004, crack=0.45)
variant("beech", "wood", scan="Wood092", size=0.35, turn=True, tint=(0.95, 0.98, 0.95), sat=0.75, gloss=0.45)


@base
def rubber(g, tint="1d1d1f", dust=0.5, gloss=0.62):
    n = g.noise(24, 5)
    fine = g.noise(420, 2)
    cav = g.cavity()
    c = g.mix(hexa(tint), hexa("6d675b"), (n.step(0.42, 0.78) * 0.30 + g.edge(0.002) * 0.28 + cav.step(0.2, 0.7) * 0.25) * dust)
    c = c * (0.8 + fine * 0.4)
    r = gloss + n * 0.2 - g.hand() * 0.12
    return c, r, 0.0, fine * 0.00003 + n * 0.0001


@base
def cord(g, tint="b99f74", dirt=1.0, fuzz=1.0):
    n = g.noise(30, 4)
    fine = g.noise(700, 3, 0.7)
    cav = g.cavity(0.004)
    c = hexa(tint) * (0.62 + fine * 0.55 + n * 0.20)
    c = g.mix(c, hexa("3a2f20"), (cav.step(0.15, 0.75) * 0.8 + n.step(0.5, 0.8) * 0.3) * dirt)
    return c, 0.88, 0.0, fine * 0.00012 * fuzz


@base
def leather(g, tint="6b4129", scan="Leather026", size=0.12, gloss=0.52, worn=1.0):
    t = g.height(scan, size)
    n = g.noise(16, 5)
    cav = g.cavity()
    c = hexa(tint) * (0.72 + n * 0.45)
    c = g.mix(c, c * (1.9, 1.75, 1.55) + (0.02, 0.016, 0.012), (g.edge(0.0025) * (0.3 + n) + n.step(0.60, 0.80) * 0.35) * worn)
    c = g.mix(c, hexa("1c130d"), cav.step(0.2, 0.75) * 0.8)
    r = gloss + n * 0.15 - g.hand() * 0.18 + (t - 0.5) * 0.15
    return c, r, 0.0, t * 0.00025 + n * 0.0001


@base
def cloth(g, tint="7a7466", scan="hessian_380", size=0.12, relief=0.0004, gain=0.8, dirt=0.8):
    t = g.tone(scan, size, gain=gain)
    n = g.noise(13, 5)
    cav = g.cavity()
    c = hexa(tint) * t * (0.80 + n * 0.35)
    c = g.mix(c, c * 1.35, g.edge(0.002) * 0.35)
    c = g.mix(c, hexa("3a3226"), (cav.step(0.2, 0.8) * 0.7 + n.step(0.55, 0.85) * 0.25) * dirt)
    return c, 0.90, 0.0, g.height(scan, size) * relief


@base
def plastic(g, tint="d8613c", gloss=0.38, fade=1.0, scuff=1.0):
    n = g.noise(16, 5)
    cav = g.cavity()
    lines = g.scan("Scratches003", "color", 0.10, shift=0.7).lum().step(0.02, 0.2) * scuff
    c = g.mix(hexa(tint), (0.75, 0.68, 0.58), (0.10 + n.step(0.45, 0.8) * 0.18) * fade) * (0.85 + n * 0.25)
    c = g.mix(c, c * 1.3 + (0.03, 0.03, 0.03), (g.edge(0.002) * 0.55 + lines * 0.5).clip())
    c = g.mix(c, hexa("40372b"), cav.step(0.2, 0.75) * 0.7)
    return c, gloss + n * 0.2 + lines * 0.15 + g.edge(0.002) * 0.12, 0.0, lines * -0.00002


@base
def paper(g, tint="a63a2c"):
    """Douille de carton ciré."""
    n = g.noise(40, 4)
    c = hexa(tint) * (0.78 + n * 0.4)
    c = g.mix(c, hexa("cfae8a"), g.edge(0.0015) * n.step(0.35, 0.6) * 0.8)
    c = g.mix(c, hexa("2f2018"), g.cavity(0.006).step(0.25, 0.8) * 0.5)
    return c, 0.52 + n * 0.15, 0.0, n * 0.00003


@base
def cork(g):
    n = g.cells(300)
    s = g.noise(60, 4)
    c = g.mix(hexa("b98d5e"), hexa("8b6238"), n.step(0.2, 0.6)) * (0.8 + s * 0.4)
    pit = g.noise(130, 3, 0.7).step(0.62, 0.70)
    c = g.mix(c, hexa("3c2614"), pit * 0.8)
    return c, 0.82, 0.0, pit * -0.0005


@base
def ivory(g, tint="e4d6b4", root="8a6b45", grain=1.0):
    """Défense, os, croc : stries, fissures brunes, base sombre."""
    s = g.tone("Ivory001A", 0.15)
    n = g.noise(12, 5)
    lines = g.noise(26, 5, 0.6, stretch=(6.0, 0.5, 6.0))
    c = hexa(tint) * s * (0.85 + n * 0.28)
    k = lines.step(0.60, 0.72) * grain
    c = g.mix(c, hexa(root), k * 0.55 + g.cavity(0.02).step(0.10, 0.6) * 0.6)
    return c, 0.34 + n * 0.15 + k * 0.2, 0.0, k * -0.0003 + lines * 0.0001


@base
def bark(g, scan="bark_willow_02", size=0.16, tint=(1, 1, 1), relief=0.0022, moss=0.0, turn=True):
    s = g.scan(scan, "color", size, turn)
    h = g.height(scan, size, turn)
    n = g.noise(18, 5)
    c = s * tint * (0.8 + n * 0.4)
    c = g.mix(c, hexa("1e1710"), g.cavity().step(0.2, 0.8) * 0.6)
    if moss:
        up = g.dot(g.geo("Normal"), (0, 0, 1))
        k = (n * 1.1 + up * 0.35 + (1.0 - h) * 0.25).step(1.0 - moss * 0.6, 1.25 - moss * 0.6)
        mc = g.scan("Moss001", "color", 0.10) * (0.95, 1.05, 0.8)
        c = g.mix(c, mc, k)
        h = h + g.height("Moss001", 0.10) * k * 1.2
    return c, 0.82, 0.0, h * relief


@base
def stone(g, scan="Rock059", size=0.2, tint=(1, 1, 1), relief=0.0012):
    c = g.scan(scan, "color", size) * tint
    n = g.noise(20, 5)
    c = g.mix(c * (0.75 + n * 0.5), c * 1.6, g.edge(0.003) * 0.5)
    c = g.mix(c, hexa("1f1b14"), g.cavity().step(0.2, 0.8) * 0.6)
    return c, 0.78, 0.0, g.height(scan, size) * relief


@base
def glassy(g, tint="9fc4c8", rough=0.08):
    """Verre épais opaque cuit dans la planche (perles, éclats)."""
    n = g.noise(30, 4)
    c = hexa(tint) * (0.6 + n * 0.6)
    return c, rough + n * 0.08, 0.0, n * 0.0001


@base
def frost(g, tint="dfe7e8", metal="b9b6ae"):
    """Métal givré."""
    n = g.noise(40, 6, 0.7)
    up = g.dot(g.geo("Normal"), (0, 0, 1))
    k = (n + up * 0.25 + g.cavity() * 0.3).step(0.42, 0.75)
    c = g.mix(hexa(metal), hexa(tint), k)
    return c, g.mix(0.35, 0.80, k), 1.0 - k, k * n * 0.0004


@base
def leafy(g, tint="4c662c", vein="8ba058"):
    n = g.noise(25, 4)
    v = g.attr("rib")
    c = g.mix(hexa(tint), hexa("6f7432"), n.step(0.45, 0.8) * 0.6) * (0.75 + n * 0.5)
    c = g.mix(c, hexa(vein), v * 0.6)
    return c, 0.55, 0.0, v * 0.0002


@base
def petal(g, tint="efe6df", heart="d98f7e"):
    v = g.attr("rib")
    return g.mix(hexa(heart), hexa(tint), v.step(0.0, 0.5)) * (0.85 + g.noise(60, 3) * 0.25), 0.6, 0.0, 0.0


# ---------------------------------------------------------------- matériaux

def apply_decals(g, c, r, m, h, decals):
    nrm = g.geo("True Normal")
    for q in decals:
        im = bpy.data.images.load(str(TEX / (q["image"] + ".png")), check_existing=True)
        im.colorspace_settings.name = "Non-Color"
        n = unit(q["n"])
        up = np.asarray(q["up"], float)
        y = unit(up - n * (up @ n))
        x = np.cross(y, n)
        d = g.pos() - tuple(G2B(np.array(q["at"])))
        u = g.dot(d, G2B(x)) * (1.0 / q["size"][0]) + 0.5
        v = g.dot(d, G2B(y)) * (1.0 / q["size"][1]) + 0.5
        t = g.node("ShaderNodeTexImage", image=im, extension="CLIP")
        g.put(t.inputs["Vector"], g.vec(u, v, 0.0))
        rgb = E(g, t.outputs["Color"], "v")
        # Rouge : trait net ; vert : profil adouci (creux de ciselure) ; bleu : champ d'émail.
        line, soft, field = g.dot(rgb, (1, 0, 0)), g.dot(rgb, (0, 1, 0)), g.dot(rgb, (0, 0, 1))
        here = g.dot(nrm, G2B(n)).step(0.10, 0.40) * g.op("ABSOLUTE", g.dot(d, G2B(n)), 0.0).step(q["reach"], q["reach"] * 0.85) * q["alpha"]
        if q["mode"] == "engrave":
            k = line * here
            c = g.mix(c, c * 0.16, k * 0.85)
            r = g.mix(r, 0.62, k * 0.8)
            h = h - soft * here * q["depth"]
        elif q["mode"] == "carve":
            k = soft * here
            c = g.mix(c, c * (0.40, 0.34, 0.30), k * 0.75)
            c = g.mix(c, c * 1.22, line * here * 0.5)
            h = h - k * q["depth"]
        elif q["mode"] == "enamel":
            e = SKINS_BASE["enamel"](g, tint=q["tint"], wear=0.35)
            k = field * here
            c, r, m = g.mix(c, e[0], k), g.mix(r, e[1], k), g.mix(m, e[2], k)
            h = h - k * q["depth"] * 0.5
            k = line * here
            c, r = g.mix(c, hexa("d9b565"), k), g.mix(r, 0.26, k)
            m = g.mix(m, 1.0, k)
        else:
            k = line * here
            c, r, m = g.mix(c, hexa("d0a455") * (0.8 + g.noise(50, 4) * 0.4), k), g.mix(r, 0.30, k), g.mix(m, 1.0, k)
            h = h + soft * here * q["depth"] * 0.3
    return c, r, m, h


def material(kit, name, decals="[]"):
    """Matériau Cycles : trois sorties (couleur, orm, relief) commutées par `route`."""
    key = f"{name}#{abs(hash(decals)) % 99991}" if decals != "[]" else name
    if key in bpy.data.materials:
        return bpy.data.materials[key]
    g = Graph(key, kit)
    c, r, m, h = SKINS[name](g)
    c, r, m, h = apply_decals(g, c, r, m, h, json.loads(decals))
    if not isinstance(r, E):
        r = g.op("ADD", r, 0.0)
    r = g.op("MAXIMUM", g.op("MINIMUM", r, 1.0), 0.06)
    c = g.op("MAXIMUM", g.op("MINIMUM", c, (0.92, 0.92, 0.92)), (0.006, 0.006, 0.006))
    bev = g.node("ShaderNodeBevel", samples=6)
    bev.inputs["Radius"].default_value = 0.0007
    nor = bev.outputs["Normal"]
    if isinstance(h, E):
        b = g.node("ShaderNodeBump")
        b.inputs["Strength"].default_value = 1.0
        b.inputs["Distance"].default_value = 1.0
        g.put(b.inputs["Height"], h)
        g.nt.links.new(nor, b.inputs["Normal"])
        nor = b.outputs["Normal"]
    bsdf = g.node("ShaderNodeBsdfPrincipled", name="LOOK")
    g.put(bsdf.inputs["Base Color"], c)
    g.put(bsdf.inputs["Roughness"], r)
    g.put(bsdf.inputs["Metallic"], m)
    g.nt.links.new(nor, bsdf.inputs["Normal"])
    ec = g.node("ShaderNodeEmission", name="COLOR")
    g.put(ec.inputs["Color"], c)
    ao = g.node("ShaderNodeAmbientOcclusion", samples=24)
    ao.inputs["Distance"].default_value = 0.045
    orm = g.vec(E(g, ao.outputs["AO"]), r, m)
    eo = g.node("ShaderNodeEmission", name="ORM")
    g.put(eo.inputs["Color"], orm)
    g.node("ShaderNodeOutputMaterial", name="OUT")
    g.node("ShaderNodeTexImage", name="TARGET")
    route(g.mat, "LOOK")
    return g.mat


def route(mat, what):
    nt = mat.node_tree
    out = nt.nodes["OUT"]
    for l in list(out.inputs["Surface"].links):
        nt.links.remove(l)
    n = nt.nodes[what]
    nt.links.new(n.outputs[0], out.inputs["Surface"])


def clear(name, tint, rough, alpha=0.25, glow=0.0):
    """Verre et lueur : pas de cuisson, un matériau à part dans le jeu."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*hexa(tint), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    if glow:
        b.inputs["Emission Color"].default_value = (*hexa(tint), 1)
        b.inputs["Emission Strength"].default_value = glow
    return m


CLEAR = {}                     # nom -> paramètres de clear(), rempli par les armes

# ---------------------------------------------------------------- nuances

variant("bronze_deep", "brass", tint="8d6238", polish=0.05, green=0.35, rough=0.28)
variant("oak", "wood", scan="Wood026", size=0.20, tint=(1.05, 0.98, 0.92), sat=0.85, gloss=0.34, relief=0.0004, light=1.05)
variant("oak_old", "wood", scan="rough_wood", size=0.26, turn=True, tint=(1.10, 0.72, 0.46), sat=1.15, gloss=0.42, relief=0.0011, light=0.78, crack=0.7)
variant("oak_dark", "wood", scan="Wood026", size=0.20, tint=(0.55, 0.50, 0.50), sat=0.75, gloss=0.30, relief=0.0004)
variant("enamel_old", "enamel", tint="1f746d", wear=0.95)
variant("enamel_new", "enamel", tint="177f77", wear=0.35)
variant("cord_tar", "cord", tint="6b5238")
variant("cord_teal", "cord", tint="3b8c86", dirt=0.6)
variant("card_teal", "paper", tint="2f7f78")
variant("tusk", "ivory", tint="e3d3ae", root="6f5330")
variant("leather_moss", "leather", tint="414a28", worn=0.8)
# Tisserande
variant("silk", "cord", tint="8a5ed0", dirt=0.25, fuzz=0.6)
variant("box", "wood", scan="Wood092", size=0.22, turn=True, tint=(1.05, 0.86, 0.56), sat=0.9, gloss=0.32, light=0.95)
variant("box_old", "wood", scan="Wood092", size=0.22, turn=True, tint=(0.92, 0.72, 0.46), sat=0.9, gloss=0.42, light=0.72, crack=0.4)
variant("lilac_old", "enamel", tint="6b4d9c", wear=0.85)
variant("lilac_new", "enamel", tint="7c55c4", wear=0.3)
variant("silver", "steel", tint="d2d0ca", rough=0.24, rust=0.0, scratch=0.7, grime=0.9, bright="f0eee8")


@base
def membrane(g, tint="8c5a86", vein="4a2a44", glow="d98aa0"):
    """Membrane de Vouivre : peau fine, veines ramifiées, bord sombre."""
    n = g.noise(26, 5)
    v = g.cells(38, "DISTANCE_TO_EDGE").step(0.10, 0.0) * 0.7 + g.cells(110, "DISTANCE_TO_EDGE").step(0.06, 0.0) * 0.4
    c = g.mix(hexa(tint), hexa(glow), n.step(0.35, 0.75) * 0.6) * (0.75 + n * 0.5)
    c = g.mix(c, hexa(vein), v.clip() * 0.8)
    return c, 0.42 + n * 0.15, 0.0, v * 0.0003


CLEAR["horn"] = ("c78a50", 0.2, 0.55)
# Horloger
variant("steel_blue", "steel", tint="2a3f7a", rough=0.24, rust=0.0, scratch=0.3, grime=0.5, bright="6f8fd0")
variant("dial", "enamel", tint="d8d0ba", wear=0.45, depth=0.5, gloss=0.16)
variant("ebony", "wood", scan="Wood026", size=0.20, tint=(0.16, 0.14, 0.14), sat=0.4, gloss=0.26, relief=0.0001)
variant("leather_dark", "leather", tint="452a1b", worn=0.7)
variant("leather_stone", "leather", tint="6a6256", worn=0.8)
variant("stonescale", "stone", scan="Rock059", size=0.10, tint=(0.75, 0.72, 0.68))
variant("amberstone", "glassy", tint="c8741c", rough=0.07)
variant("ruby", "glassy", tint="a3122e", rough=0.06)
CLEAR["lens"] = ("4d6b8c", 0.03, 0.5)
CLEAR["amber"] = ("ff9e29", 0.08, 0.65, 0.6)


# Chasseuse de ronces
variant("steel_blue_old", "steel", tint="3a4358", rough=0.36, rust=0.22, scratch=1.1, grime=0.9, bright="8f97a8")
variant("yew", "wood", scan="Wood092", size=0.24, turn=True, tint=(0.84, 0.70, 0.52), sat=0.62, gloss=0.28, light=0.70)
variant("yew_old", "wood", scan="Wood092", size=0.24, turn=True, tint=(0.78, 0.68, 0.54), sat=0.55, gloss=0.44, light=0.54, crack=0.5)
variant("bark_old", "bark", tint=(0.90, 0.80, 0.70), relief=0.0014, moss=0.25)
variant("bark_live", "bark", tint=(0.82, 0.84, 0.66), relief=0.0014, moss=0.65)
variant("bramble", "bark", size=0.08, tint=(0.70, 0.62, 0.42), relief=0.0008, moss=0.2)
variant("cord_moss", "cord", tint="66743c", dirt=0.5)
variant("shaft", "wood", scan="Wood026", size=0.12, tint=(0.80, 0.62, 0.46), sat=0.9, gloss=0.42, relief=0.0002)
variant("bud", "leather", tint="8f5a48", worn=0.3)


@base
def thorn(g, tint="211a17", tip="6d4a35"):
    """Épine : noire et lustrée, usée et rousse sur les arêtes."""
    n = g.noise(60, 5)
    c = g.mix(hexa(tint), hexa(tip), g.edge(0.0012) * 0.7 + n.step(0.55, 0.9) * 0.25)
    return c * (0.8 + n * 0.4), 0.30 + n * 0.18, 0.0, n * 0.0002


variant("thorn_red", "thorn", tint="5a1f1a", tip="c0673e")


@base
def vane(g, tint="5d6f38", dark="2c3420"):
    """Plume : barbes fines, bout sombre."""
    v = g.attr("rib")
    n = g.noise(220, 3, stretch=(1, 1, 0.15))
    c = g.mix(hexa(dark), hexa(tint), v.step(0.0, 0.55)) * (0.65 + n * 0.7)
    return g.mix(c, hexa("cfc3a0"), v.step(0.88, 1.0)), 0.75, 0.0, n * 0.0002


variant("vane_cock", "vane", tint="c79a45", dark="5b3a1c")
CLEAR["seve"] = ("b8f266", 0.08, 0.6, 1.1)


# Fondeuse
variant("redcopper", "brass", tint="b24f30", polish=0.12, patina=0.9, green=0.25, rough=0.27, brown=("4c2015", "7e3a24"))
variant("redcopper_old", "brass", tint="8a4630", polish=-0.18, patina=1.0, green=1.0, rough=0.44, dent=1.0, brown=("3f1d14", "683424"))
variant("castiron", "steel", tint="4a4744", rough=0.52, dark=0.9, rust=0.22, scratch=0.7, bright="8d8882")
variant("ember_old", "enamel", tint="7c2f14", wear=0.9)
variant("ember_new", "enamel", tint="a83c14", wear=0.3)
variant("leather_ember", "leather", tint="3a211c", worn=1.0)
variant("leather_red", "leather", tint="6e2f1f", worn=0.7)
variant("ash", "wood", scan="Wood092", size=0.30, turn=True, tint=(0.80, 0.70, 0.46), sat=0.75, gloss=0.36, light=0.74)
variant("ash_old", "wood", scan="Wood092", size=0.30, turn=True, tint=(0.68, 0.59, 0.41), sat=0.75, gloss=0.48, light=0.62, crack=0.5)
variant("ash_dark", "wood", scan="Wood092", size=0.26, turn=True, tint=(0.58, 0.45, 0.30), sat=0.8, gloss=0.32, light=0.60)
variant("crest", "thorn", tint="1d1614", tip="8a3a1c")


@base
def soot(g):
    n = g.noise(50, 5)
    return hexa("14100d") * (0.7 + n * 0.7), 0.85, 0.0, n * 0.0003


@base
def wax(g, tint="a02c1c"):
    n = g.noise(40, 4)
    c = hexa(tint) * (0.75 + n * 0.5)
    return g.mix(c, hexa("d8a05c"), g.edge(0.0015) * 0.4), 0.42 + n * 0.12, 0.0, n * 0.0003


CLEAR["embers"] = ("ff5a12", 0.6, 1.0, 3.0)


# Verrière
@base
def argent(g, tint="c9c9c6", rough=0.30, black=0.6, scratch=0.6, dull=0.30):
    """Argent brossé : assez mat pour rester clair à l'ombre, noirci seulement dans les creux."""
    n = g.noise(34, 5)
    fine = g.tone("Metal009", 0.07)
    lines = g.scan("Scratches003", "color", 0.11).lum().step(0.02, 0.20) * scratch
    cav = g.cavity().step(0.35, 0.95) * black
    c = hexa(tint) * ((fine * 0.22 + 0.78) * (0.90 + n * 0.20))
    c = g.mix(c, hexa("f4f3ef"), (g.edge() * (0.4 + n) + lines * 0.4 + g.hand() * 0.25).clip() * 0.6)
    c = g.mix(c, hexa("5a544e"), g.noise(12, 4).step(0.55, 0.85) * black * 0.40)
    c = g.mix(c, hexa("2c2926"), cav * 0.85)
    return c, rough + (n - 0.5) * 0.16 + cav * 0.25 - g.edge() * 0.06, 1.0 - dull - cav * 0.4, lines * -0.00002 + n * 0.00004


variant("silver_old", "argent", tint="9f9c94", rough=0.40, black=1.0, scratch=1.0, dull=0.14)
variant("silver_new", "argent", tint="c9c9c8", rough=0.27, black=0.7, scratch=0.4, dull=0.10)
variant("birch", "wood", scan="Wood092", size=0.30, turn=True, tint=(0.88, 0.95, 0.92), sat=0.30, gloss=0.30, light=0.92)
variant("birch_old", "wood", scan="Wood092", size=0.30, turn=True, tint=(0.76, 0.82, 0.80), sat=0.32, gloss=0.46, light=0.76, crack=0.5)
variant("ice_old", "enamel", tint="4d7f92", wear=0.85)
variant("ice_new", "enamel", tint="4f9db8", wear=0.25)
variant("leather_grey", "leather", tint="6f747a", worn=0.7)
variant("frosted", "frost")
CLEAR["blown"] = ("b8e0f0", 0.05, 0.22)
CLEAR["frostlight"] = ("8ce0ff", 0.10, 0.6, 1.6)
CLEAR["scaleglass"] = ("73f2e0", 0.06, 0.5, 0.25)
CLEAR["frostdrop"] = CLEAR["frostlight"]
CLEAR["potion"] = ("6b9e3d", 0.06, 0.7, 0.1)
