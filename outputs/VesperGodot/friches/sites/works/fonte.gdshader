shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled;
// Molten iron in the runners of the casting hall (sites/fonderie.gd). UV: x across the runner (-1..1), y metres
// run since the taphole. clock: seconds since it was opened, below zero: long ago. embers: what still glows
// under the crust, once the hall has been cast again.
#include "res://friches/noise.gdshaderinc"
global uniform float night;
uniform float clock = -1.0;
uniform float embers = 0.0;
const float PACE = 5.2;
const float FED = 17.0;                 // the furnace gives for so long
varying float reached;                  // seconds this point has been under iron
varying vec3 wp;

void vertex() {
	float t = pow(max(UV.y, 0.0) / PACE, 1.11);
	reached = clock < 0.0 ? 1000.0 : clock - t;
	float level = smoothstep(0.0, 2.2, reached);
	VERTEX.y += (level - 1.0) * 0.12 + 0.012 * sin(UV.y * 5.0 - TIME * 6.0) * (1.0 - smoothstep(FED, FED + 8.0, clock)) * step(0.0, clock);
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// From dark crust to white heat.
vec3 heat(float t) {
	vec3 c = mix(vec3(0.012, 0.010, 0.010), vec3(0.40, 0.030, 0.004), smoothstep(0.05, 0.35, t));
	c = mix(c, vec3(1.0, 0.20, 0.02), smoothstep(0.30, 0.60, t));
	c = mix(c, vec3(1.0, 0.38, 0.07), smoothstep(0.55, 0.82, t));
	return mix(c, vec3(1.0, 0.60, 0.20), smoothstep(0.82, 1.0, t));
}

void fragment() {
	float shore = abs(UV.x) + (vnoise(wp.xz * 3.1) - 0.5) * 0.30;
	if (reached < 0.0 && clock >= 0.0 || shore > 1.0) {
		discard;
	}
	float run = clock < 0.0 ? 0.0 : clock;
	float still = clock < 0.0 ? 1.0 : smoothstep(FED - 2.0, FED + 5.0, clock);
	float drift = mix(run * 2.6, FED * 2.6, still);
	vec2 q = vec2(UV.x * 1.4, UV.y * 0.55 - drift);
	float flow = vnoise(q * vec2(2.2, 1.6)) * 0.6 + vnoise(q * vec2(5.0, 3.4) + 7.0) * 0.4;
	// A skin forms and tears on what runs: long rags, darker, drawn out by the current.
	float bend = vnoise(vec2(UV.x * 1.3, UV.y * 0.8 - drift * 0.8)) * 1.6;
	float rags = vnoise(vec2(UV.x * 3.4 + bend, UV.y * 0.75 - drift)) * 0.62 + vnoise(vec2(UV.x * 9.0 + bend * 2.0, UV.y * 2.1 - drift * 2.0) + 3.0) * 0.38;
	float skin = smoothstep(0.47, 0.60, rags + 0.20 * smoothstep(0.35, 0.95, shore));
	// Plates of slag: they close in once the iron has stopped.
	vec2 warp = vec2(vnoise(wp.xz * 2.3), vnoise(wp.xz * 2.3 + 19.0)) - 0.5;
	vec2 fine = vec2(vnoise(wp.xz * 9.0 + 5.0), vnoise(wp.xz * 9.0 + 31.0)) - 0.5;
	float plates = cell_edge(vec2(UV.x * 1.1, UV.y * 1.3) + warp * 0.75 + fine * 0.16);
	float cracks = 1.0 - smoothstep(0.004, 0.035 + 0.10 * vnoise(wp.xz * 1.1 + 40.0), plates);
	cracks *= 0.35 + 0.65 * smoothstep(0.30, 0.60, vnoise(wp.xz * 0.8 + 11.0));
	float cold = clock < 0.0 ? 1.0 : smoothstep(FED, FED + 26.0, clock + 6.0 * shore + 0.12 * UV.y);
	float hot = 0.98 - 0.30 * skin - 0.10 * smoothstep(0.35, 0.75, flow) - 0.30 * smoothstep(0.60, 1.0, shore);
	hot = mix(hot, 0.16 + 0.50 * cracks, cold);
	float rest = embers * (0.10 + 0.42 * cracks * (0.55 + 0.45 * sin(TIME * 0.5 + UV.y * 0.35 + flow * 5.0))) * (1.0 - 0.6 * shore);
	float t = clock < 0.0 ? rest : max(hot * (1.0 - 0.72 * smoothstep(FED + 14.0, FED + 60.0, clock)), rest);
	float power = mix(0.9, 2.1, smoothstep(0.30, 0.98, t));
	ALBEDO = heat(t) * power;
}
