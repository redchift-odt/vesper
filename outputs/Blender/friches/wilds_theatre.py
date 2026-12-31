"""Le Théâtre de verdure: terraces of grass around a stage whose stone arch half fell. The painted sea still
hangs at the back, the wooden waves still roll when somebody knocks the three knocks, and the footlights
rekindle every night: they are fireflies.

    python wilds_theatre.py <raw folder> [piece ...]

Frame T: x to the right of the audience, y up, z from the stage to the audience (north-west in the world).
"""
import sys

import numpy as np
import shapely
from shapely.geometry import Polygon, box as rect

import wilds_craft as cr
from camp_models import BOARDS, CANVAS, CREAM, INDIGO, MADDER, OCHRE, RAW, TIMBER
from ruinlib import ASHLAR, BRICK, MOSS, PLASTER, RENDER, RUBBLE, UP, Collapse, _polys, noise, smooth, unit, vec
from wilds_craft import (AZUR, BLEU, BRUN, CIEL, CREME, CUIVRE, DORE, EMAIL, FER, GRENAT, GRIS, IVOIRE, LAITON, METAL, MIEL, NOIR, OCRE, OR, OUTREMER, PAPIER, PECHE,
                         PEINT, ROSE, ROUGE, SAUGE, TURQUOISE, VERT, board, festoon, globe, quad, teeth, tiles)
from wilds_hut import Local
from wilds_kit import TAU, merge, save_raw, twig_mesh
from wilds_place import Place, ring

T = Local((0.0, 0.0, 0.0), 225.0)
X, Z = T.x, T.z
R0, STEP, RISE, ROWS = 8.6, 0.95, 0.42, 8          # first row, depth and height of a row, how many
TOP = RISE * ROWS                                  # upper walk
R1, R2, R3 = R0 + STEP * ROWS, 18.7, 24.6          # its inner and outer edges, foot of the bank
CUT = 1.25                                         # half width of the passage under the rows
STAGE, FRONT, BACK = 1.15, -7.0, -17.2             # floor of the stage, its front and back edges
ARCH = -8.6                                        # face of the stone arch
GRID = 10.9                                        # walk above the stage
SIDE = 5.6                                         # walk on its side


def fan(phi, r, y=0.0):
    """Point of the terraces; phi in degrees from the axis, positive to the right."""
    a = np.radians(phi)
    return T(np.sin(a) * r, y, np.cos(a) * r)


def height(r):
    """Profile of the bank."""
    r = np.asarray(r, float)
    rows = np.clip(np.floor((r - R0) / STEP) + 1, 0, ROWS) * RISE
    return np.where(r > R2, TOP * np.clip((R3 - r) / (R3 - R2), 0, 1) ** 0.92, rows)


def main(folder, only):
    m = Place("theatre", 77)
    rng, g = m.rng, m.on_ground
    look = {"paint": (0.62, 0.57, 0.46), "moss": 1.1}
    plate = dict(us=np.arange(-26, 27, 1.6), vs=np.arange(-1, 16, 1.4), chips=0.5, bevel=0.03)
    terraces(m, rng, look, plate)
    colonnade(m, rng, look)
    stage(m, rng, look)
    arch(m, rng, look, plate)
    machinery(m, rng)
    scenery(m, rng)
    toys(folder)
    backstage(m, rng)
    far(folder)

    # Three streamers over the arch, taller than the trees.
    with m.piece("mats"):
        for i, (x, h, L) in enumerate(((-9.0, 9.4, 6.2), (-5.2, 7.2, 4.6), (1.6, 5.8, 3.6))):
            q = T(x, 11.8, ARCH - 1.15)
            with m.on("craft"):
                m.rod([q, q + UP * h * 0.5], 0.075, CREME, PEINT, 9)
                m.rod([q + UP * h * 0.5, q + UP * h], 0.055, ROUGE, PEINT, 9)
                globe(m, q + UP * (h + 0.14), 0.16, OR, 10, 7, matter=DORE)
            u, v = np.meshgrid(np.linspace(0, 1, 25), np.linspace(-1, 1, 5), indexing="ij")
            tail = np.where(u > 0.82, 1 + (u - 0.82) * 2.4, 1.0)
            P = q + UP * (h - 0.55) + X * (u * L)[..., None] + UP * (v * 0.42 * (1 - 0.62 * u) * tail - 0.45 * u * u + 0.12 * np.sin(u * 8 + i))[..., None] + Z * (0.38 * np.sin(u * 9 + i * 2.1) * u)[..., None]
            m.sheet(P, CANVAS, (MADDER, OCHRE, INDIGO)[i], 0.10 + 0.90 * u)
    # Two striped masts at the way in, their pennants, a garland that leads to the passage.
    tops = []
    with m.piece("mats"), m.on("craft"):
        for s in (-1, 1):
            q = g(*T(s * 4.6, 0, 27.5)[[0, 2]])
            for k in range(13):
                m.rod([q + UP * (0.5 * k - 0.3), q + UP * (0.5 * k + 0.2)], 0.085 - 0.002 * k, (ROUGE, CREME)[k % 2], PEINT, 10)
            tops.append(q + UP * 6.25)
            globe(m, tops[-1] + UP * 0.16, 0.17, OR, 12, 8, matter=DORE)
            m.collide_box(q + UP * 3, X, UP, Z, vec(0.10, 3.2, 0.10))
        for i, p in enumerate(tops):
            festoon(m, p - UP * 0.15, T((-2.0, 2.0)[i], 3.5, 20.1), 0.9, 1.1, 0.16)
        festoon(m, tops[0] - UP * 0.15, tops[1] - UP * 0.15, 1.3, 1.25, 0.17)
    with m.piece("mats"):
        for i, p in enumerate(tops):
            u, v = np.meshgrid(np.linspace(0, 1, 13), np.linspace(-1, 1, 5), indexing="ij")
            P = p - UP * (0.50 + 0.10 * u[..., None]) + X * (u * 2.3)[..., None] + UP * (v * 0.34 * (1 - 0.86 * u))[..., None] + Z * (0.12 * np.sin(u * 7 + i * 2) * u)[..., None]
            m.sheet(P, CANVAS, (MADDER, INDIGO)[i], 0.15 + 0.85 * u)
    m.lamp(T(0, 3.4, 23.5), 1.3, 9.0)
    m.lamp(T(0, 2.4, 21.2), 0.9, 6.0)
    # Lanterns over the audience.
    with m.piece("lampions"):
        a, b = T(-8.6, 11.0, ARCH + 0.1), T(7.7, 6.9, ARCH + 0.1)
        for p, q, sag in ((a, fan(-64, 17.4, TOP + 3.5), 2.2), (a, fan(-20, 17.4, TOP + 3.5), 2.6), (b, fan(28, 17.4, TOP + 3.5), 1.6), (b, fan(66, 17.4, TOP + 3.5), 1.2), (a, b, 1.7)):
            festoon(m, p, q, sag, 1.45, 0.17)
    for phi, r, y in ((-38, 10, 5.2), (6, 9, 5.0), (44, 11, 4.6)):
        m.lamp(fan(phi, r, y), 1.3, 11.0)

    # ================================================================ what is found there
    m.vista(T(-7.9, 11.85, -9.4), "Le haut de la scène", vec(-300, 10, -300))
    m.vista(fan(-30, 17.6, TOP), "Le dernier rang", T(0, 2, -10))
    m.relic(T(0.55, STAGE + 0.02, FRONT - 1.35), "Cahier du souffleur",
            "« Acte III. Il oublie toujours : “Restez.” Ne pas souffler trop vite. Le silence est ce qu’il fait de mieux. »", 20)
    m.relic(fan(22, R0 + STEP * 5.45, RISE * 6 + 0.0), "Programme",
            "« Ce soir : La Mer, la Lune et le Retardataire. Le public est prié d’arriver en retard. » Au crayon : « Venue 212 fois. Je connais la fin. »", 200)
    m.relic(T(-7.6, SIDE, -15.9), "Couronne de fer-blanc",
            "Une couronne découpée dans une boîte de biscuits. À l’intérieur : « Roi : Paul, puis Marthe, puis le chien. »", 40)
    m.gather("herb", fan(-70, 21.5, float(height(21.5)) + 0.05), g(*(T(9.5, 0, -3.0))[[0, 2]]))
    m.gather("mushroom", T(-0.7, m.ground(*T(-0.7, 0, 17.0)[[0, 2]]) + 0.1, 17.0), g(*(T(-10.8, 0, -13))[[0, 2]]))
    m.gather("honey", T(9.2, 1.6, ARCH - 1.75))
    m.gather("copper", T(5.2, STAGE + 0.03, -16.2))
    m.spot("coups", T(-5.9, STAGE + 0.8, FRONT - 1.0))
    m.anchor(T(-8.0, 11.9, ARCH - 0.2), T(-2.4, 10.2, ARCH), T(8.3, 7.0, ARCH - 0.4), T(-7.6, GRID + 0.9, -14), T(7.6, GRID + 0.3, -11.2), T(0, GRID + 0.9, -16.8), *[fan(p, 17.4, TOP + 3.4) for p in (-64, -20, 28, 66)])
    grow(m, rng)
    for x, z, r, s in ((0, 0, 9.5, 0.9), (0, 14, 13, 0.42), (0, 0, 27, 0.42), (-15, -4, 5, 0.6), (15, -4, 5, 0.6)):
        p = T(x, 0, z)
        m.clearing(p[0], p[2], r, s)
    for d in np.arange(27, 60, 9):
        p = T(0, 0, d)
        m.clearing(p[0], p[2], 7, 0.42)
    # Rects cannot turn: small ones follow the shapes.
    for x in np.arange(-9, 10, 3.0):
        for z in np.arange(-18, -6.5, 3.0):
            p = T(x, 0, z)
            m.footprint(p[0] - 1.6, p[2] - 1.6, 3.2, 3.2)
    for phi in np.arange(-84, 85, 12):
        for r in (10.2, 13.0, 15.8, 18.6, 21.2):
            p = fan(phi, r)
            m.footprint(p[0] - 1.5, p[2] - 1.5, 3.0, 3.0)
    m.save(folder, only=only)


