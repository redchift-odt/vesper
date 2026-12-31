shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Glazed tiles, one instance each. INSTANCE_CUSTOM: r = tint (index * 8 / 255), g = tone, b = moss, a = glaze.
#include "res://friches/sites/refuge/village.gdshaderinc"
varying flat vec4 own;
varying vec3 wp;
varying vec3 wn;
varying float ao;

void vertex() {
	own = INSTANCE_CUSTOM;
	ao = COLOR.g;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
}

void fragment() {
	int pick = clamp(int(own.r * 255.0 + 0.5) / 8, 0, 30);
	vec2 m = UV * 0.24 + own.gb * 7.0;
	vec4 scan = texture(scans, vec3(m, 0.0));
	vec3 relief = texture(reliefs, vec3(m, 0.0)).rgb;
	vec3 col = TINTS[pick] * mix(0.52, 0.98, own.g) * mix(0.82, 1.10, scan.a);
	// Glaze pools at the rounded end and wears off the shoulders.
	float worn = smoothstep(0.70, 1.0, texture(weather, wp.xz * 0.9 + own.g).b * 0.7 + (1.0 - own.a) * 0.5);
	col = mix(col, dot(col, vec3(0.33)) * vec3(1.15, 0.95, 0.78), worn * 0.45);
	col = mix(col, mix(vec3(dot(col, vec3(0.33))), col, 0.62) * 0.80, age);          // nobody glazes them again
	// Soot and rain have drawn long shades down the slopes.
	vec4 years = texture(weather, vec2(wp.x + wp.z, wp.y * 0.35) * 0.045);
	col *= mix(0.72, 1.10, years.g);
	float moss = smoothstep(0.55, 0.9, own.b * 0.55 + texture(weather, wp.xz * 0.06).r * 0.5 + (1.0 - UV.y) * 0.25 - 0.08 + age * 0.06);
	// Lichen: pale rounds, and a few of rust.
	float spots = texture(weather, wp.xz * 0.55 + wp.y * 0.21).b * 0.7 + texture(weather, wp.xz * 2.3).g * 0.35;
	col = mix(col, mix(vec3(0.30, 0.31, 0.25), vec3(0.36, 0.20, 0.07), step(0.62, fract(own.g * 9.0))), smoothstep(0.62, 0.74, spots) * age * 0.55);
	vec4 green = texture(scans, vec3(wp.xz / 0.9 + wp.y * 0.3, 19.0));
	col = mix(col, vec3(0.13, 0.135, 0.055) * dot(green.rgb, vec3(0.33)) / 0.062, moss * 0.85);
	vec3 bump = lift(vec3((relief.xy * 2.0 - 1.0) * 0.5, 0.0), TANGENT, BINORMAL, FRONT_FACING ? normalize(NORMAL) : -normalize(NORMAL));
	ALBEDO = clamp(col, vec3(0.012), vec3(0.6));
	NORMAL = bump;
	ROUGHNESS = mix(mix(0.68, 0.40, own.a * (1.0 - worn)), 0.95, moss) * mix(1.0, 0.55, wet);
	SPECULAR = 0.35;
	AO = ao * mix(0.55, 1.0, smoothstep(0.0, 0.45, UV.y));
	AO_LIGHT_AFFECT = 0.35;
	EMISSION = lantern_glow(wp, wn, ALBEDO, ao) + lantern_shine(wp, normalize((INV_VIEW_MATRIX * vec4(bump, 0.0)).xyz), normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz), ROUGHNESS, vec3(0.05));
}
