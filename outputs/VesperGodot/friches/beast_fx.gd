extends Node3D
## Everything the creatures throw, break or stir up: particles, warning marks, shockwaves,
## projectiles, strikes from the ground or the sky, lingering clouds. One instance per game.
## Hazards run in tick(), without a window too; the visual side is skipped when headless.

const Model := preload("res://friches/beast_model.gd")

const KINDS := {   # particle recipes: count, life, speed, spread, gravity, drag, size, growth, colour
	"dust": {"n": 14, "life": 1.7, "v": 2.6, "up": 0.5, "spread": 80.0, "g": -0.25, "drag": 2.4, "size": 1.15, "grow": 2.3, "c": Color(0.47, 0.45, 0.40, 0.24), "puff": true},
	"mud": {"n": 16, "life": 1.1, "v": 5.5, "up": 1.0, "spread": 55.0, "g": -9.8, "drag": 0.4, "size": 0.12, "grow": 1.0, "c": Color(0.20, 0.155, 0.11, 1.0), "mesh": "lump"},
	"rock": {"n": 14, "life": 1.5, "v": 7.0, "up": 1.0, "spread": 60.0, "g": -12.0, "drag": 0.2, "size": 0.15, "grow": 1.0, "c": Color(0.29, 0.27, 0.24, 1.0), "mesh": "lump"},
	"bark": {"n": 14, "life": 1.4, "v": 6.0, "up": 0.9, "spread": 70.0, "g": -10.0, "drag": 0.7, "size": 0.16, "grow": 1.0, "c": Color(0.30, 0.22, 0.15, 1.0), "mesh": "splinter"},
	"glass": {"n": 18, "life": 1.3, "v": 7.5, "up": 0.8, "spread": 75.0, "g": -10.0, "drag": 0.3, "size": 0.15, "grow": 1.0, "c": Color(0.55, 0.80, 0.72, 1.0), "mesh": "splinter", "shiny": true},
	"leaf": {"n": 22, "life": 2.8, "v": 3.4, "up": 1.0, "spread": 85.0, "g": -1.6, "drag": 1.6, "size": 0.11, "grow": 1.0, "c": Color(0.33, 0.38, 0.15, 1.0), "mesh": "leaf"},
	"petal": {"n": 40, "life": 3.6, "v": 3.8, "up": 1.0, "spread": 85.0, "g": -0.9, "drag": 1.7, "size": 0.09, "grow": 1.0, "c": Color(0.86, 0.76, 0.74, 1.0), "mesh": "leaf"},
	"sap": {"n": 14, "life": 0.9, "v": 5.0, "up": 0.7, "spread": 50.0, "g": -11.0, "drag": 0.2, "size": 0.09, "grow": 0.7, "c": Color(0.80, 0.42, 0.08, 1.0), "mesh": "drop", "shiny": true},
	"pollen": {"n": 26, "life": 3.6, "v": 2.4, "up": 0.3, "spread": 60.0, "g": 0.10, "drag": 1.4, "size": 1.5, "grow": 2.2, "c": Color(0.74, 0.66, 0.36, 0.13), "puff": true},
	"spark": {"n": 20, "life": 0.55, "v": 7.0, "up": 0.6, "spread": 90.0, "g": -5.0, "drag": 1.5, "size": 0.055, "grow": 0.3, "c": Color(0.62, 0.84, 1.0, 1.0), "mesh": "drop", "glow": 5.0},
	"spray": {"n": 18, "life": 1.0, "v": 5.5, "up": 1.0, "spread": 45.0, "g": -8.0, "drag": 0.6, "size": 0.7, "grow": 1.8, "c": Color(0.78, 0.83, 0.82, 0.32), "puff": true},
	"sand": {"n": 18, "life": 1.4, "v": 5.5, "up": 1.0, "spread": 50.0, "g": -5.0, "drag": 1.3, "size": 0.70, "grow": 2.0, "c": Color(0.44, 0.39, 0.30, 0.42), "puff": true},
	"grit": {"n": 44, "life": 1.2, "v": 7.0, "up": 1.0, "spread": 42.0, "g": -11.0, "drag": 0.3, "size": 0.055, "grow": 1.0, "c": Color(0.47, 0.40, 0.29, 1.0), "mesh": "chunk"},
	"foam": {"n": 110, "life": 1.1, "v": 7.0, "up": 1.2, "spread": 34.0, "g": -11.0, "drag": 0.3, "size": 0.017, "grow": 0.8, "c": Color(0.50, 0.60, 0.61, 1.0), "mesh": "drop", "shiny": true},
	"ember": {"n": 26, "life": 2.1, "v": 3.4, "up": 0.9, "spread": 60.0, "g": 0.7, "drag": 1.3, "size": 0.040, "grow": 0.3, "c": Color(1.0, 0.36, 0.07, 1.0), "mesh": "drop", "glow": 7.0},
	"slag": {"n": 16, "life": 1.3, "v": 6.5, "up": 1.0, "spread": 55.0, "g": -11.0, "drag": 0.2, "size": 0.10, "grow": 0.8, "c": Color(1.0, 0.24, 0.035, 1.0), "mesh": "chunk", "glow": 3.0},
	"flame": {"n": 12, "life": 0.75, "v": 4.5, "up": 0.5, "spread": 24.0, "g": 3.0, "drag": 1.8, "size": 0.75, "grow": 2.3, "c": Color(1.0, 0.42, 0.10, 0.42), "puff": true, "fire": Color(4.2, 1.15, 0.16)},
	"soot": {"n": 9, "life": 2.8, "v": 1.6, "up": 1.0, "spread": 40.0, "g": 0.8, "drag": 1.2, "size": 0.9, "grow": 2.8, "c": Color(0.075, 0.068, 0.062, 0.30), "puff": true},
	"steam": {"n": 9, "life": 2.0, "v": 2.4, "up": 1.0, "spread": 35.0, "g": 1.3, "drag": 1.5, "size": 0.7, "grow": 2.8, "c": Color(0.80, 0.82, 0.82, 0.17), "puff": true},
	"breath": {"n": 5, "life": 0.9, "v": 2.4, "up": 0.1, "spread": 16.0, "g": 0.25, "drag": 2.0, "size": 0.32, "grow": 2.6, "c": Color(0.62, 0.63, 0.63, 0.045), "puff": true},
}
const SHOTS := {   # radius (hit), gravity, look
	"clod": {"r": 0.45, "g": 14.0, "mesh": "boulder", "size": 0.55, "c": Color(0.21, 0.165, 0.12), "land": "mud"},
	"boulder": {"r": 0.8, "g": 12.0, "mesh": "boulder", "size": 1.05, "c": Color(0.40, 0.37, 0.32), "land": "rock"},
	"shard": {"r": 0.32, "g": 0.0, "mesh": "lance", "size": 0.9, "c": Color(0.45, 0.72, 0.64), "land": "glass"},
	"sand": {"r": 0.42, "g": 14.0, "mesh": "boulder", "size": 0.42, "c": Color(0.52, 0.45, 0.33), "land": "sand"},
	"grains": {"r": 0.30, "g": 14.0, "mesh": "boulder", "size": 0.13, "c": Color(0.52, 0.45, 0.33), "land": "sand"},
	"jet": {"r": 0.42, "g": 6.0, "mesh": "", "size": 0.3, "c": Color(0.8, 0.88, 0.88), "land": "spray", "trail": "foam"},
	"slag": {"r": 0.45, "g": 13.0, "mesh": "boulder", "size": 0.48, "c": Color(1.0, 0.35, 0.08), "land": "slag", "light": 1.6},
	"storm": {"r": 0.75, "g": 0.0, "mesh": "ball", "size": 0.50, "c": Color(0.30, 0.55, 0.95), "land": "spark", "light": 2.0},
	"seed": {"r": 0.5, "g": 0.0, "mesh": "ball", "size": 0.30, "c": Color(1.0, 0.66, 0.24), "land": "petal", "light": 1.6},
}

