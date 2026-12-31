"""Traces of the great beasts, for plus/pistes.gd: one sheet of footprints and one scarred bark per species.
python pistes.py [species ...]        (numpy, scipy, pillow)
tex/pistes/pas_<species>.jpg     3.4 m of churned earth, the beast going up:  normal x, normal y, height
tex/pistes/tronc_<species>.jpg   one turn (2.5 m) by 3 m of trunk, from the ground up:  normal x, normal y, height
The height is 0.5 where nothing touched the bark, lower in the scars (fresh wood below 0.36)."""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "VesperGodot", "friches", "tex", "pistes")
N = 1024
SPAN = 3.4            # metres of a sheet of prints
DEEP = 0.21           # metres from the lowest to the highest point of a sheet
TURN, TALL = 2.5, 3.0
BITE = 0.12           # the same for a trunk
KINDS = ["broussard", "verrelame", "couronne", "vouivre", "mange_pierre", "porte_epave", "braisard"]
TAU = np.pi * 2


def noise(shape, cells, rng, wrap=False, octaves=4, gain=0.5):
    """Smooth noise in -1..1, `cells` patches across the first octave (x may wrap)."""
    h, w = shape
    out, amp, total = np.zeros(shape), 1.0, 0.0
    for o in range(octaves):
        cy, cx = max(2, int(cells * h / w * 2 ** o)), max(2, int(cells * 2 ** o))
        g = rng.uniform(-1, 1, (cy + 3, cx + (0 if wrap else 3)))
        y, x = np.linspace(0, cy, h, endpoint=False) + 1, np.linspace(0, cx, w, endpoint=False) + (0 if wrap else 1)
        yy, xx = np.meshgrid(y, x, indexing="ij")
        out += amp * nd.map_coordinates(g, [yy, xx], order=3, mode="grid-wrap" if wrap else "nearest")
        total += amp
        amp *= gain
    return out / total


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ellipse(X, Y, cx, cy, rx, ry, a=0.0, point=0.0):
    """Signed distance (roughly metres, negative inside) to an ellipse turned by `a`; `point` sharpens its far end."""
    c, s = np.cos(a), np.sin(a)
    x, y = (X - cx) * c + (Y - cy) * s, -(X - cx) * s + (Y - cy) * c
    r = rx * (1.0 - point * np.clip(y / ry, -1, 1))
    return (np.sqrt((x / r) ** 2 + (y / ry) ** 2) - 1.0) * np.minimum(rx, ry)


def groove(X, Y, pts, wide):
    """Distance to a broken line, minus its width (which may taper)."""
    best = np.full(X.shape, 9.0)
    pts = np.array(pts, float)
    n = len(pts) - 1
    for i in range(n):
        a, b = pts[i], pts[i + 1]
        d = b - a
        t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / max(d @ d, 1e-9), 0, 1)
        w = wide if np.isscalar(wide) else np.interp((i + t) / n, np.linspace(0, 1, len(wide)), wide)
        best = np.minimum(best, np.hypot(X - a[0] - d[0] * t, Y - a[1] - d[1] * t) - w)
    return best


# ---------------------------------------------------------------- feet: signed distance in metres, toes towards +y

def hoof(x, y, s, gap=0.055, claws=True):
    """Two halves side by side, pointed ahead, and the two small ones behind."""
    d = np.minimum(ellipse(x, y, -0.14 * s, 0.02 * s, 0.125 * s, 0.34 * s, -0.10, 0.35), ellipse(x, y, 0.14 * s, 0.02 * s, 0.125 * s, 0.34 * s, 0.10, 0.35))
    d = np.maximum(d, gap * 0.35 * s - np.abs(x))
    if claws:
        d = np.minimum(d, np.minimum(ellipse(x, y, -0.19 * s, -0.42 * s, 0.05 * s, 0.075 * s, 0.4), ellipse(x, y, 0.19 * s, -0.42 * s, 0.05 * s, 0.075 * s, -0.4)))
    return d


def paw(x, y, s):
    d = np.minimum(ellipse(x, y, 0, -0.10 * s, 0.20 * s, 0.15 * s), ellipse(x, y, 0, -0.17 * s, 0.24 * s, 0.10 * s))
    for k, (u, v, a) in enumerate([(-0.27, 0.10, 0.45), (-0.10, 0.25, 0.12), (0.10, 0.25, -0.12), (0.27, 0.10, -0.45)]):
        d = np.minimum(d, ellipse(x, y, u * s, v * s, 0.072 * s, 0.115 * s, a))
        t = np.array([u * s - np.sin(a) * 0.17 * s, v * s + np.cos(a) * 0.17 * s])
        d = np.minimum(d, groove(x, y, [t, t + np.array([-np.sin(a), np.cos(a)]) * 0.13 * s], [0.026 * s, 0.004 * s]))
    return d


