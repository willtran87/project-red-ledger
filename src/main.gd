extends Node
## Runs the show: title, loading, playing, dying, counting up, going on.

const _PackLoader := preload("res://src/core/pack_loader.gd")

var level: Level
var hud: Hud
var menu: Menu
var ui: CanvasLayer
var back: Node3D  ## what is behind the title
var busy := false
var _web_locked := false
var _web_gate: ColorRect


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	ui = CanvasLayer.new()
	add_child(ui)
	hud = Hud.new()
	hud.visible = false
	hud.process_mode = Node.PROCESS_MODE_PAUSABLE
	ui.add_child(hud)
	menu = Menu.new()
	ui.add_child(menu)
	menu.chose.connect(_chose)
	var args := OS.get_cmdline_user_args()
	for i in args.size():
		if args[i] == "chapter" and i + 1 < args.size():
			Game.resume = {}
			await get_tree().process_frame
			play(int(args[i + 1]))
			return
	if not args.has("quiet"):
		title()


func _exit_tree() -> void:
	# Cached model templates live outside the scene tree.
	Mats.forget()


func title() -> void:
	_hide_web_gate()
	_drop_level()
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	hud.visible = false
	Sfx.quiet()
	Sfx.muffle(false)
	Sfx.music("title")
	if back == null:
		back = load("res://src/ui/title_room.gd").new()
		add_child(back)
	menu.title()
	if Game.is_web() and DisplayServer.get_name() != "headless":
		Sfx.fetch_async(3.0)


func _drop_level() -> void:
	_hide_web_gate()
	if level:
		Game.level = null
		Game.player = null
		remove_child(level)
		level.free()
		level = null


func play(ch: int) -> void:
	if busy:
		return
	busy = true
	if back:
		back.queue_free()
		back = null
	_drop_level()
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	hud.visible = false
	Sfx.quiet()
	Sfx.muffle(false)
	Game.chapter = ch
	var bar := menu.loading(ch)
	Game.fit()
	await get_tree().process_frame
	await get_tree().process_frame
	var base := 0.0
	if Game.is_web() and ch >= 1:
		base = 0.18
		var pack_ok := await _PackLoader.ensure_chapter(self, ch, func(k: float) -> void:
			if is_instance_valid(bar):
				bar.size.x = 420.0 * base * k)
		if not pack_ok:
			_load_failed(ch)
			return
	var level_script := load(Game.CHAPTERS[ch].script) as GDScript
	if level_script == null:
		push_error("Main: failed to load chapter script %s" % Game.CHAPTERS[ch].script)
		_load_failed(ch)
		return
	level = level_script.new()
	level.process_mode = Node.PROCESS_MODE_PAUSABLE
	# Before raise_up finishes, room visibility and the shadow budget haven't
	# been applied yet. Skip drawing that temporary scene in the browser.
	if Game.is_web():
		level.visible = false
	add_child(level)
	level.finished.connect(_finished)
	level.lost.connect(_lost)
	await level.raise_up(func(k: float) -> void:
		if is_instance_valid(bar):
			bar.size.x = 420.0 * (base + (0.60 - base) * k)
		await get_tree().process_frame)
	hud.bind(level)
	Sfx.music(level.music_id)
	# Let the bounce light settle and the shaders compile before anyone sees it, and before anyone moves.
	level.player._process(0.016)
	level.process_mode = Node.PROCESS_MODE_DISABLED
	if Game.is_web():
		if DisplayServer.get_name() != "headless":
			await Sfx.prepare_web_combat(level)
			await Sfx.preload_chapter_voices(ch)
		level.visible = true
		await RenderingServer.frame_post_draw
	await Warm.survey(level, func(k: float) -> void:
		if is_instance_valid(bar):
			bar.size.x = 420.0 * (0.60 + 0.15 * k))
	await Warm.run(level, 6, func(k: float) -> void:
		if is_instance_valid(bar):
			bar.size.x = 420.0 * (0.75 + 0.25 * k))      # last, because it has to be done with the settings that will be used
	if DisplayServer.get_name() != "headless":
		# Compile the HUD and damage overlay underneath the opaque loading screen.
		hud.visible = true
		await hud.warm_overlay()
	var settle := 2 if RenderingServer.get_current_rendering_method() == "gl_compatibility" else 24
	for i in settle:
		await get_tree().process_frame
	Game.gpu_ms = 0.0
	level.process_mode = Node.PROCESS_MODE_PAUSABLE
	menu.clear()
	hud.visible = true
	busy = false
	if Game.resume.is_empty() or Game.resume.get("chapter") != ch:
		level.save_here()
	if Game.is_web() and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		_show_web_gate()


