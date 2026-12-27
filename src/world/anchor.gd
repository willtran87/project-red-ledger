class_name Anchor
extends Node3D
## A yellow ring the tape measure can hook.

func _ready() -> void:
	var g := Geo.new()
	for i in 12:
		var a := TAU * i / 12.0
		var b := TAU * (i + 1) / 12.0
		var p := Vector3(cos(a), sin(a), 0) * 0.22
		g.tube("paint_yellow", p, Vector3(cos(b), sin(b), 0) * 0.22 - p, 0.035, 8, false)
	g.box("steel_dark", Transform3D(Basis(), Vector3(0, 0.32, 0)), Vector3(0.12, 0.2, 0.12), 0.01)
	g.build(self, 1 << 16, false)
	var l := OmniLight3D.new()
	l.light_color = Color("ffc53a")
	l.light_energy = 1.2
	l.omni_range = 3.0
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		l.light_cull_mask = 0x7FFFF
	add_child(l)


func centre() -> Vector3:
	return global_position


func girth() -> float:
	return 0.6


func tall() -> float:
	return 0.5
