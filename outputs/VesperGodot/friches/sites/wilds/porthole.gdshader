shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, shadows_disabled;
// Round window under the water of a tank: the day comes through the whole pool, and moves.
// UV: -1..1 over the glass.
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform float sunny = 0.0;
uniform float night = 0.0;
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	// Seen aslant, one looks further along the pool.
	vec3 eye = normalize(wp - CAMERA_POSITION_WORLD);
	vec2 p = wp.xy + eye.xy / max(abs(eye.z), 0.25) * 1.6;
	float t = TIME;
	vec2 bend = texture(weather, p * 0.05 + t * 0.006).rb - 0.5;
	vec2 q = p + bend * 1.3;
	float a = texture(weather, q * 0.075 + t * vec2(0.011, 0.007)).r;
	float b = texture(weather, q.yx * 0.09 + 0.37 - t * vec2(0.009, -0.012)).r;
	float net = pow(max(1.0 - abs(a - b) * 8.0, 0.0), 2.5);
	float r = length(UV);
	float up = smoothstep(-1.6, 1.2, UV.y + eye.y);
	vec3 water = mix(vec3(0.010, 0.120, 0.150), vec3(0.10, 0.56, 0.52), up);
	// Grains and bubbles go by.
	float mote = smoothstep(0.80, 0.86, texture(weather, p * 0.7 + vec2(t * 0.004, -t * 0.02)).a);
	vec3 light = water * (0.9 + 1.7 * net) + vec3(0.5, 0.8, 0.7) * mote * 0.25;
	float rim = smoothstep(1.0, 0.72, r);
	ALBEDO = vec3(0.02, 0.05, 0.05);
	EMISSION = light * (0.08 + 1.9 * sunny + 0.10 * night) * mix(0.45, 1.0, rim);
	ROUGHNESS = 0.08;
	SPECULAR = 0.6;
}