func _load_failed(ch: int) -> void:
	busy = false
	_hide_web_gate()
	get_tree().paused = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	hud.visible = false
	menu.load_failed(ch)
	Game.fit()


func read_document(doc: String) -> void:
	_hide_web_gate()
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	menu.read(doc)
	Game.fit()


const TIPS := {
	"staple_driver": "Staple Driver: hold %s for a staple that goes through everything in line",
	"twin_bore_riveter": "Twin-Bore Riveter: %s throws the tape. Hook something and it reels you in",
	"audit_repeater": "Audit Repeater: hold %s to plant your feet and double the rate",
	"catastrophe_launcher": "Catastrophe Launcher: %s sets a canister off in the air",
	"plasma_copier": "Plasma Copier: %s stuns everything in front of you",
	"binding_engine": "Binding Engine: hold on",
}


func new_weapon(id: String) -> void:
	var w: String = TIPS[id]
	hud.tip("w_" + id, w % Game.key_name("alt_fire").to_lower() if w.contains("%s") else w, 7.0)


func _process(_dt: float) -> void:
	if not Game.is_web():
		return
	if level != null and not busy and not menu.showing() and _web_gate == null and not get_tree().paused and not level.over and level.player.alive and not Game.bot:
		if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
			_web_locked = true
		elif _web_locked:
			_web_locked = false
			pause()
	else:
		_web_locked = false


func _show_web_gate() -> void:
	_hide_web_gate()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	get_tree().paused = true
	var g := ColorRect.new()
	g.name = "WebGate"
	g.process_mode = Node.PROCESS_MODE_ALWAYS
	g.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	g.color = Color(0.02, 0.02, 0.025, 0.55)
	var v := VBoxContainer.new()
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	v.add_theme_constant_override("separation", 10)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var btn := Button.new()
	btn.text = "CLICK TO PLAY"
	btn.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	btn.add_theme_font_override("font", Type.face(800))
	btn.add_theme_font_size_override("font_size", 44)
	btn.add_theme_color_override("font_color", Type.PAPER)
	btn.add_theme_color_override("font_hover_color", Color.WHITE)
	btn.add_theme_color_override("font_pressed_color", Type.RED)
	var st := StyleBoxFlat.new()
	st.bg_color = Color(0.06, 0.06, 0.07, 0.85)
	st.border_color = Type.RED
	st.border_width_left = 5
	st.content_margin_left = 36
	st.content_margin_right = 36
	st.content_margin_top = 14
	st.content_margin_bottom = 14
	var st_h := st.duplicate()
	st_h.bg_color = Color(0.14, 0.05, 0.06, 0.92)
	btn.add_theme_stylebox_override("normal", st)
	btn.add_theme_stylebox_override("focus", st_h)
	btn.add_theme_stylebox_override("hover", st_h)
	btn.add_theme_stylebox_override("pressed", st_h)
	btn.pressed.connect(func() -> void:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		_hide_web_gate()
		get_tree().paused = false)
	var sub := Type.label("Mouse locks to look  •  Press ESC to pause", 20, 400, Color("cfccc4"))
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sub.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_child(btn)
	v.add_child(sub)
	g.add_child(v)
	ui.add_child(g)
	_web_gate = g
	btn.grab_focus()


func _hide_web_gate() -> void:
	if is_instance_valid(_web_gate):
		_web_gate.queue_free()
	_web_gate = null
	_web_locked = false


func _unhandled_input(e: InputEvent) -> void:
	if level == null or busy or menu.showing():
		return
	if Game.is_web() and e is InputEventMouseButton and e.pressed and not get_tree().paused and _web_gate == null and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if e.is_action_pressed("pause"):
		pause()
	elif e.is_action_pressed("map"):
		hud.show_map = true
	elif e.is_action_released("map"):
		hud.show_map = false


