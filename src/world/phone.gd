class_name Phone
extends Usable
## A desk phone. It rings when it has something to say. You can let it ring.

var lines: Array = []
var ringing := false
var room_layer := 0xFFFF
var _loop: AudioStreamPlayer3D
var _light: OmniLight3D
var _hand: Node3D
var _rest := Transform3D()
var _t := 0.0


func _ready() -> void:
	prompt = "Answer"
	var m := Mats.model("props/desk_phone", "local")
	add_child(m)
	for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		mi.layers = 1 << 16
	_hand = m.find_child("handset", true, false)
	if _hand:
		_rest = _hand.transform
	_light = OmniLight3D.new()
	_light.light_color = Color("ff3030")
	_light.omni_range = 3.2
	_light.position = Vector3(0, 0.25, 0.1)
	_light.light_cull_mask = room_layer | ((0x7 if RenderingServer.get_current_rendering_method() == "gl_compatibility" else 0xF) << 16)
	_light.distance_fade_enabled = true
	_light.distance_fade_begin = 18.0
	_light.distance_fade_length = 4.0
	_light.visible = false
	add_child(_light)
	set_process(false)
	if opt.get("now", false):
		ring()


func ring() -> void:
	if used or ringing:
		return
	ringing = true
	set_process(true)
	_loop = Sfx.loop("phone_ring_loop", self, 4.0, 1.6)
	if _loop.stream:
		_loop.play()


func can_use() -> bool:
	return ringing and not used


func use(_p: Player) -> void:
	used = true
	Game.level.take(id)
	stop()
	Sfx.at("phone_pickup", global_position, 2.0)
	if _hand:
		var tw := create_tween()
		tw.tween_property(_hand, "position", _rest.origin + Vector3(0.12, 0.22, 0.12), 0.25).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(_hand, "rotation", Vector3(0.5, 0.7, 0.4), 0.25)
	for l: String in lines:
		Sfx.say(l, 0.45)
	if opt.has("flag"):
		Game.level.do(opt.flag)
	_put_down()


## When whoever it was has finished.
func _put_down() -> void:
	await get_tree().create_timer(1.0).timeout
	while Sfx.talking():
		await get_tree().create_timer(0.3).timeout
	Sfx.at("phone_hangup", global_position, 0.0)
	if _hand:
		var tw := create_tween()
		tw.tween_property(_hand, "transform", _rest, 0.35).set_trans(Tween.TRANS_QUAD)


func stop() -> void:
	ringing = false
	set_process(false)
	if _loop and is_instance_valid(_loop):
		_loop.queue_free()
	_light.visible = false


func spent() -> void:
	used = true
	stop()


func _process(dt: float) -> void:
	if not ringing:
		return
	_t += dt
	var on := fmod(_t, 4.0) < 2.0
	_light.visible = on and fmod(_t, 0.16) < 0.09
	_light.light_energy = 2.4
	if _hand:
		var shake := Vector3(randf_range(-1, 1), randf_range(0, 1), 0) * 0.003 if on else Vector3.ZERO
		# From across a room three millimetres is less than a dot on the screen, but the lamps round it would still
		# draw all their shadows again for it.
		var cam := get_viewport().get_camera_3d()
		if cam and cam.global_position.distance_squared_to(global_position) > 144.0:
			shake = Vector3.ZERO
		_hand.transform = _rest.translated(shake)
