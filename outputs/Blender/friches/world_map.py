"""Draws the great map of Les Friches: relief with erosion, river, coast, roads and regions.

    python outputs/Blender/friches/world_map.py [--preview out.png] [--out folder with city_height.bin]      (numpy, scipy, Pillow)

Everything derives from the plan below. x points east, z south, metres; the city keeps the
place and the relief it always had. Writes, in outputs/VesperGodot/friches/atlas/:
    height.bin   (2N+1)^2 float32 metres on a 1 m grid, rows along z, zlib
    regions.png  R town      G forest    B marsh     A coast        (weights, 2 m per pixel)
    regions2.png R highland  G rust      B village   A meadow
    ways.png     R road (old asphalt)  G trail (trodden earth)  B near a road or trail  A rock
    plan.json    regions, places, outposts, roads, trails, river, bridges, lookouts
    map.jpg      the same land drawn for the menus, 2 m per pixel
"""
import json, sys, zlib

sys.stdout.reconfigure(encoding="utf-8")
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.interpolate import splev, splprep

HERE = Path(__file__).resolve()
OUT = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else HERE.parents[2] / "VesperGodot" / "friches" / "atlas"
HALF = 1024
WATER = -1.6
STEP = 2                       # work at 2 m, refine to 1 m at the end
N = 2 * HALF // STEP + 1
axis = np.linspace(-HALF, HALF, N, dtype=np.float32)
X, Z = np.meshgrid(axis, axis)
rng = np.random.default_rng(41)

# ------------------------------------------------------------------ the plan
REGIONS = [
    # key, name, centre, reach (m), weight channel
    dict(key="halles", name="Les Halles", at=(0, 0), reach=250, sub="la ville engloutie"),
    dict(key="refuge", name="Le Refuge", at=(30, 420), reach=120, sub="le village des quais"),
    dict(key="serres", name="Les Serres", at=(-560, 560), reach=330, sub="les jardins noyés"),
    dict(key="azur", name="Port Azur", at=(640, 560), reach=330, sub="le port échoué"),
    dict(key="beffroi", name="Le Beffroi", at=(-40, -640), reach=330, sub="les hautes landes"),
    dict(key="berceau", name="Le Berceau", at=(-660, -120), reach=340, sub="la forêt mère"),
    dict(key="fonderies", name="Les Fonderies", at=(620, -420), reach=310, sub="la vallée de rouille"),
]
# River: gorge in the north, basin of the city, canal of the village, estuary of the harbour.
RIVER = [(-150, -1024), (-120, -860), (-20, -760), (70, -640), (60, -500), (120, -390), (185, -280), (196, -160), (184, -60),
         (172, 0), (184, 80), (190, 170), (150, 262), (72, 322), (30, 356), (30, 490), (60, 560), (170, 640), (320, 700), (470, 750), (620, 830), (800, 900)]
