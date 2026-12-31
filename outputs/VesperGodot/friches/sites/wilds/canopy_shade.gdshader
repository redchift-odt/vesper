shader_type spatial;
render_mode cull_disabled, unshaded, shadows_disabled;
// Shadow of the great crowns: bare silhouette of the sprays.
uniform sampler2D atlas : source_color, filter_linear_mipmap, repeat_disable;
void fragment() {
	if (texture(atlas, UV).a < 0.36) {
		discard;
	}
}
