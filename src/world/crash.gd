class_name Crash
extends Node3D
## A chandelier on its way down.

const HARM := 60.0
const REACH := 1.7

var what := ""
var by: Variant
var low := 0.0
var size := 1.0
var _v := 0.0
var _spin := Vector3.ZERO


static func drop(model: Node3D, name: String, by_: Variant) -> void:
	var c := Crash.new()
	c.what = name
	c.by = by_
	c.size = model.global_basis.get_scale().x
	Game.level.add_child(c)
	c.global_transform = model.global_transform
	var n := Mats.model("props/" + name, "local")
	c.add_child(n)
	Level.fit(n, 1 << 16, true)
	var from := model.global_position
	var tall := Level.bounds(n).size.y * c.size
	var h := Combat.ray(c, from - Vector3.UP * tall * 0.5, from + Vector3.DOWN * 40.0)
	c.low = (from.y - 6.0 if h.is_empty() else h.position.y) + tall * 0.75
	c._spin = Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * 0.35
	Fx.burst("spark", from, Vector3.DOWN, 1.4)
	Sfx.at("tape_snap", from, 2.0, 0.6, 1.3)


func _physics_process(dt: float) -> void:
	_v += 22.0 * dt
	global_position.y -= _v * dt
	rotation += _spin * dt
	if global_position.y > low:
		return
	set_physics_process(false)
	visible = false
	var c := global_position - Vector3.UP * size * 0.8
	var who: Node3D = by if is_instance_valid(by) else null
	for e: Node3D in Game.level.targets():
		var d: float = Vector2(e.global_position.x - c.x, e.global_position.z - c.z).length()
		if d < REACH * size and absf(e.centre().y - c.y) < 2.4:
			var k := 0.35 if e == Game.player else 1.0
			e.hurt(HARM * size * k, {"by": who, "pos": e.centre(), "dir": Vector3.DOWN, "kind": "blast", "force": 4.0, "self": e == who})
	if Mats.has(Breakable.FOLDER + what):
		Fx.throw(Mats.model(Breakable.FOLDER + what, "local"), global_transform, c - Vector3.UP * 0.6, Vector3.UP * 0.4, 4.0, Breakable.KEEP)
	Fx.burst("glass", c, Vector3.UP, 1.5)
	Fx.burst("spark", c, Vector3.UP, 1.6)
	Fx.burst("dust", c - Vector3.UP * 0.5, Vector3.UP, 1.8)
	Fx.jolt(c, 0.5, 14.0)
	Sfx.at("glass_break", c, 5.0, 0.8, 1.5)
	Sfx.at("gate_break", c, -2.0, 1.2, 1.4)
	queue_free()
