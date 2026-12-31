// Matter of the village: what every surface of Le Refuge shares. A lived-in place: limewash redone each
// spring, oak silvered by the rain, stone from the dead city; dirt settles only where nobody can reach.
// COLOR (village_kit.py): r = layer, g = occlusion, b = tone of the piece, a = tint. UV in metres.
#include "res://friches/sites/refuge/palette.gdshaderinc"
const int LAYERS = 20;
// size of the scan in metres, its mean luminance, how far a tint replaces its colour, roughness added
const vec4 INFO[LAYERS] = {
	vec4(2.2, 0.287, 1.0, 0.05), vec4(2.4, 0.129, 0.45, 0.05), vec4(2.5, 0.138, 0.6, 0.0), vec4(1.5, 0.130, 0.55, 0.05),
	vec4(0.9, 0.165, 0.85, 0.05), vec4(1.7, 0.124, 0.8, 0.05), vec4(1.3, 0.112, 1.0, 0.0), vec4(1.9, 0.187, 0.7, -0.15),
	vec4(1.7, 0.222, 0.5, 0.0), vec4(2.6, 0.148, 0.5, 0.0), vec4(0.7, 0.050, 0.9, 0.0), vec4(1.6, 0.195, 0.9, 0.0),
	vec4(0.45, 0.465, 1.0, 0.1), vec4(0.34, 0.190, 0.35, 0.1), vec4(1.0, 0.160, 0.0, 0.1), vec4(0.30, 0.520, 1.0, 0.1),
	vec4(1.0, 0.200, 0.0, 0.0), vec4(1.0, 0.300, 0.0, 0.1), vec4(0.6, 0.090, 0.9, 0.0), vec4(1.4, 0.120, 0.0, 0.1)
};
global uniform float night;
uniform float lit = 0.0;             // lanterns: 0 out, 1 burning (dusk, night, rain)
global uniform float wet;
uniform sampler2DArray scans : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray reliefs : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
// Light of the lanterns, computed once with the real walls of the village (village_plan.py). Layer 0: lanterns
// lit at dusk, layer 1: lamps of the rooms, always lit. r = strength, gb = direction, a = height of the lamp.
uniform sampler2DArray lamplight : filter_linear, repeat_disable;
uniform vec4 lamp_zone = vec4(0.0, 0.0, 0.005, 0.005);
uniform float lamp_gain = 1.0;
uniform float indoor = 0.0;
// Lanterns that light one after the other: xy = where it starts (x, z), z = how far it has gone, negative = everywhere.
uniform vec4 kindled = vec4(0.0, 0.0, -1.0, 0.0);
// The abandoned places along the paths wear the same matter: years without a brush, and the height of their own ground.
uniform float age = 0.0;
uniform float level = 0.0;
const vec3 FLAME = vec3(1.0, 0.58, 0.25);

// Strength (x) of one layer at a point, and the way to its lamps. Read a hand's breadth in front of the
// surface, in the open air: a wall never takes the light of its other side.
float lamp_layer(vec3 p, vec3 n, float which, out vec3 way) {
	vec4 m = texture(lamplight, vec3((p.xz + n.xz * 0.35 - lamp_zone.xy) * lamp_zone.zw, which));
	float dy = m.a * 16.0 - 4.0 - p.y;
	way = normalize(vec3(m.g * 2.0 - 1.0, clamp(dy / 2.2, -1.2, 1.2), m.b * 2.0 - 1.0) + vec3(0.0, 0.001, 0.0));
	return m.r * m.r * 4.0 / (1.0 + dy * dy * 0.10);
}

float lit_at(vec3 p) {
	return kindled.z < 0.0 ? lit : lit * (1.0 - smoothstep(kindled.z - 2.0, kindled.z, distance(p.xz, kindled.xy)));
}

vec2 lamp_powers(vec3 p) {
	float dusk = lit_at(p);
	// The eye opens in the dark: the same lamp asks for less light at night.
	float open_ = mix(2.1, 1.0, night);
	return indoor > 0.5 ? vec2(dusk * 0.7, mix(2.3, 0.75, night)) : vec2(dusk * open_ * 1.25, mix(0.25, 0.7, night));
}

