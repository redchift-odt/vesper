shader_type canvas_item;
render_mode blend_disabled, unshaded;
// Draws the land map of the ground around the eye, strip by strip, so that thousands of grass blades read
// two texels instead of working the noise out again. The sheet repeats every `span` metres (stream.gd).
// Part 0: grass, height / 1.5, dryness, dead leaves. Part 1: colour x 4, gravel.
#include "res://friches/land.gdshaderinc"
uniform sampler2DArray skin : filter_linear_mipmap, repeat_enable;
uniform int part = 0;
uniform vec2 land_center = vec2(0.0);
uniform float span = 256.0;
uniform float pixels = 2048.0;
varying vec2 spot;

void vertex() {
	spot = VERTEX;
}

float road_low(vec2 p, float plates, float mixer) {
	float a = textureLod(skin, vec3(skin_uv(p, 3.1, 0.7), 1.0), 2.5).a;
	float b = mix(textureLod(skin, vec3(p / 3.6, 0.0), 2.5).a, textureLod(skin, vec3((p.yx + 31.0) / 4.7, 0.0), 2.5).a, step(0.5, mixer));
	return mix(b, a, step(0.5, plates));
}

void fragment() {
	vec2 p = spot * span / pixels;
	p += round((land_center - p) / span) * span;
	Land l = land_at(p, land_height(p));
	if (part == 0) {
		// Weeds follow the cracks of the road that the ground shader shows at the same place.
		if (l.street > 0.5) {
			float plates = plates_share(p, l);
			float mixer = mixer_at(p);
			float low = 1.0;
			for (int j = 0; j < 4; j++) {
				for (int i = 0; i < 4; i++) {
					low = min(low, road_low(p + (vec2(float(i), float(j)) - 1.5) * 0.045, plates, mixer));
				}
			}
			float crack = (1.0 - smoothstep(0.1, 0.3, low)) * smoothstep(0.35, 0.6, vnoise(p * 0.45 + 12.0) + l.wild * 0.25);
			crack *= (1.0 - l.path * 0.7) * (1.0 - smoothstep(0.3, 0.6, l.built));
			l.tall = mix(0.16, l.tall, smoothstep(0.0, 0.35, l.grass));
			l.grass = max(l.grass, crack * 0.5);
		}
		COLOR = vec4(l.grass, l.tall / 1.5, l.dry, max(l.litter * 1.1, 0.045 + l.near_wall * 0.12) * (1.0 - l.wet) * (1.0 - l.sand) * step(l.built, 0.5));
	} else {
		float rim = l.taken * (1.0 - l.taken) * 4.0 * max(l.street, l.square) + l.path * (1.0 - l.path) * 2.5 + smoothstep(0.4, 0.9, l.near_wall) + l.wet * 0.8 + l.stony * 1.3 + l.second.g * 0.5;
		float gravel = (1.0 - l.grass) * 0.03 + rim * 0.75 * smoothstep(0.45, 0.65, vnoise(p * 0.6 + 50.0));
		COLOR = vec4(land_green(l, p) * 4.0, gravel * (1.0 - 0.85 * dot(l.turf, vec4(1.0))) * step(l.built, 0.5));
	}
}
