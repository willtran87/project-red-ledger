class_name Drone
extends Enemy
## Coverage Drone. A reminder to look up.

var spin := 0.0
var _blind := 0.0  ## seconds since it last saw the player
var _perch := Vector3.INF  ## somewhere in the open that it could see the player from

func stats() -> Dictionary:
	return {"kind": "drone", "hp": 58.0, "speed": 5.2, "radius": 0.5, "height": 0.8, "flying": 2.9, "turn_rate": 5.0, "weight": 2.2, "burst_kind": "spark"}

func model_path() -> String:
	return "enemies/coverage_drone"

func built() -> void:
	var s := SpotLight3D.new()
	s.light_color = Color("7fe4ff")
	s.light_energy = 3.5
	s.spot_range = 13.0
	s.spot_angle = 17.0
	s.light_volumetric_fog_energy = 6.0
	s.rotation.y = PI
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		s.light_cull_mask = 0x7FFFF
	var e: Node3D = rig.parts.get("eye", rig)
	e.add_child(s)

func hunt(dt: float) -> void:
	if sees:
		_blind = 0.0
		_perch = Vector3.INF
		rise_to = -INF
		circle(5.0, 13.0)
		if cool <= 0.0:
			begin("beam")
		return
	# The floor it follows can lead it under the walkway you are standing on. Then it has to come out and up.
	_blind += dt
	if _blind > 2.0:
		_blind = -3.0
		_perch = _open_sky()
		rise_to = -INF
	if not _perch.is_finite():
		travel(target.global_position)
		return
	var flat := _perch - global_position
	flat.y = 0.0
	if flat.length() > 0.7:
		move = flat.normalized() * speed
	else:
		move = Vector3.ZERO
		rise_to = _perch.y

## The nearest place it can fly to, across and then straight up, with a clear view of the player.
func _open_sky() -> Vector3:
	var best := Vector3.INF
	var eye: Vector3 = target.centre()
	for r: float in [4.0, 7.0, 10.0]:
		for i in 12:
			var d := Vector3.RIGHT.rotated(Vector3.UP, TAU * i / 12.0) * r
			var up := Vector3(target.global_position.x + d.x, target.global_position.y + 1.8, target.global_position.z + d.z)
			var low := Vector3(up.x, global_position.y, up.z)
			if low.distance_to(global_position) < (INF if not best.is_finite() else Vector3(best.x, low.y, best.z).distance_to(global_position)) \
					and Combat.clear(self, up, eye) and Combat.clear(self, global_position, low) and Combat.clear(self, low, up):
				best = up
	return best


func doing(dt: float) -> void:
	face_to = target.centre()
	circle(5.0, 13.0, 0.35)
	for i in 2:
		if at_time(0.55 / pace + i * 0.18, dt):
			var m := rig.spot("muzzle")
			Sfx.at("drone_fire", m, 0.0)
			Fx.flash(m, Color("7fe4ff"), 3.0, 5.0, 0.1)
			Projectile.launch(self, "lens", m, (lead(m, 24.0, 0.6) - m).normalized() * 24.0, 8.0)
			recoil = 0.5
	if t > 1.0:
		finish(1.5)

func pose(dt: float) -> void:
	spin += dt * 38.0
	rig.set_now("fan_l", 0, spin)
	rig.set_now("fan_r", 0, -spin)
	var local := velocity.rotated(Vector3.UP, -facing)
	rig.turn("body", clampf(local.z * 0.05, -0.4, 0.4) - recoil * 0.3, 0, clampf(-local.x * 0.06, -0.45, 0.45))
	var a := head_aim(1.2)
	rig.turn("eye", a.x, a.y)
	for i in 4:
		rig.turn("ribbon_%d" % i, clampf(-local.z * 0.09, -0.8, 0.8) + 0.12 * sin(Game.clock * 2.6 + i * 1.7), 0, clampf(local.x * 0.09, -0.8, 0.8) + 0.12 * sin(Game.clock * 2.1 + i))
	rig.part_param("eye", "power", 1.0 + (4.0 * minf(t * 2.0, 1.0) if act == "beam" else 0.0))
	if state == FALTER:
		rig.turn("body", 0.5, sin(t * 9.0) * 0.4, 0.6)
		flying = 1.0
	else:
		flying = 2.9

func fell_apart(info: Dictionary) -> void:
	if info.get("kind", "") != "deny":
		Combat.blast(self, centre(), 2.6, 22.0)
