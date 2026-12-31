shader_type canvas_item;
// A painted page that soaks into the view, then dries away: the wet edge runs from the middle outwards.
uniform float amount = 0.0;            // 0 nothing, 1 the whole page
uniform vec2 ratio = vec2(1.0);        // part of the page the screen shows (keeps the drawing aligned)

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void fragment() {
	vec2 p = (UV - 0.5) * vec2(1.78, 1.0);
	float n = noise(p * 5.0) * 0.5 + noise(p * 13.0 + 4.0) * 0.3 + noise(p * 41.0) * 0.2;
	float front = length(p) * 0.72 + (n - 0.5) * 0.62;
	float d = amount * 1.55 - 0.30 - front;
	vec4 c = texture(TEXTURE, (UV - 0.5) * ratio + 0.5);
	float inside = smoothstep(0.0, 0.022, d);
	float rim = inside * (1.0 - smoothstep(0.022, 0.09, d)) * (1.0 - smoothstep(0.9, 1.0, amount));
	c.rgb *= 1.0 - rim * 0.35;
	COLOR = vec4(c.rgb, inside);
}
