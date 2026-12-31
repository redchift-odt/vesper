"""La Fête foraine: a great wheel of iron and painted wood, seized and leaning, that the wisteria has taken
back; its roundabout of wooden horses, its stalls, its paper lanterns that still light up every evening.

    python wilds_roue.py <raw folder> [piece ...]

The wheel faces the village (north-north-east). The roundabout turns: roue.gd moves the loose pieces.
"""
import sys

import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

import wilds_craft as cr
from camp_models import BOARDS, CANVAS, CREAM, INDIGO, MADDER, MOSS, OCHRE, RAW, TIMBER
from ruinlib import ASHLAR, RUST, UP, noise, unit, vec
from ruins_models import IRON
from wilds_craft import (AZUR, BAI, BLEU, BRUN, CARREAU, CIEL, CREME, CUIVRE, DORE, FER, GRENAT, GRIS, IVOIRE, LAITON, METAL, MIEL, NOIR, OCRE, OR, PAPIER, PECHE, PEINT,
                         ROSE, ROUGE, SAUGE, TURQUOISE, VERT, VIOLET, board, festoon, globe, gores, quad, striped, teeth)
from wilds_kit import TAU, Chain, merge, save_raw, spray, twig_mesh
from wilds_place import Place, ring

FOOT = vec(-4.0, 0, 12.0)            # under the axle
H, R, HALF = 24.6, 20.0, 1.45        # axle, circle of the pins, half gap between the rims
N = unit(vec(0.505, 0, -0.863))      # axle, towards the village
U = vec(-N[2], 0, N[0])              # along the wheel
LEAN = np.radians(7.5)               # the top leans away from the village
COUNT = 16
TUB = 2.38                           # pin to floor of a gondola
TIES = (4.8, 9.8, 14.8, 19.2)        # crossbeams of the trestles
RIDE = vec(20.0, 0, -6.5)            # the roundabout


def pt(u, v, w=0.0):
    """Point of the wheel: along it, up its plane, along its axle."""
    return FOOT + UP * H + U * u + (UP * np.cos(LEAN) - N * np.sin(LEAN)) * v + (N * np.cos(LEAN) + UP * np.sin(LEAN)) * w


def pin(a, r=R, w=0.0):
    return pt(np.cos(a) * r, np.sin(a) * r, w)


def g3(o, u, y, n):
    """Point of the frame set on U and N."""
    return o + U * u + UP * y + N * n


ANG = [TAU / 4 + k * TAU / COUNT for k in range(COUNT)]
PAINTS = [(cr.ROUGE, cr.CREME), (cr.VERT, cr.CREME), (cr.BLEU, cr.MIEL), (cr.OCRE, cr.GRENAT)]


def gondola(m, c1, c2):
    """Hanging tub, origin at its pin, doors on +z and -z."""
    a = np.arange(8) * TAU / 8 + TAU / 16
    low, high = [vec(np.cos(q) * 0.86, -TUB, np.sin(q) * 0.72) for q in a], [vec(np.cos(q) * 1.02, -TUB + 0.92, np.sin(q) * 0.86) for q in a]
    top = [vec(np.cos(q) * 0.92, -0.62, np.sin(q) * 0.78) for q in a]
    with m.on("craft"):
        for k in range(8):
            j = (k + 1) % 8
            mid = (a[k] + TAU / 16)
            door = abs(np.sin(mid)) > 0.9
            if not door:
                # Three painted slats per panel, a gilded one in the middle.
                for s in range(3):
                    t0, t1 = s / 3 + 0.01, (s + 1) / 3 - 0.01
                    A, B, C, D = low[k] + (low[j] - low[k]) * t0, low[k] + (low[j] - low[k]) * t1, high[k] + (high[j] - high[k]) * t1, high[k] + (high[j] - high[k]) * t0
                    quad(m, B, A, D, C, c1 if s != 1 else c2, PEINT, 0.42 + 0.2 * m.rng.random())
                    quad(m, A * 0.965 + UP * -TUB * 0.035, B * 0.965 + UP * -TUB * 0.035, C * [0.965, 1, 0.965], D * [0.965, 1, 0.965], c1, PEINT, 0.62)
                m.bar(high[k], high[j], 0.09, 0.05, c2, PEINT, wear=0.7)
                m.bar(low[k] + UP * 0.05, low[j] + UP * 0.05, 0.05, 0.12, BRUN, PEINT, wear=0.6)
                m.collide([[low[k], low[j], high[j]], [low[k], high[j], high[k]]])
            m.rod([low[k] if door is False else low[k], high[k], top[k]], 0.024, LAITON, METAL, 6)
        # Benches, floor.
        for s in (-1, 1):
            m.bar(vec(s * 0.62, -TUB + 0.42, -0.42), vec(s * 0.62, -TUB + 0.42, 0.42), 0.34, 0.05, c1, PEINT, wear=0.6)
            m.bar(vec(s * 0.48, -TUB + 0.2, -0.40), vec(s * 0.48, -TUB + 0.2, 0.40), 0.03, 0.40, c2, PEINT, wear=0.5)
        # Umbrella of painted slats, teeth all round, a brass ball above.
        gores(m, vec(0, 0, 0), [(0.10, -0.30), (0.62, -0.42), (1.12, -0.66)], 8, (c1, c2), PEINT, 0.45, TAU / 16, squash=0.86)
        rim = [vec(np.cos(q) * 1.12, -0.66, np.sin(q) * 1.12 * 0.86) for q in a]
        for k in range(8):
            teeth(m, rim[k], rim[(k + 1) % 8], 3, 0.13, (c2, c1), PEINT, 0.5, 3)
        m.lathe(vec(0, -0.34, 0), [(0.0, 0.26), (0.05, 0.24), (0.075, 0.18), (0.05, 0.11), (0.12, 0.05), (0.12, 0.0)], LAITON, METAL, 8)
        for s in (-1, 1):
            m.rod([vec(0, 0, s * 0.74), vec(0, -0.44, s * 0.52)], 0.03, FER, METAL, 6)
            for e in (-1, 1):
                m.rod([vec(0, -0.02, s * 0.74), vec(e * 0.62, -0.60, s * 0.70)], 0.02, FER, METAL, 5)
        m.rod([vec(0, 0, -HALF), vec(0, 0, HALF)], 0.045, FER, METAL, 8)
    with m.on("wood"):
        for x in np.arange(-0.72, 0.73, 0.24):
            d = 0.70 * np.sqrt(max(0.05, 1 - (x / 0.98) ** 2))
            m.bar(vec(x, -TUB - 0.03, -d), vec(x, -TUB - 0.03, d), 0.23, 0.05, BOARDS, RAW, wear=m.rng.random())
    m.slab_solid(Polygon([(p[0], p[2]) for p in low]).buffer(0.02), -TUB, 0.14)
    m.collide_box(vec(0, -0.55, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.8, 0.10, 0.66))


def bulbs(m, points, layer=MIEL, r=0.075, lost=0.15):
    for p, out in points:
        if m.rng.random() < lost:
            continue
        with m.on("craft"):
            m.lathe(p, [(0.034, -0.03), (0.040, 0.05)], LAITON, METAL, 5, axis=out)
        globe(m, p + unit(out) * 0.10, r, layer, 6, 4, own=0.3 + 0.7 * m.rng.random())