def terraces(m, rng, look, plate):
    """Rows of dry stone and grass, three stairs, a vaulted passage in the middle."""
    n = 60
    phis = np.linspace(-90, 90, n + 1)
    with m.piece("gradins", paint=(0.80, 0.77, 0.68), moss=1.25), m.on("wall"):
        # Grass: rows, upper walk, bank; one strip per ring, bumpy.
        rings = [(R0 + STEP * i + 0.16, R0 + STEP * (i + 1) + 0.02, RISE * (i + 1), RISE * (i + 1)) for i in range(ROWS)]
        rings[-1] = (R0 + STEP * (ROWS - 1) + 0.16, R1 + 0.3, TOP, TOP)
        q = np.linspace(R1 + 0.3, R2, 3)
        rings += [(a, b, TOP, TOP) for a, b in zip(q[:-1], q[1:])]
        q = np.linspace(R2, R3, 7)
        rings += [(a, b, float(height(a + 1e-6)), float(height(b))) for a, b in zip(q[:-1], q[1:])]
        for r0, r1, y0, y1 in rings:
            for p0, p1 in zip(phis[:-1], phis[1:]):
                mid = (r0 + r1) / 2
                x0, x1 = np.sin(np.radians(p0)) * mid, np.sin(np.radians(p1)) * mid
                open_cut = mid < 15.0 or mid > 19.9
                if open_cut and min(abs(x0), abs(x1)) < CUT + 0.12 or open_cut and x0 * x1 < 0:
                    continue
                P = []
                for r, p, y in ((r0, p0, y0), (r1, p0, y1), (r1, p1, y1), (r0, p1, y0)):
                    c = fan(p, r)
                    bump = noise(c[None] * 0.9, 3)[0] * 0.045 + noise(c[None] * 0.31, 4)[0] * (0.05 if r < R2 else 0.22) if y > 0.1 else -0.35
                    P.append(fan(p, r, y + bump))
                P = np.array(P)
                nn = unit(np.cross(P[1] - P[0], P[3] - P[0]))
                tri = [[0, 1, 2], [0, 2, 3]]
                if nn[1] < 0:
                    nn, tri = -nn, [[0, 2, 1], [0, 3, 2]]
                m.add(P, nn, P[:, [0, 2]] * 0.8, MOSS, tri, 0.4, 0, tan=vec(1, 0, 0))
                m.collide([[P[i] for i in t] for t in tri])
        # Risers of dry stone.
        for i in range(ROWS):
            r = R0 + STEP * i
            y0, y1 = RISE * i - 0.12, RISE * (i + 1)
            phi = -89.5
            while phi < 89.5:
                w = rng.uniform(0.45, 0.95)
                d = np.degrees(w / r)
                a, x = np.radians(phi + d / 2), np.sin(np.radians(phi + d / 2)) * r
                if (r < 15.0 and abs(x) < CUT + 0.35) or rng.random() < 0.015:
                    phi += d
                    continue
                c = fan(phi + d / 2, r + 0.10, (y0 + y1) / 2 + rng.uniform(-0.03, 0.02))
                out = unit(fan(phi + d / 2, 1.0) - fan(0, 0))
                m.box(c, (w - 0.02, y1 - y0 + rng.uniform(-0.03, 0.03), 0.30 + rng.uniform(-0.03, 0.05)), ASHLAR, x=np.cross(UP, out), wear=float(rng.uniform(0.4, 0.8)))
                phi += d
            for p0, p1 in zip(phis[:-1:2], phis[2::2]):
                if r < 15.0 and min(abs(np.sin(np.radians(p0)) * r), abs(np.sin(np.radians(p1)) * r)) < CUT:
                    continue
                a, b = fan(p0, r, y0), fan(p1, r, y0)
                a1, b1 = fan(p0, r, y1 + 0.01), fan(p1, r, y1 + 0.01)
                m.collide([[a, b, b1], [a, b1, a1]])
        # Stairs between the wedges: one more step in the middle of each row.
        for phi in (-46, 46):
            for i in range(ROWS):
                r = R0 + STEP * i
                out = unit(fan(phi, 1.0) - fan(0, 0))
                for k, y in ((0, RISE * i + RISE / 2), (1, RISE * (i + 1))):
                    m.box(fan(phi, r - 0.24 + 0.48 * k, y - 0.13), (1.35, 0.30, 0.50), ASHLAR, x=np.cross(UP, out), wear=float(rng.uniform(0.4, 0.7)), solid=True)
            m.walk("escalier des gradins", [fan(phi, R0 - 0.9, 0.05), fan(phi, R1 + 0.6, TOP)])
        # Two end walls, sloping with the bank.
        prof = [(R0, -0.4), (R3 - 0.4, -0.4), (R3 - 0.4, 0.35), *[(r, float(height(r)) + 0.35) for r in (23, 21, R2 + 0.2)], (R2, TOP + 0.35), (R1, TOP + 0.35)]
        for i in range(ROWS - 1, -1, -1):
            prof += [(R0 + STEP * (i + 1), RISE * (i + 1) + 0.30), (R0 + STEP * i, RISE * (i + 1) + 0.30)]
        prof = Polygon(prof).buffer(0)
        m.plate(shapely.transform(prof, lambda q: q * [-1, 1]), T(0, 0, -0.5), -X, UP, 0.55, ASHLAR, **plate)
        m.plate(prof, T(0, 0, -0.5), -X, UP, 0.55, ASHLAR, **plate)
        # Passage: cheeks up to the grass, vault under the last rows.
        cheek = Polygon([(R0 + 0.05, -0.4), (22.6, -0.4), (22.6, 0.5), (21.4, 1.5), (19.95, 3.25), (15.0, 3.25), *[p for i in range(6, -1, -1) for p in ((R0 + STEP * (i + 1), RISE * (i + 1) + 0.22), (R0 + STEP * i, RISE * (i + 1) + 0.22))]]).buffer(0)
        m.plate(shapely.transform(cheek, lambda q: q * [-1, 1]), T(-CUT, 0, 0), -Z, UP, 0.42, ASHLAR, back_face=False, **plate)
        m.plate(cheek, T(CUT, 0, 0), Z, UP, 0.42, ASHLAR, back_face=False, **plate)
        a = np.linspace(0, np.pi, 9)
        vault = [(np.cos(t) * CUT, 1.75 + np.sin(t) * 0.92) for t in a]
        for z0, z1 in zip(np.linspace(15.0, 19.9, 6)[:-1], np.linspace(15.0, 19.9, 6)[1:]):
            for (x0, y0), (x1, y1) in zip(vault[:-1], vault[1:]):
                P = [T(x0, y0, z0), T(x1, y1, z0), T(x1, y1, z1), T(x0, y0, z1)]
                mid = (P[0] + P[2]) / 2
                nn = unit(T(0, 1.6, (z0 + z1) / 2) - mid)
                tri = np.array([[0, 1, 2], [0, 2, 3]])
                if np.cross(P[1] - P[0], P[2] - P[0]) @ nn < 0:
                    tri = tri[:, ::-1]
                m.add(P, nn, [[z0, x0], [z0, x1], [z1, x1], [z1, x0]], BRICK, tri, 0.4, 0, tan=Z)
        m.collide_box(T(0, 2.9, 17.4), X, UP, Z, vec(CUT + 0.3, 0.22, 2.45))
        for z, s in ((19.95, 1), (15.0, -1)):                       # its two mouths
            half = 2.5 if s > 0 else 1.7
            face = Polygon([(-half, 1.2 if s > 0 else 2.4), (-half, 3.45), (half, 3.45), (half, 1.2 if s > 0 else 2.4), (CUT + 0.4, -0.3), (-CUT - 0.4, -0.3)]) if s > 0 else rect(-half, 1.7, half, 3.42)
            face = face.difference(Polygon([(-CUT, -1), *vault[::-1], (CUT, -1)]))
            m.plate(face, T(0, 0, z), X * s, UP, 0.5, ASHLAR, **plate)
            for k in range(11):
                t = np.pi * (k + 0.5) / 11
                m.box(T(np.cos(t) * (CUT + 0.20), 1.75 + np.sin(t) * 1.13, z + 0.03 * s), (0.40, 0.33, 0.24), ASHLAR, x=unit(X * np.cos(t) + UP * np.sin(t)), y=unit(-X * np.sin(t) + UP * np.cos(t)), wear=0.4)
        # Paved round in front of the stage.
        for r0, r1, k in ((0.0, 1.1, 1), (1.2, 2.6, 9), (2.7, 4.2, 15), (4.3, 5.8, 21), (5.9, 7.3, 27)):
            for j in range(k):
                if rng.random() < (0.05 if r0 < 4 else 0.22):
                    continue
                a0, a1 = 360 * (j + 0.02) / k + r0 * 9, 360 * (j + 0.98) / k + r0 * 9
                pts = [fan(a, r1) for a in np.linspace(a0, a1, 4)] + ([fan(a, r0) for a in np.linspace(a1, a0, 4)] if r0 else [])
                if r0 == 0:
                    pts = [fan(a, r1) for a in np.linspace(0, 330, 12)]
                poly = Polygon([(p[0], -p[2]) for p in pts])
                y = 0.10 + rng.uniform(-0.015, 0.02)
                m.plate(poly.buffer(0), vec(0, y, 0), vec(1, 0, 0), vec(0, 0, -1), 0.16, ASHLAR, back_face=False, chips=0.6, bevel=0.025, min_area=0.02, solid=False)
        m.slab_solid(ring(0, 0, 7.4, 24), 0.10, 0.2)
        m.walk("passage", [T(0, 0.02, 23.4), T(0, 0.02, 15), T(0, 0.02, 9.2), T(0, 0.1, 4)])
    m.lamp(T(0, 1.9, 17.5), 0.6, 5.0, (1.0, 0.72, 0.42))
    m.lamp(T(0, 1.8, 15.4), 0.7, 4.5, (0.95, 1.0, 0.82), "day")
    with m.piece("gradins"), m.on("craft"):
        board(m, "theatre", T(0, 3.02, 20.05) + UP * 0.72, X, UP, 3.6)
        for s in (-1, 1):
            m.rod([T(s * 1.55, 3.2, 20.0), T(s * 1.55, 4.15, 20.0)], 0.035, FER, METAL, 6)
        # A board on its foot, beside the way in.
        for s in (-1, 1):
            m.bar(T(3.1 + s * 0.55, m.ground(*T(3.1, 0, 22.6)[[0, 2]]) - 0.2, 22.4), T(3.1 + s * 0.55, 1.75, 22.3), 0.07, 0.07, ROUGE, PEINT, wear=0.6)
        board(m, "soir", T(3.1, 1.45, 22.42), X, UP, 1.35)


