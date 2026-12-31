shader_type spatial;
render_mode diffuse_burley, specular_disabled, cull_disabled;
// Painted canvas of a theatre (tex/wilds/toiles.webp) after a century outside: torn from its lower edge,
// moving with the wind, glowing when the low sun stands behind. COLOR: g how freely it moves, b how torn.
uniform sampler2D sheet : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
global uniform float wind;
varying vec3 lp;
varying float torn;

void vertex() {
	lp = VERTEX;
	torn = COLOR.b;
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float k = COLOR.g * mix(0.45, 1.3, wind);
	float swell = sin(TIME * 0.83 + p.x * 0.31 + p.z * 0.27) + 0.45 * sin(TIME * 1.9 + p.y * 0.9 + p.x * 0.7);
	VERTEX += NORMAL * swell * 0.30 * k + NORMAL * sin(TIME * 4.3 + p.y * 3.0 + p.x * 2.1) * 0.035 * k * k;
}

void fragment() {
	vec4 wide = texture(weather, UV * vec2(1.9, 1.3) + 0.21);
	vec4 fine = texture(weather, UV * vec2(9.0, 5.0));
	float rip = texture(weather, vec2(UV.x * 7.0, UV.y * 0.9)).g;
	float whole = wide.r * 0.45 + rip * 0.35 + fine.b * 0.20;
	if (whole < torn * 0.78 - 0.06) {
		discard;
	}
	float frayed = 1.0 - smoothstep(0.0, 0.05, whole - (torn * 0.78 - 0.06));
	vec3 col = texture(sheet, UV).rgb;
	float thread = 0.90 + 0.10 * sin(UV.x * 5200.0) * sin(UV.y * 5200.0);
	col *= mix(1.0, 0.62, smoothstep(0.45, 0.80, wide.b * 0.6 + texture(weather, vec2(UV.x * 5.0, UV.y * 0.4) + 0.4).g * 0.4)) * thread;
	col = mix(col, vec3(0.30, 0.25, 0.17), frayed * 0.75);
	ALBEDO = col * 0.86;
	vec3 n = normalize(FRONT_FACING ? NORMAL : -NORMAL);
	NORMAL = normalize(n + TANGENT * (fine.r - 0.5) * 0.25 + BINORMAL * (fine.g - 0.5) * 0.25);
	ROUGHNESS = 0.95;
	BACKLIGHT = pow(max(col, vec3(0.0)), vec3(0.9)) * vec3(1.0, 0.86, 0.66) * 0.62;
}
