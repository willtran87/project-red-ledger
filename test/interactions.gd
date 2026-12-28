extends Node
## godot --headless --path . res://test/interactions.tscn -- quiet
## For pictures, replace --headless with --fixed-fps 60 and append shots=DIR.

const FrameBudget := preload("res://test/frame_budget.gd")

var main: Node
var bad := 0
var shots := ""


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("shots="):
			shots = arg.trim_prefix("shots=")
	seed(1)
	Game.bot = true
	Game.resume = {}
	main = load("res://src/main.gd").new()
	main.name = "Main"
	add_child(main)
	await get_tree().process_frame
	await _open(0)
	await _office(main.level)
	await _reload(main.level)
	await _open(2)
	await _table(main.level, "retained")
	await _open(3)
	await _table(main.level, "minutes")
	main._drop_level()
	Mats.forget()
	await FrameBudget.finish_audio(get_tree())
	print("INTERACTIONS %s" % ("ok" if bad == 0 else "%d wrong" % bad))
	get_tree().quit(1 if bad else 0)


func _check(what: String, ok: bool) -> void:
	print("  %s %s" % ["ok" if ok else "FAIL", what])
	if not ok:
		bad += 1


func _open(ch: int) -> void:
	if ch > 0:
		Game.resume = {}
		main._kit(ch)
	main.play(ch)
	while main.busy:
		await get_tree().process_frame
	main.hud.visible = false
	main.level.player.arms.visible = false
	for e in main.level.enemies:
		e.set_physics_process(false)


func _shot(name_: String) -> void:
	if shots != "":
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(shots.path_join(name_ + ".png"))


func _paper(l: Level, doc: String) -> Paper:
	for u in l.usables:
		if u is Paper and u.doc == doc:
			return u
	return null


func _label(l: Level, words: String) -> Label3D:
	for n: Label3D in l.find_children("*", "Label3D", true, false):
		if n.text.replace("\n", " ") == words:
			return n
	return null


func _stand(p: Player, at: Vector3, look: Vector3) -> void:
	p.global_position = at
	p.velocity = Vector3.ZERO
	p.reset_physics_interpolation()
	var dir := (look - p.eye()).normalized()
	p.face(atan2(-dir.x, -dir.z), asin(dir.y))
	for i in 6:
		await get_tree().process_frame


func _office(l: Level) -> void:
	var notice := _paper(l, "notice")
	_check("the claim is absent until delivered", not l.done("tube") and not notice.visible and not notice.can_use())
	l.do("tube")
	_check("the delivered claim is readable", notice.visible and notice.can_use())
	var d: Door = l.doors.panel
	var centre := d.global_position + Vector3.UP * 1.55
	await _stand(l.player, Vector3(31, 0.05, 4.3), centre)
	var label := _label(l, "OUT OF ORDER")
	await _shot("closed")
	_check("the closed door has a warning", d.is_shut() and label != null and label.is_visible_in_tree())
	if label == null:
		return
	var shut := label.global_position
	var normal := d.global_basis.z
	var hit := Combat.ray(l, shut + normal * 0.3, shut - normal * 0.3)
	var leaf := hit.get("collider") as AnimatableBody3D
	_check("a moving leaf backs the sign", leaf != null and leaf.get_parent() == d)
	if leaf == null:
		return
	var local := leaf.to_local(shut)
	var follows := true
	l.player.global_position = Vector3(31, 0.05, 5.7)
	for i in 24:
		await get_tree().physics_frame
		follows = follows and leaf.to_local(label.global_position).is_equal_approx(local)
		if i == 7:
			await _shot("opening")
	await _shot("open")
	_check("the warning rides the door throughout its travel", follows and shut.distance_to(label.global_position) > 0.6)
	_check("the open doorway is clear", absf(d.to_local(label.global_position).x) > d.width * 0.5 and Combat.ray(l, centre + normal, centre - normal).is_empty())
	await _stand(l.player, Vector3(31, 0.05, 4.3), centre)
	for i in 24:
		await get_tree().physics_frame
	_check("the warning returns when the door closes", d.is_shut() and label.global_position.is_equal_approx(shut))


func _reload(l: Level) -> void:
	const WORDS := "STILL HERE?"
	await _stand(l.player, Vector3(33.6, 0.05, 0), Vector3(33.6, 1.75, -1.8))
	_check("the hall is unmarked before the blackout", _label(l, WORDS) == null)
	l.do("blackout")
	var goal := l.objective
	l.do("notice")
	_check("reading the claim late does not reset the objective", l.objective == goal)
	for i in 90:
		await get_tree().physics_frame
	_check("the message appears in the hall after the blackout", _label(l, WORDS) != null)
	var previous := l.b.order.map(func(r: Builder.Room) -> WeakRef: return weakref(r))
	l.save_here()
	await _open(0)
	_check("a checkpoint preserves the message", _label(main.level, WORDS) != null)
	_check("a checkpoint preserves the delivered claim", _paper(main.level, "notice").can_use())
	_check("the old rooms are released on reload", previous.all(func(r: WeakRef) -> bool: return r.get_ref() == null))


func _table(l: Level, doc: String) -> void:
	var paper := _paper(l, doc)
	var at := paper.global_position
	await _stand(l.player, Vector3(at.x, 0.05, at.z - 1.3), at)
	await _shot(doc)
	_check("the player can focus on '%s' from beside the table" % doc, l.player.focus == paper)
	var hit := Combat.ray(l, at + Vector3.UP * 0.35, at - Vector3.UP * 0.1)
	var table := hit.get("collider") as Breakable
	_check("'%s' rests on a protected tabletop" % doc, table != null and table.what == "reading_table" and absf(hit.position.y - at.y) < 0.01 and table.held())
