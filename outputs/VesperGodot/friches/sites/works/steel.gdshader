shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Painted steel, rust, cast iron, dry stone and cliffs of the works (port, steelworks, moors), from
// scans packed by works_skins.py. COLOR as in ruinlib.py: r = layer, g = baked occlusion, b = wear,
// a = palette (0 = paint of the instance). UV in metres, y downwards like the scans. Seams, rivets, dents between the
// frames, rust runs, moss and the green tide band are drawn over the scans.
const int REAL = 14;
// size in metres, mean luminance of the scan, kind (0 paint, 1 rust, 2 stone, 3 zinc), metal
const vec4 INFO[14] = {
	vec4(2.3, 0.30, 0.0, 0.0), vec4(2.1, 0.064, 1.0, 0.1), vec4(2.6, 0.058, 1.0, 0.15), vec4(3.0, 0.194, 0.0, 0.0),
	vec4(2.4, 0.071, 0.0, 0.0), vec4(2.0, 0.187, 3.0, 0.25), vec4(0.9, 0.118, 1.0, 0.15), vec4(2.7, 0.214, 2.0, 0.0),
	vec4(5.5, 0.231, 2.0, 0.0), vec4(2.1, 0.387, 2.0, 0.0), vec4(2.9, 0.241, 2.0, 0.0), vec4(2.5, 0.158, 2.0, 0.0),
	vec4(2.0, 0.067, 1.0, 0.25), vec4(2.4, 0.294, 2.0, 0.0)
};
// scans behind the virtual layers 16..25: hull, riveted, cladding, bone, brass, white rock, copper, limewash,
// bronze of the great bell, brambles, painted boards
const int BEHIND[11] = {0, 2, 4, 2, 2, 8, 0, 10, 0, 2, 0};
const vec3 PALETTE[16] = {
	vec3(0.0), vec3(0.50, 0.44, 0.33), vec3(0.120, 0.052, 0.036), vec3(0.050, 0.085, 0.135), vec3(0.085, 0.200, 0.200),
	vec3(0.42, 0.26, 0.085), vec3(0.20, 0.26, 0.18), vec3(0.155, 0.165, 0.160), vec3(0.035, 0.037, 0.037), vec3(0.52, 0.51, 0.47),
	vec3(0.46, 0.17, 0.05), vec3(0.13, 0.080, 0.050), vec3(0.32, 0.09, 0.055), vec3(0.23, 0.34, 0.38), vec3(0.13, 0.145, 0.075),
	vec3(0.42, 0.35, 0.25)
};
uniform sampler2DArray skins : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray grains : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray scans : source_color, filter_linear_mipmap, repeat_enable;       // walls: layer 15 = moss
uniform sampler2DArray reliefs : filter_linear_mipmap, repeat_enable;
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;                         // r broad, g streaks, b medium, a fine
uniform float water_level = -1.6;
global uniform float wet;                // 0 dry .. 1 soaked by the rain
instance uniform vec4 paint : source_color = vec4(0.62, 0.60, 0.54, 1.0);
instance uniform float mossy = 0.7;
instance uniform float seed = 0.0;       // same order as in ruin.gdshader: both skins share one mesh
instance uniform float rusty = 0.5;

varying flat int kind;
varying flat int pick;
varying vec3 wp;
varying vec3 up_view;
varying float ao;
varying float wear;
varying flat vec4 info;          // the tables are read per vertex: some drivers misread them in a long fragment()
varying flat vec3 tint;
varying flat int layer;

void vertex() {
	kind = clamp(int(COLOR.r * 255.0) / 8, 0, 26);
	pick = clamp(int(COLOR.a * 255.0) / 8, 0, 15);
	ao = COLOR.g;
	wear = COLOR.b;
	layer = kind < 16 ? min(kind, REAL - 1) : BEHIND[clamp(kind - 16, 0, 10)];
	info = INFO[layer];
	tint = pick == 0 ? paint.rgb : PALETTE[pick];
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	up_view = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
}

// Plates laid like bricks: x = joint, y = rivet head, zw = slope of the relief. blur = size of a pixel.
vec4 plates(vec2 p, vec2 cell, float pitch, float r, float blur, out float tone) {
	float row = floor(p.y / cell.y);
	vec2 q = vec2(p.x + cell.x * 0.5 * mod(row, 2.0), p.y);
	vec2 id = floor(q / cell);
	tone = fract(sin(dot(id, vec2(12.99, 78.23))) * 437.5);
	vec2 f = fract(q / cell) * cell;
	vec2 near = min(f, cell - f);
	vec2 side = sign(f - cell * 0.5);
	float d = min(near.x, near.y);
	vec4 o = vec4(1.0 - smoothstep(0.004, 0.016 + blur, d), 0.0, 0.0, 0.0);
	float lap = (1.0 - smoothstep(0.0, 0.03 + blur, d));
	o.zw = (near.x < near.y ? vec2(side.x, 0.0) : vec2(0.0, side.y)) * lap * 0.45;
	if (r > 0.0) {
		vec2 a = near.x < near.y ? vec2(near.x - 0.06, mod(q.y, pitch) - pitch * 0.5) : vec2(mod(q.x, pitch) - pitch * 0.5, near.y - 0.06);
		vec2 g = near.x < near.y ? vec2(-side.x, 1.0) : vec2(1.0, -side.y);
		float l = length(a) / r;
		float keep = 1.0 - smoothstep(r * 0.35, r * 1.6, blur);
		o.y = (1.0 - smoothstep(0.8, 1.0, l)) * keep;
		o.zw += a * g / r * o.y * 1.1 * smoothstep(0.0, 0.6, l);
		o.x = max(o.x, (1.0 - smoothstep(1.0, 1.5, l)) * smoothstep(0.85, 1.0, l) * keep * 0.7);
	}
	o.w = -o.w;                   // the binormal points up, UV.y down
	return o;
}