def stall(m, o, face, w=3.8, d=2.3, name="", dyes=(MADDER, CREAM), paint=(ROUGE, CREME), torn=(), h=2.35, sag=0.0):
    """Wooden stall: `face` is the way it looks. Returns a function that gives points of it (along, up, forward)."""
    f = unit(vec(np.cos(np.radians(face)), 0, np.sin(np.radians(face))))
    r = np.cross(UP, f)                                   # the right hand of someone who looks at it is -r
    o = np.asarray(o, float)
    y0 = m.ground(o[0], o[2])
    at = lambda s, y, q: vec(o[0], y0 + y, o[2]) + r * s + f * q
    rng = m.rng
    with m.on("craft"):
        for s in (-1, 1):
            m.bar(at(s * w / 2, -0.3, d / 2), at(s * w / 2, h + 0.35, d / 2), 0.11, 0.11, paint[0], PEINT, wear=0.5, solid=True)
            m.bar(at(s * w / 2, -0.3, -d / 2), at(s * w / 2, h + 0.85, -d / 2), 0.11, 0.11, paint[0], PEINT, wear=0.6, solid=True)
            m.bar(at(s * w / 2, h + 0.28, d / 2), at(s * w / 2, h + 0.80, -d / 2), 0.08, 0.10, paint[1], PEINT, wear=0.6)
            # Side cheeks.
            for k in range(6):
                q = -d / 2 + 0.12 + k * (d - 0.24) / 5
                m.bar(at(s * w / 2, 0.06, q), at(s * w / 2, 0.98, q), (d - 0.24) / 5 * 0.95, 0.03, paint[k % 2], PEINT, up=r, wear=0.4 + 0.3 * rng.random())
        # Counter: panels of alternate colours under a worn board.
        n = 9
        for k in range(n):
            s = -w / 2 + (k + 0.5) * w / n
            m.bar(at(s, 0.06, d / 2), at(s, 0.96, d / 2), w / n * 0.96, 0.03, paint[k % 2], PEINT, up=f, wear=0.35 + 0.35 * rng.random())
        for k in range(12):
            if rng.random() < 0.10:
                continue
            s = -w / 2 + (k + 0.5) * w / 12
            m.bar(at(s, 0.0, -d / 2), at(s, h + rng.uniform(0.35, 0.7), -d / 2), w / 12 * 0.96, 0.025, paint[1] if k % 4 else paint[0], PEINT, up=f, wear=0.5 + 0.3 * rng.random())
        m.bar(at(-w / 2, 0.05, d / 2), at(w / 2, 0.05, d / 2), 0.06, 0.14, BRUN, PEINT, wear=0.6)
    with m.on("wood"):
        m.bar(at(-w / 2 - 0.1, 1.0, d / 2 + 0.08), at(w / 2 + 0.1, 1.0, d / 2 + 0.08), 0.52, 0.055, BOARDS, RAW, wear=rng.random())
        for y in (1.25, 1.75):
            m.bar(at(-w / 2 + 0.1, y, -d / 2 + 0.17), at(w / 2 - 0.1, y - rng.uniform(0, 0.03), -d / 2 + 0.17), 0.30, 0.035, BOARDS, RAW, wear=rng.random())
    m.collide_box(at(0, 0.5, d / 2 + 0.05), r, UP, f, vec(w / 2, 0.52, 0.2))
    m.collide_box(at(0, h / 2 + 0.2, -d / 2), r, UP, f, vec(w / 2, h / 2 + 0.2, 0.05))
    # Striped awning, deeper than the stall, with its scalloped edge.
    k = max(7, int(round(w / 0.42)))
    s, q = np.linspace(-w / 2 - 0.25, w / 2 + 0.25, k + 1), np.linspace(0, 1, 8)
    P = np.zeros((k + 1, 8, 3))
    for i in range(k + 1):
        for j in range(8):
            t = q[j]
            belly = 0.10 * np.sin(np.pi * t) + 0.05 * np.sin(np.pi * i / k) * t + sag * np.sin(np.pi * i / k) * np.sin(np.pi * t)
            P[i, j] = at(s[i], h + 0.95 - 0.78 * t - belly + 0.012 * rng.normal(), -d / 2 - 0.1 + t * (d + 0.75))
    dye = [None if i in torn else dyes[i % len(dyes)] for i in range(k)]
    striped(m, P, dye, wind=np.linspace(0, 0.30, 8))
    for i in range(k):
        if dye[i] is None:
            # A strip that let go hangs from the back.
            a, b = P[i, 0], P[i + 1, 0]
            L = rng.uniform(0.8, 1.7)
            t = np.linspace(0, 1, 6)[None, :, None]
            m.sheet(np.stack([a, (a + b) / 2, b])[:, None] - UP * t * L + f * (0.10 + 0.12 * np.sin(t * 5)), CANVAS, dyes[i % len(dyes)], np.broadcast_to(np.linspace(0, 0.7, 6), (3, 6)))
            continue
        a, b = P[i, 7], P[i + 1, 7]
        t = np.linspace(0, np.pi, 7)
        G = np.stack([a + (b - a) * ((1 - np.cos(t)) / 2)[:, None], a + (b - a) * ((1 - np.cos(t)) / 2)[:, None] - UP * (0.10 + 0.20 * np.sin(t))[:, None]], 1)
        m.sheet(G, CANVAS, dyes[(i + 1) % len(dyes)] or CREAM, np.array([[0.2, 0.5]] * 7))
    if name:
        board(m, name, at(0, h + 0.62, d / 2 + 0.72), r, UP, min(w * 0.86, 3.2))
    m.footprint(o[0] - 2.2, o[2] - 2.2, 4.4, 4.4)
    return at


