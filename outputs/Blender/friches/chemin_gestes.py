"""What there is to do in the places of the paths: a post horn, a gramophone and its record, a board of
departures with its crank. Shapes only; sites/<key>.gd and sites/chemins/*.gd make them live.

    python chemin_gestes.py atlas      writes tex/chemins/palettes.webp, the letters of the board
"""
import math
import sys

import numpy as np

import village_kit as V
from chemin_kit import Lieu, X, Z
from ruinlib import UP, unit, vec
from village_kit import TAU, GAME

LETTERS = " ABCDEFGHIJKLMNOPQRSTUVWXYZÉÈÊÎÔÇ0123456789'’-:.,!?←↑→↓↗↘↙↖"      # one cell each, 10 to a row


def flare(m, a, b, r0, r1, tint, turns=22, curl=2.4):
    """A bell of brass from a to b, seen from both sides."""
    d = unit(b - a)
    l = float(np.linalg.norm(b - a))
    t = np.linspace(0, 1, 9)
    out = [(r0 + (r1 - r0) * k ** curl, l * k) for k in t]
    m.turned(a, out + [(out[-1][0] + 0.006, l + 0.002), (out[-1][0] - 0.004, l + 0.006)], tint, V.METAL, turns, axis=d)
    m.turned(a, [(max(r - 0.004, 0.002), h) for r, h in reversed(out)], V.OCHRE, V.METAL, turns, axis=d)


def cor(out):
    """The horn of the mail: one turn and a half of brass, hung by its red cord. The hook is at the origin."""
    m = Lieu(1101)
    r = 0.155
    c = vec(0, -0.42, 0.035)
    t = np.linspace(0, TAU * 1.42, 44)
    a0 = -2.35
    ring = np.stack([c[0] + r * np.sin(a0 + t), c[1] + r * np.cos(a0 + t), c[2] + 0.030 * t / t[-1]], 1)
    m.tube(ring, 0.0115, V.BRASS, sides=10)
    end = unit(ring[-1] - ring[-2])
    flare(m, ring[-1], ring[-1] + end * 0.27, 0.0115, 0.088, V.BRASS)
    first = unit(ring[0] - ring[1])
    m.tube([ring[0], ring[0] + first * 0.12], 0.010, V.BRASS, sides=10)
    m.turned(ring[0] + first * 0.12, [(0.010, 0), (0.012, 0.02), (0.008, 0.035), (0.020, 0.06), (0.021, 0.066), (0.008, 0.058)], V.BRASS, V.METAL, 12, axis=first)
    for k in (6, 17, 29, 38):                    # ferrules
        d = unit(ring[k + 1] - ring[k])
        m.turned(ring[k] - d * 0.010, [(0.0115, 0), (0.0165, 0.003), (0.0165, 0.017), (0.0115, 0.020)], V.COPPER, V.METAL, 10, axis=d)
    # Cord, its two tassels, a sprig of lavender somebody slipped in.
    top = c + vec(0, r + 0.008, 0.012)
    for s in (-1, 1):
        q = np.linspace(0, 1, 7)
        m.tube(np.stack([s * 0.050 * np.sin(q * math.pi) + 0 * q, top[1] * (1 - q) + 0.0 * q, c[2] * (1 - q) + 0.02 * q], 1), 0.0075, V.MADDER, V.LINEN, 6)
        p = top + vec(s * 0.045, -0.02, 0.02)
        m.tube([top + vec(0, 0.02, 0), p + vec(0, 0.0, 0), p - UP * 0.20], 0.006, V.MADDER, V.LINEN, 6)
        m.turned(p - UP * 0.32, [(0.021, 0), (0.024, 0.05), (0.017, 0.10), (0.022, 0.115), (0.008, 0.135)], V.MADDER, V.LINEN, 9)
    m.finish(out, "cor", 24, False)


