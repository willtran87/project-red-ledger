extends Node
var main: Node
## Drives a level for tests.  godot --path . res://test/play.tscn -- level=res://test/arena.gd shots=DIR at="x,y,z,yaw,pitch;..." fight=SECONDS
var o := {}
func _ready() -> void:
	Game.bot = true
	for a in OS.get_cmdline_user_args():
		o[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
	Game.difficulty = int(o.get("diff", 2))
	Game.settings.quality = int(o.get("q", 2))
	Game.resume = {}
	main = load("res://src/main.gd").new()
	main.name = "Main"
	add_child(main)
	await get_tree().process_frame
	var chap := int(o.get("ch", -1))
	if o.has("level"):
		Game.CHAPTERS  # keep the list as it is, and borrow the first slot
		main._drop_level()
		Game.chapter = 0
		var t0 := Time.get_ticks_msec()
		main.level = (load(o.level) as GDScript).new()
		main.level.process_mode = Node.PROCESS_MODE_PAUSABLE
		if main.back:
			main.back.queue_free()
			main.back = null
		main.menu.clear()
		main.add_child(main.level)
		main.level.finished.connect(func() -> void: print("LEVEL FINISHED"))
		main.level.lost.connect(func() -> void: print("PLAYER DIED"))
		await main.level.raise_up(func(_k: float) -> void: await get_tree().process_frame)
		main.hud.bind(main.level)
		main.hud.visible = true
		Sfx.music(main.level.music_id)
		print("built in ", Time.get_ticks_msec() - t0, " ms")
	elif chap >= 0:
		if chap > 0:
			main._kit(chap)
		var t0 := Time.get_ticks_msec()
		main.play(chap)
		while main.busy:
			await get_tree().process_frame
		print("built in ", Time.get_ticks_msec() - t0, " ms")
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var lv: Level = Game.level
	if o.has("near"):
		Lamp.near = float(o.near)
	if o.has("lean"):          # 0 or 1: with or without the extras in the lighting
		Game.try_detail(float(o.get("detail", 1.0)), o.lean == "1")
	if o.has("boom"):          # an explosion six metres ahead, just before the picture
		get_tree().create_timer(1.1).timeout.connect(func() -> void: Fx.explosion(lv.player.eye() + lv.player.aim() * 6.0 + Vector3.DOWN * 1.2, 4.0))
	if o.has("do"):
		for f: String in o.do.split(","):
			lv.do(f)
	if o.has("pay"):
		lv.boss.stage = Uninsurable.PAGE
		lv.boss.answer(true)
	if o.has("give"):
		for f: String in o.give.split(","):
			lv.player.arms.add(f, 200)
	if o.has("select"):
		lv.player.arms.select(o.select)
	if o.has("at"):
		var i := 0
		for s: String in o.at.split(";"):
			var v := s.split_floats(",")
			lv.player.frozen = not o.has("live")
			lv.player.global_position = Vector3(v[0], v[1], v[2])
			lv.player.reset_physics_interpolation()
			lv.player.velocity = Vector3.ZERO
			lv.player.face(deg_to_rad(v[3]), deg_to_rad(v[4]) if v.size() > 4 else 0.0)
			lv.player.health = 100.0
			if o.has("secs"):
				await get_tree().create_timer(float(o.secs)).timeout
			else:
				for k in int(o.get("wait", 50)):
					await get_tree().process_frame
			if o.has("shots"):
				await _snap("%s/%s%02d.png" % [o.shots, o.get("name", "s"), i])
			if o.has("perf"):
				print("view %s" % s)
				await _measure()
				if o.has("sweep"):
					for knob: String in o.sweep.split(","):
						await _turn_knob(lv, knob)
						for k in 25:
							await get_tree().process_frame
						print("  ", knob)
						await _measure()
				if o.has("cost"):
					var en: Environment = lv.env.environment
					for q: String in ["ssil_enabled", "ssr_enabled", "ssao_enabled", "sdfgi_enabled", "volumetric_fog_enabled", "glow_enabled"]:
						if en.get(q):
							en.set(q, false)
							print("  without ", q)
							await _measure()
							en.set(q, true)
					var lamps_on: Array = []
					for li: Light3D in lv.find_children("*", "Light3D", true, false):
						if li.shadow_enabled:
							lamps_on.append(li)
							li.shadow_enabled = false
					print("  without shadows (%d)" % lamps_on.size())
					await _measure()
					for li: Light3D in lamps_on:
						li.shadow_enabled = true
					for li: Light3D in lv.find_children("*", "AreaLight3D", true, false):
						li.visible = false
					print("  without area lights")
					await _measure()
			i += 1
	if o.has("arms"):
		await _arms()
	if o.has("fight"):
		await _fight(float(o.fight))
	await _measure()
	print("fps %d  draws %d  prims %d  gpu %.1f ms" % [Engine.get_frames_per_second(), Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME), RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())])
	main._drop_level()
	Mats.forget()
	get_tree().quit()
