shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_back, diffuse_burley, specular_schlick_ggx, ambient_light_disabled;
// The pond on the back and the brook that leaves it. It mirrors the sky like the flood of the valley (water.gdshader),
// without its marches: small water, always ruffled by the walk. UV.y = 1 in the brook, where it runs towards -x.
#include "res://friches/noise.gdshaderinc"
global uniform float rain;
global uniform float wind;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform sampler2D glass : filter_linear, repeat_disable;
uniform mat3 glass_view;
uniform vec2 glass_size = vec2(2.54, 1.43);
uniform float jolt = 0.0;               // rises at every step, dies in a few seconds
varying vec3 lp;
varying float brook;
varying mat3 turn;

void vertex() {
	lp = VERTEX;
	brook = UV.y;
	turn = mat3(MODEL_MATRIX);
}

float waves(vec2 p, float t) {
	float ring = length(p - vec2(-4.4, 11.0));
	float h = vnoise(p * 1.3 - vec2(t * 0.22, t * 0.17)) * 0.5 + vnoise(p * 3.3 + vec2(t * 0.4, -t * 0.3)) * 0.2 + vnoise(p * 7.0 - t * 0.6) * 0.07;
	h += sin(ring * 3.4 - t * 3.2) * 0.16 * jolt;
	return mix(h, vnoise(vec2(p.x * 1.6 + t * 2.2, p.y * 4.0)) * 0.6 + vnoise(vec2(p.x * 4.0 + t * 4.4, p.y * 9.0)) * 0.3, brook);
}

vec2 drops(vec2 p, float t) {
	vec2 g = vec2(0.0);
	for (int k = 0; k < 2; k++) {
		vec2 q = p * (1.9 + float(k)) + float(k) * 17.3;
		vec2 cell = floor(q);
		vec2 r = hash22(cell + float(k) * 3.1);
		float clock = t * 1.35 + r.x * 7.0;
		vec2 d = fract(q) - (hash22(cell + floor(clock) * 1.7) * 0.6 + 0.2);
		float len = length(d);
		float age = fract(clock);
		g += d / max(len, 0.01) * sin((len - age * 0.42) * 44.0) * exp(-abs(len - age * 0.42) * 26.0) * (1.0 - age) * step(r.y, rain * 1.1);
	}
	return g;
}

void fragment() {
	vec2 p = lp.xz;
	float e = 0.06;
	float h = waves(p, TIME);
	vec2 g = vec2(waves(p + vec2(e, 0.0), TIME) - h, waves(p + vec2(0.0, e), TIME) - h) / e * mix(0.10, 0.30, brook) * mix(0.7, 1.6, wind);
	g += drops(p, TIME) * 0.5 * rain;
	vec3 n = normalize(vec3(-g.x, 1.0, -g.y));
	vec3 wn = normalize(turn * n);
	vec3 vn = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
	NORMAL = vn;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth_tex, SCREEN_UV).r, 1.0);
	float thick = max(0.0, VERTEX.z - v.z / v.w);
	vec2 uv = SCREEN_UV + n.xz * 0.03 * smoothstep(0.0, 0.6, thick);
	vec3 behind = textureLod(screen_tex, uv, clamp(thick * 0.6, 0.0, 2.0)).rgb;
	float down = thick * abs(dot(normalize(VIEW), normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz)));
	vec3 body = mix(behind * mix(vec3(1.0), vec3(0.62, 0.70, 0.52), clamp(down * 1.5, 0.0, 1.0)), vec3(0.030, 0.050, 0.034), 1.0 - exp(-down * 1.7));
	float fres = 0.02 + 0.98 * pow(1.0 - clamp(dot(vn, VIEW), 0.0, 1.0), 5.0);
	vec3 way = (INV_VIEW_MATRIX * vec4(reflect(-VIEW, vn), 0.0)).xyz;
	way.y = abs(way.y) + 0.002;
	vec3 m = glass_view * way;
	vec2 q = m.xy / max(-m.z, 0.05) / glass_size;
	vec3 sky = textureLod(glass, clamp(vec2(0.5 + 0.5 * q.x, 0.5 - 0.5 * q.y), vec2(0.004), vec2(0.996)), 0.0).rgb;
	float shore = 1.0 - smoothstep(0.0, 0.06, down);
	float foam = brook * smoothstep(0.62, 0.85, vnoise(vec2(p.x * 3.0 + TIME * 3.0, p.y * 7.0))) * 0.35;
	ALBEDO = vec3(0.6) * foam;
	EMISSION = mix(body * (1.0 - fres), behind, shore) + sky * fres * (1.0 - shore);
	ROUGHNESS = 0.08;
	SPECULAR = 0.35 * (1.0 - shore);
}
