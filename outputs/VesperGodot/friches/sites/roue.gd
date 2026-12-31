extends "res://friches/sites/wilds/kit.gd"
## La Fête foraine: the great wheel seized by the wisteria, climbed up to its highest gondola, a roundabout
## that still turns when one winds it, a test of strength, two swing boats, stalls, paper lanterns that
## light up on their own every evening. Drawn by outputs/Blender/friches/wilds_roue.py.

const Music := preload("res://friches/sites/wilds/music.gd")
const TUNE := [0, 7, 12, 4, 7, 12, 5, 9, 14, 5, 9, 12, 2, 7, 11, 2, 7, 14, 0, 7, 16, 0, 7, 12,
	9, 12, 16, 9, 12, 17, 5, 9, 16, 5, 9, 14, 7, 11, 14, 7, 11, 17, 0, 7, 16, 0, 12, 12]      # semitones, a waltz of ours
const BEAT := 0.24
const SIT := 27.0                  # seconds spent up there, for a whole afternoon

var silhouette: MeshInstance3D
var ride: AnimatableBody3D
var horses: Array = []             # [node, angle, radius, phase]
var spin := 0.0
var pace := 0.0                    # radians per second
var wound := 0.0                   # seconds of clockwork left
var puck: MeshInstance3D
var throw := -1.0                  # seconds since the blow
var blow := 0.0
var boats: Array = []              # [node, axis, phase]
var music
var beat := 0.0
var note := 0
var seat: Camera3D                 # the eye of whoever sits in the highest gondola
var sat := -1.0                    # seconds since then
var hours := Vector2.ZERO          # from, and how many go by
var sight := Vector2.ZERO          # azimuth of the sun when it sets (or rises), and of the fair


func plan() -> void:
	super()
	if sheet.is_empty():
		return
	acts.append({"at": spots.manivelle, "text": "Tourner la manivelle du manège", "do": wind_up, "reach": 2.6})
	acts.append({"at": here(sheet.striker.stand), "text": "Tenter le coup de maillet", "do": strike, "reach": 2.6})
	acts.append({"at": here(sheet.vistas[0].at) + Vector3.UP * 0.55, "text": "S’asseoir jusqu’au soir", "do": sit, "reach": 2.4})


func far(node: Node3D) -> void:
	silhouette = outline(node, "roue_loin", 545.0)


func build() -> void:
	await furnish()
	await roundabout()
	await toys()
	var tips := []
	for t in sheet.get("tips", []):
		tips.append([here(t), float(t[3])])
	step = "glycine"
	await foliage("roue_glycine", tips, "glycine", 70.0, 26.0)
	await fallen()
	var o := frame.origin
	await breath(600)
	petals(o + Vector3(-3, 11, 9), Vector3(13, 9, 7), 130)
	await breath(600)
	motes(o + Vector3(1, 3.0, -10), Vector3(11, 3, 16), 90, Color(1.0, 0.92, 0.66))
	music = Music.new(host, here(sheet.ride.at) + Vector3.UP * 3.0)
	# Its thin lines would melt in the sky: the thicker drawing takes over early.
	if silhouette:
		silhouette.visibility_range_begin = 175.0


## Platform, roof and horses on one body that turns under the feet.
func roundabout() -> void:
	var r: Dictionary = sheet.ride
	var top: ArrayMesh = await skins.fetch(Skins.MODELS + "roue_manege.res", quick)
	var horse: ArrayMesh = await skins.fetch(Skins.MODELS + "roue_cheval.res", quick)
	var pole: ArrayMesh = await skins.fetch(Skins.MODELS + "roue_barre.res", quick)
	if top == null or horse == null or pole == null:
		return
	step = "manège"
	var c := here(r.at)
	ride = AnimatableBody3D.new()
	ride.sync_to_physics = false
	ride.collision_layer = 1
	ride.collision_mask = 0
	ride.position = c
	host.add_child(ride)
	for d in [[float(r.radius), float(r.floor), float(r.floor) * 0.5], [1.05, 4.0, 2.0], [float(r.radius) + 0.1, 0.5, float(r.roof) + 0.75]]:
		var s := CollisionShape3D.new()
		s.shape = CylinderShape3D.new()
		s.shape.radius = d[0]
		s.shape.height = d[1]
		s.position.y = d[2]
		ride.add_child(s)
	var node := show_mesh(top, frame)
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	node.reparent(ride)
	for h in r.horses:
		await breath()
		var a := deg_to_rad(h.angle)
		var pivot := Node3D.new()
		var x := Vector3(-sin(a), 0, cos(a))
		pivot.transform = Transform3D(Basis(x, Vector3.UP, x.cross(Vector3.UP)), Vector3(cos(a) * h.radius, r.floor, sin(a) * h.radius))
		ride.add_child(pivot)
		for mesh in [horse, pole]:
			var n := show_mesh(mesh, Transform3D())
			n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
			n.set_instance_shader_parameter("paint", Color(h.coat[0], h.coat[1], h.coat[2]))
			n.set_instance_shader_parameter("mossy", 0.35)
			n.set_instance_shader_parameter("seed", float(h.seed))
			n.reparent(pivot, false)
		var s := CollisionShape3D.new()
		s.shape = BoxShape3D.new()
		s.shape.size = Vector3(1.3, 0.55, 0.40)
		s.transform = pivot.transform.translated_local(Vector3(0, 1.10, 0))
		ride.add_child(s)
		horses.append([pivot, pivot.position.y, h.phase])
	turn(0.0)


