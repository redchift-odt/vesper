shader_type spatial;
// Clear ice: bends what lies behind it, milky where it is thick or cracked, frosted rim.
// UV2.x carries the distance to the core (0 centre, 1 rim), COLOR.a the milkiness.
render_mode blend_mix, depth_draw_always, cull_back, diffuse_burley, specular_schlick_ggx;
uniform sampler2D screen : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
instance uniform float grow = 1.0;
instance uniform float fade = 1.0;
varying vec3 at;
varying float rim;
varying float crystal;

void vertex() {
	rim = UV2.x;
	crystal = UV2.y;
	// Grows outwards from the core.
	VERTEX *= vec3(1.0, smoothstep(rim * 0.8, rim * 0.8 + 0.2, grow), 1.0);
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	if (rim * 0.8 > grow) {
		discard;
	}
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec2 p = abs(n.y) > 0.6 ? at.xz : (abs(n.x) > abs(n.z) ? at.zy : at.xy);
	float cloud = texture(noise, p * 0.23).r;
	float fine = texture(noise, p * 1.10 + 0.3).r;
	float vein = smoothstep(0.035, 0.0, abs(texture(noise, p * 0.36 + 0.7).r - 0.5));
	float milk = clamp(COLOR.a * smoothstep(0.42, 0.80, cloud) * 0.8 + vein * 0.22 * cloud + smoothstep(0.82, 1.0, rim) * 0.45 * fine * 1.6, 0.0, 0.85);
	milk = mix(milk, 0.34 + 0.42 * fine * cloud + COLOR.a * 0.4, crystal);
	float edge = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	vec2 bend = NORMAL.xy * 0.035 + (fine - 0.5) * 0.02;
	vec3 behind = textureLod(screen, SCREEN_UV - bend, 1.0 + milk * 3.0).rgb;
	vec3 tint = vec3(0.52, 0.72, 0.78);
	ALBEDO = mix(vec3(0.03, 0.055, 0.065), mix(vec3(0.27, 0.33, 0.35), vec3(0.36, 0.48, 0.54), crystal), milk) * COLOR.rgb;
	EMISSION = behind * tint * (1.0 - milk) * (1.0 - edge) * 0.70;
	ROUGHNESS = mix(0.16, 0.55, clamp(milk * 0.7 + fine * 0.3, 0.0, 1.0));
	SPECULAR = mix(0.17, 0.5, crystal);      // keeps the grazing sky from bleaching the sheet
	// The sheet thins out into frost instead of ending on a cut edge.
	ALPHA = fade * smoothstep(0.0, 0.12, grow) * smoothstep(1.0, 0.80, rim + (0.5 - fine) * 0.35);
}
