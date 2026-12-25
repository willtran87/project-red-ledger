class_name Usable
extends Node3D
## Something you can press E on.

var id := ""
var prompt := "Use"
var opt := {}
var used := false


func can_use() -> bool:
	return not used


func use_point() -> Vector3:
	return global_position


func use(_p: Player) -> void:
	pass


func spent() -> void:
	used = true
