extends "res://friches/sites/wilds/kit.gd"
## La Grande Serre: nave, rotunda and dome of glass and cast iron. The west still holds its beds, its
## orange trees and its galleries; the east went down into the water; the palms went through the roof.
## The gardeners' valve still opens: it rains under the dome, and nowhere else, and whoever turns his back
## to the sun finds a rainbow at home. Drawn by outputs/Blender/friches/wilds_orangerie.py.

const RAIN := 48.0                # seconds
const HIGH := 13.6                # of the crown of pipes under the gallery
const VALVE := Vector3(-6.7, 0.0, 4.9)

var silhouette: MeshInstance3D
var tap: Node3D                   # the wheel of the valve
var pour := -1.0                  # seconds since it was opened
var wet_air := 0.0
var drops: Array = []
var bow: ShaderMaterial
var song: AudioStreamPlayer3D


func plan() -> void:
	super()
	if sheet.is_empty():
		return
	acts.append({"at": here([VALVE.x, VALVE.y + 1.15, VALVE.z]), "text": "Ouvrir la vanne des pluies", "do": open_rain, "reach": 2.7})


func far(node: Node3D) -> void:
	silhouette = outline(node, "orangerie_loin", 555.0)


func build() -> void:
	await furnish()
	var o := frame.origin
	# Warm damp air: the sun draws green shafts between the ribs.
	mist(o + Vector3(0, 13.0, 0), Vector3(23, 28, 23), 0.016, Color(0.72, 1.0, 0.66))
	mist(o + Vector3(-22, 6.5, 0), Vector3(25, 13, 21), 0.018, Color(0.72, 1.0, 0.66))
	await breath(600)
	motes(o + Vector3(0, 7.0, 0), Vector3(9, 7, 9), 110, Color(0.95, 1.0, 0.72))
	await breath(600)
	motes(o + Vector3(-22, 5.0, 0), Vector3(11, 5, 9), 90, Color(0.95, 1.0, 0.72))
	await breath(600)
	drips(o + Vector3(-3, 7.2, 9.4), o + Vector3(3, 7.2, 9.2), o.y + 0.35, 9)
	await breath(600)
	drips(o + Vector3(17, 7.2, -5.0), o + Vector3(27, 6.4, -5.0), o.y + 0.45, 12)
	await breath(600)
	valve()
	await breath(600)
	shower()
	yield_outline(silhouette)


func metal(color: Color, rough: float, shine := 0.85) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	m.metallic = shine
	m.roughness = rough
	return m


## A stand pipe of green copper by the basin, and its red wheel worn by hands.
func valve() -> void:
	step = "vanne"
	var foot := here([VALVE.x, VALVE.y, VALVE.z])
	var copper := metal(Color(0.20, 0.33, 0.26), 0.7, 0.35)
	var brass := metal(Color(0.62, 0.40, 0.14), 0.36)
	var red := metal(Color(0.36, 0.045, 0.03), 0.5, 0.1)
	for d in [[0.055, 0.98, 0.49, copper], [0.10, 0.05, 0.03, copper], [0.085, 0.05, 0.62, brass], [0.085, 0.16, 0.95, brass], [0.022, 0.14, 1.09, brass]]:
		var c := CylinderMesh.new()
		c.top_radius = d[0]
		c.bottom_radius = d[0] * (1.0 if d[0] < 0.09 else 1.15)
		c.height = d[1]
		c.radial_segments = 14
		c.rings = 1
		c.material = d[3]
		put(c, Transform3D(Basis(), foot + Vector3.UP * d[2]), null, 70.0).gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	solid(foot + Vector3.UP * 0.55, Basis(), Vector3(0.16, 1.1, 0.16))
	tap = Node3D.new()
	tap.position = foot + Vector3.UP * 1.16
	host.add_child(tap)
	var rim := TorusMesh.new()
	rim.inner_radius = 0.165
	rim.outer_radius = 0.200
	rim.rings = 26
	rim.ring_segments = 8
	rim.material = red
	put(rim, Transform3D(), null, 70.0).reparent(tap, false)
	for i in 4:
		var s := CylinderMesh.new()
		s.top_radius = 0.011
		s.bottom_radius = 0.014
		s.height = 0.18
		s.radial_segments = 6
		s.rings = 1
		s.material = red
		var out := Vector3.RIGHT.rotated(Vector3.UP, i * PI * 0.5)
		put(s, Transform3D(Basis(Vector3.UP, out, Vector3.UP.cross(out)), out * 0.09), null, 40.0).reparent(tap, false)


