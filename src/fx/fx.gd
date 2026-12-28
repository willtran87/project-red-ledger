extends Node
## Everything that flashes, bursts, smokes or leaves a mark. Pooled, so a big fight allocates nothing.

const DECALS := 140
const TRACERS := 48
const LIGHTS := 14
const CHUNKS := 90

class Debris extends RigidBody3D:
	var meshes: Array
	var remaining: float
	var fading := false


var _pools := {}
var _next := {}
var _decals: Array[Decal] = []
var _decal_i := 0
var _tracers: Array = []
var _tracer_i := 0
var _rings: Array = []
var _ring_i := 0
var _lights: Array = []
var _light_i := 0
var _chunks: Array[Debris] = []
var _busy := 0.0  ## seconds until the last streak, ring or flash has gone
var _tex := {}
var _flat_curve: CurveTexture
var _root: Node3D
var shake := 0.0  ## read by the camera
var kick := Vector2.ZERO


func _unit_curve() -> CurveTexture:
	if _flat_curve == null:
		var c := Curve.new()
		c.add_point(Vector2(0, 1))
		c.add_point(Vector2(1, 1))
		_flat_curve = CurveTexture.new()
		_flat_curve.curve = c
	return _flat_curve


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_PAUSABLE


## Called when a level loads. The pools belong to the level so they die with it.
func bind(level: Node3D) -> void:
	_root = Node3D.new()
	_root.name = "Effects"
	_root.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	level.add_child(_root)
	_pools.clear()
	_next.clear()
	_decals.clear()
	_tracers.clear()
	_rings.clear()
	_lights.clear()
	_chunks.clear()
	shake = 0.0
	for n: String in ["denied", "approved", "hole", "ink_0", "ink_1", "ink_2", "ink_3", "scorch", "ring", "scraps", "ring_e", "denied_e", "approved_e"]:
		_tex[n] = load("res://assets/tex/fx/%s.png" % n)
	_pool("spark", 14, _sparks(18, Color("ffd9a0"), 9.0, 0.45))
	_pool("spark_red", 6, _sparks(26, Color("ff5030"), 8.0, 0.6))
	_pool("spark_cyan", 8, _sparks(16, Color("7be9ff"), 6.0, 0.4))
	_pool("dust", 14, _puffs(5, 0.35, 0.9, 0.7, 1.2, Color(0.5, 0.48, 0.45), 0.0, 0.35))
	_pool("smoke", 8, _puffs(8, 0.7, 2.2, 1.6, 1.4, Color(0.34, 0.33, 0.32), 0.0, 0.62))
	_pool("fire", 8, _puffs(12, 0.9, 2.4, 0.75, 3.6, Color(0.05, 0.048, 0.045), 1.0, 0.95))
	_pool("inkmist", 10, _puffs(6, 0.3, 1.0, 0.55, 2.2, Color(0.015, 0.013, 0.018), 0.0, 0.8))
	_pool("paper", 12, _scraps(16, 3.6, 1.5, 0.07))
	_pool("paper_big", 8, _scraps(70, 6.5, 3.2, 0.13))
	_pool("glass", 14, _bits(34, 5.0, 1.0, Vector2(0.035, 0.05), Color("9fb8b4"), Color("dff2ee"), {"rough": 0.05, "spec": 1.0, "shine": 0.5}))
	_pool("splinter", 8, _bits(26, 4.6, 0.9, Vector2(0.02, 0.09), Color("4a2c18"), Color("8a6038"), {"thin": 0.6}))
	_pool("chips", 8, _bits(30, 4.4, 1.0, Vector2(0.05, 0.05), Color("56544f"), Color("8f8b83"), {}))
	_pool("paper_burn", 6, _scraps(40, 5.5, 2.4, 0.11, Color(1.0, 0.35, 0.05)))
	var web := Game.is_web()
	for i in (48 if web else DECALS):
		var d := Decal.new()
		d.visible = false
		d.upper_fade = 0.02
		d.lower_fade = 0.02
		d.cull_mask = 0xFFFF
		d.distance_fade_enabled = true
		d.distance_fade_begin = 28.0
		d.distance_fade_length = 6.0
		_root.add_child(d)
		_decals.append(d)
	var sh: Shader = load("res://src/shaders/streak.gdshader")
	for i in (28 if web else TRACERS):
		var m := MeshInstance3D.new()
		var q := QuadMesh.new()
		q.size = Vector2(1, 1)
		m.mesh = q
		var mat := ShaderMaterial.new()
		mat.shader = sh
		m.material_override = mat
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.layers = (1 << 19) if RenderingServer.get_current_rendering_method() == "gl_compatibility" else (1 << 18)  # outside Decal.cull_mask (0xFFFF)
		m.visible = false
		_root.add_child(m)
		_tracers.append({"m": m, "t": 0.0, "life": 1.0, "a": Vector3.ZERO, "b": Vector3.ZERO, "w": 0.05})
	for i in 10:
		var m := MeshInstance3D.new()
		var q := QuadMesh.new()
		q.size = Vector2(2, 2)
		m.mesh = q
		var mat := ShaderMaterial.new()
		mat.shader = sh
		mat.set_shader_parameter("shape", 1)
		m.material_override = mat
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.layers = (1 << 19) if RenderingServer.get_current_rendering_method() == "gl_compatibility" else (1 << 18)  # outside Decal.cull_mask (0xFFFF)
		m.visible = false
		_root.add_child(m)
		_rings.append({"m": m, "t": 0.0, "life": 1.0, "r": 1.0})
	var l_compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	for i in (8 if web else LIGHTS):
		var l := OmniLight3D.new()
		l.visible = false
		l.shadow_enabled = false
		l.light_volumetric_fog_energy = 0.5
		if l_compat:
			l.light_cull_mask = 0x7FFFF
		_root.add_child(l)
		_lights.append({"l": l, "t": 0.0, "life": 1.0, "e": 1.0})


