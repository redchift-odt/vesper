shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Field stones laid dry a long time ago (remains.gd): the scanned cobbles of the ground stood upright, read along
// the axes of the wall so that they run on from one block to the next; moss on what faces the sky and at the foot.
#include "res://friches/noise.gdshaderinc"
global uniform float wet;
uniform sampler2DArray skin : source_color, filter_linear_mipmap_anisotropic, repeat_enable;     // colour, height (terrain.gd)
uniform sampler2DArray skin_n : filter_linear_mipmap_anisotropic, repeat_enable;                 // normal xy, roughness
varying vec3 q;
varying vec3 wp;
varying vec3 wn;
varying flat vec3 ax;
varying flat vec3 az;
varying float foot;

void vertex() {
	mat3 m = mat3(normalize(MODEL_MATRIX[0].xyz), normalize(MODEL_MATRIX[1].xyz), normalize(MODEL_MATRIX[2].xyz));
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = m * NORMAL;
	q = wp * m;
	ax = m[0];
	az = m[2];
	foot = wp.y - INSTANCE_CUSTOM.a;          // height above the ground at the foot of the wall
	COLOR.rgb = INSTANCE_CUSTOM.rgb;
}

void fragment() {
	vec3 n = normalize(wn);
	float side = abs(dot(n, ax));
	vec2 uv;
	vec3 u_way;
	vec3 v_way;
	if (abs(n.y) > 0.7) {
		uv = q.xz;
		u_way = ax;
		v_way = az;
	} else if (side > 0.7) {
		uv = q.zy;
		u_way = az;
		v_way = vec3(0.0, 1.0, 0.0);
	} else {
		uv = q.xy;
		u_way = ax;
		v_way = vec3(0.0, 1.0, 0.0);
	}
	vec4 a = texture(skin, vec3(uv / 2.1, 3.0));
	vec3 b = texture(skin_n, vec3(uv / 2.1, 3.0)).rgb;
	float macro = fbm2(uv * 0.35 + 7.0);
	vec3 col = a.rgb * COLOR.rgb * (0.7 + 0.65 * macro);
	col = mix(vec3(dot(col, vec3(0.3, 0.6, 0.1))), col, 0.22) * vec3(1.75, 1.70, 1.56);          // pale limestone, not brick
	col *= mix(0.45, 1.0, smoothstep(0.2, 0.5, a.a));                 // the joints lost their mortar
	float rough = b.b;
	// Streaks under the crown, damp and algae near the ground.
	col *= 1.0 - 0.35 * (1.0 - smoothstep(0.0, 1.3, foot + macro)) - 0.2 * smoothstep(0.5, 0.75, vnoise(vec2(uv.x * 2.6, uv.y * 0.3)));
	float lichen = smoothstep(0.62, 0.72, vnoise(uv * 2.3) * 0.5 + vnoise(uv * 9.0) * 0.5);
	col = mix(col, vec3(0.20, 0.205, 0.15), lichen * 0.4);
	vec4 m = texture(skin, vec3(uv / 1.6 + 3.0, 8.0));
	float green = smoothstep(0.5, 0.72, macro * 0.7 + (1.0 - a.a) * 0.22 + max(n.y, 0.0) * 0.55 + (1.0 - smoothstep(0.0, 1.6, foot)) * 0.22);
	col = mix(col, m.rgb * vec3(0.75, 0.95, 0.6), green * 0.85);
	vec2 s = (b.rg * 2.0 - 1.0) * vec2(1.0, 1.0) * (1.0 - green * 0.6);
	col *= mix(1.0, mix(0.62, 0.85, green), wet);
	ALBEDO = col;
	ROUGHNESS = mix(rough, 0.45, wet * 0.6);
	SPECULAR = 0.3;
	AO = mix(1.0, smoothstep(0.0, 0.5, a.a), 0.5);
	AO_LIGHT_AFFECT = 0.25;
	NORMAL = normalize((VIEW_MATRIX * vec4(n + (u_way * s.x + v_way * s.y) * 0.9, 0.0)).xyz);
}
