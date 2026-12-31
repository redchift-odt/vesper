extends RefCounted
## Wells of light under the trees. The canopy hides the sun too well for the haze alone to draw rays, so
## the light that would fall through its gaps is set by hand: a soft golden beam along the axis of the sun
## and a real pool of light at its foot. Owned by light.gd, laid around the camera as it walks.

const CELL := 9.0              # one gap at most per square of this side
const REACH := 66.0
const LAMPS := 12
const CANOPY := 25.0
const MOST := 48

const BEAM := """
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 tint : source_color = vec3(1.0, 0.86, 0.62);
uniform float power = 0.0;
varying float seen;
varying float seed;
void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	vec3 axis = MODEL_MATRIX[1].xyz;
	vec3 at = foot + axis * (VERTEX.y + 0.5);
	vec3 to_eye = INV_VIEW_MATRIX[3].xyz - at;
	vec3 side = cross(normalize(axis), to_eye);
	float across = length(side);
	float wide = length(MODEL_MATRIX[0].xyz);
	seed = INSTANCE_CUSTOM.x;
	at += side / max(across, 0.001) * VERTEX.x * wide * (1.0 + 0.25 * (0.5 - VERTEX.y));
	float far = length(to_eye);
	seen = smoothstep(0.34, 0.70, across / max(far, 0.001)) * smoothstep(1.5, 7.0, far) * (1.0 - smoothstep(44.0, 64.0, far)) * INSTANCE_CUSTOM.y;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.0);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(at, 1.0)).xyz;
}
void fragment() {
	float u = clamp(UV.x, 0.0, 1.0) * 2.0 - 1.0;
	float h = clamp(1.0 - UV.y, 0.0, 1.0);
	// Leaves cut the beam into threads that shift slowly with the wind.
	float t = TIME * 0.12;
	float threads = 0.74 + 0.18 * sin(u * 6.0 + seed * 40.0 + t * 3.0) + 0.14 * sin(u * 13.0 + seed * 91.0 - t * 2.0);
	threads *= 0.9 + 0.1 * sin(h * 11.0 + seed * 17.0 + t * 1.3);
	float body = exp(-u * u * 4.5) * (1.0 - u * u);
	float ends = smoothstep(0.0, 0.10, h) * (1.0 - smoothstep(0.55, 1.0, h));
	float z = texture(depth_map, SCREEN_UV).r;
	vec4 back = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	float room = clamp((VERTEX.z + back.z / -back.w) * 0.5, 0.0, 1.0);
	ALBEDO = tint * body * threads * ends * seen * power * room;
}
"""

var light
var world
var flora
var beams: MultiMeshInstance3D
var mat: ShaderMaterial
var lamps: Array[SpotLight3D] = []
var spots: Array = []                  # [foot, width, strength, seed]
var laid := Vector2(INF, INF)
var side := 0
var turned := Vector3.ZERO


func setup(owner) -> void:
	light = owner
	world = owner.world
	flora = world.flora
	var shader := Shader.new()
	shader.code = BEAM
	mat = ShaderMaterial.new()
	mat.shader = shader
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	quad.material = mat
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = quad
	mm.instance_count = MOST
	mm.visible_instance_count = 0
	beams = MultiMeshInstance3D.new()
	beams.name = "Shafts"
	beams.multimesh = mm
	beams.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	beams.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	beams.custom_aabb = AABB(Vector3(-1200, -50, -1200), Vector3(2400, 400, 2400))
	world.add_child(beams)
	for i in LAMPS:
		var l := SpotLight3D.new()
		l.shadow_enabled = false
		l.light_bake_mode = Light3D.BAKE_DISABLED
		l.spot_attenuation = 0.0
		l.spot_angle_attenuation = 0.9
		l.light_specular = 0.25
		l.distance_fade_enabled = true
		l.distance_fade_begin = 34.0
		l.distance_fade_length = 12.0
		l.hide()
		world.add_child(l)
		lamps.append(l)
	side = flora.crowns.get_width() if "crowns" in flora and flora.crowns else 0


func shade(x: float, z: float) -> float:
	var i := clampi(int((x / 2048.0 + 0.5) * side), 0, side - 1)
	var j := clampi(int((z / 2048.0 + 0.5) * side), 0, side - 1)
	return flora.crowns.get_pixel(i, j).r


