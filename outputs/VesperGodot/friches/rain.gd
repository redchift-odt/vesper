extends RefCounted
## Things that fall and glow with the weather and the hour: rain that stops under the roofs,
## its splashes, and the fireflies of clear nights. Owned by light.gd, follows the camera.

const SIDE := 34.0             # width of the shelter map around the camera
const SNAP := 4.0

var light
var world
var drops: GPUParticles3D
var splash: GPUParticles3D
var shelter: GPUParticlesCollisionHeightField3D
var flies: GPUParticles3D
var curtain: MeshInstance3D    # the far rain: two turning walls of streaks
var curtain_mat: ShaderMaterial
var under_roof := 0.0
var drop_mat: ShaderMaterial
var fly_mat: ShaderMaterial

const DROP := """
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix, fog_disabled;
global uniform float night;
global uniform float rain;
uniform vec3 tint : source_color = vec3(0.80, 0.86, 0.90);
uniform float flash = 0.0;
varying float away;
void vertex() {
	away = length((MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz);
}
void fragment() {
	// Thin quads: the edge samples read the UV outside 0..1.
	float across = clamp(1.0 - abs(UV.x * 2.0 - 1.0), 0.0, 1.0) * 0.6 + 0.4;
	float along = smoothstep(0.0, 0.35, UV.y) * smoothstep(1.0, 0.7, UV.y);
	ALBEDO = tint * (mix(0.62, 0.050, night) + flash * 0.8);
	ALPHA = across * along * mix(0.16, 0.30, rain) * smoothstep(0.5, 2.2, away) * (1.0 - smoothstep(11.0, 17.0, away));
}
"""

const CURTAIN := """
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix, fog_disabled;
global uniform float night;
global uniform float rain;
uniform float open = 1.0;
uniform float flash = 0.0;
varying vec3 at;
float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }
float layer(vec2 p, float speed, float cut) {
	p.x += p.y * 0.055;
	float column = floor(p.x);
	p.y = p.y * 0.42 + TIME * speed * (0.85 + 0.3 * hash(vec2(column, 3.0))) + hash(vec2(column, 1.0)) * 37.0;
	vec2 cell = vec2(column, floor(p.y));
	float r = hash(cell);
	float x = abs(fract(p.x) - 0.2 - 0.6 * hash(cell + 7.0));
	float w = fwidth(p.x);
	float y = fract(p.y);
	return step(cut, r) * smoothstep(0.10 + w, 0.0, x) * smoothstep(0.0, 0.35, y) * smoothstep(0.75, 0.4, y);
}
void vertex() { at = VERTEX; }
void fragment() {
	float a = atan(at.x, at.z) / TAU;
	float r = length(at.xz);
	// Squalls: the rain thickens and thins as it passes.
	float gust = 0.65 + 0.35 * sin(a * 31.0 + TIME * 0.6) * sin(a * 13.0 - TIME * 0.37);
	float s = layer(vec2(a * r * 34.0, at.y), 7.0, 0.45) + layer(vec2(a * r * 58.0 + 9.0, at.y * 1.4), 8.5, 0.4) * 0.6;
	ALBEDO = vec3(0.82, 0.87, 0.90) * (mix(0.72, 0.055, night) + flash * 0.8);
	ALPHA = clamp(s, 0.0, 1.0) * gust * mix(0.05, 0.15, rain) * open * smoothstep(-9.0, -5.0, at.y) * smoothstep(15.0, 8.0, at.y);
}
"""

