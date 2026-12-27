class_name Rig
extends Node3D
## A model made of rigid parts, posed from code. Parts ease towards where they are told to be.

var parts := {}
var rest := {}
var rate := 14.0
var meshes: Array[MeshInstance3D] = []
var _cur := {}
var _want := {}
var _off := {}
var _off_want := {}
var _size := {}
var _fresh := {}  ## parts that were put somewhere directly and have not been drawn there yet


func _init(model: Node3D) -> void:
	add_child(model)
	_collect(model)
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		mi.layers = 1 << 16
		mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
		if compat and mi.mesh and mi.mesh.get_aabb().size.length() < 0.55:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		meshes.append(mi)


func _collect(n: Node) -> void:
	for c in n.get_children():
		if c is Node3D:
			parts[String(c.name)] = c
			rest[String(c.name)] = c.transform
			_collect(c)


func has(n: String) -> bool:
	return parts.has(n)


func turn(n: String, x := 0.0, y := 0.0, z := 0.0) -> void:
	_want[n] = Vector3(x, y, z)


func shift(n: String, v: Vector3) -> void:
	_off_want[n] = v


func size(n: String, k: float) -> void:
	if _size.get(n) != k:
		_size[n] = k
		_fresh[n] = true


## Straight there, no easing.
func set_now(n: String, x := 0.0, y := 0.0, z := 0.0) -> void:
	_want[n] = Vector3(x, y, z)
	_cur[n] = Vector3(x, y, z)
	_fresh[n] = true


func spot(n: String) -> Vector3:
	return parts[n].global_position if parts.has(n) and is_instance_valid(parts[n]) else global_position + Vector3.UP


func apply(dt: float) -> void:
	var k := 1.0 - exp(-rate * dt)
	for n: String in _want:
		if not parts.has(n):
			continue
		var c0: Vector3 = _cur.get(n, Vector3.ZERO)
		var o0: Vector3 = _off.get(n, Vector3.ZERO)
		var c := c0.lerp(_want[n], k)
		var o := o0.lerp(_off_want.get(n, Vector3.ZERO), k)
		if c == c0 and o == o0 and not _fresh.has(n):
			continue  # it has settled. Most of somebody standing still has
		_cur[n] = c
		_off[n] = o
		var r: Transform3D = rest[n]
		var b := Basis.from_euler(c)
		if _size.has(n):
			b = b.scaled(Vector3.ONE * _size[n])
		parts[n].transform = Transform3D(r.basis * b, r.origin + o)
		_fresh.erase(n)


func param(name: String, v: Variant) -> void:
	var is_dissolve := name == "dissolve"
	var active := float(v) > 0.0 if is_dissolve else false
	for m in meshes:
		if is_instance_valid(m):
			if is_dissolve:
				Mats.set_dissolve(m, active)
			m.set_instance_shader_parameter(name, v)


func part_param(n: String, name: String, v: Variant) -> void:
	if parts.has(n) and parts[n] is MeshInstance3D:
		if name == "dissolve":
			Mats.set_dissolve(parts[n], float(v) > 0.0)
		parts[n].set_instance_shader_parameter(name, v)


## Everything comes apart.
func scatter(vel: Vector3, out: float, up: float, mid: Vector3, keep := 8.0, only: Array = []) -> void:
	var list := []
	for n: String in parts:
		var p: Node3D = parts[n]
		if is_instance_valid(p) and p is MeshInstance3D and (only.is_empty() or n in only):
			list.append(p)
	# Take the leaves first, so nobody carries their children along.
	list.reverse()
	for p: Node3D in list:
		for c in p.get_children():
			if c is Node3D and not c is MeshInstance3D:
				pass
		var dir: Vector3 = (p.global_position - mid).normalized() if p.global_position.distance_to(mid) > 0.05 else Vector3.UP
		p.set_instance_shader_parameter("glow", Vector4.ZERO)
		p.set_instance_shader_parameter("hit_flash", 0.0)
		Fx.chunk(p, vel + dir * out * randf_range(0.5, 1.2) + Vector3.UP * up * randf_range(0.4, 1.2), 9.0, keep)
	parts.clear()
	meshes.clear()
