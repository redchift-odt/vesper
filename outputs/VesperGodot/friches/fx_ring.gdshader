shader_type spatial;
// Pressure wave: refracts the picture on the rim of a growing sphere, with a faint milky edge.
render_mode unshaded, cull_back, depth_draw_never, shadows_disabled;
uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear;
uniform float fade = 1.0;
uniform float strength = 1.0;

void fragment() {
	float rim = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float band = smoothstep(0.35, 0.85, rim) * smoothstep(1.0, 0.9, rim);
	vec2 push = NORMAL.xy * vec2(1.0, -1.0) * band * fade * fade * 0.018 * strength;
	vec3 c = texture(screen, SCREEN_UV - push).rgb;
	ALBEDO = c + vec3(0.045, 0.043, 0.038) * band * fade * strength;
	ALPHA = smoothstep(0.0, 0.2, band) * smoothstep(0.0, 0.25, fade) * smoothstep(0.4, 1.4, -VERTEX.z);
}
