"""The inhabitants of Le Refuge: owl automata of turned wood and brass, in sewn coats of felt and wool.

    python village_people.py models <raw folder> [name ...]

Each of them is made of parts that sites/refuge/people.gd puts together and moves:
    gens_<name>_corps      torso, coat, belt, scarf        origin: hips
    gens_<name>_tete       feathers, beak, eyes, hat       origin: neck
    gens_<name>_bras_g/_d  sleeve, wing, brass hand        origin: shoulder, hanging down
    gens_jambe, gens_paupiere   shared: leg from the hip down; eyelid, origin at the top of an eye
Everything faces +z. Surface "pane" = glass of the eyes (oeil.gdshader), UV = -1..1 over the disc.
"""
import math
import sys

import numpy as np
from shapely.geometry import Polygon

import village_kit as V
from ruinlib import UP, rot, unit, vec
from village_kit import TAU, Town, main

X, Z = vec(1, 0, 0), vec(0, 0, 1)
HIP, NECK, SHOULDER = 0.30, 0.50, vec(0.185, 0.395, 0.0)      # read by people.gd: keep them in step
EYE = vec(0.088, 0.205, 0.158)
EYE_R, LID = 0.064, 0.069

# coat, lining, feathers (dark, warm), face, scarf, belly, build (width, height), tufts, hat, extras
PEOPLE = {
    "mira": dict(coat=V.FIR, trim=V.BRASS, dark=V.UMBER, warm=V.HONEY, face=V.IVORY, scarf=V.CELADON, wide=1.0, tufts=0.7, hat="paille", apron=V.FLAX, bag=True, hem=0.20, cloth=V.FELT),
    "basile": dict(coat=V.RUST, trim=V.COPPER, dark=V.SOOT, warm=V.UMBER, face=V.OCHRE, scarf=V.ORANGE, wide=1.20, tufts=1.0, hat="lunettes", apron=V.UMBER, leather=True, hem=0.08, cloth=V.TWEED),
    "sol": dict(coat=V.AZURE, trim=V.BRASS, dark=V.INK, warm=V.SILVER, face=V.CHALK, scarf=V.SAFFRON, wide=0.88, tufts=0.5, hat="casquette", bag=True, hem=0.12, cloth=V.FELT),
    "anouk": dict(coat=V.PETROL, trim=V.COPPER, dark=V.HONEY, warm=V.OCHRE, face=V.CHALK, scarf=V.MADDER, wide=0.95, tufts=0.0, hat="besicles", hem=0.24, cloth=V.FELT),
    "eloi": dict(coat=V.MADDER, trim=V.BRASS, dark=V.UMBER, warm=V.CLAY, face=V.CREAM, scarf=V.FLAX, wide=1.24, tufts=0.6, hat="toque", apron=V.CHALK, hem=0.10, cloth=V.FELT),
    "salome": dict(coat=V.PLUM, trim=V.BRASS, dark=V.SILVER, warm=V.CHALK, face=V.IVORY, scarf=V.ROSE, wide=0.98, tufts=0.3, hat="chale", hem=0.27, cloth=V.FELT),
    "tao": dict(coat=V.SAFFRON, trim=V.IRON, dark=V.INK, warm=V.UMBER, face=V.FLAX, scarf=V.PETROL, wide=0.92, tufts=0.9, hat="bonnet", hem=0.12, cloth=V.TWEED),
    "lison": dict(coat=V.HONEY, trim=V.BRASS, dark=V.RUST, warm=V.ORANGE, face=V.IVORY, scarf=V.FIR, wide=0.90, tufts=0.8, hat="foulard", apron=V.ASHBLUE, hem=0.18, cloth=V.FELT),
}


def feathers(m, c, n, d, l, w, tint, layer=V.OAK, surf=None, curl=0.12, move=None):
    """Carved feathers: c roots (k, 3), n outward normals, d directions, l lengths, w widths, one tint each."""
    c, n, d = (np.asarray(q, float).reshape(-1, 3) for q in (c, n, d))
    k = max(len(c), len(d), len(n))
    c, n, d = np.broadcast_to(c, (k, 3)), unit(np.broadcast_to(n, (k, 3))), unit(np.broadcast_to(d, (k, 3)))
    d = unit(d - n * np.sum(d * n, 1, keepdims=True))
    x = np.cross(d, n)
    l, w = (np.broadcast_to(np.asarray(q, float), (k,))[:, None] for q in (l, w))
    # spine, then the outline from the left root round the tip
    along = [0.50, 0.0, 0.52, 0.86, 1.0, 0.86, 0.52, 0.0]
    side = [0.0, -0.32, -0.50, -0.34, 0.0, 0.34, 0.50, 0.32]
    rise = [0.20, 0.05, 0.02, -0.02, 0.0, -0.02, 0.02, 0.05]
    p = np.stack([c + d * l * a + x * w * s + n * (w * r + l * curl * (a * a - a * 0.6)) for a, s, r in zip(along, side, rise)], 1)
    nn = np.stack([unit(n + x * s * 1.1 - d * (a - 0.4) * 0.35) for a, s in zip(along, side)], 1)
    base = m.rng.random((k, 1)) * 3
    uv = np.stack([np.array(side)[None] * w + base, np.array(along)[None] * l + base * 1.7], -1)
    tri = (np.arange(k)[:, None, None] * 8 + np.array([[0, i, i + 1] for i in range(1, 7)])[None]).reshape(-1, 3)
    q = p.reshape(-1, 3)
    if np.sum(np.cross(q[tri[:, 1]] - q[tri[:, 0]], q[tri[:, 2]] - q[tri[:, 0]]) * nn.reshape(-1, 3)[tri[:, 0]]) < 0:
        tri = tri[:, ::-1]
    tone = np.repeat(m.rng.random(k), 8) if move is None else np.tile(np.array(along) * move, k)
    m.add(q, nn.reshape(-1, 3), uv.reshape(-1, 2), layer, tri, tone, np.repeat(np.broadcast_to(np.asarray(tint), (k,)), 8), tan=np.repeat(x, 8, 0), surf=surf)