def talon(x, y, s):
    d = ellipse(x, y, 0, 0, 0.12 * s, 0.13 * s)
    for a, l in ((0.62, 0.52), (0.0, 0.66), (-0.62, 0.52), (np.pi + 0.25, 0.34)):
        u = np.array([-np.sin(a), np.cos(a)])
        side = np.array([u[1], -u[0]])
        p = [u * 0.05 * s, u * l * 0.5 * s + side * 0.02 * s, u * l * s, u * (l + 0.2) * s - side * 0.015 * s]
        d = np.minimum(d, groove(x, y, p, [0.075 * s, 0.062 * s, 0.05 * s, 0.006 * s]))
    return d


def mole(x, y, s):
    d = ellipse(x, y, 0, -0.06 * s, 0.30 * s, 0.30 * s)
    for a in (-0.95, -0.48, 0.0, 0.48, 0.95):
        u = np.array([-np.sin(a), np.cos(a)])
        d = np.minimum(d, groove(x, y, [u * 0.24 * s, u * 0.40 * s, u * 0.56 * s], [0.075 * s, 0.062 * s, 0.03 * s]))
    return d


def spike(x, y, s):
    return np.minimum(ellipse(x, y, 0, 0, 0.075 * s, 0.17 * s, 0.0, 0.5), groove(x, y, [(0, -0.12 * s), (0.03 * s, -0.38 * s)], [0.03 * s, 0.004 * s]))


def lizard(x, y, s):
    d = ellipse(x, y, 0, -0.05 * s, 0.17 * s, 0.22 * s)
    for a, l in ((1.15, 0.36), (0.55, 0.50), (0.05, 0.56), (-0.45, 0.50), (-1.05, 0.34)):
        u = np.array([-np.sin(a), np.cos(a)])
        d = np.minimum(d, groove(x, y, [u * 0.08 * s, u * l * 0.7 * s, u * l * s, u * (l + 0.12) * s], [0.07 * s, 0.048 * s, 0.052 * s, 0.006 * s]))
    return d


def prints(kind, rng):
    """[(foot, x, y, turn, size, depth)] and a list of drags [(points, width, depth)]."""
    if kind == "broussard":
        return [(hoof, -0.46, -1.10, 0.08, 0.64, 0.95), (hoof, 0.44, -0.62, -0.10, 0.70, 1.0), (hoof, -0.42, 0.16, 0.05, 0.70, 1.0), (hoof, 0.48, 0.66, -0.12, 0.64, 0.95), (hoof, -0.44, 1.20, 0.06, 0.66, 0.9)], []
    if kind == "verrelame":
        return [(paw, -0.30, -1.12, 0.05, 0.60, 0.8), (paw, 0.30, -0.70, -0.08, 0.62, 0.85), (paw, -0.32, 0.18, 0.10, 0.62, 0.95), (paw, 0.26, 0.42, -0.05, 0.62, 1.0)], [([(0.75, -1.2), (0.86, -0.2), (0.70, 0.9)], [0.004, 0.018, 0.002], 0.5)]
    if kind == "couronne":
        return [(hoof, -0.24, -1.12, 0.04, 0.54, 0.9), (hoof, 0.26, -0.56, -0.05, 0.54, 0.9), (hoof, -0.26, 0.08, 0.06, 0.54, 0.9), (hoof, 0.24, 0.66, -0.04, 0.54, 0.9), (hoof, -0.25, 1.22, 0.05, 0.54, 0.85)], []
    if kind == "vouivre":
        return [(talon, -0.48, -0.66, 0.16, 0.98, 1.0), (talon, 0.50, 0.30, -0.12, 0.98, 1.0)], [([(1.1, -1.1), (1.0, -0.6)], [0.05, 0.02], 0.7), ([(-1.12, 0.45), (-1.02, 0.95)], [0.05, 0.02], 0.7)]
    if kind == "mange_pierre":
        return [(mole, -0.66, -0.86, 0.16, 0.80, 0.95), (mole, 0.66, -0.20, -0.16, 0.80, 1.0), (mole, -0.62, 0.50, 0.12, 0.78, 0.95), (mole, 0.64, 1.10, -0.12, 0.78, 0.9)], [([(0.0, -1.6), (0.05, -0.4), (-0.04, 0.6), (0.0, 1.6)], 0.20, 0.42)]
    if kind == "porte_epave":
        out = []
        for i in range(4):
            y = -1.05 + i * 0.68
            for side in (-1, 1):
                out.append((spike, side * (0.72 + 0.10 * (i % 2)), y + side * 0.14, -side * 0.55, 1.0, 1.0))
                out.append((spike, side * (1.10 - 0.08 * (i % 2)), y + 0.22 - side * 0.1, -side * 0.75, 0.85, 0.85))
        return out, [([(-0.12, -1.6), (-0.02, 0.0), (-0.10, 1.6)], [0.30, 0.34, 0.30], 0.35)]
    return [(lizard, -0.62, -0.96, 0.22, 0.86, 0.9), (lizard, 0.62, -0.36, -0.22, 0.88, 0.95), (lizard, -0.60, 0.36, 0.20, 0.88, 0.9), (lizard, 0.64, 0.98, -0.2, 0.86, 0.85)], [([(0.10, -1.6), (-0.16, -0.8), (0.14, 0.0), (-0.14, 0.8), (0.08, 1.6)], [0.12, 0.14, 0.12, 0.14, 0.12], 0.5)]