func toys() -> void:
	var m: ArrayMesh = await skins.fetch(Skins.MODELS + "roue_palet.res", quick)
	if m:
		puck = show_mesh(m, Transform3D(Basis(), here(sheet.striker.at)), 90.0)
	m = await skins.fetch(Skins.MODELS + "roue_barque.res", quick)
	if m == null:
		return
	for i in sheet.boats.size():
		await breath()
		var d := v3(sheet.boats[i].along)
		var n := show_mesh(m, Transform3D(Basis(d, Vector3.UP, d.cross(Vector3.UP)), here(sheet.boats[i].at)))
		n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		n.set_instance_shader_parameter("mossy", 1.0 + i)
		boats.append([n, n.transform, i * 1.7])


## Petals on the ground, thick under the wheel.
func fallen() -> void:
	step = "pétales"
	var q := QuadMesh.new()
	q.size = Vector2(0.055, 0.045)
	q.orientation = PlaneMesh.FACE_Y
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.albedo_color = Color(0.70, 0.56, 0.86)
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.roughness = 0.9
	q.material = m
	var frames := []
	var tips: Array = sheet.get("tips", [])
	for i in 1500:
		if i % 50 == 0:
			await breath()
		var t: Array = tips[rng.randi() % tips.size()]
		var x: float = t[0] + rng.randfn() * 1.3
		var z: float = t[2] + rng.randfn() * 1.3
		if Vector2(x - sheet.ride.at[0], z - sheet.ride.at[2]).length() < 6.0:
			continue
		frames.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randfn() * 0.25), at(x, z, 0.035)).scaled_local(Vector3.ONE * rng.randf_range(0.7, 1.5)))
	await breath(300)
	crowd(q, frames, null, 45.0, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)


func petals(center: Vector3, half: Vector3, amount: int) -> void:
	var g := particles(center, amount, 11.0, 14.0)
	g.visibility_aabb = AABB(-half * 1.6 - Vector3(0, 12, 0), half * 3.2 + Vector3(0, 12, 0))
	var m: ParticleProcessMaterial = g.process_material
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = half
	m.spread = 180.0
	m.initial_velocity_min = 0.05
	m.initial_velocity_max = 0.3
	m.gravity = Vector3(0.05, -0.16, -0.03)
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 0.6
	m.turbulence_noise_scale = 4.0
	m.angle_min = -180.0
	m.angle_max = 180.0
	m.color_ramp = ramp([Color(1, 1, 1, 0), Color(1, 1, 1, 1), Color(1, 1, 1, 0)])
	g.draw_pass_1 = sprite(0.055, 1.0, false, Color(0.72, 0.58, 0.88))


# ---------------------------------------------------------------- what one does there

func wind_up(game) -> void:
	if ride == null:
		return
	wound = 48.0
	beat = 0.0
	note = 0
	game.sfx("chain", spots.manivelle, -4.0)
	game.notify("Le manège se souvient : montez vite")


func strike(game) -> void:
	if puck == null or throw >= 0.0:
		return
	blow = clampf(0.52 + 0.5 * pow(rng.randf(), 0.7), 0.5, 1.0)
	throw = 0.0
	game.sfx("hit_hard", here(sheet.striker.stand), 0.0)
	game.shake(0.25)
	var tree: SceneTree = world.get_tree()
	await tree.create_timer(0.5).timeout
	if blow > 0.93:
		game.sfx("bell_hum", here(sheet.striker.at) + Vector3.UP * float(sheet.striker.rise), 4.0)
		if kept().has("cloche"):
			game.notify("La cloche sonne. Quelque part, un hibou applaudit.")
		else:
			gift("cloche", "La cloche sonne. Quelque part, un hibou applaudit.")
	else:
		game.notify("Presque : %d sur 12" % int(blow * 12.0))


## The afternoon goes by in half a minute, seen from the best seat of the valley.
func sit(game) -> void:
	if sat >= 0.0:
		return
	if game.hunting:
		game.notify("Pas pendant une chasse", "warn")
		return
	var light = world.light
	var dark := dusk_soon(light.hour)
	var to := 6.9 if dark else 21.4
	hours = Vector2(light.hour, fposmod(to - light.hour, 24.0))
	sat = 0.0
	note = 0
	beat = 1.6
	game.input_enabled = false
	game.fade_target = 1.0
	await world.get_tree().create_timer(0.7).timeout
	# Where will the sun be? Asked behind the curtain.
	light.set_hour(5.9 if dark else 19.7)
	var s: Vector3 = light.to_sun
	light.set_hour(hours.x)
	sight.x = atan2(-s.x, -s.z)
	var fair: Vector3 = here(sheet.ride.at) - here(sheet.vistas[0].at)
	sight.y = sight.x + clampf(angle_difference(sight.x, atan2(-fair.x, -fair.z)), -1.5, 1.5)
	if seat == null:
		seat = Camera3D.new()
		seat.near = 0.05
		seat.far = game.cam.far
		host.add_child(seat)
	seat.fov = 68.0
	game.player.vm.hide()
	look()
	seat.current = true
	game.plus.view = seat
	game.fade_target = 0.0
	game.notify("Rien ne presse. F pour se lever.")


