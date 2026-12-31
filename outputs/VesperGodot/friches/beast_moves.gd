extends RefCounted
## What each creature does. An attack is a timeline read by beast.gd:
##   near, far, arc   where the prey must be (metres, radians from the nose)
##   cool, weight     seconds before it comes back, share in the draw
##   dur, warn        whole length, and the moment the blow lands: before it the hunter reads the
##                    pose, after the last hit window the creature recovers and can be punished
##   clip             pose keys for beast_rig.gd: [time, {channel: value}]
##   face             [from, to, turn rate] keeps turning towards the prey
##   push             [from, to, speed, mode] mode: fwd, back, side, leap
##   spin             [from, to, angle] turns the whole body
##   hit              [from, to, bone, rest point, radius, damage, knock]
##   ev               [time, function of beast.gd, argument]
## Optional: part (lost when that part is broken), rage (only then), air / ground, behind.

const CALM := {}

const BROUSSARD := [
	{"id": "charge", "name": "Charge", "near": 9.0, "far": 34.0, "arc": 0.6, "cool": 9.0, "weight": 1.3, "dur": 4.3, "warn": 1.35, "chain": 0.55,
		"clip": [[0.30, {"neck_p": -0.40, "head_p": -0.20, "y": -0.14, "pitch": -0.05, "fr_y": 0.42, "fr_z": -0.35, "ears": 0.7, "jaw": 0.3}], [0.55, {"neck_p": -0.42, "head_p": -0.22, "y": -0.16, "fr_y": 0.04, "fr_z": 0.42, "ears": 0.7}],
			[0.80, {"neck_p": -0.40, "head_p": -0.18, "y": -0.16, "fr_y": 0.42, "fr_z": -0.35, "ears": 0.7, "jaw": 0.4}], [1.05, {"neck_p": -0.45, "head_p": -0.22, "y": -0.24, "fr_y": 0.04, "fr_z": 0.42, "z": 0.30, "ears": 0.7}],
			[1.30, {"neck_p": -0.46, "head_p": -0.16, "y": -0.16, "z": -0.10, "gaze": -0.6, "ears": 0.8}], [2.95, {"neck_p": -0.40, "head_p": -0.10, "y": -0.10, "gaze": -0.6, "ears": 0.8}],
			[3.25, {"neck_p": 0.20, "head_p": 0.25, "pitch": 0.10, "y": -0.22, "z": 0.25, "jaw": 0.8}], [3.8, {"y": -0.10, "neck_p": -0.10, "jaw": 0.5}], [4.3, {}]],
		"face": [[0.0, 1.2, 2.4], [1.2, 2.9, 0.42]], "push": [[1.25, 2.95, 13.5, "fwd"], [2.95, 3.45, 5.0, "fwd"]],
		"hit": [[1.35, 3.1, "head", [0, 1.5, -3.4], 1.15, 58, 2], [1.35, 3.1, "chest", [0, 1.3, -1.2], 1.35, 46, 2]],
		"ev": [[0.05, "sound", "beast_charge"], [0.52, "paw", 1], [1.02, "paw", 1], [1.3, "crash_on", 1.7], [3.0, "skid", 1.0]]},
	{"id": "sweep", "name": "Coup de défenses", "near": 0.0, "far": 7.2, "arc": 0.95, "cool": 3.5, "weight": 1.2, "dur": 2.35, "warn": 0.85,
		"clip": [[0.60, {"neck_y": 0.55, "head_y": 0.30, "neck_p": -0.40, "head_r": 0.45, "chest_y": 0.22, "yaw": 0.10, "y": -0.16, "gaze": -0.7, "jaw": 0.25}], [0.78, {"neck_y": 0.62, "head_y": 0.32, "neck_p": -0.46, "head_r": 0.5, "chest_y": 0.25, "y": -0.20, "gaze": -0.8}],
			[1.05, {"neck_y": -0.62, "head_y": -0.34, "neck_p": 0.16, "head_r": -0.5, "chest_y": -0.28, "yaw": -0.12, "y": 0.02, "z": -0.55, "gaze": -1.0, "jaw": 0.6}], [1.35, {"neck_y": -0.50, "head_y": -0.2, "neck_p": 0.22, "head_r": -0.3, "gaze": -0.8, "z": -0.3}], [2.35, {}]],
		"face": [[0.0, 0.72, 2.2]], "push": [[0.80, 1.10, 5.0, "fwd"]], "hit": [[0.84, 1.16, "head", [0, 1.5, -3.7], 1.35, 46, 1]], "ev": [[0.12, "sound", "beast_flinch"], [0.84, "sound", "beast_swipe"]]},
	{"id": "stomp", "name": "Piétinement", "near": 0.0, "far": 10.0, "arc": 1.3, "cool": 8.0, "weight": 1.0, "dur": 3.1, "warn": 1.30,
		"clip": [[0.75, {"pitch": 0.50, "neck_p": 0.18, "head_p": -0.25, "jaw": 0.9, "fl_y": 1.25, "fr_y": 1.15, "fl_z": -0.35, "fr_z": -0.25, "tail_p": 0.5, "gaze": -0.4}], [1.08, {"pitch": 0.55, "neck_p": 0.25, "head_p": -0.30, "jaw": 1.0, "fl_y": 1.45, "fr_y": 1.38, "fl_z": -0.45, "fr_z": -0.35, "tail_p": 0.6, "gaze": -0.4}],
			[1.28, {"pitch": -0.10, "y": -0.32, "neck_p": -0.35, "jaw": 0.4}], [1.7, {"pitch": -0.05, "y": -0.24, "neck_p": -0.25, "jaw": 0.5}], [3.1, {}]],
		"face": [[0.0, 0.9, 1.6]], "hit": [[1.2, 1.36, "chest", [0, 0.9, -1.6], 2.3, 52, 2]], "ev": [[0.1, "sound", "beast_charge"], [1.29, "wave", {"at": [0, 0, -1.5], "reach": 13.0, "damage": 34, "knock": 2}]]},
	{"id": "uproot", "name": "Labour", "near": 8.0, "far": 32.0, "arc": 0.7, "cool": 7.0, "weight": 1.1, "dur": 2.7, "warn": 1.15,
		"clip": [[0.55, {"neck_p": -0.62, "head_p": -0.40, "y": -0.26, "pitch": -0.10, "gaze": -1.0, "jaw": 0.2}], [0.90, {"neck_p": -0.68, "head_p": -0.42, "y": -0.32, "pitch": -0.13, "z": -0.35, "head_y": 0.15, "gaze": -1.0}],
			[1.12, {"neck_p": 0.62, "head_p": 0.45, "pitch": 0.14, "y": 0.02, "gaze": -1.0, "jaw": 0.7}], [1.5, {"neck_p": 0.40, "head_p": 0.3, "gaze": -0.8, "jaw": 0.6}], [2.7, {}]],
		"face": [[0.0, 1.0, 2.6]], "ev": [[0.5, "dig", 1], [0.8, "dig", 1], [1.08, "clods", 5]]},
	{"id": "buck", "name": "Ruade", "near": 0.0, "far": 8.5, "arc": 1.15, "behind": true, "cool": 4.5, "weight": 3.5, "dur": 2.1, "warn": 0.72,
		"clip": [[0.50, {"pitch": -0.12, "y": -0.28, "neck_p": -0.3, "tail_p": -0.7, "gaze": -0.5, "chest_p": -0.15}], [0.72, {"pitch": -0.42, "y": 0.05, "neck_p": -0.2, "hl_y": 1.35, "hl_z": 1.15, "hr_y": 1.25, "hr_z": 1.05, "tail_p": -1.0, "jaw": 0.7, "gaze": -0.7}],
			[0.92, {"pitch": -0.36, "hl_y": 1.2, "hl_z": 0.95, "hr_y": 1.1, "hr_z": 0.9, "tail_p": -0.8, "gaze": -0.7}], [1.2, {"y": -0.20}], [2.1, {}]],
		"hit": [[0.60, 0.94, "h_to_l", [-0.6, 0.3, 1.8], 1.3, 44, 2], [0.60, 0.94, "h_to_r", [0.6, 0.3, 1.8], 1.3, 44, 2]], "ev": [[0.05, "sound", "beast_flinch"], [1.18, "wave", {"at": [0, 0, 1.6], "reach": 6.0, "damage": 18, "knock": 1}]]},
]

