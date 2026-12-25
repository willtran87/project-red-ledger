extends Node
## Everything that can be broken: finds it, breaks it, walks round what is left, saves it and loads it again.
## godot --headless --path . res://test/breaks.tscn -- ch=0 [list]

var o := {}
var main: Node
var bad := 0
var ch := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a in OS.get_cmdline_user_args():
		o[a.get_slice("=", 0)] = a.substr(a.find("=") + 1) if a.contains("=") else "1"
	Game.bot = true
	Game.resume = {}
	Game.save_file = "user://test_breaks.json"
	ch = int(o.get("ch", 0))
	main = load("res://src/main.gd").new()
	main.name = "Main"
	add_child(main)
	await get_tree().process_frame
	await _open({})
	var l: Level = main.level
	_calm(l)
	_count(l)
	await _sight(l)
	await _bars(l)
	await _one(l)
	if ch == 0:
		await _pairs(l)
	var before := _places(l)
	await _all(l)
	_layers(l, "after breaking it all")
	_walk(l, before)
	await _board(l)
	# Out to text and back, as it goes to disk.
	l.player.alive = true
	l.save_here()
	var saved: Dictionary = JSON.parse_string(JSON.stringify(Game.resume))
	var was := _state(l)
	await _open(saved)
	l = main.level
	_calm(l)
	for i in 30:
		await get_tree().physics_frame
	var now := _state(l)
	var off := was.keys().filter(func(k: String) -> bool: return was[k] != now.get(k))
	_same("a checkpoint brings back the same wreckage (%d things)%s" % [was.size(), "" if off.is_empty() else "  not: %s" % [off.slice(0, 5)]], off.is_empty())
	_layers(l, "after loading")
	_way_out(l, "after loading")
	_walk(l, before)
	# A save from before any of this existed.
	saved.dead = saved.dead.filter(func(k: String) -> bool: return not k.contains("@") and not k.begins_with("pod"))
	await _open(saved)
	_same("an older save has everything whole", main.level.breakables.all(func(k: Breakable) -> bool: return k.stage == 0))
	main._drop_level()
	Mats.forget()
	print("BREAKS ch%d %s" % [ch, "ok" if bad == 0 else "%d wrong" % bad])
	get_tree().quit(1 if bad else 0)


func _open(resume: Dictionary) -> void:
	Game.resume = resume
	if ch > 0 and resume.is_empty():
		main._kit(ch)
	main.play(ch)
	while main.busy:
		await get_tree().process_frame


## Nobody in the way.
func _calm(l: Level) -> void:
	for e in l.enemies.duplicate():
		l.enemies.erase(e)
		e.queue_free()
	l.player.health = 100.0
	l.player.set_physics_process(false)
	l.zones.clear()


func _count(l: Level) -> void:
	var by := {}
	var held := {}
	var ids := {}
	var twice := []
	for k in l.breakables:
		by[k.what] = by.get(k.what, 0) + 1
		if k.held():
			held[k.id] = "pinned" if k.pinned else ("later" if k.need != "" else "in use")
		if ids.has(k.id) and not k.id.begins_with("pod"):
			twice.append(k.id)
		ids[k.id] = true
	print("  %d things: %s" % [l.breakables.size(), by])
	print("  staying whole for now: %s" % held)
	var ghosts := l.breakables.filter(func(k: Breakable) -> bool:
		return k.ends() in ["gone", "falls", "crash"] and k.what not in ["fitting", "pane"] and k._model.find_children("*", "MeshInstance3D", true, false).any(func(m: MeshInstance3D) -> bool: return m.gi_mode == GeometryInstance3D.GI_MODE_STATIC))
	_same("nothing that can go altogether would leave its shadow in the bounced light%s" % ("" if ghosts.is_empty() else "  not: %s" % ghosts[0].id), ghosts.is_empty())
	_same("every one has its own name%s" % ("" if twice.is_empty() else ": %s" % [twice]), twice.is_empty())
	var none := l.breakables.filter(func(k: Breakable) -> bool: return k.box.size.length() < 0.05)
	_same("every one has a size%s" % ("" if none.is_empty() else ": %s" % [none.map(func(k: Breakable) -> String: return k.id)]), none.is_empty())


