extends Node
## Walks the whole show by pressing its own buttons: title, difficulty, five chapters, dying,
## pausing, the epilogue, and back to the title.  godot --headless --path . res://test/flow.tscn

var main: Node
var bad := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.bot = true
	Game.resume = {}
	Game.settings.captions = true
	main = load("res://src/main.tscn").instantiate()
	add_child(main)
	await _until(func() -> bool: return main.menu._screen == "title", "the title")
	await _press("New game")
	await _press("Field Adjuster")
	for ch in 5:
		await _until(func() -> bool: return not main.busy and main.level != null and Game.chapter == ch, "chapter %d" % (ch + 1), 40.0)
		var p: Player = main.level.player
		print("chapter %d  health %.0f  carrying %s" % [ch + 1, p.health, p.arms.have.keys()])
		await _wait(0.5)
		if ch == 0:
			_same("chapter I begins with nothing but the stamp", p.arms.have.size() <= 1)
		else:
			_same("the riveter came along", p.arms.have.has("twin_bore_riveter"))
		if ch == 1:
			main.pause()
			await _until(func() -> bool: return main.menu._screen == "pause", "the pause menu")
			_same("pausing pauses", get_tree().paused)
			await _press("Settings")
			await _press("Back")
			await _press("Controls")
			await _press("Back")
			await _press("Resume")
			_same("resuming resumes", not get_tree().paused)
			p.health = 1.0
			p.armour = 0.0
			p.hurt(500.0, {"by": null, "dir": Vector3.UP, "kind": "bullet"})
			await _until(func() -> bool: return main.menu._screen == "dead", "the death screen")
			await _press("Reopen from last checkpoint")
			await _until(func() -> bool: return not main.busy and main.level.player.alive, "reopening")
			p = main.level.player
			_same("back with everything", p.arms.have.has("twin_bore_riveter") and p.health > 50.0)
		p.arms.add("twin_bore_riveter", 20)
		main.level.complete()
		if ch < 4:
			await _until(func() -> bool: return main.menu._screen == "tally" and _find("Continue") != null, "the tally")
			await _press("Continue")
	await _until(func() -> bool: return main.menu._screen == "cards", "the epilogue")
	var t := Time.get_ticks_msec()
	await _until(func() -> bool: return main.menu._screen == "tally" and _find("Continue") != null, "the last tally", 90.0)
	print("epilogue ran %.0f s" % ((Time.get_ticks_msec() - t) / 1000.0 * Engine.time_scale))
	await _press("Continue")
	await _until(func() -> bool: return main.menu._screen == "title", "the title again")
	_same("all chapters open", Game.progress.unlocked == 5)
	print("FLOW %s" % ("ok" if bad == 0 else "%d wrong" % bad))
	get_tree().quit(bad)


func _wait(s: float) -> void:
	await get_tree().create_timer(s, true, false, true).timeout


func _until(f: Callable, what: String, limit := 20.0) -> void:
	var t := Time.get_ticks_msec()
	while not f.call():
		await get_tree().process_frame
		if Time.get_ticks_msec() - t > limit * 1000.0:
			print("WRONG: waited %.0f s for %s, still on '%s'" % [limit, what, main.menu._screen])
			get_tree().quit(1)
			await _wait(100.0)


func _same(what: String, ok: bool) -> void:
	if not ok:
		bad += 1
		print("WRONG: ", what)


func _find(words: String) -> Button:
	for b: Button in main.menu.find_children("*", "Button", true, false):
		if b.text.strip_edges() == words and b.is_visible_in_tree() and not b.is_queued_for_deletion():
			return b
	return null


func _press(words: String) -> void:
	await _until(func() -> bool: return _find(words) != null, "a button called " + words)
	await _wait(0.15)
	_find(words).pressed.emit()
	await _wait(0.1)
