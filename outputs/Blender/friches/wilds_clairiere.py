"""La Clairière des Veilleuses: a round lawn open to the sun in the middle of the tall forest. Thirteen standing
stones around it, stumps wide as tables, and a giant that fell long ago, hollow from end to end.

    python wilds_clairiere.py <raw folder> [piece ...]
"""
import sys

import numpy as np

from ruinlib import SECTION, UP, noise, rot, smooth, unit, vec
from ruins_models import GREY
from wilds_kit import TAU, Chain, Field, bark_mesh, merge, spline, twig_mesh
from wilds_place import Place

RING = 23.0
# angle, height, width, thickness, lean (degrees, outwards positive), turn
STONES = [(8, 5.6, 1.9, 0.95, 2, 6), (33, 4.4, 1.6, 0.9, -5, -8), (60, 6.4, 2.1, 1.0, 1, 4), (88, 3.6, 1.8, 0.9, 7, 10), (117, 5.0, 1.5, 0.85, -2, -5),
          (171, 4.7, 1.9, 0.9, 3, 0), (199, 7.6, 2.3, 1.15, 2, 5), (226, 4.0, 1.5, 0.8, -9, -12), (305, 5.2, 1.7, 0.95, -3, 8), (333, 3.4, 2.0, 0.9, 4, -6)]


def monolith(m, foot, size, x=vec(1, 0, 0), up=UP, seed=1, h=0.13, taper=0.24, marks=(), layer=SECTION, tint=GREY, sink=1.2, solid=True):
    """Raised stone: a leaning slab eaten by the rain, with carved cups and rings on its inner face (+z of its frame).
    marks: [(x, y, radius)], in metres on that face."""
    w, H, t = size
    up = unit(up)
    x = unit(np.asarray(x, float) - up * (np.asarray(x, float) @ up))
    z = np.cross(x, up)
    f = Field((-w * 0.75, -sink - 0.3, -t * 0.95), (w * 0.75, H * 1.06, t * 0.95), h)
    rng = np.random.default_rng(seed)
    cuts = [(unit(vec(rng.normal() * 0.8, rng.uniform(0.35, 1.0), rng.normal() * 0.35)), rng.uniform(0.80, 0.98)) for _ in range(3)]
    s, X, Y, Z = f.window(f.low, f.low + f.h * f.n)
    k = 1 - taper * smooth(0.15, 1.0, Y / H) - 0.10 * smooth(0.25, 0.0, Y / H)
    qx, qy, qz = np.abs(X) - w / 2 * k + 0.16, np.abs(Y - H / 2 + sink / 2) - (H + sink) / 2 + 0.16, np.abs(Z) - t / 2 * k + 0.16
    d = np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2) + np.minimum(np.maximum(np.maximum(qx, qy), qz), 0) - 0.16
    for n, share in cuts:
        d = np.maximum(d, X * n[0] + (Y - H * share) * n[1] + Z * n[2] - 0.0)
    f.f[s] = np.broadcast_to(d, f.f[s].shape).astype(np.float32)
    for a, b, r in marks:
        def groove(px, py, pz, a=a, b=b, r=r):
            q = np.hypot(px - a, py - b)
            lines = np.minimum(np.minimum(q - 0.10, np.abs(q - r * 0.55) - 0.055), np.abs(q - r) - 0.055)
            return np.maximum(lines, np.abs(pz - t / 2 * 0.9) - 0.11)
        f.carve((a - r - 0.3, b - r - 0.3, 0), (a + r + 0.3, b + r + 0.3, t), groove, 0.06)
    v, n, tri = f.surface()
    p = v * 0.9 + vec(seed * 3.7, 0, 0)
    wear = noise(p * 0.55, seed) * 0.16 + (1 - 2 * np.abs(noise(p * [1.5, 0.5, 1.5], seed + 1))) * 0.07 + noise(p * 3.1, seed + 2) * 0.028
    v = v + n * wear[:, None]
    c = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    nn = np.zeros_like(v)
    for i in range(3):
        np.add.at(nn, tri[:, i], c)
    nn = unit(nn)
    B = np.stack([x, up, z])
    P, N = np.asarray(foot, float) + v @ B, nn @ B
    # Mapped along the main axis of each triangle, in its own frame.
    ax = np.abs(unit(c)).argmax(1)
    q = v[tri]
    uv = np.where((ax == 0)[:, None, None], q[..., [2, 1]], np.where((ax == 1)[:, None, None], q[..., [0, 2]], q[..., [0, 1]]))
    # A vertex is shared by the triangles that read the scan from the same side.
    _, first, back = np.unique(tri.reshape(-1) * 3 + np.repeat(ax, 3), return_index=True, return_inverse=True)
    flat = tri.reshape(-1)[first]
    tan = np.where((ax == 0)[:, None], z, x)
    tan = np.repeat(tan, 3, 0)[first]
    tan = unit(tan - N[flat] * (tan * N[flat]).sum(1, keepdims=True))
    with m.on("wall"):
        m.add(P[flat], N[flat], uv.reshape(-1, 2)[first] * 0.8, layer, back.reshape(-1, 3), 0.35, tint, tan=tan)
    if solid:
        z2 = np.cross(x, up)
        m.collide_box(np.asarray(foot, float) + up * (H * 0.93 - sink) / 2, x, up, z2, vec(w * 0.43, (H * 0.93 + sink) / 2, t * 0.46))
    return x, up, z


