"""Les Bassins bleus: public baths of blue faience under an iron vault that lost its glass. The great tank has
become a clear pond with water lilies; under the deck, a boiler room lit through portholes by the water itself.

    python wilds_bassins.py <raw folder> [piece ...]

Frame: the hall runs from the entrance (east, +x) to the great picture of tiles (west).
"""
import sys

import numpy as np
import shapely
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, box as rect

import wilds_craft as cr
from camp_models import BOARDS, CANVAS, CREAM, INDIGO, MADDER, RAW, TIMBER
from ruinlib import ASHLAR, BRICK, FLOOR, PLASTER, RENDER, RUST, TILES, UP, Collapse, _polys, noise, smooth, unit, vec
from ruins_models import IRON, TEAL
from wilds_craft import (AZUR, BAIGNE, BLEU, BRUN, CARREAU, CIEL, CREME, CUIVRE, DORE, EMAIL, FER, GRENAT, GRIS, IVOIRE, LAITON, METAL, MIEL, NOIR, OCRE, OR, OUTREMER, PAPIER,
                         PECHE, PEINT, ROSE, ROUGE, SAUGE, TILE, TURQUOISE, VERT, board, globe, motif, mosaic, quad, striped, teeth, tiles)
from wilds_kit import TAU, Chain, Field, save_raw
from wilds_place import Place, ring

D, W, G = 2.50, 2.28, 5.15             # deck, water, gallery
X, Z = 17.0, 10.0                      # half length and half width of the hall
PX, PZ = 10.0, 4.5                     # half sizes of the tank
COL, SPRING, R = 6.4, 8.6, 6.4         # columns, foot of the vault, its radius
TOP = 8.2                              # head of the outer walls
LOW = 0.16                             # bottom of the deep end
BAYS = np.arange(-14, 15, 4.0)
FRAMES = np.arange(-16, 17, 4.0)

EAST, WEST, SOUTH, NORTH = (vec(0, 0, -1), vec(1, 0, 0)), (vec(0, 0, 1), vec(-1, 0, 0)), (vec(1, 0, 0), vec(0, 0, 1)), (vec(-1, 0, 0), vec(0, 0, -1))   # U, outer normal

WAVE = ["....aa..", "...a..a.", "..a.....", "aa...aaa"]
KEY = ["aaaaaa", "a....a", "a.aa.a", "..a..."]
SCALE = ["aaaaaaaa", "abbbbbba", ".abbbba.", "..abba..", "...aa..."]


def arch(cx, w, y0, spring, n=9, rise=None):
    """Round-headed opening."""
    r = w / 2
    h = r if rise is None else rise
    a = np.linspace(0, np.pi, n)
    return Polygon([(cx - r, y0), (cx + r, y0), *[(cx + r * np.cos(t), spring + h * np.sin(t)) for t in a]]).buffer(0)


