shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, diffuse_burley, specular_schlick_ggx, shadows_disabled;
// Old horticultural glass: clear where the rain washes it, veiled with algae along the bars and the
// low edges, glowing green when the sun is behind.
#include "res://friches/sites/wilds/panes.gdshaderinc"
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform vec3 algae : source_color = vec3(0.37, 0.43, 0.23);
uniform vec3 dust : source_color = vec3(0.60, 0.61, 0.54);
uniform float glow = 1.0;
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 s = pane_state(UV, COLOR);
	vec2 f = fract(UV) - 0.5;
	// Panes smaller than a pixel melt into one even veil.
	float away = smoothstep(0.45, 1.1, max(fwidth(UV.x), fwidth(UV.y)));
	if (away < 0.5 && pane_left(f, s) < 0.5) {
		discard;
	}
	s = mix(s, vec4(0.0, 0.5, 0.5, COLOR.b), away);
	vec2 m = UV * cell;
	vec4 broad = texture(weather, m * 0.11 + s.z * 0.02 + COLOR.g * 3.1);
	vec4 fine = texture(weather, m * 0.9 + s.y);
	float run = texture(weather, vec2(m.x * 1.4 + s.y, m.y * 0.10)).g;
	float edge = 1.0 - smoothstep(0.0, 0.11, bar_gap(UV));
	float foot = smoothstep(0.1, -0.5, f.y) ;
	float film = clamp(s.w * 1.15 - 0.28 + (broad.r - 0.5) * 1.1 + (edge * 0.35 * (0.4 + s.w) + foot * 0.12) * (1.0 - away), 0.0, 1.0);
	film *= mix(1.0, 0.35, smoothstep(0.55, 0.8, run));
	float grey = smoothstep(0.35, 0.8, fine.b * 0.5 + broad.b * 0.6) * 0.45;
	vec3 veil = mix(dust, algae * mix(0.65, 1.35, broad.b), clamp(film * 1.6, 0.0, 1.0));
	vec3 n = normalize(FRONT_FACING ? NORMAL : -NORMAL);
	// Every pane is set a little askew: the sky breaks into facets.
	n = normalize(n + TANGENT * (s.y - 0.5) * 0.07 + BINORMAL * (s.z - 0.5) * 0.07);
	float fres = 0.04 + 0.96 * pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 5.0);
	float body = clamp(film * 0.82 + grey * 0.30 + 0.05, 0.0, 0.90);
	ALBEDO = veil * mix(0.35, 1.0, body);
	ALPHA = clamp(max(body, fres * 0.85), 0.05, 0.93) * mix(1.0, 1.0 - COLOR.a * 0.7, away);
	BACKLIGHT = mix(vec3(0.34, 0.40, 0.30), algae * vec3(1.35, 1.65, 0.95), clamp(film * 1.4, 0.0, 1.0)) * body * glow;
	NORMAL = n;
	ROUGHNESS = mix(0.06, 0.85, clamp(film * 1.5 + grey, 0.0, 1.0));
	SPECULAR = 0.7;
	METALLIC = 0.0;
}