static var meshes := {}

var game = null
var quiet := false                  # headless: hazards only
var pools := {}
var shots: Array = []
var strikes: Array = []
var waves: Array = []
var clouds: Array = []
var pieces: Array = []              # wreckage falling off a creature, until it lies still
var fades: Array = []               # [node, time left, total, callable(k)]
var landed := 0                     # hits taken by the hunter (checks)


## Its flames, rings and dust have a layer of their own: the marks left by shots and frost must not print on them.
const LAYER := 4


static func of(g) -> Node3D:
	var f = g.get_node_or_null("BeastFx")
	if f == null:
		f = load("res://friches/beast_fx.gd").new()
		f.name = "BeastFx"
		f.game = g
		f.quiet = DisplayServer.get_name() == "headless"
		g.add_child(f)
	return f


func _process(delta: float) -> void:
	if not has_meta("manual"):
		tick(minf(delta, 0.05))


func height(p: Vector3) -> float:
	return game.world.terrain.height(p.x, p.z)


func floor_at(p: Vector3) -> Vector3:
	return Vector3(p.x, height(p), p.z)


# ---------------------------------------------------------------- the hunter

func capsule() -> Array:
	var p = game.player
	if p == null or not is_instance_valid(p) or not p.has_method("hurt_capsule"):
		return []
	return p.hurt_capsule()


## True when a sphere meets the hunter's body.
func touches(center: Vector3, radius: float) -> bool:
	var c := capsule()
	if c.is_empty():
		return false
	var q := Geometry3D.get_closest_point_to_segment(center, c[0], c[1])
	return q.distance_to(center) < radius + float(c[2])


func strike_player(amount: float, from: Vector3, knock: int) -> bool:
	var ok: bool = game.player.hurt(amount, from, knock)
	if ok:
		landed += 1
	return ok


# ---------------------------------------------------------------- particles

