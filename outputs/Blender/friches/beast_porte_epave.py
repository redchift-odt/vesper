"""Porte-Épave : bernard-l'ermite géant de la grève.

Il a pris pour coquille la timonerie d'un petit chalutier, penchée en arrière sur son abdomen mou. Pince maîtresse à
droite, petite pince à gauche (il s'en sert pour fouiller le sable), quatre pattes de marche, yeux pédonculés, longues
antennes. 4,7 m au toit, 6 m de long, 5 m d'envergure de pattes.

Chaque article est une coque séparée, rigide, comme chez les vrais crustacés ; les membranes se voient aux jointures.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beast_kit import *

NAME = "porte_epave"
args = argv()
PREVIEW = "preview" in args
h_ = 0.017 if PREVIEW else 0.0115
only = args[2] if PREVIEW and len(args) > 3 else ""        # "crab" or "house": previews of one half

reset()


class Box:
    """Rounded box."""
    def __init__(s, c, half, r=0.02):
        s.c, s.h, s.r = np.array(c, F), np.array(half, F), r

    def bounds(s):
        return s.c - s.h, s.c + s.h

    def __call__(s, x, y, z):
        q = [np.abs(p - s.c[i]) - s.h[i] + s.r for i, p in enumerate((x, y, z))]
        out = np.sqrt(np.maximum(q[0], 0)**2 + np.maximum(q[1], 0)**2 + np.maximum(q[2], 0)**2)
        return (out + np.minimum(np.maximum(q[0], np.maximum(q[1], q[2])), 0) - s.r).astype(F)


class Disc:
    """Cylinder along an axis (0 x, 1 y, 2 z)."""
    def __init__(s, c, r, half, axis, inner=0.0):
        s.c, s.r, s.half, s.a, s.inner = np.array(c, F), r, half, axis, inner

    def bounds(s):
        e = np.full(3, s.r, F)
        e[s.a] = s.half
        return s.c - e, s.c + e

    def __call__(s, x, y, z):
        p = [x - s.c[0], y - s.c[1], z - s.c[2]]
        w = p.pop(s.a)
        d = np.sqrt(p[0]**2 + p[1]**2)
        side = d - s.r if s.inner <= 0 else np.abs(d - (s.r + s.inner) / 2) - (s.r - s.inner) / 2
        return np.maximum(side, np.abs(w) - s.half).astype(F)


class Ring:
    """Torus around an axis."""
    def __init__(s, c, R, r, axis):
        s.c, s.R, s.r, s.a = np.array(c, F), R, r, axis

    def bounds(s):
        e = np.full(3, s.R + s.r, F)
        e[s.a] = s.r
        return s.c - e, s.c + e

    def __call__(s, x, y, z):
        p = [x - s.c[0], y - s.c[1], z - s.c[2]]
        w = p.pop(s.a)
        return (np.sqrt((np.sqrt(p[0]**2 + p[1]**2) - s.R)**2 + w * w) - s.r).astype(F)


class Func:
    def __init__(s, lo, hi, f):
        s.lo, s.hi, s.f = np.array(lo, F), np.array(hi, F), f

    def bounds(s):
        return s.lo, s.hi

    def __call__(s, x, y, z):
        return np.asarray(s.f(x, y, z), F)


V3 = lambda *a: np.array(a, F)
PARTS = []                                 # [mesh, bone, kind, axis tube]
KIND = {"shield": 0, "face": 1, "leg": 2, "tip": 3, "claw": 4, "soft": 5, "memb": 6, "stalk": 7, "whisk": 8}


def part(kind, bone, adds, cuts=(), axis=None, h=None, mirror_too=True, folds=()):
    """One rigid piece: adds = [(primitive, fillet)]. Mirrored on the left when the bone ends with _r."""
    h = h or h_
    lo = np.min([p.bounds()[0] for p, _ in adds], 0) - 6 * h
    hi = np.max([p.bounds()[1] for p, _ in adds], 0) + 6 * h
    f = Field(lo, hi, h, sym=False)
    for p, k in adds:
        f.add(p, k)
    for p, k in cuts:
        f.cut(p, k)
    for p, d, w in folds:
        f.fold(p, d, w)
    me = f.mesh()
    ax = axis or next(p for p, _ in adds if isinstance(p, Tube))
    PARTS.append([me, bone, kind, ax])
    if mirror_too and bone.endswith("_r"):
        q = Mesh(me.v * V3(-1, 1, 1), me.f[:, ::-1])
        t = Tube(ax.c * V3(-1, 1, 1), [0.1, 0.1], n=2)
        t.c, t.n = ax.c * V3(-1, 1, 1), ax.n
        t.rx, t.ry, t.up, t.p = ax.rx, ax.ry, ax.up * V3(-1, 1, 1), ax.p
        PARTS.append([q, bone[:-1] + "l", kind, t])


def lerp(a, b, t):
    return V3(*a) + (V3(*b) - V3(*a)) * t


THORNS = []                                # (tip, size), painted pale


def spines(pts, d, size, n, t0=0.1, t1=0.9, lean=None, swell=0.0):
    """Row of thorns along a line, uneven in size and place."""
    c = spline(pts, 60)
    rng = np.random.default_rng(int(abs(c.sum()) * 1e4) % 100000)
    out = []
    for i in range(n):
        t = np.clip(t0 + (t1 - t0) * (i + rng.normal(0, 0.16)) / max(n - 1, 1), 0, 1)
        p = c[int(t * 59)]
        s = size * (1 + swell * math.sin(math.pi * i / max(n - 1, 1)))
        dd = unit(V3(*d) + (0 if lean is None else V3(*lean) * 0.45))
        s = s * 1.25 * rng.uniform(0.65, 1.2)
        THORNS.append((p + dd * s, s))
        out.append((Tube([p - dd * s * 0.35, p + dd * s * 0.40, p + dd * s], [s * 0.36, s * 0.21, 0.005], n=8), 0.022))
    return out


# ================================================================ the crab
if only != "house":
    # ------------------------------------------------------------ shield
    SH = [(0, 1.63, -1.72), (0, 1.76, -1.30), (0, 1.83, -0.75), (0, 1.82, -0.15), (0, 1.72, 0.45)]
    shield = [(Tube(SH, [0.36, 0.62, 0.76, 0.76, 0.60], [(0.13, 0.20), (0.24, 0.30), (0.30, 0.36), (0.31, 0.38), (0.30, 0.36)], n=44, p=2.5), 0),
              (Ball((0.46, 1.70, -1.05), (0.34, 0.26, 0.42)), 0.12), (Ball((-0.46, 1.70, -1.05), (0.34, 0.26, 0.42)), 0.12),
              (Tube([(0, 1.88, -1.35), (0, 1.86, -1.72), (0, 1.80, -1.98)], [0.10, 0.075, 0.012], [0.05, 0.045, 0.012]), 0.07)]
    for k in (1, -1):
        shield += [(Tube([(0.42 * k, 1.78, -1.55), (0.45 * k, 1.79, -1.74), (0.47 * k, 1.78, -1.86)], [0.075, 0.045, 0.008]), 0.05)]
        edge = [(0.56 * k, 1.68, -1.42), (0.76 * k, 1.68, -1.05), (0.83 * k, 1.68, -0.60), (0.80 * k, 1.66, -0.10)]
        shield += spines(edge, (k, 0.18, -0.25), 0.105, 7, 0.02, 0.98)
    folds = []
    for k in (1, -1):                          # the groove that separates head and gills, then two parallel ones
        folds.append((Tube([(0.02 * k, 2.10, -0.72), (0.28 * k, 2.06, -0.86), (0.52 * k, 1.94, -1.16), (0.70 * k, 1.72, -1.30)], [0.004] * 4, n=26), 0.045, 0.030))
        for j in range(3):
            z = -0.42 + 0.22 * j
            folds.append((Tube([(0.16 * k, 2.16, z), (0.46 * k, 2.08, z + 0.02), (0.72 * k, 1.84, z + 0.05)], [0.004] * 3, n=20), 0.020, 0.018))
    part("shield", "chest", shield, folds=folds, h=h_ * 1.05)
    # ------------------------------------------------------------ chest underneath, plates of the sternum
    under = [(Tube([(0, 1.36, -1.40), (0, 1.27, -0.9), (0, 1.25, -0.3), (0, 1.34, 0.35)], [0.34, 0.50, 0.54, 0.46], [(0.30, 0.16), (0.36, 0.20), (0.36, 0.20), (0.34, 0.22)], n=30, p=2.4), 0)]
    ufold = [(Tube([(-0.5, 1.10, z), (0, 1.02, z), (0.5, 1.10, z)], [0.004] * 3, n=18), 0.030, 0.026) for z in (-1.05, -0.72, -0.38, -0.02)]
    ufold.append((Tube([(0, 1.05, -1.3), (0, 1.03, -0.6), (0, 1.06, 0.2)], [0.004] * 3, n=18), 0.026, 0.024))
    part("face", "chest", under, folds=ufold)
    # ------------------------------------------------------------ face: mouth frame, stalks, whiskers, jaws
    part("face", "head", [(Tube([(0, 1.52, -1.38), (0, 1.52, -1.66), (0, 1.50, -1.80)], [0.36, 0.33, 0.24], [(0.16, 0.24), (0.14, 0.22), (0.09, 0.15)], n=16, p=2.4), 0)],
         cuts=[(Ball((0, 1.36, -1.86), (0.15, 0.13, 0.16)), 0.03)], h=h_ * 0.8)
    EYE = V3(0.335, 2.235, -2.045)
    LOOK = unit(V3(0.42, 0.10, -0.90))
    EYE_R = 0.118
    part("stalk", "eye_r", [(Tube([(0.13, 1.66, -1.66), (0.18, 1.84, -1.80), (0.27, 2.03, -1.93), (0.335, 2.16, -2.00)], [0.082, 0.068, 0.074, 0.112], n=22), 0), (Ball(EYE, EYE_R * 1.16), 0.03)],
         cuts=[(Ball(EYE, EYE_R * 1.01), 0.004), (Ball(EYE + LOOK * EYE_R * 0.86 + V3(0, 0.03, 0), (EYE_R * 1.10, EYE_R * 0.98, EYE_R * 0.92), axis=LOOK), 0.012)], h=h_ * 0.62)
    part("whisk", "ant1_r", [(Tube([(0.33, 1.56, -1.64), (0.40, 1.56, -1.82), (0.43, 1.57, -1.90)], [0.098, 0.090, 0.078], n=10), 0), (Tube([(0.42, 1.57, -1.90), (0.47, 1.62, -2.06), (0.50, 1.67, -2.14)], [0.072, 0.064, 0.055], n=10), 0.012),
                             (Tube([(0.40, 1.63, -1.80), (0.56, 1.72, -2.02), (0.66, 1.76, -2.16)], [0.040, 0.032, 0.005], n=10), 0.02)], h=h_ * 0.62)
    WH = [(0.50, 1.66, -2.12), (0.62, 1.94, -2.52), (0.86, 2.42, -2.86), (1.20, 2.98, -2.92), (1.62, 3.44, -2.62), (2.05, 3.62, -2.10)]
    part("whisk", "antl_r", [(Tube([(0.07, 1.68, -1.78), (0.10, 1.86, -1.98), (0.13, 1.98, -2.08)], [0.036, 0.026, 0.022], n=12), 0), (Tube([(0.13, 1.97, -2.07), (0.17, 2.10, -2.17), (0.20, 2.18, -2.30)], [0.022, 0.015, 0.006], n=10), 0.01),
                             (Tube([(0.13, 1.97, -2.07), (0.11, 2.06, -2.22), (0.13, 2.07, -2.36)], [0.018, 0.013, 0.006], n=10), 0.01)], h=h_ * 0.5)
    part("face", "mand_r", [(Tube([(0.17, 1.44, -1.62), (0.21, 1.28, -1.80), (0.19, 1.13, -1.90)], [0.115, 0.125, 0.085], [0.060, 0.056, 0.046], up=(0, 0.4, -1), n=14), 0), (Tube([(0.19, 1.14, -1.90), (0.17, 1.02, -1.96), (0.125, 0.93, -1.96)], [0.080, 0.070, 0.048], [0.046, 0.040, 0.030], up=(0, 0.2, -1), n=12), 0.012),
                             (Tube([(0.125, 0.94, -1.96), (0.09, 0.86, -1.93), (0.075, 0.79, -1.87)], [0.046, 0.034, 0.008], [0.032, 0.024, 0.008], up=(0, 0.2, -1), n=10), 0.010)], h=h_ * 0.62)
    part("face", "jaw", [(Tube([(0.055, 1.36, -1.70), (0.060, 1.27, -1.80), (0.03, 1.20, -1.84)], [0.055, 0.050, 0.020], n=9), 0), (Tube([(-0.055, 1.36, -1.70), (-0.060, 1.27, -1.80), (-0.03, 1.20, -1.84)], [0.055, 0.050, 0.020], n=9), 0)], h=h_ * 0.62)

    # ------------------------------------------------------------ walking legs
    LEGS = {"f": [V3(0.62, 1.30, -0.62), V3(1.74, 2.06, -1.04), V3(2.42, 0.82, -1.42), V3(2.56, 0.0, -1.48)],
            "h": [V3(0.62, 1.28, 0.02), V3(1.70, 1.92, 0.42), V3(2.34, 0.78, 0.86), V3(2.48, 0.0, 0.96)]}
    for tag, (H0, K, A_, T) in LEGS.items():
        out = unit(np.cross(K - H0, A_ - K))                  # across the plane of the leg
        out = out if out[2] * (1 if tag == "h" else -1) > 0 else -out
        upk = unit(np.cross(out, K - H0))
        upk = upk if upk[1] > 0 else -upk
        dl = unit(A_ - K)
        back = unit(np.cross(out, dl))
        back = back if back[0] > 0 else -back                  # the outer edge of the shin
        part("leg", tag + "_up_r", [(Tube([H0 + (-0.20, -0.06, 0), H0 + (0.04, 0.02, 0), lerp(H0, K, 0.15)], [0.19, 0.20, 0.16], n=12), 0)], h=h_)
        mer = [lerp(H0, K, 0.10), lerp(H0, K, 0.35) + upk * 0.05, lerp(H0, K, 0.70) + upk * 0.05, lerp(H0, K, 0.99)]
        part("leg", tag + "_up_r", [(Tube(mer, [0.145, 0.170, 0.185, 0.180], [(0.18, 0.18), (0.27, 0.24), (0.27, 0.24), (0.20, 0.20)], up=upk, n=26, p=2.3), 0)]
             + spines([p + upk * 0.24 for p in mer], upk, 0.100, 9, 0.10, 0.95, K - H0, 0.35) + spines([p - upk * 0.20 for p in mer], -upk, 0.070, 7, 0.40, 0.95, K - H0),
             folds=[(Tube([p + out * 0.165 + upk * 0.06 for p in mer], [0.004] * 4, n=22), 0.022, 0.022)])
        car = [K - dl * 0.10 + upk * 0.02, lerp(K, A_, 0.14), lerp(K, A_, 0.30)]
        part("leg", tag + "_lo_r", [(Tube(car, [0.150, 0.180, 0.165], [0.16, 0.205, 0.185], up=back, n=16, p=2.3), 0)] + spines([p + back * 0.18 for p in car], back, 0.085, 4, 0.25, 0.92, A_ - K),
             cuts=[(Tube([K - dl * 0.16 - back * 0.16, K + dl * 0.02 - back * 0.20], [0.12, 0.10], n=4), 0.03)])
        pro = [lerp(K, A_, 0.27), lerp(K, A_, 0.52) + back * 0.035, lerp(K, A_, 0.78) + back * 0.02, lerp(K, A_, 1.0)]
        part("leg", tag + "_lo_r", [(Tube(pro, [0.130, 0.145, 0.130, 0.105], [(0.17, 0.155), (0.19, 0.17), (0.165, 0.145), (0.12, 0.12)], up=back, n=26, p=2.4), 0)]
             + spines([p + back * 0.165 for p in pro], back, 0.075, 8, 0.08, 0.94, A_ - K) + spines([p - back * 0.135 for p in pro], -back, 0.055, 8, 0.10, 0.94, A_ - K),
             folds=[(Tube([p + out * 0.130 for p in pro], [0.004] * 4, n=22), 0.018, 0.018)])
        dt = T - A_
        dac = [A_ - dt * 0.06, A_ + dt * 0.30 + back * 0.045, A_ + dt * 0.68 + back * 0.035, T + V3(0, 0.012, 0)]
        part("tip", tag + "_ft_r", [(Tube(dac, [0.088, 0.088, 0.058, 0.010], [0.108, 0.108, 0.070, 0.010], up=back, n=26, p=2.3), 0)],
             folds=[(Tube([p + out * 0.076 for p in dac[:3]], [0.004] * 3, n=16), 0.018, 0.014)], h=h_ * 0.75)
        for c, r, b in ((lerp(H0, K, 0.02), 0.175, "_up_r"), (K + upk * -0.01, 0.155, "_lo_r"), (A_, 0.095, "_ft_r")):
            part("memb", tag + b, [(Ball(c, r), 0)], axis=Tube([c - dl * r, c + dl * r], [r, r], n=4), h=h_)

    # ------------------------------------------------------------ master claw (right)
    CS, CE, CW = V3(0.52, 1.36, -1.20), V3(1.46, 1.72, -1.58), V3(1.58, 1.26, -2.34)
    part("claw", "cl_up_r", [(Tube([CS, lerp(CS, CE, 0.4) + (0, 0.04, 0), lerp(CS, CE, 0.98)], [0.17, 0.20, 0.23], [0.20, 0.25, 0.27], n=18, p=2.3), 0)] + spines([lerp(CS, CE, t) + (0, 0.26, 0) for t in (0.3, 0.6, 0.95)], (0, 1, -0.1), 0.10, 5, 0.0, 1.0, CE - CS), mirror_too=False)
    part("claw", "cl_lo_r", [(Tube([CE + (0, 0.02, 0.10), lerp(CE, CW, 0.35) + (0.05, 0.03, 0), lerp(CE, CW, 0.92)], [0.22, 0.29, 0.27], [0.24, 0.31, 0.29], n=18, p=2.3), 0)]
         + spines([lerp(CE, CW, t) + (0.02, 0.32, 0) for t in (0.05, 0.4, 0.85)], (0.1, 1, 0), 0.12, 5, 0.0, 1.0, CW - CE) + spines([lerp(CE, CW, t) + (0.30, 0.06, 0) for t in (0.1, 0.45, 0.85)], (1, 0.25, 0), 0.10, 4, 0.0, 1.0, CW - CE), mirror_too=False)
    PD = unit(V3(-0.42, -0.12, -0.90))                         # along the hand
    PN = unit(np.cross(V3(0, 1, 0), PD))
    PN = PN if PN[0] > 0 else -PN                               # its outer face
    PU = unit(np.cross(PD, PN)) if np.cross(PD, PN)[1] > 0 else -unit(np.cross(PD, PN))
    at = lambda a, u, n=0.0: CW + PD * a + PU * u + PN * n     # along, up, out
    palm = [at(-0.02, 0), at(0.30, 0.02), at(0.70, 0.02), at(1.05, 0.0)]
    pollex = [at(0.86, -0.22), at(1.32, -0.36), at(1.72, -0.28), at(2.02, -0.08, -0.03)]
    molar = lambda pts, d, r0, n, s: [(Ball(spline(pts, 50)[int(t * 49)] + d * s * (1 - 0.70 * t), r0 * (1.15 - 0.75 * t)), 0.022) for t in np.linspace(0.10, 0.90, n)]
    part("claw", "cl_ha_r", [(Tube(palm, [0.20, 0.33, 0.36, 0.27], [(0.24, 0.26), (0.44, 0.46), (0.50, 0.54), (0.34, 0.50)], up=PU, n=30, p=2.35), 0), (Tube(pollex, [0.24, 0.19, 0.115, 0.016], [(0.26, 0.26), (0.18, 0.21), (0.11, 0.13), (0.016, 0.016)], up=PU, n=30, p=2.2), 0.10)]
         + molar(pollex, PU, 0.080, 8, 0.185) + spines([p + PU * u for p, u in zip(palm, (0.24, 0.45, 0.51, 0.40))], PU, 0.15, 6, 0.12, 0.92, PD, 0.2) + spines([p - PU * u for p, u in zip(palm, (0.26, 0.46, 0.54, 0.55))], -PU, 0.09, 7, 0.10, 0.95, PD),
         cuts=[(Tube([at(1.02, 0.20, -0.4), at(1.02, 0.20, 0.4)], [0.17, 0.17], n=4), 0.05)], mirror_too=False)
    HINGE = at(0.98, 0.26)
    dact = [at(0.94, 0.24), at(1.26, 0.48), at(1.68, 0.42), at(2.04, 0.02, -0.03)]
    part("claw", "cl_fi_r", [(Tube(dact, [0.19, 0.18, 0.120, 0.016], [(0.18, 0.20), (0.17, 0.19), (0.12, 0.13), (0.016, 0.016)], up=PU, n=34, p=2.2), 0)] + molar(dact, -PU, 0.076, 8, 0.165) + spines([p + PU * 0.15 for p in dact[:3]], PU, 0.10, 6, 0.10, 0.95, PD), mirror_too=False)
    # ------------------------------------------------------------ small claw (left)
    LS, LE, LW = V3(-0.50, 1.34, -1.24), V3(-1.24, 1.62, -1.70), V3(-1.20, 1.18, -2.26)
    part("claw", "cl_up_l", [(Tube([LS, lerp(LS, LE, 0.45) + (0, 0.03, 0), lerp(LS, LE, 0.98)], [0.13, 0.145, 0.155], [0.15, 0.18, 0.18], n=16, p=2.3), 0)] + spines([lerp(LS, LE, t) + (0, 0.18, 0) for t in (0.3, 0.6, 0.95)], (0, 1, -0.1), 0.075, 5, 0.0, 1.0, LE - LS), mirror_too=False)
    part("claw", "cl_lo_l", [(Tube([LE + (0, 0.01, 0.07), lerp(LE, LW, 0.4) + (-0.03, 0.02, 0), lerp(LE, LW, 0.95)], [0.145, 0.165, 0.145], [0.155, 0.185, 0.155], n=16, p=2.3), 0)] + spines([lerp(LE, LW, t) + (-0.02, 0.18, 0) for t in (0.05, 0.4, 0.85)], (-0.1, 1, 0), 0.075, 5, 0.0, 1.0, LW - LE), mirror_too=False)
    LD = unit(V3(0.36, -0.16, -0.92))
    LN = unit(np.cross(LD, V3(0, 1, 0)))
    LN = LN if LN[0] < 0 else -LN
    LU = unit(np.cross(LN, LD))
    LU = LU if LU[1] > 0 else -LU
    al = lambda a, u, n=0.0: LW + LD * a + LU * u + LN * n
    lpal = [al(-0.02, 0), al(0.22, 0.01), al(0.46, 0.0)]
    lpol = [al(0.40, -0.10), al(0.72, -0.17), al(1.08, -0.16), al(1.40, -0.08)]
    part("claw", "cl_ha_l", [(Tube(lpal, [0.125, 0.155, 0.130], [0.135, 0.185, 0.180], up=LU, n=18, p=2.3), 0), (Tube(lpol, [0.085, 0.060, 0.048, 0.026], [0.095, 0.070, 0.055, 0.026], up=LU, n=26, p=2.3), 0.05)] + spines([p + LU * 0.17 for p in lpal], LU, 0.07, 4, 0.2, 0.9, LD), axis=Tube([al(-0.02, 0), al(0.22, 0.0), al(0.46, -0.06), al(0.72, -0.17), al(1.08, -0.16), al(1.40, -0.08)], [0.13, 0.15, 0.12, 0.06, 0.05, 0.026], n=30), mirror_too=False, h=h_ * 0.85)
    LH = al(0.44, 0.10)
    ldac = [al(0.42, 0.11), al(0.74, 0.215), al(1.08, 0.200), al(1.40, 0.085)]
    part("claw", "cl_fi_l", [(Tube(ldac, [0.080, 0.058, 0.046, 0.024], [0.090, 0.066, 0.052, 0.024], up=LU, n=26, p=2.3), 0)], mirror_too=False, h=h_ * 0.85)
    for c, r, b in ((CS, 0.19, "cl_up_r"), (CE, 0.20, "cl_lo_r"), (CW, 0.185, "cl_ha_r"), (LS, 0.14, "cl_up_l"), (LE, 0.135, "cl_lo_l"), (LW, 0.115, "cl_ha_l"), (at(0.96, 0.22), 0.16, "cl_ha_r"), (al(0.44, 0.09), 0.075, "cl_ha_l")):
        part("memb", b, [(Ball(c, r), 0)], axis=Tube([c + (0, 0, r), c - (0, 0, r)], [r, r], n=4), mirror_too=False)

    # ------------------------------------------------------------ soft abdomen, normally hidden in the wheelhouse
    AB = [(0, 1.58, 0.22), (0.0, 1.88, 0.74), (0.08, 2.20, 1.26), (0.24, 2.42, 1.72), (0.46, 2.36, 2.08), (0.52, 2.04, 2.06), (0.40, 1.84, 1.78)]
    part("soft", "tail", [(Tube(AB, [0.50, 0.56, 0.56, 0.47, 0.34, 0.23, 0.10], [0.44, 0.52, 0.53, 0.45, 0.33, 0.22, 0.10], n=60), 0)], h=h_ * 1.1)

    m = join_meshes([p[0] for p in PARTS])
    comp = np.concatenate([np.full(len(p[0].v), i) for i, p in enumerate(PARTS)])
    kind = np.array([KIND[p[2]] for p in PARTS])[comp]
    is_ = lambda *k: np.isin(kind, [KIND[q] for q in k])
    along, flow, core = np.zeros(len(m.v), F), np.zeros((len(m.v), 3), F), np.zeros((len(m.v), 3), F)
    for i, p in enumerate(PARTS):
        q = comp == i
        _, t = p[3].param(m.v[q])
        along[q] = t
        flow[q] = p[3].tangent(t)
        core[q] = p[3].c[np.clip((t * (p[3].n - 1)).round().astype(int), 0, p[3].n - 1)]
    log("pièces", len(PARTS), "sommets", len(m.v))

    # ------------------------------------------------------------ relief
    v, n = m.v, m.normals()
    soft, memb = is_("soft").astype(F), is_("memb").astype(F)
    hard = 1 - np.maximum(soft, memb)
    topw = smooth(-0.35, 0.55, n[:, 1])
    m.push(hard * (0.010 * fbm(v, 1.6, 3) + 0.0045 * fbm(v, 6.0, 3, offset=2.0)))
    # abdomen: rings of slack skin, small folds between them
    ring = 0.5 + 0.5 * np.cos(along * 2 * np.pi * 13)
    m.push(soft * (-0.050 * ring**6 - 0.012 * smooth(0.70, 0.95, ridged(v - flow * (np.einsum("ij,ij->i", v, flow) * 0.5)[:, None], 6.0, 4)) + 0.012 * fbm(v, 3.0, 3)))
    m.push(memb * (-0.010 * smooth(0.6, 0.95, ridged(v, 14.0, 3))))
    # warts on the hand and on both sides of the shield: they grow outwards from a centre, like the florets of a daisy
    GA = math.radians(137.50776)
    spots, sizes = [], []


    def sunflower(center, a, b, nn, count, step, r0, grow_, inside_):
        c = np.array([center + a * (step * math.sqrt(k) * math.cos(k * GA)) + b * (step * math.sqrt(k) * math.sin(k * GA)) for k in range(3, count)], F)
        cand = np.flatnonzero(inside_ & (n @ nn > 0.25))
        from mathutils.kdtree import KDTree
        kd = KDTree(len(cand))
        for i, j in enumerate(cand):
            q = v[j] - nn * float((v[j] - center) @ nn)
            kd.insert(q, i)
        kd.balance()
        rng = np.random.default_rng(count)
        c = c + rng.normal(0, step * 0.20, c.shape).astype(F)
        for k, p in enumerate(c):
            if rng.random() < 0.10 + 0.55 * (k / count)**3:
                continue
            q = p - nn * float((p - center) @ nn)
            _, i, d = kd.find(q)
            if d < step * 0.45:
                spots.append(int(cand[i]))
                sizes.append(r0 * (1 + grow_ * math.sin(math.pi * min(1.0, 0.25 + 0.75 * math.sqrt((k + 3) / count)))) * rng.uniform(0.72, 1.18))


    hand = np.array([p[1] == "cl_ha_r" and p[2] == "claw" for p in PARTS])[comp]
    sunflower(at(0.56, 0.04), PD, PU, PN, 150, 0.0385, 0.024, 0.9, hand)
    for k in (1, -1):
        nn = unit(V3(0.62 * k, 0.78, 0.0))
        a = V3(0, 0, -1)
        sunflower(V3(0.40 * k, 2.02, -0.42), a, np.cross(nn, a) * k, nn, 60, 0.034, 0.018, 0.8, kind == KIND["shield"])
    spots, sizes = np.array(spots), np.array(sizes, F)
    free = m.relax(np.isin(np.arange(len(v)), spots).astype(F), 9)
    free = free < 0.0015
    rad = np.full(len(v), 0.03, F)
    rad[spots] = sizes
    boss = lambda u, w, r: (0.62 * np.sqrt(np.clip(1 - (u * u + w * w) / 0.80, 0, 1)), np.clip(1 - (u * u + w * w) / 0.80, 0, 1))
    hb, eb, _ = m.stamp(spots, flow, rad, boss)
    # granules everywhere on the shell, coarser on top, in the flow of each joint
    ends = smooth(0.88, 1.0, along) + smooth(0.12, 0.0, along)
    crowd = 1.35 * fbm(v, 2.1, 3, offset=8.0) + 0.30 * ends + 0.28 * topw - 0.46 - 0.5 * is_("whisk", "stalk")          # bare polished plates between the clusters
    size = np.clip(0.0125 + 0.022 * smooth(0.0, 0.7, crowd) - 0.004 * is_("whisk", "stalk", "tip", "face"), 0.0125, 0.034).astype(F)
    tipk = is_("tip")
    quiet = is_("claw") & (along > 0.86) | tipk & (along > 0.62)
    gmask = (hard > 0.5) & free & ~quiet & (crowd > 0.0)
    idx = m.scatter(size * 1.12, gmask, seed=5, limit=26000)
    log("granules", len(idx))


    def granule(u, w, r):
        q = np.sqrt((u * 0.92)**2 + (w * 1.05)**2) / (0.62 + 0.30 * r[1])
        b = np.clip(1 - q * q, 0, 1)
        return (0.42 + 0.30 * r[2]) * np.sqrt(b) * (1 + 0.45 * u), b


    hg, eg, rg = m.stamp(idx, flow, size, granule)
    m.push(np.maximum(hg, hb) * hard)
    # barnacles: small volcanoes, by colonies
    colony = fbm(v, 1.25, 3, offset=41.0) + 0.25 * topw - 0.8 * is_("whisk", "stalk", "face", "tip") - 0.4 * hand
    brad = np.clip(0.050 + 0.036 * fbm(v, 5.0, 2, offset=3.0), 0.024, 0.085).astype(F)
    ib = m.scatter(brad * 2.1, (colony > 0.52) & (hard > 0.5) & free & ~quiet, seed=9, limit=170)
    log("balanes", len(ib))


    def barnacle(u, w, r):
        a = np.arctan2(w, u)
        q = np.sqrt(u * u + w * w) * (1 + 0.07 * np.cos(a * 6 + r[0] * 6))
        cone = np.clip((0.95 - q) / 0.55, 0, 1)**0.8
        hole = 1 - smooth(0.16, 0.34, q)
        return (0.62 + 0.3 * r[1]) * cone * (1 - 0.75 * hole) * (0.94 + 0.06 * np.cos(a * 18)), np.where(q < 0.95, 0.35 + 0.65 * (1 - hole), 0)


    hc_, ec, rc = m.stamp(ib, flow, brad, barnacle)
    m.push(hc_ * hard)
    v, n = m.v, m.normals()
    cav = np.clip(0.5 + m.cavity(6) * 75, 0, 1)
    band = 0.5 + 0.5 * np.cos((along + 0.035 * fbm(v, 3.0, 3, offset=30.0)) * 2 * np.pi * 4.6 + 2.0 * fbm(v, 0.5, 2, offset=4.0))
    legk = kind == KIND["leg"]
    master = np.array([p[1] in ("cl_ha_r", "cl_fi_r") and p[2] == "claw" for p in PARTS])[comp]
    horn = smooth(0.60, 0.84, along) * tipk
    for pts in (pollex, dact):
        dd, tt = Tube(pts, [0.2, 0.18, 0.12, 0.016], n=30).param(v[master])
        horn[master] = np.maximum(horn[master], smooth(0.70, 0.88, tt + 0.10 * fbm(v[master], 5.0, 3)) * (dd < 0.05))
    minor = np.array([p[1] in ("cl_ha_l", "cl_fi_l") and p[2] == "claw" for p in PARTS])[comp]
    for pts in (lpol, ldac):
        dd, tt = Tube(pts, [0.09, 0.07, 0.05, 0.026], n=30).param(v[minor])
        horn[minor] = np.maximum(horn[minor], smooth(0.80, 0.96, tt + 0.08 * fbm(v[minor], 6.0, 3)) * (dd < 0.05))
    from mathutils.kdtree import KDTree as KD
    tips = [(t * V3(k, 1, 1), z) for t, z in THORNS for k in (1, -1)]
    kd = KD(len(tips))
    for i, (t, z) in enumerate(tips):
        kd.insert(t, i)
    kd.balance()
    thorn = np.zeros(len(v), F)
    for i, q in enumerate(v):
        t, j, d = kd.find(q)
        z = tips[j][1]
        if d < z * 0.75:
            thorn[i] = 1 - d / (z * 0.75)
    molars = np.zeros(len(v), F)
    for pts, d, s in ((pollex, PU, 0.185), (dact, -PU, 0.165)):
        q = master
        c = spline(pts, 50)[5:46]
        t = np.linspace(0.10, 0.92, len(c))
        for k in range(0, len(c)):
            dd = np.linalg.norm(v[q] - (c[k] + d * s * (1 - 0.70 * t[k])), axis=1)
            molars[q] = np.maximum(molars[q], 1 - smooth(0.055, 0.105, dd))
    pale = smooth(0.25, -0.55, n[:, 1])
    m.a.update(cavity=cav, dorsal=n[:, 1] * 0.5 + 0.5, gran=np.clip(np.maximum(eg, eb), 0, 1), boss=np.clip(eb, 0, 1), rnd=rg, barn=np.clip(ec, 0, 1), soft=soft, memb=memb, horn=np.clip(np.maximum(horn, molars), 0, 1), pale=pale,
               band=band * legk * smooth(0.05, 0.16, along) * smooth(0.98, 0.9, along), along=along, ring=ring, thorn=thorn * hard, tipk=tipk.astype(F), stalk=is_("stalk", "whisk").astype(F))
    hi = m.object("high")

    # ------------------------------------------------------------ beaten copper, verdigris, salt
    N = Nodes("cuticle")
    c1, h1 = N.surface("Leather030", 0.55, (0.215, 0.082, 0.044), 0.10, 0.9)
    c2, h2 = N.surface("Metal009", 0.80, (0.120, 0.044, 0.032), 0.15, 0.8, warp=0.05)
    col = N.mix(c1, c2, N.step(N.noise(1.9, 5, offset=1.0), 0.42, 0.64))
    col = N.mix(col, (0.052, 0.017, 0.019), N.mul(N.step(N.add(N.attr("dorsal"), N.mul(N.sub(N.noise(2.6, 5, offset=4.0), 0.5), 1.0)), 0.48, 0.92), 0.80))      # oxblood, almost black on top
    col = N.mix(col, (0.40, 0.185, 0.082), N.mul(N.step(N.add(N.attr("cavity"), N.mul(N.sub(N.noise(6.0, 5, offset=11.0), 0.5), 0.35)), 0.40, 0.18), 0.42))         # ridges burnished by the sand
    col = N.mix(col, (0.44, 0.185, 0.075), N.mul(N.attr("gran"), 0.34))                       # granules polished by the sand
    col = N.mix(col, (0.56, 0.285, 0.120), N.mul(N.attr("boss"), 0.55))
    col = N.mix(col, (0.33, 0.205, 0.130), N.mul(N.attr("pale"), 0.50))
    col = N.mix(col, (0.44, 0.35, 0.245), N.mul(N.step(N.attr("band"), 0.60, 0.72), 0.42))    # rings on the legs
    verd = N.mul(N.step(N.add(N.attr("cavity"), N.mul(N.sub(N.noise(3.2, 6, offset=9.0), 0.5), 0.75)), 0.44, 0.68), N.step(N.noise(1.1, 4, offset=6.0), 0.28, 0.50))
    vcol_ = N.mix((0.085, 0.265, 0.225), (0.230, 0.440, 0.360), N.noise(14, 5, offset=3.0))
    col = N.mix(col, vcol_, N.mul(verd, 0.86))
    col = N.mix(col, (0.030, 0.016, 0.014), N.mul(N.mul(N.step(N.attr("cavity"), 0.62, 0.98), N.sub(1.0, verd)), 0.75))
    col = N.mix(col, (0.60, 0.55, 0.47), N.mul(N.mul(N.step(N.noise(5.5, 7, 0.65, offset=17.0), 0.60, 0.70), N.step(N.attr("dorsal"), 0.3, 0.8)), 0.20))              # dried salt
    alg = N.mul(N.step(N.noise(1.7, 6, offset=23.0), 0.56, 0.66), N.step(N.attr("dorsal"), 0.45, 0.85))
    col = N.mix(col, N.mix((0.060, 0.085, 0.022), (0.150, 0.165, 0.045), N.noise(20, 5)), N.mul(alg, 0.60))
    col = N.mix(col, (0.62, 0.42, 0.24), N.mul(N.step(N.attr("thorn"), 0.05, 0.75), 0.85))
    hornc = N.mix((0.55, 0.43, 0.29), (0.045, 0.030, 0.027), N.step(N.attr("tipk"), 0.4, 0.6))
    col = N.mix(col, hornc, N.attr("horn"))
    bcol = N.mix((0.42, 0.385, 0.325), (0.20, 0.165, 0.135), N.step(N.noise(26, 5), 0.38, 0.66))
    bk = N.step(N.attr("barn"), 0.10, 0.45)
    col = N.mix(col, (0.045, 0.030, 0.026), N.mul(N.sub(N.step(N.attr("barn"), 0.02, 0.10), bk), 0.7))
    col = N.mix(col, bcol, bk)
    mem = N.mix((0.330, 0.060, 0.040), (0.470, 0.140, 0.085), N.noise(16, 4))
    col = N.mix(col, mem, N.attr("memb"))
    sf = N.mix((0.500, 0.205, 0.160), (0.560, 0.360, 0.290), N.step(N.noise(3.0, 5, offset=2.0), 0.35, 0.65))
    sf = N.mix(sf, (0.250, 0.065, 0.105), N.mul(N.attr("ring"), 0.80))
    vein = N.step(N.math("ABSOLUTE", N.sub(N.noise(4.2, 5, distortion=1.2, offset=7.0), 0.5)), 0.030, 0.004)
    sf = N.mix(sf, (0.180, 0.060, 0.170), N.mul(vein, 0.55))
    col = N.mix(col, sf, N.attr("soft"))
    rough = N.mixf(N.mixf(0.46, 0.36, N.attr("gran")), 0.80, verd)
    rough = N.mixf(rough, 0.88, bk)
    rough = N.mixf(rough, 0.80, alg)
    rough = N.mixf(rough, 0.24, N.attr("horn"))
    rough = N.mixf(rough, 0.30, N.math("MAXIMUM", N.attr("memb"), N.attr("soft")))
    hgt = N.mixf(h1, h2, 0.4)
    hi.data.materials.append(N.finish(col, N.mixf(hgt, 0.5, N.math("MAXIMUM", N.attr("soft"), N.attr("horn"))), rough, 0.0, bump=0.007))
    if only == "crab":
        eye_ball(EYE, EYE_R, (0.02, 0.012, 0.006))
        for k in (1, -1):
            tube_mesh(np.array(WH, F) * V3(k, 1, 1), [0.050, 0.038, 0.028, 0.019, 0.011, 0.004], 9, 60).object("w").data.materials.append(bpy.data.materials["eye"])

# ================================================================ the wheelhouse, in its own frame (floor centre at the origin, front = -z)
TILT, ROLL, YAW = math.radians(33), math.radians(-8), math.radians(-5)
FLOOR = V3(0.02, 1.70, 0.50)
cx, sx, cr, sr, cw, sw = math.cos(TILT), math.sin(TILT), math.cos(ROLL), math.sin(ROLL), math.cos(YAW), math.sin(YAW)
RX_ = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]], F)
RZ_ = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]], F)
RY_ = np.array([[cw, 0, sw], [0, 1, 0], [-sw, 0, cw]], F)
HOUSE = RX_ @ RZ_ @ RY_
place = lambda p: (np.asarray(p, F) @ HOUSE.T + FLOOR).astype(F)
turn = lambda d: (np.asarray(d, F) @ HOUSE.T).astype(F)
WX, WY, WZ, T_ = 1.28, 2.30, 1.32, 0.040          # half width, height, half depth, wall
WIN = [(-0.80, 1.60), (0.0, 1.60), (0.80, 1.60)]
if only != "crab":
    fh = Field((-1.75, -0.30, -1.90), (1.75, 3.75, 1.75), 0.0165 if PREVIEW else 0.0125, sym=False)
    A, C = fh.add, fh.cut
    A(Box((0, WY / 2, 0), (WX, WY / 2 + 0.05, WZ), 0.17), 0)
    A(Box((0, 1.13, 0), (WX + 0.045, 0.045, WZ + 0.045), 0.04), 0.012)                      # rubbing strake
    for x, y in WIN:
        A(Box((x, y, -WZ - 0.012), (0.345, 0.375, 0.035), 0.030), 0.006)
    A(Box((0, 2.17, -WZ - 0.13), (WX + 0.05, 0.030, 0.17), 0.028), 0.03)                      # visor
    for z, w in ((-0.42, 0.33), (0.52, 0.33)):
        A(Box((WX + 0.012, 1.62, z), (0.035, 0.31, w), 0.030), 0.006)
    A(Box((-WX - 0.016, 1.06, 0.10), (0.036, 0.94, 0.47), 0.028), 0.006)                      # door
    A(Disc((-WX - 0.045, 1.55, 0.10), 0.23, 0.030, 0), 0.008)
    A(Tube([(-WX - 0.05, 1.02, 0.44), (-WX - 0.12, 1.05, 0.44), (-WX - 0.12, 1.02, 0.24)], [0.022] * 3, n=10), 0.01)
    A(Disc((0.35, 1.55, WZ + 0.02), 0.25, 0.035, 2), 0.008)
    for y in np.linspace(0.45, 2.15, 6):
        A(Tube([(-0.80, y, WZ), (-0.80, y, WZ + 0.13), (-0.30, y, WZ + 0.13), (-0.30, y, WZ)], [0.021] * 4, n=22, p=4), 0.006)
    A(Box((0, WY + 0.055, 0.02), (WX + 0.14, 0.052, WZ + 0.17), 0.05), 0.03, "roof")
    A(Tube([(0, WY + 0.10, -WZ), (0, WY + 0.13, 0), (0, WY + 0.10, WZ)], [1.15, 1.2, 1.15], [0.05] * 3, n=16, p=3), 0.03, "roof")
    A(Tube([(-0.62, WY, 0.62), (-0.64, WY + 0.55, 0.68), (-0.64, WY + 0.86, 0.74)], [0.235, 0.225, 0.225], n=14), 0.02, "roof")             # funnel
    A(Tube([(-0.64, WY + 0.60, 0.69), (-0.64, WY + 0.68, 0.70)], [0.252, 0.252], n=6), 0.01, "roof")
    A(Tube([(0.42, WY, 0.30), (0.44, WY + 0.55, 0.34), (0.50, WY + 1.02, 0.42), (0.68, WY + 1.28, 0.60)], [0.055, 0.050, 0.043, 0.036], n=26), 0.02, "roof")       # bent mast
    A(Tube([(0.05, WY + 0.72, 0.36), (0.45, WY + 0.74, 0.36), (0.86, WY + 0.70, 0.38)], [0.028, 0.034, 0.026], n=14), 0.015, "roof")
    A(Tube([(0.05, WY + 0.10, -0.98), (0.05, WY + 0.30, -0.98)], [0.030, 0.030], n=6), 0.01, "roof")                                 # searchlight
    A(Tube([(0.05, WY + 0.36, -0.82), (0.05, WY + 0.36, -1.02), (0.05, WY + 0.36, -1.12)], [0.10, 0.16, 0.17], n=12), 0.01, "roof")
    rail = [(-1.20, WY + 0.10, 1.10), (-1.20, WY + 0.34, 1.10), (-1.20, WY + 0.36, 0.0), (-1.18, WY + 0.34, -0.95), (-1.14, WY + 0.10, -1.05)]
    for k in (1, -1):
        A(Tube([V3(*p) * V3(k, 1, 1) for p in rail], [0.026] * 5, n=40), 0.008, "roof")
    RINGP = (WX + 0.075, 0.62, -0.56)
    # hollow inside, openings
    C(Box((0, WY / 2 - 0.55, 0), (WX - T_, WY / 2 + 0.55 - 0.02, WZ - T_), 0.14), 0.006)
    for x, y in WIN:
        C(Box((x, y, -WZ), (0.275, 0.305, 0.16), 0.055), 0.006)
    for z, w in ((-0.42, 0.265), (0.52, 0.265)):
        C(Box((WX, 1.62, z), (0.16, 0.245, w), 0.055), 0.006)
    C(Disc((-WX, 1.55, 0.10), 0.165, 0.16, 0), 0.006)
    C(Disc((0.35, 1.55, WZ), 0.185, 0.16, 2), 0.006)
    C(Tube([(-0.64, WY + 0.30, 0.71), (-0.64, WY + 0.95, 0.75)], [0.195, 0.195], n=6), 0.008)
    C(Tube([(0.05, WY + 0.36, -1.06), (0.05, WY + 0.36, -1.25)], [0.140, 0.150], n=6), 0.008)
    seam = Tube([(-WX - 0.03, 0.12, 0.60), (-WX - 0.03, 1.98, 0.60), (-WX - 0.03, 1.98, -0.40), (-WX - 0.03, 0.12, -0.40)], [0.004] * 4, n=60, p=4)
    fh.fold(seam, 0.018, 0.014)

    def torn(x, y, z):                         # ripped from its deck: ragged lower edge, a wide bite in front for the body
        a = np.arctan2(x, -z)
        e = 0.10 + 0.10 * np.sin(a * 3.0 + 1.0) + 0.07 * np.sin(a * 7.0 + 2.0) + 0.045 * np.sin(a * 17.0) + 0.03 * np.sin(a * 31.0 + 4.0)
        bite = 0.44 * np.exp(-(a / 0.62)**4) * (z < 0)
        return y - (e + bite)

    C(Func((-1.7, -0.4, -1.8), (1.7, 0.95, 1.7), torn), 0.004)
    C(Ball((1.18, 2.28, 1.20), (0.42, 0.30, 0.46)), 0.01)                                       # a corner of the roof is gone
    C(Ball((1.30, 0.95, 1.06), (0.20, 0.17, 0.13)), 0.01)
    C(Ball((-0.72, 0.62, 1.34), (0.17, 0.24, 0.20)), 0.01)
    sh = fh.mesh()
    lv = sh.v.copy()                          # wheelhouse frame
    ln = sh.normals()
    outer = smooth(-0.02, 0.05, np.maximum.reduce([np.abs(lv[:, 0]) - WX + 0.02, np.abs(lv[:, 2]) - WZ + 0.02, lv[:, 1] - WY + 0.02]))
    # dents and buckled plates
    dent = fbm(lv, 0.9, 3, offset=5.0)
    dv = np.zeros_like(lv)
    amp = 0.045 * dent + 0.020 * fbm(lv, 2.6, 3, offset=1.0)
    wall = (lv[:, 1] < WY - 0.02)
    dv[:, 0] = np.sign(lv[:, 0]) * amp * (np.abs(lv[:, 0]) > WX - 0.12) * wall
    dv[:, 2] = np.sign(lv[:, 2]) * amp * (np.abs(lv[:, 2]) > WZ - 0.12) * wall
    dv[:, 1] = 0.05 * dent * (~wall)
    crush = lambda p, r, d: np.exp(-np.linalg.norm(lv - V3(*p), axis=1)**2 / (r * r))[:, None] * V3(*d)
    dv += crush((-1.28, 1.95, -1.32), 0.42, (0.13, -0.09, 0.16)) + crush((1.30, 0.50, -1.2), 0.36, (-0.13, 0.05, 0.10)) + crush((0.3, 0.5, 1.35), 0.55, (0, 0, -0.14)) + crush((-1.30, 0.35, 0.95), 0.40, (0.12, 0, -0.06))
    sh.v = (sh.v + sh.relax(dv.astype(F), 5)).astype(F)
    sh._cells = None
    roofd = fh.near("roof", lv, False)
    rust_lo = 1 - smooth(0.0, 0.55, lv[:, 1])
    # colonies of barnacles near the torn edge
    sn0 = sh.normals()
    colony = 0.75 * rust_lo + 0.55 * fbm(lv, 2.1, 3, offset=12.0)
    brad = np.clip(0.040 + 0.024 * fbm(lv, 5.0, 2, offset=3.0), 0.022, 0.065).astype(F)
    ib = sh.scatter(brad * 1.45, (colony > 0.62) & (outer > 0.5), seed=19, limit=520)
    bshape = lambda u, w, r: (lambda q, a: ((0.62 + 0.3 * r[1]) * np.clip((0.95 - q) / 0.55, 0, 1)**0.8 * (1 - 0.75 * (1 - smooth(0.16, 0.34, q))), np.where(q < 0.95, 0.35 + 0.65 * smooth(0.16, 0.34, q), 0)))(np.sqrt(u * u + w * w) * (1 + 0.07 * np.cos(np.arctan2(w, u) * 6 + r[0] * 6)), 0)
    hb2, eb2, _ = sh.stamp(ib, np.broadcast_to(V3(0, 1, 0), lv.shape), brad, bshape)
    sh.push(hb2)
    scav = np.clip(0.5 + sh.cavity(6) * 60, 0, 1)
    sh.a.update(loc=lv, cavity=scav, up=ln[:, 1] * 0.5 + 0.5, outer=outer.astype(F), barn=np.clip(eb2, 0, 1), low=rust_lo.astype(F), roof=(1 - smooth(0.0, 0.05, roofd)).astype(F), hx=np.abs(ln[:, 0]))
    house_l = sh.v.copy()
    sh.v = place(sh.v)
    sh._cells = None
    shi = sh.object("house_high")

    M = Nodes("wheelhouse")
    M.coord = M.attr("loc", "Vector")
    sep = M.new("ShaderNodeSeparateXYZ")
    M.link(M.coord, sep.inputs[0])
    X, Y, Z = sep.outputs
    r1, rh1 = M.surface("rusty_metal_04", 1.10, (0.215, 0.092, 0.042), 0.45, 1.0)
    r2, rh2 = M.surface("rust_coarse_01", 0.90, (0.140, 0.055, 0.030), 0.45, 1.0)
    rust = M.mix(r1, r2, M.step(M.noise(2.2, 5, offset=3.0), 0.40, 0.62))
    rust = M.mix(rust, (0.36, 0.17, 0.065), M.mul(M.step(M.noise(7.0, 6, offset=8.0), 0.55, 0.70), 0.55))
    cream, pch = M.surface("rusty_painted_metal", 1.4, (0.560, 0.505, 0.385), 0.06, 0.35)
    mint = (0.225, 0.400, 0.330)
    lower = M.step(Y, 1.135, 1.125)
    paint = M.mix(cream, mint, lower)
    strake = M.mul(M.step(Y, 1.075, 1.085), M.step(Y, 1.185, 1.175))
    paint = M.mix(paint, (0.520, 0.150, 0.085), strake)
    paint = M.mix(paint, (0.33, 0.30, 0.25), M.mul(M.attr("roof"), 0.6))
    paint = M.mix(paint, (0.62, 0.60, 0.53), M.mul(M.step(M.noise(1.3, 5, offset=31.0), 0.45, 0.75), 0.35))      # bleached by the sun
    # paint survives in the middle of the plates, goes at the edges, at the bottom and under the windows
    keep = M.add(M.mul(M.sub(M.noise(2.6, 8, 0.62, offset=14.0), 0.5), 1.35), M.mul(M.sub(M.noise(13.0, 5, 0.6, offset=2.0), 0.5), 0.45))
    keep = M.add(keep, M.mul(M.math("ABSOLUTE", M.sub(M.attr("cavity"), 0.5)), -1.10))
    keep = M.add(keep, M.mul(M.attr("low"), -0.62))
    streaks = M.noise(1.0, 6, 0.6, offset=5.0, vector=M.place((0.085, 1.9, 0.085), vector=M.coord))
    keep = M.add(keep, M.mul(M.sub(streaks, 0.5), -0.95))
    keep = M.mul(M.add(keep, 0.24), M.attr("outer"))
    pm = M.step(keep, 0.02, 0.055)
    rim = M.mul(M.step(keep, -0.04, 0.02), M.sub(1.0, pm))
    col = M.mix(rust, paint, pm)
    col = M.mix(col, (0.075, 0.030, 0.020), M.mul(rim, 0.65))
    runs = M.mul(M.step(streaks, 0.54, 0.70), M.step(M.attr("up"), 0.75, 0.5))
    col = M.mix(col, (0.255, 0.105, 0.040), M.mul(M.mul(runs, pm), 0.60))                       # rust runs over the paint
    # rivets and welds drawn exactly in the frame of the ship
    U = M.add(X, Z)
    fr = M.sub(M.math("FRACT", M.math("DIVIDE", U, 0.105)), 0.5)
    riv = None
    for y0 in (0.36, 1.03, 1.235, 2.08):
        d = M.math("SQRT", M.add(M.math("POWER", M.mul(fr, 0.105), 2.0), M.math("POWER", M.sub(Y, y0), 2.0)))
        k = M.step(d, 0.017, 0.008)
        riv = k if riv is None else M.math("MAXIMUM", riv, k)
    riv = M.mul(M.mul(riv, M.attr("outer")), M.step(M.attr("up"), 0.75, 0.6))
    col = M.mix(col, (0.19, 0.080, 0.036), M.mul(riv, 0.55))
    hgt = M.mixf(M.mul(M.mixf(rh1, rh2, 0.5), 0.9), M.add(0.95, M.mul(pch, 0.10)), pm)
    hgt = M.add(hgt, M.mul(riv, 1.5))
    # green film, lichens on the roof, black tide line
    alg = M.mul(M.step(M.add(M.noise(1.8, 6, offset=40.0), M.mul(M.attr("low"), 0.22)), 0.56, 0.70), M.attr("outer"))
    col = M.mix(col, M.mix((0.055, 0.075, 0.020), (0.130, 0.145, 0.040), M.noise(18, 5)), M.mul(alg, 0.72))
    lic, lih = M.surface("lichen_rock", 0.65, (0.420, 0.330, 0.085), 0.5, 1.0)
    lk = M.mul(M.step(M.noise(4.2, 6, offset=51.0), 0.57, 0.63), M.step(M.attr("up"), 0.60, 0.85))
    col = M.mix(col, lic, M.mul(lk, 0.80))
    col = M.mix(col, (0.024, 0.020, 0.016), M.mul(M.step(M.add(M.attr("low"), M.mul(M.sub(M.noise(5, 4), 0.5), 0.4)), 0.80, 1.05), 0.55))
    col = M.mix(col, (0.030, 0.020, 0.016), M.mul(M.step(M.attr("cavity"), 0.62, 0.95), 0.55))
    col = M.mix(col, (0.045, 0.028, 0.020), M.mul(M.sub(1.0, M.attr("outer")), 0.60))
    bk = M.step(M.attr("barn"), 0.10, 0.45)
    col = M.mix(col, M.mix((0.42, 0.385, 0.325), (0.20, 0.165, 0.135), M.step(M.noise(26, 5), 0.38, 0.66)), bk)
    ro = M.mixf(0.86, M.mixf(0.42, 0.62, M.noise(5, 5)), pm)
    ro = M.mixf(ro, 0.90, M.math("MAXIMUM", alg, bk))
    shi.data.materials.append(M.finish(col, hgt, ro, 0.0, bump=0.010))

VIEWS = {
    "side": ((-11.5, 2.2, -0.2), (0, 1.9, -0.2), 46), "right": ((11.5, 2.2, -0.4), (0, 1.9, -0.4), 46), "q": ((-5.2, 2.1, -8.0), (0, 1.9, -0.6), 50), "q2": ((5.4, 2.4, -8.0), (0, 1.9, -0.6), 50),
    "front": ((0.2, 1.75, -10.0), (0, 1.9, 0), 46), "head": ((-1.5, 1.95, -4.9), (0, 1.62, -1.6), 46), "claw": ((3.9, 1.7, -4.6), (0.9, 1.15, -2.9), 42), "back": ((-6.0, 4.4, 7.6), (0, 2.2, 0.8), 46), "small": ((-2.9, 1.9, -4.4), (-0.95, 1.05, -2.8), 40),
}
if PREVIEW:
    preview(NAME, args[-1], VIEWS, args[1])

# ================================================================ skeleton
rig = Rig()
rig.add("pelvis", (0, 1.50, 0.35))
rig.add("spine", (0, 1.55, 0.05), "pelvis")
rig.add("chest", (0, 1.60, -0.45), "spine")
rig.add("head", (0, 1.55, -1.40), "chest", tail=(0, 1.5, -1.9))
rig.add("jaw", (0, 1.38, -1.66), "head", tail=(0, 1.15, -1.8))
rig.side("mand", (0.17, 1.45, -1.60), "head", tail=(0.1, 0.9, -1.95))
rig.side("eye", (0.13, 1.66, -1.65), "head", tail=EYE)
rig.side("antl", (0.07, 1.68, -1.77), "head", tail=(0.15, 2.1, -2.2))
whisk = spline(WH, 60)
WJ = [(0.33, 1.56, -1.62), WH[0], tuple(whisk[20]), tuple(whisk[40])]
for i, p in enumerate(WJ):
    rig.side(f"ant{i + 1}", p, f"ant{i}" if i else "head", tail=WH[-1] if i == 3 else None)
for tag, J in LEGS.items():
    rig.side(tag + "_up", J[0], "chest")
    rig.side(tag + "_lo", J[1], tag + "_up")
    rig.side(tag + "_ft", J[2], tag + "_lo")
    rig.side(tag + "_to", J[3] + V3(0, 0.02, 0), tag + "_ft", tail=J[3] + V3(0, -0.1, 0))
for q, J, tip_, hinge in (("r", (CS, CE, CW), at(2.0, -0.1), HINGE), ("l", (LS, LE, LW), al(1.4, -0.08), LH)):
    rig.add("cl_up_" + q, J[0], "chest")
    rig.add("cl_lo_" + q, J[1], "cl_up_" + q)
    rig.add("cl_ha_" + q, J[2], "cl_lo_" + q, tail=tip_)
    rig.add("cl_fi_" + q, hinge, "cl_ha_" + q, tail=tip_)
TJ = [(0, 1.66, 0.45), (0.05, 2.08, 1.08), (0.28, 2.42, 1.78)]
for i, p in enumerate(TJ):
    rig.add(f"tail{i + 1}", p, f"tail{i}" if i else "pelvis", tail=AB[-3] if i == 2 else None)
rig.add("sill", FLOOR, "spine", tail=place((0, 0.4, 0)))
rig.add("house", FLOOR, "sill", tail=place((0, 1.0, 0)))
rig.add("roof", place((0, WY, 0)), "house", tail=place((0, WY + 0.6, 0)))
bone_of = np.array([rig.i[p[1]] if p[1] in rig.i else rig.i["tail2"] for p in PARTS])


def crab_weights(lm, W):
    src = nearest(m.v, lm.v)
    W = np.zeros((len(lm.v), len(rig.j)), F)
    W[np.arange(len(src)), bone_of[comp[src]]] = 1
    # the abdomen bends, and holds to the shield at its root
    s = kind[src] == KIND["soft"]
    t = along[src]
    w = np.zeros((s.sum(), len(rig.j)), F)
    u = t[s]
    stops = [(-1, "pelvis"), (0.04, "pelvis"), (0.20, "tail1"), (0.42, "tail2"), (0.68, "tail3"), (2, "tail3")]
    for (a, ba), (b, bb) in zip(stops[:-1], stops[1:]):
        q = (u >= a) & (u < b)
        k = smooth(a, b, u[q])
        w[q, rig.i[ba]] += 1 - k
        w[q, rig.i[bb]] += k
    W[s] = w
    return W


# charts: each piece, split along its axis into two halves
halves = np.zeros(len(m.v), int)
for i, p in enumerate(PARTS):
    q = comp == i
    ref = V3(0, 0, 1) if p[1].endswith(("_up_r", "_up_l", "_lo_r", "_lo_l", "_ft_r", "_ft_l")) and p[2] in ("leg", "tip") else V3(1, 0, 0) if p[2] in ("shield", "face", "soft") else V3(0, 1, 0)
    if p[2] in ("shield", "face"):
        halves[q] = (n[q][:, 1] > 0.05) * 2 + (m.v[q][:, 0] > 0) * (p[2] == "shield")
    elif p[2] == "claw" and p[1] in ("cl_ha_r", "cl_fi_r"):
        halves[q] = (n[q] @ PN > 0)
    else:
        halves[q] = ((m.v[q] - core[q]) @ ref > 0)
lab_src = comp * 4 + halves


def crab_label(c):
    return lab_src[nearest(m.v, c)]


focus = np.array([{"face": 1.35, "stalk": 1.4, "whisk": 1.2, "claw": 1.25 if p[1] in ("cl_ha_r", "cl_fi_r") else 1.1, "memb": 0.6, "soft": 0.85, "shield": 1.1}.get(p[2], 1.0) for p in PARTS], F)
detail = np.clip(0.22 + 0.5 * is_("claw") * hand + 0.45 * is_("face", "stalk", "whisk") + 0.35 * thorn - 0.15 * is_("memb", "soft"), 0, 1)
ob, lm, W, arm = assemble(NAME, m, hi, N, 36000, detail, crab_label, lambda c: focus[comp[nearest(m.v, c)]], rig, {"chest": [((0, 1.6, -1.2), (0, 1.6, 0.2), 0.6, 0.6)]}, 0.05, 0, extrude=0.016, ray=0.045, fix=crab_weights,
                          vertex=lambda s: np.stack([np.zeros(len(s)), m.a["memb"][s] * 0.6, m.a["soft"][s], m.a["soft"][s]], 1), ao_dist=0.6)
obs = [ob]

# ---------------------------------------------------------------- wheelhouse: roof, walls, torn sill
wob = 0.10 * fbm(lv, 1.6, 3, offset=61.0) + 0.05 * fbm(lv, 6.0, 2, offset=2.0)
grp = np.where(lv[:, 1] > 2.06 + 0.6 * wob, 0, np.where(lv[:, 1] < 0.40 + 1.3 * wob, 2, 1))
dom = np.abs(ln).argmax(1)
wallid = dom * 2 + (np.take_along_axis(ln, dom[:, None], 1)[:, 0] > 0)
hlab = grp * 24 + wallid + 6 * (outer < 0.5)


def house_label(c):
    return hlab[nearest(sh.v, c)]


hob, hlm, _, _ = assemble(NAME + "_shell", sh, shi, M, 21000, np.clip(np.abs(scav - 0.5) * 1.6 * outer + 0.15, 0, 1), house_label, lambda c: np.where(outer[nearest(sh.v, c)] > 0.5, 1.0, 0.42), rig, {"house": [(FLOOR, place((0, 2, 0)), 1, 1)]}, 0.02, 0,
                          extrude=0.020, ray=0.055, vertex=lambda s: np.stack([np.zeros(len(s)), np.zeros(len(s)), np.zeros(len(s)), np.zeros(len(s))], 1))
hv = verts_of(hob)
hf = faces_of(hob)
fg = grp[nearest(sh.v, hv[hf].mean(1))]
import bmesh
for g, (nm, bone) in enumerate((("shell_a", "roof"), ("shell_b", "house"), ("shell_c", "sill"))):
    o = hob.copy()
    o.data = hob.data.copy()
    o.name = o.data.name = nm
    bpy.context.scene.collection.objects.link(o)
    for md in list(o.modifiers):
        o.modifiers.remove(md)
    rigid(o, rig, bone, arm)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if fg[f.index] != g], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    log(nm, len(o.data.polygons), "triangles")
    obs.append(o)
bpy.data.objects.remove(hob)

# ---------------------------------------------------------------- window panes: COLOR r = lit, g = random, b = broken edge
panes = []


def pane(c, half, axis, lit, rnd, broken=0):
    """Pane in the frame of the ship; broken: only shards left around the frame."""
    c = V3(*c)
    a, b = (V3(1, 0, 0), V3(0, 1, 0)) if axis == 2 else (V3(0, 0, 1), V3(0, 1, 0))
    outn = V3(*c) * (V3(0, 0, 1) if axis == 2 else V3(1, 0, 0))
    vs, fs, uv = [], [], []
    if not broken:
        k = 5
        for i in range(k):
            for j in range(k):
                u, w = i / (k - 1), j / (k - 1)
                vs.append(c + a * half[0] * (2 * u - 1) + b * half[1] * (2 * w - 1))
                uv.append((u, w))
        for i in range(k - 1):
            for j in range(k - 1):
                p = i * k + j
                fs += [(p, p + k, p + k + 1), (p, p + k + 1, p + 1)]
    else:
        rg = np.random.default_rng(broken)
        per = [(-1, -1), (-0.3, -1), (0.4, -1), (1, -1), (1, -0.2), (1, 0.5), (1, 1), (0.2, 1), (-0.5, 1), (-1, 1), (-1, 0.3), (-1, -0.4)]
        for i in range(len(per)):
            p, q = np.array(per[i], F), np.array(per[(i + 1) % len(per)], F)
            tip = (p + q) / 2 * rg.uniform(0.35, 0.88) + rg.normal(0, 0.10, 2)
            n0 = len(vs)
            for z in (p, q, tip):
                vs.append(c + a * half[0] * z[0] + b * half[1] * z[1])
                uv.append(((z[0] + 1) / 2, (z[1] + 1) / 2))
            fs.append((n0, n0 + 1, n0 + 2))
    t = Mesh(np.array(vs, F), np.array(fs, np.int64))
    if np.einsum("ij,j->i", t.normals(), outn).sum() < 0:
        t.f = t.f[:, ::-1]
    t.v = place(t.v)
    t.uv = np.array(uv, F)
    t.tint = np.tile(np.array([lit, rnd, 1.0 if broken else 0.0, 1], F), (len(vs), 1))
    panes.append(t)


off = lambda p: tuple(np.array(p, F))
pane((WIN[0][0], WIN[0][1], -WZ + 0.02), (0.30, 0.33), 2, 1.0, 0.2)
pane((WIN[1][0], WIN[1][1], -WZ + 0.02), (0.30, 0.33), 2, 0.0, 0.5, 5)
pane((WIN[2][0], WIN[2][1], -WZ + 0.02), (0.30, 0.33), 2, 0.12, 0.7)
pane((WX - 0.02, 1.62, -0.42), (0.29, 0.27), 0, 0.0, 0.3, 9)
pane((WX - 0.02, 1.62, 0.52), (0.29, 0.27), 0, 0.10, 0.9)
pane((-WX + 0.02, 1.55, 0.10), (0.18, 0.18), 0, 0.85, 0.4)
j = join_uv(panes)
po = with_uv(j, "panes")
vcol(po, np.concatenate([t.tint for t in panes]))
rigid(po, rig, "house", arm)
obs.append(po)

# ---------------------------------------------------------------- whiskers, pearl
feel = []
for k in (-1, 1):
    feel.append(tube_mesh(np.array(WH, F) * V3(k, 1, 1), [0.050, 0.038, 0.029, 0.021, 0.013, 0.004], 9, 56, wobble=0.05, seed=2))
j = join_uv(feel)
wo = with_uv(j, "whiskers")
ww = np.zeros((len(j.v), len(rig.j)), F)
for i, t in enumerate(feel):
    q = "l" if i == 0 else "r"
    s = slice(i * len(t.v), (i + 1) * len(t.v))
    a = t.uv[:, 1]
    k1, k2 = smooth(0.24, 0.44, a), smooth(0.57, 0.77, a)
    ww[s, rig.i["ant2_" + q]] = 1 - k1
    ww[s, rig.i["ant3_" + q]] = k1 * (1 - k2)
    ww[s, rig.i["ant4_" + q]] = k2
bind(wo, rig, ww, arm)
obs.append(wo)
PEARL = V3(-0.10, 2.70, 1.10)
bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=22, radius=1)
o = bpy.context.object
pv, pf = verts_of(o), np.array([list(p.vertices)[:3] for p in o.data.polygons] + [[p.vertices[0], p.vertices[2], p.vertices[3]] for p in o.data.polygons if len(p.vertices) == 4], np.int64)
bpy.data.objects.remove(o)
pm_ = Mesh(pv * (0.235, 0.215, 0.245) * (1 + 0.05 * fbm(pv, 1.4, 2))[:, None] + PEARL, pf)
pm_.uv = np.stack([np.arctan2(pv[:, 0], pv[:, 2]) / 6.2832 + 0.5, pv[:, 1] * 0.5 + 0.5], 1).astype(F)
pe = with_uv(pm_, "pearl")
rigid(pe, rig, "tail2", arm)
obs.append(pe)

# ---------------------------------------------------------------- bristles: mouth, fringe of the legs and claws
hair = Hair(m, lm, W)
mouthk = np.array([p[1].startswith("mand") for p in PARTS])[comp]
smallc = np.array([p[1] in ("cl_ha_l", "cl_fi_l", "cl_lo_l") and p[2] == "claw" for p in PARTS])[comp]
bigc = np.array([p[1] in ("cl_ha_r", "cl_fi_r", "cl_lo_r", "cl_up_r") and p[2] == "claw" for p in PARTS])[comp]
side_ = np.abs(np.einsum("ij,ij->i", n, flow)) < 0.4
rg = np.random.default_rng(3)
patch = fbm(v, 3.0, 3, offset=71.0)
hair.add(mouthk & side_ & (np.abs(n[:, 0]) > 0.25), 0.042, 0.13, 0.060, 0.75, 0.10, flow * 0.6 + n * 0.6, 21, (0, 1, 2, 3), segs=2, spread=0.35)
hair.add(is_("tip") & side_ & (along < 0.6), 0.075, 0.10, 0.060, 0.55, 0.05, flow, 23, (0, 1, 2, 3), segs=2, spread=0.3)
obs.append(hair.object("hair", rig, arm))

# ---------------------------------------------------------------- what grows on it
rng = np.random.default_rng(8)
hn = sh.normals()
plants = []


def sow(mesh, nrm, mask, spacing, kinds, size, how, bone, seed, sink=0.02):
    """how: 'up' grows towards the sky, 'hang' falls from its root, 'out' follows the surface."""
    for i in mesh.scatter(spacing, mask, seed=seed):
        nn = nrm[i]
        d = {"up": nn * 0.55 + V3(0, 0.85, 0), "hang": nn * 0.50 + V3(0, -1.0, 0), "out": nn}[how]
        b = bone if isinstance(bone, str) else bone(i)
        kd_ = kinds[rng.integers(len(kinds))]
        plants.append({"k": kd_, "b": b, "at": np.round((mesh.v[i] - nn * sink).astype(float), 3).tolist(), "up": np.round(unit(d).astype(float), 3).tolist(), "yaw": round(float(rng.random() * 6.283), 2),
                       "s": round(float(rng.uniform(*size)), 3), "r": round(float(rng.random()), 2)})


hb_ = lambda i: ("roof", "house", "sill")[grp[i]]
out_ = outer > 0.6
L_ = lambda a: lv[:, a]
up_ = ln[:, 1]
sow(sh, hn, out_ & (up_ > 0.75) & (L_(1) > WY) & (L_(1) < WY + 0.17) & (np.hypot(L_(0) + 0.63, L_(2) - 0.68) > 0.30), 0.42, ("oyat_a", "oyat_b", "oyat_a"), (0.75, 1.25), "up", hb_, 31)
sow(sh, hn, out_ & (up_ > 0.75) & (L_(1) > WY) & (L_(1) < WY + 0.17), 0.62, ("sorrel_a", "oyat_b"), (0.8, 1.2), "up", hb_, 32)
sow(sh, hn, out_ & (up_ > 0.6) & (np.abs(L_(1) - 1.17) < 0.06), 0.55, ("oyat_b", "wrack_b"), (0.45, 0.75), "up", hb_, 33)
sow(sh, hn, out_ & (L_(1) > WY - 0.06) & (L_(1) < WY + 0.09) & (up_ < 0.35) & (fbm(lv, 0.8, 2, offset=4.0) > -0.02), 0.36, ("wrack_a", "wrack_a", "ulva_a", "wrack_b"), (0.75, 1.15), "hang", hb_, 34)
sow(sh, hn, out_ & (np.abs(L_(1) - 1.10) < 0.05) & (up_ < 0.2) & (fbm(lv, 1.0, 2, offset=14.0) > 0.02), 0.40, ("wrack_a", "wrack_b", "ulva_a"), (0.6, 1.0), "hang", hb_, 35)
sow(sh, hn, out_ & (grp == 2) & (up_ < 0.4), 0.34, ("wrack_a", "wrack_b", "ulva_a", "wrack_a"), (0.6, 1.05), "hang", hb_, 36)
low_ = out_ & (np.abs(up_) < 0.45) & (L_(1) < 1.0)
sow(sh, hn, low_ & (L_(1) < 0.75) & (fbm(lv, 1.5, 2, offset=24.0) > 0.20), 0.34, ("anem_b", "anem_a", "anem_b"), (0.7, 1.15), "out", hb_, 37)
sow(sh, hn, low_ & (fbm(lv, 1.1, 2, offset=33.0) + 0.55 * (0.55 - L_(1)) > 0.16), 0.145, ("mussel_a",), (0.85, 1.35), "out", hb_, 38)
top_ = (hard > 0.5) & (n[:, 1] > 0.55)
bone_name = lambda i: PARTS[comp[i]][1]
armk = np.array([p[1] in ("cl_up_r", "cl_lo_r", "cl_lo_l", "cl_up_l") and p[2] == "claw" for p in PARTS])[comp]
sow(m, n, armk & (n[:, 1] > 0.10) & (n[:, 1] < 0.7) & (n[:, 2] > -0.2), 0.62, ("wrack_b", "mussel_a", "wrack_b"), (0.55, 0.9), "hang", bone_name, 39, 0.012)
sow(m, n, is_("leg") & top_ & (np.abs(along - 0.5) < 0.45), 0.75, ("wrack_b", "ulva_a", "wrack_b"), (0.5, 0.8), "hang", bone_name, 40, 0.012)
sow(m, n, is_("shield") & top_ & (m.v[:, 2] > -0.75) & (m.v[:, 2] < 0.05), 0.42, ("anem_b", "mussel_a", "anem_a"), (0.55, 0.95), "out", bone_name, 41, 0.012)
log("plantes", len(plants))

LEG = lambda t, f: [{"bones": [f"{t}_up_{q}", f"{t}_lo_{q}", f"{t}_ft_{q}", f"{t}_to_{q}"], "front": f, "side": k} for q, k in (("l", -1), ("r", 1))]
P_ = lambda *a: place(a).astype(float)
wall_hits = [hit("shell", "house", P_(x, y, z), r) for x, y, z, r in ((-0.72, 1.50, -0.80, 0.72), (0.72, 1.50, -0.80, 0.72), (-0.72, 1.50, 0.75, 0.74), (0.72, 1.50, 0.75, 0.74), (0, 1.55, 0.0, 0.85), (-0.80, 0.65, -0.75, 0.62), (0.80, 0.65, -0.75, 0.62), (-0.76, 0.65, 0.80, 0.66), (0.76, 0.65, 0.80, 0.66))]
roof_hits = [hit("shell", "roof", P_(x, 2.35, z), 0.62) for x in (-0.75, 0.75) for z in (-0.75, 0.75)]
export(NAME, obs, arm, {
    "name": NAME, "bones": rig_info(rig), "legs": LEG("f", True) + LEG("h", False),
    "arms": [{"bones": ["cl_up_r", "cl_lo_r", "cl_ha_r", "cl_fi_r"], "tag": "cr", "dir": PD, "out": PN}, {"bones": ["cl_up_l", "cl_lo_l", "cl_ha_l", "cl_fi_l"], "tag": "cl", "dir": LD, "out": LN}],
    "spine": ["pelvis", "spine", "chest"], "neck": ["head"], "tail": ["tail1", "tail2", "tail3"], "jaw": "jaw", "jaw_open": 0.5,
    "house": {"floor": FLOOR, "axes": HOUSE.T, "half": [WX + 0.10, (WY + 0.10) / 2, WZ + 0.12]},
    "eyes": [{"at": EYE * (k, 1, 1), "r": EYE_R, "look": LOOK * (k, 1, 1), "bone": "eye_" + q} for k, q in ((-1, "l"), (1, "r"))],
    "mouth": (0, 1.25, -2.0), "height": 4.7, "length": 6.4,
    "hits": [hit("head", "head", (0, 1.52, -1.62), 0.44)] + both("head", "eye_", tuple(EYE), 0.22) + [hit("pincer", "cl_ha_r", at(0.55, 0), 0.55), hit("pincer", "cl_ha_r", at(1.45, 0.05), 0.42), hit("pincer", "cl_lo_r", (CE + CW) / 2, 0.36)]
    + both("antennas", "ant2_", tuple(whisk[12]), 0.22) + both("antennas", "ant3_", tuple(whisk[30]), 0.24) + both("antennas", "ant4_", tuple(whisk[48]), 0.24)
    + wall_hits + roof_hits + [hit("belly", "tail1", (0.02, 1.98, 0.85), 0.62), hit("belly", "tail2", (0.10, 2.30, 1.35), 0.60), hit("belly", "tail3", (0.36, 2.35, 1.95), 0.46), hit("belly", "tail2", PEARL, 0.34)]
    + [hit("under", "chest", (0, 1.16, -0.85), 0.42), hit("under", "pelvis", (0, 1.22, -0.05), 0.46), hit("under", "pelvis", (0, 1.42, 0.55), 0.48), hit("body", "chest", (0, 1.78, -0.95), 0.60), hit("body", "chest", (0, 1.80, -0.25), 0.62), hit("body", "cl_up_l", (LS + LE) / 2, 0.30), hit("body", "cl_ha_l", al(0.35, 0), 0.32), hit("body", "cl_up_r", (CS + CE) / 2, 0.36)]
    + [h for t, J in LEGS.items() for h in both("legs", t + "_up_", tuple(lerp(J[0], J[1], 0.55)), 0.32) + both("legs", t + "_lo_", tuple(lerp(J[1], J[2], 0.45)), 0.27) + both("legs", t + "_ft_", tuple(lerp(J[2], J[3], 0.4)), 0.22)],
    "circles": [{"bone": "chest", "at": (0, 0, -0.7), "r": 1.15}, {"bone": "pelvis", "at": (0, 0, 0.9), "r": 1.25}, {"bone": "cl_ha_r", "at": tuple(at(0.9, 0)), "r": 0.6}],
    "carve": [{"id": "claw", "at": at(0.9, 0), "bone": "cl_ha_r"}, {"id": "head", "at": (0, 1.5, -1.6), "bone": "head"}, {"id": "belly", "at": (0.2, 1.9, 1.3), "bone": "tail2"}, {"id": "leg", "at": tuple(LEGS["h"][1] * V3(-1, 1, 1)), "bone": "h_lo_l"}],
    "plants": plants,
})