// What the lanterns add to a surface of this colour, whatever the number of lanterns.
vec3 lantern_glow(vec3 p, vec3 n, vec3 albedo, float ao) {
	vec3 a;
	vec3 b;
	vec2 l = vec2(lamp_layer(p, n, 0.0, a), lamp_layer(p, n, 1.0, b)) * lamp_powers(p);
	float sum = l.x * (0.28 + 0.72 * max(dot(n, a), 0.0)) + l.y * (0.28 + 0.72 * max(dot(n, b), 0.0));
	vec3 warm = albedo * mix(FLAME, vec3(1.0, 0.69, 0.41), indoor) * (sum * lamp_gain * mix(0.35, 1.0, ao));
	// By day the windows fill the rooms with a soft grey light, stronger towards the ceiling's hollow.
	return warm + albedo * vec3(0.92, 1.0, 1.08) * (0.34 * indoor * (1.0 - night) * mix(0.25, 1.0, ao));
}

// Their gleam on wet stones, glazed tiles, brass and polished floors. v: from the surface to the eye.
vec3 lantern_shine(vec3 p, vec3 n, vec3 v, float rough, vec3 f0) {
	vec3 a;
	vec3 b;
	vec2 l = vec2(lamp_layer(p, n, 0.0, a), lamp_layer(p, n, 1.0, b)) * lamp_powers(p);
	float hard = mix(140.0, 5.0, sqrt(clamp(rough, 0.0, 1.0)));
	float s = l.x * pow(max(dot(n, normalize(a + v)), 0.0), hard) + l.y * pow(max(dot(n, normalize(b + v)), 0.0), hard);
	return f0 * FLAME * (s * lamp_gain * (hard + 8.0) * 0.045);
}

struct Skin {
	vec3 color;
	vec3 bump;       // tangent space, xy
	float height;
	float rough;
	float metal;
};

bool is_metal(int pick) {
	return pick == IRON || pick == BRASS || pick == COPPER || pick == VERDIGRIS || pick == SOOT;
}

Skin read_skin(int layer, int pick, vec2 m, float tone) {
	vec4 info = INFO[layer];
	Skin s;
	vec2 uv = m / info.x;
	if (layer == 16 || layer == 17) {
		uv = m;
	}
	vec4 scan = texture(scans, vec3(uv, float(layer)));
	vec3 relief = texture(reliefs, vec3(uv, float(layer))).rgb;
	if (layer <= 1 || layer == 8 || layer == 9) {
		// A second reading breaks the repetition over a whole street.
		vec2 uv2 = uv * 0.73 + vec2(0.31, 0.57);
		float k = layer == 8 || layer == 9 || layer == 1 ? 0.0 : smoothstep(0.42, 0.58, texture(weather, m * 0.051).b);
		if (k > 0.0) {
			scan = mix(scan, texture(scans, vec3(uv2, float(layer))), k);
			relief = mix(relief, texture(reliefs, vec3(uv2, float(layer))).rgb, k);
		}
	}
	s.color = scan.rgb;
	s.height = scan.a;
	float lum = dot(scan.rgb, vec3(0.3, 0.55, 0.15)) / info.y;
	if (pick != RAW) {
		vec3 tint = TINTS[pick];
		vec3 flat_color = tint * clamp(mix(1.0, lum, layer == 0 ? 1.4 : 1.0), 0.25, 1.7);
		s.color = mix(scan.rgb * tint / max(0.05, dot(tint, vec3(0.3, 0.55, 0.15))), flat_color, info.z);
	}
	s.color *= mix(0.80, 1.18, fract(tone * 13.7));
	s.bump = vec3(relief.xy * 2.0 - 1.0, 0.0);
	s.rough = clamp(relief.b + info.w, 0.12, 1.0);
	s.metal = 0.0;
	if (layer == 10) {
		// Forged iron, polished brass, copper gone green in the hollows.
		s.metal = pick == IRON || pick == SOOT ? 0.55 : (pick == VERDIGRIS ? 0.12 : 0.9);
		s.color = TINTS[pick] * mix(0.75, 1.15, clamp(lum * 0.5, 0.0, 1.0));
		if (pick == COPPER) {
			float old = smoothstep(0.35, 0.8, lum * 0.45 + fract(tone * 5.3) * 0.25);
			s.color = mix(s.color, TINTS[VERDIGRIS] * 0.8, old * 0.55);
			s.metal *= 1.0 - old * 0.6;
		}
		s.rough = pick == IRON || pick == SOOT ? clamp(relief.b * 0.8, 0.42, 0.8) : (pick == VERDIGRIS ? 0.62 : clamp(relief.b * 0.55, 0.20, 0.5));
		s.bump *= 0.45;
	}
	return s;
}

vec3 lift(vec3 bump, vec3 t, vec3 b, vec3 n) {
	return normalize(t * bump.x + b * bump.y + n * sqrt(max(0.05, 1.0 - dot(bump.xy, bump.xy))));
}
