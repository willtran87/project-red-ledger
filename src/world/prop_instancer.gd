class_name PropInstancer
extends RefCounted
## Batches repeated intact Breakable/static props within a room into per-material
## MultiMeshInstance3D draw calls while preserving authored geometry attributes,
## exact collision bodies, conditional visibility, and per-prop destructibility.

const HIDDEN_XF := Transform3D(Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO), Vector3(0.0, -9999.0, 0.0))


static func batch_room(room_node: Node3D, props: Array) -> Array[MultiMeshInstance3D]:
	var groups := {}
	for rn: Variant in props:
		if not (rn is Node3D) or not is_instance_valid(rn):
			continue
		var n := rn as Node3D
		if not n.has_meta("prop") or n.get_meta("live", false) or n.get_meta("merge_static", false) or n.has_meta("gone"):
			continue
		if n.has_meta("_mm_refs"):
			continue
		var mis := _collect_meshes(n)
		if mis.is_empty():
			continue
		var sig := _mesh_signature(mis)
		if sig == "":
			continue
		var key := "%s|%s" % [str(n.get_meta("prop")), sig]
		if not groups.has(key):
			groups[key] = []
		groups[key].append(n)

	var created: Array[MultiMeshInstance3D] = []
	for key: String in groups:
		var group: Array = groups[key]
		if group.size() < 2:
			continue
		var proto := group[0] as Node3D
		var proto_mis := _collect_meshes(proto)
		var buckets := _build_buckets(proto, proto_mis)
		if buckets.is_empty():
			continue

		# Compute room-relative transform for every instance in the group.
		var count := group.size()
		var xfs: Array[Transform3D] = []
		var vis_flags: Array[bool] = []
		xfs.resize(count)
		vis_flags.resize(count)
		for i in count:
			var n := group[i] as Node3D
			xfs[i] = _xf_to_ancestor(n, room_node)
			vis_flags[i] = n.visible

		var mms: Array[MultiMesh] = []
		for bk: Dictionary in buckets:
			var arr := []
			arr.resize(Mesh.ARRAY_MAX)
			arr[Mesh.ARRAY_VERTEX] = bk.v
			if bk.has_n and (bk.n as PackedVector3Array).size() == (bk.v as PackedVector3Array).size():
				arr[Mesh.ARRAY_NORMAL] = bk.n
			if bk.has_t and (bk.t as PackedFloat32Array).size() == (bk.v as PackedVector3Array).size() * 4:
				arr[Mesh.ARRAY_TANGENT] = bk.t
			if bk.has_uv and (bk.uv as PackedVector2Array).size() == (bk.v as PackedVector3Array).size():
				arr[Mesh.ARRAY_TEX_UV] = bk.uv
			if (bk.c as PackedColorArray).size() == (bk.v as PackedVector3Array).size():
				arr[Mesh.ARRAY_COLOR] = bk.c
			arr[Mesh.ARRAY_INDEX] = bk.i

			var am := ArrayMesh.new()
			am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
			am.surface_set_material(0, bk.mat)

			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = am
			mm.instance_count = count
			for i in count:
				mm.set_instance_transform(i, xfs[i] if vis_flags[i] else HIDDEN_XF)

			var mmi := MultiMeshInstance3D.new()
			mmi.name = "mm_%s_%d" % [str(proto.get_meta("prop")), created.size()]
			mmi.multimesh = mm
			mmi.layers = bk.layers
			mmi.cast_shadow = bk.cast
			mmi.gi_mode = bk.gi_mode
			if bk.vis_end > 0.0:
				mmi.visibility_range_end = bk.vis_end
			room_node.add_child(mmi)
			created.append(mmi)
			mms.append(mm)

		# Attach lightweight handles and remove redundant per-instance MeshInstance3Ds.
		for i in count:
			var n := group[i] as Node3D
			var refs: Array = []
			for mm in mms:
				refs.append([mm, i, xfs[i]])
			n.set_meta("_mm_refs", refs)
			for mi in _collect_meshes(n):
				var p := mi.get_parent()
				if p:
					for ch in mi.get_children():
						var ch_xf := _xf_to_ancestor(ch as Node3D, n) if ch is Node3D else Transform3D.IDENTITY
						mi.remove_child(ch)
						n.add_child(ch)
						if ch is Node3D:
							(ch as Node3D).transform = ch_xf
					p.remove_child(mi)
				mi.free()

	return created


static func set_node_visible(n: Node3D, vis: bool) -> void:
	if not is_instance_valid(n) or not n.has_meta("_mm_refs"):
		return
	var refs: Array = n.get_meta("_mm_refs")
	for ref: Array in refs:
		var mm := ref[0] as MultiMesh
		if mm != null:
			mm.set_instance_transform(ref[1] as int, (ref[2] as Transform3D) if vis else HIDDEN_XF)


static func has_instanced_mesh(n: Node3D) -> bool:
	return is_instance_valid(n) and n.has_meta("_mm_refs")


static func _collect_meshes(n: Node3D) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	if n is MeshInstance3D:
		out.append(n)
	for child in n.find_children("*", "MeshInstance3D", true, false):
		out.append(child as MeshInstance3D)
	return out


