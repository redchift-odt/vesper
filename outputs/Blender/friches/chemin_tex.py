"""The writings of the places along the paths, all drawn here: blackboard, enamel plates, inn sign, registers.

    python chemin_tex.py            writes tex/chemins/ecrits.webp (2048 x 2048, alpha = cut-out)

Cells are named in CELLS (x, y, width, height in pixels) and used by Lieu.ecrit() in chemin_kit.py.
Trades, lines and families are invented; no real brand, no existing work.
"""
import math
import unicodedata

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from chemin_cells import CELLS
from village_tex import CREAM, GAME, GOLD, INK, K, Pen, aged, font, leaf

OUT = GAME / "tex" / "chemins"
CHALK, RED, BLUE = (222, 218, 204), (158, 52, 40), (34, 66, 104)


class Main(Pen):
    """The pen, with a hand that shakes a little."""

    def __init__(self, cell, back):
        _, _, self.w, self.h = CELLS[cell]
        super().__init__(self.w, self.h, back)
        self.cell = cell
        self.rng = np.random.default_rng(sum(map(ord, cell)))

    def write(self, x, y, t, s, c, shake=0.0, middle=False, pitch=1.0):
        """From the left, letter after letter; shake = how much the hand wanders."""
        f = font(s * K)
        plain = [unicodedata.normalize("NFD", q) for q in t]
        if middle:
            x -= sum(f.getlength(q[0]) for q in plain) * pitch / K / 2
        cx, slope = x * K, self.rng.uniform(-0.01, 0.01) * bool(shake)
        for q in plain:
            w = f.getlength(q[0])
            dy = self.rng.uniform(-1, 1) * shake * s * K * 0.05 + slope * (cx - x * K)
            tile = Image.new("L", (int(w + s * K * 0.8), int(s * K * 1.9)), 0)
            d = ImageDraw.Draw(tile)
            ox, oy = s * K * 0.4, s * K * 0.95
            d.text((ox, oy), q[0], font=f, fill=255, anchor="lm")
            box = f.getbbox(q[0], anchor="lm")
            u, m = s * K * 0.10, ox + w / 2
            top = oy + box[1] - u
            for mark in q[1:]:
                pen = max(2, int(u * 0.85))
                if mark == "\u0327":
                    d.line([(m, oy + box[3]), (m + u * 0.7, oy + box[3] + u * 1.1), (m - u * 0.4, oy + box[3] + u * 1.7)], fill=255, width=pen)
                elif mark == "\u0308":
                    for e in (-1, 1):
                        d.ellipse((m + e * u * 1.1 - u * 0.55, top - u * 0.9, m + e * u * 1.1 + u * 0.55, top + u * 0.2), fill=255)
                else:
                    line = {"\u0301": [(-u, 0), (u, -u * 1.5)], "\u0300": [(-u, -u * 1.5), (u, 0)], "\u0302": [(-u * 1.4, 0), (0, -u * 1.5), (u * 1.4, 0)]}[mark]
                    d.line([(m + a, top + b) for a, b in line], fill=255, width=pen, joint="curve")
            if shake:
                tile = tile.rotate(self.rng.uniform(-1, 1) * shake * 4 + 3 * shake, Image.BICUBIC).transform(tile.size, Image.AFFINE, (1, 0.16 * shake, -0.16 * shake * tile.height / 2, 0, 1, 0), Image.BICUBIC)
            self.im.paste(Image.new("RGB", tile.size, c), (int(cx - ox), int(y * K + dy - oy)), tile)
            cx += w * pitch * (1 + shake * self.rng.uniform(-0.05, 0.05))
        self.d = ImageDraw.Draw(self.im)
        return (cx - x * K) / K

    def frame(self, gap, c, w=2, r=6):
        self.d.rounded_rectangle((gap * K, gap * K, (self.w - gap) * K, (self.h - gap) * K), radius=r * K, outline=c, width=int(w * K))

    def owl(self, x, y, s, c, back):
        """The bird of the country: two round eyes, folded wings."""
        self.poly([(x + s * a, y + s * b) for a, b in ((-0.5, -0.62), (-0.36, -0.98), (-0.12, -0.80), (0.12, -0.80), (0.36, -0.98), (0.5, -0.62), (0.56, 0.0), (0.36, 0.72), (0, 0.95), (-0.36, 0.72), (-0.56, 0.0))], c)
        for e in (-1, 1):
            self.dot(x + e * 0.22 * s, y - 0.46 * s, 0.20 * s, back)
            self.dot(x + e * 0.22 * s, y - 0.46 * s, 0.09 * s, c)
        self.poly([(x - 0.06 * s, y - 0.32 * s), (x + 0.06 * s, y - 0.32 * s), (x, y - 0.16 * s)], back)
        for k in range(3):
            for i in range(4 - k):
                self.ring(x + (i - (3 - k) / 2) * 0.2 * s, y + (0.10 + k * 0.17) * s, 0.09 * s, back, 0.03 * s, 0, 180)


