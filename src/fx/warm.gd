class_name Warm
## Draws one of everything behind the loading screen. The first time a graphics chip meets a new
## effect it stops to work out how to draw it, for up to a second. Better here than in a fight.

static func run(level: Level, frames := 6, step := Callable()) -> void:
	if Game.is_web():
		await _run_web(level, step)
		return
	var p: Player = level.player
	var tree := level.get_tree()
	var bus := AudioServer.get_bus_index("Effects")
	AudioServer.set_bus_mute(bus, true)
	Sfx.fetch()
	var root := Node3D.new()
	root.process_mode = Node.PROCESS_MODE_ALWAYS
	level.add_child(root)
	var from := p.cam.global_transform
	var put := func(x: float, y: float, d: float) -> Vector3: return from.origin - from.basis.z * d + from.basis.x * x + from.basis.y * y
	# Enemies, whole and glowing, in a row.
	var i := 0
	for n in ResourceLoader.list_directory("res://assets/models/enemies"):
		if not n.ends_with(".glb") or (n.begins_with("uninsurable") and Game.chapter != 4):
			continue
		var r := Rig.new(Mats.model("enemies/" + n.get_basename(), "local"))
		root.add_child(r)
		r.global_position = put.call(-3.2 + (i % 5) * 1.6, -1.4, 3.6 + (i / 5) * 1.2)
		r.param("glow", Vector4(1, 0.8, 0.2, 1))
		r.param("hit_flash", 0.4)
		i += 1
	# Every weapon, held.
	p.arms.fetch(true)
	# Everything that bursts, marks, streaks or flashes.
	var fx: Node3D = Fx._root
	var was := fx.process_mode
	fx.process_mode = Node.PROCESS_MODE_ALWAYS
	Fx.keep_textures()
	i = 0
	for n: String in Fx._pools:
		Fx.burst(n, put.call(-2.0 + i * 0.45, 0.3, 3.0), Vector3.UP, 0.5)
		i += 1
	var floor_ := level.near_floor(put.call(0.0, 0.0, 2.5))
	i = 0
	for n: String in Fx._tex:
		if not n.ends_with("_e"):
			Fx.decal(n, floor_ + from.basis.x * (i * 0.3 - 1.0), Vector3.UP, 0.5, INF, 1.0 if Fx._tex.has(n + "_e") else 0.0)
			i += 1
	Fx.tracer(put.call(-1.0, 0.0, 3.0), put.call(1.0, 0.0, 3.0), Color.WHITE, 0.05, 1.0)
	Fx.ring(put.call(0.0, 0.0, 3.0), Vector3.UP, 1.0, Color.WHITE, 1.0)
	Fx.flash(put.call(0.0, 0.5, 3.0), Color.WHITE, 1.0, 4.0, 1.0)
	i = 0
	var strays: Array[Node] = []
	for look: String in Projectile.LOOKS:
		strays.append(Projectile.launch(null, look, put.call(-1.6 + i * 0.4, 0.8, 3.0), Vector3.FORWARD * 0.01, 0.0))
		i += 1
	strays.append(Hazard.wave(null, floor_, 1.0, 0.0))
	strays.append(Hazard.pool(null, floor_, 1.0, 1.0, 0.0))
	strays.append(Hazard.mark(null, floor_, 1.0, 1.0))
	var had := level.get_children()
	Mote.spill(put.call(0.0, 0.0, 3.0), 2, 0.0)
	for n in level.get_children():
		if not n in had:
			strays.append(n)
	# Whatever breaks in this chapter: its pieces, what is left standing, and loose glass. Small and close together.
	var bits: Array[Node3D] = []
	var seen := {}
	for k in level.breakables:
		if seen.has(k.what):
			continue
		seen[k.what] = true
		for path: String in k.parts():
			bits.append(Mats.model(path, "local"))
	for m in Fx.shards():
		var one := MeshInstance3D.new()
		one.mesh = m
		bits.append(one)
	for holder: Node3D in level.b._stumps.values():
		bits.append(holder.duplicate())
	i = 0
	for n in bits:
		root.add_child(n)
		n.scale = Vector3.ONE * 0.16
		n.global_position = put.call(-2.2 + (i % 12) * 0.4, -0.9 + (i / 12) * 0.5, 3.4)
		for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false) + ([n] if n is MeshInstance3D else []):
			mi.layers = 1 << 16
		i += 1
	for k in frames:
		await tree.process_frame
	for n in strays:
		if is_instance_valid(n):
			n.queue_free()
	root.queue_free()
	p.arms.fetch(false)
	Fx.wipe()
	fx.process_mode = was
	AudioServer.set_bus_mute(bus, false)
	await tree.process_frame


