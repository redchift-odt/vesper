shader_type spatial;
render_mode cull_back;
// Skin of the fish. UV: along the body, back to belly. UV2: rows and columns of scales. COLOR: r scaly, g shade, b ray.
#include "res://friches/plus/peche/nage.gdshaderinc"
uniform vec3 back : source_color;
uniform vec3 flank : source_color;
uniform vec3 belly : source_color;
uniform vec3 mark : source_color;
uniform vec3 ring : source_color = vec3(0.85, 0.70, 0.45);
uniform vec3 shine_a : source_color;
uniform vec3 shine_b : source_color;
uniform vec3 glow : source_color = vec3(0.0);
uniform float metal = 0.3;
uniform float rough = 0.3;
uniform float relief = 1.0;
uniform float head = 0.2;
uniform float gill = 0.2;
uniform float body = 0.8;
uniform vec3 mouth = vec3(0.0);
uniform vec3 eye_at = vec3(0.0, 0.0, 0.01);
// What makes each one: 0 or 1.
uniform float coin = 0.0;
uniform float lamp = 0.0;
uniform float spots = 0.0;
uniform float small = 0.0;
uniform float rust = 0.0;
uniform float veins = 0.0;
uniform float leafy = 0.0;
uniform float blots = 0.0;
uniform float bark = 0.0;
uniform float glass = 0.0;
uniform float chalk = 0.0;
uniform float grit = 0.0;
uniform float mist = 0.0;
uniform float plate = 0.0;
uniform float stars = 0.0;

void vertex() {
	obj = VERTEX;
	VERTEX = bend(VERTEX, 0.0);
}

// The scale over a point: xy place in it, z distance to its edge (1 on it), w shade of the ones before it.
vec4 scale_at(vec2 q, out vec2 id) {
	float shade = 0.0;
	for (int k = 2; k >= 0; k--) {
		float i = floor(q.x) - float(k);
		float off = 0.5 * mod(i, 2.0);
		float j = floor(q.y - off + 0.5);
		vec2 d = q - vec2(i, j + off);
		float r = length(vec2(d.x / 2.06, d.y / 0.585));
		if (r < 1.0) {
			id = vec2(i, j);
			return vec4(d.x / 2.06, d.y / 0.585, r, shade);
		}
		shade = max(shade, 1.0 - smoothstep(1.0, 1.30, r));
	}
	id = floor(q);
	return vec4(0.0, 0.0, 0.5, shade);
}

// Round spots scattered on the side: x depth of the spot, y halo.
vec2 speckle(vec2 p, float dense, float seed) {
	vec2 cell = floor(p);
	vec2 best = vec2(0.0);
	for (int x = -1; x <= 1; x++) {
		for (int y = -1; y <= 1; y++) {
			vec2 c = cell + vec2(float(x), float(y));
			float h = hash(c + seed);
			if (h < dense) {
				vec2 at = c + 0.5 + (vec2(hash(c + seed + 3.1), hash(c + seed + 9.7)) - 0.5) * 0.7;
				float r = 0.16 + 0.20 * hash(c + seed + 5.3);
				float d = length((p - at) * vec2(1.0, 1.0 + 0.3 * h)) + 0.05 * noise(p * 9.0);
				best = max(best, vec2(1.0 - smoothstep(r * 0.72, r, d), 1.0 - smoothstep(r, r * 1.65, d)));
			}
		}
	}
	return best;
}

// Stones side by side: x distance to the nearest heart, y to the joint, z a number for the stone.
vec4 cells(vec2 p) {
	vec2 cell = floor(p);
	float d1 = 9.0;
	float d2 = 9.0;
	float id = 0.0;
	for (int x = -1; x <= 1; x++) {
		for (int y = -1; y <= 1; y++) {
			vec2 c = cell + vec2(float(x), float(y));
			float d = length(p - c - 0.5 - (vec2(hash(c + 1.3), hash(c + 6.1)) - 0.5) * 0.8);
			if (d < d1) { d2 = d1; d1 = d; id = hash(c + 4.9); } else if (d < d2) { d2 = d; }
		}
	}
	return vec4(d1, d2 - d1, id, 0.0);
}

