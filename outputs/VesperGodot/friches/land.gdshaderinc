// What grows where in Les Friches. The ground and the grass read the same map, so the blades
// always stand on matching soil: streets, pavements, plaza, trails, shade under the trees.
// Inside `town_half` the old city keeps its own finer maps; beyond, the regions of the atlas decide.
#include "res://friches/noise.gdshaderinc"
#include "res://friches/relief.gdshaderinc"
uniform sampler2D growth : filter_linear, repeat_disable;        // overgrowth, 0 tended .. 1 wild
uniform sampler2D walls : filter_linear, repeat_disable;         // city: building footprints (r) and their surroundings (g)
uniform sampler2D shade : filter_linear, repeat_disable;         // city: leaf litter under the trees
uniform sampler2D yards : filter_linear, repeat_disable;         // country: buildings (r), surroundings (g), clearings (b)
uniform sampler2D crowns : filter_linear, repeat_disable;        // country: cover of the trees
uniform sampler2D lanes : filter_linear, repeat_disable;         // distance to a road / 12.75, side, to a trail / 6.375, dashes
uniform sampler2D regions : filter_linear, repeat_disable;       // town, forest, marsh, coast
uniform sampler2D regions2 : filter_linear, repeat_disable;      // highland, rust, village, meadow
uniform sampler2D ways : filter_linear, repeat_disable;          // road, trail, near a way, rock
uniform sampler2D drifts : filter_linear, repeat_disable;        // the noises meadow.gd sows by: tongues of flowers...
uniform sampler2D owners : filter_linear, repeat_disable;        // ... and which flower owns the place
uniform sampler2D tufts : filter_linear, repeat_disable;         // handfuls: pools and slabs of the arenas
uniform vec4 arenas[8];                                          // x, z, radius, what covers them (0: nothing here)
uniform float town_half = 180.0;
uniform float water_level = -1.6;
uniform vec2 plaza = vec2(0.0, 40.0);
uniform vec2 camp = vec2(0.0, 128.0);
uniform float city_radius = 128.0;

struct Land {
	float wild;      // overgrowth
	float dry;       // sun-dried meadow
	float street;    // asphalt under everything
	float centre;    // metres to the middle of the street
	float along;     // metres along the street
	float walk;      // pavement slabs
	float square;    // the plaza
	float taken;     // share of the stone the soil has covered
	float path;      // trodden earth
	float litter;    // dead leaves
	float near_wall;
	float built;     // inside a building
	float wet;       // shore
	float grass;     // blades per area, 0..1
	float tall;      // blade height, metres
	float sand;      // beaches, dunes
	float stony;     // rock and scree
	float paint;     // worn road markings
	float country;   // 0 in the old city, 1 beyond
	vec4 first;      // town, forest, marsh, coast
	vec4 second;     // highland, rust, village, meadow
	float hollow;    // sheltered dips of the heights, 0..1
	vec4 bloom;      // colour of the flowers in drifts, and how much of the ground they hide
	vec4 turf;       // living ground of the arenas: moss and clover, wet meadow, heather, rust
	float pool;      // standing water
	float slab;      // flat stone flush with the ground
};

float segment(vec2 p, vec2 a, vec2 b) {
	vec2 pa = p - a;
	vec2 ba = b - a;
	return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0));
}

vec2 land_uv(vec2 p) {
	return (p + half_size) / (2.0 * half_size);
}

// The overgrowth of the city repeats beyond it, mirrored.
float wild_at(vec2 p) {
	vec2 uv = mod((p + town_half) / (2.0 * town_half), 2.0);
	return textureLod(growth, min(uv, 2.0 - uv), 0.0).r;
}

// Ledges of the cliffs, 1 in their middle: waving beds some eight metres apart. meadow.gd (ledge) plants the same ones.
float ledge_at(vec2 p, float y) {
	vec2 uv = land_uv(p);
	float n = textureLod(drifts, uv, 0.0).r * 2.0 - 1.0;
	float t = textureLod(tufts, uv, 0.0).r * 2.0 - 1.0;
	return sin(y * 0.80 + n * 7.0) * 0.6 + sin(y * 0.31 + 2.0 + n * 3.0) * 0.4 + t * 0.7;
}

