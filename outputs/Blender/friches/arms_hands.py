"""Les mains des six chasseurs : une main sculptée en champ de distance, gantée selon la classe, articulée.

    blender -b --python-exit-code 1 -P arms_hands.py -- <classe> look|bake [res=1024]

Main GAUCHE, paume vers -y, doigts vers -z, pouce vers +x ; la droite est son miroir dans le jeu.
Os : hand, <doigt>1..3, thumb1..3, forearm. La peau suit les os par des poids calculés sur les phalanges.
"""
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np

FINGERS = {   # base, longueurs, écart, rayon (peau nue)
    "index": ((0.0265, 0.0040, -0.0880), (0.0440, 0.0265, 0.0215), 0.055, 0.0089),
    "middle": ((0.0065, 0.0062, -0.0920), (0.0490, 0.0305, 0.0225), 0.005, 0.0091),
    "ring": ((-0.0132, 0.0044, -0.0865), (0.0455, 0.0285, 0.0220), -0.050, 0.0086),
    "pinky": ((-0.0308, 0.0000, -0.0765), (0.0350, 0.0205, 0.0195), -0.130, 0.0075),
}
REST = (0.38, 0.62, 0.36)                 # flexion de la pose sculptée
THUMB = np.array([(0.0150, -0.0070, -0.0170), (0.0440, -0.0205, -0.0470), (0.0600, -0.0290, -0.0765), (0.0655, -0.0345, -0.1015)])
NAMES = ["index", "middle", "ring", "pinky"]


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def rot(axis, a):
    x, y, z = unit(axis)
    c, s = math.cos(a), math.sin(a)
    C = 1 - c
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def finger_rest(name):
    base, lengths, spread, r = FINGERS[name]
    axis = np.array([math.cos(spread), 0, math.sin(spread)])
    fwd = np.array([math.sin(spread), 0, -math.cos(spread)])
    pts, total = [np.array(base)], 0.0
    for a, l in zip(REST, lengths):
        total += a
        pts.append(pts[-1] + (fwd * math.cos(total) + np.array([0, -1, 0]) * math.sin(total)) * l)
    return np.array(pts), axis, r


def skeleton():
    """{os: (parent, position, axe de flexion)} dans la pose sculptée ; tourner de -a autour de l'axe ferme le doigt."""
    out = {"hand": (None, np.zeros(3), None), "forearm": ("hand", np.array([0, 0, 0.012]), None)}
    for n in NAMES:
        pts, axis, _ = finger_rest(n)
        for i in range(3):
            out[f"{n}{i + 1}"] = (f"{n}{i}" if i else "hand", pts[i], axis)
    d = unit(np.diff(THUMB, axis=0))
    bend = unit(np.cross(np.array([-0.62, -0.66, -0.42]), d[1]))
    for i in range(3):
        out[f"thumb{i + 1}"] = (f"thumb{i}" if i else "hand", THUMB[i], bend)
    return out


def pose_points(pose, scale=1.0):
    """Positions des articulations pour une pose de 21 angles (voir POSE_KEYS), en repère de la main."""
    out = {}
    for k, n in enumerate(NAMES):
        pts, axis, r = finger_rest(n)
        f = pose[k * 4:k * 4 + 4]
        R = rot((0, 1, 0), -f[3]) @ rot(axis, -f[0])
        q = [pts[0]]
        for i in range(3):
            q.append(q[-1] + R @ (pts[i + 1] - pts[i]))
            if i < 2:
                R = R @ rot(axis, -f[i + 1])
        out[n] = (np.array(q) * scale, r * scale)
    t = pose[16:21]
    bend = skeleton()["thumb1"][2]
    R = rot((0, 1, 0), t[1]) @ rot((1, 0, 0), t[0]) @ rot((0, 0, 1), t[2])
    q = [THUMB[0]]
    q.append(q[-1] + R @ (THUMB[1] - THUMB[0]))
    R = R @ rot(bend, -t[3])
    q.append(q[-1] + R @ (THUMB[2] - THUMB[1]))
    R = R @ rot(bend, -t[4])
    q.append(q[-1] + R @ (THUMB[3] - THUMB[2]))
    out["thumb"] = (np.array(q) * scale, 0.0103 * scale)
    return out


