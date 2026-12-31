shader_type spatial;
render_mode cull_back;
// Plates of amber: warm depth, clouds, and in each one a small thing that stopped moving long ago.
#include "res://friches/plus/peche/nage.gdshaderinc"

void vertex() {
	obj = VERTEX;
	VERTEX = bend(VERTEX, 0.0);
}

void fragment() {
	vec3 way = normalize(VIEW);
	vec2 p = UV + (NORMAL.xy - way.xy) * 0.10;        // seen through some thickness
	float id = UV2.x;
	float h = hash(vec2(id, 2.3));
	float c = cloud(p * 5.0 + id * 3.0);
	float fres = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	vec3 deep = vec3(0.30, 0.075, 0.008);
	vec3 pale = vec3(0.98, 0.52, 0.10);
	vec3 col = mix(deep, pale, clamp(0.25 + 0.75 * c + 0.35 * fres - 0.25 * length(p), 0.0, 1.0));
	// The insect: a body in two parts, six legs, two wings.
	vec2 q = (p - vec2(0.06, 0.0)) * 5.2;
	q = mat2(vec2(cos(h * 6.3), sin(h * 6.3)), vec2(-sin(h * 6.3), cos(h * 6.3))) * q;
	float bug = smoothstep(0.26, 0.20, length(q * vec2(0.62, 1.7))) + smoothstep(0.17, 0.12, length(q - vec2(0.42, 0.0)));
	float legs = smoothstep(0.05, 0.02, abs(abs(q.y) - 0.18 - 0.35 * abs(fract(q.x * 2.4 + 0.5) - 0.5))) * step(abs(q.x), 0.34) * step(abs(q.y), 0.42);
	float wings = smoothstep(0.03, 0.0, abs(length((vec2(q.x + 0.12, abs(q.y) - 0.24)) * vec2(0.8, 1.9)) - 0.34));
	float inside = clamp(bug + legs * 0.8 + wings * 0.35, 0.0, 1.0) * step(0.30, h);
	col = mix(col, vec3(0.045, 0.016, 0.006), inside * 0.86);
	float rim = smoothstep(0.02, -0.06, UV2.y);
	col = mix(col, vec3(0.16, 0.10, 0.06), rim);
	ALBEDO = col;
	ROUGHNESS = mix(0.09, 0.5, rim);
	SPECULAR = 0.6;
	CLEARCOAT = 0.8;
	CLEARCOAT_ROUGHNESS = 0.05;
	BACKLIGHT = pale * 0.6;
	EMISSION = col * mix(0.42, 0.05, night) * (1.0 - rim) * (0.6 + 0.6 * fres) * gleam + col * fill();
}