Land town_land(vec2 p, float h) {
	Land l;
	vec2 uv = (p + town_half) / (2.0 * town_half);
	l.wild = wild_at(p);
	vec2 w = textureLod(walls, uv, 0.0).rg;
	l.built = w.r;
	l.near_wall = w.g;
	float mid = fbm2(p * 0.11 + 4.0);
	float fine = vnoise(p * 2.3);
	l.dry = smoothstep(0.5, 0.78, fbm2(p * 0.035 + 21.0) + (0.5 - l.wild) * 0.25);

	float city = 1.0 - smoothstep(city_radius - 10.0, city_radius, max(abs(p.x), abs(p.y)));
	vec2 m = mod(p - 20.0, 40.0);
	vec2 d = min(m, 40.0 - m);
	l.centre = min(d.x, d.y);
	l.along = d.x < d.y ? p.y : p.x;
	l.street = (1.0 - smoothstep(4.95, 5.05, l.centre)) * city;
	l.walk = smoothstep(4.95, 5.05, l.centre) * (1.0 - smoothstep(7.3, 7.6, l.centre + (fine - 0.5) * 0.3)) * city;
	l.square = 1.0 - smoothstep(13.4, 14.0, max(abs(p.x - plaza.x), abs(p.y - plaza.y)) + (fine - 0.5) * 0.4);

	// Trodden earth: the trail down from the camp, the camp yard, and a line worn along every street.
	float sway = (fbm2(p * 0.05 + 9.0) - 0.5) * 5.0;
	float trail = segment(p + vec2(sway, 0.0), camp + vec2(0.0, -8.0), plaza + vec2(0.0, 20.0));
	float yard = length(p - camp - vec2(0.0, 2.0));
	l.path = 1.0 - smoothstep(0.5, 1.7 + mid, trail);
	l.path = max(l.path, 1.0 - smoothstep(3.6, 7.2 + (mid - 0.5) * 5.0, yard));
	l.path = max(l.path, (1.0 - smoothstep(0.35, 1.5, abs(l.centre - 1.2 + sway * 0.45))) * city * 0.85);
	l.path = max(l.path, (1.0 - smoothstep(8.3, 10.4 + mid, abs(length(p - plaza) - 0.0))) * smoothstep(7.4, 8.2, length(p - plaza)) * 0.75);

	// Soil and moss creep over the stone from the walls, in patches, and thin out under the feet.
	float creep = l.wild + (mid - 0.5) * 0.55 + (fine - 0.5) * 0.1 + l.near_wall * 0.3;
	l.taken = smoothstep(0.43, 0.67, creep + smoothstep(2.6, 5.0, l.centre) * 0.2);
	l.taken = mix(l.taken, smoothstep(0.44, 0.68, creep + smoothstep(9.5, 13.0, length(p - plaza)) * 0.12), l.square);
	l.taken *= 1.0 - l.path * 0.65;

	l.litter = textureLod(shade, uv, 0.0).r;
	l.litter = clamp(l.litter * (0.65 + mid) + smoothstep(0.55, 0.95, l.near_wall) * 0.35, 0.0, 1.0);
	l.wet = 1.0 - smoothstep(water_level + 0.05, water_level + 0.85, h + (mid - 0.5) * 0.5);

	float stone = max(max(l.street, l.walk), l.square);
	float soil = mix(1.0, l.taken, stone);
	l.grass = soil * (1.0 - l.path * 0.93) * (1.0 - smoothstep(0.3, 0.8, l.litter) * 0.86);
	l.grass *= smoothstep(water_level - 0.05, water_level + 0.35, h) * (1.0 - smoothstep(0.3, 0.6, l.built));
	l.grass *= mix(1.0, 0.7, l.square);
	// Short and springy where people and beasts pass, waist-high along the walls and in the lots.
	float lush = smoothstep(0.42, 0.75, l.wild + (mid - 0.5) * 0.4);
	l.tall = mix(0.17, 0.42, lush) + 0.5 * smoothstep(0.5, 0.75, l.wild) * smoothstep(0.35, 0.75, l.near_wall + mid * 0.35) * (1.0 - stone * 0.6);
	l.tall *= mix(1.0, 0.62, max(l.square, l.path)) * mix(1.0, 0.6, l.litter);
	l.tall = mix(l.tall, min(l.tall, 0.2), 1.0 - smoothstep(9.0, 15.0, yard));

	l.paint = (1.0 - smoothstep(0.055, 0.085, l.centre)) * step(fract(l.along / 9.0), 0.36);
	l.paint = max(l.paint, 1.0 - smoothstep(0.04, 0.07, abs(l.centre - 4.62)));
	l.sand = 0.0;
	l.stony = 0.0;
	l.country = 0.0;
	l.first = vec4(1.0, 0.0, 0.0, 0.0);
	l.second = vec4(0.0);
	l.hollow = 0.0;
	l.bloom = vec4(0.0);
	l.turf = vec4(0.0);
	l.pool = 0.0;
	l.slab = 0.0;
	return l;
}