def crochet(m, p, n):
    """The iron hook the horn hangs from, and the small plate that says whose it is."""
    n = unit(vec(*n))
    m.cube(p - n * 0.055 + UP * 0.02, (0.07, 0.15, 0.02), V.METAL, V.IRON, x=np.cross(UP, n), bevel=0.004)
    q = np.linspace(0, 1.25 * math.pi, 9)
    m.tube(np.stack([p + n * (-0.045 + 0.045 * math.sin(k)) + UP * (0.035 * math.cos(k) - 0.01) for k in q]), 0.007, V.IRON, sides=6)


def gramophone(m, p, yaw):
    """A talking machine on a sewing table: oak box, brass arm, a morning glory for a mouth. Record apart (disque)."""
    with m.at(p, yaw):
        # Little table with turned legs, a crocheted cloth hanging at the corners.
        m.cube((0, 0.655, 0), (0.62, 0.035, 0.52), V.OAK, V.UMBER, bevel=0.01)
        m.cube((0, 0.60, 0), (0.54, 0.09, 0.44), V.OAK, V.UMBER, bevel=0.008)
        for sx in (-1, 1):
            for sz in (-1, 1):
                m.turned((sx * 0.245, 0, sz * 0.195), [(0.016, 0), (0.026, 0.05), (0.017, 0.12), (0.024, 0.30), (0.030, 0.36), (0.019, 0.42), (0.027, 0.50), (0.027, 0.60)], V.UMBER, V.OAK, 10)
        m.collide_box(vec(0, 0.45, 0), X, UP, Z, vec(0.30, 0.45, 0.25))
        n = 13
        P = np.array([[(u * 0.38, 0.676 - max(0.0, abs(u) * 0.38 - 0.31) * 1.7 - max(0.0, abs(v) * 0.34 - 0.26) * 1.7 + 0.006 * math.sin(u * 9) * math.sin(v * 7), v * 0.34) for v in np.linspace(-1, 1, n)] for u in np.linspace(-1, 1, n)])
        m.sheet(P, V.LINEN, V.CREAM, 0.05)
        # The box and its mouldings.
        m.cube((0, 0.79, 0), (0.40, 0.19, 0.40), V.OAK, V.HONEY, bevel=0.010)
        for y, k, h in ((0.700, 0.45, 0.03), (0.725, 0.425, 0.02), (0.885, 0.43, 0.022)):
            m.cube((0, y, 0), (k, h, k), V.OAK, V.UMBER, bevel=0.008)
        for a in range(4):
            m.turned((0.19 * (1 if a in (0, 1) else -1), 0.71, 0.19 * (1 if a in (0, 3) else -1)), [(0.018, 0), (0.021, 0.02), (0.012, 0.05), (0.012, 0.13), (0.020, 0.165)], V.UMBER, V.OAK, 9)
        m.turned((0, 0.896, 0), [(0.148, 0), (0.152, 0.006), (0.148, 0.013), (0.001, 0.013)], V.FIR, V.FELT, 28)
        m.turned((0, 0.905, 0), [(0.004, 0), (0.004, 0.022), (0.001, 0.025)], V.BRASS, V.METAL, 8)
        # Crank on the side.
        m.tube([(0.20, 0.79, 0.05), (0.275, 0.79, 0.05), (0.275, 0.715, 0.05), (0.275, 0.700, 0.05)], 0.0075, V.IRON, sides=8)
        m.tube([(0.275, 0.702, 0.05), (0.33, 0.702, 0.05)], 0.012, V.UMBER, V.OAK, 8)
        # Back bracket, elbow, arm and sound box.
        back = vec(0, 0.98, -0.255)
        m.tube([(0, 0.80, -0.205), (0, 0.86, -0.255), back], 0.017, V.BRASS, sides=9)
        m.turned(back - UP * 0.01, [(0.020, 0), (0.030, 0.012), (0.030, 0.040), (0.022, 0.055)], V.BRASS, V.METAL, 14)
        arm = [back + UP * 0.02, back + vec(0.03, 0.035, 0.08), vec(0.09, 0.985, -0.06), vec(0.105, 0.965, 0.035)]
        m.tube(arm, 0.0125, V.BRASS, sides=9)
        c = vec(0.106, 0.945, 0.055)
        m.turned(c - X * 0.016, [(0.001, 0), (0.030, 0.001), (0.034, 0.006), (0.034, 0.024), (0.029, 0.030), (0.001, 0.031)], V.BRASS, V.METAL, 18, axis=X)
        m.tube([c - UP * 0.028, vec(0.100, 0.912, 0.066)], 0.0022, V.IRON, sides=5)
        # The flower: nine petals, red outside, the colour of butter inside.
        path = [vec(0, 1.03, -0.255), vec(0, 1.13, -0.275), vec(0, 1.24, -0.245), vec(0, 1.335, -0.150), vec(0, 1.390, -0.010), vec(0, 1.415, 0.145), vec(0, 1.425, 0.290)]
        t = np.linspace(0, 1, 13)
        C = np.stack([np.interp(t, np.linspace(0, 1, len(path)), [q[i] for q in path]) for i in range(3)], 1)
        D = np.gradient(C, axis=0)
        A = np.linspace(0, TAU, 73)
        rows = []
        for k, (q, d) in enumerate(zip(C, D)):
            d = unit(d)
            u, w = X, unit(np.cross(d, X))
            rad = 0.019 + 0.33 * t[k] ** 2.7
            wave = 0.085 * t[k] ** 2
            rows.append([q + (u * math.cos(a) + w * math.sin(a)) * rad * (1 + wave * math.cos(9 * a)) + d * (0.045 * t[k] ** 4 * (math.cos(9 * a) - 1.4)) for a in A])
        P = np.array(rows)
        m.sheet(P[:, ::-1], V.PAINT, V.MADDER, 0.0, surf="wood")
        m.sheet(P - 0.0, V.PAINT, V.SAFFRON, 0.0, surf="wood")
        for k in range(9):                       # a gold thread along each fold
            a = int(round((k + 0.5) * 8)) % 72
            m.tube(P[3:, a] * 1.0, 0.0028, V.BRASS, sides=4)
        m.turned(vec(0, 1.0, -0.255), [(0.021, 0), (0.026, 0.01), (0.024, 0.035), (0.020, 0.045)], V.BRASS, V.METAL, 14)
        # Other records leaning against a leg, one sleeve on the floor.
        for k in range(4):
            m.cube((-0.10 - k * 0.016, 0.15, 0.33 + k * 0.012), (0.012, 0.29, 0.29), V.PAPER, (V.CREAM, V.ROSE, V.CELADON, V.OCHRE)[k], x=unit(vec(1, 0.24 + 0.04 * k, 0.2)), y=unit(vec(-0.24 - 0.04 * k, 1, 0)), bevel=0.002, plain=True)


