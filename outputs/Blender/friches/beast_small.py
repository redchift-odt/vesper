"""Petites bêtes des friches : Sauteur de lierre (crapaud bondissant) et Glaneur de brindilles (échassier de bois mort).

blender -b --factory-startup -P beast_small.py -- <sauteur|glaneur> preview all <dossier> | build x
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beast_kit import *

args = argv()
NAME = next(k for k in ("sauteur", "glaneur") if k in args)
PREVIEW = "preview" in args
reset()
FROG = NAME == "sauteur"
H = (0.0058 if PREVIEW else 0.0044) if FROG else (0.0066 if PREVIEW else 0.0050)

if FROG:
    fld = Field((-0.42, -0.02, -0.66), (0.42, 0.72, 0.66), H)
    A, C = fld.add, fld.cut
    A(Tube([(0, 0.24, 0.44), (0, 0.33, 0.30), (0, 0.42, 0.06), (0, 0.43, -0.16), (0, 0.42, -0.30)], [0.07, 0.145, 0.185, 0.175, 0.15], [(0.06, 0.07), (0.11, 0.13), (0.125, 0.17), (0.12, 0.16), (0.10, 0.12)], n=30), 0, "torso")
    A(Tube([(0, 0.44, -0.24), (0, 0.42, -0.40), (0, 0.38, -0.54)], [0.165, 0.150, 0.085], [(0.090, 0.095), (0.070, 0.080), (0.040, 0.050)], n=20, p=2.3), 0.05, "skull")
    A(Tube([(0, 0.355, -0.22), (0, 0.318, -0.38), (0, 0.325, -0.52)], [0.150, 0.135, 0.075], [(0.045, 0.055), (0.030, 0.045), (0.020, 0.026)], n=20), 0.018, "jaw")
    C(Tube([(0, 0.365, -0.27), (0, 0.352, -0.42), (0, 0.350, -0.58), (0, 0.35, -0.7)], [0.20, 0.21, 0.21, 0.21], [0.004, 0.006, 0.007, 0.010]), 0.005, "mouth")
    C(Tube([(0, 0.365, -0.30), (0, 0.352, -0.46)], [0.10, 0.065], [0.022, 0.014]), 0.010, "mouth")
    EYE, LOOK, EYE_R = np.array([0.108, 0.492, -0.375], F), unit(np.array([0.72, 0.18, -0.66], F)), 0.036
    fld.eye(EYE, EYE_R, LOOK, up=(0.2, 1, 0.3), width=1.16, opening=0.60, lid=1.36, k=0.016)
    C(Ball((0.026, 0.408, -0.590), (0.009, 0.008, 0.02), axis=(-0.4, 0.2, 1)), 0.005, "nostril")
    A(Tube([(0.13, 0.36, -0.14), (0.22, 0.26, -0.13), (0.245, 0.185, -0.12)], [0.060, 0.050, 0.036]), 0.03, "arm")
    A(Tube([(0.245, 0.19, -0.12), (0.255, 0.11, -0.17), (0.250, 0.045, -0.215)], [0.038, 0.034, 0.024]), 0.016, "arm")
    A(Tube([(0.11, 0.32, 0.27), (0.23, 0.35, 0.12), (0.30, 0.34, -0.02)], [0.085, 0.082, 0.050]), 0.03, "leg")
    A(Tube([(0.30, 0.345, -0.03), (0.315, 0.21, 0.13), (0.30, 0.095, 0.29)], [0.050, 0.052, 0.028]), 0.016, "leg")
    A(Tube([(0.30, 0.09, 0.30), (0.305, 0.055, 0.16), (0.31, 0.030, 0.04)], [0.028, 0.026, 0.026]), 0.012, "leg")
    for x, z in ((-0.050, -0.105), (0.0, -0.125), (0.050, -0.105)):
        A(Tube([(0.250, 0.040, -0.215), (0.250 + x, 0.018, -0.215 + z)], [0.017, 0.010]), 0.008, "toes")
        A(Ball((0.250 + x, 0.016, -0.22 + z), (0.016, 0.010, 0.016)), 0.005, "toes")
        A(Tube([(0.31, 0.030, 0.05), (0.31 + x * 1.3, 0.018, 0.03 + z * 1.45)], [0.020, 0.010]), 0.008, "toes")
        A(Ball((0.31 + x * 1.3, 0.016, 0.025 + z * 1.45), (0.018, 0.010, 0.018)), 0.005, "toes")
    ALL = ("skull", "jaw")
    m = fld.mesh()
else:
    fld = Field((-0.55, -0.02, -1.10), (0.55, 1.75, 0.95), H)
    A, C = fld.add, fld.cut
    A(Tube([(0, 0.98, 0.62), (0, 1.00, 0.40), (0, 1.02, 0.12), (0, 1.03, -0.16), (0, 1.10, -0.32), (0, 1.24, -0.42), (0, 1.38, -0.50), (0, 1.46, -0.56)], [0.030, 0.105, 0.150, 0.130, 0.075, 0.052, 0.047, 0.050],
           [(0.03, 0.03), (0.09, 0.10), (0.12, 0.16), (0.11, 0.15), (0.075, 0.09), (0.055, 0.06), (0.05, 0.05), (0.05, 0.05)], n=40), 0, "torso")
    A(Ball((0, 1.49, -0.60), (0.078, 0.070, 0.095)), 0.035, "skull")
    A(Tube([(0, 1.485, -0.64), (0, 1.465, -0.80), (0, 1.415, -0.96), (0, 1.350, -1.05)], [0.052, 0.034, 0.024, 0.006], [(0.040, 0.030), (0.028, 0.016), (0.020, 0.010), (0.006, 0.004)], n=20), 0.02, "beak")
    A(Tube([(0, 1.455, -0.60), (0, 1.425, -0.78), (0, 1.390, -0.92)], [0.044, 0.026, 0.006], [(0.016, 0.022), (0.012, 0.014), (0.004, 0.004)], n=16), 0.010, "jaw")
    C(Tube([(0, 1.452, -0.66), (0, 1.443, -0.80), (0, 1.395, -0.97)], [0.09, 0.09, 0.09], [0.003, 0.0035, 0.004]), 0.003, "mouth")
    C(Tube([(0, 1.452, -0.67), (0, 1.443, -0.76)], [0.030, 0.022], [0.010, 0.007]), 0.004, "mouth")
    EYE, LOOK, EYE_R = np.array([0.060, 1.506, -0.640], F), unit(np.array([0.84, 0.06, -0.54], F)), 0.0225
    fld.eye(EYE, EYE_R, LOOK, up=(0.1, 1, 0.2), width=1.12, opening=0.70, lid=1.32, k=0.010)
    A(Tube([(0.08, 1.02, 0.14), (0.15, 0.92, 0.08), (0.165, 0.80, -0.02)], [0.075, 0.065, 0.034]), 0.03, "leg")
    A(Ball((0.165, 0.79, -0.03), (0.034, 0.036, 0.034)), 0.012, "leg")
    A(Tube([(0.165, 0.79, -0.02), (0.165, 0.60, 0.13), (0.16, 0.42, 0.26)], [0.032, 0.027, 0.024]), 0.012, "leg")
    A(Ball((0.16, 0.41, 0.262), (0.030, 0.032, 0.032)), 0.010, "leg")
    A(Tube([(0.16, 0.41, 0.26), (0.16, 0.22, 0.16), (0.16, 0.050, 0.07)], [0.024, 0.020, 0.024]), 0.010, "leg")
    for x, z in ((-0.085, -0.13), (0.005, -0.18), (0.095, -0.12), (0.0, 0.10)):
        A(Tube([(0.16, 0.040, 0.065), (0.16 + x * 0.6, 0.028, 0.065 + z * 0.6), (0.16 + x, 0.010, 0.065 + z)], [0.019, 0.014, 0.004]), 0.010, "toes")
    r3 = np.random.default_rng(4)
    for i in range(7):                                                                         # twigs wound around the body
        z0 = -0.24 + i * 0.12
        A(Tube([(0.02, 1.15, z0), (0.125, 1.09, z0 + 0.10), (0.135, 0.98, z0 + 0.16), (0.05, 0.90, z0 + 0.22)], [0.010, 0.014, 0.012, 0.006]), 0.008, "twig")
    ALL = ("skull", "jaw", "beak")
    m = fld.mesh()

v, n = m.v, m.normals()
near = lambda *names: np.min([fld.near(k, v) for k in names], 0)
S_ = 1.0 if FROG else 1.4
d_head = near(*ALL)
head = 1 - smooth(0.0, 0.05, d_head)
mouthd = near("mouth")
zlim = -0.28 if FROG else -0.655
inside = (1 - smooth(0.0, 0.006, mouthd)) * (v[:, 2] < zlim) * (v[:, 2] > (-0.56 if FROG else -0.90))
eyed = near("lid")
low, mid = fbm(v, 4.0, 3), fbm(v, 11.0, 4, offset=3.0)
if FROG:
    top = smooth(-0.1, 0.5, n[:, 1] + 0.3 * mid) * (1 - inside)
    flow = unit(np.stack([0 * low, 0 * low - 0.2, 0 * low + 1], 1).astype(F))
    idx = m.scatter(np.full(len(v), 0.024, F) + 0.016 * top, (eyed > 0.008) & (inside < 0.1), seed=5)
    hs, es, rs = m.stamp(idx, flow, np.full(len(v), 0.022, F) + 0.016 * top, lambda u, w, r: (0.42 * np.sqrt(np.clip(1 - (u * u + w * w) / (0.45 + 0.5 * r[1]), 0, 1)) * (0.4 + r[2]), np.clip(1 - (u * u + w * w), 0, 1)), reach=1.0)
    m.push(hs * (1 - inside) * (0.35 + 0.65 * top) + 0.008 * low - 0.0035 * smooth(0.74, 0.95, ridged(v, 24.0, 3)) * (1 - inside))
    moss = smooth(0.25, 0.75, n[:, 1] + 0.5 * mid) * smooth(0.16, 0.30, v[:, 1]) * (1 - inside) * smooth(0.0, 0.02, eyed) * (1 - 0.6 * head * (v[:, 2] < -0.42))
    wood = np.zeros(len(v), F)
else:
    tw = 1 - smooth(0.0, 0.012, near("twig"))
    legd = near("leg", "toes")
    lw = (1 - smooth(0.0, 0.05, legd)) * (v[:, 1] < 0.95)
    flow = unit(np.stack([0 * low, -lw, 1 - lw * 0.8], 1).astype(F))
    sq = v - flow * (np.einsum("ij,ij->i", v, flow) * 0.82)[:, None]
    g = smooth(0.62, 0.92, ridged(sq, 26.0, 3))
    m.push((-0.007 * g * (1 - 0.6 * head) - 0.003 * smooth(0.6, 0.9, ridged(sq, 60.0, 2)) + 0.010 * low + 0.004 * mid) * (1 - inside))
    moss = smooth(0.40, 0.85, n[:, 1] + 0.5 * mid) * (v[:, 1] > 0.6) * (1 - head) * (1 - inside)
    hs, es, rs, wood = 0 * low, 0 * low, 0 * low, 1 - head * 0.5
m.push(0.006 * moss)
v, n = m.v, m.normals()
cavity = np.clip(0.5 + m.cavity(6) * (150 if FROG else 130), 0, 1)
m.a.update(mouth=np.clip(inside, 0, 1), lids=1 - smooth(0, 0.007, eyed), cavity=cavity, dorsal=n[:, 1] * 0.5 + 0.5, moss=moss, headm=head, rnd=np.asarray(rs, F), beak=(1 - smooth(0.0, 0.01, near("beak")) if not FROG else 0 * low), wart=np.asarray(es, F))
hi = m.object("high")
N = Nodes("skin")
if FROG:
    c1, h1 = N.surface("Leather026", 0.11, (0.175, 0.185, 0.105), 0.2, 1.0)
    col = N.mix(c1, (0.36, 0.34, 0.235), N.mul(N.step(N.attr("dorsal"), 0.42, 0.10), 0.75))
    col = N.mix(col, (0.085, 0.080, 0.045), N.mul(N.step(N.noise(9, 4), 0.50, 0.62), 0.65))
    col = N.mix(col, (0.30, 0.17, 0.075), N.mul(N.step(N.attr("wart"), 0.55, 0.9), 0.30))
    rough0 = 0.46
else:
    c1, h1 = N.surface("bark_willow_02", 0.30, (0.225, 0.180, 0.135), 0.4, 1.0, warp=0.02)
    c2, h2 = N.surface("jolcham_oak_bark_01", 0.32, None, warp=0.02)
    col = N.mix(c1, c2, N.step(N.noise(5, 3), 0.5, 0.62))
    col = N.mix(col, (0.40, 0.365, 0.30), N.mul(N.step(N.noise(8, 5, offset=4.0), 0.56, 0.68), 0.5))
    col = N.mix(col, (0.42, 0.36, 0.265), N.mul(N.attr("beak"), 0.75))
    rough0 = 0.80
col = N.mix(col, (0.030, 0.026, 0.018), N.mul(N.step(N.attr("cavity"), 0.56, 0.95), 0.8))
col = N.mix(col, (0.40, 0.375, 0.27), N.mul(N.step(N.attr("cavity"), 0.42, 0.08), 0.25))
g1, gh1 = N.surface("Moss001", 0.26, (0.135, 0.155, 0.045), 0.45, 1.1)
g2, gh2 = N.surface("Moss003", 0.22, (0.085, 0.115, 0.034), 0.35, 0.8)
mm = N.step(N.add(N.attr("moss"), N.mul(N.sub(gh1, h1), 0.35)), 0.38, 0.62)
col = N.mix(col, N.mix(g1, g2, N.step(N.noise(5, 4, offset=1.0), 0.42, 0.6)), mm)
col = N.mix(col, N.mix((0.16, 0.06, 0.055), (0.32, 0.16, 0.14), N.noise(20, 3)), N.attr("mouth"))
col = N.mix(col, (0.035, 0.030, 0.022), N.mul(N.attr("lids"), 0.75))
rough = N.mixf(N.mixf(rough0, 0.45, N.attr("beak")), 0.94, mm)
hi.data.materials.append(N.finish(col, N.mixf(h1, gh1, mm), N.mixf(rough, 0.42, N.attr("mouth")), 0.0, bump=0.004))

c_ = np.array([0, 0.36, -0.05]) if FROG else np.array([0, 0.95, -0.1])
D = 1.0 if FROG else 2.0
views = {"side": (c_ + (-1.6 * D, 0.1, 0), c_, 45), "q": (c_ + (-0.95 * D, 0.30 * D, -1.25 * D), c_, 45), "head": ((np.array([0, 0.40, -0.40]) if FROG else np.array([0, 1.45, -0.72])) + (-0.42, 0.08, -0.52), (0, 0.40, -0.38) if FROG else (0, 1.45, -0.72), 45),
         "back": (c_ + (0.95 * D, 0.5 * D, 1.2 * D), c_, 45)}
if PREVIEW:
    eye_ball(EYE, EYE_R, (0.45, 0.25, 0.03))
    preview(NAME, args[-1], views, args[args.index("preview") + 1])

rig = Rig()
seg = {}
if FROG:
    rig.add("pelvis", (0, 0.32, 0.30))
    rig.add("spine", (0, 0.39, 0.12), "pelvis")
    rig.add("chest", (0, 0.42, -0.06), "spine")
    rig.add("head", (0, 0.42, -0.25), "chest", tail=(0, 0.38, -0.56))
    rig.add("jaw", (0, 0.37, -0.27), "head", tail=(0, 0.33, -0.52))
    JF = [(0.14, 0.35, -0.14), (0.243, 0.188, -0.12), (0.250, 0.055, -0.21), (0.250, 0.030, -0.235)]
    JH = [(0.12, 0.32, 0.24), (0.298, 0.345, -0.02), (0.30, 0.092, 0.295), (0.31, 0.030, 0.05)]
    seg = {"pelvis": [((0, 0.27, 0.42), (0, 0.33, 0.27), 0.08, 0.14)], "spine": [((0, 0.36, 0.20), (0, 0.41, 0.04), 0.16, 0.18)], "chest": [((0, 0.42, -0.02), (0, 0.42, -0.18), 0.18, 0.17)],
           "head": [((0, 0.43, -0.28), (0, 0.38, -0.52), 0.15, 0.08)]}
    legs = (("f", JF, "chest", (0.052, 0.036, 0.022, 0.05)), ("h", JH, "pelvis", (0.080, 0.048, 0.027, 0.06)))
    seams = (0.365, -0.27, [0.27, 0.42, 0.58], [0.365, 0.352, 0.350])
else:
    rig.add("pelvis", (0, 1.00, 0.24))
    rig.add("chest", (0, 1.03, -0.08), "pelvis")
    rig.add("neck1", (0, 1.10, -0.30), "chest")
    rig.add("neck2", (0, 1.28, -0.44), "neck1")
    rig.add("head", (0, 1.45, -0.55), "neck2", tail=(0, 1.40, -1.0))
    rig.add("jaw", (0, 1.453, -0.62), "head", tail=(0, 1.4, -0.9))
    rig.add("tail1", (0, 1.00, 0.46), "pelvis", tail=(0, 0.98, 0.66))
    JH = [(0.10, 1.00, 0.12), (0.165, 0.79, -0.025), (0.16, 0.41, 0.262), (0.16, 0.045, 0.068)]
    seg = {"pelvis": [((0, 1.0, 0.40), (0, 1.02, 0.10), 0.10, 0.15)], "chest": [((0, 1.03, 0.02), (0, 1.05, -0.24), 0.15, 0.11)], "neck1": [((0, 1.12, -0.33), (0, 1.24, -0.42), 0.075, 0.054)],
           "neck2": [((0, 1.30, -0.45), (0, 1.42, -0.53), 0.05, 0.05)], "head": [((0, 1.48, -0.60), (0, 1.38, -1.0), 0.075, 0.02)], "tail1": [((0, 1.0, 0.48), (0, 0.98, 0.62), 0.07, 0.03)]}
    legs = (("h", JH, "pelvis", (0.066, 0.030, 0.023, 0.05)),)
    seams = (1.452, -0.64, [0.66, 0.80, 0.97], [1.452, 1.443, 1.395])
for tag, J, par, R_ in legs:
    rig.side(tag + "_up", J[0], par)
    rig.side(tag + "_lo", J[1], tag + "_up")
    rig.side(tag + "_ft", J[2], tag + "_lo")
    rig.side(tag + "_to", J[3], tag + "_ft", tail=np.array(J[3]) + (0, 0, -0.1))
    for q, k in (("l", -1), ("r", 1)):
        X = np.array([k, 1, 1], F)
        P = [np.array(p, F) for p in J]
        lerp = lambda i, t: tuple((P[i] + (P[i + 1] - P[i]) * t) * X)
        seg[f"{tag}_up_{q}"] = [(lerp(0, 0.35), lerp(0, 0.95), R_[0], R_[1] * 1.1)]
        seg[f"{tag}_lo_{q}"] = [(lerp(1, 0.08), lerp(1, 0.95), R_[1], R_[2] * 1.1)]
        seg[f"{tag}_ft_{q}"] = [(lerp(2, 0.05), lerp(2, 0.95), R_[2], R_[2])]
        seg[f"{tag}_to_{q}"] = [(tuple((P[3] + (0, -0.01, -0.03)) * X), tuple((P[3] + (0, -0.015, -0.10)) * X), R_[3], R_[3])]


def label(c):
    s = (c[:, 0] > 0).astype(int)
    top_ = c[:, 1] > (0.36 if FROG else 1.02)
    out = s + 2 * top_
    ax_ = np.abs(c[:, 0])
    ld = np.min([fld.near(k, c) for k in (("arm", "leg", "toes") if FROG else ("leg", "toes"))], 0)
    l = (ld < 0.02) & (ax_ > (0.19 if FROG else 0.115)) if FROG else (ld < 0.02) & (c[:, 1] < 0.90)
    out[l] = (4 + 2 * s + (ax_ < (0.29 if FROG else 0.163)) + 8 * (c[:, 2] > (-0.10 if FROG else 5)))[l]
    hd_ = (np.min([fld.near(k, c) for k in ALL], 0) < 0.012) & (c[:, 2] < (-0.27 if FROG else -0.52))
    out[hd_] = 20 + s[hd_]
    sl = np.interp(-c[:, 2], seams[2], seams[3])
    jw = hd_ & (c[:, 1] < sl) & (c[:, 2] < seams[1])
    out[jw] = 22 + s[jw]
    out[fld.near("mouth", c) < 0.003] = 24
    if not FROG:
        nk = (~hd_) & (c[:, 2] < -0.28)
        out[nk] = 26 + s[nk]
    return out


def fix(lm, W):
    lv = lm.v
    sl = np.interp(-lv[:, 2], seams[2], seams[3])
    j = smooth(seams[1], seams[1] - 0.05, lv[:, 2]) * smooth(0.005, -0.005, lv[:, 1] - sl)
    fr = lv[:, 2] < seams[1] - 0.05
    j = lm.relax(j, 1)
    j[fr & (lv[:, 1] < sl)] = 1
    j[fr & (lv[:, 1] >= sl)] = 0
    W = W * (1 - j)[:, None]
    W[:, rig.i["jaw"]] += j
    return W


a = m.a
ob, lm, W, arm = assemble(NAME, m, hi, N, 9000, np.clip(head * 0.8 + 0.2, 0, 1), label, lambda c: 1.0 + 0.6 * (1 - smooth(0.0, 0.05, np.min([fld.near(k, c) for k in ALL], 0))), rig, seg, 0.014, 5, size=1024,
                          extrude=0.008, ray=0.022, fix=fix, vertex=lambda s: np.stack([a["moss"][s], a["mouth"][s], 0 * a["moss"][s], 0 * a["moss"][s]], 1), ao_dist=0.3)
obs = [ob]
plants = []
hair = Hair(m, lm, W)
mv, hn = m.v, hair.n
FUR, MOSS = (0, 1, 2, 3), (4, 5, 6, 7)
if FROG:
    t_ = (a["moss"] > 0.6) & (hn[:, 1] > 0.5)
    plants = grow([("star_a", m.scatter(0.085, t_, seed=3), 0.32, 0.5, 0.5), ("sorrel_a", m.scatter(0.10, t_, seed=4), 0.32, 0.5, 0.4), ("herb_a", m.scatter(0.16, t_, seed=5), 0.22, 0.32, 0.6)], m, lm, W, rig, sink=0.01)
    hair.add((hn[:, 1] < 0.1) & (mv[:, 1] > 0.18) & (mv[:, 1] < 0.42) & (a["mouth"] < 0.1) & (eyed > 0.02) & (mv[:, 2] > -0.30), 0.055, 0.12, 0.035, 0.3, 0.9, (0, -1, 0.4), 11, MOSS)
else:
    body_ = (mv[:, 1] > 0.92) & (mv[:, 2] > -0.30) & (hn[:, 1] > -0.5)
    hair.add(body_, 0.052, 0.26, 0.060, 0.35, 0.35, (0, -0.25, 1), 11, FUR)
    hair.add(body_ & (mv[:, 2] > 0.35), 0.030, 0.46, 0.070, 0.35, 0.15, (0, 0.05, 1), 12, FUR)
    hair.add((mv[:, 2] < -0.30) & (mv[:, 2] > -0.56) & (mv[:, 1] < 1.45), 0.038, 0.13, 0.035, 0.45, 0.4, (0, -0.9, 0.45), 13, FUR)
    hair.add((mv[:, 2] < -0.50) & (mv[:, 2] > -0.62) & (hn[:, 1] > 0.5) & (mv[:, 1] > 1.5), 0.022, 0.24, 0.035, 0.9, 0.2, (0, 0.6, 1), 14, FUR)
    hair.add((a["moss"] > 0.4) & body_, 0.10, 0.20, 0.05, 0.2, 0.9, (0, -0.8, 0.3), 15, MOSS)
obs.append(hair.object("hair", rig, arm))
LEG = lambda t, f: [{"bones": [f"{t}_up_{q}", f"{t}_lo_{q}", f"{t}_ft_{q}", f"{t}_to_{q}"], "front": f, "side": k} for q, k in (("l", -1), ("r", 1))]
if FROG:
    info = {"legs": LEG("f", True) + LEG("h", False), "spine": ["pelvis", "spine", "chest"], "neck": ["head"], "tail": [], "mouth": (0, 0.35, -0.56), "height": 0.6, "length": 1.05, "jaw_open": 0.7,
            "hits": [hit("head", "head", (0, 0.42, -0.40), 0.18), hit("body", "chest", (0, 0.40, -0.08), 0.23), hit("body", "pelvis", (0, 0.32, 0.24), 0.21)], "circles": [{"bone": "chest", "at": (0, 0, 0.0), "r": 0.28}],
            "carve": [{"id": "body", "at": (0, 0.3, 0), "bone": "chest"}]}
else:
    info = {"legs": LEG("h", False), "spine": ["pelvis", "chest"], "neck": ["neck1", "neck2", "head"], "tail": ["tail1"], "mouth": (0, 1.42, -0.95), "height": 1.55, "length": 1.8, "jaw_open": 0.5,
            "hits": [hit("head", "head", (0, 1.48, -0.66), 0.17), hit("body", "neck2", (0, 1.25, -0.42), 0.13), hit("body", "chest", (0, 1.03, -0.08), 0.22), hit("body", "pelvis", (0, 1.0, 0.28), 0.20)], "circles": [{"bone": "chest", "at": (0, 0, 0.0), "r": 0.26}],
            "carve": [{"id": "body", "at": (0, 0.9, 0), "bone": "chest"}]}
info.update({"name": NAME, "bones": rig_info(rig), "jaw": "jaw", "eyes": [{"at": EYE * (k, 1, 1), "r": EYE_R, "look": LOOK * (k, 1, 1), "bone": "head"} for k in (-1, 1)], "plants": plants})
export(NAME, obs, arm, info)
