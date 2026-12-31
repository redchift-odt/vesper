shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Ruined masonry built from scanned materials (texture arrays packed by walls.py).
// COLOR (written by ruinlib.py): r = material layer, g = baked occlusion, b = wear (bevels
// and fractures), a = palette index (0 = paint of the building). UV is in metres.
// On top of the base scan: a second scan shows where the coat has fallen, stains and rain
// streaks run down the walls, moss settles on whatever faces the sky, and an old flood has
// left its line on every wall.
const int LAYERS = 19;
// Constant arrays are misread by some AMD drivers: these are functions.
// size in metres, layer underneath, strength of the paint, mean luminance of the scan
vec4 info_of(int k) {
	switch (k) {
		case 0: return vec4(2.6, 4.0, 0.25, 0.225);
		case 1: return vec4(2.7, 3.0, 0.62, 0.43);
		case 2: return vec4(3.6, 17.0, 0.75, 0.47);
		case 3: return vec4(2.6, 17.0, 0.35, 0.24);
		case 4: return vec4(1.3, 14.0, 0.0, 0.26);
		case 5: return vec4(2.3, 4.0, 0.2, 0.21);
		case 6: return vec4(2.2, 2.0, 0.8, 0.155);
		case 7: return vec4(2.3, 2.0, 0.9, 0.17);
		case 8: return vec4(1.25, 4.0, 0.35, 0.57);
		case 9: return vec4(2.4, 0.0, 0.0, 0.07);
		case 10: return vec4(1.7, 10.0, 0.25, 0.065);
		case 11: return vec4(2.1, 10.0, 0.85, 0.19);
		case 12: return vec4(1.7, 9.0, 0.85, 0.2);
		case 13: return vec4(2.1, 9.0, 0.0, 0.195);
		case 14: return vec4(1.7, 4.0, 0.0, 0.30);
		case 15: return vec4(1.4, 15.0, 0.0, 0.12);
		case 16: return vec4(2.7, 4.0, 0.0, 0.215);
		case 17: return vec4(1.45, 4.0, 0.0, 0.13);
	}
	return vec4(3.2, 4.0, 0.0, 0.12);
}
vec3 paint_of(int k) {
	switch (k) {
		case 0: return vec3(0.0);
		case 1: return vec3(0.24, 0.30, 0.21);
		case 2: return vec3(0.13, 0.25, 0.25);
		case 3: return vec3(0.42, 0.29, 0.12);
		case 4: return vec3(0.24, 0.075, 0.055);
		case 5: return vec3(0.16, 0.21, 0.27);
		case 6: return vec3(0.48, 0.42, 0.31);
		case 7: return vec3(0.45, 0.27, 0.22);
		case 8: return vec3(0.055, 0.062, 0.055);
		case 9: return vec3(0.50, 0.48, 0.43);
		case 10: return vec3(0.20, 0.37, 0.34);
		case 11: return vec3(0.45, 0.33, 0.10);
		case 12: return vec3(0.17, 0.095, 0.055);
		case 13: return vec3(0.27, 0.26, 0.235);
		case 14: return vec3(0.055, 0.085, 0.16);
	}
	return vec3(0.32, 0.07, 0.05);
}
// Hue correction of a few scans, so that every stone belongs to the same pale, washed-out town:
// w = how much of the scan's own saturation is kept.
vec3 wash(int which, vec3 c) {
	float g = dot(c, vec3(0.3, 0.55, 0.15));
	if (which == 17) {
		return mix(vec3(g), c, 0.62) * vec3(0.93, 0.88, 0.86);
	}
	if (which == 5) {
		return mix(vec3(g), c, 0.42) * vec3(1.12, 1.12, 1.08);
	}
	if (which == 14) {
		return mix(vec3(g), c, 0.8) * vec3(0.74, 0.72, 0.67);
	}
	if (which == 4) {
		return mix(vec3(g), c, 0.7);
	}
	return c;
}
uniform sampler2DArray scans : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray reliefs : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform float water_level = -1.6;
uniform float flood_level = 1.75;
uniform float brightness = 0.62;
instance uniform vec4 paint : source_color = vec4(0.70, 0.66, 0.58, 1.0);
instance uniform float mossy = 1.0;
instance uniform float seed = 0.0;

