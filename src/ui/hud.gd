class_name Hud
extends Control
## What you need to know in a fight, and nothing else.

var level: Level
var p: Player
var _shown := 100.0
var _msgs: Array = []
var _toast := ""
var _toast_t := 0.0
var _goal_t := 0.0
var _hit := 0.0
var _hit_kill := false
var _arrows: Array = []
var _cap := []
var _cap_width := -1.0
var _cap_box := Vector2.ZERO
var _boss: Node3D
var _boss_name := ""
var _boss_shown := 1.0
var _fade: ColorRect
var _veil: ColorRect
var _name_t := 0.0
var _weapon := ""
var _low := 0.0
var _hurt := 0.0
var _tip := ""
var _tip_t := 0.0
var _seen_tips := {}
var show_map := false
var _dirty_key := ""
var _was_anim := false
var _perf_on := false
var _perf_t := 0.0


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_F3:
		_perf_on = not _perf_on
		_perf_t = 0.0
		_dirty_key = ""
		queue_redraw()


func _ready() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	_veil = ColorRect.new()
	_veil.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	_veil.mouse_filter = MOUSE_FILTER_IGNORE
	_veil.show_behind_parent = true
	var m := ShaderMaterial.new()
	m.shader = load("res://src/shaders/veil.gdshader")
	_veil.material = m
	add_child(_veil)
	Game.said.connect(caption)
	Game.toast.connect(func(t: String) -> void:
		if t == "":
			_goal_t = 6.0
		else:
			_toast = t
			_toast_t = 2.6)


func bind(l: Level) -> void:
	if _black:
		_black.queue_free()
		_black = null
	level = l
	p = l.player
	_cap.clear()
	_msgs.clear()
	_arrows.clear()
	_boss = null
	_toast_t = 0.0
	_tip_t = 0.0
	_dirty_key = ""
	_shown = p.health
	_goal_t = 7.0 if l.objective != "" else 0.0
	p.hurt_from.connect(func(d: Vector3, n: float) -> void:
		_arrows.append([d, 1.0])
		_hurt = minf(_hurt + n * 0.02, 0.8))
	p.picked.connect(func(t: String, c: Color) -> void:
		if not _msgs.is_empty() and _msgs[-1][0] == t and _msgs[-1][2] > 2.0:
			_msgs[-1][3] += 1
			_msgs[-1][2] = 3.0
		else:
			_msgs.append([t, c, 3.0, 1])
		if _msgs.size() > 4:
			_msgs.pop_front())
	p.arms.landed.connect(func(kill: bool, _w: bool) -> void:
		_hit = 1.0
		_hit_kill = kill)
	l.seen_boss.connect(func(who: Node3D, n: String) -> void:
		_boss = who
		_boss_name = n
		_boss_shown = 1.0)


var _black: ColorRect

func fade_out(secs: float) -> void:
	if _black == null:
		_black = ColorRect.new()
		_black.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
		_black.mouse_filter = MOUSE_FILTER_IGNORE
		add_child(_black)
	_black.color = Color(0.02, 0.02, 0.022, 0.0)
	create_tween().tween_property(_black, "color:a", 1.0, secs)


func caption(who: String, words: String, secs: float) -> void:
	if Game.settings.captions:
		_cap = [who, words, secs, secs]
		_cap_width = -1.0
		_dirty_key = ""
		queue_redraw()


func tip(id: String, words: String, secs := 6.0) -> void:
	if _seen_tips.has(id):
		return
	_seen_tips[id] = true
	_tip = words
	_tip_t = secs
	_dirty_key = ""
	queue_redraw()


var _warm_combat_text := false


func warm_overlay() -> void:
	set_process(false)
	_warm_combat_text = Game.is_web() and Game.chapter == 2
	queue_redraw()
	_veil.visible = true
	await RenderingServer.frame_post_draw
	_warm_combat_text = false
	queue_redraw()
	_veil.visible = false
	set_process(true)