func _pool(name: String, n: int, proto: GPUParticles3D) -> void:
	var count := maxi(4, int(ceil(n * 0.5))) if Game.is_web() else n
	_pools[name] = []
	_next[name] = 0
	for i in count:
		var p: GPUParticles3D = proto if i == 0 else proto.duplicate()
		p.emitting = false
		_root.add_child(p)
		_pools[name].append(p)


func burst(name: String, pos: Vector3, dir := Vector3.UP, scale := 1.0) -> void:
	if _root == null or not is_instance_valid(_root):
		return
	# Crumbs across the room are too small to see.
	if name in ["dust", "spark", "paper"] and scale < 1.25:
		var cam := get_viewport().get_camera_3d()
		if cam and cam.global_position.distance_squared_to(pos) > 26.0 * 26.0:
			return
	var set: Array = _pools[name]
	var p: GPUParticles3D = set[_next[name]]
	_next[name] = (_next[name] + 1) % set.size()
	p.global_transform = Transform3D(_facing(dir).scaled(Vector3.ONE * scale), pos)
	p.restart()
	p.emitting = true


static func _facing(dir: Vector3) -> Basis:
	## A basis whose +y is dir.
	var y := dir.normalized()
	var x := y.cross(Vector3.FORWARD if absf(y.z) < 0.9 else Vector3.RIGHT).normalized()
	return Basis(x, y, x.cross(y))


## reach: how far, in metres, any of it can get. A burst you cannot see is not worked out at all, so keep it tight.
func _particles(n: int, life: float, reach: float) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = n
	p.lifetime = life
	p.one_shot = true
	p.explosiveness = 0.96
	p.local_coords = false
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.visibility_aabb = AABB(Vector3.ONE * -reach, Vector3.ONE * reach * 2.0)
	p.fixed_fps = 30  # and smoothed in between
	p.interpolate = true
	p.layers = (1 << 19) if RenderingServer.get_current_rendering_method() == "gl_compatibility" else (1 << 18)  # outside Decal.cull_mask (0xFFFF)
	return p


func _process_mat(spread: float, vmin: float, vmax: float, g: float) -> ParticleProcessMaterial:
	var m := ParticleProcessMaterial.new()
	m.direction = Vector3.UP
	m.spread = spread
	m.initial_velocity_min = vmin
	m.initial_velocity_max = vmax
	m.gravity = Vector3(0, -g, 0)
	return m


