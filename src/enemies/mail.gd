class_name Mail
extends Enemy
## Returned Mail. A crowd that does not stop.

func stats() -> Dictionary:
	return {"kind": "mail", "hp": 32.0, "speed": 6.6, "radius": 0.42, "height": 1.35, "turn_rate": 9.0, "weight": 1.6, "stride": 1.7, "falter_at": 0.5}

func model_path() -> String:
	return "enemies/returned_mail"

func hunt(_dt: float) -> void:
	var d := dist()
	if sees and d < 7.0:
		var to_ := target.global_position - global_position
		drift(to_, 1.05)
		drift(to_.cross(Vector3.UP) * sin(Game.clock * 3.0 + phase * 0.1), 0.35)
		if cool <= 0.0:
			if d < 2.1:
				begin("swipe", false)
			elif d > 3.4 and d < 6.5 and absf(to_.y) < 2.0 and randf() < 0.05:
				if begin("leap_wind"):
					pass
	else:
		travel(target.global_position)

func doing(dt: float) -> void:
	face_to = target.centre()
	match act:
		"swipe":
			if t < 0.2:
				drift(target.global_position - global_position, 0.7)
			if at_time(0.27, dt):
				Sfx.at("mail_fire", centre(), -2.0)
				strike(1.5, 9.0)
			if t > 0.62:
				finish(0.35)
		"leap_wind":
			if t > 0.32:
				var to_ := target.global_position - global_position
				velocity = Vector3(to_.x, 0, to_.z).normalized() * 10.5 + Vector3.UP * 5.2
				Sfx.at("mail_fire", centre())
				act = "leap"
				t = 0.0
				_token = _token
		"leap":
			if t > 0.05 and centre().distance_to(target.centre()) < 1.45:
				strike(1.6, 11.0, -1.0)
				velocity *= 0.2
				finish(0.8)
			elif t > 0.15 and is_on_floor() or t > 1.4:
				finish(0.5)

func pose(_dt: float) -> void:
	var v := clampf(Vector2(velocity.x, velocity.z).length() / speed, 0.0, 1.2)
	var a := head_aim()
	rig.turn("jaw", 0.1 + 0.12 * absf(sin(phase * 0.7)))
	if state == FALTER:
		slump()
		rig.turn("jaw", 0.7)
		return
	if state == STUN:
		jitter()
		return
	# Knuckle-running: arms reach together, legs bunch and kick.
	var s := sin(phase)
	rig.turn("torso", 0.12 * v + 0.1 * s * v - recoil * 0.4, 0, 0)
	rig.turn("head", a.x - 0.1 * v - 0.1 * s * v, a.y, sin(Game.clock * 2.3 + facing) * 0.08)
	rig.turn("arm_l", -0.75 * s * v - 0.1, 0, 0.12)
	rig.turn("arm_r", -0.75 * sin(phase + 0.5) * v - 0.1, 0, -0.12)
	rig.turn("fore_l", -0.2 - 0.5 * maxf(cos(phase), 0) * v)
	rig.turn("fore_r", -0.2 - 0.5 * maxf(cos(phase + 0.5), 0) * v)
	rig.turn("leg_l", 0.8 * s * v)
	rig.turn("leg_r", 0.8 * sin(phase + 0.7) * v)
	rig.turn("shin_l", 0.2 + 0.7 * maxf(-cos(phase), 0) * v)
	rig.turn("shin_r", 0.2 + 0.7 * maxf(-cos(phase + 0.7), 0) * v)
	rig.shift("hips", Vector3(0, 0.1 * absf(cos(phase * 1.0)) * v, 0))
	if act == "swipe":
		var up := t < 0.27
		rig.turn("arm_r", -2.5 if up else -0.5, 0.0 if up else 0.7, -0.4 if up else 0.5)
		rig.turn("arm_l", -1.4 if up else -0.8, 0, 0.6)
		rig.turn("torso", -0.25 if up else 0.45, -0.5 if up else 0.5, 0)
		rig.turn("jaw", 0.7)
	elif act == "leap_wind":
		rig.turn("torso", 0.5)
		rig.turn("arm_l", 0.7, 0, 0.3)
		rig.turn("arm_r", 0.7, 0, -0.3)
		rig.shift("hips", Vector3(0, -0.22, 0))
	elif act == "leap":
		rig.turn("torso", 0.35)
		rig.turn("arm_l", -2.3, 0, 0.3)
		rig.turn("arm_r", -2.3, 0, -0.3)
		rig.turn("leg_l", 0.7)
		rig.turn("leg_r", 0.9)
		rig.turn("jaw", 0.9)
