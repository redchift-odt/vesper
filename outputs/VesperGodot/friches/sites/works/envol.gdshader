shader_type spatial;
render_mode cull_disabled, shadows_disabled, specular_disabled;
// Birds that leave their perch all together, circle over the place, then go. One draw: place.gd flock().
// INSTANCE_CUSTOM: phase, width of the circle, height, moment of leaving. since: seconds after the noise.
global uniform float night;
uniform float since = -1.0;
uniform vec3 heart;                     // what they circle round
uniform vec3 tint : source_color = vec3(0.86, 0.87, 0.88);
varying float dark;

vec3 way(vec4 c, vec3 perch, float t) {
	float a = c.x * TAU + t * (0.42 + 0.22 * c.z) * (c.x > 0.72 ? -1.0 : 1.0);
	float r = (7.0 + 17.0 * c.y) * (0.75 + 0.02 * t);
	vec3 o = heart + vec3(cos(a) * r, 3.0 + 9.0 * c.z + 0.45 * t + 1.6 * sin(t * 0.7 + c.x * 20.0), sin(a) * r * 0.8);
	return mix(perch, o, smoothstep(0.0, 3.6, t));
}

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	vec3 perch = MODEL_MATRIX[3].xyz;
	float t = since - c.w * 1.6;
	float size = smoothstep(0.0, 0.25, t) * (1.0 - smoothstep(24.0, 31.0, t));
	vec3 p = way(c, perch, max(t, 0.0));
	vec3 ahead = way(c, perch, max(t, 0.0) + 0.12) - p;
	vec3 f = normalize(ahead + vec3(1e-4, 0.0, 0.0));
	vec3 side = normalize(cross(f, vec3(0.0, 1.0, 0.0)));
	vec3 up = cross(side, f);
	float beat = mix(sin(TIME * 13.0 + c.x * 50.0), 0.25, smoothstep(0.0, 1.0, sin(t * 0.9 + c.x * 30.0)) * step(4.0, t));
	float w = abs(VERTEX.x);
	vec3 v = VERTEX;
	v.y += beat * w * (0.35 + 0.75 * w) ;
	v.x *= 1.0 - 0.12 * abs(beat);
	dark = smoothstep(0.42, 0.62, w);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p + (side * v.x + up * v.y + f * v.z) * size * 0.95, 1.0)).xyz;
	NORMAL = normalize(up + side * sign(VERTEX.x) * beat * 0.4);
}

void fragment() {
	ALBEDO = tint * mix(1.0, 0.34, dark);
	ROUGHNESS = 0.9;
	BACKLIGHT = tint * 0.35;
}
