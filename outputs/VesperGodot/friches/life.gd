extends RefCounted
## Life and light of Les Friches, driven by world.update_fx(camera, delta): dust and pollen
## motes catching the sun around the camera, leaves falling from the trees, bird flocks
## circling the towers and butterflies over the flower patches. Everything is cheap:
## GPU particles that follow the camera and two small multimeshes moved on the CPU.

const FLOCKS := 4
const BIRDS := 9
const BUTTERFLIES := 18

var world
var rng := RandomNumberGenerator.new()
var motes: GPUParticles3D
var leaves: GPUParticles3D
var giant_leaves: GPUParticles3D
var birds: MultiMesh
var butterflies: MultiMesh
var flocks: Array = []          # {center: Vector3, radius, height, speed, phase}
var flutter: Array = []         # {home: Vector3, phase: float, speed: float}
var clock := 0.0
var tree_check := 0.0
var flower_spots: Array = []
var wings := {}


func setup(owner) -> void:
	world = owner
	rng.seed = 515


func build(quality: int) -> void:
	var scale: float = [0.4, 0.7, 1.0][quality]
	motes = GPUParticles3D.new()
	motes.name = "Motes"
	motes.amount = int(420 * scale)
	motes.lifetime = 9.0
	motes.preprocess = 9.0
	motes.visibility_aabb = AABB(Vector3(-20, -8, -20), Vector3(40, 18, 40))
	var mm := ParticleProcessMaterial.new()
	mm.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	mm.emission_box_extents = Vector3(13, 5, 13)
	mm.gravity = Vector3(0, -0.02, 0)
	mm.initial_velocity_min = 0.02
	mm.initial_velocity_max = 0.12
	mm.spread = 180.0
	mm.turbulence_enabled = true
	mm.turbulence_noise_strength = 0.6
	mm.turbulence_noise_scale = 4.0
	mm.turbulence_noise_speed = Vector3(0.1, 0.05, 0.08)
	mm.scale_min = 0.5
	mm.scale_max = 1.3
	mm.color_ramp = fade_ramp(Color(1.0, 0.95, 0.82))
	motes.process_material = mm
	motes.draw_pass_1 = dot_mesh(0.035)
	motes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	world.add_child(motes)

	leaves = leaf_emitter("Leaves", int(36 * scale), Vector3(16, 1.5, 16))
	giant_leaves = leaf_emitter("GiantLeaves", int(30 * scale), Vector3(9, 1.0, 9))
	var plaza: Vector2 = world.terrain.PLAZA
	giant_leaves.position = Vector3(plaza.x, world.terrain.height(plaza.x, plaza.y) + 15.0, plaza.y)

	# Bird flocks circling over the tallest parts of the city.
	var centers := [Vector2(-80, -40), Vector2(60, -20), Vector2(-30, 60), Vector2(90, 70)]
	for i in FLOCKS:
		var c: Vector2 = centers[i % centers.size()]
		flocks.append({"center": Vector3(c.x, 0, c.y), "radius": rng.randf_range(22, 40), "height": rng.randf_range(38, 58), "speed": rng.randf_range(0.12, 0.2) * (1.0 if i % 2 else -1.0), "phase": rng.randf() * TAU})
	birds = multimesh("Birds", bird_mesh(), FLOCKS * BIRDS, bird_material(), false)
	# Butterflies over flower patches near the camera.
	butterflies = multimesh("Butterflies", butterfly_mesh(), BUTTERFLIES, butterfly_material(), true)
	for i in BUTTERFLIES:
		flutter.append({"home": Vector3(0, -100, 0), "phase": rng.randf() * TAU, "speed": rng.randf_range(0.6, 1.2)})
		butterflies.set_instance_color(i, Color.from_hsv([0.12, 0.58, 0.02, 0.15, 0.95][i % 5] + rng.randf_range(-0.03, 0.03), 0.65, 1.0))
	flower_spots = world.flora.flower_spots


func fade_ramp(c: Color) -> GradientTexture1D:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.2, 0.8, 1.0])
	g.colors = PackedColorArray([Color(c, 0.0), Color(c, 0.75), Color(c, 0.75), Color(c, 0.0)])
	var t := GradientTexture1D.new()
	t.gradient = g
	return t


func dot_mesh(size: float) -> QuadMesh:
	var grad := Gradient.new()
	grad.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0)])
	var tex := GradientTexture2D.new()
	tex.gradient = grad
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	tex.width = 32
	tex.height = 32
	var m := StandardMaterial3D.new()
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	m.shading_mode = BaseMaterial3D.SHADING_MODE_PER_VERTEX
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = tex
	m.albedo_color = Color(2.2, 2.0, 1.6)
	m.proximity_fade_enabled = true
	m.proximity_fade_distance = 0.5
	m.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_ALPHA
	m.distance_fade_min_distance = 0.3
	m.distance_fade_max_distance = 1.2
	var q := QuadMesh.new()
	q.size = Vector2(size, size)
	q.material = m
	return q