def picture():
    """The great picture of the west wall: evening on the water, a heron, reeds. One pixel per tile, 8 times finer while drawn."""
    w, h, s = 84, 62, 8
    im = Image.new("L", (w * s, h * s), OUTREMER)
    d = ImageDraw.Draw(im)
    P = lambda *a: [(x * s, (h - y) * s) for x, y in a]
    disc = lambda x, y, r, c: d.ellipse([(x - r) * s, (h - y - r) * s, (x + r) * s, (h - y + r) * s], fill=c)
    rng = np.random.default_rng(12)
    # Sky: bands of evening, from the sun outwards.
    for r, c in ((60, BLEU), (47, AZUR), (39, CIEL), (32.5, CREME), (27, PECHE), (21.5, MIEL)):
        disc(50, 20, r, c)
    for k in range(18):
        a = np.pi * (k + 0.5) / 18
        q = lambda t, r: (50 + np.cos(t) * r, 20 + np.sin(t) * r)
        d.polygon(P(q(a - 0.035, 18), q(a + 0.035, 18), q(a + 0.05, 30 + 4 * (k % 2)), q(a - 0.05, 30 + 4 * (k % 2))), fill=OCRE)
    disc(50, 20, 15.5, CREME)
    disc(50, 20, 13.5, ROUGE)
    disc(50, 20, 11.5, OCRE)
    disc(50, 20, 8.5, MIEL)
    for _ in range(34):
        x, y = rng.uniform(1, 83), rng.uniform(45, 61)
        if np.hypot(x - 50, y - 20) > 41:
            d.rectangle([int(x) * s, int(h - y) * s, int(x) * s + s - 1, int(h - y) * s + s - 1], fill=MIEL if rng.random() < 0.7 else CREME)
    # Hills, then the water in rolls.
    d.polygon(P((0, 16), (9, 24), (20, 21), (30, 17), (36, 16), (36, 10), (0, 10)), fill=VERT)
    d.polygon(P((62, 14), (70, 21), (78, 19), (84, 23), (84, 10), (62, 10)), fill=VERT)
    x = np.linspace(0, 84, 200)
    for k, (y, c, a, f, ph) in enumerate(((17, CREME, 1.6, 0.30, 0.0), (15.6, AZUR, 1.6, 0.30, 0.0), (12.4, CREME, 1.8, 0.24, 1.7), (11.0, TURQUOISE, 1.8, 0.24, 1.7), (7.4, CREME, 1.6, 0.27, 3.9),
                                          (6.0, BLEU, 1.6, 0.27, 3.9), (2.8, CREME, 1.0, 0.34, 0.8), (1.6, OUTREMER, 1.0, 0.34, 0.8))):
        d.polygon(P(*zip(x, y + a * np.abs(np.sin(x * f * 0.5 + ph)) * 1.6 - 1), (84, 0), (0, 0)), fill=c)
    # The sun lies down on the water.
    for y, half in ((12, 9), (9, 6.5), (5, 8), (3, 4)):
        d.rectangle([(50 - half) * s, (h - y) * s, (50 + half) * s, (h - y + 0.95) * s], fill=MIEL)
    # Heron: one leg in the water, neck folded, looking at the sun.
    d.line(P((19, 4), (19.6, 14), (18.6, 21)), fill=NOIR, width=int(1.1 * s))
    d.line(P((22.5, 13), (20.8, 21)), fill=NOIR, width=int(1.0 * s))
    d.polygon(P((8, 19), (13, 25.5), (19, 28.5), (25, 28), (27.5, 25), (25, 21.5), (19, 20), (13, 20.5)), fill=GRIS)
    d.polygon(P((8, 19), (13, 23.5), (20, 25), (23, 23.5), (18, 21), (12, 20)), fill=BLEU)
    d.line(P((25, 26), (28.5, 30), (27.5, 34), (24.5, 37), (24.5, 41), (28, 43.5)), fill=IVOIRE, width=int(2.7 * s), joint="curve")
    disc(28.4, 43.6, 2.3, IVOIRE)
    d.polygon(P((29.8, 44.8), (40, 42.4), (29.6, 42.2)), fill=OCRE)
    d.polygon(P((29, 45.8), (24, 46.8), (17.5, 45), (24, 44.6)), fill=NOIR)
    d.rectangle([29 * s, (h - 44.6) * s, 30 * s - 1, (h - 43.6) * s - 1], fill=NOIR)
    # Reeds on both sides.
    for x0, y1, lean, c in ((3, 44, 2, SAUGE), (6, 38, -1, VERT), (9.5, 33, 1.5, SAUGE), (75, 40, -2, SAUGE), (78.5, 47, 1.0, VERT), (81.5, 36, -1.5, SAUGE), (71.5, 30, 1.0, VERT)):
        d.line(P((x0, 0), (x0 + lean * 0.4, y1 * 0.6), (x0 + lean, y1)), fill=c, width=int(1.05 * s), joint="curve")
        d.rounded_rectangle([(x0 + lean - 1) * s, (h - y1 - 1) * s, (x0 + lean + 1) * s, (h - y1 + 6) * s], s, fill=BRUN)
        d.polygon(P((x0, 4), (x0 + lean + 5, y1 * 0.62), (x0 + 1.4, 6)), fill=c)
    a = np.asarray(im)[s // 2::s, s // 2::s].astype(int)
    return a[::-1]


def bottom(cols, rows):
    """Floor of the tank: lanes, and two carps that go round each other."""
    s = 8
    im = Image.new("L", (cols * s, rows * s), TURQUOISE)
    d = ImageDraw.Draw(im)
    for k in (1, 2, 3):                                             # lanes
        y = rows * k / 4
        d.rectangle([4 * s, (y - 0.5) * s, (cols - 4) * s, (y + 0.5) * s - 1], fill=OUTREMER)
    d.rectangle([0, 0, cols * s, 2 * s - 1], fill=OUTREMER)
    d.rectangle([0, (rows - 2) * s, cols * s, rows * s], fill=OUTREMER)
    cx, cy, R0 = cols * 0.56, rows / 2, rows * 0.46
    d.ellipse([(cx - R0) * s, (cy - R0) * s, (cx + R0) * s, (cy + R0) * s], fill=OUTREMER)
    d.ellipse([(cx - R0 + 1.6) * s, (cy - R0 + 1.6) * s, (cx + R0 - 1.6) * s, (cy + R0 - 1.6) * s], fill=CREME)
    d.ellipse([(cx - R0 + 3) * s, (cy - R0 + 3) * s, (cx + R0 - 3) * s, (cy + R0 - 3) * s], fill=AZUR)
    for t0, body, spot in ((0.0, OCRE, CREME), (np.pi, CREME, OCRE)):
        r = R0 * 0.52
        a = np.linspace(t0, t0 + 2.35, 40)
        half = np.interp(np.linspace(0, 1, 40), [0, 0.12, 0.35, 0.7, 0.9, 1.0], [0.5, 2.6, 4.3, 2.4, 1.0, 0.8])
        c = np.stack([cx + np.cos(a) * r, cy + np.sin(a) * r], 1)
        n = np.stack([np.cos(a), np.sin(a)], 1)
        out = [tuple(p * s) for p in c + n * half[:, None]] + [tuple(p * s) for p in (c - n * half[:, None])[::-1]]
        # Fins and tail first.
        for i, side, L in ((12, 1, 5.0), (12, -1, 5.0), (24, 1, 3.2), (24, -1, 3.0)):
            t = np.array([-np.sin(a[i]), np.cos(a[i])])
            q = c[i] + n[i] * side * half[i] * 0.7
            d.polygon([tuple((q + v) * s) for v in (-t * 1.6, t * 1.8, n[i] * side * L + t * 3.4)], fill=spot if body == CREME else ROUGE)
        t = np.array([-np.sin(a[-1]), np.cos(a[-1])])
        for side in (-1, 1):
            d.polygon([tuple((c[-1] + v) * s) for v in (n[-1] * 0.7, -n[-1] * 0.7, n[-1] * side * 5.2 + t * 7.0, n[-1] * side * 1.2 + t * 4.0)], fill=body)
        d.polygon(out, fill=body)
        for i, w in ((9, 2.0), (17, 2.7), (26, 1.7)):
            q = (c[i] + n[i] * (0.9 if i % 2 else -0.8)) * s
            d.ellipse([q[0] - w * s, q[1] - w * s, q[0] + w * s, q[1] + w * s], fill=spot if body == CREME else ROUGE)
        q = c[4] + n[4] * 1.1
        d.rectangle([int(q[0]) * s, int(q[1]) * s, int(q[0]) * s + s - 1, int(q[1]) * s + s - 1], fill=NOIR)
    return np.asarray(im)[s // 2::s, s // 2::s].astype(int)[::-1]


def main(folder, only):
    m = Place("bassins", 71)
    rng, g = m.rng, m.on_ground
    look = {"paint": (0.60, 0.55, 0.44), "moss": 1.0}
    F = Collapse(9)
    F.bite((7.2, 8.3, 10.0), (5.2, 6.0, 4.4), 0.22)               # the south-east corner is open to the sky
    F.bite((5.2, 15.6, 2.0), (6.4, 5.4, 6.6), 0.22)
    F.bite((-15.8, 12.8, -7.6), (3.0, 3.0, 2.6), 0.2)
    ok = lambda p, bias=0.0: bool(F(np.asarray(p, float)[None], bias)[0] > 0)
    plate = dict(us=np.arange(-20, 21, 1.7), vs=np.arange(0, 16, 1.5), chips=0.4, bevel=0.03)

    # ================================================================ podium, stairs, boiler room
    with m.piece("socle", **look), m.on("wall"):
        base = -0.5
        # South: arches of the boiler room.
        poly = rect(-X - 0.15, base, X + 0.15, D)
        for i, x in enumerate(BAYS):
            poly = poly.difference(arch(x, 2.6, base, 1.02, 9, 0.98))
        m.plate(poly, vec(0, 0, Z + 0.15), *SOUTH_UV, 0.62, BRICK, BRICK, BRICK, **plate)
        for x in BAYS:                                             # ring of dressed stones round each arch
            for k in range(9):
                a = np.pi * (k + 0.5) / 9
                p = vec(x + np.cos(a) * 1.44, 1.02 + np.sin(a) * 1.10, Z + 0.17)
                m.box(p, (0.30, 0.24, 0.10), ASHLAR, x=unit(vec(np.cos(a), np.sin(a), 0)), y=unit(vec(-np.sin(a), np.cos(a), 0)), wear=0.4)
        m.plate(rect(-X - 0.15, base, X + 0.15, D), vec(0, 0, -Z - 0.15), *NORTH_UV, 0.5, BRICK, BRICK, BRICK, back_face=False, **plate)
        m.plate(rect(-Z - 0.15, base, Z + 0.15, D), vec(X + 0.15, 0, 0), *EAST_UV, 0.5, BRICK, BRICK, BRICK, **plate)
        m.plate(rect(-Z - 0.15, base, Z + 0.15, D), vec(-X - 0.15, 0, 0), *WEST_UV, 0.5, BRICK, BRICK, BRICK, **plate)
        # Plinth and string course, corner stones.
        for (U, N), half, off in ((SOUTH, X, Z), (NORTH, X, Z), (EAST, Z, X), (WEST, Z, X)):
            for y, h, t in ((0.12, 0.62, 0.16), (D - 0.10, 0.22, 0.20)):
                q = -half - 0.3
                while q < half + 0.3:
                    e = min(half + 0.3, q + rng.uniform(0.9, 1.5))
                    c = (q + e) / 2
                    door = y < 1 and N[2] > 0.5 and min(abs(c - x) for x in BAYS) < 1.85
                    if not door and not (N[0] > 0.5 and abs(c) < 3.9 and y < 1):
                        m.box(N * (off + 0.15 + t / 2 - 0.03) + U * c + UP * y, (e - q - 0.02, h, t), ASHLAR, x=U, wear=float(rng.uniform(0.2, 0.6)))
                    q = e
        # Grand stair, its cheeks and its two urns.
        n, run, half = 12, 0.38, 3.5
        for i in range(n):
            x0 = X + 0.15 + (n - 1 - i) * run
            y = D * (i + 1) / n
            z = -half
            while z < half - 0.01:
                e = min(half, z + rng.uniform(1.3, 2.3))
                m.box(vec(x0 + run / 2 + 0.02, y - 0.55 / 2 + rng.uniform(-0.012, 0.004), (z + e) / 2), (run + 0.05, 0.55, e - z - 0.015), ASHLAR, wear=float(rng.uniform(0.3, 0.7)))
                z = e
        L = np.hypot(n * run, D)
        a, b = vec(X + 0.15 + n * run, 0.0, 0), vec(X + 0.15, D, 0)
        d = unit(b - a)
        nn = unit(np.cross(d, vec(0, 0, -1))) * 1.0
        nn = nn * np.sign(nn[1])
        m.collide_box((a + b) / 2 - nn * 0.10, d, nn, np.cross(d, nn), vec(L / 2 + 0.1, 0.10, half))
        m.walk("perron", [a, b])
        for s in (-1, 1):
            m.plate(Polygon([(-X - 0.1 - n * run - 0.5, base), (-X - 0.1, base), (-X - 0.1, D + 0.55), (-X - 0.9, D + 0.55), (-X - 0.1 - n * run - 0.5, 0.75)]) if s < 0 else
                    Polygon([(X + 0.1, base), (X + 0.1 + n * run + 0.5, base), (X + 0.1 + n * run + 0.5, 0.75), (X + 0.9, D + 0.55), (X + 0.1, D + 0.55)]),
                    vec(0, 0, s * (half + 0.55) if s > 0 else -(half + 0.55)), *(SOUTH_UV if s > 0 else NORTH_UV), 0.5, BRICK, BRICK, ASHLAR, **plate)
            m.box(vec(X + 0.55, D + 0.62, s * (half + 0.30)), (1.0, 0.16, 0.66), ASHLAR, wear=0.4)
            m.box(vec(X + 0.15 + n * run + 0.36, 0.60, s * (half + 0.30)), (0.80, 1.0, 0.80), ASHLAR, wear=0.5, solid=True)
    with m.piece("socle"), m.on("craft"):
        for s in (-1, 1):                                          # glazed urns, one of them planted
            o = vec(X + 0.15 + 12 * 0.38 + 0.36, 1.10, s * 3.80)
            m.lathe(o, [(0.16, 0), (0.20, 0.05), (0.12, 0.13), (0.16, 0.20), (0.33, 0.36), (0.39, 0.56), (0.36, 0.72), (0.44, 0.80), (0.42, 0.84), (0.34, 0.78), (0.0, 0.70)], AZUR if s > 0 else OUTREMER, EMAIL, 20)
            m.rod([o + vec(np.cos(t) * 0.40, 0.55, np.sin(t) * 0.40) for t in np.linspace(0, TAU, 19)], 0.016, OR, DORE, 5)
            m.plant("bush", o + UP * 0.75, s=0.55)

    # ---- boiler room: floor, tank wall with portholes, pillars, boiler
    with m.piece("dessous", **look):
        with m.on("wall"):
            m.plate(rect(-X + 0.3, -Z + 0.45, X - 0.3, -PZ - 0.45), vec(0, 0.07, 0), vec(1, 0, 0), vec(0, 0, -1), 0.12, FLOOR, back_face=False, **plate)
            wall = rect(-X + 0.3, -0.1, X - 0.3, D - 0.2)
            holes = [(-8.0, 1.22), (-4.6, 1.22), (-1.2, 1.36), (2.2, 1.80)]
            for x, y in holes:
                wall = wall.difference(shapely.Point(x, y).buffer(0.34, 8))
            m.plate(wall, vec(0, 0, PZ + 0.45), *SOUTH_UV, 0.28, BRICK, BRICK, BRICK, back_face=False, **plate)
            for x in np.arange(-12, 13, 4.0):                      # pillars under the columns and shallow vaults
                m.box(vec(x, D / 2 - 0.2, COL + 0.6), (0.52, D, 0.52), BRICK, wear=0.4, solid=True)
                m.bar(vec(x, D - 0.42, PZ + 0.4), vec(x, D - 0.42, Z - 0.3), 0.22, 0.30, RUST, IRON, wear=0.6)
        with m.on("craft"):
            for x, y in holes:
                c = vec(x, y, PZ + 0.45)
                m.lathe(c - vec(0, 0, 0.05), [(0.33, 0.0), (0.33, 0.10), (0.38, 0.13), (0.45, 0.11), (0.46, 0.05), (0.46, 0.0)], LAITON, METAL, 24, axis=vec(0, 0, 1))
                for k in range(8):
                    a = k * TAU / 8
                    m.lathe(c + vec(np.cos(a) * 0.415, np.sin(a) * 0.415, 0.07), [(0.024, 0), (0.024, 0.03), (0.0, 0.035)], LAITON, METAL, 6, axis=vec(0, 0, 1))
        for x, y in holes:                                         # the glass is made by bassins.gd
            m.lamp(vec(x, y, PZ + 1.3), 3.0, 6.5, (0.36, 0.88, 0.95), "day")
        boiler(m, rng)
    m.plan["portholes"] = [vec(x, y, PZ + 0.44) for x, y in holes]

    # ================================================================ deck and tank
    trap = rect(-14.6, -8.35, -11.3, -6.85)                       # (x, -z) opening above the wooden stair
    deck = rect(-X, -Z, X, Z).difference(rect(-PX, -PZ, PX, PZ))
    crumbled = Polygon([(4.4, -PZ - 0.1), (5.2, -5.6), (6.4, -6.1), (7.6, -5.8), (8.6, -6.3), (9.4, -5.2), (9.0, -PZ - 0.1)])
    with m.piece("bassin", **look):
        with m.on("wall"):
            m.plate(deck.difference(trap), vec(0, D, 0), vec(1, 0, 0), vec(0, 0, -1), 0.24, ASHLAR, PLASTER, **plate)
        # Checked floor of large tiles, a border of waves round the water.
        n = 0
        lay = deck.buffer(-0.02).difference(trap.buffer(0.12)).difference(crumbled)
        s = 0.60
        cells = {CREME: [], AZUR: []}
        for i in range(int(-X / s) - 1, int(X / s) + 1):
            for j in range(int(-Z / s) - 1, int(Z / s) + 1):
                x, y = (i + 0.5) * s, (j + 0.5) * s
                if abs(x) < PX + 0.95 and abs(y) < PZ + 0.95 or not lay.contains(shapely.Point(x, y)):
                    continue
                worn = noise(vec(x * 0.33, 3.0, y * 0.33)[None], 8)[0] + 0.25 * rng.random()
                if worn > 0.62:
                    continue
                cells[CREME if (i + j) % 2 else AZUR].append(rect(i * s + 0.002, j * s + 0.002, (i + 1) * s - 0.002, (j + 1) * s - 0.002))
        for hue, list_ in cells.items():
            for c in list_:
                x0, y0, x1, y1 = c.bounds
                cr.quad(m, vec(x0, D + 0.012, -y0), vec(x1, D + 0.012, -y0), vec(x1, D + 0.012, -y1), vec(x0, D + 0.012, -y1), hue, CARREAU, 0.30 + 0.25 * rng.random(), uv0=((x0 + x1) / 2, y0))
        edge = rect(-PX - 0.95, -PZ - 0.95, PX + 0.95, PZ + 0.95).difference(rect(-PX - 0.35, -PZ - 0.35, PX + 0.35, PZ + 0.35)).difference(crumbled)
        for side in range(4):
            along = PX + 0.95 if side % 2 == 0 else PZ + 0.95
            off = PZ + 0.35 if side % 2 == 0 else PX + 0.35
            U = (vec(1, 0, 0), vec(0, 0, -1), vec(-1, 0, 0), vec(0, 0, 1))[side]
            V = np.cross(UP, U)
            cols = int(2 * along / TILE)
            G0 = motif(WAVE, cols, {"a": OUTREMER, ".": CREME})
            local = shapely.transform(edge, lambda q: np.stack([q[:, 0] * U[0] - q[:, 1] * U[2], q[:, 0] * V[0] - q[:, 1] * V[2]], 1))
            keep = local.intersection(Polygon([(-along, off + 0.6), (along, off + 0.6), (along - 0.6, off), (-along + 0.6, off)]))
            mosaic(m, G0, UP * (D + 0.014), U, V, CARREAU, 0.32, keep, (-along, off))
        with m.on("wall"):                                         # stone lip
            for side in range(4):
                U = (vec(1, 0, 0), vec(0, 0, -1), vec(-1, 0, 0), vec(0, 0, 1))[side]
                V = np.cross(UP, U)
                along, off = (PX + 0.37, PZ + 0.13) if side % 2 == 0 else (PZ - 0.10, PX + 0.13)
                q = -along
                while q < along - 0.05:
                    e = min(along, q + rng.uniform(0.9, 1.4))
                    p = U * (q + e) / 2 + V * off + UP * (D + 0.05)
                    if not crumbled.buffer(0.3).contains(shapely.Point(p[0], -p[2])):
                        m.box(p, (e - q - 0.012, 0.14, 0.50), ASHLAR, x=U, wear=float(rng.uniform(0.3, 0.7)))
                    q = e
        tank(m, rng)
        for p0, p1 in (((-X, -Z), (-PX, Z)), ((PX, -Z), (X, Z)), ((-PX, -Z), (PX, -PZ)), ((-PX, PZ), (PX, Z))):
            pass
    m.pool(rect(-PX, -PZ, PX, PZ), W, "eau")
    with m.piece("bassin"):                                        # wooden stair from the boiler room
        m.flight(vec(-10.9, 0.08, 7.6), vec(-14.4, D, 7.6), 1.1, rails=(False, False), step=0.2)
    with m.piece("bassin"), m.fine():
        m.rail([vec(-14.6, D, 6.80), vec(-11.25, D, 6.80), vec(-11.25, D, 8.40)], 0.95, 1.6, rope=False)

    # ================================================================ walls
    inner = []
    with m.piece("murs", **look), m.on("wall"):
        for (U, N), half, off in ((SOUTH, X, Z), (NORTH, X, Z)):
            poly = rect(-half, D, half, TOP)
            for x in BAYS:
                poly = poly.difference(arch(x, 1.7, G + 0.42, G + 1.75, 9))
            left = m.plate(poly, N * off, U, UP, 0.46, RENDER, PLASTER, BRICK, field=F, **plate)
            inner.append((left, U, N, off))
        poly = rect(-Z, D, Z, TOP).difference(arch(0, 4.4, D - 0.1, D + 2.55, 13))
        for z in (-6.4, 6.4):
            poly = poly.difference(arch(z, 1.6, D + 1.1, D + 2.9, 9))
        left = m.plate(poly, vec(X, 0, 0), *EAST_UV, 0.46, RENDER, PLASTER, BRICK, field=F, **plate)
        inner.append((left, *EAST, X))
        # The west wall climbs into the vault and carries the picture.
        a = np.linspace(0, np.pi, 19)
        gable = shapely.union_all([rect(-Z, D, Z, TOP), Polygon([(np.cos(t) * (R + 0.35), SPRING + np.sin(t) * (R + 0.35)) for t in a]).union(rect(-R - 0.35, TOP - 0.1, R + 0.35, SPRING + 0.05))])
        left = m.plate(gable, vec(-X, 0, 0), *WEST_UV, 0.46, RENDER, PLASTER, BRICK, field=F, **plate)
        inner.append((left, *WEST, X))
        # Pilasters, cornice.
        for (U, N), half, off in ((SOUTH, X, Z), (NORTH, X, Z), (EAST, Z, X), (WEST, Z, X)):
            for q in (np.arange(-16, 17, 4.0) if half == X else (-9.6, -4.1, 4.1, 9.6)):
                y = D
                while y < TOP - 0.1:
                    p = N * (off + 0.07) + U * q + UP * (y + 0.26)
                    if ok(p, -0.2):
                        m.box(p, (0.74 if int(y * 2) % 2 else 0.62, 0.50, 0.20), ASHLAR, x=U, wear=float(rng.uniform(0.2, 0.5)))
                    y += 0.52
            q = -half - 0.25
            while q < half + 0.25:
                e = min(half + 0.25, q + 1.05)
                p = N * (off - 0.10) + U * (q + e) / 2 + UP * (TOP + 0.11)
                if ok(p, -0.3):
                    m.box(p, (e - q - 0.012, 0.24, 0.86), ASHLAR, x=U, wear=float(rng.uniform(0.2, 0.6)))
                    m.box(p - UP * 0.20 + N * 0.12, (e - q - 0.012, 0.16, 0.52), ASHLAR, x=U, wear=float(rng.uniform(0.2, 0.6)))
                q = e
    with m.piece("murs"):
        for left, U, N, off in inner:
            face = N * (off - 0.46 - 0.012)
            half = X if abs(N[2]) > 0.5 else Z
            col = 2 * half
            for p in left:
                q = shapely.transform(p, lambda c: c * [-1, 1])      # seen from inside, u runs the other way
                west = N[0] < -0.5
                if west:
                    frame = Polygon([(np.cos(t) * R, SPRING + np.sin(t) * R) for t in np.linspace(0, np.pi, 25)]).union(rect(-R, D + 1.0, R, SPRING + 0.02))
                    tiles(m, q.intersection(rect(-20, D, 20, D + 0.60)), face, -U, UP, OUTREMER, CARREAU, 0.25)
                    tiles(m, q.intersection(rect(-20, D + 1.0, 20, 20)).difference(frame), face, -U, UP, AZUR, CARREAU, 0.34)
                    art = picture()
                    mosaic(m, art, face, -U, UP, CARREAU, 0.30, q.intersection(frame.buffer(-0.12)), (-art.shape[1] * TILE / 2, D + 1.05))
                    tiles(m, q.intersection(frame.difference(frame.buffer(-0.24))), face, -U, UP, CREME, CARREAU, 0.3, lift=0.006)
                else:
                    tiles(m, q.intersection(rect(-20, D, 20, D + 0.60)), face, -U, UP, OUTREMER, CARREAU, 0.25)
                    tiles(m, q.intersection(rect(-20, D + 1.0, 20, G - 0.05)), face, -U, UP, AZUR, CARREAU, 0.36)
                    tiles(m, q.intersection(rect(-20, G - 0.05, 20, TOP - 0.62)), face, -U, UP, TURQUOISE, CARREAU, 0.40)
                    G1 = motif(SCALE, int(col / TILE), {"a": CREME, "b": OUTREMER, ".": AZUR})
                    mosaic(m, G1, face, -U, UP, CARREAU, 0.34, q, (-half, TOP - 0.62 + 0.0))
                G2 = motif(["bbbbbbbb", *WAVE[:0], *["".join(CR) for CR in WAVE][1:]], int(col / TILE), {"a": CREME, ".": OUTREMER, "b": MIEL})[:3]
                mosaic(m, G2, face, -U, UP, CARREAU, 0.30, q, (-half, D + 0.57))
            # Outside: a frieze under the cornice; the front dressed in blue, the sides up to the knee.
            for p in left:
                out = N * (off + 0.010)
                tiles(m, p.intersection(rect(-20, D, 20, D + 0.60)), out, U, UP, OUTREMER, CARREAU, 0.42)
                if N[0] > 0.5:
                    tiles(m, p.intersection(rect(-20, D + 0.75, 20, TOP - 0.62)), out, U, UP, AZUR, CARREAU, 0.44)
                    for z, w0, spring in ((0.0, 4.4, D + 2.55), (-6.4, 1.6, D + 2.9), (6.4, 1.6, D + 2.9)):
                        ringed = arch(z, w0 + 0.62, D - 0.1, spring, 13).difference(arch(z, w0, D - 0.2, spring, 13))
                        tiles(m, p.intersection(ringed), out, U, UP, CREME, CARREAU, 0.34, lift=0.008)
                band = rect(-20, TOP - 0.62, 20, TOP - 0.02)
                G1 = motif(WAVE, int(2 * half / TILE), {"a": CREME, ".": BLEU})
                mosaic(m, G1, N * (off + 0.012), U, UP, CARREAU, 0.36, p.intersection(band), (-half, TOP - 0.62))
        with m.on("craft"):                                         # glazing bars of the tall windows
            for (U, N), off in ((SOUTH, Z), (NORTH, Z)):
                for x in BAYS:
                    if x == -6 and N[2] > 0 or not ok(N * off + vec(x, G + 1.6, 0), -0.8):
                        continue
                    o = N * (off - 0.22) + vec(x, 0, 0)
                    w, y0, y1 = 0.84, G + 0.42, G + 1.75
                    for u in (-0.42, 0.0, 0.42):
                        m.bar(o + vec(u, y0, 0), o + vec(u, y1 + np.sqrt(max(0, w * w - u * u)), 0), 0.035, 0.05, BLEU, PEINT, up=N, wear=0.6)
                    for y in np.linspace(y0, y1, 4):
                        m.bar(o + vec(-w, y, 0), o + vec(w, y, 0), 0.035, 0.05, BLEU, PEINT, up=N, wear=0.6)
                    m.collide_box(o + UP * (y0 + y1 + 0.6) / 2, vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.85, (y1 - y0) / 2 + 0.4, 0.04))
    heap = None
    with m.piece("eboulis", **look), m.on("wall"):
        heap = m.heap((7.4, 12.4), (5.4, 4.4), 3.3, BRICK, 7, 0.45, 1.25)
        m.heap((6.6, 8.2), (3.6, 2.0), 0.5, BRICK, 11, 0.40, 1.2)
        for k in range(26):
            a, r = rng.uniform(0, TAU), rng.random() ** 0.5
            x, z = 7.4 + np.cos(a) * 5.0 * r, 12.2 + np.sin(a) * 4.0 * r
            s = rng.uniform(0.35, 0.95)
            m.chunk((x, max(float(heap(x, z)), m.ground(x, z)) + s * 0.1, z), (s, s * 0.55, s * 0.7), (BRICK, ASHLAR, BRICK)[k % 3], flat=True, solid=s > 0.6)
        for k in range(16):
            x, z = 6.8 + rng.normal() * 2.4, 8.4 + rng.normal() * 0.7
            s = rng.uniform(0.2, 0.55)
            m.chunk((x, D + s * 0.2, min(z, 9.6)), (s, s * 0.55, s * 0.7), (BRICK, ASHLAR)[k % 2], flat=True)
    # Tiles of the wall fell with it.
    m.walk("éboulis", [vec(7.4, m.ground(7.4, 17.4), 17.4), vec(7.4, float(heap(7.4, 14.5)), 14.5), vec(7.4, float(heap(7.4, 12.6)), 12.6), vec(7.2, D + 0.2, 9.0), vec(7.0, D, 7.2)])

    iron(m, rng, ok, F, look)
    gallery(m, rng, ok)
    cabins(m, rng)
    tower(m, rng)
    entrance(m, rng)
    lilies(m, rng, folder, only)
    chimney(m, rng)
    far(folder)

    # ================================================================ what is found there
    m.vista(vec(-11.4, HIGH, -2.2), "Le plongeoir de fonte", vec(20, 4, 1))
    m.vista(vec(-2.3, RIDGE, 0.0), "La passerelle du vitrier", vec(-400, 30, -100))
    m.relic(vec(-12.9, D + 0.45, -9.2), "Bonnet de bain",
            "Un bonnet de caoutchouc rayé, taille enfant. Dedans, au crayon gras : « Victor, 7 ans. Je saute demain. » Le mot « demain » est barré quatre fois.", 20)
    m.relic(vec(3.9, 0.10, 8.6), "Registre du chauffeur",
            "« Lundi : 22 degrés. Mardi : 22 degrés. Mercredi : 22 degrés, une grenouille. Jeudi : 22 degrés, onze grenouilles. J’ai cessé de compter, et j’ai laissé ouvert. »", -30)
    m.relic(vec(-15.7, G, 8.6), "Règlement des bains",
            "« Il est défendu de courir, de siffler, d’amener son poney. » En dessous, d’une petite écriture : « Et une chèvre ? »", 90)
    m.gather("mushroom", vec(-13.4, 0.08, 5.6), vec(12.6, 0.08, 6.0))
    m.gather("copper", vec(9.4, 0.08, 7.2))
    m.gather("herb", g(-20.5, 6.0), vec(11.8, D, 7.6))
    m.gather("crystal", vec(-9.0, 0.08, 8.6))
    # Ivy: up the south wall to a broken window of the gallery, and on the north side.
    for x, z, s in ((-6.0, Z, 1), (10.0, -Z, -1)):
        N = vec(0, 0, s)
        y0 = m.ground(x, z + s)
        y1 = G + 0.42
        m.climb(vec(x, (y0 + y1) / 2, z + s * 0.36), N, 1.25, (y1 - y0) / 2)
    m.anchor(vec(-12.0, RIDGE, 0), vec(-4.0, RIDGE, 0), vec(-11.4, HIGH + 0.9, -3.9), vec(16.3, SPRING + R, 0), vec(X, TOP + 0.4, 7), vec(X, TOP + 0.4, -7), vec(-8, G + 0.9, -6.7), vec(4, G + 0.9, -6.7), vec(-8, G + 0.9, 6.7),
             vec(-X, TOP + 0.4, 9.0), vec(-1, D + 1.0, Z - 0.1))
    grow(m, rng, heap)
    m.clearing(0, 0, 26, 0.42)
    m.clearing(22, 6, 7, 0.8)
    m.footprint(-X - 0.6, -Z - 0.6, 2 * X + 1.2, 2 * Z + 1.2)
    m.footprint(X, -4.2, 5.4, 8.4)
    m.save(folder, only=only)


SOUTH_UV, NORTH_UV = (vec(1, 0, 0), UP), (vec(-1, 0, 0), UP)
EAST_UV, WEST_UV = (vec(0, 0, -1), UP), (vec(0, 0, 1), UP)
HIGH, RIDGE = 8.75, 15.42


def boiler(m, rng):
    """Copper boiler, its firebox, its pipes and wheels."""
    o = vec(11.9, 1.18, 7.6)
    with m.on("craft"):
        ax = vec(1, 0, 0)
        m.lathe(o - ax * 1.7, [(0.0, -0.22), (0.45, -0.16), (0.74, -0.02), (0.82, 0.10), (0.82, 3.3), (0.74, 3.42), (0.45, 3.56), (0.0, 3.62)], CUIVRE, METAL, 26, axis=ax)
        for x in (-1.5, -0.4, 0.7, 1.55):
            m.lathe(o + ax * x, [(0.83, 0), (0.86, 0.0), (0.86, 0.10), (0.83, 0.10)], LAITON, METAL, 26, axis=ax)
        m.collide_box(o, ax, UP, vec(0, 0, 1), vec(1.85, 0.80, 0.80))
        m.lathe(o - ax * 1.95, [(0.0, 0.0), (0.30, 0.0), (0.33, 0.05), (0.33, 0.12)], FER, METAL, 16, axis=ax)
        m.rod([o + vec(0.4, 0.80, 0), o + vec(0.4, 1.10, 0)], 0.16, CUIVRE, METAL, 14)
        for s, x in ((1, -0.9), (1, 0.1)):                         # dials
            p = o + vec(x, 0.35, -0.82)
            m.lathe(p, [(0.0, 0.05), (0.14, 0.05), (0.15, 0.04), (0.15, 0.0)], LAITON, METAL, 16, axis=vec(0, 0, -1))
            m.lathe(p - vec(0, 0, 0.055), [(0.0, 0.0), (0.12, 0.0)], IVOIRE, EMAIL, 16, axis=vec(0, 0, -1))
            m.bar(p - vec(0.0, 0, 0.06), p + vec(0.06, 0.06, -0.06), 0.012, 0.004, ROUGE, EMAIL, up=vec(0, 0, 1))
        # Pipes along the tank, elbows, wheels.
        for y, r, c in ((0.55, 0.085, CUIVRE), (2.02, 0.06, CUIVRE)):
            z = PZ + 0.62
            m.rod([vec(-15.8, y, z), vec(9.6, y, z), vec(9.95, y, z + 0.15), vec(10.0, y, z + 0.5), vec(10.0, y, 7.2), vec(10.2, y if y > 1 else 0.9, 7.5)], r, c, METAL, 10)
            for x in np.arange(-15, 9.5, 2.1):
                m.lathe(vec(x, y, z), [(r, 0), (r * 1.45, 0.0), (r * 1.45, 0.07), (r, 0.07)], LAITON, METAL, 12, axis=ax)
        for x in (-6.3, 0.5, 6.4):
            p = vec(x, 0.55, PZ + 0.62)
            m.rod([p, p + vec(0, 0.32, 0.12), p + vec(0, 0.36, 0.2)], 0.03, LAITON, METAL, 7)
            q = p + vec(0, 0.36, 0.22)
            m.rod([q + vec(np.cos(t) * 0.17, np.sin(t) * 0.17, 0) for t in np.linspace(0, TAU, 17)], 0.017, ROUGE, METAL, 6)
            for k in range(5):
                a = k * TAU / 5
                m.rod([q, q + vec(np.cos(a) * 0.17, np.sin(a) * 0.17, 0)], 0.010, ROUGE, METAL, 4)
    with m.on("wood"):                                              # the stoker's corner
        m.bar(vec(3.2, 0.50, 9.0), vec(4.7, 0.50, 9.0), 0.36, 0.05, BOARDS, RAW, wear=0.5)
        for x in (3.35, 4.55):
            m.bar(vec(x, 0.05, 9.0), vec(x, 0.48, 9.0), 0.30, 0.05, BOARDS, RAW, up=vec(1, 0, 0), wear=0.5)
    m.thing("lanterne", vec(4.4, 0.53, 9.0), 40)
    m.lamp(vec(4.4, 0.95, 8.8), 0.8, 5.0)
    m.thing("seau", vec(8.9, 0.07, 8.9), 0)
    m.model("buches", vec(14.6, 0.07, 5.9), 90)
    m.thing("tonneau", vec(-15.6, 0.07, 9.0), 10, 0.8)
    m.thing("caisse_b", vec(-1.0, 0.07, 9.0), 14, 0.9)
    m.fire(vec(9.85, 0.55, 7.6), 0.45, 0.42, 0.18) if False else None


def tank(m, rng):
    """Walls, floor and steps of the pool; the sun dances on all of it."""
    cuts = [(-PX, LOW), (-3.0, LOW), (4.0, 1.38), (PX, 1.38)]
    L = sum(np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(cuts[:-1], cuts[1:]))
    cols, rows = int(L / TILE) + 1, int(2 * PZ / TILE)
    art = bottom(cols, rows)
    run = 0.0
    for a, b in zip(cuts[:-1], cuts[1:]):
        U = unit(vec(b[0] - a[0], b[1] - a[1], 0))
        l = np.hypot(b[0] - a[0], b[1] - a[1])
        c0, c1 = int(round(run / TILE)), int(round((run + l) / TILE))
        mosaic(m, art[:, c0:c1], vec(a[0], a[1], PZ), U, vec(0, 0, -1), BAIGNE, 0.12, uv0=(0, 0))
        p = [vec(a[0], a[1], PZ), vec(b[0], b[1], PZ), vec(b[0], b[1], -PZ), vec(a[0], a[1], -PZ)]
        m.collide([[p[0], p[1], p[2]], [p[0], p[2], p[3]]])
        run += l
    side = Polygon([(-PX, LOW), (-3.0, LOW), (4.0, 1.38), (PX, 1.38), (PX, D), (-PX, D)])
    for s in (-1, 1):
        U, q = (vec(1, 0, 0), side) if s < 0 else (vec(-1, 0, 0), shapely.transform(side, lambda c: c * [-1, 1]))
        O = vec(0, 0, s * PZ)
        tiles(m, q.intersection(rect(-20, -1, 20, D - 0.60)), O, U, UP, TURQUOISE, BAIGNE, 0.12)
        mosaic(m, motif(KEY, int(2 * PX / TILE), {"a": CREME, ".": OUTREMER}), O, U, UP, BAIGNE, 0.2, q, (-PX, D - 0.60))
    for x, U, lo in ((-PX, vec(0, 0, -1), LOW), (PX, vec(0, 0, 1), 1.38)):
        tiles(m, rect(-PZ, lo, PZ, D - 0.60), vec(x, 0, 0), U, UP, TURQUOISE, BAIGNE, 0.12)
        mosaic(m, motif(KEY, int(2 * PZ / TILE), {"a": CREME, ".": OUTREMER}), vec(x, 0, 0), U, UP, BAIGNE, 0.2, rect(-PZ, lo, PZ, D), (-PZ, D - 0.60))
    # Walls of the tank, seen by the body only.
    for s in (-1, 1):
        m.collide_box(vec(0, D / 2, s * (PZ + 0.2)), vec(1, 0, 0), UP, vec(0, 0, 1), vec(PX + 0.4, D / 2, 0.2))
        m.collide_box(vec(s * (PX + 0.2), D / 2, 0), vec(0, 0, 1), UP, vec(-1, 0, 0), vec(PZ + 0.4, D / 2, 0.2))
    # Wide steps into the water, on the side of the entrance.
    n = 6
    for i in range(n):
        x1 = PX - i * 0.40
        y = D - (D - 1.38) * (i + 1) / (n + 1)
        half = 3.0
        cr.quad(m, vec(x1 - 0.40, y, half), vec(x1, y, half), vec(x1, y, -half), vec(x1 - 0.40, y, -half), CREME, BAIGNE, 0.1, uv0=(0.2, 0))
        cr.quad(m, vec(x1 - 0.40, 1.3, -half), vec(x1 - 0.40, 1.3, half), vec(x1 - 0.40, y, half), vec(x1 - 0.40, y, -half), OUTREMER, BAIGNE, 0.1)
        for s in (-1, 1):
            a, b = vec(x1 - 0.40, 1.3, s * half), vec(x1, 1.3, s * half)
            q = [a, b, b * [1, 0, 1] + UP * y, a * [1, 0, 1] + UP * y]
            cr.quad(m, *(q if s > 0 else [q[1], q[0], q[3], q[2]]), TURQUOISE, BAIGNE, 0.1)
    a, b = vec(PX - n * 0.40, 1.38, 0), vec(PX + 0.1, D, 0)
    d = unit(b - a)
    y = np.cross(vec(0, 0, 1), d)
    m.collide_box((a + b) / 2 - y * 0.12, d, y, np.cross(d, y), vec(np.linalg.norm(b - a) / 2 + 0.1, 0.10, 3.0))
    m.walk("degrés", [b + vec(0.5, 0, 0), a])
    with m.on("craft"):                                             # brass handrails, a ladder at the deep end
        for s in (-1, 1):
            m.rod([vec(PX + 0.55, D, s * 3.1), vec(PX + 0.50, D + 0.85, s * 3.1), vec(PX + 0.2, D + 0.98, s * 3.1), vec(PX - 1.6, D + 0.25, s * 3.1), vec(PX - 1.9, D - 0.1, s * 3.1), vec(PX - 1.9, 1.38, s * 3.1)], 0.028, LAITON, METAL, 8)
            for z in (s * 3.6 - 0.26, s * 3.6 + 0.26):
                m.rod([vec(-PX + 0.12, LOW + 0.5, z), vec(-PX + 0.12, D + 0.55, z), vec(-PX - 0.05, D + 0.80, z), vec(-PX - 0.45, D + 0.80, z), vec(-PX - 0.55, D + 0.6, z), vec(-PX - 0.55, D, z)], 0.024, LAITON, METAL, 8)
            for y in np.arange(LOW + 0.7, D, 0.3):
                m.rod([vec(-PX + 0.12, y, s * 3.6 - 0.26), vec(-PX + 0.12, y, s * 3.6 + 0.26)], 0.018, LAITON, METAL, 6)
            m.climb(vec(-PX + 0.15, (LOW + D) / 2 + 0.3, s * 3.6), vec(1, 0, 0), 0.6, (D - LOW) / 2 + 0.4, ivy=False)


def glaze(m, rng, ok, F, P, cu, cv, algae=0.35, broken=0.5, bias=0.0):
    """Glazed panel over a grid of points P[u, v] (see wilds_orangerie.py)."""
    P = np.asarray(P, float)
    nu, nv = P.shape[0] - 1, P.shape[1] - 1
    seed = rng.random()
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[0], axis=0), axis=1))])
    run = run / run[-1] * cv
    for i in range(nu):
        for j in range(nv):
            q = np.array([P[i, j], P[i + 1, j], P[i + 1, j + 1], P[i, j + 1]])
            c = q.mean(0)
            edge = float(F(c[None], bias)[0])
            if edge < 0:
                continue
            n = unit(np.cross(q[1] - q[0], q[3] - q[0]))
            gone = np.clip(broken + 0.7 * smooth(2.4, 0.0, edge), 0, 0.97)
            wet = np.clip(algae + 0.18 * noise(c[None] * 0.12, 9)[0] - 0.25 * abs(n[1]), 0.02, 1)
            uv = [[i / nu * cu, run[j]], [(i + 1) / nu * cu, run[j]], [(i + 1) / nu * cu, run[j + 1]], [i / nu * cu, run[j + 1]]]
            for surf in ("lattice", "pane"):
                m.add(q, n, uv, 0, [[0, 1, 2], [0, 2, 3]], seed, int(round(gone * 31)), tan=unit(q[1] - q[0]), surf=surf, occ=wet)


