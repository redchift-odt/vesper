shader_type spatial;
// Camera-facing ribbon between two points. The node basis carries the segment in its Y
// column (full length) and the ribbon width in the length of its X column.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;

instance uniform vec4 tint : source_color = vec4(1.0);
instance uniform float fade = 1.0;
instance uniform float taper = 0.15;
varying float along;

void vertex() {
	vec3 center = MODEL_MATRIX[3].xyz;
	vec3 axis = MODEL_MATRIX[1].xyz;
	float width = length(MODEL_MATRIX[0].xyz);
	vec3 a = (VIEW_MATRIX * vec4(center - axis * 0.5, 1.0)).xyz;
	vec3 b = (VIEW_MATRIX * vec4(center + axis * 0.5, 1.0)).xyz;
	along = VERTEX.y + 0.5;
	vec3 eye = mix(a, b, along);
	vec3 dir = b - a;
	vec3 side = cross(normalize(dir + vec3(0.0, 0.0, 1e-5)), normalize(eye));
	eye += normalize(side + vec3(1e-5, 0.0, 0.0)) * VERTEX.x * width;
	POSITION = PROJECTION_MATRIX * vec4(eye, 1.0);
}

void fragment() {
	float q = UV.x * 2.0 - 1.0;
	float core = clamp(1.0 - q * q, 0.0, 1.0);
	float hot = core * core * core;
	ALBEDO = tint.rgb * (0.9 + 3.2 * hot);
	ALPHA = tint.a * fade * core * mix(taper, 1.0, along);
}