func pause() -> void:
	if level == null or level.over or not level.player.alive:
		return
	_hide_web_gate()
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	Sfx.muffle(true)
	menu.pause()
	Game.fit()


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and level and not busy and not menu.showing() and not Game.bot and OS.get_cmdline_user_args().is_empty():
		pause()


func _lost() -> void:
	_hide_web_gate()
	hud.visible = true
	await get_tree().create_timer(1.3).timeout
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	menu.dead()
	Game.fit()


func _finished() -> void:
	var ch := Game.chapter
	level.tally.secrets_total = level.secrets
	var t: Dictionary = level.tally
	var c: Dictionary = Game.CHAPTERS[ch]
	Game.progress.unlocked = maxi(Game.progress.unlocked, mini(ch + 2, Game.CHAPTERS.size()))
	var g := Menu.grade(t, ch)
	var best: Dictionary = Game.progress.best.get(c.id, {})
	if best.is_empty() or t.time < best.time:
		Game.progress.best[c.id] = {"time": t.time, "grade": g, "kills": t.kills}
	Game.resume = {}
	Game.save()
	if ch == Game.CHAPTERS.size() - 1:
		Game.progress.finished = true
		Game.save()
	await get_tree().create_timer(1.2, true).timeout
	_hide_web_gate()
	hud.visible = false
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	Sfx.quiet()
	if ch == Game.CHAPTERS.size() - 1:
		_epilogue(t, ch)
		return
	Sfx.music("tally")
	menu.tally(t, ch)


func _epilogue(t: Dictionary, ch: int) -> void:
	Sfx.music("epilogue")
	menu.cards([["", 1.2], ["Claim 0000001 was paid at 4:26 in the morning.", 3.6], ["So was the next one.", 2.8], ["And the next.", 2.6], ["41,309,226 claims were reopened.\nNobody at the company could say who had authorized it.", 5.0], ["", 0.8]], func() -> void:
		Sfx.burst("phone_ring_loop", 2.4, -6.0)
		Sfx.say("c_601")
		menu.cards([["Monday, 9:14 AM", 2.4, 26, Type.GREY], ["\"Hello? Hi. It's a tree.\nIt's come down on next door's fence.\nIs this the right number?\"", 6.0, 36, Type.GOLD], ["You pick up a pen.", 3.6], ["RED LEDGER", 4.0, 96, Type.RED], ["Remade from the original Red Ledger.\n\nModels, textures, music and voices generated from code.\nHands and figures from the MakeHuman base mesh, CC0.\nType set in Inter and DejaVu Sans Mono.", 6.0, 24, Type.GREY]], func() -> void:
			Sfx.music("tally")
			menu.tally(t, ch)))


func _chose(what: String, value: Variant) -> void:
	match what:
		"start":
			Game.resume = {}
			Game.carry = {}
			_kit(int(value))
			Game.save()
			menu.clear()
			play(int(value))
		"continue":
			Game.difficulty = int(Game.resume.get("difficulty", Game.difficulty))
			play(int(Game.resume.chapter))
		"next":
			if int(value) >= Game.CHAPTERS.size() - 1:
				title()
			else:
				play(int(value) + 1)
		"retry":
			play(Game.chapter)
		"resume":
			_hide_web_gate()
			menu.clear()
			Sfx.muffle(false)
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
			get_tree().paused = false
		"title":
			title()
		"quit":
			Game.save()
			get_tree().quit()


## Starting partway through: what you would have been carrying.
func _kit(ch: int) -> void:
	if ch == 0:
		return
	var have := ["staple_driver", "twin_bore_riveter"]
	if ch >= 2:
		have += ["audit_repeater", "catastrophe_launcher"]
	if ch >= 3:
		have.append("plasma_copier")
	Game.carry = {"health": 100.0, "armour": 50.0, "armour_kind": 1, "arms": {"have": have, "ammo": {"staples": 120, "fasteners": 24, "canisters": 10 if ch >= 2 else 0, "toner": 90 if ch >= 3 else 0}, "now": have[-1]}}