def sweep(m, pts, radii, layer, tint, sides=10, surf=None, flat=1.0, wind=0.3):
    """Smooth tube of changing radius, closed at its far end by its own taper."""
    pts, radii = np.asarray(pts, float), np.asarray(radii, float)
    d = unit(np.gradient(pts, axis=0))
    x = unit(np.cross(d, Z + 0.001))
    y = np.cross(d, x)
    a = np.linspace(0, TAU, sides + 1)
    P = pts[:, None] + (np.cos(a)[None, :, None] * x[:, None] + np.sin(a)[None, :, None] * y[:, None] * flat) * radii[:, None, None]
    n = np.cos(a)[None, :, None] * x[:, None] + np.sin(a)[None, :, None] * y[:, None]
    m._grid(P, n, layer, tint, 1)
    if surf:
        q = m.parts[m.target].pop()
        q["wear"][:] = wind
        m.parts[surf].append(q)


# ---------------------------------------------------------------- body

def girth(y, wide):
    """Radius of the turned body at the height y above the hips."""
    return wide * np.interp(y, [-0.12, -0.06, 0.04, 0.14, 0.28, 0.40, 0.48, 0.54], [0.09, 0.165, 0.212, 0.222, 0.200, 0.158, 0.112, 0.085])


def corps(who):
    q = PEOPLE[who]

    def make(out):
        m = Town(300 + list(PEOPLE).index(who))
        r, wide = m.rng, q["wide"]
        ys = [-0.12, -0.06, 0.04, 0.14, 0.28, 0.40, 0.48, 0.54]
        m.turned((0, 0, 0), [(0.001, -0.13)] + [(float(girth(y, wide)) - 0.012, y) for y in ys], V.UMBER, V.OAK, 20)
        for y in (-0.075, 0.485):
            g = float(girth(y, wide))
            m.turned((0, y - 0.012, 0), [(g - 0.01, 0), (g + 0.004, 0.004), (g + 0.004, 0.020), (g - 0.01, 0.024)], V.BRASS, V.METAL, 22)
        # Breast feathers in the opening of the coat.
        for j, y in enumerate(np.arange(0.47, -0.02, -0.052)):
            g = float(girth(y, wide)) + 0.002
            a = np.arange(-0.80, 0.81, 0.21) + (j % 2) * 0.10
            n = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
            feathers(m, n * g + UP * y, n + UP * 0.12, -UP, 0.085, 0.066, np.where(r.random(len(a)) < 0.75, q["face"], q["warm"]), V.FELT)
        # Coat: open in front, flaring in soft folds below the belt.
        a0, low = 0.50, -q["hem"]
        A = np.linspace(a0, TAU - a0, 45)
        H = np.concatenate([np.linspace(0.485, 0.08, 7), np.linspace(0.04, low, 7)])
        P = np.zeros((len(A), len(H), 3))
        for j, y in enumerate(H):
            t = max(0.0, (0.06 - y) / (0.06 - low))
            waist = 0.012 * math.exp(-((y - 0.06) / 0.05) ** 2)
            g = float(girth(max(y, 0.04), wide)) + 0.020 - waist + 0.085 * t ** 1.2
            fold = 0.020 * t * np.sin(A * 9 + 0.6 * np.sin(A * 2))
            P[:, j] = np.stack([np.sin(A) * (g + fold), np.full(len(A), y), np.cos(A) * (g + fold) * 0.97], 1)
            P[:, j, 1] += 0.012 * t * np.cos(A * 9)
        sway = np.clip((0.02 - H) / max(0.05, 0.02 - low), 0, 1) * 0.45
        m.sheet(P, q["cloth"], q["coat"], sway[None, :] * np.ones((len(A), 1)))
        # Trim along the fronts and the hem, visible stitches, two rows of buttons.
        for edge in (P[0], P[-1]):
            m.tube(edge + unit(edge * [1, 0, 1]) * 0.003, 0.007, q["trim"] if q["trim"] != V.IRON else V.INK, V.LEATHER, 6)
        m.tube(P[:, -1], 0.006, q["scarf"], V.FELT, 6)
        for s, col in ((1, 2), (-1, -3)):
            for j in range(1, 9):
                p, k = P[col, j], unit(P[col, j] * [1, 0, 1])
                m.tube([p + k * 0.003 + UP * 0.012, p + k * 0.006, p + k * 0.003 - UP * 0.012], 0.0022, V.FLAX, V.LINEN, 3)
                if j in (1, 3, 5):
                    m.turned(p + k * 0.004 + np.cross(UP, k) * s * 0.022, [(0.017, 0), (0.019, 0.004), (0.014, 0.009), (0.001, 0.007)], V.BRASS, V.METAL, 10, axis=k)
        # Collar, turned down.
        c = np.linspace(a0 * 0.85, TAU - a0 * 0.85, 25)
        g = float(girth(0.47, wide))
        C = np.array([[(math.sin(a) * (g + 0.02 + 0.050 * v), 0.505 + 0.035 * math.sin(v * 2.6) - 0.055 * v * v, math.cos(a) * (g + 0.02 + 0.050 * v)) for v in np.linspace(0, 1, 5)] for a in c])
        m.sheet(C, V.TWEED if q["cloth"] == V.FELT else V.FELT, q["warm"], 0.0)
        # Belt and buckle.
        g = float(girth(0.06, wide)) + 0.014
        m.turned((0, 0.038, 0), [(g, 0), (g + 0.010, 0.004), (g + 0.010, 0.040), (g, 0.044)], V.UMBER, V.LEATHER, 28)
        m.turned((0, 0.060, g + 0.004), [(0.030, 0), (0.036, 0.006), (0.030, 0.012), (0.022, 0.012), (0.020, 0.004)], V.BRASS, V.METAL, 16, axis=Z)
        m.beam((0, 0.040, g + 0.014), (0, 0.080, g + 0.014), 0.006, 0.006, V.BRASS, V.METAL, jitter=0)
        # Scarf: two loose loops, one end over the shoulder.
        for j, (y, rr, tilt) in enumerate(((0.505, 0.125, 0.10), (0.545, 0.108, -0.12))):
            t = np.linspace(0, TAU, 21)
            ring = np.stack([np.sin(t) * rr * (0.8 + 0.2 * wide), y + tilt * 0.25 * np.cos(t) + 0.006 * np.sin(5 * t), np.cos(t) * rr], 1)
            sweep(m, ring, 0.030 + 0.004 * np.sin(t * 7), V.TWEED, q["scarf"], 8)
        s = 1 if ord(who[0]) % 2 else -1
        E = np.array([[(s * (0.075 + 0.030 * v) + (u - 0.5) * 0.085, 0.52 - 0.33 * v, float(girth(0.52 - 0.33 * v, wide)) + 0.052 + 0.014 * math.sin(u * 3.1)) for v in np.linspace(0, 1, 8)] for u in np.linspace(0, 1, 5)])
        m.sheet(E, V.TWEED, q["scarf"], np.linspace(0, 0.55, 8)[None] * np.ones((5, 1)))
        for i in range(7):
            p = E[0, -1] + (E[-1, -1] - E[0, -1]) * (i + 0.5) / 7
            m.tube([p, p - UP * 0.035 + X * r.uniform(-0.005, 0.005)], 0.0035, q["scarf"], V.TWEED, 4, 0.5)
        # Tail feathers under the hem.
        a = np.linspace(-0.55, 0.55, 7)
        feathers(m, np.stack([np.sin(a) * 0.12, np.full(7, -0.02), -np.cos(a) * 0.17], 1) * [wide, 1, wide], np.stack([np.sin(a) * 0.3, 0 * a + 0.45, -np.cos(a)], 1),
                 np.stack([np.sin(a) * 0.5, 0 * a - 0.9, -0.55 + 0 * a], 1), 0.30, 0.075, [q["dark"], q["warm"]] * 3 + [q["dark"]], V.OAK, "cloth", move=0.1)
        if q.get("apron"):
            leather = q.get("leather")
            g = lambda y: float(girth(max(y, 0.03), wide)) + 0.036 + 0.07 * max(0.0, 0.05 - y) / 0.25
            top, foot = (0.40, -0.17) if leather else (0.045, -0.20)
            W = np.array([[(math.sin(b) * g(y), y, math.cos(b) * g(y)) for y in np.linspace(top, foot, 9)] for b in np.linspace(-0.62, 0.62, 11)])
            m.sheet(W, V.LEATHER if leather else V.LINEN, q["apron"], np.clip(np.linspace(-0.4, 0.35, 9), 0, 1)[None] * np.ones((11, 1)))
            if leather:
                for e in (0, -1):
                    m.tube([W[e, 0], W[e, 0] * [0.75, 1, 0.8] + UP * 0.09, vec(W[e, 0][0] * 0.4, 0.53, -0.03)], 0.007, V.UMBER, V.LEATHER, 5)
                for j, h in enumerate((0.0, 0.03, 0.06)):
                    m.tube([(0.10 + h, 0.05, g(0.05) - 0.004), (0.10 + h, 0.15 + 0.01 * j, g(0.12) - 0.004)], 0.006, (V.IRON, V.BRASS, V.HONEY)[j], V.METAL, 6)
            else:
                m.cube((0.0, -0.06, g(-0.06) + 0.004), (0.13, 0.085, 0.006), V.LINEN, q["apron"], bevel=0.003)
        if q.get("bag"):
            # Satchel on the hip, its strap across the chest.
            h = vec(-wide * 0.235, -0.045, 0.05)
            m.cube(h, (0.075, 0.16, 0.20), V.LEATHER, V.HONEY, bevel=0.018, grain=2)
            m.cube(h + vec(-0.020, 0.030, 0), (0.050, 0.115, 0.212), V.LEATHER, V.UMBER, bevel=0.016, grain=2)
            m.turned(h + vec(-0.044, -0.015, 0), [(0.014, 0), (0.012, 0.006), (0.001, 0.008)], V.BRASS, V.METAL, 8, axis=-X)
            strap = []
            for t in np.linspace(0, 1, 13):
                a = -1.45 + 2.35 * t
                y = 0.02 + 0.44 * t
                g = float(girth(y, wide)) + 0.032
                strap.append((math.sin(a) * g, y, math.cos(a) * g))
            strap = np.array(strap)
            k = unit(strap * [1, 0, 1])
            d = unit(np.gradient(strap, axis=0))
            w = np.cross(k, d) * 0.016
            m.sheet(np.stack([strap - w, strap + w]), V.LEATHER, V.UMBER, 0.0)
            back = [(math.sin(a) * (float(girth(y, wide)) + 0.032), y, math.cos(a) * (float(girth(y, wide)) + 0.032)) for a, y in zip(np.linspace(0.9, 4.6, 12), np.linspace(0.46, 0.02, 12))]
            back = np.array(back)
            w = np.cross(unit(back * [1, 0, 1]), unit(np.gradient(back, axis=0))) * 0.016
            m.sheet(np.stack([back - w, back + w]), V.LEATHER, V.UMBER, 0.0)
        if who == "salome":
            # Long shawl over the shoulders, fringed.
            A2 = np.linspace(0.75, TAU - 0.75, 29)
            S = np.array([[(math.sin(a) * (float(girth(0.44 - 0.30 * v, wide)) + 0.050 + 0.055 * v), 0.50 - (0.24 + 0.14 * abs(math.sin(a / 2)) ** 3) * v, math.cos(a) * (float(girth(0.44 - 0.30 * v, wide)) + 0.050 + 0.055 * v)) for v in np.linspace(0, 1, 7)] for a in A2])
            m.sheet(S, V.TWEED, V.ROSE, np.linspace(0, 0.35, 7)[None] * np.ones((29, 1)))
            for p in S[::1, -1]:
                m.tube([p, p - UP * 0.04], 0.003, V.IVORY, V.TWEED, 3, 0.5)
        m.finish(out, f"gens_{who}_corps", 24, False)
    return make


