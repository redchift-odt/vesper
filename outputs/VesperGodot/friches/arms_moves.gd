extends RefCounted
## How each weapon stands, kicks, reloads and is looked at. Everything is written as tracks:
##   gun    [[t, offset (m), turn (degrees)], ...]      movement of the whole weapon
##   left / right  [[t, hold], ...]                     which hold of the model each hand takes
##   parts  {name: [[t, offset, turn], ...]}            movement of one piece from its rest place
##   turns  {name: degrees per shot}, ticks {name: degrees per beat}, beats {name: swing}, pace (beats/s)
##   count  {name: degrees for a whole magazine}
##   swap   moment of the reload when the new magazine is in sight; blow: moment the bellows wake the ember
##   pull, reach   bow: pose at full draw, travel of the string (hip, aiming); spare: hand that leaves first
##   show   {name: [[from, to], ...]}                   moments when a piece is visible
##   elbows [[t, left, right], ...]                     where the elbows go meanwhile (offsets)
## The time goes from 0 to 1. Lengths are real metres in front of the eye.

const NONE := Vector3.ZERO

## Elbows while the weapon turns before the eyes.
const INSPECT := [[0.0, NONE, NONE], [0.14, Vector3(-0.02, -0.10, 0.02), Vector3(-0.10, -0.26, -0.16)], [0.42, Vector3(-0.02, -0.10, 0.02), Vector3(-0.10, -0.26, -0.16)], [0.58, Vector3(0.10, -0.20, 0.10), Vector3(0.02, -0.12, 0.0)], [0.82, Vector3(0.10, -0.20, 0.10), Vector3(0.02, -0.12, 0.0)], [1.0, NONE, NONE]]

