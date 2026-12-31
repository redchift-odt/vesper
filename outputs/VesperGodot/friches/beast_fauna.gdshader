shader_type spatial;
render_mode cull_disabled, diffuse_lambert_wrap, specular_schlick_ggx;
// The quiet animals (fauna.gd). No skeleton on the CPU: every vertex carries two bones and this
// shader works out the walk, the gallop, the head in the grass, the rest and the beat of the wings.
// INSTANCE_CUSTOM: x phase of the stride, y pace (0 still, 1 walk, 2 gallop),
//                  z head (-1 grazing, 0 carried, 1 on the watch), w lying down (birds in flight: strength of the beat).
// COLOR: tint, a: presence (dissolves in and out). CUSTOM0: bones and weights. CUSTOM1: painted colour of the wings.
uniform sampler2D color_map : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D mask_map : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 P[24];                 // joints at rest (beast_fauna.py)
uniform vec3 graze = vec3(1.0, 0.8, 0.0);
uniform float bow = 0.0;            // how far the body leans when the head goes down
uniform float leg_len = 0.9;
uniform float size = 1.0;
uniform float belly = 0.6;
uniform float duty = 0.30;          // share of the gallop a foot spends on the ground
uniform bool biped = false;
uniform bool flying = false;
uniform float cap = 0.0;            // black cap of the terns
uniform float shine = 0.0;          // eyes that answer the light at night
global uniform float night;
global uniform float wet;
varying float who;
varying vec4 paint;

vec2 spin(vec2 d, float a) {
	float s = sin(a);
	float c = cos(a);
	return vec2(d.x * c - d.y * s, d.x * s + d.y * c);
}

// turn in the plane of the walk: (z, y); a > 0 lowers what lies ahead
vec3 turn(vec3 p, vec3 c, float a) {
	vec2 q = spin(p.zy - c.zy, a);
	return vec3(p.x, c.y + q.y, c.z + q.x);
}

float ang(vec2 v) {
	return atan(v.y, v.x);
}

struct Pose {
	float phase;
	float walk;
	float run;
	float head;
	float lie;
	float drop;
	float pitch;
};

vec3 trunk(vec3 p, Pose s) {
	p = turn(p, P[0], s.pitch);
	p.y -= s.drop;
	return p;
}

// one of the four limbs: the foot is planted and pushed back while it bears weight, the joints follow
vec4 limb(vec3 p, int l, int j, Pose s) {
	vec3 H = P[5 + 4 * l];
	vec3 K = P[6 + 4 * l];
	vec3 A = P[7 + 4 * l];
	vec3 F = P[8 + 4 * l];
	bool fore = l < 2;
	float walk_at = l == 0 ? 0.75 : (l == 1 ? 0.25 : (l == 2 ? 0.5 : 0.0));
	float run_at = l == 0 ? 0.42 : (l == 1 ? 0.54 : (l == 2 ? 0.0 : 0.12));
	float u = fract(s.phase + mix(walk_at, run_at, s.run));
	float d = mix(0.62, duty, s.run);
	float reach = leg_len * mix(0.62, 1.05, s.run) * s.walk;
	float dz;
	float dy = 0.0;
	float curl = 0.0;
	if (u < d) {
		dz = (u / d - 0.5) * reach;
	} else {
		float t = (u - d) / (1.0 - d);
		dz = (0.5 - smoothstep(0.0, 1.0, t)) * reach;
		float up = sin(3.14159 * t);
		dy = up * leg_len * mix(0.12, 0.26, s.run) * s.walk;
		curl = up * mix(0.65, 1.25, s.run) * s.walk * (fore ? 1.0 : 0.75);
	}
	float c = 0.6 * dz / leg_len + curl;
	vec3 h = trunk(H, s);
	vec2 foot = vec2(F.z + dz, F.y + dy);
	vec2 a = foot - spin(F.zy - A.zy, c);
	// at rest the shins fold under the body
	float low = 0.055 * size;
	a = mix(a, vec2(H.z + (fore ? -0.10 : 0.06) * leg_len, low), s.lie);
	c = mix(c, fore ? 1.62 : -1.42, s.lie);
	float la = length(K.zy - H.zy);
	float lb = length(A.zy - K.zy);
	vec2 to = a - h.zy;
	float far = clamp(length(to), abs(la - lb) + 0.002, la + lb - 0.001);
	vec2 dir = normalize(to);
	a = h.zy + dir * far;
	float bend = acos(clamp((la * la + far * far - lb * lb) / (2.0 * la * far), -1.0, 1.0));
	vec2 ha = A.zy - H.zy;
	vec2 hk = K.zy - H.zy;
	bend *= sign(ha.x * hk.y - ha.y * hk.x);
	vec2 k = h.zy + spin(dir, bend) * la;
	float turned;
	vec2 q;
	if (j == 0) {
		turned = ang(k - h.zy) - ang(hk);
		q = h.zy + spin(p.zy - H.zy, turned);
	} else if (j == 1) {
		turned = ang(a - k) - ang(A.zy - K.zy);
		q = k + spin(p.zy - K.zy, turned);
	} else {
		turned = c;
		q = a + spin(p.zy - A.zy, c);
	}
	return vec4(p.x, q.y, q.x, turned);
}

