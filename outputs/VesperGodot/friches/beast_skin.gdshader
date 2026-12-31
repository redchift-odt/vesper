shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
#include "res://friches/beast_noise.gdshaderinc"
// Sculpted hide of the large creatures: maps baked from the Blender sculpt (colour, normal,
// mask = occlusion / roughness / glow), plus a tiled scan that keeps close-ups sharp.
// COLOR: r moss length (shells), g mouth, b plates, a chest and flanks (breathing).
uniform sampler2D color_map : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D mask_map : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D detail_map : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float detail_scale = 16.0;
uniform float detail_depth = 0.55;
uniform float normal_depth = 1.0;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 glow_color : source_color = vec3(1.0, 0.55, 0.15);
uniform float glow = 0.0;
uniform vec3 resin : source_color = vec3(1.0);      // darkens the glowing parts themselves
uniform float rage = 0.0;
uniform float flash = 0.0;
uniform float dead = 0.0;
uniform float frost = 0.0;          // rime of the hunter called RIME
uniform float breath = 0.0;
uniform float rough_scale = 1.0;
uniform float spec = 0.38;
uniform float cavity = 0.45;        // hollows hold dirt: darker where the bake saw little sky
uniform float sheen = 0.0;          // thin-film reflections (glass scales, serpent skin)
uniform float sheen_shift = 0.0;
uniform float dirt = 0.0;           // dust after digging
uniform float metal = 0.0;          // burnished ridges of a copper shell
uniform float kindle = 1.0;         // > 1: only the hottest cracks show; the others wake with rage
uniform float quench = 0.0;         // rain puts the embers out, patch after patch
uniform float furnace = 0.0;        // fire gathered in the mouth and the throat
uniform float night = 0.0;          // the eye opens in the dark: the same fire needs far less light

void vertex() {
	VERTEX += NORMAL * breath * COLOR.a;
}

void fragment() {
	vec3 m = texture(mask_map, UV).rgb;
	vec3 col = texture(color_map, UV).rgb * tint;
	vec3 n = texture(normal_map, UV).xyz * 2.0 - 1.0;
	vec3 d = texture(detail_map, UV * detail_scale).xyz * 2.0 - 1.0;
	n.xy += d.xy * detail_depth * (1.0 - COLOR.g);
	float ao = m.r;
	float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	col *= 1.0 + 0.35 * (d.x + d.y) * detail_depth;
	col *= mix(1.0, smoothstep(0.05, 0.95, ao) * 0.95 + 0.12, cavity * (1.0 - COLOR.g));
	if (sheen > 0.0) {
		vec3 film = 0.5 + 0.5 * cos(6.2832 * (vec3(0.0, 0.33, 0.67) + fres * 1.1 + sheen_shift + n.x * 0.25));
		col = mix(col, col * 0.75 + film * 0.13, sheen * (0.12 + 0.75 * fres) * (1.0 - m.g));
	}
	col *= mix(vec3(1.0), resin, smoothstep(0.25, 0.8, m.b));
	float cold = 0.0;
	if (quench > 0.0) {
		cold = smoothstep(1.0 - quench * 1.25, 1.12 - quench * 0.9, bn_fbm2(UV * 9.0) + 0.12 * d.x) * quench;
		col = mix(col, col * vec3(0.45, 0.47, 0.50), cold * 0.75);
	}
	col = mix(col, vec3(0.30, 0.26, 0.20), dirt * 0.6);
	col = mix(col, col * vec3(0.72, 0.74, 0.76), dead * 0.6);
	float rime = smoothstep(1.0 - frost * 1.15, 1.25 - frost * 0.9, 0.55 * m.r + 0.35 * NORMAL.y * 0.5 + 0.35 + d.x * 0.4) * step(0.001, frost);
	col = mix(col, vec3(0.62, 0.72, 0.78), rime * 0.72);
	ALBEDO = clamp(col, vec3(0.0), vec3(0.85));
	NORMAL_MAP = n * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = normal_depth;
	ROUGHNESS = clamp(m.g * rough_scale * (1.0 - 0.45 * cold) + dirt * 0.3, 0.16, 1.0);
	SPECULAR = spec;
	METALLIC = metal * smoothstep(0.55, 0.25, m.g) * (1.0 - COLOR.g) * (1.0 - rime);
	AO = ao;
	AO_LIGHT_AFFECT = 0.25;
	float pulse = 0.75 + 0.25 * sin(TIME * (2.2 + rage * 3.5));
	// light trapped in the resin: deep in the middle, uneven, dark towards the rim
	float deep = mix(1.0, (0.35 + 1.3 * (1.0 - fres)) * (0.55 + 0.9 * clamp(0.5 + d.x * 1.6 + n.y * 0.5, 0.0, 1.0)), smoothstep(0.3, 0.9, m.b));
	float fire = kindle == 1.0 ? m.b : pow(m.b, mix(kindle, 1.25, rage));
	float lit = fire * deep * (glow + rage * 2.2) * pulse + furnace * (COLOR.g * m.b * m.b * (1.0 + 1.1 * n.y + 0.9 * d.x) * 1.9 + smoothstep(0.4, 1.0, COLOR.a) * m.b * 4.0);
	lit *= 1.0 - night * COLOR.g * (0.93 - 0.13 * ao * ao);
	EMISSION = mix(glow_color, vec3(1.0, 0.46, 0.10), clamp(furnace * COLOR.g, 0.0, 1.0) * 0.5) * lit * (1.0 - cold * 0.94) * (1.0 - dead) + col * flash * 0.9 + vec3(1.0, 0.9, 0.75) * flash * fres * 0.6;
}
