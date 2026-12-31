"""La Noria: a bucket wheel fifteen metres tall that the wind still turns, since someone sewed sails to its
spokes, and the aqueduct it fed: broken half way, it pours what is left of the water into the reeds.

    python wilds_noria.py <raw folder> [piece ...]

The wheel (piece `roue`) and one bucket (piece `auge`) are modelled in place, then turned by noria.gd.
"""
import sys

import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

from camp_models import BOARDS, CANVAS, CREAM, INDIGO, MADDER, MOSS as SAGE_DYE, OCHRE, RAW, TIMBER
from ruinlib import ASHLAR, BRICK, RUST, SECTION, UP, Collapse, noise, unit, vec
from ruins_models import IRON, arch
from wilds_kit import TAU
from wilds_place import Place, ring

HUB = vec(-9.0, 8.1, 12.6)
R = 7.0                          # circle of the bucket pins
HALF = 1.05                      # half gap between the two rims
COUNT = 14
CHANNEL = 13.0                   # floor of the aqueduct's channel
Z0, Z1 = 15.6, 18.2
ENDS = (-16.6, 35.0)


def main(folder, only):
    m = Place("noria", 54)
    rng, g = m.rng, m.on_ground
    look = {"paint": (0.60, 0.54, 0.44), "moss": 1.2}
    c = HUB
    pin = lambda a, r=R, z=0.0: c + vec(np.cos(a) * r, np.sin(a) * r, z)
    # ---- the wheel, around its axle
    with m.piece("roue", loose=True, **look):
        for s in (-1, 1):
            z = s * HALF
            for r, w in ((R + 0.32, 0.09), (R - 0.55, 0.065), (R * 0.52, 0.055)):
                q = np.linspace(0, TAU, 57)
                m.rod([pin(a, r, z) for a in q], w, RUST, 0, 7)
            for k in range(COUNT):
                a = k * TAU / COUNT
                m.rod([pin(a, 0.45, z), pin(a, R + 0.32, z)], 0.055, RUST, 0, 6)
                b = a + TAU / COUNT / 2
                m.rod([pin(a, R * 0.52, z), pin(b, R - 0.55, z)], 0.026, RUST, IRON, 5)
                m.rod([pin(b, R - 0.55, z), pin(a + TAU / COUNT, R * 0.52, z)], 0.026, RUST, IRON, 5)
                m.rod([pin(a, R - 0.55, z), pin(b, R + 0.32, z)], 0.026, RUST, IRON, 4)
                m.rod([pin(b, R + 0.32, z), pin(a + TAU / COUNT, R - 0.55, z)], 0.026, RUST, IRON, 4)
            m.lathe(c + vec(0, 0, z - 0.10), [(0.0, 0), (0.62, 0), (0.66, 0.05), (0.66, 0.15), (0.62, 0.20), (0.0, 0.20)], RUST, IRON, 20, axis=vec(0, 0, 1))
        m.rod([c + vec(0, 0, -HALF - 1.25), c + vec(0, 0, HALF + 1.25)], 0.20, RUST, IRON, 14)
        for k in range(COUNT):
            a = k * TAU / COUNT
            m.rod([pin(a, R, -HALF - 0.12), pin(a, R, HALF + 0.12)], 0.045, RUST, 0, 6)
            m.rod([pin(a + 0.22, R - 0.55, -HALF), pin(a + 0.22, R - 0.55, HALF)], 0.03, RUST, 0, 5)
            m.rod([pin(a, R * 0.52, -HALF), pin(a, R * 0.52, HALF)], 0.03, RUST, 0, 5)
        # Seven sails, patched from whatever was left; the eighth and ninth are rags.
        dyes = [CREAM, MADDER, CREAM, OCHRE, INDIGO, CREAM, SAGE_DYE]
        for i in range(7):
            a0 = (2 * i) * TAU / COUNT
            a1 = a0 + TAU / COUNT * 0.96
            u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9), indexing="ij")
            r = R * 0.54 + (R * 0.40) * u
            if i in (3, 6):
                r = R * 0.54 + (R * 0.40) * u * (0.55 + 0.35 * np.abs(np.sin(v * 9 + i)))
            t = a0 + (a1 - a0) * v
            belly = 0.55 * np.sin(np.pi * v) * np.sin(np.pi * np.clip(u * 0.9 + 0.05, 0, 1))
            P = np.stack([c[0] + np.cos(t) * r, c[1] + np.sin(t) * r, c[2] - HALF - 0.10 - belly + noise(np.stack([u * 5, v * 5, u * 0 + i], -1).reshape(-1, 3), 3).reshape(u.shape) * 0.06], -1)
            m.sheet(P, CANVAS, dyes[i], 0.25 + 0.6 * np.sin(np.pi * v) * u)
            for q in (0.0, 0.5, 1.0):
                for w in (0, 8):
                    p = P[int(q * 8), w]
                    m.rod([p, vec(p[0], p[1], c[2] - HALF)], 0.012, CANVAS, OCHRE, 3)
    # ---- one bucket, hanging from the pin of angle 0: an iron trough with a board across, wide enough to stand on
    with m.piece("auge", loose=True, **look):
        p = pin(0.0)
        W, D, H = 1.30, 2 * HALF - 0.24, 0.62
        floor = p - UP * 0.92
        for s in (-1, 1):
            z = vec(0, 0, s * D / 2)
            m.bar(floor + z - vec(W / 2, 0, 0) + UP * H / 2, floor + z + vec(W / 2, 0, 0) + UP * H / 2, 0.03, H, RUST, 0)
            m.rod([p + vec(0, 0, s * (D / 2 + 0.03)), floor + z + UP * H], 0.035, RUST, IRON, 6)
            m.bar(floor + vec(s * W / 2, H / 2, -D / 2), floor + vec(s * W / 2, H / 2, D / 2), 0.03, H, RUST, 0)
        m.bar(floor - vec(W / 2, 0, 0), floor + vec(W / 2, 0, 0), D, 0.03, RUST, 0)
        with m.on("wood"):
            for x in np.arange(-W / 2 + 0.13, W / 2, 0.26):
                m.bar(floor + vec(x, H + 0.02, -D / 2 - 0.05), floor + vec(x, H + 0.02, D / 2 + 0.05), 0.24, 0.045, BOARDS, RAW, wear=rng.random())
    m.plan["wheel"] = {"hub": c, "radius": R, "count": COUNT, "turn": 84.0, "floor": -0.92 + 0.66, "size": vec(W, 0.12, D)}
    # ---- basin, pylons that carry the axle
    F = Collapse(3)
    with m.piece("bassin", **look):
        x0, x1, z0, z1 = -18.0, 0.4, 10.0, 15.2
        for a, b in (((x0, z0), (x1, z0)), ((x1, z0), (x1, z1)), ((x1, z1), (x0, z1)), ((x0, z1), (x0, z0))):
            a, b = np.array(a, float), np.array(b, float)
            L = np.linalg.norm(b - a)
            u = (b - a) / L
            s = 0.0
            while s < L - 0.05:
                w = min(rng.uniform(0.9, 1.6), L - s)
                q = a + u * (s + w / 2)
                lean = rng.normal() * 0.012
                m.box((q[0], 0.42 + rng.uniform(-0.03, 0.02), q[1]), (0.56, 1.28, w - 0.015), ASHLAR, x=unit(vec(-u[1], lean, u[0])), wear=float(rng.uniform(0.3, 0.7)), solid=True)
                m.box((q[0], 1.10 + rng.uniform(-0.01, 0.02), q[1]), (0.72, 0.15, w - 0.02), ASHLAR, x=vec(-u[1], 0, u[0]), wear=0.7)
                s += w
        m.pool(rect(x0 + 0.2, z0 + 0.2, x1 - 0.2, z1 - 0.2), 0.84, "bassin")
        for z in (c[2] - HALF - 0.85, c[2] + HALF + 0.85):
            poly = Polygon([(-2.0, -0.8), (2.0, -0.8), (1.6, 3.2), (0.85, 7.5), (0.85, 8.5), (-0.85, 8.5), (-0.85, 7.5), (-1.6, 3.2)])
            hole = arch(-0.62, 1.2, 0.62, 4.4)
            m.plate(poly.difference(hole), vec(c[0], 0, z + 0.42), vec(1, 0, 0), UP, 0.84, ASHLAR, back=ASHLAR, rim=ASHLAR, us=np.arange(-3, 3.1, 1.2), vs=np.arange(-1, 9, 1.0), chips=0.5, bevel=0.05)
            m.box((c[0], 8.62, z), (1.1, 0.24, 1.0), RUST, IRON, wear=0.6)
            m.lathe(vec(c[0], c[1], z - 0.46), [(0.0, 0), (0.42, 0), (0.45, 0.06), (0.45, 0.86), (0.42, 0.92), (0.0, 0.92)], RUST, IRON, 18, axis=vec(0, 0, 1))
    # ---- the aqueduct
    A = Collapse(6)
    A.add(lambda p: np.maximum(9.0 - p[:, 0] + 0.06 * (p[:, 1] - 13), p[:, 0] - 17.8 - 0.55 * (p[:, 1] - 6)) + noise(p * 0.5, 2) * 1.3)
    A.add(lambda p: 34.0 - p[:, 0] - 0.35 * np.maximum(p[:, 1] - 4, 0) + noise(p * 0.5, 4) * 1.5)
    A.bite((27.0, 14.6, Z1), (3.0, 1.6, 1.8), 0.3)
    A.bite((1.8, 14.4, Z0), (1.8, 1.0, 1.2), 0.3)
    span = 7.4
    piers = [ENDS[0] + 1.0 + span * k for k in range(8)]
    with m.piece("aqueduc", **look):
        x0, x1 = ENDS
        low, high = [], []
        for k in range(7):
            a, b = piers[k] + 0.95, piers[k + 1] - 0.95
            low.append(arch(a, -1.2, b, 6.6, rise=(b - a) / 2))
            high.append(arch(a + 0.35, 8.0, b - 0.35, 11.9, rise=(b - a) / 2 - 0.35))
        body = rect(x0, -1.2, x1, CHANNEL).difference(shapely.union_all(low + high))
        k0 = dict(us=np.arange(-20, 40, 1.5), vs=np.arange(-1, 15, 1.1), chips=0.5, bevel=0.04, res=0.4)
        cells = lambda u, v: (BRICK if (6.6 < v < 7.9 and noise(np.array([[u * 0.5, v, 1.0]]), 3)[0] > 0.0) else ASHLAR, 0)
        m.plate(body, vec(0, 0, Z1 - 0.15), vec(1, 0, 0), UP, Z1 - Z0 - 0.3, ASHLAR, field=A, bias=0.3, front_cell=cells, back_cell=cells, **k0)
        # String course and walls of the channel.
        for z, s in ((Z0, 1), (Z1, -1)):
            m.plate(rect(x0, CHANNEL - 0.35, x1, CHANNEL + 0.78), vec(0, 0, z + (0.42 if s > 0 else 0.0)), vec(1, 0, 0), UP, 0.42, ASHLAR, field=A, bias=0.1, **k0)
            x = x0
            while x < x1:
                w = rng.uniform(0.9, 1.5)
                p = vec(x + w / 2, CHANNEL - 0.42, z + s * 0.02)
                if A(p[None], -0.3)[0] > 0:
                    m.box(p, (w - 0.02, 0.22, 0.52), ASHLAR, wear=0.6)
                x += w
        # Voussoirs of the big arches.
        for k in range(7):
            a, b = piers[k] + 0.95, piers[k + 1] - 0.95
            r, mid, y = (b - a) / 2, (a + b) / 2, 6.6 - (b - a) / 2
            for i in range(15):
                t = np.pi * (i + 0.5) / 15
                for z in (Z0 + 0.10, Z1 - 0.10):
                    p = vec(mid + np.cos(t) * (r + 0.26), y + np.sin(t) * (r + 0.26), z)
                    if A(p[None], 0.1)[0] > 0:
                        m.box(p, (0.58, np.pi * r / 15 - 0.02, 0.30), ASHLAR, x=vec(np.cos(t), np.sin(t), 0), y=vec(-np.sin(t), np.cos(t), 0), wear=float(rng.uniform(0.3, 0.7)))
        m.pool(rect(x0 + 2.6, Z0 + 0.40, 8.4, Z1 - 0.40), CHANNEL + 0.26, "canal")
        h = m.heap((13.4, 16.9), (4.4, 3.2), 2.1, layer=SECTION, seed=5)
        for _ in range(46):
            x, z = 13.2 + rng.normal() * 2.9, 16.9 + rng.normal() * 2.4
            s = rng.uniform(0.35, 1.15)
            y = max(m.ground(x, z), float(h(np.array([x]), np.array([z]))[0]))
            m.chunk((x, y + s * 0.15, z), (s, s * 0.62, s * 0.8), ASHLAR, flat=True, solid=s > 0.55)
        m.stones([(rng.uniform(33, 40), 16.9 + rng.normal() * 2.5) for _ in range(12)], (1.0, 0.6, 0.8), ASHLAR, 0.5)
    # What still runs: from the lip of the channel to the pool among the stones.
    lip = 8.2
    pool = ring(11.4, 18.6, 3.6, 18, 0.22, rng, 1.05)
    m.pool(pool, 0.22, "chute")
    m.stones([(11.4 + np.cos(a) * 3.8, 18.6 + np.sin(a) * 3.9) for a in np.arange(0, TAU, 0.33)], (0.95, 0.62, 0.7), ASHLAR, 0.35)
    with m.piece("cascade", 180.0, False, gi=False):
        n = 26
        for k, (z, w, d) in enumerate(((Z0 + 0.95, 0.62, 1.0), (Z0 + 1.75, 0.50, 0.8), (Z0 + 1.35, 1.10, 0.5))):
            t = np.linspace(0, 1, n)
            fall = (CHANNEL + 0.24 - 0.2) * t ** 1.0
            run = lip + 0.9 * np.sqrt(np.maximum(fall, 0) / 4.9) * (1 + 0.15 * k)
            P, UV, C = [], [], []
            for j, s in enumerate((-1.0, -0.33, 0.33, 1.0)):
                spread = 1 + 0.9 * t ** 1.5
                P.append(np.stack([run + 0.04 * np.cos(s * 3), CHANNEL + 0.24 - fall, z + s * w * spread + 0.10 * np.sin(t * 9 + k)], 1))
                UV.append(np.stack([np.full(n, (s * w + z) * 1.0), 2.2 * np.sqrt(fall / 4.9)], 1))
                C.append(np.stack([np.full(n, 1 - abs(s) ** 3), t, np.full(n, k / 3), np.full(n, d)], 1))
            i = (np.arange(n - 1)[:, None] * 4 + np.arange(3)[None]).ravel()
            tri = np.concatenate([np.stack([i, i + 1, i + 5], 1), np.stack([i, i + 5, i + 4], 1)])
            pos = np.stack(P, 1).reshape(-1, 3)
            m.raw("fall", {"pos": pos, "nrm": np.broadcast_to(vec(1, 0, 0), pos.shape).copy(), "tan": np.broadcast_to(vec(0, 0, 1), pos.shape).copy(), "uv": np.stack(UV, 1).reshape(-1, 2), "col": np.stack(C, 1).reshape(-1, 4), "tri": tri})
    # ---- stair tower at the head of the aqueduct, landing towards the wheel
    with m.piece("tour", **look):
        x, z, top = ENDS[0] - 1.9, (Z0 + Z1) / 2, CHANNEL + 0.02
        m.turret(x, z, 2.35, -0.8, top + 3.6, 0.5, ASHLAR, gaps=((180, 20, -1.0, 2.2), (0, 24, top - 0.2, top + 2.3)), slits=((90, 4.2), (230, 7.0), (120, 9.6), (300, 5.4), (90, 12.4)), sides=32)
        m.iron_stair((x, z), 1.80, m.ground(x, z) + 0.05, top, 3.5, RUST, IRON, start=np.radians(-3.5 * 360 - 22))
        m.box((ENDS[0] + 0.1, top - 0.08, z), (1.7, 0.18, 1.5), ASHLAR, wear=0.6, solid=True)
        # Conical roof, half its rafters bare.
        with m.on("wood"):
            for k in range(16):
                a = k * TAU / 16
                o = vec(np.cos(a), 0, np.sin(a))
                p, q = vec(x, top + 3.5, z) + o * 2.6, vec(x, top + 6.2, z)
                m.log(p, q, 0.05, TIMBER, RAW, 5, 0.01, solid=False)
                if k % 16 in (2, 3, 4, 5, 9, 10, 11):
                    for j in range(5):
                        r0, r1 = 2.65 * (1 - j / 5.4), 2.65 * (1 - (j + 1.2) / 5.4)
                        o2 = vec(np.cos(a + 0.196), 0, np.sin(a + 0.196))
                        m.bar(vec(x, top + 3.56 + 2.7 * j / 5.4, z) + o2 * r0, vec(x, top + 3.60 + 2.7 * (j + 1.2) / 5.4, z) + o2 * r1, 2 * r0 * 0.20 + 0.03, 0.035, BOARDS, RAW, up=UP, wear=rng.random())
    # ---- timber: where one steps on the rising buckets, where one steps off
    with m.piece("quais"):
        # Rising side: east of the hub (see `turn` in noria.gd).
        q = vec(c[0] + 7.3, 4.8, 0)
        m.deck(rect(q[0], 10.4, q[0] + 2.6, 14.6), 4.8, along=90)
        with m.on("wood"):
            for dx in (0.2, 2.4):
                for z in (10.6, 14.4):
                    m.log(vec(q[0] + dx, m.ground(q[0] + dx, z) - 0.5, z), vec(q[0] + dx, 5.85 if dx > 1 else 4.8, z), 0.10, TIMBER, RAW, 7, 0.01)
            m.log(vec(q[0] + 2.4, 0.6, 10.6), vec(q[0] + 2.4, 4.5, 14.4), 0.06, TIMBER, RAW, 6, 0.01, solid=False)
        a = g(q[0] + 7.6, 11.1)
        m.flight(vec(a[0], a[1], 11.1), vec(q[0] + 2.6, 4.8, 11.1), 1.2, rails=(True, True))
        with m.fine():
            m.rail([vec(q[0] + 2.5, 4.8, 11.9), vec(q[0] + 2.5, 4.8, 14.5), vec(q[0] + 0.3, 4.8, 14.5)], 1.0, 1.4)
            m.rail([vec(q[0] + 0.3, 4.8, 10.5), vec(q[0] + 2.5, 4.8, 10.5)], 1.0, 1.4)
        # Landing at the level of the channel, against its wall.
        y = CHANNEL + 0.80
        m.deck(rect(c[0] + 0.6, c[2] + HALF + 0.28, c[0] + 5.6, Z0 + 0.42), y, along=90)
        with m.on("wood"):
            for x in (c[0] + 1.0, c[0] + 3.2, c[0] + 5.2):
                m.log(vec(x, y - 0.2, c[2] + HALF + 0.5), vec(x, y - 2.4, Z0 + 0.1), 0.09, TIMBER, RAW, 7, 0.01, solid=False)
    # ---- the brake: a long lever at the foot of the stair, a rod to the shoe that holds the axle
    base = vec(2.7, m.ground(2.7, 13.7), 13.7)
    with m.piece("frein", **look):
        m.box(base + UP * 0.16, (0.95, 0.46, 0.62), ASHLAR, wear=0.6, solid=True)
        for s in (-1, 1):
            m.bar(base + vec(0, 0.36, s * 0.11), base + vec(0, 0.78, s * 0.11), 0.16, 0.035, RUST, IRON)
        m.rod([base + vec(0, 0.66, -0.17), base + vec(0, 0.66, 0.17)], 0.035, RUST, 0, 8)
        # Notched arc the lever slides along.
        m.rod([base + vec(np.sin(t) * 1.05, 0.66 + np.cos(t) * 1.05, 0.16) for t in np.radians(np.linspace(-42, 42, 13))], 0.022, RUST, IRON, 6)
        for t in np.radians((-42, 42)):
            m.rod([base + vec(np.sin(t) * 0.40, 0.36, 0.16), base + vec(np.sin(t) * 1.05, 0.66 + np.cos(t) * 1.05, 0.16)], 0.018, RUST, IRON, 5)
        z = c[2] + HALF + 1.32
        for a, b in ((base + vec(-0.35, 0.5, 0), vec(0.55, 1.42, z)), (vec(0.55, 1.42, z), vec(c[0] + 1.9, 3.3, z)), (vec(c[0] + 1.9, 3.3, z), vec(c[0] + 0.62, c[1] - 0.1, z))):
            m.rod([a, b], 0.022, RUST, IRON, 6)
        for p in (vec(0.55, 1.42, z), vec(c[0] + 1.9, 3.3, z)):
            m.lathe(p - vec(0, 0, 0.05), [(0.0, 0), (0.13, 0), (0.10, 0.03), (0.10, 0.07), (0.13, 0.10), (0.0, 0.10)], RUST, IRON, 14, axis=vec(0, 0, 1))
    with m.piece("levier", loose=True, **look):
        with m.on("wood"):
            m.log(vec(0, -0.32, 0), vec(0, 1.75, 0), 0.055, TIMBER, RAW, 8, 0.01, solid=False)
            m.log(vec(0, 1.42, 0), vec(0, 1.86, 0), 0.066, TIMBER, MADDER, 8, 0.004, solid=False)
        for y in (-0.05, 0.10, 1.40):
            m.lathe(vec(0, y, 0), [(0.060, 0), (0.074, 0), (0.074, 0.05), (0.060, 0.05)], RUST, IRON, 12)
        for k in range(5):                                          # a red rag, so that one sees it from the path
            m.rod([vec(0.05, 1.36 - 0.02 * k, 0.05), vec(0.10 + 0.02 * k, 1.16 - 0.03 * k, 0.07 - 0.03 * k), vec(0.08 + 0.02 * k, 0.92 - 0.04 * k, 0.09 - 0.03 * k)], 0.012, CANVAS, MADDER, 4)
    m.plan["lever"] = base + UP * 0.66
    m.spot("frein", base + UP * 1.3)
    # ---- plants, finds
    m.plant("tree", (24.0, CHANNEL, 16.9), s=0.7, ground=False)
    m.plant("tree", g(16.0, 21.5), s=0.8)
    for x in np.arange(ENDS[0] + 2, 33, 2.7):
        for z, s in ((Z0 - 0.04, -1), (Z1 + 0.04, 1)):
            if A(np.array([[x, CHANNEL, z]]), -0.4)[0] > 0 and rng.random() < 0.62:
                m.plant("curtain", (x, CHANNEL + 0.76, z), n=vec(0, 0, s), w=float(rng.uniform(2, 3.4)), l=float(rng.uniform(1.6, 7.5)))
    for x in (20.0, 23.0, 26.5, 30.0):
        m.plant("garden", (x, CHANNEL + 0.02, 16.9), hx=1.6, hz=0.8, r=1.0)
    m.climb((piers[1], 6.4, Z1 + 0.02), (0, 0, 1), 0.95, 6.6)
    m.climb((piers[5], 6.4, Z0 - 0.02), (0, 0, -1), 0.95, 6.6)
    m.climb((c[0], 4.0, c[2] - HALF - 1.29), (0, 0, -1), 0.9, 4.0)
    m.anchor((c[0], 9.0, c[2] - HALF - 0.85), (8.0, CHANNEL + 0.9, Z0 + 0.2), (19.0, CHANNEL + 0.9, Z0 + 0.2), (31.5, CHANNEL + 0.6, Z1 - 0.2), (ENDS[0] - 1.9, CHANNEL + 6.2, 16.9), (-2.0, CHANNEL + 0.9, Z1 - 0.2))
    m.vista((6.6, CHANNEL + 0.30, 16.9), "Bouche de l’aqueduc", vec(80, 0, 10))
    m.vista((30.6, CHANNEL + 0.02, 16.9), "Arche du Levant", vec(80, 4, -60))
    m.relic((ENDS[0] + 1.6, CHANNEL + 0.80, Z0 + 0.22), "Aiguille à voile",
            "La roue s’était arrêtée avec les moteurs. Ma mère a cousu sept draps sur ses rayons et s’est assise pour attendre le vent. Il est venu le quatrième jour. Depuis, on dit « avoir de la noria » pour parler de patience.", 0)
    m.relic((c[0] + 9.2, 4.81, 14.0), "Règle du Montoir",
            "Peint sur une latte : « Un seul par auge. Monter du pied gauche. Ne pas regarder en bas avant la troisième vis. Descendre AVANT le sommet, merci. »", -20)
    m.thing("panier", (c[0] + 9.3, 4.8, 13.2), 30)
    m.thing("lanterne", (ENDS[0] + 1.2, CHANNEL + 0.78, Z1 - 0.2), 0)
    m.lamp((ENDS[0] + 1.2, CHANNEL + 1.0, Z1 - 0.3), 0.8, 6.0)
    m.lamp((ENDS[0] - 1.9, 2.4, 16.9), 0.6, 5.0)
    m.footprint(-20.5, 9.4, 22, 9.6)
    m.footprint(1, 14.8, 36, 5)
    m.footprint(-2, 9.8, 6, 5.4)
    m.clearing(-6, 4, 12, 0.8)
    m.clearing(11.5, 19, 5, 0.9)
    m.gather("herb", g(-20.5, 6.0), g(4.0, 21.0))
    m.gather("crystal", vec(9.2, 0.24, 20.6), g(-12.0, 21.8))
    m.gather("copper", g(1.4, 8.8), (ENDS[0] + 3.0, CHANNEL + 0.30, 17.4))
    m.gather("honey", (piers[3], 2.0, Z0 - 0.08))
    m.thing("tonneau", g(3.0, 9.4), 0, 0.8)
    m.thing("seau", g(1.3, 10.0), 20)
    for x, z, s in ((-22, 9.5, 1.0), (19, 12.5, 1.1), (28, 21.5, 1.0), (-14, 22.5, 0.9), (6.5, 22.5, 0.9), (36.5, 13, 1.1)):
        m.plant("bush", g(x, z), s=s)
    for x, z, r in ((14.6, 20.6, 1.6), (8.6, 21.6, 1.6), (14.8, 17.6, 1.2), (-19.8, 13.0, 1.6), (1.8, 14.8, 1.0), (-10, 9.0, 1.4)):
        m.plant("drift", g(x, z), name="cattail", r=r, n=12, lo=0.7, hi=1.2)
    for k in range(12):
        x, z = rng.uniform(-22, 32), rng.choice([13.8, 20.4]) + rng.normal() * 1.2
        if not (-19 < x < 3 and z < 16):
            m.plant("drift", g(x, z), name=["fern", "dock", "hogweed"][k % 3], r=1.8, n=7, lo=0.7, hi=1.2)
    m.save(folder, only=only or None)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
