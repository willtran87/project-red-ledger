extends Node
## The run, the settings and the save file. Everything that outlives a level.

signal said(who: String, text: String, seconds: float)
signal toast(text: String)

const CHAPTERS := [
	{"id": "ch1", "roman": "I", "title": "First Notice", "script": "res://src/levels/ch1.gd", "par": 540},
	{"id": "ch2", "roman": "II", "title": "Total Loss", "script": "res://src/levels/ch2.gd", "par": 660},
	{"id": "ch3", "roman": "III", "title": "Records Retention", "script": "res://src/levels/ch3.gd", "par": 720},
	{"id": "ch4", "roman": "IV", "title": "The Underwriting Floor", "script": "res://src/levels/ch4.gd", "par": 780},
	{"id": "ch5", "roman": "V", "title": "The Uninsurable", "script": "res://src/levels/ch5.gd", "par": 840},
]

## hurt: damage to you. pace: enemy speed and reaction. many: which enemies turn up (0 fewest). window: seconds to win a loss back.
const LEVELS := [
	{"name": "Orientation", "hurt": 0.45, "pace": 0.85, "many": 0, "attackers": 2, "window": 6.0, "supply": 1.6, "blurb": "For the story. You will be fine."},
	{"name": "Desk Adjuster", "hurt": 0.7, "pace": 0.92, "many": 1, "attackers": 3, "window": 5.0, "supply": 1.3, "blurb": "A fight, with room for mistakes."},
	{"name": "Field Adjuster", "hurt": 1.0, "pace": 1.0, "many": 2, "attackers": 4, "window": 4.0, "supply": 1.0, "blurb": "The way it is meant to be played."},
	{"name": "Catastrophe Team", "hurt": 1.3, "pace": 1.1, "many": 3, "attackers": 6, "window": 3.2, "supply": 0.9, "blurb": "More of them. They are not patient."},
	{"name": "Binding Authority", "hurt": 1.75, "pace": 1.22, "many": 3, "attackers": 9, "window": 2.4, "supply": 0.75, "blurb": "You asked for this in writing."},
]

const DEFAULTS := {
	"sensitivity": 1.0, "invert_y": false, "fov": 100.0, "master": 0.9, "music": 0.75, "effects": 1.0, "voice": 1.0,
	"captions": true, "shake": 1.0, "flash": 1.0, "bob": 1.0, "hud_scale": 1.0, "quality": 2, "fullscreen": true, "vsync": true,
	"brightness": 1.0, "pad_sensitivity": 1.0, "aim_assist": true, "crosshair": true, "autoswitch": true, "hold_60": true, "detail": 1.0,
	"rumble": true, "keys": {}, "pads": {},
}

const KEYS := {
	"forward": [KEY_W, KEY_UP], "back": [KEY_S, KEY_DOWN], "left": [KEY_A], "right": [KEY_D],
	"jump": [KEY_SPACE], "dash": [KEY_SHIFT], "use": [KEY_E], "stamp": [KEY_F],
	"weapon_1": [KEY_1], "weapon_2": [KEY_2], "weapon_3": [KEY_3], "weapon_4": [KEY_4], "weapon_5": [KEY_5], "weapon_6": [KEY_6],
	"last_weapon": [KEY_Q], "map": [KEY_TAB], "pause": [KEY_ESCAPE, KEY_P],
}
const MOUSE := {"fire": MOUSE_BUTTON_LEFT, "alt_fire": MOUSE_BUTTON_RIGHT, "next_weapon": MOUSE_BUTTON_WHEEL_DOWN, "prev_weapon": MOUSE_BUTTON_WHEEL_UP, "stamp": MOUSE_BUTTON_MIDDLE}
const PAD := {"jump": JOY_BUTTON_A, "dash": JOY_BUTTON_B, "use": JOY_BUTTON_X, "stamp": JOY_BUTTON_RIGHT_STICK, "next_weapon": JOY_BUTTON_RIGHT_SHOULDER,
	"prev_weapon": JOY_BUTTON_LEFT_SHOULDER, "last_weapon": JOY_BUTTON_Y, "pause": JOY_BUTTON_START, "map": JOY_BUTTON_BACK}
