extends Node
## Everything with a controller and nothing else: menus, settings, rebinding, then every action in play.
## godot --headless --path . res://test/pad.tscn

var main: Node
var bad := 0
var safe: Player


func _process(_dt: float) -> void:
	if is_instance_valid(safe):
		safe.health = 100.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.bot = true
	Game.resume = {}
	Game.settings = Game.DEFAULTS.duplicate(true)
	Game.bind_all()
	main = load("res://src/main.tscn").instantiate()
	add_child(main)
	await _screen("title")
	# Every page, by D-pad.
	await _choose("Settings")
	await _screen("settings")
	var v: float = Game.settings.sensitivity
	await _tap(JOY_BUTTON_DPAD_RIGHT)
	_same("a slider moves with the D-pad", Game.settings.sensitivity > v)
	var seen := {}
	for i in 40:
		var f := get_viewport().gui_get_focus_owner()
		seen[f] = true
		await _tap(JOY_BUTTON_DPAD_DOWN)
	_same("the D-pad reaches the bottom of Settings", seen.keys().any(func(b: Variant) -> bool: return b is Button and b.text == "Back"))
	_same("and passes every row (%d)" % seen.size(), seen.size() >= 21)
	await _tap(JOY_BUTTON_B)
	await _screen("title")
	await _choose("Controls")
	await _screen("controls")
	await _press_named("jump_pad")
	await _tap(JOY_BUTTON_Y)
	await _wait(0.2)
	_same("jump is on Y now", Game.code_of("jump", true) == JOY_BUTTON_Y)
	_same("and last weapon took A", Game.code_of("last_weapon", true) == JOY_BUTTON_A)
	await _press_named("alt_fire_pad")
	await _tap(JOY_BUTTON_LEFT_STICK)
	await _wait(0.2)
	_same("a trigger can be moved to a button", Game.key_name("alt_fire") == "L3")
	await _choose("Put the controls back as they were")
	await _wait(0.2)
	_same("and all put back", Game.code_of("jump", true) == JOY_BUTTON_A and Game.key_name("alt_fire") == "LT")
	await _tap(JOY_BUTTON_B)
	await _screen("title")
	await _choose("New game")
	await _screen("difficulty")
	await _choose("Field Adjuster")
	await _until(func() -> bool: return not main.busy and main.level != null, "the first chapter", 40.0)
	var l: Level = main.level
	var p: Player = l.player
	for e in l.enemies.duplicate():
		l.enemies.erase(e)
		e.queue_free()
	await _wait(1.0)
	l.do("blackout")
	await _wait(0.5)
	for e in l.enemies.duplicate():
		l.enemies.erase(e)
		e.queue_free()
	safe = p
	p.global_position = Vector3(46, 0.1, 3)
	p.arms.add("staple_driver", 60)
	p.arms.add("twin_bore_riveter", 20)
	await _wait(1.0)
	_same("prompts name controller buttons", Game.key_name("use") == "X" and Game.key_name("stamp") == "R3" and Game.key_name("fire") == "RT")
	var at := p.global_position
	_stick(JOY_AXIS_LEFT_Y, -1.0)
	await _wait(0.5)
	_stick(JOY_AXIS_LEFT_Y, 0.0)
	_same("the left stick walks (%.1f m)" % at.distance_to(p.global_position), at.distance_to(p.global_position) > 1.5)
	var yaw := p.yaw
	_stick(JOY_AXIS_RIGHT_X, 1.0)
	await _wait(0.4)
	_stick(JOY_AXIS_RIGHT_X, 0.0)
	_same("the right stick turns", absf(p.yaw - yaw) > 0.5)
	await _wait(0.4)
	_button(JOY_BUTTON_A, true)
	await _wait(0.15)
	_button(JOY_BUTTON_A, false)
	_same("A jumps", p.velocity.y > 1.0 or not p.is_on_floor())
	await _wait(1.2)
	var d := p.dashes
	await _tap(JOY_BUTTON_B)
	_same("B dashes", p.dashes < d)
	await _wait(1.0)
	var was: String = p.arms.now
	await _tap(JOY_BUTTON_RIGHT_SHOULDER)
	await _wait(0.6)
	_same("RB changes weapon (%s to %s)" % [was, p.arms.now], p.arms.now != was)
	await _tap(JOY_BUTTON_Y)
	await _wait(0.6)
	_same("Y goes back", p.arms.now == was)
	p.arms.select("staple_driver")
	await _wait(0.8)
	var n: int = p.arms.ammo.staples
	_stick(JOY_AXIS_TRIGGER_RIGHT, 1.0)
	await _wait(0.5)
	_stick(JOY_AXIS_TRIGGER_RIGHT, 0.0)
	_same("RT fires (%d staples)" % (n - p.arms.ammo.staples), p.arms.ammo.staples < n)
	await _wait(0.5)
	n = p.arms.ammo.staples
	_stick(JOY_AXIS_TRIGGER_LEFT, 1.0)
	await _wait(1.0)
	_stick(JOY_AXIS_TRIGGER_LEFT, 0.0)
	await _wait(0.4)
	_same("LT uses the second fire (%d staples)" % (n - p.arms.ammo.staples), p.arms.ammo.staples < n)
	await _wait(0.8)
	p.pitch = 0.0
	var e := l.foe("clerk", p.global_position.x + p.aim().x * 1.5, p.global_position.z + p.aim().z * 1.5, p.global_position.y, 0.0, {"free": true})
	if e:
		var hp: float = e.hp
		await _tap(JOY_BUTTON_RIGHT_STICK)
		await _wait(0.5)
		_same("R3 stamps", not is_instance_valid(e) or e.hp < hp)
	_button(JOY_BUTTON_BACK, true)
	await _wait(0.2)
	_same("VIEW shows the map", main.hud.show_map)
	_button(JOY_BUTTON_BACK, false)
	await _wait(0.2)
	_same("and puts it away", not main.hud.show_map)
	await _tap(JOY_BUTTON_START)
	await _screen("pause")
	await _choose("Resume")
	await _until(func() -> bool: return not get_tree().paused, "resuming")
	var u: Node3D = null
	for x: Node3D in l.usables:
		if x is Paper and x.can_use() and (u == null or x.global_position.distance_to(p.global_position) < u.global_position.distance_to(p.global_position)):
			u = x
	p.global_position = l.near_floor(u.global_position + Vector3(1.2, 0, 0)) + Vector3.UP * 0.05
	p.velocity = Vector3.ZERO
	await _wait(0.3)
	var way := (u.global_position - p.eye()).normalized()
	p.face(atan2(-way.x, -way.z), asin(way.y))
	await _wait(0.4)
	var before := [p.focus, p.frozen, p.global_position]
	await _tap(JOY_BUTTON_X)
	var tries := Time.get_ticks_msec()
	while not main.menu.showing() and Time.get_ticks_msec() - tries < 3000:
		await get_tree().process_frame
	if not main.menu.showing():
		var to: Vector3 = u.use_point() - p.eye()
		print("      paper '%s' at %s, usable %s; stood at %s, now %s, frozen %s, now %s; in focus %s, now %s; %.2f m away, aim %.2f, clear %s, in the way %s; time scale %.2f, paused %s, health %.0f" % [u.get("doc"), u.global_position, u.can_use(), before[2], p.global_position, before[1], p.frozen, before[0], p.focus, to.length(), to.normalized().dot(p.aim()), Combat.clear(p, p.eye(), p.eye() + to * 0.9), Combat.ray(p, p.eye(), u.use_point()).get("collider"), Engine.time_scale, get_tree().paused, p.health])
	await _until(func() -> bool: return main.menu.showing(), "a paper opening with X")
	await _tap(JOY_BUTTON_B)
	await _until(func() -> bool: return not main.menu.showing(), "putting it down with B")
	print("PAD %s" % ("ok" if bad == 0 else "%d wrong" % bad))
	get_tree().quit(bad)


