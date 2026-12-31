"""Le Berce-Colline : corps, pattes, cou et tête sculptés d'un seul tenant, puis allégés pour le jeu.

    blender -b --factory-startup --python-exit-code 1 -P colosse_corps.py -- <dossier brut> [vues]

Écrit corps.bin / corps.json : maillage (positions, normales, couleurs, os), collisions par pièce, points
de semis (lierre, voiles, racines). plus/colosse/bake.gd en fait models/colosse/*.res.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beast_kit import *
import colosse_forme as cf
from colosse_forme import HIP, KNEE, ANKLE, NECK, HEAD, EYE, EYE_R, BONES, LEGS, leg, land, rim

OUT = Path(argv()[0])
OUT.mkdir(parents=True, exist_ok=True)
VIEWS = "vues" in argv()
QUICK = "vite" in argv()
S = cf.K
EARS = ["oreille_g", "oreille_d"]
ALL = BONES + EARS
rng = np.random.default_rng(41)


def P(*p):
    return np.array(p, F) * S


def ball(c, r, **k):
    return Ball(P(*c), np.array(r if np.ndim(r) else (r,) * 3, F) * S, **k)


def tube(pts, rx, ry=None, **k):
    return Tube(np.array(pts, F) * S, np.array(rx, F) * S, None if ry is None else np.array(ry, F) * S, **k)


class Land:
    """Le pays : tout ce qui est sous land(x, z), dans le contour du dos."""
    def bounds(s):
        return P(-14, 30.5, -28), P(14, 41, 29)

    def __call__(s, x, y, z):
        X, Y, Z = x / S, y / S, z / S
        top = land(X, Z)
        r = rim(X, Z)
        d = np.maximum((Y - top) * 0.8, (31.8 - Y) * 0.6)
        d = np.maximum(d, (r - 1.09) * 8.0)
        return (d * S).astype(F)


# ------------------------------------------------------------------ le corps

def leg_radius(y):
    """Rayon de la colonne selon la hauteur."""
    return np.interp(y, [0, 1.5, 3.2, 6, 10, 15, 20, 25, 30], [4.0, 3.4, 2.75, 2.5, 2.6, 3.05, 3.6, 4.3, 4.6])


def leg_axis(k, y):
    h, n, a = leg(k)
    y = np.asarray(y, float)
    t = np.where(y > n[1], (y - n[1]) / (h[1] - n[1]), (y - a[1]) / (n[1] - a[1]))[..., None]
    c = np.where((y > n[1])[..., None], n + (h - n) * t, a + (n - a) * np.clip(t, 0, 1))
    # le genou est un arrondi, pas un angle
    soft = np.exp(-((y - n[1]) / 3.0) ** 2)[..., None]
    c = c + soft * np.array([0, 0, 0.75])
    c[..., 1] = y
    return c


def body():
    h = 0.020 if QUICK else 0.0125
    f = Field(P(-15.6, -0.8, -46.5), P(15.6, 41.5, 30.5), h, sym=False)
    f.add(tube([(0, 29.0, -23.5), (0, 29.3, -16.5), (0, 30.4, -7), (0, 30.7, 3), (0, 29.8, 13.5), (0, 29.0, 23.5)],
               [6.6, 9.7, 11.0, 11.2, 10.3, 6.8], [(5, 6.2), (6.6, 8.6), (5.6, 6.2), (5.4, 6.0), (6.4, 8.2), (5.2, 6.4)], p=2.3, n=26), 0, "torse")
    # échine d'arches sous le ventre : la nef
    f.cut(ball((0, 17.5, 0), (7.4, 8.4, 13.0)), 0.22)
    for sx in (-1, 1):
        f.add(ball((8.0 * sx, 28.4, -17.2), (4.7, 7.6, 6.3)), 0.30, "epaule")
        f.add(ball((8.0 * sx, 27.8, 17.2), (4.9, 7.8, 6.8)), 0.30, "epaule")
    f.add(Land(), 0.10, "pays")
    # pattes
    for k in LEGS:
        ys = np.array([29.0, 25, 21, 18, 15, 12, 9, 6, 3.2, 1.2])
        c = leg_axis(k, ys)
        c[-1, 1] = 1.2
        f.add(tube(c, leg_radius(ys), n=24), 0.22, "patte")
        o = c[-1]
        sx = LEGS[k][0]
        for i, a in enumerate(np.radians([-74, -44, -15, 15, 44, 74, 118, 180, 242])):
            a = a + rng.normal(0, 0.07)
            d = np.array([np.sin(a), 0, -np.cos(a)])
            L = (4.75 if i < 6 else 3.9) * rng.uniform(0.93, 1.05)
            f.add(tube([o + d * 0.9 + (0, 3.4, 0), o + d * 2.4 + (0, 1.35, 0), o + d * (L - 0.9) + (0, -0.15, 0), o + d * L + (0, -0.95, 0)],
                       [1.35, 1.15, 0.85, 0.45], n=10), 0.055, "orteil")
        # racines qui s'enroulent, de l'épaule au pied
        for i in range(6):
            a0 = i / 6 * 2 * np.pi + rng.uniform(-0.3, 0.3)
            tw = rng.choice([-1, 1]) * rng.uniform(0.5, 1.5)
            y = np.linspace(31.0 if np.cos(a0) * sx > -0.2 else 25.0, 0.4, 12)
            c = leg_axis(k, y)
            u = (31 - y) / 31
            a = a0 + tw * u + 0.16 * np.sin(u * 14 + i)
            r = leg_radius(y) + 0.22 + 0.12 * np.sin(u * 9 + i * 2)
            r = np.where(y < 2.0, r + 0.25, r)
            q = c + np.stack([np.sin(a) * r, 0 * a, -np.cos(a) * r], -1)
            w = rng.uniform(0.42, 0.85)
            f.add(tube(q, np.interp(u, [0, 0.15, 0.8, 1], [0.25, 1, 0.8, 0.9]) * w, n=44), 0.016, "racine")
    # cou
    pts = [(0, 30.6, -16.5)] + [tuple(p) for p in NECK] + [tuple(HEAD + (0, 0.1, 0.6))]
    rx = [6.4, 5.2, 4.6, 4.05, 3.65, 3.3, 3.05, 2.9, 2.8, 2.6]
    f.add(tube(pts, rx, [(5.2, 6.2), (4.4, 6.2), (3.7, 5.6), (3.2, 4.8), (2.9, 4.3), (2.7, 3.8), (2.6, 3.4), (2.55, 3.1), (2.5, 2.9), (2.4, 2.6)], n=40, p=2.2), 0.30, "cou")
    for i in range(7):
        a0 = [0.9, -0.9, 1.7, -1.7, 2.5, -2.5, 3.14][i] + rng.uniform(-0.15, 0.15)
        t = np.linspace(0.02, 1, 15)
        c, r = spline(np.array(pts, F), 15), spline(np.array(rx, F), 15)[:, 0]
        a = a0 + 0.35 * np.sin(t * 6 + i)
        g = unit(np.gradient(c, axis=0))
        u = unit(np.cross(np.cross(g, (0, 1, 0)), g))
        s_ = np.cross(g, u)
        q = c + (np.cos(a) * r * 1.06)[:, None] * u + (np.sin(a) * r * 1.06)[:, None] * s_
        f.add(tube(q, np.interp(t, [0, 0.1, 0.8, 1], [0.7, 0.6, 0.36, 0.2]) * rng.uniform(0.8, 1.15), n=40), 0.018, "racine")
    # côtes : grosses racines qui tiennent la colline par en dessous
    for i, z in enumerate(np.linspace(-11.5, 12.5, 9)):
        a = np.linspace(np.radians(-15), np.radians(195), 22)
        zz = z + 1.1 * np.sin(a * 2 + i * 1.7) + 0.5 * np.sin(a * 5 + i)
        cy = np.interp(zz, [-16.5, -7, 3, 13.5], [29.3, 30.4, 30.7, 29.8])
        # suit le ventre creusé : on cherche la peau en partant du bas
        q = []
        for aa, z_, y_ in zip(a, zz, cy):
            d = np.array([np.cos(aa), -np.sin(aa) if np.sin(aa) > 0 else -np.sin(aa), 0.0])
            lo, hi = 2.0, 13.5
            o = np.array([0, y_ + 1.0, z_])
            for _ in range(14):
                m = (lo + hi) / 2
                p = (o + d * m) * S
                ix = [int(round((p[c] - f.lo[c]) / f.h)) for c in range(3)]
                inside = all(0 <= ix[c] < f.d.shape[c] for c in range(3)) and f.d[tuple(ix)] < 0
                lo, hi = (m, hi) if inside else (lo, m)
            q.append(o + d * (lo + 0.05))
        f.add(tube(np.array(q), rng.uniform(0.40, 0.72) * np.interp(np.linspace(0, 1, 22), [0, 0.1, 0.9, 1], [0.35, 1, 1, 0.35]), n=60), 0.035, "racine")
    # gorge sous le gazon : le pays déborde, la terre est en retrait
    x, y, z = np.meshgrid(*[a / S for a in f.ax], indexing="ij", sparse=True)
    band = np.exp(-((y - (np.minimum(land(np.clip(x, -10, 10), z), 37.4) - 3.5)) / 0.95) ** 2) * (cf.sm(27.5, 24.5, np.abs(z)))
    band = band * np.clip(0.45 + 0.6 * np.sin(z * 0.43 + np.sign(x) * 1.9) * np.sin(z * 0.19 + 1) + 0.35 * np.sin(z * 1.1 + x), 0, 1)
    f.d += (0.085 * band * (np.abs(f.d) < 0.14)).astype(F)
    return f


def sample(vol, lo, h, p):
    """Lecture trilinéaire d'un volume aux points p."""
    q = (p - lo) / h
    n = np.array(vol.shape)
    q = np.clip(q, 0, n - 1.001)
    i = q.astype(int)
    t = (q - i).astype(F)
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                r = r + vol[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c] * (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2])
    return r


