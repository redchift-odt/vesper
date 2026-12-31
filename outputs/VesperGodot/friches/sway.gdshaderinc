// How trees and bushes give way to the wind: one motion for the leaves, the limbs and the shadow, so that
// the crown stays on its boughs. Needs noise.gdshaderinc. `wind` goes from 0.1 (still) to 1 (storm).
global uniform float wind;

float sway_force() {
	return mix(0.25, 2.4, wind);        // 0.35, a light breeze, leaves things as they were drawn
}

float sway_gust(vec2 p, float t) {
	return 0.25 + 0.75 * smoothstep(0.3, 0.8, vnoise(p * 0.06 - vec2(0.86, 0.51) * t * 0.5));
}

// A stem that hangs free: the wave starts at the bough and grows as it runs down. down: 0 at the bough, 1 at the end.
vec3 sway_stem(vec3 p, float chance, float own, float gust, float t, float down) {
	float phase = chance * TAU + own * 6.0 + dot(p.xz, vec2(0.35, 0.22));
	float along = gust * 0.75 + 0.55 * sin(t * 1.45 + phase - down * 2.4);
	float across = 0.5 * sin(t * 2.2 + phase * 1.7 - down * 4.0);
	return (vec3(0.86, 0.0, 0.51) * along + vec3(-0.51, 0.0, 0.86) * across) * down * down * sway_force();
}

// Metres the point moves. bend: sway of the top; carry: 0 at the foot, 1 at the tips.
vec3 sway(vec3 origin, float own, float gust, float t, float bend, float carry) {
	float push = gust * 0.8 + 0.2 * sin(t * 1.1 + origin.x * 0.7);
	// In a storm the crowns lean and stay leaning, instead of only swinging wider.
	float force = sway_force();
	push = mix(push, 0.55 + push * 0.45, clamp((wind - 0.35) * 1.2, 0.0, 1.0));
	vec3 move = vec3(0.86, 0.0, 0.51) * push * bend * carry;
	move += vec3(-0.51, 0.0, 0.86) * sin(t * 0.9 + origin.z + own * 6.0) * bend * 0.25 * carry;
	return move * force;
}
