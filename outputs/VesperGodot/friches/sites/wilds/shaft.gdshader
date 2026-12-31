shader_type spatial;
render_mode blend_add, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Coloured air behind a stained window: copies of the window slid along the beam, each one very faint.
// UV2.x is the share of the way (0 at the window, 1 at the floor), COLOR.rgb the tint of the piece.
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform vec3 to_sun = vec3(0.0, 1.0, 0.0);
uniform float strength = 1.0;
uniform float reach = 11.0;
varying vec3 wp;
varying float along;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz - to_sun * UV2.x * reach;
	along = UV2.x;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(wp, 1.0);
}

void fragment() {
	float d = distance(wp, CAMERA_POSITION_WORLD);
	float mote = texture(weather, wp.xy * 0.23 + wp.z * vec2(0.11, 0.17) + TIME * vec2(0.004, -0.006)).b;
	float k = smoothstep(0.0, 0.05, along) * pow(1.0 - along, 1.6) * smoothstep(0.6, 2.6, d);
	ALBEDO = COLOR.rgb * COLOR.rgb * k * mix(0.35, 1.4, smoothstep(0.3, 0.75, mote)) * 0.055 * strength;
}