func _sparks(n: int, col: Color, speed: float, life: float) -> GPUParticles3D:
	var p := _particles(n, life, speed * life)
	var m := _process_mat(52.0, speed * 0.25, speed, 14.0)
	m.damping_min = 1.0
	m.damping_max = 3.0
	m.scale_min = 0.5
	m.scale_max = 1.3
	var c := Curve.new()
	c.add_point(Vector2(0, 1))
	c.add_point(Vector2(1, 0))
	var ct := CurveTexture.new()
	ct.curve = c
	m.scale_curve = ct
	if Game.is_web():
		m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
		m.emission_sphere_radius = 0.01
		m.angle_min = 0.001
		m.angle_max = 0.001
		m.angular_velocity_min = 0.001
		m.angular_velocity_max = 0.001
		m.tangential_accel_min = 0.001
		m.tangential_accel_max = 0.001
	p.process_material = m
	var q := QuadMesh.new()
	q.size = Vector2(0.007, 0.075)
	var s := StandardMaterial3D.new()
	s.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	s.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	s.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	s.albedo_color = Color(col.r * 6.0, col.g * 6.0, col.b * 6.0)
	s.disable_receive_shadows = true
	q.material = s
	p.draw_pass_1 = q
	p.transform_align = GPUParticles3D.TRANSFORM_ALIGN_Z_BILLBOARD_Y_TO_VELOCITY
	return p


func _puffs(n: int, s0: float, s1: float, life: float, speed: float, col: Color, heat: float, density: float) -> GPUParticles3D:
	var p := _particles(n, life, s1 + speed * life * 0.6)
	var m := _process_mat(70.0, speed * 0.3, speed, -0.8)
	m.damping_min = 2.0
	m.damping_max = 4.0
	m.angle_min = -180.0
	m.angle_max = 180.0
	m.angular_velocity_min = -40.0
	m.angular_velocity_max = 40.0
	m.scale_min = 0.7
	m.scale_max = 1.3
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = s0 * 0.4
	var c := Curve.new()
	c.add_point(Vector2(0, s0 / s1))
	c.add_point(Vector2(0.3, 0.75))
	c.add_point(Vector2(1, 1))
	var ct := CurveTexture.new()
	ct.curve = c
	m.scale_curve = ct
	if Game.is_web():
		m.tangential_accel_min = 0.001
		m.tangential_accel_max = 0.001
	p.process_material = m
	var q := QuadMesh.new()
	q.size = Vector2(s1, s1)
	var s := ShaderMaterial.new()
	s.shader = load("res://src/shaders/puff_web.gdshader" if RenderingServer.get_current_rendering_method() == "gl_compatibility" else "res://src/shaders/puff.gdshader")
	s.set_shader_parameter("smoke_color", col)
	s.set_shader_parameter("heat", heat)
	s.set_shader_parameter("density", density)
	q.material = s
	p.draw_pass_1 = q
	return p


func _scraps(n: int, speed: float, life: float, size: float, burn := Color.BLACK) -> GPUParticles3D:
	var p := _particles(n, life, 1.5 + speed * 0.7)
	var m := _process_mat(75.0, speed * 0.2, speed, 4.2)
	m.damping_min = 2.2
	m.damping_max = 4.5
	if Game.is_web():
		m.scale_curve = _unit_curve()
		m.angle_min = 0.001
		m.angle_max = 0.001
		m.angular_velocity_min = 0.001
		m.angular_velocity_max = 0.001
		m.tangential_accel_min = -1.8
		m.tangential_accel_max = 1.8
	else:
		m.turbulence_enabled = true
		m.turbulence_noise_strength = 2.2
		m.turbulence_noise_scale = 1.6
		m.turbulence_influence_min = 0.05
		m.turbulence_influence_max = 0.16
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = 0.18
	p.process_material = m
	var q := QuadMesh.new()
	q.size = Vector2(size, size * 1.3)
	var s := ShaderMaterial.new()
	s.shader = load("res://src/shaders/scrap_web.gdshader" if RenderingServer.get_current_rendering_method() == "gl_compatibility" else "res://src/shaders/scrap.gdshader")
	s.set_shader_parameter("tex", load("res://assets/tex/fx/scraps.png"))
	s.set_shader_parameter("burn", burn)
	q.material = s
	p.draw_pass_1 = q
	return p


