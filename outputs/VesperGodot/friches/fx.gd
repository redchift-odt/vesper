extends Node3D
## Effects of the hunter: muzzle smoke, tracers, casings, impacts by surface, marks, blood of
## the beasts, explosions, lightning, fire, frost, light. Light and matter first: smoke and
## dust are lit by the scene, only sparks, fire and current shine.
##
## Particles come from a few pooled GPU emitters fed one particle at a time (emit), so an
## effect costs nothing to start. Marks, casings, ribbons, flashes and rings are pooled too.

const PARTICLE := preload("res://friches/fx_particle.gdshader")
const PUFF := preload("res://friches/fx_puff.gdshader")
const SPARK := preload("res://friches/fx_spark.gdshader")
const FLAME := preload("res://friches/fx_flame.gdshader")
const RIBBON := preload("res://friches/fx_ribbon.gdshader")
const RING := preload("res://friches/fx_ring.gdshader")
const Viewmodel := preload("res://friches/viewmodel.gd")

const FLAGS := GPUParticles3D.EMIT_FLAG_POSITION | GPUParticles3D.EMIT_FLAG_ROTATION_SCALE \
	| GPUParticles3D.EMIT_FLAG_VELOCITY | GPUParticles3D.EMIT_FLAG_COLOR | GPUParticles3D.EMIT_FLAG_CUSTOM
const DUST := Color(0.66, 0.62, 0.54)
const SMOKE := Color(0.62, 0.62, 0.60)
const SOOT := Color(0.17, 0.16, 0.15)
const MARKS := 56
const CASINGS := 28

var game = null
var quiet := false               # headless: nothing is drawn
var emitters := {}
var noise_tex: ImageTexture
var rng := RandomNumberGenerator.new()
var marks: Array = []
var mark_index := 0
var mark_tex := {}
var casings: Array = []
var casing_index := 0
var lights: Array = []           # {node, left, life, energy}
var ribbons: Array = []          # {node, left, life, fade}
var rings: Array = []
var timed: Array = []            # {node, left, life, step: Callable}
var later_list: Array = []       # [seconds, Callable]
var clock := 0.0
var ripple := Vector4(0, 0, 0, 99.0)
var cold: Array = []             # [mesh, material] still to be shown once
var cold_wait := 3               # frames before the camera is in place


func _ready() -> void:
	rng.randomize()
	quiet = DisplayServer.get_name() == "headless"
	if quiet:
		return
	noise_tex = make_noise()
	var smoke := puff_material(3.2, 0.42, 0.85)
	var dust := puff_material(3.0, 0.55, 0.72)
	var spray := puff_material(2.0, 0.75, 0.5)
	var mist := puff_material(1.8, 0.34, 0.9)
	emitters = {
		"smoke": emitter(420, 5.0, {"pull": Vector3(0.25, 0.55, 0.1), "drag": 2.4, "swirl": 0.5}, quad(1.0), smoke),
		"dust": emitter(520, 4.0, {"pull": Vector3(0.15, -0.35, 0.05), "drag": 3.2, "swirl": 0.35}, quad(1.0), dust),
		"spray": emitter(260, 2.0, {"pull": Vector3(0, -8.0, 0), "drag": 1.2}, quad(1.0), spray),
		"mist": emitter(260, 7.0, {"pull": Vector3(0.1, -0.05, 0.05), "drag": 1.6, "swirl": 0.4}, quad(1.0), mist),
		"chip": emitter(420, 1.6, {"pull": Vector3(0, -13.0, 0), "drag": 0.4, "style": 2}, chip_mesh(), chip_material()),
		"leaf": emitter(420, 5.0, {"pull": Vector3(0.3, -2.6, 0.1), "drag": 1.9, "style": 2, "flutter": 5.0}, leaf_mesh(), leaf_material()),
		"shard": emitter(260, 2.0, {"pull": Vector3(0, -12.0, 0), "drag": 0.3, "style": 2}, shard_mesh(), shard_material()),
		"spark": emitter(520, 1.2, {"pull": Vector3(0, -11.0, 0), "drag": 1.6, "style": 1, "stretch": 0.022}, quad(1.0), spark_material(3.2, 0.0)),
		"ember": emitter(520, 4.0, {"pull": Vector3(0.2, 1.1, 0.1), "drag": 1.1, "swirl": 2.6}, quad(1.0), spark_material(3.0, 1.0, 0.7)),
		"drop": emitter(420, 1.6, {"pull": Vector3(0, -9.8, 0), "drag": 0.25, "style": 1, "stretch": 0.012}, drop_mesh(), drop_material()),
		"mote": emitter(520, 4.0, {"pull": Vector3(0.0, 0.5, 0.0), "drag": 0.9, "swirl": 1.3}, quad(1.0), spark_material(1.5, 1.0, 0.25)),
		"flame": emitter(420, 2.0, {"pull": Vector3(0.1, 1.2, 0.0), "drag": 1.4}, quad(1.0), flame_material()),
		"snow": emitter(620, 5.0, {"pull": Vector3(0.0, -1.0, 0.0), "drag": 0.8, "swirl": 5.0}, quad(1.0), spark_material(0.9, 1.0, 0.0)),
	}
	build_pools()


# ---------------------------------------------------------------- resources

func make_noise() -> ImageTexture:
	var n := FastNoiseLite.new()
	n.seed = 9
	n.frequency = 0.016
	n.fractal_octaves = 4
	var im := n.get_seamless_image(256, 256)
	im.generate_mipmaps()
	return ImageTexture.create_from_image(im)


func quad(size: float) -> QuadMesh:
	var q := QuadMesh.new()
	q.size = Vector2(size, size)
	return q


