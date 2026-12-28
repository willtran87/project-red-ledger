extends Node
## Plays a chapter from end to end the way a person would: walks, opens, reads, fights.
##   godot --headless --path . res://test/bot.tscn -- ch=0 speed=6 [diff=2] [god] [reload=2] [limit=900]
##   godot --path . --resolution 1920x1080 res://test/bot.tscn -- ch=2 budget [frames=30]
## Prints where it went, how long it took, what it cost, and anything it could not do.
const FrameBudget := preload("res://test/frame_budget.gd")

var o := {}
var main: Node
var steps: Array = []
var step := 0
var step_t := 0.0
var clock := 0.0
var path := PackedVector3Array()
var path_i := 0
var path_t := 0.0
var last := Vector3.ZERO
var still := 0.0
var deaths := 0
var saves := 0
var seen_save := 0
var shots := 0
var strafe := 1.0
var over := false
var notes: Array[String] = []
var low := 100.0
var step_low := 100.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.bot = true
	for a in OS.get_cmdline_user_args():
		o[a.get_slice("=", 0)] = a.substr(a.find("=") + 1) if a.contains("=") else "1"
	if o.has("budget"):
		if not _configure_budget():
			get_tree().quit(2)
			return
	Game.difficulty = int(o.get("diff", 2))
	Game.speed = float(o.get("speed", 6))
	if not o.has("budget"):
		Engine.max_physics_steps_per_frame = 32
	Engine.physics_ticks_per_second = int(60 * Game.speed)
	Engine.time_scale = Game.speed
	Game.resume = {}
	if o.has("free"):          # no cap, so the chip runs at full speed and its times mean something
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps = 0
	if o.has("detail"):
		Game.settings.hold_60 = false
		Game.settings.detail = float(o.detail)
	if o.has("lod"):
		get_viewport().mesh_lod_threshold = float(o.lod)
	seed(int(o.get("seed", 1)))
	main = load("res://src/main.gd").new()
	main.name = "Main"
	add_child(main)
	await get_tree().process_frame
	var ch := int(o.get("ch", 0))
	steps = load("res://test/routes.gd").R[ch]
	if ch > 0:
		main._kit(ch)
	main.play(ch)
	if o.has("budget"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	while main.busy:
		await get_tree().process_frame
	Game.toast.connect(func(t: String) -> void:
		if t == "Progress filed":
			saves += 1)
	_hook()
	await _reach()
	if o.has("secrets"):
		await _secrets()
		return
	_skip(int(o.get("from", 0)))
	if over:
		return
	print("CH %d  %d enemies  %d items  start" % [ch, main.level.tally.total, main.level.tally.items_total])
	if o.has("budget"):
		print("FRAME_BUDGET ch=%d seconds=%s seed=%s diff=%d renderer=%s gpu=%s window=%s quality=%d hold_60=%s scale=%.3f lean=%s" % [
			ch, o.frames, o.get("seed", "1"), Game.difficulty, RenderingServer.get_current_rendering_method(), RenderingServer.get_video_adapter_name(),
			DisplayServer.window_get_size(), Game.settings.quality, Game.settings.hold_60,
			get_viewport().scaling_3d_scale, Game.lean])


func _configure_budget() -> bool:
	var args := OS.get_cmdline_args()
	if DisplayServer.get_name() == "headless" or args.has("--fixed-fps") or args.has("--disable-render-loop"):
		printerr("FRAME_BUDGET needs a rendered window at real speed. Remove --headless, --fixed-fps and --disable-render-loop.")
		return false
	for option: String in o:
		if option not in ["budget", "ch", "frames", "seed", "diff", "free", "speed", "quiet"]:
			printerr("FRAME_BUDGET incompatible option: ", option)
			return false
	o.get_or_add("frames", "30")
	o.get_or_add("speed", "1")
	o.free = "1"
	if not str(o.speed).is_valid_float() or float(o.speed) != 1.0 or not str(o.frames).is_valid_int() or int(o.frames) < 15:
		printerr("FRAME_BUDGET requires speed=1 and frames >= 15 seconds.")
		return false
	for key: String in ["ch", "diff", "seed"]:
		if o.has(key) and not str(o[key]).is_valid_int():
			printerr("FRAME_BUDGET requires an integer for ", key)
			return false
	if int(o.get("ch", 0)) not in range(Game.CHAPTERS.size()) or int(o.get("diff", 2)) not in range(Game.LEVELS.size()):
		printerr("FRAME_BUDGET chapter or difficulty out of range.")
		return false
	# Keep saved graphics settings out of comparisons. Game.bot prevents save writes.
	for key: String in ["quality", "detail", "hold_60", "fov", "hud_scale", "brightness"]:
		Game.settings[key] = Game.DEFAULTS[key]
	Game.apply_settings()
	return true


func _hook() -> void:
	main.level.finished.connect(func() -> void: _done.call_deferred(true))
	last = main.level.player.global_position


## Everything should be somewhere you can walk to. Things opt out with "jump" in their options.
func _reach() -> void:
	var l: Level = main.level
	if not o.has("reach"):
		return
	if true:
		# With every gap open that ever opens.
		for w: Dictionary in l.get_meta("links", []):
			l.open_way(w.id, true)
		for i in 4:
			await get_tree().physics_frame
	var from := l.near_floor(l.start_pos)
	for n: Node3D in l.pickups + l.enemies + l.usables:
		if n is Drone or (n.get("opt") is Dictionary and n.opt.get("jump", false)):
			continue
		if n is Enemy and n.global_position.y > l.near_floor(n.global_position).y + 2.0:
			continue  # posted on top of something, on purpose
		var to: Vector3 = n.global_position
		var pth := l.route(from, to)
		var end: Vector3 = pth[-1] if pth.size() else from
		var flat := Vector2(end.x - to.x, end.z - to.z).length()
		if flat > (1.9 if n is Usable else 1.1) or absf(end.y - to.y) > 1.7:
			var name_: String = n.what if n is Pickup else (n.kind if n is Enemy else n.get_script().get_global_name())
			notes.append("cannot walk to %s at %.1f %.1f %.1f (nearest %.1f %.1f %.1f)" % [name_, to.x, to.y, to.z, end.x, end.y, end.z])
	# Where arenas and events drop people in: on the floor, joined to the rest, and not inside anything.
	var sh := CapsuleShape3D.new()
	var space := l.get_world_3d().direct_space_state
	for id: String in l.arenas:
		for w: Array in l.arenas[id].waves:
			for f: Array in w:
				var y: float = f[3] if f.size() > 3 else l.b.rooms[l.arenas[id].room].y
				var to := Vector3(f[1], y, f[2])
				var big: bool = f[0] in ["mass", "officer", "director"]
				sh.radius = 0.9 if big else 0.4
				sh.height = 2.2 if big else 1.7
				var q := PhysicsShapeQueryParameters3D.new()
				q.shape = sh
				q.transform.origin = to + Vector3.UP * (sh.height * 0.5 + 0.2)
				q.collision_mask = Combat.WORLD
				var hit := space.intersect_shape(q, 1)
				if not hit.is_empty() and f[0] != "drone":
					notes.append("%s in arena %s at %.1f %.1f %.1f is inside something" % [f[0], id, to.x, to.y, to.z])
				var pth := l.route(from, to, big)
				var end: Vector3 = pth[-1] if pth.size() else from
				if f[0] != "drone" and (Vector2(end.x - to.x, end.z - to.z).length() > 0.9 or absf(end.y - to.y) > 0.9):
					notes.append("%s in arena %s at %.1f %.1f %.1f cannot reach the player (nearest %.1f %.1f %.1f)" % [f[0], id, to.x, to.y, to.z, end.x, end.y, end.z])
	# Getting near a thing is not enough: is there a place to stand from which the game lets you use it?
	for u: Node3D in l.usables:
		var at: Vector3 = u.use_point()
		var ok := false
		for i in 48:
			var foot := l.near_floor(Vector3(at.x, at.y - 1.0, at.z) + Vector3.RIGHT.rotated(Vector3.UP, TAU * i / 16.0) * [1.1, 1.6, 2.1][i / 16])
			var eye := foot + Vector3.UP * (l.player.eye().y - l.player.global_position.y)
			if eye.distance_to(at) < u.get_meta("reach", 2.7) and Combat.clear(l.player, eye, eye + (at - eye) * 0.9):
				ok = true
				break
		if not ok:
			notes.append("%s '%s' at %.1f %.1f %.1f can be reached but not used" % [u.get_class() if not u is Paper else "paper " + u.doc, u.get("prompt"), at.x, at.y, at.z])
	if o.has("reach"):
		for n in notes:
			print("  ! ", n)
		print("reach checked: %d things, %d unreachable" % [l.pickups.size() + l.enemies.size() + l.usables.size(), notes.size()])
		over = true
		_finish(notes.is_empty())


func _done(ok: bool) -> void:
	if over:
		return
	if o.has("budget"):
		printerr("FRAME_BUDGET incomplete: chapter stopped before the requested capture ended.")
		ok = false
	over = true
	for a: String in ["fire", "alt_fire", "stamp", "forward", "back", "left", "right"]:
		Input.action_release(a)
	var l: Level = main.level
	var t: Dictionary = l.tally
	print("%s  time %d:%02d  kills %d/%d  items %d/%d  secrets %d/%d  denied %d  taken %.0f  won back %.0f  would have died %d  checkpoints %d" % ["FINISHED" if ok else "STOPPED at step %d %s" % [step, steps[mini(step, steps.size() - 1)]],
		int(clock) / 60, int(clock) % 60, t.kills, t.total, t.items, t.items_total, t.secrets, l.secrets, l.player.stats.denied, l.player.stats.taken, l.player.stats.recovered, deaths, saves])
	print("hurt by ", l.player.blows, "   last: ", l.player.last_blow)
	print("ammo ", l.player.arms.pack().get("ammo", {}))
	for n in notes:
		print("  ! ", n)
	for x: Node3D in l.extra_targets:
		if is_instance_valid(x) and x.get("hp") != null:
			print("  %s hp %.0f at %s clear %s" % [x.get("part"), x.hp, x.centre(), Combat.ray(l.player, l.player.eye(), x.centre()).get("position", "yes")])
	if not ok:
		var p := l.player.global_position
		print("  at %.1f %.1f %.1f in %s   goal '%s'   flags %s" % [p.x, p.y, p.z, l.player.room.id if l.player.room else "?", l.objective, l._flags])
		for e in l.enemies:
			if e.awake():
				print("  awake: %s at %.1f %.1f %.1f hp %.0f state %d sees %s" % [e.kind, e.global_position.x, e.global_position.y, e.global_position.z, e.hp, e.state, e.sees])
	_finish(ok)


func _finish(ok: bool) -> void:
	over = true
	main._drop_level()
	Mats.forget()
	await FrameBudget.finish_audio(get_tree())
	get_tree().quit(0 if ok else 1)


## frames=1, in a window at speed=1: how even the frames are, and what was happening in the long ones.
var _ft: Array[float] = []
var _gt: Array[float] = []
var _tick := 0
var _pipes := 0
var _new_pipelines := 0
var _pipeline_frames := 0
var _pipeline_over_budget := 0
var _pipeline_worst_ms := 0.0
var _load_ := [0.0, 0.0, 0.0]
var _known := 0
var _detail := 1.0
var _kids := {}

func _pipe_count() -> int:
	var n := 0
	for m in [Performance.PIPELINE_COMPILATIONS_MESH, Performance.PIPELINE_COMPILATIONS_SURFACE, Performance.PIPELINE_COMPILATIONS_DRAW]:
		n += int(Performance.get_monitor(m))
	return n


## ab=1: turns one thing off for half a second at a time all through a fight, and compares.
const AB := ["all on", "no bounce light", "all on", "no ssil", "all on", "no reflections", "all on", "no fog", "all on", "no shadows", "all on", "no weapon", "all on", "no enemies", "all on", "no display", "all on", "no glow", "all on", "no pickups", "all on", "no props"]
var _ab := {}
var _ab_i := -1

func _compare() -> void:
	var l: Level = main.level
	var e: Environment = l.env.environment
	var i := int(clock / 0.5) % AB.size()
	if i != _ab_i:
		_ab_i = i
		var w: String = AB[i]
		e.sdfgi_enabled = w != "no bounce light"
		e.ssil_enabled = w != "no ssil"
		e.ssr_enabled = w != "no reflections"
		e.volumetric_fog_enabled = w != "no fog"
		e.glow_enabled = w != "no glow"
		for list: Array in l.lamps.values():
			for a: Lamp in list:
				if a.light and a.has_meta("shadow"):
					a.light.shadow_enabled = a.get_meta("shadow") and w != "no shadows"
					if a.twin:
						a.twin.shadow_enabled = a.light.shadow_enabled
		l.player.arms.visible = w != "no weapon"
		for x in l.enemies:
			if is_instance_valid(x):
				x.rig.visible = w != "no enemies"
		main.hud.visible = w != "no display"
		for x in l.pickups:
			if is_instance_valid(x):
				x.visible = w != "no pickups"
		for r in l.b.order:
			for c in r.node.get_children():
				if c.has_meta("prop"):
					c.visible = w != "no props"
	elif fmod(clock, 0.5) > 0.2:
		if not _ab.has(i):
			_ab[i] = []
		_ab[i].append(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME) if o.ab == "draws" else RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()))


