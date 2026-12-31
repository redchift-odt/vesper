"""Scanned objects (CC0, Poly Haven) of the houses of Le Refuge, prepared like those of props.py.

    blender -b --factory-startup --python-exit-code 1 -P village_props.py -- <raw folder> [name ...]
    python village_props.py textures [name ...]

Then bake.gd: raw folder -> models/village/props/<name>.res. Textures: tex/village/props/.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import props  # noqa: E402

props.OUT = props.HERE.parent.parent / "VesperGodot" / "friches" / "tex" / "village" / "props"
props.KITS = {}
# name: (asset, parts kept (regex) or None, triangles, scale, texture size)
props.PROPS = {
    # books, papers, instruments
    "livres": ("book_encyclopedia_set_01", None, 2400, 1.25, 512),
    "etagere_vieille": ("wooden_bookshelf_worn", None, 1600, 1.0, 512),
    "compas": ("seadogs_compass", None, 700, 1.3, 256),
    "loupe": ("magnifying_glass_01", None, 420, 1.0, 256),
    "microscope": ("vintage_microscope", None, 2200, 1.1, 256),
    "chimie": ("chemistry_set", None, 3000, 1.0, 256),
    "navire": ("dutch_ship_medium", None, 6500, 0.052, 384),
    "cadre_a": ("fancy_picture_frame_01", None, 500, 1.35, 256),
    "cadre_b": ("fancy_picture_frame_02", None, 1200, 1.1, 256),
    "ardoise": ("standing_chalkboard_01", None, 900, 1.0, 512),
    "horloge": ("vintage_grandfather_clock_01", None, 2600, 1.0, 512),
    "pendule": ("mantel_clock_01", None, 1400, 1.2, 256),
    "echecs": ("chess_set", None, 4200, 1.0, 256),
    "coquillage": ("lambis_shell", None, 700, 1.6, 256),
    # furniture
    "berceuse": ("Rockingchair_01", None, 2000, 1.0, 512),
    "table_haute": ("round_wooden_table_01", None, 1200, 0.78, 512),
    "table_longue": ("wooden_table_02", None, 196, 1.35, 512),
    "bureau": ("WoodenTable_03", None, 1200, 1.1, 512),
    "gueridon": ("side_table_01", None, 700, 1.0, 256),
    "tabouret_haut": ("wooden_stool_01", None, 900, 1.05, 256),
    "tabouret_bas": ("wooden_stool_02", None, 800, 1.7, 256),
    "chaise_paille": ("gallinera_chair", None, 1500, 1.0, 512),
    "coffre_bas": ("gallinera_table", None, 1100, 1.1, 512),
    "armoire": ("GothicCabinet_01", None, 2600, 1.0, 512),
    "vaisselier": ("vintage_cabinet_01", None, 3200, 1.0, 512),
    "commode": ("vintage_wooden_drawer_01", None, 1500, 0.85, 512),
    "etagere_peinte": ("painted_wooden_shelves", None, 524, 1.0, 256),
    "coffre_tresor": ("treasure_chest", None, 3400, 1.1, 512),
    "poele_faience": ("scandinavian_masonry_heater", None, 2600, 1.0, 512),
    "rouet": ("spinning_wheel_01", None, 2600, 1.0, 256),
    "salon_jardin": ("outdoor_table_chair_set_01", None, 2600, 1.0, 512),
    "table_banc": ("wooden_picnic_table", None, 1500, 0.92, 512),
    # table, kitchen
    "the": ("tea_set_01", None, 3200, 1.0, 256),
    "vase_haut": ("brass_vase_01", None, 900, 1.0, 256),
    "vase_petit": ("brass_vase_03", None, 500, 1.2, 256),
    "vase_bleu": ("ceramic_vase_02", None, 700, 1.0, 256),
    "amphore": ("antique_ceramic_vase_01", None, 800, 1.2, 256),
    "cruche": ("jug_01", None, 700, 1.0, 256),
    "bouteilles": ("wine_bottles_01", None, 2000, 1.0, 256),
    "gobelets": ("brass_goblets", None, 1100, 0.8, 256),
    "pomme": ("food_apple_01", None, 160, 1.0, 128),
    "poires": ("food_pears_asian_01", None, 700, 1.0, 128),
    "citron": ("lemon", None, 140, 1.0, 128),
    "croissant": ("croissant", None, 260, 1.2, 128),
    "poelon": ("brass_pan_01", None, 500, 1.0, 256),
    "faitout": ("brass_pot_02", None, 700, 1.1, 256),
    "planche_pain": ("wooden_cutting_board", None, 300, 1.0, 256),
    "corbeille": ("wicker_basket_01", None, 1700, 1.3, 512),
    # light
    "bougies": ("brass_candleholders", None, 2600, 0.6, 256),
    "bougeoir": ("wooden_candlestick", None, 700, 1.2, 256),
    "lustre": ("lantern_chandelier_01", None, 2400, 1.25, 256),
    "lampe_huile": ("vintage_oil_lamp", None, 1600, 0.6, 256),
    # garden, tools
    "bac_a": ("planter_box_01", None, 900, 1.0, 256),
    "bac_b": ("planter_box_03", None, 1300, 1.0, 512),
    "pot_terre": ("planter_pot_clay", None, 420, 1.3, 256),
    "plante_a": ("potted_plant_01", None, 5200, 1.0, 512),
    "plante_b": ("potted_plant_02", None, 4200, 1.0, 512),
    "arrosoir": ("watering_can_metal_01", None, 1000, 1.1, 256),
    "balai": ("wooden_broom", None, 1000, 0.95, 256),
    "beche": ("rusted_spade_01", None, 700, 1.0, 256),
    "bouee": ("lifebuoy", None, 900, 0.9, 256),
    "scie": ("handsaw_wood", None, 400, 1.0, 256),
    "rabot": ("hand_plane_no4", None, 700, 1.0, 256),
    "maillet": ("wooden_hammer_01", None, 300, 1.2, 256),
    "ukulele": ("Ukulele_01", None, 1100, 1.15, 256),
    "chat": ("concrete_cat_statue", None, 1200, 1.25, 256),
    "baquet": ("wooden_bucket_02", None, 1100, 1.0, 256),
}

if __name__ == "__main__":
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        props.mesh_props(Path(args[0]), args[1:] or list(props.PROPS))
    elif sys.argv[1:2] == ["textures"]:
        props.textures(sys.argv[2:] or list(props.PROPS))
