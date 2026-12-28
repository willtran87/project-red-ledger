// Every solid surface in the game. Vertex colour: r edge wear, g occlusion, b grime, a emission.
uniform sampler2D tex_a : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
uniform sampler2D tex_n : filter_linear_mipmap, repeat_enable;
#else
uniform sampler2D tex_n : filter_linear_mipmap_anisotropic, repeat_enable;
#endif
uniform float tile = 1.0;
uniform vec3 tint : source_color = vec3(1.0);
uniform float tint_metal = 0.0;
uniform float metal_scale = 1.0;
uniform float rough_mul = 1.0;
uniform float rough_add = 0.0;
uniform float normal_scale = 1.0;
uniform float wear_amount = 0.7;
uniform vec3 wear_color : source_color = vec3(0.55, 0.54, 0.52);
uniform float wear_metal = 0.9;
uniform float ink_amount = 1.0;
uniform float macro = 0.25;
uniform vec3 emission : source_color = vec3(0.0);
uniform float emission_energy = 0.0;
uniform bool local_space = false;
uniform float spec = 0.5;

global uniform float ink_level;
global uniform sampler2D ink_tex : filter_linear_mipmap_anisotropic, repeat_enable;
global uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
global uniform float wet_height;
global uniform vec3 fill_light;  // a floor under the darkness, stronger from above
global uniform float game_time;

instance uniform float hit_flash = 0.0;
instance uniform vec4 glow = vec4(0.0);
instance uniform float dissolve = 0.0;
instance uniform float power = 1.0;

varying vec3 wpos;
varying vec3 wnrm;

varying float wy;
#if defined(WORLD_STATIC) && CURRENT_RENDERER == RENDERER_COMPATIBILITY
uniform bool held = false;
#elif defined(HELD)
const bool held = true;
#endif
#if (defined(WORLD_STATIC) || defined(LOCAL)) && CURRENT_RENDERER == RENDERER_COMPATIBILITY
#define HAS_EMBER
uniform bool ember = false;
#elif defined(EMBER)
#define HAS_EMBER
const bool ember = true;
#endif
#if defined(HELD) || (defined(WORLD_STATIC) && CURRENT_RENDERER == RENDERER_COMPATIBILITY)
uniform float view_fov = 62.0;
#endif

#if defined(LOCAL) && CURRENT_RENDERER == RENDERER_COMPATIBILITY
#include "web_pose.gdshaderinc"
#endif

void vertex() {
#if defined(LOCAL) && CURRENT_RENDERER == RENDERER_COMPATIBILITY
	// Rigid joints use one transform each, packed by web_pose.gd. Detached
	// pieces and other ordinary dissolves keep their original local vertices.
	if (rig_row > 0) {
		vec3 offset;
		mat3 joint = read_joint(UV2.x, offset);
		VERTEX = joint * VERTEX + offset;
		NORMAL = normalize(joint * NORMAL);
		TANGENT = normalize(joint * TANGENT);
		BINORMAL = normalize(joint * BINORMAL);
	}
#endif
	vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wy = w.y;
#ifdef LOCAL
	wpos = VERTEX; // things that move carry their own dirt with them
#else
	wpos = local_space ? VERTEX : w;
#endif
#if defined(HELD) || (defined(WORLD_STATIC) && CURRENT_RENDERER == RENDERER_COMPATIBILITY)
	Z_CLIP_SCALE = held ? 0.25 : 1.0; // draw held weapons nearer so walls never cut through them
	if (held) {
		float aspect = PROJECTION_MATRIX[1][1] / PROJECTION_MATRIX[0][0];
		float f = sign(PROJECTION_MATRIX[1][1]) / tan(view_fov * PI / 360.0);
		PROJECTION_MATRIX[0][0] = f / aspect;
		PROJECTION_MATRIX[1][1] = f;
	}
#endif
	wnrm = normalize(mat3(MODEL_MATRIX) * NORMAL);
}

