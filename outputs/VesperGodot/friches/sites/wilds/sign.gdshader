shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_back;
// Painted panels (tex/wilds/signs.webp), moss on whatever faces the sky, dirt running down.
uniform sampler2D sheet : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
varying vec3 wp;
varying vec3 wn;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 col = texture(sheet, UV).rgb;
	vec4 n = texture(weather, vec2(wp.x + wp.z, wp.y) * 0.23);
	vec4 run = texture(weather, vec2((wp.x + wp.z) * 0.9, wp.y * 0.05));
	col *= mix(1.0, 0.55, smoothstep(0.5, 0.8, run.g * 0.7 + n.r * 0.3));
	float moss = smoothstep(0.55, 0.85, n.b * 0.7 + wn.y * 0.8 + n.a * 0.25);
	col = mix(col, vec3(0.075, 0.095, 0.032) * mix(0.6, 1.4, n.r), moss);
	ALBEDO = col;
	ROUGHNESS = mix(0.45, 0.95, max(moss, n.g * 0.6));
	SPECULAR = 0.4;
	METALLIC = 0.0;
}
