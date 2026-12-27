shader_type spatial;
render_mode blend_mix, vertex_lighting, specular_disabled, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// Smoke, fire and dust. One quad per particle, eaten away by noise as it ages.
// Lit once per corner by the room it is in, so it is grey under strip lights and black in the dark.
uniform vec3 smoke_color : source_color = vec3(0.12, 0.115, 0.11);
uniform vec3 fire_color : source_color = vec3(1.0, 0.36, 0.06);
uniform float heat = 0.0;
uniform float density = 0.8;
uniform float soft = 0.6;
global uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D depth_texture : hint_depth_texture, filter_nearest;
varying float age;
varying float seed;

void vertex() {
	mat4 mv = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0], INV_VIEW_MATRIX[1], INV_VIEW_MATRIX[2], MODEL_MATRIX[3]);
	float a = INSTANCE_CUSTOM.x;
	mv = mv * mat4(vec4(cos(a), -sin(a), 0.0, 0.0), vec4(sin(a), cos(a), 0.0, 0.0), vec4(0.0, 0.0, 1.0, 0.0), vec4(0.0, 0.0, 0.0, 1.0));
	mv = mv * mat4(vec4(length(MODEL_MATRIX[0].xyz), 0.0, 0.0, 0.0), vec4(0.0, length(MODEL_MATRIX[1].xyz), 0.0, 0.0), vec4(0.0, 0.0, 1.0, 0.0), vec4(0.0, 0.0, 0.0, 1.0));
	MODELVIEW_MATRIX = mv;
	MODELVIEW_NORMAL_MATRIX = mat3(1.0);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz + vec3(0.0, 0.0, 0.7));
	age = INSTANCE_CUSTOM.y;
	seed = float(INSTANCE_ID % 97) * 0.137;
}

void fragment() {
	vec2 p = UV - 0.5;
	float r = length(p) * 2.0;
	float n = texture(noise_tex, UV * 0.55 + seed + vec2(0.0, age * 0.12)).g * 0.6 + texture(noise_tex, UV * 1.7 - seed).r * 0.4;
	float body = smoothstep(1.0, 0.25, r + (n - 0.5) * 0.9);
	float eat = smoothstep(age * 1.05 - 0.15, age * 1.05 + 0.25, n * 0.9 + 0.18);
	float a = body * eat * density * smoothstep(0.0, 0.05, age);
	float d = texture(depth_texture, SCREEN_UV).x;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d * 2.0 - 1.0, 1.0);
#else
	vec4 q = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, d, 1.0);
#endif
	float gap = (-q.z / q.w) - (-VERTEX.z);
	a *= clamp(gap / soft, 0.0, 1.0) * smoothstep(0.3, 3.0, -VERTEX.z);
	float hot = heat * pow(clamp(1.0 - age * 1.7, 0.0, 1.0), 1.6) * smoothstep(0.25, 0.75, n + (1.0 - r) * 0.35);
	vec3 c = smoke_color * (0.55 + 0.9 * n) * COLOR.rgb;
	float flame = clamp(hot * 1.6, 0.0, 1.0);
	ALBEDO = c * (1.0 - flame);
	EMISSION = mix(c * 0.05, mix(fire_color, vec3(1.0, 0.86, 0.55), hot * 0.8) * (1.0 + hot * 4.5), flame);
	ALPHA = clamp(a, 0.0, 1.0) * COLOR.a;
}