def boxblur(v, r):
    for ax in range(3):
        n = v.shape[ax]
        c = np.cumsum(np.concatenate([np.zeros_like(np.take(v, [0], ax)), v], ax), ax)
        hi, lo = np.minimum(np.arange(n) + r + 1, n), np.maximum(np.arange(n) - r, 0)
        v = (np.take(c, hi, ax) - np.take(c, lo, ax)) / (2 * r + 1)
    return v.astype(F)


def shade(f, m, ground=True):
    """Occlusion à trois échelles, d'après la matière autour de chaque point."""
    st = 4
    occ = (f.d[::st, ::st, ::st] < 0).astype(F)
    if ground:
        occ[:, :max(1, int((0 - f.lo[1]) / (f.h * st)) + 1)] = 1.0
    h = f.h * st
    n = m.normals()
    ao = np.ones(len(m.v), F)
    for R, k in ((1.4, 0.8), (3.6, 0.9), (8.0, 0.75)):
        r = max(1, int(R * S / h / 2))
        v = boxblur(boxblur(occ, r), r)
        o = sample(v, f.lo, h, m.v + n * R * S * 0.75)
        ao *= 1 - k * np.clip((o - 0.05) / 0.8, 0, 1)
    return ao


def is_land(p):
    """Part de pays d'un point (m) : 1 sur le gazon du dos."""
    r = rim(p[:, 0], p[:, 2])
    return cf.sm(1.6, 0.5, land(p[:, 0], p[:, 2]) - p[:, 1]) * cf.sm(1.16, 1.02, r) * (p[:, 1] > 30)


