shader_type spatial;
render_mode blend_add, depth_draw_never, cull_disabled, unshaded, shadows_disabled, fog_disabled;
// Small lamps in one draw (place.gd bulbs()): a globe of glass, and around it a halo that always faces the eye.
// INSTANCE_CUSTOM: colour, and in alpha the moment of the lighting (0 first, 1 last). UV2.y = 1 on the halo.
// lit: 0 dark, 1 all alight. by_day: what is left of them under the sun.
global uniform float night;
uniform float lit = 1.0;
uniform float by_day = 0.12;
uniform float halo = 1.0;                // less when many globes hang close together, or they all turn white
varying float glare;
varying vec3 tint;
varying float force;

void vertex() {
	glare = UV2.y;
	tint = INSTANCE_CUSTOM.rgb;
	vec3 at = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	float far = length(CAMERA_POSITION_WORLD - at);
	float flick = 0.92 + 0.08 * sin(TIME * (5.0 + 3.0 * INSTANCE_CUSTOM.a) + INSTANCE_CUSTOM.a * 40.0);
	force = clamp((lit * 1.15 - INSTANCE_CUSTOM.a) / 0.15, 0.0, 1.0) * flick * mix(by_day, 1.0, smoothstep(0.0, 0.32, night)) * exp(-far * 0.0011);
	if (glare > 0.5) {
		float size = length(MODEL_MATRIX[0].xyz) * 2.3 + far * 0.006;
		vec3 to = normalize(CAMERA_POSITION_WORLD - at);
		vec3 p = at + (INV_VIEW_MATRIX[0].xyz * VERTEX.x + INV_VIEW_MATRIX[1].xyz * VERTEX.y) * size + to * length(MODEL_MATRIX[0].xyz) * 1.1;
		VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
	}
}

void fragment() {
	if (glare > 0.5) {
		float r = length(UV - 0.5) * 2.0;
		float k = (0.80 * pow(max(1.0 - r, 0.0), 2.4) + 0.55 * pow(max(1.0 - r * 2.6, 0.0), 2.0)) * halo;
		ALBEDO = tint * k * force;
		ALPHA = clamp(k * force, 0.0, 1.0);
	} else {
		float face = clamp(abs(dot(normalize(NORMAL), VIEW)), 0.0, 1.0);
		float rim = pow(1.0 - face, 2.0);
		// Unlit, the glass still catches a little light on its edge.
		ALBEDO = tint * (force * mix(0.85, 1.35, halo) * smoothstep(0.04, 0.62, face) + rim * 0.10 * (1.0 - night)) + mix(tint, vec3(1.0, 0.92, 0.80), 0.30) * force * smoothstep(0.55, 1.0, face) * 0.55 * halo;
		ALPHA = clamp(force + rim * 0.3, 0.0, 1.0);
	}
}
