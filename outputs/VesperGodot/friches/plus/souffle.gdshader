shader_type spatial;
render_mode cull_disabled, specular_disabled;
// Leaves carried by a column of rising air (ring = 0) or turning in a ring of wind (ring = 1).
// Everything is computed here: INSTANCE_CUSTOM = start height, angle, distance to the axis, pace.
uniform sampler2D leaf : source_color, filter_linear_mipmap;
uniform vec3 tint : source_color = vec3(0.55, 0.62, 0.25);
uniform float tall = 62.0;
uniform float wide = 8.0;
uniform float ring = 0.0;
uniform float power = 1.0;             // 1 as usual, 0 gone; above 1 a ring flies apart
varying float mixed;

mat3 turn(vec3 a) {
	vec3 s = sin(a);
	vec3 c = cos(a);
	return mat3(vec3(c.y * c.z, c.y * s.z, -s.y), vec3(s.x * s.y * c.z - c.x * s.z, s.x * s.y * s.z + c.x * c.z, s.x * c.y),
		vec3(c.x * s.y * c.z + s.x * s.z, c.x * s.y * s.z - s.x * c.z, c.x * c.y));
}

void vertex() {
	vec4 s = INSTANCE_CUSTOM;
	float far = distance(INV_VIEW_MATRIX[3].xyz, MODEL_MATRIX[3].xyz);
	vec3 at;
	float size;
	if (ring > 0.5) {
		float a = s.y * TAU + TIME * (1.1 + 0.5 * s.w);
		float burst = max(power - 1.0, 0.0);
		float r = wide * (0.90 + 0.20 * s.z + 0.05 * sin(TIME * 2.0 + s.x * 20.0) + burst * (1.2 + s.w));
		at = vec3(cos(a) * r, sin(a) * r, (s.x - 0.5) * (0.9 + burst * 9.0));
		size = min(power, 1.0) * (1.0 - smoothstep(0.35, 1.0, burst)) * (1.5 + far * 0.012);
	} else {
		float h = fract(s.x + TIME * (0.055 + 0.045 * s.w));
		float a = s.y * TAU + h * TAU * (2.0 + s.w) + TIME * 0.4;
		float r = wide * (0.20 + 0.75 * pow(h, 0.55)) * (0.55 + 0.6 * s.z);
		at = vec3(cos(a) * r, h * tall, sin(a) * r);
		size = power * smoothstep(0.0, 0.05, h) * (1.0 - smoothstep(0.88, 1.0, h)) * (1.0 + far * 0.011);
	}
	vec3 spin = vec3(TIME * (1.4 + 2.0 * s.w) + s.x * 40.0, TIME * (1.0 + 1.7 * s.z) + s.y * 30.0, s.z * 20.0 + TIME);
	mat3 m = turn(spin);
	VERTEX = at + m * (VERTEX * size);
	NORMAL = m * NORMAL;
	mixed = fract(s.x * 7.0 + s.z * 3.0);
}

void fragment() {
	vec4 c = texture(leaf, UV);
	if (c.a < 0.5) {
		discard;
	}
	ALBEDO = mix(c.rgb, tint, 0.62) * mix(0.75, 1.25, mixed);
	BACKLIGHT = tint * 0.6;
	ROUGHNESS = 0.8;
}
