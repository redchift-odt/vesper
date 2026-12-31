extends Node
## Sound and music of Les Friches. API (CONTRAT.md): setup, play, music, update, set_volume.
##
## The files of sfx/ are made by outputs/Blender/friches/sounds.py and read without the editor
## import: `name-1.ogg`, `name-2.ogg`... are random variants, `name.tag-1.ogg` the version of one
## species, one hero or one place. Backgrounds and music load on another thread.
## Buses, removed when the mode is left: World (reverb, water filter), Ambience (water filter),
## Outside (roof and mist, into Ambience), Music (ducked by roars), Ui -> Friches (limiter).
##
## What is heard follows the atlas (share of each region, sea and streams around), the light (hour,
## rain, wind, mist), the roof overhead and the hunt. Every reader falls back when a part is missing.

const DIR := "res://friches/sfx/"
const EAR_REACH := 2.8        # closer than this the hunter is the source: plain stereo, no panning
const FLAT_VOICES := 14
const SPACE_VOICES := 28
const SILENT := -60.0
const WORLD_DB := -3.0        # room left for a roar, a shot and the drums at the same time

## name: [dB, reach in metres (full level up to there), voices, shortest gap in seconds, pitch spread]
const MIX := {
	"step_grass": [0.0, 5.0, 3, 0.08, 0.06], "step_stone": [0.0, 5.0, 3, 0.08, 0.05], "step_water": [0.0, 7.0, 3, 0.10, 0.06],
	"jump": [0.0, 5.0, 2, 0.08, 0.05], "land": [0.0, 6.0, 2, 0.08, 0.05], "dash": [0.0, 6.0, 2, 0.08, 0.05],
	"slide": [-1.0, 6.0, 1, 0.25, 0.04], "climb": [2.0, 5.0, 3, 0.10, 0.07], "glide": [0.0, 6.0, 1, 0.3, 0.04],
	"grapple_fire": [0.0, 8.0, 2, 0.1, 0.03], "grapple_hit": [2.0, 18.0, 2, 0.1, 0.04],
	"reload": [0.0, 4.0, 1, 0.3, 0.015], "dry_fire": [0.0, 4.0, 1, 0.08, 0.04], "potion": [0.0, 4.0, 1, 0.3, 0.02],
	"melee": [0.0, 8.0, 2, 0.05, 0.05], "parry": [0.0, 14.0, 2, 0.08, 0.03], "hurt": [0.0, 6.0, 2, 0.12, 0.04], "faint": [0.0, 8.0, 1, 1.0, 0.0],
	"ability_a": [0.0, 14.0, 2, 0.1, 0.02], "ability_e": [0.0, 14.0, 2, 0.1, 0.02], "ultimate": [0.0, 24.0, 1, 0.5, 0.0], "ultimate_ready": [0.0, 8.0, 1, 1.0, 0.0],
	"shot_shotgun": [0.0, 24.0, 3, 0.05, 0.03], "shot_carbine": [0.0, 20.0, 6, 0.03, 0.03], "shot_rifle": [0.0, 30.0, 3, 0.05, 0.02],
	"shot_bow": [0.0, 12.0, 3, 0.05, 0.04], "shot_cannon": [0.0, 24.0, 3, 0.05, 0.03], "shot_frost": [0.0, 18.0, 4, 0.05, 0.03], "shot_revolver": [0.0, 24.0, 4, 0.05, 0.03],
	"hit_flesh": [0.0, 26.0, 4, 0.035, 0.07], "hit_weak": [0.0, 32.0, 3, 0.035, 0.05], "hit_hard": [-1.0, 26.0, 4, 0.035, 0.07], "explosion": [0.0, 26.0, 4, 0.05, 0.06],
	"beast_step": [0.0, 11.0, 5, 0.06, 0.06], "beast_roar": [0.0, 34.0, 2, 0.4, 0.03], "beast_bite": [0.0, 12.0, 2, 0.1, 0.05], "beast_swipe": [0.0, 12.0, 3, 0.08, 0.06],
	"beast_charge": [0.0, 16.0, 1, 0.5, 0.04], "beast_slam": [0.0, 22.0, 3, 0.08, 0.05], "shockwave": [0.0, 20.0, 2, 0.1, 0.05], "roots": [0.0, 13.0, 4, 0.06, 0.07],
	"pollen": [0.0, 13.0, 2, 0.15, 0.05], "crystal_shot": [0.0, 13.0, 4, 0.04, 0.06], "crystal_shatter": [0.0, 14.0, 3, 0.05, 0.06], "part_break": [0.0, 32.0, 2, 0.1, 0.03],
	"tail_sever": [0.0, 32.0, 1, 0.3, 0.02], "beast_flinch": [0.0, 24.0, 2, 0.2, 0.04], "beast_topple": [0.0, 26.0, 2, 0.3, 0.04], "beast_die": [0.0, 34.0, 1, 1.0, 0.02],
	"beast_snore": [0.0, 9.0, 2, 0.5, 0.05], "splash": [0.0, 16.0, 3, 0.08, 0.07], "wing_flap": [0.0, 18.0, 3, 0.08, 0.06], "dive_screech": [0.0, 34.0, 1, 0.4, 0.03],
	"burrow": [0.0, 16.0, 2, 0.3, 0.05], "erupt": [0.0, 24.0, 2, 0.15, 0.05], "critter_chirp": [0.0, 9.0, 4, 0.06, 0.09], "critter_die": [0.0, 11.0, 3, 0.08, 0.08],
	"ui_move": [0.0, 1.0, 2, 0.03, 0.03], "ui_select": [0.0, 1.0, 2, 0.05, 0.0], "ui_back": [0.0, 1.0, 2, 0.05, 0.02], "notify": [0.0, 1.0, 1, 0.3, 0.0],
	"quest_start": [0.0, 1.0, 1, 1.0, 0.0], "quest_clear": [0.0, 1.0, 1, 1.0, 0.0], "quest_fail": [0.0, 1.0, 1, 1.0, 0.0],
	"wind_note": [0.0, 1.0, 6, 0.0, 0.0], "echo_wake": [0.0, 14.0, 2, 1.0, 0.0], "echo_valse": [0.0, 16.0, 1, 1.0, 0.0], "relic": [0.0, 1.0, 1, 0.5, 0.0], "vista": [0.0, 1.0, 1, 1.0, 0.0], "rest": [0.0, 1.0, 1, 1.0, 0.0],
	"carve": [0.0, 6.0, 2, 0.1, 0.05], "gather": [1.0, 6.0, 2, 0.1, 0.02], "forge": [0.0, 10.0, 1, 0.2, 0.0], "chest": [0.0, 6.0, 1, 0.3, 0.02],
	"talk": [0.0, 5.0, 2, 0.15, 0.012], "thunder": [0.0, 60.0, 2, 0.3, 0.05], "evening_chime": [0.0, 95.0, 4, 0.5, 0.0], "grande_cloche": [0.0, 90.0, 2, 1.0, 0.0], "bell_hum": [0.0, 14.0, 2, 0.4, 0.0], "cloche_loin": [0.0, 60.0, 8, 0.4, 0.0],
	"fauna_deer": [0.0, 22.0, 2, 0.4, 0.05], "fauna_heron": [0.0, 18.0, 2, 0.4, 0.05], "fauna_sheep": [0.0, 16.0, 3, 0.25, 0.08], "fauna_gull": [0.0, 20.0, 3, 0.2, 0.06],
	"fauna_fox": [0.0, 18.0, 2, 0.4, 0.05], "fauna_boar": [0.0, 14.0, 3, 0.2, 0.08], "fauna_flock": [0.0, 20.0, 2, 0.5, 0.06],
	"bird_gull": [0.0, 26.0, 3, 0.2, 0.05], "bird_lark": [0.0, 26.0, 2, 0.5, 0.04], "bird_buzzard": [0.0, 34.0, 1, 1.0, 0.04], "bird_curlew": [0.0, 34.0, 2, 0.5, 0.04],
	"bird_crow": [0.0, 24.0, 3, 0.2, 0.05], "owl_wild": [0.0, 32.0, 2, 0.5, 0.05], "bird_nightjar": [0.0, 30.0, 2, 1.0, 0.03], "bird_nightingale": [0.0, 18.0, 2, 0.5, 0.03],
	"hull": [0.0, 30.0, 2, 1.0, 0.06], "buoy": [0.0, 40.0, 1, 2.0, 0.02], "chimney": [0.0, 30.0, 1, 2.0, 0.05], "steam": [0.0, 20.0, 2, 1.0, 0.07], "pipe_knock": [0.0, 20.0, 2, 0.5, 0.06],
	"cast_whip": [0.0, 8.0, 1, 0.2, 0.04], "float_plop": [0.0, 12.0, 2, 0.1, 0.05], "reel_tick": [0.0, 4.0, 4, 0.02, 0.04], "reel_drag": [0.0, 5.0, 2, 0.5, 0.04],
	"line_sing": [0.0, 5.0, 3, 0.2, 0.01], "fish_flap": [0.0, 6.0, 2, 0.2, 0.05], "reel_in": [0.0, 4.0, 1, 0.3, 0.03], "hook_set": [0.0, 6.0, 1, 0.3, 0.03],
	"pump": [0.0, 5.0, 2, 0.08, 0.03], "pump_home": [0.0, 5.0, 2, 0.08, 0.03], "bolt": [0.0, 5.0, 2, 0.05, 0.03], "bolt_home": [0.0, 5.0, 2, 0.05, 0.03],
	"shell_in": [0.0, 5.0, 2, 0.1, 0.04], "mag_out": [0.0, 5.0, 1, 0.2, 0.03], "mag_in": [0.0, 5.0, 1, 0.2, 0.03], "drum": [0.0, 5.0, 2, 0.2, 0.03],
	"vial_out": [0.0, 5.0, 1, 0.2, 0.02], "vial_in": [0.0, 5.0, 1, 0.2, 0.02], "quiver": [0.0, 5.0, 1, 0.2, 0.04], "arrow_nock": [0.0, 4.0, 2, 0.1, 0.05],
	"bow_creak": [0.0, 4.0, 1, 0.25, 0.05], "crank": [0.0, 4.0, 1, 0.3, 0.02], "bellows": [0.0, 6.0, 2, 0.2, 0.04], "charm": [0.0, 3.0, 1, 0.5, 0.05], "inspect": [0.0, 4.0, 1, 0.5, 0.02],
	"trace_read": [0.0, 6.0, 1, 0.3, 0.04], "trace_note": [0.0, 10.0, 1, 0.3, 0.0], "pollen_rise": [0.0, 12.0, 1, 0.5, 0.0], "ember_crack": [0.0, 6.0, 2, 0.3, 0.07],
	"mailbox": [0.0, 7.0, 1, 0.3, 0.04], "letter": [0.0, 1.0, 1, 0.2, 0.04], "letter_in": [0.0, 1.0, 1, 0.2, 0.04], "shutter": [0.0, 1.0, 1, 0.2, 0.0],
	"page_turn": [0.0, 1.0, 2, 0.08, 0.04], "brush_wash": [0.0, 1.0, 1, 0.5, 0.03], "parcel_open": [0.0, 7.0, 1, 0.5, 0.03], "wisp_near": [0.0, 13.0, 2, 0.5, 0.0], "star_fall": [0.0, 60.0, 1, 1.0, 0.03],
	"owl_hoot": [0.0, 30.0, 1, 0.6, 0.015], "owl_trill": [0.0, 7.0, 1, 0.4, 0.03], "owl_screech": [0.0, 24.0, 1, 0.5, 0.03], "owl_wings": [0.0, 7.0, 1, 0.3, 0.05],
	"owl_land": [0.0, 7.0, 1, 0.3, 0.04], "owl_whistle": [0.0, 10.0, 1, 0.5, 0.0], "owl_seed": [0.0, 16.0, 1, 0.5, 0.0],
	"critter_crab": [0.0, 9.0, 4, 0.06, 0.08], "critter_spark": [0.0, 9.0, 4, 0.06, 0.08], "duel_clash": [0.0, 32.0, 2, 0.12, 0.05],
	"chapter": [0.0, 1.0, 1, 1.0, 0.0], "marrons": [0.0, 6.0, 1, 0.5, 0.04],
	"sheep_bell": [0.0, 24.0, 2, 0.5, 0.03], "owl_murmur": [0.0, 12.0, 2, 1.0, 0.05], "cicada": [0.0, 9.0, 2, 1.0, 0.05], "drip": [0.0, 7.0, 3, 0.1, 0.08],
}
const MIX_DEFAULT := [0.0, 12.0, 3, 0.04, 0.04]
const UI := ["ui_move", "ui_select", "ui_back", "notify", "quest_start", "quest_clear", "quest_fail", "relic", "vista", "rest", "ultimate_ready", "forge", "wind_note",
	"letter", "letter_in", "shutter", "page_turn", "brush_wash", "chapter"]
