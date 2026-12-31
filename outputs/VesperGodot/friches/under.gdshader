shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;
// Ferns, nettles, flowers: every plant of the undergrowth in one texture array (layer in UV2.x).
#define LAYERS
#include "res://friches/leaf.gdshaderinc"
