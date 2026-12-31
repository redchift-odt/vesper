shader_type spatial;
render_mode cull_back, depth_prepass_alpha;
// Blown glass, enamel lamps and light held in the first-person weapons.
uniform vec4 tint : source_color = vec4(0.7, 0.85, 0.9, 0.25);
uniform float rough = 0.05;
uniform float glow = 0.0;              // strength of the inner light
uniform float pulse = 0.0;             // how much that light breathes
uniform float swirl = 0.0;             // veils drifting inside the glass
uniform float level = 1.0;             // what is left of the filling, 0..1
uniform vec2 span = vec2(0.0, 0.0);    // its bottom and its top, along the axis y of the part
uniform float rime = 0.0;              // frost ferns grown on the glass
uniform float heat = 0.0;              // 1: embers, dark crust and bright cracks
instance uniform vec4 aura : source_color = vec4(0.0);
instance uniform float aura_style = 0.0;
instance uniform float flex = 0.0;
varying vec3 obj;

float hash(vec3 p) {
	p = fract(p * vec3(0.1031, 0.11369, 0.13787));
	p += dot(p, p.yzx + 19.19);
	return fract((p.x + p.y) * p.z);
}

float veil(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

void vertex() {
	obj = VERTEX;
}

void fragment() {
	float facing = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float rim = pow(1.0 - facing, 2.2);
	vec3 c = tint.rgb;
	float a = mix(tint.a, 1.0, rim * 0.75);
	float full = 1.0;
	if (span.y != span.x && obj.y < span.y + 0.002) {
		float top = mix(span.x, span.y, level) + 0.0016 * sin(obj.x * 700.0 + TIME) * sin(obj.z * 620.0 - TIME * 0.7);
		full = 1.0 - smoothstep(top - 0.0015, top + 0.0015, obj.y);
	}
	if (glow > 0.0) {
		float w = 1.0;
		if (swirl > 0.0) {
			float q = veil(obj * 120.0 + vec3(0.0, TIME * 0.25, TIME * 0.6)) * 0.6 + veil(obj * 260.0 - vec3(TIME * 0.4, 0.0, 0.0)) * 0.4;
			w = mix(1.0, smoothstep(0.25, 0.75, q) * 1.6, swirl);
		}
		if (heat > 0.0) {
			float t = clamp(w * 0.75, 0.0, 1.0);
			c = mix(mix(vec3(0.16, 0.008, 0.0), vec3(1.0, 0.16, 0.006), smoothstep(0.0, 0.62, t)), vec3(1.0, 0.46, 0.07), smoothstep(0.62, 1.0, t));
			w = 0.30 + 0.85 * t;
		}
		float breath = 1.0 + pulse * 0.35 * sin(TIME * 2.1) + pulse * 0.12 * sin(TIME * 7.3);
		EMISSION = c * glow * w * breath * (0.35 + 0.65 * facing) * full;
		a = mix(a * mix(0.15, 1.0, full), max(a, 0.55 * w), full * step(0.001, swirl));
	}
	float ice = 0.0;
	if (rime > 0.0) {
		// Ferns: feathered ridges that thicken in soft patches, never a crust.
		vec3 q = obj * 330.0;
		q += vec3(veil(obj * 130.0), veil(obj * 130.0 + 5.0), veil(obj * 130.0 + 9.0)) * 6.0;
		float ridge = 1.0 - abs(veil(q) * 2.0 - 1.0);
		float fine = 1.0 - abs(veil(q * 2.3 + 3.0) * 2.0 - 1.0);
		float patch_ = smoothstep(0.35, 0.80, veil(obj * 46.0 + 2.0));
		ice = (smoothstep(0.45, 1.0, ridge) * 0.65 + smoothstep(0.55, 1.0, fine) * 0.35) * patch_ * rime;
	}
	ALBEDO = mix(c * mix(0.35, 0.9, rim), vec3(0.58, 0.70, 0.77), ice);
	ALPHA = clamp(mix(a, 0.80, ice), 0.0, 1.0);
	ROUGHNESS = mix(rough, 0.7, ice);
	METALLIC = 0.0;
	SPECULAR = 0.85;
	EMISSION += aura.rgb * rim * aura.a * 0.2;
}
