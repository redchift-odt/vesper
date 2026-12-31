shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Water lilies: waxy pads veined from their stalk, petals the light goes through.
// COLOR.rgb = colour (linear), a = 1 on a petal. UV of a pad: x turn (0..1), y distance to the stalk (0..1).
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
global uniform float wind;
uniform float grown = 1.0;                // 0: under the water, 1: all open. INSTANCE_CUSTOM.r: its turn
varying vec3 wp;

void vertex() {
	float turn = INSTANCE_CUSTOM.r * 0.8;
	float big = smoothstep(turn, turn + 0.2, grown);
	VERTEX *= vec3(big, big * big, big);
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	// They ride the ripples.
	VERTEX.y += (sin(TIME * 0.9 + wp.x * 1.7 + wp.z * 1.1) * 0.006 + sin(TIME * 1.7 - wp.x * 2.3 + wp.z * 2.9) * 0.003) * (0.4 + wind);
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec4 spots = texture(weather, wp.xz * 0.83);
	vec4 fine = texture(weather, wp.xz * 3.1);
	vec3 col = COLOR.rgb;
	float petal = step(0.5, COLOR.a);
	if (petal < 0.5) {
		float turn = UV.x * 17.0;
		float vein = abs(fract(turn) - 0.5) * 2.0;
		float fork = abs(fract(turn * 2.0 + 0.5) - 0.5) * 2.0;
		float sharp = max(fwidth(turn) * 2.5, 0.05);
		float line = smoothstep(1.0 - sharp - 0.06, 1.0, vein) + 0.6 * smoothstep(1.0 - sharp * 2.0 - 0.08, 1.0, fork) * smoothstep(0.45, 0.7, UV.y);
		col *= mix(0.72, 1.22, spots.r * 0.5 + fine.b * 0.5);
		col = mix(col, col * vec3(1.5, 1.4, 1.2) + 0.012, clamp(line, 0.0, 1.0) * 0.45);
		// Eaten, brown along the rim.
		float old = smoothstep(0.52, 0.80, spots.b * 0.6 + fine.r * 0.35 + 0.22 * smoothstep(0.6, 1.0, UV.y));
		col = mix(col, vec3(0.19, 0.105, 0.028), old * 0.75);
		if (!FRONT_FACING) {
			col = vec3(0.20, 0.045, 0.050);
		}
		col *= 0.72;
		ROUGHNESS = mix(0.46, 0.72, fine.g);
		SPECULAR = 0.32;
		BACKLIGHT = col * vec3(1.1, 1.3, 0.5) * 0.5;
	} else {
		col *= mix(0.60, 0.68, fine.g);
		ROUGHNESS = 0.7;
		SPECULAR = 0.2;
		BACKLIGHT = col * vec3(1.0, 0.92, 0.80) * 0.65;
	}
	ALBEDO = col;
	NORMAL = normalize(FRONT_FACING ? NORMAL : -NORMAL);
}
