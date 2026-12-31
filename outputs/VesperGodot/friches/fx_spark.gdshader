shader_type spatial;
// Sparks, embers, droplets of light: thin quads turned towards the eye around their length.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled;
uniform float heat = 4.0;
uniform float round_dot = 0.0;       // 1: soft round mote facing the eye
uniform float twinkle = 0.0;
varying float age;
varying float seed;
varying float near;

void vertex() {
	age = INSTANCE_CUSTOM.y;
	seed = INSTANCE_CUSTOM.z;
	vec3 center = (VIEW_MATRIX * vec4(MODEL_MATRIX[3].xyz, 1.0)).xyz;
	float w = length(MODEL_MATRIX[0].xyz);
	near = 1.0;
	if (round_dot > 0.5) {
		// Close to the eye a mote stays a mote: neither a disc nor a halo.
		near = smoothstep(0.35, 1.8, -center.z);
		w = clamp(w, -center.z * 0.0016, -center.z * 0.012);
		POSITION = PROJECTION_MATRIX * vec4(center + vec3(VERTEX.xy * w, 0.0), 1.0);
	} else {
		vec3 axis = (VIEW_MATRIX * vec4(MODEL_MATRIX[1].xyz, 0.0)).xyz;
		vec3 side = normalize(cross(normalize(axis + vec3(0.0, 0.0, 1e-5)), normalize(center)) + vec3(1e-6, 0.0, 0.0));
		w = max(w, -center.z * 0.0012);
		POSITION = PROJECTION_MATRIX * vec4(center + axis * VERTEX.y + side * VERTEX.x * w, 1.0);
	}
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float body = round_dot > 0.5 ? exp(-dot(p, p) * 4.5) - 0.011 : (1.0 - p.x * p.x) * (1.0 - p.y * p.y);
	body = max(body, 0.0);
	float cool = 1.0 - age;
	float blink = mix(1.0, 0.55 + 0.45 * sin(TIME * 17.0 + seed * 50.0), twinkle);
	vec3 c = mix(COLOR.rgb * COLOR.rgb, mix(COLOR.rgb, vec3(1.0, 0.95, 0.85), 0.55 * cool), cool);
	ALBEDO = c * heat * (0.25 + 0.75 * cool);
	ALPHA = body * COLOR.a * smoothstep(0.0, 0.25, cool) * blink * near;
}
