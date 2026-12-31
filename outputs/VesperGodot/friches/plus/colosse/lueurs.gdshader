shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, shadows_disabled, fog_disabled;
// Fireflies of the back: they come out with the night, many more when the Berce-Colline sleeps.
// One quad each. INSTANCE_CUSTOM: four chances. They live in the coordinates of the body and drift by themselves.
global uniform float night;
uniform float crowd = 0.35;          // share of them that is out
varying float force;

void vertex() {
	vec4 s = INSTANCE_CUSTOM;
	float t = TIME * (0.25 + 0.3 * s.y) + s.x * 60.0;
	vec3 at = MODEL_MATRIX[3].xyz + vec3(sin(t) + 0.5 * sin(t * 2.3 + s.z * 9.0), 0.45 * sin(t * 1.4 + s.y * 7.0), cos(t * 0.8) + 0.5 * cos(t * 1.9 + s.w * 8.0)) * (0.8 + 1.4 * s.z);
	float pulse = pow(max(0.0, sin(TIME * (0.9 + 0.8 * s.w) + s.x * 40.0)), 3.0);
	float far = length(CAMERA_POSITION_WORLD - at);
	force = pulse * smoothstep(0.45, 0.85, night) * step(s.w, crowd) * (1.0 - smoothstep(130.0, 260.0, far));
	float size = 0.045 + far * 0.0034;
	vec3 p = at + (INV_VIEW_MATRIX[0].xyz * VERTEX.x + INV_VIEW_MATRIX[1].xyz * VERTEX.y) * size * step(0.001, force);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p, 1.0);
}

void fragment() {
	float r = length(UV - 0.5) * 2.0;
	float k = pow(max(1.0 - r, 0.0), 2.2) + 1.5 * pow(max(1.0 - r * 2.8, 0.0), 1.5);
	ALBEDO = vec3(0.92, 1.0, 0.42) * k * force * 1.7;
	ALPHA = clamp(k * force, 0.0, 1.0);
}
