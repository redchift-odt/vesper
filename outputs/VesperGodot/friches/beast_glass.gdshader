shader_type spatial;
render_mode cull_back, diffuse_burley, specular_schlick_ggx, depth_draw_opaque;
// Thick bottle glass of the Verrelame: what lies behind is bent and tinted, edges stay clear,
// inner cracks catch the light. charge: the blades light up before a volley. COLOR.r unused.
#include "res://friches/beast_noise.gdshaderinc"
uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform vec3 deep : source_color = vec3(0.16, 0.30, 0.27);
uniform vec3 clear : source_color = vec3(0.70, 0.86, 0.78);
uniform vec3 glow_color : source_color = vec3(0.55, 0.95, 0.85);
uniform float clarity = 0.65;
uniform float bend = 0.05;
uniform float charge = 0.0;
uniform float rage = 0.0;
uniform float flash = 0.0;
uniform float dead = 0.0;
uniform vec3 ember : source_color = vec3(1.0, 0.28, 0.05);
uniform float ember_level = 0.0;     // slag glass still hot at its foot
uniform float quench = 0.0;
uniform float night = 0.0;           // moonlight kept in the blades: edges and cracks shine softly
varying vec3 local;

void vertex() {
	local = vec3(UV * vec2(3.0, 5.0), COLOR.g);
}

void fragment() {
	float f = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.4);
	float haze = bn_fbm2(local.xy * 1.7);
	float crack = smoothstep(0.03, 0.0, abs(bn_fbm2(local.xy * vec2(1.3, 0.8) + 7.0) - 0.5));
	vec2 uv = SCREEN_UV + NORMAL.xy * bend * vec2(1.0, -1.0);
	vec3 back = textureLod(screen, uv, 1.5 + haze * 2.0).rgb;
	vec3 glass = back * mix(deep * 1.6, clear, 0.35 + 0.45 * f) * clarity;
	float along = 1.0 - UV.y;
	ALBEDO = mix(deep * 0.55, clear * 0.55, clamp(f * 0.6 + crack * 0.8 + smoothstep(0.6, 1.0, along) * 0.2, 0.0, 1.0));
	METALLIC = 0.0;
	ROUGHNESS = 0.17 + 0.16 * haze + crack * 0.3;
	SPECULAR = 0.55;
	float hot = charge * (0.35 + 0.65 * smoothstep(0.1, 1.0, along)) + rage * (0.25 + 0.2 * sin(TIME * 5.0 + local.x));
	float moon = night * (0.10 + 0.95 * f + 0.55 * crack + 0.45 * smoothstep(0.55, 1.0, along)) * (0.85 + 0.15 * sin(TIME * 0.8 + local.z * 5.0 + local.y));
	EMISSION = glow_color * vec3(0.42, 0.62, 0.70) * moon * (1.0 - dead) + glass * (1.0 - 0.35 * f) * (1.0 - dead * 0.3) + glow_color * (hot * (0.5 + f) * 1.6 * (1.0 - dead)) + vec3(1.0, 0.95, 0.85) * flash * 0.35
		+ ember * ember_level * (1.0 + rage * 0.9 + charge * 0.8) * smoothstep(0.62 + 0.3 * rage, 0.0, along + 0.25 * haze) * (0.8 + 0.2 * sin(TIME * (2.2 + 3.5 * rage))) * (1.0 - quench * 0.85) * (1.0 - dead);
}
