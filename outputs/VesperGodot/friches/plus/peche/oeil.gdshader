shader_type spatial;
render_mode cull_back;
// The eye: a gold iris with flecks, a round pupil with its small point ahead, a wet cornea.
#include "res://friches/plus/peche/nage.gdshaderinc"
uniform vec3 iris : source_color = vec3(0.8, 0.6, 0.2);
uniform float lamp = 0.0;

void vertex() {
	obj = VERTEX;
	VERTEX = bend(VERTEX, 0.0);
}

void fragment() {
	float r = UV.x * 2.0;                    // 0 in front, 1 on the rim
	float a = UV.y * TAU;
	float pupil = r * (1.0 - 0.10 * max(cos(a), 0.0));
	float rays = noise(vec2(UV.y * 60.0, r * 5.0)) * 0.6 + noise(vec2(UV.y * 150.0, r * 9.0)) * 0.4;
	vec3 c = iris * (0.45 + 0.95 * rays);
	c = mix(c, iris * 1.3 + 0.08, smoothstep(0.07, 0.0, abs(pupil - 0.40)));
	c = mix(c, vec3(0.05, 0.035, 0.025), smoothstep(0.66, 0.86, r));
	float hole = smoothstep(0.37, 0.33, pupil);
	c = mix(c, vec3(0.004, 0.005, 0.008), hole);
	ALBEDO = c;
	METALLIC = 0.45 * (1.0 - hole) * smoothstep(0.8, 0.6, r);
	ROUGHNESS = 0.24;
	SPECULAR = 0.6;
	CLEARCOAT = 1.0;
	CLEARCOAT_ROUGHNESS = 0.02;
	EMISSION = c * fill() * 1.6 + iris * lamp * (1.0 - hole) * smoothstep(0.75, 0.40, r) * mix(0.15, 1.1, night) * gleam;
}
