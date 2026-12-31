shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;
// Strips of bristles (left half of the atlas) and hanging moss or lichen (right half).
#include "res://friches/beast_noise.gdshaderinc"
// COLOR: r distance from the root, g random per strip.
uniform sampler2D strands : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 fur_root : source_color = vec3(0.10, 0.07, 0.05);
uniform vec3 fur_tip : source_color = vec3(0.42, 0.33, 0.22);
uniform vec3 moss_root : source_color = vec3(0.10, 0.12, 0.05);
uniform vec3 moss_tip : source_color = vec3(0.42, 0.44, 0.20);
uniform float sway = 0.035;
uniform vec3 inertia = vec3(0.0);   // drag opposite to the motion, in model space
uniform float flash = 0.0;
uniform float dead = 0.0;

void vertex() {
	float t = COLOR.r * COLOR.r;
	float ph = COLOR.g * 6.28 + VERTEX.z * 1.7;
	VERTEX += t * (sway * vec3(sin(TIME * 1.5 + ph), 0.2 * sin(TIME * 2.3 + ph), cos(TIME * 1.1 + ph)) + inertia);
}

void fragment() {
	vec4 s = texture(strands, UV);
	float lod = max(textureQueryLod(strands, UV).x, 0.0);
	float a = s.a * (1.0 + 0.10 * lod);
	bool moss = UV.x > 0.5;
	// each card parts into a few pointed locks of uneven width and length, which bend their own
	// way and cross each other: neither the edge of a leaf nor the teeth of a comb
	float card = floor(UV.x * 8.0) * 13.0 + floor(COLOR.g * 255.0) * 7.0;
	float r = COLOR.r;
	float n = (moss ? 7.0 : 5.0) + floor(COLOR.g * 3.99);
	float x = fract(UV.x * 8.0);
	float u = (x + 0.055 * sin(x * 9.0 + COLOR.g * 50.0) + 0.05 * r * sin(r * 6.0 + COLOR.g * 31.0)) * n;
	float cover = 0.0;
	for (float k = -1.0; k <= 1.0; k += 1.0) {
		float id = floor(u) + k;
		float h1 = bn_hash12(vec2(id + card, 3.7));
		float h2 = bn_hash12(vec2(id + card, 9.1));
		float len = 0.40 + 0.60 * h1;
		float taper = clamp((len - r) / (0.30 + 0.35 * h2), 0.0, 1.0);
		float mid = id + 0.5 + (h2 - 0.5) * (0.5 + 2.4 * r * r);
		cover = max(cover, smoothstep(0.0, 0.20, sqrt(taper) * (0.42 + 0.30 * h1) - abs(u - mid) + 0.03));
	}
	a *= cover * smoothstep(0.30, 0.95, -VERTEX.z);      // thins out against the lens instead of cutting it
	vec3 root = moss ? moss_root : fur_root;
	vec3 tipc = moss ? moss_tip : fur_tip;
	vec3 col = mix(root, tipc, smoothstep(0.05, 1.0, COLOR.r) * 0.75 + 0.25 * s.b);
	col *= mix(0.7, 1.3, COLOR.g) * (0.35 + 0.85 * s.r);
	col = mix(col, col * vec3(0.85, 0.8, 0.7), dead);
	ALBEDO = col;
	ALPHA = clamp(a, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.36;
	ALPHA_ANTIALIASING_EDGE = 0.25;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(strands, 0));
	BACKLIGHT = col * (moss ? 0.7 : 0.3);
	ROUGHNESS = moss ? 0.9 : 0.62;
	SPECULAR = moss ? 0.15 : 0.3;
	EMISSION = vec3(1.0, 0.9, 0.75) * flash * 0.12;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
