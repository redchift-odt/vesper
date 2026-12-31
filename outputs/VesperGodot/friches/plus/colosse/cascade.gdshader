shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, diffuse_burley, specular_schlick_ggx;
// The thread of water that leaves the pond. UV: x across in metres, y = time of fall x 6: the drops speed up by
// themselves. COLOR: r side, g sheet, b 0 at the lip .. 1 at the foot. Down there it is only a veil of rain.
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
global uniform float wind;
uniform vec3 trail = vec3(0.0);           // metres left behind at the foot, in the coordinates of the body
varying float drop;
varying float side;
varying float sheet;

void vertex() {
	drop = COLOR.b;
	side = COLOR.r;
	sheet = COLOR.g;
	float t = TIME;
	float late = drop * drop;
	VERTEX += trail * late;
	VERTEX.z += (sin(t * 0.7 - drop * 5.0) * 0.5 + sin(t * 1.9 - drop * 9.0) * 0.18) * late * mix(0.5, 2.5, wind);
	VERTEX.x += sin(t * 1.1 - drop * 6.0 + 2.0) * 0.4 * late * mix(0.5, 2.0, wind);
}

void fragment() {
	float y = UV.y - TIME * 6.0;
	float threads = texture(weather, vec2(UV.x * 0.50 + sheet * 0.3, y * 0.040)).r;
	float curds = texture(weather, vec2(UV.x * 1.1 + 0.37, y * 0.10)).g;
	float beads = texture(weather, vec2(UV.x * 2.3 + 0.11, y * 0.26)).b;
	float mist = texture(weather, vec2(UV.x * 4.1 + 0.53, y * 0.37)).a;
	float body = threads * 0.55 + curds * 0.45 + beads * 0.30 + (mist - 0.5) * 0.35;
	float gaps = smoothstep(0.42 + 0.30 * drop, 1.02, body);
	float edge = smoothstep(0.0, 0.32, side) * smoothstep(1.0, 0.68, side);
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth_tex, SCREEN_UV).r, 1.0);
	float soft = clamp((VERTEX.z - v.z / v.w) * 0.9, 0.0, 1.0);
	float haze = 0.10 * smoothstep(0.35, 1.0, drop) * (0.6 + 0.8 * threads);
	ALBEDO = mix(vec3(0.42, 0.50, 0.50), vec3(0.62, 0.68, 0.70), clamp(body, 0.0, 1.0));
	ALPHA = clamp((gaps * mix(0.72, 0.26, smoothstep(0.05, 0.8, drop)) + haze) * edge * soft, 0.0, 1.0);
	BACKLIGHT = vec3(0.35, 0.38, 0.38);
	ROUGHNESS = 0.5;
	SPECULAR = 0.4;
}
