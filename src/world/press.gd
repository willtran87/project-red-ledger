class_name Press
extends Node3D
## A stamping press. Every few seconds it comes down, and the floor hears about it. Jump the ring.

var every := 3.4
var offset := 0.0
var reach := 6.0
var dmg := 14.0
var _ram: Node3D
var _rest := 0.0
var _t := 0.0
var _hit := false


func _ready() -> void:
	var m := Mats.model("props/press_piston", "local")
	add_child(m)
	for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		mi.layers = 1 << 16
	_ram = m.find_child("ram", true, false) as Node3D
	if _ram:
		_rest = _ram.position.y
	var body := StaticBody3D.new()
	body.collision_layer = Combat.WORLD
	body.collision_mask = 0
	body.set_meta("kind", "metal")
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = Vector3(2.4, 6.0, 1.7)
	cs.shape = sh
	cs.position.y = 3.0
	body.add_child(cs)
	body.add_to_group("navmesh")
	add_child(body)
	_t = offset


func _physics_process(dt: float) -> void:
	_t += dt
	var k := fmod(_t, every)
	var y := 0.0
	if k < 0.12:
		y = k / 0.12
	elif k < 0.5:
		y = 1.0
	else:
		y = 1.0 - smoothstep(0.5, every * 0.8, k)
		if k > every - 0.35:
			y = -0.04 * sin(k * 60.0)  # it shivers just before
	if _ram:
		_ram.position.y = _rest - 1.9 * y
	if k >= 0.12 and not _hit:
		_hit = true
		if Game.player and Game.player.global_position.distance_to(global_position) < 40.0:
			Sfx.at("stamp_execute", global_position, 1.0, 0.65, 1.6)
			Fx.jolt(global_position, 0.35, 16.0)
			Fx.burst("dust", global_position + global_basis.z * 0.9, Vector3.UP, 1.2)
			Hazard.wave(null, global_position, reach, dmg, 8.5)
	elif k < 0.12:
		_hit = false
