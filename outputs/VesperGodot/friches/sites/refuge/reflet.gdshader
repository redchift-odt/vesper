shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, world_vertex_coords;
// A lantern seen in the canal: one ribbon of light lying on the water, where the eye finds its mirror
// image, drawn out towards the hunter and broken up by the ripples. Instance: place of the lantern;
// custom.r = strength, custom.g = phase.
#include "res://friches/noise.gdshaderinc"
global uniform float rain;
uniform float lit = 0.0;
uniform float level = -1.6;
uniform vec3 tint : source_color = vec3(1.0, 0.60, 0.26);
varying vec2 spot;
varying vec2 flow;
varying float power;
varying float phase;

void vertex() {
	vec3 lamp = MODEL_MATRIX[3].xyz;
	vec3 eye = CAMERA_POSITION_WORLD;
	float he = max(eye.y - level, 0.05);
	float hl = max(lamp.y - level, 0.05);
	vec2 mirror = mix(eye.xz, lamp.xz, he / (he + hl));
	vec2 way = lamp.xz - eye.xz;
	float far = max(length(mirror - eye.xz), 0.01);
	way = length(way) > 0.01 ? normalize(way) : vec2(0.0, 1.0);
	spot = UV * 2.0 - 1.0;
	float len = clamp(0.35 + 0.17 * far * (1.0 + rain), 0.5, 7.0);
	float wide = 0.34 + 0.018 * far;
	vec2 p = mirror + way * spot.y * len + vec2(-way.y, way.x) * spot.x * wide;
	VERTEX = vec3(p.x, level + 0.012 + 0.0006 * far, p.y);
	flow = vec2(spot.x * wide, dot(p, way));
	float slant = he / sqrt(he * he + far * far);
	float mirror_power = 0.05 + 0.95 * pow(1.0 - slant, 4.0);
	power = INSTANCE_CUSTOM.r * lit * mirror_power * exp(-far * 0.010) * step(eye.y, 60.0);
	phase = INSTANCE_CUSTOM.g * 40.0;
}

void fragment() {
	// The ripples push the image from side to side and cut it into dashes.
	float sway = (vnoise(vec2(flow.y * 2.6 - TIME * 0.55, phase)) - 0.5) * 1.5 + (vnoise(vec2(flow.y * 7.0 + TIME * 0.9, phase + 3.0)) - 0.5) * 0.7;
	float x = spot.x * 2.1 + sway;
	float cut = vnoise(vec2(flow.y * 5.2 - TIME * 0.8, phase + spot.x * 0.8 + 9.0)) * 0.65 + vnoise(vec2(flow.y * 13.0 + TIME * 1.1, phase + spot.x * 1.6)) * 0.35;
	float along = 1.0 - spot.y * spot.y;
	float body = exp(-x * x * 2.2) * along * along * smoothstep(0.30, 0.68, cut) * (1.0 - spot.x * spot.x);
	ALBEDO = tint * body * power * 2.6;
}
