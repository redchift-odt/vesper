// Everything small that covers the ground: grass blades, seed heads, dead leaves and pebbles.
// In `field` mode the instances sit on a plain grid shared by all tiles; the vertex shader moves each tuft,
// reads the land map (drawn around the eye by land_bake.gdshader) and decides whether it grows there, how tall, how dry.
// Otherwise (roofs, reeds) the instance transform is used as it is, and its scale is the height.
//
// Mesh: VERTEX spine of the blade for a height of 1, CUSTOM0 (root x, root z, half width x, half width z) in
// metres, UV (random, height), UV2 (fade out start, end), COLOR (fade in start / 100, end / 100, side, blade random).
#include "res://friches/noise.gdshaderinc"
#include "res://friches/relief.gdshaderinc"
global uniform float wet;
global uniform float wind;
uniform sampler2D map_a : filter_linear, repeat_enable;      // grass, height / 1.5, dryness, dead leaves
uniform sampler2D map_b : filter_linear, repeat_enable;      // colour x 4, gravel
uniform sampler2D drifts : filter_linear, repeat_disable;       // the flowers of the meadows, as meadow.gd sows them
uniform sampler2D owners : filter_linear, repeat_disable;
uniform sampler2D regions2 : filter_linear, repeat_disable;
uniform vec2 land_center = vec2(0.0);                        // the maps repeat every `span` metres and are
uniform float span = 256.0;                                  // only true around this point
uniform int mode = 0;       // 0 blades, 1 seed heads, 2 dead leaves, 3 pebbles
uniform bool field = true;
uniform float spacing = 0.3;
uniform float wrap = 0.0;          // when set, the grid repeats every `wrap` metres and follows the camera
uniform float reach = 1.0;
uniform float stature = 0.55;
uniform float dryness = 0.3;
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float wind_strength = 1.0;
uniform vec3 pusher = vec3(0.0, -100.0, 0.0);
uniform vec3 beast = vec3(0.0, -100.0, 0.0);
uniform float beast_radius = 3.0;
uniform vec4 hollow = vec4(0.0, 0.0, 0.0, 0.0);     // x, z, radius: ground laid bare by a beast (plus/pistes.gd)

varying vec3 green;
varying vec3 blade_n;       // view space
varying vec3 across_n;
varying vec4 tex;           // atlas u, v, side, height along the blade
varying vec4 petal;         // colour of a blade that stands for a distant flower, and whether it does
varying vec4 look;          // random, dry share, gust, height of the grass

