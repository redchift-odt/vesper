shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Scanned objects of daily life, clean and cared for, lit by the lanterns of the village.
uniform sampler2D photo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;   // alpha = metal, or cut-out
uniform sampler2D grain : filter_linear_mipmap_anisotropic, repeat_enable;                // nx, ny, roughness
uniform float gain = 0.85;
uniform vec3 wash : source_color = vec3(1.0);
#include "res://friches/sites/refuge/village.gdshaderinc"
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 base = texture(photo, UV);
	vec3 r = texture(grain, UV).rgb;
	vec3 bump = lift(vec3(r.xy * 2.0 - 1.0, 0.0), TANGENT, BINORMAL, normalize(NORMAL));
	ALBEDO = clamp(base.rgb * wash * gain, vec3(0.012), vec3(0.65));
	NORMAL = bump;
	ROUGHNESS = clamp(r.b, 0.2, 1.0);
	METALLIC = base.a;
	SPECULAR = 0.4;
	AO = mix(1.0, 0.45, indoor);
	AO_LIGHT_AFFECT = 0.0;
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(bump, 0.0)).xyz);
	EMISSION = lantern_glow(wp, n, ALBEDO * (1.0 - METALLIC * 0.6), 1.0) + lantern_shine(wp, n, normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz), ROUGHNESS, mix(vec3(0.04), ALBEDO, METALLIC));
}
