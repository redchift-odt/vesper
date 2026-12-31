shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// The floor of the great map: scanned layers (asphalt, broken plates, pavers, cobbles, meadow, trodden
// earth, dead leaves, mud, moss, rock) blended through their heights, so soil fills the cracks first and
// stones stay proud of the moss. Every natural layer is read at two rotated scales to hide the tiling.
// The mesh is a set of rings around `eye` (terrain.gd): UV.x is the size of their quads. Each ring slides
// onto the coarser grid of the next one before it ends, so no crack shows and nothing pops.
// LITE (defined by world.gd for the fast setting): each layer is read once, no single leaves.
#include "res://friches/land.gdshaderinc"
#include "res://friches/air.gdshaderinc"
global uniform float wet;
global uniform float rain;
uniform vec2 eye = vec2(0.0);
uniform float sky_gain = 1.2;        // ambient_light_energy: the engine multiplies the mirrored sky by it (light.gd)
#ifdef LITE
uniform sampler2DArray skin : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2DArray skin_n : filter_linear_mipmap, repeat_enable;
#else
uniform sampler2DArray skin : source_color, filter_linear_mipmap_anisotropic, repeat_enable;     // colour, height
uniform sampler2DArray skin_n : filter_linear_mipmap_anisotropic, repeat_enable;                 // normal xy, roughness
#endif

const float ASPHALT = 0.0;
const float PLATES = 1.0;
const float PAVERS = 2.0;
const float COBBLE = 3.0;
const float MEADOW = 4.0;
const float PATH = 5.0;
const float LEAVES = 6.0;
const float MUD = 7.0;
const float MOSS = 8.0;
const float ROCK = 9.0;
const float SAND = 10.0;
const float CLIFF = 11.0;
const float GOLD = 12.0;

varying vec3 wp;

struct Skin {
	vec3 color;
	float h;
	vec2 n;       // world x and z slope
	float rough;
};

void vertex() {
	vec3 base = MODEL_MATRIX[3].xyz;
	wp = VERTEX + base;
	float quad = UV.x;
	vec2 away = abs(wp.xz - eye) / quad;
	float melt = smoothstep(88.0, 117.0, max(away.x, away.y));
	vec2 g = round(wp.xz / quad);
	wp.xz -= (g - 2.0 * floor(g * 0.5)) * quad * melt;
	wp.y = land_height(wp.xz);
	VERTEX = wp - base;
	NORMAL = land_normal(wp.xz, max(log2(quad) - 0.5, 0.0));
}

Skin grab(float layer, vec2 p, float size, float turn) {
	vec2 uv = skin_uv(p, size, turn);
	mat2 m = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn)));
	vec4 a = texture(skin, vec3(uv, layer));
	vec3 b = texture(skin_n, vec3(uv, layer)).rgb;
	Skin k;
	k.color = a.rgb;
	k.h = a.a;
	vec2 n = (b.rg * 2.0 - 1.0) * vec2(1.0, -1.0);
	k.n = n * m;
	k.rough = b.b;
	return k;
}

Skin blend(Skin a, Skin b, float w) {
	float t = clamp(w + (b.h - a.h) * 0.9 * w * (1.0 - w) * 4.0, 0.0, 1.0);
	t = smoothstep(0.32, 0.68, t);
	a.color = mix(a.color, b.color, t);
	a.h = mix(a.h, b.h, t);
	a.n = mix(a.n, b.n, t);
	a.rough = mix(a.rough, b.rough, t);
	return a;
}

// Soil, moss or leaves settling on stone: the hollows of the stone go first.
Skin settle(Skin stone, Skin soil, float w) {
	float t = smoothstep(0.42, 0.62, w + (0.5 - stone.h) * 0.85 * (1.0 - w * w) * smoothstep(0.02, 0.2, w) + (soil.h - 0.5) * 0.2);
	stone.color = mix(stone.color, soil.color, t);
	stone.h = mix(stone.h, soil.h, t);
	stone.n = mix(stone.n, soil.n, t);
	stone.rough = mix(stone.rough, soil.rough, t);
	return stone;
}

Skin spread(float layer, vec2 p, float size, float mixer) {
#ifdef LITE
	return grab(layer, p, size, 0.4);
#else
	return blend(grab(layer, p, size, 0.4), grab(layer, p + 17.0, size * 1.37, 2.3), mixer);
#endif
}

