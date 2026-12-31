shader_type spatial;
render_mode unshaded, cull_disabled, blend_add, depth_draw_never, shadows_disabled;
// Lightning ribbon and storm balls. mode 0: UV.x across, UV.y along; mode 1: sphere.
#include "res://friches/beast_noise.gdshaderinc"
uniform vec3 color : source_color = vec3(0.45, 0.72, 1.0);
uniform float life = 1.0;
uniform int mode = 0;

void fragment() {
	if (mode == 0) {
		float x = abs(UV.x * 2.0 - 1.0);
		float flick = 0.6 + 0.4 * bn_noise2(vec2(TIME * 40.0, UV.y * 6.0));
		float core = smoothstep(0.25, 0.0, x);
		float halo = pow(1.0 - x, 3.0);
		ALBEDO = (vec3(1.0) * core * 2.0 + color * halo * 1.2) * flick * life;
		ALPHA = clamp(core + halo * 0.7, 0.0, 1.0) * life;
	} else {
		float f = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
		vec3 q = NORMAL * 2.6 + vec3(0.0, TIME * 1.7, TIME * 0.6);
		float arc = smoothstep(0.06, 0.0, abs(bn_fbm3(q) - 0.5));
		float core = pow(f, 3.0);
		ALBEDO = color * (0.22 + arc * 1.5) + vec3(0.8, 0.9, 1.0) * pow(core, 3.0) * 0.55;
		ALPHA = clamp(core * 0.40 + arc * 0.8 + pow(1.0 - f, 2.0) * 0.35, 0.0, 1.0) * smoothstep(0.0, 0.25, f) * life;
	}
}
