shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_opaque, shadows_disabled;
// Broken bits: glass, wood, stone. Each particle is cut to its own size and tumbles as it falls.
uniform vec3 color : source_color = vec3(0.6);
uniform vec3 color_b : source_color = vec3(0.5);
uniform float rough = 0.9;
uniform float spec = 0.5;
uniform float shine = 0.0; // so glass still catches the eye in the dark
uniform float thin = 1.0;  // under one, slivers
varying float age;
varying flat float tone;
varying flat float glint;

mat3 spin(vec3 a, float t) {
	float c = cos(t); float s = sin(t); float k = 1.0 - c;
	return mat3(vec3(a.x*a.x*k+c, a.y*a.x*k+a.z*s, a.z*a.x*k-a.y*s), vec3(a.x*a.y*k-a.z*s, a.y*a.y*k+c, a.z*a.y*k+a.x*s), vec3(a.x*a.z*k+a.y*s, a.y*a.z*k-a.x*s, a.z*a.z*k+c));
}

void vertex() {
	float id = float(INSTANCE_ID);
	float h1 = fract(sin(id * 12.9898) * 43758.5453);
	float h2 = fract(sin(id * 78.233) * 12543.123);
	float h3 = fract(sin(id * 39.425) * 9631.77);
	age = INSTANCE_CUSTOM.y;
	tone = h3;
	float turn = h1 * 6.28 + age * (8.0 + 22.0 * h2);
	mat3 r = spin(normalize(vec3(h1 - 0.5, h2 - 0.5, h3 - 0.5) + 0.001), turn);
	glint = pow(abs(sin(turn * 1.7 + h2 * 9.0)), 14.0);
	// A square with one corner pulled in is a triangle, near enough.
	VERTEX.xy *= vec2(thin * (0.5 + h2), 0.5 + 1.1 * h1);
	VERTEX.x *= 1.0 - UV.y * (0.6 + 0.4 * h3);
	VERTEX = r * VERTEX * (1.0 - smoothstep(0.85, 1.0, age));
	NORMAL = r * NORMAL;
}

void fragment() {
	vec3 up_v = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	float hemi = 0.42 + 0.48 * clamp(dot(normalize(NORMAL), up_v) * 0.5 + 0.5, 0.0, 1.0);
	vec3 base = mix(color, color_b, tone);
	ALBEDO = base * hemi + color * shine * (0.15 + 2.5 * glint);
}
