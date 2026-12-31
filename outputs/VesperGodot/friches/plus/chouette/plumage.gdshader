shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx, alpha_to_coverage;
#include "res://friches/noise.gdshaderinc"
#include "res://friches/sway.gdshaderinc"
// The owl (plus/chouette). One mesh, no skeleton: every feather knows where it grows (beast_chouette.py) and
// this shader places it from a few joints worked out by oiseau.gd. Space: x right, y towards the head, z the back.
// COLOR: tint, a: shade. CUSTOM2: tint of the marks, a: piece (0 body, 1 wing, 2 tail, 3 leg, 4 foot, 5 eye, 6 lid, 7 horn).
// Atlas: r marks, g detail, b what the light goes through, a outline.
uniform sampler2D plumes : filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D relief : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 wp[4];                 // right wing: shoulder, elbow, wrist, end of the hand (the left one is its mirror)
uniform vec3 wn[4];                 // its upper side there
uniform vec3 wd[4];                 // where the feathers point there
uniform float closed = 0.0;         // 1 wing folded: its small feathers lie longer over each other
uniform float load = 0.0;           // the air bends the quills
uniform vec3 tail_at = vec3(0.0, -0.062, 0.046);
uniform vec3 tail_dir = vec3(0.0, -0.96, 0.28);
uniform vec3 tail_up = vec3(0.0, 0.28, 0.96);
uniform float fan = 0.12;
uniform vec3 hip[2];
uniform vec3 ankle[2];
uniform vec3 foot[2];
uniform vec3 foot_dir[2];
uniform vec3 foot_up[2];
uniform float grip[2];              // curve of what the toes hold: 1 / radius, 0 on the flat
uniform vec4 turn = vec4(0.0);      // head: yaw round the body, pitch, yaw round itself, roll
uniform vec3 crane = vec3(0.0);     // head carried aside
uniform float fluff = 0.0;          // -1 sleek .. 1 a ball
uniform float breath = 0.0;
uniform float throat = 0.0;         // swells when she calls
uniform float blink = 0.0;
uniform float pupil = 0.45;
uniform vec4 bough = vec4(0.0);     // the tree she sits in: its foot, w how much its branch moves (bend x carry)
uniform vec3 hold_at = vec3(0.0);
global uniform float night;
global uniform float wet;
varying vec3 tint;
varying vec3 ink;
varying float shade;
varying float ring;
varying vec3 own;
varying vec3 sight;
varying flat int part;
varying float seed;
varying float polish;                // what mirrors at the surface
varying float edge;                  // light caught by the down along the outline

const vec3 NECK = vec3(0.0, 0.196, 0.004);
const vec3 BALL = vec3(0.02703, 0.21765, -0.04488);

vec3 about_x(vec3 p, float a) { float s = sin(a), c = cos(a); return vec3(p.x, p.y * c - p.z * s, p.y * s + p.z * c); }
vec3 about_y(vec3 p, float a) { float s = sin(a), c = cos(a); return vec3(p.x * c + p.z * s, p.y, -p.x * s + p.z * c); }
vec3 about_z(vec3 p, float a) { float s = sin(a), c = cos(a); return vec3(p.x * c - p.y * s, p.x * s + p.y * c, p.z); }
vec3 face(vec3 p, float w) { return about_y(about_x(about_y(about_z(p, turn.w * w), turn.z * w), turn.y * w), turn.x * w); }
vec3 unface(vec3 p) { return about_z(about_y(about_x(about_y(p, -turn.x), -turn.y), -turn.z), -turn.w); }

