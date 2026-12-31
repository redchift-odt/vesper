shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Hide of the Berce-Colline: lichened stone on the flanks, old bark along the legs and the neck, moss in the
// hollows and on whatever looks up, turf over the back. Everything is projected in the resting body, so
// nothing slides when it walks. COLOR: r occlusion, g moss, b hollows, a turf.
#include "res://friches/noise.gdshaderinc"
#include "res://friches/plus/colosse/os.gdshaderinc"
global uniform float wet;
uniform sampler2DArray skin : source_color, filter_linear_mipmap_anisotropic, repeat_enable;     // the layers of the ground (terrain.gd LAYERS): colour, height
uniform sampler2DArray skin_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bark : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D bark_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float soaked_line = -100.0;     // height up to which the legs have just been in the water
uniform float head = 0.0;               // 1 on the head: finer and smoother
const float TURF = 4.0;
const float SOIL = 7.0;
const float MOSS = 8.0;
const float ROCK = 9.0;
const float CLIFF = 11.0;
varying vec3 rp;
varying vec3 rn;
varying vec3 wp;
varying vec4 paint;
varying vec3 c0;
varying vec3 c1;
varying vec3 c2;

void vertex() {
	mat4 r = skin_rows(CUSTOM0, CUSTOM1);
	rp = VERTEX;
	rn = NORMAL;
	paint = COLOR;
	vec4 v = vec4(VERTEX, 1.0);
	VERTEX = vec3(dot(r[0], v), dot(r[1], v), dot(r[2], v));
	NORMAL = normalize(vec3(dot(r[0].xyz, rn), dot(r[1].xyz, rn), dot(r[2].xyz, rn)));
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	mat3 m = mat3(MODELVIEW_MATRIX);
	c0 = m * vec3(r[0].x, r[1].x, r[2].x);
	c1 = m * vec3(r[0].y, r[1].y, r[2].y);
	c2 = m * vec3(r[0].z, r[1].z, r[2].z);
}

vec4 coat(float t, vec3 p, vec3 w) {
	vec4 c = vec4(0.0);
	if (w.x > 0.02) { c += texture(skin, vec3(p.zy, t)) * w.x; }
	if (w.y > 0.02) { c += texture(skin, vec3(p.xz, t)) * w.y; }
	if (w.z > 0.02) { c += texture(skin, vec3(p.xy, t)) * w.z; }
	return c;
}

vec4 lay(sampler2D t, vec3 p, vec3 w) {
	vec4 c = vec4(0.0);
	if (w.x > 0.02) { c += texture(t, p.zy) * w.x; }
	if (w.y > 0.02) { c += texture(t, p.xz) * w.y; }
	if (w.z > 0.02) { c += texture(t, p.xy) * w.z; }
	return c;
}

vec3 carve(float t, vec3 p, vec3 w) {
	vec3 d = vec3(0.0);
	if (w.x > 0.02) { vec2 a = texture(skin_n, vec3(p.zy, t)).xy * 2.0 - 1.0; d += vec3(0.0, -a.y, a.x) * w.x; }
	if (w.y > 0.02) { vec2 a = texture(skin_n, vec3(p.xz, t)).xy * 2.0 - 1.0; d += vec3(a.x, 0.0, -a.y) * w.y; }
	if (w.z > 0.02) { vec2 a = texture(skin_n, vec3(p.xy, t)).xy * 2.0 - 1.0; d += vec3(a.x, -a.y, 0.0) * w.z; }
	return d;
}

// Slope of the relief, given back in the axes of the resting body.
vec3 dent(sampler2D t, vec3 p, vec3 w) {
	vec3 d = vec3(0.0);
	if (w.x > 0.02) { vec2 a = texture(t, p.zy).xy * 2.0 - 1.0; d += vec3(0.0, -a.y, a.x) * w.x; }
	if (w.y > 0.02) { vec2 a = texture(t, p.xz).xy * 2.0 - 1.0; d += vec3(a.x, 0.0, -a.y) * w.y; }
	if (w.z > 0.02) { vec2 a = texture(t, p.xy).xy * 2.0 - 1.0; d += vec3(a.x, -a.y, 0.0) * w.z; }
	return d;
}

