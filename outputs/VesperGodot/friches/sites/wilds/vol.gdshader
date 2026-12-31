shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// A flight of pigeons, swallows or butterflies. Each one leaves its perch (or the source), wheels around the
// centre with its gang, then comes home. INSTANCE_CUSTOM: r gang and rank, g its own height and circle,
// b its turn to leave, a its coat. Mesh: z forward, COLOR.r metres of wing from the shoulder, g dark
// feathers, b throat.
uniform float since = 100000.0;          // seconds since they were let go
uniform float span = 42.0;               // how long the flight lasts
uniform float leave = 4.0;               // seconds between the first and the last to leave
uniform float perched = 1.0;             // 1: they sit at home when they do not fly, 0: nobody is seen
uniform vec3 source = vec3(0.0);
uniform vec3 center = vec3(0.0);
uniform vec2 ring = vec2(7.0, 24.0);
uniform vec2 high = vec2(4.0, 13.0);
uniform float speed = 8.5;
uniform float beat = 5.5;
uniform float stray = 0.0;               // butterflies never fly straight
uniform float moth = 0.0;                // 1: wings of a butterfly
uniform float size = 1.0;
uniform float night = 0.0;
uniform vec3 coat_a = vec3(0.17, 0.20, 0.25);
uniform vec3 coat_b = vec3(0.50, 0.44, 0.35);
uniform vec3 coat_c = vec3(0.165, 0.088, 0.060);
varying vec3 coat;
varying vec3 part;
varying vec2 wing;

vec3 wheel(float s, vec4 c) {
	float gang = floor(c.r * 3.0);
	float rank = fract(c.r * 3.0);
	float r = mix(ring.x, ring.y, clamp(fract(gang * 0.37 + 0.2) + (c.g - 0.5) * 0.35, 0.0, 1.0));
	float a = s * speed / r + gang * 2.1 + rank * mix(1.0, 6.28, moth);
	r *= 1.0 + 0.16 * sin(s * 0.23 + gang * 2.0);
	float y = mix(high.x, high.y, clamp(fract(gang * 0.41 + 0.3) + (fract(c.g * 7.0) - 0.5) * 0.4, 0.0, 1.0)) + 1.1 * sin(s * 0.47 + gang * 3.0 + rank);
	vec3 p = center + vec3(cos(a) * r, y, sin(a) * r * 0.82);
	return p + stray * vec3(sin(s * 2.3 + c.r * 40.0) + 0.5 * sin(s * 5.1 + c.g * 30.0), 0.6 * sin(s * 3.7 + c.g * 50.0), cos(s * 2.9 + c.r * 60.0));
}