def disque(out):
    """The record: black, a red label, a spot of light so that one sees it turn. Middle at the origin."""
    m = Lieu(1102)
    m.turned((0, 0, 0), [(0.130, 0), (0.132, 0.0015), (0.130, 0.003), (0.047, 0.003), (0.0465, 0.004), (0.001, 0.004)], V.INK, V.PAINT, 40)
    m.disc((0, 0.0048, 0), 0.045, UP, V.PAPER, V.MADDER, 24)
    for a in range(3):
        m.cube((0.026 * math.cos(a * 0.55 - 0.5), 0.0052, 0.026 * math.sin(a * 0.55 - 0.5)), (0.013, 0.0012, 0.005), V.PAPER, V.CREAM, x=vec(-math.sin(a * 0.55 - 0.5), 0, math.cos(a * 0.55 - 0.5)), bevel=0, plain=True)
    for q in (0.066, 0.090, 0.112):              # the grooves catch the light
        m.turned((0, 0.0030, 0), [(q, 0), (q + 0.001, 0.0006), (q + 0.002, 0)], V.SOOT, V.METAL, 32)
    m.finish(out, "disque", 12, False)


BOARD = (22, 6, 0.112, 0.168)                    # columns, rows, step across, step down (metres)


def tableau(m, p, yaw):
    """The board of departures without its letters: iron case, brass hood, chains, the box of the crank.
    p: middle of the letters. The letters themselves are drawn by sites/chemins/tableau.gd."""
    cols, rows, dx, dy = BOARD
    w, h = cols * dx + 0.10, rows * dy + 0.10
    with m.at(p, yaw):
        m.cube((0, 0, -0.085), (w + 0.12, h + 0.12, 0.13), V.PAINT, V.FIR, bevel=0.012, solid=False)
        m.cube((0, 0, -0.022), (w, h, 0.012), V.METAL, V.SOOT, bevel=0.0, plain=True)
        for s in (-1, 1):
            m.beam((-w / 2 - 0.05, s * (h / 2 + 0.02), 0.0), (w / 2 + 0.05, s * (h / 2 + 0.02), 0.0), 0.055, 0.075, V.BRASS, V.METAL, jitter=0, bevel=0.012)
            m.beam((s * (w / 2 + 0.02), -h / 2, 0.0), (s * (w / 2 + 0.02), h / 2, 0.0), 0.075, 0.055, V.BRASS, V.METAL, up=Z, jitter=0, bevel=0.012)
            for e in (-1, 1):
                m.turned((s * (w / 2 + 0.02), e * (h / 2 + 0.02), 0.028), [(0.040, 0), (0.044, 0.012), (0.026, 0.022), (0.001, 0.026)], V.BRASS, V.METAL, 14, axis=Z)
        for r in range(1, rows):                 # rails between the lines
            m.beam((-w / 2, h / 2 - 0.05 - r * dy, -0.006), (w / 2, h / 2 - 0.05 - r * dy, -0.006), 0.012, 0.012, V.IRON, V.METAL, jitter=0, bevel=0)
        # A hood against the rain, two chains to the beam.
        m.turned((-w / 2 - 0.10, h / 2 + 0.045, -0.055), [(0.001, 0), (0.115, 0.0), (0.120, 0.012), (0.115, 0.024)] + [(0.115, w + 0.176), (0.120, w + 0.188), (0.115, w + 0.20), (0.001, w + 0.20)], V.COPPER, V.METAL, 18, axis=X)
        for s in (-1, 1):
            x = s * (w / 2 - 0.22)
            for k in range(5):
                a = np.linspace(0, TAU, 9)
                y = h / 2 + 0.185 + k * 0.052
                if k % 2:
                    m.tube(np.stack([x + 0.018 * np.cos(a), y + 0.033 * np.sin(a), 0 * a - 0.055], 1), 0.006, V.IRON, sides=5)
                else:
                    m.tube(np.stack([0 * a + x, y + 0.033 * np.sin(a), 0.018 * np.cos(a) - 0.055], 1), 0.006, V.IRON, sides=5)


