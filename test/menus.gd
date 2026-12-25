extends Node
## Photographs the title and every menu.  godot --path . res://test/menus.tscn -- shots=DIR

var main: Node
var dir := ""


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("shots="):
			dir = a.trim_prefix("shots=")
	Game.bot = true
	main = load("res://src/main.tscn").instantiate()
	add_child(main)
	await get_tree().create_timer(5.0).timeout
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	await _snap("0title")
	var m: Menu = main.menu
	Game.progress.unlocked = 5
	m.difficulty(0)
	await _snap("1difficulty")
	m.chapters()
	await _snap("2chapters")
	m.settings(m.title)
	await _snap("3settings")
	m.controls(m.title)
	await _snap("4controls")
	m.read("iris")
	await _snap("5paper")
	m.tally({"kills": 57, "total": 59, "secrets": 2, "secrets_total": 3, "items": 6, "items_total": 9, "denied": 14, "time": 512.0, "stats": {"dealt": 9120.0, "taken": 640.0, "recovered": 410.0, "denied": 14}}, 2)
	await _snap("6tally")
	m.loading(3)
	await _snap("7loading")
	m.dead()
	await _snap("8dead")
	m.pause()
	await _snap("9pause")
	get_tree().quit()


func _snap(n: String) -> void:
	await get_tree().create_timer(1.3).timeout
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [dir, n])
