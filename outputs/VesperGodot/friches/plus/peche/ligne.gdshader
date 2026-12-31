shader_type spatial;
render_mode blend_mix, cull_disabled, unshaded, shadows_disabled, depth_draw_never, fog_disabled;
// The silk line, from the tip of the rod to the float: a strip that is never thinner than a pixel.
// UV.x: along, UV.y: side. It sags when slack, shivers when it is tight.
uniform vec3 from;
uniform vec3 to;
uniform float sag = 0.3;
uniform float shiver = 0.0;
uniform float level = -1000.0;         // the water it rests on
uniform float thick = 0.0016;
uniform vec3 tint : source_color = vec3(0.86, 0.84, 0.74);
uniform float day = 1.0;
uniform float loop_out = 0.0;          // unrolling, during the cast
global uniform float night;
varying float faint;

vec3 at(float t, float time) {
	vec3 p = mix(from, to, t);
	float belly = 4.0 * t * (1.0 - t);
	p.y -= sag * belly;
	p.y += loop_out * sin(t * PI) * (1.0 + 0.6 * sin(t * 9.0));
	p += vec3(sin(time * 71.0 + t * 40.0), cos(time * 83.0 + t * 46.0), sin(time * 67.0)) * shiver * belly;
	p.y = max(p.y, level + 0.012);
	return p;
}

void vertex() {
	float t = UV.x;
	vec3 p = (VIEW_MATRIX * vec4(at(t, TIME), 1.0)).xyz;
	vec3 q = (VIEW_MATRIX * vec4(at(min(t + 0.02, 1.02), TIME), 1.0)).xyz;
	vec2 way = q.xy / max(-q.z, 0.01) - p.xy / max(-p.z, 0.01);
	way = length(way) > 1e-6 ? normalize(way) : vec2(1.0, 0.0);
	float pixel = -p.z * 2.0 / (PROJECTION_MATRIX[1][1] * VIEWPORT_SIZE.y);
	pixel = abs(pixel);
	float w = max(thick, pixel * 1.7);
	faint = clamp(thick / (pixel * 1.7), 0.62, 1.0);
	p.xy += vec2(-way.y, way.x) * (UV.y - 0.5) * w;
	POSITION = PROJECTION_MATRIX * vec4(p, 1.0);
}

void fragment() {
	ALBEDO = tint * mix(day, day * 0.16, night);
	ALPHA = 0.85 * faint * smoothstep(0.0, 0.35, 1.0 - abs(UV.y * 2.0 - 1.0));
}