def iron(m, rng, ok, F, look):
    """Columns, arches, ridge walk, what is left of the glass."""
    pol = lambda x, a, r: vec(x, SPRING + np.sin(a) * r, np.cos(a) * r)
    A = np.linspace(0, np.pi, 17)
    with m.piece("fer", **look), m.on("wall"):
        for x in FRAMES:
            for s in (-1, 1):
                if not ok((x, 6.0, s * COL), 1.2):
                    if ok((x, 3.2, s * COL), 2.5):                 # stump of a column
                        m.lathe((x, D, s * COL), [(0.27, 0), (0.27, 0.14), (0.19, 0.3), (0.15, 0.55), (0.13, 0.8), (0.12, 1.5), (0.0, 1.55)], RUST, TEAL, 12)
                        m.collide_box(vec(x, D + 0.8, s * COL), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.16, 0.8, 0.16))
                    continue
                r, L = 0.13, SPRING - D
                m.lathe((x, D, s * COL), [(r * 2.1, 0), (r * 2.1, 0.14), (r * 1.5, 0.3), (r * 1.15, 0.55), (r, 0.8), (r * 0.9, G - D - 0.5), (r * 1.3, G - D - 0.42), (r * 1.3, G - D - 0.2), (r * 0.9, G - D), (r * 0.86, L - 0.75), (r * 1.25, L - 0.7), (r * 1.25, L - 0.62),
                                               (r * 0.95, L - 0.55), (r * 1.7, L - 0.14), (r * 1.9, L - 0.1), (r * 1.9, L)], RUST, TEAL, 12)
                m.collide_box(vec(x, (D + SPRING) / 2, s * COL), vec(1, 0, 0), UP, vec(0, 0, 1), vec(r * 1.3, L / 2, r * 1.3))
                with m.fine(110.0):                                # scrolls towards the vault and the gallery
                    for d, y in ((vec(1, 0, 0), SPRING - 0.1), (vec(-1, 0, 0), SPRING - 0.1), (vec(1, 0, 0), G - 0.3), (vec(-1, 0, 0), G - 0.3), (vec(0, 0, s), G - 0.3)):
                        if abs(x + d[0]) > 16.5:
                            continue
                        p = vec(x, y, s * COL)
                        a = np.linspace(0, np.pi / 2, 7)
                        m.rod([p + d * 0.95 * (1 - np.cos(t)) - UP * 0.95 * (1 - np.sin(t)) for t in a], 0.026, RUST, TEAL, 5)
                        t = np.linspace(0, TAU * 1.35, 12)
                        m.rod([p + d * (0.29 + 0.16 * np.cos(q) * (1 - q / 11)) - UP * (0.29 + 0.16 * np.sin(q) * (1 - q / 11)) for q in t], 0.015, RUST, TEAL, 4)
            # Double arch: outer rib, inner rib, struts between them.
            for a0, a1 in zip(A[:-1], A[1:]):
                p, q = pol(x, a0, R), pol(x, a1, R)
                if not ok((p + q) / 2, 0.9):
                    if ok(p, 0.9) or ok(q, 0.9):
                        e, f = (p, q) if ok(p, 0.9) else (q, p)
                        m.bar(e, e + (f - e) * 0.45 - UP * 0.15, 0.13, 0.20, RUST, TEAL, up=vec(1, 0, 0))
                    continue
                n = unit(vec(0, np.sin((a0 + a1) / 2), np.cos((a0 + a1) / 2)))
                m.bar(p, q, 0.13, 0.20, RUST, TEAL, up=n, caps=False)
                m.bar(pol(x, a0, R - 0.62), pol(x, a1, R - 0.62), 0.09, 0.10, RUST, TEAL, up=n, caps=False)
                with m.fine(120.0):
                    m.rod([pol(x, a0, R), pol(x, (a0 + a1) / 2, R - 0.60), pol(x, a1, R)], 0.020, RUST, TEAL, 4)
        # Longitudinal beams at the springing, purlins, side roofs.
        for x0, x1 in zip(FRAMES[:-1], FRAMES[1:]):
            mid = (x0 + x1) / 2
            for a in (0.0, np.pi):
                if ok(pol(mid, a, R), 0.6):
                    m.bar(pol(x0, a, R), pol(x1, a, R), 0.12, 0.30, RUST, TEAL)
            for a in A[2:-1:2]:
                if ok(pol(mid, a, R), 0.4):
                    m.bar(pol(x0, a, R + 0.02), pol(x1, a, R + 0.02), 0.07, 0.10, RUST, TEAL, up=unit(vec(0, np.sin(a), np.cos(a))))
            for s in (-1, 1):
                for t in (0.0, 0.5):
                    p = lambda x: vec(x, SPRING + 0.05 - (SPRING - TOP - 0.1) * t, s * (COL + (Z - COL) * t))
                    if ok(p(mid), 0.4):
                        m.bar(p(x0), p(x1), 0.07, 0.12, RUST, TEAL)
        for x in FRAMES:
            for s in (-1, 1):
                a, b = vec(x, SPRING, s * COL), vec(x, TOP + 0.22, s * (Z - 0.2))
                if ok((a + b) / 2, 0.4):
                    m.bar(a, b, 0.10, 0.20, RUST, TEAL)
        # Fan over the entrance.
        x = 16.35
        for a0, a1 in zip(A[:-1], A[1:]):
            for r in (R, 4.3, 2.2):
                if ok(pol(x, (a0 + a1) / 2, r), 1.0):
                    m.bar(pol(x, a0, r), pol(x, a1, r), 0.10, 0.16 if r == R else 0.09, RUST, TEAL, up=unit(vec(0, np.sin(a0), np.cos(a0))), caps=False)
        for a in A[1:-1]:
            if ok(pol(x, a, 4.4), 0.8):
                m.bar(pol(x, a, 0.5 if a in A[2:-1:2] else 2.2), pol(x, a, R), 0.07, 0.08, RUST, TEAL, up=vec(1, 0, 0))
        m.bar(vec(x, SPRING, -R), vec(x, SPRING, R), 0.14, 0.30, RUST, TEAL)
        # Walk along the ridge.
        for x0, x1 in zip(np.arange(-16, -2, 2.0), np.arange(-14, 0, 2.0)):
            for s in (-1, 1):
                m.bar(vec(x0, RIDGE - 0.10, s * 0.55), vec(x1, RIDGE - 0.10, s * 0.55), 0.07, 0.12, RUST, TEAL)
                m.rod([vec(x0, RIDGE + 0.95, s * 0.58), vec(x1, RIDGE + 0.95 - (0.25 if x1 > -2.5 else 0), s * 0.58)], 0.020, RUST, TEAL, 5)
                m.rod([vec(x0, RIDGE - 0.1, s * 0.58), vec(x0, RIDGE + 0.95, s * 0.58)], 0.018, RUST, TEAL, 5)
                if not (s < 0 and x0 == -14.0):
                    m.fence(vec(x0, RIDGE, s * 0.60), vec(x1, RIDGE, s * 0.60), 1.0)
            m.bar(vec(x0, RIDGE - 0.12, -0.6), vec(x0, RIDGE - 0.12, 0.6), 0.07, 0.10, RUST, TEAL)
            m.rod([vec(x0, RIDGE - 0.15, 0), vec(x0, SPRING + R, 0)], 0.05, RUST, TEAL, 6)
        m.deck(rect(-16.2, -0.52, -2.0, 0.52), RIDGE, along=90, width=0.23, t=0.045, joists=False, worn=0.05, ragged=0.05)
    m.walk("faîte", [vec(-15.6, RIDGE, 0), vec(-2.5, RIDGE, 0)])
    with m.piece("verre", shadow=False):
        for x0, x1 in zip(FRAMES[:-1], FRAMES[1:]):
            for a0, a1 in zip(A[:-1:2], A[2::2]):
                t = np.linspace(a0, a1, 3)
                whole = 0.10 if x0 < -9 else (0.45 if x0 < -1 else 0.66)
                if rng.random() < whole * 0.9:
                    continue
                P = [[pol(x, a, R + 0.08) for a in t] for x in (x1, x0)]
                glaze(m, rng, ok, F, P, 8, 4, 0.30, whole)
            for s in (-1, 1):
                if rng.random() < 0.3:
                    continue
                P = [[vec(x, SPRING + 0.12, s * COL), vec(x, TOP + 0.34, s * (Z - 0.2))] for x in ((x1, x0) if s > 0 else (x0, x1))]
                P = [q[::-1] for q in P]
                glaze(m, rng, ok, F, P, 8, 5, 0.42, 0.45)
        for a0, a1 in zip(A[:-1:2], A[2::2]):
            for r0, r1 in ((0.5, 2.2), (2.2, 4.3), (4.3, 6.35)):
                t = np.linspace(a0, a1, 3)
                P = [[pol(16.35, a, r) for a in t] for r in (r0, r1)]
                glaze(m, rng, ok, F, P, 3 if r0 > 1 else 2, max(1, int(r1 * 0.9)), 0.30, 0.42)


