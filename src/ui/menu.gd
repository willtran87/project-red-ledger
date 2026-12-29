class_name Menu
extends Control
## Every screen that is not the game.

signal chose(what: String, value: Variant)

var _box: VBoxContainer
var _shade: ColorRect
var _back := Callable()
var _screen := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE


func clear() -> void:
	for c in get_children():
		c.queue_free()
	_back = Callable()
	_listen = []
	_hurry = -1
	_screen = ""


func showing() -> bool:
	return _screen != ""


func _input(e: InputEvent) -> void:
	if not _listen.is_empty():
		_hear(e)
		return
	if _hurry == 0 and (e.is_action_pressed("ui_accept") or e.is_action_pressed("ui_cancel") or (e is InputEventMouseButton and e.pressed)):
		_hurry = 1
		get_viewport().set_input_as_handled()
		return
	if _screen != "" and _back.is_valid() and (e.is_action_pressed("ui_cancel") or e.is_action_pressed("pause")):
		get_viewport().set_input_as_handled()
		Sfx.play("ui_back", -4.0, 1.0, 0.0, "UI")
		_back.call()


func _frame(name_: String, shade := 0.0, left := 130.0, wide := 560.0) -> VBoxContainer:
	clear()
	_screen = name_
	_shade = ColorRect.new()
	_shade.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	_shade.color = Color(0.01, 0.01, 0.014, shade)
	_shade.mouse_filter = MOUSE_FILTER_STOP if shade > 0.0 else MOUSE_FILTER_IGNORE
	add_child(_shade)
	var m := MarginContainer.new()
	m.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	m.add_theme_constant_override("margin_left", int(left))
	m.add_theme_constant_override("margin_top", 110)
	m.add_theme_constant_override("margin_bottom", 90)
	m.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(m)
	_box = VBoxContainer.new()
	_box.custom_minimum_size.x = wide
	_box.size_flags_horizontal = SIZE_SHRINK_BEGIN
	_box.alignment = BoxContainer.ALIGNMENT_CENTER
	_box.add_theme_constant_override("separation", 6)
	_box.mouse_filter = MOUSE_FILTER_IGNORE
	m.add_child(_box)
	return _box


func _gap(h: float) -> void:
	var c := Control.new()
	c.custom_minimum_size.y = h
	c.mouse_filter = MOUSE_FILTER_IGNORE
	_box.add_child(c)


func _button(words: String, fn: Callable, size_ := 32, note := "") -> Button:
	var b := Button.new()
	b.text = words
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.focus_mode = FOCUS_ALL
	b.add_theme_font_override("font", Type.face(600))
	b.add_theme_font_size_override("font_size", size_)
	for s: Array in [["font_color", Color("d5d2ca")], ["font_hover_color", Color.WHITE], ["font_focus_color", Color.WHITE], ["font_pressed_color", Type.RED], ["font_disabled_color", Color(1, 1, 1, 0.25)]]:
		b.add_theme_color_override(s[0], s[1])
	var plain := StyleBoxFlat.new()
	plain.bg_color = Color(0, 0, 0, 0)
	plain.content_margin_left = 22
	plain.content_margin_top = 8
	plain.content_margin_bottom = 8
	plain.content_margin_right = 22
	var lit := plain.duplicate()
	lit.bg_color = Color(1, 1, 1, 0.07)
	lit.border_color = Type.RED
	lit.border_width_left = 5
	for s: String in ["normal", "disabled"]:
		b.add_theme_stylebox_override(s, plain)
	for s: String in ["hover", "focus", "pressed"]:
		b.add_theme_stylebox_override(s, lit)
	b.mouse_entered.connect(func() -> void:
		if not b.disabled:
			b.grab_focus())
	b.focus_entered.connect(func() -> void: Sfx.play("ui_move", -8.0, 1.0, 0.0, "UI"))
	b.pressed.connect(func() -> void:
		Sfx.play("ui_ok", -4.0, 1.0, 0.0, "UI")
		fn.call())
	_box.add_child(b)
	if note != "":
		var l := Type.label(note, 19, 400, Type.GREY)
		l.position = Vector2(22, 0)
		var pad := MarginContainer.new()
		pad.mouse_filter = MOUSE_FILTER_IGNORE
		pad.add_theme_constant_override("margin_left", 22)
		pad.add_theme_constant_override("margin_bottom", 6)
		pad.add_child(l)
		_box.add_child(pad)
	return b