def colonnade(m, rng, look):
    """Broken columns along the upper walk, tied by what is left of a trellis."""
    phis = [-80, -64, -48, -34, -20, 20, 34, 50, 66, 80]
    hs = [2.2, 3.5, 3.5, 1.1, 3.5, 3.5, 3.5, 0.7, 3.5, 2.6]
    with m.piece("colonnes", **look), m.on("wall"):
        for phi, h in zip(phis, hs):
            o = fan(phi, 17.4, TOP - 0.1)
            m.box(o + UP * 0.12, (0.78, 0.34, 0.78), ASHLAR, x=unit(fan(phi, 1)), wear=0.5)
            y, r = 0.29, 0.255
            prof = [(r * 1.35, 0), (r * 1.35, 0.06), (r * 1.1, 0.12), (r, 0.2), (r * 0.97, h - 0.5), (r * 0.90, h - 0.35)]
            whole = h > 3.4
            m.lathe(o + UP * y, prof + ([(r * 1.2, h - 0.28), (r * 1.45, h - 0.16), (r * 1.45, h - 0.12)] if whole else [(r * 0.5, h - 0.42 + 0.2), (0.0, h - 0.25)]), ASHLAR, 0, 14)
            if whole:
                m.box(o + UP * (h + 0.21), (0.80, 0.16, 0.80), ASHLAR, x=unit(fan(phi, 1)), wear=0.4)
            else:
                p = fan(phi + 5, 18.4, TOP)
                m.lathe(p + UP * 0.22, [(0.0, -0.6), (0.25, -0.6), (0.24, 0.5), (0.0, 0.55)], ASHLAR, 0, 12, axis=unit(fan(phi + 60, 1)))
            m.collide_box(o + UP * (h / 2 + 0.1), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.28, h / 2 + 0.1, 0.28))
        for a, b in ((-64, -48), (20, 34)):                          # two lintels still in place
            p, q = fan(a, 17.4, TOP + 3.5 + 0.40), fan(b, 17.4, TOP + 3.5 + 0.40)
            m.box((p + q) / 2, (np.linalg.norm(q - p) + 0.7, 0.42, 0.55), ASHLAR, x=unit(q - p), wear=0.5, solid=True)
    with m.piece("colonnes"):
        for a, b in ((-48, -34), (-34, -20), (34, 50), (66, 80), (-80, -64)):
            m.rail([fan(a + 1.5, 18.1, TOP), fan((a + b) / 2, 18.2, TOP), fan(b - 1.5, 18.1, TOP)], 0.95, 1.7)
    # Someone still comes: a chair, a rug, a lantern, a basket.
    c = fan(22, R0 + STEP * 5.5, RISE * 6)
    m.thing("chaise", fan(17.5, R0 + STEP * 5.5, RISE * 6), 225 + 17.5 + 180, 0.7)
    m.model("plaid_a", fan(26, R0 + STEP * 5.45, RISE * 6 + 0.03), 225 - 26, False, 0.8, 70.0)
    m.thing("lanterne", fan(20, R0 + STEP * 5.62, RISE * 6), 10)
    m.thing("panier", fan(28.5, R0 + STEP * 5.6, RISE * 6), 70)
    for phi, i, d in ((-24, 2, 8), (-31, 2, -14), (-27.5, 4, 20), (58, 3, -9), (33, 1, 6)):
        m.thing("chaise", fan(phi, R0 + STEP * (i + 0.52), RISE * (i + 1)), 225 + 180 - phi + d, 0.7)


def stage(m, rng, look):
    """Boards, painted front, shells of the footlights, prompter's box."""
    w = 8.7
    with m.piece("scene", **look):
        floor = T.poly([(-w, FRONT), (w, FRONT), (w, BACK), (-w, BACK)])
        trap = T.poly([(3.3, -15.2), (4.7, -15.2), (4.7, -16.4), (3.3, -16.4)])
        hole = T.poly([(4.2, -7.4), (6.2, -7.2), (6.6, -8.3), (5.3, -8.6), (4.4, -8.2)])
        with m.on("wall"):
            m.plate(T.poly([(-w, FRONT - 0.1), (w, FRONT - 0.1), (w, FRONT - 0.5), (-w, FRONT - 0.5)]) if False else rect(-w, -0.4, w, STAGE - 0.08), T(0, 0, FRONT - 0.02), X, UP, 0.4, ASHLAR, us=np.arange(-9, 10, 1.45), vs=(0.4,), chips=0.5)
            for s in (-1, 1):
                m.plate(rect(-10.2 if s > 0 else 0, -0.4, 0 if s > 0 else 10.2, STAGE - 0.08), T(s * w, 0, FRONT - 0.02), -Z * s if s > 0 else -Z * s, UP, 0.4, ASHLAR, us=np.arange(-11, 12, 1.45), chips=0.5) if s < 0 else \
                    m.plate(rect(0, -0.4, 10.2, STAGE - 0.08), T(s * w, 0, FRONT - 0.02), -Z, UP, 0.4, ASHLAR, us=np.arange(-11, 12, 1.45), chips=0.5)
        m.deck(floor.difference(hole), STAGE, along=225.0, width=0.23, t=0.06, joists=False, worn=0.015, ragged=0.03)
        with m.on("wood"):
            for x in np.arange(-w + 0.6, w, 2.4):
                m.bar(T(x, STAGE - 0.16, FRONT - 0.1), T(x, STAGE - 0.16, BACK), 0.14, 0.20, TIMBER, RAW, wear=rng.random())
            for z in (-9.5, -12.5, BACK + 0.1):
                m.bar(T(-w, STAGE - 0.34, z), T(w, STAGE - 0.34, z), 0.16, 0.20, TIMBER, RAW, wear=rng.random())
                for x in np.arange(-w + 0.3, w + 0.1, 2.75):
                    p = T(x, 0, z)
                    m.log(vec(p[0], m.ground(p[0], p[2]) - 0.3, p[2]), p + UP * (STAGE - 0.4), 0.11, TIMBER, RAW, 7, 0.01)
        # Steps at both ends of the front.
        for s in (-1, 1):
            m.flight(T(s * 7.4, 0.02, FRONT + 1.75), T(s * 7.4, STAGE, FRONT - 0.05), 1.7, rails=(False, False), step=0.19)
    with m.piece("scene"), m.on("craft"):
        n = 11                                                       # painted panels on the front
        for i in range(n):
            x0, x1 = -6.3 + 12.6 * i / n, -6.3 + 12.6 * (i + 1) / n
            z = FRONT + 0.012
            quad(m, T(x0 + 0.05, 0.12, z), T(x1 - 0.05, 0.12, z), T(x1 - 0.05, 0.98, z), T(x0 + 0.05, 0.98, z), (GRENAT, VERT)[i % 2], PEINT, 0.42 + 0.2 * rng.random())
            for k in range(7):                                       # a gilded fan in each
                a0, a1 = np.pi * (k + 0.1) / 7, np.pi * (k + 0.9) / 7
                c = T((x0 + x1) / 2, 0.24, z + 0.012)
                quad(m, c + X * np.cos(a0) * 0.10 + UP * np.sin(a0) * 0.10, c + X * np.cos(a0) * 0.44 + UP * np.sin(a0) * 0.60, c + X * np.cos(a1) * 0.44 + UP * np.sin(a1) * 0.60, c + X * np.cos(a1) * 0.10 + UP * np.sin(a1) * 0.10, OR if k % 2 else CREME, DORE if k % 2 else PEINT, 0.35, True)
            m.bar(T(x0, 0.05, z + 0.03), T(x0, 1.05, z + 0.03), 0.10, 0.07, OR, DORE, up=Z, wear=0.5)
        m.bar(T(6.3, 0.05, FRONT + 0.04), T(6.3, 1.05, FRONT + 0.04), 0.10, 0.07, OR, DORE, up=Z, wear=0.5)
        for y in (0.06, 1.05):
            m.bar(T(-6.36, y, FRONT + 0.05), T(6.36, y, FRONT + 0.05), 0.12, 0.11, BRUN, PEINT, up=UP, wear=0.5)
        # Shells: a fan of seven flutes curved over each flame.
        shells = []
        for i in range(13):
            x = -6.0 + i
            if abs(x) < 0.4:
                continue
            c = T(x, STAGE + 0.02, FRONT - 0.34)
            f = 9
            for k in range(f):
                a0, a1 = np.pi * k / f, np.pi * (k + 1) / f
                am = (a0 + a1) / 2
                rows = []
                for t in np.linspace(0, 1, 5):
                    lift = lambda a, r, dz: c + X * np.cos(a) * r + UP * np.sin(a) * r + Z * dz
                    r = 0.05 + 0.27 * np.sin(t * 1.45)
                    dz = 0.20 * t * t
                    rows.append((lift(a0, r, dz), lift(am, r * 1.04, dz + 0.025), lift(a1, r, dz)))
                for (p0, p1, p2), (q0, q1, q2) in zip(rows[:-1], rows[1:]):
                    quad(m, p0, p1, q1, q0, LAITON, METAL, 0.45, True)
                    quad(m, p1, p2, q2, q1, LAITON, METAL, 0.45, True)
            globe(m, c - Z * 0.07 + UP * 0.10, 0.055, MIEL, 7, 5, own=0.5 + 0.4 * rng.random())
            m.lathe(c - Z * 0.07, [(0.06, 0.0), (0.04, 0.03), (0.025, 0.06)], LAITON, METAL, 8)
            shells.append(c - Z * 0.09 + UP * 0.10)
        m.plan["footlights"] = shells
        # Prompter's box.
        o = T(0, STAGE, FRONT - 0.55)
        a = np.linspace(0, np.pi, 9)
        for t0, t1 in zip(a[:-1], a[1:]):
            p = lambda t, z, r=1.0: o + X * np.cos(t) * 0.46 * r + UP * np.sin(t) * 0.52 * r + Z * z
            quad(m, p(t0, 0.36, 1.12), p(t0, -0.30), p(t1, -0.30), p(t1, 0.36, 1.12), BRUN, PEINT, 0.5, True)
            quad(m, p(t0, 0.37, 1.12), p(t0, 0.37, 0.98), p(t1, 0.37, 0.98), p(t1, 0.37, 1.12), OR, DORE, 0.4, True)
        m.collide_box(o + UP * 0.25, X, UP, Z, vec(0.44, 0.25, 0.32))
        # The staff of the three knocks, wrapped in red velvet, against the arch.
        s = T(-6.25, STAGE, FRONT - 1.25)
        m.rod([s, s + UP * 1.55 - X * 0.22 - Z * 0.20], 0.035, BRUN, PEINT, 8)
        m.rod([s + UP * 0.72 - X * 0.10 - Z * 0.09, s + UP * 1.18 - X * 0.165 - Z * 0.15], 0.046, ROUGE, PEINT, 9)
        for t in np.linspace(0.2, 1.5, 9):
            m.lathe(s + UP * t - X * 0.22 * t / 1.55 - Z * 0.20 * t / 1.55, [(0.042, 0.0), (0.050, 0.008), (0.042, 0.016)], OR, DORE, 8)
    m.thing("tabouret", T(-5.2, STAGE, FRONT - 2.0), 30)


