shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Threads of wind. ring = 0: brush strokes climbing in a column; ring = 1: strands turning in a ring.
uniform vec3 tint : source_color = vec3(1.0, 0.95, 0.82);
uniform float power = 1.0;
uniform float ring = 0.0;
uniform float day = 1.0;               // less needed at night

float sq(float x) {
	return x * x;
}

void vertex() {
	if (ring < 0.5) {                      // from afar a thread stays wide enough to be seen
		float away = distance(INV_VIEW_MATRIX[3].xyz, (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz);
		VERTEX.y += (UV.x - 0.5) * min(away, 500.0) * 0.0075;
	}
}

float hash(float n) {
	return fract(sin(n * 91.345) * 47453.5453);
}

float wave(float x) {
	float i = floor(x);
	float f = fract(x);
	return mix(hash(i), hash(i + 1.0), f * f * (3.0 - 2.0 * f));
}

void fragment() {
	float a;
	float far = length(VERTEX);
	if (ring > 0.5) {
		vec2 p = UV * 2.0 - 1.0;           // the quad carries a ring between 0.62 and 1
		float r = length(p);
		float ang = atan(p.y, p.x) / TAU;
		a = 0.0;
		for (int i = 0; i < 6; i++) {
			float n = float(i);
			float base = 0.80 + 0.030 * (n - 2.5) + 0.028 * sin(ang * TAU * (2.0 + mod(n, 3.0)) + TIME * (1.3 + 0.25 * n) + n * 2.0);
			float thin = exp(-sq((r - base) / 0.011));
			float run = fract(ang * (1.0 + mod(n, 2.0)) - TIME * (0.30 + 0.06 * n) + hash(n));
			a += thin * smoothstep(0.0, 0.75, run) * (1.0 - smoothstep(0.93, 1.0, run));
		}
		a += exp(-sq((r - 0.80) / 0.075)) * 0.20;
		a *= smoothstep(1.0, 0.94, r);
	} else {
		float d = UV.y - (fract(TIME * (0.16 + 0.12 * COLOR.g) + COLOR.r) * 2.0 - 0.3);   // the stroke runs along its path
		float across = 1.0 - abs(UV.x * 2.0 - 1.0);
		a = across * across * smoothstep(-0.62, -0.05, d) * (1.0 - smoothstep(-0.05, 0.02, d));
		a *= smoothstep(0.0, 0.20, UV.y) * (1.0 - smoothstep(0.65, 1.0, UV.y));
		a *= 0.80 * smoothstep(1.5, 14.0, far) * (0.45 + 0.55 * smoothstep(20.0, 90.0, far));
	}
	ALBEDO = tint * clamp(a, 0.0, 1.0) * power * mix(ring > 0.5 ? 0.35 : 0.10, 1.0, day) * exp(-far / 900.0);
}