func _focus_first() -> void:
	await get_tree().process_frame
	_join_up()
	for c in _box.get_children():
		if c is Button and not c.disabled:
			c.grab_focus()
			return


func _heading(words: String, size_ := 54) -> void:
	_box.add_child(Type.label(words, size_, 800))
	_gap(14)


# ------------------------------------------------------------------ screens

func title() -> void:
	_frame("title", 0.0)
	var t := Type.label("RED LEDGER", 112, 900)
	t.add_theme_color_override("font_color", Type.PAPER)
	_box.add_child(t)
	var bar := ColorRect.new()
	bar.color = Type.RED
	bar.custom_minimum_size = Vector2(150, 7)
	bar.size_flags_horizontal = SIZE_SHRINK_BEGIN
	_box.add_child(bar)
	_gap(6)
	_box.add_child(Type.label("Every loss must be adjusted.", 26, 400, Color("cfccc4")))
	_gap(46)
	if not Game.resume.is_empty():
		var c: Dictionary = Game.CHAPTERS[int(Game.resume.chapter)]
		_button("Continue", func() -> void: chose.emit("continue", null), 34, "Chapter %s, %s" % [c.roman, c.title])
	_button("New game", func() -> void: difficulty(0), 34)
	if Game.progress.unlocked > 1:
		_button("Chapters", chapters, 34)
	_button("Settings", func() -> void: settings(title), 34)
	_button("Controls", func() -> void: controls(title), 34)
	if not Game.is_web():
		_button("Quit", func() -> void: chose.emit("quit", null), 34)
	_focus_first()


func chapters() -> void:
	_frame("chapters", 0.55)
	_back = title
	_heading("Chapters")
	for i in Game.CHAPTERS.size():
		var c: Dictionary = Game.CHAPTERS[i]
		var open: bool = i < Game.progress.unlocked
		var best: Dictionary = Game.progress.best.get(c.id, {})
		var note := ""
		if not best.is_empty():
			note = "Best: %s in %s" % [best.grade, clock(best.time)]
		var b := _button("%s   %s" % [c.roman, c.title] if open else "%s   Not yet opened" % c.roman, func() -> void: difficulty(i), 30, note)
		b.disabled = not open
	_gap(20)
	_button("Back", title, 26)
	_focus_first()


func difficulty(ch: int) -> void:
	_frame("difficulty", 0.55)
	_back = title
	_heading("How much authority do you want?")
	for i in Game.LEVELS.size():
		var l: Dictionary = Game.LEVELS[i]
		_button(l.name, func() -> void:
			Game.difficulty = i
			chose.emit("start", ch), 30, l.blurb)
	_gap(16)
	_button("Back", title, 26)
	await get_tree().process_frame
	_join_up()
	var k := 0
	for c in _box.get_children():
		if c is Button:
			if k == Game.difficulty:
				c.grab_focus()
			k += 1


