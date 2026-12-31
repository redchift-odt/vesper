shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, shadows_disabled, fog_disabled;
// Lit windows of a train that nobody has built (halte.gd): a pane with a soft edge, its cross bar, the glow
// around it, and now and then the shoulders of somebody in a hat.
// INSTANCE_CUSTOM: colour, and in alpha who sits there (0 nobody).
global uniform float night;
uniform float lit = 0.0;
varying vec4 who;
varying float dim;

void vertex() {
	who = INSTANCE_CUSTOM;
	dim = lit * mix(0.42, 1.0, smoothstep(0.0, 0.4, night));
}

float box(vec2 p, vec2 b, float r) {
	vec2 d = abs(p) - b + r;
	return length(max(d, vec2(0.0))) + min(max(d.x, d.y), 0.0) - r;
}

void fragment() {
	vec2 p = (UV - 0.5) * vec2(2.0, 1.7);          // metres, the pane itself is 1.0 x 0.74
	p.y = -p.y;
	float d = box(p, vec2(0.50, 0.37), 0.10);
	float glass = 1.0 - smoothstep(-0.045, 0.02, d);
	glass *= 1.0 - 0.75 * (1.0 - smoothstep(0.012, 0.030, abs(p.y - 0.16)));
	float body = 0.0;
	if (who.a > 0.05) {
		vec2 q = p - vec2((who.a - 0.5) * 0.5, 0.0);
		float head = length((q - vec2(0.0, -0.02)) * vec2(1.15, 1.0)) - 0.105;
		float hat = min(box(q - vec2(0.0, 0.065), vec2(0.17, 0.014), 0.012), box(q - vec2(0.0, 0.12), vec2(0.095, 0.06), 0.03));
		float coat = length((q - vec2(0.0, -0.42)) * vec2(0.80, 1.0)) - 0.27;
		body = 1.0 - smoothstep(-0.02, 0.02, min(min(head, hat), coat));
	}
	float halo = exp(-max(d, 0.0) * 6.5) * (1.0 - smoothstep(0.30, 0.46, d));
	float force = glass * mix(1.0, 0.16, body) * (0.85 + 0.25 * p.y) + 0.20 * halo;
	ALBEDO = who.rgb * force * dim * 1.9;
	ALPHA = clamp(force * dim, 0.0, 1.0);
}
