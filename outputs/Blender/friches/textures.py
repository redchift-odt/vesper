"""Generate the foliage atlases used by Les Friches (leaves, ivy strands, wall ivy, ferns, flowers, telegraph ring).

Usage: python textures.py <output folder>
Only Pillow is required. Shapes are drawn 4x larger then filtered down for clean edges.
"""
import math, random, sys
from PIL import Image, ImageDraw, ImageFilter

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
SS = 4


def leaf_points(cx, cy, length, width, angle, bend=0.0, steps=14):
    """Almond-shaped leaf, base at (cx, cy), pointing along angle."""
    pts_l, pts_r = [], []
    ca, sa = math.cos(angle), math.sin(angle)
    for i in range(steps + 1):
        t = i / steps
        half = width * math.sin(math.pi * t) ** 0.8 * (1.0 - 0.25 * t)
        along = length * t
        curve = bend * length * t * t
        for side, pts in ((1, pts_l), (-1, pts_r)):
            x, y = along, side * half + curve
            pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts_l + pts_r[::-1]


def finish(rgb, alpha, size, name):
    """Downsample with a coloured matte so filtered edges never turn black."""
    rgb = rgb.resize((size[0], size[1]), Image.LANCZOS)
    alpha = alpha.resize((size[0], size[1]), Image.LANCZOS)
    rgb.putalpha(alpha)
    rgb.save(f"{OUT}/{name}.png")


def green(rng, light):
    h = rng.uniform(0.0, 1.0)
    base = (
        int(36 + 52 * light + 22 * h),
        int(80 + 78 * light + 20 * h),
        int(20 + 28 * light + 6 * h),
    )
    return base


