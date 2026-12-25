class_name Counsel
extends Enemy
## Bad-Faith Counsel. Moves to reopen every case you have closed.

var warned := 0.0  ## damage taken while casting

func stats() -> Dictionary:
	return {"kind": "counsel", "hp": 380.0, "speed": 3.9, "radius": 0.55, "height": 2.4, "flying": 0.32, "turn_rate": 3.6, "weight": 0.5, "falter_at": 0.2}

func model_path() -> String:
	return "enemies/bad_faith_counsel"

func hunt(_dt: float) -> void:
	if sees:
		circle(9.0, 18.0)
	else:
		travel(target.global_position)
	if cool <= 0.0:
		if Game.level.can_reopen(self) and randf() < 0.6:
			warned = 0.0
			begin("appeal")
		elif sees:
			begin("writ")

func hit(amount: float, _info: Dictionary) -> void:
	if act == "appeal":
		warned += amount
		if warned > 85.0:
			Sfx.at("counsel_pain", centre(), 3.0)
			Fx.burst("paper_big", centre(), Vector3.UP, 1.0)
			finish(2.4)

func doing(dt: float) -> void:
	face_to = target.centre()
	match act:
		"writ":
			for i in 4:
				if at_time(0.65 / pace + i * 0.13, dt):
					var m := rig.spot("hand_l" if i % 2 == 0 else "hand_r")
					var side := (1.0 if i % 2 == 0 else -1.0) * (0.45 + 0.2 * i)
					var d = (target.centre() - m).normalized().rotated(Vector3.UP, side) + Vector3.UP * 0.25
					Sfx.at("counsel_fire", m, 0.0)
					Projectile.launch(self, "writ", m, d.normalized() * 11.5 * pace, 11.0, {"homing": 105.0, "life": 4.5})
			if t > 1.5:
				finish(2.0)
		"appeal":
			if t < 1.7:
				if randf() < 0.35:
					Fx.burst("paper", centre() + Vector3.UP * 1.4, Vector3.UP, 1.0)
			if at_time(1.7, dt):
				Sfx.at("counsel_fire", centre(), 4.0, 0.7, 1.5)
				Fx.ring(global_position, Vector3.UP, 9.0, Color(1.0, 0.7, 0.25), 0.7)
				Fx.flash(centre(), Color("ffb347"), 12.0, 14.0, 0.6)
				Game.level.reopen(self, 3 if Game.difficulty >= 2 else 2)
			if t > 2.3:
				finish(4.5)

func pose(_dt: float) -> void:
	var local := velocity.rotated(Vector3.UP, -facing)
	var c := Game.clock
	rig.turn("hips", clampf(local.z * 0.05, -0.3, 0.3), 0, clampf(-local.x * 0.05, -0.3, 0.3))
	rig.turn("robe", clampf(-local.z * 0.05, -0.3, 0.3), 0, clampf(local.x * 0.05, -0.3, 0.3))
	for i in 6:
		rig.turn("robe_%d" % i, 0.1 * sin(c * 1.7 + i * 1.1) - clampf(local.z * 0.03, -0.2, 0.2), 0, 0.08 * sin(c * 1.3 + i * 2.0))
	var a := head_aim(0.7)
	rig.turn("head", a.x, a.y, 0.06 * sin(c * 0.9))
	rig.turn("scale_l", 0, 0, 0.2 * sin(c * 1.6))
	rig.turn("scale_r", 0, 0, 0.2 * sin(c * 1.6 + 1.0))
	rig.part_param("lamp", "power", 1.0 + (3.5 * minf(t, 1.0) if act == "appeal" else 0.25 * sin(c * 7.0)))
	if state == FALTER:
		slump()
		flying = 0.05
		return
	flying = 0.32
	rig.turn("torso", 0.05 * sin(c * 1.2), 0, 0)
	rig.turn("arm_l", -0.25 + 0.08 * sin(c * 1.4), 0, 0.3)
	rig.turn("arm_r", -0.25 + 0.08 * sin(c * 1.4 + 1.0), 0, -0.3)
	rig.turn("fore_l", -0.6)
	rig.turn("fore_r", -0.6)
	if act == "writ":
		rig.turn("arm_l", -1.5, 0, 0.5)
		rig.turn("arm_r", -1.5, 0, -0.5)
		rig.turn("fore_l", -0.2)
		rig.turn("fore_r", -0.2)
	elif act == "appeal":
		var k := minf(t / 0.8, 1.0)
		flying = 0.32 + 0.6 * k
		rig.turn("arm_l", -2.6 * k, 0, 0.7)
		rig.turn("arm_r", -2.6 * k, 0, -0.7)
		rig.turn("torso", -0.2 * k)
