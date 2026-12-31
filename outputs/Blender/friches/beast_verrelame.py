"""Verrelame : fauve souple aux écailles de verre, queue en faux.

Silhouette de félin coureur (thorax profond, taille levrettée, omoplates saillantes, pattes digitigrades) dont la
fourrure est remplacée par des tuiles de verre poli. 2,3 m au garrot, 4,6 m du nez à la croupe, 3,9 m de queue.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beast_kit import *

NAME = "verrelame"
args = argv()
PREVIEW = "preview" in args
H = 0.0125 if PREVIEW else 0.0095

reset()
fld = Field((-0.95, -0.03, -3.05), (0.95, 2.95, 5.35), H)
A, C = fld.add, fld.cut
FAT = 1.25                                    # limbs: powerful rather than lanky


def L(pts, r, *a, **k):
    return Tube(pts, [q * FAT for q in r], *([[q * FAT for q in a[0]]] if a else []), **k)


# ---------------------------------------------------------------- trunk
A(Tube([(0, 1.92, 2.05), (0, 2.00, 1.55), (0, 2.04, 0.90), (0, 1.98, 0.20), (0, 1.88, -0.45), (0, 1.96, -0.98), (0, 2.16, -1.36), (0, 2.36, -1.66)],
       [0.18, 0.36, 0.345, 0.44, 0.485, 0.42, 0.33, 0.27],
       [(0.21, 0.21), (0.34, 0.35), (0.31, 0.32), (0.42, 0.54), (0.48, 0.65), (0.44, 0.55), (0.35, 0.39), (0.27, 0.28)], n=50), 0, "torso")
A(Ball((0, 1.56, -0.74), (0.25, 0.26, 0.40), axis=(0, 0.35, -1)), 0.14, "torso")                          # breastbone
A(Tube([(0, 2.36, 1.55), (0, 2.37, 0.7), (0, 2.38, -0.1), (0, 2.34, -0.7), (0, 2.44, -1.3), (0, 2.56, -1.75)], [0.05, 0.05, 0.05, 0.05, 0.05, 0.04]), 0.10, "ridge")
TAIL = [(0, 1.98, 1.95), (0, 1.80, 2.50), (0, 1.58, 3.08), (0, 1.47, 3.66), (0, 1.58, 4.22), (0, 1.90, 4.68), (0, 2.12, 4.90)]
A(Tube(TAIL, [0.170, 0.135, 0.108, 0.088, 0.074, 0.064, 0.058], n=46), 0.12, "tail")
for side_z, y0, y1 in ((-0.42, 1.95, 1.38), (-0.22, 1.98, 1.42), (-0.02, 1.98, 1.48), (0.18, 1.98, 1.56), (0.38, 1.98, 1.66)):      # ribs
    A(Tube([(0.40, y0, side_z + 0.05), (0.435, (y0 + y1) / 2, side_z), (0.33, y1, side_z - 0.10)], [0.022, 0.030, 0.018]), 0.05, "torso")

# ---------------------------------------------------------------- forelimb
A(L([(0.20, 2.46, -0.46), (0.34, 2.20, -0.74), (0.41, 1.80, -1.03)], [0.055, 0.105, 0.145], [0.16, 0.22, 0.17], up=(0, 0.45, 1)), 0.05, "arm")   # blade
A(L([(0.38, 2.08, -0.38), (0.45, 1.62, -0.46), (0.43, 1.25, -0.60)], [0.10, 0.145, 0.075]), 0.045, "arm")            # triceps
A(L([(0.41, 1.76, -1.06), (0.45, 1.46, -0.90), (0.435, 1.22, -0.70)], [0.150, 0.130, 0.085]), 0.045, "arm")          # biceps, upper arm
A(L([(0.435, 1.28, -0.62), (0.445, 1.02, -0.70), (0.43, 0.68, -0.82), (0.42, 0.46, -0.86)], [0.105, 0.112, 0.070, 0.070]), 0.04, "forearm")
A(L([(0.48, 1.16, -0.68), (0.49, 0.95, -0.76), (0.45, 0.62, -0.87)], [0.045, 0.058, 0.026]), 0.022, "forearm")       # extensor
A(L([(0.39, 1.20, -0.58), (0.39, 0.92, -0.65), (0.41, 0.58, -0.78)], [0.050, 0.055, 0.024]), 0.022, "forearm")       # flexor
A(Ball((0.42, 0.49, -0.85), (0.078, 0.085, 0.080)), 0.03, "forearm")
A(L([(0.42, 0.46, -0.86), (0.42, 0.28, -0.93), (0.42, 0.13, -1.01)], [0.074, 0.082, 0.105], [0.07, 0.075, 0.075], up=(0, 0, 1)), 0.03, "forefoot")
A(L([(0.375, 0.34, -0.80), (0.365, 0.24, -0.79)], [0.030, 0.022]), 0.02, "forefoot")                                  # dew pad
A(Ball((0.42, 0.075, -1.03), (0.105, 0.065, 0.115)), 0.025, "forefoot")                                                  # main pad
TF = [(0.325, -1.11, -0.055), (0.383, -1.20, -0.02), (0.457, -1.20, 0.02), (0.515, -1.11, 0.055)]
for x, z, a in TF:
    A(L([(0.42 + (x - 0.42) * 0.6, 0.17, -1.01), (x, 0.155, z), (x + a * 0.4, 0.085, z - 0.075), (x + a * 0.5, 0.05, z - 0.11)], [0.044, 0.048, 0.046, 0.030]), 0.014, "forefoot")

# ---------------------------------------------------------------- hind limb
A(L([(0.20, 2.18, 1.52), (0.34, 1.86, 1.38), (0.415, 1.42, 1.02)], [0.15, 0.185, 0.125], [0.27, 0.34, 0.20], up=(0, 0.35, 1)), 0.05, "thigh")
A(L([(0.27, 2.02, 1.86), (0.38, 1.66, 1.70), (0.42, 1.30, 1.38)], [0.115, 0.135, 0.070]), 0.045, "thigh")             # hamstring
A(Ball((0.43, 1.31, 0.93), (0.085, 0.10, 0.085)), 0.045, "thigh")                                                        # knee
A(L([(0.42, 1.32, 1.00), (0.43, 1.04, 1.32), (0.415, 0.74, 1.66)], [0.108, 0.105, 0.052]), 0.04, "shank")
A(L([(0.43, 1.14, 1.42), (0.42, 0.90, 1.66), (0.41, 0.72, 1.80)], [0.060, 0.034, 0.036]), 0.03, "shank")              # calf, tendon
A(Ball((0.41, 0.705, 1.755), (0.058, 0.070, 0.075)), 0.03, "shank")
A(L([(0.41, 0.70, 1.73), (0.41, 0.44, 1.63), (0.41, 0.17, 1.53)], [0.060, 0.062, 0.088], [0.062, 0.060, 0.070], up=(0, 0, 1)), 0.03, "hindfoot")
A(Ball((0.41, 0.07, 1.50), (0.095, 0.060, 0.105)), 0.025, "hindfoot")
TH = [(0.325, 1.425, -0.05), (0.378, 1.345, -0.02), (0.444, 1.345, 0.02), (0.497, 1.425, 0.05)]
for x, z, a in TH:
    A(L([(0.41 + (x - 0.41) * 0.6, 0.155, 1.52), (x, 0.142, z), (x + a * 0.4, 0.080, z - 0.07), (x + a * 0.5, 0.048, z - 0.10)], [0.040, 0.044, 0.042, 0.028]), 0.014, "hindfoot")

# ---------------------------------------------------------------- head: high skull, short square muzzle
A(Ball((0, 2.445, -1.88), (0.262, 0.200, 0.275)), 0.10, "skull")
A(Tube([(0, 2.375, -2.06), (0, 2.300, -2.27), (0, 2.250, -2.44)], [0.192, 0.165, 0.140], [(0.110, 0.120), (0.088, 0.098), (0.066, 0.078)], p=2.6), 0.055, "skull")
A(Tube([(0, 2.575, -1.98), (0, 2.478, -2.19), (0, 2.365, -2.40), (0, 2.325, -2.47)], [0.095, 0.074, 0.060, 0.052]), 0.040, "nasal")
A(Tube([(0.050, 2.492, -2.232), (0.112, 2.538, -2.206), (0.190, 2.592, -2.085), (0.246, 2.590, -1.915), (0.262, 2.54, -1.80)], [0.024, 0.036, 0.042, 0.036, 0.020]), 0.032, "brow")   # low at the nose, rising outwards: a scowl
A(Tube([(0.140, 2.350, -2.260), (0.236, 2.362, -2.085), (0.298, 2.385, -1.880), (0.250, 2.39, -1.72)], [0.028, 0.048, 0.056, 0.034]), 0.055, "cheek")
A(Ball((0.205, 2.245, -1.870), (0.118, 0.155, 0.165)), 0.075, "masseter")
A(Ball((0.080, 2.236, -2.410), (0.098, 0.082, 0.098)), 0.030, "muzzle")                                                    # whisker pads
A(Ball((0, 2.314, -2.505), (0.070, 0.036, 0.036)), 0.012, "nose")
C(Ball((0.033, 2.302, -2.548), (0.016, 0.013, 0.032), axis=(-0.6, 0.1, 1)), 0.006, "nostril")
C(Tube([(0, 2.285, -2.56), (0, 2.225, -2.545), (0, 2.18, -2.53)], [0.006, 0.007, 0.007]), 0.012, "philtrum")
A(Tube([(0, 2.235, -1.76), (0, 2.120, -1.98), (0, 2.075, -2.20), (0, 2.090, -2.37), (0, 2.105, -2.43)], [0.200, 0.172, 0.122, 0.088, 0.060], [(0.08, 0.10), (0.065, 0.085), (0.050, 0.062), (0.046, 0.054), (0.036, 0.042)], n=24), 0.024, "jaw")
C(Tube([(0, 2.222, -1.985), (0, 2.178, -2.13), (0, 2.158, -2.30), (0, 2.154, -2.48), (0, 2.154, -2.8)], [0.175, 0.190, 0.190, 0.190, 0.190], [0.006, 0.009, 0.010, 0.011, 0.016]), 0.006, "mouth")
C(Tube([(0, 2.206, -2.00), (0, 2.166, -2.18), (0, 2.150, -2.38)], [0.095, 0.085, 0.050], [0.036, 0.042, 0.024]), 0.012, "mouth")
A(Tube([(0, 2.146, -2.02), (0, 2.128, -2.18), (0, 2.130, -2.35)], [0.058, 0.055, 0.036], [0.020, 0.020, 0.013]), 0.004, "tongue")
EYE = np.array([0.132, 2.462, -2.150], F)
LOOK = unit(np.array([0.46, 0.02, -0.88], F))
EYE_R = 0.054
fld.eye(EYE, EYE_R, LOOK, up=(-0.42, 1, 0.2), width=1.16, opening=0.40, lid=1.42, k=0.030)
A(Tube([EYE + (-0.045, -0.030, -0.045), EYE + (-0.070, -0.090, -0.12)], [0.013, 0.007]), 0.012, "lid")                    # tear line
EAR = [(0.165, 2.560, -1.830), (0.235, 2.640, -1.745), (0.300, 2.690, -1.640), (0.340, 2.705, -1.545)]          # short, round, laid back
A(Tube(EAR, [0.100, 0.104, 0.078, 0.022], [0.050, 0.030, 0.020, 0.010], up=(0.62, -0.35, -0.70)), 0.030, "ear")
C(Tube([np.array(q) + (0.012, -0.004, -0.022) for q in EAR], [0.066, 0.076, 0.052, 0.012], [0.036, 0.027, 0.018, 0.008], up=(0.62, -0.35, -0.70)), 0.010, "earhole")
# neck strings
A(Tube([(0.15, 2.22, -1.62), (0.27, 1.98, -1.30), (0.26, 1.70, -1.02)], [0.050, 0.075, 0.055]), 0.035, "neckm")
for pts, dep, wid in (([(0.36, 2.30, -0.36), (0.47, 1.90, -0.30), (0.42, 1.45, -0.40)], 0.022, 0.022), ([(0.28, 2.15, 1.05), (0.40, 1.80, 0.95), (0.36, 1.50, 0.85)], 0.022, 0.022),
                      ([(0.33, 1.32, -0.56), (0.46, 1.30, -0.74), (0.52, 1.28, -0.60)], 0.012, 0.014), ([(0.35, 0.40, -0.90), (0.42, 0.38, -0.97), (0.49, 0.40, -0.90)], 0.008, 0.010)):
    fld.fold(Tube(pts, [0.004] * len(pts), n=20), dep, wid)

m = fld.mesh()
m.refine(np.min([fld.near(k, m.v) for k in ("skull", "jaw", "cheek", "muzzle", "nasal", "brow")], 0) < 0.06)

# ---------------------------------------------------------------- masks
v, n = m.v, m.normals()
near = lambda *names: np.min([fld.near(k, v) for k in names], 0)
ax = np.abs(v[:, 0])
d_head = near("skull", "jaw", "cheek", "brow")
head = 1 - smooth(0.0, 0.16, d_head)
foot = 1 - smooth(0.0, 0.10, near("forefoot", "hindfoot"))
limb = 1 - smooth(0.02, 0.10, near("forearm", "shank", "forefoot", "hindfoot"))
mouthd = near("mouth")
inside = (1 - smooth(0.0, 0.016, mouthd)) * (v[:, 2] < -1.95) * (v[:, 2] > -2.52)
pad = (1 - smooth(0.02, 0.06, v[:, 1])) * foot
eyed = near("lid")
lips = (1 - smooth(0.004, 0.022, mouthd)) * (v[:, 2] < -1.95)
belly = smooth(0.35, -0.35, n[:, 1]) * smooth(0.40, 0.22, ax) * (1 - head) * (v[:, 1] > 1.2) * smooth(-1.0, -0.35, v[:, 2])
inner = smooth(0.0, 0.4, -np.sign(v[:, 0]) * n[:, 0]) * smooth(1.75, 1.4, v[:, 1]) * (1 - head)
bare = np.clip(np.maximum.reduce([inside, lips * 0.9, pad, 1 - smooth(0.0, 0.012, eyed), belly * 0.85, inner * 0.8, 1 - smooth(0.0, 0.02, near("nose", "nostril")), 1 - smooth(0.0, 0.012, near("earhole"))]), 0, 1)
bare = m.relax(bare, 2)
# flow of the tiles: nose to tail on the trunk, downwards on the limbs
trunk_tail = Tube([(0, 2.2, -2.7), (0, 2.4, -2.0), (0, 2.1, -1.3), (0, 1.9, -0.3), (0, 2.0, 1.2), (0, 1.95, 2.1), (0, 1.58, 3.08), (0, 1.58, 4.22), (0, 2.12, 4.9)], [0.1] * 9, n=60)
_, tt = trunk_tail.param(v)
flow = trunk_tail.tangent(tt)
lw = smooth(1.95, 1.35, v[:, 1]) * (np.maximum(0, 1 - near("arm", "forearm", "forefoot", "thigh", "shank", "hindfoot") / 0.08)) * (1 - head)
flow = unit(flow * (1 - lw[:, None]) + np.array([0, -1.0, 0.25], F) * lw[:, None])
flow = unit(m.relax(flow, 6))

# ---------------------------------------------------------------- glass tiles
low = fbm(v, 0.9, 3)
size = 0.056 + 0.046 * smooth(1.55, 2.25, v[:, 1] + 0.2 * low) * smooth(-0.3, 0.6, n[:, 1] + 0.7)
size = np.where(v[:, 2] > 2.0, 0.095 * smooth(5.6, 2.0, v[:, 2]) + 0.030, size)
size = size * (1 - 0.42 * limb) * (1 - 0.60 * head) * (1 - 0.45 * foot)
size = np.maximum(m.relax(size, 8), 0.027)
mask = bare < 0.45
idx = m.scatter(size * 0.80, mask, seed=8, limit=26000)
log("tuiles", len(idx))


def tile(u, w, r):
    """Pointed shield with a keel and bevelled edges, rising towards its free tip."""
    lim = np.where(u > 0, np.sqrt(np.clip(1 - np.clip(u / 0.98, 0, 1)**1.7, 0, 1)) * 0.80, 0.80 * np.sqrt(np.clip(1 - (u / 0.95)**2, 0, 1)))
    q = np.abs(w) / np.maximum(lim, 1e-3)
    body = 1 - smooth(0.90, 1.0, q)
    keel = (1 - q) * 0.055
    bevel = -0.075 * smooth(0.55, 1.0, q)
    h = (0.15 + 0.13 * (u + 0.7) / 1.7 + keel + bevel + 0.05 * (r[1] - 0.5) * w + 0.03 * r[2]) * body
    return np.where(q < 1, h, 0), np.clip(1 - q, 0, 1) * body


hs, es, rs = m.stamp(idx, flow, size * 1.02, tile, reach=1.0)
m.push(hs * (1 - bare) * (0.95 + 0.75 * head + 0.3 * foot) - 0.004 * (hs <= 0) * (1 - bare))
v = m.v
wr = ridged(v, 14.0, 3)
m.push(bare * (1 - inside) * -0.0035 * smooth(0.76, 0.96, wr))
glass = np.clip((hs > 0) * (1 - bare), 0, 1)
cavity = np.clip(0.5 + m.cavity(8) * 80, 0, 1)
m.a.update(glass=glass, edge=es, rnd=rs, bare=bare, mouth=np.clip(inside, 0, 1), cavity=cavity, dorsal=n[:, 1] * 0.5 + 0.5, lips=lips, lids=1 - smooth(0, 0.012, eyed),
           along=tt, tongue=1 - smooth(0.0, 0.01, near("tongue")), height=v[:, 1], headm=head, nose=1 - smooth(0, 0.012, near("nose")), tailm=smooth(2.0, 4.6, v[:, 2]))
hi = m.object("high")

# ---------------------------------------------------------------- material
N = Nodes("skin")
hide_c, hide_h = N.surface("Rock016", 0.55, (0.062, 0.060, 0.062), 0.15, 0.9, warp=0.05)
fine_c, fine_h = N.surface("Leather030", 0.22, (0.070, 0.064, 0.062), 0.1, 1.0)
skin_c = N.mix(hide_c, fine_c, 0.45)
skin_c = N.mix(skin_c, (0.17, 0.140, 0.122), N.mul(N.step(N.attr("dorsal"), 0.35, 0.05), 0.55))
skin_c = N.mix(skin_c, (0.095, 0.060, 0.055), N.mul(N.attr("lips"), 0.6))
rnd = N.attr("rnd")
edge = N.attr("edge")
# smoked bottle glass, darker along the spine; the bevels catch the light
deep = N.mix((0.040, 0.062, 0.060), (0.082, 0.120, 0.112), N.step(N.attr("dorsal"), 0.75, 0.25))
deep = N.mix(deep, (0.185, 0.225, 0.200), N.mul(N.step(N.attr("dorsal"), 0.42, 0.05), 0.7))
deep = N.mix(deep, (0.150, 0.200, 0.182), N.mul(N.step(rnd, 0.45, 1.0), 0.65))
deep = N.mix(deep, (0.085, 0.070, 0.046), N.mul(N.step(N.noise(1.1, 3, offset=2.0), 0.54, 0.66), 0.35))
band = N.step(N.math("SINE", N.add(N.mul(N.attr("along"), 88.0), N.mul(N.noise(2.2, 3, offset=9.0), 7.0))), 0.45, 0.80)
deep = N.mix(deep, (0.010, 0.015, 0.017), N.mul(band, N.mul(N.step(N.attr("dorsal"), 0.35, 0.7), 0.70)))
rim = N.step(edge, 0.30, 0.06)
gl = N.mix(deep, (0.44, 0.52, 0.47), N.mul(rim, 0.85))
scr = N.step(N.noise(26, 5, 0.7), 0.60, 0.72)
gl = N.mix(gl, (0.30, 0.34, 0.31), N.mul(scr, 0.25))
gmask = N.attr("glass")
col = N.mix(skin_c, gl, gmask)
col = N.mix(col, (0.014, 0.014, 0.015), N.mul(N.step(N.attr("cavity"), 0.56, 0.95), 0.85))
hgt = N.mixf(N.add(N.mul(hide_h, 0.6), N.mul(fine_h, 0.5)), N.mul(N.noise(60, 3), 0.05), gmask)
mt = N.attr("mouth")
flesh = N.mix((0.13, 0.045, 0.045), (0.30, 0.13, 0.125), N.noise(18.0, 4))
flesh = N.mix(flesh, (0.36, 0.17, 0.16), N.attr("tongue"))
col = N.mix(col, flesh, mt)
col = N.mix(col, (0.030, 0.026, 0.027), N.mul(N.attr("nose"), 0.9))
col = N.mix(col, (0.022, 0.020, 0.021), N.mul(N.attr("lids"), 0.85))
rough = N.mixf(0.62, N.add(0.20, N.add(N.mul(scr, 0.25), N.add(N.mul(N.noise(5, 4), 0.22), N.mul(N.attr("headm"), 0.12)))), gmask)
rough = N.mixf(rough, 0.45, mt)
rough = N.mixf(rough, 0.35, N.attr("nose"))
glow = N.mul(N.mul(N.sub(1.0, gmask), N.sub(1.0, N.attr("bare"))), N.step(N.attr("dorsal"), 0.3, 0.6))
hi.data.materials.append(N.finish(col, hgt, rough, glow, bump=0.006))

# ---------------------------------------------------------------- glass: crest, dorsal shards, tail scythe, fangs, claws
rng = np.random.default_rng(5)


def twin(fn, items):
    out = []
    for it in items:
        for k in (1, -1):
            out.append(fn(*[np.array(p, F) * (k, 1, 1) if np.ndim(p) else p for p in it]))
    return out


def blade(pts, width, thick, sides=6):
    """Curved glass sabre: flat pointed section."""
    return tube_mesh(pts, width, sides, 6 * (len(pts) - 1), flat=thick)


crest = []                                      # five long blades swept back from the crown
for i, (a, L, y) in enumerate([(0.10, 0.74, 2.655), (0.30, 0.86, 2.640), (0.62, 0.66, 2.585)]):
    b = np.array([0.02 + 0.17 * np.sin(a), y, -1.74 + 0.04 * i], F)
    tip = b + unit(np.array([np.sin(a) * 0.55, 0.52 - 0.12 * i, 1.0], F)) * L
    for k in (1, -1):
        crest.append(shard(b * (k, 1, 1), tip * (k, 1, 1), 0.050 - 0.004 * i, 5, seed=20 + i * 2 + k, waist=0.45))
mn, vz, vy = m.normals(), m.v[:, 2], m.v[:, 1]
mane_m = (vz < -0.42) & (vz > -1.66) & (vy > 1.72 - 0.10 * (vz + 1.0)) & (mn[:, 1] > -0.35) & (near("ear", "arm") > 0.02) & (np.abs(m.v[:, 0]) < 0.62) & (near("skull") > 0.02)
spine = []
for q, i in enumerate(m.scatter(0.105, mane_m, seed=9)):
    c0, nn = m.v[i], mn[i]
    t = smooth(-1.70, -0.45, c0[2])
    L = (0.30 + 0.42 * np.sin(np.pi * min(1.0, 0.25 + 0.75 * t))) * rng.uniform(0.75, 1.15) * (0.55 + 0.45 * smooth(-0.3, 0.6, nn[1]))
    d = unit(flow[i] * 1.0 + nn * rng.uniform(0.34, 0.56) + np.array([0, 0.12, 0], F) + rng.normal(0, 0.07, 3))
    spine.append(shard(c0 - nn * 0.03, c0 + d * L, 0.024 + 0.050 * L, 5, seed=100 + q, waist=0.42))
for q, z in enumerate((-0.22, 0.06, 0.34, 0.62, 0.90, 1.18, 1.46, 1.72)):          # low keels along the back
    y = float(np.max(m.v[(np.abs(vz - z) < 0.03) & (np.abs(m.v[:, 0]) < 0.05), 1]))
    L = 0.40 - 0.028 * q
    spine.append(shard((rng.normal(0, 0.01), y - 0.04, z), (rng.normal(0, 0.03), y + L * 0.36, z + L * 0.95), 0.026 + 0.05 * L, 5, seed=300 + q, waist=0.42))
log("lames", len(spine))
tail_sp = []
for i, z in enumerate(np.linspace(2.25, 4.45, 9)):
    t = (z - 2.25) / 2.2
    y = float(np.max(m.v[(np.abs(vz - z) < 0.03) & (np.abs(m.v[:, 0]) < 0.03), 1]))
    L = 0.30 - 0.06 * t
    tail_sp.append(shard((0, y - 0.03, z), (rng.normal(0, 0.03), y + L * (0.36 + 0.25 * t), z + L * 0.93), 0.034 - 0.008 * t, 5, seed=300 + i))
# the scythe: one long backswept blade and its counter-hook
scy = [blade([(0, 1.98, 4.76), (0, 2.22, 5.00), (0, 2.62, 5.22), (0, 3.08, 5.22), (0, 3.46, 5.00)], [0.070, 0.150, 0.165, 0.112, 0.008], 0.15, 8),
       blade([(0, 2.10, 4.92), (0, 2.08, 5.20), (0, 1.94, 5.44), (0, 1.72, 5.56)], [0.050, 0.078, 0.060, 0.005], 0.17, 8)]
for k in (1, -1):
    scy.append(shard((0.03 * k, 2.02, 4.82), (0.24 * k, 2.34, 5.16), 0.034, 5, seed=330 + k))

three = lambda a, b, r: (a, b, r)
fangs_u = twin(three, [((0.076, 2.200, -2.412), (0.090, 1.985, -2.402), 0.0200), ((0.036, 2.178, -2.470), (0.037, 2.132, -2.478), 0.0095), ((0.013, 2.178, -2.480), (0.013, 2.138, -2.488), 0.0085),
                       ((0.104, 2.222, -2.30), (0.110, 2.118, -2.298), 0.0140), ((0.120, 2.230, -2.21), (0.126, 2.122, -2.206), 0.0150), ((0.132, 2.240, -2.12), (0.138, 2.140, -2.115), 0.0135)])
fangs_l = twin(three, [((0.052, 2.122, -2.400), (0.058, 2.240, -2.440), 0.0165), ((0.022, 2.126, -2.430), (0.022, 2.170, -2.448), 0.0085),
                       ((0.088, 2.095, -2.26), (0.094, 2.186, -2.262), 0.0130), ((0.104, 2.092, -2.17), (0.110, 2.194, -2.168), 0.0140)])
claws = []
for (T, foot_name) in ((TF, "f"), (TH, "h")):
    for x, z, a in T:
        dz = -0.115 if T is TF else -0.105
        claws.append((np.array([x + a * 0.5, 0.062, z + dz + 0.015], F), np.array([x + a * 0.75, 0.012, z + dz - 0.085], F), 0.0185, foot_name))

views = {
    "side": ((-8.6, 1.7, 1.35), (0, 1.35, 1.35), 50), "q": ((-3.0, 1.75, -4.7), (0, 1.4, -0.4), 50),
    "head": ((-0.95, 2.45, -3.35), (0, 2.36, -1.95), 45), "back": ((2.9, 2.5, 4.4), (0, 1.5, 0.6), 55),
}
if PREVIEW:
    eye_ball(EYE, EYE_R, (0.30, 0.22, 0.06))
    gm = bpy.data.materials.new("glass")
    gm.use_nodes = True
    b = gm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.45, 0.66, 0.60, 1)
    b.inputs["Transmission Weight"].default_value = 0.85
    b.inputs["Roughness"].default_value = 0.08
    for t in crest + spine + tail_sp + scy + [cone_teeth(fangs_u), cone_teeth(fangs_l), cone_teeth([c[:3] for c in claws], bend=(0, -0.2, 0))]:
        o = t.object("g", smooth_shade=False)
        o.data.materials.append(gm)
    preview(NAME, args[-1], views, args[1])

# ---------------------------------------------------------------- rig
rig = Rig()
rig.add("pelvis", (0, 2.00, 1.45))
rig.add("spine", (0, 2.05, 0.65), "pelvis")
rig.add("chest", (0, 2.02, -0.20), "spine")
rig.add("neck1", (0, 2.02, -0.98), "chest")
rig.add("neck2", (0, 2.18, -1.32), "neck1")
rig.add("head", (0, 2.36, -1.64), "neck2", tail=(0, 2.30, -2.4))
rig.add("jaw", (0, 2.235, -1.82), "head", tail=(0, 2.10, -2.4))
rig.side("ear", (0.165, 2.565, -1.83), "head", tail=(0.33, 2.70, -1.56))
for i, p in enumerate(TAIL[:6]):
    rig.add(f"tail{i + 1}", p, f"tail{i}" if i else "pelvis", tail=TAIL[6] if i == 5 else None)
JF = [(0.40, 1.76, -1.02), (0.435, 1.25, -0.62), (0.42, 0.49, -0.85), (0.42, 0.13, -1.06)]
JH = [(0.30, 1.98, 1.42), (0.425, 1.33, 0.96), (0.41, 0.71, 1.75), (0.41, 0.13, 1.46)]
for tag, J, par in (("f", JF, "chest"), ("h", JH, "pelvis")):
    rig.side(tag + "_up", J[0], par)
    rig.side(tag + "_lo", J[1], tag + "_up")
    rig.side(tag + "_ft", J[2], tag + "_lo")
    rig.side(tag + "_to", J[3], tag + "_ft", tail=np.array(J[3]) + (0, 0, -0.15))
seg = {
    "pelvis": [((0, 1.98, 1.95), (0, 2.0, 1.15), 0.24, 0.34)], "spine": [((0, 2.02, 1.0), (0, 2.02, 0.25), 0.33, 0.39)], "chest": [((0, 1.95, 0.05), (0, 1.86, -0.85), 0.42, 0.44)],
    "neck1": [((0, 2.0, -1.0), (0, 2.14, -1.28), 0.42, 0.35)], "neck2": [((0, 2.20, -1.36), (0, 2.32, -1.58), 0.32, 0.27)], "head": [((0, 2.44, -1.84), (0, 2.24, -2.42), 0.24, 0.10)],
}
for i in range(6):
    a, b = TAIL[i], TAIL[i + 1]
    seg[f"tail{i + 1}"] = [(a, b, 0.17 - 0.022 * i, 0.15 - 0.022 * i)]
for q, k in (("l", -1), ("r", 1)):
    f = lambda p: tuple(np.array(p, float) * (k, 1, 1))
    seg["ear_" + q] = [(f((0.215, 2.62, -1.77)), f((0.32, 2.70, -1.58)), 0.075, 0.03)]
    seg["f_up_" + q] = [(f((0.42, 1.72, -0.92)), f((0.44, 1.34, -0.66)), 0.16, 0.11)]
    seg["f_lo_" + q] = [(f((0.435, 1.20, -0.63)), f((0.42, 0.58, -0.82)), 0.11, 0.075)]
    seg["f_ft_" + q] = [(f((0.42, 0.46, -0.86)), f((0.42, 0.22, -0.96)), 0.075, 0.085)]
    seg["f_to_" + q] = [(f((0.42, 0.10, -1.08)), f((0.42, 0.06, -1.25)), 0.10, 0.08)]
    seg["h_up_" + q] = [(f((0.33, 1.86, 1.42)), f((0.41, 1.42, 1.08)), 0.22, 0.14)]
    seg["h_lo_" + q] = [(f((0.42, 1.26, 1.05)), f((0.41, 0.80, 1.62)), 0.11, 0.06)]
    seg["h_ft_" + q] = [(f((0.41, 0.68, 1.73)), f((0.41, 0.25, 1.56)), 0.065, 0.075)]
    seg["h_to_" + q] = [(f((0.41, 0.10, 1.43)), f((0.41, 0.06, 1.28)), 0.09, 0.07)]


def label(c):
    s = (c[:, 0] > 0).astype(int)
    q = lambda *k: np.min([fld.near(i, c) for i in k], 0)
    dh, df, dhn = q("skull", "jaw", "cheek", "brow", "muzzle", "masseter"), q("arm", "forearm", "forefoot"), q("thigh", "shank", "hindfoot")
    out = s.copy()
    tl = c[:, 2] > 2.02
    out[tl] = 2 + s[tl]
    front = (df < 0.03) & (c[:, 1] < 1.45) & (c[:, 2] < 0)
    hind = (dhn < 0.03) & (c[:, 1] < 1.45) & (c[:, 2] > 0)
    for k, (mk, xc) in enumerate(((front, 0.43), (hind, 0.415))):
        ins = np.abs(c[:, 0]) < xc
        out[mk] = (4 + k * 4 + 2 * s + ins)[mk]
        sole = mk & (c[:, 1] < 0.04)
        out[sole] = (20 + k * 2 + s)[sole]
    hd = (dh < 0.03) & (c[:, 2] < -1.70)
    out[hd] = 12 + s[hd]
    slit_y = np.interp(-c[:, 2], [1.985, 2.13, 2.30, 2.48], [2.222, 2.178, 2.158, 2.154])
    jw = hd & (c[:, 1] < slit_y) & (c[:, 2] < -1.95) & (fld.near("jaw", c) < 0.02)
    out[jw] = 14 + s[jw]
    out[fld.near("mouth", c) < 0.008] = 16
    return out


def fix(lm, W):
    lv = lm.v
    slit = np.interp(-lv[:, 2], [1.85, 1.985, 2.13, 2.30, 2.48], [2.26, 2.222, 2.178, 2.158, 2.154])
    j = smooth(-1.80, -2.06, lv[:, 2]) * smooth(0.012, -0.012, lv[:, 1] - slit)
    j = lm.relax(j, 2)
    j[(lv[:, 2] < -2.09) & (lv[:, 1] < slit)] = 1
    j[(lv[:, 2] < -2.09) & (lv[:, 1] >= slit)] = 0
    W = W * (1 - j)[:, None]
    W[:, rig.i["jaw"]] += j
    return W


a = m.a
flank = np.exp(-((m.v[:, 2] - 0.1) / 0.55)**2) * smooth(0.18, 0.36, np.abs(m.v[:, 0])) * smooth(1.3, 1.6, m.v[:, 1])
detail = np.clip(np.maximum(1 - smooth(0.03, 0.30, d_head), 0.6 * foot) * 0.9 + 0.1, 0, 1)
ob, lm, W, arm = assemble(NAME, m, hi, N, 38000, detail, label, lambda c: 1.0 + 0.9 * (1 - smooth(0.0, 0.25, np.min([fld.near(k, c) for k in ("skull", "jaw", "cheek")], 0))),
                          rig, seg, 0.030, 9, extrude=0.010, ray=0.030, fix=fix, vertex=lambda s: np.stack([np.zeros(len(s)), a["mouth"][s], a["glass"][s], flank[s]], 1), ao_dist=0.6)
obs = [ob]


def attach(name, meshes, bones, smooth_shade=False):
    """One object; each piece follows its own bone."""
    j = join_uv(meshes)
    o = with_uv(j, name, smooth_shade)
    w = np.zeros((len(j.v), len(rig.j)), F)
    off = 0
    for q, b in zip(meshes, bones if isinstance(bones, list) else [bones] * len(meshes)):
        w[off:off + len(q.v), rig.i[b]] = 1
        off += len(q.v)
    bind(o, rig, w, arm)
    obs.append(o)


def bone_z(z):
    names = ["neck2", "neck1", "chest", "spine", "pelvis"]
    return names[int(np.searchsorted([-1.30, -0.92, -0.02, 0.85], z))]


attach("crest", crest, "head")
attach("crystals", spine, [bone_z(float(q.v[:, 2].min()) + 0.05) for q in spine])
attach("tail_spikes", tail_sp, [f"tail{1 + int(np.searchsorted([2.50, 3.08, 3.66, 4.22], q.v[:, 2].min() + 0.05))}" for q in tail_sp])
attach("tail_blade", scy, "tail6")
attach("teeth_up", [cone_teeth(fangs_u, bend=(0, 0, -0.10))], "head", True)
attach("teeth_low", [cone_teeth(fangs_l, bend=(0, 0, 0.10))], "jaw", True)
cl, cb = [], []
for b0, t0, r, tag in claws:
    for q, k in (("l", -1), ("r", 1)):
        cl.append(cone_teeth([(b0 * (k, 1, 1), t0 * (k, 1, 1), r)], bend=(0, -0.25, 0)))
        cb.append(f"{tag}_to_{q}")
attach("claws", cl, cb, True)

LEG = lambda t, f: [{"bones": [f"{t}_up_{q}", f"{t}_lo_{q}", f"{t}_ft_{q}", f"{t}_to_{q}"], "front": f, "side": k} for q, k in (("l", -1), ("r", 1))]
export(NAME, obs, arm, {
    "name": NAME, "bones": rig_info(rig), "legs": LEG("f", True) + LEG("h", False),
    "spine": ["pelvis", "spine", "chest"], "neck": ["neck1", "neck2", "head"], "tail": [f"tail{i + 1}" for i in range(6)], "jaw": "jaw", "jaw_open": 0.85,
    "eyes": [{"at": EYE * (k, 1, 1), "r": EYE_R, "look": LOOK * (k, 1, 1), "bone": "head"} for k in (-1, 1)],
    "mouth": (0, 2.16, -2.50), "height": 2.5, "length": 4.7,
    "hits": [hit("head", "head", (0, 2.44, -1.92), 0.32), hit("head", "head", (0, 2.24, -2.32), 0.23), hit("crest", "head", (0, 2.86, -1.42), 0.32),
             hit("body", "neck1", (0, 2.08, -1.25), 0.42), hit("body", "chest", (0, 1.88, -0.55), 0.60), hit("body", "spine", (0, 1.98, 0.45), 0.50), hit("body", "pelvis", (0, 1.98, 1.45), 0.48),
             hit("crystals", "chest", (0, 2.52, -0.62), 0.42), hit("crystals", "neck1", (0, 2.55, -1.12), 0.36), hit("crystals", "spine", (0, 2.42, 0.45), 0.26),
             hit("tail", "tail2", (0, 1.72, 2.75), 0.24), hit("tail", "tail4", (0, 1.52, 3.9), 0.26), hit("tail", "tail6", (0, 2.55, 5.1), 0.46)]
    + both("legs", "f_up_", (0.42, 1.55, -0.80), 0.24) + both("legs", "f_lo_", (0.43, 0.90, -0.74), 0.20) + both("legs", "f_ft_", (0.42, 0.25, -0.98), 0.20)
    + both("legs", "h_up_", (0.37, 1.70, 1.35), 0.30) + both("legs", "h_lo_", (0.42, 1.0, 1.40), 0.20) + both("legs", "h_ft_", (0.41, 0.35, 1.58), 0.18),
    "circles": [{"bone": "chest", "at": (0, 0, -0.6), "r": 0.62}, {"bone": "pelvis", "at": (0, 0, 1.2), "r": 0.55}, {"bone": "head", "at": (0, 0, -2.1), "r": 0.35}],
    "carve": [{"id": "head", "at": (0, 2.2, -2.2), "bone": "head"}, {"id": "flank", "at": (0, 1.9, 0.2), "bone": "chest"}, {"id": "rump", "at": (0, 1.9, 1.5), "bone": "pelvis"}],
    "sever": "tail3", "plants": [],
})
