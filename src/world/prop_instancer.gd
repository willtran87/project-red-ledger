class_name PropInstancer
extends RefCounted
## Merges all intact breakable/non-live props in a room (both singletons and repeated
## props) into one indexed MeshInstance3D per (material, cast_shadow, layers, gi_mode)
## bucket. Visibility changes are coalesced once per touched bucket. Web hides
## destroyed props in place so a hit need not upload the entire room again.


class RoomBatch:
	extends Node
	var room_node: Node3D
	var buckets := {}  ## key -> {mat, cast, layers, gi_mode, vis_end, has_unbounded, entries: Array, mi: MeshInstance3D, dirty: bool}
	var _flush_queued := false

	func queue_bucket(key: String) -> void:
		if not buckets.has(key):
			return
		var bk: Dictionary = buckets[key]
		bk.dirty = true
		if not _flush_queued:
			_flush_queued = true
			call_deferred("_flush")

	func flush_now() -> void:
		_flush_queued = false
		_flush()

	## A missing index span means the object wasn't in the last full upload.
	## Showing one again needs a rebuild. Hiding one only needs zero-area
	## triangles in its own span, leaving the other props and attributes intact.
	func _hide_only(bk: Dictionary, mi: MeshInstance3D) -> bool:
		if mi.mesh == null:
			return false
		var end := 0.0
		var unbounded := false
		var any := false
		for entry: Dictionary in bk.entries:
			if entry.vis:
				if entry.offset < 0:
					return false
				any = true
				unbounded = unbounded or entry.vis_end <= 0.0
				end = maxf(end, entry.vis_end)
		for entry: Dictionary in bk.entries:
			if not entry.vis and entry.offset >= 0:
				var empty := PackedByteArray()
				empty.resize(entry.i_global.size() * bk.stride)
				empty.fill(0)
				RenderingServer.mesh_surface_update_index_region(mi.mesh.get_rid(), 0, entry.offset * bk.stride, empty)
				entry.offset = -1
		mi.visibility_range_end = 0.0 if unbounded else end
		mi.visible = any
		return true

	func _flush() -> void:
		_flush_queued = false
		if not is_instance_valid(room_node):
			return
		for key: String in buckets:
			var bk: Dictionary = buckets[key]
			if not bk.dirty:
				continue
			bk.dirty = false
			var mi: MeshInstance3D = bk.mi
			if not is_instance_valid(mi):
				continue
			if Game.is_web() and _hide_only(bk, mi):
				continue

			var vis_end := 0.0
			var has_unbounded := false
			var i_out := PackedInt32Array()
			var entries: Array = bk.entries
			for e: Dictionary in entries:
				e.offset = -1
				if not e.vis:
					continue
				var eg: PackedInt32Array = e.i_global
				if eg.is_empty():
					continue
				e.offset = i_out.size()
				i_out.append_array(eg)
				var ve: float = e.vis_end
				if ve <= 0.0:
					has_unbounded = true
				elif ve > vis_end:
					vis_end = ve

			if i_out.is_empty():
				mi.visible = false
				mi.mesh = null
				continue

			var arr := []
			arr.resize(Mesh.ARRAY_MAX)
			arr[Mesh.ARRAY_VERTEX] = bk.v_all
			if bk.has_n:
				arr[Mesh.ARRAY_NORMAL] = bk.n_all
			if bk.has_t:
				arr[Mesh.ARRAY_TANGENT] = bk.t_all
			if bk.has_uv:
				arr[Mesh.ARRAY_TEX_UV] = bk.uv_all
			arr[Mesh.ARRAY_COLOR] = bk.c_all
			arr[Mesh.ARRAY_INDEX] = i_out

			var am := ArrayMesh.new()
			am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
			am.surface_set_material(0, bk.mat)
			bk.stride = RenderingServer.mesh_surface_get_format_index_stride(am.surface_get_format(0), bk.v_all.size())
			mi.mesh = am
			mi.visibility_range_end = 0.0 if has_unbounded else vis_end
			mi.visible = true


