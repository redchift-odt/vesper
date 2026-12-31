shader_type spatial;
render_mode blend_mix, depth_draw_always, cull_back, diffuse_burley, specular_schlick_ggx, ambient_light_disabled;
// Flood water over the drowned blocks: still, green and slightly murky. Mirrors the ruins by
// marching the depth buffer, refracts the drowned street, and carries drifting duckweed and expanding
// rings (`ripple`: xyz, age). Where the picture has nothing to mirror, the ray is followed over the map
// of the relief: hills and gorge walls hide the sky, and only an open sky shines back. That sky comes from
// `glass`, a small picture taken by the camera turned upside down (world.gd): the reflections of the engine
// go through its global illumination, which covers a mirror with grain.
#include "res://friches/noise.gdshaderinc"
#include "res://friches/relief.gdshaderinc"
global uniform float rain;
global uniform float wind;
global uniform float night;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform vec3 shallow : source_color = vec3(0.58, 0.63, 0.50);
uniform vec3 deep : source_color = vec3(0.075, 0.115, 0.085);
uniform vec3 weed : source_color = vec3(0.25, 0.30, 0.13);
uniform float choppy = 0.075;
uniform int steps = 32;
uniform vec4 ripple = vec4(0.0, -100.0, 0.0, 0.0);
uniform float sky_gain = 1.2;        // ambient_light_energy (light.gd)
uniform sampler2D glass : filter_linear, repeat_disable;
uniform mat3 glass_view;             // world -> camera of that picture
uniform vec2 glass_size = vec2(2.54, 1.43);
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float waves(vec2 p, float t, float fine) {
	// Every octave is turned, or the grid of the noise would show in the ripples.
	vec2 a = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80)) * p;
	vec2 b = mat2(vec2(0.28, 0.96), vec2(-0.96, 0.28)) * p;
	vec2 c = mat2(vec2(-0.55, 0.835), vec2(-0.835, -0.55)) * p;
	return vnoise(p * 0.21 + vec2(t * 0.045, t * 0.03)) * 1.5
		+ vnoise(a * 0.9 - vec2(t * 0.11, -t * 0.08)) * 0.38
		+ vnoise(b * 2.7 + vec2(t * 0.26, t * 0.17)) * 0.10 * fine
		+ vnoise(c * 5.9 - vec2(t * 0.42, t * 0.31)) * 0.026 * fine;
}

// Rings opened by the drops: a few layers of cells, each with its own drop, place and moment.
vec2 drops(vec2 p, float t) {
	vec2 g = vec2(0.0);
	for (int k = 0; k < 3; k++) {
		vec2 q = p * (1.7 + float(k) * 0.9) + float(k) * 17.3;
		vec2 cell = floor(q);
		vec2 r = hash22(cell + float(k) * 3.1);
		float clock = t * 1.35 + r.x * 7.0 + float(k) * 0.33;
		vec2 at = hash22(cell + floor(clock) * 1.7) * 0.6 + 0.2;
		vec2 d = fract(q) - at;
		float len = length(d);
		float age = fract(clock);
		float ring = sin((len - age * 0.42) * 44.0) * exp(-abs(len - age * 0.42) * 26.0) * (1.0 - age) * step(r.y, rain * 1.1);
		g += d / max(len, 0.01) * ring;
	}
	return g;
}

vec3 view_at(vec2 uv, mat4 inv) {
	vec4 v = inv * vec4(uv * 2.0 - 1.0, textureLod(depth_tex, uv, 0.0).r, 1.0);
	return v.xyz / v.w;
}

// The sky in a direction of the world.
vec3 sky_at(vec3 way) {
	vec3 m = glass_view * way;
	vec2 q = m.xy / max(-m.z, 0.05) / glass_size;
	return textureLod(glass, clamp(vec2(0.5 + 0.5 * q.x, 0.5 - 0.5 * q.y), vec2(0.004), vec2(0.996)), 0.0).rgb;
}

