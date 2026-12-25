class_name Mass
extends Enemy
## Liability Mass. This is its space now.

func stats() -> Dictionary:
	return {"kind": "mass", "hp": 380.0, "speed": 2.6, "radius": 0.85, "height": 2.3, "turn_rate": 3.4, "weight": 0.15, "stride": 0.95, "falter_at": 0.2, "nav_big": true, "burst_kind": "inkmist"}

func model_path() -> String:
	return "enemies/liability_mass"

func hunt(_dt: float) -> void:
	var d := dist()
	if sees and d < 4.4 and cool <= 0.5:
		begin("slam", false)
		return
	if sees and cool <= 0.0 and d < 34.0:
		begin("spit")
		return
	travel(target.global_position, 1.0 if d > 6.0 else 0.8)

func doing(dt: float) -> void:
	face_to = target.centre()
	match act:
		"spit":
			for i in 3:
				if at_time(0.6 / pace + i * 0.24, dt):
					var m := rig.spot("mouth")
					var to_ := lead(m, 15.0, 0.5) + Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * 0.8 * i - m
					var flat := Vector3(to_.x, 0, to_.z)
					var time := clampf(flat.length() / 14.0, 0.45, 1.6)
					var v := flat / time + Vector3.UP * (to_.y / time + 5.0 * time)
					Sfx.at("mass_fire", m, 2.0)
					Projectile.launch(self, "orb", m, v, 20.0, {"gravity": 10.0, "splash": 16.0, "radius": 1.5, "on_end": _splat})
			if t > 1.5:
				finish(2.1)
		"slam":
			if at_time(0.62 / pace, dt):
				var at := global_position + forward() * 1.2
				Sfx.at("mass_fire", at, 4.0, 0.7)
				Fx.jolt(at, 0.8, 14.0)
				Fx.burst("dust", at, Vector3.UP, 2.4)
				Fx.decal("scorch", _ground() + forward(), Vector3.UP, 3.0)
				strike(3.0, 24.0, 0.0)
				Hazard.wave(self, _ground(), 8.5, 15.0, 9.5)
			if t > 1.25:
				finish(1.0)

func _splat(at: Vector3, normal: Vector3) -> void:
	if normal.y > 0.6:
		Hazard.pool(self, at, 1.5, 4.5, 16.0)

func pose(_dt: float) -> void:
	if state == FALTER:
		slump()
		rig.turn("belly", 0.9)
		return
	if state == STUN:
		jitter()
		return
	walk_cycle(0.42, 0.3, 0.1)
	rig.turn("torso", 0.1 + 0.04 * sin(Game.clock * 1.4) - recoil * 0.2, 0, sin(phase) * 0.1)
	var a := head_aim(0.6)
	rig.turn("head", a.x, a.y)
	rig.turn("belly", 0.06 + 0.05 * sin(Game.clock * 1.4))
	if act == "spit":
		var k := clampf(t * 2.0, 0.0, 1.0)
		rig.turn("torso", -0.35 * k)
		rig.turn("belly", 0.85 * k)
		rig.turn("arm_l", 0.4, 0, 0.7)
		rig.turn("arm_r", 0.4, 0, -0.7)
	elif act == "slam":
		var up := t < 0.62 / pace
		rig.turn("arm_l", -2.7 if up else -0.6, 0, 0.2)
		rig.turn("arm_r", -2.7 if up else -0.6, 0, -0.2)
		rig.turn("torso", -0.35 if up else 0.75)

func fell_apart(_info: Dictionary) -> void:
	Fx.burst("fire", centre(), Vector3.UP, 1.0)
	Fx.burst("paper_burn", centre(), Vector3.UP, 1.3)
	Hazard.pool(self, _ground(), 2.2, 5.0, 14.0)
