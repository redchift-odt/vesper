shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Linen, wool, felt, sails, awnings and washing of the village: seen from both sides, crossed by the light.
// COLOR.b = how freely the cloth moves (0 = pinned).
#include "res://friches/sites/refuge/village.gdshaderinc"
uniform float wind = 1.0;
varying flat int layer;
varying flat int pick;
varying float ao;
varying vec3 wp;
varying vec3 wn;

void vertex() {
	layer = clamp(int(COLOR.r * 255.0) / 8, 0, LAYERS - 1);
	pick = clamp(int(COLOR.a * 255.0) / 8, 0, 31);
	if (pick == OWN) {
		pick = clamp(int(INSTANCE_CUSTOM.r * 255.0 + 0.5) / 8, 0, 30);
	}
	ao = COLOR.g;
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float k = COLOR.b * COLOR.b * wind;
	float gust = 0.55 + 0.45 * sin(TIME * 0.41 + p.x * 0.07 + p.z * 0.05);
	float wave = sin(TIME * 2.2 + p.x * 1.6 + p.y * 2.3 + p.z * 1.1) + 0.45 * sin(TIME * 4.7 - p.y * 4.1 + p.z * 2.7);
	VERTEX += NORMAL * wave * 0.05 * k * gust;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL;
	Skin s = read_skin(layer, pick, UV, 0.45);
	vec3 col = s.color;
	if (layer == 12) {
		col *= 0.72;
	} else if (layer == 15) {
		// Awnings and sails are sewn in strips.
		float seam = abs(fract(UV.x / 0.9) - 0.5) * 0.9;
		col *= 0.80 - 0.25 * smoothstep(0.442, 0.449, seam);
	}
	col = mix(col, dot(col, vec3(0.33)) * vec3(1.05, 1.0, 0.9), age * 0.35);
	vec4 spots = texture(weather, wp.xz * 0.23 + wp.y * 0.17);
	col *= mix(0.78, 1.1, spots.r);
	vec3 bump = lift(s.bump * 0.8, TANGENT, BINORMAL, n);
	ALBEDO = clamp(col * mix(0.7, 1.0, ao), vec3(0.012), vec3(0.6));
	NORMAL = bump;
	ROUGHNESS = 0.93;
	SPECULAR = 0.15;
	AO = ao;
	AO_LIGHT_AFFECT = 0.15;
	float thin = layer == 15 ? 0.45 : (layer == 16 || layer == 17 ? 0.3 : 0.12);
	BACKLIGHT = pow(ALBEDO, vec3(0.8)) * vec3(1.0, 0.88, 0.68) * thin;
	vec3 w = FRONT_FACING ? wn : -wn;
	EMISSION = lantern_glow(wp, w, ALBEDO, ao) + lantern_glow(wp, -w, ALBEDO, ao) * thin;
}
