shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
// Lumps torn from the ground: scanned rock projected on three axes, soil packed in the hollows,
// and for a sod (`sod` = 1) the turf still on its back.
#include "res://friches/beast_noise.gdshaderinc"
uniform sampler2D rock_map : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 stone : source_color = vec3(0.62, 0.58, 0.52);
uniform vec3 soil : source_color = vec3(0.29, 0.245, 0.195);
uniform vec3 turf : source_color = vec3(0.33, 0.40, 0.14);
uniform float sod = 0.0;
uniform float scale = 2.1;
uniform float tinted = 0.0;         // particles: the burst gives the colour
uniform float heat = 0.0;           // slag: still molten in its cracks
varying vec3 op;
varying vec3 on;

void vertex() {
	op = VERTEX;
	on = NORMAL;
}

void fragment() {
	vec3 w = pow(abs(normalize(on)), vec3(4.0));
	w /= w.x + w.y + w.z;
	vec3 q = op * scale;
	vec3 c = texture(rock_map, q.zy).rgb * w.x + texture(rock_map, q.xz).rgb * w.y + texture(rock_map, q.xy).rgb * w.z;
	vec2 b = (texture(rock_normal, q.zy).xy * w.x + texture(rock_normal, q.xz).xy * w.y + texture(rock_normal, q.xy).xy * w.z) * 2.0 - 1.0;
	float grey = dot(c, vec3(0.333));
	float big = bn_fbm3(op * 3.1 + 7.0);
	vec3 q2 = op * scale * 2.7 + 0.3;      // the same scan, finer: grains that mip out with distance
	float fine = clamp(dot(texture(rock_map, q2.zy).rgb * w.x + texture(rock_map, q2.xz).rgb * w.y + texture(rock_map, q2.xy).rgb * w.z, vec3(0.333)) * 2.2, 0.0, 1.0);
	vec3 dry = mix(stone, COLOR.rgb * 1.75, tinted);
	vec3 wet = mix(soil, COLOR.rgb * 0.95, tinted);
	vec3 rock = dry * (0.15 + 2.5 * grey) * (0.78 + 0.44 * big);
	vec3 earth = wet * (0.60 + 0.85 * fine);
	float dirt = mix(smoothstep(0.52, 0.66, big + 0.25 * (fine - 0.5)), smoothstep(0.30, 0.44, big + 0.35 * (fine - 0.5)), sod);
	vec3 col = mix(rock, earth, dirt);
	float up = normalize(on).y + (bn_fbm3(op * 9.0) - 0.5) * 0.9;
	float grass = sod * smoothstep(0.45, 0.62, up);
	float blade = 0.45 * fine + 0.75 * bn_fbm3(op * vec3(46.0, 17.0, 46.0));      // tufts, not a coat of paint
	vec3 herb = mix(turf, vec3(0.40, 0.36, 0.17), smoothstep(0.5, 0.75, bn_fbm3(op * 6.5 + 2.0)) * 0.6);
	col = mix(col, herb * (0.18 + 1.15 * blade * blade), grass);
	if (heat > 0.0) {
		float seam = smoothstep(0.075, 0.0, abs(bn_fbm3(op * 5.0 + 3.0) - 0.5)) + 0.35 * smoothstep(0.55, 0.75, big);
		EMISSION = vec3(5.0, 1.15, 0.12) * seam * heat;
	}
	ALBEDO = col;
	ROUGHNESS = mix(0.82, 0.96, max(dirt, grass));
	SPECULAR = 0.3;
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * MODEL_MATRIX * vec4(vec3(b.x, 0.0, b.y) * mix(1.5, 1.0, dirt), 0.0)).xyz);
}