varying flat int layer;
varying flat int pick;
varying vec3 wp;
varying vec3 up_view;
varying float ao;
varying float wear;

void vertex() {
	layer = clamp(int(COLOR.r * 255.0) / 8, 0, LAYERS - 1);
	pick = clamp(int(COLOR.a * 255.0) / 8, 0, 15);
	ao = COLOR.g;
	wear = COLOR.b;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	up_view = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
}

void fragment() {
	vec4 info = info_of(layer);
	vec2 m = UV + vec2(seed * 3.7, seed * 1.9);
	vec4 broad = texture(weather, m * 0.043);
	vec4 near = texture(weather, m * 0.31 + 0.37);
	vec3 view_n = normalize(NORMAL);
	float up = dot(view_n, up_view);
	float wall = 1.0 - smoothstep(0.35, 0.75, abs(up));

	vec2 uv = UV / info.x;
	vec4 scan = texture(scans, vec3(uv, float(layer)));
	vec3 relief = texture(reliefs, vec3(uv, float(layer))).rgb;
	bool coat = layer <= 3 || layer == 6 || layer == 7;
	if (coat) {
		// A second reading of the same scan breaks the repetition over a whole facade.
		vec2 uv2 = uv * 0.71 + vec2(0.37 + seed, 0.61);
		vec4 other = texture(scans, vec3(uv2, float(layer)));
		vec3 other_n = texture(reliefs, vec3(uv2, float(layer))).rgb;
		float k = smoothstep(0.42, 0.58, broad.b + (other.a - scan.a) * 0.35);
		scan = mix(scan, other, k);
		relief = mix(relief, other_n, k);
	}
	vec3 col = wash(layer, scan.rgb);
	float height = scan.a;
	float metal = layer == 10 ? 0.35 : 0.0;

	// Paint: the palette replaces the hue, the scan keeps the relief, the cracks and the dirt.
	vec3 tint = pick == 0 ? paint.rgb : paint_of(pick);
	float lum = dot(col, vec3(0.3, 0.55, 0.15)) / info.w;
	float strength = info.z * (pick == 0 && layer != 1 && layer != 2 ? 0.0 : 1.0);
	strength *= mix(1.0, 0.55, smoothstep(0.45, 0.85, near.r));
	col = mix(col, tint * min(lum, 1.5), strength);

	// Fallen coat: near breaks, along the arrises, and in broad patches.
	float fall = wear * 0.95 + smoothstep(0.62, 0.95, broad.r) * (coat ? 0.95 : 0.35) + (near.b - 0.5) * 0.35;
	fall = coat || layer == 8 || layer == 11 || layer == 12 ? fall : fall * 0.45;
	float gone = smoothstep(0.0, 0.10, fall - 0.42 - height * 0.42);
	if (gone > 0.01 && layer != 4 && layer != 14) {
		int below = int(info.y);
		vec4 bi = info_of(below);
		vec2 uvb = UV / bi.x + 0.23;
		vec4 bare = texture(scans, vec3(uvb, float(below)));
		vec3 bare_n = texture(reliefs, vec3(uvb, float(below))).rgb;
		float lip = smoothstep(0.0, 0.5, gone) * (1.0 - smoothstep(0.5, 1.0, gone));
		col = mix(col, wash(below, bare.rgb), gone) * (1.0 - lip * 0.35);
		relief = mix(relief, bare_n, gone);
		height = mix(height, bare.a * 0.6, gone);
	}

	// Age: soot and lichen from a mossy render, stronger low down and in sheltered corners.
	vec3 old = texture(scans, vec3(m / 3.1, 16.0)).rgb / 0.215;
	float grime = clamp(0.35 + (0.75 - ao) * 0.6 + smoothstep(0.35, 0.8, broad.r) * 0.45, 0.0, 1.0) * (layer == 9 || layer == 14 ? 0.4 : 1.0);
	col *= mix(vec3(1.0), clamp(old, 0.25, 1.35), grime * 0.75);
	// Rain streaks under every ledge.
	float streak = smoothstep(0.52, 0.86, texture(weather, vec2(m.x * 0.16, m.y * 0.012)).g * 0.75 + near.g * 0.25);
	streak *= wall * smoothstep(0.25, 0.75, broad.b + 0.15);
	col = mix(col, col * vec3(0.40, 0.42, 0.36), streak * 0.8);

	// Old flood: silt and algae up to a pale tide mark.
	float tide = wp.y - flood_level - (near.r - 0.5) * 0.22;
	float silt = (1.0 - smoothstep(-1.9, 0.25 + broad.g * 0.9, tide)) * wall;
	col = mix(col, col * vec3(0.56, 0.56, 0.43), silt * (0.30 + 0.4 * near.b));
	float line = (1.0 - smoothstep(0.0, 0.09, abs(tide - 0.02))) + 0.6 * (1.0 - smoothstep(0.0, 0.05, abs(tide + 0.28)));
	col = mix(col, col * 1.45 + 0.03, clamp(line, 0.0, 1.0) * wall * 0.3 * smoothstep(0.4, 0.7, broad.a));
	// Wet band above the water of the basin.
	float wet = 1.0 - smoothstep(0.05, 0.75 + near.r * 0.4, wp.y - water_level);
	col *= mix(1.0, 0.42, wet);

	vec3 nm = vec3(relief.xy * 2.0 - 1.0, 0.0);
	nm.z = sqrt(max(0.05, 1.0 - dot(nm.xy, nm.xy)));
	vec3 bump = normalize(TANGENT * nm.x + BINORMAL * nm.y + view_n * nm.z);
	float rough = relief.b;

	// Moss and dust of leaves on whatever sees the sky, creeping down the damp walls.
	float upb = dot(bump, up_view);
	float bed = smoothstep(0.38, 0.78, upb + (height - 0.5) * -0.35 + (near.b - 0.5) * 0.75 + (broad.r - 0.5) * 0.5) * smoothstep(0.15, 0.45, ao);
	bed *= mix(0.22, 1.0, smoothstep(0.40, 0.60, broad.b + (near.r - 0.5) * 0.35));     // drifts, not a lawn
	float creep = smoothstep(0.72, 1.0, broad.b * 0.42 + silt * 0.30 + (0.8 - ao) * 0.35 + (1.0 - height) * 0.42 + near.b * 0.12) * wall * 0.85;
	float moss = clamp(max(bed, creep) * mossy, 0.0, 1.0) * (layer == 11 || layer == 12 ? 0.6 : 1.0);
	if (layer == 14) {
		moss *= smoothstep(0.75, 0.25, height) * 0.75 + 0.12;     // stones stick out of the moss
	}
	if (moss > 0.01) {
		vec2 uvm = (wall > 0.5 || layer == 14 ? UV : wp.xz) / 1.35;
		vec4 green = texture(scans, vec3(uvm, 15.0));
		float mk = smoothstep(0.25, 0.6, moss + (green.a - 0.5) * 0.35);
		vec3 hue = mix(vec3(0.115, 0.125, 0.050), vec3(0.165, 0.150, 0.080), smoothstep(0.35, 0.75, near.r));
		hue = mix(hue, vec3(0.15, 0.115, 0.075), smoothstep(0.55, 0.85, near.a) * 0.6);
		vec3 mc = hue * dot(green.rgb, vec3(0.33)) / 0.062;
		col = mix(col, mc, mk);
		vec3 gn = texture(reliefs, vec3(uvm, 15.0)).rgb;
		bump = normalize(mix(bump, normalize(view_n + TANGENT * (gn.x - 0.5) * 1.3 + BINORMAL * (gn.y - 0.5) * 1.3), mk));
		rough = mix(rough, 0.95, mk);
		metal *= 1.0 - mk;
	}

	ALBEDO = clamp(col * brightness, vec3(0.018), vec3(0.62));
	NORMAL = bump;
	ROUGHNESS = mix(clamp(rough, 0.35, 1.0), 0.25, wet * 0.7);
	SPECULAR = 0.35;
	METALLIC = metal;
	AO = ao * mix(0.65, 1.0, height);
	AO_LIGHT_AFFECT = 0.25;
}
