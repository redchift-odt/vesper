shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Glass eye of an owl automaton: a dome of clear glass over a deep iris of enamel threads.
// UV = -1..1 over the disc. `look` slides the gaze, the pupil opens in the dark.
#include "res://friches/sites/refuge/palette.gdshaderinc"
global uniform float night;
uniform vec3 iris : source_color = vec3(0.95, 0.55, 0.12);
uniform vec3 depth : source_color = vec3(0.35, 0.12, 0.02);
uniform vec2 look = vec2(0.0);

varying vec3 ray;

void vertex() {
	vec3 eye = (inverse(MODELVIEW_MATRIX) * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 d = VERTEX - eye;
	ray = vec3(dot(d, TANGENT), dot(d, BINORMAL), dot(d, NORMAL));
}

void fragment() {
	vec3 d = normalize(ray);
	// The iris lies under the glass: the view refracts down to it.
	vec2 p = UV + d.xy / max(0.25, -d.z) * 0.20 - look * 0.24;
	float r = length(p);
	float a = atan(p.y, p.x);
	float pupil = mix(0.34, 0.52, night) + 0.012 * sin(TIME * 0.9);
	float threads = 0.5 + 0.5 * sin(a * 46.0 + sin(a * 7.0) * 2.0 + r * 5.0);
	float ring = smoothstep(pupil, pupil + 0.30, r);
	vec3 col = mix(depth, iris, ring) * mix(0.62, 1.25, threads * (1.0 - ring * 0.5));
	col = mix(col, iris * 1.5, smoothstep(0.03, 0.0, abs(r - pupil - 0.09)) * 0.6);
	col = mix(col, vec3(0.012, 0.010, 0.012), 1.0 - smoothstep(pupil - 0.025, pupil + 0.015, r));
	col = mix(col, vec3(0.020, 0.014, 0.010), smoothstep(0.84, 0.95, r));
	ALBEDO = col * 0.75;
	EMISSION = col * mix(0.16, 0.55, night) * (1.0 - smoothstep(0.8, 0.95, r));
	ROUGHNESS = 0.03;
	SPECULAR = 0.85;
	CLEARCOAT = 1.0;
	CLEARCOAT_ROUGHNESS = 0.02;
}