## Rain of the whole rotunda, kept asleep, and the arch it carries.
func shower() -> void:
	step = "pluie"
	var o := frame.origin
	for d in [[Vector3(0, HIGH, 0), 9.6, 1700], [Vector3(0, HIGH, 0), 4.5, 420]]:
		var g := particles(o + d[0], d[2], 1.32, 12.0)
		g.visibility_aabb = AABB(Vector3(-11, -15, -11), Vector3(22, 17, 22))
		g.emitting = false
		g.preprocess = 0.0
		var m: ParticleProcessMaterial = g.process_material
		m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
		m.emission_ring_axis = Vector3.UP
		m.emission_ring_radius = d[1]
		m.emission_ring_inner_radius = 0.0
		m.emission_ring_height = 0.6
		m.direction = Vector3.DOWN
		m.spread = 3.0
		m.initial_velocity_min = 3.2
		m.initial_velocity_max = 4.4
		m.gravity = Vector3(0, -9.8, 0)
		m.color_ramp = ramp([Color(1, 1, 1, 0.0), Color(1, 1, 1, 1.0), Color(1, 1, 1, 0.8)])
		var q := QuadMesh.new()
		q.size = Vector2(0.013, 0.46)
		var skin := StandardMaterial3D.new()
		skin.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
		skin.billboard_keep_scale = true
		skin.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		skin.vertex_color_use_as_albedo = true
		skin.albedo_color = Color(0.86, 0.96, 0.93, 0.50)
		skin.roughness = 0.1
		q.material = skin
		g.draw_pass_1 = q
		drops.append(g)
	# What bounces on the paving and on the leaves.
	var bounce := particles(o + Vector3(0, 0.35, 0), 520, 0.42, 11.0)
	bounce.emitting = false
	bounce.preprocess = 0.0
	var b: ParticleProcessMaterial = bounce.process_material
	b.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	b.emission_ring_axis = Vector3.UP
	b.emission_ring_radius = 10.0
	b.emission_ring_inner_radius = 0.0
	b.emission_ring_height = 0.05
	b.spread = 50.0
	b.initial_velocity_min = 0.7
	b.initial_velocity_max = 1.6
	b.gravity = Vector3(0, -8.0, 0)
	b.color_ramp = ramp([Color(1, 1, 1, 0.6), Color(1, 1, 1, 0.4), Color(1, 1, 1, 0.0)])
	bounce.draw_pass_1 = sprite(0.035, 1.0, false, Color(0.80, 0.92, 0.88))
	drops.append(bounce)
	bow = skins.own("arc")
	var room := CylinderMesh.new()
	room.top_radius = 9.8
	room.bottom_radius = 9.8
	room.height = HIGH
	room.radial_segments = 40
	room.rings = 1
	room.cap_top = false
	room.cap_bottom = false
	room.material = bow
	put(room, Transform3D(Basis(), o + Vector3.UP * HIGH * 0.5), null, 90.0, false).gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	bow.set_shader_parameter("levels", Vector2(o.y - 1.0, o.y + HIGH))
	song = hum("amb_rain_roof", o + Vector3(0, 4, 0), 55.0)


# ---------------------------------------------------------------- what one does there

func open_rain(game) -> void:
	if pour >= 0.0 or drops.is_empty():
		return
	pour = 0.0
	game.sfx("pipe_knock", acts[0].at, 0.0)
	game.sfx("chain", acts[0].at, -8.0)
	game.notify("Les tuyaux toussent. Puis il pleut, ici et nulle part ailleurs.")
	var tree: SceneTree = world.get_tree()
	await tree.create_timer(1.1).timeout
	say("pipe_knock", frame.origin + Vector3(4, 9, -3), 2.0)
	await tree.create_timer(12.0).timeout
	gift("pluie", "Sous la verrière, dos au soleil, on a son arc-en-ciel à soi")


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if bow == null:
		return
	if pour >= 0.0:
		pour += delta
		if pour > RAIN:
			pour = -1.0
	var on := pour > 1.6 and pour < RAIN - 3.0
	for g in drops:
		g.emitting = on
	wet_air = move_toward(wet_air, 1.0 if on else 0.0, delta / (4.0 if on else 6.0))
	if song:
		song.volume_db = linear_to_db(maxf(wet_air * 0.8, 0.001))
	var light = world.light
	bow.set_shader_parameter("to_sun", light.to_sun)
	bow.set_shader_parameter("force", wet_air * 0.20 * (1.0 - light.night) * smoothstep(0.02, 0.2, light.to_sun.y))
	if pour >= 0.0:
		# Opened by hand; it closes by itself, tooth by tooth.
		tap.rotation.y = TAU * 1.25 * (smoothstep(0.0, 1.4, pour) - smoothstep(RAIN - 6.0, RAIN, pour))