func _compared() -> void:
	for i in range(1, AB.size(), 2):
		var near: Array = _ab.get(i - 1, []) + _ab.get((i + 1) % AB.size(), [])
		var it: Array = _ab.get(i, [])
		if near.is_empty() or it.is_empty():
			continue
		near.sort()
		it.sort()
		print("  %-18s saves %.1f of %.1f" % [AB[i], near[near.size() / 2] - it[it.size() / 2], near[near.size() / 2]])


func _process(_dt: float) -> void:
	if o.has("ab") and not over and main and not main.busy and main.level:
		_compare()
	if not o.has("frames") or over or main == null or main.busy or main.level == null:
		_tick = 0
		return
	if o.has("budget") and (get_tree().paused or main.menu.showing()):
		_tick = 0
		return
	var now := Time.get_ticks_usec()
	var pipes := _pipe_count()
	if _tick > 0 and (clock > 0.5 or o.has("budget")):
		var ms := (now - _tick) / 1000.0
		_ft.append(ms)
		_load_[0] += Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)
		_load_[1] += Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
		_load_[2] += Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)
		_gt.append(RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()))
		# Count only deltas inside the same stretch of measured gameplay.
		# A counter increase and a slow frame can coincide for unrelated reasons.
		if pipes > _pipes:
			_new_pipelines += pipes - _pipes
			_pipeline_frames += 1
			_pipeline_worst_ms = maxf(_pipeline_worst_ms, ms)
			if ms > FrameBudget.FRAME_MS:
				_pipeline_over_budget += 1
		if ms > 34.0 or pipes > _pipes:
			var awake := 0
			for e in main.level.enemies:
				awake += 1 if is_instance_valid(e) and e.awake() else 0
			# Godot updates these monitors periodically. Only ms is timed for this exact frame.
			var room: Builder.Room = main.level.player.room
			print("  frame %6.1f ms at %5.1f s  process %.1f  physics %.1f  gpu %.1f  new pipelines %d  awake %d  room %s  %s" % [
				ms, clock, Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0,
				Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0, _gt[-1],
				pipes - _pipes, awake, room.id if room else "?", steps[mini(step, steps.size() - 1)]])
			if not o.has("budget") and (ms > 100.0 or pipes > _pipes):
				_report_changes()
	if not o.has("budget"):
		_known = Mats._models.size()
		_detail = Game.settings.detail
		_kids.clear()
		for n in main.level.get_children():
			_kids[n.get_instance_id()] = true
	_pipes = pipes
	_tick = now
	if clock > float(o.frames) and o.frames != "0":
		over = true
		_finish(_report_frames())


