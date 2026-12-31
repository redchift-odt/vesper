shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Writings of the abandoned places: enamel plates, slates, registers. COLOR.b = 1 in a room. Alpha = cut-out.
uniform sampler2D photo : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
#include "res://friches/sites/refuge/village.gdshaderinc"
varying vec3 wp;
varying vec3 wn;
varying float room;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	room = COLOR.b;
}

void fragment() {
	vec4 base = texture(photo, UV);
	if (base.a < 0.5) {
		discard;
	}
	vec4 years = texture(weather, vec2(wp.x + wp.z, wp.y) * 0.31);
	vec3 col = base.rgb * mix(0.72, 1.0, years.b);
	col = mix(col, vec3(0.10, 0.115, 0.06), smoothstep(0.66, 0.9, years.r * 0.7 + years.g * 0.35) * 0.5 * (1.0 - room));
	ALBEDO = clamp(col, vec3(0.012), vec3(0.62));
	ROUGHNESS = mix(0.42, 0.8, max(years.g, room * 0.8)) * mix(1.0, 0.6, wet * (1.0 - room));
	SPECULAR = 0.4;
	AO = mix(1.0, 0.45, room);
	AO_LIGHT_AFFECT = 0.0;
	vec3 fill = ALBEDO * vec3(0.92, 1.0, 1.08) * (0.24 * room * (1.0 - night));
	EMISSION = lantern_glow(wp, wn, ALBEDO, 1.0) + fill;
}
