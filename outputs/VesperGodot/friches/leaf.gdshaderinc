// Leaves of Les Friches: tree sprays, bushes, ivy and undergrowth, all cut from scans.
// Vertex colour: r occlusion inside the crown, g how far the wind carries it, b random per spray, a tip.
// Normals are baked softly rounded per bough; the normal map of the scan adds the relief of each leaf.
#include "res://friches/noise.gdshaderinc"
#include "res://friches/sway.gdshaderinc"
#include "res://friches/leaf_light.gdshaderinc"
global uniform float wet;
global uniform float night;
#ifdef LAYERS
uniform sampler2DArray atlas : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray atlas_n : filter_linear_mipmap_anisotropic, repeat_enable;
#else
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D atlas_n : filter_linear_mipmap_anisotropic, repeat_disable;
#endif
uniform vec3 tint = vec3(1.0);
uniform vec3 autumn = vec3(1.06, 1.0, 0.84);     // hue the odd spray drifts to
uniform float variety = 0.35;
uniform float translucency = 0.75;
uniform float gloss = 0.35;
uniform float relief = 0.8;
uniform float cutoff = 0.5;
uniform float bend = 0.35;         // metres the top sways
uniform float flutter = 0.03;      // metres a leaf trembles
uniform float supple = 0.0;        // metres the end of a hanging stem swings; a wave runs down it
uniform bool pushed = false;
uniform float thin = 0.0;          // hides the cards seen edge-on, which would read as dark streaks
uniform vec2 fade_in = vec2(0.0);
uniform vec2 fade_out = vec2(1000.0, 1001.0);
uniform float sheen = 1.0;             // less for sheets of ivy, whose leaves would all catch the sun together
uniform vec3 pusher = vec3(0.0, -100.0, 0.0);
uniform vec3 beast = vec3(0.0, -100.0, 0.0);
uniform float beast_radius = 3.0;
#ifdef LAYERS
// Layers that answer the dark, each with its own faint colour; a = where it starts on the plant (0 foot, 1 tip).
uniform vec4 glows[24];
#endif

varying vec3 soft_n;
varying vec3 tan_u;
varying vec3 tan_v;
varying vec4 tone;       // occlusion, random, instance random, fade
varying float layer;
varying float tip;
varying vec3 wp;