const VERRELAME := [
	{"id": "pounce", "name": "Bond", "near": 6.0, "far": 24.0, "arc": 0.7, "cool": 5.0, "weight": 1.3, "dur": 2.55, "warn": 1.35, "chain": 0.4,
		"clip": [[0.40, {"y": -0.55, "chest_p": -0.10, "neck_p": 0.20, "tail_p": -0.5, "ears": 0.9, "z": 0.25}], [0.58, {"y": -0.60, "yaw": 0.07, "neck_p": 0.22, "tail_y": 0.8, "ears": 1.0, "z": 0.30}], [0.76, {"y": -0.62, "yaw": -0.07, "neck_p": 0.22, "tail_y": -0.8, "ears": 1.0, "z": 0.34}],
			[0.92, {"pitch": 0.32, "y": 0.10, "jaw": 0.6, "fl_z": -0.45, "fr_z": -0.45, "fl_y": 0.55, "fr_y": 0.50, "hl_z": 0.65, "hr_z": 0.65, "ears": 1.0}], [1.18, {"pitch": -0.05, "jaw": 1.0, "fl_z": -0.65, "fr_z": -0.62, "fl_y": 0.50, "fr_y": 0.55, "hl_z": 0.45, "hr_z": 0.5, "hl_y": 0.35, "hr_y": 0.35, "chest_p": 0.15, "ears": 1.0}],
			[1.40, {"pitch": -0.18, "y": -0.42, "jaw": 0.7, "neck_p": 0.25}], [1.9, {"y": -0.30, "jaw": 0.4}], [2.55, {}]],
		"face": [[0.0, 0.80, 4.5]], "push": [[0.84, 1.36, 0.0, "leap"]], "hit": [[1.10, 1.46, "chest", [0, 1.2, -1.2], 1.55, 48, 2]], "ev": [[0.08, "sound", "beast_flinch"], [0.84, "sound", "beast_swipe"], [1.37, "land", 0.8]]},
	{"id": "claws", "name": "Griffes", "near": 0.0, "far": 5.2, "arc": 0.9, "cool": 2.6, "weight": 1.3, "dur": 2.05, "warn": 0.55,
		"clip": [[0.40, {"pitch": 0.12, "y": -0.12, "yaw": 0.22, "fr_y": 1.10, "fr_z": -0.25, "fr_x": 0.35, "neck_y": 0.2, "ears": 0.9}], [0.62, {"pitch": -0.05, "yaw": -0.28, "fr_y": 0.35, "fr_z": -1.05, "fr_x": -0.65, "y": -0.15, "z": -0.45, "jaw": 0.4, "ears": 1.0}],
			[0.92, {"pitch": 0.12, "yaw": -0.24, "fl_y": 1.10, "fl_z": -0.25, "fl_x": -0.35, "neck_y": -0.2, "ears": 1.0}], [1.14, {"pitch": -0.05, "yaw": 0.28, "fl_y": 0.35, "fl_z": -1.05, "fl_x": 0.65, "y": -0.18, "z": -0.55, "jaw": 0.6, "ears": 1.0}], [1.45, {"y": -0.12}], [2.05, {}]],
		"face": [[0.0, 0.48, 4.0], [0.7, 1.0, 3.2]], "push": [[0.50, 0.68, 6.5, "fwd"], [1.02, 1.20, 6.5, "fwd"]],
		"hit": [[0.50, 0.70, "f_to_r", [0.42, 0.1, -1.1], 1.05, 30, 0], [1.02, 1.22, "f_to_l", [-0.42, 0.1, -1.1], 1.05, 36, 1]], "ev": [[0.48, "sound", "beast_swipe"], [1.0, "sound", "beast_swipe"]]},
	{"id": "scythe", "name": "Faux de verre", "near": 0.0, "far": 6.2, "arc": 3.2, "cool": 5.5, "weight": 1.2, "dur": 2.6, "warn": 1.05, "part": "tail",
		"clip": [[0.70, {"yaw": -0.30, "chest_y": -0.35, "neck_y": 0.5, "tail_y": 1.7, "tail_p": -0.5, "y": -0.28, "ears": 0.9}], [0.92, {"yaw": -0.34, "chest_y": -0.38, "neck_y": 0.5, "tail_y": 2.0, "tail_p": -0.35, "y": -0.34, "ears": 1.0}],
			[1.20, {"tail_y": -2.4, "tail_p": 0.45, "y": -0.40, "roll": 0.10, "jaw": 0.4}], [1.55, {"tail_y": -1.6, "tail_p": 0.0, "y": -0.30}], [2.6, {}]],
		"spin": [[0.96, 1.50, 6.2832]], "hit": [[0.98, 1.50, "tail6", [0, 2.7, 5.1], 1.35, 52, 1], [0.98, 1.50, "tail4", [0, 1.5, 3.9], 0.8, 40, 1]], "ev": [[0.10, "sound", "crystal_shot"], [0.96, "sound", "beast_swipe"]]},
	{"id": "volley", "name": "Volée d’éclats", "near": 7.0, "far": 36.0, "arc": 0.9, "cool": 7.0, "weight": 1.2, "dur": 2.6, "warn": 1.15, "part": "crystals",
		"clip": [[0.45, {"y": -0.22, "chest_p": 0.18, "neck_p": -0.25, "tail_p": -0.6, "ears": 1.0, "jaw": 0.5}], [1.05, {"y": -0.32, "chest_p": 0.26, "neck_p": -0.32, "tail_p": -0.7, "ears": 1.0, "jaw": 0.7}], [1.22, {"y": 0.05, "chest_p": -0.12, "neck_p": 0.15, "jaw": 1.0, "ears": 1.0}], [1.6, {"jaw": 0.5}], [2.6, {}]],
		"face": [[0.0, 1.3, 3.2]], "ev": [[0.12, "rattle", 1.0], [0.25, "shards", 7]]},
	{"id": "zigzag", "name": "Feinte et morsure", "near": 5.0, "far": 11.5, "arc": 0.8, "cool": 6.0, "weight": 1.0, "dur": 2.5, "warn": 1.10,
		"clip": [[0.30, {"y": -0.38, "roll": 0.12, "ears": 1.0}], [0.70, {"y": -0.30, "roll": -0.18, "ears": 1.0}], [1.00, {"y": -0.42, "neck_p": -0.1, "jaw": 0.9, "z": 0.2, "ears": 1.0}], [1.24, {"z": -0.65, "neck_p": 0.12, "jaw": 1.0, "ears": 1.0}], [1.34, {"z": -0.55, "jaw": 0.0, "head_r": 0.35, "ears": 1.0}], [1.55, {"z": -0.2, "head_r": -0.3}], [2.5, {}]],
		"face": [[0.0, 1.05, 5.5]], "push": [[0.32, 0.72, 11.0, "side"], [1.04, 1.40, 17.0, "fwd"]], "hit": [[1.10, 1.42, "head", [0, 2.2, -2.3], 0.95, 44, 1]], "ev": [[0.32, "sound", "beast_swipe"], [1.30, "sound", "beast_bite"]]},
	{"id": "mirror", "name": "Pluie de verre", "near": 5.0, "far": 30.0, "arc": 3.2, "cool": 15.0, "weight": 1.2, "dur": 3.2, "warn": 1.6, "rage": true,
		"clip": [[0.50, {"pitch": 0.28, "neck_p": 0.35, "jaw": 1.0, "fl_y": 0.7, "fr_y": 0.6, "tail_p": -0.8, "ears": 1.0}], [1.15, {"pitch": 0.32, "neck_p": 0.40, "jaw": 1.0, "fl_y": 0.8, "fr_y": 0.7, "tail_p": -0.9, "ears": 1.0}], [1.35, {"pitch": -0.08, "y": -0.35, "ears": 1.0}], [2.0, {"y": -0.2}], [3.2, {}]],
		"face": [[0.0, 1.0, 2.5]], "ev": [[0.10, "sound", "beast_roar"], [0.35, "rain", {"kind": "glass", "n": 11, "r": 1.7, "spread": 9.0, "delay": 1.15, "step": 0.12, "damage": 34}]]},
]