func settings(back: Callable) -> void:
	_frame("settings", 0.72, 130, 820)
	_back = func() -> void:
		Game.save()
		back.call()
	_heading("Settings", 44)
	var rows := [
		["Look speed", "sensitivity", 0.2, 3.0, 0.05], ["Controller look speed", "pad_sensitivity", 0.3, 2.5, 0.05], ["Field of view", "fov", 80.0, 120.0, 1.0],
		["Volume", "master", 0.0, 1.0, 0.05], ["Music", "music", 0.0, 1.0, 0.05], ["Effects", "effects", 0.0, 1.0, 0.05], ["Voices", "voice", 0.0, 1.0, 0.05],
		["Brightness", "brightness", 0.6, 1.6, 0.05], ["Screen shake", "shake", 0.0, 1.0, 0.1], ["Damage flash", "flash", 0.0, 1.0, 0.1], ["Head movement", "bob", 0.0, 1.0, 0.1], ["Display size", "hud_scale", 0.8, 1.5, 0.05]]
	for r: Array in rows:
		_slider(r[0], r[1], r[2], r[3], r[4])
	_pick("Graphics", "quality", ["Low", "Medium", "High", "Ultra"])
	for r: Array in [["Full screen", "fullscreen"], ["Hold 60 frames", "hold_60"], ["Vertical sync", "vsync"], ["Captions", "captions"], ["Invert look", "invert_y"], ["Aim assist (controller)", "aim_assist"], ["Switch to new weapons", "autoswitch"], ["Crosshair", "crosshair"]]:
		if Game.is_web() and r[1] in ["hold_60", "vsync"]:
			continue
		_pick(r[0], r[1], ["Off", "On"])
	_gap(8)
	_button("Back", _back, 26)
	await get_tree().process_frame
	_join_up()
	var first := _box.find_child("sensitivity", true, false) as Control
	if first:
		first.grab_focus()


## Says where the arrows go: left and right along a row, up and down to the row above or below, and round at the ends.
## (Left to itself the engine picks whatever is nearest, which can be a wide slider two rows up.)
func _join_up() -> void:
	var rows := []
	for h: Control in _box.get_children():
		var line := []
		if h.focus_mode == FOCUS_ALL and not h.is_queued_for_deletion() and not (h is Button and h.disabled):
			line = [h]
		else:
			line = h.get_children().filter(func(c: Node) -> bool: return c is Control and c.focus_mode == FOCUS_ALL and not (c is Button and c.disabled))
		if not line.is_empty():
			rows.append(line)
	for i in rows.size():
		var up: Array = rows[(i - 1 + rows.size()) % rows.size()]
		var down: Array = rows[(i + 1) % rows.size()]
		for k in rows[i].size():
			var c: Control = rows[i][k]
			c.focus_neighbor_top = c.get_path_to(up[mini(k, up.size() - 1)])
			c.focus_neighbor_bottom = c.get_path_to(down[mini(k, down.size() - 1)])
			c.focus_neighbor_left = c.get_path_to(rows[i][maxi(k - 1, 0)])
			c.focus_neighbor_right = c.get_path_to(rows[i][mini(k + 1, rows[i].size() - 1)])


func _row(words: String) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.custom_minimum_size.y = 30
	h.add_theme_constant_override("separation", 20)
	var l := Type.label(words, 21, 500, Color("d5d2ca"))
	l.custom_minimum_size.x = 330
	h.add_child(l)
	_box.add_child(h)
	return h


func _slider(words: String, key: String, lo: float, hi: float, step: float) -> void:
	var h := _row(words)
	var s := HSlider.new()
	s.name = key
	s.min_value = lo
	s.max_value = hi
	s.step = step
	s.value = Game.settings[key]
	s.custom_minimum_size = Vector2(340, 26)
	s.size_flags_vertical = SIZE_SHRINK_CENTER
	var track := StyleBoxFlat.new()
	track.bg_color = Color(1, 1, 1, 0.16)
	track.content_margin_top = 3
	track.content_margin_bottom = 3
	var fill := track.duplicate()
	fill.bg_color = Type.RED
	var lit := fill.duplicate()
	lit.bg_color = Type.PAPER
	s.add_theme_stylebox_override("slider", track)
	s.add_theme_stylebox_override("grabber_area", fill)
	s.add_theme_stylebox_override("grabber_area_highlight", lit)
	var v := Type.label("", 20, 500, Type.GREY)
	var show_ := func(x: float) -> void: v.text = "%d" % x if hi > 10.0 else "%d%%" % int(round(x * 100.0))
	show_.call(s.value)
	s.value_changed.connect(func(x: float) -> void:
		Game.settings[key] = x
		show_.call(x)
		Game.apply_settings())
	h.add_child(s)
	h.add_child(v)


