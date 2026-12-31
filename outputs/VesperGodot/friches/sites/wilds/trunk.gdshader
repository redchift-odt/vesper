shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Bark of the giant trees (outputs/Blender/friches/wilds_kit.py). UV = (turns around the limb,
// metres along it); COLOR: r occlusion, g junction of two limbs, b log2 of the radius, a bark (1)
// or bare wood of a hollow (0). The scan is repeated a whole number of times around the limb,
// twice as often every time the girth doubles, so it never stretches.
uniform sampler2D albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D relief : filter_linear_mipmap_anisotropic, repeat_enable;       // blue = height
uniform sampler2D detail : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D detail_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D moss : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D moss_n : filter_linear_mipmap_anisotropic, repeat_enable;       // blue = height
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;      // r wide clouds, g streaks along v, b patches, a grain
uniform float tile = 3.4;
uniform vec3 tint : source_color = vec3(1.0);
uniform float gain = 1.0;
uniform float mossy = 1.0;
uniform float rings = 0.0;           // metres between the scars left by the old leaves of a palm
instance uniform float foot : instance_index(5) = 0.0;   // height where the trunk leaves the ground
uniform vec3 heart_wood : source_color = vec3(0.47, 0.415, 0.345);
global uniform float wet;
varying vec3 wp;
varying vec3 wn;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

vec3 bark_at(vec2 uv, out vec3 n) {
	n = texture(relief, uv).rgb;
	return texture(albedo, uv).rgb;
}

void fragment() {
	float ao = COLOR.r;
	float r = exp2(COLOR.b * 8.0 - 4.0);
	float k = log2(max(6.2832 * r / tile, 0.26));
	float k0 = floor(k);
	float f = smoothstep(0.35, 0.65, k - k0);
	float around = max(1.0, exp2(k0));
	float dist = length(CAMERA_POSITION_WORLD - wp);
	float high = wp.y - foot;
	vec2 uv = vec2(UV.x * around, -UV.y / tile);
	vec3 na;
	vec3 nb;
	vec3 col = bark_at(uv, na);
	vec3 more = bark_at(vec2(UV.x * around * 2.0, -UV.y / tile + 0.37), nb);
	col = mix(col, more, f);
	vec3 nt = mix(na, nb, f);
	// Wide plates: the same scan read three times larger, for whoever stands far enough to see the whole trunk.
	vec3 plates_n;
	vec3 plates = bark_at(vec2(UV.x * max(1.0, floor(around * 0.34)), -UV.y / tile * 0.30 + 0.21), plates_n);
	float crack = plates_n.b * 0.62 + nt.b * 0.38;
	vec2 along = vec2(UV.x * around, UV.y / tile);
	vec4 wide = texture(weather, along * vec2(0.16, 0.055));
	vec4 mid = texture(weather, along * vec2(0.62, 0.31) + 0.37);
	float lum = dot(col, vec3(0.3, 0.55, 0.15));
	col = mix(vec3(lum), col, 0.62) * tint * gain;
	// Grey where it is old and dry, umber where the water runs.
	col *= mix(vec3(0.74, 0.62, 0.50), vec3(1.28, 1.25, 1.18), smoothstep(0.25, 0.75, wide.r * 0.65 + mid.b * 0.35));
	col *= mix(0.34, 1.22, smoothstep(0.06, 0.62, crack));
	vec3 n = NORMAL;
	vec3 nm = vec3((nt.xy * 2.0 - 1.0) * 1.25 + (plates_n.xy * 2.0 - 1.0) * 0.95, 0.0);
	// Fine cracks seen from close by.
	float near = 1.0 - smoothstep(5.0, 22.0, dist);
	if (near > 0.01) {
		vec2 uvd = vec2(UV.x * max(1.0, round(6.2832 * r / 0.9)), -UV.y / 0.9);
		vec3 d = texture(detail, uvd).rgb;
		vec3 dn = texture(detail_n, uvd).rgb;
		col *= mix(1.0, clamp(dot(d, vec3(0.333)) / 0.13, 0.5, 1.6), near * 0.6);
		nm.xy += (dn.xy * 2.0 - 1.0) * near * 0.7;
	}
	if (rings > 0.0) {
		float s = fract(UV.y / rings + 0.35 * sin(UV.x * 6.2832) + 0.12 * sin(UV.x * 18.85 + floor(UV.y / rings)));
		float scar = smoothstep(0.0, 0.10, s) * smoothstep(1.0, 0.72, s);
		float plain = smoothstep(14.0, 40.0, dist);
		col = mix(vec3(dot(col, vec3(0.33))), col, 0.45) * mix(mix(0.42, 1.18, scar), 0.95, plain);
		nm.y += (smoothstep(0.80, 1.0, s) - smoothstep(0.12, 0.0, s)) * 0.9 * (1.0 - plain);
		nm.x *= 0.5;
	}
	// Bare wood: amber inside the hollows, silver on the dead head, with its long fibres.
	float bare = 1.0 - COLOR.a;
	float b = 0.0;
	vec3 fibre = wn;
	if (bare > 0.01) {
		// Read from three sides: the coordinates of the limb mean nothing on the floor and vaults of a hollow.
		vec3 q = pow(max(abs(wn), 0.0), vec3(6.0));
		q /= q.x + q.y + q.z;
		vec2 u0 = wp.xz / 1.4;
		vec2 u1 = vec2(wp.z / 1.3, -wp.y / 4.6);
		vec2 u2 = vec2(wp.x / 1.3, -wp.y / 4.6);
		vec3 w = texture(detail, u0).rgb * q.y + texture(detail, u1).rgb * q.x + texture(detail, u2).rgb * q.z;
		vec3 wn2 = texture(detail_n, u0).rgb * q.y + texture(detail_n, u1).rgb * q.x + texture(detail_n, u2).rgb * q.z;
		float split = texture(weather, vec2(wp.z * 0.26, wp.y * 0.035)).g * q.x + texture(weather, vec2(wp.x * 0.26, wp.y * 0.035)).g * q.z + 0.4 * q.y;
		float years = texture(weather, wp.xz * 0.09 + wp.y * vec2(0.05, 0.07)).r;
		vec3 wood = mix(heart_wood * mix(0.55, 1.15, years), vec3(0.27, 0.26, 0.235), smoothstep(43.0, 52.0, high));
		wood *= clamp(dot(w, vec3(0.333)) / 0.13, 0.45, 1.45) * mix(0.42, 1.12, smoothstep(0.12, 0.42, split));
		b = smoothstep(0.30, 0.70, bare + (nt.b - 0.5) * 0.4);
		col = mix(col, wood, b);
		nm.xy *= 1.0 - b;
		vec2 f = (wn2.xy * 2.0 - 1.0) * 0.85;
		fibre = normalize(wn + vec3(f.x * (q.y + q.z), f.y * (q.x + q.z), f.x * q.x - f.y * q.y));
	}
	nm.xy *= mix(1.0, 0.65, smoothstep(40.0, 160.0, dist));
	nm.z = sqrt(max(0.10, 1.0 - dot(nm.xy, nm.xy)));
	vec3 bump = normalize(TANGENT * nm.x + BINORMAL * nm.y + n * nm.z);
	bump = normalize(mix(bump, (VIEW_MATRIX * vec4(fibre, 0.0)).xyz, b));
	float up = (vec4(bump, 0.0) * VIEW_MATRIX).y * 0.45 + wn.y * 0.75;
	float low = 1.0 - smoothstep(0.5, 7.0 + wide.b * 9.0, high);
	// Lichen on the dry faces: small crisp maps, pale green, a few of rust.
	float dry = smoothstep(0.55, -0.1, wn.y) * (1.0 - low * 0.8) * COLOR.a;
	vec4 maps = texture(weather, along * vec2(2.3, 2.1) + 0.11);
	vec4 crumbs = texture(weather, along * vec2(6.0, 6.3));
	float crust = maps.b * 0.52 + crumbs.b * 0.24 + crumbs.a * 0.12 + (wide.r - 0.5) * 0.50 + (nt.b - 0.4) * 0.20;
	float lichen = smoothstep(0.56, 0.64, crust) * dry * mix(0.46, 0.24, smoothstep(12.0, 60.0, dist));
	col = mix(col, mix(vec3(0.190, 0.215, 0.150), vec3(0.265, 0.265, 0.215), crumbs.b), lichen);
	// Moss: thick on whatever faces the sky, up the damp foot, and in the creases between the limbs.
	vec3 a = pow(max(abs(wn), 0.0), vec3(5.0));
	a /= a.x + a.y + a.z;
	vec2 p0 = wp.xz / 0.80;
	vec2 p1 = vec2(wp.z, -wp.y) / 0.80;
	vec2 p2 = vec2(wp.x, -wp.y) / 0.80;
	vec3 mn0 = texture(moss_n, p0).rgb;
	vec3 mn1 = texture(moss_n, p1).rgb;
	vec3 mn2 = texture(moss_n, p2).rgb;
	float mh = mn0.b * a.y + mn1.b * a.x + mn2.b * a.z;
	float cloud = texture(weather, p0 * 0.035 + p1 * 0.013).r * 0.5 + texture(weather, p0 * 0.11 + vec2(p1.y * 0.07, 0.0)).b * 0.5;
	float damp = up * 0.92 + low * 0.34 + (cloud - 0.5) * 1.05 + COLOR.g * 0.10 - wn.x * 0.10 + (1.0 - ao) * 0.10;
	damp = (damp - 0.05 + (texture(weather, p0 * 0.26 + p1 * 0.085).b - 0.5) * 0.42) * mix(1.0, 0.8, bare) - (1.0 - mossy) * 0.5 - smoothstep(24.0, 60.0, high) * 0.26;
	float edge = damp + (mh - 0.5) * 0.34 + (0.45 - crack) * 0.30 * (1.0 - b);
	float m = smoothstep(0.42, 0.50, edge);
	col *= 1.0 - 0.45 * smoothstep(0.24, 0.42, edge) * (1.0 - m);
	if (m > 0.0) {
		vec3 g = texture(moss, p0).rgb * a.y + texture(moss, p1).rgb * a.x + texture(moss, p2).rgb * a.z;
		// Cushions: a second, wider reading of the relief gives the carpet its swellings.
		vec3 big = texture(moss_n, p0 * 0.16).rgb * a.y + texture(moss_n, p1 * 0.16).rgb * a.x + texture(moss_n, p2 * 0.16).rgb * a.z;
		vec3 hue = mix(vec3(0.66, 0.70, 0.62), vec3(1.06, 0.96, 0.74), smoothstep(0.3, 0.75, cloud + (big.b - 0.5) * 0.5));
		hue = mix(hue, vec3(1.15, 0.86, 0.52), smoothstep(0.62, 0.80, texture(weather, p0 * 0.020).b) * 0.7);
		g *= 0.56 * hue * mix(0.55, 1.15, smoothstep(0.42, 0.85, edge)) * mix(0.72, 1.16, big.b);
		g = mix(vec3(dot(g, vec3(0.3, 0.55, 0.15))), g, 0.76);
		col = mix(col, g, m);
		vec3 world_n = wn;
		vec2 q0 = (mn0.xy * 2.0 - 1.0) * a.y;
		vec2 q1 = (mn1.xy * 2.0 - 1.0) * a.x;
		vec2 q2 = (mn2.xy * 2.0 - 1.0) * a.z;
		vec2 w0 = (big.xy * 2.0 - 1.0) * 0.8;
		world_n += vec3(q0.x + q2.x + w0.x * a.y, q1.y + q2.y, -q0.y + q1.x - w0.y * a.y) * 0.95;
		bump = normalize(mix(bump, normalize((VIEW_MATRIX * vec4(world_n, 0.0)).xyz), m));
	}
	// Dark tracks of the rain under the forks.
	float track = smoothstep(0.58, 0.82, texture(weather, vec2(UV.x * around * 0.8, UV.y * 0.012)).g) * (1.0 - m) * (1.0 - b);
	col *= mix(1.0, 0.55, track * smoothstep(0.5, 0.0, abs(wn.y)));
	col *= mix(1.0, 0.62, wet * (1.0 - 0.4 * m));
	ALBEDO = clamp(col, vec3(0.010), vec3(0.55));
	NORMAL = bump;
	ROUGHNESS = mix(0.92, 0.55, wet * (1.0 - m) * 0.8);
	SPECULAR = 0.22;
	AO = mix(0.12, 1.0, ao) * mix(1.0, mix(0.55, 1.0, crack), 1.0 - m);
	AO_LIGHT_AFFECT = 0.35;
	// A little light goes through the leaves of the moss.
	BACKLIGHT = vec3(0.05, 0.06, 0.012) * m;
}