const ARMS := {
	"breakwater": {
		"hip": Vector3(0.096, -0.098, -0.314), "turn": Vector3(0.6, 5.2, -3.5), "eye": 0.320,
		"sprint": [Vector3(-0.055, 0.004, 0.015), Vector3(-9.0, 36.0, 12.0)],
		"wall": [Vector3(-0.030, -0.030, 0.090), Vector3(38.0, 14.0, 10.0)],
		"elbows": [Vector3(-0.34, -0.40, -0.02), Vector3(0.30, -0.36, 0.20)],
		"kick": [Vector3(0.10, 0.20, 1.75), Vector3(2.6, 0.5, 0.9)], "spring": Vector2(300.0, 210.0), "damp": 0.58,
		"flash": 1.25,
		"hidden": ["Shell"],
		"shot": {
			"gun": [[0.0, NONE, NONE], [0.30, NONE, NONE], [0.46, Vector3(-0.004, -0.010, 0.020), Vector3(3.5, 1.0, -7.0)], [0.58, Vector3(-0.004, -0.008, 0.016), Vector3(2.0, 0.6, -6.0)], [0.74, Vector3(0.0, 0.003, -0.010), Vector3(-2.0, 0.0, 1.5)], [0.92, NONE, NONE]],
			"parts": {
				"Pump": [[0.30, NONE, NONE], [0.47, Vector3(0, 0, 0.074), NONE], [0.55, Vector3(0, 0, 0.074), NONE], [0.72, NONE, NONE]],
				"Bolt": [[0.33, NONE, NONE], [0.47, Vector3(0, 0, 0.056), NONE], [0.56, Vector3(0, 0, 0.056), NONE], [0.72, NONE, NONE]],
			},
			"eject": 0.46,
		},
		"reload": {
			"gun": [[0.0, NONE, NONE], [0.15, Vector3(-0.050, 0.060, -0.020), Vector3(17.0, 14.0, -44.0)], [0.27, Vector3(-0.052, 0.066, -0.026), Vector3(18.5, 14.0, -46.0)], [0.31, Vector3(-0.050, 0.060, -0.020), Vector3(17.0, 14.0, -45.0)],
				[0.45, Vector3(-0.052, 0.067, -0.026), Vector3(18.5, 14.5, -47.0)], [0.50, Vector3(-0.050, 0.060, -0.020), Vector3(17.0, 14.0, -45.0)], [0.64, Vector3(-0.052, 0.068, -0.028), Vector3(19.0, 15.0, -47.0)], [0.72, Vector3(-0.036, 0.040, -0.012), Vector3(9.0, 8.0, -26.0)],
				[0.82, Vector3(-0.012, 0.004, 0.018), Vector3(4.0, 3.0, -9.0)], [0.88, Vector3(-0.004, 0.006, -0.012), Vector3(-2.5, 0.5, 2.0)], [1.0, NONE, NONE]],
			"left": [[0.02, "fore"], [0.12, "shell"], [0.68, "shell"], [0.765, "fore"]],
			"parts": {
				"Shell": [[0.10, Vector3(-0.10, -0.24, 0.10), Vector3(30, 0, 0)], [0.19, Vector3(-0.004, -0.092, -0.022), Vector3(17, 0, 0)], [0.235, Vector3(0, -0.066, -0.060), Vector3(9, 0, 0)], [0.27, Vector3(0, -0.046, -0.100), NONE],
					[0.32, Vector3(-0.075, -0.180, 0.040), Vector3(30, 0, 0)], [0.385, Vector3(-0.004, -0.092, -0.022), Vector3(17, 0, 0)], [0.42, Vector3(0, -0.066, -0.060), Vector3(9, 0, 0)], [0.45, Vector3(0, -0.046, -0.100), NONE],
					[0.505, Vector3(-0.075, -0.180, 0.040), Vector3(30, 0, 0)], [0.575, Vector3(-0.004, -0.092, -0.022), Vector3(17, 0, 0)], [0.61, Vector3(0, -0.066, -0.060), Vector3(9, 0, 0)], [0.645, Vector3(0, -0.046, -0.100), NONE], [0.70, Vector3(-0.050, -0.120, -0.060), Vector3(12, 0, 0)]],
				"Pump": [[0.775, NONE, NONE], [0.835, Vector3(0, 0, 0.074), NONE], [0.85, Vector3(0, 0, 0.074), NONE], [0.90, NONE, NONE]],
				"Bolt": [[0.775, NONE, NONE], [0.835, Vector3(0, 0, 0.056), NONE], [0.85, Vector3(0, 0, 0.056), NONE], [0.90, NONE, NONE]],
			},
			"show": {"Shell": [[0.10, 0.275], [0.335, 0.455], [0.52, 0.65]]},
		},
		"draw": {"gun": [[0.0, Vector3(0.05, -0.34, 0.10), Vector3(-52, 22, 26)], [0.55, Vector3(-0.006, 0.012, 0.0), Vector3(5, -2, -5)], [0.80, Vector3(0.0, -0.003, 0.0), Vector3(-1, 0, 1)], [1.0, NONE, NONE]]},
		"inspect": {
			"time": 4.4,
			"elbows": INSPECT,
			"gun": [[0.0, NONE, NONE], [0.14, Vector3(-0.115, 0.095, -0.060), Vector3(12, 52, -14)], [0.40, Vector3(-0.118, 0.100, -0.050), Vector3(9, 60, -18)], [0.55, Vector3(-0.075, 0.105, -0.085), Vector3(26, -38, 26)], [0.80, Vector3(-0.070, 0.108, -0.080), Vector3(22, -46, 30)], [0.93, Vector3(0.004, -0.006, 0.0), Vector3(-2, 2, 1)], [1.0, NONE, NONE]],
		},
	},
	"swift": {
		"hip": Vector3(0.096, -0.106, -0.292), "turn": Vector3(0.8, 5.6, -3.0), "eye": 0.250,
		"sprint": [Vector3(-0.045, -0.006, 0.010), Vector3(-7.0, 38.0, 14.0)],
		"wall": [Vector3(-0.030, -0.025, 0.080), Vector3(40.0, 12.0, 10.0)],
		"elbows": [Vector3(-0.33, -0.40, -0.02), Vector3(0.30, -0.38, 0.16)],
		"kick": [Vector3(0.10, 0.05, 0.62), Vector3(0.55, 0.42, 0.75)], "spring": Vector2(620.0, 420.0), "damp": 0.50,
		"flash": 0.80,
		"turns": {"Spool": Vector3(38.0, 0, 0)},
		"shot": {
			"parts": {
				"Bolt": [[0.0, NONE, NONE], [0.22, Vector3(0, 0, -0.026), NONE], [0.62, Vector3(0, 0, 0.034), NONE], [1.0, NONE, NONE]],
				"Needles": [[0.0, NONE, NONE], [0.22, Vector3(0, 0, 0.012), NONE], [0.62, Vector3(0, 0, -0.026), NONE], [1.0, NONE, NONE]],
			},
			"eject": 0.35,
		},
		"reload": {
			"swap": 0.36,
			"gun": [[0.0, NONE, NONE], [0.14, Vector3(-0.044, 0.062, -0.010), Vector3(16.0, 16.0, -30.0)], [0.24, Vector3(-0.046, 0.056, -0.008), Vector3(14.0, 17.0, -32.0)], [0.30, Vector3(-0.044, 0.066, -0.010), Vector3(17.0, 16.0, -31.0)],
				[0.50, Vector3(-0.044, 0.062, -0.012), Vector3(16.0, 16.0, -30.0)], [0.555, Vector3(-0.044, 0.074, -0.014), Vector3(19.0, 16.0, -31.0)], [0.64, Vector3(-0.042, 0.050, -0.004), Vector3(8.0, 20.0, -14.0)], [0.78, Vector3(-0.036, 0.046, 0.014), Vector3(6.0, 21.0, -10.0)],
				[0.83, Vector3(-0.036, 0.046, -0.010), Vector3(3.0, 19.0, -9.0)], [1.0, NONE, NONE]],
			"left": [[0.02, "fore"], [0.14, "mag"], [0.57, "mag"], [0.69, "bolt"], [0.815, "bolt"], [0.93, "fore"]],
			"parts": {
				"Mag": [[0.15, NONE, NONE], [0.20, Vector3(0, -0.018, -0.004), Vector3(-10, 0, 0)], [0.33, Vector3(-0.110, -0.300, 0.080), Vector3(-34, 0, 24)], [0.37, Vector3(-0.110, -0.300, 0.080), Vector3(-34, 0, 24)], [0.485, Vector3(-0.004, -0.040, -0.006), Vector3(-14, 0, 0)], [0.55, NONE, NONE]],
				"Bolt": [[0.69, NONE, NONE], [0.785, Vector3(0, 0, 0.040), NONE], [0.810, Vector3(0, 0, 0.040), NONE], [0.835, Vector3(0, 0, -0.012), NONE], [0.87, NONE, NONE]],
				"Needles": [[0.69, NONE, NONE], [0.785, Vector3(0, 0, -0.026), NONE], [0.810, Vector3(0, 0, -0.026), NONE], [0.835, Vector3(0, 0, 0.012), NONE], [0.87, NONE, NONE]],
			},
		},
		"draw": {"gun": [[0.0, Vector3(0.06, -0.30, 0.10), Vector3(-44, 30, 34)], [0.50, Vector3(-0.006, 0.014, 0.0), Vector3(6, -3, -6)], [0.78, Vector3(0.0, -0.003, 0.0), Vector3(-1, 0, 1)], [1.0, NONE, NONE]]},
		"inspect": {
			"time": 4.2,
			"elbows": INSPECT,
			"gun": [[0.0, NONE, NONE], [0.14, Vector3(-0.095, 0.095, -0.040), Vector3(10, 50, -12)], [0.42, Vector3(-0.100, 0.100, -0.030), Vector3(8, 58, -18)], [0.57, Vector3(-0.060, 0.105, -0.080), Vector3(24, -40, 24)], [0.80, Vector3(-0.056, 0.108, -0.075), Vector3(20, -48, 28)], [0.93, Vector3(0.004, -0.006, 0.0), Vector3(-2, 2, 1)], [1.0, NONE, NONE]],
			"parts": {
				"Bolt": [[0.18, NONE, NONE], [0.22, Vector3(0, 0, -0.028), NONE], [0.27, Vector3(0, 0, 0.034), NONE], [0.32, Vector3(0, 0, -0.028), NONE], [0.37, NONE, NONE]],
				"Needles": [[0.18, NONE, NONE], [0.22, Vector3(0, 0, 0.012), NONE], [0.27, Vector3(0, 0, -0.026), NONE], [0.32, Vector3(0, 0, 0.012), NONE], [0.37, NONE, NONE]],
				"Spool": [[0.18, NONE, NONE], [0.40, NONE, Vector3(120, 0, 0)], [1.0, NONE, Vector3(120, 0, 0)]],
			},
		},
	},
	"watch": {
		"hip": Vector3(0.106, -0.130, -0.330), "turn": Vector3(0.7, 4.8, -3.0), "eye": 0.110,
		"sprint": [Vector3(-0.060, -0.010, 0.030), Vector3(-11.0, 38.0, 12.0)],
		"wall": [Vector3(-0.030, -0.030, 0.100), Vector3(42.0, 14.0, 10.0)],
		"elbows": [Vector3(-0.35, -0.42, -0.06), Vector3(0.30, -0.38, 0.22)],
		"kick": [Vector3(0.06, 0.34, 1.95), Vector3(3.3, 0.35, 0.7)], "spring": Vector2(210.0, 150.0), "damp": 0.66,
		"flash": 1.15,
		"turns": {"GearA": Vector3(72.0, 0, 0), "GearB": Vector3(-135.0, 0, 0), "GearC": Vector3(90.0, 0, 0), "GearD": Vector3(-144.0, 0, 0)},
		"ticks": {"GearA": Vector3(6.0, 0, 0), "GearB": Vector3(-11.2, 0, 0), "GearC": Vector3(7.5, 0, 0), "GearD": Vector3(-12.0, 0, 0)},
		"beats": {"Balance": Vector3(115.0, 0, 0)}, "pace": 2.6,
		"count": {"Hand": Vector3(360.0, 0, 0)},
		"shot": {
			"gun": [[0.0, NONE, NONE], [0.24, NONE, NONE], [0.36, Vector3(-0.004, 0.004, 0.004), Vector3(2.0, 1.5, -5.0)], [0.50, Vector3(-0.004, 0.002, 0.018), Vector3(3.6, 2.0, -7.5)], [0.66, Vector3(-0.002, 0.004, -0.008), Vector3(-0.5, 0.8, -4.0)], [0.78, Vector3(0, -0.004, 0), Vector3(-0.8, 0.0, 1.5)], [0.92, NONE, NONE]],
			"right": [[0.14, "grip"], [0.27, "bolt"], [0.75, "bolt"], [0.90, "grip"]],
			"parts": {"Bolt": [[0.27, NONE, NONE], [0.36, NONE, Vector3(0, 0, 58)], [0.49, Vector3(0, 0, 0.078), Vector3(0, 0, 58)], [0.54, Vector3(0, 0, 0.078), Vector3(0, 0, 58)], [0.66, NONE, Vector3(0, 0, 58)], [0.74, NONE, NONE]]},
			"eject": 0.47,
		},
		"reload": {
			"swap": 0.34,
			"gun": [[0.0, NONE, NONE], [0.12, Vector3(-0.046, 0.066, 0.010), Vector3(15.0, 18.0, -34.0)], [0.20, Vector3(-0.046, 0.060, 0.012), Vector3(13.0, 18.0, -35.0)], [0.26, Vector3(-0.046, 0.068, 0.010), Vector3(16.0, 18.0, -34.0)], [0.46, Vector3(-0.046, 0.066, 0.008), Vector3(15.0, 18.0, -34.0)],
				[0.52, Vector3(-0.046, 0.078, 0.004), Vector3(18.0, 18.0, -35.0)], [0.62, Vector3(-0.020, 0.030, 0.006), Vector3(5.0, 8.0, -10.0)], [0.76, Vector3(-0.016, 0.026, 0.026), Vector3(7.0, 8.0, -13.0)], [0.86, Vector3(-0.012, 0.022, -0.004), Vector3(2.0, 6.0, -7.0)], [1.0, NONE, NONE]],
			"left": [[0.01, "fore"], [0.13, "mag"], [0.53, "mag"], [0.66, "fore"]],
			"right": [[0.57, "grip"], [0.66, "bolt"], [0.88, "bolt"], [0.96, "grip"]],
			"parts": {
				"Mag": [[0.14, NONE, NONE], [0.19, Vector3(0, -0.020, -0.004), Vector3(8, 0, 0)], [0.31, Vector3(-0.120, -0.290, 0.090), Vector3(30, 0, 34)], [0.35, Vector3(-0.120, -0.290, 0.090), Vector3(30, 0, 34)], [0.455, Vector3(-0.004, -0.044, -0.010), Vector3(12, 0, 0)], [0.515, NONE, NONE]],
				"Hand": [[0.14, NONE, NONE], [0.19, Vector3(0, -0.020, -0.004), Vector3(8, 0, 0)], [0.31, Vector3(-0.120, -0.290, 0.090), Vector3(30, 0, 34)], [0.35, Vector3(-0.120, -0.290, 0.090), Vector3(30, 0, 34)], [0.455, Vector3(-0.004, -0.044, -0.010), Vector3(12, 0, 0)], [0.515, NONE, NONE]],
				"Bolt": [[0.66, NONE, NONE], [0.70, NONE, Vector3(0, 0, 58)], [0.76, Vector3(0, 0, 0.078), Vector3(0, 0, 58)], [0.785, Vector3(0, 0, 0.078), Vector3(0, 0, 58)], [0.84, NONE, Vector3(0, 0, 58)], [0.875, NONE, NONE]],
			},
		},
		"draw": {"gun": [[0.0, Vector3(0.06, -0.36, 0.12), Vector3(-54, 24, 22)], [0.58, Vector3(-0.006, 0.012, 0.0), Vector3(5, -2, -5)], [0.82, Vector3(0.0, -0.003, 0.0), Vector3(-1, 0, 1)], [1.0, NONE, NONE]]},
		"inspect": {
			"time": 4.8,
			"elbows": [[0.0, NONE, NONE], [0.14, Vector3(-0.02, -0.10, 0.02), Vector3(-0.10, -0.26, -0.16)], [0.48, Vector3(-0.02, -0.10, 0.02), Vector3(-0.10, -0.26, -0.16)], [0.62, Vector3(0.10, -0.20, 0.10), Vector3(0.02, -0.12, 0.0)], [0.84, Vector3(0.10, -0.20, 0.10), Vector3(0.02, -0.12, 0.0)], [1.0, NONE, NONE]],
			"gun": [[0.0, NONE, NONE], [0.14, Vector3(-0.115, 0.105, 0.010), Vector3(10, 54, -10)], [0.46, Vector3(-0.112, 0.112, 0.035), Vector3(8, 62, -16)], [0.61, Vector3(-0.075, 0.110, -0.075), Vector3(26, -38, 24)], [0.83, Vector3(-0.070, 0.112, -0.070), Vector3(22, -46, 28)], [0.94, Vector3(0.004, -0.006, 0.0), Vector3(-2, 2, 1)], [1.0, NONE, NONE]],
		},
	},
	"thorn": {
		"hip": Vector3(0.080, -0.120, -0.430), "turn": Vector3(2.0, 7.0, -34.0), "eye": 0.290,
		"spare": "right", "hold_right": "nock",
		"pull": [Vector3(-0.036, 0.006, -0.165), Vector3(-2.0, -6.0, 24.0)], "reach": Vector2(0.150, 0.115),
		"sprint": [Vector3(-0.030, -0.030, 0.050), Vector3(-10.0, 26.0, -14.0)],
		"wall": [Vector3(-0.030, -0.040, 0.090), Vector3(10.0, 24.0, 20.0)],
		"elbows": [Vector3(-0.30, -0.36, 0.02), Vector3(0.32, -0.30, 0.10)],
		"kick": [Vector3(0.05, 0.05, -0.55), Vector3(-1.1, 0.5, 1.6)], "spring": Vector2(260.0, 190.0), "damp": 0.42,
		"shot": {
			"right": [[0.0, "nock"], [0.28, "mag"], [0.42, "mag"], [0.92, "nock"]],
		},
		"reload": {
			"swap": 0.40,
			"gun": [[0.0, NONE, NONE], [0.16, Vector3(-0.020, 0.060, 0.030), Vector3(6.0, -20.0, 20.0)], [0.36, Vector3(-0.020, 0.052, 0.030), Vector3(5.0, -21.0, 21.0)], [0.58, Vector3(-0.020, 0.062, 0.030), Vector3(6.0, -20.0, 20.0)], [0.645, Vector3(-0.020, 0.074, 0.028), Vector3(8.0, -20.0, 19.0)], [0.76, Vector3(-0.012, 0.030, 0.014), Vector3(3.0, -9.0, 8.0)], [1.0, NONE, NONE]],
			"right": [[0.02, "nock"], [0.15, "mag"], [0.66, "mag"], [0.88, "nock"]],
			"parts": {"Mag": [[0.16, NONE, NONE], [0.24, Vector3(0.004, -0.070, 0.004), Vector3(0, 0, 0)], [0.35, Vector3(0.120, -0.360, 0.120), Vector3(24, 0, -30)], [0.40, Vector3(0.120, -0.360, 0.120), Vector3(24, 0, -30)], [0.54, Vector3(0.004, -0.075, 0.006), Vector3(2, 0, 0)], [0.635, NONE, NONE]]},
		},
		"draw": {"gun": [[0.0, Vector3(0.10, -0.34, 0.10), Vector3(-40, 20, -50)], [0.55, Vector3(-0.006, 0.012, 0.0), Vector3(4, -2, 6)], [0.80, Vector3(0.0, -0.003, 0.0), Vector3(-1, 0, -1)], [1.0, NONE, NONE]]},
		"inspect": {
			"time": 4.4,
			"gun": [[0.0, NONE, NONE], [0.16, Vector3(-0.060, 0.070, 0.050), Vector3(4, 42, 10)], [0.42, Vector3(-0.055, 0.050, 0.060), Vector3(2, 54, 14)], [0.58, Vector3(-0.060, 0.080, 0.060), Vector3(8, -46, 34)], [0.82, Vector3(-0.060, 0.060, 0.060), Vector3(4, -56, 38)], [0.94, Vector3(0.0, -0.006, 0.0), Vector3(-2, 2, -1)], [1.0, NONE, NONE]],
			"right": [[0.02, "nock"], [0.16, "away"], [0.84, "away"], [0.97, "nock"]],
		},
	},
	"flare": {
		"hip": Vector3(0.106, -0.122, -0.315), "turn": Vector3(0.8, 5.6, -3.5), "eye": 0.250,
		"sprint": [Vector3(-0.050, 0.000, 0.015), Vector3(-9.0, 36.0, 12.0)],
		"wall": [Vector3(-0.030, -0.030, 0.090), Vector3(38.0, 14.0, 10.0)],
		"elbows": [Vector3(-0.36, -0.36, 0.0), Vector3(0.32, -0.38, 0.16)],
		"kick": [Vector3(0.12, 0.30, 2.10), Vector3(3.6, 0.6, 1.3)], "spring": Vector2(230.0, 165.0), "damp": 0.55,
		"flash": 1.45,
		"turns": {"Drum": Vector3(0, 0, 90.0), "Flares": Vector3(0, 0, 90.0)},
		"beats": {"Board": Vector3(1.3, 0, 0)}, "pace": 0.42,
		"squeeze": {"Pleats": ["Board", 8.45]},
		"hidden": ["Loader"],
		"shot": {
			"gun": [[0.0, NONE, NONE], [0.34, NONE, NONE], [0.50, Vector3(0.0, 0.004, 0.0), Vector3(1.5, 0.0, -2.0)], [0.66, Vector3(0.0, -0.006, 0.004), Vector3(-1.6, 0.0, 1.0)], [0.90, NONE, NONE]],
			"parts": {"Board": [[0.0, NONE, NONE], [0.10, NONE, Vector3(5.5, 0, 0)], [0.46, NONE, Vector3(-6.5, 0, 0)], [0.64, NONE, Vector3(6.0, 0, 0)], [0.92, NONE, NONE]]},
			"blow": 0.60, "eject": 0.0,
		},
		"reload": {
			"swap": 0.40,
			"gun": [[0.0, NONE, NONE], [0.13, Vector3(-0.030, 0.070, -0.020), Vector3(18.0, 12.0, -34.0)], [0.20, Vector3(-0.030, 0.064, -0.018), Vector3(16.0, 12.0, -38.0)], [0.30, Vector3(-0.030, 0.082, -0.026), Vector3(26.0, 12.0, -36.0)], [0.44, Vector3(-0.030, 0.070, -0.020), Vector3(15.0, 13.0, -34.0)],
				[0.62, Vector3(-0.030, 0.066, -0.032), Vector3(13.0, 13.0, -33.0)], [0.71, Vector3(-0.024, 0.052, -0.012), Vector3(9.0, 9.0, -20.0)], [0.76, Vector3(-0.016, 0.030, -0.006), Vector3(5.0, 6.0, -6.0)], [0.86, Vector3(-0.004, -0.010, 0.006), Vector3(-2.0, 1.0, 2.0)], [1.0, NONE, NONE]],
			"left": [[0.02, "fore"], [0.14, "drum"], [0.68, "drum"], [0.80, "fore"]],
			"parts": {
				"Drum": [[0.14, NONE, NONE], [0.21, Vector3(-0.066, -0.022, 0.0), NONE], [0.655, Vector3(-0.066, -0.022, 0.0), NONE], [0.70, NONE, NONE]],
				"Flares": [[0.14, NONE, NONE], [0.21, Vector3(-0.066, -0.022, 0.0), NONE], [0.25, Vector3(-0.066, -0.022, 0.0), NONE], [0.31, Vector3(-0.068, -0.040, 0.120), Vector3(-14, 0, 0)], [0.37, Vector3(-0.076, -0.300, 0.190), Vector3(-60, 0, 0)], [0.40, Vector3(-0.150, -0.300, 0.200), Vector3(20, 0, 0)],
					[0.53, Vector3(-0.068, -0.030, 0.110), Vector3(4, 0, 0)], [0.61, Vector3(-0.066, -0.022, 0.0), NONE], [0.655, Vector3(-0.066, -0.022, 0.0), NONE], [0.70, NONE, NONE]],
				"Loader": [[0.14, NONE, NONE], [0.21, Vector3(-0.066, -0.022, 0.0), NONE], [0.28, Vector3(-0.076, -0.050, 0.060), Vector3(4, 0, 0)], [0.37, Vector3(-0.150, -0.300, 0.200), Vector3(20, 0, 0)], [0.40, Vector3(-0.150, -0.300, 0.200), Vector3(20, 0, 0)], [0.53, Vector3(-0.068, -0.030, 0.110), Vector3(4, 0, 0)],
					[0.61, Vector3(-0.066, -0.022, 0.0), NONE], [0.645, Vector3(-0.066, -0.022, 0.0), NONE], [0.70, Vector3(-0.080, -0.050, 0.060), Vector3(10, 0, 0)], [0.78, Vector3(-0.130, -0.300, 0.120), Vector3(40, 0, 0)]],
				"Board": [[0.72, NONE, NONE], [0.80, NONE, Vector3(-8.0, 0, 0)], [0.86, NONE, Vector3(6.5, 0, 0)], [0.90, NONE, Vector3(-4.0, 0, 0)], [0.94, NONE, Vector3(4.0, 0, 0)], [1.0, NONE, NONE]],
			},
			"show": {"Loader": [[0.38, 0.78]]},
			"blow": 0.84,
		},
		"draw": {"gun": [[0.0, Vector3(0.05, -0.36, 0.10), Vector3(-54, 24, 28)], [0.56, Vector3(-0.006, 0.014, 0.0), Vector3(6, -2, -6)], [0.80, Vector3(0.0, -0.004, 0.0), Vector3(-1, 0, 1)], [1.0, NONE, NONE]]},
		"inspect": {
			"time": 4.4,
			"elbows": INSPECT,
			"gun": [[0.0, NONE, NONE], [0.14, Vector3(-0.105, 0.105, -0.050), Vector3(12, 50, -14)], [0.40, Vector3(-0.108, 0.110, -0.040), Vector3(9, 58, -18)], [0.55, Vector3(-0.070, 0.110, -0.080), Vector3(26, -36, 26)], [0.80, Vector3(-0.066, 0.112, -0.075), Vector3(22, -44, 30)], [0.93, Vector3(0.004, -0.006, 0.0), Vector3(-2, 2, 1)], [1.0, NONE, NONE]],
			"parts": {"Drum": [[0.18, NONE, NONE], [0.36, NONE, Vector3(0, 0, 360)], [1.0, NONE, Vector3(0, 0, 360)]], "Flares": [[0.18, NONE, NONE], [0.36, NONE, Vector3(0, 0, 360)], [1.0, NONE, Vector3(0, 0, 360)]],
				"Board": [[0.60, NONE, NONE], [0.66, NONE, Vector3(-6.0, 0, 0)], [0.72, NONE, Vector3(6.5, 0, 0)], [0.80, NONE, NONE]]},
			"blow": 0.71,
		},
	},
	"glacier": {
		"hip": Vector3(0.098, -0.114, -0.306), "turn": Vector3(0.8, 5.4, -3.0), "eye": 0.130,
		"sprint": [Vector3(-0.050, -0.006, 0.010), Vector3(-9.0, 38.0, 13.0)],
		"wall": [Vector3(-0.030, -0.028, 0.085), Vector3(40.0, 13.0, 10.0)],
		"elbows": [Vector3(-0.34, -0.40, -0.03), Vector3(0.30, -0.38, 0.18)],
		"kick": [Vector3(0.05, 0.12, 0.95), Vector3(1.25, 0.35, 0.6)], "spring": Vector2(380.0, 270.0), "damp": 0.62,
		"flash": 0.95,
		"shot": {
			"parts": {"Bolt": [[0.0, NONE, NONE], [0.26, Vector3(0, 0, 0.030), NONE], [0.40, Vector3(0, 0, 0.030), NONE], [0.90, NONE, NONE]]},
			"eject": 0.2,
		},
		"reload": {
			"swap": 0.38,
			"gun": [[0.0, NONE, NONE], [0.13, Vector3(-0.044, 0.066, -0.010), Vector3(15.0, 16.0, -30.0)], [0.21, Vector3(-0.044, 0.060, -0.008), Vector3(13.0, 17.0, -34.0)], [0.28, Vector3(-0.044, 0.068, -0.010), Vector3(16.0, 16.0, -31.0)], [0.46, Vector3(-0.044, 0.066, -0.012), Vector3(15.0, 16.0, -30.0)], [0.52, Vector3(-0.044, 0.078, -0.014), Vector3(18.0, 16.0, -31.0)],
				[0.58, Vector3(-0.044, 0.070, -0.012), Vector3(16.0, 16.0, -28.0)], [0.70, Vector3(-0.036, 0.050, 0.004), Vector3(7.0, 19.0, -12.0)], [0.80, Vector3(-0.036, 0.050, 0.012), Vector3(6.0, 20.0, -10.0)], [0.84, Vector3(-0.034, 0.048, -0.008), Vector3(3.0, 18.0, -9.0)], [1.0, NONE, NONE]],
			"left": [[0.02, "fore"], [0.13, "mag"], [0.59, "mag"], [0.71, "bolt"], [0.825, "bolt"], [0.94, "fore"]],
			"parts": {
				"Mag": [[0.13, NONE, NONE], [0.19, NONE, Vector3(0, -55, 0)], [0.23, Vector3(0, -0.018, 0), Vector3(0, -55, 0)], [0.33, Vector3(-0.110, -0.300, 0.080), Vector3(-24, -55, 24)], [0.37, Vector3(-0.110, -0.300, 0.080), Vector3(-24, -55, 24)], [0.47, Vector3(-0.003, -0.034, -0.003), Vector3(-6, -55, 0)], [0.52, NONE, Vector3(0, -55, 0)], [0.575, NONE, NONE]],
				"Bolt": [[0.71, NONE, NONE], [0.795, Vector3(0, 0, 0.034), NONE], [0.820, Vector3(0, 0, 0.034), NONE], [0.84, NONE, NONE]],
			},
		},
		"draw": {"gun": [[0.0, Vector3(0.06, -0.32, 0.10), Vector3(-48, 26, 28)], [0.54, Vector3(-0.006, 0.012, 0.0), Vector3(5, -2, -5)], [0.80, Vector3(0.0, -0.003, 0.0), Vector3(-1, 0, 1)], [1.0, NONE, NONE]]},
		"inspect": {
			"time": 4.6,
			"elbows": INSPECT,
			"gun": [[0.0, NONE, NONE], [0.14, Vector3(-0.105, 0.100, -0.030), Vector3(10, 52, -12)], [0.42, Vector3(-0.106, 0.106, -0.015), Vector3(8, 60, -17)], [0.57, Vector3(-0.066, 0.108, -0.080), Vector3(25, -38, 25)], [0.81, Vector3(-0.062, 0.110, -0.075), Vector3(21, -46, 29)], [0.93, Vector3(0.004, -0.006, 0.0), Vector3(-2, 2, 1)], [1.0, NONE, NONE]],
		},
	},
}