# ---------------------------------------------------------------- head

def tete(who):
    q = PEOPLE[who]

    def make(out):
        m = Town(330 + list(PEOPLE).index(who))
        r = m.rng
        c, R = vec(0, 0.19, 0), vec(0.200, 0.190, 0.175)
        barn = q["tufts"] == 0
        # Skull, then rows of carved feathers from the neck up to the crown.
        t = np.linspace(0, math.pi, 13)
        m.turned(c, [(max(0.001, R[0] * 0.95 * math.sin(a)), -R[1] * 0.95 * math.cos(a)) for a in t], q["dark"], V.OAK, 18, squash=0.88)
        for j, el in enumerate(np.linspace(-1.05, 1.36, 11)):
            k = max(5, int(21 * math.cos(el)) + 3)
            a = np.arange(k) * TAU / k + (j % 2) * math.pi / k + 0.13
            n = np.stack([np.cos(el) * np.sin(a), np.full(k, math.sin(el)), np.cos(el) * np.cos(a)], 1)
            p = c + n * R
            face = (n[:, 2] > 0.72) & (abs(n[:, 1]) < 0.62)            # left to the facial disc
            n, p, a = n[~face], p[~face], a[~face]
            d = np.stack([0 * a, 0 * a - 1, -0.55 + 0 * a], 1) if el > 0.7 else np.tile(-UP + vec(0, 0, -0.2), (len(a), 1))
            pick = np.where(r.random(len(a)) < 0.30 + 0.25 * (j % 2), q["warm"], q["dark"])
            feathers(m, p - unit(d) * 0.03, n / R * 0.2, d, r.uniform(0.085, 0.105, len(a)), 0.062, pick)
        # Facial disc: two dishes of small feathers around the eyes, a dark rim, pale brows between.
        for s in (-1, 1):
            e = EYE * [s, 1, 1]
            ax = unit(vec(s * 0.30, 0.03, 1))
            u, v = unit(np.cross(UP, ax)), None
            v = np.cross(ax, u)
            for ring, (r0, l, w, k, tint, layer, lift) in enumerate(((0.093, 0.050, 0.030, 26, q["dark"], V.OAK, -0.030), (0.070, 0.062, 0.030, 24, q["warm"] if not barn else V.CHALK, V.FELT, -0.018), (0.052, 0.052, 0.026, 22, q["face"], V.FELT, -0.006))):
                a = np.arange(k) * TAU / k + ring * 0.1
                rad = np.cos(a)[:, None] * u + np.sin(a)[:, None] * v
                keep = (e + rad * (r0 + l * 0.7))[:, 0] * s > 0.004          # nothing crosses the ridge of the beak
                rad = rad[keep]
                feathers(m, e + rad * r0 + ax * lift, ax + rad * 0.35, rad - ax * 0.25, l * r.uniform(0.9, 1.1, len(rad)), w, tint, layer, curl=-0.10)
            # Brass socket and glass eye.
            m.turned(e - ax * 0.018, [(EYE_R + 0.001, 0), (EYE_R + 0.014, 0.004), (EYE_R + 0.016, 0.018), (EYE_R + 0.008, 0.027), (EYE_R - 0.002, 0.024)], V.BRASS, V.METAL, 26, axis=ax)
            m.turned(e - ax * 0.020, [(EYE_R + 0.030, 0), (EYE_R + 0.028, 0.008), (EYE_R + 0.014, 0.010)], V.COPPER, V.METAL, 26, axis=ax)
            rr, k = np.linspace(0, 1, 7), 24
            P, N, W = [], [], []
            for f in rr:
                for i in range(k):
                    a = i * TAU / k
                    P.append(e + (u * math.cos(a) + v * math.sin(a)) * EYE_R * f + ax * 0.030 * (1 - f * f))
                    N.append(ax + (u * math.cos(a) + v * math.sin(a)) * f * 0.85)
                    W.append((math.cos(a) * f, -math.sin(a) * f))
            tri = [[i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k] for i in range(6) for j in range(k)] + [[i * k + j, (i + 1) * k + (j + 1) % k, (i + 1) * k + j] for i in range(6) for j in range(k)]
            tri = np.array(tri)
            P = np.array(P)
            if np.sum(np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]) @ ax) < 0:
                tri = tri[:, ::-1]
            m.add(P, N, W, 0, tri, 0.5, q["warm"], tan=u, surf="pane")
            # Brow: long feathers sweeping up into the ear tufts.
            if not barn:
                k = 6
                b = np.linspace(0, 1, k)
                p = np.stack([s * (0.040 + 0.080 * b), 0.272 + 0.040 * b, 0.158 - 0.030 * b], 1)
                d = np.stack([s * (0.75 - 0.15 * b), 0.55 + 0.45 * b, -0.20 - 0.15 * b], 1)
                feathers(m, p, vec(0, 0.35, 1), d, 0.070 + 0.090 * q["tufts"] * b, 0.034, [q["face"], q["warm"]] * 3, V.OAK, "cloth", move=0.0)
                tip = vec(s * 0.130, 0.330, 0.060)
                for i in range(4):
                    feathers(m, tip + vec(s * 0.012 * i, -0.012 * i, -0.012 * i), vec(s * 0.2, 0.2, 1), vec(s * (0.40 + 0.12 * i), 1, -0.15), 0.06 + 0.10 * q["tufts"] * (1 - i * 0.17), 0.040, q["dark"] if i % 2 else q["warm"], V.OAK, "cloth", move=0.0)
        # Beak: brass, hooked, with its little bristles.
        path = [vec(0, 0.200, 0.172), vec(0, 0.178, 0.206), vec(0, 0.142, 0.218), vec(0, 0.108, 0.200)]
        size = [(0.015, 0.012), (0.024, 0.020), (0.019, 0.017), (0.003, 0.003)]
        for i in range(3):
            K = []
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for j in (i, i + 1):
                        d = unit(path[min(j + 1, 3)] - path[max(j - 1, 0)])
                        K.append(path[j] + X * sx * size[j][0] * (1.0 if sy < 0 else 0.55) + np.cross(d, X) * -sy * size[j][1])
            m.hexa(K, V.METAL, V.BRASS, 0.004, plain=False, uv0=(0.3, 0.2 * i))
        for s in (-1, 1):
            a = np.linspace(0.2, 1.3, 5)
            feathers(m, np.stack([s * (0.016 + 0 * a), 0.165 - 0.012 * np.arange(5), 0.180 + 0 * a], 1), vec(s * 0.5, 0, 1), np.stack([s * np.cos(a), -np.sin(a) * 1.4, 0.3 + 0 * a], 1), 0.045, 0.016, q["face"], V.FELT)
        # Ruff hiding the neck.
        k = 22
        a = np.arange(k) * TAU / k
        n = np.stack([np.sin(a), 0 * a + 0.1, np.cos(a)], 1)
        feathers(m, n * [0.125, 1, 0.115] + UP * 0.035, n, -UP + n * 0.35, 0.085, 0.055, np.where(np.arange(k) % 2, q["warm"], q["face"]))
        HATS[q["hat"]](m, q, c, R)
        m.finish(out, f"gens_{who}_tete", 28, False)
    return make


