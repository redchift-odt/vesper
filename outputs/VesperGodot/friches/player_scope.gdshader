shader_type canvas_item;
// Inside of the glass of a weapon: exit pupil, glass bending at the rim, and its setting:
// turned and knurled brass (spyglass of the Long watch) or silver claws and frost (Glacier rifle).
uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear;
uniform float amount = 0.0;
uniform vec2 drift = vec2(0.0);
uniform vec3 coat : source_color = vec3(0.60, 0.72, 0.74);
uniform vec3 metal : source_color = vec3(0.80, 0.56, 0.24);
uniform float frost = 0.0;

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float veil(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	vec2 size = 1.0 / SCREEN_PIXEL_SIZE;
	vec2 p = (SCREEN_UV - 0.5) * vec2(size.x / size.y, 1.0) * 2.0;
	float radius = mix(1.7, 0.84, amount);
	vec2 q = p - drift;
	float r = length(q) / radius;
	float a = atan(q.y, q.x);
	vec2 pull = -normalize(p + 0.0001) * smoothstep(0.80, 1.0, r) * 0.022 * amount;
	vec2 uv = SCREEN_UV + pull * vec2(size.y / size.x, 1.0);
	vec3 c;
	c.r = texture(screen, uv + pull * 0.10).r;
	c.g = texture(screen, uv).g;
	c.b = texture(screen, uv - pull * 0.10).b;
	c *= mix(vec3(1.0), 0.94 + 0.06 * coat, amount);
	c *= 1.0 - 0.55 * smoothstep(0.72, 1.0, r) * amount;
	if (frost > 0.0 && r > 0.6) {
		// Ferns of frost grown from the claws.
		vec2 g = vec2(a * 5.0, r * 9.0) + vec2(veil(q * 5.0), veil(q * 5.0 + 7.0)) * 2.4;
		float fern = 1.0 - abs(veil(g * 2.4) * 2.0 - 1.0);
		float reach = 0.80 + 0.12 * veil(vec2(a * 2.2, 3.0));
		float ice = smoothstep(reach, 1.02, r) * smoothstep(0.35, 0.95, fern + smoothstep(0.93, 1.0, r) * 0.5);
		c = mix(c, vec3(0.74, 0.84, 0.90), ice * 0.75 * frost * amount);
	}
	// Setting: dark inner lip, bevel, knurled band, then the shade of the tube.
	float turn = dot(normalize(q + 0.0001), vec2(-0.45, -0.89)) * 0.5 + 0.5;
	float sheen = 0.10 + 0.55 * pow(turn, 3.0) + 0.16 * pow(1.0 - turn, 6.0);
	float lip = smoothstep(1.010, 1.022, r);
	float bevel = smoothstep(1.022, 1.032, r) * smoothstep(1.060, 1.050, r);
	float teeth = frost > 0.0 ? smoothstep(0.55, 0.75, abs(sin(a * 4.0))) : 0.35 + 0.65 * smoothstep(-0.2, 0.5, sin(a * 190.0));
	float band = smoothstep(1.064, 1.070, r) * smoothstep(1.128, 1.118, r) * teeth;
	vec3 wall = vec3(0.010, 0.009, 0.008);
	wall += metal * sheen * (bevel * 1.0 + band * 0.55);
	wall += metal * 0.05 * smoothstep(1.13, 1.16, r) * smoothstep(1.7, 1.16, r) * turn;
	c = mix(c, wall * lip, smoothstep(0.985, 1.012, r));
	COLOR = vec4(c, smoothstep(0.0, 0.25, amount));
}
