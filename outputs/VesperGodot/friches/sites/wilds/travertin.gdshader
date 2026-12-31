shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Stone laid down by a hot spring, one skin a year: thin bands, orange where the water runs, a green line at
// the brim, pale mud under the water. COLOR: r how much water runs over it, g occlusion, b inside a basin,
// a share of the drop. UV in metres (around, down).
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform sampler2D moss : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
global uniform float wet;
varying vec3 wp;
varying vec3 wn;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

// From the three sides: nothing is stretched on a steep wall.
vec4 around(vec3 p, vec3 k) {
	return texture(weather, p.zy) * k.x + texture(weather, p.xz) * k.y + texture(weather, p.xy) * k.z;
}

float grain(vec2 uv) {
	return texture(weather, uv * vec2(0.55, 1.3)).r * 0.45 + texture(weather, uv * vec2(1.9, 3.1)).b * 0.35 + texture(weather, uv * vec2(6.1, 7.3)).a * 0.20;
}

void fragment() {
	vec3 n = normalize(wn);
	vec3 k = pow(max(abs(n), vec3(0.001)), vec3(5.0));
	k /= k.x + k.y + k.z;
	vec4 wide = around(wp * 0.13, k);
	vec4 near = around(wp * 0.71, k);
	float flat_up = smoothstep(0.55, 0.92, wn.y);
	// Bands follow the height, bent by the seasons.
	float h = wp.y * 3.1 + (near.r - 0.5) * 0.30 + (wide.b - 0.5) * 0.9;
	float band = texture(weather, vec2(h * 0.37, wide.r * 0.2 + 0.13)).b;
	float thin = texture(weather, vec2(h * 2.3, UV.x * 0.06)).r;
	vec3 cream = mix(vec3(0.190, 0.136, 0.078), vec3(0.330, 0.258, 0.160), smoothstep(0.25, 0.75, band * 0.6 + thin * 0.4));
	vec3 ochre = mix(vec3(0.205, 0.082, 0.022), vec3(0.330, 0.165, 0.050), near.b);
	float run = COLOR.r * (1.0 - COLOR.b);
	float streak = texture(weather, vec2(UV.x * 1.4, UV.y * 0.16)).g;
	float hot = smoothstep(0.30, 0.75, run * 0.85 + streak * 0.45 - 0.18);
	vec3 col = mix(cream, ochre, hot * 0.85);
	col = mix(col, vec3(0.210, 0.050, 0.014), smoothstep(0.62, 0.80, run * 0.5 + near.r * 0.6) * 0.55);
	// Dry sides go grey and mossy.
	float dry = (1.0 - smoothstep(0.05, 0.35, run)) * (1.0 - COLOR.b);
	col = mix(col, vec3(0.128, 0.114, 0.086) * mix(0.75, 1.2, thin), dry * smoothstep(0.35, 0.7, wide.g * 0.7 + COLOR.a * 0.4) * 0.62);
	vec3 green = texture(moss, wp.zy * 0.8).rgb * k.x + texture(moss, wp.xz * 0.8).rgb * k.y + texture(moss, wp.xy * 0.8).rgb * k.z;
	col = mix(col, green, dry * 0.85 * smoothstep(0.50, 0.82, near.b * 0.55 + wide.r * 0.4 + 0.12 * wn.y + 0.10 * COLOR.a));
	// Inside: pale mud, a rim of algae.
	vec3 mud = mix(vec3(0.20, 0.195, 0.135), vec3(0.29, 0.275, 0.195), near.r * 0.6 + thin * 0.3);
	mud = mix(mud, vec3(0.16, 0.20, 0.05), smoothstep(0.50, 0.80, near.g * 0.6 + wide.b * 0.4) * 0.35);
	col = mix(col, mud, smoothstep(0.5, 0.95, COLOR.b));
	// The finest relief, on the side that faces us most.
	vec3 ax = k.x > max(k.y, k.z) ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
	vec3 ay = k.y > max(k.x, k.z) ? vec3(0.0, 0.0, 1.0) : vec3(0.0, 1.0, 0.0);
	vec2 q = vec2(dot(wp, ax), dot(wp, ay));
	float grit = grain(q);
	col *= mix(0.74, 1.16, grit) * mix(0.62, 1.0, smoothstep(0.1, 0.8, COLOR.g));
	ALBEDO = col;
	vec2 e = vec2(0.012, 0.0);
	vec2 slope = vec2(grain(q + e.xy) - grit, grain(q + e.yx) - grit) / e.x;
	vec3 tilt = ax * slope.x + ay * slope.y;
	NORMAL = normalize(NORMAL - mat3(VIEW_MATRIX) * (tilt - n * dot(tilt, n)) * 0.022);
	float shine = max(run, 0.75 * smoothstep(0.35, 0.45, COLOR.b));
	ROUGHNESS = mix(mix(0.92, 0.42, wet * flat_up), 0.20 + 0.18 * near.g, smoothstep(0.15, 0.6, shine));
	SPECULAR = mix(0.25, 0.5, shine);
	AO = mix(0.5, 1.0, COLOR.g);
	AO_LIGHT_AFFECT = 0.2;
}
