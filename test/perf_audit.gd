extends Node
## Scene structure at spawn, before warm-up. Use bot.tscn for rendered frame times.
##   godot --headless --path . [--rendering-method gl_compatibility] res://test/perf_audit.tscn [-- assert]
const FrameBudget := preload("res://test/frame_budget.gd")

# Shared ceilings for both renderers. vis_surf counts tree-visible surfaces, including off-camera ones.
const SCENE_LIMITS := {
	"TITLE": {"tris": 70_000, "surfaces": 60, "vis_surf": 50},
	"CH1": {"tris": 930_000, "surfaces": 1_300, "vis_surf": 560},
	"CH2": {"tris": 1_750_000, "surfaces": 1_600, "vis_surf": 600},
	"CH3": {"tris": 1_650_000, "surfaces": 1_550, "vis_surf": 800},
	"CH4": {"tris": 1_620_000, "surfaces": 1_570, "vis_surf": 380},
	"CH5": {"tris": 1_350_000, "surfaces": 1_570, "vis_surf": 1_120},
}

# Distinct custom Shader resources on mesh surfaces at spawn. A single
# resource can produce several GPU pipelines during a fight.
const SHADER_LIMITS := {
	"forward_plus": {"title": 2, "chapter": 7},
	"gl_compatibility": {"title": 3, "chapter": 5},
}

var _do_assert := false
var _failures: Array[String] = []


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	_do_assert = args.has("assert")
	if _do_assert:
		# A local save must not change the enemy count or quality used for the audit.
		Game.settings = Game.DEFAULTS.duplicate(true)
		Game.difficulty = 2
		seed(1)
	call_deferred("_run")


func _check(cond: bool, msg: String) -> void:
	if not cond:
		_failures.append(msg)
		print("FAIL: %s" % msg)


func _run() -> void:
	await get_tree().process_frame
	await get_tree().process_frame

	var renderer := RenderingServer.get_current_rendering_method()
	print("====================================================================")
	print("PERF_AUDIT renderer=%s engine=%s assert=%s" % [renderer, Engine.get_version_info().string, _do_assert])
	print("====================================================================")

	# 1. Title Room
	if _do_assert:
		_check_frame_budget()
		_check_pellet_audio()
		var gp_chk := Fx._particles(1, 0.5, 1.0)
		var want_gp_layer := (1 << 19) if renderer == "gl_compatibility" else (1 << 18)
		_check(gp_chk.layers == want_gp_layer and (gp_chk.layers & 0xFFFF) == 0, "Fx._particles() must use layer 0x%x (disjoint from Decal.cull_mask 0xFFFF), got 0x%x" % [want_gp_layer, gp_chk.layers])
		gp_chk.free()
		for sh_path: String in ["res://src/shaders/glass_web.gdshader", "res://src/shaders/scrap_web.gdshader", "res://src/shaders/shard_web.gdshader", "res://src/shaders/puff_web.gdshader", "res://src/shaders/rain_web.gdshader"]:
			_check(ResourceLoader.exists(sh_path), "Missing Web shader %s" % sh_path)
			if ResourceLoader.exists(sh_path):
				_check(load(sh_path) is Shader, "Failed to load Web shader %s" % sh_path)
		_check_prop_instancer_cache()
	var tr_t0 := Time.get_ticks_msec()
	var tr: Node3D = load("res://src/ui/title_room.gd").new()
	get_tree().root.add_child(tr)
	await get_tree().process_frame
	await get_tree().process_frame
	var tr_ms := Time.get_ticks_msec() - tr_t0
	var tr_m := _measure("TITLE", tr, tr_ms, 0)
	_assert_scene("TITLE", tr_m, renderer)
	tr.queue_free()
	await get_tree().process_frame
	await get_tree().process_frame

	# 2. Chapters I..V
	var pvs_data := {}
	if _do_assert:
		_check(FileAccess.file_exists(Level.PVS_CACHE_PATH), "Missing %s" % Level.PVS_CACHE_PATH)
		if FileAccess.file_exists(Level.PVS_CACHE_PATH):
			var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(Level.PVS_CACHE_PATH))
			_check(parsed is Dictionary, "Invalid JSON in %s" % Level.PVS_CACHE_PATH)
			if parsed is Dictionary:
				pvs_data = parsed

	for ch in Game.CHAPTERS.size():
		var c: Dictionary = Game.CHAPTERS[ch]
		Game.chapter = ch
		Game.resume = {}
		Game.carry = {}
		var tb0 := Time.get_ticks_msec()
		var lvl: Level = (load(c.script) as GDScript).new()
		get_tree().root.add_child(lvl)
		await lvl.raise_up(func(_k: float) -> void: await get_tree().process_frame)
		lvl.process_mode = Node.PROCESS_MODE_DISABLED
		var tb := Time.get_ticks_msec() - tb0
		await get_tree().process_frame
		await get_tree().process_frame
		var m := _measure("CH%d" % [ch + 1], lvl, tb, lvl.b.order.size())
		if _do_assert and renderer == "gl_compatibility":
			# The headless binary normally skips the Web-specific loading path.
			var count := lvl.enemies.size()
			Warm._prepare_web_assets(lvl)
			_check(lvl.enemies.size() == count, "Preparing reinforcements must not activate them")
			if ch == 2:
				for drop: String in Level.MERCY_DROPS.values():
					_check(Mats._models.has("pickups/" + drop + ":local"), "Missing execution reward " + drop)
				_check(Mats._models.has(Projectile.LOOKS.canister.model + ":local"), "Launcher projectile must be prepared")
				_check(Mats._models.has("props/desk_phone:local"), "Missing loose phone model")
				var spare: Node3D = Mats._spares.get("pickups/canister:local")
				var shot := Mats.model(Projectile.LOOKS.canister.model, "local")
				_check(shot == spare and not shot.is_inside_tree(), "The first shot must reuse its prepared model")
				_check(not Mats._spares.has("pickups/canister:local"), "A live model must leave the reserve")
				shot.free()
			for pickup in lvl.pickups:
				if is_instance_valid(pickup) and Arsenal.DEFS.has(pickup.what):
					_check(lvl.player.arms._models.has(pickup.what), "Missing prepared weapon " + pickup.what)
		# Measure Warm.run headless CPU time
		var tw0 := Time.get_ticks_msec()
		await Warm.run(lvl, 2)
		var tw := Time.get_ticks_msec() - tw0
		print("  WARM CH%d warm_cpu_ms=%d" % [ch + 1, tw])
		if _do_assert:
			_check(Mats._shaders.has("res://src/shaders/surface_dissolve.gdshader"), "Warm-up missed the fading debris shader")
		_assert_scene("CH%d" % [ch + 1], m, renderer)
		if _do_assert:
			_assert_world_cache(c.id, lvl, pvs_data)
			if ch == 2 and renderer == "gl_compatibility":
				_assert_web_poses(lvl, m.shaders.duplicate())
				await _assert_archive(lvl)
			if ch == 0 and renderer == "gl_compatibility":
				_assert_compat_labels_and_lamps(lvl)
				lvl.prepare_foe("mail")
				var prepared: Enemy = lvl._pending_foes.mail.back()
				var rig := prepared.rig
				_check(not prepared.is_inside_tree(), "Pending enemies must be off-tree")
				var e := lvl.foe("mail", 15.0, 1.4, 0.0)
				_check(e == prepared and e.rig == rig and e.is_inside_tree(), "Spawn should reuse the prepared enemy and skeleton")
				rig.scatter(Vector3.ZERO, 0.0, 0.0, e.centre())
				_check(not Fx._chunks.is_empty(), "Scattering a prepared rig must restore its parts")
				for chunk in Fx._chunks:
					for part: MeshInstance3D in chunk.meshes:
						if part.mesh:
							_check(part.layers == 1 << 16, "Detached limbs must stay outside the decal mask")
		get_tree().root.remove_child(lvl)
		lvl.free()
		if _do_assert:
			_check(Mats._spares.is_empty(), "Level exit must release unused combat models")
		Mats.forget()
		await get_tree().process_frame
		await get_tree().process_frame

	# This test requests the dissolve material itself. Run it only after
	# checking that the game's own loading path populated the shader cache.
	if _do_assert:
		_check_surface_materials(renderer)
	await FrameBudget.finish_audio(get_tree())
	if _do_assert:
		if _failures.is_empty():
			print("PERF_AUDIT OK (0 failures)")
			get_tree().quit(0)
		else:
			print("PERF_AUDIT FAILED (%d failures)" % _failures.size())
			get_tree().quit(1)
	else:
		print("PERF_AUDIT DONE (baseline mode)")
		get_tree().quit(0)


