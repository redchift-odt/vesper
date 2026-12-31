shader_type spatial;
// Camera-facing ribbon drawn along a path: VERTEX on the path, NORMAL = tangent,
// UV.x = side (0..1), UV.y = progress, COLOR.a = local width factor (metres in `width`).
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
instance uniform vec4 tint : source_color = vec4(1.0);
instance uniform float fade = 1.0;
instance uniform float width = 0.05;
instance uniform float heat = 3.0;
instance uniform float soft = 0.0;      // 0 hard bright core, 1 even veil of light

void vertex() {
	vec3 eye = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec3 dir = normalize((MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz + vec3(0.0, 0.0, 1e-5));
	vec3 side = normalize(cross(dir, normalize(eye)) + vec3(1e-6, 0.0, 0.0));
	// Never thicker than a finger next to the eye, never thinner than a pixel far away.
	float w = clamp(width * COLOR.a, -eye.z * 0.0011, -eye.z * mix(0.014, 0.30, soft) + 0.0005);
	eye += side * (UV.x - 0.5) * w;
	POSITION = PROJECTION_MATRIX * vec4(eye, 1.0);
}

void fragment() {
	float q = UV.x * 2.0 - 1.0;
	float body = clamp(1.0 - q * q, 0.0, 1.0);
	body = mix(body, body * body, soft);
	float core = mix(pow(body, 6.0), body * body * 0.35, soft);
	ALBEDO = tint.rgb * (0.35 + 0.65 * body) + mix(vec3(0.0), vec3(1.0, 0.98, 0.95) * heat, core);
	ALPHA = tint.a * fade * body * COLOR.r;
}
