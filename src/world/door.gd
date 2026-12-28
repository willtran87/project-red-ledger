class_name Door
extends Node3D
## A pair of leaves in a doorway. Opens for anyone, unless it has a reason not to.
## opt: key ("red", "cyan", "yellow"), locked, look ("office", "service", "exec", "machine", "shutter"), stay (never closes), say (what it tells you when it will not open)

var id := ""
var opt := {}
var width := 1.6
var height := 2.4
var rooms := []
var locked := false
var sealed := false
var key := ""
var opened_once := false
var _k := 0.0  ## 0 shut, 1 open
var _want := 0.0
var _leaf: Array[AnimatableBody3D] = []
var _lamp: MeshInstance3D
var _lights: OmniLight3D
var _nag := 0.0
var _shutter := false
var _tone := -1
var opaque := false
var _was_blocking := false

const TONES := {"red": Color("ff2a34"), "cyan": Color("38d6f5"), "yellow": Color("ffc53a")}
const NAMES := {"red": "red", "cyan": "blue", "yellow": "yellow"}


func setup(d: Dictionary, o: Dictionary, b: Builder) -> void:
	opt = o
	rooms = [d.a, d.b]
	width = d.w
	height = d.h
	key = o.get("key", "")
	locked = o.get("locked", false)
	position = d.centre
	basis = d.basis
	var look: String = o.get("look", {"service": "service", "plant": "service", "exec": "exec", "machine": "machine", "archive": "service", "yard": "service"}.get(b.rooms[d.a].style, "office"))
	_shutter = look == "shutter"
	opaque = look != "office"
	_was_blocking = blocks_sight()
	var door_layers: int = (b.rooms[d.a].layer if b.rooms.has(d.a) else 0xFFFF) | (b.rooms[d.b].layer if b.rooms.has(d.b) else 0xFFFF)
	var n := 1 if _shutter else 2
	for i in n:
		var l := AnimatableBody3D.new()
		l.collision_layer = Combat.WORLD
		l.collision_mask = 0
		l.sync_to_physics = false
		l.set_meta("kind", {"exec": "wood"}.get(look, "metal"))
		var w := width / n
		var g := Geo.new()
		_panel(g, look, w, height, i)
		var panels := g.build(l, door_layers | (1 << 16), true)
		for mi in panels:
			mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		MeshMerge.batch_archive_shadows(panels)
		var cs := CollisionShape3D.new()
		var sh := BoxShape3D.new()
		sh.size = Vector3(w, height, 0.12)
		cs.shape = sh
		cs.position.y = height * 0.5
		l.add_child(cs)
		add_child(l)
		_leaf.append(l)
	if key != "" or locked or o.has("arena"):
		_status()
	if key != "":
		var c: Color = TONES[key]
		var l := OmniLight3D.new()
		l.light_color = c
		l.light_energy = 1.6
		l.omni_range = 5.0
		l.light_cull_mask = door_layers | ((0x7 if RenderingServer.get_current_rendering_method() == "gl_compatibility" else 0xF) << 16)
		l.distance_fade_enabled = true
		l.distance_fade_begin = 18.0
		l.distance_fade_length = 4.0
		l.position = Vector3(0, height * 0.75, 0.6)
		add_child(l)
		var l2 := l.duplicate()
		l2.position.z = -0.6
		add_child(l2)
	_place()