def detail(m, head=False):
    """Peau : strates de pierre sur les flancs, fibres de racine le long des pattes et du cou."""
    p = m.v / S
    n = m.normals()
    if head:
        w = m.a["fin"]
        a = ridged(p * (1.0, 1.0, 0.55), 0.55, 4) - 0.62
        b = fbm(p, 0.9, 4)
        c = ridged(p * (1.6, 1.6, 0.8), 1.7, 3) - 0.6
        m.push((0.20 * a + 0.10 * b + 0.05 * c) * w * S)
        return
    top = is_land(p)
    legs = cf.sm(24, 17, p[:, 1])
    neck = cf.sm(-23, -29, p[:, 2]) * (p[:, 1] > 24)
    hide = (1 - top) * (1 - legs) * (1 - neck)
    strata = ridged(p * (0.10, 0.62, 0.10) + fbm(p, 0.12, 2)[:, None] * 0.7, 1.0, 4) - 0.66
    blocks = np.minimum(cells(p * (0.8, 1.5, 0.8) + fbm(p, 0.3, 2)[:, None] * 0.5, 0.42)[1], 0.35) - 0.2
    fibre = ridged(p * (1.0, 0.13, 1.0) + fbm(p, 0.22, 2)[:, None] * 0.6, 0.75, 4) - 0.64
    nf = ridged(p * (1.0, 0.45, 0.30) + fbm(p, 0.22, 2)[:, None] * 0.6, 0.7, 4) - 0.64
    big = fbm(p, 0.14, 3)
    under = cf.sm(-0.2, -0.75, n[:, 1])
    m.push((hide * (1.5 * strata * (1 - 0.5 * under) + 1.1 * blocks * (1 - under) + 0.55 * big) + legs * (1.05 * fibre + 0.30 * big) + neck * (0.85 * nf + 0.35 * big)
            + top * 0.05 * fbm(p, 0.8, 3)) * S)
    n = m.normals()
    fine = fbm(p, 1.6, 3) * 0.11 + (ridged(p * (1, 0.4, 1), 1.4, 3) - 0.62) * 0.16
    m.push(fine * (1 - top) * S)


