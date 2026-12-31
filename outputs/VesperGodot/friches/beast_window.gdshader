shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Panes of the wheelhouse worn by the Porte-Épave: salt, grime, and behind one of them a warm
// glow that wakes with the night. COLOR: r light behind, g random, b shard of a broken pane.
#include "res://friches/beast_noise.gdshaderinc"
uniform float night = 0.0;
uniform float dead = 0.0;
uniform float flash = 0.0;
uniform vec3 warm : source_color = vec3(1.0, 0.60, 0.24);

void fragment() {
	vec2 p = UV;
	float edge = min(min(p.x, 1.0 - p.x), min(p.y, 1.0 - p.y));
	float grime = bn_fbm2(p * vec2(3.0, 4.0) + COLOR.g * 9.0);
	float salt = smoothstep(0.42, 0.75, bn_fbm2(p * vec2(9.0, 2.0) + COLOR.g * 5.0) + 0.35 * (1.0 - smoothstep(0.0, 0.22, edge)));
	float crack = smoothstep(0.012, 0.0, abs(bn_fbm2(p * vec2(2.2, 1.7) + 3.0 + COLOR.g) - 0.52)) * step(0.45, COLOR.g);
	vec3 col = mix(vec3(0.018, 0.026, 0.028), vec3(0.24, 0.24, 0.20), salt * 0.75);
	col = mix(col, vec3(0.05, 0.045, 0.02), 0.5 * grime);
	col += crack * 0.25;
	// the room behind: a lamp that swings, the spokes of a wheel in front of it
	vec3 v = (INV_VIEW_MATRIX * vec4(-VIEW, 0.0)).xyz;
	vec2 deep = p - 0.5 + vec2(v.x, v.y) * 0.10;
	vec2 lamp = vec2(0.10 + 0.05 * sin(TIME * 0.9), 0.16);
	float halo = exp(-dot(deep - lamp, deep - lamp) * 5.0);
	float bulb = smoothstep(0.075, 0.045, length((deep - lamp) * vec2(1.0, 0.85)));
	vec2 w = deep - vec2(-0.10, -0.34);
	float r = length(w);
	float a = atan(w.y, w.x);
	float wheel = max(smoothstep(0.035, 0.022, abs(r - 0.30)), smoothstep(0.020, 0.010, abs(sin(a * 4.0)) * r / 4.0) * step(r, 0.40));
	float light = (0.30 + 0.85 * halo + 1.5 * bulb) * (1.0 - 0.80 * wheel) * (1.0 - 0.55 * salt) * (0.75 + 0.5 * grime);
	light *= COLOR.r * (1.0 - COLOR.b) * (0.94 + 0.06 * sin(TIME * 7.0 + sin(TIME * 3.1)));
	ALBEDO = col;
	ROUGHNESS = mix(0.10, 0.62, clamp(salt + grime * 0.4, 0.0, 1.0));
	SPECULAR = 0.55;
	EMISSION = warm * light * (0.10 + 1.0 * night) * (1.0 - dead) + vec3(1.0, 0.9, 0.8) * flash * 0.05;
}
