"""Broussard : bête massive moussue, défenses doubles, jardin sur le dos.

Entre le bison, l'hippopotame et le suidé : garrot énorme, tête basse et longue, joues osseuses,
quatre doigts à sabots. ~7 m du groin à la croupe, 3,5 m au garrot.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beast_kit import *

NAME = "broussard"
args = argv()
PREVIEW = "preview" in args
OUT = Path(args[-1]) if args else Path(".")
H = 0.022 if PREVIEW else 0.0125

reset()
fld = Field((-1.75, -0.05, -4.45), (1.75, 3.75, 3.0), H)
A, C = fld.add, fld.cut

# ---------------------------------------------------------------- trunk
torso = A(Tube([(0, 1.98, 2.50), (0, 2.12, 1.80), (0, 2.02, 0.85), (0, 2.10, -0.30), (0, 2.22, -1.20), (0, 2.14, -1.95), (0, 2.02, -2.45)],
               [0.34, 0.86, 1.08, 1.12, 0.90, 0.72, 0.52],
               [(0.42, 0.42), (0.86, 0.76), (0.98, 0.98), (1.18, 0.98), (1.14, 0.92), (0.80, 0.82), (0.52, 0.62)], n=44), 0, "torso")
A(Ball((0, 3.02, -0.80), (0.36, 0.42, 0.95), axis=(0, 0.12, 1)), 0.35, "torso")               # withers
A(Ball((0.28, 2.60, 1.65), (0.46, 0.34, 0.75), axis=(0.1, -0.2, 1)), 0.30, "torso")           # rump
A(Ball((0.0, 1.30, 0.40), (0.80, 0.42, 1.30)), 0.3, "torso")                                  # belly
A(Ball((0.0, 1.50, -1.75), (0.42, 0.58, 0.60)), 0.25, "torso")                                # brisket
A(Tube([(0, 1.72, -2.35), (0, 1.36, -2.15), (0, 1.12, -1.75)], [0.20, 0.10, 0.10], [0.2, 0.22, 0.2]), 0.18, "torso")  # dewlap
A(Tube([(0, 2.42, 2.45), (0, 2.25, 2.78), (0.02, 1.85, 2.93), (0.05, 1.40, 2.92)], [0.15, 0.11, 0.075, 0.05]), 0.12, "tail")

# ---------------------------------------------------------------- forelimb: scapula, triceps, forearm, cannon, toes
A(Tube([(0.60, 3.00, -0.62), (0.90, 2.50, -0.98), (0.98, 1.98, -1.34)], [0.18, 0.30, 0.32], [0.40, 0.46, 0.34], up=(0, 0.2, 1)), 0.09, "arm")
A(Tube([(0.94, 2.35, -0.50), (1.04, 1.80, -0.58), (0.98, 1.34, -0.78)], [0.22, 0.31, 0.18]), 0.05, "arm")       # triceps
A(Tube([(0.94, 1.98, -1.42), (1.01, 1.62, -1.28), (0.97, 1.30, -1.06)], [0.27, 0.27, 0.21]), 0.06, "arm")       # biceps
A(Tube([(0.97, 1.40, -0.94), (0.99, 1.08, -1.06), (0.95, 0.74, -1.16), (0.94, 0.50, -1.18)], [0.265, 0.27, 0.20, 0.19]), 0.07, "forearm")
A(Tube([(1.09, 1.26, -0.98), (1.11, 1.00, -1.06), (1.02, 0.68, -1.16)], [0.11, 0.14, 0.07]), 0.035, "forearm")  # extensor
A(Ball((0.95, 0.60, -1.22), (0.205, 0.165, 0.205)), 0.06, "forearm")                                            # wrist
A(Tube([(0.94, 0.52, -1.18), (0.94, 0.30, -1.25), (0.94, 0.14, -1.30)], [0.18, 0.20, 0.225]), 0.07, "forefoot")
TOES_F = [(0.71, -1.38, -0.34), (0.85, -1.57, -0.10), (1.03, -1.57, 0.10), (1.17, -1.38, 0.34)]
for x, z, a in TOES_F:
    A(Tube([(0.94 + (x - 0.94) * 0.45, 0.30, -1.27), (x, 0.22, z + 0.02), (x + a * 0.05, 0.10, z - 0.03)], [0.11, 0.105, 0.095]), 0.03, "forefoot")
    A(Tube([(x, 0.165, z - 0.03), (x + a * 0.05, 0.09, z - 0.12), (x + a * 0.09, 0.03, z - 0.17)], [0.092, 0.094, 0.064]), 0.006, "hoof")

# ---------------------------------------------------------------- hind limb: gluteal, thigh, gaskin, hock, toes
A(Tube([(0.46, 2.62, 1.50), (0.80, 2.15, 1.45), (0.92, 1.60, 1.18)], [0.34, 0.40, 0.28], [0.48, 0.60, 0.38], up=(0, 0.3, 1)), 0.09, "thigh")
A(Tube([(0.66, 2.35, 2.12), (0.84, 1.88, 2.04), (0.86, 1.38, 1.76)], [0.28, 0.30, 0.17]), 0.05, "thigh")        # hamstring
A(Ball((0.94, 1.42, 1.00), (0.20, 0.23, 0.21)), 0.07, "thigh")                                                  # knee
A(Tube([(0.92, 1.44, 1.12), (0.91, 1.10, 1.46), (0.86, 0.76, 1.82)], [0.25, 0.25, 0.155]), 0.06, "shank")
A(Tube([(0.87, 1.16, 1.72), (0.85, 0.82, 1.95)], [0.11, 0.085]), 0.05, "shank")                                 # tendon
A(Ball((0.85, 0.74, 1.90), (0.155, 0.16, 0.175)), 0.05, "shank")
A(Tube([(0.85, 0.70, 1.84), (0.86, 0.42, 1.72), (0.87, 0.16, 1.58)], [0.165, 0.17, 0.205]), 0.06, "hindfoot")
TOES_H = [(0.67, 1.46, -0.30), (0.80, 1.29, -0.08), (0.96, 1.29, 0.10), (1.09, 1.46, 0.32)]
for x, z, a in TOES_H:
    A(Tube([(0.87 + (x - 0.87) * 0.45, 0.30, 1.62), (x, 0.21, z + 0.05), (x + a * 0.05, 0.10, z)], [0.10, 0.095, 0.085]), 0.03, "hindfoot")
    A(Tube([(x, 0.16, z), (x + a * 0.05, 0.085, z - 0.09), (x + a * 0.09, 0.03, z - 0.14)], [0.084, 0.086, 0.058]), 0.006, "hoof")

# ---------------------------------------------------------------- head: deep skull, short heavy muzzle
A(Tube([(0, 2.14, -2.10), (0, 2.12, -2.60), (0, 1.93, -3.02), (0, 1.72, -3.42), (0, 1.60, -3.72), (0, 1.56, -3.86)],
       [0.54, 0.52, 0.41, 0.325, 0.295, 0.285], [(0.50, 0.46), (0.46, 0.44), (0.36, 0.36), (0.27, 0.27), (0.24, 0.22), (0.23, 0.20)], n=36, p=2.3), 0.14, "skull")
A(Tube([(0, 2.50, -2.62), (0, 2.27, -3.02), (0, 1.99, -3.38), (0, 1.80, -3.70)], [0.20, 0.15, 0.12, 0.07]), 0.08, "nasal")
A(Tube([(0.10, 2.47, -2.84), (0.33, 2.42, -2.88), (0.52, 2.28, -2.76), (0.60, 2.06, -2.54)], [0.07, 0.115, 0.125, 0.08]), 0.05, "brow")
A(Tube([(0.36, 1.90, -3.12), (0.52, 1.86, -2.92), (0.66, 1.82, -2.62), (0.62, 1.82, -2.28)], [0.05, 0.10, 0.15, 0.09]), 0.05, "cheek")
A(Ball((0.72, 1.68, -2.56), (0.085, 0.30, 0.20), axis=(0.45, 0.0, 1)), 0.05, "cheek")                            # bony flange
A(Ball((0.44, 1.66, -2.48), (0.22, 0.38, 0.34)), 0.08, "masseter")
A(Tube([(0.20, 1.72, -3.24), (0.25, 1.62, -3.52), (0.23, 1.56, -3.78)], [0.07, 0.10, 0.08]), 0.05, "muzzle")     # lip
A(Ball((0, 1.565, -3.90), (0.335, 0.275, 0.085), axis=(0, 0.22, 1)), 0.03, "disc")                               # rooting disc
A(Tube([(0.33, 1.60, -3.90), (0.27, 1.79, -3.93), (0.12, 1.88, -3.95), (0, 1.84, -3.96), (-0.12, 1.88, -3.95)], [0.045, 0.06, 0.06, 0.045, 0.06]), 0.03, "disc")
A(Tube([(0.30, 1.48, -3.90), (0.16, 1.35, -3.92), (0, 1.32, -3.92)], [0.045, 0.045, 0.045]), 0.03, "disc")
A(Tube([(0, 1.86, -3.96), (0, 1.62, -4.01), (0, 1.40, -3.98)], [0.035, 0.03, 0.03]), 0.025, "disc")
C(Ball((0.135, 1.57, -3.99), (0.058, 0.092, 0.13), axis=(-0.30, 0.1, 1)), 0.02, "nostril")
# mouth: a slit in the rest pose, the rig opens it
A(Tube([(0, 1.62, -2.38), (0, 1.40, -2.72), (0, 1.27, -3.12), (0, 1.22, -3.48), (0, 1.235, -3.68)], [0.44, 0.40, 0.31, 0.24, 0.16], [(0.18, 0.26), (0.16, 0.24), (0.12, 0.19), (0.09, 0.145), (0.06, 0.10)], n=26), 0.05, "jaw")
C(Tube([(0, 1.545, -2.74), (0, 1.455, -3.05), (0, 1.365, -3.40), (0, 1.33, -3.80), (0, 1.32, -4.2)], [0.36, 0.42, 0.42, 0.42, 0.42], [0.012, 0.020, 0.024, 0.030, 0.04]), 0.012, "mouth")
C(Tube([(0, 1.50, -2.80), (0, 1.40, -3.15), (0, 1.33, -3.50)], [0.18, 0.19, 0.12], [0.05, 0.08, 0.05]), 0.03, "mouth")
A(Tube([(0, 1.40, -2.85), (0, 1.325, -3.15), (0, 1.29, -3.48)], [0.13, 0.13, 0.08], [0.05, 0.05, 0.03]), 0.01, "tongue")
EYE = np.array([0.475, 2.13, -2.975], F)
LOOK = unit(np.array([0.80, 0.05, -0.60], F))
EYE_R = 0.088
fld.eye(EYE, EYE_R, LOOK, up=(0.25, 1, 0.35), opening=0.40)
A(Tube([EYE + (-0.08, 0.05, -0.10), EYE + (0.02, 0.10, -0.075), EYE + (0.07, 0.095, 0.03), EYE + (0.06, 0.03, 0.13)], [0.03, 0.045, 0.045, 0.025]), 0.02, "brow")
A(Tube([EYE + (0.0, -0.10, -0.08), EYE + (0.045, -0.115, 0.0), EYE + (0.05, -0.08, 0.09)], [0.014, 0.022, 0.014]), 0.02, "lid")
# ears: large notched leaves
A(Tube([(0.52, 2.44, -2.36), (0.74, 2.62, -2.26), (0.98, 2.72, -2.12), (1.18, 2.70, -1.98)], [0.085, 0.17, 0.165, 0.03], [0.055, 0.038, 0.026, 0.012], up=(-0.3, 0.75, -0.65)), 0.05, "ear")
C(Tube([(0.62, 2.55, -2.38), (0.78, 2.67, -2.31), (0.98, 2.75, -2.17), (1.10, 2.74, -2.08)], [0.05, 0.115, 0.115, 0.05], [0.035, 0.035, 0.026, 0.015], up=(-0.3, 0.75, -0.65)), 0.015, "earhole")
# tusk sockets
A(Ball((0.27, 1.27, -3.36), (0.115, 0.115, 0.15)), 0.05, "socket_t")
A(Ball((0.30, 1.60, -3.32), (0.10, 0.10, 0.14)), 0.05, "socket_t")

# ---------------------------------------------------------------- hide folds that follow the anatomy
for pts, dep, wid in (
        ([(0.55, 3.25, -0.28), (1.10, 2.50, -0.22), (1.20, 1.85, -0.18), (0.95, 1.25, -0.30)], 0.050, 0.040),   # behind the shoulder
        ([(0.95, 2.35, 0.55), (1.12, 1.85, 0.72), (1.05, 1.42, 0.80), (0.75, 1.15, 0.80)], 0.050, 0.042),       # flank
        ([(0.95, 2.25, 0.32), (1.14, 1.80, 0.45), (1.02, 1.35, 0.50)], 0.026, 0.030),
        ([(0.45, 2.98, -1.72), (0.80, 2.35, -1.78), (0.72, 1.65, -1.95), (0.3, 1.22, -2.0)], 0.045, 0.036),     # neck
        ([(0.42, 2.86, -1.98), (0.72, 2.30, -2.02), (0.66, 1.65, -2.12), (0.25, 1.35, -2.2)], 0.040, 0.030),
        ([(0.38, 2.74, -2.20), (0.66, 2.30, -2.22), (0.62, 1.75, -2.25)], 0.032, 0.026),
        ([(0.70, 1.42, -1.30), (1.02, 1.36, -1.34), (1.24, 1.38, -1.0)], 0.030, 0.024),                         # elbow
        ([(0.72, 0.50, -1.38), (0.94, 0.47, -1.42), (1.16, 0.50, -1.30)], 0.020, 0.018),                        # wrist
        ([(0.72, 0.42, -1.42), (0.94, 0.39, -1.46), (1.18, 0.42, -1.33)], 0.016, 0.016),
        ([(0.66, 0.62, 1.66), (0.86, 0.60, 1.64), (1.05, 0.62, 1.72)], 0.018, 0.018),                           # hock
        ([(0.62, 1.72, 1.02), (0.95, 1.78, 0.82), (1.20, 1.70, 1.02)], 0.030, 0.028)):                          # knee
    fld.fold(Tube(pts, [0.004] * len(pts), n=26), dep, wid)

m = fld.mesh()
base = m

# ---------------------------------------------------------------- masks and displacement
v = m.v
n = m.normals()
near = lambda *names: np.min([fld.near(k, v) for k in names], 0)
d_head = near("skull", "jaw", "cheek", "brow", "disc")
d_leg = near("arm", "forearm", "forefoot", "thigh", "shank", "hindfoot", "hoof")
d_foot = near("forefoot", "hindfoot", "hoof")
hoof = 1 - smooth(0.004, 0.016, near("hoof"))
mouthd = near("mouth")
ax = np.abs(v[:, 0])
inside = (1 - smooth(0.0, 0.035, mouthd)) * (v[:, 2] > -4.2) * (v[:, 2] < -2.6)
low = fbm(v, 0.55, 3)
mid = fbm(v, 2.2, 4, offset=3.1)
dorsal = n[:, 1]
head = 1 - smooth(0.0, 0.25, d_head)
is_ear = 1 - smooth(0.0, 0.03, near("ear"))
moss = smooth(0.25, 0.75, dorsal + 0.35 * mid + 0.25 * low) * smooth(1.7, 2.5, v[:, 1] + 0.4 * mid) * (1 - smooth(-2.45, -2.95, v[:, 2])) * (1 - is_ear)
moss = np.maximum(moss, smooth(0.35, 0.8, fbm(v, 1.3, 4, offset=9.0) + 0.55 * dorsal) * smooth(1.2, 2.2, v[:, 1]) * 0.8 * (1 - head))
moss = np.clip(m.relax(moss, 4), 0, 1)
bare = 1 - moss
# folds: neck, elbows, groin, wrists
neck = np.exp(-((v[:, 2] + 2.12) / 0.34)**2) * smooth(1.2, 1.9, v[:, 1]) * (1 - moss)
wave = np.sin(v[:, 2] * 34 + 5 * fbm(v, 1.7, 2) + 2.5 * np.sin(v[:, 1] * 3))
m.push(0.020 * neck * wave)
v = m.v
joint = np.zeros(len(v), F)
for c, r in (((0.94, 1.30, -0.92), 0.26), ((0.92, 0.56, -1.18), 0.16), ((0.84, 0.72, 1.86), 0.17), ((0.84, 1.36, 1.05), 0.24), ((0.75, 1.35, -0.4), 0.35), ((0.65, 1.45, 1.0), 0.3)):
    p = v - np.array(c, F)
    p[:, 0] = np.abs(v[:, 0]) - c[0]
    joint = np.maximum(joint, np.exp(-(p**2).sum(1) / (r * r)))
m.push(0.013 * joint * np.sin(v[:, 1] * 62 + 6 * fbm(v, 2.5, 2)) + 0.03 * low * (1 - hoof) * (1 - head * 0.7))
# leathery wrinkles everywhere, finer on the head
v = m.v
wq = v + 0.10 * np.stack([fbm(v, 1.8, 2, offset=k) for k in (1.0, 5.0, 9.0)], 1)
wr = ridged(wq * np.array([1, 1.0, 0.6], F), 3.6, 3)
wr2 = ridged(wq * np.array([1, 0.8, 1.0], F), 10.0, 3, offset=4.0)
m.push(bare * (1 - hoof) * (1 - inside) * (-0.022 * smooth(0.80, 0.97, wr) * (1 - 0.7 * head) - 0.008 * smooth(0.78, 0.97, wr2)))
# bark-like scutes on shoulders, haunches, brow and cheeks
flow = np.zeros_like(m.v)
flow[:, 2] = 1.0
flow[:, 1] = -0.9 * smooth(0.6, 1.0, ax)
flow = unit(flow)
sh = np.minimum(fld.near("arm", v), fld.near("thigh", v))
arm_mask = (1 - smooth(0.03, 0.12, sh)) * smooth(1.40, 1.8, v[:, 1] + 0.3 * mid) * (1 - smooth(0.55, 0.8, moss))
bone = np.maximum(1 - smooth(0.0, 0.035, near("cheek", "nasal")), 1 - smooth(0.0, 0.05, near("brow"))) * (1 - inside) * (1 - smooth(-3.62, -3.72, v[:, 2]))
bone *= smooth(0.01, 0.05, near("socket"))
plate_m = np.clip(np.maximum(arm_mask * smooth(-0.15, 0.15, fbm(v, 1.3, 3, offset=2.2)), bone), 0, 1)
sp = 0.170 - 0.105 * head
idx = m.scatter(sp, plate_m > 0.5, seed=5)
log("écussons", len(idx))


def scute(u, w, r):
    a = np.arctan2(w, u)
    lim = 0.70 + 0.09 * np.sin(a * 3 + r[0] * 6) + 0.06 * np.sin(a * 5 + r[1] * 6)
    q = np.sqrt((u * 0.86)**2 + (w * 1.12)**2) / lim
    return (1 - smooth(0.80, 1.0, q)) * (0.13 + 0.09 * u + 0.05 * r[2] - 0.03 * q), 1 - smooth(0.74, 0.98, q)


hs, es, rs = m.stamp(idx, flow, sp * 1.05, scute, reach=1.0)
m.push(hs * np.clip(plate_m * 1.4, 0, 1))
plate = es * np.clip(plate_m * 1.4, 0, 1)
# moss cushions
v = m.v
c1, _, cid = cells(v, 3.4)
c2, _, _ = cells(v, 9.0, 3.0)
cush = np.clip(1 - c1 * 1.05, 0, 1) * (0.6 + 0.6 * cid)
m.push(moss * (0.030 + 0.085 * cush + 0.020 * np.clip(1 - c2, 0, 1)))
log("détails")

v = m.v
n = m.normals()
cav = m.cavity(10)
cavity = np.clip(0.5 + cav * 45, 0, 1)
d_disc = near("disc")
snout = 1 - smooth(0.0, 0.10, d_disc)
lids = 1 - smooth(0.0, 0.03, near("lid"))
m.a.update(moss=moss, hoof=hoof, mouth=np.clip(inside, 0, 1), plate=plate, rnd=rs, cavity=cavity, dorsal=n[:, 1] * 0.5 + 0.5,
           snout=snout, lids=lids, ear=is_ear, foot=1 - smooth(0.0, 0.45, d_foot), tongue=1 - smooth(0.0, 0.02, near("tongue")),
           height=v[:, 1])
hi = m.object("high")

# ---------------------------------------------------------------- skin material
N = Nodes("skin")
hide_c, hide_h = N.surface("Rock016", 1.5, (0.150, 0.112, 0.082), 0.1, 0.9, warp=0.12)
limb_c, limb_h = N.surface("palm_bark", 0.85, (0.145, 0.110, 0.084), 0.15, 1.0, warp=0.06)
fine_c, fine_h = N.surface("eucalyptus_bark", 0.42, (0.160, 0.118, 0.085), 0.2, 1.0)
moss_c, moss_h = N.surface("Moss001", 0.75, (0.155, 0.170, 0.050), 0.45, 1.1, warp=0.05)
moss2_c, moss2_h = N.surface("Moss003", 0.55, (0.090, 0.120, 0.034), 0.35, 0.8)
oak_c, oak_h = N.surface("jolcham_oak_bark_01", 0.95, None, warp=0.05)
lich_c, lich_h = N.surface("lichen_rock", 0.55, None)
leg = N.step(N.attr("height"), 1.6, 0.9)
col = N.mix(hide_c, limb_c, leg)
hgt = N.mixf(hide_h, limb_h, leg)
col = N.mix(col, fine_c, N.mul(N.noise(2.1, 3), 0.55))
hgt = N.add(N.mul(hgt, 0.7), N.mul(fine_h, 0.35))
big = N.noise(0.9, 4, offset=3.0)
col = N.mix(col, (0.105, 0.080, 0.062), N.mul(N.step(big, 0.5, 0.68), 0.55))
col = N.mix(col, (0.30, 0.235, 0.175), N.mul(N.step(N.attr("dorsal"), 0.42, 0.12), 0.45))
sn = N.mix((0.135, 0.085, 0.066), (0.055, 0.042, 0.036), N.step(N.noise(7, 5), 0.42, 0.6))
col = N.mix(col, sn, N.mul(N.attr("snout"), 0.85))
col = N.mix(col, (0.090, 0.062, 0.050), N.mul(N.attr("lids"), 0.8))
col = N.mix(col, (0.30, 0.19, 0.145), N.mul(N.attr("ear"), 0.35))
# mud splashes up the legs
mud = N.mul(N.step(N.attr("height"), 1.05, 0.25), N.step(N.noise(3.5, 5, offset=8.0), 0.38, 0.62))
col = N.mix(col, (0.22, 0.180, 0.130), N.mul(mud, 0.7))
# scutes carry lichen
pl = N.attr("plate")
oak = N.mix(oak_c, (0.55, 0.5, 0.42), 0.12)
col = N.mix(col, oak, N.mul(pl, 0.92))
hgt = N.mixf(hgt, N.add(N.mul(oak_h, 0.9), 0.1), pl)
li = N.mul(N.step(N.noise(3.0, 5, offset=5.0), 0.52, 0.64), N.step(N.attr("dorsal"), 0.25, 0.6))
col = N.mix(col, lich_c, N.mul(li, 0.55))
# hollows are darker, ridges are worn
col = N.mix(col, (0.045, 0.034, 0.028), N.mul(N.step(N.attr("cavity"), 0.55, 0.95), 0.75))
col = N.mix(col, (0.42, 0.35, 0.27), N.mul(N.step(N.attr("cavity"), 0.42, 0.1), 0.28))
# moss blended by height
ms = N.attr("moss")
mmask = N.step(N.add(ms, N.mul(N.sub(moss_h, hgt), 0.35)), 0.34, 0.58)
mcol = N.mix(moss_c, moss2_c, N.step(N.noise(1.6, 4, offset=1.0), 0.42, 0.6))
mcol = N.mix(mcol, (0.33, 0.30, 0.105), N.mul(N.step(N.noise(2.6, 5, offset=6.0), 0.55, 0.72), 0.55))
mcol = N.mix(mcol, (0.030, 0.036, 0.014), N.mul(N.step(N.attr("cavity"), 0.52, 0.9), 0.7))
col = N.mix(col, mcol, mmask)
hgt = N.mixf(hgt, N.add(N.mul(moss_h, 1.1), 0.25), mmask)
# hooves and mouth
horn_c, horn_h = N.surface("Bark007", 0.5, (0.085, 0.072, 0.058), 0.1, 0.8)
hf = N.attr("hoof")
col = N.mix(col, horn_c, hf)
hgt = N.mixf(hgt, N.mul(horn_h, 0.4), hf)
mt = N.attr("mouth")
flesh = N.mix((0.125, 0.035, 0.032), (0.30, 0.115, 0.10), N.noise(9.0, 4))
flesh = N.mix(flesh, (0.34, 0.15, 0.13), N.attr("tongue"))
col = N.mix(col, flesh, mt)
hgt = N.mixf(hgt, 0.4, mt)
rough = N.mixf(0.74, 0.96, mmask)
rough = N.mixf(rough, 0.42, hf)
rough = N.mixf(rough, 0.5, mt)
rough = N.mixf(rough, 0.45, N.mul(N.attr("snout"), 0.8))
rough = N.mixf(rough, 0.38, N.mul(N.attr("lids"), 0.7))
skin = N.finish(col, hgt, rough, 0.0, bump=0.020)
hi.data.materials.append(skin)

# ---------------------------------------------------------------- tusks, teeth
TUSK = [(0.22, 1.24, -3.28), (0.38, 1.22, -3.44), (0.62, 1.32, -3.66), (0.82, 1.64, -3.84), (0.87, 2.10, -3.80), (0.74, 2.52, -3.56)]
UPPER = [(0.25, 1.60, -3.24), (0.40, 1.56, -3.36), (0.55, 1.64, -3.48), (0.62, 1.85, -3.54), (0.59, 2.08, -3.46)]


def tusk(pts, rad, k):
    return tube_mesh(np.array(pts, F) * np.array([k, 1, 1], F), rad, 14, 26, flat=0.88)


TR = [0.115, 0.125, 0.118, 0.098, 0.066, 0.014]
UR = [0.08, 0.086, 0.076, 0.055, 0.011]
low_tusks = [tusk(TUSK, TR, 1), tusk(TUSK[:5] + [(0.85, 2.26, -3.76)], TR[:4] + [0.074, 0.036], -1)]   # the left one is chipped
up_tusks = [tusk(UPPER, UR, 1), tusk(UPPER, UR, -1)]
top, bottom = [], []
for k in (1, -1):
    for i in range(7):
        z = -2.80 - i * 0.075
        x = 0.30 - i * 0.012
        y = 1.55 + (z + 2.72) * 0.27
        top.append(((x * k, y + 0.06, z), (x * k, y - 0.035, z), 0.034))
        bottom.append(((x * k * 0.95, y - 0.08, z - 0.03), (x * k * 0.95, y + 0.01, z - 0.03), 0.031))
    for i in range(3):
        bottom.append((((0.045 + i * 0.055) * k, 1.25, -3.60 + i * 0.04), ((0.05 + i * 0.06) * k, 1.345, -3.68 + i * 0.04), 0.026))

views = {
    "side": ((-9.6, 1.9, -0.5), (0, 1.75, -0.5), 45),
    "q": ((-4.9, 1.75, -6.6), (0, 1.7, -0.9), 50),
    "head": ((-1.9, 2.0, -5.3), (0, 1.85, -3.0), 45),
    "front": ((0.4, 1.7, -8.6), (0, 1.75, 0), 40),
}
if PREVIEW:
    eye = bpy.data.materials.new("eye")
    eye.use_nodes = True
    eye.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.05, 0.022, 0.006, 1)
    eye.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.05
    for k in (1, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=EYE_R, location=Vector(to_b(EYE * np.array([k, 1, 1], F))))
        bpy.context.object.data.materials.append(eye)
        bpy.ops.object.shade_smooth()
    for t in low_tusks + up_tusks:
        t.object("t")
    for key, (e, t, f) in views.items():
        if args[1] != "all" and key not in args[1].split(","):
            continue
        shoot(OUT / f"{NAME}_{key}.jpg", e, t, f)
    sys.exit(0)

# ---------------------------------------------------------------- game mesh
r2 = Rig()
r2.add("pelvis", (0, 2.15, 1.55))
r2.add("spine", (0, 2.18, 0.60), "pelvis")
r2.add("chest", (0, 2.22, -0.45), "spine")
r2.add("neck1", (0, 2.18, -1.55), "chest")
r2.add("neck2", (0, 2.12, -2.02), "neck1")
r2.add("head", (0, 2.06, -2.38), "neck2", tail=(0, 1.75, -3.6))
r2.add("jaw", (0, 1.66, -2.50), "head", tail=(0, 1.3, -3.5))
r2.side("ear", (0.54, 2.46, -2.34), "head", tail=(1.1, 2.72, -2.0))
for i, p in enumerate([(0, 2.36, 2.42), (0, 2.18, 2.82), (0.02, 1.85, 2.93), (0.04, 1.6, 2.93)]):
    r2.add(f"tail{i + 1}", p, f"tail{i}" if i else "pelvis")
JF = [(0.90, 2.08, -1.22), (0.97, 1.36, -0.90), (0.94, 0.58, -1.19), (0.94, 0.15, -1.42)]
JH = [(0.72, 2.12, 1.50), (0.92, 1.44, 1.06), (0.86, 0.75, 1.88), (0.87, 0.15, 1.46)]
for tag, J, par in (("f", JF, "chest"), ("h", JH, "pelvis")):
    r2.side(tag + "_up", J[0], par)
    r2.side(tag + "_lo", J[1], tag + "_up")
    r2.side(tag + "_ft", J[2], tag + "_lo")
    r2.side(tag + "_to", J[3], tag + "_ft", tail=np.array(J[3]) + (0, 0, -0.25))
arm = r2.armature()

detail = np.clip(np.maximum(1 - smooth(0.1, 0.6, d_head), 0.55 * (1 - smooth(0.0, 0.3, d_foot))) * 0.9 + 0.1, 0, 1)
ob, lm, src = low_mesh(m, "body", 36000, detail)
lv = lm.v


def label(c):
    s = (c[:, 0] > 0).astype(int)
    dh = np.min([fld.near(k, c) for k in ("skull", "jaw", "cheek", "brow", "disc", "nasal", "masseter")], 0)
    dfr = np.min([fld.near(k, c) for k in ("arm", "forearm", "forefoot", "hoof")], 0)
    dhr = np.min([fld.near(k, c) for k in ("thigh", "shank", "hindfoot", "hoof")], 0)
    out = s.copy()                                             # trunk, left and right
    out[(c[:, 1] > 2.75) & (c[:, 2] < 1.6) & (c[:, 2] > -1.9)] = 2       # back
    out[(c[:, 1] < 1.33) & (np.abs(c[:, 0]) < 0.75)] = 3                 # belly
    front = (dfr < 0.06) & (c[:, 1] < 1.62) & (c[:, 2] < 0)
    hind = (dhr < 0.06) & (c[:, 1] < 1.55) & (c[:, 2] > 0)
    for k, (mk, xc) in enumerate(((front, 0.95), (hind, 0.89))):
        inner = np.abs(c[:, 0]) < xc
        out[mk] = (4 + k * 4 + 2 * s + inner)[mk]
        sole = mk & (c[:, 1] < 0.09)
        out[sole] = (20 + k * 2 + s)[sole]
    hd = (dh < 0.10) & (c[:, 2] < -2.42)
    out[hd] = 12 + s[hd]
    jw = hd & (fld.near("jaw", c) < 0.03) & (c[:, 1] < 1.50 + (c[:, 2] + 2.74) * 0.24)
    out[jw] = 14 + s[jw]
    out[fld.near("mouth", c) < 0.02] = 16
    out[(fld.near("ear", c) < 0.02) & (np.abs(c[:, 0]) > 0.62)] = 18
    e = (out == 18)
    out[e] = 18 + (s[e])
    return out


chart(ob, label, scale=lambda c: 1.0 + 0.75 * (1 - smooth(0.0, 0.5, np.min([fld.near(k, c) for k in ("skull", "jaw", "cheek", "disc")], 0))))
pack([ob])
bake([(hi, ob, N)], NAME, 2048, extrude=0.022, ray=0.06)

seg = {
    "pelvis": [((0, 2.05, 2.2), (0, 2.1, 1.1), 0.75, 0.95)], "spine": [((0, 2.05, 1.0), (0, 2.1, 0.0), 0.98, 1.05)],
    "chest": [((0, 2.2, -0.1), (0, 2.2, -1.4), 1.08, 0.92)], "neck1": [((0, 2.16, -1.6), (0, 2.12, -1.95), 0.82, 0.74)],
    "neck2": [((0, 2.1, -2.05), (0, 2.08, -2.3), 0.62, 0.56)], "head": [((0, 2.1, -2.55), (0, 1.62, -3.8), 0.52, 0.28)],
    "tail1": [((0, 2.36, 2.5), (0, 2.18, 2.82), 0.15, 0.10)], "tail2": [((0, 2.18, 2.82), (0.02, 1.85, 2.93), 0.10, 0.08)],
    "tail3": [((0.02, 1.85, 2.93), (0.04, 1.6, 2.93), 0.075, 0.06)], "tail4": [((0.04, 1.6, 2.93), (0.05, 1.4, 2.92), 0.06, 0.05)],
}
for q, k in (("l", -1), ("r", 1)):
    f = lambda p: tuple(np.array(p, float) * (k, 1, 1))
    seg["f_up_" + q] = [(f((0.95, 1.95, -1.15)), f((0.98, 1.45, -0.92)), 0.34, 0.27)]
    seg["f_lo_" + q] = [(f(JF[1]), f((0.95, 0.72, -1.16)), 0.25, 0.20)]
    seg["f_ft_" + q] = [(f(JF[2]), f((0.94, 0.28, -1.28)), 0.19, 0.20)]
    seg["f_to_" + q] = [(f((0.94, 0.14, -1.42)), f((0.94, 0.08, -1.62)), 0.20, 0.17)]
    seg["h_up_" + q] = [(f((0.78, 2.0, 1.55)), f((0.90, 1.52, 1.15)), 0.40, 0.29)]
    seg["h_lo_" + q] = [(f(JH[1]), f((0.88, 0.95, 1.65)), 0.23, 0.19)]
    seg["h_ft_" + q] = [(f(JH[2]), f((0.87, 0.3, 1.64)), 0.17, 0.17)]
    seg["h_to_" + q] = [(f((0.87, 0.14, 1.42)), f((0.87, 0.08, 1.30)), 0.18, 0.15)]
    seg["ear_" + q] = [(f((0.62, 2.54, -2.30)), f((1.15, 2.72, -2.0)), 0.10, 0.08)]


def side_only(name, p):
    if name.endswith("_l"):
        return smooth(0.12, -0.12, p[:, 0])
    if name.endswith("_r"):
        return smooth(-0.12, 0.12, p[:, 0])
    return None


W = soft_weights(lm, r2.weights(lv, seg, 0.055, side_only), 9)
slit = 1.545 + (lv[:, 2] + 2.74) * 0.215                         # height of the mouth line
jaw = smooth(-2.42, -2.86, lv[:, 2]) * smooth(0.02, -0.02, lv[:, 1] - slit)
jaw = np.maximum(jaw, (fld.near("jaw", lv) < 0.02) * smooth(0.0, -0.03, lv[:, 1] - slit) * smooth(-2.35, -2.75, lv[:, 2]))
jaw = lm.relax(jaw, 2)
jaw[(lv[:, 2] < -2.95) & (lv[:, 1] < slit)] = 1
jaw[(lv[:, 2] < -2.95) & (lv[:, 1] >= slit)] = 0
W *= (1 - jaw)[:, None]
W[:, r2.i["jaw"]] += jaw
bind(ob, r2, W, arm)
a = m.a
vcol(ob, np.stack([a["moss"][src], a["mouth"][src], a["plate"][src], np.ones(len(lv))], 1))

obs = [ob]
for nm, tubes, bone_name in (("tusks", low_tusks, "jaw"), ("tusks_up", up_tusks, "head"), ("teeth_up", [cone_teeth(top)], "head"), ("teeth_low", [cone_teeth(bottom)], "jaw")):
    o = with_uv(join_uv(tubes), nm)
    rigid(o, r2, bone_name, arm)
    obs.append(o)

# bristles: a crest from the brow to the withers, a beard, tufts on the elbows, the tail brush
hair = Hair(m, lm, W)
mv, hn = m.v, hair.n
FUR, MOSS = (0, 1, 2, 3), (4, 5, 6, 7)
crest = (np.abs(mv[:, 0]) < 0.26) & (mv[:, 1] > 2.35) & (mv[:, 2] < -1.3) & (mv[:, 2] > -2.95) & (hn[:, 1] > 0.3)
hair.add(crest, 0.040, 0.46, 0.085, 0.75, 0.25, (0, 0.1, 1), 11, FUR)
beard = (np.abs(mv[:, 0]) < 0.42) & (mv[:, 1] < 1.45) & (mv[:, 2] < -1.45) & (mv[:, 2] > -3.2) & (hn[:, 1] < -0.2) & (a["mouth"] < 0.1)
hair.add(beard, 0.050, 0.52, 0.085, 0.5, 0.9, (0, -0.4, 0.8), 12, FUR)
elbow = (mv[:, 2] > -0.75) & (mv[:, 2] < -0.2) & (mv[:, 1] < 1.75) & (mv[:, 1] > 1.15) & (np.abs(mv[:, 0]) > 0.7) & (hn[:, 2] > 0.1)
hair.add(elbow, 0.046, 0.42, 0.080, 0.3, 0.8, (0, -0.8, 0.5), 13, FUR)
belly = (mv[:, 1] < 1.35) & (np.abs(mv[:, 0]) < 0.85) & (mv[:, 2] > -1.0) & (mv[:, 2] < 1.0) & (hn[:, 1] < -0.35)
hair.add(belly, 0.085, 0.36, 0.085, 0.3, 0.9, (0, -0.4, 0.8), 14, FUR)
hair.add((mv[:, 2] > 2.75) & (mv[:, 1] < 1.72), 0.022, 0.48, 0.07, 0.25, 0.9, (0, -1, 0.1), 15, FUR)
# moss hanging in strands from the edge of the garden
edge = (a["moss"] > 0.30) & (a["moss"] < 0.85) & (hn[:, 1] < 0.62) & (mv[:, 1] > 1.7)
hair.add(edge, 0.075, 0.48, 0.12, 0.25, 0.9, (0, -1, 0.1), 16, MOSS)
chin = (near("cheek", "brow") < 0.03) & (hn[:, 1] < 0.1) & (mv[:, 1] < 1.95) & (mv[:, 2] < -2.3)
hair.add(chin, 0.062, 0.34, 0.09, 0.2, 0.9, (0, -1, 0.1), 17, MOSS)
obs.append(hair.object("hair", r2, arm))
o = with_uv(resin((0, 3.12, -0.78), (0.42, 0.30, 0.52), 4), "heart", False)      # sap core under the garden
rigid(o, r2, "chest", arm)
obs.append(o)

# the garden: a crooked shrub on the withers, ferns, sorrel and small white flowers around it
topm = (a["moss"] > 0.8) & (hn[:, 1] > 0.72)
pickt = lambda gap, seed, extra=True: m.scatter(gap, topm & extra, seed=seed)
plants = grow([
    ("bush_a", closest(m, [(0.10, 3.45, -0.95)]), 1.0, 1.0, 0.8), ("bush_b", closest(m, [(-0.42, 3.30, -0.35), (0.40, 3.05, 0.35)]), 0.9, 1.1, 0.6),
    ("fern_a", pickt(0.62, 3), 0.75, 1.15, 0.45), ("fern_b", pickt(0.48, 4), 0.7, 1.2, 0.4), ("sorrel_a", pickt(0.42, 5), 0.8, 1.3, 0.4),
    ("star_a", pickt(0.40, 6), 0.7, 1.1, 0.7), ("star_b", pickt(0.45, 7), 0.7, 1.1, 0.7), ("herb_a", pickt(0.85, 8), 0.7, 1.1, 0.8)], m, lm, W, r2)
log("plantes", len(plants))

LEG = lambda t, f: [{"bones": [f"{t}_up_{q}", f"{t}_lo_{q}", f"{t}_ft_{q}", f"{t}_to_{q}"], "front": f, "side": k} for q, k in (("l", -1), ("r", 1))]
info = {
    "name": NAME, "bones": rig_info(r2), "legs": LEG("f", True) + LEG("h", False),
    "spine": ["pelvis", "spine", "chest"], "neck": ["neck1", "neck2", "head"], "tail": ["tail1", "tail2", "tail3", "tail4"], "jaw": "jaw", "jaw_open": 0.62,
    "eyes": [{"at": EYE * (k, 1, 1), "r": EYE_R, "look": LOOK * (k, 1, 1), "bone": "head"} for k in (-1, 1)],
    "mouth": (0, 1.45, -3.75), "height": 3.5, "length": 7.0,
    "hits": [hit("head", "head", (0, 2.02, -2.85), 0.50), hit("head", "head", (0, 1.68, -3.45), 0.40), hit("head", "jaw", (0, 1.35, -3.1), 0.32)]
    + both("tusks", "jaw", (0.66, 1.42, -3.68), 0.30) + both("tusks", "jaw", (0.85, 2.0, -3.80), 0.28)
    + [hit("body", "neck1", (0, 2.1, -1.85), 0.85), hit("body", "chest", (0, 2.1, -0.75), 1.15), hit("body", "spine", (0, 2.0, 0.4), 1.15), hit("body", "pelvis", (0, 2.0, 1.55), 1.0),
       hit("bush", "chest", (0, 3.25, -0.75), 0.72), hit("bush", "chest", (0, 3.05, 0.15), 0.62), hit("heart", "chest", (0, 3.05, -0.75), 0.50), hit("tail", "tail3", (0, 1.8, 2.93), 0.28)]
    + both("legs", "f_up_", (0.98, 1.65, -1.0), 0.42) + both("legs", "f_lo_", (0.95, 0.95, -1.08), 0.32) + both("legs", "f_ft_", (0.94, 0.3, -1.3), 0.32)
    + both("legs", "h_up_", (0.88, 1.7, 1.45), 0.46) + both("legs", "h_lo_", (0.88, 1.05, 1.5), 0.30) + both("legs", "h_ft_", (0.87, 0.35, 1.6), 0.30),
    "circles": [{"bone": "chest", "at": (0, 0, -0.75), "r": 1.15}, {"bone": "pelvis", "at": (0, 0, 1.2), "r": 1.05}, {"bone": "head", "at": (0, 0, -3.0), "r": 0.6}],
    "plants": plants, "carve": [{"id": "head", "at": (0, 1.6, -3.2), "bone": "head"}, {"id": "back", "at": (0, 2.6, -0.4), "bone": "chest"}, {"id": "belly", "at": (0, 1.3, 0.5), "bone": "spine"}],
}
export(NAME, obs, arm, info)
