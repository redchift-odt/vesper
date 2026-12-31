shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_front, shadows_disabled, fog_disabled;
// A rainbow, where it stands: forty-two degrees around the point opposite to the sun, seen through the
// drops that fall inside this mesh.
uniform vec3 to_sun = vec3(0.0, 1.0, 0.0);
uniform float force = 0.0;
uniform vec2 levels = vec2(0.0, 14.0);      // world heights between which the drops hang
varying vec3 wp;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

vec3 hue(float x) {
	return clamp(vec3(1.5 - abs(x - 0.92) * 4.2, 1.35 - abs(x - 0.55) * 4.4, 1.35 - abs(x - 0.20) * 4.0), 0.0, 1.0);
}

void fragment() {
	vec3 way = normalize(wp - CAMERA_POSITION_WORLD);
	float a = degrees(acos(clamp(dot(way, -to_sun), -1.0, 1.0)));
	float first = smoothstep(39.4, 40.4, a) * smoothstep(42.9, 41.9, a);
	vec3 col = hue((a - 39.6) / 3.1) * first;
	// The pale second one, upside down.
	float second = smoothstep(50.2, 51.4, a) * smoothstep(54.4, 53.2, a);
	col += hue(1.0 - (a - 50.4) / 3.8) * second * 0.28;
	col += vec3(0.05) * smoothstep(42.0, 30.0, a);
	float edge = smoothstep(levels.x, levels.x + 1.5, wp.y) * smoothstep(levels.y, levels.y - 3.0, wp.y);
	ALBEDO = col * force * edge;
}
