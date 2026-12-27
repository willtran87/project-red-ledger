class_name Player
extends CharacterBody3D
## The adjuster: how you move, what you can take, and how you win it back.

signal hurt_from(dir: Vector3, amount: float)
signal picked(text: String, tone: Color)
signal died

const SPEED := 9.2
const ACCEL := 88.0
const FRICTION := 11.0
const AIR_ACCEL := 34.0
const JUMP := 8.4
const DASH_SPEED := 25.0
const DASH_TIME := 0.17
const DASH_BACK := 1.35  ## seconds to earn a dash back
const EYE := 1.62
const STEP := 0.42

var _shook := 0.0
var health := 100.0
var pending := 0.0  ## lost, but not settled yet
var window := 0.0  ## seconds until it settles
var armour := 0.0
var armour_kind := 0  ## 1 vest, 2 suit
var keys := {}
var dashes := 2.0
var bound := 0.0  ## invulnerable
var rapid := 0.0
var alive := true
var frozen := false  ## a scene has control
var planted := false
var _wet := false
var _grace := -1.0
var _blast_t := -1.0
var blows := {}  ## tests only: what hurt, and how much in all
var last_blow := ""
var swimming := false
var pulled := false  ## the tape has you
var pull_to := Vector3.ZERO

var yaw := 0.0
var pitch := 0.0
var cam: Camera3D
var arms: Arsenal
var room: Builder.Room
var focus: Node3D  ## what E would do something to
var stats := {"dealt": 0.0, "taken": 0.0, "recovered": 0.0, "denied": 0}

var _dash_t := 0.0
var _dash_dir := Vector3.ZERO
var _coyote := 0.0
var _buffer := 0.0
var _was_air := false
var _was_in := false
var _fall := 0.0
var _step_off := 0.0
var _walk := 0.0
var _bob := 0.0
var _roll := 0.0
var _dip := 0.0
var _fov_kick := 0.0
var _punch := Vector2.ZERO
var _punch_v := Vector2.ZERO
var _heart: AudioStreamPlayer
var _settling := false
var _shape: CapsuleShape3D
var _noise := FastNoiseLite.new()
var _look_slow := 1.0
var _last_hurt := 0.0
var _env_t := 0.0


func _ready() -> void:
	collision_layer = Combat.PLAYER
	collision_mask = Combat.WORLD | Combat.ENEMY | Combat.FENCE
	floor_max_angle = deg_to_rad(50)
	floor_snap_length = 0.35
	platform_on_leave = CharacterBody3D.PLATFORM_ON_LEAVE_ADD_VELOCITY
	_shape = CapsuleShape3D.new()
	_shape.radius = 0.38
	_shape.height = 1.78
	var cs := CollisionShape3D.new()
	cs.shape = _shape
	cs.position.y = 0.89
	add_child(cs)
	cam = Camera3D.new()
	cam.top_level = true
	cam.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	cam.near = 0.12 if compat else 0.05
	cam.far = 250.0 if compat else 400.0
	cam.fov = tall_fov(Game.settings.fov)
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	add_child(cam)
	cam.current = true
	# Just enough on whatever you are holding to read its shape in the dark. Touches nothing else.
	for q: Array in [[Vector3(-0.55, 0.5, 0.2), Color("fff1de"), 0.55], [Vector3(0.75, 0.45, -1.1), Color("a9c4ff"), 0.6]]:
		var hand := OmniLight3D.new()
		hand.position = q[0]
		hand.light_color = q[1]
		hand.light_energy = q[2]
		hand.omni_range = 2.6
		hand.omni_attenuation = 0.8
		hand.light_volumetric_fog_energy = 0.0
		hand.light_indirect_energy = 0.0
		hand.light_cull_mask = 1 << 17
		cam.add_child(hand)
	arms = Arsenal.new()
	arms.player = self
	cam.add_child(arms)
	_heart = AudioStreamPlayer.new()
	_heart.stream = Sfx.stream("low_health_loop")
	_heart.bus = "Effects"
	_heart.volume_db = -60
	add_child(_heart)
	_noise.frequency = 0.9
	Game.player = self


func centre() -> Vector3:
	return global_position + Vector3.UP * 0.95


func eye() -> Vector3:
	return global_position + Vector3.UP * EYE


func aim() -> Vector3:
	return -cam.global_basis.z


