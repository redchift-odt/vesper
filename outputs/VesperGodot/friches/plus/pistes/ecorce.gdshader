shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// Trunk of a dead tree, broken at the top, with the marks a great beast left in its bark (pistes.py).
// Mesh: UV = turn, height from 0 to 1; UV2.x = -1 on the bark, else the distance to the heart of the broken face.
#include "res://friches/noise.gdshaderinc"
global uniform float wet;
uniform sampler2D sheet : filter_linear_mipmap_anisotropic, repeat_enable;       // normal x, normal y, height
uniform sampler2D bark : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D moss : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float tall = 3.0;
uniform float bite = 0.12;
uniform float ember = 0.0;         // the fire still sits in the cracks
uniform float burnt = 0.0;         // lightning: the bark is scorched around the scars
uniform float seed = 0.0;
varying vec3 out_n;
varying float cap;
varying vec3 lp;
varying float turned;

float shiver(vec2 ring, float k) {
	return vnoise(ring * k + seed + 20.0);
}

float crown(vec2 ring) {
	float j = pow(shiver(ring, 1.5), 1.6) * 0.95 + pow(shiver(ring, 5.0), 3.0) * 0.55 + shiver(ring, 13.0) * 0.10;
	return tall * (0.76 + 0.24 * j);
}

void vertex() {
	float a = (UV.x - 0.5) * TAU;
	vec2 ring = vec2(sin(a), -cos(a));
	vec3 dir = vec3(ring.x, 0.0, ring.y);
	float top = crown(ring);
	float y = UV.y * top;
	float flare = exp(-y * 2.4);
	float lobes = pow(0.5 + 0.5 * sin(a * 5.0 + sin(a * 2.0 + seed) * 1.4), 1.6);
	float h = (textureLod(sheet, vec2(UV.x, 1.0 - y / tall), 0.0).b - 0.5) * bite;
	float r = 0.40 * (1.0 - 0.05 * y) + flare * (0.05 + 0.34 * lobes) + 0.05 * (vnoise(ring * 1.4 + seed) - 0.5);
	cap = UV2.x;
	turned = lobes * flare;
	if (cap < 0.0) {
		lp = dir * (r + h) + vec3(0.0, y - 0.30, 0.0);
		out_n = normalize(dir + vec3(0.0, flare * 0.7, 0.0));
	} else {
		vec2 q = ring * r * cap;
		float inner = tall * (0.74 + 0.10 * vnoise(q * 9.0 + seed)) + 0.42 * pow(vnoise(q * 26.0 + seed * 3.0), 2.0);
		lp = vec3(q.x, mix(inner, top, smoothstep(0.72, 1.0, cap)) - 0.30, q.y);
		lp.xz += (cap > 0.99 ? h : 0.0) * ring;
		out_n = vec3(0.0, 1.0, 0.0);
	}
	VERTEX = lp;
	NORMAL = out_n;
}

void fragment() {
	vec2 uv = vec2(UV.x, 1.0 - (lp.y + 0.30) / tall);
	vec3 s = texture(sheet, uv).rgb;
	vec3 wood = mix(vec3(0.50, 0.33, 0.18), vec3(0.72, 0.54, 0.34), vnoise(vec2(UV.x * 210.0, lp.y * 2.2)));
	wood = mix(wood, vec3(0.80, 0.66, 0.46), 0.45 * vnoise(vec2(UV.x * 70.0 + 9.0, lp.y * 0.9)));
	float glow = 0.0;
	if (cap < 0.0) {
		vec3 t = normalize(cross(vec3(0.0, 1.0, 0.0), out_n)) * -1.0;
		vec3 n = vec3(s.r * 2.0 - 1.0, s.g * 2.0 - 1.0, 0.0);
		n.z = sqrt(max(1.0 - dot(n.xy, n.xy), 0.05));
		vec3 m = normalize(out_n * n.z + t * n.x + vec3(0.0, 1.0, 0.0) * n.y);
		vec3 skin = texture(bark, vec2(UV.x * 2.0, lp.y * 0.72)).rgb;
		skin *= mix(0.45, 1.12, smoothstep(0.34, 0.52, s.b)) * mix(0.8, 1.15, vnoise(vec2(UV.x * 9.0, lp.y * 1.7)));
		float green = smoothstep(0.42, 0.75, vnoise(vec2(UV.x * 5.0 + seed, lp.y * 1.6)) * 0.7 + 0.55 * exp(-lp.y * 1.3) + 0.25 * vnoise(vec2(UV.x * 40.0, lp.y * 13.0)));
		skin = mix(skin, texture(moss, vec2(UV.x * 4.0, lp.y * 1.6)).rgb * 0.9, green * smoothstep(0.38, 0.47, s.b) * (1.0 - ember) * (1.0 - burnt * 0.6));
		float fresh = smoothstep(0.31, 0.24, s.b);
		float lip = smoothstep(0.38, 0.31, s.b) * (1.0 - fresh);
		vec3 c = mix(skin, vec3(0.23, 0.12, 0.06), lip * 0.7);
		c = mix(c, wood, fresh);
		float near = textureLod(sheet, uv, 4.0).b;
		c *= mix(1.0, 0.16, burnt * smoothstep(0.445, 0.36, near));
		if (ember > 0.0) {
			float zone = smoothstep(2.6, 1.5, lp.y + vnoise(vec2(UV.x * 7.0, 3.0)) * 0.8);
			c = mix(c, vec3(0.018, 0.016, 0.015) * (0.6 + 0.8 * s.b), zone * ember);
			float breath = 0.55 + 0.45 * sin(TIME * 1.1 + vnoise(vec2(UV.x * 12.0, lp.y * 3.0)) * 12.0);
			glow = zone * fresh * breath * smoothstep(0.35, 0.7, vnoise(vec2(UV.x * 11.0, lp.y * 2.6))) * (1.0 - wet);
		}
		ALBEDO = c * (1.0 - 0.3 * wet);
		NORMAL = normalize((VIEW_MATRIX * MODEL_MATRIX * vec4(m, 0.0)).xyz);
		ROUGHNESS = mix(0.92, 0.72, fresh) - 0.35 * wet;
		AO = smoothstep(0.10, 0.5, s.b) * 0.55 + 0.45;
	} else {
		vec3 n = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
		NORMAL = dot(n, VIEW) < 0.0 ? -n : n;
		vec3 old = mix(vec3(0.17, 0.14, 0.11), vec3(0.42, 0.34, 0.25), vnoise(vec2(UV.x * 150.0, cap * 3.0)));      // weathered long ago
		ALBEDO = old * mix(0.40, 1.0, smoothstep(0.70, 0.95, (lp.y + 0.3) / tall)) * mix(1.0, 0.12, max(ember, burnt * 0.7)) * (1.0 - 0.3 * wet);
		ROUGHNESS = 0.85;
	}
	SPECULAR = 0.35;
	EMISSION = vec3(1.0, 0.24, 0.035) * glow * 5.0;
}