def normals(h, step, wrap=False):
    """Slopes of a height in metres; +y goes up the picture."""
    mode = "wrap" if wrap else "nearest"
    gx = nd.correlate1d(h, [-0.5, 0, 0.5], axis=1, mode=mode) / step
    gy = -nd.correlate1d(h, [-0.5, 0, 0.5], axis=0, mode="nearest") / step
    k = 1.0 / np.sqrt(gx ** 2 + gy ** 2 + 1)
    return -gx * k, -gy * k


def save(name, h, step, deep, wrap=False):
    """h: metres, 0 at mid-range."""
    nx, ny = normals(h, step, wrap)
    v = np.clip(h / deep + 0.5, 0, 1)
    a = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, v], -1)
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name + ".jpg")
    Image.fromarray((a * 255 + 0.5).astype(np.uint8)).save(p, quality=90, subsampling=0, optimize=True)
    print(name, os.path.getsize(p) // 1024, "Ko", "h %.3f..%.3f" % (h.min(), h.max()))


def sheet(kind):
    rng = np.random.default_rng(KINDS.index(kind) + 5)
    u = (np.arange(N) + 0.5) / N * SPAN - SPAN / 2
    X, Y = np.meshgrid(u, -u)                       # picture row 0 is ahead of the beast
    warp = noise((N, N), 14, rng), noise((N, N), 14, rng)
    x0, y0 = X + warp[0] * 0.016, Y + warp[1] * 0.016
    slow = noise((N, N), 3, rng, octaves=2)
    feet, drags = prints(kind, rng)
    # Earth thrown up in clods, then everything the beast presses into it.
    clods = noise((N, N), 26, rng, octaves=4, gain=0.6)
    cells = nd.gaussian_filter(rng.uniform(0, 1, (N, N)), 5)
    cells = (cells - cells.mean()) / cells.std()
    ground = 0.030 + 0.012 * noise((N, N), 5, rng) + 0.010 * clods + 0.004 * np.clip(cells, -1.5, 2.5)
    press, rim, crack = np.zeros((N, N)), np.zeros((N, N)), np.zeros((N, N))
    ray = noise((N, N), 9, rng, octaves=5, gain=0.7)
    for foot, fx, fy, a, s, k in feet:
        c, sn = np.cos(a), np.sin(a)
        x, y = (x0 - fx) * c + (y0 - fy) * sn, -(x0 - fx) * sn + (y0 - fy) * c
        d = foot(x, y, s)
        inside = smooth(0.012, -0.045, d)
        toe = 1.0 + 0.35 * np.clip(y / (0.5 * s), -1, 1)      # the weight rolls to the toes
        press = np.maximum(press, inside * k * toe)
        rim = np.maximum(rim, np.exp(-((d - 0.045) / 0.040) ** 2) * k * (0.75 + 0.5 * warp[0]) * (1.0 + 0.35 * np.clip(-y / (0.5 * s), -1, 1)))
        crack = np.maximum(crack, np.exp(-(ray / 0.035) ** 2) * smooth(0.24, 0.05, d) * smooth(-0.01, 0.02, d))
    for pts, wide, k in drags:
        d = groove(x0 + slow * 0.11, y0, pts, wide) + warp[1] * 0.03
        press = np.maximum(press, smooth(0.015, -0.05, d) * k)
        rim = np.maximum(rim, np.exp(-((d - 0.04) / 0.035) ** 2) * k * 0.7)
    grain = 0.0016 * noise((N, N), 90, rng, octaves=3, gain=0.8)
    h = ground * (1 - 0.80 * np.clip(press, 0, 1)) + 0.036 * rim * (1 + 0.5 * clods) - 0.078 * press - 0.016 * crack + grain * (1 - 0.5 * press)
    h = nd.gaussian_filter(h, 0.8)
    save("pas_" + kind, h, SPAN / N, DEEP)


# ---------------------------------------------------------------- barks

def bark(rng):
    """Furrowed bark of an old tree, metres, 0 on the ridges."""
    w = noise((N, N), 7, rng, wrap=True, octaves=4)
    X, Y = np.meshgrid(np.linspace(0, 1, N, endpoint=False), np.linspace(1, 0, N))
    out = np.zeros((N, N))
    for cells, amp in ((17, 1.0), (34, 0.5)):
        x = X * cells + w * 1.3 + 0.9 * np.sin(Y * TAU * 1.2 + X * TAU)
        f = np.abs(((x % 1.0) - 0.5) * 2)
        out += amp * smooth(0.55, 1.0, f)
    plates = noise((N, N), 24, rng, wrap=True, octaves=3)
    return -0.013 * np.clip(out, 0, 1.2) - 0.005 * smooth(0.25, 0.5, np.abs(plates)) + 0.002 * noise((N, N), 70, rng, wrap=True, octaves=3)


def trunk(kind):
    rng = np.random.default_rng(KINDS.index(kind) + 41)
    u, v = (np.arange(N) + 0.5) / N * TURN - TURN / 2, (N - np.arange(N) - 0.5) / N * TALL
    X, Y = np.meshgrid(u, v)                        # the scars face x = 0
    base = bark(rng)
    fibre = nd.gaussian_filter1d(noise((N, N), 150, rng, wrap=True, octaves=2), 26, axis=0)
    fibre = fibre / fibre.std() * 0.0016
    w = noise((N, N), 18, rng, wrap=True)
    x, y = X + w * 0.012, Y + noise((N, N), 18, rng, wrap=True) * 0.012
    cut, burr = np.zeros((N, N)), np.zeros((N, N))        # share of the depth taken, lifted edges

    def carve(d, k, edge=0.012, lift=0.5):
        nonlocal cut, burr
        cut = np.maximum(cut, smooth(edge, -edge * 1.6, d) * k)
        burr = np.maximum(burr, np.exp(-((d - edge * 1.6) / (edge * 1.1)) ** 2) * lift * k)

    if kind == "broussard":              # tusks driven up from below, over a flank rubbed smooth
        carve(ellipse(x, y, 0.0, 1.15, 0.42, 0.50) + w * 0.10, 0.36, 0.05, 0.2)
        for cx, cy, l, lean in ((-0.22, 0.62, 0.95, 0.10), (0.20, 0.55, 1.10, -0.06), (-0.36, 0.95, 0.60, 0.18), (0.38, 1.05, 0.62, -0.20)):
            t = np.linspace(0, 1, 6)
            carve(groove(x, y, np.stack([cx + lean * t ** 2 * l, cy + l * t], 1), [0.052, 0.062, 0.05, 0.036, 0.02, 0.003]), 1.0)
    elif kind == "verrelame":            # five thin blades, twice, high up
        for cx, cy, a, n in ((-0.10, 2.30, -0.42, 5), (0.22, 1.72, -0.55, 4)):
            for i in range(n):
                ox = cx + (i - (n - 1) / 2) * 0.115
                l = 0.95 - 0.12 * abs(i - (n - 1) / 2)
                t = np.linspace(0, 1, 6)
                carve(groove(x, y, np.stack([ox + np.sin(a) * l * (0.5 - t) + 0.05 * np.sin(t * np.pi), cy + np.cos(a) * l * (0.5 - t) + 0.03 * i], 1), [0.004, 0.017, 0.021, 0.019, 0.012, 0.002]), 0.95, 0.007, 0.6)
    elif kind == "couronne":             # antlers rubbed for weeks: the bark hangs in ribbons
        strip = np.abs(((x * 11 + 0.25 * np.sin(y * 5)) % 1.0) - 0.5) * 2
        zone = smooth(0.55, 0.30, np.abs(x + 0.08 * np.sin(y * 3))) * smooth(0.95, 1.3, y + 0.15 * w) * smooth(2.95, 2.45, y + 0.35 * w)
        keep = smooth(0.62, 0.86, strip + 0.45 * noise((N, N), 9, rng, wrap=True))
        cut = np.maximum(cut, zone * (1 - keep) * 0.62)
        burr = np.maximum(burr, zone * keep * 0.75)
        for i in range(9):
            cx = rng.uniform(-0.36, 0.36); cy = rng.uniform(1.4, 2.4)
            carve(groove(x, y, [(cx, cy), (cx + rng.uniform(-0.05, 0.05), cy + rng.uniform(0.25, 0.5))], [0.003, 0.016, 0.003]), 0.9, 0.007)
    elif kind == "vouivre":              # lightning ran down it, and three talons closed on the top
        def bolt(p, a, l, wide, depth):
            pts = [p]
            for _ in range(7):
                a += rng.uniform(-0.5, 0.5)
                a = np.clip(a, -1.25, 1.25)
                p = (p[0] + np.sin(a) * l / 7, p[1] - np.cos(a) * l / 7)
                pts.append(p)
                if depth and rng.random() < 0.62:
                    bolt(p, a + rng.choice([-1, 1]) * rng.uniform(0.5, 1.0), l * rng.uniform(0.35, 0.55), wide * 0.5, depth - 1)
            carve(groove(x, y, pts, [wide, wide * 0.8, wide * 0.25]), 0.62 if depth < 2 else 0.95, 0.008, 0.3)
        bolt((0.05, 2.9), 0.0, 2.4, 0.022, 3)
        for cx in (-0.42, -0.02, 0.38):
            carve(groove(x, y, [(cx, 2.98), (cx + 0.03, 2.68), (cx + 0.01, 2.42)], [0.062, 0.05, 0.005]), 1.0)
    elif kind == "mange_pierre":         # mandibles closed on it, then ground their way round
        for cy, r in ((1.12, 0.50), (1.52, 0.40), (0.72, 0.42)):
            for side in (-1, 1):
                t = np.linspace(0.12, 1.25, 7)
                carve(groove(x, y, np.stack([side * r * np.sin(t) + 0.02, cy + 0.30 * np.cos(t) - 0.12], 1), [0.012, 0.045, 0.06, 0.055, 0.045, 0.028, 0.004]), 1.0, 0.014)
        cut = np.maximum(cut, smooth(0.34, 0.16, np.hypot(x / 1.1, (y - 1.05) / 1.25) + w * 0.06) * (0.55 + 0.25 * noise((N, N), 30, rng, wrap=True)))
    elif kind == "porte_epave":          # one bite of the great claw, from both sides
        for side in (-1, 1):
            t = np.linspace(0, 1, 6)
            carve(groove(x, y, np.stack([side * (0.62 - 0.50 * t), 1.42 + side * 0.10 * (1 - t) + 0.05 * np.sin(t * 9)], 1), [0.10, 0.13, 0.12, 0.09, 0.05, 0.01]), 1.0, 0.022, 0.9)
        for i in range(12):              # its teeth slipped
            cx = rng.uniform(-0.5, 0.5)
            carve(groove(x, y, [(cx, 1.30), (cx + rng.uniform(-0.03, 0.03), 1.30 - rng.uniform(0.1, 0.42))], [0.012, 0.002]), 0.8, 0.006)
    else:                                # braisard: charred in squares, the fire still in the cracks
        k = 9
        gx, gy = x * k / TURN * 2.5, y * k / 1.6
        pts = rng.uniform(0, 1, (int(TALL * k / 1.6) + 4, int(k * 2.5) + 1, 2))
        best, second = np.full((N, N), 9.0), np.full((N, N), 9.0)
        W = pts.shape[1] - 1
        gx = (x / TURN + 0.5) * W
        ix, iy = np.floor(gx).astype(int), np.floor(gy).astype(int)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                q = pts[np.clip(iy + dy + 1, 0, pts.shape[0] - 1), (ix + dx) % W]
                d = np.hypot(ix + dx + q[..., 0] - gx, iy + dy + q[..., 1] - gy)
                second = np.where(d < best, best, np.minimum(second, d))
                best = np.minimum(best, d)
        zone = smooth(2.5, 1.7, y + 0.5 * w)
        cut = zone * smooth(0.15, 0.02, second - best) * 0.95
        burr = zone * smooth(0.1, 0.5, second - best) * 0.35
    cut = np.clip(cut, 0, 1)
    h = base * (1 - np.clip(cut * 2.2, 0, 1)) + 0.010 * burr * (1 - np.clip(cut * 2, 0, 1)) - 0.056 * cut + fibre * np.clip(cut * 2, 0, 1)
    save("tronc_" + kind, nd.gaussian_filter(h, 0.7), TURN / N, BITE, True)


if __name__ == "__main__":
    for k in sys.argv[1:] or KINDS:
        sheet(k)
        trunk(k)
