"""Couronne-Ronce : vieux cerf d'écorce aux bois fleuris.

Charpente de grand cervidé (garrot à 3,6 m) prise dans l'écorce : racines qui courent le long des membres, cage de
branches ouverte sur un cœur d'ambre, crinière de lichen, ramure de bois vivant de quatre mètres d'envergure.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beast_kit import *

NAME = "couronne"
args = argv()
PREVIEW = "preview" in args
H = 0.021 if PREVIEW else 0.0125

reset()
fld = Field((-1.25, -0.03, -3.75), (1.25, 5.55, 2.75), H)
A, C = fld.add, fld.cut

# ---------------------------------------------------------------- trunk and neck
A(Tube([(0, 3.02, 2.12), (0, 3.12, 1.70), (0, 3.12, 1.00), (0, 3.04, 0.20), (0, 2.98, -0.60), (0, 3.10, -1.15), (0, 3.42, -1.55), (0, 3.85, -1.88), (0, 4.28, -2.12), (0, 4.62, -2.30)],
       [0.18, 0.46, 0.50, 0.58, 0.60, 0.50, 0.40, 0.345, 0.31, 0.285],
       [(0.22, 0.24), (0.44, 0.46), (0.42, 0.46), (0.50, 0.66), (0.62, 0.80), (0.56, 0.74), (0.46, 0.54), (0.38, 0.42), (0.35, 0.38), (0.32, 0.31)], n=60), 0, "torso")
A(Ball((0, 3.62, -0.62), (0.20, 0.30, 0.62)), 0.22, "torso")                                                             # withers
A(Ball((0, 2.40, -1.02), (0.30, 0.44, 0.46), axis=(0, 0.3, -1)), 0.18, "torso")                                          # breast
A(Ball((0.22, 3.36, 1.42), (0.30, 0.22, 0.50)), 0.16, "torso")                                                           # croup
A(Tube([(0, 3.18, 2.10), (0, 3.02, 2.34), (0, 2.76, 2.42)], [0.10, 0.10, 0.03], [0.055, 0.05, 0.02], up=(0, 0.6, 1)), 0.06, "tail")

# ---------------------------------------------------------------- forelimb
A(Tube([(0.28, 3.72, -0.52), (0.44, 3.35, -0.84), (0.50, 2.92, -1.14)], [0.09, 0.16, 0.19], [0.24, 0.32, 0.24], up=(0, 0.4, 1)), 0.08, "arm")
A(Tube([(0.48, 3.10, -0.42), (0.55, 2.62, -0.48), (0.52, 2.22, -0.66)], [0.16, 0.20, 0.11]), 0.06, "arm")
A(Tube([(0.50, 2.88, -1.18), (0.54, 2.52, -1.00), (0.52, 2.20, -0.76)], [0.20, 0.18, 0.12]), 0.06, "arm")
A(Tube([(0.52, 2.26, -0.68), (0.53, 1.92, -0.76), (0.51, 1.50, -0.86), (0.50, 1.20, -0.90)], [0.145, 0.140, 0.092, 0.092]), 0.05, "forearm")
A(Ball((0.50, 1.18, -0.915), (0.100, 0.115, 0.105)), 0.04, "forearm")                                                     # knee
A(Tube([(0.50, 1.10, -0.90), (0.50, 0.72, -0.90), (0.50, 0.42, -0.90)], [0.074, 0.062, 0.072], [0.082, 0.072, 0.082], up=(0, 0, 1)), 0.03, "cannon")
A(Ball((0.50, 0.38, -0.89), (0.086, 0.088, 0.096)), 0.03, "cannon")                                                       # fetlock
A(Tube([(0.50, 0.36, -0.90), (0.50, 0.22, -0.97)], [0.074, 0.080]), 0.03, "cannon")

# ---------------------------------------------------------------- hind limb
A(Tube([(0.24, 3.38, 1.42), (0.42, 2.98, 1.26), (0.53, 2.44, 0.92)], [0.20, 0.25, 0.16], [0.34, 0.44, 0.24], up=(0, 0.3, 1)), 0.08, "thigh")
A(Tube([(0.34, 3.10, 1.86), (0.48, 2.66, 1.72), (0.52, 2.18, 1.36)], [0.17, 0.19, 0.09]), 0.06, "thigh")
A(Ball((0.55, 2.32, 0.84), (0.115, 0.135, 0.115)), 0.06, "thigh")
A(Tube([(0.54, 2.32, 0.94), (0.53, 1.94, 1.28), (0.50, 1.52, 1.66)], [0.150, 0.130, 0.070]), 0.05, "shank")
A(Tube([(0.53, 2.02, 1.46), (0.51, 1.72, 1.68), (0.49, 1.50, 1.82)], [0.078, 0.046, 0.050]), 0.04, "shank")               # tendon
A(Ball((0.50, 1.48, 1.75), (0.082, 0.105, 0.110)), 0.04, "shank")                                                         # hock
A(Tube([(0.50, 1.44, 1.73), (0.50, 0.90, 1.62), (0.50, 0.42, 1.54)], [0.074, 0.062, 0.072], [0.086, 0.074, 0.082], up=(0, 0, 1)), 0.03, "cannon")
A(Ball((0.50, 0.38, 1.54), (0.086, 0.088, 0.096)), 0.03, "cannon")
A(Tube([(0.50, 0.36, 1.53), (0.50, 0.22, 1.46)], [0.074, 0.080]), 0.03, "cannon")
# cloven hooves and dewclaws
for z0 in (-0.97, 1.46):
    for x, a in ((0.452, -0.03), (0.548, 0.03)):
        A(Tube([(x, 0.24, z0 + 0.02), (x + a * 0.6, 0.12, z0 - 0.05), (x + a, 0.03, z0 - 0.13)], [0.050, 0.062, 0.058], [0.075, 0.095, 0.080], up=(0, 0.3, 1)), 0.008, "hoof")
    for x in (0.462, 0.538):
        A(Tube([(x, 0.30, z0 + 0.12), (x, 0.22, z0 + 0.15)], [0.026, 0.016]), 0.010, "hoof")

# ---------------------------------------------------------------- head: long deer skull under a mask of bark
HD = np.array([0, 4.72, -2.42], F)
HS = np.array([1.36, 1.36, 1.14], F)                                   # the head was modelled at doe size: a stag needs more


def T(p):
    return HD + (np.asarray(p, F) - HD) * HS


def Ti(p):
    return HD + (np.asarray(p, F) - HD) / HS


def HT(pts, rx, ry=None, **k):
    f = lambda q: tuple(i * 1.36 for i in q) if isinstance(q, tuple) else q * 1.36
    return Tube([T(p) for p in pts], [f(q) for q in rx], [f(q) for q in ry] if ry else None, **k)


def HB(c, r, **k):
    return Ball(T(c), np.array(r) * HS, **k)


A(HB((0, 4.76, -2.46), (0.235, 0.215, 0.30)), 0.12, "skull")
A(HT([(0, 4.74, -2.60), (0, 4.62, -2.88), (0, 4.46, -3.14), (0, 4.31, -3.36), (0, 4.255, -3.46)], [0.185, 0.142, 0.108, 0.100, 0.082], [(0.150, 0.170), (0.122, 0.130), (0.098, 0.100), (0.090, 0.086), (0.070, 0.066)], n=30, p=2.3), 0.07, "skull")
A(HT([(0, 4.93, -2.60), (0, 4.76, -2.90), (0, 4.57, -3.16), (0, 4.41, -3.36)], [0.070, 0.052, 0.045, 0.036]), 0.045, "nasal")
A(HT([(0.07, 4.915, -2.66), (0.170, 4.925, -2.62), (0.235, 4.88, -2.50), (0.235, 4.82, -2.36)], [0.032, 0.048, 0.046, 0.030]), 0.030, "brow")
A(HT([(0.125, 4.58, -2.92), (0.185, 4.64, -2.72), (0.225, 4.70, -2.50)], [0.026, 0.040, 0.044]), 0.035, "cheek")
A(HB((0.155, 4.56, -2.48), (0.090, 0.165, 0.165)), 0.05, "masseter")
A(HT([(0, 4.56, -2.36), (0, 4.42, -2.66), (0, 4.285, -2.98), (0, 4.185, -3.26), (0, 4.165, -3.37)], [0.140, 0.122, 0.085, 0.072, 0.050], [(0.07, 0.09), (0.058, 0.082), (0.048, 0.064), (0.042, 0.054), (0.032, 0.040)], n=26), 0.025, "jaw")
C(HT([(0, 4.435, -2.86), (0, 4.340, -3.06), (0, 4.240, -3.28), (0, 4.185, -3.44), (0, 4.10, -3.7)], [0.150, 0.170, 0.170, 0.170, 0.170], [0.006, 0.009, 0.010, 0.011, 0.016]), 0.008, "mouth")
C(HT([(0, 4.40, -2.92), (0, 4.31, -3.10), (0, 4.235, -3.28)], [0.070, 0.062, 0.040], [0.026, 0.032, 0.020]), 0.014, "mouth")
A(HB((0, 4.335, -3.475), (0.078, 0.052, 0.040)), 0.018, "nose")
C(HB((0.048, 4.325, -3.51), (0.020, 0.026, 0.045), axis=(-0.6, 0.1, 1)), 0.010, "nostril")
EYE = T((0.176, 4.768, -2.700))
LOOK = unit(np.array([0.86, 0.05, -0.50], F))
EYE_R = 0.078
fld.eye(EYE, EYE_R, LOOK, up=(0.15, 1, 0.45), width=1.10, opening=0.50, lid=1.40, k=0.030)
A(Tube([EYE + (-0.01, -0.05, -0.085), EYE + (-0.03, -0.14, -0.19)], [0.018, 0.010]), 0.016, "lid")
A(HT([(0.17, 4.88, -2.30), (0.34, 4.97, -2.22), (0.52, 5.00, -2.10), (0.67, 4.98, -1.96)], [0.060, 0.125, 0.115, 0.015], [0.050, 0.030, 0.020, 0.010], up=(-0.2, 0.55, -0.8)), 0.035, "ear")
C(HT([(0.24, 4.93, -2.30), (0.37, 4.985, -2.245), (0.52, 5.012, -2.135), (0.61, 5.005, -2.06)], [0.045, 0.088, 0.078, 0.020], [0.030, 0.026, 0.020, 0.010], up=(-0.2, 0.55, -0.8)), 0.012, "earhole")
A(HB((0.105, 4.945, -2.40), (0.085, 0.080, 0.085)), 0.045, "burr")                                                      # antler pedicle

# ---------------------------------------------------------------- hollow chest: the bark opens on the heart
C(Ball((0.50, 2.74, -0.02), (0.30, 0.34, 0.36)), 0.05, "hollow")
C(Ball((0.0, 2.80, -0.05), (0.42, 0.34, 0.38)), 0.04, "hollow")

# ---------------------------------------------------------------- roots: vines of wood wound around the body
rng = np.random.default_rng(3)


def root(pts, r, k=0.018, name="root"):
    p = np.array(pts, F)
    A(Tube(p, r, n=max(16, 9 * len(pts))), k, name)


for i, z in enumerate((-0.30, -0.10, 0.09, 0.27)):                                                # ribs over the hollow
    w = rng.normal(0, 0.03, 6)
    root([(0.46, 3.26, z + 0.10), (0.585 + w[0] * 0.3, 3.02, z + 0.04 + w[1]), (0.600, 2.74, z + w[2]), (0.500, 2.46, z - 0.04 + w[3]), (0.28, 2.28, z - 0.10)], [0.045, 0.048, 0.038 + 0.008 * (i % 2), 0.040, 0.040], 0.014, "rib")
root([(0.10, 3.62, 1.35), (0.40, 3.46, 0.80), (0.58, 3.24, 0.25), (0.60, 3.18, -0.35), (0.56, 3.05, -0.95), (0.40, 2.85, -1.40)], [0.05, 0.075, 0.065, 0.075, 0.070, 0.045], 0.03)
root([(0.30, 3.70, -0.30), (0.52, 3.48, -0.72), (0.62, 3.02, -1.02), (0.64, 2.56, -0.86), (0.60, 2.16, -0.78), (0.58, 1.72, -0.90), (0.56, 1.32, -0.98), (0.52, 0.86, -0.97)], [0.04, 0.070, 0.075, 0.062, 0.052, 0.042, 0.034, 0.016], 0.022)
root([(0.36, 2.52, -1.10), (0.42, 2.20, -0.86), (0.42, 1.80, -0.74), (0.45, 1.44, -0.78), (0.43, 1.05, -0.86), (0.45, 0.62, -0.90)], [0.045, 0.050, 0.042, 0.034, 0.026, 0.012], 0.020)
root([(0.26, 3.58, 1.10), (0.50, 3.28, 1.10), (0.66, 2.80, 1.16), (0.66, 2.36, 0.98), (0.62, 1.98, 1.18), (0.58, 1.62, 1.60), (0.57, 1.20, 1.74), (0.55, 0.72, 1.62)], [0.04, 0.070, 0.074, 0.060, 0.050, 0.040, 0.030, 0.014], 0.022)
root([(0.40, 2.62, 1.86), (0.44, 2.20, 1.62), (0.43, 1.82, 1.56), (0.44, 1.40, 1.76), (0.45, 0.95, 1.68), (0.46, 0.60, 1.60)], [0.04, 0.046, 0.036, 0.030, 0.022, 0.010], 0.018)
root([(0.12, 3.66, -0.95), (0.36, 3.62, -1.38), (0.38, 3.90, -1.80), (0.30, 4.26, -2.02), (0.36, 4.62, -2.24), (0.26, 4.95, -2.38)], [0.05, 0.062, 0.050, 0.046, 0.040, 0.050], 0.022)
root([(0.34, 2.70, -1.42), (0.42, 3.10, -1.58), (0.30, 3.62, -1.98), (0.30, 4.06, -2.28), (0.22, 4.40, -2.42)], [0.045, 0.055, 0.045, 0.038, 0.025], 0.020)
root([(0.02, 2.16, -1.10), (0.24, 2.28, -0.60), (0.30, 2.24, 0.10), (0.26, 2.44, 0.70), (0.38, 2.66, 1.06)], [0.05, 0.055, 0.050, 0.050, 0.035], 0.022)
root([T((0.09, 5.00, -2.44)), T((0.12, 4.92, -2.70)), T((0.06, 4.74, -2.94)), T((0.075, 4.55, -3.16))], [0.040, 0.034, 0.024, 0.008], 0.014)

m = fld.mesh()
m.refine(np.min([fld.near(k, m.v) for k in ("skull", "jaw", "brow", "nose", "nasal")], 0) < 0.06)

# ---------------------------------------------------------------- masks and relief
v, n = m.v, m.normals()
near = lambda *names: np.min([fld.near(k, v) for k in names], 0)
ax = np.abs(v[:, 0])
d_head = near("skull", "jaw", "cheek", "brow", "nose")
head = 1 - smooth(0.0, 0.18, d_head)
hoof = 1 - smooth(0.002, 0.012, near("hoof"))
mouthd = near("mouth")
vh = Ti(v)
inside = (1 - smooth(0.0, 0.018, mouthd)) * (vh[:, 2] < -2.84) * (vh[:, 2] > -3.46)
rootd = near("root", "rib")
rootm = 1 - smooth(0.004, 0.022, rootd)
hollow = (1 - smooth(-0.02, 0.05, near("hollow"))) * (ax < 0.60) * (1 - rootm)
eyed, earm = near("lid"), 1 - smooth(0.0, 0.02, near("ear"))
nosem = 1 - smooth(0.0, 0.02, near("nose"))
face = head * smooth(-2.70, -3.05, vh[:, 2])
low, mid = fbm(v, 0.7, 3), fbm(v, 2.4, 4, offset=4.0)
# flow along the limbs, the spine and the neck
sp_t = Tube([(0, 4.2, -3.5), (0, 4.75, -2.5), (0, 3.9, -1.9), (0, 3.1, -1.1), (0, 3.0, 0.2), (0, 3.1, 1.6), (0, 2.8, 2.4)], [0.1] * 7, n=60)
_, tt = sp_t.param(v)
flow = sp_t.tangent(tt)
limbd = near("arm", "forearm", "cannon", "thigh", "shank", "hoof")
lw = smooth(3.4, 2.7, v[:, 1]) * (1 - smooth(0.02, 0.14, limbd))
flow = unit(m.relax(unit(flow * (1 - lw[:, None]) + np.array([0, -1.0, 0.12], F) * lw[:, None]), 8))
side = np.cross(n, flow)
# bark everywhere but the muzzle, lids, inner thighs: long plates split along the grain
bridge = (1 - smooth(0.0, 0.05, near("nasal"))) * smooth(-3.30, -3.15, vh[:, 2]) + smooth(0.10, 0.45, fbm(v, 2.6, 3, offset=31.0))
soft = np.clip(np.maximum.reduce([face * 0.9 * (1 - np.clip(bridge, 0, 1)), 1 - smooth(0.0, 0.03, eyed), inside, hoof, earm * 0.85, nosem]), 0, 1)
bark = 1 - soft
along = np.einsum("ij,ij->i", v, flow)
warp = v + 0.16 * np.stack([fbm(v, 1.4, 3, offset=k) for k in (1.0, 6.0, 12.0)], 1)
sq = warp - flow * (np.einsum("ij,ij->i", warp, flow) * 0.84)[:, None]              # stretched four times along the grain
r1 = ridged(sq, 3.6, 3)
r2 = ridged(sq, 8.5, 3, offset=7.0)
thin = 1 - 0.55 * (1 - smooth(0.05, 0.14, near("cannon", "forearm") + 0.05))
groove = smooth(0.70, 0.93, r1)
fine = smooth(0.70, 0.95, r2)
m.push(0.030 * low * (1 - soft) * (1 - rootm))
m.push(bark * (1 - hollow) * thin * (-0.042 * groove * (1 - rootm * 0.7) - 0.016 * fine + 0.012 * mid) * (1 - 0.5 * head))
size = (0.130 + 0.085 * smooth(2.0, 3.2, v[:, 1])) * (1 - 0.50 * head)
pm = bark * (1 - rootm) * (1 - hollow) * smooth(-0.25, 0.15, fbm(v, 1.5, 3, offset=2.0)) * smooth(1.2, 1.9, v[:, 1])
idx = m.scatter(size * 0.92, pm > 0.45, seed=8)
log("plaques", len(idx))


def slab(u, w, r):
    """Curling flake of bark, longer than wide, torn at both ends."""
    q = np.maximum(np.abs(w) / (0.30 + 0.10 * r[0] + 0.06 * np.sin(u * 7 + r[1] * 6)), np.abs(u) / (0.86 + 0.08 * np.sin(w * 11 + r[2] * 6)))
    return (1 - smooth(0.84, 1.0, q)) * (0.12 + 0.08 * u + 0.07 * w * w * 3 + 0.05 * r[3]), 1 - smooth(0.75, 1.0, q)


hs, es, rs = m.stamp(idx, flow, size, slab, reach=1.0)
m.push(hs * np.clip(pm * 1.5, 0, 1))
# wood grain on the roots, wrinkles on the muzzle
v = m.v
m.push(-0.007 * rootm * smooth(0.55, 0.9, ridged(sq, 16.0, 2)) + -0.0035 * soft * (1 - inside) * (1 - hoof) * smooth(0.75, 0.96, ridged(v, 15.0, 3)))
n = m.normals()
moss = smooth(0.30, 0.80, n[:, 1] + 0.45 * fbm(v, 1.7, 4, offset=8.0) + 0.20 * low) * smooth(1.6, 2.8, v[:, 1] + 0.5 * mid) * (1 - face) * (1 - inside) * (1 - hollow) * (1 - earm * 0.8)
moss = np.maximum(moss, 0.75 * smooth(0.22, 0.6, fbm(v, 1.2, 4, offset=15.0) + 0.30 * n[:, 2] + 0.15) * smooth(1.0, 0.45, near("cannon", "forearm", "shank") * 4) * smooth(0.35, 0.9, v[:, 1]))
moss = np.clip(m.relax(moss, 3), 0, 1) * (1 - hoof) * smooth(0.13, 0.30, eyed) * (1 - 0.75 * smooth(-2.35, -2.65, v[:, 2]) * head)      # the brow stays bare: the gaze must read
c1, _, cid = cells(v, 4.6)
m.push(moss * (0.014 + 0.050 * np.clip(1 - c1 * 1.05, 0, 1) * (0.5 + 0.6 * cid)))
cavity = np.clip(0.5 + m.cavity(9) * 52, 0, 1)
v, n = m.v, m.normals()
m.a.update(moss=moss, hoof=hoof, mouth=np.clip(inside, 0, 1), soft=soft, plate=es * np.clip(pm * 1.5, 0, 1), rnd=rs, cavity=cavity, dorsal=n[:, 1] * 0.5 + 0.5, root=rootm, hollow=np.clip(hollow, 0, 1),
           lids=1 - smooth(0.0, 0.016, eyed), nose=nosem, ear=earm, height=v[:, 1], face=face)
hi = m.object("high")

# ---------------------------------------------------------------- material
N = Nodes("skin")
leg = N.step(N.attr("height"), 3.4, 2.4)
b1, h1 = N.surface("bark_willow_02", 1.05, (0.175, 0.140, 0.108), 0.35, 1.1, rot=(90, 0, 0), warp=0.10)
b2, h2 = N.surface("bark_willow_02", 0.80, (0.160, 0.128, 0.100), 0.35, 1.1, warp=0.06)
ok, oh = N.surface("jolcham_oak_bark_01", 1.10, None, warp=0.06)
rt, rh = N.surface("chinese_cedar_bark", 0.60, (0.120, 0.085, 0.060), 0.35, 1.0, warp=0.05)
ms1, mh1 = N.surface("Moss001", 0.60, (0.140, 0.150, 0.048), 0.45, 1.1)
ms2, mh2 = N.surface("Moss003", 0.50, (0.080, 0.105, 0.032), 0.35, 0.8)
hd, hh = N.surface("Leather026", 0.30, (0.150, 0.118, 0.092), 0.1, 1.0)
col = N.mix(b1, b2, leg)
hgt = N.mixf(h1, h2, leg)
pl = N.attr("plate")
col = N.mix(col, N.mix(ok, (0.40, 0.37, 0.31), 0.12), N.mul(N.step(N.add(N.mul(N.attr("rnd"), 0.6), N.noise(1.1, 3, offset=4.0)), 0.62, 0.86), 0.85))
hgt = N.mixf(hgt, oh, N.mul(pl, 0.5))
col = N.mix(col, rt, N.mul(N.attr("root"), 0.88))
hgt = N.mixf(hgt, rh, N.attr("root"))
col = N.mix(col, (0.030, 0.023, 0.018), N.mul(N.step(N.attr("cavity"), 0.55, 0.92), 0.82))
col = N.mix(col, (0.36, 0.315, 0.255), N.mul(N.step(N.attr("cavity"), 0.44, 0.10), 0.35))
lich = N.mul(N.step(N.noise(3.4, 6, offset=5.0), 0.55, 0.66), N.step(N.attr("dorsal"), 0.30, 0.62))
col = N.mix(col, (0.36, 0.385, 0.315), N.mul(lich, 0.62))
# muzzle, lids, ears: grey-brown hide
sf = N.attr("soft")
fur = N.mix(hd, (0.24, 0.195, 0.150), N.mul(N.step(N.noise(4, 5), 0.42, 0.66), 0.55))
col = N.mix(col, fur, N.mul(sf, 0.92))
hgt = N.mixf(hgt, N.mul(hh, 0.6), sf)
col = N.mix(col, (0.035, 0.029, 0.027), N.mul(N.attr("nose"), 0.88))
col = N.mix(col, (0.040, 0.032, 0.028), N.mul(N.attr("lids"), 0.8))
mm = N.step(N.add(N.attr("moss"), N.mul(N.sub(mh1, hgt), 0.35)), 0.36, 0.60)
mc = N.mix(ms1, ms2, N.step(N.noise(1.6, 4, offset=1.0), 0.42, 0.6))
mc = N.mix(mc, (0.30, 0.285, 0.110), N.mul(N.step(N.noise(2.8, 5, offset=6.0), 0.55, 0.72), 0.5))
mc = N.mix(mc, (0.028, 0.033, 0.013), N.mul(N.step(N.attr("cavity"), 0.52, 0.9), 0.65))
col = N.mix(col, mc, mm)
hgt = N.mixf(hgt, N.add(N.mul(mh1, 1.0), 0.2), mm)
hw = N.attr("hollow")
col = N.mix(col, N.mix((0.16, 0.075, 0.030), (0.045, 0.024, 0.014), N.noise(8, 5)), hw)
col = N.mix(col, (0.045, 0.037, 0.031), N.mul(N.attr("hoof"), 0.92))
mt = N.attr("mouth")
col = N.mix(col, N.mix((0.13, 0.05, 0.045), (0.27, 0.12, 0.105), N.noise(14, 4)), mt)
rough = N.mixf(0.86, 0.96, mm)
rough = N.mixf(rough, 0.62, sf)
rough = N.mixf(rough, 0.34, N.attr("nose"))
rough = N.mixf(rough, 0.40, N.attr("hoof"))
rough = N.mixf(rough, 0.48, mt)
sap = N.mul(N.step(N.attr("cavity"), 0.66, 0.95), N.step(N.noise(1.5, 3, offset=11.0), 0.50, 0.64))
glow = N.math("MAXIMUM", N.mul(hw, 0.55), N.mul(N.mul(sap, N.sub(1.0, sf)), 0.8))
hi.data.materials.append(N.finish(col, hgt, rough, glow, bump=0.020))

# ---------------------------------------------------------------- antlers: a pair of living branches
def branch(p0, d0, L, r, depth, rg, out, tips, curl):
    """Recursive bough: a bent main stem that throws side tines."""
    k = 5
    pts, d = [np.array(p0, F)], unit(np.array(d0, F))
    for i in range(k):
        d = unit(d + curl * 0.20 + rg.normal(0, 0.10, 3))
        pts.append(pts[-1] + d * L / k)
    end = r * (0.42 if depth else 0.18)
    out.append((pts, [r, r * 0.92, r * 0.80, r * 0.66, r * 0.52, end], depth))
    if depth == 0:
        tips.append((pts[-1], unit(pts[-1] - pts[-2])))
        tips.append((pts[3], unit(pts[3] - pts[2])))
        return
    n_side = 3 if depth == 2 else 2
    for i in range(n_side):
        j = 1 + i * (2 if depth == 2 else 2) if i * 2 + 1 < k else k - 1
        q, dq = pts[j], unit(pts[j] - pts[j - 1])
        a = unit(np.cross(dq, rg.normal(0, 1, 3)))
        s = unit(dq * 0.55 + a * 0.75 + np.array([0, 0.45, -0.10], F))
        branch(q, s, L * rg.uniform(0.48, 0.62), r * (0.60 - 0.05 * i), depth - 1, rg, out, tips, np.array([0, 0.5, 0], F))
    branch(pts[-1], d, L * 0.58, end, depth - 1, rg, out, tips, curl * 0.6 + np.array([0, 0.3, 0], F))


AB = T((0.105, 4.96, -2.40))


def antler(k, seed):
    rg = np.random.default_rng(seed)
    out, tips = [], []
    branch(AB, (0.66, 0.72, 0.30), 1.42, 0.115, 2, rg, out, tips, np.array([0.28, 0.50, -0.42], F))
    branch(AB + (0.05, 0.12, -0.05), (0.30, 0.28, -0.90), 0.66, 0.058, 0, rg, out, tips, np.array([0.05, 0.9, 0.1], F))       # brow tine
    tubes = []
    for i, (pts, rad, depth) in enumerate(out):
        t = tube_mesh(np.array(pts) * (k, 1, 1), rad, (12, 8, 6)[2 - depth] if depth < 3 else 12, (18, 12, 9)[2 - depth], wobble=0.10, seed=i + seed)
        L = float(np.linalg.norm(np.diff(np.array(pts), axis=0), axis=1).sum())
        t.uv = np.stack([t.uv[:, 0], t.uv[:, 1] * L], 1)                             # metres along the bough
        t.reach = np.linalg.norm(t.v - AB * np.array([k, 1, 1], F), axis=1)
        tubes.append(t)
    tips = [(p * np.array([k, 1, 1], F), d * np.array([k, 1, 1], F)) for p, d in tips]
    return tubes, tips


sides = {"l": antler(-1, 21), "r": antler(1, 34)}


def sprigs(tips, rg, size=0.46, per=3):
    """Crossed cards of the blossom sprig at the end of the boughs. Returns Mesh with uv, nrm, tint."""
    vs, fs, uv, nn, tn = [], [], [], [], []
    for p, d in tips:
        for q in range(per):
            u = unit(d * 0.8 + rg.normal(0, 0.42, 3) + np.array([0, 0.35, 0]))
            w = unit(np.cross(u, rg.normal(0, 1, 3)))
            nrm = np.cross(w, u)
            s = size * rg.uniform(0.75, 1.2)
            o = p - d * rg.uniform(0.02, 0.22) - u * 0.04
            rd = rg.random()
            b = len(vs)
            for iy in range(3):
                t = iy / 2
                bend = nrm * (0.16 * s * t * t)
                for ix in (-0.5, 0.5):
                    vs.append(o + u * (s * t) + w * (ix * s) + bend + nrm * (0.10 * s * abs(ix) * 2 * t))
                    uv.append((ix + 0.5, t))
                    nn.append(unit(unit(o + u * s * t - p + d * 0.3) + np.array([0, 0.5, 0])))
                    tn.append((t, rd, 0, 1))
            fs += [(b, b + 1, b + 3, b + 2), (b + 2, b + 3, b + 5, b + 4)]
    mm_ = Mesh(np.array(vs), np.array(fs))
    mm_.uv, mm_.nrm, mm_.tint = np.array(uv, F), np.array(nn, F), np.array(tn, F)
    return mm_


views = {
    "side": ((-12.5, 2.2, -0.5), (0, 3.6, -0.5), 48), "q": ((-5.2, 1.75, -8.4), (0, 3.6, -0.8), 58),
    "head": ((-1.7, 4.85, -5.0), (0, 4.75, -2.75), 45), "chest": ((-3.4, 2.4, -1.6), (0, 2.8, -0.3), 45),
}
if PREVIEW:
    eye_ball(EYE, EYE_R, (0.16, 0.10, 0.03))
    wood = bpy.data.materials.new("wood")
    wood.use_nodes = True
    wood.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.13, 0.10, 0.075, 1)
    for k in sides:
        for t in sides[k][0]:
            t.object("b").data.materials.append(wood)
    amber = bpy.data.materials.new("amber")
    amber.use_nodes = True
    amber.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (1, 0.35, 0.05, 1)
    amber.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2
    resin((0, 2.78, -0.04), (0.26, 0.24, 0.24), 6).object("h", smooth_shade=False).data.materials.append(amber)
    preview(NAME, args[-1], views, args[1])

# ---------------------------------------------------------------- rig
rig = Rig()
rig.add("pelvis", (0, 3.12, 1.45))
rig.add("spine", (0, 3.10, 0.65), "pelvis")
rig.add("chest", (0, 3.06, -0.20), "spine")
rig.add("neck1", (0, 3.22, -1.22), "chest")
rig.add("neck2", (0, 3.72, -1.76), "neck1")
rig.add("neck3", (0, 4.22, -2.08), "neck2")
rig.add("head", (0, 4.62, -2.32), "neck3", tail=T((0, 4.35, -3.4)))
rig.add("jaw", T((0, 4.56, -2.48)), "head", tail=T((0, 4.2, -3.3)))
rig.side("ear", T((0.19, 4.90, -2.29)), "head", tail=T((0.66, 4.98, -1.98)))
rig.add("tail1", (0, 3.16, 2.08), "pelvis")
rig.add("tail2", (0, 2.98, 2.35), "tail1", tail=(0, 2.76, 2.42))
JF = [(0.47, 2.98, -1.08), (0.52, 2.26, -0.68), (0.50, 1.18, -0.90), (0.50, 0.22, -0.98)]
JH = [(0.40, 3.08, 1.28), (0.54, 2.34, 0.90), (0.50, 1.49, 1.72), (0.50, 0.22, 1.46)]
for tag, J, par in (("f", JF, "chest"), ("h", JH, "pelvis")):
    rig.side(tag + "_up", J[0], par)
    rig.side(tag + "_lo", J[1], tag + "_up")
    rig.side(tag + "_ft", J[2], tag + "_lo")
    rig.side(tag + "_to", J[3], tag + "_ft", tail=np.array(J[3]) + (0, -0.15, -0.12))
seg = {
    "pelvis": [((0, 3.08, 1.95), (0, 3.12, 1.1), 0.30, 0.46)], "spine": [((0, 3.10, 1.0), (0, 3.04, 0.1), 0.46, 0.58)], "chest": [((0, 3.0, -0.1), (0, 2.98, -1.0), 0.60, 0.58)],
    "neck1": [((0, 3.2, -1.28), (0, 3.55, -1.65), 0.50, 0.40)], "neck2": [((0, 3.72, -1.78), (0, 4.10, -2.02), 0.37, 0.32)], "neck3": [((0, 4.22, -2.1), (0, 4.50, -2.24), 0.31, 0.27)],
    "head": [(T((0, 4.72, -2.44)), T((0, 4.32, -3.4)), 0.32, 0.13)], "tail1": [((0, 3.16, 2.1), (0, 3.02, 2.30), 0.09, 0.09)], "tail2": [((0, 2.96, 2.36), (0, 2.78, 2.42), 0.08, 0.04)],
}
for q, k in (("l", -1), ("r", 1)):
    f = lambda p: tuple(np.array(p, float) * (k, 1, 1))
    seg["f_up_" + q] = [(f((0.50, 2.86, -1.00)), f((0.52, 2.36, -0.72)), 0.21, 0.15)]
    seg["f_lo_" + q] = [(f((0.52, 2.18, -0.70)), f((0.50, 1.30, -0.88)), 0.14, 0.095)]
    seg["f_ft_" + q] = [(f((0.50, 1.10, -0.90)), f((0.50, 0.36, -0.90)), 0.080, 0.080)]
    seg["f_to_" + q] = [(f((0.50, 0.18, -0.99)), f((0.50, 0.05, -1.08)), 0.085, 0.09)]
    seg["h_up_" + q] = [(f((0.42, 2.96, 1.32)), f((0.53, 2.44, 0.98)), 0.30, 0.17)]
    seg["h_lo_" + q] = [(f((0.54, 2.24, 0.98)), f((0.50, 1.60, 1.62)), 0.15, 0.08)]
    seg["h_ft_" + q] = [(f((0.50, 1.42, 1.72)), f((0.50, 0.38, 1.54)), 0.080, 0.080)]
    seg["h_to_" + q] = [(f((0.50, 0.18, 1.44)), f((0.50, 0.05, 1.36)), 0.085, 0.09)]
    seg["ear_" + q] = [(f(T((0.26, 4.94, -2.26))), f(T((0.65, 4.98, -1.98))), 0.12, 0.05)]


def label(c):
    s = (c[:, 0] > 0).astype(int)
    q = lambda *k: np.min([fld.near(i, c) for i in k], 0)
    dh, df, dhn = q("skull", "jaw", "cheek", "brow", "masseter", "nose"), q("arm", "forearm", "cannon", "hoof"), q("thigh", "shank", "cannon", "hoof")
    out = s.copy()
    out[c[:, 2] < -1.35] = 2 + s[c[:, 2] < -1.35]                     # neck
    front = (df < 0.07) & (c[:, 1] < 2.40) & (c[:, 2] < 0) & (np.abs(c[:, 0]) > 0.33)
    hind = (dhn < 0.07) & (c[:, 1] < 2.52) & (c[:, 2] > 0.5) & (np.abs(c[:, 0]) > 0.30)
    for k, mk in enumerate((front, hind)):
        ins = np.abs(c[:, 0]) < 0.51
        out[mk] = (4 + k * 4 + 2 * s + ins)[mk]
        hf = mk & (c[:, 1] < 0.20)
        out[hf] = (20 + k * 4 + 2 * s + ins)[hf]
    h = Ti(c)
    hd_ = (dh < 0.05) & (h[:, 2] < -2.30) & (h[:, 1] > 4.05)
    out[hd_] = 12 + s[hd_]
    slit_y = np.interp(-h[:, 2], [2.86, 3.06, 3.28, 3.44], [4.435, 4.34, 4.24, 4.185])
    jw = hd_ & (h[:, 1] < slit_y) & (h[:, 2] < -2.70) & (fld.near("jaw", c) < 0.03)
    out[jw] = 14 + s[jw]
    out[fld.near("mouth", c) < 0.010] = 16
    e = (fld.near("ear", c) < 0.015) & (np.abs(h[:, 0]) > 0.27)
    out[e] = 28 + 2 * s[e] + (fld.near("earhole", c[e]) < 0.012)
    hl = (fld.near("hollow", c) < 0.03) & (np.abs(c[:, 0]) < 0.52) & (fld.near("rib", c) > 0.02)
    out[hl] = 32 + (c[hl][:, 1] > 2.78)
    return out


def fix(lm, W):
    lv = Ti(lm.v)
    slit = np.interp(-lv[:, 2], [2.60, 2.86, 3.06, 3.28, 3.44], [4.52, 4.435, 4.34, 4.24, 4.185])
    j = smooth(-2.56, -2.92, lv[:, 2]) * smooth(0.016, -0.016, lv[:, 1] - slit) * (lv[:, 1] > 3.95)
    j = lm.relax(j, 2)
    fr = (lv[:, 2] < -2.98) & (lv[:, 1] > 3.95)
    j[fr & (lv[:, 1] < slit)] = 1
    j[fr & (lv[:, 1] >= slit)] = 0
    W = W * (1 - j)[:, None]
    W[:, rig.i["jaw"]] += j
    return W


a = m.a
detail = np.clip(np.maximum(1 - smooth(0.03, 0.35, d_head), 0.35 * (1 - smooth(0.0, 0.1, near("hoof")))) * 0.9 + 0.1, 0, 1)
ob, lm, W, arm = assemble(NAME, m, hi, N, 40500, detail, label, lambda c: 1.0 + 0.9 * (1 - smooth(0.0, 0.30, np.min([fld.near(k, c) for k in ("skull", "jaw", "cheek")], 0))),
                          rig, seg, 0.045, 9, extrude=0.018, ray=0.05, fix=fix, vertex=lambda s: np.stack([a["moss"][s], a["mouth"][s], a["plate"][s], np.zeros(len(s))], 1))
obs = [ob]
for q in ("l", "r"):
    tubes, tips = sides[q]
    j = join_uv(tubes)
    j.uv = np.stack([j.uv[:, 0], j.uv[:, 1]], 1)
    o = with_uv(j, "antler_" + q)
    reach = np.concatenate([t.reach for t in tubes])
    vcol(o, np.stack([np.clip(reach / 3.0, 0, 1), np.zeros(len(reach)), np.zeros(len(reach)), np.ones(len(reach))], 1))
    rigid(o, rig, "head", arm)
    obs.append(o)
    sp = sprigs(tips, np.random.default_rng(5), 0.42, 2)
    base = AB * np.array([1 if q == "r" else -1, 1, 1], F)
    sp.tint[:, 2] = np.clip(np.linalg.norm(sp.v - base, axis=1) / 3.0, 0, 1)
    sp.W = np.zeros((len(sp.v), len(rig.j)), F)
    sp.W[:, rig.i["head"]] = 1
    log("rameaux", len(sp.v) // 6)
    obs.append(card_object(sp, "bloom_" + q, rig, arm))
o = with_uv(resin((0, 2.78, -0.04), (0.26, 0.24, 0.24), 6), "heart", False)
rigid(o, rig, "chest", arm)
obs.append(o)
teeth = []
for k in (1, -1):
    for i in range(5):
        z = -2.92 - i * 0.055
        y = np.interp(-z, [2.86, 3.06, 3.28], [4.435, 4.34, 4.24])
        teeth.append((T(((0.082 - i * 0.004) * k, y + 0.03, z)), T(((0.082 - i * 0.004) * k, y - 0.016, z)), 0.024))
o = with_uv(cone_teeth(teeth), "teeth_up")
rigid(o, rig, "head", arm)
obs.append(o)

# lichen mane under the neck, moss strands on the elbows, belly and back, roots like a beard
hair = Hair(m, lm, W)
mv, hn = m.v, hair.n
FUR, MOSS = (0, 1, 2, 3), (4, 5, 6, 7)
ok_ = (a["mouth"] < 0.1) & (a["hollow"] < 0.2)
throat = ok_ & (mv[:, 2] < -1.05) & (mv[:, 1] > 2.35) & (mv[:, 1] < 4.45) & (hn[:, 1] < 0.05) & (mv[:, 2] > -2.60)
BEARD = (6, 7, 6, 7, 4)
hair.add(throat & (hn[:, 2] < 0.15), 0.068, 0.62 + 0.20 * fbm(mv, 2.3, 2, offset=4.0), 0.115, 0.30, 1.0, (0, -1, 0.25), 11, BEARD)
hair.add(throat & (np.abs(mv[:, 0]) > 0.15), 0.115, 0.40, 0.10, 0.25, 0.95, (0, -0.8, 0.6), 12, BEARD)
nape = ok_ & (mv[:, 2] < -0.6) & (mv[:, 1] > 3.3) & (hn[:, 1] > 0.15) & (np.abs(mv[:, 0]) < 0.30) & (mv[:, 2] > -2.35)
hair.add(nape, 0.075, 0.34, 0.085, 0.45, 0.6, (0, -0.4, 1), 13, FUR)
hair.add(ok_ & (hn[:, 1] < -0.45) & (mv[:, 1] > 2.0) & (mv[:, 2] > -1.2) & (mv[:, 2] < 1.4) & (np.abs(mv[:, 0]) < 0.5), 0.115, 0.46, 0.105, 0.2, 1.0, (0, -1, 0.2), 14, BEARD)
hair.add(ok_ & (a["moss"] > 0.3) & (a["moss"] < 0.9) & (hn[:, 1] < 0.5) & (mv[:, 1] > 1.9), 0.150, 0.30, 0.095, 0.2, 0.95, (0, -1, 0.1), 15, BEARD)
hair.add((near("ear") < 0.02) & (np.abs(mv[:, 0]) > 0.4) & (hn[:, 1] < 0.2), 0.045, 0.20, 0.06, 0.3, 0.7, (0, -0.8, 0.4), 16, FUR)
hair.add((mv[:, 2] > 2.15) & (mv[:, 1] < 3.05), 0.050, 0.42, 0.09, 0.3, 0.8, (0, -1, 0.2), 17, FUR)
obs.append(hair.object("hair", rig, arm))

topm = (a["moss"] > 0.62) & (hn[:, 1] > 0.62) & (mv[:, 2] > -1.1) & (mv[:, 2] < 1.9) & (mv[:, 1] > 3.2)
pt = lambda gap, seed: m.scatter(gap, topm, seed=seed)
plants = grow([("fern_a", pt(0.42, 3), 0.6, 0.95, 0.5), ("fern_b", pt(0.34, 4), 0.6, 1.0, 0.4), ("star_a", pt(0.46, 6), 0.7, 1.1, 0.7), ("star_b", pt(0.48, 7), 0.7, 1.1, 0.7), ("sorrel_a", pt(0.34, 5), 0.8, 1.2, 0.4),
               ("herb_a", pt(0.44, 8), 0.7, 1.0, 0.8), ("sprig", pt(0.44, 9), 0.7, 1.05, 0.6)], m, lm, W, rig)
log("plantes", len(plants))
LEG = lambda t, f: [{"bones": [f"{t}_up_{q}", f"{t}_lo_{q}", f"{t}_ft_{q}", f"{t}_to_{q}"], "front": f, "side": k} for q, k in (("l", -1), ("r", 1))]
export(NAME, obs, arm, {
    "name": NAME, "bones": rig_info(rig), "legs": LEG("f", True) + LEG("h", False),
    "spine": ["pelvis", "spine", "chest"], "neck": ["neck1", "neck2", "neck3", "head"], "tail": ["tail1", "tail2"], "jaw": "jaw", "jaw_open": 0.5,
    "eyes": [{"at": EYE * (k, 1, 1), "r": EYE_R, "look": LOOK * (k, 1, 1), "bone": "head"} for k in (-1, 1)],
    "mouth": T((0, 4.22, -3.45)), "height": 4.9, "length": 5.6,
    "hits": [hit("head", "head", (0, 4.74, -2.60), 0.46), hit("head", "head", (0, 4.32, -3.22), 0.34)]
    + both("antler_", "head", (0.62, 5.55, -2.42), 0.46) + both("antler_", "head", (1.25, 6.15, -2.6), 0.60)
    + [hit("heart", "chest", (0, 2.78, -0.04), 0.52), hit("body", "neck2", (0, 3.75, -1.80), 0.46), hit("body", "neck1", (0, 3.25, -1.30), 0.58), hit("body", "chest", (0, 3.15, -0.70), 0.72),
       hit("body", "spine", (0, 3.08, 0.55), 0.60), hit("body", "pelvis", (0, 3.05, 1.45), 0.62), hit("flowers", "chest", (0, 3.80, -0.35), 0.42), hit("flowers", "spine", (0, 3.70, 0.55), 0.42), hit("flowers", "pelvis", (0, 3.66, 1.35), 0.40)]
    + both("legs", "f_up_", (0.50, 2.55, -0.85), 0.32) + both("legs", "f_lo_", (0.51, 1.70, -0.80), 0.24) + both("legs", "f_ft_", (0.50, 0.65, -0.92), 0.24)
    + both("legs", "h_up_", (0.48, 2.70, 1.25), 0.38) + both("legs", "h_lo_", (0.52, 1.90, 1.30), 0.24) + both("legs", "h_ft_", (0.50, 0.80, 1.62), 0.24),
    "circles": [{"bone": "chest", "at": (0, 0, -0.7), "r": 0.75}, {"bone": "pelvis", "at": (0, 0, 1.3), "r": 0.70}],
    "carve": [{"id": "head", "at": (0, 4.4, -2.9), "bone": "head"}, {"id": "heart", "at": (0, 2.7, -0.2), "bone": "chest"}, {"id": "rump", "at": (0, 3.0, 1.4), "bone": "pelvis"}, {"id": "antler", "at": (0, 5.4, -2.4), "bone": "head"}],
    "plants": plants,
})
