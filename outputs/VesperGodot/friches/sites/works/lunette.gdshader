shader_type canvas_item;
// What the great telescope of La Coupole shows (lunette.gd): a round field of night, and five things in it.

uniform vec2 aim = vec2(0.0);           // middle of the field on the painted sky
uniform float open = 0.0;               // 0: the eye is not there yet, 1: it is
uniform float aspect = 1.778;
uniform vec2 marks[5];                  // moon, ringed planet, two sisters, cloud, your star

// Whole numbers: a hash made of sin() is not the same on both sides of a cell with every graphics card, and
// cuts the stars in two.
uvec2 mixed(ivec2 c, uint seed) {
	uvec2 v = uvec2(c + ivec2(4096)) * uvec2(1664525u, 22695477u) + uvec2(1013904223u + seed * 7919u, 1u + seed * 104729u);
	v.x += v.y * 1664525u;
	v.y += v.x * 1664525u;
	v ^= v >> uvec2(16u);
	v.x += v.y * 1664525u;
	v.y += v.x * 1664525u;
	v ^= v >> uvec2(16u);
	return v;
}

vec2 dice(ivec2 c, uint seed) {
	return vec2(mixed(c, seed) & uvec2(65535u)) / 65535.0;
}

// Gradient noise, about 0..1, soft and without a grid.
float mist(vec2 p) {
	vec2 c = floor(p);
	vec2 f = p - c;
	vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	float v[4];
	for (int k = 0; k < 4; k++) {
		vec2 o = vec2(float(k & 1), float(k >> 1));
		float a = dice(ivec2(c + o), 5u).x * 6.2831853;
		v[k] = dot(vec2(cos(a), sin(a)), f - o);
	}
	return clamp(0.5 + 0.72 * mix(mix(v[0], v[1], u.x), mix(v[2], v[3], u.x), u.y), 0.0, 1.0);
}

float mists(vec2 p) {
	const mat2 t = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));
	return mist(p) * 0.56 + mist(t * p * 2.1 + 7.0) * 0.28 + mist(t * t * p * 4.3 + 13.0) * 0.16;
}

float spark(vec2 d, float size) {
	float r = length(d) / size;
	float core = exp(-r * r * 2.2);
	float cross_ = exp(-abs(d.x) / size * 7.0) * exp(-abs(d.y) / size * 0.55) + exp(-abs(d.y) / size * 7.0) * exp(-abs(d.x) / size * 0.55);
	return core * 1.6 + cross_ * 0.30 + 0.05 / (r * r + 0.25);
}

vec3 field(vec2 p, float scale, float odds, uint seed) {
	vec2 g = p * scale;
	vec2 c = floor(g);
	vec3 sum = vec3(0.0);
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 o = c + vec2(float(i), float(j));
			vec3 h = vec3(dice(ivec2(o), seed), dice(ivec2(o), seed + 1u).x);
			if (h.z > odds) { continue; }
			float bright = pow(h.z / odds, 5.0) * 0.9 + 0.06;
			vec2 d = g - o - h.xy;
			float r = length(d);
			float tw = 0.86 + 0.14 * sin(TIME * (2.0 + 5.0 * h.x) + h.y * 40.0);
			vec3 tint = mix(vec3(0.70, 0.82, 1.0), vec3(1.0, 0.82, 0.60), smoothstep(0.35, 0.95, h.y));
			sum += tint * bright * tw * (exp(-r * r * 260.0 / (0.3 + bright * 2.0)) * 1.5 + 0.0022 * bright / (r * r + 0.004));
		}
	}
	return sum;
}

