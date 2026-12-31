shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// Smoke of the chimneys: a few soft puffs per hearth, rising and leaning with the wind.
// INSTANCE_CUSTOM: r = place in the plume, g = random, b = strength.
global uniform float night;
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform vec3 drift = vec3(0.7, 0.0, -0.45);
varying float life;
varying float power;
varying float chance;

void vertex() {
	chance = INSTANCE_CUSTOM.g;
	life = fract(TIME * 0.055 + INSTANCE_CUSTOM.r);
	power = INSTANCE_CUSTOM.b;
	vec3 o = MODEL_MATRIX[3].xyz;
	o += vec3(0.0, 1.0, 0.0) * life * 7.5 + drift * life * life * 5.5;
	o.x += sin(life * 7.0 + chance * 6.0) * 0.25 * life;
	float s = 0.22 + life * 2.1;
	float a = chance * 6.28 + life * 1.3;
	vec2 q = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a))) * VERTEX.xy * s;
	vec3 p = o + INV_VIEW_MATRIX[0].xyz * q.x + INV_VIEW_MATRIX[1].xyz * q.y;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(p, 1.0);
}

void fragment() {
	vec2 c = UV - 0.5;
	float n = texture(weather, UV * 0.33 + chance + vec2(0.0, TIME * 0.02)).b;
	float a = 1.0 - smoothstep(0.08, 0.5, length(c) + (n - 0.5) * 0.34);
	a *= smoothstep(0.0, 0.10, life) * pow(1.0 - life, 1.6) * 0.34 * power;
	ALBEDO = mix(vec3(0.62, 0.62, 0.60), vec3(0.035, 0.04, 0.055), night) * mix(0.8, 1.1, n);
	ALPHA = a;
}
