"""Atlas de mèches pour les cartes de poils, de crins et de mousse pendante des créatures.

    blender -b --factory-startup -P beast_strands.py

Écrit tex/beasts/strands.png (RGBA, 8 colonnes, racine en bas) :
0-3 poils rêches, 4-7 brins de mousse et de lichen barbu. Rouge = clarté du brin, vert = profondeur, bleu = hasard.
Et tex/beasts/shell.png : hauteur et teinte des brins de mousse courte (coquilles), raccordable.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beast_kit import *

rng = np.random.default_rng(4)
W, H, COLS = 2048, 2048, 8          # drawn twice too large, then halved
CW = W // COLS
rgb = np.zeros((H, W, 3), F)
alpha = np.zeros((H, W), F)


def strand(col, xs, ws, y0, y1, shade, depth, rnd):
    """Paints one strand: centre xs and half width ws per row, from row y0 to y1 (root = row 0)."""
    n = y1 - y0
    ys = np.arange(y0, y1)
    t = np.linspace(0, 1, n)
    x = np.interp(t, np.linspace(0, 1, len(xs)), xs)
    w = np.interp(t, np.linspace(0, 1, len(ws)), ws)
    r = int(np.ceil(w.max())) + 2
    off = np.arange(-r, r + 1)
    px = np.floor(x)[:, None].astype(int) + off[None]
    d = (px + 0.5 - x[:, None]) / np.maximum(w[:, None], 0.4)
    a = np.clip((1 - np.abs(d)) * np.maximum(w[:, None], 0.6) + 0.35, 0, 1)
    ok = (px >= 3) & (px < CW - 3) & (a > 0)
    yy = np.repeat(ys[:, None], px.shape[1], 1)[ok]
    xx = px[ok] + col * CW
    a = a[ok]
    prof = (0.62 + 0.38 * np.sqrt(np.clip(1 - d[ok]**2, 0, 1))) * (1 - 0.18 * d[ok])
    root = np.repeat((0.42 + 0.58 * np.clip(np.linspace(y0, y1, n) / (H * 0.35), 0, 1))[:, None], px.shape[1], 1)[ok]
    c = np.stack([prof * shade * root, np.full(len(a), depth), np.full(len(a), rnd)], 1)
    rgb[yy, xx] = rgb[yy, xx] * (1 - a[:, None]) + c * a[:, None]
    alpha[yy, xx] = np.maximum(alpha[yy, xx], a)


for col in range(4):                 # coarse hair: clumps that split towards the tip
    clumps = rng.uniform(CW * 0.2, CW * 0.8, 6 + col)
    for i in range(120):
        z = i / 120
        c = clumps[rng.integers(len(clumps))]
        x0 = rng.uniform(CW * 0.10, CW * 0.90)
        x1 = c + rng.normal(0, 13) + (x0 - CW / 2) * 0.35
        x2 = x1 + rng.normal(0, 16)
        edge = abs(x0 - CW / 2) / (CW / 2)
        end = int(H * np.clip(rng.beta(2.2, 1.5) * (1.05 - 0.45 * edge), 0.18, 0.99))
        w = rng.uniform(2.0, 4.2)
        strand(col, [x0, x0 * 0.6 + x1 * 0.4, x1, x2], [w, w, w * 0.8, 0.3], 0, end, rng.uniform(0.45, 1.0) * (0.55 + 0.45 * z), z, rng.random())
for col in range(4, 8):              # 4-5 leafy moss, fine as a feather; 6-7 beard lichen, tangled threads
    leafy = col < 6
    knots = rng.uniform(CW * 0.22, CW * 0.78, 5)
    count = 17 if leafy else 64
    for i in range(count):
        z = i / count
        x0 = rng.uniform(CW * 0.12, CW * 0.88)
        k = knots[rng.integers(len(knots))]
        xs = [x0]
        for j in range(1, 7):        # a wandering thread, drawn to its clump
            xs.append(xs[-1] + (k - xs[-1]) * 0.22 + rng.normal(0, 9 if leafy else 13))
        edge = abs(x0 - CW / 2) / (CW / 2)
        end = min(int(H * np.clip(rng.beta(2.0, 1.6) * (1.08 - 0.4 * edge), 0.14, 0.98)), H - 4)
        sh = rng.uniform(0.5, 1.0) * (0.55 + 0.45 * z)
        rd = rng.random()
        w = rng.uniform(1.6, 2.4) if leafy else rng.uniform(1.1, 2.3)
        strand(col, xs, [w, w, w * 0.8, 0.4], 0, end, sh * (0.75 if leafy else 1.0), z, rd)
        y = 10.0
        while y < end - 12:
            t = y / end
            x = np.interp(t, np.linspace(0, 1, 7), xs)
            q = rng.choice((-1, 1))
            L = (rng.uniform(13, 30) if leafy else rng.uniform(14, 70)) * (1 - 0.5 * t)
            y1 = int(min(H - 1, y + L * rng.uniform(0.7, 1.3)))
            if y1 - int(y) > 3:
                strand(col, [x, x + q * L * 0.42, x + q * L * (0.6 if leafy else 0.45)], [1.3, 2.6, 0.5] if leafy else [1.0, 0.9, 0.35], int(y), y1, sh * rng.uniform(0.75, 1.15), z, rd)
            y += rng.uniform(5, 9) if leafy else rng.uniform(16, 44)


def half(a):
    return a.reshape(a.shape[0] // 2, 2, a.shape[1] // 2, 2, -1).mean((1, 3))


# colours bleed outside the strands so that mipmaps stay clean
fill = rgb.copy()
wgt = alpha.copy()
for r in (1, 2, 4, 8, 16, 32):
    acc = fill * wgt[..., None]
    aw = wgt.copy()
    for dy, dx in ((r, 0), (-r, 0), (0, r), (0, -r)):
        acc += np.roll(fill * wgt[..., None], (dy, dx), (0, 1))
        aw += np.roll(wgt, (dy, dx), (0, 1))
    new = acc / np.maximum(aw, 1e-4)[..., None]
    fill = np.where((wgt > 0.02)[..., None], fill, new)
    wgt = np.where(wgt > 0.02, wgt, np.minimum(aw, 0.05) * (aw > 0.001))
c = half(fill)
a = half(alpha[..., None])[..., 0]


def save(name, rgba, linear=True):
    h, w = rgba.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=True)
    im.colorspace_settings.name = "Non-Color"
    im.alpha_mode = "STRAIGHT"
    im.pixels.foreach_set(np.asarray(rgba, F).ravel())
    out = GAME / "tex" / "beasts" / f"{name}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    im.filepath_raw = str(out)
    im.file_format = "PNG"
    im.save()
    log(out, out.stat().st_size // 1024, "ko")


save("strands", np.dstack([c, a]))          # converti en strands.webp sans perte par beast_details.py

# short moss and velvet: each cell is one strand, R = its height, G = radial profile, B = random tint
n, cells_n = 256, 40
gy, gx = np.mgrid[0:n, 0:n] / n * cells_n
best = np.full((n, n), 9.0)
hgt = np.zeros((n, n))
rnd = np.zeros((n, n))
J = rng.random((cells_n, cells_n, 4))
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1):
        iy, ix = (np.floor(gy).astype(int) + dy), (np.floor(gx).astype(int) + dx)
        q = J[iy % cells_n, ix % cells_n]
        d = np.hypot(iy + q[..., 0] - gy, ix + q[..., 1] - gx)
        m = d < best
        best = np.where(m, d, best)
        hgt = np.where(m, q[..., 2], hgt)
        rnd = np.where(m, q[..., 3], rnd)
save("shell", np.dstack([0.35 + 0.65 * hgt, np.clip(1 - best / 0.85, 0, 1), rnd, np.ones((n, n))]))
