"""Hanging moss for the veils of the Berce-Colline: eight strips of threads, drawn one by one.
colosse_voile.py <out.webp>    RGB = light of each thread, A = coverage. 2048 x 1024, one strip = 256 px wide."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

K = 2                                   # drawn twice as large
W, H, N = 2048 * K, 1024 * K, 8
rng = np.random.default_rng(11)
cell = W // N
shade = Image.new("L", (W, H), 0)
cover = Image.new("L", (W, H), 0)
ds, dc = ImageDraw.Draw(shade), ImageDraw.Draw(cover)


def path(x, y, length, sway, seed, drift):
    r = np.random.default_rng(seed)
    n = max(6, int(length / 14))
    t = np.linspace(0, 1, n)
    a, b, c = r.uniform(-1, 1, 3)
    px = x + drift * t + sway * (a * np.sin(t * 3.1 + b * 3) * t + 0.35 * c * np.sin(t * 9 + a * 5) * t + 0.12 * np.sin(t * 27 + c * 9))
    return px, y + t * length


def thread(px, py, lum, width):
    k = int(rng.integers(997))
    n = len(px)
    for i in range(n - 1):
        w = max(1, int(round(width * (1 - 0.75 * i / n))))
        l = int(np.clip(lum * (0.86 + 0.28 * (((i + k) * 7919) % 13) / 13) * (0.72 + 0.4 * i / n), 8, 255))
        p = [(px[i], py[i]), (px[i + 1], py[i + 1])]
        ds.line(p, fill=l, width=w)
        dc.line(p, fill=255, width=w)


for k in range(N):
    x0 = (k + 0.5) * cell
    bundles = rng.integers(5, 8)
    tips = rng.uniform(0.45, 1.0, bundles)
    tips[rng.integers(bundles)] = 0.985
    where = np.sort(rng.uniform(-0.36, 0.36, bundles)) * cell
    # From the back (dark) to the front (light).
    jobs = []
    for b in range(bundles):
        for q in range(int(105 * (0.5 + tips[b] * 0.6))):
            far = rng.random()
            length = tips[b] * H * (rng.beta(3.2, 1.5) if q else 1.0)
            jobs.append((far, b, where[b] + rng.normal(0, 0.052) * cell, length))
    jobs.sort(key=lambda j: j[0])
    for far, b, x, length in jobs:
        gather = where[b] * 0.35 - (x - where[b]) * 0.75
        top = abs(rng.normal(0, 0.045)) * H - 4
        px, py = path(x0 + x, top, max(length - top, 60), cell * 0.10, int(rng.integers(1 << 30)), gather)
        px = x0 + (px - x0) * (0.42 + 0.58 * np.clip(py / (0.20 * H), 0, 1) ** 0.6)        # gathered where it hangs from
        px = np.clip(px, x0 - cell * 0.47, x0 + cell * 0.47)
        lum = 60 + 150 * far * rng.uniform(0.75, 1.1)
        thread(px, py, lum, 4.2)
        # Side rootlets and tufts that hang from it.
        for _ in range(int(length / H * 26)):
            i = int(rng.integers(1, len(px)))
            ln = rng.uniform(18, 95) * K * 0.5 * (1.2 - i / len(px))
            sx = rng.normal(0, 1) * ln * 0.42
            qx, qy = path(px[i], py[i], ln, 4 * K, int(rng.integers(1 << 30)), sx)
            thread(np.clip(qx, x0 - cell * 0.48, x0 + cell * 0.48), qy, lum * rng.uniform(0.8, 1.25), 2.6)

a = cover.resize((W // K, H // K), Image.LANCZOS)
s = shade.resize((W // K, H // K), Image.LANCZOS)
A = np.asarray(a, float) / 255
L = np.asarray(s, float) / 255
A = np.clip(A * 1.15, 0, 1)
L = np.where(A > 0.02, L / np.maximum(np.asarray(a, float) / 255, 0.02), 0)
idx = ndimage.distance_transform_edt(A < 0.25, return_distances=False, return_indices=True)
L = L[tuple(idx)]
L = np.clip(L, 0, 1)
hue = ndimage.gaussian_filter(rng.normal(size=L.shape), (90, 14)); hue /= hue.std()
rgb = np.stack([L * (0.60 + 0.045 * np.clip(hue, -1, 1)), L * 0.72, L * (0.34 - 0.03 * np.clip(hue, -1, 1))], -1)
out = np.dstack([np.clip(rgb, 0, 1), A])
Image.fromarray((out * 255 + 0.5).astype(np.uint8), "RGBA").save(sys.argv[1], quality=88, exact=True)
print("voile:", out.shape, "couverture", A.mean(0).reshape(N, -1).mean(1).round(2), "par hauteur", A.reshape(16, -1).mean(1).round(2))