## What is heard, and when: {arm: {act: [[t, sound, dB], ...]}}. A sound starts a little before the moment its
## piece stops: most of them slide first and click after 0.05 to 0.12 s. "reload" is only the hands and the sleeves.
const SOUNDS := {
	"breakwater": {
		"shot": [[0.31, "pump", -2.0], [0.595, "pump_home", -2.0]],
		"reload": [[0.22, "shell_in", 0.0], [0.40, "shell_in", 0.0], [0.595, "shell_in", 0.0], [0.775, "pump", 0.0], [0.853, "pump_home", 0.0]],
		"inspect": [[0.03, "inspect", 0.0], [0.45, "reload", -3.0], [0.82, "reload", -5.0]],
	},
	"swift": {
		"reload": [[0.15, "mag_out", 0.0], [0.47, "mag_in", 0.0], [0.735, "bolt", 0.0], [0.79, "bolt_home", 0.0]],
		"inspect": [[0.02, "reload", -3.0], [0.13, "inspect", 0.0], [0.255, "bolt", -7.0], [0.303, "bolt_home", -7.0], [0.46, "reload", -3.0], [0.82, "reload", -5.0]],
	},
	"watch": {
		"shot": [[0.41, "bolt", -2.0], [0.65, "bolt_home", -2.0]],
		"reload": [[0.14, "mag_out", 0.0], [0.30, "crank", -3.0], [0.463, "mag_in", 0.0], [0.725, "bolt", 0.0], [0.842, "bolt_home", 0.0]],
		"inspect": [[0.03, "inspect", 0.0], [0.50, "reload", -3.0], [0.85, "reload", -5.0]],
	},
	"thorn": {
		"shot": [[0.72, "arrow_nock", -3.0]],
		"reload": [[0.15, "quiver", 0.0], [0.52, "quiver", 1.0], [0.826, "arrow_nock", 0.0]],
		"inspect": [[0.03, "inspect", 0.0], [0.47, "reload", -3.0], [0.84, "reload", -5.0]],
	},
	"flare": {
		"shot": [[0.42, "bellows", -3.0]],
		"reload": [[0.13, "drum", -2.0], [0.25, "mag_out", 0.0], [0.56, "mag_in", 0.0], [0.68, "drum", 0.0], [0.77, "bellows", 0.0]],
		"inspect": [[0.02, "reload", -3.0], [0.13, "inspect", 0.0], [0.45, "reload", -3.0], [0.676, "bellows", -4.0]],
	},
	"glacier": {
		"reload": [[0.13, "vial_out", 0.0], [0.465, "vial_in", 0.0], [0.745, "bolt", 0.0], [0.795, "bolt_home", 0.0]],
		"inspect": [[0.03, "inspect", 0.0], [0.46, "reload", -3.0], [0.82, "reload", -5.0]],
	},
}