def gallery(m, rng, ok):
    """Balcony on both sides, tied by a bridge over the entrance."""
    south_w, south_e, north, east = rect(-16.5, 6.75, 0.6, 9.54), rect(12.9, 6.75, 16.5, 9.54), rect(-16.5, -9.54, 16.5, -6.75), rect(13.9, -6.75, 16.5, 6.75)
    with m.piece("galerie"):
        m.deck(north, G, along=90, worn=0.02)
        m.deck(south_w, G, along=90, worn=0.03, ragged=0.25)
        m.deck(east, G, along=0, worn=0.02)
        m.deck(south_e, G, along=90, worn=0.03, ragged=0.2)
        stair = Polygon()
    with m.piece("galerie"), m.on("wall"):
        for x in FRAMES:
            for s in (-1, 1):
                if s > 0 and 0.6 < x < 12.8:
                    continue
                m.bar(vec(x, G - 0.30, s * (COL - 0.1)), vec(x, G - 0.30, s * (Z - 0.45)), 0.12, 0.26, RUST, TEAL)
        for z, x0, x1 in ((-6.72, -16.5, 16.5), (6.72, -16.5, 0.4), (6.72, 13.2, 16.5)):
            m.bar(vec(x0, G - 0.16, z), vec(x1, G - 0.16, z), 0.10, 0.34, RUST, TEAL)
        m.bar(vec(13.85, G - 0.16, -6.7), vec(13.85, G - 0.16, 6.7), 0.10, 0.34, RUST, TEAL)
        runs = [[vec(x, G, -6.72) for x in np.arange(-16.5, 13.8, 2.0)] + [vec(13.85, G, -6.72)] + [vec(13.85, G, z) for z in np.arange(-5, 6, 2.0)] + [vec(13.85, G, 6.72), vec(12.95, G, 6.72), vec(12.95, G, 9.4)],
                [vec(x, G, 6.72) for x in np.arange(-16.5, -0.2, 2.0)] + [vec(0.35, G, 6.72)]]
        for pts in runs:
            for a, b in zip(pts[:-1], pts[1:]):
                if a[0] == -16.5 + 0 and a[2] < 0 and False:
                    continue
                L = np.linalg.norm(b - a)
                d = (b - a) / L
                m.bar(a + UP * 1.0, b + UP * 1.0, 0.065, 0.045, RUST, TEAL)
                m.bar(a + UP * 0.10, b + UP * 0.10, 0.035, 0.035, RUST, TEAL)
                m.rod([a, a + UP * 1.0], 0.028, RUST, TEAL, 6)
                m.fence(a, b, 1.0)
                with m.fine(60.0):
                    k = max(1, int(L / 0.5))
                    for i in range(k):                              # waves of iron
                        if rng.random() < 0.05:
                            continue
                        p, w = a + d * L * i / k, L / k
                        t = np.linspace(0, 1, 9)
                        m.rod([p + d * w * q + UP * (0.55 + 0.38 * np.sin(q * TAU)) for q in t], 0.011, RUST, TEAL, 4)
                        m.rod([p + d * w * q + UP * (0.55 - 0.38 * np.sin(q * TAU)) for q in t], 0.011, RUST, TEAL, 4)
        # Spiral stair in the north-east corner; its head opens on the bridge.
        m.iron_stair((12.4, -5.25), 1.05, D, G, 1.25, RUST, TEAL, start=-1.25 * TAU + 0.35)
    with m.piece("galerie"):
        m.deck(rect(12.9, -6.8, 13.95, -4.2), G, along=0, joists=False, worn=0.0, ragged=0.0)
    # The rail lets one through at the head of the spiral.


