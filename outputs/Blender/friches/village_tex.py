"""Textures of the village of Le Refuge: eleven scans (CC0, Poly Haven) and four painted sheets.

    python village_tex.py [layer ...]        writes tex/village/ (Pillow, numpy)

NN_a.webp = colour, height in alpha; NN_n.jpg = normal x, normal y, roughness. The other layers of
the array are read from tex/walls and tex/camp (see LAYERS in sites/refuge/look.gd).
"""
import math
import sys
import unicodedata
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
CC0 = HERE.parents[2] / "work" / "cc0" / "textures"
GAME = HERE.parent.parent / "VesperGodot" / "friches"
OUT = GAME / "tex" / "village"
SIZE = 1024
SCANS = {0: "patterned_clay_plaster", 1: "rustic_stone_wall", 2: "large_sandstone_blocks_01", 5: "brown_planks_03",
         6: "blue_painted_planks", 7: "herringbone_parquet", 8: "cobblestone_floor_08", 9: "floor_pattern_02", 13: "wool_boucle"}
TURN = {6}          # boards must run along v
CREAM, INK, GOLD = (226, 205, 160), (40, 34, 32), (214, 168, 82)


def scan(i, name):
    f = lambda k, m: Image.open(CC0 / f"{name}_1k" / f"{name}_{k}.jpg").convert(m).resize((SIZE, SIZE), Image.LANCZOS)
    color, arm, nor = f("Diffuse", "RGB"), f("arm", "RGB").split(), f("nor_gl", "RGB").split()
    disp = Image.open(CC0 / f"{name}_1k" / f"{name}_Displacement.jpg")
    if disp.mode.startswith("I"):
        disp = disp.point(lambda v: v / 256)
    height = ImageOps.autocontrast(disp.convert("L").resize((SIZE, SIZE), Image.LANCZOS), cutoff=0.5)
    nx, ny, rough = nor[0], nor[1], arm[1]
    if i in TURN:
        color, height, rough = (m.transpose(Image.ROTATE_90) for m in (color, height, rough))
        nx, ny = Image.eval(ny.transpose(Image.ROTATE_90), lambda v: 255 - v), nx.transpose(Image.ROTATE_90)
    a = np.asarray(color, np.float32) / 255
    a *= (0.55 + 0.45 * np.asarray(arm[0] if i not in TURN else arm[0].transpose(Image.ROTATE_90), np.float32) / 255)[..., None]
    save(i, Image.fromarray((a * 255).astype(np.uint8)), height, Image.merge("RGB", (nx, ny, rough)))
    print(f"{i:02d} {name}: mean luminance (linear) {((a ** 2.2) @ [0.3, 0.55, 0.15]).mean():.3f}")


def save(i, color, height, relief):
    OUT.mkdir(parents=True, exist_ok=True)
    color = color.convert("RGB")
    color.putalpha(height)
    color.save(OUT / f"{i:02d}_a.webp", quality=44 if i == 13 else 69, alpha_quality=20 if i == 13 else 50, method=6, exact=True)
    relief.save(OUT / f"{i:02d}_n.jpg", quality=54 if i == 13 else 70, optimize=True)


# ---------------------------------------------------------------- painted sheets

K = 3                       # drawn three times larger, then reduced


def font(s):
    return ImageFont.load_default(int(s))


