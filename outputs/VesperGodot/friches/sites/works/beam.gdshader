shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, shadows_disabled, fog_disabled;
// The light of the lighthouse: two shafts that turn slowly above the sea, only at night.
// UV2.x = 0 at the lens, 1 at the end of the shaft; UV2.y = 1 for the glare around the lens.
global uniform float night;
global uniform float rain;
uniform float period = 18.0;
uniform float lit = 1.0;                // 0: nobody has lit the lamp, 1: it burns
uniform float surge = 0.0;              // 1 just after the lighting: the shafts show even under the sun
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
varying float glare;
varying float shine;

void vertex() {
	float a = TIME * TAU / period;
	mat2 turn = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
	glare = UV2.y;
	shine = 1.0;
	if (glare > 0.5) {
		vec3 lens = MODEL_MATRIX[3].xyz;
		vec3 to = normalize(CAMERA_POSITION_WORLD - lens);
		vec2 dir = turn * vec2(1.0, 0.0);
		shine = 0.25 + 3.0 * pow(max(abs(dot(normalize(to.xz + vec2(1e-5)), dir)), 0.0), 90.0);
		float far = length(CAMERA_POSITION_WORLD - lens);
		float size = 2.6 + far * 0.022;
		vec3 right = INV_VIEW_MATRIX[0].xyz;
		vec3 above = INV_VIEW_MATRIX[1].xyz;
		VERTEX = (inverse(MODEL_MATRIX) * vec4(lens + (right * (UV.x - 0.5) + above * (UV.y - 0.5)) * size * 2.0 + to * 2.4, 1.0)).xyz;
	} else {
		VERTEX.xz = turn * VERTEX.xz;
		NORMAL.xz = turn * NORMAL.xz;
	}
}

void fragment() {
	float light = max(smoothstep(0.06, 0.55, night), surge * 0.85) * lit;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth_tex, SCREEN_UV).r, 1.0);
	float soft = clamp((VERTEX.z - v.z / v.w) * 0.35, 0.0, 1.0);
	vec3 warm = vec3(1.0, 0.80, 0.52);
	if (glare > 0.5) {
		float r = length(UV - 0.5) * 2.0;
		float k = pow(max(1.0 - r, 0.0), 3.5) * 0.9 + 0.6 * pow(max(1.0 - r * 3.0, 0.0), 2.0);
		ALBEDO = warm * k * shine * light;
		ALPHA = clamp(k, 0.0, 1.0) * light;
	} else {
		float facing = abs(dot(normalize(NORMAL), VIEW));
		float along = UV2.x;
		// From the lantern room itself the shaft must not fill the eye with milk.
		float k = pow(max(facing, 0.0), 2.6) * pow(max(1.0 - along, 0.0), 2.2) * smoothstep(0.0, 0.012, along) * smoothstep(1.0, 14.0, length(VERTEX));
		ALBEDO = warm;
		ALPHA = clamp(k * light * soft * (0.20 + 0.30 * rain), 0.0, 1.0);
	}
}