func _assert_shadow_mesh(source: Mesh, shadow: ArrayMesh, label: String, posed: bool) -> void:
	_check(shadow.get_surface_count() == 1, "Expected a single shadow draw on " + label)
	var result := shadow.surface_get_arrays(0)
	var index := 0
	var vertex := 0
	for surface in source.get_surface_count():
		var src := source.surface_get_arrays(surface)
		var end: int = vertex + src[Mesh.ARRAY_VERTEX].size()
		_check(result[Mesh.ARRAY_VERTEX].slice(vertex, end) == src[Mesh.ARRAY_VERTEX], "Shadow moved vertices on " + label)
		if posed:
			_check(result[Mesh.ARRAY_TEX_UV2].slice(vertex, end) == src[Mesh.ARRAY_TEX_UV2], "Shadow changed joints on " + label)
		for j in src[Mesh.ARRAY_INDEX]:
			if index >= result[Mesh.ARRAY_INDEX].size() or result[Mesh.ARRAY_INDEX][index] != j + vertex:
				_check(false, "Shadow changed triangle order on " + label)
				return
			index += 1
		vertex = end
	_check(index == result[Mesh.ARRAY_INDEX].size(), "Shadow added geometry on " + label)


func _assert_shadow_group() -> void:
	# Opaque parts of the same leaf share one caster. A grate, another
	# light mask or an independently culled part must keep its own.
	var leaf := Node3D.new()
	var g := Geo.new()
	var parts := ["paint_dark", "steel_dark", "grate", "brass", "paint_white"]
	for i in parts.size():
		g.box(parts[i], Transform3D(Basis.IDENTITY, Vector3.RIGHT * i), Vector3.ONE)
	var panels := g.build(leaf, 8)
	panels[3].layers = 4
	panels[4].visibility_range_end = 25.0
	MeshMerge.WebShadow.batch_fixed_group(panels)
	_check(leaf.get_child_count() == panels.size() + 1, "Expected one additional door caster")
	var caster := leaf.get_child(-1) as MeshInstance3D
	_check(caster.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY and caster.layers == 8, "Invalid door shadow mask or pass")
	for i in panels.size():
		_check((panels[i].cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF) == (i < 2), "Incorrect door shadow routing for " + parts[i])
	var bounds := panels[0].mesh.get_aabb().merge(panels[1].mesh.get_aabb())
	_check(caster.mesh.get_aabb().is_equal_approx(bounds), "Combined door shadow lost its bounds")
	leaf.free()