func _panel(g: Geo, look: String, w: float, h: float, i: int) -> void:
	var s := -1.0 if i == 0 else 1.0
	var at := func(x: float, y: float, z: float) -> Transform3D: return Transform3D(Basis(), Vector3(x, y, z))
	match look:
		"office":
			var r := 0.1
			g.box("paint_grey", at.call(0, h * 0.24, 0), Vector3(w - 0.008, h * 0.48 - 0.004, 0.05), 0.004)
			for x: float in [-1.0, 1.0]:
				g.box("paint_grey", at.call(x * (w * 0.5 - r * 0.5 - 0.004), h * 0.72, 0), Vector3(r, h * 0.48, 0.05), 0.004)
			g.box("paint_grey", at.call(0, h - 0.07, 0), Vector3(w - 0.008, 0.14, 0.05), 0.004)
			g.rect("glass", Vector3(-w * 0.5 + r, h * 0.48, 0), Vector3(w - r * 2.0, 0, 0), Vector3(0, h * 0.48, 0))
			for z: float in [-1.0, 1.0]:
				g.box("steel", at.call(0, 0.14, z * 0.028), Vector3(w - 0.04, 0.24, 0.006), 0.002)
				g.box("paint_red", at.call(0, 1.02, z * 0.028), Vector3(w - 0.01, 0.07, 0.008), 0.002)
				g.tube("chrome", Vector3(-s * (w * 0.5 - 0.13), 0.75, z * 0.065), Vector3(0, 0.62, 0), 0.014, 10)
				for y: float in [0.8, 1.32]:
					g.tube("chrome", Vector3(-s * (w * 0.5 - 0.13), y, z * 0.02), Vector3(0, 0, z * 0.045), 0.01, 8)
		"service":
			g.box("paint_dark", at.call(0, h * 0.5, 0), Vector3(w - 0.008, h - 0.006, 0.07), 0.006)
			for z: float in [-1.0, 1.0]:
				for k in 3:
					g.box("paint_grey", at.call(0, h * (0.2 + 0.3 * k), z * 0.036), Vector3(w - 0.12, h * 0.25, 0.02), 0.01)
				g.box("hazard", at.call(-s * (w * 0.5 - 0.07), h * 0.5, z * 0.047), Vector3(0.12, h - 0.02, 0.012), 0.003)
				for k in 4:
					g.tube("steel_dark", Vector3(s * (w * 0.5 - 0.08), h * (0.15 + 0.23 * k), z * 0.036), Vector3(0, 0, z * 0.02), 0.016, 6)
		"exec":
			g.box("walnut", at.call(0, h * 0.5, 0), Vector3(w - 0.006, h - 0.004, 0.06), 0.006)
			for z: float in [-1.0, 1.0]:
				for y: Array in [[h * 0.26, h * 0.36], [h * 0.72, h * 0.42]]:
					g.box("brass", at.call(0, y[0], z * 0.03), Vector3(w - 0.2, y[1] + 0.02, 0.008), 0.002)
					g.box("walnut", at.call(0, y[0], z * 0.033), Vector3(w - 0.22, y[1], 0.012), 0.005)
				g.tube("brass", Vector3(-s * (w * 0.5 - 0.09), 0.7, z * 0.075), Vector3(0, 0.8, 0), 0.018, 12)
				g.box("brass", at.call(0, 0.09, z * 0.03), Vector3(w - 0.02, 0.17, 0.008), 0.002)
		"machine":
			g.box("brass_dark", at.call(0, h * 0.5, 0), Vector3(w - 0.006, h - 0.004, 0.12), 0.01)
			for z: float in [-1.0, 1.0]:
				for k in 5:
					g.box("brass", at.call(0, h * (0.1 + 0.2 * k), z * 0.06), Vector3(w - 0.08, h * 0.15, 0.03), 0.012)
				g.box("glow_red", at.call(-s * (w * 0.5 - 0.02), h * 0.5, z * 0.064), Vector3(0.02, h * 0.9, 0.012), 0.0)
		"shutter":
			var y := 0.0
			while y < h - 0.02:
				g.box("paint_grey" if int(y / 0.12) % 6 else "hazard", at.call(0, y + 0.058, 0), Vector3(w - 0.02, 0.112, 0.05), 0.012)
				y += 0.12


func _status() -> void:
	## A lamp over the lintel, both sides.
	var g := Geo.new()
	for z: float in [-1.0, 1.0]:
		g.box("glow_white", Transform3D(Basis(), Vector3(0, height + 0.045, z * 0.2)), Vector3(minf(width * 0.5, 0.7), 0.05, 0.03), 0.0)
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	_lamp = g.build(self, (1 << 19) if compat else 0xFFFF, false)[0]
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.disable_receive_shadows = true
	_lamp.material_override = m
	_tint()