def main(folder, only):
    m = Place("roue", 66)
    rng, g = m.rng, m.on_ground
    if not only or "cheval" in only:
        cr.horse(folder)
        cr.tufts(folder)
    look = {"paint": (0.62, 0.58, 0.48), "moss": 1.0}
    tips = []                                       # wisteria: [point, scale]
    vines = []

    # ================================================================ the wheel
    with m.piece("cercle", **look), m.on("craft"):
        n = COUNT * 2
        for s in (-1, 1):
            w = s * HALF
            for k in range(n):
                a0, a1 = TAU / 4 + k * TAU / n, TAU / 4 + (k + 1) * TAU / n
                p, q = pin(a0, R + 0.34, w), pin(a1, R + 0.34, w)
                out = unit(pin((a0 + a1) / 2, 1.0) - pin(0, 0.0))
                if (s, k) not in ((1, 19), (-1, 11)):
                    m.bar(p, q, 0.17, 0.34, (ROUGE, CREME)[k % 2], PEINT, up=out, wear=0.35 + 0.35 * rng.random())
                    m.bar(p + (q - p) * 0.94 + out * 0.02, p + (q - p) * 1.06 + out * 0.02, 0.20, 0.40, FER, METAL, up=out, wear=0.6)
                m.rod([pin(a0, R - 2.3, w), pin(a1, R - 2.3, w)], 0.055, FER, METAL, 6)
                m.rod([pin(a0, R * 0.46, w), pin(a1, R * 0.46, w)], 0.040, FER, METAL, 5)
            for k, a in enumerate(ANG):
                m.rod([pin(a, 0.55, w * 0.95), pin(a, R + 0.2, w)], 0.060, FER, METAL, 6)
                b = a + TAU / COUNT / 2
                m.rod([pin(b, R * 0.46, w), pin(b, R + 0.2, w)], 0.030, FER, METAL, 5)
                for e in (0, 1):
                    f0, f1 = (a, b) if e == 0 else (b, a + TAU / COUNT)
                    m.rod([pin(f0, R - 2.3, w), pin(f1, R + 0.2, w)], 0.022, FER, METAL, 4)
                    m.rod([pin(f0, R + 0.2, w), pin(f1, R - 2.3, w)], 0.022, FER, METAL, 4)
                # Star of slats between the spokes: the painted heart of the wheel.
                quad(m, *[pin(q, r, w + s * 0.05) for q, r in (((a, 1.0), (a + TAU / COUNT * 0.5, R * 0.30), (a, R * 0.44), (a - TAU / COUNT * 0.5, R * 0.30)) if s > 0 else ((a, 1.0), (a - TAU / COUNT * 0.5, R * 0.30), (a, R * 0.44), (a + TAU / COUNT * 0.5, R * 0.30)))],
                     (OCRE, ROUGE, CREME, VERT)[k % 4] if k not in (4, 9) else BRUN, PEINT, 0.45 + 0.25 * rng.random(), True)
        for k, a in enumerate(ANG):
            for r, t in ((R - 2.3, 0.032), (R * 0.46, 0.03), (R + 0.2, 0.03)):
                m.rod([pin(a, r, -HALF), pin(a, r, HALF)], t, FER, METAL, 5)
            m.rod([pin(a, R - 2.3, -HALF), pin(a + TAU / COUNT, R - 2.3, HALF)], 0.02, FER, METAL, 4)
        for s in (-1, 1):
            m.lathe(pt(0, 0, s * HALF - 0.12), [(0.0, 0), (0.92, 0), (0.98, 0.05), (0.98, 0.19), (0.92, 0.24), (0.0, 0.24)], ROUGE, PEINT, 24, axis=pt(0, 0, 1) - pt(0, 0, 0))
            m.lathe(pt(0, 0, s * (HALF + 0.12) - (0 if s > 0 else 0.10)), [(0.0, 0), (0.50, 0), (0.46, 0.10), (0.0, 0.10)], OR, DORE, 16, axis=pt(0, 0, 1) - pt(0, 0, 0))
        m.rod([pt(0, 0, -HALF - 1.45), pt(0, 0, HALF + 1.45)], 0.21, FER, METAL, 14)
    with m.piece("cercle"), m.fine(150.0):
        for s in (-1, 1):
            bulbs(m, [(pin(TAU / 4 + (k + 0.5) * TAU / 56, R + 0.34, s * (HALF + 0.09)), N * s) for k in range(56)], MIEL, 0.085, 0.22)
            bulbs(m, [(pin(a, r, s * (HALF + 0.06)), N * s) for a in ANG for r in (R * 0.62, R * 0.78)], CREME, 0.07, 0.3)

    # ---- the gondolas: four paints, copies hung from the pins
    for i, (c1, c2) in enumerate(PAINTS):
        with m.piece(f"nacelle{i}", loose=True):
            gondola(m, c1, c2)
    lost = {6, 11}
    yaw0 = np.degrees(np.arctan2(-U[2], U[0]))
    for k, a in enumerate(ANG):
        if k in lost:
            continue
        p = pin(a)
        tilt = (float(rng.normal() * 2.5), float(rng.normal() * 3.0)) if k else (0.0, 0.0)
        if k == 9:
            tilt = (14.0, 27.0)
        m.plan["copies"].append({"name": f"roue_nacelle{k % 4}", "at": p, "yaw": float(yaw0), "scale": 1.0, "reach": 0.0, "tilt": list(tilt)})
    # One came down long ago; bees live in it.
    m.plan["copies"].append({"name": "roue_nacelle1", "at": g(8.4, 3.2, 1.55), "yaw": 40.0, "scale": 1.0, "reach": 0.0, "tilt": [16.0, 38.0]})
    m.gather("honey", g(8.9, 2.6, 1.0))

    # ---- the two trestles that carry the axle
    P0 = HALF + 0.95
    with m.piece("chevalet", **look):
        for s in (-1, 1):
            hub = pt(0, 0, s * P0)
            with m.on("wood"):
                feet = [g3(FOOT, u, -0.6, s * (P0 + 1.5)) for u in (-9.6, 9.6)]
                feet = [vec(p[0], m.ground(p[0], p[2]) - 0.5, p[2]) for p in feet]
                for p in feet:
                    m.bar(p, hub + UP * 0.15, 0.40, 0.44, TIMBER, RAW, up=N, wear=rng.random(), solid=True)
                mid = g3(FOOT, 0, -0.5, s * (P0 + 0.05))
                m.bar(mid, vec(hub[0], H - 0.35, hub[2]), 0.34, 0.34, TIMBER, RAW, up=N, wear=rng.random(), solid=True)
                for y in TIES:
                    t = (y - feet[0][1]) / (hub[1] - feet[0][1])
                    a, b = feet[0] + (hub - feet[0]) * t, feet[1] + (hub - feet[1]) * t
                    d = unit(b - a)
                    m.bar(a - d * 0.45, b + d * 0.45, 0.22, 0.30, TIMBER, RAW, wear=rng.random(), solid=True)
            with m.on("craft"):
                for y0, y1 in ((0.2, TIES[0]), *zip(TIES[:-1], TIES[1:])):
                    e = lambda y, i: feet[i] + (hub - feet[i]) * ((y - feet[0][1]) / (hub[1] - feet[0][1]))
                    m.rod([e(y0, 0), e(y1, 1)], 0.026, FER, METAL, 5)
                    m.rod([e(y0, 1), e(y1, 0)], 0.026, FER, METAL, 5)
                m.box(hub + UP * 0.0, (0.72, 0.62, 0.42), FER, METAL, x=U, wear=0.6, solid=True)
                m.lathe(hub - N * 0.26 * 1, [(0.0, 0), (0.34, 0), (0.37, 0.05), (0.37, 0.47), (0.34, 0.52), (0.0, 0.52)], LAITON, METAL, 16, axis=N)
            for p in feet + [mid]:
                m.box((p[0], m.ground(p[0], p[2]) + 0.12, p[2]), (1.15, 0.75, 1.15), ASHLAR, x=U, wear=0.5, solid=True)
    # ---- ladders, platforms at the axle, steps along the upright spoke
    floor = H - 1.25                                        # platforms at the axle
    top = pin(ANG[0])                                       # pin of the highest gondola
    deck = top[1] - TUB
    v_top = (deck - H) / np.cos(LEAN)
    with m.piece("montee", **look):
        for s in (-1, 1):
            n0, n1 = s * (P0 - 0.52), s * (P0 + 1.20)
            corners = [g3(FOOT, u, 0, n) for u, n in ((-1.9, n0), (1.9, n0), (1.9, n1), (-1.9, n1))]
            poly = Polygon([(p[0], p[2]) for p in corners]).buffer(0)
            post = g3(FOOT, 0, 0, s * (P0 + 0.05))
            poly = poly.difference(shapely.Point(post[0], post[2]).buffer(0.26, 2))
            m.deck(poly, floor, along=np.degrees(np.arctan2(U[2], U[0])), layer=BOARDS, worn=0.02)
            with m.on("wood"):
                for u in (-1.5, 1.5):
                    m.bar(g3(FOOT, u, floor - 0.22, n0), g3(FOOT, u, floor - 0.22, n1), 0.14, 0.20, TIMBER, RAW, wear=0.5)
                    m.log(g3(FOOT, u, floor - 0.25, n1 - s * 0.12), g3(FOOT, 0, floor - 2.0, s * (P0 + 0.2)), 0.07, TIMBER, RAW, 6, 0.02, solid=False)
            gap = 0.42
            m.rail([g3(FOOT, -1.86, floor, n0 + s * 0.35), g3(FOOT, -1.86, floor, n1), g3(FOOT, -gap - 0.05, floor, n1)], 1.0, 1.6)
            m.rail([g3(FOOT, gap + 0.05, floor, n1), g3(FOOT, 1.86, floor, n1), g3(FOOT, 1.86, floor, n0 + s * 0.35)], 1.0, 1.6)
            foot = g3(FOOT, 0, 0, s * (P0 + 1.32))
            y0 = m.ground(foot[0], foot[2])
            if s > 0:
                m.ladder_iron(vec(foot[0], y0, foot[2]), floor, N * s, 0.46)
                with m.on("wall"):
                    for y in np.arange(2.0, floor, 3.0):
                        for e in (-0.2, 0.2):
                            m.rod([g3(FOOT, e, y, s * (P0 + 1.32)), g3(FOOT, e, y, s * (P0 + 0.2))], 0.02, RUST, IRON, 4)
            else:
                # The wisteria did it: a rope of stems as thick as a man, all the way up.
                y = y0 + 1.2
                while y < floor + 0.6:
                    m.climb(g3(FOOT, 0, y, s * (P0 + 0.62)), N * s, 0.75, 1.5, ivy=False)
                    y += 2.4
            # Along the spoke that stands upright.
            u0 = 0.95 * s
            w = s * (HALF + 0.14)
            with m.on("craft"):
                for e in (-0.22, 0.22):
                    m.rod([pt(u0 + e, -1.2, w), pt(u0 + e, v_top + 1.0, w)], 0.022, FER, METAL, 5)
                for v in np.arange(-0.9, v_top + 0.05, 0.31):
                    m.rod([pt(u0 - 0.24, v, w), pt(u0 + 0.24, v, w)], 0.014, FER, METAL, 4)
                for v in np.arange(1.0, v_top, 2.6):
                    m.rod([pt(u0 + (0.22 if s < 0 else -0.22), v, w), pt(0, v, s * HALF)], 0.018, FER, METAL, 4)
            v = -0.6
            while v < v_top + 0.4:
                c = pt(u0, v, w + s * 0.03)
                m.climb(c, N * s, 0.6, 1.6, ivy=False)
                v += 2.6
            half = (v_top + 1.0 + 1.2) / 2
            m.collide_box(pt(u0, half - 1.2, w), U, unit(pt(0, 1, 0) - pt(0, 0, 0)), unit(pt(0, 0, 1) - pt(0, 0, 0)), vec(0.24, half - 0.5, 0.02))
        # Boarding deck beside the highest gondola, on both sides.
        c = FOOT + N * ((top - FOOT) @ N)
        for s in (-1, 1):
            edge = (pt(0, v_top, s * (HALF + 0.10)) - FOOT) @ N
            near = (top - FOOT) @ N + s * 0.66
            lo, hi = (near, edge) if s > 0 else (edge, near)
            if hi - lo < 0.35:
                lo, hi = (near, near + 0.35) if s > 0 else (near - 0.35, near)
            q = [g3(FOOT, u, 0, n) for u, n in ((-1.35, lo), (1.35, lo), (1.35, hi), (-1.35, hi))]
            m.deck(Polygon([(p[0], p[2]) for p in q]).buffer(0), deck + 0.01, along=np.degrees(np.arctan2(U[2], U[0])), width=0.2, layer=BOARDS, joists=False, worn=0.0, ragged=0.04)
            with m.on("craft"):
                for u in (-1.1, 1.1):
                    m.rod([g3(FOOT, u, deck - 0.12, lo), g3(FOOT, u, deck - 0.12, hi)], 0.04, FER, METAL, 5)
                    m.rod([g3(FOOT, u, deck - 0.12, (lo + hi) / 2), pt(u * 0.9, v_top - 1.6, s * HALF)], 0.03, FER, METAL, 5)
    m.vista(top - UP * (TUB - 0.02), "La plus haute nacelle", vec(240, 20, -410))
    m.relic(top + UP * (0.45 - TUB) + U * 0.62, "Deux billets",
            "Deux billets pour la grande roue, glissés sous la banquette. Au dos du premier : « Si elle s’arrête en haut, je lui demande. » Au dos du second, d’une autre main : « Oui. »", 30)
    m.anchor(*[pin(ANG[k]) - UP * 0.2 for k in (0, 1, 2, 3, 4, 5, 7, 8, 10, 12, 13, 14, 15)], g3(FOOT, 1.5, floor + 0.9, P0 + 1.2), g3(FOOT, -1.5, floor + 0.9, -P0 - 1.2))

    # ================================================================ wisteria
    s = -1
    base = g3(FOOT, 0, 0, s * (P0 + 0.45))
    y0 = m.ground(base[0], base[2])
    stem = [vec(base[0], y0 - 0.4, base[2]) - N * 0.9 + U * 0.5, vec(base[0], y0 + 0.5, base[2]) - N * 0.25, vec(base[0], y0 + 3, base[2]), vec(base[0], y0 + 9, base[2]) - N * 0.05, vec(base[0], y0 + 16, base[2]) - N * 0.02, vec(base[0], floor + 0.4, base[2]) + U * 0.3]
    vines += cr.liana(stem, 0.22, 0.11, 9.0, 3, 0.20, rng)
    for y in np.arange(2.6, floor, 1.35):
        for e in (-1, 1):
            tips.append([vec(base[0], y0 + y + rng.uniform(-0.4, 0.4), base[2]) + U * e * rng.uniform(0.7, 1.5) + N * s * rng.uniform(-0.2, 0.3), rng.uniform(0.75, 1.15)])
    for u in (-1, 1):
        # Along the ties of the trestle.
        for y, L in zip(TIES, (7.2, 5.2, 3.4, 2.0)):
            a = vec(base[0], y0 + y, base[2])
            line = [a, a + U * u * L * 0.5 + UP * 0.25, a + U * u * L * 0.95 + UP * 0.10]
            vines += cr.liana(line, 0.07, 0.03, 2.0, 2, 0.06, rng)
            for t in np.arange(0.5, L, 1.05):
                tips.append([a + U * u * t + UP * rng.uniform(-0.1, 0.35) + N * s * rng.uniform(-0.1, 0.35), rng.uniform(0.7, 1.2)])
    # Round the hub, then along spokes and rim: thick on the lower left, thinner as it climbs.
    axle = pt(0, 0, -HALF)
    vines += cr.liana([vec(base[0], floor + 0.4, base[2]) + U * 0.3, axle + U * 0.4 + UP * 0.5 - N * 0.4, axle - U * 0.4 + UP * 0.3 - N * 0.3, pin(ANG[4], 2.0, -HALF)], 0.10, 0.07, 2.0, 2, 0.09, rng)
    for k, far_r in ((3, 20.3), (4, 20.3), (5, 20.3), (6, 20.3), (7, 17.0), (8, 14.0), (2, 12.0), (9, 10.0), (1, 7.0)):
        a = ANG[k]
        line = [pin(a + 0.05 * np.sin(r), r, -HALF + 0.10 * np.sin(r * 1.7)) for r in np.linspace(1.2, far_r, 9)]
        vines += cr.liana(line, 0.075, 0.03, 3.0, 2, 0.07, rng)
        for r in np.arange(1.6, far_r, 1.25):
            if rng.random() < 0.88 - 0.016 * r:
                tips.append([pin(a + rng.normal() * 0.05, r, -HALF + rng.uniform(-0.4, 0.4)), rng.uniform(0.8, 1.35)])
    for s2, a0, a1 in ((-1, ANG[2] + 0.1, ANG[8]), (1, ANG[3] + 0.2, ANG[7])):
        q = np.linspace(a0, a1, 22)
        vines += cr.liana([pin(a, R + 0.34, s2 * HALF) for a in q], 0.09, 0.045, 9.0, 2, 0.17, rng)
        for a in np.arange(a0, a1, 0.064):
            if rng.random() < 0.80 + 0.2 * np.sin(a * 7.0 + s2):
                tips.append([pin(a, R + rng.uniform(-0.6, 0.45), s2 * HALF + rng.uniform(-0.35, 0.35)), rng.uniform(0.6, 1.0) + 0.6 * rng.random() ** 3])
    for k in range(15):                                      # it falls from the wheel to the ground, like a curtain
        a = ANG[5] + rng.uniform(-0.6, 0.9)
        p = pin(a, R - 0.2, rng.uniform(-HALF, HALF))
        for d in np.arange(0.8, min(4.2, p[1] - 1.2), 1.1):
            tips.append([p - UP * d + rng.normal(size=3) * 0.15, rng.uniform(0.6, 0.95)])
    for k in range(7):                                       # the first shoots have reached the top
        tips.append([pin(ANG[k % 3] + rng.normal() * 0.2, R + 0.2, -HALF + rng.uniform(-0.3, 0.3)), rng.uniform(0.6, 0.85)])

    # ================================================================ the roundabout
    ride(m, rng, tips, vines)

    # ================================================================ the alley
    entrance(m, rng, tips, vines)
    booths(m, rng, tips)
    striker(m, rng)
    boats(m, rng)

    with m.piece("lianes"):
        m.raw("bark", twig_mesh(vines, 6))
    m.plan["tips"] = [[*p, s] for p, s in tips]
    print("touffes", len(tips))
    silhouette(m, folder, tips)

    # ---- ground, plants
    m.clearing(0, 0, 37, 0.42)
    m.clearing(1, -24, 5.0, 0.9)
    for d in np.arange(52, 370, 21):                        # an avenue without trees: the wheel shows from the village
        c = FOOT + N * d
        m.clearing(c[0], c[2], 15 + d * 0.03, 0.42)
    m.clearing(2, -12, 6.0, 0.85)
    m.clearing(RIDE[0], RIDE[2], 8.0, 0.8)
    m.clearing(FOOT[0], FOOT[2] - 5, 8.0, 0.8)
    m.footprint(RIDE[0] - 5.4, RIDE[2] - 5.4, 10.8, 10.8)
    for k in range(26):
        a, r = rng.uniform(0, TAU), rng.uniform(20, 36)
        m.plant("drift", g(np.cos(a) * r, np.sin(a) * r), name=str(rng.choice(["fern", "daisy", "sorrel", "hogweed", "periwinkle"])), r=2.6, n=9, lo=0.8, hi=1.4)
    for x, z in ((-9.0, 14.5), (4.0, 7.0), (-12, 4), (8.5, 14), (25.5, -9.5), (26, 1.5), (13, 3.5), (-14, -28), (15.5, -31)):
        m.plant("bush", g(x, z), s=float(rng.uniform(0.7, 1.2)))
        m.plant("drift", g(x + 1, z + 1), name="fern", r=2.0, n=7, lo=0.8, hi=1.3)
    m.gather("herb", g(-20, 14), g(24, 12))
    m.gather("mushroom", g(-11, 21))
    m.gather("copper", g(-17.5, -5.2, 0.15))
    m.save(folder, only=only)