func _process(dt: float) -> void:
	if p == null or not is_instance_valid(p):
		return
	_shown = lerpf(_shown, p.health, minf(1.0, dt * 14.0))
	_hit = maxf(_hit - dt * 5.5, 0.0)
	_toast_t -= dt
	_goal_t -= dt
	_tip_t -= dt
	_name_t -= dt
	_hurt = maxf(_hurt - dt * 1.6, 0.0)
	_low = move_toward(_low, 1.0 if p.health < 30.0 else 0.0, dt * 2.0)
	if _weapon != p.arms.now:
		_weapon = p.arms.now
		_name_t = 2.2
	for m: Array in _msgs:
		m[2] -= dt
	_msgs = _msgs.filter(func(m: Array) -> bool: return m[2] > 0.0)
	for a: Array in _arrows:
		a[1] -= dt * 1.1
	_arrows = _arrows.filter(func(a: Array) -> bool: return a[1] > 0.0)
	if not _cap.is_empty():
		_cap[3] -= dt
		if _cap[3] <= 0.0:
			_cap.clear()
	if _boss and is_instance_valid(_boss):
		_boss_shown = lerpf(_boss_shown, _boss.hp / _boss.top_hp, minf(1.0, dt * 7.0))
	# It covers every pixel of the screen, so it is only there when there is something to see.
	_veil.visible = _hurt > 0.002 or _low > 0.002 or p.bound > 0.0 or p.rapid > 0.0 or not p.alive
	if _veil.visible:
		var m: ShaderMaterial = _veil.material
		m.set_shader_parameter("hurt", _hurt * Game.settings.flash)
		m.set_shader_parameter("low", _low * (0.75 + 0.25 * sin(Game.clock * 6.0)) * Game.settings.flash)
		m.set_shader_parameter("bound", clampf(p.bound, 0.0, 1.0))
		m.set_shader_parameter("rapid", clampf(p.rapid, 0.0, 1.0))
		m.set_shader_parameter("dead", 0.0 if p.alive else 1.0)
	var has_open := false
	for e: Node3D in level.enemies + level.extra_targets:
		if is_instance_valid(e) and e.open():
			has_open = true
			break
	var anim: bool = (
		show_map or _hit > 0.0 or not _arrows.is_empty() or not _msgs.is_empty() or not _cap.is_empty()
		or _toast_t > 0.0 or _goal_t > 0.0 or _tip_t > 0.0 or _name_t > 0.0
		or p.health < 30.0 or p.pending > 0.5 or absf(_shown - p.health) > 0.05
		or p.bound > 0.0 or p.rapid > 0.0 or p.arms._heat > 0.005 or p.arms.charge > 0.0
		or p.arms.tape_cd > 0.0 or p.dashes < 2.0 or has_open
		or (_boss != null and is_instance_valid(_boss) and not _boss.dead())
	)
	if _perf_on:
		_perf_t -= dt
		if _perf_t <= 0.0:
			_perf_t = 0.25
			_dirty_key = ""
			queue_redraw()
	if anim:
		_was_anim = true
		_dirty_key = ""
		queue_redraw()
	else:
		var a := p.arms
		var ammo_n := int(a.ammo[Arsenal.DEFS[a.now].ammo]) if a.now != "" else 0
		var focus_id := p.focus.get_instance_id() if p.focus and is_instance_valid(p.focus) else 0
		var dkey := "%d|%d|%d|%d|%d|%s|%d|%d|%d|%s|%.2f|%d|%d" % [
			int(p.alive), int(p.frozen), int(ceilf(p.health)), int(ceilf(p.armour)),
			p.keys.size(), a.now, ammo_n, a.have.size(), focus_id, str(size),
			float(Game.settings.hud_scale), int(Game.settings.crosshair), int(Game.using_pad)
		]
		if dkey != _dirty_key or _was_anim:
			_dirty_key = dkey
			_was_anim = false
			queue_redraw()


func _write(words: String, at: Vector2, size_: int, weight := 500, col := Type.PAPER, align := 0, mono := false, track := 0) -> void:
	var f := Type.face(weight, mono, track)
	var w := f.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_).x if align != 0 else 0.0
	var x := at.x - (w if align == 2 else (w * 0.5 if align == 1 else 0.0))
	draw_string_outline(f, Vector2(x, at.y), words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_, 5, Color(0, 0, 0, 0.45 * col.a))
	draw_string(f, Vector2(x, at.y), words, HORIZONTAL_ALIGNMENT_LEFT, -1, size_, col)


