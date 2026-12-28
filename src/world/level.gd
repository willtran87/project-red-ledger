class_name Level
extends Node3D
## One chapter: the rooms, what is in them, what happens, and how it is remembered.
##
## A chapter overrides plan() to lay out rooms, furnish() to fill them and story() to wire events.
## Anything that changes the world for good goes through do(flag), so a checkpoint can replay it.

signal finished
signal lost
signal seen_boss(who: Node3D, name: String)

static var KINDS := {"mail": Mail, "warden": Warden, "clerk": Clerk, "hound": Hound, "drone": Drone, "mass": Mass, "officer": Officer, "counsel": Counsel, "director": Director}

var b: Builder
var env: WorldEnvironment
var player: Player
var enemies: Array[Enemy] = []
const CROWD_THRESHOLD := 12
const EMPTY_CROWD := []
var _crowd_cells: Dictionary[Vector2i, Array] = {}
var _crowd_count := 0
var _crowd_width := 5.0
var pickups: Array[Pickup] = []
var usables: Array = []
var anchors: Array = []
var barrels: Array = []
var breakables: Array[Breakable] = []  ## furniture, glass and the rest. Not targets: nothing should aim at a desk
var _detailed_colliders: Array[StaticBody3D] = []
var extra_targets: Array = []  ## bosses that are not Enemy
var zones: Array = []
var lamps := {}  ## room id -> [Lamp]
var doors := {}
var waves := {}
var arenas := {}
var floor_limit := -30.0
var waters := {}  ## room id -> {y, mesh}
var movers := {}
var over := false
var storms: Array = []
var start_pos := Vector3.ZERO
var start_yaw := 0.0
var objective := ""
var music_id := ""
var secrets := 0
var tally := {"kills": 0, "total": 0, "secrets": 0, "denied": 0, "time": 0.0, "items": 0, "items_total": 0}
var visited := {}
var look := {}  ## Look.environment options

var _flags: Array[String] = []
var _handlers := {}
var _uid := {}
var _dead := {}
var _taken := {}
var _fired := {}
var _turns := {}
var _graves: Array = []
var _pending_foes := {}
var _maps := {}
static var lost_maps := 0  ## how often a walking map had to be put back
var _pvs := {}
var _room_now := ""
var _heat_t := 0.0
var _stop := 0.0
var _targets: Array = []
var _targets_at := -1
var _boxes := {}
var _nav_links: Array[RID] = []
var _regions: Array[RID] = []
var _rebaking := false
var _rebake_pending := 0
var _rebake_again := false
var _rebake_for: Array = []
var _crash: Array = []  ## what is about to break, and why
var _crash_frame := -1
var wet := {}  ## rooms with water on the floor, and how high it was to begin with
var _ground_t := -1.0
const COMPAT_SHADOW_MAX := [0, 3, 4, 6]
const WEB_SHADOW_MAX := [0, 2, 3, 4]
var _shad_t := 0.0
var _shad_cam := Vector3(1e9, 1e9, 1e9)
var _props := {}  ## room id -> [Node3D]
var _portals := {}  ## room id -> {neighbor_id -> {"always": bool, "doors": Array}}
var _vis_now := {}
var _portal_dirty := false

static var _nav_cache := {}
static var _pvs_file_cache := {}
static var _pvs_file_loaded := false
static var _use_disk_cache := true

const PVS_CACHE_PATH := "res://src/levels/pvs_cache.json"
const NAV_CACHE_DIR := "res://src/levels/nav_cache"


func _needs_big_nav() -> bool:
	return true


func plan() -> void:
	pass


func furnish() -> void:
	pass


func story() -> void:
	pass


# ------------------------------------------------------------------ coming into being

func raise_up(progress: Callable) -> void:
	Game.level = self
	var clock := [Time.get_ticks_msec()]
	var lap := func(what: String) -> void:
		if Game.bot:
			print("    %s %d ms" % [what, Time.get_ticks_msec() - clock[0]])
			clock[0] = Time.get_ticks_msec()
	RenderingServer.global_shader_parameter_set("ink_level", 0.0)
	RenderingServer.global_shader_parameter_set("wet_height", -100.0)
	RenderingServer.global_shader_parameter_set("fill_light", Vector3.ZERO)
	Fx.bind(self)
	b = Builder.new(self)
	plan()
	env = Look.environment(look)
	var fc: Color = look.get("fill_color", Color("aebccc")).srgb_to_linear()
	RenderingServer.global_shader_parameter_set("fill_light", Vector3(fc.r, fc.g, fc.b) * look.get("fill", 0.12))
	add_child(env)
	await progress.call(0.1)
	b.build()
	lap.call("rooms")
	await progress.call(0.35)
	player = Player.new()
	player.position = start_pos
	player.yaw = start_yaw
	add_child(player)
	furnish()
	_stack()
	lap.call("furniture")
	_pieces()
	lap.call("pieces")
	await progress.call(0.7)
	await _bake()
	lap.call("navigation")
	await progress.call(0.9)
	await get_tree().physics_frame
	for i in 60:  # on a busy machine the map can take a moment longer
		if _maps.values().all(func(m: RID) -> bool: return NavigationServer3D.map_get_iteration_id(m) > 0 and NavigationServer3D.map_get_closest_point(m, start_pos + Vector3.ONE) != Vector3.ZERO):
			break
		await get_tree().physics_frame
	await _see_rooms()
	lap.call("visibility")
	story()
	lap.call("story")
	if not Game.resume.is_empty() and Game.resume.get("chapter") == Game.chapter:
		_restore(Game.resume)
	elif not Game.carry.is_empty():
		player.unpack(Game.carry, false)
	for r in b.order:
		for l: Lamp in lamps.get(r.id, []):
			l.set_energy(l.level if l.mode != Lamp.OFF else 0.0)
	_merge_static_props()
	_build_portals()
	apply_quality()
	_cull(true)


## Batch static non-breakable props per room, instance repeated intact breakable
## props per room with MultiMeshInstance3D, and merge multi-mesh surfaces inside
## remaining single prop models, preserving indexed geometry and collision bodies.
func _merge_static_props() -> void:
	for r in b.order:
		var room_batch: Array = []
		var inst_candidates: Array = []
		for n: Node3D in _props.get(r.id, []):
			if not is_instance_valid(n):
				continue
			if n.get_meta("merge_static", false):
				if n.visible:
					room_batch.append(n)
			elif not n.get_meta("live", false) and not n.has_meta("gone"):
				inst_candidates.append(n)
		if room_batch.size() >= 1:
			MeshMerge.merge_nodes(r.node, room_batch, "room_props")
		if inst_candidates.size() >= 1:
			PropInstancer.batch_room(r.node, inst_candidates)


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and b:
		b.forget()


func _exit_tree() -> void:
	Mats.clear_spares()
	for group: Array in _pending_foes.values():
		for enemy: Enemy in group:
			enemy.free()
	_pending_foes.clear()
	Engine.time_scale = 1.0
	var rids_ := _nav_links + _regions
	_nav_links = []
	_regions = []
	for m: RID in rids_:
		NavigationServer3D.free_rid(m)
	var freed_maps := {}
	for m: RID in _maps.values():
		if not freed_maps.has(m):
			freed_maps[m] = true
			NavigationServer3D.free_rid(m)


func apply_quality() -> void:
	if env == null:
		return
	var q: int = Game.settings.quality
	var e := env.environment
	# Lean: the extras you would only miss side by side, given up before the picture is made any softer.
	var lean: bool = Game.lean and Game.settings.hold_60
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	Lamp.near = -9.0 if lean else [-9.0, 0.0, 3.0, 14.0][q]
	if compat:
		e.sdfgi_enabled = false
		e.ssil_enabled = false
		e.ssr_enabled = false
		e.volumetric_fog_enabled = false
		e.ssao_enabled = false
		e.fog_enabled = q >= 1
		e.glow_enabled = q >= 2
		e.ambient_light_energy = look.get("ambient_energy", 0.1) * 2.2
	else:
		e.sdfgi_enabled = q >= 2 and look.get("gi", true)
		e.ssil_enabled = q >= 2 and not lean
		e.ssr_enabled = q >= 1
		e.volumetric_fog_enabled = q >= 1
		e.ssao_enabled = true
		e.ssr_max_steps = 20 if lean else [16, 24, 40, 72][q]
		# How finely the air is cut up, and how often the bounced light looks at the lamps again.
		RenderingServer.environment_set_volumetric_fog_volume_size(48 if lean else [48, 48, 64, 96][q], 48 if lean else [48, 48, 64, 96][q])
		RenderingServer.environment_set_sdfgi_frames_to_update_light(RenderingServer.ENV_SDFGI_UPDATE_LIGHT_IN_2_FRAMES if q == 3 else RenderingServer.ENV_SDFGI_UPDATE_LIGHT_IN_4_FRAMES)
		if not e.sdfgi_enabled:
			e.ambient_light_energy = look.get("ambient_energy", 0.1) * 2.2
	e.tonemap_exposure = look.get("exposure", 1.15) * Game.settings.brightness
	for list: Array in lamps.values():
		for l: Lamp in list:
			if l.light and l.has_meta("shadow"):
				l.light.shadow_enabled = l.get_meta("shadow") and q >= 1
				if l.twin:
					l.twin.shadow_enabled = l.light.shadow_enabled
	_update_compat_shadows(true)