## Sounds given by the voice of the species, or by the hero being played.
const BEAST_VOICES := ["beast_roar", "beast_flinch", "beast_die"]
const HERO_SOUNDS := ["ability_a", "ability_e", "ultimate", "reload", "inspect"]
const ARM_SOUNDS := ["mag_out", "mag_in", "bolt", "bolt_home"]     # only the arms that have such a piece
const REAL_FIRST := 45.0                      # seconds during which the background leaves its voice to an animal that is there
const CRITTER_VOICES := {"beast_roar": "critter_chirp", "beast_flinch": "critter_chirp", "beast_die": "critter_die"}
## The music steps back: [dB, seconds held].
const DUCK := {
	"beast_roar": [12.0, 1.7], "beast_die": [10.0, 2.2], "dive_screech": [9.0, 1.2], "ultimate": [8.0, 1.2], "explosion": [5.0, 0.5], "beast_slam": [4.0, 0.4], "duel_clash": [4.0, 0.5],
	"erupt": [5.0, 0.6], "part_break": [5.0, 0.6], "tail_sever": [7.0, 0.9], "beast_topple": [5.0, 0.9], "faint": [14.0, 3.0],
	"quest_start": [9.0, 2.6], "quest_clear": [9.0, 3.0], "quest_fail": [10.0, 3.2], "vista": [10.0, 5.0], "relic": [8.0, 3.0], "chapter": [9.0, 3.4], "rest": [8.0, 3.0],
	"thunder": [3.0, 1.6], "grande_cloche": [40.0, 16.0],
}
## Pieces of music: dB. A piece is played once, then the land is left to itself; only the hunt loops.
const PIECES := {
	"mus_village": -4.5, "mus_camp": -4.5, "mus_explore": -4.0, "mus_night": -3.5, "mus_forest": -4.0, "mus_coast": -4.0, "mus_rust": -4.0,
	"mus_combat": -5.5, "mus_victory": -1.5,
}
const HUNT := ["mus_combat", "mus_rage"]      # played together; the second one only when the beast is furious
const PAUSE := {"camp": [38.0, 85.0], "explore": [65.0, 165.0]}      # seconds of silence between two pieces
const LINGER := 4.0           # calm must last this long before the hunt music lets go

## Backgrounds: [dB, on the Outside bus].
const BEDS := {
	"amb_wind": [0.0, true], "amb_ruin": [-2.0, true], "amb_insects": [-3.0, true], "amb_water": [1.0, true], "amb_under": [2.0, false], "loop_air": [-5.0, false],
	"amb_forest": [0.0, true], "amb_marsh": [0.5, true], "amb_surf_near": [-1.0, true], "amb_surf_far": [-1.0, true], "amb_moor": [-0.5, true], "amb_rust": [0.0, true],
	"amb_canal": [-1.5, true], "amb_life": [2.0, true], "amb_night": [-3.0, true], "amb_dawn": [-1.5, true], "amb_cicadas": [-5.0, true], "amb_evening": [-3.0, true],
	"amb_rain_light": [1.5, true], "amb_rain_heavy": [1.0, true], "amb_rain_roof": [0.0, false], "amb_rain_tin": [-1.5, false], "amb_drips": [1.0, true],
	"amb_cloche": [1.0, false],
}
## Loops that have a place in the world: [dB, full level up to (metres), silent beyond].
const POSTS := {"amb_fire": [0.0, 5.0, 48.0], "amb_wheel": [0.0, 7.0, 85.0], "amb_blades": [2.0, 20.0, 190.0], "amb_fall": [2.0, 24.0, 240.0]}
const FIRES := {"quai": Vector2(2.6, -5.2), "bergerie": Vector2(-14.6, 11.4), "triage": Vector2(-3.6, 14.6)}       # evening fires of the outposts
const POST_VOICES := 4
const LANDS := ["town", "forest", "marsh", "coast", "highland", "rust", "village", "meadow"]