def stump(foot, R, H, seed, slope=0.10, roots=7, h=0.13):
    """What is left of a giant cut or broken long ago; its top is bare wood."""
    rng = np.random.default_rng(seed)
    foot = np.asarray(foot, float)
    trunk = Chain(np.array([[0, -1.6, 0], [0, 0, 0], [0, H * 0.4, 0], [0, H + 1.4, 0]], float), R * np.array([1.6, 1.35, 1.08, 0.98]), blend=0.5, kind="trunk")
    chains = [trunk]
    for k in range(roots):
        a = k * TAU / roots + rng.uniform(-0.25, 0.25)
        o, L = vec(np.cos(a), 0, np.sin(a)), R * rng.uniform(1.0, 1.7)
        q = spline(np.array([[*(o * R * 0.5 + UP * H * 0.42), R * 0.36], [*(o * R * 1.25 + UP * H * 0.16), R * 0.28], [*(o * (R + L * 0.6) - UP * 0.02), R * 0.17], [*(o * (R + L) - UP * 0.6), R * 0.08]]), 0.35)
        chains.append(Chain(q[:, :3], q[:, 3], blend=0.45, kind="root"))
    E = R * 2.9 + 0.6
    f = Field((-E, -1.9, -E), (E, H + 0.9, E), h)
    for c in chains:
        f.chain(c)
    d = rng.uniform(0, TAU)
    f.carve((-E, H - 1.4, -E), (E, H + 1.5, E), lambda x, y, z: H + slope * (x * np.cos(d) + z * np.sin(d)) + 0.05 * np.sin(x * 2.3 + seed) - y, 0.10)
    g = bark_mesh(f, chains, furrow=0.17, wave=0.5, seed=seed, ao_reach=2.0, rays=16, keep=lambda c: c[:, 1] > -0.9,
                  dead=lambda v: ((v[:, 1] > H - 0.30 - slope * R) & (np.hypot(v[:, 0], v[:, 2]) < R * 0.93)).astype(float))
    g["pos"] = g["pos"] + foot
    return g