func _assert_web_poses(lvl: Level, shaders: Array) -> void:
	_assert_shadow_group()
	# Desktop Compatibility uses Skeleton3D. Also build the Web path for
	# every type in this chapter and compare its rigid joint IDs and surfaces.
	var seen := {}
	var probes: Array[Rig] = []
	var rows := {}
	for e in lvl.enemies:
		var path := e.model_path()
		if seen.has(path):
			continue
		seen[path] = true
		var rig := Rig.new(Mats.model(path, "local"), true)
		probes.append(rig)
		if rig._web_pose == null or e.rig._skin_mi == null:
			_check(false, "Missing archive pose for " + path)
			continue
		var row := rig._web_pose.row
		_check(not rows.has(row), "Two live rigs share a pose row")
		rows[row] = true
		var mesh := rig._skin_mi.mesh
		var original := e.rig._skin_mi.mesh
		var opaque_only := true
		_check(mesh.get_surface_count() == original.get_surface_count() and mesh.get_surface_count() > 0, "Missing surfaces for " + path)
		for i in mini(mesh.get_surface_count(), original.get_surface_count()):
			var src := original.surface_get_arrays(i)
			var dst := mesh.surface_get_arrays(i)
			for field in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TANGENT, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_COLOR, Mesh.ARRAY_INDEX]:
				_check(src[field] == dst[field], "Web pose changed mesh data for %s surface %d field %d" % [path, i, field])
			var ids: PackedVector2Array = dst[Mesh.ARRAY_TEX_UV2]
			var bones: PackedInt32Array = src[Mesh.ARRAY_BONES]
			_check(ids.size() == src[Mesh.ARRAY_VERTEX].size(), "Missing Web joint IDs for " + path)
			for j in ids.size():
				if ids[j].x != bones[j * 4] or ids[j].x >= Rig.WebPose.JOINTS:
					_check(false, "Incorrect joint for " + path)
					break
			_check(mesh.surface_get_material(i).resource_name == original.surface_get_material(i).resource_name, "Web pose changed material on " + path)
			var material := mesh.surface_get_material(i) as ShaderMaterial
			var shader_name := material.shader.resource_path.get_file()
			opaque_only = opaque_only and shader_name == "surface_local.gdshader"
			var expected_shader := "glass_web.gdshader" if material.resource_name.begins_with("glass") else "surface_local.gdshader"
			_check(shader_name == expected_shader and material.get_shader_parameter("rig_poses") == Rig.WebPose.texture(), "Missing pose shader for %s on %s" % [material.resource_name, path])
			if shader_name not in shaders:
				shaders.append(shader_name)
		var caster: MeshInstance3D
		if rig._skin_mi.has_meta(Rig.WebShadow.BATCH):
			caster = rig._skin_mi.get_meta(Rig.WebShadow.BATCH)
		var should_batch := opaque_only and mesh.get_surface_count() > 1 and int(Game.settings.quality) > 0
		_check(is_instance_valid(caster) == should_batch, "Wrong shadow routing for " + path)
		if caster:
			_assert_shadow_mesh(mesh, caster.mesh, path, true)
			_check(caster.layers == rig._skin_mi.layers and caster.custom_aabb == rig._skin_mi.custom_aabb, "Shadow bounds or layers changed for " + path)
			_check(caster.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY and rig._skin_mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "Duplicate shadow on " + path)
		for part in rig._orig_parts:
			var saved: Array = rig._orig_parts[part]
			if saved[3]:
				_assert_shadow_mesh(saved[0], saved[3], path + "/" + part, false)
		if mesh.get_surface_count() > 0:
			var opaque := rig._skin_mi.get_active_material(0)
			rig.param("dissolve", 0.5)
			_check(rig._skin_mi.get_active_material(0) != opaque, "Web rig must fade")
			if caster:
				_check(not caster.visible and rig._skin_mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON, "Opaque shadow remained during dissolve")
			rig.param("dissolve", 0.0)
			_check(rig._skin_mi.get_active_material(0) == opaque, "Web rig lost its material after fading")
			if caster:
				_check(caster.visible and rig._skin_mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "Shadow batch failed to resume")
		rig.turn("head", 0.4)
		rig.turn("body", 0.25, 0.1, -0.3)
		rig.turn("torso", -0.2, 0.3)
		rig.shift("hips", Vector3(0.05, 0.09, 0.02))
		rig.apply(1.0)
	_check(shaders.size() <= SHADER_LIMITS.gl_compatibility.chapter, "Web archive exceeded its mesh shader limit")
	Rig.WebPose.flush()
	for rig in probes:
		if rig._web_pose:
			# The shader reads three RGBA texels for each rigid joint. Compare
			# them with the actual scene transforms used to detach limbs.
			var pose := rig._web_pose
			var model := rig._skin_mi.get_parent()
			var pixels := Rig.WebPose._pixels
			for part: String in rig._bone_of:
				var bone: int = rig._bone_of[part]
				var n: Node3D = rig.parts[part]
				var expected := pose._bind.get_bind_pose(bone)
				while n != model:
					expected = n.transform * expected
					n = n.get_parent()
				var k := (pose.row * Rig.WebPose.JOINTS + bone) * 4
				var actual := Transform3D(Basis(pixels[k], pixels[k + 1], pixels[k + 2]), pixels[k + 3])
				_check(expected.is_equal_approx(actual), "Incorrect pose for " + part)
			# Remove with one more update queued, as on a mid-frame death.
			pose.set_bone_pose(0, Transform3D.IDENTITY)
		rig.free()
	_check(Rig.WebPose._pending.is_empty(), "Removed rig left a pending pose upload")
	for row in rows:
		_check(row in Rig.WebPose._free, "Removed rig retained a pose row")


