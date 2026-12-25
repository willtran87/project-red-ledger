class_name Director
extends Enemy
## The Regional Director. Signed for all of it. Three moves, then three faster ones.

signal phase_two
var raging := false
var _order := 0
var _dir := Vector3.ZERO
var _said := {}

func stats() -> Dictionary:
	return {"kind": "director", "hp": 4600.0, "speed": 3.2, "radius": 1.25, "height": 3.8, "turn_rate": 2.6, "weight": 0.0, "stride": 0.62, "falter_at": 0.0, "tough": true, "nav_big": true, "burst_kind": "spark"}

func model_path() -> String:
	return "enemies/regional_director"

func hunt(_dt: float) -> void:
	var d := dist()
	if cool <= 0.0:
		if d < 6.0 and randf() < 0.5:
			begin("gavel", false)
			return
		_order += 1
		match _order % 3:
			0:
				begin("charge" if sees and d > 7.0 else "gavel", false)
			1:
				begin("volley", false)
			2:
				begin("mortar" if sees else "volley", false)
		return
	travel(target.global_position, 0.9)

## From behind, the core is out in the open.
func filter(amount: float, info: Dictionary) -> float:
	var dir: Vector3 = info.get("dir", Vector3.ZERO)
	if info.get("by") is Enemy:
		return amount * 0.2
	if Vector3(dir.x, 0, dir.z).normalized().dot(forward()) > 0.45 and info.get("kind") != "burn":
		Fx.burst("spark_red", rig.spot("core"), -forward(), 0.8)
		return amount * 1.6
	return amount

func hit(_amount: float, _info: Dictionary) -> void:
	if not raging and hp < top_hp * 0.5:
		raging = true
		pace *= 1.22
		speed *= 1.25
		Fx.explosion(centre() + forward(), 3.0)
		rig.scatter(forward() * 7.0, 3.0, 5.0, centre(), 12.0, ["cage"])
		phase_two.emit()
		Sfx.at("director_alert", centre(), 5.0, 0.9, 2.0)
		cool = 1.2
		if state == ACT:
			finish(1.2)

func doing(dt: float) -> void:
	face_to = target.centre()
	match act:
		"volley":
			# Canisters go up, circles appear, canisters come down.
			var n := 9 if raging else 6
			for i in n:
				if at_time(0.6 / pace + i * 0.11, dt):
					var pod := rig.spot("muzzle_pod_l" if i % 2 == 0 else "muzzle_pod_r")
					Sfx.at("launcher_fire", pod, 2.0, 0.8, 1.6)
					Fx.burst("smoke", pod, Vector3.UP, 0.4)
					Fx.flash(pod, Color("ff8a4a"), 5.0, 8.0, 0.12)
					Fx.tracer(pod, pod + Vector3.UP * 9.0, Color("ff6a4a"), 0.12, 0.25)
					var off := Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * (0.6 + i * 0.75)
					var at = target.global_position + (target.velocity * 0.55 if target is Player else Vector3.ZERO) * Vector3(1, 0, 1) + off
					_drop(at, 1.15 + i * 0.05)
			if t > 2.2:
				finish(1.0)
		"mortar":
			for i in 3:
				if at_time(0.75 / pace + i * 0.3 / pace, dt):
					var m := rig.spot("muzzle_r")
					Sfx.at("director_fire", m, 3.0, 1.0, 1.6)
					Fx.flash(m, Color("ff8a4a"), 9.0, 12.0, 0.12)
					var d := (lead(m, 24.0, 0.7) + Vector3.DOWN * 0.7 - m).normalized()
					Projectile.launch(self, "canister", m, d * 24.0, 22.0, {"splash": 26.0, "radius": 3.0, "size": 0.25, "kind": "blast"})
					if raging:
						Projectile.launch(self, "canister", m, d.rotated(Vector3.UP, 0.22) * 24.0, 14.0, {"splash": 17.0, "radius": 3.0, "size": 0.25, "kind": "blast"})
						Projectile.launch(self, "canister", m, d.rotated(Vector3.UP, -0.22) * 24.0, 14.0, {"splash": 17.0, "radius": 3.0, "size": 0.25, "kind": "blast"})
					recoil = 0.6
			if t > 2.0 / pace:
				finish(1.1)
		"gavel":
			if t < 0.6 / pace:
				drift(target.global_position - global_position, 1.2)
			for i in (2 if raging else 1):
				if at_time(0.95 / pace + i * 0.7, dt):
					var at := global_position + forward() * 2.6
					Sfx.at("stamp_execute", at, 5.0, 0.7, 2.0)
					Fx.jolt(at, 1.2, 24.0)
					Fx.burst("dust", at, Vector3.UP, 4.0)
					Fx.decal("scorch", at, Vector3.UP, 5.0)
					strike(4.2, 30.0, 0.1)
					Hazard.wave(self, _ground(), 22.0, 20.0, 13.0)
			if t > (2.2 if raging else 1.6):
				finish(1.0)
		"charge":
			if t < 0.85 / pace:
				_dir = (lead(centre(), 16.0, 0.4) - centre())
				_dir.y = 0.0
				_dir = _dir.normalized()
				if randf() < 0.4:
					Fx.burst("smoke", rig.spot("core"), -forward(), 0.4)
			elif t < 2.6:
				face_to = global_position + _dir * 5.0
				velocity.x = _dir.x * 15.5
				velocity.z = _dir.z * 15.5
				move = _dir * 15.5
				if centre().distance_to(target.centre()) < 2.6:
					strike(3.0, 32.0, -1.0)
					t = 2.6
				if is_on_wall() and t > 1.0:
					t = 2.6
					Fx.jolt(centre(), 1.0, 25.0)
					Fx.explosion(centre() + _dir * 1.2, 2.5)
					stun(12.0)  # a fifth of this: tough
			elif t > 3.1:
				finish(1.0)

