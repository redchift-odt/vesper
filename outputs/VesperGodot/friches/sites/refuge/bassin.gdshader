shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_schlick_ggx;
// Still water of the fountain and of the wash-house: shallow, clear, ringed by the falling jets.
#include "res://friches/noise.gdshaderinc"
global uniform float night;
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float swell(vec2 p) {
	return vnoise(p * 3.1 + TIME * 0.35) * 0.6 + vnoise(p * 7.3 - TIME * 0.6) * 0.4;
}

void fragment() {
	vec2 p = wp.xz;
	float e = 0.03;
	float h = swell(p);
	vec3 n = normalize(vec3((h - swell(p + vec2(e, 0.0))) * 0.8, 1.0, (h - swell(p + vec2(0.0, e))) * 0.8));
	float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0);
	ALBEDO = vec3(0.030, 0.062, 0.055);
	ALPHA = clamp(0.50 + fres * 0.45, 0.0, 0.95);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	ROUGHNESS = 0.05;
	SPECULAR = 0.6;
}