def arch(m, rng, look, plate):
    """Stone arch of the stage: whole on the left, fallen on the right."""
    F = Collapse(13)
    F.bite(T(6.6, 11.6, ARCH - 0.8), (5.6, 4.9, 5.6), 0.20)
    F.bite(T(9.9, 5.2, ARCH - 0.8), (1.2, 1.6, 2.0), 0.25)
    ok = lambda p, b=0.0: bool(F(np.asarray(p, float)[None], b)[0] > 0)
    a = np.linspace(0, np.pi, 25)
    ell = [(np.cos(t) * 6.6, 6.2 + np.sin(t) * 3.3) for t in a]
    opening = Polygon([(6.6, -1), *ell, (-6.6, -1)])
    body = rect(-10.0, -0.4, 10.0, 11.6).difference(opening)
    with m.piece("arche", **look), m.on("wall"):
        m.plate(body, T(0, 0, ARCH), X, UP, 1.6, RENDER, PLASTER, ASHLAR, field=F, rebar=0.0, **plate)
        for t0, t1 in zip(a[:-1], a[1:]):                            # voussoirs
            t = (t0 + t1) / 2
            p = T(np.cos(t) * 6.95, 6.2 + np.sin(t) * 3.65, ARCH + 0.02)
            if ok(p, -0.3):
                key = abs(t - np.pi / 2) < 0.1
                m.box(p + (UP * 0.12 if key else 0), (0.95 if key else 0.70, 0.86, 0.30 if not key else 0.5), ASHLAR, x=unit(X * np.cos(t) * 3.3 + UP * np.sin(t) * 6.6), y=unit(-X * np.sin(t) * 6.6 + UP * np.cos(t) * 3.3), wear=float(rng.uniform(0.2, 0.5)))
        for s in (-1, 1):                                            # pilasters, their bases and heads
            y = -0.3
            while y < 9.9:
                h = rng.uniform(0.6, 0.85)
                p = T(s * 8.35, y + h / 2, ARCH + 0.08)
                if ok(p, -0.3):
                    m.box(p, (1.62, h - 0.018, 0.30), ASHLAR, x=X, wear=float(rng.uniform(0.2, 0.5)))
                y += h
            m.box(T(s * 8.35, 0.35, ARCH + 0.16), (2.1, 1.5, 0.5), ASHLAR, x=X, wear=0.5, solid=True)
            for y, w, d in ((6.05, 2.2, 0.55), (10.05, 2.1, 0.5), (10.35, 2.4, 0.7)):
                p = T(s * 8.35, y, ARCH + 0.12)
                if ok(p, -0.3):
                    m.box(p, (w, 0.30, d), ASHLAR, x=X, wear=0.4)
        x = -10.4
        while x < 9.9:                                               # cornice
            w = rng.uniform(0.8, 1.2)
            p = T(x + w / 2, 11.68, ARCH - 0.75)
            if ok(p, -0.2):
                m.box(p, (w - 0.015, 0.30, 2.15), ASHLAR, x=X, wear=float(rng.uniform(0.2, 0.6)), solid=True)
                m.box(p - UP * 0.26 + Z * 0.0, (w - 0.015, 0.24, 1.85), ASHLAR, x=X, wear=float(rng.uniform(0.2, 0.6)))
            x += w
        # What came down, at the foot of the right pier.
        c = T(9.4, 0, ARCH + 1.9)
        h = m.heap((c[0], c[2]), (3.0, 2.5), 1.7, RUBBLE, 5, 0.42, 1.3)
        for k in range(20):
            q = T(9.2 + rng.normal() * 1.5, 0, ARCH + 2.2 + abs(rng.normal()) * 1.5)
            s = rng.uniform(0.4, 1.0)
            m.chunk((q[0], max(float(h(q[0], q[2])), m.ground(q[0], q[2])) + s * 0.12, q[2]), (s, s * 0.6, s * 0.75), ASHLAR, flat=True, solid=s > 0.6)
        # Lintel stones on the stage.
        for x, z, s in ((5.0, -9.6, 0.85), (6.0, -9.0, 0.7), (5.6, -10.6, 0.55)):
            q = T(x, STAGE + s * 0.2, z)
            m.chunk(q, (s, s * 0.6, s * 0.8), ASHLAR, flat=True, solid=True)
    with m.piece("arche"), m.on("craft"):
        # Bell and garland in gilded plaster over the crown of the arch.
        c = T(0, 9.95, ARCH + 0.34)
        if ok(c, 0):
            m.lathe(c - UP * 0.18, [(0.0, 0.08), (0.30, 0.0), (0.36, 0.0), (0.27, 0.12), (0.20, 0.30), (0.17, 0.50), (0.10, 0.60), (0.0, 0.62)], OR, DORE, 14, squash=0.6)
            globe(m, c - UP * 0.24, 0.07, OR, 8, 5, matter=DORE)
        for s in (-1, 1):
            t = np.linspace(0, 1, 11)
            line = [c + X * s * (0.35 + 2.2 * q) + UP * (0.35 - 0.55 * np.sin(q * np.pi) - 0.25 * q * q) for q in t]
            line = [p for p in line if ok(p, 0.35)]
            if len(line) > 2:
                m.rod(line, 0.055, OR, DORE, 6)
            for q in t[1:]:
                p = c + X * s * (0.35 + 2.2 * q) + UP * (0.35 - 0.55 * np.sin(q * np.pi) - 0.25 * q * q)
                if ok(p, 0.35):
                    globe(m, p, 0.085, (OR, MIEL)[int(rng.integers(2))], 7, 5, 0.9, DORE, 0.5)
        # A gilded sun on the crown of the arch: it catches the light from the other side of the valley.
        c = T(-1.4, 13.55, ARCH - 0.75)
        for z in (-1, 1):
            m.rod([c - UP * 0.4 + X * 0.35 * z, T(-1.4 + 0.75 * z, 11.7, ARCH - 0.75)], 0.045, FER, METAL, 6)
            m.rod([c, T(-1.4 + 0.3 * z, 11.8, ARCH - 1.6)], 0.030, FER, METAL, 6)
        m.lathe(c - Z * 0.16, [(0.0, -0.02), (0.40, 0.01), (0.72, 0.12), (0.80, 0.16), (0.72, 0.20), (0.40, 0.31), (0.0, 0.34)], OR, DORE, 28, axis=Z)
        m.lathe(c - Z * 0.03, [(0.80, 0.0), (0.88, 0.03), (0.80, 0.06)], LAITON, METAL, 28, axis=Z)
        for k in range(20):
            a = TAU * k / 20
            u = X * np.cos(a) + UP * np.sin(a)
            v = -X * np.sin(a) + UP * np.cos(a)
            L, w = (1.62, 0.13) if k % 2 == 0 else (1.28, 0.10)
            pts = [0.86, 1.05, 1.25, L]
            for (r0, w0, b0), (r1, w1, b1) in zip(((0.84, w, 0.0), (0.84 + (L - 0.84) * 0.4, w * 0.9, 0.05), (0.84 + (L - 0.84) * 0.75, w * 0.45, -0.03)), ((0.84 + (L - 0.84) * 0.4, w * 0.9, 0.05), (0.84 + (L - 0.84) * 0.75, w * 0.45, -0.03), (L, 0.01, 0.0))):
                bend = 1.0 if k % 2 else 0.0
                quad(m, c + u * r0 - v * (w0 - b0 * bend), c + u * r0 + v * (w0 + b0 * bend), c + u * r1 + v * (w1 + b1 * bend), c + u * r1 - v * (w1 - b1 * bend), OR, DORE, 0.35, True)
        for x in (-0.27, 0.27):                                       # its face, asleep in the afternoon
            m.rod([c + X * x + X * np.cos(t) * 0.15 - UP * (np.sin(t) * 0.06 - 0.14) + Z * 0.165 for t in np.linspace(0, np.pi, 7)], 0.022, BRUN, PEINT, 5)
        m.rod([c + X * 0.26 * t + UP * (0.12 * t * t - 0.32) + Z * 0.165 for t in np.linspace(-1, 1, 7)], 0.022, BRUN, PEINT, 5)
        m.rod([c + UP * 0.12 + Z * 0.19, c - UP * 0.10 + X * 0.03 + Z * 0.23, c - UP * 0.13 - X * 0.04 + Z * 0.18], 0.028, OR, DORE, 6)
        m.collide_box(c, X, UP, Z, vec(1.1, 1.1, 0.16))
        # Two bunches of red cloth, torn low.
    with m.piece("arche"):
        for x0, x1, y1, y0, dye in ((-6.3, -3.9, 9.2, STAGE + 0.15, MADDER), (4.9, 6.2, 6.6, 3.0, MADDER)):
            u, v = np.meshgrid(np.linspace(0, 1, 27), np.linspace(0, 1, 10), indexing="ij")
            tie = 1 - 0.62 * np.exp(-((v - 0.62) / 0.16) ** 2)
            edge = x0 if x0 < 0 else x1
            w = (x1 - x0) * tie
            xx = edge + (u * w if x0 < 0 else -u * w)
            yy = y1 + (y0 - y1) * v + 0.25 * np.sin(u * 21) * v * (0.5 if x0 < 0 else 2.2)
            head = 6.2 + 3.3 * np.sqrt(np.clip(1 - (xx / 6.6) ** 2, 0, 1)) + 0.2
            yy = np.minimum(yy, head) if x0 < 0 else yy
            P = T.o + X * xx[..., None] + UP * yy[..., None] + Z * (ARCH - 1.95 + 0.17 * np.sin(u * 44) * (0.45 + 0.55 * tie))[..., None]
            m.sheet(P, CANVAS, dye, 0.10 + 0.35 * v)
            with m.on("craft"):
                q = T((edge + (w[13, 6] * 0.5 if x0 < 0 else -w[13, 6] * 0.5)), y1 + (y0 - y1) * 0.62, ARCH - 1.95)
                m.lathe(q - UP * 0.05, [(0.50, 0), (0.54, 0.05), (0.50, 0.10)], OR, DORE, 14, squash=0.55)
        with m.on("wood"):
            m.log(T(-6.5, 9.35, ARCH - 1.95), T(-3.0, 9.6, ARCH - 1.95), 0.05, TIMBER, RAW, 6, 0.01, solid=False)
            m.log(T(4.4, 6.7, ARCH - 1.95), T(7.4, 6.55, ARCH - 1.95), 0.05, TIMBER, RAW, 6, 0.01, solid=False)
    m.thing("buste", T(-8.35, 6.22, ARCH + 0.30), 225, 0.0, 1.0)
    # Ivy on the outer side of the left pier, up to the top.
    y0 = m.ground(*T(-10.2, 0, ARCH - 0.8)[[0, 2]])
    y = y0
    while y < 11.5:
        h = min(4.0, 11.85 - y)
        m.climb(T(-10.02, y + h / 2, ARCH - 0.8), -X, 0.78, h / 2 + 0.1, side=Z)
        y += h