ROADS = [       # old roads, still paved in places
    [(0, 135), (-8, 200), (10, 270), (-20, 340), (-22, 400)],
    [(-22, 400), (-90, 470), (-220, 500), (-370, 490), (-480, 540)],
    [(82, 430), (170, 500), (300, 560), (430, 560), (560, 560)],
    [(-20, -135), (-40, -220), (-10, -320), (-110, -400), (-150, -500), (-90, -590), (-40, -640)],
    [(135, 20), (190, 22), (260, -40), (340, -170), (430, -290), (540, -390)],
    [(-135, -20), (-240, 10), (-350, -30), (-470, -70), (-590, -110)],
    [(560, 560), (600, 400), (560, 200), (600, 20), (560, -160), (560, -330)],
    [(-480, 540), (-600, 420), (-560, 250), (-620, 100), (-600, -60)],
]
TRAILS = [
    [(-40, -640), (-220, -680), (-400, -600), (-560, -420), (-640, -260), (-620, -130)],
    [(-40, -640), (140, -720), (330, -690), (480, -560), (560, -440)],
    [(-22, 440), (-60, 560), (-160, 680), (-330, 760), (-500, 700), (-560, 600)],
    [(-590, -110), (-740, -60), (-820, 80), (-760, 230)],
    [(600, 20), (740, -40), (800, -180), (720, -330)],
    [(560, 560), (700, 460), (800, 330), (760, 180), (600, 20)],
    [(0, 270), (-130, 260), (-260, 190), (-350, -30)],
    [(-660, -220), (-800, -340), (-760, -520)],
    [(300, 560), (330, 400), (400, 260), (560, 200)],
]
# Paths trodden later, towards the places of everyday life and towards the great fallen bell.
PATHS = [
    [(-52, 580), (-10, 640), (50, 700), (70, 738)],
    [(-165, 685), (-205, 750), (-208, 790)],
    [(-262, 192), (-300, 225), (-322, 248)],
    [(-492, -500), (-455, -465), (-436, -442)],
    [(560, 200), (535, 180), (518, 166)],
    [(362, 330), (385, 345), (400, 352)],
]
# Flat ground prepared for buildings: at, radius, height above the sea (None keeps the relief)
PLACES = [
    dict(key="refuge", name="Le Refuge", region="refuge", at=(30, 420), flat=92, y=0.6, kind="village"),
    dict(key="porte", name="Avant-poste de la Porte Sud", region="halles", at=(0, 128), flat=0, y=None, kind="outpost"),
    dict(key="orangerie", name="La Grande Serre", region="serres", at=(-560, 560), flat=46, y=0.4, kind="landmark"),
    dict(key="pontons", name="Les Pontons", region="serres", at=(-480, 540), flat=18, y=0.7, kind="outpost"),
    dict(key="noria", name="La Noria", region="serres", at=(-700, 660), flat=24, y=0.2, kind="site"),
    dict(key="verger", name="Le Verger clos", region="serres", at=(-420, 700), flat=30, y=2.6, kind="site"),
    dict(key="tunnels", name="Les Tunnels de verre", region="serres", at=(-660, 440), flat=38, y=0.5, kind="arena"),
    dict(key="cargo", name="L'Échouée", region="azur", at=(770, 650), flat=0, y=None, kind="landmark"),
    dict(key="quai", name="Le Quai des Grues", region="azur", at=(560, 560), flat=52, y=1.6, kind="outpost"),
    dict(key="phare", name="Le Phare", region="azur", at=(852, 392), flat=16, y=21.0, kind="site"),
    dict(key="criee", name="La Criée", region="azur", at=(640, 480), flat=34, y=2.2, kind="site"),
    dict(key="greve", name="La Grève", region="azur", at=(650, 640), flat=40, y=0.5, kind="arena"),
    dict(key="beffroi", name="Le Beffroi", region="beffroi", at=(-40, -640), flat=40, y=74.0, kind="landmark"),
    dict(key="bergerie", name="La Bergerie", region="beffroi", at=(-150, -500), flat=20, y=52.0, kind="outpost"),
    dict(key="barrage", name="Le Barrage", region="beffroi", at=(-30, -770), flat=0, y=None, kind="site"),
    dict(key="coupole", name="La Coupole", region="beffroi", at=(250, -760), flat=26, y=96.0, kind="site"),
    dict(key="lande", name="La Lande aux vents", region="beffroi", at=(-300, -650), flat=48, y=66.0, kind="arena"),
    dict(key="mere", name="L'Arbre-mère", region="berceau", at=(-690, -150), flat=36, y=12.0, kind="landmark"),
    dict(key="cabanes", name="Les Cabanes", region="berceau", at=(-590, -110), flat=16, y=11.0, kind="outpost"),
    dict(key="autoroute", name="L'Autoroute avalée", region="berceau", at=(-500, 90), flat=0, y=None, kind="site"),
    dict(key="chapelle", name="La Chapelle verte", region="berceau", at=(-820, 80), flat=20, y=18.0, kind="site"),
    dict(key="clairiere", name="La Clairière", region="berceau", at=(-740, -330), flat=44, y=20.0, kind="arena"),
    dict(key="fonderie", name="Le Haut Fourneau", region="fonderies", at=(620, -420), flat=62, y=20.0, kind="landmark"),
    dict(key="triage", name="Le Triage", region="fonderies", at=(540, -330), flat=40, y=17.0, kind="outpost"),
    dict(key="gazometre", name="Le Gazomètre", region="fonderies", at=(740, -300), flat=32, y=22.0, kind="arena"),
    dict(key="carriere", name="La Carrière", region="fonderies", at=(720, -560), flat=46, y=2.0, kind="site"),
    dict(key="cloche", name="La Grande Cloche", region="", at=(70, 805), flat=66, y=3.6, kind="landmark"),
    dict(key="roue", name="La Fête foraine", region="", at=(-210, 830), flat=40, y=4.4, kind="site"),
    dict(key="velodrome", name="Le Vélodrome", region="", at=(-330, 290), flat=44, y=9.0, kind="arena"),
    dict(key="ecole", name="L'École du talus", region="", at=(-235, 70), flat=24, y=4.6, kind="site"),
    dict(key="relais", name="Le Relais du carrefour", region="", at=(640, 60), flat=20, y=3.8, kind="site"),
    dict(key="bassins", name="Les Bassins bleus", region="", at=(500, 150), flat=24, y=5.0, kind="site"),
    dict(key="theatre", name="Le Théâtre de verdure", region="", at=(420, 370), flat=30, y=3.9, kind="site"),
    dict(key="lilas", name="La Rue des Lilas", region="", at=(235, 480), flat=20, y=2.4, kind="site"),
    dict(key="terminus", name="Le Terminus", region="", at=(-250, 450), flat=16, y=5.0, kind="site"),
    dict(key="halte", name="La Halte", region="", at=(330, -60), flat=22, y=9.4, kind="site"),
    dict(key="roulottes", name="Les Roulottes", region="", at=(770, 200), flat=18, y=5.8, kind="site"),
    dict(key="bains", name="Les Bains du col", region="", at=(-430, -420), flat=24, y=21.5, kind="site"),
]
VISTAS = [("Belvédère du Refuge", 120, 330), ("La Dent", -330, -480), ("Le Balcon des landes", 60, -560), ("Haut des carrières", 800, -500),
          ("Falaise blanche", 900, 250), ("Le Dos de la forêt", -520, -330), ("Butte des Serres", -330, 640), ("Pointe du môle", 700, 560)]


