shader_type spatial;
render_mode diffuse_burley, specular_disabled, cull_disabled;
// Paper lotus on the canal: the flame in its heart shines through the petals. COLOR.a = tint of village_kit.py.
#include "res://friches/sites/refuge/palette.gdshaderinc"
uniform float lit = 0.0;
varying vec3 tint;
varying float heart;
varying float flick;

void vertex() {
	tint = TINTS[clamp(int(COLOR.a * 255.0) / 8, 0, 30)];
	heart = 1.0 - clamp(length(VERTEX.xz) / 0.30, 0.0, 1.0);
	vec3 o = MODEL_MATRIX[3].xyz;
	flick = 0.93 + 0.07 * sin(TIME * 6.3 + o.z * 9.0) * sin(TIME * 2.7 + o.z * 5.0);
}

void fragment() {
	vec3 n = normalize(NORMAL);
	NORMAL = dot(n, VIEW) < 0.0 ? -n : n;
	ALBEDO = tint * 0.62;
	ROUGHNESS = 0.9;
	EMISSION = mix(vec3(1.0, 0.38, 0.12), vec3(1.0, 0.74, 0.40), heart) * mix(vec3(0.55), tint, 0.6) * (0.42 + 2.2 * heart * heart) * lit * flick;
}
