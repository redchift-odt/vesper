shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// The tail of a falling star: a band drawn from the head backwards, always turned towards the eye.
uniform vec3 back = vec3(0.0, 1.0, 0.0);
uniform float wide = 3.4;
varying vec2 at;

float sq(float x) {
	return x * x;
}

void vertex() {
	at = vec2(VERTEX.x * 2.0, VERTEX.z + 0.5);
	vec3 head = MODEL_MATRIX[3].xyz;
	vec3 p = head + back * at.y;
	vec3 side = normalize(cross(back + vec3(0.0001), p - INV_VIEW_MATRIX[3].xyz) + vec3(1e-5));
	p += side * at.x * wide * (1.0 - 0.75 * at.y);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
}

void fragment() {
	float core = exp(-sq(at.x / 0.16));
	float halo = exp(-sq(at.x / 0.45)) * 0.35;
	float along = pow(max(1.0 - at.y, 0.0), 1.7);
	ALBEDO = (mix(vec3(0.45, 0.65, 1.0), vec3(1.0), core * along) * (core * 1.6 + halo)) * along * 1.5;
}