Land country_land(vec2 p, float h) {
	Land l;
	vec2 uv = land_uv(p);
	float mid = fbm2(p * 0.11 + 4.0);
	float fine = vnoise(p * 2.3);
	float broad = fbm2(p * 0.021 + 51.0);
	// Regions run into each other in tongues, never along a soft airbrushed line.
	vec2 torn = uv + (vec2(broad, mid) - 0.5) * 46.0 / (2.0 * half_size);
	vec4 a = textureLod(regions, torn, 0.0);
	vec4 b = textureLod(regions2, torn, 0.0);
	float sum = max(dot(a, vec4(1.0)) + dot(b, vec4(1.0)), 0.01);
	a /= sum;
	b /= sum;
	l.first = a;
	l.second = b;
	l.country = 1.0;
	l.wild = wild_at(p);
	vec3 yard = textureLod(yards, uv, 0.0).rgb;
	l.built = yard.r;
	l.near_wall = yard.g;
	float rock = textureLod(ways, uv, 0.0).a;
	// The arenas keep a low and living ground, worn to the earth only where the beast scratches.
	l.turf = vec4(0.0);
	l.pool = 0.0;
	l.slab = 0.0;
	float den = 0.0;
	vec4 other = vec4(0.0);      // sand, playing field, tall grass
	vec2 field = vec2(0.0);
	for (int i = 0; i < 8; i++) {
		if (arenas[i].w > 0.5) {
			float w = 1.0 - smoothstep(0.95, 1.2, (length(p - arenas[i].xy) + (mid - 0.5) * 18.0) / arenas[i].z);
			if (w > den) {
				den = w;
				int kind = int(arenas[i].w + 0.5);
				l.turf = w * vec4(equal(ivec4(kind == 6 ? 1 : kind), ivec4(1, 2, 3, 4)));
				other = w * vec4(equal(ivec4(kind), ivec4(5, 6, 7, 8)));
				field = p - arenas[i].xy;
			}
		}
	}
	rock *= 1.0 - 0.8 * den;
	rock *= 1.0 - smoothstep(0.35, 0.65, a.a) * (1.0 - smoothstep(water_level + 5.0, water_level + 8.0, h));      // the strand is sand
	vec4 way = textureLod(lanes, uv, 0.0);
	float road = way.r * 12.75;
	float side = (way.g - 0.5) * 12.75;
	float trail = way.b * 6.375;
	float lush = smoothstep(0.38, 0.75, l.wild + (mid - 0.5) * 0.5);

	// Old roads: seven metres of cracked asphalt, eaten from the verges, grass standing in the middle.
	l.centre = road;
	l.along = 0.0;
	float ragged = (mid - 0.5) * 1.3 + (fine - 0.5) * 0.35;
	l.street = 1.0 - smoothstep(3.25, 3.45, road + ragged * 0.5);
	float middle = (1.0 - smoothstep(0.2, 0.75, abs(side) + ragged * 0.5)) * step(road, 2.0);
	float verge = smoothstep(1.7, 3.5, road);
	float creep = l.wild * 0.75 + (mid - 0.5) * 0.7 + (fine - 0.5) * 0.12 + a.g * 0.12 + a.b * 0.08 - b.b * 0.35;
	creep -= 0.32 * (1.0 - smoothstep(0.45, 0.95, abs(abs(side) - 1.45)));       // two wheel tracks never quite close
	l.taken = smoothstep(0.42, 0.66, creep + verge * 0.3 + middle * 0.26 + 0.02);
	l.paint = (1.0 - smoothstep(0.05, 0.09, abs(side))) * step(road, 1.0) * step(0.64, way.a);

	// Earth trails: two worn feet wide, a thin line of grass where nobody steps.
	float beaten = 1.0 - smoothstep(0.55, 1.4 + mid * 0.7, trail + (fine - 0.5) * 0.3);
	l.path = beaten;
	// Wheels wore two ruts beside the old roads near the village and along the verges.
	l.path = max(l.path, (1.0 - smoothstep(0.25, 0.8, abs(road - 4.3 + ragged))) * 0.45 * smoothstep(0.45, 0.6, broad));
	float scraped = smoothstep(0.665, 0.70, fbm2(p * 0.19 + 71.0) + (fine - 0.5) * 0.09);
	l.path = max(l.path, mix(yard.b * smoothstep(0.48, 0.68, mid + yard.b * 0.24 - 0.06), scraped * (0.9 - 0.75 * l.turf.z) * step(0.001, dot(l.turf, vec4(1.0))), den));
	l.path *= 1.0 - l.street;

	float cover = textureLod(crowns, uv, 0.0).r;
	l.litter = clamp(cover * (0.55 + mid * 0.8) * mix(0.55, 1.0, a.g) + smoothstep(0.55, 0.95, l.near_wall) * 0.3, 0.0, 1.0);
	// Under the giants the moss keeps whole banks to itself.
	float tongue = textureLod(drifts, uv, 0.0).r * 2.0 - 1.0;
	l.litter *= 1.0 - 0.85 * den;
	l.litter *= 1.0 - a.g * 0.92 * (1.0 - smoothstep(0.54, 0.64, fbm2(p * 0.055 + 33.0) + (fine - 0.5) * 0.12));
	// Dips of the heights hold the water and stay green when the tops turn to straw.
	l.hollow = 0.0;
	if (b.r > 0.02) {
		float around = land_height(p + vec2(16.0, 0.0)) + land_height(p - vec2(16.0, 0.0)) + land_height(p + vec2(0.0, 16.0)) + land_height(p - vec2(0.0, 16.0));
		l.hollow = smoothstep(-0.5, 2.0, around * 0.25 - h + (mid - 0.5) * 1.6) * b.r;
	}
	// Flowers in drifts, the same ones the seeds follow.
	float owner = textureLod(owners, uv, 0.0).r * 2.0 - 1.0 + (mid - 0.5) * 0.03;
	vec3 petals = petals_of(owner);
	float open = smoothstep(0.03, 0.2, tongue + (fine - 0.5) * 0.12);
	vec3 heath = mix(vec3(0.20, 0.075, 0.165), vec3(0.085, 0.052, 0.050), smoothstep(0.4, 0.62, fine));
	float heather = smoothstep(-0.2, 0.1, tongue + (fine - 0.5) * 0.16) * b.r * (1.0 - l.hollow * 0.7);
	l.bloom = vec4(mix(petals, heath, step(0.4, b.r)), max(open * 0.42 * b.a * (1.0 - smoothstep(0.3, 0.5, textureLod(crowns, uv, 0.0).r)), heather * 0.72));
	float handful = 0.0;
	if (den > 0.0) {
		// Clover in white sheets among blue ones; heather everywhere but on the stones.
		handful = textureLod(tufts, uv, 0.0).r * 2.0 - 1.0 + (fine - 0.5) * 0.07;
		float white = smoothstep(0.02, 0.16, tongue + (fine - 0.5) * 0.1);
		float blue = smoothstep(0.06, 0.2, -tongue + (fine - 0.5) * 0.1);
		vec4 lawn = vec4(mix(vec3(0.33, 0.34, 0.29), vec3(0.12, 0.14, 0.40), blue), 0.42 * max(white, blue));
		vec4 moor = vec4(mix(vec3(0.215, 0.080, 0.185), vec3(0.075, 0.062, 0.040), smoothstep(0.42, 0.62, fine)), 0.8 * smoothstep(-0.34, -0.2, tongue));
		l.bloom = mix(l.bloom, lawn * l.turf.x + moor * l.turf.z, den);
		float level_ground = smoothstep(0.990, 0.998, land_normal(p, 2.0).y);
		l.pool = level_ground * (l.turf.y * smoothstep(0.15, 0.19, -handful) + l.turf.w * smoothstep(0.24, 0.28, -handful));
		l.slab = l.turf.z * smoothstep(0.31, 0.35, handful) + l.turf.w * smoothstep(0.27, 0.32, handful);
		l.path *= 1.0 - max(l.pool, l.slab);
	}
	l.wet = 1.0 - smoothstep(water_level + 0.05, water_level + 0.85, h + (mid - 0.5) * 0.5);
	l.wet = max(l.wet, (l.turf.y * 0.8 + l.turf.w * 0.55) * smoothstep(0.08, 0.17, -handful));
	l.wet *= 1.0 - smoothstep(0.35, 0.65, a.a);              // the shore of the sea has its own wet sand
	l.wet = max(l.wet, a.b * smoothstep(0.52, 0.66, broad) * (1.0 - smoothstep(water_level + 0.8, water_level + 2.6, h)) * 0.85);

	// Sand: the beaches, then dunes that the marram grass holds in clumps.
	float shore = 1.0 - smoothstep(water_level + 1.2, water_level + 3.6, h + (mid - 0.5) * 1.6);
	float bare = smoothstep(0.5, 0.64, fbm2(p * 0.075 + 13.0) + (0.5 - l.wild) * 0.25 + 0.16 * (1.0 - smoothstep(water_level + 3.0, water_level + 5.0, h)) - 0.06);
	l.sand = smoothstep(0.3, 0.65, a.a) * max(shore, bare * 0.95) * (1.0 - rock);
	l.stony = smoothstep(0.35, 0.65, rock + (mid - 0.5) * 0.4);

	// Height, density and dryness of the grass, region after region.
	float swath = smoothstep(0.35, 0.65, broad);
	// Meadows in three heights, each with its own edge: grazed short, standing, gone to seed.
	float plot = fbm2(p * 0.0125 + 131.0) + (mid - 0.5) * 0.05;
	float hay = mix(0.20, 0.44, smoothstep(0.455, 0.475, plot)) + 0.42 * smoothstep(0.545, 0.57, plot);
	l.tall = a.r * mix(0.2, 0.48, lush)
		+ a.g * (0.07 + 0.36 * smoothstep(0.50, 0.66, fbm2(p * 0.16 + 53.0)) + 0.10 * lush)
		+ a.b * mix(0.42, 1.0, lush)
		+ a.a * mix(0.3, 0.58, fine * 0.4 + mid * 0.6)
		+ b.r * (mix(0.12, 0.3, lush) + 0.22 * l.hollow)
		+ b.g * mix(0.24, 0.62, lush)
		+ b.b * mix(0.07, 0.16, lush)
		+ b.a * hay * mix(0.8, 1.15, lush);
	l.dry = a.r * 0.3 + a.g * 0.05 + a.b * 0.05 + a.a * 0.30 + b.r * mix(0.06, 0.0, l.hollow) + b.g * mix(0.95, 0.15, smoothstep(0.5, 0.62, fbm2(p * 0.031 + 15.0))) + b.b * 0.06 + b.a * mix(0.0, 0.26, smoothstep(0.5, 0.57, plot));
	l.dry = clamp(l.dry + (fbm2(p * 0.035 + 21.0) - 0.5) * 0.8 * (1.0 - 0.65 * b.r), 0.0, 1.0);
	float dense = a.r + a.g * mix(0.16, 0.9, smoothstep(0.42, 0.60, fbm2(p * 0.16 + 53.0) + (fine - 0.5) * 0.12)) + a.b + a.a * 0.75 + b.r * 0.82 + b.g * 0.8 + b.b + b.a;
	if (den > 0.0) {
		l.tall = mix(l.tall, dot(l.turf / den, vec4(0.075 + 0.05 * lush, 0.17 + 0.12 * lush, 0.15 + 0.10 * lush, 0.17 + 0.14 * lush)) + dot(other / den, vec4(0.2, 0.09 + 0.06 * lush, 0.92, 0.0)), den);
		l.dry = mix(l.dry, dot(l.turf / den, vec4(0.0, 0.0, 0.0, 0.72)), den);
		dense = mix(dense, dot(l.turf / den, vec4(0.72, 1.0, 1.0, 0.85)) + dot(other / den, vec4(0.75, 0.2, 1.0, 0.0)), den);
		if (other.y > 0.01) {
			// The lines of the old playing field, 64 x 40 m along x: chalk that the clover has nearly closed.
			vec2 e = abs(field) - vec2(32.0, 20.0);
			float line = abs(max(e.x, e.y));
			line = min(line, max(abs(field.x), e.y));
			line = min(line, abs(length(field) - 7.0));
			line = min(line, abs(max(abs(abs(field.x) - 26.0) - 6.0, abs(field.y) - 11.0)));
			l.paint = other.y * (1.0 - smoothstep(0.05, 0.09, line + (fine - 0.5) * 0.05)) * smoothstep(0.38, 0.6, mid);
			l.tall *= 1.0 - 0.5 * l.paint;
			dense *= 1.0 - 0.6 * l.paint;
		}
	}

	float soil = mix(1.0, l.taken, l.street);
	l.grass = dense * soil * (1.0 - l.path * 0.93) * (1.0 - smoothstep(0.3, 0.85, l.litter) * 0.8);
	l.grass *= smoothstep(water_level - 0.05, water_level + 0.35, h) * (1.0 - smoothstep(0.3, 0.6, l.built));
	l.grass *= (1.0 - l.sand * 0.93) * (1.0 - l.stony * 0.88) * (1.0 - 0.45 * heather) * (1.0 - yard.b * 0.35 * (1.0 - den)) * (1.0 - l.pool) * (1.0 - 0.95 * l.slab);
	l.tall *= mix(1.0, 0.55, max(l.path, yard.b * (1.0 - den))) * mix(1.0, 0.65, l.litter) * mix(1.0, 0.6, l.street);
	l.tall += 0.3 * smoothstep(0.35, 0.75, l.near_wall + mid * 0.35) * (1.0 - b.b) * (1.0 - l.street) * (1.0 - 0.6 * den);
	l.tall *= mix(1.0, 0.6, (1.0 - smoothstep(3.0, 4.5, road)) * (1.0 - l.street));      // the verge stays short
	l.walk = 0.0;
	l.square = 0.0;
	return l;
}

