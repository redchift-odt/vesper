shader_type spatial;
render_mode blend_mul, unshaded, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Colour of a stained window laid on the floor or on a wall: each vertex slides along the sunbeam to
// the plane it hits. The sun itself is already there (the glass casts no shadow): it is only tinted.
uniform vec3 to_sun = vec3(0.0, 1.0, 0.0);
uniform float strength = 1.0;
uniform float depth = 0.85;
instance uniform vec4 plane = vec4(0.0, 1.0, 0.0, 0.0);      // world: normal, distance
instance uniform vec4 low = vec4(-1000.0);                    // box kept (world)
instance uniform vec4 high = vec4(1000.0);
varying vec3 wp;
varying float hit;

void vertex() {
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float run = dot(plane.xyz, to_sun);
	float gap = dot(plane.xyz, p) - plane.w;
	hit = run > 0.03 && gap > 0.0 ? 1.0 : 0.0;
	wp = p - to_sun * gap / max(run, 0.03) + plane.xyz * 0.012;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(wp, 1.0);
}

void fragment() {
	if (hit < 0.999 || any(lessThan(wp, low.xyz)) || any(greaterThan(wp, high.xyz))) {
		discard;
	}
	vec3 tint = pow(COLOR.rgb, vec3(0.9));
	tint = tint / max(max(tint.r, tint.g), max(tint.b, 0.05)) * 1.35;       // saturated, never dim
	ALBEDO = mix(vec3(1.0), tint, depth * strength);
}