vec3 moon(vec2 d) {
	const float R = 0.345;
	float r = length(d) / R;
	if (r > 1.0) {
		return vec3(0.90, 0.92, 1.0) * 0.10 * exp(-(r - 1.0) * 3.2);
	}
	vec3 n = vec3(d / R, sqrt(max(1.0 - r * r, 0.0)));
	vec2 q = n.xy / (0.62 + 0.38 * n.z) * 3.0;
	float seas = smoothstep(0.50, 0.60, mists(q * 0.55 + 3.4));
	float h = 0.0;
	vec2 slope = vec2(0.0);
	for (int k = 0; k < 4; k++) {                 // craters: rims and floors, at four sizes
		float s = 1.6 * pow(1.9, float(k));
		vec2 g = q * s;
		vec2 c = floor(g);
		vec2 w = dice(ivec2(c), 40u + uint(k));
		if (dice(ivec2(c), 60u + uint(k)).x > 0.62) { continue; }        // here and there, not one in every cell
		vec2 v = g - c - 0.5 - (w - 0.5) * 0.5;
		float e = length(v) / (0.10 + 0.28 * w.x * w.y + 0.06 * w.x);
		slope += normalize(v + 1e-4) * -(e - 1.0) * exp(-(e - 1.0) * (e - 1.0) * 11.5) * 1.7 / (1.1 + 0.4 * float(k)) * (1.0 - 0.6 * seas);
		// A young one throws its dust far round.
		if (w.y > 0.90) { h += exp(-e * 0.9) * (0.7 + 0.3 * cos(atan(v.y, v.x) * 9.0)); }
	}
	vec3 bent = normalize(n + vec3(slope, 0.0) * 0.42);
	float sun = clamp(dot(bent, normalize(vec3(-0.80, 0.34, 0.42))), 0.0, 1.0);
	float grain = mists(q * 9.0) * 0.16 + 0.90;
	vec3 soil = mix(vec3(0.84, 0.81, 0.74), vec3(0.45, 0.45, 0.47), seas) * grain + vec3(0.16, 0.16, 0.15) * h;
	return soil * (pow(sun, 0.75) * 1.25 + 0.018) + vec3(0.02, 0.03, 0.05) * (1.0 - r);
}

vec3 ringed(vec2 d) {
	float a = 0.42;
	d = mat2(vec2(cos(a), -sin(a)), vec2(sin(a), cos(a))) * d;
	const float R = 0.105;
	float r = length(d) / R;
	vec3 c = vec3(1.0, 0.85, 0.62) * 0.05 * exp(-max(r - 1.0, 0.0) * 1.6);
	float ball = smoothstep(1.02, 0.97, r);
	float z = sqrt(max(1.0 - r * r, 0.0));
	float belts = 0.82 + 0.10 * sin(d.y / R * 13.0) + 0.06 * sin(d.y / R * 29.0 + 1.0);
	vec3 body = mix(vec3(0.95, 0.80, 0.55), vec3(0.78, 0.60, 0.40), smoothstep(0.75, 0.95, belts)) * belts * (0.25 + 0.85 * clamp(dot(vec3(d / R, z), normalize(vec3(-0.5, 0.3, 0.8))), 0.0, 1.0));
	vec2 e = vec2(d.x, d.y / 0.30) / R;
	float q = length(e);
	float ring_ = smoothstep(1.28, 1.36, q) * smoothstep(2.42, 2.34, q) * (0.55 + 0.30 * sin(q * 31.0) * sin(q * 17.0)) * (1.0 - 0.85 * smoothstep(0.05, 0.02, abs(q - 1.98)));
	bool before = d.y < 0.0;
	c = mix(c, body, ball);
	float veil = ring_ * (before ? 1.0 : 1.0 - ball);
	float shade = before ? 1.0 : (1.0 - 0.75 * smoothstep(1.0, 0.8, length(vec2(d.x - 0.03, d.y * 0.6) / R)));
	return mix(c, vec3(0.92, 0.80, 0.62) * (0.45 + 0.55 * ring_) * shade, veil * 0.9);
}

float strand(vec2 p, vec2 a, vec2 b) {
	vec2 ab = b - a;
	float k = clamp(dot(p - a, ab) / max(dot(ab, ab), 1e-6), 0.0, 1.0);
	return length(p - a - ab * k) - 0.004 * (1.0 - k);
}