func _report_changes() -> void:
	var news := []
	if Mats._models.size() != _known:
		news.append(Mats._models.keys().slice(_known))
	if Game.settings.detail != _detail:
		news.append("detail %.2f to %.2f" % [_detail, Game.settings.detail])
	for n in main.level.get_children():
		if not _kids.has(n.get_instance_id()):
			news.append(n.get_script().get_global_name() if n.get_script() else n.get_class())
	print("        new: %s   room %s   pipelines mesh %d surface %d draw %d" % [news, main.level.player.room.id if main.level.player.room else "?", Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_MESH), Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_SURFACE), Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_DRAW)])


func _report_frames() -> bool:
	_compared()
	var n := _ft.size()
	if n == 0:
		printerr("FRAMES no samples")
		return false
	_ft.sort()
	_gt.sort()
	var gpu := "unavailable"
	if _gt[-1] > 0.0:
		gpu = "middle %.2f  95%% %.2f ms" % [_gt[n / 2], FrameBudget.percentile(_gt, 95)]
	print("FRAMES %d   mean %.3f   middle %.2f   95%% %.3f   99%% %.3f   worst %.3f ms   over 20 ms: %d   over 50 ms: %d   gpu %s" % [
		n, FrameBudget.mean_ms(_ft), _ft[n / 2], FrameBudget.percentile(_ft, 95), FrameBudget.percentile(_ft, 99), _ft[-1],
		_ft.filter(func(x: float) -> bool: return x > 20.0).size(),
		_ft.filter(func(x: float) -> bool: return x > FrameBudget.STALL_MS).size(), gpu])
	print("PICTURE %.2f million triangles, %.0f draws, %.0f objects a frame, shadows included" % [_load_[0] / n / 1e6, _load_[1] / n, _load_[2] / n])
	if _pipeline_frames > 0:
		print("PIPELINES %d reported across %d frames, %d over %.2f ms, worst %.3f ms" % [
			_new_pipelines, _pipeline_frames, _pipeline_over_budget, FrameBudget.FRAME_MS, _pipeline_worst_ms])
	else:
		print("PIPELINES no increases reported during this capture")
	if not o.has("budget"):
		return true
	var issues := FrameBudget.failures(_ft)
	if _load_[1] <= 0:
		issues.append("no draw calls recorded")
	print("FRAME_BUDGET ", "OK" if issues.is_empty() else "FAILED: " + ", ".join(issues))
	return issues.is_empty()