## WebGL 2 has no static shadow cache, so cap simultaneously shadow-casting
## lamps to the nearest N around the camera while keeping all illumination on.
func _update_compat_shadows(force := false) -> void:
	if RenderingServer.get_current_rendering_method() != "gl_compatibility":
		return
	if player == null or not is_instance_valid(player):
		return
	var cam := get_viewport().get_camera_3d()
	var cp := cam.global_position if cam else player.eye()
	if not force and cp.distance_squared_to(_shad_cam) < 2.25:
		return
	_shad_cam = cp
	var q: int = clampi(int(Game.settings.quality), 0, 3)
	var budget: int = WEB_SHADOW_MAX[q] if Game.is_web() else COMPAT_SHADOW_MAX[q]
	var see: Dictionary = _vis_now if not _vis_now.is_empty() else _pvs.get(_room_now, {})
	var cands: Array = []
	for rid: String in lamps:
		var room_vis := see.is_empty() or see.has(rid)
		var in_cur := rid == _room_now
		for l: Lamp in lamps[rid]:
			if not is_instance_valid(l) or l.light == null or not l.get_meta("shadow", false):
				continue
			if not room_vis or budget <= 0 or not l.light.visible or l.light.light_energy <= 0.01:
				if l.light.shadow_enabled:
					l.light.shadow_enabled = false
				continue
			var d2 := cp.distance_squared_to(l.global_position)
			if d2 > 256.0:
				if l.light.shadow_enabled:
					l.light.shadow_enabled = false
				continue
			var score := d2 * (0.25 if in_cur else 1.0)
			if l.light.shadow_enabled:
				score *= 0.55
			cands.append([score, l.light])
	cands.sort_custom(func(a: Array, z: Array) -> bool: return a[0] < z[0])
	for i in cands.size():
		var lt := cands[i][1] as Light3D
		var want := i < budget
		if lt.shadow_enabled != want:
			lt.shadow_enabled = want


## Where people can walk. Baked once for ordinary bodies and once for large ones.
func _bake() -> void:
	var key: String = Game.CHAPTERS[Game.chapter].id if Game.chapter < Game.CHAPTERS.size() else "test"
	var sizes: Array = [false, true] if _needs_big_nav() else [false]
	if _use_disk_cache and Game.is_web() and key != "test" and not _nav_cache.has(key):
		var loaded: Array = []
		var ok := true
		for big: bool in sizes:
			var path := "%s/%s_%s.res" % [NAV_CACHE_DIR, key, "big" if big else "std"]
			if not ResourceLoader.exists(path):
				ok = false
				break
			var res := load(path)
			if not (res is NavigationMesh) or (res as NavigationMesh).get_polygon_count() == 0:
				ok = false
				break
			loaded.append(res)
		if ok:
			_nav_cache[key] = loaded
	var src: NavigationMeshSourceGeometryData3D = null
	if not _nav_cache.has(key):
		src = NavigationMeshSourceGeometryData3D.new()
		var probe := _probe()
		NavigationServer3D.parse_source_geometry_data(probe, src, self)
	var left := [0]
	for big: bool in sizes:
		_lay_map(big)
		var region := _regions[-1]
		if _nav_cache.has(key):
			NavigationServer3D.region_set_navigation_mesh(region, _nav_cache[key][1 if big else 0])
			continue
		var nm := _mesh_for(big)
		left[0] += 1
		NavigationServer3D.bake_from_source_geometry_data_async(nm, src, func() -> void:
			NavigationServer3D.region_set_navigation_mesh(region, nm)
			left[0] -= 1)
		if not has_meta("nav"):
			set_meta("nav", [])
		get_meta("nav").append(nm)
		if Game.is_web() and not big:
			await get_tree().process_frame
	while left[0] > 0:
		await get_tree().process_frame
	if not _needs_big_nav():
		_maps[true] = _maps[false]
	if has_meta("nav") and key != "test":
		_nav_cache[key] = get_meta("nav")
	var made: Array = _nav_cache[key] if _nav_cache.has(key) else get_meta("nav", [])
	for i in mini(made.size(), sizes.size()):
		await _make_sure(i, made[i])
	for l: Dictionary in get_meta("links", []):
		_add_link(l)


func _lay_map(big: bool) -> void:
	var cs := 0.25 if Game.is_web() else 0.2
	var map := NavigationServer3D.map_create()
	NavigationServer3D.map_set_up(map, Vector3.UP)
	NavigationServer3D.map_set_cell_size(map, cs)
	NavigationServer3D.map_set_cell_height(map, 0.2)
	NavigationServer3D.map_set_active(map, true)
	_maps[big] = map
	var region := NavigationServer3D.region_create()
	NavigationServer3D.region_set_map(region, map)
	_regions.append(region)


## With the engine's background updates on, about one new map in twenty never came up, and nobody of that size could
## find a way anywhere. They are off now (project.godot). This looks anyway, and lays a map that is stuck again.
func _make_sure(i: int, nm: NavigationMesh) -> void:
	if nm.get_polygon_count() == 0:
		return
	var on := Vector3.ZERO
	var poly := nm.get_polygon(nm.get_polygon_count() / 2)
	for v in poly:
		on += nm.vertices[v] / poly.size()
	for turn in 60:
		await get_tree().physics_frame
		if not is_inside_tree():
			return
		var map: RID = _maps[i == 1]
		if NavigationServer3D.map_get_iteration_id(map) > 0 and NavigationServer3D.map_get_closest_point(map, on).distance_to(on) < 1.0:
			return
		if turn % 12 == 11:
			lost_maps += 1
			NavigationServer3D.free_rid(_regions[i])
			NavigationServer3D.free_rid(_maps[i == 1])
			_lay_map(i == 1)
			_regions[i] = _regions.pop_back()
			NavigationServer3D.region_set_navigation_mesh(_regions[i], nm)
	push_error("The %s walking map never came up" % ("large" if i == 1 else "normal"))


func _probe() -> NavigationMesh:
	var probe := NavigationMesh.new()
	probe.geometry_parsed_geometry_type = NavigationMesh.PARSED_GEOMETRY_STATIC_COLLIDERS
	probe.geometry_source_geometry_mode = NavigationMesh.SOURCE_GEOMETRY_GROUPS_EXPLICIT
	probe.geometry_source_group_name = "navmesh"
	probe.geometry_collision_mask = Combat.WORLD | Combat.FENCE
	return probe


func _mesh_for(big: bool, force_web := false) -> NavigationMesh:
	var web := force_web or Game.is_web()
	var nm := NavigationMesh.new()
	nm.cell_size = 0.25 if web else 0.2
	nm.cell_height = 0.2
	nm.agent_radius = 1.0 if big else 0.4
	if web:
		nm.agent_radius = ceilf(nm.agent_radius / 0.25) * 0.25
	nm.agent_height = 2.0
	nm.agent_max_climb = 0.4
	nm.agent_max_slope = 48.0
	nm.region_min_size = 4.0
	return nm


## Something big has moved: work out again where people can walk, in the background.
## Ways that were only there to bridge the gap meanwhile are closed once that is done.
func rebake(done_with: Array = []) -> void:
	_rebake_for.append_array(done_with)
	if _rebaking:
		_rebake_again = true
		return
	_rebaking = true
	get_tree().physics_frame.connect(_start_rebake, CONNECT_ONE_SHOT)


func _start_rebake() -> void:
	if not is_inside_tree():
		return
	var src := NavigationMeshSourceGeometryData3D.new()
	NavigationServer3D.parse_source_geometry_data(_probe(), src, self)
	var spent := _rebake_for.duplicate()
	_rebake_for.clear()
	_rebake_pending = _regions.size()
	if Game.is_web():
		get_tree().process_frame.connect(_bake_region.bind(0, src, spent), CONNECT_ONE_SHOT)
	else:
		for i in _regions.size():
			_bake_region(i, src, spent)


## Bound callbacks expire with the level. A retry can unload it during any bake.
func _bake_region(i: int, src: NavigationMeshSourceGeometryData3D, spent: Array) -> void:
	if not is_inside_tree() or i >= _regions.size():
		return
	if Game.is_web() and i + 1 < _regions.size():
		get_tree().process_frame.connect(_bake_region.bind(i + 1, src, spent), CONNECT_ONE_SHOT)
	var nm := _mesh_for(i == 1)
	NavigationServer3D.bake_from_source_geometry_data_async(nm, src, _region_ready.bind(_regions[i], nm, spent))


func _region_ready(region: RID, nm: NavigationMesh, spent: Array) -> void:
	if not is_inside_tree():
		return
	if region in _regions:
		NavigationServer3D.region_set_navigation_mesh(region, nm)
	_rebake_pending -= 1
	if _rebake_pending > 0:
		return
	for id: String in spent:
		open_way(id, false)
	_rebaking = false
	if _rebake_again:
		_rebake_again = false
		rebake()


## A way through that navigation cannot see: a drop, or a gap that opens.
func way(id: String, from: Vector3, to: Vector3, both := true, on := true) -> void:
	if not has_meta("links"):
		set_meta("links", [])
	get_meta("links").append({"id": id, "a": from, "b": to, "both": both, "on": on, "rids": []})


func _add_link(l: Dictionary) -> void:
	var seen_maps := {}
	for map: RID in _maps.values():
		if seen_maps.has(map):
			continue
		seen_maps[map] = true
		var r := NavigationServer3D.link_create()
		NavigationServer3D.link_set_map(r, map)
		NavigationServer3D.link_set_start_position(r, l.a)
		NavigationServer3D.link_set_end_position(r, l.b)
		NavigationServer3D.link_set_bidirectional(r, l.both)
		NavigationServer3D.link_set_enabled(r, l.on)
		l.rids.append(r)
		_nav_links.append(r)


func open_way(id: String, on: bool) -> void:
	for l: Dictionary in get_meta("links", []):
		if l.id == id:
			l.on = on
			for r: RID in l.rids:
				NavigationServer3D.link_set_enabled(r, on)


func route(from: Vector3, to: Vector3, big := false) -> PackedVector3Array:
	return NavigationServer3D.map_get_path(_maps[big], from, to, true)


func near_floor(p: Vector3, big := false) -> Vector3:
	return NavigationServer3D.map_get_closest_point(_maps[big], p)


# ------------------------------------------------------------------ what can be seen from where