def machinery(m, rng):
    """Timber frame, side walk, grid, ropes and counterweights."""
    posts = [(-7.35, -11.2), (7.35, -11.2), (-7.35, -16.9), (7.35, -16.9), (0.0, -17.1)]
    with m.piece("cintre"), m.on("wood"):
        for x, z in posts:
            h = GRID + 0.6 if x < 5 else (GRID - 0.3)
            m.bar(T(x, STAGE - 0.1, z), T(x, h, z), 0.26, 0.26, TIMBER, RAW, wear=rng.random(), solid=True)
        for z in (-11.2, -13.1, -15.0, -16.9):
            m.bar(T(-8.3, GRID - 0.22, z), T(8.0, GRID - 0.22, z), 0.20, 0.28, TIMBER, RAW, wear=rng.random())
        for x in (-8.2, -6.75, 7.35):
            m.bar(T(x, GRID - 0.44, -10.9), T(x, GRID - 0.44, -17.4), 0.20, 0.24, TIMBER, RAW, wear=rng.random())
        for (x, z), (dx, dz) in (((-7.35, -11.2), (1.6, 0)), ((-7.35, -16.9), (1.6, 0)), ((7.35, -11.2), (-1.6, 0)), ((7.35, -16.9), (-1.6, 0)), ((-7.35, -11.2), (0, -1.6)), ((-7.35, -16.9), (0, 1.6)), ((7.35, -11.2), (0, -1.6)), ((7.35, -16.9), (0, 1.6)), ((0, -17.1), (1.6, 0)), ((0, -17.1), (-1.6, 0))):
            m.bar(T(x, GRID - 2.1, z), T(x + dx, GRID - 0.5, z + dz), 0.14, 0.16, TIMBER, RAW, wear=rng.random())
        for z in (-11.2, -14.0, -16.9):
            m.bar(T(-8.6, SIDE - 0.18, z), T(-6.8, SIDE - 0.18, z), 0.16, 0.22, TIMBER, RAW, wear=rng.random())
            m.bar(T(-8.55, SIDE - 0.2, z), T(-7.4, SIDE - 1.4, z), 0.10, 0.12, TIMBER, RAW, wear=rng.random())
    with m.piece("cintre"):
        m.deck(T.poly([(-8.6, -10.3), (-6.85, -10.3), (-6.85, -17.1), (-8.6, -17.1)]).difference(T.poly([(-7.5, -11.05), (-7.2, -11.05), (-7.2, -11.35), (-7.5, -11.35)])), SIDE, along=135, width=0.23, worn=0.02)
        m.deck(T.poly([(-8.5, -11.9), (-6.5, -11.9), (-6.5, -15.6), (8.0, -15.6), (8.0, -17.4), (-8.5, -17.4)]), GRID, along=135, width=0.23, worn=0.03)
        m.deck(T.poly([(-7.25, -10.1), (-6.5, -10.1), (-6.5, -12.0), (-7.25, -12.0)]), GRID + 0.02, along=135, width=0.23, worn=0.0, joists=False)
        with m.fine(120.0):
            m.rail([T(-6.5, GRID, -10.4), T(-6.5, GRID, -13.0), T(-6.5, GRID, -15.6), T(-2.0, GRID, -15.6), T(2.0, GRID, -15.6), T(7.9, GRID, -15.6), T(7.9, GRID, -17.3), T(0, GRID, -17.3), T(-8.4, GRID, -17.3), T(-8.4, GRID, -12.0)], 1.0, 1.8)
            m.rail([T(-6.9, SIDE, -10.6), T(-6.9, SIDE, -14.35)], 1.0, 1.7)
            m.rail([T(-6.9, SIDE, -15.35), T(-6.9, SIDE, -17.0), T(-8.5, SIDE, -17.0), T(-8.5, SIDE, -10.6)], 1.0, 1.7)
        m.ladder(T(-6.62, STAGE, -14.85), T(-6.80, SIDE, -14.85), X, 0.5)
        m.ladder(T(-7.95, SIDE, -10.52), T(-7.95, 11.75, -10.38), -Z, 0.5)
        with m.on("wood"):                                           # ropes on their pins, sandbags
            for i, z in enumerate(np.linspace(-12.0, -14.0, 6)):
                m.rod([T(-6.98, SIDE + 0.95, z), T(-7.0, GRID - 0.1, z)], 0.014, CANVAS, OCHRE, 4)
                m.rod([T(-6.98, SIDE + 0.75, z), T(-6.98, SIDE + 1.15, z)], 0.02, TIMBER, RAW, 5)
                if i % 2:
                    q = T(-7.12, GRID - 1.2 - 0.5 * i, z)
                    m.lathe(q, [(0.0, -0.42), (0.11, -0.40), (0.15, -0.2), (0.13, -0.04), (0.04, 0.04), (0.05, 0.10), (0.0, 0.10)], CANVAS, OCHRE, 9)
        with m.on("craft"):                                          # drum of the waves, at the side of the stage
            c = T(6.6, STAGE + 0.75, -12.6)
            m.lathe(c - Z * 0.75, [(0.0, 0.0), (0.42, 0.0), (0.42, 0.08), (0.24, 0.10), (0.24, 1.40), (0.42, 1.42), (0.42, 1.5), (0.0, 1.5)], BRUN, PEINT, 16, axis=Z)
            for k in range(4):
                a = k * TAU / 4 + 0.4
                m.rod([c + Z * 0.82, c + Z * 0.82 + X * np.cos(a) * 0.62 + UP * np.sin(a) * 0.62], 0.030, ROUGE, PEINT, 7)
            for z in (-0.65, 0.65):
                m.bar(c + Z * z - X * 0.4 - UP * 0.75, c + Z * z, 0.10, 0.10, BRUN, PEINT, wear=0.5)
                m.bar(c + Z * z + X * 0.4 - UP * 0.75, c + Z * z, 0.10, 0.10, BRUN, PEINT, wear=0.5)
            for z in (-0.4, -0.1, 0.25):
                m.rod([c + Z * z - X * 0.24, c + Z * z - X * 2.6 - UP * 0.55], 0.012, OCRE, PEINT, 4)
            m.collide_box(c - UP * 0.2, X, UP, Z, vec(0.45, 0.6, 0.85))


def blob(cx, y0, y1, w, seed, bumps=9, base=0.35):
    """Outline of a painted tree."""
    r = np.random.default_rng(seed)
    a = np.linspace(0, TAU, 60, endpoint=False)
    rad = 1 + 0.10 * np.abs(np.sin(a * bumps / 2 + r.uniform(0, 3))) + 0.05 * np.sin(a * 3 + r.uniform(0, 6))
    return Polygon(np.stack([cx + np.cos(a) * w / 2 * rad, (y0 + y1) / 2 + np.sin(a) * (y1 - y0) / 2 * rad], 1)).buffer(0)


