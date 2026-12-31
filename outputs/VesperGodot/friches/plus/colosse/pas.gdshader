shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, diffuse_burley, specular_disabled, shadows_disabled;
// What a foot of the Berce-Colline raises when it lands: a ring of dust and torn grass, or a crown of water.
// One quad per puff. INSTANCE_CUSTOM: bearing, distance, size, chance. age: seconds since the landing.
#include "res://friches/noise.gdshaderinc"
uniform float age = 100.0;
uniform float water = 0.0;
uniform float wide = 4.6;
uniform vec3 dust : source_color = vec3(0.52, 0.45, 0.33);
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
varying float fade;
varying vec4 own;
varying float drop;

void vertex() {
	own = INSTANCE_CUSTOM;
	float a = own.x * TAU;
	float t = age * (0.85 + 0.3 * own.w);
	drop = water * step(0.42, own.w);
	vec3 out_ = vec3(cos(a), 0.0, sin(a));
	float run = 1.0 - exp(-t * 1.5);
	vec3 p = out_ * (wide * (0.75 + 0.35 * own.y) + run * (1.5 + 3.2 * own.y)) + vec3(0.0, 0.35 + run * (0.2 + 1.3 * own.z * own.z), 0.0);
	float size = (0.6 + 1.2 * own.z) * (0.45 + 1.1 * run);
	fade = smoothstep(0.0, 0.10, t) * (1.0 - smoothstep(0.5, 2.9 + own.w, t)) * 0.20;
	if (water > 0.5) {
		if (drop > 0.5) {           // sheets of drops thrown up, that fall back
			float up = 5.0 + 6.5 * own.z;
			p = out_ * (wide * 0.9 + t * (1.2 + 2.6 * own.y)) + vec3(0.0, up * t - 4.9 * t * t, 0.0);
			size = 0.6 + 1.0 * t;
			fade = step(0.0, p.y + 0.4) * smoothstep(0.0, 0.06, t) * (1.0 - smoothstep(1.0, 2.5, t)) * 0.80;
		} else {
			p.y = 0.10 + run * 1.7 * own.z * own.z;
			fade *= 0.95;
		}
	}
	fade *= step(age, 5.0);
	vec4 v = MODELVIEW_MATRIX * vec4(p, 1.0);
	float turn = own.w * TAU + t * 0.15;
	vec2 q = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * VERTEX.xy;
	if (drop > 0.5) {
		q = VERTEX.xy * vec2(0.55, 1.5);
	}
	v.xy += q * size * step(0.002, fade);
	VERTEX = v.xyz;
	NORMAL = normalize(vec3(q * 0.6, 1.0));
	POSITION = PROJECTION_MATRIX * v;
}

void fragment() {
	vec2 c = UV * 2.0 - 1.0;
	float r = length(c);
	float n = fbm3(vec3(UV * 2.6 + own.xy * 17.0, own.w * 9.0 + age * 0.18));
	float puff = smoothstep(1.0, 0.25, r + (n - 0.5) * 0.9);
	// Threads of water that break into drops as they rise.
	float thread = vnoise(vec2(UV.x * 23.0 + own.x * 50.0, UV.y * 3.0 + own.y * 40.0));
	float bead = vnoise(vec2(UV.x * 41.0 + own.y * 70.0, UV.y * 17.0 + own.x * 30.0));
	float beads = smoothstep(0.52, 0.80, mix(thread, bead, clamp(0.25 + age * 0.45, 0.0, 0.8))) * smoothstep(1.0, 0.35, r);
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth_tex, SCREEN_UV).r, 1.0);
	float soft = clamp((VERTEX.z - v.z / v.w) * 0.8, 0.0, 1.0);
	ALBEDO = mix(dust * mix(0.8, 1.1, n), vec3(0.56, 0.64, 0.67), water);
	ALPHA = clamp(mix(puff, beads, drop) * fade * soft, 0.0, 1.0);
	BACKLIGHT = ALBEDO * 0.5;
	ROUGHNESS = 1.0;
}