static func _ensure_pvs_file_cache() -> void:
	if _pvs_file_loaded:
		return
	_pvs_file_loaded = true
	if not FileAccess.file_exists(PVS_CACHE_PATH):
		return
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(PVS_CACHE_PATH))
	if parsed is Dictionary:
		_pvs_file_cache = parsed


## Uses pre-baked PVS cache when available and complete; otherwise casts lines live.
func _see_rooms() -> void:
	if _use_disk_cache and Game.chapter < Game.CHAPTERS.size():
		_ensure_pvs_file_cache()
		var key: String = Game.CHAPTERS[Game.chapter].id
		if _pvs_file_cache.has(key) and _pvs_file_cache[key] is Dictionary:
			var entry: Dictionary = _pvs_file_cache[key]
			var all_present := true
			for r in b.order:
				if not entry.has(r.id) or not (entry[r.id] is Array):
					all_present = false
					break
			if all_present:
				for r in b.order:
					var vis := {r.id: true}
					for v: Variant in entry[r.id]:
						if v is String:
							vis[v] = true
					_pvs[r.id] = vis
				return
	await _see_rooms_live()


## Casts lines between every pair of rooms and remembers which can see each other.
func _see_rooms_live() -> void:
	var double_sided: Array[ConcavePolygonShape3D] = []
	for r in b.order:
		for cs: CollisionShape3D in r.node.find_children("*", "CollisionShape3D", true, false):
			if cs.shape is ConcavePolygonShape3D:
				var conc := cs.shape as ConcavePolygonShape3D
				if not conc.backface_collision:
					conc.backface_collision = true
					double_sided.append(conc)
	if not double_sided.is_empty():
		await get_tree().physics_frame
	var space := get_world_3d().direct_space_state
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var skip: Array[RID] = [player.get_rid()]
	for d: Door in doors.values():
		skip.append_array(d.rids())
	# Glass, and anything else that may not be there later, hides nothing.
	for k in breakables:
		k.collision_layer = 0
	var spots := {}
	for r in b.order:
		_pvs[r.id] = {r.id: true}
		var list := []
		var tries := 0
		while list.size() < 240 and tries < 2400:
			tries += 1
			var p := Vector2(rng.randf_range(r.aabb.position.x, r.aabb.end.x), rng.randf_range(r.aabb.position.y, r.aabb.end.y))
			if Geometry2D.is_point_in_polygon(p, r.poly):
				list.append(Vector3(p.x, r.y + minf(r.h - 0.3, 1.6 if list.size() % 3 == 0 else rng.randf_range(0.3, r.h - 0.3)), p.y))
		spots[r.id] = list
	for i in b.order.size():
		for j in range(i + 1, b.order.size()):
			var a: String = b.order[i].id
			var c: String = b.order[j].id
			var touch := false
			for e: Dictionary in b.order[i].edges:
				if e.other == b.order[j] and (e.open or not e.holes.is_empty()):
					touch = true
			if not touch:
				for k in 900:  # a missed pair is a room that is not drawn while you look into it
					var p: Vector3 = spots[a][rng.randi() % spots[a].size()]
					var q: Vector3 = spots[c][rng.randi() % spots[c].size()]
					if p.distance_to(q) > 95.0:
						continue
					var rq := PhysicsRayQueryParameters3D.create(p, q, Combat.WORLD, skip)
					var h := space.intersect_ray(rq)
					if h.is_empty() or h.collider.get_meta("kind", "") == "glass" or h.collider.has_meta("small"):
						touch = true
						break
			if touch:
				_pvs[a][c] = true
				_pvs[c][a] = true
	for conc in double_sided:
		conc.backface_collision = false
	for k in breakables:
		k.shown(k.there)


func portal_changed() -> void:
	_portal_dirty = true


func _build_portals() -> void:
	_portals.clear()
	for r in b.order:
		_portals[r.id] = {}
	var add_edge := func(a: String, c: String, always: bool, d: Door) -> void:
		if not _portals.has(a) or not _portals.has(c) or a == c:
			return
		for pair: Array in [[a, c], [c, a]]:
			var u: String = pair[0]
			var v: String = pair[1]
			if not _portals[u].has(v):
				_portals[u][v] = {"always": false, "doors": []}
			var entry: Dictionary = _portals[u][v]
			if always:
				entry.always = true
			if d != null and not (entry.doors as Array).has(d):
				(entry.doors as Array).append(d)
	for r in b.order:
		for e: Dictionary in r.edges:
			if e.other == null:
				continue
			if e.open:
				add_edge.call(r.id, e.other.id, true, null)
			for q: Dictionary in e.holes:
				if q.window:
					add_edge.call(r.id, e.other.id, true, null)
	for d: Door in doors.values():
		if is_instance_valid(d) and d.rooms.size() >= 2:
			add_edge.call(d.rooms[0], d.rooms[1], not d.opaque, d if d.opaque else null)


func reveal(a: String, c: String) -> void:
	_pvs[a][c] = true
	_pvs[c][a] = true
	if _portals.has(a) and _portals.has(c):
		for pair: Array in [[a, c], [c, a]]:
			var u: String = pair[0]
			var v: String = pair[1]
			if not _portals[u].has(v):
				_portals[u][v] = {"always": true, "doors": []}
			else:
				_portals[u][v].always = true
	_portal_dirty = true


func _cull(force := false) -> void:
	var cam := get_viewport().get_camera_3d()
	var r := b.room_at(cam.global_position if cam else player.eye())
	if r == null:
		return
	player.room = r
	visited[r.id] = true
	if r.id == _room_now and not force and not _portal_dirty:
		return
	_room_now = r.id
	_portal_dirty = false
	var pvs_set: Dictionary = _pvs.get(r.id, {r.id: true})
	var see := {}
	if _portals.is_empty() or _portals.get(r.id, {}).is_empty():
		see = pvs_set
	else:
		var reachable := {r.id: true}
		var queue: Array[String] = [r.id]
		var qi := 0
		while qi < queue.size():
			var u := queue[qi]
			qi += 1
			var adj: Dictionary = _portals.get(u, {})
			for v: String in adj:
				if reachable.has(v):
					continue
				var edge: Dictionary = adj[v]
				var open_now: bool = edge.always
				if not open_now:
					for d: Door in edge.doors:
						if is_instance_valid(d) and not d.blocks_sight():
							open_now = true
							break
				if open_now:
					reachable[v] = true
					queue.append(v)
		for id: String in pvs_set:
			if id == r.id or reachable.has(id):
				see[id] = true
	_vis_now = see
	for o in b.order:
		o.node.visible = see.has(o.id)
	for d: Door in doors.values():
		if is_instance_valid(d):
			d.visible = see.has(d.rooms[0]) or see.has(d.rooms[1])
	for e in enemies:
		if is_instance_valid(e) and e.state == Enemy.SLEEP:
			if e._room == "":
				var er: Builder.Room = b.room_at(e.global_position)
				e._room = er.id if er else "-"
			e.visible = e._room == "-" or see.has(e._room)
	_update_compat_shadows(true)


func in_sight(room: String) -> bool:
	return _vis_now.has(room) if not _vis_now.is_empty() else _pvs.get(_room_now, {}).has(room)


# ------------------------------------------------------------------ placing things

func uid(kind: String) -> String:
	_uid[kind] = _uid.get(kind, 0) + 1
	return "%s%d" % [kind, _uid[kind]]


func at(room: String, x: float, z: float, up := 0.0) -> Vector3:
	return Vector3(x, b.rooms[room].y + up, z)


static func bounds(n: Node3D) -> AABB:
	var out := AABB()
	var first := true
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		var xf := Transform3D()
		var k: Node = mi
		while k != n and k is Node3D:
			xf = (k as Node3D).transform * xf
			k = k.get_parent()
		var a := xf * mi.mesh.get_aabb()
		out = a if first else out.merge(a)
		first = false
	return out


## opt: up, solid ("box", "mesh", "" or [w, h, d]), kind, scale, tilt, nav, folder, live (moves, so light it as an actor)
func prop(room: String, name: String, x: float, z: float, deg := 0.0, opt := {}) -> Node3D:
	var r: Builder.Room = b.rooms[room]
	var path: String = opt.get("folder", "props") + "/" + name
	var n := Mats.model(path, "local" if opt.get("live", false) else "")
	n.position = Vector3(x, r.y + opt.get("up", 0.0), z)
	n.rotation = Vector3(deg_to_rad(opt.get("tilt", 0.0)), deg_to_rad(deg), deg_to_rad(opt.get("roll", 0.0)))
	if opt.has("scale"):
		n.scale = Vector3.ONE * opt.scale
	r.node.add_child(n)
	n.set_meta("prop", name)
	var live: bool = opt.get("live", false)
	var cond: bool = opt.has("when") or opt.has("until")
	n.set_meta("live", live)
	n.set_meta("cond", cond)
	# A reading table's full bounds include two lamps and stacks of paper.
	# Only the tabletop supports documents and blocks the player's reach.
	var solid: Variant = opt.get("solid", [3.0, 0.774, 1.1] if name == "reading_table" else "box")
	var none: bool = solid is String and solid == ""
	var frail: bool = Breakable.can(name) and not opt.get("steady", false)
	var flat_scatter := name in ["paper_drift", "paper_pile_a", "paper_pile_b", "paper_pile_c", "desk_clutter_a", "desk_clutter_b", "desk_clutter_c"]
	var no_shadow: bool = opt.get("noshadow", false) or (RenderingServer.get_current_rendering_method() == "gl_compatibility" and (flat_scatter or (frail and Breakable.TABLE[name].get("light", false))))
	fit(n, (1 << 16) if live else r.layer, live, no_shadow)
	if not _props.has(room):
		_props[room] = []
	_props[room].append(n)
	if not frail and not live and not cond:
		n.set_meta("merge_static", true)
	if none and not frail:
		_when(n, opt)
		return n
	var body: StaticBody3D
	if frail:
		body = Breakable.new()
		body.setup(name, n, room)
		if none:
			body.lighten()
		if opt.has("hangs"):
			body.hang(opt.hangs)
		body.clear_of_light()
		add_breakable(body, opt.get("id", "%s@%.1f,%.1f,%.1f/%d" % [name, x, z, opt.get("up", 0.0), roundi(deg)]))
	else:
		body = StaticBody3D.new()
		body.collision_layer = Combat.WORLD
		body.collision_mask = 0
	if not frail or opt.has("kind"):
		body.set_meta("kind", opt.get("kind", "metal"))
	if solid is String and solid == "mesh":
		mesh_shapes(body, n)
		if frail:
			body.box = bounds(n)
	else:
		var box: AABB
		if solid is Array:
			box = AABB(Vector3(-solid[0] * 0.5, 0, -solid[2] * 0.5), Vector3(solid[0], solid[1], solid[2]))
		else:
			if not _boxes.has(path):
				_boxes[path] = bounds(n)
			box = _boxes[path]
		var sh := BoxShape3D.new()
		sh.size = box.size.max(Vector3.ONE * 0.05)
		var cs := CollisionShape3D.new()
		cs.shape = sh
		cs.position = box.get_center()
		body.add_child(cs)
		if frail:
			body.box = box
			body.shape = cs
		if box.size.y < 1.4:
			body.set_meta("small", true)
	if opt.get("nav", true) and not none:
		body.add_to_group("navmesh")
	n.add_child(body)
	n.set_meta("body", body)
	if Game.is_web() and solid is String and solid == "mesh":
		if name == "reception_counter" or name == "lift_cage":
			_use_movement_shell(body)
	_when(n, opt)
	return n