void fragment() {
	float s = UV.x;
	float v = UV.y;
	vec2 side = obj.zy;
	float wide = max(fwidth(UV2.x), fwidth(UV2.y));
	float crisp = 1.0 - smoothstep(0.35, 1.1, wide);
	float n1 = cloud(side * 26.0 + obj.x * 9.0);
	float n2 = cloud(side * 90.0 + obj.x * 31.0);

	// --- scales
	vec2 id = vec2(0.0);
	vec4 sc = scale_at(UV2, id);
	float limit = gill + 0.012 + 0.030 * (1.0 - pow(abs(v * 2.0 - 1.0), 2.0)) - 0.03 * smoothstep(0.35, 0.0, v);
	float scaly = COLOR.r * smoothstep(limit - 0.006, limit + 0.014, s + (n1 - 0.5) * 0.02) * (1.0 - glass * 0.0);
	float rnd = hash(id + 1.7);
	float rnd2 = hash(id + 8.3);
	float edge = smoothstep(0.80, 0.985, sc.z);
	vec2 tilt = vec2(sc.x * 0.55 + smoothstep(0.86, 1.0, sc.z) * 1.1, sc.y * 0.55) * relief;

	// --- colours from the back to the belly
	float lift = (n1 - 0.5) * 0.16 + (rnd - 0.5) * 0.10 * scaly;
	vec3 base = mix(back, flank, smoothstep(0.14, 0.42, v + lift));
	base = mix(base, belly, smoothstep(0.56, 0.82, v + lift));
	base *= 0.86 + 0.28 * n2;
	float r = rough;
	float m = metal * (0.45 + 0.55 * smoothstep(0.12, 0.35, v)) * mix(0.55, 1.0, scaly);
	vec3 light = vec3(0.0);
	vec2 look = tilt * scaly * crisp;

	float fres = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	vec3 sheen = mix(shine_a, shine_b, 0.5 + 0.5 * sin(fres * 5.0 + rnd * 2.4 * scaly + s * 7.0 + v * 4.0));
	base = mix(base, base * 0.45 + sheen * 0.62, (0.16 + 0.42 * m) * (0.35 + 0.65 * smoothstep(0.10, 0.40, v)) * mix(0.75, 1.0, rnd2));

	if (scaly > 0.0) {
		// Growth rings, a pale lip, a dark crease under the scale before.
		float rings = sin(sc.z * 26.0) * 0.5 + 0.5;
		base *= 1.0 - 0.10 * rings * scaly * crisp * relief;
		base = mix(base, base * 1.25 + 0.03, edge * (1.0 - smoothstep(0.985, 1.0, sc.z)) * 0.6 * scaly * crisp);
		base *= 1.0 - 0.62 * sc.w * sc.w * scaly * mix(0.35, 1.0, crisp) * min(relief + 0.2, 1.0);
		base *= mix(1.0, 0.84 + 0.32 * rnd, scaly);
	}
	if (coin > 0.0) {
		// A worn coin: beaded rim, a small head nobody recognises.
		vec2 c = vec2(sc.x - 0.42, sc.y * 0.62);
		float d = length(c);
		float a = atan(c.y, c.x);
		float beads = smoothstep(0.2, 0.8, sin(a * 26.0) * 0.5 + 0.5) * smoothstep(0.035, 0.0, abs(d - 0.40));
		float face = smoothstep(0.17, 0.13, length(c * vec2(1.0, 1.25) + vec2(0.02, 0.05 * sin(rnd * 40.0)))) + smoothstep(0.05, 0.02, abs(d - 0.28)) * step(0.4, rnd2);
		float wear = scaly * crisp * coin * smoothstep(0.10, 0.34, v);
		look += (vec2(dFdx(face), dFdy(face)) * 0.0 + normalize(c + 0.001) * (beads * 0.55 + smoothstep(0.03, 0.0, abs(d - 0.45)) * 0.8)) * wear;
		vec3 mint = mix(vec3(0.62, 0.47, 0.22), vec3(0.62, 0.60, 0.54), step(0.42, rnd));
		mint = mix(mint, vec3(0.50, 0.25, 0.13), step(0.86, rnd));
		base = mix(base, mint * (0.55 + 0.55 * n2 + 0.35 * beads - 0.22 * face), wear * 0.72);
		m = mix(m, 0.85, wear * 0.8);
	}
	if (rust > 0.0) {
		float q = cloud(side * 44.0 + 11.0) * 0.6 + n2 * 0.4;
		base = mix(base, vec3(0.38, 0.13, 0.045) * (0.7 + n2), smoothstep(0.50, 0.66, q) * 0.62 * rust * smoothstep(0.85, 0.45, v));
		base = mix(base, vec3(0.16, 0.36, 0.31) * (0.8 + 0.5 * n2), smoothstep(0.62, 0.76, n1) * 0.55 * rust);
		m *= 1.0 - 0.5 * smoothstep(0.5, 0.66, q) * rust;
		r += 0.18 * smoothstep(0.5, 0.66, q) * rust;
	}
	if (spots > 0.0) {
		vec2 sp = speckle(side * mix(26.0, 52.0, small), 0.52, 4.0) * smoothstep(0.80, 0.55, v) * smoothstep(0.02, 0.07, s);
		sp *= mix(1.0, smoothstep(0.52, 0.25, s), small);
		base = mix(base, ring, sp.y * (1.0 - sp.x) * 0.70 * spots * (1.0 - small));
		base = mix(base, mark * (0.75 + 0.5 * n2), sp.x * 0.90 * spots);
		m *= 1.0 - sp.x * 0.5;
	}
	if (leafy > 0.0) {
		// Fallen leaves: whole patches turn from green to russet, each scale with its rib.
		float turn = smoothstep(0.35, 0.72, cloud(side * 13.0 + 2.0) + (rnd - 0.5) * 0.30);
		vec3 tone = mix(vec3(0.17, 0.26, 0.055), vec3(0.52, 0.24, 0.04), turn);
		tone = mix(tone, vec3(0.62, 0.46, 0.09), step(0.80, rnd));
		float rib = smoothstep(0.10, 0.0, abs(sc.y)) + 0.6 * smoothstep(0.16, 0.0, abs(fract(sc.x * 5.0 - abs(sc.y) * 2.2) - 0.5));
		base = mix(base, tone * (0.65 + 0.7 * n2) * (1.0 + 0.35 * rib * crisp * scaly), 0.70 * leafy * smoothstep(0.88, 0.50, v));
	}
	if (blots > 0.0) {
		float pink = smoothstep(0.50, 0.60, cloud(side * vec2(8.0, 10.0) + 31.0) + (rnd - 0.5) * 0.10);
		float leaf = smoothstep(0.54, 0.63, cloud(side * vec2(7.0, 11.0) + 71.0) + (rnd - 0.5) * 0.08) * smoothstep(0.62, 0.35, v);
		base = mix(base, mark * (0.85 + 0.5 * n2), pink * 0.72 * smoothstep(0.92, 0.6, v));
		base = mix(base, vec3(0.16, 0.30, 0.15) * (0.8 + 0.6 * n2), leaf * 0.86);
	}
	if (bark > 0.0) {
		float streak = cloud(vec2(side.x * 16.0, atan(obj.x, obj.y) * 7.0) + 5.0);
		float fine = noise(vec2(side.x * 60.0, atan(obj.x, obj.y) * 26.0));
		base = mix(base, mark, smoothstep(0.48, 0.62, streak * 0.75 + fine * 0.25) * 0.72 * smoothstep(0.86, 0.55, v));
		base = mix(base, vec3(0.22, 0.30, 0.06), smoothstep(0.60, 0.78, n1) * 0.6 * smoothstep(0.6, 0.3, v));
		look += vec2(0.0, (fine - 0.5) * 0.5) * bark;
	}
	if (chalk > 0.0) {
		// Slate in thin beds; on it, chalk: rows of strokes, some words half wiped.
		float bed = noise(vec2(side.x * 7.0 + side.y * 3.0, side.y * 130.0 + n1 * 5.0));
		base *= 0.78 + 0.40 * bed;
		vec2 g = vec2(side.x * 34.0 + side.y * 7.0, side.y * 58.0 + 0.4);
		vec2 c = floor(g);
		vec2 f = fract(g) - 0.5;
		float h = hash(c + 2.0);
		float stroke = smoothstep(0.20, 0.10, abs(f.y + 0.16 * sin(f.x * 7.0 + h * 9.0))) * smoothstep(0.50 * h + 0.10, 0.50 * h, abs(f.x)) * step(0.34, h);
		stroke = max(stroke, 0.7 * smoothstep(0.10, 0.04, abs(noise(vec2(side.x * 30.0, 3.0)) * 0.05 + side.y - 0.006)) * 0.0);
		stroke *= smoothstep(0.30, 0.62, cloud(side * 120.0)) * smoothstep(0.10, 0.24, v) * smoothstep(0.86, 0.66, v) * smoothstep(0.10, 0.20, s);
		base = mix(base, mark * 0.92, stroke * 0.85);
		r = mix(r, 0.75, stroke);
		m *= 1.0 - stroke;
		look += vec2(0.0, (bed - 0.5) * 0.35);
	}
	if (grit > 0.0) {
		// Shagreen: a thousand small grains set in the skin.
		vec2 q = vec2(side.x * 190.0, atan(obj.x, obj.y) * 34.0);
		vec2 c = floor(q);
		vec2 f = fract(q) - 0.5 - (vec2(hash(c), hash(c + 4.4)) - 0.5) * 0.4;
		float bead = smoothstep(0.42, 0.10, length(f));
		look += f * bead * 1.8 * crisp;
		base = mix(base, base * 1.35 + 0.03, bead * 0.45);
		base = mix(base, mark, smoothstep(0.55, 0.70, n1) * 0.35 * smoothstep(0.8, 0.5, v));
	}
	if (mist > 0.0) {
		float veil = cloud(vec2(side.x * 7.0, side.y * 24.0) + 3.0);
		base = mix(base, vec3(0.80, 0.85, 0.87), smoothstep(0.35, 0.70, veil) * 0.50);
		base = mix(base, back * 0.8, smoothstep(0.45, 0.62, cloud(vec2(side.x * 26.0, side.y * 60.0))) * smoothstep(0.34, 0.12, v) * 0.6);
		float line = smoothstep(0.012, 0.0, abs(v - 0.44 + 0.05 * s));
		base = mix(base, mark, line * 0.35 * scaly);
	}
	if (stars > 0.0) {
		vec2 at = obj.xz;
		vec2 a = speckle(at * 34.0, 0.45, 2.0);
		vec2 b = speckle(at * 86.0, 0.40, 7.0);
		float top = smoothstep(0.35, 0.15, v);
		base = mix(belly, mix(back, flank, clamp(length(at + vec2(0.0, 0.18)) * 2.6 + (n1 - 0.5) * 0.5, 0.0, 1.0)), top);
		float foam = smoothstep(0.80, 1.0, COLOR.a + (n1 - 0.5) * 0.30);
		base = mix(base, vec3(0.88, 0.95, 0.96), foam * 0.85 * top);
		base = mix(base, mark, max(a.x * 0.8, b.x * 0.55) * top);
		light += glow * (a.x + b.x * 0.6) * top * mix(0.05, 0.50, night) * gleam;
		base = mix(base, base * 0.5 + sheen * 0.55, 0.35);
		look += vec2(n2 - 0.5) * 0.12;
	}
	if (glass > 0.0) {
		// Panes of blown glass in their lead; each has its colour, its bubbles, and lets the light through.
		vec3 a = vec3(0.012, 0.060, 0.36);
		vec3 b = vec3(0.010, 0.32, 0.29);
		vec3 c = vec3(0.62, 0.018, 0.030);
		vec3 d = vec3(0.90, 0.38, 0.020);
		vec3 e = vec3(0.085, 0.36, 0.035);
		// One window, not a patchwork: night blue on the back, then sea green, gold, and a red belly.
		float pick = v + (rnd - 0.5) * 0.20 + 0.05 * sin(s * 11.0);
		vec3 pane = mix(a * (0.6 + 1.1 * rnd2), b, smoothstep(0.20, 0.36, pick));
		pane = mix(pane, mix(e, d, 0.35), smoothstep(0.40, 0.47, pick) * 0.7);
		pane = mix(pane, d * (0.7 + 0.5 * rnd2), smoothstep(0.48, 0.58, pick));
		pane = mix(pane, c, smoothstep(0.70, 0.84, pick));
		pane = mix(pane, vec3(0.92, 0.74, 0.40), step(0.93, rnd2));
		vec4 big = cells(side * vec2(17.0, 22.0) + 3.0);
		float high = v + (big.z - 0.5) * 0.24;
		vec3 hood = mix(a * (0.7 + big.z), b, smoothstep(0.22, 0.34, high));
		hood = mix(hood, vec3(0.88, 0.46, 0.05) * (0.7 + 0.5 * big.z), smoothstep(0.42, 0.50, high));
		hood = mix(hood, c, smoothstep(0.74, 0.86, high));
		pane = mix(hood * (0.7 + 0.5 * n1), pane, scaly);
		pane *= 0.62 + 0.75 * noise(UV2 * vec2(3.0, 3.6) + rnd * 20.0);
		float lead = max(smoothstep(0.88, 0.94, sc.z), smoothstep(0.35, 0.75, sc.w)) * scaly;
		float plates = (1.0 - scaly) * COLOR.r * smoothstep(0.085, 0.045, big.y);
		lead = max(lead, plates);
		base = mix(pane, mark * (0.8 + 1.6 * n2), lead);
		r = mix(0.05, 0.42, lead);
		m = mix(0.0, 0.75, lead);
		// Light coming through: from the sky behind and above.
		float through = (1.0 - lead) * (0.40 + 0.60 * fres) * (0.55 + 0.45 * clamp((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y * 0.6 + 0.5, 0.0, 1.0));
		light += pane * through * mix(0.95, 0.10, night) * gleam;
		look = vec2(sc.x * 0.30, sc.y * 0.42) * scaly * crisp + (vec2(noise(UV2 * 5.0), noise(UV2 * 5.0 + 9.0)) - 0.5) * 0.22;
		look += vec2(0.0, 0.0);
	}
	if (plate > 0.0) {
		// Bronze plates of the head, riveted, ridged like a helmet.
		float hood = 1.0 - smoothstep(limit - 0.03, limit, s);
		vec4 q = cells(side * vec2(11.0, 15.0) + 1.7);
		float seam = smoothstep(0.060, 0.015, q.y + (n2 - 0.5) * 0.03);
		base *= mix(1.0, 0.78 + 0.45 * q.z, hood);
		look += normalize(side + vec2(0.31, 0.0) + 0.001) * smoothstep(0.16, 0.05, q.y) * 0.25 * hood;
		base = mix(base, mix(vec3(0.36, 0.16, 0.07), vec3(0.62, 0.36, 0.17), n1) * (0.7 + 0.6 * n2), hood * 0.70);
		base = mix(base, vec3(0.075, 0.17, 0.145), hood * seam * 0.62);
		m = mix(m, 0.80, hood * 0.7 * (1.0 - seam));
		look += vec2(sin(side.x * 260.0), cos(side.y * 230.0)) * 0.12 * hood * crisp;
	}

	// --- head: gill cover, lips, ring of the eye
	float bare = COLOR.r * (1.0 - scaly);
	float cheek = bare * smoothstep(0.02, 0.10, s);
	base = mix(base, base * (0.80 + 0.45 * cloud(side * 52.0)), cheek * 0.7);
	float fan = sin((atan(side.y - 0.01, side.x + 0.5 - gill * body + 0.055) * 13.0)) * smoothstep(gill - 0.12, gill - 0.02, s) * bare;
	look += vec2(0.0, fan * 0.16 * smoothstep(0.02, 0.06, length(vec2(side.y - 0.01, side.x + 0.5 - gill * body + 0.055))));
	float slit = 0.0;
	if (mouth.x > 0.0) {
		float d = side.y - (mouth.y + mouth.z * s * body);
		float open = smoothstep(mouth.x, mouth.x * 0.82, s) * COLOR.r;
		slit = open * smoothstep(0.0042, 0.0014, abs(d));
		base = mix(base, mix(base * 1.1, belly, 0.35), open * smoothstep(0.016, 0.006, abs(d)) * 0.5);
		base *= 1.0 - 0.88 * slit;
	}
	float eye_d = length(side - eye_at.xy) / eye_at.z;
	float socket = smoothstep(1.55, 1.02, eye_d) * bare;
	base *= 1.0 - 0.60 * socket;
	base *= mix(0.42, 1.0, COLOR.g);
	// Fine line of pores from the gill to the tail.
	float wave = v - 0.45 - 0.05 * sin(s * 3.0);
	float pores = smoothstep(0.012, 0.004, abs(wave)) * smoothstep(0.30, 0.10, abs(fract(UV2.x * 0.5) - 0.5)) * scaly * crisp * (1.0 - glass);
	base *= 1.0 - 0.45 * pores;

	if (veins > 0.0) {
		// Lightning under the skin: it wanders, and now and then the whole flank takes it.
		vec2 p = side * vec2(6.5, 17.0) + (vec2(noise(side * 70.0), noise(side * 70.0 + 5.0)) - 0.5) * 0.55 + (vec2(n1, n2) - 0.5) * 0.4;
		float a = abs(noise(p + 3.0) - 0.5) / max(length(fwidth(p)) * 0.8, 0.020);
		float b = abs(noise(p * 2.4 + 17.0) - 0.5) / max(length(fwidth(p)) * 2.0, 0.026);
		float near_a = smoothstep(9.0, 2.0, a);
		float bolt = smoothstep(1.0, 0.25, a) + 0.45 * smoothstep(1.0, 0.25, b) * near_a + 0.10 * near_a;
		float t = beat * 0.35 + s * 2.0;
		float pulse = 0.35 + 0.65 * pow(max(sin(t) * sin(t * 2.7 + 1.0), 0.0), 2.0) + 1.4 * pow(max(sin(t * 0.61 + 2.0), 0.0), 24.0);
		light += glow * bolt * pulse * smoothstep(0.90, 0.55, v) * (0.35 + 0.65 * smoothstep(0.05, 0.25, s)) * mix(0.55, 0.9, night) * gleam;
		base = mix(base, base * 0.45, near_a * 0.5 * smoothstep(0.9, 0.6, v));
	}
	if (lamp > 0.0) {
		// A paper lantern: the light stays in the belly and shows the ribs of the scales.
		float in_belly = smoothstep(0.34, 0.80, v + (n1 - 0.5) * 0.12) * smoothstep(gill - 0.06, gill + 0.10, s) * (1.0 - smoothstep(0.70, 0.95, s));
		float cell = mix(0.7, (0.55 + 0.6 * (1.0 - sc.z)) * (1.0 - 0.75 * sc.w), scaly * crisp);
		float breath = 0.86 + 0.14 * sin(beat * 0.45);
		light += glow * in_belly * cell * breath * mix(0.55, 1.45, night) * gleam;
		light += glow * 0.16 * smoothstep(0.2, 0.7, v) * scaly * cell * mix(0.5, 1.0, night) * gleam;
	}

	// --- water still running on it
	float wetness = 1.0 - dry;
	r = mix(r + 0.16, r, wetness);
	vec3 bump = normalize(vec3(look, 1.6));
	ALBEDO = clamp(base, 0.0, 0.95);
	METALLIC = m;
	ROUGHNESS = clamp(r + slit * 0.2, 0.04, 1.0);
	SPECULAR = 0.55;
	NORMAL_MAP = bump * 0.5 + 0.5;
	NORMAL_MAP_DEPTH = 1.0;
	CLEARCOAT = 0.55 * wetness;
	CLEARCOAT_ROUGHNESS = 0.10;
	AO = COLOR.g;
	EMISSION = base * fill() * (1.0 - 0.5 * m) + light;
	RIM = 0.10;
	RIM_TINT = 0.6;
}
