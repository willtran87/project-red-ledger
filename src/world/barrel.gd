class_name Barrel
extends StaticBody3D
## A suppression cylinder. Holds everything that was not allowed to burn.

var id := ""
var hp := 26.0
var _fuse := -1.0
var _model: Node3D


func _ready() -> void:
	collision_layer = Combat.WORLD
	collision_mask = 0
	set_meta("kind", "metal")
	set_meta("small", true)
	_model = Mats.model("props/suppression_cylinder", "local")
	add_child(_model)
	set_physics_process(false)
	for mi: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
		mi.layers = 1 << 16
	var cs := CollisionShape3D.new()
	var sh := CylinderShape3D.new()
	sh.radius = 0.28
	sh.height = 1.2
	cs.shape = sh
	cs.position.y = 0.6
	add_child(cs)


func centre() -> Vector3:
	return global_position + Vector3.UP * 0.65


func girth() -> float:
	return 0.28


func tall() -> float:
	return 1.2


func dead() -> bool:
	return _fuse == -2.0


func hurt(amount: float, info: Dictionary) -> void:
	if _fuse != -1.0:
		return
	hp -= amount
	if info.has("pos"):
		Fx.burst("spark", info.pos, info.get("normal", Vector3.UP), 0.8)
	if hp <= 0.0:
		_fuse = 0.09 if info.get("kind", "") == "blast" else 0.02
		set_meta("by", info.get("by"))
		set_physics_process(true)


func _physics_process(dt: float) -> void:
	if _fuse <= -1.0:
		return
	_fuse -= dt
	if _fuse > 0.0:
		return
	_fuse = -2.0
	var c := centre()
	Game.level.barrels.erase(self)
	Game.level._dead[id] = true
	var by: Variant = get_meta("by") if has_meta("by") else null
	collision_layer = 0
	Combat.blast(by if is_instance_valid(by) else null, c, 5.0, 130.0)
	queue_free()
