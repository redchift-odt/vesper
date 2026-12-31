shader_type canvas_item;
// The picture seen through a developer's bath: 0 as it is, 1 watercolour, 2 pencil, 3 old plate, 4 blue night.
// Laid over the whole screen by plus/photo.gd, and by plus/vues/peindre.gd which paints the pages of the notebook.

uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear;
uniform int style = 1;
uniform float border = 0.0;            // 1: the paint stops before the edge of the sheet
uniform vec3 paper : source_color = vec3(0.955, 0.925, 0.86);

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

float cloud(vec2 p) {
	return noise(p) * 0.5 + noise(p * 2.13 + 7.0) * 0.28 + noise(p * 4.41 + 3.0) * 0.15 + noise(p * 9.2) * 0.07;
}

float luma(vec3 c) {
	return dot(c, vec3(0.3, 0.59, 0.11));
}

// Kuwahara: of the four quarters around the point, the calmest one gives its colour. Flat washes, crisp edges.
vec4 wash(vec2 uv, vec2 px, float reach) {
	vec3 best = vec3(0.0);
	float calm = 1e9;
	float worst = 0.0;
	for (int q = 0; q < 4; q++) {
		vec2 way = vec2(q == 0 || q == 2 ? 1.0 : -1.0, q < 2 ? 1.0 : -1.0);
		vec3 sum = vec3(0.0);
		vec3 sq = vec3(0.0);
		float all = 0.0;
		for (int i = 0; i < 6; i++) {
			for (int j = 0; j < 6; j++) {
				vec2 o = vec2(float(i), float(j)) * 0.2;
				float k = 1.0 - smoothstep(0.86, 1.06, length(o));     // a round brush leaves no corner
				if (k > 0.0) {
					vec3 c = texture(screen, uv + o * reach * px * way).rgb;
					sum += c * k;
					sq += c * c * k;
					all += k;
				}
			}
		}
		sum /= all;
		vec3 v = sq / all - sum * sum;
		float s = v.r + v.g + v.b;
		worst = max(worst, s);
		if (s < calm) {
			calm = s;
			best = sum;
		}
	}
	return vec4(best, worst);
}

float pencil(vec2 uv, vec2 px) {
	vec2 e = px * 1.15;
	float a = luma(texture(screen, uv + vec2(-e.x, -e.y)).rgb);
	float b = luma(texture(screen, uv + vec2(0.0, -e.y)).rgb);
	float c = luma(texture(screen, uv + vec2(e.x, -e.y)).rgb);
	float d = luma(texture(screen, uv + vec2(-e.x, 0.0)).rgb);
	float f = luma(texture(screen, uv + vec2(e.x, 0.0)).rgb);
	float g = luma(texture(screen, uv + vec2(-e.x, e.y)).rgb);
	float h = luma(texture(screen, uv + vec2(0.0, e.y)).rgb);
	float i = luma(texture(screen, uv + vec2(e.x, e.y)).rgb);
	vec2 s = vec2(c + 2.0 * f + i - a - 2.0 * d - g, g + 2.0 * h + i - a - 2.0 * b - c);
	return length(s);
}

void fragment() {
	vec2 uv = SCREEN_UV;
	vec2 size = 1.0 / SCREEN_PIXEL_SIZE;
	float k = size.y / 900.0;                      // the same brush whatever the screen
	vec2 px = SCREEN_PIXEL_SIZE * k;
	vec2 at = uv * size / k;                       // position in 900-line pixels
	vec3 c = texture(screen, uv).rgb;
	float grain = noise(at * 0.55) * 0.5 + noise(at * 1.3) * 0.5;
	if (style == 1 || style == 2) {
		vec2 shake = (vec2(cloud(at * 0.016), cloud(at * 0.016 + 40.0)) - 0.5) * 7.0;
		vec2 to = uv + shake * px;
		vec4 w = wash(to, px, 8.5);
		vec3 paint = w.rgb;
		float l = luma(paint);
		// Pigment: clearer, a little richer, never black; the lights are the paper left alone.
		paint = mix(vec3(l), paint, 1.32);
		paint = paper * (1.0 - (1.0 - clamp(pow(max(paint, 0.0), vec3(0.62)), 0.0, 1.0)) * 0.90);
		paint = mix(paint, paper, smoothstep(0.72, 1.0, l) * 0.75);
		// The water carried the pigment: pools, and a darker rim where a wash stopped.
		float pool = cloud(at * 0.011) - 0.5;
		paint *= 1.0 - pool * 0.26;
		paint *= 1.0 - smoothstep(0.03, 0.22, w.a) * 0.13;
		paint *= 0.955 + 0.09 * grain;
		float line = pencil(uv + shake * px * 0.8 + 1.2 * px, px);
		float ink = smoothstep(0.42, 1.25, line) * (0.45 + 0.55 * noise(at * 0.21));
		if (style == 1) {
			c = mix(paint, vec3(0.20, 0.16, 0.15), ink * 0.52);
		} else {
			float tone = 1.0 - smoothstep(0.02, 0.62, l);
			float hatch = smoothstep(0.35, 0.65, noise(vec2((at.x + at.y) * 0.30, (at.x - at.y) * 0.022)));
			float lead = clamp(ink * 0.75 + tone * (0.16 + 0.30 * hatch), 0.0, 0.85);
			c = mix(paper * (0.97 + 0.05 * grain), vec3(0.24, 0.23, 0.25), lead);
		}
		if (border > 0.0) {
			vec2 edge = min(uv, 1.0 - uv) * size / k;
			float rag = min(edge.x, edge.y) + (cloud(at * 0.022) - 0.5) * 46.0 + (noise(at * 0.19) - 0.5) * 9.0;
			float inside = smoothstep(24.0, 29.0, rag);
			c *= 1.0 - (1.0 - smoothstep(29.0, 44.0, rag)) * inside * (style == 1 ? 0.13 : 0.0);
			c = mix(paper * (0.97 + 0.05 * grain), c, mix(1.0, inside, border));
		}
	} else if (style == 3) {
		float l = luma(c);
		l = smoothstep(-0.05, 0.98, pow(l, 0.86));
		vec2 v = uv - 0.5;
		l *= 1.0 - dot(v, v) * 1.15;
		l += (grain - 0.5) * 0.09;
		c = mix(vec3(0.115, 0.078, 0.052), vec3(0.965, 0.885, 0.735), clamp(l, 0.0, 1.0));
	} else if (style == 4) {
		float l = luma(c);
		vec2 v = uv - 0.5;
		c = mix(vec3(l), c, 0.62) * vec3(0.70, 0.90, 1.22);
		c = mix(c, c * c * 1.25, 0.5) * (1.0 - dot(v, v) * 0.75);
	}
	COLOR = vec4(c, 1.0);
}
