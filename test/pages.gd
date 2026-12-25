extends Node
## Every page of the menu with the keyboard alone, and again with the mouse alone; and at each screen size,
## is everything inside the picture and nothing on top of anything else?
## godot --headless --path . res://test/pages.tscn

var m: Menu
var bad := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.bot = true
	Game.settings = Game.DEFAULTS.duplicate(true)
	Game.save_file = "user://test_pages.json"
	Game.bind_all()
	Game.progress.unlocked = 5
	Game.resume = {"chapter": 2}
	m = Menu.new()
	add_child(m)
	m.set_anchors_preset(Control.PRESET_FULL_RECT)
	var t := {"kills": 57, "total": 59, "secrets": 2, "secrets_total": 3, "items": 6, "items_total": 9, "denied": 14, "time": 512.0, "stats": {"dealt": 9120.0, "taken": 640.0, "recovered": 410.0, "denied": 14}}
	var pages := {
		"title": m.title, "chapters": m.chapters, "difficulty": m.difficulty.bind(0), "settings": m.settings.bind(m.title),
		"controls": m.controls.bind(m.title), "pause": m.pause, "dead": m.dead, "tally": m.tally.bind(t, 2), "paper": m.read.bind("iris"),
	}
	for n: String in pages:
		await _keys(n, pages[n])
		await _mouse(n, pages[n])
	for size: Vector2i in [Vector2i(1280, 720), Vector2i(1920, 1080), Vector2i(3840, 2160), Vector2i(2560, 1080), Vector2i(1024, 768)]:
		get_window().size = size
		await _wait(0.1)
		for n: String in pages:
			pages[n].call()
			await _wait(2.3 if n == "tally" else 0.35)
			_fits(n, size)
	print("PAGES %s" % ("ok" if bad == 0 else "%d wrong" % bad))
	for f: String in ["user://test_pages.json", "user://test_pages.json.bak"]:
		if FileAccess.file_exists(f):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(f))
	get_tree().quit(bad)


func _same(what: String, ok: bool) -> void:
	bad += 0 if ok else 1
	print("%s  %s" % ["ok   " if ok else "WRONG", what])


func _wait(s: float) -> void:
	await get_tree().create_timer(s).timeout
	# On a slow frame the timer can run out before the new page has taken the old one's place.
	for i in 3:
		await get_tree().process_frame


func _live() -> Array:
	var out := []
	for c: Control in m.find_children("*", "Control", true, false):
		if c.focus_mode == Control.FOCUS_ALL and c.is_visible_in_tree() and not c.is_queued_for_deletion() and not (c is BaseButton and c.disabled):
			out.append(c)
	return out


func _key(code: Key) -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.keycode = code
		e.physical_keycode = code
		e.pressed = down
		Input.parse_input_event(e)
		await get_tree().process_frame
		await get_tree().process_frame


func _keys(n: String, page: Callable) -> void:
	page.call()
	await _wait(2.3 if n == "tally" else 0.3)
	var all := _live()
	var seen := {}
	var todo := [get_viewport().gui_get_focus_owner()]
	_same("%s: something is lit when it opens" % n, todo[0] != null)
	if todo[0] == null:
		return
	# Go everywhere the arrows go.
	while not todo.is_empty():
		var c: Control = todo.pop_back()
		if c == null or not is_instance_valid(c) or seen.has(c):
			continue
		seen[c] = true
		for k: Key in [KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT]:
			if c is Range and k in [KEY_LEFT, KEY_RIGHT]:
				continue
			c.grab_focus()
			await _key(k)
			var to := get_viewport().gui_get_focus_owner()
			if to and not seen.has(to):
				todo.append(to)
	# Left and right must stay in the row.
	var strays := 0
	for c: Control in all:
		for side: Side in [SIDE_LEFT, SIDE_RIGHT]:
			var to := c.find_valid_focus_neighbor(side)
			if to and to != c and absf(to.get_global_rect().get_center().y - c.get_global_rect().get_center().y) > 8.0:
				strays += 1
	_same("%s: left and right stay in their row" % n, strays == 0)
	var missed := all.filter(func(c: Control) -> bool: return not seen.has(c))
	_same("%s: the arrow keys reach all %d controls" % [n, all.size()], missed.is_empty())
	for c: Control in missed:
		print("         not reached: %s %s" % [c.get_class(), c.get("text")])
	var first: Control = all.filter(func(c: Control) -> bool: return c is BaseButton)[-1]
	var hit := [false]
	first.pressed.connect(func() -> void: hit[0] = true)
	first.grab_focus()
	await _key(KEY_ENTER)
	_same("%s: Enter presses" % n, hit[0])