def cabins(m, rng):
    """Bathing cabins in two rows under the gallery: striped doors, curtains, forgotten things."""
    pairs = [(BLEU, CREME), (ROUGE, CREME), (VERT, IVOIRE), (OCRE, CREME), (AZUR, IVOIRE)]
    P = 2.0
    H = 2.12
    rows = [(-1, [-15.2 + P * k for k in range(13)]), (1, [-9.6 + P * k for k in range(5)])]
    with m.piece("cabines"):
        for s, xs in rows:
            zf, zb = s * 7.95, s * 9.50
            f = vec(0, 0, -s)
            for i, x in enumerate(xs):
                c1, c2 = pairs[(i + (2 if s > 0 else 0)) % 5]
                kind = ("door", "ajar", "curtain", "door", "open", "door", "curtain", "gone", "door", "ajar", "door", "curtain", "open")[(i * 1 + (3 if s > 0 else 0)) % 13]
                x0, x1 = x - P / 2, x + P / 2
                with m.on("craft"):
                    for xx in ((x0, x1) if i == len(xs) - 1 else (x0,)):
                        m.box(vec(xx, D + H / 2, (zf + zb) / 2), (0.04, H, 1.55), c2, PEINT, wear=0.5, solid=True)
                        m.bar(vec(xx, D, zf), vec(xx, D + H + 0.20, zf), 0.11, 0.11, c1, PEINT, wear=0.5)
                        m.lathe(vec(xx, D + H + 0.20, zf), [(0.07, 0), (0.09, 0.03), (0.05, 0.08), (0.075, 0.14), (0.0, 0.21)], OR, DORE, 10)
                    # Striped jambs, scalloped head, enamel number.
                    for q in (x0 + 0.10, x0 + 0.27, x0 + 0.44, x1 - 0.44, x1 - 0.27, x1 - 0.10):
                        k = int(round((q - x0) / 0.17))
                        m.bar(vec(q, D + 0.02, zf), vec(q, D + H, zf), 0.165, 0.03, (c1, c2)[k % 2], PEINT, up=f, wear=0.35 + 0.3 * rng.random())
                    for a, b in ((x0 + 0.05, x0 + 0.53), (x1 - 0.53, x1 - 0.05)):
                        m.collide_box(vec((a + b) / 2, D + H / 2, zf), vec(1, 0, 0), UP, vec(0, 0, 1), vec((b - a) / 2, H / 2, 0.04))
                    m.bar(vec(x0 + 0.05, D + H + 0.02, zf), vec(x1 - 0.05, D + H + 0.02, zf), 0.07, 0.16, c1, PEINT, wear=0.5)
                    a, b = vec(x0 + 0.06, D + H - 0.05, zf - s * 0.045), vec(x1 - 0.06, D + H - 0.05, zf - s * 0.045)
                    teeth(m, a, b, 9, 0.13, (c1, c2), PEINT, 0.45)
                    m.lathe(vec(x, D + H + 0.02, zf - s * 0.035), [(0.0, 0.025), (0.085, 0.02), (0.10, 0.0)], IVOIRE, EMAIL, 14, axis=f)
                    for q in range(min(5, i % 6 + 1)):               # dots for a number
                        t = q * TAU / 5
                        r = 0.0 if i % 6 == 0 else 0.045
                        m.lathe(vec(x + np.cos(t) * r, D + H + 0.02 + np.sin(t) * r, zf - s * 0.060), [(0.0, 0.006), (0.014, 0.004), (0.014, 0.0)], OUTREMER, EMAIL, 8, axis=f)
                    # Door of four boards between two rails.
                    if kind in ("door", "ajar", "open"):
                        ang = {"door": 0.0, "ajar": 0.62, "open": 1.75}[kind] + 0.0
                        h0 = vec(x0 + 0.55, D + 0.10, zf)
                        d = vec(np.cos(ang), 0, -s * np.sin(ang))
                        nn = np.cross(d, UP)
                        w = P - 1.10
                        for q in range(5):
                            u = (q + 0.5) * w / 5
                            m.bar(h0 + d * u, h0 + d * u + UP * 1.86, w / 5 - 0.008, 0.028, (c2, c1)[q % 2], PEINT, up=nn, wear=0.35 + 0.3 * rng.random())
                        for y in (0.28, 1.55):
                            m.bar(h0 + UP * y - nn * 0.025 * -s, h0 + d * w + UP * y - nn * 0.025 * -s, 0.09, 0.02, c1, PEINT, up=nn, wear=0.5)
                        globe(m, h0 + d * (w - 0.10) + UP * 0.92 + nn * 0.05 * (1 if s < 0 else -1), 0.030, LAITON, 8, 5, 1.0, METAL)
                        m.collide_box(h0 + d * w / 2 + UP * 0.93, d, UP, nn, vec(w / 2, 0.93, 0.025))
                    # Bench and pegs.
                    m.box(vec(x, D + 0.45, zb - s * 0.18), (P - 0.1, 0.05, 0.34), BRUN, PEINT, wear=0.6)
                    for q in (-0.5, 0.0, 0.5):
                        m.rod([vec(x + q, D + 1.62, zb - s * 0.02), vec(x + q, D + 1.62, zb - s * 0.10), vec(x + q, D + 1.68, zb - s * 0.13)], 0.012, LAITON, METAL, 5)
                if kind == "curtain":
                    u = np.linspace(0, 1, 13)
                    v = np.linspace(0, 1, 7)
                    push = 0.12 + 0.55 * rng.random()
                    pts = np.zeros((13, 7, 3))
                    for a in range(13):
                        for b in range(7):
                            uu = u[a] * (1 - push * v[b] ** 0.7 * 0.8)
                            pts[a, b] = vec(x0 + 0.55 + uu * (P - 1.10), D + 2.02 - 1.88 * v[b], zf + 0.05 * np.sin(u[a] * 24) * (0.5 + 0.5 * v[b]))
                    m.sheet(pts, CANVAS, (INDIGO, MADDER)[i % 2], np.broadcast_to(v * 0.35, (13, 7)))
                    with m.on("craft"):
                        m.rod([vec(x0 + 0.5, D + 2.04, zf), vec(x1 - 0.5, D + 2.04, zf)], 0.014, LAITON, METAL, 6)
                if kind in ("open", "gone", "ajar"):                 # a towel left on its peg
                    u, v = np.meshgrid(np.linspace(-0.28, 0.28, 7), np.linspace(0, 1, 6), indexing="ij")
                    pts = np.stack([x + 0.5 + u * (0.35 + 0.65 * v), D + 1.62 - 0.85 * v, np.full_like(u, zb - s * 0.09) - s * 0.04 * np.sin(u * 22) * v], -1)
                    m.sheet(pts, CANVAS, (CREAM, INDIGO)[i % 2], 0.05 * v)
        with m.on("craft"):
            board(m, "dames", vec(-3.2, G - 0.50 + 0.0, -6.62), vec(1, 0, 0), UP, 1.15)
            board(m, "messieurs", vec(-5.6, G - 0.50, 6.62), vec(-1, 0, 0), UP, 1.15)


