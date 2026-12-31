shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// The haze between the grains: a strip along the way, always turned towards the eye, combed by the wind.
// Mesh: VERTEX on the way, NORMAL along it, UV = side (0..1), place along the way (0..1).
#include "res://friches/noise.gdshaderinc"
uniform float front = 0.0;
uniform float power = 1.0;
uniform float length_m = 50.0;
uniform float wide = 0.85;
uniform float dark = 0.0;
varying float seen;

void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 along = normalize(NORMAL);
	vec3 side = normalize(cross(along, CAMERA_POSITION_WORLD - p) + vec3(1e-4));
	float s = UV.y * length_m;
	p += vec3(0.0, 0.16 * sin(s * 0.55 - TIME * 0.8), 0.0);
	p += side * (UV.x - 0.5) * wide * (1.0 + 0.35 * sin(s * 0.9 + TIME * 0.5));
	float dist = distance(p, CAMERA_POSITION_WORLD);
	seen = smoothstep(front + 0.001, front - 0.08, UV.y) * smoothstep(0.0, 0.05, UV.y) * smoothstep(1.0, 0.93, UV.y) * smoothstep(1.0, 4.0, dist) * (1.0 - smoothstep(80.0, 130.0, dist));
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
}

void fragment() {
	float s = UV.y * length_m;
	float x = UV.x * 2.0 - 1.0;
	float strands = vnoise(vec2(UV.x * 9.0 + 0.6 * sin(s * 0.4), s * 0.55 - TIME * 0.9)) * 0.6 + vnoise(vec2(UV.x * 23.0, s * 1.3 - TIME * 1.6)) * 0.4;
	float run = fract(s / 13.0 - TIME * 0.42);
	float wave = exp(-pow((run - 0.5) * 4.0, 2.0));
	float a = pow(max(1.0 - x * x, 0.0), 1.5) * smoothstep(0.32, 0.85, strands) * (0.35 + 0.9 * wave);
	ALBEDO = vec3(1.0, 0.62, 0.15) * mix(1.15, 0.55, dark);
	ALPHA = clamp(a * seen * power * mix(0.80, 0.35, dark), 0.0, 0.85);
}
