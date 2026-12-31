shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Sun-bleached concrete for the ruins: pale board-formed walls with faded paint per
// building (INSTANCE_CUSTOM rgb, fract(a) = paint strength, floor(a) = ivy level), water
// stains running down from every ledge, dark algae near the ground, moss on the faces
// open to the sky, ivy carpets climbing the walls, and chipped bevelled edges computed
// from the box size so every slab and pillar catches a line of light.
#include "res://friches/noise.gdshaderinc"
uniform sampler2D plaster : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D plaster_n : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ivy : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float scale = 0.09;
uniform float mossiness = 1.0;
uniform float ivy_amount = 1.0;
uniform float water_level = -1.6;
uniform vec3 base_tint : source_color = vec3(0.80, 0.79, 0.74);
uniform vec3 moss_a : source_color = vec3(0.10, 0.19, 0.04);
uniform vec3 moss_b : source_color = vec3(0.30, 0.41, 0.09);

uniform float bevel = 0.05;

varying vec3 wp;
varying vec3 wn;
varying vec4 paint;
varying vec3 lp;
varying vec3 ln;
varying vec3 scl;

void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	paint = INSTANCE_CUSTOM;
	lp = VERTEX;
	ln = NORMAL;
	scl = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
}

void fragment() {
	vec3 n = normalize(wn);
	float ivy_level = floor(paint.a);
	float paint_a = paint.a - ivy_level;
	// Fake bevel: bend the normal towards the neighbouring face near every box edge.
	vec3 e = 0.5 * scl - abs(lp) * scl;
	vec3 notface = 1.0 - step(0.5, abs(ln));
	vec3 k = notface * (1.0 - smoothstep(0.0, bevel, e));
	float edge = max(k.x, max(k.y, k.z));
	vec3 bent = normalize(MODEL_NORMAL_MATRIX * normalize(ln + k * sign(lp) * 0.8));
	float chip = smoothstep(0.55, 0.75, vnoise(wp.xz * 3.0 + wp.yy * 3.0)) * (1.0 - smoothstep(0.0, bevel * 3.0, min(min(e.x + step(0.5, abs(ln.x)), e.y + step(0.5, abs(ln.y))), e.z + step(0.5, abs(ln.z)))));
	vec3 w = pow(abs(n), vec3(4.0));
	w /= (w.x + w.y + w.z);
	vec2 ux = wp.zy * scale;
	vec2 uy = wp.xz * scale;
	vec2 uz = wp.xy * scale;
	float lum = dot(texture(plaster, ux).rgb * w.x + texture(plaster, uy).rgb * w.y + texture(plaster, uz).rgb * w.z, vec3(0.333));
	vec3 tx = texture(plaster_n, ux).xyz * 2.0 - 1.0;
	vec3 ty = texture(plaster_n, uy).xyz * 2.0 - 1.0;
	vec3 tz = texture(plaster_n, uz).xyz * 2.0 - 1.0;
	tx = vec3(tx.xy * 0.5 + n.zy, n.x);
	ty = vec3(ty.xy * 0.5 + n.xz, n.y);
	tz = vec3(tz.xy * 0.5 + n.xy, n.z);
	vec3 bumped = normalize(tx.zyx * w.x + ty.xzy * w.y + tz.xyz * w.z);
	float wall = 1.0 - abs(n.y);

	// Pale base with a soft plaster grain and faint formwork boards on the walls.
	vec3 col = base_tint * mix(0.84, 1.06, lum);
	float board = 1.0 - smoothstep(0.0, 0.05, abs(fract(wp.y / 0.3) - 0.5) - 0.44);
	col *= 1.0 - board * 0.05 * wall;
	float patchy = smoothstep(0.3, 0.6, vnoise(wp.xy * 0.35 + wp.zy * 0.35) + 0.2);
	col = mix(col, paint.rgb * mix(0.85, 1.05, lum), paint_a * patchy);
	col = mix(col, col * vec3(0.72, 0.7, 0.66), chip * 0.8);
	col *= 1.0 + edge * 0.05;

	// Large weathering stains, warm and grey.
	float stain = fbm3(wp * 0.07 + vec3(paint.r * 17.0));
	col *= mix(1.0, 0.8, smoothstep(0.55, 0.85, stain));
	col = mix(col, col * vec3(1.04, 0.98, 0.9), smoothstep(0.35, 0.15, stain) * 0.5);
	// Rain streaks below each floor line, darker and slightly green.
	float below = fract(wp.y / 3.6);
	float streak = vnoise(vec2((wp.x + wp.z) * 1.7, wp.y * 0.06)) * 0.7 + vnoise(vec2((wp.x - wp.z) * 4.3, wp.y * 0.2)) * 0.3;
	streak = smoothstep(0.5, 0.9, streak) * wall * mix(0.4, 1.0, below);
	col = mix(col, col * vec3(0.72, 0.74, 0.68), streak * 0.6);
	// Algae and damp near the ground, soot under ledges.
	float damp = 1.0 - smoothstep(-0.5, 2.8 + vnoise(wp.xz * 0.5) * 1.5, wp.y);
	col = mix(col, col * vec3(0.55, 0.62, 0.48), damp * wall * 0.8);
	col *= mix(1.0, 0.6, clamp(-n.y, 0.0, 1.0));

	// Moss: thick on top faces, patchy on walls.
	float grime = fbm3(wp * 0.4);
	float top = smoothstep(0.45, 0.8, n.y + (grime - 0.5) * 0.6);
	float creep = smoothstep(0.66, 0.82, fbm3(wp * 0.25 + vec3(3.0)) + damp * 0.2) * wall;
	float moss = clamp(max(top, creep * 0.85) * mossiness, 0.0, 1.0);
	vec3 mosscol = mix(moss_a, moss_b, vnoise(wp.xz * 1.3 + wp.y));
	mosscol *= 0.8 + 0.4 * vnoise(wp.xz * 9.0 + wp.yy * 5.0);
	col = mix(col, mosscol, moss);

	// Ivy carpets climbing from the ground in tendrils, denser on some buildings.
	float reach = fbm3(wp * vec3(0.16, 0.045, 0.16) + vec3(7.0));
	float level = ivy_level < 0.5 ? 0.45 : ivy_level * 0.3;
	float climb = reach + (1.0 - smoothstep(0.0, 14.0, wp.y)) * 0.3 * level + (level - 0.7) * 0.2 + (vnoise(wp.xy * 1.3 + wp.zy * 1.3) - 0.5) * 0.12;
	float cover = smoothstep(0.6, 0.68, climb) * ivy_amount * smoothstep(0.6, 0.9, wall);
	vec2 iuv = (abs(n.x) > abs(n.z) ? wp.zy : wp.xy) * 0.42;
	vec4 leaf = texture(ivy, iuv);
	float on_ivy = step(0.5, leaf.a * cover + cover * 0.2) * step(0.01, cover);
	vec3 ivycol = leaf.rgb * vec3(0.62, 0.66, 0.56) * (0.75 + 0.5 * hash12(floor(iuv * 14.0)));
	col = mix(col, ivycol, on_ivy);
	vec3 tilt = normalize(n + vec3(vnoise(iuv * 9.0) - 0.5, vnoise(iuv * 9.0 + 3.0) - 0.3, vnoise(iuv * 9.0 + 6.0) - 0.5) * 0.9);

	// Flood line: dark wet band with a pale mineral crust right above it.
	float band = wp.y - water_level;
	col *= mix(1.0, 0.45, 1.0 - smoothstep(0.0, 0.35, band));
	col = mix(col, col * 1.15, smoothstep(0.3, 0.45, band) * (1.0 - smoothstep(0.45, 0.7, band)));

	ALBEDO = col;
	ROUGHNESS = mix(mix(0.88, 0.95, moss), 0.6, on_ivy);
	SPECULAR = mix(0.3, 0.4, on_ivy);
	BACKLIGHT = col * 0.25 * on_ivy;
	vec3 base_n = normalize(bumped + (bent - n));
	vec3 final_n = mix(mix(base_n, bent, moss * 0.6), tilt, on_ivy);
	NORMAL = normalize((VIEW_MATRIX * vec4(final_n, 0.0)).xyz);
}