static func shape(kind: String) -> Mesh:
	if meshes.has(kind):
		return meshes[kind]
	var mesh: Mesh
	match kind:
		"puff":
			var q := QuadMesh.new()
			q.size = Vector2.ONE
			mesh = q
		"drop":
			var s := SphereMesh.new()
			s.radius = 0.5; s.height = 1.0; s.radial_segments = 8; s.rings = 4
			mesh = s
		"ball":
			var s := SphereMesh.new()
			s.radius = 1.0; s.height = 2.0; s.radial_segments = 28; s.rings = 16
			mesh = s
		"leaf":
			mesh = facets([Vector3(-0.5, 0, 0), Vector3(0, 0.12, 0.28), Vector3(0.5, 0, 0), Vector3(0, 0.12, -0.28)], [0, 1, 2, 0, 2, 3])
		"splinter", "lance":
			var w := 0.16 if kind == "splinter" else 0.085
			mesh = facets([Vector3(0, 0, -0.75), Vector3(w, 0.02, 0.1), Vector3(0, w * 0.8, 0.16), Vector3(-w, 0, 0.08), Vector3(0, -w * 0.7, 0.12), Vector3(0.01, 0, 0.45)],
				[0, 2, 1, 0, 3, 2, 0, 4, 3, 0, 1, 4, 5, 1, 2, 5, 2, 3, 5, 3, 4, 5, 4, 1])
		_:      # chunk (grains), lump (thrown earth and stones), boulder: dented
			var src := SphereMesh.new()
			src.radius = 0.5; src.height = 1.0
			src.radial_segments = {"chunk": 7, "lump": 16}.get(kind, 30)
			src.rings = {"chunk": 4, "lump": 9}.get(kind, 18)
			var a := src.get_mesh_arrays()
			var noise := FastNoiseLite.new()
			noise.frequency = {"chunk": 1.1, "lump": 1.35}.get(kind, 1.6)
			noise.fractal_octaves = 3
			var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			for i in v.size():
				var n := noise.get_noise_3dv(v[i] * 1.6 + Vector3(3, 1, 7))
				var step := snappedf(n, 0.16)
				v[i] *= (1.0 + {"chunk": 0.75, "lump": 0.95}.get(kind, 0.42) * lerpf(n, step, 0.6))
				if kind != "chunk":        # a slab torn from the street, not a star
					v[i].y *= 0.62
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			if kind == "chunk":
				st.set_smooth_group(-1)
			var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
			for i: int in a[Mesh.ARRAY_INDEX]:
				st.set_uv(uv[i] * Vector2(2, 1))
				st.add_vertex(v[i])
			st.generate_normals()
			st.generate_tangents()
			mesh = st.commit()
	meshes[kind] = mesh
	return mesh


static func facets(v: Array, idx: Array) -> Mesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)
	for i in idx:
		st.add_vertex(v[i])
	st.generate_normals()
	return st.commit()


static func clod_material(kind: String) -> ShaderMaterial:
	var id := kind + "_mat"
	if not meshes.has(id):
		var m := ShaderMaterial.new()
		m.shader = load("res://friches/beast_clod.gdshader")
		m.set_shader_parameter("rock_map", Model.texture(Model.TEX + "d_rock_c.webp"))
		m.set_shader_parameter("rock_normal", Model.texture(Model.TEX + "d_rock_n.jpg", true))
		m.set_shader_parameter("sod", 1.0 if kind == "clod" else 0.0)
		m.set_shader_parameter("tinted", 1.0 if kind == "lump" else 0.0)
		if kind == "sand":
			m.set_shader_parameter("stone", Color(0.70, 0.62, 0.49))
			m.set_shader_parameter("soil", Color(0.62, 0.54, 0.41))
		elif kind == "slag":
			m.set_shader_parameter("stone", Color(0.30, 0.27, 0.26))
			m.set_shader_parameter("soil", Color(0.16, 0.13, 0.12))
			m.set_shader_parameter("heat", 1.0)
		meshes[id] = m
	return meshes[id]


func solid_material(c: Color, shiny := false, glow := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.12 if shiny else 0.9
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.vertex_color_use_as_albedo = true
	if glow > 0.0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = glow
	return m


func emitter(kind: String) -> GPUParticles3D:
	var k: Dictionary = KINDS[kind]
	var p := GPUParticles3D.new()
	p.one_shot = true
	p.explosiveness = 0.92
	p.emitting = false
	p.lifetime = k.life
	p.amount = k.n
	p.local_coords = false
	var pm := ParticleProcessMaterial.new()
	pm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	pm.spread = k.spread
	pm.gravity = Vector3(0, k.g, 0)
	pm.damping_min = k.drag * 0.7
	pm.damping_max = k.drag * 1.3
	pm.angle_min = -180.0
	pm.angle_max = 180.0
	pm.lifetime_randomness = 0.35
	var curve := Curve.new()
	curve.max_value = 4.0
	curve.add_point(Vector2(0, 0.45 if k.has("puff") else 1.0))
	curve.add_point(Vector2(0.8, k.grow))
	curve.add_point(Vector2(1, k.grow if k.has("puff") else 0.0))
	var ct := CurveTexture.new()
	ct.curve = curve
	pm.scale_curve = ct
	if k.has("puff"):
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 0))
		g.set_color(1, Color(1, 1, 1, 0))
		g.add_point(0.08, Color(1, 1, 1, 1))
		g.add_point(0.45, Color(1, 1, 1, 0.65))
		var gt := GradientTexture1D.new()
		gt.gradient = g
		pm.color_ramp = gt
	else:
		pm.set_particle_flag(ParticleProcessMaterial.PARTICLE_FLAG_ROTATE_Y, false)
		pm.angular_velocity_min = -500.0
		pm.angular_velocity_max = 500.0
	p.process_material = pm
	p.draw_pass_1 = shape("puff" if k.has("puff") else k.mesh)
	p.material_override = Model.material("beast_puff", {"glow": Vector3(k.fire.r, k.fire.g, k.fire.b)} if k.has("fire") else {}) if k.has("puff") else clod_material("lump") if k.mesh == "lump" else solid_material(Color.WHITE if not k.has("glow") else k.c, k.get("shiny", false), k.get("glow", 0.0))
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.visibility_aabb = AABB(Vector3(-12, -6, -12), Vector3(24, 20, 24))
	p.layers = LAYER
	add_child(p)
	return p


