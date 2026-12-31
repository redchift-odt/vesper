shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx, shadows_disabled;
// Falling water. UV.x metres across, UV.y seconds of fall (so that the threads stretch as they speed up).
// COLOR: r density from the edge to the heart, g share of the fall, b seed of the sheet, a strength.
uniform float front = 2.0;                // how far down the water has come, 0..1
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;

void vertex() {
	float t = COLOR.g;
	VERTEX += vec3(sin(TIME * 2.7 + UV.y * 5.0 + COLOR.b * 9.0), 0.0, sin(TIME * 3.4 + UV.y * 4.0 + COLOR.b * 5.0)) * 0.05 * t;
}

void fragment() {
	float run = UV.y * 0.55 - TIME * 0.55;
	// The sheet wavers: a thread never falls straight.
	float x = UV.x + (texture(weather, vec2(UV.x * 0.20 + COLOR.b, run * 0.55)).b - 0.5) * mix(0.15, 1.1, COLOR.g);
	float a = texture(weather, vec2(x * 0.75 + COLOR.b * 0.37, run * 0.9)).r;
	float b = texture(weather, vec2(x * 1.9 + COLOR.b, run * 1.5 + 0.3)).b;
	float drops = texture(weather, vec2(x * 6.0, run * 5.0)).a;
	float threads = a * 0.50 + b * 0.42 + (drops - 0.5) * mix(0.05, 0.42, COLOR.g) + 0.04;
	// Whole at the lip, torn into drops lower down.
	float cut = mix(0.22, 0.50, smoothstep(0.0, 0.7, COLOR.g));
	float body = smoothstep(cut, cut + mix(0.34, 0.20, COLOR.g), threads) * smoothstep(0.0, 0.7, COLOR.r);
	ALBEDO = mix(vec3(0.20, 0.27, 0.26), vec3(0.58, 0.64, 0.64), smoothstep(0.40, 0.85, threads + COLOR.g * 0.1));
	ALPHA = clamp(body * COLOR.a * mix(0.58, 0.40, COLOR.g), 0.0, 0.75) * smoothstep(front, front - 0.08, COLOR.g);
	ROUGHNESS = 0.25;
	SPECULAR = 0.5;
	BACKLIGHT = vec3(0.18, 0.21, 0.21);
}
