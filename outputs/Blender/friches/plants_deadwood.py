"""Bois mort, souches et rochers moussus : scans simplifiés en deux niveaux de détail (deadwood.glb).

    blender -b --factory-startup --python-exit-code 1 -P plants_deadwood.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plants_kit as kit  # noqa: E402

SETS = {  # name: (scan, prefix of the objects to keep, scale, triangles near, far)
    "log": ("dead_tree_trunk_02", "", 1.25, 3200, 420),
    "pole": ("dead_tree_trunk", "", 1.3, 1400, 240),
    "stump": ("tree_stump_01", "", 1.1, 3200, 420),
    "stub": ("tree_stump_02", "", 1.1, 3200, 420),
    "branch": ("dry_branches_medium_01", "", 1.3, 700, 140),
    "rock": ("rock_moss_set_01", "", 1.0, 900, 160),
    "stone": ("rock_moss_set_02", "", 1.0, 900, 160),
}
objects, info = [], {}
for name, (scan, prefix, scale, near, far) in SETS.items():
    parts = [s for k, (s, _) in kit.load(scan).items() if k.startswith(prefix)]
    info[name] = []
    for i, s in enumerate(parts):
        lo, hi = s.v.min(0), s.v.max(0)
        s = s.moved(np.eye(3) * scale, -np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]) * scale)
        s.mat[:] = 0
        info[name].append([round(float(x), 2) for x in (hi - lo) * scale])
        for lod, tris in enumerate((near, far)):
            m = kit.decimate(s, tris)
            col = np.ones((len(m.t), 3, 4))
            col[..., 1] = 0
            objects.append((f"{name}{i}_{lod}", m, col))
kit.reset()
kit.export([kit.add_object(k, kit.make_mesh(k, m, normals=kit.smooth_normals(m), colors=c)) for k, m, c in objects], "deadwood")
kit.save_json("deadwood", info)
print(info)
