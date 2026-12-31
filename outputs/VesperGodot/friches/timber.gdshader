shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Peeled trunks, sawn boards, bark, leather and forged iron of the camp. COLOR as in ruinlib.py
// (r = layer, g = occlusion, b = wear, a = dye). UV in metres, v along the grain.
uniform sampler2DArray fabrics : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray weaves : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
varying flat int layer;
varying flat int dye;
varying float ao;
varying float wear;
varying vec3 wp;

void vertex() {
	layer = clamp(int(COLOR.r * 255.0) / 8, 0, 7);
	dye = clamp(int(COLOR.a * 255.0) / 8, 0, 7);
	ao = COLOR.g;
	wear = COLOR.b;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float size = layer == 0 ? 0.75 : (layer == 1 ? 1.6 : (layer == 4 ? 1.1 : (layer == 2 ? 0.25 : 0.5)));
	vec2 uv = UV / size + vec2(floor(wear * 40.0) * 0.137, 0.0);
	vec3 col = texture(fabrics, vec3(uv, float(layer))).rgb;
	vec3 r = texture(weaves, vec3(uv, float(layer))).rgb;
	vec4 spots = texture(weather, wp.xz * 0.35 + wp.y * 0.27);
	if (layer == 2) {
		col *= dye == 3 ? vec3(0.42, 0.33, 0.20) : vec3(0.16, 0.09, 0.05);     // rope, leather
	} else if (layer == 7) {
		col = mix(vec3(dot(col, vec3(0.33))) * 0.8, col, 0.45);
	} else {
		col *= 0.82 + 0.36 * fract(wear * 13.7);
		col *= mix(1.0, 0.7, smoothstep(0.5, 0.9, spots.r));
		if (dye == 7) {
			col *= 0.16;       // charred
		}
	}
	float metal = layer == 7 ? 0.75 : 0.0;
	vec3 nm = vec3(r.xy * 2.0 - 1.0, 0.0);
	nm.z = sqrt(max(0.05, 1.0 - dot(nm.xy, nm.xy)));
	ALBEDO = clamp(col * mix(0.6, 1.0, ao), vec3(0.012), vec3(0.6));
	NORMAL = normalize(TANGENT * nm.x + BINORMAL * nm.y + NORMAL * nm.z);
	ROUGHNESS = layer == 7 ? clamp(r.b * 0.8, 0.3, 0.8) : clamp(r.b + 0.1, 0.6, 1.0);
	METALLIC = metal;
	SPECULAR = 0.35;
	AO = ao;
	AO_LIGHT_AFFECT = 0.2;
}
