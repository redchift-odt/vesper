shader_type spatial;
// Muzzle flash, different at every shot. `form`: 0 torn tongues of burning gas, 1 a taut star of
// silk, 2 a long ray and its ring, 3 a ball of furnace fire, 4 a snow crystal.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform vec4 tint : source_color = vec4(1.0, 0.7, 0.35, 1.0);
uniform float seed = 0.0;
uniform float age = 0.0;
uniform int form = 0;

float hash(float n) { return fract(sin(n * 127.1 + 3.7) * 43758.5453); }
float noise(float x) { float i = floor(x); float f = fract(x); return mix(hash(i), hash(i + 1.0), f * f * (3.0 - 2.0 * f)); }
// Whole numbers in, whole arithmetic: the corners of two neighbouring cells agree exactly.
float hash2(vec2 p) {
	uvec2 q = uvec2(ivec2(p) + 32768) * uvec2(1597334677u, 3812015801u);
	return float((q.x ^ q.y) * 1597334677u) / 4294967295.0;
}
float cloud(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash2(i), hash2(i + vec2(1, 0)), f.x), mix(hash2(i + vec2(0, 1)), hash2(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(normalize(INV_VIEW_MATRIX[0].xyz) * length(MODEL_MATRIX[0].xyz), 0.0),
		vec4(normalize(INV_VIEW_MATRIX[1].xyz) * length(MODEL_MATRIX[1].xyz), 0.0),
		vec4(normalize(INV_VIEW_MATRIX[2].xyz), 0.0), MODEL_MATRIX[3]);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float d = length(p);
	float a = atan(p.y, p.x);
	float edge = smoothstep(1.0, 0.7, d);
	float core = exp(-d * d * 26.0) * 2.2;
	float body = 0.0;
	float white = 0.0;
	if (form == 1) {
		// Four thin threads, one of them longer.
		float turn = hash(seed) * PI;
		for (int i = 0; i < 4; i++) {
			float dir = turn + float(i) * PI * 0.5 + (hash(seed + float(i)) - 0.5) * 0.5;
			vec2 u = vec2(cos(dir), sin(dir));
			float along = dot(p, u);
			float off = abs(dot(p, vec2(-u.y, u.x)));
			float len = mix(0.45, 0.98, hash(seed + float(i) * 2.7));
			body += smoothstep(0.020 * (1.0 - along / len) + 0.002, 0.0, off) * step(0.0, along) * smoothstep(len, 0.0, along) * 1.3;
		}
		core = exp(-d * d * 60.0) * 1.7;
		body += exp(-d * d * 10.0) * 0.22;
		white = core;
	} else if (form == 2) {
		// Ray through the bell: a cross of light and a ring that opens.
		float dir = (hash(seed) - 0.5) * 0.35;
		vec2 u = vec2(cos(dir), sin(dir));
		vec2 q = abs(vec2(dot(p, u), dot(p, vec2(-u.y, u.x))));
		body = exp(-q.y * q.y * 900.0) * smoothstep(1.0, 0.0, q.x) + exp(-q.x * q.x * 1600.0) * smoothstep(0.6, 0.0, q.y) * 0.8;
		float ring = 0.22 + 0.55 * age;
		body += smoothstep(0.045, 0.0, abs(d - ring)) * 0.55 * (1.0 - age);
		body += exp(-d * d * 9.0) * 0.35;
		white = core + body * 0.3;
	} else if (form == 3) {
		// Rolling fire: billows folded on themselves, eaten from the edge.
		vec2 o = vec2(hash(seed), hash(seed + 2.0)) * 9.0;
		mat2 turn = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));
		vec2 q = p * 2.2 + o;
		vec2 fold = vec2(cloud(q * 1.3), cloud(turn * q * 1.3 + 4.7)) - 0.5;
		q += fold * 1.5 + normalize(p + 1e-4) * age * 0.6;
		float n = cloud(q * 1.7) * 0.50 + cloud(turn * q * 3.3 + 1.9) * 0.28 + cloud(turn * turn * q * 6.1 + 7.3) * 0.15 + cloud(q.yx * 11.7) * 0.07;
		float ball = smoothstep(0.62, 0.0, d * (0.85 + 0.25 * age) + (0.62 - n) * 1.15);
		body = ball * (0.55 + 1.1 * smoothstep(0.35, 0.75, n));
		core = exp(-d * d * 14.0) * 1.3;
		white = smoothstep(0.75, 1.7, body * 0.7 + core * 0.8);
	} else if (form == 4) {
		// Six branches with their barbs.
		float turn = hash(seed) * 1.05;
		float s = PI / 3.0;
		float b = mod(a + turn + s * 0.5, s) - s * 0.5;
		vec2 q = vec2(cos(b), abs(sin(b))) * d;
		float len = 0.55 + 0.35 * hash(floor((a + turn + s * 0.5) / s) + seed);
		body = smoothstep(0.020, 0.0, q.y) * smoothstep(len, len * 0.3, q.x);
		for (int i = 1; i < 4; i++) {
			vec2 r = q - vec2(float(i) * 0.15, 0.0);
			float along = dot(r, vec2(0.5, 0.866));
			body += smoothstep(0.015, 0.0, abs(dot(r, vec2(-0.866, 0.5)))) * step(0.0, along) * smoothstep(0.20 - float(i) * 0.035, 0.0, along) * 0.9;
		}
		body += exp(-d * d * 8.0) * 0.30;
		core = exp(-d * d * 40.0) * 1.8;
		white = core + body * 0.35;
	} else {
		for (int i = 0; i < 5; i++) {
			float dir = (hash(seed + float(i) * 7.3) * 2.0 - 1.0) * PI;
			float len = mix(0.35, 0.95, hash(seed + float(i) * 3.1));
			float off = abs(atan(sin(a - dir), cos(a - dir)));
			float ragged = 0.75 + 0.5 * noise(d * 9.0 + seed + float(i) * 5.0);
			body += smoothstep(0.42 * ragged * (1.0 - d / len), 0.0, off) * smoothstep(len, len * 0.15, d) * 0.8;
		}
		body += exp(-d * d * 7.0) * 0.28;
		white = core * 0.8 + body * 0.35;
	}
	float v = (core + body) * edge * (1.0 - age * 0.75);
	vec3 pale = form == 3 ? vec3(1.0, 0.86, 0.55) : (form == 4 || form == 1 ? vec3(0.96, 0.97, 1.0) : vec3(1.0, 0.93, 0.8));
	ALBEDO = mix(tint.rgb, pale, clamp(white, 0.0, 1.0)) * v * 2.2;
	ALPHA = clamp(v, 0.0, 1.0);
}
