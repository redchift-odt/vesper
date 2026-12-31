shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Fireflies: each one wanders around its home and glows by breaths. INSTANCE_CUSTOM: r phase, g how far it
// wanders (metres), b its turn to light up (0..1), a size.
uniform float lit = 0.0;                 // how many are awake, 0..1
uniform float least = 0.0032;            // thinnest they get, for one metre of distance
uniform float pull = 0.0;                // metres they come out of the leaves, towards the eye
varying float glow;

void vertex() {
	vec3 home = MODEL_MATRIX[3].xyz;
	float a = INSTANCE_CUSTOM.r * 6.2832;
	float far = INSTANCE_CUSTOM.g;
	float t = TIME * mix(0.55, 0.28, clamp(far, 0.0, 1.0)) + a * 7.0;
	home += far * vec3(sin(t) + 0.5 * sin(t * 2.3 + a), 0.55 * sin(t * 1.4 + a * 3.0) + 0.2 * sin(t * 3.7), cos(t * 0.87 + a) + 0.5 * sin(t * 1.9));
	float awake = smoothstep(INSTANCE_CUSTOM.b * 0.94, INSTANCE_CUSTOM.b * 0.94 + 0.06, lit);
	float breath = pow(max(0.5 + 0.5 * sin(TIME * mix(1.1, 2.0, INSTANCE_CUSTOM.r) + a * 11.0), 0.0), 2.0);
	glow = awake * mix(mix(0.75, 1.0, breath), breath, clamp(far * 2.5, 0.0, 1.0));
	vec3 eye = CAMERA_POSITION_WORLD;
	// Never thinner than two pixels: they are seen from the far side of the valley.
	float away = distance(eye, home);
	home += (eye - home) / max(away, 0.01) * min(pull, away * 0.08);
	float size = max(INSTANCE_CUSTOM.a, away * least) * step(0.004, glow);
	vec3 right = INV_VIEW_MATRIX[0].xyz;
	vec3 up = INV_VIEW_MATRIX[1].xyz;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(home + (right * VERTEX.x + up * VERTEX.y) * size, 1.0);
}

void fragment() {
	float d = length(UV - 0.5) * 2.0;
	float halo = pow(max(1.0 - d, 0.0), 2.4);
	float heart = smoothstep(0.24, 0.08, d);
	ALBEDO = (vec3(0.95, 0.86, 0.26) * halo * 0.85 + vec3(1.0, 1.0, 0.72) * heart * 3.0) * glow;
}
