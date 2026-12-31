shader_type spatial;
render_mode blend_mix, unshaded, shadows_disabled, depth_draw_never, cull_disabled;
// Rings on the water: around the float (age runs), or the soft circle that says where the line will fall (aim).
uniform float age = 0.0;
uniform float life = 2.4;
uniform float aim = 0.0;
uniform float power = 1.0;
uniform float thin = 0.016;            // width of a ring, share of the sheet
uniform vec3 tint : source_color = vec3(0.90, 0.95, 0.95);
global uniform float night;

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a;
	if (aim > 0.5) {
		float turn = atan(p.y, p.x) / TAU;
		float ring = smoothstep(0.045, 0.0, abs(r - 0.80)) * (0.55 + 0.45 * smoothstep(0.30, 0.36, abs(fract(turn * 16.0 + TIME * 0.06) - 0.5)));
		float heart = smoothstep(0.09, 0.03, r) * 0.8;
		float breath = smoothstep(0.03, 0.0, abs(r - 0.80 * fract(TIME * 0.5))) * (1.0 - fract(TIME * 0.5)) * 0.5;
		a = (ring + heart + breath) * 0.75 * power;
	} else {
		float k = clamp(age / life, 0.0, 1.0);
		float front = mix(0.06, 0.94, sqrt(k));
		float ring = 0.0;
		for (int i = 0; i < 3; i++) {
			float f = front - float(i) * 0.13 * (0.4 + k);
			ring += smoothstep(thin * (1.0 + k), 0.0, abs(r - f)) * step(0.0, f) * (1.0 - float(i) * 0.28);
		}
		a = ring * pow(1.0 - k, 1.5) * 0.42 * power;
	}
	ALBEDO = tint * mix(1.0, 0.22, night);
	ALPHA = clamp(a, 0.0, 1.0) * smoothstep(1.0, 0.92, r);
}