func _physics_process(dt: float) -> void:
	if over or main == null or main.busy or main.level == null:
		return
	if main.menu.showing():
		if main.level.over:
			return
		main._chose("resume", null)
		if o.has("budget"):
			Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		return
	var l: Level = main.level
	var p: Player = l.player
	if p == null or not is_instance_valid(p):
		return
	clock += dt
	step_t += dt
	if Engine.time_scale != Game.speed and Engine.time_scale > 0.9:
		print("  fast-forward was off (%.2f) at %.1f s" % [Engine.time_scale, clock])
		Engine.time_scale = Game.speed
	if o.has("load") and Engine.get_physics_frames() % 240 == 0:
		var awake_bodies := {}
		for n: Node in l.find_children("*", "RigidBody3D", true, false) + get_tree().root.find_children("*", "RigidBody3D", true, false):
			if not n.sleeping and not n.freeze:
				var k: String = n.get_parent().get_script().resource_path.get_file() if n.get_parent() and n.get_parent().get_script() else str(n.get_parent().name)
				awake_bodies[k] = awake_bodies.get(k, 0) + 1
		print("   load %.0f s: tick %.1f ms  active %d  pairs %d  islands %d  %s  areas %d" % [clock, Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0, Performance.get_monitor(Performance.PHYSICS_3D_ACTIVE_OBJECTS), Performance.get_monitor(Performance.PHYSICS_3D_COLLISION_PAIRS), Performance.get_monitor(Performance.PHYSICS_3D_ISLAND_COUNT), awake_bodies, l.find_children("*", "Area3D", true, false).size()])
		print("      fps %.0f  process %.1f ms  nav %.1f ms  nodes %d  real %d" % [Engine.get_frames_per_second(), Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, Performance.get_monitor(Performance.TIME_NAVIGATION_PROCESS) * 1000.0, Performance.get_monitor(Performance.OBJECT_NODE_COUNT), Time.get_ticks_msec()])
	if clock > float(o.get("limit", 1500)):
		_done(false)
		return
	if o.has("reload") and saves > seen_save and saves == int(o.reload) and not l.over:
		seen_save = saves
		_reload()
		return
	low = minf(low, p.health)
	step_low = minf(step_low, p.health)
	if o.has("to") and step >= int(o.to):
		_done(true)
		return
	if p.health < 25.0 and not o.has("mortal"):
		deaths += 1
		notes.append("nearly died in %s at %d s, step %d" % [p.room.id if p.room else "?", int(clock), step])
		p.health = 100.0
		p.pending = 0.0
	if not p.alive:
		_done(false)
		return
	for h in l.get_children():
		if h is Hazard and h.what == "wave" and p.is_on_floor():
			var gap: float = Vector2(h.global_position.x - p.global_position.x, h.global_position.z - p.global_position.z).length() - h._t * h.speed
			if gap > 0.0 and gap < h.speed * 0.2 + 0.7:
				p._buffer = 0.12
	var foe := _fight(l, p, dt)
	var done := _follow(l, p, dt, foe)
	if done:
		print("  %5.0fs (%d real)  step %d %s  health %.0f (low %.0f)  %d awake" % [clock, Time.get_ticks_msec() / 1000, step, " ".join(steps[step].map(func(v: Variant) -> String: return str(v))), p.health, step_low, l.enemies.filter(func(e: Enemy) -> bool: return e.awake()).size()])
		step += 1
		step_t = 0.0
		step_low = 100.0
		path = PackedVector3Array()
		if step >= steps.size():
			step = steps.size() - 1
	elif step_t > float(o.get("patience", 80)):
		notes.append("gave up on step %d %s" % [step, steps[step]])
		_done(false)


