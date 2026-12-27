class_name Mote
extends Node3D
## A little settled money. Comes out of the denied and finds you.

var vel := Vector3.ZERO
var worth := 5.0
var _t := 0.0
static var _mesh: Mesh


static func spill(at: Vector3, n: int, each: float) -> void:
	for i in n:
		var m := Mote.new()
		m.worth = each
		m.position = at + Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * 0.25
		m.vel = Vector3(randf_range(-1, 1), randf_range(0.6, 1.6), randf_range(-1, 1)) * 4.5
		m._t = -i * 0.02
		Game.level.add_child(m)


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	if _mesh == null:
		var c := CylinderMesh.new()
		c.top_radius = 0.055
		c.bottom_radius = 0.055
		c.height = 0.016
		c.radial_segments = 14
		var s := StandardMaterial3D.new()
		if RenderingServer.get_current_rendering_method() == "gl_compatibility":
			s.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			s.disable_receive_shadows = true
			s.albedo_color = Color("ff4040") * 5.0
		else:
			s.albedo_color = Color("5a0a10")
			s.emission_enabled = true
			s.emission = Color("ff4040")
			s.emission_energy_multiplier = 5.0
		c.material = s
		_mesh = c
	var mi := MeshInstance3D.new()
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	mi.mesh = _mesh
	mi.layers = (1 << 19) if compat else (1 << 18)  # outside Decal.cull_mask (0xFFFF)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	if randf() < 0.35:
		var l := OmniLight3D.new()
		l.light_color = Color("ff4a40")
		l.light_energy = 0.7
		l.omni_range = 2.5
		if compat:
			l.light_cull_mask = 0x7FFFF
		add_child(l)


func _process(dt: float) -> void:
	_t += dt
	rotate(Vector3(0.6, 0.7, 0.3).normalized(), dt * 14.0)
	var p: Player = Game.player
	if not is_instance_valid(p) or not p.alive:
		queue_free()
		return
	if _t < 0.32:
		vel.y -= 12.0 * dt
		vel = vel.lerp(Vector3.ZERO, dt * 2.0)
	else:
		var to := p.centre() - global_position
		vel = vel.lerp(to.normalized() * (12.0 + _t * 14.0), minf(1.0, dt * 9.0))
		if to.length() < 0.7:
			p.heal(worth)
			Sfx.play("recover", -5.0, 1.0 + randf() * 0.3)
			queue_free()
			return
	if _t > 6.0:
		p.heal(worth)
		queue_free()
	global_position += vel * dt
