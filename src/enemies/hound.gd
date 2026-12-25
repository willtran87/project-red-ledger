class_name Hound
extends Enemy
## Exposure Hound. Measures the distance, then removes it.

var spin := 0.0

func stats() -> Dictionary:
	return {"kind": "hound", "hp": 90.0, "speed": 8.6, "radius": 0.55, "height": 1.05, "turn_rate": 8.0, "stride": 1.35, "burst_kind": "spark", "falter_at": 0.35}

func model_path() -> String:
	return "enemies/exposure_hound"

func hunt(_dt: float) -> void:
	var d := dist()
	if sees and d < 13.0:
		circle(4.0, 8.0, 0.9)
		if cool <= 0.0 and absf(target.global_position.y - global_position.y) < 3.0:
			begin("crouch" if d > 2.6 else "bite")
	else:
		travel(target.global_position)

func doing(dt: float) -> void:
	match act:
		"crouch":
			face_to = target.centre()
			if t > 0.46 / pace:
				var aim_ := lead(centre(), 15.0, 0.85)
				var to_ := aim_ - centre()
				var flat := Vector3(to_.x, 0, to_.z)
				var time := clampf(flat.length() / 15.5, 0.25, 0.8)
				velocity = flat / time * 1.05 + Vector3.UP * (to_.y * 0.5 / time + 11.0 * time)
				Sfx.at("hound_fire", centre(), 1.0)
				act = "leap"
				t = 0.0
		"leap":
			face_to = global_position + velocity
			if centre().distance_to(target.centre()) < 1.5 and not _pinned:
				strike(1.7, 17.0, -1.0)
				velocity = velocity * 0.3
				act = "land"
				t = 0.0
			elif (t > 0.15 and is_on_floor()) or t > 1.6:
				act = "land"
				t = 0.0
				Fx.burst("spark", global_position, Vector3.UP, 1.0)
				Sfx.at("impact_metal", global_position, 2.0, 0.6)
		"land":
			velocity = velocity.lerp(Vector3.ZERO, minf(1.0, dt * 6.0))
			if t > 0.65:
				finish(0.9)
		"bite":
			face_to = target.centre()
			if at_time(0.26, dt):
				strike(1.7, 12.0)
			if t > 0.6:
				finish(0.6)

func pose(dt: float) -> void:
	var v := Vector2(velocity.x, velocity.z).length()
	spin += v * dt * 2.6
	rig.set_now("chest_wheel", spin)
	rig.set_now("hip_wheel", spin)
	var a := head_aim()
	var k := clampf(v / speed, 0.0, 1.2)
	rig.turn("neck", a.x * 0.5 - 0.1, a.y * 0.5)
	rig.turn("head", a.x * 0.5, a.y * 0.5)
	rig.turn("jaw", 0.12 + 0.1 * sin(Game.clock * 9.0))
	rig.turn("tail", 0.3 + 0.2 * sin(Game.clock * 3.0), sin(Game.clock * 5.0) * 0.5)
	if state == FALTER:
		rig.turn("body", 0.35, 0, 0.2)
		rig.shift("body", Vector3(0, -0.3, 0))
		for l: String in ["leg_fl", "leg_fr"]:
			rig.turn(l, -1.0)
		for l: String in ["leg_bl", "leg_br"]:
			rig.turn(l, 0.6)
		rig.turn("jaw", 0.8)
		return
	# A gallop: hind pair, then front pair.
	var f := sin(phase)
	var b := sin(phase + 1.9)
	rig.turn("body", 0.1 * cos(phase + 0.6) * k, 0, 0)
	rig.shift("body", Vector3(0, 0.09 * absf(sin(phase * 0.5)) * k, 0))
	rig.turn("leg_fl", -0.75 * f * k)
	rig.turn("leg_fr", -0.75 * sin(phase - 0.45) * k)
	rig.turn("leg_bl", -0.8 * b * k)
	rig.turn("leg_br", -0.8 * sin(phase + 1.5) * k)
	rig.turn("shin_fl", 0.55 * maxf(cos(phase), 0) * k)
	rig.turn("shin_fr", 0.55 * maxf(cos(phase - 0.45), 0) * k)
	rig.turn("shin_bl", -0.55 * maxf(cos(phase + 1.9), 0) * k)
	rig.turn("shin_br", -0.55 * maxf(cos(phase + 1.5), 0) * k)
	match act:
		"crouch":
			rig.shift("body", Vector3(0, -0.26, -0.18))
			rig.turn("body", -0.12)
			rig.turn("leg_fl", -0.9)
			rig.turn("leg_fr", -0.9)
			rig.turn("leg_bl", -0.5)
			rig.turn("leg_br", -0.5)
			rig.turn("jaw", 0.55)
			rig.set_now("chest_wheel", spin + t * t * 90.0)
			if randf() < 0.4:
				Fx.burst("spark", global_position + Vector3.UP * 0.1, -forward() + Vector3.UP, 0.4)
		"leap":
			rig.turn("body", -0.25 if velocity.y > 0.0 else 0.2)
			rig.turn("leg_fl", -1.2)
			rig.turn("leg_fr", -1.2)
			rig.turn("leg_bl", 1.0)
			rig.turn("leg_br", 1.0)
			rig.turn("jaw", 0.8)
		"bite":
			rig.turn("neck", -0.4 if t < 0.26 else 0.4)
			rig.turn("jaw", 0.9 if t < 0.26 else 0.0)