def manivelle(out):
    """The crank of the board: turns about z, handle down. Its axle is at the origin."""
    m = Lieu(1103)
    m.turned((0, 0, -0.03), [(0.026, 0), (0.030, 0.01), (0.030, 0.045), (0.016, 0.055), (0.001, 0.056)], V.BRASS, V.METAL, 14, axis=Z)
    m.beam((0, 0.03, 0), (0, -0.20, 0), 0.034, 0.014, V.IRON, V.METAL, up=Z, jitter=0, bevel=0.004)
    m.turned((0, -0.19, 0.004), [(0.010, 0), (0.010, 0.02), (0.018, 0.024), (0.022, 0.06), (0.019, 0.105), (0.012, 0.116), (0.001, 0.118)], V.UMBER, V.OAK, 12, axis=Z)
    m.finish(out, "manivelle", 12, False)


def boite(m, p, yaw):
    """The iron box the crank turns in: gears behind a pane, a rod up to the board. p: the axle."""
    with m.at(p, yaw):
        m.cube((0, 0.06, -0.12), (0.34, 0.46, 0.17), V.PAINT, V.FIR, bevel=0.012, solid=True)
        m.cube((0, 0.06, -0.034), (0.29, 0.41, 0.012), V.METAL, V.BRASS, bevel=0.004)
        m.turned((0, 0, -0.03), [(0.055, 0), (0.060, 0.004), (0.052, 0.010), (0.001, 0.010)], V.IRON, V.METAL, 18, axis=Z)
        for k, (x, y, r) in enumerate(((-0.075, 0.165, 0.048), (0.038, 0.185, 0.034))):
            m.turned((x, y, -0.030), [(r, 0), (r, 0.006), (r * 0.4, 0.008), (0.001, 0.008)], V.COPPER, V.METAL, 16, axis=Z)
            for i in range(12):
                a = i * TAU / 12 + k * 0.2
                m.cube((x + math.cos(a) * r, y + math.sin(a) * r, -0.026), (0.013, 0.008, 0.007), V.METAL, V.COPPER, x=vec(math.cos(a), math.sin(a), 0), y=vec(-math.sin(a), math.cos(a), 0), bevel=0, plain=True)