const COURONNE := [
	{"id": "roots", "name": "Ronces", "near": 5.0, "far": 38.0, "arc": 1.4, "cool": 6.0, "weight": 1.3, "dur": 3.0, "warn": 1.45,
		"clip": [[0.45, {"pitch": 0.16, "fr_y": 1.15, "fr_z": -0.35, "neck_p": 0.15, "head_p": -0.2, "ears": 0.6}], [0.62, {"pitch": -0.04, "fr_y": 0.0, "y": -0.22, "neck_p": -0.25, "ears": 0.8}], [1.6, {"y": -0.24, "neck_p": -0.35, "head_p": -0.1, "ears": 0.8}], [3.0, {}]],
		"face": [[0.0, 0.5, 2.0]], "ev": [[0.62, "hoof", 1.0], [0.66, "rain", {"kind": "root", "n": 6, "r": 1.9, "spread": 5.0, "delay": 0.95, "step": 0.22, "damage": 40, "chase": true, "knock": 1}]]},
	{"id": "gore", "name": "Charge ramée", "near": 9.0, "far": 36.0, "arc": 0.6, "cool": 8.0, "weight": 1.2, "dur": 4.2, "warn": 1.25, "chain": 0.5,
		"clip": [[0.50, {"neck_p": 0.25, "head_p": 0.1, "pitch": 0.10, "fl_y": 0.7, "jaw": 0.6, "ears": 0.9}], [0.95, {"neck_p": -1.25, "head_p": -0.72, "y": -0.45, "pitch": -0.10, "chest_p": -0.10, "z": 0.35, "gaze": -1.0, "ears": 1.0}], [1.2, {"neck_p": -1.25, "head_p": -0.68, "y": -0.40, "pitch": -0.08, "chest_p": -0.10, "gaze": -1.0, "ears": 1.0}], [2.75, {"neck_p": -1.20, "head_p": -0.62, "y": -0.36, "pitch": -0.06, "chest_p": -0.10, "gaze": -1.0, "ears": 1.0}],
			[3.05, {"neck_p": 0.30, "head_p": 0.35, "pitch": 0.12, "gaze": -0.7, "z": -0.3}], [3.6, {"y": -0.12, "neck_p": -0.1}], [4.2, {}]],
		"face": [[0.0, 1.1, 2.4], [1.1, 2.7, 0.48]], "push": [[1.20, 2.75, 16.5, "fwd"], [2.75, 3.3, 5.0, "fwd"]],
		"hit": [[1.25, 3.05, "head", [0, 5.5, -2.9], 1.55, 62, 2], [1.25, 2.9, "chest", [0, 2.0, -1.0], 1.3, 50, 2]], "ev": [[0.05, "sound", "beast_charge"], [0.75, "paw", 0], [1.25, "crash_on", 1.5], [2.8, "skid", 0.8]]},
	{"id": "antlers", "name": "Fauchage des bois", "near": 0.0, "far": 7.5, "arc": 1.0, "cool": 3.6, "weight": 1.2, "dur": 2.8, "warn": 0.95,
		"clip": [[0.62, {"pitch": -0.10, "neck_p": -1.25, "neck_y": 0.65, "head_y": 0.25, "head_p": -0.75, "chest_y": 0.18, "chest_p": -0.10, "y": -0.60, "gaze": -1.0, "ears": 0.9}], [0.86, {"pitch": -0.12, "neck_p": -1.35, "neck_y": 0.72, "head_y": 0.25, "head_p": -0.80, "chest_y": 0.2, "chest_p": -0.12, "y": -0.70, "gaze": -1.0, "ears": 0.9}],
			[1.18, {"pitch": -0.12, "neck_p": -1.35, "neck_y": -0.80, "head_y": -0.3, "head_p": -0.72, "chest_y": -0.24, "chest_p": -0.12, "y": -0.66, "z": -0.6, "gaze": -1.0}], [1.40, {"pitch": -0.12, "neck_p": -1.35, "neck_y": -0.72, "head_y": -0.2, "head_p": -0.72, "chest_y": -0.2, "chest_p": -0.12, "y": -0.66, "gaze": -1.0}], [1.70, {"pitch": -0.10, "neck_p": -1.25, "neck_y": 0.72, "head_y": 0.3, "head_p": -0.65, "y": -0.55, "z": -0.5, "gaze": -1.0}], [2.0, {"neck_p": -0.4, "neck_y": 0.4, "y": -0.2, "gaze": -0.6}], [2.8, {}]],
		"face": [[0.0, 0.80, 2.4]], "push": [[0.90, 1.18, 4.5, "fwd"], [1.44, 1.7, 4.0, "fwd"]], "hit": [[0.94, 1.24, "head", [0, 5.7, -3.0], 1.75, 44, 1], [0.94, 1.24, "head", [0, 4.6, -2.9], 1.1, 44, 1], [1.46, 1.74, "head", [0, 5.7, -3.0], 1.75, 48, 2], [1.46, 1.74, "head", [0, 4.6, -2.9], 1.1, 48, 2]], "ev": [[0.92, "sound", "beast_swipe"], [1.44, "sound", "beast_swipe"]]},
	{"id": "pollen", "name": "Souffle de pollen", "near": 3.0, "far": 17.0, "arc": 0.7, "cool": 10.0, "weight": 1.0, "dur": 3.4, "warn": 1.05,
		"clip": [[0.70, {"neck_p": 0.38, "head_p": 0.25, "pitch": 0.08, "chest_p": 0.1, "ears": 0.6}], [0.98, {"neck_p": 0.44, "head_p": 0.28, "pitch": 0.10, "chest_p": 0.12, "ears": 0.7}], [1.15, {"neck_p": -0.42, "head_p": 0.0, "jaw": 1.0, "neck_y": 0.30, "z": -0.2, "gaze": -0.5}], [2.15, {"neck_p": -0.40, "head_p": 0.0, "jaw": 1.0, "neck_y": -0.30, "z": -0.2, "gaze": -0.5}], [3.4, {}]],
		"face": [[0.0, 1.0, 2.2]], "ev": [[0.10, "inhale", 1], [1.08, "breath", {"n": 6, "step": 0.17, "speed": 10.5, "dps": 26, "life": 4.6}]]},
	{"id": "ring", "name": "Couronne d’épines", "near": 0.0, "far": 16.0, "arc": 3.2, "cool": 13.0, "weight": 0.9, "dur": 3.6, "warn": 1.45,
		"clip": [[0.85, {"pitch": 0.52, "neck_p": 0.10, "head_p": -0.25, "fl_y": 1.9, "fr_y": 1.7, "fl_z": -0.4, "fr_z": -0.2, "jaw": 0.8, "gaze": -0.5}], [1.20, {"pitch": 0.58, "neck_p": 0.15, "head_p": -0.3, "fl_y": 2.1, "fr_y": 1.95, "fl_z": -0.5, "fr_z": -0.3, "jaw": 1.0, "gaze": -0.5}], [1.44, {"pitch": -0.10, "y": -0.45, "neck_p": -0.35}], [2.1, {"y": -0.32, "neck_p": -0.3}], [3.6, {}]],
		"face": [[0.0, 0.9, 1.6]], "hit": [[1.36, 1.52, "chest", [0, 0.9, -1.2], 2.2, 56, 2]], "ev": [[0.1, "sound", "beast_roar"], [1.45, "wave", {"at": [0, 0, -1.2], "reach": 17.0, "damage": 40, "knock": 2}], [1.5, "thorns", {"rings": [5.0, 9.0, 13.0], "step": 0.42, "damage": 38}]]},
	{"id": "seeds", "name": "Graines errantes", "near": 8.0, "far": 45.0, "arc": 3.2, "cool": 14.0, "weight": 1.1, "dur": 3.0, "warn": 1.5, "part": "flowers",
		"clip": [[0.60, {"neck_p": 0.40, "head_p": 0.2, "chest_p": 0.08, "y": -0.1, "ears": 0.5}], [1.4, {"neck_p": 0.46, "head_p": 0.25, "chest_p": 0.1, "roll": 0.06}], [1.7, {"neck_p": 0.40, "head_p": 0.2, "roll": -0.06}], [3.0, {}]],
		"face": [[0.0, 2.0, 1.2]], "ev": [[0.3, "bloom", 1], [0.9, "seeds", 6]]},
]

const VOUIVRE := [
	{"id": "dive", "name": "Piqué", "air": true, "near": 10.0, "far": 60.0, "arc": 3.2, "cool": 9.0, "weight": 1.4, "dur": 4.6, "warn": 1.75, "script": "dive",
		"clip": [[0.6, {"pitch": 0.35, "neck_p": -0.45, "jaw": 0.8, "tail_p": 0.4}], [1.2, {"pitch": 0.30, "neck_p": -0.5, "jaw": 1.0, "tail_p": 0.5}], [1.5, {"fold": 0.95, "neck_p": 0.0, "jaw": 0.4}], [2.3, {"fold": 0.8, "jaw": 0.7}], [2.8, {"fold": 0.0, "pitch": 0.2, "wing_p": 0.2}], [4.6, {}]],
		"ev": [[0.15, "sound", "dive_screech"]]},
	{"id": "storm", "name": "Boules d’orage", "air": true, "near": 8.0, "far": 55.0, "arc": 3.2, "cool": 7.0, "weight": 1.2, "dur": 3.0, "warn": 1.1, "script": "hover",
		"clip": [[0.6, {"neck_p": 0.45, "head_p": 0.1, "jaw": 0.5, "pitch": 0.2}], [1.0, {"neck_p": 0.50, "head_p": 0.1, "jaw": 0.8, "pitch": 0.25}], [1.15, {"neck_p": -0.2, "jaw": 1.0}], [2.0, {"neck_p": -0.15, "jaw": 0.9}], [3.0, {}]],
		"ev": [[0.1, "charge", 1.0], [1.12, "balls", {"n": 3, "step": 0.38, "speed": 13.0, "homing": 7.5, "damage": 40}]]},
	{"id": "strafe", "name": "Orage rasant", "air": true, "near": 12.0, "far": 60.0, "arc": 3.2, "cool": 13.0, "weight": 1.1, "dur": 5.0, "warn": 2.0, "script": "strafe",
		"clip": [[0.7, {"neck_p": 0.3, "jaw": 0.7, "pitch": 0.15}], [1.3, {"neck_p": -0.2, "jaw": 0.8}], [3.8, {"neck_p": -0.2, "jaw": 0.6}], [5.0, {}]],
		"ev": [[0.1, "charge", 1.2], [0.2, "sound", "beast_roar"]]},
	{"id": "gust", "name": "Bourrasque", "ground": true, "near": 0.0, "far": 12.0, "arc": 1.0, "cool": 8.0, "weight": 1.0, "dur": 3.1, "warn": 1.1, "part": "wing",
		"clip": [[0.6, {"pitch": 0.42, "neck_p": -0.1, "y": 0.25, "jaw": 0.8, "tail_p": 0.3}], [1.0, {"pitch": 0.46, "neck_p": -0.1, "y": 0.30, "jaw": 1.0}], [1.8, {"pitch": 0.36, "y": 0.20, "jaw": 0.6}], [2.3, {"y": -0.1}], [3.1, {}]],
		"face": [[0.0, 0.55, 2.0]], "ev": [[0.05, "spread", [0.1, 2.05]], [1.0, "gust", {"reach": 11.5, "damage": 18}], [1.72, "gust", {"reach": 11.5, "damage": 18}]]},
	{"id": "bite", "name": "Morsure", "ground": true, "near": 0.0, "far": 8.0, "arc": 0.9, "cool": 2.6, "weight": 1.3, "dur": 1.95, "warn": 0.75,
		"clip": [[0.50, {"neck_p": 0.55, "head_p": -0.35, "z": 0.35, "y": -0.12, "jaw": 0.6}], [0.68, {"neck_p": 0.60, "head_p": -0.4, "z": 0.40, "y": -0.16, "jaw": 1.0}], [0.88, {"neck_p": -0.40, "head_p": 0.25, "z": -0.75, "jaw": 1.0, "gaze": -0.3}], [0.98, {"neck_p": -0.35, "head_p": 0.2, "z": -0.65, "jaw": 0.0, "gaze": -0.3}], [1.25, {"neck_y": 0.2, "head_r": 0.3}], [1.95, {}]],
		"face": [[0.0, 0.66, 3.6]], "push": [[0.70, 0.92, 9.0, "fwd"]], "hit": [[0.74, 1.0, "head", [0, 3.2, -3.4], 1.0, 44, 1]], "ev": [[0.1, "sound", "beast_flinch"], [0.94, "sound", "beast_bite"]]},
	{"id": "whip", "name": "Fouet de queue", "ground": true, "near": 0.0, "far": 6.6, "arc": 3.2, "cool": 5.0, "weight": 1.0, "dur": 2.4, "warn": 0.95,
		"clip": [[0.65, {"yaw": 0.25, "chest_y": 0.3, "neck_y": -0.5, "tail_y": -1.8, "y": -0.25}], [0.85, {"yaw": 0.28, "chest_y": 0.32, "neck_y": -0.5, "tail_y": -2.1, "y": -0.3}], [1.12, {"tail_y": 2.4, "y": -0.3, "jaw": 0.5}], [1.45, {"tail_y": 1.5, "y": -0.2}], [2.4, {}]],
		"spin": [[0.88, 1.36, -4.6]], "hit": [[0.90, 1.40, "tail5", [0, 1.6, 5.2], 1.15, 42, 1], [0.90, 1.40, "tail3", [0, 1.55, 3.6], 0.8, 34, 1]], "ev": [[0.88, "sound", "beast_swipe"]]},
	{"id": "arc", "name": "Arc foudroyant", "ground": true, "near": 5.0, "far": 34.0, "arc": 1.0, "cool": 13.0, "weight": 1.0, "dur": 3.0, "warn": 1.25,
		"clip": [[0.7, {"neck_p": 0.55, "head_p": 0.1, "jaw": 0.4, "y": -0.1}], [1.05, {"neck_p": 0.60, "head_p": 0.15, "jaw": 0.7}], [1.25, {"neck_p": -0.55, "head_p": -0.1, "jaw": 1.0, "y": -0.2}], [2.0, {"neck_p": -0.45, "jaw": 0.8}], [3.0, {}]],
		"face": [[0.0, 1.1, 2.6]], "ev": [[0.1, "charge", 1.2], [0.75, "line", {"kind": "bolt", "n": 7, "gap": 3.2, "r": 1.9, "delay": 0.75, "step": 0.09, "damage": 38, "knock": 1}]]},
]

const MANGE_PIERRE := [
	{"id": "burrow", "name": "Fouissement", "near": 7.0, "far": 50.0, "arc": 3.2, "cool": 15.0, "weight": 1.6, "dur": 9.0, "warn": 4.0, "script": "burrow",
		"clip": [[0.5, {"pitch": -0.22, "neck_p": -0.4, "fl_y": 0.7, "fl_z": -0.4, "mand": 0.5}], [0.8, {"pitch": -0.28, "neck_p": -0.5, "fr_y": 0.7, "fr_z": -0.4, "mand": 0.5}], [1.1, {"pitch": -0.36, "neck_p": -0.5, "fl_y": 0.7, "fl_z": -0.4, "mand": 0.4}], [1.6, {"pitch": -0.45, "neck_p": -0.4}], [2.0, {"pitch": -0.2}], [9.0, {"pitch": -0.2}]],
		"ev": [[0.1, "sound", "burrow"], [0.45, "dig", 1], [0.75, "dig", 1], [1.05, "dig", 1]]},
	{"id": "slam", "name": "Coup de pelle", "near": 0.0, "far": 7.5, "arc": 0.9, "cool": 3.2, "weight": 1.3, "dur": 2.6, "warn": 1.0,
		"clip": [[0.70, {"pitch": 0.26, "roll": 0.20, "fr_y": 1.75, "fr_z": -0.45, "fr_x": 0.2, "neck_y": -0.2, "mand": 0.35, "jaw": 0.6}], [0.88, {"pitch": 0.30, "roll": 0.24, "fr_y": 1.95, "fr_z": -0.55, "fr_x": 0.2, "neck_y": -0.2, "mand": 0.4, "jaw": 0.8}], [1.04, {"pitch": -0.06, "roll": -0.10, "fr_y": 0.0, "fr_z": -0.75, "y": -0.15, "mand": 0.1}], [1.5, {"fr_z": -0.6, "y": -0.12}], [2.6, {}]],
		"face": [[0.0, 0.8, 2.0]], "push": [[0.90, 1.06, 5.0, "fwd"]], "hit": [[0.94, 1.12, "f_to_r", [1.2, 0.2, -2.7], 1.5, 56, 2]], "ev": [[0.08, "sound", "beast_flinch"], [1.04, "line", {"kind": "rock", "n": 6, "gap": 2.6, "r": 1.6, "delay": 0.28, "step": 0.13, "damage": 36, "knock": 1, "from": 4.5}], [1.04, "slam", 1.0]]},
	{"id": "hurl", "name": "Jet de dalle", "near": 9.0, "far": 42.0, "arc": 0.8, "cool": 6.0, "weight": 1.2, "dur": 3.0, "warn": 1.35,
		"clip": [[0.50, {"pitch": -0.16, "neck_p": -0.45, "mand": 0.65, "jaw": 0.5, "y": -0.1}], [0.80, {"pitch": -0.18, "neck_p": -0.55, "mand": 0.05, "y": -0.16, "head_r": 0.25}], [1.15, {"pitch": 0.10, "neck_p": 0.1, "neck_y": 0.35, "mand": 0.05, "head_r": 0.2}], [1.36, {"pitch": 0.24, "neck_p": 0.5, "neck_y": -0.1, "mand": 0.7, "jaw": 0.8}], [1.8, {"neck_p": 0.3, "mand": 0.5}], [3.0, {}]],
		"face": [[0.0, 1.2, 2.2]], "ev": [[0.5, "dig", 0], [0.78, "grab", 1], [1.32, "hurl", 1]]},
	{"id": "clamp", "name": "Étau", "near": 4.0, "far": 15.0, "arc": 0.7, "cool": 5.0, "weight": 1.2, "dur": 2.9, "warn": 1.05,
		"clip": [[0.60, {"mand": 0.85, "jaw": 0.9, "z": 0.40, "y": -0.14, "neck_p": 0.1}], [0.95, {"mand": 0.95, "jaw": 1.0, "z": 0.50, "y": -0.20, "neck_p": 0.12}], [1.40, {"mand": 0.95, "jaw": 1.0, "z": -0.40, "neck_p": 0.0}], [1.52, {"mand": -0.10, "jaw": 0.1, "z": -0.45}], [1.9, {"mand": 0.0, "head_r": 0.2}], [2.9, {}]],
		"face": [[0.0, 0.95, 2.6], [1.0, 1.4, 0.7]], "push": [[1.0, 1.48, 15.0, "fwd"]], "hit": [[1.10, 1.56, "head", [0, 1.0, -3.8], 1.20, 60, 2]], "ev": [[0.1, "sound", "beast_charge"], [1.48, "sound", "beast_bite"]]},
	{"id": "shake", "name": "Ébrouement", "near": 0.0, "far": 8.0, "arc": 3.2, "cool": 9.0, "weight": 1.0, "dur": 3.0, "warn": 1.1, "part": "shell",
		"clip": [[0.55, {"y": -0.35, "neck_p": -0.3}], [0.90, {"y": -0.42, "neck_p": -0.35}], [1.05, {"y": -0.1, "roll": 0.26}], [1.20, {"y": -0.1, "roll": -0.26}], [1.35, {"y": -0.1, "roll": 0.24}], [1.50, {"y": -0.1, "roll": -0.2}], [1.8, {"y": -0.2}], [3.0, {}]],
		"ev": [[0.08, "sound", "beast_flinch"], [0.3, "rain", {"kind": "rock", "n": 12, "r": 1.5, "around": 5.2, "delay": 0.85, "step": 0.03, "damage": 38, "knock": 1}], [1.05, "shed", 1.0]]},
	{"id": "quake", "name": "Séisme", "near": 0.0, "far": 24.0, "arc": 3.2, "cool": 16.0, "weight": 1.0, "dur": 4.2, "warn": 1.3, "rage": true,
		"clip": [[0.70, {"pitch": 0.38, "fl_y": 1.5, "fr_y": 1.4, "jaw": 1.0, "mand": 0.6}], [1.08, {"pitch": 0.42, "fl_y": 1.7, "fr_y": 1.6, "jaw": 1.0, "mand": 0.7}], [1.26, {"pitch": -0.05, "y": -0.25}], [1.85, {"pitch": 0.38, "fl_y": 1.5, "fr_y": 1.5, "jaw": 0.8}], [2.24, {"pitch": -0.05, "y": -0.28}], [2.8, {"y": -0.2, "jaw": 0.5}], [4.2, {}]],
		"face": [[0.0, 0.9, 1.5]], "hit": [[1.18, 1.32, "chest", [0, 0.8, -1.8], 2.3, 54, 2], [2.16, 2.30, "chest", [0, 0.8, -1.8], 2.3, 54, 2]], "ev": [[0.05, "sound", "beast_roar"], [1.27, "wave", {"at": [0, 0, -2.0], "reach": 16.0, "damage": 38, "knock": 2}], [2.25, "wave", {"at": [0, 0, -2.0], "reach": 20.0, "damage": 38, "knock": 2}]]},
]

const PORTE_EPAVE := [
	{"id": "mow", "name": "Fauchage", "near": 0.0, "far": 8.0, "arc": 1.1, "cool": 3.2, "weight": 1.4, "dur": 2.55, "warn": 1.05,
		"clip": [[0.60, {"yaw": -0.34, "chest_y": -0.16, "cr_x": 0.42, "cr_y": 0.25, "cr_z": 0.62, "cr_w": -1.15, "cr_o": 0.75, "cl_y": 0.35, "cl_z": -0.10, "y": -0.12, "ears": 0.5}], [0.94, {"yaw": -0.42, "chest_y": -0.18, "cr_x": 0.45, "cr_y": 0.10, "cr_z": 0.70, "cr_w": -1.32, "cr_o": 0.90, "cl_y": 0.40, "y": -0.20, "ears": 0.7}],
			[1.24, {"yaw": 0.44, "chest_y": 0.20, "cr_x": -0.70, "cr_y": -0.22, "cr_z": -0.42, "cr_w": 1.00, "cr_o": 0.55, "cl_z": 0.45, "cl_y": -0.05, "y": -0.14, "z": -0.30, "ears": 0.2}], [1.55, {"yaw": 0.36, "chest_y": 0.14, "cr_x": -0.60, "cr_y": -0.30, "cr_z": -0.20, "cr_w": 0.95, "cr_o": 0.20, "cl_z": 0.40, "y": -0.16}], [2.55, {}]],
		"face": [[0.0, 0.92, 2.2]], "push": [[0.96, 1.26, 4.6, "fwd"]], "hit": [[1.00, 1.34, "cl_ha_r", [0.97, 1.10, -3.65], 1.15, 46, 1], [1.00, 1.34, "cl_ha_r", [1.40, 1.15, -2.70], 0.95, 46, 1]],
		"ev": [[0.08, "sound", "beast_flinch"], [1.00, "sound", "beast_swipe"], [1.10, "scoop", 0.8]]},
	{"id": "pound", "name": "Coup de masse", "near": 0.0, "far": 9.5, "arc": 0.8, "cool": 6.5, "weight": 1.2, "dur": 3.1, "warn": 1.28,
		"clip": [[0.60, {"pitch": 0.14, "cr_y": 1.15, "cr_z": 0.30, "cr_x": -0.10, "cr_p": 0.75, "cr_o": 0.25, "cl_x": -0.25, "cl_y": 0.05, "chest_p": 0.10, "gaze": -0.3}], [1.08, {"pitch": 0.20, "y": 0.10, "cr_y": 1.55, "cr_z": 0.38, "cr_x": -0.20, "cr_p": 1.10, "cr_o": 0.05, "cl_x": -0.30, "chest_p": 0.14, "gaze": -0.3}],
			[1.27, {"pitch": -0.12, "y": -0.34, "cr_y": -0.82, "cr_z": -0.62, "cr_x": -0.45, "cr_p": -0.16, "cr_o": 0.0, "z": -0.30, "cl_x": -0.20}], [1.95, {"pitch": -0.08, "y": -0.30, "cr_y": -0.80, "cr_z": -0.55, "cr_x": -0.45, "cr_p": -0.14, "z": -0.20}], [3.1, {}]],
		"face": [[0.0, 1.02, 1.9]], "push": [[1.12, 1.30, 5.5, "fwd"]], "hit": [[1.18, 1.36, "cl_ha_r", [0.97, 1.10, -3.65], 1.35, 58, 2], [1.18, 1.36, "cl_ha_r", [1.40, 1.15, -2.70], 1.0, 58, 2]],
		"ev": [[0.10, "sound", "beast_charge"], [1.29, "smash", {"reach": 11.0, "damage": 32, "knock": 2}]]},
	{"id": "sling", "name": "Jet de sable", "near": 8.0, "far": 34.0, "arc": 0.8, "cool": 6.0, "weight": 1.2, "dur": 2.7, "warn": 1.15,
		"clip": [[0.45, {"y": -0.34, "pitch": -0.12, "cr_y": -0.72, "cr_z": 0.15, "cr_x": 0.10, "cr_p": -0.45, "cr_o": 0.9, "cl_y": -0.70, "cl_p": -0.4, "ears": 0.5}], [0.92, {"y": -0.40, "pitch": -0.14, "cr_y": -0.78, "cr_z": 0.55, "cr_x": 0.15, "cr_p": -0.55, "cr_w": -0.35, "cr_o": 0.15, "cl_y": -0.72, "cl_z": 0.2, "cl_p": -0.4, "ears": 0.6}],
			[1.18, {"y": 0.04, "pitch": 0.14, "cr_y": 0.95, "cr_z": -0.55, "cr_x": -0.25, "cr_p": 0.95, "cr_w": 0.15, "cr_o": 1.0, "cl_y": 0.45, "cl_z": -0.2, "cl_p": 0.6}], [1.6, {"cr_y": 0.75, "cr_z": -0.35, "cr_p": 0.70, "cr_o": 0.9, "cl_y": 0.3}], [2.7, {}]],
		"face": [[0.0, 1.05, 2.4]], "ev": [[0.42, "scoop", 0.6], [0.80, "scoop", 0.8], [1.12, "sling", 6]]},
	{"id": "geyser", "name": "Jets d’écume", "near": 6.0, "far": 42.0, "arc": 3.2, "cool": 9.0, "weight": 1.1, "dur": 3.5, "warn": 1.75, "part": "shell",
		"clip": [[0.55, {"y": -0.46, "ho_p": 0.10, "cr_y": -0.10, "cr_x": -0.15, "cl_y": -0.15, "ears": -0.4, "lid": 0.3}], [0.80, {"y": 0.30, "ho_p": -0.42, "ho_z": 0.12, "pitch": 0.16, "cr_y": 0.55, "cr_o": 0.7, "cl_y": 0.5, "ears": 0.9}], [1.15, {"y": -0.24, "ho_p": 0.02, "ears": 0.4}], [1.40, {"y": 0.26, "ho_p": -0.40, "ho_z": 0.12, "pitch": 0.14, "cr_y": 0.45, "cr_o": 0.7, "cl_y": 0.4, "ears": 0.9}], [2.2, {"y": -0.10, "ho_p": -0.06}], [3.5, {}]],
		"face": [[0.0, 1.6, 1.4]], "ev": [[0.10, "sound", "beast_flinch"], [0.68, "spout", 1.0], [0.72, "rain", {"kind": "water", "n": 7, "r": 1.9, "spread": 5.5, "delay": 1.05, "step": 0.20, "damage": 34, "chase": true, "knock": 1}], [1.30, "spout", 0.8]]},
	{"id": "tumble", "name": "Roulade d’épave", "near": 7.0, "far": 24.0, "arc": 3.2, "cool": 13.0, "weight": 1.4, "dur": 5.6, "warn": 1.35, "script": "tumble", "part": "shell",
		"clip": [], "ev": [[0.05, "sound", "beast_charge"]]},
	{"id": "bunker", "name": "Retranchement", "near": 0.0, "far": 13.0, "arc": 3.2, "cool": 24.0, "weight": 0.8, "dur": 7.5, "warn": 5.0, "script": "bunker", "part": "shell",
		"clip": [], "ev": [[0.05, "sound", "beast_flinch"]]},
	{"id": "nip", "name": "Tenaille", "near": 3.0, "far": 12.5, "arc": 1.1, "cool": 5.0, "weight": 1.2, "dur": 2.6, "warn": 1.12, "part": "pincer",
		"clip": [[0.40, {"y": -0.16, "cr_z": 0.35, "cr_y": 0.20, "cr_o": 0.7, "cl_y": 0.4, "ears": 0.7}], [0.96, {"y": -0.22, "cr_z": 0.62, "cr_x": 0.05, "cr_y": 0.10, "cr_o": 1.05, "cl_y": 0.4, "z": 0.25, "ears": 0.9}], [1.24, {"y": -0.12, "cr_z": -0.62, "cr_x": -0.42, "cr_y": -0.10, "cr_w": 0.12, "cr_o": 1.05, "z": -0.55, "cl_z": 0.4}],
			[1.34, {"cr_z": -0.60, "cr_x": -0.42, "cr_y": -0.05, "cr_w": 0.12, "cr_o": -0.08, "z": -0.50, "cl_z": 0.4}], [1.60, {"cr_z": -0.25, "cr_y": 0.30, "cr_t": 0.3, "cr_o": -0.05, "z": -0.2}], [2.6, {}]],
		"face": [[0.0, 1.06, 4.2]], "push": [[0.35, 0.80, 7.5, "side"], [1.02, 1.32, 14.0, "fwd"]], "hit": [[1.06, 1.38, "cl_ha_r", [0.97, 1.10, -3.65], 1.05, 52, 1]], "ev": [[0.35, "sound", "beast_swipe"], [1.30, "sound", "beast_bite"]]},
	{"id": "surf", "name": "Ressac", "near": 0.0, "far": 22.0, "arc": 3.2, "cool": 16.0, "weight": 1.1, "dur": 4.3, "warn": 1.35, "rage": true,
		"clip": [[0.70, {"pitch": 0.24, "y": 0.34, "cr_y": 1.10, "cr_z": 0.2, "cr_p": 0.8, "cr_o": 0.8, "cl_y": 0.7, "cl_p": 0.5, "ears": 1.0}], [1.12, {"pitch": 0.28, "y": 0.42, "cr_y": 1.35, "cr_z": 0.3, "cr_p": 1.0, "cr_o": 1.0, "cl_y": 0.9, "cl_p": 0.6, "ears": 1.0}], [1.34, {"pitch": -0.05, "y": -0.72, "cr_y": -0.30, "cl_y": -0.3, "ho_y": -0.15}],
			[2.00, {"pitch": 0.22, "y": 0.36, "cr_y": 1.10, "cr_z": 0.2, "cr_p": 0.8, "cr_o": 0.8, "cl_y": 0.7}], [2.34, {"pitch": -0.05, "y": -0.76, "cr_y": -0.35, "cl_y": -0.3, "ho_y": -0.15}], [3.0, {"y": -0.45}], [4.3, {}]],
		"face": [[0.0, 1.0, 1.6]], "hit": [[1.26, 1.42, "chest", [0, 0.9, -0.6], 2.4, 50, 2], [2.26, 2.42, "chest", [0, 0.9, -0.6], 2.4, 50, 2]],
		"ev": [[0.05, "sound", "beast_roar"], [1.34, "surge", {"reach": 15.0, "damage": 36, "knock": 2}], [2.34, "surge", {"reach": 20.0, "damage": 36, "knock": 2}]]},
]

