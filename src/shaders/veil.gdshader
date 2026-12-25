shader_type canvas_item;
// Over the whole view: hurt, nearly gone, protected, gone.
uniform float hurt = 0.0;
uniform float low = 0.0;
uniform float bound = 0.0;
uniform float rapid = 0.0;
uniform float dead = 0.0;
void fragment() {
	vec2 q = (UV - 0.5) * vec2(1.25, 1.1);
	float e = smoothstep(0.28, 0.78, length(q));
	vec3 c = mix(vec3(0.62, 0.0, 0.02), vec3(0.35, 0.0, 0.01), e);
	float a = e * (hurt * 1.1 + low * 0.3) + hurt * 0.04;
	c = mix(c, vec3(1.0, 0.85, 0.8), bound * 0.6);
	a = max(a, bound * e * 0.55);
	c = mix(c, vec3(1.0, 0.7, 0.2), rapid * (1.0 - bound));
	a = max(a, rapid * e * 0.3);
	c = mix(c, vec3(0.16, 0.0, 0.01), dead);
	a = max(a, dead * (0.35 + 0.6 * e));
	COLOR = vec4(c, clamp(a, 0.0, 0.95));
}