func _button(b: int, down: bool) -> void:
	var e := InputEventJoypadButton.new()
	e.button_index = b as JoyButton
	e.pressed = down
	e.pressure = 1.0 if down else 0.0
	Input.parse_input_event(e)


func _stick(a: int, v: float) -> void:
	var e := InputEventJoypadMotion.new()
	e.axis = a as JoyAxis
	e.axis_value = v
	Input.parse_input_event(e)


func _tap(b: int) -> void:
	_button(b, true)
	await _wait(0.06)
	_button(b, false)
	await _wait(0.06)


## Down the page until the button is lit, then A.
func _choose(words: String) -> void:
	for i in 60:
		var f := get_viewport().gui_get_focus_owner()
		if f is Button and f.text.strip_edges() == words:
			await _tap(JOY_BUTTON_A)
			return
		await _tap(JOY_BUTTON_DPAD_UP if i < 24 and main.menu._screen == "controls" else JOY_BUTTON_DPAD_DOWN)
	_same("could reach '%s' on %s with the D-pad" % [words, main.menu._screen], false)


## Up to the top, down to the row, then across.
func _press_named(n: String) -> void:
	await _wait(0.1)
	var row := n.get_slice("_pad", 0)
	for i in 50:
		var f := get_viewport().gui_get_focus_owner()
		if f and f.name == n:
			await _tap(JOY_BUTTON_A)
			await _wait(0.1)
			return
		await _tap(JOY_BUTTON_DPAD_UP if i < 20 else (JOY_BUTTON_DPAD_RIGHT if f and f.name == row + "_key" else JOY_BUTTON_DPAD_DOWN))
	_same("could reach %s with the D-pad" % n, false)


func _screen(s: String) -> void:
	await _until(func() -> bool: return main.menu._screen == s and get_viewport().gui_get_focus_owner() != null, "%s with something lit" % s)


## In the game's own time, so a busy computer does not cut a held button short, and at least two frames, so none is missed.
func _wait(s: float) -> void:
	for i in ceili(s * Engine.physics_ticks_per_second):
		await get_tree().physics_frame
	await get_tree().process_frame
	await get_tree().process_frame


func _until(f: Callable, what: String, limit := 12.0) -> void:
	var t := Time.get_ticks_msec()
	while not f.call():
		await get_tree().process_frame
		if Time.get_ticks_msec() - t > limit * 1000.0:
			print("WRONG: waited for %s, on '%s'" % [what, main.menu._screen])
			get_tree().quit(1)
			await _wait(100.0)


func _same(what: String, ok: bool) -> void:
	print("%s  %s" % ["ok   " if ok else "WRONG", what])
	if not ok:
		bad += 1
