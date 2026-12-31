"""Objects of the greenhouses (CC0, Poly Haven), reduced and packed exactly like those of the city (props.py).

    blender -b --factory-startup --python-exit-code 1 -P wilds_props.py -- <raw folder>     then wilds/bake.gd
    python wilds_props.py textures                                                          tex/wilds/objets/
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import props  # noqa: E402

props.PROPS = {
    "pot": ("planter_pot_clay", None, 700, 1.0, 512),
    "jardiniere": ("planter_box_02", None, 900, 1.0, 512),
    "arrosoir": ("watering_can_metal_01", None, 1100, 1.0, 512),
    "semis": ("seeding_tray_01", None, 700, 1.0, 512),
    "beche": ("rusted_spade_01", None, 700, 1.0, 512),
    "etal": ("wooden_table_02", None, 900, 1.0, 512),
}
props.OUT = props.HERE.parent.parent / "VesperGodot" / "friches" / "tex" / "wilds" / "objets"

if __name__ == "__main__":
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        props.mesh_props(Path(args[0]), args[1:] or list(props.PROPS))
    else:
        props.textures(list(props.PROPS))