func _pick(words: String, key: String, names: Array) -> void:
	var h := _row(words)
	var g := ButtonGroup.new()
	for i in names.size():
		var b := Button.new()
		b.text = names[i]
		b.toggle_mode = true
		b.button_group = g
		b.add_theme_font_override("font", Type.face(600))
		b.add_theme_font_size_override("font_size", 19)
		b.add_theme_color_override("font_color", Type.GREY)
		b.add_theme_color_override("font_pressed_color", Type.PAPER)
		b.add_theme_color_override("font_hover_color", Color.WHITE)
		var off := StyleBoxFlat.new()
		off.bg_color = Color(1, 1, 1, 0.06)
		off.content_margin_left = 18
		off.content_margin_right = 18
		off.content_margin_top = 3
		off.content_margin_bottom = 3
		var on := off.duplicate()
		on.bg_color = Type.RED
		var foc := StyleBoxFlat.new()
		foc.draw_center = false
		foc.set_border_width_all(2)
		foc.border_color = Type.PAPER
		b.add_theme_stylebox_override("normal", off)
		b.add_theme_stylebox_override("hover", off)
		b.add_theme_stylebox_override("pressed", on)
		b.add_theme_stylebox_override("hover_pressed", on)
		b.add_theme_stylebox_override("focus", foc)
		b.button_pressed = int(Game.settings[key]) == i
		b.pressed.connect(func() -> void:
			Game.settings[key] = i if names.size() > 2 else i == 1
			if key == "quality":
				Game.settings.detail = 1.0
			Sfx.play("ui_ok", -6.0, 1.0, 0.0, "UI")
			Game.apply_settings(true))
		h.add_child(b)


func pause() -> void:
	_frame("pause", 0.62)
	_back = func() -> void: chose.emit("resume", null)
	_heading("Paused")
	var c: Dictionary = Game.CHAPTERS[Game.chapter]
	_box.add_child(Type.label("Chapter %s, %s" % [c.roman, c.title], 22, 500, Type.GREY))
	if Game.level and Game.level.objective != "":
		_box.add_child(Type.label(Game.level.objective, 22, 500, Type.PAPER))
	_gap(24)
	_button("Resume", func() -> void: chose.emit("resume", null))
	_button("Go back to last checkpoint", func() -> void: chose.emit("retry", null))
	_button("Settings", func() -> void: settings(pause))
	_button("Controls", func() -> void: controls(pause))
	_button("Leave to title", func() -> void: chose.emit("title", null), 32, "Progress is kept from the last checkpoint.")
	_focus_first()


var _listen := []  ## the action waiting for a new key, and whether it is for the controller

func controls(back := Callable()) -> void:
	if back.is_valid():
		_controls_back = back
	_frame("controls", 0.72, 130, 900)
	_listen = []
	_back = func() -> void:
		Game.save()
		_controls_back.call()
	_heading("Controls", 44)
	var top := _row("")
	for w: String in ["Keyboard and mouse", "Controller"]:
		var l := Type.label(w, 18, 500, Type.GREY)
		l.custom_minimum_size.x = 230
		top.add_child(l)
	for r: Array in [["Forward", "forward"], ["Back", "back"], ["Left", "left"], ["Right", "right"], ["Jump", "jump"], ["Dash", "dash"], ["Fire", "fire"], ["Second use", "alt_fire"], ["Stamp", "stamp"],
			["Use, answer, read", "use"], ["Next weapon", "next_weapon"], ["Previous weapon", "prev_weapon"], ["Last weapon", "last_weapon"], ["Map", "map"]]:
		var h := _row(r[0])
		for pad: bool in [false, true]:
			if pad and r[1] in ["forward", "back", "left", "right"]:
				var l := Type.label("LEFT STICK", 19, 600, Type.GREY)
				l.position.x = 14
				h.add_child(l)
				continue
			_bind_button(h, r[1], pad)
	_pick("Controller vibration", "rumble", ["Off", "On"])
	_gap(8)
	_box.add_child(Type.label("1 to 6 also pick a weapon. When you are hit, the loss is pending for a few seconds: hurt something to win it back.\nWhen an enemy buckles, stamp it for health.", 18, 400, Type.GREY))
	_gap(8)
	_button("Put the controls back as they were", func() -> void:
		Game.settings.keys = {}
		Game.settings.pads = {}
		Game.bind_all()
		controls(), 24)
	_button("Back", func() -> void: _back.call(), 24)
	await get_tree().process_frame
	_join_up()
	var all := _box.find_children("*", "Button", true, false)
	if not all.is_empty():
		all[0].grab_focus()


