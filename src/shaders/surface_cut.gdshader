shader_type spatial;
render_mode cull_disabled, depth_prepass_alpha;
#define CUT
#define GONE
#include "res://src/shaders/surface.gdshaderinc"
