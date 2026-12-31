shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Fog pearl grown by the Porte-Épave: nacre with slow veils, glowing like a lamp once the night falls.
#include "res://friches/beast_noise.gdshaderinc"
uniform float night = 0.0;
uniform float rage = 0.0;
uniform float dead = 0.0;
uniform float flash = 0.0;
uniform vec3 warm : source_color = vec3(1.0, 0.66, 0.34);
varying vec3 p;

void vertex() {
	p = NORMAL;
}

void fragment() {
	float f = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float veil = bn_fbm3(p * 2.2 + vec3(0.0, TIME * 0.05, TIME * 0.03));
	vec3 film = 0.5 + 0.5 * cos(6.2832 * (vec3(0.02, 0.36, 0.70) + (1.0 - f) * 0.9 + veil * 0.55));
	vec3 col = mix(vec3(0.80, 0.77, 0.72), film, 0.22 + 0.30 * (1.0 - f));
	ALBEDO = col * (0.75 + 0.25 * veil);
	ROUGHNESS = 0.16;
	SPECULAR = 0.6;
	CLEARCOAT = 0.7;
	CLEARCOAT_ROUGHNESS = 0.08;
	float beat = 0.80 + 0.20 * sin(TIME * (1.1 + rage * 2.0));
	EMISSION = (warm * (0.35 + 0.9 * f * veil * 1.6) * (0.22 + 0.55 * night + 0.6 * rage) * beat) * (1.0 - dead * 0.85) + vec3(1.0, 0.9, 0.8) * flash * 0.3;
}