## Take the first steps as read, so one stretch can be tested alone.
func _skip(n: int) -> void:
	var l: Level = main.level
	for i in n:
		var s: Array = steps[i]
		match s[0]:
			"go":
				l.player.global_position = Vector3(s[1], s[2] + 0.1, s[3])
			"wait", "use":
				l.do(s[1])
			"get":
				for k in l.pickups.duplicate():
					if is_instance_valid(k) and k.what == s[1]:
						k.visible = true
						k.collect(l.player)
						l.pickups.erase(k)
						break
		step = i + 1
	if n > 0:
		for e in l.enemies.duplicate():
			if e.global_position.distance_to(l.player.global_position) < 5.0:
				l.enemies.erase(e)
				e.queue_free()
		for w: String in l.player.arms.have:
			l.player.arms.give(Arsenal.DEFS[w].ammo, 40)
		l.player.reset_physics_interpolation()


## Finds every undisclosed area on foot, with nobody in the way.
func _secrets() -> void:
	var l: Level = main.level
	var p: Player = l.player
	over = true  # nothing else drives
	var found := 0
	var list: Array = load("res://test/routes.gd").SECRETS[Game.chapter]
	for s: Dictionary in list:
		for f: String in s.do:
			if not l.done(f):
				l.do(f)
		for i in 90:
			for e in l.enemies.duplicate():
				l.enemies.erase(e)
				e.queue_free()
			await get_tree().physics_frame
		for d: Door in l.doors.values():
			if d.id in ["cell", "panel"]:
				d.unlock(true)
		p.global_position = Vector3(s.at[0], s.at[1] + 0.1, s.at[2])
		p.velocity = Vector3.ZERO
		var had: int = l.tally.secrets
		var why := ""
		for w: Array in s.way:
			steps = [w]
			step = 0
			path = PackedVector3Array()
			var to := Vector3(w[1], w[2], w[3])
			var ok := false
			for i in 900:
				p.health = 100.0
				for e in l.enemies.duplicate():
					l.enemies.erase(e)
					e.queue_free()
				var here := p.global_position
				if w[0] == "hit":
					var d := (to - p.eye()).normalized()
					p.face(atan2(-d.x, -d.z), asin(d.y))
					if Vector2(to.x - here.x, to.z - here.z).length() > 1.7 and i < 60:
						_press(p, to - here)
					else:
						_stop()
					if i % 40 == 20:
						p.arms.stamp()
					ok = i > 150
				elif w[0] == "climb":
					var flat := Vector2(to.x - here.x, to.z - here.z)
					p.face(atan2(-(to.x - here.x), -(to.z - here.z)))
					_press(p, to - here)
					if (p.is_on_floor() or p.swimming) and i % 12 == 0:
						p._buffer = 0.12
					ok = flat.length() < 0.8 and here.y > to.y - 0.7
				else:
					ok = _follow(l, p, 1.0 / 60.0, null)
				if ok:
					break
				await get_tree().physics_frame
			_stop()
			if not ok:
				why = "  stuck on %s at %.1f %.1f %.1f in %s" % [w, p.global_position.x, p.global_position.y, p.global_position.z, p.room.id if p.room else "?"]
				break
			for i in 20:
				await get_tree().physics_frame
		if l.tally.secrets > had:
			found += 1
			print("  found %s" % s.name)
		else:
			print("  MISSED %s%s" % [s.name, why])
	var all := l.secrets
	print("SECRETS %d of %d found" % [found, all])
	_finish(found == all)


