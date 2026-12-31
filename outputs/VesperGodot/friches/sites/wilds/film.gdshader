shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx;
// Greenhouse film after years of sun: milky, wrinkled, torn in long strips along the hoops, green where it
// met the water, and full of light from behind. UV in metres (x along the row, y around the hoop);
// COLOR: r tear, g seed of the bay, b algae, a how freely it moves. Cut out, never blended.
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform float wind = 1.0;
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float gust = 0.55 + 0.45 * sin(TIME * 0.41 + wp.x * 0.06 + wp.z * 0.04);
	float wave = sin(TIME * 2.6 + UV.x * 2.4 + UV.y * 1.3 + COLOR.g * 6.3) + 0.45 * sin(TIME * 6.3 - UV.y * 4.1 + wp.x * 2.0);
	VERTEX += NORMAL * wave * gust * wind * (0.012 + 0.16 * COLOR.a * COLOR.a);
}

void fragment() {
	float seed = COLOR.g * 7.0;
	// Tears run around the hoop: long, narrow, frayed.
	vec4 lon = texture(weather, vec2(UV.x * 0.34 + seed, UV.y * 0.055 + seed * 0.37));
	vec4 fine = texture(weather, vec2(UV.x * 1.30 + seed, UV.y * 0.36));
	vec4 crease = texture(weather, vec2(UV.x * 0.80 - UV.y * 0.22, UV.y * 0.62 + UV.x * 0.15) + seed);
	float hold = lon.g * 0.68 + fine.r * 0.26 + 0.06 * crease.b;
	float limit = mix(0.12, 0.60, COLOR.r);
	if (hold < limit) {
		discard;
	}
	float edge = 1.0 - smoothstep(limit, limit + 0.045, hold);
	vec4 dirt = texture(weather, wp.xz * 0.11 + wp.y * 0.07);
	float algae = clamp(COLOR.b * (0.55 + 0.9 * dirt.r) + smoothstep(0.62, 0.85, dirt.g) * 0.45, 0.0, 1.0);
	float dust = smoothstep(0.35, 0.75, crease.r * 0.6 + dirt.b * 0.5);
	vec3 clean = vec3(0.34, 0.39, 0.33);
	vec3 col = mix(clean, vec3(0.25, 0.23, 0.15), dust * 0.75);
	col = mix(col, vec3(0.07, 0.12, 0.030), algae * 0.92);
	ALBEDO = mix(col, vec3(0.50, 0.53, 0.46), edge * 0.5);
	// What the sun leaves on the other side: bright where the film is clean, green in the algae.
	BACKLIGHT = mix(vec3(0.26, 0.31, 0.22), vec3(0.12, 0.24, 0.03), algae) * mix(1.0, 0.45, dust);
	vec3 bump = vec3((crease.r - 0.5) * 0.9 + (fine.g - 0.5) * 0.4, (crease.g - 0.5) * 0.6, 0.0);
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL;
	NORMAL = normalize(n + (TANGENT * bump.x + BINORMAL * bump.y) * 0.75);
	ROUGHNESS = mix(0.30, 0.75, max(algae, dust));
	SPECULAR = 0.5;
}
