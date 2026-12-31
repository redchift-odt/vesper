shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, diffuse_lambert_wrap, specular_disabled;
// A puff of steam (place.gd breathe()): torn edges, rounded by the light, never a hard line where it meets a
// wall or the ground. COLOR and INSTANCE_CUSTOM come from the particles.
#include "res://friches/noise.gdshaderinc"
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform float soft = 0.7;                // metres over which it melts into what it touches
uniform float level = -1000.0;           // height of a water it rises from: it thins out before touching it
varying float seed;
varying float age;

void vertex() {
	seed = float(INSTANCE_ID % 251) * 1.73;
	age = INSTANCE_CUSTOM.y;
	float a = INSTANCE_CUSTOM.x;
	mat4 face = mat4(normalize(INV_VIEW_MATRIX[0]), normalize(INV_VIEW_MATRIX[1]), normalize(INV_VIEW_MATRIX[2]), MODEL_MATRIX[3]);
	face = face * mat4(vec4(cos(a), -sin(a), 0.0, 0.0), vec4(sin(a), cos(a), 0.0, 0.0), vec4(0.0, 0.0, 1.0, 0.0), vec4(0.0, 0.0, 0.0, 1.0));
	float size = length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX * face * mat4(vec4(size, 0.0, 0.0, 0.0), vec4(0.0, size, 0.0, 0.0), vec4(0.0, 0.0, size, 0.0), vec4(0.0, 0.0, 0.0, 1.0));
	MODELVIEW_NORMAL_MATRIX = mat3(MODELVIEW_MATRIX);
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float r = length(p);
	vec2 q = UV * 2.6 + vec2(seed, seed * 0.37 - age * 0.8);
	float n = vnoise(q) * 0.55 + vnoise(q * 2.3 + 4.0) * 0.30 + vnoise(q * 5.1 + 9.0) * 0.15;
	float k = smoothstep(0.98, 0.18, r + (n - 0.5) * 1.15) * smoothstep(1.0, 0.82, r);
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth_tex, SCREEN_UV).r, 1.0);
	float melt = clamp((VERTEX.z - v.z / v.w) / soft, 0.0, 1.0) * smoothstep(0.25, 1.6, -VERTEX.z);
	melt *= smoothstep(level - 0.1, level + 1.0, (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).y);
	// The normal of a ball, bent by the same noise.
	vec2 bend = p * 0.75 + (n - 0.5) * 0.9 * normalize(p + 1e-4);
	NORMAL = normalize(vec3(bend.x, -bend.y, sqrt(max(1.0 - dot(bend, bend), 0.08))));
	ALBEDO = COLOR.rgb * vec3(0.95, 0.985, 1.02) * (0.86 + 0.22 * n);
	ROUGHNESS = 1.0;
	BACKLIGHT = vec3(0.70);
	ALPHA = clamp(COLOR.a * k * melt, 0.0, 1.0);
}