def rings(m, tint, glass=False, r=0.082, lift=0.030, half=False):
    """Spectacle rims in front of both eyes, bridge and side arms."""
    for s in (-1, 1):
        e, ax = EYE * [s, 1, 1], unit(vec(s * 0.30, 0.03, 1))
        u = unit(np.cross(UP, ax))
        v = np.cross(ax, u)
        t = np.linspace(math.pi, TAU, 13) if half else np.linspace(0, TAU, 25)
        p = e + ax * lift - UP * (0.020 if half else 0)
        m.tube(p + np.cos(t)[:, None] * u * r + np.sin(t)[:, None] * v * r, 0.0042, tint, V.METAL, 6)
        if half:
            m.tube([p - u * r, p + u * r], 0.0036, tint, V.METAL, 6)
        side = p + u * r * s
        m.tube([side, side * [1.18, 1, 0.55], (s * 0.198, 0.215, -0.02)], 0.0040, tint, V.METAL, 5)
    m.tube([(-0.020, 0.215, 0.205), (0, 0.226, 0.214), (0.020, 0.215, 0.205)], 0.0045, tint, V.METAL, 6)


def hat_paille(m, q, c, R):
    """Straw hat with a ribbon and three flowers: Mira."""
    b = vec(0, 0.325, -0.015)
    m.turned(b, [(0.292, -0.030), (0.288, -0.018), (0.210, 0.012), (0.158, 0.022), (0.150, 0.060), (0.128, 0.112), (0.070, 0.136), (0.001, 0.140)], V.HONEY, V.LINEN, 26, squash=0.95)
    m.turned(b, [(0.150, 0.016), (0.205, 0.006), (0.284, -0.026), (0.290, -0.032)], V.UMBER, V.LINEN, 26, squash=0.95)
    m.turned(b + UP * 0.026, [(0.158, 0), (0.160, 0.030), (0.152, 0.034)], V.CELADON, V.FELT, 24, squash=0.95)
    for i, t in enumerate((V.ROSE, V.IVORY, V.PLUM, V.SAFFRON)):
        a = 0.5 + i * 0.30
        p = b + vec(math.sin(a) * 0.165, 0.045 + 0.012 * (i % 2), math.cos(a) * 0.158)
        n = unit(vec(math.sin(a), 0.5, math.cos(a)))
        m.flowers([p + n * 0.012], [n], t, 0.042, 6, 0.1)
        m.leaves([p, p, p], [n + vec(0.4, 0, 0), n - vec(0.4, 0, 0), n + UP], V.LEAFY, 0.055, 0.1)


