shader_type spatial;
// Living vines: each stem unrolls along its length (CUSTOM0 = centre line, position on the
// stem), leaves open once the stem has reached them, everything dries and sinks at the end.
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
uniform sampler2D grain : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D relief : hint_normal, repeat_enable, filter_linear_mipmap;
instance uniform float grow = 1.0;
instance uniform float wilt = 0.0;
varying float leaf;

void vertex() {
	vec3 centre = CUSTOM0.xyz;
	float along = CUSTOM0.w;
	leaf = UV2.x;
	float k = smoothstep(0.0, 0.2 + 0.15 * leaf, grow * 1.35 - along);
	VERTEX = mix(centre, VERTEX, k);
	vec3 world = (MODEL_MATRIX * vec4(centre, 1.0)).xyz;
	VERTEX.xz += vec2(sin(TIME * 1.6 + world.x), cos(TIME * 1.3 + world.z)) * 0.012 * centre.y * (1.0 + leaf);
	VERTEX.y *= 1.0 - 0.85 * wilt;
}

void fragment() {
	vec3 g = texture(grain, UV * vec2(1.0, 0.35)).rgb;
	float l = dot(g, vec3(0.3, 0.5, 0.2));
	vec3 tone = pow(max(COLOR.rgb, vec3(0.001)), vec3(1.9));
	vec3 c = tone * mix(0.35 + 3.4 * l, 0.8 + 0.4 * UV.y, leaf);
	ALBEDO = mix(c, vec3(0.20, 0.15, 0.08) * (0.6 + l), wilt * 0.8);
	if (leaf < 0.5) {
		NORMAL_MAP = texture(relief, UV * vec2(1.0, 0.35)).rgb;
		NORMAL_MAP_DEPTH = 1.2;
	}
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
	BACKLIGHT = tone * leaf * 0.55 * (1.0 - wilt);
	ROUGHNESS = mix(0.82, 0.5, leaf);
	SPECULAR = 0.35;
}