## Animals of the day and of the night, per land: name -> weight.
const DAY_LIFE := {
	"town": {"bird_blackbird": 1.0, "bird_warbler": 0.7, "bird_tit": 0.8, "bird_dove": 0.8, "bird_robin": 0.5, "bird_song": 0.7, "bird_flutter": 0.45, "bird_crow": 0.4, "bird_drum": 0.2},
	"forest": {"bird_blackbird": 0.8, "bird_warbler": 1.0, "bird_robin": 1.0, "bird_tit": 0.6, "bird_song": 0.5, "bird_drum": 0.8, "bird_dove": 0.6, "bird_flutter": 0.5, "bird_crow": 0.2, "bird_buzzard": 0.1},
	"marsh": {"bird_reed": 1.5, "fauna_heron": 0.3, "frog": 0.8, "frog_tree": 0.8, "fish": 0.8, "bird_song": 0.5, "bird_curlew": 0.15, "bird_flutter": 0.3},
	"coast": {"bird_gull": 1.6, "fauna_gull": 0.6, "bird_curlew": 0.35, "bird_crow": 0.2, "bird_song": 0.2},
	"highland": {"bird_lark": 1.4, "bird_buzzard": 0.5, "bird_curlew": 0.5, "bird_crow": 0.4, "bird_song": 0.15},
	"rust": {"bird_crow": 0.9, "bird_robin": 0.5, "bird_song": 0.35, "bird_dove": 0.35, "bird_flutter": 0.3},
	"village": {"bird_song": 1.1, "bird_dove": 1.0, "bird_tit": 0.8, "bird_blackbird": 0.8, "bird_robin": 0.5, "bird_flutter": 0.4},
	"meadow": {"bird_lark": 0.8, "bird_warbler": 0.9, "bird_song": 0.9, "bird_blackbird": 0.6, "bird_tit": 0.6, "bird_dove": 0.4, "bird_buzzard": 0.2, "bird_crow": 0.25, "bird_flutter": 0.4},
}
const NIGHT_LIFE := {
	"town": {"owl_wild": 1.0, "bird_nightingale": 0.3, "frog": 0.2}, "forest": {"owl_wild": 1.3, "bird_nightingale": 0.6, "bird_nightjar": 0.3, "fauna_fox": 0.12, "fauna_deer": 0.1},
	"marsh": {"frog": 1.3, "frog_tree": 1.2, "bird_nightingale": 0.5, "owl_wild": 0.3, "bird_curlew": 0.15}, "coast": {"bird_curlew": 0.5, "owl_wild": 0.3, "bird_nightjar": 0.3},
	"highland": {"bird_nightjar": 1.0, "owl_wild": 0.5, "bird_curlew": 0.3, "fauna_fox": 0.12}, "rust": {"owl_wild": 0.8, "bird_nightjar": 0.3, "fauna_fox": 0.15},
	"village": {"owl_wild": 0.5, "bird_nightingale": 0.7, "frog": 0.3}, "meadow": {"bird_nightingale": 0.9, "bird_nightjar": 0.6, "owl_wild": 0.7, "fauna_fox": 0.12},
}
## What places do by themselves. The wind drives the names of WINDY.
const THINGS := {
	"town": {"far_metal": 0.55, "far_stone": 0.45}, "forest": {"trunk_creak": 1.0, "undergrowth": 0.8}, "marsh": {"glass_chime": 1.0, "drip": 1.0},
	"coast": {"halyard": 1.0, "hull": 1.0, "buoy": 0.45}, "highland": {"sheep_bell": 1.0, "vane": 0.35, "far_stone": 0.25},
	"rust": {"steam": 0.8, "pipe_knock": 1.0, "chimney": 0.6, "chain": 0.6, "far_metal": 0.7}, "village": {"owl_murmur": 1.0, "dishes": 0.8, "tool_tap": 0.8, "vane": 0.2},
	"meadow": {"undergrowth": 0.45, "vane": 0.12},
}
const WINDY := ["glass_chime", "halyard", "vane", "chimney", "trunk_creak"]
## A few places have a sound of their own, whatever the land around them: place -> {name: weight}.
const OWN_THINGS := {
	"roue": {"vane": 1.2, "chain": 0.8, "far_metal": 0.5}, "relais": {"vane": 1.2}, "halte": {"vane": 0.6, "far_metal": 0.4}, "bains": {"steam": 0.7, "drip": 0.8}, "bassins": {"drip": 1.2, "glass_chime": 0.3},
	"cargo": {"hull": 1.6, "chain": 0.6, "halyard": 0.6}, "greve": {"hull": 0.8}, "phare": {"buoy": 1.0, "vane": 0.5}, "gazometre": {"far_metal": 1.0}, "tunnels": {"drip": 1.2, "glass_chime": 0.6},
	"beffroi": {"vane": 0.8, "far_metal": 0.5}, "chapelle": {"far_stone": 0.4, "vane": 0.4}, "terminus": {"vane": 0.5}, "roulottes": {"vane": 0.4}, "ecole": {"far_stone": 0.3}, "cloche": {"bell_hum": 0.5, "drip": 0.6},
}
const INDOORS := ["drip", "bell_hum"]          # heard under the roof as well as outside
## Where a voice of the wild may be: [nearest, farthest, lowest, highest above the ground].
const WHERE := {
	"bird_gull": [28.0, 75.0, 14.0, 34.0], "fauna_gull": [20.0, 50.0, 6.0, 18.0], "bird_lark": [28.0, 65.0, 22.0, 42.0], "bird_buzzard": [50.0, 110.0, 30.0, 60.0], "bird_crow": [40.0, 90.0, 16.0, 34.0],
	"bird_curlew": [45.0, 95.0, 1.0, 8.0], "owl_wild": [38.0, 95.0, 5.0, 14.0], "bird_nightjar": [40.0, 90.0, 0.5, 3.0], "bird_nightingale": [16.0, 45.0, 1.5, 5.0], "fauna_heron": [25.0, 60.0, 1.0, 6.0],
	"fauna_fox": [45.0, 90.0, 0.5, 1.0], "fauna_deer": [40.0, 80.0, 1.0, 1.5], "bird_reed": [9.0, 30.0, 0.5, 1.6], "bird_robin": [10.0, 30.0, 2.0, 8.0],
	"far_metal": [38.0, 85.0, 2.0, 24.0], "far_stone": [38.0, 85.0, 2.0, 24.0], "trunk_creak": [12.0, 36.0, 3.0, 12.0], "undergrowth": [7.0, 20.0, 0.1, 0.3], "glass_chime": [10.0, 34.0, 3.0, 9.0], "drip": [4.0, 16.0, 0.0, 1.0],
	"halyard": [14.0, 45.0, 6.0, 14.0], "hull": [35.0, 80.0, 1.0, 8.0], "buoy": [70.0, 120.0, 0.0, 1.0], "sheep_bell": [25.0, 70.0, 0.5, 1.0], "vane": [14.0, 40.0, 6.0, 12.0],
	"steam": [16.0, 50.0, 2.0, 10.0], "pipe_knock": [14.0, 45.0, 1.0, 9.0], "chimney": [35.0, 80.0, 18.0, 34.0], "chain": [16.0, 45.0, 6.0, 16.0], "owl_murmur": [12.0, 32.0, 1.0, 4.0], "dishes": [10.0, 28.0, 1.0, 4.0], "tool_tap": [16.0, 42.0, 1.0, 3.0],
	"cicada": [5.0, 13.0, 2.0, 6.0], "bell_hum": [5.0, 12.0, 3.0, 9.0],
}
const WET_VOICES := ["frog", "fish", "frog_tree"]
const ECHOES := ["bird_blackbird", "bird_warbler", "bird_tit", "bird_dove", "bird_crow", "bird_robin", "bird_song", "bird_gull", "bird_reed", "frog", "frog_tree", "owl_wild", "bird_nightingale", "bird_nightjar", "sheep_bell"]
## Bells that hang somewhere in the country and answer the one of the Refuge.
const LOST_BELLS := ["chapelle", "beffroi", "ecole", "phare", "theatre"]
const VESPERS := 18.0
## The seven bells of the ceremony (vespers.gd), in its order: rung in turn they play the theme of the game.
const QUARTERS := {
	"refuge": Vector2(30, 420), "serres": Vector2(-560, 560), "port": Vector2(852, 392), "berceau": Vector2(-820, 80),
	"fonderies": Vector2(620, -420), "beffroi": Vector2(-40, -640), "place": Vector2(0, 0),
}
const SKY_RAYS := [Vector3(0, 1, 0), Vector3(0.62, 0.78, 0), Vector3(-0.62, 0.78, 0), Vector3(0, 0.78, 0.62), Vector3(0, 0.78, -0.62)]
const SEA_STEPS := [8.0, 18.0, 32.0, 50.0, 75.0, 110.0, 160.0, 240.0, 340.0, 460.0]

var game = null
var library := {}             # name -> {tag -> [streams]}
var volume := 1.0
var ear := Vector3.ZERO
var rng := RandomNumberGenerator.new()

var voices: Array = []        # {player, name, born, rank, flat, drift}
var last_played := {}         # name -> seconds
var last_variant := {}        # name.tag -> index
var clock := 0.0
var unattended := 0           # frames since the game last called update()

var mood := ""                # what the game asked for
var playing := ""             # the mood being served
var piece := ""               # the piece being heard, "" in the silences
var last_piece := ""
var hush := 1.5               # seconds of silence left
var linger := 0.0
var decks := {}               # piece -> {player, level, up, down}
var rage := 0.0
var duck_db := 0.0
var duck_goal := 0.0
var duck_hold := 0.0

var loader: Thread
var beds := {}                # name -> {player, level, goal}
var fire: AudioStreamPlayer3D
var posts: Array = []         # {name, at: Vector3, node}: loops that belong somewhere
var post_players: Array = []  # {player, post}
var known_sites := {}

# What the ear knows of the place, refreshed a few times a second.
var land := {"town": 1.0, "forest": 0.0, "marsh": 0.0, "coast": 0.0, "highland": 0.0, "rust": 0.0, "village": 0.0, "meadow": 0.0}
var here := ""                # key of the named place around the hunter
var hour := 12.0
var night := 0.0
var rain := 0.0
var wind := 0.35
var mist := 0.0
var damp := 0.0               # what drips after the rain
var gust := 0.35              # the wind of this very moment
var heat := 0.0               # cicadas come in waves
var cover := 0.0              # 1 under a roof
var sky := [0.0, 0.0, 0.0, 0.0, 0.0]
var sea := PackedFloat32Array()        # metres to the sea and to fresh water, in eight directions
var stream := PackedFloat32Array()
var turn := 0
var tick := 0.0
var slow_tick := 0.0
var breeze := FastNoiseLite.new()

var calm := 1.0               # wildlife falls silent around a hunt
var wet := 0.0                # 1 with the head under water
var enclosure := 0.0
var next_bird := 3.0
var next_thing := 9.0
var next_small := 8.0
var answers: Array = []       # [seconds left, name, position, tag, dB]
var answered := 0             # bells of the ceremony already heard
var bells := 0.0              # seconds during which the bells have the evening to themselves

var water_filters: Array = []
var outside_filter: AudioEffectLowPassFilter
var reverb: AudioEffectReverb


func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS


func _ready() -> void:
	rng.randomize()
	breeze.seed = rng.randi()
	breeze.frequency = 1.0
	sea.resize(8)
	sea.fill(9999.0)
	stream.resize(8)
	stream.fill(9999.0)
	build_buses()
	load_library()
	build_players()


func _exit_tree() -> void:
	if loader:
		loader.wait_to_finish()
		loader = null
	for v in voices:
		v.player.stop()
	for bus in ["FrichesUi", "FrichesMusic", "FrichesOutside", "FrichesAmbience", "FrichesWorld", "Friches"]:
		var i := AudioServer.get_bus_index(bus)
		if i > 0:
			AudioServer.remove_bus(i)


## Reads the game's nodes when they exist; call once after add_child.
func setup(p_game) -> void:
	game = p_game
	var w = world()
	for list in ["porte_points", "camp_points"]:       # the Porte first: the Refuge brings its own (find_posts)
		if w and list in w and w[list].get("fire") is Vector3:
			fire.position = w[list].fire + Vector3(0, 0.4, 0)
			fire.set_meta("lit", true)
			break


# ---------------------------------------------------------------- buses and files

func add_bus(bus: String, send: String) -> int:
	var i := AudioServer.get_bus_index(bus)
	if i < 0:
		i = AudioServer.bus_count
		AudioServer.add_bus(i)
		AudioServer.set_bus_name(i, bus)
	while AudioServer.get_bus_effect_count(i) > 0:
		AudioServer.remove_bus_effect(i, 0)
	AudioServer.set_bus_send(i, send)
	return i


