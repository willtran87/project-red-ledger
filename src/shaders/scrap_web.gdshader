shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_opaque, shadows_disabled;
// Scraps of paper. Each particle takes one of sixteen torn forms and tumbles.
uniform sampler2D tex : source_color, filter_linear_mipmap;
uniform vec3 burn : source_color = vec3(0.0);
varying float age;
varying flat vec2 cell;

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
	vec3 ax = normalize(vec3(h1 - 0.5, h2 - 0.5, h3 - 0.5) + 0.001);
	mat3 r = spin(ax, h1 * 6.28 + age * (6.0 + 14.0 * h2) * (1.0 - age * 0.55));
	VERTEX.z += 0.25 * (VERTEX.x * VERTEX.x) * 4.0 * (h3 - 0.5);
	VERTEX = r * (VERTEX * (0.6 + 0.8 * h2));
	NORMAL = r * NORMAL;
	cell = vec2(floor(h1 * 4.0), floor(h3 * 4.0));
}

void fragment() {
	vec4 c = texture(tex, (UV + cell) * 0.25);
	if (c.a < 0.5 || age > 0.9 + 0.1 * fract(cell.x * 0.37)) { discard; }
	vec3 up_v = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	float hemi = 0.48 + 0.42 * abs(dot(normalize(NORMAL), up_v));
	vec3 base = mix(c.rgb, c.rgb * 0.1, step(0.01, burn.r) * smoothstep(0.1, 0.6, age + UV.x * 0.4));
	vec3 glow = burn * smoothstep(0.25, 0.0, abs(age + UV.x * 0.4 - 0.35)) * 6.0;
	ALBEDO = base * hemi + glow;
}
