shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;
// Flood water: black, oily, with paper pulp near the edges.
uniform vec3 deep : source_color = vec3(0.006, 0.010, 0.011);
uniform vec3 murk : source_color = vec3(0.10, 0.085, 0.055);
uniform float clarity = 0.7;
uniform float swirl = 0.0;
uniform vec3 tint : source_color = vec3(1.0);
global uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
global uniform float game_time;
uniform sampler2D depth_texture : hint_depth_texture, filter_linear;
uniform sampler2D screen_texture : hint_screen_texture, filter_linear_mipmap;
varying vec3 wp;
float h(vec2 p) {
	return textureLod(noise_tex, p * 0.06 + vec2(game_time * 0.012, -game_time * 0.008), 0.0).r * 0.6 + textureLod(noise_tex, p * 0.17 - vec2(game_time * 0.022, game_time * 0.015), 0.0).g * 0.4;
}
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	VERTEX.y += (h(wp.xz) - 0.5) * (0.05 + swirl * 0.3);
}
void fragment() {
	vec2 e = vec2(0.08, 0.0);
	float k = 0.5 + swirl * 2.0;
	vec3 n = normalize(vec3((h(wp.xz - e.xy) - h(wp.xz + e.xy)) * k, 0.16, (h(wp.xz - e.yx) - h(wp.xz + e.yx)) * k));
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);
	vec2 off = n.xz * 0.05;
	float d = texture(depth_texture, SCREEN_UV + off).x;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	vec4 q = INV_PROJECTION_MATRIX * vec4((SCREEN_UV + off) * 2.0 - 1.0, d * 2.0 - 1.0, 1.0);
#else
	vec4 q = INV_PROJECTION_MATRIX * vec4((SCREEN_UV + off) * 2.0 - 1.0, d, 1.0);
#endif
	float gap = max(-q.z / q.w + VERTEX.z, 0.0);
	vec3 under = texture(screen_texture, SCREEN_UV + off * step(0.01, gap)).rgb;
	float t = exp(-gap / clarity);
	float foam = smoothstep(0.55, 0.75, texture(noise_tex, wp.xz * 0.5 + game_time * 0.01).g) * smoothstep(0.5, 0.0, gap);
	ALBEDO = mix(deep, murk, foam * 0.8) * tint;
	EMISSION = under * t * (1.0 - foam * 0.6) * tint;
	ROUGHNESS = mix(0.05, 0.6, foam);
	SPECULAR = 0.6;
	METALLIC = 0.0;
	ALPHA = 1.0;
}
