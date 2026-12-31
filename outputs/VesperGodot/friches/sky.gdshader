shader_type sky;
// Sky of Les Friches at any hour. The clouds come from a photographed CC0 HDRI (upper half only,
// sun removed, stored as c/(1+c)); the shader turns it so that its bright side follows the sun,
// then paints dawn, dusk, night, stars and moon, the overcast lid and the haze of the horizon.
uniform sampler2D panorama : source_color, filter_linear, repeat_enable;
uniform float sun_u = 0.5994;          // where the sun was in the picture
uniform sampler2D summer : source_color, filter_linear, repeat_enable;     // tall white cumulus of a fine day
uniform float summer_u = 0.5950;
uniform float veiled = 0.0;            // 0: summer clouds, 1: high veils (panorama)
uniform float stretch = 0.9;           // elevation remap so that the picture's sun meets ours
uniform float energy = 1.35;
uniform vec3 haze : source_color = vec3(0.66, 0.77, 0.86);
uniform vec3 haze_sun : source_color = vec3(1.0, 0.94, 0.82);
uniform vec3 ground : source_color = vec3(0.42, 0.45, 0.36);
uniform float haze_height = 0.17;
uniform vec3 to_sun = vec3(-0.73, 0.56, 0.39);
uniform vec3 to_moon = vec3(0.5, 0.6, -0.5);
uniform vec3 sun_tint : source_color = vec3(1.0, 0.94, 0.85);
uniform float day = 1.0;
uniform float golden = 0.0;
uniform float night = 0.0;
uniform float cover = 0.0;
uniform float flash = 0.0;

