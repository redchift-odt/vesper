"""Plants of the greenhouses that the engine's flora does not grow: palms, citrus trees, tree ferns.
Leaves use sites/wilds/canopy.gdshader (COLOR: r light, g sway, b random, a tip), wood trunk.gdshader."""
import numpy as np

from ruinlib import UP, noise, unit, vec
from wilds_kit import TAU, Chain, bough, merge, spline, twig_mesh


def frond(base, out, length, rise, droop, width, half, rng, light=1.0, nv=9, fold=0.22, twist=0.0):
    """A feathered leaf bent by its own weight: leaves along `out`, `rise` degrees above the horizon.
    half: cell of the picture, 0 and 1 fronds, 2 banana, 3 monstera."""
    t = np.linspace(0, 1, nv + 1)
    a = np.radians(rise - droop * t ** 1.35)
    step = length / nv
    out = unit(vec(out[0], 0, out[2]))
    side = np.cross(UP, out)
    p, pts, dirs = np.asarray(base, float).copy(), [], []
    for k in range(nv + 1):
        d = out * np.cos(a[k]) + UP * np.sin(a[k]) + side * twist * t[k]
        pts.append(p.copy())
        dirs.append(unit(d))
        p = p + unit(d) * step
    pts, dirs = np.array(pts), np.array(dirs)
    up = unit(np.cross(dirs, side))
    up *= np.sign(up[:, 1:2] + 1e-6)
    w = width * np.sin(np.pi * np.clip(t * 0.86 + 0.10, 0, 1)) ** 0.6
    P, N, UV, C = [], [], [], []
    for j, s in enumerate((-1.0, -0.5, 0.0, 0.5, 1.0)):
        P.append(pts + side * (w * s)[:, None] - up * (np.abs(s) ** 1.4 * w * (fold + 0.35 * t))[:, None])
        N.append(unit(up * 0.8 + side * s * 0.55 + UP * 0.25))
        UV.append(np.stack([np.full(nv + 1, 0.25 * half + 0.125 + 0.1175 * s), 0.985 - 0.97 * t], 1))
        C.append(np.stack([np.full(nv + 1, light), 0.15 + 0.85 * t ** 1.5, np.full(nv + 1, rng.random()), np.abs(s) * np.ones(nv + 1)], 1))
    C = np.stack(C, 1)
    C[..., 2] = C[0, 0, 2]
    m = 5
    i = (np.arange(nv)[:, None] * m + np.arange(m - 1)[None]).ravel()
    tri = np.concatenate([np.stack([i, i + 1, i + m + 1], 1), np.stack([i, i + m + 1, i + m], 1)])
    pos = np.stack(P, 1).reshape(-1, 3)
    nrm = np.stack(N, 1).reshape(-1, 3)
    if (np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]]) * nrm[tri[:, 0]]).sum() < 0:
        tri = tri[:, ::-1]
    return {"pos": pos, "nrm": nrm, "tan": np.broadcast_to(side, pos.shape).copy(), "uv": np.stack(UV, 1).reshape(-1, 2), "col": C.reshape(-1, 4), "tri": tri}


def palm(foot, height, seed, lean=(0.0, 0.0), girth=0.24, fronds=26, length=3.6, skirt=13, flare=1.7):
    """Trunk ringed by old leaf scars, crown of arching fronds, a skirt of dead ones. -> bark, leaves"""
    rng = np.random.default_rng(seed)
    foot = np.asarray(foot, float)
    n = max(8, int(height / 0.16))
    t = np.linspace(0, 1, n)
    x = lean[0] * t ** 1.8 + 0.18 * np.sin(t * 5 + seed) * t
    z = lean[1] * t ** 1.8 + 0.18 * np.sin(t * 4 + seed * 1.7) * t
    p = foot + np.stack([x, t * height - 0.3 * (t == 0), z], 1)
    r = girth * (1 + (flare - 1) * np.exp(-t * height / 0.55)) * (1 - 0.25 * t) * (1 + 0.055 * (np.arange(n) % 2) + 0.05 * noise(np.stack([t * height * 0.9, t * 0, t * 0 + seed], 1), 3))
    r[-3:] *= [1.15, 1.25, 0.6]
    bark = [twig_mesh([Chain(p, r)], 11)]
    head = p[-1] - UP * 0.15
    leaves = []
    for k in range(fronds + skirt):
        a = k * 2.39996 + rng.uniform(-0.2, 0.2)
        u = k / fronds
        out = vec(np.cos(a), 0, np.sin(a))
        if k < fronds:
            leaves.append(frond(head + out * 0.12, out, length * rng.uniform(0.85, 1.12) * (0.8 + 0.2 * u), 82 - 74 * u + rng.uniform(-6, 6), 78 + 45 * u, length * 0.17, 0 if rng.random() < 0.8 else 1, rng, 0.62 + 0.38 * (1 - u), twist=rng.uniform(-0.25, 0.25)))
        else:
            # Dead leaves folded along the trunk.
            leaves.append(frond(head + out * 0.16 - UP * 0.25, out, length * rng.uniform(0.6, 0.9), -18, 75, length * 0.12, 1, rng, 0.42))
    return merge(bark), merge(leaves)


