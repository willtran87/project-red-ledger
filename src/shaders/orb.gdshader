shader_type spatial;
render_mode unshaded, shadows_disabled, blend_mix, cull_back, depth_draw_opaque;
// A ball of something hot, boiling.
uniform vec4 color : source_color = vec4(1.0, 0.4, 0.1, 1.0);
global uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
global uniform float game_time;
varying vec3 lp;
void vertex() {
	lp = VERTEX;
	float n = textureLod(noise_tex, VERTEX.xy * 0.35 + VERTEX.z * 0.2 + game_time * 0.6, 0.0).r;
	VERTEX *= 0.8 + 0.5 * n;
}
void fragment() {
	float f = clamp(dot(NORMAL, VIEW), 0.0, 1.0);
	float n = texture(noise_tex, lp.xy * 0.4 + vec2(lp.z * 0.3, -game_time * 1.3)).g;
	vec3 hot = mix(color.rgb, vec3(1.0, 0.95, 0.85), smoothstep(0.55, 1.0, f * (0.6 + 0.7 * n)));
	ALBEDO = hot * mix(1.5, 9.0, f * f);
	ALPHA = smoothstep(0.0, 0.45, f + n * 0.35 - 0.12);
}