// Where a point of the ground is read from: straight down, or from the side where a map laid flat would smear.
struct Place {
	vec2 top;
	vec2 side;
	float wall;       // 0 flat ground, 1 wall
};

Skin natural(float layer, Place o, float size, float mixer) {
#ifdef LITE
	return grab(layer, o.wall > 0.5 ? o.side : o.top, size, 0.4);
#endif
	if (o.wall <= 0.0) {
		return spread(layer, o.top, size, mixer);
	}
	if (o.wall >= 1.0) {
		return spread(layer, o.side, size, mixer);
	}
	return blend(spread(layer, o.top, size, mixer), spread(layer, o.side, size, mixer), o.wall);
}

// Rings of the drops falling in a puddle: two layers of cells, each with its own beat.
vec2 drops(vec2 p) {
	vec2 slope = vec2(0.0);
	for (int k = 0; k < 2; k++) {
		vec2 q = p * (k == 0 ? 3.1 : 4.7) + float(k) * 17.3;
		vec2 i = floor(q);
		vec2 r = hash22(i);
		vec2 d = fract(q) - 0.25 - 0.5 * r;
		float age = fract(TIME * 1.3 + r.x * 7.0);
		float len = length(d);
		slope += d / max(len, 0.01) * sin((len - age * 0.5) * 60.0) * (1.0 - smoothstep(0.0, 0.08, abs(len - age * 0.5))) * (1.0 - age);
	}
	return slope;
}