def scenery(m, rng):
    """Painted canvases, cut-out trees."""
    with m.piece("decors"):
        def cloth(x0, x1, y0, y1, z, uv, torn, free, nu=22, nv=12, turn=0.0, sag=0.0):
            """uv: x0, y0, x1, y1 in pixels of the 1024 sheet."""
            u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
            xx, yy = x0 + (x1 - x0) * u, y1 + (y0 - y1) * v
            cx, cy = (x0 + x1) / 2, y1
            dx, dy = xx - cx, yy - cy
            xx, yy = cx + dx * np.cos(turn) - dy * np.sin(turn), cy + dx * np.sin(turn) + dy * np.cos(turn)
            yy = yy - sag * np.sin(np.pi * u) * (1 - v)
            zz = z + 0.10 * np.sin(u * 17 + 1) * v + 0.05 * np.sin(u * 41) * v
            P = (T.o + X * xx[..., None] + UP * yy[..., None] + Z * zz[..., None]).reshape(-1, 3)
            U = np.stack([uv[0] + (uv[2] - uv[0]) * u, -(uv[1] + (uv[3] - uv[1]) * v)], -1).reshape(-1, 2) / 1024
            i = (np.arange(nu - 1)[:, None] * nv + np.arange(nv - 1)[None]).ravel()
            tri = np.concatenate([np.stack([i, i + 1, i + nv + 1], 1), np.stack([i, i + nv + 1, i + nv], 1)])
            m.add(P, Z, U, 0, tri, (free * v).ravel(), 0, tan=X, surf="toile", occ=np.broadcast_to(torn(u, v), u.shape).ravel())
        cloth(-6.4, 6.4, 1.45, 8.25, -15.35, (6, 6, 1018, 536), lambda u, v: 0.22 + 0.50 * smooth(0.55, 1.0, v) + 0.35 * smooth(0.72, 1.0, u) * smooth(0.3, 1.0, v), 0.55, 26, 14)
        cloth(-6.6, 6.7, 7.1, 9.9, -11.7, (4, 552, 1020, 742), lambda u, v: 0.25 + 0.55 * smooth(0.3, 1.0, v) * (0.5 + 0.5 * np.sin(u * 9 + 1)) + 0.3 * smooth(0.75, 1.0, u), 0.35, 24, 6)
        cloth(1.7, 7.2, 3.9, 7.4, -13.95, (520, 812, 1020, 1020), lambda u, v: 0.30 + 0.55 * smooth(0.4, 1.0, v), 0.7, 14, 8, turn=-0.20)
        cloth(-7.0, -3.4, 4.6, 8.8, -13.2, (8, 812, 380, 1020), lambda u, v: 0.28 + 0.6 * smooth(0.35, 1.0, v), 0.6, 10, 9, turn=0.04)
        with m.on("wood"):
            for x0, x1, y, z, drop in ((-6.7, 6.7, 8.3, -15.35, 0), (-6.9, 7.0, 9.95, -11.7, 0), (1.5, 7.4, 7.45, -13.95, -1.2), (-7.2, -3.2, 8.85, -13.2, 0.15)):
                a, b = T(x0, y - drop / 2, z), T(x1, y + drop / 2, z)
                m.log(a, b, 0.045, TIMBER, RAW, 7, 0.004, solid=False)
                for p in (a + (b - a) * 0.06, b - (b - a) * 0.06):
                    m.rod([p, vec(p[0], GRID, p[2])], 0.012, CANVAS, OCHRE, 4)
        # Cut-out trees, three deep on each side.
        for i, (x, z, h, w, hues, seed) in enumerate(((-5.7, -11.2, 5.0, 2.7, (VERT, SAUGE), 3), (-5.1, -12.6, 4.2, 2.3, (SAUGE, MIEL), 4), (-4.7, -14.3, 3.5, 1.9, (TURQUOISE, SAUGE), 5),
                                                      (4.2, -13.1, 3.6, 2.0, (SAUGE, MIEL), 7), (4.0, -14.6, 3.1, 1.7, (TURQUOISE, SAUGE), 8))):
            O = T(x, STAGE, z)
            trunk = Polygon([(-0.16, 0), (0.16, 0), (0.10, h * 0.55), (-0.10, h * 0.55)])
            crown = blob(0, h * 0.30, h, w, seed)
            tiles(m, trunk, O, X, UP, BRUN, PEINT, 0.4, 3.0)
            tiles(m, crown, O, X, UP, hues[0], PEINT, 0.42, 3.0, lift=0.004)
            for k in range(3):
                tiles(m, blob((k - 1) * w * 0.22, h * (0.42 + 0.13 * k), h * (0.66 + 0.11 * k), w * 0.46, seed + 20 + k).intersection(crown.buffer(-0.08)), O, X, UP, hues[1], PEINT, 0.45, 3.0, lift=0.008 + 0.003 * k)
            back = shapely.transform(crown.union(trunk), lambda q: q * [-1, 1])
            tiles(m, back, O, -X, UP, BRUN, PEINT, 0.75, 3.0, lift=0.02)
            with m.on("wood"):
                m.bar(O - Z * 0.05 + UP * 0.05, O - Z * 0.05 + UP * h * 0.86, 0.09, 0.05, TIMBER, RAW, wear=0.5)
                m.bar(O - Z * 0.95 + UP * 0.03, O - Z * 0.06 + UP * h * 0.55, 0.07, 0.07, TIMBER, RAW, wear=0.5)
                m.bar(O - Z * 0.05 - X * w * 0.38 + UP * h * 0.6, O - Z * 0.05 + X * w * 0.38 + UP * h * 0.6, 0.07, 0.04, TIMBER, RAW, wear=0.5)
            m.collide_box(O + UP * h * 0.3, X, UP, Z, vec(0.2, h * 0.3, 0.06))


