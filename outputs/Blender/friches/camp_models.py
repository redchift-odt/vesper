"""Builds the hunters' camp of Les Friches: canvas, timber, forge and signs.

    python camp_models.py models <raw folder> [name ...]     raw meshes, then bake.gd
    python camp_models.py textures                           tex/camp/ (Pillow, numpy)

Surfaces: "wood" and "cloth" read the texture array below (COLOR as in ruinlib: r = layer,
g = occlusion, b = wear, or how freely a cloth flutters, a = dye); "wall" uses the masonry of the ruins.
"""
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CC0 = HERE.parents[2] / "work" / "cc0" / "textures"
OUT = HERE.parent.parent / "VesperGodot" / "friches" / "tex" / "camp"

TIMBER, BOARDS, CANVAS, WOOL, BARK, KILIM, SIGNS, METAL = range(8)
RAW, MADDER, INDIGO, OCHRE, MOSS, CREAM, LEATHER, SOOT = range(8)
TAU = 2 * np.pi


# ================================================================ textures

def textures():
    from PIL import Image, ImageDraw, ImageFilter
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(7)
    size = 1024
    total = 0

    def scan(name):
        base = CC0 / f"{name}_1k" / name
        f = lambda k, m: Image.open(f"{base}_{k}.jpg").convert(m).resize((size, size), Image.LANCZOS)
        arm = f("arm", "RGB").split()
        nor = f("nor_gl", "RGB").split()
        return f("Diffuse", "RGB"), Image.merge("RGB", (nor[0], nor[1], arm[1]))

    def tone(im, gain, sat=1.0, tintc=(1, 1, 1)):
        a = np.asarray(im, np.float32) / 255
        g = a.mean(-1, keepdims=True)
        a = (g + (a - g) * sat) * gain * np.array(tintc, np.float32)
        return Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8))

    def save(i, color, relief):
        nonlocal total
        a, n = OUT / f"{i:02d}_a.webp", OUT / f"{i:02d}_n.jpg"
        color.convert("RGB").save(a, quality=80, method=6)
        relief.save(n, quality=82, optimize=True)
        total += a.stat().st_size + n.stat().st_size

    c, n = scan("rough_wood")
    save(TIMBER, tone(c, 1.18, 1.25, (1.10, 1.0, 0.86)), n)
    c, n = scan("raw_wooden_floor_01")
    # Boards run along v, like every bar of the kit.
    n = n.transpose(Image.ROTATE_90)
    r, g, b = n.split()
    save(BOARDS, tone(c.transpose(Image.ROTATE_90), 0.72, 0.85), Image.merge("RGB", (Image.eval(g, lambda v: 255 - v), r, b)))
    c, n = scan("hessian_380")
    g = np.asarray(c.convert("L"), np.float32)
    save(CANVAS, Image.fromarray(np.repeat((g / g.mean() * 190).clip(0, 255).astype(np.uint8)[..., None], 3, 2)), n)
    c, wool = scan("caban")
    g = np.asarray(c.convert("L"), np.float32)
    save(WOOL, Image.fromarray(np.repeat((g / g.mean() * 180).clip(0, 255).astype(np.uint8)[..., None], 3, 2)), wool)
    c, n = scan("bark_brown_02")
    save(BARK, tone(c, 1.05, 0.7, (1.06, 1.0, 0.9)), n)
    c, n = scan("rusty_metal_04")
    save(METAL, tone(c, 0.62, 0.55), n)

    # Woven blanket: bands, diamonds and zigzags in natural dyes, faded unevenly.
    dyes = [(150, 62, 44), (196, 172, 130), (66, 74, 88), (178, 128, 62), (92, 84, 58), (112, 44, 38)]
    k = Image.new("RGB", (512, 512), dyes[1])
    d = ImageDraw.Draw(k)
    y, band = 0, 0
    for h, bg, fg, kind in ((54, 0, 1, "diamond"), (16, 1, 1, ""), (10, 2, 2, ""), (40, 3, 5, "zig"), (10, 2, 2, ""), (14, 1, 1, ""), (70, 5, 3, "diamond"), (12, 1, 1, ""),
                            (30, 4, 1, "zig"), (12, 1, 1, ""), (54, 0, 3, "comb"), (16, 1, 1, ""), (10, 2, 2, ""), (40, 3, 0, "zig"), (10, 2, 2, ""), (14, 1, 1, ""), (60, 2, 1, "diamond"), (40, 1, 0, "comb")):
        d.rectangle((0, y, 512, y + h), fill=dyes[bg])
        step = 64 if kind == "diamond" else 32
        for x in range(0, 512, step):
            m = y + h / 2
            if kind == "diamond":
                d.polygon([(x, m), (x + step / 2, y + 5), (x + step, m), (x + step / 2, y + h - 5)], fill=dyes[fg])
                d.polygon([(x + 18, m), (x + step / 2, y + h * 0.32), (x + step - 18, m), (x + step / 2, y + h * 0.68)], fill=dyes[bg])
            elif kind == "zig":
                d.line([(x, y + h - 6), (x + step / 2, y + 6), (x + step, y + h - 6)], fill=dyes[fg], width=7)
            elif kind == "comb":
                d.rectangle((x + 4, y + 8, x + 12, y + h - 8), fill=dyes[fg])
                d.rectangle((x + 12, m - 3, x + 24, m + 3), fill=dyes[fg])
        y += h
    a = np.asarray(k.resize((size, size), Image.NEAREST).filter(ImageFilter.GaussianBlur(1.2)), np.float32)
    weave = 1 + 0.10 * np.sign(np.sin(np.arange(size) * TAU / 5))[:, None, None] * 0.6 + 0.05 * np.sin(np.arange(size) * TAU / 4)[None, :, None]
    fade = np.asarray(Image.fromarray((rng.random((8, 8)) * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC), np.float32)[..., None] / 255
    g = a.mean(-1, keepdims=True)
    a = (g + (a - g) * 0.72) * weave * (0.66 + 0.28 * fade)
    save(KILIM, Image.fromarray(a.clip(0, 255).astype(np.uint8)), wool)

    # Banner (left half) and eight sheets of notes (right half): invented, illegible writing.
    s = Image.new("RGB", (size, size), (120, 44, 34))
    d = ImageDraw.Draw(s)
    cream = (206, 186, 146)
    for w, c0 in ((26, cream), (40, (120, 44, 34)), (46, cream)):
        d.rectangle((w, w, 512 - w, 1500), outline=c0, width=7)
    cx, cy = 256, 430
    skull = [(-62, -70), (62, -70), (74, -20), (44, 40), (30, 130), (0, 150), (-30, 130), (-44, 40), (-74, -20)]
    d.polygon([(cx + x, cy + y) for x, y in skull], fill=cream)
    for sx in (-1, 1):
        d.ellipse((cx + sx * 34 - 15, cy - 22, cx + sx * 34 + 15, cy + 18), fill=(84, 28, 22))
        d.polygon([(cx + sx * 6, cy + 84), (cx + sx * 18, cy + 118), (cx + sx * 5, cy + 122)], fill=(84, 28, 22))
        horn = [(50, -66), (96, -120), (120, -190), (106, -262), (74, -310)]
        d.line([(cx + sx * x, cy + y) for x, y in horn], fill=cream, width=24, joint="curve")
        for (x, y), (ex, ey) in (((112, -160), (176, -214)), ((118, -210), (168, -292)), ((84, -108), (150, -130))):
            d.line([(cx + sx * x, cy + y), (cx + sx * ex, cy + ey)], fill=cream, width=15)
    d.line([(cx, 640), (cx, 930)], fill=cream, width=12)
    d.polygon([(cx - 34, 690), (cx, 620), (cx + 34, 690), (cx, 672)], fill=cream)
    for k in range(4):
        d.line([(cx - 30, 960 - k * 24), (cx, 930 - k * 24), (cx + 30, 960 - k * 24)], fill=cream, width=9)
    for q in range(8):
        x0, y0 = 512 + (q % 2) * 256, (q // 2) * 256
        paper = [(214, 196, 158), (198, 176, 134), (222, 208, 176)][q % 3]
        d.rectangle((x0, y0, x0 + 256, y0 + 256), fill=paper)
        ink = (58, 44, 34)

        def scrawl(x, y, w, h=7, thick=3):
            pts = [(x, y)]
            while pts[-1][0] < x + w:
                pts.append((pts[-1][0] + rng.uniform(2.5, 6), y + rng.uniform(-h, h) * (0.3 if rng.random() < 0.2 else 1)))
                if rng.random() < 0.16:
                    d.line(pts, fill=ink, width=thick)
                    pts = [(pts[-1][0] + 9, y)]
            if len(pts) > 1:
                d.line(pts, fill=ink, width=thick)
        scrawl(x0 + 34, y0 + 32, 188, 10, 5)
        if q % 4 == 3:
            # Sketch of the valley: streets, basin, a cross.
            for t in range(4):
                d.line((x0 + 40 + t * 46, y0 + 66, x0 + 36 + t * 50, y0 + 220), fill=(110, 90, 66), width=3)
                d.line((x0 + 30, y0 + 80 + t * 40, x0 + 226, y0 + 76 + t * 42), fill=(110, 90, 66), width=3)
            d.ellipse((x0 + 150, y0 + 100, x0 + 214, y0 + 160), fill=(120, 132, 128))
            d.line((x0 + 66, y0 + 170, x0 + 92, y0 + 198), fill=(150, 40, 30), width=7)
            d.line((x0 + 92, y0 + 170, x0 + 66, y0 + 198), fill=(150, 40, 30), width=7)
        else:
            # A beast in ink: body, neck, legs, horns.
            bx, by, l, hh = x0 + 128, y0 + 112, rng.uniform(52, 74), rng.uniform(22, 34)
            d.ellipse((bx - l, by - hh, bx + l * 0.7, by + hh), fill=ink)
            hx, hy = bx + l * 1.15, by - hh * rng.uniform(0.4, 1.7)
            d.line((bx + l * 0.35, by, hx, hy), fill=ink, width=int(hh * 0.9))
            d.ellipse((hx - 15, hy - 12, hx + 24, hy + 12), fill=ink)
            for sgn in (-1, 1):
                d.line([(hx, hy - 8), (hx - 10 + sgn * 9, hy - 32), (hx + 6 + sgn * 14, hy - 48)], fill=ink, width=4)
            for lx in (-0.75, -0.45, 0.2, 0.5):
                d.line([(bx + lx * l, by + hh * 0.6), (bx + lx * l - 6, by + hh + 18), (bx + lx * l + 3, by + hh + 40)], fill=ink, width=8)
            d.line([(bx - l, by - 4), (bx - l - 26, by - 18), (bx - l - 44, by + 8)], fill=ink, width=6)
            for t in range(3):
                scrawl(x0 + 34, y0 + 190 + t * 19, rng.uniform(120, 188), 5, 2)
            if q % 3 == 1:
                d.ellipse((x0 + 176, y0 + 180, x0 + 226, y0 + 230), outline=(146, 42, 32), width=6)
    a = np.asarray(s.filter(ImageFilter.GaussianBlur(0.9)), np.float32)
    blot = np.asarray(Image.fromarray((rng.random((40, 40)) * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC), np.float32)[..., None] / 255
    fibre = rng.normal(0, 5, (size, size, 1))
    a = a * (0.78 + 0.30 * blot) + fibre
    save(SIGNS, Image.fromarray(a.clip(0, 255).astype(np.uint8)), scan("hessian_380")[1])
    print(f"tex/camp : {total / 1048576:.2f} Mo")


# ================================================================ kit

if __name__ == "__main__" and sys.argv[1:] == ["textures"]:
    textures()
    sys.exit()

from ruinlib import ASHLAR, BRICK, CONCRETE, RUBBLE, RUST, SECTION, UP, Mesh, noise, rot, unit, vec  # noqa: E402


class Kit(Mesh):
    def __init__(self, seed):
        super().__init__(seed)
        self.parts |= {"wood": [], "cloth": []}
        self.target = "wood"
        self.meta = {}

    def sheet(self, P, layer, tint, wind=0.0, uv=None, surf="cloth"):
        """Cloth from a grid of points; uv in metres along the threads."""
        P = np.asarray(P, float)
        nu, nv = P.shape[:2]
        du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
        nr = unit(np.cross(du, dv).reshape(-1, 3))
        if uv is None:
            su = np.concatenate([np.zeros((1, nv)), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=2), 0)])
            sv = np.concatenate([np.zeros((nu, 1)), np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=2), 1)], 1)
            uv = np.stack([np.broadcast_to(su.mean(1, keepdims=True), su.shape), np.broadcast_to(sv.mean(0, keepdims=True), sv.shape)], -1)
        i = (np.arange(nu - 1)[:, None] * nv + np.arange(nv - 1)[None]).ravel()
        tri = np.concatenate([np.stack([i, i + nv, i + nv + 1], 1), np.stack([i, i + nv + 1, i + 1], 1)])
        p = P.reshape(-1, 3)
        if np.sum(np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]]) * nr[tri[:, 0]]) < 0:
            tri = tri[:, ::-1]
        self.add(p, nr, np.asarray(uv).reshape(-1, 2), layer, tri, np.broadcast_to(np.asarray(wind, float), (nu, nv)).ravel(), tint, tan=du.reshape(-1, 3), surf=surf)

    def rope(self, a, b, sag=0.0, r=0.012, n=9):
        a, b = np.asarray(a, float), np.asarray(b, float)
        t = np.linspace(0, 1, n)[:, None]
        self.rod(a + (b - a) * t - UP * sag * 4 * t * (1 - t), r, CANVAS, OCHRE, 4)

    def log(self, a, b, r, layer=TIMBER, tint=RAW, sides=9, bend=0.03, solid=True, taper=0.86):
        """Peeled trunk: slightly bent, tapered, capped."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        L = np.linalg.norm(d)
        side = unit(np.cross(d, vec(0.31, 0.2, 0.93)))
        t = np.linspace(0, 1, 6)[:, None]
        pts = a + d * t + side * np.sin(t * np.pi) * bend * L * self.rng.uniform(-1, 1)
        self.rod(pts, r, layer, tint, sides, taper=taper)
        z = d / L
        x, y = side, np.cross(z, side)
        q = np.arange(sides) * TAU / sides
        ring = np.cos(q)[:, None] * x + np.sin(q)[:, None] * y
        for o, nn, rr in ((a, -z, r), (b, z, r * taper)):
            p = np.concatenate([[o + nn * 0.004], o + ring * rr])
            tri = np.array([[0, 1 + k, 1 + (k + 1) % sides] for k in range(sides)])
            if np.cross(p[1] - p[0], p[2] - p[0]) @ nn < 0:
                tri = tri[:, ::-1]
            self.add(p, nn, np.concatenate([[[0, 0]], np.stack([np.cos(q), np.sin(q)], 1) * rr]), TIMBER, tri, 0.5, tint, tan=x)
        if solid:
            self.collide_box((a + b) / 2, x, y, z, vec(r, r, L / 2))

    def lashing(self, p, r, axis=UP):
        axis = unit(axis)
        for k in range(3):
            q = np.linspace(0, TAU, 9)
            x = unit(np.cross(axis, vec(0.3, 0.1, 0.94)))
            y = np.cross(axis, x)
            self.rod(np.asarray(p, float) + axis * (k - 1) * 0.03 + (np.cos(q)[:, None] * x + np.sin(q)[:, None] * y) * (r + 0.008), 0.013, CANVAS, OCHRE, 4)

    def peg(self, p, lean):
        self.bar(np.asarray(p, float) - UP * 0.1 - lean * 0.04, np.asarray(p, float) + UP * 0.2 + lean * 0.1, 0.045, 0.045, TIMBER)

    def finish(self, folder, name, rays=64):
        caster = np.concatenate([g["pos"][g["tri"]] for g in (self.merged(k) for k in ("wall", "wood", "cloth")) if g is not None])
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        self._write(folder, name, {k: self.merged(k) for k in ("wall", "wood", "cloth")}, caster, True, rays, True)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def ripple(p, seed, freq, amp):
    return noise(np.asarray(p).reshape(-1, 3) * freq, seed).reshape(np.asarray(p).shape[:-1]) * amp


# ================================================================ models

def tente(out):
    """Ridge tent with a second roof, tall enough to stand in, flaps tied back. Opens towards +z."""
    m = Kit(3)
    half, wall, ridge, L = 2.05, 1.15, 2.75, 5.2
    z = np.linspace(-L / 2, L / 2, 47)
    guys = np.linspace(-L / 2, L / 2, 4)
    near = np.min(np.abs(z[:, None] - guys[None]), 1) / (L / 6)          # 0 at a guy rope, 1 between two
    drop = 0.055 * np.sin(np.clip(near, 0, 1) * np.pi / 2) ** 2
    back = 0.075 * np.sin((z / L + 0.5) * np.pi)

    def shell(lift, eave_out, tint, z, extra_low, wind_edge):
        r = np.linspace(0, 1, 15)
        P = []
        for side in (-1, 1):
            Q = np.zeros((len(z), len(r), 3))
            x = side * (half + eave_out) * (1 - r)
            y0 = wall - extra_low
            y = y0 + (ridge + lift - y0) * r
            sag = 0.10 * np.sin(np.pi * r) * (0.75 + 0.25 * np.cos(np.clip(np.interp(z, zz, near), 0, 1) * np.pi))[:, None]
            Q[..., 0] = x[None]
            Q[..., 1] = y[None] - sag - np.interp(z, zz, back)[:, None] * r[None] - np.interp(z, zz, drop)[:, None] * (1 - r[None]) ** 2 * 1.4
            Q[..., 2] = z[:, None]
            Q[..., 1] += ripple(Q * [2.2, 0.6, 5.0], 5 + side, 1.0, 0.018)
            P.append(Q)
            wind = (1 - r[None]) ** 5 * wind_edge * np.ones((len(z), 1))
            m.sheet(Q, CANVAS, tint, wind)
        return P
    zz = z
    inner = shell(0.0, 0.0, CREAM, z, 0.0, 0.0)
    wide = np.linspace(-L / 2 - 0.30, L / 2 + 0.75, 53)
    fly = shell(0.10, 0.62, RAW, wide, 0.20, 0.35)
    # Hem of the fly: a short scalloped valance.
    for Q, side in zip(fly, (-1, 1)):
        e = Q[:, 0]
        t = np.linspace(0, 1, 4)
        scallop = 0.16 + 0.05 * np.abs(np.sin(wide * np.pi / 0.42))
        H = e[:, None] + np.stack([side * 0.02 * t, np.zeros(4), np.zeros(4)], 1)[None] - (scallop[:, None] * t[None])[..., None] * UP
        m.sheet(H, CANVAS, MADDER, 0.3 + 0.6 * t[None] * np.ones((len(wide), 1)))
    # Side walls, tucked under stones at the foot.
    for Q, side in zip(inner, (-1, 1)):
        t = np.linspace(0, 1, 7)
        W = np.zeros((len(z), 7, 3))
        W[..., 0] = side * (half + 0.16 * t[None] ** 1.5) + side * ripple(np.stack([np.zeros((len(z), 7)), np.broadcast_to(t, (len(z), 7)) * 0.4, np.broadcast_to(z[:, None] * 2.4, (len(z), 7))], -1), 9, 1.0, 0.05) * np.sin(t * np.pi)[None]
        W[..., 1] = Q[:, :1, 1] * (1 - t[None])
        W[..., 2] = z[:, None]
        m.sheet(W, CANVAS, CREAM)
        m.collide_box(vec(side * (half + 0.08), 0.7, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.06, 0.75, L / 2))
        for k in range(5):
            m.target = "wall"
            m.chunk((side * (half + 0.30), 0.05, -2.2 + k * 1.05 + m.rng.uniform(-0.2, 0.2)), (0.32, 0.2, 0.26), ASHLAR, flat=True)
            m.target = "wood"
    # Back wall and the two front flaps, gathered and tied at hip height.
    top = lambda x, zk: wall + (ridge - wall) * (1 - np.abs(x) / half) - 0.10 * np.sin(np.pi * (1 - np.abs(x) / half))
    x = np.linspace(-half, half, 23)
    t = np.linspace(0, 1, 13)
    B = np.zeros((23, 13, 3))
    B[..., 0] = x[:, None] * (1 + 0.07 * (1 - t[None]) ** 2)
    B[..., 1] = top(x, 0)[:, None] * t[None]
    B[..., 2] = -L / 2 + 0.02 - 0.08 * np.sin(np.pi * t)[None] * np.cos(x / half * np.pi / 2)[:, None] + ripple(B * [3, 0.6, 0], 21, 1.0, 0.03)
    m.sheet(B, CANVAS, CREAM)
    m.collide_box(vec(0, 1.0, -L / 2), vec(1, 0, 0), UP, vec(0, 0, 1), vec(half, 1.0, 0.06))
    for side in (-1, 1):
        v = np.linspace(0, 1, 21)                        # from the ground to the ridge
        w = np.linspace(0, 1, 19)                        # from the corner to the free edge
        outer = np.stack([np.interp(v, [0, 0.36, 1], [half * 1.07, half, 0.06]), np.interp(v, [0, 0.36, 1], [0, wall, ridge - 0.02])], 1)
        edge = np.stack([np.interp(v, [0, 0.36, 0.5, 1], [1.55, 1.42, 1.18, 0.03]), np.interp(v, [0, 0.36, 1], [0.02, wall * 1.03, ridge - 0.05])], 1)
        F = np.zeros((19, 21, 3))
        for k in range(2):
            F[..., k] = outer[None, :, k] * (1 - w[:, None]) + edge[None, :, k] * w[:, None]
        F[..., 0] *= side
        pinch = 1 - 0.75 * np.exp(-((v - 0.38) / 0.09) ** 2)
        F[..., 2] = L / 2 + (0.075 * np.sin(w * 5.2 * np.pi)[:, None] * pinch[None] * (1 - v[None] ** 3) + 0.06 * w[:, None]) * (1 - v[None] ** 4)
        m.sheet(F, CANVAS, CREAM, 0.12 * w[:, None] * (1 - v[None]))
        m.rope(vec(side * 1.22, wall * 1.04, L / 2 + 0.12), vec(side * half, wall * 1.02, L / 2 + 0.02), 0.03)
        m.collide_box(vec(side * (half + 1.45) / 2, 0.9, L / 2), vec(1, 0, 0), UP, vec(0, 0, 1), vec((half - 1.45) / 2 + 0.05, 0.9, 0.1))
    # Poles, ropes and pegs.
    for zk in (-L / 2 + 0.08, L / 2 - 0.02):
        m.log((0, -0.05, zk), (0, ridge + 0.16, zk), 0.055, solid=zk < 0)
    m.log((0, ridge + 0.02, -L / 2 - 0.25), (0, ridge + 0.02, L / 2 + 0.7), 0.05, solid=False, bend=0.0)
    for zk in guys:
        for side in (-1, 1):
            a = vec(side * (half + 0.60), 0.93, zk)
            g = vec(side * (half + 1.75), 0.02, zk + 0.35 * np.sign(zk))
            m.rope(a, g, 0.03)
            m.peg(g, vec(side, 0, 0))
    for zk, dz in ((-L / 2 - 0.25, -1), (L / 2 + 0.7, 1)):
        for side in (-1, 1):
            g = vec(side * 1.5, 0.02, zk + dz * 1.9)
            m.rope(vec(0, ridge + 0.06, zk), g, 0.06)
            m.peg(g, vec(side * 0.4, 0, dz))
    # Patches sewn on the fly.
    for s, k, r0, dye in ((1, 16, 5, OCHRE), (-1, 34, 7, LEATHER), (1, 38, 9, CREAM), (-1, 12, 4, MOSS)):
        Q = fly[(s + 1) // 2]
        P = Q[k:k + 5, r0:r0 + 3] + UP * 0.012
        m.sheet(P, CANVAS, dye)
    # Rugs on the floor.
    rug(m, (0.35, 0.012, 0.5), 2.3, 3.4, 0.05, KILIM, RAW)
    rug(m, (-0.9, 0.024, -1.1), 1.5, 2.1, 0.5, WOOL, INDIGO)
    m.meta["lantern"] = [0.0, 2.2, 0.4]
    m.finish(out, "tente")


def rug(m, c, w, l, yaw, layer, tint):
    a, b = np.meshgrid(np.linspace(-w / 2, w / 2, 15), np.linspace(-l / 2, l / 2, 19), indexing="ij")
    P = np.stack([a, np.zeros_like(a), b], -1)
    P[..., 1] = np.abs(ripple(P, 61, 1.7, 0.035))
    uv = np.stack([a / w * 2 if layer == KILIM else a, b / l * 2 if layer == KILIM else b], -1)
    P = P @ rot(UP, yaw).T + np.asarray(c, float)
    m.sheet(P, layer, tint, 0, uv)
    if layer == KILIM:
        for e in (0, -1):
            for q in range(0, 15):
                p = P[q, e]
                m.rod([p, p + (P[q, e] - P[q, 1 if e == 0 else -2]) * 0.35 - UP * 0.004], 0.006, WOOL, CREAM, 3)


def drape(m, c, box, size, yaw, layer, tint, seed, shift=(0.0, 0.0)):
    """Blanket thrown over a box (w, h, d), falling on the sides with folds."""
    w, h, d = box
    a, b = np.meshgrid(np.linspace(-size[0] / 2, size[0] / 2, 29) + shift[0], np.linspace(-size[1] / 2, size[1] / 2, 33) + shift[1], indexing="ij")
    ex, ez = np.maximum(np.abs(a) - w / 2, 0), np.maximum(np.abs(b) - d / 2, 0)
    fall = np.minimum(np.hypot(ex, ez) * 0.95, h + 0.12)
    over = np.maximum(np.hypot(ex, ez) * 0.95 - h, 0)
    fold = noise(np.stack([a * 4.5, b * 4.5, a * 0], -1).reshape(-1, 3), seed).reshape(a.shape) * 0.05 * smooth(0.02, 0.35, fall)
    x = np.clip(a, -w / 2, w / 2) + np.sign(a) * (0.02 + 0.10 * smooth(0, 0.6, ex) + over * 0.8 + fold) * (ex > 0)
    zc = np.clip(b, -d / 2, d / 2) + np.sign(b) * (0.02 + 0.10 * smooth(0, 0.6, ez) + over * 0.8 + fold) * (ez > 0)
    y = np.maximum(h + 0.02 - fall, 0.015 + np.abs(fold) * 0.3) + noise(np.stack([a * 3, b * 3, a * 0 + 5], -1).reshape(-1, 3), seed + 1).reshape(a.shape) * 0.012
    P = np.stack([x, y, zc], -1) @ rot(UP, yaw).T + np.asarray(c, float)
    uv = np.stack([(a - a.min()) / size[0] * 2, (b - b.min()) / size[1] * 2], -1) if layer == KILIM else np.stack([a, b], -1)
    m.sheet(P, layer, tint, 0.0, uv)


def auvent(out):
    """Big tarpaulin over the forge: a ridge rope, six poles, sagging bays, catenary edges."""
    m = Kit(5)
    u, v = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(-1, 1, 33), indexing="ij")
    hx, hz = 2.9, 2.3
    P = np.zeros((41, 33, 3))
    P[..., 0] = u * hx * (1 - 0.055 * np.cos(v * np.pi / 2) ** 2)
    P[..., 2] = v * hz * (1 - 0.07 * np.cos(u * np.pi / 2) ** 2)
    low = np.where(v < 0, 2.05, 2.30)
    P[..., 1] = 2.95 + (low - 2.95) * np.abs(v) ** 0.92 - 0.12 * np.sin(np.pi * np.abs(v)) * (0.7 + 0.3 * np.cos(u * np.pi)) - 0.07 * np.cos(u * np.pi / 2) ** 2 * (1 - np.abs(v)) - 0.10 * np.cos(u * np.pi / 2) ** 2 * np.abs(v) ** 6
    P[..., 1] += ripple(P * [5, 0, 1.4], 13, 1.0, 0.022)
    m.sheet(P, CANVAS, OCHRE, 0.22 * np.maximum(np.abs(u), np.abs(v)) ** 6)
    for (i, j, dye) in ((8, 20, RAW), (26, 7, LEATHER), (31, 22, MADDER)):
        m.sheet(P[i:i + 5, j:j + 5] + UP * 0.012, CANVAS, dye)
    for su in (-1, 1):
        for sv, h in ((-1, 2.05), (0, 2.95), (1, 2.30)):
            foot = vec(su * (hx + 0.12), -0.05, sv * (hz + 0.08))
            m.log(foot, vec(su * (hx + 0.02), h + 0.14, sv * hz), 0.055)
            m.lashing(vec(su * (hx + 0.02), h - 0.02, sv * hz), 0.05)
            g = vec(su * (hx + 1.6), 0.02, sv * (hz + 0.9))
            m.rope(vec(su * (hx + 0.02), h + 0.08, sv * hz), g, 0.05)
            m.peg(g, vec(su, 0, sv * 0.6))
    m.rope(vec(-hx, 2.97, 0), vec(hx, 2.97, 0), 0.07, 0.016)
    m.meta["lantern"] = [-1.5, 2.3, 0.9]
    m.finish(out, "auvent")


def linge(out):
    """Blankets drying on a rope between two forked poles."""
    m = Kit(6)
    a, b = vec(-2.6, 2.05, 0), vec(2.6, 2.05, 0)
    for p in (a, b):
        m.log(p * [1, 0, 1] - UP * 0.05, p + UP * 0.12, 0.05)
    line = lambda x: 2.02 - 0.16 * (1 - (x / 2.6) ** 2)
    m.rod([vec(x, line(x), 0) for x in np.linspace(-2.6, 2.6, 15)], 0.012, CANVAS, OCHRE, 4)
    for x0, x1, front, back, layer, dye in ((-2.2, -0.75, 1.35, 0.55, KILIM, RAW), (-0.45, 0.65, 1.1, 0.7, WOOL, MADDER), (0.85, 2.15, 1.45, 0.45, WOOL, INDIGO)):
        x = np.linspace(x0, x1, 25)
        s = np.linspace(-back, front, 27)
        X, S = np.meshgrid(x, s, indexing="ij")
        gather = ripple(np.stack([X * 2.6, S * 0.35, X * 0], -1), 31, 1.0, 0.11) * smooth(0.0, 0.8, np.abs(S)) + 0.012 * np.sin((X - x0) * 17) * smooth(0.0, 0.5, np.abs(S))
        P = np.stack([X + 0.02 * np.sin(S * 3), line(X) + 0.014 - np.abs(S), np.sign(S) * (0.014 + 0.03 * smooth(0, 0.4, np.abs(S))) + gather], -1)
        uv = np.stack([(X - x0) / (x1 - x0) * 1.4, (S + back) / (front + back) * 2], -1) if layer == KILIM else np.stack([X, S], -1)
        m.sheet(P, layer, dye, 0.75 * smooth(0.05, 1.3, np.abs(S)), uv)
    m.finish(out, "linge")


def tableau(out):
    """Hunt board: boards between two trunks, shingled eave, notes nailed askew. Faces +z."""
    m = Kit(8)
    for x in (-1.45, 1.45):
        m.log((x, -0.1, 0), (x, 2.75, 0), 0.085)
        m.log((x, -0.02, -0.75), (x, 1.5, -0.05), 0.05)
    for k in range(6):
        y = 0.92 + k * 0.245
        m.box((m.rng.normal() * 0.02, y, 0.07), (2.95 + m.rng.uniform(-0.08, 0.1), 0.235, 0.035), BOARDS, x=rot(vec(0, 0, 1), m.rng.normal() * 0.006) @ vec(1, 0, 0))
    m.collide_box(vec(0, 1.3, 0.03), vec(1, 0, 0), UP, vec(0, 0, 1), vec(1.5, 1.3, 0.1))
    # Eave: rafters and split shingles.
    for x in (-1.5, 0, 1.5):
        m.bar(vec(x, 3.02, -0.40), vec(x, 2.44, 0.60), 0.07, 0.08, TIMBER)
    m.box((0, 1.53, 0.045), (2.9, 1.46, 0.015), BOARDS, wear=0.9)
    d = unit(vec(0, -0.58, 1.00))
    n = np.cross(d, vec(1, 0, 0))
    for row in range(4):
        x = -1.75
        while x < 1.7:
            w = m.rng.uniform(0.16, 0.30)
            c = vec(x + w / 2, 3.10, -0.36) + d * (row * 0.27 + m.rng.uniform(-0.02, 0.03)) + n * (0.012 + 0.004 * row)
            m.box(c, (w - 0.012, 0.02, 0.40), BOARDS, x=vec(1, 0, 0), y=unit(n + d * 0.08), wear=m.rng.random())
            x += w
    # Notes: curled sheets from the atlas (right half, 2 x 4 cells).
    spots = [(-1.02, 1.92, 0.52, 3), (-0.38, 1.98, 0.40, 0), (0.18, 1.86, 0.46, 4), (0.78, 1.96, 0.38, 1), (1.14, 1.50, 0.36, 5), (-0.70, 1.34, 0.42, 2), (-0.12, 1.32, 0.38, 7), (0.52, 1.30, 0.44, 6), (-1.18, 1.30, 0.34, 4)]
    for k, (x, y, s, cell) in enumerate(spots):
        t = np.linspace(0, 1, 6)
        A, Bq = np.meshgrid(t, t, indexing="ij")
        roll = m.rng.normal() * 0.07
        ax, ay = np.array([np.cos(roll), np.sin(roll)]), np.array([-np.sin(roll), np.cos(roll)])
        lift = 0.012 + 0.07 * (np.clip(np.abs(A - 0.5) * 2 - 0.45, 0, 1) * (1 - Bq)) ** 1.5 * m.rng.uniform(0.5, 1.5) + 0.02 * (1 - Bq) ** 2
        P = np.zeros((6, 6, 3))
        P[..., 0] = x + (A - 0.5) * s * 0.86 * ax[0] + (Bq - 1) * s * ay[0]
        P[..., 1] = y + 0.2 + (A - 0.5) * s * 0.86 * ax[1] + (Bq - 1) * s * ay[1]
        P[..., 2] = 0.09 + lift
        cx, cy = 0.5 + (cell % 2) * 0.25, (cell // 2) * 0.25
        uv = np.stack([cx + 0.006 + A * 0.238, -(cy + 0.006 + (1 - Bq) * 0.238)], -1)
        m.sheet(P, SIGNS, RAW, 0.10 * (1 - Bq) ** 2, uv)
        m.lathe(vec(x, y + 0.2 - 0.03, 0.098), [(0.0, 0.02), (0.012, 0.016), (0.012, 0.0)], METAL, SOOT, 7, axis=vec(0, 0, 1))
    m.finish(out, "tableau")


def ratelier(out):
    """Low armoury rack: eleven arms stand side by side against a padded rail. Faces +z."""
    m = Kit(9)
    W = 4.5
    for x in (-W / 2, 0, W / 2):
        m.log((x, -0.05, -0.32), (x, 1.12, -0.06), 0.055)
        m.log((x, -0.05, 0.42), (x, 0.24, 0.20), 0.045)
        m.bar(vec(x, 0.13, -0.34), vec(x, 0.13, 0.46), 0.08, 0.09, TIMBER)
    m.log((-W / 2 - 0.18, 0.99, -0.05), (W / 2 + 0.18, 0.99, -0.05), 0.05, bend=0.004)
    m.box((0, 0.19, 0.20), (W + 0.2, 0.04, 0.34), BOARDS)
    m.box((0, 0.25, 0.375), (W + 0.2, 0.10, 0.03), BOARDS)
    slots = np.linspace(-W / 2 + 0.24, W / 2 - 0.24, 11)
    # Leather padding between the arms, and a peg on each side of every barrel.
    q = np.linspace(0, TAU, 11)
    x = np.linspace(-W / 2 + 0.05, W / 2 - 0.05, 60)
    X, Q = np.meshgrid(x, q, indexing="ij")
    r = 0.062 + 0.006 * np.abs(np.sin(X * 14))
    m.sheet(np.stack([X, 0.99 + np.sin(Q) * r, -0.05 + np.cos(Q) * r], -1), CANVAS, LEATHER)
    for s in slots:
        for e in (-0.075, 0.075):
            m.bar(vec(s + e, 1.0, 0.0), vec(s + e, 1.03, 0.13), 0.022, 0.022, TIMBER)
    m.collide_box(vec(0, 0.55, 0.05), vec(1, 0, 0), UP, vec(0, 0, 1), vec(W / 2 + 0.15, 0.6, 0.38))
    m.meta["slots"] = [[float(s), 0.22, 0.17] for s in slots]
    m.finish(out, "ratelier")


def vigie(out):
    """Lookout of lashed trunks: deck at 4.8 m, ladder on the south side, canvas roof."""
    m = Kit(10)
    h = 4.8
    for x in (-1, 1):
        for z in (-1, 1):
            m.log((x * 1.55, -0.1, z * 1.55), (x * 1.10, h + 2.45, z * 1.10), 0.095)
            m.lashing((x * 1.25, h - 0.15, z * 1.25), 0.1)
    for s in (-1, 1):
        for a, b, y0, y1 in ((-1.5, 1.3, 0.5, 2.9), (1.4, -1.2, 2.6, 4.6)):
            if s < 0:
                m.log((a, y0, s * 1.42), (b, y1, s * 1.27), 0.045, solid=False)
            m.log((s * 1.42, y0, a), (s * 1.27, y1, b), 0.045, solid=False)
        m.log((-1.45, h - 0.18, s * 1.22), (1.45, h - 0.18, s * 1.22), 0.075, solid=False, bend=0.0)
    for k in range(12):
        x = -1.32 + k * 0.24
        m.box((x, h - 0.03, m.rng.normal() * 0.03), (0.225, 0.045, 2.8 + m.rng.uniform(-0.08, 0.08)), BOARDS, wear=m.rng.random())
    m.collide_box(vec(0, h - 0.06, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(1.42, 0.06, 1.42))
    for y in (h + 0.5, h + 0.95):
        m.log((-1.3, y, -1.18), (1.3, y, -1.18), 0.035, solid=False, bend=0.01)
        for s in (-1, 1):
            m.log((s * 1.18, y, -1.3), (s * 1.18, y, 1.3), 0.035, solid=False, bend=0.01)
    m.collide_box(vec(0, h + 0.5, -1.2), vec(1, 0, 0), UP, vec(0, 0, 1), vec(1.3, 0.5, 0.05))
    for s in (-1, 1):
        m.collide_box(vec(s * 1.2, h + 0.5, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.05, 0.5, 1.3))
    # Ladder.
    for x in (-0.27, 0.27):
        m.log((x, -0.05, 1.92), (x * 0.96, h + 0.95, 1.36), 0.04, solid=False, bend=0.0)
    for k in range(15):
        t = (0.3 + k * 0.33) / (h + 1)
        c = vec(0, -0.05 + t * (h + 1), 1.92 - 0.56 * t)
        m.log(c - vec(0.33, 0, 0), c + vec(0.33, 0, 0), 0.022, sides=6, solid=False, bend=0.0)
    m.collide_box(vec(0, h / 2, 1.62), vec(1, 0, 0), unit(vec(0, h + 1, -0.56)), unit(vec(0, 0.56, h + 1)), vec(0.36, h / 2 + 0.05, 0.03))
    # Roof: a square of canvas on four posts, lifted by a centre pole.
    u, v = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(-1, 1, 25), indexing="ij")
    k = np.maximum(np.abs(u), np.abs(v))
    P = np.stack([u * 1.55 * (1 - 0.06 * np.cos(v * np.pi / 2)), h + 3.25 - 0.95 * k ** 0.85 - 0.08 * np.sin(np.pi * k), v * 1.55 * (1 - 0.06 * np.cos(u * np.pi / 2))], -1)
    m.sheet(P, CANVAS, MADDER, 0.35 * k ** 6)
    m.log((0, h + 2.3, 0), (0, h + 4.6, 0), 0.035, solid=False, bend=0.0)
    for s in (-1, 1):
        m.log((-1.15 * s, h + 2.35, -1.15), (1.15 * s, h + 2.35, 1.15), 0.035, solid=False, bend=0.0)
    pennant(m, vec(0.03, h + 4.5, 0), 1.3, 0.42, MADDER)
    m.meta["deck"] = [0.0, h, 0.0]
    m.meta["ladder"] = [0.0, h / 2 + 0.4, 1.62]
    m.finish(out, "vigie")


def pennant(m, p, length, height, dye):
    t = np.linspace(0, 1, 17)
    w = np.linspace(-0.5, 0.5, 5)
    T, W = np.meshgrid(t, w, indexing="ij")
    P = np.stack([T * length, -0.5 * height + W * height * (1 - 0.8 * T) - 0.10 * T * T, 0.10 * np.sin(T * 7) * T], -1) + p
    m.sheet(P, CANVAS, dye, 0.2 + 0.8 * T)


def porte(out):
    """Way out towards the city: two tripods of trunks, banners, and a rope of pennants between them."""
    m = Kit(11)
    for s in (-1, 1):
        c = vec(s * 4.6, 0, 0)
        apex = c + UP * 4.35
        for k in range(3):
            a = k * TAU / 3 + 0.5 * s
            foot = c + vec(np.cos(a), 0, np.sin(a)) * 0.95 - UP * 0.1
            m.log(foot, apex + (apex - foot) * 0.12, 0.07)
        m.lashing(apex, 0.12)
        m.log(c + vec(-0.75, 3.35, 0.30), c + vec(0.75, 3.35, 0.30), 0.04, solid=False, bend=0.0)
        t, u = np.linspace(0, 1, 27), np.linspace(-0.5, 0.5, 13)
        U, T = np.meshgrid(u, t, indexing="ij")
        w, h = 1.05, 2.1
        point = 0.16 * (1 - np.abs(U) * 2) * smooth(0.85, 1.0, T)
        P = np.stack([U * w * (1 - 0.05 * T), 3.33 - T * h - point, 0.36 + 0.05 * np.sin(U * 9 + T * 3) * T], -1) + c
        uv = np.stack([(U + 0.5) * 0.5, -T], -1)
        m.sheet(P, SIGNS, RAW, 0.85 * T, uv)
        for x in np.linspace(-0.45, 0.45, 5):
            m.rope(c + vec(x, 3.33, 0.36), c + vec(x, 3.40, 0.30), 0, 0.01, 3)
    a, b = vec(-4.6, 4.45, 0), vec(4.6, 4.45, 0)
    line = lambda t: a + (b - a) * t - UP * 0.75 * 4 * t * (1 - t)
    m.rod([line(t) for t in np.linspace(0, 1, 25)], 0.014, CANVAS, OCHRE, 4)
    dyes = [MADDER, CREAM, INDIGO, OCHRE, MOSS]
    for k in range(17):
        t = (k + 1) / 18
        p = line(t)
        v = np.linspace(0, 1, 5)
        U, V = np.meshgrid(np.linspace(-0.5, 0.5, 5), v, indexing="ij")
        l = m.rng.uniform(0.30, 0.46)
        P = np.stack([U * 0.26 * (1 - V * 0.75), -V * l, 0.03 * np.sin(U * 5) * V], -1) + p
        m.sheet(P, CANVAS, dyes[k % 5], 0.2 + 0.7 * V)
    m.finish(out, "porte")


def rondins(out):
    """Seats: a debarked trunk, and one covered with a blanket."""
    for name, seed, cover in (("rondin_a", 12, None), ("rondin_b", 13, (KILIM, RAW)), ("rondin_c", 14, (WOOL, OCHRE))):
        m = Kit(seed)
        m.log((-0.95, 0.21, 0), (0.95, 0.20, 0.03), 0.23, BARK, sides=14, bend=0.02)
        for x in (-0.6, 0.6):
            m.log((x, 0.02, -0.3), (x, 0.03, 0.3), 0.06, BARK, sides=7, solid=False)
        if cover:
            t = np.linspace(-1.05, 1.05, 27)
            A, T = np.meshgrid(np.linspace(-0.45, 0.42, 21), t * 1.9, indexing="ij")
            R = 0.245 + ripple(np.stack([A * 3, T * 2, A * 0], -1), seed, 1.0, 0.018)
            ang = np.clip(T, -1.75, 1.75)
            low = 0.21 + np.cos(ang) * R
            P = np.stack([A + 0.1, np.maximum(low - np.maximum(np.abs(T) - 1.75, 0) * 0.2, 0.012), np.sin(ang) * R * (1 + 0.12 * smooth(1.2, 2.0, np.abs(T)))], -1)
            m.sheet(P, cover[0], cover[1], 0, np.stack([(A + 0.45) / 0.9, (T + 2) / 2], -1))
        m.finish(out, name)


def buches(out):
    """Firewood stacked between stakes, an axe block beside it."""
    m = Kit(15)
    y, row = 0.09, 0
    while row < 6:
        n = 9 - (row % 2) - (row == 5) * 3
        for k in range(n):
            r = m.rng.uniform(0.065, 0.092)
            x = (k - (n - 1) / 2) * 0.185 + m.rng.normal() * 0.012
            m.log((x, y, -0.27 + m.rng.normal() * 0.03), (x + m.rng.normal() * 0.01, y, 0.27 + m.rng.normal() * 0.03), r, BARK, sides=7, solid=False, bend=0.01, taper=0.95)
        y += 0.155
        row += 1
    for x in (-0.95, 0.95):
        for z in (-0.18, 0.18):
            m.log((x, -0.1, z), (x * 1.03, 1.15, z), 0.035, solid=False)
    m.collide_box(vec(0, 0.48, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.92, 0.5, 0.32))
    m.finish(out, "buches")


def forge(out):
    """Raised hearth of salvaged stone and brick with an iron hood; faces +z. The anvil is separate."""
    m = Kit(16)
    m.target = "wall"
    rng = m.rng
    # Coursed stones around a bed of coals.
    for row in range(4):
        y = 0.11 + row * 0.215
        for x0, x1, z, ax in ((-0.75, 0.75, 0.48, 0), (-0.75, 0.75, -0.48, 0), (-0.48, 0.48, 0.75, 1), (-0.48, 0.48, -0.75, 1)):
            a = x0 + (0.0 if row % 2 else 0.14)
            while a < x1 - 0.05:
                w = min(rng.uniform(0.26, 0.42), x1 - a)
                c = vec(a + w / 2, y, z) if ax == 0 else vec(z, y, a + w / 2)
                m.box(c + rng.normal(size=3) * 0.008, (w - 0.012, 0.205, 0.24) if ax == 0 else (0.24, 0.205, w - 0.012), ASHLAR if rng.random() < 0.7 else BRICK, x=rot(UP, rng.normal() * 0.03) @ vec(1, 0, 0), wear=0.5)
                a += w
    m.box((0, 0.74, 0), (1.3, 0.08, 0.80), RUBBLE)
    for i in range(46):
        a = rng.uniform(0, TAU)
        r = 0.40 * np.sqrt(rng.random())
        m.chunk((np.cos(a) * r * 1.2, 0.80 + 0.07 * (1 - r / 0.4), np.sin(a) * r * 0.75), (0.10, 0.07, 0.09), RUBBLE, flat=True, tint=0)
    # Back wall and hood of riveted sheet.
    for row in range(5):
        for k in range(6):
            x = -0.68 + k * 0.27 + (0.12 if row % 2 else 0)
            if x < 0.75:
                m.box((x, 0.98 + row * 0.105, -0.50), (0.255, 0.095, 0.13), BRICK, wear=0.5)
    r0, r1, y0, y1 = 0.78, 0.17, 1.62, 2.30
    lo = [vec(-r0, y0, -0.55), vec(r0, y0, -0.55), vec(r0, y0, 0.50), vec(-r0, y0, 0.50)]
    hi = [vec(-r1, y1, -0.55), vec(r1, y1, -0.55), vec(r1, y1, -0.21), vec(-r1, y1, -0.21)]
    for k in range(4):
        a, b, c, d = lo[k], lo[(k + 1) % 4], hi[(k + 1) % 4], hi[k]
        n = unit(np.cross(b - a, d - a))
        w = np.linalg.norm(b - a)
        s = np.linalg.norm((c + d) / 2 - (a + b) / 2)
        q = (w - np.linalg.norm(c - d)) / 2
        for sg in (1, -1):
            m.add([a, b, c, d], n * sg, [[0, 0], [w, 0], [w - q, s], [q, s]], RUST, [[0, 1, 2], [0, 2, 3]] if (sg > 0) else [[0, 2, 1], [0, 3, 2]], 0.3, 8, tan=unit(b - a))
        m.bar(a, b, 0.05, 0.05, RUST, 8)
    m.lathe((0, y1 - 0.05, -0.38), [(0.17, 0), (0.17, 1.55), (0.19, 1.56), (0.19, 1.62)], RUST, 8, 14)
    m.lathe((0, y1 + 1.72, -0.38), [(0.27, 0), (0.02, 0.16), (0.0, 0.16)], RUST, 8, 14)
    for x in (-0.72, 0.72):
        m.bar(vec(x, 0.85, 0.44), vec(x, y0, 0.46), 0.045, 0.045, RUST, 8)
        m.bar(vec(x, 0.85, -0.5), vec(x, y0, -0.5), 0.045, 0.045, RUST, 8)
    m.collide_box(vec(0, 0.6, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.88, 0.6, 0.62))
    m.target = "wood"
    m.meta["coals"] = [0.0, 0.86, 0.0]
    m.finish(out, "forge")


def enclume(out):
    """London-pattern anvil spiked on a stump, with a ring of straps."""
    import shapely
    m = Kit(17)
    m.lathe((0, -0.05, 0), [(0.36, 0), (0.33, 0.08), (0.30, 0.30), (0.30, 0.57), (0.285, 0.585), (0.0, 0.59)], BARK, RAW, 18, solid=True)
    m.lathe((0, 0.535, 0), [(0.284, 0.0), (0.283, 0.006), (0.0, 0.007)], TIMBER, RAW, 18)
    m.lathe((0, 0.40, 0), [(0.300, 0), (0.312, 0.005), (0.312, 0.05), (0.300, 0.055)], METAL, SOOT, 18)
    body = shapely.Polygon([(-0.21, 0), (0.21, 0), (0.21, 0.05), (0.10, 0.09), (0.085, 0.16), (0.14, 0.21), (0.31, 0.235), (0.31, 0.32), (-0.22, 0.32), (-0.22, 0.30), (-0.20, 0.22), (-0.09, 0.16), (-0.10, 0.09), (-0.21, 0.05)])
    m.plate(body, vec(0, 0.54, 0.065), vec(1, 0, 0), UP, 0.13, METAL, tint=SOOT, bevel=0.008, chips=0.0, min_area=0.001)
    m.lathe((-0.21, 0.54 + 0.262, 0), [(0.060, 0), (0.056, 0.08), (0.040, 0.18), (0.018, 0.28), (0.0, 0.31)], METAL, SOOT, 12, axis=vec(-1, 0.12, 0))
    m.box((0, 0.565, 0), (0.44, 0.05, 0.24), METAL, SOOT)
    m.collide_box(vec(0.02, 0.7, 0), vec(1, 0, 0), UP, vec(0, 0, 1), vec(0.3, 0.17, 0.12))
    m.finish(out, "enclume")


def tapis(out):
    """Rugs around the fire, a bedroll, blankets thrown over a chest and a crate."""
    m = Kit(18)
    rug(m, (0, 0.012, 0), 1.7, 2.7, 0.0, KILIM, RAW)
    m.finish(out, "tapis_a")
    m = Kit(19)
    rug(m, (0, 0.012, 0), 1.5, 2.2, 0.0, WOOL, MOSS)
    m.finish(out, "tapis_b")
    m = Kit(20)
    drape(m, (0, 0, 0), (1.17, 0.46, 0.53), (1.0, 1.9), 0.0, KILIM, RAW, 71, (0.12, 0.1))
    m.finish(out, "plaid_a")
    m = Kit(21)
    drape(m, (0, 0, 0), (0.84, 0.36, 0.42), (0.9, 1.5), 0.0, WOOL, MOSS, 73, (-0.1, 0.15))
    m.finish(out, "plaid_b")
    # Bedroll, tied with straps.
    m = Kit(22)
    q = np.linspace(0, TAU * 2.6, 60)
    r = 0.055 + 0.016 * q / TAU * 2.2
    X, Q = np.meshgrid(np.linspace(-0.34, 0.34, 15), q, indexing="ij")
    Rr = np.broadcast_to(r, X.shape) * (1 - 0.13 * np.exp(-((np.abs(X) - 0.2) / 0.03) ** 2))
    m.sheet(np.stack([X, 0.15 + np.sin(Q) * Rr, np.cos(Q) * Rr], -1), WOOL, INDIGO)
    for x in (-0.2, 0.2):
        a = np.linspace(0, TAU, 15)
        m.rod(np.stack([np.full(15, x), 0.15 + np.sin(a) * 0.138, np.cos(a) * 0.138], 1), 0.012, CANVAS, LEATHER, 4)
    m.finish(out, "couchage")


def trepied(out):
    """Tripod over the fire, chain and hook; the pot is a scanned prop."""
    m = Kit(23)
    apex = vec(0, 1.95, 0)
    for k in range(3):
        a = k * TAU / 3 + 0.35
        foot = vec(np.cos(a) * 1.05, -0.04, np.sin(a) * 1.05)
        m.log(foot, apex + (apex - foot) * 0.09, 0.03, solid=False, bend=0.01, sides=7)
    m.lashing(apex, 0.05)
    m.rod([apex, vec(0, 1.0, 0)], 0.009, METAL, SOOT, 4)
    # Half-burnt logs leaning on each other.
    for k in range(6):
        a = k * TAU / 6 + 0.2
        m.log((np.cos(a) * 0.62, 0.10, np.sin(a) * 0.62), (np.cos(a + 0.35) * 0.07, 0.40 + 0.05 * (k % 2), np.sin(a + 0.35) * 0.07), 0.058, BARK, SOOT, sides=7, solid=False)
    m.meta["hook"] = [0.0, 0.92, 0.0]
    m.finish(out, "trepied")


def jalon(out):
    """Lookout mark: a staff wedged in a cairn, a long pennant and a rag."""
    m = Kit(29)
    m.log((0, -0.1, 0), (0.05, 2.7, -0.03), 0.032, solid=False, bend=0.012, sides=7)
    pennant(m, vec(0.05, 2.62, -0.03), 1.25, 0.42, MADDER)
    m.lashing((0.045, 2.55, -0.03), 0.034)
    m.lashing((0.04, 2.25, -0.02), 0.034)
    r = m.rng
    m.target = "wall"
    for k in range(19):
        level = 0 if k < 8 else 1 if k < 14 else 2
        a = k * 2.399
        d = [0.31, 0.19, 0.09][level]
        s = r.uniform(0.17, 0.27) * [1.1, 0.9, 0.75][level]
        m.chunk((np.cos(a) * d, 0.07 + level * 0.14, np.sin(a) * d), (s * 1.3, s * 0.75, s), SECTION, face=CONCRETE if k % 3 else SECTION, seed=k + 3)
    m.finish(out, "jalon")


MODELS = [jalon, tente, auvent, linge, tableau, ratelier, vigie, porte, rondins, buches, forge, enclume, tapis, trepied]

if __name__ == "__main__":
    for fn in MODELS:
        if not sys.argv[3:] or fn.__name__ in sys.argv[3:]:
            t = time.time()
            fn(sys.argv[2])
            print(f"{fn.__name__}: {time.time() - t:.1f}s")
