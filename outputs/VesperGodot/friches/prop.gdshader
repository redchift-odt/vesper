shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Scanned objects left outside: the photographed colour and relief, plus what the years add
// everywhere in the valley, dust and moss on whatever faces the sky, streaks, a wet foot near
// the water.
uniform sampler2D scan : source_color, filter_linear_mipmap_anisotropic, repeat_enable;   // alpha = metal
uniform sampler2D relief : filter_linear_mipmap_anisotropic, repeat_enable;                // nx, ny, roughness
uniform sampler2DArray scans : source_color, filter_linear_mipmap, repeat_enable;          // layer 15 = moss
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform float moss = 0.6;
uniform float gain = 0.85;
uniform vec3 wash : source_color = vec3(1.0);
uniform float water_level = -1.6;
varying vec3 wp;
varying vec3 up_view;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	up_view = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
}

void fragment() {
	vec4 base = texture(scan, UV);
	vec3 r = texture(relief, UV).rgb;
	vec3 col = base.rgb * wash * gain;
	vec3 n = NORMAL;
	float metal = base.a;
	vec3 nm = vec3(r.xy * 2.0 - 1.0, 0.0);
	nm.z = sqrt(max(0.05, 1.0 - dot(nm.xy, nm.xy)));
	vec3 bump = normalize(TANGENT * nm.x + BINORMAL * nm.y + n * nm.z);
	float rough = r.b;
	vec4 spots = texture(weather, wp.xz * 0.33 + wp.y * 0.21);
	float up = dot(bump, up_view);
	float bed = smoothstep(0.45, 0.85, up + (spots.r - 0.5) * 0.9 - 0.12) * moss;
	if (bed > 0.01) {
		vec4 green = texture(scans, vec3(wp.xz / 1.1, 15.0));
		float k = smoothstep(0.2, 0.6, bed + (green.a - 0.5) * 0.4);
		vec3 hue = mix(vec3(0.105, 0.118, 0.046), vec3(0.16, 0.145, 0.082), smoothstep(0.35, 0.75, spots.g));
		col = mix(col, hue * dot(green.rgb, vec3(0.33)) / 0.062 * 0.8, k);
		bump = normalize(mix(bump, n, k * 0.6));
		rough = mix(rough, 0.95, k);
		metal *= 1.0 - k;
	}
	float wet = 1.0 - smoothstep(0.0, 0.5, wp.y - water_level);
	col *= mix(1.0, 0.5, wet);
	ALBEDO = clamp(col, vec3(0.012), vec3(0.65));
	NORMAL = bump;
	ROUGHNESS = mix(clamp(rough, 0.28, 1.0), 0.25, wet * 0.6);
	METALLIC = metal;
	SPECULAR = 0.4;
}