def atlas():
    """The letters of the board, cream on black, each cut by its hinge. 10 cells to a row, 48 x 72 pixels."""
    from PIL import Image, ImageDraw, ImageFont
    K, w, h, cols = 4, 48, 72, 10
    rows = math.ceil(len(LETTERS) / cols)
    im = Image.new("L", (cols * w * K, rows * h * K), 0)
    d = ImageDraw.Draw(im)
    face = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 58 * K)       # drawn once into the picture
    small = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", 49 * K)
    for i, c in enumerate(LETTERS):
        x, y = (i % cols + 0.5) * w * K, (i // cols + 0.5) * h * K
        if c in "←↑→↓↗↘↙↖":
            a = {"→": 0, "↘": 45, "↓": 90, "↙": 135, "←": 180, "↖": 225, "↑": 270, "↗": 315}[c]
            u, n = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]), np.array([-math.sin(math.radians(a)), math.cos(math.radians(a))])
            at = lambda p, q: tuple(np.array([x, y]) + (u * p + n * q) * K)
            d.line([at(-17, 0), at(12, 0)], fill=255, width=7 * K)
            d.polygon([at(20, 0), at(2, -14), at(2, 14)], fill=255)
            continue
        f = small if c in "ÉÈÊÎÔÇ" else face
        cap = {"É": "E", "È": "E", "Ê": "E", "Î": "I", "Ô": "O", "Ç": "C"}.get(c, c)
        base = y + 21 * K + (3 * K if cap != c and c != "Ç" else 0)
        d.text((x, base), cap, font=f, fill=255, anchor="ms")
        top, t = base - 36 * K, 5 * K
        if c == "É":
            d.line([(x - 4 * K, top - 4 * K), (x + 7 * K, top - 13 * K)], fill=255, width=t)
        elif c == "È":
            d.line([(x + 4 * K, top - 4 * K), (x - 7 * K, top - 13 * K)], fill=255, width=t)
        elif c in "ÊÎÔ":
            d.line([(x - 9 * K, top - 4 * K), (x, top - 12 * K), (x + 9 * K, top - 4 * K)], fill=255, width=t, joint="curve")
        elif c == "Ç":
            d.line([(x, base), (x + 4 * K, base + 6 * K), (x - 4 * K, base + 11 * K)], fill=255, width=t)
    im = im.resize((cols * w, rows * h), Image.LANCZOS)
    path = GAME / "tex" / "chemins" / "palettes.webp"
    im.convert("RGB").save(path, quality=82, method=6)
    print(path.name, im.size, path.stat().st_size // 1024, "Ko", len(LETTERS), "lettres")


if __name__ == "__main__" and "atlas" in sys.argv:
    atlas()