## One burst. power scales the number, the speed and the size.
func burst(kind: String, at: Vector3, dir := Vector3.UP, power := 1.0, tint = null) -> void:
	if quiet:
		return
	if not pools.has(kind):
		pools[kind] = []
	var pool: Array = pools[kind]
	var p: GPUParticles3D = null
	for e: GPUParticles3D in pool:
		if not e.emitting:
			p = e
			break
	if p == null:
		if pool.size() >= 10:
			p = pool[randi() % pool.size()]
		else:
			p = emitter(kind)
			pool.append(p)
	var k: Dictionary = KINDS[kind]
	var pm := p.process_material as ParticleProcessMaterial
	var c: Color = tint if tint is Color else k.c
	pm.color = c
	pm.direction = (dir.normalized() + Vector3.UP * float(k.up)).normalized()
	pm.initial_velocity_min = k.v * 0.35 * sqrt(power)
	pm.initial_velocity_max = k.v * 1.15 * sqrt(power)
	pm.scale_min = k.size * 0.55 * sqrt(power)
	pm.scale_max = k.size * 1.35 * sqrt(power)
	pm.emission_sphere_radius = 0.25 * power
	p.amount_ratio = clampf(power * 0.6, 0.3, 1.0)
	p.global_position = at
	p.restart()
	p.emitting = true


## A steady jet, driven by its owner (place and orient the node: it blows towards -z).
func stream(kind: String, amount: int, life: float, v: float, spread: float, size: float) -> GPUParticles3D:
	if quiet:
		return null
	var p := emitter(kind)
	p.one_shot = false
	p.explosiveness = 0.0
	p.amount = amount
	p.lifetime = life
	p.visibility_aabb = AABB(Vector3(-20, -10, -20), Vector3(40, 24, 40))
	var pm := p.process_material as ParticleProcessMaterial
	pm.direction = Vector3(0, 0, -1)
	pm.spread = spread
	pm.initial_velocity_min = v * 0.75
	pm.initial_velocity_max = v * 1.15
	pm.scale_min = size * 0.6
	pm.scale_max = size * 1.4
	pm.color = KINDS[kind].c
	pm.emission_sphere_radius = 0.16
	p.emitting = true
	return p


## A long flame, marched in its own box (beast_jet.gdshader). Place it at the mouth: it blows towards -z.
func jet() -> MeshInstance3D:
	if quiet:
		return null
	var m := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(7.2, 6.6, 16.2)
	m.mesh = box
	m.mesh = shifted(box, Vector3(0, 0.3, -7.9))
	m.material_override = Model.material("beast_jet")
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.layers = LAYER
	add_child(m)
	return m


static func shifted(source: Mesh, by: Vector3) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.append_from(source, 0, Transform3D(Basis(), by))
	return st.commit()


func fade(node: Node, seconds: float, apply := Callable()) -> void:
	fades.append([node, seconds, seconds, apply])


func mark(at: Vector3, radius: float, color: Color, mode := 0, strength := 1.0) -> MeshInstance3D:
	if quiet:
		return null
	var mi := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = Vector3(radius * 2.1, 5.0, radius * 2.1)
	b.flip_faces = true
	mi.mesh = b
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.material_override = Model.material("beast_ring", {"color": color, "radius": radius, "mode": mode, "strength": strength})
	mi.layers = LAYER
	add_child(mi)
	mi.global_position = at
	return mi


func flash(at: Vector3, color: Color, energy: float, reach: float, seconds: float) -> void:
	if quiet:
		return
	var l := OmniLight3D.new()
	l.light_color = color
	l.light_energy = energy
	l.omni_range = reach
	add_child(l)
	l.global_position = at
	fade(l, seconds, func(k): l.light_energy = energy * k * k)