const BRAISARD := [
	{"id": "snap", "name": "Happement", "near": 0.0, "far": 8.5, "arc": 0.8, "cool": 2.8, "weight": 1.3, "dur": 2.3, "warn": 0.95,
		"clip": [[0.50, {"z": 0.45, "y": -0.16, "neck_y": 0.30, "head_y": 0.15, "jaw": 0.25, "ears": 0.5, "tail_y": -0.5}], [0.88, {"z": 0.62, "y": -0.22, "neck_y": 0.40, "head_y": 0.20, "neck_p": -0.06, "jaw": 0.55, "ears": 0.9, "tail_y": -0.7}], [1.06, {"z": -0.75, "neck_y": -0.12, "neck_p": 0.14, "jaw": 1.0, "ears": 0.9, "tail_y": 0.5}], [1.15, {"z": -0.62, "neck_p": 0.06, "jaw": 0.0, "head_r": 0.30}], [1.45, {"z": -0.3, "neck_y": 0.28, "head_r": -0.28, "jaw": 0.1}], [2.3, {}]],
		"face": [[0.0, 0.86, 2.8]], "push": [[0.90, 1.12, 13.0, "fwd"]], "hit": [[0.94, 1.18, "head", [0, 0.9, -3.55], 1.10, 46, 1]], "ev": [[0.08, "sound", "beast_flinch"], [1.12, "sound", "beast_bite"], [1.12, "sparks", 0.8]]},
	{"id": "hammer", "name": "Queue marteau", "near": 0.0, "far": 9.5, "arc": 3.2, "cool": 6.0, "weight": 1.2, "dur": 3.6, "warn": 1.42, "script": "hammer", "part": "tail",
		"clip": [], "ev": [[0.08, "sound", "beast_charge"]]},
	{"id": "breath", "name": "Souffle ardent", "near": 3.5, "far": 16.0, "arc": 0.9, "cool": 10.0, "weight": 1.2, "dur": 4.2, "warn": 1.45, "script": "breath",
		"clip": [], "ev": [[0.08, "inhale", 1]]},
	{"id": "trail", "name": "Traînées de braises", "near": 8.0, "far": 34.0, "arc": 0.7, "cool": 9.0, "weight": 1.2, "dur": 4.0, "warn": 1.25, "chain": 0.4,
		"clip": [[0.45, {"y": -0.18, "neck_p": -0.10, "z": 0.30, "ears": 0.6, "chest_y": 0.16, "tail_y": -0.7}], [0.85, {"y": -0.22, "neck_p": -0.12, "z": 0.45, "ears": 0.9, "chest_y": -0.16, "tail_y": 0.7}], [1.20, {"y": -0.26, "neck_p": -0.12, "z": 0.55, "ears": 1.0, "jaw": 0.4}], [1.50, {"y": -0.14, "jaw": 0.8, "chest_y": 0.20, "neck_y": -0.16, "tail_y": -0.9}], [1.85, {"y": -0.14, "jaw": 0.8, "chest_y": -0.20, "neck_y": 0.16, "tail_y": 0.9}], [2.20, {"y": -0.14, "jaw": 0.8, "chest_y": 0.20, "neck_y": -0.16, "tail_y": -0.9}],
			[2.55, {"y": -0.14, "jaw": 0.8, "chest_y": -0.16, "neck_y": 0.14, "tail_y": 0.9}], [2.90, {"pitch": 0.08, "neck_p": 0.18, "jaw": 0.6, "y": -0.16, "tail_y": -1.2}], [4.0, {}]],
		"face": [[0.0, 1.15, 2.2], [1.2, 2.5, 0.42]], "push": [[1.25, 2.65, 15.5, "fwd"], [2.65, 3.05, 4.5, "fwd"]], "hit": [[1.28, 2.85, "head", [0, 0.95, -3.4], 1.15, 52, 2], [1.28, 2.85, "chest", [0, 1.0, -0.8], 1.25, 48, 2]],
		"ev": [[0.05, "sound", "beast_charge"], [0.60, "paw", 0], [1.00, "paw", 1], [1.25, "crash_on", 1.5], [1.26, "trail", 1.45], [2.72, "skid", 0.8]]},
	{"id": "plunge", "name": "Plongeon dans le laitier", "near": 6.0, "far": 40.0, "arc": 3.2, "cool": 19.0, "weight": 1.4, "dur": 11.0, "warn": 2.4, "script": "plunge",
		"clip": [], "ev": [[0.05, "sound", "beast_roar"]]},
	{"id": "spew", "name": "Pluie de laitier", "near": 9.0, "far": 44.0, "arc": 1.3, "cool": 8.0, "weight": 1.1, "dur": 3.4, "warn": 1.9,
		"clip": [[0.55, {"y": -0.20, "neck_p": -0.16, "jaw": 0.1, "ears": 0.4}], [0.95, {"pitch": 0.24, "neck_p": 0.30, "head_p": 0.25, "jaw": 0.4, "ears": 1.0, "fl_y": 0.1}], [1.15, {"pitch": 0.28, "neck_p": 0.36, "head_p": 0.32, "jaw": 1.0, "ears": 1.0, "z": 0.25}], [1.45, {"pitch": 0.24, "neck_p": 0.30, "head_p": 0.26, "jaw": 1.0, "ears": 1.0, "z": 0.0}], [1.75, {"pitch": 0.26, "neck_p": 0.34, "head_p": 0.30, "jaw": 1.0, "ears": 1.0, "z": 0.2}], [2.2, {"neck_p": 0.05, "jaw": 0.4}], [3.4, {}]],
		"face": [[0.0, 1.0, 1.8]], "ev": [[0.10, "inhale", 1], [0.45, "stoke", 1.4], [1.10, "spew", {"n": 8, "damage": 34}]]},
	{"id": "fournaise", "name": "Fournaise", "near": 0.0, "far": 20.0, "arc": 3.2, "cool": 18.0, "weight": 1.2, "dur": 4.8, "warn": 1.75, "rage": true,
		"clip": [[0.60, {"y": -0.36, "neck_p": -0.12, "tail_y": 1.4, "neck_y": 0.35, "ears": 0.4}], [1.55, {"y": -0.46, "neck_p": -0.14, "tail_y": 2.0, "neck_y": 0.50, "chest_y": 0.14, "ears": 1.0}], [1.78, {"y": 0.22, "pitch": 0.12, "neck_p": 0.40, "head_p": 0.25, "jaw": 1.0, "tail_y": -0.6, "tail_p": -0.9, "ears": 1.2}], [2.5, {"y": 0.10, "neck_p": 0.32, "jaw": 1.0, "ears": 1.0, "tail_p": -0.6}], [3.1, {"y": -0.34, "neck_p": -0.16, "jaw": 0.5, "ears": -0.2}], [4.2, {"y": -0.30, "neck_p": -0.14, "jaw": 0.4, "ears": -0.2}], [4.8, {}]],
		"face": [[0.0, 0.8, 1.2]], "hit": [[1.70, 1.92, "chest", [0, 0.9, -0.6], 2.7, 56, 2]], "ev": [[0.05, "sound", "beast_charge"], [0.10, "stoke", 1.8], [1.74, "fournaise", {"reach": 16.0, "damage": 40}], [2.95, "spent", 2.4]]},
]

