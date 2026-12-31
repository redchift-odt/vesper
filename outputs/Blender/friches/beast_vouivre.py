"""Vouivre des toits : anguille d'orage ailée.

Charpente de grand ptérosaure (ailes portées par un bras puissant, appui au sol sur les poignets), peau lisse gris perle
et vert-de-gris, cou de serpent, gemme d'orage au front, barbillons. 14 m d'envergure, 10,5 m du museau au gouvernail.
Pose de liaison ailes déployées ; le jeu les replie.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beast_kit import *

NAME = "vouivre"
args = argv()
PREVIEW = "preview" in args
H = 0.0185 if PREVIEW else 0.0135

reset()
fld = Field((-2.85, -0.05, -3.95), (2.85, 3.95, 6.35), H)
A, C = fld.add, fld.cut

# ---------------------------------------------------------------- trunk, neck, tail
NECK = [(0, 2.36, -0.95), (0, 2.62, -1.40), (0, 2.96, -1.78), (0, 3.22, -2.16), (0, 3.34, -2.52)]
TAIL = [(0, 1.98, 1.75), (0, 1.80, 2.45), (0, 1.62, 3.20), (0, 1.52, 3.95), (0, 1.55, 4.70), (0, 1.66, 5.40), (0, 1.76, 6.05)]
A(Tube([(0, 1.98, 1.95), (0, 2.06, 1.40), (0, 2.14, 0.70), (0, 2.20, 0.0), (0, 2.26, -0.55)] + NECK,
       [0.16, 0.30, 0.31, 0.42, 0.47, 0.35, 0.245, 0.205, 0.190, 0.185],
       [(0.18, 0.18), (0.27, 0.30), (0.26, 0.32), (0.34, 0.48), (0.40, 0.58), (0.33, 0.42), (0.245, 0.275), (0.205, 0.235), (0.19, 0.215), (0.18, 0.19)], n=70), 0, "torso")
A(Ball((0, 1.86, -0.36), (0.20, 0.26, 0.62), axis=(0, 0.25, -1)), 0.20, "torso")                                        # keel
A(Tube(TAIL, [0.170, 0.140, 0.112, 0.088, 0.066, 0.046, 0.022], [(0.18, 0.18), (0.155, 0.15), (0.13, 0.12), (0.105, 0.095), (0.08, 0.07), (0.055, 0.05), (0.022, 0.022)], n=50), 0.12, "tail")
for z in np.linspace(-0.45, 0.75, 7):                                                                                     # ribs under the skin
    A(Tube([(0.38 - 0.04 * abs(z), 2.28, z + 0.06), (0.42 - 0.07 * abs(z), 2.02, z), (0.28, 1.78, z - 0.10)], [0.018, 0.026, 0.014]), 0.05, "torso")
A(Tube([(0, 2.62, -0.62), (0, 2.52, 0.1), (0, 2.42, 0.8), (0, 2.28, 1.5)], [0.05] * 4), 0.08, "ridge")

# ---------------------------------------------------------------- wing arm, spread
SH, EL, WR = np.array([0.40, 2.36, -0.55], F), np.array([1.36, 2.46, -0.10], F), np.array([2.62, 2.50, -0.72], F)
A(Tube([(0.05, 2.28, -0.30), (0.42, 2.38, -0.48), (0.78, 2.42, -0.36)], [0.24, 0.23, 0.17], [0.20, 0.20, 0.17], up=(0, 1, 0)), 0.10, "arm")      # deltoid, pectoral
A(Tube([(0.10, 2.00, -0.62), (0.48, 2.20, -0.62), (0.86, 2.36, -0.40)], [0.20, 0.17, 0.10]), 0.09, "arm")
A(Tube([SH, (0.90, 2.43, -0.31), EL], [0.150, 0.165, 0.112]), 0.05, "arm")
A(Ball(EL, (0.120, 0.105, 0.115)), 0.05, "arm")
A(Tube([EL, (1.80, 2.50, -0.33), (2.25, 2.51, -0.56), WR], [0.112, 0.122, 0.085, 0.074]), 0.05, "arm")
A(Tube([(1.40, 2.44, 0.02), (1.86, 2.46, -0.24), (2.44, 2.48, -0.60)], [0.050, 0.062, 0.030]), 0.035, "arm")
A(Ball(WR, (0.096, 0.088, 0.096)), 0.04, "hand")
A(Tube([WR, WR + (0.17, -0.01, -0.10)], [0.080, 0.062]), 0.03, "hand")
for i, (dx, dz) in enumerate(((0.02, -0.24), (0.13, -0.25), (0.23, -0.20))):                                             # three walking fingers
    A(Tube([WR + (0.05, -0.02, -0.05), WR + (dx, -0.05, dz * 0.75), WR + (dx * 1.2, -0.11, dz * 1.15)], [0.042, 0.038, 0.028]), 0.018, "hand")

# ---------------------------------------------------------------- hind limb
A(Tube([(0.16, 2.12, 1.52), (0.33, 1.82, 1.30), (0.44, 1.36, 0.92)], [0.17, 0.215, 0.135], [0.27, 0.33, 0.19], up=(0, 0.3, 1)), 0.07, "thigh")
A(Ball((0.45, 1.30, 0.87), (0.090, 0.10, 0.09)), 0.05, "thigh")
A(Tube([(0.45, 1.32, 0.92), (0.44, 1.00, 1.18), (0.42, 0.64, 1.44)], [0.140, 0.128, 0.070]), 0.04, "shank")
A(Tube([(0.45, 1.12, 1.20), (0.43, 0.84, 1.42), (0.42, 0.62, 1.52)], [0.056, 0.032, 0.036]), 0.03, "shank")
A(Tube([(0.42, 0.63, 1.45), (0.42, 0.36, 1.35), (0.42, 0.13, 1.26)], [0.080, 0.074, 0.088]), 0.03, "foot")
TOES = [(0.27, 0.92, -0.10), (0.42, 0.84, 0.0), (0.57, 0.92, 0.10)]
for x, z, a in TOES:
    A(Tube([(0.42 + (x - 0.42) * 0.3, 0.14, 1.24), ((x + 0.42) / 2, 0.11, (z + 1.22) / 2), (x, 0.075, z), (x + a * 0.3, 0.045, z - 0.06)], [0.062, 0.056, 0.054, 0.036]), 0.016, "foot")
A(Tube([(0.42, 0.14, 1.28), (0.41, 0.09, 1.42), (0.41, 0.05, 1.50)], [0.046, 0.038, 0.026]), 0.016, "foot")

# ---------------------------------------------------------------- head: low wide skull, eel lips, storm gem
A(Ball((0, 3.40, -2.72), (0.225, 0.165, 0.30)), 0.10, "skull")
A(Tube([(0, 3.37, -2.86), (0, 3.31, -3.12), (0, 3.245, -3.40), (0, 3.215, -3.62)], [0.205, 0.165, 0.145, 0.105], [(0.105, 0.125), (0.080, 0.095), (0.066, 0.075), (0.050, 0.058)], n=30, p=2.5), 0.06, "skull")
A(Tube([(0.055, 3.49, -2.86), (0.070, 3.405, -3.12), (0.066, 3.325, -3.40), (0.048, 3.270, -3.58)], [0.034, 0.030, 0.028, 0.022]), 0.030, "nasal")
A(Tube([(0.080, 3.500, -3.05), (0.172, 3.498, -2.965), (0.232, 3.470, -2.78), (0.215, 3.44, -2.58)], [0.028, 0.045, 0.045, 0.028]), 0.030, "brow")
A(Tube([(0.140, 3.30, -3.08), (0.215, 3.315, -2.88), (0.245, 3.32, -2.66)], [0.026, 0.040, 0.040]), 0.035, "cheek")
A(Ball((0.160, 3.235, -2.66), (0.095, 0.120, 0.165)), 0.06, "masseter")
A(Tube([(0, 3.215, -2.54), (0, 3.135, -2.82), (0, 3.095, -3.12), (0, 3.095, -3.40), (0, 3.115, -3.57)], [0.180, 0.180, 0.142, 0.120, 0.078], [(0.07, 0.09), (0.058, 0.070), (0.046, 0.055), (0.040, 0.044), (0.032, 0.034)], n=26), 0.024, "jaw")
C(Tube([(0, 3.215, -2.74), (0, 3.180, -2.95), (0, 3.158, -3.20), (0, 3.158, -3.46), (0, 3.170, -3.66), (0, 3.18, -3.9)], [0.200, 0.215, 0.215, 0.215, 0.215, 0.215], [0.006, 0.009, 0.010, 0.010, 0.011, 0.016]), 0.006, "mouth")
C(Tube([(0, 3.205, -2.78), (0, 3.168, -3.05), (0, 3.155, -3.36), (0, 3.165, -3.50)], [0.105, 0.100, 0.075, 0.040], [0.036, 0.040, 0.030, 0.016]), 0.012, "mouth")
A(Tube([(0, 3.145, -2.80), (0, 3.125, -3.05), (0, 3.125, -3.32)], [0.062, 0.058, 0.030], [0.020, 0.018, 0.010]), 0.004, "tongue")
C(Ball((0.050, 3.262, -3.665), (0.016, 0.014, 0.040), axis=(-0.5, -0.3, 1)), 0.010, "nostril")
A(Tube([(0, 2.95, -2.02), (0, 2.98, -2.30), (0, 3.06, -2.62)], [0.150, 0.175, 0.110], [0.09, 0.10, 0.06]), 0.07, "throat")   # storm gland
EYE = np.array([0.160, 3.418, -2.975], F)
LOOK = unit(np.array([0.74, 0.10, -0.62], F))
EYE_R = 0.056
fld.eye(EYE, EYE_R, LOOK, up=(0.25, 1, 0.35), width=1.10, opening=0.42, lid=1.48, k=0.032)
C(Ball((0, 3.565, -2.86), (0.060, 0.050, 0.095), axis=(0, -0.30, -1)), 0.016, "socketgem")
A(Tube([(0.062, 3.535, -2.97), (0.082, 3.565, -2.86), (0.060, 3.565, -2.74), (0, 3.555, -2.70)], [0.018, 0.022, 0.020, 0.018]), 0.014, "gemrim")
A(Tube([(0, 3.500, -2.99), (0.040, 3.525, -2.985), (0.062, 3.535, -2.97)], [0.018, 0.018, 0.018]), 0.012, "gemrim")
for pts, dep, wid in (([(0.32, 2.62, -0.70), (0.46, 2.36, -0.82), (0.42, 2.06, -0.72)], 0.018, 0.020), ([(0.24, 2.30, 1.20), (0.36, 2.02, 1.05), (0.34, 1.70, 1.02)], 0.018, 0.020)):
    fld.fold(Tube(pts, [0.004] * len(pts), n=20), dep, wid)

m = fld.mesh()
m.refine(np.min([fld.near(k, m.v) for k in ("skull", "jaw", "cheek", "nasal", "brow")], 0) < 0.05)

# ---------------------------------------------------------------- masks and relief
v, n = m.v, m.normals()
near = lambda *names: np.min([fld.near(k, v) for k in names], 0)
ax = np.abs(v[:, 0])
d_head = near("skull", "jaw", "cheek", "brow")
head = 1 - smooth(0.0, 0.16, d_head)
mouthd = near("mouth")
inside = (1 - smooth(0.0, 0.016, mouthd)) * (v[:, 2] < -2.72) * (v[:, 2] > -3.62)
lips = (1 - smooth(0.004, 0.030, mouthd)) * (v[:, 2] < -2.70)
eyed = near("lid")
foot = 1 - smooth(0.0, 0.08, near("foot", "hand"))
armm = 1 - smooth(0.0, 0.08, near("arm", "hand"))
spine_t = Tube([(0, 3.3, -3.6), (0, 3.4, -2.7)] + NECK[::-1] + [(0, 2.2, 0.0), (0, 2.06, 1.4)] + TAIL, [0.1] * (9 + len(TAIL)), n=90)
_, tt = spine_t.param(v)
flow = spine_t.tangent(tt)
lw = np.clip(armm + (1 - smooth(0.0, 0.10, near("thigh", "shank", "foot"))) * smooth(1.9, 1.5, v[:, 1]), 0, 1) * (1 - head)
armdir = np.where(armm[:, None] > 0.2, np.stack([np.sign(v[:, 0]), 0 * ax, 0 * ax], 1), np.array([[0, -1, 0.2]], F))
flow = unit(m.relax(unit(flow * (1 - lw[:, None]) + armdir * lw[:, None]), 5))
low, mid = fbm(v, 0.8, 3), fbm(v, 2.6, 4, offset=3.0)
belly = smooth(0.10, -0.55, n[:, 1] + 0.12 * mid) * (1 - armm * 0.6) * (1 - foot)
# belly bands of an eel, tight wrinkles in the flexion creases, tiny scales pushed one by one
band = np.abs(np.sin(tt * 210.0 + 1.5 * low))
m.push(-0.008 * belly * (1 - smooth(0.0, 0.30, band)) * (1 - head))
wr = ridged(v + flow * 0.0, 9.0, 3)
m.push(-0.0045 * (1 - inside) * smooth(0.74, 0.96, wr) * (0.4 + 0.6 * lw + 0.3 * head))
size = (0.034 + 0.020 * smooth(0.0, 0.7, n[:, 1])) * (1 - 0.35 * head)
size = np.maximum(m.relax(size, 4), 0.026 if PREVIEW else 0.021)
smask = (belly < 0.5) & (inside < 0.1) & (eyed > 0.012) & (foot < 0.8)
idx = m.scatter(size * 0.92, smask, seed=4, limit=42000)
log("écailles", len(idx))


def scale(u, w, r):
    q = np.sqrt((u * 0.80)**2 + (w * 1.12)**2)
    body = 1 - smooth(0.72, 1.0, q)
    return (0.10 + 0.06 * u + 0.05 * r[1]) * body, body


hs, es, rs = m.stamp(idx, flow, size, scale, reach=1.0)
m.push(hs * (1 - belly) * (1 - inside))
# keeled scutes along the spine
top = (ax < 0.035) & (n[:, 1] > 0.6) & (d_head > 0.10) & (v[:, 2] < 5.0)
ix = m.scatter(np.where(v[:, 2] < -0.9, 0.12, 0.17), top, seed=6)
_h, _e, _r = m.stamp(ix, flow, np.full(len(m.v), 0.13, F), lambda u, w, r: ((0.20 + 0.42 * smooth(-0.9, 0.9, u)) * np.clip(1 - np.abs(w) / (0.42 * np.sqrt(np.clip(1 - u * u, 0, 1)) + 1e-3), 0, 1)**0.7, np.abs(w) * 0 + 1), reach=1.0)
m.push(_h)
v, n = m.v, m.normals()
cavity = np.clip(0.5 + m.cavity(7) * 85, 0, 1)
throat = (1 - smooth(0.0, 0.06, near("throat"))) * smooth(0.1, -0.4, n[:, 1])
m.a.update(belly=belly, mouth=np.clip(inside, 0, 1), lips=lips, lids=1 - smooth(0, 0.012, eyed), cavity=cavity, dorsal=n[:, 1] * 0.5 + 0.5, along=tt, rnd=rs, scale=es, throat=throat, arm=armm, foot=foot,
           headm=head, scute=np.clip(_h / 0.05, 0, 1), tongue=1 - smooth(0.0, 0.01, near("tongue")), gemrim=1 - smooth(0.0, 0.014, near("gemrim", "socketgem")))
hi = m.object("high")

# ---------------------------------------------------------------- material
N = Nodes("skin")
ls, lh = N.surface("lichen_rock", 1.3, (0.150, 0.185, 0.190), 0.40, 1.0, warp=0.10)
le, leh = N.surface("Leather026", 0.24, (0.165, 0.190, 0.195), 0.1, 0.9)
col = N.mix(ls, le, 0.45)
back = N.step(N.add(N.attr("dorsal"), N.mul(N.sub(N.noise(1.4, 4), 0.5), 0.5)), 0.52, 0.86)
col = N.mix(col, N.mix((0.050, 0.072, 0.084), (0.090, 0.125, 0.130), N.noise(3.0, 5, offset=3.0)), N.mul(back, 0.78))
verd = N.step(N.noise(1.0, 5, offset=7.0), 0.53, 0.66)
col = N.mix(col, (0.130, 0.260, 0.225), N.mul(verd, 0.55))
bars = N.step(N.math("SINE", N.add(N.mul(N.attr("along"), 150.0), N.mul(N.noise(1.6, 4, offset=9.0), 9.0))), 0.30, 0.75)
col = N.mix(col, (0.030, 0.042, 0.052), N.mul(N.mul(bars, N.step(N.attr("dorsal"), 0.30, 0.66)), 0.62))
pearl = N.mix((0.46, 0.45, 0.40), (0.34, 0.36, 0.345), N.noise(4.0, 5, offset=2.0))
col = N.mix(col, pearl, N.mul(N.attr("belly"), 0.86))
col = N.mix(col, (0.33, 0.42, 0.40), N.mul(N.step(N.attr("rnd"), 0.80, 0.97), N.mul(N.attr("scale"), 0.45)))
col = N.mix(col, (0.40, 0.27, 0.12), N.mul(N.mul(N.attr("lips"), N.step(N.noise(5, 4), 0.40, 0.7)), 0.55))
col = N.mix(col, (0.24, 0.25, 0.235), N.mul(N.attr("scute"), 0.45))
col = N.mix(col, (0.018, 0.022, 0.026), N.mul(N.step(N.attr("cavity"), 0.56, 0.96), 0.75))
col = N.mix(col, (0.44, 0.46, 0.43), N.mul(N.step(N.attr("cavity"), 0.42, 0.12), 0.25))
col = N.mix(col, (0.075, 0.072, 0.070), N.mul(N.attr("foot"), 0.6))
col = N.mix(col, N.mix((0.20, 0.30, 0.42), (0.52, 0.60, 0.66), N.noise(9, 5)), N.mul(N.attr("throat"), 0.65))
hgt = N.mixf(N.mul(lh, 0.4), N.mul(leh, 0.7), 0.6)
mt = N.attr("mouth")
flesh = N.mix((0.10, 0.045, 0.070), (0.26, 0.13, 0.17), N.noise(16, 4))
col = N.mix(col, N.mix(flesh, (0.30, 0.16, 0.20), N.attr("tongue")), mt)
col = N.mix(col, (0.018, 0.020, 0.023), N.mul(N.attr("lids"), 0.85))
col = N.mix(col, (0.20, 0.20, 0.18), N.mul(N.attr("gemrim"), 0.6))
rough = N.add(0.30, N.mul(N.noise(6, 5), 0.24))
rough = N.mixf(rough, 0.42, N.attr("belly"))
rough = N.mixf(rough, 0.45, mt)
veins = N.step(N.noise(5.5, 5, 0.6, distortion=2.0, offset=12.0), 0.52, 0.60)
glow = N.math("MAXIMUM", N.mul(N.attr("throat"), N.add(0.35, N.mul(veins, 0.65))), N.mul(N.attr("gemrim"), 0.15))
hi.data.materials.append(N.finish(col, hgt, rough, glow, bump=0.006))

# ---------------------------------------------------------------- wing fingers and membranes
W0 = WR + np.array([0.17, 0.0, -0.10], F)
ribs = {                                                    # leading finger, two battens, trailing batten
    "a": [W0, (4.60, 2.56, -1.10), (7.05, 2.42, 0.55)], "b": [W0 + (-0.02, 0, 0.04), (4.05, 2.50, 0.62), (5.55, 2.36, 2.35)],
    "c": [W0 + (-0.06, 0, 0.07), (3.25, 2.46, 1.10), (3.70, 2.30, 2.95)],
}
FR = {"a": [0.066, 0.042, 0.008], "b": [0.044, 0.028, 0.006], "c": [0.040, 0.026, 0.006]}
JO = {k: np.array(p[1], F) for k, p in ribs.items()}


def curve(p, t):
    c = spline(np.array(p, F), 61)
    x = np.clip(t, 0, 1) * 60
    i = np.minimum(x.astype(int), 59)
    return c[i] + (c[i + 1] - c[i]) * (x - i)[:, None]


BODY = [(0.34, 2.38, -0.62), (0.36, 2.30, 0.1), (0.30, 2.18, 0.85), (0.26, 2.08, 1.62)]


def panel(front, back, nu, nt, scallop, sag, wfun):
    """Skin stretched between two curves front(u) and back(u); returns verts, faces, uv, colour, weights."""
    u, t = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nt), indexing="ij")
    u, t = u.ravel(), t.ravel()
    a, b = front(u), back(u)
    te = t * (1 - scallop * np.sin(np.pi * u)**0.8 * 1.0)
    p = a + (b - a) * te[:, None]
    p[:, 1] -= sag * np.sin(np.pi * u) * np.sin(np.pi * np.clip(t, 0, 1) * 0.8)
    ii = np.arange(nu * nt).reshape(nu, nt)
    f = np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 4)
    edge = np.minimum(1, np.minimum(u, 1 - u) * 6)
    return p, f, np.stack([u, t], 1), np.stack([edge, t, u, np.ones(len(u))], 1), wfun(u, t)


rig = Rig()
rig.add("pelvis", (0, 2.06, 1.40))
rig.add("spine", (0, 2.14, 0.70), "pelvis")
rig.add("chest", (0, 2.20, 0.0), "spine")
for i, p in enumerate(NECK[:4]):
    rig.add(f"neck{i + 1}", p, f"neck{i}" if i else "chest")
rig.add("head", NECK[4], "neck4", tail=(0, 3.20, -3.6))
rig.add("jaw", (0, 3.225, -2.62), "head", tail=(0, 3.1, -3.5))
for i, p in enumerate(TAIL[:6]):
    rig.add(f"tail{i + 1}", p, f"tail{i}" if i else "pelvis", tail=TAIL[6] if i == 5 else None)
rig.side("w_up", SH, "chest")
rig.side("w_lo", EL, "w_up")
rig.side("w_ft", WR, "w_lo")
rig.side("w_to", W0 + (-0.03, -0.03, -0.10), "w_ft", tail=W0 + (0, -0.1, -0.25))
for k in "abc":
    rig.side(f"w_{k}1", ribs[k][0], "w_ft")
    rig.side(f"w_{k}2", JO[k], f"w_{k}1", tail=ribs[k][2])
JH = [(0.28, 1.98, 1.38), (0.45, 1.32, 0.88), (0.42, 0.63, 1.47), (0.42, 0.12, 1.24)]
rig.side("h_up", JH[0], "pelvis")
rig.side("h_lo", JH[1], "h_up")
rig.side("h_ft", JH[2], "h_lo")
rig.side("h_to", JH[3], "h_ft", tail=(0.42, 0.06, 0.85))
NB = len(rig.j)


def row(**w):
    r = np.zeros(NB, F)
    for k, x in w.items():
        r[rig.i[k]] += x
    return r


def fw(k, q, t):
    """Weights along finger k at parameter t."""
    s = smooth(0.40, 0.62, t)[:, None]
    return row(**{f"w_{k}1_{q}": 1}) * (1 - s) + row(**{f"w_{k}2_{q}": 1}) * s


def membranes(q, sx):
    X = np.array([sx, 1, 1], F)
    parts = []

    def between(k1, k2, nu, nt, sc):
        def wf(u, t):
            w = fw(k1, q, t) * (1 - u)[:, None] + fw(k2, q, t) * u[:, None]
            return w

        u, t = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nt), indexing="ij")
        u, t = u.ravel(), t.ravel()
        te = t * (1 - sc * np.sin(np.pi * u)**0.75)
        p = curve(ribs[k1], te) * (1 - u)[:, None] + curve(ribs[k2], te) * u[:, None]
        p[:, 1] -= 0.10 * np.sin(np.pi * u) * np.sin(np.pi * t * 0.8)
        ii = np.arange(nu * nt).reshape(nu, nt)
        f = np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 4)
        parts.append((p, f, np.stack([u, te], 1), np.stack([np.minimum(1, np.minimum(u, 1 - u) * 6), t, u, np.ones(len(u))], 1), wf(u, te)))

    between("a", "b", 13, 20, 0.16)
    between("b", "c", 13, 18, 0.16)
    arm_line = np.array([SH + (0, 0, 0.06), (0.90, 2.43, -0.22), EL + (0, 0, 0.08), (2.0, 2.49, -0.35), W0 + (-0.06, 0, 0.09)], F)

    def wi(u, t):
        arm = row(**{f"w_up_{q}": 1}) * (1 - smooth(0.42, 0.58, u))[:, None] + row(**{f"w_lo_{q}": 1}) * smooth(0.42, 0.58, u)[:, None]
        zb = curve(BODY, t)[:, 2]
        body = row(chest=1) * (1 - smooth(-0.1, 0.6, zb))[:, None] + row(spine=1) * (smooth(-0.1, 0.6, zb) * (1 - smooth(0.7, 1.4, zb)))[:, None] + row(pelvis=1) * smooth(0.7, 1.4, zb)[:, None]
        fing = fw("c", q, t)
        a = (1 - t)**2 * 1.6 + 0.02
        b = (1 - u)**1.6 * (0.10 + t)
        c = u**1.6 * (0.10 + t)
        a, b, c = np.where(u < 0.01, 0, a), np.where(u > 0.99, 0, b), np.where(u < 0.01, 0, c)
        a = np.where(u > 0.99, 0, a)
        return (arm * a[:, None] + body * b[:, None] + fing * c[:, None]) / (a + b + c)[:, None]

    nu, nt = 19, 17
    u, t = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nt), indexing="ij")
    u, t = u.ravel(), t.ravel()
    te = t * (1 - 0.30 * np.sin(np.pi * u)**0.8)
    side_b, side_f = curve(BODY, te), curve(ribs["c"], te)
    fr, bk = curve(arm_line, u), None
    # Coons patch: arm in front, flank inside, last batten outside
    base = side_b * (1 - u)[:, None] + side_f * u[:, None]
    c0, c1 = curve(BODY, np.zeros(1)), curve(ribs["c"], np.zeros(1))
    p = base + (fr - (c0 * (1 - u)[:, None] + c1 * u[:, None])) * (1 - te)[:, None]
    p[:, 1] -= 0.16 * np.sin(np.pi * u) * np.sin(np.pi * t * 0.8)
    ii = np.arange(nu * nt).reshape(nu, nt)
    f = np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 4)
    parts.append((p, f, np.stack([u * 1.6, te], 1), np.stack([np.minimum(1, np.minimum(u, 1 - u) * 6), t, u, np.ones(len(u))], 1), wi(u, te)))
    # small web in front of the elbow
    nu, nt = 13, 5
    u, t = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nt), indexing="ij")
    u, t = u.ravel(), t.ravel()
    p0 = curve(arm_line, u) - np.array([0, 0, 0.1], F)
    line = np.array([0.30, 2.48, -0.95], F) * (1 - u)[:, None] + (WR + np.array([0, 0.02, -0.06], F)) * u[:, None]
    line[:, 2] += 0.28 * np.sin(np.pi * u)
    p = p0 * (1 - t)[:, None] + line * t[:, None]
    ii = np.arange(nu * nt).reshape(nu, nt)
    f = np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 4)
    w = row(**{f"w_up_{q}": 1}) * (1 - smooth(0.30, 0.7, u))[:, None] + row(**{f"w_lo_{q}": 1}) * smooth(0.30, 0.7, u)[:, None]
    w = w * smooth(0.0, 0.25, u)[:, None] + row(chest=1) * (1 - smooth(0.0, 0.25, u))[:, None]
    parts.append((p, f, np.stack([u, t * 0.3], 1), np.stack([np.minimum(1, np.minimum(u, 1 - u) * 6), t * 0.3, u, np.ones(len(u))], 1), w))
    off, vs, fs, uv, cl, ws = 0, [], [], [], [], []
    for i, (p, f, a, c, w) in enumerate(parts):
        vs.append(p * X)
        fs.append((f if sx > 0 else f[:, ::-1]) + off)
        uv.append(a + np.array([i * 2.0, 0], F))
        cl.append(c)
        ws.append(w)
        off += len(p)
    mm_ = Mesh(np.concatenate(vs), np.concatenate(fs))
    mm_.uv, mm_.tint, mm_.W = np.concatenate(uv), np.concatenate(cl), np.concatenate(ws)
    mm_.nrm = mm_.normals()
    return mm_


def fingers(q, sx):
    out, ws = [], []
    for k in "abc":
        t = tube_mesh(np.array(ribs[k], F) * (sx, 1, 1), FR[k], 9, 22, wobble=0.03)
        L = 1.0
        out.append(t)
        par = np.clip(t.uv[:, 1], 0, 1)
        s = smooth(0.42, 0.56, par)[:, None]
        ws.append(row(**{f"w_{k}1_{q}": 1}) * (1 - s) + row(**{f"w_{k}2_{q}": 1}) * s)
    j = join_uv(out)
    j.uv = j.uv * np.array([1, 4], F)
    return j, np.concatenate(ws)


def fan(root_pts, tips, bones, seg_n=8):
    """Membrane fan (tail vane, cheek frills): spokes from a root curve to tips."""
    n_ = len(tips)
    r = curve(root_pts, np.linspace(0, 1, n_))
    vs, uv, cl = [], [], []
    for i in range(n_):
        for j in range(seg_n):
            t = j / (seg_n - 1)
            te = t * (1.0 if i % 2 == 0 else 0.90)
            vs.append(r[i] + (np.array(tips[i], F) - r[i]) * te)
            uv.append((i / (n_ - 1) * 1.5, t))
            cl.append((0.0 if i % 2 == 0 else 1.0, t, i / (n_ - 1), 1))
    ii = np.arange(n_ * seg_n).reshape(n_, seg_n)
    f = np.stack([ii[:-1, :-1], ii[1:, :-1], ii[1:, 1:], ii[:-1, 1:]], -1).reshape(-1, 4)
    mm_ = Mesh(np.array(vs), f)
    mm_.uv, mm_.tint = np.array(uv, F), np.array(cl, F)
    mm_.nrm = mm_.normals()
    mm_.W = np.zeros((len(vs), NB), F)
    mm_.W[:, rig.i[bones]] = 1
    return mm_


tail_fan = [fan([(0, 1.66, 5.00), (0, 1.72, 5.6), (0, 1.76, 6.05)], [(0.45 * k, 1.75, 5.55), (0.62 * k, 1.78, 5.95), (0.66 * k, 1.80, 6.35), (0.48 * k, 1.82, 6.70), (0.20 * k, 1.82, 6.85)], "tail6") for k in (1, -1)]
tail_fan.append(fan([(0, 1.74, 4.9), (0, 1.80, 5.5), (0, 1.80, 6.05)], [(0, 2.10, 5.35), (0, 2.26, 5.75), (0, 2.24, 6.2), (0, 2.04, 6.55), (0, 1.86, 6.7)], "tail6"))
frill = [fan([(0.215 * k, 3.42, -2.50), (0.250 * k, 3.27, -2.52), (0.20 * k, 3.10, -2.48)],
             [((0.30 + 0.24 * np.sin(np.pi * i / 8)) * k, 3.78 - 0.98 * i / 8, -2.04 + 0.10 * abs(i / 4 - 1) + 0.13 * (i % 2)) for i in range(9)], "head") for k in (1, -1)]
dorsal = []
for i, z in enumerate(np.linspace(-2.2, 4.4, 34)):
    pass

horns = []
for k in (1, -1):
    X = np.array([k, 1, 1], F)
    horns.append(tube_mesh(np.array([(0.125, 3.49, -2.64), (0.21, 3.63, -2.38), (0.28, 3.70, -2.02), (0.31, 3.68, -1.66)], F) * X, [0.052, 0.042, 0.027, 0.003], 10, 22))
    horns.append(tube_mesh(np.array([(0.185, 3.41, -2.56), (0.28, 3.46, -2.36), (0.33, 3.48, -2.12)], F) * X, [0.032, 0.022, 0.003], 8, 12))
    horns.append(tube_mesh(np.array([(0.135, 3.12, -2.70), (0.20, 3.06, -2.56), (0.23, 3.02, -2.38)], F) * X, [0.026, 0.018, 0.003], 8, 10))
barbs = [tube_mesh(np.array(p, F) * (k, 1, 1), r, 6, 16) for k in (1, -1) for p, r in (
    ([(0.075, 3.225, -3.60), (0.18, 3.17, -3.68), (0.27, 3.02, -3.60), (0.34, 2.84, -3.42)], [0.015, 0.011, 0.007, 0.002]),)]
barbs_j = [tube_mesh(np.array(p, F) * (k, 1, 1), r, 6, 12) for k in (1, -1) for p, r in (
    ([(0.050, 3.065, -3.50), (0.07, 2.96, -3.52), (0.10, 2.84, -3.42)], [0.012, 0.009, 0.002]), ([(0.090, 3.045, -3.30), (0.12, 2.94, -3.28), (0.14, 2.84, -3.16)], [0.012, 0.008, 0.002]))]
up_t, lo_t = [], []
for k in (1, -1):
    for i in range(11):
        z = -3.60 + i * 0.066
        x = float(np.interp(-z, [2.9, 3.12, 3.40, 3.55, 3.62], [0.165, 0.146, 0.126, 0.096, 0.055]))
        L = [0.050, 0.090, 0.060, 0.040, 0.052, 0.040, 0.034, 0.038, 0.030, 0.028, 0.025][i]
        up_t.append(((x * 0.94 * k, 3.255, z), (x * 1.04 * k, 3.170 - L, z + 0.01), 0.0120 + 0.05 * (L - 0.03)))
        if i < 10:
            x2 = x * 0.90
            L2 = [0.052, 0.036, 0.062, 0.036, 0.030, 0.034, 0.028, 0.026, 0.024, 0.02][i]
            lo_t.append(((x2 * k, 3.085, z + 0.032), (x2 * k, 3.150 + L2, z + 0.022), 0.0115))
claws = []
for x, z, a in TOES:
    claws.append(((x + a * 0.25, 0.065, z - 0.03), (x + a * 0.6, 0.012, z - 0.20), 0.026, "h_to"))
claws.append(((0.41, 0.06, 1.48), (0.41, 0.012, 1.62), 0.022, "h_ft"))
for dx, dz in ((0.02, -0.24), (0.13, -0.25), (0.23, -0.20)):
    b0 = WR + np.array([dx * 1.2, -0.105, dz * 1.12], F)
    claws.append((tuple(b0), tuple(b0 + np.array([dx * 0.25, -0.06, dz * 0.62], F)), 0.024, "w_to"))
gem = shard((0, 3.565, -2.74), (0, 3.545, -2.985), 0.058, 6, seed=3, waist=0.5)

views = {
    "side": ((-13.5, 2.4, 1.0), (0, 2.3, 1.0), 48), "q": ((-5.0, 1.75, -8.6), (0, 2.5, -0.6), 62),
    "head": ((-1.35, 3.45, -4.5), (0, 3.28, -3.0), 45), "top": ((-5.0, 9.5, -8.0), (0, 2.2, 1.0), 60),
}
if PREVIEW:
    eye_ball(EYE, EYE_R, (0.45, 0.32, 0.08))
    def mat(name, c, tr=0.0, em=0.0):
        b = bpy.data.materials.new(name)
        b.use_nodes = True
        q = b.node_tree.nodes["Principled BSDF"]
        q.inputs[0].default_value = (*c, 1)
        q.inputs["Transmission Weight"].default_value = tr
        q.inputs["Roughness"].default_value = 0.4
        if em:
            q.inputs["Emission Color"].default_value = (*c, 1)
            q.inputs["Emission Strength"].default_value = em
        return b
    wm, hm, tm, gm = mat("wing", (0.20, 0.27, 0.30)), mat("horn", (0.12, 0.11, 0.10)), mat("tooth", (0.6, 0.56, 0.45)), mat("gem", (0.2, 0.5, 1.0), 0, 2)
    for q, sx in (("l", -1), ("r", 1)):
        membranes(q, sx).object("w").data.materials.append(wm)
        fingers(q, sx)[0].object("f").data.materials.append(hm)
    for t in tail_fan + frill:
        t.object("t").data.materials.append(wm)
    for t in horns + barbs + barbs_j:
        t.object("h").data.materials.append(hm)
    for t in (cone_teeth(up_t, bend=(0, 0, 0.1)), cone_teeth(lo_t, bend=(0, 0, 0.1))):
        t.object("t").data.materials.append(tm)
    cone_teeth([c[:3] for c in claws]).object("c").data.materials.append(hm)
    gem.object("g", smooth_shade=False).data.materials.append(gm)
    preview(NAME, args[-1], views, args[1])

# ---------------------------------------------------------------- weights, charts, bake
seg = {
    "pelvis": [((0, 2.02, 1.7), (0, 2.08, 1.1), 0.24, 0.30)], "spine": [((0, 2.12, 0.95), (0, 2.16, 0.3), 0.31, 0.38)], "chest": [((0, 2.12, 0.05), (0, 2.14, -0.75), 0.44, 0.46)],
}
for i in range(4):
    a_, b_ = np.array(NECK[i]), np.array(NECK[i + 1])
    seg[f"neck{i + 1}"] = [(tuple(a_ + (b_ - a_) * 0.15), tuple(a_ + (b_ - a_) * 0.85), (0.36, 0.25, 0.21, 0.195)[i], (0.27, 0.215, 0.195, 0.185)[i])]
seg["head"] = [((0, 3.40, -2.70), (0, 3.21, -3.60), 0.23, 0.10)]
for i in range(6):
    seg[f"tail{i + 1}"] = [(TAIL[i], TAIL[i + 1], 0.17 - 0.024 * i, 0.145 - 0.024 * i)]
for q, k in (("l", -1), ("r", 1)):
    f = lambda p: tuple(np.array(p, float) * (k, 1, 1))
    seg["w_up_" + q] = [(f((0.55, 2.38, -0.48)), f((1.25, 2.45, -0.15)), 0.18, 0.12)]
    seg["w_lo_" + q] = [(f((1.48, 2.47, -0.16)), f((2.50, 2.50, -0.66)), 0.12, 0.08)]
    seg["w_ft_" + q] = [(f(WR + (0.04, 0, -0.02)), f(WR + (0.14, 0, -0.08)), 0.09, 0.08)]
    seg["w_to_" + q] = [(f(WR + (0.14, -0.05, -0.19)), f(WR + (0.16, -0.12, -0.30)), 0.11, 0.09)]
    seg["h_up_" + q] = [(f((0.32, 1.86, 1.28)), f((0.44, 1.42, 0.95)), 0.19, 0.12)]
    seg["h_lo_" + q] = [(f((0.45, 1.24, 0.95)), f((0.42, 0.72, 1.40)), 0.11, 0.06)]
    seg["h_ft_" + q] = [(f((0.42, 0.58, 1.44)), f((0.42, 0.22, 1.30)), 0.062, 0.06)]
    seg["h_to_" + q] = [(f((0.42, 0.10, 1.14)), f((0.42, 0.06, 0.90)), 0.09, 0.14)]


def label(c):
    s = (c[:, 0] > 0).astype(int)
    q = lambda *k: np.min([fld.near(i, c) for i in k], 0)
    dh, da, dl = q("skull", "jaw", "cheek", "brow", "masseter"), q("arm", "hand"), q("thigh", "shank", "foot")
    ax_ = np.abs(c[:, 0])
    out = s.copy()
    z = c[:, 2]
    out[z < -0.95] = 2 + s[z < -0.95]
    out[z > 1.75] = 4 + s[z > 1.75]
    out[z > 3.9] = 34 + s[z > 3.9]
    w = (da < 0.05) & (ax_ > 0.52)
    out[w] = 6 + 2 * s[w] + (c[w][:, 1] > np.interp(ax_[w], [0.4, 1.36, 2.62], [2.36, 2.46, 2.50]))
    hn = w & (ax_ > 2.66)
    out[hn] = 10 + 2 * s[hn] + (c[hn][:, 1] > 2.46)
    l = (dl < 0.05) & (c[:, 1] < 1.62) & (ax_ > 0.18)
    ins = ax_ < 0.43
    out[l] = (14 + 2 * s + ins)[l]
    ft = l & (c[:, 1] < 0.17)
    out[ft] = (18 + 2 * s + (c[:, 1] < 0.085))[ft]
    hd_ = (dh < 0.05) & (z < -2.52)
    out[hd_] = 22 + s[hd_]
    slit_y = np.interp(-z, [2.74, 2.95, 3.20, 3.66], [3.215, 3.18, 3.158, 3.17])
    jw = hd_ & (c[:, 1] < slit_y) & (z < -2.70) & (fld.near("jaw", c) < 0.03)
    out[jw] = 24 + s[jw]
    out[fld.near("mouth", c) < 0.008] = 26
    return out


def fix(lm, W):
    lv = lm.v
    slit = np.interp(-lv[:, 2], [2.55, 2.74, 2.95, 3.20, 3.66], [3.25, 3.215, 3.18, 3.158, 3.17])
    j = smooth(-2.60, -2.86, lv[:, 2]) * smooth(0.012, -0.012, lv[:, 1] - slit) * (lv[:, 1] > 2.9)
    j = lm.relax(j, 2)
    fr = (lv[:, 2] < -2.90)
    j[fr & (lv[:, 1] < slit)] = 1
    j[fr & (lv[:, 1] >= slit)] = 0
    W = W * (1 - j)[:, None]
    W[:, rig.i["jaw"]] += j
    return W


a = m.a
detail = np.clip((1 - smooth(0.03, 0.30, d_head)) * 0.9 + 0.1 + 0.3 * foot, 0, 1)
ob, lm, W, arm = assemble(NAME, m, hi, N, 36000, detail, label, lambda c: 1.0 + 1.0 * (1 - smooth(0.0, 0.25, np.min([fld.near(k, c) for k in ("skull", "jaw", "cheek")], 0))),
                          rig, seg, 0.045, 9, extrude=0.012, ray=0.035, fix=fix, vertex=lambda s: np.stack([np.zeros(len(s)), a["mouth"][s], a["throat"][s], np.exp(-((m.v[s, 2] - 0.1) / 0.6)**2) * smooth(0.15, 0.35, np.abs(m.v[s, 0]))], 1), ao_dist=0.6)
obs = [ob]
for q, sx in (("l", -1), ("r", 1)):
    obs.append(card_object(membranes(q, sx), "wing_" + q, rig, arm))
    j, w = fingers(q, sx)
    o = with_uv(j, "batten_" + q)
    bind(o, rig, w, arm)
    obs.append(o)


def merge_cards(ms):
    out = join_uv(ms)
    out.tint, out.nrm, out.W = (np.concatenate([getattr(x, k) for x in ms]) for k in ("tint", "nrm", "W"))
    return out


obs.append(card_object(merge_cards(tail_fan), "vane", rig, arm))
obs.append(card_object(merge_cards(frill), "frill", rig, arm))


def solid(name, meshes, bone, smooth_shade=True):
    o = with_uv(join_uv(meshes), name, smooth_shade)
    rigid(o, rig, bone, arm)
    obs.append(o)


solid("horns", horns, "head")
solid("barbs_up", barbs, "head")
solid("barbs_low", barbs_j, "jaw")
solid("teeth_up", [cone_teeth(up_t, bend=(0, 0, 0.1))], "head")
solid("teeth_low", [cone_teeth(lo_t, bend=(0, 0, 0.1))], "jaw")
solid("gem", [gem], "head", False)
cl, cw = [], []
for b0, t0, r, tag in claws:
    for q, k in (("l", -1), ("r", 1)):
        c_ = cone_teeth([(np.array(b0) * (k, 1, 1), np.array(t0) * (k, 1, 1), r)], bend=(0, -0.25, 0))
        cl.append(c_)
        w = np.zeros((len(c_.v), NB), F)
        w[:, rig.i[f"{tag}_{q}"]] = 1
        cw.append(w)
o = with_uv(join_uv(cl), "claws")
bind(o, rig, np.concatenate(cw), arm)
obs.append(o)

export(NAME, obs, arm, {
    "name": NAME, "bones": rig_info(rig),
    "legs": [{"bones": [f"w_up_{q}", f"w_lo_{q}", f"w_ft_{q}", f"w_to_{q}"], "front": True, "side": k} for q, k in (("l", -1), ("r", 1))]
    + [{"bones": [f"h_up_{q}", f"h_lo_{q}", f"h_ft_{q}", f"h_to_{q}"], "front": False, "side": k} for q, k in (("l", -1), ("r", 1))],
    "fingers": {q: {k: [f"w_{k}1_{q}", f"w_{k}2_{q}"] for k in "abc"} for q in "lr"},
    "spine": ["pelvis", "spine", "chest"], "neck": ["neck1", "neck2", "neck3", "neck4", "head"], "tail": [f"tail{i + 1}" for i in range(6)], "jaw": "jaw", "jaw_open": 0.95,
    "eyes": [{"at": EYE * (k, 1, 1), "r": EYE_R, "look": LOOK * (k, 1, 1), "bone": "head"} for k in (-1, 1)],
    "mouth": (0, 3.16, -3.60), "height": 3.0, "length": 9.5, "span": 14.1,
    "hits": [hit("head", "head", (0, 3.40, -2.80), 0.33), hit("head", "head", (0, 3.22, -3.30), 0.26), hit("throat", "neck4", (0, 3.02, -2.34), 0.30), hit("throat", "neck3", (0, 2.86, -1.98), 0.30),
             hit("body", "neck2", (0, 2.78, -1.55), 0.32), hit("body", "neck1", (0, 2.46, -1.08), 0.42), hit("body", "chest", (0, 2.12, -0.35), 0.60), hit("body", "spine", (0, 2.12, 0.55), 0.48), hit("body", "pelvis", (0, 2.02, 1.35), 0.42),
             hit("tail", "tail2", (0, 1.72, 2.75), 0.28), hit("tail", "tail4", (0, 1.54, 4.25), 0.26), hit("tail", "tail6", (0, 1.74, 5.8), 0.40)]
    + both("wing_", "w_up_", (0.90, 2.43, -0.31), 0.30) + both("wing_", "w_lo_", (1.95, 2.50, -0.40), 0.34) + both("wing_", "w_a1_", (3.6, 2.50, -0.55), 0.60) + both("wing_", "w_b1_", (3.7, 2.45, 0.85), 0.75) + both("wing_", "w_a2_", (5.4, 2.45, 0.1), 0.80)
    + both("wing_", "w_c1_", (2.6, 2.40, 0.9), 0.75) + both("legs", "h_up_", (0.36, 1.68, 1.15), 0.26) + both("legs", "h_lo_", (0.44, 1.0, 1.15), 0.20) + both("legs", "h_ft_", (0.42, 0.30, 1.25), 0.24),
    "circles": [{"bone": "chest", "at": (0, 0, -0.35), "r": 0.70}, {"bone": "pelvis", "at": (0, 0, 1.1), "r": 0.50}],
    "carve": [{"id": "head", "at": (0, 3.2, -3.0), "bone": "head"}, {"id": "wing", "at": (1.0, 2.4, -0.2), "bone": "w_up_r"}, {"id": "body", "at": (0, 2.0, 0.2), "bone": "chest"}],
    "gem": (0, 3.56, -2.86), "plants": [],
})