def ride(m, rng, tips, vines):
    """Roundabout: what turns is drawn round its own axle (loose pieces), moved by roue.gd."""
    y0 = max(m.ground(RIDE[0] + dx, RIDE[2] + dz) for dx in (-5, 0, 5) for dz in (-5, 0, 5)) + 0.04
    K = vec(RIDE[0], y0, RIDE[2])
    R0, floor, brim = 5.3, 0.46, 4.05
    pol = lambda a, r, y: K + vec(np.cos(a) * r, y, np.sin(a) * r)
    n = 16
    with m.piece("manege", loose=True), m.on("craft"):
        disc = Polygon([(K[0] + np.cos(a) * R0, K[2] + np.sin(a) * R0) for a in np.arange(n) * TAU / n + TAU / 32])
        well = Polygon([(K[0] + np.cos(a) * 1.0, K[2] + np.sin(a) * 1.0) for a in np.arange(8) * TAU / 8])
        with m.on("wood"):
            m.deck(disc.difference(well), K[1] + floor, along=20, layer=BOARDS, worn=0.015, solid=False)
        for k in range(n):
            a0, a1 = TAU / 32 + (k - 1) * TAU / n, TAU / 32 + k * TAU / n
            quad(m, pol(a1, R0 + 0.02, 0.05), pol(a0, R0 + 0.02, 0.05), pol(a0, R0 + 0.02, floor - 0.02), pol(a1, R0 + 0.02, floor - 0.02), (ROUGE, CREME)[k % 2], PEINT, 0.5)
            m.bar(pol(a0, R0 + 0.03, floor), pol(a1, R0 + 0.03, floor), 0.08, 0.06, LAITON, METAL, wear=0.5)
            # Rounding boards: painted cartouches between gilded frames, scallops below.
            q = [pol(a1, R0 + 0.12, brim), pol(a0, R0 + 0.12, brim), pol(a0, R0 + 0.26, brim + 0.72), pol(a1, R0 + 0.26, brim + 0.72)]
            quad(m, *q, (BLEU, ROUGE, VERT, GRENAT)[k % 4], PEINT, 0.38 + 0.2 * rng.random(), True)
            c = sum(q) / 4
            f = [c + (p - c) * [0.74, 0.62, 0.74] for p in q]
            out = unit(vec(c[0] - K[0], 0, c[2] - K[2]))
            quad(m, *[p + out * 0.02 for p in f], (CREME, CIEL, PECHE, CREME)[k % 4], PEINT, 0.42, bulge=0.03, nu=2, nv=2)
            m.rod([p + out * 0.02 for p in (*f, f[0])], 0.022, OR, DORE, 5)
            star = [c + out * 0.06 + unit(q[1] - q[0]) * np.sin(i * np.pi / 5) * (0.17 if i % 2 == 0 else 0.075) + UP * np.cos(i * np.pi / 5) * (0.17 if i % 2 == 0 else 0.075) for i in range(10)]
            for i in range(10):
                quad(m, c + out * 0.085, star[i], (star[i] + star[(i + 1) % 10]) / 2, star[(i + 1) % 10], OR, DORE, 0.3, True)
            for y, t in ((brim, 0.045), (brim + 0.72, 0.055)):
                m.rod([pol(a0, R0 + (0.13 if y == brim else 0.27), y), pol(a1, R0 + (0.13 if y == brim else 0.27), y)], t, OR, DORE, 6)
            teeth(m, pol(a0, R0 + 0.11, brim - 0.02), pol(a1, R0 + 0.11, brim - 0.02), 4, 0.17, (ROUGE, CREME), PEINT, 0.45)
            globe(m, pol(a0, R0 + 0.31, brim + 0.36), 0.085, MIEL, 7, 5, own=0.3 + 0.7 * rng.random())
            globe(m, pol((a0 + a1) / 2, R0 + 0.16, brim - 0.20), 0.07, MIEL, 6, 4, own=0.3 + 0.7 * rng.random())
            # Ribs of the roof.
            m.bar(pol(a0, 0.3, brim + 2.35), pol(a0, R0 + 0.2, brim + 0.74), 0.06, 0.10, (ROUGE, CREME)[k % 2], PEINT, wear=0.5)
        # Roof of striped cloth, bellied between the ribs, three of its gores gone.
        for k in range(n):
            a0, a1 = TAU / 32 + (k - 1) * TAU / n, TAU / 32 + k * TAU / n
            for half in range(2):
                if k in (3, 4, 11) and not (k == 4 and half):
                    continue
                b0, b1 = a0 + (a1 - a0) * half / 2, a0 + (a1 - a0) * (half + 1) / 2
                t = np.linspace(0, 1, 7)
                P = np.zeros((3, 7, 3))
                for i, b in enumerate((b0, (b0 + b1) / 2, b1)):
                    s = np.sin((b - a0) / (a1 - a0) * np.pi)
                    for j in range(7):
                        P[i, j] = pol(b, 0.3 + (R0 + 0.05) * t[j], brim + 2.38 - 1.60 * t[j] - 0.16 * s * np.sin(np.pi * t[j]) - 0.10 * np.sin(np.pi * t[j]))
                m.sheet(P, CANVAS, (MADDER, CREAM)[half], 0.05 * np.sin(np.pi * t)[None].repeat(3, 0))
        m.lathe(K + UP * (brim + 2.3), [(0.0, 0.95), (0.05, 0.9), (0.07, 0.62), (0.16, 0.55), (0.20, 0.42), (0.12, 0.28), (0.34, 0.16), (0.36, 0.0)], OR, DORE, 12)
        # Heart: eight panels, mirrors gone dim between gilded pilasters.
        for k in range(8):
            a0, a1 = k * TAU / 8, (k + 1) * TAU / 8
            quad(m, pol(a1, 1.02, floor), pol(a0, 1.02, floor), pol(a0, 1.02, 1.25), pol(a1, 1.02, 1.25), (GRENAT, VERT)[k % 2], PEINT, 0.4)
            quad(m, pol(a1, 1.02, 1.25), pol(a0, 1.02, 1.25), pol(a0, 1.02, 3.0), pol(a1, 1.02, 3.0), FER, METAL, 0.0)
            quad(m, pol(a1, 1.02, 3.0), pol(a0, 1.02, 3.0), pol(a0, 1.6, brim + 0.5), pol(a1, 1.6, brim + 0.5), (CREME, CIEL)[k % 2], PEINT, 0.4)
            m.bar(pol(a0, 1.04, floor), pol(a0, 1.04, 3.05), 0.12, 0.10, OR, DORE, wear=0.4)
            for y in (1.25, 3.0):
                m.bar(pol(a0, 1.04, y), pol(a1, 1.04, y), 0.09, 0.10, OR, DORE, wear=0.4)
        # Two benches shaped like swans' wings are gone; one little carriage is left.
        c = pol(2.6, 3.4, floor)
        t, o2 = unit(vec(-np.sin(2.6), 0, np.cos(2.6))), unit(vec(np.cos(2.6), 0, np.sin(2.6)))
        m.bar(c + UP * 0.42 - o2 * 0.5, c + UP * 0.42 + o2 * 0.5, 0.42, 0.05, ROUGE, PEINT, up=UP, wear=0.5)
        for s in (-1, 1):
            q = [c + o2 * s * 0.55 + t * x + UP * y for x, y in ((-0.55, 0.0), (0.45, 0.0), (0.62, 0.55), (0.25, 0.62), (-0.05, 0.75), (-0.40, 1.15), (-0.72, 1.05))]
            for i in range(1, 6):
                quad(m, q[0], q[i], (q[i] + q[i + 1]) / 2, q[i + 1], CREME if s > 0 else BLEU, PEINT, 0.45, True)
            m.rod([*q, q[0]], 0.028, OR, DORE, 5)
        m.bar(c + UP * 0.45 - t * 0.36 - o2 * 0.5, c + UP * 0.45 - t * 0.36 + o2 * 0.5, 0.05, 0.75, ROUGE, PEINT, up=UP - t * 0.4, wear=0.5)
    # One pole and its horse are placed by the script: twelve times, each with its coat.
    with m.piece("barre", loose=True), m.on("craft"):
        m.rod([vec(0, 0.02, 0), vec(0, brim - floor + 0.5, 0)], 0.024, OR, METAL, 8)
        a = np.linspace(0, 22 * TAU / 2, 90)
        m.rod(np.stack([np.cos(a) * 0.026, np.linspace(0.3, brim - floor - 0.3, 90), np.sin(a) * 0.026], 1), 0.008, OR, METAL, 4)
    seats = []
    coats = [(0.62, 0.50, 0.34), (0.36, 0.17, 0.08), (0.55, 0.53, 0.50), (0.10, 0.085, 0.075), (0.66, 0.60, 0.46), (0.45, 0.26, 0.14)]
    for i in range(9):
        if i == 6:
            continue                                         # its place is empty: see the relic
        seats.append({"angle": i * 360 / 9 + 8, "radius": 4.25, "coat": coats[i % 6], "seed": i % 6, "phase": i * 0.9})
    for i in range(5):
        if abs(i * 72 + 40 - np.degrees(2.6)) < 32:
            continue
        seats.append({"angle": i * 72 + 40, "radius": 2.75, "coat": coats[(i + 3) % 6], "seed": (i + 2) % 6, "phase": i * 1.3 + 0.5})
    m.plan["ride"] = {"at": K, "floor": floor, "radius": R0, "roof": brim, "horses": seats}
    # A step of stone all round, and the crank.
    with m.piece("socle", paint=(0.62, 0.58, 0.48), moss=1.0):
        for k in range(28):
            a = (k + 0.5) * TAU / 28
            m.box(pol(a, R0 + 0.42, 0.02), (0.62, 0.42, TAU * (R0 + 0.42) / 28 - 0.02), ASHLAR, x=vec(np.cos(a), 0, np.sin(a)), wear=float(rng.uniform(0.3, 0.7)), solid=True)
        o = pol(np.radians(200), R0 + 1.35, 0)
        o[1] = m.ground(o[0], o[2])
        with m.on("craft"):
            m.box(o + UP * 0.45, (0.55, 0.95, 0.42), VERT, PEINT, x=unit(vec(np.cos(np.radians(200)), 0, np.sin(np.radians(200)))), wear=0.5, solid=True)
            m.box(o + UP * 0.96, (0.66, 0.08, 0.52), BRUN, PEINT, x=unit(vec(np.cos(np.radians(200)), 0, np.sin(np.radians(200)))), wear=0.6)
            z = unit(vec(-np.sin(np.radians(200)), 0, np.cos(np.radians(200))))
            m.lathe(o + UP * 0.62 + z * 0.21, [(0.0, 0.06), (0.24, 0.05), (0.25, 0.0)], LAITON, METAL, 16, axis=z)
            m.rod([o + UP * 0.62 + z * 0.25, o + UP * 0.62 + z * 0.36, o + UP * 0.86 + z * 0.36], 0.018, FER, METAL, 6)
            m.rod([o + UP * 0.86 + z * 0.35, o + UP * 0.86 + z * 0.50], 0.026, BRUN, PEINT, 7)
        m.spot("manivelle", o + UP * 0.8 + z * 0.4)
    board_at = pol(np.radians(205), R0 + 2.0, 0)
    m.lamp(K + UP * 3.4, 1.6, 9.0)
    m.relic(pol(np.radians(6 * 40 + 8), R0 + 0.5, 0.26), "Bride de cuir",
            "Il manque un cheval, le septième. Sur sa bride, au poinçon : « Parti en promenade. Prière de laisser sa place. »", 70)
    m.anchor(K + UP * (brim + 3.1), pol(0.6, R0, brim + 0.3), pol(3.4, R0, brim + 0.3))
    # Two arms of wisteria on the roof.
    for a0 in (0.4, 3.9):
        for k in range(5):
            a = a0 + k * 0.17
            tips.append([pol(a, R0 + 0.1 - 0.35 * (k % 2), brim + 0.95 + 0.25 * (k % 2)), rng.uniform(0.6, 0.9)])
    m.plan["loose_tips"] = 0


