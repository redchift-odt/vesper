shader_type spatial;
// Tongues of fire: upright billboards whose noise climbs and tears at the top.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
uniform sampler2D depth_texture : hint_depth_texture, filter_nearest;
varying vec4 info;

void vertex() {
	info = INSTANCE_CUSTOM;
	float w = length(MODEL_MATRIX[0].xyz);
	float h = w * (1.35 + 0.5 * fract(info.z * 13.0));
	vec3 right = normalize(INV_VIEW_MATRIX[0].xyz);
	vec3 world = MODEL_MATRIX[3].xyz + right * VERTEX.x * w + vec3(0.0, 1.0, 0.0) * (VERTEX.y + 0.42) * h;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(world, 1.0);
	VERTEX = (VIEW_MATRIX * vec4(world, 1.0)).xyz;
}

void fragment() {
	vec2 uv = vec2(UV.x, 1.0 - UV.y);
	float t = TIME * (0.75 + 0.4 * info.z);
	vec2 off = vec2(info.z * 9.1, info.z * 4.7);
	float warp = texture(noise, uv * vec2(0.35, 0.28) + off + vec2(0.0, -t * 0.55)).r - 0.5;
	float n = texture(noise, vec2(uv.x * 0.55 + warp * 0.22, uv.y * 0.42 - t * 0.85) + off).r;
	float x = (uv.x - 0.5 + warp * 0.35 * uv.y) * 2.0;
	float width = mix(0.78, 0.16, pow(uv.y, 0.8));
	float body = smoothstep(width, width * 0.25, abs(x)) * smoothstep(0.0, 0.10, uv.y);
	float v = body * smoothstep(uv.y * 0.95 - 0.12, uv.y * 0.95 + 0.30, n + 0.16);
	float life = smoothstep(0.0, 0.18, info.y) * smoothstep(1.0, 0.45, info.y);
	v *= life;
	float raw = texture(depth_texture, SCREEN_UV).r;
	vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, raw, 1.0);
	v *= clamp((VERTEX.z - q.z / q.w) / 0.25, 0.0, 1.0) * smoothstep(0.8, 2.6, -VERTEX.z);
	vec3 deep = vec3(0.50, 0.075, 0.012);
	vec3 mid = vec3(0.95, 0.30, 0.045);
	vec3 hot = vec3(1.0, 0.62, 0.22);
	float k = clamp(v * (1.25 - 0.55 * uv.y), 0.0, 1.0);
	vec3 c = mix(deep, mid, smoothstep(0.12, 0.5, k));
	c = mix(c, hot, smoothstep(0.55, 1.0, k));
	ALBEDO = c * COLOR.rgb * mix(0.9, 1.9, smoothstep(0.25, 1.0, k));
	ALPHA = clamp(v * 1.2, 0.0, 0.92) * COLOR.a;
}
