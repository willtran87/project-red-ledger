class_name Warden
extends Enemy
## Desk Warden. The lamp turns red, and then it fires. Be somewhere else.

var aim_at := Vector3.ZERO
var red := 0.0

func stats() -> Dictionary:
	return {"kind": "warden", "hp": 55.0, "speed": 3.4, "radius": 0.42, "height": 1.85, "turn_rate": 6.0, "stride": 1.15, "burst_kind": "spark"}

func model_path() -> String:
	return "enemies/desk_warden"

func hunt(_dt: float) -> void:
	if sees:
		circle(6.0, 15.0, 0.85)
		if cool <= 0.0 and dist() < 40.0:
			begin("shoot")
	else:
		travel(target.global_position)

func doing(dt: float) -> void:
	var wind := 0.62 / pace
	face_to = target.centre()
	if t < wind:
		if t < wind - 0.13:
			aim_at = lead(rig.spot("muzzle"), 42.0, 0.35)
		Fx.tracer(rig.spot("muzzle"), rig.spot("muzzle") + (aim_at - rig.spot("muzzle")).normalized() * 30.0, Color(1, 0.08, 0.08, 0.35), 0.012, 0.03)
	for i in 3:
		if at_time(wind + i * 0.11, dt):
			var m := rig.spot("muzzle")
			if not Combat.clear(self, centre(), m):
				m = centre()
			Sfx.at("warden_fire", m, 1.0)
			Fx.flash(m, Color("ff6a4a"), 3.5, 6.0, 0.08)
			Fx.burst("spark_red", m, forward(), 0.4)
			Projectile.launch(self, "slug", m, Combat.spread((aim_at - m).normalized(), 1.6) * 42.0, 7.0)
			recoil = 0.35
	if t > wind + 0.55:
		finish(1.5)

func pose(dt: float) -> void:
	red = move_toward(red, 1.0 if act == "shoot" else 0.0, dt * 6.0)
	rig.part_param("eye", "power", 1.0 + red * 1.6)
	rig.part_param("eye", "glow", Vector4(1.0, 0.0, 0.0, red * 14.0))
	if state == FALTER:
		slump()
		rig.part_param("eye", "power", 1.0 if fmod(t * 9.0, 1.0) < 0.4 else 0.05)
		return
	if state == STUN:
		jitter()
		return
	walk_cycle(0.5, 0.35, 0.06)
	var a := head_aim()
	rig.turn("head", a.x + (0.35 if state == SLEEP else 0.0), a.y, 0)
	if act == "shoot":
		rig.turn("arm_r", -1.35 + a.x + recoil * 0.3, 0.08, 0)
		rig.turn("fore_r", -0.2)
		rig.turn("arm_l", -1.0, -0.5, 0)
		rig.turn("fore_l", -0.8)
		rig.turn("torso", 0.05, 0.0)
	elif state == HUNT:
		rig.turn("arm_r", -0.7, 0, -0.05)
		rig.turn("fore_r", -0.7)
