extends "res://friches/sites/wilds/kit.gd"
## La Clairière des Veilleuses: a lawn in full sun among the tallest trees, ringed with standing
## stones; a hollow giant lies along its edge. A hand on one stone, and the whole ring wakes, each with her
## note and her fireflies: that is where their name comes from. Drawn by outputs/Blender/friches/wilds_clairiere.py.

const Music := preload("res://friches/sites/wilds/music.gd")
const RING := 23.0
const ROUND := 14.0               # seconds for the ring to wake
# angle and height of each stone, in the order in which they answer
const STONES := [[333, 3.4], [8, 5.6], [33, 4.4], [60, 6.4], [88, 3.6], [117, 5.0], [171, 4.7], [199, 7.6], [226, 4.0], [268, 7.4], [305, 5.2]]
const VOICES := [0, 5, 7, 12, 10, 7, 14, 12, 17, 19, 24]      # semitones, one voice each

var flies: ShaderMaterial
var halos: Array = []
var music
var called := -1.0                # seconds since the first stone was touched
var lit := 0.0
var faithful := false             # they wake by themselves every night
var note := 0


func stone(k: int, r := RING) -> Vector3:
	var a := deg_to_rad(STONES[k][0])
	return at(cos(a) * r, sin(a) * r)


func plan() -> void:
	super()
	if sheet.is_empty():
		return
	acts.append({"at": stone(0, RING - 0.9) + Vector3.UP * 1.25, "text": "Poser la main sur la pierre", "do": wake, "reach": 2.7})


func build() -> void:
	await furnish()
	var o := frame.origin
	mist(o + Vector3(0, 1.4, 0), Vector3(62, 5, 62), 0.0035, Color(1.0, 0.96, 0.80), RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID)
	await breath(600)
	motes(o + Vector3(0, 2.2, 0), Vector3(24, 2.2, 24), 220, Color(1.0, 0.93, 0.66), 0.03)
	await breath()
	step = "veilleuses"
	var list := []
	for k in STONES.size():
		var turn := float(k) / STONES.size()
		var a := deg_to_rad(STONES[k][0])
		for i in 26:
			# Most of them on the head of the stone, the others down her sides.
			var high: float = STONES[k][1] + rng.randf_range(0.1, 1.1) if i < 14 else STONES[k][1] * rng.randf()
			var out := rng.randf() * TAU
			var p := stone(k) + Vector3(cos(out) * rng.randf_range(0.7, 1.5), high, sin(out) * rng.randf_range(0.7, 1.5)) + Vector3(cos(a), 0, sin(a)) * 0.2
			list.append([p, Color(rng.randf(), rng.randf_range(0.15, 0.5), clampf(turn + 0.07 * rng.randf(), 0.0, 1.0), rng.randf_range(0.08, 0.14))])
	# And once the ring is closed, the whole lawn.
	for i in 240:
		var a := rng.randf() * TAU
		var r := sqrt(rng.randf()) * (RING - 3.0)
		list.append([at(cos(a) * r, sin(a) * r) + Vector3.UP * (0.35 + 2.6 * pow(rng.randf(), 2.0)), Color(rng.randf(), rng.randf_range(0.5, 1.4), 0.93 + 0.07 * r / RING, rng.randf_range(0.07, 0.13))])
	flies = skins.own("lucioles")
	flies.set_shader_parameter("least", 0.0060)
	sparks(list, flies, 320.0)
	await breath()
	for k in STONES.size():
		halos.append(lamp(stone(k, RING - 1.6) + Vector3.UP * (float(STONES[k][1]) * 0.75), Color(0.98, 0.84, 0.42), 0.0, 10.0))
		lamps.pop_back()
	music = Music.new(host, frame.origin + Vector3.UP * 3.0)
	faithful = kept().has("veilleuses")


func wake(game) -> void:
	if called >= 0.0 or flies == null:
		return
	called = 0.0
	note = 0
	game.sfx("bell_hum", acts[0].at, 4.0)
	if faithful:
		game.notify("Elles vous reconnaissent.")
	else:
		game.notify("La pierre est chaude. La suivante a répondu.")


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if flies == null:
		return
	if called >= 0.0:
		var before := called
		called += delta
		if note < STONES.size() and called > 0.6 + note * ROUND / STONES.size():
			music.place = stone(note) + Vector3.UP * 3.0
			music.voices.map(func(v): v.position = music.place if not v.playing else v.position)
			music.pluck(VOICES[note], 2.0, 0.5)
			music.pluck(VOICES[note] - 12, -2.0, 0.5)
			note += 1
		if before < ROUND + 2.0 and called >= ROUND + 2.0:
			gift("veilleuses", "Les Veilleuses ont repris leur tour de garde", 60)
			faithful = true
		if called > ROUND + 40.0:
			called = -1.0
	var night: float = world.light.night
	var want := clampf((called - 0.5) / ROUND, 0.0, 1.0) if called >= 0.0 else (smoothstep(0.35, 0.8, night) if faithful else 0.0)
	lit = move_toward(lit, want, delta * (0.5 if called >= 0.0 else 0.08))
	flies.set_shader_parameter("lit", lit)
	for k in halos.size():
		halos[k].light_energy = smoothstep(0.0, 0.10, lit - 0.92 * k / STONES.size()) * lerpf(0.6, 2.4, night) * (0.9 + 0.2 * flicker.get_noise_1d(age * 1.1 + k * 31.0))
