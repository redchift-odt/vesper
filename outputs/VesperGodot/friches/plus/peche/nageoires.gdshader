shader_type spatial;
render_mode cull_disabled;
// Fins. UV: across the fin, root to edge. UV2.x: ray under the point. COLOR.r: kind (0 skin, 1 leaf, 2 plume, 3 fat,
// 4 petal, 5 ivy, 6 glass, 7 wing of the gurnard).
#include "res://friches/plus/peche/nage.gdshaderinc"
uniform vec3 base : source_color;
uniform vec3 edge : source_color;
uniform vec3 ray : source_color;
uniform vec3 eye : source_color = vec3(0.1, 0.4, 0.45);
uniform vec3 glow : source_color = vec3(0.0);
uniform float lamp = 0.0;
uniform vec3 flesh : source_color = vec3(0.4);     // the flank, whose last scales run out on the fin

void vertex() {
	obj = VERTEX;
	VERTEX = bend(VERTEX, UV.y * UV.y);
}

void fragment() {
	int kind = int(COLOR.r * 8.0 + 0.5);
	float u = UV.x;
	float v = UV.y;
	float lane = fract(UV2.x) - 0.5;
	float id = floor(UV2.x);
	float rnd = hash(vec2(id, 3.7));
	float n = cloud(vec2(UV2.x * 1.7, v * 9.0));
	float fine = noise(vec2(UV2.x * 9.0, v * 34.0));
	// Rays split in two, then in four, on their way out.
	float split = smoothstep(0.35, 0.80, v);
	float d = abs(abs(lane) - 0.17 * split);
	float rib = smoothstep(0.10 - 0.05 * v, 0.03, d) * (1.0 - 0.45 * v);
	float joints = smoothstep(0.6, 0.95, sin(v * 90.0 + rnd * 6.0) * 0.5 + 0.5) * rib * smoothstep(0.1, 0.4, v);
	float cut = 0.985 - 0.05 * rnd * 0.6 - 0.030 * smoothstep(0.10, 0.5, abs(lane)) - 0.02 * fine;
	vec3 tint = mix(base, edge, smoothstep(0.15, 0.95, v + (n - 0.5) * 0.35));
	tint *= 0.80 + 0.40 * n;
	tint = mix(tint, ray, rib * 0.62);
	tint = mix(tint, tint * 1.4 + 0.02, joints * 0.4);
	vec2 look = vec2(0.0, clamp(lane * 3.0, -1.0, 1.0) * 0.55);
	float r = 0.30;
	float through = 0.75 * (1.0 - rib * 0.7);
	vec3 light = glow * lamp * smoothstep(0.55, 1.0, v) * mix(0.10, 0.55, night) * gleam;
	if (kind == 1 || kind == 5) {
		// A leaf between each two rays: strong rib, side veins, toothed edge, green turning.
		float side = abs(lane);
		float vein = smoothstep(0.09, 0.02, abs(fract(v * 7.0 - side * 3.2) - 0.5) * 0.35);
		float mid = smoothstep(0.075, 0.02, side);
		float turn = smoothstep(0.30, 0.95, v * 0.75 + n * 0.55 + (rnd - 0.5) * 0.4);
		tint = mix(base, edge, kind == 5 ? turn * 0.6 : turn) * (0.65 + 0.7 * n);
		tint = mix(tint, ray, max(mid * 0.75, vein * 0.30));
		tint = mix(tint, vec3(0.16, 0.07, 0.02), smoothstep(0.70, 0.95, n + v * 0.25) * 0.55);
		cut = 0.995 - 0.34 * pow(side * 2.0, 2.2) - 0.035 * abs(fract(v * 11.0) - 0.5);
		look = vec2(vein * 0.4, sign(lane) * (0.35 - mid * 0.35));
		through = 0.9;
		r = 0.42;
	} else if (kind == 2) {
		// Plume: every ray is a feather, barred, with an eye near its end.
		float side = abs(lane);
		float barb = noise(vec2(v * 170.0 - side * 90.0, id * 3.0));
		float quill = smoothstep(0.050, 0.015, side);
		float bar = smoothstep(0.35, 0.65, sin(v * 46.0 - side * 7.0 + rnd) * 0.5 + 0.5);
		tint = mix(base, mix(edge, base * 0.45, bar), 0.35 + 0.45 * smoothstep(0.1, 0.8, v));
		vec2 q = vec2((v - 0.80) * 5.2, lane * 2.1);
		float ring = length(q);
		tint = mix(tint, edge, smoothstep(0.92, 0.80, ring));
		tint = mix(tint, vec3(0.020, 0.21, 0.26), smoothstep(0.66, 0.56, ring));
		tint = mix(tint, vec3(0.012, 0.018, 0.075), smoothstep(0.38, 0.28, ring));
		float iris = 0.5 + 0.5 * sin(dot(NORMAL, VIEW) * 7.0 + ring * 5.0);
		tint += vec3(0.05, 0.22, 0.28) * iris * smoothstep(0.80, 0.35, ring) * 0.6;
		tint *= 0.72 + 0.50 * barb;
		tint = mix(tint, vec3(0.70, 0.62, 0.48), quill * 0.65);
		cut = 0.995 - 0.16 * pow(side * 2.0, 2.6) - 0.05 * smoothstep(0.72, 0.9, barb);
		look = vec2(barb - 0.5, sign(lane) * 0.4);
		through = 0.55;
		r = 0.46;
	} else if (kind == 3) {
		tint = base * (0.8 + 0.4 * n);
		cut = 1.0;
		look = vec2(0.0);
	} else if (kind == 4) {
		// Petals of a water lily: white heart, pink tip, fine veins that follow the petal.
		float side = abs(lane);
		float vein = noise(vec2(lane * 26.0 * (1.2 - v * 0.7) + id * 9.0, v * 2.0));
		tint = mix(base, edge, smoothstep(0.35, 1.02, v + (side - 0.25) * 0.35));
		tint = mix(tint, ray, vein * 0.35 * smoothstep(0.1, 0.6, v));
		tint = mix(tint, vec3(0.62, 0.62, 0.20), smoothstep(0.22, 0.0, v) * 0.55);
		cut = 1.0 - 0.36 * pow(side * 2.0, 2.4);
		look = vec2((vein - 0.5) * 0.25, lane * 1.5);
		through = 1.0;
		r = 0.38;
	} else if (kind == 6) {
		float pane = floor(v * 4.0 + rnd);
		float h = hash(vec2(id, pane));
		float up = v + (h - 0.5) * 0.30;
		tint = mix(vec3(0.62, 0.02, 0.03), vec3(0.90, 0.38, 0.02), smoothstep(0.18, 0.40, up));
		tint = mix(tint, vec3(0.02, 0.32, 0.28), smoothstep(0.52, 0.66, up));
		tint = mix(tint, vec3(0.012, 0.07, 0.42), smoothstep(0.74, 0.88, up));
		tint *= 0.65 + 0.7 * n;
		float cross_bar = smoothstep(0.10, 0.04, abs(fract(v * 4.0 + rnd) - 0.02) * 0.7);
		float lead = max(smoothstep(0.46, 0.495, abs(lane)), cross_bar);
		lead = max(lead, smoothstep(0.94, 0.965, v));
		light += tint * (1.0 - lead) * mix(0.85, 0.10, night) * gleam;
		tint = mix(tint, ray * (1.0 + 1.5 * n), lead);
		r = mix(0.06, 0.4, lead);
		cut = 0.99;
		look = vec2(0.0, lane * 0.3);
	} else if (kind == 7) {
		// The great wing: copper gone green, an eye ringed with blue, a bright edge.
		vec2 q = vec2((u - 0.45) * 2.3, (v - 0.55) * 2.0);
		float ring = length(q) + (n - 0.5) * 0.12;
		tint = mix(base, edge, smoothstep(0.10, 0.75, v + (n - 0.5) * 0.5));
		tint = mix(tint, vec3(0.010, 0.040, 0.060), smoothstep(0.62, 0.50, ring));
		tint = mix(tint, eye * 1.5, smoothstep(0.05, 0.0, abs(ring - 0.60)));
		float dots = smoothstep(0.17, 0.09, length(vec2(lane, fract(v * 13.0) - 0.5) * vec2(0.9, 0.75)));
		tint = mix(tint, vec3(0.45, 0.88, 0.95), dots * smoothstep(0.58, 0.42, ring) * step(0.3, hash(vec2(id, floor(v * 13.0)))));
		tint = mix(tint, vec3(0.12, 0.42, 0.85), smoothstep(0.90, 0.96, v));
		tint = mix(tint, ray, rib * 0.45);
		tint += vec3(0.05, 0.16, 0.16) * pow(1.0 - abs(dot(NORMAL, VIEW)), 2.0);
		r = 0.24;
	}
	if (kind != 6 && kind != 3) {
		float far = v * UV2.y;             // from the root, along the fin
		bool tail = COLOR.g < 0.5;
		vec2 g = tail ? vec2(UV2.x * 0.9, far * 190.0) : vec2(UV2.x * 1.1, v * 34.0);
		g.x += 0.5 * mod(floor(g.y), 2.0);
		float shell = length(vec2(fract(g.x) - 0.5, (1.0 - fract(g.y)) * 0.62));
		float torn = (hash(floor(g)) - 0.5) * 0.10 + abs(lane) * 0.05;
		float last = 1.0 - (tail ? smoothstep(0.034, 0.066, far + torn * 0.16) : smoothstep(0.05, 0.17, v + torn));
		tint = mix(tint, flesh * (0.62 + 0.55 * smoothstep(0.62, 0.30, shell)), last * 0.92);
		look = mix(look, vec2((fract(g.x) - 0.5) * 0.8, 0.25), last);
		r = mix(r, 0.28, last);
		through *= 1.0 - 0.7 * last;
	}
	if (v > cut) {
		discard;
	}
	ALBEDO = clamp(tint, 0.0, 0.95);
	ROUGHNESS = r + dry * 0.2;
	SPECULAR = 0.55;
	METALLIC = 0.0;
	BACKLIGHT = tint * through * 0.42;
	NORMAL_MAP = normalize(vec3(look.x, look.y, 1.8)) * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = 1.0;
	CLEARCOAT = 0.4 * (1.0 - dry);
	CLEARCOAT_ROUGHNESS = 0.12;
	EMISSION = tint * fill() + light;
}
