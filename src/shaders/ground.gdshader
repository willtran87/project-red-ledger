shader_type spatial;
render_mode blend_mix, unshaded, cull_disabled, depth_draw_never, shadows_disabled;
uniform int shape = 0;
uniform float k = 0.0;
global uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
global uniform float game_time;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float n = texture(noise_tex, wp.xz * 0.35 + game_time * 0.1).g;
	vec3 c; float a;
	if (shape == 0) {
		float w = smoothstep(0.72, 0.96, r) * smoothstep(1.0, 0.97, r);
		a = w * (0.5 + 0.9 * n) * (1.0 - k * 0.7);
		c = mix(vec3(1.0, 0.1, 0.05), vec3(1.0, 0.75, 0.4), smoothstep(0.9, 0.98, r)) * 5.0;
	} else if (shape == 1) {
		float e = smoothstep(1.0, 0.75, r + (n - 0.5) * 0.5);
		float hot = smoothstep(0.35, 0.8, texture(noise_tex, wp.xz * 0.8 - vec2(game_time * 0.15, 0.0)).r);
		a = e * smoothstep(0.0, 0.06, k) * smoothstep(1.0, 0.85, k);
		c = mix(vec3(0.16, 0.004, 0.006), vec3(3.8, 0.55, 0.08), hot * hot);
	} else {
		float ring = smoothstep(0.92, 0.96, r) * smoothstep(1.0, 0.97, r);
		float fill = smoothstep(k + 0.02, k - 0.02, r) * 0.28;
		float ang = atan(p.y, p.x);
		float tick = step(0.8, sin(ang * 16.0 + game_time * 3.0)) * smoothstep(0.78, 0.8, r) * smoothstep(0.88, 0.86, r);
		a = (ring + tick * 0.8 + fill) * step(r, 1.0);
		c = vec3(1.0, 0.08, 0.1) * 4.0;
	}
	ALBEDO = c;
	ALPHA = clamp(a, 0.0, 1.0);
}
