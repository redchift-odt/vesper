"""Capitals drawn for the inscriptions of the great bell: a sturdy founder's roman, cut in polygons one unit
tall. Our own drawing, no font file behind it.
"""
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box as rect

T, H, S = 0.165, 0.095, 0.075          # thick stroke, thin stroke, height of a serif


def line(x0, y0, x1, y1, t):
    return LineString([(x0, y0), (x1, y1)]).buffer(t / 2, cap_style="flat")


def arc(cx, cy, rx, ry, a0, a1, thin=H, thick=T, n=20):
    """Stroke along an ellipse, thick where it runs upwards."""
    a = np.radians(np.linspace(a0, a1, n))
    p = np.stack([cx + np.cos(a) * rx, cy + np.sin(a) * ry], 1)
    w = (thin + (thick - thin) * np.abs(np.cos(a)) ** 1.5) / 2
    nrm = np.stack([np.cos(a) / rx, np.sin(a) / ry], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    return Polygon(np.concatenate([p + nrm * w[:, None], (p - nrm * w[:, None])[::-1]])).buffer(0)


def stem(x, y0=0.0, y1=1.0, t=T, foot=True, head=True):
    """Upright with its two serifs."""
    parts = [rect(x - t / 2, y0, x + t / 2, y1)]
    e = t / 2 + 0.085
    if foot:
        parts.append(Polygon([(x - e, y0), (x + e, y0), (x + e, y0 + S * 0.5), (x + t / 2, y0 + S * 1.5), (x - t / 2, y0 + S * 1.5), (x - e, y0 + S * 0.5)]))
    if head:
        parts.append(Polygon([(x - e, y1), (x + e, y1), (x + e, y1 - S * 0.5), (x + t / 2, y1 - S * 1.5), (x - t / 2, y1 - S * 1.5), (x - e, y1 - S * 0.5)]))
    return shapely.union_all(parts)


def bar(x0, x1, y, beak=0):
    """Thin arm ending in a beak: 1 up, -1 down, 2 both ways."""
    parts = [rect(x0, y - H / 2, x1, y + H / 2)]
    if beak:
        lo, hi = (y - 0.13 if beak in (-1, 2) else y - H / 2), (y + 0.13 if beak in (1, 2) else y + H / 2)
        parts.append(rect(x1 - 0.07, lo, x1, hi))
    return shapely.union_all(parts)


def clip(g, x0=-1, y0=0.0, x1=2, y1=1.0):
    return g.intersection(rect(x0, y0, x1, y1))


def _draw(c):
    u = shapely.union_all
    if c == "A":
        return u([clip(line(0.09, 0, 0.42, 1.0, H)), clip(line(0.74, 0, 0.41, 1.0, T)), rect(0.2, 0.30, 0.64, 0.39), rect(0.0, 0, 0.2, 0.05), rect(0.62, 0, 0.86, 0.05)]), 0.84
    if c == "B":
        return u([stem(0.14), arc(0.3, 0.755, 0.22, 0.2, -90, 90), rect(0.14, 0.905, 0.31, 1.0), rect(0.14, 0.51, 0.31, 0.60), arc(0.32, 0.28, 0.26, 0.235, -90, 90), rect(0.14, 0.0, 0.33, 0.092)]), 0.64
    if c == "C":
        return u([arc(0.46, 0.5, 0.36, 0.455, 48, 312, n=28), rect(0.66, 0.70, 0.74, 0.93), rect(0.66, 0.07, 0.74, 0.27)]), 0.78
    if c == "D":
        return u([stem(0.14), arc(0.3, 0.5, 0.42, 0.455, -90, 90, n=24), rect(0.14, 0.0, 0.31, 0.092), rect(0.14, 0.908, 0.31, 1.0)]), 0.80
    if c == "E":
        return u([stem(0.14), bar(0.14, 0.60, 0.952, -1), bar(0.14, 0.52, 0.52, 2), bar(0.14, 0.64, 0.048, 1)]), 0.68
    if c == "F":
        return u([stem(0.14), bar(0.14, 0.60, 0.952, -1), bar(0.14, 0.52, 0.52, 2)]), 0.62
    if c == "G":
        return u([arc(0.46, 0.5, 0.36, 0.455, 48, 318, n=28), rect(0.66, 0.70, 0.74, 0.93), rect(0.60, 0.06, 0.75, 0.46), rect(0.50, 0.42, 0.82, 0.48)]), 0.84
    if c == "H":
        return u([stem(0.14), stem(0.66), bar(0.14, 0.66, 0.52)]), 0.80
    if c == "I":
        return stem(0.14), 0.28
    if c == "J":
        return u([stem(0.30, 0.13, 1.0, foot=False), arc(0.13, 0.17, 0.17, 0.2, -100, 0, n=10), Point(0.09, 0.0).buffer(0.07, 4)]), 0.42
    if c == "K":
        return u([stem(0.14), clip(line(0.18, 0.40, 0.66, 1.0, H)), clip(line(0.32, 0.60, 0.70, 0.0, T)), rect(0.52, 0.95, 0.74, 1.0), rect(0.58, 0, 0.80, 0.05)]), 0.76
    if c == "L":
        return u([stem(0.14), bar(0.14, 0.60, 0.048, 1)]), 0.64
    if c == "M":
        return u([stem(0.12, t=H), stem(0.82), clip(line(0.13, 1.0, 0.47, 0.06, T)), clip(line(0.80, 1.0, 0.47, 0.06, H))]), 0.96
    if c == "N":
        return u([stem(0.12, t=H), stem(0.68, t=H), clip(line(0.12, 1.0, 0.68, 0.0, T))]), 0.80
    if c == "O":
        return arc(0.45, 0.5, 0.36, 0.455, 0, 360, n=36), 0.90
    if c == "P":
        return u([stem(0.14), arc(0.3, 0.715, 0.25, 0.24, -90, 90), rect(0.14, 0.908, 0.31, 1.0), rect(0.14, 0.43, 0.31, 0.522)]), 0.62
    if c == "Q":
        return u([arc(0.45, 0.5, 0.36, 0.455, 0, 360, n=36), line(0.46, 0.22, 0.86, -0.10, T * 0.85)]), 0.90
    if c == "R":
        return u([stem(0.14), arc(0.3, 0.735, 0.24, 0.22, -90, 90), rect(0.14, 0.908, 0.31, 1.0), rect(0.14, 0.47, 0.31, 0.562), clip(line(0.32, 0.52, 0.68, 0.0, T)), rect(0.56, 0, 0.78, 0.05)]), 0.74
    if c == "S":
        return u([arc(0.33, 0.735, 0.21, 0.22, 35, 275, n=20, thin=0.13, thick=0.14), arc(0.33, 0.27, 0.24, 0.24, -142, 98, n=20, thin=0.13, thick=0.15), rect(0.45, 0.72, 0.53, 0.93), rect(0.08, 0.07, 0.16, 0.28)]), 0.62
    if c == "T":
        return u([stem(0.37, head=False), bar(0.05, 0.69, 0.952, -1), rect(0.05, 0.82, 0.12, 0.98)]), 0.74
    if c == "U":
        return u([rect(0.06, 0.32, 0.06 + T, 1.0), rect(0.60, 0.32, 0.60 + H, 1.0), arc(0.40, 0.335, 0.26, 0.29, 180, 360), rect(0.0, 0.95, 0.30, 1.0), rect(0.54, 0.95, 0.76, 1.0)]), 0.78
    if c == "V":
        return u([clip(line(0.10, 1.0, 0.43, 0.0, T)), clip(line(0.74, 1.0, 0.41, 0.0, H)), rect(0.0, 0.95, 0.24, 1.0), rect(0.64, 0.95, 0.84, 1.0)]), 0.82
    if c == "X":
        return u([clip(line(0.10, 1.0, 0.66, 0.0, T)), clip(line(0.66, 1.0, 0.10, 0.0, H)), rect(0.0, 0.95, 0.24, 1.0), rect(0.55, 0.95, 0.76, 1.0), rect(0.0, 0, 0.20, 0.05), rect(0.53, 0, 0.78, 0.05)]), 0.78
    if c == "Y":
        return u([clip(line(0.08, 1.0, 0.39, 0.45, T)), clip(line(0.72, 1.0, 0.39, 0.45, H)), stem(0.39, 0, 0.5, head=False), rect(0.0, 0.95, 0.22, 1.0), rect(0.61, 0.95, 0.80, 1.0)]), 0.78
    if c == "Z":
        return u([rect(0.05, 0.905, 0.64, 1.0), rect(0.05, 0, 0.66, 0.095), clip(line(0.12, 0.0, 0.58, 1.0, T)), rect(0.05, 0.80, 0.12, 0.98), rect(0.59, 0.02, 0.66, 0.22)]), 0.72
    if c == "'":
        return Polygon([(0.05, 1.02), (0.19, 1.02), (0.12, 0.72), (0.07, 0.72)]), 0.20
    if c == "·":
        return Polygon([(0.12, 0.38), (0.24, 0.5), (0.12, 0.62), (0.0, 0.5)]), 0.26
    if c == "1":
        return u([stem(0.24, head=False), clip(line(0.03, 0.74, 0.26, 0.98, H))]), 0.46
    if c == "2":
        return u([arc(0.31, 0.72, 0.21, 0.235, -20, 165, n=16, thin=0.13, thick=0.15), clip(line(0.10, 0.03, 0.51, 0.66, T * 0.85)), rect(0.05, 0.0, 0.58, 0.10), rect(0.51, 0.0, 0.58, 0.22)]), 0.62
    if c == "4":
        return u([rect(0.38, 0.0, 0.38 + T, 1.0), clip(line(0.05, 0.28, 0.42, 1.0, H)), rect(0.02, 0.24, 0.66, 0.335), rect(0.29, 0, 0.64, 0.05)]), 0.66
    if c == "0":
        return arc(0.33, 0.5, 0.25, 0.455, 0, 360, n=30), 0.66
    if c == "8":
        return u([arc(0.31, 0.745, 0.19, 0.21, 0, 360, n=22), arc(0.31, 0.275, 0.23, 0.235, 0, 360, n=24)]), 0.62
    raise KeyError(c)


ACCENTS = {"É": ("E", [(0.30, 1.07), (0.44, 1.07), (0.56, 1.24), (0.46, 1.27)]), "È": ("E", [(0.34, 1.07), (0.48, 1.07), (0.32, 1.27), (0.22, 1.24)]),
           "À": ("A", [(0.38, 1.07), (0.52, 1.07), (0.36, 1.27), (0.26, 1.24)])}
_cache = {}


def glyph(c):
    """(polygon, advance) of a letter one unit tall."""
    if c not in _cache:
        if c in ACCENTS:
            base, mark = ACCENTS[c]
            g, w = _draw(base)
            _cache[c] = (shapely.union_all([g, Polygon(mark)]), w)
        else:
            _cache[c] = _draw(c)
    return _cache[c]


def compose(text, gap=0.10, space=0.42):
    """[(polygon, x), ...], width of the line."""
    out, x = [], 0.0
    for c in text:
        if c == " ":
            x += space
            continue
        g, w = glyph(c)
        out.append((shapely.affinity.translate(g, x, 0), x + w / 2))
        x += w + gap
    return out, x - gap