def hat_lunettes(m, q, c, R):
    """Smith's goggles pushed up on the forehead, strap round the head: Basile."""
    m.turned(vec(0, 0.268, -0.005), [(0.196, 0), (0.202, 0.004), (0.196, 0.034), (0.188, 0.037)], V.UMBER, V.LEATHER, 26, squash=0.90)
    for s in (-1, 1):
        ax = unit(vec(s * 0.28, 0.62, 1))
        p = vec(s * 0.062, 0.302, 0.150)
        m.turned(p, [(0.046, -0.02), (0.052, 0), (0.052, 0.020), (0.044, 0.028), (0.040, 0.022)], V.COPPER, V.METAL, 18, axis=ax)
        m.turned(p, [(0.041, 0.018), (0.026, 0.024), (0.001, 0.026)], V.INK, V.METAL, 16, axis=ax)
    m.beam((-0.016, 0.312, 0.180), (0.016, 0.312, 0.180), 0.012, 0.010, V.COPPER, V.METAL, jitter=0)


def hat_casquette(m, q, c, R):
    """Postal cap with a brass badge: Sol."""
    b = vec(0, 0.318, -0.012)
    m.turned(b, [(0.160, -0.012), (0.166, 0.0), (0.166, 0.034), (0.196, 0.066), (0.192, 0.088), (0.120, 0.104), (0.001, 0.108)], V.NIGHT, V.FELT, 24, squash=0.95)
    m.turned(b, [(0.168, 0.004), (0.170, 0.026), (0.166, 0.030)], V.SAFFRON, V.FELT, 24, squash=0.95)
    P = np.array([[(math.sin(a) * (0.160 + 0.075 * v * math.cos(a) ** 0.5), 0.318 + 0.004 - 0.034 * v * v, -0.012 + math.cos(a) * (0.152 + 0.085 * v)) for v in np.linspace(0, 1, 5)] for a in np.linspace(-1.05, 1.05, 13)])
    m.sheet(P, V.LEATHER, V.INK, 0.0)
    m.turned(b + vec(0, 0.050, 0.172), [(0.026, 0), (0.028, 0.004), (0.018, 0.010), (0.001, 0.012)], V.BRASS, V.METAL, 12, axis=unit(vec(0, 0.15, 1)))


