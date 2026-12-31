shader_type spatial;
render_mode unshaded, blend_premul_alpha, cull_front, depth_draw_never, depth_test_disabled, shadows_disabled, fog_disabled;
// A jet of fire, marched through a box whose origin is the mouth (it blows towards -z).
// Noise carried along the axis tears it into tongues; white at the throat, orange, then red and sooty.
#include "res://friches/beast_noise.gdshaderinc"
uniform sampler2D depth_map : hint_depth_texture, repeat_disable, filter_nearest;
uniform float reach = 12.0;      // how far it goes, metres
uniform float power = 1.0;       // 0 out .. 1 full
uniform float tail = 0.0;        // metres already left behind when the jet dies: the fire goes on without its root
uniform float bend = 0.0;        // sideways lag of the far end
uniform float speed = 17.0;
uniform float gain = 1.0;
global uniform float night;      // the eye opens in the dark: the same fire needs far less light
varying vec3 at;
varying vec3 eye;

void vertex() {
	at = VERTEX;
	eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
}

float wide(float z) {
	return 0.16 + 0.150 * z + 0.004 * z * z;
}

void fragment() {
	vec3 dir = normalize(at - eye);
	vec3 lo = vec3(-3.6, -3.0, -16.0);
	vec3 hi = vec3(3.6, 3.6, 0.2);
	vec3 a = (lo - eye) / dir;
	vec3 b = (hi - eye) / dir;
	vec3 n = min(a, b);
	vec3 f = max(a, b);
	float t0 = max(max(max(n.x, n.y), n.z), 0.05);
	float t1 = min(min(f.x, f.y), f.z);
	float z = texture(depth_map, SCREEN_UV).r;
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, z, 1.0);
	float wall = length(v.xyz / v.w);
	t1 = min(t1, wall);
	if (t1 <= t0) {
		discard;
	}
	float dt = (t1 - t0) / 22.0;
	float t = t0 + dt * fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	vec3 sum = vec3(0.0);
	float left = 1.0;
	for (int i = 0; i < 22; i++) {
		vec3 p = eye + dir * t;
		t += dt;
		float s = -p.z;
		if (s < 0.0 || s > reach + 2.0) {
			continue;
		}
		p.x -= bend * s * s;
		p.y -= 0.0045 * s * s;               // hot air climbs
		float w = wide(s);
		float r = length(p.xy) / w;
		if (r > 1.5) {
			continue;
		}
		vec3 q = vec3(p.xy / (0.35 + 0.30 * w), (s - TIME * speed) * (0.62 - 0.018 * s));
		float big = bn_fbm3(q);
		float d = 1.0 - r + (big - 0.5) * (1.15 + 0.10 * s);
		d -= smoothstep(reach * 0.55, reach, s) * 1.1 + smoothstep(tail + 1.5, tail, s) * 1.6 * step(0.05, tail);   // the root only thins out once the mouth shuts
		d = clamp(d * 2.4, 0.0, 1.0);
		if (d <= 0.0) {
			continue;
		}
		float heat = clamp(d * (1.15 - 0.055 * s) + 0.25 * (1.0 - smoothstep(0.0, 2.5, s)), 0.0, 1.0);
		vec3 c = mix(vec3(0.22, 0.016, 0.002), vec3(1.15, 0.23, 0.026), smoothstep(0.05, 0.55, heat));
		c = mix(c, vec3(1.75, 0.92, 0.34), smoothstep(0.60, 1.0, heat));
		float o = 1.0 - exp(-d * dt * (3.0 / (0.35 + 0.42 * w)) * power);
		sum += left * o * c;
		left *= 1.0 - o * 0.72;
		if (left < 0.04) {
			break;
		}
	}
	ALBEDO = sum * gain * (1.0 - 0.76 * night);
	ALPHA = clamp(1.0 - left, 0.0, 1.0) * 0.85;
}