# ------------------------------------------------------------------ la tête

def head():
    """Dessinée à l'échelle 1 autour de HEAD, puis agrandie de HK."""
    k = cf.HK
    at = lambda p: (HEAD + (np.asarray(p, float) - HEAD) * k) * S
    hball = lambda c, r, **q: Ball(at(c), np.array(r if np.ndim(r) else (r,) * 3, F) * S * k, **q)
    htube = lambda pts, rx, ry=None, **q: Tube(at(np.array(pts, float)), np.array(rx, F) * S * k, None if ry is None else np.array(ry, F) * S * k, **q)
    h = 0.0085 if QUICK else 0.0056
    f = Field(at((-0.5, 37.0, -59.5)), at((7.4, 47.0, -44.2)), h, sym=True)
    f.add(htube([HEAD + (0, 0.1, 1.7), HEAD + (0, 0.25, -0.6), HEAD + (0, 0.35, -2.6)], [2.05, 2.3, 2.5], [2.0, 2.2, 2.4]), 0, "crane")
    f.add(hball((0, 43.0, -49.2), (2.8, 2.5, 3.2)), 0.12, "crane")
    f.add(htube([(0, 42.75, -49.6), (0, 42.25, -52.3), (0, 41.55, -54.8), (0, 41.1, -56.6)], [2.45, 2.18, 2.02, 2.0], [(2.15, 1.7), (1.9, 1.6), (1.68, 1.45), (1.5, 1.35)], p=2.3, n=16), 0.12, "museau")
    f.add(hball((0, 41.05, -57.0), (2.0, 1.55, 1.2)), 0.10, "museau")
    f.add(htube([(0, 41.0, -48.6), (0, 40.1, -51.8), (0, 39.65, -54.8), (0, 39.65, -56.7)], [2.0, 1.8, 1.68, 1.45], [(1.0, 1.0), (0.9, 0.95), (0.8, 0.85), (0.6, 0.72)], n=14), 0.045, "machoire")
    f.add(hball((1.8, 41.6, -50.6), (1.3, 1.6, 2.4)), 0.10, "joue")
    # la ligne de la bouche, qui remonte un peu au coin
    f.fold(htube([(0.0, 40.12, -58.3), (1.25, 40.12, -57.8), (1.98, 40.2, -56.1), (2.14, 40.5, -54.1), (2.3, 41.1, -52.5)], [0.10] * 5, n=26), 0.036, 0.024)
    f.fold(htube([(0.0, 41.2, -58.3), (0.0, 40.2, -58.3)], [0.06] * 2, n=6), 0.014, 0.014)
    # narines en virgule
    f.cut(htube([(0.66, 41.5, -58.1), (1.08, 41.65, -57.85), (1.36, 41.4, -57.4)], [0.20, 0.28, 0.10], n=10), 0.014, "narine")
    f.add(htube([(0.45, 41.78, -57.95), (1.05, 42.0, -57.65), (1.55, 41.65, -57.1)], [0.22, 0.27, 0.22], n=10), 0.05)
    # l'oeil sous son arcade moussue
    f.cut(hball((2.62, 42.6, -52.1), (0.9, 0.75, 1.5)), 0.07)
    f.eye(EYE * S, EYE_R * S, (0.93, 0.06, -0.36), opening=0.66, lid=1.22, k=0.036)
    f.add(htube([(1.35, 44.05, -53.2), (2.15, 44.2, -52.0), (2.58, 43.98, -50.6), (2.35, 43.2, -49.2)], [0.20, 0.46, 0.46, 0.20], n=16), 0.085, "arcade")
    f.fold(htube([(2.4, 41.7, -52.6), (2.8, 41.5, -51.4), (2.8, 41.75, -50.1)], [0.08] * 3, n=12), 0.014, 0.018)
    # rides le long du nez
    for i, z in enumerate((-53.4, -54.2, -55.0, -55.7)):
        t = z + 54
        f.fold(htube([(0, 43.75 + t * 0.28, z), (1.1, 43.4 + t * 0.28, z - 0.12), (2.0, 42.4 + t * 0.26, z + 0.1)], [0.05] * 3, n=12), 0.011, 0.016)
    # bosse du front : un petit jardin
    f.add(hball((0, 44.8, -48.5), (2.1, 1.0, 2.5)), 0.10, "jardin")
    # oreilles tombantes, comme des feuilles lourdes
    f.add(htube([(1.9, 44.2, -48.0), (3.5, 44.85, -47.6), (4.9, 43.8, -47.3), (5.65, 41.5, -47.3), (5.75, 38.9, -47.6)], [0.62, 1.02, 1.4, 1.2, 0.20], [(0.5, 0.45), (0.42, 0.34), (0.34, 0.26), (0.26, 0.22), (0.1, 0.1)],
                up=[(0.1, 1, 0), (0.35, 1, 0), (1, 0.75, 0), (1, 0.15, 0), (1, 0, 0)], n=24), 0.06, "oreille")
    f.fold(htube([(3.3, 45.2, -47.6), (5.2, 44.0, -47.3), (6.0, 41.5, -47.3)], [0.07] * 3, n=16), 0.014, 0.024)
    return f