static func slope(keys: Array, i: int, col: int) -> Vector3:
	if i == 0 or i == keys.size() - 1:
		return Vector3.ZERO
	var a: Vector3 = (keys[i][col] - keys[i - 1][col]) / maxf(keys[i][0] - keys[i - 1][0], 1e-4)
	var b: Vector3 = (keys[i + 1][col] - keys[i][col]) / maxf(keys[i + 1][0] - keys[i][0], 1e-4)
	var out := Vector3.ZERO
	for k in 3:
		if a[k] * b[k] > 0.0:
			out[k] = 2.0 * a[k] * b[k] / (a[k] + b[k])
	return out


## Value of a track: passes through its keys without overshoot, rests where it turns back.
static func curve(keys: Array, t: float, col := 1) -> Vector3:
	var n := keys.size()
	if t <= keys[0][0]:
		return keys[0][col]
	if t >= keys[n - 1][0]:
		return keys[n - 1][col]
	var i := 0
	while keys[i + 1][0] < t:
		i += 1
	var h: float = keys[i + 1][0] - keys[i][0]
	var s: float = (t - keys[i][0]) / h
	var s2 := s * s
	var s3 := s2 * s
	return (2.0 * s3 - 3.0 * s2 + 1.0) * (keys[i][col] as Vector3) + (s3 - 2.0 * s2 + s) * h * slope(keys, i, col) \
		+ (3.0 * s2 - 2.0 * s3) * (keys[i + 1][col] as Vector3) + (s3 - s2) * h * slope(keys, i + 1, col)


## Which holds a hand is between: [from, to, how far].
static func step(keys: Array, t: float) -> Array:
	if t <= keys[0][0]:
		return [keys[0][1], keys[0][1], 0.0]
	for i in keys.size() - 1:
		if t < keys[i + 1][0]:
			return [keys[i][1], keys[i + 1][1], smoothstep(keys[i][0], keys[i + 1][0], t)]
	return [keys[-1][1], keys[-1][1], 0.0]


static func inside(spans: Array, t: float) -> bool:
	for s in spans:
		if t >= s[0] and t < s[1]:
			return true
	return false
