extends "res://test/look_office.gd"
func _ready() -> void:
	var env: Environment
	var b := Builder.new(self)
	var we := Look.environment({}); add_child(we); env = we.environment
	b.room("lobby", [0, 0, 12, 9], 0.0, 4.2, "lobby")
	b.room("desk", [12, 5, 20, 12], 0.0, 2.8, "office")
	b.window("lobby", "desk", Vector2(12, 7), 3.2, 1.5, 0.95)
	b.build()
	var ls: Array[Lamp] = []
	for x: float in [3.0, 9.0]:
		for z: float in [2.4, 6.6]:
			ls.append(Lamp.troffer(b.rooms["lobby"], Vector3(x, 4.2, z), Color("fff0dc"), 3.0))
	var cam := Camera3D.new(); add_child(cam); cam.look_at_from_position(Vector3(1.2, 1.7, 7.4), Vector3(12, 1.4, 3.4))
	var vp := get_viewport()
	RenderingServer.viewport_set_measure_render_time(vp.get_viewport_rid(), true)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	print("size ", vp.size)
	var tests := {
		"all": func() -> void: pass,
		"no sdfgi": func() -> void: env.sdfgi_enabled = false,
		"no ssil": func() -> void: env.ssil_enabled = false,
		"no ssao": func() -> void: env.ssao_enabled = false,
		"no ssr": func() -> void: env.ssr_enabled = false,
		"no fog": func() -> void: env.volumetric_fog_enabled = false,
		"no glow": func() -> void: env.glow_enabled = false,
		"no lampshadow": func() -> void: for l in ls: l.light.shadow_enabled = false,
		"no lamps": func() -> void: for l in ls: l.light.hide(); l.set_process(false),
	}
	for k: String in tests:
		tests[k].call()
		for i in 25: await get_tree().process_frame
		var t := 0.0
		for i in 30:
			await get_tree().process_frame
			t += RenderingServer.viewport_get_measured_render_time_gpu(vp.get_viewport_rid())
		print("%-16s %.2f ms gpu" % [k, t / 30.0])
	get_tree().quit()