func _drop(at: Vector3, secs: float) -> void:
	var h := Combat.ray(self, at + Vector3.UP * 3.0, at + Vector3.DOWN * 12.0)
	if h.is_empty():
		return
	var p: Vector3 = h.position
	Hazard.mark(self, p, 2.3, secs)
	var tw := Game.level.create_tween()
	tw.tween_interval(secs - 0.16)
	tw.tween_callback(func() -> void: Fx.tracer(p + Vector3.UP * 12.0, p, Color("ff6a4a"), 0.2, 0.2))
	tw.tween_interval(0.16)
	tw.tween_callback(func() -> void: Combat.blast(self if is_instance_valid(self) else null, p + Vector3.UP * 0.2, 2.9, 26.0))

func pose(_dt: float) -> void:
	var heat := 1.0 - hp / maxf(top_hp, 1.0)
	rig.part_param("core", "power", 1.0 + heat * 2.0 + 0.5 * sin(Game.clock * (4.0 + heat * 8.0)))
	if state == STUN:
		jitter()
		rig.turn("torso", 0.5 + 0.05 * sin(t * 30.0))
		return
	walk_cycle(0.42, 0.25, 0.06)
	rig.turn("pilot", 0.08 * sin(Game.clock * 6.0), 0.12 * sin(Game.clock * 4.0))
	var a := head_aim(0.4)
	rig.turn("head", a.x, a.y)
	rig.turn("pod_l", 0)
	rig.turn("pod_r", 0)
	match act:
		"volley":
			var k := minf(t * 2.5, 1.0)
			rig.turn("pod_l", -1.1 * k)
			rig.turn("pod_r", -1.1 * k)
			rig.turn("torso", 0.18)
		"mortar":
			rig.turn("arm_r", -1.4 + a.x + recoil * 0.4)
			rig.turn("fore_r", -0.15)
			rig.turn("torso", -0.05 - recoil * 0.12)
		"gavel":
			var beat := fmod(maxf(t - 0.95 / pace, -1.0) + 0.7, 0.7) if raging and t > 0.95 / pace else -1.0
			var up := t < 0.95 / pace or (raging and beat > 0.3 and t < 0.95 / pace + 0.7)
			rig.turn("arm_l", -2.9 if up else -0.75, 0, 0.1)
			rig.turn("fore_l", -0.6 if up else -0.05)
			rig.turn("torso", -0.25 if up else 0.55)
		"charge":
			rig.turn("torso", 0.5)
			rig.turn("arm_l", -1.2, 0, 0.3)
			rig.turn("arm_r", -1.2, 0, -0.3)

func fell_apart(_info: Dictionary) -> void:
	for i in 5:
		Fx.explosion(centre() + Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * 1.6, 3.5)