void vertex() {
	vec3 origin = MODEL_MATRIX[3].xyz;
	vec3 pivot = origin;
	if (wrap > 0.0) {
		origin.xz += round((CAMERA_POSITION_WORLD.xz - origin.xz) / wrap) * wrap;
	}
	vec2 seed = hash22(origin.xz * 7.31 + origin.y * 0.37 * float(!field));
	float a = seed.x * TAU + seed.y;
	mat2 turn = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
	vec2 tuft = origin.xz + (field ? (seed - 0.5) * spacing * 1.7 : vec2(0.0));
	vec2 root = tuft + turn * CUSTOM0.xy;       // every blade reads the land under its own foot
	float ground = origin.y;
	vec2 slope = vec2(0.0);
	float tall = stature;
	vec4 land = vec4(1.0, 0.0, 0.0, 1.0);
	vec4 hue = vec4(0.0);
	float r = hash12(tuft * 3.7 + 1.3);
	float r2 = hash12(tuft * 5.1 + 8.7);
	float keep = 1.0;
	if (field) {
		vec2 off = abs(root - land_center);
		vec2 uv = root / span;
		land = textureLod(map_a, uv, 0.0) * step(max(off.x, off.y), span * 0.5 - 1.0);
		tall = land.y * 1.5;
		if (mode == 3) {
			hue = textureLod(map_b, uv, 0.0);
		}
	} else {
		land.z = dryness * (0.5 + vnoise(tuft * 0.7 + ground));
		tall *= length(MODEL_MATRIX[1].xyz);
	}
	float density = land.x;
	if (mode == 0) {
		keep = step(UV.x * 0.92, density * 1.25) * step(0.04, density);
		tall *= (0.72 + 0.6 * r) * (0.55 + 0.45 * density);
	} else if (mode == 1) {
		keep = field ? step(r, smoothstep(0.3, 0.6, land.y * 1.5) * density * (0.3 + land.z * 0.7)) : 1.0;
		tall = tall * 1.25 + 0.16;
	} else if (mode == 2) {
		keep = field ? step(UV.x, land.w) : 1.0;
		tall = 1.0;
	} else {
		// Gravel gathers along edges: the foot of the walls, the rim of the soil, the sides of the trails.
		keep = field ? step(UV.x, hue.a) : 1.0;
		tall = 0.5 + 0.9 * r * r;
	}
	// A blade that the wood, the road or the distance takes away stops here: half of them do, and the rest is dear.
	float grow = 0.0;
	if (keep > 0.0) {
		if (field) {
			ground = land_height(root);
		}
		float dist = distance(CAMERA_POSITION_WORLD, vec3(root.x, ground, root.y)) * (0.84 + 0.32 * r2) / reach;
		grow = keep * (1.0 - smoothstep(UV2.x, UV2.y, dist));
		if (COLOR.g > 0.0) {
			grow *= smoothstep(COLOR.r * 100.0, COLOR.g * 100.0, dist);
		}
		if (hollow.z > 0.0 && field) {
			grow *= smoothstep(hollow.z * (0.62 + 0.25 * r), hollow.z, distance(root, hollow.xy));
		}
	}
	petal = vec4(0.0);
	if (grow < 0.02) {
		VERTEX = vec3(0.0);
		green = vec3(0.0);
		look = vec4(0.0);
		tex = vec4(0.0);
		blade_n = vec3(0.0, 0.0, 1.0);
		across_n = vec3(1.0, 0.0, 0.0);
	} else {
		float dist = distance(CAMERA_POSITION_WORLD, vec3(root.x, ground, root.y)) * (0.84 + 0.32 * r2) / reach;
		if (field) {
			if (mode > 1) {
				slope = vec2(land_height(root + vec2(1.0, 0.0)) - ground, land_height(root + vec2(0.0, 1.0)) - ground);
			}
			if (mode != 3) {
				hue = textureLod(map_b, root / span, 0.0);
			}
		}
		float t = UV.y;
		if (mode == 0 && field && dist > 12.0 && grow > 0.0) {
			// From a dozen metres on, a share of the blades wear the colour of the flowers sown there: sheets of
			// poppies or daisies are seen from one end of the meadow to the other.
			vec2 where = (root + half_size) / (2.0 * half_size);
			float share = smoothstep(0.03, 0.16, textureLod(drifts, where, 0.0).r * 2.0 - 1.0) * smoothstep(12.0, 34.0, dist) * 0.42;
			if (fract(UV.x * 29.3 + r * 7.0) < share * textureLod(regions2, where, 0.0).a) {
				petal = vec4(petals_of(textureLod(owners, where, 0.0).r * 2.0 - 1.0), 1.0);
			}
		}
		vec2 spine = turn * VERTEX.xz;
		vec2 side = turn * CUSTOM0.zw;
		vec3 at = vec3(root.x, ground, root.y);
		vec2 bend = vec2(0.0);
		float gust = 0.0;
		if (mode < 2) {
			// Gusts roll over the meadow as slow fronts; every blade trembles on its own on top.
			vec2 dir = vec2(0.86, 0.51);
			gust = vnoise(at.xz * 0.11 - dir * TIME * 0.95) * 0.7 + vnoise(at.xz * 0.37 - dir * TIME * 1.7) * 0.3;
			gust = smoothstep(0.3, 0.85, gust);
			float blow = wind_strength * mix(0.25, 2.4, wind);        // 0.35, a light breeze, leaves things as they were
			bend = dir * (0.05 + 0.42 * gust) * blow;
			float tremble = TIME * (2.6 + COLOR.a) + UV.x * 40.0 + at.x;
			bend += vec2(sin(tremble), cos(tremble * 0.83)) * (0.025 + 0.05 * gust) * blow;
			vec2 d = at.xz - pusher.xz;
			float len = length(d);
			bend += d / max(len, 0.01) * (1.0 - smoothstep(0.2, 1.05, len)) * step(abs(at.y - pusher.y), 2.2) * 1.3;
			d = at.xz - beast.xz;
			len = length(d);
			bend += d / max(len, 0.01) * (1.0 - smoothstep(beast_radius * 0.6, beast_radius, len)) * step(abs(at.y - beast.y), 4.0) * 1.6;
			spine *= 1.0 + 1.1 * (1.0 - smoothstep(0.1, 0.3, tall));       // a short lawn lies down instead of standing like nails
			spine += bend * t * t;
		}
		float share = land.z * 0.75 + 0.05;
		float dry = step(fract(UV.x * 13.7 + r * 3.1), share * (0.5 + r2));
		side *= mode == 0 ? (1.0 - 0.45 * dry) * (1.0 + 1.6 * petal.a * smoothstep(0.4, 0.7, t)) : 1.0;
		float up = VERTEX.y;
		if (mode < 2) {
			up *= 1.0 / sqrt(1.0 + dot(bend, bend) * t * t);
		}
		at.xz += spine * tall * grow + side * (mode < 2 ? smoothstep(0.0, 0.3, grow) : grow);
		at.y += up * tall * grow + dot(slope, spine) * (mode < 2 ? 0.0 : 1.0) - 0.012 * float(mode < 2);
		mat3 basis = mat3(MODEL_MATRIX);
		VERTEX = transpose(basis) * (at - pivot) / max(dot(basis[0], basis[0]), 1e-6);

		vec3 n = vec3(0.0);
		n.xz = turn * NORMAL.xz;
		n.y = NORMAL.y;
		if (mode < 2) {
			n = normalize(n * 0.7 + vec3(-slope.x, 1.0, -slope.y) * 0.75 + vec3(bend.x, 0.0, bend.y) * 0.5);
			if (n.y < 0.0) {
				n = -n;
			}
		} else {
			n = normalize(n + vec3(-slope.x, 0.0, -slope.y));
		}
		blade_n = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
		across_n = normalize((VIEW_MATRIX * vec4(side.x, 0.0, side.y, 0.0)).xyz + 1e-5);
		NORMAL = normalize(transpose(basis) * n);

		green = field ? hue.rgb * 0.25 : mix(vec3(0.078, 0.104, 0.047), vec3(0.175, 0.154, 0.088), land.z);
		look = vec4(UV.x, dry, gust, tall);
		float strip = floor(fract(UV.x * 7.9 + r2) * 12.0);
		strip = mix(strip, 12.0 + floor(fract(UV.x * 5.3 + r) * 4.0), dry);
		float s = COLOR.b;      // 0 left edge, 1 right edge
		if (mode == 0) {
			tex = vec4((strip + 0.12 + 0.76 * s) / 16.0, 1.0 - t * 0.98, s * 2.0 - 1.0, t);
		} else if (mode == 1) {
			float cell = 4.0 + floor(fract(UV.x * 6.1 + r) * 5.0);       // loose oats, and now and then a denser head
			cell = cell > 7.5 ? 2.0 * step(0.5, r2) : cell;
			tex = vec4((cell + 0.02 + 0.96 * s) / 8.0, 1.0 - t, s * 2.0 - 1.0, t);
		} else {
			float cell = floor(fract(UV.x * 9.7 + r * 5.0) * 16.0);
			tex = vec4((mod(cell, 4.0) + s) / 4.0, (floor(cell / 4.0) + 1.0 - t) / 4.0, 0.0, 1.0);
		}
	}
}

