"""Braisard : salamandre géante des fourneaux.

Corps bas et rampant (ménopome, salamandre du Japon), tête plate et très large, branchies externes en panaches, peau à
plis sous une croûte de scories craquelée. Sur le dos, trois coulées de laitier cordé, détachables ; dessous, la chair
incandescente. Crête de verre de laitier sur la nuque, masse de scories au bout de la queue.
1,9 m au garrot, 2,6 m à la crête, 9,8 m de long.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beast_kit import *

NAME = "braisard"
args = argv()
PREVIEW = "preview" in args
H = 0.0205 if PREVIEW else 0.0150

reset()
LO, HI = (-2.15, -0.05, -4.45), (2.15, 2.35, 6.05)
fld = Field(LO, HI, H)
A, C = fld.add, fld.cut

# ---------------------------------------------------------------- trunk and tail
SP = [(0, 1.04, -2.60), (0, 1.10, -2.10), (0, 1.17, -1.50), (0, 1.20, -0.70), (0, 1.18, 0.15), (0, 1.15, 0.95), (0, 1.12, 1.60), (0, 1.02, 2.25), (0, 0.90, 2.95), (0, 0.79, 3.65), (0, 0.72, 4.30), (0, 0.70, 4.95)]
RX = [0.68, 0.74, 0.90, 0.99, 1.00, 0.92, 0.80, 0.58, 0.40, 0.29, 0.23, 0.24]
RY = [(0.33, 0.36), (0.44, 0.46), (0.58, 0.60), (0.66, 0.70), (0.66, 0.72), (0.62, 0.66), (0.58, 0.58), (0.56, 0.48), (0.50, 0.38), (0.41, 0.30), (0.32, 0.25), (0.28, 0.24)]
A(Tube(SP, RX, RY, n=66, p=2.2), 0, "torso")
A(Ball((0.55, 1.28, -1.52), (0.40, 0.38, 0.50)), 0.20, "torso")
A(Ball((0.48, 1.24, 1.36), (0.38, 0.38, 0.52)), 0.20, "torso")
# loose fold of skin along the flank, as on the giant salamanders
zz = np.linspace(-1.05, 1.02, 22)
FOLD = [(0.905 + 0.05 * np.sin(z * 2.2 + 0.6) - 0.10 * ((z + 0.05) / 1.1)**2, 0.76 + 0.045 * np.sin(z * 10.5) + 0.03 * np.sin(z * 4.3), z) for z in zz]
A(Tube(FOLD, 0.052 + 0.016 * np.sin(zz * 10.5 + 1.2), 0.036 + 0.010 * np.cos(zz * 8.0), n=64), 0.075, "fold")
FOLD2 = [(0.70, 0.86, -2.86), (0.755, 0.80, -2.62), (0.77, 0.86, -2.38), (0.80, 0.80, -2.14), (0.86, 0.84, -1.94)]
A(Tube(FOLD2, [0.040, 0.062, 0.050, 0.060, 0.030]), 0.07, "fold")

# ---------------------------------------------------------------- sprawling limbs
A(Tube([(0.52, 1.18, -1.60), (0.94, 1.13, -1.46), (1.32, 1.00, -1.30)], [0.42, 0.37, 0.275], [0.40, 0.33, 0.265]), 0.15, "arm")
A(Ball((1.33, 1.02, -1.24), (0.275, 0.255, 0.275)), 0.08, "arm")
A(Tube([(1.33, 1.02, -1.26), (1.43, 0.70, -1.42), (1.44, 0.30, -1.72)], [0.270, 0.305, 0.205], [0.270, 0.265, 0.185], up=(0, 0, 1)), 0.08, "forearm")
A(Ball((1.47, 0.18, -1.86), (0.265, 0.130, 0.255)), 0.08, "hand")
FING = [(-0.80, 0.42), (-0.26, 0.52), (0.28, 0.52), (0.84, 0.42)]
TOES = [(-0.92, 0.36), (-0.45, 0.47), (0.02, 0.53), (0.49, 0.49), (1.00, 0.39)]


def digits(c, fan, r, turn=0.10):
    """Fat splayed toes with swollen tips: base, knuckle and tip of each."""
    out = []
    for a, L in fan:
        d = np.array([np.sin(a + turn), 0, -np.cos(a + turn)], F)
        b = np.array(c, F) + d * 0.15
        k = b + d * L * 0.48 + (0, 0.035, 0)
        t = b + d * L * 0.88 + (0, -0.055, 0)
        A(Tube([b, k, t], [r * 1.05, r * 0.92, r * 0.98], [r * 0.95, r * 0.86, r * 0.80]), 0.035, "hand")
        out.append((t, d, r))
    return out


NF = digits((1.47, 0.155, -1.86), FING, 0.094)
A(Tube([(0.46, 1.16, 1.40), (0.90, 1.12, 1.22), (1.27, 0.99, 1.06)], [0.44, 0.40, 0.29], [0.42, 0.36, 0.275]), 0.15, "thigh")
A(Ball((1.28, 1.00, 1.02), (0.28, 0.265, 0.275)), 0.08, "thigh")
A(Tube([(1.28, 1.00, 1.05), (1.38, 0.68, 1.26), (1.40, 0.29, 1.56)], [0.275, 0.300, 0.195], [0.270, 0.260, 0.180], up=(0, 0, 1)), 0.08, "shank")
A(Ball((1.42, 0.175, 1.46), (0.250, 0.126, 0.285)), 0.08, "hand")
NH = digits((1.42, 0.150, 1.42), TOES, 0.086)

# ---------------------------------------------------------------- head: wide flat shovel, mouth from cheek to cheek
A(Tube([(0, 1.045, -2.62), (0, 1.040, -3.00), (0, 1.010, -3.42), (0, 0.970, -3.80), (0, 0.940, -4.08)], [0.74, 0.86, 0.805, 0.615, 0.34],
       [(0.32, 0.18), (0.32, 0.17), (0.255, 0.14), (0.165, 0.10), (0.095, 0.07)], n=34, p=2.35), 0.14, "skull")
A(Ball((0.45, 1.16, -2.92), (0.33, 0.26, 0.38)), 0.12, "cheek")                                                        # jaw muscles
A(Ball((0.53, 1.215, -3.43), (0.150, 0.110, 0.185)), 0.08, "socketm")
A(Tube([(0.30, 1.225, -3.78), (0.45, 1.325, -3.60), (0.615, 1.372, -3.38), (0.720, 1.32, -3.08)], [0.045, 0.080, 0.090, 0.055]), 0.05, "brow")
A(Tube([(0, 1.36, -2.80), (0, 1.325, -3.15), (0, 1.215, -3.55), (0, 1.08, -3.88)], [0.10, 0.085, 0.075, 0.05]), 0.09, "nasal")
A(Tube([(0.20, 1.20, -3.62), (0.19, 1.10, -3.86), (0.15, 1.02, -4.05)], [0.060, 0.058, 0.045]), 0.05, "nasal")
A(Tube([(0, 0.80, -2.60), (0, 0.765, -3.00), (0, 0.735, -3.42), (0, 0.745, -3.80), (0, 0.775, -4.04)], [0.68, 0.81, 0.765, 0.585, 0.32],
       [(0.15, 0.20), (0.110, 0.155), (0.085, 0.115), (0.070, 0.080), (0.055, 0.055)], n=34, p=2.3), 0.05, "jaw")
LIP = [(0.0, 0.890, -4.155), (0.25, 0.886, -4.105), (0.48, 0.878, -3.92), (0.670, 0.872, -3.66), (0.785, 0.884, -3.36), (0.830, 0.925, -3.08), (0.810, 0.985, -2.90)]
A(Tube(LIP, [0.034, 0.038, 0.040, 0.044, 0.050, 0.055, 0.045], n=40), 0.045, "lips")
A(Tube([(p[0] * 0.965, p[1] - 0.092, p[2] + 0.03) for p in LIP], [0.034, 0.036, 0.038, 0.040, 0.044, 0.046, 0.030], n=40), 0.045, "lipl")
A(Ball((0, 0.70, -2.72), (0.56, 0.24, 0.55)), 0.12, "throat")
SLIT_Z = [2.84, 2.98, 3.20, 3.45, 3.75, 4.05, 4.40]
SLIT_Y = [0.972, 0.905, 0.848, 0.832, 0.836, 0.846, 0.850]
C(Tube([(0, y, -z) for z, y in zip(SLIT_Z, SLIT_Y)], [0.74, 0.92, 0.95, 0.95, 0.95, 0.95, 0.95], [0.008, 0.012, 0.014, 0.016, 0.018, 0.020, 0.020], n=26), 0.010, "mouth")
C(Tube([(0, 0.93, -2.74), (0, 0.868, -3.08), (0, 0.842, -3.45), (0, 0.848, -3.78)], [0.46, 0.65, 0.60, 0.38], [0.100, 0.115, 0.090, 0.045]), 0.030, "mouth")
A(Tube([(0, 0.80, -2.92), (0, 0.775, -3.28), (0, 0.775, -3.62)], [0.30, 0.31, 0.20], [0.050, 0.050, 0.030]), 0.012, "tongue")
C(Ball((0.165, 1.030, -4.125), (0.036, 0.026, 0.06), axis=(-0.35, 0.2, 1)), 0.018, "nostril")
EYE = np.array([0.612, 1.245, -3.485], F)
LOOK = unit(np.array([0.74, 0.22, -0.64], F))
EYE_R = 0.066
fld.eye(EYE, EYE_R, LOOK, up=(-0.15, 1, 0.25), width=1.16, opening=0.60, lid=1.36, k=0.034)

# ---------------------------------------------------------------- slag boss at the end of the tail
for c, r in (((0, 0.76, 5.34), (0.52, 0.46, 0.60)), ((0.30, 0.96, 5.12), (0.30, 0.27, 0.33)), ((0.36, 0.58, 5.46), (0.30, 0.25, 0.34)), ((0, 1.02, 5.62), (0.30, 0.27, 0.28)), ((0.14, 0.62, 5.80), (0.25, 0.23, 0.20))):
    A(Ball(c, r), 0.09, "knob")
# creases of heavy flesh
for pts, dep, wid in (([(0.30, 1.52, -2.36), (0.66, 1.18, -2.32), (0.62, 0.72, -2.30)], 0.050, 0.045), ([(0.34, 1.60, -2.02), (0.72, 1.22, -1.98), (0.64, 0.70, -1.98)], 0.045, 0.045),
                      ([(0, 0.52, -2.52), (0.36, 0.55, -2.50), (0.62, 0.72, -2.52)], 0.035, 0.035), ([(0, 0.55, -2.16), (0.40, 0.58, -2.14), (0.66, 0.74, -2.12)], 0.035, 0.035),
                      ([(1.18, 1.18, -1.44), (1.32, 1.20, -1.42), (1.50, 1.04, -1.42)], 0.03, 0.03), ([(0.72, 1.42, 0.98), (0.98, 1.10, 0.90), (0.80, 0.68, 0.96)], 0.045, 0.04)):
    fld.fold(Tube(pts, [0.004] * len(pts), n=22), dep, wid)

m = fld.mesh()
HEADP = ("skull", "jaw", "brow", "cheek", "nasal", "socketm", "lips", "lipl")
m.refine((np.min([fld.near(k, m.v) for k in HEADP], 0) < 0.04) & (m.v[:, 2] < -2.75))

# ---------------------------------------------------------------- relief
v, n = m.v, m.normals()
near = lambda *names: np.min([fld.near(k, v) for k in names], 0)
ax = np.abs(v[:, 0])
d_head = near(*HEADP)
head = 1 - smooth(0.0, 0.18, d_head)
mouthd = near("mouth")
inside = (1 - smooth(0.0, 0.020, mouthd)) * (v[:, 2] < -2.80)
eyed = near("lid")
lips = 1 - smooth(0.0, 0.020, near("lips", "lipl"))
handm = 1 - smooth(0.0, 0.05, near("hand"))
limbm = 1 - smooth(0.0, 0.10, near("arm", "forearm", "thigh", "shank", "hand"))
knob = 1 - smooth(-0.02, 0.10, near("knob"))
foldm = 1 - smooth(0.0, 0.05, near("fold"))
sp_t = Tube([(0, 0.94, -4.1), (0, 1.02, -3.3)] + SP + [(0, 0.70, 5.8)], [0.1] * (3 + len(SP)), n=80)
_, tt = sp_t.param(v)
flow = sp_t.tangent(tt)
flow = unit(m.relax(unit(flow * (1 - limbm[:, None]) + np.array([[0.35, -0.85, -0.10]], F) * np.array([[1, 1, 1]], F) * limbm[:, None] * np.stack([np.sign(v[:, 0]), np.ones(len(v)), np.ones(len(v))], 1)), 6))
cyv = np.interp(v[:, 2], [p[2] for p in SP], [p[1] for p in SP])
around = np.abs(np.arctan2(v[:, 0], v[:, 1] - cyv + 0.25))                                  # 0 on the spine, pi under the belly
trunk = (1 - smooth(0.0, 0.08, near("torso"))) * (1 - 0.9 * smooth(0.10, 0.6, limbm)) * (1 - head)
low, mid = fbm(v, 0.8, 3), fbm(v, 2.2, 4, offset=3.0)
belly = smooth(-0.15, -0.65, n[:, 1]) * (1 - head) * (1 - knob)
back = smooth(1.30, 1.10, around + 0.10 * mid) * smooth(-2.06, -1.92, v[:, 2]) * smooth(2.06, 1.92, v[:, 2]) * trunk        # under the slag flows
m.push(0.032 * low * (1 - inside) * (1 - 0.7 * head) + 0.060 * fbm(v, 1.9, 3, offset=17.0) * knob)
# grooves between the ribs, and between the muscle blocks of the tail
rib = np.abs(np.sin((v[:, 2] + 0.30 * (v[:, 1] - 1.0) + 0.03 * mid) * np.pi / 0.275))
ribz = trunk * smooth(0.95, 1.30, around) * smooth(2.45, 2.05, around) * smooth(-1.25, -1.0, v[:, 2]) * smooth(5.0, 4.6, v[:, 2]) * (1 - knob)
ribz = np.maximum(ribz, trunk * smooth(2.1, 2.5, v[:, 2]) * smooth(5.0, 4.6, v[:, 2]) * smooth(0.35, 0.7, np.abs(n[:, 0])) * (1 - knob))
groove = (1 - smooth(0.05, 0.42, rib)) * ribz
m.push(-0.034 * groove + 0.014 * rib * ribz)
sq = v - flow * (np.einsum("ij,ij->i", v, flow) * 0.45)[:, None]
wr = ridged(sq, 4.4, 4)
wr2 = ridged(sq, 11.0, 3, offset=5.0)
soft = np.clip(np.maximum.reduce([belly, foldm, 0.8 * (1 - smooth(0.0, 0.08, near("throat"))) * (n[:, 1] < 0.1)]), 0, 1)
m.push((1 - inside) * (1 - lips) * (-0.020 * smooth(0.72, 0.95, wr) * (0.4 + 0.6 * soft) * (1 - 0.5 * head) - 0.0075 * smooth(0.72, 0.95, wr2) * (0.35 + 0.65 * soft)))
# crust of scoria: broken plates, wide joints, thicker on top and outside
outw = n[:, 0] * np.sign(v[:, 0])
crust = smooth(-0.12, 0.36, n[:, 1] + (0.24 + 0.30 * np.maximum(limbm, head)) * np.maximum(outw, 0) + 0.45 * mid) * (1 - soft * 0.85) * (1 - np.clip(inside, 0, 1)) * (1 - 0.75 * lips)
crust = np.maximum(crust, knob) * smooth(0.02, 0.06, eyed) * (1 - 0.9 * back)
crust = np.clip(m.relax(crust.astype(F), 3), 0, 1)
warp = 0.10 * np.stack([fbm(v, 2.6, 3), fbm(v, 2.6, 3, offset=9.0), fbm(v, 2.6, 3, offset=19.0)], 1)
c1, c2, cid = cells(v + warp, 2.35, offset=1.3)
hc1, hc2, hid = cells(v + warp * 0.5, 4.6, offset=4.1)                                      # smaller plates on the head and hands
fine_ = np.clip(np.maximum(head, handm), 0, 1)
seam = np.where(fine_ > 0.5, hc2 * 0.9, c2)
pid = np.where(fine_ > 0.5, hid, cid)
wide = 0.052 + 0.075 * smooth(-0.15, 0.45, fbm(v, 1.3, 2, offset=44.0))
crack = smooth(1.0, 0.15, (seam + 0.045 * fbm(v, 9.0, 2, offset=6.0)) / wide) * crust
dome = smooth(0.02, 0.15, seam)
tilt = fbm(v + cid[:, None] * 7.0, 1.6, 2, offset=60.0)
k = 1 - 0.45 * fine_
m.push(crust * k * (0.024 * dome + 0.030 * (pid - 0.5) + 0.030 * tilt) - 0.034 * k * crack)
s1, s2_, sid = cells(v + 0.05 * fbm(v, 7.0, 2)[:, None], 7.5, offset=12.0)
small = smooth(0.09, 0.015, s2_) * crust * (1 - crack)
m.push(-0.010 * small + 0.006 * (sid - 0.5) * crust)


def clinker(u, w, r):
    """Angular lump of slag, one side broken off."""
    a0 = r[0] * 6.2832
    q = np.zeros_like(u)
    for j in range(5):
        a = a0 + j * 1.2566 + 0.5 * np.sin(r[1] * 40 + j * 2.3)
        q = np.maximum(q, (u * np.cos(a) + w * np.sin(a)) / (0.62 + 0.24 * np.sin(r[2] * 60 + j * 1.9)))
    body = 1 - smooth(0.70, 1.02, q)
    return (0.16 + 0.20 * r[1] + 0.34 * (u * (r[2] - 0.3) + w * (r[0] - 0.5))) * body, body


size = 0.075 + 0.055 * smooth(0.0, 0.8, n[:, 1]) + 0.060 * knob - 0.030 * fine_
size = np.maximum(m.relax(size, 6), 0.034)
ridge_ = np.maximum.reduce([knob, 0.75 * smooth(0.35, 0.8, n[:, 1]) * smooth(1.9, 2.3, v[:, 2]), 0.6 * limbm * smooth(0.0, 0.6, n[:, 1] + 0.4 * outw), 0.55 * head * smooth(0.3, 0.8, n[:, 1])])
cm = (crust > 0.55) & (crack < 0.35) & (eyed > 0.07) & (inside < 0.05) & (lips < 0.2) & (fbm(v, 1.7, 3, offset=33.0) + 0.42 * ridge_ > 0.17)
size = size * (0.65 + 0.8 * smooth(-0.35, 0.35, fbm(v, 3.0, 2, offset=70.0)))
idx = m.scatter(size * 1.15, cm, seed=5)
log("scories", len(idx))
hs, es, rs = m.stamp(idx, flow, size, clinker, reach=1.05)
m.push(hs * (1 - crack) * (1 - 0.35 * head))
# gas bubbles burst in the glassy crust
b1, _, bid = cells(v, 10.5, offset=7.0)
pit = smooth(0.34, 0.20, b1) * (bid > 0.52) * smooth(0.0, 0.25, fbm(v, 1.5, 2, offset=40.0) + 0.05) * crust * (1 - crack)
m.push(-0.017 * pit)
# tubercles on the lips and around the mouth, as on hellbenders
it = m.scatter(0.052, (head > 0.8) & (crust < 0.45) & (inside < 0.02) & (eyed > 0.05) & (v[:, 2] < -2.95), seed=8)
ht, _, _ = m.stamp(it, flow, np.full(len(v), 0.024, F), lambda u, w, r: (0.42 * np.sqrt(np.clip(1 - u * u - w * w, 0, 1)), np.clip(1 - u * u - w * w, 0, 1)), reach=1.0)
m.push(ht)
# the bare back: swollen fibres of hot flesh
fib = ridged(v * np.array([1.6, 1.6, 0.42]) + 0.10 * fbm(v, 1.8, 2)[:, None], 3.6, 4, offset=21.0)
m.push(back * (-0.035 + 0.040 * smooth(0.45, 0.95, fib)))
v, n = m.v, m.normals()
cavity = np.clip(0.5 + m.cavity(8) * 60, 0, 1)
gul = (1 - smooth(0.0, 0.10, near("throat"))) * smooth(0.25, -0.35, n[:, 1])
heat = 0.30 + 1.05 * fbm(v, 0.85, 3, offset=27.0) + 0.45 * knob * smooth(4.7, 5.2, v[:, 2]) + 0.16 * smooth(-0.1, -0.5, n[:, 1]) + 0.20 * groove + 0.22 * limbm * smooth(0.55, 0.95, v[:, 1]) - 0.30 * handm - 0.10 * head
heat = np.clip(heat, 0, 1)
m.a.update(mouth=np.clip(inside, 0, 1), deep=np.clip(inside, 0, 1) * smooth(-3.72, -3.05, v[:, 2]), lids=1 - smooth(0, 0.016, eyed), cavity=cavity, dorsal=n[:, 1] * 0.5 + 0.5, crust=crust, crack=crack, rnd=pid.astype(F),
           lump=np.clip(es, 0, 1), lrnd=rs, heat=heat, soft=soft, raw=back, fib=fib, groove=groove, gular=gul, lips=lips, small=small, headm=head, height=v[:, 1], tongue=1 - smooth(0, 0.012, near("tongue")), hand=handm, knob=knob, pit=pit)
hi = m.object("high")


# ---------------------------------------------------------------- slag flows: ropy lava set over the back in three blocks
class Flow:
    """Sheet of slag that ran from the spine down both flanks and set in rounded toes."""

    def __init__(s, z0, z1, lift, thick, drop, seed):
        s.t = Tube(SP, [r + 0.02 for r in RX], [(a + 0.02, b) for a, b in RY], n=66, p=2.2)
        s.z0, s.z1, s.l, s.th, s.drop, s.seed = z0, z1, lift, thick, drop, seed

    def bounds(s):
        return np.array([-1.45, 0.60, s.z0 - 0.25]), np.array([1.45, 2.30, s.z1 + 0.30])

    def toe(s, z):
        u = (z - s.z0) / 0.42 + 0.34 * np.sin(z * 3.3 + s.seed * 5.0) + s.seed
        i = np.floor(u)
        r = np.mod(np.sin(i * 12.99 + s.seed * 7.7) * 43758.5, 1.0)
        return s.drop + (0.08 + 0.52 * r * r) * np.sqrt(np.clip(np.sin(np.pi * (u - i)), 0, 1)) - 0.10

    def __call__(s, x, y, z):
        d = s.t(x, y, z)
        cy = np.interp(z, [p[2] for p in SP], [p[1] for p in SP])
        a = np.abs(np.arctan2(x, y - cy + 0.25))
        toe = s.toe(z)
        f = np.clip(a / toe, 0, 1)
        th = s.th * (0.80 + 0.45 * f**3)
        lift = s.l + 0.050 * np.clip((z - s.z0) / (s.z1 - s.z0), 0, 1) - 0.02 * f
        w0 = 0.07 * np.sin(a * 5.0 + s.seed * 3.0) + 0.035 * np.sin(a * 13.0 + s.seed)
        shell_ = np.abs(d - lift) - th
        q = np.maximum.reduce([(s.z0 + w0) - z, z - (s.z1 + w0 * 0.8), (a - toe) * 0.85])
        k_ = 0.06                                                                             # rounded rim
        e = np.sqrt(np.maximum(shell_ + k_, 0)**2 + np.maximum(q + k_, 0)**2) + np.minimum(np.maximum(shell_, q) + k_, 0) - k_
        return e.astype(np.float32)


SPAN = [(-1.98, -1.22), (-1.34, -0.58), (-0.70, 0.02), (-0.10, 0.66), (0.54, 1.24), (1.12, 1.86)]
GROUPS = [(0, 1), (2, 3), (4, 5)]
DROP = [0.98, 1.12, 1.16, 1.16, 1.06, 0.98]
shells = []
for g, rows in enumerate(GROUPS):
    f2 = Field(LO, HI, H * 0.95)
    for i in rows:
        f2.add(Flow(*SPAN[i], 0.050 + 0.020 * (i % 2), 0.050, DROP[i], 0.37 + i * 1.31), 0.010, f"row{i}")
    shells.append(f2.mesh())
sh = join_meshes(shells)
grp = np.concatenate([np.full(len(q.v), g) for g, q in enumerate(shells)])
sv, sn = sh.v, sh.normals()
cy = np.interp(sv[:, 2], [p[2] for p in SP], [p[1] for p in SP])
ang = np.abs(np.arctan2(sv[:, 0], sv[:, 1] - cy + 0.25))
rowi = np.zeros(len(sv), int)
for i, (z0, z1) in enumerate(SPAN):
    rowi[sv[:, 2] > z0 + 0.06] = i
outer = smooth(0.0, 0.4, np.einsum("ij,ij->i", sn, unit(np.stack([sv[:, 0], sv[:, 1] - cy + 0.2, 0 * cy], 1))))
z0_ = np.array([s[0] for s in SPAN])[rowi]
sd_ = 0.37 + rowi * 1.31
lu = (sv[:, 2] - z0_) / 0.42 + 0.34 * np.sin(sv[:, 2] * 3.3 + sd_ * 5.0) + sd_
arc = np.sqrt(np.clip(np.sin(np.pi * (lu - np.floor(lu))), 0, 1))                           # each toe has its own set of ropes
wob = fbm(sv, 1.7, 4, offset=3.0) + 0.8 * fbm(sv, 0.9, 2, offset=71.0)
ph = (ang * 0.86 - 0.17 * arc + 0.085 * wob) / 0.066 + 1.2 * np.sin(rowi * 9.1) + np.floor(lu) * 0.37
rope = np.abs(np.sin(np.pi * ph))**0.65
rope2 = np.abs(np.sin(np.pi * (ph * 3.1 + 0.6 * wob)))**0.8
ropy = smooth(-0.22, 0.06, fbm(sv, 1.15, 3, offset=14.0) + 0.12 * smooth(0.5, 1.0, ang)) * smooth(0.14, 0.34, ang)
sh.push(outer * (0.028 * fbm(sv, 1.2, 3, offset=2.0) + ropy * (0.040 * (rope - 0.55) * smooth(-0.5, 0.3, fbm(sv, 2.2, 2, offset=80.0)) + 0.006 * (rope2 - 0.5))))
q1, q2, qid = cells(sv + 0.08 * fbm(sv, 3.0, 3)[:, None], 3.3, offset=5.0)                  # elsewhere the sheet broke into slabs
brk = (1 - ropy) * outer
gapc = smooth(0.11, 0.02, q2 + 0.05 * fbm(sv, 8.0, 2)) * brk
sh.push(brk * (0.030 * (qid - 0.4)) - 0.050 * gapc)
joint = np.clip(gapc + 0.0, 0, 1)
b1, _, bid = cells(sv, 9.5, offset=3.0)
pit2 = smooth(0.36, 0.20, b1) * (bid > 0.55) * smooth(0.0, 0.2, fbm(sv, 1.6, 2, offset=50.0)) * outer
sh.push(-0.018 * pit2 + 0.008 * fbm(sv, 8.0, 3) - 0.010 * smooth(0.78, 0.96, ridged(sv, 8.0, 3)) * outer)
sv, sn = sh.v, sh.normals()
scav = np.clip(0.5 + sh.cavity(8) * 45, 0, 1)
sh.a.update(cavity=scav, dorsal=sn[:, 1] * 0.5 + 0.5, rnd=qid.astype(F), joint=joint, outer=outer, rope=rope * ropy, ropy=ropy, heat=np.clip(0.45 + 0.9 * fbm(sv, 0.9, 3, offset=27.0), 0, 1), edgez=smooth(0.75, 1.25, ang))
shi = sh.object("shell_high")

# ---------------------------------------------------------------- materials


def vesicles(Q, scale, offset=0.0):
    """Tiny bubbles for the bump."""
    t = Q.new("ShaderNodeTexVoronoi")
    mp = Q.new("ShaderNodeMapping")
    Q.link(Q.coord, mp.inputs[0])
    mp.inputs["Location"].default_value = (offset, offset, 0)
    Q.link(mp.outputs[0], t.inputs["Vector"])
    t.inputs["Scale"].default_value = scale
    return Q.step(t.outputs["Distance"], 0.16, 0.36)


N = Nodes("skin")
rk, rh = N.surface("Rock035", 0.75, (0.036, 0.035, 0.040), 0.25, 1.0, warp=0.05)
dk, dh = N.surface("dark_rock_02", 0.60, (0.066, 0.060, 0.060), 0.25, 1.1, warp=0.05)
crc = N.mix(rk, dk, N.step(N.add(N.mul(N.attr("rnd"), 0.6), N.mul(N.noise(2.4, 4), 0.6)), 0.45, 0.70))
crc = N.mix(crc, (0.026, 0.032, 0.042), N.mul(N.step(N.attr("lrnd"), 0.62, 0.70), N.mul(N.attr("lump"), 0.80)))               # glassy lumps
ox = N.step(N.noise(1.35, 6, 0.62, offset=4.0), 0.555, 0.660)
crc = N.mix(crc, N.mix((0.185, 0.070, 0.030), (0.260, 0.145, 0.062), N.noise(9, 4)), N.mul(ox, 0.72))                          # iron in the slag rusts
sk, skh = N.surface("Leather030", 0.45, (0.082, 0.040, 0.034), 0.12, 1.1)
sk = N.mix(sk, (0.032, 0.022, 0.022), N.mul(N.step(N.noise(2.6, 5, offset=1.0), 0.46, 0.66), 0.75))
sk = N.mix(sk, (0.185, 0.066, 0.034), N.mul(N.attr("gular"), 0.70))
sk = N.mix(sk, (0.120, 0.050, 0.036), N.mul(N.attr("lips"), 0.55))
cm_ = N.step(N.add(N.attr("crust"), N.mul(N.sub(N.noise(7, 5), 0.5), 0.55)), 0.30, 0.58)
col = N.mix(sk, crc, cm_)
ves = vesicles(N, 34.0)
hgt = N.mixf(N.mul(skh, 0.9), N.add(N.mul(N.mixf(rh, dh, 0.5), 0.8), N.mul(ves, 0.45)), cm_)
col = N.mix(col, (0.016, 0.013, 0.013), N.mul(N.step(N.attr("cavity"), 0.56, 0.92), 0.80))
# ash lies on top and in the hollows of the crust
ash = N.mul(N.step(N.add(N.attr("dorsal"), N.mul(N.sub(N.noise(2.2, 6, 0.65, offset=8.0), 0.5), 1.0)), 0.70, 0.98), N.sub(1.0, N.mul(N.attr("headm"), 0.35)))
col = N.mix(col, (0.315, 0.300, 0.288), N.mul(ash, 0.52))
col = N.mix(col, (0.205, 0.196, 0.192), N.mul(N.step(N.attr("cavity"), 0.34, 0.04), 0.48))
hot = N.step(N.attr("heat"), 0.42, 0.85)
cr = N.math("MAXIMUM", N.step(N.attr("crack"), 0.35, 0.90), N.mul(N.step(N.attr("groove"), 0.45, 0.95), 0.75))
cr = N.math("MAXIMUM", cr, N.mul(N.step(N.attr("small"), 0.55, 0.95), 0.45))
ember, emh = N.surface("Lava004", 0.55, (0.46, 0.115, 0.020), 0.55, 1.2)
col = N.mix(col, N.mix((0.030, 0.012, 0.010), ember, hot), N.mul(cr, 0.90))
rawm = N.step(N.add(N.attr("raw"), N.mul(N.sub(N.noise(6, 4), 0.5), 0.3)), 0.35, 0.65)
rawc = N.mix((0.085, 0.020, 0.012), ember, N.step(N.attr("fib"), 0.55, 0.92))
col = N.mix(col, rawc, rawm)
hgt = N.mixf(hgt, emh, rawm)
mt = N.attr("mouth")
flesh = N.mix((0.080, 0.024, 0.020), (0.270, 0.085, 0.050), N.noise(9, 4))
flesh = N.mix(flesh, (0.300, 0.115, 0.075), N.attr("tongue"))
flesh = N.mix(flesh, (0.520, 0.150, 0.030), N.mul(N.attr("deep"), 0.75))
col = N.mix(col, flesh, mt)
col = N.mix(col, (0.018, 0.015, 0.015), N.mul(N.attr("lids"), 0.85))
rough = N.mixf(0.56, 0.86, cm_)
rough = N.mixf(rough, 0.24, N.mul(cm_, N.mul(N.step(N.attr("lrnd"), 0.62, 0.70), N.attr("lump"))))
rough = N.mixf(rough, 0.95, N.mul(ash, 0.7))
rough = N.mixf(rough, 0.45, rawm)
rough = N.mixf(rough, 0.38, mt)
glow = N.mul(cr, N.add(0.10, N.mul(hot, 0.85)))
glow = N.math("MAXIMUM", glow, N.mul(rawm, N.add(0.12, N.mul(N.step(N.attr("fib"), 0.60, 0.95), 0.60))))
glow = N.math("MAXIMUM", glow, N.mul(N.attr("gular"), N.mul(N.step(N.noise(3.2, 5, offset=6.0, distortion=1.0), 0.45, 0.72), 0.34)))
glow = N.math("MAXIMUM", glow, N.mul(N.attr("deep"), 0.95))
hi.data.materials.append(N.finish(col, hgt, rough, glow, bump=0.012))

M = Nodes("shell")
a1, ah = M.surface("Rock035", 0.85, (0.040, 0.039, 0.045), 0.25, 1.0, warp=0.05)
a2, ah2 = M.surface("dark_rock_02", 0.70, (0.074, 0.067, 0.066), 0.30, 1.1, warp=0.05)
c = M.mix(a1, a2, M.step(M.add(M.mul(M.attr("rnd"), 0.5), M.mul(M.noise(1.6, 5), 0.7)), 0.50, 0.72))
c = M.mix(c, (0.030, 0.038, 0.050), M.mul(M.mul(M.attr("ropy"), M.step(M.noise(1.7, 4, offset=17.0), 0.44, 0.60)), 0.75))      # blue-black glassy ropes
ox2 = M.step(M.noise(1.1, 6, 0.62, offset=2.0), 0.53, 0.66)
c = M.mix(c, M.mix((0.195, 0.075, 0.032), (0.270, 0.155, 0.068), M.noise(8, 4)), M.mul(ox2, 0.70))
c = M.mix(c, (0.016, 0.014, 0.014), M.mul(M.step(M.attr("cavity"), 0.55, 0.92), 0.80))
ash2 = M.step(M.add(M.attr("dorsal"), M.mul(M.sub(M.noise(1.9, 6, 0.65, offset=8.0), 0.5), 1.5)), 0.92, 1.20)
c = M.mix(c, (0.330, 0.315, 0.300), M.mul(ash2, 0.52))
c = M.mix(c, (0.200, 0.192, 0.190), M.mul(M.step(M.attr("cavity"), 0.36, 0.06), 0.42))
em2, _ = M.surface("Lava004", 0.55, (0.46, 0.115, 0.020), 0.55, 1.2)
hot2 = M.step(M.attr("heat"), 0.40, 0.85)
jn = M.step(M.attr("joint"), 0.35, 0.90)
c = M.mix(c, M.mix((0.030, 0.012, 0.010), em2, hot2), M.mul(jn, 0.90))
und = M.sub(1.0, M.attr("outer"))
c = M.mix(c, (0.120, 0.034, 0.014), M.mul(und, 0.70))
hh = M.add(M.mul(M.mixf(ah, ah2, 0.5), 0.8), M.mul(vesicles(M, 30.0, 3.0), 0.45))
rg = M.mixf(M.mixf(0.84, 0.30, M.mul(M.attr("ropy"), M.step(M.noise(1.7, 4, offset=17.0), 0.44, 0.60))), 0.95, M.mul(ash2, 0.8))
shi.data.materials.append(M.finish(c, hh, rg, M.math("MAXIMUM", M.mul(jn, M.add(0.08, M.mul(hot2, 0.85))), M.mul(und, 0.30)), bump=0.013))

# ---------------------------------------------------------------- glass: nape crest, thorns of the flows, spikes of the tail, nails, teeth
rng = np.random.default_rng(12)
mn, vz, vy = m.normals(), m.v[:, 2], m.v[:, 1]


def top_y(q, z):
    s = (np.abs(q[:, 2] - z) < 0.035) & (np.abs(q[:, 0]) < 0.06)
    return float(np.max(q[s, 1])) if s.any() else 1.7


crest, crest_b = [], []
for i, (z, L) in enumerate([(-3.06, 0.52), (-2.88, 0.92), (-2.66, 1.34), (-2.42, 1.62), (-2.18, 1.24), (-2.00, 0.66)]):          # great blades, one behind the other
    y = top_y(m.v, z)
    base = np.array([rng.normal(0, 0.02), y - 0.10, z], F)
    d = unit(np.array([rng.normal(0, 0.10), 1.0, 0.36 + 0.115 * i], F))
    bone = "head" if z < -2.62 else "neck1"
    crest.append(shard(base, base + d * L, 0.060 + 0.098 * L, 6, seed=20 + i, waist=0.66))
    crest_b.append(bone)
    for k_ in (-1, 1):                                                                        # and smaller ones leaning out at their feet
        for j in range(2):
            l2 = L * rng.uniform(0.34, 0.62)
            x = k_ * (0.11 + 0.13 * j + rng.uniform(0, 0.03))
            b2 = np.array([x, y - 0.09 - 0.05 * j, z + rng.uniform(-0.05, 0.09)], F)
            d2 = unit(np.array([k_ * (0.38 + 0.30 * j) + rng.normal(0, 0.08), 0.95, 0.34 + 0.115 * i + rng.normal(0, 0.1)], F))
            crest.append(shard(b2, b2 + d2 * l2, 0.040 + 0.125 * l2, 6, seed=60 + i * 10 + j * 2 + k_, waist=0.62))
            crest_b.append(bone)
thorns = {g: [] for g in range(3)}
for i, z in enumerate((-1.72, -1.40, -1.02, -0.66, -0.36, -0.02, 0.30, 0.62, 0.92, 1.22, 1.52)):
    g = 0 if z < -0.60 else 1 if z < 0.62 else 2
    y = top_y(sh.v[grp == g], z)
    for j in range(3):
        x = [0.0, -0.15, 0.17][j] + rng.normal(0, 0.03)
        L = (0.36 - 0.055 * abs(z + 0.3)) * [1.0, 0.55, 0.60][j] * rng.uniform(0.75, 1.2)
        b2 = np.array([x, y - 0.07 - 0.05 * (j > 0), z + rng.normal(0, 0.05)], F)
        d2 = unit(np.array([x * 2.0 + rng.normal(0, 0.12), 1.0, 0.72 + rng.normal(0, 0.12)], F))
        thorns[g].append(shard(b2, b2 + d2 * L, 0.034 + 0.13 * L, 6, seed=200 + i * 3 + j, waist=0.52))
spikes, spikes_b = [], []
for i, z in enumerate(np.linspace(2.05, 4.75, 12)):
    y = top_y(m.v, z)
    L = 0.27 - 0.075 * (z - 2.05) / 2.7
    b2 = np.array([rng.normal(0, 0.02), y - 0.05, z], F)
    spikes.append(shard(b2, b2 + unit(np.array([rng.normal(0, 0.16), 0.9, 0.85], F)) * L * rng.uniform(0.6, 1.4), 0.046, 6, seed=300 + i, waist=0.5))
    spikes_b.append(f"tail{1 + int(np.searchsorted([2.72, 3.32, 3.92, 4.47], z))}")
boss = []
kc = np.array([0, 0.72, 5.35], F)
cand = m.scatter(0.20, (near("knob") < 0.05) if False else (vz > 5.08), seed=4)
for q, i in enumerate(cand):
    nn = mn[i]
    if nn[2] < -0.45 or rng.random() < 0.30:
        continue
    L = rng.uniform(0.16, 0.40) * (1.0 + 0.35 * max(nn[1], 0))
    d2 = unit(nn + rng.normal(0, 0.20, 3))
    boss.append(shard(m.v[i] - nn * 0.05, m.v[i] + d2 * L, 0.034 + 0.16 * L, 6, seed=400 + q, waist=0.5))
log("lames", len(crest), sum(len(t) for t in thorns.values()), len(spikes), len(boss))
nails, nails_b = [], []
for tag, D in (("f", NF), ("h", NH)):
    for t, d, r in D:
        for q, k_ in (("l", -1), ("r", 1)):
            s = np.array([k_, 1, 1], F)
            nails.append(tube_mesh(np.array([(t - d * 0.01) * s, (t + d * 0.085 + (0, 0.012, 0)) * s, (t + d * 0.165 + (0, -0.050, 0)) * s]), [r * 0.62, r * 0.50, 0.005], 8, 10, flat=0.72))
            nails_b.append(f"{tag}_to_{q}")
tu, tl = [], []
arcp = spline(np.array(LIP), 240)
al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(arcp, axis=0), axis=1))])
for k_ in (1, -1):
    s = 0.035
    while s < al[-1] - 0.30:
        p = np.array([np.interp(s, al, arcp[:, c_]) for c_ in range(3)], F)
        inn = unit(np.array([-p[0], 0, -3.1 - p[2]], F)) * 0.040
        big = rng.random() < 0.22
        L = rng.uniform(0.075, 0.105) if big else rng.uniform(0.040, 0.066)
        sy = float(np.interp(-p[2], SLIT_Z, SLIT_Y))
        b2 = np.array([(p[0] + inn[0]) * k_, sy + 0.030, p[2] + inn[2]], F)
        lean = np.array([rng.normal(0, 0.010), 0, rng.normal(0, 0.010)], F)
        tu.append((b2, b2 + (0, -L - 0.018, 0) + lean, 0.014 + 0.05 * L))
        L2 = rng.uniform(0.040, 0.075)
        b3 = np.array([(p[0] * 0.965 + inn[0] * 1.1) * k_, sy - 0.032, p[2] + 0.035 + inn[2]], F)
        tl.append((b3, b3 + (0, L2 + 0.016, 0) + lean, 0.014 + 0.05 * L2))
        s += rng.uniform(0.046, 0.066)

# ---------------------------------------------------------------- gills: three feathered stalks on each side of the neck
STALK = [((0.60, 1.34, -2.60), (0.42, 0.62, 0.42), 0.98), ((0.70, 1.20, -2.56), (0.80, 0.26, 0.58), 1.05), ((0.72, 1.02, -2.52), (0.78, -0.16, 0.66), 0.82)]
gst, fil = [], []
for b0, d0, L in STALK:
    d0 = unit(np.array(d0, F))
    pts = [np.array(b0, F) - d0 * 0.10, np.array(b0, F) + d0 * L * 0.35, np.array(b0, F) + d0 * L * 0.70 + (0, 0.05, 0.06), np.array(b0, F) + d0 * L + (0.02, 0.13, 0.20)]
    c_ = spline(np.array(pts), 40)
    g_ = unit(np.gradient(c_, axis=0))
    for q, k_ in (("l", -1), ("r", 1)):
        s = np.array([k_, 1, 1], F)
        t_ = tube_mesh(np.array(pts) * s, [0.075, 0.058, 0.040, 0.010], 9, 22, wobble=0.10, seed=3)
        t_.nrm = t_.normals()
        t_.tint = np.stack([np.zeros(len(t_.v)), t_.uv[:, 1], np.ones(len(t_.v)), np.ones(len(t_.v))], 1).astype(F)
        t_.bone = "ear_" + q
        gst.append(t_)
        n_ = 46
        u_ = np.linspace(0.16, 0.99, n_)
        P = np.stack([np.interp(u_ * 39, np.arange(40), c_[:, a_]) for a_ in range(3)], 1) * s
        G = unit(np.stack([np.interp(u_ * 39, np.arange(40), g_[:, a_]) for a_ in range(3)], 1)) * s
        dn = np.array([0, -1, 0], F)
        side_ = unit(np.cross(G, dn))
        for sd in (-1, 1):                                                                    # two rows that hang behind the stalk
            fl = unit(dn * 0.62 + side_ * sd * 0.80 + G * 0.45)
            nr = unit(np.cross(fl, G)) * sd
            nr = nr * np.sign(nr[:, 1:2] + 1e-3)
            Lf = (0.34 * np.sin(np.pi * np.clip(0.22 + 0.72 * u_, 0, 1))**0.8 + 0.05).astype(F)
            cc = cards(P, nr, fl, Lf, 0.085, None, 0.10, 0.30, segs=4, seed=int(40 * L) + sd + k_ * 5, sink=0.0, spread=0.16)
            cc.bone = "ear_" + q
            fil.append(cc)

views = {
    "side": ((-11.0, 1.9, 0.8), (0, 0.95, 0.8), 52), "q": ((-4.6, 1.9, -7.4), (0, 0.9, -1.0), 55),
    "head": ((-1.7, 1.55, -5.7), (0, 1.02, -3.2), 45), "top": ((-4.4, 5.6, -3.6), (0, 0.9, 0.4), 60), "tail": ((-3.6, 1.8, 7.6), (0, 0.8, 4.0), 50),
}
if PREVIEW:
    eye_ball(EYE, EYE_R, (0.42, 0.16, 0.03))

    def flat(name, c, r, e=None):
        q = bpy.data.materials.new(name)
        q.use_nodes = True
        b = q.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*c, 1)
        b.inputs["Roughness"].default_value = r
        if e:
            b.inputs["Emission Color"].default_value = (*e, 1)
            b.inputs["Emission Strength"].default_value = 1.0
        return q
    gm, nm, fm = flat("glass", (0.03, 0.075, 0.085), 0.10), flat("nail", (0.05, 0.05, 0.055), 0.25), flat("gill", (0.20, 0.035, 0.015), 0.5, (0.25, 0.04, 0.005))
    for t in crest + thorns[0] + thorns[1] + thorns[2] + spikes + boss:
        t.object("g", smooth_shade=False).data.materials.append(gm)
    for t in nails + [cone_teeth(tu), cone_teeth(tl)]:
        t.object("h").data.materials.append(nm)
    for t in gst + fil:
        t.object("f").data.materials.append(fm)
    for q, Q in ((hi, N), (shi, M)):                                                          # glow shown in the previews
        em = Q.new("ShaderNodeEmission")
        em.inputs[0].default_value = (1.0, 0.22, 0.03, 1)
        Q.link(Q.mul(Q.math("POWER", Q.glow, 1.8), 2.2), em.inputs[1])
        ad = Q.new("ShaderNodeAddShader")
        Q.link(Q.bsdf.outputs[0], ad.inputs[0])
        Q.link(em.outputs[0], ad.inputs[1])
        for l in list(Q.out.inputs[0].links):
            Q.t.links.remove(l)
        Q.link(ad.outputs[0], Q.out.inputs[0])
    preview(NAME, args[-1], views, args[1])

# ---------------------------------------------------------------- rig
rig = Rig()
rig.add("pelvis", (0, 1.10, 1.45))
rig.add("spine", (0, 1.17, 0.55), "pelvis")
rig.add("chest", (0, 1.18, -0.45), "spine")
rig.add("neck1", (0, 1.10, -1.95), "chest")
rig.add("head", (0, 1.05, -2.62), "neck1", tail=(0, 0.95, -4.0))
rig.add("jaw", (0, 0.93, -2.84), "head", tail=(0, 0.76, -4.0))
rig.side("ear", (0.66, 1.19, -2.58), "head", tail=(1.3, 1.5, -2.0))
TAIL = [(0, 1.05, 2.10), (0, 0.92, 2.72), (0, 0.82, 3.32), (0, 0.74, 3.92), (0, 0.71, 4.47), (0, 0.72, 4.92), (0, 0.76, 5.95)]
for i, p in enumerate(TAIL[:6]):
    rig.add(f"tail{i + 1}", p, f"tail{i}" if i else "pelvis", tail=TAIL[6] if i == 5 else None)
JF = [(0.66, 1.14, -1.58), (1.33, 1.02, -1.27), (1.44, 0.32, -1.70), (1.50, 0.13, -2.04)]
JH = [(0.60, 1.12, 1.38), (1.28, 1.00, 1.04), (1.40, 0.31, 1.54), (1.45, 0.12, 1.20)]
for tag, J, par in (("f", JF, "chest"), ("h", JH, "pelvis")):
    rig.side(tag + "_up", J[0], par)
    rig.side(tag + "_lo", J[1], tag + "_up")
    rig.side(tag + "_ft", J[2], tag + "_lo")
    rig.side(tag + "_to", J[3], tag + "_ft", tail=np.array(J[3]) + (0, 0, -0.3))
seg = {
    "pelvis": [((0, 1.10, 1.85), (0, 1.14, 1.15), 0.62, 0.78)], "spine": [((0, 1.15, 0.85), (0, 1.18, 0.05), 0.84, 0.90)], "chest": [((0, 1.18, -0.25), (0, 1.14, -1.55), 0.90, 0.78)],
    "neck1": [((0, 1.10, -2.0), (0, 1.06, -2.48), 0.62, 0.58)], "head": [((0, 1.04, -2.85), (0, 0.98, -3.95), 0.60, 0.28)],
}
for i in range(6):
    a_, b_ = TAIL[i], TAIL[i + 1]
    seg[f"tail{i + 1}"] = [(a_, b_, [0.50, 0.38, 0.29, 0.24, 0.24, 0.34][i], [0.38, 0.29, 0.24, 0.23, 0.32, 0.40][i])]
for q, k_ in (("l", -1), ("r", 1)):
    f = lambda p: tuple(np.array(p, float) * (k_, 1, 1))
    seg["f_up_" + q] = [(f((0.84, 1.13, -1.50)), f((1.24, 1.04, -1.32)), 0.36, 0.28)]
    seg["f_lo_" + q] = [(f((1.38, 0.90, -1.32)), f((1.44, 0.42, -1.64)), 0.28, 0.20)]
    seg["f_ft_" + q] = [(f((1.45, 0.24, -1.76)), f((1.48, 0.18, -1.92)), 0.20, 0.22)]
    seg["f_to_" + q] = [(f((1.50, 0.13, -2.14)), f((1.52, 0.11, -2.34)), 0.26, 0.26)]
    seg["h_up_" + q] = [(f((0.80, 1.10, 1.28)), f((1.20, 1.02, 1.09)), 0.38, 0.30)]
    seg["h_lo_" + q] = [(f((1.32, 0.88, 1.12)), f((1.40, 0.42, 1.46)), 0.29, 0.20)]
    seg["h_ft_" + q] = [(f((1.41, 0.24, 1.56)), f((1.43, 0.17, 1.38)), 0.20, 0.23)]
    seg["h_to_" + q] = [(f((1.45, 0.12, 1.12)), f((1.46, 0.10, 0.92)), 0.26, 0.26)]


def label(c):
    s = (c[:, 0] > 0).astype(int)
    q = lambda *k: np.min([fld.near(i, c) for i in k], 0)
    ax_, z = np.abs(c[:, 0]), c[:, 2]
    dh, dl, dhd = q("skull", "jaw", "cheek", "brow", "nasal", "socketm", "lips", "lipl"), q("arm", "forearm", "thigh", "shank"), q("hand")
    mid_y = np.interp(z, [p[2] for p in SP], [p[1] - 0.10 for p in SP])
    out = s + 2 * (c[:, 1] > mid_y)
    tl = z > 1.95
    out[tl] = 4 + s[tl]
    kn = z > 4.86
    out[kn] = 6 + s[kn] + 2 * (c[kn][:, 1] > 0.80)
    nk = z < -1.98
    out[nk] = 10 + s[nk] + 2 * (c[nk][:, 1] > 1.02)
    front = z < 0
    lim = (dl < 0.10) & (ax_ > 0.96) & (z < 1.95)
    # upper arm: top and underside; forearm: outer and inner half
    low_ = c[:, 1] < 0.86
    out[lim] = (14 + 8 * front + 4 * low_ + 2 * s + np.where(low_, ax_ > 1.42, c[:, 1] > 1.04))[lim]
    hd = (dhd < 0.05) & (c[:, 1] < 0.32) & (ax_ > 1.0)
    out[hd] = (30 + 4 * front + 2 * s + (c[:, 1] > 0.115))[hd]
    he = (dh < 0.10) & (z < -2.72)
    out[he] = 38 + s[he]
    slit_y = np.interp(-z, SLIT_Z, SLIT_Y)
    jw = he & (c[:, 1] < slit_y) & (z < -2.86)
    out[jw] = 40 + s[jw]
    mo = fld.near("mouth", c) < 0.010
    out[mo] = 42 + (c[mo][:, 1] > slit_y[mo])
    return out


def fix(lm, W):
    lv = lm.v
    slit = np.interp(-lv[:, 2], SLIT_Z, SLIT_Y)
    j = smooth(-2.80, -3.10, lv[:, 2]) * smooth(0.02, -0.02, lv[:, 1] - slit)
    j = lm.relax(j, 2)
    fr = lv[:, 2] < -3.14
    j[fr & (lv[:, 1] < slit)] = 1
    j[fr & (lv[:, 1] >= slit)] = 0
    W = W * (1 - j)[:, None]
    W[:, rig.i["jaw"]] += j
    return W


a = m.a
detail = np.clip((1 - smooth(0.02, 0.35, d_head)) * 0.8 + 0.10 + 0.35 * handm + 0.25 * knob, 0, 1)
ob, lm, W, arm = assemble(NAME, m, hi, N, 32000, detail, label, lambda c: 1.0 + 0.8 * (1 - smooth(0.0, 0.35, np.min([fld.near(k, c) for k in ("skull", "jaw", "cheek")], 0))),
                          rig, seg, 0.060, 9, extrude=0.024, ray=0.065, fix=fix, vertex=lambda s: np.stack([np.zeros(len(s)), a["mouth"][s], a["raw"][s], np.maximum(np.exp(-((m.v[s, 2] + 0.2) / 0.9)**2) * smooth(0.45, 0.85, np.abs(m.v[s, 0])), 2.2 * a["gular"][s]).clip(0, 1)], 1))
obs = [ob]

# slag flows: one bake for the three blocks, which then become separate objects
gsrc = grp.copy()


def slabel(c):
    i = nearest(sh.v, c)
    return (gsrc[i] * 40 + rowi[i] * 4 + (sh.a["outer"][i] < 0.35) * 2 + (c[:, 0] > 0)).astype(int)


sob, slm, SW, _ = assemble(NAME + "_shell", sh, shi, M, 17000, np.full(len(sh.v), 0.3, F), slabel, lambda c: np.ones(len(c)), rig,
                           {k: seg[k] for k in ("pelvis", "spine", "chest")}, 0.02, 0, extrude=0.022, ray=0.06, vertex=lambda s: np.stack([np.zeros(len(s)), np.zeros(len(s)), gsrc[s] / 2.0, np.zeros(len(s))], 1))
near_g = gsrc[nearest(sh.v, slm.v)]
W2 = np.zeros((len(slm.v), len(rig.j)), F)
BLOCK = ("chest", "spine", "pelvis")
for g, b in enumerate(BLOCK):
    W2[near_g == g, rig.i[b]] = 1
bind(sob, rig, W2, arm)
fg = near_g[faces_of(sob)[:, 0]]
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


attach("crest", crest, crest_b)
for g in range(3):
    attach(f"thorns_{'abc'[g]}", thorns[g], BLOCK[g])
attach("tail_spikes", spikes, spikes_b)
attach("tail_blade", boss, "tail6")
attach("claws", nails, nails_b, True)
attach("teeth_up", [cone_teeth(tu, 5, 5, (0, 0, -0.10))], "head", True)
attach("teeth_low", [cone_teeth(tl, 5, 5, (0, 0, 0.10))], "jaw", True)
parts_ = [Mesh(t.v, np.concatenate([t.f[:, [0, 1, 2]], t.f[:, [0, 2, 3]]])) if False else t for t in gst + fil]
gj = join_uv(parts_)
for k_ in ("nrm", "tint"):
    setattr(gj, k_, np.concatenate([getattr(q, k_) for q in parts_]))
gj.W = np.zeros((len(gj.v), len(rig.j)), F)
off = 0
for q in parts_:
    gj.W[off:off + len(q.v), rig.i[q.bone]] = 1
    off += len(q.v)
obs.append(card_object(gj, "gills", rig, arm))

LEG = lambda t, f: [{"bones": [f"{t}_up_{q}", f"{t}_lo_{q}", f"{t}_ft_{q}", f"{t}_to_{q}"], "front": f, "side": k} for q, k in (("l", -1), ("r", 1))]
export(NAME, obs, arm, {
    "name": NAME, "bones": rig_info(rig), "legs": LEG("f", True) + LEG("h", False),
    "spine": ["pelvis", "spine", "chest"], "neck": ["neck1", "head"], "tail": [f"tail{i + 1}" for i in range(6)], "jaw": "jaw", "jaw_open": 0.85,
    "eyes": [{"at": EYE * (k, 1, 1), "r": EYE_R, "look": LOOK * (k, 1, 1), "bone": "head"} for k in (-1, 1)],
    "mouth": (0, 0.86, -4.0), "height": 2.0, "length": 9.8,
    "hits": [hit("head", "head", (0, 1.06, -3.10), 0.56), hit("head", "head", (0, 0.96, -3.72), 0.40), hit("crest", "neck1", (0, 2.05, -2.15), 0.50), hit("crest", "head", (0, 1.85, -2.62), 0.44)]
    + both("body", "neck1", (0.34, 1.02, -2.20), 0.46)
    + [hit("plates", "chest", (0, 1.50, -1.55), 0.62), hit("plates", "chest", (0, 1.52, -0.95), 0.66), hit("plates", "spine", (0, 1.52, -0.15), 0.66), hit("plates", "spine", (0, 1.50, 0.40), 0.62), hit("plates", "pelvis", (0, 1.44, 0.95), 0.60), hit("plates", "pelvis", (0, 1.36, 1.55), 0.54),
       hit("furnace", "chest", (0, 1.46, -1.15), 0.62), hit("furnace", "spine", (0, 1.46, 0.10), 0.64), hit("furnace", "pelvis", (0, 1.38, 1.15), 0.56),
       hit("belly", "chest", (0, 0.80, -0.95), 0.52), hit("belly", "spine", (0, 0.80, 0.25), 0.54),
       hit("tail", "tail1", (0, 1.00, 2.45), 0.46), hit("tail", "tail2", (0, 0.88, 3.05), 0.36), hit("tail", "tail4", (0, 0.74, 4.20), 0.30), hit("tail", "tail6", (0, 0.78, 5.42), 0.62)]
    + both("body", "chest", (0.55, 1.12, -0.80), 0.48) + both("body", "spine", (0.58, 1.10, 0.25), 0.48) + both("body", "pelvis", (0.45, 1.05, 1.40), 0.46)
    + both("legs", "f_up_", (1.10, 1.08, -1.42), 0.34) + both("legs", "f_lo_", (1.42, 0.66, -1.46), 0.31) + both("legs", "f_ft_", (1.48, 0.20, -1.95), 0.30)
    + both("legs", "h_up_", (1.06, 1.06, 1.18), 0.35) + both("legs", "h_lo_", (1.38, 0.66, 1.28), 0.31) + both("legs", "h_ft_", (1.44, 0.20, 1.35), 0.30),
    "circles": [{"bone": "chest", "at": (0, 0, -1.2), "r": 1.05}, {"bone": "pelvis", "at": (0, 0, 0.9), "r": 0.98}, {"bone": "head", "at": (0, 0, -3.2), "r": 0.70}],
    "carve": [{"id": "head", "at": (0, 1.0, -3.4), "bone": "head"}, {"id": "back", "at": (0, 1.5, -0.6), "bone": "chest"}, {"id": "rump", "at": (0, 1.2, 1.5), "bone": "pelvis"}],
    "sever": "tail3", "plants": [],
})