## Jagged ribbon between two points.
func bolt(a: Vector3, b: Vector3, width := 0.28, seconds := 0.28) -> void:
	if quiet:
		return
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for branch in 3:
		var n := 11
		var end := b if branch == 0 else a.lerp(b, randf_range(0.5, 0.8)) + Vector3(randf_range(-1, 1), randf_range(-0.6, 0.2), randf_range(-1, 1)) * a.distance_to(b) * 0.22
		var start := a if branch == 0 else a.lerp(b, randf_range(0.15, 0.4))
		var pts := PackedVector3Array()
		for i in n + 1:
			var k := i / float(n)
			var j := a.distance_to(b) * 0.045 * sin(k * PI)
			pts.append(start.lerp(end, k) + Vector3(randf_range(-j, j), randf_range(-j, j) * 0.5, randf_range(-j, j)))
		var w := width * (1.0 if branch == 0 else 0.45)
		for turn in 2:
			var side := (b - a).normalized().cross(Vector3(1, 0.1, 0) if turn == 0 else Vector3(0, 0.1, 1)).normalized() * w
			for i in n:
				var q := [pts[i] - side, pts[i] + side, pts[i + 1] + side, pts[i + 1] - side]
				var uv := [Vector2(0, i / float(n)), Vector2(1, i / float(n)), Vector2(1, (i + 1) / float(n)), Vector2(0, (i + 1) / float(n))]
				for t in [0, 1, 2, 0, 2, 3]:
					st.set_uv(uv[t])
					st.add_vertex(q[t])
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	var m := Model.material("beast_bolt")
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.layers = LAYER
	add_child(mi)
	fade(mi, seconds, func(k): m.set_shader_parameter("life", k))


# ---------------------------------------------------------------- hazards

## Ring running along the ground: jump over it, or be in the air.
func shockwave(at: Vector3, reach: float, damage: float, knock := 2, speed := 13.0, tint := Color(0.75, 0.62, 0.42), from_r := 1.0, stuff := "dust") -> void:
	var w := {"at": at, "r": from_r, "reach": reach, "damage": damage, "knock": knock, "speed": speed, "hit": false, "node": mark(at, from_r, tint, 1), "dust": 0.0, "stuff": stuff}
	waves.append(w)


func shot(kind: String, from: Vector3, vel: Vector3, damage: float, knock := 1, opt := {}) -> void:
	var k: Dictionary = SHOTS[kind]
	var s := {"kind": kind, "p": from, "v": vel, "damage": damage, "knock": knock, "life": float(opt.get("life", 6.0)), "homing": float(opt.get("homing", 0.0)), "burst": float(opt.get("burst", 0.0)),
		"stick": bool(opt.get("stick", false)), "g": float(opt.get("g", k.g)), "node": null, "r": float(k.r), "wait": float(opt.get("wait", 0.0)), "aim": bool(opt.get("aim", false)), "carrier": opt.get("carrier", Callable()), "puff": 0.0, "fire": float(opt.get("fire", 0.0)), "blind": float(opt.get("blind", 0.0))}
	if not quiet and k.mesh != "":
		var mi := MeshInstance3D.new()
		mi.mesh = shape(k.mesh)
		match k.mesh:
			"ball": mi.material_override = Model.material("beast_bolt", {"mode": 1, "color": k.c})
			"lance": mi.material_override = Model.material("beast_glass")
			_: mi.material_override = clod_material("sand" if kind == "grains" else (kind if kind in ["clod", "sand", "slag"] else "rock"))
		mi.scale = Vector3.ONE * float(k.size)
		if k.mesh == "ball":
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if k.has("light"):
			var l := OmniLight3D.new()
			l.light_color = k.c
			l.light_energy = k.light
			l.omni_range = 6.0
			mi.add_child(l)
		add_child(mi)
		mi.global_position = from
		s.node = mi
	shots.append(s)


## Blow announced by a mark, landing after `delay`. kind: root, bolt, glass, rock, water, slag.
func strike(kind: String, at: Vector3, radius: float, delay: float, damage: float, knock := 1) -> void:
	var colors := {"root": Color(0.95, 0.55, 0.18), "bolt": Color(0.45, 0.72, 1.0), "glass": Color(0.50, 0.95, 0.82), "rock": Color(0.92, 0.62, 0.30), "water": Color(0.62, 0.86, 0.90), "slag": Color(1.0, 0.36, 0.08)}
	var g := floor_at(at)
	strikes.append({"kind": kind, "at": g, "r": radius, "t": 0.0, "delay": delay, "damage": damage, "knock": knock, "node": mark(g, radius, colors[kind])})


## Lingering danger: a cloud of pollen, or (kind "fire") a patch of embers burning on the ground.
func cloud(at: Vector3, radius: float, life: float, dps: float, vel := Vector3.ZERO, kind := "pollen") -> void:
	var ground: MeshInstance3D = mark(floor_at(at), radius * 1.25, Color(1.0, 0.24, 0.035), 3) if kind == "fire" else null
	clouds.append({"at": at, "r": radius, "life": life, "dps": dps, "v": vel, "puff": 0.0, "bite": 0.0, "kind": kind, "node": ground, "span": life})


## A piece of a creature torn off: it falls, bounces once and lies there. `rest`: how it ends up,
## `low`: how deep its origin sinks into the ground.
func wreck(node: Node3D, vel: Vector3, turn: Vector3, rest: Basis, low: float, stay := 140.0) -> void:
	add_child(node)
	pieces.append({"node": node, "v": vel, "w": turn, "rest": rest.orthonormalized(), "low": low, "down": 0.0, "hits": 0, "stay": stay})


