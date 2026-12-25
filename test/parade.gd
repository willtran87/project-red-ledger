extends Node
## Photographs every enemy up close: standing, side on, attacking, buckled and gone.
## godot --path . res://test/parade.tscn -- shots=DIR [only=drone,hound]

const KINDS := {"mail": 2.6, "clerk": 2.8, "warden": 3.2, "drone": 2.6, "hound": 3.0, "officer": 3.6, "counsel": 3.4, "mass": 5.0, "director": 6.0}
const ACTS := {"mail": "swipe", "clerk": "throw", "warden": "shoot", "drone": "beam", "hound": "crouch", "officer": "beam", "counsel": "appeal", "mass": "spit", "director": "volley"}

var o := {}
var cam: Camera3D


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for a in OS.get_cmdline_user_args():
		o[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
	Game.bot = true
	Game.settings.captions = false
	var main: Node = load("res://src/main.gd").new()
	main.name = "Main"
	add_child(main)
	await get_tree().process_frame
	main.play(0)
	while main.busy:
		await get_tree().process_frame
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	var l: Level = main.level
	var p: Player = l.player
	main.hud.visible = false
	p.arms.visible = false
	for e in l.enemies.duplicate():
		l.enemies.erase(e)
		e.queue_free()
	p.frozen = true
	p.global_position = Vector3(46.0, 0.05, 4.0)
	cam = Camera3D.new()
	cam.fov = 50.0
	add_child(cam)
	for kind: String in KINDS:
		if o.has("only") and not kind in o.only.split(","):
			continue
		var d: float = KINDS[kind]
		var at := Vector3(51.0, 0.0, 4.0)
		var e := l.foe(kind, at.x, at.z, 0.0, 270.0, {"free": true})
		e.to(Enemy.HUNT)
		cam.make_current()
		var c: Vector3 = at + Vector3.UP * (e.height * 0.55 + e.flying)
		for i in 12:
			await get_tree().process_frame
		e.set_physics_process(true)
		await _shot(e, kind, "a", c + Vector3(-d, 0.25, d * 0.45), c, 14)
		await _shot(e, kind, "b", e.global_position + Vector3(-d * 0.3, e.height * 0.6 + e.flying, -d), e.global_position + Vector3.UP * (e.height * 0.55 + e.flying), 10)
		e.begin(ACTS[kind], false)
		await _shot(e, kind, "c", Vector3.INF, Vector3.ZERO, 50)
		if not e.tough:
			e.buckle()
			await _shot(e, kind, "d", Vector3.INF, Vector3.ZERO, 24)
		e.die({"by": p, "kind": "nail", "dir": Vector3.RIGHT, "pos": e.centre()})
		await _shot(null, kind, "e", c + Vector3(-d * 1.1, 0.9, d * 0.5), c - Vector3.UP * e.height * 0.3, 30)
		p.health = 100.0
		for i in 20:
			await get_tree().process_frame
		if is_instance_valid(e):
			l.enemies.erase(e)
			e.queue_free()
		for n in 6:
			await get_tree().process_frame
	get_tree().quit()


func _shot(e: Enemy, kind: String, tag: String, from: Vector3, to: Vector3, wait: int) -> void:
	for i in wait:
		await get_tree().process_frame
		Game.level.player.health = 100.0
		if from == Vector3.INF and is_instance_valid(e):
			var c := e.global_position + Vector3.UP * (e.height * 0.55)
			var side := e.forward().rotated(Vector3.UP, 0.5) * float(KINDS[kind]) * 1.05
			cam.look_at_from_position(c + side + Vector3.UP * 0.2, c)
		elif from != Vector3.INF:
			cam.look_at_from_position(from, to)
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	img.resize(960, 540, Image.INTERPOLATE_LANCZOS)
	img.save_jpg("%s/%s_%s.jpg" % [o.shots, kind, tag], 0.92)