const SPLASH := """
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_mix;
global uniform float night;
varying float age;
void vertex() {
	age = INSTANCE_CUSTOM.y;
	// A flat ring for half of them, a small crown for the others.
	float flat_one = step(0.5, fract(float(INSTANCE_ID) * 0.618));
	vec3 at = MODEL_MATRIX[3].xyz;
	float size = mix(0.25, 1.0, age);
	vec3 right = INV_VIEW_MATRIX[0].xyz;
	vec3 p = mix(right * VERTEX.x * 0.8 + vec3(0.0, (VERTEX.y + 0.045) * 0.9, 0.0), vec3(VERTEX.x, 0.012, VERTEX.y), flat_one) * size;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(at + p, 1.0)).xyz;
	COLOR.r = flat_one;
}
void fragment() {
	float r = length(UV * 2.0 - 1.0);
	float ring = smoothstep(0.60, 0.82, r) * smoothstep(1.0, 0.86, r);
	vec2 q = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y);
	float crown = smoothstep(0.16, 0.0, abs(abs(q.x) - q.y * 0.75 - 0.08)) * smoothstep(0.9, 0.2, q.y) + smoothstep(0.12, 0.0, length(q - vec2(0.05, 0.62)));
	ALBEDO = vec3(0.82, 0.88, 0.92) * mix(0.72, 0.060, night);
	ALPHA = mix(clamp(crown, 0.0, 1.0) * 0.55, ring * 0.5, COLOR.r) * (1.0 - age);
}
"""

const FLY := """
shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, depth_draw_never, blend_add, fog_disabled;
uniform float power = 0.0;
varying float glow;
void vertex() {
	float own = fract(float(INSTANCE_ID) * 0.7548);
	// Slow breaths of light, each one at its own pace.
	float beat = sin(TIME * (0.8 + own * 1.3) + own * 40.0);
	glow = smoothstep(0.15, 0.95, beat) * COLOR.a;
	vec3 at = MODEL_MATRIX[3].xyz;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(at + INV_VIEW_MATRIX[0].xyz * VERTEX.x + INV_VIEW_MATRIX[1].xyz * VERTEX.y, 1.0)).xyz;
}
void fragment() {
	float r = length(UV * 2.0 - 1.0);
	float core = smoothstep(0.24, 0.0, r);
	float halo = pow(max(1.0 - r, 0.0), 3.0);
	ALBEDO = (vec3(0.95, 1.0, 0.55) * core * 5.0 + vec3(0.55, 0.85, 0.22) * halo * 0.55) * glow * power;
}
"""


func setup(l) -> void:
	light = l
	world = l.world
	var level: int = world.quality
	shelter = GPUParticlesCollisionHeightField3D.new()
	shelter.size = Vector3(SIDE, 60, SIDE)
	shelter.resolution = GPUParticlesCollisionHeightField3D.RESOLUTION_512 if level >= 1 else GPUParticlesCollisionHeightField3D.RESOLUTION_256
	shelter.update_mode = GPUParticlesCollisionHeightField3D.UPDATE_MODE_WHEN_MOVED
	shelter.follow_camera_enabled = false
	shelter.visible = false
	world.add_child(shelter)

	splash = particles("Splashes", [900, 2000, 3400][level], 0.26, material(SPLASH), Vector2(0.10, 0.10))
	splash.emitting = false
	var sm := ParticleProcessMaterial.new()
	sm.gravity = Vector3.ZERO
	sm.collision_mode = ParticleProcessMaterial.COLLISION_DISABLED
	splash.process_material = sm

	drop_mat = material(DROP)
	drops = particles("Rain", [3000, 6500, 11000][level], 0.95, drop_mat, Vector2(0.010, 0.75))
	drops.preprocess = 1.0
	drops.transform_align = GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(13, 1.5, 13)
	m.direction = Vector3(0.12, -1.0, 0.05)
	m.spread = 1.5
	m.initial_velocity_min = 15.0
	m.initial_velocity_max = 19.0
	m.gravity = Vector3.ZERO
	m.collision_mode = ParticleProcessMaterial.COLLISION_HIDE_ON_CONTACT
	m.sub_emitter_mode = ParticleProcessMaterial.SUB_EMITTER_AT_COLLISION
	m.sub_emitter_amount_at_collision = 1
	drops.process_material = m
	drops.collision_base_size = 0.02
	drops.sub_emitter = drops.get_path_to(splash)

	curtain_mat = material(CURTAIN)
	curtain = MeshInstance3D.new()
	curtain.name = "RainCurtain"
	curtain.mesh = ArrayMesh.new()
	for r in [13.0, 24.0, 42.0]:
		var tube := CylinderMesh.new()
		tube.top_radius = r
		tube.bottom_radius = r
		tube.height = 26.0
		tube.radial_segments = 40
		tube.rings = 0
		tube.cap_top = false
		tube.cap_bottom = false
		curtain.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, tube.get_mesh_arrays())
		curtain.mesh.surface_set_material(curtain.mesh.get_surface_count() - 1, curtain_mat)
	curtain.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	curtain.visible = false
	world.add_child(curtain)

	fly_mat = material(FLY)
	flies = particles("Fireflies", [70, 140, 240][level], 12.0, fly_mat, Vector2(0.26, 0.26))
	flies.preprocess = 12.0
	var f := ParticleProcessMaterial.new()
	f.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	f.emission_box_extents = Vector3(20, 1.1, 20)
	f.gravity = Vector3.ZERO
	f.initial_velocity_min = 0.05
	f.initial_velocity_max = 0.25
	f.spread = 180.0
	f.turbulence_enabled = true
	f.turbulence_noise_strength = 0.8
	f.turbulence_noise_scale = 3.0
	f.turbulence_noise_speed = Vector3(0.1, 0.05, 0.1)
	f.color_ramp = world.fx.fade_ramp(Color.WHITE) if world.get("fx") else null
	flies.process_material = f
	for p in [drops, flies]:
		p.emitting = false
		p.visible = false