func build_buses() -> void:
	var all := add_bus("Friches", "Master")
	var guard := AudioEffectHardLimiter.new()
	guard.ceiling_db = -0.8
	guard.release = 0.12
	AudioServer.add_bus_effect(all, guard)
	for bus in ["FrichesWorld", "FrichesAmbience", "FrichesMusic", "FrichesUi", "FrichesOutside"]:
		var i := add_bus(bus, "Friches" if bus != "FrichesOutside" else "FrichesAmbience")
		if bus == "FrichesUi":
			continue
		var f := AudioEffectLowPassFilter.new()
		f.cutoff_hz = 20000
		f.resonance = 0.35
		f.db = AudioEffectFilter.FILTER_12DB if bus != "FrichesOutside" else AudioEffectFilter.FILTER_6DB
		AudioServer.add_bus_effect(i, f)
		AudioServer.set_bus_effect_enabled(i, 0, false)
		if bus == "FrichesOutside":
			outside_filter = f
		else:
			water_filters.append(f)
	reverb = AudioEffectReverb.new()
	reverb.room_size = 0.45
	reverb.damping = 0.62
	reverb.predelay_msec = 34.0
	reverb.predelay_feedback = 0.18
	reverb.hipass = 0.12
	reverb.spread = 0.9
	reverb.dry = 1.0
	reverb.wet = 0.04
	AudioServer.add_bus_effect(AudioServer.get_bus_index("FrichesWorld"), reverb)
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("FrichesWorld"), WORLD_DB)
	set_volume(volume)


## Short sounds at once, the long ones (backgrounds, music) on another thread.
func load_library() -> void:
	library.clear()
	var dir := DirAccess.open(DIR)
	if dir == null:
		push_warning("Friches: no sound folder, run outputs/Blender/friches/sounds.py")
		return
	var files := dir.get_files()
	files.sort()
	var long: PackedStringArray = []
	for file in files:
		if file.get_extension() != "ogg":
			continue
		if file.begins_with("amb_") or file.begins_with("mus_") or file.begins_with("loop_"):
			long.append(file)
			continue
		file_in(file, AudioStreamOggVorbis.load_from_file(DIR + file))
	loader = Thread.new()
	loader.start(read_long.bind(long), Thread.PRIORITY_LOW)


static func read_long(files: PackedStringArray) -> Dictionary:
	var out := {}
	for file in files:
		out[file] = AudioStreamOggVorbis.load_from_file(DIR + file)
	return out


func file_in(file: String, stream_: AudioStream) -> void:
	if stream_ == null:
		return
	var stem := file.get_basename()
	stem = stem.substr(0, stem.rfind("-"))
	var parts := stem.split(".")
	if stem.begins_with("amb_") or stem.begins_with("loop_") or stem in HUNT:
		stream_.loop = true                  # the file is exactly one turn
	if not library.has(parts[0]):
		library[parts[0]] = {}
	var tag: String = parts[1] if parts.size() > 1 else ""
	if not library[parts[0]].has(tag):
		library[parts[0]][tag] = []
	library[parts[0]][tag].append(stream_)


func has(sound: String) -> bool:
	return library.has(sound)


## Takes over what the thread has read. Waits for it when `wait` is set (checks).
func finish_loading(wait := true) -> void:
	if loader == null or (not wait and loader.is_alive()):
		return
	var read: Dictionary = loader.wait_to_finish()
	loader = null
	for file in read:
		file_in(file, read[file])
	build_long_players()
	if playing in ["combat", "victory"]:     # asked for before it was there
		cue(playing)


func build_players() -> void:
	for i in FLAT_VOICES + SPACE_VOICES:
		var flat := i < FLAT_VOICES
		var p = AudioStreamPlayer.new() if flat else AudioStreamPlayer3D.new()
		p.bus = &"FrichesWorld"
		if not flat:
			p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
			p.attenuation_filter_cutoff_hz = 4200.0
			p.attenuation_filter_db = -20.0
			p.panning_strength = 0.85
			p.max_db = 3.0
		add_child(p)
		voices.append({"player": p, "name": "", "born": 0.0, "rank": 0.0, "flat": flat, "drift": Vector3.ZERO})
	fire = placed_player("amb_fire")
	for i in POST_VOICES:
		post_players.append({"player": placed_player("amb_fire"), "post": {}})


func placed_player(key: String) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.bus = &"FrichesAmbience"
	p.unit_size = POSTS[key][1]
	p.max_distance = POSTS[key][2]
	p.volume_db = POSTS[key][0]
	p.max_db = 0.0
	add_child(p)
	return p


func build_long_players() -> void:
	for key in PIECES:
		if not library.has(key):
			continue
		var p := AudioStreamPlayer.new()
		p.bus = &"FrichesMusic"
		p.volume_db = SILENT
		if key == HUNT[0] and library.has(HUNT[1]):
			var sync := AudioStreamSynchronized.new()
			sync.stream_count = 2
			for i in 2:
				sync.set_sync_stream(i, library[HUNT[i]][""][0])
				sync.set_sync_stream_volume(i, 0.0 if i == 0 else SILENT)
			p.stream = sync
		else:
			p.stream = library[key][""][0]
		add_child(p)
		decks[key] = {"player": p, "level": 0.0, "up": 1.0, "down": 4.0}
	for key in BEDS:
		if not library.has(key):
			continue
		var p := AudioStreamPlayer.new()
		p.bus = &"FrichesOutside" if BEDS[key][1] else &"FrichesAmbience"
		p.stream = library[key][""][0]
		p.volume_db = SILENT
		add_child(p)
		beds[key] = {"player": p, "level": 0.0, "goal": 0.0}
	if library.has("amb_fire"):
		fire.stream = library["amb_fire"][""][0]


# ---------------------------------------------------------------- one-shots

## Plays a sound of the contract; placed in the world when a position is given. Unknown names are ignored.
func play(sound: String, at := Vector3.INF, volume_db := 0.0, pitch := 1.0) -> void:
	if not library.has(sound):
		return
	if sound in UI or not at.is_finite():
		at = Vector3.INF
	var tag := ""
	var bus := &"FrichesUi" if sound in UI else &"FrichesWorld"
	if sound in BEAST_VOICES or sound == "beast_topple":
		var species := species_near(at)
		if species.get("small", false):
			sound = CRITTER_VOICES.get(sound, sound)
			if sound == "critter_chirp" and library.has(species.get("voice", "")):
				sound = species.voice
		else:
			tag = String(species.get("key", ""))
	elif sound in HERO_SOUNDS or sound in ARM_SOUNDS:
		tag = hero_key()
	elif sound == "thunder":                     # a loud one struck close by
		tag = "near" if volume_db > -5.0 else "far"
		bus = &"FrichesOutside"
	elif sound == "talk" and pitch == 1.0:
		pitch = voice_of(at)
	elif sound == "evening_chime":
		vespers(at)
		return
	elif sound == "grande_cloche":
		hold_evening(40.0)
		answered = 0
		if not (game and "bells" in game and game.bells):       # nobody conducts the answers
			lost_bells(6.0, QUARTERS.size(), 2.8, 0.0)
	elif sound == "cloche_loin":
		if clock - float(last_played.get(sound, -100.0)) > 20.0:
			answered = 0
		tag = QUARTERS.keys()[answered % QUARTERS.size()]
		answered += 1
		hold_evening(14.0)
	start(sound, tag, at, volume_db, pitch, bus)
	if DUCK.has(sound):
		var near := 1.0 if at == Vector3.INF else 1.0 - smoothstep(35.0, 130.0, at.distance_to(ear))
		if near > 0.05:
			duck_goal = maxf(duck_goal, float(DUCK[sound][0]) * near)
			duck_hold = maxf(duck_hold, float(DUCK[sound][1]))


## Every inhabitant keeps the voice it was born with.
func voice_of(at: Vector3) -> float:
	var best := ""
	var near := 4.0
	var refuge = site("refuge")
	if refuge and "people" in refuge and refuge.people is Array and at.is_finite():
		for who in refuge.people:
			if who is Dictionary and who.get("at") is Vector3 and who.at.distance_to(at) < near:
				near = who.at.distance_to(at)
				best = String(who.get("key", ""))
	return 1.0 if best == "" else 0.84 + 0.40 * fposmod(hash(best) * 0.618034, 1.0)


func start(sound: String, tag: String, at: Vector3, volume_db: float, pitch: float, bus: StringName) -> Dictionary:
	var set_: Dictionary = library.get(sound, {})
	if set_.is_empty():
		return {}
	if not set_.has(tag):
		tag = "" if set_.has("") else String(set_.keys()[0])
	var mix: Array = MIX.get(sound, MIX_DEFAULT)
	if clock - float(last_played.get(sound, -10.0)) < float(mix[3]):
		return {}
	var flat := at == Vector3.INF or at.distance_to(ear) < EAR_REACH
	var reach := float(mix[1])
	if not flat and at.distance_to(ear) > reach * 9.0:
		return {}
	var voice := take_voice(sound, flat, int(mix[2]), reach + (100.0 if bus == &"FrichesUi" else 0.0))
	if voice.is_empty():
		return {}
	last_played[sound] = clock
	var p = voice.player
	p.stop()
	p.stream = pick(sound, tag, set_[tag])
	p.bus = bus
	p.volume_db = float(mix[0]) + volume_db + rng.randf_range(-0.8, 0.8)
	p.pitch_scale = clampf(pitch * (1.0 + rng.randf_range(-1.0, 1.0) * float(mix[4])), 0.3, 3.0)
	if sound in ["evening_chime", "cloche_loin", "grande_cloche"]:
		p.volume_db = float(mix[0]) + volume_db
	if not flat:
		p.unit_size = reach
		p.max_distance = reach * 9.0
		p.global_position = at
	voice.name = sound
	voice.born = clock
	voice.rank = reach
	voice.drift = Vector3.ZERO
	p.play()
	return voice


