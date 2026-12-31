extends "res://friches/sites/wilds/kit.gd"
## Le Verger clos: a walled orchard gone wild, its hives, its pigeon tower and the gardener's shed. Whoever
## pulls the cord of the tower opens the trap: the pigeons wheel over the trees, then come home to its roof
## for good. Drawn by outputs/Blender/friches/wilds_verger.py.

const Flock := preload("res://friches/sites/wilds/flock.gd")
const TOWER := Vector3(-24.0, 8.6, -18.0)      # floor of the lantern
const FLIGHT := 46.0

var birds
var home := false                 # they live here again
var blossom: GPUParticles3D
var cord: Node3D
var pull := 0.0


func plan() -> void:
	super()
	if sheet.is_empty():
		return
	acts.append({"at": here([TOWER.x + 1.75, TOWER.y + 1.35, TOWER.z + 1.0]), "text": "Tirer le cordon du pigeonnier", "do": release, "reach": 2.6})


func build() -> void:
	await furnish()
	var o := frame.origin
	mist(o + Vector3(0, 1.4, 0), Vector3(52, 5, 40), 0.0035, Color(1.0, 0.95, 0.78))
	await breath(600)
	motes(o + Vector3(0, 1.8, 0), Vector3(20, 1.6, 15), 150, Color(1.0, 0.94, 0.70))
	await breath(600)
	motes(o + Vector3(8.0, 1.5, -16.6), Vector3(2.8, 1.1, 1.8), 40)
	for b in sheet.get("bees", []):
		await breath(600)
		bees(here(b))
	await breath(600)
	drips(o + Vector3(-0.9, 1.75, 0), o + Vector3(0.9, 1.75, 0), o.y + 0.62, 6)
	await breath()
	await pigeons()
	await breath(600)
	petals()
	await breath(600)
	hang()


## Seventy pigeons, each with its place on the cone of slates or on the rail of the gallery.
func pigeons() -> void:
	step = "pigeons"
	var perches := []
	var t := frame.origin + TOWER
	while perches.size() < 70:
		var a := rng.randf() * TAU
		var r := 3.0
		var y := 1.13
		if perches.size() < 46:
			r = [2.86, 2.86, 2.86, 2.2, 1.5, 0.75][rng.randi() % 6]
			y = 2.47 + 2.3 * (1.0 - r / 2.95) + 0.06
		elif absf(angle_difference(a, 0.52)) < 0.5:
			continue
		var p := t + Vector3(cos(a) * r, y, sin(a) * r)
		if perches.all(func(q): return q.origin.distance_to(p) > 0.30):
			var way := a + rng.randf_range(-0.9, 0.9) + (PI if rng.randf() < 0.2 else 0.0)
			perches.append(Transform3D(Basis(Vector3.UP, PI * 0.5 - way), p))
	await breath()
	birds = Flock.new(self, "bird", perches)
	birds.circle(t + Vector3.UP * 2.6, frame.origin + Vector3(-5.0, 7.0, -4.0), Vector2(8.0, 23.0), Vector2(2.0, 11.0))
	home = the_game() == null or kept().has("pigeons")
	birds.set_all({"span": FLIGHT, "leave": 3.6, "perched": 1.0 if home else 0.0})


func petals() -> void:
	blossom = particles(frame.origin + Vector3(-3, 5.0, -3), 260, 9.0, 24.0)
	blossom.emitting = false
	blossom.preprocess = 0.0
	blossom.visibility_aabb = AABB(Vector3(-26, -8, -22), Vector3(52, 22, 44))
	var m: ParticleProcessMaterial = blossom.process_material
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(20, 1.6, 15)
	m.spread = 180.0
	m.initial_velocity_min = 0.3
	m.initial_velocity_max = 1.2
	m.gravity = Vector3(0.10, -0.26, 0.05)
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 2.2
	m.turbulence_noise_scale = 5.0
	m.color_ramp = ramp([Color(1, 1, 1, 0), Color(1, 1, 1, 1), Color(1, 1, 1, 0)])
	blossom.draw_pass_1 = sprite(0.050, 1.0, false, Color(0.86, 0.62, 0.62))