class MovementShell:
	extends StaticBody3D

	func _init() -> void:
		collision_layer = Combat.FENCE
		collision_mask = 0

	func panel(size: Vector3, pos: Vector3, turn := Basis.IDENTITY) -> void:
		var shape := BoxShape3D.new()
		shape.size = size
		var c := CollisionShape3D.new()
		c.shape = shape
		c.transform = Transform3D(turn, pos)
		add_child(c)


## Keep the detailed mesh for shots, sight, debris and navigation. Character
## sweeps against these two props can take over 100 ms in Web GodotPhysics.
func _use_movement_shell(body: StaticBody3D) -> void:
	if body is Breakable:
		body.build_counter_shell()
	else:
		_lift_shell(body)
	_detailed_colliders.append(body)
	player.add_collision_exception_with(body)
	for e in enemies:
		e.add_collision_exception_with(body)


## Dimensions in lift_cage model space, open towards +Z.
func _lift_shell(body: StaticBody3D) -> void:
	var shell := MovementShell.new()
	body.add_child(shell)
	shell.panel(Vector3(3, 0.11, 3), Vector3(0, -0.055, 0))
	shell.panel(Vector3(3, 0.03, 3), Vector3(0, 2.785, 0))
	shell.panel(Vector3(3, 2.8, 0.11), Vector3(0, 1.4, -1.445))
	for side in [-1, 1]:
		shell.panel(Vector3(0.11, 2.8, 3), Vector3(side * 1.445, 1.4, 0))
	shell.panel(Vector3(2.8, 0.20, 0.10), Vector3(0, 2.7, 1.445))
	shell.panel(Vector3(0.14, 0.42, 0.26), Vector3(1.33, 1.32, 0.95))


## Which light a model takes, how far off it is still drawn, and whether it throws a shadow.
static func fit(n: Node3D, layers: int, live := false, noshadow := false) -> void:
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		mi.layers = layers
		mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC if live else GeometryInstance3D.GI_MODE_STATIC
		var big := mi.mesh.get_aabb().size.length()
		mi.visibility_range_end = clampf(big * 45.0, 26.0, 140.0)
		if big < 0.5 or noshadow:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Solid in the shape of the model itself, with a shelf and back column for the tube station.
func mesh_shapes(body: StaticBody3D, n: Node3D) -> void:
	var pname := str(n.get_meta("prop", ""))
	if pname == "tube_station":
		var bb := bounds(n)
		var shelf_y := clampf(0.84, bb.position.y + 0.05, bb.end.y)
		var lower := BoxShape3D.new()
		lower.size = Vector3(bb.size.x, shelf_y - bb.position.y, bb.size.z).max(Vector3.ONE * 0.05)
		var cs_lo := CollisionShape3D.new()
		cs_lo.shape = lower
		cs_lo.position = Vector3(bb.get_center().x, bb.position.y + lower.size.y * 0.5, bb.get_center().z)
		body.add_child(cs_lo)
		var back_d := bb.size.z * 0.33
		var back := BoxShape3D.new()
		back.size = Vector3(bb.size.x, bb.end.y - shelf_y, back_d).max(Vector3.ONE * 0.05)
		var cs_bk := CollisionShape3D.new()
		cs_bk.shape = back
		cs_bk.position = Vector3(bb.get_center().x, shelf_y + back.size.y * 0.5, bb.position.z + back_d * 0.5)
		body.add_child(cs_bk)
		return
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		if not mi.visible:
			continue
		var key := mi.mesh.get_rid()
		if not _boxes.has(key):
			_boxes[key] = mi.mesh.create_trimesh_shape()
		var cs := CollisionShape3D.new()
		cs.shape = _boxes[key]
		body.add_child(cs)
		var xf := Transform3D()
		var k: Node = mi
		while k != n:
			xf = (k as Node3D).transform * xf
			k = k.get_parent()
		cs.transform = xf


## Things that are only there before or after something has happened.
func _when(n: Node3D, opt: Dictionary) -> void:
	if opt.has("when"):
		show_thing(n, false)
		on(opt.when, func(_i: bool) -> void: show_thing(n, true))
	if opt.has("until"):
		on(opt.until, func(_i: bool) -> void: show_thing(n, false))


static func show_thing(n: Node3D, yes: bool) -> void:
	if not is_instance_valid(n):
		return
	n.visible = yes and not n.has_meta("gone")
	PropInstancer.set_node_visible(n, n.visible)
	for c: StaticBody3D in n.find_children("*", "StaticBody3D", true, false):
		if c is Breakable:
			c.shown(yes)
		elif c is MovementShell:
			c.collision_layer = Combat.FENCE if yes else 0
		else:
			c.collision_layer = Combat.WORLD if yes else 0


## Stand something with its back to a wall. side: n, s, e or w. along: the other coordinate.
func wall(room: String, name: String, side: String, along: float, opt := {}) -> Node3D:
	var r: Builder.Room = b.rooms[room]
	var path: String = opt.get("folder", "props") + "/" + name
	if not _boxes.has(path):
		var m := Mats.model(path, "")
		_boxes[path] = bounds(m)
		m.free()
	var back: float = -(_boxes[path] as AABB).position.z + Builder.WALL + opt.get("out", 0.035)
	var a := r.aabb
	match side:
		"n":
			return prop(room, name, along, a.position.y + back, 0.0, opt)
		"s":
			return prop(room, name, along, a.end.y - back, 180.0, opt)
		"w":
			return prop(room, name, a.position.x + back, along, 90.0, opt)
	return prop(room, name, a.end.x - back, along, -90.0, opt)


## Several of the same thing in a row. step: how far apart, along its own right.
func row(room: String, name: String, x: float, z: float, deg: float, n: int, step: float, opt := {}) -> void:
	var u := Basis(Vector3.UP, deg_to_rad(deg)).x
	for i in n:
		prop(room, name, x + u.x * step * i, z + u.z * step * i, deg, opt)


func lamp(room: String, l: Lamp) -> Lamp:
	if not lamps.has(room):
		lamps[room] = []
	lamps[room].append(l)
	if l.light:
		l.set_meta("shadow", l.light.shadow_enabled)
	return l


func troffer(room: String, x: float, z: float, col := Color("fff0dc"), e := 2.2, opt := {}) -> Lamp:
	var r: Builder.Room = b.rooms[room]
	var l := lamp(room, Lamp.troffer(r, Vector3(x, r.y + r.h, z), col, e, opt.get("long", true), opt.get("turned", false), opt.get("shadow", true)))
	l.mode = opt.get("mode", Lamp.STEADY)
	if not _props.has(room):
		_props[room] = []
	for ch in l.get_children():
		if ch is MeshInstance3D and ch.get_meta("merge_static", false):
			_props[room].append(ch)
	_fitting(room, l, Vector3(1.24, 0.08, 0.64) if opt.get("long", true) else Vector3(0.64, 0.08, 0.64))
	return l


## Ceiling lights can be shot out. One that lit the room goes on doing so, badly.
func _fitting(room: String, l: Lamp, size: Vector3) -> void:
	var k := Breakable.new()
	k.setup("fitting", l, room)
	k.on_break = func(_n: int, _i: bool) -> void: l.damage(0.4 if l.light else 0.0)
	k.fill(AABB(size * Vector3(-0.5, -1.0, -0.5), size))
	add_breakable(k, "fitting@%.1f,%.1f" % [l.position.x, l.position.z])
	l.add_child(k)


## A fitting that glows but lights nothing: cheap, for filling out a ceiling.
func dummy_troffer(room: String, x: float, z: float, turned := false, on := true) -> void:
	var r: Builder.Room = b.rooms[room]
	var g := Geo.new()
	var s := Vector3(0.62, 0.03, 1.24) if turned else Vector3(1.24, 0.03, 0.62)
	var l := Lamp.new()
	l.position = Vector3(x, r.y + r.h, z)
	r.node.add_child(l)
	g.box("paint_white", Transform3D(Basis(), Vector3(0, -0.012, 0)), s, 0.004, "", "+y")
	if not _props.has(room):
		_props[room] = []
	for fm in g.build(l, r.layer, false):
		fm.set_meta("merge_static", true)
		_props[room].append(fm)
	var f := Geo.new()
	f.rect("lamp_white" if on else "lamp_dead", Vector3(-s.x * 0.46, -0.029, -s.z * 0.46), Vector3(s.x * 0.92, 0, 0), Vector3(0, 0, s.z * 0.92))
	l.shell = f.build(l, r.layer, false)[0]
	lamp(room, l)
	_fitting(room, l, Vector3(s.x, 0.08, s.z))