def tower(m, rng):
    """Diving tower of blue painted iron, with its three boards."""
    x0, x1, z0, z1 = -13.5, -10.3, -3.8, -0.55
    mid = 5.55
    with m.piece("plongeoir"), m.on("wall"):
        posts = [(x, z) for x in (x0 + 0.1, x1 - 0.1) for z in (z0 + 0.1, z1 - 0.1)]
        for x, z in posts:
            m.bar(vec(x, D, z), vec(x, HIGH - 0.05, z), 0.13, 0.13, RUST, TEAL, solid=True, wear=0.5)
        for y0, y1 in ((D + 0.1, mid - 0.3), (mid + 0.2, HIGH - 0.3)):
            for (a, b) in ((0, 1), (2, 3), (0, 2), (1, 3)):
                if y0 < 4 and (a, b) == (0, 1):
                    continue
                p, q = posts[a], posts[b]
                m.rod([vec(p[0], y0, p[1]), vec(q[0], y1, q[1])], 0.022, RUST, TEAL, 5)
                m.rod([vec(q[0], y0, q[1]), vec(p[0], y1, p[1])], 0.022, RUST, TEAL, 5)
        for y in (mid, HIGH):
            for z in (z0 + 0.1, z1 - 0.1):
                m.bar(vec(x0, y - 0.16, z), vec(x1, y - 0.16, z), 0.10, 0.22, RUST, TEAL)
            for x in (x0 + 0.1, x1 - 0.1):
                m.bar(vec(x, y - 0.16, z0), vec(x, y - 0.16, z1), 0.10, 0.22, RUST, TEAL)
        m.iron_stair((-14.65, -2.2), 1.12, D, mid, 1.25, RUST, TEAL, start=-1.25 * TAU)
    with m.piece("plongeoir"):
        m.deck(rect(x0, z0, x1, z1), mid, along=0, width=0.22, worn=0.0, ragged=0.03, joists=False)
        m.deck(rect(x0, z0, x1, z1), HIGH, along=0, width=0.22, worn=0.0, ragged=0.03, joists=False)
        with m.on("craft"):                                         # springboards, their red and cream edge
            for y, x2, z in ((mid, -7.6, -2.2), (HIGH, -8.6, -2.2), (D + 0.62, -8.2, 2.3)):
                a = x1 - 1.6 if y > 3.4 else -11.6
                for k in range(3):
                    zz = z + (k - 1) * 0.235
                    m.bar(vec(a, y + 0.07, zz), vec(x2, y + 0.09, zz), 0.225, 0.055, (CREME, BLEU, CREME)[k], PEINT, wear=0.55)
                m.bar(vec(x2 - 0.03, y + 0.09, z - 0.36), vec(x2 - 0.03, y + 0.09, z + 0.36), 0.08, 0.075, ROUGE, PEINT, wear=0.4)
                m.collide_box(vec((a + x2) / 2, y + 0.05, z), vec(1, 0, 0), UP, vec(0, 0, 1), vec((x2 - a) / 2, 0.05, 0.36))
                m.rod([vec(x2 + (-1.9 if y > 3.4 else -2.1), y + 0.02, z), vec(x1 + 0.0 if y > 3.4 else -10.6, y - 0.75 if y > 3.4 else D, z)], 0.04, FER, METAL, 7)
            for x in (-11.5, -10.7):
                m.box(vec(x, D + 0.32, 2.3), (0.12, 0.64, 0.66), BLEU, PEINT, wear=0.5)
        # Mats of coir on the boards.
    with m.piece("plongeoir"), m.on("wall"):
        def rail(pts):
            for a, b in zip(pts[:-1], pts[1:]):
                for y in (0.5, 1.0):
                    m.rod([a + UP * y, b + UP * y], 0.022, RUST, TEAL, 6)
                m.rod([a, a + UP * 1.0], 0.022, RUST, TEAL, 6)
                m.rod([b, b + UP * 1.0], 0.022, RUST, TEAL, 6)
                m.fence(a, b, 1.0)
        rail([vec(x0 + 0.05, mid, -3.35), vec(x0 + 0.05, mid, z0 + 0.05), vec(x1 - 0.05, mid, z0 + 0.05), vec(x1 - 0.05, mid, -2.65)])
        rail([vec(x1 - 0.05, mid, -1.75), vec(x1 - 0.05, mid, z1 - 0.05), vec(x0 + 0.05, mid, z1 - 0.05), vec(x0 + 0.05, mid, -1.05)])
        rail([vec(x0 + 0.05, HIGH, z1 - 0.05), vec(x0 + 0.05, HIGH, z0 + 0.05), vec(-12.2, HIGH, z0 + 0.05)])
        rail([vec(x1 - 0.75, HIGH, z0 + 0.05), vec(x1 - 0.05, HIGH, z0 + 0.05), vec(x1 - 0.05, HIGH, -2.65)])
        rail([vec(x1 - 0.05, HIGH, -1.75), vec(x1 - 0.05, HIGH, z1 - 0.05), vec(-12.0, HIGH, z1 - 0.05)])
        m.ladder_iron(vec(-11.65, mid, z0 - 0.12), HIGH, vec(0, 0, -1), 0.5, RUST, TEAL)
    with m.piece("plongeoir"):                                      # landing to reach that ladder
        m.deck(rect(-12.9, z0 - 1.05, -10.5, z0 + 0.05), mid, along=0, width=0.2, worn=0.0, ragged=0.03, joists=False)
        with m.on("wall"):
            for x in (-12.8, -10.6):
                m.rod([vec(x, mid - 0.1, z0 - 0.95), vec(x, mid - 1.1, z0 + 0.1)], 0.03, RUST, TEAL, 5)
            for a, b in ((vec(-12.9, mid, z0), vec(-12.9, mid, z0 - 1.0)), (vec(-12.9, mid, z0 - 1.0), vec(-10.5, mid, z0 - 1.0)), (vec(-10.5, mid, z0 - 1.0), vec(-10.5, mid, z0))):
                for y in (0.5, 1.0):
                    m.rod([a + UP * y, b + UP * y], 0.022, RUST, TEAL, 6)
                m.rod([a, a + UP], 0.022, RUST, TEAL, 6)
                m.fence(a, b, 1.0)
            m.ladder_iron(vec(-13.0, HIGH, -0.72), RIDGE, vec(0, 0, -1), 0.46, RUST, TEAL)


def entrance(m, rng):
    """Sign over the cornice, ticket desk, hooks for lanterns."""
    with m.piece("entree"), m.on("craft"):
        y = TOP + 0.95
        board(m, "bains", vec(X + 0.32, y, 0), vec(0, 0, -1), UP, 5.2, 0.08)
        for z in (-2.3, -0.8, 0.8, 2.3):
            m.rod([vec(X + 0.24, TOP + 0.2, z), vec(X + 0.24, y + 0.75, z)], 0.035, FER, METAL, 6)
            m.rod([vec(X + 0.24, y + 0.3, z), vec(X - 0.5, TOP + 0.25, z)], 0.022, FER, METAL, 5)
        t = np.linspace(-1, 1, 15)
        m.rod([vec(X + 0.30, y + 0.55 + 0.42 * (1 - q * q), -q * 2.65) for q in t], 0.04, OR, DORE, 6)
        for q in np.linspace(-0.85, 0.85, 9):
            globe(m, vec(X + 0.34, y + 0.66 + 0.42 * (1 - q * q), -q * 2.65), 0.085, MIEL, 8, 6, own=0.4 + 0.6 * rng.random())
        # Ticket desk on the south side of the hall, half buried in leaves.
        o = vec(14.4, D, 3.3)
        for k in range(8):
            z = 2.1 + k * 0.30
            m.bar(vec(13.4, D + 0.03, z), vec(13.4, D + 1.02, z), 0.29, 0.03, (BLEU, CREME)[k % 2], PEINT, up=vec(1, 0, 0), wear=0.4 + 0.2 * rng.random())
        m.box(vec(13.55, D + 1.06, 3.15), (0.62, 0.06, 2.6), BRUN, PEINT, wear=0.55)
        m.collide_box(vec(13.55, D + 0.54, 3.15), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.30, 0.54, 1.3))
        m.lathe(vec(13.5, D + 1.09, 2.4), [(0.09, 0.0), (0.10, 0.02), (0.085, 0.06), (0.03, 0.09), (0.0, 0.10)], LAITON, METAL, 14)      # bell
        for k in range(5):                                          # rolled towels
            for j in range(5 - k if k < 3 else 0):
                m.lathe(vec(13.35, D + 1.17 + k * 0.13, 3.35 + (j + k / 2) * 0.155), [(0.0, 0.0), (0.075, 0.0), (0.078, 0.36), (0.0, 0.36)], (CREME, CIEL, IVOIRE)[(j + k) % 3], PEINT, 12, axis=vec(1, 0, 0))
        # Lanterns of blown glass: on the columns and the sides of the stair.
        for x in (-12.0, -4.0, 4.0, 12.0):
            for s in (-1, 1):
                if s > 0 and x > 0:
                    continue
                p = vec(x, D + 1.95, s * (COL - 0.12))
                e = p + vec(0, 0.22, -s * 0.48)
                m.rod([p, p + vec(0, 0.30, -s * 0.20), e], 0.016, LAITON, METAL, 6)
                globe(m, e - UP * 0.24, 0.15, MIEL if x % 8 else CIEL, 12, 8, 1.15, own=0.5 + 0.4 * rng.random())
                m.lathe(e - UP * 0.10, [(0.10, 0.0), (0.09, 0.05), (0.03, 0.10), (0.0, 0.11)], LAITON, METAL, 10)
                m.lamp(e - UP * 0.24, 0.9, 6.5)
    m.lamp(vec(X + 0.9, TOP + 1.3, 0), 1.2, 8.0)
    for z in (-3.4, 3.4):                                          # what the water sends back on the picture
        m.lamp(vec(-X + 4.6, 7.6, z), 2.2, 11.0, (1.0, 0.95, 0.82), "day")
    m.thing("chaise", vec(14.6, D, 3.6), 250, 0.7)
    m.thing("banc", vec(16.0, D, -5.2), 90, 0.9)
    m.thing("panier", vec(13.9, D, 5.3), 30)


CHIMNEY = (-20.6, 7.4)
E3 = vec(1, 0, 0)


