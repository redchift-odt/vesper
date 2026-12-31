shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Plant cards growing on the creatures: leaf clumps from the atlas (mode 0), procedural
// grass and moss blades (mode 1), flowers with petals drawn from UV (mode 2) and drooping
// root/fern fronds (mode 3). Normals are baked away from the clump so it shades softly.
// `wither` browns and thins everything (broken bush, wilted flowers, death).
#include "res://friches/beast_noise.gdshaderinc"
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform int mode = 0;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 petal_a : source_color = vec3(0.95, 0.5, 0.62);
uniform vec3 petal_b : source_color = vec3(1.0, 0.92, 0.94);
uniform vec3 heart : source_color = vec3(1.0, 0.8, 0.25);
uniform float wither = 0.0;
uniform float sway = 0.03;
uniform float flash = 0.0;
varying float seed;
varying vec3 lp;

void vertex() {
	lp = CUSTOM0.xyz;
	seed = CUSTOM0.w;
	float t = TIME * 1.7 + seed * 6.28;
	VERTEX += vec3(sin(t), 0.3 * sin(t * 1.9), cos(t * 0.8)) * sway * UV.y;
}

void fragment() {
	vec3 col;
	float a = 1.0;
	vec2 uv = UV;
	if (mode == 0) {
		vec4 tex = texture(atlas, uv);
		a = tex.a;
		col = tex.rgb * tint * (0.8 + 0.4 * seed);
	} else if (mode == 1) {
		float w = 1.0 - uv.y;
		a = step(abs(uv.x - 0.5) * 2.0, w * (0.9 + 0.1 * sin(uv.y * 30.0)));
		col = mix(tint * 0.45, tint * mix(0.95, 1.25, seed), uv.y);
	} else if (mode == 2) {
		// petal: rounded tip, narrow base, soft veins, pale edge
		float x = (uv.x - 0.5) * 2.0;
		float y = uv.y;
		float width = sin(clamp(y, 0.0, 1.0) * 3.14159) * (0.55 + 0.45 * y);
		float notch = smoothstep(0.92, 1.0, y) * smoothstep(0.25, 0.0, abs(x)) * 0.3;
		a = step(abs(x), width) * step(y, 1.0 - notch);
		col = mix(petal_a, petal_b, smoothstep(0.1, 0.95, y) * 0.7 + abs(x) * 0.3);
		col *= 0.9 + 0.1 * sin(x * 30.0);
		col = mix(heart, col, smoothstep(0.0, 0.18, y));
	} else {
		float w = 0.25 + 0.75 * (1.0 - uv.y);
		float leaflet = abs(fract(uv.y * 9.0) - 0.5) * 2.0;
		a = step(abs(uv.x - 0.5) * 2.0, w * mix(0.35, 1.0, leaflet));
		col = mix(tint * 0.5, tint, 1.0 - uv.y * 0.5);
	}
	vec3 dry = vec3(0.42, 0.3, 0.14) * (0.7 + 0.5 * seed);
	col = mix(col, dry, wither);
	// withered plants lose most of their cards
	if (a < 0.5 || seed < wither * 0.65) {
		discard;
	}
	ALBEDO = col;
	BACKLIGHT = col * 0.6;
	ROUGHNESS = 0.7;
	SPECULAR = 0.25;
	EMISSION = (mode == 2 ? heart * 0.15 * (1.0 - uv.y) : vec3(0.0)) + vec3(1.0) * flash;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
