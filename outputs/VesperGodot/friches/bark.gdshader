shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Scanned bark, with fine furrows added up close and moss on the damp side of trunks and roots.
#include "res://friches/noise.gdshaderinc"
#include "res://friches/sway.gdshaderinc"
global uniform float wet;
uniform sampler2D albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D detail : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D detail_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D moss : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float detail_amount = 0.6;
uniform float mossy = 0.6;
uniform vec3 tint = vec3(1.0);
uniform bool wooded = false;       // stones: thick with moss under the trees, bare elsewhere
uniform sampler2D regions : filter_linear, repeat_disable;
uniform float half_size = 1024.0;
uniform bool projected = false;    // limbs: no usable texture coordinates, the bark is projected in the colour `tint`
uniform float bend = 0.35;
uniform vec2 fade_in = vec2(0.0);
uniform vec2 fade_out = vec2(1000.0, 1001.0);
varying vec3 wp;
varying vec3 lp;
varying vec3 wn;
varying vec3 ln;             // the bark is projected in the axes of the tree, whichever way it is turned
varying float fade;
varying float up;
varying float shade;

void vertex() {
	vec3 origin = MODEL_MATRIX[3].xyz;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float size = length(MODEL_MATRIX[1].xyz);
	lp = VERTEX * size;
	up = wp.y - origin.y;
	shade = wooded ? textureLod(regions, (origin.xz + half_size) / (2.0 * half_size), 0.0).g : 0.0;
	// Same sway as the leaves, so the crown stays on its limbs.
	float t = TIME;
	float own = hash13(floor(origin * 3.0) + 0.5);
	float gust = sway_gust(wp.xz, t);
	vec3 move = sway(origin, own, gust, t, bend, COLOR.g);
	mat3 basis = mat3(MODEL_MATRIX);
	VERTEX += transpose(basis) * move / max(dot(basis[0], basis[0]), 0.0001);
	wn = normalize(basis * NORMAL);
	ln = NORMAL;
	fade = 1.0;
	if (!IN_SHADOW_PASS) {
		float dist = distance(CAMERA_POSITION_WORLD, origin);
		// The next level is complete before this one starts to go: a crown is never seen through both.
		fade = 1.0 - smoothstep(mix(fade_out.x, fade_out.y, 0.45), fade_out.y, dist);
		if (fade_in.y > 0.0) {
			fade *= smoothstep(fade_in.x, mix(fade_in.x, fade_in.y, 0.55), dist);
		}
		if (fade <= 0.0) {
			VERTEX = vec3(0.0);
		}
	} else if (distance(MAIN_CAM_INV_VIEW_MATRIX[3].xyz, origin) > mix(fade_out.x, fade_out.y, 0.5)) {
		VERTEX = vec3(0.0);          // a tree that has become a picture no longer throws its branches on it
	}
}

void fragment() {
	if (fade < 0.999 && fade < hash12(floor(FRAGCOORD.xy) + 0.5)) {
		discard;
	}
	vec3 col = tint;
	vec3 n = vec3(0.5, 0.5, 1.0);
	float near = 1.0 - smoothstep(6.0, 22.0, length(CAMERA_POSITION_WORLD - wp));
	if (projected) {
		vec3 a = abs(ln);
		vec2 uv = (a.y > max(a.x, a.z) ? lp.xz : (a.x > a.z ? lp.zy : lp.xy)) * 1.3;
		col *= clamp(texture(detail, uv).rgb / vec3(0.248, 0.196, 0.151), 0.3, 2.2);
	} else {
		col *= texture(albedo, UV).rgb;
		n = texture(normal_tex, UV).rgb;
	}
	if (!projected && detail_amount * near > 0.01) {
		vec2 uv = (abs(ln.x) > abs(ln.z) ? lp.zy : lp.xy) * vec2(0.9, -0.9);
		vec3 d = texture(detail, uv).rgb;
		col *= mix(1.0, clamp(dot(d, vec3(0.333)) / 0.2, 0.35, 1.7), detail_amount * near);
		n.xy += (texture(detail_n, uv).rg - 0.5) * detail_amount * near;
	}
	// Moss creeps out of the furrows: the dark bark first, thick at the foot and on top of the limbs.
	vec2 side = abs(ln.x) > abs(ln.z) ? lp.zy : lp.xy;
	float patches = fbm2(lp.xz * 1.1 + lp.y * 0.6) + wn.y * 0.26 - wn.x * 0.1;
	float damp = smoothstep(2.4, 0.1, up) * 0.24 + mossy * 0.3 + shade * (0.12 + 0.22 * max(wn.y, 0.0));
	vec4 m = texture(moss, (abs(wn.y) > 0.6 ? lp.xz : side) * 1.3);
	float low = 0.5 - clamp(dot(col, vec3(0.333)) * 5.0, 0.0, 1.0);
	float green = smoothstep(0.74, 0.88, patches + damp + low * 0.16 + (m.a - 0.5) * 0.2 + (vnoise(side * 9.0) - 0.5) * 0.12) * step(0.01, mossy);
	col = mix(col, m.rgb * mix(vec3(0.92, 0.98, 0.76), vec3(0.62, 0.80, 0.52), shade) * (0.65 + 0.9 * m.a), green * 0.85);
	// Bark soaks up the rain, less so under the crown and on the lee side; moss brightens as it swells.
	float soaked = wet * (0.55 + 0.45 * smoothstep(-0.6, 0.6, wn.x * 0.86 + wn.z * -0.2 + wn.y));
	col *= mix(1.0, mix(0.58, 0.92, green), soaked);
	ALBEDO = col;
	ROUGHNESS = mix(0.88, 0.5, soaked * (1.0 - green * 0.6));
	SPECULAR = mix(0.25, 0.4, soaked);
	AO = mix(COLOR.r, 1.0, 0.3) * mix(0.68, 1.0, smoothstep(-0.2, 0.9, up));
	AO_LIGHT_AFFECT = 0.3;
	if (!projected) {
		NORMAL_MAP = n;
		NORMAL_MAP_DEPTH = 1.1 * (1.0 - green * 0.5);
	}
}