def chimney(m, rng):
    """The boiler had to breathe: a brick stack, storks on top, an iron ladder for the sweep."""
    x, z = CHIMNEY
    g = m.ground(x, z)
    o = vec(x, 0, z)
    with m.piece("cheminee", paint=(0.60, 0.52, 0.42), moss=0.8), m.on("wall"):
        m.box(vec(x, 1.1, z), (3.3, 2.9, 3.3), BRICK, wear=0.5, solid=True)
        m.box(vec(x, 2.65, z), (3.6, 0.28, 3.6), ASHLAR, wear=0.4, solid=True)
        m.lathe(o + UP * 2.75, [(1.36, 0.0), (1.36, 0.5), (1.22, 0.62), (0.86, 18.2), (0.98, 18.35), (0.98, 18.6), (1.12, 18.8), (1.12, 19.5), (0.98, 19.65), (0.92, 19.9), (0.60, 19.9), (0.60, 19.0)], BRICK, 0, 26)
        for k in range(6):                                           # hoops
            y = 5.5 + k * 2.7
            r = 1.22 - 0.36 * (y - 3.3) / 17.6
            m.lathe(o + UP * y, [(r + 0.01, 0.0), (r + 0.045, 0.0), (r + 0.045, 0.10), (r + 0.01, 0.10)], RUST, IRON, 26)
        for y0, y1, r in ((2.8, 8, 1.22), (8, 14, 1.10), (14, 22.6, 0.98)):
            for a in (0, TAU / 8):
                m.collide_box(o + UP * (y0 + y1) / 2, vec(np.cos(a), 0, np.sin(a)), UP, vec(-np.sin(a), 0, np.cos(a)), vec(r * 0.92, (y1 - y0) / 2, r * 0.42))
                m.collide_box(o + UP * (y0 + y1) / 2, vec(np.cos(a), 0, np.sin(a)), UP, vec(-np.sin(a), 0, np.cos(a)), vec(r * 0.42, (y1 - y0) / 2, r * 0.92))
        # Flue from the boiler room.
        m.box(vec(-18.4, 1.7, 7.4), (2.6, 1.7, 1.7), BRICK, wear=0.6, solid=True)
        m.ladder_iron(vec(x - 1.98, m.ground(x - 1.98, z) + 0.1, z), 19.3, -E3)
        for k in range(6):
            y = 4.4 + 2.7 * k
            m.rod([vec(x - 1.0, y, z + 0.2), vec(x - 1.98, y, z + 0.2)], 0.022, RUST, IRON, 5)
            m.rod([vec(x - 1.0, y, z - 0.2), vec(x - 1.98, y, z - 0.2)], 0.022, RUST, IRON, 5)
    with m.piece("cheminee"):
        # Gallery of the sweep, a little below the crown.
        poly = ring(x, z, 2.55, 20).difference(ring(x, z, 0.98, 20)).difference(rect(x - 2.7, z - 0.42, x - 1.55, z + 0.42))
        m.deck(poly, 19.3, along=90, width=0.21, worn=0.0, ragged=0.0, joists=False)
        with m.on("wall"):
            for k in range(8):
                t = TAU * (k + 0.5) / 8
                d = vec(np.cos(t), 0, np.sin(t))
                m.rod([o + d * 0.95 + UP * 18.3, o + d * 2.48 + UP * 19.2], 0.03, RUST, IRON, 5)
                m.rod([o + d * 2.48 + UP * 19.2, o + d * 2.48 + UP * 20.25], 0.025, RUST, IRON, 5)
            for y in (19.75, 20.25):
                t = np.linspace(np.pi + 0.24, np.pi * 3 - 0.24, 29)
                m.rod([o + vec(np.cos(q), 0, np.sin(q)) * 2.48 + UP * y for q in t], 0.022, RUST, IRON, 5)
        for q0, q1 in zip(np.linspace(np.pi + 0.24, np.pi * 3 - 0.24, 11)[:-1], np.linspace(np.pi + 0.24, np.pi * 3 - 0.24, 11)[1:]):
            m.fence(o + vec(np.cos(q0), 0, np.sin(q0)) * 2.48 + UP * 19.3, o + vec(np.cos(q1), 0, np.sin(q1)) * 2.48 + UP * 19.3, 0.95)
        with m.on("wood"):                                           # nest
            for k in range(150):
                a, h = rng.uniform(0, TAU), rng.uniform(0, 0.62)
                r = 0.95 + 0.35 * h + rng.normal() * 0.06
                d = vec(np.cos(a), 0, np.sin(a))
                s = unit(np.cross(UP, d) + d * rng.normal() * 0.35 + UP * rng.normal() * 0.18) * rng.uniform(0.35, 0.65)
                p = o + UP * (22.65 + h) + d * r
                m.rod([p - s, p + s], 0.014, TIMBER, RAW, 3)
        with m.on("craft"):
            for s, turn in ((-1, 0.5), (1, 2.4)):                    # two storks cut in sheet iron: a weather joke of the last boilerman
                c = o + UP * 23.1 + vec(0.35 * s, 0, 0.15 * s)
                u = vec(np.cos(turn), 0, np.sin(turn))
                body = Polygon([(-0.55, 0.62), (-0.30, 0.86), (0.05, 0.92), (0.22, 1.10), (0.26, 1.42), (0.40, 1.52), (0.92, 1.40), (0.42, 1.40), (0.38, 1.10), (0.24, 0.78), (0.0, 0.62), (-0.03, 0.0), (-0.08, 0.0), (-0.07, 0.60)])
                for f in (1, -1):
                    tiles(m, body if f > 0 else shapely.transform(body, lambda q: q * [-1, 1]), c, u * f, UP, CREME, METAL if False else PEINT, 0.42, 4.0, lift=0.006)
                    wing = Polygon([(-0.55, 0.62), (-0.30, 0.80), (0.02, 0.76), (-0.05, 0.64)])
                    tiles(m, wing if f > 0 else shapely.transform(wing, lambda q: q * [-1, 1]), c, u * f, UP, NOIR, PEINT, 0.4, 4.0, lift=0.010)
                    beak = Polygon([(0.42, 1.40), (0.40, 1.50), (0.92, 1.40)])
                    tiles(m, beak if f > 0 else shapely.transform(beak, lambda q: q * [-1, 1]), c, u * f, UP, ROUGE, PEINT, 0.4, 4.0, lift=0.010)
    m.vista(vec(x + 1.7, 19.3, z + 0.3), "La galerie du ramoneur", vec(300, 0, 100))
    m.anchor(o + UP * 19.5 + vec(2.4, 0, 0), o + UP * 11 + vec(1.2, 0, 0))
    m.plant("carpet", o + vec(0, 5.5, 1.22), n=vec(0, 0, 1), w=1.7, h=5.5)
    m.footprint(x - 1.7, z - 1.7, 3.4, 3.4)


def lilies(m, rng, folder, only):
    """Water lilies in three drawings, and one frog."""
    if not only or "nenuphar" in only:
        for i in range(3):
            q = Place("bassins", 40 + i)
            r2 = np.random.default_rng(80 + i)
            if True:
                spots = []
                for k in range((9, 6, 7)[i]):
                    for _ in range(60):
                        a, d = r2.uniform(0, TAU), 1.05 * np.sqrt(r2.random())
                        r = r2.uniform(0.17, 0.34)
                        c = np.array([np.cos(a) * d, np.sin(a) * d])
                        if all(np.hypot(*(c - p)) > (r + s) * 0.93 for p, s in spots):
                            spots.append((c, r))
                            break
                pos, nrm, uv, col, tri = [], [], [], [], []

                def patch(P, N, T, C):
                    """Grid of points [u, v]."""
                    nu, nv = P.shape[:2]
                    at = sum(len(x) for x in pos)
                    k = (np.arange(nu - 1)[:, None] * nv + np.arange(nv - 1)[None]).ravel()
                    t = np.concatenate([np.stack([k, k + nv, k + nv + 1], 1), np.stack([k, k + nv + 1, k + 1], 1)])
                    f = P.reshape(-1, 3)
                    if (np.cross(f[t[:, 1]] - f[t[:, 0]], f[t[:, 2]] - f[t[:, 0]]) * N.reshape(-1, 3)[t[:, 0]]).sum() < 0:
                        t = t[:, ::-1]
                    pos.append(f), nrm.append(N.reshape(-1, 3)), uv.append(T.reshape(-1, 2)), col.append(C.reshape(-1, 4)), tri.append(t + at)

                greens = np.array([[0.055, 0.150, 0.030], [0.085, 0.185, 0.035], [0.120, 0.190, 0.040], [0.070, 0.130, 0.040], [0.170, 0.110, 0.040]])
                for (c, r) in spots:
                    cut, n = r2.uniform(0, TAU), 25
                    t = cut + 0.13 + np.linspace(0, TAU - 0.26, n)
                    rr = np.array([0.02, 0.35, 0.72, 0.94, 1.0])
                    lift = r2.uniform(0.006, 0.030) if r2.random() < 0.4 else 0.004
                    y = 0.004 + np.array([0.0, 0.003, 0.004, 0.004 + lift * 0.45, 0.004 + lift])
                    ripple = 1 + 0.025 * np.sin(t * 5 + cut)
                    P = np.stack([c[0] + np.cos(t)[:, None] * rr * r * ripple[:, None], np.broadcast_to(y, (n, 5)) + 0.006 * np.sin(t * 3 + cut)[:, None] * rr ** 2, c[1] + np.sin(t)[:, None] * rr * r * ripple[:, None]], -1)
                    slope = np.array([0, 0, 0, lift * 6, lift * 14])
                    N = unit(np.stack([-np.cos(t)[:, None] * slope, np.ones((n, 5)), -np.sin(t)[:, None] * slope], -1))
                    T = np.stack([np.broadcast_to(np.linspace(0, 1, n)[:, None], (n, 5)), np.broadcast_to(rr, (n, 5))], -1)
                    base = greens[int(r2.choice(5, p=(0.3, 0.3, 0.2, 0.13, 0.07)))]
                    C = np.concatenate([base[None] * (1.25 - 0.35 * rr[:, None]) * (1 + np.array([0.8, 0.0, 0.0]) * (rr[:, None] > 0.95)), np.zeros((5, 1))], 1)
                    patch(P, N, T, np.broadcast_to(C, (n, 5, 4)))
                for f in range((2, 1, 2)[i]):                       # flowers: four crowns of petals hollow like spoons
                    a = r2.uniform(0, TAU)
                    c = vec(np.cos(a) * 0.62, 0.035, np.sin(a) * 0.62)
                    root, tip = (([0.86, 0.84, 0.70], [0.92, 0.90, 0.84]), ([0.86, 0.70, 0.60], [0.80, 0.32, 0.40]), ([0.90, 0.80, 0.50], [0.90, 0.84, 0.66]))[(i + f) % 3]
                    big = r2.uniform(0.85, 1.15)
                    for row, (nb, L, tilt, w) in enumerate(((9, 0.150, 0.22, 0.062), (9, 0.140, 0.62, 0.058), (7, 0.115, 0.98, 0.048), (5, 0.085, 1.25, 0.036))):
                        for k in range(nb):
                            b = (k + 0.5 * row + r2.uniform(-0.12, 0.12)) * TAU / nb
                            o = vec(np.cos(b), 0, np.sin(b))
                            side = np.cross(UP, o)
                            v = np.linspace(0, 1, 6)
                            lean = tilt + 0.50 * v + r2.uniform(-0.06, 0.06)
                            step = np.stack([np.cos(lean), np.sin(lean)], 1) * L * big / 5
                            mid = np.concatenate([[[0.012, 0.0]], np.cumsum(step[1:], 0) + [0.012, 0.0]])
                            wide = w * big * np.sin(np.pi * np.clip(v * 0.90 + 0.10, 0, 1) ** 0.85) ** 0.8 * (1 - 0.12 * v)
                            wide[-1] = 0.002
                            u = np.array([-1.0, 0.0, 1.0])
                            up = np.stack([-np.sin(lean), np.cos(lean)], 1)
                            P = c + (o * mid[:, :1] + UP * mid[:, 1:])[None] + side * (u[:, None] * wide * 0.5)[..., None] + ((o * up[:, :1] + UP * up[:, 1:])[None] * (np.abs(u)[:, None] * wide * 0.28)[..., None])
                            N = unit((o * up[:, :1] + UP * up[:, 1:])[None] - side * u[:, None, None] * 0.45)
                            C = np.concatenate([np.array(root) * (1 - v[:, None]) + np.array(tip) * v[:, None], np.ones((6, 1))], 1)
                            patch(P, N, np.zeros((3, 6, 2)), np.broadcast_to(C, (3, 6, 4)))
                    for k in range(16):                              # gold heart
                        b, h = k * 2.4, 0.030 + 0.010 * r2.random()
                        o = vec(np.cos(b), 0, np.sin(b)) * 0.020 * np.sqrt((k + 1) / 16)
                        s = np.cross(UP, unit(o)) * 0.0035
                        P = np.array([[c + o * 0.6 - s, c + o * 0.6 + s], [c + o * 1.15 - s + UP * h, c + o * 1.15 + s + UP * h]])
                        patch(P, np.broadcast_to(unit(o), (2, 2, 3)), np.zeros((2, 2, 2)), np.broadcast_to(np.array([0.85, 0.46, 0.05, 1.0]), (2, 2, 4)))
            pos, nrm, uv, col, tri = map(np.concatenate, (pos, nrm, uv, col, tri))
            tan = unit(np.cross(nrm, vec(0.31, 0.2, 0.93)))
            save_raw(folder, f"bassins_nenuphar{i}", {"nymphea": {"pos": pos, "nrm": nrm, "tan": tan, "uv": uv, "col": col, "tri": tri}}, lod_over=10 ** 9)
        frog(folder)
    # Rafts of them: along the walls, away from the boards and the steps.
    leaves = []
    for _ in range(900):
        x, z = rng.uniform(-PX + 0.7, PX - 0.7), rng.uniform(-PZ + 0.7, PZ - 0.7)
        if x < -5.6 and z < -0.6 or x > 6.9 and abs(z) < 3.4 or abs(z) < 0.9 and x < 5:
            continue
        near_wall = min(PZ - abs(z), PX - abs(x))
        if rng.random() > np.exp(-near_wall / 1.6) + 0.12 or noise(vec(x * 0.35, 0, z * 0.35)[None], 21)[0] < -0.22:
            continue
        if all(np.hypot(x - a, z - b) > 1.35 for a, b in leaves):
            leaves.append((x, z))
    for i, (x, z) in enumerate(leaves):
        m.copy(f"bassins_nenuphar{i % 3}", vec(x, W + 0.012, z), float(rng.uniform(0, 360)), float(rng.uniform(0.85, 1.25)), 70.0)
    m.plan["pads"] = [vec(x, W, z) for x, z in leaves]
    print("nénuphars", len(leaves))


