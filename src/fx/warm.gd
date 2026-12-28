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
	# The first fading debris otherwise loads a new shader mid-fight. Draw it
	# on the actor layer alongside the opaque samples, behind the loading screen.
	var fading := MeshInstance3D.new()
	fading.mesh = BoxMesh.new()
	fading.material_override = Mats.get_mat("steel_dark", "dissolve")
	fading.layers = 1 << 16
	fading.scale = Vector3.ONE * 0.1
	root.add_child(fading)
	fading.global_position = put.call(0.0, 0.25, 1.5)
	fading.set_instance_shader_parameter("dissolve", 0.4)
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
static var _web_warmed_water := false
static var _web_warmed_ground := false
static var _web_warmed_poses := false
# Keep the warmed shader alive after the sample mesh is freed. Otherwise the
# first projectile or hazard in a fight will compile the same program again.
static var _web_shaders := {}


static func _web_shader(path: String) -> Shader:
	if not _web_shaders.has(path):
		_web_shaders[path] = load(path)
	return _web_shaders[path]


## On single-threaded Web even one uncached rig can take several frames to
## build. Only prepare this chapter's pickups and reinforcements during load.
static func _prepare_web_assets(level: Level) -> void:
	Sfx.fetch()
	Fx.keep_textures()
	if Game.chapter == 2:
		# Execution rewards aren't necessarily placed in the level. Cache the
		# same dressed meshes Pickup uses without spawning a pickup or rolling RNG.
		for drop: String in Level.MERCY_DROPS.values():
			Mats.reserve(Mats.model("pickups/" + drop, "local"))
		Mats.reserve(Mats.model(Projectile.LOOKS.canister.model, "local"))
		# The intact desk and its contents use static materials. The loose
		# versions need local coordinates when the support breaks.
		Mats.reserve(Mats.model("props/desk_phone", "local"))
		for support in level.breakables:
			for rider: Variant in support.riders:
				if is_instance_valid(rider) and not rider is Breakable and rider.has_meta("prop"):
					Mats.reserve(Mats.model("props/" + str(rider.get_meta("prop")), "local"))
	for pickup in level.pickups:
		if is_instance_valid(pickup) and Arsenal.DEFS.has(pickup.what):
			level.player.arms.fetch_one(pickup.what)
	# Level._pieces already prepared breakables and shards. Enemies placed
	# by story() have also compiled their rigs.
	var types := {}
	for arena: Dictionary in level.arenas.values():
		for wave: Array in arena.waves:
			for spawn: Array in wave:
				types[spawn[0]] = true
	if Game.chapter == 3:
		types["director"] = true
	for placed in level.enemies:
		if is_instance_valid(placed):
			types.erase(placed.kind)
	for kind: String in types:
		level.prepare_foe(kind)


