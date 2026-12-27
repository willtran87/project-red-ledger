extends Node
## Profiles Title Room and Chapters I–V for draw calls, triangles, shadow cost,
## lights, shaders, load/warm-up timings, and non-indexed geometry.
##   godot --headless --path . res://test/perf_audit.tscn [-- assert] [-- web]

var _do_assert := false
var _sim_web := false
var _failures: Array[String] = []


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	_do_assert = args.has("assert")
	_sim_web = args.has("web")
	call_deferred("_run")


func _check(cond: bool, msg: String) -> void:
	if not cond:
		_failures.append(msg)
		print("FAIL: %s" % msg)


func _run() -> void:
	await get_tree().process_frame
	await get_tree().process_frame

	var renderer := RenderingServer.get_current_rendering_method()
	print("====================================================================")
	print("PERF_AUDIT renderer=%s engine=%s assert=%s" % [renderer, Engine.get_version_info().string, _do_assert])
	print("====================================================================")

	# 1. Title Room
	if _do_assert:
		var gp_chk := Fx._particles(1, 0.5, 1.0)
		var want_gp_layer := (1 << 19) if renderer == "gl_compatibility" else (1 << 18)
		_check(gp_chk.layers == want_gp_layer and (gp_chk.layers & 0xFFFF) == 0, "Fx._particles() must use layer 0x%x (disjoint from Decal.cull_mask 0xFFFF), got 0x%x" % [want_gp_layer, gp_chk.layers])
		gp_chk.free()
		for sh_path: String in ["res://src/shaders/glass_web.gdshader", "res://src/shaders/scrap_web.gdshader", "res://src/shaders/shard_web.gdshader", "res://src/shaders/puff_web.gdshader", "res://src/shaders/rain_web.gdshader"]:
			_check(ResourceLoader.exists(sh_path), "Missing Web shader %s" % sh_path)
			if ResourceLoader.exists(sh_path):
				_check(load(sh_path) is Shader, "Failed to load Web shader %s" % sh_path)
		if renderer == "gl_compatibility":
			var gm := Mats.get_mat("glass", "")
			_check(gm is ShaderMaterial and (gm as ShaderMaterial).shader != null and (gm as ShaderMaterial).shader.resource_path.ends_with("glass_web.gdshader"), "Mats.get_mat('glass') must use glass_web.gdshader under gl_compatibility")
		_check_prop_instancer_cache()
	var tr_t0 := Time.get_ticks_msec()
	var tr: Node3D = load("res://src/ui/title_room.gd").new()
	get_tree().root.add_child(tr)
	await get_tree().process_frame
	await get_tree().process_frame
	var tr_ms := Time.get_ticks_msec() - tr_t0
	var tr_m := _measure("TITLE", tr, tr_ms, 0)
	_assert_scene("TITLE", tr_m, renderer)
	tr.queue_free()
	await get_tree().process_frame
	await get_tree().process_frame

	# 2. Chapters I..V
	var pvs_data := {}
	if _do_assert:
		_check(FileAccess.file_exists(Level.PVS_CACHE_PATH), "Missing %s" % Level.PVS_CACHE_PATH)
		if FileAccess.file_exists(Level.PVS_CACHE_PATH):
			var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(Level.PVS_CACHE_PATH))
			_check(parsed is Dictionary, "Invalid JSON in %s" % Level.PVS_CACHE_PATH)
			if parsed is Dictionary:
				pvs_data = parsed

	for ch in Game.CHAPTERS.size():
		var c: Dictionary = Game.CHAPTERS[ch]
		Game.chapter = ch
		Game.resume = {}
		Game.carry = {}
		var tb0 := Time.get_ticks_msec()
		var lvl: Level = (load(c.script) as GDScript).new()
		get_tree().root.add_child(lvl)
		await lvl.raise_up(func(_k: float) -> void: await get_tree().process_frame)
		var tb := Time.get_ticks_msec() - tb0
		await get_tree().process_frame
		await get_tree().process_frame
		var m := _measure("CH%d" % [ch + 1], lvl, tb, lvl.b.order.size())
		# Measure Warm.run headless CPU time
		var tw0 := Time.get_ticks_msec()
		await Warm.run(lvl, 2)
		var tw := Time.get_ticks_msec() - tw0
		print("  WARM CH%d warm_cpu_ms=%d" % [ch + 1, tw])
		_assert_scene("CH%d" % [ch + 1], m, renderer)
		if _do_assert:
			_assert_world_cache(c.id, lvl, pvs_data)
			if ch == 0 and renderer == "gl_compatibility":
				_assert_compat_labels_and_lamps(lvl)
		get_tree().root.remove_child(lvl)
		lvl.free()
		Mats.forget()
		await get_tree().process_frame
		await get_tree().process_frame

	if _do_assert:
		if _failures.is_empty():
			print("PERF_AUDIT OK (0 failures)")
			get_tree().quit(0)
		else:
			print("PERF_AUDIT FAILED (%d failures)" % _failures.size())
			get_tree().quit(1)
	else:
		print("PERF_AUDIT DONE (baseline mode)")
		get_tree().quit(0)


