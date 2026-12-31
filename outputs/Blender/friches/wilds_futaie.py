"""Great trunks of the forest of Le Berceau, stood by hand around the huts, the clearing, the chapel and
the motorway: three models, 2.2 to 3 m wide, 38 to 46 m high, crowned with the tufts of L'Arbre-mère.

    python wilds_futaie.py <raw folder>
"""
import sys

import numpy as np

from wilds_kit import Chain, Field, bark_mesh, merge, save_raw, spline, twig_mesh, unit
from wilds_mere import limb, polar

# height, girth at breast height, first limb, number of limbs, roots, seed, lean
MODELS = [(44.0, 1.45, 17.0, 11, 7, 11, 1.4), (38.0, 1.15, 13.0, 10, 6, 23, -2.0), (46.0, 1.6, 21.0, 10, 8, 37, 0.8)]


def tree(folder, i):
    H, R, first, count, nroots, seed, lean = MODELS[i]
    rng = np.random.default_rng(seed)
    ys = np.array([-2.0, 0.0, 1.5, 4.0, 10.0, H * 0.45, H * 0.7, H * 0.88, H])
    rs = R * np.array([1.9, 1.55, 1.15, 1.0, 0.92, 0.78, 0.55, 0.30, 0.10])
    t = np.clip(ys / H, 0, 1)
    pts = np.stack([lean * t ** 1.6 + 0.35 * np.sin(t * 6 + seed), ys, 0.5 * lean * t ** 2 + 0.3 * np.cos(t * 5 + seed), rs], 1)
    s = spline(pts, 0.8)
    trunk = Chain(s[:, :3], s[:, 3], blend=0.5, kind="trunk")
    at = lambda y: s[int(np.argmin(np.abs(s[:, 1] - y))), :3]
    thick, thin, tips = [], [], []
    for k in range(nroots):
        a = k * 360 / nroots + rng.uniform(-14, 14)
        L = rng.uniform(3.2, 6.0) * R / 1.3
        q = spline(np.array([[*polar(a, R * 0.55, 1.9), R * 0.42], [*polar(a, R * 1.35, 0.75), R * 0.36], [*polar(a + rng.uniform(-12, 12), R + L * 0.5, 0.08), R * 0.22], [*polar(a + rng.uniform(-22, 22), R + L, -0.55), R * 0.10]]), 0.4)
        thick.append(Chain(q[:, :3], q[:, 3], blend=0.55, kind="root"))
    # Dead stubs low down, then the living limbs.
    for k in range(3):
        y = rng.uniform(4.5, first - 1)
        q = limb(at(y), rng.uniform(0, 360), rng.uniform(5, 30), rng.uniform(0.9, 2.2) + R, 0.20, 0.09, 0, rng, step=0.5)
        thick.append(Chain(q[:, :3], q[:, 3], blend=0.25, kind="limb"))
    for k in range(count):
        u = (k + rng.uniform(0.1, 0.9)) / count
        y = first + (H - first - 1.5) * u ** 0.9
        r = float(np.interp(y, s[:, 1], s[:, 3]))
        L = (11.5 - 6.5 * u) * rng.uniform(0.8, 1.15) * R / 1.35
        deg = k * 137.5 + rng.uniform(-20, 20)
        q = limb(at(y), deg, rng.uniform(8, 26) + 26 * u, L, r * 0.52, 0.09, rng.uniform(-25, 25), rng, sag=5, step=0.9, wave=0.13, lift=14)
        thick.append(Chain(q[:, :3], q[:, 3], blend=0.45, kind="limb"))
        for j in range(4):
            i0 = min(int((0.35 + 0.2 * j) * len(q)), len(q) - 2)
            d = unit(q[i0 + 1, :3] - q[i0, :3])
            h = np.degrees(np.arctan2(d[2], d[0])) + (1 if j % 2 else -1) * rng.uniform(35, 65)
            b = limb(q[i0, :3], h, rng.uniform(5, 30), L * rng.uniform(0.28, 0.45), q[i0, 3] * 0.6, 0.035, rng.uniform(-20, 20), rng, step=0.8, wave=0.16, lift=8)
            thin.append(Chain(b[:, :3], b[:, 3], kind="twig"))
            tips.append([*b[-1, :3], rng.uniform(0.50, 0.72)])
        tips.append([*q[-1, :3], rng.uniform(0.6, 0.85)])
    tips.append([*s[-1, :3], 0.8])
    f = Field((-13, -2.2, -13), (13, H + 1, 13), 0.17)
    f.chain(trunk)
    for c in thick:
        f.chain(c)
    g = bark_mesh(f, [trunk] + thick, furrow=0.16, wave=0.5, seed=seed, ao_reach=5.0, keep=lambda c: c[:, 1] > -1.3, rays=20,
                  ground=np.array([[[-40, -0.1, -40], [40, -0.1, 40], [40, -0.1, -40]], [[-40, -0.1, -40], [-40, -0.1, 40], [40, -0.1, 40]]], float))
    save_raw(folder, f"futaie{i}", {"bark": merge([g, twig_mesh(thin, 5)])}, meta={"tips": tips, "radius": R, "height": H}, solid_triangles=2200, lod_over=1000, keep=27000)


if __name__ == "__main__":
    for i in range(3):
        tree(sys.argv[1], i)