def tree_fern(foot, height, seed, fronds=16, length=2.4):
    rng = np.random.default_rng(seed)
    foot = np.asarray(foot, float)
    q = spline(np.array([[*foot - UP * 0.2, 0.17], [*foot + vec(rng.uniform(-0.2, 0.2), height * 0.5, rng.uniform(-0.2, 0.2)), 0.13], [*foot + vec(rng.uniform(-0.3, 0.3), height, rng.uniform(-0.3, 0.3)), 0.12]]), 0.3)
    leaves = [frond(q[-1, :3], vec(np.cos(k * 2.39996), 0, np.sin(k * 2.39996)), length * rng.uniform(0.8, 1.1), rng.uniform(28, 62), rng.uniform(70, 105), length * 0.21, 0, rng, rng.uniform(0.7, 1.0), nv=8) for k in range(fronds)]
    return twig_mesh([Chain(q[:, :3], q[:, 3])], 8), merge(leaves)


def banana(foot, height, seed, leaves=11, length=2.6):
    """Banana plant: a sheathed stem, paddles that the wind has split, two dead ones. -> bark, leaves"""
    rng = np.random.default_rng(seed)
    foot = np.asarray(foot, float)
    top = foot + vec(rng.uniform(-0.25, 0.25), height, rng.uniform(-0.25, 0.25))
    q = spline(np.array([[*foot - UP * 0.2, 0.17], [*(foot + top) / 2 + vec(rng.uniform(-0.08, 0.08), 0, rng.uniform(-0.08, 0.08)), 0.13], [*top, 0.075]]), 0.35)
    out = []
    for k in range(leaves):
        a, u = k * 2.39996 + rng.uniform(-0.3, 0.3), k / max(leaves - 1, 1)
        d = vec(np.cos(a), 0, np.sin(a))
        L = length * rng.uniform(0.8, 1.12)
        dead = k >= leaves - 2
        out.append(frond(top + d * 0.05 - UP * (0.5 * u), d, L * (0.7 if dead else 1), -30 if dead else 80 - 52 * u, 50 if dead else rng.uniform(48, 85), L * 0.27, 1 if dead else 2, rng, 0.45 if dead else rng.uniform(0.75, 1.0), nv=8, fold=0.30, twist=rng.uniform(-0.3, 0.3)))
    return twig_mesh([Chain(q[:, :3], q[:, 3])], 8), merge(out)


def monstera(foot, seed, leaves=12, size=0.85, climb=0.0, around=0.0):
    """Clump of split leaves; climb > 0: up a column of radius `around`. -> stalks, leaves"""
    rng = np.random.default_rng(seed)
    foot = np.asarray(foot, float)
    out, stalks = [], []
    for k in range(leaves):
        a = k * 2.39996 + rng.uniform(-0.4, 0.4)
        d = vec(np.cos(a), 0, np.sin(a))
        y = climb * (k + rng.random()) / leaves
        p = foot + d * around + UP * y
        reach = size * rng.uniform(0.35, 0.9) * (1.0 if climb == 0 else 0.55)
        e = p + d * reach + UP * (size * rng.uniform(0.35, 1.1) if climb == 0 else 0.25 * size)
        stalks.append(Chain(np.array([p, (p + e) / 2 + UP * 0.10 * size, e]), np.array([0.016, 0.012, 0.009])))
        s = size * rng.uniform(0.7, 1.15)
        out.append(frond(e, d, s, rng.uniform(-10, 22), rng.uniform(25, 60), s * 0.46, 3, rng, rng.uniform(0.6, 1.0), nv=4, fold=0.16, twist=rng.uniform(-0.3, 0.3)))
    return twig_mesh(stalks, 4), merge(out)


