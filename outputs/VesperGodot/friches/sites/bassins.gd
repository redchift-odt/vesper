extends "res://friches/sites/wilds/kit.gd"
## Les Bassins bleus: public baths in blue faience, under an iron vault that lost its glass. The tank is a
## clear pond where frogs sit on the lilies; below, a boiler room lit by the water through its portholes.
## Drawn by outputs/Blender/friches/wilds_bassins.py.

const Music := preload("res://friches/sites/wilds/music.gd")
const HOP := 0.62                 # seconds of a frog's leap
const TILE := Vector3(-6.6, 0.19, -1.6)      # the golden one, at the bottom of the deep end
const WAVE := 13.0                # seconds for the gold to run over the whole building
const RUN := [0, 4, 7, 12, 11, 7, 16, 14, 12, 19, 16, 24]      # semitones, scattered like drops

var silhouette: MeshInstance3D
var window: ShaderMaterial        # glass of the portholes
var frogs: Array = []             # {node, pad, state, t, from, to}
var pads: Array = []
var level := 0.0
var gazed := Vector3.INF
var wave := -1.0                  # seconds since the golden tile was rubbed
var glitter := 0.0                # what it left on the walls
var lustre: OmniLight3D
var music
var note := 0


func plan() -> void:
	super()
	if sheet.get("water", []).is_empty():
		return
	acts.append({"at": here([TILE.x, TILE.y + 0.5, TILE.z]), "text": "Frotter le carreau d’or", "do": rub, "reach": 2.5})
	# Small discs: the boiler room runs along the tank, two steps from the water and below it.
	var w: Array = sheet.water[0].points
	var low := v3(w[0])
	var high := v3(w[0])
	for p in w:
		low = low.min(v3(p))
		high = high.max(v3(p))
	level = here(w[0]).y
	pools.clear()
	var nx := ceili((high.x - low.x) / 1.5)
	var nz := ceili((high.z - low.z) / 1.5)
	for i in nx:
		for j in nz:
			var c := Vector3(lerpf(low.x, high.x, (i + 0.5) / nx), 0, lerpf(low.z, high.z, (j + 0.5) / nz))
			pools.append({"center": frame.origin + c, "radius": 1.06, "level": level})


func far(node: Node3D) -> void:
	silhouette = outline(node, "bassins_loin", 230.0)


func still_water() -> ShaderMaterial:
	if not skins.materials.has("bath"):
		var m: ShaderMaterial = world.shader("water")
		m.set_shader_parameter("choppy", 0.035)
		m.set_shader_parameter("shallow", Color(0.70, 0.94, 0.90))
		m.set_shader_parameter("deep", Color(0.045, 0.30, 0.32))
		m.set_shader_parameter("weed", Color(0.22, 0.34, 0.12))
		skins.materials.bath = skins.mirror(m)
	return skins.materials.bath


func build() -> void:
	await furnish()
	await portholes()
	await pond()
	var o := frame.origin
	# Damp air under the vault: the sun draws the ribs in it.
	mist(o + Vector3(-1, 8.6, 0), Vector3(31, 13, 14), 0.0016, Color(0.86, 0.97, 1.0))
	mist(o + Vector3(0, 1.2, 7.3), Vector3(31, 2.2, 4.4), 0.014, Color(0.62, 0.95, 1.0))
	await breath(600)
	motes(o + Vector3(-2, 5.4, 0), Vector3(10, 3.0, 4.2), 130, Color(1.0, 0.97, 0.82))
	await breath(600)
	motes(o + Vector3(-2, 1.2, 7.0), Vector3(9, 0.9, 1.6), 40, Color(0.6, 1.0, 1.0))
	await breath(600)
	drips(o + Vector3(-9, 14.0, -1.0), o + Vector3(-3, 14.0, 1.4), level, 5)
	await breath(600)
	drips(o + Vector3(-3, 11.6, -4.1), o + Vector3(4, 11.6, -3.6), level, 4)
	dragonflies(o + Vector3(1.0, 2.9, 0.5), Vector3(7, 0.6, 3), 9)
	treasure()
	settle()
	yield_outline(silhouette)


