"""Plants the great map of Les Friches: draws the roads metre by metre and gives every tree, bush, rock
and fallen trunk its place. Run it again whenever world_map.py has changed the land.

    python outputs/Blender/friches/plants_world.py [--preview out.png]      (numpy, scipy, Pillow)

Reads outputs/VesperGodot/friches/atlas/ and writes:
    tex/ground/lanes.png    R distance to a road / 12.75 m   G side of its middle line (0.5 = on it, 12.75 m across)
                            B distance to a trail / 6.375 m  A dashes of the road markings       (1 m per pixel)
    tex/ground/crowns.png   how much the trees cover the ground                                   (2 m per pixel)
    models/plants/carve.bin what the engine changes in the relief: dunes, a gentler strand, two fords, trails cut
                            into the slopes, hairpins down the gorge. int32 runs, then per run int32 start, int32
                            count; then int16 centimetres; zlib (terrain.gd adds them to atlas/height.bin)
    models/plants/ways.json the trails as they are really laid
    models/plants/woods.bin int32 count, int32 start of every 64 m sector (32 x 32, rows along z, + end),
                            then 8 bytes each: x u16, z u16 (32 per metre), kind u8, size u8 (/100), turn u8, chance u8; zlib
"""
import json
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.interpolate import splev, splprep
from scipy.spatial import cKDTree

sys.stdout.reconfigure(encoding="utf-8")
GAME = Path(__file__).resolve().parents[2] / "VesperGodot" / "friches"
ATLAS = GAME / "atlas"
HALF, WATER, TOWN = 1024, -1.6, 180
SECTOR = 64
# Order known by flora.gd (WILD). crown: radius of the shade at size 1.
KINDS = ["beech", "plane", "ash", "fig", "giant", "birch", "pine", "weeper", "thorn", "apple",
         "laurel", "willow", "elder",
         "rock0", "rock1", "rock2", "rock3", "rock4", "rock5",
         "stone0", "stone1", "stone2", "stone3", "stone4", "stone5", "stone6",
         "log0", "pole0", "stump0", "stub0", "gorse"]
K = {k: i for i, k in enumerate(KINDS)}
CROWN = dict(beech=8.5, plane=6.3, ash=5.3, fig=4.6, giant=13.0, birch=3.6, pine=5.0, weeper=5.5, thorn=2.4, apple=2.6)
rng = np.random.default_rng(1907)


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ the land
plan = json.loads((ATLAS / "plan.json").read_text(encoding="utf-8"))
W = 2 * HALF + 1
H = np.frombuffer(zlib.decompress((ATLAS / "height.bin").read_bytes()), "<f4").reshape(W, W).copy()
REG = np.dstack([np.asarray(Image.open(ATLAS / "regions.png").convert("RGBA")),
                 np.asarray(Image.open(ATLAS / "regions2.png").convert("RGBA"))]).astype(np.float32) / 255
NAMES = ["town", "forest", "marsh", "coast", "highland", "rust", "village", "meadow"]
REG /= np.maximum(REG.sum(2, keepdims=True), 1e-3)
ROCK = np.asarray(Image.open(ATLAS / "ways.png").convert("RGBA"))[..., 3].astype(np.float32) / 255
FOOT = nd.maximum_filter(ROCK, 15)                                  # near a cliff


def noise(scale, octaves=4, seed=0):
    g = np.random.default_rng(500 + seed)
    out, amp = np.zeros((HALF, HALF), np.float32), 1.0
    for o in range(octaves):
        cell = scale / 2 ** o / 2.0
        n = int(HALF / cell) + 5
        grid = g.uniform(-1, 1, (n, n)).astype(np.float32)
        u = np.arange(HALF) / cell + 1.5
        out += nd.map_coordinates(grid, np.meshgrid(u, u, indexing="ij"), order=3, mode="nearest").astype(np.float32) * amp
        amp *= 0.5
    return out / out.std()          # about -2..2


def at(image, x, z, step=2.0):
    i = np.clip(((np.asarray(z) + HALF) / step).astype(int), 0, image.shape[0] - 1)
    j = np.clip(((np.asarray(x) + HALF) / step).astype(int), 0, image.shape[1] - 1)
    return image[i, j]


# ------------------------------------------------------------------ roads and trails
def curve(points, gap):
    p = np.array(points, float)
    p = p[np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 0.5]]
    tck, _ = splprep(p.T, s=0, k=min(3, len(p) - 1))
    q = np.array(splev(np.linspace(0, 1, 60 * len(p)), tck)).T
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    s = np.arange(0, d[-1], gap)
    return np.c_[np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])], s


