shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Window of a house nobody enters: old wavy glass, and behind it a real-looking room (books, pictures,
// a lamp on its chain, curtains, a pot on the sill). UV in metres, (0, 0) = middle of the sill.
#include "res://friches/sites/refuge/palette.gdshaderinc"
global uniform float night;
uniform float lit = 0.0;
uniform float age = 0.0;             // 1: nobody home for a century
uniform float wake = 0.0;            // 1: and yet, some nights, somebody lights the rooms
uniform vec4 kindled = vec4(0.0, 0.0, -1.0, 0.0);      // see village.gdshaderinc
uniform sampler2DArray scans : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
varying flat float seed;
varying vec3 ray;
varying flat float awake;

float hash(float x) {
	return fract(sin(x * 91.17) * 4375.85);
}

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	seed = hash(dot(floor(o * 4.0 + 0.5), vec3(0.137, 0.271, 0.191)) + floor(COLOR.b * 60.0) * 0.317);
	vec3 eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	vec3 d = VERTEX - eye;
	ray = vec3(dot(d, TANGENT), dot(d, BINORMAL), dot(d, NORMAL));
	vec2 here = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	awake = wake * lit * (kindled.z < 0.0 ? 1.0 : 1.0 - smoothstep(kindled.z - 1.5, kindled.z, distance(here, kindled.xy)));
}