func girth() -> float:
	return 0.38


func tall() -> float:
	return 1.75


func face(y: float, p := 0.0) -> void:
	yaw = y
	pitch = p


func _unhandled_input(e: InputEvent) -> void:
	if not alive or frozen:
		return
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var k: float = 0.0021 * Game.settings.sensitivity * arms.look_scale()
		yaw -= e.relative.x * k
		pitch = clampf(pitch - e.relative.y * k * (-1.0 if Game.settings.invert_y else 1.0), -1.54, 1.54)
		arms.sway(e.relative)
	elif e.is_action_pressed("jump"):
		_buffer = 0.12
	elif e.is_action_pressed("dash"):
		dash()


## The setting is the familiar one, across a 16:9 screen. The engine wants the vertical.
static func tall_fov(across: float) -> float:
	return rad_to_deg(2.0 * atan(tan(deg_to_rad(across) * 0.5) * 9.0 / 16.0))


func dash() -> void:
	if dashes < 1.0 or _dash_t > 0.0 or not alive or frozen:
		return
	var w := wish()
	_dash_dir = w.normalized() if w.length() > 0.1 else -Basis(Vector3.UP, yaw).z
	dashes -= 1.0
	_dash_t = DASH_TIME
	pulled = false
	_fov_kick = 9.0
	Sfx.play("dash", -3.0)
	if Game.level.has_method("mark"):
		Game.level.mark("dashed")


func wish() -> Vector3:
	var v := Input.get_vector("left", "right", "forward", "back")
	if frozen or not alive:
		v = Vector2.ZERO
	return Basis(Vector3.UP, yaw) * Vector3(v.x, 0, v.y)


func _physics_process(dt: float) -> void:
	_timers(dt)
	if not alive:
		velocity.y -= 22.0 * dt
		velocity.x = move_toward(velocity.x, 0, dt * 20)
		velocity.z = move_toward(velocity.z, 0, dt * 20)
		move_and_slide()
		return
	_pad_look(dt)
	var w := wish()
	var grounded := is_on_floor()
	_coyote = 0.11 if grounded else _coyote - dt
	_buffer -= dt
	var deep: float = Game.level.water_at(global_position + Vector3.UP * 0.1) - global_position.y
	if deep > 0.5 and not _wet and velocity.y < -4.0:
		Sfx.play("water_splash", -3.0)
		Fx.burst("dust", global_position + Vector3.UP * deep, Vector3.UP, 1.4)
	_wet = deep > 0.3
	swimming = deep > 1.0
	if swimming:
		_coyote = 0.1
	var top := SPEED * (0.42 if planted else 1.0) * (1.0 - clampf(deep, 0.0, 1.1) * 0.4) * (1.15 if rapid > 0.0 else 1.0)
	var flat := Vector3(velocity.x, 0, velocity.z)
	if pulled:
		var to := pull_to - centre()
		velocity = velocity.lerp(to.normalized() * 27.0, minf(1.0, dt * 12.0))
		if to.length() < 1.7:
			pulled = false
			velocity = velocity.limit_length(9.0) + Vector3.UP * 3.0
	elif _dash_t > 0.0:
		_dash_t -= dt
		var k := DASH_SPEED if _dash_t > 0.0 else top
		velocity = Vector3(_dash_dir.x * k, maxf(velocity.y, 0.0) if not grounded else 0.0, _dash_dir.z * k)
	elif grounded:
		flat = flat.move_toward(Vector3.ZERO, maxf(flat.length(), 3.0) * FRICTION * dt)
		var gain := clampf(top * w.length() - flat.dot(w.normalized()), 0.0, ACCEL * dt) if w.length() > 0.05 else 0.0
		flat += w.normalized() * gain
		velocity.x = flat.x
		velocity.z = flat.z
	else:
		if w.length() > 0.05:
			var n := w.normalized()
			var gain := clampf(top - flat.dot(n), 0.0, AIR_ACCEL * dt)
			flat += n * gain
			if flat.length() > top:
				flat = flat.move_toward(flat.limit_length(top), dt * 14.0)
		velocity.x = flat.x
		velocity.z = flat.z
	if swimming and not pulled and velocity.y < 6.0:
		velocity.y = move_toward(velocity.y, clampf((deep - 1.15) * 5.0, -3.0, 4.0), 60.0 * dt)
	elif not pulled:
		velocity.y -= 22.0 * dt * (1.0 if _dash_t <= 0.0 else 0.0)
	if _buffer > 0.0 and _coyote > 0.0:
		velocity.y = JUMP * (1.22 if swimming else 1.0)
		_buffer = 0.0
		_coyote = 0.0
		Sfx.play("jump", -2.0)
	var before := velocity.y
	_climb(dt)
	move_and_slide()
	if swimming and not _was_in:
		Sfx.play("step_water", 2.0, 0.8)
		Fx.burst("dust", global_position + Vector3.UP * 1.2, Vector3.UP, 1.2)
	_was_in = swimming
	if is_on_floor():
		if _was_air:
			_land(-before)
		_was_air = false
		_steps(dt)
	else:
		_was_air = true
	_push()
	if global_position.y < Game.level.floor_limit:
		Game.level.fell(self)
	_look_for_use()
	arms.tick(dt)