def field(lines, reach):
    """Distance, signed distance to the middle and length along, for every metre of the map."""
    pts, tan, along, start = [], [], [], 0.0
    for line in lines:
        q, s = curve(line, 0.5) if len(line) < 60 else (np.asarray(line, float), None)
        if s is None:
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
            q, s = np.c_[np.interp(np.arange(0, s[-1], 0.5), s, q[:, 0]), np.interp(np.arange(0, s[-1], 0.5), s, q[:, 1])], np.arange(0, s[-1], 0.5)
        t = np.gradient(q, axis=0)
        pts.append(q)
        tan.append(t / np.maximum(np.hypot(*t.T), 1e-6)[:, None])
        along.append(s + start)
        start += s[-1] + 40.0
    pts, tan, along = np.concatenate(pts), np.concatenate(tan), np.concatenate(along)
    n = 2 * HALF
    axis = np.arange(n) + 0.5 - HALF
    near = np.zeros((n, n), bool)
    c = np.clip((pts + HALF).astype(int), 0, n - 1)
    near[c[:, 1], c[:, 0]] = True
    near = nd.distance_transform_edt(~near) < reach + 2
    iz, ix = np.nonzero(near)
    p = np.c_[axis[ix], axis[iz]]
    d, k = cKDTree(pts).query(p, workers=2)
    off = p - pts[k]
    side = tan[k, 0] * off[:, 1] - tan[k, 1] * off[:, 0]
    run = along[k] + (off * tan[k]).sum(1)
    dist, sign, length = (np.full((n, n), v, np.float32) for v in (999.0, 999.0, 0.0))
    dist[iz, ix], sign[iz, ix], length[iz, ix] = d, side, run
    return dist, sign, length


# ------------------------------------------------------------------ the chisel: what the relief still lacked
RAW = H.copy()
AXIS = np.arange(W) - float(HALF)
GRID_X, GRID_Z = np.meshgrid(AXIS, AXIS)
full = lambda image: np.pad(np.repeat(np.repeat(image, 2, 0), 2, 1), ((0, 1), (0, 1)), mode="edge")
ROOM = np.full((W, W), 999.0, np.float32)                           # metres to the nearest place, or to the old city
for place in plan["places"]:
    ROOM = np.minimum(ROOM, np.hypot(GRID_X - place["at"][0], GRID_Z - place["at"][1]) - place["radius"])
ROOM = np.minimum(ROOM, np.maximum(np.abs(GRID_X), np.abs(GRID_Z)) - 166.0)


def level(x, z):
    return nd.map_coordinates(H, [np.asarray(z) + HALF, np.asarray(x) + HALF], order=1, mode="nearest")


def bench(line, half, fade, grade, floor=None, free=4.0, into=1.0):
    """Cut and fill along a line until nobody has to climb steeper than `grade`; flat across.
    With a `floor` (fords) the bed is raised to it and the banks are only ever cut.
    `into`: metres the cut may reach inside the edge of a place."""
    q = np.asarray(line, float)          # a point every half metre or so
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    h = level(q[:, 0], q[:, 1])
    if floor is not None:
        h = np.maximum(h, floor)
    low, high = h.copy(), h.copy()
    step = np.diff(s) * grade
    for k in range(1, len(h)):
        low[k], high[k] = min(low[k], low[k - 1] + step[k - 1]), max(high[k], high[k - 1] - step[k - 1])
    for k in range(len(h) - 2, -1, -1):
        low[k], high[k] = min(low[k], low[k + 1] + step[k]), max(high[k], high[k + 1] - step[k])
    goal = nd.gaussian_filter1d((low + high) / 2 if floor is None else low, 3.0, mode="nearest")
    i0, j0 = np.floor(q.min(0) - half - fade + HALF).astype(int).clip(0, W - 1)
    i1, j1 = np.ceil(q.max(0) + half + fade + HALF).astype(int).clip(0, W - 1)
    x, z = GRID_X[j0:j1 + 1, i0:i1 + 1], GRID_Z[j0:j1 + 1, i0:i1 + 1]
    d, k = cKDTree(q).query(np.c_[x.ravel(), z.ravel()], workers=2, distance_upper_bound=half + fade)
    near = np.isfinite(d)
    w = (1 - smooth(half, half + fade, d[near])) * smooth(0, free, ROOM[j0:j1 + 1, i0:i1 + 1].ravel()[near] + into)
    part = H[j0:j1 + 1, i0:i1 + 1].ravel()
    part[near] += w * (goal[k[near]] - part[near])
    H[j0:j1 + 1, i0:i1 + 1] = part.reshape(x.shape)


