extends Node
## Photographs every room of a chapter from two opposite corners, as the player would see it,
## and measures how dark each picture is.  godot --path . res://test/tour.tscn -- ch=0 shots=DIR [do=flag,flag]

var o := {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a in OS.get_cmdline_user_args():
		o[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
	Game.bot = true
	Game.difficulty = 2
	Game.settings.captions = false
	Game.settings.crosshair = false
	var main: Node = load("res://src/main.gd").new()
	main.name = "Main"
	add_child(main)
	await get_tree().process_frame
	var ch := int(o.get("ch", 0))
	if ch > 0:
		main._kit(ch)
	main.play(ch)
	while main.busy:
		await get_tree().process_frame
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var l: Level = main.level
	var p: Player = l.player
	main.hud.visible = false
	p.arms.visible = false
	for f: String in o.get("do", "").split(",", false):
		l.do(f)
	if o.has("quiet"):
		for e in l.enemies.duplicate():
			l.enemies.erase(e)
			e.queue_free()
	for e in l.enemies:
		e.set_physics_process(false)
	p.frozen = true
	for i in 30:
		await get_tree().process_frame
	for r in l.b.order:
		var c: Vector2 = r.aabb.get_center()
		var half: Vector2 = r.aabb.size * 0.5
		for k in 2:
			var s := 1.0 if k == 0 else -1.0
			var from := Vector3(c.x - half.x * 0.62 * s, r.y, c.y - half.y * 0.62 * s)
			var q := l.near_floor(from)
			if absf(q.y - from.y) < 1.2 and q.distance_to(from) < maxf(half.x, half.y):
				from = q
			# Whatever is really underfoot there, even a platform or a bank of steps.
			var hit := l.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(from.x, r.y + r.h * 0.6, from.z), Vector3(from.x, r.y - 12.0, from.z), 1))
			if not hit.is_empty() and hit.position.y > from.y:
				from.y = hit.position.y
			var to := Vector2(c.x + half.x * 0.5 * s, c.y + half.y * 0.5 * s)
			p.global_position = from + Vector3.UP * 0.05
			p.velocity = Vector3.ZERO
			p.reset_physics_interpolation()
			p.face(atan2(-(to.x - from.x), -(to.y - from.z)), 0.0)
			for i in 40:
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var img := get_viewport().get_texture().get_image()
			img.resize(800, 450, Image.INTERPOLATE_LANCZOS)
			img.save_jpg("%s/%s_%d.jpg" % [o.shots, r.id, k], 0.9)
			var small: Image = img.duplicate()
			small.resize(40, 22, Image.INTERPOLATE_LANCZOS)
			var v := []
			for y in 22:
				for x in 40:
					v.append(small.get_pixel(x, y).get_luminance())
			v.sort()
			print("%-10s %d  median %.3f  bright %.3f%s" % [r.id, k, v[440], v[800], "   DARK" if v[440] < 0.045 else ""])
	get_tree().quit()
