shader_type spatial;
render_mode blend_mix, depth_draw_never, diffuse_burley, specular_schlick_ggx, cull_disabled, shadows_disabled;
// What is left of the window panes: clear old glass, a little green and wavy, a film of dust in the corners and
// long dry runs of rain. One sees through it from inside; from outside it takes the colour of the sky.
#include "res://friches/noise.gdshaderinc"
global uniform float wet;
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = vec2(wp.x + wp.z, wp.y);
	float dust = vnoise(p * 1.1) * 0.6 + vnoise(p * 3.7 + 9.0) * 0.4;
	float streak = smoothstep(0.55, 0.92, vnoise(vec2(p.x * 11.0, p.y * 0.55)));
	float crack = 1.0 - smoothstep(0.0, 0.006, cell_edge(p * 1.3));
	crack *= step(0.76, vnoise(floor(p * 0.45) + 3.0));
	float film = clamp(smoothstep(0.42, 0.85, dust) * 0.42 + streak * 0.16, 0.0, 1.0) * mix(1.0, 0.5, wet);
	vec3 n = normalize(NORMAL + (VIEW_MATRIX * vec4(vnoise(p * 2.3) - 0.5, 0.0, vnoise(p * 2.3 + 5.0) - 0.5, 0.0)).xyz * 0.05);
	float graze = pow(1.0 - clamp(abs(dot(n, VIEW)), 0.0, 1.0), 4.0);
	ALBEDO = mix(vec3(0.10, 0.15, 0.13), vec3(0.42, 0.40, 0.33), film) + vec3(0.25) * crack;
	ALPHA = clamp(0.13 + film * 0.75 + graze * 0.55 + crack * 0.5, 0.0, 0.92);
	ROUGHNESS = mix(0.06, 0.6, film);
	SPECULAR = 0.7;
	NORMAL = n;
}
