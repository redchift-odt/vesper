shader_type particles;
// One motion model for every pooled emitter of fx.gd. Particles are emitted one by one with
// their own transform (basis = size), velocity, colour and CUSTOM = (spin, age, seed, life).
uniform vec3 pull = vec3(0.0, -9.8, 0.0);
uniform float drag = 0.5;
uniform float swirl = 0.0;
uniform float flutter = 0.0;
uniform int style = 0;               // 0 billboard, 1 stretched along its velocity, 2 tumbling mesh
uniform float stretch = 0.03;
uniform float floor_bounce = 0.0;    // > 0: bounces on the height stored in USERDATA1.x

float hash(uint n) {
	n = (n << 13U) ^ n;
	return float((n * (n * n * 15731U + 789221U) + 1376312589U) & 0x7fffffffU) / float(0x7fffffff);
}

void start() {
	if (RESTART_CUSTOM) {
		CUSTOM = vec4(0.0, 0.0, hash(NUMBER + RANDOM_SEED), 1.0);
	}
}

void process() {
	CUSTOM.y += DELTA / max(CUSTOM.w, 0.02);
	if (CUSTOM.y >= 1.0) {
		ACTIVE = false;
	}
	float s = CUSTOM.z * 57.0;
	vec3 acc = pull;
	vec3 p = TRANSFORM[3].xyz;
	if (swirl > 0.0) {
		acc += swirl * vec3(sin(p.y * 1.7 + TIME * 1.3 + s), 0.5 * cos(p.x * 1.9 + TIME * 1.1 + s), sin(p.x * 1.3 - TIME * 1.7 + s * 2.0));
	}
	if (flutter > 0.0) {
		acc += flutter * vec3(sin(TIME * 5.0 + s), 0.0, cos(TIME * 4.3 + s));
	}
	VELOCITY += acc * DELTA;
	VELOCITY *= exp(-drag * DELTA);
	if (style == 0) {
		CUSTOM.x += (fract(s) - 0.5) * 1.2 * DELTA;
	} else if (style == 1) {
		float size = length(TRANSFORM[0].xyz);
		float v = length(VELOCITY);
		vec3 along = v > 0.001 ? VELOCITY / v : vec3(0.0, 1.0, 0.0);
		vec3 side = normalize(cross(along, abs(along.y) < 0.95 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0)));
		TRANSFORM[0].xyz = side * size;
		TRANSFORM[1].xyz = along * (size + v * stretch);
		TRANSFORM[2].xyz = cross(side, along) * size;
	} else {
		float a = (3.0 + 9.0 * fract(s * 1.7)) * DELTA * exp(-CUSTOM.y * 1.5);
		vec3 axis = normalize(vec3(sin(s), cos(s * 1.3), sin(s * 2.1) + 0.1));
		float c = cos(a);
		float n = sin(a);
		mat3 rot = mat3(
			vec3(c + axis.x * axis.x * (1.0 - c), axis.y * axis.x * (1.0 - c) + axis.z * n, axis.z * axis.x * (1.0 - c) - axis.y * n),
			vec3(axis.x * axis.y * (1.0 - c) - axis.z * n, c + axis.y * axis.y * (1.0 - c), axis.z * axis.y * (1.0 - c) + axis.x * n),
			vec3(axis.x * axis.z * (1.0 - c) + axis.y * n, axis.y * axis.z * (1.0 - c) - axis.x * n, c + axis.z * axis.z * (1.0 - c)));
		mat3 basis = rot * mat3(TRANSFORM[0].xyz, TRANSFORM[1].xyz, TRANSFORM[2].xyz);
		TRANSFORM[0].xyz = basis[0];
		TRANSFORM[1].xyz = basis[1];
		TRANSFORM[2].xyz = basis[2];
	}
}