def hat_besicles(m, q, c, R):
    """Large copper spectacles, a pencil behind the ear: Anouk."""
    rings(m, V.COPPER)
    m.tube([(0.196, 0.250, 0.055), (0.186, 0.262, -0.10)], 0.0065, V.SAFFRON, V.PAINT, 6)
    m.tube([(0.1968, 0.249, 0.066), (0.196, 0.250, 0.055)], 0.0055, V.INK, V.METAL, 6)


def hat_toque(m, q, c, R):
    """Innkeeper's soft cap, and a moustache of down: Éloi."""
    b = vec(0, 0.322, -0.010)
    m.turned(b, [(0.150, -0.012), (0.156, 0.0), (0.156, 0.040), (0.150, 0.045)], V.CHALK, V.LINEN, 24)
    t = np.linspace(0, TAU, 37)
    prof = [(0.148, 0.040), (0.190, 0.075), (0.196, 0.110), (0.150, 0.145), (0.060, 0.155), (0.004, 0.150)]
    P = np.array([[(math.sin(a) * rr * (1 + 0.055 * math.sin(a * 9)) + 0.018 * (h > 0.08), b[1] + h, b[2] + math.cos(a) * rr * (1 + 0.055 * math.sin(a * 9))) for rr, h in prof] for a in t])
    m.sheet(P, V.LINEN, V.CHALK, 0.0)
    for s in (-1, 1):
        k = 7
        d = np.stack([s * np.linspace(0.4, 1.2, k), -np.linspace(0.9, 0.25, k), 0.25 + 0 * np.arange(k)], 1)
        feathers(m, np.stack([np.full(k, s * 0.012), 0.132 + 0.004 * np.arange(k), np.full(k, 0.196)], 1), vec(s * 0.2, 0.2, 1), d, 0.085, 0.024, V.CHALK, V.FELT)


def hat_chale(m, q, c, R):
    """Half-moon spectacles on their chain, a comb of brass: Salomé."""
    rings(m, V.BRASS, half=True, r=0.066, lift=0.034)
    for s in (-1, 1):
        t = np.linspace(0, 1, 11)
        m.tube(np.stack([s * (0.198 - 0.03 * t), 0.215 - 0.24 * np.sin(t * math.pi * 0.62), -0.02 - 0.10 * t], 1), 0.0022, V.BRASS, V.METAL, 4)
    b = vec(0, 0.365, -0.035)
    for i in range(7):
        a = (i - 3) * 0.21
        m.turned(b + vec(math.sin(a) * 0.075, 0, 0), [(0.0045, -0.03), (0.0045, 0.045 + 0.012 * math.cos(a * 2)), (0.011, 0.055 + 0.012 * math.cos(a * 2)), (0.001, 0.075 + 0.012 * math.cos(a * 2))], V.BRASS, V.METAL, 7, axis=unit(vec(math.sin(a), 1, -0.35)))
    m.tube([b + vec(x, 0.006 - 2.0 * x * x, 0) for x in np.linspace(-0.075, 0.075, 7)], 0.008, V.BRASS, V.METAL, 6)


def hat_bonnet(m, q, c, R):
    """Knitted cap with a pompom: Tao."""
    b = vec(0, 0.285, -0.022)
    m.turned(b, [(0.186, -0.008), (0.196, 0.004), (0.194, 0.040), (0.184, 0.046)], V.MADDER, V.TWEED, 26, squash=0.92)
    m.turned(b, [(0.184, 0.040), (0.176, 0.078), (0.140, 0.122), (0.085, 0.152), (0.020, 0.168), (0.001, 0.168)], V.PETROL, V.TWEED, 26, squash=0.92)
    n = unit(m.rng.normal(size=(90, 3)))
    feathers(m, b + UP * 0.190 + n * 0.012, np.cross(n, vec(0.3, 0.7, 0.2)), n, 0.036, 0.018, np.where(m.rng.random(90) < 0.6, V.IVORY, V.SAFFRON), V.TWEED, "cloth", move=0.0)