## Bits of something hard: thrown out, then straight down.
func _bits(n: int, speed: float, life: float, size: Vector2, a: Color, b: Color, look: Dictionary) -> GPUParticles3D:
	var p := _particles(n, life, 1.2 + speed * life * 0.7)
	var m := _process_mat(80.0, speed * 0.15, speed, 15.0)
	m.damping_min = 0.4
	m.damping_max = 1.4
	m.scale_min = 0.6
	m.scale_max = 1.5
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = 0.42
	if Game.is_web():
		m.scale_curve = _unit_curve()
		m.angle_min = 0.001
		m.angle_max = 0.001
		m.angular_velocity_min = 0.001
		m.angular_velocity_max = 0.001
		m.tangential_accel_min = 0.001
		m.tangential_accel_max = 0.001
	p.process_material = m
	var q := QuadMesh.new()
	q.size = size
	var s := ShaderMaterial.new()
	s.shader = load("res://src/shaders/shard_web.gdshader" if RenderingServer.get_current_rendering_method() == "gl_compatibility" else "res://src/shaders/shard.gdshader")
	s.set_shader_parameter("color", a)
	s.set_shader_parameter("color_b", b)
	for k: String in look:
		s.set_shader_parameter(k, look[k])
	q.material = s
	p.draw_pass_1 = q
	return p


var _shards: Array[ArrayMesh] = []

## A few flat three and four cornered pieces of glass, big enough to lie on the floor.
func shards() -> Array[ArrayMesh]:
	if _shards.is_empty():
		var rng := RandomNumberGenerator.new()
		rng.seed = 11
		for i in 6:
			var g := Geo.new()
			var pts: Array[Vector3] = []
			var n := 3 + i % 2
			for k in n:
				var a := TAU * (k + rng.randf_range(-0.25, 0.25)) / n
				var r := rng.randf_range(0.09, 0.24)
				pts.append(Vector3(cos(a) * r, sin(a) * r, 0))
			for k in range(1, n - 1):
				var b := g.bin("glass_broken")
				var at := b.v.size()
				for q: Vector3 in [pts[0], pts[k], pts[k + 1]]:
					g._vert(b, q, Vector3.BACK, Vector3.RIGHT, Vector2(q.x, q.y), Geo.CLEAN)
				b.i.append_array([at, at + 2, at + 1])
			var holder := Node3D.new()
			var made := g.build(holder, 1, false)
			_shards.append(made[0].mesh)
			holder.free()
	return _shards


## A pane goes. xf: its middle, facing along z. size: how wide and high.
func shatter(xf: Transform3D, size: Vector2, dir: Vector3) -> void:
	var nx := clampi(int(round(size.x / 1.1)), 1, 3)
	var ny := clampi(int(round(size.y / 1.1)), 1, 4)
	var way := (dir.normalized() + Vector3.UP * 0.25).normalized()
	for i in nx:
		for j in ny:
			burst("glass", xf * Vector3(size.x * ((i + 0.5) / nx - 0.5), size.y * ((j + 0.5) / ny - 0.5), 0), way, 1.25)
	if _root == null or not is_instance_valid(_root) or _chunks.size() > (48 if Game.is_web() else CHUNKS) - 10:
		return
	for i in clampi(int(size.x * size.y * 1.4), 3, 7):
		var m := MeshInstance3D.new()
		m.mesh = shards()[randi() % _shards.size()]
		m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		m.layers = 1 << 16
		m.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		hold(m, xf * Transform3D(Basis(Vector3.BACK, randf() * TAU), Vector3(randf_range(-0.42, 0.42) * size.x, randf_range(-0.45, 0.45) * size.y, 0)))
		chunk(m, dir.normalized() * randf_range(0.6, 2.6) + Vector3(randf_range(-0.6, 0.6), randf_range(0.0, 1.0), randf_range(-0.6, 0.6)), 4.0, 11.0)


