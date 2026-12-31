shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// A shaft of evening light standing above a bell: an upright card that always turns to the eye.

uniform float power = 0.0;
uniform float wide = 20.0;
uniform float tall = 600.0;
uniform float seed = 0.0;
uniform vec3 tint : source_color = vec3(1.0, 0.66, 0.28);

void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	vec3 to_eye = INV_VIEW_MATRIX[3].xyz - foot;
	vec3 side = normalize(vec3(to_eye.z, 0.0, -to_eye.x) + vec3(1e-4, 0.0, 0.0));
	vec3 at = foot + side * VERTEX.x * wide + vec3(0.0, (VERTEX.y + 0.5) * tall, 0.0);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.0);
}

void fragment() {
	float u = UV.x * 2.0 - 1.0;
	float h = clamp(1.0 - UV.y, 0.0, 1.0);          // never below zero: pow() would give a hole in the sky
	float flow = 0.86 + 0.14 * sin(h * 26.0 - TIME * 0.7 + seed) * sin(h * 7.0 + TIME * 0.31 + seed * 2.0);
	float core = exp(-u * u * 60.0) * 0.8;
	float halo = exp(-u * u * 5.0) * 0.34 * max(1.0 - u * u, 0.0);
	float rise = smoothstep(0.0, 0.02, h) * pow(max(1.0 - h, 0.0), 1.5);
	ALBEDO = tint * (core + halo) * rise * flow * power * 1.5;
}
