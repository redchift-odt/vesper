shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Leaves and petals of the window boxes, the kitchen gardens and the orangery: every leaf is modelled.
// COLOR: r = kind (0-3 leaf, 8 petal, 9 heart, 10 fruit), g = shade, b = sway, a = tint.
#include "res://friches/sites/refuge/village.gdshaderinc"
varying flat int kind;
varying flat int pick;
varying float shade;
varying vec3 wp;
varying vec3 wn;

void vertex() {
	kind = int(COLOR.r * 255.0) / 8;
	pick = clamp(int(COLOR.a * 255.0) / 8, 0, 31);
	if (pick == OWN) {
		pick = clamp(int(INSTANCE_CUSTOM.r * 255.0 + 0.5) / 8, 0, 30);
	}
	shade = COLOR.g;
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float gust = 0.5 + 0.5 * sin(TIME * 0.5 + p.x * 0.11 + p.z * 0.07);
	VERTEX += vec3(sin(TIME * 2.1 + p.x * 3.0 + p.y * 2.0), 0.35 * sin(TIME * 2.7 + p.z * 4.0), cos(TIME * 1.8 + p.z * 3.0)) * COLOR.b * 0.05 * (0.4 + gust);
	wp = p;
	wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL;
	vec3 col = TINTS[pick];
	float shut = clamp(shade, 0.0, 1.0);
	float grain = texture(weather, wp.xz * 1.7 + wp.y).r;
	if (kind < 8) {
		float vein = 1.0 - smoothstep(0.0, 0.07, abs(UV.x - 0.5));
		col = mix(col * vec3(0.55, 0.62, 0.45), col * vec3(1.25, 1.2, 0.8), 0.25 + 0.25 * float(kind)) * mix(0.8, 1.2, grain);
		col = mix(col, col * 1.5, vein * 0.4);
	} else if (kind == 8) {
		col = mix(col * 0.55, col * 1.25, smoothstep(0.0, 0.9, UV.y)) * mix(0.9, 1.1, grain);
	}
	else if (kind == 11) {
		// Lilac: every floret its own shade, buds darker.
		float own = fract(sin(dot(floor(wp * 27.0), vec3(12.9, 78.2, 37.7))) * 4375.5);
		col = pick == CHALK ? mix(vec3(0.42, 0.42, 0.33), vec3(0.62, 0.60, 0.54), own) : mix(vec3(0.155, 0.075, 0.27), vec3(0.42, 0.30, 0.56), own * own + 0.25 * UV.y);
	}
	ALBEDO = clamp(col * mix(0.45, 1.0, shut), vec3(0.01), vec3(0.62));
	NORMAL = n;
	ROUGHNESS = kind == 10 ? 0.38 : 0.62;
	SPECULAR = 0.3;
	AO = shut;
	AO_LIGHT_AFFECT = 0.3;
	BACKLIGHT = kind == 10 ? vec3(0.0) : col * vec3(0.40, 0.44, 0.16);
	EMISSION = lantern_glow(wp, wn, ALBEDO, shut) + lantern_glow(wp, -wn, ALBEDO, shut) * 0.5;
}
