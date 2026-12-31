shader_type canvas_item;
render_mode blend_disabled;
// A picture of a fish turned into a plate of the notebook: sepia ink over watercolour, on nothing (the page shows through).
uniform sampler2D shot : filter_linear_mipmap, repeat_disable;
uniform vec3 wet : source_color = vec3(0.45, 0.62, 0.62);
uniform float seed = 1.0;
uniform vec2 size = vec2(1536.0, 768.0);

float hash(vec2 p) {
	uvec2 q = uvec2(ivec2(p) + 4096);
	uint h = q.x * 374761393u + q.y * 668265263u + uint(seed) * 2147483u;
	h = (h ^ (h >> 13u)) * 1274126177u;
	return float((h ^ (h >> 16u)) & 65535u) / 65535.0;
}
float noise(vec2 p) {
	vec2 i = floor(p); vec2 f = fract(p); f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}
float cloud(vec2 p) { return noise(p) * 0.5 + noise(p * 2.1 + 3.0) * 0.27 + noise(p * 4.3 + 7.0) * 0.15 + noise(p * 8.7) * 0.08; }
vec4 look(vec2 uv, float lod) { vec4 c = textureLod(shot, uv, lod); return vec4(c.rgb / max(c.a, 0.001), c.a); }
float lum(vec2 uv, float lod) { vec4 c = textureLod(shot, uv, lod); return dot(c.rgb, vec3(0.30, 0.59, 0.11)) + (1.0 - c.a) * 0.75; }

void fragment() {
	vec2 px = 1.0 / size;
	vec2 grain = UV * size;
	vec2 hand = (vec2(cloud(grain / 60.0), cloud(grain / 60.0 + 40.0)) - 0.5) * px;
	// The wash: colours run a little, wash upon wash, and leave their edge darker.
	vec2 run = UV + hand * 9.0;
	vec4 soft = look(run, 2.6);
	vec4 fine = look(UV + hand * 4.0, 0.8);
	vec3 paint = mix(soft.rgb, fine.rgb, 0.62);
	float l = dot(paint, vec3(0.30, 0.59, 0.11));
	paint = mix(vec3(l), paint, 1.22);
	paint = pow(clamp(paint, 0.0, 1.0), vec3(0.74));
	paint = mix(paint, vec3(1.0, 0.985, 0.94), 0.10 + 0.20 * smoothstep(0.45, 0.75, cloud(grain / 95.0)));
	float body = smoothstep(0.30, 0.62, textureLod(shot, run, 1.5).a);
	float inner = textureLod(shot, run, 4.6).a;
	paint *= mix(1.0, 0.80, smoothstep(0.88, 0.45, inner));
	paint *= 0.93 + 0.14 * noise(grain * 0.55);
	// Ink: the outline is pressed harder below, the scales are only touched.
	vec2 w = px * (1.3 + 0.9 * cloud(grain / 120.0));
	vec2 u = UV + hand * 3.0;
	float ax = textureLod(shot, u + vec2(w.x, 0), 1.0).a - textureLod(shot, u - vec2(w.x, 0), 1.0).a;
	float ay = textureLod(shot, u + vec2(0, w.y), 1.0).a - textureLod(shot, u - vec2(0, w.y), 1.0).a;
	float outline = smoothstep(0.22, 0.75, length(vec2(ax, ay)) * (1.0 + 0.5 * step(ay, 0.0)));
	float gx = lum(u + vec2(w.x, 0), 1.2) - lum(u - vec2(w.x, 0), 1.2);
	float gy = lum(u + vec2(0, w.y), 1.2) - lum(u - vec2(0, w.y), 1.2);
	float touch = smoothstep(0.07, 0.26, length(vec2(gx, gy))) * step(0.5, fine.a);
	touch *= 0.35 + 0.65 * smoothstep(0.40, 0.62, cloud(grain / 48.0 + 9.0));
	float ink = max(outline * (0.62 + 0.38 * cloud(grain / 22.0)), touch * 0.62);
	// Behind it, one wet stroke of the colour of its water.
	vec2 p = (UV - vec2(0.50, 0.53)) * vec2(2.0, 1.0);
	float far = length(p * vec2(0.92, 2.05)) + (cloud(grain / 130.0) - 0.5) * 0.85;
	float pool = smoothstep(0.84, 0.74, far);
	float rim = smoothstep(0.62, 0.80, far) * pool;
	float wash = pool * (0.17 + 0.15 * cloud(grain / 70.0 + 5.0)) + rim * 0.13;
	wash *= smoothstep(0.0, 0.03, UV.x) * smoothstep(1.0, 0.97, UV.x) * smoothstep(0.0, 0.06, UV.y) * smoothstep(1.0, 0.94, UV.y);
	vec3 col = wet;
	float a = wash;
	float cover = body * 0.93;
	col = mix(col, paint, cover / max(cover + a * (1.0 - cover), 0.001));
	a = cover + a * (1.0 - cover);
	col = mix(col, vec3(0.135, 0.092, 0.062), ink / max(ink + a * (1.0 - ink), 0.001));
	a = ink + a * (1.0 - ink);
	COLOR = vec4(col, a);
}
