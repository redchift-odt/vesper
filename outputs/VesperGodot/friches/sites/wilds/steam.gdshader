shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, diffuse_lambert_wrap, specular_disabled, shadows_disabled;
// A wisp of steam: torn like a cloud, melting where it meets things and near the eye.
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
varying float seed;

void vertex() {
	mat4 face = mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	float a = INSTANCE_CUSTOM.x;
	face = face * mat4(vec4(cos(a), -sin(a), 0.0, 0.0), vec4(sin(a), cos(a), 0.0, 0.0), vec4(0.0, 0.0, 1.0, 0.0), vec4(0.0, 0.0, 0.0, 1.0));
	float s = length(MODEL_MATRIX[0].xyz);
	face = face * mat4(vec4(s, 0.0, 0.0, 0.0), vec4(0.0, s, 0.0, 0.0), vec4(0.0, 0.0, s, 0.0), vec4(0.0, 0.0, 0.0, 1.0));
	MODELVIEW_MATRIX = VIEW_MATRIX * face;
	NORMAL = (vec4(0.0, 1.0, 0.0, 0.0) * INV_VIEW_MATRIX).xyz;
	seed = fract(a * 0.159 + float(INSTANCE_ID) * 0.37);
}

void fragment() {
	vec2 p = UV - 0.5;
	float d = length(p) * 2.0;
	vec2 q = UV * 0.42 + seed * vec2(3.1, 1.7);
	float n = texture(weather, q + TIME * 0.010).r * 0.62 + texture(weather, q * 2.7 - TIME * 0.018).b * 0.38;
	float body = smoothstep(1.0, 0.15, d + (0.5 - n) * 1.25);
	float z = texture(depth_tex, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	float gap = VERTEX.z - v.z / v.w;
	ALPHA = COLOR.a * body * smoothstep(0.0, 0.7, gap) * smoothstep(0.25, 1.6, -VERTEX.z);
	ALBEDO = vec3(0.56, 0.575, 0.57);
	ROUGHNESS = 1.0;
	BACKLIGHT = vec3(0.20);
}