func _reload() -> void:
	print("  -- reloading from checkpoint %d at step %d" % [saves, step])
	# Through text and back, as it goes to disk.
	Game.resume = JSON.parse_string(JSON.stringify(Game.resume))
	var before: Dictionary = Game.resume.duplicate(true)
	main.play(Game.chapter)
	while main.busy:
		await get_tree().process_frame
	_hook()
	path = PackedVector3Array()
	var l: Level = main.level
	if l._flags != before.flags:
		notes.append("flags changed by reload: %s became %s" % [before.flags, l._flags])
	print("  -- back, %d enemies left, goal '%s'" % [l.enemies.size(), l.objective])
	for k: String in ["total", "kills", "items_total", "secrets"]:
		if int(l.tally[k]) != int(before.tally[k]):
			notes.append("%s was %d, now %d after reloading" % [k, before.tally[k], l.tally[k]])


# ------------------------------------------------------------------ doing one thing

func _follow(l: Level, p: Player, dt: float, foe: Enemy) -> bool:
	var s: Array = steps[step]
	var here := p.global_position
	match s[0]:
		"go":
			var to := Vector3(s[1], s[2], s[3])
			if here.distance_to(to) < 1.3:
				return true
			_walk(l, p, to, dt, foe)
		"get":
			var best: Pickup = null
			for k in l.pickups:
				if is_instance_valid(k) and k.what == s[1] and (best == null or k.global_position.distance_to(here) < best.global_position.distance_to(here)):
					best = k
			if best == null:
				return true
			if best.visible:
				_walk(l, p, best.global_position, dt, foe)
		"use":
			if l.done(s[1]):
				return true
			for u: Node3D in l.usables:
				if u.opt.get("flag", "") == s[1] or (u is Switch and u.flag == s[1]):
					var at: Vector3 = u.use_point()
					if Vector2(at.x - here.x, at.z - here.z).length() > 1.6:
						_walk(l, p, at, dt, foe)
					elif foe == null:
						var d := (at - p.eye()).normalized()
						p.face(atan2(-d.x, -d.z), asin(d.y))
						_stop()
						if p.focus == u and u.can_use():
							u.use(p)
		"wait":
			if l.done(s[1]):
				return true
			# Some things only happen once you are there. Whoever is about has 20 seconds to be dealt with first.
			if s.size() > 4 and foe == null and (step_t > 20.0 or not l.enemies.any(func(e: Enemy) -> bool: return e.awake())):
				var there := Vector3(s[2], s[3], s[4])
				if here.distance_to(there) > 1.5:
					_walk(l, p, there, dt, null)
				else:
					_stop()
			else:
				_hunt(l, p, dt, foe)
		"fight":
			if step_t > 1.5 and l.enemies.filter(func(e: Enemy) -> bool: return e.awake() and e.global_position.distance_to(here) < 45.0 and (step_t < 20.0 or not _shut_in(l, e, here))).is_empty():
				return true
			_hunt(l, p, dt, foe)
		"end":
			_hunt(l, p, dt, foe)
		"stamp", "deny":
			if s[0] == "deny":
				if _refused < 0:
					_refused = 0
					l.boss.refused.connect(func() -> void: _refused += 1)
				if _refused > 0:
					print("  stamped it DENIED: refused, standing at %.0f %.0f, health %.0f" % [here.x, here.z, p.health])
					return true
			elif l.done(s[1]):
				return true
			var pg: Node3D = l.boss.page_body
			if Vector2(pg.global_position.x - here.x, pg.global_position.z - here.z).length() > 2.2:
				_walk(l, p, pg.global_position, dt, null)
			else:
				_stop()
				var d := (pg.global_position - p.eye()).normalized()
				p.face(atan2(-d.x, -d.z), asin(d.y))
				p.arms.stamp()
	return false


