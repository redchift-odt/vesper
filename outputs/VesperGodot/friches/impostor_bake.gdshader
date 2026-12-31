shader_type spatial;
render_mode unshaded, cull_disabled, fog_disabled;
// Used by impostor_bake.gd only: shows the colour, then the normals and occlusion, of a tree part.
uniform sampler2D atlas : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D atlas_n : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint = vec3(1.0);
uniform bool leaf = true;
uniform bool plain = false;        // limbs: only their tint
uniform int show = 0;              // 0 colour, 1 normals, 2 occlusion, 3 depth
uniform float half_size = 20.0;    // metres from the middle of the picture to its edge
uniform float cut = 0.45;          // fine leaves need less, or the picture is barer than the tree
uniform float veil = 1.0;          // light left to wood that hides behind leaves
varying vec3 wn;
varying vec3 tu;
varying vec3 tv;

void vertex() {
	wn = NORMAL;
	tu = TANGENT;
	tv = BINORMAL;
}

void fragment() {
	vec4 c = plain ? vec4(1.0) : texture(atlas, UV);
	if (leaf && c.a < cut) {
		discard;
	}
	vec3 n = plain ? vec3(0.0) : texture(atlas_n, UV).rgb * 2.0 - 1.0;
	vec3 w = normalize(normalize(wn) + (normalize(tu) * n.x + normalize(tv) * n.y) * 0.8);
	if (show > 0) {
		// Written as it is: the picture is read back without any curve.
		vec3 v = show == 1 ? w * 0.5 + 0.5 : vec3(show == 2 ? COLOR.r * veil : clamp((-VERTEX.z - 150.0) / (2.0 * half_size) + 0.5, 0.0, 1.0));
		ALBEDO = mix(v / 12.92, pow((v + 0.055) / 1.055, vec3(2.4)), step(0.04045, v));
	} else {
		ALBEDO = c.rgb * tint * mix(0.62, 1.0, smoothstep(0.3, 1.0, veil));
	}
}