## Never the same variant twice in a row.
func pick(sound: String, tag: String, streams: Array) -> AudioStream:
	var key := sound + "." + tag
	var i := rng.randi_range(0, streams.size() - 1)
	if streams.size() > 1 and i == int(last_variant.get(key, -1)):
		i = (i + rng.randi_range(1, streams.size() - 1)) % streams.size()
	last_variant[key] = i
	return streams[i]


## A free voice, else the oldest one with the same name past its limit, else the least important.
func take_voice(sound: String, flat: bool, limit: int, rank: float) -> Dictionary:
	var free := {}
	var oldest := {}
	var weakest := {}
	var same := 0
	for v in voices:
		if not v.player.playing:
			if free.is_empty() and v.flat == flat:
				free = v
			continue
		if v.name == sound:
			same += 1
			if v.flat == flat and (oldest.is_empty() or v.born < oldest.born):
				oldest = v
		if v.flat == flat and v.rank <= rank and (weakest.is_empty() or v.rank < weakest.rank or (v.rank == weakest.rank and v.born < weakest.born)):
			weakest = v
	if same >= limit and not oldest.is_empty():
		return oldest
	return free if not free.is_empty() else weakest


func active(sound := "") -> int:
	var n := 0
	for v in voices:
		if v.player.playing and (sound == "" or v.name == sound):
			n += 1
	return n


## Species entry of the beast that makes a sound at this point; a large one wins over the pack at its feet.
func species_near(at: Vector3) -> Dictionary:
	if game == null or not "beasts" in game:
		return {}
	var best := {}
	var best_d := INF
	for b in game.beasts:
		if not is_instance_valid(b) or not "species" in b:
			continue
		var s = b.species
		if not s is Dictionary:
			s = game.species_data(int(s)) if game.has_method("species_data") else {}
		var d := 0.0
		if at != Vector3.INF and b is Node3D:
			d = b.global_position.distance_to(at) + (14.0 if s.get("small", false) else 0.0)
		if d < best_d:
			best_d = d
			best = s
	if best.is_empty():
		return {}
	var key := String(best.get("key", ""))
	if not library.beast_roar.has(key):          # keys follow the order of CONTRAT.md
		var id := int(best.get("id", -1))
		if id >= 0 and id < 5:
			key = ["broussard", "verrelame", "couronne", "vouivre", "mange_pierre"][id]
	return {"key": key, "small": best.get("small", false)}


func hero_key() -> String:
	var player = game.player if game and "player" in game else null
	if player == null or not is_instance_valid(player) or not "class_index" in player:
		return ""
	if game.has_method("class_data"):
		return String(game.class_data().get("key", ""))
	const KEYS := ["rook", "wisp", "vicar", "briar", "cinder", "rime"]
	return KEYS[clampi(int(player.class_index), 0, KEYS.size() - 1)]


# ---------------------------------------------------------------- music

## camp, explore, combat, victory; anything else fades to silence. The piece itself is chosen here,
## from the place and the hour, and real silences are left between two of them.
func music(p_mood: String) -> void:
	var wanted := p_mood if p_mood in ["camp", "explore", "combat", "victory"] else ""
	if wanted == mood:
		return
	mood = wanted
	if playing == "combat" and mood in ["camp", "explore"]:
		linger = LINGER                      # the beast may only have blinked
	else:
		cue(mood)


func cue(p_mood: String) -> void:
	var before := playing
	playing = p_mood
	linger = 0.0
	match p_mood:
		"combat":
			begin(HUNT[0], 0.35, 1.0)
		"victory":
			begin("mus_victory", 0.05, 1.2)
		"camp", "explore":
			if before == p_mood:
				return
			match before:
				"combat":                    # breath comes back before music does
					quiet(3.2)
					hush = rng.randf_range(24.0, 48.0)
				"victory":                   # its last chord is not cut
					hush = rng.randf_range(20.0, 40.0)
				"camp":
					quiet(9.0)
					hush = rng.randf_range(18.0, 45.0)
				"explore":
					quiet(5.0)
					hush = rng.randf_range(4.0, 9.0)
				_:
					hush = 1.5
		_:
			quiet(3.0)


## Starts a piece from its beginning while the previous one fades.
func begin(key: String, up: float, down: float) -> void:
	if not decks.has(key):
		return
	quiet(down)
	piece = key
	last_piece = key
	var deck: Dictionary = decks[key]
	deck.up = up
	deck.down = 4.0
	if not deck.player.playing or deck.level < 0.05:
		deck.level = 0.0
		deck.player.volume_db = SILENT
		deck.player.play(0.0)


func quiet(seconds: float) -> void:
	if decks.has(piece):
		decks[piece].down = seconds
	piece = ""


## The piece for this place at this hour.
func choose_piece() -> String:
	if game and "menu" in game and game.menu is String and game.menu == "title":
		return "mus_explore"
	var options := {}
	if playing == "camp":
		var dark := night > 0.5 or hour > 20.5 or hour < 5.5
		if land.village > 0.4 or here == "refuge":
			options = {"mus_village": 0.15 if dark else 1.0, "mus_camp": 1.0 if dark else 0.12}
		else:
			options = {"mus_camp": 1.0, "mus_night": 0.5 if dark else 0.0}
	else:
		options = {
			"mus_night": 2.2 * smoothstep(0.4, 0.8, night), "mus_forest": 0.10 + 1.2 * (land.forest + 0.9 * land.marsh), "mus_coast": 0.08 + 1.2 * (land.coast + 0.9 * land.highland),
			"mus_rust": 1.3 * land.rust, "mus_explore": 0.25 + land.town + 0.9 * land.meadow + 0.5 * land.village}
		var light_left := 1.0 - 0.75 * smoothstep(0.4, 0.8, night)
		for key in options:
			if key != "mus_night":
				options[key] = pow(float(options[key]) * light_left, 1.5)      # the strongest land speaks first
	for key in options.keys():
		if not decks.has(key) or options[key] <= 0.0:
			options.erase(key)
	if options.size() > 1:
		options.erase(last_piece)            # never the same one twice in a row
	return "" if options.is_empty() else weighted(options)


func update_music(delta: float) -> void:
	if playing == "combat" and mood in ["camp", "explore"]:
		linger -= delta
		if linger <= 0.0:
			cue(mood)
	bells = maxf(0.0, bells - delta)
	if ceremony():
		hold_evening(3.0)
	if piece != "" and not decks[piece].player.playing:      # it has ended by itself
		if decks[piece].level > 0.0 and playing in PAUSE:
			hush = maxf(hush, rng.randf_range(PAUSE[playing][0], PAUSE[playing][1]))
		decks[piece].level = 0.0
		piece = ""
	if piece == "" and playing in PAUSE and not decks.is_empty() and not get_tree().paused:
		if bells <= 0.0 and here != "cloche":                # the bells, and the great one, speak alone
			hush -= delta
		if hush <= 0.0:
			begin(choose_piece(), 1.2, 1.0)
	for key in decks:
		var deck: Dictionary = decks[key]
		if not deck.player.playing:
			continue
		var on: bool = key == piece
		deck.level = move_toward(deck.level, 1.0 if on else 0.0, delta / float(deck.up if on else deck.down))
		set_db(deck.player, float(PIECES[key]) + to_db(sin(deck.level * PI * 0.5)))
		if not on and deck.level <= 0.0:
			deck.player.stop()
	if decks.has(HUNT[0]) and decks[HUNT[0]].player.stream is AudioStreamSynchronized:
		var before := rage
		rage = move_toward(rage, 1.0 if enraged() else 0.0, delta / (0.8 if enraged() else 3.0))
		if rage != before:
			decks[HUNT[0]].player.stream.set_sync_stream_volume(1, to_db(sin(rage * PI * 0.5)))
	# Roars push the music down at once; it comes back slowly.
	duck_hold -= delta
	if duck_hold <= 0.0:
		duck_goal = 0.0
	duck_db = move_toward(duck_db, duck_goal, delta * (90.0 if duck_goal > duck_db else 7.0))
	var i := AudioServer.get_bus_index("FrichesMusic")
	if i >= 0:
		AudioServer.set_bus_volume_db(i, -duck_db - (2.5 if get_tree().paused else 0.0))
	i = AudioServer.get_bus_index("FrichesAmbience")
	if i >= 0:
		AudioServer.set_bus_volume_db(i, -minf(duck_db, 14.0) * 0.4 - (3.0 if get_tree().paused else 0.0))


func enraged() -> bool:
	if playing != "combat" or game == null or not "beasts" in game:
		return false
	for b in game.beasts:
		if is_instance_valid(b) and "enraged" in b and b.enraged and b.state != "dead":
			return true
	return false


## Every change of volume costs the engine a small allocation: the inaudible ones are skipped.
func set_db(player: AudioStreamPlayer, volume_db: float) -> void:
	if absf(player.volume_db - volume_db) > 0.06:
		player.volume_db = volume_db


func to_db(level: float) -> float:
	return maxf(SILENT, linear_to_db(maxf(level, 0.0001)))


# ---------------------------------------------------------------- the place, the hour, the sky

func world():
	return game.world if game and "world" in game else null


func atlas():
	var w = world()
	return w.atlas if w and "atlas" in w else null


func terrain():
	var w = world()
	return w.terrain if w and "terrain" in w else null


func site(key: String):
	var w = world()
	if w == null or not "sites" in w or w.sites == null or not w.sites.has_method("find"):
		return null
	return w.sites.find(key)


func ground(x: float, z: float) -> float:
	var t = terrain()
	return float(t.height(x, z)) if t else 0.0


