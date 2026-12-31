shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Wrecks of the roads (Blender/friches/works_wrecks.py, plus/epaves.gd): sun-bleached enamel over rust, pitted
// chrome, dead tyres, split leather, and the moss that sits on all of it. COLOR: r = matter, g = occlusion,
// b = wear, a = colour. UV: x = moving part, y = share of moss. Everything is laid from the three sides of the car,
// so that no panel needs unfolding. INSTANCE_CUSTOM: rgb = tint, a = second tone + a number of its own in [0, 1):
// it chooses the doors that hang open, the pieces that are gone, and where the rust has settled.
const vec3 INKS[10] = {
	vec3(0.0), vec3(0.0), vec3(0.030, 0.030, 0.029), vec3(0.50, 0.44, 0.33), vec3(0.150, 0.066, 0.034),
	vec3(0.075, 0.115, 0.080), vec3(0.34, 0.040, 0.028), vec3(0.20, 0.205, 0.195), vec3(0.075, 0.115, 0.170), vec3(0.34, 0.275, 0.170)
};
const vec3 SECONDS[8] = {
	vec3(0.41, 0.355, 0.255), vec3(0.040, 0.043, 0.042), vec3(0.055, 0.095, 0.130), vec3(0.125, 0.030, 0.026),
	vec3(0.040, 0.085, 0.062), vec3(0.33, 0.33, 0.30), vec3(0.16, 0.090, 0.042), vec3(0.20, 0.275, 0.260)
};
uniform sampler2DArray skins : source_color, filter_linear_mipmap, repeat_enable;        // works: 1 and 2 = rusts
uniform sampler2DArray grains : filter_linear_mipmap, repeat_enable;
uniform sampler2DArray scans : source_color, filter_linear_mipmap, repeat_enable;        // walls: layer 15 = moss
uniform sampler2DArray reliefs : filter_linear_mipmap, repeat_enable;
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;                          // r broad, g streaks, b medium, a fine
uniform vec4 hinge_at[16];               // pivot; w = least angle
uniform vec4 hinge_axis[16];             // axis; w = greatest angle
uniform vec4 hinge_odds[16];             // x = share that is open, y = share that is gone
uniform float low_line = 0.62;           // below, the salt of the road has eaten the sheets
uniform float lined = 0.0;               // 1: the inside of the sheets was painted (the coach)
global uniform float wet;

varying flat int kind;
varying flat int ink;
varying vec3 lp;                         // point and normal in the frame of the car, its parts shut
varying vec3 ln;
varying flat vec3 ax;                    // that frame, seen by the camera
varying flat vec3 ay;
varying flat vec3 az;
varying float ao;
varying float wear;
varying float share;
varying flat vec3 tint;
varying flat float own;
varying vec3 up_view;

float roll(float s, float k) {
	return fract(sin(s * 127.1 + k * 311.7) * 4375.85);
}

mat3 turn(vec3 a, float t) {
	float c = cos(t);
	float s = sin(t);
	vec3 k = a * (1.0 - c);
	return mat3(vec3(c + a.x * k.x, a.y * k.x + a.z * s, a.z * k.x - a.y * s), vec3(a.x * k.y - a.z * s, c + a.y * k.y, a.z * k.y + a.x * s), vec3(a.x * k.z + a.y * s, a.y * k.z - a.x * s, c + a.z * k.z));
}

void vertex() {
	kind = clamp(int(COLOR.r * 255.0) / 8, 0, 15);
	ink = clamp(int(COLOR.a * 255.0) / 8, 0, 9);
	ao = COLOR.g;
	wear = COLOR.b;
	share = UV.y;
	own = fract(INSTANCE_CUSTOM.a);
	int pair = clamp(int(INSTANCE_CUSTOM.a), 0, 7);
	tint = ink == 0 ? INSTANCE_CUSTOM.rgb : (ink == 1 ? SECONDS[pair] : INKS[ink]);
	lp = VERTEX;
	ln = NORMAL;
	int part = clamp(int(UV.x), 0, 15);
	mat3 r = mat3(1.0);
	if (part > 0) {
		vec4 at = hinge_at[part];
		vec4 axis = hinge_axis[part];
		vec4 odds = hinge_odds[part];
		float k = float(part);
		if (roll(own, k) < odds.x) {
			r = turn(axis.xyz, mix(at.w, axis.w, roll(own, k + 20.0)));
			VERTEX = at.xyz + r * (VERTEX - at.xyz);
			NORMAL = r * NORMAL;
		}
		if (roll(own, k + 40.0) < odds.y) {
			VERTEX = vec3(0.0, 0.2, 0.0);
		}
	}
	mat3 m = mat3(VIEW_MATRIX) * mat3(MODEL_MATRIX) * r;
	ax = normalize(m[0]);
	ay = normalize(m[1]);
	az = normalize(m[2]);
	up_view = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
}

vec4 noise3(vec3 p, vec3 dx, vec3 dy, vec3 w) {
	vec4 c = vec4(0.0);
	if (w.x > 0.0) c += textureGrad(weather, p.zy, dx.zy, dy.zy) * w.x;
	if (w.y > 0.0) c += textureGrad(weather, p.xz, dx.xz, dy.xz) * w.y;
	if (w.z > 0.0) c += textureGrad(weather, p.xy, dx.xy, dy.xy) * w.z;
	return c;
}

vec4 lay3(sampler2DArray t, float l, vec3 p, vec3 dx, vec3 dy, vec3 w) {
	vec4 c = vec4(0.0);
	if (w.x > 0.0) c += textureGrad(t, vec3(p.zy, l), dx.zy, dy.zy) * w.x;
	if (w.y > 0.0) c += textureGrad(t, vec3(p.xz, l), dx.xz, dy.xz) * w.y;
	if (w.z > 0.0) c += textureGrad(t, vec3(p.xy, l), dx.xy, dy.xy) * w.z;
	return c;
}

// Relief laid from three sides: what it adds to the normal, in the frame of the car.
vec3 bump3(sampler2DArray t, float l, vec3 p, vec3 dx, vec3 dy, vec3 w, out float rough) {
	vec3 s = vec3(0.0);
	rough = 0.0;
	if (w.x > 0.0) { vec3 g = textureGrad(t, vec3(p.zy, l), dx.zy, dy.zy).rgb; s.zy += (g.xy * 2.0 - 1.0) * w.x; rough += g.b * w.x; }
	if (w.y > 0.0) { vec3 g = textureGrad(t, vec3(p.xz, l), dx.xz, dy.xz).rgb; s.xz += (g.xy * 2.0 - 1.0) * w.y; rough += g.b * w.y; }
	if (w.z > 0.0) { vec3 g = textureGrad(t, vec3(p.xy, l), dx.xy, dy.xy).rgb; s.xy += (g.xy * 2.0 - 1.0) * w.z; rough += g.b * w.z; }
	return s;
}