def hat_foulard(m, q, c, R):
    """Kerchief knotted behind, a sprig of flowers: Lison."""
    P = []
    for a in np.linspace(-1.75, 1.75, 21):
        row = []
        for v in np.linspace(0, 1, 9):
            el = 0.52 + 1.02 * v if abs(a) < 1.4 else 0.40 + 1.14 * v
            n = vec(math.cos(el) * math.sin(a), math.sin(el), math.cos(el) * math.cos(a) - 0.20 * v)
            row.append(c + n * (R + 0.022))
        P.append(row)
    m.sheet(np.array(P), V.LINEN, V.MADDER, 0.0)
    m.tube(np.array(P)[:, 0], 0.009, V.MADDER, V.LINEN, 6)
    for s in (-1, 1):
        E = np.array([[(s * (0.02 + 0.09 * v) + (u - 0.5) * 0.05, 0.235 - 0.13 * v, -0.205 - 0.03 * v) for v in np.linspace(0, 1, 5)] for u in (0, 0.5, 1)])
        m.sheet(E, V.LINEN, V.MADDER, np.linspace(0, 0.5, 5)[None] * np.ones((3, 1)))
    for i in range(3):
        p = vec(-0.150 + 0.016 * i, 0.300 + 0.022 * i, 0.075)
        m.flowers([p], [unit(vec(-0.8, 0.5, 0.7))], (V.IVORY, V.SAFFRON, V.IVORY)[i], 0.032, 7, 0.1)
        m.leaves([p, p], [vec(-1, 0.2, 0.3), vec(-0.6, 0.9, 0.3)], V.LEAFY, 0.045, 0.1)


HATS = {"paille": hat_paille, "lunettes": hat_lunettes, "casquette": hat_casquette, "besicles": hat_besicles, "toque": hat_toque, "chale": hat_chale, "bonnet": hat_bonnet, "foulard": hat_foulard}


# ---------------------------------------------------------------- limbs

GRIP = vec(0.030, -0.335, 0.115)                     # middle of the closed hand, read by people.gd


def bras(who, s):
    q = PEOPLE[who]

    def make(out):
        """Right arm for s = -1 (the owl looks towards +z, its right hand is on the -x side)."""
        m = Town(360 + 2 * list(PEOPLE).index(who) + (s > 0))
        r = m.rng
        path = np.array([(0, 0.010, 0), (s * 0.030, -0.045, 0.002), (s * 0.044, -0.120, 0.006), (s * 0.044, -0.200, 0.022), (s * 0.038, -0.262, 0.058), (s * 0.032, -0.304, 0.092)])
        sweep(m, path, [0.050, 0.064, 0.060, 0.054, 0.054, 0.060], q["cloth"], q["coat"], 12, "cloth", wind=0.0)
        m.turned(path[0] - vec(s * 0.004, 0.004, 0), [(0.001, 0.052), (0.040, 0.040), (0.056, 0.012), (0.050, -0.02)], q["trim"] if q["trim"] != V.IRON else V.COPPER, V.METAL, 14)
        d = unit(path[-1] - path[-2])
        m.turned(path[-1] - d * 0.012, [(0.060, 0), (0.066, 0.004), (0.066, 0.018), (0.058, 0.022)], q["scarf"], V.FELT, 14, axis=d)
        # Wing: three ranks of long feathers along the back of the sleeve.
        t = np.linspace(0.06, 0.92, 9)
        run = np.linspace(0, 1, len(path))
        at = lambda u: np.stack([np.interp(u, run, path[:, i]) for i in range(3)], 1)
        for k, (l0, l1, out_, tint) in enumerate(((0.16, 0.25, 0.018, q["dark"]), (0.12, 0.17, 0.034, q["warm"]), (0.08, 0.10, 0.046, q["dark"]))):
            p = at(t) + np.stack([np.full(9, s * out_), 0 * t, -0.030 - 0 * t], 1)
            dirs = np.stack([np.full(9, s * 0.10), -1.0 + 0 * t, -0.35 - 0.55 * t], 1)
            feathers(m, p, vec(s, 0.05, -0.25), dirs, l0 + (l1 - l0) * np.sin(t * math.pi), 0.058 - 0.008 * k, tint, V.OAK if k != 1 else V.FELT, "cloth", move=0.12)
        # Hand of brass: a palm, three talons and a thumb closed around a handle.
        g = GRIP * [s, 1, 1]
        w = path[-1]
        m.tube([w, w + (g - w) * 0.5], 0.020, V.UMBER, V.OAK, 9)
        m.turned(w + (g - w) * 0.45 - d * 0.004, [(0.001, 0), (0.024, 0.004), (0.028, 0.016), (0.022, 0.028), (0.001, 0.032)], V.BRASS, V.METAL, 12, axis=d)
        for k in range(4):
            thumb = k == 3
            y = 0.0 if thumb else (k - 1) * 0.021
            a = np.linspace(-2.2, 1.25, 7) if not thumb else np.linspace(2.6, 0.5, 6)
            rr = 0.024
            pts = [g + vec(math.cos(b) * rr * -s, y, math.sin(b) * rr) for b in a]
            pts = [w + (g - w) * 0.55 + UP * y * 0.6] + pts
            m.tube(pts, 0.0085, V.BRASS, V.METAL, 6, 0.45)
            for p in pts[2:5:2]:
                m.turned(p - UP * 0.009, [(0.001, 0), (0.0105, 0.004), (0.0105, 0.014), (0.001, 0.018)], V.COPPER, V.METAL, 7)
        m.finish(out, f"gens_{who}_bras_{'d' if s < 0 else 'g'}", 20, False)
    return make


