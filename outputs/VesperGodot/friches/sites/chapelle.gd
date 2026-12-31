extends "res://friches/sites/wilds/kit.gd"
## La Chapelle verte: a roofless nave. The southern windows still hold their glass, and lay it in
## colours on the moss as the sun turns. The fallen bell listens: to whoever says a word to it, it answers
## with candles, one after the other up to the altar, and they never go out again. Drawn by outputs/Blender/friches/wilds_chapelle.py.

const Music := preload("res://friches/sites/wilds/music.gd")
const BELL := Vector3(-5.2, 0.9, -0.7)
const WAY := 13.0                 # seconds from the bell to the altar
const CHANT := [0, 7, 12, 16, 12, 7, 5, 9, 12, 17, 12, 9, 7, 11, 14, 19, 14, 11, 0, 7, 12, 16, 19, 24]      # semitones, ours

var tinted: Array[ShaderMaterial] = []
var flames: ShaderMaterial
var hearths: Array = []           # [light, its turn]
var lit := 0.0                    # how many burn, 0..1
var spoken := -1.0                # seconds since the word was said
var music
var note := 0


func plan() -> void:
	super()
	if sheet.is_empty():
		return
	acts.append({"at": here([BELL.x, BELL.y, BELL.z]), "text": "Dire un mot à la cloche", "do": whisper, "reach": 2.9})


func build() -> void:
	await furnish()
	var o := frame.origin
	lay_colours()
	await breath()
	candles()
	await breath()
	mist(o + Vector3(-1, 4.0, 0), Vector3(16, 9, 9), 0.009, Color(1.0, 0.97, 0.86))
	await breath(600)
	motes(o + Vector3(-1, 2.6, 0.4), Vector3(6.5, 2.4, 3.2), 120)
	settle()


