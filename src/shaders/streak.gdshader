shader_type spatial;
render_mode blend_add, unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// Tracers, beams and shock rings.
uniform vec4 color : source_color = vec4(1.0, 0.8, 0.5, 1.0);
uniform float energy = 4.0;
uniform int shape = 0; // 0 beam along v, 1 flat ring
instance uniform float fade = 1.0;
instance uniform vec4 tone = vec4(1.0);
global uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
global uniform float game_time;

void fragment() {
	float a;
	if (shape == 0) {
		float x = abs(UV.x - 0.5) * 2.0;
		a = pow(1.0 - x, 2.5) + pow(max(1.0 - x * 3.0, 0.0), 2.0) * 1.5;
		a *= smoothstep(0.0, 0.08, UV.y) * smoothstep(1.0, 0.9, UV.y);
		a *= 0.7 + 0.6 * texture(noise_tex, vec2(UV.x * 0.3, UV.y * 2.0 - game_time * 2.5)).r;
	} else {
		float r = length(UV - 0.5) * 2.0;
		a = smoothstep(0.7, 0.95, r) * smoothstep(1.0, 0.95, r) * (0.6 + 0.8 * texture(noise_tex, UV * 1.5).g);
	}
	ALBEDO = color.rgb * tone.rgb * energy;
	ALPHA = clamp(a * fade * color.a * tone.a, 0.0, 1.0);
}
