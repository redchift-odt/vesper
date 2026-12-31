shader_type spatial;
render_mode diffuse_burley, specular_disabled, cull_disabled;
// A flock that leaves its roof, turns over the place and comes home. Every bird flies here, in the vertex shader.
// Instance origin = its perch. INSTANCE_CUSTOM = four chances. COLOR.r = how far along the wing, COLOR.g = belly.
uniform float age = -1.0;            // seconds since they left, negative: nobody in the air
uniform float last = 26.0;           // seconds of flight
uniform vec3 middle = vec3(0.0);     // what they turn around
uniform float reach = 14.0;          // radius of their round, metres
uniform float size = 1.0;
uniform float beat = 1.0;            // wing beats, 1 = swallow
uniform vec3 back : source_color = vec3(0.05, 0.06, 0.09);
uniform vec3 belly : source_color = vec3(0.62, 0.52, 0.42);
varying float under;

float flown(float t, vec4 c) {
	return clamp((t - c.r * 1.7) / (last - 1.7 - c.g * 5.0), 0.0, 1.0);
}

vec3 path(float t, vec3 perch, vec4 c) {
	float u = flown(t, c);
	float side = c.b < 0.86 ? 1.0 : -1.0;                    // some always turn the other way
	float a = c.a * 6.283 + side * t * mix(0.62, 0.95, c.g);
	float r = reach * (0.55 + 0.55 * c.b + 0.16 * sin(t * 0.7 + c.r * 20.0));
	vec3 round_ = middle + vec3(cos(a) * r, 5.0 + 9.0 * c.g + 2.4 * sin(t * 0.9 + c.r * 9.0) + 1.2 * sin(t * 2.1 + c.a * 17.0), sin(a) * r * 0.82);
	round_ += vec3(sin(t * 1.7 + c.a * 30.0), 0.0, cos(t * 1.3 + c.r * 30.0)) * 0.9;
	float leave = smoothstep(0.0, 0.17, u);
	float back_ = smoothstep(0.80, 1.0, u);
	vec3 p = mix(perch, round_, leave * (1.0 - back_));
	p.y += sin(clamp(u / 0.17, 0.0, 1.0) * 3.1416) * 1.6;
	return p;
}

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	vec3 perch = MODEL_MATRIX[3].xyz;
	float u = flown(age, c);
	vec3 p = path(age, perch, c);
	vec3 p1 = path(age + 0.08, perch, c);
	vec3 p2 = path(age + 0.16, perch, c);
	vec3 way = p1 - p + vec3(0.0001, 0.0, 0.0);
	vec3 nose = normalize(way);
	vec3 turn = (p2 - 2.0 * p1 + p) / 0.0064;
	vec3 up = normalize(vec3(0.0, 9.0, 0.0) + turn * vec3(1.6, 0.3, 1.6));
	vec3 side = normalize(cross(nose, up));
	up = cross(side, nose);
	// They beat hard to leave and to climb, then let themselves slide.
	float climb = smoothstep(-0.05, 0.25, nose.y) + 1.0 - smoothstep(0.02, 0.24, u) + smoothstep(0.84, 0.96, u);
	float works = clamp(climb + step(0.45, sin(age * 1.1 + c.r * 40.0)), 0.0, 1.0);
	float flap = mix(0.16, sin(age * mix(46.0, 60.0, c.g) * beat + c.a * 50.0) * 0.95 + 0.12, works);
	vec3 v = VERTEX * size * mix(0.85, 1.15, c.b);
	float span = abs(v.x);
	float s = sign(v.x);
	v = vec3(s * span * cos(flap), v.y + span * sin(flap) * (1.0 + COLOR.r * 0.35), v.z);
	float there = step(0.0, age) * smoothstep(0.0, 0.015, u) * (1.0 - smoothstep(0.985, 1.0, u));
	vec3 world = p + (side * v.x + up * v.y - nose * v.z) * there;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(world, 1.0);
	VERTEX = (VIEW_MATRIX * vec4(world, 1.0)).xyz;
	vec3 n = normalize(up * cos(flap) - side * s * sin(flap));
	NORMAL = (VIEW_MATRIX * vec4(n, 0.0)).xyz;
	under = COLOR.g;
}

void fragment() {
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL;
	float low = smoothstep(0.1, -0.5, (INV_VIEW_MATRIX * vec4(n, 0.0)).y);
	ALBEDO = mix(back, belly, low * under);
	NORMAL = n;
	ROUGHNESS = 0.9;
	BACKLIGHT = belly * 0.10;
}