def leaves(seed=3):
    rng = random.Random(seed)
    W = 1024 * SS
    rgb = Image.new("RGB", (W, W), (70, 112, 38))
    alpha = Image.new("L", (W, W), 0)
    dr, da = ImageDraw.Draw(rgb), ImageDraw.Draw(alpha)
    # thin twigs that tie the cluster together
    for i in range(9):
        a = rng.uniform(0, math.tau)
        dr.line([(W / 2, W / 2), (W / 2 + W * 0.33 * math.cos(a), W / 2 + W * 0.33 * math.sin(a))], fill=(70, 52, 30), width=SS * 3)
        da.line([(W / 2, W / 2), (W / 2 + W * 0.33 * math.cos(a), W / 2 + W * 0.33 * math.sin(a))], fill=255, width=SS * 3)
    count = 470
    drawn = 0
    while drawn < count:
        depth = drawn / count  # later leaves are drawn on top and lighter
        r = W * 0.37 * math.sqrt(rng.random())
        a = rng.uniform(0, math.tau)
        cx, cy = W / 2 + r * math.cos(a), W / 2 + r * math.sin(a) * 0.92
        length = W * rng.uniform(0.05, 0.085)
        ang = a + rng.uniform(-0.9, 0.9) if r > W * 0.1 and rng.random() < 0.7 else rng.uniform(0, math.tau)
        tip = (cx + length * math.cos(ang), cy + length * math.sin(ang))
        if math.hypot(tip[0] - W / 2, tip[1] - W / 2) > W * 0.48:
            continue
        drawn += 1
        pts = leaf_points(cx, cy, length, length * rng.uniform(0.28, 0.38), ang, rng.uniform(-0.25, 0.25))
        col = green(rng, depth * 0.8 + rng.uniform(-0.15, 0.2))
        if rng.random() < 0.025:
            col = (int(118 + rng.uniform(0, 30)), int(126 + rng.uniform(0, 24)), 38)
        dr.polygon(pts, fill=col)
        da.polygon(pts, fill=255)
        tip = pts[len(pts) // 4]
        mid = ((pts[0][0] + pts[len(pts) // 2 - 1][0]) / 2, (pts[0][1] + pts[len(pts) // 2 - 1][1]) / 2)
        vein = tuple(max(0, c - 28) for c in col)
        dr.line([pts[0], pts[len(pts) // 2 - 1]], fill=vein, width=SS * 2)
    finish(rgb, alpha, (1024, 1024), "leaves")


def ivy(seed=8):
    rng = random.Random(seed)
    w, h = 256 * SS, 1024 * SS
    rgb = Image.new("RGB", (w, h), (62, 100, 36))
    alpha = Image.new("L", (w, h), 0)
    dr, da = ImageDraw.Draw(rgb), ImageDraw.Draw(alpha)
    for strand in range(3):
        x0 = w * (0.3 + 0.2 * strand) + rng.uniform(-20, 20)
        stem = []
        for i in range(60):
            t = i / 59
            stem.append((x0 + math.sin(t * 9 + strand * 2) * w * 0.07, t * h * rng.uniform(0.75, 1.0)))
        dr.line(stem, fill=(76, 58, 34), width=SS * 3)
        da.line(stem, fill=255, width=SS * 3)
        for i, (x, y) in enumerate(stem[1:]):
            if rng.random() < 0.8:
                side = 1 if i % 2 else -1
                ang = math.pi / 2 + side * rng.uniform(0.6, 1.3)
                length = w * rng.uniform(0.16, 0.26) * (1.0 - 0.35 * y / h)
                pts = leaf_points(x, y, length, length * 0.42, ang - math.pi, rng.uniform(-0.2, 0.2))
                col = green(rng, rng.uniform(0.1, 0.9))
                dr.polygon(pts, fill=col)
                da.polygon(pts, fill=255)
    finish(rgb, alpha, (256, 1024), "ivy")


def flowers(seed=12):
    rng = random.Random(seed)
    W = 512 * SS
    rgb = Image.new("RGB", (W, W), (90, 120, 50))
    alpha = Image.new("L", (W, W), 0)
    dr, da = ImageDraw.Draw(rgb), ImageDraw.Draw(alpha)
    palettes = [((245, 242, 230), (240, 200, 60)), ((255, 214, 72), (200, 120, 30)),
                ((236, 140, 170), (250, 230, 120)), ((130, 150, 245), (250, 240, 200))]
    for cell, (petal, heart) in enumerate(palettes):
        ox, oy = (cell % 2) * W / 2, (cell // 2) * W / 2
        for k in range(7):
            cx = ox + W / 4 + rng.uniform(-W * 0.15, W * 0.15)
            cy = oy + W / 4 + rng.uniform(-W * 0.12, W * 0.18)
            # stem
            dr.line([(cx, cy), (cx + rng.uniform(-20, 20), oy + W / 2 - 4)], fill=(60, 110, 40), width=SS * 4)
            da.line([(cx, cy), (cx, oy + W / 2 - 4)], fill=255, width=SS * 4)
            radius = W * rng.uniform(0.035, 0.06)
            n = rng.choice([5, 6, 8, 12])
            for p in range(n):
                a = p / n * math.tau + rng.uniform(-0.1, 0.1)
                pts = leaf_points(cx, cy, radius, radius * 0.45, a)
                shade = rng.uniform(0.85, 1.0)
                dr.polygon(pts, fill=tuple(int(c * shade) for c in petal))
                da.polygon(pts, fill=255)
            dr.ellipse([cx - radius * 0.3, cy - radius * 0.3, cx + radius * 0.3, cy + radius * 0.3], fill=heart)
            da.ellipse([cx - radius * 0.3, cy - radius * 0.3, cx + radius * 0.3, cy + radius * 0.3], fill=255)
    finish(rgb, alpha, (512, 512), "flowers")


def ivy_leaf(cx, cy, size, angle):
    """Three-lobed ivy leaf as a polygon."""
    pts = []
    for i in range(48):
        t = i / 48 * math.tau
        lobe = 0.62 + 0.38 * abs(math.cos(1.5 * t)) ** 0.7
        r = size * lobe * (1.0 - 0.18 * math.sin(t))
        a = t + angle
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def wall_ivy(seed=21):
    """Tileable carpet of ivy for the concrete shader (alpha = coverage)."""
    rng = random.Random(seed)
    W = 512 * SS
    rgb = Image.new("RGB", (W, W), (40, 72, 26))
    alpha = Image.new("L", (W, W), 0)
    dr, da = ImageDraw.Draw(rgb), ImageDraw.Draw(alpha)

    def wrapped(fn):
        for ox in (-W, 0, W):
            for oy in (-W, 0, W):
                fn(ox, oy)

    for k in range(14):
        x, y = rng.uniform(0, W), rng.uniform(0, W)
        stem = [(x, y)]
        for i in range(30):
            x += rng.uniform(-30, 30) * SS / 4
            y += 14 * SS
            stem.append((x, y))
        wrapped(lambda ox, oy: (dr.line([(a + ox, b + oy) for a, b in stem], fill=(70, 54, 34), width=SS * 3),
                                 da.line([(a + ox, b + oy) for a, b in stem], fill=255, width=SS * 3)))
    for k in range(900):
        cx, cy = rng.uniform(0, W), rng.uniform(0, W)
        size = W * rng.uniform(0.018, 0.034)
        pts = ivy_leaf(0, 0, size, rng.uniform(0, math.tau))
        light = rng.uniform(0.0, 1.0) * (0.4 + 0.6 * k / 900)
        col = green(rng, light)
        vein = tuple(max(0, c - 22) for c in col)

        def draw(ox, oy, pts=pts, cx=cx, cy=cy, col=col, vein=vein, size=size):
            poly = [(cx + a + ox, cy + b + oy) for a, b in pts]
            dr.polygon(poly, fill=col)
            da.polygon(poly, fill=255)
            dr.line([(cx + ox, cy + oy), poly[0]], fill=vein, width=SS)
            dr.line([(cx + ox, cy + oy), poly[16]], fill=vein, width=SS)
            dr.line([(cx + ox, cy + oy), poly[32]], fill=vein, width=SS)
        wrapped(draw)
    finish(rgb, alpha, (512, 512), "ivy_wall")


def fern(seed=31):
    """One fern frond, base at the bottom centre, tip at the top."""
    rng = random.Random(seed)
    w, h = 256 * SS, 1024 * SS
    rgb = Image.new("RGB", (w, h), (52, 92, 30))
    alpha = Image.new("L", (w, h), 0)
    dr, da = ImageDraw.Draw(rgb), ImageDraw.Draw(alpha)
    spine = [(w / 2 + math.sin(t / 40 * 2.2) * w * 0.03, h - t / 40 * h * 0.98) for t in range(41)]
    for i in range(2, 41):
        t = i / 40
        x, y = spine[i]
        reach = w * 0.47 * math.sin(math.pi * min(0.97, t ** 0.75)) * (1.0 - 0.2 * t)
        if reach < SS * 6:
            continue
        for side in (-1, 1):
            ang = -0.42 if side > 0 else math.pi + 0.42
            ca, sa = math.cos(ang), math.sin(ang)
            col = green(rng, 0.2 + 0.55 * t + rng.uniform(-0.12, 0.12))
            n = max(3, int(reach / (SS * 5)))
            for j in range(n):
                u = (j + 0.5) / n
                px, py = x + ca * reach * u, y + sa * reach * u
                size = reach * 0.15 * (1.0 - 0.55 * u) + SS * 2
                for s2 in (-1, 1):
                    la = ang + s2 * 1.15
                    pts = leaf_points(px, py, size * 1.7, size * 0.55, la)
                    dr.polygon(pts, fill=col)
                    da.polygon(pts, fill=255)
            dr.line([(x, y), (x + ca * reach, y + sa * reach)], fill=(66, 98, 34), width=SS * 2)
            da.line([(x, y), (x + ca * reach, y + sa * reach)], fill=255, width=SS * 2)
    dr.line(spine, fill=(80, 100, 40), width=SS * 4)
    da.line(spine, fill=255, width=SS * 4)
    finish(rgb, alpha, (256, 1024), "fern")


def leaf(seed=41):
    """A single falling leaf for the particles."""
    rng = random.Random(seed)
    W = 64 * SS
    rgb = Image.new("RGB", (W, W), (90, 110, 40))
    alpha = Image.new("L", (W, W), 0)
    dr, da = ImageDraw.Draw(rgb), ImageDraw.Draw(alpha)
    pts = leaf_points(W * 0.12, W * 0.88, W * 0.85, W * 0.26, -math.pi / 4, 0.1)
    dr.polygon(pts, fill=(118, 132, 44))
    da.polygon(pts, fill=255)
    dr.line([pts[0], pts[len(pts) // 2 - 1]], fill=(86, 100, 30), width=SS * 2)
    finish(rgb, alpha, (64, 64), "leaf")


def ring():
    W = 256 * SS
    rgb = Image.new("RGB", (W, W), (255, 255, 255))
    alpha = Image.new("L", (W, W), 0)
    da = ImageDraw.Draw(alpha)
    # soft filled disc with a bright rim: the decal modulates the colour
    for i in range(60):
        t = i / 59
        r = W / 2 * (1 - t)
        val = int(255 * (0.18 + 0.82 * max(0.0, 1 - t * 14)))
        da.ellipse([W / 2 - r, W / 2 - r, W / 2 + r, W / 2 + r], fill=val if t < 0.07 else int(60 + 30 * t))
    alpha = alpha.filter(ImageFilter.GaussianBlur(SS * 2))
    finish(rgb, alpha, (256, 256), "ring")


leaves()
ivy()
wall_ivy()
fern()
leaf()
flowers()
ring()
print("ok")
