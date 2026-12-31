shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, shadows_disabled;
// Stained glass left in its leads. COLOR.rgb is the tint of the piece, a its random number. The light that
// comes through is the sky seen from behind, and the sun when it stands on the other side.
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform vec3 to_sun = vec3(0.0, 1.0, 0.0);
uniform float sun_power = 1.0;           // 0 at night
uniform float sky_power = 1.0;
varying vec3 wn;
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec3 to_eye = normalize(CAMERA_POSITION_WORLD - wp);
	float side = dot(wn, to_eye) > 0.0 ? 1.0 : -1.0;
	// Is the sun behind the window, for this eye?
	float behind = smoothstep(-0.02, 0.25, -dot(wn * side, to_sun));
	vec4 fine = texture(weather, UV * 1.7 + COLOR.a * 3.0);
	vec4 broad = texture(weather, UV * 0.23 + 0.4);
	float streak = mix(0.72, 1.12, fine.r) * mix(0.55, 1.05, smoothstep(0.25, 0.6, broad.g));
	vec3 tint = pow(COLOR.rgb, vec3(1.25));
	// Looking towards the sun through the pane.
	float halo = pow(max(dot(-to_eye, to_sun), 0.0), 6.0);
	vec3 light = tint * streak * (0.55 * sky_power + sun_power * behind * (1.5 + 2.6 * halo));
	ALBEDO = tint * 0.10;
	EMISSION = light;
	NORMAL = normalize((FRONT_FACING ? NORMAL : -NORMAL) + TANGENT * (fine.g - 0.5) * 0.12 + BINORMAL * (fine.b - 0.5) * 0.12);
	ROUGHNESS = 0.12 + 0.35 * fine.a;
	SPECULAR = 0.6;
}