def entrance(m, rng, tips, vines):
    """The gate of the fair: two painted masts, the great board, lanterns all along the alley."""
    c = m.on_ground(2.0, -32.5)
    f = unit(vec(-0.06, 0, -1))                              # it faces whoever comes down the path
    r = vec(1, 0, -0.06)
    masts = []
    with m.piece("entree"), m.on("craft"):
        for s in (-1, 1):
            o = m.on_ground(*(c + r * s * 3.4)[[0, 2]])
            for k in range(9):
                y0, y1 = 0.72 * k - 0.4, 0.72 * (k + 1) - 0.4
                m.lathe(o + UP * y0, [(0.15, 0), (0.15, y1 - y0)], (ROUGE, CREME)[k % 2], PEINT, 10)
            m.collide_box(o + UP * 3, r, UP, f, vec(0.15, 3.2, 0.15))
            m.lathe(o + UP * 6.05, [(0.0, 0.62), (0.05, 0.60), (0.17, 0.42), (0.17, 0.32), (0.06, 0.20), (0.19, 0.06), (0.19, 0.0)], OR, DORE, 12)
            m.box(o + UP * 0.2, (0.62, 0.8, 0.62), VERT, PEINT, x=r, wear=0.6, solid=True)
            masts.append(o + UP * 5.9)
        top = c + UP * 5.15
        board(m, "fete", top + f * 0.08, -r, UP, 6.4, 0.07)
        for s in (-1, 1):                                    # arched beams behind
            t = np.linspace(-1, 1, 13)
            m.rod([c + r * 3.35 * q + UP * (5.72 + 0.62 * (1 - q * q)) for q in t], 0.05, OR, DORE, 6)
        for q in np.linspace(-0.92, 0.92, 13):
            m.rod([c + r * 3.35 * q + UP * 5.6, c + r * 3.35 * q + UP * (5.72 + 0.62 * (1 - q * q))], 0.02, OR, DORE, 4)
            globe(m, c + r * 3.35 * q + UP * (5.86 + 0.62 * (1 - q * q)), 0.09, MIEL, 7, 5, own=0.3 + 0.7 * rng.random())
        m.bar(c - r * 3.4 + UP * 4.62, c + r * 3.4 + UP * 4.62, 0.10, 0.14, BRUN, PEINT, wear=0.6, solid=True)
    m.lamp(c + UP * 4.6 + f * 0.6, 1.5, 9.0)
    m.anchor(c + UP * 6.0)
    vines += cr.liana([masts[0] - UP * 6.6 - r * 0.5, masts[0] - UP * 5.0 - r * 0.15, masts[0] - UP * 2.5 + f * 0.16, masts[0] + UP * 0.05, c + UP * 6.3 - r * 1.6, c + UP * 6.4 - r * 0.2], 0.09, 0.03, 6.0, 2, 0.13, rng)
    for p, s in ((masts[0] - UP * 1.0, 0.8), (masts[0] - UP * 0.1, 1.0), (c + UP * 6.2 - r * 2.5, 1.0), (c + UP * 6.45 - r * 1.6, 0.95), (c + UP * 6.5 - r * 0.7, 0.8), (masts[0] - UP * 2.4, 0.65), (masts[0] - r * 0.6 - UP * 0.4, 0.8)):
        tips.append([p, s])
    # Poles along the alley, lanterns from one to the other.
    posts = [(-3.4, -24.5), (6.8, -23.5), (-4.2, -15.5), (6.8, -14.2), (-4.6, -5.5), (8.2, -4.4)]
    tops = []
    with m.piece("allee"):
        for k, (x, z) in enumerate(posts):
            o = m.on_ground(x, z)
            lean = vec(rng.normal() * 0.12, 0, rng.normal() * 0.12)
            with m.on("craft"):
                m.rod([o - UP * 0.4, o + UP * 4.5 + lean], 0.065, (VERT, ROUGE)[k % 2], PEINT, 8, taper=0.8)
                m.lathe(o + UP * 4.48 + lean, [(0.0, 0.26), (0.10, 0.16), (0.10, 0.08), (0.0, 0.0)], OR, DORE, 8)
            m.collide_box(o + UP * 2.2, vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.07, 2.3, 0.07))
            tops.append(o + UP * 4.4 + lean)
        a, b = masts
        for p, q, sag in ((a, tops[0], .7), (b, tops[1], .7), (tops[0], tops[1], .8), (tops[0], tops[2], .6), (tops[1], tops[3], .6), (tops[2], tops[3], .9), (tops[2], tops[4], .6),
                          (tops[3], tops[5], .7), (tops[4], tops[5], 1.0), (tops[1], tops[2], 1.1), (tops[5], RIDE + UP * 5.0 + vec(-5.0, 0, 0.6), .4), (tops[4], g3(FOOT, -5.2, 10.0, HALF + 2.0), .8), (tops[5], g3(FOOT, 5.2, 10.0, HALF + 2.0), .8)):
            festoon(m, p, q, sag)
    for x, z in ((1.6, -24.0), (1.4, -14.8), (2.0, -4.8)):
        m.lamp(m.on_ground(x, z, 3.5), 1.3, 9.0)


