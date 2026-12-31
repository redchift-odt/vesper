shader_type spatial;
render_mode diffuse_burley, specular_disabled, depth_draw_opaque;
// Short moss and velvet: the hide drawn again a few times, each copy a little further out,
// keeping only the strands tall enough to reach it. Follows the baked maps of the hide.
uniform sampler2D color_map : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D shell_map : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float layer = 0.5;          // 0..1 height of this copy
uniform float length_m = 0.05;
uniform float density = 16.0;       // tiles of shell_map over the atlas
uniform float droop = 0.5;
uniform float breath = 0.0;
uniform vec3 tint : source_color = vec3(1.0);
uniform vec3 tip : source_color = vec3(0.42, 0.45, 0.2);
uniform float dead = 0.0;
uniform float flash = 0.0;

void vertex() {
	float h = length_m * layer * COLOR.r;
	VERTEX += NORMAL * (h + breath * COLOR.a) + vec3(0.0, -1.0, 0.0) * droop * h * layer;
	VERTEX.x += sin(TIME * 1.3 + VERTEX.z * 2.0) * 0.12 * h * layer;
}

void fragment() {
	vec3 s = texture(shell_map, UV * density).rgb;
	float patchy = texture(shell_map, UV * density * 0.13).r;
	float tall = s.r * smoothstep(0.12, 0.5, COLOR.r) * (0.55 + 0.6 * patchy);
	float w = 1.0 - layer * 0.85;
	if (layer > tall || s.g < 1.0 - w || COLOR.r < 0.08) {
		discard;
	}
	vec3 col = texture(color_map, UV).rgb * tint;
	// old cushions brown and dull, young ones green: never one flat lawn
	float age = texture(shell_map, UV * density * 0.045 + 0.37).r * 0.6 + texture(shell_map, UV * density * 0.17).r * 0.4;
	col *= mix(vec3(0.92, 0.72, 0.52), vec3(0.74, 0.80, 0.70), smoothstep(0.30, 0.62, age));
	col = mix(col * 0.55, mix(col * 1.25, tip, 0.30 * s.b), layer * 0.8 + 0.2);
	col = mix(col, vec3(0.30, 0.25, 0.13), dead * 0.5);
	ALBEDO = col;
	NORMAL_MAP = mix(vec3(0.5, 0.5, 1.0), texture(normal_map, UV).xyz, 0.6);
	BACKLIGHT = col * 0.22 * layer;
	ROUGHNESS = 0.95;
	AO = mix(0.45, 1.0, layer);
	AO_LIGHT_AFFECT = 0.5;
	EMISSION = vec3(1.0, 0.9, 0.75) * flash * 0.12;
}
