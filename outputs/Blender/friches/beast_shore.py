"""Ce qui pousse sur l'épave du Porte-Épave et sur les crabes des algues : oyats, varech, laitue de mer, anémones, moules.

    blender -b --factory-startup -P beast_shore.py

Écrit models/beasts/shore.glb (un maillage par plante, origine au pied, +Y vers le haut ; couleur R = souplesse,
G = hasard) et tex/beasts/p_shore.webp (couleur + découpe, peinte ici). Le varech et la laitue pendent : leur +Y est
la direction de la chute.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beast_kit import *

TEX = GAME / "tex" / "beasts"
W, H = 1024, 512
rng = np.random.default_rng(5)
rgb = np.zeros((H, W, 3), F)
alpha = np.ones((H, W), F)
CELL = {"blade": (0, 96), "dry": (96, 192), "wrack": (192, 448), "ulva": (448, 640), "tent": (640, 736), "column": (736, 864), "mussel": (864, 1024)}


def grid(name):
    a, b = CELL[name]
    x = (np.arange(b - a) + 0.5) / (b - a)
    y = (np.arange(H) + 0.5) / H
    X, Y = np.meshgrid(x, y)
    return slice(a, b), X.astype(F), Y.astype(F)


def nz(X, Y, fx, fy, o=0.0, oct_=4):
    p = np.stack([X.ravel() * fx + o, Y.ravel() * fy + o * 0.7, np.full(X.size, o, F)], 1)
    return fbm(p, 1.0, oct_).reshape(X.shape)


def mixc(a, b, t):
    return np.array(a, F) * (1 - t[..., None]) + np.array(b, F) * t[..., None]


for name, root, mid, tip in (("blade", (0.44, 0.40, 0.22), (0.30, 0.38, 0.17), (0.55, 0.52, 0.29)), ("dry", (0.42, 0.34, 0.20), (0.62, 0.52, 0.31), (0.72, 0.62, 0.42))):
    s, X, Y = grid(name)
    c = mixc(root, mid, smooth(0.0, 0.30, Y))
    c = c * (1 - smooth(0.65, 1.0, Y))[..., None] + np.array(tip, F) * smooth(0.65, 1.0, Y)[..., None]
    c *= (0.86 + 0.20 * np.cos(X * 2 * np.pi * 5) * 0.5 + 0.22 * nz(X, Y, 9, 5, 1.0))[..., None] * (1 - 0.25 * np.exp(-((X - 0.5) / 0.05)**2))[..., None]
    rgb[:, s] = c

s, X, Y = grid("wrack")                          # two bladed fronds side by side, midrib, wavy edge, bladders
for k in range(2):
    q = (X >= k * 0.5) & (X < k * 0.5 + 0.5)
    u = (X - k * 0.5) * 2 - 0.5
    lobes = 0.30 + 0.10 * np.sin(Y * 21 + k * 2) + 0.055 * np.sin(Y * 47 + k) + 0.05 * nz(X, Y, 6, 14, 3.0 + k)
    wide = lobes * smooth(-0.02, 0.10, Y) * (0.55 + 0.45 * smooth(1.0, 0.86, Y))
    fork = np.where(Y > 0.62, np.abs(np.abs(u) - 0.21 * smooth(0.62, 0.95, Y)) - 0.19 * smooth(1.0, 0.75, Y) - 0.02, np.abs(u) - wide)
    a = smooth(0.02, -0.01, np.where(Y > 0.62, np.maximum(fork, np.abs(u) - 0.45), fork))
    c = mixc((0.115, 0.085, 0.022), (0.275, 0.180, 0.040), np.clip(0.5 + 0.9 * nz(X, Y, 5, 8, 6.0) + 0.5 * np.abs(u), 0, 1))
    c = mixc((0.060, 0.045, 0.014), (1, 1, 1), np.zeros_like(X)) * np.exp(-(u / 0.045)**2)[..., None] * 0.8 + c * (1 - 0.8 * np.exp(-(u / 0.045)**2))[..., None]
    for j in range(7):
        for sgn in (-1, 1):
            d = np.hypot((u - sgn * 0.17) * 0.25, (Y - 0.12 - j * 0.125))
            m_ = smooth(0.026, 0.018, d) * (a > 0.4)
            c = c * (1 - m_[..., None]) + (np.array((0.36, 0.27, 0.07), F) * (0.7 + 0.6 * smooth(0.026, 0.0, d))[..., None]) * m_[..., None]
    rgb[:, s] = np.where(q[..., None], c, rgb[:, s])
    alpha[:, s] = np.where(q, a, alpha[:, s])

s, X, Y = grid("ulva")
u = X - 0.5
edge = 0.36 + 0.05 * np.sin(Y * 57) + 0.10 * nz(X, Y, 9, 22, 9.0)
alpha[:, s] = smooth(0.02, -0.02, np.abs(u) - edge * smooth(-0.02, 0.18, Y) * smooth(1.04, 0.80, Y))
c = mixc((0.070, 0.130, 0.022), (0.165, 0.240, 0.050), np.clip(0.5 + 1.1 * nz(X, Y, 6, 9, 12.0), 0, 1))
rgb[:, s] = c * (0.85 + 0.3 * np.clip(np.abs(nz(X, Y, 14, 20, 15.0)) * 4, 0, 1))[..., None]

s, X, Y = grid("tent")
c = mixc((0.27, 0.070, 0.055), (0.46, 0.255, 0.185), smooth(0.0, 0.75, Y))
rgb[:, s] = c * (1 - smooth(0.86, 0.97, Y))[..., None] + np.array((0.40, 0.17, 0.28), F) * smooth(0.86, 0.97, Y)[..., None]
s, X, Y = grid("column")
c = mixc((0.150, 0.022, 0.022), (0.300, 0.060, 0.042), 0.5 + 0.5 * np.cos(X * 2 * np.pi * 9 + nz(X, Y, 3, 4, 2.0) * 3))
rgb[:, s] = c * (0.8 + 0.5 * Y)[..., None]
s, X, Y = grid("mussel")
g = 0.5 + 0.5 * np.sin((Y + 0.05 * nz(X, Y, 3, 2, 8.0)) * 95)
c = mixc((0.022, 0.026, 0.045), (0.080, 0.090, 0.150), g * smooth(0.0, 0.8, Y))
rgb[:, s] = c + np.array((0.20, 0.14, 0.09), F) * (smooth(0.55, 0.8, nz(X, Y, 8, 8, 21.0) + 0.5) * 0.5)[..., None]

a0 = (alpha > 0.5).astype(F)                      # the colours run under the cut-outs, for clean mipmaps
fill, wgt = rgb * a0[..., None], a0.copy()
for r in (1, 2, 4, 8, 16, 32):
    acc, aw = fill.copy(), wgt.copy()
    for d in ((r, 0), (-r, 0), (0, r), (0, -r)):
        acc += np.roll(fill, d, (0, 1))
        aw += np.roll(wgt, d, (0, 1))
    new = acc / np.maximum(aw, 1e-5)[..., None]
    q = wgt < 0.5
    fill[q] = new[q] * (aw[q] > 0)[..., None]
    wgt = np.maximum(wgt, (aw > 0).astype(F))
srgb = np.where(fill <= 0.0031308, fill * 12.92, 1.055 * np.maximum(fill, 1e-6)**(1 / 2.4) - 0.055)
im = bpy.data.images.new("shore", W, H, alpha=True)
im.alpha_mode = "STRAIGHT"
im.pixels.foreach_set(np.dstack([np.clip(srgb, 0, 1), alpha]).astype(F).ravel())
im.filepath_raw = str(TEX / "p_shore.webp")
im.file_format = "WEBP"
im.save(quality=90)

reset()
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def uv_of(name, u, v):
    a, b = CELL[name]
    return (a + 2 + (b - a - 4) * u) / W, 0.004 + 0.992 * v


class Build:
    def __init__(s):
        s.v, s.f, s.uv, s.c = [], [], [], []

    def ribbon(s, pts, widths, side, cell, u0=0.0, u1=1.0, bend=1.0, rnd=0.5, cup=0.0):
        b, n = len(s.v), len(pts)
        g = unit(np.gradient(np.array(pts, F), axis=0))
        for i, (p, w) in enumerate(zip(pts, widths)):
            t = i / (n - 1)
            sd = side - g[i] * float(np.dot(side, g[i]))
            sd = sd / max(np.linalg.norm(sd), 1e-5)
            up = np.cross(sd, g[i])
            for k, u in ((-1, u0), (1, u1)):
                s.v.append(p + sd * w * k * 0.5 + up * cup * w)
                s.uv.append(uv_of(cell, u, t))
                s.c.append((t**1.5 * bend, rnd, 0, 1))
        for i in range(n - 1):
            a = b + i * 2
            s.f += [(a, a + 1, a + 3), (a, a + 3, a + 2)]

    def tube(s, pts, radii, sides, cell, bend=1.0, rnd=0.5, base=0.0):
        t = tube_mesh(pts, radii, sides, len(pts))
        b = len(s.v)
        s.v += list(t.v)
        s.uv += [uv_of(cell, a, v) for a, v in t.uv]
        s.c += [(base + (v**1.4) * bend, rnd, 0, 1) for _, v in t.uv]
        for q in t.f:
            s.f += [(q[0] + b, q[1] + b, q[2] + b), (q[0] + b, q[2] + b, q[3] + b)]

    def object(s, name):
        m = Mesh(np.array(s.v, F), np.array(s.f, np.int64))
        m.uv = np.array(s.uv, F)
        o = with_uv(m, name)
        vcol(o, np.array(s.c, F))
        log(name, len(s.f), "triangles")
        return o


obs = []
for name, seed, n, tall in (("oyat_a", 1, 54, 0.95), ("oyat_b", 2, 34, 0.66)):       # marram grass: stiff, arched, straw-coloured
    rng = np.random.default_rng(seed)
    b = Build()
    for i in range(n):
        a, r = rng.random() * 6.283, 0.09 * math.sqrt(rng.random()) * tall
        d = V = np.array([math.cos(a), 0, math.sin(a)], F)
        L = tall * rng.uniform(0.55, 1.05)
        out = rng.uniform(0.10, 0.62)
        pts, p, ang = [], d * r, 0.12 + out * 0.3
        for k in range(6):
            pts.append(p.copy())
            ang += out * 0.42 * (0.4 + k * 0.35)
            p = p + (np.array([0, math.cos(ang), 0], F) + d * math.sin(ang)) * L / 5
        w = rng.uniform(0.013, 0.021) * (0.6 + 0.4 * tall)
        b.ribbon(pts, [w, w * 1.05, w * 0.95, w * 0.75, w * 0.45, 0.001], np.array([-math.sin(a), 0.15 * rng.normal(), math.cos(a)], F), "dry" if rng.random() < 0.38 else "blade", 0.05, 0.95, 0.85, rng.random(), 0.25)
    for i in range(4 if tall > 0.8 else 2):          # ears
        a = rng.random() * 6.283
        d = np.array([math.cos(a), 0, math.sin(a)], F)
        up = np.array([0, 1, 0], F)
        L = tall * rng.uniform(1.0, 1.2)
        pts = [d * 0.03, d * 0.07 + up * L * 0.4, d * 0.13 + up * L * 0.72, d * 0.17 + up * L * 0.86, d * 0.22 + up * L * 1.0]
        b.tube(pts, [0.0035, 0.003, 0.004, 0.012, 0.002], 5, "dry", 0.9, rng.random())
    obs.append(b.object(name))
for name, seed, n, cell, L0, w0 in (("wrack_a", 3, 11, "wrack", 0.78, 0.115), ("wrack_b", 4, 7, "wrack", 0.46, 0.095), ("ulva_a", 5, 9, "ulva", 0.46, 0.085)):
    rng = np.random.default_rng(seed)
    b = Build()
    for i in range(n):
        a = rng.random() * 6.283
        d = np.array([math.cos(a), 0, math.sin(a)], F)
        L = L0 * rng.uniform(0.55, 1.1)
        side = unit(np.array([-math.sin(a), 0, math.cos(a)], F) + d * rng.normal(0, 0.4))
        pts, segs = [], 7
        for k in range(segs):
            t = k / (segs - 1)
            pts.append(d * (0.03 + 0.10 * L0 * math.sin(t * 2.2) + 0.018 * math.sin(t * 9 + i)) + np.array([0, L * t, 0], F) + side * 0.03 * math.sin(t * 6 + i * 2))
        w = w0 * rng.uniform(0.7, 1.2)
        k = rng.integers(0, 2)
        b.ribbon(pts, [w * q for q in (0.35, 0.8, 1.0, 1.05, 1.0, 0.95, 0.7)], side, cell, 0.5 * k if cell == "wrack" else 0.0, 0.5 * k + 0.5 if cell == "wrack" else 1.0, 1.0, rng.random(), 0.10 * rng.normal())
    obs.append(b.object(name))
rng = np.random.default_rng(6)
b = Build()                                           # open anemone, 0.2 m across
up = np.array([0, 1, 0], F)
b.tube([up * -0.01, up * 0.03, up * 0.08, up * 0.115, up * 0.12], [0.080, 0.056, 0.052, 0.068, 0.030], 14, "column", 0.12, 0.5)
for i in range(44):
    row = i % 3
    a = i * 2.399
    d = np.array([math.cos(a), 0, math.sin(a)], F)
    r0 = (0.062, 0.050, 0.036)[row]
    out = (0.95, 0.55, 0.20)[row] + rng.normal(0, 0.12)
    L = rng.uniform(0.075, 0.115)
    p0 = d * r0 + up * 0.112
    p1 = p0 + (d * out + up * (1.1 - 0.5 * out)) * L * 0.45
    p2 = p1 + (d * out * 1.2 + up * (0.6 - 0.7 * out)) * L * 0.45
    b.tube([p0, p1, p2], [0.0085, 0.0068, 0.0030], 5, "tent", 0.5, rng.random(), 0.15)
obs.append(b.object("anem_a"))
b = Build()                                           # closed: a glossy red lump
b.tube([up * -0.01, up * 0.025, up * 0.060, up * 0.078, up * 0.066], [0.066, 0.068, 0.050, 0.020, 0.006], 14, "column", 0.02, 0.5)
obs.append(b.object("anem_b"))
b = Build()
for i in range(15):
    a, r = rng.random() * 6.283, 0.11 * math.sqrt(rng.random())
    foot = np.array([math.cos(a) * r, 0, math.sin(a) * r], F)
    d = unit(np.array([math.cos(a) * 0.6 * r / 0.11 + rng.normal(0, 0.25), 1.0, math.sin(a) * 0.6 * r / 0.11 + rng.normal(0, 0.25)], F))
    L = rng.uniform(0.065, 0.105)
    t = tube_mesh([foot, foot + d * L * 0.4, foot + d * L * 0.8, foot + d * L], [0.008, L * 0.23, L * 0.22, L * 0.05], 8, 7, flat=0.62, up=(math.cos(a * 3), 0, math.sin(a * 3)))
    n0 = len(b.v)
    b.v += list(t.v)
    b.uv += [uv_of("mussel", p, q) for p, q in t.uv]
    b.c += [(0.0, rng.random(), 0, 1)] * len(t.v)
    for q in t.f:
        b.f += [(q[0] + n0, q[1] + n0, q[2] + n0), (q[0] + n0, q[2] + n0, q[3] + n0)]
obs.append(b.object("mussel_a"))
select(*obs)
out = GAME / "models" / "beasts" / "shore.glb"
bpy.ops.export_scene.gltf(filepath=str(out), export_format="GLB", use_selection=True, export_yup=True, export_materials="NONE", export_tangents=True, export_normals=True,
                          export_texcoords=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_animations=False)
log("export", out, out.stat().st_size // 1024, "ko ;", (TEX / "p_shore.webp").stat().st_size // 1024, "ko")
