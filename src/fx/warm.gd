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
static var _web_warmed_ember := false
static var _web_warmed_water := false
static var _web_warmed_ground := false


## WebGL 2 shader warm-up: pre-compiles gameplay shader/geometry/lighting
## permutations once per session behind the loading screen in parallel
## submission batches so KHR_parallel_shader_compile compiles programs
## concurrently across GPU worker threads, avoiding ANGLE D3D11 stalls.
## Chapter-specific shaders (ember, water, ground) are warmed lazily on the
## first chapter that uses them so Chapter I cold load stays minimal.
static func _run_web(level: Level, step: Callable) -> void:
	var need_ember := Game.chapter >= 1 and not _web_warmed_ember
	var need_water := not level.waters.is_empty() and not _web_warmed_water
	var need_ground := Game.chapter == 4 and not _web_warmed_ground
	if _web_warmed and not need_ember and not need_water and not need_ground:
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
	var box_mesh := BoxMesh.new()
	box_mesh.size = Vector3.ONE * 0.08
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

	# Temporarily hide level lamps so real room OmniLights do not bleed into isolated warm-up zones.
	var hidden_lights: Array[Light3D] = []
	for list: Array in level.lamps.values():
		for l: Lamp in list:
			if is_instance_valid(l):
				if l.light and l.light.visible:
					l.light.visible = false
					hidden_lights.append(l.light)
				if l.twin and l.twin.visible:
					l.twin.visible = false
					hidden_lights.append(l.twin)

	# Place all samples at d=1.45..1.65 m so they sit in front of Chapter I's office north wall (2.71 m).
	# Four strictly non-overlapping light zones cover Spot-only (DISABLE_LIGHT_OMNI),
	# unshadowed Spot+Omni (BASE_PASS), shadowed Spot+Omni, and Omni-only (DISABLE_LIGHT_SPOT).
	var warm_mask := (1 << 15) | (1 << 16) | (1 << 17) | (1 << 18)
	var add_spot := func(pos: Vector3, target: Vector3, rng: float, angle: float, shadow: bool) -> SpotLight3D:
		var s := SpotLight3D.new()
		s.shadow_enabled = shadow
		s.spot_range = rng
		s.spot_angle = angle
		s.light_cull_mask = warm_mask
		root.add_child(s)
		s.global_position = pos
		s.look_at(target, Vector3.UP)
		return s
	var add_omni := func(pos: Vector3, rng: float, shadow: bool) -> OmniLight3D:
		var o := OmniLight3D.new()
		o.shadow_enabled = shadow
		o.omni_range = rng
		o.light_cull_mask = warm_mask
		root.add_child(o)
		o.global_position = pos
		return o

	# Zone A (left, x=-0.60, d=1.65): Spot-only (DISABLE_LIGHT_OMNI)
	add_spot.call(put.call(-0.60, 0.65, 1.15), put.call(-0.60, 0.0, 1.65), 1.5, 22.0, false)
	add_spot.call(put.call(-0.60, 0.65, 1.25), put.call(-0.60, 0.0, 1.65), 1.5, 22.0, true)
	# Zone B1 (upper-center, x=+0.10, y=+0.20, d=1.65): Unshadowed Spot + Unshadowed Omni ONLY
	add_spot.call(put.call(0.10, 0.75, 1.25), put.call(0.10, 0.20, 1.65), 1.0, 18.0, false)
	add_omni.call(put.call(0.10, 0.25, 1.55), 0.35, false)
	# Zone B2 (right, x=+0.65, y=-0.02, d=1.65): Spot + Shadowed Omni
	add_spot.call(put.call(0.65, 0.65, 1.15), put.call(0.65, 0.0, 1.65), 1.5, 22.0, false)
	add_omni.call(put.call(0.65, 0.05, 1.55), 0.45, true)
	# Zone C (bottom-center, x=-0.15, y=-0.40, d=1.65): Omni-only (DISABLE_LIGHT_SPOT)
	add_omni.call(put.call(-0.15, -0.32, 1.55), 0.30, false)

	var warm_chapter_extras := func() -> void:
		var x := 0.60
		if need_ember:
			add_sample.call(box_mesh, Mats.get_mat("char", ""), put.call(x, 0.14, 1.65), 1 << 16, false)
			x += 0.07
			_web_warmed_ember = true
		if need_water and ResourceLoader.exists("res://src/shaders/water.gdshader"):
			var sm_w := ShaderMaterial.new()
			sm_w.shader = load("res://src/shaders/water.gdshader")
			add_sample.call(box_mesh, sm_w, put.call(x, 0.14, 1.65), 1 << 16, false)
			x += 0.07
			_web_warmed_water = true
		if need_ground and ResourceLoader.exists("res://src/shaders/ground.gdshader"):
			var sm_g := ShaderMaterial.new()
			sm_g.shader = load("res://src/shaders/ground.gdshader")
			add_sample.call(box_mesh, sm_g, put.call(x, 0.14, 1.65), 1 << 16, false)
			_web_warmed_ground = true

	var tasks: Array[Callable] = []
	var wait_frames: Array[int] = []
	if not _web_warmed:
		Fx.keep_textures()
		tasks = [
			# Batch 1: world surface (A, B1, B2), skinned rig, dissolve/cut/view, and viewmodel glass (A & B2).
			func() -> void:
				add_sample.call(box_mesh, Mats.get_mat("drywall", ""), put.call(-0.60, 0.12, 1.65), 1 << 16, true)
				add_sample.call(box_mesh, Mats.get_mat("drywall", ""), put.call(0.06, 0.20, 1.65), 1 << 16, false)
				add_sample.call(box_mesh, Mats.get_mat("drywall", ""), put.call(0.65, 0.12, 1.65), 1 << 16, true)
				var r := Rig.new(Mats.model("enemies/returned_mail", "local"))
				root.add_child(r)
				r.scale = Vector3.ONE * 0.14
				r.global_position = put.call(0.68, -0.04, 1.65)
				r.param("glow", Vector4(1, 0.8, 0.2, 1))
				r.param("hit_flash", 0.4)
				add_sample.call(box_mesh, Mats.get_mat("steel_dark", "dissolve"), put.call(0.58, 0.10, 1.65), 1 << 16, true, {"dissolve": 0.35})
				add_sample.call(box_mesh, Mats.get_mat("grate", ""), put.call(0.58, -0.02, 1.65), 1 << 16, true)
				add_sample.call(box_mesh, Mats.get_mat("gunmetal", "view"), put.call(-0.56, 0.06, 1.45), 1 << 17, false)
				add_sample.call(box_mesh, Mats.get_mat("gunmetal", "view"), put.call(0.60, 0.06, 1.45), 1 << 17, false)
				add_sample.call(box_mesh, Mats.get_mat("glass_red", "view"), put.call(-0.62, -0.05, 1.45), 1 << 17, false)
				add_sample.call(box_mesh, Mats.get_mat("glass_red", "view"), put.call(0.68, -0.05, 1.45), 1 << 17, false),
			# Batch 2: glass (A, B1), decal-receiving meshes (layer 1<<15 in A, B2, C), 2 Label3Ds (B1), orb, chapter extras.
			func() -> void:
				add_sample.call(box_mesh, Mats.get_mat("glass", ""), put.call(-0.62, -0.02, 1.65), 1 << 16, false)
				add_sample.call(box_mesh, Mats.get_mat("glass", ""), put.call(0.15, 0.20, 1.65), 1 << 16, false)
				var decal_nrm := from.basis.z
				var dp_a: Vector3 = put.call(-0.60, -0.18, 1.65)
				add_sample.call(box_mesh, Mats.get_mat("concrete", ""), dp_a, 1 << 15, false)
				add_sample.call(box_mesh, Mats.get_mat("glass", ""), put.call(-0.53, -0.18, 1.65), 1 << 15, false)
				Fx.decal("denied", dp_a, decal_nrm, 0.25, 0.0, 0.5)
				var dp_b2: Vector3 = put.call(0.65, -0.16, 1.65)
				add_sample.call(box_mesh, Mats.get_mat("concrete", ""), dp_b2, 1 << 15, false)
				Fx.decal("hole", dp_b2, decal_nrm, 0.25, 0.0, 0.0)
				var dp_c: Vector3 = put.call(-0.15, -0.40, 1.65)
				add_sample.call(box_mesh, Mats.get_mat("concrete", ""), dp_c, 1 << 15, false)
				Fx.decal("hole", dp_c, decal_nrm, 0.25, 0.0, 0.0)
				var add_lbl := func(pos: Vector3, shaded: bool) -> void:
					var lbl := Label3D.new()
					lbl.text = "W"
					lbl.font = load("res://assets/fonts/Inter.woff2")
					lbl.font_size = 32
					lbl.pixel_size = 0.002
					lbl.outline_size = 0
					lbl.shaded = shaded
					lbl.double_sided = false
					lbl.alpha_cut = Label3D.ALPHA_CUT_DISABLED
					lbl.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
					lbl.layers = 1 << 16
					lbl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
					root.add_child(lbl)
					lbl.global_position = pos
				add_lbl.call(put.call(0.05, 0.26, 1.65), true)
				add_lbl.call(put.call(0.15, 0.26, 1.65), false)
				if ResourceLoader.exists("res://src/shaders/orb.gdshader"):
					var sm := ShaderMaterial.new()
					sm.shader = load("res://src/shaders/orb.gdshader")
					add_sample.call(box_mesh, sm, put.call(0.56, 0.14, 1.65), 1 << 16, false)
				warm_chapter_extras.call(),
			# Batch 3: FX particles & combat effects (Zone B2, layer 1<<18).
			# Wait 4 frames so fixed_fps=30 GPUParticles3D executes both init and process TF shaders.
			func() -> void:
				Fx.burst("spark", put.call(0.58, 0.06, 1.65), Vector3.UP, 0.4)
				Fx.burst("dust", put.call(0.62, 0.06, 1.65), Vector3.UP, 0.4)
				Fx.burst("paper", put.call(0.65, 0.06, 1.65), Vector3.UP, 0.4)
				Fx.burst("smoke", put.call(0.68, 0.06, 1.65), Vector3.UP, 0.4)
				Fx.burst("glass", put.call(0.72, 0.06, 1.65), Vector3.UP, 0.4)
				Fx.tracer(put.call(0.56, 0.02, 1.65), put.call(0.74, 0.02, 1.65), Color.WHITE, 0.03, 1.0)
				Fx.ring(put.call(0.65, 0.02, 1.65), Vector3.UP, 0.22, Color.WHITE, 1.0)
				Fx.flash(put.call(0.65, 0.10, 1.65), Color.WHITE, 0.8, 0.8, 1.0),
		]
		wait_frames = [1, 1, 4]
	else:
		tasks = [warm_chapter_extras]
		wait_frames = [1]

	var total := tasks.size()
	for i in total:
		tasks[i].call()
		for _f in wait_frames[i]:
			await tree.process_frame
		if step.is_valid():
			step.call(float(i + 1) / float(total))
	_web_warmed = true
	for hl in hidden_lights:
		if is_instance_valid(hl):
			hl.visible = true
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
