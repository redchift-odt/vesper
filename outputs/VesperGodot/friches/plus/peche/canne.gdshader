shader_type spatial;
render_mode cull_back;
// The blank of the rod: the sheets of the weapons, bent like a cane under a load (same curve in canne.gd).
#define OWN_VERTEX
#include "res://friches/player_arms.gdshaderinc"
uniform vec2 bend = vec2(0.0);         // where it bends to, and by how much at the tip (radians)
const float ROOT = 0.25;
const float SPAN = 1.80;

void vertex() {
	obj = VERTEX;
	float amount = length(bend);
	float out_of = -VERTEX.z - ROOT;
	if (amount > 0.0001 && out_of > 0.0) {
		float t = min(out_of / SPAN, 1.0);
		vec2 n = bend / amount;
		float side = 0.0;
		float ahead = 0.0;
		for (int i = 0; i < 8; i++) {
			float a = amount * pow(t * (float(i) + 0.5) / 8.0, 1.6);
			side += sin(a);
			ahead += cos(a);
		}
		float a = amount * pow(t, 1.6);
		float o = dot(VERTEX.xy, n);
		vec2 rest = VERTEX.xy - n * o;
		VERTEX = vec3(rest + n * (side * t * SPAN / 8.0 + o * cos(a)), -ROOT - ahead * t * SPAN / 8.0 + o * sin(a));
		float m = dot(NORMAL.xy, n);
		vec2 flat_n = NORMAL.xy - n * m;
		NORMAL = vec3(flat_n + n * (m * cos(a) - NORMAL.z * sin(a)), m * sin(a) + NORMAL.z * cos(a));
	}
	POSITION = held_close(PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)), PROJECTION_MATRIX);
}
