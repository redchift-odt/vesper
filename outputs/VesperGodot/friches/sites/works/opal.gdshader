shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, shadows_disabled, fog_disabled;
// Opal glass of the dials of the belfry, lit from inside (beffroi.gd): the whole disc glows, the iron numerals
// stand out in front of it, and a halo keeps it visible from the other end of the moor.
#include "res://friches/noise.gdshaderinc"
global uniform float night;
uniform float lit = 0.0;
varying float reach;
varying float seed;
varying float outer;                    // 1: the halo, hung in front of the wall; 0: the glass behind the numerals

void vertex() {
	float far = length(CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz);
	reach = 1.0 + smoothstep(60.0, 700.0, far) * 1.6;        // the quad is 2.4 times the dial: room for the halo
	seed = float(INSTANCE_ID) * 7.0;
	outer = INSTANCE_CUSTOM.r;
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.4 * 2.0;                         // 1 = edge of the dial
	float r = length(p);
	float a = atan(p.x, -p.y);
	float pane = floor(a / 6.2831853 * 12.0);
	float disc = 1.0 - smoothstep(0.93, 0.98, r);
	float glass = 0.80 + 0.26 * hash12(vec2(pane + seed, step(0.68, r))) + 0.10 * (vnoise(p * 5.0 + seed) - 0.5);
	float lamp = 0.62 + 0.55 * exp(-r * r * 2.6);            // one lamp hangs behind the middle
	float halo = 0.16 * exp(-max(r - 0.95, 0.0) * 3.2 / reach) * (1.0 - smoothstep(1.7, 2.35, r)) * step(0.93, r) * reach;
	float k = mix(disc * glass * lamp, halo, outer) * lit * smoothstep(0.0, 0.32, night);
	ALBEDO = mix(vec3(1.0, 0.70, 0.36), vec3(1.0, 0.86, 0.62), disc * lamp * 0.6) * k * 1.05;
	ALPHA = clamp(k, 0.0, 1.0);
}
