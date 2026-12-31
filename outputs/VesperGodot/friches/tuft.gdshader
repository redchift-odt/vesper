shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;
// Seed heads and dead leaves: scanned pictures cut out by their alpha.
#define CUT
#include "res://friches/cover.gdshaderinc"
