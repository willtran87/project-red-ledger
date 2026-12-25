shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled;
// Distant buildings at night: a grid of windows, a few of them lit, all of it drowned in rain haze.

uniform vec3 haze : source_color = vec3(0.045, 0.055, 0.075);
uniform float depth = 170.0;

varying vec3 at;
varying vec3 face;
varying flat float seed;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	face = NORMAL;
	seed = float(INSTANCE_ID) * 7.13 + 3.0;
}

void fragment() {
	vec3 col = vec3(0.006, 0.008, 0.012);
	if (abs(face.y) < 0.5) {
		vec2 p = vec2(abs(face.x) > 0.5 ? at.z : at.x, at.y) / vec2(1.5 + fract(seed * 0.37) * 1.3, 3.1);
		vec2 c = floor(p);
		vec2 f = fract(p);
		vec2 w = fwidth(p);
		vec2 e = smoothstep(vec2(0.16, 0.34) - w, vec2(0.16, 0.34) + w, f) * (1.0 - smoothstep(vec2(0.86, 0.80) - w, vec2(0.86, 0.80) + w, f));
		float r = h21(c + seed);
		float floor_on = step(0.86, h21(vec2(c.y, seed)));  // whole floors left on
		float lit = max(step(0.88, r), floor_on * step(0.25, r));
		vec3 tone = mix(vec3(1.0, 0.68, 0.34), vec3(0.72, 0.86, 1.0), step(0.6, h21(c.yx + seed)));
		col += tone * lit * e.x * e.y * (0.1 + 0.42 * h21(c + 9.0) * h21(c + 4.0));
	}
	float d = length(VERTEX);
	float low = smoothstep(10.0, -45.0, at.y);
	vec3 glow = haze + vec3(0.09, 0.045, 0.02) * low;
	ALBEDO = mix(col, glow, clamp(1.0 - exp(-d / depth) + low * 0.35, 0.0, 1.0));
}
