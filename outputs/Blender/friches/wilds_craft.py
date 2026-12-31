"""What the fair, the theatre and the two baths share: painted wood, brass, glazed tiles and paper lanterns
(surface `craft`, sites/wilds/craft.gdshader), painted boards (`enseigne`), wisteria, carved horses.

A colour is an index of HUES in the shader (the `layer` of ruinlib), a matter its `tint`.
"""
import numpy as np
import shapely
from shapely.geometry import box as rect

from camp_models import BOARDS, CANVAS, CREAM, RAW, TIMBER
from ruinlib import UP, _polys, unit, vec
from wilds_kit import TAU, Chain, Field, merge, occlusion, save_raw, spline, spray, twig_mesh

ROUGE, CREME, VERT, BLEU, OCRE, ROSE, VIOLET, NOIR, OR, LAITON, CUIVRE, FER, AZUR, OUTREMER, CIEL, IVOIRE, BRUN, BAI, GRIS, SAUGE, TURQUOISE, PECHE, GRENAT, MIEL = range(24)
SELLE, ROBE = 30, 31                          # colours of the instance: saddle (by `seed`), coat (`paint`)
PEINT, METAL, CARREAU, PAPIER, DORE, EMAIL, BAIGNE, VITRE = range(8)      # BAIGNE: tiles beside or under water; VITRE: oiled paper of a window, lit at night

# Cells of tex/wilds/enseignes.webp: x, y, width, height in pixels of a 1024 x 768 sheet.
BOARD = {"fete": (0, 0, 1024, 150), "tir": (0, 156, 508, 110), "sucre": (516, 156, 508, 110), "massacre": (0, 272, 508, 110), "billets": (516, 272, 250, 110),
         "manege": (774, 272, 250, 110), "theatre": (0, 388, 676, 120), "soir": (684, 388, 340, 120), "bains": (0, 514, 676, 120), "dames": (684, 514, 165, 120),
         "messieurs": (858, 514, 166, 120), "auberge": (0, 640, 676, 128), "silence": (684, 640, 340, 128)}


def quad(m, a, b, c, d, layer, matter=PEINT, wear=0.4, both=False, nu=1, nv=1, surf="craft", uv0=(0.0, 0.0), bulge=0.0):
    """Four corners in turn; u runs from a to b, v from a to d. Seen from the side where they turn counter-clockwise."""
    a, b, c, d = (np.asarray(p, float) for p in (a, b, c, d))
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
    P = (a * ((1 - u) * (1 - v))[..., None] + b * (u * (1 - v))[..., None] + c * (u * v)[..., None] + d * ((1 - u) * v)[..., None])
    n = unit(np.cross(b - a + c - d, d - a + c - b))
    if bulge:
        P = P + n * (bulge * np.sin(np.pi * u) * np.sin(np.pi * v))[..., None]
    lu, lv = max(np.linalg.norm(b - a), np.linalg.norm(c - d)), max(np.linalg.norm(d - a), np.linalg.norm(c - b))
    uv = np.stack([uv0[0] + (u - 0.5) * lu, uv0[1] + v * lv], -1).reshape(-1, 2)
    i = (np.arange(nu)[:, None] * (nv + 1) + np.arange(nv)[None]).ravel()
    tri = np.concatenate([np.stack([i, i + nv + 1, i + nv + 2], 1), np.stack([i, i + nv + 2, i + 1], 1)])
    p = P.reshape(-1, 3)
    m.add(p, n, uv, layer, tri, wear, matter, tan=unit(b - a), surf=surf)
    if both:
        m.add(p - n * 0.004, -n, uv, layer, tri[:, ::-1], wear, matter, tan=unit(b - a), surf=surf)


