class_name Switch
extends Usable
## A lever, valve or panel that does one thing once.

var flag := ""
var model: Node3D
var need := ""  ## a flag that has to be done first
var _part: Node3D
var _lamp: MeshInstance3D


func _ready() -> void:
	for n: String in ["lever", "wheel", "valve_0", "canister"]:
		var p := get_parent().find_child(n, true, false) as Node3D
		if p and _part == null:
			_part = p
	_lamp = get_parent().find_child("lamp", true, false) as MeshInstance3D
	position = Vector3(0, opt.get("point", 1.2), opt.get("out", 0.3))


func can_use() -> bool:
	return not used and (need == "" or Game.level.done(need))


func use(_p: Player) -> void:
	used = true
	Game.level.take(id)
	Sfx.at(opt.get("sound", "switch"), global_position, 2.0)
	_turn(0.5)
	Game.level.do(flag)


func _turn(secs: float) -> void:
	if _part == null:
		return
	var a: Vector3 = opt.get("turn", Vector3(1.6, 0, 0))
	if secs <= 0.0:
		_part.rotation += a
	else:
		create_tween().tween_property(_part, "rotation", _part.rotation + a, secs).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


func spent() -> void:
	used = true
	_turn(0.0)