void fragment() {
	vec2 p = wp.xz;
	Land l = land_at(p, wp.y);
	float far = length(CAMERA_POSITION_WORLD - wp);
	vec2 dx = dFdx(p);
	vec2 dy = dFdy(p);
	vec3 wn = land_normal(p, 0.5 * log2(max(min(dot(dx, dx), dot(dy, dy)) * 4.0, 1.0)));
	float mixer = mixer_at(p);
	vec3 a = abs(wn);
	// Where the map of the slopes, a metre wide, is wrong about a wall, the wall itself tells.
	vec3 face = abs(normalize(cross(dFdx(wp), dFdy(wp)) + 1e-9));
	bool along = a.x > a.z;
	if (along ? face.x * 1.7 < face.z : face.z * 1.7 < face.x) {
		along = !along;
	}
	Place o = Place(p, along ? wp.zy : wp.xy, 0.0);
	// The two readings meet along a ragged line, between 35 and 50 degrees.
	o.wall = smoothstep(0.82, 0.66, a.y + (vnoise(p * 0.9 + wp.y * 0.7) - 0.5) * 0.12);
	o.wall = max(o.wall, smoothstep(0.62, 0.46, face.y));
	float macro = fbm2(p * 0.07 + 40.0);
	float patches = fbm2(p * 0.23 + 60.0);

	// Living ground: litter-strewn meadow, moss in the damp shade, dead leaves, earth where feet pass.
	Skin s = natural(MEADOW, o, 2.6, mixer);
	vec3 green = land_green(l, p);
	float rust = l.second.g * l.country;
	s.color = mix(s.color, green * dot(s.color, vec3(0.2126, 0.7152, 0.0722)) / 0.08, 0.7);       // same hue as the blades above
	Skin moss = natural(MOSS, o, 2.1, mixer);
	moss.color = mix(moss.color, green * dot(moss.color, vec3(0.2126, 0.7152, 0.0722)) / 0.075, 0.4);
	s = blend(s, moss, smoothstep(0.56, 0.76, patches + (l.near_wall - 0.4) * 0.3 + l.wild * 0.12 + (l.first.g * 0.16 - l.second.r * 0.06 - rust * 0.2) * l.country + l.turf.x * 0.3 + l.turf.y * 0.16 + l.turf.z * 0.24 + l.turf.w * 0.14) * mix(0.8, 0.95, l.turf.x));
	if (rust * (1.0 - l.turf.w) > 0.05) {
		// Slag and red dust of the ironworks.
		Skin slag = natural(PATH, o, 1.7, mixer);
		slag.color *= mix(vec3(0.95, 0.62, 0.42), vec3(0.5, 0.42, 0.38), smoothstep(0.4, 0.62, macro));
		s = blend(s, slag, rust * (1.0 - l.turf.w) * smoothstep(0.42, 0.62, patches + 0.06) * 0.85);
	}
	float under = l.first.g * l.country * (1.0 - l.turf.x);
	if (under > 0.05) {
		// The floor of the wood swells over old roots and buried trunks; the moss is deep on the humps, thin in the dips.
		vec2 e = vec2(0.16, 0.0);
		float hump = vnoise(p * 0.75) * 0.6 + vnoise(p * 1.9 + 11.0) * 0.4;
		vec2 slope = vec2(vnoise((p + e) * 0.75) * 0.6 + vnoise((p + e) * 1.9 + 11.0) * 0.4, vnoise((p + e.yx) * 0.75) * 0.6 + vnoise((p + e.yx) * 1.9 + 11.0) * 0.4) - hump;
		float close = under * (1.0 - smoothstep(18.0, 60.0, far));
		s.n -= slope / e.x * 0.55 * close;
		s.color *= mix(1.0, mix(0.52, 1.28, smoothstep(0.28, 0.72, hump)), under * 0.9);
		s.color = mix(s.color, s.color * vec3(1.35, 1.12, 0.55), under * smoothstep(0.62, 0.8, hump) * 0.5);
		// Black humus shows in the dips.
		s = blend(s, natural(MUD, o, 1.8, mixer), under * (1.0 - smoothstep(0.24, 0.36, hump)) * 0.75);
#ifndef LITE
		// Leaves of the last autumns, one by one: copper, ochre, bone.
		for (int k = 0; k < 2; k++) {
			vec2 q = p * (k == 0 ? 6.5 : 9.7) + float(k) * 13.7;
			vec2 i = floor(q);
			vec2 r = hash22(i + 0.5);
			float a = r.y * 6.283;
			vec2 d = mat2(vec2(cos(a), -sin(a)), vec2(sin(a), cos(a))) * (fract(q) - 0.5 - (r - 0.5) * 0.35);
			float shape = abs(d.y) - 0.17 * (1.0 - smoothstep(0.0, 0.36, abs(d.x)));
			float leaf = (1.0 - smoothstep(-0.02, 0.02, shape)) * step(0.60 - 0.34 * patches, r.x) * (1.0 - smoothstep(10.0, 26.0, far)) * under;
			vec3 dead = mix(vec3(0.150, 0.062, 0.020), mix(vec3(0.200, 0.130, 0.040), vec3(0.150, 0.115, 0.075), step(0.75, r.y)), step(0.4, fract(r.y * 7.3)));
			s.color = mix(s.color, dead * (0.75 + 0.5 * smoothstep(-0.2, 0.2, d.y)) * (1.0 - 0.35 * (1.0 - smoothstep(0.0, 0.02, abs(d.y)))), leaf * 0.92);
			s.h = mix(s.h, 0.85, leaf);
			s.rough = mix(s.rough, 0.55, leaf);
		}
#endif
	}
	if (l.litter > 0.02) {
		Skin fallen = natural(LEAVES, o, 1.9, mixer);
		fallen.color *= mix(vec3(1.0), vec3(0.60, 0.56, 0.50), l.first.g);      // last year's leaves, brown and wet
		if (rust > 0.05) {
			fallen = blend(fallen, natural(GOLD, o, 1.7, mixer), rust);
		}
		s = blend(s, fallen, clamp(l.litter * 1.25, 0.0, 1.0));
	}
	if (l.path > 0.01) {
		Skin earth = natural(PATH, o, 2.3, mixer);
		earth.color *= 0.82 + 0.3 * macro;
		float claim = dot(l.turf, vec4(1.0));
		if (claim > 0.01) {
			// Claw marks: a handful of furrows side by side, thrown one way then another.
			float way = floor(vnoise(p * 0.16 + 11.0) * 6.0) * 1.9;
			vec2 along = vec2(cos(way), sin(way));
			float across = dot(p, vec2(-along.y, along.x)) + 0.25 * vnoise(p * 0.8);
			float furrow = smoothstep(0.45, 0.95, cos(across * 27.0)) * smoothstep(0.56, 0.68, vnoise(vec2(across * 0.85, dot(p, along) * 0.42)));
			earth.color *= (1.0 - 0.5 * furrow * claim) * mix(1.0, 0.72, claim);
			earth.h -= 0.35 * furrow * claim;
			earth.n += vec2(-along.y, along.x) * sin(across * 27.0) * furrow * claim * 0.7;
		}
		s = blend(s, earth, clamp(l.path * 1.15, 0.0, 1.0));
	}
	if (l.sand > 0.01) {
		Skin sand = natural(SAND, o, 3.1, mixer);
		sand.color *= vec3(0.315, 0.325, 0.42);
		sand.color *= 0.78 + 0.44 * macro;
		sand.color *= mix(vec3(1.0), vec3(0.9, 0.93, 0.98), smoothstep(0.45, 0.6, patches));
		// The wind combs the dunes: ripples a hand apart, wandering, finer on the crests.
		vec2 wind_way = vec2(0.86, 0.51);
		float phase = dot(p, wind_way) * 30.0 + fbm2(p * 0.55) * 44.0 + fbm2(p * 2.1 + 9.0) * 9.0;
		float comb = sin(phase) * (1.0 - smoothstep(6.0, 26.0, far)) * smoothstep(0.32, 0.55, patches + 0.12);
		float swell = sin(dot(p, wind_way) * 2.6 + fbm2(p * 0.17) * 14.0) * (1.0 - smoothstep(30.0, 120.0, far));
		// The tide: soaked sand along the water, a line of weed and shells where it turned back.
		float above = wp.y - water_level + (patches - 0.5) * 0.35;
		float tide = 1.0 - smoothstep(0.12, 0.62, above);
		sand.n += wind_way * (comb * 0.24 + swell * 0.14) * (1.0 - tide);
		sand.color *= 1.0 + comb * 0.08 * (1.0 - tide) + swell * 0.05;
		// Damp hollows behind the shore, where the ripples stay after the ebb.
		float soak = (1.0 - smoothstep(0.6, 2.6, above + (macro - 0.5) * 3.2)) * (1.0 - tide);
		sand.color *= mix(vec3(1.0), vec3(0.62, 0.60, 0.60), soak);
		sand.rough = mix(sand.rough, 0.42, soak * 0.8);
		sand.n += wind_way * comb * 0.22 * soak;
		sand.color *= mix(1.0, 0.42, tide);
		sand.rough = mix(sand.rough, 0.22, tide * 0.9);
		sand.n *= 1.0 - tide * 0.75;
		float weed = (1.0 - smoothstep(0.03, 0.1 + 0.06 * patches, abs(above - 0.74 + 0.12 * sin(p.x * 0.21 + p.y * 0.17)))) + 0.55 * (1.0 - smoothstep(0.02, 0.07, abs(above - 1.02)));
		weed *= smoothstep(0.42, 0.62, vnoise(p * 2.7) * 0.6 + vnoise(p * 11.0) * 0.4 + 0.08);
		sand.color = mix(sand.color, mix(vec3(0.030, 0.027, 0.014), vec3(0.055, 0.032, 0.018), vnoise(p * 6.0)), clamp(weed, 0.0, 1.0) * 0.85);
		// Older tides went further: lines of dry weed that wander over the strand (meadow.gd, strand).
		float tongue = textureLod(drifts, land_uv(p), 0.0).r * 2.0 - 1.0;
		float old = min(abs(tongue - 0.02), abs(tongue + 0.24));
		float drift_line = (1.0 - smoothstep(0.012, 0.05, old + (patches - 0.5) * 0.05)) * (1.0 - smoothstep(3.0, 4.6, above));
		drift_line *= smoothstep(0.40, 0.62, vnoise(p * 2.1 + 5.0) * 0.55 + vnoise(p * 8.0) * 0.45);
		sand.color = mix(sand.color, mix(vec3(0.040, 0.031, 0.016), vec3(0.085, 0.052, 0.028), vnoise(p * 7.0)), drift_line * 0.75);
		float shell = step(0.988, hash12(floor(p * 21.0))) * (1.0 - smoothstep(0.0, 0.35, abs(above - 0.85))) * (1.0 - smoothstep(8.0, 20.0, far));
		sand.color = mix(sand.color, vec3(0.44, 0.40, 0.35), shell * 0.8);
		s = blend(s, sand, l.sand);
	}
	if (l.turf.x > 0.01) {
		// Petals fallen from the edge of the wood.
		vec2 q = floor(p * 17.0);
		vec2 r = hash22(q);
		float petal = step(0.965 - 0.03 * macro, r.x) * (1.0 - smoothstep(0.22, 0.34, length((fract(p * 17.0) - 0.5) * vec2(1.0, 1.0 + r.y)))) * (1.0 - smoothstep(9.0, 22.0, far));
		s.color = mix(s.color, mix(vec3(0.46, 0.44, 0.41), vec3(0.42, 0.30, 0.33), r.y), petal * l.turf.x);
	}
	if (l.turf.x * l.paint > 0.01) {
		s.color = mix(s.color, vec3(0.42, 0.42, 0.38), l.turf.x * l.paint * smoothstep(0.35, 0.7, s.h * 0.5 + vnoise(p * 6.0) * 0.6) * 0.6);
	}
	if (l.slab > 0.01) {
		// Flat stones flush with the ground, moss in every dip; at the ironworks, plates of old concrete.
		Skin flag = natural(ROCK, o, 3.4, mixer);
		flag.color *= vec3(0.62, 0.69, 0.74) * (0.8 + 0.4 * macro);
		if (l.turf.w > 0.05) {
			Skin floor_plate = grab(PLATES, p, 3.6, 0.3);
			floor_plate.color *= mix(vec3(0.85, 0.80, 0.74), vec3(0.95, 0.50, 0.26), smoothstep(0.4, 0.65, patches + 0.3 * (vnoise(p * 2.7) - 0.5)));
			flag = blend(flag, floor_plate, clamp(l.turf.w * 1.2, 0.0, 1.0));
		}
		Skin cushion = moss;
		cushion.color *= mix(vec3(1.0), vec3(0.9, 1.1, 0.8), l.turf.z);
		flag = settle(flag, cushion, 0.16 + 0.55 * smoothstep(0.42, 0.62, patches) + 0.5 * (1.0 - l.slab));
		s = blend(s, flag, l.slab);
	}
	Skin soil = s;

	// Stone left by the city.
	if (l.street > 0.01) {
		Skin road = grab(ASPHALT, p, 2.6, 0.0);
		Skin again = grab(ASPHALT, p.yx + 31.0, 3.5, 0.0);
		road = blend(road, again, mixer);
		// Broken plates where the roots have lifted the road.
		Skin plates = grab(PLATES, p, 3.1, 0.7);
		plates.color *= vec3(0.66, 0.69, 0.71);
		road = blend(road, plates, plates_share(p, l));
		road.color *= 0.72 + 0.62 * macro;
		// Worn paint: dashes along the middle, a line along the kerb.
		float dash = l.paint * smoothstep(0.42, 0.75, vnoise(p * 1.7) * 0.6 + road.h * 0.6) * smoothstep(0.35, 0.6, macro + 0.1);
		road.color = mix(road.color, vec3(0.3, 0.285, 0.24), dash * 0.6);
		road = settle(road, soil, max(max(l.taken, smoothstep(0.02, 0.3, l.grass) * 0.8), 0.1 + 0.2 * patches));     // soil under every tuft, moss in the cracks
		s = blend(s, road, l.street);
	}
	if (l.walk > 0.01) {
		Skin slab = grab(PAVERS, vec2(l.centre - 5.0, l.along), 2.4, 0.0);
		slab.color *= 0.75 + 0.5 * macro;
		slab = settle(slab, soil, l.taken * 0.95);
		float kerb = 1.0 - smoothstep(0.22, 0.26, l.centre - 5.0);
		slab.color = mix(slab.color, vec3(0.14, 0.132, 0.115) * (0.7 + 0.5 * vnoise(p * 9.0)), kerb * (1.0 - l.taken * 0.8));
		s = blend(s, slab, l.walk);
	}
	if (l.square > 0.01) {
		Skin stone = grab(COBBLE, p, 2.7, 0.0);
		stone.color *= 0.78 + 0.45 * macro;
		stone = settle(stone, soil, l.taken * 0.9);
		s = blend(s, stone, l.square);
	}

	// Slopes show the rock, the shore turns to mud.
	float steep = 1.0 - clamp(wn.y, 0.0, 1.0);
	float rocky = smoothstep(0.24, 0.42, steep + (patches - 0.5) * 0.3 + l.stony * 0.1 - l.hollow * 0.08) * (1.0 - l.street) * (1.0 - l.sand);
	if (rocky > 0.01) {
		vec2 side = o.side;
		float fold = (vnoise(p * 0.0063 + 3.0) - 0.5) * 105.0 + (vnoise(p * 0.021 + 9.0) - 0.5) * 30.0 + (vnoise(p * 0.085) - 0.5) * 5.0;
		float lift = wp.y + dot(p, vec2(0.17, -0.11)) + fold;
		Skin rock = o.wall >= 1.0 ? grab(ROCK, side, 3.4, 0.0) : (o.wall <= 0.0 ? grab(ROCK, p, 3.4, 0.0) : blend(grab(ROCK, p, 3.4, 0.0), grab(ROCK, side, 3.4, 0.0), o.wall));
		if (l.country > 0.0) {
			// Cliffs: a second, wider reading, beds that follow the height, moss on the ledges.
			// The beds dip, bend over hundreds of metres and vanish where the stone is massive: never contour lines.
			float massive = smoothstep(0.40, 0.62, vnoise(p * 0.013 + vec2(wp.y * 0.010) + 21.0) * 0.7 + vnoise(p * 0.041 + 5.0) * 0.3);
			float layered = 1.0 - 0.85 * massive;
			// Only their colour follows the folds: a picture bent like them would smear wherever they run along the slope.
			vec2 laid = o.wall > 0.5 ? vec2(side.x, side.y + side.x * 0.14) : p;
			rock = blend(rock, grab(CLIFF, laid + 5.0, 6.5, 0.0), 0.62 * layered);
			Skin wide = grab(CLIFF, laid.yx + 9.0, 23.0, 0.0);
			rock.color *= 0.55 + 0.45 * dot(wide.color, vec3(0.2126, 0.7152, 0.0722)) / 0.15;
			rock.n += wide.n * 0.6;
			float bed = vnoise(vec2(lift * 0.31, dot(p, vec2(0.03, 0.02)))) * 0.65 + vnoise(vec2(lift * 0.93 + 7.0, dot(p, vec2(0.05, -0.03)))) * 0.35;
			rock.color *= mix(1.0, 0.62 + 0.72 * bed, layered);
			float seam = vnoise(vec2(lift * 1.7, dot(p, vec2(0.05, 0.04))));
			rock.color *= 1.0 - 0.40 * smoothstep(0.62, 0.80, seam) * smoothstep(0.1, 0.3, steep) * layered * layered;
			// Water has cut the wall from top to bottom: ravines in shade, ribs in the light, stains of ochre and bone.
			float gully = vnoise(vec2(side.x * 0.115 + vnoise(side * 0.045) * 3.2, wp.y * 0.016)) * 0.62 + vnoise(vec2(side.x * 0.37 + vnoise(side * 0.11) * 2.0, wp.y * 0.034)) * 0.38;
			float ravine = smoothstep(0.54, 0.74, gully + (rock.h - 0.5) * 0.22 + (vnoise(side * 1.7) - 0.5) * 0.16) * smoothstep(0.24, 0.42, steep);
			rock.color *= mix(1.0, 0.50, ravine) * mix(1.0, 1.22, 1.0 - smoothstep(0.24, 0.42, gully));
			rock.color *= mix(vec3(1.0), mix(vec3(1.20, 1.04, 0.82), vec3(0.88, 0.96, 1.04), smoothstep(0.35, 0.65, vnoise(p * 0.017 + 60.0))), 0.75);
			rock.n += wn.xz * (smoothstep(0.55, 0.7, seam) - 0.5) * 0.35;
			// Slate on the heights, spotted with lichen.
			rock.color *= mix(vec3(1.0), vec3(0.50, 0.565, 0.625), l.second.r);
			float crust = smoothstep(0.6, 0.72, vnoise(side * 1.9) * 0.55 + vnoise(side * 7.0) * 0.45);
			rock.color = mix(rock.color, mix(vec3(0.150, 0.158, 0.118), vec3(0.200, 0.128, 0.040), step(0.72, vnoise(side * 0.8 + 30.0))), crust * 0.42 * max(l.second.r, l.first.g));
			rock.color *= mix(vec3(1.0), vec3(1.12, 0.92, 0.76), rust * 0.8);
			rock.color *= mix(vec3(1.0), vec3(1.2, 1.17, 1.08), l.first.a);
			// Scree: what has fallen fans out under the walls, sorted into streaks that run straight down.
			float across = o.side.x + (vnoise(o.side * 0.09) - 0.5) * 6.0;
			float fan = vnoise(p * 0.024 + 70.0) * 0.55 + vnoise(vec2(across * 0.21, wp.y * 0.05)) * 0.45;
			float scree = smoothstep(0.50, 0.60, fan) * smoothstep(0.10, 0.17, steep) * (1.0 - smoothstep(0.30, 0.42, steep)) * max(l.second.r, l.first.a * 0.5);
			if (scree > 0.01) {
				Skin rubble = natural(PATH, o, 2.9, mixer);
				rubble.color = mix(vec3(dot(rubble.color, vec3(0.2126, 0.7152, 0.0722))), rubble.color, 0.45) * vec3(1.42, 1.44, 1.42) * (0.62 + 0.76 * (vnoise(vec2(across * 1.3, wp.y * 0.16)) * 0.6 + vnoise(o.side * 2.3) * 0.4));
				rock = blend(rock, rubble, scree * 0.95);
			}
			// Turf holds wherever a foot could: the same grass as on the flat, with its tussocks and their shade.
			Skin lawn = s;
			float clump = vnoise(side * 0.85) * 0.5 + vnoise(side * 2.7 + 9.0) * 0.5;
			lawn.color = mix(s.color, green * (0.62 + 0.76 * s.h), 0.75) * (0.62 + 0.76 * smoothstep(0.25, 0.75, clump));
			lawn.h = mix(s.h, clump, 0.5);
			rock = blend(rock, lawn, smoothstep(0.50, 0.80, wn.y + (patches - 0.5) * 0.40 + (clump - 0.5) * 0.25 + 0.05 * l.first.g + ravine * 0.10 - scree * 0.5) * 0.92);
		}
		float sheer = smoothstep(0.24, 0.40, steep) * l.country * (1.0 - rust);
		if (sheer > 0.01) {
			// Soil gathers on the ledges and grass on the soil; under them the water that seeps out paints the wall dark.
			float shelf = mix(ledge_at(p, wp.y), sin(lift * 0.33) * 0.8 - 0.35, smoothstep(70.0, 220.0, far)) + (patches - 0.5) * 1.1 + (vnoise(side * 1.1) - 0.5) * 0.9 + (vnoise(side * 4.3) - 0.5) * 0.5;
			float run = a.x > a.z ? wp.z : wp.x;
			float seep = smoothstep(0.52, 0.74, vnoise(vec2(run * 0.42, wp.y * 0.035)) * 0.62 + vnoise(vec2(run * 1.9 + 7.0, wp.y * 0.09)) * 0.38);
			seep *= sheer * smoothstep(-0.9, 0.2, shelf);
			rock.color *= mix(vec3(1.0), vec3(0.34, 0.40, 0.38), seep);
			rock.color += vec3(0.004, 0.011, 0.002) * seep * smoothstep(0.4, 0.7, vnoise(side * 2.3));
			rock.rough = mix(rock.rough, 0.30, seep * 0.85);
			Skin turf = moss;
			turf.color = mix(turf.color, green * (0.45 + 0.9 * turf.h), 0.65) * mix(0.55, 1.05, vnoise(side * 0.9 + 3.0));
			turf.n -= wn.xz * 0.5;
			rock = settle(rock, turf, sheer * smoothstep(0.34, 1.1, shelf) * (1.0 - smoothstep(0.80, 0.95, steep)));
		}
		s = blend(s, rock, rocky);
	}
	if (l.wet > 0.01) {
		Skin mud = natural(MUD, o, 2.4, mixer);
		s = blend(s, mud, l.wet);
		s.color *= mix(1.0, 0.6, l.wet);
		s.rough = mix(s.rough, 0.28 + 0.3 * s.h, l.wet * 0.85);
	}

	// Rain darkens whatever drinks it, then fills the hollows of flat ground.
	float pool = 0.0;
	if (wet > 0.003) {
		float hard = clamp(l.street + l.square + l.walk, 0.0, 1.0) * (1.0 - l.taken * 0.6);
		s.color *= mix(1.0, mix(0.6, 0.74, max(hard, rocky)), wet);
		s.rough = mix(s.rough, mix(0.62, 0.34, max(hard, rocky * 0.7)), wet * 0.8);
		float hollow = vnoise(p * 0.36 + 5.0) * 0.65 + vnoise(p * 1.1 + 40.0) * 0.2 + (0.5 - s.h) * 0.5 + max(l.path, l.street) * 0.16;
		pool = smoothstep(0.62, 0.72, hollow - (1.0 - wet) * 0.4) * smoothstep(0.985, 0.997, wn.y) * (1.0 - l.sand) * (1.0 - rocky);
		s.color = mix(s.color, s.color * 0.55, pool);
		s.rough = mix(s.rough, 0.05, pool);
		s.n = mix(s.n, rain > 0.02 ? drops(p) * rain * 0.35 * (1.0 - smoothstep(10.0, 28.0, far)) : vec2(0.0), pool);
	}

	// Shallow water left standing in the arenas: a dark bed, a bright sky.
	if (l.pool > 0.005) {
		float still = smoothstep(0.35, 0.75, l.pool + (0.5 - s.h) * 0.35 * (1.0 - l.pool)) * smoothstep(0.985, 0.996, wn.y);
		vec3 bed = mix(vec3(0.026, 0.030, 0.018), vec3(0.030, 0.013, 0.006), l.turf.w);
		s.color = mix(s.color, bed + s.color * mix(0.2, 0.05, l.turf.w), still);
		// Iron leaves an orange skin along the banks.
		s.color = mix(s.color, vec3(0.17, 0.060, 0.014), l.turf.w * still * (1.0 - smoothstep(0.55, 0.9, l.pool)) * 0.8);
		s.rough = mix(s.rough, 0.045, still);
		vec2 lap = vec2(vnoise(p * 5.0 + TIME * vec2(0.5, 0.3)) - 0.5, vnoise(p * 5.0 + 37.0 - TIME * vec2(0.3, 0.4)) - 0.5) * 0.035 * (1.0 - smoothstep(12.0, 40.0, far));
		s.n = mix(s.n, lap + (rain > 0.02 ? drops(p) * rain * 0.35 * (1.0 - smoothstep(10.0, 28.0, far)) : vec2(0.0)), still);
		wn = normalize(mix(wn, vec3(0.0, 1.0, 0.0), still));
		pool = max(pool, still);
	}

	// Heather holds the soil between its stems; from afar only the colour of the flowers is left.
	float bare_stone = 1.0 - rocky;
	s.color = mix(s.color, l.bloom.rgb * (0.55 + 0.7 * s.h), l.bloom.a * bare_stone * mix(max(0.3 * l.second.r, 0.16 * l.turf.z), 1.0, smoothstep(16.0, 60.0, far)) * (1.0 - l.pool) * (1.0 - l.slab) * (1.0 - l.path) * (1.0 - l.street));
	// Far away the blades are gone: the ground takes over their colour.
	float carpet = l.grass * smoothstep(30.0, 85.0, far) * (1.0 - rocky) * (1.0 - l.bloom.a);
	// Tussocks and their shade keep a grain on the slopes that no blade reaches.
	float tussocks = 0.72 + 0.56 * smoothstep(0.3, 0.7, vnoise(p * 0.85) * 0.55 + vnoise(p * 0.27 + 19.0) * 0.45);
	s.color = mix(s.color, green * (0.75 + 0.5 * s.h) * tussocks, carpet * 0.85);
	s.color *= mix(1.0, 0.72, l.grass * (1.0 - smoothstep(20.0, 60.0, far)));     // shade between the blades

	ALBEDO = through_air(s.color, far * l.country);
	ROUGHNESS = clamp(s.rough, mix(0.2, 0.05, pool), 1.0);
	SPECULAR = mix(mix(0.22, 0.45, l.wet), 0.5, max(pool, wet * 0.5)) * mix(1.0, inversesqrt(max(sky_gain, 1.0)), max(pool, l.wet));
	AO = mix(1.0, smoothstep(-0.1, 0.6, s.h), 0.45);
	AO_LIGHT_AFFECT = 0.25;
	float depth = 1.1 * (1.0 - smoothstep(25.0, 90.0, far));
	vec3 n = normalize(wn + vec3(s.n.x, 0.0, s.n.y) * depth);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
}