def board(m, name, centre, right, up, width, thick=0.05, back=BRUN):
    """Painted sign: `right` and `up` as its reader sees them."""
    x, y, w, h = BOARD[name]
    right, up = unit(right), unit(up)
    n = np.cross(right, up)
    H = width * h / w
    o = np.asarray(centre, float)
    p = [o + right * sx * width / 2 + up * sy * H / 2 + n * thick / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    e = 1.5
    uv = np.array([[x + e, y + h - e], [x + w - e, y + h - e], [x + w - e, y + e], [x + e, y + e]]) / [1024, -768]
    m.add(p, n, uv, 0, [[0, 1, 2], [0, 2, 3]], 0.0, 0, tan=right, surf="enseigne")
    with m.on("craft"):
        m.box(o - n * 0.004, (width + 0.04, H + 0.04, thick), back, PEINT, x=right, y=up, wear=0.7)


def gores(m, centre, profile, sides, layers, matter=PEINT, wear=0.4, turn=0.0, both=True, skip=(), surf="craft", squash=1.0, sag=0.0):
    """Umbrella of flat or bellied gores: profile = [(radius, height)] from the tip down; layers alternate."""
    c = np.asarray(centre, float)
    q = np.asarray(profile, float)
    at = lambda a, r, h: c + vec(np.cos(a) * r, h, np.sin(a) * r * squash)
    for k in range(sides):
        if k in skip:
            continue
        a0, a1 = turn + k * TAU / sides, turn + (k + 1) * TAU / sides
        w = float(np.clip(wear + m.rng.uniform(-0.12, 0.12), 0, 1))
        run = 0.0
        for (r0, h0), (r1, h1) in zip(q[:-1], q[1:]):
            step = np.hypot(r1 - r0, h1 - h0)
            quad(m, at(a1, r1, h1), at(a0, r1, h1), at(a0, r0, h0), at(a1, r0, h0), layers[k % len(layers)], matter, w, both, 2 if sag else 1, 1, surf, (k * 0.37, -run), -sag)
            run += step


def teeth(m, a, b, n, drop, layers, matter=PEINT, wear=0.4, sub=4):
    """Row of rounded scallops hanging from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    for k in range(n):
        p, q = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        t = np.linspace(0, np.pi, sub + 2)
        rim = [(p + q) / 2 + (q - p) / 2 * -np.cos(s) - UP * drop * np.sin(s) for s in t]
        pts = np.array([(p + q) / 2, *rim])
        nn = unit(np.cross(q - p, UP))
        d = unit(q - p)
        uv = np.stack([(pts - p) @ d, (pts - p) @ UP], 1)
        tri = np.array([[0, i, i + 1] for i in range(1, len(rim))])
        for s in (1, -1):
            f = tri if np.cross(pts[1] - pts[0], pts[2] - pts[0]) @ (nn * s) > 0 else tri[:, ::-1]
            m.add(pts + nn * s * 0.002, nn * s, uv, layers[k % len(layers)], f, wear, matter, tan=d, surf="craft")


def globe(m, c, r, layer, sides=8, rings=5, squash=1.0, matter=PAPIER, own=None):
    """Lantern of paper or blown glass."""
    own = m.rng.random() if own is None else own
    a, b = np.meshgrid(np.linspace(0, TAU, sides + 1), np.linspace(-np.pi / 2, np.pi / 2, rings + 1), indexing="ij")
    n = np.stack([np.cos(b) * np.cos(a), np.sin(b), np.cos(b) * np.sin(a)], -1)
    P = np.asarray(c, float) + n * [r, r * squash, r]
    i = (np.arange(sides)[:, None] * (rings + 1) + np.arange(rings)[None]).ravel()
    tri = np.concatenate([np.stack([i, i + 1, i + rings + 2], 1), np.stack([i, i + rings + 2, i + rings + 1], 1)])
    p = P.reshape(-1, 3)
    if np.sum(np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]) * n.reshape(-1, 3)[tri[:, 0]]) < 0:
        tri = tri[:, ::-1]
    m.add(p, n.reshape(-1, 3), np.stack([a / TAU, b / np.pi + 0.5], -1).reshape(-1, 2), layer, tri, own, matter, surf="craft")


def festoon(m, a, b, sag=0.6, every=1.5, r=0.15, layers=(ROUGE, MIEL, CREME, VERT, ROSE), lost=0.2):
    """Rope of paper lanterns between two points. Returns where they hang."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    at = lambda t: a + (b - a) * t - UP * sag * 4 * t * (1 - t)
    with m.on("wood"):
        m.rod([at(t) for t in np.linspace(0, 1, max(6, int(L / 1.2)))], 0.012, CANVAS, CREAM, 4)
    n, out = int(L / every), []
    for i in range(n):
        if m.rng.random() < lost:
            continue
        s = r * m.rng.uniform(0.8, 1.2)
        p = at((i + 0.5) / n) - UP * (s * 1.1 + 0.05)
        globe(m, p, s, layers[int(m.rng.integers(len(layers)))], squash=float(m.rng.choice([0.85, 1.0, 1.35])))
        with m.on("craft"):
            m.lathe(p + UP * s * 0.9, [(0.0, 0.05), (s * 0.32, 0.04), (s * 0.34, 0.0)], LAITON, METAL, 6)
        out.append(p)
    return out


def striped(m, grid, dyes, wind=0.0, wear=None):
    """Striped awning: a grid of points (stripes, along the fall, 3); one cloth per stripe."""
    from camp_models import CANVAS
    P = np.asarray(grid, float)
    for i in range(len(P) - 1):
        d = dyes[i % len(dyes)]
        if d is None:
            continue
        a, b = P[i], P[i + 1]
        mid = (a + b) / 2 - UP * 0.015
        w = np.zeros((3, P.shape[1])) if np.isscalar(wind) and wind == 0 else np.broadcast_to(wind, (3, P.shape[1]))
        m.sheet(np.stack([a, mid, b]), CANVAS, d, w)


# ================================================================ glazed tiles

TILE = 0.15


def tiles(m, poly, O, U, V, hue, matter=CARREAU, wear=0.3, cell=1.5, lift=0.0):
    """Tiled face over a polygon (metres along U and V); the side seen is U x V."""
    O, U, V = (np.asarray(q, float) for q in (O, U, V))
    n = np.cross(U, V)
    x0, y0, x1, y1 = poly.bounds
    for i in range(int(np.floor(x0 / cell)), int(np.ceil(x1 / cell))):
        for j in range(int(np.floor(y0 / cell)), int(np.ceil(y1 / cell))):
            for g in _polys(poly.intersection(rect(i * cell, j * cell, (i + 1) * cell, (j + 1) * cell))):
                if g.area < 0.004:
                    continue
                v, t = m.fill(shapely.geometry.polygon.orient(g, 1.0))
                P = O + v[:, :1] * U + v[:, 1:] * V + n * lift
                if np.cross(P[t[0, 1]] - P[t[0, 0]], P[t[0, 2]] - P[t[0, 0]]) @ n < 0:
                    t = t[:, ::-1]
                m.add(P, n, v, hue, t, wear, matter, tan=U, surf="craft")


def mosaic(m, G, O, U, V, matter=CARREAU, wear=0.3, inside=None, uv0=(0.0, 0.0), run=8, lift=0.0):
    """Picture in tiles: G[row from the bottom][column] is a colour, -1 leaves a gap. `inside`: polygon kept (metres)."""
    O, U, V = (np.asarray(q, float) for q in (O, U, V))
    G = np.asarray(G).copy()
    h, w = G.shape
    if inside is not None:
        cx, cy = np.meshgrid((np.arange(w) + 0.5) * TILE + uv0[0], (np.arange(h) + 0.5) * TILE + uv0[1])
        G[~shapely.contains_xy(inside, cx, cy)] = -1
    n = np.cross(U, V)
    quads, hues = [], []
    for r in range(h):
        c = 0
        while c < w:
            e = c + 1
            while e < w and e - c < run and G[r, e] == G[r, c]:
                e += 1
            if G[r, c] >= 0:
                quads.append([[c, r], [e, r], [e, r + 1], [c, r + 1]])
                hues.append(G[r, c])
            c = e
    if not quads:
        return
    q = np.array(quads, float).reshape(-1, 2) * TILE + uv0
    i = np.arange(len(quads))[:, None] * 4
    m.add(O + q[:, :1] * U + q[:, 1:] * V + n * lift, n, q, np.repeat(hues, 4), np.concatenate([i + [0, 1, 2], i + [0, 2, 3]]), wear, matter, tan=U, surf="craft")


def motif(rows, n, hues):
    """Repeats a small pattern of letters along n tiles; first row on top."""
    G = np.array([[hues.get(ch, -1) for ch in r] for r in rows])[::-1]
    return np.tile(G, (1, n // G.shape[1] + 1))[:, :n]


# ================================================================ wisteria

def tufts(folder, name="roue_glycine"):
    """Three masses of leaves with their hanging clusters, drawn close and from afar."""
    for i in range(3):
        rng = np.random.default_rng(700 + i)
        for far in (False, True):
            out = []
            n_leaf, n_bloom = (9, 14) if far else (26, 42)
            for k in range(n_leaf):
                y = 1 - (k + 0.5) / n_leaf * 1.5
                a = k * 2.39996 + rng.uniform(-0.3, 0.3)
                s = np.sqrt(max(0.0, 1 - y * y))
                d = vec(np.cos(a) * s, y * 0.55, np.sin(a) * s)
                p = d * rng.uniform(0.55, 1.0) * 0.95
                along = unit(vec(d[0], 0.15 - 0.4 * rng.random(), d[2]) + rng.normal(size=3) * 0.25)
                up = unit(d + UP * 0.9 + rng.normal(size=3) * 0.3)
                size = rng.uniform(0.95, 1.3) * (1.55 if far else 1.0)
                out.append(spray(p, along, unit(up - along * (up @ along)), size, 4 + int(rng.integers(4)), (4, 2), 0.25, 1 if far else 2, 1 if far else 2, vec(0, -0.4, 0),
                                 float(np.clip(0.5 + 0.5 * y + 0.1, 0.35, 1)), 0.5, rng.random()))
            for k in range(n_bloom):
                a = k * 2.39996 + 1.0
                r = 1.06 * np.sqrt((k + 0.5) / n_bloom)
                p = vec(np.cos(a) * r, 0.16 - 0.52 * r * r + rng.uniform(-0.22, 0.12), np.sin(a) * r)
                size = rng.uniform(0.85, 1.35) * (1.5 if far else 1.0)
                up = unit(vec(np.cos(a + rng.uniform(-0.9, 0.9)), 0.05, np.sin(a + rng.uniform(-0.9, 0.9))))
                along = unit(vec(rng.normal() * 0.08, -1, rng.normal() * 0.08))
                g = spray(p, along, unit(up - along * (up @ along)), size, int(rng.integers(4)), (4, 2), 0.02, 1, 1 if far else 2, vec(0, 0.6, 0), rng.uniform(0.75, 1.0), 0.9, rng.random())
                out.append(g)
            save_raw(folder, f"{name}{i}{'_loin' if far else ''}", {"glycine": merge(out)}, lod_over=10 ** 9)


def liana(points, r0, r1, turns=0.0, strands=1, spread=0.0, rng=None):
    """Twisted stems along a line: chains for twig_mesh."""
    out = []
    q = spline(np.asarray(points, float), 0.45)
    n = len(q)
    t = np.linspace(0, 1, n)
    d = unit(np.gradient(q, axis=0))
    ref = np.where(np.abs(d[:, 1:2]) > 0.8, [[1.0, 0, 0]], [[0, 1.0, 0]])
    x = unit(np.cross(ref, d))
    y = np.cross(d, x)
    for s in range(strands):
        a = turns * TAU * t + s * TAU / strands
        wob = 1 + (0.25 * np.sin(t * 23 + s * 2) if rng is not None else 0)
        p = q + (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y) * (spread * wob)[:, None] if spread else q
        out.append(Chain(p, (r0 + (r1 - r0) * t) * (1.0 if s == 0 else 0.72)))
    return out


# ================================================================ the horses

def horse(folder, name="roue_cheval", h=0.030):
    """Wooden horse of a roundabout, at a gallop towards +x, its brass pole through the withers (origin on the floor under it)."""
    parts = []           # chains, colour, matter

    def limb(pts, colour, matter=PEINT, blend=0.09):
        q = np.asarray(pts, float)
        parts.append((Chain(q[:, :3], q[:, 3], blend=blend), colour, matter))
    lift = 0.32
    y = lambda v: v + lift
    limb([(-0.44, y(.80), 0, .195), (-0.15, y(.79), 0, .20), (0.14, y(.80), 0, .20), (0.42, y(.85), 0, .175)], ROBE)
    limb([(0.42, y(.92), 0, .150), (0.56, y(1.10), 0, .112), (0.66, y(1.29), 0, .088)], ROBE, blend=0.14)
    limb([(0.655, y(1.33), 0, .088), (0.79, y(1.24), 0, .070), (0.92, y(1.11), 0, .050), (0.955, y(1.07), 0, .046)], ROBE, blend=0.05)
    for s in (-1, 1):
        limb([(0.62, y(1.39), .045 * s, .030), (0.60, y(1.475), .055 * s, .010)], ROBE, blend=0.03)
        # Forelegs: one folded, one reaching out.
        front = [(0.40, y(.74), .10 * s, .088), (0.62, y(.62), .11 * s, .054), (0.60, y(.42), .11 * s, .036), (0.50, y(.30), .11 * s, .034)] if s > 0 else \
                [(0.40, y(.74), .10 * s, .088), (0.66, y(.72), .11 * s, .056), (0.86, y(.60), .11 * s, .037), (0.95, y(.46), .11 * s, .034)]
        limb(front, ROBE, blend=0.07)
        e, d = np.array(front[-1][:3]), unit(np.array(front[-1][:3]) - np.array(front[-2][:3]))
        limb([(*e, .040), (*(e + d * 0.075), .050)], OR, DORE, 0.02)
        k = 0.06 * s
        hind = [(-0.46, y(.74), .10 * s, .120), (-0.50 + k, y(.52), .11 * s, .070), (-0.72 + k, y(.38), .11 * s, .044), (-0.80 + k, y(.18), .11 * s, .034)]
        limb(hind, ROBE, blend=0.08)
        e, d = np.array(hind[-1][:3]), unit(np.array(hind[-1][:3]) - np.array(hind[-2][:3]))
        limb([(*e, .040), (*(e + d * 0.075), .050)], OR, DORE, 0.02)
    # Mane blown to one side, forelock, tail.
    for i, t in enumerate(np.linspace(0, 1, 7)):
        a = vec(0.40 + 0.22 * t, y(1.02 + 0.37 * t), 0.02)
        limb([(*a, .040), (*(a + vec(-0.085, -0.02, 0.055)), .036), (*(a + vec(-0.13, -0.12 - 0.02 * (i % 2), 0.10)), .014)], CREME, blend=0.02)
    limb([(0.66, y(1.42), 0, .034), (0.74, y(1.35), .012, .022), (0.79, y(1.27), .02, .010)], CREME, blend=0.02)
    limb([(-0.60, y(.90), 0, .050), (-0.76, y(.90), 0, .058), (-0.90, y(.72), .02, .062), (-0.93, y(.50), .03, .050), (-1.02, y(.34), .02, .016)], CREME, blend=0.04)
    # Saddle, cloth and breast strap.
    limb([(-0.17, y(.975), 0, .080), (0.0, y(.955), 0, .075), (0.13, y(.985), 0, .072)], SELLE, blend=0.03)
    for s in (-1, 1):
        limb([(-0.10, y(.90), .165 * s, .050), (-0.08, y(.74), .185 * s, .046), (0.06, y(.74), .185 * s, .046), (0.08, y(.90), .165 * s, .050)], SELLE, blend=0.03)
        limb([(0.05, y(.66), .195 * s, .016), (0.05, y(.52), .20 * s, .022)], OR, DORE, 0.01)
    a = np.linspace(-np.pi * 0.9, np.pi * 0.9, 11)
    limb([(0.10 + 0.50 * np.cos(q) ** 2 * (np.cos(q) > 0), y(.86) + 0.015 * np.cos(q * 3), np.sin(q) * .200, .017) for q in a], OR, DORE, 0.008)
    f = Field((-1.15, 0.36, -0.30), (1.10, 1.90, 0.30), h)
    for c, _, _ in parts:
        f.chain(c)
    v, n, t = f.surface()
    # Colour of the nearest part.
    from wilds_kit import nearest_limb
    lim, turn, run, rad, gap, axis, side = nearest_limb(v, [c for c, _, _ in parts])
    colour, matter = np.array([p[1] for p in parts])[lim], np.array([p[2] for p in parts])[lim]
    ao = occlusion(v, n, v[t], 32, 0.8)
    # One colour per triangle: vertices on a border are doubled.
    first = np.stack([colour[t], matter[t]], -1)
    main = np.where((first[:, 1] == first[:, 2]).all(-1)[:, None], first[:, 1], first[:, 0])
    key = np.stack([t.ravel(), np.repeat(main[:, 0], 3), np.repeat(main[:, 1], 3)], 1)
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    src = uniq[:, 0]
    tangent = unit(np.cross(axis[src], n[src]) + 1e-6)
    g = {"pos": v[src], "nrm": n[src], "tan": tangent, "uv": np.stack([turn[src] * TAU * rad[src], run[src]], 1),
         "col": np.stack([(uniq[:, 1] * 8 + 4) / 255, ao[src], np.full(len(src), 0.34), (uniq[:, 2] * 8 + 4) / 255], 1), "tri": inv.reshape(-1, 3)}
    save_raw(folder, name, {"craft": g}, lod_over=1500)