## Walk up anything lower than a kerb without noticing it.
func _climb(dt: float) -> void:
	var flat := Vector3(velocity.x, 0, velocity.z) * dt
	if flat.length() < 0.002 or velocity.y > 2.0 or not (is_on_floor() or _coyote > 0.0):
		return
	var probe := flat + flat.normalized() * 0.06
	var xf := global_transform
	if not test_move(xf, probe):
		return
	var up := KinematicCollision3D.new()
	if test_move(xf, Vector3.UP * STEP, up):
		return
	var high := xf.translated(Vector3.UP * STEP)
	if test_move(high, probe):
		return
	var down := KinematicCollision3D.new()
	var over := high.translated(probe)
	if test_move(over, Vector3.DOWN * STEP, down) and down.get_normal().y > 0.7:
		var rise := STEP - down.get_travel().length()
		if rise > 0.02:
			global_position.y += rise + 0.01
			_step_off = minf(_step_off + rise, 0.5)


func _land(speed: float) -> void:
	if speed > 4.0:
		_dip = clampf(speed * 0.012, 0.0, 0.2)
		Sfx.play("land", clampf(-10.0 + speed * 0.6, -12.0, 0.0))
		if speed > 6.0:
			Sfx.play("step_" + _under(), -2.0)


func _under() -> String:
	if Game.level.water_at(global_position) > global_position.y + 0.05:
		return "water"
	var h := Combat.ray(self, global_position + Vector3.UP * 0.3, global_position - Vector3.UP * 0.6)
	if h.is_empty():
		return "stone"
	var k: String = h.collider.get_meta("kind", "stone")
	return k if k in ["stone", "metal", "soft", "paper", "wood"] else "stone"


func _steps(dt: float) -> void:
	var v := Vector2(velocity.x, velocity.z).length()
	if v < 1.0:
		return
	_walk += v * dt
	if _walk > 3.1:
		_walk = 0.0
		var s := _under()
		Sfx.play("step_" + s, 0.0, 1.0, 0.08)
		if s == "water":
			Fx.burst("dust", global_position + Vector3.UP * 0.1, Vector3.UP, 0.4)


func _push() -> void:
	for i in get_slide_collision_count():
		var b := get_slide_collision(i).get_collider()
		if b is RigidBody3D:
			b.apply_central_impulse(-get_slide_collision(i).get_normal() * 0.6)


func _pad_look(dt: float) -> void:
	if not Game.using_pad or frozen:
		return
	var v := Vector2(Input.get_joy_axis(0, JOY_AXIS_RIGHT_X), Input.get_joy_axis(0, JOY_AXIS_RIGHT_Y))
	var m := v.length()
	if m < 0.12:
		return
	v = v.normalized() * pow((m - 0.12) / 0.88, 1.8)
	_look_slow = 1.0
	if Game.settings.aim_assist:
		var e: Node3D = Game.level.nearest_to_aim(eye(), aim(), 7.0, 40.0)
		if e:
			_look_slow = 0.5
	var k: float = dt * Game.settings.pad_sensitivity * _look_slow * arms.look_scale()
	yaw -= v.x * 4.4 * k
	pitch = clampf(pitch - v.y * 3.0 * k * (-1.0 if Game.settings.invert_y else 1.0), -1.54, 1.54)


# ------------------------------------------------------------------ claims

