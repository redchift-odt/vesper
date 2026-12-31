shader_type spatial;
render_mode diffuse_lambert, specular_disabled;
// The floor global illumination sees, 6 cm under the real one: plain earth, dark under the trees, which
// are too fine for it to know. Otherwise the forest floor counts as sunlit and turns every trunk orange.
// It is laid by tiles all over the map and vanishes from the picture itself: only the probes see it.
#include "res://friches/relief.gdshaderinc"
uniform sampler2D shade : filter_linear, repeat_disable;
uniform sampler2D crowns : filter_linear, repeat_disable;
uniform sampler2D regions : filter_linear, repeat_disable;
uniform sampler2D regions2 : filter_linear, repeat_disable;
uniform float town_half = 180.0;
varying vec2 p;

void vertex() {
	vec3 at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	p = at.xz;
	VERTEX.y = land_height(p) - 0.06;
	NORMAL = land_normal(p, 1.0);
	if (PROJECTION_MATRIX[3][3] < 0.5) {
		VERTEX = vec3(0.0, -200.0, 0.0);
	}
}

void fragment() {
	bool inside = max(abs(p.x), abs(p.y)) < town_half - 6.0;
	vec2 uv = (p + half_size) / (2.0 * half_size);
	float crown = inside ? textureLod(shade, (p + town_half) / (2.0 * town_half), 0.0).r : textureLod(crowns, uv, 0.0).r;
	vec3 earth = vec3(0.105, 0.108, 0.092);
	if (!inside) {
		float coast = textureLod(regions, uv, 0.0).a;
		float rust = textureLod(regions2, uv, 0.0).g;
		earth = mix(mix(earth, vec3(0.2, 0.185, 0.145), coast), vec3(0.135, 0.105, 0.075), rust);
	}
	ALBEDO = earth * mix(1.0, 0.38, smoothstep(0.05, 0.5, crown));
}
