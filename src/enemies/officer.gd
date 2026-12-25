class_name Officer
extends Enemy
## Denial Officer. Shutters closed: nothing gets in. He has to open them to fire.

var shut := 1.0
var forced := 0.0  ## knocked open
var aim_at := Vector3.ZERO
var _beam: MeshInstance3D
var _loop: AudioStreamPlayer3D
var _burn := 0.0

func stats() -> Dictionary:
	return {"kind": "officer", "hp": 320.0, "speed": 3.0, "radius": 0.6, "height": 2.2, "turn_rate": 3.2, "weight": 0.3, "stride": 1.0, "falter_at": 0.22, "burst_kind": "spark", "nav_big": true}

func model_path() -> String:
	return "enemies/denial_officer"

func hunt(_dt: float) -> void:
	if sees:
		circle(6.0, 14.0, 0.75)
		if cool <= 0.0 and forced <= 0.0:
			begin("beam")
	else:
		travel(target.global_position)

func filter(amount: float, info: Dictionary) -> float:
	var kind_: String = info.get("kind", "")
	if kind_ == "bind":
		return amount
	if kind_ == "melee":
		forced = 2.6
		shut = 0.0
		Fx.burst("spark", centre() + forward() * 0.7, forward(), 2.0)
		Sfx.at("impact_metal", centre(), 5.0, 0.6)
		return amount
	var dir: Vector3 = info.get("dir", Vector3.ZERO)
	if shut > 0.5 and Vector3(dir.x, 0, dir.z).normalized().dot(forward()) < -0.35:
		if info.has("pos"):
			Fx.burst("spark", info.pos, forward(), 0.8)
			if randf() < 0.5:
				Sfx.at("rivet_ricochet", info.pos, -2.0)
		return amount * (0.35 if kind_ == "blast" else 0.0)
	return amount

func doing(dt: float) -> void:
	var wind := 1.0 / pace
	var m := rig.spot("muzzle")
	if not Combat.clear(self, centre() + Vector3.UP * 0.3, m):
		m = centre() + Vector3.UP * 0.3
	if t < wind:
		# He stops tracking just before he fires: that is your moment to move.
		if t < wind - 0.26:
			face_to = target.centre()
			aim_at = target.centre()
		if t < 0.05:
			Sfx.at("officer_attack", m, 2.0)
		Fx.tracer(m, m + (aim_at - m).normalized() * 40.0, Color(1.0, 0.75, 0.15, 0.5) if t < wind - 0.26 else Color(1.0, 0.35, 0.2, 0.9), 0.02 if t < wind - 0.26 else 0.05, 0.03)
	elif t < wind + 1.15:
		# The beam follows, but not as fast as you can run.
		if at_time(wind, dt) or _loop == null:
			Sfx.at("officer_fire", m, 3.0, 1.0, 1.3)
			_loop = Sfx.loop("beam_loop", self, 0.0, 1.5)
			recoil = 0.4
		var want = target.centre()
		var step := 4.6 * pace * dt * clampf(m.distance_to(want) / 9.0, 0.8, 2.2)
		aim_at = aim_at.move_toward(want, step)
		face_to = aim_at
		var dir := (aim_at - m).normalized()
		var h := Combat.ray(self, m, m + dir * 45.0)
		var end: Vector3 = m + dir * 45.0 if h.is_empty() else h.position
		Fx.tracer(m, end, Color(1.0, 0.8, 0.3), 0.22, 0.05)
		Fx.tracer(m, end, Color(1.0, 0.95, 0.8), 0.07, 0.05)
		_burn -= dt
		if _burn <= 0.0:
			_burn = 0.07
			Fx.flash(end, Color("ffc24a"), 5.0, 6.0, 0.1)
			if not h.is_empty():
				Fx.burst("spark_red", end, h.normal, 0.8)
				Fx.decal("scorch", end, h.normal, 0.5)
				if h.collider is Breakable:
					h.collider.hurt(3.0, {"by": self, "pos": end, "dir": dir, "kind": "burn", "force": 0.6})
			for e: Node3D in Game.level.targets():
				if e == self:
					continue
				var c: Vector3 = e.centre()
				var k := clampf((c - m).dot(dir), 0.0, m.distance_to(end))
				var at := m + dir * k
				if Vector2(at.x - c.x, at.z - c.z).length() < e.girth() + 0.18 and absf(at.y - c.y) < e.tall() * 0.55:
					e.hurt(3.0, {"by": self, "pos": at, "dir": dir, "kind": "beam", "force": 0.6})
	else:
		_quiet()
		if t > wind + 1.7:
			finish(2.2)

func _quiet() -> void:
	if _loop and is_instance_valid(_loop):
		_loop.queue_free()
	_loop = null

func to(s: int) -> void:
	super(s)
	if s != ACT:
		_quiet()

func pose(dt: float) -> void:
	forced = maxf(forced - dt, 0.0)
	var want := 1.0
	if state in [FALTER, STUN, SLEEP] or act == "beam" or forced > 0.0:
		want = 0.0
	if want > shut and shut < 0.1:
		Sfx.at("shutter", centre(), -4.0, 1.4)
	shut = move_toward(shut, want, dt * 5.0)
	rig.turn("shutter_l", 0, 1.9 * (1.0 - shut), 0)
	rig.turn("shutter_r", 0, -1.9 * (1.0 - shut), 0)
	rig.part_param("visor", "power", 1.0 + (3.0 if act == "beam" else 0.0))
	if state == FALTER:
		slump()
		return
	if state == STUN:
		jitter()
		return
	walk_cycle(0.4, 0.0, 0.05)
	var a := head_aim(0.6)
	rig.turn("head", a.x, a.y)
	rig.turn("arm_l", -0.5, 0, 0.1)
	rig.turn("fore_l", -0.9)
	if act == "beam":
		var ax := -atan2(aim_at.y - centre().y - 0.4, Vector2(aim_at.x - global_position.x, aim_at.z - global_position.z).length())
		rig.turn("arm_r", -1.45 + ax + recoil * 0.2, 0.05, 0)
		rig.turn("fore_r", -0.12)
	else:
		rig.turn("arm_r", -0.35, 0, -0.1)
		rig.turn("fore_r", -0.5)

func die(info: Dictionary) -> void:
	_quiet()
	super(info)