func _assert_archive(lvl: Level) -> void:
	# Disabled levels are absent from physics space. Restore collisions for the probes.
	lvl.process_mode = Node.PROCESS_MODE_PAUSABLE
	for id in ["a", "b", "c", "d"]:
		var bays := (lvl.movers[id] as Mover).find_children("shelf_bay_*", "MeshInstance3D", true, false)
		_check(bays.size() == 7, "Archive carriage %s must batch the four bays by material" % id)
	# Exercise the Web movement path even in a desktop Compatibility audit.
	var counter: Breakable
	for k in lvl.breakables:
		if k.what == "reception_counter":
			counter = k
			break
	if not counter:
		_check(false, "Missing archive reception counter")
		return
	if not counter._counter_shell:
		lvl._use_movement_shell(counter)
	var lift: StaticBody3D
	for prop: Node3D in lvl._props.lift:
		if prop.get_meta("prop", "") == "lift_cage":
			lift = prop.get_meta("body")
			break
	if not lift:
		_check(false, "Missing archive lift cage")
		return
	if not lift in lvl._detailed_colliders:
		lvl._use_movement_shell(lift)
	var before := lvl.nearby_enemies(Vector3(30.0, 0.0, 0.0)).size()
	var late := lvl.foe("mail", 30.0, 0.0, 0.0)
	var close := lvl.nearby_enemies(late.global_position)
	_check(close.size() == before + 1 and close.back() == late, "Late spawns must join separation in spawn order")
	var old := late.global_position
	late.global_position = Vector3(-0.01, 0.0, 0.0)
	lvl.crowd_moved(late, old, late.global_position)
	_check(late in lvl.nearby_enemies(Vector3(0.01, 0.0, 0.0)) and not late in lvl.nearby_enemies(old), "Separation must cross negative cell edges without stale candidates")
	for e in lvl.enemies:
		var neighbours := lvl.nearby_enemies(e.global_position)
		for other in lvl.enemies:
			var delta := other.global_position - e.global_position
			delta.y = 0.0
			if delta.length() < e.radius + other.radius + 0.15:
				_check(other in neighbours, "Separation dropped a possible neighbour")
	late.global_position = old
	lvl.crowd_moved(late, Vector3(-0.01, 0.0, 0.0), old)
	_assert_crowd_crossings(lvl)
	for actor in [lvl.player, lvl.enemies.front(), late]:
		var skip: Array = actor.get_collision_exceptions()
		_check(counter in skip and lift in skip, "Character motion must skip the detailed counter and lift meshes")
	var start := counter.to_global(Vector3(0.0, 1.6, 0.62))
	await _assert_archive_walk(lvl, late)
	for stage in 3:
		if stage > 0:
			counter.give({}, true)
		await get_tree().physics_frame
		await get_tree().physics_frame
		var hit := Combat.ray(lvl, start, start + Vector3.DOWN * 1.8, Combat.FENCE)
		var expected: float = [1.112, 0.62, 0.10][stage]
		_check(hit.get("collider") == counter._counter_shell and absf(counter.to_local(hit.position).y - expected) < 0.01, "Counter movement height at stage %d" % stage)
		if stage == 0:
			var shot := Combat.ray(lvl, start, start + Vector3.DOWN * 1.8)
			_check(shot.get("collider") == counter, "Counter shots must hit the original breakable")
			var centre := lift.global_position + Vector3.UP
			var front := lift.global_basis.z * 1.6
			_check(Combat.ray(lvl, centre, centre + front, Combat.FENCE).is_empty(), "Lift exit must stay open")
			_check(Combat.ray(lvl, centre, centre - front, Combat.FENCE).get("collider") is Level.MovementShell, "Lift back must stop movement")


func _assert_crowd_crossings(lvl: Level) -> void:
	# Move an early spawn through occupied cells, including a diagonal and
	# a teleport. A shared list must keep the original push summation order.
	var mover := lvl.enemies.front() as Enemy
	var original := mover.global_position
	for point: Vector3 in [Vector3(29.9, 0, -0.1), Vector3(30.1, 0, 0.1),
			Vector3(35.1, 0, 0.1), Vector3(-25.1, 0, 30.1), original]:
		var was := mover.global_position
		mover.global_position = point
		lvl.crowd_moved(mover, was, point)
		var centre := lvl.crowd_cell(point)
		for x in range(-1, 2):
			for z in range(-1, 2):
				_check(lvl._crowd_cells.has(centre + Vector2i(x, z)), "Missing separation cell after crossing")
		for key: Vector2i in lvl._crowd_cells:
			var expected: Array[Enemy] = []
			for e in lvl.enemies:
				var d := lvl.crowd_cell(e.global_position) - key
				if absi(d.x) <= 1 and absi(d.y) <= 1:
					expected.append(e)
			_check(not expected.is_empty() and lvl._crowd_cells[key] == expected, "Stale or unordered separation cell %s" % key)