def pile(m, at, rng):
    """Six cans of painted tin, stacked."""
    with m.on("craft"):
        for row, n in ((0, 3), (1, 2), (2, 1)):
            for i in range(n):
                if rng.random() < 0.25 and row:
                    continue
                m.lathe(at((i - (n - 1) / 2) * 0.17, row * 0.18, rng.normal() * 0.01), [(0.0, 0.0), (0.07, 0.0), (0.07, 0.17), (0.0, 0.17)], (ROUGE, BLEU, OCRE, CREME)[int(rng.integers(4))], PEINT, 9)


def booths(m, rng, tips):
    with m.piece("stands"):
        # Barley sugar: jars, copper basin.
        at = stall(m, vec(-8.6, 0, -23.8), 8.0, 3.8, 2.3, "sucre", (MADDER, CREAM), (ROSE, CREME), torn=(2,))
        with m.on("craft"):
            for s, h, c in ((-1.4, 0.26, MIEL), (-1.12, 0.21, ROUGE), (-0.88, 0.28, CIEL), (0.9, 0.24, MIEL), (1.3, 0.28, PECHE)):
                m.lathe(at(s, 1.27, -0.98), [(0.0, 0.0), (0.085, 0.0), (0.095, 0.05), (0.09, h), (0.06, h + 0.03), (0.065, h + 0.05), (0.0, h + 0.07)], c, cr.EMAIL, 10)
            for s in (-0.5, 0.2, 1.2):
                m.lathe(at(s, 1.77, -0.98), [(0.0, 0.0), (0.10, 0.0), (0.14, 0.09), (0.13, 0.10), (0.09, 0.02), (0.0, 0.02)], IVOIRE, cr.EMAIL, 12)
            m.lathe(at(0.35, 1.03, 1.10), [(0.0, 0.02), (0.20, 0.0), (0.34, 0.14), (0.37, 0.26), (0.35, 0.26), (0.32, 0.15), (0.18, 0.03), (0.0, 0.03)], CUIVRE, METAL, 18)
            m.rod([at(0.35, 1.08, 1.10), at(0.72, 1.55, 1.18)], 0.016, BRUN, PEINT, 6)
        for i in range(8):
            with m.on("craft"):
                p = at(-1.2 + i * 0.13, 1.03, 1.05 + rng.normal() * 0.02)
                m.rod([p, p + UP * 0.26 + vec(rng.normal() * 0.02, 0, 0)], 0.012, (ROUGE, MIEL, CREME)[i % 3], cr.EMAIL, 5)
        m.lamp(at(0, 2.0, 0.2), 1.1, 6.0)
        m.thing("lanterne", at(1.55, 1.03, 1.1), 20)
        for s, y in ((-1.9, 2.9), (-1.1, 3.15), (1.9, 3.0)):
            tips.append([at(s, y, -0.9), rng.uniform(0.6, 0.85)])
        # The ducks.
        at = stall(m, vec(13.0, 0, -24.8), 184.0, 4.4, 2.6, "tir", (INDIGO, CREAM), (BLEU, OCRE), torn=(6, 7))
        with m.on("craft"):
            for row, y in ((0, 1.42), (1, 1.92)):
                m.bar(at(-1.9, y - 0.06, -0.85), at(1.9, y - 0.06, -0.85), 0.05, 0.13, (AZUR, BLEU)[row], PEINT, wear=0.5)
                teeth(m, at(1.9, y + 0.01, -0.82), at(-1.9, y + 0.01, -0.82), 14, 0.10, (CIEL, AZUR), PEINT, 0.5)
                for i in range(7):
                    if (row, i) in ((0, 2), (1, 5), (1, 1)):
                        continue
                    s = -1.65 + i * 0.55 + row * 0.12
                    # Flat tin duck: body, neck, beak.
                    o = lambda x, h: at(s + x, y + h, -0.86)
                    body = [(-0.17, 0.10), (-0.10, 0.02), (0.08, 0.02), (0.15, 0.09), (0.10, 0.15), (-0.04, 0.14)]
                    for j in range(1, 5):
                        quad(m, o(*body[0]), o(*body[j]), o(*((np.array(body[j]) + body[j + 1]) / 2)), o(*body[j + 1]), (MIEL, CREME)[i % 2], PEINT, 0.4, True)
                    quad(m, o(0.07, 0.12), o(0.15, 0.10), o(0.19, 0.27), o(0.10, 0.28), (VERT, MIEL)[i % 2], PEINT, 0.4, True)
                    quad(m, o(0.18, 0.24), o(0.26, 0.21), o(0.26, 0.225), o(0.18, 0.265), OCRE, PEINT, 0.4, True)
            for s in (-0.9, 0.5):
                m.rod([at(s, 1.07, 0.9), at(s - 0.06, 1.10, 1.75)], 0.018, FER, METAL, 6)
                m.bar(at(s, 1.06, 0.92), at(s + 0.05, 1.02, 0.55), 0.045, 0.11, BRUN, PEINT, wear=0.5)
        m.lamp(at(0, 2.1, 0.2), 1.1, 6.0)
        # The heads: cloth puppets lined up, some knocked over; half of the roof is down.
        at = stall(m, vec(-10.2, 0, -12.6), -6.0, 4.6, 2.5, "massacre", (MOSS, CREAM), (VERT, OCRE), torn=(1, 4, 5, 8), sag=0.12)
        for s in (-1.2, 0.1, 1.25):
            pile(m, lambda x, y, z, s=s: at(s + x, 1.27 + y, -0.98 + z), rng)
        with m.on("craft"):
            for i in range(5):
                s = -1.6 + i * 0.8
                if i == 3:
                    continue
                m.rod([at(s, 1.76, -0.95), at(s, 1.98, -0.95)], 0.02, BRUN, PEINT, 5)
                globe(m, at(s, 2.10, -0.95), 0.15, (PECHE, ROSE, MIEL, CREME, PECHE)[i], 9, 6, 1.15, PEINT, 0.5)
                m.lathe(at(s, 2.20, -0.95), [(0.0, 0.16), (0.10, 0.12), (0.10, 0.03), (0.20, 0.01), (0.0, 0.0)], (NOIR, ROUGE, BLEU, NOIR, VERT)[i], PEINT, 10)
            for i in range(6):
                p = at(rng.uniform(-1.6, 1.6), 1.10, 1.2 + rng.uniform(-0.1, 0.1))
                globe(m, p, 0.045, (ROUGE, CREME, BLEU)[i % 3], 7, 5, 1.0, PEINT, 0.6)
        tips.append([at(-2.2, 3.0, -0.8), 0.9])
        tips.append([at(-1.5, 3.2, -1.0), 0.8])
        # Tickets: a six-sided kiosk with its little roof.
        o = m.on_ground(9.6, 8.6)
        o = m.on_ground(-9.4, -1.6)
        n = 6
        a = np.arange(n) * TAU / n + 0.35
        q = lambda k, r, y: o + vec(np.cos(a[k % n]) * r, y, np.sin(a[k % n]) * r)
        with m.on("craft"):
            for k in range(n):
                door = k == 3
                m.bar(q(k, 0.95, -0.2), q(k, 0.95, 2.35), 0.10, 0.10, ROUGE, PEINT, wear=0.5)
                if not door:
                    for s in range(4):
                        A, B = q(k, 0.94, 0.05) + (q(k + 1, 0.94, 0.05) - q(k, 0.94, 0.05)) * (s + 0.03) / 4, q(k, 0.94, 0.05) + (q(k + 1, 0.94, 0.05) - q(k, 0.94, 0.05)) * (s + 0.97) / 4
                        quad(m, B, A, A + UP * 0.95, B + UP * 0.95, (OCRE, ROUGE)[s % 2], PEINT, 0.45 + 0.2 * rng.random(), True)
                    m.bar(q(k, 1.0, 1.03), q(k + 1, 1.0, 1.03), 0.22, 0.05, BRUN, PEINT, wear=0.6)
                    m.collide_box((q(k, 0.95, 0.5) + q(k + 1, 0.95, 0.5)) / 2, unit(q(k + 1, 1, 0) - q(k, 1, 0)), UP, unit((q(k, 1, 0) + q(k + 1, 1, 0)) / 2 - o), vec(0.48, 0.55, 0.05))
                m.bar(q(k, 0.98, 2.30), q(k + 1, 0.98, 2.30), 0.08, 0.16, OR, DORE, wear=0.4)
                teeth(m, q(k, 1.32, 2.42), q(k + 1, 1.32, 2.42), 4, 0.15, (ROUGE, CREME), PEINT, 0.45)
            gores(m, o, [(0.06, 3.55), (0.42, 3.05), (0.85, 2.72), (1.34, 2.42)], n, (ROUGE, CREME), PEINT, 0.42, 0.35)
            m.lathe(o + UP * 3.5, [(0.0, 0.5), (0.03, 0.45), (0.10, 0.32), (0.05, 0.18), (0.12, 0.06), (0.12, 0.0)], OR, DORE, 10)
        out = unit((q(0, 1, 0) + q(5, 1, 0)) / 2 - o)
        board(m, "billets", (q(5, 0.98, 2.62) + q(0, 0.98, 2.62)) / 2 + out * 0.42, np.cross(UP, out), UP, 1.25)
        m.lamp(o + UP * 2.0, 1.0, 5.0)
        m.relic((q(5, 1.02, 1.07) + q(0, 1.02, 1.07)) / 2, "Carnet du forain",
                "« Dernier soir. Trois entrées, dont deux hiboux. J’ai graissé l’axe, remonté la minuterie pour cent ans, et laissé les lampions. On ne sait jamais qui passe. »", 20)
        m.anchor(o + UP * 3.8)
    board_post(m, rng)