class Pen:
    """Drawing in a cell of `w` x `h` units, whatever the real size."""

    def __init__(self, w, h, back):
        self.im = Image.new("RGB", (w * K, h * K), back)
        self.d = ImageDraw.Draw(self.im)

    def s(self, pts):
        return [(x * K, y * K) for x, y in pts]

    def poly(self, pts, c):
        self.d.polygon(self.s(pts), fill=c)

    def line(self, pts, c, w=3, closed=False):
        p = self.s(pts + pts[:2] if closed else pts)
        self.d.line(p, fill=c, width=int(w * K), joint="curve")
        for q in (p[0], p[-1]):
            r = w * K / 2
            self.d.ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=c)

    def dot(self, x, y, r, c, ry=None):
        ry = ry or r
        self.d.ellipse(((x - r) * K, (y - ry) * K, (x + r) * K, (y + ry) * K), fill=c)

    def ring(self, x, y, r, c, w=3, a0=0, a1=360):
        self.d.arc(((x - r) * K, (y - r) * K, (x + r) * K, (y + r) * K), a0, a1, fill=c, width=int(w * K))

    def text(self, x, y, t, s, c):
        """Centred line. The free font of Pillow has no accents: they are drawn by hand over the letters."""
        plain = "".join(unicodedata.normalize("NFD", q)[0] for q in t)
        f, left = font(s * K), 0.0
        left = x * K - f.getlength(plain) / 2
        self.d.text((x * K, y * K), plain, font=f, fill=c, anchor="mm")
        for i, q in enumerate(t):
            mark = unicodedata.normalize("NFD", q)[1:]
            if not mark:
                continue
            box = f.getbbox(plain[i], anchor="lm")
            cx = left + (f.getlength(plain[:i]) + f.getlength(plain[:i + 1])) / 2
            u = s * K * 0.10
            top = y * K + box[1] - u * 1.0
            stroke = {"\u0301": [(-u, 0), (u, -u * 1.5)], "\u0300": [(-u, -u * 1.5), (u, 0)],
                      "\u0302": [(-u * 1.4, 0), (0, -u * 1.5), (u * 1.4, 0)]}[mark]
            self.d.line([(cx + a, top + b) for a, b in stroke], fill=c, width=max(2, int(u * 0.85)), joint="curve")

    def done(self, w, h):
        return self.im.resize((w, h), Image.LANCZOS)


def spin(pts, a, cx=128, cy=112, k=1.0):
    c, s = math.cos(a) * k, math.sin(a) * k
    return [(cx + x * c - y * s, cy + x * s + y * c) for x, y in pts]


def curve(fn, n=24):
    return [fn(i / (n - 1)) for i in range(n)]


def leaf(p, x, y, a, l, w, c):
    p.poly([(x + math.cos(a) * l * t - math.sin(a) * w * math.sin(math.pi * t) * s, y + math.sin(a) * l * t + math.cos(a) * w * math.sin(math.pi * t) * s)
            for s, r in ((1, range(9)), (-1, range(8, -1, -1))) for t in [q / 8 for q in r]], c)


