shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Old painted metal: flaking paint over rust. INSTANCE_CUSTOM: r = corrugation (rolling
// shutters, AC grilles), g = railing cut-out (balusters every 14 cm), b > 0 = paint hue.
#include "res://friches/noise.gdshaderinc"
uniform vec3 rust_a : source_color = vec3(0.26, 0.15, 0.09);
uniform vec3 rust_b : source_color = vec3(0.46, 0.27, 0.14);
uniform vec3 paint_col : source_color = vec3(0.24, 0.30, 0.27);

varying vec3 wp;
varying vec3 lp;
varying vec3 scl;
varying vec4 info;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	lp = VERTEX;
	scl = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	info = INSTANCE_CUSTOM;
}

void fragment() {
	vec3 m = lp * scl;
	if (info.g > 0.5) {
		// Railing: keep the top and bottom rails and thin bars.
		float h = (lp.y + 0.5) * scl.y;
		float bar = abs(fract(m.x / 0.14) - 0.5);
		if (h > 0.08 && h < scl.y - 0.07 && bar > 0.12) {
			discard;
		}
	}
	// Muted shutter and railing paints: sage, teal, ochre, oxblood, slate.
	int pick = int(info.b * 5.0);
	vec3 paint = paint_col;
	if (info.b > 0.0) {
		paint = pick == 0 ? vec3(0.42, 0.5, 0.4) : pick == 1 ? vec3(0.22, 0.4, 0.42) : pick == 2 ? vec3(0.62, 0.5, 0.26) : pick == 3 ? vec3(0.44, 0.18, 0.15) : vec3(0.36, 0.4, 0.46);
	}
	paint *= 0.8;
	float flake = fbm2(wp.xy * 2.1 + wp.zy * 2.1);
	float rusty = smoothstep(0.42, 0.62, flake + (1.0 - smoothstep(0.0, 1.5, (lp.y + 0.5) * scl.y)) * 0.15);
	vec3 rust = mix(rust_a, rust_b, vnoise(wp.xz * 7.0 + wp.yy * 5.0));
	vec3 col = mix(paint, rust, rusty);
	vec3 n = NORMAL;
	if (info.r > 0.0) {
		float rib = sin(m.y * 40.0 * info.r);
		col *= 0.85 + 0.15 * rib;
		n = normalize(n + (VIEW_MATRIX * vec4(0.0, rib * 0.35, 0.0, 0.0)).xyz);
	}
	ALBEDO = col;
	ROUGHNESS = mix(0.5, 0.85, rusty);
	METALLIC = mix(0.35, 0.15, rusty);
	NORMAL = n;
}