def fallen(m, a, b, R0, R1, seed=5, h=0.17):
    """Giant lying on the ground from its root plate `a` to its broken end `b` (x, z), hollow right through."""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    # Built along x, then laid in the clearing.
    xs = np.linspace(0, L, 9)
    r = np.interp(xs / L, [0, 0.08, 0.3, 1], [R0 * 1.18, R0, R0 * 0.93, R1])
    pts = np.stack([xs, r * 0.80 + noise(np.stack([xs * 0.2, xs * 0, xs * 0], 1), seed) * 0.25, 0.9 * np.sin(xs / L * 3.0)], 1)
    q = spline(np.concatenate([pts, r[:, None]], 1), 0.7)
    trunk = Chain(q[:, :3], q[:, 3], blend=0.5, kind="trunk")
    chains, thin = [trunk], []
    c = q[0, :3]
    def root(t, n, R, start, bend):
        """Out of the plate, wandering, heavy at the end; what the field is too coarse for goes on as a tube."""
        o, w = vec(0, np.sin(t), np.cos(t)), vec(0, np.cos(t), -np.sin(t))
        x = np.cumsum(rng.uniform(-0.32, 0.20, 5)) * n * 0.35
        q = [c + vec(1.0, 0, 0) + o * R0 * start * 0.6]
        for u, y in ((0.0, 0.0), (0.3, 0.10), (0.62, 0.45), (1.0, 1.0)):
            q.append(c + vec(-0.25 + x[len(q)] * u, 0, 0) + o * (R0 * start + n * u) + w * bend * n * y * 0.5 + w * rng.uniform(-0.10, 0.10) * n * u - UP * 0.16 * n * y)
        rr = np.array([R * 1.35, R, R * 0.66, R * 0.36, 0.035])
        s = spline(np.concatenate([np.array(q), rr[:, None]], 1), 0.32)
        e = int(np.searchsorted(-s[:, 3], -0.13))
        e = min(max(e, 3), len(s) - 1)
        chains.append(Chain(s[:e + 1, :3], np.maximum(s[:e + 1, 3], 0.10), blend=0.32, kind="root"))
        if len(s) - e > 2:
            thin.append(Chain(s[e - 1:, :3], s[e - 1:, 3], kind="twig"))
        for _ in range(int(rng.integers(3, 7))):
            i0 = int(rng.integers(len(s) // 3, len(s)))
            v = unit(o * 0.5 + rng.normal(size=3) * 0.7)
            ln = rng.uniform(0.35, 1.5)
            u = np.linspace(0, 1, 7)[:, None]
            p = s[i0, :3] + v * u * ln * 0.55 - UP * u ** 2 * ln * 0.75 + np.cumsum(rng.normal(size=(7, 3)) * 0.028, 0) * (u > 0)
            thin.append(Chain(p, np.interp(u[:, 0], [0, 1], [min(0.032, s[i0, 3]), 0.006]), kind="twig"))
        return s

    for k in range(21):
        t = k * TAU / 21 + rng.uniform(-0.2, 0.2)
        up = np.sin(t)
        n = R0 * rng.uniform(0.45, 1.75) * (1.0 if up > -0.3 else 0.6)
        root(t, n, R0 * rng.uniform(0.10, 0.21), rng.uniform(0.72, 0.98), rng.uniform(-0.9, 0.9))
        if k % 2:
            root(t + rng.choice([-1, 1]) * rng.uniform(0.10, 0.25), n * rng.uniform(0.5, 0.8), R0 * 0.09, 0.95, rng.uniform(-1.4, 1.4))
    for u, side, n in ((0.38, 1, 3.2), (0.56, -1, 2.4), (0.72, 1, 4.4), (0.86, -1, 3.0)):
        i = int(u * (len(q) - 1))
        o = unit(vec(0.55, rng.uniform(0.4, 0.9), side))
        s = spline(np.array([[*q[i, :3], q[i, 3] * 0.42], [*(q[i, :3] + o * (q[i, 3] + n * 0.4)), 0.24], [*(q[i, :3] + o * (q[i, 3] + n) + UP * 0.4), 0.12]]), 0.5)
        chains.append(Chain(s[:, :3], s[:, 3], blend=0.35, kind="limb"))
    E = R0 * 3.6
    f = Field((-3.2, -2.0, -E), (L + 1.4, R0 * 5.2, E), h)
    for k in chains:
        f.chain(k)
    # Hollow, its floor a little filled; two holes let the day in.
    hole = lambda x: np.interp(x, [0, L * 0.3, L], [R0 * 0.68, R0 * 0.66, R1 * 0.76])

    def tube(x, y, z):
        cy, cz = np.interp(x, q[:, 0], q[:, 1]), np.interp(x, q[:, 0], q[:, 2])
        a = np.arctan2(y - cy, z - cz)
        d = np.sqrt((y - cy) ** 2 + (z - cz) ** 2) - hole(x) * (1 + 0.07 * np.cos(a * 5 + x * 0.6) + 0.05 * np.cos(a * 3 - x * 0.35))
        return np.maximum(d, (cy - hole(x) * 0.72) - y)
    f.carve((-3.2, -1, -E), (L + 1.4, R0 * 3, E), tube, 0.25)
    for u, t, w in ((0.30, 1.15, 1.0), (0.66, 2.0, 0.8)):
        x0 = L * u
        c0 = np.array([np.interp(x0, q[:, 0], q[:, 1]), np.interp(x0, q[:, 0], q[:, 2])])
        s, co = np.sin(t), np.cos(t)
        f.carve((x0 - 3, 0, -E), (x0 + 3, R0 * 4, E), lambda x, y, z: np.maximum(np.hypot((x - x0) * 0.62, (y - c0[0]) * co - (z - c0[1]) * s) - w, 0.4 - ((y - c0[0]) * s + (z - c0[1]) * co)), 0.3)
    f.carve((L - 3, -2, -E), (L + 1.4, R0 * 3, E), lambda x, y, z: L - 0.9 + 0.5 * np.sin(z * 2.1) + 0.45 * np.sin(y * 2.7 + 1) - x, 0.1)
    inner = lambda v: smooth(0.45, 0.1, np.hypot(v[:, 1] - np.interp(v[:, 0], q[:, 0], q[:, 1]), v[:, 2] - np.interp(v[:, 0], q[:, 0], q[:, 2])) - hole(v[:, 0])) * (v[:, 0] > -1.0)
    g = bark_mesh(f, chains, furrow=0.18, wave=0.55, seed=seed, ao_reach=4.0, rays=20, dead=inner, keep=lambda c: c[:, 1] > -0.8,
                  ground=np.array([[[-40, -0.05, -40], [40, -0.05, 40], [40, -0.05, -40]], [[-40, -0.05, -40], [-40, -0.05, 40], [40, -0.05, 40]]], float))
    d = unit(vec(b[0] - a[0], 0, b[1] - a[1]))
    B = np.stack([d, UP, np.cross(d, UP)])
    y0 = min(m.ground(*(a + (b - a) * t)) for t in np.linspace(0, 1, 6))
    o = vec(a[0], y0, a[1])
    g = merge([g, twig_mesh(thin, 5)])
    g["pos"] = o + g["pos"] @ B
    g["nrm"] = g["nrm"] @ B
    g["tan"] = np.concatenate([g["tan"][:, :3] @ B, g["tan"][:, 3:]], 1)
    place = lambda x, y, z=0.0: o + d * x + UP * y + B[2] * (z + float(np.interp(x, q[:, 0], q[:, 2])))
    top = lambda x: float(np.interp(x, q[:, 0], q[:, 1] + q[:, 3]))
    return g, place, top, L


def tube_floor(m, g):
    """Collision of a big bark mesh: itself, thinned by a coarse weld."""
    p = g["pos"]
    cell = 0.42
    key = np.floor(p / cell).astype(np.int64)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    n = inv.max() + 1
    c = np.stack([np.bincount(inv, p[:, k], n) for k in range(3)], 1) / np.bincount(inv, minlength=n)[:, None]
    t = inv[g["tri"]]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    t = np.unique(np.sort(t, 1), axis=0)
    m.collide(c[t])
    return len(t)


def main(folder, only):
    m = Place("clairiere", 64)
    m.keep = {"couche": 44000, "souches": 34000, "pierres": 34000}
    rng, g = m.rng, m.on_ground
    pol = lambda d, r, up=0.0: g(np.cos(np.radians(d)) * r, np.sin(np.radians(d)) * r, up)
    look = {"paint": (0.50, 0.50, 0.46), "moss": 1.25}
    with m.piece("pierres", **look):
        for i, (d, H, w, t, lean, turn) in enumerate(STONES):
            o = pol(d, RING + rng.uniform(-0.6, 0.6))
            out = unit(vec(o[0], 0, o[2]))
            side = np.cross(UP, -out)                       # the carved face looks at the lawn
            up = unit(UP + out * np.tan(np.radians(lean)) + side * np.tan(np.radians(turn * 0.35)))
            x = rot(UP, np.radians(turn)) @ side
            marks = [(rng.uniform(-0.15, 0.15), H * 0.52, w * 0.30), (rng.uniform(-0.2, 0.2), H * 0.28, w * 0.17)] if i in (0, 2, 5, 6) else ()
            monolith(m, o, (w, H, t), x, up, 20 + i, 0.115 if marks else 0.14, marks=marks)
            if i in (2, 6, 8):
                m.climb(o + out * (t / 2 + 0.05) + UP * H * 0.48, out, w * 0.42, H * 0.48)
            if H > 5:
                m.anchor(o + up * (H * 0.97))
        # Northern gate: two uprights, a lintel, and the thirteenth stone fallen against them: one walks up it.
        T, top = 6.1, 6.0
        a, b = pol(266 - 5.4, RING), pol(266 + 5.4, RING)
        u = unit(vec(b[0] - a[0], 0, b[2] - a[2]))
        out = unit(vec(a[0] + b[0], 0, a[2] + b[2]))
        for k, p in enumerate((a, b)):
            monolith(m, p, (1.75, T + 0.5, 1.35), u if np.cross(u, UP) @ -out > 0 else -u, UP, 40 + k, 0.13, taper=0.10, marks=[(0.0, 3.4, 0.42)])
        mid = (a + b) / 2
        L = np.linalg.norm(b - a) + 3.2
        monolith(m, vec(mid[0], T + 0.62, mid[2]) - u * L / 2, (1.9, L, 1.05), out, u, 43, 0.14, taper=0.06, sink=0.0)
        # Ramp: a slab lying from the ground to the lintel, 33 degrees, on the outer side.
        foot = mid + out * 10.6
        foot[1] = m.ground(foot[0], foot[2]) - 0.35
        head = vec(mid[0], T + 0.98, mid[2]) + out * 0.42
        along = unit(head - foot)
        monolith(m, foot, (2.3, np.linalg.norm(head - foot) + 0.5, 0.95), u, along, 44, 0.15, taper=0.05, sink=0.6)
        m.walk("dalle couchée", [vec(foot[0], foot[1] + 0.5, foot[2]) + (head - foot) * t + UP * 0.1 for t in np.linspace(0.1, 1, 8)])
        for k in range(16):
            x, z = foot[0] + rng.normal() * 2.4, foot[2] + rng.normal() * 2.0
            s = rng.uniform(0.3, 0.9)
            m.chunk((x, m.ground(x, z) + s * 0.1, z), (s, s * 0.6, s * 0.8), SECTION, flat=True, solid=s > 0.5, tint=GREY)
    lintel = vec(mid[0], T + 1.14, mid[2])
    m.vista(lintel + u * 1.6, "Linteau des Veilleuses", vec(0, 1, 30))
    m.anchor(lintel + u * 2.6 + UP * 0.1, lintel - u * 2.6 + UP * 0.1)
    m.relic(lintel - u * 1.7, "Collier des Veilleuses",
            "Treize perles de bois, une par pierre. La treizième est fendue. On raconte que celle qui la portait s’est endormie debout, et que la forêt a pris son tour de garde.", 30)
    with m.piece("souches"):
        wood = []
        for d, r, R, H, seed in ((142, 26.5, 2.5, 2.5, 3), (285, 27.0, 1.7, 1.2, 8), (20, 28.5, 2.0, 1.7, 12), (218, 30.0, 1.5, 3.1, 17)):
            p = pol(d, r, -0.1)
            s = stump(p, R, H, seed)
            wood.append(s)
            tube_floor(m, s)
            if R > 2.2:
                stool = p + UP * (H + 0.12)
                m.climb(p + unit(vec(p[0], 0, p[2])) * R * 1.12 + UP * H * 0.5, (p[0], 0, p[2]), 0.9, H * 0.5)
        for s in wood:
            m.raw("bark", s)
    with m.piece("couche"):
        lying, place, top, L = fallen(m, (31.0, 2.0), (17.0, 31.0), 2.35, 1.55)
        m.raw("bark", lying)
        tube_floor(m, lying)
        with m.on("wood"):
            # Notched log up to its back, left by the hunters.
            a, b = place(20.4, 0.0, 6.0), place(18.6, top(18.6) + 0.1, 0.5)
            a[1] = m.ground(a[0], a[2])
        m.flight(a, b, 0.95, rails=(False, True), step=0.24)
    m.vista(place(1.4, top(1.4) + 0.1), "Le dos du Couché", vec(-30, 6, 0))
    m.relic(place(L * 0.46, top(L * 0.46) - 2 * 1.55 + 0.25), "Berceau d’écorce",
            "Un creux garni de mousse, trois plumes, un hochet taillé dans une corne. Quelqu’un a choisi l’endroit le plus sûr de la forêt : le ventre d’un arbre mort.", 80)
    m.lamp(place(L * 0.46, top(L * 0.46) - 1.7), 0.7, 5.0)
    m.thing("lanterne", place(L * 0.44, top(L * 0.44) - 2 * 1.55 + 0.25, 0.5), 20)
    m.anchor(place(L * 0.5, top(L * 0.5) + 0.3), place(0, 5.6))
    # ---- the lawn, the forest around it
    m.lair((0, 0.05, 0), 21.0)
    m.clearing(0, 0, 34, 0.42)
    m.clearing(0, 0, 9, 0.35)
    m.clearing(-24, 24, 16, 0.42)                           # where the afternoon sun comes in
    m.clearing(-36, 36, 14, 0.42)
    for d, r, k in ((12, 41, 0), (48, 44, 2), (100, 42, 1), (165, 41, 0), (196, 45, 2), (238, 42, 1), (262, 47, 0), (300, 43, 2), (338, 46, 1)):
        p = pol(d, r)
        m.giant(p[0], p[2], k, d * 3.0, 1.0 + 0.08 * np.sin(d), ivy=10.0 if k == 1 else 0.0)
    for d, H, *_ in STONES:
        if rng.random() < 0.7:
            p = pol(d + rng.uniform(-3, 3), RING + 1.2)
            m.plant("drift", p, name="fern", r=1.4, n=5, lo=0.7, hi=1.1)
    for k in range(22):
        d, r = rng.uniform(0, 360), rng.uniform(28, 38)
        p = pol(d, r)
        if rng.random() < 0.35:
            m.plant("bush", p, s=float(rng.uniform(0.7, 1.1)))
        else:
            m.plant("drift", p, name=["fern", "hogweed", "fern"][k % 3], r=2.4, n=9, lo=0.8, hi=1.35)
    for x in np.linspace(2, L - 3, 6):
        m.plant("garden", place(x, top(x) - 0.08), hx=0.9, hz=0.6, r=0.8)
    m.plant("tree", stool, s=0.5, ground=False)
    # The lawn in flower: tongues of one colour, thicker towards the stones, hardly any in the middle.
    for k in range(74):
        d, r = rng.uniform(0, 360), 21.5 * rng.uniform(0.18, 1.0) ** 0.6
        m.plant("drift", pol(d, r), name=["daisy", "daisy", "celandine", "heliophila", "dandelion", "periwinkle", "sorrel"][int((d / 51 + k % 2) % 7)], r=2.8, n=16, lo=0.7, hi=1.25)
    for k in range(64):
        d, r = rng.uniform(0, 360), rng.uniform(15.5, 31.0)
        m.plant("drift", pol(d, r), name="marram", r=2.2, n=12, lo=0.40, hi=0.80)
    for d, H, *_ in STONES:
        for q in range(9):
            a = rng.uniform(0, TAU)
            o = pol(d, RING)
            m.plant("set", g(o[0] + np.cos(a) * 1.5, o[2] + np.sin(a) * 1.3), n=UP, name=str(rng.choice(["fern", "fern", "hogweed", "heather", "dock"])), s=float(rng.uniform(0.6, 1.2)))
    m.gather("herb", pol(40, 14), pol(150, 17), pol(255, 13))
    m.gather("mushroom", place(-1.6, 0.3, 3.4), pol(286, 29.4), place(12.0, 0.2, -3.2))
    m.gather("honey", pol(142, 24.2, 1.2))
    m.gather("crystal", pol(199, 24.6))
    m.save(folder, only=only or None)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
