shader_type spatial;
render_mode cull_back;
// Weapon, glove and sleeve surfaces of the first-person view. Fully lit by the scene: the
// baked occlusion of the models sits in the vertex colour, everything else is detail
// textures (tex/arms) mapped on the model UVs, wear on the edges and a little grime.
uniform vec4 pigment : source_color = vec4(0.5);
uniform float metal = 0.0;
uniform float rough = 0.5;
uniform int kind = 0;                 // 0 steel, 1 enamel, 2 leather, 3 cloth, 4 wood, 5 glass, 6 lamp
uniform float grain_scale = 2.0;
uniform sampler2D grain : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D relief : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D wear : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec4 lamp : source_color = vec4(0.0);
// Techniques tint the hands and the weapon: xyz colour, w amount; style 0 heat, 1 frost, 2 current, 3 iron.
instance uniform vec4 aura : source_color = vec4(0.0);
instance uniform float aura_style = 0.0;
instance uniform float flex = 0.0;    // bow limbs bend back while the string is drawn
varying vec3 obj;

void vertex() {
	obj = VERTEX;
	float reach = max(abs(VERTEX.x) - 0.06, 0.0) * step(VERTEX.z, -0.55);
	VERTEX.z += flex * reach * reach * 1.5;
	VERTEX.x -= sign(VERTEX.x) * flex * reach * reach * 0.35;
}

float hash(vec3 p) {
	return fract(sin(dot(p, vec3(12.9898, 78.233, 37.719))) * 43758.5453);
}

