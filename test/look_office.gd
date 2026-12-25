extends Node3D
# Visual target: a slice of office. godot --path . res://test/look_office.tscn -- out.png gi

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var gi := not args.has("nogi")
	add_child(Look.environment({"gi": gi}))
	var b := Builder.new(self)
	b.room("lobby", [0, 0, 12, 9], 0.0, 4.2, "lobby")
	b.room("hall", [12, 2, 20, 5], 0.0, 2.8, "office")
	b.room("desk", [12, 5, 20, 12], 0.0, 2.8, "office")
	b.room("closet", [0, 9, 6, 13], 0.0, 3.2, "service")
	b.door("lobby", "hall", Vector2(12, 3.5), 1.8, 2.3)
	b.window("lobby", "desk", Vector2(12, 7), 3.2, 1.5, 0.95)
	b.door("hall", "desk", Vector2(17, 5), 1.2, 2.2)
	b.door("lobby", "closet", Vector2(3, 9), 1.4, 2.3)
	b.build()
	var r: Builder.Room = b.rooms["lobby"]
	for x: float in [3.0, 9.0]:
		for z: float in [2.4, 6.6]:
			Lamp.troffer(r, Vector3(x, 4.2, z), Color("fff0dc"), 3.0)
	var h: Builder.Room = b.rooms["hall"]
	Lamp.troffer(h, Vector3(14.4, 2.8, 3.6), Color("fff0dc"), 2.0)
	Lamp.troffer(h, Vector3(18.0, 2.8, 3.6), Color("dcecff"), 2.0).mode = Lamp.FLICKER
	var k: Builder.Room = b.rooms["desk"]
	Lamp.troffer(k, Vector3(15.0, 2.8, 8.4), Color("fff0dc"), 2.0)
	Lamp.beacon(b.rooms["closet"], Vector3(3, 3.1, 11))
	var cam := Camera3D.new()
	cam.fov = 78
	add_child(cam)
	cam.look_at_from_position(Vector3(1.2, 1.7, 7.4), Vector3(12, 1.4, 3.4))
	for i in 90:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(args[0])
	cam.look_at_from_position(Vector3(13, 1.7, 11.2), Vector3(14, 1.3, 0))
	for i in 60:
		await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png(args[0].replace(".png", "_b.png"))
	print("fps ", Engine.get_frames_per_second(), " draws ", Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
	get_tree().quit()