func portholes() -> void:
	step = "hublots"
	window = skins.own("porthole")
	window.set_shader_parameter("weather", skins.weather())
	var points := PackedVector3Array([Vector3.ZERO])
	var uvs := PackedVector2Array([Vector2.ZERO])
	var normals := PackedVector3Array([Vector3.BACK])
	var index := PackedInt32Array()
	for i in 25:
		var a := i * TAU / 24.0
		points.append(Vector3(cos(a), sin(a), 0) * 0.35)
		uvs.append(Vector2(cos(a), sin(a)))
		normals.append(Vector3.BACK)
		if i < 24:
			index.append_array([0, i + 2, i + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = index
	var glass := ArrayMesh.new()
	glass.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	for p in sheet.get("portholes", []):
		put(glass, Transform3D(Basis(), here(p)), window, 70.0, false).gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		await breath()


## Frogs, each on its pad.
func pond() -> void:
	step = "grenouilles"
	for p in sheet.get("pads", []):
		pads.append(here(p) + Vector3.UP * 0.02)
	var mesh: ArrayMesh = await skins.fetch(Skins.MODELS + "bassins_grenouille.res", quick)
	if mesh == null or pads.size() < 4:
		return
	for i in mini(11, pads.size()):
		await breath()
		var pad: int = (i * 5 + 2) % pads.size()
		var spot := perch(pad)
		var n := show_mesh(mesh, Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.95, 1.5)), spot), 40.0)
		frogs.append({"node": n, "size": n.transform.basis.get_scale().x, "pad": pad, "state": "sit", "t": rng.randf() * 9.0, "from": spot, "to": spot})


## One tile among eleven thousand is of gold. It shines from the high board, not from the steps.
func treasure() -> void:
	var gold := StandardMaterial3D.new()
	gold.albedo_color = Color(0.95, 0.62, 0.16)
	gold.metallic = 0.85
	gold.roughness = 0.28
	gold.emission_enabled = true
	gold.emission = Color(1.0, 0.55, 0.12)
	gold.emission_energy_multiplier = 0.9
	var b := BoxMesh.new()
	b.size = Vector3(0.30, 0.04, 0.30)
	b.material = gold
	put(b, Transform3D(Basis(Vector3.UP, 0.12), here([TILE.x, TILE.y, TILE.z])), null, 60.0, false).gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	lustre = lamp(here([TILE.x, TILE.y + 0.45, TILE.z]), Color(1.0, 0.66, 0.22), 0.9, 3.4, "glow")
	motes(here([TILE.x, TILE.y + 0.8, TILE.z]), Vector3(0.35, 0.7, 0.35), 14, Color(1.0, 0.78, 0.35), 0.03)
	music = Music.new(host, here([0, 5.0, 0]))
	glitter = 1.0 if kept().has("or") else 0.0


func rub(game) -> void:
	if wave >= 0.0:
		return
	wave = 0.0
	note = 0
	glitter = 1.0
	game.sfx("crystal_shatter", here([TILE.x, TILE.y, TILE.z]), -10.0)
	game.sfx("bell_hum", here([TILE.x, 3.0, TILE.z]), 2.0)
	game.notify("L’or passe d’un carreau à l’autre")


## Every frog has something to say about it.
func gild(delta: float) -> void:
	var skin: ShaderMaterial = skins.material("craft")
	if wave >= 0.0:
		var before := wave
		wave += delta
		if note < RUN.size() and wave > 0.35 + note * 0.62:
			music.pluck(RUN[note], -5.0)
			note += 1
		for f in frogs:
			if f.state == "sit" and wave > 5.0 and rng.randf() < delta * 0.5:
				say("frog", f.node.position, -5.0)
		if before < WAVE and wave >= WAVE:
			gift("or", "Le carreau d’or des Bassins : les murs ne l’oublieront pas", 60)
		if wave > WAVE + 6.0:
			wave = -1.0
	var night: float = world.light.night
	skin.set_shader_parameter("gild_at", here([TILE.x, TILE.y, TILE.z]))
	skin.set_shader_parameter("gild", wave * 3.3 if wave >= 0.0 else (90.0 if glitter > 0.0 else -1.0))
	skin.set_shader_parameter("gild_left", glitter * lerpf(0.30, 0.75, night))


