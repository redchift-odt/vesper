shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Sunlight that enters a dark place by a narrow opening. One quad per opening: the origin of the instance is the
// opening, its y axis runs inwards along the light to the place where it lands, its x axis is as long as the
// opening is wide. INSTANCE_CUSTOM: seed, strength.
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec3 tint = vec3(1.0, 0.84, 0.58);
uniform float power = 0.0;
varying float seen;
varying flat float seed;
varying flat float len;

void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	vec3 axis = MODEL_MATRIX[1].xyz;
	float along = VERTEX.y + 0.5;
	vec3 at = foot + axis * along;
	vec3 eye = INV_VIEW_MATRIX[3].xyz;
	vec3 side = cross(normalize(axis), eye - at);
	float across = length(side);
	float far = length(eye - at);
	float wide = length(MODEL_MATRIX[0].xyz);
	seed = INSTANCE_CUSTOM.x;
	len = length(axis);
	at += side / max(across, 0.001) * VERTEX.x * wide * (1.15 + along * 0.5);
	seen = smoothstep(0.10, 0.45, across / max(far, 0.001)) * smoothstep(0.6, 3.5, far) * INSTANCE_CUSTOM.y;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at, 1.0);
	VERTEX = (VIEW_MATRIX * vec4(at, 1.0)).xyz;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(at, 1.0)).xyz;
}

void fragment() {
	float u = clamp(UV.x, 0.0, 1.0) * 2.0 - 1.0;
	float h = clamp(UV.y, 0.0, 1.0);
	h = 1.0 - h;
	float body = exp(-u * u * 3.2) * (1.0 - u * u);
	float threads = 0.80 + 0.13 * sin(u * 7.0 + seed * 40.0 + TIME * 0.10) + 0.10 * sin(u * 15.0 + seed * 91.0 - TIME * 0.07);
	float dust = 0.88 + 0.12 * sin(h * len * 0.9 + seed * 17.0 - TIME * 0.18 + u * 2.0);
	float ends = smoothstep(0.0, 0.03, h) * mix(1.0, 0.32, h) * (1.0 - smoothstep(0.90, 1.0, h));
	vec4 back = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth_tex, SCREEN_UV).r, 1.0);
	float room = clamp((VERTEX.z - back.z / back.w) * 0.6, 0.0, 1.0);
	ALBEDO = tint * body * threads * dust * ends * seen * power * room;
}
