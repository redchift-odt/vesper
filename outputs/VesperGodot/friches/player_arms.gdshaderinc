// Weapon and glove surfaces of the first-person view: baked sheets (colour, occlusion +
// roughness + metal, relief), rain running on them, and the tint of the techniques.
uniform sampler2D paint : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D matter : filter_linear_mipmap_anisotropic;
uniform sampler2D relief : hint_normal, filter_linear_mipmap_anisotropic;
uniform float cloth = 0.0;             // gloves and sleeves drink the rain, the weapon sheds it
uniform float calm = 0.20;              // the valley's grading is warm: gold, leather and skin start quieter
uniform float age = 0.0;               // 1: as found, dull metal, verdigris and rust; 0: restored
uniform vec3 rust_deep = vec3(0.070, 0.040, 0.024);      // tarnish of the white metals, in the pits and on the skin
uniform vec3 rust_pale = vec3(0.150, 0.071, 0.032);
uniform float matte = 0.05;             // least roughness: bright silver would burn in the sun
uniform vec4 ember : source_color = vec4(0.0);   // slow glow of the hot parts (w: strength)
global uniform float wet;
global uniform float rain;
global uniform float night;
// Techniques: xyz colour, w amount; style 0 heat, 1 frost, 2 current, 3 iron.
instance uniform vec4 aura : source_color = vec4(0.0);
instance uniform float aura_style = 0.0;
instance uniform float flex = 0.0;     // bow limbs bend back while the string is drawn
varying vec3 obj;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float grain(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	vec2 a = i.xy + i.z * 17.13;
	vec2 b = a + 17.13;
	float lo = mix(mix(hash21(a), hash21(a + vec2(1, 0)), f.x), mix(hash21(a + vec2(0, 1)), hash21(a + vec2(1, 1)), f.x), f.y);
	float hi = mix(mix(hash21(b), hash21(b + vec2(1, 0)), f.x), mix(hash21(b + vec2(0, 1)), hash21(b + vec2(1, 1)), f.x), f.y);
	return mix(lo, hi, f.z);
}

// What is held against the face is never cut open by the near plane of the camera: under twice
// that distance the depth is squeezed instead of being clipped (reversed depth, near = 1).
vec4 held_close(vec4 at, mat4 projection) {
	float near = projection[3][2];
	if (at.w > 0.0 && at.w < near * 2.0) {
		at.z = at.w * (1.0 - at.w / (near * 4.0));
	}
	return at;
}

#ifndef OWN_VERTEX
void vertex() {
	obj = VERTEX;
#ifdef BOW
	float reach = max(abs(VERTEX.y) - 0.07, 0.0);
	VERTEX.z += flex * reach * reach * 1.15;
	VERTEX.y -= sign(VERTEX.y) * flex * reach * reach * 0.34;
#endif
	POSITION = held_close(PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)), PROJECTION_MATRIX);
}
#endif