# ------------------------------------------------------------------ helpers
def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(scale, octaves=5, gain=0.5, seed=0, ridged=False):
    """Fractal noise built from smoothed random grids, about -1..1."""
    g = np.random.default_rng(1000 + seed)
    out = np.zeros((N, N), np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        cell = scale / 2 ** o
        n = int(2 * HALF / cell) + 5
        grid = g.uniform(-1, 1, (n, n)).astype(np.float32)
        u = (X + HALF) / cell + 1.5
        v = (Z + HALF) / cell + 1.5
        layer = nd.map_coordinates(grid, [v, u], order=3, mode="nearest") * 1.5
        if ridged:
            layer = 1 - 2 * np.abs(layer)
        out += layer * amp
        total += amp
        amp *= gain
    return np.clip(out / total * 1.35, -1.2, 1.2)


def curve(points, gap=3.0):
    p = np.array(points, float)
    p = p[np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 0.5]]
    tck, _ = splprep(p.T, s=0, k=min(3, len(p) - 1))
    u = np.linspace(0, 1, 4000)
    q = np.array(splev(u, tck)).T
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    s = np.arange(0, d[-1], gap)
    return np.c_[np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])]


def cells(line):
    c = np.round((line + HALF) / STEP).astype(int)
    ok = (c >= 0).all(1) & (c < N).all(1)
    return c[ok], ok


def distance(line):
    """Distance in metres to a curve, and the index of its nearest point."""
    seed = np.ones((N, N), bool)
    tag = np.zeros((N, N), int)
    c, ok = cells(line)
    seed[c[:, 1], c[:, 0]] = False
    tag[c[:, 1], c[:, 0]] = np.nonzero(ok)[0]
    d, (iz, ix) = nd.distance_transform_edt(seed, return_indices=True)
    return (d * STEP).astype(np.float32), tag[iz, ix]