const PAD_AXIS := {"fire": JOY_AXIS_TRIGGER_RIGHT, "alt_fire": JOY_AXIS_TRIGGER_LEFT}

var save_file := "user://ledger.json"
var settings: Dictionary = DEFAULTS.duplicate(true)
var progress := {"unlocked": 1, "best": {}, "finished": false, "difficulty": 2}
var difficulty := 2
var chapter := 0
var carry := {}  ## what you walk into the next chapter with
var resume := {}  ## the last checkpoint
var level: Node3D
var player: Node3D
var clock := 0.0
var using_pad := false
var bot := false  ## a test is playing
var speed := 1.0  ## tests run faster than life


static func is_web() -> bool:
	return OS.has_feature("web")


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if is_web():
		settings.quality = 1
		settings.fullscreen = false
		settings.hold_60 = false
	_load()
	bind_all()
	apply_settings()
	if DisplayServer.get_name() != "headless":
		get_viewport().size_changed.connect(_scale_render)


func _process(dt: float) -> void:
	if is_web():
		Rig.WebPose.flush()
	_watch()
	if not get_tree().paused:
		clock += dt
		RenderingServer.global_shader_parameter_set("game_time", clock)


func _input(e: InputEvent) -> void:
	if e is InputEventJoypadButton or (e is InputEventJoypadMotion and absf(e.axis_value) > 0.4):
		using_pad = true
	elif e is InputEventKey or e is InputEventMouse:
		using_pad = false


func rules() -> Dictionary:
	return LEVELS[difficulty]


## Every action and what sets it off, with whatever you have changed on the Controls page.
func bind_all() -> void:
	for a: String in KEYS.keys() + MOUSE.keys() + PAD.keys() + PAD_AXIS.keys():
		if InputMap.has_action(a):
			InputMap.action_erase_events(a)
		else:
			InputMap.add_action(a, 0.3)
	for a: String in InputMap.get_actions():
		if a.begins_with("ui_"):
			continue
		if settings.keys.has(a):
			InputMap.action_add_event(a, _key_event(int(settings.keys[a])))
		else:
			for k: Key in KEYS.get(a, []):
				InputMap.action_add_event(a, _key_event(k))
			if MOUSE.has(a):
				InputMap.action_add_event(a, _key_event(-MOUSE[a]))
		if settings.pads.has(a):
			InputMap.action_add_event(a, _pad_event(int(settings.pads[a])))
		elif PAD.has(a):
			InputMap.action_add_event(a, _pad_event(PAD[a]))
		elif PAD_AXIS.has(a):
			InputMap.action_add_event(a, _pad_event(AXIS + PAD_AXIS[a]))
	# Godot's own menu actions know the D-pad but no button to press.
	for q: Array in [["ui_accept", JOY_BUTTON_A], ["ui_cancel", JOY_BUTTON_B]]:
		var e := _pad_event(q[1])
		if not InputMap.action_has_event(q[0], e):
			InputMap.action_add_event(q[0], e)
	for d: Array in [["forward", JOY_AXIS_LEFT_Y, -1.0], ["back", JOY_AXIS_LEFT_Y, 1.0], ["left", JOY_AXIS_LEFT_X, -1.0], ["right", JOY_AXIS_LEFT_X, 1.0]]:
		var e := InputEventJoypadMotion.new()
		e.axis = d[1]
		e.axis_value = d[2]
		InputMap.action_add_event(d[0], e)


const AXIS := 100  ## a trigger is saved as this plus its axis

## Keys are saved as their code, mouse buttons as minus their number.
func _key_event(code: int) -> InputEvent:
	if code < 0:
		var m := InputEventMouseButton.new()
		m.button_index = -code as MouseButton
		return m
	var k := InputEventKey.new()
	k.physical_keycode = code as Key
	return k


