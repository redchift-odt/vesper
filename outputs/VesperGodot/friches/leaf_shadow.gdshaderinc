// Shadow of the crowns, swaying with them (see leaf.gdshaderinc). Near trees throw the lace of their sprays
// (leaf_shade), far ones the outline of the same sprays cut in plain triangles (leaf_solid): no texture to read.
#include "res://friches/noise.gdshaderinc"
#include "res://friches/sway.gdshaderinc"
uniform float bend = 0.35;
uniform float supple = 0.0;
uniform vec2 fade_in = vec2(0.0);
uniform vec2 fade_out = vec2(1000.0, 1001.0);

void vertex() {
	vec3 origin = MODEL_MATRIX[3].xyz;
	// Each tree throws one shadow, the near one or the far one, as seen by the hunter and not by the sun.
	float dist = distance(MAIN_CAM_INV_VIEW_MATRIX[3].xyz, origin);
	if (dist < fade_in.x || dist >= fade_out.x) {
		VERTEX = vec3(0.0);
	} else {
		float t = TIME;
		float own = hash13(floor(origin * 3.0) + 0.5);
		vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
		float gust = sway_gust(wp.xz, t);
		vec3 move = sway(origin, own, gust, t, bend, COLOR.g);
		if (supple > 0.0) {
			move += sway_stem(wp, COLOR.b, own, gust, t, COLOR.a) * supple;
		}
		mat3 basis = mat3(MODEL_MATRIX);
		VERTEX += transpose(basis) * move / max(dot(basis[0], basis[0]), 0.0001);
	}
}