def erode(h, hold, step, rounds, seed=7):
    """Pipe-model hydraulic erosion on a grid of `step` metres. hold: 0 free .. 1 frozen."""
    g = np.random.default_rng(seed)
    m = h.shape[0]
    row, col = np.arange(m)[:, None], np.arange(m)[None, :]
    w = np.zeros_like(h); s = np.zeros_like(h)
    f = np.zeros((4,) + h.shape, np.float32)
    free = 1 - hold
    for k in range(rounds):
        if k < rounds * 0.8:
            w += 0.010 * (0.5 + g.random(h.shape, dtype=np.float32))
        t = np.pad(h + w, 1, mode="edge")
        c = t[1:-1, 1:-1]
        flow = np.stack([c - t[1:-1, :-2], c - t[1:-1, 2:], c - t[:-2, 1:-1], c - t[2:, 1:-1]])
        f = np.maximum(0, f * 0.96 + 0.16 * flow)
        f *= np.minimum(1, w / np.maximum(f.sum(0), 1e-6))
        q = np.pad(f, ((0, 0), (1, 1), (1, 1)))
        inflow = q[1][1:-1, :-2] + q[0][1:-1, 2:] + q[3][:-2, 1:-1] + q[2][2:, 1:-1]
        moved = f.sum(0) + inflow
        vx = q[1][1:-1, :-2] - f[0] + f[1] - q[0][1:-1, 2:]
        vz = q[3][:-2, 1:-1] - f[2] + f[3] - q[2][2:, 1:-1]
        w = np.maximum(0, w + inflow - f.sum(0)) * 0.985
        gz, gx = np.gradient(h, step)
        slope = np.minimum(np.hypot(gx, gz), 1.2)
        cap = np.minimum(moved, 2.5) * (0.04 + slope) * 0.9
        give = np.clip(np.where(cap > s, 0.10 * (cap - s), 0.22 * (cap - s)), -0.05 * step, 0.03 * step) * free
        h = h - give; s = np.maximum(s + give, 0)
        size = np.maximum(np.hypot(vx, vz), 1e-5)
        s = nd.map_coordinates(s, [row - vz / size, col - vx / size], order=1, mode="nearest")
    return h


# ------------------------------------------------------------------ old valley (terrain.gd before the great map)
def city_weight():
    edge = np.maximum(np.abs(X), np.abs(Z))
    return 1 - smooth(130, 168, edge)


