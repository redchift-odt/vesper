shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// What craftsmen left behind: painted wood that flakes, brass and copper gone green, glazed tiles, paper
// lanterns, gilding. COLOR: r = colour (index in HUES, 31 = the instance's own), g = occlusion, b = wear,
// a = matter: 0 paint, 1 brass or copper, 2 glazed tiles, 3 paper, 4 gilding, 5 glaze without joints,
// 6 glazed tiles beside or under water: the sun dances on them, 7 oiled paper of the windows.
// UV in metres, v along the grain.
const vec3 HUES[24] = {
	vec3(0.270, 0.040, 0.028), vec3(0.560, 0.450, 0.265), vec3(0.060, 0.150, 0.095), vec3(0.042, 0.110, 0.185),
	vec3(0.500, 0.240, 0.048), vec3(0.460, 0.180, 0.150), vec3(0.150, 0.092, 0.185), vec3(0.024, 0.020, 0.017),
	vec3(0.600, 0.340, 0.060), vec3(0.560, 0.360, 0.130), vec3(0.480, 0.170, 0.070), vec3(0.075, 0.068, 0.062),
	vec3(0.050, 0.235, 0.330), vec3(0.018, 0.080, 0.230), vec3(0.260, 0.470, 0.560), vec3(0.600, 0.530, 0.380),
	vec3(0.105, 0.045, 0.020), vec3(0.200, 0.068, 0.024), vec3(0.270, 0.260, 0.240), vec3(0.250, 0.315, 0.165),
	vec3(0.082, 0.360, 0.315), vec3(0.660, 0.350, 0.185), vec3(0.105, 0.016, 0.022), vec3(0.640, 0.390, 0.110)
};
uniform sampler2DArray fabrics : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray weaves : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;      // r wide clouds, g streaks along v, b patches, a grain
uniform sampler2D moss : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float night = 0.0;
uniform float sunny = 0.0;               // sun on the water next to the tiles of matter 6
uniform vec3 gild_at = vec3(0.0);       // a wave of gold runs over the tiles from there
uniform float gild = -1.0;               // how far it has gone, metres
uniform float gild_left = 0.0;           // what still glitters behind it
uniform float brim = 0.0;                // height of that water, in the world
instance uniform vec3 paint : source_color, instance_index(0) = vec3(0.62, 0.60, 0.54);
instance uniform float mossy : instance_index(1) = 1.0;
instance uniform float seed : instance_index(2) = 0.0;
global uniform float wet;
varying flat int hue;
varying flat int matter;
varying float ao;
varying float wear;
varying vec3 wp;
varying vec3 wn;
varying vec3 lp;