void fragment() {
	float t = TIME;
	vec2 p = wp.xz;
	float dist = length(VERTEX);
	float fine = 1.0 - smoothstep(12.0, 55.0, dist);
	float e = mix(0.5, 0.07, fine);
	float h = waves(p, t, fine);
	vec2 g = vec2(waves(p + vec2(e, 0.0), t, fine) - h, waves(p + vec2(0.0, e), t, fine) - h) / e;
	// Breezes ruffle some patches and leave others like a mirror.
	g *= choppy * mix(0.35, 1.5, smoothstep(0.35, 0.7, vnoise(p * 0.035 + t * 0.012))) * mix(0.45, 2.0, wind);
	// Far away the ripples are smaller than a pixel: the sheet lies flat and melts into the low sky.
	// At night the glow of the horizon is a thin band: the sea has to flatten sooner to hold it.
	g *= (1.0 - smoothstep(mix(500.0, 120.0, night), mix(1800.0, 700.0, night), dist)) / (1.0 + dist * mix(0.007, 0.03, night));
	if (rain > 0.01 && dist < 45.0) {
		g += drops(p, t) * 0.55 * rain * (1.0 - smoothstep(20.0, 45.0, dist));
	}
	float rd = length(p - ripple.xz);
	g += normalize(p - ripple.xz + 0.001) * sin(rd * 6.0 - ripple.w * 9.0) * exp(-abs(rd - ripple.w * 1.6) * 1.5) * exp(-ripple.w * 0.8) * 0.4;
	vec3 n = normalize(vec3(-g.x, 1.0, -g.y));
	vec3 vn = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	NORMAL = vn;

	vec3 floor_v = view_at(SCREEN_UV, INV_PROJECTION_MATRIX);
	float thickness = max(0.0, VERTEX.z - floor_v.z);
	vec2 uv = SCREEN_UV + n.xz * 0.05 * smoothstep(0.0, 0.8, thickness);
	vec3 bent = view_at(uv, INV_PROJECTION_MATRIX);
	if (bent.z > VERTEX.z) {
		uv = SCREEN_UV;
		bent = floor_v;
	}
	// Depth measured straight down, so the bed fades the same way from every angle.
	float down = max(0.0, wp.y - (INV_VIEW_MATRIX * vec4(bent, 1.0)).y);
	vec3 behind = textureLod(screen_tex, uv, clamp(down * 1.4, 0.0, 3.0)).rgb;
	vec3 body = mix(behind * mix(vec3(1.0), shallow, clamp(down * 1.6, 0.0, 1.0)), deep, 1.0 - exp(-down * 1.15));

	float fres = 0.02 + 0.98 * pow(1.0 - clamp(dot(vn, VIEW), 0.0, 1.0), 5.0);
	vec3 mirror = vec3(0.0);
	float hit = 0.0;
	vec3 dir = reflect(-VIEW, vn);
	vec2 last = SCREEN_UV;
	bool gone = false;
	if (steps > 0) {
		float stride = 0.35 + dist * 0.012;
		float jitter = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
		vec3 pos = VERTEX + dir * stride * (0.4 + jitter);
		vec3 prev = VERTEX;
		for (int i = 0; i < steps; i++) {
			vec4 clip = PROJECTION_MATRIX * vec4(pos, 1.0);
			vec2 q = clip.xy / clip.w * 0.5 + 0.5;
			if (clip.w <= 0.0 || q.x < 0.0 || q.x > 1.0 || q.y < 0.0 || q.y > 1.0) {
				gone = true;
				break;
			}
			last = q;
			float behind_z = view_at(q, INV_PROJECTION_MATRIX).z - pos.z;
			if (behind_z > 0.0 && behind_z < stride * 3.0 + 1.0) {
				vec3 a = prev;
				vec3 b = pos;
				for (int k = 0; k < 5; k++) {
					vec3 m = (a + b) * 0.5;
					vec4 mc = PROJECTION_MATRIX * vec4(m, 1.0);
					vec2 mq = mc.xy / mc.w * 0.5 + 0.5;
					if (view_at(mq, INV_PROJECTION_MATRIX).z > m.z) { b = m; } else { a = m; }
					q = mq;
				}
				vec2 edge = smoothstep(vec2(0.0), vec2(0.08), q) * (1.0 - smoothstep(vec2(0.92), vec2(1.0), q));
				mirror = min(textureLod(screen_tex, q, 0.6).rgb, vec3(6.0));
				hit = edge.x * edge.y;
				break;
			}
			prev = pos;
			stride *= 1.13;
			pos += dir * stride;
		}
	}

	// Nothing in the picture: is there open sky that way, or a hill, a bank, the wall of the gorge?
	float shut = 0.0;
	vec3 way = (INV_VIEW_MATRIX * vec4(dir, 0.0)).xyz;
	way.y = abs(way.y) + 0.002;
	if (hit < 0.99 && dist < 700.0) {
		if (gone) {
			// Whatever stands at the edge of the picture goes on beyond it.
			vec3 there = (INV_VIEW_MATRIX * vec4(view_at(clamp(last, vec2(0.004), vec2(0.996)), INV_PROJECTION_MATRIX), 1.0)).xyz;
			shut = 0.92 * smoothstep(0.8, 3.0, there.y - wp.y) * (1.0 - smoothstep(1500.0, 2500.0, distance(there, wp)));
		}
		float s = 1.2 + dist * 0.01;
		for (int i = 0; i < 13; i++) {
			vec3 q = wp + way * s;
			shut = max(shut, clamp((land_height(q.xz) - q.y) / (0.12 * s) + 0.5, 0.0, 1.0));
			s *= 1.5;
		}
		shut *= 1.0 - smoothstep(450.0, 700.0, dist);
		mirror = mix(min(textureLod(screen_tex, clamp(last, vec2(0.02), vec2(0.98)), 5.0).rgb, vec3(2.0)) * shut, mirror, hit);
	} else {
		mirror *= hit;                       // far away the sky takes the rest: near the edges of the picture they were added up
	}
	float open = (1.0 - hit) * (1.0 - shut);
	mirror += sky_at(way) * open;

	// Duckweed and pollen gather in slow drifting rafts, thicker near the banks.
	float raft = fbm2(p * 0.11 + vec2(t * 0.004, 0.0)) + 0.16 * (1.0 - smoothstep(0.0, 1.6, down));
	float speck = vnoise(p * 9.0) * 0.6 + vnoise(p * 23.0) * 0.4;
	float leaves = smoothstep(0.66, 0.76, raft) * smoothstep(0.40, 0.56, speck) * (1.0 - smoothstep(40.0, 80.0, dist) * 0.5);
	float shore = 1.0 - smoothstep(0.0, 0.05, down);

	ALBEDO = mix(vec3(0.0), weed * (0.7 + 0.6 * speck), leaves);
	vec3 lid = (textureLod(glass, vec2(0.2, 0.35), 0.0).rgb + textureLod(glass, vec2(0.8, 0.35), 0.0).rgb + textureLod(glass, vec2(0.5, 0.12), 0.0).rgb) / 3.0;
	EMISSION = ALBEDO * lid * sky_gain * (0.75 - 0.4 * shut);
	EMISSION += mix(body * (1.0 - fres), behind, shore * 0.8) * (1.0 - leaves) + mirror * fres * (1.0 - leaves) * (1.0 - shore);
	ROUGHNESS = mix(0.07, 0.75, leaves);
	SPECULAR = mix(0.35 * (1.0 - shore), 0.3, leaves);          // only the sun, the moon and the lamps
	METALLIC = 0.0;
}
