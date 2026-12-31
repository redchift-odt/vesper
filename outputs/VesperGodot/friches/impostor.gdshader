shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage, skip_vertex_transform;
// Trees of the distance: each is one card facing the eye that shows the picture taken from the closest
// direction (impostor_bake.gd). The pictures only hold colour, shape and occlusion: sun, sky, haze, rain
// and night light them like the real trees, at any hour.
// INSTANCE_CUSTOM: layer, chance, distance where the picture starts to appear, where it is whole.
#include "res://friches/noise.gdshaderinc"
#define FAR_CROWN
uniform float own_shade = 0.30;  // sun left on the far side of a crown
#include "res://friches/leaf_light.gdshaderinc"
#include "res://friches/air.gdshaderinc"
global uniform float wet;
uniform sampler2DArray sheets : source_color, filter_linear_mipmap, repeat_disable;     // colour, shape
uniform sampler2DArray reliefs : filter_linear_mipmap, repeat_disable;                  // normal of the tree, occlusion
uniform int around = 8;          // views around the tree
uniform int above = 3;           // rows of views, from the ground up
uniform float rise = 32.0;       // degrees between two rows
uniform vec4 frames[32];         // per tree: height of the middle, half size of the picture, spare
uniform float translucency = 0.6;
varying flat vec3 pick;          // column, row, layer
varying flat vec4 own;           // turn (cos, sin), chance, spare
varying float shown;
varying vec2 spot;

void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	float size = length(MODEL_MATRIX[1].xyz);
	vec2 turn = MODEL_MATRIX[0].xz / size;           // where the x axis of the tree points
	int layer = int(INSTANCE_CUSTOM.x + 0.5);
	vec4 f = frames[layer];
	vec3 heart = foot + vec3(0.0, f.x * size, 0.0);
	vec3 to = CAMERA_POSITION_WORLD - heart;
	float dist = distance(CAMERA_POSITION_WORLD, foot);
	shown = smoothstep(mix(INSTANCE_CUSTOM.z, INSTANCE_CUSTOM.w, 0.0), mix(INSTANCE_CUSTOM.z, INSTANCE_CUSTOM.w, 0.55), dist);
	to /= max(length(to), 0.01);
	// Direction of the eye in the frame of the tree, rounded to the closest picture.
	vec2 flat_to = vec2(to.x * turn.x + to.z * turn.y, -to.x * turn.y + to.z * turn.x);
	float yaw = atan(flat_to.x, flat_to.y) / TAU * float(around);
	yaw += (INSTANCE_CUSTOM.y - 0.5) * 0.35;         // neighbours never switch together
	float column = mod(floor(yaw + 0.5), float(around));
	float row = clamp(floor(degrees(asin(clamp(to.y, -1.0, 1.0))) / rise + 0.5), 0.0, float(above - 1));
	pick = vec3(column, row, float(layer));
	own = vec4(turn, INSTANCE_CUSTOM.y, 0.0);
	vec3 right = normalize(cross(vec3(0.0, 1.0, 0.0), to) + vec3(1e-5, 0.0, 0.0));
	vec3 up = cross(to, right);
	spot = VERTEX.xy;
	vec3 at = heart + (right * VERTEX.x + up * VERTEX.y) * f.y * size;
	if (shown <= 0.0) {
		at = heart;
	}
	VERTEX = (VIEW_MATRIX * vec4(at, 1.0)).xyz;
	NORMAL = (VIEW_MATRIX * vec4(to, 0.0)).xyz;
}

void fragment() {
	vec2 cell = clamp(vec2(spot.x, -spot.y) * 0.5 + 0.5, vec2(0.004), vec2(0.996));
	vec3 uv = vec3((pick.xy + cell) / vec2(float(around), float(above)), pick.z);
	vec4 c = texture(sheets, uv);
	vec4 r = texture(reliefs, uv);
	vec2 size = vec2(textureSize(sheets, 0).xy);
	vec2 dx = dFdx(uv.xy * size);
	vec2 dy = dFdy(uv.xy * size);
	float mip = max(0.0, 0.5 * log2(max(dot(dx, dx), dot(dy, dy))));
	// Small pictures lose their thin parts: ask for less and less cover as they shrink.
	float edge = 0.5 - clamp(mip * 0.075, 0.0, 0.26);
	float alpha = clamp((c.a - edge) / max(fwidth(c.a), 0.1) + 0.5, 0.0, 1.0);
	if (shown < 0.999) {
		float grain = hash12(floor(FRAGCOORD.xy) + 0.5);
		alpha *= smoothstep(grain - 0.3, grain + 0.3, shown * 1.6 - 0.3);
	}
	ALPHA = alpha;
	ALPHA_SCISSOR_THRESHOLD = 0.2;
	vec3 n = r.rgb * 2.0 - 1.0;
	vec3 wn = vec3(n.x * own.x - n.z * own.y, n.y, n.x * own.y + n.z * own.x);
	vec3 col = c.rgb * vec3(0.92, 1.0, 1.0) * (0.88 + 0.24 * own.z);
	col *= mix(vec3(1.0), vec3(1.08, 1.0, 0.88), fract(own.z * 7.0) * 0.5) * (1.0 - 0.22 * wet);
	ALBEDO = through_air(col, length(VERTEX));
	glass = translucency;
	shelter = r.a;
	AO = mix(r.a, 1.0, 0.3);
	AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = mix(0.75, 0.6, wet);
	SPECULAR = mix(0.2, 0.15, wet);
	shine_share = 1.0 - 0.4 * wet;
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(wn), 0.0)).xyz);
}
