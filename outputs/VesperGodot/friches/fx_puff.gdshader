shader_type spatial;
// Smoke, dust, mist and spray: soft billboards eaten away by noise as they age, shaded like
// a rounded volume so that the sun models them. Never glows.
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled, diffuse_lambert_wrap, specular_disabled;
uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
uniform sampler2D depth_texture : hint_depth_texture, filter_nearest;
uniform float grow = 2.5;
uniform float density = 0.6;
uniform float erode = 0.75;
uniform float near_fade = 0.5;
varying vec4 info;

void vertex() {
	info = INSTANCE_CUSTOM;
	float age = info.y;
	float size = 1.0 + (grow - 1.0) * (1.0 - pow(1.0 - age, 2.2));
	float c = cos(info.x + info.z * 6.283);
	float s = sin(info.x + info.z * 6.283);
	VERTEX.xy = mat2(vec2(c, s), vec2(-s, c)) * VERTEX.xy * size;
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(normalize(INV_VIEW_MATRIX[0]) * length(MODEL_MATRIX[0].xyz),
		normalize(INV_VIEW_MATRIX[1]) * length(MODEL_MATRIX[0].xyz), normalize(INV_VIEW_MATRIX[2]), MODEL_MATRIX[3]);
	NORMAL = vec3(0.0, 0.0, 1.0);
	COLOR = COLOR;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float d = length(p);
	vec2 cell = vec2(info.z * 7.3, info.z * 3.9);
	float n = texture(noise, UV * 0.42 + cell).r * 0.62 + texture(noise, UV * 0.95 - cell).r * 0.38;
	float shape = smoothstep(1.0, 0.15, d + (0.5 - n) * 0.9);
	float gone = smoothstep(info.y * erode, info.y * erode + 0.42, n * 0.7 + 0.42 - d * 0.22);
	float a = shape * gone * COLOR.a * density * smoothstep(1.0, 0.72, info.y) * smoothstep(0.0, 0.06, info.y + 0.02);
	float raw = texture(depth_texture, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, raw, 1.0);
	float gap = VERTEX.z - v.z / v.w;
	a *= clamp(gap / 0.45, 0.0, 1.0) * smoothstep(near_fade * 0.35, near_fade, -VERTEX.z);
	vec3 bulge = vec3(p * 0.9 + (n - 0.5) * 0.8, sqrt(max(1.0 - d * d, 0.05)));
	float c = cos(info.x + info.z * 6.283);
	float s = sin(info.x + info.z * 6.283);
	bulge.y = -bulge.y;
	bulge.xy = mat2(vec2(c, s), vec2(-s, c)) * bulge.xy;
	NORMAL = normalize(bulge);
	ALBEDO = COLOR.rgb * (0.78 + 0.44 * n);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
	BACKLIGHT = COLOR.rgb * 0.25;
	ALPHA = clamp(a, 0.0, 1.0);
}
