shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, depth_draw_opaque;
// Wing skin: two-sided, lit through, branching veins, thin-film colours at grazing angles and
// tatters once the wing is broken. COLOR.r 0 on the battens, 1 between them; g root to edge.
#include "res://friches/beast_noise.gdshaderinc"
uniform vec3 root_color : source_color = vec3(0.13, 0.17, 0.18);
uniform vec3 edge_color : source_color = vec3(0.30, 0.38, 0.37);
uniform vec3 vein_color : source_color = vec3(0.10, 0.07, 0.075);
uniform vec3 through : source_color = vec3(0.36, 0.40, 0.36);
uniform float iris = 0.55;
uniform float torn = 0.0;
uniform float folded = 0.0;         // gathered in pleats when the wing is closed
uniform float flutter = 0.0;
uniform float charge = 0.0;
uniform vec3 glow_color : source_color = vec3(0.45, 0.70, 1.0);
uniform float flash = 0.0;
uniform float dead = 0.0;
uniform vec2 scale = vec2(4.0, 5.0);

void vertex() {
	float w = COLOR.r * COLOR.g;
	VERTEX += NORMAL * w * (0.02 + flutter * 0.09) * sin(TIME * (3.0 + flutter * 14.0) + UV.x * 9.0 + UV.y * 5.0);
}

float veins(vec2 p) {
	p += 0.22 * vec2(bn_noise2(p * 1.7), bn_noise2(p * 1.7 + 9.0));
	float a = abs(bn_fbm2(p * vec2(1.0, 0.45)) - 0.5);
	float b = abs(bn_fbm2(p * vec2(2.6, 1.5) + 3.0) - 0.5);
	return max(smoothstep(0.035, 0.0, a), 0.6 * smoothstep(0.03, 0.0, b));
}

void fragment() {
	vec2 p = UV * scale;
	float holes = bn_fbm2(p * 1.1 + 5.0);
	float tear = bn_fbm2(vec2(p.x * 3.0, p.y * 0.35) + 2.0);
	float edge = COLOR.g;
	if (torn > 0.0 && COLOR.r > 0.12 && (tear * (0.35 + 0.75 * edge) > mix(0.95, 0.36, torn) || holes > mix(1.0, 0.64, torn))) {
		discard;
	}
	if (edge > 0.965 + 0.05 * (bn_noise2(vec2(p.x * 7.0, 1.0)) - 0.7) && COLOR.r > 0.1) {
		discard;
	}
	float v = veins(p);
	float mott = bn_fbm2(p * 2.4 + 11.0);
	vec3 col = mix(root_color, edge_color, smoothstep(0.1, 0.95, edge + (mott - 0.5) * 0.5));
	col *= 0.72 + 0.6 * mott;
	col = mix(col, vein_color, v * 0.62);
	col = mix(col, root_color * 0.7, (1.0 - COLOR.r) * 0.5);
	vec3 nn = FRONT_FACING ? NORMAL : -NORMAL;
	float f = pow(1.0 - clamp(abs(dot(nn, VIEW)), 0.0, 1.0), 1.6);
	vec3 film = 0.5 + 0.5 * cos(6.2832 * (vec3(0.0, 0.30, 0.62) + f * 0.9 + mott * 0.55 + UV.x * 0.35));
	col = mix(col, col * 0.55 + film * vec3(0.28, 0.35, 0.38), iris * (0.18 + 0.55 * f) * (1.0 - 0.7 * folded));
	float pleat = 0.5 + 0.5 * sin(UV.x * scale.x * 26.0 + bn_noise2(p * 0.8) * 5.0);
	col *= mix(1.0, 0.66 + 0.46 * pleat * (0.6 + 0.8 * mott), folded * COLOR.r);
	ALBEDO = col;
	NORMAL = nn;
	float wr = bn_fbm2(p * vec2(9.0, 2.5));
	NORMAL_MAP = vec3(0.5 + (wr - 0.5) * mix(0.55, 0.15, folded) + (pleat - 0.5) * 0.5 * folded + (v - 0.3) * 0.10, 0.5 + (mott - 0.5) * 0.25, 1.0);
	ROUGHNESS = 0.36 + 0.25 * wr;
	SPECULAR = 0.5;
	BACKLIGHT = through * (0.75 - 0.5 * v) * (0.35 + 0.65 * COLOR.r) * (1.0 - 0.4 * dead);
	EMISSION = glow_color * v * charge * 1.8 * (1.0 - dead) + vec3(1.0, 0.95, 0.85) * flash * 0.18;
}
