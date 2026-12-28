shader_type spatial;
render_mode blend_mix, unshaded, cull_disabled, depth_draw_never, shadows_disabled;

uniform vec4 albedo_color : source_color = vec4(0.55, 0.63, 0.62, 0.10);
uniform float rough = 0.04;
uniform float spec = 0.9;
uniform vec3 emission_color : source_color = vec3(0.0);
uniform float emission_energy = 0.0;
uniform bool held = false;
uniform float view_fov = 62.0;

#include "web_pose.gdshaderinc"

void vertex() {
	if (rig_row > 0) {
		vec3 offset;
		mat3 joint = read_joint(UV2.x, offset);
		VERTEX = joint * VERTEX + offset;
		NORMAL = normalize(joint * NORMAL);
	}
	if (held) {
		Z_CLIP_SCALE = 0.25;
		float aspect = PROJECTION_MATRIX[1][1] / PROJECTION_MATRIX[0][0];
		float f = sign(PROJECTION_MATRIX[1][1]) / tan(view_fov * PI / 360.0);
		PROJECTION_MATRIX[0][0] = f / aspect;
		PROJECTION_MATRIX[1][1] = f;
	} else {
		Z_CLIP_SCALE = 1.0;
	}
}

void fragment() {
	vec3 n = normalize(NORMAL);
	vec3 v = normalize(VIEW);
	float fres = pow(1.0 - abs(dot(n, v)), 3.0);
	vec3 up_v = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	float hemi = 0.55 + 0.45 * clamp(dot(n, up_v) * 0.5 + 0.5, 0.0, 1.0);
	vec3 sheen = vec3(0.75, 0.86, 0.90) * fres * (1.0 - rough) * spec * 0.55;
	ALBEDO = albedo_color.rgb * hemi + sheen + emission_color * emission_energy;
	ALPHA = clamp(albedo_color.a + fres * 0.22 * (1.0 - rough), 0.0, 1.0);
}