def hairpins(a, b, ya, yb, swings, width):
    """A path from a to b that crosses the slope back and forth and stays on the ground (heights ya to yb)."""
    a, b = np.array(a, float), np.array(b, float)
    reach = np.hypot(*(b - a))
    ahead = (b - a) / reach
    aside = np.array([-ahead[1], ahead[0]])
    across = np.interp(np.linspace(0, 1, 600), np.linspace(0, 1, len(swings)), swings) * width
    across = nd.gaussian_filter1d(across, 6.0, mode="nearest")
    share = np.r_[0, np.cumsum(np.hypot(np.diff(across), reach / 600))]
    y = ya + (yb - ya) * share / share[-1]
    out, last = np.empty(600), 0.0
    for k in range(600):
        f = last + np.linspace(-0.35, 0.6, 20)          # one step at a time: the path never jumps
        p = a + ahead * f[:, None] + aside * across[k]
        last = f[np.argmin(np.abs(level(p[:, 0], p[:, 1]) - y[k]) + 0.12 * np.abs(f - reach * share[k] / share[-1]))]
        out[k] = last
    out = nd.gaussian_filter1d(out, 9.0, mode="nearest")
    ease = smooth(0, 0.05, share / share[-1]) * smooth(0, 0.05, 1 - share / share[-1])
    out = out * ease + (share / share[-1] * reach) * (1 - ease)
    return a + ahead * out[:, None] + aside * across[:, None]


# The strand: the ridge that hid the sea from Port Azur becomes a gentle beach behind small dunes.
sea = full(REG[..., 3])
cliff = smooth(8.5, 11.0, nd.maximum_filter(H, 25))                # the headland of the lighthouse stays as it is
bare = smooth(0.35, 0.65, sea) * (1 - cliff) * smooth(4, 20, ROOM)
beach = bare * (H > -4.5) * (1 - smooth(6.5, 9.5, H))
soft = nd.gaussian_filter(np.minimum(H, 1.7 + 0.22 * (H - 1.7)), 9.0)
H += beach * (soft - H)
g = np.random.default_rng(77)
grain = nd.gaussian_filter(g.normal(size=(W, W)), (4.0, 11.0))       # crests lie across the wind from the sea
turned = nd.rotate(grain, 31, reshape=False, order=1, mode="wrap")
turned /= turned.std()
crest = smooth(-0.5, 1.8, turned) * 1.5
clumps = nd.gaussian_filter(g.normal(size=(W, W)), 34.0)
crest *= 0.25 + 0.75 * smooth(-1.0, 0.5, clumps / clumps.std())
inland = nd.distance_transform_edt(H > WATER)
H += beach * crest * smooth(14, 34, inland) * (1 - 0.65 * smooth(120, 260, inland))

# Two fords, one upstream of the old city and one below it: beasts and hunters wade across, belly deep.
FORDS = [((150.0, -112.0), (236.0, -106.0)), ((128.0, 222.0), (200.0, 260.0))]
for a, b in FORDS:
    bench(np.linspace(a, b, 160), 8.0, 11.0, 0.34, WATER - 0.95)

# Trails: hairpins down the walls of the gorge, benches everywhere else.
trails = [np.array(t, float) for t in plan["trails"]]
span = next(b for b in plan["bridges"] if b["kind"] == "trail" and b["line"] == 1 and b["y"][0] > 5)
q, s = curve(trails[1], 0.5)
near = lambda p: int(np.argmin(np.hypot(*(q - np.array(p)).T)))
i, j = near(span["from"]), near(span["to"])
h = level(q[:, 0], q[:, 1])
top = i - np.argmax((np.abs(np.gradient(h, 0.5))[:i][::-1] < 0.5) & (np.arange(i) > 40)) - 1
west = hairpins(q[top], span["from"], h[top], span["y"][0], [0, -1, 1, -1, 0], 20.0)
print("gorge: %.0f m de lacets pour descendre de %.0f à %.0f" % (np.hypot(*np.diff(west, axis=0).T).sum(), h[top], span["y"][0]))
bench(q[:top + 1], 1.2, 2.6, 0.55)
for _ in range(3):                         # the bends lie close together: each pass eases what the last one left
    bench(west, 1.25, 1.9, 0.6)
for _ in range(6):                         # what is still steep underfoot is worn round, like any bend walked for years
    y = level(west[:, 0], west[:, 1])
    steep = np.abs(np.gradient(y)) / np.maximum(np.hypot(*np.gradient(west, axis=0).T), 1e-6) > 0.75
    if not steep.any():
        break
    d = cKDTree(west[steep]).query(np.c_[GRID_X.ravel(), GRID_Z.ravel()], distance_upper_bound=4.0)[0].reshape(H.shape)
    H += (1 - smooth(1.5, 4.0, np.minimum(d, 4.0))) * (nd.gaussian_filter(H, 1.0) - H)
bench(q[j:], 1.25, 2.6, 0.62)
trails[1] = np.concatenate([q[:top:6], west[::6], [span["from"]], [span["to"]], q[j + 2::6]])
for k, line in enumerate(trails):
    if k != 1:
        bench(curve(line, 0.5)[0], 1.2, 2.6, 0.55, into=14.0 if k == 0 else 1.0)      # out of the belfry, over its rim

