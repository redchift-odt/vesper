shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, depth_test_disabled, cull_front, shadows_disabled, fog_disabled;
// Someone who was here. The body is a handful of limbs (cones with round ends) melted together and walked
// through by the ray of each pixel; what is left of it is a skin of light and a dust that rises.
uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
uniform vec4 from_end[22];             // xyz + radius
uniform vec4 to_end[22];
uniform int limbs = 16;
uniform vec4 brim = vec4(0.0);         // hat: centre + radius
uniform vec3 crown = vec3(0.0, 1.0, 0.0);
uniform vec4 waist = vec4(0.0);        // dress or coat: a cloth open at the bottom, from here
uniform vec4 hem = vec4(0.0);          // to there (radius 0: none)
uniform vec3 lit = vec3(0.35, 0.75, 0.55);
uniform float there = 1.0;             // 0 gone, 1 fully here
uniform float awake = 1.0;             // 0 a frozen memory, 1 alive
uniform float seed = 0.0;
uniform vec3 skin_light : source_color = vec3(1.0, 0.60, 0.24);
uniform vec3 edge_light : source_color = vec3(1.0, 0.90, 0.70);
uniform vec3 half_box = vec3(1.0, 1.2, 1.0);
uniform vec3 box_at = vec3(0.0, 1.1, 0.0);
varying vec3 eye;
varying vec3 here;

float sq(float x) {
	return x * x;
}

void vertex() {
	eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	here = VERTEX;
}

float hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

float noise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

float body(vec3 p) {
	float d = 9.0;
	for (int i = 0; i < limbs; i++) {
		vec3 a = p - from_end[i].xyz;
		vec3 b = to_end[i].xyz - from_end[i].xyz;
		float h = clamp(dot(a, b) / max(dot(b, b), 1e-5), 0.0, 1.0);
		float one = length(a - b * h) - mix(from_end[i].w, to_end[i].w, h);
		float k = max(0.045 - abs(d - one), 0.0);
		d = min(d, one) - k * k * 5.5;
	}
	if (hem.w > 0.0) {
		vec3 way = hem.xyz - waist.xyz;
		float tall = length(way);
		way /= tall;
		vec3 q = p - waist.xyz;
		float down = dot(q, way);
		vec3 off = q - way * down;
		float h = clamp(down / tall, 0.0, 1.0);
		float ang = atan(off.x, off.z);
		float wide = mix(waist.w, hem.w, h * (0.55 + 0.45 * h)) + (sin(ang * 7.0 + h * 1.5) + 0.6 * sin(ang * 11.0 - h * 2.0)) * 0.011 * h;
		float cloth = (length(off) - wide) * 0.92;
		cloth = max(cloth, max(down - tall, -down));
		float k = max(0.03 - abs(d - cloth), 0.0);
		d = min(d, cloth) - k * k * 8.0;
	}
	if (brim.w > 0.0) {
		vec3 q = p - brim.xyz;
		float up = dot(q, crown);
		vec2 e = abs(vec2(length(q - crown * up), up + 0.35 * dot(q, q))) - vec2(brim.w, 0.004);
		d = min(d, length(max(e, 0.0)) + min(max(e.x, e.y), 0.0) - 0.008);
	}
	return d;
}

void fragment() {
	vec3 ray = normalize(here - eye);
	vec3 slow = 1.0 / (abs(ray) + 1e-5) * sign(ray + 1e-9);
	vec3 a = (box_at - half_box - eye) * slow;
	vec3 b = (box_at + half_box - eye) * slow;
	vec3 lo = min(a, b);
	vec3 hi = max(a, b);
	float t = max(max(max(lo.x, lo.y), lo.z), 0.05);
	float far = min(min(hi.x, hi.y), hi.z);
	// What stands in front of the body hides it.
	float depth = texture(depth_tex, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, depth, 1.0);
	vec3 wall = (inverse(MODEL_MATRIX) * INV_VIEW_MATRIX * vec4(v.xyz / v.w, 1.0)).xyz;
	far = min(far, dot(wall - eye, ray));
	float near = 1.0;
	float hit = -1.0;
	for (int i = 0; i < 44 && t < far; i++) {
		float d = body(eye + ray * t);
		near = min(near, d);
		if (d < 0.004) {
			hit = t;
			break;
		}
		t += max(d * 0.85, 0.005);
	}
	float dist = length((MODEL_MATRIX * vec4(eye + ray * min(t, far), 1.0)).xyz - CAMERA_POSITION_WORLD);
	vec3 light = vec3(0.0);
	float halo = exp(-max(near, 0.0) * 24.0) * 0.07;
	light += skin_light * halo * there;
	if (hit > 0.0) {
		vec3 p = eye + ray * hit;
		vec2 e = vec2(0.006, -0.006);
		vec3 n = normalize(e.xyy * body(p + e.xyy) + e.yyx * body(p + e.yyx) + e.yxy * body(p + e.yxy) + e.xxx * body(p + e.xxx));
		float face = clamp(-dot(n, ray), 0.0, 1.0);
		float rim = pow(1.0 - face, 2.6);
		float side = clamp(dot(n, normalize(lit)) * 0.6 + 0.4, 0.0, 1.0);
		float climb = TIME * mix(0.02, 0.11, awake) + seed;
		// Dust in the light: each cell holds one grain that twinkles.
		float grain = 0.0;
		for (int i = 0; i < 2; i++) {
			float size = i == 0 ? 46.0 : 90.0;
			vec3 q = (p - vec3(0.0, climb, 0.0)) * size;
			vec3 c = floor(q);
			float r = hash(c + seed);
			float dot_ = 1.0 - smoothstep(0.10, 0.42, length(fract(q) - 0.5 - (vec3(r, fract(r * 7.1), fract(r * 13.7)) - 0.5) * 0.4));
			grain += dot_ * step(i == 0 ? 0.55 : 0.62, r) * (0.55 + 0.45 * sin(TIME * (1.0 + 4.0 * r) + r * 40.0)) * (i == 0 ? 1.0 : 0.6);
		}
		grain *= exp(-dist * 0.05);
		float fold = noise(vec3(p.x * 17.0, p.y * 5.0 - climb * 3.0, p.z * 17.0));
		float soft = 0.035 + (0.05 + 0.20 * fold) * side * side + 0.05 * clamp(n.y, 0.0, 1.0);
		float veil = noise(p * 7.0 - vec3(0.0, climb * 2.0, 0.0)) * 0.7 + noise(p * 19.0) * 0.3;
		float left = smoothstep(veil - 0.10, veil + 0.10, there * 1.25 - 0.10);
		float burn = exp(-sq((there * 1.25 - 0.10 - veil) / 0.07)) * (1.0 - smoothstep(0.92, 1.0, there));
		float foot = mix(0.20, 1.0, smoothstep(0.0, 0.55, p.y));
		vec3 c = skin_light * (soft + grain * (0.25 + 0.75 * side)) + edge_light * (rim * (0.35 + 0.55 * side) + grain * rim * 1.5);
		light += (c * left + edge_light * burn * 0.8) * foot;
	}
	ALBEDO = light * mix(0.55, 1.0, awake) * mix(1.0, 0.55, smoothstep(30.0, 110.0, dist));
}
