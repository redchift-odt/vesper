shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
// The pollen a great beast shakes loose hangs in the air behind it: grains that drift where they are, and a
// brighter wave that runs along them, towards the beast. INSTANCE_CUSTOM = place along the way, three dice.
uniform float front = 0.0;             // how far the way has woken up, 0..1
uniform float power = 1.0;
uniform float length_m = 50.0;
uniform float dark = 0.0;              // night: the grains keep a light of their own
varying float strength;
varying float spark;

void vertex() {
	vec4 s = INSTANCE_CUSTOM;
	vec3 c = MODEL_MATRIX[3].xyz;
	c += vec3(sin(TIME * 0.61 + s.y * 43.0), 0.7 * sin(TIME * 0.83 + s.z * 31.0), cos(TIME * 0.53 + s.w * 57.0)) * 0.24;
	float run = fract(s.x * length_m / 13.0 - TIME * 0.42);
	float wave = exp(-pow((run - 0.5) * 5.5, 2.0));
	float dist = distance(c, CAMERA_POSITION_WORLD);
	strength = power * smoothstep(front + 0.001, front - 0.06, s.x) * smoothstep(0.35, 1.2, dist) * (1.0 - smoothstep(110.0, 150.0, dist));
	strength *= mix(0.66, 0.42, dark) + mix(0.34, 0.58, dark) * wave;
	c.y += wave * 0.22 * s.z;
	spark = wave * step(0.55, s.w) + 0.35 * pow(max(sin(TIME * (2.0 + 3.0 * s.y) + s.z * 40.0), 0.0), 12.0);
	float size = (0.007 + 0.015 * s.w * s.w) * (1.0 + 0.7 * wave);
	size = max(size, dist * mix(0.0019, 0.0015, dark)) * step(0.001, strength);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * size, INV_VIEW_MATRIX[1] * size, INV_VIEW_MATRIX[2] * size, vec4(c, 1.0));
}

void fragment() {
	float r = length(UV * 2.0 - 1.0);
	float body = smoothstep(1.0, 0.25, r);
	vec3 gold = mix(vec3(1.0, 0.50, 0.05), vec3(1.0, 0.74, 0.28), clamp(spark + 0.4 * (1.0 - r), 0.0, 1.0));
	ALBEDO = gold * mix(0.95, 0.60, dark) * (1.0 + 1.1 * spark);
	ALPHA = body * body * strength;
}
