// Where a sky lantern is now. INSTANCE_CUSTOM: r = its turn in the evening, g = chance, b = size.
// It waits a moment in the hands that hold it, lets go, climbs, and the wind takes it over the roofs.
global uniform float wind;
uniform float power = 0.0;
const float CLIMB = 92.0;               // metres
const float LIFE = 118.0;               // seconds

vec4 rise(vec3 o, vec4 custom) {
	float life = fract(TIME / LIFE + custom.r);
	float up = smoothstep(0.02, 0.10, life) * (0.35 + 0.65 * life);
	float free = max(life - 0.03, 0.0);
	vec3 p = o + vec3(0.0, CLIMB * free * up, 0.0);
	float a = custom.g * 6.283;
	p.xz += vec2(0.86, 0.51) * free * free * mix(26.0, 95.0, wind);
	p.xz += vec2(sin(TIME * 0.21 + a), cos(TIME * 0.17 + a * 2.0)) * (0.3 + 7.0 * free) * min(free * 9.0, 1.0);
	p.y += 0.25 * sin(TIME * 0.6 + a * 3.0) * min(free * 9.0, 1.0);
	return vec4(p, smoothstep(0.0, 0.02, life) * (1.0 - smoothstep(0.80, 1.0, life)));
}