func shader_material(shader: Shader, params: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shader
	for k in params:
		m.set_shader_parameter(k, params[k])
	return m


func puff_material(grow: float, density: float, erode: float) -> ShaderMaterial:
	return shader_material(PUFF, {"noise": noise_tex, "grow": grow, "density": density, "erode": erode})


func spark_material(heat: float, dot: float, twinkle := 0.0) -> ShaderMaterial:
	return shader_material(SPARK, {"heat": heat, "round_dot": dot, "twinkle": twinkle})


func flame_material() -> ShaderMaterial:
	return shader_material(FLAME, {"noise": noise_tex})


func chip_mesh() -> Mesh:
	# An irregular crumb of masonry.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var p := [Vector3(0.5, 0.1, 0.2), Vector3(-0.4, 0.2, 0.35), Vector3(0.05, -0.35, 0.4), Vector3(0.1, 0.4, -0.1), Vector3(-0.1, -0.1, -0.5), Vector3(-0.45, -0.25, -0.1)]
	for t in [[0, 3, 1], [0, 1, 2], [0, 2, 4], [0, 4, 3], [1, 3, 5], [3, 4, 5], [1, 5, 2], [2, 5, 4]]:
		var n: Vector3 = (p[t[2]] - p[t[0]]).cross(p[t[1]] - p[t[0]]).normalized()
		for i in t:
			st.set_normal(n)
			st.add_vertex(p[i])
	return st.commit()


func chip_material() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	m.roughness = 0.95
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


func drop_mesh() -> Mesh:
	var m := SphereMesh.new()
	m.radius = 0.5
	m.height = 1.0
	m.radial_segments = 7
	m.rings = 3
	return m


func drop_material() -> StandardMaterial3D:
	# Water in flight: mostly what lies behind it, plus the glint of the sky.
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.roughness = 0.12
	m.metallic_specular = 0.6
	return m


func leaf_mesh() -> Mesh:
	# A leaf folded along its rib, drawn by its outline: no texture, no square card.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half := [0.0, 0.20, 0.29, 0.25, 0.14, 0.0]
	for i in 5:
		for s in [-1.0, 1.0]:
			var y0: float = i * 0.2 - 0.5
			var y1: float = y0 + 0.2
			var a := Vector3(0, y0, 0.05 * sin(i * 0.8))
			var b := Vector3(0, y1, 0.05 * sin((i + 1) * 0.8))
			var c := Vector3(s * half[i], y0 + 0.04, 0.10 * half[i] / 0.29)
			var d := Vector3(s * half[i + 1], y1 + 0.04, 0.10 * half[i + 1] / 0.29)
			for v in [a, b, d, a, d, c]:
				st.set_normal(Vector3(-s * 0.35, 0, 1).normalized())
				st.add_vertex(v)
	return st.commit()


func leaf_material() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	m.roughness = 0.75
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.backlight_enabled = true
	m.backlight = Color(0.22, 0.27, 0.10)
	return m


func shard_mesh() -> Mesh:
	var p := PrismMesh.new()
	p.size = Vector3(0.7, 1.0, 0.09)
	p.left_to_right = 0.2
	return p


func shard_material() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	m.roughness = 0.06
	m.metallic_specular = 0.9
	m.rim_enabled = true
	m.rim = 0.6
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


func emitter(amount: int, life: float, motion: Dictionary, mesh: Mesh, material: Material) -> GPUParticles3D:
	var g := GPUParticles3D.new()
	g.amount = amount
	g.lifetime = life
	g.emitting = false
	g.local_coords = false
	g.process_material = shader_material(PARTICLE, motion)
	mesh.surface_set_material(0, material) if mesh is ArrayMesh else mesh.set("material", material)
	g.draw_pass_1 = mesh
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	g.top_level = true
	g.visibility_aabb = AABB(Vector3(-400, -100, -400), Vector3(800, 300, 800))
	g.layers = 2
	g.sorting_use_aabb_center = false
	g.sorting_offset = 500.0      # after the hair and foliage of the scene
	add_child(g)
	return g


func build_pools() -> void:
	for key in ["stone", "scorch", "wood", "soil", "frost", "crack"]:
		mark_tex[key] = make_mark(key)
	for i in MARKS:
		var d := Decal.new()
		d.top_level = true
		d.cull_mask = 1
		d.visible = false
		d.upper_fade = 0.4
		d.lower_fade = 0.4
		d.distance_fade_enabled = true
		d.distance_fade_begin = 45.0
		d.distance_fade_length = 15.0
		add_child(d)
		marks.append({"node": d, "left": 0.0, "life": 1.0})
	var brass := StandardMaterial3D.new()
	brass.albedo_color = Color(0.62, 0.44, 0.20)
	brass.metallic = 0.9
	brass.roughness = 0.32
	var paper := StandardMaterial3D.new()
	paper.albedo_color = Color(0.42, 0.13, 0.09)
	paper.roughness = 0.55
	for i in CASINGS:
		var root := Node3D.new()
		root.top_level = true
		root.visible = false
		var body := CylinderMesh.new()
		body.radial_segments = 10
		body.rings = 1
		var shell := MeshInstance3D.new()
		shell.mesh = body
		shell.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(shell)
		var head := CylinderMesh.new()
		head.radial_segments = 10
		head.rings = 1
		var cap := MeshInstance3D.new()
		cap.mesh = head
		cap.material_override = brass
		cap.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(cap)
		add_child(root)
		casings.append({"node": root, "shell": shell, "cap": cap, "brass": brass, "paper": paper, "left": 0.0, "v": Vector3.ZERO, "w": Vector3.ZERO, "rest": false})
	for i in 10:
		var l := OmniLight3D.new()
		l.top_level = true
		l.visible = false
		l.shadow_enabled = false
		l.omni_attenuation = 1.3
		l.light_volumetric_fog_energy = 0.5
		add_child(l)
		lights.append({"node": l, "left": 0.0, "life": 1.0, "energy": 1.0})


## Meshes and materials the techniques will need, drawn ahead of the first cast.
func warm(pairs: Array) -> void:
	cold.append_array(pairs)


func show_once() -> void:
	var c := get_viewport().get_camera_3d()
	cold_wait -= 1
	if c == null or cold_wait > 0:
		return
	var at := c.global_position - c.global_transform.basis.z * 2.5
	for pair in cold:
		var n := MeshInstance3D.new()
		n.mesh = pair[0]
		n.material_override = pair[1]
		n.layers = 2
		n.top_level = true
		n.extra_cull_margin = 1.0
		keep(n, 0.25)
		n.global_transform = Transform3D(Basis.from_scale(Vector3.ONE * 0.0008), at)
	cold.clear()
	for kind in emitters:
		emit(kind, at, Vector3.ZERO, Color(0.2, 0.2, 0.2, 0.02), 0.0008, 0.2)
	ribbon(PackedVector3Array([at, at + Vector3.UP * 0.001]), Color(0.1, 0.1, 0.1, 0.02), 0.0005, 0.2)
	shock_ring(at, 0.002, 0.2)
	flash(at, Color.WHITE, 0.001, 2.0, 0.2)


## Marks drawn once at start-up: pale crater, soot, torn wood, churned soil, frost, cracks.
func make_mark(kind: String) -> ImageTexture:
	var n := 128
	var im := Image.create(n, n, false, Image.FORMAT_RGBA8)
	var f := FastNoiseLite.new()
	f.seed = hash(kind) % 1000
	f.frequency = 0.045
	f.fractal_octaves = 4
	var g := FastNoiseLite.new()
	g.seed = 77
	g.noise_type = FastNoiseLite.TYPE_CELLULAR
	g.cellular_return_type = FastNoiseLite.RETURN_DISTANCE2_SUB
	g.frequency = 0.035
	for y in n:
		for x in n:
			var p := Vector2(x + 0.5, y + 0.5) / n * 2.0 - Vector2.ONE
			var v := f.get_noise_2d(x, y)
			var r := p.length()
			var a := p.angle()
			var rag := f.get_noise_2d(cos(a) * 30.0 + 60.0, sin(a) * 30.0 + 60.0)
			var c := Color(0, 0, 0, 0)
			match kind:
				"stone":
					var edge := 0.55 + 0.45 * rag
					var chip := smoothstep(edge, edge - 0.10, r)
					var hole := smoothstep(0.24 + 0.1 * v, 0.10, r)
					c = Color(0.74, 0.71, 0.64).lerp(Color(0.55, 0.52, 0.46), clampf(0.5 + v, 0, 1)).lerp(Color(0.10, 0.09, 0.08), hole)
					c.a = maxf(chip * 0.85, 0.25 * smoothstep(0.95, 0.4, r + v * 0.4))
				"scorch":
					var soot := smoothstep(1.0, 0.1, r + v * 0.55 + rag * 0.25)
					c = Color(0.06, 0.055, 0.05)
					c.a = soot * 0.86
				"wood":
					var slit := smoothstep(0.30 + 0.25 * v, 0.05, absf(p.x)) * smoothstep(0.95, 0.4, absf(p.y) + rag * 0.3)
					c = Color(0.72, 0.56, 0.36).lerp(Color(0.12, 0.08, 0.05), smoothstep(0.22, 0.05, r))
					c.a = slit
				"soil":
					var ring := smoothstep(0.85, 0.35, r + rag * 0.5 + v * 0.35)
					c = Color(0.20, 0.155, 0.10).lerp(Color(0.31, 0.25, 0.17), clampf(0.5 + v * 1.4, 0, 1))
					c.a = ring * 0.92
				"frost":
					var fern := pow(clampf(1.0 - absf(g.get_noise_2d(x * 1.6, y * 1.6) + 1.0) * 1.3, 0.0, 1.0), 1.5)
					var body := smoothstep(1.0, 0.25, r + v * 0.6)
					c = Color(0.80, 0.87, 0.91)
					c.a = body * clampf(0.42 + fern * 0.6 + v * 0.4, 0.0, 0.95)
				"crack":
					var line := smoothstep(0.16, 0.02, absf(g.get_noise_2d(x, y) + 1.0))
					c = Color(0.07, 0.06, 0.055)
					c.a = clampf(line * smoothstep(1.0, 0.45, r + v * 0.3) + 0.55 * smoothstep(0.35, 0.0, r + v * 0.3), 0.0, 0.92)
			im.set_pixel(x, y, c)
	im.generate_mipmaps()
	return ImageTexture.create_from_image(im)


# ---------------------------------------------------------------- frame

func _process(delta: float) -> void:
	if quiet:
		return
	if not cold.is_empty():
		show_once()
	clock += delta
	for m in marks:
		if m.left > 0.0:
			m.left -= delta
			m.node.modulate.a = clampf(m.left / 2.5, 0.0, 1.0)
			if m.left <= 0.0:
				m.node.visible = false
	for l in lights:
		if l.left > 0.0:
			l.left -= delta
			var k := clampf(l.left / l.life, 0.0, 1.0)
			l.node.light_energy = l.energy * k * k
			if l.left <= 0.0:
				l.node.visible = false
	for list in [ribbons, rings, timed]:
		for i in range(list.size() - 1, -1, -1):
			var r: Dictionary = list[i]
			r.left -= delta
			if r.left <= 0.0 or not is_instance_valid(r.node):
				if is_instance_valid(r.node):
					r.node.queue_free()
				list.remove_at(i)
				continue
			var t: float = 1.0 - r.left / r.life
			if r.has("step"):
				r.step.call(r.node, t)
			else:
				r.node.set_instance_shader_parameter("fade", pow(1.0 - t, r.get("fade", 1.0)))
	for i in range(later_list.size() - 1, -1, -1):
		later_list[i][0] -= delta
		if later_list[i][0] <= 0.0:
			var action: Callable = later_list[i][1]
			later_list.remove_at(i)
			action.call()
	move_casings(delta)
	if ripple.w < 6.0:
		game.world.materials.water.set_shader_parameter("ripple", ripple)
		ripple.w += delta


func later(seconds: float, action: Callable) -> void:
	if not quiet:
		later_list.append([seconds, action])


# ---------------------------------------------------------------- particles

## One particle: `size` in metres, `life` in seconds.
func emit(kind: String, at: Vector3, velocity: Vector3, color: Color, size: float, life: float) -> void:
	if quiet:
		return
	var e: GPUParticles3D = emitters[kind]
	var b := Basis.from_scale(Vector3.ONE * size)
	if kind in ["chip", "leaf", "shard"]:
		b = Basis.from_euler(Vector3(rng.randf() * TAU, rng.randf() * TAU, rng.randf() * TAU)) * b
	e.emit_particle(Transform3D(b, at), velocity, color, Color(rng.randf() * TAU, 0.0, rng.randf(), life), FLAGS)


func scatter(dir: Vector3, spread: float) -> Vector3:
	return (dir + Vector3(rng.randfn(), rng.randfn(), rng.randfn()) * spread * 0.6).normalized()


func eye() -> Vector3:
	var c := get_viewport().get_camera_3d()
	return c.global_position if c else Vector3.INF


## `count` particles thrown around `dir`.
func spray(kind: String, count: int, at: Vector3, dir: Vector3, spread: float, speed: Vector2, color: Color, size: Vector2, life: Vector2, offset := 0.0) -> void:
	if quiet:
		return
	for i in count:
		var d := scatter(dir, spread)
		var c := color
		var v := rng.randf_range(-0.10, 0.10)
		c = Color(clampf(c.r + v, 0, 1.5), clampf(c.g + v, 0, 1.5), clampf(c.b + v, 0, 1.5), c.a)
		emit(kind, at + d * offset * rng.randf(), d * rng.randf_range(speed.x, speed.y), c, rng.randf_range(size.x, size.y), rng.randf_range(life.x, life.y))


# ---------------------------------------------------------------- lights, ribbons, rings

func flash(at: Vector3, color: Color, energy: float, reach: float, life: float) -> void:
	if quiet:
		return
	var best: Dictionary = lights[0]
	for l in lights:
		if l.left < best.left:
			best = l
	best.left = life
	best.life = life
	best.energy = energy
	best.node.global_position = at
	best.node.light_color = color
	best.node.omni_range = reach
	best.node.light_energy = energy
	best.node.visible = true


## Ribbon through `points`; widths are relative to `width`.
func ribbon(points: PackedVector3Array, color: Color, width: float, life: float, opts := {}) -> MeshInstance3D:
	if quiet or points.size() < 2:
		return null
	var origin := points[0]
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var colors := PackedColorArray()
	var idx := PackedInt32Array()
	var tail: float = opts.get("tail", 1.0)
	var head: float = opts.get("head", 1.0)
	var n := points.size()
	for i in n:
		var t := float(i) / (n - 1)
		var dir := (points[mini(i + 1, n - 1)] - points[maxi(i - 1, 0)]).normalized()
		for s in 2:
			verts.append(points[i] - origin)
			normals.append(dir)
			uvs.append(Vector2(s, t))
			colors.append(Color(lerpf(tail, head, t), 1, 1, lerpf(opts.get("from", 1.0), opts.get("to", 1.0), t)))
		if i > 0:
			var k := i * 2
			idx.append_array([k - 2, k - 1, k, k - 1, k + 1, k])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = ribbon_material()
	node.top_level = true
	node.layers = 2
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.extra_cull_margin = 2.0
	add_child(node)
	node.global_position = origin
	node.set_instance_shader_parameter("tint", color)
	node.set_instance_shader_parameter("width", width)
	node.set_instance_shader_parameter("heat", opts.get("heat", 2.0))
	node.set_instance_shader_parameter("soft", opts.get("soft", 0.0))
	node.set_instance_shader_parameter("fade", 1.0)
	ribbons.append({"node": node, "left": life, "life": life, "fade": opts.get("fade", 1.0)})
	return node


var shared_ribbon: ShaderMaterial


func ribbon_material() -> ShaderMaterial:
	if shared_ribbon == null:
		shared_ribbon = shader_material(RIBBON, {})
	return shared_ribbon


## Bullet trace: a short bright dash that crosses the distance in a few frames.
func tracer(from: Vector3, to: Vector3, color: Color, width := 0.022, hot := 1.6) -> void:
	if quiet:
		return
	var d := to - from
	var length := d.length()
	if length < 2.5:
		return
	var dir := d / length
	var speed := maxf(260.0, length * 9.0)
	var dash := minf(5.5, length * 0.5)
	var node := ribbon(PackedVector3Array([Vector3.ZERO, dir * dash]), Color(color, 0.75), width, length / speed, {"tail": 0.0, "from": 0.4, "heat": hot, "fade": 0.05})
	if node:
		node.global_position = from
		var item: Dictionary = ribbons.pop_back()
		item.step = func(n, t): n.global_position = from + dir * maxf(0.0, t * length - dash * 0.5)
		timed.append(item)


## Electric arc: jagged main stroke, a few dying branches, light at both ends.
func arc(from: Vector3, to: Vector3, color: Color, width := 0.05, life := 0.22, branches := 3) -> void:
	if quiet:
		return
	var main := jag(from, to, 0.085)
	ribbon(main, Color(color, 0.95), width, life, {"heat": 3.2, "fade": 1.6})
	ribbon(main, Color(color, 0.22), width * 6.0, life * 1.3, {"heat": 0.0, "soft": 1.0, "fade": 1.4})
	for i in branches:
		var k := rng.randi_range(1, main.size() - 2) if main.size() > 3 else 0
		var out := scatter((to - from).normalized(), 1.0) * from.distance_to(to) * rng.randf_range(0.08, 0.2)
		ribbon(jag(main[k], main[k] + out, 0.14), Color(color, 0.7), width * 0.45, life * rng.randf_range(0.4, 0.8), {"heat": 2.2, "to": 0.1, "head": 0.2, "fade": 1.6})
	# The stroke flickers once along a slightly different path.
	later(life * 0.4, func(): ribbon(jag(from, to, 0.07), Color(color, 0.7), width * 0.6, life * 0.6, {"heat": 2.6, "fade": 1.8}))
	flash(to, color, 2.6, 6.0, life)


func jag(from: Vector3, to: Vector3, wild: float) -> PackedVector3Array:
	var pts := PackedVector3Array([from, to])
	var length := from.distance_to(to)
	var amount := length * wild
	for pass_index in clampi(int(log(length * 3.0) / log(2.0)), 2, 5):
		var out := PackedVector3Array([pts[0]])
		for i in pts.size() - 1:
			var mid := (pts[i] + pts[i + 1]) * 0.5
			mid += Vector3(rng.randf_range(-1, 1), rng.randf_range(-1, 1), rng.randf_range(-1, 1)) * amount
			out.append(mid)
			out.append(pts[i + 1])
		pts = out
		amount *= 0.52
	return pts


## Pressure wave: the air bends the picture, no coloured hoop.
func shock_ring(at: Vector3, radius: float, life := 0.45, normal := Vector3.UP, strength := 1.0) -> void:
	if quiet:
		return
	var node := MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radius = 1.0
	s.height = 2.0
	s.radial_segments = 40
	s.rings = 20
	node.mesh = s
	node.material_override = shader_material(RING, {"strength": strength})
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.top_level = true
	node.layers = 2
	add_child(node)
	node.global_position = at
	node.scale = Vector3.ONE * 0.1
	rings.append({"node": node, "left": life, "life": life, "step": func(n, t):
		n.scale = Vector3.ONE * maxf(radius * (1.0 - pow(1.0 - t, 2.6)), 0.002)
		n.material_override.set_shader_parameter("fade", 1.0 - t)})


# ---------------------------------------------------------------- shots

## `style` is the key of the class: each weapon has its own breath.
func muzzle(at: Vector3, dir: Vector3, color: Color, weight: float, style := "") -> void:
	if quiet:
		return
	var side := dir.cross(Vector3.UP).normalized()
	var up := side.cross(dir)
	var warm := color.lerp(Color(1.0, 0.78, 0.52), 0.55)
	match style:
		"wisp":
			# A violet pinch of light and a wisp of silk that drifts away.
			flash(at + dir * 0.5, Color(0.80, 0.62, 1.0), 0.75, 4.5, 0.05)
			for i in 2:
				emit("spark", at, scatter(dir, 0.5) * rng.randf_range(3.0, 9.0), Color(0.78, 0.58, 1.0), rng.randf_range(0.003, 0.006), rng.randf_range(0.08, 0.20))
			if rng.randf() < 0.45:
				emit("smoke", at + dir * 0.05, dir * rng.randf_range(0.8, 2.0) + Vector3.UP * 0.25, Color(0.72, 0.68, 0.76, 0.26), 0.07, 0.7)
		"vicar":
			# The stroke of a bell: a ring of pressed air, gold dust, a thread of smoke that stays.
			flash(at + dir * 0.8, Color(1.0, 0.80, 0.46), 2.6, 9.0, 0.10)
			shock_ring(at + dir * 0.35, 0.55, 0.22, dir, 0.55)
			for i in 12:
				emit("mote", at + dir * rng.randf_range(0.0, 1.6), scatter(dir, 0.22) * rng.randf_range(0.6, 3.6), Color(1.0, 0.80, 0.42), rng.randf_range(0.006, 0.013), rng.randf_range(0.35, 1.0))
			for i in 5:
				emit("smoke", at + dir * rng.randf() * 0.4, dir * rng.randf_range(1.0, 5.5) + Vector3.UP * 0.35, Color(SMOKE, rng.randf_range(0.28, 0.46)), rng.randf_range(0.08, 0.15), rng.randf_range(1.0, 2.0))
			for i in 5:
				emit("spark", at, scatter(dir, 0.16) * rng.randf_range(8.0, 20.0), Color(1.0, 0.78, 0.40), rng.randf_range(0.003, 0.006), rng.randf_range(0.10, 0.24))
		"cinder":
			# The furnace opens: a tongue of fire, soot rolling over the lip, embers falling.
			flash(at + dir * 0.6, Color(1.0, 0.50, 0.20), 3.4, 9.0, 0.16)
			for i in 7:
				emit("flame", at + dir * rng.randf() * 0.25, scatter(dir, 0.28) * rng.randf_range(2.0, 6.5), Color(1.0, 0.56, 0.22), rng.randf_range(0.09, 0.19), rng.randf_range(0.14, 0.30))
			for i in 5:
				emit("smoke", at + dir * rng.randf() * 0.3, scatter(dir, 0.35) * rng.randf_range(1.0, 3.4) + Vector3.UP * 0.5, Color(0.26, 0.24, 0.23, rng.randf_range(0.36, 0.55)), rng.randf_range(0.13, 0.24), rng.randf_range(0.9, 1.7))
			for i in 14:
				emit("ember", at, scatter(dir, 0.6) * rng.randf_range(1.5, 7.5), Color(1.0, 0.50, 0.18), rng.randf_range(0.006, 0.014), rng.randf_range(0.35, 0.95))
		"rime":
			# Cold does not burn: a white breath that sinks, splinters of ice, blue light.
			flash(at + dir * 0.5, Color(0.62, 0.88, 1.0), 1.5, 6.5, 0.09)
			for i in 3:
				emit("smoke", at + dir * rng.randf() * 0.2, dir * rng.randf_range(1.2, 3.6) - Vector3.UP * rng.randf_range(0.2, 0.6), Color(0.84, 0.93, 0.98, rng.randf_range(0.30, 0.48)), rng.randf_range(0.07, 0.13), rng.randf_range(0.5, 1.0))
			for i in 3:
				emit("shard", at, scatter(dir, 0.45) * rng.randf_range(1.5, 5.0), Color(0.78, 0.93, 1.0, 0.9), rng.randf_range(0.004, 0.009), rng.randf_range(0.25, 0.5))
			for i in 5:
				emit("mote", at, scatter(dir, 0.5) * rng.randf_range(0.8, 3.4), Color(0.80, 0.94, 1.0), rng.randf_range(0.004, 0.009), rng.randf_range(0.3, 0.8))
		"rook":
			# A wave against the bow: broad fire, heavy smoke rolling to both sides, burning wads.
			flash(at + dir * 0.7, warm, 2.5, 8.0, 0.09)
			shock_ring(at + dir * 0.3, 0.50, 0.16, dir, 0.5)
			for i in 6:
				var s := -1.0 if i % 2 else 1.0
				var v := dir * rng.randf_range(2.0, 5.5) + side * s * rng.randf_range(0.5, 1.7) + up * rng.randf_range(-0.2, 0.7)
				emit("smoke", at + dir * rng.randf() * 0.25, v, Color(0.64, 0.63, 0.60, rng.randf_range(0.34, 0.58)), rng.randf_range(0.13, 0.23), rng.randf_range(0.8, 1.6))
			for i in 4:
				emit("flame", at + dir * 0.06, scatter(dir, 0.30) * rng.randf_range(4.0, 9.0), Color(1.0, 0.66, 0.32), rng.randf_range(0.06, 0.12), rng.randf_range(0.06, 0.13))
			for i in 11:
				emit("spark", at, scatter(dir, 0.42) * rng.randf_range(6.0, 18.0), Color(1.0, 0.72, 0.36), rng.randf_range(0.004, 0.008), rng.randf_range(0.12, 0.32))
			for i in 4:
				emit("ember", at, scatter(dir, 0.55) * rng.randf_range(2.0, 6.0), Color(1.0, 0.58, 0.24), rng.randf_range(0.007, 0.012), rng.randf_range(0.4, 0.9))
		_:
			flash(at + dir * 0.7, warm, 0.9 + 1.1 * weight, 5.0 + 3.0 * weight, 0.08)
			for i in int(2 + weight * 1.6):
				var v := dir * rng.randf_range(1.5, 5.0) * (0.6 + 0.4 * weight) + side * rng.randf_range(-0.7, 0.7) + Vector3.UP * rng.randf_range(0.0, 0.5)
				emit("smoke", at + dir * rng.randf() * 0.25, v, Color(SMOKE, rng.randf_range(0.30, 0.55)), rng.randf_range(0.10, 0.20) * (0.7 + 0.3 * weight), rng.randf_range(0.7, 1.5))
			for i in int(3 + weight * 4.0):
				emit("spark", at, scatter(dir, 0.35) * rng.randf_range(5.0, 14.0), Color(1.0, 0.72, 0.38), rng.randf_range(0.004, 0.008), rng.randf_range(0.10, 0.28))


## Path of a shot, drawn in the manner of its weapon.
func trail(from: Vector3, to: Vector3, color: Color, style: String) -> void:
	if quiet:
		return
	var d := to - from
	var length := d.length()
	var dir := d.normalized()
	var side := dir.cross(Vector3.UP).normalized()
	match style:
		"wisp":
			# A silk thread, taut then loose.
			tracer(from, to, color, 0.018, 1.6)
			if length > 3.0:
				var pts := PackedVector3Array()
				var n := 14
				var phase := rng.randf() * TAU
				var reach := minf(length, 26.0)
				for i in n + 1:
					var t := float(i) / n
					var amp := 0.035 * sin(t * PI)
					pts.append(from + dir * reach * t + side * sin(t * 15.0 + phase) * amp + Vector3.UP * (cos(t * 11.0 + phase) * amp - 0.05 * t * (1.0 - t)))
				ribbon(pts, Color(color, 0.34), 0.007, 0.26, {"heat": 0.7, "from": 0.2, "to": 0.0, "fade": 1.3})
		"vicar":
			# A ray under the vault: it lingers, straight, with gold dust falling out of it.
			tracer(from, to, color, 0.034, 2.0)
			var reach := minf(length, 60.0)
			ribbon(PackedVector3Array([from, from + dir * reach * 0.5, from + dir * reach]), Color(1.0, 0.82, 0.50, 0.30), 0.030, 0.55, {"heat": 0.5, "soft": 1.0, "from": 0.8, "to": 0.1, "fade": 1.5})
			for i in 10:
				emit("mote", from + dir * rng.randf_range(1.0, minf(reach, 22.0)), Vector3(rng.randf_range(-0.12, 0.12), rng.randf_range(-0.30, 0.05), rng.randf_range(-0.12, 0.12)), Color(1.0, 0.82, 0.46), rng.randf_range(0.006, 0.012), rng.randf_range(0.5, 1.2))
		"rime":
			# The air freezes behind the shot.
			tracer(from, to, color, 0.026, 1.7)
			var reach := minf(length, 32.0)
			ribbon(PackedVector3Array([from, from + dir * reach]), Color(0.80, 0.94, 1.0, 0.20), 0.050, 0.34, {"heat": 0.0, "soft": 1.0, "from": 0.7, "to": 0.0, "fade": 1.4})
			for i in 5:
				emit("mote", from + dir * rng.randf_range(0.8, minf(reach, 14.0)), Vector3(rng.randf_range(-0.2, 0.2), rng.randf_range(-0.45, -0.05), rng.randf_range(-0.2, 0.2)), Color(0.82, 0.95, 1.0), rng.randf_range(0.004, 0.009), rng.randf_range(0.3, 0.8))
		_:
			tracer(from, to, color, 0.016, 1.2)


## What a weapon leaves on the scenery besides the matter thrown up by the impact.
func signature(style: String, at: Vector3, normal: Vector3) -> void:
	if quiet:
		return
	match style:
		"wisp":
			if rng.randf() < 0.5:
				emit("mote", at, scatter(normal, 0.8) * rng.randf_range(0.6, 2.2), Color(0.78, 0.60, 1.0), 0.010, 0.35)
		"vicar":
			spray("mote", 9, at, normal, 0.8, Vector2(0.6, 3.2), Color(1.0, 0.80, 0.42), Vector2(0.007, 0.014), Vector2(0.4, 1.0))
			flash(at + normal * 0.3, Color(1.0, 0.80, 0.46), 1.2, 4.0, 0.10)
		"rime":
			spray("shard", 5, at, normal, 0.9, Vector2(1.0, 3.6), Color(0.80, 0.94, 1.0, 0.9), Vector2(0.008, 0.018), Vector2(0.35, 0.7))
			emit("smoke", at + normal * 0.05, normal * 0.4, Color(0.86, 0.94, 0.98, 0.34), 0.16, 0.8)
			mark("frost", at, normal, rng.randf_range(0.30, 0.46), 9.0)
		"briar":
			spray("leaf", 3, at, normal, 0.9, Vector2(0.8, 2.4), Color(0.44, 0.56, 0.24), Vector2(0.03, 0.05), Vector2(0.8, 1.6))


func casing(at: Vector3, right: Vector3, kind: String) -> void:
	if quiet:
		return
	var c: Dictionary = casings[casing_index]
	casing_index = (casing_index + 1) % CASINGS
	var size: Vector2 = {"shell": Vector2(0.0105, 0.066), "rifle": Vector2(0.0062, 0.058), "carbine": Vector2(0.0048, 0.034), "flare": Vector2(0.0190, 0.090)}.get(kind, Vector2(0.006, 0.05))
	var body: CylinderMesh = c.shell.mesh
	body.top_radius = size.x
	body.bottom_radius = size.x
	body.height = size.y
	c.shell.material_override = c.paper if kind in ["shell", "flare"] else c.brass
	var head: CylinderMesh = c.cap.mesh
	head.top_radius = size.x * 1.08
	head.bottom_radius = size.x * 1.08
	head.height = size.y * (0.24 if kind in ["shell", "flare"] else 0.05)
	c.cap.position = Vector3(0, -size.y * 0.5 + head.height * 0.5, 0)
	c.node.global_transform = Transform3D(Basis.from_euler(Vector3(PI * 0.5, rng.randf() * 0.4, 0)), at)
	c.v = right * rng.randf_range(1.7, 2.6) + Vector3.UP * rng.randf_range(1.6, 2.4) + Vector3(rng.randf_range(-0.4, 0.4), 0, rng.randf_range(-0.4, 0.4))
	c.w = Vector3(rng.randf_range(-16, 16), rng.randf_range(-8, 8), rng.randf_range(-22, 22))
	c.left = 6.0
	c.rest = false
	c.node.visible = true


func move_casings(delta: float) -> void:
	for c in casings:
		if c.left <= 0.0:
			continue
		c.left -= delta
		if c.left <= 0.0:
			c.node.visible = false
			continue
		if c.rest:
			continue
		c.v.y -= 9.8 * delta
		var from: Vector3 = c.node.global_position
		var to: Vector3 = from + c.v * delta
		var q := PhysicsRayQueryParameters3D.create(from, to, 1)
		var hit := get_world_3d().direct_space_state.intersect_ray(q)
		if hit.is_empty():
			c.node.global_position = to
			if c.w.length_squared() > 0.01:
				c.node.rotate(c.w.normalized(), c.w.length() * delta)
		else:
			c.node.global_position = hit.position + hit.normal * 0.008
			c.v = c.v.bounce(hit.normal) * 0.34
			c.w *= 0.45
			if c.v.length() < 0.5:
				c.rest = true
				c.node.rotation = Vector3(PI * 0.5, rng.randf() * TAU, 0)


# ---------------------------------------------------------------- impacts

## Material of the scene at a point: stone, soil, foliage, wood, water.
func surface_at(point: Vector3, normal: Vector3) -> String:
	if game == null or not "world" in game:
		return "stone"
	var w = game.world
	var ground: float = w.terrain.height(point.x, point.z)
	for t in w.flora.trees:
		if Vector2(point.x - t.x, point.z - t.y).length_squared() < t.z * t.z and point.y - ground < 12.0 and absf(normal.y) < 0.7:
			return "wood"
	if w.climbable(point, normal):
		return "foliage"
	if absf(point.y - ground) < 0.12 and normal.y > 0.5:
		var plaza: Vector2 = w.terrain.PLAZA
		if w.terrain.street(point.x, point.z) > 0.5 or Vector2(point.x, point.z).distance_to(plaza) < 18.0:
			return "stone"
		return "soil"
	return "stone"


func impact(surface: String, at: Vector3, normal: Vector3, dir: Vector3, power := 1.0) -> void:
	if quiet:
		return
	var out := (normal * 1.4 + dir.bounce(normal) * 0.6).normalized()
	# Crumbs that fly past the eye keep the size of crumbs.
	var grain := clampf(at.distance_to(eye()) / 7.0, 0.30, 1.0)
	match surface:
		"foliage":
			spray("leaf", int(5 + 5 * power), at + normal * 0.08, out, 0.9, Vector2(1.0, 4.2), Color(0.24, 0.30, 0.12), Vector2(0.05, 0.10), Vector2(1.6, 3.4), 0.25)
			spray("dust", 2, at, normal, 0.5, Vector2(0.4, 1.4), Color(0.42, 0.42, 0.30, 0.45), Vector2(0.12, 0.2), Vector2(0.5, 0.9))
		"wood":
			spray("chip", int(5 + 4 * power), at, out, 0.6, Vector2(2.0, 6.0), Color(0.46, 0.34, 0.20), Vector2(0.008, 0.028) * grain, Vector2(0.5, 1.0))
			spray("dust", 2, at, normal, 0.4, Vector2(0.6, 1.8), Color(0.55, 0.45, 0.32, 0.55), Vector2(0.10, 0.18), Vector2(0.5, 1.0))
			mark("wood", at, normal, 0.13 * sqrt(power), 14.0)
		"soil":
			spray("chip", int(6 + 5 * power), at, (normal * 2.0 + out).normalized(), 0.5, Vector2(2.0, 5.5), Color(0.17, 0.13, 0.085), Vector2(0.008, 0.030) * grain, Vector2(0.5, 1.1))
			spray("dust", int(2 + power), at, normal, 0.35, Vector2(0.8, 2.6), Color(0.40, 0.33, 0.23, 0.55), Vector2(0.14, 0.26), Vector2(0.6, 1.3))
			if rng.randf() < 0.6:
				spray("leaf", 2, at, normal, 0.8, Vector2(1.0, 3.0), Color(0.30, 0.32, 0.14), Vector2(0.04, 0.07), Vector2(1.2, 2.4), 0.15)
			mark("soil", at, normal, 0.24 * sqrt(power), 12.0)
		"water":
			splash(at, power)
			if game and "materials" in game.world and game.world.materials.has("water"):
				ripple = Vector4(at.x, at.y, at.z, 0.0)
		"glass":
			spray("shard", int(5 + 4 * power), at, out, 0.7, Vector2(2.0, 6.0), Color(0.70, 0.80, 0.80), Vector2(0.015, 0.05) * grain, Vector2(0.6, 1.3))
			spray("spark", 4, at, out, 0.6, Vector2(3.0, 8.0), Color(0.85, 0.95, 1.0), Vector2(0.003, 0.006), Vector2(0.1, 0.25))
		_:
			spray("chip", int(5 + 5 * power), at, out, 0.55, Vector2(2.5, 8.0), Color(0.50, 0.47, 0.41), Vector2(0.006, 0.026) * grain, Vector2(0.4, 1.0))
			spray("dust", int(3 + 1.5 * power), at, out, 0.3, Vector2(0.8, 3.6), Color(DUST, 0.7), Vector2(0.10, 0.22), Vector2(0.6, 1.5))
			if rng.randf() < 0.5:
				spray("spark", 3, at, out, 0.5, Vector2(4.0, 10.0), Color(1.0, 0.75, 0.42), Vector2(0.003, 0.006), Vector2(0.08, 0.2))
			mark("stone", at, normal, 0.15 * sqrt(power), 18.0)


## Hit on a beast: what flies off depends on its hide; a weak point opens in amber light.
func flesh(at: Vector3, dir: Vector3, hide: String, weak: bool, power := 1.0) -> void:
	if quiet:
		return
	var out := -dir
	match hide:
		"glass":
			spray("shard", int(4 + 4 * power), at, out, 0.8, Vector2(2.0, 6.5), Color(0.62, 0.76, 0.78), Vector2(0.02, 0.06), Vector2(0.5, 1.1))
			spray("spark", 3, at, out, 0.7, Vector2(3.0, 8.0), Color(0.85, 0.95, 1.0), Vector2(0.003, 0.006), Vector2(0.08, 0.2))
		"stone":
			spray("chip", int(4 + 4 * power), at, out, 0.6, Vector2(2.5, 7.0), Color(0.50, 0.46, 0.38), Vector2(0.012, 0.04), Vector2(0.4, 1.0))
			spray("dust", 2, at, out, 0.4, Vector2(0.8, 2.4), Color(DUST, 0.6), Vector2(0.16, 0.3), Vector2(0.5, 1.1))
		"bark":
			spray("chip", int(3 + 3 * power), at, out, 0.6, Vector2(2.0, 6.0), Color(0.36, 0.27, 0.17), Vector2(0.012, 0.045), Vector2(0.5, 1.1))
			spray("leaf", 2, at, out, 0.8, Vector2(1.0, 3.5), Color(0.28, 0.32, 0.13), Vector2(0.05, 0.09), Vector2(1.2, 2.6))
		_:
			spray("spray", int(3 + 3 * power), at, out, 0.45, Vector2(1.6, 5.0), Color(0.24, 0.085, 0.055, 0.75), Vector2(0.05, 0.13), Vector2(0.25, 0.55))
			spray("leaf", 2, at, out, 0.8, Vector2(1.0, 3.0), Color(0.30, 0.31, 0.15), Vector2(0.03, 0.06), Vector2(1.0, 2.2))
	if weak:
		spray("spark", int(7 + 5 * power), at, out, 0.75, Vector2(4.0, 12.0), Color(1.0, 0.74, 0.34), Vector2(0.006, 0.013), Vector2(0.15, 0.42))
		spray("mote", 3, at, out, 0.8, Vector2(0.8, 2.4), Color(1.0, 0.78, 0.42, 0.9), Vector2(0.03, 0.06), Vector2(0.4, 0.8))
		flash(at + out * 0.4, Color(1.0, 0.75, 0.42), 1.6, 4.0, 0.14)


## Water thrown up: a thin column that breaks into drops, a low crown and a breath of spray.
func splash(at: Vector3, power := 1.0) -> void:
	if quiet:
		return
	var k := sqrt(power)
	spray("drop", int(9 + 9 * power), at, Vector3.UP, 0.16, Vector2(2.2, 5.4) * k, Color(0.56, 0.62, 0.62, 0.62), Vector2(0.012, 0.034) * k, Vector2(0.5, 1.1), 0.05)
	spray("drop", int(8 + 8 * power), at, Vector3.UP, 0.75, Vector2(1.2, 2.9) * k, Color(0.56, 0.62, 0.62, 0.55), Vector2(0.008, 0.022) * k, Vector2(0.35, 0.7), 0.10)
	spray("spray", int(2 + 2 * power), at + Vector3.UP * 0.12 * k, Vector3.UP, 0.18, Vector2(1.2, 3.2) * k, Color(0.60, 0.65, 0.65, 0.40), Vector2(0.09, 0.17) * k, Vector2(0.35, 0.7))


func mark(kind: String, at: Vector3, normal: Vector3, size: float, life: float) -> void:
	if quiet:
		return
	var m: Dictionary = marks[mark_index]
	mark_index = (mark_index + 1) % MARKS
	var d: Decal = m.node
	d.texture_albedo = mark_tex[kind]
	d.size = Vector3(size * 2.0, maxf(0.25, size * 0.5), size * 2.0)
	var x := normal.cross(Vector3(0.31, 0.77, 0.56)).normalized()
	if kind == "wood":
		x = normal.cross(Vector3.UP).normalized() if absf(normal.y) < 0.9 else x
	var b := Basis(x, normal, x.cross(normal)).orthonormalized()
	if kind != "wood":
		b = b * Basis(Vector3.UP, rng.randf() * TAU)
	d.global_transform = Transform3D(b, at)
	d.modulate = Color(1, 1, 1, 1)
	d.visible = true
	m.left = life
	m.life = life


# ---------------------------------------------------------------- big effects

func explosion(at: Vector3, radius: float, soot := 1.0) -> void:
	if quiet:
		return
	var k := radius / 4.0
	# Standing inside the blast, the hunter must still see: fewer flames, softer light.
	var far := clampf((at.distance_to(eye()) - 1.5) / 4.0, 0.0, 1.0)
	flash(at + Vector3.UP * 0.6, Color(1.0, 0.62, 0.30), lerpf(2.5, 7.0, far), radius * 3.6, 0.32)
	shock_ring(at + Vector3.UP * 0.3, radius * 1.25, 0.34)
	for i in int(lerpf(2.0, 13.0, far)):
		var d := scatter(Vector3.UP * 0.5, 1.6)
		emit("flame", at + d * radius * 0.16, d * rng.randf_range(1.5, 5.5) * k, Color(1, 1, 1, 1), rng.randf_range(0.8, 1.7) * k, rng.randf_range(0.25, 0.60))
	for i in int(13 * soot):
		var d := scatter(Vector3.UP * 0.8, 1.2)
		var c := SOOT.lerp(SMOKE, rng.randf_range(0.05, 0.55))
		emit("smoke", at + d * radius * 0.22, d * rng.randf_range(1.5, 5.0) * k, Color(c, rng.randf_range(0.6, 0.95)), rng.randf_range(0.45, 0.9) * k, rng.randf_range(1.2, 2.8))
	spray("spark", 34, at, Vector3.UP * 0.6, 1.3, Vector2(6.0, 19.0), Color(1.0, 0.62, 0.26), Vector2(0.008, 0.018), Vector2(0.3, 0.9))
	spray("ember", 16, at, Vector3.UP, 1.0, Vector2(1.0, 5.0), Color(1.0, 0.50, 0.18), Vector2(0.02, 0.045), Vector2(1.0, 2.6))
	spray("chip", 16, at, Vector3.UP, 0.8, Vector2(4.0, 11.0), Color(0.32, 0.28, 0.22), Vector2(0.015, 0.06), Vector2(0.7, 1.4))
	var ground := ground_under(at)
	if ground.y > -INF and at.y - ground.y < radius * 0.7:
		mark("scorch", ground, Vector3.UP, radius * 0.55, 22.0)
		dust_ring(ground, radius * 1.1, 14)


func dust_ring(at: Vector3, radius: float, count := 18, color := DUST) -> void:
	if quiet:
		return
	for i in count:
		var a := TAU * (i + rng.randf()) / count
		var d := Vector3(cos(a), 0.0, sin(a))
		emit("dust", at + d * radius * 0.25 + Vector3.UP * 0.15, d * radius * rng.randf_range(1.8, 3.0) + Vector3.UP * rng.randf_range(0.3, 1.4), Color(color, rng.randf_range(0.45, 0.8)), rng.randf_range(0.30, 0.55) * clampf(radius * 0.3, 0.6, 1.8), rng.randf_range(0.8, 1.9))


## Small named bursts used by the movement code.
func burst(kind: String, at: Vector3, dir: Vector3, count: int) -> void:
	if quiet:
		return
	match kind:
		"dust":
			var surface := surface_at(at, Vector3.UP)
			var c := DUST if surface == "stone" else Color(0.42, 0.37, 0.27)
			spray("dust", clampi(count / 3, 2, 8), at + Vector3.UP * 0.08, (dir + Vector3.UP * 0.4).normalized(), 0.9, Vector2(0.4, 1.8), Color(c, 0.38), Vector2(0.14, 0.30), Vector2(0.5, 1.2), 0.3)
			if surface != "stone":
				spray("leaf", clampi(count / 4, 1, 5), at + Vector3.UP * 0.1, Vector3.UP, 0.9, Vector2(0.8, 2.6), Color(0.33, 0.33, 0.16), Vector2(0.035, 0.07), Vector2(1.0, 2.2), 0.4)
		"splash":
			spray("spray", count, at, Vector3.UP, 0.55, Vector2(1.6, 4.6), Color(0.82, 0.87, 0.86, 0.8), Vector2(0.08, 0.20), Vector2(0.35, 0.75), 0.4)
			spray("mist", 3, at, Vector3.UP, 0.7, Vector2(0.3, 0.9), Color(0.86, 0.9, 0.9, 0.5), Vector2(0.3, 0.5), Vector2(0.8, 1.4), 0.4)
		"heal":
			spray("mote", count, at, Vector3.UP, 1.4, Vector2(0.4, 1.6), Color(0.78, 0.92, 0.50, 0.9), Vector2(0.016, 0.034), Vector2(0.7, 1.6), 0.7)


func sparks(at: Vector3, dir: Vector3, count := 12) -> void:
	spray("spark", count, at, dir, 0.7, Vector2(3.0, 9.0), Color(1.0, 0.78, 0.45), Vector2(0.004, 0.008), Vector2(0.12, 0.35))


## Ground under a point: terrain or any solid.
func ground_under(at: Vector3) -> Vector3:
	var q := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 1.5, at + Vector3.DOWN * 12.0, 1)
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	if hit.is_empty():
		return Vector3(at.x, -INF, at.z)
	return hit.position


## Extra mesh (vines, ice, flames...) handed over to the pool: freed after `life`.
func keep(node: Node3D, life: float, step := Callable()) -> void:
	add_child(node)
	var item := {"node": node, "left": life, "life": life}
	item.step = step if step.is_valid() else func(_n, _t): pass
	timed.append(item)