var _refused := -1

## Behind a door that is still locked: they can wait there, and so can we.
func _shut_in(l: Level, e: Enemy, here: Vector3) -> bool:
	for d: Door in l.doors.values():
		if d.locked and d.global_position.distance_to(e.global_position) < 9.0:
			var pth := l.route(here, e.global_position)
			return pth.is_empty() or Vector2(pth[-1].x - e.global_position.x, pth[-1].z - e.global_position.z).length() > 1.5 or Combat.ray(l.player, e.global_position + Vector3.UP, d.global_position + Vector3.UP).is_empty()
	return false


func _hunt(l: Level, p: Player, dt: float, foe: Enemy) -> void:
	if o.has("watch") and foe == null and step_t > 60.0 and int(step_t * 60.0) % 300 == 0:
		for e in l.enemies:
			if e.awake():
				print("   watch %.0f: %s at %.1f %.1f %.1f  move %s vel %s state %d act %s perch %s blind %s   me %.1f %.1f %.1f" % [step_t, e.kind, e.global_position.x, e.global_position.y, e.global_position.z, e.move, e.velocity, e.state, e.act, e.get("_perch"), e.get("_blind"), p.global_position.x, p.global_position.y, p.global_position.z])
	if foe:
		_circle(p, foe, dt)
		return
	var best: Node3D = null
	for e: Node3D in l.enemies + l.extra_targets:
		if is_instance_valid(e) and (not e is Enemy or e.awake()) and not e.dead() and (best == null or e.global_position.distance_to(p.global_position) < best.global_position.distance_to(p.global_position)):
			best = e
	if best and not best is Enemy and best.global_position.distance_to(p.global_position) < 17.0:
		# Fight big things from across the room, except to stamp a pen that is stuck.
		var to := best.global_position - p.global_position
		to.y = 0.0
		if best.open():
			_press(p, to)
		else:
			if randf() < 0.01:
				strafe = -strafe
			_press(p, to.normalized().cross(Vector3.UP) * strafe - to.normalized() * (0.8 if to.length() < 13.0 else 0.0))
		return
	if best and best.global_position.distance_to(p.global_position) < 60.0:
		_walk(l, p, best.global_position, dt, null)
	else:
		_stop()


func _stop() -> void:
	for a: String in ["forward", "back", "left", "right"]:
		Input.action_release(a)


func _press(p: Player, w: Vector3) -> void:
	var v := Basis(Vector3.UP, p.yaw).inverse() * w.normalized()
	for q: Array in [["right", v.x], ["left", -v.x], ["back", v.z], ["forward", -v.z]]:
		if q[1] > 0.15:
			Input.action_press(q[0], q[1])
		else:
			Input.action_release(q[0])