func perch(pad: int) -> Vector3:
	var a := rng.randf() * TAU
	return pads[pad] + Vector3(cos(a), 0, sin(a)) * rng.randf_range(0.15, 0.55)


func dragonflies(center: Vector3, half: Vector3, amount: int) -> void:
	var g := particles(center, amount * 2, 9.0, 4.0)
	g.visibility_aabb = AABB(-half * 2.0, half * 4.0)
	var m: ParticleProcessMaterial = g.process_material
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = half
	m.spread = 180.0
	m.flatness = 0.9
	m.initial_velocity_min = 0.3
	m.initial_velocity_max = 0.9
	m.gravity = Vector3.ZERO
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 3.5
	m.turbulence_noise_scale = 2.2
	m.color_ramp = ramp([Color(1, 1, 1, 0), Color(1, 1, 1, 1), Color(1, 1, 1, 0)])
	g.draw_pass_1 = sprite(0.05, 1.3, false, Color(0.25, 0.75, 0.95))


# ---------------------------------------------------------------- every frame

func settle() -> void:
	var light = world.light
	var sun: float = (1.0 - light.night) * smoothstep(0.02, 0.45, light.to_sun.y)
	var skin: ShaderMaterial = skins.material("craft")
	skin.set_shader_parameter("sunny", sun)
	skin.set_shader_parameter("brim", level)
	if window:
		window.set_shader_parameter("sunny", maxf(sun, 0.25 * (1.0 - light.night)))
		window.set_shader_parameter("night", light.night)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	settle()
	if music:
		gild(delta)
	var eye := camera.global_position
	var pace := 0.0 if gazed == Vector3.INF else eye.distance_to(gazed) / maxf(delta, 0.001)
	gazed = eye
	for f in frogs:
		f.t -= delta
		match f.state:
			"sit":
				var near := eye.distance_to(f.node.position)
				# One comes close on tiptoe: it stays.
				if near < 1.6 or near < 4.2 and pace > 2.6:
					leap(f, true)
				elif f.t < 0.0:
					f.t = rng.randf_range(6.0, 22.0)
					if near < 25.0 and rng.randf() < 0.35:
						say("frog", f.node.position, -8.0)
					elif rng.randf() < 0.35:
						leap(f, false)
			"air":
				var k := clampf(1.0 - f.t / HOP, 0.0, 1.0)
				var p: Vector3 = f.from.lerp(f.to, k)
				p.y += 1.7 * k * (1.0 - k)
				f.node.position = p
				if k >= 1.0:
					if f.wet:
						f.node.visible = false
						f.state = "under"
						f.t = rng.randf_range(9.0, 20.0)
						say("step_water", f.to, -6.0)
					else:
						f.state = "sit"
						f.t = rng.randf_range(4.0, 16.0)
			"under":
				if f.t < 0.0:
					f.pad = rng.randi() % pads.size()
					f.node.position = perch(f.pad)
					if eye.distance_to(f.node.position) > 5.0:
						f.node.visible = true
						f.state = "sit"
						f.t = rng.randf_range(4.0, 16.0)
					else:
						f.t = 3.0


func leap(f: Dictionary, wet: bool) -> void:
	f.from = f.node.position
	f.wet = wet
	var to: Vector3 = f.from + Vector3(rng.randf_range(-1, 1), 0, rng.randf_range(-1, 1)).normalized() * 1.1
	if not wet:
		var best := INF
		for i in pads.size():
			var d: float = pads[i].distance_to(f.from)
			if i != f.pad and d < best and d > 0.8:
				best = d
				f.pad = i
		if best > 2.4:
			return
		to = perch(f.pad)
	f.to = Vector3(to.x, level - (0.25 if wet else -0.02), to.z)
	f.state = "air"
	f.t = HOP
	var way: Vector3 = (to - f.from) * Vector3(1, 0, 1)
	if way.length() > 0.05:
		way = way.normalized()
		f.node.basis = Basis(way, Vector3.UP, way.cross(Vector3.UP)).scaled(Vector3.ONE * f.size)
