extends Node
## Does anything pile up? Loads every chapter, fights in it with everything, drops it, and goes round again.
## godot --headless --path . res://test/leak.tscn -- [rounds=3] [secs=4] [ch=0,1,2,3,4]

var o := {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a in OS.get_cmdline_user_args():
		o[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
	var rounds := int(o.get("rounds", 3))
	if rounds < 3 or not OS.is_debug_build():
		printerr("LEAK needs a debug build and at least 3 rounds to compare against round 2.")
		get_tree().quit(2)
		return
	Game.bot = true
	Game.resume = {}
	Game.save_file = "user://test_leak.json"
	var main: Node = load("res://src/main.tscn").instantiate()
	add_child(main)
	await get_tree().process_frame
	var rows := []
	Engine.time_scale = 3.0
	for n in rounds:
		for ch: String in str(o.get("ch", "0,1,2,3,4")).split(","):
			main._kit(int(ch))
			main.play(int(ch))
			while main.busy:
				await get_tree().process_frame
			await _brawl(main.level, float(o.get("secs", 4)))
		main._drop_level()
		Mats.forget()
		for i in 40:
			await get_tree().process_frame
		var r := [OS.get_static_memory_usage() / 1048576.0, Performance.get_monitor(Performance.OBJECT_COUNT), Performance.get_monitor(Performance.OBJECT_NODE_COUNT), Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT), Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT)]
		rows.append(r)
		print("round %d: %.0f MB, %d objects, %d nodes, %d orphans, %d resources" % ([n + 1] + r))
	var a: Array = rows[1]
	var z: Array = rows[-1]
	var turns := rows.size() - 2
	var mb: float = (z[0] - a[0]) / turns
	var obs: float = (z[1] - a[1]) / turns
	print("each further round adds %.1f MB and %d objects" % [mb, obs])
	var ok: bool = mb < 4.0 and obs < 400 and z[3] <= a[3]
	print("LEAK %s" % ("ok" if ok else "found"))
	for f: String in ["user://test_leak.json", "user://test_leak.json.bak"]:
		if FileAccess.file_exists(f):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(f))
	# Let the mixer release playing streams only after measuring retention.
	await preload("res://test/frame_budget.gd").finish_audio(get_tree())
	get_tree().quit(0 if ok else 1)


## Stands among the enemies and fires everything at them.
func _brawl(l: Level, secs: float) -> void:
	var p: Player = l.player
	for id: String in Arsenal.LIST:
		p.arms.add(id, 200)
	var t := 0.0
	var i := 0
	while t < secs and l.enemies.size() > 0:
		var e = l.enemies[i % l.enemies.size()]
		i += 1
		if not is_instance_valid(e):
			continue
		p.health = 100.0
		p.global_position = l.near_floor(e.global_position + Vector3(2.0, 0, 0)) + Vector3.UP * 0.1
		p.velocity = Vector3.ZERO
		var d: Vector3 = (e.centre() - p.eye()).normalized()
		p.face(atan2(-d.x, -d.z), asin(d.y))
		p.arms.select(Arsenal.LIST[i % Arsenal.LIST.size()])
		Input.action_press("fire")
		await get_tree().create_timer(0.5).timeout
		Input.action_release("fire")
		if i % 3 == 0 and is_instance_valid(e):
			e.hurt(9999.0, {"by": p, "dir": Vector3.FORWARD, "at": e.global_position})
		await get_tree().create_timer(0.1).timeout
		t += 0.6