void fragment() {
	vec2 m = UV + vec2(seed * 3.7, seed * 1.9);
	vec4 broad = texture(weather, m * 0.041);
	vec4 near = texture(weather, m * 0.29 + 0.37);
	vec4 wide = texture(weather, wp.xz * 0.013 + wp.y * 0.009 + seed);
	vec3 view_n = normalize(NORMAL);
	float up = dot(view_n, up_view);
	float wall = 1.0 - smoothstep(0.35, 0.8, abs(up));
	float blur = max(fwidth(UV.x), fwidth(UV.y));

	vec2 uv = m / info.x;
	vec4 scan = texture(skins, vec3(uv, float(layer)));
	vec3 grain = texture(grains, vec3(uv, float(layer))).rgb;
	if (layer == 8 || layer == 10 || layer == 7 || layer == 2 || layer == 0) {
		// A second reading of the scan breaks the repetition over a whole hull or cliff.
		vec2 uv2 = uv * 0.63 + vec2(0.37, 0.61);
		vec4 other = texture(skins, vec3(uv2, float(layer)));
		float k = smoothstep(0.40, 0.60, broad.b + (other.a - scan.a) * 0.4);
		scan = mix(scan, other, k);
		grain = mix(grain, texture(grains, vec3(uv2, float(layer))).rgb, k);
	}
	float lum = dot(scan.rgb, vec3(0.3, 0.55, 0.15)) / info.y;
	float height = scan.a;
	float rough = grain.b;
	float metal = info.w;
	vec2 slope = grain.xy * 2.0 - 1.0;
	vec3 col;

	// Runs of water: long vertical strokes, stronger under the joints.
	float run = texture(weather, vec2(m.x * 0.21, m.y * 0.016)).g * 0.7 + near.g * 0.3;
	float streak = smoothstep(0.5, 0.9, run) * wall;

	// Two rusts, one flaky and one smooth.
	vec3 r1 = texture(skins, vec3(m / 1.7 + 0.31, 1.0)).rgb;
	vec3 r2 = texture(skins, vec3(m / 3.1 + 0.13, 2.0)).rgb;
	vec3 rust = mix(r1 * 1.25, r2 * 1.15, smoothstep(0.35, 0.65, near.b));
	float rl = dot(rust, vec3(0.33));
	rust = mix(vec3(rl), rust, 0.76) * vec3(0.97, 0.99, 1.02) * mix(0.72, 1.35, broad.g);

	float tone = 0.5;
	vec4 seam = vec4(0.0);
	if (kind == 16) {
		seam = plates(m, vec2(7.2, 2.05), 1.0, 0.0, blur, tone);
	} else if (kind == 17) {
		seam = plates(m, vec2(3.6, 1.7), 0.115, 0.024, blur, tone);
		tone = mix(tone, 0.5, 0.55);
	} else if (kind == 10 || kind == 23) {
		seam = plates(m, vec2(1.15, 0.46), 1.0, 0.0, blur, tone);          // courses that still read from the next hill
		seam.zw *= 0.6;
	} else if (kind == 12) {
		seam = plates(m, vec2(1.25, 1.25), 0.24, 0.03, blur, tone);
	} else if (kind == 22) {
		seam = plates(m, vec2(0.62, 2.4), 1.0, 0.0, blur, tone);
	}

	if (info.z < 0.5 && kind != 22 && kind != 24) {
		// Paint over rust. The scan says where the coat has blistered.
		float bare;
		if (layer == 0) {
			bare = (scan.r - scan.b) / (scan.r + 0.05);
			lum = mix(1.0, clamp(scan.b / 0.45, 0.45, 1.25), 0.6);
		} else if (layer == 3) {
			bare = smoothstep(-0.05, 0.30, (scan.r - scan.g) / (scan.r + scan.g + 0.02));
		} else {
			bare = 1.0 - smoothstep(0.03, 0.12, scan.r);
		}
		float age = (rusty - 0.5) * 1.5 + (broad.r - 0.5) * 0.9 + (wide.r - 0.5) * 0.5 + wear * 0.55 + streak * 0.42 + seam.x * 0.5 + (0.6 - ao) * 0.25 + (tone - 0.5) * 0.16;
		float gone = smoothstep(0.38, 0.62, bare * 0.62 + age * 0.62 + (near.a - 0.5) * 0.14);
		// Chalky, sun-bleached paint, dirt in the runs.
		vec3 coat = tint * clamp(lum, 0.3, 1.5) * (kind == 18 ? 0.62 : 1.0);
		float cl = dot(coat, vec3(0.3, 0.55, 0.15));
		coat = mix(coat, vec3(cl) * vec3(1.12, 1.08, 1.0) + 0.012, 0.22 + 0.22 * wide.b);
		coat *= 0.86 + 0.28 * tone;
		coat = mix(coat, coat * vec3(0.42, 0.33, 0.25) + rust * 0.25, streak * 0.75);
		float stain = smoothstep(0.18, 0.5, bare * 0.62 + age * 0.62) * (1.0 - gone);
		coat = mix(coat, coat * vec3(0.66, 0.43, 0.25) + rust * 0.45, stain * 0.7);
		float lip = gone * (1.0 - gone) * 4.0;
		col = mix(coat, rust, gone) * (1.0 - lip * 0.25);
		rough = mix(mix(0.55, rough, 0.5), 0.92, gone);
		slope = mix(slope * 0.5, slope, gone);
		metal = 0.0;
	} else if (info.z < 1.5) {
		col = mix(vec3(dot(scan.rgb, vec3(0.33))), scan.rgb, layer == 6 ? 0.45 : 0.66) * (layer == 6 ? 0.55 : 1.15);
		col *= mix(0.62, 1.35, broad.r) * (0.85 + 0.3 * tone);
		col = mix(col, r1 * vec3(1.1, 1.0, 1.0), smoothstep(0.5, 0.8, near.b + wear * 0.3) * 0.4 * float(layer != 6));
		if (pick > 0) {
			col = mix(col, tint * clamp(lum, 0.4, 1.4), 0.62 * (1.0 - smoothstep(0.35, 0.75, near.r * 0.6 + broad.r * 0.5 + wear * 0.3)));
		}
		col *= mix(1.0, 0.62, streak * 0.8);
		rough = clamp(rough + 0.1, 0.5, 0.95);
	} else if (info.z < 2.5) {
		float g = dot(scan.rgb, vec3(0.3, 0.55, 0.15));
		float keep = layer == 8 ? 0.30 : (layer == 7 ? 0.62 : (layer == 9 ? 0.65 : (layer == 10 ? 0.60 : 0.55)));
		col = mix(vec3(g), scan.rgb, keep);
		col *= layer == 8 ? vec3(0.88, 0.90, 0.92) : (layer == 9 ? vec3(0.56, 0.55, 0.52) : (layer == 7 ? vec3(0.62, 0.63, 0.64) : (layer == 10 ? vec3(0.66, 0.66, 0.65) : vec3(0.62))));
		if (kind == 21) {
			col = mix(vec3(g), scan.rgb, 0.22) * vec3(1.24, 1.25, 1.21);
		}
		if (pick > 0 && kind != 23) {
			col = mix(col, tint * clamp(lum, 0.35, 1.5), 0.75);
		}
		col *= mix(0.78, 1.18, broad.r) * mix(0.85, 1.12, wide.b);
		if (kind == 10) {
			col *= mix(0.72, 1.22, tone);
		}
		// Lichens, pale and ochre, and black runs.
		float lichen = smoothstep(0.60, 0.80, near.b * 0.55 + near.a * 0.25 + broad.a * 0.25) * (layer == 13 ? 0.2 : 0.8);
		col = mix(col, mix(vec3(0.30, 0.31, 0.25), vec3(0.34, 0.24, 0.08), smoothstep(0.56, 0.64, broad.b)), lichen * 0.6);
		// Soot of the centuries: whole courses gone dark, paler where the rain washes them.
		col *= mix(vec3(1.0), vec3(0.50, 0.51, 0.50), smoothstep(0.46, 0.68, wide.r * 0.6 + broad.r * 0.4) * (kind == 23 && pick > 0 ? 0.2 : (layer == 9 || layer == 10 ? 0.75 : 0.3)));
		col *= mix(vec3(1.0), vec3(0.45, 0.47, 0.46), streak * (kind == 21 || (kind == 23 && pick > 0) ? 0.3 : 0.6));
		slope *= layer == 8 ? 1.5 : 1.15;
		if (kind == 23) {
			// Coats of limewash over the blocks: chalky, thick in the joints, flaked off by the salt in long tongues.
			float flake = broad.r * 0.42 + near.r * 0.26 + near.a * 0.14 + (1.0 - height) * 0.10 + wear * 0.30 + (tone - 0.5) * 0.10 + streak * 0.10;
			float house = 0.0;         // a coat of plaster under the wash: no course shows, fewer flakes than on the towers
			if (pick == 1 || pick == 5 || pick == 6 || pick == 15) {
				house = 1.0;
				flake -= 0.080;
				col *= vec3(1.22, 1.02, 0.80);
			}
			float gone = smoothstep(0.50, 0.56, flake);
			vec3 lime = (pick == 0 ? vec3(0.60, 0.585, 0.54) : tint) * mix(0.80, 1.06, near.b) * mix(mix(0.90, 1.05, tone), mix(0.90, 1.08, broad.a), house);
			lime = mix(lime, lime * vec3(0.60, 0.56, 0.47), streak * mix(0.75, 0.30, house));
			lime = mix(lime, lime * vec3(0.72, 0.66, 0.52), smoothstep(0.40, 0.50, flake) * 0.8);
			float lip = gone * (1.0 - gone) * 4.0;
			col = mix(lime, col * 1.05, gone) * (1.0 - lip * 0.35);
			slope = mix(slope * 0.35, slope, gone);
			seam *= mix(0.30 * (1.0 - house), 1.0, gone);
			rough = mix(0.86, rough, gone);
		}
	} else {
		float g = dot(scan.rgb, vec3(0.33));
		col = vec3(g) * vec3(0.92, 0.96, 1.0);
		float gone = smoothstep(0.42, 0.64, broad.r * 0.55 + near.b * 0.25 + wear * 0.35 + streak * 0.2 + (rusty - 0.5) * 0.9);
		col = mix(col, rust, gone);
		metal = 0.25 * (1.0 - gone);
		rough = mix(0.5, 0.9, gone);
	}
	if (kind == 19) {              // old bone
		// Weathered by centuries of salt: grey-brown grain along the bone, bleached only where it is rubbed.
		float fibre = texture(weather, vec2(m.x * 0.9, m.y * 0.11)).b;
		col = mix(vec3(0.215, 0.180, 0.125), vec3(0.42, 0.375, 0.285), smoothstep(0.25, 0.80, fibre * 0.6 + near.b * 0.4));
		float crack = smoothstep(0.80, 0.90, texture(weather, vec2(m.x * 0.55, m.y * 0.06) + 0.37).b);
		col *= 1.0 - crack * 0.55;
		col = mix(col, vec3(0.115, 0.110, 0.070), smoothstep(0.45, 0.85, broad.r * 0.8 + (0.75 - ao) * 0.9) * 0.75);
		col *= mix(0.75, 1.1, wide.b);
		slope += vec2((fibre - 0.5) * 0.5, 0.0);
		rough = 0.8;
		metal = 0.0;
	} else if (kind == 20) {       // brass gone brown and green
		vec3 brown = vec3(0.30, 0.185, 0.075) * mix(0.6, 1.3, near.b);
		float green = smoothstep(0.5, 0.75, broad.r * 0.6 + near.r * 0.3 + streak * 0.35 + (0.7 - ao) * 0.3);
		col = mix(brown, vec3(0.15, 0.25, 0.20) * mix(0.7, 1.3, near.a), green);
		metal = 0.75 * (1.0 - green);
		rough = mix(0.36 + near.b * 0.2, 0.9, green);
	} else if (kind == 22) {       // copper roof: verdigris over brown sheets
		vec3 brown = vec3(0.115, 0.070, 0.048) * mix(0.7, 1.4, near.b);
		vec3 green = mix(vec3(0.17, 0.30, 0.255), vec3(0.27, 0.40, 0.345), near.r) * mix(0.75, 1.2, tone);
		float k = smoothstep(0.30, 0.58, broad.r * 0.5 + near.b * 0.3 + tone * 0.2 + streak * 0.35 - wear * 0.2);
		col = mix(brown, green, k);
		metal = 0.35 * (1.0 - k);
		rough = mix(0.5, 0.85, k);
	} else if (kind == 24) {       // the great bell: bronze under a century of rain
		vec3 wn = normalize((INV_VIEW_MATRIX * vec4(view_n, 0.0)).xyz);
		float face = smoothstep(-0.12, 0.12, abs(wn.x) - abs(wn.z));
		vec2 fall = vec2(mix(wp.x, wp.z + 3.7, face), wp.y);
		// The rain draws the verdigris downwards: broad curtains, then threads.
		float veil = texture(weather, vec2(fall.x * 0.085, fall.y * 0.010)).b;
		float thread = texture(weather, vec2(fall.x * 0.42, fall.y * 0.022)).g;
		float flow = mix(broad.r, veil * 0.62 + thread * 0.38, smoothstep(0.95, 0.6, abs(wn.y)));
		float k;
		if (pick == 2) {
			// Inside: brown and gold, green only where the water ran or stands.
			vec3 gold = mix(vec3(0.088, 0.058, 0.030), vec3(0.235, 0.158, 0.074), smoothstep(0.25, 0.80, broad.b * 0.45 + wide.b * 0.40 + near.b * 0.15));
			k = smoothstep(0.56, 0.72, flow * 0.85 + near.r * 0.15 + (0.6 - ao) * 0.2);
			vec3 green = mix(vec3(0.075, 0.150, 0.120), vec3(0.170, 0.290, 0.240), thread) * mix(0.8, 1.2, near.a);
			col = mix(gold, green, k * 0.85);
			metal = 0.55 * (1.0 - k);
			rough = mix(0.44 + near.b * 0.10, 0.88, k);
			// Under the mirror (the place gives its height as `rusty`) the bronze turns to clear jade.
			float under = smoothstep(0.10, -0.25, wp.y - rusty);
			float line_ = exp(-pow((wp.y - rusty - 0.10) * 5.0, 2.0));
			col = mix(col, mix(vec3(0.105, 0.215, 0.175), vec3(0.235, 0.370, 0.300), near.b * 0.6 + broad.b * 0.4), max(under * 0.88, line_ * 0.6));
			metal *= 1.0 - under;
		} else {
			vec3 brown = mix(vec3(0.080, 0.050, 0.030), vec3(0.150, 0.094, 0.050), near.b);
			vec3 green = mix(vec3(0.090, 0.190, 0.155), vec3(0.245, 0.385, 0.325), smoothstep(0.30, 0.72, flow * 0.75 + near.r * 0.25));
			green = mix(green, vec3(0.150, 0.265, 0.165), smoothstep(0.5, 0.8, wide.b) * 0.6);          // some of it leans to olive
			green *= mix(0.78, 1.18, near.a);
			k = smoothstep(0.24, 0.50, flow * 0.55 + broad.b * 0.25 + wide.r * 0.25 + 0.06);
			metal = 0.45 * (1.0 - k);
			rough = mix(0.48, 0.84, k);
			if (pick == 1) {
				// Struck, rubbed, washed first: what stands out keeps its gold.
				brown = mix(vec3(0.175, 0.108, 0.048), vec3(0.350, 0.225, 0.100), near.b);
				k = smoothstep(0.44, 0.74, flow * 0.6 + broad.b * 0.25 + near.r * 0.2 + max(wn.y, 0.0) * 0.22);
				metal = 0.65 * (1.0 - k);
				rough = mix(0.40, 0.8, k);
			}
			col = mix(brown, green, k);
			// Black tears under the mouldings, pale salts beside them.
			col *= mix(1.0, 0.52, smoothstep(0.60, 0.80, thread) * (0.35 + 0.65 * (1.0 - ao)));
		}
		slope *= 0.35;
		slope.y += sin(UV.y * 11.0 + broad.b * 3.0) * 0.022;       // turning marks of the mould
	} else if (kind == 25) {       // brambles: living wood, dark canes, canes that let go
		float fibre = texture(weather, vec2(m.x * 1.4, m.y * 0.16)).b;
		vec3 low = pick == 2 ? vec3(0.130, 0.108, 0.076) : (pick == 1 ? vec3(0.040, 0.036, 0.022) : vec3(0.075, 0.064, 0.040));
		vec3 top = pick == 2 ? vec3(0.315, 0.268, 0.190) : (pick == 1 ? vec3(0.120, 0.082, 0.052) : vec3(0.195, 0.165, 0.110));
		col = mix(low, top, smoothstep(0.25, 0.80, fibre * 0.65 + near.b * 0.35));
		col = mix(col, vec3(0.085, 0.105, 0.040), smoothstep(0.55, 0.80, broad.b) * (pick == 2 ? 0.1 : 0.55));
		slope = slope * 0.6 + vec2((fibre - 0.5) * 0.9, 0.0);
		rough = 0.82;
		metal = 0.0;
	}
	if (kind == 26) {
		// Painted boards, upright: the coat flakes along the grain and lets the grey wood show.
		float id = floor(m.x / 0.145);
		float each = fract(sin(id * 91.7) * 437.5);
		float f = fract(m.x / 0.145) - 0.5;
		float joint = smoothstep(0.44 - blur * 3.0, 0.49, abs(f)) * (1.0 - smoothstep(0.02, 0.07, blur));
		float fibre = texture(weather, vec2(m.x * 1.7 + each, m.y * 0.085 + each * 3.0)).b;
		float gone = smoothstep(0.55, 0.63, broad.r * 0.32 + near.r * 0.20 + fibre * 0.34 + wear * 0.20 + streak * 0.10 + (each - 0.5) * 0.12 + (0.6 - ao) * 0.12 + (rusty - 0.3) * 0.15);
		vec3 coat = tint * mix(0.86, 1.10, each) * mix(0.88, 1.08, near.b);
		float cl = dot(coat, vec3(0.3, 0.55, 0.15));
		coat = mix(coat, vec3(cl) * vec3(1.10, 1.06, 0.98), 0.10 + 0.14 * wide.b);
		coat *= mix(vec3(1.0), vec3(0.66, 0.60, 0.50), streak * 0.6);
		vec3 bare = mix(vec3(0.150, 0.122, 0.090), vec3(0.330, 0.285, 0.220), fibre * 0.6 + near.b * 0.4);
		float lip = gone * (1.0 - gone) * 4.0;
		col = mix(coat, bare, gone) * (1.0 - lip * 0.22) * (1.0 - joint * 0.62);
		slope = vec2((fibre - 0.5) * mix(0.15, 0.8, gone) + sign(f) * joint * 0.5, 0.0);
		rough = mix(0.62, 0.9, gone);
		metal = 0.0;
	}
	col *= 1.0 - seam.x * 0.45;
	slope += seam.zw;
	if (kind == 16) {
		// Dents between the frames: the "hungry horse" look of old plating.
		slope += vec2(sin(m.x * 7.85) * 0.075, sin(m.y * 7.2 + sin(m.x * 1.3)) * 0.035) * smoothstep(0.2, 0.7, broad.b);
	}

	vec3 nm = vec3(slope, 0.0);
	nm.z = sqrt(max(0.08, 1.0 - dot(nm.xy, nm.xy)));
	vec3 bump = normalize(TANGENT * nm.x + BINORMAL * nm.y + view_n * nm.z);

	// Soot and dirt in the corners.
	col *= mix(vec3(0.55, 0.53, 0.48), vec3(1.0), smoothstep(0.15, 0.75, ao + (near.r - 0.5) * 0.3));

	// A bank of earth: the grass closes over the stone, bare soil shows between.
	float turf = smoothstep(1.6, 2.4, mossy) * (1.0 - wall);
	if (turf > 0.01) {
		col = mix(col, vec3(0.108, 0.080, 0.050) * mix(0.65, 1.35, near.g), turf * 0.85);
		bump = normalize(mix(bump, view_n, turf * 0.65));
	}

	// Moss, dust and rotten leaves on whatever sees the sky.
	float upb = dot(bump, up_view);
	float bed = smoothstep(0.45, 0.85, upb + (0.5 - height) * 0.3 + (near.b - 0.5) * 0.8 + (broad.r - 0.5) * 0.7) * smoothstep(0.15, 0.4, ao);
	float lush = max(mossy - 0.8, 0.0) * 0.4;           // beyond 0.8 the carpet closes over the bare patches
	bed *= mix(0.12, 1.0, smoothstep(0.42 - lush, 0.60 - lush, broad.b + (near.r - 0.5) * 0.4));
	bed = mix(bed, smoothstep(0.30, 0.52, broad.b * 0.5 + near.b * 0.35 + near.r * 0.15), turf * 0.9);
	float creep = smoothstep(0.78, 1.05, broad.b * 0.5 + (0.85 - ao) * 0.35 + (1.0 - height) * 0.35 + near.b * 0.15) * wall * (info.z > 1.5 ? 0.8 : 0.35);
	float moss = clamp(max(bed, creep) * mossy, 0.0, 1.0);
	if (kind == 24 && pick == 2) {
		moss *= smoothstep(0.05, 0.60, wp.y - rusty);
	}
	if (moss > 0.01) {
		vec2 uvm = (wall > 0.5 ? UV : wp.xz) / 1.35;
		vec4 green = texture(scans, vec3(uvm, 15.0));
		float mk = smoothstep(0.22, 0.6, moss + (green.a - 0.5) * 0.4);
		vec3 hue = mix(vec3(0.092, 0.118, 0.040), vec3(0.150, 0.142, 0.070), smoothstep(0.35, 0.8, near.r));
		hue = mix(hue, vec3(0.14, 0.095, 0.055), smoothstep(0.5, 0.85, near.a) * 0.6);
		hue = mix(hue, vec3(0.098, 0.150, 0.038) * mix(0.7, 1.35, near.b), smoothstep(1.6, 2.4, mossy) * 0.85);      // a bank the grass has taken
		col = mix(col, hue * dot(green.rgb, vec3(0.33)) / 0.095, mk);
		vec3 gn = texture(reliefs, vec3(uvm, 15.0)).rgb;
		bump = normalize(mix(bump, normalize(view_n + TANGENT * (gn.x - 0.5) * 1.3 + BINORMAL * (gn.y - 0.5) * 1.3), mk));
		rough = mix(rough, 0.95, mk);
		metal *= 1.0 - mk;
	}

	// Tide band: wet and dark, weed below, barnacles above.
	float tide = wp.y - water_level + (near.r - 0.5) * 0.5;
	float weed = 1.0 - smoothstep(0.35, 0.95, tide);
	col = mix(col, vec3(0.045, 0.055, 0.022) * mix(0.6, 1.8, near.b), weed * 0.8 * step(-30.0, tide));
	float shells = smoothstep(0.60, 0.74, near.a * 0.6 + near.b * 0.4) * (1.0 - smoothstep(0.7, 1.7, tide)) * smoothstep(-0.1, 0.5, tide);
	col = mix(col, vec3(0.36, 0.34, 0.28) * mix(0.6, 1.1, near.a), shells * 0.8);
	float soaked = 1.0 - smoothstep(0.05, 0.8, tide);
	col *= mix(1.0, 0.6, soaked);
	// Under a roof there is no sky to mirror and no rain to drink.
	float open = kind == 24 ? 1.0 : smoothstep(0.35, 0.85, ao + wall * 0.25);
	if (wet > 0.003) {
		// Rain: stone and rust drink it, flat places shine with thin films of water.
		float film = wet * mix(0.55, 1.0, smoothstep(0.2, 0.8, up)) * (0.55 + 0.45 * smoothstep(0.3, 0.7, broad.g + ao * 0.2)) * mix(0.35, 1.0, open);
		col *= mix(1.0, 0.58, film);
		rough = mix(rough, mix(0.40, 0.14, smoothstep(0.55, 0.75, near.b + (0.5 - height) * 0.4) * smoothstep(0.6, 0.95, up)), film * 0.85);
	}

	ALBEDO = clamp(col, vec3(0.014), vec3(0.62));
	NORMAL = bump;
	ROUGHNESS = mix(clamp(rough, mix(0.32, 0.14, wet), 1.0), 0.22, soaked * 0.65);
	SPECULAR = 0.4 * mix(0.15, 1.0, open);
	METALLIC = metal;
	AO = ao;
	AO_LIGHT_AFFECT = 0.22;
}
