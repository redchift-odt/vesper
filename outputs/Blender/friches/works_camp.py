"""Furniture shared by the outposts of the port, the steelworks and the moors.

    python works_camp.py <raw folder> [name ...]          then sites/works/bake.gd
"""
import numpy as np

from camp_models import BARK, BOARDS, CANVAS, LEATHER, OCHRE, RAW, SIGNS, TIMBER
from works_lib import BRASS, IRON, TAU, UP, Works, X, Z, run, unit, vec


def scroll(m, a, b, r):
    """Rolled map, its paper seen in the end."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = np.linspace(0, 2.6 * TAU, 34)
    d = unit(b - a)
    s = unit(np.cross(UP, d))
    n = np.cross(d, s)
    ring = (np.cos(t)[:, None] * s + np.sin(t)[:, None] * n) * (r * (1 - 0.022 * t / TAU * 4))[:, None]
    P = np.stack([a + ring, b + ring], 1)
    uv = np.stack(np.broadcast_arrays(np.array([[0.385, 0.49]]), (0.385 + t / t[-1] * 0.1)[:, None]), -1)
    m.skin(P, SIGNS, RAW, uv=uv, back=(SIGNS, RAW), wear=0.0)


def table_cartes(out):
    """Trestle table with the great map spread out; the hunter stands on its +z side."""
    m = Works(71)
    rng = m.rng
    top = 0.82
    with m.on("wood"):
        for k in range(5):
            z = -0.4 + k * 0.2
            m.bar(vec(-1.08 + rng.uniform(-0.03, 0.03), top - 0.02, z), vec(1.08 + rng.uniform(-0.03, 0.03), top - 0.02 + rng.uniform(-0.004, 0.004), z), 0.19, 0.04, BOARDS, wear=rng.uniform(0.1, 0.8))
        for x in (-0.72, 0.72):
            m.bar(vec(x, top - 0.08, -0.44), vec(x, top - 0.08, 0.44), 0.08, 0.08, TIMBER, wear=0.4)
            for s in (-1, 1):
                for z in (-0.3, 0.3):
                    m.bar(vec(x + s * 0.2, 0, z * 1.2), vec(x, top - 0.08, z), 0.06, 0.06, TIMBER, up=X, wear=rng.uniform(0.1, 0.8))
                m.bar(vec(x + s * 0.13, 0.28, -0.35), vec(x + s * 0.13, 0.28, 0.35), 0.04, 0.05, TIMBER, wear=0.3)
        # The map: one corner curls, the near edge falls over the table.
        u, v = np.meshgrid(np.linspace(0, 1, 15), np.linspace(0, 1, 13), indexing="ij")
        px, pz = (u - 0.5) * 1.35 + 0.1, (v - 0.5) * 0.98 + 0.06
        fall = np.clip(pz - 0.5, 0, None)
        y = top + 0.006 + 0.09 * np.clip(u + (1 - v) - 1.62, 0, 1) ** 2 * 4 + 0.004 * np.sin(u * 13) * np.sin(v * 9) - fall * 1.2
        P = np.stack([px, y, np.minimum(pz, 0.505 + fall * 0.12)], -1)
        uv = np.stack([0.5 * (0.757 + 0.236 * u), 0.5 * (0.757 + 0.236 * v)], -1)
        m.skin(P, SIGNS, RAW, uv=uv, back=(SIGNS, RAW), wear=0.0, flip=True)
        # Notes, a bundle of rolled maps, a satchel.
        for x, z, a, q in ((-0.62, 0.22, 0.3, 0), (-0.86, 0.02, -0.4, 5), (0.94, -0.2, 0.2, 2)):
            e, g = vec(np.cos(a), 0, np.sin(a)), vec(-np.sin(a), 0, np.cos(a))
            c = vec(x, top + 0.004 + q * 0.0006, z)
            p = np.array([[c + e * i * 0.13 + g * j * 0.13 for j in (-0.5, 0.5)] for i in (-0.5, 0.5)]) + UP * 0.002
            t0 = np.array([0.5 + 0.25 * (q % 2), 0.25 * (q // 2)])
            uv = np.array([[t0 + [0.25 * (i + 0.5), 0.25 * (j + 0.5)] for j in (-0.5, 0.5)] for i in (-0.5, 0.5)]) * 0.5
            m.skin(p, SIGNS, RAW, uv=uv, wear=0.0, flip=True)
        scroll(m, vec(-0.95, top + 0.045, -0.36), vec(0.05, top + 0.045, -0.4), 0.04)
        scroll(m, vec(-0.7, top + 0.12, -0.38), vec(0.0, top + 0.115, -0.35), 0.034)
        scroll(m, vec(0.98, 0.0, 0.3), vec(1.2, 0.95, 0.16), 0.045)
        m.box(vec(0.3, 0.12, -0.05), (0.42, 0.24, 0.2), CANVAS, LEATHER, x=unit(vec(1, 0, 0.3)), wear=0.5)
        m.rod([vec(0.14, 0.24, 0.0), vec(0.2, 0.42, 0.02), vec(0.42, 0.42, -0.08), vec(0.48, 0.24, -0.1)], 0.012, CANVAS, LEATHER, 4)
    with m.steel(60):
        # Compass, dividers, and two shackles that hold the paper.
        c = vec(0.52, top + 0.012, 0.26)
        m.lathe(c, [(0.001, 0), (0.06, 0), (0.06, 0.022), (0.05, 0.026), (0.048, 0.012), (0.001, 0.012)], BRASS, 0, 20)
        m.bar(c + vec(-0.036, 0.018, 0.012), c + vec(0.036, 0.018, -0.012), 0.008, 0.003, IRON, 0)
        for s in (-1, 1):
            m.rod([vec(-0.12, top + 0.03, 0.2), vec(-0.12 + s * 0.035, top + 0.02, 0.1), vec(-0.12 + s * 0.05, top + 0.012, 0.02)], 0.005, BRASS, 0, 5)
        for x, z in ((-0.46, -0.3), (0.66, -0.28)):
            a = np.linspace(-0.4, np.pi + 0.4, 9)
            m.rod([vec(x + np.cos(t) * 0.05, top + 0.025, z + np.sin(t) * 0.05) for t in a], 0.013, IRON, 0, 6)
    m.collide_box(vec(0, top / 2, 0), X, UP, Z, vec(1.08, top / 2, 0.5))
    m.finish(out, "table_cartes", rays=48, ground=True, cell=0, reach=1.5)


MODELS = {"table_cartes": table_cartes}

if __name__ == "__main__":
    run(MODELS)