def emblem(p, kind, bg):
    c, g = CREAM, GOLD
    dark = tuple(int(v * 0.55) for v in bg)
    if kind == "cartes":
        for k in range(8):
            l = 78 if k % 2 == 0 else 48
            a = k * math.pi / 4
            p.poly(spin([(0, -l), (12, -12), (0, 0)], a), c if k % 2 == 0 else g)
            p.poly(spin([(0, -l), (-12, -12), (0, 0)], a), dark if k % 2 == 0 else c)
        p.ring(128, 112, 58, g, 3)
        p.dot(128, 112, 7, g)
    elif kind == "simples":
        p.line(curve(lambda t: (128 + 14 * math.sin(t * 3), 196 - 160 * t)), c, 5)
        for k in range(5):
            y = 172 - k * 27
            for s in (-1, 1):
                leaf(p, 128 + 8 * math.sin(k), y, -math.pi / 2 + s * 0.95, 58 - k * 6, 12 - k, c if (k + s) % 2 else g)
        for q in range(7):
            p.dot(128 + 10 * math.cos(q * 0.9), 34 + 10 * math.sin(q * 0.9), 5, g)
    elif kind == "livres":
        for s in (-1, 1):
            p.poly([(128, 78)] + curve(lambda t: (128 + s * 86 * t, 78 - 20 * math.sin(t * math.pi)), 12) + [(128 + s * 86, 160)] +
                   curve(lambda t: (128 + s * 86 * (1 - t), 160 - 20 * math.sin((1 - t) * math.pi)), 12), c)
            for k in range(5):
                p.line(curve(lambda t: (128 + s * (14 + 60 * t), 88 + k * 13 - 16 * math.sin((0.15 + 0.75 * t) * math.pi)), 9), dark, 2.4)
        p.line([(128, 78), (128, 164)], dark, 4)
        p.poly(sum([[(128 + r * math.sin(k * math.pi / 5), 42 - r * math.cos(k * math.pi / 5))] for k in range(10) for r in [22 if k % 2 == 0 else 9]], []), g)
    elif kind == "veillee":
        p.dot(152, 74, 44, g)
        p.dot(168, 62, 38, bg)
        p.poly([(70, 104), (150, 104), (144, 182), (76, 182)], c)
        p.ring(154, 140, 24, c, 9, -90, 90)
        for x in (90, 110, 130):
            p.line(curve(lambda t: (x + 6 * math.sin(t * 6), 94 - 40 * t)), c, 4)
        p.line([(78, 124), (143, 124)], dark, 4)
        p.dot(94, 48, 3, g); p.dot(64, 70, 4, g)
    elif kind == "marees":
        p.poly(curve(lambda t: (56 + 118 * t, 92 - 34 * math.sin(t * math.pi))) + curve(lambda t: (174 - 118 * t, 92 + 34 * math.sin(t * math.pi))), c)
        p.poly([(168, 92), (206, 62), (196, 92), (206, 122)], c)
        p.dot(80, 86, 5, dark)
        for k in range(4):
            p.ring(100 + k * 18, 92, 18, dark, 2.6, -60, 60)
        for r in range(3):
            p.line(curve(lambda t: (44 + 168 * t, 146 + r * 18 + 6 * math.sin(t * 19 + r)), 40), g if r == 1 else c, 5)
    elif kind == "gemme":
        top, mid, low = [(84, 62), (128, 50), (172, 62)], [(58, 98), (104, 100), (152, 100), (198, 98)], (128, 186)
        p.poly([top[0], top[1], top[2], mid[3], low, mid[0]], c)
        p.poly([mid[1], mid[2], low], g)
        p.poly([top[1], mid[1], mid[2]], g)
        for a, b in ((top[0], mid[1]), (top[1], mid[1]), (top[1], mid[2]), (top[2], mid[2]), (mid[0], mid[3]), (mid[1], low), (mid[2], low), (top[0], mid[0]), (top[2], mid[3])):
            p.line([a, b], dark, 3)
        for a in range(5):
            t = math.pi * (1.15 + a * 0.175)
            p.line([(128 + 92 * math.cos(t), 112 + 92 * math.sin(t)), (128 + 106 * math.cos(t), 112 + 106 * math.sin(t))], g, 4)
    elif kind == "forge":
        p.poly([(58, 128), (194, 128), (206, 112), (206, 142), (160, 156), (150, 176), (176, 192), (80, 192), (106, 176), (98, 156), (72, 150)], c)
        p.line([(92, 106), (170, 40)], g, 10)
        p.poly(spin([(-32, -15), (32, -15), (36, 15), (-32, 15)], 0.87, 168, 48), c)
        for x, y in ((64, 92), (54, 70), (78, 76), (44, 108)):
            p.dot(x, y, 4, g)
    elif kind == "poste":
        p.poly([(76, 88), (180, 88), (180, 160), (76, 160)], c)
        p.line([(76, 88), (128, 130), (180, 88)], dark, 4)
        p.dot(128, 128, 11, (150, 48, 38))
        for s in (-1, 1):
            for k in range(4):
                leaf(p, 128 + s * 50, 94 + k * 8, (0 if s > 0 else math.pi) - s * (0.95 - k * 0.28), 62 - k * 6, 8, g if k % 2 else c)
    elif kind == "lutherie":
        body = lambda t: (31 - 11 * math.exp(-((t - 0.45) / 0.10) ** 2) + 6 * t) * math.sqrt(max(0.0, math.sin(math.pi * min(max(t, 0.0), 1.0)))) ** 0.55
        p.poly([(128 + body(k / 40), 84 + 112 * k / 40) for k in range(41)] + [(128 - body(k / 40), 84 + 112 * k / 40) for k in range(40, -1, -1)], g)
        p.line([(128, 26), (128, 150)], c, 9)
        for s in (-1, 1):
            p.line(curve(lambda t: (128 + s * (15 + 5 * math.sin(t * 6.3)), 124 + 36 * t)), dark, 3.4)
            for y in (34, 46):
                p.line([(128, y), (128 + s * 15, y)], c, 5)
        p.line([(112, 160), (144, 160)], dark, 5)
        p.line([(56, 186), (206, 58)], c, 4)
    elif kind == "etoiles":
        p.dot(108, 104, 56, c)
        p.dot(130, 92, 49, bg)
        pts = [(140, 58), (178, 46), (196, 84), (166, 112), (190, 150), (146, 168)]
        p.line(pts, g, 2.2)
        for k, (x, y) in enumerate(pts):
            r = 13 if k in (1, 3) else 8
            p.poly([(x + (r if q % 2 == 0 else r * 0.34) * math.sin(q * math.pi / 4), y - (r if q % 2 == 0 else r * 0.34) * math.cos(q * math.pi / 4)) for q in range(8)], c if k % 2 else g)
    elif kind == "the":
        p.poly(curve(lambda t: (72 + 104 * t, 106 - 22 * math.sin(t * math.pi))) + curve(lambda t: (176 - 104 * t, 106 + 70 * math.sin(t * math.pi) ** 0.6)), c)
        p.ring(74, 128, 24, c, 8, 60, 300)
        p.poly([(164, 128), (204, 86), (212, 92), (176, 156)], c)
        p.dot(124, 78, 8, g)
        p.line(curve(lambda t: (210 + 8 * math.sin(t * 6), 78 - 44 * t)), c, 4)
        leaf(p, 104, 146, -0.5, 48, 11, g)
    elif kind == "orange":
        p.dot(128, 126, 58, g)
        p.dot(128, 126, 48, c)
        for k in range(9):
            a = k * math.tau / 9
            p.poly([(128 + 7 * math.cos(a), 126 + 7 * math.sin(a)), (128 + 44 * math.cos(a - 0.27), 126 + 44 * math.sin(a - 0.27)), (128 + 44 * math.cos(a + 0.27), 126 + 44 * math.sin(a + 0.27))], g)
        leaf(p, 128, 66, -0.6, 62, 15, c)
        leaf(p, 128, 66, -2.4, 44, 12, c)


