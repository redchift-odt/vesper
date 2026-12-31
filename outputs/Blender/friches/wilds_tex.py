"""Textures of Le Berceau and Les Serres (Pillow, numpy), written to tex/wilds/.

    python wilds_tex.py [bark fibre moss palmier palm signs]
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
CC0 = HERE.parents[2] / "work" / "cc0"
OUT = HERE.parent.parent / "VesperGodot" / "friches" / "tex" / "wilds"
sys.path.insert(0, str(HERE))


def scan(name, size, sat=1.0, gain=1.0, shade=0.5):
    f = lambda k, m: Image.open(CC0 / "textures" / f"{name}_1k" / f"{name}_{k}.jpg").convert(m).resize((size, size), Image.LANCZOS)
    color, arm, nor = np.asarray(f("Diffuse", "RGB"), np.float32) / 255, f("arm", "RGB").split(), f("nor_gl", "RGB").split()
    disp = Image.open(CC0 / "textures" / f"{name}_1k" / f"{name}_Displacement.jpg")
    if disp.mode.startswith("I"):
        disp = disp.point(lambda v: v / 256)
    height = ImageOps.autocontrast(disp.convert("L").resize((size, size), Image.LANCZOS), cutoff=0.5)
    g = color @ [0.3, 0.55, 0.15]
    color = (g[..., None] + (color - g[..., None]) * sat) * gain * (1 - shade + shade * np.asarray(arm[0], np.float32) / 255)[..., None]
    return Image.fromarray((color.clip(0, 1) * 255).astype(np.uint8)), Image.merge("RGB", (nor[0], nor[1], height))


def put(name, color, relief, q=80, qn=84):
    OUT.mkdir(parents=True, exist_ok=True)
    a, b = OUT / f"{name}.webp", OUT / f"{name}_n.jpg"
    color.save(a, quality=q, method=6)
    relief.save(b, quality=qn, optimize=True)
    lum = ((np.asarray(color.convert("RGB"), np.float32) / 255) ** 2.2 @ [0.3, 0.55, 0.15]).mean()
    print(f"{name}: {(a.stat().st_size + b.stat().st_size) / 1024:.0f} Ko, luminance {lum:.3f}")


def bark():
    put("bark", *scan("bark_brown_02", 1024, 0.8, 1.05, 0.6))


def fibre():
    put("fibre", *scan("bark_willow_02", 512, 0.7, 1.0, 0.5))


def moss():
    """Forest moss of ambientCG (Moss001), greener, its dead leaves faded; height in the blue of the relief."""
    d = CC0 / "acg" / "Moss001_1K"
    f = lambda k, m: Image.open(d / f"Moss001_1K-JPG_{k}.jpg").convert(m).resize((1024, 1024), Image.LANCZOS)
    c, ao, n = np.asarray(f("Color", "RGB"), np.float32) / 255, np.asarray(f("AmbientOcclusion", "L"), np.float32) / 255, f("NormalGL", "RGB").split()
    h = np.asarray(ImageOps.autocontrast(Image.open(d / "Moss001_1K-JPG_Displacement.jpg").convert("L").resize((1024, 1024)), cutoff=0.5), np.float32) / 255
    g = c @ [0.3, 0.55, 0.15]
    red = np.clip((c[..., 0] - c[..., 1]) * 5 + 0.15, 0, 1)[..., None]
    green = g[..., None] * np.array([0.92, 1.12, 0.42], np.float32)
    c = c * 0.45 + green * 0.55
    c = c * (1 - red * 0.55) + green * red * 0.55 * 0.8
    c = c * (0.45 + 0.55 * ao[..., None]) * (0.72 + 0.5 * h[..., None])
    put("moss", Image.fromarray((c.clip(0, 1) * 255).astype(np.uint8)), Image.merge("RGB", (n[0], n[1], Image.fromarray((h * 255).astype(np.uint8)))), 68, 62)


def palmier():
    put("palmier", *scan("palm_tree_bark", 512, 0.8, 0.95, 0.5))


def broad(W, H, rng, shape, cuts, holes, base, edge, slope=0.20):
    """A broad leaf painted pixel by pixel (banana, monstera): blade split along its veins. -> rgb, normal, alpha"""
    yy, xx = np.meshgrid(np.arange(H * 2), np.arange(W * 2), indexing="ij")
    t = 1 - (yy / (H * 2) - 0.015) / 0.97
    u = (xx / (W * 2) - 0.5) * 2 + 0.03 * np.sin(t * 5)
    a = np.abs(u)
    side = np.where(u > 0, 1, 0)
    from scipy.interpolate import PchipInterpolator
    w = np.where((t > shape[0][0]) & (t < shape[-1][0]), PchipInterpolator(*zip(*shape))(t.clip(shape[0][0], shape[-1][0])), 0)
    v = t - a * slope
    inside = a < w * (1 + 0.012 * np.sin(v * 150 + side))
    worn = np.zeros_like(t)
    for s in (0, 1):
        for v0, dv, depth in cuts(rng):
            k = np.clip((a / np.maximum(w, 1e-3) - depth) / (1 - depth), 0, 1)
            gap = np.abs(v - v0) - dv * k ** 0.6
            inside &= ~((side == s) & (gap < 0) & (k > 0))
            worn = np.maximum(worn, (side == s) * np.clip(1 - gap / 0.008, 0, 1) * (k > 0) * 0.9)
        for v0, c, rv, ru in holes(rng):
            q = ((v - v0) / rv) ** 2 + ((a / np.maximum(w, 1e-3) - c) / ru) ** 2
            inside &= ~((side == s) & (q < 1))
    worn = np.maximum(worn, np.clip((a / np.maximum(w, 1e-3) - 0.93) * 12, 0, 1) * 0.7)
    rough = lambda n: np.asarray(Image.fromarray((rng.random((n, n)) * 255).astype(np.uint8)).resize((W * 2, H * 2), Image.BICUBIC), np.float32) / 255
    big, fine = rough(9), rough(120)
    vein = np.cos(v * 2 * np.pi * 46)
    rib = np.clip(1 - a / (0.030 * (1.15 - t)), 0, 1)
    c = base * (0.80 + 0.30 * big + 0.12 * fine)[..., None] * (0.95 + 0.07 * vein)[..., None] * np.where(u > 0, 1.08, 0.90)[..., None]
    old = np.clip(worn * (0.4 + big) + np.clip(big * 1.5 - 1.05, 0, 1), 0, 1)[..., None]
    c = c * (1 - old) + edge * (0.7 + 0.5 * fine[..., None]) * old
    c = np.where(rib[..., None] > 0, c * (1 - 0.8 * rib[..., None]) + np.array([0.50, 0.52, 0.27]) * 0.8 * rib[..., None], c)
    stalk = (a < 0.022) & (t < 0.20) & (t > 0)
    alpha = (inside | stalk).astype(np.float32)
    nx = np.where(u > 0, 0.22, -0.22) - 0.10 * np.sin(v * 2 * np.pi * 46) * np.sign(u) * slope
    ny = 0.26 * np.sin(v * 2 * np.pi * 46)
    n = np.stack([nx, ny, np.ones_like(nx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    half = lambda im: im.reshape(H, 2, W, 2, -1).mean((1, 3))
    m = half(alpha)
    return half(c * alpha[..., None]) / np.maximum(m, 0.05), half(n), m[..., 0]


def palm():
    """Two feathered fronds (left: full, right: torn and yellowing), rib along v, foot at the bottom of the picture,
    then a banana leaf and a monstera leaf.
    Each leaflet is a folded blade: light on one half, shade on the other, dry at its tip."""
    from pack_plants import spread
    K, W, H = 3, 512, 1024
    rng = np.random.default_rng(4)
    col, nor, alp = Image.new("RGB", (W * 2 * K, H * K), (58, 70, 34)), Image.new("RGB", (W * 2 * K, H * K), (128, 128, 255)), Image.new("L", (W * 2 * K, H * K), 0)
    dc, dn, da = ImageDraw.Draw(col), ImageDraw.Draw(nor), ImageDraw.Draw(alp)

    def shade(rgb, k):
        return tuple(int(np.clip(c * k, 0, 1) * 255) for c in rgb)

    for side in range(2):
        cx, count = W * side + W / 2, 58
        order = [(i, s) for i in range(count) for s in (-1, 1)]
        for i, s in order:
            t = (i + 0.5 + rng.uniform(-0.25, 0.25)) / count
            if side and rng.random() < 0.20:
                continue
            y = H * (0.965 - 0.90 * t)
            L = W * 0.475 * np.interp(t, [0, 0.10, 0.40, 0.75, 1], [0.42, 0.80, 1.0, 0.80, 0.42]) * rng.uniform(0.88, 1.03)
            if side and rng.random() < 0.18:
                L *= rng.uniform(0.35, 0.7)
            lift = np.radians(np.interp(t, [0, 1], [14, 66]) + rng.normal() * 3.5)
            droop = rng.uniform(0.10, 0.30)
            wide = np.interp(t, [0, 0.3, 1], [6.5, 8.6, 5.5]) * rng.uniform(0.85, 1.1)
            u = np.linspace(0, 1, 15)
            ang = lift - droop * u * 1.6
            px = cx + s * np.concatenate([[0], np.cumsum(np.cos(ang[:-1]) * np.diff(u) * L)])
            py = y - np.concatenate([[0], np.cumsum(np.sin(ang[:-1]) * np.diff(u) * L)])
            half = wide * np.interp(u, [0, 0.06, 0.35, 0.8, 1], [0.35, 0.62, 1.0, 0.62, 0.02])
            nx, ny = -np.sin(ang) * s, -np.cos(ang)
            dry = rng.random() < (0.30 if side else 0.04)
            base = np.array([0.34, 0.42, 0.17]) * rng.uniform(0.78, 1.18) * (1 + rng.normal(size=3) * 0.04)
            old = np.array([0.47, 0.38, 0.19]) * rng.uniform(0.8, 1.1)
            for j in range(14):
                k = (u[j] + u[j + 1]) / 2
                brown = 1.0 if dry else np.clip((k - rng.uniform(0.84, 0.95)) * 8, 0, 1)
                c = base * (1 - brown) + old * brown
                for h, light in ((1, 1.12), (-1, 0.80)):
                    quad = [(px[j], py[j]), (px[j + 1], py[j + 1]), (px[j + 1] + nx[j + 1] * half[j + 1] * h, py[j + 1] + ny[j + 1] * half[j + 1] * h), (px[j] + nx[j] * half[j] * h, py[j] + ny[j] * half[j] * h)]
                    quad = [(a * K, b * K) for a, b in quad]
                    dc.polygon(quad, fill=shade(c, light * (0.80 + 0.28 * k)))
                    v = np.array([nx[j] * h * 0.55, -ny[j] * h * 0.55, 0.83])
                    dn.polygon(quad, fill=tuple(int(q * 127 + 128) for q in v / np.linalg.norm(v)))
                    da.polygon(quad, fill=255)
            line = [(a * K, b * K) for a, b in zip(px, py)]
            dc.line(line[:12], fill=shade(base, 1.45), width=2)
        for j in range(120):
            t0, t1 = j / 120, (j + 1) / 120
            w = 6.2 * (1 - t0) ** 0.8 + 1.0
            for h, light in ((-1, 0.75), (1, 1.05)):
                box = [cx * K, (H * (0.995 - 0.955 * t1)) * K, (cx + h * w) * K, (H * (0.995 - 0.955 * t0)) * K + 1]
                box = [min(box[0], box[2]), box[1], max(box[0], box[2]), box[3]]
                dc.rectangle(box, fill=shade(np.array([0.46, 0.44, 0.22]) * (1 - 0.25 * t0), light))
                dn.rectangle(box, fill=(128 + h * 70, 128, 225))
                da.rectangle(box, fill=255)
    small = lambda im: np.asarray(im.resize((W * 2, H), Image.LANCZOS), np.float32) / 255
    a = small(alp)
    # Colours are averaged with the background on the edges: take that share back, then let them bleed outwards.
    back = np.array([58, 70, 34], np.float32) / 255
    rgb = np.where(a[..., None] > 0.05, (small(col) - back * (1 - a[..., None])) / np.maximum(a[..., None], 0.05), 0).clip(0, 1)
    even = lambda r, n, depth, width: [((k + r.uniform(0.2, 0.8)) / n * 1.02 - 0.02, width * r.uniform(0.5, 1.5), np.clip(depth + r.normal() * 0.18, 0.12, 0.92)) for k in range(n)]
    c1, n1, a1 = broad(W, H, rng, [(0.10, 0), (0.13, 0.20), (0.22, 0.42), (0.45, 0.56), (0.72, 0.52), (0.90, 0.30), (0.975, 0.10), (1.0, 0)],
                       lambda r: even(r, 13, 0.45, 0.010), lambda r: [], np.array([0.27, 0.42, 0.12]), np.array([0.42, 0.32, 0.13]))
    c2, n2, a2 = broad(W, H, rng, [(0.10, 0.10), (0.12, 0.50), (0.18, 0.80), (0.34, 0.94), (0.55, 0.84), (0.76, 0.56), (0.92, 0.22), (1.0, 0)],
                       lambda r: [(0.10 + 0.105 * k, 0.020, 0.42 + 0.05 * r.normal()) for k in range(8)], lambda r: [(0.155 + 0.105 * k, 0.21, 0.016, 0.07) for k in range(6)],
                       np.array([0.15, 0.31, 0.10]), np.array([0.28, 0.30, 0.10]), slope=0.34)
    rgb = np.concatenate([rgb, c1, c2], 1)
    n2d = np.concatenate([small(nor), n1 * 0.5 + 0.5, n2 * 0.5 + 0.5], 1)
    a = np.concatenate([a, a1, a2], 1).astype(np.float32)
    rgb = spread(rgb.astype(np.float32), a)
    grain = np.asarray(Image.fromarray((rng.random((H // 2, W * 2)) * 255).astype(np.uint8)).resize((W * 4, H), Image.BICUBIC), np.float32) / 255
    rgb = rgb * (0.90 + 0.20 * grain[..., None])
    im = Image.fromarray((np.dstack([rgb, a]).clip(0, 1) * 255).astype(np.uint8), "RGBA")
    OUT.mkdir(parents=True, exist_ok=True)
    im.save(OUT / "palm.webp", quality=80, method=6, alpha_quality=80, exact=True)
    Image.fromarray((n2d.clip(0, 1) * 255).astype(np.uint8)).save(OUT / "palm_n.webp", quality=78, method=6)
    print("palm:", (OUT / "palm.webp").stat().st_size // 1024, "+", (OUT / "palm_n.webp").stat().st_size // 1024, "Ko")


def signs():
    """Road signs of a motorway that never existed: eight panels on one sheet, sun-bleached and rusting."""
    S, K = 1024, 2
    im = Image.new("RGB", (S * K, S * K), (90, 92, 88))
    d = ImageDraw.Draw(im)
    blue, green, white, cream, brown = (34, 66, 112), (28, 84, 62), (226, 226, 214), (214, 204, 172), (98, 62, 38)
    font = lambda s: ImageFont.truetype("bahnschrift.ttf", int(s * K))      # drawn once into the picture

    def panel(x, y, w, h, bg, edge=white, r=18):
        d.rounded_rectangle([x * K, y * K, (x + w) * K, (y + h) * K], r * K, fill=bg)
        d.rounded_rectangle([(x + 9) * K, (y + 9) * K, (x + w - 9) * K, (y + h - 9) * K], (r - 6) * K, outline=edge, width=5 * K)

    def text(x, y, s, size, fill=white, anchor="ls", hand=False):
        d.text((x * K, y * K), s, font=ImageFont.truetype("segoeprb.ttf", int(size * K)) if hand else font(size), fill=fill, anchor=anchor, stroke_width=K, stroke_fill=fill)

    def arrow(x, y, deg, L=62, fill=white, w=13):
        a = np.radians(deg)
        u, n = np.array([np.cos(a), -np.sin(a)]), np.array([np.sin(a), np.cos(a)])
        p = np.array([x, y], float)
        d.line([tuple((p - u * L / 2) * K), tuple((p + u * L * 0.35) * K)], fill=fill, width=w * K)
        d.polygon([tuple((p + u * L * 0.62) * K), tuple((p + u * L * 0.12 + n * L * 0.32) * K), tuple((p + u * L * 0.12 - n * L * 0.32) * K)], fill=fill)
    # Gantry (0, 0, 1024, 300): three directions.
    panel(0, 0, 1024, 300, blue)
    text(60, 98, "Les Halles", 62)
    text(60, 178, "Port-Azur", 62)
    text(60, 258, "Beffroi-les-Landes", 62)
    text(960, 98, "4", 62, anchor="rs")
    text(960, 178, "11", 62, anchor="rs")
    text(960, 258, "9", 62, anchor="rs")
    # Exit (0, 310, 600, 260)
    panel(0, 310, 600, 260, green)
    text(48, 396, "Sortie 7", 58, cream)
    text(48, 470, "Les Serres", 58)
    text(48, 540, "Verger clos", 46)
    arrow(512, 456, 45, 110)
    # Rest area (610, 310, 414, 260)
    panel(610, 310, 414, 260, blue)
    text(817, 420, "Aire des", 52, anchor="ms")
    text(817, 488, "Fougères", 52, anchor="ms")
    text(817, 546, "2 km", 40, cream, "ms")
    # Speed, kilometre post, works, forest warning
    d.ellipse([10 * K, 590 * K, 220 * K, 800 * K], fill=(168, 42, 34))
    d.ellipse([38 * K, 618 * K, 192 * K, 772 * K], fill=white)
    text(115, 722, "110", 74, (30, 30, 30), "ms")
    panel(240, 590, 180, 210, blue, r=12)
    text(330, 670, "A 9", 50, anchor="ms")
    text(330, 760, "218", 62, anchor="ms")
    d.polygon([(545 * K, 590 * K), (660 * K, 796 * K), (430 * K, 796 * K)], fill=(168, 42, 34))
    d.polygon([(545 * K, 636 * K), (622 * K, 776 * K), (468 * K, 776 * K)], fill=white)
    d.line([(545 * K, 680 * K), (545 * K, 768 * K)], fill=(30, 30, 30), width=9 * K)
    for y, w in ((736, 34), (712, 26), (690, 16)):
        d.polygon([((545 - w) * K, (y + 14) * K), ((545 + w) * K, (y + 14) * K), (545 * K, (y - 16) * K)], fill=(30, 30, 30))
    panel(680, 590, 344, 210, brown, cream)
    text(852, 668, "Futaie du", 48, cream, "ms")
    text(852, 728, "Berceau", 52, cream, "ms")
    text(852, 778, "arbres millénaires", 28, cream, "ms")
    # Plank painted by hand (0, 810, 1024, 100), arrow of the hunters (0, 920, 500, 104)
    d.rectangle([0, 810 * K, S * K, 910 * K], fill=(112, 88, 60))
    text(512, 882, "ici la route appartient aux arbres", 50, cream, "ms", True)
    d.rectangle([0, 920 * K, 500 * K, S * K], fill=(104, 80, 54))
    text(210, 992, "les Cabanes", 48, cream, "ms", True)
    arrow(430, 974, 0, 74, cream)
    d.rectangle([510 * K, 920 * K, S * K, S * K], fill=(120, 116, 104))
    a = np.asarray(im.resize((S, S), Image.LANCZOS), np.float32) / 255
    rng = np.random.default_rng(3)
    blur = lambda n, z: np.asarray(Image.fromarray((rng.random((n, n)) * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC), np.float32) / 255
    grain, blot = blur(260, 0), blur(22, 0)
    streak = np.asarray(Image.fromarray((rng.random((10, 190)) * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC), np.float32) / 255
    g = a.mean(-1, keepdims=True)
    a = (g + (a - g) * 0.62) * 0.80 + 0.05                                       # years of sun
    rust = np.clip((blot * 0.55 + streak * 0.35 + grain * 0.35 - 0.80) * 4, 0, 1)[..., None]
    a = a * (1 - rust) + np.array([0.20, 0.095, 0.045]) * (0.6 + 0.8 * grain[..., None]) * rust
    a *= (0.72 + 0.28 * blur(60, 0))[..., None]
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8)).save(OUT / "signs.webp", quality=82, method=6)
    print("signs:", (OUT / "signs.webp").stat().st_size // 1024, "Ko")


def glycine():
    """Wisteria: four hanging clusters (upper row), four sprays of leaves (lower row), drawn petal by petal."""
    from pack_plants import spread
    C, K = 256, 3
    n = C * K
    rng = np.random.default_rng(12)
    sheet, relief = Image.new("RGBA", (C * 4, C * 2)), Image.new("RGB", (C * 4, C * 2), (128, 128, 255))
    lum = lambda c, k: tuple(int(np.clip(v * k, 0, 1) * 255) for v in c)

    def petal(d, h, x, y, a, l, w, color, z, fold=True):
        """Pointed oval at (x, y) along the angle a; h receives the height."""
        t = np.linspace(0, np.pi, 9)
        px, py = l * (1 - np.cos(t)) / 2, w / 2 * np.sin(t) ** 0.8
        q = np.concatenate([np.stack([px, py], 1), np.stack([px, -py], 1)[::-1]])
        ca, sa = np.cos(a), np.sin(a)
        r = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in q]
        d.polygon(r, fill=lum(color, 1.0))
        h.polygon(r, fill=int(np.clip(z, 0, 255)))
        if fold:
            half = [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in zip(px, py)] + [(x + u * ca, y + u * sa) for u in px[::-1]]
            d.polygon(half, fill=lum(color, 0.80))
            h.polygon(half, fill=int(np.clip(z - 26, 0, 255)))

    for k in range(8):
        im, hm = Image.new("RGBA", (n, n), (0, 0, 0, 0)), Image.new("L", (n, n), 0)
        d, h = ImageDraw.Draw(im), ImageDraw.Draw(hm)
        if k < 4:
            tilt, tone = rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05)
            axis = lambda t: (n * (0.5 + tilt * t + 0.012 * np.sin(t * 7 + k)), n * (0.985 - 0.95 * t))         # the stalk is at the foot of the cell
            d.line([axis(t) for t in np.linspace(0, 1, 20)], fill=(86, 104, 62, 255), width=2 * K)
            flowers = []
            for i in range(170):
                t = rng.random() ** 1.15
                flowers.append((rng.normal() * 0.5 + rng.random(), t, rng.uniform(-1, 1)))
            for depth, t, side in sorted(flowers):
                x, y = axis(t * 0.97 + 0.015)
                spread_at = n * 0.175 * np.clip(1.10 - t, 0.06, 1) ** 0.75 * min(1, 0.45 + t * 6)
                x += side * spread_at
                old = np.clip((t - 0.62) / 0.3, 0, 1)                                                           # still in bud towards the tip
                front = 0.62 + 0.38 * np.clip(depth + 0.4, 0, 1)
                pale = np.array([0.84 + tone, 0.75 + tone, 0.97]) * front
                deep = np.array([0.50 + tone, 0.36, 0.76]) * front
                a = np.pi / 2 * -1 + side * 1.25 + rng.normal() * 0.25
                s = n * 0.040 * (1 - 0.45 * old) * rng.uniform(0.85, 1.15)
                z = 90 + 120 * front
                if old < 0.75:
                    petal(d, h, x, y, a - 0.55, s * 1.25, s * 0.95, pale, z)
                    petal(d, h, x, y, a + 0.55, s * 1.25, s * 0.95, pale * 0.95, z)
                    petal(d, h, x, y, a + 0.05, s * 0.55, s * 0.40, np.array([0.93, 0.86, 0.52]) * front, z + 10, False)
                petal(d, h, x, y, a + np.pi + rng.normal() * 0.3, s * 1.15, s * 0.60, deep, z + 16)
        else:
            green = np.array([0.255, 0.355, 0.145]) * rng.uniform(0.86, 1.14)
            for j, (a0, L) in enumerate(((-0.62, 0.80), (0.58, 0.82), (-0.05, 0.94))):
                pts = [(n * 0.5 + np.sin(a0 * (0.6 + 0.5 * t)) * L * n * t * 0.62, n * 0.985 - np.cos(a0 * 0.7) * L * n * t) for t in np.linspace(0, 1, 15)]
                d.line(pts, fill=lum(green * 0.75, 1) + (255,), width=2 * K)
                for i in range(3, 15):
                    (x0, y0), (x, y) = pts[i - 1], pts[i]
                    along = np.arctan2(y - y0, x - x0)
                    for sd in ((-1, 1) if i < 14 else (0,)):
                        c = green * rng.uniform(0.78, 1.18) + np.array([0.05, 0.03, 0]) * rng.random()
                        petal(d, h, x, y, along + sd * rng.uniform(0.85, 1.1), n * 0.165 * (1 - 0.03 * abs(i - 8)), n * 0.055, c, 120 + 60 * rng.random())
        small = im.resize((C, C), Image.LANCZOS)
        hh = np.asarray(hm.resize((C, C), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255
        gx, gy = np.gradient(hh, axis=1), np.gradient(hh, axis=0)
        nn = np.stack([-gx * 5, gy * 5, np.ones_like(hh)], -1)
        nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
        at = (k % 4 * C, k // 4 * C)
        sheet.paste(small, at)
        relief.paste(Image.fromarray(((nn * 0.5 + 0.5) * 255).astype(np.uint8)), at)
    a = np.asarray(sheet, np.float32) / 255
    rgb = spread(a[..., :3], a[..., 3])
    sheet = Image.fromarray((np.concatenate([rgb.clip(0, 1), a[..., 3:]], -1) * 255).astype(np.uint8))
    sheet.save(OUT / "glycine.webp", quality=80, method=6)
    relief.save(OUT / "glycine_n.webp", quality=78, method=6)
    print("glycine:", ((OUT / "glycine.webp").stat().st_size + (OUT / "glycine_n.webp").stat().st_size) // 1024, "Ko")


def enseignes():
    """Boards painted by hand for the fair, the theatre and the two baths."""
    K, W, H = 2, 1024, 768
    im = Image.new("RGB", (W * K, H * K), (90, 74, 54))
    d = ImageDraw.Draw(im)
    fonts = [f for f in ("georgiab.ttf", "timesbd.ttf", "DejaVuSerif-Bold.ttf") if Path("C:/Windows/Fonts", f).exists()]
    face = lambda s: ImageFont.truetype("C:/Windows/Fonts/" + fonts[0], s * K)
    ink = dict(red=(134, 44, 36), cream=(214, 198, 156), green=(48, 88, 70), blue=(44, 84, 116), ochre=(196, 142, 62), black=(40, 34, 30), rose=(186, 118, 104))

    def panel(x, y, w, h, back, edge):
        d.rectangle([x * K, y * K, (x + w) * K, (y + h) * K], fill=ink[back])
        d.rectangle([(x + 7) * K, (y + 7) * K, (x + w - 7) * K, (y + h - 7) * K], outline=ink[edge], width=4 * K)
        d.rectangle([(x + 15) * K, (y + 15) * K, (x + w - 15) * K, (y + h - 15) * K], outline=ink[edge], width=1 * K)

    def words(x, y, w, s, size, color, shade="black"):
        while d.textlength(s, font=face(size)) > (w - 44) * K:
            size -= 2
        d.text(((x + w / 2) * K + 2 * K, y * K + 2 * K), s, font=face(size), fill=ink[shade], anchor="mm")
        d.text(((x + w / 2) * K, y * K), s, font=face(size), fill=ink[color], anchor="mm")

    def star(x, y, r, color):
        p = [((x + np.sin(i * np.pi / 5) * r * (1 if i % 2 == 0 else 0.42)) * K, (y - np.cos(i * np.pi / 5) * r * (1 if i % 2 == 0 else 0.42)) * K) for i in range(10)]
        d.polygon(p, fill=ink[color])
    panel(0, 0, 1024, 150, "red", "ochre")
    words(120, 62, 784, "GRANDE FÊTE DU FAUBOURG", 60, "cream")
    words(120, 116, 784, "tous les soirs, après les vêpres", 28, "ochre")
    for x in (70, 954):
        star(x, 75, 38, "ochre")
        star(x, 75, 20, "cream")
    panel(0, 156, 508, 110, "blue", "ochre")
    words(0, 211, 508, "TIR AUX CANARDS", 46, "cream")
    panel(516, 156, 508, 110, "rose", "cream")
    words(516, 211, 508, "SUCRE D’ORGE", 50, "cream", "red")
    panel(0, 272, 508, 110, "green", "ochre")
    words(0, 327, 508, "JEU DE MASSACRE", 46, "cream")
    panel(516, 272, 250, 110, "ochre", "red")
    words(516, 327, 250, "BILLETS", 44, "red", "cream")
    panel(774, 272, 250, 110, "red", "ochre")
    words(774, 327, 250, "MANÈGE", 42, "cream")
    panel(0, 388, 676, 120, "green", "ochre")
    words(0, 448, 676, "Théâtre de Verdure", 60, "cream")
    panel(684, 388, 340, 120, "cream", "red")
    words(684, 430, 340, "CE SOIR", 38, "red", "ochre")
    words(684, 474, 340, "relâche", 34, "black", "ochre")
    panel(0, 514, 676, 120, "blue", "cream")
    words(0, 574, 676, "BAINS MUNICIPAUX", 56, "cream")
    panel(684, 514, 165, 120, "blue", "cream")
    words(684, 574, 165, "Dames", 36, "cream")
    panel(858, 514, 166, 120, "blue", "cream")
    words(858, 574, 166, "Messieurs", 30, "cream")
    panel(0, 640, 676, 128, "red", "cream")
    words(0, 690, 676, "Auberge des Bains", 54, "cream")
    words(0, 738, 676, "eau chaude depuis toujours", 28, "ochre")
    panel(684, 640, 340, 128, "cream", "blue")
    words(684, 680, 340, "On se baigne,", 30, "blue", "ochre")
    words(684, 724, 340, "on se tait.", 30, "blue", "ochre")
    a = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
    rng = np.random.default_rng(8)
    blur = lambda u, v: np.asarray(Image.fromarray((rng.random((u, v)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    grain, streak, blot = blur(300, 60), blur(420, 14), blur(16, 22)
    g = a.mean(-1, keepdims=True)
    a = (g + (a - g) * 0.86) * 1.04
    wood = np.array([0.40, 0.35, 0.28]) * (0.55 + 0.6 * grain[..., None])
    bare = np.clip((streak * 0.5 + blot * 0.42 + grain * 0.35 - 0.76) * 7, 0, 1)[..., None]
    a = a * (1 - bare) + wood * bare
    a *= (0.70 + 0.30 * blur(40, 60))[..., None]
    Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8)).save(OUT / "enseignes.webp", quality=80, method=6)
    print("enseignes:", (OUT / "enseignes.webp").stat().st_size // 1024, "Ko")


def toiles():
    """Painted canvases of the theatre: a sea at nightfall, a border of clouds, a curtain of trees."""
    W, H, K = 1024, 1024, 2
    rng = np.random.default_rng(19)
    im = Image.new("RGB", (W * K, H * K), (60, 50, 44))
    d = ImageDraw.Draw(im)
    P = lambda pts: [(x * K, y * K) for x, y in pts]
    blur = lambda u, v, w=W, h=H: np.asarray(Image.fromarray((rng.random((u, v)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255

    def ramp(x0, y0, x1, y1, stops):
        ys = np.linspace(0, 1, (y1 - y0) * K)
        cols = np.stack([np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)], 1)
        a = np.repeat(cols[:, None], (x1 - x0) * K, 1).astype(np.uint8)
        im.paste(Image.fromarray(a), (x0 * K, y0 * K))

    def cloud(cx, cy, w, tones, n=9):
        """Stage cloud: a pile of discs, each tone a little lower and smaller than the last."""
        balls = [(cx + (i / (n - 1) - 0.5) * w * 2 + rng.normal() * w * 0.03, cy - w * 0.42 * np.sin(np.pi * (i + 0.5) / n) * rng.uniform(0.6, 1.2), w * rng.uniform(0.17, 0.30) * (0.55 + np.sin(np.pi * (i + 0.5) / n))) for i in range(n)]
        for k, t in enumerate(tones):
            for x, y, r in balls:
                r2 = r * (1 - 0.20 * k)
                d.ellipse([(x - r2 + k * r * 0.10) * K, (y - r2 + k * r * 0.20) * K, (x + r2 + k * r * 0.10) * K, (y + r2 * 0.92 + k * r * 0.20) * K], fill=t)
    # ---- the sea, 1024 x 540
    ramp(0, 0, W, 330, ((0, (20, 32, 70)), (0.35, (34, 74, 112)), (0.62, (92, 132, 140)), (0.82, (222, 172, 118)), (1, (238, 146, 88))))
    for _ in range(120):
        x, y = rng.uniform(0, W), rng.uniform(4, 170) ** 1.0
        r = rng.choice([1.0, 1.4, 2.6], p=[0.6, 0.3, 0.1])
        d.ellipse([(x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K], fill=(246, 224, 160))
        if r > 2:
            for a in range(4):
                q = a * np.pi / 2
                d.line(P([(x, y), (x + np.cos(q) * 8, y + np.sin(q) * 8)]), fill=(236, 206, 140), width=2)
    for r, c in ((150, (244, 178, 104)), (112, (250, 200, 124)), (80, (252, 222, 156))):
        d.pieslice([(560 - r) * K, (330 - r) * K, (560 + r) * K, (330 + r) * K], 180, 360, fill=c)
    dusk = [(44, 58, 98), (104, 98, 128), (196, 140, 124), (246, 206, 152)]
    for cx, cy, w in ((140, 236, 150), (330, 292, 90), (850, 210, 170), (980, 288, 110), (700, 300, 66), (30, 306, 90)):
        cloud(cx, cy, w, dusk)
    # Far shore: a small town, its belfry, a lighthouse.
    d.polygon(P([(610, 332), (650, 318), (705, 322), (742, 300), (800, 296), (850, 312), (930, 306), (1024, 318), (1024, 336), (610, 336)]), fill=(52, 66, 92))
    for x in range(752, 846, 9):
        h = rng.uniform(8, 20)
        d.polygon(P([(x, 300), (x, 300 - h), (x + 4.5, 294 - h), (x + 9, 300 - h), (x + 9, 300)]), fill=(66 + int(h), 72, 96))
        d.rectangle([(x + 3) * K, (298 - h * 0.7) * K, (x + 5) * K, (301 - h * 0.7) * K], fill=(250, 208, 120))
    d.polygon(P([(796, 300), (796, 252), (802, 232), (808, 252), (808, 300)]), fill=(48, 58, 86))
    d.rectangle([799 * K, 256 * K, 805 * K, 264 * K], fill=(250, 208, 120))
    d.polygon(P([(956, 310), (959, 262), (967, 262), (970, 310)]), fill=(206, 190, 160))
    d.polygon(P([(963, 256), (700, 226), (700, 250)]), fill=(150, 152, 146))
    d.ellipse([957 * K, 250 * K, 969 * K, 262 * K], fill=(255, 236, 170))
    ramp(0, 330, W, 540, ((0, (226, 164, 108)), (0.12, (120, 150, 146)), (0.45, (34, 100, 122)), (1, (14, 44, 78))))
    for k in range(17):
        y = 334 + 200 * (k / 16) ** 1.35
        L = 26 + 80 * k / 16
        half = 12 + 86 * (k / 16)
        for _ in range(3 + k // 4):
            x = 560 + rng.normal() * half * 0.6
            w = L * rng.uniform(0.3, 0.8)
            d.ellipse([(x - w) * K, (y - 1.2 - k * 0.12) * K, (x + w) * K, (y + 1.2 + k * 0.12) * K], fill=(252, 210, 142))
        x = rng.uniform(-60, 0)
        while x < W:                                     # curled crests, one row lighter than the next
            s = 1.0 * L * rng.uniform(0.8, 1.2)
            tone = (70 + 4 * k, 148 - 2 * k, 156 - k)
            d.arc([x * K, (y - s * 0.18) * K, (x + s) * K, (y + s * 0.30) * K], 200, 345, fill=tone, width=int((1.2 + k * 0.22) * K))
            x += s * 1.25
    d.polygon(P([(300, 398), (326, 416), (400, 416), (428, 392), (404, 402), (330, 404)]), fill=(60, 30, 34))      # a boat that leaves
    d.polygon(P([(360, 402), (360, 308), (412, 384)]), fill=(240, 206, 158))
    d.polygon(P([(354, 400), (354, 324), (318, 386)]), fill=(204, 108, 80))
    # ---- border of clouds, 1024 x 250, on blue
    ramp(0, 548, W, 800, ((0, (26, 44, 84)), (1, (48, 92, 124))))
    for k in range(3):
        for i in range(8):
            cloud(i * 146 + 40 + 60 * (k % 2), 612 + k * 52, 96 + 10 * k, [(74 + 40 * k, 104 + 28 * k, 140 + 12 * k), (156 + 20 * k, 160 + 12 * k, 158), (232, 212, 176)], 7)
    for i in range(9):
        x = i * 128
        d.polygon(P([(x + 64 + np.sin(j * np.pi / 5) * (17 if j % 2 == 0 else 7), 578 - np.cos(j * np.pi / 5) * (17 if j % 2 == 0 else 7)) for j in range(10)]), fill=(240, 196, 104))
    # ---- trees, 1024 x 216
    ramp(0, 808, W, 1024, ((0, (206, 178, 122)), (0.5, (168, 170, 120)), (1, (72, 104, 78))))
    for k, (n, tone) in enumerate(((13, (120, 142, 104)), (10, (70, 108, 78)), (7, (34, 70, 56)))):
        for i in range(n):
            x = (i + rng.uniform(0.2, 0.8)) * W / n
            top, w = 826 + 22 * k + rng.uniform(0, 26), rng.uniform(34, 58) * (0.8 + 0.25 * k)
            d.polygon(P([(x - 5 - 2 * k, 1024), (x - 2, top + 40), (x + 2, top + 40), (x + 5 + 2 * k, 1024)]), fill=tuple(int(c * 0.62) for c in tone))
            for _ in range(16):
                a, r = rng.uniform(0, 2 * np.pi), rng.random() ** 0.5
                q, s = (x + np.cos(a) * r * w, top + 44 + np.sin(a) * r * 38), rng.uniform(9, 19)
                f = rng.uniform(0.82, 1.22)
                d.ellipse([(q[0] - s) * K, (q[1] - s * 0.8) * K, (q[0] + s) * K, (q[1] + s * 0.8) * K], fill=tuple(int(min(255, c * f)) for c in tone))
    a = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
    # The hand that painted: edges that wander, strokes, thin and thick coats, folds of a century.
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = (blur(130, 130) - 0.5) * 9 + (blur(400, 400) - 0.5) * 3, (blur(130, 130) - 0.5) * 9 + (blur(400, 400) - 0.5) * 3
    a = a[np.clip(yy + dy, 0, H - 1).astype(int), np.clip(xx + dx, 0, W - 1).astype(int)]
    stroke = blur(500, 70) * 0.6 + blur(260, 130) * 0.4
    a *= (0.80 + 0.36 * stroke)[..., None]
    fold = np.minimum(np.abs((xx % 256) - 128), np.abs((yy % 270) - 135))
    a *= (1 - 0.16 * np.exp(-fold / 2.0))[..., None]
    linen = np.array([0.62, 0.53, 0.38]) * (0.8 + 0.3 * blur(500, 500))[..., None]
    bare = np.clip((blur(22, 26) * 0.45 + stroke * 0.45 + blur(300, 300) * 0.30 - 0.76) * 6, 0, 1)[..., None]
    a = a * (1 - bare * 0.8) + linen * bare * 0.8
    g = a.mean(-1, keepdims=True)
    a = (g + (a - g) * 0.94)
    Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8)).save(OUT / "toiles.webp", quality=82, method=6)
    print("toiles:", (OUT / "toiles.webp").stat().st_size // 1024, "Ko")


if __name__ == "__main__":
    for name in sys.argv[1:] or ["bark", "fibre", "palmier", "palm", "signs"]:
        globals()[name]()
