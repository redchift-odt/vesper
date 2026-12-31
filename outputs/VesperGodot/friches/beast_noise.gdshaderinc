// Value noise helpers for the creature shaders of Les Friches (kept separate from the
// world's include so the two modules can evolve independently).
float bn_hash13(vec3 p3) {
	p3 = fract(p3 * 0.1031);
	p3 += dot(p3, p3.zyx + 31.32);
	return fract((p3.x + p3.y) * p3.z);
}
float bn_hash12(vec2 p) {
	vec3 p3 = fract(vec3(p.xyx) * 0.1031);
	p3 += dot(p3, p3.yzx + 33.33);
	return fract((p3.x + p3.y) * p3.z);
}
float bn_noise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(bn_hash12(i), bn_hash12(i + vec2(1.0, 0.0)), u.x),
		mix(bn_hash12(i + vec2(0.0, 1.0)), bn_hash12(i + vec2(1.0, 1.0)), u.x), u.y);
}
float bn_noise3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	vec3 u = f * f * (3.0 - 2.0 * f);
	float a = bn_hash13(i);
	float b = bn_hash13(i + vec3(1.0, 0.0, 0.0));
	float c = bn_hash13(i + vec3(0.0, 1.0, 0.0));
	float d = bn_hash13(i + vec3(1.0, 1.0, 0.0));
	float e = bn_hash13(i + vec3(0.0, 0.0, 1.0));
	float f1 = bn_hash13(i + vec3(1.0, 0.0, 1.0));
	float g = bn_hash13(i + vec3(0.0, 1.0, 1.0));
	float h = bn_hash13(i + vec3(1.0, 1.0, 1.0));
	return mix(mix(mix(a, b, u.x), mix(c, d, u.x), u.y), mix(mix(e, f1, u.x), mix(g, h, u.x), u.y), u.z);
}
float bn_fbm3(vec3 p) {
	float s = 0.0;
	float a = 0.5;
	for (int i = 0; i < 3; i++) {
		s += a * bn_noise3(p);
		p = p * 2.07 + vec3(5.3, 11.7, 3.1);
		a *= 0.5;
	}
	return s / 0.875;
}
float bn_fbm2(vec2 p) {
	float s = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		s += a * bn_noise2(p);
		p = p * 2.03 + vec2(17.1, 9.2);
		a *= 0.5;
	}
	return s / 0.9375;
}
// Cellular distance (F1) for scales, plates and cells.
float bn_cells(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	float d = 8.0;
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 g = vec2(float(x), float(y));
			vec2 o = vec2(bn_hash12(i + g), bn_hash12(i + g + 19.7));
			d = min(d, length(g + o - f));
		}
	}
	return d;
}