## 1 inside a hunting ground, fading over thirty metres around it.
func zone_weight(key: String, p: Vector2) -> float:
	var w = world()
	if w and "ZONES" in w:
		for z in w.ZONES:
			if z.key == key:
				return 1.0 - smoothstep(float(z.radius) * 0.7, float(z.radius) + 30.0, p.distance_to(z.center))
	return 0.0


## Hour and weather, from world.light when it exists: a clear afternoon otherwise.
func read_sky() -> void:
	var w = world()
	var l = w.light if w and "light" in w else null
	if l == null:
		return
	var before := hour
	hour = float(l.hour) if "hour" in l else 14.0
	night = float(l.night) if "night" in l else 0.0
	rain = float(l.rain) if "rain" in l else 0.0
	wind = float(l.wind) if "wind" in l else 0.35
	damp = float(l.wet) if "wet" in l else 0.0
	mist = smoothstep(2.6, 4.2, float(l.thick)) * (1.0 - rain) if "thick" in l else 0.0
	heat = 1.0 - (float(l.cover) if "cover" in l else 0.0)
	if before < VESPERS and hour >= VESPERS and hour - before < 0.5 and bells <= 0.0 and not (game and "menu" in game and game.menu is String and game.menu == "title"):
		vespers()


## Which land, how far the sea and the streams, one direction at a time.
func read_land() -> void:
	var p := Vector2(ear.x, ear.z)
	var a = atlas()
	if a == null:
		return
	var total := 0.0
	for key in LANDS:
		land[key] = float(a.share(key, p.x, p.y))
		total += land[key]
	if total > 0.05:
		for key in LANDS:
			land[key] /= total
	var place: Dictionary = a.place_at(p) if a.has_method("place_at") else {}
	here = String(place.get("key", ""))
	turn = (turn + 1) % 8
	var way := Vector2.from_angle(turn * TAU / 8.0)
	var level: float = a.WATER if "WATER" in a else -1.6
	sea[turn] = 9999.0
	stream[turn] = 9999.0
	for d: float in SEA_STEPS:
		var q := p + way * d
		var h := float(a.height(q.x, q.y))
		if h < level - 0.3:
			if float(a.share("coast", q.x, q.y)) > 0.2 or h < level - 7.0:
				sea[turn] = d
				break
			stream[turn] = minf(stream[turn], d)


## One ray at a time towards the sky: what share of it is hidden, and by what.
func read_cover(delta: float) -> void:
	var goal := float(sky[0]) * 0.44 + (float(sky[1]) + float(sky[2]) + float(sky[3]) + float(sky[4])) * 0.14
	cover = move_toward(cover, clampf(goal * 1.15 - 0.08, 0.0, 1.0), delta * 1.6)


func look_up() -> void:
	if not is_inside_tree() or get_viewport() == null:
		return
	var space := get_viewport().find_world_3d()
	if space == null or space.direct_space_state == null:
		return
	var k := turn % 5
	var ray := PhysicsRayQueryParameters3D.create(ear, ear + SKY_RAYS[k] * 24.0, 1)
	sky[k] = 0.0 if space.direct_space_state.intersect_ray(ray).is_empty() else 1.0


## 1 between two hours of the day, with soft edges.
func between(from: float, till: float, edge: float) -> float:
	return smoothstep(from - edge, from + edge, hour) * (1.0 - smoothstep(till - edge, till + edge, hour))


# ---------------------------------------------------------------- backgrounds

## Level (0..1) of every background at a point, for the present hour and weather.
func bed_levels(at: Vector3) -> Dictionary:
	var w = world()
	var t = terrain()
	if w == null or t == null:
		return {}
	var p := Vector2(at.x, at.z)
	var up := smoothstep(4.0, 22.0, at.y - ground(p.x, p.y))
	var wild := float(t.wildness(p.x, p.y)) if t.has_method("wildness") else 0.7
	# The old town keeps its own map: basin, viaduct, court.
	var edge := float(t.CITY) if "CITY" in t else 128.0
	var city := 1.0 - smoothstep(edge - 12.0, edge + 18.0, maxf(absf(p.x), absf(p.y)))
	var town := maxf(city, land.town) if atlas() else city
	var shore := (1.0 - smoothstep(34.0, 76.0, p.distance_to(t.LAKE))) if "LAKE" in t else 0.0
	var camp := zone_weight("camp", p)
	var hollow := maxf(zone_weight("viaduct", p), zone_weight("court", p))
	enclosure = maxf(town * lerpf(0.4, 1.0, hollow) * (1.0 - 0.75 * shore) * (1.0 - 0.6 * camp) * (1.0 - 0.7 * up), cover * 0.85)
	var out := {}
	var free: float = 1.0 - town if atlas() else 0.0
	var open: float = land.coast + land.highland if free > 0.0 else 0.0
	var trees: float = clampf(1.0 - 0.5 * land.coast - 0.55 * land.highland - 0.45 * land.rust - 0.35 * land.marsh, 0.2, 1.0)
	var dry := 1.0 - clampf(rain * 1.6, 0.0, 1.0)
	var quiet_ := 0.3 + 0.7 * calm
	# Air.
	out["amb_wind"] = clampf((0.26 + 1.0 * gust) * trees + 0.38 * up + 0.10 * free - 0.12 * shore, 0.0, 1.0) * (1.0 - 0.45 * mist)
	out["amb_ruin"] = clampf((town * lerpf(0.22, 1.0, hollow) * (1.0 - 0.8 * camp) * (1.0 - 0.5 * shore) + 0.25 * up * town) * (0.8 + 0.5 * gust), 0.0, 1.0)
	out["amb_forest"] = pow(land.forest, 0.8) * (0.72 + 0.4 * gust) * (1.0 - 0.4 * up)
	out["amb_moor"] = clampf(land.highland * (0.42 + 0.7 * gust) + 0.55 * smoothstep(0.62, 1.0, gust) + 0.35 * up * open, 0.0, 1.0)
	out["amb_rust"] = pow(land.rust, 0.8) * (0.7 + 0.4 * gust)
	out["amb_marsh"] = pow(land.marsh, 0.8) * (1.0 - 0.6 * up)
	# Water.
	var to_sea := 9999.0
	var to_stream := 9999.0
	for i in 8:
		to_sea = minf(to_sea, sea[i])
		to_stream = minf(to_stream, stream[i])
	var surf := 1.0 - smoothstep(6.0, 95.0, to_sea)
	var brook := 1.0 - smoothstep(5.0, 40.0, to_stream)
	out["amb_surf_near"] = surf * (0.62 + 0.5 * gust) * (1.0 - 0.4 * up)
	out["amb_surf_far"] = (1.0 - smoothstep(120.0, 480.0, to_sea)) * (1.0 - 0.6 * surf) * (0.7 + 0.4 * gust)
	out["amb_water"] = maxf(shore, brook * maxf(land.marsh, 0.6 * land.town)) * (1.0 - 0.6 * up)
	out["amb_canal"] = brook * clampf(1.0 - land.marsh - shore, 0.0, 1.0) * (1.0 - 0.5 * up)
	# Small life. Everything hushes for the rain and for the hunt.
	var day := between(8.5, 19.0, 1.5)
	var meadow := clampf(0.4 + 0.6 * wild - 0.55 * land.coast - 0.5 * land.rust - 0.35 * land.highland, 0.1, 1.0)
	out["amb_insects"] = meadow * day * dry * (1.0 - 0.75 * up) * (1.0 - 0.35 * hollow) * quiet_ * (1.0 - 0.6 * mist)
	var wave := clampf(0.55 + 0.9 * breeze.get_noise_1d(clock * 0.021 + 400.0), 0.0, 1.0)       # they start and stop together
	out["amb_cicadas"] = wave * between(10.5, 18.3, 1.2) * heat * dry * quiet_ * clampf(land.meadow + 0.8 * land.coast + 0.7 * land.village + 0.6 * land.town + 0.45 * land.forest + 0.4 * land.marsh + 0.3 * land.rust + 0.15 * land.highland, 0.0, 1.0)
	out["amb_evening"] = between(18.6, 20.7, 0.7) * dry * quiet_ * clampf(land.forest + 0.8 * land.meadow + 0.7 * land.village + 0.6 * land.town + 0.6 * land.marsh + 0.25 * land.rust, 0.0, 1.0)
	var late := maxf(smoothstep(19.8, 21.4, hour), 1.0 - smoothstep(4.2, 5.6, hour))
	out["amb_night"] = late * dry * (1.0 - 0.6 * up) * quiet_ * (1.0 - 0.4 * mist) * clampf(land.meadow + 0.9 * land.marsh + 0.8 * land.forest + 0.7 * land.town + 0.7 * land.village + 0.5 * land.highland + 0.5 * land.coast + 0.45 * land.rust, 0.0, 1.0)
	out["amb_dawn"] = between(5.2, 7.3, 0.5) * (1.0 - 0.7 * rain) * quiet_ * clampf(land.forest + land.meadow + 0.9 * land.marsh + 0.85 * land.village + 0.8 * land.town + 0.5 * land.highland + 0.4 * land.coast + 0.4 * land.rust, 0.0, 1.0)
	out["amb_life"] = land.village * lerpf(0.15, 1.0, between(7.0, 20.5, 1.0)) * (1.0 - 0.7 * rain)
	# Rain: a veil, a downpour, a roof, and what drips when it is over.
	var fine := smoothstep(0.02, 0.35, rain) * (1.0 - 0.7 * smoothstep(0.55, 1.0, rain))
	var pour := smoothstep(0.42, 1.0, rain)
	var tin := clampf(land.rust + land.marsh + 0.8 * land.coast, 0.0, 1.0)
	out["amb_rain_light"] = fine * (1.0 - 0.45 * cover)
	out["amb_rain_heavy"] = pour * (1.0 - 0.45 * cover)
	out["amb_rain_roof"] = cover * (1.0 - tin) * smoothstep(0.03, 0.8, rain)
	out["amb_rain_tin"] = cover * tin * smoothstep(0.03, 0.8, rain)
	out["amb_drips"] = damp * (1.0 - smoothstep(0.0, 0.25, rain)) * clampf(1.0 - 0.6 * land.coast - 0.6 * land.highland, 0.3, 1.0)
	# Inside the great bell everything else stays at the door.
	if here == "cloche" and cover > 0.35:
		var inside := smoothstep(0.35, 0.85, cover)
		out["amb_cloche"] = inside * (0.7 + 0.4 * gust)
		for key in out:
			if key != "amb_cloche":
				out[key] *= 1.0 - 0.75 * inside
	for key in out:
		out[key] = clampf(out[key], 0.0, 1.0)
	return out