void fragment() {
	vec3 base = texture(paint, UV).rgb;
	vec3 orm = texture(matter, UV).rgb;
	vec3 look = texture(relief, UV).rgb;
	base = mix(base, vec3(dot(base, vec3(0.30, 0.59, 0.11))), calm);
	// Gloves and sleeves move: what the cuff hid when the shade was baked comes out in the light.
	float ao = mix(orm.r, 0.44 + 0.56 * orm.r, cloth);
	float r = orm.g;
	float m = orm.b;
#ifndef PLAIN
	if (age > 0.0) {
		float n = grain(obj * 55.0) * 0.55 + grain(obj * 190.0 + 3.0) * 0.45;
		float pit = 1.0 - ao;
		float lum = dot(base, vec3(0.30, 0.59, 0.11));
		float gold = smoothstep(0.22, 0.45, (base.r - base.b) / max(base.r, 1e-3));
		// Bronze goes brown, then green where the water stays; steel rusts from the corners.
		float dull = m * age * smoothstep(0.02, 0.80, n + pit * 0.45);
		base = mix(base, base * vec3(1.10, 0.90, 0.70) + vec3(0.020, 0.012, 0.007), m * age * (1.0 - gold));
		vec3 old = mix(mix(rust_deep, rust_pale, n), mix(vec3(0.075, 0.050, 0.028), vec3(0.165, 0.110, 0.060), n), gold);
		float green = m * age * gold * smoothstep(0.62, 0.92, pit * 0.75 + n * 0.72);
		base = mix(base, old, dull * 0.72);
		base = mix(base, vec3(0.120, 0.235, 0.190) * (0.7 + 0.6 * n), green * 0.75);
		r = mix(r, 0.66 + 0.16 * n, max(dull * 0.80, green));
		// Wood, leather and enamel fade.
		base = mix(base, vec3(lum) * vec3(0.98, 0.93, 0.84) * (0.72 + 0.35 * n), (1.0 - m) * age * 0.38);
		r = mix(r, r + 0.12, (1.0 - m) * age);
		m *= 1.0 - max(dull * 0.62, green * 0.95);
	}
#endif
	// Rain: a dark film on cloth and wood, beads on the metal.
	float soak = clamp(wet, 0.0, 1.0);
	if (soak > 0.01) {
		base *= mix(1.0, mix(0.66, 0.70, cloth), soak * (1.0 - m) * smoothstep(0.25, 0.55, r));
		float up = clamp((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y * 0.6 + 0.5, 0.0, 1.0);
		float bead = 0.0;
#ifndef PLAIN
		vec2 cell = obj.xz * 210.0 + obj.y * 190.0;
		vec2 id = floor(cell);
		vec2 q = fract(cell) - 0.5 - (vec2(hash21(id), hash21(id + 7.1)) - 0.5) * 0.5;
		float size = hash21(id + 3.7);
		bead = smoothstep(0.30 * size, 0.30 * size - 0.12, length(q)) * step(0.55, size) * up * soak * (1.0 - cloth);
		look.xy += q * bead * 0.9;
#endif
		r = mix(r, mix(r * 0.55, 0.16, bead), soak * mix(1.0, 0.45, cloth));
	}
	// The hunter's own coat and the ground send some light back: never a black cut-out against the sky.
	float sky = clamp((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).y * 0.35 + 0.65, 0.0, 1.0);
	EMISSION += base * vec3(0.92, 0.97, 1.0) * ao * sky * mix(0.115, 0.014, night);
	if (ember.a > 0.0) {
		EMISSION += ember.rgb * ember.a * smoothstep(0.35, 0.9, m * 0.2 + ao) * (0.7 + 0.3 * sin(TIME * 2.3));
	}
	if (aura.a > 0.001) {
		float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.5);
		float grit = grain(obj * 90.0) * 0.6 + grain(obj * 260.0 + 3.0) * 0.4;
		if (aura_style < 0.5) {
			float hot = smoothstep(1.0 - 0.5 * aura.a, 1.35 - 0.4 * aura.a, grit * 0.75 + fres * 0.65);
			EMISSION += aura.rgb * hot * 1.1 * aura.a;
		} else if (aura_style < 1.5) {
			float rime = smoothstep(1.0 - aura.a, 1.3 - aura.a, grit + 0.4 * max(NORMAL.y, 0.0) + fres * 0.3);
			base = mix(base, vec3(0.72, 0.80, 0.86), rime * 0.85);
			r = mix(r, 0.35, rime);
			m = mix(m, 0.0, rime);
		} else if (aura_style < 2.5) {
			float t = floor(TIME * 24.0);
			float line = smoothstep(0.035, 0.0, abs(grain(obj * 34.0 + t * 1.7) - 0.5));
			EMISSION += aura.rgb * line * aura.a * 1.6;
		} else {
			base = mix(base, vec3(0.32, 0.31, 0.30) * (0.7 + 0.5 * grit), aura.a * 0.85);
			m = mix(m, 0.9, aura.a);
			r = mix(r, 0.34 + 0.25 * grit, aura.a);
			EMISSION += aura.rgb * fres * aura.a * 0.25;
		}
	}
	ALBEDO = base;
	ROUGHNESS = clamp(r, matte, 1.0);
	METALLIC = m;
	SPECULAR = mix(0.45, 0.24, cloth);
	NORMAL_MAP = look;
	NORMAL_MAP_DEPTH = 1.0;
	RIM = cloth * 0.05;
	RIM_TINT = 0.7;
	AO = ao;
	AO_LIGHT_AFFECT = 0.35;
}
