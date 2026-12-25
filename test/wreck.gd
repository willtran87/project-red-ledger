extends Node
## Photographs places before, during and after they are blown apart, and times the frames while it happens.
## godot --path . res://test/wreck.tscn -- ch=0 shots=DIR [only=name] [do=flag] [dry=1] [mid=seconds until the second picture] [taken=1] [why=1]     Needs a window.

## where to stand, what to look at, then blasts: [x, y, z, radius]
const VIEWS := {
	0: {
		"pod": [[13.4, 0, -1.6], [18.0, 0.7, -6.0], [[17.2, 0.6, -5.0, 3.2], [19.2, 0.6, -6.4, 3.2]]],
		"glass": [[50.4, 0, 2.4], [57.0, 2.2, 5.6], [[56.4, 1.6, 5.6, 4.0]]],
		"pane": [[54.0, 0, 6.4], [57.0, 1.5, 5.4], [[58.4, 1.4, 5.6, 2.6]]],
		"pillar": [[43.4, 0, -4.6], [46.0, 1.7, -7.6], [[45.4, 1.4, -7.0, 2.4], [45.4, 1.6, -7.0, 2.4]]],
		"window": [[4.6, 0, -5.0], [7.4, 1.4, -7.2], [[6.6, 1.5, -7.0, 2.2]]],
		"counter": [[44.6, 0, -0.6], [46.8, 0.7, -3.6], [[46.6, 0.7, -2.2, 3.0], [46.6, 0.7, -2.2, 3.0]]],
		"exit": [[24.0, 0, -0.6], [27.6, 1.8, -0.8], [[27.2, 2.9, 0.0, 1.0], [28.1, 0.7, -1.6, 0.9]]],
		"tube": [[24.6, 0, 1.6], [27.8, 1.9, 3.2], [[27.2, 1.8, 3.2, 1.2]]]},
	1: {
		"racks": [[55.0, 0, 9.6], [60.5, 1.5, 4.4], [[59.0, 1.4, 5.6, 4.0], [61.0, 1.4, 3.0, 4.0]]],
		"bureau": [[9.6, 0, -1.0], [13.0, 1.5, -3.6], [[12.2, 1.5, -3.2, 3.4]]],
		"hang": [[18.4, 0, -1.4], [24.0, 1.6, -6.0], [[24.0, 4.6, -5.0, 1.8]]],
		"hung": [[49.6, 0, 24.4], [44.0, 0.6, 22.0], [[44.0, 4.0, 22.6, 1.8]]],
		"below": [[29.0, -5, -2.6], [23.8, -3.0, -5.8], [[24.0, 4.6, -5.0, 1.8]]],
		"foot": [[37.0, -5, 21.6], [43.4, -3.2, 23.6], [[44.0, 4.0, 22.6, 1.8]]],
		"wrecks": [[31.6, -5, -5.6], [28.0, -4.3, -8.6], [[29.4, -4.2, -7.2, 3.0], [32.6, -4.2, -8.0, 2.6]]],
		"drums": [[16.6, 0, 17.6], [14.8, 0.5, 20.6], [[15.4, 0.5, 20.0, 1.0]]],
		"generator": [[58.0, -5, 31.0], [55.0, -4.5, 32.4], [[55.6, -4.5, 32.0, 1.0]]]},
	2: {
		"shelves": [[25.0, 0, 0.2], [28.4, 1.7, -4.4], [[27.8, 1.6, -3.0, 3.4], [30.4, 1.6, -3.0, 3.4]]],
		"reading": [[60.0, 0, 6.0], [67.0, 1.4, 1.0], [[66.6, 1.4, 1.0, 3.0]]],
		"stack": [[11.8, 0, -4.6], [14.6, 1.0, -7.6], [[14.0, 1.0, -7.0, 1.4]]]},
	3: {
		"hall": [[6.0, 0, 0.4], [11.0, 2.4, -2.6], [[8.4, 1.6, -2.4, 3.0], [8.4, 1.6, -2.4, 3.0], [14.0, 4.0, 0.0, 2.4]]],
		"pool": [[6.4, 0, -9.4], [12.0, 0.8, -13.0], [[10.4, 0.8, -12.0, 4.4]]],
		"board": [[70.0, 0, 5.0], [80.0, 2.4, 0.0], []]},
	4: {
		"nave": [[66.0, 0, 5.0], [70.5, 0.8, 1.9], [[70.4, 0.8, 2.8, 2.0]]],
		"pylon": [[70.4, 0, -1.2], [66.8, 1.8, -5.4], [[67.4, 1.8, -4.2, 1.2], [67.4, 1.8, -4.2, 1.2], [64.5, 2.4, -6.6, 2.0]]],
		"organ": [[64.5, 0, 0.6], [64.5, 2.6, -8.0], [[64.5, 2.4, -6.4, 2.2]]],
		"roll": [[32.0, 0, 2.4], [27.6, 1.5, -2.0], [[28.6, 1.6, -0.6, 1.6], [28.6, 1.2, -0.6, 1.6]]],
		"adder": [[27.0, 0, 13.6], [29.0, 1.0, 9.4], [[28.6, 1.5, 10.8, 1.8]]],
		"chute": [[0.6, 0, 0.4], [-3.6, 0.8, -2.4], [[-3.4, 0.7, -2.4, 2.4]]],
		"heart": [[96.0, 0, 0.6], [100.6, 1.8, -4.6], [[100.2, 1.6, -3.6, 1.2], [100.2, 1.6, -3.6, 1.2]]]},
}
var o := {}
var _ft: Array[float] = []
var _last := 0
var _steps := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a in OS.get_cmdline_user_args():
		o[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
	Game.bot = true
	Game.save_file = "user://test_wreck.json"
	Game.settings.captions = false
	Game.settings.crosshair = false
	var main: Node = load("res://src/main.gd").new()
	main.name = "Main"
	add_child(main)
	await get_tree().process_frame
	var ch := int(o.get("ch", 0))
	if ch > 0:
		main._kit(ch)
	main.play(ch)
	while main.busy:
		await get_tree().process_frame
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var l: Level = main.level
	var p: Player = l.player
	main.hud.visible = false
	p.arms.visible = false
	l.zones.clear()
	for f: String in o.get("do", "").split(",", false):
		l.do(f)
	for e in l.enemies.duplicate():
		l.enemies.erase(e)
		e.queue_free()
	p.frozen = true
	if o.has("taken"):
		for u: Node3D in l.pickups.duplicate():
			l.pickups.erase(u)
			u.queue_free()
	if o.has("dry"):
		l.drain("hall", -4.9, 0.0, true)
		RenderingServer.global_shader_parameter_set("wet_height", -4.4)
	for name: String in VIEWS[ch]:
		if o.has("only") and not name in o.only.split(","):
			continue
		var v: Array = VIEWS[ch][name]
		p.health = 100.0
		p.global_position = Vector3(v[0][0], v[0][1] + 0.05, v[0][2])
		p.velocity = Vector3.ZERO
		p.reset_physics_interpolation()
		var d: Vector3 = Vector3(v[1][0], v[1][1], v[1][2]) - p.eye()
		p.face(atan2(-d.x, -d.z), atan2(d.y, Vector2(d.x, d.z).length()))
		await _wait(1.6)
		await _shoot("%d_%s_0" % [ch, name])
		await _wait(0.3)
		var stages := []
		_ft.clear()
		_last = 0
		if v[2].is_empty():
			l.do("rage")
			l._blow_in()
			await _wait(0.55)
		for b: Array in v[2]:
			Combat.blast(null, Vector3(b[0], b[1], b[2]), b[3], 260.0, {"skip": p})
			await _wait(0.22)
		p.health = 100.0
		stages.append_array(_ft)
		_last = 0
		if o.has("mid"):
			await _wait(float(o.mid))
		await _shoot("%d_%s_1" % [ch, name])
		_last = 0
		await _wait(3.2)
		stages.append_array(_ft)
		_ft.clear()
		await _shoot("%d_%s_2" % [ch, name])
		stages.sort()
		if stages.size() > 4:
			print("WRECK ch%d %s: %d frames, middle %.1f ms, 95%% %.1f, worst %.1f; %d pieces, %d draws" % [ch, name, stages.size(), stages[stages.size() / 2], stages[int(stages.size() * 0.95)], stages[-1], Fx._chunks.size(), Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)])
	main._drop_level()
	Mats.forget()
	get_tree().quit()


func _process(_dt: float) -> void:
	var now := Time.get_ticks_usec()
	if _last > 0:
		var ms := (now - _last) / 1000.0
		_ft.append(ms)
		if ms > 24.0 and o.has("why"):
			print("    slow: %.0f ms   script %.1f  physics %.1f  physics steps %d  pieces %d  waiting %d  baking %s" % [ms, Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0, Engine.get_physics_frames() - _steps, Fx._chunks.size(), Game.level._crash.size() if Game.level else 0, Game.level._rebaking if Game.level else false])
	_steps = Engine.get_physics_frames()
	_last = now


func _wait(s: float) -> void:
	await get_tree().create_timer(s, true, false, true).timeout


func _shoot(name: String) -> void:
	if not o.has("shots"):
		return
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.resize(960, int(960.0 * img.get_height() / img.get_width()), Image.INTERPOLATE_LANCZOS)
	img.save_png("%s/%s.png" % [o.shots, name])
