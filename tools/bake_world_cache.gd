extends SceneTree
## Pre-bakes deterministic PVS visibility sets and Web NavigationMeshes for all chapters.
##   godot --headless --path . -s res://tools/bake_world_cache.gd

const PVS_CACHE_PATH := "res://src/levels/pvs_cache.json"
const NAV_CACHE_DIR := "res://src/levels/nav_cache"


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	await process_frame
	await process_frame

	var game := root.get_node("Game")
	var fx := root.get_node("Fx")
	var LevelCls: GDScript = load("res://src/world/level.gd")
	var BuilderCls: GDScript = load("res://src/world/builder.gd")
	var LookCls: GDScript = load("res://src/world/look.gd")
	var PlayerCls: GDScript = load("res://src/player/player.gd")
	var MatsCls: GDScript = load("res://src/world/mats.gd")

	var abs_nav_dir := ProjectSettings.globalize_path(NAV_CACHE_DIR)
	var mk_err := DirAccess.make_dir_recursive_absolute(abs_nav_dir)
	if mk_err != OK:
		push_error("Failed to create nav cache dir %s: %s" % [abs_nav_dir, error_string(mk_err)])
		quit(1)
		return

	LevelCls._use_disk_cache = false
	LevelCls._nav_cache.clear()
	LevelCls._pvs_file_cache = {}
	game.bot = false

	var pvs_all := {}
	var t_total := Time.get_ticks_msec()
	var chapters: Array = game.CHAPTERS

	for ch in chapters.size():
		var c: Dictionary = chapters[ch]
		var ch_id: String = c.id
		game.chapter = ch
		game.resume = {}
		game.carry = {}
		var t_ch := Time.get_ticks_msec()
		print("BAKE %s: loading..." % ch_id)

		var lvl: Node3D = (load(c.script) as GDScript).new()
		root.add_child(lvl)
		game.level = lvl
		fx.bind(lvl)
		lvl.b = BuilderCls.new(lvl)
		lvl.plan()
		lvl.env = LookCls.environment(lvl.look)
		lvl.add_child(lvl.env)
		await process_frame
		lvl.b.build()
		lvl.player = PlayerCls.new()
		lvl.player.position = lvl.start_pos
		lvl.player.yaw = lvl.start_yaw
		lvl.add_child(lvl.player)
		lvl.furnish()
		lvl._stack()
		lvl._pieces()
		await physics_frame
		await physics_frame

		# 1. Deterministic live PVS (with backface_collision=true fix inside _see_rooms_live)
		var t_pvs := Time.get_ticks_msec()
		await lvl._see_rooms_live()
		var pvs_ms := Time.get_ticks_msec() - t_pvs
		var ch_pvs := {}
		var room_ids: Array = []
		for r in lvl.b.order:
			room_ids.append(r.id)
		room_ids.sort()
		for rid: String in room_ids:
			var vis_list: Array = lvl._pvs.get(rid, {rid: true}).keys()
			vis_list.sort()
			ch_pvs[rid] = vis_list
		pvs_all[ch_id] = ch_pvs

		# 2. Bake Web NavigationMeshes (cell_size=0.25, agent_radius ceiled to 0.25 multiple)
		var t_nav := Time.get_ticks_msec()
		var src := NavigationMeshSourceGeometryData3D.new()
		NavigationServer3D.parse_source_geometry_data(lvl._probe(), src, lvl)
		var sizes: Array = [false, true] if lvl._needs_big_nav() else [false]
		var nav_summary: Array[String] = []
		for big: bool in sizes:
			var nm: NavigationMesh = lvl._mesh_for(big, true)
			NavigationServer3D.bake_from_source_geometry_data(nm, src)
			var polys := nm.get_polygon_count()
			if polys == 0:
				push_error("BAKE %s (%s): baked 0 polygons!" % [ch_id, "big" if big else "std"])
				quit(1)
				return
			var out_path := "%s/%s_%s.res" % [NAV_CACHE_DIR, ch_id, "big" if big else "std"]
			var err := ResourceSaver.save(nm, out_path, ResourceSaver.FLAG_COMPRESS)
			if err != OK:
				push_error("BAKE %s: failed to save %s (%s)" % [ch_id, out_path, error_string(err)])
				quit(1)
				return
			var fsize := FileAccess.get_file_as_bytes(out_path).size()
			nav_summary.append("%s(r=%.2f,polys=%d,%dB)" % ["big" if big else "std", nm.agent_radius, polys, fsize])
		var nav_ms := Time.get_ticks_msec() - t_nav

		print("BAKE %s OK: rooms=%d pvs_ms=%d nav_ms=%d %s total_ms=%d" % [
			ch_id, room_ids.size(), pvs_ms, nav_ms, " ".join(nav_summary), Time.get_ticks_msec() - t_ch
		])

		root.remove_child(lvl)
		lvl.free()
		MatsCls.forget()
		LevelCls._nav_cache.clear()
		await process_frame
		await process_frame

	# Write pvs_cache.json with deterministic sorted keys/arrays
	var json_str := JSON.stringify(pvs_all, "\t", true) + "\n"
	var f := FileAccess.open(PVS_CACHE_PATH, FileAccess.WRITE)
	if f == null:
		push_error("Failed to open %s for writing: %s" % [PVS_CACHE_PATH, error_string(FileAccess.get_open_error())])
		quit(1)
		return
	f.store_string(json_str)
	f.close()

	print("BAKE DONE: %s (%d bytes) total=%d ms" % [PVS_CACHE_PATH, json_str.to_utf8_buffer().size(), Time.get_ticks_msec() - t_total])
	quit(0)