func update_places(delta: float) -> void:
	tick -= delta
	slow_tick -= delta
	gust = clampf(wind * (1.0 + 0.75 * breeze.get_noise_1d(clock * 0.11)), 0.03, 1.0)
	if tick <= 0.0:
		tick = 0.12
		read_sky()
		read_land()
		look_up()
		var levels := bed_levels(ear)
		for key in beds:
			beds[key].goal = levels.get(key, 0.0)
	if slow_tick <= 0.0:
		slow_tick = 0.7
		find_posts()
		serve_posts()
	read_cover(delta)
	var t = terrain()
	var danger := playing == "combat"
	if ceremony() and not danger:            # the birds listen too
		calm = move_toward(calm, 0.12, delta / 2.5)
	else:
		calm = move_toward(calm, 0.0 if danger else 1.0, delta / (0.8 if danger else 12.0))
	var swimming: bool = game != null and "player" in game and game.player != null and is_instance_valid(game.player) and "swimming" in game.player and game.player.swimming
	var level := water_level(ear.x, ear.z) if t != null else -INF
	var under: bool = ear.y < level and ground(ear.x, ear.z) < level - 0.3
	wet = move_toward(wet, 1.0 if under else (0.22 if swimming else 0.0), delta * 5.0)
	for key in beds:
		var bed: Dictionary = beds[key]
		var goal: float = bed.goal
		if key == "amb_under":
			goal = smoothstep(0.3, 1.0, wet)
		else:
			if key == "loop_air":
				goal = rush()
			goal *= 1.0 - 0.75 * smoothstep(0.3, 1.0, wet)
		if goal <= 0.0 and bed.level < 0.004:
			if bed.player.playing:
				bed.player.stop()
			bed.level = 0.0
			continue
		bed.level = lerpf(bed.level, goal, 1.0 - exp(-delta * (6.0 if key in ["loop_air", "amb_under"] else 0.9)))
		var p: AudioStreamPlayer = bed.player
		set_db(p, float(BEDS[key][0]) + to_db(bed.level))
		if key == "loop_air":
			if absf(p.pitch_scale - lerpf(0.8, 1.2, bed.level)) > 0.004:
				p.pitch_scale = lerpf(0.8, 1.2, bed.level)
		if not p.playing and bed.level >= 0.004:
			p.play(rng.randf() * (p.stream.get_length() - 1.0))
	if fire.stream and fire.has_meta("lit"):
		var near := fire.position.distance_to(ear) < 55.0
		if near and not fire.playing:
			fire.play(rng.randf() * 20.0)
		elif not near and fire.playing:
			fire.stop()
	filter_water()
	filter_outside()
	var wetness := lerpf(0.025, 0.13, enclosure) * (1.0 - wet)
	if absf(reverb.wet - wetness) > 0.004:
		reverb.wet = wetness
		reverb.room_size = lerpf(0.3, 0.62, enclosure)
	if t != null and not get_tree().paused:
		wildlife(delta)


## Level of the water at a point: basins of the places when the engine knows them, else the common one.
func water_level(x: float, z: float) -> float:
	var w = world()
	if w and w.has_method("water_at"):
		return float(w.water_at(x, z))
	var t = terrain()
	return float(t.WATER) if t and "WATER" in t else -1.6


## Air in the ears: gliding, long falls, swinging on the line.
func rush() -> float:
	var player = game.player if game and "player" in game else null
	if player == null or not is_instance_valid(player) or not "velocity" in player or get_tree().paused:
		return 0.0
	var speed: float = player.velocity.length()
	var level := smoothstep(11.0, 30.0, speed) * 0.9
	if "gliding" in player and player.gliding:
		level = maxf(level, 0.35 + 0.4 * smoothstep(4.0, 18.0, speed))
	return level


func filter_water() -> void:
	var on := wet > 0.01
	for k in 3:
		var i := AudioServer.get_bus_index(["FrichesWorld", "FrichesAmbience", "FrichesMusic"][k])
		if i < 0:
			continue
		if AudioServer.is_bus_effect_enabled(i, 0) != on:
			AudioServer.set_bus_effect_enabled(i, 0, on)
		if on:
			var floor_hz: float = [480.0, 420.0, 1100.0][k]
			water_filters[k].cutoff_hz = 20000.0 * pow(floor_hz / 20000.0, wet)


## Walls and mist between the ear and the open air.
func filter_outside() -> void:
	var i := AudioServer.get_bus_index("FrichesOutside")
	if i < 0:
		return
	var dull := maxf(cover, 0.0)
	var on := dull > 0.02 or mist > 0.02
	if AudioServer.is_bus_effect_enabled(i, 0) != on:
		AudioServer.set_bus_effect_enabled(i, 0, on)
	outside_filter.cutoff_hz = 20000.0 * pow(1500.0 / 20000.0, dull) * pow(5200.0 / 20000.0, mist * (1.0 - 0.5 * dull))
	AudioServer.set_bus_volume_db(i, -4.5 * dull - 1.5 * mist)


# ---------------------------------------------------------------- loops that belong somewhere

func find_posts() -> void:
	var a = atlas()
	if a == null or not "places" in a:
		return
	for key in ["refuge", "lande", "barrage", "quai", "bergerie", "triage"]:
		if known_sites.has(key) or not a.places.has(key):
			continue
		var s = site(key)
		if s == null or not "built" in s or not s.built:
			continue
		known_sites[key] = true
		var c: Vector2 = a.places[key].at
		match key:
			"refuge":
				if "wheel" in s and s.wheel is Node3D:
					posts.append({"name": "amb_wheel", "at": s.wheel.global_position, "node": s.wheel})
				if "spots" in s and s.spots.get("fire") is Vector3 and s.spots.fire.distance_to(fire.position) > 5.0:
					posts.append({"name": "amb_fire", "at": s.spots.fire + Vector3(0, 0.4, 0)})
			"lande":
				if "rotor" in s and s.rotor is Node3D:
					posts.append({"name": "amb_blades", "at": s.rotor.global_position, "node": s.rotor})
			"barrage":
				posts.append({"name": "amb_fall", "at": Vector3(c.x, ground(c.x, c.y) + 3.0, c.y)})
			_:
				var f: Vector2 = c + FIRES[key]
				posts.append({"name": "amb_fire", "at": Vector3(f.x, ground(f.x, f.y) + 0.4, f.y)})


## The nearest posts get the few placed players.
func serve_posts() -> void:
	for voice in post_players:
		var post: Dictionary = voice.post
		if not post.is_empty() and post.at.distance_to(ear) > float(POSTS[post.name][2]) * 1.1:
			voice.player.stop()
			voice.post = {}
	for post in posts:
		if not library.has(post.name) or post.at.distance_to(ear) > float(POSTS[post.name][2]):
			continue
		var free := {}
		var served := false
		for voice in post_players:
			if is_same(voice.post, post):
				served = true
			elif voice.post.is_empty() and free.is_empty():
				free = voice
		if served or free.is_empty():
			continue
		free.post = post
		var p: AudioStreamPlayer3D = free.player
		p.stream = library[post.name][""][0]
		p.volume_db = POSTS[post.name][0]
		p.unit_size = POSTS[post.name][1]
		p.max_distance = POSTS[post.name][2]
		p.global_position = post.at
		p.play(rng.randf() * (p.stream.get_length() - 1.0))


# ---------------------------------------------------------------- bells

## The great bell rings and every quarter answers (vespers.gd): the sky is theirs.
func ceremony() -> bool:
	return game != null and "bells" in game and game.bells != null and "playing" in game.bells and game.bells.playing


## The music keeps silent while the bells speak.
func hold_evening(seconds: float) -> void:
	bells = maxf(bells, seconds)
	if playing in PAUSE:
		quiet(3.0)
		hush = maxf(hush, rng.randf_range(12.0, 25.0))


## Six in the evening: the belfry of the Refuge, then one or two bells lost in the country. Once the great
## bell has been rung, every quarter answers.
func vespers(at := Vector3.INF) -> void:
	if not library.has("evening_chime"):
		return
	hold_evening(52.0)
	toll("evening_chime", "refuge", at if at.is_finite() else place_point("refuge", 16.0), 0.0)
	var restored: bool = game != null and "progress" in game and game.progress != null and "vespers" in game.progress and game.progress.vespers
	if restored:
		lost_bells(rng.randf_range(14.0, 18.0), QUARTERS.size(), 5.0, -5.0)
	else:
		lost_bells(rng.randf_range(12.0, 17.0), 1 + int(rng.randf() < 0.6), rng.randf_range(9.0, 14.0), 0.0)


## Bells of the country answer, one after the other: the seven quarters in their order, or one or two at random.
func lost_bells(delay: float, count: int, step: float, volume_db: float) -> void:
	if count == QUARTERS.size() and library.has("cloche_loin"):
		for key in QUARTERS:
			var c: Vector2 = QUARTERS[key]
			answers.append([delay, "cloche_loin", Vector3(c.x, ground(c.x, c.y) + 14.0, c.y), key, volume_db])
			delay += step
		return
	var order := LOST_BELLS.duplicate()
	order.shuffle()
	for i in mini(count, order.size()):
		answers.append([delay + i * step, "evening_chime", place_point(order[i], 14.0), "lost" if i % 2 else "answer", volume_db])