# ---------------------------------------------------------------- champ de distance

def cone(p, a, b, r1, r2):
    """Distance à un cône arrondi, et abscisse le long de l'axe (mètres)."""
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    ba = b - a
    l = float(np.linalg.norm(ba))
    d = ba / l
    pa = p - a
    y = pa @ d
    x = np.sqrt(np.maximum((pa * pa).sum(-1) - y * y, 0))
    s = (r1 - r2) / l
    c = math.sqrt(max(1 - s * s, 1e-6))
    # Point de l'axe dont la sphère touche le plus tôt.
    t = np.clip(y - x * s / c, 0, l)
    dist = np.sqrt(x * x + (y - t) ** 2) - (r1 + (r2 - r1) * t / l)
    return dist, y


def smin(a, b, k):
    h = np.clip(k - np.abs(a - b), 0.0, None) / k
    return np.minimum(a, b) - h * h * k * 0.25


def sculpt(p, look):
    """Champ de la main gantée ; rend aussi, pour chaque point, doigt, abscisse et mesure « corps »."""
    f32 = np.float32
    p = p.astype(f32)
    big = look.get("bulk", 1.0)
    # Paume : cinq métacarpiens aplatis, éminences du pouce et du petit doigt.
    q = p * np.array([1, 1.12, 1], f32)
    body = None
    for n, w0, y0 in (("index", 0.0095, -0.001), ("middle", 0.003, 0.001), ("ring", -0.004, 0.000), ("pinky", -0.0105, -0.002)):
        b, r = FINGERS[n][0], FINGERS[n][3]
        d, _ = cone(q, (w0 * 1.25, y0 - 0.0010, 0.004), (b[0], b[1] * 1.12 - 0.0030, b[2] + 0.004), 0.0150, r * 1.22)
        body = d if body is None else smin(body, d, 0.011)
    body = smin(body, cone(p, (-0.0185, -0.0075, -0.012), (-0.0275, -0.0085, -0.060), 0.0128, 0.0112)[0], 0.012)
    body = smin(body, cone(p, (0.0165, -0.0095, -0.016), (0.0400, -0.0190, -0.0430), 0.0152, 0.0122)[0], 0.013)
    # Poignet ovale puis avant-bras.
    w = p * np.array([1, 1.42, 1], f32)
    body = smin(body, cone(w, (0.0, 0, 0.004), (0.0, 0, 0.075), 0.0262, 0.0275)[0] / 1.18, 0.018)
    # Tendons et têtes des métacarpiens.
    for n in NAMES:
        b, r = np.array(FINGERS[n][0]), FINGERS[n][3]
        body = smin(body, cone(p, b * (0.42, 1, 0) + (0, 0.0085, -0.012), b + (0, r * 0.52, 0.004), 0.0022, 0.0026)[0], 0.0055)
        body = smin(body, cone(p, b + (0, r * 0.30, 0.0015), b + (0, r * 0.26, -0.0010), r * 0.96, r * 0.96)[0], 0.005)
    d_all, best, along, joint = body, np.full(p.shape[0], -1, np.int8), p[:, 2] * -1, np.zeros(p.shape[0], f32)
    fingers = None
    ids = np.full(p.shape[0], -1, np.int8)
    S = np.zeros(p.shape[0], f32)
    for k, n in enumerate(NAMES + ["thumb"]):
        if n == "thumb":
            pts, r = THUMB, 0.0103
            rr = ((1.16, 0.96), (0.97, 0.95), (1.00, 0.78))
            lens = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        else:
            pts, axis, r = finger_rest(n)
            lens = FINGERS[n][1]
            rr = ((1.12, 0.985), (1.00, 0.915), (0.93, 0.78))
        r *= big
        chain, s0, sc = None, 0.0, None
        for i in range(3):
            d, y = cone(p, pts[i], pts[i + 1] - unit(pts[i + 1] - pts[i]) * (r * 0.62 if i == 2 else 0), r * rr[i][0], r * rr[i][1])
            s = s0 + np.clip(y, 0 if i else -0.02, lens[i] + (0.004 if i == 2 else 0))
            if chain is None:
                chain, sc = d, s
            else:
                sc = np.where(d < chain, s, sc)
                chain = smin(chain, d, 0.0030)
            s0 += lens[i]
        # Renflement des articulations.
        for i in (1, 2):
            chain = smin(chain, cone(p, pts[i], pts[i] + (0, 0.0004, 0), r * (0.985 if i == 1 else 0.905), r * (0.985 if i == 1 else 0.905))[0], 0.004)
        closer = chain < (fingers if fingers is not None else np.inf)
        ids = np.where(closer, k, ids)
        S = np.where(closer, sc, S)
        blend = 0.0085 if n != "thumb" else 0.010
        # Le doigt se fond dans la paume, jamais dans son voisin.
        near = np.clip(1.0 - (sc - 0.004) / 0.020, 0.0, 1.0)
        joined = np.where(near > 0, smin(body, chain, blend), np.minimum(body, chain))
        fingers = chain if fingers is None else np.minimum(fingers, chain)
        d_all = np.minimum(d_all, joined)
    return d_all, ids, S, body, fingers