def enamel(p, seed, chips=0.03):
    return aged(p.done(p.w, p.h), seed, chips, (92, 52, 34))[0]


def paper(p, seed, stain=0.012):
    im = aged(p.done(p.w, p.h), seed, stain, (118, 88, 56))[0]
    a = np.asarray(im, np.float32)
    y, x = np.mgrid[0:p.h, 0:p.w]
    edge = np.minimum(np.minimum(x, p.w - x), np.minimum(y, p.h - y)) / (0.10 * min(p.w, p.h))
    return Image.fromarray((a * (0.72 + 0.28 * np.clip(edge, 0, 1))[..., None]).clip(0, 255).astype(np.uint8))


def chalked(p, seed):
    """Chalk rubbed by a sleeve, a hundred years of dust on slate."""
    im = p.done(p.w, p.h)
    rng = np.random.default_rng(seed)
    a = np.asarray(im, np.float32)
    cloud = lambda cx, cy: np.asarray(Image.fromarray((rng.random((cy, cx)) * 255).astype(np.uint8)).resize(im.size, Image.BICUBIC), np.float32)[..., None] / 255
    grain = rng.random(a.shape[:2])[..., None]
    base = np.array((34, 44, 40), np.float32)
    k = np.clip(0.62 + 0.55 * cloud(14, 8) - 0.35 * grain, 0, 1)
    smear = np.asarray(im.filter(ImageFilter.GaussianBlur(9)), np.float32)
    a = base + (a - base) * k + (smear - base) * 0.35 + 10 * cloud(40, 5)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


# ---------------------------------------------------------------- school

def tableau():
    p = Main("tableau", (34, 44, 40))
    p.write(60, 52, "Lundi", 34, CHALK, 0.6)
    p.line([(58, 76), (170, 74)], CHALK, 2)
    p.write(60, 118, "Dictée", 26, (226, 190, 120), 0.6)
    for k, t in enumerate(("Le hibou ne crie pas : il compte.", "Quand la cloche sonne, la forêt", "répond, puis elle range ses oiseaux.")):
        p.write(60, 166 + k * 44, t, 29, CHALK, 0.8)
    p.write(60, 322, "Pour demain : apporter une feuille", 26, CHALK, 0.8)
    p.write(60, 360, "plus grande que la main.", 26, CHALK, 0.8)
    p.write(60, 436, "7 x 8 =", 38, CHALK, 0.7)
    p.write(206, 436, "56", 38, (214, 142, 120), 0.7)
    p.write(300, 436, "9 x 6 =", 38, CHALK, 0.7)
    p.write(446, 436, "presque 55", 27, (214, 142, 120), 1.0)
    # The tree of the classroom, drawn when it was only a shoot.
    x, y = 800, 380
    p.line([(x, y), (x - 6, y - 70), (x + 4, y - 150)], CHALK, 5)
    for a, l in ((-2.5, 70), (-0.7, 78), (-2.1, 58), (-1.0, 60), (-1.6, 56)):
        o = (x + 2, y - 105 - 45 * (l < 65))
        e = (o[0] + math.cos(a) * l, o[1] + math.sin(a) * l)
        p.line([o, e], CHALK, 3)
        for b in (-0.6, 0.5):
            leaf(p, *e, a + b, 26, 9, (150, 186, 140))
    p.line([(x - 90, y + 4), (x + 96, y + 2)], CHALK, 3)
    p.write(x - 118, y + 40, "Il a poussé de", 24, CHALK, 0.9)
    p.write(x - 118, y + 70, "deux doigts !", 24, CHALK, 0.9)
    p.owl(918, 120, 62, CHALK, (34, 44, 40))
    return chalked(p, 1)