## A bell carries across the whole map: beyond some distance it only fades very slowly.
func toll(sound: String, tag: String, at: Vector3, volume_db: float) -> void:
	var way := at - ear
	var d := way.length()
	if d > 1.0:
		at = ear + way / d * (230.0 * (1.0 - exp(-d / 230.0)))
	start(sound, tag, at, volume_db, 1.0, &"FrichesOutside")


func place_point(key: String, up: float) -> Vector3:
	var a = atlas()
	if a and "places" in a and a.places.has(key):
		var c: Vector2 = a.places[key].at
		return Vector3(c.x, ground(c.x, c.y) + up, c.y)
	var turn_ := fposmod(hash(key) * 0.618034, 1.0) * TAU            # no atlas: somewhere over there
	return ear + Vector3(cos(turn_), 0.05, sin(turn_)) * 420.0


# ---------------------------------------------------------------- the living

## Animals that call and answer, places that work, insects passing by. Birds go quiet during a hunt.
func wildlife(delta: float) -> void:
	for i in range(answers.size() - 1, -1, -1):
		answers[i][0] -= delta
		if answers[i][0] <= 0.0:
			var a: Array = answers[i]
			answers.remove_at(i)
			if a[1] in ["evening_chime", "cloche_loin"]:
				toll(a[1], a[3], a[2], a[4])
			elif calm > 0.6:
				start(a[1], a[3], a[2], a[4], 1.0, &"FrichesOutside")
	if wet > 0.5:
		return
	next_bird -= delta * calm * (1.0 - 0.8 * rain)
	if next_bird <= 0.0:
		var busy := 1.0 + 0.9 * between(5.0, 8.0, 0.6) - 0.35 * between(11.5, 16.0, 1.0) + 0.25 * between(17.5, 20.5, 0.8)
		next_bird = rng.randf_range(2.5, 9.0) / busy * (1.0 + 0.9 * night)
		call_of_the_wild()
	next_thing -= delta
	if next_thing <= 0.0:
		next_thing = rng.randf_range(8.0, 24.0)
		if calm > 0.3:
			thing_happens()
	next_small -= delta * calm
	if next_small <= 0.0:
		next_small = rng.randf_range(14.0, 40.0)
		var warm := between(9.0, 19.0, 0.8) * (1.0 - clampf(rain * 2.0, 0.0, 1.0))
		if rng.randf() < 0.30 * warm * heat * (1.0 - land.highland) * (1.0 - land.coast * 0.5) and hour > 10.5:
			start("cicada", "", somewhere("cicada"), rng.randf_range(-7.0, -3.0), 1.0, &"FrichesOutside")
		elif rng.randf() < warm:
			var a := rng.randf() * TAU
			var side := Vector3(cos(a), 0, sin(a))
			var voice := start("bee", "", ear + side * 5.0 + Vector3(0, rng.randf_range(-0.8, 0.4), 0), -2.0, 1.0, &"FrichesOutside")
			if not voice.is_empty():
				voice.drift = (-side * 4.0 + Vector3(-side.z, 0, side.x) * rng.randf_range(-1.6, 1.6))


## Adds up the tables of every land around, each by its share.
func blend(tables: Dictionary) -> Dictionary:
	var out := {}
	for key in LANDS:
		var share: float = land[key]
		if share < 0.06:
			continue
		for n in tables[key]:
			if library.has(n):
				out[n] = float(out.get(n, 0.0)) + share * float(tables[key][n])
	return out


func call_of_the_wild() -> void:
	var dark := rng.randf() < smoothstep(0.35, 0.75, night)
	var table := blend(NIGHT_LIFE if dark else DAY_LIFE)
	var shore: float = water_near()
	for n in WET_VOICES:
		if shore <= 0.0:
			table.erase(n)
		elif n == "frog" or n == "fish":
			table[n] = float(table.get(n, 0.0)) + 0.9 * shore
	if atlas() == null:                          # the old town alone: its towers have crows
		table["bird_crow"] = 0.15 + 0.7 * float(beds.amb_ruin.level if beds.has("amb_ruin") else 0.0)
	if table.is_empty():
		return
	var choice := weighted(table)
	if choice.begins_with("fauna_") and clock - float(last_played.get(choice, -100.0)) < REAL_FIRST:
		return                                   # the true ones (fauna.gd) have just been heard
	start(choice, "", somewhere(choice), rng.randf_range(-3.0, 1.0), rng.randf_range(0.96, 1.04), &"FrichesOutside")
	if choice in ECHOES and rng.randf() < 0.45:
		answers.append([rng.randf_range(1.8, 4.5) * (2.0 if dark else 1.0), choice, somewhere(choice, 1.5), "", rng.randf_range(-6.0, -2.0)])


func thing_happens() -> void:
	var table := blend(THINGS)
	for n in OWN_THINGS.get(here, {}):
		if library.has(n):
			table[n] = float(table.get(n, 0.0)) + float(OWN_THINGS[here][n])
	var night_shift := 1.0 - 0.9 * night
	for n in table:
		if n in WINDY:
			table[n] *= 0.35 + 1.3 * gust
		elif n in ["dishes", "tool_tap", "owl_murmur"]:
			table[n] *= night_shift * (1.0 - 0.6 * rain)
	table["nothing"] = 0.35
	var choice := weighted(table)
	if choice == "nothing":
		return
	var at := somewhere(choice)
	if choice == "hull" and atlas() and "places" in atlas() and atlas().places.has("cargo"):       # it is the cargo that groans
		var ship := place_point("cargo", 4.0)
		if ship.distance_to(ear) < 220.0:
			at = ship
	start(choice, "", at, rng.randf_range(-4.0, 1.0), rng.randf_range(0.92, 1.07), &"FrichesAmbience" if choice in INDOORS else &"FrichesOutside")


## 0..1: is there fresh water close enough for its inhabitants to be heard?
func water_near() -> float:
	var t = terrain()
	var out := 0.0
	if t and "LAKE" in t:
		out = 1.0 - smoothstep(34.0, 76.0, Vector2(ear.x, ear.z).distance_to(t.LAKE))
	for d in stream:
		out = maxf(out, 1.0 - smoothstep(14.0, 50.0, d))
	return out


func somewhere(sound: String, further := 1.0) -> Vector3:
	if sound in WET_VOICES:
		return pond_point()
	var w: Array = WHERE.get(sound, [12.0, 42.0, 4.0, 15.0])
	return around(w[0] * further, w[1] * further, w[2], w[3])


func weighted(table: Dictionary) -> String:
	var total := 0.0
	for k in table:
		total += table[k]
	var x := rng.randf() * total
	for k in table:
		x -= table[k]
		if x <= 0.0:
			return k
	return String(table.keys()[0])


func around(near: float, far: float, low: float, high: float) -> Vector3:
	var a := rng.randf() * TAU
	var d := rng.randf_range(near, far)
	var p := ear + Vector3(cos(a) * d, 0, sin(a) * d)
	p.y = maxf(maxf(ground(p.x, p.z), -1.6), ear.y - 6.0) + rng.randf_range(low, high)
	return p


## A point of the nearest water: the basin of the town, or the bank found by read_land.
func pond_point() -> Vector3:
	var best := -1
	for i in 8:
		if stream[i] < 60.0 and (best < 0 or stream[i] < stream[best] or rng.randf() < 0.3):
			best = i
	var t = terrain()
	if best >= 0:
		var way := Vector2.from_angle(best * TAU / 8.0 + rng.randf_range(-0.25, 0.25)) * (stream[best] + rng.randf_range(0.0, 8.0))
		return Vector3(ear.x + way.x, -1.5, ear.z + way.y)
	if t == null or not "LAKE" in t:
		return around(14.0, 34.0, 0.1, 0.4)
	var to: Vector2 = Vector2(ear.x, ear.z) - t.LAKE
	var a: float = to.angle() + rng.randf_range(-0.9, 0.9)
	var p: Vector2 = t.LAKE + Vector2(cos(a), sin(a)) * minf(rng.randf_range(20.0, 36.0), maxf(to.length() - 6.0, 4.0))
	return Vector3(p.x, float(t.WATER) + 0.1, p.y)


# ---------------------------------------------------------------- frame

## Called every frame with the hunter's position and the real time elapsed, menus included.
func update(listener: Vector3, delta: float) -> void:
	unattended = 0
	if loader and not loader.is_alive():
		finish_loading()
	delta = clampf(delta, 0.0, 0.25)
	clock += delta
	var cam := get_viewport().get_camera_3d() if is_inside_tree() else null
	var from := ear
	ear = cam.global_position if cam and cam.global_position.distance_to(listener) < 6.0 else listener + Vector3(0, 1.6, 0)
	for v in voices:
		if v.drift != Vector3.ZERO and v.player.playing:
			v.player.global_position += v.drift * delta + (ear - from if ear.distance_to(from) < 3.0 else Vector3.ZERO)
	update_music(delta)
	update_places(delta)


## Keeps fades running in scenes that never call update().
func _process(delta: float) -> void:
	unattended += 1
	if unattended > 3:
		var cam := get_viewport().get_camera_3d()
		update(cam.global_position if cam else ear, delta / maxf(Engine.time_scale, 0.001))
		unattended = 4


func set_volume(linear: float) -> void:
	volume = clampf(linear, 0.0, 1.0)
	var i := AudioServer.get_bus_index("Friches")
	if i >= 0:
		AudioServer.set_bus_mute(i, volume <= 0.001)
		AudioServer.set_bus_volume_db(i, to_db(volume))