func leaf_emitter(name: String, amount: int, extents: Vector3) -> GPUParticles3D:
	var g := GPUParticles3D.new()
	g.name = name
	g.amount = maxi(4, amount)
	g.lifetime = 9.0
	g.preprocess = 9.0
	g.visibility_aabb = AABB(Vector3(-20, -20, -20), Vector3(40, 24, 40))
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = extents
	m.gravity = Vector3(0.25, -0.9, 0.1)
	m.damping_min = 1.2
	m.damping_max = 2.0
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 2.5
	m.turbulence_noise_scale = 3.0
	m.angular_velocity_min = -160.0
	m.angular_velocity_max = 160.0
	m.angle_min = 0.0
	m.angle_max = 360.0
	m.scale_min = 0.7
	m.scale_max = 1.2
	m.color_ramp = fade_ramp(Color(1, 1, 1))
	g.process_material = m
	var tex: Texture2D = world.texture("res://friches/tex/leaf.png")
	var mat := StandardMaterial3D.new()
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.billboard_keep_scale = true
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	mat.alpha_scissor_threshold = 0.5
	mat.albedo_texture = tex
	mat.vertex_color_use_as_albedo = true
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	mat.backlight_enabled = true
	mat.backlight = Color(0.5, 0.55, 0.2)
	var q := QuadMesh.new()
	q.size = Vector2(0.14, 0.14)
	q.material = mat
	g.draw_pass_1 = q
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	world.add_child(g)
	return g


func multimesh(name: String, mesh: Mesh, count: int, material: Material, colors: bool) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = colors
	mm.mesh = mesh
	mm.instance_count = count
	var node := MultiMeshInstance3D.new()
	node.name = name
	node.multimesh = mm
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb = AABB(Vector3(-1500, -150, -1500), Vector3(3000, 500, 3000))
	world.add_child(node)
	wings[name] = node
	return mm


func bird_mesh() -> ArrayMesh:
	# Body and two wings; the shader flaps every vertex away from the body axis.
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var tris := [
		[Vector3(0, 0, -0.35), Vector3(0.06, 0, 0.25), Vector3(-0.06, 0, 0.25)],
		[Vector3(0, 0, -0.1), Vector3(0.75, 0, 0.05), Vector3(0, 0, 0.15)],
		[Vector3(0, 0, -0.1), Vector3(0, 0, 0.15), Vector3(-0.75, 0, 0.05)],
		[Vector3(0, 0, 0.2), Vector3(0.16, 0, 0.42), Vector3(-0.16, 0, 0.42)],
	]
	for t in tris:
		for v in t:
			st.set_normal(Vector3.UP)
			st.add_vertex(v)
	return st.commit()


func bird_material() -> ShaderMaterial:
	var sh := Shader.new()
	sh.code = """shader_type spatial;
render_mode cull_disabled, unshaded;
void vertex() {
	float span = abs(VERTEX.x);
	float flap = sin(TIME * 9.0 + float(INSTANCE_ID) * 1.7);
	VERTEX.y += flap * span * span * 0.9;
}
void fragment() {
	ALBEDO = vec3(0.07, 0.07, 0.08);
}
"""
	var m := ShaderMaterial.new()
	m.shader = sh
	return m


## Two wings, 3.4 cm each; the shader cuts and paints them.
func butterfly_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for s in [-1.0, 1.0]:
		var quad := [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]
		for idx in [0, 1, 2, 0, 2, 3]:
			st.set_normal(Vector3.UP)
			st.set_uv(quad[idx])
			st.add_vertex(Vector3(s * quad[idx].x * 0.034, 0, (quad[idx].y - 0.5) * 0.050))
	return st.commit()


func butterfly_material() -> ShaderMaterial:
	var sh := Shader.new()
	sh.code = """shader_type spatial;
render_mode cull_disabled;
varying vec3 tint;
void vertex() {
	float own = float(INSTANCE_ID) * 2.3;
	// Bursts of wing beats between short glides.
	float beat = smoothstep(-0.5, 0.2, sin(TIME * 1.7 + own));
	float open = mix(0.35, sin(TIME * 34.0 + own) * 0.9 + 0.25, beat);
	float x = abs(VERTEX.x);
	VERTEX = vec3(sign(VERTEX.x) * x * cos(open), x * sin(open), VERTEX.z);
	tint = COLOR.rgb;
}
float blob(vec2 p, vec2 c, vec2 r, float turn) {
	p -= c;
	p = vec2(p.x * cos(turn) + p.y * sin(turn), p.y * cos(turn) - p.x * sin(turn));
	return length(p / r) - 1.0;
}
void fragment() {
	float front = blob(UV, vec2(0.46, 0.30), vec2(0.56, 0.23), -0.42);
	float back = blob(UV, vec2(0.33, 0.70), vec2(0.36, 0.27), 0.45);
	float d = min(front, back);
	if (d > 0.0) discard;
	float edge = smoothstep(-0.30, -0.10, d);
	float body = 1.0 - smoothstep(0.03, 0.10, UV.x);
	float veins = smoothstep(0.82, 1.0, abs(sin(atan(UV.y - 0.5, UV.x + 0.05) * 9.0))) * 0.35;
	float spots = edge * (1.0 - smoothstep(0.03, 0.05, length(fract(UV * 7.0) - 0.5) * 0.14));
	vec3 col = mix(tint, tint * vec3(0.55, 0.42, 0.36), veins);
	col = mix(col, vec3(0.045, 0.032, 0.026), max(edge, body));
	ALBEDO = mix(col, vec3(0.55, 0.52, 0.45), spots * 0.6);
	BACKLIGHT = col * 0.35;
	ROUGHNESS = 0.85;
	SPECULAR = 0.2;
}
"""
	var m := ShaderMaterial.new()
	m.shader = sh
	return m