static func _run_web(level: Level, step: Callable) -> void:
	_prepare_web_assets(level)
	var need_water := not level.waters.is_empty() and not _web_warmed_water
	var need_ground := Game.chapter >= 1 and not _web_warmed_ground
	var need_poses := Game.chapter == 2 and not _web_warmed_poses
	if _web_warmed and not need_water and not need_ground and not need_poses:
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
	box_mesh.size = Vector3.ONE * 0.04
	var add_sample := func(mesh: Mesh, mat: Material, pos: Vector3, layer_bit: int, shadow := true) -> MeshInstance3D:
		var mi := MeshInstance3D.new()
		mi.mesh = mesh
		mi.material_override = mat
		mi.layers = layer_bit
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mi)
		mi.global_position = pos
		return mi

	# Temporarily hide existing Omni/Spot lights and Decal nodes so room lamps,
	# pickups, doors, contact shadows, and player hand lights do not bleed across
	# bitmask-isolated warm-up layers.
	var hidden_lights: Array[Light3D] = []
	for n in level.find_children("*", "Light3D", true, false):
		if (n is OmniLight3D or n is SpotLight3D) and n.visible:
			n.visible = false
			hidden_lights.append(n)
	var hidden_decals: Array[Decal] = []
	for n in level.find_children("*", "Decal", true, false):
		if n.visible:
			n.visible = false
			hidden_decals.append(n)

	var add_spot := func(pos: Vector3, target: Vector3, rng: float, angle: float, shadow: bool, mask: int) -> SpotLight3D:
		var s := SpotLight3D.new()
		s.shadow_enabled = shadow
		s.spot_range = rng
		s.spot_angle = angle
		s.light_cull_mask = mask
		root.add_child(s)
		s.global_position = pos
		s.look_at(target, Vector3.UP)
		return s
	var add_omni := func(pos: Vector3, rng: float, shadow: bool, mask: int) -> OmniLight3D:
		var o := OmniLight3D.new()
		o.shadow_enabled = shadow
		o.omni_range = rng
		o.light_cull_mask = mask
		root.add_child(o)
		o.global_position = pos
		return o

	var spot_pos: Vector3 = put.call(0.0, 0.35, 1.15)
	var spot_tgt: Vector3 = put.call(0.0, 0.0, 1.65)
	var omni_pos: Vector3 = put.call(0.0, 0.15, 1.40)
	# Each bit in layers 0..15 selects a different subset of four lights.
	# All sixteen are also inside the decal mask.
	add_spot.call(spot_pos, spot_tgt, 3.0, 65.0, false, 0xaaaa)
	add_omni.call(omni_pos, 3.0, false, 0xcccc)
	add_spot.call(spot_pos, spot_tgt, 3.0, 65.0, true, 0xf0f0)
	add_omni.call(omni_pos, 3.0, true, 0xff00)
	# Two shadowed lights of the same kind also need the additive-only pass.
	add_omni.call(omni_pos, 3.0, true, 1 << 8)
	add_spot.call(spot_pos, spot_tgt, 3.0, 65.0, true, 1 << 4)
	# Reuse the same samples. Each draw links one material's programs, so
	# the browser can present loading progress between expensive batches.
	var dry: Array[Material] = []
	var marked: Array[Material] = []
	if not _web_warmed:
		dry.assign([Mats.get_mat("drywall"), Mats.get_mat("grate")])
		marked.assign(dry)
		# Fading actors and debris are outside the decal mask.
		dry.append(Mats.get_mat("steel_dark", "dissolve"))
		var glass := Mats.get_mat("glass")
		for i in 4:
			add_sample.call(box_mesh, glass, put.call(-0.18 + i * 0.08, -0.26, 1.65), 1 << i, false)
	if need_poses:
		# Actor meshes receive lights and shadows, but no decals. Include the
		# dry lighting permutations even when arriving from another chapter.
		dry.append(Mats.get_mat("steel_dark", "skinned"))
	if need_water:
		var water := ShaderMaterial.new()
		water.shader = _web_shader("res://src/shaders/water.gdshader")
		dry.append(water)
		marked.append(water)
	if need_ground:
		var ground := ShaderMaterial.new()
		ground.shader = _web_shader("res://src/shaders/ground.gdshader")
		add_sample.call(box_mesh, ground, put.call(0.0, 0.0, 1.45), 1 << 19, false)
	var samples: Array[MeshInstance3D] = []
	var batches := dry + marked
	for batch in batches.size():
		if batch == dry.size():
			# A bullet hole changes the program on an otherwise identical wall.
			Fx.decal("denied", put.call(0.0, 0.0, 1.65), from.basis.z, 1.1, 0.0, 0.5)
		if samples.is_empty():
			for i in 16:
				var pos: Vector3 = put.call((i % 8 - 3.5) * 0.075, (i / 8) * 0.06, 1.65)
				samples.append(add_sample.call(box_mesh, batches[batch], pos, 1 << i))
		else:
			for sample in samples:
				sample.material_override = batches[batch]
		# process_frame can fire before the first render.
		await RenderingServer.frame_post_draw
		if step.is_valid():
			step.call(0.75 * (batch + 1) / batches.size())
	if not _web_warmed:
		var r := Rig.new(Mats.model("enemies/returned_mail", "local"))
		root.add_child(r)
		r.scale = Vector3.ONE * 0.14
		r.global_position = put.call(0.24, 0.24, 1.65)
		r.param("glow", Vector4(1, 0.8, 0.2, 1))
		r.param("hit_flash", 0.4)
		for mi: MeshInstance3D in r.find_children("*", "MeshInstance3D", true, false):
			mi.layers = 1 << 18
		if ResourceLoader.exists("res://src/shaders/rain_web.gdshader"):
			var rq := QuadMesh.new()
			rq.size = Vector2(0.02, 0.08)
			var rm := ShaderMaterial.new()
			rm.shader = _web_shader("res://src/shaders/rain_web.gdshader")
			rq.material = rm
			var rmm := MultiMesh.new()
			rmm.transform_format = MultiMesh.TRANSFORM_3D
			rmm.mesh = rq
			rmm.instance_count = 1
			rmm.set_instance_transform(0, Transform3D.IDENTITY)
			var rmi := MultiMeshInstance3D.new()
			rmi.multimesh = rmm
			rmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			rmi.layers = 1 << 19
			root.add_child(rmi)
			var rpos: Vector3 = put.call(0.18, -0.16, 1.65)
			rmi.global_position = rpos
		var lbl := Label3D.new()
		lbl.text = "W"
		lbl.font = load("res://assets/fonts/Inter.woff2")
		lbl.font_size = 32
		lbl.pixel_size = 0.002
		lbl.outline_size = 0
		lbl.shaded = false
		lbl.double_sided = false
		lbl.alpha_cut = Label3D.ALPHA_CUT_DISABLED
		lbl.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		lbl.layers = 1 << 19
		lbl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(lbl)
		lbl.global_position = put.call(-0.12, 0.24, 1.65)
		var um := StandardMaterial3D.new()
		um.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		um.disable_receive_shadows = true
		um.albedo_color = Color.WHITE
		add_sample.call(box_mesh, um, put.call(0.0, 0.24, 1.65), 1 << 19, false)
		if ResourceLoader.exists("res://src/shaders/orb.gdshader"):
			var sm := ShaderMaterial.new()
			sm.shader = _web_shader("res://src/shaders/orb.gdshader")
			add_sample.call(box_mesh, sm, put.call(-0.24, 0.24, 1.65), 1 << 19, false)
	await RenderingServer.frame_post_draw
	if step.is_valid():
		step.call(0.8)
	if not _web_warmed:
		Fx.burst("spark", put.call(-0.16, 0.22, 1.65), Vector3.UP, 0.4)
		Fx.burst("dust", put.call(-0.08, 0.22, 1.65), Vector3.UP, 0.4)
		Fx.burst("paper", put.call(0.00, 0.22, 1.65), Vector3.UP, 0.4)
		Fx.burst("smoke", put.call(0.08, 0.22, 1.65), Vector3.UP, 0.4)
		Fx.burst("glass", put.call(0.16, 0.22, 1.65), Vector3.UP, 0.4)
		Fx.tracer(put.call(-0.18, 0.18, 1.65), put.call(0.18, 0.18, 1.65), Color.WHITE, 0.03, 1.0)
		Fx.ring(put.call(0.00, 0.18, 1.65), Vector3.UP, 0.22, Color.WHITE, 1.0)
		Fx.flash(put.call(0.00, 0.20, 1.65), Color.WHITE, 0.8, 0.8, 1.0)
		# Allow fixed-rate particles to run both their init and update shaders.
		for i in 4:
			await tree.process_frame
	_web_warmed = true
	_web_warmed_water = _web_warmed_water or need_water
	_web_warmed_ground = _web_warmed_ground or need_ground
	_web_warmed_poses = _web_warmed_poses or need_poses
	if step.is_valid():
		step.call(1.0)
	for hl in hidden_lights:
		if is_instance_valid(hl):
			hl.visible = true
	for hd in hidden_decals:
		if is_instance_valid(hd):
			hd.visible = true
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
