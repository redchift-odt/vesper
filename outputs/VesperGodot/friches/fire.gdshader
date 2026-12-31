shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Camp fire: one upright billboard, tongues climbing through two scrolling noises.
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform float power = 2.4;
uniform float speed = 1.0;

void vertex() {
	vec3 origin = MODEL_MATRIX[3].xyz;
	vec3 right = normalize(vec3(INV_VIEW_MATRIX[0].x, 0.0, INV_VIEW_MATRIX[0].z));
	float w = length(MODEL_MATRIX[0].xyz);
	float h = length(MODEL_MATRIX[1].xyz);
	vec3 p = origin + right * VERTEX.x * w + vec3(0.0, VERTEX.y * h, 0.0);
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p, 1.0);
}

void fragment() {
	vec2 uv = vec2(UV.x - 0.5, 1.0 - UV.y);
	float t = TIME * speed;
	float warp = texture(weather, vec2(uv.x * 0.32 + 0.3, uv.y * 0.24 - t * 0.42)).b - 0.5;
	uv.x += warp * 0.30 * uv.y;
	float n = texture(weather, vec2(uv.x * 0.42, uv.y * 0.24 - t * 0.55)).b * 0.6 + texture(weather, vec2(uv.x * 0.7 + 0.4, uv.y * 0.38 - t * 0.83)).b * 0.4;
	float width = mix(0.40, 0.05, pow(uv.y, 0.75));
	float body = 1.0 - smoothstep(width * 0.35, width, abs(uv.x));
	float v = body * smoothstep(uv.y * 0.86 - 0.10, uv.y * 0.86 + 0.34, n + 0.10) * smoothstep(0.0, 0.07, uv.y);
	vec3 col = mix(vec3(0.75, 0.10, 0.012), vec3(1.0, 0.36, 0.06), smoothstep(0.05, 0.45, v));
	col = mix(col, vec3(1.0, 0.72, 0.30), smoothstep(0.40, 0.95, v) * (1.0 - uv.y * 0.6));
	ALBEDO = col * v * power;
}