func update(camera: Camera3D, delta: float) -> void:
	clock += delta
	var eye := camera.global_position
	# Rain washes the dust out of the air and sends the wings to shelter; at night they sleep.
	var light = world.light
	var calm: float = (1.0 - clampf(light.rain * 4.0, 0.0, 1.0)) * (1.0 - light.night)
	motes.visible = calm > 0.02
	motes.amount_ratio = maxf(calm, 0.02)
	wings.Birds.visible = calm > 0.3
	wings.Butterflies.visible = calm > 0.5
	motes.global_position = eye + (-camera.global_transform.basis.z) * 6.0
	# Leaves fall around the camera only when trees are near.
	tree_check -= delta
	if tree_check <= 0.0:
		tree_check = 0.5
		var near := false
		var e2 := Vector2(eye.x, eye.z)
		for t in world.flora.trees:
			if e2.distance_squared_to(Vector2(t.x, t.y)) < 700.0:
				near = true
				break
		leaves.emitting = near
		# Butterflies settle on the flower patches closest to the camera.
		var picks := []
		for f in flower_spots:
			var d: float = e2.distance_squared_to(Vector2(f.x, f.z))
			if d < 1600.0:
				picks.append(f)
				if picks.size() >= 8:
					break
		for i in flutter.size():
			var home: Vector3 = flutter[i].home
			if picks.is_empty():
				flutter[i].home = Vector3(0, -100, 0)
			elif home.y < -50.0 or Vector2(home.x, home.z).distance_squared_to(e2) > 2500.0:
				flutter[i].home = picks[i % picks.size()] + Vector3(rng.randf_range(-2, 2), 0, rng.randf_range(-2, 2))
	var gy: float = world.terrain.height(eye.x, eye.z)
	leaves.global_position = Vector3(eye.x, gy + 11.0, eye.z)
	# Birds.
	for f in flocks.size():
		var fl: Dictionary = flocks[f]
		var a: float = fl.phase + clock * fl.speed
		# The flocks keep the hunter company over the whole map.
		if Vector2(fl.center.x - eye.x, fl.center.z - eye.z).length() > 340.0:
			var way := rng.randf() * TAU
			var far := rng.randf_range(90.0, 260.0)
			var cx := eye.x + sin(way) * far
			var cz := eye.z + cos(way) * far
			fl.center = Vector3(cx, maxf(world.terrain.height(cx, cz), 0.0), cz)
		var c: Vector3 = fl.center + Vector3(cos(a) * fl.radius, fl.height + sin(clock * 0.3 + f) * 3.0, sin(a) * fl.radius)
		var dir := Vector3(-sin(a), 0, cos(a)) * signf(fl.speed)
		for b in BIRDS:
			var off := Vector3(sin(b * 2.1 + clock * 0.7) * 3.0 + (b % 3 - 1) * 2.0, cos(b * 1.3 + clock * 0.9) * 1.2, (b / 3) * 2.2 - 2.0)
			var basis := Basis.looking_at(dir, Vector3.UP).rotated(dir, sin(clock + b) * 0.25)
			birds.set_instance_transform(f * BIRDS + b, Transform3D(basis * Basis.from_scale(Vector3.ONE * 0.9), c + basis * off))
	# Butterflies.
	for i in flutter.size():
		var fl: Dictionary = flutter[i]
		var home: Vector3 = fl.home
		if home.y < -50.0:
			butterflies.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * 0.001), Vector3(0, -100, 0)))
			continue
		var t: float = clock * fl.speed + fl.phase
		var p := home + Vector3(sin(t * 1.3) * 1.6 + sin(t * 3.1) * 0.3, 0.6 + sin(t * 2.3) * 0.35 + absf(sin(t * 5.0)) * 0.15, cos(t * 1.1) * 1.6)
		var v := Vector3(cos(t * 1.3) * 1.3 * 1.6, 0, -sin(t * 1.1) * 1.1 * 1.6)
		var basis := Basis.looking_at(v.normalized() if v.length() > 0.01 else Vector3.FORWARD, Vector3.UP)
		butterflies.set_instance_transform(i, Transform3D(basis * Basis.from_scale(Vector3.ONE * 1.6), p))
