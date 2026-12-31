shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;
// External gills of the Braisard: rows of fine black-red filaments whose tips glow like embers.
// COLOR: r distance from the stalk, g random (or place along the stalk), b 1 on the stalk itself.
#include "res://friches/beast_noise.gdshaderinc"
uniform vec3 root_color : source_color = vec3(0.075, 0.018, 0.016);
uniform vec3 tip_color : source_color = vec3(0.42, 0.075, 0.030);
uniform vec3 ember : source_color = vec3(1.0, 0.27, 0.045);
uniform float glow = 0.5;
uniform float rage = 0.0;
uniform float flash = 0.0;
uniform float dead = 0.0;
uniform float night = 0.0;
uniform float quench = 0.0;         // rain puts the tips out
uniform float furnace = 0.0;        // filled before the breath
uniform float frost = 0.0;
varying float beat;

void vertex() {
	float t = COLOR.r * (1.0 - COLOR.b);
	float ph = COLOR.g * 6.28 + VERTEX.z * 2.3;
	VERTEX += t * t * (0.035 + 0.05 * rage) * vec3(sin(TIME * 1.9 + ph), 0.5 * sin(TIME * 2.7 + ph), cos(TIME * 1.5 + ph));
	beat = 0.62 + 0.38 * sin(TIME * (1.6 + rage * 4.0) - length(VERTEX.xz) * 2.4);      // the blood runs outwards
}

void fragment() {
	float r = COLOR.r;
	float stalk = COLOR.b;
	float a = 1.0;
	float line = 1.0;
	if (stalk < 0.5) {
		// six filaments per card, each with its own length and bend
		float card = floor(UV.x * 8.0) * 13.0 + floor(COLOR.g * 255.0) * 7.0;
		float x = fract(UV.x * 8.0);
		float u = (x + 0.05 * sin(r * 5.0 + COLOR.g * 40.0)) * 6.0;
		float cover = 0.0;
		for (float k = -1.0; k <= 1.0; k += 1.0) {
			float id = floor(u) + k;
			float h1 = bn_hash12(vec2(id + card, 3.7));
			float h2 = bn_hash12(vec2(id + card, 9.1));
			float len = 0.62 + 0.38 * h1;
			float mid = id + 0.5 + (h2 - 0.5) * (0.3 + 1.7 * r * r);
			float w = 0.40 * sqrt(clamp((len - r) / 0.45, 0.0, 1.0));
			cover = max(cover, smoothstep(0.0, 0.16, w - abs(u - mid) + 0.02));
		}
		float web = smoothstep(0.42, 0.16, r + 0.12 * sin(u * 3.1));            // thin skin joins them near the stalk
		a = max(cover, web) * smoothstep(0.30, 0.95, -VERTEX.z);
		line = cover;
	}
	float tip = stalk > 0.5 ? smoothstep(0.55, 1.0, COLOR.g) * 0.6 : r;
	vec3 col = mix(root_color, tip_color, smoothstep(0.05, 0.95, tip)) * mix(0.75, 1.25, COLOR.g) * (0.55 + 0.45 * line);
	col = mix(col, vec3(0.055, 0.045, 0.043), max(quench * 0.8, dead * 0.7) * smoothstep(0.2, 0.8, tip));
	col = mix(col, vec3(0.62, 0.72, 0.78), frost * 0.5);
	ALBEDO = col;
	ALPHA = clamp(a, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.36;
	ALPHA_ANTIALIASING_EDGE = 0.25;
	ALPHA_TEXTURE_COORDINATE = UV * 512.0;
	BACKLIGHT = tip_color * 0.7 * (1.0 - dead);
	ROUGHNESS = 0.42;
	SPECULAR = 0.45;
	float hot = smoothstep(0.45, 1.0, tip) * (glow * (0.55 + 0.9 * night) + rage * 1.7 + furnace * 2.6) * beat;
	EMISSION = ember * hot * (1.0 - quench * 0.9) * (1.0 - dead) + vec3(1.0, 0.9, 0.75) * flash * 0.2;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
