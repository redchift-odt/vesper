shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Glazing bars of the glasshouses: thin painted iron, drawn on the same sheets as the panes. In the
// shadow pass the filthiest panes stop the sun too, which scatters pools of light on the floor.
#include "res://friches/sites/wilds/panes.gdshaderinc"
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform float bar = 0.017;
uniform vec3 paint : source_color = vec3(0.70, 0.74, 0.68);
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float gap = bar_gap(UV);
	float px = max(fwidth(UV.x) * cell.x, fwidth(UV.y) * cell.y);
	float wide = max(bar, px * 0.6);
	float cover = clamp(bar / wide, 0.0, 1.0) * (1.0 - smoothstep(wide - px * 0.5, wide + px * 0.5, gap));
	if (IN_SHADOW_PASS) {
		vec4 s = pane_state(UV, COLOR);
		float dark = step(0.52, s.w * 0.75 + s.y * 0.45) * pane_left(fract(UV) - 0.5, s);
		if (max(step(gap, bar * 1.6), dark) < 0.5) {
			discard;
		}
	} else if (cover < hash12(floor(FRAGCOORD.xy) + 0.5) * 0.98 + 0.01) {
		discard;
	}
	vec4 n = texture(weather, wp.xz * 0.21 + wp.y * vec2(0.17, 0.23));
	vec4 m = texture(weather, wp.zy * 1.3 + wp.x);
	float rust = smoothstep(0.42, 0.62, n.r * 0.6 + m.g * 0.4 + COLOR.a * 0.12);
	vec3 col = mix(paint * mix(0.55, 0.95, m.b), vec3(0.155, 0.066, 0.030) * mix(0.6, 1.5, m.r), rust);
	col = mix(col, vec3(0.09, 0.12, 0.045), smoothstep(0.5, 0.8, n.b) * COLOR.b * 0.8);
	ALBEDO = col;
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
	ROUGHNESS = mix(0.55, 0.92, rust);
	METALLIC = 0.0;
	SPECULAR = 0.4;
}