def frog(folder, h=0.0045):
    """Tree frog sitting, 11 cm, looking towards +x."""
    parts = []

    def limb(pts, colour, blend=0.012):
        q = np.asarray(pts, float)
        parts.append((Chain(q[:, :3], q[:, 3], blend=blend), colour))
    limb([(-0.045, 0.022, 0, .020), (-0.015, 0.034, 0, .029), (0.018, 0.046, 0, .027), (0.046, 0.052, 0, .021), (0.060, 0.050, 0, .013)], VERT)
    limb([(-0.03, 0.016, 0, .018), (0.03, 0.028, 0, .020)], CREME, 0.006)
    for s in (-1, 1):
        limb([(0.040, 0.066, .016 * s, .0085), (0.043, 0.068, .017 * s, .0085)], SAUGE, 0.004)
        limb([(0.047, 0.069, .021 * s, .0052), (0.0475, 0.069, .0215 * s, .0052)], NOIR, 0.001)
        limb([(-0.035, 0.024, .020 * s, .014), (-0.005, 0.030, .046 * s, .011), (-0.040, 0.012, .048 * s, .008), (-0.010, 0.006, .058 * s, .006), (0.012, 0.004, .066 * s, .0045)], VERT, 0.006)
        limb([(0.028, 0.034, .020 * s, .009), (0.030, 0.018, .036 * s, .0065), (0.042, 0.005, .038 * s, .0048), (0.056, 0.004, .044 * s, .004)], VERT, 0.005)
    f = Field((-0.09, -0.01, -0.09), (0.09, 0.10, 0.09), h)
    for c, _ in parts:
        f.chain(c)
    v, n, t = f.surface()
    from wilds_kit import nearest_limb
    lim = nearest_limb(v, [c for c, _ in parts])[0]
    colour = np.array([p[1] for p in parts])[lim]
    main = colour[t[:, 0]]
    key = np.stack([t.ravel(), np.repeat(main, 3)], 1)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    src = uniq[:, 0]
    g = {"pos": v[src], "nrm": n[src], "tan": unit(np.cross(UP, n[src]) + 1e-6), "uv": v[src][:, [0, 2]] * 6,
         "col": np.stack([(uniq[:, 1] * 8 + 4) / 255, np.full(len(src), 0.95), np.full(len(src), 0.05), np.full(len(src), (EMAIL * 8 + 4) / 255)], 1), "tri": inv.reshape(-1, 3)}
    save_raw(folder, "bassins_grenouille", {"craft": g}, lod_over=800, keep=2200)


def grow(m, rng, heap):
    g = m.on_ground
    # Hanging plants from the gallery and the ribs; ivy over the fallen corner.
    for x in np.arange(-15, 14, 2.6):
        if rng.random() < 0.62:
            m.plant("curtain", vec(x, G - 0.05, -6.62), n=vec(0, 0, 1), w=1.7, l=float(rng.uniform(0.6, 1.7)))
    for x in np.arange(-15.5, 0, 3.1):
        m.plant("curtain", vec(x, G - 0.05, 6.62), n=vec(0, 0, -1), w=1.8, l=float(rng.uniform(0.7, 1.9)))
    for z in (-4.5, -1.4, 2.2, 5.0):
        m.plant("curtain", vec(13.78, G - 0.05, z), n=vec(-1, 0, 0), w=1.6, l=float(rng.uniform(0.5, 1.1)))
    for x, a, l in ((-12, 0.9, 2.6), (-8, 2.2, 3.4), (-4, 1.2, 3.0), (-4, 2.6, 2.4), (0, 2.75, 2.6), (12, 0.6, 2.2), (12, 2.4, 3.2), (16.3, 1.9, 2.0), (8, 2.9, 2.0), (-12, 2.0, 2.0)):
        p = vec(x, SPRING + np.sin(a) * (R - 0.6), np.cos(a) * (R - 0.6))
        for k in range(4):
            m.plant("strand", p + vec(rng.normal() * 0.15, 0, rng.normal() * 0.5), l=float(l * rng.uniform(0.5, 1.2)), n=vec(0, 0, 1))
    for x, z, w, h, n in ((14.0, Z + 0.02, 2.6, 5.0, (0, 0, 1)), (1.5, Z + 0.17, 2.4, 3.4, (0, 0, 1)), (-14.5, Z + 0.02, 2.2, 4.4, (0, 0, 1)), (-13.0, -Z - 0.02, 3.4, 6.0, (0, 0, -1)), (-2.0, -Z - 0.02, 3.0, 5.0, (0, 0, -1)),
                          (X + 0.02, 7.2, 3.2, 5.6, (1, 0, 0)), (X + 0.02, -8.0, 2.4, 4.6, (1, 0, 0)), (-X - 0.02, 3.0, 4.0, 8.0, (-1, 0, 0)), (-X - 0.02, -5.0, 3.4, 6.0, (-1, 0, 0))):
        m.plant("carpet", vec(x, m.ground(x, z) + h / 2 + 0.2, z), n=vec(*n), w=w, h=h)
    m.plant("carpet", vec(-16.45, 5.2, 7.6), n=vec(1, 0, 0), w=2.6, h=5.0)
    # The crumbled corner of the deck: iris, ferns, a young tree.
    for x, z, name, s in ((5.2, 5.1, "iris", 1.0), (6.3, 5.4, "iris", 1.2), (7.2, 5.2, "cattail", 1.0), (8.1, 5.6, "iris", 1.1), (6.8, 6.4, "fern", 1.2), (8.9, 5.0, "cattail", 0.9), (5.8, 6.2, "fern", 1.0), (7.9, 6.8, "hogweed", 1.0), (9.3, 7.6, "fern", 1.3),
                          (5.0, 7.4, "fern", 1.1), (3.9, 9.0, "fern", 1.0), (10.6, 8.9, "fern", 1.2), (4.6, 5.0, "iris", 0.9), (7.6, 4.9, "iris", 1.0)):
        m.plant("set", vec(x, D + 0.0, z), n=UP, name=name, s=s)
    m.plant("garden", vec(6.8, D - 0.02, 5.7), hx=2.4, hz=1.1, r=1.4)
    m.plant("garden", vec(7.6, D + 0.1, 8.4), hx=3.2, hz=1.2, r=1.2)
    m.plant("garden", vec(15.4, D + 0.0, 8.4), hx=1.2, hz=1.2, r=0.9)
    m.plant("garden", vec(-15.6, D + 0.0, 8.8), hx=1.0, hz=0.7, r=0.8)
    m.plant("garden", vec(-15.8, D + 0.0, -0.4), hx=0.9, hz=1.8, r=0.8)
    m.plant("tree", vec(8.8, D + 0.1, 8.2), s=0.62, ground=False)
    m.collide_box(vec(8.8, D + 1.2, 8.2), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.14, 1.2, 0.14)) if m.current else None
    for x, z in ((3.2, 13.5), (11.6, 13.8), (4.4, 15.4), (10.2, 15.8), (8.8, 11.2), (5.6, 10.9)):
        y = max(float(heap(x, z)), m.ground(x, z))
        m.plant("garden", vec(x, y - 0.05, z), hx=1.1, hz=0.9, r=1.0)
        m.plant("set", vec(x, y, z), n=UP, name=str(rng.choice(["fern", "foxglove", "hogweed"])), s=float(rng.uniform(0.9, 1.4)))
    for x, y, z in ((-12.6, G, 8.8), (-3.2, G, 9.0), (-9.5, G, -9.0), (2.0, G, -9.1), (15.2, G, 7.8), (-15.5, G, -8.6)):
        m.plant("garden", vec(x, y, z), hx=0.8, hz=0.4, r=0.7)
        m.plant("set", vec(x, y, z), n=UP, name="fern", s=float(rng.uniform(0.7, 1.1)))
    # Potted plants of the entrance.
    for x, z, s in ((14.9, -3.2, 0.62), (14.9, 5.7, 0.5), (-15.9, 3.4, 0.55), (-15.9, 1.6, 0.42), (11.4, -8.9, 0.5)):
        m.thing("wilds/pot", vec(x, D, z), float(rng.uniform(0, 360)), 0.8, 1.15)
        m.plant("bush", vec(x, D + 0.36, z), s=s * 0.8)
    # Around the building.
    for k in range(34):
        a, r = rng.uniform(0, TAU), rng.uniform(1.02, 1.5)
        x, z = np.cos(a) * 20.5 * r, np.sin(a) * 13.5 * r
        if x > 15 and abs(z) < 6:
            continue
        if rng.random() < 0.32:
            m.plant("bush", g(x, z), s=float(rng.uniform(0.7, 1.15)))
        else:
            m.plant("drift", g(x, z), name=str(rng.choice(["fern", "hogweed", "iris", "meadowsweet", "bluebell", "foxglove"])), r=2.2, n=9, lo=0.8, hi=1.35)
    for s in (-1, 1):
        for k in range(5):
            m.plant("drift", g(23.4 + k * 1.2, s * (4.6 + 0.5 * k)), name=("lupin", "meadowsweet", "daisy")[k % 3], r=1.3, n=8, lo=0.8, hi=1.2)


def far(folder):
    """Silhouette for the horizon."""
    q = Place("bassins", 6)
    with q.piece("loin"), q.on("craft"):
        q.box(vec(0, 1.0, 0), (2 * X, 3.0, 2 * Z), BRUN, PEINT, wear=0.3)
        for z, x0, x1 in ((-Z, -X, X), (Z, -X, 1.5), (Z, 12.5, X)):
            q.box(vec((x0 + x1) / 2, (D + TOP) / 2, z), (x1 - x0, TOP - D, 0.6), CREME, PEINT, wear=0.4)
            q.box(vec((x0 + x1) / 2, TOP - 0.3, z), (x1 - x0, 0.6, 0.7), BLEU, PEINT, wear=0.4)
        for s in (-1, 1):
            q.box(vec(X, (D + TOP) / 2, s * 6.1), (0.6, TOP - D, 7.8), CREME, PEINT, wear=0.4)
        q.box(vec(-X, (D + TOP) / 2, 0), (0.6, TOP - D, 2 * Z), CREME, PEINT, wear=0.4)
        a = np.linspace(0, np.pi, 13)
        for i in range(12):
            quad(q, vec(-X, SPRING - 0.4, 0), *[vec(-X, SPRING - 0.4 + np.sin(t) * (R + 0.35), np.cos(t) * (R + 0.35)) for t in (a[i], (a[i] + a[i + 1]) / 2, a[i + 1])], CREME, PEINT, 0.4, True)
        for x in (*FRAMES, 16.35):
            for i in range(12):
                if 0 < x < 10 and 1 < i < 9:
                    continue
                q.bar(*[vec(x, SPRING + np.sin(t) * R, np.cos(t) * R) for t in (a[i], a[i + 1])], 0.30, 0.34, SAUGE, PEINT, up=vec(1, 0, 0), caps=False, wear=0.3)
        for t in a[2:-1:2]:
            q.bar(vec(-16, SPRING + np.sin(t) * R, np.cos(t) * R), vec(0, SPRING + np.sin(t) * R, np.cos(t) * R), 0.24, 0.24, SAUGE, PEINT, caps=False, wear=0.3)
        q.lathe(vec(CHIMNEY[0], 0, CHIMNEY[1]), [(1.7, 0.0), (1.7, 2.8), (1.36, 2.9), (0.92, 20.9), (1.15, 21.4), (1.15, 22.3), (0.9, 22.5), (1.4, 23.2), (0.0, 23.3)], BRUN, PEINT, 12)
        q.lathe(vec(CHIMNEY[0], 19.2, CHIMNEY[1]), [(0.9, 0.0), (2.0, 0.0), (2.0, 0.16), (0.9, 0.16)], FER, PEINT, 12)
        for z in (-3, -1, 1, 3):
            globe(q, vec(X + 0.4, TOP + 1.5, z), 0.4, MIEL, 6, 4, own=0.6)
    box = q.pieces["loin"]
    q.parts = box["parts"]
    e = q.merged("craft")
    col = np.stack([(e["layer"] * 8 + 4) / 255, np.full(len(e["pos"]), 0.85), e["wear"], (e["tint"] * 8 + 4) / 255], 1)
    save_raw(folder, "bassins_loin", {"craft": {k: e[k] for k in ("pos", "nrm", "tan", "uv", "tri")} | {"col": col}}, lod_over=10 ** 9)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