func _timers(dt: float) -> void:
	dashes = minf(dashes + dt / DASH_BACK, 2.0)
	bound = maxf(bound - dt, 0.0)
	rapid = maxf(rapid - dt, 0.0)
	_last_hurt += dt
	if pending > 0.0 and alive:
		if window > 0.0:
			window -= dt
			_settling = false
		else:
			if not _settling:
				_settling = true
				Sfx.play("settle", -4.0)
			pending = maxf(pending - dt * 60.0, 0.0)
	var low := alive and health < 30.0
	_heart.volume_db = move_toward(_heart.volume_db, -5.0 if low else -60.0, dt * 60.0)
	if low and not _heart.playing and _heart.stream:
		_heart.play()
	elif _heart.volume_db < -55.0 and _heart.playing:
		_heart.stop()


func hurt(amount: float, info: Dictionary) -> void:
	if not alive or frozen or Game.level.over:
		return
	var rules := Game.rules()
	amount *= rules.hurt if not info.get("self", false) else 0.8
	if _dash_t > 0.0:
		amount *= 0.35
	# A salvo is one mistake, not three.
	if info.get("kind", "") == "blast":
		if Game.clock - _blast_t < 0.35:
			amount *= 0.35
		else:
			_blast_t = Game.clock
	if bound > 0.0:
		Sfx.play("impact_metal", -4.0)
		return
	var soaked := 0.0
	if armour > 0.0:
		soaked = minf(amount * (0.5 if armour_kind == 2 else 0.34), armour)
		armour -= soaked
	amount -= soaked
	# A last chance: nothing takes you from comfortable to dead in one go.
	# Nor does whatever lands in the same breath.
	if Game.clock < _grace:
		amount *= 0.15
	elif health > 24.0 and amount >= health:
		amount = health - 1.0
		_grace = Game.clock + 0.55
	health -= amount
	pending = minf(pending + amount, 100.0 - maxf(health, 0.0))
	window = rules.window
	stats.taken += amount
	if Game.bot:
		var who: Variant = info.get("by")
		var tag := "%s %s" % [who.kind if is_instance_valid(who) and who is Enemy else "?", info.get("kind", "?")]
		blows[tag] = blows.get(tag, 0.0) + amount
		last_blow = "%.0f from %s, health now %.0f" % [amount, tag, health]
	_last_hurt = 0.0
	var from: Vector3 = info.get("dir", Vector3.FORWARD)
	hurt_from.emit(from, amount)
	Sfx.play("hurt", clampf(-9.0 + amount * 0.3, -9.0, 0.0))
	Fx.shake = minf(Fx.shake + clampf(amount * 0.014, 0.08, 0.45), 1.2)
	var side := from.dot(cam.global_basis.x)
	_punch_v += Vector2(-0.6, side * 0.9) * clampf(amount * 0.05, 0.3, 1.3)
	if info.get("force", 0.0) > 6.0:
		velocity += Vector3(from.x, 0.25, from.z) * info.force * 0.8
	if health <= 0.0:
		_die(info)


## Called with every point of damage you do.
func dealt(amount: float, close: bool) -> void:
	stats.dealt += amount
	if pending <= 0.0 or not alive:
		return
	var back := minf(amount * (0.42 if close else 0.24), pending)
	pending -= back
	health = minf(health + back, 100.0)
	window = maxf(window, 1.1)
	stats.recovered += back
	if back > 0.8:
		Sfx.play("recover", clampf(-12.0 + back * 0.6, -12.0, -3.0), 1.0 + clampf(1.0 - pending / 60.0, 0.0, 0.5))


func heal(amount: float, over := false) -> bool:
	var cap := 200.0 if over else 100.0
	if health >= cap:
		return false
	health = minf(health + amount, cap)
	pending = clampf(pending - amount * 0.5, 0.0, maxf(100.0 - health, 0.0))
	return true


func _die(info: Dictionary) -> void:
	health = 0.0
	pending = 0.0
	alive = false
	arms.drop()
	Sfx.play("death")
	Sfx.muffle(true)
	died.emit()
	Game.level.player_died(info)


# ------------------------------------------------------------------ hands