func _draw() -> void:
	if _warm_combat_text:
		# Rasterize changing counters and the first hit/execute prompts before
		# the loading screen goes away. Use the actual scale and outline widths.
		var scale_: float = Game.settings.hud_scale
		var pos := Vector2(0, -200)
		for px in [54, 64]:
			_write("0123456789", pos, int(px * scale_), 700)
		_write("0123456789", pos, int(26 * scale_), 600)
		_write("PENDING", pos, int(14 * scale_), 700, Type.RED, 0, false, 1)
		_write("Progress filed", pos, 24, 600)
		_write("DENY " + Game.key_name("stamp"), pos, 20, 700)
	if p == null or not is_instance_valid(p) or not p.alive:
		_captions()
		return
	if p.frozen:
		_captions()
		return
	var k: float = Game.settings.hud_scale
	var w := size.x
	var h := size.y
	_health(Vector2(64, h - 70), k)
	_ammo(Vector2(w - 64, h - 70), k)
	_cross(Vector2(w, h) * 0.5)
	_marks()
	for i in _msgs.size():
		var m: Array = _msgs[_msgs.size() - 1 - i]
		var c: Color = m[1]
		c.a = clampf(m[2], 0.0, 1.0)
		_write(m[0] + (" x%d" % m[3] if m[3] > 1 else ""), Vector2(64, h - 190 - i * 28), 19, 500, c)
	if p.focus and is_instance_valid(p.focus):
		var c := Vector2(w * 0.5, h * 0.62)
		var key := Game.key_name("use")
		var kw := Type.face(700).get_string_size(key, 0, -1, 20).x + 20
		var tw := Type.face(500).get_string_size(p.focus.prompt, 0, -1, 22).x
		var x := c.x - (kw + 12 + tw) * 0.5
		draw_rect(Rect2(x, c.y - 22, kw, 30), Type.PAPER)
		draw_string(Type.face(700), Vector2(x + 10, c.y), key, 0, -1, 20, Type.INK)
		_write(p.focus.prompt, Vector2(x + kw + 12, c.y), 22)
	if _toast_t > 0.0:
		var a := clampf(_toast_t * 1.6, 0.0, 1.0)
		_write(_toast, Vector2(w * 0.5, h * 0.24), 24, 600, Color(Type.PAPER, a), 1)
	if _goal_t > 0.0 or show_map:
		if level.objective != "":
			var a := 1.0 if show_map else clampf(_goal_t, 0.0, 1.0)
			draw_rect(Rect2(64, 58, 5, 30), Color(Type.RED, a))
			_write(level.objective, Vector2(82, 81), 23, 600, Color(Type.PAPER, a))
	if _tip_t > 0.0:
		var a := clampf(_tip_t, 0.0, 1.0)
		var f := Type.face(500)
		var tw := f.get_string_size(_tip, 0, -1, 23).x
		draw_rect(Rect2(w * 0.5 - tw * 0.5 - 24, h * 0.74 - 32, tw + 48, 48), Color(0.03, 0.03, 0.035, 0.72 * a))
		draw_rect(Rect2(w * 0.5 - tw * 0.5 - 24, h * 0.74 - 32, 4, 48), Color(Type.RED, a))
		_write(_tip, Vector2(w * 0.5, h * 0.74), 23, 500, Color(Type.PAPER, a), 1)
	_bossbar(w)
	_captions()
	if show_map:
		_map()
	if _perf_on:
		_perf(w)