static func batch_room(room_node: Node3D, props: Array) -> Array[MeshInstance3D]:
	var accepted: Array[Node3D] = []
	for rn: Variant in props:
		if not (rn is Node3D) or not is_instance_valid(rn):
			continue
		var n := rn as Node3D
		if not n.has_meta("prop") or n.get_meta("live", false) or n.get_meta("merge_static", false) or n.has_meta("gone"):
			continue
		if n.has_meta("_rb_entry") or str(n.get_meta("prop")) == "chandelier":
			continue
		var mis := _collect_meshes(n)
		if mis.is_empty():
			continue
		if not _can_batch(mis):
			continue
		accepted.append(n)

	if accepted.is_empty():
		return []

	var batch := RoomBatch.new()
	batch.name = "room_batch_ctrl"
	batch.room_node = room_node
	room_node.add_child(batch)

	var created: Array[MeshInstance3D] = []
	for n: Node3D in accepted:
		var mis := _collect_meshes(n)
		var prop_vis := n.visible
		var prop_entries: Array = []

		for mi in mis:
			var rel_xf := _xf_to_ancestor(mi, room_node)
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
				var vc := src_v.size()
				var key := "%d|%d|%d|%d" % [mat.get_instance_id(), mi.cast_shadow, mi.layers, mi.gi_mode]
				if not batch.buckets.has(key):
					var bmi := MeshInstance3D.new()
					bmi.name = "room_batch_%d" % created.size()
					bmi.layers = mi.layers
					bmi.cast_shadow = mi.cast_shadow
					bmi.gi_mode = mi.gi_mode
					bmi.visible = false
					room_node.add_child(bmi)
					created.append(bmi)
					batch.buckets[key] = {
						"mat": mat,
						"cast": mi.cast_shadow,
						"layers": mi.layers,
						"gi_mode": mi.gi_mode,
						"entries": [],
						"mi": bmi,
						"dirty": true,
					}

				var v_out := PackedVector3Array()
				v_out.resize(vc)
				for k in vc:
					v_out[k] = rel_xf * src_v[k]

				var src_n = arr[Mesh.ARRAY_NORMAL]
				var has_n := false
				var n_out := PackedVector3Array()
				if src_n is PackedVector3Array and (src_n as PackedVector3Array).size() == vc:
					has_n = true
					var sn := src_n as PackedVector3Array
					n_out.resize(vc)
					for k in vc:
						n_out[k] = (normal_basis * sn[k]).normalized()

				var src_t = arr[Mesh.ARRAY_TANGENT]
				var has_t := false
				var t_out := PackedFloat32Array()
				if src_t is PackedFloat32Array and (src_t as PackedFloat32Array).size() == vc * 4:
					has_t = true
					var st := src_t as PackedFloat32Array
					t_out.resize(vc * 4)
					for k in vc:
						var o := k * 4
						var tv := (tan_basis * Vector3(st[o], st[o + 1], st[o + 2])).normalized()
						t_out[o] = tv.x
						t_out[o + 1] = tv.y
						t_out[o + 2] = tv.z
						t_out[o + 3] = st[o + 3] * det_sign

				var src_uv = arr[Mesh.ARRAY_TEX_UV]
				var has_uv := false
				var uv_out := PackedVector2Array()
				if src_uv is PackedVector2Array and (src_uv as PackedVector2Array).size() == vc:
					has_uv = true
					uv_out = (src_uv as PackedVector2Array).duplicate()

				var src_c = arr[Mesh.ARRAY_COLOR]
				var c_out := PackedColorArray()
				if src_c is PackedColorArray and (src_c as PackedColorArray).size() == vc:
					c_out = (src_c as PackedColorArray).duplicate()
				else:
					c_out.resize(vc)
					c_out.fill(Color(1, 1, 1, 1))

				var src_i = arr[Mesh.ARRAY_INDEX]
				var i_out := PackedInt32Array()
				if src_i is PackedInt32Array and (src_i as PackedInt32Array).size() > 0:
					var si_arr := src_i as PackedInt32Array
					var ic := si_arr.size()
					i_out.resize(ic)
					if det_sign >= 0.0:
						i_out = si_arr.duplicate()
					else:
						for k in range(0, ic, 3):
							i_out[k] = si_arr[k]
							i_out[k + 1] = si_arr[k + 2]
							i_out[k + 2] = si_arr[k + 1]
				else:
					i_out.resize(vc)
					if det_sign >= 0.0:
						for k in vc:
							i_out[k] = k
					else:
						for k in range(0, vc, 3):
							i_out[k] = k
							i_out[k + 1] = k + 2
							i_out[k + 2] = k + 1

				var entry := {
					"vis": prop_vis,
					"vis_end": mi.visibility_range_end,
					"v": v_out,
					"n": n_out,
					"t": t_out,
					"uv": uv_out,
					"c": c_out,
					"i": i_out,
					"has_n": has_n,
					"has_t": has_t,
					"has_uv": has_uv,
				}
				(batch.buckets[key].entries as Array).append(entry)
				prop_entries.append([key, entry])

		n.set_meta("_rb_entry", [batch, prop_entries])
		for mi in mis:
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

	for key: String in batch.buckets:
		var bk: Dictionary = batch.buckets[key]
		var entries: Array = bk.entries
		var has_n := true
		var has_t := true
		var has_uv := true
		var total_v := 0
		for e: Dictionary in entries:
			total_v += (e.v as PackedVector3Array).size()
			if not e.has_n:
				has_n = false
			if not e.has_t:
				has_t = false
			if not e.has_uv:
				has_uv = false
		var v_all := PackedVector3Array()
		v_all.resize(total_v)
		var n_all := PackedVector3Array()
		if has_n:
			n_all.resize(total_v)
		var t_all := PackedFloat32Array()
		if has_t:
			t_all.resize(total_v * 4)
		var uv_all := PackedVector2Array()
		if has_uv:
			uv_all.resize(total_v)
		var c_all := PackedColorArray()
		c_all.resize(total_v)
		var v_base := 0
		for e: Dictionary in entries:
			var ev: PackedVector3Array = e.v
			var vc := ev.size()
			for k in vc:
				v_all[v_base + k] = ev[k]
			if has_n:
				var en: PackedVector3Array = e.n
				for k in vc:
					n_all[v_base + k] = en[k]
			if has_t:
				var et: PackedFloat32Array = e.t
				var base_t := v_base * 4
				for k in vc * 4:
					t_all[base_t + k] = et[k]
			if has_uv:
				var euv: PackedVector2Array = e.uv
				for k in vc:
					uv_all[v_base + k] = euv[k]
			var ec: PackedColorArray = e.c
			for k in vc:
				c_all[v_base + k] = ec[k]
			var ei: PackedInt32Array = e.i
			var ic := ei.size()
			var ig := PackedInt32Array()
			ig.resize(ic)
			for k in ic:
				ig[k] = v_base + ei[k]
			e["i_global"] = ig
			e.erase("v")
			e.erase("n")
			e.erase("t")
			e.erase("uv")
			e.erase("c")
			e.erase("i")
			v_base += vc
		bk["v_all"] = v_all
		bk["n_all"] = n_all
		bk["t_all"] = t_all
		bk["uv_all"] = uv_all
		bk["c_all"] = c_all
		bk["has_n"] = has_n
		bk["has_t"] = has_t
		bk["has_uv"] = has_uv

	batch.flush_now()
	return created


