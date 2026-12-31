shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx;
// The whale (baleine.gd). The mesh lies straight: VERTEX.xy across the body, UV.x along it. She is bent here
// along her course, so that her back rolls through the surface and her tail follows it.
#include "res://friches/noise.gdshaderinc"
#include "res://friches/sites/works/baleine.gdshaderinc"
uniform float head = -100.0;            // metres along her course
varying vec3 hide;                      // place on the body, in metres
varying float along;

void vertex() {
	float u = UV.x;
	float s = head - u * LONG;
	vec2 p = vec2(s, course(s, u));
	const float e = 0.012;
	vec2 q = vec2(s + e * LONG, course(s + e * LONG, u - e));
	vec2 t = normalize(q - p);                    // towards the head
	vec2 n = vec2(-t.y, t.x);
	hide = vec3(VERTEX.x, VERTEX.y, u * LONG);
	along = u;
	vec4 way = plan(s);
	vec3 ahead = vec3(way.z, 0.0, way.w);
	vec3 side = vec3(-way.w, 0.0, way.z);
	vec3 foot = vec3(way.x, p.y, way.y);
	VERTEX = foot + ahead * n.x * VERTEX.y + vec3(0.0, n.y * VERTEX.y, 0.0) + side * VERTEX.x;
	vec2 m = n * NORMAL.y + t * NORMAL.z;
	NORMAL = normalize(ahead * m.x + vec3(0.0, m.y, 0.0) + side * NORMAL.x);
}

void fragment() {
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	float r = length(hide.xy) / max(girth(along), 0.3);
	float crest = smoothstep(0.35, 0.9, hide.y / max(girth(along), 0.3));
	float a = fbm2(vec2(hide.x * 0.55 + 3.0, hide.z * 0.42));
	float b = vnoise(vec2(hide.x * 2.3, hide.z * 1.7));
	vec3 slate = mix(vec3(0.020, 0.028, 0.034), vec3(0.062, 0.078, 0.082), a);
	slate = mix(slate, vec3(0.30, 0.31, 0.29), smoothstep(-0.25, -0.75, hide.y / GIRTH) * 0.8);
	// Old scars, pale and thin, and barnacles round the head.
	float scar = 1.0 - smoothstep(0.0, 0.018, abs(vnoise(vec2(hide.y * 1.3 + hide.z * 0.9, hide.z * 0.7 - hide.y * 0.6) + 17.0) - 0.5));
	scar *= smoothstep(0.58, 0.74, vnoise(vec2(hide.z * 0.45 + 40.0, hide.y * 0.5)));
	slate = mix(slate, vec3(0.16, 0.18, 0.18), scar * 0.5);
	// The hide itself: mottled, dulled by salt in long streaks that run towards the tail.
	float mottle = fbm2(vec2(hide.y * 3.1 + hide.x, hide.z * 1.5) + 8.0);
	float streak = fbm2(vec2(hide.y * 2.6, hide.z * 0.28) + 60.0);
	slate *= 0.55 + 0.95 * mottle;
	slate = mix(slate, vec3(0.105, 0.115, 0.108), smoothstep(0.52, 0.80, streak) * 0.55);
	// Barnacles grow in patches, on the head and along the edge of the garden, no two alike.
	vec2 spread = vec2(atan(hide.y, abs(hide.x)) * 11.0, hide.z * 4.6);
	vec2 id = floor(spread);
	vec2 off = vec2(hash12(id + 3.1), hash12(id + 7.7)) * 0.5 + 0.25;
	float big = 0.12 + 0.24 * hash12(id + 11.3);
	float d = length(fract(spread) - off);
	float patch_ = smoothstep(0.55, 0.72, vnoise(vec2(hide.y * 0.9, hide.z * 0.65) + 23.0)) * smoothstep(0.62, 0.30, along);
	float shell = (1.0 - smoothstep(big * 0.75, big, d)) * step(0.45, hash12(id)) * patch_;
	slate = mix(slate, vec3(0.135, 0.135, 0.118) * (0.6 + 0.8 * hash12(id + 5.0)), shell * smoothstep(0.02, 0.07, d));
	// Pleats of the throat, under the waterline of her cheeks.
	float pleat = sin(hide.y * 17.0 + vnoise(vec2(hide.z * 0.6, 3.0)) * 3.0) * smoothstep(0.42, 0.30, along) * smoothstep(0.30, -0.15, hide.y / GIRTH);
	slate *= 1.0 + 0.28 * pleat;
	// The garden on her back.
	float garden = smoothstep(0.16, 0.25, along) * smoothstep(0.70, 0.56, along) * crest;
	garden = smoothstep(0.30, 0.58, garden * 0.85 + (a - 0.5) * 0.7 + (b - 0.5) * 0.35);
	float c = vnoise(vec2(hide.x * 6.1, hide.z * 5.3));
	vec3 moss = mix(vec3(0.018, 0.034, 0.010), vec3(0.075, 0.100, 0.026), b * 0.5 + c * 0.5);
	moss = mix(moss, vec3(0.110, 0.088, 0.034), smoothstep(0.62, 0.80, a) * 0.6);
	ALBEDO = mix(slate, moss, garden);
	// Tufts and folds: the light breaks on them.
	vec3 bump = vec3(vnoise(hide.xz * vec2(2.7, 2.1) + 5.0) - 0.5, 0.0, vnoise(hide.xz * vec2(2.7, 2.1) + 31.0) - 0.5) * 1.5 + vec3(c - 0.5, 0.0, b - 0.5) * 0.9;
	vec3 grain = vec3(0.0, pleat * 0.30 + (mottle - 0.5) * 0.9 + shell * 0.8, (vnoise(vec2(hide.y * 7.0, hide.z * 6.0)) - 0.5) * 0.7 - shell * 0.5);
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(mix(grain * 0.55, bump * 0.85, garden), 0.0)).xyz);
	ROUGHNESS = mix(clamp(0.34 + 0.34 * mottle + 0.3 * shell, 0.0, 1.0), 0.95, garden);
	SPECULAR = mix(0.42, 0.2, garden);
}