func material(code: String) -> ShaderMaterial:
	var s := Shader.new()
	s.code = code
	var m := ShaderMaterial.new()
	m.shader = s
	return m


func particles(name: String, amount: int, life: float, mat: Material, size: Vector2) -> GPUParticles3D:
	var g := GPUParticles3D.new()
	g.name = name
	g.amount = amount
	g.lifetime = life
	g.local_coords = false
	g.visibility_aabb = AABB(Vector3(-26, -40, -26), Vector3(52, 60, 52))
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var q := QuadMesh.new()
	q.size = size
	q.material = mat
	g.draw_pass_1 = q
	world.add_child(g)
	return g


func update(camera: Camera3D) -> void:
	var eye := camera.global_position
	var wet_air: bool = light.rain > 0.02 and eye.y > world.terrain.WATER
	if wet_air != drops.visible:
		drops.visible = wet_air
		drops.emitting = wet_air
		splash.visible = wet_air
		curtain.visible = wet_air
		shelter.visible = wet_air
	if wet_air:
		var ahead := -camera.global_transform.basis.z
		ahead.y = 0.0
		drops.global_position = eye + ahead.normalized() * 5.0 + Vector3(-1.2, 9.5, -0.5)
		drops.amount_ratio = clampf(light.rain, 0.05, 1.0)
		drop_mat.set_shader_parameter("flash", light.flash)
		# Under a roof the curtains fade: the rain is seen through the openings by its drops only.
		var ray := PhysicsRayQueryParameters3D.create(eye, eye + Vector3.UP * 26.0, 1)
		var covered: bool = not camera.get_world_3d().direct_space_state.intersect_ray(ray).is_empty()
		under_roof = move_toward(under_roof, 1.0 if covered else 0.0, 0.03)
		curtain_mat.set_shader_parameter("open", 1.0 - under_roof * 0.9)
		curtain_mat.set_shader_parameter("flash", light.flash)
		curtain.global_position = eye + Vector3.UP * 3.0
		# The map of roofs is redrawn only when the hunter has walked a few metres.
		var at := Vector3(snappedf(eye.x + ahead.x * 5.0, SNAP), snappedf(eye.y, 6.0), snappedf(eye.z + ahead.z * 5.0, SNAP))
		if shelter.global_position.distance_squared_to(at) > 1.0:
			shelter.global_position = at
	var power: float = light.night * (1.0 - clampf(light.rain * 3.0, 0.0, 1.0)) * (1.0 - light.cover * 0.5)
	var out: bool = power > 0.03
	if out != flies.visible:
		flies.visible = out
		flies.emitting = out
	if out:
		fly_mat.set_shader_parameter("power", power)
		flies.global_position = Vector3(eye.x, maxf(world.terrain.height(eye.x, eye.z), world.terrain.WATER) + 1.5, eye.z)