func _assert_archive_walk(lvl: Level, walker: Enemy) -> void:
	# The rest of the audit scene is paused. Drive the real capsule manually
	# across reception, checking the weapon trace before it reaches the desk.
	walker.process_mode = Node.PROCESS_MODE_ALWAYS
	walker.set_physics_process(false)
	var old := walker.global_position
	walker.global_position = Vector3(4.0, 0.05, 0.0)
	lvl.crowd_moved(walker, old, walker.global_position)
	walker._archive_floor_snap = true
	walker.state = Enemy.HUNT
	walker.move = Vector3.RIGHT * 6.0
	for tick in 80:
		await get_tree().physics_frame
		walker._go(1.0 / 60.0)
		if tick == 35:
			_check(walker.is_on_floor() and walker.global_position.x > 6.0, "Archive walker lost floor contact or stalled")
			var from := walker.centre() + Vector3.BACK * 2.0
			var hp := walker.hp
			var shot := Combat.bullet(lvl, from, Vector3.FORWARD, 1.0, {"range": 4.0, "force": 0.0})
			_check(shot.hit == walker and walker.hp == hp - 1.0, "Shot missed the moving archive capsule")
			var edge := Vector3.RIGHT * (walker.radius + 0.05)
			_check(Combat.ray(lvl, from + edge, from + edge + Vector3.FORWARD * 4.0, Combat.ENEMY).is_empty(), "Shot outside capsule registered a hit")
	_check(walker.global_position.x > 8.0 and walker.global_position.x < 10.1 and walker.is_on_wall(), "Archive walker must stop at the counter")
	walker.act = "leap"
	walker.velocity = Vector3.UP * 5.0
	await get_tree().physics_frame
	walker._go(1.0 / 60.0)
	_check(not walker.is_on_floor() and walker.global_position.y > 0.05, "Archive floor snap must release a leap")
	walker.hurt(9999.0, {"by": lvl, "dir": Vector3.UP})
	for group: Array in lvl._crowd_cells.values():
		_check(not walker in group, "Defeated enemy left in separation lists")
	var removed := lvl.enemies.back() as Enemy
	lvl.enemies.erase(removed)
	_check(not removed in lvl.nearby_enemies(removed.global_position), "Removed actor left in separation lists")
	removed.queue_free()


func _check_surface_materials(renderer: String) -> void:
	var wall := Mats.get_mat("steel") as ShaderMaterial
	var actor := Mats.get_mat("steel", "local") as ShaderMaterial
	var gun := Mats.get_mat("gunmetal", "view") as ShaderMaterial
	var fade := Mats.get_mat("steel", "dissolve") as ShaderMaterial
	for mat in [wall, actor, gun, fade]:
		if mat == null or mat.shader == null:
			_check(false, "Missing world, actor, weapon or dissolve shader")
			return
	_check(wall.shader.resource_path == "res://src/shaders/surface.gdshader", "Walls must use the opaque surface shader")
	_check(fade.shader.resource_path == "res://src/shaders/surface_dissolve.gdshader", "Fading debris needs the dedicated dissolve shader")
	_check(Mats.get_mat("steel", "local") == actor, "Repeated actor materials must come from the cache")
	if renderer == "gl_compatibility":
		var gm := Mats.get_mat("glass") as ShaderMaterial
		_check(gm != null and gm.shader != null and gm.shader.resource_path.ends_with("glass_web.gdshader"), "Compatibility glass must use glass_web.gdshader")
		_check(actor.shader == wall.shader and actor.get_shader_parameter("local_space") == true, "Compatibility actors must share the opaque shader in local space")
		_check(gun.shader == wall.shader and gun.get_shader_parameter("held") == true and gun.get_shader_parameter("local_space") == true, "Web weapons must use the shared opaque shader with weapon projection")
		var ember := Mats.get_mat("char") as ShaderMaterial
		var fading_ember := Mats.get_mat("char", "dissolve") as ShaderMaterial
		_check(ember != null and ember.shader == wall.shader and ember.get_shader_parameter("ember") == true, "Web embers should be opaque until fading")
		_check(fading_ember != null and fading_ember.shader == fade.shader and fading_ember.get_shader_parameter("ember") == true, "Fading embers must share the dissolve program")
	elif renderer == "forward_plus":
		_check(actor.shader.resource_path.ends_with("/surface_local.gdshader"), "Forward+ actors need the opaque local shader")
		_check(gun.shader.resource_path.ends_with("/surface_view.gdshader"), "Forward+ weapons need the view shader")

	# A fading instance must leave other users of its mesh and material intact.
	var shared := BoxMesh.new()
	shared.material = actor
	var part := MeshInstance3D.new()
	part.mesh = shared
	var original := actor.shader
	Mats.set_dissolve(part, true)
	_check(part.get_active_material(0) == fade, "Starting a fade must select the cached dissolve material")
	_check(shared.material == actor and actor.shader == original, "Fading one part changed the shared surface")
	Mats.set_dissolve(part, false)
	_check(part.get_active_material(0) == actor, "Ending a fade must restore the cached opaque material")
	part.free()


func _check_frame_budget() -> void:
	var samples: Array[float] = []
	_check(not FrameBudget.failures(samples).is_empty(), "An empty capture must fail")
	samples.resize(1000)
	samples.fill(12.0)
	for i in range(950, 1000):
		samples[i] = 25.0
	samples[-1] = 50.0
	_check(FrameBudget.failures(samples).is_empty(), "Exactly 95% on time and a 50 ms maximum must pass")
	samples[949] = 17.0
	_check(FrameBudget.failures(samples).size() == 1, "p95 over budget must fail")
	samples[-1] = 50.001
	_check(FrameBudget.failures(samples).size() == 2, "An isolated stall must also fail")
	for i in range(989, 999):
		samples[i] = 26.0
	_check(FrameBudget.failures(samples).size() == 3, "p99 over budget must also fail")
	samples.fill(16.67)
	_check(FrameBudget.failures(samples).is_empty(), "Exactly 16.67 ms must pass")
	samples[-1] = 20.0
	_check(FrameBudget.failures(samples).size() == 1, "Mean over budget must fail even when p95 passes")


