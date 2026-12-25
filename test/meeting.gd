extends Node
## The boardroom doors in chapter 4. Wherever you are when the call ends, the fight has to start with you in the room.
## godot --headless --path . res://test/meeting.tscn -- [only=ante,dash]

const DOOR := Vector3(46, 0, 0)
const PHONE := Vector3(47.6, 0.05, 2.6)
## where you are when the call is over, and whether it was the phone or only walking in that set the clock going
const PLACES := {
	"ante": [Vector3(42, 0.05, 0), true],
	"far": [Vector3(20, 0.05, 0), true],
	"doorway": [Vector3(46, 0.05, 0), true],
	"unanswered": [Vector3(42, 0.05, 0), false],
	"phone": [PHONE, true],
	"inside": [Vector3(52, 0.05, 2), true],
	"lid": [Vector3(62, 0.05, 1), true],
	"dash": [Vector3(48.2, 0.05, 0), true],
}
const OUTSIDE := ["ante", "far", "doorway", "unanswered"]
var o := {}
var main: Node
var bad := 0
var l: Level
var p: Player


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a in OS.get_cmdline_user_args():
		o[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
	Game.bot = true
	Game.save_file = "user://test_meeting.json"
	# Four times as fast, with steps as small as ever.
	Game.speed = 4.0
	Engine.physics_ticks_per_second = 240
	Engine.max_physics_steps_per_frame = 32
	main = load("res://src/main.gd").new()
	main.name = "Main"
	add_child(main)
	await get_tree().process_frame
	for name: String in PLACES:
		if o.has("only") and not name in o.only.split(","):
			continue
		await _try(name)
	main._drop_level()
	Mats.forget()
	print("MEETING %s" % ("ok" if bad == 0 else "%d wrong" % bad))
	get_tree().quit(1 if bad else 0)


func _try(name: String) -> void:
	Game.resume = {}
	main._kit(3)
	main.play(3)
	while main.busy:
		await get_tree().process_frame
	Engine.time_scale = Game.speed
	l = main.level
	p = l.player
	l.doors["ante"].unlock(true)
	for e in l.enemies.duplicate():
		l.enemies.erase(e)
		e.queue_free()
	var d: Door = l.doors["board"]
	print(" %s" % name)
	# Into the room, which starts one clock, and to the phone, which starts the other.
	_put(Vector3(52, 0.05, 0))
	await _wait(0.3)
	if PLACES[name][1]:
		_put(PHONE)
		l.do("told")
	await _wait(2.0)
	_put(PLACES[name][0])
	if name == "dash":
		# The moment the doors start to close, straight back out between them.
		p.face(PI * 0.5, 0.0)
		await _until(func() -> bool: return d.sealed, 20.0)
		p.dash()
		await _wait(1.0)
		print("    the dash got to x %.1f" % p.global_position.x)
	else:
		await _wait(18.0)
	if name in OUTSIDE:
		_same("nothing starts without you", not l.done("meeting") and not d.sealed)
		_same("and you are told where to be", l.objective == "Go to the boardroom")
	elif name != "dash":
		_same("it starts on time", l.done("meeting"))
	await _walk(Vector3(50, 0, 0), 12.0)
	_same("you can walk in (x %.1f)" % p.global_position.x, _in_room())
	_same("he comes up", await _until(func() -> bool: return l.done("risen"), 14.0))
	await _wait(1.0)
	_same("you are in there with him, alive (%.1f %.1f %.1f)" % [p.global_position.x, p.global_position.y, p.global_position.z], p.alive and _in_room() and p.global_position.y > -0.5)
	_same("and the doors are shut", d.sealed and d.is_shut())
	if name == "dash":
		await _slipped(d)
	l.do("director_clear")
	await _wait(0.5)
	_same("they open again when it is over", not d.sealed)


## However it came about, being on the wrong side of the doors in the middle of it must not be the end.
func _slipped(d: Door) -> void:
	var boss: Enemy = l._boss
	_put(Vector3(44.6, 0.05, 0))
	await _wait(1.0)
	_same("shut out in the middle of it, the doors let you in", not d.sealed and not d.is_shut())
	_put(Vector3(50, 0.05, -2))
	boss.global_position = Vector3(43, 0.05, 0)
	await _wait(0.1)
	_same("they do not shut him out either", not d.sealed)
	boss.global_position = Vector3(56, 0.05, 6)
	await _wait(1.0)
	_same("and shut once you are both in", d.sealed and d.is_shut())


func _in_room() -> bool:
	return p.global_position.x > DOOR.x + 0.5 and p.global_position.x < 80.0


func _put(at: Vector3) -> void:
	p.global_position = at
	p.velocity = Vector3.ZERO
	p.reset_physics_interpolation()


func _process(_dt: float) -> void:
	if is_instance_valid(p) and p.alive:
		p.health = 100.0


## On foot, with the keys.
func _walk(to: Vector3, secs: float) -> void:
	var t := 0.0
	while t < secs and p.alive:
		var way := to - p.global_position
		# Round to the middle of the doorway first.
		if p.global_position.x < DOOR.x - 1.0:
			way = DOOR - Vector3(0.6, 0, 0) - p.global_position
		elif p.global_position.x > to.x:
			break
		p.face(atan2(-way.x, -way.z), 0.0)
		Input.action_press("forward")
		await get_tree().physics_frame
		t += get_physics_process_delta_time()
	Input.action_release("forward")
	await _wait(0.4)


func _wait(s: float) -> void:
	await get_tree().create_timer(s, true, true).timeout


func _until(what: Callable, secs: float) -> bool:
	var t := 0.0
	while t < secs:
		if what.call():
			return true
		await get_tree().physics_frame
		t += get_physics_process_delta_time()
	return what.call()


func _same(words: String, ok: bool) -> void:
	print("    %s %s" % ["ok    " if ok else "WRONG ", words])
	if not ok:
		bad += 1