void fragment() {
	float dist = length(VERTEX);
	float close = 1.0 - smoothstep(30.0, 70.0, dist);
	vec3 n = normalize(rn);
	vec3 w = pow(abs(n), vec3(5.0));
	w /= w.x + w.y + w.z;
	w = max(w - 0.03, 0.0);
	w /= w.x + w.y + w.z;
	float legs = smoothstep(25.5, 16.5, rp.y);
	float neck = smoothstep(-24.0, -31.0, rp.z) * (1.0 - legs);
	float old = fbm3(rp * 0.085);
	float mid = fbm3(rp * 0.42 + 7.0);
	float ao = paint.r;

	// Stone: two scans that take turns, one full of lichen, one bare and warm.
	vec3 p = rp + vec3(mid, 0.0, old) * 1.5;
	vec4 a = coat(ROCK, p / 6.2, w);
	vec4 b = coat(CLIFF, p / 9.0 + 0.37, w);
	float turn = smoothstep(0.42, 0.62, old + (a.g - 0.3) * 0.25);
	vec3 col = mix(b.rgb * vec3(1.02, 0.98, 0.90), a.rgb * vec3(1.0, 0.96, 0.84), turn);
	vec3 slope = mix(carve(CLIFF, p / 9.0 + 0.37, w), carve(ROCK, p / 6.2, w), turn);
	// Bark along the limbs; on the neck it runs from the shoulders to the head.
	float woody = clamp(legs * 0.95 + neck * 0.85, 0.0, 1.0);
	woody *= smoothstep(0.16, 0.42, mid + 0.16 * paint.b);
	if (woody > 0.01) {
		vec3 q = neck > 0.5 ? vec3(rp.x, rp.z, rp.y) : rp;
		vec3 u = neck > 0.5 ? w.xzy : w;
		vec3 s = q / vec3(3.6, 5.2, 3.6);
		vec3 k = lay(bark, s, u).rgb;
		vec3 d = dent(bark_n, s, u);
		col = mix(col, k * mix(vec3(0.62, 0.56, 0.50), vec3(0.78, 0.76, 0.68), old), woody);
		slope = mix(slope, (neck > 0.5 ? d.xzy : d) * 1.35, woody);
	}
	if (close > 0.01) {
		vec4 f = coat(ROCK, rp / 1.7 + 0.21, w);
		col *= mix(1.0, clamp(dot(f.rgb, vec3(0.333)) / 0.115, 0.45, 1.7), 0.5 * close * (1.0 - woody * 0.5));
		slope += carve(CLIFF, rp / 1.9, w) * 0.55 * close * (1.0 - 0.6 * woody);
	}
	col = mix(col, vec3(dot(col, vec3(0.3, 0.55, 0.15))) * vec3(1.04, 1.0, 0.92), 0.36 + 0.40 * head);
	col *= mix(0.72, 1.18, smoothstep(0.25, 0.75, old));
	col *= mix(1.0, 0.62, smoothstep(0.45, 0.95, paint.b) * 0.8);

	// Moss: thick on the ledges, thinning into the furrows.
	vec4 m = coat(MOSS, rp / 2.1, w);
	float cover = paint.g * 1.12 + (mid - 0.5) * 0.75 + (m.a - 0.5) * 0.30 + (paint.b - 0.5) * 0.30;
	float green = smoothstep(0.34, 0.62, cover) * (1.0 - 0.36 * head * (1.0 - smoothstep(0.4, 0.8, paint.g)));
	vec3 velvet = m.rgb * mix(vec3(1.05, 1.22, 0.62), vec3(0.78, 1.02, 0.56), old) * (0.75 + 0.8 * m.a);
	col = mix(col, velvet, green * 0.92);
	slope = mix(slope, carve(MOSS, rp / 2.1, w) * 0.8, green);

	// The country on the back, and the torn earth of its edge.
	float grass = smoothstep(0.35, 0.65, paint.a + (mid - 0.5) * 0.5);
	float edge = smoothstep(0.03, 0.25, paint.a) * (1.0 - smoothstep(0.55, 0.85, paint.a)) * (1.0 - smoothstep(0.55, 0.8, n.y));
	vec3 earth = coat(SOIL, rp / 3.0, w).rgb * vec3(0.52, 0.47, 0.40);
	col = mix(col, earth, edge * 0.85);
	vec3 meadow = coat(TURF, rp / 2.6, w).rgb;
	meadow = mix(meadow * vec3(0.74, 0.90, 0.66), meadow * vec3(1.05, 1.0, 0.68), smoothstep(0.40, 0.75, old + (mid - 0.5) * 0.4)) * 0.85;
	col = mix(col, meadow, grass);
	slope *= 1.0 - 0.7 * grass;

	float under = smoothstep(soaked_line + 0.9, soaked_line - 0.6, wp.y + (mid - 0.5) * 1.6);
	float damp = max(wet * (0.45 + 0.55 * smoothstep(-0.5, 0.5, n.y)), under);
	col *= mix(1.0, mix(0.52, 0.80, green), damp);

	vec3 out_n = normalize(n + slope * mix(0.55, 0.85, close) * (1.0 - 0.45 * head));
	NORMAL = normalize(c0 * out_n.x + c1 * out_n.y + c2 * out_n.z);
	// Moss and turf hold a little light at grazing angles, like velvet.
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	// Far away its own colours go before its shape does: a dark blue hill that walks.
	col = mix(col, vec3(dot(col, vec3(0.3, 0.55, 0.15))) * vec3(0.36, 0.52, 0.60), 0.78 * smoothstep(210.0, 600.0, dist));
	ALBEDO = col * (1.0 + rim * 0.9 * max(green, grass));
	BACKLIGHT = col * 0.25 * max(green * 0.6, grass);
	ROUGHNESS = mix(0.92, mix(0.36, 0.62, green), damp);
	SPECULAR = mix(0.18, 0.45, damp);
	AO = ao * mix(1.0, 0.75, paint.b * 0.5);
	AO_LIGHT_AFFECT = 0.35;
}