## Through glass you can see, but not through the wall behind it. And a shot goes through too.
func _sight(l: Level) -> void:
	var panes := l.breakables.filter(func(k: Breakable) -> bool: return k.what == "pane" and k.need == "")
	if panes.is_empty():
		return
	# One with nothing pushed up against it.
	var open := panes.filter(func(q: Breakable) -> bool: return Combat.ray(l, q.centre() + q.global_basis.z * 0.5, q.centre() - q.global_basis.z * 0.5, Combat.WORLD, [q.get_rid()]).is_empty())
	var k: Breakable = open[0] if open.size() else panes[0]
	var c := k.centre()
	var z := k.global_basis.z
	var near := Combat.ray(l, c + z * 0.5, c - z * 0.5, Combat.WORLD, [k.get_rid()])
	_same("glass can be seen through%s" % ("" if near.is_empty() else " (%s %s at %s)" % [k.id, near.collider.get_parent().name, near.position]), Combat.clear(l, c + z * 0.5, c - z * 0.5))
	var wall := Combat.ray(l, c - z * 0.2, c - z * 60.0)
	if not wall.is_empty() and not wall.collider is Breakable:
		_same("a wall behind glass cannot", not Combat.clear(l, c + z * 0.5, wall.position - z * 1.0))
	var h := Combat.bullet(l.player, c + z * 0.5, -z, 14.0)
	_same("a shot goes on through the glass (%.1f m)" % h.end.distance_to(c), h.end.distance_to(c) > 0.3)
	for i in 4:
		await get_tree().physics_frame
	_same("and the glass is gone", k.gone and Combat.ray(l, c + z * 0.3, c - z * 0.3).is_empty())
	var fence := Combat.ray(l, c + z * 0.3, c - z * 0.3, Combat.FENCE)
	_same("but nobody climbs out", not fence.is_empty())


## A blast right in front of a window takes the glass on both sides of the bar, and leaves what is behind a wall alone.
func _bars(l: Level) -> void:
	var panes := l.breakables.filter(func(q: Breakable) -> bool: return q.what == "pane" and q.need == "" and not q.gone)
	for a: Breakable in panes:
		for z: Breakable in panes:
			var gap := a.centre().distance_to(z.centre())
			if a == z or a.get_meta("window") != z.get_meta("window") or gap > a.box.size.x + 0.1:
				continue
			var at := (a.centre() + z.centre()) * 0.5 + a.global_basis.z * 0.5
			if not Combat.ray(l, at, at - a.global_basis.z * 0.42).is_empty():
				continue
			Combat.blast(null, at, 2.0, 60.0, {"skip": l.player})
			for i in 12:
				await get_tree().physics_frame
			_same("a blast beside a window bar breaks the glass on both sides of it", a.gone and z.gone)
			return


## A few of everything, by hand: how long it takes, and what flies off. The middle time, so a busy machine does not count.
func _one(l: Level) -> void:
	var took := {}
	var flew := {}
	for k in l.breakables:
		if k.gone or k.held() or not k.there or (took.has(k.what) and took[k.what].size() >= 5):
			continue
		if ch == 0 and k.id.begins_with("pod3"):
			continue
		var had := Fx._chunks.size()
		var t := Time.get_ticks_usec()
		k.give({"by": null, "dir": Vector3.RIGHT, "kind": "bullet"})
		if not took.has(k.what):
			took[k.what] = []
		took[k.what].append((Time.get_ticks_usec() - t) / 1000.0)
		flew[k.what] = maxi(flew.get(k.what, 0), Fx._chunks.size() - had)
		for c: RigidBody3D in Fx._chunks:
			c.queue_free()
		Fx._chunks.clear()
		await get_tree().physics_frame
	var slow := []
	for w: String in took:
		var first: float = took[w][0]
		took[w].sort()
		slow.append([snappedf(took[w][took[w].size() / 2], 0.01), snappedf(first, 0.01), w, flew[w]])
	slow.sort_custom(func(x: Array, y: Array) -> bool: return x[0] > y[0])
	print("  [middle ms, first ms, what, pieces]: %s" % [slow.slice(0, 9)])
	var dull := slow.filter(func(q: Array) -> bool: return q[3] == 0 and not q[2] in ["fitting", "chandelier"])
	_same("each throws pieces%s" % ("" if dull.is_empty() else ", but not %s" % [dull]), dull.is_empty())


func _pairs(l: Level) -> void:
	var a: Array = l.breakables.filter(func(k: Breakable) -> bool: return k.id == "pod3_2")
	_same("a chair that moves later is two chairs with one name", a.size() == 2)
	l.smash(a[0], {"by": null, "dir": Vector3.UP})
	for i in 4:
		await get_tree().physics_frame
	l.do("blackout")
	await get_tree().physics_frame
	_same("broken before, still broken after", a.all(func(k: Breakable) -> bool: return k.gone and not k._model.visible and k.collision_layer == 0))
	var b: Array = l.breakables.filter(func(k: Breakable) -> bool: return k.id == "pod3_1")
	_same("and one left alone turned up in its new place", b.filter(func(k: Breakable) -> bool: return k._model.is_visible_in_tree() and k.collision_layer == Combat.SOFT).size() == 1)