## Wax on the paving along the aisle, on the steps, on the altar.
func candles() -> void:
	step = "cierges"
	var list := []
	for i in 10:
		for s in [-1.0, 1.0]:
			var x := -3.3 + i * 0.98
			if x < 5.9:
				list.append([Vector3(x + rng.randfn() * 0.10, 0.25, s * (0.66 + rng.randf() * 0.14)), rng.randf_range(0.09, 0.26)])
				if rng.randf() < 0.45:
					list.append([Vector3(x + 0.16, 0.25, s * (0.84 + rng.randf() * 0.1)), rng.randf_range(0.05, 0.13)])
	for s in [-1.0, 1.0]:
		for z in [1.45, 1.75, 2.1]:
			list.append([Vector3(6.75 + rng.randf() * 0.12, 0.41, s * z), rng.randf_range(0.12, 0.34)])
	for z in [-1.02, -0.92, -0.42, -0.31, 0.62, 0.76, 0.88, 1.04]:
		list.append([Vector3(8.10 + rng.randfn() * 0.09, 1.62, z), rng.randf_range(0.10, 0.36)])
	var wax := StandardMaterial3D.new()
	wax.albedo_color = Color(0.70, 0.56, 0.33)
	wax.roughness = 0.55
	wax.backlight_enabled = true
	wax.backlight = Color(0.30, 0.17, 0.06)
	var stick := CylinderMesh.new()
	stick.top_radius = 0.021
	stick.bottom_radius = 0.026
	stick.height = 1.0
	stick.radial_segments = 9
	stick.rings = 1
	var pool_of := CylinderMesh.new()
	pool_of.top_radius = 0.030
	pool_of.bottom_radius = 0.062
	pool_of.height = 0.014
	pool_of.radial_segments = 11
	pool_of.rings = 1
	var sticks := []
	var puddles := []
	var fires := []
	for c in list:
		var p: Vector3 = here([c[0].x, c[0].y, c[0].z])
		sticks.append(Transform3D(Basis(Vector3.RIGHT, rng.randfn() * 0.03).scaled_local(Vector3(1, c[1], 1)), p + Vector3.UP * c[1] * 0.5))
		puddles.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(rng.randf_range(0.8, 1.4), 1, rng.randf_range(0.8, 1.2))), p + Vector3.UP * 0.006))
		fires.append([p + Vector3.UP * (c[1] + 0.004), Color(rng.randf(), rng.randf_range(0.045, 0.062), clampf((c[0].x + 3.4) / 11.7 + rng.randf() * 0.03, 0.0, 1.0), 0)])
	crowd(stick, sticks, wax, 45.0, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
	crowd(pool_of, puddles, wax, 30.0, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)
	flames = skins.own("cierge")
	sparks(fires, flames, 260.0)
	for d in [[-2.2, 0.75, 0.10, 6.5], [1.2, 0.75, 0.42, 6.5], [4.4, 0.8, 0.68, 6.5], [7.7, 2.2, 0.95, 8.5]]:
		hearths.append([lamp(here([d[0], d[1], 0.0]), Color(1.0, 0.72, 0.41), 0.0, d[3]), d[2]])
		lamps.pop_back()
	music = Music.new(host, here([2.0, 2.0, 0.0]))
	lit = 1.0 if kept().has("cierges") else 0.0


func whisper(game) -> void:
	if spoken >= 0.0 or flames == null:
		return
	spoken = 0.0
	note = 0
	game.sfx("bell_hum", here([BELL.x, BELL.y, BELL.z]), 6.0)
	game.shake(0.06)
	if kept().has("cierges"):
		game.notify(["Elle garde votre mot avec les autres.", "Elle écoute. C’est son métier, maintenant.", "Le bronze est tiède sous la main."][rng.randi() % 3])
	else:
		game.notify("Elle a écouté jusqu’au bout. Puis elle a répondu.")


## The word goes up the nave.
func answer(delta: float) -> void:
	if spoken >= 0.0:
		var before := spoken
		spoken += delta
		if note < CHANT.size() and spoken > 1.0 + note * WAY / CHANT.size():
			music.pluck(CHANT[note], -7.0, 0.5)
			if note % 6 == 0:
				music.pluck(CHANT[note] - 12, -9.0, 0.5)
			note += 1
		if lit < 1.0 and spoken > 1.0:
			lit = minf(1.0, lit + delta / WAY)
		if before < WAY + 1.5 and spoken >= WAY + 1.5:
			say("bell_hum", here([BELL.x, BELL.y, BELL.z]), 0.0)
			gift("cierges", "Alizée vous a entendu : les cierges de la Chapelle verte veillent", 60)
			spoken = -1.0
	flames.set_shader_parameter("lit", lit)
	var night: float = world.light.night
	for h in hearths:
		h[0].light_energy = smoothstep(h[1] - 0.1, h[1] + 0.05, lit) * lerpf(0.5, 1.7, night) * (0.92 + 0.16 * flicker.get_noise_1d(age * 2.6 + h[1] * 90.0))


## The panes again, projected along the sun on the floor, the northern wall and the altar.
func lay_colours() -> void:
	var glass: MeshInstance3D = pieces.get("verre")
	if glass == null:
		return
	var skin: ShaderMaterial = skins.material("patch")
	for p in sheet.get("planes", []):
		var n := v3(p.n)
		var node := put(glass.mesh, frame, skin, 60.0, false)
		node.set_instance_shader_parameter("plane", Vector4(n.x, n.y, n.z, float(p.d) + n.dot(frame.origin)))
		var a := here(p.low)
		var b := here(p.high)
		node.set_instance_shader_parameter("low", Vector4(a.x, a.y, a.z, 0.0))
		node.set_instance_shader_parameter("high", Vector4(b.x, b.y, b.z, 0.0))
		node.extra_cull_margin = 14.0
		node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	if pieces.has("rayons"):
		pieces.rayons.extra_cull_margin = 14.0
	for k in ["stain", "patch", "shaft"]:
		tinted.append(skins.material(k))


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if flames:
		answer(delta)
	settle()


func settle() -> void:
	var light = world.light
	var day: float = 1.0 - light.night
	# Low sun: nothing comes through any more.
	var sun: float = day * smoothstep(0.02, 0.22, light.to_sun.y)
	for m in tinted:
		m.set_shader_parameter("to_sun", light.to_sun)
		m.set_shader_parameter("strength", sun)
		m.set_shader_parameter("sun_power", sun)
		m.set_shader_parameter("sky_power", maxf(lerpf(0.03, 1.0, day), 0.40 * lit))
