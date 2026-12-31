shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Stained glass carried from the ruined church: it glows on the side away from the light, day and night.
// Alpha of the picture = 0 on the lead.
global uniform float night;
uniform float lit = 0.0;
uniform sampler2D picture : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;

void fragment() {
	vec4 c = texture(picture, UV);
	vec2 w = texture(weather, UV * 3.0).rb - 0.5;
	bool outside = FRONT_FACING;
	vec3 through = c.rgb * c.rgb * (outside ? mix(0.10, 2.4, lit) : mix(1.9, 0.10, night));
	ALBEDO = mix(vec3(0.05), c.rgb * 0.22, c.a);
	EMISSION = through * c.a;
	METALLIC = 0.0;
	ROUGHNESS = mix(0.6, 0.12, c.a);
	SPECULAR = 0.7;
	NORMAL = normalize((outside ? NORMAL : -NORMAL) + TANGENT * w.x * 0.22 * c.a + BINORMAL * w.y * 0.22 * c.a);
}