static func set_node_visible(n: Node3D, vis: bool) -> void:
	if not is_instance_valid(n) or not n.has_meta("_rb_entry"):
		return
	var meta: Array = n.get_meta("_rb_entry")
	var batch := meta[0] as RoomBatch
	if batch == null or not is_instance_valid(batch):
		return
	var items: Array = meta[1]
	for item: Array in items:
		var entry: Dictionary = item[1]
		if entry.vis != vis:
			entry.vis = vis
			batch.queue_bucket(item[0] as String)


static func has_instanced_mesh(n: Node3D) -> bool:
	return is_instance_valid(n) and n.has_meta("_rb_entry")


static func _collect_meshes(n: Node3D) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	if n is MeshInstance3D:
		out.append(n)
	for child in n.find_children("*", "MeshInstance3D", true, false):
		out.append(child as MeshInstance3D)
	return out


static func _can_batch(mis: Array[MeshInstance3D]) -> bool:
	var total_surf := 0
	for mi in mis:
		if not mi.visible or mi.mesh == null or mi.skin != null:
			return false
		var sc := mi.mesh.get_surface_count()
		if sc == 0:
			return false
		for si in sc:
			if mi.mesh is ArrayMesh and (mi.mesh as ArrayMesh).surface_get_primitive_type(si) != Mesh.PRIMITIVE_TRIANGLES:
				return false
			if mi.get_active_material(si) == null:
				return false
			total_surf += 1
	return total_surf > 0


static func _xf_to_ancestor(node: Node3D, ancestor: Node3D) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var cur: Node = node
	while cur != null and cur != ancestor:
		if cur is Node3D:
			xf = (cur as Node3D).transform * xf
		cur = cur.get_parent()
	return xf