def toys(folder):
    """What moves during the play, each drawn at its own origin: x right, y up, z to the audience."""
    ex, ez = vec(1, 0, 0), vec(0, 0, 1)

    def out(name, build):
        q = Place("theatre", 9)
        with q.piece(name), q.on("craft"):
            build(q)
        box = q.pieces[name]
        q.parts = box["parts"]
        e = q.merged("craft")
        ao = q.bake_ao(e, e["pos"][e["tri"]], 24, ground=False)
        col = np.stack([(e["layer"] * 8 + 4) / 255, ao, e["wear"], (e["tint"] * 8 + 4) / 255], 1)
        save_raw(folder, f"theatre_{name}", {"craft": {k: e[k] for k in ("pos", "nrm", "tan", "uv", "tri")} | {"col": col}}, lod_over=10 ** 9)

    def flat(q, poly, hue, z=0.0, both=True, matter=PEINT, wear=0.4):
        tiles(q, poly, vec(0, 0, z), ex, UP, hue, matter, wear, 2.5)
        if both:
            tiles(q, shapely.transform(poly, lambda c: c * [-1, 1]), vec(0, 0, z - 0.03), -ex, UP, BRUN, PEINT, 0.7, 2.5)

    def wave(n, L, h, hues, seed):
        def build(q):
            x = np.linspace(-L / 2, L / 2, 161)
            t = (x / L + 0.5) * n
            f = t - np.floor(t)
            # A curl: rises slowly, leans over, drops.
            crest = h * (0.42 + 0.58 * np.sin(np.pi * f ** 1.6) ** 1.1)
            line = np.stack([x + 0.10 * L / n * np.sin(np.pi * f ** 1.6), crest], 1)
            body = Polygon([(-L / 2, -0.35), *line, (L / 2, -0.35)]).buffer(0)
            flat(q, body, hues[0])
            foam = body.difference(shapely.transform(body, lambda c: c - [0.02, 0.11]))
            tiles(q, foam, vec(0, 0, 0.004), ex, UP, CREME, PEINT, 0.35, 2.5)
            low = shapely.transform(body, lambda c: np.stack([c[:, 0] + 0.1, c[:, 1] * 0.55 - 0.05], 1)).intersection(body)
            tiles(q, low, vec(0, 0, 0.004), ex, UP, hues[1], PEINT, 0.4, 2.5)
            for k in range(n):                                       # a gilded curl on each crest
                c = vec(-L / 2 + (k + 0.62) * L / n, h * 0.66, 0.012)
                a = np.linspace(0, TAU * 1.2, 15)
                q.rod([c + ex * np.cos(s) * 0.17 * (1 - s / 9) + UP * np.sin(s) * 0.17 * (1 - s / 9) for s in a], 0.014, OR, DORE, 4)
        return build
    out("vague0", wave(6, 11.0, 0.92, (OUTREMER, BLEU), 1))
    out("vague1", wave(7, 10.6, 1.10, (BLEU, AZUR), 2))
    out("vague2", wave(8, 10.2, 1.30, (AZUR, TURQUOISE), 3))

    def ship(q):
        hull = Polygon([(-1.25, 0.42), (-1.05, 0.0), (0.85, 0.0), (1.35, 0.62), (0.75, 0.48), (-0.7, 0.42), (-0.95, 0.62), (-1.3, 0.62)])
        flat(q, hull, ROUGE)
        tiles(q, Polygon([(-1.24, 0.38), (-1.18, 0.26), (1.02, 0.26), (1.2, 0.46), (0.75, 0.42), (-0.7, 0.36)]), vec(0, 0, 0.004), ex, UP, OR, DORE, 0.35)
        q.bar(vec(-0.05, 0.3, -0.03), vec(-0.05, 2.55, -0.03), 0.05, 0.04, BRUN, PEINT, up=ez, wear=0.4)
        flat(q, Polygon([(0.02, 0.62), (0.98, 0.78), (0.80, 1.4), (0.02, 2.25)]), CREME)
        for k in range(3):
            y = 0.78 + k * 0.40
            tiles(q, Polygon([(0.02, 0.62), (0.98, 0.78), (0.80, 1.4), (0.02, 2.25)]).intersection(rect(0, y, 1.2, y + 0.18)), vec(0, 0, 0.004), ex, UP, ROUGE, PEINT, 0.4)
        flat(q, Polygon([(-0.12, 0.66), (-0.86, 0.72), (-0.12, 1.95)]), PECHE)
        flat(q, Polygon([(-0.05, 2.55), (0.42, 2.44), (-0.05, 2.33)]), BLEU)
        globe(q, vec(-1.12, 0.84, 0.0), 0.075, MIEL, 7, 5, own=0.7)
        q.rod([vec(-1.12, 0.6, 0), vec(-1.12, 0.95, 0)], 0.012, LAITON, METAL, 5)
        q.bar(vec(0.0, -0.9, -0.05), vec(0.0, 0.1, -0.05), 0.07, 0.05, BRUN, PEINT, up=ez, wear=0.6)
    out("navire", ship)

    def moon(q):
        a = np.linspace(-2.25, 2.25, 41) + np.pi
        R, r, off = 1.32, 1.12, 0.62
        # Crescent open to the right, bellied paper on both sides of a brass frame.
        outer = np.stack([np.cos(a) * R, np.sin(a) * R], 1)
        b0 = np.arctan2(outer[0, 1], outer[0, 0] - off)
        b1 = np.arctan2(outer[-1, 1], outer[-1, 0] - off)
        b = np.linspace(b0 % TAU, b1 % TAU, 41)
        rr = np.linspace(np.hypot(outer[0, 0] - off, outer[0, 1]), np.hypot(outer[-1, 0] - off, outer[-1, 1]), 41)
        inner = np.stack([off + np.cos(b) * rr, np.sin(b) * rr], 1)
        T0 = np.linspace(0, 1, 6)
        for side in (1, -1):
            P = np.zeros((41, 6, 3))
            for j, t in enumerate(T0):
                c = outer * (1 - t) + inner * t
                w = np.linalg.norm(outer - inner, axis=1)
                P[:, j, :2] = c
                P[:, j, 2] = side * (0.06 + 0.30 * w * np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1)))
            p = P.reshape(-1, 3)
            i = (np.arange(40)[:, None] * 6 + np.arange(5)[None]).ravel()
            tri = np.concatenate([np.stack([i, i + 6, i + 7], 1), np.stack([i, i + 7, i + 1], 1)])
            n = np.zeros_like(p)
            c = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
            for k in range(3):
                np.add.at(n, tri[:, k], c)
            n = unit(n)
            if (n[:, 2] * side).sum() < 0:
                n, tri = -n, tri[:, ::-1]
            q.add(p, n, np.stack([p[:, 0] * 0.35, p[:, 1] * 0.35], 1), MIEL, tri, 0.9, PAPIER, tan=ex, surf="craft")
        for line in (outer, inner):
            for z in (-0.06, 0.06):
                q.rod([vec(x, y, z) for x, y in line], 0.022, LAITON, METAL, 6)
        for k in range(3, 38, 4):
            for z in (1, -1):
                w = np.linalg.norm(outer[k] - inner[k])
                q.rod([vec(*(outer[k] * (1 - t) + inner[k] * t), z * (0.068 + 0.30 * w * np.sqrt(max(0, 1 - (2 * t - 1) ** 2)))) for t in T0], 0.010, LAITON, METAL, 4)
        # A closed eye and half a smile.
        for z in (1, -1):
            e = vec(-0.80, 0.20, z * 0.255)
            s = np.linspace(0, np.pi, 9)
            q.rod([e + ex * np.cos(t) * 0.15 - UP * np.sin(t) * 0.08 for t in s], 0.016, BRUN, PEINT, 5)
            q.rod([vec(-0.62, -0.42, z * 0.262) + ex * 0.16 * t + UP * (0.10 * t * t - 0.02) for t in np.linspace(-1, 1, 7)], 0.015, BRUN, PEINT, 5)
            globe(q, vec(-0.98, -0.22, z * 0.20), 0.07, ROSE, 8, 5, matter=PAPIER, own=0.8)
        # Seat of the machinist, two rings for the ropes.
        q.bar(vec(-0.18, -0.86, 0), vec(0.55, -0.86, 0), 0.42, 0.05, BRUN, PEINT, wear=0.5)
        for x in (-0.75, 0.42):
            y = np.sqrt(R * R - x * x)
            q.lathe(vec(x, y, 0), [(0.02, 0), (0.05, 0.03), (0.02, 0.07)], LAITON, METAL, 8)
    out("lune", moon)


def backstage(m, rng):
    """Dressing table and trunks behind the painted sea; a cart with a costume rack."""
    with m.piece("loges"), m.on("craft"):
        o = T(-3.4, STAGE, -16.55)
        m.box(o + UP * 0.74, (1.5, 0.05, 0.55), CREME, PEINT, x=X, wear=0.5)
        for x in (-0.68, 0.68):
            for z in (-0.2, 0.2):
                m.bar(o + X * x + Z * z, o + X * x + Z * z + UP * 0.74, 0.055, 0.055, CREME, PEINT, wear=0.6)
        m.collide_box(o + UP * 0.38, X, UP, Z, vec(0.75, 0.38, 0.28))
        n = 16
        c = o + UP * 1.30 - Z * 0.24
        pts = [c + X * np.cos(k * TAU / n) * 0.36 + UP * np.sin(k * TAU / n) * 0.44 for k in range(n)]
        for k in range(n):
            quad(m, c, pts[k], (pts[k] + pts[(k + 1) % n]) / 2, pts[(k + 1) % n], FER, METAL, 0.0)
        m.rod([p + Z * 0.01 for p in (*pts, pts[0])], 0.035, OR, DORE, 6)
        for k in (2, 4, 6, 0, 8):
            globe(m, c + X * np.cos(k * TAU / n) * 0.46 + UP * np.sin(k * TAU / n) * 0.55 + Z * 0.05, 0.05, MIEL, 7, 5, own=0.7)
        for x, h, hue in ((-0.5, 0.12, ROSE), (-0.36, 0.18, BLEU), (0.42, 0.10, IVOIRE), (0.56, 0.15, VERT)):
            m.lathe(o + X * x + UP * 0.765, [(0.0, 0), (0.045, 0), (0.05, h * 0.7), (0.02, h), (0.0, h)], hue, EMAIL, 9)
        m.lamp(c + Z * 0.5, 0.7, 4.0)
        # Costumes on their rail.
        a, b = T(1.0, STAGE + 1.75, -16.6), T(3.0, STAGE + 1.75, -16.6)
        m.rod([a, b], 0.022, LAITON, METAL, 6)
        for p in (a, b):
            m.rod([p, p - UP * 1.75], 0.025, LAITON, METAL, 6)
            m.rod([p - UP * 1.72 - Z * 0.3, p - UP * 1.72 + Z * 0.3], 0.025, LAITON, METAL, 6)
        for k in range(7):
            x = 1.18 + k * 0.27
            u, v = np.meshgrid(np.linspace(0, TAU, 11), np.linspace(0, 1, 7), indexing="ij")
            wide = 0.05 + 0.17 * np.clip(v * 3, 0, 1) + 0.10 * v
            P = T(x, STAGE + 1.72, -16.6) + X * (np.cos(u) * wide * 0.32)[..., None] + Z * (np.sin(u) * wide * (1 + 0.08 * np.sin(u * 5)))[..., None] - UP * (v * (0.95 + 0.25 * np.sin(k * 2.3)))[..., None]
            m.sheet(P, CANVAS, (MADDER, INDIGO, OCHRE, CREAM, MADDER, INDIGO, CREAM)[k], 0.03 + 0.12 * v)
    m.thing("coffre", T(-1.2, STAGE, -16.5), 225 + 8, 0.9)
    m.thing("coffre_couvercle", T(-1.2, STAGE + 0.46, -16.72), 225 + 8, 0.0, 1.0, (-62, 0))
    m.thing("valise", T(-5.4, STAGE, -16.4), 40, 0.8)
    m.thing("tabouret", T(-3.3, STAGE, -15.95), 0)
    m.thing("caisse_a", T(5.9, STAGE, -15.9), 12, 0.95)
    m.thing("lanterne", T(6.0, STAGE + 0.62, -15.9), 80)