def main():
    warp_x, warp_z = noise(420, 4, seed=1) * 70, noise(420, 4, seed=2) * 70
    wx, wz = X + warp_x, Z + warp_z
    big, mid, fine = noise(700, 5, seed=3), noise(190, 5, seed=4), noise(38, 4, seed=5)
    ridge = noise(420, 6, 0.52, seed=6, ridged=True)

    def reach(key, soft=0.55):
        r = next(r for r in REGIONS if r["key"] == key)
        d = np.hypot(wx - r["at"][0], wz - r["at"][1]) / r["reach"]
        return 1 - smooth(1 - soft * 0.6, 1 + soft, d)

    zone = {r["key"]: reach(r["key"]) for r in REGIONS}
    zone["refuge"] = 1 - smooth(85, 190, np.hypot(X - 30, Z - 420))
    zone["halles"] = 1 - smooth(150, 330, np.maximum(np.abs(X + warp_x * 0.5), np.abs(Z + warp_z * 0.5)))

    # Rolling meadow everywhere, then every region shapes its own land.
    h = 7 + big * 9 + mid * 4.5 + fine * 0.5
    north = smooth(-180, -720, wz)
    h += north * 58 * (0.75 + 0.35 * big)
    heights = zone["beffroi"]
    h = h * (1 - heights) + heights * (62 + ridge * 26 + mid * 7 + fine * 0.7)
    h += smooth(-560, -1000, wz) * (30 + ridge * 44)
    h += smooth(-690, -1000, wx) * smooth(500, 100, Z) * (24 + ridge * 40)
    f = zone["berceau"]
    h = h * (1 - f * 0.7) + f * 0.7 * (14 + mid * 9 + big * 6 + fine * 0.8)
    r = zone["fonderies"]
    h = h * (1 - r * 0.8) + r * 0.8 * (20 + mid * 5 + ridge * 5)
    h += smooth(720, 960, wx) * smooth(180, -60, Z) * (26 + ridge * 38)
    m = zone["serres"]
    h = h * (1 - m) + m * (-1.75 + mid * 1.7 + noise(85, 4, seed=8) * 1.5 + fine * 0.25)
    v = zone["halles"]
    h = h * (1 - v) + v * (1.6 + mid * 1.6 + fine * 0.4)
    g = zone["refuge"]
    h = h * (1 - g) + g * (1.6 + mid * 1.2)

    # The sea: a bay in the south-east, cliffs north of it, a shingle beach in front of the harbour.
    coast = np.maximum((wx * 0.72 + wz * 0.70) - 865 + big * 60, wx - 885 + mid * 30)
    shore = zone["azur"]
    h = h * (1 - shore * 0.85) + shore * 0.85 * (3.2 + mid * 2.6 + fine * 0.3)
    cliff = smooth(520, 300, wz) * smooth(620, 800, wx)
    h += cliff * smooth(-150, -10, coast) * 20
    beach = np.where(coast < 0, h, -3.5 - 14 * smooth(0, 190, coast))
    width = 16 + 74 * smooth(380, 620, wz)
    h = h + (beach - h) * smooth(-width, width * 0.35, coast)
    south = smooth(900, 1010, Z + big * 30)
    h += south * smooth(300, 0, wx) * (20 + ridge * 22) * (1 - zone["serres"])

    # Erosion works everywhere but in the town, the village and the sea.
    hold = np.clip(np.maximum.reduce([city_weight() * 1.2, zone["refuge"], smooth(-20, 60, coast), m * 0.8]), 0, 1)
    # Wide valleys first on a coarse grid, then the small gullies; pits are filled at the end.
    h, hold = h.astype(np.float32), hold.astype(np.float32)
    m8 = (N - 1) // 4 + 1
    low, low_hold = h[::4, ::4], nd.uniform_filter(hold, 5)[::4, ::4]
    carved = erode(low.copy(), low_hold, 8.0, 520) - low
    grid = np.linspace(0, m8 - 1, N)
    h += nd.map_coordinates(nd.gaussian_filter(carved, 0.7), np.meshgrid(grid, grid, indexing="ij"), order=1).astype(np.float32)
    h = erode(h, hold, 2.0, 90, 8)
    rest = nd.gaussian_filter(h, 5)
    h = np.where((h < rest - 1.0) & (hold < 0.5), h * 0.25 + (rest - 1.0) * 0.75, h)
    h = h * 0.45 + nd.gaussian_filter(h, 1.2) * 0.55

    # River: a bed at the level of the sea, a gorge wherever the land is high.
    line = curve(RIVER)
    d, near = distance(line)
    along = near * 3.0
    city = city_weight()
    canal = np.exp(-((Z - 420) / 78) ** 4) * (np.abs(X - 30) < 160)
    broad = (13 + noise(160, 3, seed=9) * 5 + 26 * smooth(560, 760, Z) * smooth(100, 500, X)) * (1 - canal) + 7.5 * canal
    bed = -5.2 + 1.9 * canal - 1.0 * smooth(500, 800, X)
    high = np.maximum(h - WATER, 0)
    bank = 5 + np.minimum(high * 0.42, 34) * (0.7 + 0.45 * noise(90, 4, seed=10))
    bank = np.maximum(bank, 4) * (1 - canal) + 1.6 * canal
    cut = 1 - smooth(broad * 0.55, broad + bank, d + mid * 3 * (1 - canal))
    # The flooded basin of the city opens on the river by a short arm.
    arm = (1 - smooth(9, 24, np.abs(Z + 6) + mid * 4)) * smooth(112, 128, X) * (1 - smooth(176, 196, X))
    cut = np.maximum(cut * (1 - city), arm)
    h = h + (np.minimum(h, bed) - h) * cut

    # Prepared ground for the places, then the roads take the easy way through.
    for p in PLACES:
        if p["y"] is None:
            continue
        dist = np.hypot(X - p["at"][0], Z - p["at"][1])
        w = 1 - smooth(p["flat"] * 0.86, p["flat"] * 1.9 + 14, dist + fine * 4)
        wet = cut if p["key"] == "refuge" else 0
        h = h + (p["y"] + mid * 0.35 + fine * 0.12 - h) * w * (1 - np.clip(wet, 0, 1))
    road, trail, near_way = (np.zeros((N, N), np.float32) for _ in range(3))
    built_roads, built_trails = [], []
    for lines, half, soft, target, keep, dice in [(ROADS, 3.6, 13, road, built_roads, rng), (TRAILS, 1.2, 8, trail, built_trails, rng), (PATHS, 1.2, 8, trail, built_trails, np.random.default_rng(77))]:
        for pts in lines:
            c = curve(pts, 4.0)
            n = len(c)
            wob = np.interp(np.arange(n), np.linspace(0, n, max(4, n // 9)), dice.uniform(-1, 1, max(4, n // 9)))
            tangent = np.gradient(c, axis=0); tangent /= np.maximum(np.hypot(*tangent.T), 1e-6)[:, None]
            fade = np.minimum(np.arange(n), np.arange(n)[::-1]) / 12.0
            c = c + np.c_[-tangent[:, 1], tangent[:, 0]] * (wob * np.clip(fade, 0, 1) * (3 if half > 2 else 6))[:, None]
            dd, idx = distance(c)
            cc, ok = cells(c)
            prof = np.full(n, 1.0, np.float32)
            prof[ok] = h[cc[:, 1], cc[:, 0]]
            prof = np.maximum(nd.gaussian_filter1d(prof, 9 if half > 2 else 4, mode="nearest"), WATER + (2.2 if half > 2 else 0.5))
            w = (1 - smooth(half, half + soft, dd)) * (1 - city) * (1 - np.clip(cut * 1.6, 0, 1) * 0.98)
            level = nd.gaussian_filter(prof[idx], 2)
            h = h + (level - h) * w
            target[:] = np.maximum(target, 1 - smooth(half - 0.8, half + 0.9, dd + fine * 0.8))
            near_way[:] = np.maximum(near_way, 1 - smooth(half, 26, dd))
            keep.append([[round(float(a), 1), round(float(b), 1)] for a, b in c[::4]] + [[round(float(c[-1][0]), 1), round(float(c[-1][1]), 1)]])

    # The frame: high ground closes the west and the north, open sea the south-east.
    edge = np.maximum(np.abs(X), np.abs(Z)) + mid * 22 + big * 30
    land = 1 - smooth(-60, 40, coast)
    h += smooth(HALF - 120, HALF - 10, edge) * (34 + ridge * 16) * land * (1 - cut)

    # Refine to one metre: smooth interpolation plus the small grain that boots feel.
    n1 = 2 * HALF + 1
    fineaxis = np.linspace(0, N - 1, n1)
    gz, gx = np.meshgrid(fineaxis, fineaxis, indexing="ij")
    H = nd.map_coordinates(h.astype(np.float32), [gz, gx], order=3, mode="nearest").astype(np.float32)
    slope = np.hypot(*np.gradient(H))
    X1, Z1 = np.meshgrid(np.arange(n1) - HALF, np.arange(n1) - HALF)
    grain = nd.gaussian_filter(rng.normal(0, 1, (n1, n1)).astype(np.float32), 1.6) * 0.35 + nd.gaussian_filter(rng.normal(0, 1, (n1, n1)).astype(np.float32), 5) * 1.3
    H += grain * (0.12 + 0.9 * smooth(0.5, 1.4, slope))
    # The old valley, exactly as the city was built on it.
    old = OUT / "city_height.bin"
    if old.exists():
        a = np.frombuffer(zlib.decompress(old.read_bytes()), np.float32).reshape(361, 361)
        i = HALF - 180
        e = np.maximum(np.abs(X1), np.abs(Z1))[i:i + 361, i:i + 361]
        out = np.hypot(X1, Z1 - 128)[i:i + 361, i:i + 361]
        # The quarter opens on the river (east and north) and on the roads: its hills are gone.
        # (its eastern shore gives way to the arm of the river)
        k = np.maximum(1 - smooth(125, 141, e.astype(np.float32)), 1 - smooth(26, 52, out.astype(np.float32)))
        opened = ((1 - smooth(8, 22, np.abs(Z1 + 6))) * smooth(112, 126, X1))[i:i + 361, i:i + 361]
        k = k * (1 - opened)
        H[i:i + 361, i:i + 361] = a * k + H[i:i + 361, i:i + 361] * (1 - k)
    H = np.round(np.clip(H, -30, 240) * 128) / 128

    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "height.bin").write_bytes(zlib.compress(H.astype("<f4").tobytes(), 9))

    # Weights that tell ground, plants and sounds where they are.
    beachy = smooth(-90, -5, coast + mid * 14) * smooth(WATER + 9, WATER + 2.5, h) * smooth(150, 420, wz)
    w = dict(town=np.maximum(zone["halles"], 0), forest=zone["berceau"], marsh=m, coast=np.maximum(zone["azur"] * 0.8, beachy),
             highland=np.clip(np.maximum(zone["beffroi"], smooth(34, 58, h)), 0, 1), rust=zone["fonderies"], village=g)
    total = sum(w.values())
    w = {k2: v2 / np.maximum(total, 1) for k2, v2 in w.items()}
    w["meadow"] = np.clip(1 - sum(w.values()), 0, 1)
    size = HALF
    def plane(a):
        return np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((size, size), Image.BILINEAR))
    def save(name, *c):
        Image.fromarray(np.dstack([plane(a) for a in c]), "RGBA").save(OUT / name, optimize=True)
    save("regions.png", w["town"], w["forest"], w["marsh"], w["coast"])
    save("regions2.png", w["highland"], w["rust"], w["village"], w["meadow"])
    gz2, gx2 = np.gradient(h, STEP)
    rocky = smooth(0.62, 1.15, np.hypot(gx2, gz2) + fine * 0.12)
    save("ways.png", road * (1 - np.clip(cut * 2, 0, 1)), trail, near_way, rocky)

    # Where a road or a trail meets the river: a bridge to build.
    bridges = []
    for kind, lines in [("road", built_roads), ("trail", built_trails)]:
        for number, pts in enumerate(lines):
            q = curve(pts, 1.0)
            cz = np.clip(np.round((q[:, 1] + HALF)).astype(int), 0, n1 - 1)
            cx = np.clip(np.round((q[:, 0] + HALF)).astype(int), 0, n1 - 1)
            wet = np.r_[False, H[cz, cx] < WATER + 0.5, False]
            for a, b in zip(np.nonzero(~wet[:-1] & wet[1:])[0], np.nonzero(wet[:-1] & ~wet[1:])[0]):
                if b - a < 5:
                    continue
                a2, b2 = max(a - 6, 0), min(b + 6, len(q) - 1)
                bridges.append({"kind": kind, "line": number, "from": [round(float(v), 1) for v in q[a2]], "to": [round(float(v), 1) for v in q[b2]],
                                "y": [round(float(H[cz[a2], cx[a2]]), 2), round(float(H[cz[b2], cx[b2]]), 2)]})

    def ground(x, z):
        return round(float(H[int(np.clip(round(z + HALF), 0, n1 - 1)), int(np.clip(round(x + HALF), 0, n1 - 1))]), 2)
    plan = dict(half=HALF, water=WATER,
                regions=[dict(key=r["key"], name=r["name"], sub=r["sub"], at=list(r["at"]), reach=r["reach"]) for r in REGIONS],
                places=[dict(key=p["key"], name=p["name"], region=p["region"], kind=p["kind"], at=list(p["at"]), radius=p["flat"] or 30, y=ground(*p["at"])) for p in PLACES],
                roads=built_roads, trails=built_trails, river=[[round(float(a), 1), round(float(b), 1)] for a, b in line[::5]],
                bridges=bridges,
                vistas=[dict(name=n2, at=[a, b], y=ground(a, b)) for n2, a, b in VISTAS])
    (OUT / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("height %.1f .. %.1f m, %.1f MB" % (H.min(), H.max(), (OUT / "height.bin").stat().st_size / 1e6))
    walk = np.hypot(*np.gradient(H)) < 0.9
    print("walkable %.0f %%, under water %.0f %%" % (100 * (walk & (H > WATER)).mean(), 100 * (H < WATER).mean()))
    for b in bridges:
        print("  bridge", b)
    for p in plan["places"]:
        print("  %-28s %-10s y %6.1f" % (p["name"], p["kind"], p["y"]))
    chart(H, w, road * (1 - np.clip(cut * 2, 0, 1)), trail)
    if "--preview" in sys.argv:
        preview(H, w, road, trail, plan, sys.argv[sys.argv.index("--preview") + 1])


def chart(H, w, road, trail):
    """The hunters' map, drawn in ink and wash, for the menus of the game (map.jpg)."""
    h = nd.gaussian_filter(H, 1.5)[::2, ::2][:2 * HALF // STEP, :2 * HALF // STEP]
    m = h.shape[0]
    crop = lambda a: a[:m, :m]
    gz, gx = np.gradient(h, STEP)
    n = np.dstack([-gx * 1.6, np.ones_like(h), -gz * 1.6]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    sun = np.array([-0.62, 0.62, -0.48]); sun /= np.linalg.norm(sun)
    light = 0.62 + 0.46 * np.clip(n @ sun, 0, 1)
    tint = dict(town=(188, 176, 156), forest=(120, 138, 96), marsh=(150, 158, 118), coast=(212, 194, 150), highland=(176, 168, 132), rust=(186, 142, 104), village=(214, 184, 128), meadow=(166, 170, 120))
    img = sum(crop(w[k])[..., None] * np.array(c, float) for k, c in tint.items()) * light[..., None]
    grain = np.random.default_rng(3).normal(0, 1, (m, m))
    img += (nd.gaussian_filter(grain, 1.0) * 7 + nd.gaussian_filter(grain, 9) * 60)[..., None]
    lines = np.abs((h / 12.0) % 1.0 - 0.5) * 12.0 / np.maximum(np.hypot(gx, gz) * STEP, 0.05)
    ink = (1 - smooth(0.25, 0.9, np.abs(lines - 0))) * smooth(0.03, 0.12, np.hypot(gx, gz)) * 0.22 * (h > WATER)
    img = img * (1 - ink[..., None]) + np.array([74, 58, 40]) * ink[..., None]
    for a, c, k in [(road, (112, 88, 66), 0.75), (trail, (120, 90, 58), 0.7)]:
        img = img * (1 - crop(a)[..., None] * k) + np.array(c) * crop(a)[..., None] * k
    wet = h < WATER
    d = nd.distance_transform_edt(wet) * STEP
    sea = np.array([126, 158, 156]) * (1 - smooth(0, 120, d))[..., None] + np.array([82, 118, 126]) * smooth(0, 120, d)[..., None]
    ripple = (np.abs((d / 14.0) % 1.0 - 0.5) < 0.07) & (d < 60)
    sea = sea * np.where(ripple, 0.86, 1.0)[..., None]
    img = np.where(wet[..., None], sea, img)
    edge = nd.binary_dilation(wet, iterations=1) & ~wet
    img[edge] = img[edge] * 0.45 + np.array([40, 44, 40]) * 0.55
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    im.save(OUT / "map.jpg", quality=88)


def preview(H, w, road, trail, plan, path):
    from PIL import ImageDraw, ImageFont
    h = H[::2, ::2][:N, :N]
    gz, gx = np.gradient(h, STEP)
    n = np.dstack([-gx, np.ones_like(h), -gz]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    sun = np.array([-0.62, 0.6, 0.5]); sun /= np.linalg.norm(sun)
    light = 0.35 + 0.9 * np.clip(n @ sun, 0, 1)
    tint = dict(town=(168, 160, 146), forest=(62, 92, 52), marsh=(112, 128, 84), coast=(206, 192, 156), highland=(138, 140, 104), rust=(156, 112, 76), village=(196, 168, 120), meadow=(122, 146, 84))
    img = sum(w[k][..., None] * np.array(c, float) for k, c in tint.items())
    img = img * light[..., None]
    img = img * (1 - road[..., None] * 0.6) + np.array([70, 66, 62]) * road[..., None] * 0.6
    img = img * (1 - trail[..., None] * 0.7) + np.array([214, 190, 140]) * trail[..., None] * 0.7
    deep = smooth(WATER, WATER - 8, h)[..., None]
    img = np.where((h < WATER)[..., None], np.array([96, 146, 150]) * (1 - deep) + np.array([34, 74, 96]) * deep, img)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((1600, 1600), Image.LANCZOS)
    dr = ImageDraw.Draw(im)
    big, small = (ImageFont.truetype("C:/Windows/Fonts/georgia.ttf", s) for s in (30, 16))
    k = 1600 / (2 * HALF)
    for p in plan["places"]:
        x, y = ((c + HALF) * k for c in p["at"])
        col = dict(village=(255, 214, 120), outpost=(255, 150, 90), landmark=(255, 255, 255), arena=(230, 90, 80), site=(190, 220, 240))[p["kind"]]
        dr.ellipse([x - 5, y - 5, x + 5, y + 5], fill=col, outline=(20, 20, 20))
        dr.text((x + 8, y - 9), p["name"], font=small, fill=(255, 255, 255), stroke_width=2, stroke_fill=(20, 24, 20))
    for r in plan["regions"]:
        x, y = ((c + HALF) * k for c in r["at"])
        dr.text((x, y - 46), r["name"], font=big, fill=(255, 236, 190), stroke_width=3, stroke_fill=(20, 24, 20), anchor="mm")
    im.save(path)


if __name__ == "__main__":
    main()
