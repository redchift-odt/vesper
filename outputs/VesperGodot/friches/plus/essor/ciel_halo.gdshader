shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// The light around a sky lantern: from the far hills, a few more stars, warm ones, over the Refuge.
#include "res://friches/plus/essor/ciel.gdshaderinc"
varying float on;

void vertex() {
	vec4 at = rise(MODEL_MATRIX[3].xyz, INSTANCE_CUSTOM);
	float d = distance(CAMERA_POSITION_WORLD, at.xyz);
	on = at.w * power * smoothstep(1.6, 3.4, d);
	float s = max(3.4 * INSTANCE_CUSTOM.b, 0.010 * d / PROJECTION_MATRIX[1][1] * 1.6) * step(0.004, on);
	vec3 p = at.xyz + vec3(0.0, 0.35 * INSTANCE_CUSTOM.b, 0.0) + (INV_VIEW_MATRIX[0].xyz * VERTEX.x + INV_VIEW_MATRIX[1].xyz * VERTEX.y) * s;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p, 1.0);
}

void fragment() {
	float r = clamp(length(UV - 0.5) * 2.0, 0.0, 1.0);
	ALBEDO = vec3(1.0, 0.50, 0.18) * (pow(max(1.0 - r, 0.0), 3.0) * 0.16 + pow(max(1.0 - r, 0.0), 12.0) * 0.5) * on;
}
