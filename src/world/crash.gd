class_name Crash
extends Node3D
## Something on its way down from the ceiling: a chandelier, or a car.

const HARM := 60.0
const REACH := 1.7
const CAR := 240.0
const CREAK := 0.45  ## seconds a car hangs by one end first, which is all the warning there is

var of: Breakable
var what := ""
var by: Variant
var low := 0.0
var size := 1.0
var _v := 0.0
var _spin := Vector3.ZERO
var _t := 0.0
var _from := Transform3D()
var _to := Transform3D()
var _car := false
var _foot := Vector3.ZERO  ## how much of the floor it takes up, and how high it stands
var _wet := false
var _had := {}  ## who has been hit already: a swimmer is not to get it at the top and again at the bottom


static func drop(k: Breakable, by_: Variant) -> void:
	var c := Crash.new()
	var model := k._model
	c.of = k
	c.what = k.what
	c.by = by_
	c.size = model.global_basis.get_scale().x
	c._car = k.def.has("lands")
	Game.level.add_child(c)
	c.global_transform = model.global_transform
	var n := Mats.model("props/" + c.what, "local")
	c.add_child(n)
	Level.fit(n, 1 << 16, true)
	var from := model.global_position
	if c._car:
		c._from = c.global_transform.orthonormalized()
		c._to = k.landing()
		var s: Array = k.def.shell[0]
		c._foot = Vector3(s[0], 1.3, s[2])
		c._wet = Game.level.water_at(c._to.origin) > c._to.origin.y + 1.0
		Fx.burst("spark", from + Vector3.UP * 1.6, Vector3.DOWN, 1.8)
		Sfx.at("tape_snap", from, 6.0, 0.45, 1.8)
		Sfx.at("gate_break", from, -4.0, 0.7, 1.8)
		return
	var tall := Level.bounds(n).size.y * c.size
	var h := Combat.ray(c, from - Vector3.UP * tall * 0.5, from + Vector3.DOWN * 40.0)
	c.low = (from.y - 6.0 if h.is_empty() else h.position.y) + tall * 0.75
	c._spin = Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * 0.35
	Fx.burst("spark", from, Vector3.DOWN, 1.4)
	Sfx.at("tape_snap", from, 2.0, 0.6, 1.3)


func _physics_process(dt: float) -> void:
	if _car:
		_sink(dt)
		return
	_v += 22.0 * dt
	global_position.y -= _v * dt
	rotation += _spin * dt
	if global_position.y > low:
		return
	set_physics_process(false)
	visible = false
	var c := global_position - Vector3.UP * size * 0.8
	for e: Node3D in Game.level.targets():
		var d: float = Vector2(e.global_position.x - c.x, e.global_position.z - c.z).length()
		if d < REACH * size and absf(e.centre().y - c.y) < 2.4:
			_hit(e, HARM * size)
	_bits(global_transform, c)
	Fx.burst("glass", c, Vector3.UP, 1.5)
	Fx.burst("spark", c, Vector3.UP, 1.6)
	Fx.burst("dust", c - Vector3.UP * 0.5, Vector3.UP, 1.8)
	Fx.jolt(c, 0.5, 14.0)
	Sfx.at("glass_break", c, 5.0, 0.8, 1.5)
	Sfx.at("gate_break", c, -2.0, 1.2, 1.4)
	queue_free()


func _hit(e: Node3D, harm: float) -> void:
	var who: Node3D = by if is_instance_valid(by) else null
	e.hurt(harm * (0.35 if e == Game.player else 1.0), {"by": who, "pos": e.centre(), "dir": Vector3.DOWN, "kind": "blast", "force": 4.0, "self": e == who})


func _bits(xf: Transform3D, c: Vector3) -> void:
	if Mats.has(Breakable.FOLDER + what):
		Fx.throw(Mats.model(Breakable.FOLDER + what, "local"), xf, c - Vector3.UP * 0.6, Vector3.UP * 0.4, 4.0, Breakable.KEEP)