func tick_piece(p: Dictionary, dt: float) -> void:
	if not is_instance_valid(p.node):
		pieces.erase(p)
		return
	var n: Node3D = p.node
	var at := n.global_position
	p.v.y -= 15.0 * dt
	at += p.v * dt
	if p.w.length() > 0.01:
		n.global_basis = Basis(p.w.normalized(), p.w.length() * dt) * n.global_basis
	var floor_y: float = height(at) + p.low
	if at.y <= floor_y:
		at.y = floor_y
		if p.hits < 2 and p.v.y < -2.5:
			p.hits += 1
			burst("dust", floor_at(at), Vector3.UP, 2.2)
			burst("rock", floor_at(at), Vector3.UP, 1.0, Color(0.30, 0.16, 0.09))
			game.sfx("beast_slam", at, -4.0)
		p.v = Vector3(p.v.x * 0.45, -p.v.y * 0.22 if p.v.y < -2.5 else 0.0, p.v.z * 0.45)
		p.w *= 0.3
		p.down += 0.12
	if p.hits > 0:
		p.down += dt
		n.global_basis = Basis(n.global_basis.get_rotation_quaternion().slerp(p.rest.get_rotation_quaternion(), 1.0 - exp(-6.0 * dt)))
	n.global_position = at
	if p.down > 1.6 and p.v.length() < 0.6:
		pieces.erase(p)
		fade(n, p.stay)


func clear() -> void:
	for p in pieces:
		if is_instance_valid(p.node):
			p.node.queue_free()
	pieces.clear()
	for list in [shots, strikes, waves]:
		for e in list:
			if e.node:
				e.node.queue_free()
		list.clear()
	for c in clouds:
		if c.node:
			c.node.queue_free()
	clouds.clear()


func tick(dt: float) -> void:
	for f in fades.duplicate():
		f[1] -= dt
		if not is_instance_valid(f[0]):
			fades.erase(f)
		elif f[1] <= 0.0:
			f[0].queue_free()
			fades.erase(f)
		elif f[3].is_valid():
			f[3].call(f[1] / f[2])
	if game == null or game.player == null or not is_instance_valid(game.player):
		return
	for p in pieces.duplicate():
		tick_piece(p, dt)
	for w in waves.duplicate():
		tick_wave(w, dt)
	for s in strikes.duplicate():
		tick_strike(s, dt)
	for s in shots.duplicate():
		tick_shot(s, dt)
	for c in clouds.duplicate():
		tick_cloud(c, dt)


func tick_wave(w: Dictionary, dt: float) -> void:
	w.r += w.speed * dt
	var k: float = w.r / w.reach
	if k >= 1.0:
		if w.node:
			w.node.queue_free()
		waves.erase(w)
		return
	if w.node:
		w.node.mesh.size = Vector3(w.r * 2.1, 5.0, w.r * 2.1)
		w.node.material_override.set_shader_parameter("radius", w.r)
		w.node.material_override.set_shader_parameter("progress", k * k)
		w.dust -= dt
		if w.dust <= 0.0:
			w.dust = 0.07
			var a := randf() * TAU
			for i in 3:
				burst(w.stuff, floor_at(w.at + Vector3(cos(a + i * 2.1), 0, sin(a + i * 2.1)) * w.r), Vector3.UP, 0.7 * (1.0 - k * 0.5))
	var c := capsule()
	if w.hit or c.is_empty():
		return
	var feet: Vector3 = c[0] - Vector3(0, c[2], 0)
	var d := Vector2(feet.x - w.at.x, feet.z - w.at.z).length()
	if absf(d - w.r) < 0.9 and feet.y - height(feet) < 0.45 and absf(feet.y - w.at.y) < 4.0:
		w.hit = true
		strike_player(w.damage * (1.0 - 0.45 * k), w.at, w.knock)