void fragment() {
	if (mode == 3) {
		vec3 c = mix(vec3(0.13, 0.122, 0.105), vec3(0.06, 0.057, 0.05), fract(look.x * 17.0));
		ALBEDO = mix(c, vec3(0.05, 0.06, 0.025), 0.35 * fract(look.x * 31.0));
		ROUGHNESS = 0.9;
		SPECULAR = 0.3;
		NORMAL = normalize(blade_n);
	} else {
		vec4 c = texture(atlas, tex.xy, mode == 1 ? -1.0 : 0.0);
#ifdef CUT
		{
			vec2 size = vec2(textureSize(atlas, 0));
			vec2 dx = dFdx(tex.xy * size);
			vec2 dy = dFdy(tex.xy * size);
			float mip = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
			ALPHA = clamp((c.a - 0.5 + clamp(mip * 0.05, 0.0, 0.2) * float(mode == 2)) / max(fwidth(c.a), mode == 1 ? 0.35 : 0.1) + 0.5, 0.0, 1.0);
			ALPHA_SCISSOR_THRESHOLD = 0.2;
		}
#endif
		vec3 col = c.rgb;
		if (mode == 0) {
			// The scan gives the veins and the blemishes, the land gives the hue.
			float lum = dot(col, vec3(0.3, 0.6, 0.1));
			vec3 live = green * (0.35 + lum / 0.085 * 0.65);
			vec3 straw = mix(col, mix(vec3(0.3, 0.26, 0.15), vec3(0.2, 0.19, 0.1), fract(look.x * 37.0)) * (0.4 + lum * 2.4), 0.6);
			col = mix(mix(live, col, 0.28), straw * 0.72, look.y);
			col *= 0.78 + 0.5 * fract(look.x * 23.0);
			// Roots sink into the shade and the colour of the ground, tips are paler.
			float depth = smoothstep(0.12, 0.5, look.w);
			col = mix(col * mix(vec3(0.85, 0.83, 0.78), vec3(0.5, 0.48, 0.42), depth), col * vec3(1.16, 1.12, 1.0), smoothstep(0.0, 0.85, tex.w));
			col *= 1.0 + look.z * 0.22 * tex.w;
			AO = mix(mix(0.75, 0.4, depth), 1.0, smoothstep(0.0, 0.7, tex.w));
			AO_LIGHT_AFFECT = 0.45;
			col = mix(col, petal.rgb * (0.75 + 0.5 * fract(look.x * 41.0)), petal.a * smoothstep(0.5, 0.66, tex.w));
			BACKLIGHT = col * vec3(1.0, 1.05, 0.65) * 0.8;
			ROUGHNESS = 0.68;
			SPECULAR = 0.18;
			NORMAL = normalize(normalize(blade_n) + normalize(across_n) * tex.z * 0.45);
			// Rain films the blades: a little darker, much shinier.
			col *= 1.0 - 0.18 * wet;
			ROUGHNESS = mix(ROUGHNESS, 0.34, wet * 0.8);
			SPECULAR = mix(SPECULAR, 0.42, wet);
		} else if (mode == 1) {
			col = mix(col * vec3(0.5, 0.55, 0.42), col * vec3(0.72, 0.7, 0.62), tex.w);
			BACKLIGHT = col * 0.7;
			ROUGHNESS = 0.8;
			SPECULAR = 0.2;
			NORMAL = normalize(blade_n);
		} else {
			col *= 0.55 + 0.5 * fract(look.x * 19.0);
			ROUGHNESS = 0.75;
			SPECULAR = 0.3;
			NORMAL = normalize(blade_n);
		}
		ALBEDO = col;
	}
}