void fragment() {
	vec3 n = normalize(ln);
	vec3 w = pow(abs(n), vec3(5.0));
	w /= w.x + w.y + w.z;
	w = max(w - 0.06, 0.0);
	w /= w.x + w.y + w.z;
	vec3 p = lp + vec3(own * 17.3, 0.0, own * 41.7);
	vec3 dx = dFdx(lp);
	vec3 dy = dFdy(lp);
	bool back = !FRONT_FACING;
	// The painted ceiling does not know of the luggage that lies above it.
	float shade = back ? mix(ao * 0.55, 0.62, lined) : ao;
	vec3 wn = n.x * ax + n.y * ay + n.z * az;
	wn = back ? -wn : wn;
	float up = dot(wn, up_view);
	float wall = 1.0 - smoothstep(0.35, 0.8, abs(up));

	vec4 broad = noise3(p * 0.31, dx * 0.31, dy * 0.31, w);
	vec4 near = noise3(p * 1.35 + 0.37, dx * 1.35, dy * 1.35, w);
	vec4 fine = noise3(p * 5.2 + 0.61, dx * 5.2, dy * 5.2, w);
	// Runs of rain: long strokes down the sides.
	vec3 sp = vec3(1.7, 0.13, 1.7);
	float run = noise3(p * sp, dx * sp, dy * sp, vec3(w.x, 0.0, w.z)).g;
	float streak = smoothstep(0.46, 0.82, run * 0.75 + near.g * 0.25) * wall;

	// Two rusts of the works, one flaky and one smooth, orange where it is young.
	float r1;

	vec3 rust = mix(lay3(skins, 1.0, p * 0.85, dx * 0.85, dy * 0.85, w).rgb * 1.30, lay3(skins, 2.0, p * 0.55, dx * 0.55, dy * 0.55, w).rgb * 1.20, smoothstep(0.35, 0.65, near.b));
	vec3 pits = bump3(grains, 1.0, p * 0.85, dx * 0.85, dy * 0.85, w, r1);
	rust *= mix(0.42, 1.10, broad.g * 0.5 + near.r * 0.5) * vec3(0.80, 0.84, 0.92);
	rust = mix(rust, rust * vec3(1.45, 1.12, 0.78) + vec3(0.012, 0.004, 0.0), smoothstep(0.52, 0.80, near.a * 0.5 + broad.b * 0.5) * 0.7);

	float low = 1.0 - smoothstep(low_line - 0.34, low_line + 0.22, lp.y + (broad.b - 0.5) * 0.3);
	float roof = smoothstep(0.55, 0.95, up);
	float eaten = wear * 0.40 + low * 0.24 + roof * 0.10 + (broad.r - 0.5) * 0.95 + (near.b - 0.5) * 0.42 + (fine.b - 0.5) * 0.15 + (0.75 - shade) * 0.22 + streak * 0.10 + (own - 0.5) * 0.16;

	vec3 col;
	vec3 bump = vec3(0.0);
	float rough = 0.6;
	float metal = 0.0;
	float shine = 0.5;
	if (back && kind == 0) {
		// Inside of the sheets: red lead, then rust.
		float off = smoothstep(0.35, 0.6, near.r * 0.5 + broad.r * 0.5);
		vec3 inner = vec3(0.085, 0.042, 0.030);
		if (lined > 0.5) {
			// Cream above, the green of waiting rooms below the windows; the leaks have run down.
			inner = mix(vec3(0.140, 0.205, 0.165), vec3(0.480, 0.425, 0.320), step(1.36, lp.y)) * (0.80 + 0.35 * near.b);
			inner = mix(inner, inner * vec3(0.60, 0.47, 0.34), streak * 0.6);
			off = smoothstep(0.60, 0.65, near.r * 0.40 + broad.r * 0.45 + fine.b * 0.15 + (1.0 - shade) * 0.05);
			inner = mix(inner, inner * vec3(0.72, 0.52, 0.36), smoothstep(0.42, 0.62, near.r * 0.40 + broad.r * 0.45 + fine.b * 0.15) * (1.0 - off));
		}
		col = mix(inner, rust * 0.7, off);
		bump = pits * mix(0.8 * (1.0 - lined), 0.9, off);
		rough = mix(0.92 - lined * 0.35, 0.92, off);
		shine = 0.3;
	} else if (kind == 0) {
		float gone = smoothstep(0.285, 0.330, eaten);
		float stain = smoothstep(-0.06, 0.30, eaten) * (1.0 - gone);
		float lip = smoothstep(0.235, 0.285, eaten) * (1.0 - gone);
		vec3 coat = tint;
		float cl = dot(coat, vec3(0.3, 0.55, 0.15));
		// The sun has drunk the top, the shade has kept the colour.
		float pale = clamp(0.06 + roof * 0.26 + (near.r - 0.5) * 0.5 + (broad.a - 0.5) * 0.4, 0.0, 0.50);
		coat = mix(coat, mix(vec3(cl), coat, 0.55) * vec3(1.12, 1.08, 1.0) + vec3(0.030, 0.029, 0.026), pale);
		coat *= 0.72 + 0.34 * near.b;
		coat = mix(coat, coat * vec3(0.52, 0.42, 0.32) + rust * 0.20, streak * 0.60);
		coat = mix(coat, coat * vec3(0.80, 0.56, 0.36) + rust * 0.30, stain * 0.55);
		coat = mix(coat, coat * 0.55 + vec3(0.135, 0.120, 0.100), lip * 0.70);        // undercoat along the scabs
		// Dust of the road.
		coat = mix(coat, vec3(0.135, 0.112, 0.080), low * smoothstep(0.35, 0.75, near.r) * 0.45);
		col = mix(coat, rust, gone);
		bump = mix((vec3(near.r, near.b, near.a) - 0.5) * 0.10, pits * 1.0, gone);
		bump += (fine.rgb - 0.5) * (0.08 + lip * 0.6);
		rough = mix(0.36 + pale * 0.35 + near.a * 0.14 + streak * 0.12, 0.93, gone);
		shine = mix(0.55, 0.3, gone);
	} else if (kind == 1) {
		float bare = smoothstep(0.10, 0.20, eaten - 0.02);
		vec3 coat = ink == 0 ? vec3(0.050, 0.047, 0.043) : tint;
		col = mix(coat * (0.7 + 0.6 * near.b), rust, bare);
		bump = pits * mix(0.35, 1.0, bare);
		rough = mix(0.62, 0.94, bare);
		shine = 0.35;
	} else if (kind == 2) {
		float pit = smoothstep(0.24, 0.40, wear * 0.28 + (near.r - 0.5) * 0.85 + (fine.r - 0.5) * 0.75 + (0.7 - shade) * 0.2 + low * 0.10 + 0.05);
		vec3 bright = mix(vec3(0.60, 0.59, 0.56), vec3(0.36, 0.31, 0.24), smoothstep(0.3, 0.7, near.b));
		col = mix(bright, rust, pit);
		bump = mix((near.rgb - 0.5) * 0.10, pits, pit);
		rough = mix(0.20 + near.a * 0.16, 0.9, pit);
		metal = 0.92 * (1.0 - pit);
	} else if (kind == 3) {
		col = mix(vec3(0.030, 0.029, 0.027), vec3(0.115, 0.105, 0.088), smoothstep(0.35, 0.8, near.r * 0.6 + broad.b * 0.4));
		float split = smoothstep(0.70, 0.78, fine.b * 0.5 + near.b * 0.5);
		col *= 1.0 - split * 0.6;
		bump = (fine.rgb - 0.5) * 0.45;
		rough = 0.90;
		shine = 0.25;
	} else if (kind == 4) {
		// Leather: creased, bleached, burst along the seams, the straw showing.
		float burst = smoothstep(0.60, 0.66, near.r * 0.5 + broad.b * 0.3 + fine.b * 0.2 + (wear - 0.6) * 0.2);
		vec3 hide = tint * (0.55 + 0.95 * near.b);
		hide = mix(hide, vec3(dot(hide, vec3(0.34))) + 0.035, 0.30 * broad.r + roof * 0.12);
		float crease = abs(near.a - 0.5);
		hide *= mix(0.55, 1.0, smoothstep(0.0, 0.05, crease));
		col = mix(hide, vec3(0.255, 0.190, 0.100) * (0.55 + 0.9 * fine.a), burst);
		bump = (near.rgb - 0.5) * 0.35 + (fine.rgb - 0.5) * mix(0.25, 1.0, burst);
		rough = mix(0.58, 0.96, burst);
		shine = 0.35;
	} else if (kind == 5 || kind == 8) {
		// Lined board and felt: stained by the leaks.
		float ring = abs(near.r * 0.55 + broad.b * 0.45 - 0.5);
		col = tint * (0.62 + 0.55 * near.b);
		col = mix(col * vec3(0.55, 0.47, 0.36), col, smoothstep(0.0, 0.05, ring) * 0.6 + 0.4 * broad.r);
		bump = (fine.rgb - 0.5) * 0.3;
		rough = 0.94;
		shine = 0.25;
	} else if (kind == 6) {
		// Dull glass of the lamps, ribbed, milky with dust.
		float dust = smoothstep(0.35, 0.8, near.r);
		vec3 deep = ink == 0 ? vec3(0.32, 0.35, 0.32) : tint;
		col = mix(deep, vec3(0.30, 0.27, 0.21), dust * 0.55);
		bump = vec3(sin(lp.x * 210.0) * 0.16, 0.0, 0.0) + (near.rgb - 0.5) * 0.1;
		rough = mix(0.12, 0.55, dust);
		shine = 0.75;
	} else {
		float chip = smoothstep(0.30, 0.33, (near.r - 0.5) * 0.8 + (fine.b - 0.5) * 0.5 + wear * 0.25);
		col = mix(tint * (0.80 + 0.35 * near.b), rust, chip);
		bump = pits * chip * 0.8;
		rough = mix(0.34, 0.9, chip);
	}

	// Corners keep the dirt.
	col *= mix(vec3(0.46, 0.43, 0.38), vec3(1.0), smoothstep(0.10, 0.62, shade + (near.r - 0.5) * 0.25));

	// Moss, on whatever sees the sky, thicker where water stands.
	vec3 q = n + bump;
	float bed = smoothstep(0.30, 0.80, up + (near.b - 0.5) * 0.5 + (broad.g - 0.5) * 0.5) * smoothstep(0.10, 0.30, ao);
	// It starts in the hollows and the joints, then spreads in broad cushions; around it, a green film.
	float hold = 0.5 - (broad.r - 0.5) * 0.95 - (near.r - 0.5) * 0.45 - (fine.b - 0.5) * 0.14 + (share - 0.5) * 0.55 + (0.80 - ao) * 0.75 + (own - 0.5) * 0.10;
	float carpet = smoothstep(0.50, 0.72, hold);
	float film_ = back ? 0.0 : smoothstep(0.18, 0.62, hold) * smoothstep(-0.25, 0.75, up + (near.g - 0.5) * 0.5);
	col = mix(col, col * vec3(0.62, 0.72, 0.36) + vec3(0.012, 0.018, 0.003), film_ * 0.72);
	rough = mix(rough, 0.88, film_ * 0.7);
	metal *= 1.0 - film_ * 0.5;
	float moss = back ? 0.0 : bed * carpet;
	moss = max(moss, (1.0 - smoothstep(0.02, 0.16, lp.y + (near.r - 0.5) * 0.16)) * 0.8 * float(kind == 3 || kind == 0));
	if (moss > 0.01) {
		float dull;
		vec4 green = lay3(scans, 15.0, p * 0.9, dx * 0.9, dy * 0.9, w);
		float mk = smoothstep(0.18, 0.72, moss + (green.a - 0.5) * 0.45);
		vec3 hue = mix(vec3(0.062, 0.092, 0.026), vec3(0.118, 0.124, 0.046), smoothstep(0.35, 0.8, near.r));
		hue = mix(hue, vec3(0.140, 0.092, 0.050), smoothstep(0.55, 0.85, near.a) * 0.65);                          // dead leaves
		col = mix(col, hue * dot(green.rgb, vec3(0.33)) / 0.085, mk);
		vec3 tuft = bump3(reliefs, 15.0, p * 0.9, dx * 0.9, dy * 0.9, w, dull);
		q = mix(q, n + tuft * 1.1, mk);
		rough = mix(rough, 0.96, mk);
		metal *= 1.0 - mk;
		shine = mix(shine, 0.3, mk);
	}
	if (wet > 0.003) {
		float film = wet * mix(0.5, 1.0, smoothstep(0.2, 0.8, up)) * smoothstep(0.15, 0.5, ao);
		col *= mix(1.0, mix(0.58, 0.85, float(kind == 2 || kind == 6)), film);
		rough = mix(rough, mix(0.34, 0.12, smoothstep(0.45, 0.70, near.b)), film * 0.85);
	}
	vec3 view = q.x * ax + q.y * ay + q.z * az;
	ALBEDO = clamp(col, vec3(0.012), vec3(0.65));
	NORMAL = normalize(back ? -view : view);
	ROUGHNESS = clamp(rough, 0.10, 1.0);
	METALLIC = metal;
	SPECULAR = shine * mix(0.2, 1.0, smoothstep(0.1, 0.6, shade));
	AO = shade;
	AO_LIGHT_AFFECT = 0.30;
}