## The cord: hemp, and a turned handle at the height of the hand.
func hang() -> void:
	var hemp := StandardMaterial3D.new()
	hemp.albedo_color = Color(0.40, 0.31, 0.19)
	hemp.roughness = 0.95
	cord = Node3D.new()
	cord.position = here([TOWER.x + 1.75, TOWER.y + 3.1, TOWER.z + 1.0])
	host.add_child(cord)
	for d in [[0.011, 1.55, -0.78, hemp], [0.030, 0.15, -1.62, null]]:
		var c := CylinderMesh.new()
		c.top_radius = d[0] * (1.0 if d[3] else 0.7)
		c.bottom_radius = d[0]
		c.height = d[1]
		c.radial_segments = 8
		c.rings = 1
		if d[3] == null:
			var oak := hemp.duplicate()
			oak.albedo_color = Color(0.30, 0.055, 0.035)
			oak.roughness = 0.5
			c.material = oak
		else:
			c.material = hemp
		var n := put(c, Transform3D(Basis(), Vector3(0, d[2], 0)), null, 40.0)
		n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		n.reparent(cord, false)


# ---------------------------------------------------------------- what one does there

func release(game) -> void:
	if birds == null or birds.since < FLIGHT + 2.0:
		return
	var at := frame.origin + TOWER + Vector3.UP * 2.0
	birds.go()
	pull = 1.0
	blossom.emitting = true
	game.sfx("tool_tap", at, 2.0)
	if not home:
		game.notify("La trappe s’ouvre. Tout un peuple attendait derrière.")
	var tree: SceneTree = world.get_tree()
	for i in 7:
		game.sfx("wing_flap", at + Vector3(rng.randf_range(-3, 3), 1.0, rng.randf_range(-3, 3)), 2.0 - i * 0.8)
		await tree.create_timer(0.38 + 0.1 * i).timeout
	for i in 4:
		await tree.create_timer(4.5).timeout
		say("wing_flap", frame.origin + Vector3(rng.randf_range(-14, 6), 9.0, rng.randf_range(-12, 8)), -3.0)
	if not home:
		# From now on they sit here.
		home = true
		birds.set_all({"perched": 1.0})
		gift("pigeons", "Les pigeons du Verger ont retrouvé leur toit")


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if birds == null:
		return
	var before: float = birds.since
	birds.update(delta)
	if before < 24.0 and birds.since >= 24.0:
		blossom.emitting = false
	if before < FLIGHT and birds.since >= FLIGHT:
		for i in 3:
			say("bird_dove", frame.origin + TOWER + Vector3(i - 1.0, 3.4, 0.5), -2.0 - 2.0 * i)
	pull = move_toward(pull, 0.0, delta * 0.45)
	if cord:
		cord.position.y = here([0, TOWER.y + 3.1, 0]).y - 0.22 * sin(PI * smoothstep(0.55, 1.0, pull))
		cord.rotation.z = 0.10 * sin(age * 3.1) * pull + 0.012 * sin(age * 1.1)


## A few dark specks that never fly straight.
func bees(p: Vector3) -> void:
	var g := particles(p, 14, 3.2, 2.5)
	g.visibility_range_end = 32.0
	var m: ParticleProcessMaterial = g.process_material
	m.emission_sphere_radius = 0.5
	m.spread = 180.0
	m.initial_velocity_min = 0.3
	m.initial_velocity_max = 0.9
	m.gravity = Vector3.ZERO
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 3.5
	m.turbulence_noise_scale = 1.4
	m.turbulence_influence_min = 0.35
	m.turbulence_influence_max = 0.7
	g.draw_pass_1 = sprite(0.022, 1.0, false, Color(0.20, 0.12, 0.03))
