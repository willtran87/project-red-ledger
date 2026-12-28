extends RefCounted
## A rigid mesh needs its different materials in the colour pass. An opaque
## shadow only depends on the geometry, normal bias and (for a rig) joint IDs.
## Group only surfaces that move and disappear together.

const BATCH := &"_opaque_shadow"


static func _eligible(source: MeshInstance3D, posed: bool) -> bool:
	var mesh := source.mesh as ArrayMesh
	if mesh == null or source.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_ON:
		return false
	var shader := "surface_local.gdshader" if posed else "surface.gdshader"
	for i in mesh.get_surface_count():
		var mat := source.get_active_material(i) as ShaderMaterial
		# Glass, cutouts and custom depth rules stay with the original mesh.
		if not mat or not mat.shader or mat.shader.resource_path.get_file() != shader:
			return false
		if mesh.surface_get_primitive_type(i) != Mesh.PRIMITIVE_TRIANGLES:
			return false
	return true


static func pack(source: MeshInstance3D, posed := false) -> ArrayMesh:
	if not _eligible(source, posed) or source.mesh.get_surface_count() < 2:
		return null
	var surfaces := []
	for i in source.mesh.get_surface_count():
		surfaces.append(source.mesh.surface_get_arrays(i))
	return _combine(surfaces, posed)


## The room shell, each door leaf and each shelf carriage have their own
## coordinate space. Never combine across visibility or moving boundaries.
static func batch_fixed_group(sources: Array[MeshInstance3D]) -> void:
	var group: Array[MeshInstance3D] = []
	for mi in sources:
		if not _eligible(mi, false) or not mi.visible or mi.transform != Transform3D.IDENTITY:
			continue
		if mi.visibility_range_begin != 0 or mi.visibility_range_end != 0:
			continue
		if not group.is_empty() and (mi.layers != group[0].layers or mi.get_parent() != group[0].get_parent()):
			continue
		group.append(mi)
	if group.size() < 2:
		return
	var surfaces := []
	for mi in group:
		for i in mi.mesh.get_surface_count():
			surfaces.append(mi.mesh.surface_get_arrays(i))
	var mesh := _combine(surfaces, false)
	if mesh:
		var caster := _caster(group[0], mesh)
		group[0].get_parent().add_child(caster)
		for mi in group:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


static func _combine(surfaces: Array, posed: bool) -> ArrayMesh:
	var vertices := PackedVector3Array()
	var normals := PackedVector3Array()
	var joints := PackedVector2Array()
	var indices := PackedInt32Array()
	for surface: Array in surfaces:
		var offset := vertices.size()
		if surface[Mesh.ARRAY_INDEX] == null or surface[Mesh.ARRAY_NORMAL] == null:
			return null
		vertices.append_array(surface[Mesh.ARRAY_VERTEX])
		normals.append_array(surface[Mesh.ARRAY_NORMAL])
		if posed:
			joints.append_array(surface[Mesh.ARRAY_TEX_UV2])
		var src: PackedInt32Array = surface[Mesh.ARRAY_INDEX]
		var start := indices.size()
		indices.resize(start + src.size())
		for j in src.size():
			indices[start + j] = offset + src[j]
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = indices
	if posed:
		arrays[Mesh.ARRAY_TEX_UV2] = joints
	var result := ArrayMesh.new()
	result.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	result.surface_set_material(0, Mats.get_mat("steel_dark", "skinned" if posed else "local"))
	return result


static func _caster(source: MeshInstance3D, mesh: ArrayMesh) -> MeshInstance3D:
	var caster := MeshInstance3D.new()
	caster.mesh = mesh
	caster.skeleton = NodePath("")
	caster.layers = source.layers
	caster.gi_mode = source.gi_mode
	caster.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	return caster


static func attach(source: MeshInstance3D, mesh: ArrayMesh, row := 0) -> void:
	if not mesh:
		return
	var caster := _caster(source, mesh)
	caster.custom_aabb = source.custom_aabb
	if row > 0:
		caster.set_instance_shader_parameter("rig_row", row)
	source.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	source.set_meta(BATCH, caster)
	source.add_child(caster)


static func set_dissolve(source: MeshInstance3D, active: bool) -> void:
	if source.has_meta(BATCH):
		var caster: MeshInstance3D = source.get_meta(BATCH)
		caster.visible = not active
		source.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if active else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
