shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Candle flames. The instance stands on the wick; INSTANCE_CUSTOM: r phase, g size (metres), b its turn to
// be lit (0..1).
uniform float lit = 0.0;
varying float glow;
varying float phase;

void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	phase = INSTANCE_CUSTOM.r * 40.0;
	float start = INSTANCE_CUSTOM.b * 0.96;
	float age = smoothstep(start, start + 0.04, lit);
	glow = age * (0.90 + 0.07 * sin(TIME * 7.0 + phase) + 0.05 * sin(TIME * 17.0 + phase * 3.0));
	float size = max(INSTANCE_CUSTOM.g * 5.0, distance(CAMERA_POSITION_WORLD, foot) * 0.010) * step(0.004, age);
	vec3 right = INV_VIEW_MATRIX[0].xyz;
	vec3 up = normalize(mix(vec3(0.0, 1.0, 0.0), INV_VIEW_MATRIX[1].xyz, 0.35));
	vec3 heart = foot + vec3(0.0, INSTANCE_CUSTOM.g * 0.45, 0.0);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(heart + (right * VERTEX.x + up * VERTEX.y) * size, 1.0);
}

void fragment() {
	// The flame fills the middle fifth, its halo the rest.
	vec2 p = (UV - 0.5) * vec2(1.0, -1.0) * 5.0;
	float up = clamp(p.y + 0.5, 0.0, 1.0);
	p.x += sin(TIME * 5.0 + phase + p.y * 3.0) * 0.05 * up;
	float wide = 0.20 * sqrt(max(up, 0.0)) * pow(max(1.0 - up, 0.0), 0.62) * 2.1;
	float body = smoothstep(wide, wide * 0.45, abs(p.x)) * step(-0.5, p.y) * step(p.y, 0.5);
	vec3 hue = mix(vec3(1.0, 0.42, 0.08), vec3(1.0, 0.86, 0.52), smoothstep(wide, 0.0, abs(p.x) * 1.4));
	hue = mix(vec3(0.10, 0.18, 0.75), hue, smoothstep(0.02, 0.28, up));
	float halo = pow(max(1.0 - length(UV - 0.5) * 2.0, 0.0), 2.6);
	ALBEDO = (hue * body * 3.2 + vec3(1.0, 0.52, 0.17) * halo * 0.20) * glow;
}
