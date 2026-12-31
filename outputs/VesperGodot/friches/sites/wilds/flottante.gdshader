shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Paper lanterns put on the water. Each one leaves `source`, drifts to its own place (the instance) and
// stays there, turning a little. INSTANCE_CUSTOM: r phase, g size, b its turn to leave, a its paper.
// Mesh: COLOR.r paper (1) or wood (0), COLOR.g height of the paper, 0..1.
uniform vec3 source = vec3(0.0);
uniform float since = 0.0;
uniform float leave = 9.0;
uniform float night = 0.0;
varying float hue;
varying float beat;

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	float s = since - c.b * leave;
	vec3 home = MODEL_MATRIX[3].xyz;
	float k = 1.0 - exp(-max(s, 0.0) * mix(0.030, 0.055, c.r));
	vec3 way = home - source;
	vec3 side = normalize(vec3(-way.z, 0.0, way.x) + vec3(0.001));
	vec3 at = source + way * k + side * (sin(k * 5.0 + c.r * 6.3) * 1.6 * k * (1.0 - k) * 2.0 + 0.35 * k * sin(TIME * 0.11 + c.r * 40.0));
	at.y = home.y + (0.55 * (1.0 - smoothstep(0.0, 1.6, s))) + 0.018 * sin(TIME * 1.3 + c.r * 50.0);
	float turn = c.r * 6.3 + TIME * 0.05 * (c.g - 0.5) + s * 0.02;
	float lean = 0.05 * sin(TIME * 1.1 + c.r * 30.0);
	vec3 v = VERTEX * mix(0.85, 1.25, c.g) * smoothstep(0.0, 0.5, s);
	v.xz = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * v.xz;
	v.x += v.y * lean;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(at + v, 1.0)).xyz;
	NORMAL.xz = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * NORMAL.xz;
	hue = c.a;
	beat = 0.92 + 0.08 * sin(TIME * 6.0 + c.r * 60.0) * sin(TIME * 2.3 + c.r * 20.0);
}

void fragment() {
	vec3 paper = hue < 0.55 ? vec3(0.62, 0.34, 0.12) : (hue < 0.8 ? vec3(0.60, 0.16, 0.08) : vec3(0.55, 0.45, 0.24));
	float rib = smoothstep(0.03, 0.09, abs(fract(COLOR.g * 5.0) - 0.5));
	vec3 col = mix(vec3(0.075, 0.045, 0.024), paper * mix(0.45, 1.0, rib), COLOR.r);
	ALBEDO = col * 0.75;
	ROUGHNESS = 0.85;
	SPECULAR = 0.2;
	// The flame sits at the bottom: the paper is brighter there.
	float heart = exp(-COLOR.g * 1.9) * COLOR.r * mix(0.45, 1.0, rib);
	EMISSION = paper * vec3(1.0, 0.72, 0.42) * heart * beat * mix(1.1, 4.6, night);
}
