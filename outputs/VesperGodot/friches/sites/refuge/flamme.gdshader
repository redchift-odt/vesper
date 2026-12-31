shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Glass of the lanterns: milky by day, a living flame from dusk to dawn. Sways with its frame.
global uniform float night;
uniform float lit = 0.0;
uniform float swing = 1.0;
uniform vec3 tint : source_color = vec3(1.0, 0.62, 0.28);
uniform float always = 0.0;         // lamps of the rooms and hearths never go out
uniform vec4 kindled = vec4(0.0, 0.0, -1.0, 0.0);      // see village.gdshaderinc
varying float flick;
varying float on;
varying vec3 local;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float a = swing * (sin(TIME * 1.3 + o.x * 1.7 + o.z) + 0.5 * sin(TIME * 2.9 + o.z * 2.3)) * 0.05;
	float b = swing * sin(TIME * 1.1 + o.z * 1.9) * 0.03;
	mat3 r = mat3(vec3(cos(a), sin(a), 0.0), vec3(-sin(a), cos(a), 0.0), vec3(0.0, 0.0, 1.0)) * mat3(vec3(1.0, 0.0, 0.0), vec3(0.0, cos(b), sin(b)), vec3(0.0, -sin(b), cos(b)));
	VERTEX = r * VERTEX;
	NORMAL = r * NORMAL;
	float t = TIME * 7.0 + o.x * 13.0 + o.z * 7.0;
	flick = 0.90 + 0.06 * sin(t) + 0.05 * sin(t * 2.37 + 1.0) + 0.03 * sin(t * 5.1);
	local = VERTEX;
	on = kindled.z < 0.0 ? lit : lit * (1.0 - smoothstep(kindled.z - 1.0, kindled.z, distance(o.xz, kindled.xy)));
}

void fragment() {
	float glow = max(on, always);
	// Lanterns light one after the other as the evening falls.
	float d = length((UV - vec2(0.5, 0.62)) * vec2(1.6, 1.0));
	float core = 1.0 - smoothstep(0.0, 0.55, d);
	vec3 n = FRONT_FACING ? NORMAL : -NORMAL;
	ALBEDO = mix(vec3(0.34, 0.29, 0.20), vec3(0.3, 0.18, 0.08), glow);
	EMISSION = tint * (1.1 + 4.2 * core * core) * glow * flick * mix(1.5, 0.75, night) + vec3(0.04, 0.03, 0.018) * (1.0 - glow);
	NORMAL = n;
	ROUGHNESS = 0.18;
	SPECULAR = 0.6;
}