def board_post(m, rng):
    """Board of the roundabout, on its own two feet."""
    a = np.radians(222)
    c = RIDE + vec(np.cos(a) * 7.6, 0, np.sin(a) * 7.6)
    c[1] = m.ground(c[0], c[2])
    f = unit(vec(np.cos(a), 0, np.sin(a)))
    r = np.cross(UP, f)
    with m.piece("allee"), m.on("craft"):
        for s in (-1, 1):
            m.bar(c + r * s * 0.8 - UP * 0.3, c + r * s * 0.8 + UP * 2.1, 0.08, 0.08, ROUGE, PEINT, wear=0.6)
        board(m, "manege", c + UP * 1.75 + f * 0.05, r, UP, 1.7)


def striker(m, rng):
    """Test of strength: a mast to climb with the eyes, a bell at the top, a mallet at its foot."""
    o = m.on_ground(-17.2, -3.4)
    f = unit(vec(1, 0, -0.45))
    r = np.cross(UP, f)
    top = 6.6
    with m.piece("force"), m.on("craft"):
        m.bar(o - UP * 0.3 - f * 0.12, o + UP * (top + 0.5) - f * 0.12, 0.52, 0.10, CREME, PEINT, up=f, wear=0.42, solid=True)
        for s in (-1, 1):
            m.bar(o - UP * 0.3 - f * 0.08 + r * s * 0.29, o + UP * (top + 0.45) - f * 0.08 + r * s * 0.29, 0.07, 0.16, ROUGE, PEINT, up=f, wear=0.5)
            m.rod([o + UP * 0.8 + r * s * 0.05, o + UP * (top + 0.1) + r * s * 0.05], 0.012, LAITON, METAL, 5)
            m.bar(o + UP * 3.2 - f * 0.15, vec(o[0], m.ground(o[0], o[2]) - 0.1, o[2]) - f * 1.9 + r * s * 0.8, 0.09, 0.09, BRUN, PEINT, wear=0.6)
        for k in range(12):
            y = 1.1 + k * 0.46
            m.bar(o + UP * y - r * 0.24, o + UP * y - r * (0.24 - (0.16 if k % 3 else 0.30)), 0.012, 0.055 if k % 3 else 0.10, (BLEU, OCRE, ROUGE)[min(2, k // 4)], PEINT, wear=0.3)
        m.lathe(o + UP * (top + 0.22) + f * 0.02, [(0.0, 0.34), (0.06, 0.34), (0.12, 0.27), (0.17, 0.10), (0.26, 0.0), (0.24, 0.0), (0.0, 0.10)], LAITON, METAL, 18)
        gores(m, o + UP * (top + 0.95) - f * 0.05, [(0.03, 0.42), (0.35, 0.18), (0.62, 0.0)], 8, (ROUGE, CREME), PEINT, 0.45)
        m.box(o + UP * 0.32 + f * 0.62, (0.62, 0.46, 0.62), GRENAT, PEINT, x=f, wear=0.6, solid=True)
        m.lathe(o + UP * 0.54 + f * 0.62, [(0.0, 0.12), (0.20, 0.10), (0.22, 0.0)], FER, METAL, 16)
        # The mallet leans on the block.
        a = o + f * 1.15 + r * 0.5
        m.rod([a + UP * 0.04, a + UP * 0.80 - f * 0.30 - r * 0.12], 0.020, BRUN, PEINT, 7)
        h = a + UP * 0.10
        m.rod([h - r * 0.15, h + r * 0.15], 0.10, BRUN, PEINT, 12)
    with m.piece("palet", loose=True), m.on("craft"):
        m.lathe(vec(0, 0, 0), [(0.0, 0.10), (0.09, 0.10), (0.10, 0.0), (0.0, 0.0)], ROUGE, PEINT, 12)
    m.plan["striker"] = {"at": o + f * 0.03 + UP * 0.8, "rise": top - 0.8 + 0.12, "stand": o + f * 1.1 + UP * 0.5}
    m.anchor(o + UP * (top + 0.9))


def boats(m, rng):
    """Two swing boats under their gantry; one has a hole and a cushion of moss."""
    o = m.on_ground(-22.5, 9.5)
    d = unit(vec(0.35, 0, -1))
    r = np.cross(UP, d)
    with m.piece("balancoires"), m.on("wood"):
        for s in (-1, 1):
            for e in (-1, 1):
                p = o + r * s * 2.4 + d * e * 1.7
                m.log(vec(p[0], m.ground(p[0], p[2]) - 0.4, p[2]), o + r * s * 2.4 + UP * 4.2, 0.11, TIMBER, RAW, 8, 0.01)
        m.log(o - r * 2.9 + UP * 4.2, o + r * 2.9 + UP * 4.2, 0.12, TIMBER, RAW, 9, 0.01)
    with m.piece("barque", loose=True), m.on("craft"):
        L, W, D = 1.55, 0.52, 0.62
        x = np.linspace(-1, 1, 11)
        hull = lambda t, s, h: vec(t * L, -3.05 + D * (h ** 1.4) + 0.55 * abs(t) ** 2.4 * (0.4 + 0.6 * h), s * W * (1 - abs(t) ** 2.6) * (0.45 + 0.55 * h) + s * 0.015)
        for i in range(10):
            for s in (-1, 1):
                for j in range(4):
                    h0, h1 = j / 4, (j + 1) / 4
                    c = (ROUGE, ROUGE, CREME, BLEU)[j]
                    q = [hull(x[i], s, h0), hull(x[i + 1], s, h0), hull(x[i + 1], s, h1), hull(x[i], s, h1)]
                    quad(m, *(q if s > 0 else q[::-1]), c, PEINT, 0.45 + 0.1 * rng.random(), True)
                m.rod([hull(x[i], s, 1.0), hull(x[i + 1], s, 1.0)], 0.028, OR, DORE, 5)
        for t in (-0.45, 0.45):
            m.bar(vec(t * L, -2.72, -W * 0.8), vec(t * L, -2.72, W * 0.8), 0.26, 0.04, BRUN, PEINT, wear=0.6)
        for e in (-1, 1):
            for s in (-1, 1):
                m.rod([vec(0, 0, s * 0.30), vec(e * 0.95, -2.35, s * 0.36)], 0.020, FER, METAL, 6)
    m.plan["boats"] = [{"at": o + UP * 4.2 + r * s * 1.15, "along": d} for s in (-1, 1)]
    m.gather("herb", o + d * 2.8 + UP * 0.05)


def silhouette(m, folder, tips):
    """The wheel seen from afar, its lines thick enough to hold against the sky; its bulbs in one ring."""
    q = Place("roue", 5)
    with q.piece("loin"), q.on("craft"):
        for s in (-1, 1):
            for k in range(28):
                a0, a1 = k * TAU / 28, (k + 1) * TAU / 28
                q.bar(pin(a0, R + 0.34, s * HALF), pin(a1, R + 0.34, s * HALF), 0.42, 0.95, (ROUGE, GRENAT, CREME)[k % 3], PEINT, up=unit(pin(a0, 1.0) - pin(0, 0.0)), caps=False, wear=0.2)
                if s > 0:
                    globe(q, pin(a0, R + 1.1, 0), 0.62, MIEL, 6, 4, own=0.6)
                if k % 2 == 0:
                    q.rod([pin(a0, R - 2.3, s * HALF), pin(a0 + TAU / 14, R - 2.3, s * HALF)], 0.20, GRENAT, PEINT, 3)
            for k, a in enumerate(ANG):
                q.rod([pin(a, 0, s * HALF), pin(a, R, s * HALF)], 0.17, NOIR, PEINT, 3)
                b = TAU / COUNT * 0.5
                quad(q, pin(a, 1.0, s * HALF), pin(a + b, R * 0.30, s * HALF), pin(a, R * 0.44, s * HALF), pin(a - b, R * 0.30, s * HALF), (OCRE, ROUGE, CREME, VERT)[k % 4], PEINT, 0.3, True)
            for u in (-9.6, 9.6):
                q.bar(g3(FOOT, u, -0.6, s * (HALF + 2.45)), pt(0, 0, s * (HALF + 0.95)), 0.75, 0.75, NOIR, PEINT, caps=False, wear=0.2)
        for k, a in enumerate(ANG):
            if k in (6, 11):
                continue
            c1, c2 = PAINTS[k % 4]
            p = pin(a)
            q.box(p - UP * 1.75, (2.3, 1.5, 1.9), c1, PEINT, x=U, wear=0.2)
            gores(q, p, [(0.05, 0.2), (1.6, -0.8)], 6, (c1, c2), PEINT, 0.4, both=False)
    rng = np.random.default_rng(4)
    out = []
    for p, s in tips:
        if p[1] < 5 or rng.random() < 0.25:
            continue
        for j in range(3):
            a = rng.uniform(0, TAU)
            along = unit(vec(np.cos(a), -0.8 if j else 0.2, np.sin(a)))
            up = unit(vec(-np.sin(a), 0.3, np.cos(a)))
            out.append(spray(np.asarray(p) + rng.normal(size=3) * 0.3, along, unit(up - along * (up @ along)), 2.9 * s, int(rng.integers(4)) if j else 4 + int(rng.integers(4)), (4, 2), 0.1, 1, 1, np.asarray(p) - UP, 0.9, 0.2, rng.random()))
    col = q.merged("craft") if False else None
    box = q.pieces["loin"]
    q.parts = box["parts"]
    g = q.merged("craft")
    c = np.stack([(g["layer"] * 8 + 4) / 255, np.full(len(g["pos"]), 0.85), g["wear"], (g["tint"] * 8 + 4) / 255], 1)
    save_raw(folder, "roue_loin", {"craft": {"pos": g["pos"], "nrm": g["nrm"], "tan": g["tan"], "uv": g["uv"], "col": c, "tri": g["tri"]}, "glycine": merge(out)}, lod_over=10 ** 9)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
