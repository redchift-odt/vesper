extends "res://friches/sites/wilds/kit.gd"
## Les Bains du col: terraces of stone laid by a hot spring, a wooden inn that never closed, a barrel on
## stilts for the evening sun, and nine copper pipes the steam plays. The spring breathes: every minute or
## so it rises over its brim. Drawn by outputs/Blender/friches/wilds_bains.py.

const Music := preload("res://friches/sites/wilds/music.gd")
const AIR := [0, 4, 7, 9, 7, 4, 2, 5, 9, 12, 9, 5, 4, 7, 12, 16, 14, 12, 9, 7, 5, 4, 2, 0]      # semitones, ours
const SCALE := [0, 2, 4, 5, 7, 9, 12, 14, 16]     # one pipe each
const BEAT := 0.42

var silhouette: MeshInstance3D
var pipes: Array = []              # [place, puff of steam]
var organ
var song := -1                     # note being played
var beat := 0.0
var breath_in := 34.0              # seconds before the spring rises
var jet: GPUParticles3D
var column: GPUParticles3D
var steams: Array = []
var spring := Vector3.ZERO         # mouth of the source, on its dome
var soft := {}                     # curve and ramps shared by the steams


func plan() -> void:
	super()
	if sheet.is_empty():
		return
	spring = spots.source
	spots.erase("source")          # nobody stands in it
	# Neither grass nor flowers through the small bowls.
	for w in sheet.get("water", []):
		var box := AABB(v3(w.points[0]), Vector3.ZERO)
		for p in w.points:
			box = box.expand(v3(p))
		if box.size.x < 3.4 and w.name != "tonneau":
			footprints.append(Rect2(place.at.x + box.position.x + 0.1, place.at.y + box.position.z + 0.1, box.size.x - 0.2, box.size.z - 0.2))
	acts.append({"at": spots.bain, "text": "Se baigner", "do": dip.bind("bain", "", "L’eau du col vous a adopté"), "reach": 3.0})
	acts.append({"at": spots.tonneau, "text": "S’asseoir dans le tonneau", "do": dip.bind("tonneau", "Le soir a pris son temps : santé restaurée", "Resté une heure. Recommandé."), "reach": 2.8})
	acts.append({"at": spots.orgue, "text": "Ouvrir la vapeur de l’orgue", "do": play, "reach": 2.8})


func far(node: Node3D) -> void:
	silhouette = outline(node, "bains_loin", 250.0)


func still_water() -> ShaderMaterial:
	if not skins.materials.has("spring"):
		var m: ShaderMaterial = clear(world.shader("water"))
		m.set_shader_parameter("choppy", 0.028)
		m.set_shader_parameter("shallow", Color(0.66, 0.93, 0.90))
		m.set_shader_parameter("deep", Color(0.10, 0.46, 0.50))
		m.set_shader_parameter("weed", Color(0.20, 0.38, 0.32))
		skins.materials.spring = skins.mirror(m)
	return skins.materials.spring


func build() -> void:
	await furnish()
	step = "vapeur"
	var o := frame.origin
	for w in sheet.get("water", []):
		await breath()
		var low := v3(w.points[0])
		var high := low
		for p in w.points:
			low = low.min(v3(p))
			high = high.max(v3(p))
		var r := maxf(high.x - low.x, high.z - low.z) * 0.5
		if r > 1.4:
			await breath()
			steam(o + (low + high) * 0.5, r, int(9 + r * 5.0))
	await breath()
	# The plume over the spring is seen from the plain.
	await breath(600)
	column = steam(spring + Vector3.UP * 0.2, 1.1, 34, 11.0, 1.15, 420.0)
	await breath(600)
	jet = fountain(spring)
	await breath()
	mist(o + Vector3(1, 1.6, -5), Vector3(19, 3.4, 19), 0.004, Color(1.0, 0.98, 0.94), RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID)
	mist(o + Vector3(-6.5, 2.6, 13.5), Vector3(12.6, 5, 6.6), 0.005, Color(1.0, 0.95, 0.86))
	await breath(600)
	motes(o + Vector3(-6.5, 2.2, 13.5), Vector3(5.5, 1.2, 3), 60)
	step = "orgue"
	for p in sheet.get("pipes", []):
		await breath(600)
		var puff := steam(here(p), 0.05, 12, 1.6, 1.5, 60.0)
		puff.emitting = false
		pipes.append([here(p), puff])
	organ = Music.new(host, spots.orgue + Vector3.UP * 1.4, "flute")
	yield_outline(silhouette)


