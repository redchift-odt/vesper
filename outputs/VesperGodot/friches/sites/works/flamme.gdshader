shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, shadows_disabled, fog_disabled;
// Open gas flames in one draw (gazometre.gd): a fishtail, blue at the burner, gold above, that beats in the
// wind; and a warm halo round it. UV2.y = 1 on the halo. INSTANCE_CUSTOM.a: when this one catches (0 first, 1 last).
#include "res://friches/noise.gdshaderinc"
global uniform float night;
uniform float lit = 0.0;
uniform float by_day = 0.45;
varying float glare;
varying float force;
varying float seed;

void vertex() {
	glare = UV2.y;
	seed = float(INSTANCE_ID) * 2.37;
	vec3 at = MODEL_MATRIX[3].xyz;
	vec3 to = CAMERA_POSITION_WORLD - at;
	float far = length(to);
	float t = (lit * 1.15 - INSTANCE_CUSTOM.a) / 0.15;
	float k = clamp(t * 2.0, 0.0, 1.0);
	// It catches with a jump, then settles.
	float jump = 1.0 + 0.9 * exp(-pow((t - 0.55) / 0.30, 2.0)) * step(t, 0.999);
	float beat = 0.86 + 0.20 * vnoise(vec2(TIME * 2.6 + seed, seed));
	force = k * mix(by_day, 1.0, smoothstep(0.0, 0.32, night)) * exp(-far * 0.0009);
	vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), to));
	vec3 p;
	if (glare > 0.5) {
		float size = 1.75 * beat + far * 0.012;
		p = at + vec3(0.0, 0.35, 0.0) + (INV_VIEW_MATRIX[0].xyz * VERTEX.x + INV_VIEW_MATRIX[1].xyz * VERTEX.y) * size + normalize(to) * 0.3;
	} else {
		float grow = 1.0 + far * 0.006;
		p = at + side * VERTEX.x * 0.42 * grow + vec3(0.0, 1.0, 0.0) * (VERTEX.y + 1.0) * 0.62 * beat * jump * k * grow;
	}
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
}

void fragment() {
	if (glare > 0.5) {
		float r = length(UV - 0.5) * 2.0;
		float k = 0.42 * pow(max(1.0 - r, 0.0), 2.2) + 0.40 * pow(max(1.0 - r * 2.2, 0.0), 2.0);
		ALBEDO = vec3(1.0, 0.52, 0.18) * k * force;
	} else {
		float y = 1.0 - UV.y;
		float lick = vnoise(vec2(UV.x * 3.0 + seed, y * 2.4 - TIME * 3.4 + seed)) - 0.5;
		float x = (UV.x - 0.5) * 2.0 + (lick * 0.7 + 0.22 * sin(TIME * 2.1 + seed)) * y * y;
		// A fan with a notched top.
		float wide = 0.13 + 0.62 * smoothstep(0.02, 0.55, y);
		float top = 0.80 + 0.13 * abs(x) / wide + lick * 0.30;
		float k = smoothstep(wide, wide * 0.35, abs(x)) * smoothstep(top, top - 0.38, y) * smoothstep(0.0, 0.05, y);
		vec3 c = mix(vec3(0.10, 0.28, 1.0), vec3(1.0, 0.50, 0.13), smoothstep(0.08, 0.34, y));
		c = mix(c, vec3(1.0, 0.84, 0.52), smoothstep(0.35, 0.95, k) * smoothstep(0.18, 0.42, y));
		ALBEDO = c * k * force * 2.6;
	}
	ALPHA = 1.0;
}
