class_name Lamp
extends Node3D
## A light fitting: the glowing part, the light it gives and how it behaves.

enum { STEADY, FLICKER, DYING, OFF, PULSE, ALARM }

var mode := STEADY:
	set(v):
		mode = v
		_sync_process()
var energy := 1.0
var light: Light3D
var shell: MeshInstance3D
var level := 1.0:  ## what the building is giving it, 0 to 1
	set(v):
		level = v
		_sync_process()
var _t := randf() * 50.0
var _now := 1.0
var _spin: Node3D
var _cap := 1.0  ## a broken one never gives more than this, but a room is never left black
var broken := false

## Panel lights are the dearest thing on screen, and from across a room a plain spotlight
## looks the same. Past `near` metres each panel hands over to its twin.
const TWIN := 1.0  ## measured, so the two put the same light in a room
static var near := 6.0
var twin: SpotLight3D
var _far := 0.0


static func _light(l: Light3D, col: Color, e: float, r: Builder.Room, shadow: bool) -> void:
	l.light_color = col
	l.light_energy = e
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	l.light_cull_mask = (0x7FFFF if compat else 0xFFFFFFFF) if r == null else (r.layer | ((0x7 if compat else 0xF) << 16))
	l.shadow_enabled = shadow
	l.distance_fade_enabled = true
	l.distance_fade_begin = 22.0 if compat else 34.0
	l.distance_fade_length = 6.0 if compat else 8.0
	l.distance_fade_shadow = 10.0 if compat else 15.0
	l.light_volumetric_fog_energy = 1.0
	l.shadow_bias = 0.04
	l.shadow_normal_bias = 1.2
	l.shadow_blur = 1.4


func _ready() -> void:
	_sync_process()


func _sync_process() -> void:
	set_process(mode != STEADY or twin != null or broken or absf(_now - level) >= 0.001)


## Shot out. to: how much of it is left, as long as the building has power.
func damage(to: float) -> void:
	if broken:
		return
	broken = true
	_cap = to
	set_energy(_now)
	_sync_process()


func set_energy(k: float) -> void:
	_now = k
	k *= _cap
	if light:
		light.light_energy = energy * k * (1.0 - _far)
		light.visible = k > 0.01 and _far < 0.99
	if twin:
		twin.light_energy = energy * TWIN * k * _far
		twin.visible = k > 0.01 and _far > 0.01
	if shell:
		shell.set_instance_shader_parameter("power", k * (0.35 if broken else 1.0))
	_sync_process()


func _process(dt: float) -> void:
	if not is_visible_in_tree():
		return
	_t += dt
	var moved := false
	if twin:
		var cam := get_viewport().get_camera_3d()
		if cam:
			var f := smoothstep(near, near + 3.0, cam.global_position.distance_to(global_position))
			moved = absf(f - _far) > 0.002 or (f != _far and (f == 0.0 or f == 1.0))
			if moved:
				_far = f
	var k := 1.0
	match mode:
		STEADY:
			if absf(_now - level) < 0.001 and not moved and not (broken and _cap > 0.0):
				_sync_process()
				return
		OFF:
			k = 0.0
		FLICKER:
			var n := sin(_t * 23.0) * sin(_t * 7.3) * sin(_t * 3.1)
			k = 0.12 if n > 0.32 else (0.75 if n > 0.2 else 1.0)
		DYING:
			var n := sin(_t * 31.0) * sin(_t * 1.7) + sin(_t * 0.9)
			k = 0.9 if n > 1.1 else 0.03
		PULSE:
			k = 0.55 + 0.45 * sin(_t * 2.2)
		ALARM:
			_spin.rotation.y += dt * 5.5
	if broken:
		var n := sin(_t * 29.0) * sin(_t * 5.1) * sin(_t * 1.3)
		k *= 0.45 if n > 0.35 else 1.0
	set_energy(k * level)