func bulb(room: String, x: float, z: float, up: float, col: Color, e: float, reach: float, shadow := false) -> Lamp:
	return lamp(room, Lamp.bulb(b.rooms[room], at(room, x, z, up), col, e, reach, shadow))


func spot(room: String, from: Vector3, aim: Vector3, col: Color, e: float, reach: float, angle: float, shadow := true) -> Lamp:
	return lamp(room, Lamp.spot(b.rooms[room], from, aim, col, e, reach, angle, shadow))


func beacon(room: String, x: float, z: float, up := -1.0) -> Lamp:
	var r: Builder.Room = b.rooms[room]
	return lamp(room, Lamp.beacon(r, Vector3(x, r.y + (r.h - 0.06 if up < 0.0 else up), z)))


## Fade every light in some rooms. level 1 is normal, 0 is out.
func dim(ids: Array, to: float, secs := 0.0) -> void:
	for id: String in ids:
		for l: Lamp in lamps.get(id, []):
			if secs <= 0.0:
				l.level = to
				l.set_energy(to if l.mode != Lamp.OFF else 0.0)
			else:
				create_tween().tween_property(l, "level", to, secs)


func text(room: String, words: String, pos: Vector3, deg: float, size: float, col := Color.WHITE, opt := {}) -> Label3D:
	var r: Builder.Room = b.rooms[room]
	var l := Label3D.new()
	l.text = words
	l.font = load("res://assets/fonts/%s.woff2" % ("DejaVuSansMono" if opt.get("mono", false) else "Inter"))
	l.font_size = 96
	l.pixel_size = size / 96.0
	l.outline_size = 0
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	var want_shaded: bool = opt.get("shaded", true)
	l.modulate = Color(col.r * 0.78, col.g * 0.78, col.b * 0.78, col.a) if (compat and want_shaded) else col
	l.shaded = false if compat else want_shaded
	l.double_sided = false
	l.alpha_cut = Label3D.ALPHA_CUT_DISABLED
	l.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	l.horizontal_alignment = opt.get("align", HORIZONTAL_ALIGNMENT_CENTER)
	l.width = opt.get("width", 0.0) / l.pixel_size
	if l.width > 0.0:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.line_spacing = opt.get("gap", -8.0)
	l.position = pos
	l.rotation = Vector3(deg_to_rad(opt.get("tilt", 0.0)), deg_to_rad(deg), 0)
	l.layers = (1 << 19) if compat else r.layer
	l.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	l.visibility_range_end = maxf(size * 160.0, 18.0)
	r.node.add_child(l)
	return l


## A painted panel with lettering. Position and angle are local to the mount, if supplied.
func sign_(room: String, words: String, pos: Vector3, deg: float, h := 0.3, mat := "paint_dark", col := Color("f4f1ea"), mount: Node3D = null) -> void:
	var r: Builder.Room = b.rooms[room]
	var w := 0.0
	for line in words.split("\n"):
		w = maxf(w, line.length() * h * 0.36)
	var n := words.count("\n") + 1
	var bs := Basis(Vector3.UP, deg_to_rad(deg))
	var g := Geo.new()
	g.box(mat, Transform3D(bs, pos), Vector3(w + h * 0.8, h * (0.75 + 0.62 * n), 0.03), 0.006)
	var label := text(room, words, pos + bs.z * 0.018, deg, h * 0.55, col)
	if mount:
		# Keep both pieces out of the room's static mesh batch.
		var plate := g.build(mount, r.layer, false)[0]
		plate.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		label.reparent(plate, false)
		return
	if not _props.has(room):
		_props[room] = []
	for sm in g.build(r.node, r.layer, false):
		sm.set_meta("merge_static", true)
		_props[room].append(sm)


## The Model's handwriting. Appears a letter at a time the first time you come near.
func ink(room: String, words: String, pos: Vector3, deg: float, size := 0.3, width := 0.0, near := 9.0, on_entry_after := "") -> Label3D:
	var l := text(room, words, pos, deg, size, Color(0.95, 0.03, 0.06), {"mono": true, "shaded": false, "width": width, "gap": 0.0})
	l.modulate = Color(0.75, 0.02, 0.04)
	if near > 0.0:
		var full := words
		l.text = ""
		zones.append({"id": uid("z"), "ink": l, "room": room, "pos": pos, "near": near, "on_entry_after": on_entry_after, "fn": func(instant: bool) -> void:
			if instant:
				l.text = full
				return
			for i in full.length() + 1:
				if not is_instance_valid(l):
					return
				l.text = full.substr(0, i)
				if i % 2 == 0:
					Sfx.at("ui_type", pos, -4.0)
				await get_tree().create_timer(0.034).timeout})
	return l


func item(room: String, name: String, x: float, z: float, opt := {}) -> Pickup:
	if int(opt.get("many", 0)) > 0 and Game.difficulty > 4 - int(opt.many):
		return null
	var p := Pickup.new()
	p.what = name
	p.id = uid("i")
	p.room_layer = b.rooms[room].layer
	p.position = at(room, x, z, opt.get("up", 0.0))
	p.opt = opt
	b.rooms[room].node.add_child(p)
	pickups.append(p)
	if p.counts():
		tally.items_total += 1
	return p


## Build the skeleton off-tree. Assign IDs, audio and collisions only when
## the encounter actually starts, just as for a normal spawn.
func prepare_foe(kind: String) -> void:
	var e: Enemy = KINDS[kind].new()
	e.prepare_rig()
	if not _pending_foes.has(kind):
		_pending_foes[kind] = []
	_pending_foes[kind].append(e)


## Separation can only reach across one cell boundary. Include the eight
## neighbours in each list, in spawn order, so pushes add up exactly as before.
func crowd_cell(at_: Vector3) -> Vector2i:
	return Vector2i(floori(at_.x / _crowd_width), floori(at_.z / _crowd_width))


func _prepare_crowd() -> void:
	_crowd_cells.clear()
	_crowd_count = 0
	if enemies.size() >= CROWD_THRESHOLD:
		for e in enemies:
			_crowd_add(e)


func nearby_enemies(here: Vector3) -> Array:
	# Some test routes remove actors directly, without triggering a kill.
	if _crowd_count != enemies.size() and (_crowd_count > 0 or enemies.size() >= CROWD_THRESHOLD):
		_prepare_crowd()
	if _crowd_count == 0:
		return enemies
	return _crowd_cells.get(crowd_cell(here), EMPTY_CROWD)


func _crowd_add(e: Enemy) -> void:
	_crowd_count += 1
	var cell := crowd_cell(e.global_position)
	for x in range(-1, 2):
		for z in range(-1, 2):
			var key := cell + Vector2i(x, z)
			if not _crowd_cells.has(key):
				_crowd_cells[key] = []
			_crowd_cells[key].append(e)


func _crowd_remove(key: Vector2i, e: Enemy) -> void:
	var group: Array = _crowd_cells[key]
	group.erase(e)
	if group.is_empty():
		_crowd_cells.erase(key)


func crowd_moved(e: Enemy, before: Vector3, after: Vector3) -> void:
	if _crowd_cells.is_empty():
		return
	var old := crowd_cell(before)
	var next := crowd_cell(after)
	if old == next:
		return
	# A crossing changes only lists containing one endpoint but not both.
	# Mirror each leaving cell across the midpoint to find the entering one.
	for x in range(-1, 2):
		for z in range(-1, 2):
			var offset := Vector2i(x, z)
			var delta := old + offset - next
			if absi(delta.x) > 1 or absi(delta.y) > 1:
				_crowd_remove(old + offset, e)
				var key := next - offset
				if not _crowd_cells.has(key):
					_crowd_cells[key] = []
				var group: Array = _crowd_cells[key]
				var i := group.size()
				while i > 0 and group[i - 1].spawn_order > e.spawn_order:
					i -= 1
				group.insert(i, e)


## opt: group, many (lowest difficulty tier it appears in), up, asleep, facing
func foe(kind: String, x: float, z: float, y: float, deg := 0.0, opt := {}) -> Enemy:
	if int(opt.get("many", 0)) > Game.rules().many:
		return null
	var pending: Array = _pending_foes.get(kind, [])
	var e: Enemy = KINDS[kind].new() if pending.is_empty() else pending.pop_back()
	e.id = uid("e")
	e.spawn_order = _uid.e
	e.group = opt.get("group", "")
	e.need = opt.get("need", "")
	e.facing = deg_to_rad(deg)
	e.position = Vector3(x, y + (e.flying if kind == "drone" else 0.05), z)
	add_child(e)
	enemies.append(e)
	var width := e.radius * 2.0 + 0.15
	if enemies.size() == CROWD_THRESHOLD or width > _crowd_width:
		_crowd_width = maxf(_crowd_width, width)
		_prepare_crowd()
	elif not _crowd_cells.is_empty():
		_crowd_add(e)
	for body in _detailed_colliders:
		e.add_collision_exception_with(body)
	# A scripted spawn can happen between room changes, while _cull is idle.
	if _room_now != "" and e.state == Enemy.SLEEP:
		e.visible = not e._unseen()
	if not opt.get("free", false):
		tally.total += 1
	return e