# ------------------------------------------------------------------ os

def weights(p):
    """Poids par os, d'après la place de chaque point au repos."""
    W = np.zeros((len(p), len(ALL)), F)
    ix = {n: i for i, n in enumerate(ALL)}
    rest = np.ones(len(p))
    for k in LEGS:
        c = leg_axis(k, np.clip(p[:, 1], 0, 30))
        d = np.hypot(p[:, 0] - c[:, 0], p[:, 2] - c[:, 2]) - leg_radius(np.clip(p[:, 1], 0, 30))
        lim = np.where(p[:, 1] < 19, 6.0, 1.6)
        mem = np.clip(1 - d / lim, 0, 1)
        mem = cf.sm(0, 1, mem) * cf.sm(30.5, 21.5, p[:, 1])
        mem = np.where(p[:, 1] < 17.5, (np.sign(p[:, 0]) == LEGS[k][0]) & (np.sign(p[:, 2]) == LEGS[k][1]), mem)
        knee = cf.sm(17.6, 12.4, p[:, 1] + (p[:, 2] - c[:, 2]) * 0.10)
        foot = cf.sm(3.9, 2.3, p[:, 1])
        W[:, ix["cuisse_" + k]] = mem * (1 - knee)
        W[:, ix["jambe_" + k]] = mem * knee * (1 - foot)
        W[:, ix["pied_" + k]] = mem * knee * foot
        rest = rest - mem
    pts = np.vstack([NECK, HEAD])
    seg = np.diff(pts, axis=0)
    ln = np.linalg.norm(seg, axis=1)
    acc = np.concatenate([[0], np.cumsum(ln)])
    arc = np.full(len(p), -9.0)
    best = np.full(len(p), 1e9)
    for i in range(len(seg)):
        t = (p - pts[i]) @ seg[i] / ln[i] ** 2
        t = np.clip(t, -9 if i == 0 else 0, 1 if i < len(seg) - 1 else 9)
        d = np.linalg.norm(p - pts[i] - np.clip(t, 0, 1)[:, None] * seg[i], axis=1)
        m = d < best - 1e-6
        best[m], arc[m] = d[m], acc[i] + t[m] * ln[i]
    front = (p[:, 2] < -14) & (p[:, 1] > 19)
    arc = np.where(front, arc, -9)
    # le devant du pays ne se plie pas
    lnd = is_land(p) * cf.sm(-25.5, -23.0, p[:, 2])
    names = ["torse"] + ["cou%d" % i for i in range(len(NECK))] + ["tete"]
    step = np.zeros((len(p), len(names) + 1))
    step[:, 0] = 1
    for i in range(len(pts)):
        half = 2.4 if i == 0 else 1.7
        step[:, i + 1] = cf.sm(-half, half, arc - acc[i])
    nk = step[:, :-1] - step[:, 1:]
    nk[:, 1:] *= (1 - lnd)[:, None]
    nk[:, 0] = 1 - nk[:, 1:].sum(1)
    for i, n in enumerate(names):
        W[:, ix[n]] += rest * nk[:, i]
    return W


def green(m, ao, f=None):
    """Couleurs du jeu : occlusion, mousse, humidité des creux, gazon."""
    p = m.v / S
    n = m.normals()
    top = is_land(p)
    up = n[:, 1]
    cav = np.clip(m.cavity(8) / (0.012), -1, 1)
    drift = fbm(p, 0.16, 4)
    moss = cf.sm(-0.15, 0.75, up + 0.55 * drift + 0.25 * cav + 0.15 * (p[:, 1] < 14)) * cf.sm(0.10, 0.5, ao + 0.1)
    moss = np.maximum(moss, 0.75 * cf.sm(0.05, 0.4, drift + 0.3 * cav) * cf.sm(9, 1, p[:, 1]))
    wet = np.clip(0.5 + 0.5 * cav, 0, 1)
    return np.stack([ao, moss, wet, top], 1).astype(F)


