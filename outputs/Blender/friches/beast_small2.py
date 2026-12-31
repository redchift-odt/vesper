"""Petites meutes des régions neuves : Pinceur (crabe des algues, Port Azur) et Grésillon (lézard à crête de limaille, Fonderies).

blender -b --factory-startup -P beast_small2.py -- <pinceur|gresillon> preview all <dossier> | build x
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mathutils import Matrix

from beast_kit import *

args = argv()
NAME = next(k for k in ("pinceur", "gresillon") if k in args)
PREVIEW = "preview" in args
reset()
CRAB = NAME == "pinceur"
H = (0.0072 if PREVIEW else 0.0052) if CRAB else (0.0062 if PREVIEW else 0.0044)
V3 = lambda *a: np.array(a, F)

if CRAB:
    fld = Field((-1.02, -0.02, -1.16), (1.02, 0.74, 0.70), H)
    A, C = fld.add, fld.cut
    # a high domed shell, a sharp rim, teeth along its front
    A(Ball((0, .392, .010), (.345, .158, .268)), 0, "shell")
    A(Tube([(0, .375, -.255), (.17, .378, -.235), (.315, .375, -.120), (.375, .368, .030), (.310, .355, .175), (.15, .340, .270), (0, .335, .285)], [.036, .036, .034, .032, .030, .028, .028], [.024] * 7, n=44), .040, "shell")
    A(Ball((0, .290, .000), (.265, .105, .235)), .05, "under")
    for t, s in ((.05, .050), (.12, .060), (.19, .072), (.26, .082), (.33, .092), (.41, .108), (.49, .080), (.57, .055)):
        c = spline([(0, .380, -.268), (.17, .382, -.250), (.330, .378, -.125), (.395, .370, .030), (.330, .357, .185)], 60)
        p = c[int(t * 1.45 * 59)]
        d = unit(p - V3(0, .33, .03))
        A(Tube([p - d * .02, p + d * s * .5 + V3(0, .004, 0), p + d * s + V3(0, .016, 0)], [.026, .017, .003], [.020, .013, .003], n=8), .012, "tooth")
    for x, z, r in ((.105, -.090, .070), (.130, .070, .078), (.0, .000, .070), (.0, .150, .060), (.235, -.010, .055)):    # swellings over the gut and the gills
        A(Ball((x, .505 - 1.05 * (x * x + z * z), z), (r, r * .62, r * 1.05)), .05, "shell")
    A(Tube([(0, .338, -.215), (0, .336, -.275), (0, .325, -.296)], [.125, .110, .085], [(.034, .050), (.030, .048), (.018, .034)], n=12, p=2.4), .02, "face")
    A(Tube([(.0, .352, -.300), (.05, .350, -.298), (.105, .356, -.272)], [.011, .010, .008], n=8), .006, "face")       # upper lip
    for x, lo, r_ in ((.019, .262, .0175), (.055, .272, .0165), (.090, .292, .0130)):                              # folded jaw legs, side by side like a shutter
        A(Tube([(x, .340, -.292), (x * 1.06, (.34 + lo) / 2 + .006, -.316), (x * .92, lo, -.306)], [r_, r_ * 1.05, r_ * .62], [r_ * .75, r_ * .8, r_ * .5], up=(0, 0, 1), n=10, p=2.4), .0025, "jawleg")
        A(Tube([(x * .92, lo + .004, -.309), (x * .55 + .002, lo + .022, -.330), (x * .5, lo + .048, -.328)], [r_ * .50, r_ * .42, r_ * .2], n=7), .003, "jawleg")
    C(Tube([(-.004, .36, -.328), (0, .24, -.330)], [.0028, .0028], n=6), .003, "seam")
    EYE, LOOK, EYE_R = V3(.106, .508, -.330), unit(V3(.45, .18, -.88)), .0245
    A(Tube([(.078, .385, -.268), (.088, .440, -.298), (.103, .486, -.322)], [.020, .0165, .0215], n=9), .012, "stalk")
    fld.eye(EYE, EYE_R, LOOK, up=(.1, 1, .1), width=1.10, opening=.86, lid=1.20, k=.008)
    A(Tube([(.040, .375, -.285), (.052, .410, -.345), (.075, .425, -.420), (.120, .420, -.480)], [.0105, .0080, .0062, .0045], n=14), .006, "whisk")
    LEG_ = [[V3(.21, .345, -.150), V3(.475, .560, -.290), V3(.690, .235, -.420), V3(.765, .0, -.470)], [V3(.24, .345, -.045), V3(.550, .590, -.095), V3(.790, .240, -.145), V3(.875, .0, -.165)],
            [V3(.24, .345, .065), V3(.545, .585, .150), V3(.775, .240, .235), V3(.855, .0, .270)], [V3(.20, .345, .160), V3(.440, .545, .330), V3(.620, .225, .490), V3(.680, .0, .555)]]
    for J in LEG_:
        upk = V3(0, 1, 0)
        A(Tube([J[0] - V3(.05, .01, 0), J[0], J[0] * .85 + J[1] * .15], [.040, .042, .034], n=6), .02, "leg")
        A(Tube([J[0] * .9 + J[1] * .1, J[0] * .5 + J[1] * .5 + V3(0, .012, 0), J[1]], [.026, .031, .027], [(.040, .034), (.052, .044), (.036, .034)], up=upk, n=14), .008, "merus")
        A(Tube([J[1] + V3(0, .006, 0), J[1] * .72 + J[2] * .28, J[1] * .68 + J[2] * .32], [.027, .031, .026], n=8), .010, "leg")
        A(Tube([J[1] * .70 + J[2] * .30, J[1] * .38 + J[2] * .62, J[2]], [.0235, .0265, .0185], [(.030, .026), (.034, .028), (.020, .020)], up=upk, n=12), .006, "shin")
        A(Tube([J[2], J[2] * .55 + J[3] * .45 + V3(.012, 0, 0), J[3]], [.0185, .0150, .0030], n=14), .006, "tip")
        for t in (.30, .55, .80):                                      # thorns on the thighs
            p = J[0] * (1 - t) + J[1] * t + V3(0, .040, 0)
            A(Tube([p, p + V3(.010, .034, 0)], [.012, .003], n=4), .008, "tooth")
    S_, E_, W_ = V3(.165, .335, -.225), V3(.400, .430, -.400), V3(.345, .335, -.590)
    PD = unit(V3(-.34, -.05, -.94))
    PN = unit(np.cross(V3(0, 1, 0), PD))
    PN = PN if PN[0] > 0 else -PN
    PU = unit(np.cross(PD, PN))
    PU = PU if PU[1] > 0 else -PU
    at = lambda a, u, k=0.0: W_ + PD * a + PU * u + PN * k
    A(Tube([S_, S_ * .5 + E_ * .5 + V3(0, .015, 0), E_], [.046, .052, .054], [.050, .060, .060], n=12), .02, "arm")
    A(Tube([E_ + V3(0, 0, .015), E_ * .55 + W_ * .45 + V3(.016, .006, 0), W_], [.054, .066, .052], n=12), .012, "arm")
    for t in (.15, .5, .85):
        p = E_ * (1 - t) + W_ * t + V3(.04, .04, 0)
        A(Tube([p, p + V3(.018, .042, -.012)], [.016, .003], n=4), .010, "tooth")
    palm = [at(0, 0), at(.085, .004), at(.185, .004), at(.265, -.010)]
    A(Tube(palm, [.044, .058, .060, .040], [(.055, .055), (.088, .086), (.098, .096), (.050, .072)], up=PU, n=22, p=2.2), .008, "hand")
    # long narrow blades like garden shears
    fix_ = [at(.215, -.048), at(.330, -.072), at(.450, -.062), at(.555, -.026)]
    mov_ = [at(.225, .052), at(.340, .098), at(.455, .078), at(.560, .000)]
    A(Tube(fix_, [.036, .026, .018, .005], [(.040, .040), (.026, .034), (.018, .024), (.005, .005)], up=PU, n=26), .012, "fix")
    A(Tube(mov_, [.034, .025, .017, .005], [(.038, .034), (.034, .026), (.024, .018), (.005, .005)], up=PU, n=26), .004, "mov")
    for t in np.linspace(.12, .86, 8):
        c = spline(fix_, 50)[int(t * 49)]
        A(Ball(c + PU * .026 * (1.05 - .5 * t), .0120 * (1.25 - .7 * t)), .005, "fix")
        c = spline(mov_, 50)[int(t * 49)]
        A(Ball(c - PU * .024 * (1.05 - .5 * t), .0115 * (1.25 - .7 * t)), .005, "mov")
    for t in (.1, .36, .62, .88):
        p = spline(palm, 40)[int(t * 39)] + PU * np.interp(t, [0, .35, .7, 1], [.052, .086, .094, .052])
        A(Tube([p - PU * .01, p + PU * .036 - PD * .008], [.017, .003], n=5), .010, "tooth")
    m = fld.mesh()
else:
    fld = Field((-0.42, -0.02, -0.72), (0.42, 0.52, 1.10), H)
    A, C = fld.add, fld.cut
    A(Tube([(0, .205, .300), (0, .218, .150), (0, .228, -.020), (0, .232, -.160), (0, .238, -.250)], [.068, .098, .112, .098, .070], [(.052, .060), (.066, .086), (.074, .098), (.074, .086), (.062, .066)], n=26, p=2.2), 0, "torso")
    A(Tube([(0, .205, .280), (0, .172, .440), (0, .115, .640), (0, .070, .840), (0, .052, 1.030)], [.064, .048, .032, .018, .006], [(.050, .055), (.040, .042), (.028, .028), (.017, .017), (.006, .006)], n=34), .04, "tail")
    A(Tube([(0, .240, -.230), (0, .258, -.300), (0, .268, -.350)], [.066, .060, .062], [(.056, .060), (.052, .056), (.044, .050)], n=12), .03, "neck")
    A(Tube([(0, .280, -.330), (0, .284, -.410), (0, .262, -.500), (0, .245, -.575)], [.070, .074, .048, .024], [(.040, .034), (.044, .032), (.028, .018), (.016, .012)], n=20, p=2.3), .025, "skull")
    A(Tube([(0, .236, -.320), (0, .232, -.420), (0, .224, -.500), (0, .222, -.566)], [.062, .066, .044, .021], [(.022, .026), (.018, .026), (.014, .018), (.010, .010)], n=20, p=2.3), .010, "jaw")
    C(Tube([(0, .249, -.360), (0, .243, -.450), (0, .234, -.530), (0, .232, -.62)], [.10] * 4, [.0032] * 4), .003, "mouth")
    C(Tube([(0, .249, -.390), (0, .243, -.470), (0, .236, -.525)], [.044, .036, .018], [.011, .010, .006]), .006, "mouth")
    EYE, LOOK, EYE_R = V3(.0490, .3010, -.4350), unit(V3(.80, .16, -.55)), .0152
    A(Tube([EYE + V3(-.020, .010, .045), EYE + V3(-.004, .0185, .006), EYE + V3(-.014, .010, -.040)], [.012, .013, .008], [.007, .0075, .005], n=12), .008, "skull")
    for x, z, r_ in ((.0, -.335, .030), (.028, -.345, .024), (.052, -.350, .020)):                         # casque of plates behind the eyes
        A(Tube([(x, .300, z - .035), (x * 1.15, .322, z + .012), (x * 1.3, .326, z + .040)], [r_ * .7, r_, r_ * .25], [.010, .012, .004], n=8), .008, "skull")
    fld.eye(EYE, EYE_R, LOOK, up=(.2, 1, .2), width=1.14, opening=.56, lid=1.34, k=.008)
    C(Ball((.013, .262, -.566), (.0045, .004, .009)), .003, "nostril")
    for y, z, r in ((.262, -.300, .020), (.245, -.262, .022), (.255, -.340, .018)):                      # heavy cheeks
        A(Ball((.060, y, z), (r, r * 1.05, r * 1.6)), .025, "skull")
    JF = [V3(.075, .225, -.180), V3(.205, .250, -.130), V3(.245, .105, -.205), V3(.250, .018, -.235)]
    JH = [V3(.070, .205, .235), V3(.215, .245, .160), V3(.250, .110, .285), V3(.255, .018, .235)]
    for J, r in ((JF, (.044, .031, .021)), (JH, (.054, .036, .022))):
        A(Tube([J[0] - V3(.03, 0, 0), J[0] * .5 + J[1] * .5, J[1]], [r[0], r[0] * .92, r[1]], n=10), .030, "leg")
        A(Tube([J[1], J[1] * .55 + J[2] * .45, J[2]], [r[1], r[1] * .86, r[2]], n=10), .012, "leg")
        A(Tube([J[2], J[3] + V3(0, .006, 0)], [r[2], r[2] * .95], n=6), .010, "leg")
        for a in (-.95, -.40, .12, .62):
            d = V3(math.sin(a) * .9 + .25, 0, -math.cos(a))
            q = J[3] + unit(d) * (.082 if abs(a) < .7 else .062)
            A(Tube([J[3] + V3(0, .002, 0), (J[3] + q) / 2 + V3(0, .014, 0), q - V3(0, .008, 0)], [.0130, .0100, .0085], n=8), .006, "toes")
    m = fld.mesh()

v, n = m.v, m.normals()
near = lambda *names: np.min([fld.near(k, v) for k in names], 0)
eyed = near("lid")
low, mid = fbm(v, 4.0, 3), fbm(v, 11.0, 4, offset=3.0)
if CRAB:
    top = smooth(.0, .6, n[:, 1])
    shell = 1 - smooth(0, .02, near("shell"))
    hands = 1 - smooth(0, .006, near("fix", "mov"))
    tips = 1 - smooth(0, .003, near("tip"))
    tooth = 1 - smooth(0, .004, near("tooth"))
    m.push(.0040 * low + .0020 * mid + .0011 * fbm(v, 34.0, 3, offset=12.0))
    legd = 1 - smooth(0, .006, near("leg", "merus", "shin"))
    facing = 1 - smooth(0, .012, near("face", "jawleg", "stalk", "whisk"))
    size = np.clip(.0068 + .0075 * smooth(.0, .5, fbm(v, 5.0, 3, offset=8.0)) * (1 - legd), .0068, .014).astype(F)
    calm = np.clip(hands * .8 + tips + (eyed < .012) + tooth + facing, 0, 1)
    ridge = smooth(.55, .85, n[:, 1])
    idx = m.scatter(size * np.where(legd > .5, 1.7, 1.45), (calm < .5) & np.where(legd > .5, (ridge > .3) | (fbm(v, 9.0, 2, offset=5.0) > .30), fbm(v, 6.0, 3, offset=5.0) + .35 * top > .02), seed=5)
    hs, es, rs = m.stamp(idx, unit(np.stack([0 * low, 0 * low, 0 * low + 1], 1).astype(F)), size, lambda u, w, r: (.46 * np.sqrt(np.clip(1 - (u * u + w * w) / (.45 + .4 * r[1]), 0, 1)), np.clip(1 - (u * u + w * w), 0, 1)))
    m.push(hs * (1 - calm))
    # barnacles in colonies
    col_ = fbm(v, 4.0, 2, offset=41.0) + .25 * top
    ib = m.scatter(np.full(len(v), .050, F), (col_ > .34) & (shell > .5) & (n[:, 1] > .25), seed=9, limit=26)
    rad = np.full(len(v), .021, F)
    hb, eb, rb = m.stamp(ib, unit(np.stack([0 * low, 0 * low, 0 * low + 1], 1).astype(F)), rad, lambda u, w, r: ((.55 + .3 * r[1]) * np.clip((.95 - np.sqrt(u * u + w * w)) / .55, 0, 1)**.8 * (1 - .8 * (1 - smooth(.16, .34, np.sqrt(u * u + w * w)))), np.where(u * u + w * w < .9, 1.0, 0)))
    m.push(hb)
    weed = smooth(.35, .75, n[:, 1] + .45 * mid) * shell * (1 - np.clip(eb, 0, 1))
    m.push(.004 * weed)
    inside = 0 * low
    crest = 0 * low
else:
    head = 1 - smooth(0, .03, near("skull", "jaw"))
    inside = (1 - smooth(0, .005, near("mouth"))) * (v[:, 2] < -.355) * (v[:, 2] > -.555)
    # keeled scales in rows, larger along the spine
    flow = unit(np.stack([0 * low, 0 * low - .12, 0 * low + 1], 1).astype(F))
    legd = near("leg", "toes")
    lw = (1 - smooth(0, .02, legd)) * (np.abs(v[:, 0]) > .12)
    flow = unit(flow * (1 - lw)[:, None] + lw[:, None] * np.stack([np.sign(v[:, 0]) * .3, 0 * low - 1, 0 * low], 1).astype(F))
    back = smooth(.1, .8, n[:, 1])
    size = np.clip(.0125 + .0095 * back * (1 - head) - .0035 * lw - .002 * head, .008, .024).astype(F)
    size *= np.clip(1 - .55 * smooth(.45, 1.0, v[:, 2]), .4, 1)
    idx = m.scatter(size * 1.02, (eyed > .004) & (inside < .1), seed=5)

    def scale(u, w, r):
        q = np.clip(1 - (np.abs(w) * 1.05)**2.4 - np.where(u > 0, u * .92, -u * 1.25)**2.2, 0, 1)
        return (.30 + .16 * r[1]) * q**.45 * (1 + .55 * u) + .13 * np.clip(1 - np.abs(w) * 5, 0, 1) * q**.3, q

    hs, es, rs = m.stamp(idx, flow, size, scale)
    m.push(hs * (1 - inside) * (.62 + .5 * back) + .003 * low)
    calm, eb, tooth, hands, tips, shell, weed = (0 * low for _ in range(7))
    top = back
    crest = (1 - smooth(.012, .040, np.abs(v[:, 0]))) * smooth(.3, .7, n[:, 1]) * (v[:, 2] > -.36)
v, n = m.v, m.normals()
cavity = np.clip(.5 + m.cavity(6) * 140, 0, 1)
ball = np.min([np.linalg.norm(v - EYE * (k, 1, 1), axis=1) for k in (-1, 1)], 0)
m.a.update(cavity=cavity, dorsal=n[:, 1] * .5 + .5, mouth=np.clip(inside, 0, 1), lids=1 - smooth(0, .006, eyed), gran=np.clip(es, 0, 1), rnd=np.asarray(rs, F), barn=np.clip(eb, 0, 1), tooth=tooth, face=(1 - smooth(0, .008, near("jawleg", "face"))) if CRAB else 0 * low,
           hands=hands, tips=tips, weed=weed, crest=crest, tailk=smooth(.25, .9, v[:, 2]) if not CRAB else 0 * low)
hi = m.object("high")
N = Nodes("skin")
if CRAB:
    c1, h1 = N.surface("Leather030", .22, (.105, .098, .048), .10, .9)
    col = N.mix(c1, (.200, .100, .042), N.mul(N.step(N.noise(5, 5, offset=1.0), .46, .62), .75))                  # olive and rust, like bladder wrack
    col = N.mix(col, (.030, .034, .020), N.mul(N.step(N.add(N.attr("dorsal"), N.mul(N.sub(N.noise(7, 5, offset=4.0), .5), 1.0)), .55, .95), .70))
    col = N.mix(col, (.40, .300, .150), N.mul(N.attr("gran"), .50))
    col = N.mix(col, (.42, .330, .215), N.mul(N.step(N.attr("dorsal"), .38, .12), .60))                            # pale belly
    col = N.mix(col, (.36, .110, .050), N.mul(N.attr("hands"), .62))                                              # red blades
    col = N.mix(col, (.050, .034, .028), N.mul(N.attr("tips"), .55))
    col = N.mix(col, (.56, .420, .260), N.mul(N.attr("tooth"), .75))
    col = N.mix(col, (.33, .165, .075), N.mul(N.attr("face"), .55))
    g1, gh1 = N.surface("Moss001", .20, (.060, .070, .018), .25, 1.1)
    mm = N.step(N.add(N.attr("weed"), N.mul(N.sub(gh1, h1), .4)), .42, .66)
    col = N.mix(col, N.mix(g1, (.120, .052, .020), N.step(N.noise(6, 4, offset=9.0), .46, .60)), mm)
    col = N.mix(col, (.52, .490, .425), N.mul(N.attr("barn"), .85))
    col = N.mix(col, (.020, .015, .011), N.mul(N.step(N.attr("cavity"), .56, .95), .85))
    rough = N.mixf(N.mixf(.36, .30, N.attr("hands")), .88, mm)
    rough = N.mixf(rough, .82, N.attr("barn"))
    hh = N.mixf(h1, gh1, mm)
else:
    c1, h1 = N.surface("Leather030", .16, (.090, .086, .092), .05, .8)                                     # burnished iron
    c2, h2 = N.surface("rust_coarse_01", .34, (.265, .110, .048), .35, 1.0, warp=.02)
    ru = N.step(N.add(N.noise(6.5, 6, offset=2.0), N.mul(N.sub(N.attr("cavity"), .5), .55)), .47, .62)
    col = N.mix(c1, c2, ru)
    col = N.mix(col, (.030, .028, .032), N.mul(N.step(N.add(N.attr("dorsal"), N.mul(N.sub(N.noise(9, 4, offset=5.0), .5), .9)), .60, .95), .72))
    bars = N.new("ShaderNodeTexWave", bands_direction="Y")
    N.link(N.place((.36, .36, .36), warp=.05), bars.inputs[0])
    bars.inputs["Scale"].default_value = 1.0
    bars.inputs["Distortion"].default_value = 1.6
    col = N.mix(col, (.42, .200, .075), N.mul(N.mul(N.step(bars.outputs["Fac"], .62, .80), N.step(N.attr("dorsal"), .85, .45)), .55))    # copper bars on the flanks
    col = N.mix(col, (.440, .345, .235), N.mul(N.step(N.attr("dorsal"), .34, .10), .72))                           # pale throat and belly
    col = N.mix(col, (.45, .400, .360), N.mul(N.mul(N.attr("gran"), N.step(N.attr("rnd"), .55, .95)), .30))
    col = N.mix(col, (.018, .014, .013), N.mul(N.step(N.attr("cavity"), .55, .92), .85))
    col = N.mix(col, N.mix((.20, .055, .045), (.36, .13, .10), N.noise(24, 3)), N.attr("mouth"))
    rough = N.mixf(N.mixf(.40, .82, ru), .45, N.attr("mouth"))
    hh = N.mixf(h1, h2, ru)
col = N.mix(col, (.022, .018, .015), N.mul(N.attr("lids"), .75))
hi.data.materials.append(N.finish(col, hh, rough, N.mul(N.attr("crest"), .4) if not CRAB else 0.0, bump=.003))

c_ = V3(0, .30, -.10) if CRAB else V3(0, .20, .10)
D = 1.25 if CRAB else 1.05
views = {"side": (c_ + V3(-1.6 * D, .25, 0), c_, 45), "q": (c_ + V3(-.95, .50, -1.30) * D, c_, 45), "head": ((V3(0, .42, -.35) if CRAB else V3(0, .27, -.42)) + V3(-.38, .20, -.62), V3(0, .40, -.33) if CRAB else V3(0, .27, -.42), 45),
         "back": (c_ + V3(.95, .70, 1.2) * D, c_, 45), "top": (c_ + V3(.02, 2.0, .1) * D, c_, 45)}

# ------------------------------------------------------------------ filings that stand along the spine of the lizard
needles = []
if not CRAB:
    rc = np.random.default_rng(12)
    for i in range(230):
        t = rc.beta(1.25, 1.5)
        z = -.375 + t * .86
        yb = np.interp(z, [-.375, -.33, -.25, -.16, -.02, .15, .30, .44, .64], [.318, .312, .296, .304, .300, .283, .254, .208, .141])
        x = rc.normal(0, .016)
        tall = np.interp(t, [0, .10, .32, .60, 1], [.045, .105, .150, .100, .030]) * rc.uniform(.62, 1.15)
        lean = V3(x * 9 + rc.normal(0, .14), 1, .55 + rc.normal(0, .20))
        a = V3(x, yb - .012 - abs(x) * .35, z)
        needles.append((a, a + unit(lean) * tall, rc.uniform(.0038, .0068)))
    # the filings also cling where the body is magnetic: elbows, knees and the end of the tail
    for J, r_, l_ in ((JF, .030, .062), (JH, .035, .070)):
        for i in range(16):
            for k in (-1, 1):
                d = unit(V3(.55 + rc.normal(0, .30), .75 + rc.normal(0, .25), (.35 if J is JF else -.05) + rc.normal(0, .35)))
                a = J[1] + d * r_ * .75
                needles.append((a * (k, 1, 1), (a + unit(d + V3(0, .3, .4)) * l_ * rc.uniform(.5, 1.1)) * (k, 1, 1), rc.uniform(.0030, .0048)))
    for i in range(46):
        z = rc.uniform(.80, 1.02)
        th = rc.uniform(-1.9, 1.9)
        d = V3(math.sin(th), math.cos(th), .9)
        y, rr = np.interp(z, [.64, .84, 1.03], [.115, .070, .052]), np.interp(z, [.64, .84, 1.03], [.028, .017, .006])
        a = V3(0, y, z) + d * (1, 1, 0) * rr * .6
        needles.append((a, a + unit(d) * rc.uniform(.035, .085) * np.interp(z, [.8, .95, 1.02], [.5, 1, .9]), rc.uniform(.0030, .0050)))
if PREVIEW:
    eye_ball(EYE, EYE_R, (.02, .02, .015) if CRAB else (.45, .20, .03))
    if needles:
        q = cone_teeth(needles, 5, 4, (0, 0, .10))
        o = q.object("needles")
        mt = bpy.data.materials.new("iron")
        mt.use_nodes = True
        mt.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (.05, .05, .055, 1)
        mt.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = .8
        mt.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .35
        o.data.materials.append(mt)
    preview(NAME, args[-1], views, args[args.index("preview") + 1])

rig = Rig()
seg = {}
if CRAB:
    rig.add("pelvis", (0, .34, .12))
    rig.add("spine", (0, .36, .02), "pelvis")
    rig.add("chest", (0, .37, -.08), "spine")
    rig.add("head", (0, .35, -.20), "chest", tail=(0, .33, -.32))
    rig.add("jaw", (0, .34, -.29), "head", tail=(0, .25, -.32))
    rig.side("ear", (.078, .385, -.268), "head", tail=(.106, .50, -.33))
    seg = {"chest": [((-.20, .40, 0), (.20, .40, 0), .20, .20), ((0, .30, .12), (0, .30, -.16), .20, .18)], "head": [((0, .335, -.23), (0, .32, -.29), .08, .06)], "jaw": [((0, .32, -.315), (0, .25, -.322), .06, .05)]}
    LJ = [(LEG_[0][j] + LEG_[1][j]) / 2 for j in range(4)], [(LEG_[2][j] + LEG_[3][j]) / 2 for j in range(4)]
    legs = (("f", LJ[0], "chest", LEG_[:2]), ("h", LJ[1], "pelvis", LEG_[2:]))
    for tag, J, par, pair in legs:
        J = [np.array(p, F) for p in J]
        J[2] = J[2] + V3(0, 0, 0)
        for nm, p in zip(("_up", "_lo", "_ft"), J[:3]):
            rig.side(tag + nm, p, par if nm == "_up" else tag + {"_lo": "_up", "_ft": "_lo"}[nm], tail=J[3] if nm == "_ft" else None)
        rig.side(tag + "_to", J[2] * .25 + J[3] * .75, tag + "_ft", tail=J[3])
        for q, k in (("l", -1), ("r", 1)):
            X = V3(k, 1, 1)
            seg[f"{tag}_up_{q}"] = [((L[0] * .8 + L[1] * .2) * X, (L[0] * .04 + L[1] * .96) * X, .040, .034) for L in pair]
            seg[f"{tag}_lo_{q}"] = [((L[1] * .96 + L[2] * .04) * X, (L[1] * .04 + L[2] * .96) * X, .030, .020) for L in pair]
            seg[f"{tag}_ft_{q}"] = [((L[2] * .96 + L[3] * .04) * X, L[3] * X, .019, .004) for L in pair]
    for q, k in (("l", -1), ("r", 1)):
        X = V3(k, 1, 1)
        rig.add("cl_up_" + q, S_ * X, "chest")
        rig.add("cl_lo_" + q, E_ * X, "cl_up_" + q)
        rig.add("cl_ha_" + q, W_ * X, "cl_lo_" + q)
        rig.add("cl_fi_" + q, at(.212, .050) * X, "cl_ha_" + q, tail=mov_[-1] * X)
        seg["cl_up_" + q] = [((S_ * .8 + E_ * .2) * X, (S_ * .06 + E_ * .94) * X, .05, .056)]
        seg["cl_lo_" + q] = [((E_ * .95 + W_ * .05) * X, (E_ * .06 + W_ * .94) * X, .058, .052)]
        seg["cl_ha_" + q] = [(at(.03, 0) * X, at(.20, 0) * X, .062, .070)] + [(fix_[i] * X, fix_[i + 1] * X, a_, b_) for i, a_, b_ in ((0, .036, .026), (1, .026, .018), (2, .018, .005))]
        seg["cl_fi_" + q] = [(mov_[i] * X, mov_[i + 1] * X, a_, b_) for i, a_, b_ in ((0, .030, .026), (1, .026, .018), (2, .018, .005))]
        seg["ear_" + q] = [(V3(.084, .425, -.292) * X, V3(.106, .508, -.330) * X, .018, .026)]
else:
    rig.add("pelvis", (0, .208, .235))
    rig.add("spine", (0, .222, .06), "pelvis")
    rig.add("chest", (0, .230, -.12), "spine")
    rig.add("neck1", (0, .240, -.240), "chest")
    rig.add("head", (0, .262, -.335), "neck1", tail=(0, .25, -.57))
    rig.add("jaw", (0, .248, -.365), "head", tail=(0, .22, -.56))
    rig.add("tail1", (0, .200, .330), "pelvis")
    rig.add("tail2", (0, .160, .490), "tail1")
    rig.add("tail3", (0, .105, .670), "tail2")
    rig.add("tail4", (0, .066, .860), "tail3", tail=(0, .052, 1.03))
    seg = {"pelvis": [((0, .205, .30), (0, .215, .16), .068, .098)], "spine": [((0, .218, .13), (0, .226, -.02), .098, .112)], "chest": [((0, .228, -.05), (0, .235, -.20), .112, .085)],
           "neck1": [((0, .240, -.235), (0, .258, -.30), .068, .060)], "head": [((0, .275, -.35), (0, .250, -.56), .070, .024)],
           "tail1": [((0, .195, .345), (0, .165, .47), .058, .046)], "tail2": [((0, .155, .51), (0, .112, .65), .044, .032)], "tail3": [((0, .102, .69), (0, .072, .84), .030, .018)], "tail4": [((0, .064, .88), (0, .052, 1.03), .017, .006)]}
    legs = (("f", JF, "chest", None), ("h", JH, "pelvis", None))
    for tag, J, par, _ in legs:
        rig.side(tag + "_up", J[0], par)
        rig.side(tag + "_lo", J[1], tag + "_up")
        rig.side(tag + "_ft", J[2], tag + "_lo")
        rig.side(tag + "_to", J[3], tag + "_ft", tail=J[3] + V3(0, 0, -.08))
        R_ = (.046, .031, .021, .035)
        for q, k in (("l", -1), ("r", 1)):
            X = V3(k, 1, 1)
            seg[f"{tag}_up_{q}"] = [((J[0] * .55 + J[1] * .45) * X, J[1] * X, R_[0] * .9, R_[1])]
            seg[f"{tag}_lo_{q}"] = [((J[1] * .92 + J[2] * .08) * X, J[2] * X, R_[1], R_[2])]
            seg[f"{tag}_ft_{q}"] = [((J[2] * .9 + J[3] * .1) * X, (J[2] * .25 + J[3] * .75) * X, R_[2], R_[2])]
            seg[f"{tag}_to_{q}"] = [((J[3] + V3(.015, -.004, -.02)) * X, (J[3] + V3(.015, -.006, -.06)) * X, R_[3], R_[3])]


def label(c):
    s = (c[:, 0] > 0).astype(int)
    nm = lambda *names: np.min([fld.near(k, c) for k in names], 0)
    ax_ = np.abs(c[:, 0])
    if CRAB:
        out = s + 2 * (c[:, 1] > .362)
        which = np.argmin(np.stack([nm("shell", "under", "face"), nm("leg", "merus", "shin", "tip"), nm("arm"), nm("hand", "fix"), nm("mov"), nm("stalk", "lid", "whisk", "jawleg")]), 0)
        lz = np.digitize(c[:, 2] / np.maximum(ax_, .2), [-.42, .0, .42])                       # which leg of the four
        upper = np.interp(ax_, [.2, .5, .8], [.36, .56, .24])
        g = which == 1
        out[g] = (8 + s * 16 + lz * 2 + (c[:, 1] > upper))[g]
        out[g & (ax_ > .54) & (c[:, 1] < .5)] += 8
        outer = c[:, 0] * np.where(s > 0, 1, -1) > np.interp(-c[:, 2], [.59, .78, 1.15], [.345, .28, .15])
        for w, base in ((2, 44), (3, 48), (4, 52)):
            out[which == w] = (base + 2 * s + outer)[which == w]
        out[which == 5] = (56 + s)[which == 5]
        return out
    mid_ = np.interp(c[:, 2], [-.57, -.41, -.24, 0, .3, .64, 1.03], [.24, .255, .238, .222, .20, .115, .052])
    out = s + 2 * (c[:, 1] > mid_)
    l = (nm("leg", "toes") < .008) & (ax_ > .118)
    out[l] = (6 + 2 * s + (c[:, 1] > np.interp(ax_, [.1, .21, .25], [.22, .25, .10])) + 4 * (c[:, 2] > .03))[l]
    hd_ = (nm("skull", "jaw") < .006) & (c[:, 2] < -.33)
    sl = np.interp(-c[:, 2], [.36, .45, .53, .62], [.249, .243, .234, .232])
    out[hd_] = (16 + s + 2 * (c[:, 1] < sl))[hd_]
    out[nm("mouth") < .002] = 20
    t_ = c[:, 2] > .36
    out[t_] = (22 + s)[t_]
    return out


def fix(lm, W):
    if CRAB:
        return W
    lv = lm.v
    sl = np.interp(-lv[:, 2], [.36, .45, .53, .62], [.249, .243, .234, .232])
    j = smooth(-.365, -.400, lv[:, 2]) * smooth(.004, -.004, lv[:, 1] - sl)
    fr = lv[:, 2] < -.400
    j = lm.relax(j, 1)
    j[fr & (lv[:, 1] < sl)] = 1
    j[fr & (lv[:, 1] >= sl)] = 0
    W = W * (1 - j)[:, None]
    W[:, rig.i["jaw"]] += j
    return W


a = m.a
det = np.clip(1 - smooth(0, .05, np.min([fld.near(k, m.v) for k in (("fix", "mov", "face", "lid") if CRAB else ("skull", "jaw"))], 0)) * .8, .2, 1)
ob, lm, W, arm = assemble(NAME, m, hi, N, 11000 if CRAB else 9500, det, label, lambda c: 1.0 + .5 * (1 - smooth(0, .05, np.min([fld.near(k, c) for k in (("fix", "mov", "face", "lid") if CRAB else ("skull", "jaw"))], 0))),
                          rig, seg, .005 if CRAB else .013, 1 if CRAB else 5, size=1024 if not CRAB else 1536, extrude=.008, ray=.022, fix=fix,
                          vertex=lambda s: np.stack([a["weed"][s] * .8, a["mouth"][s], 0 * a["weed"][s], 0 * a["weed"][s]], 1), ao_dist=.3)
obs = [ob]
plants = []
LEG = lambda t, f: [{"bones": [f"{t}_up_{q}", f"{t}_lo_{q}", f"{t}_ft_{q}", f"{t}_to_{q}"], "front": f, "side": k} for q, k in (("l", -1), ("r", 1))]
if CRAB:
    t_ = (a["weed"] > .30) & (m.normals()[:, 1] > .45)
    edge = (a["weed"] > .05) & (np.abs(m.v[:, 0]) + np.abs(m.v[:, 2]) * .6 > .20) & (m.normals()[:, 1] > .2) & (m.v[:, 1] > .37)
    plants = grow([("wrack_b", m.scatter(.120, edge, seed=3), .32, .48, .25), ("ulva_a", m.scatter(.095, t_, seed=4), .18, .32, .55), ("wrack_b", m.scatter(.24, t_, seed=6), .28, .40, .5), ("anem_a", m.scatter(.26, t_, seed=8), .18, .26, .3)], m, lm, W, rig, sink=.008)
    flip = lambda p: V3(-1, 1, 1) * p
    info = {"legs": LEG("f", True) + LEG("h", False), "arms": [{"bones": ["cl_up_r", "cl_lo_r", "cl_ha_r", "cl_fi_r"], "tag": "cr", "dir": PD, "out": PN}, {"bones": ["cl_up_l", "cl_lo_l", "cl_ha_l", "cl_fi_l"], "tag": "cl", "dir": flip(PD), "out": flip(PN)}],
            "spine": ["pelvis", "spine", "chest"], "neck": ["head"], "tail": [], "mouth": (0, .28, -.33), "height": .62, "length": 1.25, "jaw_open": .3,
            "hits": [hit("head", "head", (0, .40, -.30), .15), hit("body", "chest", (0, .42, -.02), .27), hit("body", "pelvis", (0, .38, .18), .20)] + both("body", "cl_ha_", tuple(at(.2, 0)), .13),
            "circles": [{"bone": "chest", "at": (0, 0, 0), "r": .38}], "carve": [{"id": "body", "at": (0, .3, 0), "bone": "chest"}]}
else:
    nd = cone_teeth(needles, 5, 4, (0, 0, .10))
    ow = with_uv(nd, "crest")
    base = nd.v.reshape(len(needles), -1, 3).mean(1)
    Wn = W[nearest(lm.v, np.array([q[0] for q in needles], F))]
    bind(ow, rig, np.repeat(Wn, len(nd.v) // len(needles), 0), arm)
    obs.append(ow)
    cl = []
    for J in (JF, JH):
        for a_ in (-.95, -.40, .12, .62):
            d = unit(V3(math.sin(a_) * .9 + .25, 0, -math.cos(a_)))
            q = J[3] + d * (.082 if abs(a_) < .7 else .062)
            for k in (-1, 1):
                cl.append(((q + V3(0, -.004, 0)) * (k, 1, 1), (q + d * .030 + V3(0, -.012, 0)) * (k, 1, 1), .0062, ("f" if J is JF else "h") + "_to_" + ("l" if k < 0 else "r")))
    cm = cone_teeth([c[:3] for c in cl], 6, 4, (0, .1, 0))
    oc = with_uv(cm, "claws")
    Wc = np.zeros((len(cl), len(rig.j)), F)
    for i, c in enumerate(cl):
        Wc[i, rig.i[c[3]]] = 1
    bind(oc, rig, np.repeat(Wc, len(cm.v) // len(cl), 0), arm)
    obs.append(oc)
    info = {"legs": LEG("f", True) + LEG("h", False), "spine": ["pelvis", "spine", "chest"], "neck": ["neck1", "head"], "tail": ["tail1", "tail2", "tail3", "tail4"], "mouth": (0, .24, -.56), "height": .42, "length": 1.6, "jaw_open": .55,
            "hits": [hit("head", "head", (0, .27, -.44), .13), hit("body", "chest", (0, .24, -.10), .17), hit("body", "pelvis", (0, .22, .20), .15), hit("body", "tail2", (0, .15, .52), .09)],
            "circles": [{"bone": "chest", "at": (0, 0, 0), "r": .24}], "carve": [{"id": "body", "at": (0, .15, 0), "bone": "chest"}]}
info.update({"name": NAME, "bones": rig_info(rig), "jaw": "jaw", "eyes": [{"at": EYE * (k, 1, 1), "r": EYE_R, "look": LOOK * (k, 1, 1), "bone": "head" if not CRAB else ("ear_l" if k < 0 else "ear_r")} for k in (-1, 1)], "plants": plants})

# sculpted at the size of a cat, then grown to the size the game needs: a crab as wide as a tyre, a lizard as long as a wolf
GROW = 1.38 if CRAB else 1.68
for o in [*obs, arm]:
    o.data.transform(Matrix.Scale(GROW, 4))
big = lambda q: [round(float(x) * GROW, 4) for x in q]
for group in ("bones", "eyes", "hits", "circles", "carve", "plants"):
    for q in info.get(group, []):
        q["at"] = big(q["at"])
        if "r" in q and group != "plants":
            q["r"] = round(float(q["r"]) * GROW, 4)
        if group == "plants":
            q["s"] = round(q["s"] * GROW, 3)
info["mouth"] = big(info["mouth"])
info["height"] *= GROW
info["length"] *= GROW
export(NAME, obs, arm, info)