// A cloud curled like a young fern: a stem that rises and rolls up, leaflets on both sides, gas all round.
vec3 cloud(vec2 d) {
	if (dot(d, d) > 0.55) { return vec3(0.0); }
	vec2 w = vec2(mists(d * 4.0 + 2.0), mists(d * 4.0 + 9.0)) - 0.5;
	vec2 q = d + w * 0.085;
	vec2 p = vec2(0.13, -0.40);
	float near_ = 9.0;
	float along = 0.0;
	float gas = 0.0;
	vec3 stars = vec3(0.0);
	for (int i = 0; i < 34; i++) {
		float s = float(i) / 33.0;
		float a = 1.92 - 0.75 * s - 7.2 * pow(s, 3.1);
		vec2 t = vec2(cos(a), sin(a));
		vec2 n = vec2(-t.y, t.x);
		vec2 to = p + t * 0.036 * (1.0 - 0.52 * s);
		float leaf_ = 0.125 * smoothstep(0.02, 0.35, s) * pow(max(1.0 - s, 0.0), 0.72);
		float e = strand(q, p, to);
		if (i % 2 == 0) {
			e = min(e, strand(q, p, p + (n * 0.95 + t * 0.55) * leaf_) + 0.002);
			e = min(e, strand(q, p, p + (-n * 0.95 + t * 0.55) * leaf_) + 0.002);
		}
		if (e < near_) { near_ = e; along = s; }
		vec2 v = d - p;
		gas += exp(-dot(v, v) * 60.0) * 0.045;
		if (i % 5 == 3) { stars += vec3(0.80, 0.90, 1.0) * spark(d - p, 0.008 + 0.005 * float((i / 5) % 3)) * 0.40; }
		p = to;
	}
	float torn = mists(d * 9.0 + w * 3.0);
	float k = exp(-max(near_, 0.0) * 42.0) * (0.30 + 1.05 * smoothstep(0.30, 0.72, torn));
	vec3 tint = mix(vec3(0.10, 0.62, 0.40), vec3(0.85, 0.42, 0.60), smoothstep(0.35, 0.95, along + (torn - 0.5) * 0.5));
	float veil = gas * smoothstep(0.34, 0.74, mists(d * 3.4 + w * 2.0 + 20.0));
	return tint * k * 0.85 + vec3(0.80, 1.0, 0.85) * k * k * k * 0.40 + mix(vec3(0.05, 0.20, 0.20), vec3(0.26, 0.10, 0.22), smoothstep(-0.2, 0.25, d.y)) * veil * 0.9 + stars;
}

void fragment() {
	vec2 p = (UV - 0.5) * vec2(aspect, 1.0) * 2.0;       // -1..1 from top to bottom
	p.y = -p.y;
	float eye = length(p) / mix(0.35, 0.90, open);
	// The glass bends the edge of the field, and splits colours there.
	vec2 at = aim + p * (1.0 + 0.10 * dot(p, p)) * 0.62;
	vec3 sky = vec3(0.010, 0.016, 0.038);
	float river = 1.0 - smoothstep(0.0, 0.55, abs(at.y - 0.35 * sin(at.x * 0.9) - 0.12));
	float dust = mists(at * 2.6);
	sky += vec3(0.085, 0.090, 0.125) * river * smoothstep(0.32, 0.72, dust) + vec3(0.06, 0.035, 0.055) * river * smoothstep(0.48, 0.75, mists(at * 1.7 + 11.0));
	sky += field(at, 4.0, 0.30, 11u) + field(at, 9.0, 0.42, 23u) * 0.75 + field(at, 21.0, 0.34 + 0.4 * river, 37u) * 0.50 + field(at, 44.0, 0.30 + 0.5 * river, 51u) * 0.26;
	vec2 shake = vec2(mist(vec2(TIME * 0.7, 0.3)), mist(vec2(0.3, TIME * 0.7))) * 0.006;
	vec2 q = at + shake;
	vec2 dm = q - marks[0];
	if (length(dm) < 0.350) { sky = vec3(0.0); }
	sky += moon(dm);
	sky += ringed(q - marks[1]);
	sky += vec3(0.45, 0.66, 1.0) * spark(q - marks[2] - vec2(0.045, 0.020), 0.020) + vec3(1.0, 0.70, 0.30) * spark(q - marks[2] + vec2(0.035, 0.015), 0.027);
	sky += cloud(q - marks[3] + vec2(0.06, -0.10));           // clear of its name
	float pulse = 0.88 + 0.12 * sin(TIME * 1.3);
	sky += vec3(1.0, 0.76, 0.40) * (spark(q - marks[4], 0.030) * pulse + 0.10 * exp(-length(q - marks[4]) * 7.0));
	// Edge of the eyepiece: blue-orange fringe, then black, with a thread of brass.
	float in_ = smoothstep(1.0, 0.955, eye);
	vec3 c = sky * in_ * (1.0 - 0.35 * smoothstep(0.55, 1.0, eye));
	c += vec3(0.020, 0.032, 0.070) * smoothstep(0.93, 0.975, eye) * in_ + vec3(0.12, 0.055, 0.015) * smoothstep(0.970, 0.99, eye) * in_;
	float lip = exp(-pow((eye - 1.035) * 46.0, 2.0));
	float turn = atan(p.y, p.x);
	c += vec3(0.70, 0.48, 0.20) * lip * (0.10 + 0.34 * pow(max(sin(turn - 0.7), 0.0), 3.0) + 0.12 * pow(max(sin(turn + 2.6), 0.0), 6.0));
	COLOR = vec4(c * smoothstep(0.0, 0.5, open), 1.0);
}
