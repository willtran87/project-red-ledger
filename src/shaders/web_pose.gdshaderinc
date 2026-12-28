// The drone's glass and opaque surfaces share one instance. Keep the row
// after the four solid-surface parameters on every pass, including dissolve.
uniform highp sampler2D rig_poses : filter_nearest, repeat_disable;
instance uniform int rig_row : instance_index(4) = 0;

// Three consecutive texels per rigid joint, packed by web_pose.gd.
mat3 read_joint(float joint_id, out vec3 offset) {
	ivec2 i = ivec2(int(joint_id + 0.5) * 3, rig_row - 1);
	vec4 a = texelFetch(rig_poses, i, 0);
	vec4 b = texelFetch(rig_poses, i + ivec2(1, 0), 0);
	vec4 c = texelFetch(rig_poses, i + ivec2(2, 0), 0);
	offset = c.yzw;
	return mat3(a.xyz, vec3(a.w, b.xy), vec3(b.zw, c.x));
}