void vertex() {
	hue = clamp(int(COLOR.r * 255.0) / 8, 0, 31);
	matter = clamp(int(COLOR.a * 255.0) / 8, 0, 7);
	ao = COLOR.g;
	wear = COLOR.b;
	lp = VERTEX;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

// Net of light that ripples throw on what is near them: where two drifting clouds have the same value.
float net(vec2 p, float t) {
	vec2 bend = texture(weather, p * 0.09 + t * 0.006).rb - 0.5;
	p += bend * 0.9;
	float a = texture(weather, p * 0.115 + t * vec2(0.011, 0.007)).r;
	float b = texture(weather, p.yx * 0.135 + 0.37 - t * vec2(0.009, -0.012)).r;
	float c = texture(weather, p * 0.21 + 0.71 + t * vec2(-0.013, 0.010)).r;
	return pow(max(1.0 - abs(a - b) * 9.0, 0.0), 3.0) + 0.55 * pow(max(1.0 - abs(b - c) * 11.0, 0.0), 3.0);
}

float hash(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void fragment() {
	vec3 col = hue == 31 ? paint : (hue == 30 ? HUES[int(mod(seed * 3.0, 6.0))] : HUES[min(hue, 23)]);
	vec4 spots = texture(weather, lp.xz * 0.23 + lp.y * vec2(0.17, 0.11) + seed * 0.37);
	vec4 fine = texture(weather, lp.xz * 1.3 + lp.y * vec2(0.91, 0.67) + seed);
	vec3 nm = vec3(0.0, 0.0, 1.0);
	float rough = 0.6;
	float metal = 0.0;
	float shine = 0.4;
	vec3 through = vec3(0.0);
	vec3 light = vec3(0.0);
	float open = smoothstep(0.10, 0.75, ao);
	float own = fract(wear * 37.0);
	if (matter == 0 || matter == 4) {
		// Boards under the paint: silvered, dark in the cracks.
		vec2 uv = UV / 1.6 + vec2(own * 3.7, own * 1.9);
		vec3 wood = texture(fabrics, vec3(uv, 1.0)).rgb;
		vec3 r = texture(weaves, vec3(uv, 1.0)).rgb;
		wood = mix(vec3(dot(wood, vec3(0.34))) * vec3(1.0, 0.92, 0.80), wood, 0.35) * 1.42;
		float streak = texture(weather, vec2(UV.x * 2.3 + own * 5.0, UV.y * 0.19 + own)).g;
		// Paint leaves first along the grain, on the edges and where the rain falls.
		float grip = fine.b * 0.42 + streak * 0.34 + spots.r * 0.34 - 0.10 * max(wn.y, 0.0);
		float edge = mix(0.24, 0.56, wear);
		float kept = smoothstep(edge - 0.012, edge + 0.018, grip);
		float lip = smoothstep(edge - 0.05, edge - 0.005, grip) * (1.0 - kept);
		vec3 coat = col * mix(0.72, 1.18, spots.b * 0.5 + streak * 0.5);
		coat = mix(coat, vec3(dot(coat, vec3(0.33))) * vec3(1.16, 1.08, 0.94) + 0.012, 0.16 + 0.16 * max(wn.y, 0.0));     // sun
		coat *= mix(vec3(0.72, 0.64, 0.52), vec3(1.0), smoothstep(0.05, 0.30, abs(fine.a - 0.5) + open * 0.35));       // grime in the hollows
		if (matter == 4) {
			// Leaf of gold over red clay.
			vec3 clay = vec3(0.24, 0.060, 0.028);
			coat = mix(clay, col, smoothstep(0.30, 0.52, fine.r * 0.6 + streak * 0.4));
			metal = 0.62 * kept * smoothstep(0.30, 0.52, fine.r * 0.6 + streak * 0.4);
		}
		col = mix(wood * (1.0 - 0.18 * lip), coat, kept);
		nm = vec3((r.xy * 2.0 - 1.0) * mix(1.1, 0.45, kept), 1.0);
		rough = mix(0.92, matter == 4 ? 0.42 : 0.55, kept) + 0.12 * (spots.g - 0.5);
		shine = mix(0.2, 0.45, kept);
	} else if (matter == 1) {
		float green = smoothstep(0.47, 0.74, fine.r * 0.45 + spots.b * 0.35 + (1.0 - ao) * 0.42 + wear * 0.18 - 0.04);
		vec3 dull = mix(col * vec3(0.42, 0.36, 0.30), col, smoothstep(0.25, 0.6, fine.g * 0.6 + spots.r * 0.4));
		col = mix(dull, vec3(0.095, 0.235, 0.180) * mix(0.55, 1.35, fine.b), green * 0.92);
		metal = 0.9 * (1.0 - green);
		rough = mix(0.30 + 0.22 * fine.a, 0.92, green);
		shine = 0.5;
	} else if (matter == 2 || matter == 6) {
		// Tiles of fifteen centimetres, each fired on its own day; some have let go of the wall.
		const float SIDE = 0.15;
		vec2 q = UV / SIDE;
		vec2 id = floor(q);
		vec2 f = fract(q) - 0.5;
		float rnd = hash(id + floor(seed * 7.0));
		float far = smoothstep(0.25, 0.9, max(fwidth(q.x), fwidth(q.y)));
		float d = 0.5 - max(abs(f.x), abs(f.y));
		float gone = smoothstep(mix(0.76, 0.56, wear), mix(0.80, 0.60, wear), spots.b * 0.62 + texture(weather, (id + 0.5) * SIDE * 0.9 + seed).r * 0.30 + rnd * 0.14);
		gone = step(0.5, gone);
		float joint = (1.0 - smoothstep(0.018, 0.045, d)) * (1.0 - far * 0.8);
		vec3 glaze = col * mix(0.66, 1.30, rnd) * mix(0.90, 1.10, fine.r);
		glaze = mix(glaze, glaze * vec3(0.80, 1.10, 1.05), step(0.7, fract(rnd * 7.0)));
		float crack = 1.0 - smoothstep(0.0, 0.020, abs(texture(weather, UV * 1.9 + rnd * 3.0).a - 0.5));
		glaze *= 1.0 - 0.22 * crack * step(0.45, fract(rnd * 13.0));
		vec3 bed = vec3(0.30, 0.265, 0.205) * mix(0.55, 1.1, fine.b);
		vec3 grout = vec3(0.17, 0.155, 0.12) * mix(0.6, 1.2, spots.r);
		vec2 lean = sign(f) * (1.0 - smoothstep(0.02, 0.11, vec2(0.5) - abs(f)));
		nm.xy = (lean * 0.42 + (vec2(rnd, fract(rnd * 9.0)) - 0.5) * 0.10) * (1.0 - gone) * (1.0 - far);
		col = mix(mix(glaze, grout, joint), bed, gone);
		// Lime and dirt run down the wall.
		float run = texture(weather, vec2(UV.x * 0.9, UV.y * 0.07) + seed).g;
		col = mix(col, vec3(0.32, 0.30, 0.24) * 0.8, smoothstep(0.62, 0.86, run * 0.7 + spots.r * 0.35) * 0.45);
		rough = mix(mix(0.10, 0.34, smoothstep(0.35, 0.75, spots.g)), 0.93, max(gone, joint));
		shine = mix(0.55, 0.2, max(gone, joint));
		if (matter == 6 && sunny > 0.01) {
			// Under the surface, strong; above it, a reflection that fades with the height.
			float up = wp.y - brim;
			vec3 a = abs(wn);
			vec2 q = a.y > 0.6 ? wp.xz : (a.x > a.z ? wp.zy : wp.xy);
			float force = up < 0.0 ? 1.0 : 0.55 * exp(-up * 0.55);
			light = (col * 2.6 + 0.05) * net(q, TIME) * sunny * force * vec3(1.0, 0.96, 0.82) * open;
		}
		if (gild > 0.0) {
			float d = distance(wp, gild_at) + (rnd - 0.5) * 1.6;
			float whole = (1.0 - joint) * (1.0 - gone);
			float crest = exp(-pow(max(abs(d - gild), 0.0) / 1.5, 2.0)) * mix(0.55, 1.0, rnd) * whole;
			// Behind the wave the gold goes out tile by tile; one in ten keeps it.
			float after = smoothstep(gild - 11.0 * fract(rnd * 5.3), gild - 1.0, d) * smoothstep(gild + 0.4, gild - 0.6, d) * whole;
			float spark = step(0.90, fract(rnd * 17.3)) * smoothstep(gild, gild - 1.5, d) * step(0.001, gild_left) * whole;
			float leaf = clamp(max(max(crest, after), spark), 0.0, 1.0);
			col = mix(col, vec3(0.80, 0.40, 0.065) * mix(0.7, 1.25, fract(rnd * 3.7)), leaf);
			metal = 0.35 * leaf;
			rough = mix(rough, 0.22, leaf);
			light += vec3(1.0, 0.50, 0.09) * (crest * (wp.y < brim ? 0.45 : 1.3) + after * (wp.y < brim ? 0.10 : 0.35) + spark * gild_left * (0.55 + 0.45 * sin(TIME * (0.8 + rnd) + rnd * 60.0)) * 0.8);
		}
	} else if (matter == 3 || matter == 7) {
		float rib = matter == 7 ? mix(0.12, 1.0, smoothstep(0.30, 0.62, fine.b * 0.6 + spots.g * 0.4)) : abs(fract(UV.y * 14.0) - 0.5) * 2.0;
		col *= mix(0.70, 1.05, smoothstep(0.0, 0.22, rib)) * mix(0.8, 1.1, spots.r);
		through = col * vec3(1.0, 0.82, 0.55) * 0.55;
		float beat = 0.90 + 0.10 * sin(TIME * (3.0 + own * 2.0) + own * 40.0);
		float lit = step(0.22, own) * night * beat;
		light = pow(max(col, vec3(0.0)), vec3(0.62)) * vec3(1.0, 0.70, 0.36) * lit * smoothstep(120.0, 420.0, length(VERTEX)) * 14.0 + pow(max(col, vec3(0.0)), vec3(0.62)) * vec3(1.0, 0.70, 0.36) * lit * mix(0.8, 1.7, smoothstep(0.0, 0.9, abs(dot(NORMAL, VIEW))));
		rough = 0.9;
		shine = 0.15;
	} else {
		col *= mix(0.72, 1.16, spots.b) * mix(0.85, 1.08, fine.r);
		float chip = smoothstep(0.70, 0.73, fine.b * 0.6 + spots.g * 0.4 + wear * 0.14);
		col = mix(col, vec3(0.34, 0.24, 0.16), chip);
		rough = mix(0.14, 0.9, chip);
		shine = 0.55;
	}
	// Moss and leaf mould settle on what faces the sky.
	if (matter != 3 && matter != 7) {
		float bed = smoothstep(0.56, 0.86, wn.y * 0.62 + spots.b * 0.34 + (1.0 - open) * 0.10 + fine.g * 0.12 - 0.05) * smoothstep(0.35, 0.8, wn.y) * mossy;
		bed *= smoothstep(0.36, 0.60, spots.g * 0.6 + fine.b * 0.5);
		vec3 m = texture(moss, wp.xz * 0.9).rgb * 0.72;
		col = mix(col, m, bed);
		rough = mix(rough, 0.95, bed);
		metal *= 1.0 - bed;
		nm.xy *= 1.0 - bed * 0.6;
	}
	float soak = wet * smoothstep(-0.2, 0.7, wn.y);
	col *= 1.0 - 0.28 * soak * (1.0 - metal);
	rough = mix(rough, 0.16, soak * 0.55);
	ALBEDO = col * mix(0.55, 1.0, open);
	NORMAL = normalize(TANGENT * nm.x + BINORMAL * nm.y + NORMAL * max(nm.z, 0.3));
	ROUGHNESS = clamp(rough, 0.06, 1.0);
	METALLIC = metal;
	SPECULAR = shine;
	AO = mix(0.35, 1.0, ao);
	AO_LIGHT_AFFECT = 0.25;
	BACKLIGHT = through;
	EMISSION = light;
}