## The lot, as fast as it will go.
func _all(l: Level) -> void:
	var worst := 0.0
	var most := 0
	for round_ in 3:
		for k in l.breakables:
			if not k.held() and k.there:
				k.hurt(9999.0, {"by": null, "dir": Vector3(randf() - 0.5, 0.2, randf() - 0.5), "kind": "blast"})
		while not l._crash.is_empty():
			var t := Time.get_ticks_usec()
			l._crash_frame = -1
			l._tick_breaks(0.0)
			worst = maxf(worst, (Time.get_ticks_usec() - t) / 1000.0)
			most = maxi(most, Fx._chunks.size())
			if randf() < 0.2:
				await get_tree().physics_frame
		for i in 5:
			await get_tree().physics_frame
	for i in 90:
		await get_tree().physics_frame
	while l._rebaking or l._ground_t >= 0.0:
		await get_tree().physics_frame
	var left := l.breakables.filter(func(k: Breakable) -> bool: return not k.gone and k.there and not k.held())
	_same("all of it broke%s" % ("" if left.is_empty() else ", but not %s" % [left.map(func(k: Breakable) -> String: return k.id).slice(0, 6)]), left.is_empty())
	print("  worst tick %.1f ms, never more than %d pieces" % [worst, most])
	_same("the pieces are kept to a number", most <= Fx.CHUNKS + 1)


## Glass that waits for its moment: not before, all of it then, and the way through is open.
func _board(l: Level) -> void:
	var late := l.breakables.filter(func(k: Breakable) -> bool: return k.need != "")
	if late.is_empty():
		return
	_same("%d panes hold until their moment" % late.size(), late.all(func(k: Breakable) -> bool: return not k.gone))
	var c: Vector3 = late[0].centre()
	var z: Vector3 = late[0].global_basis.z
	_same("and nobody gets through them", not Combat.ray(l, c + z, c - z, Combat.FENCE).is_empty())
	l.do(late[0].need)
	l._blow_in()
	for i in 90:
		await get_tree().physics_frame
	_same("then they all go", late.all(func(k: Breakable) -> bool: return k.gone))
	_way_out(l, "once they have")


func _way_out(l: Level, when: String) -> void:
	for k in l.breakables:
		if k.need != "":
			var z := k.global_basis.z
			_same("the way through is open %s" % when, Combat.ray(l, k.centre() + z, k.centre() - z, Combat.WORLD | Combat.FENCE).is_empty())
			return


func _layers(l: Level, when: String) -> void:
	var wrong := []
	for k in l.breakables:
		var want := k._layer()
		if k.collision_layer != want or (k.gone and k.ends() in ["gone", "falls", "crash"] and not k.on_break.is_valid() and k._model.visible):
			wrong.append(k.id)
	_same("nothing broken is still in the way %s%s" % [when, "" if wrong.is_empty() else ": %s" % [wrong.slice(0, 6)]], wrong.is_empty())


func _state(l: Level) -> Dictionary:
	var out := {}
	for k in l.breakables:
		out[k.id] = k.stage
	return out


func _places(l: Level) -> Array:
	var from := l.near_floor(l.start_pos)
	var out := []
	for n: Node3D in l.pickups + l.usables:
		if n.get("opt") is Dictionary and n.opt.get("jump", false):
			continue
		out.append([n.global_position, _gap(l, from, n.global_position)])
	return out


func _gap(l: Level, from: Vector3, to: Vector3) -> float:
	var p := l.route(from, to)
	var end: Vector3 = p[-1] if p.size() else from
	return Vector2(end.x - to.x, end.z - to.z).length() + absf(end.y - to.y)


## Anything you could walk to, you still can. And no broken window is a way out.
func _walk(l: Level, before: Array) -> void:
	var from := l.near_floor(l.start_pos)
	var lost := 0
	for q: Array in before:
		if _gap(l, from, q[0]) > q[1] + 1.2:
			lost += 1
			print("    farther than it was: %s" % q[0])
	_same("%d places can still be walked to" % before.size(), lost == 0)
	for k in l.breakables:
		if k.what != "pane" or k.need != "":
			continue
		var c := k.centre()
		if k.whole_box().position.y > l.b.rooms[k.in_room].y + 2.0:
			continue  # over a doorway
		c.y = l.b.rooms[k.in_room].y + 0.2
		var z := k.global_basis.z * 1.1
		var a := l.near_floor(c + z)
		var b := l.near_floor(c - z)
		if absf(a.y - b.y) > 0.8 or Vector2(a.x - c.x, a.z - c.z).length() > 1.8 or Vector2(b.x - c.x, b.z - c.z).length() > 1.8:
			continue
		var p := l.route(a, b)
		var long := 0.0
		for i in range(1, p.size()):
			long += p[i].distance_to(p[i - 1])
		if long < 3.0 and p.size() and p[-1].distance_to(b) < 0.5:
			_same("no way through the window %s: %s" % [k.id, p], false)


func _same(words: String, ok: bool) -> void:
	print("  %s  %s" % ["ok   " if ok else "WRONG", words])
	if not ok:
		bad += 1
