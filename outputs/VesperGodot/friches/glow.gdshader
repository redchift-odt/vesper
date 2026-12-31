shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Things to gather and keepsakes (models by outputs/Blender/friches/finds.py).
// COLOR.rgb is the albedo, COLOR.a the light it gives off, breathing slowly. UV.x tells the
// matter: 0 plant, 1 crystal, 2 copper and brass, 3 wax and honey, 4 paper and leather, 5 bark.
uniform sampler2D weather : filter_linear_mipmap, repeat_enable;
uniform float glow = 0.8;
uniform float shade = 0.5;
uniform vec3 aura : source_color = vec3(0.45, 0.85, 1.0);
varying vec4 col;
varying vec3 local;
varying float phase;

void vertex() {
	col = COLOR;
	local = VERTEX;
	vec3 at = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	phase = at.x * 0.37 + at.z * 0.21;
	if (UV.x < 1.0) {
		// Leaves and stems stir a little; caps and combs are heavy enough to stay still.
		float bend = VERTEX.y * VERTEX.y * 0.10;
		VERTEX.xz += vec2(sin(TIME * 1.3 + phase * 9.0), cos(TIME * 1.1 + phase * 7.0)) * bend;
	}
}

void fragment() {
	int matter = int(UV.x);
	vec3 n = normalize(FRONT_FACING ? NORMAL : -NORMAL);
	float edge = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 3.0);
	vec3 w = abs(n * mat3(VIEW_MATRIX) * mat3(MODEL_MATRIX));
	w /= w.x + w.y + w.z + 0.001;
	float a = texture(weather, local.xz * 0.9 + phase).r * w.y + texture(weather, local.xy * 0.9).r * w.z + texture(weather, local.zy * 0.9).r * w.x;
	float b = texture(weather, local.xz * 2.7 + phase).b * w.y + texture(weather, local.xy * 2.7).b * w.z + texture(weather, local.zy * 2.7).b * w.x;
	vec3 c = col.rgb * shade * mix(0.75, 1.2, a);
	float rough = 0.72;
	float metal = 0.0;
	vec3 through = c * 0.35;
	float light = col.a;
	if (matter == 1) {
		// Clear stone: what shows is the inside, two veils of frost seen through the faces, which
		// slide with the eye, a cloudy root and bright ribs along the edges.
		mat3 inward = transpose(mat3(MODEL_MATRIX)) * mat3(INV_VIEW_MATRIX);
		vec3 ray = normalize(inward * refract(-VIEW, n, 0.66));
		vec3 p = local + ray * 0.035;
		vec3 q = local + ray * 0.095;
		float veil = texture(weather, p.xy * vec2(3.1, 1.3) + p.z * 2.3).g;
		float deep = texture(weather, q.zy * vec2(2.3, 0.9) + q.x * 1.9).b;
		float crack = 1.0 - smoothstep(0.0, 0.035, abs(veil - 0.5));
		float cloud = smoothstep(0.42, 0.75, deep);
		c = col.rgb * (0.10 + 0.55 * cloud) + vec3(0.30, 0.36, 0.38) * crack * 0.45;
		rough = 0.07 + 0.16 * smoothstep(0.55, 0.8, a);
		light = col.a * (0.15 + 1.1 * cloud + 0.7 * crack) + edge * 0.35;
		through = col.rgb * (0.4 + 0.8 * cloud);
	} else if (matter == 2) {
		// Verdigris runs in the hollows and leaves the worn metal on the ridges.
		float green = smoothstep(0.42, 0.62, a * 0.6 + b * 0.45) * (1.0 - 0.85 * smoothstep(0.22, 0.34, dot(col.rgb, vec3(0.34))));
		c = mix(c, vec3(0.045, 0.125, 0.098) * mix(0.6, 1.4, b), green * 0.9);
		rough = mix(0.38, 0.9, green);
		metal = 0.75 * (1.0 - green);
		light = col.a * green;
		through = vec3(0.0);
	} else if (matter == 3) {
		// Hexagonal cells on the faces of the combs, honey shining in some of them.
		vec2 q = local.zy * vec2(1.0, 1.1547) * 62.0;
		q.x += 0.5 * mod(floor(q.y), 2.0);
		vec2 f = fract(q) - 0.5;
		float cell = smoothstep(0.24, 0.40, length(f)) ;
		float face = smoothstep(0.75, 0.95, w.x);
		c *= mix(1.0, mix(0.42, 1.12, cell), face * (1.0 - smoothstep(0.6, 1.4, fwidth(q.x) * 1.6)));
		rough = mix(0.62, 0.22, smoothstep(0.45, 0.6, a));
		through = vec3(0.40, 0.14, 0.012);
	} else if (matter == 5) {
		float fibre = texture(weather, vec2(local.x * 1.1, (local.y + local.z) * 6.0)).g;
		c = col.rgb * mix(0.22, 0.95, smoothstep(0.3, 0.7, fibre));
		float up = (vec4(n, 0.0) * VIEW_MATRIX).y;
		c = mix(c, vec3(0.085, 0.105, 0.035) * mix(0.6, 1.4, b), smoothstep(0.35, 0.75, up * 0.6 + a * 0.6));
		rough = 0.92;
		through = vec3(0.0);
	} else if (matter == 4) {
		rough = 0.85;
		through = c * 0.12;
	}
	ALBEDO = c;
	NORMAL = n;
	ROUGHNESS = rough;
	METALLIC = metal;
	SPECULAR = matter == 1 ? 0.9 : (matter == 3 ? 0.6 : 0.35);
	BACKLIGHT = through;
	EMISSION = col.rgb * light * glow * (0.78 + 0.22 * sin(TIME * 1.4 + phase));
}