func _mouse(n: String, page: Callable) -> void:
	page.call()
	await _wait(2.3 if n == "tally" else 0.3)
	var count := _live().size()
	var dead := []
	for i in count:
		page.call()
		await _wait(2.3 if n == "tally" else 0.12)
		var c: Control = _live()[i]
		var p := c.get_parent()
		while p and not p is ScrollContainer:
			p = p.get_parent()
		if p:
			(p as ScrollContainer).ensure_control_visible(c)
			await get_tree().process_frame
			await get_tree().process_frame
		var hit := [false]
		if c is BaseButton:
			c.pressed.connect(func() -> void: hit[0] = true)
		elif c is Range:
			c.value_changed.connect(func(_v: float) -> void: hit[0] = true)
		var at := c.get_global_rect().get_center()
		if c is Range:
			at.x = c.get_global_rect().position.x + c.size.x * (0.2 if (c as Range).ratio > 0.5 else 0.8)
		var what := "%s %s" % [c.get_class(), c.get("text")]
		for down in 3:
			var e: InputEvent
			if down == 0:
				e = InputEventMouseMotion.new()
			else:
				e = InputEventMouseButton.new()
				e.button_index = MOUSE_BUTTON_LEFT
				e.pressed = down == 1
			e.position = at
			e.global_position = at
			get_viewport().push_input(e, true)
			await get_tree().process_frame
		if not hit[0]:
			dead.append(what)
	_same("%s: the mouse works all %d controls" % [n, count], dead.is_empty())
	for w: String in dead:
		print("         no answer: %s" % w)


## Everything that is drawn: words, buttons, sliders.
func _fits(n: String, size: Vector2i) -> void:
	var view := get_viewport().get_visible_rect()
	var things := []
	for c: Control in m.find_children("*", "Control", true, false):
		if c.is_visible_in_tree() and not c.is_queued_for_deletion() and (c is Label or c is BaseButton or c is Range or c is RichTextLabel) and c.size.x > 1.0:
			things.append(c)
	var off := []
	var over := []
	for c: Control in things:
		var p := c.get_parent()
		while p and not p is ScrollContainer:
			p = p.get_parent()
		if not p and not view.grow(1.0).encloses(c.get_global_rect()):
			off.append("%s %s %s" % [c.get_class(), str(c.get("text")).left(30), c.get_global_rect()])
		for d: Control in things:
			if d.get_index() == c.get_index() and d.get_parent() == c.get_parent() or d.is_ancestor_of(c) or c.is_ancestor_of(d) or c.get_instance_id() > d.get_instance_id():
				continue
			var x := c.get_global_rect().intersection(d.get_global_rect())
			if x.size.x > 3.0 and x.size.y > 3.0:
				over.append("%s over %s by %s" % [str(c.get("text")).left(24), str(d.get("text")).left(24), x.size])
	var low := 0.0
	for c: Control in things:
		low = maxf(low, c.get_global_rect().end.y)
	_same("%s at %dx%d: %d things, all in the picture and clear of each other (lowest %.0f of %.0f)" % [n, size.x, size.y, things.size(), low, view.size.y], off.is_empty() and over.is_empty())
	for w: String in off.slice(0, 4):
		print("         outside: ", w)
	for w: String in over.slice(0, 4):
		print("         overlap: ", w)
