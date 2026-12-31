shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// The canal thrown on the ceiling by the sun, through the three windows. One quad; UV in metres from the
// north-east corner of the room: x along the boat, y from the windows.
uniform float power = 0.0;
uniform vec3 tint : source_color = vec3(1.0, 0.86, 0.62);
varying vec2 at;

void vertex() {
	at = UV2;
}

float web(vec2 p, float t) {
	vec2 i = p;
	float c = 1.0;
	for (int n = 0; n < 4; n++) {
		float s = t * (1.0 - 3.5 / float(n + 1));
		i = p + vec2(cos(s - i.x) + sin(s + i.y), sin(s - i.y) + cos(s + i.x));
		c += 1.0 / length(vec2(p.x / (sin(i.x + s) * 200.0), p.y / (cos(i.y + s) * 200.0)));
	}
	c = 1.17 - pow(max(c / 4.0, 0.0), 1.4);
	return pow(abs(c), 8.0);
}

void fragment() {
	vec2 q = mod(at * vec2(2.6, 3.9), 6.28318) - 250.0;
	float light = web(q, TIME * 0.42);
	float panes = 0.0;
	for (int k = 0; k < 3; k++) {
		float c = 1.10 + 1.95 * float(k);
		panes = max(panes, smoothstep(0.95, 0.45, abs(at.x - c)));
	}
	ALBEDO = tint * light * panes * smoothstep(2.3, 0.2, at.y) * smoothstep(0.0, 0.12, at.y) * power;
}