func _pad_event(code: int) -> InputEvent:
	if code >= AXIS:
		var m := InputEventJoypadMotion.new()
		m.axis = (code - AXIS) as JoyAxis
		m.axis_value = 1.0
		return m
	var b := InputEventJoypadButton.new()
	b.button_index = code as JoyButton
	return b


## What an action answers to now, as saved. 0 on the keyboard and -1 on a controller mean nothing.
func code_of(a: String, pad: bool) -> int:
	if pad:
		return int(settings.pads.get(a, PAD.get(a, AXIS + PAD_AXIS[a] if PAD_AXIS.has(a) else -1)))
	return int(settings.keys.get(a, KEYS[a][0] if KEYS.has(a) else -MOUSE.get(a, 0)))


## Give an action a new key or button. Whatever used it before takes the old one in exchange.
func rebind(a: String, code: int, pad: bool) -> void:
	var book: Dictionary = settings.pads if pad else settings.keys
	var old := code_of(a, pad)
	for other: String in InputMap.get_actions():
		if other == a or other.begins_with("ui_") or other == "pause":
			continue
		var uses := code_of(other, pad) == code
		if not pad and not settings.keys.has(other):
			uses = uses or code in KEYS.get(other, []) or (MOUSE.has(other) and code == -MOUSE[other])
		if uses:
			book[other] = old
	book[a] = code
	bind_all()


## The name of the key or button for an action, for the few places that show one.
func key_name(action: String) -> String:
	return code_name(code_of(action, using_pad), using_pad)


func code_name(code: int, pad: bool) -> String:
	if not pad:
		if code < 0:
			return {1: "LEFT CLICK", 2: "RIGHT CLICK", 3: "MIDDLE CLICK", 4: "WHEEL UP", 5: "WHEEL DOWN"}.get(-code, "MOUSE %d" % -code)
		return "NONE" if code == 0 else OS.get_keycode_string(DisplayServer.keyboard_get_keycode_from_physical(code as Key) if (DisplayServer.get_name() != "headless" and not is_web()) else code as Key).to_upper()
	var maker := Input.get_joy_name(0).to_lower()
	var sony := maker.contains("ps4") or maker.contains("ps5") or maker.contains("dual") or maker.contains("playstation")
	var names := {JOY_BUTTON_A: "A", JOY_BUTTON_B: "B", JOY_BUTTON_X: "X", JOY_BUTTON_Y: "Y", JOY_BUTTON_LEFT_SHOULDER: "LB", JOY_BUTTON_RIGHT_SHOULDER: "RB",
		JOY_BUTTON_LEFT_STICK: "L3", JOY_BUTTON_RIGHT_STICK: "R3", JOY_BUTTON_START: "MENU", JOY_BUTTON_BACK: "VIEW", JOY_BUTTON_DPAD_UP: "D-PAD UP", JOY_BUTTON_DPAD_DOWN: "D-PAD DOWN",
		JOY_BUTTON_DPAD_LEFT: "D-PAD LEFT", JOY_BUTTON_DPAD_RIGHT: "D-PAD RIGHT", AXIS + JOY_AXIS_TRIGGER_LEFT: "LT", AXIS + JOY_AXIS_TRIGGER_RIGHT: "RT"}
	if sony:
		names.merge({JOY_BUTTON_A: "CROSS", JOY_BUTTON_B: "CIRCLE", JOY_BUTTON_X: "SQUARE", JOY_BUTTON_Y: "TRIANGLE", JOY_BUTTON_LEFT_SHOULDER: "L1", JOY_BUTTON_RIGHT_SHOULDER: "R1",
			JOY_BUTTON_START: "OPTIONS", JOY_BUTTON_BACK: "SHARE", AXIS + JOY_AXIS_TRIGGER_LEFT: "L2", AXIS + JOY_AXIS_TRIGGER_RIGHT: "R2"}, true)
	return names.get(code, "NONE" if code < 0 else "BUTTON %d" % code)