var _controls_back := Callable()

func _bind_button(h: HBoxContainer, action: String, pad: bool) -> void:
	var b := Button.new()
	b.name = "%s_%s" % [action, "pad" if pad else "key"]
	b.text = Game.code_name(Game.code_of(action, pad), pad)
	b.custom_minimum_size = Vector2(230, 0)
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.add_theme_font_override("font", Type.face(600))
	b.add_theme_font_size_override("font_size", 19)
	b.add_theme_color_override("font_color", Type.PAPER)
	var off := StyleBoxFlat.new()
	off.bg_color = Color(1, 1, 1, 0.06)
	off.content_margin_left = 14
	off.content_margin_top = 3
	off.content_margin_bottom = 3
	var foc := StyleBoxFlat.new()
	foc.draw_center = false
	foc.set_border_width_all(2)
	foc.border_color = Type.PAPER
	for s: String in ["normal", "hover", "pressed"]:
		b.add_theme_stylebox_override(s, off)
	b.add_theme_stylebox_override("focus", foc)
	b.pressed.connect(func() -> void:
		Sfx.play("ui_ok", -6.0, 1.0, 0.0, "UI")
		b.text = "Press a button..." if pad else "Press a key..."
		b.add_theme_color_override("font_color", Type.RED)
		b.add_theme_color_override("font_focus_color", Type.RED)
		await get_tree().process_frame
		_listen = [action, pad, Time.get_ticks_msec()])
	h.add_child(b)


## The next thing pressed becomes the new key. Escape, or a few seconds of nothing, leaves it alone.
func _hear(e: InputEvent) -> void:
	var code := 0
	var pad: bool = _listen[1]
	if e is InputEventKey and e.pressed and not e.echo:
		if e.physical_keycode == KEY_ESCAPE:
			code = Game.code_of(_listen[0], pad)
		elif not pad:
			code = e.physical_keycode
	elif e is InputEventMouseButton and e.pressed and not pad:
		code = -e.button_index
	elif e is InputEventJoypadButton and e.pressed and pad:
		code = Game.code_of(_listen[0], pad) if e.button_index == JOY_BUTTON_START else e.button_index
	elif e is InputEventJoypadMotion and pad and e.axis in [JOY_AXIS_TRIGGER_LEFT, JOY_AXIS_TRIGGER_RIGHT] and e.axis_value > 0.6:
		code = Game.AXIS + e.axis
	elif e is InputEventMouseMotion or e is InputEventJoypadMotion or not e.is_pressed():
		return
	else:
		get_viewport().set_input_as_handled()
		return
	get_viewport().set_input_as_handled()
	var was := "%s_%s" % [_listen[0], "pad" if pad else "key"]
	if code != Game.code_of(_listen[0], pad):
		Game.rebind(_listen[0], code, pad)
	Sfx.play("ui_stamp", -8.0, 1.0, 0.0, "UI")
	controls()
	await get_tree().process_frame
	await get_tree().process_frame
	var b := _box.find_child(was, true, false) as Button
	if b:
		b.grab_focus()


