shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;
// Scanned plants growing on the creatures (ferns, sorrel, periwinkle, blossoms).
// COLOR.r = bend weight, COLOR.g = random. wither: dry, thinned foliage.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D atlas_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float saturation = 0.72;
uniform float translucency = 0.55;
uniform float sway = 0.03;
uniform vec3 inertia = vec3(0.0);
uniform float wither = 0.0;
uniform float cut = 1.0;             // blossoms beyond this share of the antler are gone (COLOR.b)
uniform float flash = 0.0;

void vertex() {
	float ph = COLOR.g * 6.28 + VERTEX.x + VERTEX.z;
	VERTEX += COLOR.r * (sway * vec3(sin(TIME * 1.4 + ph), 0.25 * sin(TIME * 2.1 + ph), cos(TIME * 1.05 + ph)) + inertia);
}

void fragment() {
	vec4 t = texture(atlas, UV);
	float lod = max(textureQueryLod(atlas, UV).x, 0.0);
	float a = t.a * (1.0 + 0.22 * lod);
	if (COLOR.g < wither * 0.7 || (cut < 1.0 && COLOR.b > cut)) {
		discard;
	}
	vec3 col = t.rgb * tint * mix(0.82, 1.15, COLOR.g);
	float l = dot(col, vec3(0.299, 0.587, 0.114));
	col = mix(vec3(l), col, saturation);
	col = mix(col, vec3(0.34, 0.25, 0.14) * (0.5 + l * 2.0), wither * 0.85);
	ALBEDO = col;
	ALPHA = clamp(a, 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.45;
	ALPHA_ANTIALIASING_EDGE = 0.25;
	ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(atlas, 0));
	NORMAL_MAP = texture(atlas_normal, UV).xyz;
	BACKLIGHT = col * translucency;
	ROUGHNESS = 0.72;
	SPECULAR = 0.3;
	EMISSION = vec3(1.0, 0.9, 0.75) * flash * 0.1;
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
