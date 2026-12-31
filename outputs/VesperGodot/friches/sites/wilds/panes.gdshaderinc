// What time has done to each small pane of a glasshouse. UV counts the panes (whole numbers = glazing
// bars). COLOR: r kind, g seed of the panel, b algae, a share of broken panes.
#include "res://friches/noise.gdshaderinc"
uniform vec2 cell = vec2(0.5, 0.7);      // metres

// x: 0 whole, 1 broken, 2 gone; y, z: random; w: algae
vec4 pane_state(vec2 uv, vec4 c) {
	vec2 id = floor(uv) + vec2(floor(c.g * 97.0), floor(c.g * 61.0));
	float a = hash12(id + 0.5);
	float b = hash12(id * 1.7 + 11.3);
	float n = vnoise(id * 0.33 + c.g * 40.0);          // breakage comes in patches
	float risk = c.a * mix(0.35, 1.9, smoothstep(0.3, 0.75, n));
	float state = a < risk * 0.62 ? 2.0 : (a < risk ? 1.0 : 0.0);
	return vec4(state, a, b, clamp(c.b + (b - 0.5) * 0.35, 0.0, 1.0));
}

// 1 where glass is left in the pane; f runs over the pane from -0.5 to 0.5
float pane_left(vec2 f, vec4 s) {
	if (s.x > 1.5) {
		return 0.0;
	}
	if (s.x < 0.5) {
		return 1.0;
	}
	vec2 q = f - vec2(s.z - 0.5, fract(s.z * 7.0) - 0.5) * 0.45;
	float a = atan(q.y, q.x);
	float k = floor(a * 1.75 + s.z * 9.0);
	float u = fract(a * 1.75 + s.z * 9.0);
	float r = mix(0.16, 0.52, hash12(vec2(k, s.y * 91.0)));
	r *= mix(1.0, 0.62, 1.0 - abs(u * 2.0 - 1.0));
	return step(r, length(q));
}

// Distance (metres) to the nearest glazing bar
float bar_gap(vec2 uv) {
	vec2 f = abs(fract(uv + 0.5) - 0.5) * cell;
	return min(f.x, f.y * 1.6);
}