func dead() -> void:
	_frame("dead", 0.35, 130)
	_heading("Claim closed", 76)
	_box.add_child(Type.label("It can be reopened.", 26, 400, Color("cfccc4")))
	_gap(30)
	_button("Reopen from last checkpoint", func() -> void: chose.emit("retry", null))
	_button("Leave to title", func() -> void: chose.emit("title", null))
	_focus_first()


func load_failed(ch: int) -> void:
	_frame("load_failed", 0.72, 130)
	_back = func() -> void: chose.emit("title", null)
	var c: Dictionary = Game.CHAPTERS[clampi(ch, 0, Game.CHAPTERS.size() - 1)]
	_heading("Could not load chapter", 58)
	_box.add_child(Type.label("Chapter %s, %s could not be downloaded.\nCheck your connection and try again." % [c.roman, c.title], 24, 400, Color("cfccc4")))
	_gap(30)
	_button("Try again", func() -> void: chose.emit("retry", null))
	_button("Leave to title", func() -> void: chose.emit("title", null))
	_focus_first()


func loading(ch: int) -> ColorRect:
	clear()
	_screen = "loading"
	var s := ColorRect.new()
	s.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	s.color = Color("08080a")
	add_child(s)
	var c: Dictionary = Game.CHAPTERS[ch]
	var v := VBoxContainer.new()
	v.position = Vector2(130, size.y * 0.5 - 118)
	v.add_child(Type.label("CHAPTER %s" % c.roman, 24, 700, Type.RED))
	v.add_child(Type.label(c.title, 84, 800))
	s.add_child(v)
	var track := ColorRect.new()
	track.color = Color(1, 1, 1, 0.12)
	track.size = Vector2(420, 4)
	track.position = Vector2(130, size.y * 0.5 + 60)
	s.add_child(track)
	var bar := ColorRect.new()
	bar.color = Type.RED
	bar.size = Vector2(0, 4)
	track.add_child(bar)
	return bar


static var _papers_cache: Dictionary = {}


func read(doc: String) -> void:
	clear()
	_screen = "read"
	if _papers_cache.is_empty():
		_papers_cache = JSON.parse_string(FileAccess.get_file_as_string("res://src/story/papers.json"))
	_paper(_papers_cache[doc], "Put down", func() -> void: chose.emit("resume", null))


func _paper(d: Dictionary, words: String, fn: Callable) -> Form:
	var s := ColorRect.new()
	s.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	s.color = Color(0.01, 0.01, 0.014, 0.7)
	add_child(s)
	var f := Form.make(d)
	s.add_child(f)
	f.position = Vector2(size.x * 0.5 - f.size.x * 0.5, maxf(size.y * 0.5 - f.size.y * 0.5 - 20, 30))
	f.rotation = -0.012
	f.position.y += 60
	f.modulate.a = 0.0
	var tw := f.create_tween()
	tw.tween_property(f, "position:y", f.position.y - 60, 0.22).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(f, "modulate:a", 1.0, 0.14)
	_box = VBoxContainer.new()
	s.add_child(_box)
	_back = fn
	var b := _button(words, fn, 26)
	await get_tree().process_frame
	if not is_instance_valid(b):
		return null  # put down before it was all the way up
	_box.position = Vector2(size.x * 0.5 - _box.size.x * 0.5, size.y - 74)
	b.grab_focus()
	return f


## While the results are being typed out: 0 at the normal speed, 1 all at once. -1 when there is nothing to hurry.
var _hurry := -1


func _beat(secs: float) -> void:
	var t := 0.0
	while t < secs and _hurry != 1:
		await get_tree().process_frame
		t += get_process_delta_time()