const SAUTEUR := [
	{"id": "leap", "name": "Bond", "near": 1.6, "far": 8.0, "arc": 0.7, "cool": 2.6, "weight": 1.0, "dur": 1.7, "warn": 0.75,
		"clip": [[0.40, {"y": -0.09, "pitch": 0.20, "jaw": 0.3}], [0.55, {"y": -0.10, "pitch": 0.24, "jaw": 0.4}], [0.68, {"pitch": 0.35, "jaw": 1.0, "hl_z": 0.30, "hr_z": 0.30, "fl_y": 0.05, "fr_y": 0.05}], [0.95, {"pitch": -0.15, "jaw": 1.0, "hl_z": 0.2, "hr_z": 0.2}], [1.08, {"y": -0.10}], [1.7, {}]],
		"face": [[0.0, 0.5, 7.0]], "push": [[0.58, 1.02, 0.0, "leap"]], "hit": [[0.72, 1.04, "head", [0, 0.4, -0.4], 0.42, 12, 0]], "ev": [[0.05, "sound", "critter_chirp"]]},
]

const GLANEUR := [
	{"id": "peck", "name": "Coup de bec", "near": 0.0, "far": 2.4, "arc": 0.7, "cool": 1.8, "weight": 1.0, "dur": 1.2, "warn": 0.45,
		"clip": [[0.32, {"neck_p": 0.5, "head_p": -0.4, "z": 0.12}], [0.48, {"neck_p": -0.7, "head_p": -0.1, "z": -0.30, "jaw": 0.8}], [0.7, {"neck_p": -0.3}], [1.2, {}]],
		"face": [[0.0, 0.4, 7.0]], "push": [[0.38, 0.52, 4.0, "fwd"]], "hit": [[0.40, 0.60, "head", [0, 1.42, -0.9], 0.42, 9, 0]], "ev": [[0.05, "sound", "critter_chirp"]]},
]

## Blades wide open, then the whole crab thrown forward and both shears closed.
const PINCEUR := [
	{"id": "nip", "name": "Pincement", "near": 0.0, "far": 4.4, "arc": 0.8, "cool": 2.2, "weight": 1.2, "dur": 1.75, "warn": 0.72,
		"clip": [[0.36, {"y": 0.04, "pitch": 0.12, "z": 0.14, "cr_y": 0.17, "cl_y": 0.17, "cr_z": 0.22, "cl_z": 0.22, "cr_x": 0.14, "cl_x": -0.14, "cr_o": 0.55, "cl_o": 0.55, "cr_w": -0.35, "cl_w": 0.35, "ears": 0.4}], [0.66, {"y": 0.07, "pitch": 0.17, "z": 0.21, "cr_y": 0.25, "cl_y": 0.25, "cr_z": 0.28, "cl_z": 0.28, "cr_x": 0.19, "cl_x": -0.19, "cr_o": 0.75, "cl_o": 0.75, "cr_w": -0.45, "cl_w": 0.45, "ears": 0.7}],
			[0.84, {"y": -0.07, "pitch": -0.08, "z": -0.17, "cr_z": -0.28, "cl_z": -0.28, "cr_y": -0.03, "cl_y": -0.03, "cr_x": -0.11, "cl_x": 0.11, "cr_o": 0.35, "cl_o": 0.35}], [0.92, {"y": -0.07, "z": -0.14, "cr_z": -0.25, "cl_z": -0.25, "cr_x": -0.14, "cl_x": 0.14, "cr_o": -0.05, "cl_o": -0.05}], [1.15, {"cr_z": -0.08, "cl_z": -0.08}], [1.75, {}]],
		"face": [[0.0, 0.62, 6.0]], "push": [[0.70, 0.94, 9.0, "fwd"]], "hit": [[0.76, 0.98, "cl_ha_r", [0.30, 0.44, -1.30], 0.46, 13, 0], [0.76, 0.98, "cl_ha_l", [-0.30, 0.44, -1.30], 0.46, 13, 0]],
		"ev": [[0.05, "sound", "critter_chirp"], [0.72, "scratch", 0.5], [0.92, "sound", "beast_bite"]]},
	{"id": "flick", "name": "Jet de sable", "near": 4.0, "far": 13.0, "arc": 0.7, "cool": 5.0, "weight": 0.7, "dur": 2.0, "warn": 0.95,
		"clip": [[0.35, {"y": -0.11, "pitch": -0.10, "cr_y": -0.30, "cr_z": 0.03, "cr_o": 0.5, "cl_y": 0.07, "ears": 0.3}], [0.78, {"y": -0.14, "pitch": -0.12, "cr_y": -0.33, "cr_z": 0.19, "cr_o": 0.6, "cl_y": 0.07, "ears": 0.5}], [0.96, {"y": 0.03, "pitch": 0.12, "cr_y": 0.39, "cr_z": -0.14, "cr_p": 0.7, "cr_o": 0.8}], [1.25, {"cr_y": 0.25, "cr_p": 0.4}], [2.0, {}]],
		"face": [[0.0, 0.85, 5.0]], "ev": [[0.05, "sound", "critter_chirp"], [0.40, "scratch", 0.6], [0.70, "scratch", 0.7], [0.94, "flick", 3]]},
]

## A dash along the ground, and the filings that stand up and crackle.
const GRESILLON := [
	{"id": "bite", "name": "Morsure vive", "near": 1.8, "far": 7.0, "arc": 0.6, "cool": 2.6, "weight": 1.2, "dur": 1.7, "warn": 0.70,
		"clip": [[0.34, {"y": -0.10, "z": 0.17, "neck_y": 0.35, "jaw": 0.3, "chest_y": 0.16, "tail_y": -0.6}], [0.62, {"y": -0.15, "z": 0.27, "neck_y": 0.20, "neck_p": 0.15, "jaw": 0.7, "chest_y": 0.10, "tail_y": -0.8}], [0.78, {"y": -0.07, "z": -0.08, "jaw": 1.0, "neck_p": 0.20, "tail_y": 0.5}], [1.00, {"y": -0.07, "jaw": 0.9, "neck_p": 0.12, "tail_y": -0.4}], [1.06, {"jaw": 0.0, "neck_y": -0.3, "tail_y": 0.4}], [1.25, {"neck_y": 0.35}], [1.7, {}]],
		"face": [[0.0, 0.58, 6.5]], "push": [[0.68, 1.02, 13.0, "fwd"]], "hit": [[0.74, 1.06, "head", [0, 0.44, -0.92], 0.52, 13, 0]], "ev": [[0.05, "sound", "critter_chirp"], [0.70, "scratch", 0.6], [1.05, "sound", "beast_bite"]]},
	{"id": "crackle", "name": "Crépitement", "near": 0.0, "far": 3.8, "arc": 3.2, "cool": 6.5, "weight": 1.0, "dur": 2.3, "warn": 1.10,
		"clip": [[0.40, {"y": -0.17, "neck_p": -0.25, "tail_y": 0.9, "chest_p": 0.10}], [1.02, {"y": -0.20, "neck_p": -0.32, "tail_y": 1.3, "chest_p": 0.16, "neck_y": 0.2}], [1.14, {"y": 0.17, "pitch": 0.10, "neck_p": 0.35, "jaw": 1.0, "tail_y": 0.2, "tail_p": -0.5}], [1.45, {"y": 0.07, "neck_p": 0.2, "jaw": 0.6}], [2.3, {}]],
		"face": [[0.0, 0.6, 3.0]], "ev": [[0.05, "sound", "critter_chirp"], [0.10, "bristle", 1.0], [0.55, "bristle", 1.4], [1.12, "crackle", {"reach": 4.4, "damage": 14}]]},
]

