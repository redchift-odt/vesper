shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Old window panes: dark reflective glass under a film of dust and rain streaks, with a
// few cracks; reflections come from the sky (and SSR when it is on).
#include "res://friches/noise.gdshaderinc"
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = wp.xy + wp.zy;
	float dust = fbm2(p * 1.3);
	float streak = smoothstep(0.55, 0.9, vnoise(vec2(p.x * 9.0, wp.y * 0.6)));
	float crack = 1.0 - smoothstep(0.0, 0.007, cell_edge(p * 1.6));
	crack *= step(0.72, vnoise(floor(p * 0.5) + 3.0));
	float film = clamp(smoothstep(0.35, 0.8, dust) * 0.7 + streak * 0.3, 0.0, 1.0);
	ALBEDO = mix(vec3(0.05, 0.07, 0.07), vec3(0.34, 0.34, 0.3), film) + vec3(0.22) * crack;
	ROUGHNESS = mix(0.03, 0.55, film) + crack * 0.3;
	SPECULAR = 0.85;
	METALLIC = 0.0;
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(vnoise(p * 3.0) - 0.5, 0.0, vnoise(p * 3.0 + 5.0) - 0.5, 0.0)).xyz * 0.04);
}
