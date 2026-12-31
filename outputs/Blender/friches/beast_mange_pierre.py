"""Mange-Pierre : fouisseur cuirassé.

Corps bas et énorme (blaireau, tatou, taupe), pelles aux avant-bras, mandibules de broyeur. Le dos porte une carapace de
dalles qui se chevauchent, en trois blocs détachables ; dessous, une peau à vif où l'ambre fossile rougeoie.
2,9 m au sommet, 7,6 m de long.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beast_kit import *

NAME = "mange_pierre"
args = argv()
PREVIEW = "preview" in args
H = 0.0205 if PREVIEW else 0.0145

reset()
LO, HI = (-2.05, -0.05, -4.15), (2.05, 3.35, 4.15)
fld = Field(LO, HI, H)
A, C = fld.add, fld.cut

# ---------------------------------------------------------------- trunk and tail
SP = [(0, 1.42, -2.30), (0, 1.50, -1.70), (0, 1.58, -0.90), (0, 1.62, 0.0), (0, 1.52, 0.95), (0, 1.30, 1.80), (0, 1.02, 2.50), (0, 0.80, 3.10), (0, 0.62, 3.65), (0, 0.52, 3.98)]
RX = [0.62, 0.86, 1.06, 1.10, 0.98, 0.72, 0.44, 0.28, 0.16, 0.05]
RY = [(0.50, 0.62), (0.74, 0.86), (0.88, 0.98), (0.92, 1.04), (0.80, 0.92), (0.60, 0.68), (0.38, 0.42), (0.24, 0.24), (0.14, 0.13), (0.05, 0.05)]
A(Tube(SP, RX, RY, n=60, p=2.25), 0, "torso")
A(Ball((0.58, 1.55, -1.45), (0.46, 0.60, 0.62)), 0.22, "torso")                                                          # shoulder mass
A(Ball((0.52, 1.36, 1.35), (0.42, 0.54, 0.62)), 0.20, "torso")

# ---------------------------------------------------------------- shovel arm
A(Tube([(0.70, 1.62, -1.35), (1.06, 1.28, -1.42), (1.16, 0.92, -1.40)], [0.34, 0.37, 0.27], [0.42, 0.42, 0.30], up=(0, 0, 1)), 0.10, "arm")
A(Tube([(1.18, 0.98, -1.36), (1.22, 0.70, -1.66), (1.20, 0.40, -1.98)], [0.265, 0.270, 0.205], [0.22, 0.22, 0.17]), 0.07, "arm")
A(Ball((1.20, 0.34, -2.10), (0.31, 0.155, 0.27)), 0.06, "hand")
FING = [(0.90, -0.10), (1.06, -0.02), (1.22, 0.03), (1.38, 0.00), (1.52, -0.09)]
for i, (x, dz) in enumerate(FING):
    A(Tube([(1.20 + (x - 1.20) * 0.62, 0.36, -2.14), (x, 0.30, -2.34 - dz)], [0.082, 0.074]), 0.022, "hand")

# ---------------------------------------------------------------- hind limb
A(Tube([(0.60, 1.40, 1.45), (0.86, 1.00, 1.22), (0.94, 0.68, 1.10)], [0.30, 0.31, 0.22], [0.42, 0.40, 0.26], up=(0, 0.2, 1)), 0.09, "thigh")
A(Tube([(0.94, 0.72, 1.12), (0.94, 0.44, 1.40), (0.92, 0.26, 1.52)], [0.215, 0.180, 0.135]), 0.06, "shank")
A(Tube([(0.92, 0.22, 1.56), (0.92, 0.16, 1.32), (0.93, 0.12, 1.12)], [0.140, 0.165, 0.150], [0.12, 0.11, 0.085]), 0.05, "foot")
TH = [0.80, 0.93, 1.06]
for x in TH:
    A(Tube([(0.93 + (x - 0.93) * 0.7, 0.16, 1.16), (x, 0.11, 0.96)], [0.070, 0.058]), 0.018, "foot")

# ---------------------------------------------------------------- head: low wedge, crushing jaws
A(Tube([(0, 1.40, -2.20), (0, 1.34, -2.62), (0, 1.28, -2.95)], [0.60, 0.56, 0.52], [(0.46, 0.50), (0.36, 0.40), (0.30, 0.32)], n=20), 0.16, "neck")
A(Ball((0, 1.36, -2.98), (0.50, 0.31, 0.42)), 0.12, "skull")
A(Tube([(0, 1.34, -3.10), (0, 1.22, -3.42), (0, 1.09, -3.70)], [0.46, 0.38, 0.27], [(0.22, 0.24), (0.16, 0.17), (0.105, 0.115)], n=26, p=2.7), 0.08, "skull")
A(Tube([(0.17, 1.575, -3.27), (0.36, 1.590, -3.16), (0.52, 1.50, -2.88)], [0.060, 0.088, 0.080]), 0.04, "brow")
A(Tube([(0, 1.66, -2.70), (0, 1.60, -3.05), (0, 1.40, -3.45)], [0.085, 0.080, 0.050]), 0.07, "nasal")
A(Tube([(0.20, 1.46, -3.30), (0.19, 1.34, -3.55), (0.14, 1.20, -3.72)], [0.060, 0.056, 0.040]), 0.05, "nasal")
A(Tube([(0.30, 1.22, -3.42), (0.44, 1.25, -3.12), (0.54, 1.28, -2.78)], [0.055, 0.080, 0.080]), 0.06, "cheek")
A(Tube([(0, 1.08, -2.72), (0, 0.94, -3.05), (0, 0.86, -3.38), (0, 0.88, -3.60)], [0.44, 0.40, 0.33, 0.22], [(0.14, 0.18), (0.115, 0.145), (0.090, 0.105), (0.060, 0.070)], n=26), 0.04, "jaw")
C(Tube([(0, 1.12, -2.95), (0, 1.045, -3.20), (0, 0.990, -3.45), (0, 0.965, -3.75), (0, 0.95, -4.1)], [0.42, 0.48, 0.48, 0.48, 0.48], [0.010, 0.016, 0.018, 0.022, 0.030]), 0.010, "mouth")
C(Tube([(0, 1.09, -3.00), (0, 1.015, -3.25), (0, 0.98, -3.50)], [0.30, 0.27, 0.17], [0.075, 0.080, 0.045]), 0.022, "mouth")
A(Tube([(0, 0.985, -2.98), (0, 0.945, -3.22), (0, 0.935, -3.42)], [0.150, 0.130, 0.080], [0.045, 0.040, 0.022]), 0.008, "tongue")
C(Ball((0.090, 1.150, -3.80), (0.036, 0.030, 0.07), axis=(-0.4, 0.2, 1)), 0.018, "nostril")
EYE = np.array([0.392, 1.430, -3.190], F)
LOOK = unit(np.array([0.72, 0.12, -0.68], F))
EYE_R = 0.066
fld.eye(EYE, EYE_R, LOOK, up=(0.2, 1, 0.3), width=1.14, opening=0.50, lid=1.42, k=0.034)
A(Ball((0.52, 1.22, -3.02), (0.13, 0.16, 0.15)), 0.05, "socketm")                                                         # mandible knuckle
for pts, dep, wid in (([(0.30, 1.95, -2.22), (0.66, 1.55, -2.20), (0.56, 1.02, -2.18)], 0.06, 0.05), ([(0.28, 1.72, -2.52), (0.58, 1.40, -2.50), (0.48, 1.02, -2.48)], 0.04, 0.04),
                      ([(0.95, 1.05, -1.60), (1.20, 1.00, -1.62), (1.42, 0.98, -1.40)], 0.035, 0.035), ([(0.80, 1.55, 0.92), (0.98, 1.00, 0.80), (0.70, 0.62, 0.86)], 0.045, 0.04)):
    fld.fold(Tube(pts, [0.004] * len(pts), n=20), dep, wid)

m = fld.mesh()
m.refine(np.min([fld.near(k, m.v) for k in ("skull", "jaw", "brow", "cheek", "nasal")], 0) < 0.05)

# ---------------------------------------------------------------- hide relief
v, n = m.v, m.normals()
near = lambda *names: np.min([fld.near(k, v) for k in names], 0)
ax = np.abs(v[:, 0])
d_head = near("skull", "jaw", "cheek", "brow", "nasal")
head = 1 - smooth(0.0, 0.18, d_head)
mouthd = near("mouth")
inside = (1 - smooth(0.0, 0.022, mouthd)) * (v[:, 2] < -2.96) * (v[:, 2] > -3.74)
eyed = near("lid")
handm = 1 - smooth(0.0, 0.08, near("hand"))
arm_ = 1 - smooth(0.0, 0.10, near("arm", "hand", "thigh", "shank", "foot"))
sp_t = Tube([(0, 1.0, -3.8), (0, 1.35, -3.0)] + SP, [0.1] * (2 + len(SP)), n=70)
_, tt = sp_t.param(v)
flow = sp_t.tangent(tt)
flow = unit(m.relax(unit(flow * (1 - arm_[:, None]) + np.array([[0.0, -0.75, -0.66]], F) * arm_[:, None]), 6))
low, mid = fbm(v, 0.8, 3), fbm(v, 2.2, 4, offset=3.0)
back = smooth(0.15, 0.55, n[:, 1] + 0.10 * mid) * smooth(1.45, 1.75, v[:, 1] + 0.35 * smooth(1.0, 2.4, v[:, 2])) * smooth(-2.10, -1.90, v[:, 2]) * (v[:, 2] < 2.4) * (1 - arm_ * 0.8)
belly = smooth(-0.1, -0.6, n[:, 1]) * (1 - head) * (1 - arm_)
m.push(0.030 * low * (1 - inside))
sq = v - flow * (np.einsum("ij,ij->i", v, flow) * 0.30)[:, None]
wr = ridged(sq, 4.2, 4)
wr2 = ridged(sq, 11.0, 3, offset=5.0)
m.push((1 - inside) * (-0.024 * smooth(0.70, 0.95, wr) * (1 - 0.5 * head) - 0.0085 * smooth(0.70, 0.95, wr2)))
# pebbles grown into the hide, larger on the limbs and the head
size = 0.085 + 0.060 * smooth(-0.2, 0.7, n[:, 1]) - 0.050 * head - 0.030 * handm
size = np.maximum(m.relax(size, 6), 0.040)
smask = (inside < 0.1) & (eyed > 0.050) & (belly < 0.6) & (back < 0.4)
idx = m.scatter(size * 0.95, smask, seed=5)
log("galets", len(idx))


def pebble(u, w, r):
    q = np.maximum.reduce([np.abs(u * (0.95 + 0.2 * r[0]) + 0.25 * w), np.abs(w * 1.08 - 0.2 * u), np.abs(0.72 * u + 0.72 * w + 0.1 * r[2]), np.abs(0.72 * u - 0.72 * w)])
    body = 1 - smooth(0.70, 0.98, q)
    return (0.20 + 0.10 * r[1] + 0.07 * (u * (r[2] - 0.5) + w * (r[0] - 0.5)) * 2) * body, body


hs, es, rs = m.stamp(idx, flow, size, pebble, reach=1.0)
m.push(hs * (1 - inside) * (1 - 0.42 * head) * smooth(0.0, 0.05, eyed))
# slabs of broken street fused into the brow, the cheeks, the shoulder and the shovel arm
outw = n[:, 0] * np.sign(v[:, 0])
armz = (1 - smooth(0.0, 0.05, near("arm"))) * smooth(0.10, 0.45, np.maximum(outw, n[:, 1])) * (v[:, 1] > 0.50)
headz = head * smooth(0.05, 0.40, np.maximum(n[:, 1], 0.85 * outw)) * (v[:, 2] < -2.60) * (v[:, 2] > -3.62) * (eyed > 0.085) * (near("jaw") > 0.03)
zone = np.maximum(armz, headz) * (inside < 0.1)
psize = np.where(headz > 0.3, 0.165 - 0.075 * smooth(-3.15, -3.60, v[:, 2]), 0.165)
psize = np.maximum(m.relax(psize.astype(F), 6), 0.07)
ip = m.scatter(psize * 1.02, zone > 0.45, seed=11)
log("dalles", len(ip))


def slab(u, w, r):
    a0 = r[0] * 6.2832
    q = np.zeros_like(u)
    for k in range(5):
        a = a0 + k * 1.2566 + 0.55 * np.sin(r[1] * 40 + k * 2.3)
        q = np.maximum(q, (u * np.cos(a) + w * np.sin(a)) / (0.70 + 0.16 * np.sin(r[2] * 60 + k * 1.9)))
    body = 1 - smooth(0.93, 1.03, q)
    tilt = u * (r[3] - 0.35) * 0.32 + w * (r[1] - 0.5) * 0.30
    step_ = 0.055 * np.floor((u * np.cos(a0 * 1.7) + w * np.sin(a0 * 1.7)) * 2.2 + r[2] * 3) / 2.2
    return (0.30 + 0.10 * r[2] + tilt + step_) * body, body


hp, ep, rp = m.stamp(ip, flow, psize, slab, reach=1.15)
hp, ep = hp * (zone > 0.05), ep * (zone > 0.05)
gap = np.clip(m.relax((zone > 0.45).astype(F), 4), 0, 1) * (1 - np.clip(ep, 0, 1))
m.push((hp * (1 - 0.30 * head) - 0.016 * gap - 0.010 * ep * smooth(0.72, 0.95, ridged(v, 6.0, 3, offset=2.0))) * smooth(0.03, 0.09, eyed))
# amber nodules under the shell
top = back > 0.55
arad = np.clip(0.125 + 0.16 * fbm(v, 1.9, 2, offset=31.0), 0.050, 0.215).astype(F)          # clusters of large nodules, beads between
ix = m.scatter(arad * 1.45, top, seed=7)
hn, en, rn = m.stamp(ix, flow, arad, lambda u, w, r: (0.55 * np.sqrt(np.clip(1 - (u * u + w * w) / (0.5 + 0.4 * r[1]), 0, 1)), np.clip(1 - (u * u + w * w) / (0.5 + 0.4 * r[1]), 0, 1)), reach=1.0)
m.push(hn - 0.03 * back * (hn <= 0))
v, n = m.v, m.normals()
cavity = np.clip(0.5 + m.cavity(8) * 55, 0, 1)
m.a.update(mouth=np.clip(inside, 0, 1), lids=1 - smooth(0, 0.016, eyed), cavity=cavity, dorsal=n[:, 1] * 0.5 + 0.5, rock=es * (1 - np.clip(inside, 0, 1)) * (1 - gap), rnd=np.where(ep > 0.4, rp, rs), slab=np.clip(ep, 0, 1), gap=gap, muzzle=smooth(-3.35, -3.70, v[:, 2]) * head, raw=back, amber=np.clip(en, 0, 1), belly=belly,
           headm=head, height=v[:, 1], tongue=1 - smooth(0, 0.012, near("tongue")), hand=handm)
hi = m.object("high")

# ---------------------------------------------------------------- shell: overlapping slabs in three blocks
class Arch:
    """Slab arched over the back between z0 and z1, thicker and higher at its rear edge."""

    def __init__(s, z0, z1, lift0, lift1, thick, drop, seed):
        s.t = Tube(SP, [r + 0.02 for r in RX], [(a + 0.02, b) for a, b in RY], n=60, p=2.25)
        s.z0, s.z1, s.l0, s.l1, s.th, s.drop, s.seed = z0, z1, lift0, lift1, thick, drop, seed
        s.name = None

    def bounds(s):
        return np.array([-1.75, 0.55, s.z0 - 0.15]), np.array([1.75, 3.25, s.z1 + 0.25])

    def __call__(s, x, y, z):
        d = s.t(x, y, z)
        f = np.clip((z - s.z0) / (s.z1 - s.z0), 0, 1)
        lift = s.l0 + (s.l1 - s.l0) * f
        cy = np.interp(z, [p[2] for p in SP], [p[1] for p in SP])
        a = np.abs(np.arctan2(x, y - cy + 0.35))
        wave = 0.10 * np.sin(a * 5.0 + s.seed) + 0.05 * np.sin(a * 11.0 + s.seed * 2.0)
        mid_ = np.abs(d - lift) - s.th * (0.75 + 0.35 * f)
        e = np.maximum.reduce([mid_, (s.z0 + 0.4 * wave) - z, z - (s.z1 + wave - 0.10 * a), (a - s.drop) * 0.9])
        return e.astype(np.float32)


SPAN = [(-2.34, -1.45), (-1.62, -0.88), (-0.98, -0.22), (-0.26, 0.46), (0.34, 1.02), (0.96, 1.56), (1.48, 2.04), (1.96, 2.52)]
GROUPS = [(0, 1, 2), (3, 4), (5, 6, 7)]
shells = []
for g, rows in enumerate(GROUPS):
    f2 = Field(LO, HI, H * 0.95)
    for i in rows:
        z0, z1 = SPAN[i]
        f2.add(Arch(z0, z1, 0.055, 0.185 - 0.010 * i, 0.062 - 0.003 * i, 1.50 - 0.04 * i, i * 1.7), 0.006, f"row{i}")
    sm = f2.mesh()
    shells.append(sm)
sh = join_meshes(shells)
grp = np.concatenate([np.full(len(q.v), g) for g, q in enumerate(shells)])
sv, sn = sh.v, sh.normals()
cy = np.interp(sv[:, 2], [p[2] for p in SP], [p[1] for p in SP])
ang = np.arctan2(sv[:, 0], sv[:, 1] - cy + 0.35)
rowi = np.zeros(len(sv))
for i, (z0, z1) in enumerate(SPAN):
    rowi[sv[:, 2] > (z0 + 0.10)] = i
# split into slabs: deep joints, each slab tilted, chipped edges, strata
off_ = np.where(rowi % 2 == 0, 0.0, 0.5)
cellw = 0.52
u = ang / cellw + off_ + 0.10 * fbm(sv, 1.6, 3)
joint = np.abs(u - np.round(u)) * cellw
slab_id = np.floor(u + 0.5) * 7.3 + rowi * 3.1 + grp
r1_ = np.mod(np.sin(slab_id * 12.9898) * 43758.5453, 1.0)
r2_ = np.mod(np.sin(slab_id * 78.233) * 12543.123, 1.0)
outer = smooth(0.0, 0.4, np.einsum("ij,ij->i", sn, unit(np.stack([sv[:, 0], sv[:, 1] - cy + 0.2, 0 * cy], 1))))
wob = 0.020 * fbm(sv, 5.0, 3, offset=5.0)
cut_ = 1 - smooth(0.012, 0.055, joint + wob)
sh.push(outer * (0.055 * (r1_ - 0.4) + 0.10 * (r2_ - 0.5) * (u - np.round(u)) - 0.085 * cut_ + 0.030 * fbm(sv, 1.4, 4)))
strata = ridged(sv * np.array([1, 1, 2.2]) + 0.12 * fbm(sv, 2.0, 3)[:, None], 3.1, 4)
c1, c2, _ = cells(sv + 0.05 * fbm(sv, 4.0, 2)[:, None], 3.4)
chip = smooth(0.10, 0.02, c2 - c1)
sh.push(-0.030 * smooth(0.72, 0.95, strata) - 0.020 * chip + 0.012 * fbm(sv, 7.0, 3) - 0.010 * smooth(0.75, 0.95, ridged(sv, 9.0, 3)))
sv, sn = sh.v, sh.normals()
moss = smooth(0.42, 0.85, sn[:, 1] + 0.45 * fbm(sv, 1.3, 4, offset=9.0)) * outer
sh.push(0.012 * moss)
scav = np.clip(0.5 + sh.cavity(8) * 42, 0, 1)
sh.a.update(cavity=scav, dorsal=sn[:, 1] * 0.5 + 0.5, rnd=r1_.astype(F), moss=moss, joint=cut_, outer=outer)
shi = sh.object("shell_high")

# ---------------------------------------------------------------- materials
N = Nodes("skin")
h1, hh1 = N.surface("Leather030", 0.60, (0.098, 0.074, 0.058), 0.20, 1.0)
rk, rh = N.surface("dark_rock_02", 0.90, (0.165, 0.150, 0.130), 0.55, 1.2, warp=0.06)
col = N.mix(h1, (0.225, 0.165, 0.125), N.mul(N.step(N.attr("dorsal"), 0.45, 0.10), 0.6))
col = N.mix(col, (0.075, 0.058, 0.048), N.mul(N.step(N.noise(1.8, 5, offset=1.0), 0.48, 0.68), 0.55))
rockm = N.step(N.add(N.attr("rock"), N.mul(N.sub(N.noise(9, 4), 0.5), 0.5)), 0.15, 0.55)
rk = N.mix(rk, (0.30, 0.265, 0.21), N.mul(N.step(N.attr("rnd"), 0.55, 1.0), 0.55))      # pale limestone
rk = N.mix(rk, (0.060, 0.058, 0.058), N.mul(N.step(N.attr("rnd"), 0.42, 0.05), 0.60))   # slate and tar
col = N.mix(col, rk, N.mul(rockm, 0.92))
s2, sh2_ = N.surface("Rock016", 0.70, (0.245, 0.232, 0.205), 0.60, 1.1, warp=0.03)
slabm = N.step(N.add(N.attr("slab"), N.mul(N.sub(N.noise(11, 4), 0.5), 0.35)), 0.40, 0.60)
s2 = N.mix(s2, (0.100, 0.096, 0.090), N.mul(N.step(N.attr("rnd"), 0.55, 0.15), 0.62))
lic, lh_ = N.surface("lichen_rock", 0.70, (0.300, 0.300, 0.225), 0.6, 0.9)
s2 = N.mix(s2, lic, N.mul(N.step(N.noise(3.4, 6, offset=21.0), 0.50, 0.60), 0.75))
col = N.mix(col, s2, slabm)
col = N.mix(col, (0.036, 0.028, 0.022), N.mul(N.attr("gap"), 0.80))
col = N.mix(col, (0.050, 0.038, 0.030), N.mul(N.attr("muzzle"), 0.62))
hgt = N.mixf(N.mixf(N.mul(hh1, 0.9), rh, rockm), sh2_, slabm)
col = N.mix(col, (0.030, 0.023, 0.019), N.mul(N.step(N.attr("cavity"), 0.55, 0.94), 0.85))
col = N.mix(col, (0.33, 0.295, 0.235), N.mul(N.step(N.attr("cavity"), 0.38, 0.06), 0.40))
dust = N.step(N.add(N.attr("dorsal"), N.mul(N.sub(N.noise(2.6, 5, offset=8.0), 0.5), 0.8)), 0.62, 0.92)
col = N.mix(col, (0.27, 0.225, 0.165), N.mul(dust, 0.22))
rawc = N.mix((0.115, 0.045, 0.030), (0.235, 0.105, 0.060), N.noise(7, 5, offset=2.0))
col = N.mix(col, rawc, N.mul(N.attr("raw"), 0.92))
amb = N.step(N.attr("amber"), 0.06, 0.30)
col = N.mix(col, N.mix((0.21, 0.062, 0.012), (0.52, 0.21, 0.040), N.step(N.noise(8, 5, distortion=1.5), 0.35, 0.68)), amb)
mt = N.attr("mouth")
flesh = N.mix((0.12, 0.045, 0.040), (0.28, 0.13, 0.115), N.noise(9, 4))
col = N.mix(col, N.mix(flesh, (0.33, 0.17, 0.15), N.attr("tongue")), mt)
col = N.mix(col, (0.030, 0.025, 0.023), N.mul(N.attr("lids"), 0.8))
rough = N.mixf(0.72, 0.88, rockm)
rough = N.mixf(rough, 0.42, N.attr("raw"))
rough = N.mixf(rough, 0.18, amb)
rough = N.mixf(rough, 0.45, mt)
rough = N.mixf(rough, 0.52, N.mul(N.attr("muzzle"), 0.8))
ooze = N.step(N.noise(4.5, 5, 0.6, distortion=2.0, offset=12.0), 0.56, 0.62)
glow = N.math("MAXIMUM", N.mul(amb, 1.0), N.mul(N.mul(N.attr("raw"), ooze), 0.45))
hi.data.materials.append(N.finish(col, hgt, rough, glow, bump=0.014))

M = Nodes("shell")
a1, ah = M.surface("dark_rock_02", 1.25, (0.250, 0.232, 0.200), 0.55, 1.1, warp=0.05)
a2, ah2 = M.surface("Rock016", 0.85, (0.300, 0.280, 0.240), 0.45, 0.9, warp=0.04)
li, lih = M.surface("lichen_rock", 0.95, (0.310, 0.310, 0.255), 0.6, 0.9)
sel = M.step(M.add(M.mul(M.attr("rnd"), 0.7), M.mul(M.noise(1.6, 4), 0.5)), 0.42, 0.62)
c = M.mix(a1, a2, sel)
hh = M.mixf(ah, ah2, sel)
lk = M.mul(M.step(M.noise(2.2, 6, offset=3.0), 0.50, 0.62), M.step(M.attr("dorsal"), 0.35, 0.7))
c = M.mix(c, li, M.mul(lk, 0.80))
c = M.mix(c, (0.42, 0.385, 0.315), M.mul(M.step(M.attr("cavity"), 0.42, 0.06), 0.50))
c = M.mix(c, (0.040, 0.034, 0.028), M.mul(M.step(M.attr("cavity"), 0.56, 0.95), 0.80))
c = M.mix(c, (0.25, 0.155, 0.075), M.mul(M.mul(M.step(M.noise(1.2, 5, offset=6.0), 0.56, 0.68), M.sub(1.0, lk)), 0.40))
g1, gh1 = M.surface("Moss001", 0.60, (0.140, 0.150, 0.048), 0.45, 1.1)
g2, gh2 = M.surface("Moss003", 0.50, (0.085, 0.108, 0.034), 0.35, 0.8)
mm = M.step(M.add(M.attr("moss"), M.mul(M.sub(gh1, hh), 0.35)), 0.42, 0.62)
c = M.mix(c, M.mix(g1, g2, M.step(M.noise(1.6, 4, offset=1.0), 0.42, 0.6)), mm)
hh = M.mixf(hh, M.add(gh1, 0.2), mm)
c = M.mix(c, (0.085, 0.045, 0.028), M.mul(M.sub(1.0, M.attr("outer")), 0.75))
shi.data.materials.append(M.finish(c, hh, M.mixf(0.84, 0.95, mm), M.mul(M.mul(M.attr("joint"), M.step(M.noise(1.3, 3, offset=14.0), 0.52, 0.66)), 0.30), bump=0.018))

# ---------------------------------------------------------------- horn: shovels, mandibles, teeth
shovel, sb = [], []
for i, (x, dz) in enumerate(FING):
    L = [0.42, 0.56, 0.62, 0.56, 0.40][i]
    b0 = np.array([x, 0.31, -2.30 - dz], F)
    pts = [b0, b0 + (0.02 * (i - 2), 0.05, -L * 0.42), b0 + (0.045 * (i - 2), -0.03, -L * 0.80), b0 + (0.06 * (i - 2), -0.285, -L * 0.98)]
    for q, k in (("l", -1), ("r", 1)):
        shovel.append(tube_mesh(np.array(pts) * (k, 1, 1), [0.085, 0.098, 0.066, 0.008], 10, 20, flat=0.62, up=(0, 1, 0)))
        sb.append("f_to_" + q)
hclaw = []
for x in TH:
    for q, k in (("l", -1), ("r", 1)):
        hclaw.append(tube_mesh(np.array([(x, 0.115, 0.98), (x, 0.12, 0.84), (x, 0.02, 0.72)], F) * (k, 1, 1), [0.055, 0.046, 0.006], 8, 12))
        sb.append("h_to_" + q)
mand = {}
for q, k in (("l", -1), ("r", 1)):
    main = tube_mesh(np.array([(0.50, 1.18, -3.02), (0.66, 1.08, -3.36), (0.62, 0.98, -3.78), (0.34, 0.95, -4.08), (0.10, 0.96, -4.14)], F) * (k, 1, 1), [0.135, 0.150, 0.120, 0.075, 0.008], 12, 30, flat=0.72, wobble=0.05, seed=3)
    spurs = [tube_mesh(np.array([p, p + d * 0.55, p + d], F) * (k, 1, 1), [r, r * 0.72, 0.005], 8, 9) for p, d, r in (
        (np.array((0.62, 1.00, -3.62)), np.array((-0.20, 0.03, -0.05)), 0.062), (np.array((0.50, 0.96, -3.90)), np.array((-0.17, 0.02, 0.04)), 0.050), (np.array((0.68, 1.09, -3.40)), np.array((0.16, 0.10, -0.10)), 0.050))]
    mand[q] = [main] + spurs
tu, tl = [], []
for k in (1, -1):
    for i in range(5):
        z = -3.62 + i * 0.12
        x = [0.12, 0.215, 0.265, 0.29, 0.305][i]
        y = float(np.interp(-z, [2.95, 3.20, 3.45, 3.75], [1.12, 1.045, 0.99, 0.965]))
        tu.append(((x * k, y + 0.05, z), (x * k, y - 0.055, z + 0.01), 0.050))
        tl.append(((x * 0.92 * k, y - 0.07, z + 0.06), (x * 0.92 * k, y + 0.035, z + 0.05), 0.046))

views = {
    "side": ((-10.5, 1.9, -0.2), (0, 1.25, -0.2), 48), "q": ((-4.4, 1.75, -7.2), (0, 1.2, -1.2), 55),
    "head": ((-1.9, 1.55, -5.3), (0, 1.20, -3.2), 45), "top": ((-5.0, 5.2, -4.6), (0, 1.5, -0.2), 55),
}
if PREVIEW:
    eye_ball(EYE, EYE_R, (0.42, 0.20, 0.04))
    hm = bpy.data.materials.new("horn")
    hm.use_nodes = True
    hm.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.20, 0.15, 0.105, 1)
    hm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.45
    for t in shovel + hclaw + mand["l"] + mand["r"] + [cone_teeth(tu), cone_teeth(tl)]:
        t.object("h").data.materials.append(hm)
    preview(NAME, args[-1], views, args[1])

# ---------------------------------------------------------------- rig
rig = Rig()
rig.add("pelvis", (0, 1.40, 1.45))
rig.add("spine", (0, 1.58, 0.55), "pelvis")
rig.add("chest", (0, 1.60, -0.45), "spine")
rig.add("neck1", (0, 1.46, -1.95), "chest")
rig.add("head", (0, 1.36, -2.62), "neck1", tail=(0, 1.1, -3.6))
rig.add("jaw", (0, 1.10, -2.78), "head", tail=(0, 0.9, -3.6))
rig.side("mand", (0.50, 1.20, -3.00), "head", tail=(0.4, 0.95, -4.0))
TJ = [(0, 1.14, 2.20), (0, 0.90, 2.80), (0, 0.72, 3.35)]
for i, p in enumerate(TJ):
    rig.add(f"tail{i + 1}", p, f"tail{i}" if i else "pelvis", tail=SP[-1] if i == 2 else None)
JF = [(0.86, 1.48, -1.38), (1.18, 0.92, -1.38), (1.20, 0.40, -1.98), (1.21, 0.30, -2.26)]
JH = [(0.66, 1.28, 1.36), (0.94, 0.70, 1.10), (0.92, 0.27, 1.52), (0.93, 0.13, 1.10)]
for tag, J, par in (("f", JF, "chest"), ("h", JH, "pelvis")):
    rig.side(tag + "_up", J[0], par)
    rig.side(tag + "_lo", J[1], tag + "_up")
    rig.side(tag + "_ft", J[2], tag + "_lo")
    rig.side(tag + "_to", J[3], tag + "_ft", tail=np.array(J[3]) + (0, 0, -0.3))
seg = {
    "pelvis": [((0, 1.34, 1.95), (0, 1.48, 1.15), 0.62, 0.85)], "spine": [((0, 1.55, 0.85), (0, 1.60, 0.1), 0.98, 1.06)], "chest": [((0, 1.60, -0.25), (0, 1.50, -1.55), 1.06, 0.90)],
    "neck1": [((0, 1.44, -2.05), (0, 1.36, -2.50), 0.66, 0.56)], "head": [((0, 1.34, -2.90), (0, 1.10, -3.65), 0.46, 0.22)],
    "tail1": [((0, 1.12, 2.25), (0, 0.94, 2.72), 0.48, 0.34)], "tail2": [((0, 0.88, 2.86), (0, 0.74, 3.28), 0.32, 0.22)], "tail3": [((0, 0.70, 3.42), (0, 0.53, 3.95), 0.20, 0.06)],
}
for q, k in (("l", -1), ("r", 1)):
    f = lambda p: tuple(np.array(p, float) * (k, 1, 1))
    seg["f_up_" + q] = [(f((0.98, 1.34, -1.40)), f((1.16, 1.00, -1.40)), 0.36, 0.28)]
    seg["f_lo_" + q] = [(f((1.20, 0.86, -1.48)), f((1.20, 0.46, -1.90)), 0.26, 0.20)]
    seg["f_ft_" + q] = [(f((1.20, 0.36, -2.04)), f((1.20, 0.34, -2.14)), 0.26, 0.26)]
    seg["f_to_" + q] = [(f((1.20, 0.31, -2.36)), f((1.20, 0.31, -2.44)), 0.26, 0.26)]
    seg["h_up_" + q] = [(f((0.76, 1.12, 1.28)), f((0.92, 0.76, 1.12)), 0.32, 0.24)]
    seg["h_lo_" + q] = [(f((0.94, 0.62, 1.20)), f((0.92, 0.34, 1.46)), 0.20, 0.14)]
    seg["h_ft_" + q] = [(f((0.92, 0.20, 1.50)), f((0.92, 0.16, 1.24)), 0.13, 0.15)]
    seg["h_to_" + q] = [(f((0.93, 0.12, 1.02)), f((0.93, 0.11, 0.94)), 0.15, 0.15)]


def label(c):
    s = (c[:, 0] > 0).astype(int)
    q = lambda *k: np.min([fld.near(i, c) for i in k], 0)
    dh, da, dl = q("skull", "jaw", "cheek", "brow", "nasal", "socketm"), q("arm", "hand"), q("thigh", "shank", "foot")
    ax_, z = np.abs(c[:, 0]), c[:, 2]
    top_ = c[:, 1] > np.interp(z, [p[2] for p in SP], [p[1] - 0.15 for p in SP])
    out = s + 2 * top_
    out[z > 1.9] = 4 + s[z > 1.9]
    out[z < -2.12] = 6 + s[z < -2.12]
    w = (da < 0.17) & (ax_ > 0.86) & (c[:, 1] < 1.42)
    out[w] = (8 + 2 * s + (c[:, 2] > np.interp(c[:, 1], [0.3, 0.95, 1.4], [-2.05, -1.40, -1.40])))[w]
    hn_ = w & (z < -2.02)
    out[hn_] = 12 + 2 * s[hn_] + (c[hn_][:, 1] > 0.335)
    l = (dl < 0.09) & (c[:, 1] < 0.95) & (ax_ > 0.58)
    out[l] = (16 + 2 * s + (ax_ < 0.93))[l]
    ft = l & (c[:, 1] < 0.21) & (z < 1.45)
    out[ft] = (20 + 2 * s + (c[:, 1] < 0.09))[ft]
    hd_ = (dh < 0.12) & (z < -2.72)
    out[hd_] = 24 + s[hd_]
    slit_y = np.interp(-z, [2.75, 2.95, 3.20, 3.45, 3.75], [1.16, 1.12, 1.045, 0.99, 0.965])
    jw = hd_ & (c[:, 1] < slit_y) & (z < -2.86) & (fld.near("jaw", c) < 0.05)
    out[jw] = 26 + s[jw]
    out[fld.near("mouth", c) < 0.012] = 28 + (c[fld.near("mouth", c) < 0.012][:, 1] > slit_y[fld.near("mouth", c) < 0.012])
    return out


def fix(lm, W):
    lv = lm.v
    slit = np.interp(-lv[:, 2], [2.70, 2.95, 3.20, 3.45, 3.75], [1.17, 1.12, 1.045, 0.99, 0.965])
    j = smooth(-2.78, -3.08, lv[:, 2]) * smooth(0.02, -0.02, lv[:, 1] - slit)
    j = lm.relax(j, 2)
    fr = lv[:, 2] < -3.12
    j[fr & (lv[:, 1] < slit)] = 1
    j[fr & (lv[:, 1] >= slit)] = 0
    W = W * (1 - j)[:, None]
    W[:, rig.i["jaw"]] += j
    return W


a = m.a
detail = np.clip((1 - smooth(0.05, 0.40, d_head)) * 0.8 + 0.12 + 0.3 * handm, 0, 1)
ob, lm, W, arm = assemble(NAME, m, hi, N, 30000, detail, label, lambda c: 1.0 + 0.7 * (1 - smooth(0.0, 0.35, np.min([fld.near(k, c) for k in ("skull", "jaw", "cheek")], 0))),
                          rig, seg, 0.055, 9, extrude=0.022, ray=0.06, fix=fix, vertex=lambda s: np.stack([np.zeros(len(s)), a["mouth"][s], a["raw"][s], np.exp(-((m.v[s, 2] + 0.2) / 0.9)**2) * smooth(0.5, 0.9, np.abs(m.v[s, 0]))], 1))
obs = [ob]

# shell: one bake for the three blocks, which then become separate objects
gsrc = grp.copy()


def slabel(c):
    i = nearest(sh.v, c)
    return (gsrc[i] * 40 + np.clip(rowi[i], 0, 9) * 4 + (sh.a["outer"][i] < 0.35) * 2 + (c[:, 0] > 0)).astype(int)


def swrap(s):
    return np.stack([sh.a["moss"][s], gsrc[s] / 2.0, np.zeros(len(s)), np.zeros(len(s))], 1)


sob, slm, SW, _ = assemble(NAME + "_shell", sh, shi, M, 20000, np.full(len(sh.v), 0.3, F), slabel, lambda c: np.ones(len(c)), rig,
                           {k: seg[k] for k in ("pelvis", "spine", "chest")}, 0.02, 0, extrude=0.022, ray=0.06, vertex=swrap)
near_g = gsrc[nearest(sh.v, slm.v)]
W2 = np.zeros((len(slm.v), len(rig.j)), F)
for g, b in enumerate(("chest", "spine", "pelvis")):
    W2[near_g == g, rig.i[b]] = 1
bind(sob, rig, W2, arm)
fs = faces_of(sob)
fg = near_g[fs[:, 0]]
import bmesh
for g in range(3):
    o = sob.copy()
    o.data = sob.data.copy()
    o.name = o.data.name = f"shell_{'abc'[g]}"
    bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if fg[f.index] != g], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    obs.append(o)
bpy.data.objects.remove(sob)


def solid(name, meshes, bones):
    j = join_uv(meshes)
    o = with_uv(j, name)
    w = np.zeros((len(j.v), len(rig.j)), F)
    off = 0
    for q, b in zip(meshes, bones if isinstance(bones, list) else [bones] * len(meshes)):
        w[off:off + len(q.v), rig.i[b]] = 1
        off += len(q.v)
    bind(o, rig, w, arm)
    obs.append(o)


solid("claws", shovel + hclaw, sb)
solid("mandible_l", mand["l"], "mand_l")
solid("mandible_r", mand["r"], "mand_r")
solid("teeth_up", [cone_teeth(tu)], "head")
solid("teeth_low", [cone_teeth(tl)], "jaw")
LEG = lambda t, f: [{"bones": [f"{t}_up_{q}", f"{t}_lo_{q}", f"{t}_ft_{q}", f"{t}_to_{q}"], "front": f, "side": k} for q, k in (("l", -1), ("r", 1))]
top_pl = (sh.a["moss"] > 0.55) & (sn[:, 1] > 0.70)
export(NAME, obs, arm, {
    "name": NAME, "bones": rig_info(rig), "legs": LEG("f", True) + LEG("h", False),
    "spine": ["pelvis", "spine", "chest"], "neck": ["neck1", "head"], "tail": ["tail1", "tail2", "tail3"], "jaw": "jaw", "jaw_open": 0.7,
    "eyes": [{"at": EYE * (k, 1, 1), "r": EYE_R, "look": LOOK * (k, 1, 1), "bone": "head"} for k in (-1, 1)],
    "mouth": (0, 1.0, -3.65), "height": 2.8, "length": 7.6,
    "hits": [hit("head", "head", (0, 1.34, -2.98), 0.46), hit("head", "head", (0, 1.12, -3.45), 0.36)] + both("mandibles", "mand_", (0.60, 1.03, -3.60), 0.26)
    + [hit("shell", "chest", (0, 2.02, -1.55), 0.72), hit("shell", "chest", (0, 2.10, -0.70), 0.78), hit("shell", "spine", (0, 2.08, 0.30), 0.78), hit("shell", "pelvis", (0, 1.80, 1.20), 0.70), hit("shell", "pelvis", (0, 1.42, 1.95), 0.50),
       hit("core", "chest", (0, 2.10, -0.90), 0.72), hit("core", "spine", (0, 2.08, 0.25), 0.74),
       hit("belly", "chest", (0, 0.98, -0.95), 0.62), hit("belly", "spine", (0, 0.95, 0.15), 0.66), hit("body", "neck1", (0, 1.42, -2.25), 0.60), hit("body", "tail1", (0, 1.05, 2.45), 0.42), hit("body", "tail3", (0, 0.65, 3.5), 0.26)]
    + both("body", "chest", (0.72, 1.45, -0.6), 0.55) + both("body", "spine", (0.66, 1.42, 0.45), 0.52)
    + both("legs", "f_up_", (1.08, 1.18, -1.40), 0.38) + both("legs", "f_lo_", (1.20, 0.66, -1.70), 0.32) + both("legs", "f_to_", (1.20, 0.28, -2.45), 0.34)
    + both("legs", "h_up_", (0.88, 0.92, 1.20), 0.36) + both("legs", "h_ft_", (0.92, 0.25, 1.35), 0.26),
    "circles": [{"bone": "chest", "at": (0, 0, -1.2), "r": 1.15}, {"bone": "pelvis", "at": (0, 0, 0.9), "r": 1.0}, {"bone": "head", "at": (0, 0, -3.0), "r": 0.6}],
    "carve": [{"id": "head", "at": (0, 1.2, -3.2), "bone": "head"}, {"id": "shell", "at": (0, 1.8, 0.0), "bone": "spine"}, {"id": "claw", "at": (1.1, 0.5, -1.9), "bone": "f_ft_r"}, {"id": "rump", "at": (0, 1.3, 1.8), "bone": "pelvis"}],
    "plants": [],
})