## From nine in the evening on, one waits for the morning.
func dusk_soon(hour: float) -> bool:
	return hour > 20.2 or hour < 5.6


func look() -> void:
	var k := clampf(sat / SIT, 0.0, 1.0)
	var turn := smoothstep(0.50, 0.95, k)
	var sway := sin(age * 0.8) * 0.012
	seat.position = here(sheet.vistas[0].at) + Vector3(0, 1.22, 0) + Vector3(sin(age * 0.8) * 0.03, 0, cos(age * 0.63) * 0.02)
	seat.rotation = Vector3(lerpf(0.02, -0.36, turn) + sin(age * 0.51) * 0.008, lerpf(sight.x - 0.22 * (1.0 - k), sight.y, turn), sway)


func wait(delta: float) -> void:
	var game = the_game()
	sat += delta
	if seat == null or game == null or game.plus.view != seat:
		return
	# Nothing but the valley, once the words have been read.
	game.hud.modulate.a = 1.0 - smoothstep(4.0, 6.0, sat) * (1.0 - smoothstep(SIT - 0.5, SIT, sat))
	var k := clampf((sat - 0.9) / (SIT - 1.5), 0.0, 1.0)
	world.light.set_hour(hours.x + hours.y * (k * k * (3.0 - 2.0 * k)))
	look()
	beat -= delta
	if beat < 0.0 and k < 0.93:
		# The waltz of the roundabout, very slow, from below.
		beat += 0.44
		music.pluck(TUNE[note % TUNE.size()], -13.0 if note % 3 else -9.0, 0.5)
		note += 1
	if sat > 2.0 and sat < SIT - 1.0 and Input.is_physical_key_pressed(KEY_F):
		# Up before the end: the clock stops where it is.
		hours = Vector2(world.light.hour, 0.0)
		sat = SIT - 1.0
	if sat > SIT - 0.8:
		game.fade_target = 1.0
	if sat > SIT:
		sat = -1.0
		game.hud.modulate.a = 1.0
		game.plus.view = null
		game.cam.current = true
		game.player.vm.show()
		game.set_playing(true)
		game.fade_target = 0.0
		game.sfx("rest")
		if kept().has("soir"):
			game.notify("La vallée n’a pas bougé. Vous, un peu.")
		else:
			gift("soir", "Si elle s’arrête en haut, c’est qu’il y avait quelque chose à voir", 60)


func sing(delta: float) -> void:
	beat -= delta * clampf(pace / 0.42, 0.35, 1.0)
	if beat > 0.0:
		return
	beat += BEAT
	music.pluck(TUNE[note % TUNE.size()], -5.0 if note % 3 == 0 else -9.0, clampf(0.80 + pace * 0.48, 0.8, 1.0))
	note += 1


# ---------------------------------------------------------------- every frame

func turn(delta: float) -> void:
	spin = fposmod(spin + pace * delta, TAU * 60.0)
	ride.transform = Transform3D(Basis(Vector3.UP, -spin), ride.position)
	for h in horses:
		h[0].position.y = h[1] + 0.15 * sin(spin * 5.0 + h[2])


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if sat >= 0.0:
		wait(delta)
	elif acts.size() > 2:
		acts[2].text = "S’asseoir jusqu’au matin" if dusk_soon(world.light.hour) else "S’asseoir jusqu’au soir"
	if ride:
		wound = maxf(0.0, wound - delta)
		# Left alone, it still drifts when the wind leans on the roof.
		var breeze := 0.022 * (0.5 + 0.5 * sin(age * 0.21))
		pace = move_toward(pace, 0.42 if wound > 6.0 else breeze, delta * (0.10 if wound > 6.0 else 0.055))
		skins.glee = move_toward(skins.glee, 1.0 if wound > 0.0 else 0.0, delta * 0.5)
		turn(delta)
		if pace > 0.06 and wound > 0.0 and music:
			sing(delta)
	if throw >= 0.0 and puck:
		throw += delta
		var up := blow * (1.0 - pow(maxf(1.0 - throw / 0.5, 0.0), 2.0)) if throw < 0.5 else blow - 2.6 * pow(maxf(throw - 0.62, 0.0), 2.0)
		if throw > 0.5 and up <= 0.0:
			throw = -1.0
			up = 0.0
		puck.position.y = here(sheet.striker.at).y + maxf(up, 0.0) * float(sheet.striker.rise)
	for b in boats:
		var a := (0.055 + 0.03 * sin(age * 0.17 + b[2])) * sin(age * 1.75 + b[2])
		b[0].transform = b[1] * Transform3D(Basis(Vector3.BACK, a), Vector3.ZERO)
