class_name Clog
extends Barrel
## Paper packed into a way through. Enough damage, or one stamp, and it gives.


func _ready() -> void:
	hp = 70.0
	collision_layer = Combat.WORLD
	collision_mask = 0
	set_meta("kind", "paper")
	for q: Array in [["props/paper_stalagmite", -0.45, 0.0], ["props/paper_stalagmite", 0.5, 1.9], ["props/paper_drift", 0.0, 0.0]]:
		var m := Mats.model(q[0], "local")
		m.position.x = q[1]
		m.rotation.y = q[2]
		add_child(m)
		for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
			mi.layers = 1 << 16
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = Vector3(2.4, 2.4, 1.2)
	cs.shape = sh
	cs.position.y = 1.2
	add_child(cs)


func centre() -> Vector3:
	return global_position + Vector3.UP * 1.1


func girth() -> float:
	return 0.9


func tall() -> float:
	return 2.2


func stamped(_approved: bool) -> void:
	_burst()


func hurt(amount: float, info: Dictionary) -> void:
	if _fuse != -1.0:
		return
	hp -= amount
	if info.has("pos"):
		Fx.burst("paper", info.pos, info.get("normal", Vector3.UP), 0.7)
	if hp <= 0.0:
		_burst()


func _burst() -> void:
	if _fuse == -2.0:
		return
	_fuse = -2.0
	collision_layer = 0
	Game.level.barrels.erase(self)
	Game.level._dead[id] = true
	Sfx.at("mail_death", centre(), 4.0, 0.7, 1.4)
	for i in 3:
		Fx.burst("paper_big", centre() + Vector3(randf_range(-0.8, 0.8), randf_range(-0.6, 0.8), 0), Vector3.UP, 1.6)
	Fx.burst("dust", centre(), Vector3.UP, 2.0)
	queue_free()


func _physics_process(_dt: float) -> void:
	pass
