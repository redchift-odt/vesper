shader_type spatial;
// Enamelled iron left outside for a century: the paint holds on the round parts, rust eats the edges and the foot.
#include "res://friches/noise.gdshaderinc"
uniform vec3 paint : source_color = vec3(0.10, 0.20, 0.34);
uniform float worn = 1.0;
uniform float tall = 1.5;
varying vec3 here;

void vertex() {
	here = VERTEX;
}

void fragment() {
	vec3 p = here * 5.0 + vec3(NODE_POSITION_WORLD.x, 0.0, NODE_POSITION_WORLD.z);
	float broad = vnoise3(p) * 0.6 + vnoise3(p * 2.7) * 0.3 + vnoise3(p * 7.0) * 0.1;
	float fine = vnoise3(p * 14.0);
	float foot = smoothstep(0.45, 0.0, here.y / tall);
	float drip = vnoise(vec2(atan(here.x, here.z) * 7.0, here.y * 1.2));
	float eaten = smoothstep(0.56, 0.66, broad + 0.22 * foot * worn + 0.10 * drip + 0.05 * fine - 0.02);
	float rim = smoothstep(0.50, 0.56, broad + 0.22 * foot * worn + 0.10 * drip) - eaten;
	vec3 rust = mix(vec3(0.115, 0.045, 0.02), vec3(0.21, 0.095, 0.04), fine);
	vec3 skin = paint * mix(0.78, 1.12, vnoise3(p * 1.7));
	skin = mix(skin, vec3(0.36, 0.34, 0.28), 0.10 * smoothstep(0.4, 0.8, drip));
	float moss = smoothstep(0.55, 0.75, vnoise3(p * 1.9 + 4.0) + 0.35 * foot) * 0.7;
	vec3 c = mix(skin, rust, eaten);
	c = mix(c, vec3(0.40, 0.37, 0.31), clamp(rim, 0.0, 1.0) * 0.4);
	c = mix(c, vec3(0.09, 0.13, 0.035) * (0.7 + 0.6 * fine), moss * foot);
	ALBEDO = c;
	ROUGHNESS = mix(mix(0.32, 0.5, broad), 0.92, max(eaten, moss * foot));
	SPECULAR = 0.5;
	METALLIC = 0.0;
	vec3 n = vec3(vnoise3(p * 14.0 + vec3(0.4, 0.0, 0.0)) - fine, 0.0, vnoise3(p * 14.0 + vec3(0.0, 0.0, 0.4)) - fine);
	NORMAL = normalize(NORMAL + (VIEW_MATRIX * vec4(n, 0.0)).xyz * (0.25 + 1.1 * eaten));
}
