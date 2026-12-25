class_name Mover
extends AnimatableBody3D
## A piece of the building that goes somewhere when it is told to: shelves, bridges, gates, tables.
## Made with Level.mover(). Parts are given in its own space; walking navigation is baked where it starts.

var id := ""
var on_stamp := Callable()  ## for things that open when you stamp them
var from := Vector3.ZERO
var secs := 3.0
var going := false
var held := 0.0  ## seconds spent waiting for someone to get out of the way
var _to := Vector3.ZERO
var _a := Vector3.ZERO
var _t := 0.0
var _turn_a := Vector3.ZERO
var _turn_b := Vector3.ZERO
var sound := "machine_loop"
var stop_sound := "lift_stop"
var _loop: AudioStreamPlayer3D
var _then := Callable()
var _shapes: Array[Dictionary] = []
var _room: Builder.Room


func setup(room: Builder.Room, pos: Vector3, deg: float) -> void:
	_room = room
	position = pos
	rotation.y = deg_to_rad(deg)
	from = pos
	collision_layer = Combat.WORLD
	collision_mask = 0
	sync_to_physics = false
	set_meta("kind", "metal")


func model(path: String, at := Vector3.ZERO, deg := 0.0, solid := true) -> Node3D:
	var n := Mats.model(path, "local")
	n.position = at
	n.rotation.y = deg_to_rad(deg)
	add_child(n)
	_light(n)
	if solid:
		var a := n.transform * Level.bounds(n)
		_box(a.size, a.get_center())
	return n


func box(mat: String, size: Vector3, at := Vector3.ZERO, bevel := 0.02, solid := true) -> void:
	var g := Geo.new()
	g.box(mat, Transform3D(Basis(), at), size, bevel)
	g.build(self, 1 << 16)
	_light(self)
	if solid:
		_box(size, at)


func stamped(_approved: bool) -> void:
	if on_stamp.is_valid():
		on_stamp.call()


## Put finished geometry in, with no collision of its own.
func add_geo(g: Geo) -> void:
	g.build(self, 1 << 16)
	_light(self)


func _light(n: Node3D) -> void:
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		mi.layers = 1 << 16
		mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC


func _box(size: Vector3, at: Vector3) -> void:
	var sh := BoxShape3D.new()
	sh.size = size
	var cs := CollisionShape3D.new()
	cs.shape = sh
	cs.position = at
	add_child(cs)
	_shapes.append({"size": size, "at": at})


## Move by an offset, in world directions. instant is for coming back to a checkpoint.
func go(by: Vector3, over: float, instant := false, turn := Vector3.ZERO, then := Callable()) -> void:
	_a = position
	_to = position + by
	_turn_a = rotation
	_turn_b = rotation + turn
	secs = over
	_t = 0.0
	_then = then
	if instant:
		position = _to
		rotation = _turn_b
		reset_physics_interpolation()
		add_to_group("navmesh")
		if then.is_valid():
			then.call()
		return
	going = true
	if _loop == null:
		_loop = Sfx.loop(sound, self, 0.0, 1.4)
	_loop.play()


func _physics_process(dt: float) -> void:
	if not going:
		return
	var k0 := smoothstep(0.0, 1.0, _t / secs)
	var k1 := smoothstep(0.0, 1.0, minf(_t + dt, secs) / secs)
	var step := (_to - _a) * (k1 - k0)
	if _pins(step):
		held += dt
		return
	_t += dt
	position = _a.lerp(_to, k1)
	rotation = _turn_a.lerp(_turn_b, k1)
	if _t >= secs:
		going = false
		if _loop:
			_loop.stop()
		Sfx.at(stop_sound, global_position, 0.0, 1.1)
		Fx.shake = maxf(Fx.shake, 0.18)
		add_to_group("navmesh")
		Game.level.rebake([id])
		if _then.is_valid():
			_then.call()


## Would this step press the player against something? Then wait for them to move.
func _pins(step: Vector3) -> bool:
	var p: Player = Game.player
	if p == null or step.length() < 0.0001:
		return false
	var c := to_local(p.centre())
	for s: Dictionary in _shapes:
		var q: Vector3 = (c - s.at).abs() - s.size * 0.5
		if q.x < 0.5 and q.y < 0.95 and q.z < 0.5:
			var d := step.normalized()
			var flat := Vector3(d.x, 0, d.z)
			var ahead: Vector3 = p.centre() - to_global(s.at)
			if d.y < -0.5 and ahead.y < 0.0:
				return true
			if flat.length() > 0.5 and ahead.dot(flat) > 0.0 and p.test_move(p.global_transform, flat * 0.12):
				return true
	return false