func _check_prop_instancer_cache() -> void:
	var room := Node3D.new()
	var mat := StandardMaterial3D.new()
	var bm := BoxMesh.new()
	bm.material = mat
	var props: Array = []
	for idx in 2:
		var holder := Node3D.new()
		holder.position = Vector3(float(idx) * 2.0, 0.0, 0.0)
		holder.set_meta("prop", "test")
		var p := MeshInstance3D.new()
		p.mesh = bm
		holder.add_child(p)
		room.add_child(holder)
		props.append(holder)
	var created := PropInstancer.batch_room(room, props)
	_check(created.size() == 1, "PropInstancer test expected 1 merged mesh, got %d" % created.size())
	if created.size() == 1:
		var bmi := created[0]
		var am := bmi.mesh as ArrayMesh
		_check(am != null and am.get_surface_count() == 1, "PropInstancer test missing merged ArrayMesh")
		if am != null and am.get_surface_count() == 1:
			var arr := am.surface_get_arrays(0)
			var v_before := (arr[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
			var i_before := (arr[Mesh.ARRAY_INDEX] as PackedInt32Array).size()
			_check(i_before > 0, "PropInstancer test produced non-indexed surface")
			var ctrl := room.get_node_or_null("room_batch_ctrl") as PropInstancer.RoomBatch
			_check(ctrl != null, "PropInstancer test missing room_batch_ctrl")
			if ctrl != null and ctrl.buckets.size() == 1:
				var bk: Dictionary = ctrl.buckets.values()[0]
				_check(bk.has("v_all") and (bk.v_all as PackedVector3Array).size() == v_before, "PropInstancer bucket missing cached v_all")
				PropInstancer.set_node_visible(props[0], false)
				ctrl.flush_now()
				var am2 := bmi.mesh as ArrayMesh
				_check(am2 != null, "PropInstancer test mesh disappeared after hiding 1 of 2 props")
				if am2 != null:
					var arr2 := am2.surface_get_arrays(0)
					var v_after := (arr2[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
					var i_after := (arr2[Mesh.ARRAY_INDEX] as PackedInt32Array).size()
					_check(v_after == v_before, "PropInstancer cached v_all size changed (%d -> %d)" % [v_before, v_after])
					_check(i_after * 2 == i_before, "PropInstancer index count did not halve (%d -> %d)" % [i_before, i_after])
	room.free()


func _assert_compat_labels_and_lamps(lvl: Level) -> void:
	for lbl in lvl.find_children("*", "Label3D", true, false):
		var l := lbl as Label3D
		_check(not l.shaded, "CH1 Label3D '%s' must be unshaded under gl_compatibility" % l.text.left(20))
		_check(l.layers == (1 << 19), "CH1 Label3D '%s' must use layer 1<<19 (got 0x%x)" % [l.text.left(20), l.layers])
	for d in lvl.doors:
		if is_instance_valid(d) and d._lamp != null:
			_check(d._lamp.layers == (1 << 19), "CH1 Door '%s' _lamp must use layer 1<<19 (got 0x%x)" % [d.id, d._lamp.layers])
	for n in lvl.find_children("*", "Light3D", true, false):
		if n is OmniLight3D or n is SpotLight3D:
			var lt := n as Light3D
			_check((lt.light_cull_mask & (1 << 19)) == 0, "CH1 light '%s' must exclude layer 1<<19 under gl_compatibility (mask=0x%x)" % [lt.name, lt.light_cull_mask])


func _assert_world_cache(ch_id: String, lvl: Level, pvs_data: Dictionary) -> void:
	_check(pvs_data.has(ch_id) and pvs_data[ch_id] is Dictionary, "%s missing PVS cache entry in %s" % [ch_id, Level.PVS_CACHE_PATH])
	if pvs_data.has(ch_id) and pvs_data[ch_id] is Dictionary:
		var ch_pvs: Dictionary = pvs_data[ch_id]
		for r in lvl.b.order:
			_check(ch_pvs.has(r.id) and ch_pvs[r.id] is Array, "%s missing PVS entry for room '%s'" % [ch_id, r.id])
	var variants: Array = ["std", "big"] if lvl._needs_big_nav() else ["std"]
	for kind: String in variants:
		var path := "%s/%s_%s.res" % [Level.NAV_CACHE_DIR, ch_id, kind]
		_check(ResourceLoader.exists(path), "%s missing nav cache file %s" % [ch_id, path])
		if ResourceLoader.exists(path):
			var nm := load(path) as NavigationMesh
			_check(nm != null, "%s failed to load %s as NavigationMesh" % [ch_id, path])
			if nm != null:
				_check(nm.get_polygon_count() > 0, "%s nav cache %s has 0 polygons" % [ch_id, path])


func _assert_scene(label: String, m: Dictionary, renderer: String) -> void:
	if not _do_assert:
		return
	_check(m.non_indexed == 0, "%s has %d non-indexed surfaces" % [label, m.non_indexed])
	_check(m.zero_shadow_lights == 0, "%s has %d visible zero-energy shadow lights" % [label, m.zero_shadow_lights])
	if renderer == "gl_compatibility":
		_check(m.lights.AreaLight3D == 0, "%s has %d AreaLight3D nodes under gl_compatibility" % [label, m.lights.AreaLight3D])
		if m.cam_near >= 0.0:
			_check(m.cam_near >= 0.1, "%s cam.near=%.3f < 0.1 under gl_compatibility" % [label, m.cam_near])
		if label != "TITLE" and int(Game.settings.quality) <= 2:
			_check(m.vis_shadow_lights <= 4, "%s has %d visible shadow lights (>4) under gl_compatibility" % [label, m.vis_shadow_lights])
		if label != "TITLE" and m.lights.OmniLight3D > 10:
			_check(m.vis_omni < m.lights.OmniLight3D, "%s has all %d OmniLight3Ds visible (PVS culling regressed)" % [label, m.lights.OmniLight3D])
	_check(m.enemy_discard_surfaces == 0, "%s has %d live enemy surfaces using a discard shader" % [label, m.enemy_discard_surfaces])
	_check(m.unseen_sleep_vis == 0, "%s has %d visible sleeping enemies in culled rooms" % [label, m.unseen_sleep_vis])


func _measure(label: String, node: Node, build_ms: int, rooms: int) -> Dictionary:
	var meshes := 0
	var mm_nodes := 0
	var surfaces := 0
	var shadow_surfaces := 0
	var tris := 0
	var shadow_tris := 0
	var verts := 0
	var non_indexed := 0
	var enemy_discard_surfaces := 0
	var enemy_ember_cut_surfaces := 0
	var mat_types := {}
	var shaders := {}
	var lights := {"AreaLight3D": 0, "SpotLight3D": 0, "OmniLight3D": 0, "DirectionalLight3D": 0}
	var vis_shadow_lights := 0
	var vis_omni := 0
	var vis_doors := 0
	var total_doors := 0
	var vis_surf := 0
	var zero_shadow_lights := 0
	var decals := 0
	var gpu_parts := 0
	var unseen_sleep_vis := 0
	var sleep_total := 0
	var sleep_hidden := 0
	var cam_near := -1.0
	if node is Level:
		var lv := node as Level
		if lv.player and lv.player.cam:
			cam_near = lv.player.cam.near
		for e in lv.enemies:
			if is_instance_valid(e) and e.state == Enemy.SLEEP:
				sleep_total += 1
				var er: Builder.Room = lv.b.room_at(e.global_position)
				var in_vis := er == null or lv.in_sight(er.id)
				if not e.visible:
					sleep_hidden += 1
				elif not in_vis:
					unseen_sleep_vis += 1

	var stack: Array[Node] = [node]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		for ch in n.get_children():
			stack.append(ch)
		if n is Decal:
			decals += 1
		elif n is GPUParticles3D:
			gpu_parts += 1
		elif n is Door:
			total_doors += 1
			if n.is_visible_in_tree():
				vis_doors += 1
		elif n is Light3D:
			var lc := n.get_class()
			if lights.has(lc):
				lights[lc] += 1
			if lc == "OmniLight3D" and n.is_visible_in_tree():
				vis_omni += 1
			if n.visible and n.shadow_enabled:
				vis_shadow_lights += 1
				if n.light_energy <= 0.0001:
					zero_shadow_lights += 1
		elif n is MultiMeshInstance3D:
			var mmi := n as MultiMeshInstance3D
			var mm := mmi.multimesh
			if mm == null or mm.mesh == null:
				continue
			mm_nodes += 1
			var active := 0
			for ii in mm.instance_count:
				var xf := mm.get_instance_transform(ii)
				if xf.basis.x.length_squared() > 0.0001:
					active += 1
			var casts := mmi.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var sc := mm.mesh.get_surface_count()
			surfaces += sc
			if mmi.is_visible_in_tree():
				vis_surf += sc
			if casts:
				shadow_surfaces += sc
			var m_tris := 0
			var m_verts := 0
			for si in sc:
				var arr := mm.mesh.surface_get_arrays(si)
				var v_arr: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
				var i_arr = arr[Mesh.ARRAY_INDEX]
				var vc := v_arr.size()
				var tc := 0
				if i_arr != null and i_arr.size() > 0:
					tc = i_arr.size() / 3
				else:
					non_indexed += 1
					tc = vc / 3
				m_tris += tc * active
				m_verts += vc * active
				var mat: Material = mmi.material_override if mmi.material_override != null else mm.mesh.surface_get_material(si)
				if mat != null:
					var mt := mat.get_class()
					mat_types[mt] = mat_types.get(mt, 0) + 1
					if mat is ShaderMaterial and (mat as ShaderMaterial).shader != null:
						shaders[(mat as ShaderMaterial).shader.resource_path.get_file()] = true
			tris += m_tris
			verts += m_verts
			if casts:
				shadow_tris += m_tris
		elif n is MeshInstance3D:
			var mi: MeshInstance3D = n
			if mi.mesh == null:
				continue
			meshes += 1
			var casts := mi.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var in_enemy := _has_ancestor_script(mi, "Enemy")
			var sc := mi.mesh.get_surface_count()
			surfaces += sc
			if mi.is_visible_in_tree():
				vis_surf += sc
			if casts:
				shadow_surfaces += sc
			var m_tris := 0
			var m_verts := 0
			for si in sc:
				var arr := mi.mesh.surface_get_arrays(si)
				var v_arr: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
				var i_arr = arr[Mesh.ARRAY_INDEX]
				var vc := v_arr.size()
				var tc := 0
				if i_arr != null and i_arr.size() > 0:
					tc = i_arr.size() / 3
				else:
					non_indexed += 1
					tc = vc / 3
				m_tris += tc
				m_verts += vc
				var mat: Material = mi.get_active_material(si)
				if mat != null:
					var mt := mat.get_class()
					mat_types[mt] = mat_types.get(mt, 0) + 1
					if mat is ShaderMaterial and (mat as ShaderMaterial).shader != null:
						var sp: String = (mat as ShaderMaterial).shader.resource_path
						shaders[sp.get_file()] = true
						if in_enemy:
							if sp.ends_with("surface_dissolve.gdshader") or (sp.ends_with("surface_local.gdshader") and _shader_has_gone(sp)):
								enemy_discard_surfaces += 1
							elif sp.ends_with("surface_ember.gdshader") or sp.ends_with("surface_cut.gdshader"):
								enemy_ember_cut_surfaces += 1
			tris += m_tris
			verts += m_verts
			if casts:
				shadow_tris += m_tris

	var vt := float(verts) / maxf(float(tris), 1.0)
	var sh_list := shaders.keys()
	sh_list.sort()
	print("SCENE %-5s | rooms=%2d | build_ms=%4d | meshes=%4d mm=%3d | surf=%4d (shad=%4d) | tris=%7d (shad=%7d) | verts=%7d (%.2f v/t) | non_idx=%d" % [
		label, rooms, build_ms, meshes, mm_nodes, surfaces, shadow_surfaces, tris, shadow_tris, verts, vt, non_indexed
	])
	print("  LIGHTS %-5s | Area=%2d Spot=%2d Omni=%2d (vis=%2d) Dir=%d | vis_shad=%2d zero_e_shad=%d | doors=%d/%d vis_surf=%4d | decals=%3d gpupart=%2d" % [
		label, lights.AreaLight3D, lights.SpotLight3D, lights.OmniLight3D, vis_omni, lights.DirectionalLight3D, vis_shadow_lights, zero_shadow_lights, vis_doors, total_doors, vis_surf, decals, gpu_parts
	])
	print("  MATS   %-5s | %s | enemy_local_dissolve=%d (ember/cut=%d) | sleep=%d (hid=%d unseen_vis=%d) | cam_near=%.2f | shaders(%d): %s" % [
		label, str(mat_types), enemy_discard_surfaces, enemy_ember_cut_surfaces, sleep_total, sleep_hidden, unseen_sleep_vis, cam_near, sh_list.size(), ", ".join(sh_list)
	])
	return {
		"meshes": meshes, "surfaces": surfaces, "shadow_surfaces": shadow_surfaces,
		"tris": tris, "shadow_tris": shadow_tris, "verts": verts, "non_indexed": non_indexed,
		"lights": lights, "vis_shadow_lights": vis_shadow_lights, "zero_shadow_lights": zero_shadow_lights,
		"vis_omni": vis_omni, "vis_doors": vis_doors, "total_doors": total_doors, "vis_surf": vis_surf,
		"enemy_discard_surfaces": enemy_discard_surfaces, "shaders": sh_list, "build_ms": build_ms,
		"unseen_sleep_vis": unseen_sleep_vis, "cam_near": cam_near,
	}


var _gone_cache := {}

func _shader_has_gone(path: String) -> bool:
	if not _gone_cache.has(path):
		var src := FileAccess.get_file_as_string(path)
		_gone_cache[path] = src.contains("#define GONE")
	return _gone_cache[path]


func _has_ancestor_script(n: Node, class_name_: String) -> bool:
	var cur: Node = n.get_parent()
	while cur != null:
		if class_name_ == "Enemy" and cur is Enemy:
			return true
		var s: Script = cur.get_script() as Script
		if s and s.get_global_name() == class_name_:
			return true
		cur = cur.get_parent()
	return false