void vertex() {
	part = int(CUSTOM2.a + 0.01);
	tint = COLOR.rgb * COLOR.rgb * (COLOR.rgb * 0.305 + 0.682) + COLOR.rgb * 0.0125;
	ink = CUSTOM2.rgb * CUSTOM2.rgb * (CUSTOM2.rgb * 0.305 + 0.682) + CUSTOM2.rgb * 0.0125;
	shade = COLOR.a;
	vec4 a = CUSTOM0;
	vec4 b = CUSTOM1;
	vec3 p = VERTEX;
	vec3 n = NORMAL;
	ring = -1.0;
	own = b.xyz;
	sight = vec3(0.0);
	seed = a.w;
	if (part == 1) {
		int i = min(int(a.x), 2);
		float f = a.x - float(i);
		vec3 bone = mix(wp[i], wp[i + 1], f);
		vec3 lead = a.x < 2.0 ? mix(wp[0], wp[2], a.x * 0.5) : bone;
		vec3 up = normalize(mix(wn[i], wn[i + 1], f));
		vec3 d = normalize(mix(wd[i], wd[i + 1], f));
		d = normalize(d - up * dot(d, up));
		float pad = 0.013 * (1.0 - 0.6 * smoothstep(2.0, 3.0, a.x));
		vec3 base = mix(lead - d * pad, bone + d * 0.007, b.x);
		vec3 across = cross(up, d);
		a.w *= a.y == 0.0 && a.z == 0.0 ? 1.0 - 1.3 * closed : 1.0;      // the bare arm sinks under its feathers
		a.y *= 1.0 + 0.75 * closed * step(b.x, 0.9) * smoothstep(2.3, 1.6, a.x);
		float bend = load * (0.35 + 0.65 * smoothstep(1.5, 3.0, a.x)) - b.z;
		p = base + d * a.y + across * (a.z + b.w * a.y * a.y) + up * (a.w + a.z * b.y + bend * a.y * a.y);
		n = normalize(up * (NORMAL.z < 0.0 ? -1.0 : 1.0) * 1.0 - (NORMAL.z < 0.0 ? -1.0 : 1.0) * (across * (b.y - a.z * 5.0) + d * 2.0 * bend * a.y));
		if (fract(CUSTOM2.a) > 0.1) {
			p.x = -p.x;
			n.x = -n.x;
		}
		seed = fract(a.x * 7.31);
	} else if (part == 2) {
		vec3 sideways = cross(tail_up, tail_dir);
		float an = a.x * fan;
		vec3 d = tail_dir * cos(an) + sideways * sin(an);
		vec3 across = cross(tail_up, d);
		p = tail_at + sideways * a.x * 0.013 + d * a.y + across * a.z + tail_up * (a.w + a.z * b.x - (b.y - load * 0.6) * a.y * a.y);
		n = normalize(tail_up * NORMAL.z + across * a.z * 6.0 * NORMAL.z);
		seed = fract(a.x * 5.7 + 0.5);
	} else if (part == 3 || part == 4) {
		int k = b.w > 0.0 ? 0 : 1;
		if (part == 3) {
			vec3 one = normalize(ankle[k] - hip[k]);
			vec3 two = normalize(foot[k] + foot_up[k] * 0.006 - ankle[k]);
			vec3 axis = normalize(mix(one, two, smoothstep(0.75, 1.25, a.x)));
			vec3 centre = a.x < 1.0 ? mix(hip[k], ankle[k], a.x) : mix(ankle[k], foot[k] + foot_up[k] * 0.006, a.x - 1.0);
			vec3 lat = normalize(cross(axis, foot_dir[k]) + vec3(1e-4, 0.0, 0.0));
			vec3 ahead = cross(lat, axis);
			p = centre + lat * a.y + ahead * a.z + axis * a.w;
			n = normalize(lat * b.x + axis * b.y + ahead * b.z);
		} else {
			vec3 lat = cross(foot_dir[k], foot_up[k]);
			vec3 d = foot_dir[k] * cos(a.x) + lat * sin(a.x);
			float cu = max(grip[k], 0.01);
			float an = cu * a.y;
			vec3 up = foot_up[k] * cos(an) + d * sin(an);
			vec3 s = cross(d, foot_up[k]);
			p = foot[k] + d * sin(an) / cu - foot_up[k] * (1.0 - cos(an)) / cu + s * a.z + up * a.w;
			n = normalize(s * b.x + up * b.z);
		}
		seed = 0.5;
	} else {
		float w = a.x * (part == 0 && VERTEX.z < 0.0 ? mix(1.0, 0.25 + 0.75 * smoothstep(0.155, 0.196, VERTEX.y), abs(turn.y)) : 1.0);      // the bib follows the breast
		if (part == 0) {
			float loose = fluff < 0.0 ? fluff * 0.0032 * a.y : fluff * (0.0035 + 0.0075 * a.y);
			p += b.xyz * loose * (1.0 - 0.55 * w);
			p += b.xyz * breath * 0.0022 * (1.0 - w) * (1.0 - 0.5 * smoothstep(0.0, 0.05, p.z));
			p += vec3(0.0, -0.25, -1.0) * throat * a.z * 0.013;
			ring = b.w;
		} else if (part == 6) {
			vec3 c = BALL * vec3(a.y, 1.0, 1.0);
			vec3 look = normalize(vec3(a.y * 0.20, 0.02, -1.0));
			vec3 right = normalize(cross(look, vec3(0.0, 1.0, 0.0)));
			float an = (a.z > 0.0 ? 1.45 : -0.85) * (1.0 - blink * (a.z > 0.0 ? 1.0 : 0.95));
			float s = sin(an), co = cos(an);
			vec3 q = p - c;
			p = c + q * co + cross(right, q) * s + right * dot(right, q) * (1.0 - co);
			n = n * co + cross(right, n) * s + right * dot(right, n) * (1.0 - co);
			seed = a.z > 0.0 ? 1.0 - a.w : a.w;
		} else if (part == 5) {
			vec3 look = normalize(vec3(a.y * 0.20, 0.02, -1.0));
			vec3 right = normalize(cross(look, vec3(0.0, 1.0, 0.0)));
			vec3 up = cross(right, look);
			vec3 eye = (inverse(MODELVIEW_MATRIX) * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
			vec3 at = NECK + crane + face(p - NECK, 1.0);
			vec3 v = unface(normalize(eye - at));
			sight = vec3(dot(v, right), dot(v, up), dot(v, -look));
			seed = a.y;
		}
		p = NECK + crane * w + face(p - NECK, w);
		n = face(n, w);
	}
	if (bough.w > 0.0) {                 // the branch rocks in the wind (sway.gdshaderinc): she rocks with it
		float own_ = hash13(floor(bough.xyz * 3.0) + 0.5);
		vec3 move = sway(bough.xyz, own_, sway_gust(hold_at.xz, TIME), TIME, bough.w, 1.0);
		mat3 basis = mat3(MODEL_MATRIX);
		p += transpose(basis) * move / max(dot(basis[0], basis[0]), 0.0001);
	}
	VERTEX = p;
	NORMAL = n;
}

float hash(float x) { return fract(sin(x * 127.1) * 43758.5453); }
float thread(float x) { float i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f); return mix(hash(i), hash(i + 1.0), f); }

