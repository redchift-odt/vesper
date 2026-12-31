shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Living amber: the heart of the forest beasts and the storm gem. Deep, slow pulse, inclusions.
#include "res://friches/beast_noise.gdshaderinc"
uniform vec3 deep : source_color = vec3(0.42, 0.13, 0.02);
uniform vec3 light : source_color = vec3(1.0, 0.56, 0.14);
uniform float glow = 1.0;
uniform float rate = 1.3;
uniform float rage = 0.0;
uniform float charge = 0.0;
uniform float flash = 0.0;
uniform float dead = 0.0;
varying vec3 p;

void vertex() {
	p = vec3(UV * vec2(4.0, 3.0), 0.0) + NORMAL * 1.2;
}

void fragment() {
	float f = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	vec3 q = p + VIEW * 0.35;
	float veil = bn_fbm3(q * 1.6);
	float inc = smoothstep(0.62, 0.72, bn_fbm3(q * 4.2 + 3.0));
	float beat = pow(0.5 + 0.5 * sin(TIME * rate * (1.0 + rage) * 3.1416), 3.0);
	vec3 col = mix(deep, light, smoothstep(0.25, 0.75, veil) * 0.7) * (1.0 - 0.7 * inc);
	ALBEDO = col * 0.7;
	ROUGHNESS = 0.10 + 0.12 * veil;
	SPECULAR = 0.7;
	CLEARCOAT = 0.8;
	CLEARCOAT_ROUGHNESS = 0.05;
	EMISSION = col * (0.25 + 1.1 * f * f) * (glow + charge * 2.5 + rage * 0.7) * (0.55 + 0.75 * beat) * (1.0 - dead) * (1.0 - 0.6 * inc) + vec3(1.0, 0.9, 0.8) * flash * 0.3;
}