void vertex() {
	vec3 origin = MODEL_MATRIX[3].xyz;
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float t = TIME;
	float own = hash13(floor(origin * 3.0) + 0.5);
	float gust = sway_gust(wp.xz, t);
	vec3 move = sway(origin, own, gust, t, bend, COLOR.g);
	float beat = t * (3.0 + COLOR.b * 2.0) + COLOR.b * 40.0 + dot(wp, vec3(2.1, 1.7, 1.3));
	move += vec3(sin(beat), sin(beat * 1.31 + 1.0), cos(beat * 0.87)) * flutter * gust * COLOR.a * sway_force();
	if (supple > 0.0) {
		move += sway_stem(wp, COLOR.b, own, gust, t, COLOR.a) * supple;
	}
	if (pushed) {
		float height = max(wp.y - origin.y, 0.0);
		vec2 d = origin.xz - pusher.xz;
		float len = length(d);
		move.xz += d / max(len, 0.01) * (1.0 - smoothstep(0.3, 1.1, len)) * step(abs(origin.y - pusher.y), 2.2) * height * 0.8;
		d = origin.xz - beast.xz;
		len = length(d);
		move.xz += d / max(len, 0.01) * (1.0 - smoothstep(beast_radius * 0.6, beast_radius, len)) * step(abs(origin.y - beast.y), 4.0) * height;
	}
	mat3 basis = mat3(MODEL_MATRIX);
	VERTEX += transpose(basis) * move / max(dot(basis[0], basis[0]), 0.0001);
	soft_n = normalize((MODELVIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	tan_u = normalize((MODELVIEW_MATRIX * vec4(TANGENT, 0.0)).xyz);
	tan_v = normalize((MODELVIEW_MATRIX * vec4(BINORMAL, 0.0)).xyz);
	// Levels of detail cross-fade through a fine dither, plant by plant.
	float fade = 1.0;
	if (!IN_SHADOW_PASS) {
		float dist = distance(CAMERA_POSITION_WORLD, origin);
		// The next level is complete before this one starts to go: a crown is never seen through both.
		fade = 1.0 - smoothstep(mix(fade_out.x, fade_out.y, 0.45), fade_out.y, dist);
		if (fade_in.y > 0.0) {
			fade *= smoothstep(fade_in.x, mix(fade_in.x, fade_in.y, 0.55), dist);
		}
	}
	tone = vec4(COLOR.r, COLOR.b, own, fade);
	tip = COLOR.a;
	layer = floor(UV2.x);
	if (fade <= 0.0) {
		VERTEX = vec3(0.0);       // no pixels for a plant shown by another level
	}
}

void fragment() {
#ifdef LAYERS
	vec4 c = texture(atlas, vec3(UV, layer), -0.7);
	vec3 n = texture(atlas_n, vec3(UV, layer)).rgb * 2.0 - 1.0;
	vec2 size = vec2(textureSize(atlas, 0).xy);
#else
	vec4 c = texture(atlas, UV, -0.7);
	vec3 n = texture(atlas_n, UV).rgb * 2.0 - 1.0;
	vec2 size = vec2(textureSize(atlas, 0));
#endif
	// Sharpen the leaf edges to one pixel; only the smallest mipmaps get help to keep their coverage.
	vec2 dx = dFdx(UV * size);
	vec2 dy = dFdy(UV * size);
	float mip = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
	float edge = cutoff - clamp((mip - 3.5) * 0.05, 0.0, 0.14);
	float alpha = clamp((c.a - edge) / max(fwidth(c.a), 0.08) + 0.5, 0.0, 1.0);
	if (tone.w < 0.999) {
		float grain = hash12(floor(FRAGCOORD.xy) + 0.5);
		alpha *= smoothstep(grain - 0.3, grain + 0.3, tone.w * 1.6 - 0.3);
	}
	vec3 facet = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
	alpha *= mix(1.0, smoothstep(0.04, 0.3, abs(dot(facet, VIEW))), thin);
	ALPHA = alpha;
	ALPHA_SCISSOR_THRESHOLD = 0.2;
	vec3 col = c.rgb * tint;
	col *= 0.9 + 0.2 * fract(tone.y * 7.3 + tone.z);
	col = mix(col, col * autumn, variety * smoothstep(0.45, 1.0, fract(tone.y * 3.7 + tone.z * 1.9)));
	col *= mix(vec3(1.0), mix(vec3(0.88, 0.96, 0.92), vec3(1.07, 1.03, 0.92), fract(tone.z * 5.1)), variety);
	// From below one sees the paler underside, lit through the blade.
	col *= mix(vec3(1.0), vec3(1.35, 1.6, 1.45), smoothstep(0.25, -0.6, dot(normalize(soft_n), VIEW)));
	// Rain: the leaf drinks the light and gives it back as a film.
	col *= 1.0 - 0.24 * wet;
	ALBEDO = col;
	glass = translucency;
	shelter = tone.x;
	AO = mix(tone.x, 1.0, 0.3);
	AO_LIGHT_AFFECT = 0.35;
	// A bright overcast sky must not turn the crowns to frost: the film shows as glints, not as a white veil.
	ROUGHNESS = mix(mix(0.85, 0.55, gloss), 0.50, wet * 0.6);
	SPECULAR = mix(0.22, 0.17, wet);
	shine_share = sheen * (1.0 - 0.4 * wet);
#ifdef LAYERS
	vec4 glow = glows[clamp(int(layer + 0.5), 0, 23)];
	if (night > 0.01 && glow.a < 1.0) {
		// Only part of the picture shines: pale caps and rims in blue-green, the hearts of flowers in amber.
		float pale = glow.r > glow.b ? smoothstep(0.12, 0.35, c.r - c.b) : smoothstep(0.12, 0.45, max(c.r, c.b));
		pale *= smoothstep(glow.a, 1.0, tip + 0.001);
		float breath = 0.75 + 0.25 * sin(TIME * 0.6 + tone.z * 40.0);
		EMISSION = glow.rgb * (0.25 + c.rgb) * pale * breath * night * night;
	}
#endif
	NORMAL = normalize(soft_n + (tan_u * n.x + tan_v * n.y) * relief);
}