## Give something loose a place in the world until it is thrown.
func hold(n: Node3D, xf: Transform3D) -> void:
	if _root == null or not is_instance_valid(_root):
		return
	_root.add_child(n)
	n.global_transform = xf


## Everything a model is made of, flying apart. d: a model whose children are the pieces, biggest first.
func throw(d: Node3D, xf: Transform3D, from: Vector3, dir: Vector3, power: float, keep: float) -> void:
	if _root == null or not is_instance_valid(_root):
		d.free()
		return
	hold(d, xf)
	var list := d.get_children()
	# In a big mess only the large pieces are worth following.
	var most := clampi((48 if Game.is_web() else CHUNKS) + 14 - _chunks.size(), mini(4, list.size()), list.size())
	for i in most:
		var p := list[i] as Node3D
		var small := false
		for mi: MeshInstance3D in _meshes(p):
			var big := mi.mesh.get_aabb().size.length() * xf.basis.get_scale().x
			small = big < 0.5
			mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
			mi.visibility_range_end = clampf(big * 40.0, 18.0, 60.0)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if small else GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		var out := (p.global_position - from).normalized()
		var v := dir.normalized() * power * randf_range(0.25, 0.8) + out * power * randf_range(0.15, 0.55) + Vector3.UP * power * randf_range(0.1, 0.4)
		chunk(p, v, 1.2 + power * 0.5, keep)
	d.queue_free()


## Pieces asleep on something that has just gone.
func stir(over: AABB) -> void:
	for c in _chunks:
		if is_instance_valid(c) and over.has_point(c.global_position):
			c.sleeping = false


func decal(name: String, pos: Vector3, normal: Vector3, size: float, twist := INF, glow := 0.0) -> void:
	if _root == null or not is_instance_valid(_root):
		return
	var d := _decals[_decal_i]
	_decal_i = (_decal_i + 1) % _decals.size()
	var b := _facing(normal)
	b = b.rotated(normal.normalized(), randf() * TAU if is_inf(twist) else twist)
	d.texture_albedo = _tex[name]
	d.texture_emission = _tex[name + "_e"] if glow > 0.0 else null
	d.emission_energy = glow
	d.size = Vector3(size, 0.35, size)
	d.global_transform = Transform3D(b, pos + normal * 0.02)
	d.albedo_mix = 1.0
	d.modulate = Color.WHITE
	d.visible = true


## The word, square to the wall and the right way up.
func stamp_mark(pos: Vector3, normal: Vector3, size: float, approved := false, glow := 0.5) -> void:
	var up := Vector3.UP
	if absf(normal.y) > 0.9:
		var cam := get_viewport().get_camera_3d()
		up = -cam.global_basis.z if cam else Vector3.FORWARD
	var right := up.cross(normal).normalized()
	var fwd := right.cross(normal).normalized()
	var d := _decals[_decal_i]
	_decal_i = (_decal_i + 1) % _decals.size()
	d.texture_albedo = _tex["approved" if approved else "denied"]
	d.texture_emission = _tex["approved_e" if approved else "denied_e"]
	d.emission_energy = glow
	d.size = Vector3(size, 0.5, size)
	d.global_transform = Transform3D(Basis(right, normal, fwd).rotated(normal, randf_range(-0.14, 0.14)), pos + normal * 0.02)
	d.modulate = Color.WHITE
	d.visible = true


## Marks share one big texture, and adding to it means drawing it all again. These stay in it for good.
func keep_textures() -> void:
	for n: String in _tex:
		var d := Decal.new()
		d.texture_albedo = _tex[n]
		d.visible = false
		_root.add_child(d)


## Put everything away, as it was before the first shot.
func wipe() -> void:
	shake = 0.0
	kick = Vector2.ZERO
	for d in _decals:
		d.visible = false
	for t: Dictionary in _tracers + _rings:
		t.m.visible = false
		t.t = t.life
	for l: Dictionary in _lights:
		l.l.visible = false
		l.t = l.life
	for set: Array in _pools.values():
		for p: GPUParticles3D in set:
			p.restart()
			p.emitting = false


