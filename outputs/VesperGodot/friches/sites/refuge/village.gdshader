shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Walls, timber, stone, metal and furniture of Le Refuge, one material for all (see village.gdshaderinc).
#include "res://friches/sites/refuge/village.gdshaderinc"
uniform float swing = 0.0;          // hanging things: boards and lanterns sway around their hook
varying flat int layer;
varying flat int pick;
varying float ao;
varying float tone;
varying vec3 wp;
varying vec3 wn;
varying vec3 up_view;

void vertex() {
	layer = clamp(int(COLOR.r * 255.0) / 8, 0, LAYERS - 1);
	pick = clamp(int(COLOR.a * 255.0) / 8, 0, 31);
	tone = COLOR.b;
	if (pick == OWN) {
		pick = clamp(int(INSTANCE_CUSTOM.r * 255.0 + 0.5) / 8, 0, 30);
		tone = fract(COLOR.b + INSTANCE_CUSTOM.g);
	}
	ao = COLOR.g;
	if (swing > 0.0) {
		vec3 o = MODEL_MATRIX[3].xyz;
		float a = swing * (sin(TIME * 1.3 + o.x * 1.7 + o.z) + 0.5 * sin(TIME * 2.9 + o.z * 2.3)) * 0.05;
		float b = swing * sin(TIME * 1.1 + o.z * 1.9) * 0.03;
		mat3 r = mat3(vec3(cos(a), sin(a), 0.0), vec3(-sin(a), cos(a), 0.0), vec3(0.0, 0.0, 1.0)) * mat3(vec3(1.0, 0.0, 0.0), vec3(0.0, cos(b), sin(b)), vec3(0.0, -sin(b), cos(b)));
		VERTEX = r * VERTEX;
		NORMAL = r * NORMAL;
		TANGENT = r * TANGENT;
	}
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	up_view = (VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz;
}

void fragment() {
	vec3 n = normalize(NORMAL);
	// Thin things: the edge samples of the antialiasing read beyond the triangle.
	float shut = clamp(ao, 0.0, 1.0);
	Skin s = read_skin(layer, pick, UV, tone);
	vec3 col = s.color;
	float outside = 1.0 - indoor;
	vec2 flow = abs(wn.y) > 0.6 ? wp.xz : vec2(wp.x + wp.z, wp.y);
	vec4 broad = texture(weather, flow * 0.047);
	vec4 near = texture(weather, flow * 0.33 + 0.4);
	float wall = 1.0 - smoothstep(0.4, 0.8, abs(wn.y));

	if (layer == 0) {
		// Limewash: cloudy, thin on the arrises, gone here and there down to the rubble.
		col *= 0.72 * mix(0.80, 1.14, broad.b) * mix(0.93, 1.05, near.r);
		float gone = smoothstep(0.80, 0.86, broad.r * 0.6 + near.b * 0.45 - s.height * 0.08 + age * 0.17) * max(outside, age * 0.6);
		if (gone > 0.01) {
			Skin under = read_skin(3, RAW, UV, 0.4);
			col = mix(col, under.color * 0.9, gone);
			s.bump = mix(s.bump, under.bump, gone);
		}
	} else if (layer == 4 || layer == 5) {
		// Oak silvers in the rain, on its upper faces first.
		float grey = max(outside, age * 0.35) * clamp(0.18 + age * 0.30 + 0.55 * smoothstep(0.2, 0.9, wn.y) + (broad.b - 0.5) * 0.5, 0.0, 0.8);
		float g = dot(col, vec3(0.33));
		col = mix(col, vec3(g) * vec3(1.14, 1.08, 0.98) * 0.92, grey);
		// Boards one walks on: darker, browner where the feet pass, damp near the water.
		float deck = outside * smoothstep(0.6, 0.95, wn.y);
		col *= mix(vec3(1.0), vec3(0.60, 0.54, 0.46) * mix(0.72, 1.15, broad.b) * mix(0.85, 1.1, near.g), deck);
	} else if (layer == 6) {
		// Painted joinery: flakes show the wood.
		float flake = smoothstep(0.70, 0.78, near.b * 0.6 + broad.g * 0.3 + (1.0 - s.height) * 0.25 + age * 0.09);
		col = mix(col, mix(vec3(dot(col, vec3(0.33))), col, 0.72) * 1.12, age * outside);
		col = mix(col, vec3(0.16, 0.11, 0.07), flake * 0.75);
	} else if (layer <= 3) {
		col *= mix(0.82, 1.12, broad.b);
	} else if (layer == 8 || layer == 9) {
		// Paving: worn pale where people walk, dark in the joints, tinted by the earth.
		col *= vec3(0.60, 0.565, 0.50) * mix(0.72, 1.12, broad.b) * mix(0.86, 1.08, near.g) * mix(0.55, 1.05, smoothstep(0.10, 0.55, s.height));
	}

	if (outside > 0.5 && layer < 12) {
		// Rain draws under the ledges, splashes at the foot of the walls, moss in the corners nobody sweeps.
		float streak = smoothstep(0.58, 0.9, texture(weather, vec2(flow.x * 0.17, flow.y * 0.013)).g * 0.75 + near.g * 0.25) * wall;
		col = mix(col, col * vec3(0.62, 0.62, 0.55), streak * 0.55);
		float high = wp.y - level;
		float foot = (1.0 - smoothstep(1.0, 1.75 + near.r * 0.5 + age * 0.9, high)) * wall;
		col = mix(col, col * vec3(0.62, 0.62, 0.52), foot * 0.65);
		float drown = 1.0 - smoothstep(-1.55, -0.55 + near.r * 0.7, high);
		col = mix(col, col * vec3(0.34, 0.38, 0.26), drown);
		float moss = smoothstep(0.62, 0.95, broad.r * 0.55 + near.b * 0.35 + (0.7 - shut) * 0.55 + (1.0 - s.height) * 0.2 + drown * 0.25 + age * (0.10 + 0.20 * smoothstep(0.2, 0.8, wn.y) + 0.16 * foot)) * (layer == 10 ? 0.0 : 1.0);
		moss *= mix(0.55, 1.0, smoothstep(0.3, 0.8, wn.y)) * (1.0 - smoothstep(0.45, 1.0, shut) * mix(0.8, 0.25, age));
		if (moss > 0.01) {
			vec4 green = texture(scans, vec3(flow / 1.4, 19.0));
			col = mix(col, vec3(0.088, 0.098, 0.040) * dot(green.rgb, vec3(0.33)) / 0.062, smoothstep(0.2, 0.65, moss + (green.a - 0.5) * 0.3) * 0.85);
			s.rough = mix(s.rough, 0.95, moss);
		}
		// After the rain the ground shines.
		float shine = wet * smoothstep(0.5, 0.9, wn.y);
		col *= mix(1.0, 0.6, shine);
		s.rough = mix(s.rough, 0.16 + 0.35 * s.height, shine * 0.8);
	}
	if (age * indoor > 0.0) {
		// Nobody has swept: grey dust on whatever faces the ceiling, earth and crumbs on the floors.
		float settled = smoothstep(0.55, 0.95, wn.y) * age;
		col = mix(col, vec3(0.17, 0.155, 0.125) * mix(0.6, 1.25, near.b), settled * smoothstep(0.25, 0.75, broad.r * 0.6 + near.r * 0.5) * 0.75);
		s.rough = mix(s.rough, 0.95, settled);
		col *= mix(1.0, 0.86, age);
	}
	vec3 bump = lift(s.bump, TANGENT, BINORMAL, n);
	ALBEDO = clamp(col, vec3(0.012), vec3(0.66));
	NORMAL = bump;
	ROUGHNESS = s.rough;
	METALLIC = s.metal;
	SPECULAR = 0.4;
	AO = mix(0.45, 1.0, shut) * mix(1.0, 0.5, indoor);                 // the sky does not reach the rooms
	AO_LIGHT_AFFECT = 0.22;
	vec3 world_bump = normalize((INV_VIEW_MATRIX * vec4(bump, 0.0)).xyz);
	vec3 to_eye = normalize((INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz);
	// What the sunlit ground and the facing walls send back into the shade of the lanes.
	EMISSION = ALBEDO * vec3(1.0, 0.95, 0.86) * (0.085 * outside * (1.0 - night) * mix(0.35, 1.0, shut)) + lantern_glow(wp, world_bump, ALBEDO * (1.0 - s.metal * 0.6), shut) + lantern_shine(wp, world_bump, to_eye, s.rough, mix(vec3(0.04), ALBEDO, s.metal));
}