## Shake the controller: light is the fast motor, heavy is the slow one.
func rumble(light: float, heavy: float, secs: float) -> void:
	if using_pad and settings.rumble:
		Input.start_joy_vibration(0, clampf(light, 0.0, 1.0), clampf(heavy, 0.0, 1.0), secs)


func apply_settings(from_user := false) -> void:
	var headless := DisplayServer.get_name() == "headless"
	var testing := OS.get_cmdline_user_args().size() > 0
	if not headless and not testing:
		var want := DisplayServer.WINDOW_MODE_FULLSCREEN if settings.fullscreen else DisplayServer.WINDOW_MODE_WINDOWED
		if not is_web() or from_user:
			if DisplayServer.window_get_mode() != want:
				DisplayServer.window_set_mode(want)
		if not is_web():
			DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if settings.vsync else DisplayServer.VSYNC_DISABLED)
	Sfx.volumes(settings)
	if not headless:
		_scale_render()
	if level and level.has_method("apply_quality"):
		level.apply_quality()


## Draw at a sensible number of pixels, then reconstruct up to the screen.
func _scale_render() -> void:
	var vp := get_viewport()
	var pool := WEB_PIXELS if is_web() else PIXELS
	var target: float = pool[settings.quality] * (settings.detail if settings.hold_60 else 1.0)
	var size := Vector2(DisplayServer.window_get_size())
	var k := clampf(sqrt(target / maxf(size.x * size.y, 1.0)), 0.34, 1.0)
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	if compat:
		if k >= 0.92:
			k = 1.0
		vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
		vp.scaling_3d_scale = k
	else:
		var metal := RenderingServer.get_current_rendering_driver_name() == "metal"
		vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_METALFX_TEMPORAL if metal else Viewport.SCALING_3D_MODE_FSR2
		vp.scaling_3d_scale = k
		vp.fsr_sharpness = 0.3
	# Every lamp near you needs a place in one big picture of shadows, and a bare bulb needs two. When the
	# large places run out, lamps are moved about and drawn again on every frame, though nothing has changed.
	# So: forty-eight places of 1024 instead of eight. At the top setting the large ones are larger still.
	var most: bool = settings.quality == 3
	if compat:
		vp.positional_shadow_atlas_size = [1024, 2048, 2048, 4096][settings.quality]
	else:
		vp.positional_shadow_atlas_size = 2048 if settings.quality == 0 else 8192
	vp.positional_shadow_atlas_quad_0 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_4 if most else Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_16
	vp.positional_shadow_atlas_quad_1 = Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_4 if most else Viewport.SHADOW_ATLAS_QUADRANT_SUBDIV_16
	var sfq: int = [1, 1, 1, 2][settings.quality] if compat else (1 if lean and settings.hold_60 else [1, 1, 2, 3][settings.quality])
	RenderingServer.positional_soft_shadow_filter_set_quality(sfq as RenderingServer.ShadowQuality)
	RenderingServer.directional_soft_shadow_filter_set_quality(sfq as RenderingServer.ShadowQuality)
	if not is_web():
		RenderingServer.viewport_set_measure_render_time(vp.get_viewport_rid(), true)


## How hard the graphics chip is working, leaning towards the busy moments.
var gpu_ms := 0.0
const PIXELS := [0.9e6, 1.3e6, 1.75e6, 3.4e6]
const WEB_PIXELS := [0.55e6, 0.92e6, 1.3e6, 2.0e6]
const WANT_MS := 14.5
const EMPTY_MS := 9.0  ## the same, for a still and empty room: play adds about a third

func _watch() -> void:
	if level == null or get_tree().paused:
		return
	var t := RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid())
	if t > 0.5 and t < 100.0:
		gpu_ms = t if gpu_ms == 0.0 else lerpf(gpu_ms, t, 0.03 if t > gpu_ms else 0.004)