void fragment() {
	vec2 uv = vec2(UV.x, -UV.y);
	vec3 d = normalize(ray);
	d.z = min(d.z, -0.02);
	// Old panes bend the view a little.
	vec2 wave = texture(weather, uv * 0.35 + seed).rb - 0.5;
	d.xy += wave * 0.05;
	vec3 p = vec3(uv, 0.0);
	float w = 1.35 + hash(seed + 3.0) * 0.5;
	vec3 lo = vec3(-w, -0.85, -2.1);
	vec3 hi = vec3(w, 1.75, 0.0);
	vec3 t3 = (mix(lo, hi, step(vec3(0.0), d)) - p) / d;
	float t = min(min(t3.x, t3.y), t3.z);
	vec3 q = p + d * t;
	int paper = int(hash(seed + 1.0) * 5.0);
	vec3 paint = paper == 0 ? TINTS[CREAM] : (paper == 1 ? TINTS[OCHRE] : (paper == 2 ? TINTS[CELADON] : (paper == 3 ? TINTS[ROSE] : TINTS[SAFFRON])));
	vec3 col = paint * 0.5;
	if (t == t3.y) {
		col = d.y < 0.0 ? texture(scans, vec3(q.xz / 1.9, 7.0)).rgb : texture(scans, vec3(q.zx / 0.9, 4.0)).rgb * 0.45;
		if (d.y > 0.0) {
			col *= 0.55 + 0.45 * step(0.25, fract(q.x * 1.8));
		}
	} else {
		vec2 s = t == t3.z ? q.xy : q.zy;
		if (s.y < 0.05) {
			col = texture(scans, vec3(s / 1.3, 6.0)).rgb * 0.8;                  // panelling
		} else if (t == t3.z && hash(seed + 5.0) > 0.4) {
			// Shelves of books and jars along the back wall.
			float row = fract((s.y - 0.05) / 0.42);
			float rank = floor((s.y - 0.05) / 0.42);
			vec3 books = texture(scans, vec3(0.5 + fract(s.x * 0.62 + rank * 0.37 + seed) * 0.5, (1.0 - row * 1.12) * 0.25, 17.0)).rgb;
			col = row < 0.86 ? books : texture(scans, vec3(s.yx / 0.9, 4.0)).rgb * 0.5;
			col *= 0.5 + 0.5 * smoothstep(0.0, 0.2, 0.86 - row);
		} else {
			vec2 f = abs(vec2(fract(s.x / 0.95 + seed) - 0.5, (s.y - 0.75) / 0.62)) - vec2(0.27, 0.40);
			float edge = max(f.x, f.y);
			if (edge < 0.0) {
				vec3 art = texture(scans, vec3(0.5 + (fract(s.x / 0.95 + seed) - 0.23) * 0.9, 0.38 - (s.y - 0.75) * 0.2, 17.0)).rgb;
				col = edge > -0.05 ? vec3(0.28, 0.17, 0.06) : art;
			}
		}
	}
	// A lamp hangs in the room and lights it; the far corners stay dim.
	vec3 lamp = vec3((hash(seed + 7.0) - 0.5) * 0.9, 0.95, -1.15);
	vec3 to = q - lamp;
	float bright = 1.0 / (0.35 + dot(to, to) * 0.75);
	vec3 room = col * bright;
	float near = length(cross(lamp - p, d));
	room += vec3(1.0, 0.82, 0.55) * ((1.0 - smoothstep(0.09, 0.13, near)) * 2.6 + 0.05 / (near * near + 0.05));
	room *= mix(0.55, 1.0, smoothstep(-0.85, 0.2, q.y));
	// Things standing on the sill.
	vec2 e = (p + d * (-0.16 / d.z)).xy;
	float kind = hash(seed + 9.0);
	float x0 = (hash(seed + 11.0) - 0.5) * 0.5;
	float pot = step(abs(e.x - x0), 0.075 + e.y * 0.12) * step(e.y, 0.15);
	float bush = texture(weather, e * 2.3 + seed).b + (0.17 - length((e - vec2(x0, 0.30)) * vec2(1.0, 0.9))) * 3.4;
	if (kind > 0.35) {
		room = mix(room, vec3(0.05, 0.08, 0.025) + room * 0.15, smoothstep(0.55, 0.62, bush) * step(0.12, e.y));
		room = mix(room, vec3(0.22, 0.075, 0.035), pot);
	}
	// Curtains, drawn aside by day and half closed on some windows at night.
	vec2 c = (p + d * (-0.09 / d.z)).xy;
	float open_ = mix(0.36, 0.20, hash(seed + 13.0)) + 0.05 * c.y;
	float side = abs(c.x);
	float cloth = smoothstep(open_, open_ + 0.015, side + 0.03 * sin(c.y * 5.0 + seed * 9.0));
	cloth = max(cloth, smoothstep(0.96, 0.98, c.y + 0.02 * sin(c.x * 40.0)));
	vec3 dye = hash(seed + 15.0) < 0.5 ? TINTS[FLAX] : (hash(seed + 15.0) < 0.75 ? TINTS[MADDER] : TINTS[PETROL]);
	float fold = 0.62 + 0.38 * sin(c.x * 75.0 + sin(c.y * 3.0) * 1.5);
	vec3 drape = dye * fold * (0.35 + 0.5 * bright);
	room = mix(room, drape, cloth);

	float dark = step(0.86, hash(seed + 17.0));            // a few rooms are asleep
	float power = mix(mix(0.42, 1.9, lit), 1.25, night) * mix(1.0, 0.12, dark * night);
	if (age > 0.5) {
		// No lamp any more: a room in the half-light, seen through a pane nobody wipes.
		vec3 empty = mix(col * (0.25 + 0.5 * smoothstep(-2.1, 0.0, q.z)), drape * 0.6, cloth * step(0.5, hash(seed + 21.0)));
		room = mix(empty, room, awake);
		power = mix(0.10 * (1.0 - night), mix(1.4, 1.05, night) * mix(1.0, 0.25, dark), awake);
	}
	float fres = pow(1.0 - clamp(dot(normalize(NORMAL), VIEW), 0.0, 1.0), 3.0);
	EMISSION = room * vec3(1.0, 0.80, 0.55) * power * (1.0 - fres * 0.8);
	float dust = texture(weather, uv * 0.9 + seed).r;
	ALBEDO = vec3(0.02) + vec3(0.035) * smoothstep(0.5, 0.9, dust);
	ROUGHNESS = mix(0.03, 0.22, smoothstep(0.45, 0.9, dust));
	if (age > 0.5) {
		float film = smoothstep(0.15, 0.75, dust * 0.7 + texture(weather, uv * 0.31 + seed).b * 0.5);
		ALBEDO = mix(ALBEDO, vec3(0.085, 0.095, 0.07), film * 0.75);
		ROUGHNESS = mix(0.10, 0.75, film);
		EMISSION *= 1.0 - film * mix(0.7, 0.35, awake);
	}
	SPECULAR = 0.75;
	NORMAL = normalize(NORMAL + TANGENT * wave.x * 0.07 + BINORMAL * wave.y * 0.07);
}
