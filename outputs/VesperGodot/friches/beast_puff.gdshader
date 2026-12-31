shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_never, diffuse_lambert_wrap, specular_disabled, shadows_disabled;
// Soft billboard: dust, pollen, spores. Lit like a small volume, eroded by noise as it ages,
// faded where it meets the scenery. COLOR: tint and opacity; INSTANCE_CUSTOM.y: age.
#include "res://friches/beast_noise.gdshaderinc"
uniform sampler2D depth_map : hint_depth_texture, repeat_disable, filter_nearest;
uniform float soft = 0.8;
uniform float ragged = 0.6;
uniform vec3 glow : source_color = vec3(0.0);
global uniform float night;      // the eye opens in the dark: the same fire needs far less light
varying float age;
varying float seed;

void vertex() {
	age = INSTANCE_CUSTOM.y;
	seed = INSTANCE_CUSTOM.x * 0.159 + float(INSTANCE_ID) * 0.37;
	mat4 b = mat4(normalize(INV_VIEW_MATRIX[0]), normalize(INV_VIEW_MATRIX[1]), normalize(INV_VIEW_MATRIX[2]), MODEL_MATRIX[3]);
	float a = seed * 6.28 + age * (fract(seed * 7.3) - 0.5) * 1.6;
	b = b * mat4(vec4(cos(a), sin(a), 0, 0), vec4(-sin(a), cos(a), 0, 0), vec4(0, 0, 1, 0), vec4(0, 0, 0, 1));
	float s = length(MODEL_MATRIX[0].xyz);
	b = b * mat4(vec4(s, 0, 0, 0), vec4(0, s, 0, 0), vec4(0, 0, s, 0), vec4(0, 0, 0, 1));
	MODELVIEW_MATRIX = VIEW_MATRIX * b;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float n = bn_fbm2(p * 1.5 + vec2(seed * 31.0, seed * 17.0 + age * 0.4));
	float d = smoothstep(1.0, 0.1, r + (n - 0.5) * ragged);
	d *= smoothstep(age * 0.9 - 0.25, age * 0.9 + 0.35, n + 0.12);
	float z = texture(depth_map, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	float gap = (VERTEX.z - v.z / v.w);
	d *= clamp(gap / soft, 0.0, 1.0) * smoothstep(0.3, 1.6, -VERTEX.z);
	ALBEDO = COLOR.rgb;
	NORMAL = normalize(vec3(p * 0.9, 1.0 - 0.5 * r));
	BACKLIGHT = COLOR.rgb * 0.4;
	// flames: near white at birth, orange, then deep red before they turn to smoke
	EMISSION = glow * (1.0 - 0.70 * night) * d * mix(vec3(1.25, 1.9, 3.0), vec3(0.62, 0.30, 0.18), smoothstep(0.0, 0.75, age + 0.25 * r)) * (0.55 + 0.75 * n);
	ALPHA = clamp(d * COLOR.a, 0.0, 1.0);
}