func _circle(p: Player, foe: Enemy, _dt: float) -> void:
	var to := foe.global_position - p.global_position
	to.y = 0
	if randf() < 0.01:
		strafe = -strafe
	var want := to.normalized().cross(Vector3.UP) * strafe
	var near := 2.0 if foe.open() else 8.0
	if not p.arms.have.keys().any(func(w: String) -> bool: return _can_pay(p, w)) if p.arms.have is Dictionary else false:
		near = 0.5  # nothing left but the stamp
		want = to.normalized()
	if to.length() > near + 4.0 or foe.open():
		want += to.normalized()
	elif to.length() < near:
		want -= to.normalized()
	_press(p, want)


func _walk(l: Level, p: Player, to: Vector3, dt: float, foe: Enemy) -> void:
	if foe and foe.global_position.distance_to(p.global_position) < 22.0:
		_circle(p, foe, dt)
		still = 0.0
		return
	var here := p.global_position
	path_t -= dt
	if path_t <= 0.0 or path.is_empty():
		path_t = 1.0
		path = l.route(here, to)
		path_i = 1
	while path_i < path.size() and Vector2(path[path_i].x - here.x, path[path_i].z - here.z).length() < 0.5:
		path_i += 1
	var next := path[path_i] if path_i < path.size() else to
	var w := next - here
	w.y = 0
	if foe == null and w.length() > 0.1:
		p.face(lerp_angle(p.yaw, atan2(-w.x, -w.z), 0.3))
	_press(p, w)
	if last.distance_to(here) > 0.8:
		last = here
		still = 0.0
	else:
		still += dt
		if p.swimming or (still > 1.2 and p.is_on_floor()):
			p._buffer = 0.12
		if still > 4.0:
			still = -2.0
			notes.append("stuck at %.1f %.1f %.1f heading for %.1f %.1f %.1f (step %d)" % [here.x, here.y, here.z, to.x, to.y, to.z, step])
			last = here
			strafe = -strafe


# ------------------------------------------------------------------ fighting

func _fight(l: Level, p: Player, _dt: float) -> Enemy:
	var best: Enemy = null
	var bd := 40.0
	for e in l.enemies:
		if e.awake() and e.state != Enemy.ARRIVE:
			var d := e.global_position.distance_to(p.global_position) - (6.0 if e.open() else 0.0)
			if d < bd and Combat.clear(p, p.eye(), e.centre()):
				bd = d
				best = e
	if best and bd > 9.0 and l.extra_targets.any(func(x: Variant) -> bool: return is_instance_valid(x) and not x.dead()):
		best = null  # the big thing matters more than its staff
	var mark: Node3D = best
	if mark == null:
		for x: Node3D in l.extra_targets:
			if is_instance_valid(x) and not x.dead() and Combat.clear(p, p.eye(), x.centre()) and (mark == null or (x.open() and x.centre().distance_to(p.eye()) < 9.0)):
				mark = x
	Input.action_release("stamp")
	if mark == null:
		Input.action_release("fire")
		return null
	var d: Vector3 = (mark.centre() - p.eye()).normalized()
	var skill := 0.22
	p.face(lerp_angle(p.yaw, atan2(-d.x, -d.z), skill), lerpf(p.pitch, asin(clampf(d.y, -1, 1)), skill))
	var dist := mark.global_position.distance_to(p.global_position)
	if p.arms.now == "" or dist < 2.6 or (mark and mark.open() and dist < 4.5) or (best and best.open() and dist < 4.0):
		if Engine.get_physics_frames() % 20 == 0:
			Input.action_press("stamp")
	_choose(p, dist, best)
	if p.aim().dot(d) > 0.985:
		Input.action_press("fire")
	else:
		Input.action_release("fire")
	return best


func _choose(p: Player, dist: float, e: Enemy) -> void:
	if Engine.get_physics_frames() % 40 != 0:
		return
	var want: Array = ["audit_repeater", "staple_driver", "plasma_copier", "twin_bore_riveter"] if dist > 9.0 else ["twin_bore_riveter", "plasma_copier", "audit_repeater", "staple_driver"]
	if e and e.top_hp > 150 and dist > 6.0:
		want.push_front("catastrophe_launcher")
		want.push_front("binding_engine")
	for w: String in want:
		if p.arms.have.has(w) and _can_pay(p, w):
			if p.arms.now != w:
				p.arms.select(w)
			return


func _can_pay(p: Player, w: String) -> bool:
	var d: Dictionary = Arsenal.DEFS[w]
	return int(p.arms.ammo.get(d.get("ammo", ""), 0)) >= int(d.get("cost", 1))