Land land_at(vec2 p, float h) {
	float edge = max(abs(p.x), abs(p.y)) + (vnoise(p * 0.09) - 0.5) * 12.0;
	float country = smoothstep(134.0, 168.0, edge);
	if (country <= 0.0) {
		return town_land(p, h);
	}
	Land c = country_land(p, h);
	if (country >= 1.0) {
		return c;
	}
	Land t = town_land(p, h);
	c.wild = mix(t.wild, c.wild, country);
	c.dry = mix(t.dry, c.dry, country);
	c.path = max(t.path * (1.0 - country), c.path);
	c.litter = mix(t.litter, c.litter, country);
	c.near_wall = mix(t.near_wall, c.near_wall, country);
	c.built = max(t.built, c.built);
	c.wet = max(t.wet, c.wet);
	c.sand *= country;
	c.stony *= country;
	c.hollow *= country;
	c.bloom.a *= country;
	c.turf *= country;
	c.pool *= country;
	c.slab *= country;
	c.country = country;
	c.taken = mix(max(t.taken, 0.0), c.taken, country);
	c.tall = mix(t.tall, c.tall, country);
	c.grass = mix(t.grass, c.grass, country);
	c.walk = t.walk;
	c.square = 0.0;
	return c;
}

// Texture coordinates of a scanned layer, turned to hide the grid.
vec2 skin_uv(vec2 p, float size, float turn) {
	return mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * p / size;
}

