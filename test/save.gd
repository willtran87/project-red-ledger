extends Node
## Writes a real save to disk, throws everything away, and reads it back. Then feeds it damaged ones.
## Uses its own file, never yours.  godot --headless --path . res://test/save.tscn

const FILE := "user://test_ledger.json"
var main: Node
var bad := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.save_file = FILE
	_clean()
	_fresh()
	Game._load()
	_same("no save is a fresh start", Game.resume.is_empty() and Game.progress.unlocked == 1)
	main = load("res://src/main.tscn").instantiate()
	add_child(main)
	await _wait(0.5)
	Game.difficulty = 3
	Game.settings.fov = 111.0
	Game.settings.captions = false
	Game.rebind("jump", KEY_J, false)
	Game.progress.unlocked = 3
	main._kit(2)
	main.play(2)
	while main.busy:
		await get_tree().process_frame
	var l: Level = main.level
	l.do("ray")
	l.player.health = 61.0
	l.player.arms.give("staples", 7)
	l.save_here() if l.has_method("save_here") else l.keep()
	await _wait(0.3)
	var a := _facts()
	_same("a file was written", FileAccess.file_exists(FILE))
	_fresh()
	Game._load()
	Game.bind_all()
	_same("settings came back", Game.settings.fov == 111.0 and Game.settings.captions == false and Game.code_of("jump", false) == KEY_J)
	_same("progress came back", Game.progress.unlocked == 3 and Game.difficulty == 3)
	main._drop_level()
	await _wait(0.3)
	main.menu.chose.emit("continue", null)
	await _wait(0.2)
	while main.busy:
		await get_tree().process_frame
	var b := _facts()
	_same("the same place, health, weapons and enemies\n        %s\n        %s" % [a, b], a == b)
	Game.save()
	_same("the save before it is kept", FileAccess.file_exists(FILE + ".bak"))
	main._drop_level()
	var good := FileAccess.get_file_as_string(FILE)
	# A save cut off halfway falls back to the one before.
	_write(FILE, good.left(good.length() / 2))
	_fresh()
	Game._load()
	_same("half a file: the older save is used", Game.settings.fov == 111.0 and not Game.resume.is_empty())
	DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE + ".bak"))
	for junk: Array in [["nothing", ""], ["noise", "\u0001\u0002 not json {{{"], ["a list", "[1,2,3]"], ["nonsense values", '{"settings":{"fov":"wide","quality":99,"keys":4},"progress":{"unlocked":"all","best":3},"resume":{"chapter":77,"player":{},"flags":{}}}'], ["wrong shapes", '{"settings":5,"progress":[],"resume":"yes"}']]:
		_write(FILE, junk[1])
		_fresh()
		Game._load()
		Game.bind_all()
		Game.apply_settings()
		_same("%s: starts anyway" % junk[0], Game.resume.is_empty() and Game.settings.fov == 100.0 and Game.settings.quality <= 3 and Game.progress.unlocked == 1)
	main.menu.title()
	await _wait(0.2)
	_clean()
	print("SAVE %s" % ("ok" if bad == 0 else "%d wrong" % bad))
	Mats.forget()
	get_tree().quit(bad)


func _facts() -> Array:
	var p: Player = main.level.player
	return [Game.chapter, Game.difficulty, snappedf(p.health, 0.1), p.arms.have.keys(), p.arms.ammo, main.level.done("ray"), main.level.enemies.size(), snapped(p.global_position, Vector3.ONE * 0.1)]


func _fresh() -> void:
	Game.settings = Game.DEFAULTS.duplicate(true)
	Game.progress = {"unlocked": 1, "best": {}, "finished": false, "difficulty": 2}
	Game.resume = {}
	Game.difficulty = 2


func _write(path: String, words: String) -> void:
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_string(words)
	f.close()


func _clean() -> void:
	for s: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(FILE + s):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE + s))


func _wait(s: float) -> void:
	await get_tree().create_timer(s, true, false, true).timeout


func _same(what: String, ok: bool) -> void:
	print("%s  %s" % ["ok   " if ok else "WRONG", what])
	if not ok:
		bad += 1