func tally(t: Dictionary, ch: int) -> void:
	clear()
	_screen = "tally"
	_hurry = 0
	var c: Dictionary = Game.CHAPTERS[ch]
	var lost_: float = maxf(t.stats.taken, 1.0)
	var rows := [["Threats closed", "%d of %d" % [t.kills, t.total]], ["Denied in person", str(t.denied)], ["Undisclosed areas", "%d of %d" % [t.secrets, t.get("secrets_total", 0)]], ["Assets recovered", "%d of %d" % [t.items, t.items_total]],
		["Losses won back", "%d%%" % int(100.0 * t.stats.recovered / lost_)], ["Time", "%s   (expected %s)" % [clock(t.time), clock(c.par)]]]
	var full := {"form": "CLAIM SUMMARY", "title": c.title, "rows": rows.map(func(r: Array) -> Array: return [r[0], ""]), "body": "", "extra": 130}
	var g := grade(t, ch)
	var s := ColorRect.new()
	s.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	s.color = Color("0a0a0c")
	add_child(s)
	var f := Form.make(full)
	s.add_child(f)
	f.position = Vector2(size.x * 0.5 - f.size.x * 0.5, size.y * 0.5 - f.size.y * 0.5 - 30)
	f.stamp_k = 0.0
	f.grade = g
	for i in rows.size():
		await _beat(0.24)
		if not is_instance_valid(f):
			return
		f.data.rows[i][1] = rows[i][1]
		f.refresh()
		Sfx.play("ui_type", -2.0, 1.0, 0.05, "UI")
	await _beat(0.5)
	if not is_instance_valid(f):
		return
	_hurry = -1
	var tw := f.create_tween()
	tw.tween_property(f, "stamp_k", 1.0, 0.16)
	tw.tween_callback(func() -> void:
		Sfx.play("stamp_execute", 0.0, 1.0, 0.0, "UI")
		f.position.y += 6)
	_box = VBoxContainer.new()
	s.add_child(_box)
	var last := ch >= Game.CHAPTERS.size() - 1
	var b := _button("Continue", func() -> void: chose.emit("next", ch), 30)
	await get_tree().process_frame
	_box.position = Vector2(size.x * 0.5 - _box.size.x * 0.5, size.y - 84)
	b.grab_focus()
	if last:
		b.text = "Continue"


static func grade(t: Dictionary, ch: int) -> String:
	var k := 0.0
	k += 40.0 * t.kills / maxf(t.total, 1.0)
	k += 20.0 * clampf(float(Game.CHAPTERS[ch].par) / maxf(t.time, 1.0), 0.0, 1.0)
	k += 20.0 * clampf(t.stats.recovered / maxf(t.stats.taken, 1.0) * 1.8, 0.0, 1.0)
	k += 20.0 * (float(t.secrets) / t.get("secrets_total", 1) if t.get("secrets_total", 0) > 0 else 1.0)
	return "EXEMPLARY" if k >= 88 else ("SOUND" if k >= 72 else ("ADEQUATE" if k >= 52 else "UNDER REVIEW"))


static func clock(s: float) -> String:
	return "%d:%02d" % [int(s) / 60, int(s) % 60]


## Words on black, one card at a time.
func cards(list: Array, then: Callable) -> void:
	clear()
	_screen = "cards"
	var s := ColorRect.new()
	s.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	s.color = Color("060607")
	add_child(s)
	for w: Array in list:
		var l := Type.label(w[0], int(w[2]) if w.size() > 2 else 34, 500, w[3] if w.size() > 3 else Type.PAPER)
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		l.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
		l.modulate.a = 0.0
		s.add_child(l)
		var tw := create_tween()
		tw.tween_property(l, "modulate:a", 1.0, 0.7)
		tw.tween_interval(w[1])
		tw.tween_property(l, "modulate:a", 0.0, 0.7)
		var stop := [false]
		var skip := func() -> bool: return Input.is_action_just_pressed("ui_accept") or Input.is_action_just_pressed("fire") or Input.is_action_just_pressed("pause")
		while tw.is_running() and not stop[0]:
			await get_tree().process_frame
			if not is_instance_valid(l) or _screen != "cards":
				return
			stop[0] = skip.call()
		tw.kill()
		l.queue_free()
		await get_tree().process_frame
	then.call()