## The Porte-Épave drawn into its wheelhouse: the wreck sits on the sand, the great claw bars the door.
const SHUT := {"y": -0.98, "ho_p": -0.56, "ho_r": 0.13, "ho_y": -0.72, "ho_z": -0.50, "fl_x": 1.70, "fr_x": -1.70, "hl_x": 1.60, "hr_x": -1.60, "fl_z": 0.75, "fr_z": 0.75, "hl_z": -0.55, "hr_z": -0.55,
	"cr_x": -0.58, "cr_y": 0.27, "cr_z": 0.75, "cr_w": 1.10, "cr_p": 0.05, "cr_o": 0.05, "cl_x": 0.55, "cl_y": 0.15, "cl_z": 1.25, "lid": 1.0, "ears": 2.1, "gaze": -1.0}

## The same, limbs off the ground, for the tumble; then the pose that announces the burst.
const LOADED := {"y": -1.12, "ho_p": -0.50, "ho_r": 0.13, "ho_y": -0.80, "ho_z": -0.50, "fl_x": 1.60, "fr_x": -1.60, "hl_x": 1.50, "hr_x": -1.50, "fl_z": 0.75, "fr_z": 0.75, "hl_z": -0.55, "hr_z": -0.55,
	"cr_x": -0.50, "cr_y": 0.45, "cr_z": 0.60, "cr_w": 0.90, "cr_p": 0.05, "cr_o": 0.35, "cl_x": 0.50, "cl_y": 0.25, "cl_z": 1.0, "lid": 0.0, "ears": -0.6, "gaze": -0.4}
const BALL := {"y": -0.98, "loose": 1.0, "ho_p": -0.56, "ho_r": 0.13, "ho_y": -0.72, "ho_z": -0.50, "fl_x": 1.75, "fr_x": -1.75, "hl_x": 1.65, "hr_x": -1.65, "fl_y": 0.55, "fr_y": 0.55, "hl_y": 0.55, "hr_y": 0.55, "fl_z": 0.95, "fr_z": 0.95, "hl_z": -0.45, "hr_z": -0.45,
	"cr_x": -0.58, "cr_y": 0.27, "cr_z": 0.75, "cr_w": 1.10, "cr_p": 0.05, "cr_o": 0.05, "cl_x": 0.55, "cl_y": 0.15, "cl_z": 1.25, "lid": 1.0, "ears": 2.1, "gaze": -1.0}
const TUCK := [[0.70, SHUT], [0.95, SHUT], [1.25, BALL], [12.0, BALL]]

## Held poses. h: hip height, so that a creature of any size crouches, sleeps or falls properly.
const POSES := {
	"broussard": {"combat": {"neck_p": -0.12, "y": -0.06, "ears": 0.3}, "sleep": {"y": -0.78, "neck_p": -0.55, "head_p": 0.30, "fl_z": -0.35, "fr_z": -0.25, "hl_z": -0.3, "hr_z": -0.35, "lid": 1.0, "gaze": -1.0, "tail_p": 0.4}, "side": [1.42, -0.62]},
	"verrelame": {"combat": {"y": -0.20, "neck_p": -0.10, "ears": 0.5, "tail_p": -0.2}, "sleep": {"y": -1.26, "neck_p": -1.20, "head_p": 0.95, "fl_z": -0.5, "fr_z": -0.35, "hl_z": -0.35, "hr_z": -0.5, "lid": 1.0, "gaze": -1.0, "tail_y": 1.6, "neck_y": 0.5}, "side": [1.45, -0.86]},
	"couronne": {"combat": {"neck_p": -0.18, "head_p": -0.08, "ears": 0.3}, "sleep": {"y": -1.95, "pitch": 0.05, "neck_p": -1.62, "head_p": 1.20, "neck_y": 0.75, "fl_z": -0.7, "fr_z": -0.5, "hl_z": -0.6, "hr_z": -0.8, "lid": 1.0, "gaze": -1.0}, "side": [1.40, -1.55]},
	"vouivre": {"combat": {"neck_p": 0.18, "head_p": -0.12, "y": -0.08}, "sleep": {"y": -1.30, "neck_p": -1.10, "neck_y": 1.1, "head_p": 0.75, "lid": 1.0, "gaze": -1.0, "tail_y": 1.8}, "dead": {"y": -1.30, "neck_p": -1.25, "head_p": 0.75, "neck_y": 0.35, "fold": 0.0}, "side": [0.95, -0.95]},
	"mange_pierre": {"combat": {"neck_p": 0.06, "mand": 0.18}, "sleep": {"y": -0.62, "neck_p": -0.28, "lid": 1.0, "gaze": -1.0}, "side": [2.55, 0.30]},
	"porte_epave": {"combat": {"y": -0.06, "cr_y": 0.30, "cr_z": 0.12, "cr_o": 0.35, "cr_p": 0.10, "cl_y": 0.15, "cl_o": 0.30, "ears": 0.2}, "sleep": SHUT, "side": [1.10, -0.30]},
	"braisard": {"combat": {"y": -0.05, "ears": 0.30, "tail_p": -0.25}, "sleep": {"y": -0.50, "neck_p": -0.16, "head_p": 0.06, "neck_y": 0.35, "tail_y": 1.9, "lid": 1.0, "gaze": -1.0, "ears": -0.35, "fl_x": -0.10, "fr_x": 0.10, "hl_x": -0.10, "hr_x": 0.10}, "side": [2.70, -0.10]},
	"sauteur": {"combat": {"y": -0.02}, "sleep": {"y": -0.12, "lid": 1.0}, "side": [2.6, 0.0]},
	"glaneur": {"combat": {"neck_p": 0.1}, "sleep": {"y": -0.5, "neck_y": 1.6, "lid": 1.0}, "side": [1.45, -0.62]},
	"pinceur": {"combat": {"y": 0.03, "pitch": 0.04, "cr_y": 0.07, "cl_y": 0.07, "cr_o": 0.30, "cl_o": 0.30}, "sleep": {"y": -0.28, "cr_z": 0.22, "cl_z": 0.22, "cr_x": -0.08, "cl_x": 0.08, "cr_y": -0.25, "cl_y": -0.25, "lid": 1.0, "ears": -0.6}, "side": [2.75, -0.07]},
	"gresillon": {"combat": {"y": -0.08, "neck_p": 0.10}, "sleep": {"y": -0.17, "neck_p": -0.20, "tail_y": 1.4, "neck_y": 0.6, "lid": 1.0}, "side": [2.70, -0.05]},
}

const ROAR_WINGS := [[0.35, {"neck_p": -0.25, "y": -0.16, "jaw": 0.2, "chest_p": -0.08}], [0.85, {"pitch": 0.34, "y": 0.18, "neck_p": 0.10, "head_p": 0.10, "jaw": 1.0, "gaze": -0.7, "tail_p": 0.25}],
	[1.75, {"pitch": 0.32, "y": 0.16, "neck_p": 0.06, "head_p": 0.12, "jaw": 1.0, "gaze": -0.7, "tail_p": 0.25, "neck_y": 0.12}], [2.4, {}]]
const ROAR := [[0.35, {"neck_p": -0.25, "head_p": -0.1, "y": -0.12, "jaw": 0.2, "chest_p": -0.08}], [0.75, {"neck_p": 0.42, "head_p": 0.22, "jaw": 1.0, "chest_p": 0.10, "gaze": -0.8, "ears": 0.9, "mand": 0.8}],
	[1.75, {"neck_p": 0.38, "head_p": 0.18, "jaw": 1.0, "chest_p": 0.10, "gaze": -0.8, "ears": 0.9, "mand": 0.8, "neck_y": 0.12}], [2.3, {}]]


static func of(key: String) -> Array:
	match key:
		"broussard": return BROUSSARD
		"verrelame": return VERRELAME
		"couronne": return COURONNE
		"vouivre": return VOUIVRE
		"mange_pierre": return MANGE_PIERRE
		"porte_epave": return PORTE_EPAVE
		"braisard": return BRAISARD
		"sauteur": return SAUTEUR
		"glaneur": return GLANEUR
		"pinceur": return PINCEUR
		"gresillon": return GRESILLON
	return []


static func find(key: String, id: String) -> Dictionary:
	for m in of(key):
		if m.id == id:
			return m
	return {}
