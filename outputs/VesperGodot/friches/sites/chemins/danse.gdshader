shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;
// Fallen lilac petals that remember a waltz: they rise from the paving and turn, two by two, as long as the record plays.
// Instance origin = where a petal lies. INSTANCE_CUSTOM = r, g, b chances, a = its place: under 0.44 one dancer,
// under 0.88 the other, under 0.93 their joined hands, the rest follows in the air.
uniform float age = 0.0;             // seconds of music
uniform float strength = 0.0;        // 0: on the ground, 1: dancing
uniform vec3 floor_ = vec3(0.0);     // middle of the dance
uniform float bar = 1.184;           // seconds of three beats
uniform float span = 3.4;            // how far along the lane they travel
global uniform float night;
varying vec3 tint;

const float TURN = 6.28318;

vec3 middle(float t) {
	return floor_ + vec3(sin(t * 0.21) * span, 0.0, sin(t * 0.34 + 0.6) * 0.40);
}

// Silhouette of somebody who dances: radius at a height (0..1). First the one in the wide skirt, then the long coat.
float outline(float h, bool skirt, float swing) {
	float torso = mix(0.115, 0.165, smoothstep(0.55, 0.78, h)) * (1.0 - smoothstep(0.80, 0.87, h)) + 0.055;
	float low = skirt ? mix(0.50 + 0.10 * swing, 0.12, pow(clamp(h / 0.56, 0.0, 1.0), 0.62)) : mix(0.19, 0.15, clamp(h / 0.5, 0.0, 1.0));
	float body = h < 0.56 ? low : torso;
	float head = 0.105 * sqrt(max(0.0, 1.0 - pow((h - 0.935) / 0.075, 2.0)));
	return h > 0.86 ? max(head, 0.045) : body;
}

void vertex() {
	vec4 c = INSTANCE_CUSTOM;
	vec3 lies = MODEL_MATRIX[3].xyz;
	float t = age - c.g * 0.10;
	float beat = t / bar;
	float about = beat * TURN * 0.5;                 // half a turn in three beats
	vec3 m = middle(t);
	vec3 apart = vec3(cos(about), 0.0, sin(about));
	float rise = 0.045 * (0.5 - 0.5 * cos(fract(beat) * TURN));
	vec3 p;
	bool first = c.a < 0.44;
	if (c.a < 0.88) {
		float h = first ? pow(c.r, 1.55) : pow(c.r, 1.12);
		float r = outline(h, first, 0.5 + 0.5 * sin(beat * TURN)) * (0.86 + 0.16 * c.b);
		float a = c.g * TURN + about * (first ? 1.0 : 1.0) + (first ? 0.55 * (1.0 - h) * sin(beat * TURN * 0.5) : 0.0);
		float tall = first ? 1.62 : 1.76;
		// A ruffle runs along the hem.
		r *= 1.0 + (first && h < 0.35 ? 0.13 * sin(a * 7.0 - beat * 9.0) * (1.0 - h / 0.35) : 0.0);
		vec3 lean = apart * (first ? -0.05 : 0.05) * h;
		p = m + apart * (first ? 0.29 : -0.29) + vec3(cos(a) * r, h * tall + rise + 0.04, sin(a) * r) + lean;
	} else if (c.a < 0.93) {
		// Their hands: held out on one side, a hand on a shoulder on the other.
		vec3 aside = vec3(-apart.z, 0.0, apart.x) * (c.b < 0.6 ? 1.0 : -1.0);
		float k = c.r * 2.0 - 1.0;
		float out_ = (c.b < 0.6 ? 0.62 : 0.30) * (1.0 - k * k);
		p = m + apart * k * 0.29 + aside * (0.13 + out_) + vec3(0.0, mix(1.34, 1.42, 1.0 - k * k) + rise, 0.0) + (vec3(c.g, c.b, fract(c.g * 7.3)) - 0.5) * 0.07;
	} else {
		// What they leave behind them, spiralling down.
		float back_ = c.r * 3.4;
		vec3 was = middle(t - back_);
		float a = about - back_ * 2.4 + c.g * TURN;
		float r = 0.55 + 0.75 * c.b + back_ * 0.16;
		p = was + vec3(cos(a) * r, 0.10 + 1.5 * c.g * (1.0 - c.r) + 0.10 * sin(age * 2.0 + c.b * 30.0), sin(a) * r);
	}
	// They wake one after the other, the nearest first, and lie down again in the same way.
	float late = 0.55 * clamp(distance(lies.xz, floor_.xz) / 5.0, 0.0, 1.0) + 0.25 * c.b;
	float k = smoothstep(late * 0.6, late * 0.6 + 0.45, strength);
	float air = sin(k * 3.1416);
	vec3 at = mix(lies, p, k * k * (3.0 - 2.0 * k));
	at += vec3(sin(age * 1.9 + c.g * 20.0), 1.1 + 0.6 * sin(age * 1.3 + c.b * 9.0), cos(age * 1.6 + c.r * 20.0)) * air * 0.45;
	// Each petal keeps turning on itself, except on the ground.
	float s = age * mix(1.5, 4.0, c.b) * k + c.r * 40.0;
	vec3 u = normalize(vec3(cos(s), 0.7 * sin(s * 0.7 + c.g * 9.0) * k + 0.05, sin(s)));
	vec3 w = normalize(cross(u, normalize(vec3(sin(s * 0.5 + 2.0), 1.6 - k, cos(s * 0.6)))));
	vec3 n = normalize(cross(w, u));
	float size = mix(0.024, 0.041, c.g * c.g) * mix(0.75, 1.0, k) * smoothstep(0.0, 0.03, strength + 0.02);
	vec3 world = at + (u * VERTEX.x + w * VERTEX.y + n * (VERTEX.x * VERTEX.x - 0.1) * 0.8) * size;
	POSITION = PROJECTION_MATRIX * VIEW_MATRIX * vec4(world, 1.0);
	VERTEX = (VIEW_MATRIX * vec4(world, 1.0)).xyz;
	NORMAL = (VIEW_MATRIX * vec4(n, 0.0)).xyz;
	// The one in the skirt wears the pale petals, the other the dark ones, once they are up.
	float pale = mix(c.b, c.a < 0.44 ? 0.62 + 0.38 * c.b : (c.a < 0.88 ? 0.34 * c.b : c.b), k);
	tint = mix(vec3(0.33, 0.17, 0.52), vec3(0.72, 0.55, 0.80), pale);
	tint = mix(tint, vec3(0.80, 0.74, 0.80), step(0.90, c.g) * step(0.3, pale));
}

void fragment() {
	vec2 q = (UV - 0.5) * 2.0;
	if (dot(q * vec2(1.0, 0.82), q * vec2(1.0, 0.82)) > 1.0 - 0.35 * smoothstep(0.2, 0.0, abs(q.x)) * step(0.3, q.y)) {
		discard;
	}
	NORMAL = FRONT_FACING ? NORMAL : -NORMAL;
	ALBEDO = tint * mix(0.62, 0.80, UV.y);
	BACKLIGHT = tint * 0.35;
	ROUGHNESS = 0.75;
	SPECULAR = 0.25;
	EMISSION = tint * vec3(0.55, 0.62, 1.0) * 0.16 * night * strength;       // the moon goes through them
}