def tall_fig(foot, height, seed, spread=4.0, n=8):
    """A fig tree that has outgrown the house: crooked trunk, wide clumps of leaves. -> bark, leaves"""
    rng = np.random.default_rng(seed)
    foot = np.asarray(foot, float)
    wood, leaves = [], []
    fork = foot + vec(rng.uniform(-0.6, 0.6), height * 0.42, rng.uniform(-0.6, 0.6))
    q = spline(np.array([[*foot - UP * 0.3, 0.46], [*foot + vec(0.3, height * 0.18, -0.2), 0.32], [*fork, 0.27]]), 0.4)
    wood.append(Chain(q[:, :3], q[:, 3]))
    for k in range(n):
        a = k * 2.39996 + rng.uniform(-0.3, 0.3)
        r = spread * rng.uniform(0.35, 1.0)
        e = fork + vec(np.cos(a) * r, height * rng.uniform(0.26, 0.58), np.sin(a) * r)
        q = spline(np.array([[*fork, 0.19], [*(fork + e) / 2 + vec(0, rng.uniform(-0.3, 0.5), 0), 0.12], [*e, 0.05]]), 0.5)
        wood.append(Chain(q[:, :3], q[:, 3]))
        g, twigs = bough(int(rng.integers(1 << 30)), spread * 0.46, 0.62, 62, (1.0, 1.5), nu=1, nv=2, twigs=6)
        g["pos"] = g["pos"] + e
        twigs["pos"] = twigs["pos"] + e
        leaves.append(g)
        wood.append(twigs)
    return merge([w if isinstance(w, dict) else twig_mesh([w], 8) for w in wood]), merge(leaves)


