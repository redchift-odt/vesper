shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Canvas, wool and painted cloth of the camp: photographed weave, natural dyes, sewn seams,
// rain stains, and light passing through from behind. COLOR (camp_models.py): r = layer,
// g = occlusion, b = how freely the cloth flutters, a = dye. UV in metres along the threads
// (the blanket and the painted signs use their own 0..1 space).
const vec3 DYES[8] = {
	vec3(0.300, 0.248, 0.168), vec3(0.265, 0.088, 0.058), vec3(0.085, 0.115, 0.155), vec3(0.330, 0.205, 0.085),
	vec3(0.150, 0.158, 0.080), vec3(0.340, 0.292, 0.208), vec3(0.23, 0.13, 0.075), vec3(0.06, 0.055, 0.05)
};
uniform sampler2DArray fabrics : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray weaves : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform float wind = 1.0;
varying flat int layer;
varying flat int dye;
varying float ao;
varying vec3 wp;
varying float low;

void vertex() {
	layer = clamp(int(COLOR.r * 255.0) / 8, 0, 7);
	dye = clamp(int(COLOR.a * 255.0) / 8, 0, 7);
	ao = COLOR.g;
	low = VERTEX.y;
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float k = COLOR.b * COLOR.b * wind;
	float gust = 0.6 + 0.4 * sin(TIME * 0.43 + p.x * 0.05);
	float wave = sin(TIME * 2.3 + p.x * 1.7 + p.y * 2.1) + 0.5 * sin(TIME * 5.1 - p.y * 4.3 + p.z * 3.0);
	VERTEX += NORMAL * wave * 0.055 * k * gust + (inverse(MODEL_MATRIX) * vec4(0.8, 0.0, -0.6, 0.0)).xyz * k * gust * 0.14;
	wp = p;
}

void fragment() {
	float size = layer == 2 ? 0.55 : (layer == 3 ? 0.6 : 1.0);
	vec4 scan = texture(fabrics, vec3(UV / size, float(layer)));
	vec3 r = texture(weaves, vec3(UV / (layer >= 5 ? 0.12 : size), float(layer))).rgb;
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL;
	vec4 spots = texture(weather, wp.xz * 0.21 + vec2(wp.y * 0.17, wp.y * 0.09));
	vec4 fine = texture(weather, wp.zy * 0.7 + wp.x * 0.5);
	vec3 col = scan.rgb;
	if (layer == 2 || layer == 3) {
		col = DYES[dye] * scan.g / 0.47;
		// Sun-bleached in places, darker where the rain has run and near the ground.
		col = mix(col, vec3(dot(col, vec3(0.34))) * vec3(1.35, 1.27, 1.1), smoothstep(0.45, 0.9, spots.r) * 0.3);
		col *= mix(1.0, 0.62, smoothstep(0.45, 0.8, spots.b * 0.65 + fine.g * 0.35));
		// Tide marks of old showers, a damp and greening foot.
		float ring = abs(fine.r * 0.6 + spots.g * 0.4 - 0.52);
		col *= mix(vec3(0.66, 0.60, 0.50), vec3(1.0), smoothstep(0.0, 0.035, ring) * 0.55 + 0.45);
		float damp = layer == 2 ? 1.0 - smoothstep(0.05, 0.95, low + (fine.b - 0.5) * 0.7) : 0.0;
		col = mix(col, col * vec3(0.44, 0.47, 0.33), damp * 0.85);
	}
	if (layer == 3) {
		// Blankets are woven with a few pale and dark bands, crossed by thinner ones.
		float t = fract(UV.y / 0.74 + 0.31);
		col = mix(col, DYES[5] * scan.g / 0.47, step(0.08, t) * step(t, 0.17) + step(0.20, t) * step(t, 0.23));
		col = mix(col, DYES[7] * scan.g / 0.30, step(0.25, t) * step(t, 0.30));
		float s = fract(UV.x / 0.42 + 0.12);
		col = mix(col, DYES[5] * scan.g / 0.47, 0.55 * step(0.10, s) * step(s, 0.19));
		col = mix(col, DYES[7] * scan.g / 0.30, 0.55 * step(0.24, s) * step(s, 0.38));
	}
	if (layer == 2) {
		// Flat-felled seams every 1.45 m, with stitches.
		float s = abs(fract(UV.x / 1.45 + 0.5) - 0.5) * 1.45;
		col *= 1.0 - 0.32 * (1.0 - smoothstep(0.004, 0.010, abs(s - 0.018)));
		col *= 1.0 - 0.30 * step(0.5, fract(UV.y * 90.0)) * (1.0 - smoothstep(0.0015, 0.003, abs(s - 0.026)));
	}
	vec3 nm = vec3(r.xy * 2.0 - 1.0, 0.0);
	nm.xy *= 0.8;
	nm.z = sqrt(max(0.05, 1.0 - dot(nm.xy, nm.xy)));
	ALBEDO = clamp(col * mix(0.72, 1.0, ao), vec3(0.015), vec3(0.42));
	NORMAL = normalize(TANGENT * nm.x + BINORMAL * nm.y + n * nm.z);
	ROUGHNESS = 0.94;
	SPECULAR = 0.12;
	AO = ao;
	AO_LIGHT_AFFECT = 0.15;
	// Sunlight filters through the threads; wool and leather keep it out.
	float thin = layer == 2 && dye != 6 ? 0.42 : (layer == 6 ? 0.35 : 0.12);
	BACKLIGHT = pow(ALBEDO, vec3(0.8)) * vec3(1.0, 0.86, 0.66) * thin;
}