vec3 path(float s, vec4 c, vec3 home) {
	vec3 from = mix(source, home, perched);
	// Butterflies come out as one cloud, that opens while it rises.
	float o = c.r * 40.0 + s * 1.3;
	vec3 cloud = from + moth * clamp(s, 0.0, 7.0) * vec3(cos(o) * (0.25 + 0.40 * c.g), 0.22 + 0.42 * fract(c.g * 7.0), sin(o) * (0.25 + 0.40 * c.g));
	vec3 p = mix(cloud, wheel(s, c), smoothstep(mix(0.0, 2.0, moth), mix(5.5, 8.5, moth), s));
	return mix(p, from, smoothstep(span - 8.0, span, s));
}

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	vec3 home = MODEL_MATRIX[3].xyz;
	float s = since - c.b * leave;
	float up = smoothstep(0.0, 0.25, s) * (1.0 - smoothstep(span - 0.4, span, s));
	float seen = max(perched, up);
	vec3 at = path(s, c, home);
	vec3 way = path(s + 0.06, c, home) - at;
	vec3 next = path(s + 0.30, c, home) - path(s + 0.24, c, home);
	vec3 rest = normalize(MODEL_MATRIX[2].xyz);
	// Sitting, it looks around by small jerks.
	float turn = (fract(sin(floor(TIME * 0.7 + c.r * 50.0) * 12.9 + c.g * 78.2) * 43758.5) - 0.5) * 1.1;
	rest = rest * cos(turn) + cross(vec3(0.0, 1.0, 0.0), rest) * sin(turn);
	vec3 f = normalize(mix(rest, normalize(way + vec3(0.0001)), up));
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), f));
	vec3 top = cross(f, side);
	// It leans into the curve.
	float bank = clamp(dot(normalize(next + vec3(0.0001)) - f, side) * 2.6, -0.9, 0.9) * up;
	vec3 s2 = side * cos(bank) - top * sin(bank);
	top = top * cos(bank) + side * sin(bank);
	float glide = smoothstep(0.35, 0.85, sin(s * 0.9 + c.r * 30.0)) * (1.0 - moth) * smoothstep(4.0, 7.0, s);
	float flap = mix(1.0, 1.25, moth) * mix(1.0, 0.10, glide) * sin(s * beat * 6.2832 * (0.9 + 0.2 * c.g) + c.r * 40.0) + mix(0.12, 0.25, moth);
	vec3 v = VERTEX;
	vec3 n = NORMAL;
	float w = COLOR.r;
	if (w > 0.0001) {
		float d = sign(v.x);
		float root = abs(v.x) - w;
		vec3 open = vec3(d * (root + w * cos(flap)), v.y + w * sin(flap), v.z);
		vec3 shut = mix(vec3(d * (root + 0.010), v.y + 0.012 - 0.03 * w, v.z * 0.55 - w * 0.62), vec3(d * (root + 0.12 * w), v.y + w * 0.98, v.z), moth);
		v = mix(shut, open, up);
		n = normalize(mix(vec3(d, 0.4, 0.0), vec3(-d * sin(flap), cos(flap), 0.0), up));
	}
	// Butterflies part before the face of the one who looks at them.
	vec3 gap = at - CAMERA_POSITION_WORLD;
	float away = length(gap);
	at += gap / max(away, 0.01) * moth * up * 1.7 * (1.0 - smoothstep(0.0, 3.4, away));
	float big = size * mix(1.0, mix(0.5, 1.0, smoothstep(0.8, 4.5, away)), moth * up);
	vec3 p = at + (s2 * v.x + top * v.y + f * v.z) * seen * big;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
	NORMAL = normalize(transpose(mat3(MODEL_MATRIX)) * (s2 * n.x + top * n.y + f * n.z));
	coat = (c.a < 0.4 ? coat_a : (c.a < 0.75 ? coat_b : coat_c)) * (0.8 + 0.4 * fract(c.g * 13.0));
	part = COLOR.rgb;
	wing = UV;
}

void fragment() {
	vec3 col = mix(coat, coat * 0.22, part.g);
	col = mix(col, mix(vec3(0.06, 0.20, 0.13), vec3(0.20, 0.07, 0.20), 0.5 + 0.5 * NORMAL.x), part.b * 0.75);
	if (moth > 0.5) {
		// Dark rim, a row of pale beads in it, veins, an eye on the lower wing.
		float rim = smoothstep(0.70, 0.80, wing.y);
		float bead = smoothstep(0.34, 0.20, abs(fract(wing.x * 6.0) - 0.5)) * smoothstep(0.05, 0.02, abs(wing.y - 0.88));
		float vein = smoothstep(0.42, 0.49, abs(fract(wing.x * 5.0) - 0.5)) * 0.7;
		float eye = smoothstep(0.16, 0.12, distance(vec2(wing.x * 1.3, wing.y), vec2(0.62, 0.50)));
		col = mix(coat, vec3(0.018, 0.013, 0.012), max(rim, vein));
		col = mix(col, vec3(0.03, 0.02, 0.03), eye);
		col = mix(col, vec3(0.62, 0.56, 0.42), bead);
	}
	ALBEDO = col;
	ROUGHNESS = 0.75;
	SPECULAR = 0.25;
	BACKLIGHT = col * mix(0.25, 0.8, moth) * step(0.001, part.r);
	EMISSION = col * moth * night * 0.55;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