func _look_for_use() -> void:
	focus = null
	if frozen:
		return
	var best := 0.72
	for u: Node3D in Game.level.usables:
		if not is_instance_valid(u) or not u.can_use():
			continue
		var to: Vector3 = u.use_point() - eye()
		var d := to.length()
		if d > u.get_meta("reach", 2.7):
			continue
		var k := to.normalized().dot(aim())
		if k > best and _can_see(u.use_point()):
			best = k
			focus = u
	if focus and Input.is_action_just_pressed("use"):
		focus.use(self)


## Its middle, its near edge, or just above it. When you lean over a shelf, something often hides the exact middle.
func _can_see(at: Vector3) -> bool:
	var near := ((eye() - at) * Vector3(1, 0, 1)).limit_length(0.22)
	for q: Vector3 in [at, at + near, at + Vector3.UP * 0.15]:
		if Combat.clear(self, eye(), eye() + (q - eye()) * 0.9):
			return true
	return false


func give(what: String, n: int, by: Node3D = null) -> bool:
	return arms.give(what, n)


# ------------------------------------------------------------------ eyes

func _process(dt: float) -> void:
	dt = minf(dt, 0.033)  # a long frame must not wind the springs up
	if _punch_v.length() > 0.001 or _punch.length() > 0.0005:
		_punch_v += (-_punch * 170.0 - _punch_v * 17.0) * dt
		_punch += _punch_v * dt
	_punch_v += Fx.kick * 1.0
	Fx.kick = Vector2.ZERO
	_step_off = lerpf(_step_off, 0.0, minf(1.0, dt * 14.0))
	_dip = lerpf(_dip, 0.0, minf(1.0, dt * 9.0))
	_fov_kick = lerpf(_fov_kick, 0.0, minf(1.0, dt * 6.0))
	var v := Vector2(velocity.x, velocity.z)
	var walk := clampf(v.length() / SPEED, 0.0, 1.0) if is_on_floor() and alive else 0.0
	_bob += dt * (5.0 + 5.4 * walk)
	var side := velocity.dot(Basis(Vector3.UP, yaw).x)
	_roll = lerpf(_roll, -side * 0.0016, minf(1.0, dt * 8.0))
	var bob: float = walk * Game.settings.bob
	var p := get_global_transform_interpolated().origin
	var h := EYE - _step_off - _dip
	if not alive:
		_env_t = minf(_env_t + dt * 1.6, 1.0)
		h = lerpf(EYE, 0.28, ease(_env_t, 0.4))
	p += Vector3.UP * (h + sin(_bob * 2.0) * 0.022 * bob)
	var s: float = Fx.shake * Fx.shake * Game.settings.shake
	if Fx.shake > _shook + 0.08:
		Game.rumble(Fx.shake * 0.5, Fx.shake * 0.9, 0.12 + Fx.shake * 0.15)
	_shook = Fx.shake
	var t := Game.clock * 34.0
	var rot := Vector3(pitch + _punch.x + _noise.get_noise_1d(t) * 0.07 * s, yaw + _punch.y + _noise.get_noise_1d(t + 500.0) * 0.07 * s,
		_roll + _noise.get_noise_1d(t + 900.0) * 0.09 * s + (0.0 if alive else 0.55 * _env_t))
	var b := Basis.from_euler(rot)
	p += b.x * cos(_bob) * 0.012 * bob
	cam.global_transform = Transform3D(b, p)
	cam.fov = tall_fov(Game.settings.fov) + _fov_kick - arms.zoom() * 12.0
	arms.show_frame(dt, walk, _bob, velocity)


# ------------------------------------------------------------------ saving

func pack() -> Dictionary:
	return {"pos": [global_position.x, global_position.y, global_position.z], "yaw": yaw, "health": maxf(health, 40.0), "armour": armour, "armour_kind": armour_kind,
		"keys": keys.duplicate(), "arms": arms.pack(), "stats": stats.duplicate()}


func unpack(d: Dictionary, place := true) -> void:
	if d.is_empty():
		return
	if place and d.has("pos"):
		global_position = Vector3(d.pos[0], d.pos[1], d.pos[2])
		yaw = d.yaw
		reset_physics_interpolation()
	health = d.get("health", 100.0)
	armour = d.get("armour", 0.0)
	armour_kind = int(d.get("armour_kind", 0))
	keys = d.get("keys", {}).duplicate()
	stats.merge(d.get("stats", {}), true)
	arms.unpack(d.get("arms", {}))