## What a hit looks like on each kind of surface.
func impact(pos: Vector3, normal: Vector3, kind: String, big := false) -> void:
	match kind:
		"metal":
			burst("spark", pos, normal, 1.3 if big else 0.8)
			if randf() < 0.25:
				Sfx.at("rivet_ricochet", pos, -6.0)
		"paper", "enemy_paper":
			burst("paper", pos, normal)
		"wood", "stone", "soft":
			burst("dust", pos, normal, 1.2 if big else 0.7)
			if kind == "stone":
				burst("spark", pos, normal, 0.45)
		"glass":
			burst("spark", pos, normal, 0.6)
	if kind != "glass":
		decal("hole", pos, normal, 0.16 if big else 0.09)
	Sfx.at("impact_" + (kind if kind in ["metal", "stone", "paper", "wood", "soft", "glass"] else "stone"), pos)


func tracer(a: Vector3, b: Vector3, col := Color(1.0, 0.85, 0.6), width := 0.03, life := 0.07) -> void:
	if _root == null or not is_instance_valid(_root) or a.distance_to(b) < 0.3:
		return
	var t: Dictionary = _tracers[_tracer_i]
	_tracer_i = (_tracer_i + 1) % _tracers.size()
	t.a = a
	t.b = b
	t.w = width
	t.t = 0.0
	t.life = life
	_busy = maxf(_busy, life)
	t.m.visible = true
	t.m.set_instance_shader_parameter("tone", col)
	_aim_tracer(t)


func _aim_tracer(t: Dictionary) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var y: Vector3 = t.b - t.a
	var mid: Vector3 = (t.a + t.b) * 0.5
	var to := cam.global_position - mid
	var x = y.cross(to).normalized() * t.w
	var z = x.cross(y).normalized()
	t.m.global_transform = Transform3D(Basis(x, y, z), mid)


func ring(pos: Vector3, normal: Vector3, radius: float, col := Color(1, 0.75, 0.5), life := 0.35) -> void:
	if _root == null or not is_instance_valid(_root):
		return
	var r: Dictionary = _rings[_ring_i]
	_ring_i = (_ring_i + 1) % _rings.size()
	r.r = radius
	r.t = 0.0
	r.life = life
	_busy = maxf(_busy, life)
	r.m.visible = true
	r.m.set_instance_shader_parameter("tone", col)
	var b := _facing(normal)
	r["b"] = Basis(b.x, b.z, -b.y)
	r["p"] = pos


func flash(pos: Vector3, col: Color, energy: float, radius: float, life: float) -> void:
	if _root == null or not is_instance_valid(_root):
		return
	var l: Dictionary = _lights[_light_i]
	_light_i = (_light_i + 1) % _lights.size()
	l.l.global_position = pos
	l.l.light_color = col
	l.l.omni_range = radius
	l.e = energy
	l.t = 0.0
	l.life = life
	_busy = maxf(_busy, life)
	l.l.light_energy = energy
	l.l.visible = true


func explosion(pos: Vector3, radius: float, normal := Vector3.UP) -> void:
	var k := radius / 4.0
	burst("fire", pos, normal, k)
	burst("smoke", pos + normal * 0.4, normal, k)
	burst("spark_red", pos, normal, k * 1.4)
	burst("paper_burn", pos, normal, k)
	flash(pos + normal * 0.5, Color("ff9a48"), 16.0, radius * 3.2, 0.45)
	ring(pos + normal * 0.06, normal, radius * 1.15)
	decal("scorch", pos, normal, radius * 0.9)
	Sfx.at("explosion", pos, 3.0, 1.0, 1.6)
	jolt(pos, 0.9 * k, radius * 4.0)


## Shake that depends on how close you were.
func jolt(pos: Vector3, amount: float, reach := 14.0) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam:
		var d := cam.global_position.distance_to(pos)
		shake = minf(shake + amount * clampf(1.0 - d / reach, 0.0, 1.0), 1.4)


