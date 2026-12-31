shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, diffuse_burley, specular_schlick_ggx;
// Glass one can see through: the orangery, the tram, the windows of the houses one enters.
#include "res://friches/noise.gdshaderinc"
global uniform float night;
uniform float dust = 1.0;          // 1 the glass of an abandoned place, 0 washed this morning
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 n = dot(NORMAL, VIEW) < 0.0 ? -NORMAL : NORMAL;      // always towards the eye: the sun behind a pane does not whiten it
	vec2 p = vec2(wp.x + wp.z, wp.y);
	float film = smoothstep(0.45, 0.85, vnoise(p * 1.7) * 0.6 + vnoise(p * 6.0) * 0.4);
	float fres = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 4.0);
	ALBEDO = mix(vec3(0.42, 0.52, 0.47), vec3(0.6, 0.6, 0.52), film) * mix(0.25, 1.0, dust);
	ALPHA = clamp((0.07 + film * 0.10) * mix(0.35, 1.0, dust) + fres * mix(0.35, 0.55, dust), 0.0, 0.8);
	NORMAL = normalize(n + (VIEW_MATRIX * vec4(vnoise(p * 2.3) - 0.5, 0.0, vnoise(p * 2.3 + 7.0) - 0.5, 0.0)).xyz * 0.05);
	ROUGHNESS = mix(0.03, 0.3, film);
	SPECULAR = 0.8;
}