def jambe(out):
    """Leg from the hip (origin) down to the ground at -0.30, with a laced boot and three brass talons."""
    m = Town(380)
    m.turned((0, -0.17, 0), [(0.030, 0), (0.034, 0.02), (0.026, 0.05), (0.042, 0.09), (0.052, 0.14), (0.050, 0.17)], V.UMBER, V.OAK, 12)
    m.turned((0, -0.185, 0), [(0.050, 0), (0.054, 0.006), (0.054, 0.026), (0.046, 0.030)], V.HONEY, V.LEATHER, 14)
    m.turned((0, -0.285, -0.004), [(0.046, 0), (0.050, 0.03), (0.047, 0.075), (0.050, 0.105)], V.UMBER, V.LEATHER, 14)
    P = np.array([[(math.sin(a) * w, y, 0.040 + math.cos(a) * l * (1.0 if math.cos(a) > 0 else 0.72)) for a in np.linspace(0, TAU, 17)] for y, w, l in ((-0.284, 0.056, 0.104), (-0.262, 0.058, 0.106), (-0.236, 0.050, 0.088), (-0.214, 0.036, 0.054), (-0.205, 0.004, 0.010))])
    n = np.array([[unit(vec(math.sin(a), 0.25 + 0.35 * j, math.cos(a))) for a in np.linspace(0, TAU, 17)] for j in range(5)])
    m._grid(P, n, V.LEATHER, V.UMBER, 1)
    m.turned((0, -0.300, 0.040), [(0.001, 0), (0.060, 0.0), (0.062, 0.016), (0.056, 0.018)], V.INK, V.LEATHER, 18, squash=1.0)
    m.cube((0, -0.292, 0.085), (0.108, 0.016, 0.115), V.LEATHER, V.INK, bevel=0.006)
    for k in (-1, 0, 1):
        x = k * 0.030
        m.tube([(x, -0.262, 0.118), (x * 1.15, -0.258, 0.146), (x * 1.25, -0.272, 0.166), (x * 1.25, -0.294, 0.172)], 0.012, V.BRASS, V.METAL, 7, 0.35)
    for k in range(3):
        y = -0.215 + 0.022 * k
        for s in (-1, 1):
            m.tube([(s * 0.018, y - 0.008, 0.062 - 0.006 * k), (-s * 0.018, y + 0.010, 0.056 - 0.006 * k)], 0.0028, V.FLAX, V.LINEN, 4)
    m.finish(out, "gens_jambe", 24, False)


def paupiere(out):
    """Eyelid: a shell of brass scales that covers one eye. Origin at the top of the eye: the game squeezes it upwards."""
    m = Town(381)
    n = 9
    for row in range(5):
        y0, y1 = -LID * 2 * row / 5, -LID * 2 * (row + 1) / 5
        P = []
        for y in (y0, y1 - 0.004):
            half = math.sqrt(max(1e-6, LID ** 2 - min(LID, abs(y + LID)) ** 2))
            line = []
            for u in np.linspace(-1, 1, n):
                f = min(1.0, math.hypot(u * half, y + LID) / LID)
                line.append((u * half, y, 0.036 * (1 - f * f) + 0.004 + (0.0035 if y != y0 else 0)))
            P.append(line)
        P = np.array(P)
        m._grid(P, np.array([[unit(vec(p[0] * 9, (p[1] + LID) * 9, 1)) for p in line] for line in P]), V.METAL, V.COPPER if row % 2 else V.BRASS, 1)
    m.finish(out, "gens_paupiere", 8, False)


def tenue(kind):
    def make(out):
        """Things held or worn while working, origin at the grip, handle along y."""
        m = Town(390 + len(kind))
        if kind == "marteau":
            m.turned((0, -0.10, 0), [(0.001, 0), (0.015, 0.004), (0.013, 0.10), (0.011, 0.22), (0.013, 0.31)], V.HONEY, V.OAK, 9)
            m.cube((0, 0.205, 0.0), (0.050, 0.052, 0.120), V.METAL, V.IRON, bevel=0.010)
            m.cube((0, 0.205, 0.070), (0.056, 0.058, 0.026), V.METAL, V.SILVER, bevel=0.008)
        elif kind == "livre":
            for s in (-1, 1):
                P = np.array([[(s * u * 0.115, 0.012 + 0.018 * math.sin(u * 2.6) + v * 0.05, 0.05 + v * 0.13) for v in np.linspace(-0.5, 0.5, 3) + 0.5] for u in np.linspace(0, 1, 6)])
                e = 0.004
                uv = np.array([[((4 if s > 0 else 0) / 8 + e + (0.5 - 2 * e) * u * 0.48, -(0.55 - 0.18 * v)) for v in np.linspace(0, 1, 3)] for u in np.linspace(0, 1, 6)])
                m.sheet(P, V.PAPER, V.RAW, 0.0, uv)
                m.sheet(P * [1.05, 1, 1.0] - UP * 0.012, V.LEATHER, V.MADDER, 0.0)
        elif kind == "carte":
            m.turned((0, -0.20, 0), [(0.001, 0), (0.030, 0.002), (0.030, 0.42), (0.001, 0.422)], V.FLAX, V.LINEN, 14)
            for y in (-0.10, 0.10):
                m.turned((0, y, 0), [(0.031, 0), (0.033, 0.003), (0.033, 0.016), (0.031, 0.019)], V.MADDER, V.LEATHER, 14)
        elif kind == "lettre":
            m.cube((0, 0.03, 0.03), (0.004, 0.10, 0.16), V.LINEN, V.IVORY, bevel=0.001)
            m.turned((0.002, 0.03, 0.03), [(0.016, 0), (0.014, 0.004), (0.001, 0.005)], V.MADDER, V.LEATHER, 10, axis=X)
        elif kind == "louche":
            m.turned((0, -0.10, 0), [(0.001, 0), (0.008, 0.004), (0.007, 0.36)], V.BRASS, V.METAL, 8)
            m.turned((0, 0.27, 0.030), [(0.001, 0), (0.028, 0.008), (0.040, 0.034), (0.036, 0.034), (0.022, 0.012)], V.BRASS, V.METAL, 14)
        m.finish(out, "gens_" + kind, 16, False)
    return make


MODELS = {}
for _w in PEOPLE:
    MODELS |= {f"gens_{_w}_corps": corps(_w), f"gens_{_w}_tete": tete(_w), f"gens_{_w}_bras_g": bras(_w, 1), f"gens_{_w}_bras_d": bras(_w, -1)}
MODELS |= {"gens_jambe": jambe, "gens_paupiere": paupiere} | {"gens_" + k: tenue(k) for k in ("marteau", "livre", "carte", "lettre", "louche")}

if __name__ == "__main__":
    main(MODELS, sys.argv)