## Fluorescent panel set in a ceiling.
static func troffer(r: Builder.Room, at: Vector3, col := Color("fff0dc"), e := 1.6, long := true, turned := false, shadow := true) -> Lamp:
	var l := Lamp.new()
	l.position = at
	l.rotation.y = PI * 0.5 if turned else 0.0
	var size := Vector2(1.2, 0.6) if long else Vector2(0.6, 0.6)
	var g := Geo.new()
	g.box("paint_white", Transform3D(Basis(), Vector3(0, -0.012, 0)), Vector3(size.x + 0.04, 0.03, size.y + 0.04), 0.004, "", "+y")
	var frame_meshes := g.build(l, r.layer, false)
	for fm in frame_meshes:
		fm.set_meta("merge_static", true)
	var f := Geo.new()
	f.rect("lamp_white", Vector3(-size.x * 0.48, -0.029, -size.y * 0.46), Vector3(size.x * 0.96, 0, 0), Vector3(0, 0, size.y * 0.92))
	l.shell = f.build(l, r.layer, false)[0]
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	if compat:
		var s := SpotLight3D.new()
		s.spot_range = maxf(r.h * 3.2, 11.0)
		s.spot_angle = 82.0
		s.spot_angle_attenuation = 0.9
		s.light_size = 0.3
		s.rotation.x = -PI * 0.5
		s.position.y = -0.04
		_light(s, col, e * TWIN, r, shadow)
		l.energy = e * TWIN
		l.light = s
		l.twin = null
		l.add_child(s)
	else:
		var a := AreaLight3D.new()
		a.area_size = size * 0.94
		a.area_range = maxf(r.h * 3.2, 11.0)
		a.rotation.x = -PI * 0.5
		a.position.y = -0.04
		_light(a, col, e, r, shadow)
		l.energy = e
		l.light = a
		l.add_child(a)
		var s := SpotLight3D.new()
		s.spot_range = a.area_range
		s.spot_angle = 82.0
		s.spot_angle_attenuation = 0.9
		s.light_size = 0.3
		s.rotation.x = -PI * 0.5
		s.position.y = -0.04
		_light(s, col, 0.0, r, shadow)
		s.visible = false
		l.twin = s
		l.add_child(s)
	r.node.add_child(l)
	return l


## A bare bulb, sconce, screen or anything else round.
static func bulb(r: Builder.Room, at: Vector3, col: Color, e: float, rng: float, shadow := false, parent: Node3D = null) -> Lamp:
	var l := Lamp.new()
	l.position = at
	var o := OmniLight3D.new()
	o.omni_range = rng
	o.omni_attenuation = 1.3
	o.light_size = 0.06
	o.light_specular = 0.3  # a hard white dot on every varnished wall otherwise
	_light(o, col, e, r, shadow)
	l.energy = e
	l.light = o
	l.add_child(o)
	(parent if parent else r.node).add_child(l)
	return l


static func spot(r: Builder.Room, at: Vector3, aim: Vector3, col: Color, e: float, rng: float, angle: float, shadow := true, parent: Node3D = null) -> Lamp:
	var l := Lamp.new()
	var s := SpotLight3D.new()
	s.spot_range = rng
	s.spot_angle = angle
	s.spot_attenuation = 0.8
	s.light_size = 0.08
	_light(s, col, e, r, shadow)
	l.energy = e
	l.light = s
	l.add_child(s)
	l.position = at
	(parent if parent else r.node).add_child(l)
	var d := (aim - at).normalized()
	l.basis = Basis.looking_at(d, Vector3.UP if absf(d.y) < 0.99 else Vector3.FORWARD)
	return l


## Rotating red beacon.
static func beacon(r: Builder.Room, at: Vector3, col := Color("ff2418"), e := 7.0) -> Lamp:
	var l := Lamp.new()
	l.position = at
	l.mode = ALARM
	var g := Geo.new()
	g.tube("steel_dark", Vector3(0, -0.04, 0), Vector3(0, 0.05, 0), 0.09, 16)
	g.build(l, r.layer, false)
	var f := Geo.new()
	f.tube("glow_red", Vector3(0, -0.17, 0), Vector3(0, 0.13, 0), 0.055, 16, true, 0.065)
	l.shell = f.build(l, r.layer, false)[0]
	l._spin = Node3D.new()
	l._spin.position.y = -0.1
	l.add_child(l._spin)
	var s := SpotLight3D.new()
	s.spot_range = 14.0
	s.spot_angle = 38.0
	s.spot_attenuation = 0.6
	s.rotation.x = deg_to_rad(-12)
	_light(s, col, e, r, true)
	l.energy = e
	l.light = s
	l._spin.add_child(s)
	r.node.add_child(l)
	return l
