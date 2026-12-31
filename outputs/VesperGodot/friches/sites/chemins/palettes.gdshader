shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Letters of the board of departures: half cards that fall one after the other until the right one.
// UV2.x: 0 = upper half, 0.5 = lower half, 1 = the card that falls. UV.y: 0 at the hinge, 1 at the edge.
// INSTANCE_CUSTOM: from, to, seconds before it starts, how many cards fall. Instance colour = ink.
uniform sampler2D letters : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform float age = 100.0;
uniform vec2 card = vec2(0.10, 0.152);
uniform float glow = 0.0;            // the small lamps of the hood
global uniform float night;
const float PACE = 0.066;            // seconds for one card
const vec2 GRID = vec2(10.0, 6.0);
const float COUNT = 59.0;
varying flat vec2 cells;             // card in front, card behind
varying flat float part;
varying flat float angle;
varying flat vec3 ink;

float hash(float x) {
	return fract(sin(x * 91.17) * 4375.85);
}

float shown(float k, vec4 c, float id) {
	return k <= 0.0 ? c.x : (k >= c.w ? c.y : floor(hash(id + k * 1.7) * 36.0) + 1.0);
}

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	float id = MODEL_MATRIX[3].x * 7.13 + MODEL_MATRIX[3].y * 3.7;
	float t = max(age - c.z, 0.0) / PACE;
	float k = min(floor(t), c.w);
	float f = k >= c.w ? 0.0 : fract(t);
	part = UV2.x;
	float now = shown(k, c, id);
	float next = shown(k + 1.0, c, id);
	angle = part > 0.75 ? f * 3.14159 : 0.0;
	cells = vec2(now, next);
	if (part < 0.25) {
		cells.x = k >= c.w ? now : next;
	}
	if (part > 0.75) {
		float y = VERTEX.y;
		VERTEX.y = y * cos(angle);
		VERTEX.z += y * sin(angle) * 0.9 + 0.0012;
		NORMAL = vec3(0.0, sin(angle), cos(angle)) * (angle > 1.5708 ? -1.0 : 1.0);
		if (k >= c.w) {
			VERTEX = vec3(0.0);
		}
	}
	ink = COLOR.rgb;
}

void fragment() {
	bool flap = part > 0.75;
	bool turned = flap && angle > 1.5708;
	float cell = turned ? cells.y : cells.x;
	bool high = part < 0.25 || (flap && !turned);
	vec2 q = vec2(UV.x, high ? 0.5 - UV.y * 0.5 : 0.5 + UV.y * 0.5);
	vec2 uv = (vec2(mod(cell, GRID.x), floor(cell / GRID.x)) + clamp(q, vec2(0.02), vec2(0.98))) / GRID;
	float letter = textureGrad(letters, uv, dFdx(UV) / GRID, dFdy(UV) * 0.5 / GRID).r;
	float seam = smoothstep(0.0, 0.05, UV.y);
	float edge = smoothstep(0.0, 0.03, UV.x) * smoothstep(1.0, 0.97, UV.x);
	vec3 board = vec3(0.020, 0.021, 0.023) * mix(1.0, 1.35, UV.y);
	ALBEDO = mix(board, ink * 0.80, letter) * mix(0.35, 1.0, seam) * mix(0.5, 1.0, edge);
	EMISSION = mix(board * 2.0, ink, letter) * vec3(1.0, 0.80, 0.55) * seam * (glow * mix(0.10, 0.42, night) * mix(1.25, 0.6, clamp(q.y, 0.0, 1.0)) + 0.012 * night);
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
	ROUGHNESS = mix(0.42, 0.62, letter);
	SPECULAR = 0.4;
}
