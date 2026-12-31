"""Les branches où une chouette peut se poser, relevées sur les arbres du jeu.

À relancer en deux temps si un arbre change (compter 30 s par arbre) :
godot --headless --path outputs/VesperGodot -s res://friches/chouette_check.gd -- arbres DOSSIER
blender -b --factory-startup -P beast_chouette_perches.py -- DOSSIER [arbre ...]

Avec des noms, seuls ces arbres sont refaits, chacun dans DOSSIER/<arbre>.json ; `-- DOSSIER assemble` les réunit.
Pour chaque arbre : [x, y, z du dessus de la branche, axe (3), rayon, part du vent (COLOR.g), azimuts dégagés (12 bits)],
dans le repère du modèle. Sortie : models/beasts/chouette_perches.json.
"""
import json
import struct
import sys
from pathlib import Path

import numpy as np

GAME = Path(__file__).resolve().parents[3] / "outputs" / "VesperGodot" / "friches"
WORK, *NAMES = sys.argv[sys.argv.index("--") + 1:]
WORK = Path(WORK)


def load(name):
    b = (WORK / f"{name}.bin").read_bytes()
    out, at = [], 0
    for _ in range(2):
        n, m = struct.unpack_from("<II", b, at)
        at += 8
        v = np.frombuffer(b, "<f4", n * 3, at).reshape(-1, 3).astype(float)
        at += n * 12
        c = np.frombuffer(b, "<f4", n, at).astype(float)
        at += n * 4
        f = np.frombuffer(b, "<i4", m, at).reshape(-1, 3)
        at += m * 4
        out.append((v, c, f))
    return out


def hits(o, d, a, e1, e2, far):
    p = np.cross(d, e2)
    det = (e1 * p).sum(1)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
    s = o - a
    u = (s * p).sum(1) * inv
    q = np.cross(s, e1)
    v = (q * d).sum(1) * inv
    t = (e2 * q).sum(1) * inv
    return int((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > .05) & (t < far)).sum())


ALL = sorted(p.stem for p in WORK.glob("*.bin"))
for name in [] if NAMES == ["assemble"] else NAMES or ALL:
    (V, C, T), (LV, _, LT) = load(name)
    rng = np.random.default_rng(3)
    A, E1, E2 = V[T[:, 0]], V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]
    area = np.linalg.norm(np.cross(E1, E2), axis=1) / 2
    low, top = (1.3, 5.0) if name in ("thorn", "apple") else (2.0, 11.0)
    # the wood, as a cloud of points
    pick = rng.choice(len(T), 160000, p=area / area.sum())
    r1, r2 = rng.random((2, len(pick), 1))
    flip = (r1 + r2) > 1
    r1, r2 = np.where(flip, 1 - r1, r1), np.where(flip, 1 - r2, r2)
    P = A[pick] + E1[pick] * r1 + E2[pick] * r2
    tone = C[T[pick, 0]]
    LA, L1, L2 = LV[LT[:, 0]], LV[LT[:, 1]] - LV[LT[:, 0]], LV[LT[:, 2]] - LV[LT[:, 0]]
    LC = LA + (L1 + L2) / 3
    WA, W1, W2 = A, E1, E2
    order = np.argsort(P[:, 0])
    P, tone = P[order], tone[order]
    good = np.flatnonzero((P[:, 1] > low) & (P[:, 1] < top))
    rng.shuffle(good)
    kept = []
    for i in good[:45000]:
        p = P[i]
        a, b = np.searchsorted(P[:, 0], (p[0] - .6, p[0] + .6))
        near = P[a:b]
        d = near - p
        q = near[(d * d).sum(1) < .20**2]
        if len(q) < 14:
            continue
        c = q.mean(0)
        w, U = np.linalg.eigh(np.cov((q - c).T))
        axis = U[:, 2]
        if w[2] < 2.2 * w[1] or abs(axis[1]) > .60:
            continue
        rad = q - c
        rad = np.linalg.norm(rad - (rad @ axis)[:, None] * axis, axis=1)
        r = float(np.median(rad))
        if not .011 < r < .085 or rad.std() > .45 * r:
            continue
        up = np.array((0, 1., 0)) - axis * axis[1]
        up /= np.linalg.norm(up)
        at = c + up * r
        if any(np.linalg.norm(at - k[0]) < .6 for k in kept):
            continue
        s = near - at
        flat = np.hypot(s[:, 0], s[:, 2])
        if ((flat < .13) & (s[:, 1] > .10) & (s[:, 1] < .42)).sum() > 2:
            continue
        head = at + (0, .24, 0)
        if (np.linalg.norm(LC - head, axis=1) < .27).sum() > 2:
            continue
        mask = 0
        for k in range(12):
            z = k / 12 * 2 * np.pi
            dirs = np.array((np.cos(z) * .96, -.27, np.sin(z) * .96))
            if hits(head, dirs, LA, L1, L2, 9.0) + 3 * hits(head, dirs, WA, W1, W2, 9.0) <= 1:
                mask |= 1 << k
        if bin(mask).count("1") < 3:
            continue
        kept.append((at, axis, r, float(np.median(tone[a:b][(d * d).sum(1) < .2**2])), mask))
        if len(kept) >= 40:
            break
    out = [[*np.round(k[0], 4).tolist(), *np.round(k[1], 3).tolist(), round(k[2], 4), round(k[3], 3), k[4]] for k in kept]
    (WORK / f"{name}.json").write_text(json.dumps(out), encoding="utf-8")
    print(name, len(kept), "perchoirs, hauteurs", np.round(sorted(k[0][1] for k in kept), 1).tolist(), "rayons", np.round(sorted(k[2] for k in kept), 3).tolist()[:6])
if not NAMES or NAMES == ["assemble"]:
    result = {n: json.loads((WORK / f"{n}.json").read_text(encoding="utf-8")) for n in ALL}
    (GAME / "models" / "beasts" / "chouette_perches.json").write_text(json.dumps(result, separators=(",", ":")), encoding="utf-8")
    print("perchoirs écrits :", {n: len(v) for n, v in result.items()})
