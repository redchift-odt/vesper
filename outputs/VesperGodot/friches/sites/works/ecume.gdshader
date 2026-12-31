shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, diffuse_lambert, specular_disabled, shadows_disabled;
// Foam round the whale (baleine.gd) and the wake she leaves: x along her course, z across, in metres.
#include "res://friches/noise.gdshaderinc"
#include "res://friches/sites/works/baleine.gdshaderinc"
global uniform float night;
uniform float head = -100.0;
uniform float pace = 4.2;
varying vec2 p;

void vertex() {
	p = VERTEX.xz;
}

float lace(vec2 q) {
	float a = vnoise(q) * 0.55 + vnoise(q * 2.3 + 5.0) * 0.30 + vnoise(q * 5.1 + 9.0) * 0.15;
	return a;
}

void fragment() {
	vec2 q = unplan(p);
	float s = q.x;
	float z = abs(q.y);
	float u = (head - s) / LONG;
	float body = 0.0;
	if (u > 0.0 && u < 1.0) {
		float y = course(s, u);
		float r = girth(u);
		float w = sqrt(max(r * r - y * y, 0.0)) * 1.06;
		float up = smoothstep(-r - 0.6, -r + 0.7, y);
		body = up * exp(-max(z - w, 0.0) * 1.05) * smoothstep(0.0, 0.04, u);
		// Water runs off the tree tops before the back is there.
		float wood = smoothstep(0.24, 0.36, u) * smoothstep(0.62, 0.50, u);
		body = max(body, smoothstep(-r - 5.2, -r - 3.0, y) * (1.0 - up) * exp(-z * z * 0.10) * 0.60 * wood);
	}
	// Behind the tail the sea closes slowly; the arms of the wake open.
	float was = smoothstep(-24.0, -6.0, s) * (1.0 - smoothstep(60.0, 74.0, s));
	float age = max((head - LONG - s) / pace, 0.0);
	float behind = smoothstep(0.80, 1.04, u) * was * exp(-age / 6.5) * exp(-pow(z / (2.4 + age * 0.55), 2.0));
	float arm = z - (head - s) * 0.26 - 1.6;
	float arms = smoothstep(0.02, 0.12, u) * exp(-arm * arm * 0.55) * exp(-(head - s) / 30.0) * was * 0.55;
	// The slap of the tail going under.
	float slap = exp(-pow((s - 57.0) / 5.0, 2.0) - pow(z / 5.0, 2.0)) * smoothstep(92.0, 97.0, head) * exp(-max(head - 97.0, 0.0) / (pace * 4.0));
	float sum = clamp(max(max(body, behind), arms) + slap, 0.0, 1.0);
	float net = lace(vec2(s * 1.5 + TIME * 0.12, q.y * 1.9));
	float k = smoothstep(0.62 - 0.52 * sum, 0.92 - 0.50 * sum, net) * smoothstep(0.02, 0.35, sum);
	ALBEDO = vec3(0.86, 0.90, 0.89);
	// On dark nights the sea lights up where it is stirred.
	EMISSION = vec3(0.04, 0.34, 0.40) * night * k * 0.55;
	ROUGHNESS = 1.0;
	ALPHA = k * 0.86;
}