// Broken plates where the roots have lifted the road.
float plates_share(vec2 p, Land l) {
	return smoothstep(0.58, 0.68, fbm2(p * 0.23 + 60.0) + l.wild * 0.22 + (vnoise(p * 3.1) - 0.5) * 0.12);
}

float mixer_at(vec2 p) {
	return smoothstep(0.35, 0.65, vnoise(p * 0.31 + 7.0));
}

// Average colour of the standing grass: the blades use it, and the ground fades to it far away.
vec3 land_green(Land l, vec2 p) {
	vec3 lush = vec3(0.046, 0.074, 0.030);
	vec3 soft = vec3(0.078, 0.104, 0.047);
	vec3 straw = vec3(0.175, 0.154, 0.088);
	vec3 c = mix(soft, lush, smoothstep(0.35, 0.7, l.wild));
	if (l.country > 0.0) {
		// Every region has its own green: moss, reed, marram, heather, rust, orchard, hay.
		// Meadows: fresh where they are short, blue-green where they stand, honey where they have gone to seed.
		float cool = fbm2(p * 0.031 + 15.0);
		vec3 hay = mix(vec3(0.062, 0.112, 0.030), vec3(0.046, 0.090, 0.038), smoothstep(0.42, 0.58, cool));
		hay = mix(hay, vec3(0.108, 0.120, 0.048), smoothstep(0.5, 0.85, l.tall) * (0.5 + 0.5 * smoothstep(0.35, 0.6, cool)));
		vec3 own = l.first.r * c + l.second.a * hay
			+ l.first.g * mix(vec3(0.050, 0.078, 0.026), vec3(0.030, 0.056, 0.024), l.wild)
			+ l.first.b * mix(vec3(0.064, 0.102, 0.036), vec3(0.040, 0.078, 0.032), l.wild)
			+ l.first.a * mix(vec3(0.092, 0.114, 0.056), vec3(0.060, 0.090, 0.046), l.wild)
			+ l.second.r * mix(mix(vec3(0.058, 0.096, 0.034), vec3(0.042, 0.076, 0.028), l.wild), vec3(0.038, 0.076, 0.026), l.hollow)
			+ l.second.g * mix(mix(vec3(0.190, 0.126, 0.050), vec3(0.120, 0.098, 0.040), l.wild), vec3(0.066, 0.092, 0.032), smoothstep(0.5, 0.62, cool))
			+ l.second.b * vec3(0.060, 0.098, 0.036);
		own = mix(own, vec3(0.052, 0.094, 0.028), l.turf.x);
		own = mix(own, vec3(0.050, 0.092, 0.032), l.turf.y);
		own = mix(own, vec3(0.050, 0.088, 0.030), l.turf.z);
		own = mix(own, vec3(0.150, 0.098, 0.036), l.turf.w);
		c = mix(c, own, l.country);
		straw = mix(straw, vec3(0.232, 0.150, 0.062), l.second.g * l.country);
	}
	c = mix(c, straw, l.dry * 0.55);
	c = mix(c, vec3(dot(c, vec3(0.25, 0.65, 0.1))) * vec3(0.62, 1.12, 0.42), 0.3 * (1.0 - l.dry) * l.country * (1.0 - l.second.g));      // fresher where nothing dries
	c = mix(c, c * vec3(1.12, 0.97, 0.86), smoothstep(0.45, 0.7, fbm2(p * 0.021 + 77.0)));
	return c * (0.88 + 0.24 * vnoise(p * 0.45 + 31.0)) * (0.8 + 0.4 * fbm2(p * 0.06 + 3.0));
}