change = np.round((H - RAW) * 100).astype(int)
change[(np.abs(GRID_X) > HALF - 12) | (np.abs(GRID_Z) > HALF - 12)] = 0
H = RAW + change / 100.0
flat = change.ravel()
edges = np.flatnonzero(np.diff(np.r_[0, flat != 0, 0]))
runs = np.c_[edges[::2], edges[1::2] - edges[::2]].astype("<i4")
blob = np.array([len(runs)], "<i4").tobytes() + runs.tobytes() + flat[flat != 0].astype("<i2").tobytes()
(GAME / "models" / "plants" / "carve.bin").write_bytes(np.array([len(blob)], "<i4").tobytes() + zlib.compress(blob, 9))
(GAME / "models" / "plants" / "ways.json").write_text(json.dumps({"trails": [[[round(float(v), 1) for v in p] for p in t] for t in trails]}), encoding="utf-8")
print("relief sculpté: %d m², %.1f à %.1f m, %d Ko" % ((flat != 0).sum(), flat.min() / 100, flat.max() / 100, (GAME / "models" / "plants" / "carve.bin").stat().st_size // 1024))

ROCK *= 1 - (beach * (1 - cliff))[:-1:2, :-1:2]                    # sand, no longer rock
FOOT = nd.maximum_filter(ROCK, 15)
GZ, GX = np.gradient(H)
SLOPE = np.hypot(GX, GZ)
WET = nd.distance_transform_edt(H[::2, ::2] > WATER) * 2.0          # metres to the nearest water

road, middle, run = field(plan["roads"], 13.0)
trail, _, _ = field([t for t in trails], 7.0)
dash = np.where(road < 12.75, np.abs(np.mod(run / 9.0, 1.0) * 2 - 1), 0)
# Past the banks of the river the deck of the bridge belongs to someone else: no asphalt under water.
under = H[:-1, :-1] < WATER + 0.25
road = np.where(under, 999.0, road)
trail = np.where(under, 999.0, trail)
lanes = np.dstack([np.clip(road / 12.75, 0, 1), np.where(road < 6.3, 0.5 + np.clip(middle, -6.3, 6.3) / 12.75, 0.0),
                   np.clip(trail / 6.375, 0, 1), dash])
Image.fromarray((lanes * 255 + 0.5).astype(np.uint8), "RGBA").save(GAME / "tex" / "ground" / "lanes.png", optimize=True)


# ------------------------------------------------------------------ sowing
broad, patchy, fine = noise(260, 4, 1), noise(70, 4, 2), noise(24, 3, 3)
PLACES = [(p["at"][0], p["at"][1], p["radius"], p["kind"], p["key"]) for p in plan["places"]]
KEEP = dict(village=1.0, landmark=0.95, arena=1.08, outpost=1.05, site=0.75)


def spot(n):
    return rng.uniform(-HALF + 14, HALF - 14, (n, 2))


def facts(p):
    """Everything a seed looks at before it settles."""
    x, z = p[:, 0], p[:, 1]
    f = {name: at(REG[..., i], x, z) for i, name in enumerate(NAMES)}
    f.update(h=at(H, x, z, 1.0), slope=at(SLOPE, x, z, 1.0), rock=at(ROCK, x, z), foot=at(FOOT, x, z), wet=at(WET, x, z),
             road=at(road, x, z, 1.0), trail=at(trail, x, z, 1.0), broad=at(broad, x, z), patchy=at(patchy, x, z), fine=at(fine, x, z))
    f["town_core"] = np.maximum(np.abs(x), np.abs(z)) < TOWN - 3
    clear = np.full(len(p), 999.0)
    for a, b, r, kind, _ in PLACES:
        clear = np.minimum(clear, np.hypot(x - a, z - b) - r * KEEP[kind])
    f["clear"] = clear
    f["well"] = wells(p)
    return f


class Sown:
    """What already stands, so that nothing grows inside its neighbour."""

    def __init__(self):
        self.cells, self.rows = {}, []

    def crowded(self, x, z, gap):
        c = int(gap // 4) + 1
        i, j = int(x // 4), int(z // 4)
        for b in range(j - c, j + c + 1):
            for a in range(i - c, i + c + 1):
                for (u, v, r) in self.cells.get((a, b), ()):
                    if (u - x) ** 2 + (v - z) ** 2 < max(gap, r) ** 2:
                        return True
        return False

    def add(self, x, z, kind, size, hold):
        self.cells.setdefault((int(x // 4), int(z // 4)), []).append((x, z, hold))
        # Pines and thorns all lie the way the wind of the shaders blows, (0.86, 0.51); the others turn freely.
        turn = (0.915 + rng.normal(0, 0.045)) % 1 if kind in ("pine", "thorn") else rng.random()
        self.rows.append((x, z, K[kind], size, turn, rng.random()))


trees, low = Sown(), Sown()


def sow(store, tries, want, gap, pick, size, other=None, other_gap=0.0):
    """tries random seeds; want: chance each settles; gap: metres to its neighbours; pick, size: per seed."""
    p = spot(tries)
    f = facts(p)
    chance, room = want(f), gap(f)
    ok = rng.random(tries) < chance
    n = 0
    for i in np.nonzero(ok)[0]:
        x, z = p[i]
        if store.crowded(x, z, room[i]) or (other is not None and other.crowded(x, z, other_gap)):
            continue
        store.add(x, z, pick(f, i), float(np.clip(size(f, i), 0.05, 2.5)), room[i] * 0.55)
        n += 1
    return n


def choose(*pairs):
    names, odds = zip(*pairs)
    odds = np.cumsum(odds) / np.sum(odds)
    return lambda f, i: names[int(np.searchsorted(odds, rng.random()))]


def dry(f, up=0.5):
    return (f["h"] > WATER + up) & ~f["town_core"] & (f["road"] > 5.6) & (f["trail"] > 2.4) & (f["clear"] > 0)


def wells(p, cell=62.0, low=12.0, high=20.0):
    """1 inside the openings of the canopy, where a giant fell and the sun reaches the ground: one in each square
    of the wood, wider along the way the sun travels."""
    r = np.random.default_rng(404)
    n = int(2 * HALF / cell) + 3
    shift, size = r.uniform(0.18, 0.82, (n, n, 2)), r.uniform(low, high, (n, n))
    i, j = ((p[:, 0] + HALF) / cell).astype(int), ((p[:, 1] + HALF) / cell).astype(int)
    best = np.zeros(len(p))
    for b in (-1, 0, 1):
        for a in (-1, 0, 1):
            u, v = np.clip(i + a, 0, n - 1), np.clip(j + b, 0, n - 1)
            x, z = (u + shift[v, u, 0]) * cell - HALF, (v + shift[v, u, 1]) * cell - HALF
            best = np.maximum(best, 1 - smooth(0.86, 1.0, np.hypot((p[:, 0] - x) * 0.92, p[:, 1] - z) / size[v, u]))
    return best


# Le Berceau: ranks of giants, closed overhead, that open now and then on a well of light.
print("forêt", sow(trees, 150000,
      lambda f: dry(f) * smooth(0.32, 0.6, f["forest"] + f["patchy"] * 0.05) * (f["slope"] < 0.95) * (f["patchy"] > -1.15) * (1 - f["well"]),
      lambda f: 9.6 + 1.8 * np.clip(f["patchy"], -1, 1) + 2.6 * (f["forest"] < 0.5),
      lambda f, i: "beech" if rng.random() < 0.72 else ("giant" if rng.random() < 0.42 else "plane"),
      lambda f, i: rng.normal(1.05, 0.17) * (0.82 + 0.25 * min(1.0, max(0.0, f["forest"][i])))))
# Its edge and its undergrowth of young trees.
print("lisière", sow(trees, 60000,
      lambda f: dry(f) * (smooth(0.12, 0.3, f["forest"]) * (1 - smooth(0.5, 0.75, f["forest"])) * 0.8 + 0.05 * smooth(0.5, 0.8, f["forest"])) * (f["slope"] < 1.0) * (1 - 0.9 * f["well"]),
      lambda f: 5.4 + 0 * f["h"], lambda f, i: "beech" if rng.random() < 0.25 + 0.55 * f["forest"][i] else ("ash" if rng.random() < 0.6 else "plane"),
      lambda f, i: rng.uniform(0.34, 0.62)))
# Les Fonderies: birches in tight golden stands, bare slag between them.
print("bouleaux", sow(trees, 90000,
      lambda f: dry(f) * smooth(0.3, 0.55, f["rust"]) * smooth(-0.35, 0.45, f["patchy"] + 0.35 * f["broad"]) * (f["slope"] < 0.9),
      lambda f: 4.3 + 1.6 * (f["fine"] < 0), choose(("birch", 8), ("ash", 1)), lambda f, i: rng.uniform(0.6, 1.25)))
# Port Azur: pines laid over by the wind, in clumps behind the dunes.
print("pins", sow(trees, 60000,
      lambda f: dry(f, 1.6) * smooth(0.35, 0.6, f["coast"]) * smooth(0.15, 0.8, f["patchy"] + 0.2 * f["broad"]) * (f["slope"] < 0.8),
      lambda f: 7.5 + 3.0 * (f["fine"] < 0), choose(("pine", 1),), lambda f, i: rng.uniform(0.6, 1.2)))
# Les Serres: willows along the water, alders on the drier islands.
print("saules", sow(trees, 60000,
      lambda f: dry(f, 0.25) * smooth(0.3, 0.55, f["marsh"]) * np.where(f["wet"] < 14, 0.75, 0.2 * smooth(0.2, 0.9, f["patchy"])),
      lambda f: np.where(f["wet"] < 14, 13.0, 9.0), lambda f, i: "weeper" if f["wet"][i] < 14 and rng.random() < 0.75 else ("ash" if rng.random() < 0.7 else "plane"),
      lambda f, i: rng.uniform(0.7, 1.2)))
# The river everywhere: a broken line of willows and ashes on the low banks.
print("rives", sow(trees, 70000,
      lambda f: dry(f, 0.3) * (f["wet"] < 12) * (f["h"] < WATER + 6) * (f["slope"] < 0.7) * (f["coast"] < 0.4) * (f["marsh"] < 0.4) * smooth(-0.6, 0.6, f["fine"]) * 0.8,
      lambda f: 9.0 + 0 * f["h"], choose(("weeper", 4), ("ash", 4), ("fig", 2)), lambda f, i: rng.uniform(0.6, 1.1)))
# Le Beffroi: thorns twisted by the wind, a few in every hollow, almost none on the tops.
print("aubépines", sow(trees, 60000,
      lambda f: dry(f) * smooth(0.35, 0.6, f["highland"]) * (0.05 + 0.5 * smooth(0.7, 1.5, f["patchy"])) * (f["slope"] < 0.8) * (f["h"] < 130),
      lambda f: 10.0 + 14.0 * (f["patchy"] < 0.7), choose(("thorn", 1),), lambda f, i: rng.uniform(0.6, 1.35)))
print("pins des hauteurs", sow(trees, 60000,
      lambda f: dry(f) * smooth(0.35, 0.6, f["highland"]) * smooth(0.55, 1.2, f["patchy"] + 0.3 * f["broad"]) * (f["slope"] < 0.85) * (f["h"] < 120) * 0.7,
      lambda f: 6.5 + 7.0 * (f["fine"] < 0), choose(("pine", 1),), lambda f, i: rng.uniform(0.42, 0.85)))
# Le Refuge: orchards between the gardens and the meadows.
print("vergers", sow(trees, 30000,
      lambda f: (f["h"] > WATER + 0.8) * (f["road"] > 5) * (f["trail"] > 2.4) * (f["clear"] > -14) * smooth(0.25, 0.5, f["village"]) * smooth(0.0, 0.5, f["patchy"] + 0.4) * (f["slope"] < 0.5),
      lambda f: 6.5 + 0 * f["h"], choose(("apple", 1),), lambda f, i: rng.uniform(0.8, 1.2)))
# The skirts of the old city, where the woods of the first valley go on.
print("faubourg", sow(trees, 60000,
      lambda f: dry(f) * smooth(0.2, 0.5, f["town"]) * smooth(-0.2, 0.6, f["patchy"]) * (f["slope"] < 0.9) * 0.9,
      lambda f: 6.8 + 2.0 * (f["fine"] < 0), choose(("plane", 4), ("ash", 4), ("fig", 2)), lambda f, i: rng.uniform(0.65, 1.2)))

# Meadows: old fields with ragged hedges, groves, and a few trees that had all the room in the world.
seeds = np.stack(np.meshgrid(np.arange(-1100, 1101, 118.0), np.arange(-1100, 1101, 118.0)), -1).reshape(-1, 2)
seeds += rng.uniform(-44, 44, seeds.shape)
fields = cKDTree(seeds)


def hedge(p):
    """Metres to the nearest field boundary that still has its hedge."""
    d, k = fields.query(p, k=2)
    a, b = seeds[k[:, 0]], seeds[k[:, 1]]
    gap = (d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * np.maximum(np.hypot(*(b - a).T), 1e-6))
    lost = np.sin(k.min(1) * 12.9898 + k.max(1) * 78.233) * 43758.5453
    return np.where((lost - np.floor(lost)) < 0.8, gap, 999.0)


def along_hedges(store, tries, keep, gap, pick, size, width, other=None, other_gap=0.0):
    p = spot(tries * 12)
    p = p[hedge(p) < width][:tries]
    f = facts(p)
    grows = dry(f) * smooth(0.45, 0.7, f["meadow"]) * (f["slope"] < 0.8) * smooth(-1.6, -0.6, f["fine"]) * keep
    n = 0
    for i in np.nonzero(rng.random(len(p)) < grows)[0]:
        x, z = p[i]
        if store.crowded(x, z, gap) or (other is not None and other.crowded(x, z, other_gap)):
            continue
        store.add(x, z, pick(f, i), size(f, i), gap * 0.55)
        n += 1
    return n


print("arbres seuls", sow(trees, 9000,
      lambda f: dry(f) * smooth(0.6, 0.85, f["meadow"]) * (f["slope"] < 0.45) * (f["patchy"] < 0.4) * 0.5,
      lambda f: 58.0 + 0 * f["h"], choose(("plane", 5), ("giant", 1.4), ("ash", 2)), lambda f, i: rng.uniform(1.15, 1.6)))
print("bosquets", sow(trees, 90000,
      lambda f: dry(f) * smooth(0.45, 0.7, f["meadow"]) * smooth(0.72, 1.1, f["patchy"] + 0.25 * f["broad"]) * (f["slope"] < 0.9),
      lambda f: 6.4 + 0 * f["h"], choose(("plane", 4), ("ash", 5), ("fig", 2), ("birch", 0.8)), lambda f, i: rng.uniform(0.6, 1.25)))
print("arbres de haie", along_hedges(trees, 20000, 0.5, 9.5, choose(("ash", 5), ("plane", 2), ("fig", 3)), lambda f, i: rng.uniform(0.5, 0.95), 1.6))
print("haies", along_hedges(low, 60000, 0.95, 1.75, choose(("laurel", 4), ("elder", 4), ("willow", 1.2)), lambda f, i: rng.uniform(0.8, 1.45), 1.4, trees, 1.4))

# Bushes: skirts of the woods, banks, dunes, slag heaps.
print("buissons", sow(low, 170000,
      lambda f: dry(f, 0.2) * np.clip(0.10 * smooth(0.2, 0.7, f["fine"]) * f["meadow"] + 0.30 * smooth(0.12, 0.35, f["forest"]) * (1 - 0.75 * smooth(0.5, 0.8, f["forest"]))
                                      + 0.34 * f["town"] * smooth(-0.2, 0.7, f["fine"]) + 0.34 * f["marsh"] * smooth(0.0, 0.8, f["fine"]) + 0.16 * f["rust"] * smooth(0.2, 0.8, f["fine"])
                                      + 0.5 * (f["wet"] < 9) * smooth(-0.3, 0.6, f["fine"]) * (f["coast"] < 0.5), 0, 1) * (f["slope"] < 1.1),
      lambda f: 3.1 + 0 * f["h"], lambda f, i: "willow" if f["wet"][i] < 12 or rng.random() < 0.18 else ("laurel" if rng.random() < 0.55 else "elder"),
      lambda f, i: rng.uniform(0.55, 1.35), trees, 1.7))
print("ajoncs", sow(low, 120000,
      lambda f: dry(f, 1.2) * np.clip(0.55 * f["highland"] * smooth(0.25, 1.0, f["patchy"]) + 0.6 * f["coast"] * smooth(0.0, 0.9, f["fine"]), 0, 1) * (f["slope"] < 1.0) * (f["h"] < 150),
      lambda f: 2.6 + 0 * f["h"], choose(("gorse", 1),), lambda f, i: rng.uniform(0.6, 1.4), trees, 1.7))

# What the sea throws back.
print("bois flotté", sow(low, 260000,
      lambda f: (f["h"] > WATER + 0.25) * (f["h"] < WATER + 1.5) * (f["coast"] > 0.5) * (f["clear"] > -20) * 0.35,
      lambda f: 11.0 + 0 * f["h"], choose(("pole0", 5), ("log0", 2), ("stump0", 1)), lambda f, i: rng.uniform(0.45, 1.0), trees, 2.0))

# Rocks break through on the heights and gather at the foot of the slopes. Nothing loose holds beyond 40 degrees.
HOLD = 0.84
print("rochers", sow(low, 160000,
      lambda f: (f["h"] > WATER - 0.6) * ~f["town_core"] * (f["road"] > 5.2) * (f["trail"] > 1.8) * (f["clear"] > -4)
      * np.clip(0.34 * f["highland"] * smooth(0.1, 1.0, f["fine"]) + 0.55 * smooth(0.25, 0.6, f["rock"]) + 0.10 * f["forest"] + 0.03 * f["meadow"]
                + 0.24 * f["coast"] * (f["h"] < WATER + 1.4) + 0.05 * f["rust"], 0, 1) * (f["slope"] < HOLD),
      lambda f: 3.4 + 3.0 * (f["rock"] < 0.2), lambda f, i: "rock%d" % rng.integers(6),
      lambda f, i: rng.uniform(0.35, 0.85) if rng.random() < 0.72 else rng.uniform(0.9, 2.1) * (0.7 + 0.5 * f["highland"][i]), trees, 1.8))
print("éboulis", sow(low, 200000,
      lambda f: (f["h"] > WATER - 0.4) * ~f["town_core"] * (f["road"] > 4.2) * (f["trail"] > 1.4) * (f["clear"] > -6)
      * np.clip(0.6 * smooth(0.12, 0.45, f["foot"]) * smooth(-0.4, 0.6, f["fine"]) + 0.10 * f["highland"] + 0.06 * f["forest"] + 0.2 * f["coast"] * (f["h"] < WATER + 1.0), 0, 1) * (f["slope"] < HOLD),
      lambda f: 1.7 + 0 * f["h"], lambda f, i: "stone%d" % rng.integers(7), lambda f, i: rng.uniform(0.3, 1.15), trees, 1.2))
# Dead wood: the old giants fall where they stood.
print("bois mort", sow(low, 60000,
      lambda f: dry(f, 0.2) * np.clip(0.95 * smooth(0.4, 0.8, f["forest"]) + 0.12 * f["town"] + 0.12 * f["marsh"] + 0.10 * f["rust"], 0, 1) * (f["slope"] < 0.6) * smooth(-0.8, 0.6, f["fine"]),
      lambda f: 8.0 - 2.4 * smooth(0.4, 0.8, f["forest"]), choose(("log0", 5), ("pole0", 2), ("stump0", 4), ("stub0", 2)), lambda f, i: rng.uniform(0.75, 1.5), trees, 2.2))


# ------------------------------------------------------------------ writing
def crowns():
    """Cover of the woods, 2 m per pixel: soft discs added like shadows."""
    light = np.ones((HALF, HALF), np.float32)
    for x, z, kind, size, *_ in trees.rows:
        r = CROWN[KINDS[kind]] * size / 2.0 * 1.12
        u, v = (x + HALF) / 2 - 0.5, (z + HALF) / 2 - 0.5
        a0, a1 = max(int(u - r), 0), min(int(u + r) + 2, HALF)
        b0, b1 = max(int(v - r), 0), min(int(v + r) + 2, HALF)
        if a1 <= a0 or b1 <= b0:
            continue
        d = np.hypot(np.arange(a0, a1)[None] - u, np.arange(b0, b1)[:, None] - v) / max(r, 0.6)
        light[b0:b1, a0:a1] *= 1 - 0.82 * (1 - smooth(0.35, 1.0, d))
    return 1 - light


cover = crowns()
Image.fromarray((cover * 255).astype(np.uint8), "L").save(GAME / "tex" / "ground" / "crowns.png", optimize=True)
rows = np.array(trees.rows + low.rows, np.float64)
side = 2 * HALF // SECTOR
key = ((rows[:, 1] + HALF) // SECTOR).astype(int) * side + ((rows[:, 0] + HALF) // SECTOR).astype(int)
order = np.lexsort((rows[:, 2], key))
rows, key = rows[order], key[order]
start = np.searchsorted(key, np.arange(side * side + 1)).astype("<i4")
out = np.zeros(len(rows), np.dtype([("x", "<u2"), ("z", "<u2"), ("k", "u1"), ("s", "u1"), ("t", "u1"), ("c", "u1")]))
out["x"] = np.clip(np.round((rows[:, 0] + HALF) * 32), 0, 65535)
out["z"] = np.clip(np.round((rows[:, 1] + HALF) * 32), 0, 65535)
out["k"] = rows[:, 2]
out["s"] = np.clip(np.round(rows[:, 3] * 100), 1, 255)
out["t"] = rows[:, 4] * 255
out["c"] = rows[:, 5] * 255
blob = np.array([len(rows)], "<i4").tobytes() + start.tobytes() + out.tobytes()
(GAME / "models" / "plants" / "woods.bin").write_bytes(np.array([len(blob)], "<i4").tobytes() + zlib.compress(blob, 9))
print(len(trees.rows), "arbres,", len(low.rows), "buissons, rochers et bois morts")
for f in ("tex/ground/lanes.png", "tex/ground/crowns.png", "models/plants/woods.bin"):
    print("  %-26s %5d Ko" % (f, (GAME / f).stat().st_size // 1024))

if "--preview" in sys.argv:
    tint = np.array([[150, 140, 130], [58, 92, 52], [98, 120, 74], [196, 182, 140], [150, 140, 104], [176, 116, 76], [190, 160, 104], [132, 150, 86]], np.float32)
    image = (REG[..., None] * tint).sum(2)
    nz, nx = np.gradient(nd.gaussian_filter(H, 1.2)[::2, ::2][:HALF, :HALF], 2.0)
    image *= np.clip(0.85 - 0.45 * (nx + nz) / np.sqrt(1 + nx ** 2 + nz ** 2), 0.4, 1.3)[..., None]
    image[H[::2, ::2][:HALF, :HALF] < WATER] = (70, 110, 126)
    image[road[::2, ::2] < 3.4] = (60, 58, 56)
    image[trail[::2, ::2] < 1.6] = (206, 186, 140)
    hue = dict(beech=(20, 60, 24), giant=(10, 44, 20), birch=(226, 168, 40), pine=(24, 74, 60), weeper=(120, 160, 60), thorn=(80, 60, 50), apple=(220, 90, 80))
    image = np.repeat(np.repeat(image, 2, 0), 2, 1)
    for x, z, kind, size, *_ in trees.rows:
        i, j, r = int(z + HALF), int(x + HALF), max(1, int(CROWN[KINDS[kind]] * size * 0.55))
        image[max(i - r, 0):i + r, max(j - r, 0):j + r] = hue.get(KINDS[kind], (44, 92, 40))
    for x, z, kind, size, *_ in low.rows:
        name = KINDS[kind]
        image[int(z + HALF), int(x + HALF)] = (230, 226, 214) if name[:4] in ("rock", "ston") else ((236, 206, 60) if name == "gorse" else (30, 70, 30))
    Image.fromarray(np.clip(image, 0, 255).astype(np.uint8)).save(sys.argv[sys.argv.index("--preview") + 1])
