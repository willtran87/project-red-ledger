class_name Hazard
extends Node3D
## Things on the ground you should not be standing in: shock rings, burning wax, marked impacts, beams.

var what := "wave"
var by: Node3D
var dmg := 15.0
var reach := 9.0
var speed := 11.0
var life := 4.0
var _t := 0.0
var _hit := {}
var _tick := 0.0
var _mesh: MeshInstance3D
var _mat: ShaderMaterial
var _loop: AudioStreamPlayer3D


## A ring that runs along the floor. Jump it.
static func wave(by_: Node3D, at: Vector3, reach_: float, dmg_: float, speed_ := 11.0) -> Hazard:
	return _make("wave", by_, at, {"reach": reach_, "dmg": dmg_, "speed": speed_, "life": reach_ / speed_})


static func pool(by_: Node3D, at: Vector3, r: float, secs: float, dps: float) -> Hazard:
	return _make("pool", by_, at, {"reach": r, "life": secs, "dmg": dps})


## Something is coming down here in secs.
static func mark(by_: Node3D, at: Vector3, r: float, secs: float) -> Hazard:
	return _make("mark", by_, at, {"reach": r, "life": secs, "dmg": 0.0})


static func _make(w: String, by_: Node3D, at: Vector3, o: Dictionary) -> Hazard:
	var h := Hazard.new()
	h.what = w
	h.by = by_
	for k: String in o:
		h.set(k, o[k])
	h.position = at + Vector3.UP * 0.05
	Game.level.add_child(h)
	return h


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_mesh = MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = Vector2(2, 2)
	if what == "wave":
		q.subdivide_depth = 0
	_mesh.mesh = q
	_mat = ShaderMaterial.new()
	_mat.shader = load("res://src/shaders/ground.gdshader")
	_mat.set_shader_parameter("shape", {"wave": 0, "pool": 1, "mark": 2}[what])
	_mesh.material_override = _mat
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	_mesh.layers = (1 << 19) if compat else (1 << 18)  # outside Decal.cull_mask (0xFFFF)
	_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_mesh)
	if what == "pool":
		var l := OmniLight3D.new()
		l.light_color = Color("ff3a20")
		l.light_energy = 1.4
		l.omni_range = reach * 2.4
		l.position.y = 0.5
		if compat:
			l.light_cull_mask = 0x7FFFF
		add_child(l)
		_loop = Sfx.loop("fireball_loop", self, -10.0)
	_draw(0.0)


func _draw(k: float) -> void:
	var r := reach
	if what == "wave":
		r = maxf(_t * speed, 0.1)
	_mesh.scale = Vector3(r, 1, r)
	_mat.set_shader_parameter("k", k)


func _physics_process(dt: float) -> void:
	if not is_instance_valid(by):
		by = null
	_t += dt
	var k := _t / life
	if k >= 1.0:
		queue_free()
		return
	_draw(0.5 if life > 999.0 else k)
	if dmg <= 0.0:
		return
	match what:
		"wave":
			var r := _t * speed
			for e: Node3D in Game.level.targets():
				if e == by or _hit.has(e) or (e is Enemy and by is Enemy):
					continue
				var d := e.global_position - global_position
				var flat := Vector2(d.x, d.z).length()
				if absf(flat - r) < 0.7 + speed * dt and d.y > -1.2 and d.y < 0.55:
					_hit[e] = true
					e.hurt(dmg * (1.0 - 0.4 * k), {"by": by, "dir": Vector3(d.x, 0, d.z).normalized(), "pos": e.centre(), "kind": "blast", "force": 7.0})
		"pool":
			_tick -= dt
			if _tick <= 0.0:
				_tick = 0.33
				for e: Node3D in Game.level.targets():
					var d := e.global_position - global_position
					if Vector2(d.x, d.z).length() < reach * 0.9 and absf(d.y) < 0.6 and not (e is Enemy and by is Enemy):
						e.hurt(dmg * 0.33, {"by": by, "dir": Vector3.UP, "kind": "burn", "force": 0.0})
