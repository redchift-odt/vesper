shader_type spatial;
render_mode cull_disabled, specular_disabled;
// The sock of a wind mast: it stands straight up in the rising air and trembles.
uniform vec3 one : source_color = vec3(0.72, 0.20, 0.10);
uniform vec3 two : source_color = vec3(0.90, 0.84, 0.70);
uniform float seed = 0.0;

void vertex() {
	float k = UV.y;
	float t = TIME * 5.0 + seed;
	VERTEX.x += (sin(t * 0.31 + k * 2.0) * 0.30 + sin(t - k * 7.0) * 0.07) * k * k;
	VERTEX.z += (cos(t * 0.23 + k * 2.4) * 0.26 + cos(t * 1.13 - k * 6.0) * 0.07) * k * k;
	VERTEX.xz *= 1.0 + 0.05 * sin(t * 1.7 - k * 9.0);
}

void fragment() {
	float weave = 0.94 + 0.06 * sin(UV.x * 160.0) * sin(UV.y * 420.0);
	vec3 c = mix(one, two, step(0.5, fract(UV.y * 2.5)));
	ALBEDO = c * weave * mix(1.0, 0.82, UV.y);
	BACKLIGHT = c * 0.55;
	ROUGHNESS = 0.95;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