static var _web_warmed := false


## WebGL 2 shader warm-up: pre-compiles all gameplay shader/geometry/lighting
## permutations (including MultiMesh, Skeleton3D, shadow, glass, decals, and FX)
## once per session behind the loading screen in 3 parallel submission batches
## so KHR_parallel_shader_compile compiles programs concurrently across GPU worker
## threads, avoiding ANGLE D3D11 linkProgram stalls during gameplay.
static func _run_web(level: Level, step: Callable) -> void:
	if _web_warmed:
		if step.is_valid():
			step.call(1.0)
		return
	var p: Player = level.player
	var tree := level.get_tree()
	var bus := AudioServer.get_bus_index("Effects")
	AudioServer.set_bus_mute(bus, true)
	var root := Node3D.new()
	root.process_mode = Node.PROCESS_MODE_ALWAYS
	level.add_child(root)
	var from := p.cam.global_transform
	var put := func(x: float, y: float, d: float) -> Vector3: return from.origin - from.basis.z * d + from.basis.x * x + from.basis.y * y
	var fx: Node3D = Fx._root
	var was := fx.process_mode
	fx.process_mode = Node.PROCESS_MODE_ALWAYS
	Fx.keep_textures()
	# Temporary SpotLight3D (with shadow) + OmniLight3D so shadow-pass and lit-pass shader permutations compile upfront.
	var sl := SpotLight3D.new()
	sl.shadow_enabled = true
	sl.spot_range = 8.0
	sl.spot_angle = 55.0
	sl.light_cull_mask = 1 << 16
	root.add_child(sl)
	sl.global_transform = Transform3D(from.basis, put.call(0.0, 1.4, 1.0))
	sl.look_at(put.call(0.0, 0.0, 3.0), Vector3.UP)
	var sl2 := SpotLight3D.new()
	sl2.shadow_enabled = false
	sl2.spot_range = 8.0
	sl2.spot_angle = 55.0
	sl2.light_cull_mask = 1 << 16
	root.add_child(sl2)
	sl2.global_transform = Transform3D(from.basis, put.call(-0.7, 1.3, 1.4))
	sl2.look_at(put.call(0.0, 0.0, 3.0), Vector3.UP)
	var ol := OmniLight3D.new()
	ol.omni_range = 6.0
	ol.light_cull_mask = 1 << 16
	root.add_child(ol)
	ol.global_position = put.call(0.6, 0.8, 2.2)

	var box_mesh := BoxMesh.new()
	box_mesh.size = Vector3.ONE * 0.16
	var add_sample := func(mesh: Mesh, mat: Material, pos: Vector3, layer_bit: int, shadow := true, inst_params := {}) -> MeshInstance3D:
		var mi := MeshInstance3D.new()
		mi.mesh = mesh
		mi.material_override = mat
		mi.layers = layer_bit
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for pk: String in inst_params:
			mi.set_instance_shader_parameter(pk, inst_params[pk])
		root.add_child(mi)
		mi.global_position = pos
		return mi

	var tasks: Array[Callable] = [
		# Batch 1: world, instancing, skinned rig, lit variants.
		func() -> void:
			add_sample.call(box_mesh, Mats.get_mat("drywall", ""), put.call(-0.7, 0.2, 3.0), 1 << 16, true)
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			var mm_mesh := BoxMesh.new()
			mm_mesh.size = Vector3.ONE * 0.14
			mm_mesh.material = Mats.get_mat("paint_grey", "")
			mm.mesh = mm_mesh
			mm.instance_count = 2
			mm.set_instance_transform(0, Transform3D(Basis.IDENTITY, Vector3(-0.12, 0, 0)))
			mm.set_instance_transform(1, Transform3D(Basis.IDENTITY, Vector3(0.12, 0, 0)))
			var mmi := MultiMeshInstance3D.new()
			mmi.multimesh = mm
			mmi.layers = 1 << 16
			mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
			root.add_child(mmi)
			mmi.global_position = put.call(-0.35, 0.2, 3.0)
			var r := Rig.new(Mats.model("enemies/returned_mail", "local"))
			root.add_child(r)
			r.scale = Vector3.ONE * 0.25
			r.global_position = put.call(0.0, -0.2, 3.2)
			r.param("glow", Vector4(1, 0.8, 0.2, 1))
			r.param("hit_flash", 0.4)
			add_sample.call(box_mesh, Mats.get_mat("steel_dark", "local"), put.call(0.35, 0.2, 3.0), 1 << 16, true, {"glow": Vector4(1, 0.8, 0.2, 1), "hit_flash": 0.4})
			add_sample.call(box_mesh, Mats.get_mat("steel_dark", "dissolve"), put.call(0.7, 0.2, 3.0), 1 << 16, true, {"dissolve": 0.35})
			add_sample.call(box_mesh, Mats.get_mat("grate", ""), put.call(-0.5, -0.2, 3.0), 1 << 16, true)
			add_sample.call(box_mesh, Mats.get_mat("char", ""), put.call(-0.2, -0.2, 3.0), 1 << 16, false)
			add_sample.call(box_mesh, Mats.get_mat("gunmetal", "view"), put.call(0.4, 0.0, 2.2), 1 << 17, false),
		# Batch 2: transparents, UI, chapter shaders, decals.
		# glass_dirty omitted: Mats._glass() only changes albedo_color/roughness uniforms vs glass (same shader permutation).
		func() -> void:
			add_sample.call(box_mesh, Mats.get_mat("glass", ""), put.call(0.15, -0.2, 2.8), 1 << 16, false)
			add_sample.call(box_mesh, Mats.get_mat("glass_broken", ""), put.call(0.65, -0.2, 2.8), 1 << 16, false)
			var lbl := Label3D.new()
			lbl.text = "W"
			lbl.font = load("res://assets/fonts/Inter.woff2")
			lbl.font_size = 32
			lbl.pixel_size = 0.002
			lbl.layers = 1 << 16
			lbl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(lbl)
			lbl.global_position = put.call(0.0, 0.45, 2.8)
			var paths: Array[String] = ["res://src/shaders/orb.gdshader"]
			if not level.waters.is_empty():
				paths.append("res://src/shaders/water.gdshader")
			if Game.chapter == 4:
				paths.append("res://src/shaders/ground.gdshader")
			var x := -0.4
			for path: String in paths:
				if ResourceLoader.exists(path):
					var sm := ShaderMaterial.new()
					sm.shader = load(path)
					add_sample.call(box_mesh, sm, put.call(x, -0.45, 3.0), 1 << 16, false)
					x += 0.4
			var floor_q := BoxMesh.new()
			floor_q.size = Vector3(1.2, 0.04, 0.6)
			add_sample.call(floor_q, Mats.get_mat("concrete", ""), put.call(0.0, -0.65, 3.0), 1 << 16, false)
			Fx.decal("hole", put.call(-0.25, -0.63, 3.0), Vector3.UP, 0.35, 0.0, 0.0)
			Fx.decal("denied", put.call(0.25, -0.63, 3.0), Vector3.UP, 0.35, 0.0, 0.5),
		# Batch 3: FX particles & combat effects.
		func() -> void:
			Fx.burst("spark", put.call(-0.6, 0.5, 3.0), Vector3.UP, 0.5)
			Fx.burst("dust", put.call(-0.3, 0.5, 3.0), Vector3.UP, 0.5)
			Fx.burst("paper", put.call(0.0, 0.5, 3.0), Vector3.UP, 0.5)
			Fx.burst("smoke", put.call(0.3, 0.5, 3.0), Vector3.UP, 0.5)
			Fx.burst("glass", put.call(0.6, 0.5, 3.0), Vector3.UP, 0.5)
			Fx.tracer(put.call(-0.6, 0.0, 3.0), put.call(0.6, 0.0, 3.0), Color.WHITE, 0.05, 1.0)
			Fx.ring(put.call(0.0, 0.0, 3.0), Vector3.UP, 0.6, Color.WHITE, 1.0)
			Fx.flash(put.call(0.0, 0.4, 3.0), Color.WHITE, 1.0, 4.0, 1.0),
	]
	var total := tasks.size()
	for i in total:
		tasks[i].call()
		await tree.process_frame
		if step.is_valid():
			step.call(float(i + 1) / float(total))
	_web_warmed = true
	root.queue_free()
	Fx.wipe()
	fx.process_mode = was
	AudioServer.set_bus_mute(bus, false)
	await tree.process_frame