void fragment() {
	vec2 uv = UV;
	float ao = smoothstep(0.0, 0.85, COLOR.r);
	vec3 w = texture(wear, uv * 1.3).rgb;
	float smudge = texture(wear, uv * 0.55 + 0.31).g;
	float scratch = w.r * w.r;
	vec3 g = texture(grain, uv * grain_scale).rgb;
	vec3 base = pigment.rgb;
	vec3 geo = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	// Curvature from the smooth normal: bevels and corners rub bright.
	float curve = clamp(length(fwidth(NORMAL)) / max(length(fwidth(VERTEX)) * 260.0, 1e-4), 0.0, 1.0);
	float r = rough;
	float m = metal;
	float depth = 0.6;
	float spec = 0.5;
	if (kind == 0) {
		base = max(base, vec3(0.045));
		float fine = texture(wear, uv * 3.3 + 0.61).g;
		base *= 0.72 + 0.5 * smudge + 0.25 * (fine - 0.3);
		float rub = clamp(curve * (0.35 + 0.9 * w.b) + scratch * 0.55, 0.0, 1.0);
		base = mix(base, vec3(0.50, 0.49, 0.46), rub * 0.6);
		m = mix(max(m, 0.55), 0.95, rub);
		r = clamp(rough + 0.34 * smudge + 0.22 * (fine - 0.3) - 0.06 - 0.12 * rub, 0.24, 0.9);
		depth = 0.35;
	} else if (kind == 1) {
		// Old field paint: faded, rubbed to the metal along the scratches, dirty in the corners.
		float grey = dot(base, vec3(0.3, 0.59, 0.11));
		base = mix(vec3(grey), base, 0.86) * min(0.78, 0.17 / max(grey, 0.02));
		// The panels are large: the wear is laid in object space, at its true size.
		vec3 flat_n = abs(normalize(cross(dFdx(obj), dFdy(obj))));
		vec2 q = flat_n.y > max(flat_n.x, flat_n.z) ? obj.xz : (flat_n.x > flat_n.z ? obj.zy : obj.xy);
		vec3 big = texture(wear, q * 1.7 + 0.13).rgb;
		vec3 near = texture(wear, q * 4.6 + 0.57).rgb;
		float fine = texture(wear, q * 11.0).g;
		base *= 0.70 + 0.42 * big.g + 0.22 * (fine - 0.3);
		base = mix(base, vec3(0.115, 0.10, 0.08), 0.42 * smoothstep(0.38, 0.85, near.g * 0.6 + big.g * 0.4));
		float cut = near.r * near.r * 0.9 + big.r * big.r * 0.5;
		float chip = smoothstep(0.34, 0.60, curve * (0.35 + near.b + fine * 0.5) + scratch * 0.7 + cut);
		float under = smoothstep(0.18, 0.34, curve * (0.35 + near.b + fine * 0.5) + scratch * 0.7 + cut);
		// Primer around the chips, bare steel inside.
		base = mix(base, base * 0.45 + vec3(0.05, 0.035, 0.028), under * 0.7);
		base = mix(base, vec3(0.33, 0.32, 0.30), chip * 0.85);
		base *= mix(0.45, 1.0, smoothstep(0.0, 0.55, ao));
		m = mix(0.0, 0.8, chip);
		r = clamp(mix(0.40 + 0.50 * big.g + 0.35 * (fine - 0.3) + 0.15 * near.g, 0.40, chip), 0.30, 0.95);
		depth = 0.35;
	} else if (kind == 2) {
		float tone = dot(g, vec3(0.33)) * 5.2;
		float fold = texture(wear, uv * 1.9 + 0.23).g;
		base = max(base, vec3(0.032)) * mix(0.55, 1.35, clamp(tone, 0.0, 1.2)) * (0.72 + 0.7 * fold);
		base = mix(base, vec3(0.16, 0.13, 0.10), 0.35 * smoothstep(0.45, 0.9, smudge));
		base = mix(base, base * 1.9 + 0.02, curve * 0.45);
		r = clamp(0.60 + 0.30 * (fold - 0.3) + 0.15 * smudge - 0.12 * curve, 0.36, 0.95);
		depth = 2.2;
		m = 0.0;
	} else if (kind == 3) {
		float tone = dot(g, vec3(0.33)) * 7.5;
		base = mix(vec3(dot(base, vec3(0.3, 0.59, 0.11))), base, 0.62) * 0.8;
		base = max(base, vec3(0.03)) * mix(0.7, 1.4, clamp(tone, 0.0, 1.2));
		base = mix(base, base * 1.5 + 0.015, curve * 0.5);
		base *= 0.70 + 0.55 * smudge;
		r = 0.92;
		depth = 0.8;
		m = 0.0;
		spec = 0.25;
	} else if (kind == 4) {
		base = mix(g * 0.55, g * (base * 2.6), 0.30);
		base = mix(base, base * 1.6 + 0.03, curve * 0.6);
		base *= 0.62 + 0.55 * smudge;
		r = clamp(0.38 + 0.35 * smudge - 0.08 * curve, 0.28, 0.8);
		depth = 0.5;
		m = 0.0;
	} else if (kind == 5) {
		base = vec3(0.02, 0.03, 0.05);
		m = 0.0;
		r = 0.05 + 0.12 * smudge;
		spec = 0.9;
		depth = 0.0;
	} else {
		base = base * 0.5;
		m = 0.0;
		r = 0.35;
		EMISSION = lamp.rgb * 1.6;
	}
	NORMAL_MAP = texture(relief, uv * grain_scale).rgb;
	NORMAL_MAP_DEPTH = depth;
	if (kind == 3 || kind == 2) {
		// Soft fuzz of cloth and worn leather against the light.
		RIM = kind == 3 ? 0.35 : 0.12;
		RIM_TINT = 0.6;
	}
	if (aura.a > 0.001) {
		float fres = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.5);
		float grit = texture(wear, uv * 0.9 + vec2(0.0, TIME * 0.02)).g;
		if (aura_style < 0.5) {
			// Heat: the thin edges glow, the flat faces stay dark.
			float hot = smoothstep(1.0 - 0.5 * aura.a, 1.35 - 0.4 * aura.a, grit * 0.55 + curve * 0.45 + fres * 0.55);
			EMISSION += aura.rgb * hot * 1.1 * aura.a;
		} else if (aura_style < 1.5) {
			float rime = smoothstep(1.0 - aura.a, 1.3 - aura.a, grit + 0.4 * max(NORMAL.y, 0.0) + fres * 0.3);
			base = mix(base, vec3(0.72, 0.80, 0.86), rime * 0.85);
			r = mix(r, 0.35, rime);
			m = mix(m, 0.0, rime);
		} else if (aura_style < 2.5) {
			float t = floor(TIME * 24.0);
			float line = smoothstep(0.035, 0.0, abs(texture(wear, uv * 0.6 + vec2(hash(vec3(t)), hash(vec3(t + 3.0)))).g - 0.42));
			EMISSION += aura.rgb * line * aura.a * 1.6;
		} else {
			base = mix(base, vec3(0.32, 0.31, 0.30) * (0.7 + 0.5 * grit), aura.a * 0.85);
			m = mix(m, 0.9, aura.a);
			r = mix(r, 0.34 + 0.25 * smudge, aura.a);
			EMISSION += aura.rgb * fres * aura.a * 0.25;
		}
	}
	ALBEDO = clamp(base, vec3(0.02), vec3(0.8)) * mix(0.55, 1.0, ao);
	ROUGHNESS = r;
	METALLIC = m;
	SPECULAR = spec;
	AO = ao;
	AO_LIGHT_AFFECT = 0.45;
}
