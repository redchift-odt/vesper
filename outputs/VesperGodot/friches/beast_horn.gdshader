shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Tusks, claws, teeth, antlers: a scanned rough base fading into polished horn, growth rings,
// dirt in the grooves. UV.x runs around, 1 - UV.y from root to tip. `cut` breaks the tip off.
#include "res://friches/beast_noise.gdshaderinc"
uniform sampler2D base_map : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D base_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec2 tile = vec2(2.0, 6.0);
uniform vec3 base_tint : source_color = vec3(0.75, 0.62, 0.45);
uniform vec3 root_color : source_color = vec3(0.34, 0.26, 0.17);
uniform vec3 tip_color : source_color = vec3(0.78, 0.71, 0.56);
uniform float rough_part = 0.45;    // share of the length covered by the rough base
uniform float gloss = 0.32;
uniform float rings = 46.0;
uniform float metres = 0.0;          // 1: UV.y is a length in metres (branches), COLOR.r grows to the tips
uniform float cut = 1.0;
uniform vec3 core_color : source_color = vec3(0.72, 0.62, 0.46);
uniform vec3 glow_color : source_color = vec3(1.0, 0.6, 0.2);
uniform float glow = 0.0;
uniform float flash = 0.0;
uniform float dead = 0.0;

void fragment() {
	float along = metres > 0.5 ? COLOR.r : 1.0 - UV.y;
	bool core = UV.x > 4.0;            // the broken face, added by beast_model.gd: snap_horn()
	if (!core && cut < 1.0 && along > cut + 0.05 * (bn_noise2(UV * vec2(9.0, 3.0)) - 0.5)) {
		discard;
	}
	vec2 uv = UV * tile;
	vec3 b = texture(base_map, uv).rgb * base_tint;
	vec3 n = texture(base_normal, uv).xyz * 2.0 - 1.0;
	float wear = bn_fbm2(UV * vec2(7.0, 16.0));
	float rough = smoothstep(rough_part + 0.22, rough_part - 0.22, along + (wear - 0.5) * 0.5);
	float ring = 0.5 + 0.5 * sin(along * rings * 6.2832 + bn_fbm2(vec2(UV.x * 5.0, along * 9.0)) * 14.0);
	float streak = bn_fbm2(vec2(UV.x * 34.0, along * 3.0));
	vec3 horn = mix(root_color, tip_color, smoothstep(0.0, 0.85, along)) * (0.78 + 0.36 * streak) * (0.97 + 0.04 * ring * smoothstep(0.35, 0.65, wear));
	vec3 col = mix(horn, b, rough * 0.85);
	float crack = smoothstep(0.035, 0.0, abs(bn_fbm2(vec2(UV.x * 11.0, along * 1.6) + 4.0) - 0.5));
	col *= 1.0 - 0.45 * crack * (1.0 - along * 0.6);
	col *= smoothstep(-0.02, 0.10, along) * 0.65 + 0.35;
	if (core) {                        // splintered: pale marrow, darker towards the bark
		float grain = bn_fbm2(vec2(UV.x * 23.0, UV.y * 9.0));
		col = core_color * mix(0.95, 0.42, smoothstep(0.55, 1.0, UV.y)) * (0.55 + 0.75 * grain);
		n = vec3(0.0, 0.0, 1.0);
		rough = 1.0;
	} else if (!FRONT_FACING) {
		col = core_color * (0.6 + 0.4 * streak);
		NORMAL = -NORMAL;
	}
	ALBEDO = col;
	n.xy *= mix(0.12, 1.0, rough);
	n.y += (ring - 0.5) * 0.05 * (1.0 - rough);
	NORMAL_MAP = n * 0.5 + 0.5;
	ROUGHNESS = mix(gloss + 0.18 * (1.0 - streak), 0.85, rough);
	SPECULAR = 0.45;
	AO = core ? 0.85 : smoothstep(-0.05, 0.14, along);
	AO_LIGHT_AFFECT = 0.4;
	EMISSION = glow_color * glow * (core ? 0.0 : smoothstep(0.2, 1.0, along)) * (1.0 - dead) + vec3(1.0, 0.9, 0.75) * flash * 0.2;
}