## A car. One end goes first, and then all of it. It turns on the way so that it lands where there is room for it.
func _sink(dt: float) -> void:
	_t += dt
	if _t < CREAK:
		var k := _t / CREAK
		global_basis = _from.basis * Basis(Vector3.RIGHT, 0.45 * k * k)
		return
	var had := global_position.y
	_v = minf(_v + 22.0 * dt, 40.0)
	var top: float = Game.level.water_at(global_position)
	if had < top:
		_v = move_toward(_v, 5.0, 70.0 * dt)
	var y := had - _v * dt
	if _wet and had >= top and y < top:
		_splash(top)
	var k := clampf((_from.origin.y - y) / maxf(_from.origin.y - _to.origin.y, 0.1), 0.0, 1.0)
	var tipped := _from.basis * Basis(Vector3.RIGHT, 0.45)
	global_transform = Transform3D(tipped.slerp(_to.basis, smoothstep(0.0, 1.0, k)), Vector3(lerpf(_from.origin.x, _to.origin.x, k), y, lerpf(_from.origin.z, _to.origin.z, k)))
	if k >= 1.0:
		_land()


func _splash(top: float) -> void:
	var c := Vector3(global_position.x, top, global_position.z)
	for i in 3:
		Fx.burst("dust", c + Vector3(randf_range(-1.4, 1.4), 0.2, randf_range(-1.4, 1.4)), Vector3.UP, 2.6)
	Fx.jolt(c, 0.5, 20.0)
	Sfx.at("water_splash", c, 8.0, 0.6, 2.0)
	# Whoever is swimming there gets it before the bottom does.
	_under(top - 1.6)


func _land() -> void:
	set_physics_process(false)
	visible = false
	var c := _to.origin + Vector3.UP * 0.7
	_under(_to.origin.y)
	Game.level.set_down(of)
	_aside()
	_bits(_to, c)
	if not _wet:
		Fx.burst("glass", c, Vector3.UP, 2.0)
		Fx.burst("spark", c, Vector3.UP, 2.2)
		for i in 4:
			Fx.burst("dust", c + _to.basis.z * (i - 1.5) * 1.2 - Vector3.UP * 0.5, Vector3.UP, 2.2)
		Sfx.at("glass_break", c, 6.0, 0.7, 1.8)
		Sfx.at("gate_break", c, 6.0, 0.6, 2.2)
	Fx.jolt(c, 0.4 if _wet else 1.1, 24.0)
	Sfx.at("collapse", c, 2.0 if _wet else 7.0, 0.8 if _wet else 1.15, 2.2)
	if is_instance_valid(by) and by == Game.player:
		Game.level.noise(c, 24.0)
	queue_free()


## Everybody it comes down on.
func _under(floor_: float) -> void:
	for e: Node3D in Game.level.targets():
		var p := _to.affine_inverse() * Vector3(e.global_position.x, _to.origin.y, e.global_position.z)
		if not _had.has(e.get_instance_id()) and absf(p.x) < _foot.x * 0.5 + e.girth() and absf(p.z) < _foot.z * 0.5 + e.girth() and absf(e.global_position.y - floor_) < 1.8:
			_had[e.get_instance_id()] = true
			_hit(e, CAR)


## Whoever lived through that is beside it now, and not in it.
func _aside() -> void:
	var space := Combat.WORLD | Combat.FENCE
	var me: Array[RID] = [(of.get_meta("down").get_meta("body") as StaticBody3D).get_rid()]
	for e: Node3D in Game.level.targets():
		if not (e == Game.player or e is Enemy):
			continue
		var p := _to.affine_inverse() * e.global_position
		var r: float = e.girth() + 0.15
		if absf(p.x) > _foot.x * 0.5 + r or absf(p.z) > _foot.z * 0.5 + r or p.y > _foot.y or p.y < -e.tall():
			continue
		var s := 1.0 if p.x >= 0.0 else -1.0
		for way: Vector3 in [Vector3(s * (_foot.x * 0.5 + r), 0, p.z), Vector3(-s * (_foot.x * 0.5 + r), 0, p.z), Vector3(p.x, 0, _foot.z * 0.5 + r), Vector3(p.x, 0, -_foot.z * 0.5 - r)]:
			var to := _to * way
			to.y = maxf(e.global_position.y, _to.origin.y)
			var mid := Vector3(_to.origin.x, to.y + 1.6, _to.origin.z)
			if Combat.ray(self, mid, to + Vector3.UP * 0.9, space, me).is_empty():
				var before := e.global_position
				e.global_position = to
				if e is Enemy:
					Game.level.crowd_moved(e, before, e.global_position)
				if e.has_method("reset_physics_interpolation"):
					e.reset_physics_interpolation()
				break