static func _mesh_signature(mis: Array[MeshInstance3D]) -> String:
	var parts := PackedStringArray()
	var total_surf := 0
	for mi in mis:
		if not mi.visible or mi.mesh == null or mi.skin != null:
			return ""
		var sc := mi.mesh.get_surface_count()
		if sc == 0:
			return ""
		for si in sc:
			if mi.mesh is ArrayMesh and (mi.mesh as ArrayMesh).surface_get_primitive_type(si) != Mesh.PRIMITIVE_TRIANGLES:
				return ""
			if mi.get_active_material(si) == null:
				return ""
			total_surf += 1
		parts.append("%d:%d:%d:%d" % [mi.cast_shadow, mi.layers, mi.gi_mode, sc])
	if total_surf == 0:
		return ""
	return ",".join(parts)


static func _build_buckets(proto: Node3D, mis: Array[MeshInstance3D]) -> Array:
	var buckets := {}
	for mi in mis:
		var rel_xf := _xf_to_ancestor(mi, proto)
		var normal_basis := rel_xf.basis.inverse().transposed()
		var tan_basis := rel_xf.basis
		var det_sign := 1.0 if rel_xf.basis.determinant() >= 0.0 else -1.0
		var sc := mi.mesh.get_surface_count()
		for si in sc:
			var mat := mi.get_active_material(si)
			var arr := mi.mesh.surface_get_arrays(si)
			var src_v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			if src_v.is_empty():
				continue
			var key := "%d|%d|%d|%d" % [mat.get_instance_id(), mi.cast_shadow, mi.layers, mi.gi_mode]
			if not buckets.has(key):
				buckets[key] = {
					"mat": mat,
					"cast": mi.cast_shadow,
					"layers": mi.layers,
					"gi_mode": mi.gi_mode,
					"vis_end": mi.visibility_range_end,
					"v": PackedVector3Array(),
					"n": PackedVector3Array(),
					"t": PackedFloat32Array(),
					"uv": PackedVector2Array(),
					"c": PackedColorArray(),
					"i": PackedInt32Array(),
					"has_n": true,
					"has_t": true,
					"has_uv": true,
				}
			var bk: Dictionary = buckets[key]
			bk.vis_end = maxf(bk.vis_end, mi.visibility_range_end)

			var base_v: int = (bk.v as PackedVector3Array).size()
			var src_n = arr[Mesh.ARRAY_NORMAL]
			var src_t = arr[Mesh.ARRAY_TANGENT]
			var src_uv = arr[Mesh.ARRAY_TEX_UV]
			var src_c = arr[Mesh.ARRAY_COLOR]
			var src_i = arr[Mesh.ARRAY_INDEX]

			var v_out := bk.v as PackedVector3Array
			v_out.resize(base_v + src_v.size())
			for k in src_v.size():
				v_out[base_v + k] = rel_xf * src_v[k]
			bk.v = v_out

			if src_n is PackedVector3Array and src_n.size() == src_v.size() and bk.has_n:
				var n_out := bk.n as PackedVector3Array
				n_out.resize(base_v + src_v.size())
				for k in src_v.size():
					n_out[base_v + k] = (normal_basis * src_n[k]).normalized()
				bk.n = n_out
			else:
				bk.has_n = false

			if src_t is PackedFloat32Array and src_t.size() == src_v.size() * 4 and bk.has_t:
				var t_out := bk.t as PackedFloat32Array
				t_out.resize((base_v + src_v.size()) * 4)
				for k in src_v.size():
					var o := k * 4
					var tv := (tan_basis * Vector3(src_t[o], src_t[o + 1], src_t[o + 2])).normalized()
					var dst_o := (base_v + k) * 4
					t_out[dst_o] = tv.x
					t_out[dst_o + 1] = tv.y
					t_out[dst_o + 2] = tv.z
					t_out[dst_o + 3] = src_t[o + 3] * det_sign
				bk.t = t_out
			else:
				bk.has_t = false

			if src_uv is PackedVector2Array and src_uv.size() == src_v.size() and bk.has_uv:
				(bk.uv as PackedVector2Array).append_array(src_uv)
			else:
				bk.has_uv = false

			if src_c is PackedColorArray and src_c.size() == src_v.size():
				(bk.c as PackedColorArray).append_array(src_c)
			else:
				var fill := PackedColorArray()
				fill.resize(src_v.size())
				fill.fill(Color(1, 1, 1, 1))
				(bk.c as PackedColorArray).append_array(fill)

			var i_out := bk.i as PackedInt32Array
			if src_i is PackedInt32Array and src_i.size() > 0:
				var old_i := i_out.size()
				i_out.resize(old_i + src_i.size())
				if det_sign >= 0.0:
					for k in src_i.size():
						i_out[old_i + k] = base_v + src_i[k]
				else:
					for k in range(0, src_i.size(), 3):
						i_out[old_i + k] = base_v + src_i[k]
						i_out[old_i + k + 1] = base_v + src_i[k + 2]
						i_out[old_i + k + 2] = base_v + src_i[k + 1]
			else:
				var old_i := i_out.size()
				i_out.resize(old_i + src_v.size())
				if det_sign >= 0.0:
					for k in src_v.size():
						i_out[old_i + k] = base_v + k
				else:
					for k in range(0, src_v.size(), 3):
						i_out[old_i + k] = base_v + k
						i_out[old_i + k + 1] = base_v + k + 2
						i_out[old_i + k + 2] = base_v + k + 1
			bk.i = i_out

	return buckets.values()


static func _xf_to_ancestor(node: Node3D, ancestor: Node3D) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = node
	while cur != null and cur != ancestor:
		if cur is Node3D:
			xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf
