shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Earth turned over by a great beast: a low mound that follows the land, with its footprints pressed in it
// (nest = 0, sheet made by outputs/Blender/friches/pistes.py), the bowl where it slept (nest = 1), or a clod
// fallen from its back (nest = 2).
#include "res://friches/noise.gdshaderinc"
#include "res://friches/relief.gdshaderinc"
global uniform float wet;
uniform sampler2D sheet : filter_linear_mipmap_anisotropic, repeat_disable;     // normal x, normal y, height
uniform sampler2D soil : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D soil_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float span = 3.4;
uniform float deep = 0.21;
uniform float nest = 0.0;
uniform float tile = 0.62;
uniform vec3 tint = vec3(1.0);
varying vec2 at;
varying vec3 wp;
varying float edge;

float bowl(float r, float a, float n) {
	float rim = exp(-pow((r - 0.66) / (0.17 + 0.03 * sin(a * 3.0)), 2.0)) * (0.30 + 0.16 * n + 0.05 * sin(a * 5.0 + 1.0));
	return rim + 0.02;
}

void vertex() {
	at = VERTEX.xz + 0.5;
	wp = (MODEL_MATRIX * vec4(VERTEX.xz * span, 0.0, 1.0).xzyw).xyz;
	vec2 q = VERTEX.xz * 2.0;
	float n = vnoise(wp.xz * 1.9) * 0.65 + vnoise(wp.xz * 5.3) * 0.35 - 0.5;
	float r = length(q * vec2(1.0, 0.94));
	edge = 1.0 - smoothstep(0.50, 0.97, r + n * 0.42 + 0.10 * (vnoise(wp.xz * 13.0) - 0.5));
	// The land under it cannot be dug: the prints stop just above, and the earth around them stands up.
	float up = max(0.066 + (textureLod(sheet, at, 0.0).b - 0.5) * deep * 0.82, 0.008);
	if (nest > 1.5) {
		r = length(q) + n * 0.35;
		edge = 1.0 - smoothstep(0.80, 0.98, r);
		up = 0.40 * sqrt(max(1.0 - r * r, 0.0)) + 0.07 * n + 0.03;
	} else if (nest > 0.5) {
		r = length(q);
		edge = 1.0 - smoothstep(0.80, 0.99, r + n * 0.12);
		up = bowl(r, atan(q.y, q.x), n + 0.5) + 0.03 * vnoise(wp.xz * 9.0);
	}
	vec3 p = vec3(wp.x, land_height(wp.xz) + mix(-0.10, up, edge), wp.z);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
	wp = p;
}

void fragment() {
	vec3 s = texture(sheet, at).rgb;
	vec3 n = vec3(0.0, 1.0, 0.0);
	float low = 0.0;
	if (nest < 0.5) {
		n = vec3(s.r * 2.0 - 1.0, 0.0, 1.0 - s.g * 2.0) * smoothstep(0.0, 0.5, edge);
		n.y = sqrt(max(1.0 - dot(n.xz, n.xz), 0.04));
		low = smoothstep(0.47, 0.22, s.b);
	} else {
		vec3 dx = dFdx(wp), dz = dFdy(wp);
		n = normalize(cross(dx, dz));
		n *= n.y < 0.0 ? -1.0 : 1.0;
	}
	if (nest < 0.5) {
		n = mat3(MODEL_MATRIX) * n;
		vec3 g = land_normal(wp.xz, 0.0);
		n.xz += g.xz / max(g.y, 0.2) * n.y;
	}
	vec2 uv = wp.xz * tile;
	vec3 d = texture(soil_n, uv).xyz * 2.0 - 1.0;
	n.xz += vec2(d.x, -d.y) * 0.75;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(n), 0.0)).xyz);
	vec3 c = texture(soil, uv).rgb * tint;
	float patchy = vnoise(wp.xz * 2.7) * 0.6 + vnoise(wp.xz * 11.0) * 0.4;
	c *= mix(0.78, 1.18, patchy);
	c *= mix(1.0, 0.50, low) * mix(1.0, 1.35, smoothstep(0.60, 0.74, s.b) * (1.0 - nest));                                  // freshly pressed: darker, damp, a little shine
	ALBEDO = c * (1.0 - 0.35 * wet);
	ROUGHNESS = clamp(0.96 - 0.50 * low - 0.35 * wet, 0.2, 1.0);
	SPECULAR = 0.4;
	AO = mix(1.0, 0.55, low);
	AO_LIGHT_AFFECT = 0.4;
}