func _snap(path: String) -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.save_png(path)
	img.resize(64, 36, Image.INTERPOLATE_LANCZOS)
	var sum := 0.0
	for y in 36:
		for x in 64:
			sum += img.get_pixel(x, y).srgb_to_linear().get_luminance()
	print("light %.4f  %s" % [sum / 2304.0, path.get_file()])
func _fight(secs: float) -> void:
	var p: Player = Game.player
	p.frozen = false
	var t := 0.0
	var n := 0
	while t < secs and is_instance_valid(p) and p.alive:
		var e = Game.level.nearest_to_aim(p.eye(), p.aim(), 179.0, 60.0)
		if e:
			var d: Vector3 = (e.centre() - p.cam.global_position).normalized()
			p.face(atan2(-d.x, -d.z), asin(d.y))
			Input.action_press("fire")
			if e is Enemy and e.open() and e.global_position.distance_to(p.global_position) < 5.0:
				Input.action_press("stamp")
			else:
				Input.action_release("stamp")
		else:
			Input.action_release("fire")
		Input.action_press("left" if fmod(t, 2.0) < 1.0 else "right")
		Input.action_release("right" if fmod(t, 2.0) < 1.0 else "left")
		await get_tree().process_frame
		t += get_process_delta_time()
		if o.has("shots") and int(t / float(o.get("every", 1.0))) > n:
			n += 1
			await _snap("%s/f%02d.png" % [o.shots, n])
	print("fight: alive %s health %.0f kills %d taken %.0f won back %.0f denied %d" % [p.alive, p.health, Game.level.tally.kills, p.stats.taken, p.stats.recovered, p.stats.denied])
func _arms() -> void:
	var p: Player = Game.player
	p.frozen = false
	for id: String in Arsenal.LIST:
		p.arms.add(id, 100)
	for id: String in Arsenal.LIST:
		p.arms.select(id)
		for k in 45:
			await get_tree().process_frame
		await _snap("%s/w_%s.png" % [o.shots, id])
	p.arms.stamp()
	for i in 6:
		await get_tree().create_timer(0.035).timeout
		await _snap("%s/z_stamp%d.png" % [o.shots, i])
func _measure() -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	for k in 20:
		await get_tree().process_frame
	var t0 := Time.get_ticks_usec()
	var proc := 0.0
	var phys := 0.0
	var gpu := 0.0
	var cpu := 0.0
	for k in 60:
		await get_tree().process_frame
		proc += Performance.get_monitor(Performance.TIME_PROCESS)
		phys += Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)
		gpu += RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
		cpu += RenderingServer.viewport_get_measured_render_time_cpu(get_viewport().get_viewport_rid())
	print("frame %.1f ms   script %.1f   physics %.1f   render cpu %.1f   gpu %.1f   enemies %d" % [(Time.get_ticks_usec() - t0) / 60000.0, proc / 0.06, phys / 0.06, cpu / 60.0, gpu / 60.0, Game.level.enemies.size() if Game.level else 0])


## One setting at a time, to see what each is worth: near:5  px:1.6  shade:14  atlas:2048  soft:1
func _turn_knob(lv: Level, knob: String) -> void:
	var v := float(knob.get_slice(":", 1))
	var vp := get_viewport()
	match knob.get_slice(":", 0):
		"mode":  # 0 bilinear, 3 metalfx spatial, 4 metalfx temporal; plus 10 for taa
			vp.use_taa = v >= 10.0
			vp.scaling_3d_mode = (int(v) % 10) as Viewport.Scaling3DMode
		"hitch":
			var worst := 0.0
			for n in 6:
				vp.scaling_3d_scale = clampf(vp.scaling_3d_scale * (0.92 if n % 2 == 0 else 1.0 / 0.92), 0.34, 1.0)
				for k in 12:
					var t := Time.get_ticks_usec()
					await get_tree().process_frame
					worst = maxf(worst, (Time.get_ticks_usec() - t) / 1000.0)
			print("  worst frame while changing scale: %.1f ms" % worst)
		"fit":
			lv.process_mode = Node.PROCESS_MODE_PAUSABLE
			for k in 150:
				await get_tree().process_frame
			var had := Game.gpu_ms
			main.pause()
			await get_tree().process_frame
			main._chose("resume", null)
			print("  learned %.1f ms, detail now %.2f" % [had, Game.settings.detail])
		"near":
			Lamp.near = v
		"px":
			var size := Vector2(DisplayServer.window_get_size())
			vp.scaling_3d_scale = sqrt(v * 1.0e6 / (size.x * size.y))
		"shade":
			for li: Light3D in lv.find_children("*", "Light3D", true, false):
				li.distance_fade_shadow = v
		"atlas":
			vp.positional_shadow_atlas_size = int(v)
		"soft":
			RenderingServer.positional_soft_shadow_filter_set_quality(int(v) as RenderingServer.ShadowQuality)
