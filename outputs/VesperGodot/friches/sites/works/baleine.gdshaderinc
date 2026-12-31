// The way of the whale of La Grève, shared by her skin and her foam. The same lines are in baleine.gd.
// s: metres along her course (0: she is fully up); u: along her body, 0 the head, 1 the end of the tail.
const float LONG = 36.0;
const float GIRTH = 2.9;
const float TURN_AT = 20.0;              // she follows the coast, then turns towards the open sea
const float TURN_R = 30.0;
const float TURN_A = 1.22;

float course(float s, float u) {
	float up = smoothstep(-34.0, -4.0, s) * (1.0 - smoothstep(46.0, 78.0, s));
	float b = (s - 53.0) / 10.0;
	return mix(-12.0, -0.40, up) + 0.22 * sin(s * 0.23) * up + 9.0 * smoothstep(0.70, 1.0, u) * exp(-b * b);
}

float girth(float u) {
	float h = clamp((0.30 - u) / 0.30, 0.0, 1.0);
	return GIRTH * pow(max(1.0 - h * h * h, 0.0), 0.62) * mix(1.0, 0.115, smoothstep(0.36, 0.93, u));
}

// Seen from above: place (xy) and heading (zw).
vec4 plan(float s) {
	float a = clamp((s - TURN_AT) / TURN_R, 0.0, TURN_A);
	vec2 d = vec2(cos(a), sin(a));
	vec2 p = vec2(min(s, TURN_AT), 0.0) + TURN_R * vec2(d.y, 1.0 - d.x) + d * max(s - TURN_AT - TURN_R * TURN_A, 0.0);
	return vec4(p, d);
}

// The other way: metres along her course and to its side.
vec2 unplan(vec2 p) {
	if (p.x < TURN_AT) {
		return p;
	}
	vec2 q = vec2(p.x - TURN_AT, TURN_R - p.y);
	float a = atan(q.x, q.y);
	if (a >= 0.0 && a < TURN_A) {
		return vec2(TURN_AT + TURN_R * a, TURN_R - length(q));
	}
	vec2 d = vec2(cos(TURN_A), sin(TURN_A));
	vec2 v = p - vec2(TURN_AT, 0.0) - TURN_R * vec2(d.y, 1.0 - d.x);
	return vec2(TURN_AT + TURN_R * TURN_A + dot(v, d), dot(v, vec2(-d.y, d.x)));
}
