"""Faune paisible des friches : biche, cerf, mouton, bélier, renard, sanglier, marcassin, héron, mouette.

blender -b --factory-startup -P beast_fauna.py -- <espèce> preview all <dossier> | <espèce> build x

Un seul maillage léger par espèce, sans squelette Godot : chaque sommet porte deux os au plus, et le
shader beast_fauna.gdshader calcule la marche, le galop, la tête au sol, le couchage et le vol.
Sortie : models/beasts/fauna_<espèce>.bin (sommets) et .json (articulations, réglages), tex fauna_<espèce>_*.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beast_kit import *

args = argv()
KINDS = ("hind", "stag", "sheep", "ram", "fox", "boar", "piglet", "heron", "heron_fly", "gull", "gull_fly")
NAME = next(k for k in KINDS if k in args)
PREVIEW = "preview" in args
reset()

DEER, WOOL, FOX = NAME in ("hind", "stag"), NAME in ("sheep", "ram"), NAME == "fox"
PIG, BIRD, FLY = NAME in ("boar", "piglet"), NAME.startswith(("heron", "gull")), NAME.endswith("_fly")
HERON, GULL = NAME.startswith("heron"), NAME.startswith("gull")

# ------------------------------------------------------------------ anatomy
# trunk: (z, y, half width, up, down) ; neck, head: (y, z, half width, up, down) ; legs: joints and radii.
if DEER:
    H, SIZE, TRIS = 0.0068, 1.0, 4200 if NAME == "hind" else 7000
    big = NAME == "stag"
    trunk = [(.67, .93, .060, .065, .09), (.52, .94, .130, .115, .17), (.26, .91, .158, .125, .185), (0, .885, .170, .140, .215), (-.25, .88, .165, .160, .225), (-.45, .885, .135, .155, .205), (-.62, .92, .080, .110, .130)]
    neck = [(.965, -.47, .095, .145, .155), (1.10, -.635, .074, .105, .115), (1.25, -.755, .060, .074, .088), (1.365, -.815, .053, .058, .066)]
    if big:
        neck = [(.965, -.47, .120, .160, .200), (1.10, -.635, .102, .125, .175), (1.25, -.755, .080, .088, .130), (1.365, -.815, .058, .062, .080)]
    head = [(1.402, -.800, .056, .055, .064), (1.396, -.885, .061, .054, .080), (1.370, -.965, .047, .045, .064), (1.334, -1.055, .0350, .034, .043), (1.312, -1.110, .0325, .030, .035), (1.300, -1.135, .0265, .023, .026)]
    ears = [((.046, 1.446, -.815), (.128, 1.520, -.790), (.196, 1.575, -.785), .047)]
    fore = [(.105, .89, -.44), (.112, .665, -.355), (.092, .37, -.405), (.088, .025, -.405)]
    hind = [(.105, .93, .43), (.125, .675, .295), (.092, .435, .570), (.088, .025, .480)]
    rf, rh = (.085, .050, .025, .0185), (.120, .058, .0265, .0200)
    tail = [(0, .985, .655), (0, .93, .715), (0, .85, .735)], [.030, .034, .012]
    eye, look, er = (.0530, 1.414, -.918), (.90, .12, -.42), .0160
    mouth = (0, 1.282, -1.140)
elif WOOL:
    H, SIZE, TRIS = 0.0066, .75, 3800 if NAME == "sheep" else 4800
    trunk = [(.53, .62, .11, .10, .13), (.38, .605, .20, .165, .21), (.12, .585, .235, .185, .24), (-.14, .585, .23, .185, .24), (-.35, .61, .18, .165, .21), (-.49, .65, .10, .11, .13)]
    neck = [(.68, -.41, .115, .13, .14), (.79, -.53, .092, .10, .11), (.865, -.60, .074, .08, .085)]
    head = [(.905, -.605, .056, .056, .060), (.885, -.69, .054, .050, .062), (.825, -.79, .040, .038, .046), (.785, -.855, .031, .028, .031), (.77, -.875, .024, .022, .022)]
    ears = [((.045, .905, -.650), (.130, .880, -.640), (.195, .835, -.650), .036)]
    fore = [(.105, .56, -.32), (.110, .415, -.262), (.092, .235, -.300), (.090, .020, -.300)]
    hind = [(.105, .58, .33), (.125, .415, .235), (.095, .265, .400), (.092, .020, .340)]
    rf, rh = (.075, .042, .0240, .0215), (.10, .048, .0245, .0215)
    tail = [(0, .66, .53), (0, .55, .58), (0, .42, .57)], [.045, .050, .030]
    eye, look, er = (.0480, .905, -.715), (.92, .10, -.38), .0140
    mouth = (0, .752, -.875)
elif FOX:
    H, SIZE, TRIS = 0.0040, .42, 3600
    trunk = [(.30, .352, .042, .042, .046), (.20, .355, .066, .056, .072), (.02, .348, .070, .062, .080), (-.16, .348, .074, .070, .090), (-.28, .368, .056, .062, .074)]
    neck = [(.395, -.255, .064, .066, .078), (.455, -.345, .055, .052, .072), (.490, -.400, .048, .044, .054)]
    head = [(.500, -.412, .054, .044, .046), (.496, -.468, .054, .040, .044), (.474, -.525, .030, .022, .027), (.459, -.575, .0185, .014, .018), (.455, -.598, .012, .010, .011)]
    ears = [((.035, .522, -.430), (.050, .566, -.422), (.061, .610, -.416), .030)]
    fore = [(.050, .335, -.215), (.052, .238, -.172), (.044, .128, -.200), (.044, .016, -.205)]
    hind = [(.050, .345, .215), (.062, .240, .135), (.048, .145, .272), (.046, .016, .232)]
    rf, rh = (.040, .0225, .0140, .0135), (.055, .029, .0140, .0135)
    tail = [(0, .362, .295), (0, .315, .42), (0, .250, .58), (0, .222, .72), (0, .235, .82)], [.022, .042, .062, .052, .014]
    eye, look, er = (.0335, .502, -.512), (.62, .20, -.76), .0085
    mouth = (0, .442, -.597)
elif NAME == "boar":
    H, SIZE, TRIS = 0.0070, .85, 4400
    trunk = [(.55, .555, .070, .08, .11), (.42, .580, .140, .130, .185), (.16, .600, .172, .160, .23), (-.12, .625, .188, .215, .255), (-.34, .645, .182, .255, .262), (-.50, .645, .145, .195, .205)]
    neck = [(.645, -.46, .140, .19, .18), (.620, -.60, .115, .155, .150), (.600, -.69, .098, .115, .125)]
    head = [(.590, -.67, .092, .105, .105), (.545, -.78, .078, .078, .094), (.470, -.905, .053, .048, .062), (.415, -1.005, .042, .037, .045), (.398, -1.045, .040, .036, .036)]
    ears = [((.070, .690, -.690), (.105, .765, -.675), (.120, .835, -.680), .038)]
    fore = [(.110, .54, -.36), (.115, .375, -.280), (.100, .215, -.330), (.098, .022, -.335)]
    hind = [(.110, .56, .36), (.130, .390, .255), (.098, .255, .430), (.095, .022, .375)]
    rf, rh = (.095, .056, .0330, .0270), (.125, .064, .0310, .0260)
    tail = [(0, .64, .575), (0, .55, .625), (0, .42, .625)], [.016, .013, .017]
    eye, look, er = (.0665, .592, -.795), (.90, .16, -.40), .0115
    mouth = (0, .362, -1.030)
elif NAME == "piglet":
    H, SIZE, TRIS = 0.0033, .30, 2600
    trunk = [(.215, .235, .032, .034, .046), (.14, .242, .064, .058, .076), (0, .242, .076, .066, .086), (-.13, .248, .075, .074, .086), (-.20, .252, .060, .064, .072)]
    neck = [(.255, -.185, .060, .064, .068), (.256, -.235, .050, .052, .056)]
    head = [(.262, -.230, .048, .047, .049), (.250, -.280, .041, .037, .043), (.226, -.330, .026, .023, .028), (.213, -.358, .0195, .017, .0185)]
    ears = [((.034, .296, -.242), (.050, .325, -.236), (.058, .348, -.238), .017)]
    fore = [(.045, .212, -.140), (.047, .148, -.108), (.041, .085, -.130), (.040, .012, -.132)]
    hind = [(.045, .222, .140), (.055, .152, .095), (.042, .098, .170), (.040, .012, .146)]
    rf, rh = (.038, .0215, .0125, .0112), (.050, .025, .0125, .0112)
    tail = [(0, .255, .218), (0, .225, .240), (0, .190, .238)], [.0075, .0065, .0075]
    eye, look, er = (.0345, .271, -.284), (.90, .16, -.40), .0068
    mouth = (0, .196, -.350)
elif HERON:
    H, SIZE, TRIS = 0.0045, 1.0, 3200 if not FLY else 1800
    if not FLY:
        trunk = [(.37, .545, .020, .014, .016), (.22, .610, .055, .045, .055), (.04, .670, .078, .070, .085), (-.10, .715, .070, .072, .085), (-.18, .735, .042, .048, .055)]
        neck = [(.735, -.150, .036, .042, .046), (.800, -.235, .026, .026, .032), (.900, -.215, .0205, .021, .023), (1.000, -.165, .0190, .020, .020), (1.075, -.190, .0205, .021, .021)]
        head = [(1.088, -.190, .0230, .022, .022), (1.088, -.240, .0230, .021, .021), (1.083, -.285, .0135, .012, .012), (1.074, -.360, .0085, .0080, .0080), (1.064, -.430, .0040, .0040, .0040)]
        hind = [(.040, .620, .050), (.045, .490, -.010), (.045, .290, .070), (.045, .012, .040)]
        rh = (.045, .021, .0095, .0082)
        eye, look, er = (.0205, 1.094, -.246), (.95, .05, -.25), .0065
        mouth = (0, 1.062, -.430)
    else:
        trunk = [(.36, .010, .030, .010, .010), (.22, .005, .052, .035, .040), (.04, 0, .076, .062, .072), (-.10, 0, .070, .062, .072), (-.20, -.005, .045, .045, .052)]
        neck = [(-.030, -.190, .040, .042, .050), (-.050, -.270, .032, .034, .042), (.000, -.310, .026, .028, .034), (.045, -.285, .023, .026, .028)]
        head = [(.052, -.285, .0230, .022, .022), (.048, -.335, .0230, .021, .021), (.042, -.380, .0135, .012, .012), (.034, -.455, .0085, .0080, .0080), (.026, -.525, .0045, .0045, .0045)]
        eye, look, er = (.0205, .054, -.340), (.95, .05, -.25), .0065
        mouth = (0, .02, -.52)
    ears, tail = [], None
else:
    H, SIZE, TRIS = 0.0030, .42, 2200 if not FLY else 1300
    if not FLY:
        trunk = [(.255, .196, .020, .008, .009), (.150, .214, .044, .036, .042), (.02, .234, .066, .058, .068), (-.085, .255, .062, .058, .064), (-.145, .278, .043, .044, .046)]
        neck = [(.278, -.125, .045, .046, .050), (.312, -.160, .038, .038, .040)]
        head = [(.330, -.165, .0375, .036, .034), (.330, -.200, .0330, .031, .029), (.323, -.228, .0110, .011, .011), (.319, -.262, .0085, .0095, .0090), (.312, -.284, .0040, .005, .005)]
        hind = [(.028, .200, .025), (.030, .150, -.008), (.030, .088, .024), (.030, .007, .010)]
        rh = (.024, .0130, .0064, .0062)
        eye, look, er = (.0310, .339, -.196), (.94, .10, -.34), .0050
        mouth = (0, .312, -.284)
    else:
        trunk = [(.225, .004, .040, .006, .007), (.140, .002, .042, .028, .032), (.02, 0, .060, .050, .056), (-.085, 0, .056, .050, .054), (-.145, .002, .043, .042, .044)]
        neck = [(.004, -.130, .044, .044, .046), (.010, -.170, .038, .038, .039)]
        head = [(.014, -.175, .0375, .036, .034), (.014, -.210, .0330, .031, .029), (.007, -.238, .0110, .011, .011), (.002, -.272, .0085, .0095, .0090), (-.006, -.294, .0040, .005, .005)]
        eye, look, er = (.0310, .023, -.206), (.94, .10, -.34), .0050
        mouth = (0, 0, -.29)
    ears, tail = [], None

P3 = lambda row: (0, row[1], row[0])
N3 = lambda row: (0, row[0], row[1])
pts = [P3(r) for r in trunk] + [N3(r) for r in head] + ([N3(r) for r in neck])
lo = np.min(pts, 0) - .30 * SIZE
hi_ = np.max(pts, 0) + .24 * SIZE
lo[1] = -.02 if not FLY else -.16 * SIZE
hi_[0] = (.33 if WOOL else .30 * SIZE) if not BIRD else .14 * SIZE
if NAME == "stag":
    hi_[0], hi_[1] = .54, 2.54
if ears:
    hi_[1] = max(hi_[1], ears[0][2][1] + .10 * SIZE)
if tail:
    hi_[2] = max(hi_[2], max(p[2] for p in tail[0]) + .08 * SIZE)
if HERON and FLY:
    hi_[2] = .74
fld = Field(lo, hi_, H * (1.35 if PREVIEW else 1.0))
A, C = fld.add, fld.cut
S = SIZE

A(Tube([P3(r) for r in trunk], [r[2] for r in trunk], [(r[3], r[4]) for r in trunk], n=34), 0, "trunk")
A(Tube([N3(r) for r in neck], [r[2] for r in neck], [(r[3], r[4]) for r in neck], n=22), .06 * S, "neck")
A(Tube([N3(r) for r in head], [r[2] for r in head], [(r[3], r[4]) for r in head], n=24, p=2.0 if BIRD or FOX else 2.2), .025 * S if not BIRD else .012 * S, "head")

if not BIRD:
    jaw0, jaw1 = np.array(N3(head[1])), np.array(N3(head[3]))
    A(Ball(jaw0 + np.array((head[1][2] * .50, -head[1][4] * .55, .010 * S)), np.array((.020, .034, .042)) * S), .020 * S, "head")      # jaw
    A(Tube([jaw0 * .80 + jaw1 * .20 - (0, head[1][4] * .85, 0), jaw1 - (0, head[3][4] * .9, 0)], [.018 * S, .014 * S], n=6), .016 * S, "head")
    if FOX:
        A(Ball((.040, .476, -.440), (.024, .028, .030)), .018, "head")
    brow = np.array(eye, F)
    A(Ball(brow + np.array((-.012, .014, .004)) * S, (.016 * S, .012 * S, .024 * S)), .014 * S, "head")
    C(Tube([np.array(mouth) + (0, .012 * S, -.02 * S), np.array(mouth) * .55 + jaw0 * .45 - (0, head[1][4] * .42, 0)], [.05 * S, .10 * S], [.0025 * S, .0015 * S], n=8), .004 * S, "slit_mouth")
    nose = np.array(N3(head[-1]))
    for q in (0.5,):
        C(Ball(nose + (head[-1][2] * q, head[-1][3] * .35, -.018 * S), np.array((.0055, .005, .010)) * S), .004 * S, "nostril")
    if PIG:                                                                                    # the disc of the snout
        A(Ball(nose + (0, 0, -.012 * S), (head[-1][2] * 1.12, head[-1][3] * 1.10, .012 * S)), .008 * S, "nose")
    for a, b, c, w in ears:
        a, b, c = (np.array(q, F) for q in (a, b, c))
        side = unit(np.cross(c - a, (0, 0, 1)))
        A(Tube([a, (a + b) / 2, b, (b + c) / 2, c], [w * (.95 if FOX else .55), w * 1.0, w * (.86 if FOX else 1.0), w * (.50 if FOX else .66), w * .14], [w * .36, w * .34, w * .30, w * .26, w * .14], up=(0, 0, 1) if not FOX else (0, .15, 1), n=14), .012 * S, "ear")
        C(Tube([a * .7 + b * .3 + (0, 0, -w * .50), b + (0, 0, -w * .50), c * .7 + b * .3 + (0, 0, -w * .42)], [w * .40, w * .66, w * .22], [w * .30, w * .32, w * .18], up=(0, 0, 1), n=12), .006 * S, "ear_in")
fld.eye(np.array(eye, F), er, np.array(look, F), up=(.1, 1, .1), width=1.14, opening=.72, lid=1.30, k=.008 * S)
A(Ball(np.array(eye, F), er), 0, "ball")

LEGS = []
if not BIRD:
    LEGS = [("f", fore, rf), ("h", hind, rh)]
elif not FLY:
    LEGS = [("h", hind, rh)]
for tag, J, R_ in LEGS:
    J = [np.array(p, F) for p in J]
    front = tag == "f"
    if BIRD:
        A(Tube([J[0], J[1]], [R_[0], R_[1]], n=8), .03 * S, "thigh")
        A(Tube([J[1], J[2]], [R_[1], R_[2]], n=8), .006 * S, "leg")
        A(Ball(J[2], (R_[2] * 1.3,) * 3), .004 * S, "leg")
        A(Tube([J[2], J[3] + (0, .010, 0)], [R_[2], R_[3]], n=8), .004 * S, "leg")
        spread_ = ((-.030, -.062), (.004, -.078), (.036, -.058), (.0, .040)) if HERON else ((-.020, -.040), (.002, -.048), (.022, -.038))
        for dx, dz in spread_:
            A(Tube([J[3] + (0, .002, 0), J[3] + (dx, -.002, dz)], [R_[3] * .95, R_[3] * .62], n=5), .004 * S, "leg")
        if GULL:
            A(Ball(J[3] + (.001, -.001, -.022), (.018, .0042, .022)), .003, "leg")
        continue
    # muscles: a flat upper mass, the joint, then the dry tendons
    A(Tube([J[0] + (-.02 * S, (.04 if front else -.005) * S, 0), (J[0] + J[1]) / 2, J[1]], [R_[0] * .62, R_[0] * .60, R_[1] * .72], [R_[0] * 1.15, R_[0] * 1.0, R_[1] * 1.15], up=(0, 0, 1), n=12), .055 * S, "thigh")
    if not front:
        A(Tube([J[0] + (-.01 * S, .01 * S, .10 * S), J[1] * .55 + J[0] * .45 + (0, 0, .075 * S), J[1] * .45 + J[2] * .55], [R_[0] * .50, R_[0] * .48, R_[1] * .45], [R_[0] * .75, R_[0] * .62, R_[1] * .55], up=(0, 0, 1), n=10), .05 * S, "thigh")
    A(Tube([J[1], J[1] * .55 + J[2] * .45, J[2]], [R_[1] * .74, R_[1] * .60, R_[2] * .85], [R_[1] * 1.05, R_[1] * .78, R_[2] * 1.05], up=(0, 0, 1), n=12), .022 * S, "leg")
    A(Ball(J[2] + (0, 0, .004 * S if not front else 0), (R_[2] * 1.02, R_[2] * 1.35, R_[2] * 1.18)), .012 * S, "leg")
    if not front:
        A(Tube([J[2] + (0, .035 * S, .020 * S), J[2] + (0, .004 * S, .022 * S)], [R_[2] * .50, R_[2] * .62], n=5), .012 * S, "leg")       # point of the hock
    fet = J[2] * .22 + J[3] * .78 + (0, 0, .004 * S)
    A(Tube([J[2], J[2] * .5 + J[3] * .5, fet], [R_[3] * 1.0, R_[3] * .86, R_[3] * 1.05], [R_[3] * 1.2, R_[3] * 1.05, R_[3] * 1.15], up=(0, 0, 1), n=10), .010 * S, "leg")
    A(Ball(fet, (R_[3] * 1.12, R_[3] * 1.10, R_[3] * 1.2)), .008 * S, "leg")
    if FOX:
        A(Tube([fet, J[3] + (0, .004, -.012)], [R_[3], R_[3] * 1.15], n=6), .008, "leg")
        A(Ball(J[3] + (0, .0, -.020), (.0165, .0135, .026)), .008, "hoof")
        for dx in (-.0085, 0, .0085):
            A(Ball(J[3] + (dx, -.004, -.040 + abs(dx) * .8), (.0062, .0082, .011)), .003, "hoof")
    else:
        A(Tube([fet, J[3] + (0, .030 * S, -.022 * S)], [R_[3] * 1.0, R_[3] * .98], n=6), .008 * S, "leg")
        for dx in (-.0095 * S, .0095 * S):                                                     # two toes
            A(Tube([J[3] + (dx, .034 * S, -.020 * S), J[3] + (dx * 1.15, -.004 * S, -.048 * S)], [R_[3] * .56, R_[3] * .72], [R_[3] * .9, R_[3] * 1.35], up=(0, 0, 1), n=5), .003 * S, "hoof")
        if DEER or PIG:
            A(Ball(fet + (0, -.006 * S, R_[3] * 1.25), (R_[3] * .55, R_[3] * .6, R_[3] * .5)), .004 * S, "hoof")

if DEER:
    A(Tube([(0, 1.03, -.34), (0, 1.06, -.46), (0, 1.07, -.55)], [.05, .05, .045], n=8), .07, "trunk")
if NAME == "stag":
    rm = np.random.default_rng(8)
    for i in range(46):                                                                        # the mane of the rut
        t = rm.random()
        k = t * (len(neck) - 1.001)
        a, b = np.array(neck[int(k)], F), np.array(neck[int(k) + 1], F)
        q = a + (b - a) * (k - int(k))
        an = rm.uniform(-1.0, 1.0)
        root = np.array((abs(np.sin(an)) * q[2] * .85, q[0] - np.cos(an) * q[4] * .82 * .75, q[1] - np.cos(an) * q[4] * .45))
        tip = root + np.array((rm.uniform(-.01, .02), -rm.uniform(.07, .13), rm.uniform(-.01, .04)))
        A(Tube([root, (root + tip) / 2 + (0, 0, -.012), tip], [.022, .020, .006], n=6), .012, "mane")
    beams = [([(.040, 1.545, -.880), (.085, 1.625, -.855), (.200, 1.790, -.775), (.315, 1.985, -.745), (.345, 2.200, -.825), (.300, 2.420, -.945)], [.026, .023, .0205, .019, .0165, .009]),
             ([(.070, 1.600, -.860), (.095, 1.625, -1.000), (.125, 1.735, -1.110)], [.0185, .0150, .0085]),
             ([(.140, 1.705, -.815), (.185, 1.755, -.960), (.225, 1.865, -1.050)], [.0175, .0145, .0085]),
             ([(.290, 1.930, -.748), (.365, 1.995, -.900), (.400, 2.110, -.985)], [.0175, .0145, .0085]),
             ([(.345, 2.180, -.815), (.430, 2.295, -.790), (.480, 2.420, -.815)], [.0160, .0135, .0085]),
             ([(.335, 2.260, -.860), (.320, 2.370, -.750), (.300, 2.470, -.690)], [.0155, .0130, .0085])]
    for p, r in beams:
        p = [np.array(q) + (0, -.098, .070) for q in p]
        A(Tube(p, r, n=18 if len(p) > 3 else 9), .010, "antler")
    A(Ball((.040, 1.462, -.810), (.031, .012, .031), axis=(-.4, 0, 1)), .006, "antler")
if WOOL:
    rl = np.random.default_rng(5)
    for row, (y0, ln) in enumerate(((.40, .13), (.47, .13), (.55, .13), (.63, .12))):           # long locks, hanging in rows
        for i in range(17):
            z = -.42 + i * .058 + .028 * (row % 2) + rl.uniform(-.012, .012)
            q = np.array([np.interp(z, [r[0] for r in trunk][::-1], [r[k] for r in trunk][::-1]) for k in range(1, 5)])
            dy = (y0 - q[0]) / (q[3] if y0 < q[0] else q[2])
            x = q[1] * math.sqrt(max(1 - dy * dy, .06))
            A(Tube([(x * .97, y0 + .02, z), (x * 1.06, y0 - ln * .45, z + .008), (x * 1.02, y0 - ln, z + rl.uniform(-.015, .02))], [.034, .030, .010], [.022, .020, .008], n=7), .016, "wool")
    for i in range(5):
        A(Ball((.012 * i, .955 - .010 * i, -.60 + .012 * i), (.030, .026, .034)), .018, "wool")
if NAME == "ram":
    th = np.linspace(math.radians(128), math.radians(-205), 15)
    s_ = np.linspace(0, 1, 15)
    R0 = .098 + .030 * s_
    A(Tube(np.stack([.044 + .150 * s_**1.25, .862 + R0 * np.sin(th), -.628 + R0 * np.cos(th)], 1), .0275 * (1 - s_)**.65 + .006, .0225 * (1 - s_)**.65 + .006, n=46), .010, "horn")
if NAME == "boar":
    ridge = [(.20, .752), (.02, .800), (-.12, .842), (-.24, .880), (-.36, .902), (-.48, .872), (-.58, .800), (-.67, .735)]
    for i, (z, y) in enumerate(ridge[:-1]):
        z1, y1 = ridge[i + 1]
        for k in range(6):
            t = k / 6
            p = np.array((0, y + (y1 - y) * t - .02, z + (z1 - z) * t))
            A(Tube([p, p + (0, .055 + .022 * math.sin(i * 2.1 + k * 1.7), .045)], [.017, .006], [.034, .010], up=(0, 0, 1), n=4), .012, "bristle")
    A(Tube([(.042, .408, -.945), (.069, .432, -.968), (.072, .478, -.958)], [.0125, .0105, .0045], n=8), .004, "tusk")
if tail:
    A(Tube(tail[0], tail[1], n=18), .025 * S, "tail")
if BIRD and not FLY:
    w0 = [(.050, .705, -.115), (.075, .680, -.02), (.080, .635, .12), (.050, .580, .30), (.016, .545, .405)] if HERON else [(.046, .262, -.095), (.062, .250, -.02), (.062, .232, .10), (.038, .212, .235), (.010, .204, .315)]
    k = S if HERON else .62
    A(Tube(w0, [.018 * k, .021 * k, .019 * k, .013 * k, .006 * k], [(.052 * k, .060 * k), (.062 * k, .076 * k), (.055 * k, .066 * k), (.030 * k, .036 * k), (.009 * k, .010 * k)], n=20), .012 * k, "wing")
if HERON:
    e = np.array(N3(head[0]), F)
    A(Tube([e + (0, .016, -.015), e + (0, .006, .060), e + (0, -.022, .150)], [.0085, .0068, .0040], n=9), .006, "plume")
    if FLY:
        A(Tube([(.022, -.020, .20), (.024, -.030, .42), (.024, -.022, .60)], [.014, .0085, .0080], n=10), .012, "leg")
        A(Tube([(.024, -.022, .60), (.026, -.016, .70)], [.0085, .0050], n=5), .005, "leg")
if FLY and GULL:
    for x in (0, .022, .044, .066):
        A(Tube([(x * .4, .004, .15), (x, .004, .255 - x * .35)], [.017, .015], [.0045, .0040], n=6), .004, "fan")

m = fld.mesh()
v, n = m.v, m.normals()
near = lambda *names: np.min([fld.near(k, v) for k in names if k in fld.prims] + [np.full(len(v), BIG, F)], 0)
soft_ = lambda d, w: 1 - smooth(0.0, w * S, d)
low, mid, fine = fbm(v / S, 3.0, 3), fbm(v / S, 11.0, 4, offset=3.0), fbm(v / S, 34.0, 3, offset=7.0)
headm = soft_(near("head", "ear", "nose"), .02) * (np.min([fld.near(k, v) for k in ("head",)], 0) <= fld.near("neck", v) + .012 * S)
legm = soft_(near("leg", "hoof"), .012)
hoofm = soft_(near("hoof"), .003) if not BIRD else np.zeros(len(v), F)
eyed = near("lid")
bone = soft_(near("antler", "horn", "tusk"), .004)
inner = soft_(near("ear_in"), .004)
calm = np.clip(headm + legm + bone, 0, 1)

# fur, wool and feathers as relief
along = np.where((legm > .5)[:, None], np.array([1, .12, 1], F), np.array([1, .8, .14], F))
st = v / S * along
strand = ridged(st, 46.0, 3)
tuft = ridged(st, 15.0, 3, offset=2.0)
if WOOL:
    wv = v / S * np.array([1, .42, 1], F)
    curl = ridged(wv, 13.0, 4, offset=1.0)
    m.push((1 - calm) * S * (.026 * (curl - .55) + .014 * (ridged(wv, 34.0, 2) - .5) + .012 * low))
elif BIRD:
    m.push((1 - calm) * S * .0030 * (tuft - .5))
else:
    shag = {"stag": 1.3, "boar": 2.0, "fox": 1.5, "piglet": .9}.get(NAME, .8)
    m.push((1 - calm * .85) * S * shag * (.0062 * (tuft - .5) + .0040 * (strand - .5)) + .004 * S * low * (1 - calm))
if NAME == "ram":
    hd = fld.prims["horn"][0]
    q = v.copy()
    q[:, 0] = np.abs(q[:, 0])
    _, t = hd.param(q)
    m.push(soft_(near("horn"), .004) * .0042 * np.sin(t * 150) * (1 - t * .6))
if NAME == "stag":
    m.push(soft_(near("antler"), .004) * .0022 * (ridged(v * np.array([1, .35, 1], F), 30.0, 3) - .5))
v, n = m.v, m.normals()
cavity = np.clip(.5 + m.cavity(5) * 120 / S, 0, 1)

# ------------------------------------------------------------------ coat: painted per vertex, refined by noise in the nodes
Z, Y, X = v[:, 2], v[:, 1], np.abs(v[:, 0])
col = np.zeros((len(v), 3), F)


def paint(c, k):
    global col
    k = np.clip(np.asarray(k, F), 0, 1)[:, None]
    col = col * (1 - k) + np.array(c, F) * k


wob = .5 * low + .35 * mid
rough = np.full(len(v), .82, F)
if DEER:
    stag = NAME == "stag"
    paint((.190, .098, .046) if not stag else (.150, .080, .042), np.ones(len(v)))
    paint((.110, .058, .030), smooth(.55, .95, n[:, 1] + .3 * wob) * (Y > .8) * (1 - headm))                   # dark line of the back
    paint((.370, .270, .175), smooth(-.25, -.85, n[:, 1] + .35 * wob) * (1 - legm * .6))                          # pale belly
    paint((.112, .070, .043), legm * smooth(.62, .35, Y + .06 * wob) * .85)
    if not stag:                                                                                                  # dappled hinds
        idx = m.scatter(np.full(len(v), .085, F), (np.abs(n[:, 1]) < .93) & (Y > .84) & (Z > -.42) & (Z < .52) & (legm < .2) & (n[:, 1] > .05), seed=11)
        from mathutils.kdtree import KDTree
        kd = KDTree(len(idx))
        for i, k in enumerate(idx):
            kd.insert(v[k].tolist(), i)
        kd.balance()
        d = np.array([kd.find(p)[2] for p in v.tolist()], F)
        paint((.520, .400, .270), smooth(.0225, .0125, d + .006 * mid) * .62)
    rump = np.sqrt((X * 1.1)**2 + ((Y - .90) * .9)**2) + np.abs(np.minimum(Z - .60, 0)) * 1.6
    paint((.075, .045, .028), .7 * smooth(.200, .160, rump + .05 * wob) * (Z > .45))
    paint((.560, .460, .320), smooth(.165, .120, rump + .05 * wob) * (Z > .45))
    paint((.150, .085, .045), soft_(near("tail"), .008) * smooth(.92, .97, Y) * .8)
    if stag:
        paint((.082, .050, .032), soft_(near("mane"), .03) * .85 + .5 * soft_(near("neck"), .02) * (1 - headm))
    paint((.165, .100, .058), headm * .8)
    paint((.075, .050, .034), headm * smooth(1.36, 1.43, Y) * smooth(-.85, -.99, Z) * .7)
    paint((.430, .340, .240), headm * smooth(-.35, -.8, n[:, 1]) * .8)
    paint((.40, .31, .22), soft_(np.abs(eyed - .010), .012) * .35 * headm)
    paint((.340, .255, .180), inner * .9)
    paint((.012, .010, .009), smooth(-1.118, -1.132, Z) * smooth(1.280, 1.296, Y))
    paint((.420, .350, .260), headm * smooth(-1.060, -1.085, Z) * smooth(-1.118, -1.100, Z) * .55)                              # nose
    paint((.300, .225, .150), bone * .95)
    paint((.095, .060, .036), bone * smooth(1.85, 1.50, Y + .1 * wob) * .8)
    paint((.520, .430, .320), bone * smooth(2.20, 2.34, Y))
elif WOOL:
    paint((.560, .490, .385), np.ones(len(v)))
    paint((.360, .285, .200), smooth(.52, .34, Y + .08 * wob) * .6)
    paint((.330, .260, .180), cavity * .55 * (1 - calm))
    dark = np.clip(headm * smooth(.985, .935, Y + .02 * wob) + legm + soft_(near("ear"), .01), 0, 1)
    paint((.030, .026, .024), dark)
    paint((.085, .070, .062), inner * .8)
    paint((.015, .012, .012), smooth(-.862, -.874, Z))
    paint((.265, .200, .130), bone)
    paint((.120, .085, .055), bone * cavity * .9)
elif FOX:
    paint((.430, .142, .034), np.ones(len(v)))
    paint((.240, .080, .026), smooth(.5, .95, n[:, 1] + .4 * wob) * (1 - headm * .6) * .75)
    paint((.300, .200, .140), smooth(.25, .30, Z) * .25)
    white = smooth(-.10, -.55, n[:, 1] + .2 * wob) * (1 - legm) * (Z < .24)
    paint((.640, .580, .500), white)
    paint((.660, .610, .540), headm * smooth(.474, .462, Y + (Z + .52) * .10 + .004 * mid))
    paint((.660, .600, .520), soft_(near("neck"), .02) * smooth(-.30, -.36, Z) * smooth(.44, .41, Y) * (1 - headm))
    t_ = soft_(near("tail"), .02)
    paint((.180, .070, .030), t_ * smooth(.45, .66, Z + .05 * wob) * .8)
    paint((.700, .650, .570), t_ * smooth(.700, .735, Z + .03 * wob))
    paint((.020, .015, .013), legm * smooth(.20, .13, Y + .02 * wob))
    paint((.022, .016, .014), soft_(near("ear"), .004) * smooth(.565, .590, Y) * (1 - inner))
    paint((.560, .470, .380), inner * .85)
    paint((.012, .010, .010), smooth(-.588, -.595, Z))
elif NAME == "boar":
    paint((.066, .050, .037), np.ones(len(v)))
    paint((.150, .118, .086), smooth(.50, .75, ridged(st, 30.0, 3, offset=5.0)) * .55 * (1 - legm))               # grizzled bristles
    paint((.125, .092, .062), smooth(-.2, -.8, n[:, 1]) * .5)
    paint((.026, .020, .017), np.clip(legm * smooth(.40, .20, Y) + soft_(near("bristle"), .012) + soft_(near("ear"), .008), 0, 1) * .9)
    paint((.185, .150, .115), headm * smooth(-.82, -.92, Z) * smooth(-1.01, -.94, Z) * .55)
    paint((.110, .075, .065), smooth(-1.032, -1.046, Z))
    paint((.600, .520, .390), soft_(near("tusk"), .003))
elif NAME == "piglet":
    paint((.255, .150, .070), np.ones(len(v)))
    q = np.array([np.interp(Z, [r[0] for r in trunk][::-1], [r[k] for r in trunk][::-1]) for k in range(1, 5)])
    ang = np.arctan2(X, Y - q[0] + .02)
    band = (1 - legm) * smooth(-.235, -.200, Z) * smooth(.225, .200, Z) * (ang < 1.95)
    s_ = np.sin((ang + .10 * mid) * 9.6 + 1.6)
    paint((.085, .048, .024), band * smooth(-.15, -.75, s_) * .92)
    paint((.560, .430, .260), band * smooth(.25, .80, s_))
    paint((.420, .320, .210), smooth(-.4, -.9, n[:, 1]) * .8 * (1 - legm))
    paint((.110, .068, .036), legm * smooth(.11, .05, Y) * .7)
    paint((.170, .100, .080), smooth(-.352, -.359, Z))
elif HERON:
    paint((.250, .285, .325), np.ones(len(v)))
    paint((.640, .640, .630), np.clip(soft_(near("neck"), .01) + headm, 0, 1) * (1 - .0 * Z))
    paint((.420, .440, .465), soft_(near("trunk"), .02) * smooth(-.2, -.7, n[:, 1]))
    wing_ = soft_(near("wing"), .012)
    paint((.030, .034, .042), wing_ * smooth(.20, .30, Z + .02 * wob))
    paint((.030, .034, .042), soft_(np.abs(near("wing") - .0), .004) * smooth(.0, .5, -n[:, 1]) * .6)
    front_ = soft_(near("neck"), .012) * smooth(-.35, -.75, n[:, 2]) * (.5 + .5 * np.sin(Y * 210)) * (1 - headm)
    paint((.040, .040, .046), front_ * .85)
    ey = np.array(eye, F)
    paint((.018, .020, .026), np.clip(soft_(near("plume"), .004) + headm * smooth(ey[1] + .001, ey[1] + .010, Y) * smooth(.006, .012, X) * smooth(ey[2] - .020, ey[2] - .002, Z), 0, 1))
    bill = smooth(ey[2] - .022, ey[2] - .034, Z) * headm
    paint((.470, .340, .120), bill)
    paint((.150, .115, .060), bill * smooth(.0, .7, n[:, 1]) * .7)
    paint((.200, .170, .105), legm)
    rough -= .30 * bill + .15 * legm
else:
    paint((.700, .705, .700), np.ones(len(v)))
    wing_ = soft_(near("wing"), .006) if not FLY else np.clip(soft_(near("trunk"), .01) * smooth(.35, .7, n[:, 1]) * smooth(-.115, -.090, Z) * smooth(.150, .125, Z), 0, 1)
    paint((.270, .310, .355), np.clip(wing_ + (0 if FLY else 1) * soft_(near("trunk"), .01) * smooth(.45, .8, n[:, 1]) * smooth(-.115, -.085, Z) * smooth(.17, .15, Z), 0, 1))
    if not FLY:
        paint((.020, .020, .023), wing_ * smooth(.165, .195, Z + .01 * wob))
        paint((.72, .72, .71), wing_ * smooth(.02, .0, np.abs(Z - .150)) * .0)
    ey = np.array(eye, F)
    bill = smooth(ey[2] - .0275, ey[2] - .0315, Z + .25 * np.abs(Y - ey[1] + .016)) * headm
    paint((.720, .430, .045), bill)
    paint((.620, .070, .030), bill * smooth(ey[2] - .070, ey[2] - .064, Z) * smooth(ey[2] - .056, ey[2] - .060, Z) * smooth(0, -.4, n[:, 1]))
    paint((.580, .330, .270), legm * (0 if FLY else 1))
    rough -= .30 * bill + .20 * legm
if not BIRD:
    paint((.022, .017, .014), hoofm * smooth(.040 * S, .026 * S, Y) if not FOX else hoofm * smooth(.010, .004, Y))
    slit = soft_(near("slit_mouth"), .0035)
    paint((.020, .014, .012), slit * headm * .75)
ball = np.min([np.linalg.norm(v - np.array(eye, F) * (k, 1, 1), axis=1) for k in (-1, 1)], 0)
eyem = smooth(er * 1.12, er * 1.04, ball)
paint((.040, .024, .012), smooth(er * 1.62, er * 1.25, ball) * .8)
paint({"fox": (.330, .150, .030), "heron": (.62, .45, .05), "gull": (.60, .52, .12)}.get(NAME.split("_")[0], (.030, .017, .009)), eyem)
eye_dir = unit(np.array(look, F))
fwd = np.max([np.einsum("ij,j->i", unit(v - np.array(eye, F) * (k, 1, 1)), eye_dir * (k, 1, 1)) for k in (-1, 1)], 0)
paint((.004, .003, .003), eyem * smooth(.72, .80, fwd) * (1 if BIRD or FOX else 0))
rough = np.clip(rough - .70 * eyem - .22 * hoofm - .20 * bone - .25 * np.clip(smooth(.03, .015, col.sum(1)) * headm, 0, 1), .08, 1)

hair = (1 - np.clip(bone + eyem + hoofm + (legm if BIRD else 0), 0, 1)) * (.35 if BIRD else 1)
m.a.update(cr=col[:, 0], cg=col[:, 1], cb=col[:, 2], cavity=cavity, legs=legm, rough=rough, eye=eyem, hair=hair)
hi = m.object("high")
N = Nodes("coat")
comb = N.new("ShaderNodeCombineColor")
for i, k in enumerate(("cr", "cg", "cb")):
    N.link(N.attr(k), comb.inputs[i])
c = comb.outputs[0]
q = S * (.55 if FOX or NAME == "piglet" else 1.0)
sb = N.noise(1.0, 3, .6, vector=N.place((.010 * q, .040 * q, .010 * q) if not WOOL else (.016, .020, .020), warp=.05 * S))        # Blender axes: x, -z, y
sl = N.noise(1.0, 3, .6, vector=N.place((.008 * q, .008 * q, .045 * q), warp=.03 * S))
hs = N.mixf(sb, sl, N.attr("legs"))
patch = N.noise(6.0 / S, 4)
f = N.mul(N.attr("hair"), 1.0)
c = N.mix(c, N.mix(c, (.34, .32, .30), 1.0, "MULTIPLY"), N.mul(N.step(hs, .56, .30), N.mul(f, .62)))
c = N.mix(c, N.mix(c, (1.55, 1.50, 1.42), 1.0, "MULTIPLY"), N.mul(N.step(hs, .52, .74), N.mul(f, .75)))
c = N.mix(c, N.mix(c, (.72, .70, .68), 1.0, "MULTIPLY"), N.mul(N.step(patch, .45, .65), .5 if not BIRD else .16))
c = N.mix(c, N.mix(c, (.42, .38, .34), 1.0, "MULTIPLY"), N.mul(N.step(N.attr("cavity"), .56, .92), .6))
hi.data.materials.append(N.finish(c, hs, N.attr("rough"), N.attr("eye"), bump=.0045 * S * (1.6 if WOOL else 1.0)))

ctr = np.array(((0), (lo[1] + hi_[1]) / 2 if not FLY else 0, (lo[2] + hi_[2]) / 2), F)
L_ = float(max(hi_[2] - lo[2], hi_[1] - lo[1]))
hc = np.array((0, eye[1] - .01 * S, eye[2] + .02 * S), F)
if PREVIEW:
    views = {"side": (ctr + np.array((-1.45, .12, -.05)) * L_, ctr, 45), "q": (ctr + np.array((-.95, .28, -1.05)) * L_, ctr, 45), "head": (hc + np.array((-.62, .12, -.60)) * S * (1 if not BIRD else .55), hc, 45),
             "back": (ctr + np.array((.85, .45, 1.1)) * L_, ctr, 45)}
    preview(NAME, args[-1], views, args[args.index("preview") + 1])

# ------------------------------------------------------------------ joints and weights (two bones per vertex)
ID = {"body": 0, "neck1": 1, "neck2": 2, "head": 3, "tail": 4}
for i, l in enumerate(("fr", "fl", "hr", "hl")):
    for j, s in enumerate(("up", "mid", "low")):
        ID[f"{l}_{s}"] = 5 + 3 * i + j
ID.update(wir=17, wor=18, wil=19, wol=20)
nk = [np.array(N3(r), F) for r in neck]
hdp = [np.array(N3(r), F) for r in head]
J1, J2, J3 = nk[0] * .75 + nk[1] * .25, nk[len(nk) // 2], hdp[0] * .8 + nk[-1] * .2
rig = Rig()
for k in ID:
    rig.add(k, (0, 0, 0))
if not BIRD:                                                                               # the neck turns low, between the shoulders
    J1 = nk[0] + (0, -neck[0][4] * .55, .045 * S)
seg = {"body": [((0, a[1], a[0]), (0, b[1], b[0]), a[2] * .95, b[2] * .95) for a, b in zip(trunk[:-1], trunk[1:])],
       "neck1": [(J1, J2, neck[0][2], neck[len(nk) // 2][2])], "neck2": [(J2, J3, neck[len(nk) // 2][2], neck[-1][2])], "head": [(hdp[0], hdp[-1], head[0][2], head[-1][2])]}
if len(nk) == 2:
    J2 = nk[0] * .4 + nk[1] * .6
    seg["neck1"], seg["neck2"] = [(J1, J2, neck[0][2], neck[1][2])], [(J2, J3, neck[1][2], neck[1][2])]
if NAME == "stag":
    seg["head"] += [((x, 1.5, -.80), (x * 7, 2.3, -.78), .10, .25) for x in (.05, -.05)]
if NAME == "ram":
    seg["head"] += [((x, .86, -.62), (x, .87, -.62), .12, .12) for x in (.13, -.13)]
for a, b, c_, w in ears:
    seg["head"] += [(np.array(a) * (k, 1, 1), np.array(c_) * (k, 1, 1), w, w * .5) for k in (-1, 1)]
if tail:
    seg["tail"] = [(tail[0][0], tail[0][-1], tail[1][0], tail[1][-1])]
pivots = np.zeros((24, 3), F)
pivots[0], pivots[1], pivots[2], pivots[3] = (0, trunk[len(trunk) // 2][1], 0), J1, J2, J3
pivots[4] = tail[0][0] if tail else (0, 0, 0)
for tag, J, R_ in LEGS:
    for s, k in (("r", 1), ("l", -1)):
        i = {"fr": 0, "fl": 1, "hr": 2, "hl": 3}[tag + s]
        Q = [np.array(p, F) * (k, 1, 1) for p in J]
        for j in range(4):
            pivots[5 + 4 * i + j] = Q[j] if j < 3 else Q[3] * (1, 0, 1)
        seg[f"{tag}{s}_up"] = [(Q[0] * .6 + Q[1] * .4, Q[1], R_[0] * .62, R_[1] * .8)]
        seg[f"{tag}{s}_mid"] = [(Q[1] * .85 + Q[2] * .15, Q[2], R_[1] * .75, R_[2])]
        seg[f"{tag}{s}_low"] = [(Q[2] * .9 + Q[3] * .1, Q[3], R_[3], R_[3] * 1.4)]


def label(c):
    s = (c[:, 0] > 0).astype(int)
    ny = np.array([np.interp(c[:, 2], [r[0] for r in trunk][::-1], [r[1] for r in trunk][::-1])])[0]
    out = s + 2 * (c[:, 1] > ny + .03 * S)
    ax = np.abs(c[:, 0])
    nm = lambda *names: np.min([fld.near(k, c) for k in names if k in fld.prims] + [np.full(len(c), BIG, F)], 0)
    nd, hd_ = nm("neck"), nm("head", "ear")
    out[(nd < .012 * S) & (nd < nm("trunk"))] = (4 + s)[(nd < .012 * S) & (nd < nm("trunk"))]
    h_ = (hd_ < .012 * S) & (hd_ < nd + .006 * S)
    out[h_] = (6 + s)[h_]
    if ears:
        e_ = nm("ear", "ear_in") < .004 * S
        e_ &= np.linalg.norm(c - np.array(ears[0][0]) * np.stack([np.sign(c[:, 0]), np.ones(len(c)), np.ones(len(c))], 1), axis=1) > .020 * S
        out[e_] = (8 + s + 2 * (nm("ear_in") < .002 * S))[e_]
    for t, (tag, J, R_) in enumerate(LEGS):
        l_ = (nm("leg", "hoof") < .010 * S) & (c[:, 1] < J[1][1]) & ((c[:, 2] < 0) == (tag == "f") if len(LEGS) > 1 else True)
        out[l_] = (12 + 4 * t + 2 * s + (ax < np.interp(c[:, 1], [J[3][1], J[2][1], J[1][1]], [J[3][0], J[2][0], J[1][0]])))[l_]
    b_ = nm("antler", "horn", "tusk", "plume", "tail", "fan") < .006 * S
    out[b_] = (20 + s)[b_]
    if WOOL or BIRD:
        return out
    return out


scale_ = lambda c: 1.0 + .75 * (np.linalg.norm(c * (.6, 1, 1) - hc, axis=1) < .20 * S)
det = np.clip(np.maximum.reduce([headm * .75, legm * .55, bone * (.62 if DEER else .30), eyem, soft_(near("ear"), .01) * .8]) + .15, 0, 1)
ob, lm, src = low_mesh(m, "body", TRIS, det)
chart(ob, label, scale_, 3)
pack([ob], .006)
bake([(hi, ob, N)], "fauna_" + NAME, 1024 if not GULL else 512, extrude=.030 * S, ray=.075 * S, ao_dist=.35 * S)
wx = .018 * S


def sides(name, p):
    if name[:2] in ("fr", "hr"):
        return smooth(-wx, wx, p[:, 0])
    if name[:2] in ("fl", "hl"):
        return smooth(wx, -wx, p[:, 0])
    return None


W = soft_weights(lm, rig.weights(lm.v, seg, .022 * S, sides), 3)

# ------------------------------------------------------------------ corners, wings of the flying birds, export
me = ob.data
tri = faces_of(ob)
nv = np.empty(len(me.vertices) * 3, F)
me.vertices.foreach_get("normal", nv)
nv = nv.reshape(-1, 3)
nv = np.stack([nv[:, 0], nv[:, 2], -nv[:, 1]], 1)
uv = np.empty(len(me.loops) * 2, F)
me.uv_layers.active.data.foreach_get("uv", uv)
uv = uv.reshape(-1, 2)
key = np.concatenate([tri.reshape(-1, 1).astype(np.float64), np.round(uv, 5)], 1)
_, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
own = tri.reshape(-1)[first]
pos, nor, uvs = lm.v[own], nv[own], uv[first]
two = np.argsort(-W, 1)[:, :2]
ww = np.take_along_axis(W, two, 1)
ww /= ww.sum(1, keepdims=True)
sk = np.concatenate([two.astype(F), ww.astype(F)], 1)[own]
vc = np.zeros((len(pos), 4), F)
if GULL:                                                                                  # where the terns wear black
    ey = np.array(eye, F)
    vc[:, 0] = (headm * smooth(ey[1] - .004, ey[1] + .004, Y) * smooth(ey[2] - .024, ey[2] - .016, Z))[src][own]
idx = inv.reshape(-1, 3)[:, [0, 2, 1]]                                                    # clockwise fronts

if FLY:
    span = .86 if HERON else .62
    rw = np.random.default_rng(3)
    ns, nc = 26, 5
    root = np.array((.045, .030, -.075)) if HERON else np.array((.034, .024, -.060))
    for side in (1, -1):
        base = len(pos)
        gp, gn, gs, gc = [], [], [], []
        for i in range(ns + 1):
            s = i / ns
            if HERON:
                chord = np.interp(s, [0, .25, .5, .75, .92, 1], [.27, .30, .28, .25, .17, .05])
                lead = np.interp(s, [0, .22, .45, .75, 1], [0, -.055, -.070, -.010, .120])
            else:
                chord = np.interp(s, [0, .25, .5, .75, .92, 1], [.155, .165, .135, .095, .050, .010])
                lead = np.interp(s, [0, .20, .42, .75, 1], [0, -.045, -.062, .020, .140])
            finger = .5 + .5 * math.cos(s * ns * math.pi)                                   # notches between the feathers
            notch = (.10 if HERON else .055) * np.interp(s, [0, .35, .7, 1], [.10, .16, .55, .9]) * finger
            for j in range(nc + 1):
                t = j / nc
                z = root[2] + lead + chord * t * (1 - notch * smooth(.55, 1.0, t) * 1.9)
                y = root[1] + .06 * chord / .27 * math.sin(math.pi * min(t * 1.15, 1)) * (1 - .5 * s) + .02 * s * (1 if HERON else .6)
                gp.append((side * (root[0] + span * s), y, z))
                gn.append((side * -.10, 1, -.25 + .5 * t))
                o = float(smooth(.36, .50, s))
                r_ = float(smooth(.0, .06, s))
                gs.append((18 if side > 0 else 20, 17 if side > 0 else 19, o, 1 - o) if s > .07 else (17 if side > 0 else 19, 0, r_, 1 - r_))
                shade = 1 - .16 * ((i % 2) == 0) * (t > .4) - .10 * (j == 2)
                if HERON:
                    k = float(np.clip(smooth(.42, .58, t + .18 * s) + smooth(.62, .78, s), 0, 1))
                    cc = np.array((.270, .305, .345)) * (1 - k) + np.array((.040, .046, .056)) * k
                else:
                    k = float(smooth(.80, .88, s + .05 * (t - .5)))
                    tr = float(smooth(.80, .95, t)) * (1 - k)
                    cc = np.array((.270, .310, .355)) * (1 - k) + np.array((.020, .021, .024)) * k
                    cc = cc * (1 - tr) + np.array((.70, .70, .70)) * tr
                gc.append((*(cc * shade), 1))
        a = np.arange(ns)[:, None] * (nc + 1) + np.arange(nc)[None]
        a = a.reshape(-1)
        q = np.stack([a, a + 1, a + nc + 2, a, a + nc + 2, a + nc + 1], 1).reshape(-1, 3)
        if side < 0:
            q = q[:, ::-1]
        pos = np.concatenate([pos, np.array(gp, F)])
        nor = np.concatenate([nor, unit(np.array(gn, F))])
        uvs = np.concatenate([uvs, np.stack([np.linspace(0, .01, len(gp)), np.linspace(0, .013, len(gp))], 1).astype(F)])
        sk = np.concatenate([sk, np.array(gs, F)])
        vc = np.concatenate([vc, np.array(gc, F)])
        idx = np.concatenate([idx, q + base])
        pivots[20 if side > 0 else 22] = root * (side, 1, 1)
        pivots[21 if side > 0 else 23] = (side * (root[0] + span * .42), root[1] + .01, root[2])


def turn(p, c, a):
    """Rotation in the (z, y) plane, the one of the shader."""
    z, y = p[2] - c[2], p[1] - c[1]
    return np.array((p[0], c[1] + z * math.sin(a) + y * math.cos(a), c[2] + z * math.cos(a) - y * math.sin(a)))


# angles of the neck that bring the mouth to the grass
graze, bow = (0.0, 0.0, 0.0), 0.0
if not FLY:
    best = 1e9
    M = np.array(mouth, F)
    goal = .035 * S if not BIRD else (.20 if HERON else .012)
    for b_ in (np.linspace(0, .08, 3) if not BIRD else np.linspace(.1, .7, 7)):
        for a1 in np.linspace(0, 1.9, 20):
            for a2 in np.linspace(-.3, 1.3, 17):
                for a3 in np.linspace(-1.1, .8, 14):
                    p = turn(turn(turn(turn(M, J3, a3), J2, a2), J1, a1), pivots[0], b_)
                    s_ = a1 + a2 + a3 + b_
                    e_ = abs(p[1] - goal) * (14 if p[1] > goal else 24) / S + .15 * (a1 - 1.6 * a2)**2 + .30 * (s_ - (.95 if not BIRD else 1.15))**2 + .12 * a3 * a3 + .4 * b_ * b_
                    if e_ < best:
                        best, graze, bow, low_ = e_, (float(a1), float(a2), float(a3)), float(b_), float(p[1])
    log("tête au sol", np.round(graze, 2), "buste", round(bow, 2), "bouche à", round(low_, 3), "m")
legL = float(np.linalg.norm(np.array(hind[0]) - np.array(hind[3]))) if LEGS else 0.0
info = {"name": NAME, "count": len(pos), "tris": len(idx), "pivots": pivots, "graze": graze, "bow": bow, "leg": legL, "size": SIZE, "height": float(pos[:, 1].max()), "length": float(np.ptp(pos[:, 2])), "mouth": mouth,
        "belly": float(min(r[1] - r[4] for r in trunk)), "biped": BIRD, "fly": FLY}
out = GAME / "models" / "beasts"
raw = b"".join(np.ascontiguousarray(x, "<f4").tobytes() for x in (pos, nor, np.stack([uvs[:, 0], 1 - uvs[:, 1]], 1), sk, vc)) + np.ascontiguousarray(idx, "<i4").tobytes()
(out / f"fauna_{NAME}.bin").write_bytes(raw)
(out / f"fauna_{NAME}.json").write_text(json.dumps(info, separators=(",", ":"), default=lambda x: np.round(np.asarray(x, float), 4).tolist()), encoding="utf-8")
log("export", NAME, len(pos), "sommets", len(idx), "triangles", "%.2f Mo" % (len(raw) / 1e6))
