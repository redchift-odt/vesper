shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Logs, boards, rope and iron left in the rain for years: same scans and same COLOR as the camp's
// timber (r = layer, g = occlusion, b = wear, a = dye), but silvered by the sun, blackened in the
// joints, green where the water stays. UV in metres, v along the grain.
uniform sampler2DArray fabrics : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray weaves : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;      // r wide clouds, g streaks along v, b patches, a grain
uniform sampler2D moss : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float age = 1.0;
instance uniform float mossy : instance_index(1) = 1.0;       // same slot as in ruin.gdshader
global uniform float wet;
varying flat int layer;
varying flat int dye;
varying float ao;
varying float wear;
varying vec3 wp;
varying vec3 wn;

void vertex() {
	layer = clamp(int(COLOR.r * 255.0) / 8, 0, 7);
	dye = clamp(int(COLOR.a * 255.0) / 8, 0, 7);
	ao = COLOR.g;
	wear = COLOR.b;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	float size = layer == 0 ? 0.75 : (layer == 1 ? 1.6 : (layer == 4 ? 1.1 : (layer == 2 ? 0.25 : 0.5)));
	float own = fract(wear * 40.0);
	vec2 uv = UV / size + vec2(floor(wear * 40.0) * 0.137, floor(wear * 40.0) * 0.31);
	vec3 col = texture(fabrics, vec3(uv, float(layer))).rgb;
	vec3 r = texture(weaves, vec3(uv, float(layer))).rgb;
	vec4 spots = texture(weather, wp.xz * 0.21 + wp.y * vec2(0.13, 0.19));
	vec4 fine = texture(weather, wp.xz * 1.1 + wp.y * vec2(0.83, 0.61));
	vec4 grain = texture(weather, vec2(UV.x * 1.9 + own * 3.0, UV.y * 0.16));
	float lum = dot(col, vec3(0.3, 0.55, 0.15));
	float sky = wn.y;
	if (layer == 2) {
		col *= dye == 3 ? vec3(0.42, 0.33, 0.20) : vec3(0.16, 0.09, 0.05);     // rope, leather
	} else if (layer == 7) {
		col = mix(vec3(lum) * 0.8, col, 0.45);
		col = mix(col, vec3(0.13, 0.055, 0.025) * mix(0.6, 1.5, fine.b), smoothstep(0.35, 0.7, spots.b * 0.6 + fine.b * 0.4) * age);
	} else if (dye == 7) {
		col *= 0.16;       // charred
	} else {
		float grey = clamp(0.68 + (sky > 0.0 ? 0.20 : 0.06) * sky + (own - 0.5) * 0.30 + (spots.r - 0.5) * 0.4, 0.25, 0.94) * age;
		if (layer == 4) {
			grey *= 0.45;
		}
		vec3 silver = vec3(0.98, 0.95, 0.88) * pow(max(lum, 0.0), 1.15) * 1.02;
		col = mix(mix(vec3(lum), col, 0.50) * vec3(0.84, 0.77, 0.69), silver, grey);
		col *= 0.74 + 0.42 * fract(own * 7.3);
		col *= mix(1.0, 0.50, smoothstep(0.52, 0.85, grain.g) * 0.75 * age);          // black fibres
		col *= mix(0.58, 1.0, smoothstep(0.12, 0.80, ao));
	}
	vec3 nm = vec3((r.xy * 2.0 - 1.0) * 1.2, 0.0);
	nm.z = sqrt(max(0.05, 1.0 - dot(nm.xy, nm.xy)));
	vec3 bump = normalize(TANGENT * nm.x + BINORMAL * nm.y + NORMAL * nm.z);
	float m = 0.0;
	if (layer != 2 && dye != 7) {
		float damp = sky * 0.55 + (spots.b - 0.5) * 1.5 + (1.0 - ao) * 0.45 + (fine.b - 0.5) * 0.7 - (layer == 7 ? 0.5 : 0.0);
		m = smoothstep(0.66, 0.84, damp * mossy) * age;
		vec3 g = texture(moss, wp.xz / 0.8 + wp.y * vec2(0.7, 0.9)).rgb * 0.55 * mix(vec3(0.7, 0.74, 0.62), vec3(1.05, 0.98, 0.7), fine.r);
		g = mix(vec3(dot(g, vec3(0.3, 0.55, 0.15))), g, 0.78);
		col = mix(col, g, m * 0.9);
	}
	col *= mix(1.0, 0.58, wet * step(-0.3, sky));
	ALBEDO = clamp(col, vec3(0.010), vec3(0.55));
	NORMAL = bump;
	ROUGHNESS = mix(layer == 7 ? clamp(r.b * 0.8, 0.35, 0.85) : clamp(r.b + 0.1, 0.65, 1.0), 0.35, wet * 0.6 * (1.0 - m));
	METALLIC = layer == 7 ? 0.5 : 0.0;
	SPECULAR = 0.3;
	AO = ao;
	AO_LIGHT_AFFECT = 0.25;
}