# ------------------------------------------------------------------ sortie

class Blob:
    def __init__(s):
        s.b = bytearray()

    def put(s, a, kind):
        a = np.ascontiguousarray(a, kind)
        o = len(s.b)
        s.b += a.tobytes()
        return [o, len(a)]


def to_limits(W):
    o = np.argsort(-W, 1)[:, :4]
    q = np.take_along_axis(W, o, 1)
    q[q < 0.03] = 0
    q /= np.maximum(q.sum(1, keepdims=True), 1e-9)
    return o, q


def lighten(hi, name, tris, keep):
    ob, lm, src = low_mesh(hi, name, tris, keep)
    return ob, lm, src


def main():
    reset() if VIEWS else bpy.ops.wm.read_factory_settings(use_empty=True)
    f = body()
    m = f.mesh()
    # le raccord avec la tête est caché dedans
    detail(m)
    ao = shade(f, m)
    col = green(m, ao)
    p = m.v / S
    del f.d
    g = head()
    hm = g.mesh()
    hp = hm.v / S
    hd = HEAD + (hp - HEAD) / cf.HK
    lid = np.minimum(np.linalg.norm(hp - EYE, axis=1), np.linalg.norm(hp - EYE * (-1, 1, 1), axis=1))
    ears = cf.sm(2.9, 3.6, np.abs(hd[:, 0])) * (hd[:, 2] > -49.8) * (hd[:, 2] < -45.6)
    hm.a["fin"] = (cf.sm(1.0, 2.1, lid) * (1 - 0.75 * ears) * cf.sm(-58.6, -55.5, hd[:, 2]) * 0.8 + 0.12).astype(F)
    detail(hm, True)
    hao = shade(g, hm, False)
    hcol = green(hm, hao)
    hcol[:, 3] = 0
    hn = hm.normals()
    hcol[:, 1] = np.maximum(hcol[:, 1] * cf.sm(-57.5, -53.0, hd[:, 2]), cf.sm(44.3, 45.2, hd[:, 1]) * cf.sm(0.2, 0.6, hn[:, 1]) * 1.0)
    hcol[:, 1] *= cf.sm(0.85, 1.35, lid)
    hcol[:, 3] = cf.sm(44.9, 45.4, hd[:, 1]) * cf.sm(0.55, 0.8, hn[:, 1]) * (np.abs(hd[:, 0]) < 2.2)

    # poids gradués : plus fin au bord du pays, aux pieds, sur les racines
    curv = np.abs(m.cavity(3)) / 0.006
    keep = np.clip(0.18 + 0.5 * curv + 0.35 * cf.sm(6, 2, p[:, 1]), 0, 1) * np.where(is_land(p) > 0.5, 0.55, 1.0)
    ob, lm, src = lighten(m, "corps", 60000 if QUICK else 150000, m.relax(keep.astype(F), 3))
    hkeep = np.clip(0.25 + 0.6 * cf.sm(2.6, 1.0, lid) + 0.35 * np.abs(hm.cavity(3)) / 0.004, 0, 1)
    hob, hlm, hsrc = lighten(hm, "tete", 12000 if QUICK else 26000, hm.relax(hkeep.astype(F), 3))

    b = Blob()
    doc = {"bones": [], "parts": []}
    pivots = {"torse": np.array([0, 27.0, 0])}
    for k in LEGS:
        h_, n_, a_ = leg(k)
        pivots["cuisse_" + k], pivots["jambe_" + k], pivots["pied_" + k] = h_, n_, a_
    for i, q in enumerate(NECK):
        pivots["cou%d" % i] = q
    pivots["tete"] = HEAD
    pivots["oreille_g"], pivots["oreille_d"] = HEAD + (np.array([-2.7, 44.5, -47.8]) - HEAD) * cf.HK, HEAD + (np.array([2.7, 44.5, -47.8]) - HEAD) * cf.HK
    doc["bones"] = [{"n": n, "at": [float(x) for x in pivots[n]]} for n in ALL]
    doc["eye"], doc["eye_r"] = [float(x) for x in EYE], EYE_R
    meshes = []
    for name, lm_, hi_, src_, col_ in (("corps", lm, m, src, col), ("tete", hlm, hm, hsrc, hcol)):
        v = lm_.v / S
        hn_ = hi_.relax(hi_.normals(), 1)[src_]
        ln_ = lm_.normals()
        n = unit(np.where((np.einsum("ij,ij->i", hn_, ln_) > 0.35)[:, None], hn_ + ln_ * 0.35, ln_))
        if name == "corps":
            W = weights(v)
        else:
            W = np.zeros((len(v), len(ALL)), F)
            u = HEAD + (v - HEAD) / cf.HK
            e = cf.sm(2.7, 4.2, np.abs(u[:, 0])) * (u[:, 2] > -50.0)
            W[:, ALL.index("tete")] = 1 - e
            W[:, ALL.index("oreille_g")] = e * (v[:, 0] < 0)
            W[:, ALL.index("oreille_d")] = e * (v[:, 0] > 0)
        o, q = to_limits(W)
        c = col_[src_]
        doc["parts"].append({"name": name, "pos": b.put(v, "<f4"), "nrm": b.put(n, "<f4"), "col": b.put(np.clip(c, 0, 1), "<f4"),
                             "bone": b.put(o.astype(F), "<f4"), "weight": b.put(q, "<f4"), "idx": b.put(lm_.f.ravel(), "<i4")})
        meshes.append((v, n, lm_.f, W, c))
        log(name, len(v), "sommets", len(lm_.f), "triangles")

    # collisions : le même corps, très allégé, coupé par os dominant
    solids = []
    q = Mesh(lm.v, lm.f)
    top = is_land(lm.v / S) > 0.5
    so = decimate(q.object("dur"), 16000, np.where(top, 0.55, 0.25))
    sm_ = Mesh(verts_of(so), faces_of(so))
    q = Mesh(hlm.v, hlm.f)
    sh = decimate(q.object("dur_tete"), 2200)
    sh_ = Mesh(verts_of(sh), faces_of(sh))
    v = sm_.v / S
    W = weights(v)
    dom = W.argmax(1)
    face = np.array([np.bincount(t, minlength=len(ALL)).argmax() for t in dom[sm_.f]])
    for i, n in enumerate(ALL):
        t = sm_.f[face == i]
        if n == "tete":
            solids.append({"bone": n, "tri": b.put((sh_.v / S)[sh_.f].reshape(-1, 3), "<f4")})
        elif len(t):
            solids.append({"bone": n, "tri": b.put(v[t].reshape(-1, 3), "<f4")})
            log("dur", n, len(t))
    doc["solids"] = solids

    # semis : points de la peau où pendent lierre, racines et voiles
    v, n, fc, W, c = meshes[0]
    lm.v = lm.v
    P0 = v
    dom = W.argmax(1)
    out_leg = np.zeros(len(v), bool)
    for k in LEGS:
        ax = leg_axis(k, np.clip(v[:, 1], 0, 30))
        side = (v[:, 0] - ax[:, 0]) * LEGS[k][0]
        near = (np.abs(v[:, 0] - ax[:, 0]) < 7) & (np.abs(v[:, 2] - ax[:, 2]) < 8)
        out_leg |= near & (side > 0.2) & (v[:, 1] < 30) & (v[:, 1] > 1.2)
    big = Mesh(v, fc)
    pat = fbm(v, 0.21, 3)
    sow = {}
    legs = (dom >= 1) & (dom <= 8) & (v[:, 1] > 1.0)
    flank = (dom == 0) & (is_land(v) < 0.2)
    sow["lierre"] = big.scatter(1.15, (legs & (out_leg | (pat > 0.05))) | (flank & (np.abs(v[:, 0]) > 5) & (n[:, 1] > -0.5) & (pat > -0.05)), 5)
    sow["cou"] = big.scatter(1.3, (dom >= 13) & (dom <= 20) & (n[:, 1] > -0.4) & (pat > -0.25), 6)
    sow["ventre"] = big.scatter(1.9, flank & (n[:, 1] < -0.45), 7)
    r = rim(v[:, 0], v[:, 2])
    lip = flank | (is_land(v) > 0)
    sow["bord"] = big.scatter(0.95, lip & (np.abs(v[:, 1] - (land(v[:, 0] * 0.93, v[:, 2] * 0.97) - 1.7)) < 0.8) & (r > 0.93) & (v[:, 1] > 31) & (v[:, 2] > -23), 8)
    sow["gorge"] = big.scatter(1.0, (dom >= 13) & (dom <= 20) & (n[:, 1] < -0.55), 9)
    doc["sow"] = {}
    for k, idx in sow.items():
        doc["sow"][k] = {"at": b.put(v[idx], "<f4"), "n": b.put(n[idx], "<f4"), "bone": b.put(dom[idx].astype(np.int32), "<i4")}
        log("semis", k, len(idx))
    hv, hnn, hf, hW, hc = meshes[1]
    hb = Mesh(hv, hf)
    hd = hW.argmax(1)
    u = HEAD + (hv - HEAD) / cf.HK
    sow = {"front": hb.scatter(0.55, (u[:, 1] > 44.2) & (hnn[:, 1] > 0.45) & (np.abs(u[:, 0]) < 2.6), 11),
           "sourcil": hb.scatter(0.30, (np.linalg.norm(u * (0, 1, 1) + np.abs(u) * (1, 0, 0) - (2.3, 44.2, -51.6), axis=1) < 1.35) & (hnn[:, 1] > 0.1), 12),
           "menton": hb.scatter(0.55, (hnn[:, 1] < -0.5) & (u[:, 2] < -48.5) & (u[:, 2] > -57.3) & (u[:, 1] < 40.7), 13),
           "oreilles": hb.scatter(0.62, (hd >= ALL.index("oreille_g")) & (hnn[:, 1] > -0.7), 14),
           "nuque": hb.scatter(0.8, (u[:, 2] > -49.3) & (np.abs(u[:, 0]) < 3.0) & (hnn[:, 1] > -0.2), 15)}
    for k, idx in sow.items():
        doc["sow"][k] = {"at": b.put(hv[idx], "<f4"), "n": b.put(hnn[idx], "<f4"), "bone": b.put(hd[idx].astype(np.int32), "<i4")}
        log("semis", k, len(idx))

    (OUT / "corps.bin").write_bytes(bytes(b.b))
    (OUT / "corps.json").write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    log("écrit", OUT / "corps.bin", "%.1f Mo" % (len(b.b) / 1e6))
    if VIEWS:
        views((lm, c, ob), (hlm, hc, hob))