void fragment() {
	if (part == 5) {
		// the ball: a clear cornea, and the iris behind it
		vec3 o = normalize(own);
		vec3 r = refract(-normalize(sight), o, 0.75);
		float t = (-0.66 - o.z) / min(r.z * -1.0, -0.05) * -1.0;
		vec2 q = o.xy + r.xy * max(t, 0.0);
		float d = length(q);
		float an = atan(q.y, q.x) * 6.0 / PI;
		float fibre = thread(an * 9.0 + 40.0) * 0.6 + thread(an * 23.0 + 90.0) * 0.4;
		float open = pupil * 0.62;
		vec3 iris = mix(vec3(0.80, 0.30, 0.030), vec3(0.42, 0.115, 0.008), smoothstep(open, 0.70, d));
		iris = mix(iris, vec3(0.95, 0.50, 0.085), smoothstep(open + 0.10, open + 0.02, d) * 0.7);
		iris *= 0.62 + 0.65 * fibre;
		iris *= 1.0 - 0.88 * smoothstep(0.58, 0.74, d);
		vec3 c = mix(vec3(0.004), iris, smoothstep(open - 0.018, open + 0.018, d));
		ALPHA = 1.0;
		ALPHA_SCISSOR_THRESHOLD = 0.22;
		ALPHA_ANTIALIASING_EDGE = 0.30;
		ALPHA_TEXTURE_COORDINATE = vec2(0.0);
		ALBEDO = c * 0.55;
		NORMAL = normalize(NORMAL);
		vec3 back = reflect(-VIEW, NORMAL);
		float glint = smoothstep(0.90, 0.955, dot(back, normalize(vec3(-0.42, 0.62, 0.66)))) + 0.35 * smoothstep(0.955, 0.985, dot(back, normalize(vec3(0.45, -0.25, 0.85))));
		float shine = pow(max(-normalize(sight).z, 0.0), 5.0);
		EMISSION = c * mix(0.30, 0.10 + 0.22 * shine, night) + vec3(0.85, 0.92, 1.0) * glint * mix(0.85, 0.10, night);
		ROUGHNESS = 0.04;
		SPECULAR = 0.6;
		polish = 0.048;
		edge = 0.0;
	} else {
		vec4 t = texture(plumes, UV);
		vec2 lod = textureQueryLod(plumes, UV);
		float cover = clamp(t.a * (1.0 + max(lod.x, 0.0) * 0.28), 0.0, 1.0);
		if (part == 7 || part == 6) {
			cover = 1.0;
		}
		ALPHA = cover;
		ALPHA_SCISSOR_THRESHOLD = 0.22;
		ALPHA_ANTIALIASING_EDGE = 0.30;
		ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(plumes, 0));
		vec3 base = tint;
		vec3 mark = ink;
		if (part == 1 && !FRONT_FACING) {          // seen from below the quills are pale, barred with brown
			base = mix(base, vec3(0.50, 0.40, 0.29), 0.62);
			mark = mix(mark, vec3(0.74, 0.65, 0.52), 0.5);
		}
		vec3 c = mix(base, mark, t.r) * (t.g * 2.0);
		if (ring > 0.0) {                          // the disc, ringed like a cut trunk
			float k = 0.5 + 0.5 * sin(ring * 21.5 - 1.3);
			c *= mix(vec3(1.0), vec3(0.50, 0.38, 0.29), smoothstep(0.52, 0.98, k) * smoothstep(0.38, 0.52, ring) * 0.62);
			c *= mix(1.0, 0.62, smoothstep(0.88, 1.03, ring));
		}
		if (part == 6) {                           // lids: pale down, a dark lash
			float row = thread(own.x * 46.0 + floor(seed * 9.0) * 17.3) * (1.0 - 0.45 * fract(seed * 9.0));
			c = mix(tint * (0.62 + 0.62 * row), ink * 0.5, smoothstep(0.84, 0.92, seed));
		}
		c *= shade * mix(1.0, 0.74, smoothstep(0.30, 0.85, dot(c, vec3(0.3, 0.6, 0.1))));      // white feathers keep their drawing in full sun
		c = mix(c, c * vec3(0.52, 0.50, 0.50), wet * 0.55);
		vec3 m = texture(relief, UV).xyz * 2.0 - 1.0;
		vec3 nn = normalize(NORMAL);
		vec3 px = dFdx(VERTEX), py = dFdy(VERTEX);
		vec2 ux = dFdx(UV), uy = dFdy(UV);
		vec3 e = cross(py, nn), f = cross(nn, px);
		vec3 tx = e * ux.x + f * uy.x;
		vec3 ty = e * ux.y + f * uy.y;
		float big = inversesqrt(max(max(dot(tx, tx), dot(ty, ty)), 1e-20));
		float strong = 1.0 / (1.0 + max(lod.x, 0.0) * 0.6);
		NORMAL = normalize(nn + (tx * m.x + ty * m.y) * big * strong * (FRONT_FACING ? 1.0 : -1.0));
		ALBEDO = c;
		float thin = part == 1 || part == 2 ? 0.85 : (part == 0 ? 0.13 : 0.10);
		BACKLIGHT = c * t.b * thin * (part == 1 ? vec3(1.15, 1.0, 0.82) : vec3(1.0));
		ROUGHNESS = part == 7 ? 0.38 : mix(0.80, 0.52, wet * 0.6);
		SPECULAR = part == 7 ? 0.5 : 0.22;
		polish = SPECULAR * 0.08;
		edge = part == 7 ? 0.0 : 0.22;
		AO = clamp(shade * (0.45 + 0.9 * t.g), 0.0, 1.0);
		AO_LIGHT_AFFECT = 0.25;
	}
}

// White feathers in a sunbeam, under trees where the eye has opened: the light they send back levels off
// before it burns, and the drawing of the plumage stays.
void light() {
	vec3 beam = LIGHT_COLOR / PI * ATTENUATION;
	float wrap = max((dot(NORMAL, LIGHT) + ROUGHNESS) / ((1.0 + ROUGHNESS) * (1.0 + ROUGHNESS)), 0.0);
	vec3 got = beam * (wrap + (1.0 - wrap) * BACKLIGHT);
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 4.0) * edge;
	got += beam * rim * clamp(dot(NORMAL, LIGHT) + 0.4, 0.0, 1.0);
	float bright = dot(got * ALBEDO, vec3(0.3, 0.6, 0.1)) / 0.62;
	DIFFUSE_LIGHT += got / sqrt(1.0 + bright * bright);
	float a = max(ROUGHNESS * ROUGHNESS, 0.03);
	float power = 2.0 / (a * a) - 1.9;
	float shine = pow(max(dot(NORMAL, normalize(VIEW + LIGHT)), 0.0), power) * (power + 2.0) * 0.125;
	SPECULAR_LIGHT += beam * polish * min(shine, 40.0) * clamp(dot(NORMAL, LIGHT) * 4.0, 0.0, 1.0);
}