def grow(m, rng):
    g = m.on_ground
    # Rows of grass, with flowers of the meadow; barer along the stairs.
    for i in range(ROWS):
        r = R0 + STEP * (i + 0.55)
        k = int(3.05 * r / 1.7)
        for j in range(k):
            phi = -88 + 176 * (j + 0.5) / k
            if r < 15.0 and abs(np.sin(np.radians(phi)) * r) < CUT + 0.9 or min(abs(phi - 46), abs(phi + 46)) < np.degrees(1.1 / r):
                continue
            m.plant("garden", fan(phi, r, RISE * (i + 1) - 0.01), hx=0.85, hz=0.40, r=0.55, yaw=225 - phi)
            if rng.random() < 0.55:
                m.plant("set", fan(phi + rng.uniform(-3, 3), r + rng.uniform(-0.25, 0.3), RISE * (i + 1)), n=UP, name=str(rng.choice(["daisy", "daisy", "clover", "bluebell", "poppy", "cornflower", "dandelion"])), s=float(rng.uniform(0.8, 1.2)))
    for r in (R1 + 0.7, R2 - 0.5, 20.0, 21.4, 22.8):
        k = int(3.05 * r / 2.3)
        for j in range(k):
            phi = -88 + 176 * (j + 0.5) / k
            if r > 19 and abs(np.sin(np.radians(phi)) * r) < CUT + 1.0:
                continue
            p = fan(phi, r, float(height(r)) - 0.02)
            m.plant("garden", p, hx=1.15, hz=0.75, r=0.9, yaw=225 - phi)
            if r > 19 and rng.random() < 0.6:
                m.plant("set", p + vec(rng.normal() * 0.6, 0, rng.normal() * 0.6), n=UP, name=str(rng.choice(["fern", "hogweed", "foxglove", "lupin", "meadowsweet", "bluebell"])), s=float(rng.uniform(0.8, 1.3)))
    # Bushes and young trees on the back of the bank.
    for phi, r, s in ((-74, 21.8, 0.9), (-52, 22.4, 0.7), (-31, 21.6, 0.9), (30, 22.0, 0.8), (57, 21.6, 1.0), (79, 22.2, 0.8)):
        m.plant("bush", fan(phi, r, float(height(r)) - 0.1), s=s)
    for phi, r, s in ((-60, 25.5, 1.25), (-36, 26.5, 1.4), (38, 26.0, 1.3), (62, 25.6, 1.15), (88, 25.5, 1.2), (-88, 26.0, 1.3)):
        p = fan(phi, r)
        m.plant("tree", g(p[0], p[2]), s=s)
    for x, z, s in ((-11.5, -21.0, 1.35), (-4.5, -23.5, 1.5), (4.0, -23.0, 1.4), (11.5, -20.5, 1.3), (14.5, -11.0, 1.2), (-14.5, -12.0, 1.25)):
        p = T(x, 0, z)
        m.plant("tree", g(p[0], p[2]), s=s)
    # Ivy and creepers on the arch, columns, end walls.
    for x, y, w, h in ((8.4, 3.4, 2.2, 6.4), (-9.5, 4.6, 1.0, 8.6), (7.1, 5.4, 0.9, 2.4)):
        m.plant("carpet", T(x, y, ARCH + 0.26 if abs(x) < 9.4 else ARCH + 0.05), n=Z, w=w, h=h)
    m.plant("carpet", T(10.03, 3.0, ARCH - 0.8), n=X, w=1.5, h=6.0)
    m.plant("carpet", T(6.55, 3.4, ARCH - 0.8), n=-X, w=1.3, h=4.4)
    for x in (-5.6, -4.2, -2.6, -1.1, 0.8):
        y = 6.2 + 3.3 * np.sqrt(1 - (x / 6.6) ** 2)
        m.plant("curtain", T(x, y + 0.05, ARCH + 0.05), n=Z, w=1.5, l=float(rng.uniform(0.5, 1.5)))
        for k in range(2):
            m.plant("strand", T(x + rng.normal() * 0.4, y, ARCH - rng.uniform(0.2, 1.3)), l=float(rng.uniform(0.8, 2.4)), n=Z)
    for x in np.arange(-9.2, 1.5, 1.9):
        m.plant("garden", T(x, 11.8, ARCH - 0.9), hx=0.9, hz=0.6, r=0.8, yaw=225)
    m.plant("bush", T(-3.4, 11.8, ARCH - 0.9), s=0.7)
    for phi, h in ((-64, 3.3), (-48, 3.0), (20, 3.4), (34, 2.8), (66, 3.3), (-20, 2.6)):
        m.plant("trunk_ivy", fan(phi, 17.4, TOP), r=0.27, h=h)
    for a, b in ((-64, -48), (20, 34)):
        for t in (0.2, 0.5, 0.8):
            p = fan(a + (b - a) * t, 17.4, TOP + 3.72)
            m.plant("curtain", p, n=-unit(fan(a + (b - a) * t, 1)), w=1.6, l=float(rng.uniform(0.7, 1.4)))
            m.plant("garden", p + UP * 0.38, hx=0.7, hz=0.25, r=0.6)
    for s in (-1, 1):
        for x in np.arange(10, 23, 2.6):
            y = float(height(x))
            if y > 0.8:
                m.plant("curtain", T(s * x, y + 0.32, -1.08), n=-Z, w=1.8, l=float(min(y, rng.uniform(0.8, 1.8))))
        for x in (10.5, 13, 16, 19):
            p = T(s * x, 0, -2.2)
            m.plant("drift", g(p[0], p[2]), name=str(rng.choice(["fern", "foxglove", "hogweed"])), r=1.6, n=7, lo=0.8, hi=1.3)
    # Between the flags, along the stage, at both ways in.
    for k in range(16):
        phi, r = rng.uniform(0, 360), rng.uniform(5.4, 8.2)
        p = fan(phi, r)
        if p @ Z > FRONT + 0.6:
            m.plant("garden", g(p[0], p[2], 0.02), hx=0.8, hz=0.6, r=0.6)
    for x in np.arange(-8.4, 8.6, 1.3):
        if abs(abs(x) - 7.4) < 1.1:
            continue
        p = T(x, 0, FRONT + 0.35)
        m.plant("set", g(p[0], p[2]), n=UP, name=str(rng.choice(["fern", "daisy", "iris", "hogweed"])), s=float(rng.uniform(0.5, 0.95)))
    for x, z in ((-8.0, -8.2), (8.1, -13.5), (-7.9, -12.5), (5.2, -7.9)):
        m.plant("garden", T(x, STAGE, z), hx=0.7, hz=0.7, r=0.7)
        m.plant("set", T(x, STAGE, z), n=UP, name="fern", s=float(rng.uniform(0.7, 1.1)))
    m.plant("bush", T(5.9, STAGE - 0.3, -7.9), s=0.45)
    for s in (-1, 1):
        for z in (21.5, 23.0, 24.8, 26.6):
            p = T(s * (2.6 + 0.3 * (z - 21)), 0, z)
            m.plant("drift", g(p[0], p[2]), name=("lupin", "meadowsweet", "daisy")[int(z) % 3], r=1.2, n=8, lo=0.8, hi=1.2)
    for k in range(20):
        a, r = rng.uniform(0, 360), rng.uniform(25, 30)
        p = fan(a, r)
        if abs(p @ X) < 3 and p @ Z > 0:
            continue
        m.plant("drift", g(p[0], p[2]), name=str(rng.choice(["fern", "hogweed", "foxglove"])), r=2.4, n=9, lo=0.8, hi=1.35)


def far(folder):
    q = Place("theatre", 6)
    with q.piece("loin"), q.on("craft"):
        for s in (-1, 1):
            q.box(T(s * 8.3, 5.8 if s < 0 else 3.4, ARCH - 0.8), (3.4, 11.8 if s < 0 else 7.0, 1.6), GRIS, PEINT, x=X, wear=0.4)
        a = np.linspace(np.pi, 1.30, 9)
        for t0, t1 in zip(a[:-1], a[1:]):
            q.bar(T(np.cos(t0) * 7.4, 6.9 + np.sin(t0) * 3.6, ARCH - 0.8), T(np.cos(t1) * 7.4, 6.9 + np.sin(t1) * 3.6, ARCH - 0.8), 1.6, 1.7, GRIS, PEINT, up=UP, wear=0.4)
        q.box(T(-4.0, 10.9, ARCH - 0.8), (8.0, 1.7, 1.7), GRIS, PEINT, x=X, wear=0.4)
        quad(q, T(-6.4, 1.4, -15.3), T(6.4, 1.4, -15.3), T(6.4, 8.2, -15.3), T(-6.4, 8.2, -15.3), BLEU, PEINT, 0.3, True)
        for x, z in ((-7.35, -16.9), (7.35, -16.9), (7.35, -11.2)):
            q.bar(T(x, 0, z), T(x, GRID, z), 0.4, 0.4, BRUN, PEINT, wear=0.4)
        q.bar(T(-8.3, GRID, -16.9), T(8.0, GRID, -16.9), 0.5, 0.5, BRUN, PEINT, wear=0.4)
        for phi in (-64, -48, -20, 20, 34, 66):
            q.bar(fan(phi, 17.4, TOP), fan(phi, 17.4, TOP + 3.6), 0.6, 0.6, GRIS, PEINT, wear=0.4)
        for phi in np.arange(-84, 84, 12.0):
            P = [fan(phi, 9, 0.4), fan(phi + 12, 9, 0.4), fan(phi + 12, 17.4, TOP), fan(phi, 17.4, TOP)]
            quad(q, *P, VERT, PEINT, 0.1, True)
            P = [fan(phi + 12, 24.4, 0), fan(phi, 24.4, 0), fan(phi, 17.4, TOP), fan(phi + 12, 17.4, TOP)]
            quad(q, *P, VERT, PEINT, 0.1, True)
        for x, h, L, hue in ((-9.0, 9.4, 6.2, ROUGE), (-5.2, 7.2, 4.6, OCRE), (1.6, 5.8, 3.6, BLEU)):
            p = T(x, 11.8, ARCH - 1.15)
            q.bar(p, p + UP * h, 0.2, 0.2, CREME, PEINT, up=X, wear=0.3)
            quad(q, p + UP * h, p + UP * (h - 1.0), p + UP * (h - 1.0) + X * L, p + UP * (h - 0.6) + X * L, hue, PEINT, 0.2, True)
        for y in (0, 1):
            quad(q, T(-1.4 - 1.4, 13.5, ARCH - 0.7), T(-1.4, 12.1, ARCH - 0.7), T(-1.4 + 1.4, 13.5, ARCH - 0.7), T(-1.4, 14.9, ARCH - 0.7), OR, DORE, 0.2, True)
        for phi, y in ((-45, 6), (-10, 7), (20, 6), (50, 6)):
            globe(q, fan(phi, 10, y), 0.45, MIEL, 6, 4, own=0.6)
    box = q.pieces["loin"]
    q.parts = box["parts"]
    e = q.merged("craft")
    col = np.stack([(e["layer"] * 8 + 4) / 255, np.full(len(e["pos"]), 0.85), e["wear"], (e["tint"] * 8 + 4) / 255], 1)
    save_raw(folder, "theatre_loin", {"craft": {k: e[k] for k in ("pos", "nrm", "tan", "uv", "tri")} | {"col": col}}, lod_over=10 ** 9)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
