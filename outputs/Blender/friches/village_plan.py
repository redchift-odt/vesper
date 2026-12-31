"""Sets Le Refuge down on its canal: everything the game needs to know, computed once.

    python village_plan.py <raw folder>          after village_{parts,houses,quays,people,props}.py models

Reads what the models say about themselves (shared pieces, scanned objects, roofs, lamps, services...) and writes
    models/village/plan.json    services, lights, inhabitants, footprints, where every model stands
    models/village/pose.bin     instances of tiles, windows, lanterns, objects, ready for the graphics card, and
                                the collisions of the shared pieces (deflate)
    tex/village/lampes_0.webp, lampes_1.webp   light of the lanterns on the ground plan, stopped by real walls
"""
import json
import math
import sys
import zlib
from pathlib import Path

import numpy as np

import village_kit as V
import village_quays as Q
from ruinlib import UP, rot, unit, vec
from village_quays import CENTER, QUAY, WATER, bank, local

GAME = V.GAME
RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else None
OBJECTS = RAW / "props" if RAW else None         # raw meshes of village_props.py
GRAIN = 4.0                                      # texels per metre of the lamplight map
ZONE = (-62.0, -92.0, 66.0, 92.0)                # x0, z0, x1, z1 in village axes
REACH = (11.0, 7.0)
CELL = 48.0                                      # side of the squares the renderer can skip
# How far each kind of shared piece is drawn (0 = always: a window closes a hole in a wall).
RANGE = {"tuile": 130, "fen": 0, "arche": 0, "oculus": 0, "volet": 190, "lanterne": 170, "lampion": 170, "enseigne": 150, "bucher": 130, "jardiniere": 105, "pot": 95, "glycine": 130, "rosier": 130, "linge": 170, "rang": 95, "nenuphar": 110, "enclume": 70, "planche": 0,
         "haie": 150, "muret": 170, "piquets": 130, "massif": 85, "touffe": 55, "tremiere": 95, "bac": 130, "ruche": 110, "meule": 170}
SHADOW = {"jardiniere", "pot", "bucher", "linge", "volet", "enseigne", "rosier", "glycine", "enclume", "haie", "muret", "piquets", "massif", "tremiere", "bac", "ruche", "meule"}

rng = np.random.default_rng(424)
cache = {}


def raw(name, folder=None):
    """Meta and collision triangles of a raw model."""
    path = (folder or RAW) / name
    if path not in cache:
        doc = json.loads(path.with_suffix(".json").read_text("utf-8"))
        solid = None
        if "solid" in doc:
            a, n = doc["solid"]
            blob = path.with_suffix(".bin").read_bytes()
            solid = np.frombuffer(blob[a + 8:a + n], np.float32).reshape(-1, 3, 3).astype(float)
        cache[path] = (doc.get("meta", {}), solid)
    return cache[path]


def placed():
    """(model, origin, yaw) of every model of the village, whole ones included."""
    out = [(n, np.zeros(3), 0.0) for n in Q.VILLAGE]
    out += [(n, p, a) for n, (p, a) in Q.PLACED.items() if n != "roue"]
    out += [(n, p, a) for n, l in Q.SINGLES.items() for p, a in l]
    return out


def bring(entry, p, R, yaw):
    """An entry of a model's meta, in village axes."""
    e = dict(entry)
    for f in ("p", "a", "b"):
        if f in e:
            e[f] = R @ np.asarray(e[f], float) + p
    for f in ("n", "x", "out"):
        if f in e:
            e[f] = R @ np.asarray(e[f], float)
    if "yaw" in e:
        e["yaw"] = float(e["yaw"]) + yaw
    return e


# ---------------------------------------------------------------- instances

