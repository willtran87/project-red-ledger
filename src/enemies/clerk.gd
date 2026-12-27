class_name Clerk
extends Enemy
## Ember Clerk. Throws fire you can walk around, as long as you are walking.

func stats() -> Dictionary:
	return {"kind": "clerk", "hp": 65.0, "speed": 3.8, "radius": 0.38, "height": 1.8, "turn_rate": 6.5, "stride": 1.2}

func model_path() -> String:
	return "enemies/ember_clerk"

func built() -> void:
	var l := OmniLight3D.new()
	l.light_color = Color("ff6a20")
	l.light_energy = 0.9
	l.omni_range = 4.5
	l.position.y = 1.3
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		l.light_cull_mask = 0x7FFFF
	add_child(l)

func hunt(_dt: float) -> void:
	if sees:
		if dist() < 2.3 and cool <= 0.4:
			begin("claw", false)
			return
		circle(5.0, 12.0, 0.9)
		if cool <= 0.0:
			begin("throw")
	else:
		travel(target.global_position)

func _toss(yaw_: float, skill: float) -> void:
	var h := rig.spot("hand_r")
	if not Combat.clear(self, centre(), h):
		h = centre()
	var d := (lead(h, 15.0, skill) - h)
	var up := clampf(d.length() * 0.012, 0.0, 0.4)
	Projectile.launch(self, "fire", h, (d.normalized().rotated(Vector3.UP, yaw_) + Vector3.UP * up * 0.12).normalized() * 15.0 * pace, 13.0, {"radius": 1.4, "splash": 5.0, "kind": "fire"})

func doing(dt: float) -> void:
	face_to = target.centre()
	match act:
		"throw":
			if t < 0.5:
				drift(target.global_position - global_position, 0.25)
			if at_time(0.5 / pace, dt):
				Sfx.at("clerk_fire", centre(), 1.0)
				_toss(0.0, 0.7)
				if Game.difficulty >= 2 and randf() < 0.45:
					_toss(0.2, 0.4)
					_toss(-0.2, 0.4)
			if t > 0.9:
				finish(1.25)
		"claw":
			if at_time(0.3, dt):
				Sfx.at("clerk_fire", centre(), -3.0, 1.2)
				strike(1.6, 12.0)
			if t > 0.65:
				finish(0.6)

func pose(_dt: float) -> void:
	if state == FALTER:
		slump()
		return
	if state == STUN:
		jitter()
		return
	walk_cycle(0.55, 0.4, 0.14)
	var a := head_aim()
	rig.turn("head", a.x, a.y, sin(Game.clock * 1.1 + facing) * 0.12)
	if act == "throw":
		var k := t * pace
		if k < 0.5:
			rig.turn("arm_r", 0.9 - 3.4 * minf(k * 2.4, 1.0), 0, -0.5)
			rig.turn("fore_r", -1.1)
			rig.turn("torso", -0.22, -0.6, 0)
			rig.turn("arm_l", -1.2, 0, 0.3)
			if randf() < 0.3:
				Fx.burst("spark_red", rig.spot("hand_r"), Vector3.UP, 0.25)
		else:
			rig.turn("arm_r", -0.9, 0.4, 0.2)
			rig.turn("fore_r", -0.1)
			rig.turn("torso", 0.4, 0.55, 0)
	elif act == "claw":
		var up := t < 0.3
		rig.turn("arm_r", -2.4 if up else -0.7, 0, -0.5 if up else 0.4)
		rig.turn("arm_l", -2.4 if up else -0.7, 0, 0.5 if up else -0.4)
		rig.turn("torso", -0.2 if up else 0.4)
	elif state == HUNT:
		rig.turn("arm_l", -0.5, 0, 0.35)
		rig.turn("arm_r", -0.5, 0, -0.35)
		rig.turn("fore_l", -1.0)
		rig.turn("fore_r", -1.0)

func fell_apart(_info: Dictionary) -> void:
	Fx.burst("fire", centre(), Vector3.UP, 0.5)
	Fx.burst("paper_burn", centre(), Vector3.UP, 0.7)