def ecole():
    p = Main("ecole", BLUE)
    p.frame(8, CREAM, 3)
    p.write(256, 66, "ÉCOLE DU TALUS", 48, CREAM, 0, True, 1.06)
    return enamel(p, 2)


def abc():
    p = Main("abc", (214, 196, 156))
    for k, t in enumerate("Aa Bb Cc Dd Ee Ff Gg Hh Ii Jj".split()):
        p.write(26 + k * 51, 33, t, 26, (RED, BLUE, (52, 88, 60))[k % 3], 0.15, True)
    p.line([(0, 4), (512, 4)], (110, 78, 48), 3); p.line([(0, 60), (512, 60)], (110, 78, 48), 3)
    return paper(p, 3)


def chouette():
    p = Main("chouette", (216, 198, 158))
    p.write(128, 30, "LA CHOUETTE", 21, INK, 0, True)
    p.owl(128, 190, 118, (112, 80, 50), (226, 210, 172))
    for k, (x, y, t) in enumerate(((30, 116, "oeil"), (208, 96, "aigrette"), (22, 250, "aile"), (214, 300, "duvet"))):
        p.line([(x + (26 if x < 128 else -26), y), (128 + (x - 128) * 0.35, y + 12)], INK, 1)
        p.write(x, y, t, 15, RED, 0, True)
    p.write(128, 352, "elle entend un pas sur la mousse", 13, INK, 0, True)
    p.frame(7, (110, 78, 48), 3)
    return paper(p, 4)


