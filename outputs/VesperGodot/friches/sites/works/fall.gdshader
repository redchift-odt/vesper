shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, diffuse_burley, specular_schlick_ggx;
// Falling water (surface "fall" of the works models). UV: x across in metres, y = time of fall x 6, so that the
// drops accelerate by themselves. COLOR.b: 0 at the lip or in the channel, 1 at the foot.
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;
uniform float front = 1.0;              // a jet that is being opened stops here, shut it leaves from there (sites/barrage.gd)
uniform float tail = 0.0;
varying float drop;

void vertex() {
	drop = COLOR.b;
	float t = TIME;
	VERTEX += NORMAL * (sin(UV.y * 1.7 - t * 9.0 + UV.x * 2.0) * 0.05 + sin(UV.y * 4.1 - t * 21.0) * 0.02) * drop;
}

void fragment() {
	float t = TIME;
	float y = UV.y - t * mix(1.6, 6.0, smoothstep(0.0, 0.06, drop));
	float threads = texture(weather, vec2(UV.x * 0.55, y * 0.045)).r;
	float curds = texture(weather, vec2(UV.x * 1.3 + 0.37, y * 0.13)).g;
	float beads = texture(weather, vec2(UV.x * 2.6 + 0.11, y * 0.31)).b;
	float mist = texture(weather, vec2(UV.x * 5.1 + 0.53, y * 0.42)).a;
	float body = mix(0.62, threads * 0.50 + curds * 0.50 + beads * 0.35 + (mist - 0.5) * 0.35, smoothstep(0.0, 0.25, drop));
	float gaps = smoothstep(0.30 + 0.30 * drop, 0.92 + 0.12 * drop, body + 0.18 * (1.0 - drop));
	float edge = smoothstep(0.0, 0.22, UV.x - floor(UV.x / 3.7) * 3.7 + 0.2);
	// Soft where it meets rock or river.
	vec4 v = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, texture(depth_tex, SCREEN_UV).r, 1.0);
	float soft = clamp((VERTEX.z - v.z / v.w) * 2.2, 0.0, 1.0);
	float white = smoothstep(0.0, 0.25, drop);
	ALBEDO = mix(vec3(0.14, 0.21, 0.20), vec3(0.50, 0.56, 0.58), clamp(white * (0.15 + body * 0.95), 0.0, 1.0));
	float ends = (1.0 - smoothstep(front * 1.08 - 0.08, front * 1.08, drop)) * smoothstep(tail * 1.08 - 0.08, tail * 1.08, drop + 0.08 * step(tail, 0.0));
	ALPHA = clamp(gaps * mix(0.72, 0.80, white) * edge * soft * ends, 0.0, 1.0);
	ROUGHNESS = mix(0.06, 0.55, white);
	SPECULAR = 0.5;
	BACKLIGHT = vec3(0.10, 0.12, 0.12) * white;
	NORMAL = normalize(NORMAL + (threads - curds) * 0.5 * TANGENT);
}
