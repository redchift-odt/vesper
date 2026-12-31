shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// An eye of the Berce-Colline: a deep brown pool with a wide level pupil, a wet film, and its two lids drawn
// on the same ball (they swell out of it and close). Front of the ball = +z, up = +y.
#include "res://friches/noise.gdshaderinc"
global uniform float night;
uniform sampler2D skin : source_color, filter_linear_mipmap, repeat_enable;
uniform float shut = 0.0;            // 0 wide open, 1 asleep
uniform vec2 gaze = vec2(0.0);       // radians, right and up
uniform float wide = 0.5;            // pupil
varying vec3 p;
varying float lid;

float lids(vec3 q) {
	// Height of the look on the ball, against the edge of each lid.
	float up = atan(q.y, max(sqrt(max(q.z, 0.0) * max(q.z, 0.0) + 0.45 * q.x * q.x), 0.001)) + 0.06 * abs(q.x);
	float top = mix(0.50, -0.36, shut) - 0.10 * q.x * q.x;
	float low = mix(-0.66, -0.40, shut);
	return max(smoothstep(top - 0.02, top + 0.05, up), smoothstep(low + 0.02, low - 0.05, up));
}

void vertex() {
	p = normalize(VERTEX);
	lid = lids(p);
	VERTEX *= 1.0 + 0.055 * lid;
}

void fragment() {
	vec3 q = normalize(p);
	float l = lids(q);
	// The look turns the drawing, not the ball.
	vec3 g = q;
	float cx = cos(gaze.x);
	float sx = sin(gaze.x);
	g.xz = vec2(cx * g.x - sx * g.z, sx * g.x + cx * g.z);
	float cy = cos(gaze.y);
	float sy = sin(gaze.y);
	g.yz = vec2(cy * g.y - sy * g.z, sy * g.y + cy * g.z);
	float r = acos(clamp(g.z, -1.0, 1.0));
	float a = atan(g.y, g.x);
	float iris = 1.0 - smoothstep(0.86, 0.98, r);
	float fibre = vnoise(vec2(a * 9.0, r * 5.0)) * 0.6 + vnoise(vec2(a * 26.0, r * 9.0)) * 0.4;
	vec3 amber = mix(vec3(0.052, 0.024, 0.008), vec3(0.215, 0.105, 0.030), smoothstep(0.30, 0.80, r) * smoothstep(0.75, -0.55, g.y));      // the light gathers at the bottom
	amber = mix(amber, vec3(0.13, 0.115, 0.045), smoothstep(0.45, 0.75, fibre) * 0.35) * (0.75 + 0.5 * fibre);
	amber *= 1.0 - 0.80 * smoothstep(0.78, 0.94, r);
	// A lying pupil with round ends, like those of goats and of toads.
	vec2 e = vec2(max(abs(g.x) - mix(0.14, 0.20, wide), 0.0), g.y);
	float hole = 1.0 - smoothstep(0.0, 0.09, length(e) - mix(0.12, 0.30, wide));
	vec3 col = mix(vec3(0.030, 0.022, 0.016), amber, iris);
	col = mix(col, vec3(0.004), hole);
	vec3 hide = texture(skin, p.xy * 0.45).rgb * vec3(0.50, 0.50, 0.43);
	hide *= 0.86 + 0.16 * sin(p.y * 24.0 + p.x * p.x * 5.0 + 2.5 * vnoise(p.xy * 5.0)) + 0.18 * (vnoise(p.xy * vec2(4.0, 13.0)) - 0.5);
	ALBEDO = mix(col, hide, l);
	ROUGHNESS = mix(0.035, 0.8, l);
	SPECULAR = mix(0.75, 0.2, l);
	CLEARCOAT = 1.0 - l;
	CLEARCOAT_ROUGHNESS = 0.02;
	// A little of the light goes round in the pool and comes out on the other side.
	EMISSION = amber * iris * (1.0 - hole) * (1.0 - l) * mix(0.10, 0.55, night);
	float brim = smoothstep(0.0, 0.6, l) * (1.0 - smoothstep(0.6, 1.0, l));
	AO = 1.0 - 0.6 * brim;
}