## Turns a piece of a model into something that falls. Takes the node away from its parent.
func chunk(piece: Node3D, vel: Vector3, spin: float, keep := 9.0) -> void:
	if _root == null or not is_instance_valid(_root):
		piece.queue_free()
		return
	var xf := piece.global_transform
	var box := AABB()
	var first := true
	var meshes := _meshes(piece)
	for mi: MeshInstance3D in meshes:
		if mi.mesh:
			# Restored limbs and loose props can still have the default room
			# layer. Moving debris uses actor lighting and never takes decals.
			mi.layers = 1 << 16
			var a := (xf.affine_inverse() * mi.global_transform) * mi.mesh.get_aabb()
			box = a if first else box.merge(a)
			first = false
	if first:
		piece.queue_free()
		return
	var rb := Debris.new()
	rb.meshes = meshes
	rb.collision_layer = 16
	rb.collision_mask = 1
	rb.mass = clampf(box.get_volume() * 90.0, 0.4, 40.0)
	rb.continuous_cd = false
	var pm := PhysicsMaterial.new()
	pm.friction = 0.9
	pm.bounce = 0.15
	rb.physics_material_override = pm
	var sh := BoxShape3D.new()
	sh.size = (box.size * 0.8).max(Vector3.ONE * 0.05)
	var cs := CollisionShape3D.new()
	cs.shape = sh
	cs.position = box.get_center()
	rb.add_child(cs)
	_root.add_child(rb)
	rb.global_transform = Transform3D(xf.basis.orthonormalized(), xf.origin)
	piece.get_parent().remove_child(piece)
	rb.add_child(piece)
	piece.transform = Transform3D(Basis.from_scale(xf.basis.get_scale()), Vector3.ZERO)
	rb.linear_velocity = vel
	rb.angular_velocity = Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * spin
	rb.remaining = keep * randf_range(0.8, 1.2)
	_chunks.append(rb)
	if _chunks.size() > (48 if Game.is_web() else CHUNKS):
		var old: RigidBody3D = _chunks.pop_front()
		if is_instance_valid(old):
			old.queue_free()


static func _meshes(n: Node) -> Array:
	var out := []
	if n is MeshInstance3D:
		out.append(n)
	out.append_array(n.find_children("*", "MeshInstance3D", true, false))
	return out


func _process(dt: float) -> void:
	shake = maxf(shake - dt * 2.2 * maxf(shake, 0.35), 0.0)
	if _root == null or not is_instance_valid(_root):
		return
	# Nothing in the air: most of the time, and no reason to ask seventy things whether they are there.
	if _busy > -0.1:
		_busy -= dt
		_fade(dt)
	for i in range(_chunks.size() - 1, -1, -1):
		var c := _chunks[i]
		if not is_instance_valid(c):
			_chunks.remove_at(i)
			continue
		c.remaining -= dt
		if c.remaining <= 0.0:
			_chunks.remove_at(i)
			c.queue_free()
		elif c.remaining < 1.0:
			for mi: MeshInstance3D in c.meshes:
				if not c.fading:
					Mats.set_dissolve(mi, true)
				mi.set_instance_shader_parameter("dissolve", 1.0 - c.remaining)
			c.fading = true


## Streaks, rings and flashes, on their way out.
func _fade(dt: float) -> void:
	for t: Dictionary in _tracers:
		if t.m.visible:
			t.t += dt
			if t.t >= t.life:
				t.m.visible = false
			else:
				t.m.set_instance_shader_parameter("fade", 1.0 - t.t / t.life)
				_aim_tracer(t)
	for r: Dictionary in _rings:
		if r.m.visible:
			r.t += dt
			var k: float = r.t / r.life
			if k >= 1.0:
				r.m.visible = false
			else:
				var s: float = r.r * (1.0 - pow(1.0 - k, 3.0))
				r.m.global_transform = Transform3D(r.b * s, r.p)
				r.m.set_instance_shader_parameter("fade", (1.0 - k) * 0.8)
	for l: Dictionary in _lights:
		if l.l.visible:
			l.t += dt
			var k: float = l.t / l.life
			if k >= 1.0:
				l.l.visible = false
			else:
				l.l.light_energy = l.e * (1.0 - k) * (1.0 - k)
