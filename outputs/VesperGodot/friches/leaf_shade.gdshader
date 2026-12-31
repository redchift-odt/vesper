shader_type spatial;
render_mode cull_disabled, unshaded, shadows_disabled;
#include "res://friches/leaf_shadow.gdshaderinc"
uniform sampler2D atlas : source_color, filter_linear_mipmap, repeat_disable;

void fragment() {
	if (texture(atlas, UV).a < 0.42) {
		discard;
	}
}
