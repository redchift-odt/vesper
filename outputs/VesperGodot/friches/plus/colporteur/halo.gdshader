shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// The light around a flame, seen from very far: a soft disc that never gets smaller than a few pixels, so that
// one lantern is a star at the foot of the hills. Size of the quad: 1. Its place is the origin of the instance.
uniform float power = 0.0;
uniform float size = 1.6;               // metres, seen near
uniform float least = 0.012;            // share of the height of the picture it never goes under
uniform vec3 tint : source_color = vec3(1.0, 0.62, 0.28);
varying float far;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 to = CAMERA_POSITION_WORLD - o;
	float d = length(to);
	float s = max(size, least * 2.0 * d / PROJECTION_MATRIX[1][1]);
	far = smoothstep(6.0, 40.0, d);
	vec3 p = o + to / max(d, 0.01) * min(0.35, d * 0.5) + (INV_VIEW_MATRIX[0].xyz * VERTEX.x + INV_VIEW_MATRIX[1].xyz * VERTEX.y) * s;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p, 1.0);
}

void fragment() {
	float r = clamp(length(UV - 0.5) * 2.0, 0.0, 1.0);
	float soft = pow(max(1.0 - r, 0.0), 3.0) * 0.20;
	float core = pow(max(1.0 - r, 0.0), 14.0) * mix(0.0, 2.6, far);
	ALBEDO = tint * (soft + core) * power * (0.96 + 0.04 * sin(TIME * 6.1 + MODEL_MATRIX[3].x));
}
