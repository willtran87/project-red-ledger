extends Node
## Full screen, a window, an odd-shaped window and a tiny one: is the picture the right size, and is the display inside it?
## godot --path . res://test/screen.tscn -- shots=DIR

func _ready() -> void:
	Game.bot = true
	var dir := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("shots="):
			dir = a.substr(6)
	var main: Node = load("res://src/main.tscn").instantiate()
	add_child(main)
	await get_tree().process_frame
	main._kit(2)
	main.play(2)
	while main.busy:
		await get_tree().process_frame
	for e in main.level.enemies.duplicate():
		main.level.enemies.erase(e)
		e.queue_free()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var bad := 0
	for q: Array in [["window", Vector2i(1600, 900)], ["wide", Vector2i(2100, 900)], ["square", Vector2i(1000, 900)], ["small", Vector2i(960, 540)], ["full", Vector2i.ZERO]]:
		if q[0] == "full":
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
		else:
			DisplayServer.window_set_size(q[1])
		for i in 70 if q[0] == "full" else 25:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img := get_viewport().get_texture().get_image()
		var want := DisplayServer.window_get_size()
		var ok: bool = img.get_size() == want and (q[0] != "full" or want.x == DisplayServer.screen_get_size().x)  # a notch takes a strip off the top
		bad += 0 if ok else 1
		print("%s  %-7s window %s picture %s screen %s scale %.2f" % ["ok   " if ok else "WRONG", q[0], want, img.get_size(), DisplayServer.screen_get_size(), get_viewport().scaling_3d_scale])
		if dir != "":
			if img.get_width() > 1920:
				img.resize(1920, int(1920.0 * img.get_height() / img.get_width()), Image.INTERPOLATE_LANCZOS)
			img.save_png("%s/%s.png" % [dir, q[0]])
	DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
	print("SCREEN %s" % ("ok" if bad == 0 else "%d wrong" % bad))
	get_tree().quit(bad)