## need: they do not stir until this flag is done, however much noise you make.
func foes(room: String, list: Array, group := "", need := "") -> void:
	for f: Array in list:
		var o: Dictionary = f[4].duplicate() if f.size() > 4 else {}
		if group != "" and not o.has("group"):
			o["group"] = group
		if need != "":
			o["need"] = need
		foe(f[0], f[1], f[2], b.rooms[room].y + o.get("up", 0.0), f[3] if f.size() > 3 else 0.0, o)


func door(id: String, d: Dictionary, opt := {}) -> Door:
	var n := Door.new()
	n.id = id
	n.setup(d, opt, b)
	add_child(n)
	doors[id] = n
	return n


func switch_(room: String, model: String, x: float, z: float, deg: float, prompt: String, flag: String, opt := {}) -> Switch:
	var s := Switch.new()
	s.prompt = prompt
	s.flag = flag
	s.id = uid("s")
	s.opt = opt
	var n := prop(room, model, x, z, deg, {"up": opt.get("up", 0.0), "live": true, "steady": true, "solid": opt.get("solid", "box"), "nav": opt.get("nav", true)})
	n.add_child(s)
	s.model = n
	usables.append(s)
	return s


func phone(room: String, x: float, z: float, up: float, deg: float, lines: Array, opt := {}) -> Phone:
	var p := Phone.new()
	p.id = uid("p")
	p.lines = lines
	p.room_layer = b.rooms[room].layer
	p.position = at(room, x, z, up)
	p.rotation.y = deg_to_rad(deg)
	p.opt = opt
	b.rooms[room].node.add_child(p)
	usables.append(p)
	return p


func paper(room: String, x: float, z: float, up: float, deg: float, doc: String, opt := {}) -> Paper:
	var p := Paper.new()
	p.doc = doc
	p.id = uid("d")
	p.room_layer = b.rooms[room].layer
	p.opt = opt
	p.position = at(room, x, z, up)
	p.rotation.y = deg_to_rad(deg)
	b.rooms[room].node.add_child(p)
	usables.append(p)
	return p


## name: for one added to a chapter that already has saves, so the rest keep the numbers they had.
func barrel(room: String, x: float, z: float, name := "") -> void:
	var k := Barrel.new()
	k.id = name if name != "" else uid("b")
	k.position = at(room, x, z)
	k.rotation.y = randf() * TAU
	b.rooms[room].node.add_child(k)
	barrels.append(k)


## Paper packed into a gap. Breaks when it is hit hard enough.
func clog(room: String, x: float, z: float, deg := 0.0) -> void:
	var k := Clog.new()
	k.id = uid("b")
	k.position = at(room, x, z)
	k.rotation.y = deg_to_rad(deg)
	add_child(k)
	barrels.append(k)


func anchor(room: String, pos: Vector3) -> void:
	var a := Anchor.new()
	a.position = pos
	b.rooms[room].node.add_child(a)
	anchors.append(a)


## Something heavy that moves later. Navigation is baked where it starts; use way() for the gap it leaves.
func mover(id: String, room: String, x: float, z: float, up := 0.0, deg := 0.0, nav := true) -> Mover:
	var m := Mover.new()
	m.id = id
	m.setup(b.rooms[room], at(room, x, z, up), deg)
	if nav:
		m.add_to_group("navmesh")
	add_child(m)
	movers[id] = m
	return m


## Water you can fall into. Deeper than your chest and you swim.
func water(room: String, y: float) -> void:
	waters[room] = {"y": y, "mesh": flat_water(room, y)}
	RenderingServer.global_shader_parameter_set("wet_height", y + 0.15)


func water_at(p: Vector3) -> float:
	if waters.is_empty():
		return -100.0
	var r := b.room_at(p)
	return waters[r.id].y if r and waters.has(r.id) else -100.0


## Let it out, or in.
func drain(room: String, to: float, secs: float, instant := false) -> void:
	var w: Dictionary = waters[room]
	var set_ := func(y: float) -> void:
		w.y = y
		w.mesh.position.y = y
	if instant:
		set_.call(to)
		return
	(w.mesh.material_override as ShaderMaterial).set_shader_parameter("swirl", 0.5)
	var tw := create_tween()
	tw.tween_method(set_, w.y, to, secs).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_callback(func() -> void: (w.mesh.material_override as ShaderMaterial).set_shader_parameter("swirl", 0.0))


func flat_water(room: String, y: float) -> MeshInstance3D:
	var r: Builder.Room = b.rooms[room]
	var m := MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = r.aabb.size
	q.subdivide_width = 48
	q.subdivide_depth = 48
	m.mesh = q
	var s := ShaderMaterial.new()
	s.shader = load("res://src/shaders/water.gdshader")
	m.material_override = s
	m.position = Vector3(r.aabb.get_center().x, y, r.aabb.get_center().y)
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.layers = r.layer
	m.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	r.node.add_child(m)
	wet[room] = y
	return m


# ------------------------------------------------------------------ events

## Something that stays done. Handlers get true when a checkpoint is being restored and there is no time for theatre.
func on(flag: String, fn: Callable) -> void:
	if not _handlers.has(flag):
		_handlers[flag] = []
	_handlers[flag].append(fn)


func do(flag: String) -> void:
	if flag in _flags:
		return
	_flags.append(flag)
	for fn: Callable in _handlers.get(flag, []):
		fn.call(false)


func done(flag: String) -> bool:
	return flag in _flags


## box: [x0, z0, x1, z1] in one room. fn runs once, or give the name of a flag.
func zone(room: String, box: Array, fn: Variant, opt := {}) -> void:
	var r: Builder.Room = b.rooms[room]
	zones.append({"id": opt.get("id", uid("z")), "box": Rect2(box[0], box[1], box[2] - box[0], box[3] - box[1]), "y0": r.y - 1.0, "y1": r.y + r.h, "fn": fn, "after": opt.get("after", "")})


func whole(room: String, fn: Variant, opt := {}) -> void:
	var a: Rect2 = b.rooms[room].aabb
	zone(room, [a.position.x + 0.3, a.position.y + 0.3, a.end.x - 0.3, a.end.y - 0.3], fn, opt)


func secret(room: String, box: Array) -> void:
	secrets += 1
	zone(room, box, func() -> void:
		tally.secrets += 1
		Sfx.play("secret", -3.0)
		Game.toast.emit("Undisclosed area found"))


func checkpoint(room: String, box: Array, opt := {}) -> void:
	zone(room, box, save_here, opt)


func save_here() -> void:
	if over or not player.alive:
		return
	Game.resume = {"chapter": Game.chapter, "difficulty": Game.difficulty, "player": player.pack(), "flags": _flags.duplicate(), "dead": _dead.keys(), "taken": _taken.keys(), "fired": _fired.keys(),
		"tally": tally.duplicate(), "visited": visited.keys(), "objective": objective, "open": doors.keys().filter(func(k: String) -> bool: return doors[k].opened_once)}
	Game.save()
	Game.toast.emit("Progress filed")
	Sfx.play("checkpoint", -8.0)


func _restore(d: Dictionary) -> void:
	_crowd_cells.clear()
	_crowd_count = 0
	for k: String in d.dead:
		_dead[k] = true
	for k: String in d.taken:
		_taken[k] = true
	for k: String in d.fired:
		_fired[k] = true
	for k: String in d.visited:
		visited[k] = true
	for e: Enemy in enemies.duplicate():
		if _dead.has(e.id):
			enemies.erase(e)
			e.queue_free()
	for p: Pickup in pickups.duplicate():
		if _taken.has(p.id):
			pickups.erase(p)
			p.queue_free()
	for k: Barrel in barrels.duplicate():
		if _dead.has(k.id):
			barrels.erase(k)
			k.queue_free()
	for u: Node3D in usables:
		if _taken.has(u.id):
			u.spent()
	for z: Dictionary in zones:
		if _fired.has(z.id) and z.has("ink"):
			z.fn.call(true)
	for f: String in d.flags:
		_flags.append(f)
		for fn: Callable in _handlers.get(f, []):
			fn.call(true)
	for k: String in d.get("open", []):
		if doors.has(k):
			doors[k].opened_once = true
	# Whoever turned up because of one of those flags may have been dealt with already.
	for e: Enemy in enemies.duplicate():
		if _dead.has(e.id) and not e.is_queued_for_deletion():
			enemies.erase(e)
			e.queue_free()
	_prepare_crowd()
	tally = d.tally.duplicate()  # last: replaying the flags counts people twice
	objective = d.objective
	player.unpack(d.player)
	for k in breakables:
		k.recall(_dead)
	if not movers.is_empty() or _ground_t >= 0.0:
		_ground_t = -1.0
		rebake()
	player.stats = d.player.stats.duplicate()


# ------------------------------------------------------------------ what breaks

func add_breakable(k: Breakable, id: String) -> void:
	k.id = id
	breakables.append(k)


## What stands on what. A lamp goes with its desk, and a desk with an engine on it is not going anywhere.
func _stack() -> void:
	for k in breakables:
		if k.ends() != "gone" or (k.lets_through() and not k.def.has("left")) or k.what == "fitting":
			continue
		var a := k.whole_box()
		var low := minf(0.2, a.size.y * 0.3)
		if k.def.has("left"):
			low = maxf(low, a.size.y - 0.2)  # half sunk into a heap of paper is on it too
		var top := AABB(Vector3(a.position.x, a.end.y - low, a.position.z), Vector3(a.size.x, low + 0.22, a.size.z))
		for n: Node3D in _props.get(k.in_room, []):
			if n == k._model or not top.has_point(n.global_position):
				continue
			var body: Variant = n.get_meta("body") if n.has_meta("body") else null
			if body is Breakable:
				k.riders.append(body)
			elif body:
				k.pinned = true
			else:
				k.riders.append(n)