def dress(p, look):
    """Champ final : épaisseur du gant, ourlets."""
    d, ids, S, body, fing = sculpt(p, look)
    t = look["thick"]
    on_finger = np.clip((body - fing) / 0.004 + 0.5, 0, 1)
    cut = np.where(ids == 4, look.get("thumb_cut", 9.0), np.where(ids == 3, look["cut"] - 0.007, look["cut"]))
    g = np.clip((cut - S) / 0.0011 + 0.5, 0, 1)
    glove = 1 - on_finger * (1 - g)
    if look.get("three") is not None:       # doigtier d'archer : annulaire et petit doigt nus
        glove = np.where((ids == 3) & (on_finger > 0.5), np.clip((0.012 - S) / 0.0011 + 0.5, 0, 1), glove)
    roll = np.exp(-((cut - 0.0016 - S) / 0.0013) ** 2) * on_finger
    return d - glove * t - roll * look.get("roll", 0.0006), glove


def shell(look, step=0.0009):
    """Extraction par surface nets, évaluée seulement près de la peau."""
    lo, hi = np.array([-0.056, -0.112, -0.205]), np.array([0.090, 0.034, 0.064])
    n = np.ceil((hi - lo) / step).astype(int)
    k = 6
    nc = n // k + 2
    ax = [lo[i] + step * k * np.arange(nc[i]) for i in range(3)]
    G = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    dc = np.concatenate([dress(c, look)[0] for c in np.array_split(G, 6)]).reshape(nc)
    near = np.abs(dc) < step * k * 1.9
    f = np.repeat(np.repeat(np.repeat(np.where(dc > 0, 1.0, -1.0).astype(np.float32), k, 0), k, 1), k, 2)[:n[0], :n[1], :n[2]]
    grow = near.copy()
    for a in range(3):
        grow |= np.roll(near, 1, a) | np.roll(near, -1, a)
    mask = np.repeat(np.repeat(np.repeat(grow, k, 0), k, 1), k, 2)[:n[0], :n[1], :n[2]]
    idx = np.argwhere(mask)
    P = lo + step * idx
    f[tuple(idx.T)] = np.concatenate([dress(c, look)[0] for c in np.array_split(P, max(1, len(P) // 400000))])
    inside = f < 0
    corners = np.array([[i, j, l] for i in (0, 1) for j in (0, 1) for l in (0, 1)])
    m = [s - 1 for s in f.shape]
    count = np.zeros(m, np.int8)
    for c in corners:
        count += inside[c[0]:c[0] + m[0], c[1]:c[1] + m[1], c[2]:c[2] + m[2]]
    cells = np.argwhere((count > 0) & (count < 8))
    index = -np.ones(m, int)
    index[tuple(cells.T)] = np.arange(len(cells))
    acc, hits = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for a in range(8):
        for b in range(a + 1, 8):
            if np.abs(corners[a] - corners[b]).sum() != 1:
                continue
            fa, fb = f[tuple((cells + corners[a]).T)], f[tuple((cells + corners[b]).T)]
            cr = (fa < 0) != (fb < 0)
            t = np.where(cr, fa / np.where(cr, fa - fb, 1), 0)
            acc += np.where(cr[:, None], corners[a] + t[:, None] * (corners[b] - corners[a]), 0)
            hits += cr
    verts = lo + step * (cells + acc / hits[:, None])
    faces = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        d, du, dv = np.zeros(3, int), np.zeros(3, int), np.zeros(3, int)
        d[axis], du[u], dv[v] = 1, 1, 1
        a = inside[tuple(slice(0, s - d[i]) for i, s in enumerate(f.shape))]
        b = inside[tuple(slice(d[i], None) for i in range(3))]
        e = np.argwhere(a != b)
        e = e[(e[:, u] > 0) & (e[:, v] > 0) & (e < np.array(m)).all(1)]
        q = np.stack([index[tuple((e - du - dv).T)], index[tuple((e - dv).T)], index[tuple(e.T)], index[tuple((e - du).T)]], 1)
        flip = ~a[tuple(e.T)]
        q[flip] = q[flip][:, ::-1]
        faces.append(q[(q >= 0).all(1)])
    return verts, np.concatenate(faces)


def cached(cls):
    """Peau sculptée et poids, gardés sur le disque (aperçus des prises)."""
    path = HERE.parents[2] / "work" / "arms" / f"skin_{cls}.npz"
    if path.exists() and path.stat().st_mtime > Path(__file__).stat().st_mtime:
        z = np.load(path)
        return z["V"], z["F"], {n: z["W"][i] for i, n in enumerate(skeleton())}
    V, F = shell(LOOKS[cls], 0.0016)
    W = weights(V)
    np.savez(path, V=V, F=F, W=np.stack([W[n] for n in skeleton()]))
    return V, F, W


def thumb_nail(pose):
    """Direction que regarde l'ongle du pouce pour une pose, en repère de la main."""
    t = pose[16:21]
    bend = skeleton()["thumb1"][2]
    R = rot((0, 1, 0), t[1]) @ rot((1, 0, 0), t[0]) @ rot((0, 0, 1), t[2]) @ rot(bend, -t[3] - t[4])
    return R @ unit(np.cross(bend, THUMB[3] - THUMB[2]))


def skinned(V, W, pose):
    """Peau déformée par une pose : mélange linéaire des os."""
    bones = skeleton()
    G = {"hand": (np.eye(3), np.zeros(3)), "forearm": (np.eye(3), np.zeros(3))}
    out = V * (W["hand"] + W["forearm"])[:, None]
    bend = bones["thumb1"][2]
    for k, n in enumerate(NAMES + ["thumb"]):
        if n == "thumb":
            t = pose[16:21]
            R = [rot((0, 1, 0), t[1]) @ rot((1, 0, 0), t[0]) @ rot((0, 0, 1), t[2]), rot(bend, -t[3]), rot(bend, -t[4])]
        else:
            axis = bones[n + "1"][2]
            f = pose[k * 4:k * 4 + 4]
            R = [rot((0, 1, 0), -f[3]) @ rot(axis, -f[0]), rot(axis, -f[1]), rot(axis, -f[2])]
        A, o = np.eye(3), np.zeros(3)                      # x -> A x + o
        for i in range(3):
            at = bones[f"{n}{i + 1}"][1]
            o = A @ (at - R[i] @ at) + o
            A = A @ R[i]
            out += (V @ A.T + o) * W[f"{n}{i + 1}"][:, None]
    return out


# ---------------------------------------------------------------- mesures sur la peau

def local(P):
    """Doigt, abscisse, côté dorsal et transversal de chaque point."""
    ids, S = np.full(len(P), -1), np.zeros(len(P))
    dors, side = P[:, 1] * 0 + 1.0, P[:, 0].copy()
    d0, ids0, S0, body, fing = sculpt(P, {})
    on = fing < body + 0.001
    ids[on], S[on] = ids0[on], S0[on]
    for k, n in enumerate(NAMES + ["thumb"]):
        sel = on & (ids0 == k)
        if n == "thumb":
            pts = THUMB
            axis = skeleton()["thumb1"][2]
        else:
            pts, axis, _ = finger_rest(n)
        cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
        Q = P[sel]
        i = np.clip(np.searchsorted(cum, S0[sel], "right") - 1, 0, 2)
        dirs = unit(np.diff(pts, axis=0))[i]
        c = pts[i] + dirs * (S0[sel] - cum[i])[:, None]
        up = np.cross(np.broadcast_to(axis, dirs.shape), dirs)
        r = Q - c
        dors[sel] = (unit(r + 1e-9) * unit(up)).sum(1)
        side[sel] = (r * axis).sum(1)
    return ids, S, dors, side


def weights(P):
    """Poids des os par sommet : transitions douces au droit de chaque articulation."""
    W = {n: np.zeros(len(P)) for n in skeleton()}
    _, ids, S, body, fing = sculpt(P, {})
    on = np.clip((body - fing) / 0.010 + 0.55, 0, 1)
    W["hand"] += 1
    st = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    for k, n in enumerate(NAMES + ["thumb"]):
        sel = ids == k
        lens = np.linalg.norm(np.diff(THUMB, axis=0), axis=1) if n == "thumb" else FINGERS[n][1]
        r = 0.0105 if n == "thumb" else FINGERS[n][3]
        w1 = st((S + r * 1.0) / (r * 2.0)) * on if n != "thumb" else st((S + 0.004) / 0.026) * np.maximum(on, st((0.012 - (fing)) / 0.012) * 0.7)
        w2 = st((S - lens[0] + r * 0.8) / (r * 1.6))
        w3 = st((S - lens[0] - lens[1] + r * 0.7) / (r * 1.4))
        a = np.where(sel, w1, 0)
        W["hand"] -= a
        W[f"{n}1"] += a * (1 - w2)
        W[f"{n}2"] += a * w2 * (1 - w3)
        W[f"{n}3"] += a * w2 * w3
    f = st((P[:, 2] - 0.004) / 0.030)
    for n in list(W):
        W[n] = W[n] * (1 - f)
    W["forearm"] = f
    return W


# ---------------------------------------------------------------- tenue des classes

LOOKS = {
    "rook": {"thick": 0.0014, "cut": 0.021, "thumb_cut": 0.053, "bulk": 1.04, "kind": "wraps", "scale": 1.07,
             "skin": "7e5a42", "sleeve": {"cloth": "caban", "tint": "2b3650", "cuff": "2b3650", "lining": "c9b98f", "buttons": "brass"}},
    "wisp": {"thick": 0.0011, "cut": 0.021, "thumb_cut": 0.056, "bulk": 0.95, "kind": "leather", "scale": 0.94,
             "skin": "553b2c", "glove": "6a2f3c", "seam": "b79ad6", "sleeve": {"cloth": "hessian_380", "tint": "5d5140", "cuff": "6e2536", "knit": True}},
    "vicar": {"thick": 0.0019, "cut": 0.024, "thumb_cut": 0.054, "bulk": 0.97, "kind": "knit", "scale": 0.98,
              "skin": "8b6a52", "glove": "4a4540", "sleeve": {"cloth": "poly_wool_herringbone", "tint": "2c2825", "cuff": "d8c9a4", "beads": True}},
    "briar": {"thick": 0.0012, "cut": 0.030, "thumb_cut": 0.060, "bulk": 0.95, "kind": "leather", "scale": 0.94,
              "skin": "75543f", "glove": "5f4128", "seam": "a9ad74", "sleeve": {"cloth": "poly_wool_herringbone", "tint": "56643f", "cuff": "d3c7a6", "bracer": "6b4429"}},
    "cinder": {"thick": 0.0024, "cut": 9.0, "bulk": 1.06, "kind": "leather", "scale": 1.05,
               "skin": "5b3a28", "glove": "83522a", "seam": "c9b483", "patch": "4a2b1b", "sleeve": {"cloth": "Fabric030", "tint": "7f5a26", "cuff": "4a2f22", "band": "b3ac96"}},
    "rime": {"thick": 0.0019, "cut": 9.0, "bulk": 0.98, "kind": "leather", "scale": 0.95,
             "skin": "9c7d6c", "glove": "757e84", "seam": "7fa9b5", "patch": "46525a", "sleeve": {"cloth": "Leather026", "tint": "26282c", "cuff": "e6e6e0", "fur": True, "straps": "silver"}},
}