## Looks into every room, so nothing in the chapter is being drawn for the first time once you are
## walking, and finds out how hard the heaviest one is. Returns milliseconds on the graphics chip.
static func survey(level: Level, step: Callable) -> void:
	if DisplayServer.get_name() == "headless" or Game.is_web():
		if step.is_valid():
			step.call(1.0)
		return
	var tree := level.get_tree()
	var vp := level.get_viewport().get_viewport_rid()
	var been := level.visited.duplicate()
	var was_lean: bool = Game.lean
	var cam := Camera3D.new()
	cam.fov = level.player.cam.fov
	cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	level.add_child(cam)
	var before := level.get_viewport().get_camera_3d()
	cam.make_current()
	var cost := []
	var look := func(r: Builder.Room, frames: int) -> float:
		var c := r.aabb.get_center()
		var half := r.aabb.size * 0.5
		var at := Vector3(c.x - half.x * 0.7, r.y + 1.65, c.y - half.y * 0.7)
		if level.b.room_at(at) != r:
			at = Vector3(c.x, r.y + 1.65, c.y)
		cam.look_at_from_position(at, Vector3(c.x + half.x * 0.6, r.y + 1.5, c.y + half.y * 0.6 + 0.01))
		level._cull(true)
		for list: Array in level.lamps.values():
			for l: Lamp in list:
				l._process(0.016)
		var ms := 1000.0
		for i in frames:
			await tree.process_frame
			if i >= frames - (3 if frames < 9 else 7):
				ms = minf(ms, RenderingServer.viewport_get_measured_render_time_gpu(vp))
		return ms
	var web := Game.is_web()
	for r in level.b.order:
		cost.append([await look.call(r, 1 if web else 5), r])
		step.call(float(cost.size()) / level.b.order.size())
	if web:
		level.visited = been
		before.make_current()
		cam.queue_free()
		level._cull(true)
		return
	cost.sort_custom(func(a: Array, z: Array) -> bool: return a[0] > z[0])
	# One freak room should not blur the rest, so go by the second heaviest.
	var worst: Array = cost[mini(1, cost.size() - 1)]
	if Game.settings.hold_60:
		# Give up as little as will do: first the extras, and only then the sharpness of the picture.
		var said := []
		Game.try_detail(1.0, false)
		var full: float = await look.call(worst[1], 14)
		said.append("%.1f with everything" % full)
		if full > Game.EMPTY_MS:
			Game.try_detail(1.0, true)
			full = await look.call(worst[1], 14)
			said.append("%.1f lean" % full)
		if full > Game.EMPTY_MS:
			# The same room at two sizes says what the pixels cost, and whether fewer of them would help.
			Game.try_detail(0.5, true)
			var half_: float = await look.call(worst[1], 14)
			said.append("%.1f lean at half detail" % half_)
			Game.pixel_ms = maxf(full - half_, 0.0) * 2.0
			# Decide from the full picture, or a small gain would be taken for "half is needed".
			Game.settings.detail = 1.0
			Game.gpu_ms = full
			Game.fit(Game.EMPTY_MS)
			Game.try_detail(Game.settings.detail, true)
		if Game.bot:
			print("  %s: %s ms" % [worst[1].id, ", ".join(said)])
	if Game.lean != was_lean:
		for r in level.b.order:
			await look.call(r, 2)
	level.visited = been
	before.make_current()
	cam.queue_free()
	level._cull(true)
	if Game.bot:
		print("  heaviest rooms %s   detail now %.2f%s" % [cost.slice(0, 3).map(func(q: Array) -> String: return "%s %.1f ms" % [q[1].id, q[0]]), Game.settings.detail, ", lean" if Game.lean else ""])
