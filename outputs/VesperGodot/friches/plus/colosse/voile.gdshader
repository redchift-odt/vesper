shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;
// Veils of the Berce-Colline: curtains of hanging moss and rootlets, drawn thread by thread (colosse_voile.py).
// They trail behind the movement, answer the wind late, and drip when it rains.
// UV.y: 0 where they hang from, 1 at the tip. INSTANCE_CUSTOM: chance, strip of the scan, suppleness, tint.
#include "res://friches/noise.gdshaderinc"
global uniform float wet;
global uniform float wind;
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 moss : source_color = vec3(0.36, 0.42, 0.24);
uniform vec3 root : source_color = vec3(0.30, 0.25, 0.18);
uniform vec2 fade_out = vec2(2000.0, 2001.0);
instance uniform vec3 pull = vec3(0.0);        // where the veils lag, metres at the tip for a length of ten (world)
varying vec3 tone;
varying float down;
varying float light_through;

void vertex() {
	vec3 from = MODEL_MATRIX[3].xyz;
	float size = length(MODEL_MATRIX[1].xyz);         // metres from the top to the tip
	down = UV.y;
	float carry = down * down;
	vec4 own = INSTANCE_CUSTOM;
	float t = TIME;
	float force = mix(0.35, 2.4, wind);
	float gust = 0.35 + 0.65 * vnoise(from.xz * 0.05 - vec2(0.86, 0.51) * t * 0.45);
	vec3 move = pull * size * 0.1 * carry * (0.7 + 0.6 * own.z);
	move += vec3(0.86, 0.0, 0.51) * gust * force * size * 0.050 * carry * (0.6 + 0.8 * own.z);
	float wave = t * (0.55 + 0.3 * own.x) + own.x * 40.0 - down * (2.2 + size * 0.12);
	move += (vec3(-0.51, 0.0, 0.86) * sin(wave) + vec3(0.86, 0.0, 0.51) * 0.5 * sin(wave * 1.7 + 1.0)) * size * 0.022 * force * carry;
	move.y += dot(move.xz, move.xz) / max(size, 0.5) * 0.45;         // it swings, it does not stretch
	mat3 b = mat3(MODEL_MATRIX);
	vec3 k = vec3(dot(b[0], b[0]), dot(b[1], b[1]), dot(b[2], b[2]));
	VERTEX += (transpose(b) * move) / max(k, vec3(1e-5));
	UV.x = (floor(own.y * 7.99) + clamp(UV.x, 0.01, 0.99)) / 8.0;
	tone = vec3(own.w, own.x, fract(own.x * 7.31));
	light_through = 0.6 + 0.4 * own.z;
	float dist = distance(CAMERA_POSITION_WORLD, from);
	if (dist > fade_out.y) {
		VERTEX = vec3(0.0);
	}
}

void fragment() {
	vec4 c = texture(atlas, UV, -0.6);
	vec2 size = vec2(textureSize(atlas, 0));
	vec2 dx = dFdx(UV * size);
	vec2 dy = dFdy(UV * size);
	float mip = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
	float edge = 0.42 - clamp((mip - 1.0) * 0.085, 0.0, 0.34);
	float alpha = clamp((c.a - edge) / max(fwidth(c.a), 0.10) + 0.5, 0.0, 1.0);
	alpha *= smoothstep(0.0, 0.10, down - 0.06 * fract(tone.y * 9.1 + sin(UV.x * 190.0) * 0.5));       // no straight hem at the top
	ALPHA = alpha;
	ALPHA_SCISSOR_THRESHOLD = 0.2;
	float lum = clamp(dot(c.rgb, vec3(0.3, 0.6, 0.1)) / 0.13, 0.25, 2.2);
	vec3 col = mix(moss, root, smoothstep(0.55, 0.95, tone.x)) * lum * mix(0.75, 1.12, tone.y);
	col = mix(col, vec3(dot(col, vec3(0.3, 0.6, 0.1))) * vec3(1.06, 1.04, 0.86), 0.38 * tone.z + 0.12);       // some of it is old and grey
	col *= mix(0.55, 1.1, smoothstep(0.0, 0.35, down)) * (1.0 - 0.25 * wet);
	col = mix(col, vec3(dot(col, vec3(0.3, 0.55, 0.15))) * vec3(0.40, 0.56, 0.62), 0.78 * smoothstep(210.0, 600.0, length(VERTEX)));       // see peau.gdshader
	ALBEDO = col;
	BACKLIGHT = col * vec3(0.72, 0.70, 0.42) * light_through;
	ROUGHNESS = mix(0.9, 0.45, wet);
	SPECULAR = mix(0.12, 0.4, wet);
	NORMAL = normalize(NORMAL * (FRONT_FACING ? 1.0 : 1.0) + (texture(atlas, UV + vec2(0.0015, 0.0)).a - texture(atlas, UV - vec2(0.0015, 0.0)).a) * -0.6 * TANGENT);
	AO = mix(0.5, 1.0, smoothstep(0.0, 0.4, down));
	AO_LIGHT_AFFECT = 0.3;
}