func tick_strike(s: Dictionary, dt: float) -> void:
	s.t += dt
	if s.node:
		s.node.material_override.set_shader_parameter("progress", clampf(s.t / s.delay, 0.0, 1.0))
	if s.t < s.delay:
		if not quiet and s.kind in ["root", "water", "slag"] and randf() < dt * 7.0:
			burst({"root": "mud", "water": "foam", "slag": "ember"}[s.kind], s.at, Vector3.UP, 0.4)
		return
	if s.node:
		s.node.queue_free()
	strikes.erase(s)
	var c := capsule()
	if not c.is_empty():
		var feet: Vector3 = c[0] - Vector3(0, c[2], 0)
		var top: float = {"root": 2.6, "bolt": 30.0, "glass": 1.6, "rock": 2.2, "water": 3.4, "slag": 2.4}[s.kind]
		if Vector2(feet.x - s.at.x, feet.z - s.at.z).length() < s.r + float(c[2]) * 0.5 and feet.y - s.at.y < top:
			strike_player(s.damage, s.at, s.knock)
	match s.kind:
		"root":
			burst("mud", s.at, Vector3.UP, 1.3)
			burst("dust", s.at, Vector3.UP, 0.8)
			game.sfx("roots", s.at, -5.0)
			roots(s.at, s.r)
		"bolt":
			bolt(s.at + Vector3(randf_range(-3, 3), 26, randf_range(-3, 3)), s.at, 0.35)
			flash(s.at + Vector3.UP * 1.5, Color(0.72, 0.82, 1.0), 4.0, 11.0, 0.25)
			burst("spark", s.at, Vector3.UP, 1.4)
			burst("dust", s.at, Vector3.UP, 0.7)
			game.sfx("shockwave", s.at, -4.0)
			scar(s.at, s.r * 0.9, Color(0.05, 0.05, 0.06))
		"glass":
			burst("glass", s.at + Vector3.UP * 0.3, Vector3.UP, 1.2)
			game.sfx("crystal_shatter", s.at, -7.0)
		"rock":
			burst("rock", s.at, Vector3.UP, 1.2)
			burst("dust", s.at, Vector3.UP, 1.0)
			game.sfx("beast_slam", s.at, -9.0)
		"water":                      # a column falling back on itself
			for i in 3:
				burst("spray", s.at + Vector3.UP * (0.2 + 0.9 * i), Vector3.UP, 1.7 - 0.3 * i)
			burst("foam", s.at, Vector3.UP, 2.4)
			burst("sand", s.at, Vector3.UP, 0.8)
			game.sfx("splash", s.at, -3.0)
		"slag":
			burst("slag", s.at, Vector3.UP, 1.6)
			burst("flame", s.at, Vector3.UP, 1.2)
			burst("soot", s.at + Vector3.UP * 0.4, Vector3.UP, 0.9)
			flash(s.at + Vector3.UP, Color(1.0, 0.45, 0.14), 3.0, 9.0, 0.45)
			game.sfx("beast_slam", s.at, -7.0)
			scar(s.at, s.r * 0.9, Color(0.045, 0.035, 0.03))


func scar(at: Vector3, radius: float, color: Color) -> void:
	var m := mark(at, radius, color, 2, 0.8)
	if m:
		fade(m, 9.0, func(k): m.material_override.set_shader_parameter("progress", 1.0 - k))


## Bramble spikes bursting out, then sinking back.
func roots(at: Vector3, radius: float) -> void:
	if quiet:
		return
	var hold := Node3D.new()
	add_child(hold)
	hold.global_position = at
	if not meshes.has("spike"):
		meshes.spike = spike_mesh()
		meshes.spike_mat = Model.material("beast_horn", {"base_map": Model.texture(Model.TEX + "d_bark_c.webp"), "base_normal": Model.texture(Model.TEX + "d_bark_n.jpg", true), "rough_part": 0.9, "tile": Vector2(1, 3),
			"base_tint": Color(0.40, 0.33, 0.26), "root_color": Color(0.085, 0.065, 0.045), "tip_color": Color(0.27, 0.19, 0.11)})
	var n := int(5 + radius * 3.0)
	for i in n:
		var mi := MeshInstance3D.new()
		mi.mesh = meshes.spike
		mi.material_override = meshes.spike_mat
		var a := i * 2.4
		var r := radius * sqrt((i + 0.5) / n) * 0.85
		var s := randf_range(0.7, 1.35) * (1.25 - 0.45 * r / radius)
		mi.position = Vector3(cos(a) * r, -0.15, sin(a) * r)
		mi.basis = Basis(Vector3.UP, randf() * TAU) * Basis(Vector3.RIGHT, randf_range(0.05, 0.5)) * Basis.from_scale(Vector3.ONE * s)
		hold.add_child(mi)
	fade(hold, 2.6, func(k):
		var t: float = (1.0 - float(k)) * 2.6
		hold.position.y = at.y - 2.2 * (1.0 - smoothstep(0.0, 0.13, t)) - 2.4 * smoothstep(1.7, 2.6, t))


static func spike_mesh() -> Mesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings := 11
	var sides := 7
	var ring := func(i: int) -> Array:
		var t := i / float(rings - 1)
		var c := Vector3(0.35 * sin(t * 2.4), t * 2.0, 0.22 * sin(t * 3.4))
		var r := 0.15 * pow(1.0 - t, 0.75) + 0.004
		var out := []
		for k in sides + 1:
			var a := TAU * k / sides
			out.append([c + Vector3(cos(a) * r, 0, sin(a) * r), Vector3(cos(a), 0.15, sin(a)), Vector2(k / float(sides), 1.0 - t)])
		return out
	for i in rings - 1:
		var a: Array = ring.call(i)
		var b: Array = ring.call(i + 1)
		for k in sides:
			for q in [a[k], b[k + 1], b[k], a[k], a[k + 1], b[k + 1]]:
				st.set_normal(q[1].normalized())
				st.set_uv(q[2])
				st.set_color(Color(1, 1, 1))
				st.add_vertex(q[0])
	st.generate_tangents()
	return st.commit()


