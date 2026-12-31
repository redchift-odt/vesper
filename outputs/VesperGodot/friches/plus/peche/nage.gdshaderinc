// Shared by every part of a fish: how it bends, some noise, the light of the day around it.
uniform float swim = 0.0;      // width of the beat
uniform float beat = 0.0;      // its moment, moved by the game
uniform float bow = 0.0;       // bent sideways
uniform float sag = 0.0;       // hanging by its middle
uniform float lean = 0.0;      // 1: long body, several waves
uniform float wing = 0.0;      // 1: a ray, it flies
uniform float flutter = 0.0;   // edges of the fins
uniform float gleam = 1.0;     // strength of the lights it carries
uniform float dry = 0.0;
global uniform float night;
varying vec3 obj;

vec3 bend(vec3 p, float edge) {
	float s = clamp(p.z + 0.5, 0.0, 1.0);
	float x = (0.018 + 0.085 * s * s) * swim * sin(p.z * mix(5.5, 13.0, lean) - beat);
	x += lean * swim * 0.030 * sin(p.z * 9.0 - beat * 0.7);
	float t = p.z + 0.06;
	vec3 q = p;
	q.x += x * (1.0 - wing) + bow * t * t;
	q.y -= sag * t * t;
	float w = abs(p.x) / 0.5;
	q.y += wing * pow(w, 1.7) * (0.20 * swim * sin(beat - p.z * 5.0 - w * 1.5) - 0.12 * sag);
	q.x += edge * flutter * 0.020 * sin(beat * 1.7 + p.z * 40.0 + p.y * 22.0);
	return q;
}

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float cloud(vec2 p) {
	return noise(p) * 0.52 + noise(p * 2.13 + 7.7) * 0.28 + noise(p * 4.41 + 3.1) * 0.20;
}

// The coat of the hunter and the ground send some light back: never a black cut-out.
float fill() {
	return mix(0.13, 0.016, night);
}