## Soft white breath rising from a circle of radius r.
func steam(p: Vector3, r: float, amount: int, life := 6.5, rise := 0.42, reach := 110.0) -> GPUParticles3D:
	var twin := "%.2f %.2f" % [r, rise]       # the nine pipes breathe alike
	var g := particles(p, amount, life, r + life * rise + 1.0, soft[twin][0] if soft.has(twin) else null)
	g.visibility_range_end = reach
	g.randomness = 0.6
	var m: ParticleProcessMaterial = g.process_material
	if soft.has(twin):
		g.draw_pass_1 = soft[twin][1]
		steams.append(g)
		return g
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	m.emission_ring_axis = Vector3.UP
	m.emission_ring_radius = r * 0.9
	m.emission_ring_inner_radius = 0.0
	m.emission_ring_height = 0.05
	m.spread = 12.0
	m.initial_velocity_min = rise * 0.7
	m.initial_velocity_max = rise * 1.2
	m.gravity = Vector3(0.035, 0.0, 0.02)
	m.angle_min = 0.0
	m.angle_max = 360.0
	m.angular_velocity_min = -7.0
	m.angular_velocity_max = 7.0
	m.scale_min = 0.8
	m.scale_max = 1.5
	var strong := 0.095 if r > 0.4 else 0.40
	if soft.is_empty():
		soft.grow = curve([Vector2(0, 0.35), Vector2(0.4, 1.0), Vector2(1, 1.9)])
	if not soft.has(strong):
		soft[strong] = ramp([Color(1, 1, 1, 0), Color(1, 1, 1, strong), Color(1, 1, 1, 0)])
	m.scale_curve = soft.grow
	m.color_ramp = soft[strong]
	g.draw_pass_1 = cloud(1.0 if r < 0.4 else clampf(r * 0.75, 1.5, 2.8))
	soft[twin] = [m, g.draw_pass_1]
	steams.append(g)
	return g


## A wisp drawn from the weather picture instead of a plain spot.
func cloud(size: float) -> QuadMesh:
	var q := QuadMesh.new()
	q.size = Vector2.ONE * size
	if not skins.materials.has("steam"):
		skins.materials.steam = skins.own("steam")
		skins.materials.steam.set_shader_parameter("weather", skins.weather())
	q.material = skins.materials.steam
	return q


func fountain(p: Vector3) -> GPUParticles3D:
	var g := particles(p, 170, 1.5, 4.0)
	g.visibility_range_end = 200.0
	g.emitting = false
	g.preprocess = 0.0
	var m: ParticleProcessMaterial = g.process_material
	m.emission_sphere_radius = 0.16
	m.spread = 9.0
	m.initial_velocity_min = 3.5
	m.initial_velocity_max = 8.0
	m.gravity = Vector3(0, -9.8, 0)
	m.scale_min = 0.6
	m.scale_max = 1.5
	m.color_ramp = ramp([Color(1, 1, 1, 0.75), Color(1, 1, 1, 0.55), Color(1, 1, 1, 0)])
	g.draw_pass_1 = sprite(0.13, 1.0, false, Color(0.88, 0.97, 1.0))
	return g


# ---------------------------------------------------------------- what one does there

func dip(game, id: String, text: String, first: String) -> void:
	if game.hunting:
		game.notify("Pas pendant une chasse", "warn")
		return
	game.sfx("splash", spots[id], -4.0)
	if text == "":
		game.bathe()
	else:
		game.bathe(text)
	await world.get_tree().create_timer(3.4).timeout
	gift(id, first)


func play(game) -> void:
	if song >= 0 or pipes.is_empty():
		return
	song = 0
	beat = 0.9
	game.sfx("steam", spots.orgue, -2.0)
	game.notify("La source prend son souffle")


# ---------------------------------------------------------------- every frame

func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if jet:
		breath_in -= delta
		jet.emitting = breath_in < 0.0
		column.speed_scale = move_toward(column.speed_scale, 2.2 if breath_in < 1.5 else 1.0, delta)
		if breath_in < 0.0 and breath_in + delta >= 0.0:
			say("steam", spring, 4.0)
			say("splash", spring, -4.0)
		if breath_in < -5.0:
			breath_in = rng.randf_range(48.0, 75.0)
	if song >= 0:
		beat -= delta
		if beat < 0.0:
			for p in pipes:
				p[1].emitting = false
			if song >= AIR.size():
				song = -1
				gift("orgue", "L’orgue connaît encore son air par cœur")
				return
			beat += BEAT * (2.0 if song % 6 == 5 else 1.0)
			var k: int = AIR[song]
			organ.pluck(k, -4.0)
			if song % 6 == 0:
				organ.pluck(k - 12, -9.0)
			var pipe: Array = pipes[maxi(SCALE.find(k), 0)]
			pipe[1].emitting = true
			pipe[1].restart()
			song += 1
