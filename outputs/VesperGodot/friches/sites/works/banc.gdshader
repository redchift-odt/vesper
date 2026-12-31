shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Fish of the flooded fish market (criee.gd): each goes about its pool; when the bell rings they all come and
// turn under the auctioneer's desk, and some leap. One draw.
// INSTANCE_CUSTOM: phase, place along the pool, place across, sort. MODEL_MATRIX: the middle of the pool.
uniform vec2 room = vec2(18.6, 3.5);     // half size of the pool
uniform vec3 bell = vec3(0.0);           // where they gather, from the middle of the pool
uniform float come = 0.0;                // 0 scattered, 1 here
varying vec3 tint;
varying float back;

vec3 way(vec4 c, float t) {
	float a = c.x * 6.2831853;
	float v = 0.05 + 0.06 * c.w;
	vec3 home = vec3((c.y * 2.0 - 1.0) * room.x * 0.86 + 1.9 * sin(t * v * 2.3 + a), -0.13 - 0.05 * sin(t * 0.3 + a * 3.0), (c.z * 2.0 - 1.0) * room.y * 0.62 + 1.0 * sin(t * v * 3.7 + a * 1.7));
	float r = 0.35 + 1.75 * fract(c.y * 7.3 + c.z);
	float w = a + t * (1.5 - 0.42 * r) * (c.w > 0.86 ? -1.0 : 1.0);
	vec3 here = bell + vec3(cos(w) * r * 1.5, -0.10 - 0.06 * fract(c.z * 5.7), sin(w) * r * 0.9);
	here.z = clamp(here.z, -room.y, room.y);
	float k = smoothstep(c.x * 0.45, 0.55 + c.x * 0.45, come);
	vec3 p = mix(home, here, k);
	// One in four leaps now and then.
	float beat = fract(t * 0.19 + c.x * 7.0);
	float leap = step(0.74, c.z) * k * step(beat, 0.16);
	float s = beat / 0.16;
	p.y += leap * (4.0 * s * (1.0 - s) * (0.30 + 0.35 * c.y));
	p.x += leap * (s - 0.5) * 0.3;
	return p;
}

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	vec3 p = way(c, TIME);
	vec3 f = normalize(way(c, TIME + 0.05) - p + vec3(1e-5, 0.0, 0.0));
	vec3 side = normalize(cross(f, vec3(0.0, 1.0, 0.0)));
	vec3 up = cross(side, f);
	float size = 0.80 + 0.55 * c.w;
	vec3 v = VERTEX * size;
	float tail = clamp(0.5 - VERTEX.z / 0.36, 0.0, 1.0);
	v.x += sin(TIME * (7.0 + 5.0 * come) + c.x * 40.0 + VERTEX.z * 13.0) * 0.045 * tail * tail;
	back = VERTEX.y / 0.05;
	tint = c.w > 0.80 ? vec3(0.80, 0.26, 0.06) : (c.w > 0.70 ? vec3(0.75, 0.70, 0.58) : vec3(0.10, 0.17, 0.19));
	VERTEX = p + side * v.x + up * v.y + f * v.z;
	NORMAL = normalize(side * NORMAL.x + up * NORMAL.y + f * NORMAL.z);
}

void fragment() {
	float bars = 0.75 + 0.25 * sin(UV.y * 60.0 + sin(UV.x * 9.0) * 2.0);
	vec3 belly = vec3(0.62, 0.66, 0.64);
	ALBEDO = mix(belly, tint * bars, smoothstep(-0.35, 0.45, back));
	METALLIC = 0.35;
	ROUGHNESS = 0.28;
}
