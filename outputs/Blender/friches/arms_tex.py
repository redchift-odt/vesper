"""Motifs gravés, ciselés et émaillés des armes : dessinés ici, projetés par Kit.engrave().

    python arms_tex.py            écrit work/arms/tex/*.png (hors du dépôt)

Rouge : trait net. Vert : creux adouci. Bleu : champ à émailler. Aucune image extérieure.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[3] / "work" / "arms" / "tex"
TAU = 2 * math.pi
K = 3


class Plate:
    """Planche en unités libres : (0, 0) en bas à gauche, hauteur h, largeur w."""

    def __init__(self, w, h, px=1024):
        self.s = px / max(w, h) * K
        self.w, self.h = w, h
        self.size = (round(w * self.s), round(h * self.s))
        self.line, self.field = Image.new("L", self.size, 0), Image.new("L", self.size, 0)
        self.dl, self.df = ImageDraw.Draw(self.line), ImageDraw.Draw(self.field)

    def at(self, p):
        return p[0] * self.s, (self.h - p[1]) * self.s

    def stroke(self, pts, w0, w1=None, both=False, draw=None, ink=255):
        """Trait de burin : s'affine vers sa fin (both : aux deux bouts)."""
        d = draw or self.dl
        w1 = w0 if w1 is None else w1
        pts = np.asarray(pts, float)
        n = len(pts)
        for i in range(n - 1):
            t = i / max(n - 2, 1)
            w = w0 + (w1 - w0) * t
            if both:
                w = w1 + (w0 - w1) * math.sin(math.pi * t)
            a, b = self.at(pts[i]), self.at(pts[i + 1])
            r = w * self.s / 2
            d.line([a, b], fill=ink, width=max(1, round(r * 2)))
            d.ellipse([b[0] - r, b[1] - r, b[0] + r, b[1] + r], fill=ink)

    def fill(self, pts, draw=None, ink=255):
        (draw or self.dl).polygon([self.at(p) for p in pts], fill=ink)

    def disc(self, c, r, draw=None, ink=255):
        x, y = self.at(c)
        r *= self.s
        (draw or self.dl).ellipse([x - r, y - r, x + r, y + r], fill=ink)

    def drop(self, base, a, length, width, ink=255):
        """Feuille en goutte, nervure réservée."""
        d, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
        t = np.linspace(0, 1, 14)
        w = width / 2 * np.sin(np.pi * t ** 0.75) ** 1.1
        bend = 0.18 * length * t ** 2
        c = np.asarray(base)[None] + d * (t * length)[:, None] + n * bend[:, None]
        self.fill(np.vstack([c + n * w[:, None], (c - n * w[:, None])[::-1]]), ink=ink)

    def save(self, name, soft=0.006, frame=0.0):
        size = (self.size[0] // K, self.size[1] // K)
        line = self.line.resize(size, Image.LANCZOS)
        g = self.line.filter(ImageFilter.GaussianBlur(soft * self.s)).resize(size, Image.LANCZOS)
        g = Image.fromarray(np.clip(np.asarray(g, float) * 1.35, 0, 255).astype(np.uint8))
        field = self.field.resize(size, Image.LANCZOS)
        OUT.mkdir(parents=True, exist_ok=True)
        Image.merge("RGB", (line, g, field)).save(OUT / f"{name}.png")


def spiral(c, a, r, turns, hand=1, n=60, tight=0.85):
    """Volute qui part du bord (angle a) et s'enroule vers c."""
    t = np.linspace(0, 1, n)
    q = a + hand * turns * TAU * t
    k = r * (1 - tight * t ** 0.85)
    return np.stack([c[0] + k * np.cos(q), c[1] + k * np.sin(q)], 1)


def scrollwork(name, w, h, count, seed=1, stem=0.030, leaves=1.0, border=True, fill_leaf=True):
    """Rinceau : tige ondulante, une volute dans chaque boucle, feuilles sur le dos."""
    rng = np.random.default_rng(seed)
    p = Plate(w, h)
    m = 0.13 * h if border else 0.02 * h
    step = (w - 2 * m) / count
    amp = (h - 2 * m) * 0.36
    x = np.linspace(m, w - m, count * 40)
    phase = lambda u: math.pi * (u - m) / step
    main = np.stack([x, [h / 2 + amp * math.sin(phase(u)) for u in x]], 1)
    p.stroke(main, stem * h * 1.5, stem * h * 0.8)
    for i in range(count):
        hand = 1 if i % 2 == 0 else -1
        cx = m + (i + 0.5) * step
        c = (cx, h / 2 - hand * amp * 0.14)
        r = min(step * 0.40, (h - 2 * m) * 0.36)
        s = spiral(c, math.pi if hand > 0 else math.pi, r, 1.55 + rng.uniform(-0.1, 0.1), hand * -1)
        p.stroke(s, stem * h * 1.5, stem * h * 0.7)
        p.disc(s[-1], stem * h * 1.5)
        for j in range(8, 46, 5):
            d = s[j] - s[j - 1]
            a = math.atan2(d[1], d[0]) + hand * 0.75
            size = r * (0.86 - 0.012 * j) * leaves * rng.uniform(0.85, 1.15)
            p.drop(s[j], a, size, size * 0.46)
        for s2 in (-1, 1):
            q = main[min(len(main) - 2, int((i + 0.5) * 40) + s2 * 13)]
            a = math.atan2(hand, s2 * 0.9)
            p.drop(q, a + rng.uniform(-0.2, 0.2), h * 0.30 * leaves, h * 0.13 * leaves)
    if border:
        frame(p, 0.035 * h, 0.018 * h)
    p.save(name)


def frame(p, inset, width, r=None):
    r = r or inset * 2.2
    for k, wd in ((1.0, width), (2.1, width * 0.45)):
        a = inset * k
        pts = []
        for cx, cy, q in ((p.w - a - r, p.h - a - r, 0), (a + r, p.h - a - r, 1), (a + r, a + r, 2), (p.w - a - r, a + r, 3)):
            for t in np.linspace(0, math.pi / 2, 8):
                pts.append((cx + r * math.cos(q * math.pi / 2 + t), cy + r * math.sin(q * math.pi / 2 + t)))
        p.stroke(pts + [pts[0]], wd)


def waves(name, w, h, count, field=True, border=True):
    """Vagues à volutes (cartouche du Breakwater)."""
    p = Plate(w, h)
    m = 0.10 * h if border else 0
    if field:
        r = 0.16 * h
        pts = []
        for cx, cy, q in ((w - m - r, h - m - r, 0), (m + r, h - m - r, 1), (m + r, m + r, 2), (w - m - r, m + r, 3)):
            for t in np.linspace(0, math.pi / 2, 8):
                pts.append((cx + r * math.cos(q * math.pi / 2 + t), cy + r * math.sin(q * math.pi / 2 + t)))
        p.fill(pts, p.df)
        p.stroke(pts + [pts[0]], 0.035 * h)
    rows = 2 if field else 1
    for row in range(rows - 1, -1, -1):
        y0 = m + (h - 2 * m) * (0.05 + 0.36 * row)
        step = (w - 2 * m) / count
        for i in range(-1, count + 1):
            x = m + (i + 0.5 * (row % 2) + 0.5) * step
            if x < m + step * 0.45 or x > w - m - step * 0.35:
                continue
            r = step * 0.27
            c = (x, y0 + r * 1.15)
            s = spiral(c, -0.35, r, 1.25, 1, tight=0.80)
            tail = np.array([(x - step * 0.62, y0 - 0.02 * h), (x - step * 0.25, y0 + 0.01 * h), (x + step * 0.12, y0 + r * 0.35)])
            t = np.linspace(0, 1, 20)[:, None]
            curve = (1 - t) ** 2 * tail[0] + 2 * t * (1 - t) * tail[1] + t ** 2 * s[0]
            p.stroke(np.vstack([curve, s]), 0.036 * h, 0.026 * h)
            p.disc(s[-1], 0.022 * h)
            for k in (0.12,):
                q = curve + np.array([0, -k * h * 0.55])
                p.stroke(q[4:-2], 0.012 * h, 0.005 * h, both=True)
    if field:
        p.line = Image.fromarray(np.minimum(np.asarray(p.line), np.asarray(p.field.filter(ImageFilter.MaxFilter(9)))))
        p.dl = ImageDraw.Draw(p.line)
        p.stroke(pts + [pts[0]], 0.035 * h)
        # Étoile du soir au-dessus des vagues.
        star(p, (w * 0.80, h * 0.78), 0.105 * h, 8)
    p.save(name)


def star(p, c, r, n, inner=0.34):
    pts = []
    for i in range(n * 2):
        k = r * ((1.0 if i % 4 == 0 else 0.66) if i % 2 == 0 else inner * 0.6)
        a = math.pi / 2 + math.pi * i / n
        pts.append((c[0] + k * math.cos(a), c[1] + k * math.sin(a)))
    p.fill(pts)


def running(name, w, h, count, kind="wave"):
    """Frise courante, raccordable dans la longueur."""
    p = Plate(w, h, 1536)
    step = w / count
    for y in (0.07 * h, 0.93 * h):
        p.stroke([(0, y), (w, y)], 0.045 * h)
    for i in range(-1, count + 1):
        x = (i + 0.5) * step
        if kind == "wave":
            r = min(step * 0.30, h * 0.27)
            s = spiral((x, h * 0.50), -0.6, r, 1.2, 1)
            t = np.linspace(0, 1, 20)[:, None]
            curve = (1 - t) ** 2 * np.array([x - step * 0.72, h * 0.18]) + 2 * t * (1 - t) * np.array([x + step * 0.15, h * 0.08]) + t ** 2 * s[0]
            p.stroke(np.vstack([curve, s]), 0.085 * h, 0.05 * h)
            p.disc(s[-1], 0.06 * h)
        elif kind == "leaf":
            for sgn in (-1, 1):
                p.drop((x - step * 0.4, h * 0.5), sgn * 0.62, step * 0.85, h * 0.20)
            p.disc((x - step * 0.42, h * 0.5), 0.05 * h)
        elif kind == "lozenge":
            p.stroke([(x - step / 2, h * 0.5), (x, h * 0.82), (x + step / 2, h * 0.5), (x, h * 0.18), (x - step / 2, h * 0.5)], 0.05 * h)
            p.disc((x, h * 0.5), 0.09 * h)
        elif kind == "flame":
            t = np.linspace(0, 1, 24)
            for dx, k in ((0, 1.0), (step * 0.5, 0.66)):
                c = np.stack([x + dx + 0.10 * step * np.sin(t * 5), h * 0.12 + t * h * 0.72 * k], 1)
                ww = step * 0.30 * k * np.sin(np.pi * np.clip(t, 0.02, 1) ** 0.6) ** 0.9
                p.fill(np.vstack([c + np.stack([ww, 0 * ww], 1), (c - np.stack([ww, 0 * ww], 1))[::-1]]))
        elif kind == "stitch":
            p.stroke([(x - step * 0.36, h * 0.5), (x + step * 0.36, h * 0.5)], 0.16 * h)
        elif kind == "frost":
            for a in (0, 1, 2):
                q = math.pi * a / 3 + math.pi / 6
                d = np.array([math.cos(q), math.sin(q)]) * h * 0.32
                c0 = np.array([x, h * 0.5])
                p.stroke([c0 - d, c0 + d], 0.045 * h)
                for sg in (-1, 1):
                    for z in (0.55, 0.8):
                        e = c0 + sg * d * z
                        for tt in (-1, 1):
                            qq = q + (0 if sg > 0 else math.pi) + tt * 0.9
                            p.stroke([e, e + np.array([math.cos(qq), math.sin(qq)]) * h * 0.10], 0.03 * h)
    p.save(name)


def crystal(name, r=1.0):
    p = Plate(2.2 * r, 2.2 * r)
    c = np.array([1.1 * r, 1.1 * r])
    p.disc(c, 1.05 * r, p.df)
    for i in range(6):
        a = TAU * i / 6 + math.pi / 6
        d = np.array([math.cos(a), math.sin(a)])
        p.stroke([c, c + d * 0.95 * r], 0.05 * r, 0.025 * r)
        for z, l in ((0.30, 0.20), (0.50, 0.30), (0.70, 0.20), (0.85, 0.10)):
            for t in (-1, 1):
                q = a + t * math.pi / 3
                p.stroke([c + d * z * r, c + d * z * r + np.array([math.cos(q), math.sin(q)]) * l * r], 0.035 * r, 0.015 * r)
        e = c + d * 0.17 * r
        p.fill([e + np.array([math.cos(a + k), math.sin(a + k)]) * 0.07 * r for k in (0, math.pi / 2, math.pi, -math.pi / 2)])
    p.save(name)


def dial(name):
    """Cadran : minuterie, chiffres romains, rosace."""
    p = Plate(2.2, 2.2)
    c = np.array([1.1, 1.1])
    P = lambda a, r: c + np.array([math.sin(a), math.cos(a)]) * r
    ring = lambda r, w, d=None: p.stroke([P(TAU * i / 90, r) for i in range(91)], w, draw=d)
    p.disc(c, 1.04, p.df)
    ring(1.05, 0.03)
    ring(0.93, 0.012)
    ring(0.60, 0.012)
    for i in range(60):
        p.stroke([P(TAU * i / 60, 0.93), P(TAU * i / 60, 0.98 if i % 5 else 1.04)], 0.014 if i % 5 else 0.03)
    roman = ["XII", "I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    wide = {"I": 0.055, "V": 0.115, "X": 0.115}
    for i, t in enumerate(roman):
        a = TAU * i / 12
        total = sum(wide[q] for q in t)
        x = -total / 2
        T = np.array([math.cos(a), -math.sin(a)])
        N = np.array([math.sin(a), math.cos(a)])
        for q in t:
            m = x + wide[q] / 2
            base = c + N * 0.765
            L = lambda u, v: base + T * u + N * v
            if q == "I":
                p.stroke([L(m, -0.10), L(m, 0.10)], 0.030)
            elif q == "V":
                p.stroke([L(m - 0.045, 0.10), L(m, -0.10)], 0.030)
                p.stroke([L(m, -0.10), L(m + 0.045, 0.10)], 0.013)
            else:
                p.stroke([L(m - 0.045, 0.10), L(m + 0.045, -0.10)], 0.030)
                p.stroke([L(m - 0.045, -0.10), L(m + 0.045, 0.10)], 0.013)
            x += wide[q]
    for i in range(12):
        p.drop(P(TAU * i / 12, 0.10), math.pi / 2 - TAU * i / 12, 0.40, 0.13)
    p.save(name)


def bell(name):
    """Cloche sous une étoile, branches de laurier : la marque des artisans du Refuge."""
    p = Plate(2.0, 2.0)
    y = np.linspace(0, 1, 30)
    prof = 0.20 + 0.10 * y ** 0.8 + 0.20 * np.clip((y - 0.72) / 0.28, 0, 1) ** 2
    pts = [(1 + w, 1.42 - 0.80 * t) for w, t in zip(prof, y)]
    p.fill(pts + [(2 - x, q) for x, q in pts[::-1]] + [])
    p.fill([(1 + 0.20 * math.cos(a), 1.42 + 0.14 * math.sin(a)) for a in np.linspace(0, math.pi, 14)])
    for yy, ww in ((1.30, 0.21), (0.86, 0.27), (0.74, 0.32)):
        p.stroke([(1 - ww, yy), (1 + ww, yy)], 0.022, ink=0)
    p.disc((1, 0.55), 0.075)
    star(p, (1, 1.76), 0.13, 8)
    for s in (-1, 1):
        c = np.array([(1 + s * (0.16 + 0.62 * math.sin(t * 1.75)), 0.28 + 1.05 * t) for t in np.linspace(0, 1, 40)])
        p.stroke(c, 0.03, 0.012)
        for j in range(4, 40, 5):
            d = c[j] - c[j - 1]
            a = math.atan2(d[1], d[0])
            for k in (-1, 1):
                p.drop(c[j], a + k * 0.75, 0.19, 0.075)
    p.save(name)


def hatch(name, n=26):
    """Quadrillage de poignée."""
    p = Plate(1, 1)
    for i in range(-n, 2 * n):
        t = i / n
        p.stroke([(t, 0), (t + 0.55, 1)], 0.011)
        p.stroke([(t + 0.55, 0), (t, 1)], 0.011)
    p.save(name, soft=0.004)


def planks(name, w=3.0, h=1.0, n=5):
    """Bordés à clins d'une coque : virures et chevilles."""
    p = Plate(w, h)
    x = np.linspace(0, w, 60)
    for i in range(n):
        y = h * (i + 0.5) / n + 0.10 * h * ((x / w - 0.4) ** 2 - 0.2)
        p.stroke(np.stack([x, y], 1), 0.030 * h)
        for q in np.arange(0.12, w, 0.34):
            yy = np.interp(q, x, y)
            p.disc((q + 0.17 * (i % 2), yy + 0.055 * h), 0.014 * h)
    p.save(name, soft=0.012)


def threads(name, w=3.0, h=1.0):
    """Trame et chaîne : fils croisés et navette."""
    p = Plate(w, h)
    x = np.linspace(0.06 * h, w - 0.06 * h, 200)
    for i in range(7):
        y = h * (0.20 + 0.10 * i)
        p.stroke(np.stack([x, y + 0.035 * h * np.sin(x * 9 + (i % 2) * math.pi)], 1), 0.018 * h)
    for q in np.arange(0.1, w, math.pi / 9):
        p.stroke([(q, 0.12 * h), (q, 0.88 * h)], 0.010 * h)
    c = np.array([w / 2, h / 2])
    t = np.linspace(-1, 1, 40)
    up = np.stack([c[0] + t * 0.62, c[1] + 0.17 * np.sqrt(np.clip(1 - t ** 2, 0, 1)) ** 1.3], 1)
    lo = np.stack([up[:, 0], 2 * c[1] - up[:, 1]], 1)
    p.fill(np.vstack([up, lo[::-1]]), ink=0)
    p.stroke(np.vstack([up, lo[::-1]]), 0.03 * h)
    p.stroke(spiral((c[0], c[1]), 0, 0.10, 3, 1), 0.02 * h)
    frame(p, 0.035 * h, 0.03 * h)
    p.save(name)


if __name__ == "__main__":
    waves("vagues", 2.9, 1.0, 4)
    running("frise_vague", 12.0, 1.0, 14, "wave")
    running("frise_feuille", 12.0, 1.0, 12, "leaf")
    running("frise_losange", 12.0, 1.0, 16, "lozenge")
    running("frise_flamme", 12.0, 1.0, 18, "flame")
    running("frise_givre", 12.0, 1.0, 12, "frost")
    scrollwork("rinceau_long", 5.0, 1.0, 6, 2)
    scrollwork("rinceau", 2.6, 1.0, 3, 5)
    scrollwork("rinceau_nu", 4.0, 1.0, 5, 8, border=False)
    crystal("cristal")
    dial("cadran")
    bell("cloche")
    hatch("quadrillage")
    planks("bordes")
    threads("trame")
    names = ["vagues", "frise_vague", "frise_feuille", "frise_losange", "frise_flamme", "frise_givre", "rinceau_long", "rinceau", "rinceau_nu", "cristal", "cadran", "cloche", "quadrillage", "bordes", "trame"]
    sheet = Image.new("RGB", (1560, 1300))
    x = y = row = 0
    for n in names:
        im = Image.open(OUT / f"{n}.png")
        im.thumbnail((510, 260))
        if x + im.width > 1560:
            x, y, row = 0, y + row + 6, 0
        sheet.paste(im, (x, y))
        x, row = x + im.width + 8, max(row, im.height)
    sheet.save(OUT.parent / "motifs.jpg", quality=90)