func tick_shot(s: Dictionary, dt: float) -> void:
	var c := capsule()
	var goal: Vector3 = (c[0] + c[1]) * 0.5 if not c.is_empty() else Vector3.INF
	if s.wait > 0.0:            # still held by the creature, aiming
		s.wait -= dt
		if s.carrier.is_valid():
			s.p = s.carrier.call()
		if s.aim and goal != Vector3.INF:
			s.v = (goal - s.p).normalized() * s.v.length()
		if s.node:
			s.node.global_position = s.p
			if s.kind == "shard" and s.v.length() > 0.1:
				s.node.look_at(s.p + s.v, Vector3.UP if absf(s.v.normalized().y) < 0.95 else Vector3.RIGHT)
				s.node.scale = Vector3.ONE * float(SHOTS[s.kind].size)
		return
	s.life -= dt
	if s.blind > 0.0 and goal != Vector3.INF and s.v.dot(goal - s.p) > 0.0 and s.p.distance_to(goal) < s.blind:   # too close to turn: a step aside is enough
		s.homing = 0.0
	if s.homing > 0.0 and goal != Vector3.INF:
		var want: Vector3 = (goal - s.p).normalized() * s.v.length()
		s.v = s.v.move_toward(want, s.homing * dt)
	s.v.y -= s.g * dt
	var next: Vector3 = s.p + s.v * dt
	var end := ""
	if not c.is_empty():
		var q := Geometry3D.get_closest_points_between_segments(s.p, next, c[0], c[1])
		if q[0].distance_to(q[1]) < s.r + float(c[2]):
			strike_player(s.damage, s.p - s.v * 0.1, s.knock)
			end = "body"
	if end == "" and next.y < height(next):
		end = "ground"
		next.y = height(next)
	if end == "" and is_inside_tree():
		var ray := PhysicsRayQueryParameters3D.create(s.p, next, 1)
		var got := get_world_3d().direct_space_state.intersect_ray(ray)
		if not got.is_empty():
			end = "wall"
			next = got.position
	if end == "" and s.life <= 0.0:
		end = "air"
	s.p = next
	if s.node:
		s.node.global_position = next
		if SHOTS[s.kind].mesh == "boulder":
			s.node.rotate(Vector3(s.v.z, 0.0, -s.v.x).normalized() if s.v.length() > 0.1 else Vector3.RIGHT, dt * 6.0)
	if SHOTS[s.kind].has("trail"):
		s.puff -= dt
		if s.puff <= 0.0:
			s.puff = 0.05
			burst("spray", next, s.v, 0.5)
			burst(SHOTS[s.kind].trail, next, s.v, 0.6)
	elif s.kind == "slag" and not quiet:
		s.puff -= dt
		if s.puff <= 0.0:
			s.puff = 0.09
			burst("ember", next, Vector3.UP, 0.5)
	if end == "":
		return
	var land: String = SHOTS[s.kind].land
	burst(land, next, Vector3.UP, 1.0 if s.kind != "boulder" else 1.8)
	if s.kind == "jet":
		burst("foam", next, Vector3.UP, 1.2)
		game.sfx("splash", next, -8.0)
	if s.fire > 0.0 and end == "ground":
		cloud(next, 1.5, s.fire, s.damage * 0.45, Vector3.ZERO, "fire")
	if s.kind in ["clod", "boulder", "sand", "slag"]:
		burst("dust" if s.kind != "sand" else "grit", next, Vector3.UP, 0.8 if s.kind == "clod" else 1.6)
		game.sfx("beast_slam", next, -14.0 if s.kind != "boulder" else -6.0)
	elif s.kind == "storm":
		flash(next, Color(0.5, 0.75, 1.0), 6.0, 10.0, 0.25)
		game.sfx("crystal_shot", next, -8.0)
	elif s.kind == "shard":
		game.sfx("crystal_shatter", next, -14.0)
	if s.burst > 0.0 and end != "body" and touches(next + Vector3.UP * 0.4, s.burst):
		strike_player(s.damage * 0.6, next, mini(s.knock, 1))
	if s.stick and end == "ground":
		strike("glass", next, 1.7, 1.25, s.damage * 0.8, 0)
	if s.node:
		s.node.queue_free()
	shots.erase(s)


func tick_cloud(c: Dictionary, dt: float) -> void:
	c.life -= dt
	c.at += c.v * dt
	c.v *= exp(-1.4 * dt)
	if c.life <= 0.0:
		if c.node:
			c.node.queue_free()
		clouds.erase(c)
		return
	if c.node:
		c.node.material_override.set_shader_parameter("progress", 1.0 - c.life / float(c.span))
	c.puff -= dt
	if c.kind == "fire":
		if c.puff <= 0.0 and c.life > 0.4:
			c.puff = 0.20
			var q := floor_at(c.at + Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * c.r * 0.6)
			burst("flame", q, Vector3.UP, 0.5 * clampf(c.life / float(c.span) * 1.6, 0.4, 1.0))
			burst("ember", q, Vector3.UP, 0.4)
	elif c.puff <= 0.0 and c.life > 1.0:
		c.puff = 0.38
		burst("pollen", c.at + Vector3(randf_range(-1, 1), randf_range(-0.2, 0.7), randf_range(-1, 1)) * c.r * 0.5, Vector3(randf_range(-1, 1), 0.2, randf_range(-1, 1)), c.r * 0.5)
	if touches(c.at, c.r):
		c.bite -= dt
		if c.bite <= 0.0:
			c.bite = 0.5
			strike_player(c.dps * 0.5, c.at, 0)
