class_name MeshMerge
extends RefCounted
## Merges static MeshInstance3D nodes by (material, shadow mode, layers, gi_mode)
## into strictly indexed ArrayMeshes, preserving authored UVs, vertex colors,
## normals, and tangents while cutting draw calls.

const WebShadow = preload("res://src/world/web_shadow.gd")


static func batch_archive_shadows(sources: Array[MeshInstance3D]) -> void:
	if Game.is_web() and Game.chapter == 2 and int(Game.settings.quality) > 0:
		WebShadow.batch_fixed_group(sources)


static func merge_nodes(parent: Node3D, root_nodes: Array, label := "merged") -> Array[MeshInstance3D]:
	var sources: Array[MeshInstance3D] = []
	var seen := {}
	for rn: Variant in root_nodes:
		if not (rn is Node3D) or not is_instance_valid(rn):
			continue
		if rn is MeshInstance3D and not seen.has(rn.get_instance_id()):
			seen[rn.get_instance_id()] = true
			sources.append(rn)
		for child in (rn as Node3D).find_children("*", "MeshInstance3D", true, false):
			if not seen.has(child.get_instance_id()):
				seen[child.get_instance_id()] = true
				sources.append(child)

	if sources.is_empty():
		return []

	# Fast zero-copy pre-check: bail immediately if merging would not reduce draw calls.
	var eligible: Array[MeshInstance3D] = []
	var seen_keys := {}
	var pre_surf := 0
	for mi in sources:
		if not mi.visible or mi.mesh == null or mi.skin != null:
			continue
		var sc := mi.mesh.get_surface_count()
		if sc == 0:
			continue
		if mi == parent:
			continue
		var skip := false
		for si in sc:
			if mi.mesh is ArrayMesh and (mi.mesh as ArrayMesh).surface_get_primitive_type(si) != Mesh.PRIMITIVE_TRIANGLES:
				skip = true
				break
			if mi.get_active_material(si) == null:
				skip = true
				break
		if skip:
			continue
		eligible.append(mi)
		for si in sc:
			var mat := mi.get_active_material(si)
			seen_keys["%d|%d|%d|%d" % [mat.get_instance_id(), mi.cast_shadow, mi.layers, mi.gi_mode]] = true
			pre_surf += 1

	if seen_keys.is_empty() or seen_keys.size() >= pre_surf:
		return []

	var buckets := {}
	var to_free: Array[MeshInstance3D] = []
	var total_src_surf := 0

	for mi in eligible:
		var sc := mi.mesh.get_surface_count()
		var rel_xf := _xf_to_ancestor(mi, parent)
		var normal_basis := rel_xf.basis.inverse().transposed()
		var tan_basis := rel_xf.basis
		var det_sign := 1.0 if rel_xf.basis.determinant() >= 0.0 else -1.0

		for si in sc:
			var mat := mi.get_active_material(si)
			var arr := mi.mesh.surface_get_arrays(si)
			var src_v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			if src_v.is_empty():
				continue
			total_src_surf += 1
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
					"has_c": true,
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

		to_free.append(mi)

	# Only commit the merge if it strictly reduces surface/draw-call count.
	if buckets.is_empty() or buckets.size() >= total_src_surf:
		return []

	var created: Array[MeshInstance3D] = []
	var idx := 0
	for bk: Dictionary in buckets.values():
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

		var out_mi := MeshInstance3D.new()
		out_mi.name = "%s_%d" % [label, idx]
		out_mi.mesh = am
		out_mi.layers = bk.layers
		out_mi.cast_shadow = bk.cast
		out_mi.gi_mode = bk.gi_mode
		if bk.vis_end > 0.0:
			out_mi.visibility_range_end = bk.vis_end
		parent.add_child(out_mi)
		created.append(out_mi)
		idx += 1

	for mi in to_free:
		var p := mi.get_parent()
		if p:
			# Preserve any non-mesh children (e.g. collision bodies) by reparenting to parent.
			for ch in mi.get_children():
				var ch_xf := _xf_to_ancestor(ch as Node3D, parent) if ch is Node3D else Transform3D.IDENTITY
				mi.remove_child(ch)
				parent.add_child(ch)
				if ch is Node3D:
					(ch as Node3D).transform = ch_xf
			p.remove_child(mi)
		mi.free()

	return created


static func _xf_to_ancestor(node: Node3D, ancestor: Node3D) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = node
	while cur != null and cur != ancestor:
		if cur is Node3D:
			xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf
