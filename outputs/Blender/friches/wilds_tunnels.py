"""Les Tunnels de verre: rows of growers' greenhouses drowned to the calf. Hoops, torn film full of light, strings
where nothing climbs but bindweed; in the middle the rows were trampled flat, and something large comes to bathe.

    python wilds_tunnels.py <raw folder> [piece ...]

Rows run along x. Surface `film` (sites/wilds/film.gdshader): COLOR = (tear, seed, algae, flutter), UV in metres.
"""
import sys

import numpy as np
from shapely.geometry import box as rect

from camp_models import OCHRE, RAW, TIMBER
from ruinlib import CONCRETE, CRACKED, PLANKS, RUST, UP, Collapse, noise, unit, vec
from ruins_models import GREY, IRON, SAGE, TURQUOISE, WHITE
from wilds_kit import TAU
from wilds_place import Place, ring

WATER = 0.40                      # calf-deep over the soil
HX, HZ = 35.0, 33.0
STEP = 2.2                        # between hoops
# z of the axis, half width, height, [(x0, x1, state)]: 1 standing, 0 lying, in between = sagging
ROWS = [(-27.4, 4.1, 3.7, [(-33, 33, 1.0)]), (-18.6, 4.1, 3.7, [(-33, -6, 0.95), (-6, 10, 0.45), (10, 33, 0.9)]),
        (-9.4, 3.8, 3.5, [(-33, -20, 0.8)]), (0.0, 3.8, 3.5, [(-33, -23, 0.5), (24, 33, 0.85)]), (9.4, 3.8, 3.5, [(23, 33, 0.6)]),
        (18.6, 4.1, 3.7, [(-33, -13, 0.9), (-13, 5, 0.35), (5, 33, 1.0)]), (27.4, 4.1, 3.7, [(-33, 33, 0.97)])]


def main(folder, only):
    m = Place("tunnels", 56)
    rng, g = m.rng, m.on_ground
    look = {"paint": (0.70, 0.70, 0.66), "moss": 0.9}
    n_arc = 13

    def section(row, x, state, seed):
        """Points of a hoop from the northern foot to the southern one."""
        z0, w, h, _ = row
        t = np.linspace(0, 1, n_arc)
        # A short straight leg, then a wide round back.
        a = np.pi * t
        y = h * np.sin(a) ** 0.72
        z = -np.cos(a) * w * (1 - 0.06 * np.sin(a) ** 6)
        k = 1 - state
        lean = (noise(np.array([[x * 0.13, z0, seed]]), 3)[0]) * (0.25 + 2.4 * k)
        y = y * (1 - 0.72 * k) * (1 + 0.05 * noise(np.array([[x * 0.4, z0, 1.0]]), 4)[0])
        dent = k * 1.5 * np.exp(-((t - 0.5 - 0.18 * np.sin(x)) / 0.16) ** 2) * y / h
        base = float(m.ground(x, z0))
        return np.stack([x + lean * 0.8 * (y / h) + 0 * y, base + y - dent, z0 + z + lean * (y / h)], 1)

    for r, row in enumerate(ROWS):
        z0, w, h, parts = row
        for x0, x1, state in parts:
            name = "rang%d" % (0 if z0 < -14 else (2 if z0 > 14 else 1))
            xs = np.arange(x0, x1 + 0.1, STEP)
            # Collapse is gradual from one end of a sagging part to the other.
            st = np.clip(state + 0.10 * noise(np.stack([xs * 0.35, xs * 0 + z0, xs * 0], 1), 8), 0.18, 1.0)
            hoops = [section(row, x, s, r) for x, s in zip(xs, st)]
            with m.piece(name, **look):
                for i, P in enumerate(hoops):
                    if st[i] < 0.6 and rng.random() < 0.2:
                        # Bent to the ground.
                        P = P.copy()
                        P[6:, 1] = np.maximum(m.ground(xs[i], z0) + 0.1, P[6:, 1] * 0.3)
                    m.rod(P, 0.032, RUST, GREY if rng.random() < 0.7 else 0, 6)
                    if st[i] > 0.7:
                        for a, b in zip(P[:-1:2], P[2::2]):
                            m.collide_box((a + b) / 2, *frame_of(b - a), vec(0.05, 0.05, np.linalg.norm(b - a) / 2))
                for j in (3, 6, 9):
                    m.rod([P[j] + UP * 0.02 for P in hoops], 0.022, RUST, GREY, 5)
                with m.fine(75.0):
                    # Wires of the crop, strings still hanging from them.
                    for dz in (-w * 0.45, 0.0, w * 0.45):
                        t = 0.5 + dz / w * 0.36
                        pts = [P[int(round(t * (n_arc - 1)))] - UP * 0.35 for P in hoops]
                        m.rod(pts, 0.006, RUST, IRON, 3)
                        for p, q in zip(pts[:-1], pts[1:]):
                            for u in (0.2, 0.55, 0.85):
                                if rng.random() < 0.55:
                                    a = p + (q - p) * u
                                    L = min(a[1] - m.ground(a[0], a[2]) - WATER, rng.uniform(0.8, 3.2))
                                    if L > 0.4:
                                        with m.on("wood"):
                                            m.rod([a, a - UP * L * 0.5 + vec(rng.normal() * 0.05, 0, rng.normal() * 0.05), a - UP * L + vec(rng.normal() * 0.10, 0, rng.normal() * 0.10)], 0.005, 2, OCHRE, 3)
                # Gutters of the crop, on trestles, just out of the water.
                if state > 0.75:
                    for dz in (-w * 0.45, w * 0.45):
                        x = x0 + 1.5
                        while x < x1 - 3:
                            L = min(rng.uniform(3.5, 5.0), x1 - 1.5 - x)
                            if rng.random() < 0.72:
                                tilt = rng.normal() * 0.02
                                a, b = vec(x, m.ground(x, z0) + 0.86, z0 + dz), vec(x + L - 0.15, m.ground(x, z0) + 0.86 + tilt * L, z0 + dz)
                                m.bar(a, b, 0.46, 0.05, RUST, WHITE, wear=0.7, solid=False)
                                for s in (-1, 1):
                                    m.bar(a + vec(0, 0.11, s * 0.23), b + vec(0, 0.11, s * 0.23), 0.03, 0.22, RUST, WHITE, wear=0.7)
                                m.collide_box((a + b) / 2, vec(0, 0, 1), UP, vec(-1, 0, 0), vec(0.24, 0.14, L / 2))
                                for q in (0.5, L / 2, L - 0.6):
                                    p = a + (b - a) * q / L
                                    for s in (-1, 1):
                                        m.rod([p + vec(0, -0.02, s * 0.2), vec(p[0], m.ground(p[0], p[2]) - 0.1, p[2] + s * 0.27)], 0.018, RUST, IRON, 4)
                                m.plant("garden", (a + b) / 2 + UP * 0.10, hx=L * 0.42, hz=0.18, r=1.0)
                            x += L
            # ---- the film, bay by bay
            with m.piece(name + "_film", shadow=True, gi=False):
                for i in range(len(xs) - 1):
                    k = noise(np.array([[xs[i] * 0.21, z0 * 0.3, 5.0]]), 11)[0]
                    lost = 0.16 + 0.30 * (1 - min(st[i], st[i + 1]))
                    if rng.random() < lost:
                        continue
                    lo, hi = 0, n_arc - 1
                    if rng.random() < 0.30:                                     # rolled up on one side
                        lo, hi = (int(rng.integers(3, 7)), hi) if rng.random() < 0.5 else (lo, int(rng.integers(6, 10)))
                    tear = float(np.clip(0.25 + 0.55 * k + rng.uniform(-0.15, 0.25) + 0.4 * (1 - st[i]), 0.0, 1.0))
                    m.raw("film", bay(hoops[i][lo:hi + 1], hoops[i + 1][lo:hi + 1], tear, rng, m.ground(xs[i], z0) + WATER, lo > 0, hi < n_arc - 1))
    # ---- the bank that holds the water
    B = Collapse(2)
    with m.piece("bordure", **look):
        for a, b in (((-HX, HZ), (HX, HZ)), ((HX, HZ), (HX, -HZ)), ((HX, -HZ), (-HX, -HZ)), ((-HX, -HZ), (-HX, HZ))):
            a, b = np.array(a, float), np.array(b, float)
            L = np.linalg.norm(b - a)
            u = (b - a) / L
            n = np.array([-u[1], u[0]])
            s = 0.0
            while s < L:
                w = min(rng.uniform(1.7, 2.3), L - s)
                q = a + u * (s + w / 2) + n * rng.normal() * 0.03
                y = m.ground(q[0], q[1])
                top = max(y + 0.30, WATER + 0.16)
                m.box((q[0], (top + y - 0.5) / 2, q[1]), (0.34, top - y + 0.5, w - 0.02), CONCRETE if rng.random() < 0.6 else CRACKED, x=unit(vec(n[0], rng.normal() * 0.03, n[1])), wear=float(rng.uniform(0.3, 0.8)), solid=True)
                s += w
        # Central way of slabs, along the northern block and down to the pond.
        for x in np.arange(-32, 33, 1.65):
            for z in (-13.9, 13.9):
                if rng.random() < 0.86 and (abs(x) > 8 or rng.random() < 0.55):
                    q = vec(x + rng.normal() * 0.04, m.ground(x, z) + WATER + 0.02 + rng.normal() * 0.025, z)
                    m.box(q, (1.58, 0.12, 1.5), CRACKED if rng.random() < 0.4 else CONCRETE, x=unit(vec(1, rng.normal() * 0.02, rng.normal() * 0.02)), wear=float(rng.uniform(0.3, 0.8)), solid=True)
                    for s in (-0.6, 0.6):
                        m.box(q + vec(s, -0.28, 0), (0.24, 0.46, 1.3), CONCRETE)
    m.pool(rect(-HX + 0.1, -HZ + 0.1, HX - 0.1, HZ - 0.1), WATER, "bassin")
    # ---- irrigation tower: the high point
    c, top = vec(-26.5, 0, 4.5), 11.0
    with m.piece("chateau", **look):
        legs = []
        for sx in (-1, 1):
            for sz in (-1, 1):
                a, b = vec(c[0] + sx * 2.3, m.ground(c[0] + sx * 2.3, c[2] + sz * 2.3) - 0.4, c[2] + sz * 2.3), vec(c[0] + sx * 1.5, top, c[2] + sz * 1.5)
                m.bar(a, b, 0.17, 0.17, RUST, 0, solid=True)
                m.box(vec(a[0], 0.32, a[2]), (0.7, 0.75, 0.7), CONCRETE, solid=True)
                legs.append((a, b))
        at = lambda k, y: legs[k][0] + (legs[k][1] - legs[k][0]) * (y - legs[k][0][1]) / (legs[k][1][1] - legs[k][0][1])
        for y0, y1 in ((0.8, 4.0), (4.0, 7.4), (7.4, 10.8)):
            for i, j in ((0, 1), (1, 3), (3, 2), (2, 0)):
                m.bar(at(i, y1), at(j, y1), 0.09, 0.09, RUST, 0)
                m.rod([at(i, y0), at(j, y1)], 0.020, RUST, IRON, 4)
                m.rod([at(j, y0), at(i, y1)], 0.020, RUST, IRON, 4)
        # Gallery of gratings, then the tank with its conical hat, split and dripping.
        m.plate(ring(c[0], -c[2], 2.75, 16).difference(ring(c[0], -c[2], 0.6, 8)), vec(0, top + 0.10, 0), vec(1, 0, 0), vec(0, 0, -1), 0.06, RUST, chips=0.0, bevel=0.0)
        for d in np.arange(0, 360, 22.5):
            o = vec(np.cos(np.radians(d)), 0, np.sin(np.radians(d)))
            m.bar(vec(c[0], top + 0.0, c[2]) + o * 0.6, vec(c[0], top + 0.0, c[2]) + o * 2.7, 0.05, 0.10, RUST, IRON)
            if not (330 < d or d < 30):
                m.rod([vec(c[0], top + 0.1, c[2]) + o * 2.68, vec(c[0], top + 1.15, c[2]) + o * 2.68], 0.020, RUST, IRON, 5)
        for y in (0.62, 1.15):
            m.rod([vec(c[0] + np.cos(a) * 2.68, top + y, c[2] + np.sin(a) * 2.68) for a in np.radians(np.arange(33.75, 327, 11.25))], 0.018, RUST, IRON, 5)
        for a0, a1 in zip(np.arange(33.75, 326, 22.5), np.arange(56.25, 349, 22.5)):
            p, q = (vec(c[0] + np.cos(np.radians(a)) * 2.68, top + 0.1, c[2] + np.sin(np.radians(a)) * 2.68) for a in (a0, min(a1, 326.25)))
            m.fence(p, q, 1.05)
        m.lathe(vec(c[0], top + 0.12, c[2]), [(0.0, 0), (1.72, 0.0), (1.75, 0.05), (1.75, 2.35), (1.80, 2.42), (0.9, 2.95), (0.14, 3.25), (0.0, 3.27)], RUST, TURQUOISE, 28, solid=True)
        for y in (0.45, 1.2, 1.95):
            m.lathe(vec(c[0], top + 0.12 + y, c[2]), [(1.75, -0.03), (1.79, 0.0), (1.75, 0.03)], RUST, IRON, 28)
        m.rod([vec(c[0], top, c[2]), vec(c[0], 1.1, c[2]), vec(c[0] + 1.2, 0.9, c[2]), vec(c[0] + 8.0, 0.75, c[2])], 0.085, RUST, SAGE, 9)
        m.ladder_iron(vec(c[0] + 2.86, m.ground(c[0] + 2.86, c[2]) + 0.05, c[2]), top + 0.1, vec(1, 0, 0))
    m.vista((c[0] + 2.2, top + 0.12, c[2] - 1.0), "Citerne des Tunnels", vec(60, -8, 0))
    m.anchor((c[0], top + 3.5, c[2]), (c[0] + 2.7, top + 1.3, c[2] + 0.9))
    # A second way: planks over the ridge of two standing rows, from a stack of crates.
    with m.piece("passage"):
        # Scaffold between two northern rows; its gangway looks over the pond.
        y, z = 4.25, -23.0
        m.deck(rect(-14.0, z - 0.7, 19.0, z + 0.7), y, along=90, worn=0.02)
        with m.on("wood"):
            for x in np.arange(-13.4, 19, 5.3):
                for s in (-1, 1):
                    m.log(g(x, z + s * 0.62, -0.4), vec(x + rng.normal() * 0.05, y + (1.0 if s < 0 else -0.1), z + s * 0.62), 0.08, TIMBER, RAW, 7, 0.01)
                m.log(g(x, z - 0.6, 0.5), vec(x, y - 0.3, z + 0.6), 0.05, TIMBER, RAW, 6, 0.01, solid=False)
        with m.fine():
            m.rail([vec(-13.8, y, z - 0.62), vec(18.8, y, z - 0.62)], 1.0, 2.6)
        a = g(-20.4, z)
        m.flight(vec(a[0], a[1] + 0.05, z), vec(-14.0, y, z), 1.15, rails=(True, False), step=0.23)
        m.ladder(g(19.35, z), vec(19.05, y, z), (1, 0, 0), 0.5)
    m.vista((17.8, y, z), "Passerelle des maraîchers", vec(0, -2, 60))
    m.anchor((2.0, y + 1.1, z - 0.6), (-13.4, y + 1.1, z - 0.6))
    m.climb((2.5, 1.9, -23.0 + 0.75), (0, 0, 1), 1.6, 2.4)
    # ---- a tractor's trailer, barrels, crates: what the growers left
    with m.piece("remorque", **look):
        o = g(15.5, -13.0, 0.0)
        d = unit(vec(1, -0.05, 0.35))
        s = np.cross(d, UP)
        p = o + UP * 0.78
        m.box(p, (4.2, 0.12, 2.0), PLANKS, GREY, x=d, y=unit(UP + d * 0.05), wear=0.7, solid=True)
        for q in (-1, 1):
            m.box(p + s * q * 1.0 + UP * 0.28, (4.2, 0.5, 0.05), RUST, SAGE, x=d, wear=0.7)
            m.lathe(p + s * q * 1.05 - d * 0.7 - UP * 0.35 - s * q * 0.1, [(0.0, 0), (0.30, 0.0), (0.34, 0.03), (0.42, 0.03), (0.45, 0.10), (0.42, 0.18), (0.0, 0.18)], RUST, IRON, 16, axis=s * q)
        m.bar(p + d * 2.1, p + d * 3.5 - UP * 0.55, 0.09, 0.11, RUST, SAGE)
    for n, x, z, d, s in (("caisse_a", 15.0, -13.2, 40, 1), ("caisse_b", 16.4, -12.6, 10, 1)):
        m.thing(n, g(x, z, 0.86), d, 0.0)
    for n, x, z, d in (("bidon", -21.4, 14.2, 30), ("tonneau_b", -29.2, 1.6, 0), ("tonneau_b", -29.8, 2.6, 50), ("bidon", 20.4, 13.6, 100), ("seau", 6.4, -13.8, 0), ("panier", -17.0, -27.2, 20)):
        m.thing(n, g(x, z, WATER + 0.06 if abs(z) < 15 and abs(z) > 13 else 0.0), d, 0.7)
    for x, z, d in ((-24.0, -25.0, 4), (-8.0, -29.6, -6), (9.0, -25.2, 3), (22.0, 29.4, 5)):
        m.thing("wilds/semis", g(x, z, 0.92), d)
        m.thing("wilds/pot", g(x + 0.7, z, 0.92), d * 9)
    m.thing("etabli", g(30.8, 27.4, 0.0), 90, 0.9)
    m.thing("lanterne", g(30.8, 27.0, 0.82), 0)
    m.lamp(g(30.6, 27.2, 1.4), 0.9, 6.0)
    m.relic(g(30.8, 27.9, 0.83), "Étiquettes de semis",
            "« Cœur-de-bœuf. Noire de lune. Celle de mon père. » Au dos de la dernière : « Si tu lis ça et qu’elle a encore des graines, tu sais quoi faire. »", 90)
    m.relic((c[0] - 2.2, top + 0.13, c[2] + 0.8), "Cahier du garde d’eau",
            "Jour 212 : il est revenu boire. Il pousse les arceaux du front, doucement, comme on écarte un rideau. Jour 213 : j’ai rouvert la vanne pour lui.", 40)
    # ---- the pond and its life
    m.lair(g(1.0, 0.0), 20.0)
    for x, z, r in ((0, 0, 23), (-20, 0, 10), (20, 0, 10)):
        m.clearing(x, z, r, 1.0)
    for x in (-24, -8, 8, 24):
        for z in (-23, 23):
            m.clearing(x, z, 11, 0.9)
    for k in range(38):
        a = rng.uniform(0, TAU)
        r = rng.uniform(16, 30)
        x, z = np.cos(a) * r * 1.05, np.sin(a) * r * 0.55
        if abs(x) < HX - 2 and np.hypot(x, z) > 11:
            m.plant("drift", g(x, z), name="cattail" if k % 4 else "lily", r=1.8, n=12, lo=0.7, hi=1.25)
    for x in np.arange(-31, 32, 4.1):
        for row in (ROWS[0], ROWS[1], ROWS[5], ROWS[6]):
            z0, w, h, _ = row
            if rng.random() < 0.55:
                m.plant("strand", (x, h * 0.98, z0 + rng.normal() * 0.5), n=vec(0, 0, rng.choice([-1, 1])), l=float(rng.uniform(1.0, 2.6)))
            if rng.random() < 0.35:
                s = rng.choice([-1, 1])
                m.plant("drift", g(x, z0 + s * w * 0.9), name=["fern", "amaranth", "hogweed"][int(rng.integers(3))], r=1.2, n=6, lo=0.8, hi=1.3)
    for x, z, s in ((-HX - 2, -20, 1.0), (HX + 2, -12, 1.1), (HX + 1.5, 14, 0.9), (-HX - 1.8, 22, 1.0), (10, HZ + 2, 1.0), (-14, -HZ - 2, 1.1)):
        m.plant("bush", g(x, z), s=s)
    for x, z, s in ((12.0, -27.6, 0.9), (-22.0, 18.6, 1.0), (28.0, 0.6, 0.8)):
        m.plant("tree", g(x, z), s=s)
    m.gather("crystal", g(-4.0, -12.0, 0.1), g(9.6, 11.0, 0.1))
    m.gather("herb", g(-12.0, -16.4), g(24.0, 9.0), g(-26.0, 25.6))
    m.gather("mushroom", g(14.0, 27.4), g(-29.0, -19.0))
    m.gather("copper", g(15.6, -13.4, 0.88), g(c[0] + 6.4, c[2] + 0.6))
    m.footprint(c[0] - 2.8, c[2] - 2.8, 6.4, 5.6)
    m.save(folder, only=only or None)


def frame_of(d):
    """Axes x, y, z of a box lying along d."""
    z = unit(d)
    x = unit(np.cross(UP if abs(z[1]) < 0.95 else vec(1, 0, 0), z))
    return x, np.cross(z, x), z


def bay(P, Q, tear, rng, water, open_lo, open_hi, nu=5):
    """Film between two hoops: sags between them, hangs loose at a rolled edge, dirty where it met the water."""
    n = len(P)
    u = np.linspace(0, 1, nu)[:, None, None]
    sag = 4 * u * (1 - u)
    G = P[None] * (1 - u) + Q[None] * u
    mid = G.mean(1, keepdims=True)
    inward = (mid - G) * vec(0, 1, 1)
    inward = inward / np.maximum(np.linalg.norm(inward, axis=-1, keepdims=True), 1e-3)
    seed = rng.random()
    ripple = noise((G * [1.1, 1.7, 1.7]).reshape(-1, 3), 13).reshape(G.shape[:2])[..., None]
    G = G + inward * (sag * (0.10 + 0.16 * tear) + ripple * 0.05 * np.minimum(sag * 2, 1)) - inward * 0.036
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    L = np.linalg.norm(Q[n // 2] - P[n // 2])
    v = np.linspace(0, 1, n)
    loose = np.maximum((1 - v) ** 3 if open_lo else 0 * v, v ** 3 if open_hi else 0 * v)
    # The rolled edge falls straight down.
    G[..., 1] -= (loose * 0.7)[None] * (0.5 + 0.5 * sag[..., 0])
    du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1)
    nr = np.cross(du, dv)
    nr = nr / np.maximum(np.linalg.norm(nr, axis=-1, keepdims=True), 1e-6)
    if (nr * inward).sum() > 0:
        nr = -nr
    algae = np.clip(1 - (G[..., 1] - water) / 1.1, 0, 1)
    col = np.stack([np.full(G.shape[:2], tear), np.full(G.shape[:2], seed), algae, np.broadcast_to(np.maximum(loose, 0.15 * sag[..., 0]), G.shape[:2])], -1)
    uv = np.stack(np.broadcast_arrays(u[..., 0] * L, run[None]), -1)
    i = (np.arange(nu - 1)[:, None] * n + np.arange(n - 1)[None]).ravel()
    tri = np.concatenate([np.stack([i, i + n, i + n + 1], 1), np.stack([i, i + n + 1, i + 1], 1)])
    p = G.reshape(-1, 3)
    if (np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]) * nr.reshape(-1, 3)[tri[:, 0]]).sum() < 0:
        tri = tri[:, ::-1]
    tan = du / np.maximum(np.linalg.norm(du, axis=-1, keepdims=True), 1e-6)
    return {"pos": p, "nrm": nr.reshape(-1, 3), "tan": tan.reshape(-1, 3), "uv": uv.reshape(-1, 2), "col": col.reshape(-1, 4), "tri": tri}


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