class Groups:
    """Instances sorted by model and square, 16 floats each, as MultiMesh.buffer wants them."""

    def __init__(self):
        self.rows, self.heads = [], []
        self.count = 0
        self.loose = {}

    def one(self, key, R, o, custom):
        cell = (int(o[0] // CELL), int(o[2] // CELL))
        self.loose.setdefault((*key, cell), []).append(np.concatenate([np.column_stack([R, o]).ravel(), custom]))

    def many(self, head, rows):
        """rows: (n, 16)."""
        self.heads.append({**head, "at": self.count, "n": len(rows)})
        self.rows.append(rows)
        self.count += len(rows)

    def close(self):
        for (kind, name, variant, cell), rows in sorted(self.loose.items(), key=lambda q: str(q[0])):
            stem = name.split("_")[0].rstrip("0123456789")
            far = 60 if kind == "object" and variant == "in" else (110 if kind == "object" else RANGE.get(stem, 120))
            self.many({"kind": kind, "m": name, "v": variant, "far": far, "shadow": (kind == "object" and variant != "in") or stem in SHADOW}, np.array(rows))


def tint_code(t):
    return t * 8 / 255


# ---------------------------------------------------------------- tiles

T_WIDE, T_LONG, T_SCALE = 0.224, 0.34, 1.28
PITCH, STEP = T_WIDE * T_SCALE + 0.006, 0.205


def motif(kind, u, row, ncol):
    """Number of the tint of a tile: u = column measured from the middle of the roof, row from the eave.
    One large drawing on a calm field; two bands underline every eave."""
    k = np.zeros(len(u), int)
    if kind == "ecailles":           # wide scales, only their rims are drawn
        P = 16
        x = (u + (row // 8 % 2) * P / 2) % P - P / 2
        r = np.hypot(x, row % 8)
        k = np.where((r > 6.6) & (r < 8.2), 1, 0)
    elif kind == "losange":
        P = 20
        a = np.abs((u % P) - P / 2) + np.abs((row % P) - P / 2)
        k = np.where(np.abs(a - P / 2) < 1.05, 1, np.where(a < 2.2, 2, 0))
    elif kind == "chevron":
        a = (row + np.abs((u % 20) - 10) * 0.8) % 15
        k = np.where(a < 2, 1, np.where((a > 4) & (a < 5.1), 2, 0))
    elif kind == "bandes":
        a = row % 13
        k = np.where((a == 5) | (a == 7), 1, 0)
    elif kind == "vagues":
        a = (row + 2.6 * np.sin(u * 0.26)) % 12
        k = np.where(a < 2.2, 1, 0)
    elif kind == "spirale":
        a = (row + u / max(1, ncol) * 14) % 7
        k = np.where(a < 2.0, 1, 0)
    return np.where((row == 1) | (row == 3), 1, k)


def dress(roof, k, share, ncol):
    """Tint, tone, moss and glaze of a row of tiles."""
    tints = [int(q) for q in str(roof["t"]).split(",")]
    k = k % len(tints) if len(tints) > 1 else k * 0
    n = len(k)
    odd = rng.random(n) < 0.018                         # tiles changed over the years
    k = np.where(odd, rng.integers(0, len(tints), n), k)
    tone = np.clip(rng.normal(0.55, 0.13, n), 0.05, 1)
    moss = np.clip(0.30 * rng.random(n) + 0.45 * (1 - share) ** 2 + 0.10, 0, 1)
    glaze = np.clip(rng.normal(0.75, 0.2, n), 0.1, 1)
    return np.column_stack([tint_code(np.array(tints)[k]), tone, moss, glaze])


def stack(X, Y, Z, o, custom, sx=1.0):
    """Rows of instances from unit axes; X may be squeezed (half tiles)."""
    s = T_SCALE
    sx = np.broadcast_to(np.asarray(sx, float), (len(o),))[:, None] * s
    M = np.stack([X * sx, Y * s, Z * s, o], 2)          # (n, 3, 4): columns are the axes, then the origin
    return np.concatenate([M.reshape(len(o), 12), custom], 1)


def flat_tiles(r):
    """Tiles of one slope, from the formula of Town.slope."""
    o, x, out = (np.asarray(r[k], float) for k in ("p", "x", "out"))
    x, out = unit(x), unit(out)
    w, sag = float(r["w"]), float(r["sag"])
    P = np.array([out * a + UP * b for a, b in r["prof"]])
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    L = run[-1]
    cs, c0, c1 = zip(*[tuple(c) for c in r["clip"]])
    spot = lambda d: np.array([np.interp(d, run, P[:, k]) for k in range(3)])
    rows, n = [], int((L - 0.10) / STEP)
    for i in range(n):
        low = i * STEP - 0.06
        top = low + T_LONG * T_SCALE
        s = float(np.clip((low + top) / 2 / L, 0, 1))
        a, b = float(np.interp(s, cs, c0)), float(np.interp(s, cs, c1))
        wide = b - a
        if wide < 0.25:
            continue
        m = max(1, round(wide / PITCH))
        pitch = wide / m
        if i % 2:
            u = np.concatenate([[a + pitch * 0.25], a + pitch * np.arange(1, m), [b - pitch * 0.25]])
            sx = np.concatenate([[0.5], np.ones(m - 1), [0.5]])
        else:
            u, sx = a + pitch * (np.arange(m) + 0.5), np.ones(m)
        A, B = spot(min(top, L)), spot(max(low, 0.0))
        if low < 0:
            B = B + unit(spot(0.0) - spot(0.05)) * -low
        if top > L:
            A = A + unit(spot(L) - spot(L - 0.05)) * (top - L)
        drop = sag * (1 - (2 * u / w) ** 2)
        s0, s1 = np.clip(low / L, 0, 1), np.clip(top / L, 0, 1)
        lo = o + B + x * u[:, None] - UP * (drop * s0)[:, None]
        hi = o + A + x * u[:, None] - UP * (drop * s1)[:, None]
        down = unit(lo - hi)
        side = np.cross(np.broadcast_to(x, down.shape), down)
        side = side * np.sign(side[:, 1:2] + 1e-9)
        lift = 0.046 + rng.uniform(-0.006, 0.010, len(u))
        z = unit(down * T_LONG * T_SCALE + side * lift[:, None])
        turn = rng.normal(0, 0.012, len(u))[:, None]
        xx = np.cross(side, z)
        z = unit(z + xx * turn)
        xx = unit(np.cross(side, z))
        y = np.cross(z, xx)
        keep = rng.random(len(u)) > 0.004
        k = motif(r["pattern"], np.round((u + (pitch / 2 if i % 2 else 0)) / pitch), np.full(len(u), i), m)
        c = dress(r, k, np.full(len(u), s), m)
        if r.get("worn"):                       # nobody goes up there any more: holes, slipped tiles, moss
            keep &= ~V.fallen(r["holes"], u, (i + 0.5) * STEP / L, 0.16) & (rng.random(len(u)) > 0.035 * r["worn"])
            c[:, 2] = np.clip(c[:, 2] + 0.30 * r["worn"], 0, 1)
            slid = (rng.random(len(u)) < 0.05 * r["worn"])[:, None]
            hi = hi + z * slid * rng.uniform(0.04, 0.16, len(u))[:, None]
            z = unit(z + xx * slid * rng.normal(0, 0.12, len(u))[:, None])
            xx = unit(np.cross(side, z))
            y = np.cross(z, xx)
        rows.append(stack(xx, y, z, hi + side * 0.004, c, sx * min(1.12, pitch / (T_WIDE * T_SCALE)))[keep])
    return np.concatenate(rows) if rows else np.zeros((0, 16))


def round_tiles(r):
    """Tiles of a cone or of a many-sided spire (Town.cone)."""
    o, yaw, sides = np.asarray(r["p"], float), float(r.get("yaw", 0)), int(r["sides"])
    P = np.array([[a, b] for a, b in r["prof"]])
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    L = run[-1]
    a0, a1 = r.get("arc", (0, 1))
    rows = []
    for i in range(int((L - 0.05) / STEP)):
        low, top = i * STEP - 0.06, i * STEP - 0.06 + T_LONG * T_SCALE
        r0, h0 = (np.interp(max(low, 0), run, P[:, k]) for k in (0, 1))
        r1, h1 = (np.interp(min(top, L), run, P[:, k]) for k in (0, 1))
        if low < 0:
            d = (P[1] - P[0]) / run[1]
            r0, h0 = r0 + d[0] * low, h0 + d[1] * low
        around = 2 * math.pi * r0 * (a1 - a0)
        m = max(4, round(around / PITCH))
        a = (a0 + (np.arange(m) + 0.5 * (i % 2)) / m * (a1 - a0)) * 2 * math.pi
        f = 1.0
        if sides:
            q = 2 * math.pi / sides
            f = math.cos(q / 2) / np.cos((a % q) - q / 2)
        n = np.stack([np.sin(a + yaw), 0 * a, np.cos(a + yaw)], 1)
        lo = o + n * (r0 * f * np.ones(m))[:, None] + UP * h0
        hi = o + n * (max(r1, 0.005) * f * np.ones(m))[:, None] + UP * h1
        down = unit(lo - hi)
        flat = np.stack([np.cos(a + yaw), 0 * a, -np.sin(a + yaw)], 1)
        side = unit(np.cross(down, flat))
        side = side * np.sign(np.sum(side * (n + UP * 0.3), 1, keepdims=True))
        z = unit(down * T_LONG * T_SCALE + side * (0.046 + rng.uniform(-0.006, 0.010, m))[:, None])
        xx = unit(np.cross(side, z))
        y = np.cross(z, xx)
        k = motif(r["pattern"], np.arange(m), np.full(m, i), m)
        rows.append(stack(xx, y, z, hi + side * 0.004, dress(r, k, np.full(m, (low + top) / 2 / L), m), np.full(m, max(0.25, (around / m) / (T_WIDE * T_SCALE)))))
    return np.concatenate(rows) if rows else np.zeros((0, 16))


# ---------------------------------------------------------------- light

def lamplight(lamps, walls, zone=ZONE, folder="village"):
    """Two pictures: strength (root), direction, height of the lanterns, each stopped by the walls it meets."""
    from embreex import rtcore_scene as rtcs
    from embreex.mesh_construction import TriangleMesh
    from PIL import Image
    scene = rtcs.EmbreeScene()
    TriangleMesh(scene, walls.astype(np.float32))
    x0, z0, x1, z1 = zone
    w, h = int((x1 - x0) * GRAIN), int((z1 - z0) * GRAIN)
    for which in (0, 1):
        g_, e_, s_, t_ = (np.zeros((h, w)) for _ in range(4))
        for l in lamps:
            if int(l["inside"]) != which:
                continue
            p, reach = l["p"], REACH[which]
            i0, i1 = max(0, int((p[0] - reach - x0) * GRAIN)), min(w, int((p[0] + reach - x0) * GRAIN) + 1)
            j0, j1 = max(0, int((p[2] - reach - z0) * GRAIN)), min(h, int((p[2] + reach - z0) * GRAIN) + 1)
            if i0 >= i1 or j0 >= j1:
                continue
            gx, gz = np.meshgrid(x0 + (np.arange(i0, i1) + 0.5) / GRAIN, z0 + (np.arange(j0, j1) + 0.5) / GRAIN)
            dx, dz = p[0] - gx, p[2] - gz
            d2 = dx * dx + dz * dz
            g = l["e"] * np.clip(1 - d2 / reach ** 2, 0, None) ** 2 / (0.7 + d2 * 0.55)
            seen = np.zeros(g.shape)
            # Rays leave from three heights of the place that receives, so that a balcony or a table does not black it out.
            for drop in (0.35, 1.2, 2.2):
                a = np.stack([gx, np.full(gx.shape, p[1] - drop), gz], -1).reshape(-1, 3)
                v = p - a
                far = np.linalg.norm(v, axis=1)
                hit = scene.run(a.astype(np.float32), (v / far[:, None]).astype(np.float32), query="DISTANCE")
                seen += (hit > far - 0.25).reshape(g.shape) / 3
            g = g * seen
            n = np.sqrt(d2 + 0.09)
            box = np.s_[j0:j1, i0:i1]
            g_[box] += g
            e_[box] += g * dx / n
            s_[box] += g * dz / n
            t_[box] += g * p[1]
        soft = lambda a: (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5
        g_, e_, s_, t_ = (soft(a) for a in (g_, e_, s_, t_))
        k = np.maximum(g_, 1e-4)
        dark = g_ < 1e-3
        px = np.stack([np.sqrt(np.clip(g_, 0, 4) / 4), np.where(dark, 0.5, e_ / k * 0.5 + 0.5), np.where(dark, 0.5, s_ / k * 0.5 + 0.5), np.where(dark, 0.36, (t_ / k + 4) / 16)], -1)
        path = GAME / "tex" / folder / f"lampes_{which}.webp"
        Image.fromarray((np.clip(px, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(path, lossless=True, exact=True, method=6)
        print(f"  {path.name} : {w} x {h}, {path.stat().st_size // 1024} Ko, fort {g_.max():.2f}")


# ---------------------------------------------------------------- inhabitants

def folk():
    """Where each of them works, and what they are doing there. Yaw: 0 looks towards +z."""
    def at(house, x, z, turn=0.0, y=0.03):
        return local(house, x, y, z), Q.PLACED[house][1] + turn

    def quay(side, *stops):
        return [bank(z, side * d, QUAY)[0] for z, d in stops]
    p = {
        "mira": (*at("simples", -2.6, 1.15, 0.35, 0.0), "arroser", []),
        "basile": (*at("forge", 1.0, -4.72, 0.0, 0.33), "marteler", []),
        "anouk": (*at("cartes", 0.15, -5.60, 0.0, 0.38), "tracer", []),
        "eloi": (*at("veillee", -9.0, 3.6, -0.4, 0.0), "balayer", []),
        "salome": (*at("bibliotheque", -2.2, -7.3, 0.35, 0.08), "lire", []),
        "tao": (bank(Q.TIMBER + 0.4, 1.0, QUAY + 1.10)[0] + vec(0, 0.0, 0.55), math.pi + 0.25, "jouer", []),
    }
    out = {k: {"at": q, "yaw": a, "job": j, "path": t} for k, (q, a, j, t) in p.items()}
    walk = quay(-1, (424.5, 9.4), (433.5, 9.6), (441.8, 9.9), (450.5, 9.6), (455.0, 9.7), (463.0, 9.7), (470.0, 9.2))
    out["sol"] = {"at": walk[0], "yaw": 0.0, "job": "porter_lettres", "path": walk}
    walk = quay(1, (468.0, 9.2), (456.6, 9.4), (447.0, 9.8), (440.0, 10.4), (434.5, 10.2), (424.4, 9.8))
    out["lison"] = {"at": walk[0], "yaw": 0.0, "job": "porter_panier", "path": walk}
    return out


def paving(step=2.0):
    """Rectangles (x, z, width, depth) inside the paved ground: nothing takes root there."""
    import shapely
    body = Q.paved()[0].buffer(-0.35)
    x0, y0, x1, y1 = body.bounds
    out, last = [], {}
    for z in np.arange(-y1, -y0, step):
        row = {}
        run = None
        for x in np.arange(x0, x1 + step, step):
            ok = body.contains(shapely.box(x, -z - step, x + step, -z))
            if ok:
                run = [x, x + step] if run is None else [run[0], x + step]
            elif run:
                row[tuple(run)] = z
                run = None
        for r in row:
            if r in last:
                last[r][3] += step
                row[r] = last[r]
            else:
                row[r] = [r[0], z, r[1] - r[0], step]
                out.append(row[r])
        last = row
    return out


# ---------------------------------------------------------------- everything together

def main():
    groups, lamps, marks, smoke, anchors, climb, blocks, walls, extra, ivy = Groups(), [], [], [], [], [], [], [], [], []
    tiles = 0
    for name, p, yaw in placed():
        meta, solid = raw(name)
        R = rot(UP, yaw)
        if solid is not None:
            walls.append(solid @ R.T + p)
        for e in meta.get("parts", []):
            e = bring(e, p, R, yaw)
            m, _, v = e["m"].partition("@")
            groups.one(("part", m, v), rot(UP, e["yaw"]) * e["s"], e["p"], [tint_code(e["t"]), rng.random(), 0, 1])
            _, own = raw(m)
            if own is not None:
                extra.append(own * e["s"] @ rot(UP, e["yaw"]).T + e["p"])
        for e in meta.get("props", []):
            e = bring(e, p, R, yaw)
            if e.get("on"):
                e["p"] = e["p"] + UP * raw(e["on"], OBJECTS)[0]["high"][1]
            if not e["m"].startswith("caisse_") and (OBJECTS / (e["m"] + ".json")).exists():
                low = raw(e["m"], OBJECTS)[0]["low"][1]
                if abs(low) > 0.02:
                    print(f"  {e['m']} : base à {low:.2f} m")
            groups.one(("object", e["m"], "in" if e["inside"] else ""), rot(UP, e["yaw"]) * e["s"], e["p"], [0, rng.random(), 0, 1])
            if e["solid"] > 0:
                blocks.append([e["m"], *[round(float(q), 3) for q in e["p"]], round(e["yaw"], 4), e["s"], e["solid"]])
        for e in meta.get("roofs", []):
            e = bring(e, p, R, yaw)
            rows = round_tiles(e) if e.get("round") else flat_tiles(e)
            tiles += len(rows)
            if len(rows):
                groups.many({"kind": "part", "m": "tuile", "v": "", "far": RANGE["tuile"], "shadow": False}, rows)
        lamps += [bring(e, p, R, yaw) for e in meta.get("lamps", [])]
        marks += [{**bring(e, p, R, yaw), "in": name} for e in meta.get("marks", [])]
        smoke += [bring(e, p, R, yaw)["p"] for e in meta.get("smoke", [])]
        anchors += [bring(e, p, R, yaw)["p"] for e in meta.get("anchors", [])]
        climb += [bring(e, p, R, yaw) for e in meta.get("climb", [])]
        ivy += [bring(e, p, R, yaw) for e in meta.get("ivy", [])]
    for z, d in ((352, -3.2), (358, 2.9), (364, -3.6), (421.5, 4.2), (446, -4.2), (476, 3.9), (483, 2.6), (491, -1.5), (495, 3.4), (499, -3.0)):
        groups.one(("part", "nenuphar", ""), rot(UP, z * 1.7), bank(z, d, WATER + 0.01)[0], [0, rng.random(), 0, 1])
    groups.close()
    rows = np.concatenate(groups.rows)
    # Rounded numbers compress twice as well; a third of a millimetre is not missed.
    rows[:, :12] = np.round(rows[:, :12] * 3072) / 3072
    rows[:, 12:] = np.round(rows[:, 12:] * 255) / 255
    solid = np.round(np.concatenate(extra), 2) if extra else np.zeros((0, 3, 3))
    data = rows.astype(np.float32).tobytes() + solid.astype(np.float32).tobytes()
    pack = zlib.compress(data, 9)
    out = GAME / "models" / "village"
    out.mkdir(parents=True, exist_ok=True)
    (out / "pose.bin").write_bytes(pack)
    print(f"{len(rows)} instances dont {tiles} tuiles, {len(solid)} triangles d'appui, pose.bin {len(pack) / 1e6:.2f} Mo")
    lamplight(lamps, np.concatenate(walls + ([solid] if len(solid) else [])))

    def flat(v):
        if isinstance(v, np.ndarray):
            return [round(float(q), 4) for q in v]
        if isinstance(v, (float, np.floating)):
            return round(float(v), 4)
        if isinstance(v, dict):
            return {k: flat(q) for k, q in v.items()}
        if isinstance(v, (list, tuple)):
            return [flat(q) for q in v]
        return int(v) if isinstance(v, np.integer) else v
    boats = ((399.0, -3.9, 0.05, 1.0, "PETROL"), (406.6, 3.7, 3.2, 1.0, "MADDER"), (427.0, -4.0, 3.1, 0.95, "HONEY"), (442.0, 3.9, 0.1, 1.05, "FIR"), (461.0, -3.8, 0.0, 1.0, "CREAM"), (481.0, 3.4, 0.2, 1.0, "AZURE"))
    height = {"cartes": 9.6, "simples": 9.4, "bibliotheque": 11.4, "veillee": 10.9, "marees": 10.3, "lutherie": 11.8, "forge": 10.2, "poste": 13.0, "taillerie": 11.0, "etoiles": 10.0}
    doc = {
        "size": len(data), "instances": len(rows), "groups": groups.heads,
        "axis": [[round(Q.axis(z) - CENTER[0], 3), z - CENTER[1]] for z in range(336, 512, 3)],
        "models": [[q, *p, a] for n, p, a in placed() for q in (n, n + "_in") if q == n or (RAW / (q + ".json")).exists()],
        "wheel": [*Q.PLACED["roue"][0], Q.PLACED["roue"][1]],
        # x, z, yaw, width, depth, how far the middle is from the origin of the model.
        "footprints": [[*Q.PLACED[n][0][[0, 2]], Q.PLACED[n][1], w + 1.2, d + 1.6, 0.4 - d / 2] for n, (_, _, w, d) in Q.HOUSES.items()]
        + [[*Q.PLACED[n][0][[0, 2]], Q.PLACED[n][1], w, d, o] for n, w, d, o in (("orangerie", 9.8, 17.0, 0.4), ("lavoir", 8.0, 6.4, 0.0), ("tram", 3.6, 11.0, -0.3), ("puits", 4.6, 4.6, 0.0), ("tableau", 6.0, 2.4, 0.0), ("brasero", 6.4, 6.4, 0.0))],
        "paving": paving(),
        "skyline": [[*Q.PLACED[n][0], Q.PLACED[n][1], w - 1.0, d - 1.0, height[n]] for n, (_, _, w, d) in Q.HOUSES.items()],
        "zone": list(ZONE), "lamps": [[*e["p"], e["e"], int(e["inside"]) + int(e.get("hue") == "feu")] for e in lamps], "marks": marks, "smoke": smoke, "anchors": anchors,
        "climb": [{k: e[k] for k in ("p", "n", "x", "w", "h")} for e in climb], "ivy": ivy, "blocks": blocks, "people": folk(),
        "boats": [{"at": bank(z, d, WATER)[0], "yaw": bank(z, 1)[1] + math.pi / 2 + a, "s": s, "tint": getattr(V, t)} for z, d, a, s, t in boats],
    }
    path = out / "plan.json"
    path.write_text(json.dumps(flat(doc), separators=(",", ":"), ensure_ascii=False), "utf-8")
    kinds = sorted({q["kind"] for q in marks})
    print(f"plan.json {path.stat().st_size // 1024} Ko, {len(groups.heads)} groupes, {len(lamps)} lampes, repères {kinds}")
    for need in ("board", "forge", "chest", "rack", "tent", "kitchen", "herbs", "maps", "library", "relique", "vue_beffroi", "vue_poste", "roue", "cadran"):
        if need not in kinds:
            sys.exit(f"ECHEC : repère absent {need}")


if __name__ == "__main__":
    main()
