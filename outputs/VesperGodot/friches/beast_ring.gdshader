shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, depth_test_disabled, shadows_disabled, blend_mix;
// Marks laid on the ground seen through a flat box: warnings of a strike about to land
// (mode 0, a thin line closes in on the rim), crest of a shockwave (mode 1), scorched earth (2),
// slag spilt on the ground (3): black crust, molten cracks that die out with `progress`.
// Only the ground takes them: never what is at arm's length (weapon, hands), walls or foliage.
#include "res://friches/beast_noise.gdshaderinc"
uniform sampler2D depth_map : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec3 color : source_color = vec3(1.0, 0.45, 0.12);
uniform float progress = 0.0;
uniform float radius = 2.0;
uniform float strength = 1.0;
uniform int mode = 0;
global uniform float night;      // the eye opens in the dark: the same fire needs far less light
varying vec3 center;

void vertex() {
	center = MODEL_MATRIX[3].xyz;
}

void fragment() {
	float z = texture(depth_map, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	v.xyz /= v.w;
	vec3 w = (INV_VIEW_MATRIX * vec4(v.xyz, 1.0)).xyz - center;
	vec3 up = normalize(cross(dFdy(w), dFdx(w)) + vec3(0.0, 1e-7, 0.0));
	float r = length(w.xz) / radius;
	float px = clamp(fwidth(r), 0.0, 0.05);
	float reach = mode == 1 ? 2.0 : 0.8;
	float far = length(v.xyz);
	if (r > 1.08 || abs(w.y) > reach || far < 1.1) {
		discard;
	}
	// facing up; blades of grass stand upright, so what grows at ground level still takes half of it
	float ground = max(smoothstep(0.40, 0.66, abs(up.y)), 0.55 * smoothstep(0.42, 0.18, abs(w.y)));
	ground *= smoothstep(reach, reach * 0.7, abs(w.y)) * smoothstep(1.1, 1.7, far);
	float n = bn_fbm2(w.xz * 2.3 + center.xz);
	float fine = bn_noise2(w.xz * 13.0 + center.zx);
	float a = 0.0;
	vec3 col = color;
	if (mode == 0) {
		float edge = 0.95 + (n - 0.5) * 0.07;
		float lw = max(0.030 / radius, px * 1.1);
		float rim = smoothstep(lw * (1.0 + fine), 0.0, abs(r - edge)) * smoothstep(0.16, 0.42, n + 0.35 * fine);
		float shade = smoothstep(lw * 5.0, 0.0, abs(r - edge - lw * 1.5)) * 0.30;
		float line = progress * edge;
		float front = smoothstep(lw * 0.8, 0.0, abs(r - line)) * smoothstep(0.35, 0.60, n + 0.3 * fine) * 0.55;
		float veil = step(r, edge) * (0.035 + 0.10 * smoothstep(0.55, 0.85, fine) * smoothstep(edge - 0.55, edge, r)) * (0.5 + 0.5 * progress);
		float light = clamp(rim * (0.75 + 0.25 * progress) + front, 0.0, 1.0);
		col = mix(color * 0.12, mix(color, vec3(1.0, 0.93, 0.80), 0.30) * 1.15, clamp((light + veil * 2.0) / (light + shade + veil * 2.0 + 0.001), 0.0, 1.0));
		a = clamp(light + shade * (1.0 - light) + veil, 0.0, 0.95);
	} else if (mode == 1) {
		float crest = smoothstep(0.075, 0.0, abs(r - 0.93 + (n - 0.5) * 0.07));
		a = crest * (0.18 + 0.45 * smoothstep(0.35, 0.8, fine * 0.6 + n * 0.6)) * (1.0 - progress);
	} else if (mode == 3) {
		vec2 q = w.xz * 1.9 + center.xz * 0.37 + (n - 0.5) * 0.9;
		float vein = min(abs(bn_fbm2(q) - 0.5), abs(bn_fbm2(q * 1.7 + 19.0) - 0.5) * 1.3);
		float edge = smoothstep(1.0, 0.55, r + (n - 0.5) * 0.8);
		float life = 1.0 - progress;
		float hot = smoothstep(0.020 + 0.050 * life, 0.0, vein) * smoothstep(0.0, 0.5, life * 1.3 - r * 0.45 + (fine - 0.5) * 0.2);
		float glare = smoothstep(0.75, 0.05, r) * smoothstep(0.55, 1.0, life);
		hot = clamp(hot + glare * (0.15 + 0.45 * fine), 0.0, 1.0) * (0.82 + 0.18 * sin(TIME * 3.0 + n * 20.0));
		col = mix(vec3(0.018, 0.014, 0.013), mix(color, vec3(1.0, 0.50, 0.14), hot * 0.35) * 1.7, hot);
		a = edge * mix(0.88, 1.0, hot) * (1.0 - smoothstep(0.86, 1.0, progress));
	} else {
		a = smoothstep(1.0, 0.35, r + (n - 0.5) * 0.7) * 0.75 * (1.0 - smoothstep(0.6, 1.0, progress));
	}
	ALBEDO = col * (0.85 + 0.3 * n) * (mode == 3 ? 1.0 - 0.76 * night : 1.0);
	ALPHA = clamp(a * strength * ground, 0.0, 1.0);
}