func _perf(w: float) -> void:
	var fps := Engine.get_frames_per_second()
	var ms := 1000.0 / maxf(fps, 1.0)
	var draws := int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
	var prims := int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
	var gpu := RenderingServer.get_video_adapter_name()
	if gpu.length() > 42:
		gpu = gpu.left(39) + "..."
	var line := "%.0f FPS | %.1f ms | %d draws | %d prims | %s" % [fps, ms, draws, prims, gpu]
	var f := Type.face(500, true)
	var tw := f.get_string_size(line, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
	draw_rect(Rect2(w - tw - 32, 14, tw + 20, 26), Color(0.02, 0.02, 0.03, 0.78))
	draw_string(f, Vector2(w - tw - 22, 32), line, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("8dff8d"))


func _health(at: Vector2, k: float) -> void:
	var wide := 330.0 * k
	var tall := 16.0 * k
	var hp := maxf(_shown, 0.0)
	var y := at.y
	draw_rect(Rect2(at.x - 3, y - 3, wide + 6, tall + 6), Color(0.02, 0.02, 0.025, 0.7))
	draw_rect(Rect2(at.x, y, wide, tall), Color(1, 1, 1, 0.08))
	var x1 := wide * minf(hp, 100.0) / 100.0
	var tone := Type.PAPER if p.health >= 30.0 else Type.PAPER.lerp(Type.RED, 0.5 + 0.5 * sin(Game.clock * 9.0))
	draw_rect(Rect2(at.x, y, x1, tall), tone)
	if hp > 100.0:
		draw_rect(Rect2(at.x, y, wide * (hp - 100.0) / 100.0, tall), Type.GOLD)
	if p.pending > 0.5:
		var pw := wide * p.pending / 100.0
		var t := clampf(p.window / Game.rules().window, 0.0, 1.0)
		var a := 0.95 if p.window > 1.0 or fmod(Game.clock, 0.2) < 0.1 else 0.4
		draw_rect(Rect2(at.x + x1, y, pw, tall), Color(Type.RED, a))
		# Hatching: it is yours, but only for now.
		var n := int(pw / 9.0)
		for i in n:
			var hx := at.x + x1 + i * 9.0
			draw_line(Vector2(hx, y + tall), Vector2(minf(hx + 7.0, at.x + x1 + pw), y), Color(0.25, 0.0, 0.02, 0.8), 2.0)
		draw_rect(Rect2(at.x + x1, y - 7, pw * t, 3), Type.RED)
		_write("PENDING", Vector2(at.x + x1 + pw + 10, y + tall - 1), int(14 * k), 700, Type.RED, 0, false, 1)
	_write(str(int(ceilf(p.health))), Vector2(at.x, y - 14 * k), int(54 * k), 700, tone if hp <= 100.0 else Type.GOLD)
	var nx := at.x + 116.0 * k
	if p.armour > 0.5:
		_write(str(int(ceilf(p.armour))), Vector2(nx, y - 16 * k), int(26 * k), 600, Color("8fe0c0"))
		var aw := 110.0 * k
		draw_rect(Rect2(nx + 52 * k, y - 26 * k, aw, 5), Color(1, 1, 1, 0.15))
		draw_rect(Rect2(nx + 52 * k, y - 26 * k, aw * p.armour / (200.0 if p.armour_kind == 2 else 100.0), 5), Color("8fe0c0"))
	for i in 2:
		var f := clampf(p.dashes - i, 0.0, 1.0)
		var r := Rect2(at.x + i * 40.0 * k, y + tall + 10, 34.0 * k, 4)
		draw_rect(r, Color(1, 1, 1, 0.18))
		draw_rect(Rect2(r.position, Vector2(r.size.x * f, r.size.y)), Type.PAPER if f >= 1.0 else Color(1, 1, 1, 0.5))
	var kx := at.x + wide - 14
	for key: String in p.keys:
		draw_rect(Rect2(kx, y - 44 * k, 14, 22), Door.TONES[key])
		draw_rect(Rect2(kx + 3, y - 40 * k, 8, 6), Color(0, 0, 0, 0.5))
		kx -= 22
	for e: Array in [[p.bound, "BOUND", Color("ff5050")], [p.rapid, "RAPID", Type.GOLD]]:
		if e[0] > 0.0:
			_write("%s %d" % [e[1], int(ceilf(e[0]))], Vector2(size.x * 0.5, size.y - 56), 22, 700, e[2], 1, false, 1)


func _ammo(at: Vector2, k: float) -> void:
	var a := p.arms
	if a.now == "":
		return
	var d: Dictionary = Arsenal.DEFS[a.now]
	var n: int = a.ammo[d.ammo]
	var low: bool = n < d.cost * 8 and a.now != "binding_engine" or n < d.cost
	_write(str(n), Vector2(at.x, at.y + 10 * k), int(64 * k), 700, Type.RED if low else Type.PAPER, 2)
	_write(Arsenal.AMMO_NAMES[d.ammo], Vector2(at.x, at.y + 34 * k), int(17 * k), 500, Type.GREY, 2)
	var x := at.x
	for i in range(5, -1, -1):
		var id: String = Arsenal.LIST[i]
		if not a.have.has(id):
			continue
		var on: bool = id == a.now
		var dry: bool = a.ammo[Arsenal.DEFS[id].ammo] < Arsenal.DEFS[id].cost
		draw_rect(Rect2(x - 30 * k, at.y - 82 * k, 30 * k, 30 * k), Type.PAPER if on else Color(0.03, 0.03, 0.035, 0.6))
		var c := Type.INK if on else (Color(Type.RED, 0.8) if dry else Type.PAPER)
		draw_string(Type.face(700), Vector2(x - 20 * k, at.y - 60 * k), str(i + 1), 0, -1, int(18 * k), c)
		x -= 35 * k
	if _name_t > 0.0:
		var al := clampf(_name_t, 0.0, 1.0)
		_write(d.name, Vector2(at.x, at.y - 118 * k), int(24 * k), 600, Color(Type.PAPER, al), 2)
		if d.alt != "":
			_write("%s: %s" % [Game.key_name("alt_fire").to_lower().capitalize(), d.alt.to_lower()], Vector2(at.x, at.y - 95 * k), int(16 * k), 500, Color(Type.GREY, al), 2)


func _cross(c: Vector2) -> void:
	if Game.settings.crosshair:
		var a := p.arms
		var col := Color(1, 1, 1, 0.9)
		var sh := Color(0, 0, 0, 0.5)
		match a.now:
			"twin_bore_riveter":
				for i in 4:
					var g := i * PI * 0.5 + PI * 0.25
					draw_arc(c, 24, g - 0.35, g + 0.35, 10, sh, 4.0, true)
					draw_arc(c, 24, g - 0.35, g + 0.35, 10, col, 2.0, true)
				if a.tape_cd > 0.0:
					draw_arc(c, 31, -PI * 0.5, -PI * 0.5 + TAU * (1.0 - a.tape_cd / 2.6), 24, Color(Type.GOLD, 0.8), 2.0, true)
			"catastrophe_launcher":
				draw_line(c + Vector2(-16, 0), c + Vector2(-6, 0), col, 2.0)
				draw_line(c + Vector2(6, 0), c + Vector2(16, 0), col, 2.0)
				draw_line(c + Vector2(0, 7), c + Vector2(0, 22), col, 2.0)
			"binding_engine":
				draw_arc(c, 28, 0, TAU, 40, Color(0.5, 0.95, 1.0, 0.8), 2.0, true)
			_:
				var g := 7.0 + a._heat * 5.0
				for v: Vector2 in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
					draw_line(c + v * g, c + v * (g + 7), sh, 4.0)
					draw_line(c + v * g, c + v * (g + 7), col, 2.0)
		draw_circle(c, 2.4, sh)
		draw_circle(c, 1.5, col)
		if a.charge > 0.0:
			draw_arc(c, 20, -PI * 0.5, -PI * 0.5 + TAU * a.charge, 32, Type.RED if a.charge < 1.0 else Type.PAPER, 3.0, true)
	if _hit > 0.0:
		var r := 11.0 + (1.0 - _hit) * (12.0 if _hit_kill else 5.0)
		var col := Color(Type.RED if _hit_kill else Type.PAPER, _hit)
		for v: Vector2 in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
			draw_line(c + v * r, c + v * (r + (10 if _hit_kill else 7)), col, 3.0 if _hit_kill else 2.0, true)
	for a: Array in _arrows:
		var d: Vector3 = Basis(Vector3.UP, -p.yaw) * -(a[0] as Vector3)
		if Vector2(d.x, d.z).length() > 0.1:
			var g := atan2(d.z, d.x)
			draw_arc(c, 170, g - 0.22, g + 0.22, 16, Color(Type.RED, a[1] * 0.9), 7.0, true)


## A tag on anything ready to be stamped.
func _marks() -> void:
	for e: Node3D in level.enemies + level.extra_targets:
		if not is_instance_valid(e) or not e.open():
			continue
		var at: Vector3 = e.centre() + Vector3.UP * (e.height * 0.62)
		var d: float = p.eye().distance_to(at)
		if d > 14.0 or p.cam.is_position_behind(at):
			continue
		var s := p.cam.unproject_position(at)
		var near = d < 5.2 + e.radius
		var key := Game.key_name("stamp")
		var f := Type.face(700)
		var words := "%s  DENY" % key if near else "DENY"
		var w := f.get_string_size(words, 0, -1, 20).x
		draw_rect(Rect2(s.x - w * 0.5 - 10, s.y - 34, w + 20, 30), Color(Type.RED, 1.0 if near else 0.45))
		draw_string(f, Vector2(s.x - w * 0.5, s.y - 12), words, 0, -1, 20, Type.PAPER)


func _bossbar(w: float) -> void:
	if _boss == null or not is_instance_valid(_boss) or _boss.dead():
		return
	var wide := 760.0
	var x := w * 0.5 - wide * 0.5
	_write(_boss_name, Vector2(w * 0.5, 62), 22, 600, Type.PAPER, 1)
	draw_rect(Rect2(x - 3, 74, wide + 6, 14), Color(0.02, 0.02, 0.025, 0.7))
	draw_rect(Rect2(x, 77, wide * clampf(_boss_shown, 0, 1), 8), Color(1, 0.6, 0.6))
	draw_rect(Rect2(x, 77, wide * clampf(_boss.hp / _boss.top_hp, 0, 1), 8), Type.RED)


func _captions() -> void:
	if _cap.is_empty():
		return
	var a := clampf(_cap[3] * 3.0, 0.0, 1.0) * clampf((_cap[2] - _cap[3]) * 6.0, 0.0, 1.0)
	var who: String = {"model": "THE MODEL", "iris": "IRIS", "director": "REGIONAL DIRECTOR", "caller": "CALLER"}.get(_cap[0], "")
	var tone: Color = {"model": Color("ff5a5f"), "iris": Type.GOLD, "director": Color("ff8a5a"), "caller": Type.GOLD}.get(_cap[0], Type.PAPER)
	var f := Type.face(500)
	var words: String = _cap[1]
	var wide := minf(size.x * 0.52, 940.0)
	if _cap_width != wide:
		_cap_width = wide
		_cap_box = f.get_multiline_string_size(words, HORIZONTAL_ALIGNMENT_CENTER, wide, 27)
	var box := _cap_box
	var y := size.y - 34.0 - box.y
	var bw := maxf(box.x, 200.0) + 56
	draw_rect(Rect2(size.x * 0.5 - bw * 0.5, y - 40, bw, box.y + 58), Color(0.02, 0.02, 0.025, 0.66 * a))
	_write(who, Vector2(size.x * 0.5, y - 10), 17, 700, Color(tone, a), 1, false, 2)
	draw_multiline_string(f, Vector2(size.x * 0.5 - wide * 0.5, y + 20), words, HORIZONTAL_ALIGNMENT_CENTER, wide, 27, -1, Color(Type.PAPER, a))


func _map() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.01, 0.01, 0.015, 0.72))
	var box := Rect2()
	var first := true
	for r in level.b.order:
		if level.visited.has(r.id):
			box = r.aabb if first else box.merge(r.aabb)
			first = false
	if first:
		return
	var s := minf((size.x - 400) / box.size.x, (size.y - 260) / box.size.y)
	s = minf(s, 22.0)
	var o := size * 0.5 - box.get_center() * s
	for r in level.b.order:
		if not level.visited.has(r.id):
			continue
		var pts := PackedVector2Array()
		for q in r.poly:
			pts.append(o + q * s)
		var lvl := absf(r.y - (level.player.room.y if level.player.room else 0.0)) < 1.5
		draw_colored_polygon(pts, Color(0.95, 0.94, 0.9, 0.14 if lvl else 0.05))
		for e: Dictionary in r.edges:
			if not e.open:
				draw_line(o + e.a * s, o + e.b * s, Color(0.95, 0.94, 0.9, 0.85 if lvl else 0.3), 2.0, true)
	for id: String in level.doors:
		var d: Door = level.doors[id]
		if not (level.visited.has(d.rooms[0]) or level.visited.has(d.rooms[1])):
			continue
		var c := o + Vector2(d.global_position.x, d.global_position.z) * s
		var u := Vector2(d.global_basis.x.x, d.global_basis.x.z) * d.width * 0.5 * s
		var tone := Color("d8d4c8")
		if d.key != "":
			tone = Door.TONES[d.key]
		elif d.locked:
			tone = Type.RED
		draw_line(c - u, c + u, Color(0.01, 0.01, 0.015), 7.0)
		draw_line(c - u, c + u, tone, 4.0)
	var c := o + Vector2(p.global_position.x, p.global_position.z) * s
	var f := Vector2(-sin(p.yaw), -cos(p.yaw))
	var n := Vector2(-f.y, f.x)
	draw_colored_polygon(PackedVector2Array([c + f * 13, c - f * 8 + n * 8, c - f * 4, c - f * 8 - n * 8]), Type.RED)