## How strong the wells are for the present sky: a clear sun, neither level with the ground nor hidden.
func strength() -> float:
	return smoothstep(7.0, 16.0, light.height) * smoothstep(0.55, 0.05, light.cover) * (1.0 - light.night)


func update(camera: Camera3D) -> void:
	if side == 0:
		return
	var power := strength()
	var eye := camera.global_position
	var p := Vector2(eye.x, eye.z)
	if world.atlas == null or power < 0.01 or world.atlas.share("forest", p.x, p.y) < 0.05 or world.quality < 1:
		if beams.visible:
			beams.hide()
			for l in lamps:
				l.hide()
			laid = Vector2(INF, INF)
		return
	beams.show()
	mat.set_shader_parameter("power", power * 0.19)
	mat.set_shader_parameter("tint", light.sun.light_color.lerp(Color("ffc46a"), 0.22))
	if p.distance_squared_to(laid) > 36.0:
		laid = p
		choose(p)
		turned = Vector3.ZERO
	if turned.dot(light.to_sun) < 0.99999:
		turned = light.to_sun
		place(p)
	for l in lamps:
		l.light_energy = light.sun.light_energy * 3.2 * power
		l.light_color = light.sun.light_color.lerp(Color("ffd28a"), 0.4)
		l.light_volumetric_fog_energy = 0.8


## The gaps around a point: always the same ones at the same places.
func choose(p: Vector2) -> void:
	spots.clear()
	var a := Vector2i((p - Vector2.ONE * REACH) / CELL)
	var b := Vector2i((p + Vector2.ONE * REACH) / CELL)
	var way := Vector2(light.to_sun.x, light.to_sun.z).normalized() * 8.0
	for j in range(a.y, b.y + 1):
		for i in range(a.x, b.x + 1):
			var h := hash(Vector2i(i, j) * 7 + Vector2i(13, 5))
			var q := Vector2(i, j) * CELL + Vector2(h % 97, (h / 97) % 89) / 97.0 * CELL
			if q.distance_to(p) > REACH:
				continue
			var around := (shade(q.x + 12, q.y) + shade(q.x - 12, q.y) + shade(q.x, q.y + 12) + shade(q.x, q.y - 12)) * 0.25
			if around < 0.30:              # open country: the sun needs no help there
				continue
			var gap := 1.0 - shade(q.x + way.x, q.y + way.y)
			var luck := float((h / 8633) % 100) / 100.0
			if gap * 0.75 + luck * 0.6 < 0.68:
				continue
			var wide := 1.3 + 2.6 * luck
			var free := true
			for t: Vector3 in flora.trees:
				if Vector2(t.x, t.y).distance_squared_to(q) < pow(t.z + wide * 0.4, 2.0):
					free = false
					break
			if free:
				spots.append([Vector3(q.x, world.terrain.height(q.x, q.y), q.y), wide, 0.6 + 0.4 * luck, luck])
	spots.sort_custom(func(u, v): return p.distance_squared_to(Vector2(u[0].x, u[0].z)) < p.distance_squared_to(Vector2(v[0].x, v[0].z)))
	if spots.size() > MOST:
		spots.resize(MOST)


func place(_p: Vector2) -> void:
	var to_sun: Vector3 = light.to_sun
	var tall := minf(CANOPY / maxf(to_sun.y, 0.1), 62.0)
	var mm := beams.multimesh
	mm.visible_instance_count = spots.size()
	for i in spots.size():
		var s: Array = spots[i]
		var x := Vector3.UP.cross(to_sun).normalized() * float(s[1])
		mm.set_instance_transform(i, Transform3D(Basis(x, to_sun * tall, x.cross(to_sun)), s[0] - to_sun * 0.6))
		mm.set_instance_custom_data(i, Color(s[3], s[2], 0, 0))
	for i in LAMPS:
		var l := lamps[i]
		l.visible = i < spots.size()
		if l.visible:
			var s: Array = spots[i]
			var back := 30.0
			l.look_at_from_position(s[0] + to_sun * back, s[0], Vector3.UP)
			l.spot_range = back + 6.0
			l.spot_angle = rad_to_deg(atan(float(s[1]) * 0.75 / back))