def citrus(foot, height, seed, spread=1.6, fruits=40, color=(0.50, 0.15, 0.012), size=0.038):
    """Orange tree gone wild. -> bark, leaves, fruits (surface "glow")"""
    rng = np.random.default_rng(seed)
    foot = np.asarray(foot, float)
    wood, leaves, balls = [], [], []
    fork = foot + UP * height * 0.38 + vec(rng.uniform(-0.2, 0.2), 0, rng.uniform(-0.2, 0.2))
    q = spline(np.array([[*foot - UP * 0.2, 0.17], [*(foot + fork) / 2 + vec(rng.uniform(-0.12, 0.12), 0, rng.uniform(-0.12, 0.12)), 0.12], [*fork, 0.10]]), 0.25)
    wood.append(Chain(q[:, :3], q[:, 3]))
    n = 5
    for k in range(n):
        a = k * TAU / n + rng.uniform(-0.4, 0.4)
        e = fork + vec(np.cos(a) * spread * rng.uniform(0.6, 1), height * rng.uniform(0.28, 0.55), np.sin(a) * spread * rng.uniform(0.6, 1))
        q = spline(np.array([[*fork, 0.075], [*(fork + e) / 2 + UP * 0.15, 0.05], [*e, 0.02]]), 0.35)
        wood.append(Chain(q[:, :3], q[:, 3]))
        g, twigs = bough(int(rng.integers(1 << 30)), spread * 0.66, 0.74, 54, (0.75, 1.05), nu=1, nv=2, twigs=4)
        g["pos"] = g["pos"] + e
        twigs["pos"] = twigs["pos"] + e
        leaves.append(g)
        wood.append(twigs)
        for _ in range(fruits // n):
            d = unit(rng.normal(size=3)) * vec(1, 0.7, 1)
            balls.append(fruit(e + d * spread * 0.60 * rng.uniform(0.62, 0.92), size * rng.uniform(0.85, 1.15), rng, color))
    bark = merge([w if isinstance(w, dict) else twig_mesh([w], 7) for w in wood])
    return bark, merge(leaves), merge(balls)


def espalier(length, height, seed, tiers=4, fruits=26, color=(0.50, 0.17, 0.03), wild=0.6):
    """Fruit tree trained flat against a wall (along x, wall behind at z = 0, light from +z), then forgotten:
    level arms, and the shoots that have gone their own way since. -> bark, leaves, fruits"""
    rng = np.random.default_rng(seed)
    wood, leaves, balls = [], [], []
    z0 = 0.16
    q = spline(np.array([[0, -0.2, z0 + 0.06, 0.13], [0.03, height * 0.35, z0, 0.095], [-0.02, height * 0.72, z0, 0.07], [0, height * 0.96, z0, 0.035]]), 0.3)
    wood.append(Chain(q[:, :3], q[:, 3]))

    def tuft(e, size, count):
        g, twigs = bough(int(rng.integers(1 << 30)), size, 0.62, count, (0.7, 1.0), nu=1, nv=2, twigs=3)
        for k in (g, twigs):
            k["pos"] = k["pos"] * [1, 0.9, 0.62] + e
        leaves.append(g)
        wood.append(twigs)
    for t in range(tiers):
        y = height * (0.24 + 0.72 * t / max(tiers - 1, 1))
        for s in (-1, 1):
            if rng.random() < 0.10:
                continue
            L = length / 2 * rng.uniform(0.75, 1.05)
            p = spline(np.array([[0, y - 0.12, z0, 0.06], [s * L * 0.3, y, z0 + 0.02, 0.05], [s * L * 0.7, y + rng.uniform(-0.05, 0.08), z0 + 0.03, 0.036], [s * L, y + 0.22, z0 + 0.06, 0.018]]), 0.3)
            wood.append(Chain(p[:, :3], p[:, 3]))
            for u in np.arange(0.22, 1.0, 0.62 / max(L, 1.0)):
                if rng.random() < 0.18:
                    continue
                c = p[int(u * (len(p) - 1)), :3] + vec(0, rng.uniform(0.02, 0.14), rng.uniform(0.05, 0.16))
                tuft(c, rng.uniform(0.34, 0.50), 9)
                for _ in range(rng.integers(0, 1 + max(1, fruits // 14))):
                    balls.append(fruit(c + vec(rng.uniform(-0.3, 0.3), rng.uniform(-0.30, 0.05), rng.uniform(0.10, 0.28)), 0.042 * rng.uniform(0.85, 1.15), rng, color))
            # Water shoots standing up, over the wall or out into the light.
            if rng.random() < wild:
                c = p[int(rng.uniform(0.3, 0.95) * (len(p) - 1)), :3]
                e = c + vec(rng.uniform(-0.3, 0.3), rng.uniform(0.7, 1.5), rng.uniform(0.1, 0.8))
                k = spline(np.array([[*c, 0.03], [*((c + e) / 2 + vec(0, 0.1, 0.12)), 0.022], [*e, 0.010]]), 0.25)
                wood.append(Chain(k[:, :3], k[:, 3]))
                tuft(e, 0.48, 10)
    return merge([w if isinstance(w, dict) else twig_mesh([w], 7) for w in wood]), merge(leaves), merge(balls)


def fruit(p, r, rng, color=(0.62, 0.20, 0.018)):
    u, v = np.meshgrid(np.linspace(0, TAU, 7), np.linspace(0, np.pi, 5), indexing="ij")
    n = np.stack([np.sin(v) * np.cos(u), np.cos(v), np.sin(v) * np.sin(u)], -1).reshape(-1, 3)
    i = (np.arange(6)[:, None] * 5 + np.arange(4)[None]).ravel()
    tri = np.concatenate([np.stack([i, i + 1, i + 6], 1), np.stack([i, i + 6, i + 5], 1)])
    pos = p + n * r
    if (np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]]) * n[tri[:, 0]]).sum() < 0:
        tri = tri[:, ::-1]
    c = np.array([*(np.array(color) * rng.uniform(0.7, 1.2)), 0.0])
    return {"pos": pos, "nrm": n, "tan": np.broadcast_to(vec(1, 0, 0), n.shape).copy(), "uv": np.zeros((len(n), 2)), "col": np.broadcast_to(c, (len(n), 4)).copy(), "tri": tri}