float h13(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

float n3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(mix(h13(i), h13(i + vec3(1, 0, 0)), f.x), mix(h13(i + vec3(0, 1, 0)), h13(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(h13(i + vec3(0, 0, 1)), h13(i + vec3(1, 0, 1)), f.x), mix(h13(i + vec3(0, 1, 1)), h13(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}

float f3(vec3 p) {
	return n3(p) * 0.5 + n3(p * 2.1 + 7.0) * 0.27 + n3(p * 4.3 + 13.0) * 0.15 + n3(p * 8.7 + 29.0) * 0.08;
}

vec3 stars(vec3 d) {
	vec3 sum = vec3(0.0);
	for (int k = 0; k < 2; k++) {
		vec3 p = d * (k == 0 ? 90.0 : 190.0);
		vec3 c = floor(p);
		float r = h13(c + float(k) * 71.0);
		if (r > (k == 0 ? 0.9965 : 0.991)) {
			vec3 at = c + 0.5 + (vec3(h13(c + 3.0), h13(c + 5.0), h13(c + 9.0)) - 0.5) * 0.6;
			float s = 1.0 - smoothstep(0.0, k == 0 ? 0.24 : 0.34, length(p - at));
			float size = fract(r * 991.0);
			vec3 tint = mix(vec3(1.0, 0.82, 0.62), vec3(0.66, 0.80, 1.0), fract(r * 377.0));
			sum += s * tint * (k == 0 ? 0.4 + 1.6 * size * size : 0.10 + 0.25 * size);
		}
	}
	return sum;
}

void sky() {
	vec3 d = normalize(EYEDIR);
	vec3 sd = normalize(to_sun);
	float sun = max(dot(d, sd), 0.0);
	// Clamped: pow() of a value a hair below zero gives invalid pixels opposite the sun.
	float side = clamp(0.5 + 0.5 * dot(normalize(d.xz + 0.0001), normalize(sd.xz + 0.0001)), 0.0, 1.0);
	float el = max(asin(clamp(d.y, -1.0, 1.0)), 0.0) / (PI * 0.5);
	float turn = (atan(d.x, -d.z) - atan(sd.x, -sd.z)) / TAU;
	vec2 uv = vec2(sun_u + turn, clamp(1.0 - pow(el, stretch), 0.001, 0.999));
	float lod = AT_CUBEMAP_PASS ? 2.0 : 0.0;
	vec3 stored = vec3(0.0);
	if (veiled > 0.0) {
		stored = min(textureLod(panorama, uv, lod).rgb, vec3(0.80));
	}
	if (veiled < 1.0) {
		// The exponent lifts the clouds of the horizon: they tower over the hills.
		vec2 at = vec2(summer_u + turn, clamp(1.0 - pow(el, 1.22), 0.001, 0.999));
		stored = mix(min(textureLod(summer, at, lod).rgb, vec3(0.80)), stored, veiled);
	}
	vec3 photo = stored / (1.0 - stored);
	float lum = dot(photo, vec3(0.2126, 0.7152, 0.0722));
	// How cloudy the picture is here: clouds are grey, the open sky is blue.
	float cloud = clamp(1.0 - (photo.b - photo.r) / max(photo.b, 0.001) * 2.1, 0.0, 1.0);

	// --- day
	vec3 veil = mix(haze, haze_sun, pow(side, 4.0)) * mix(0.80, 1.0, pow(side, 3.0));
	vec3 col = photo * energy + veil * 0.05;
	col *= mix(vec3(0.76, 0.93, 1.10), vec3(1.0), cloud);      // a deeper blue between the clouds

	// --- dawn and dusk: the air reddens towards the sun, the clouds catch fire from below
	vec3 low = mix(vec3(0.46, 0.40, 0.52), vec3(1.35, 0.62, 0.26), pow(side, 2.2));
	vec3 high = mix(vec3(0.20, 0.27, 0.46), vec3(0.50, 0.40, 0.46), pow(side, 3.0));
	vec3 dusk = mix(low, high, smoothstep(0.0, 0.55, d.y));
	vec3 lit = mix(vec3(0.42, 0.34, 0.42), vec3(1.55, 0.72, 0.38), pow(side, 1.6)) * (0.55 + lum * 0.55);
	dusk = mix(dusk, lit, cloud * 0.72 * smoothstep(0.02, 0.2, d.y));
	col = mix(col, dusk * mix(0.45, 1.0, day), max(golden * 0.85, 1.0 - day) * (1.0 - night * 0.2));
	veil = mix(veil, low * mix(0.6, 1.0, day), max(golden, 1.0 - day));

	// --- the overcast lid: soft grey rolls lit from above
	if (cover > 0.001) {
		vec2 flat_p = d.xz / max(d.y + 0.16, 0.05);
		float roll = f3(vec3(flat_p * 1.15, 3.0 + sd.x * 6.0));
		float fine = f3(vec3(flat_p * 3.4, 9.0));
		vec3 lid = mix(vec3(0.27, 0.31, 0.35), vec3(0.88, 0.90, 0.89), smoothstep(0.28, 0.72, roll * 0.75 + fine * 0.3));
		lid *= mix(0.35, 1.0, day);
		lid = mix(lid, lid * vec3(1.3, 0.95, 0.8), golden);
		col = mix(col, lid, smoothstep(0.0, 1.0, cover * 1.25));
		veil = mix(veil, vec3(0.56, 0.59, 0.60) * mix(0.35, 1.0, day), cover * 0.85);
	}

	// --- night
	if (night > 0.001) {
		vec3 md = normalize(to_moon);
		float moon = max(dot(d, md), 0.0);
		vec3 dark = mix(vec3(0.020, 0.030, 0.058), vec3(0.006, 0.010, 0.026), smoothstep(0.0, 0.7, d.y));
		// The river of stars, tilted across the sky.
		vec3 pole = normalize(vec3(0.42, 0.55, -0.72));
		float band = exp(-pow(dot(d, pole) * 3.4, 2.0));
		float dust = f3(d * 5.0 + 11.0);
		vec3 river = vec3(0.030, 0.034, 0.050) * band * smoothstep(0.30, 0.75, dust) * (0.7 + 0.9 * f3(d * 13.0));
		float clear = (1.0 - cover) * (1.0 - cloud * 0.80);
		vec3 deep = dark + (river + (AT_CUBEMAP_PASS ? vec3(0.0) : stars(d) * 0.55)) * clear * smoothstep(0.0, 0.18, d.y);
		// Clouds silvered by the moon.
		vec3 silver = vec3(0.030, 0.038, 0.056) * (0.4 + lum * 0.9) + vec3(0.10, 0.12, 0.15) * pow(moon, 6.0);
		deep = mix(deep, silver, cloud * 0.75 * (1.0 - cover));
		deep = mix(deep, vec3(0.016, 0.020, 0.028), cover * 0.9);
		float open = 1.0 - cover;
		deep += vec3(0.60, 0.72, 0.95) * (pow(moon, 300.0) * 0.16 + pow(moon, 24.0) * 0.035) * open;
		if (!AT_CUBEMAP_PASS) {
			float disc = smoothstep(0.99972, 0.99980, moon);
			vec3 x = normalize(cross(md, vec3(0.0, 1.0, 0.0)));
			vec2 face = vec2(dot(d, x), dot(d, cross(x, md))) * 46.0;
			float seas = 0.72 + 0.5 * f3(vec3(face * 1.7, 2.0));
			deep = mix(deep, vec3(1.05, 1.02, 0.92) * seas, disc * open);
		}
		col = mix(col, deep, night);
		veil = mix(veil, mix(vec3(0.026, 0.036, 0.060), vec3(0.05, 0.06, 0.085), pow(moon, 3.0) * open), night);
	}

	// --- haze of the horizon, ground, sun
	float h = exp(-max(d.y, 0.0) / haze_height * mix(2.2, 3.4, max(night, golden * 0.6)));
	col = mix(col, veil, h * 0.92);
	if (d.y < 0.0) {
		col = mix(veil, ground * mix(0.12, 1.0, day) * mix(1.0, 0.06, night), smoothstep(0.0, 0.35, -d.y));
	}
	float up = smoothstep(-0.03, 0.02, d.y) * (1.0 - night) * (1.0 - smoothstep(0.25, 0.8, cover));
	if (up > 0.0) {
		// The picture is brightest around its sun: bring it back under the shoulder so that
		// clouds stay drawn there, then lay a tight halo.
		float peak = max(max(col.r, col.g), col.b);
		col *= 1.0 / (1.0 + max(peak - 0.80, 0.0) * 0.72);
		float dim = mix(0.45, 1.0, day);
		col += sun_tint * up * dim * (pow(sun, 900.0) * 1.6 + pow(sun, 120.0) * 0.32 + pow(sun, 14.0) * mix(0.10, 0.22, golden));
		if (!AT_CUBEMAP_PASS) {
			col += sun_tint * up * smoothstep(0.99990, 0.99996, sun) * mix(14.0, 60.0, day);
		}
	}
	col += vec3(0.55, 0.62, 0.80) * flash * (0.4 + 0.6 * cloud);
	COLOR = col;
}