## Fewer extras in the lighting. Decided while loading (Warm.survey), chapter by chapter.
var lean := false
## Milliseconds that a whole step of `detail` is worth in a heavy room. Measured while loading (Warm.survey).
## If this is small, something other than pixels is the hold-up, and a softer picture would buy nothing.
var pixel_ms := 0.0


## Changing resolution stalls for a fifth of a second, so it never happens while you are
## playing: only when the game is paused, loading or over, where nobody can see it.
func fit(want := WANT_MS) -> void:
	if not settings.hold_60 or gpu_ms == 0.0 or DisplayServer.get_name() == "headless":
		return
	var d := settings.detail as float
	if gpu_ms <= want:
		d = 1.0 if pixel_ms < 2.0 else minf(d + (want - gpu_ms) / pixel_ms, 1.0)
	elif pixel_ms >= 2.0:
		d = maxf(d + (want - gpu_ms) / pixel_ms, 0.5)
	else:
		d = minf(d, 0.75)    # fewer pixels hardly help, or something else was busy while we looked: go half way
	gpu_ms = 0.0
	if absf(d - settings.detail) > 0.06 or (d == 1.0 and settings.detail < 1.0):
		settings.detail = d
		_scale_render()


## For measuring: draws at this much detail now.
func try_detail(d: float, lean_: bool) -> void:
	settings.detail = d
	lean = lean_
	_scale_render()
	if level:
		level.apply_quality()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_SIZE_CHANGED and is_inside_tree() and DisplayServer.get_name() != "headless":
		_scale_render()


## Reads the save. If it is damaged, the one before it is used, and if that is too, you start fresh.
func _load() -> void:
	for path: String in [save_file, save_file + ".bak"]:
		if not FileAccess.file_exists(path):
			continue
		var j := JSON.new()
		if j.parse(FileAccess.get_file_as_string(path)) != OK or not j.data is Dictionary:
			push_warning("%s is damaged and was skipped" % path)
			continue
		_take(j.data)
		return


func _take(d: Dictionary) -> void:
	var kept: Variant = d.get("settings")
	if kept is Dictionary:
		for k: String in DEFAULTS:
			var v: Variant = kept.get(k)
			var same := typeof(v) == typeof(DEFAULTS[k]) or (v is float and DEFAULTS[k] is int)
			if same:
				settings[k] = v
		settings.quality = clampi(int(settings.quality), 0, 3)
	if is_web() and int(d.get("version", 1)) < 2:
		if int(settings.quality) == 2:
			settings.quality = 1
		settings.hold_60 = false
	var p: Variant = d.get("progress")
	if p is Dictionary:
		if p.get("best") is Dictionary:
			progress.best = p.best
		progress.finished = p.get("finished") == true
		if p.get("unlocked") is float:
			progress.unlocked = clampi(int(p.unlocked), 1, CHAPTERS.size())
		if p.get("difficulty") is float:
			progress.difficulty = clampi(int(p.difficulty), 0, LEVELS.size() - 1)
	difficulty = progress.difficulty
	resume = {}
	var r: Variant = d.get("resume")
	if r is Dictionary and r.get("chapter") is float and r.get("player") is Dictionary and r.has("flags"):
		if int(r.chapter) >= 0 and int(r.chapter) < CHAPTERS.size():
			resume = r


## Written beside the old one first, so a crash halfway never costs you the save.
func save() -> void:
	if bot:
		return
	progress.difficulty = difficulty
	var f := FileAccess.open(save_file + ".tmp", FileAccess.WRITE)
	if f == null:
		push_warning("Could not write the save file: %s" % error_string(FileAccess.get_open_error()))
		return
	f.store_string(JSON.stringify({"version": 2, "settings": settings, "progress": progress, "resume": resume}, "\t"))
	f.close()
	var real := ProjectSettings.globalize_path(save_file)
	if FileAccess.file_exists(save_file):
		DirAccess.rename_absolute(real, real + ".bak")
	DirAccess.rename_absolute(real + ".tmp", real)