def feuilles():
    p = Main("feuilles", (216, 198, 158))
    p.write(128, 30, "FEUILLES DU TALUS", 18, INK, 0, True)
    for k, (t, c, n) in enumerate((("frêne", (84, 112, 58), 7), ("figuier", (62, 96, 54), 5), ("lilas", (92, 122, 70), 1), ("lierre", (48, 82, 52), 5), ("bouleau", (128, 132, 62), 1), ("vigne", (142, 82, 50), 5))):
        x, y = 70 + (k % 2) * 116, 92 + (k // 2) * 102
        if n == 1:
            leaf(p, x, y + 30, -math.pi / 2, 62, 20, c)
        else:
            for i in range(n):
                leaf(p, x, y + 22, -math.pi / 2 + (i - (n - 1) / 2) * 0.62, 50 - 6 * abs(i - (n - 1) / 2), 10, c)
        p.line([(x, y - 18), (x, y + 40)], (70, 58, 36), 1.4)
        p.write(x, y + 52, t, 14, INK, 0, True)
    p.frame(7, (110, 78, 48), 3)
    return paper(p, 5)


def dessin(k):
    p = Main(f"dessin_{k}", ((222, 210, 180), (210, 200, 176), (226, 214, 186), (214, 204, 178))[k])
    ink = ((180, 70, 50), (40, 84, 130), (60, 110, 64), (190, 130, 40))[k]
    if k == 0:                                   # the family and the house
        p.poly([(30, 100), (30, 58), (58, 34), (86, 58), (86, 100)], (214, 160, 120)); p.line([(26, 60), (58, 32), (90, 60)], ink, 4)
        for x, h in ((98, 34), (110, 24), (118, 18)):
            p.line([(x, 100), (x, 100 - h)], INK, 2.4); p.dot(x, 96 - h, 4.5, INK)
    elif k == 1:                                 # a very large bird
        p.owl(64, 64, 44, ink, (224, 214, 190)); p.dot(108, 18, 10, (226, 178, 60))
    elif k == 2:                                 # the boat to the sea
        p.poly([(22, 78), (106, 78), (90, 96), (36, 96)], (150, 84, 52)); p.poly([(62, 74), (62, 24), (98, 70)], ink)
        for q in range(4):
            p.ring(20 + q * 30, 106, 14, (50, 96, 140), 3, 180, 360)
    else:                                        # the sun, and the stray cat
        p.dot(34, 34, 15, ink)
        for a in range(8):
            p.line([(34 + 20 * math.cos(a * 0.785), 34 + 20 * math.sin(a * 0.785)), (34 + 28 * math.cos(a * 0.785), 34 + 28 * math.sin(a * 0.785))], ink, 3)
        p.dot(80, 88, 20, (70, 60, 56), 14); p.dot(98, 74, 10, (70, 60, 56)); p.line([(62, 86), (48, 66), (54, 52)], (70, 60, 56), 4)
    return paper(p, 10 + k)


def marelle():
    """Hopscotch, painted by hand on the ground of the playground: everything else is cut out."""
    p = Main("marelle", (0, 0, 0))
    c = (222, 214, 190)
    s = 62
    for k, (x, y) in enumerate(((65, 372), (65, 310), (65, 248), (34, 186), (96, 186), (65, 124), (34, 62), (96, 62))):
        q = [(x, y), (x + s, y + 1), (x + s, y + s), (x - 1, y + s)]
        p.line(q, c, 6, True)
        p.write(x + s / 2, y + s / 2 + 2, str(k + 1), 32, c, 0.5, True)
    p.ring(96, 62, 58, c, 6, 180, 360)
    p.write(96, 34, "CIEL", 22, c, 0.4, True)
    im = p.done(192, 448)
    a = np.asarray(im.convert("L"), np.float32)
    rng = np.random.default_rng(9)
    n = np.asarray(Image.fromarray((rng.random((90, 40)) * 255).astype(np.uint8)).resize(im.size, Image.BICUBIC), np.float32)
    return im, Image.fromarray(np.where((a > 70) & (n > 66), 255, 0).astype(np.uint8))


def patere():
    p = Main("patere", (196, 172, 124))
    for k, t in enumerate(("Aube", "Milo", "Sidonie", "Oscar", "Lise")):
        p.write(32 + k * 64, 21, t, 17, (RED, BLUE, (58, 92, 60), (120, 72, 40), (92, 58, 104))[k], 0.5, True)
    return paper(p, 6)


def regle():
    p = Main("regle", (206, 186, 142))
    for k, t in enumerate(("On salue l'arbre en entrant.", "On ne grimpe qu'à trois.", "On rend les plumes trouvées.", "La cloche est à tout le monde.")):
        p.write(24, 28 + k * 32, f"{k + 1}.", 19, RED, 0.2); p.write(48, 28 + k * 32, t, 19, INK, 0.3)
    return paper(p, 7)


# ---------------------------------------------------------------- inn

def coach(p, x, y, s, c, back):
    """A coach seen from the side, cut out in one colour."""
    q = lambda pts: [(x + a * s, y + b * s) for a, b in pts]
    p.poly(q([(-0.62, -0.62), (0.34, -0.66), (0.46, -0.34), (0.40, 0.06), (0.16, 0.20), (-0.50, 0.20), (-0.68, -0.02)]), c)
    p.poly(q([(-0.70, -0.70), (0.40, -0.74), (0.40, -0.64), (-0.70, -0.60)]), c)
    p.poly(q([(0.40, -0.34), (0.78, -0.30), (0.78, -0.20), (0.56, -0.18), (0.62, 0.10), (0.42, 0.10)]), c)
    for a, w in ((-0.36, 0.22), (0.06, 0.22)):
        p.poly(q([(a - w / 2, -0.52), (a + w / 2, -0.52), (a + w / 2, -0.20), (a - w / 2, -0.20)]), back)
    for a, r in ((-0.46, 0.34), (0.50, 0.25)):
        cy = 0.46 - r
        p.ring(x + a * s, y + (cy + 0.02) * s, r * s, c, 0.06 * s)
        for k in range(8):
            t = k * math.pi / 4 + 0.2
            p.line([(x + a * s, y + (cy + 0.02) * s), (x + (a + math.cos(t) * r * 0.95) * s, y + (cy + 0.02 + math.sin(t) * r * 0.95) * s)], c, 0.03 * s)


def enseigne():
    p = Main("enseigne", (96, 38, 34))
    p.frame(14, GOLD, 5, 20); p.frame(26, CREAM, 2, 14)
    p.dot(256, 222, 150, (32, 56, 74))
    p.ring(256, 222, 150, GOLD, 5)
    p.dot(322, 140, 26, (232, 206, 140)); p.dot(333, 134, 23, (32, 56, 74))
    for x, y in ((180, 130), (222, 108), (150, 176), (356, 200), (264, 142)):
        p.dot(x, y, 2.6, CREAM)
    coach(p, 250, 250, 138, CREAM, (212, 140, 52))
    p.line([(118, 320), (394, 320)], GOLD, 4)
    p.write(256, 414, "LE RELAIS", 58, CREAM, 0, True, 1.04)
    p.write(256, 464, "DU CARREFOUR", 34, GOLD, 0, True, 1.08)
    return aged(p.done(512, 512), 20, 0.09)[0]


def tarif():
    p = Main("tarif", (34, 44, 40))
    p.write(192, 50, "La maison propose", 27, (226, 190, 120), 0.5, True)
    p.line([(70, 74), (314, 72)], CHALK, 2)
    for k, (a, b) in enumerate((("Soupe", "2"), ("Lit côté cour", "5"), ("Lit côté pluie", "3"), ("Avoine", "1"), ("Ferrage", "7"), ("Musique", "à votre coeur"))):
        y = 120 + k * 46
        p.write(40, y, a, 26, CHALK, 0.7)
        p.write(342 - (118 if k == 5 else 14), y, b, 26 if k < 5 else 19, CHALK, 0.7)
    p.write(192, 420, "Départ quand tout le monde", 21, (214, 142, 120), 0.8, True)
    p.write(192, 450, "aura fini de rire.", 21, (214, 142, 120), 0.8, True)
    return chalked(p, 21)


def registre():
    p = Main("registre", (222, 206, 166))
    p.line([(256, 0), (256, 384)], (150, 120, 80), 5)
    lines = [("Voyageurs", RED), ("Famille Oriel, 4, et un ours en bois", INK), ("Une dame et son métronome", INK), ("Le facteur, encore", INK), ("Deux amoureux, une seule clef", INK), ("Un monsieur pressé (resté 9 jours)", INK), ("Personne, mais il a plu", INK)]
    for k, (t, c) in enumerate(lines):
        p.write(18, 36 + k * 46, t, 14 if k else 24, c, 0.7)
        p.line([(16, 50 + k * 46), (240, 50 + k * 46)], (170, 150, 120), 0.8)
    for k, t in enumerate(("La malle du soir n'est pas venue.", "On garde la table mise.", "", "Le lendemain non plus.", "", "La lampe, on la remplit chacun", "son tour.  Merci.")):
        p.write(274, 40 + k * 42, t, 14.5, BLUE if k > 4 else INK, 0.7)
    return paper(p, 22)


def cles():
    p = Main("cles", (112, 76, 46))
    for k in range(8):
        x, y = 32 + (k % 2) * 64, 64 + (k // 2) * 128
        p.dot(x, y - 34, 17, CREAM); p.write(x, y - 33, str(k + 1), 21, RED, 0, True)
        if k not in (3, 6):
            p.dot(x, y - 6, 3, GOLD); p.line([(x, y - 4), (x, y + 34)], GOLD, 3.4); p.ring(x, y + 42, 8, GOLD, 3); p.line([(x, y + 4), (x + 9, y + 4)], GOLD, 3); p.line([(x, y + 12), (x + 7, y + 12)], GOLD, 3)
    return aged(p.done(128, 512), 23, 0.02)[0]


# ---------------------------------------------------------------- end of the line

STOPS = ("Quai aux Plumes", "Pont des Lanternes", "Halles basses", "Les Orangers", "Verrerie", "Trois-Fontaines", "Belle-Rive", "Le Terminus")


def horaires():
    p = Main("horaires", (226, 218, 196))
    p.d.rectangle((0, 0, 512 * K, 112 * K), fill=BLUE)
    p.dot(64, 56, 36, (206, 150, 60)); p.write(64, 58, "7", 50, BLUE, 0, True)
    p.write(300, 40, "HORAIRES", 42, CREAM, 0, True, 1.05); p.write(300, 82, "vers la mer et retour", 21, GOLD, 0, True)
    for k, t in enumerate(STOPS):
        y = 150 + k * 62
        if k % 2 == 0:
            p.d.rectangle((14 * K, (y - 28) * K, 498 * K, (y + 30) * K), fill=(208, 200, 178))
        p.write(26, y, t, 20, INK)
        for i in range(5):
            p.write(268 + i * 51, y, "%d.%02d" % (6 + i * 3 + (k * 7) // 60, (k * 7 + i * 11) % 60), 17, INK, 0, True)
    p.line([(238, 118), (238, 640)], BLUE, 2)
    p.write(256, 672, "Par temps de brume, le conducteur siffle.", 19, RED, 0, True)
    p.write(256, 706, "Les jours de fête, on descend où l'on veut.", 19, RED, 0, True)
    p.frame(7, BLUE, 5, 10)
    return enamel(p, 30, 0.045)


def ligne():
    p = Main("ligne", (24, 78, 66))
    p.frame(8, CREAM, 4, 10)
    p.write(256, 52, "LIGNE 7", 46, CREAM, 0, True, 1.05)
    pts = [(110, 118), (110, 208), (180, 278), (180, 360), (120, 430), (120, 520), (200, 600), (200, 690)]
    p.line(pts, GOLD, 9)
    for k, ((x, y), t) in enumerate(zip(pts, STOPS)):
        p.dot(x, y, 14, CREAM); p.dot(x, y, 8, RED if k == 7 else (24, 78, 66))
        p.write(x + 28, y, t, 23 if k < 7 else 27, CREAM if k < 7 else GOLD)
    for q in range(4):
        p.ring(330 + q * 36, 728, 17, (120, 170, 176), 4, 180, 360)
    return enamel(p, 31, 0.035)


def plate(cell, back, lines, seed, border=CREAM, chips=0.035):
    p = Main(cell, back)
    p.frame(7, border, 4, 8)
    for y, t, s, c in lines:
        p.write(p.w / 2, y, t, s, c, 0, True, 1.04)
    return enamel(p, seed, chips)


def journal():
    p = Main("journal", (212, 200, 170))
    p.write(128, 28, "LE BRUIT DE L'EAU", 23, INK, 0, True)
    p.line([(12, 46), (244, 46)], INK, 2)
    p.write(128, 64, "La guerre est finie : que faire de ses dimanches ?", 9.6, INK, 0, True)
    p.d.rectangle((14 * K, 82 * K, 124 * K, 158 * K), fill=(150, 140, 118))
    p.owl(69, 122, 30, (70, 62, 50), (190, 180, 156))
    for x, y0 in ((14, 172), (134, 84)):
        y = y0
        while y < 244:
            p.line([(x, y), (x + p.rng.uniform(88, 108), y)], (92, 84, 70), 1.6)
            y += 8
    return paper(p, 33)


def barbier():
    p = Main("barbier", (38, 92, 96))
    p.frame(8, GOLD, 4, 8)
    p.write(256, 66, "BARBIER", 66, CREAM, 0, True, 1.16)
    for s in (-1, 1):                            # open scissors on both sides
        x = 256 + s * 206
        for e in (-1, 1):
            p.line([(x - e * 13, 92), (x + e * 15, 34)], GOLD, 4); p.ring(x - e * 15, 98, 7, GOLD, 3)
    return aged(p.done(512, 128), 40, 0.07)[0]


def nouvelles():
    p = Main("nouvelles", (34, 44, 40))
    p.write(256, 36, "Barbe 1 · Cheveux 2 · Moustache : à débattre", 21, CHALK, 0.5, True)
    p.write(256, 74, "Nouvelles du jour : le lilas a encore gagné.", 22, (226, 190, 120), 0.6, True)
    p.write(256, 106, "On coupe aussi les fleurs.", 18, CHALK, 0.6, True)
    return chalked(p, 41)


def lavoir():
    return plate("lavoir", (228, 220, 198), [(50, "LAVOIR", 38, BLUE), (104, "On lave ici le linge,", 19, INK), (130, "pas les histoires.", 19, INK), (178, "Savon : boîte de gauche", 16, RED), (204, "Chansons : tout le monde", 16, RED)], 42, BLUE)


def frise(cell, back, a, b, c):
    """Band painted along a caravan: leaves, stars and a running stem."""
    p = Main(cell, back)
    for y in (8, 120):
        p.line([(0, y), (512, y)], a, 5)
    p.line([(x, 64 + 20 * math.sin(x / 512 * math.tau * 3)) for x in range(0, 513, 8)], a, 4)
    for k in range(12):
        x = 21 + k * 42.7
        y = 64 + 20 * math.sin(x / 512 * math.tau * 3)
        s = 1 if k % 2 else -1
        leaf(p, x, y, s * 1.1, 34, 8, b); leaf(p, x, y, s * 1.9, 28, 7, b)
        if k % 2:
            for i in range(6):
                p.dot(x - 14 + 8 * math.cos(i * 1.047), y - s * 26 + 8 * math.sin(i * 1.047), 5.4, c)
            p.dot(x - 14, y - s * 26, 4.4, a)
    return aged(p.done(512, 128), 50 + len(cell), 0.06)[0]


def famille():
    p = Main("famille", (44, 62, 88))
    p.frame(8, GOLD, 4, 8)
    p.write(256, 50, "FAMILLE ORIEL", 46, CREAM, 0, True, 1.06)
    p.write(256, 96, "montreurs d'étoiles, de père en fille", 21, GOLD, 0, True)
    return aged(p.done(512, 128), 52, 0.06)[0]


def cartes():
    """Postcards pinned one over the other: every road they took."""
    p = Main("cartes", (122, 86, 54))
    for k in range(9):
        x, y = 14 + (k % 3) * 80 + p.rng.uniform(-4, 4), 14 + (k // 3) * 80 + p.rng.uniform(-4, 4)
        w, h = 68, 60
        sky, land = [((150, 184, 190), (84, 116, 76)), ((224, 186, 130), (120, 84, 70)), ((96, 128, 160), (50, 78, 92))][k % 3]
        p.poly([(x - 3, y - 3), (x + w + 3, y - 3), (x + w + 3, y + h + 3), (x - 3, y + h + 3)], (226, 214, 186))
        p.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], sky)
        p.poly([(x, y + h)] + [(x + w * i / 8, y + h * (0.62 - 0.22 * math.sin(i * 0.9 + k))) for i in range(9)] + [(x + w, y + h)], land)
        p.dot(x + 52, y + 14, 6, (240, 222, 170))
        p.dot(x + w / 2, y, 2.6, RED)
    return paper(p, 53)


def etoiles():
    p = Main("etoiles", (30, 42, 66))
    for r in (112, 78, 44):
        p.ring(128, 128, r, GOLD, 1.6)
    rng = p.rng
    pts = [(128 + 104 * math.sqrt(q) * math.cos(a), 128 + 104 * math.sqrt(q) * math.sin(a)) for q, a in zip(rng.random(46), rng.uniform(0, 6.283, 46))]
    for x, y in pts:
        p.dot(x, y, rng.uniform(1.0, 3.2), CREAM)
    for i in range(0, 24, 4):
        p.line(sorted(pts[i:i + 4]), (140, 150, 170), 1)
    return paper(p, 54, 0.005)


def toise():
    """Height chart: the same child, line after line."""
    p = Main("toise", (206, 186, 142))
    for k in range(19):
        p.line([(0, 12 + k * 20), (30 if k % 5 == 0 else 16, 12 + k * 20)], INK, 1.6)
    for k, (y, t) in enumerate(((330, "Lou, 3 ans"), (268, "Lou, 5 ans"), (214, "Lou, 7 ans"), (160, "Lou, 9 ans"), (64, "Lou est parti"), (84, "sur la mer"))):
        if k < 5:
            p.line([(10, y + 12), (118, y + 12)], RED, 1.6)
        p.write(36, y, t, 14, INK, 0.7)
    return paper(p, 55)


def poeme():
    p = Main("poeme", (222, 208, 172))
    for k, t in enumerate(("Le dernier tram n'est pas en retard,", "il attend que l'herbe ait fini", "de monter.", "", "Moi non plus, je ne suis pas en retard.", "J'ai mis mes chaussures à sécher.")):
        p.write(26, 40 + k * 36, t, 18, INK, 0.8)
    return paper(p, 56)


def mot():
    p = Main("mot", (226, 214, 180))
    for k, t in enumerate(("Prenez une assiette.", "Laissez la lampe.", "Rapportez une", "histoire.")):
        p.write(20, 36 + k * 38, t, 20, BLUE, 0.9)
    return paper(p, 57)


def carnet():
    p = Main("carnet", (222, 208, 172))
    p.line([(192, 0), (192, 256)], (150, 120, 80), 4)
    for k, t in enumerate(("Mardi. Lessive.", "Le lilas blanc a fleuri", "avant le mauve.", "Pari perdu.", "", "Mercredi. Un voyageur.")):
        p.write(14, 30 + k * 36, t, 13.5, INK, 0.8)
    for k, t in enumerate(("Il a dormi, il a laissé", "du pain et un caillou.", "", "Joli caillou.")):
        p.write(206, 30 + k * 36, t, 13.5, INK, 0.8)
    p.dot(286, 206, 22, (150, 140, 120), 15)
    return paper(p, 58)


def eau():
    """Reserve: a weathered painted board without letters, a hand pointing at the water."""
    p = Main("eau", (44, 84, 92))
    p.frame(10, CREAM, 3, 12)
    for q in range(3):
        p.line([(34 + i * 8, 170 + q * 20 + 6 * math.sin(i * 0.8 + q)) for i in range(25)], CREAM, 4)
    p.poly([(60, 84), (150, 84), (150, 72), (204, 100), (150, 128), (150, 116), (60, 116)], GOLD)
    return aged(p.done(256, 256), 59, 0.08)[0]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGB", (2048, 2048), (120, 96, 66))
    alpha = Image.new("L", (2048, 2048), 255)
    made = {
        "terminus": plate("terminus", BLUE, [(66, "TERMINUS", 72, CREAM)], 32), "kiosque": plate("kiosque", (132, 46, 40), [(48, "JOURNAUX · TISANES", 40, CREAM), (96, "on lit d'abord, on paie en sortant", 20, GOLD)], 34, GOLD),
        "girouette": plate("girouette", (30, 30, 30), [(50, "7   BORD DE MER", 50, (228, 214, 170))], 35, (60, 58, 54), 0.02), "sept": plate("sept", (206, 150, 60), [(66, "7", 84, BLUE)], 36, BLUE),
        "rue": plate("rue", BLUE, [(66, "RUE DES LILAS", 54, CREAM)], 43), **{f"n{k}": plate(f"n{k}", BLUE, [(66, str(k), 78, CREAM)], 60 + k) for k in (1, 3, 5)},
        "frise_a": frise("frise_a", (128, 44, 38), GOLD, (72, 104, 78), (226, 208, 166)), "frise_b": frise("frise_b", (34, 80, 88), CREAM, (206, 150, 60), (190, 84, 60)),
        **{f"dessin_{k}": dessin(k) for k in range(4)},
    }
    for name, (x, y, w, h) in CELLS.items():
        im = made.get(name) or globals()[name]()
        if isinstance(im, tuple):
            im, cut = im
            alpha.paste(cut, (x, y))
            im = Image.new("RGB", im.size, (212, 204, 182))
        assert im.size == (w, h), name
        sheet.paste(im, (x, y))
    sheet.putalpha(alpha)
    sheet.save(OUT / "ecrits.webp", quality=74, alpha_quality=40, method=6)
    print(f"ecrits.webp : {(OUT / 'ecrits.webp').stat().st_size // 1024} Ko")


if __name__ == "__main__":
    main()
