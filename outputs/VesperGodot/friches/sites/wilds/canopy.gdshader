shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;
// Masses of leaves of the giant trees (sprays cut from scans). COLOR: r light reaching the heart of
// the bough, g how far the wind carries it, b random per spray, a tip of the spray.
#include "res://friches/noise.gdshaderinc"
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D atlas_n : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 tint = vec3(1.0);
uniform vec3 old_leaf = vec3(1.25, 1.05, 0.62);
uniform float variety = 0.4;
uniform float translucency = 0.8;
uniform float bend = 0.3;
uniform float flutter = 0.03;
uniform float cutoff = 0.46;
uniform float relief = 0.8;
uniform vec2 fade_in = vec2(0.0);        // metres: this level appears between x and y
uniform vec2 fade_out = vec2(0.0);       // and leaves between x and y (0 = never)
varying vec3 soft;
varying vec3 tu;
varying vec3 tv;
varying vec3 tone;       // light, random, own
varying float fade;

void vertex() {
	vec3 origin = MODEL_MATRIX[3].xyz;
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float t = TIME;
	float own = hash13(floor(wp * 0.11) + 0.5);
	float gust = 0.25 + 0.75 * smoothstep(0.3, 0.8, vnoise(wp.xz * 0.035 - vec2(0.86, 0.51) * t * 0.35));
	vec3 move = vec3(0.86, 0.1, 0.51) * (gust * 0.8 + 0.2 * sin(t * 0.9 + origin.x * 0.7)) * bend * COLOR.g;
	move += vec3(-0.51, 0.25, 0.86) * sin(t * 0.7 + origin.z + own * 6.0) * bend * 0.35 * COLOR.g;
	float beat = t * (3.0 + COLOR.b * 2.0) + COLOR.b * 40.0 + dot(wp, vec3(2.1, 1.7, 1.3));
	move += vec3(sin(beat), sin(beat * 1.31 + 1.0), cos(beat * 0.87)) * flutter * gust * COLOR.a;
	mat3 basis = mat3(MODEL_MATRIX);
	VERTEX += transpose(basis) * move / max(dot(basis[0], basis[0]), 0.0001);
	soft = normalize((MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	tu = normalize((MODELVIEW_MATRIX * vec4(TANGENT, 0.0)).xyz);
	tv = cross(soft, tu);
	tone = vec3(COLOR.r, COLOR.b, hash13(floor(origin * 1.7) + 0.5));
	fade = 1.0;
	if (!IN_SHADOW_PASS) {
		float d = distance(CAMERA_POSITION_WORLD, origin);
		if (fade_in.y > 0.0) {
			fade *= smoothstep(fade_in.x, mix(fade_in.x, fade_in.y, 0.6), d);
		}
		if (fade_out.y > 0.0) {
			fade *= 1.0 - smoothstep(mix(fade_out.x, fade_out.y, 0.4), fade_out.y, d);
		}
		if (fade <= 0.0) {
			VERTEX = vec3(0.0);
		}
	}
}

void fragment() {
	vec4 c = texture(atlas, UV, -0.6);
	vec2 size = vec2(textureSize(atlas, 0));
	vec2 dx = dFdx(UV * size);
	vec2 dy = dFdy(UV * size);
	float mip = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
	float edge = cutoff - clamp((mip - 2.0) * 0.07, 0.0, 0.26);
	float alpha = clamp((c.a - edge) / max(fwidth(c.a), 0.08) + 0.5, 0.0, 1.0);
	if (fade < 0.999) {
		float grain = hash12(floor(FRAGCOORD.xy) + 0.5);
		alpha *= smoothstep(grain - 0.3, grain + 0.3, fade * 1.6 - 0.3);
	}
	// Cards seen edge-on read as dark streaks: let them go.
	vec3 facet = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	alpha *= smoothstep(0.05, 0.28, abs(dot(facet, VIEW)));
	ALPHA = alpha;
	ALPHA_SCISSOR_THRESHOLD = 0.2;
	vec3 col = c.rgb * tint;
	col *= 0.86 + 0.28 * fract(tone.y * 7.3 + tone.z);
	col = mix(col, col * old_leaf, variety * smoothstep(0.55, 1.0, fract(tone.y * 3.7 + tone.z * 1.9)));
	col *= mix(vec3(0.80, 0.93, 0.90), vec3(1.18, 1.08, 0.84), tone.z);
	col = mix(col, col * mix(vec3(1.0), old_leaf, 0.7), smoothstep(0.86, 0.96, fract(tone.z * 5.7)));      // a bough that turns before the others
	vec3 n = texture(atlas_n, UV).rgb * 2.0 - 1.0;
	float under = smoothstep(0.25, -0.6, dot(normalize(soft), VIEW));
	col *= mix(vec3(1.0), vec3(1.25, 1.45, 1.2), under);
	ALBEDO = col * mix(0.55, 1.0, tone.x);
	BACKLIGHT = col * vec3(0.95, 1.05, 0.52) * translucency * mix(0.25, 1.0, tone.x);
	AO = mix(tone.x, 1.0, 0.25);
	AO_LIGHT_AFFECT = 0.4;
	ROUGHNESS = 0.68;
	SPECULAR = 0.22;
	NORMAL = normalize(soft + (tu * n.x + tv * n.y) * relief);
}