// place of a vertex carried by one bone; w: how much its normal turns in the plane of the walk
vec4 carry(vec3 p, int b, Pose s, out float roll) {
	roll = 0.0;
	if (b == 0) {
		return vec4(trunk(p, s), s.pitch);
	}
	if (b <= 3) {
		vec3 a = s.head < 0.0 ? graze * -s.head : vec3(-0.16, -0.12, 0.20) * s.head;
		float beat = sin(6.28318 * (s.phase + 0.2));
		a.x += beat * 0.045 * s.walk * (1.0 + s.run) + 0.22 * s.run;
		a.z -= 0.16 * s.run;
		float sum = s.pitch;
		if (b >= 3) {
			p = turn(p, P[3], a.z);
			sum += a.z;
		}
		if (b >= 2) {
			p = turn(p, P[2], a.y);
			sum += a.y;
		}
		p = turn(p, P[1], a.x);
		return vec4(trunk(p, s), sum + a.x);
	}
	if (b == 4) {
		float flick = pow(max(sin(TIME * 1.7 + who * 40.0) * sin(TIME * 7.3 + who * 9.0), 0.0), 3.0);
		float a = 0.10 * sin(TIME * 1.1 + who * 20.0) + 0.6 * flick * (1.0 - s.walk) + 0.85 * s.run;
		return vec4(trunk(turn(p, P[4], a), s), a + s.pitch);
	}
	if (b >= 17) {
		float side = b < 19 ? 1.0 : -1.0;
		bool outer = b == 18 || b == 20;
		vec3 J = P[side > 0.0 ? 20 : 22];
		vec3 W = P[side > 0.0 ? 21 : 23];
		float amp = s.lie;
		float w = 6.28318 * s.phase;
		float f = 0.10 + sin(w) * 0.62 * amp;
		float g = -0.10 - 0.16 * amp + sin(w - 1.1) * 0.55 * amp;
		if (outer) {
			p.xy = W.xy + spin(p.xy - W.xy, g * side);
			roll += g * side;
		}
		p.xy = J.xy + spin(p.xy - J.xy, f * side);
		roll += f * side;
		p.y -= sin(w) * 0.05 * amp * size;
		return vec4(p, 0.0);
	}
	int n = b - 5;
	return limb(p, n / 3, n - (n / 3) * 3, s);
}

void vertex() {
	who = fract(float(INSTANCE_ID) * 0.6180339 + 0.13);
	paint = CUSTOM1;
	Pose s;
	s.phase = INSTANCE_CUSTOM.x;
	s.walk = clamp(INSTANCE_CUSTOM.y, 0.0, 1.0);
	s.run = clamp(INSTANCE_CUSTOM.y - 1.0, 0.0, 1.0);
	s.head = INSTANCE_CUSTOM.z;
	s.lie = INSTANCE_CUSTOM.w;
	float w = 6.28318 * s.phase;
	s.drop = (belly - 0.02 * size) * s.lie + leg_len * (0.012 * cos(2.0 * w) * s.walk * (1.0 - s.run) + 0.075 * cos(w + 0.6) * s.run + 0.03 * s.run);
	s.pitch = 0.085 * sin(w - 0.5) * s.run + bow * max(-s.head, 0.0);
	if (flying) {
		s.drop = sin(w) * 0.05 * s.lie * size;
		s.pitch = 0.0;
		s.walk = 0.0;
		s.head = 0.0;
	}
	ivec2 b = ivec2(CUSTOM0.xy + 0.5);
	float r0;
	float r1 = 0.0;
	vec4 a = carry(VERTEX, b.x, s, r0);
	vec4 c = a;
	if (CUSTOM0.w > 0.01) {
		c = carry(VERTEX, b.y, s, r1);
	}
	float k = CUSTOM0.w;
	VERTEX = mix(a.xyz, c.xyz, k);
	float t = mix(a.w, c.w, k);
	float r = mix(r0, r1, k);
	vec2 q = spin(NORMAL.zy, t);
	NORMAL = vec3(NORMAL.x, q.y, q.x);
	NORMAL.xy = spin(NORMAL.xy, r);
	q = spin(TANGENT.zy, t);
	TANGENT = vec3(TANGENT.x, q.y, q.x);
	TANGENT.xy = spin(TANGENT.xy, r);
	if (!flying) {                                   // breathing
		VERTEX += NORMAL * 0.004 * size * sin(TIME * (1.6 + 2.0 * s.run) + who * 30.0) * float(b.x == 0);
	}
}

void fragment() {
	float grain = fract(52.9829189 * fract(dot(FRAGCOORD.xy, vec2(0.06711056, 0.00583715))));
	if (COLOR.a < 0.999 && COLOR.a <= grain) {
		discard;
	}
	vec3 m = texture(mask_map, UV).rgb;
	vec3 col = texture(color_map, UV).rgb;
	vec3 n = texture(normal_map, UV).xyz;
	col = mix(col, vec3(0.018), cap * paint.r * (1.0 - paint.a));
	float ao = m.r;
	float rough = m.g;
	if (paint.a > 0.5) {
		col = paint.rgb;
		n = vec3(0.5, 0.5, 1.0);
		ao = 1.0;
		rough = 0.8;
	}
	float eye = m.b * (1.0 - paint.a);
	col *= mix(COLOR.rgb, vec3(1.0), eye);
	vec3 N = FRONT_FACING ? NORMAL : -NORMAL;
	float rim = pow(1.0 - clamp(dot(N, VIEW), 0.0, 1.0), 3.0);
	NORMAL = N;
	NORMAL_MAP = n;
	ALBEDO = col * (1.0 + 0.45 * rim) * mix(0.55, 1.0, smoothstep(0.1, 0.9, ao)) * (1.0 - 0.22 * wet * (1.0 - eye));
	ROUGHNESS = mix(rough, rough * 0.72, wet);
	SPECULAR = mix(0.25, 0.5, eye);
	AO = ao;
	AO_LIGHT_AFFECT = 0.2;
	EMISSION = vec3(0.62, 0.85, 0.45) * eye * shine * smoothstep(0.35, 0.8, night) * pow(clamp(dot(N, VIEW), 0.0, 1.0), 4.0) * 0.9;
}