def views(*obs):
    """Aperçus rapides : couleur d'après l'occlusion et la mousse."""
    for lm_, c, ob in obs:
        ao, moss, wet, top = c.T
        base = np.array([0.23, 0.20, 0.16]) * (0.6 + 0.6 * ao[:, None])
        base = base + (np.array([0.13, 0.17, 0.05]) - base) * (moss * 0.85)[:, None]
        base = base + (np.array([0.16, 0.24, 0.06]) - base) * top[:, None]
        vcol(ob, np.concatenate([base * (0.35 + 0.65 * ao[:, None]), np.ones((len(c), 1))], 1))
        mt = bpy.data.materials.new("m")
        mt.use_nodes = True
        a = mt.node_tree.nodes.new("ShaderNodeVertexColor")
        a.layer_name = "Color"
        mt.node_tree.links.new(a.outputs[0], mt.node_tree.nodes["Principled BSDF"].inputs[0])
        mt.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
        ob.data.materials.append(mt)
    for x in list(bpy.data.objects):
        if x.name.startswith("dur"):
            x.hide_render = True
    for sx in (-1, 1):
        eye = bpy.ops.mesh.primitive_uv_sphere_add(radius=EYE_R * S, location=to_b(P(*(EYE * (sx, 1, 1)))), segments=32, ring_count=20)
        e = bpy.context.object
        mt = bpy.data.materials.new("eye")
        mt.use_nodes = True
        mt.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.05, 0.025, 0.01, 1)
        mt.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.06
        e.data.materials.append(mt)
    d = OUT / "vues"
    d.mkdir(exist_ok=True)
    bpy.context.scene.cycles.samples = 16
    shoot(d / "loin.jpg", P(95, 14, -90), P(0, 23, -14), 46, (1200, 720))
    shoot(d / "face.jpg", P(12, 6, -92), P(0, 26, -20), 45, (1000, 800))
    shoot(d / "cote.jpg", P(-130, 20, -16), P(0, 22, -16), 44, (1300, 640))
    shoot(d / "dessous.jpg", P(2, 1.8, -13), P(-1, 17, 12), 80, (1100, 760))
    shoot(d / "dos.jpg", P(18, 62, 34), P(0, 36, -4), 55, (1200, 760))
    shoot(d / "tete.jpg", P(19, 43, -66), P(0.5, 42, -51.5), 46, (1200, 800))
    shoot(d / "pied.jpg", P(26, 5, -30), P(8, 6, -17), 50, (1000, 760))


main()