SIGNS = [("cartes", "La maison des cartes", (38, 84, 92)), ("simples", "Le jardin des simples", (52, 82, 60)), ("livres", "La bibliothèque", (112, 44, 40)), ("veillee", "La veillée", (150, 82, 38)),
         ("marees", "La maison des marées", (34, 58, 78)), ("gemme", "La taillerie", (78, 58, 88)), ("forge", "La forge", (112, 56, 40)), ("poste", "La poste des cimes", (46, 92, 116)),
         ("lutherie", "La lutherie", (112, 74, 36)), ("etoiles", "Le cabinet des étoiles", (44, 54, 80)), ("the", "La maison de thé", (70, 86, 62)), ("orange", "L'orangerie", (120, 66, 34))]


def aged(im, seed, chips=0.10, base=(96, 74, 54)):
    """Brush marks, faded patches and flakes of paint gone down to the wood."""
    rng = np.random.default_rng(seed)
    w, h = im.size
    a = np.asarray(im, np.float32)

    def cloud(cx, cy):
        return np.asarray(Image.fromarray((rng.random((cy, cx)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    a = a * (0.80 + 0.22 * cloud(9, 9) + 0.10 * cloud(120, 14))[..., None]
    n = cloud(70, 46) * 0.55 + cloud(170, 60) * 0.3 + cloud(12, 12) * 0.35
    lost = np.clip((np.quantile(n, chips) - n) / 0.03, 0, 1)[..., None]
    wood = np.array(base, np.float32) * (0.75 + 0.5 * cloud(200, 10))[..., None]
    a = a * (1 - lost) + wood * lost
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)), 1 - lost[..., 0]


def signs():
    """Sixteen cells of 256: twelve painted boards, then two enamel plates of the lost city (512 x 128 each) and small ones."""
    sheet = Image.new("RGB", (SIZE, SIZE), (90, 70, 50))
    for i, (kind, title, bg) in enumerate(SIGNS):
        p = Pen(256, 256, bg)
        for w, c in ((9, GOLD), (15, CREAM)):
            p.d.rounded_rectangle((w * K, w * K, (256 - w) * K, (256 - w) * K), radius=14 * K, outline=c, width=int((3.4 if w == 9 else 1.6) * K))
        for x in (24, 232):
            for y in (24, 232):
                p.dot(x, y, 3.4, GOLD)
        emblem(p, kind, bg)
        words = title.split(" ")
        size = 24 if len(title) < 17 else 20
        p.text(128, 220, title, size, CREAM)
        sheet.paste(p.done(256, 256), (i % 4 * 256, i // 4 * 256))
    # Enamel of the old underground: invented names, chipped and rusted.
    for k, (text, sub, bg) in enumerate((("BELLE-RIVE", "LIGNE 7", (28, 52, 96)), ("LE REFUGE", "VILLAGE DES CHASSEURS", (24, 78, 66)))):
        p = Pen(512, 128, bg)
        p.d.rounded_rectangle((7 * K, 7 * K, 505 * K, 121 * K), radius=8 * K, outline=(232, 226, 208), width=4 * K)
        p.text(256, 54, text, 58, (236, 230, 212))
        p.text(256, 100, sub, 21, (214, 186, 104))
        sheet.paste(aged(p.done(512, 128), 40 + k, 0.045, (92, 52, 34))[0], (0, 768 + k * 128))
    for k in range(4):
        x, y = 512 + (k % 2) * 256, 768 + (k // 2) * 128
        p = Pen(256, 128, [(150, 44, 36), (222, 208, 170), (34, 62, 74), (206, 150, 60)][k])
        if k == 0:
            p.text(128, 62, "SORTIE", 54, (238, 230, 210))
        elif k == 1:
            p.text(128, 46, "VOIE", 34, INK); p.text(128, 92, "2", 52, (150, 44, 36))
        elif k == 2:
            p.text(128, 44, "TRAMWAY", 38, CREAM); p.text(128, 90, "ARRÊT DES QUAIS", 21, GOLD)
        else:
            p.text(128, 64, "PAIN & SEL", 40, INK)
        sheet.paste(aged(p.done(256, 128), 60 + k, 0.045, (92, 52, 34))[0], (x, y))
    im, keep = aged(sheet.crop((0, 0, SIZE, 768)), 5, 0.016)
    sheet.paste(im, (0, 0))
    rough = Image.new("L", (SIZE, SIZE), 165)
    rough.paste(110, (0, 768, SIZE, SIZE))
    flat = Image.new("L", (SIZE, SIZE), 128)
    grey = sheet.convert("L").filter(ImageFilter.GaussianBlur(1.2))
    g = np.asarray(grey, np.float32)
    nx = Image.fromarray((128 + (np.roll(g, 1, 1) - np.roll(g, -1, 1)) * 0.25).clip(60, 196).astype(np.uint8))
    ny = Image.fromarray((128 + (np.roll(g, -1, 0) - np.roll(g, 1, 0)) * 0.25).clip(60, 196).astype(np.uint8))
    save(16, sheet, flat, Image.merge("RGB", (nx, ny, rough)))


def papers():
    """Left half, top: the valley, drawn from the real map of the game; below: sheets; right: books, plates."""
    rng = np.random.default_rng(11)
    sheet = Image.new("RGB", (SIZE, SIZE), (206, 188, 150))
    # 0,0 512x512: great map of the valley, inked and washed with colour.
    m = Image.open(GAME / "atlas" / "map.jpg").convert("RGB").resize((512, 512), Image.LANCZOS)
    a = np.asarray(m, np.float32) / 255
    g = a.mean(-1, keepdims=True)
    a = (g + (a - g) * 0.55) * [1.0, 0.92, 0.74] * 0.62 + np.array([0.80, 0.70, 0.50]) * 0.42
    e = np.asarray(m.convert("L").filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(0.7)), np.float32)[..., None] / 255
    a = a * (1 - 0.6 * np.clip(e * 2.2, 0, 1))
    m = Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(m)
    for k in range(1, 8):
        d.line((k * 64, 14, k * 64, 498), fill=(140, 112, 76), width=1)
        d.line((14, k * 64, 498, k * 64), fill=(140, 112, 76), width=1)
    d.rectangle((0, 0, 511, 511), outline=(224, 204, 160), width=14)
    d.rectangle((14, 14, 497, 497), outline=(84, 58, 38), width=3)
    for k in range(16):
        q = 14 + k * 30.25
        if k % 2:
            d.rectangle((q, 10, q + 30, 14), fill=(84, 58, 38)); d.rectangle((q, 497, q + 30, 501), fill=(84, 58, 38))
    for x, y in ((263, 361), (120, 200), (330, 140), (400, 300)):
        d.line((x - 6, y - 6, x + 6, y + 6), fill=(160, 40, 28), width=3); d.line((x - 6, y + 6, x + 6, y - 6), fill=(160, 40, 28), width=3)
    sheet.paste(m, (0, 0))
    # 0,512 .. 512,1024: four sheets of 256 (star chart, plant, score, notice).
    for q in range(4):
        x0, y0 = (q % 2) * 256, 512 + (q // 2) * 256
        p = Pen(256, 256, (32, 40, 62) if q == 0 else (218, 202, 164))
        if q == 0:
            for r in (40, 74, 108):
                p.ring(128, 128, r, (150, 140, 110), 1.6)
            for k in range(12):
                a0 = k * math.tau / 12
                p.line([(128 + 24 * math.cos(a0), 128 + 24 * math.sin(a0)), (128 + 108 * math.cos(a0), 128 + 108 * math.sin(a0))], (92, 92, 92), 0.8)
            for k in range(6):
                pts = [(128 + r * math.cos(t), 128 + r * math.sin(t)) for r, t in zip(rng.uniform(24, 100, 4), k * 1.05 + np.sort(rng.uniform(0, 0.9, 4)))]
                p.line(pts, (190, 160, 96), 1.4)
                for x, y in pts:
                    p.dot(x, y, rng.uniform(2, 4.4), (238, 226, 190))
        elif q == 1:
            p.line(curve(lambda t: (128 + 10 * math.sin(3 * t), 220 - 170 * t)), (70, 88, 48), 4)
            for k in range(6):
                for s in (-1, 1):
                    leaf(p, 128, 196 - k * 22, -math.pi / 2 + s * 1.0, 62 - k * 5, 10, (84, 104, 58) if (k + s) % 3 else (112, 124, 70))
            for k in range(9):
                p.dot(128 + 16 * math.cos(k * 0.7), 44 + 16 * math.sin(k * 0.7), 7, (164, 72, 62))
            p.text(128, 238, "Herbe de lune", 17, INK)
        elif q == 2:
            for s in range(5):
                y = 40 + s * 42
                for l in range(5):
                    p.line([(22, y + l * 5), (234, y + l * 5)], (90, 76, 60), 0.8)
                for k in range(12):
                    x, n = 36 + k * 16.5, rng.integers(-1, 6)
                    p.dot(x, y + n * 4, 3.4, INK, 2.6)
                    p.line([(x + 3, y + n * 4), (x + 3, y + n * 4 - 16)], INK, 1.2)
        else:
            p.text(128, 34, "AVIS DE CHASSE", 25, (138, 40, 30))
            # A great stag at rest, one clean silhouette.
            p.poly([(62, 104), (70, 92), (96, 88), (132, 92), (150, 88), (160, 74), (168, 62), (180, 58), (194, 64), (200, 72), (188, 76), (176, 80),
                    (172, 96), (166, 112), (158, 124), (156, 146), (158, 170), (150, 170), (146, 146), (142, 128), (112, 130), (92, 126), (86, 142), (90, 170),
                    (82, 170), (76, 146), (72, 128), (64, 120), (58, 126), (56, 114)], INK)
            for sx, lean in ((172, -10), (180, 6)):
                p.line(curve(lambda t: (sx + lean * t + 10 * math.sin(t * 3), 62 - 40 * t), 9), INK, 4)
                for t in (0.35, 0.65, 0.95):
                    x, y = sx + lean * t + 10 * math.sin(t * 3), 62 - 40 * t
                    p.line([(x, y), (x + (13 if lean > 0 else -13), y - 9)], INK, 3)
            for k in range(3):
                pts = [(36, 188 + k * 18)]
                while pts[-1][0] < 214:
                    pts.append((pts[-1][0] + rng.uniform(3, 7), 188 + k * 18 + rng.uniform(-4, 4)))
                p.line(pts, INK, 1.8)
        sheet.paste(p.done(256, 256), (x0, y0))
    # 512,0 512x256: thirty-two spines of books, 16 units wide, full height.
    p = Pen(512, 256, INK)
    tones = [(112, 40, 34), (38, 70, 74), (150, 104, 48), (46, 62, 44), (72, 44, 66), (164, 140, 100), (58, 48, 42), (34, 48, 74), (134, 66, 38), (120, 116, 96)]
    for k in range(32):
        c = tones[rng.integers(len(tones))]
        x = k * 16
        p.d.rectangle((x * K, 0, (x + 16) * K, 256 * K), fill=c)
        p.d.rectangle((x * K, 0, (x + 1.6) * K, 256 * K), fill=tuple(int(v * 0.45) for v in c))
        p.d.rectangle(((x + 14.6) * K, 0, (x + 16) * K, 256 * K), fill=tuple(int(v * 0.5) for v in c))
        g = GOLD if rng.random() < 0.75 else tuple(int(v * 0.5) for v in c)
        for y in ([24, 32, 214, 222] if k % 3 else [18, 62, 106, 150, 194, 238]):
            p.d.rectangle(((x + 1.6) * K, y * K, (x + 14.6) * K, (y + 3) * K), fill=g)
        if k % 2:
            p.d.rectangle(((x + 3) * K, 72 * K, (x + 13) * K, 128 * K), fill=tones[(k * 3) % len(tones)])
            for y in range(80, 124, 9):
                p.d.rectangle(((x + 5) * K, y * K, (x + rng.uniform(8, 11.5)) * K, (y + 3) * K), fill=GOLD)
        else:
            p.dot(x + 8, 160, 4.4, g)
    sheet.paste(p.done(512, 256), (512, 0))
    # 512,256 512x256: long panorama of the valley at dusk, painted for the inn.
    p = Pen(512, 256, (196, 142, 92))
    for y in range(256):
        t = y / 170
        c = [int(a * (1 - t) + b * t) for a, b in zip((66, 88, 108), (232, 172, 104))] if y < 170 else (150, 120, 84)
        p.d.rectangle((0, y * K, 512 * K, (y + 1) * K), fill=tuple(min(255, v) for v in c))
    p.dot(356, 128, 21, (248, 222, 160))
    for r, (c, h, f) in enumerate((((128, 116, 108), 128, 0.018), ((92, 92, 88), 148, 0.027), ((58, 66, 60), 176, 0.04))):
        p.poly([(0, 256)] + [(x, h + 17 * math.sin(x * f + r * 2) + 8 * math.sin(x * f * 2.7 + r)) for x in range(0, 516, 6)] + [(512, 256)], c)
    for x, h in ((70, 62), (96, 92), (124, 48), (420, 70), (448, 104), (474, 56)):
        p.poly([(x, 178), (x, 178 - h), (x + 9, 178 - h - 7), (x + 19, 178 - h), (x + 19, 178)], (72, 76, 74))
    p.poly([(230, 256), (252, 190), (262, 190), (330, 256)], (214, 178, 120))
    sheet.paste(p.done(512, 256), (512, 256))
    # 512,512 512x512: eight small sheets of 256x128 (letters, plans, tickets).
    for q in range(8):
        x0, y0 = 512 + (q % 2) * 256, 512 + (q // 2) * 128
        p = Pen(256, 128, [(222, 208, 172), (206, 184, 140), (230, 218, 186), (188, 200, 190)][q % 4])
        for k in range(6):
            pts = [(18, 22 + k * 17)]
            end = rng.uniform(120, 236)
            while pts[-1][0] < end:
                pts.append((pts[-1][0] + rng.uniform(3, 7), 22 + k * 17 + rng.uniform(-3.4, 3.4)))
            p.line(pts, INK, 1.6)
        if q % 3 == 0:
            p.dot(214, 98, 13, (150, 44, 34))
        sheet.paste(p.done(256, 128), (x0, y0))
    sheet = aged(sheet, 9, 0.0)[0]
    fibre = rng.normal(0, 4, (SIZE, SIZE, 1))
    sheet = Image.fromarray((np.asarray(sheet, np.float32) + fibre).clip(0, 255).astype(np.uint8))
    flat = Image.new("L", (SIZE, SIZE), 128)
    save(17, sheet, flat, Image.merge("RGB", (flat, flat, Image.new("L", (SIZE, SIZE), 200))))


def vitrail():
    """Stained glass saved from the city: a rose of twelve petals (0..0.5) and two lancets. Alpha = lead."""
    k = 2
    im = Image.new("RGB", (SIZE * k, 512 * k), (14, 13, 12))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(21)
    blue, ruby, amber, green, pale, plum = (46, 108, 168), (176, 44, 40), (228, 158, 58), (74, 142, 92), (232, 216, 168), (112, 66, 128)

    def cell(pts, c):
        q = np.array(pts, float)
        m = q.mean(0)
        q = m + (q - m) * (1 - 5.0 / max(12.0, np.linalg.norm(q - m, axis=1).mean()))
        j = rng.uniform(0.72, 1.22)
        d.polygon([(x * k, y * k) for x, y in q], fill=tuple(int(min(255, v * j)) for v in c))
    c0 = np.array([256.0, 256.0])
    P = lambda r, a: tuple(c0 + r * np.array([math.sin(a), -math.cos(a)]))
    step = math.tau / 12
    for i in range(12):
        a = i * step
        cell([P(0, 0), P(34, a), P(38, a + step / 2), P(34, a + step)], amber if i % 2 else pale)
        cell([P(38, a), P(96, a + step * 0.06), P(112, a + step / 2), P(96, a + step * 0.94), P(38, a + step)], ruby if i % 2 else blue)
        cell([P(104, a + step * 0.12), P(118, a + step / 2), P(104, a + step * 0.88), P(172, a + step * 0.86), P(188, a + step / 2), P(172, a + step * 0.14)][0:0] or
             [P(100, a + step * 0.1), P(117, a + step / 2), P(100, a + step * 0.9), P(168, a + step * 0.84), P(190, a + step / 2), P(168, a + step * 0.16)], pale if i % 2 else amber)
        cell([P(98, a - step * 0.07), P(98, a + step * 0.07), P(176, a + step * 0.13), P(196, a), P(176, a - step * 0.13)], green if i % 2 else plum)
        for s in range(3):
            b = a + s * step / 3
            cell([P(200, b), P(200, b + step / 3), P(246, b + step / 3), P(246, b)], (blue, pale, ruby)[(i + s) % 3] if s % 2 == 0 else blue)
        cell([P(192, a + step * 0.5), P(176, a + step * 0.17), P(196, a + step * 0.03), P(197, a + step * 0.5)], blue)
        cell([P(192, a + step * 0.5), P(176, a + step * 0.83), P(196, a + step * 0.97), P(197, a + step * 0.5)], blue)
    for q in range(2):
        x0 = 512 + q * 256
        for r in range(8):
            for s in range(4):
                x, y = x0 + 8 + s * 60, 8 + r * 62
                c = [blue, pale, green, amber, ruby, plum][(r * 2 + s * 3 + q) % 6] if (r + s) % 3 else pale
                if (r + s) % 2:
                    cell([(x, y), (x + 60, y), (x + 60, y + 62)], c); cell([(x, y), (x + 60, y + 62), (x, y + 62)], blue if c != blue else pale)
                else:
                    cell([(x, y), (x + 30, y + 31), (x + 60, y), ], c); cell([(x + 60, y), (x + 30, y + 31), (x + 60, y + 62)], pale if c != pale else green)
                    cell([(x + 60, y + 62), (x + 30, y + 31), (x, y + 62)], c); cell([(x, y + 62), (x + 30, y + 31), (x, y)], amber if c != amber else blue)
    im = im.resize((SIZE, 512), Image.LANCZOS)
    a = np.asarray(im, np.float32)
    lead = np.clip((a.max(-1) - 26) / 40, 0, 1)
    bub = np.asarray(Image.fromarray((rng.random((60, 120)) * 255).astype(np.uint8)).resize((SIZE, 512), Image.BICUBIC), np.float32) / 255
    a = a * (0.75 + 0.45 * bub)[..., None]
    out = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    out.putalpha(Image.fromarray((lead * 255).astype(np.uint8)))
    out.save(OUT / "vitrail.webp", quality=84, alpha_quality=80, method=6, exact=True)


if __name__ == "__main__":
    pick = set(sys.argv[1:])
    OUT.mkdir(parents=True, exist_ok=True)
    for i, name in SCANS.items():
        if not pick or str(i) in pick:
            scan(i, name)
    for name, fn in (("signs", signs), ("papers", papers), ("vitrail", vitrail)):
        if not pick or name in pick:
            fn()
    print(f"tex/village : {sum(f.stat().st_size for f in OUT.iterdir()) / 1048576:.2f} Mo")