void fragment() {
	vec2 uv = UV / tile;
	vec4 a = texture(tex_a, uv);
	vec4 n = texture(tex_n, uv);
	float metal = clamp(a.a * 2.0 - 1.0, 0.0, 1.0) * metal_scale;
	float ao = clamp(n.a * 2.0 - 1.0, 0.0, 1.0);
	vec3 col = a.rgb;
	float rough = clamp(n.b * rough_mul + rough_add, 0.03, 1.0);

	// Large, slow variation so nothing reads as a repeated tile.
	vec2 p = abs(wnrm.y) > 0.7 ? wpos.xz : (abs(wnrm.x) > 0.7 ? wpos.zy : wpos.xy);
	float lvl = ink_level * ink_amount;
	vec3 big = vec3(0.5);
	vec3 mid = vec3(0.5);
	if (macro > 0.001 || wear_amount > 0.001 || lvl > 0.001 || wet_height > -90.0) {
		big = texture(noise_tex, p * 0.071).rgb;
		mid = texture(noise_tex, p * 0.43 + 0.3).rgb;
	}
	float m = big.b * 0.6 + mid.g * 0.4;
	col *= mix(1.0, 0.62 + 0.76 * m, macro);
	rough = clamp(rough + (m - 0.5) * macro * 0.35, 0.03, 1.0);

	// Tint paint and cloth, but not bare metal showing through the chips.
	col *= mix(tint, mix(vec3(1.0), tint, tint_metal), clamp(a.a * 2.0 - 1.0, 0.0, 1.0));

	// Worn edges.
	float wear = 0.0;
	if (wear_amount > 0.001) {
		wear = smoothstep(0.35, 0.65, COLOR.r * (0.45 + 0.9 * mid.r)) * wear_amount;
		col = mix(col, wear_color * (0.7 + 0.6 * mid.g), wear);
		metal = mix(metal, wear_metal, wear);
		rough = mix(rough, 0.34, wear * 0.7);
	}

	// Dirt settles where air does not move.
	float grime = clamp(COLOR.b * (0.5 + 1.2 * mid.b), 0.0, 1.0);
	col *= mix(vec3(1.0), vec3(0.34, 0.30, 0.25), grime * 0.85);
	rough = mix(rough, 0.95, grime * 0.6);

	// Wet below the flood line.
	if (wet_height > -90.0) {
		float wet = smoothstep(0.35, -0.1, wy - wet_height - 0.25 * mid.r);
		col *= mix(1.0, 0.5, wet);
		rough = mix(rough, 0.08 + 0.2 * mid.g, wet * 0.85);
	}

	vec3 nm = vec3(n.rg, 1.0);

	// The ledger. Figures appear where the noise says, then run.
	vec3 emi = emission * emission_energy;
	if (lvl > 0.001) {
		vec4 ik = texture(ink_tex, UV / 3.1);
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
		float nz = big.b * 0.75 + mid.b * 0.25;
#else
		float nz = texture(noise_tex, p * 0.045 + 0.17).b * 0.75 + mid.b * 0.25;
#endif
		float zone = smoothstep(1.0 - lvl, 1.0 - lvl + 0.10, nz);
		float drip = smoothstep(1.0 - lvl * 0.8, 1.0 - lvl * 0.8 + 0.08, nz);
		float ink = clamp(ik.r * zone + ik.g * drip * 0.8, 0.0, 1.0);
		col = mix(col, vec3(0.42, 0.008, 0.016), ink * 0.94);
		rough = mix(rough, 0.18, ink * 0.8);
		metal = mix(metal, 0.0, ink);
		float pulse = 0.55 + 0.45 * sin(game_time * 1.7 + wpos.x * 0.8 + wpos.y * 1.3 + wpos.z * 0.6);
		emi += vec3(0.9, 0.02, 0.03) * ink * smoothstep(0.35, 1.0, lvl) * 0.5 * pulse;
	}

#ifdef CUT
	ALPHA = smoothstep(0.35, 0.6, ao);
	ALPHA_SCISSOR_THRESHOLD = 0.5;
	ao = 1.0;
#endif
#ifdef HAS_EMBER
	if (ember) {
		float heat = pow(1.0 - smoothstep(0.0, 0.42, ao), 2.0);
		float breathe = 0.6 + 0.4 * sin(game_time * 2.3 + big.r * 14.0 + wpos.y * 2.0);
		emi += mix(vec3(1.0, 0.13, 0.01), vec3(1.0, 0.62, 0.18), heat) * heat * breathe * emission_energy;
		ao = 1.0;
	}
#endif

	// Only for things that can burn away. Merely being able to discard makes a surface run all of
	// this again for every depth and shadow pass, so walls, floors and furniture do without.
#ifdef GONE
	if (dissolve > 0.0) {
		float d = mid.r * 0.6 + texture(noise_tex, p * 2.1).r * 0.4;
		if (d < dissolve * 1.15 - 0.05) { discard; }
		emi += vec3(1.0, 0.18, 0.05) * smoothstep(dissolve * 1.15 + 0.05, dissolve * 1.15 - 0.05, d) * 6.0;
	}
#endif

	ALBEDO = col;
	METALLIC = metal;
	ROUGHNESS = rough;
	SPECULAR = spec;
	NORMAL_MAP = nm;
	NORMAL_MAP_DEPTH = normal_scale * mix(1.0, 0.25, wear);
	AO = ao * mix(0.35, 1.0, COLOR.g);
	AO_LIGHT_AFFECT = 0.35;
	float up = wnrm.y;
#if defined(WORLD_STATIC) && CURRENT_RENDERER != RENDERER_COMPATIBILITY
	EMISSION = col * fill_light * (0.62 + 0.38 * up) * AO + emi * COLOR.a * power;
#else
	vec3 em_out = col * fill_light * (0.62 + 0.38 * up) * AO + emi * COLOR.a * power;
	if (glow.a > 0.001 || hit_flash > 0.001) {
		float rim = 1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0);
		float rim2 = rim * rim;
		em_out += glow.rgb * glow.a * (0.05 + rim2) + vec3(1.0, 0.9, 0.8) * hit_flash * (0.16 + 1.1 * rim2);
	}
	EMISSION = em_out;
#endif
}