func _tint() -> void:
	if _lamp == null:
		return
	var c := Color("4dff83")
	if sealed or locked:
		c = Color("ff2a34")
	elif key != "":
		c = TONES[key]
	var m: StandardMaterial3D = _lamp.material_override
	m.albedo_color = c * 4.5


## Attach decorations to the sliding panel, in its own local coordinates.
func leaf(index: int) -> Node3D:
	return _leaf[index]


func rids() -> Array[RID]:
	var out: Array[RID] = []
	for l in _leaf:
		out.append(l.get_rid())
	return out


func unlock(instant := false) -> void:
	locked = false
	key = ""
	_tint()
	if not instant:
		Sfx.at("door_unlock", global_position + Vector3.UP * 1.5)


func lock_() -> void:
	locked = true
	_tint()


## Shut for the length of a fight.
func blocks_sight() -> bool:
	return opaque and _k <= 0.001 and _want <= 0.0


func _sync_portal() -> void:
	var b_now := blocks_sight()
	if b_now != _was_blocking:
		_was_blocking = b_now
		if Game.level:
			Game.level.portal_changed()


func seal() -> void:
	sealed = true
	_want = 0.0
	_sync_portal()
	if _lamp == null:
		_status()
	_tint()
	Sfx.at("door_locked", global_position + Vector3.UP * 1.5, 2.0)


func release(instant := false) -> void:
	sealed = false
	_tint()
	if not instant:
		Sfx.at("door_unlock", global_position + Vector3.UP * 1.5)


func hold_open(on := true) -> void:
	opt["stay"] = on
	_want = 1.0 if on else 0.0
	_sync_portal()


func _physics_process(dt: float) -> void:
	_nag -= dt
	var lv: Level = Game.level
	if lv == null or lv.player == null:
		return
	var near := false
	var c := global_position + Vector3.UP
	var p := lv.player
	var reach := 2.6 + width * 0.3
	var reach2 := reach * reach
	var close := false
	if visible or _k != _want:
		close = p.alive and p.global_position.distance_squared_to(global_position) < reach2
		if close and not sealed:
			if key != "":
				if p.keys.has(key):
					Sfx.play("door_unlock")
					Game.toast.emit("%s access accepted" % String(NAMES[key]).capitalize())
					unlock(true)
					lv.do("door_" + id)
				elif _nag <= 0.0:
					_nag = 4.0
					Sfx.at("door_locked", c)
					Game.toast.emit("Needs %s access" % NAMES[key])
			elif locked and _nag <= 0.0 and p.global_position.distance_squared_to(global_position) < 3.24:
				_nag = 5.0
				Sfx.at("door_locked", c)
				Game.toast.emit(opt.get("say", "Locked"))
	if not locked and not sealed and key == "":
		near = close
		if not near:
			for e in lv.enemies:
				if e.awake() and e.state != Enemy.ARRIVE and e.global_position.distance_squared_to(global_position) < reach2:
					near = true
					break
	var want := 1.0 if near or (opt.get("stay", false) and not sealed) else 0.0
	if want != _want and (want > 0.0 or not _blocked()):
		_want = want
		_sync_portal()
		if want > 0.0:
			opened_once = opened_once or close
		Sfx.at("shutter" if _shutter else ("door_open" if want > 0.0 else "door_close"), c, -4.0)
	if _k != _want:
		_k = move_toward(_k, _want, dt * (1.6 if _shutter else 4.2))
		_place()
		_sync_portal()


func _blocked() -> bool:
	for e: Node3D in Game.level.targets():
		var l := to_local(e.global_position)
		if absf(l.x) < width * 0.5 + 0.4 and absf(l.z) < 0.55 + e.girth():
			return true
	return false


func _place() -> void:
	var k := ease(_k, -1.8)
	if _shutter:
		_leaf[0].position = Vector3(0, k * (height - 0.12), 0)
		return
	var q := width * 0.25
	_leaf[0].position = Vector3(-q - k * (width * 0.5 - 0.04), 0, 0)
	_leaf[1].position = Vector3(q + k * (width * 0.5 - 0.04), 0, 0)


func is_shut() -> bool:
	return _k < 0.05