## Everything this chapter could need in pieces, fetched now and not in the middle of a fight.
func _pieces() -> void:
	var seen := {}
	for k in breakables:
		if seen.has(k.what):
			continue
		seen[k.what] = true
		for p: String in k.parts():
			var n := Mats.model(p, "" if p.begins_with("wreck/") else "local")
			if k.shape == null and k.ends() == "worn" and not k.def.get("firm", false) and p.begins_with("wreck/"):
				for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
					_boxes[mi.mesh.get_rid()] = mi.mesh.create_trimesh_shape()
			if Game.is_web() and Game.chapter == 2:
				Mats.reserve(n)
			else:
				n.free()
	Fx.shards()


## It breaks in a moment. A few at a time, so a big blast rolls through a room and never stops the picture.
func smash(k: Breakable, info: Dictionary) -> void:
	if k.due or k.gone:
		return
	k.due = true
	_crash.append([k, info])


## What came down from the ceiling is lying there now, and that is where it stays.
func set_down(k: Breakable) -> void:
	var r: Builder.Room = b.rooms[k.in_room]
	var n := Mats.model(k.def.left[0], "")
	r.node.add_child(n)
	n.global_transform = k.landing()
	fit(n, r.layer, true)
	var body := StaticBody3D.new()
	body.collision_layer = Combat.WORLD
	body.collision_mask = 0
	body.set_meta("kind", "metal")
	k.shell(body)
	body.add_to_group("navmesh")
	n.add_child(body)
	n.set_meta("body", body)
	k.set_meta("down", n)
	ground_changed()


func ground_changed() -> void:
	if _ground_t < 0.0:
		_ground_t = 0.4


func _tick_breaks(dt: float) -> void:
	# Two for each picture, not for each step: a slow picture is made of several steps, and more work would make the next one slower still.
	var fresh := Engine.get_process_frames() != _crash_frame
	_crash_frame = Engine.get_process_frames()
	for i in 2 if fresh else 0:
		if _crash.is_empty():
			break
		var q: Array = _crash.pop_front()
		if is_instance_valid(q[0]):
			var k: Breakable = q[0]
			k.give(q[1])
			for o in breakables:
				if o != k and o.id == k.id:
					o.vanish()
	if _ground_t >= 0.0:
		_ground_t -= dt
		if _ground_t < 0.0:
			_ground_t = -1.0
			rebake()


func take(id: String) -> void:
	_taken[id] = true


func goal(text_: String) -> void:
	if objective != text_:
		objective = text_
		Game.toast.emit("")


func after(secs: float, fn: Callable) -> void:
	var tw := create_tween()
	tw.tween_interval(secs)
	tw.tween_callback(fn)


# ------------------------------------------------------------------ set fights

## waves: lists of [kind, x, z, y, opt]. Doors lock until it is over.
func arena(id: String, room: String, box: Array, lock: Array, list: Array, opt := {}) -> void:
	var total := 0
	for w: Array in list:
		for f: Array in w:
			if int((f[4] if f.size() > 4 else {}).get("many", 0)) <= Game.rules().many:
				total += 1
	tally.total += total
	arenas[id] = {"room": room, "lock": lock, "waves": list, "at": -1, "live": [], "pre": opt.get("pre", []), "on": false, "coming": 0, "keep": opt.get("keep", 1), "wait": 0.0}
	zone(room, box, func() -> void: start_arena(id), opt)
	on(id + "_clear", func(instant: bool) -> void:
		for d: String in lock:
			doors[d].release(instant))


func start_arena(id: String) -> void:
	var a: Dictionary = arenas[id]
	if a.on or done(id + "_clear"):
		return
	a.on = true
	for d: String in a.lock:
		doors[d].seal()
	do(id + "_start")
	_next_wave(id)


func _next_wave(id: String) -> void:
	var a: Dictionary = arenas[id]
	a.at += 1
	a.wait = 0.8
	if a.at >= a.waves.size():
		a.on = false
		do(id + "_clear")
		return
	var i := 0
	for f: Array in a.waves[a.at]:
		var o: Dictionary = f[4] if f.size() > 4 else {}
		if int(o.get("many", 0)) > Game.rules().many:
			continue
		a.coming += 1
		after(0.1 + i * 0.16, func() -> void:
			a.coming -= 1
			a.live.append(summon(f[0], Vector3(f[1], f[3] if f.size() > 3 else b.rooms[a.room].y, f[2]), true)))
		i += 1


## counted: already in the chapter's total. Anyone else only joins it once dealt with.
func summon(kind: String, pos: Vector3, counted := false) -> Enemy:
	var e := foe(kind, pos.x, pos.z, pos.y, rad_to_deg(atan2(player.global_position.x - pos.x, player.global_position.z - pos.z)), {"free": true})
	if not counted:
		e.set_meta("extra", true)
	e.arrive()
	return e


func _tick_arenas(dt: float) -> void:
	for id: String in arenas:
		var a: Dictionary = arenas[id]
		if not a.on:
			continue
		a.wait -= dt
		if a.wait > 0.0:
			continue
		if a.coming > 0:
			continue
		# Not "e == null": something that has been freed also equals null.
		var n := 0
		for e: Variant in a.live:
			if is_instance_valid(e) and not e.dead():
				n += 1
		var last: bool = a.at >= a.waves.size() - 1
		if n <= (0 if last else a.keep):
			a.live = a.live.filter(func(e: Variant) -> bool: return is_instance_valid(e) and not e.dead())
			_next_wave(id)


# ------------------------------------------------------------------ keeping track

func targets() -> Array:
	var f := Engine.get_physics_frames()
	if f != _targets_at:
		_targets_at = f
		_targets = []
		if player.alive:
			_targets.append(player)
		for e in enemies:
			if is_instance_valid(e) and not e.dead():
				_targets.append(e)
		for x: Node3D in extra_targets:
			if is_instance_valid(x) and not x.dead():
				_targets.append(x)
		for k: Node3D in barrels:
			if is_instance_valid(k):
				_targets.append(k)
	for e: Variant in _targets:
		if not is_instance_valid(e):
			return _targets.filter(func(q: Variant) -> bool: return is_instance_valid(q))
	return _targets


func nearest_to_aim(from: Vector3, dir: Vector3, deg: float, reach: float) -> Node3D:
	var best: Node3D = null
	var bk := cos(deg_to_rad(deg))
	for e: Node3D in targets():
		if e == player or e is Barrel:
			continue
		var to: Vector3 = e.centre() - from
		if to.length() < reach:
			var k := to.normalized().dot(dir)
			if k > bk and Combat.clear(self, from, e.centre()):
				bk = k
				best = e
	return best


func ask_turn(e: Enemy) -> bool:
	for k: Variant in _turns.keys():
		if not is_instance_valid(k):
			_turns.erase(k)
	if _turns.size() >= Game.rules().attackers:
		return false
	_turns[e] = true
	return true


func end_turn(e: Enemy) -> void:
	_turns.erase(e)


func woke(e: Enemy) -> void:
	for o in enemies:
		if o.state == Enemy.SLEEP and ((e.group != "" and o.group == e.group) or o.global_position.distance_to(e.global_position) < 6.0):
			var who: WeakRef = weakref(o)  # they may not live that long
			after(randf_range(0.1, 0.5), func() -> void:
				var x: Enemy = who.get_ref()
				if x:
					x.wake(randf() < 0.5))


func wake_group(g: String) -> void:
	for e in enemies:
		if e.group == g and is_instance_valid(e):
			e.wake()


func noise(pos: Vector3, reach: float) -> void:
	for e in enemies:
		if e.state == Enemy.SLEEP and e.global_position.distance_to(pos) < reach:
			if e.sees or e.global_position.distance_to(pos) < 7.0:
				e.wake()


func enemy_died(e: Enemy, info: Dictionary) -> void:
	enemies.erase(e)
	if enemies.size() < CROWD_THRESHOLD:
		_crowd_cells.clear()
		_crowd_count = 0
	elif not _crowd_cells.is_empty():
		_crowd_count -= 1
		var cell := crowd_cell(e.global_position)
		for x in range(-1, 2):
			for z in range(-1, 2):
				_crowd_remove(cell + Vector2i(x, z), e)
	_mercy(e, info.get("kind", "") == "deny")
	_dead[e.id] = true
	tally.kills += 1
	if e.has_meta("extra"):
		tally.total += 1
	_graves.append([e.kind, e.global_position, Game.clock])
	if _graves.size() > 10:
		_graves.pop_front()


var _mercy_t := -100.0
const MERCY_DROPS := {"staples": "staples_small", "fasteners": "fasteners_small", "toner": "toner_cell"}

## Stamp something while you are short and it gives up what you are shortest of.
## Anything else only does so when you are almost out.
func _mercy(e: Enemy, stamped: bool) -> void:
	if player == null or not player.alive or player.arms.have.is_empty():
		return
	var worst := ""
	var low := 9.0
	var sum := 0.0
	var kinds := {}
	for w: String in player.arms.have:
		kinds[Arsenal.DEFS[w].ammo] = true
	for k: String in kinds:
		var full: float = float(player.arms.ammo.get(k, 0)) / Arsenal.AMMO[k]
		sum += full
		if full < low and k != "canisters":
			low = full
			worst = k
	if worst == "" or sum / kinds.size() > (0.3 if stamped else 0.08) or Game.clock - _mercy_t < (0.0 if stamped else 4.0):
		return
	_mercy_t = Game.clock
	var g := near_floor(e.global_position)
	if g.distance_to(e.global_position) > 3.0:
		g = near_floor(player.global_position)
	var p := Pickup.new()
	p.what = MERCY_DROPS[worst]
	p.id = uid("i")
	var mr := b.room_at(g)
	p.room_layer = mr.layer if mr else 0xFFFF
	p.position = g
	(mr.node if mr else self).add_child(p)
	pickups.append(p)


func count(what: String) -> void:
	tally[what] = tally.get(what, 0) + 1