func _check_pellet_audio() -> void:
	Sfx.group_impacts(true)
	_check(not Sfx._heard_impact("impact_paper", Vector3.ZERO), "The first pellet must sound")
	_check(Sfx._heard_impact("impact_paper", Vector3.RIGHT * 0.4), "Nearby pellets on the same surface should share a voice")
	_check(not Sfx._heard_impact("impact_metal", Vector3.ZERO), "Different materials need distinct voices")
	_check(not Sfx._heard_impact("impact_paper", Vector3.RIGHT * 2.0), "Separate impacts must keep their locations")
	Sfx.group_impacts(false)
	_check(Sfx._pellet_hits.is_empty() and not Sfx._group_impacts, "Grouping must end with the shot")


func _check_prop_instancer_cache() -> void:
	var room := Node3D.new()
	var mat := StandardMaterial3D.new()
	var bm := BoxMesh.new()
	bm.material = mat
	var props: Array = []
	for idx in 2:
		var holder := Node3D.new()
		holder.position = Vector3(float(idx) * 2.0, 0.0, 0.0)
		holder.set_meta("prop", "test")
		var p := MeshInstance3D.new()
		p.mesh = bm
		holder.add_child(p)
		room.add_child(holder)
		props.append(holder)
	var created := PropInstancer.batch_room(room, props)
	_check(created.size() == 1, "PropInstancer test expected 1 merged mesh, got %d" % created.size())
	if created.size() == 1:
		var bmi := created[0]
		var am := bmi.mesh as ArrayMesh
		_check(am != null and am.get_surface_count() == 1, "PropInstancer test missing merged ArrayMesh")
		if am != null and am.get_surface_count() == 1:
			var arr := am.surface_get_arrays(0)
			var v_before := (arr[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
			var i_before := (arr[Mesh.ARRAY_INDEX] as PackedInt32Array).size()
			_check(i_before > 0, "PropInstancer test produced non-indexed surface")
			var ctrl := room.get_node_or_null("room_batch_ctrl") as PropInstancer.RoomBatch
			_check(ctrl != null, "PropInstancer test missing room_batch_ctrl")
			if ctrl != null and ctrl.buckets.size() == 1:
				var bk: Dictionary = ctrl.buckets.values()[0]
				_check(bk.has("v_all") and (bk.v_all as PackedVector3Array).size() == v_before, "PropInstancer bucket missing cached v_all")
				var entries: Array = bk.entries
				_check(bk.stride == 2 and entries[1].offset == i_before / 2, "Web prop index spans must match the uploaded mesh")
				PropInstancer.set_node_visible(props[1], false)
				_check(ctrl._hide_only(bk, bmi) and bmi.visible and bmi.mesh == am and entries[1].offset == -1 and entries[0].offset == 0, "Hiding the last prop must preserve the first and reuse the mesh")
				PropInstancer.set_node_visible(props[1], true)
				_check(not ctrl._hide_only(bk, bmi), "Restoring a prop must rebuild its missing span")
				ctrl.flush_now()
				PropInstancer.set_node_visible(props[0], false)
				ctrl.flush_now()
				var am2 := bmi.mesh as ArrayMesh
				_check(am2 != null, "PropInstancer test mesh disappeared after hiding 1 of 2 props")
				if am2 != null:
					var arr2 := am2.surface_get_arrays(0)
					var v_after := (arr2[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
					var i_after := (arr2[Mesh.ARRAY_INDEX] as PackedInt32Array).size()
					_check(v_after == v_before, "PropInstancer cached v_all size changed (%d -> %d)" % [v_before, v_after])
					_check(i_after * 2 == i_before, "PropInstancer index count did not halve (%d -> %d)" % [i_before, i_after])
	room.free()


func _assert_compat_labels_and_lamps(lvl: Level) -> void:
	for lbl in lvl.find_children("*", "Label3D", true, false):
		var l := lbl as Label3D
		_check(not l.shaded, "CH1 Label3D '%s' must be unshaded under gl_compatibility" % l.text.left(20))
		_check(l.layers == (1 << 19), "CH1 Label3D '%s' must use layer 1<<19 (got 0x%x)" % [l.text.left(20), l.layers])
	for d in lvl.doors:
		if is_instance_valid(d) and d._lamp != null:
			_check(d._lamp.layers == (1 << 19), "CH1 Door '%s' _lamp must use layer 1<<19 (got 0x%x)" % [d.id, d._lamp.layers])
	for n in lvl.find_children("*", "Light3D", true, false):
		if n is OmniLight3D or n is SpotLight3D:
			var lt := n as Light3D
			_check((lt.light_cull_mask & (1 << 19)) == 0, "CH1 light '%s' must exclude layer 1<<19 under gl_compatibility (mask=0x%x)" % [lt.name, lt.light_cull_mask])


func _assert_world_cache(ch_id: String, lvl: Level, pvs_data: Dictionary) -> void:
	_check(pvs_data.has(ch_id) and pvs_data[ch_id] is Dictionary, "%s missing PVS cache entry in %s" % [ch_id, Level.PVS_CACHE_PATH])
	if pvs_data.has(ch_id) and pvs_data[ch_id] is Dictionary:
		var ch_pvs: Dictionary = pvs_data[ch_id]
		for r in lvl.b.order:
			_check(ch_pvs.has(r.id) and ch_pvs[r.id] is Array, "%s missing PVS entry for room '%s'" % [ch_id, r.id])
	var variants: Array = ["std", "big"] if lvl._needs_big_nav() else ["std"]
	for kind: String in variants:
		var path := "%s/%s_%s.res" % [Level.NAV_CACHE_DIR, ch_id, kind]
		_check(ResourceLoader.exists(path), "%s missing nav cache file %s" % [ch_id, path])
		if ResourceLoader.exists(path):
			var nm := load(path) as NavigationMesh
			_check(nm != null, "%s failed to load %s as NavigationMesh" % [ch_id, path])
			if nm != null:
				_check(nm.get_polygon_count() > 0, "%s nav cache %s has 0 polygons" % [ch_id, path])


func _assert_scene(label: String, m: Dictionary, renderer: String) -> void:
	if not _do_assert:
		return
	_check(SCENE_LIMITS.has(label), "%s needs scene budgets" % label)
	for metric: String in SCENE_LIMITS.get(label, {}):
		var limit: int = SCENE_LIMITS[label][metric]
		_check(m[metric] > 0 and m[metric] <= limit, "%s %s=%d outside 1..%d" % [label, metric, m[metric], limit])
	if SHADER_LIMITS.has(renderer):
		var cap: int = SHADER_LIMITS[renderer]["title" if label == "TITLE" else "chapter"]
		_check(m.shaders.size() > 0 and m.shaders.size() <= cap, "%s %s mesh shaders=%d outside 1..%d (%s)" % [label, renderer, m.shaders.size(), cap, ", ".join(m.shaders)])
	_check(m.non_indexed == 0, "%s has %d non-indexed surfaces" % [label, m.non_indexed])
	_check(m.zero_shadow_lights == 0, "%s has %d visible zero-energy shadow lights" % [label, m.zero_shadow_lights])
	if renderer == "gl_compatibility":
		_check(m.lights.AreaLight3D == 0, "%s has %d AreaLight3D nodes under gl_compatibility" % [label, m.lights.AreaLight3D])
		if m.cam_near >= 0.0:
			_check(m.cam_near >= 0.1, "%s cam.near=%.3f < 0.1 under gl_compatibility" % [label, m.cam_near])
		if label != "TITLE" and int(Game.settings.quality) <= 2:
			_check(m.vis_shadow_lights <= 4, "%s has %d visible shadow lights (>4) under gl_compatibility" % [label, m.vis_shadow_lights])
		if label != "TITLE" and m.lights.OmniLight3D > 10:
			_check(m.vis_omni < m.lights.OmniLight3D, "%s has all %d OmniLight3Ds visible (PVS culling regressed)" % [label, m.lights.OmniLight3D])
	_check(m.enemy_discard_surfaces == 0, "%s has %d live enemy surfaces using a discard shader" % [label, m.enemy_discard_surfaces])
	_check(m.unseen_sleep_vis == 0, "%s has %d visible sleeping enemies in culled rooms" % [label, m.unseen_sleep_vis])


func _measure(label: String, node: Node, build_ms: int, rooms: int) -> Dictionary:
	var meshes := 0
	var mm_nodes := 0
	var surfaces := 0
	var shadow_surfaces := 0
	var tris := 0
	var shadow_tris := 0
	var verts := 0
	var non_indexed := 0
	var enemy_discard_surfaces := 0
	var enemy_ember_cut_surfaces := 0
	var mat_types := {}
	var shaders := {}
	var lights := {"AreaLight3D": 0, "SpotLight3D": 0, "OmniLight3D": 0, "DirectionalLight3D": 0}
	var vis_shadow_lights := 0
	var vis_omni := 0
	var vis_doors := 0
	var total_doors := 0
	var vis_surf := 0
	var zero_shadow_lights := 0
	var decals := 0
	var gpu_parts := 0
	var unseen_sleep_vis := 0
	var sleep_total := 0
	var sleep_hidden := 0
	var cam_near := -1.0
	if node is Level:
		var lv := node as Level
		if lv.player and lv.player.cam:
			cam_near = lv.player.cam.near
		for e in lv.enemies:
			if is_instance_valid(e) and e.state == Enemy.SLEEP:
				sleep_total += 1
				var er: Builder.Room = lv.b.room_at(e.global_position)
				var in_vis := er == null or lv.in_sight(er.id)
				if not e.visible:
					sleep_hidden += 1
				elif not in_vis:
					unseen_sleep_vis += 1

	var stack: Array[Node] = [node]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		for ch in n.get_children():
			stack.append(ch)
		if n is Decal:
			decals += 1
		elif n is GPUParticles3D:
			gpu_parts += 1
		elif n is Door:
			total_doors += 1
			if n.is_visible_in_tree():
				vis_doors += 1
		elif n is Light3D:
			var lc := n.get_class()
			if lights.has(lc):
				lights[lc] += 1
			if lc == "OmniLight3D" and n.is_visible_in_tree():
				vis_omni += 1
			if n.visible and n.shadow_enabled:
				vis_shadow_lights += 1
				if n.light_energy <= 0.0001:
					zero_shadow_lights += 1
		elif n is MultiMeshInstance3D:
			var mmi := n as MultiMeshInstance3D
			var mm := mmi.multimesh
			if mm == null or mm.mesh == null:
				continue
			mm_nodes += 1
			var active := 0
			for ii in mm.instance_count:
				var xf := mm.get_instance_transform(ii)
				if xf.basis.x.length_squared() > 0.0001:
					active += 1
			var casts := mmi.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var sc := mm.mesh.get_surface_count()
			surfaces += sc
			if mmi.is_visible_in_tree():
				vis_surf += sc
			if casts:
				shadow_surfaces += sc
			var m_tris := 0
			var m_verts := 0
			for si in sc:
				var arr := mm.mesh.surface_get_arrays(si)
				var v_arr: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
				var i_arr = arr[Mesh.ARRAY_INDEX]
				var vc := v_arr.size()
				var tc := 0
				if i_arr != null and i_arr.size() > 0:
					tc = i_arr.size() / 3
				else:
					non_indexed += 1
					tc = vc / 3
				m_tris += tc * active
				m_verts += vc * active
				var mat: Material = mmi.material_override if mmi.material_override != null else mm.mesh.surface_get_material(si)
				if mat != null:
					var mt := mat.get_class()
					mat_types[mt] = mat_types.get(mt, 0) + 1
					if mat is ShaderMaterial and (mat as ShaderMaterial).shader != null:
						var shader := (mat as ShaderMaterial).shader
						shaders[shader] = shader.resource_path.get_file()
			tris += m_tris
			verts += m_verts
			if casts:
				shadow_tris += m_tris
		elif n is MeshInstance3D:
			var mi: MeshInstance3D = n
			if mi.mesh == null:
				continue
			meshes += 1
			var casts := mi.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var in_enemy := _has_ancestor_script(mi, "Enemy")
			var sc := mi.mesh.get_surface_count()
			surfaces += sc
			if mi.is_visible_in_tree():
				vis_surf += sc
			if casts:
				shadow_surfaces += sc
			var m_tris := 0
			var m_verts := 0
			for si in sc:
				var arr := mi.mesh.surface_get_arrays(si)
				var v_arr: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
				var i_arr = arr[Mesh.ARRAY_INDEX]
				var vc := v_arr.size()
				var tc := 0
				if i_arr != null and i_arr.size() > 0:
					tc = i_arr.size() / 3
				else:
					non_indexed += 1
					tc = vc / 3
				m_tris += tc
				m_verts += vc
				var mat: Material = mi.get_active_material(si)
				if mat != null:
					var mt := mat.get_class()
					mat_types[mt] = mat_types.get(mt, 0) + 1
					if mat is ShaderMaterial and (mat as ShaderMaterial).shader != null:
						var sp: String = (mat as ShaderMaterial).shader.resource_path
						shaders[(mat as ShaderMaterial).shader] = sp.get_file()
						if in_enemy:
							if sp.ends_with("surface_dissolve.gdshader") or (sp.ends_with("surface_local.gdshader") and _shader_has_gone(sp)):
								enemy_discard_surfaces += 1
							elif sp.ends_with("surface_ember.gdshader") or sp.ends_with("surface_cut.gdshader"):
								enemy_ember_cut_surfaces += 1
			tris += m_tris
			verts += m_verts
			if casts:
				shadow_tris += m_tris

	var vt := float(verts) / maxf(float(tris), 1.0)
	var sh_list := shaders.values()
	sh_list.sort()
	print("SCENE %-5s | rooms=%2d | build_ms=%4d | meshes=%4d mm=%3d | surf=%4d (shad=%4d) | tris=%7d (shad=%7d) | verts=%7d (%.2f v/t) | non_idx=%d" % [
		label, rooms, build_ms, meshes, mm_nodes, surfaces, shadow_surfaces, tris, shadow_tris, verts, vt, non_indexed
	])
	print("  LIGHTS %-5s | Area=%2d Spot=%2d Omni=%2d (vis=%2d) Dir=%d | vis_shad=%2d zero_e_shad=%d | doors=%d/%d vis_surf=%4d | decals=%3d gpupart=%2d" % [
		label, lights.AreaLight3D, lights.SpotLight3D, lights.OmniLight3D, vis_omni, lights.DirectionalLight3D, vis_shadow_lights, zero_shadow_lights, vis_doors, total_doors, vis_surf, decals, gpu_parts
	])
	print("  MATS   %-5s | %s | enemy_local_dissolve=%d (ember/cut=%d) | sleep=%d (hid=%d unseen_vis=%d) | cam_near=%.2f | shaders(%d): %s" % [
		label, str(mat_types), enemy_discard_surfaces, enemy_ember_cut_surfaces, sleep_total, sleep_hidden, unseen_sleep_vis, cam_near, sh_list.size(), ", ".join(sh_list)
	])
	return {
		"meshes": meshes, "surfaces": surfaces, "shadow_surfaces": shadow_surfaces,
		"tris": tris, "shadow_tris": shadow_tris, "verts": verts, "non_indexed": non_indexed,
		"lights": lights, "vis_shadow_lights": vis_shadow_lights, "zero_shadow_lights": zero_shadow_lights,
		"vis_omni": vis_omni, "vis_doors": vis_doors, "total_doors": total_doors, "vis_surf": vis_surf,
		"enemy_discard_surfaces": enemy_discard_surfaces, "shaders": sh_list, "build_ms": build_ms,
		"unseen_sleep_vis": unseen_sleep_vis, "cam_near": cam_near,
	}


var _gone_cache := {}

func _shader_has_gone(path: String) -> bool:
	if not _gone_cache.has(path):
		var src := FileAccess.get_file_as_string(path)
		_gone_cache[path] = src.contains("#define GONE")
	return _gone_cache[path]


func _has_ancestor_script(n: Node, class_name_: String) -> bool:
	var cur: Node = n.get_parent()
	while cur != null:
		if class_name_ == "Enemy" and cur is Enemy:
			return true
		var s: Script = cur.get_script() as Script
		if s and s.get_global_name() == class_name_:
			return true
		cur = cur.get_parent()
	return false
