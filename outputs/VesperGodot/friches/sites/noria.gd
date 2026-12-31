extends "res://friches/sites/wilds/kit.gd"
## La Noria: a great bucket wheel turned by the wind, and its broken aqueduct. The buckets stay level:
## one can ride them from the landing up to the channel. It waits with its brake on; whoever lets the lever
## go sees the water climb, run along the channel, fall among the stones, and the lilies open one after
## the other. Drawn by outputs/Blender/friches/wilds_noria.py.

const RUN := 0.62                 # share of the way the water spends in the channel before the fall

var wheel: MeshInstance3D
var buckets: Array[AnimatableBody3D] = []
var hub := Vector3.ZERO           # in the frame of the place
var radius := 7.0
var angle := 0.0
var speed := 0.0                  # radians per second, at full wind
var pace := 0.0                   # what it does now
var free := true                  # the brake is off
var flow := 1.0                   # 0 dry, RUN at the lip, 1 full
var bloom := 1.0                  # the lilies
var lever: MeshInstance3D
var lean := 0.42
var fall: ShaderMaterial
var foam: GPUParticles3D
var wets: Array = []              # drops under the buckets
var lilies: ShaderMaterial
var noise: AudioStreamPlayer3D


func plan() -> void:
	super()
	if spots.has("frein"):
		acts.append({"at": spots.frein, "text": "Lâcher le frein", "do": brake, "reach": 2.6})


func build() -> void:
	free = the_game() == null or bool(kept().get("tourne", false))
	flow = 1.0 if free else 0.0
	bloom = 1.0 if free or kept().has("eau") else 0.0
	lean = -0.42 if free else 0.42
	await furnish()
	await machine()
	pace = speed if free else 0.0
	var o := frame.origin
	# Under the broken channel: spray and mist; everywhere else, drops from the joints.
	mist(o + Vector3(11.6, 2.6, 17.4), Vector3(9, 7, 9), 0.020, Color(0.86, 0.95, 1.0), RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID)
	foam = spray(o + Vector3(10.2, 0.35, 17.0))
	for x in [-12.0, -5.0, 2.4]:
		await breath(600)
		drips(o + Vector3(x - 1.5, 11.6, 15.7), o + Vector3(x + 1.5, 11.6, 15.7), o.y + (0.85 if x < 0.0 else 0.05), 7)
	wets.append(drips(o + hub + Vector3(5.2, 2.0, -0.9), o + hub + Vector3(7.0, -1.0, 0.9), o.y + 0.85, 26))
	wets.append(drips(o + hub + Vector3(2.0, 5.4, -0.9), o + hub + Vector3(5.2, 3.0, 0.9), o.y + 0.85, 16))
	# This fall can stop: it has its own skin.
	if pieces.has("cascade"):
		fall = skins.material("fall").duplicate()
		pieces.cascade.set_surface_override_material(0, fall)
	await breath()
	await pads()
	noise = hum("amb_fall", o + Vector3(11.0, 1.0, 17.5), 60.0)
	water(0.0)


func machine() -> void:
	var w: Dictionary = sheet.get("wheel", {})
	if w.is_empty():
		return
	hub = v3(w.hub)
	radius = w.radius
	speed = TAU / float(w.turn)
	var mesh: ArrayMesh = await skins.fetch(Skins.MODELS + "noria_roue.res", quick)
	var trough: ArrayMesh = await skins.fetch(Skins.MODELS + "noria_auge.res", quick)
	if mesh == null or trough == null:
		return
	wheel = show_mesh(mesh, frame)
	dress(wheel)
	var shape := BoxShape3D.new()
	shape.size = v3(w.size)
	for i in int(w.count):
		await breath()
		var b := AnimatableBody3D.new()
		b.sync_to_physics = false
		b.collision_layer = 1
		b.collision_mask = 0
		var c := CollisionShape3D.new()
		c.shape = shape
		c.position.y = float(w.floor) - shape.size.y * 0.5
		b.add_child(c)
		host.add_child(b)
		var node := show_mesh(trough, Transform3D(Basis(), -hub - Vector3(radius, 0, 0)))
		dress(node)
		node.reparent(b, false)
		buckets.append(b)
	turn(0.0)
	var arm: ArrayMesh = await skins.fetch(Skins.MODELS + "noria_levier.res", quick)
	if arm and sheet.has("lever"):
		lever = show_mesh(arm, Transform3D(Basis(Vector3.BACK, lean), here(sheet.lever)), 120.0)
		dress(lever)


func dress(node: MeshInstance3D) -> void:
	node.set_instance_shader_parameter("paint", Color(0.60, 0.54, 0.44))
	node.set_instance_shader_parameter("mossy", 0.7)
	node.set_instance_shader_parameter("seed", 3.0)
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED


## Lilies on the pool of the fall and on the long basin, clear of the buckets. The nearest to the fall first.
func pads() -> void:
	step = "nénuphars"
	var spring := Vector3(11.4, 0.23, 18.6)
	var places: Array[Vector3] = []
	for i in 420:
		var p := Vector3(rng.randf_range(-17.0, -0.6), 0.85, rng.randf_range(10.9, 14.4))
		if i % 5 == 0:
			var a := rng.randf() * TAU
			p = spring + Vector3(cos(a), 0, sin(a)) * rng.randf_range(1.3, 2.9)
			if p.distance_to(Vector3(9.8, 0.2, 17.0)) < 1.9:
				continue
		elif absf(p.x - hub.x) < 4.6 and absf(p.z - hub.z) < 1.75:
			continue
		if places.all(func(q): return q.distance_to(p) > 1.12):
			places.append(p)
	lilies = await water_lilies(places.map(func(p): return [p, clampf(p.distance_to(spring) / 30.0, 0.0, 1.0)]), 75.0)


# ---------------------------------------------------------------- what one does there

func brake(game) -> void:
	free = not free
	keep("tourne", free)
	game.sfx("chain", spots.frein, -2.0)
	game.sfx("trunk_creak", frame.origin + hub, 3.0)
	if free:
		game.notify("Les voiles se gonflent. La roue hésite, puis se souvient.")
	else:
		game.notify("La roue s’endort. L’eau attendra.")


# ---------------------------------------------------------------- every frame

func turn(delta: float) -> void:
	angle = fposmod(angle + pace * delta, TAU)
	# Held by its brake, it still pulls on it when the wind blows.
	var tug := 0.012 * sin(age * 0.9) * (1.0 - pace / maxf(speed, 0.001))
	var now := angle + tug
	var spin := Transform3D(Basis(Vector3.BACK, now), Vector3.ZERO)
	wheel.transform = frame * Transform3D(Basis(), hub) * spin * Transform3D(Basis(), -hub)
	for i in buckets.size():
		var a := now + i * TAU / buckets.size()
		# Hung from its pin, a bucket sways a little.
		var sway := 0.035 * sin(age * 1.7 + i * 2.1)
		buckets[i].transform = Transform3D(Basis(Vector3.BACK, sway), frame.origin + hub + Vector3(cos(a), sin(a), 0.0) * radius)


## The water follows the wheel, the lilies follow the water.
func water(delta: float) -> void:
	var before := flow
	flow = clampf(flow + delta * (0.085 if free and pace > speed * 0.45 else (0.0 if free else -0.14)), 0.0, 1.0)
	if flow > RUN + 0.06 and before <= RUN + 0.06:
		say("splash", frame.origin + Vector3(10.2, 0.3, 17.0), 2.0)
	var falls := smoothstep(RUN, RUN + 0.10, flow)
	if fall:
		fall.set_shader_parameter("front", falls * 1.1)
		pieces.cascade.visible = falls > 0.0
	if pieces.has("canal"):
		pieces.canal.position.y = -0.25 * (1.0 - smoothstep(0.0, RUN, flow))
	if pieces.has("chute"):
		pieces.chute.position.y = -0.30 * (1.0 - smoothstep(RUN, 1.0, flow))
	if foam:
		foam.emitting = falls > 0.9
	for g in wets:
		g.emitting = pace > speed * 0.3
	if noise:
		noise.volume_db = linear_to_db(maxf(falls * 0.75, 0.001))
	if flow > 0.9 and bloom < 1.0:
		bloom = minf(1.0, bloom + delta / 11.0)
		if bloom >= 1.0:
			gift("eau", "L’eau a retrouvé son chemin, et les nénuphars l’attendaient", 60)
	if lilies:
		lilies.set_shader_parameter("grown", bloom)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if wheel == null:
		return
	pace = move_toward(pace, speed if free else 0.0, delta * speed * (0.14 if free else 0.30))
	turn(delta)
	water(delta)
	var to := -0.42 if free else 0.42
	if lever and absf(lean - to) > 0.0005:
		lean = move_toward(lean, to, delta * 1.6)
		lever.transform = Transform3D(Basis(Vector3.BACK, lean), lever.position)
	if not acts.is_empty():
		acts[0].text = "Serrer le frein" if free else "Lâcher le frein"


func spray(p: Vector3) -> GPUParticles3D:
	var g := particles(p, 46, 0.9, 3.0)
	var m: ParticleProcessMaterial = g.process_material
	m.emission_sphere_radius = 0.7
	m.spread = 65.0
	m.initial_velocity_min = 1.2
	m.initial_velocity_max = 3.0
	m.gravity = Vector3(0, -7.0, 0)
	m.color_ramp = ramp([Color(1, 1, 1, 0.0), Color(1, 1, 1, 0.5), Color(1, 1, 1, 0.0)])
	g.draw_pass_1 = sprite(0.11, 1.0, false, Color(0.86, 0.93, 0.96))
	return g