func can_reopen(who: Enemy) -> bool:
	var n := 0
	for g: Array in _graves:
		if g[1].distance_to(who.global_position) < 26.0 and g[0] in ["mail", "clerk", "warden"]:
			n += 1
	return n >= 2 and enemies.size() < 12


func reopen(who: Enemy, n: int) -> void:
	for g: Array in _graves.duplicate():
		if n <= 0:
			return
		if g[1].distance_to(who.global_position) < 26.0 and g[0] in ["mail", "clerk", "warden"]:
			_graves.erase(g)
			n -= 1
			summon(g[0], g[1])


func hitstop(secs: float) -> void:
	_stop = secs
	Engine.time_scale = 0.06 * Game.speed


func fell(p: Player) -> void:
	p.hurt(20.0, {"by": null, "dir": Vector3.UP, "kind": "fall", "self": true})
	if p.alive:
		var q := near_floor(p.global_position)
		p.global_position = q + Vector3.UP * 0.3
		p.velocity = Vector3.ZERO
		p.reset_physics_interpolation()


func player_died(_info: Dictionary) -> void:
	Sfx.heat_target = 0.0
	lost.emit()


## Stand in the box and the chapter is over.
func way_out(room: String, box: Array, opt := {}) -> void:
	zone(room, box, func() -> void:
		player.frozen = true
		over = true
		Sfx.play("lift_stop")
		if opt.has("model"):
			var lift := Sfx.loop("lift_loop", opt.model, 0.0, 2.0)
			lift.play()
		Fx.shake = 0.6
		get_parent().hud.fade_out(1.6)
		after(1.7, func() -> void:
			over = false
			complete()), opt)


## Other towers, a long way off, seen over a parapet or through a window.
func skyline(c: Vector3, near := 100.0, n := 110) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 17
	var box := BoxMesh.new()
	var mat := ShaderMaterial.new()
	mat.shader = load("res://src/shaders/skyline.gdshader")
	mat.set_shader_parameter("haze", (look.get("sky", Color("0b0f18")) as Color))
	box.material = mat
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = box
	mm.instance_count = n
	for i in n:
		var a := TAU * i / n * 2.0 + rng.randf_range(-0.05, 0.05)
		var d := near * (1.0 if i < n / 2 else 1.9) + rng.randf_range(0, near * 0.7)
		var w := rng.randf_range(12, 26)
		var top := rng.randf_range(-26, 14) + (rng.randf_range(10, 50) if rng.randf() < 0.24 else 0.0) + d * 0.08
		var h := top + 90.0
		mm.set_instance_transform(i, Transform3D(Basis().scaled(Vector3(w, h, rng.randf_range(12, 26))), c + Vector3(cos(a) * d, top - h * 0.5, sin(a) * d)))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	add_child(mi)


## Keeps a long fight in ammunition: every so often something lands on a spot that is empty.
func supply(room: String, spots: Array, kinds: Array, every: float, until: String) -> void:
	var i := [0]
	var tick := func(again: Callable) -> void:
		if done(until) or over:
			return
		for k in spots.size():
			var s: Array = spots[(i[0] + k) % spots.size()]
			var p := at(room, s[0], s[1], s[2] if s.size() > 2 else 0.0)
			if pickups.any(func(q: Pickup) -> bool: return is_instance_valid(q) and q.global_position.distance_to(p) < 1.5) or player.global_position.distance_to(p) < 5.0:
				continue
			item(room, kinds[i[0] % kinds.size()], s[0], s[1], {"up": s[2] if s.size() > 2 else 0.0})
			Sfx.at("tube_arrive", p, 0.0)
			Fx.burst("spark", p + Vector3.UP * 0.5, Vector3.UP, 0.6)
			i[0] += k + 1
			break
		after(every, again.bind(again))
	tick.call(tick)


## A machine you can hear before you see it.
func hum(room: String, sound: String, x: float, z: float, db := -6.0, reach := 0.7) -> void:
	var n := Node3D.new()
	add_child(n)
	n.global_position = at(room, x, z, 1.0)
	Sfx.loop(sound, n, db, reach)
	for k in breakables:
		if k.what == "generator" and k.in_room == room and k.global_position.distance_to(n.global_position) < 1.6:
			k.marks.append(n)


## Rain, and now and then a flash of lightning, over an open yard.
func storm(room: String, opt := {}) -> void:
	var r: Builder.Room = b.rooms[room]
	var p := GPUParticles3D.new()
	p.amount = int(clampf(r.aabb.get_area() * 9.0, 200, 2600))
	p.lifetime = 0.9
	p.preprocess = 1.0
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(r.aabb.size.x * 0.5, 0.2, r.aabb.size.y * 0.5)
	m.direction = Vector3(0.12, -1, 0.05)
	m.spread = 1.5
	m.initial_velocity_min = 13.0
	m.initial_velocity_max = 16.0
	m.gravity = Vector3.ZERO
	p.process_material = m
	var q := QuadMesh.new()
	q.size = Vector2(0.012, 0.5)
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		var sm := ShaderMaterial.new()
		sm.shader = load("res://src/shaders/rain_web.gdshader")
		sm.set_shader_parameter("color", Color(0.65, 0.75, 0.9, 0.2))
		q.material = sm
	else:
		var s := StandardMaterial3D.new()
		s.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		s.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		s.albedo_color = Color(0.65, 0.75, 0.9, 0.2)
		s.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
		s.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_ALPHA
		s.distance_fade_min_distance = 0.8
		s.distance_fade_max_distance = 5.0
		q.material = s
	p.draw_pass_1 = q
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF  # see-through, so it never did, but every lamp it fell past kept looking
	var r_compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	p.layers = (1 << 19) if r_compat else (1 << 18)  # unshaded rain never needs decals
	p.position = Vector3(r.aabb.get_center().x, r.y + r.h, r.aabb.get_center().y)
	p.visibility_aabb = AABB(Vector3(-r.aabb.size.x * 0.5, -r.h, -r.aabb.size.y * 0.5), Vector3(r.aabb.size.x, r.h, r.aabb.size.y))
	r.node.add_child(p)
	var l := OmniLight3D.new()
	l.light_color = Color("a9c6ff")
	l.omni_range = 40.0
	l.light_energy = 0.0
	l.visible = false  # only there for the flash: a dark light still draws all its shadows, every frame
	l.shadow_enabled = opt.get("shadow", true)
	if r_compat:
		l.light_cull_mask = 0x7FFFF
	l.position = Vector3(r.aabb.get_center().x, r.y + r.h - 0.5, r.aabb.get_center().y)
	r.node.add_child(l)
	storms.append({"l": l, "t": randf_range(3.0, 9.0), "f": -1.0})


func _tick_storms(dt: float) -> void:
	for s: Dictionary in storms:
		s.t -= dt
		if s.t <= 0.0:
			s.t = randf_range(7.0, 19.0)
			s.f = 0.0
			s.l.visible = true
			after(randf_range(0.5, 1.6), func() -> void: Sfx.play("thunder", -9.0, 1.0, 0.1))
		if s.f >= 0.0:
			s.f += dt
			var k: float = s.f
			s.l.light_energy = 26.0 * (exp(-k * 14.0) + 0.8 * exp(-pow((k - 0.22) * 14.0, 2.0)) + 0.4 * exp(-pow((k - 0.4) * 10.0, 2.0)))
			if k > 0.9:
				s.f = -1.0
				s.l.light_energy = 0.0
				s.l.visible = false


func complete() -> void:
	if over:
		return
	over = true
	tally.stats = player.stats.duplicate()
	Game.carry = player.pack()
	Game.carry.health = maxf(player.health, 100.0)
	Game.carry.keys = {}
	Game.carry.erase("pos")
	finished.emit()


func _physics_process(dt: float) -> void:
	if player == null or not is_instance_valid(player) or _maps.is_empty():
		return
	if not over:
		tally.time += dt
	_tick_arenas(dt)
	_tick_breaks(dt)
	var p := player.global_position
	if not player.alive:
		return
	for z: Dictionary in zones:
		if _fired.has(z.id):
			continue
		if z.has("ink"):
			if z.pos.distance_to(p) >= z.near:
				continue
			if z.on_entry_after != "" and (_room_now != z.room or not done(z.on_entry_after)):
				continue
			if in_sight(z.room):
				_fired[z.id] = true
				z.fn.call(false)
			continue
		if p.y > z.y0 and p.y < z.y1 and z.box.has_point(Vector2(p.x, p.z)) and (z.after == "" or done(z.after)):
			_fired[z.id] = true
			if z.fn is String:
				do(z.fn)
			else:
				z.fn.call()
	var reach := p + Vector3.UP * 0.4
	for i in range(pickups.size() - 1, -1, -1):
		var k := pickups[i]
		if not is_instance_valid(k):
			pickups.remove_at(i)
		elif k.global_position.distance_squared_to(reach) < 1.7 and k.collect(player):
			_taken[k.id] = true
			pickups.remove_at(i)


func _process(dt: float) -> void:
	if _stop > 0.0:
		_stop -= dt / maxf(Engine.time_scale, 0.01)
		if _stop <= 0.0:
			Engine.time_scale = Game.speed
	if player == null or _maps.is_empty():
		return
	_cull()
	_shad_t -= dt
	if _shad_t <= 0.0:
		_shad_t = 0.50
		_update_compat_shadows(false)
	_tick_storms(dt)
	_heat_t -= dt
	if _heat_t <= 0.0:
		_heat_t = 0.4
		var hot := false
		for e in enemies:
			if is_instance_valid(e) and e.awake() and (e.sees or e.global_position.distance_to(player.global_position) < 16.0):
				hot = true
		for a: Dictionary in arenas.values():
			hot = hot or a.on
		Sfx.heat_target = 1.0 if hot and player.alive else 0.0


func fighting() -> bool:
	return Sfx.heat_target > 0.5
