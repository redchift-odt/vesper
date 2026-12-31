shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
// A paper lantern that flies: thin walls, the flame low inside, darker ribs. Mesh one metre tall, open below.
#include "res://friches/plus/essor/ciel.gdshaderinc"
varying float on;
varying float flick;

void vertex() {
	vec4 at = rise(MODEL_MATRIX[3].xyz, INSTANCE_CUSTOM);
	on = at.w * power * smoothstep(1.6, 3.4, distance(CAMERA_POSITION_WORLD, at.xyz));      // never a wall of paper in the face
	float a = INSTANCE_CUSTOM.g * 6.283;
	flick = 0.92 + 0.08 * sin(TIME * 7.0 + a * 5.0) * sin(TIME * 3.1 + a);
	float s = INSTANCE_CUSTOM.b * step(0.004, on);
	float t = 0.10 * sin(TIME * 0.8 + a);
	vec3 v = VERTEX * s;
	v.xy = mat2(vec2(cos(t), sin(t)), vec2(-sin(t), cos(t))) * v.xy;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(at.xyz + v, 1.0);
}

void fragment() {
	float h = 1.0 - UV.y;                       // 0 at the mouth, 1 at the crown
	float rib = smoothstep(0.42, 0.5, abs(fract(UV.x * 6.0) - 0.5));
	float hot = exp(-h * 2.1) * 2.6 + 0.30;
	ALBEDO = mix(vec3(1.0, 0.30, 0.07), vec3(1.0, 0.66, 0.30), exp(-h * 1.6)) * hot * flick * mix(1.0, 0.55, rib) * on;
}
