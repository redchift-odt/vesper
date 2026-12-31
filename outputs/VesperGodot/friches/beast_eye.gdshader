shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Wet animal eye on a sphere that looks along -Z: iris with fibres, pupil, dark rim, clear
// cornea, and eyelids that close over it.
#include "res://friches/beast_noise.gdshaderinc"
uniform vec3 iris_in : source_color = vec3(0.85, 0.48, 0.10);
uniform vec3 iris_out : source_color = vec3(0.30, 0.12, 0.03);
uniform vec3 white : source_color = vec3(0.10, 0.06, 0.045);
uniform vec3 lid_color : source_color = vec3(0.07, 0.05, 0.04);
uniform float iris_size = 0.72;     // radians
uniform vec2 pupil = vec2(0.22, 0.22); // half width and height, share of the iris
uniform vec2 gaze = vec2(0.0);      // offset of the pupil
uniform float lid = 0.0;            // 0 open, 1 closed
uniform float glow = 0.12;
uniform float rage = 0.0;
uniform float night = 0.0;          // eyes of a beast of the dark: they send back the moon
uniform vec3 rage_color : source_color = vec3(1.0, 0.25, 0.05);
uniform float dead = 0.0;
varying vec3 d;

void vertex() {
	d = normalize(VERTEX);
}

void fragment() {
	vec3 p = normalize(d);
	vec2 q = vec2(p.x, p.y) - gaze;
	float r = length(q) / sin(iris_size);
	float ang = atan(q.y, q.x);
	float fib = bn_noise2(vec2(ang * 9.0, r * 2.5)) * 0.6 + bn_noise2(vec2(ang * 24.0, r * 5.0)) * 0.4;
	vec3 iris = mix(iris_in, iris_out, smoothstep(0.25, 0.95, r + (fib - 0.5) * 0.35)) * (0.55 + 0.9 * fib);
	iris *= smoothstep(1.0, 0.82, r) * 0.9 + 0.1;
	vec2 pq = q / sin(iris_size) / max(pupil * mix(1.0, 0.65, rage) * mix(1.0, 1.9, dead), vec2(0.01));
	float pup = smoothstep(1.12, 0.92, length(pq));
	vec3 sclera = white * (0.75 + 0.5 * bn_fbm3(p * 7.0));
	float in_iris = (p.z < 0.0) ? smoothstep(1.03, 0.97, r) : 0.0;
	vec3 col = mix(sclera, iris, in_iris);
	col = mix(col, vec3(0.004), pup * in_iris);
	// milky after death
	col = mix(col, vec3(0.24, 0.25, 0.25), dead * in_iris * 0.55);
	vec3 em = mix(iris, rage_color * (0.4 + fib), rage) * in_iris * (1.0 - pup) * (glow + rage * 1.6) * (1.0 - dead);
	em += iris_in * night * (1.0 - dead) * in_iris * mix(0.55, 1.5, pup) * (0.7 + 0.3 * fib) * smoothstep(0.35, 0.95, dot(NORMAL, VIEW));
	float rough = 0.04;
	float edge = mix(1.3, -0.12, lid);
	float low = mix(-1.3, -0.14, lid);
	if (p.y > edge || p.y < low) {
		col = lid_color * (0.8 + 0.4 * bn_fbm3(p * vec3(6.0, 16.0, 6.0)));
		em = vec3(0.0);
		rough = 0.6;
	}
	ALBEDO = col;
	EMISSION = em;
	ROUGHNESS = rough;
	SPECULAR = 0.6;
	CLEARCOAT = 1.0 - step(0.5, rough);
	CLEARCOAT_ROUGHNESS = 0.02;
}
