"""Prépare le ciel des Friches depuis un HDRI Poly Haven (CC0) : moitié haute, disque solaire
retiré (le jeu dessine le sien), plage lumineuse compressée par c/(1+c).

    blender -b --python-exit-code 1 -P sky.py -- <entrée.hdr> <sortie.jpg>
"""
import math
import sys

from pathlib import Path

import bpy
import numpy as np

source, target = (str(Path(p).resolve()) for p in sys.argv[sys.argv.index("--") + 1:][:2])
img = bpy.data.images.load(source)
img.colorspace_settings.name = "Linear Rec.709"
w, h = img.size
px = np.empty(w * h * 4, np.float32)
img.pixels.foreach_get(px)
px = px.reshape(h, w, 4)[..., :3]          # ligne 0 en bas
up = px[h // 2:]
lum = up @ np.array([0.2126, 0.7152, 0.0722], np.float32)
y, x = np.unravel_index(np.argmax(lum), lum.shape)
elevation = (y + 0.5) / (h / 2) * 90.0
azimuth = (x + 0.5) / w * 360.0
print(f"SUN u={x / w:.4f} azimut={azimuth:.1f} hauteur={elevation:.1f} max={lum.max():.0f}")
print("LUM", {p: round(float(np.percentile(lum, p)), 3) for p in (1, 10, 50, 90, 99, 99.9)})
for band in (0.02, 0.15, 0.4, 0.8):
    row = up[int(band * (h // 2 - 1))]
    print("BANDE", band, np.round(row.mean(0), 3))
# Autour du soleil, plafonne pour ne garder que le halo des nuages.
out = np.minimum(up, 12.0)
out = out / (1.0 + out)
out = np.where(out <= 0.0031308, out * 12.92, 1.055 * np.power(out, 1 / 2.4) - 0.055)
rgba = np.ones((h // 2, w, 4), np.float32)
rgba[..., :3] = out
res = bpy.data.images.new("sky", w, h // 2, alpha=False, float_buffer=False)
res.colorspace_settings.name = "Non-Color"
res.pixels.foreach_set(rgba.ravel())
res.filepath_raw = target
res.file_format = "JPEG"
bpy.context.scene.render.image_settings.quality = 95
res.save(quality=95)
print("OK", target, w, h // 2)
