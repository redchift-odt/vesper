shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Grass blades and pebbles: solid geometry, nothing to cut out.
#include "res://friches/cover.gdshaderinc"
