shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
// Embers climbing from a hearth, or the burst of a hammer blow (burst = 1, moved on by `age`).
// INSTANCE_CUSTOM: r = place in the cycle, g and b = random.
uniform float burst = 0.0;
uniform float age = 1.0;
varying float life;

void vertex() {
	vec3 chance = INSTANCE_CUSTOM.rgb;
	float turn = chance.g * TAU;
	vec3 out_ = vec3(sin(turn), 0.0, cos(turn));
	vec3 start = out_ * sqrt(chance.b) * mix(0.25, 0.03, burst);
	vec3 p;
	vec3 d;
	if (burst > 0.5) {
		life = age;
		float t = age * 0.7;
		vec3 v = (out_ * mix(0.35, 1.0, fract(chance.r * 7.3)) + vec3(0.0, mix(0.25, 1.1, chance.r), 0.0)) * mix(1.3, 3.2, chance.b);
		p = start + v * t + vec3(0.0, -3.5, 0.0) * t * t;
		d = v + vec3(0.0, -7.0, 0.0) * t;
	} else {
		float cycle = TIME / mix(1.3, 2.1, chance.g) + chance.r;
		life = fract(cycle);
		float t = life * 1.7;
		float wave = floor(cycle) * 2.4 + chance.b * 9.0;
		vec3 sway = vec3(sin(t * 3.1 + wave), 0.0, cos(t * 2.3 + wave * 1.7));
		vec3 pull = vec3(cos(t * 3.1 + wave) * 3.1, 0.0, -sin(t * 2.3 + wave * 1.7) * 2.3);
		float rise = mix(0.6, 1.3, chance.b);
		p = start + vec3(0.0, rise * t + 0.15 * t * t, 0.0) + sway * 0.16 * t;
		d = vec3(0.0, rise + 0.3 * t, 0.0) + pull * 0.16 * t;
	}
	d = normalize(d + vec3(0.0, 0.0001, 0.0));
	vec3 at = MODEL_MATRIX[3].xyz + p;
	vec3 side = normalize(cross(d, CAMERA_POSITION_WORLD - at) + vec3(0.00001, 0.0, 0.0));
	float s = mix(0.6, 1.1, chance.g) * step(life, 0.999);
	at += side * VERTEX.x * 0.0085 * s + d * VERTEX.y * mix(0.030, 0.075, burst) * s;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.0);
}

void fragment() {
	vec3 hot = mix(vec3(4.5, 3.0, 1.2), vec3(3.5, 1.2, 0.2), min(life * 2.0, 1.0));
	ALBEDO = mix(hot, vec3(0.8, 0.1, 0.0), max(life * 2.0 - 1.0, 0.0));
	ALPHA = 1.0 - smoothstep(0.5, 1.0, life);
}
