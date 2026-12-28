class_name Enemy
extends CharacterBody3D
## What every enemy shares: noticing you, getting to you, being hurt, buckling, and ending.

enum { SLEEP, HUNT, ACT, FALTER, STUN, ARRIVE, DEAD }

signal gone(who: Enemy)

var kind := "mail"
var id := ""
var spawn_order := 0
var group := ""
var need := ""  ## deaf until this has happened
var state := SLEEP
var hp := 30.0
var top_hp := 30.0
var speed := 4.0
var turn_rate := 7.0
var radius := 0.4
var height := 1.7
var flying := 0.0  ## height above the ground it likes
var _under := 0.0  ## seconds with its head under water
var rise_to := -INF  ## and a height it has to get up to for now
var weight := 1.0  ## how much a hit moves it
var falter_at := 0.4
var tough := false  ## bosses do not buckle or stun
var burst_kind := "paper"
var nav_big := false

var rig: Rig
var target: Node3D
var grudge := 0.0
var t := 0.0  ## seconds in this state
var act := ""
var cool := 0.0
var goal := Vector3.ZERO
var move := Vector3.ZERO  ## where it wants to go, and how fast
var face_to := Vector3.ZERO  ## what it wants to look at
var facing := 0.0
var sees := false
var last_seen := Vector3.ZERO
var _room := ""
var _posed := false
var _missed := false
var _idle_pose_dt := 0.0
var phase := randf() * TAU  ## walk cycle
var pace := 1.0
var stride := 1.0
var flash := 0.0
var shove := Vector3.ZERO
var recoil := 0.0
var strafe := 1.0 if randf() < 0.5 else -1.0

var _think := randf() * 0.2
var _path := PackedVector3Array()
var _path_i := 0
var _repath := 0.0
var _falters := 0.0
var _token := false
var _idle: AudioStreamPlayer3D
var _pinned := false
var _stuck := 0.0
var _glow := -1.0
var _hidden := false
var _spawn_t := 0.0
var _archive_floor_snap := false


func stats() -> Dictionary:
	return {}


func model_path() -> String:
	return "enemies/returned_mail"


func _init() -> void:
	for k: String in stats():
		set(k, stats()[k])


func prepare_rig() -> void:
	rig = Rig.new(Mats.model(model_path(), "local"))
	add_child(rig)


func _ready() -> void:
	top_hp = hp
	pace = Game.rules().pace
	collision_layer = Combat.ENEMY
	collision_mask = Combat.WORLD | Combat.PLAYER | Combat.FENCE
	floor_max_angle = deg_to_rad(52)
	floor_snap_length = 0.4
	_archive_floor_snap = flying <= 0.0 and Game.chapter == 2 and Game.is_web()
	motion_mode = CharacterBody3D.MOTION_MODE_FLOATING if flying > 0.0 else CharacterBody3D.MOTION_MODE_GROUNDED
	var cs := CollisionShape3D.new()
	var sh := CapsuleShape3D.new()
	sh.radius = radius
	sh.height = maxf(height, radius * 2.05)
	cs.shape = sh
	cs.position.y = 0.0 if flying > 0.0 and kind == "drone" else height * 0.5
	add_child(cs)
	if rig == null:
		prepare_rig()
	rig.rotation.y = facing
	if Sfx.has(kind + "_idle_loop"):
		_idle = Sfx.loop(kind + "_idle_loop", self, -14.0, 0.8, randf_range(0.93, 1.07))
	target = Game.player
	_ground_shade()
	built()


func built() -> void:
	pass


static var _shade_tex: GradientTexture2D

## A soft dark patch underneath, so it stands on the floor whatever the lights are doing.
func _ground_shade() -> void:
	if _shade_tex == null:
		_shade_tex = GradientTexture2D.new()
		_shade_tex.width = 128
		_shade_tex.height = 128
		_shade_tex.fill = GradientTexture2D.FILL_RADIAL
		_shade_tex.fill_from = Vector2(0.5, 0.5)
		_shade_tex.fill_to = Vector2(1.0, 0.5)
		var g := Gradient.new()
		g.set_color(0, Color(0, 0, 0, 1))
		g.set_color(1, Color(0, 0, 0, 0))
		g.add_point(0.45, Color(0, 0, 0, 0.6))
		_shade_tex.gradient = g
	var d := Decal.new()
	d.texture_albedo = _shade_tex
	d.size = Vector3(radius * 4.2, 1.0 + flying, radius * 4.2)
	d.position.y = 0.4 - flying * 0.5
	d.upper_fade = 0.01
	d.lower_fade = 0.01
	d.modulate = Color(1, 1, 1, 0.5 if flying > 0.0 else 0.8)
	d.cull_mask = 0xFFFF
	d.distance_fade_enabled = true
	d.distance_fade_begin = 26.0
	d.distance_fade_length = 6.0
	add_child(d)


func centre() -> Vector3:
	return global_position + Vector3.UP * (0.0 if kind == "drone" else height * 0.55)


func girth() -> float:
	return radius


func tall() -> float:
	return height


func dead() -> bool:
	return state == DEAD


func open() -> bool:
	return state == FALTER


func awake() -> bool:
	return state != SLEEP and state != DEAD


func forward() -> Vector3:
	return Vector3(sin(facing), 0, cos(facing))


# ------------------------------------------------------------------ the loop

func _physics_process(dt: float) -> void:
	if state == DEAD:
		return
	t += dt
	cool -= dt
	_falters -= dt
	flash = maxf(flash - dt * 7.0, 0.0)
	recoil = maxf(recoil - dt * 5.0, 0.0)
	grudge -= dt
	_think -= dt
	if state == SLEEP and _posed and _unseen():
		if is_on_floor():
			if flash > 0.0 or recoil > 0.0:
				_dress(dt)
			return
	elif _think <= 0.0:
		_think = 0.13 + randf() * 0.05
		_look()
	if state != SLEEP and (not is_instance_valid(target) or target != Game.player and (grudge <= 0.0 or (target is Enemy and target.dead()))):
		target = Game.player
	move = Vector3.ZERO
	match state:
		SLEEP:
			if sees and _in_view():
				wake()
		HUNT:
			face_to = target.centre()
			hunt(dt)
		ACT:
			doing(dt)
		FALTER:
			if t > 3.4 and not _pinned:
				hp = maxf(hp, top_hp * 0.3)
				_falters = 5.0
				set_glow(Color.BLACK, 0.0)
				to(HUNT)
		STUN:
			if t > _spawn_t:
				set_glow(Color.BLACK, 0.0)
				to(HUNT)
		ARRIVE:
			rig.param("dissolve", clampf(1.0 - t / 0.75, 0.0, 1.0))
			if t > 0.8:
				rig.param("dissolve", 0.0)
				to(HUNT)
				cool = maxf(cool, 0.35)
	_go(dt)
	_dress(dt)


func to(s: int) -> void:
	if state == DEAD:
		return
	if state == ACT and s != ACT:
		release()
	state = s
	t = 0.0
	if s != ACT:
		act = ""


## Begin an attack. Only so many of them may at once.
func begin(what: String, need_turn := true) -> bool:
	if need_turn and not _token:
		if not Game.level.ask_turn(self):
			cool = maxf(cool, 0.25)
			return false
		_token = true
	act = what
	state = ACT
	t = 0.0
	Sfx.at(kind + "_attack", centre(), 1.0, 1.0, 1.2)
	return true


func release() -> void:
	if _token:
		_token = false
		Game.level.end_turn(self)


func finish(wait: float) -> void:
	cool = wait / pace * randf_range(0.8, 1.25)
	to(HUNT)


## Crossed a moment in the current action.
func at_time(s: float, dt: float) -> bool:
	return t >= s and t - dt < s


func hunt(_dt: float) -> void:
	pass


func doing(_dt: float) -> void:
	pass


func pose(_dt: float) -> void:
	pass


# ------------------------------------------------------------------ noticing

func _in_view() -> bool:
	var d := Game.player.global_position.distance_to(global_position)
	return d < 5.0 or (d < 42.0 and (Game.player.global_position - global_position).normalized().dot(forward()) > -0.1)


func _look() -> void:
	if not is_instance_valid(target):
		sees = false
		return
	var from := centre() + Vector3.UP * height * 0.25
	sees = from.distance_to(target.centre()) < 60.0 and Combat.clear(self, from, target.centre() + Vector3.UP * 0.5)
	if sees:
		last_seen = target.global_position


func wake(loud := true) -> void:
	if state != SLEEP or (need != "" and not Game.level.done(need)):
		return
	visible = true
	to(HUNT)
	cool = randf_range(0.35, 1.1)
	if loud:
		Sfx.at(kind + "_alert", centre(), 0.0, 1.0, 1.3)
	Game.level.woke(self)


func arrive() -> void:
	visible = true
	state = ARRIVE
	t = 0.0
	rig.param("dissolve", 1.0)
	Sfx.at("spawn", global_position, 0.0, 1.0, 1.3)
	Fx.decal("ring", _ground(), Vector3.UP, radius * 5.0, INF, 4.0)
	Fx.flash(centre(), Color("ff2a30"), 7.0, 7.0, 0.8)
	Fx.burst("paper_big", centre(), Vector3.UP, 0.5)
	Fx.burst("spark_red", _ground(), Vector3.UP, 1.4)


func _ground() -> Vector3:
	var h := Combat.ray(self, global_position + Vector3.UP * 0.4, global_position + Vector3.DOWN * 8.0)
	return global_position if h.is_empty() else h.position + Vector3.UP * 0.03


# ------------------------------------------------------------------ getting there

func dist() -> float:
	return global_position.distance_to(target.global_position)


## Head for a point by the way that exists.
func travel(to_: Vector3, k := 1.0) -> void:
	_repath -= get_physics_process_delta_time()
	if _repath <= 0.0 or _path.is_empty():
		_repath = randf_range(0.3, 0.55)
		_path = Game.level.route(global_position, to_, nav_big)
		_path_i = 1
	var here := global_position
	while _path_i < _path.size():
		var p := _path[_path_i]
		if Vector2(p.x - here.x, p.z - here.z).length() < 0.45 + radius * 0.3:
			_path_i += 1
		else:
			break
	var next := _path[_path_i] if _path_i < _path.size() else to_
	if Game.level.water_at(next) > next.y + 0.9:
		return  # none of them can swim
	var d := next - here
	d.y = 0.0
	if d.length() > 0.05:
		if _stuck > 0.45:
			d = d.rotated(Vector3.UP, strafe * 1.3)  # wedged on a corner: go round it
			if _stuck > 1.1:
				_stuck = 0.0
				strafe = -strafe
		move = d.normalized() * speed * pace * k


## Straight at it, or sideways to it. For when there is nothing in the way.
func drift(dir: Vector3, k := 1.0) -> void:
	dir.y = 0.0
	if dir.length() > 0.01:
		move += dir.normalized() * speed * pace * k


## Keep a distance and keep moving sideways, turning round at walls.
func circle(near: float, far: float, k := 1.0) -> void:
	var to_ := target.global_position - global_position
	to_.y = 0.0
	var d := to_.length()
	var f := to_.normalized()
	var side := f.cross(Vector3.UP) * strafe
	var want := side * 0.8
	if d < near:
		want -= f
	elif d > far:
		want += f
	drift(want, k)
	if randf() < 0.004 or _stuck > 0.35:
		strafe = -strafe
		_stuck = 0.0


func _go(dt: float) -> void:
	var v := move
	var here := global_position
	for o: Enemy in Game.level.nearby_enemies(here):
		if o != self and o.state != DEAD:
			var d := here - o.global_position
			var gap := radius + o.radius + 0.15
			# Everybody asks this about everybody, so most have to be ruled out in one look.
			if absf(d.x) < gap and absf(d.z) < gap and absf(d.y) < 2.0:
				d.y = 0.0
				var l := d.length()
				if l < gap and l > 0.001:
					v += d / l * (gap - l) * 7.0
	shove = shove.lerp(Vector3.ZERO, minf(1.0, dt * 7.0))
	if act != "leap":
		var gain := 26.0 if flying <= 0.0 else 9.0
		var step := gain * dt * maxf(1.0, shove.length())
		velocity.x = move_toward(velocity.x, v.x + shove.x, step)
		velocity.z = move_toward(velocity.z, v.z + shove.z, step)
	if flying > 0.0:
		var h := Combat.ray(self, global_position + Vector3.UP * 0.2, global_position + Vector3.DOWN * 12.0)
		var floor_y: float = h.position.y if not h.is_empty() else global_position.y - flying
		var want := floor_y + flying + sin(Game.clock * 1.6 + phase) * 0.12
		if sees and kind == "drone":
			want = maxf(want, target.global_position.y + 1.5)
		want = maxf(want, rise_to)
		var up := Combat.ray(self, global_position, global_position + Vector3.UP * (height * 0.5 + 0.6))
		if not up.is_empty() and kind == "drone":
			want = minf(want, up.position.y - height * 0.5 - 0.4)
		velocity.y = move_toward(velocity.y, clampf((want - global_position.y) * 3.0, -4.0, 4.0) + shove.y, 20.0 * dt)
	elif not is_on_floor():
		velocity.y -= 22.0 * dt
	elif act != "leap":
		# On level ground pushing down makes Web GodotPhysics resolve the
		# floor repeatedly during a single slide. Let floor snap hold contact.
		if _archive_floor_snap and state != SLEEP and velocity.y <= 0.0 and get_floor_normal().y > 0.99999:
			velocity.y = 0.0
		else:
			velocity.y = maxf(velocity.y, 0.0) - 0.5
	if state == SLEEP and is_on_floor() and velocity.length() < 0.6:
		pass
	else:
		var was := global_position
		move_and_slide()
		Game.level.crowd_moved(self, was, global_position)
		var speed_wanted := move.length()
		if speed_wanted > 1.0 and was.distance_to(global_position) < speed_wanted * dt * 0.25:
			_stuck += dt
		else:
			_stuck = maxf(_stuck - dt * 0.5, 0.0)
	# None of them can swim. One that is knocked into deep water is finished, instead of waiting down there for ever.
	if flying <= 0.0 and state != SLEEP and Game.level.water_at(global_position) > global_position.y + height + 0.3:
		_under += dt
		if _under > 1.4 and not dead():
			Fx.burst("inkmist", Vector3(global_position.x, Game.level.water_at(global_position), global_position.z), Vector3.UP, 1.6)
			hurt(9999.0, {"by": null, "dir": Vector3.UP, "kind": "fall"})
			return
	else:
		_under = 0.0
	if global_position.y < Game.level.floor_limit - 4.0:
		hurt(9999.0, {"by": null, "dir": Vector3.UP, "kind": "fall"})
		return
	var look := face_to - global_position
	if state == HUNT and not sees and move.length() > 0.5:
		look = move
	if state in [HUNT, ACT] and Vector2(look.x, look.z).length() > 0.1:
		facing = rotate_toward(facing, atan2(look.x, look.z), turn_rate * dt * pace)
	var ground := Vector2(velocity.x, velocity.z).length()
	phase += dt * ground * stride


func _dress(dt: float) -> void:
	if state == SLEEP:
		var cam := get_viewport().get_camera_3d()
		var dist_sq := cam.global_position.distance_squared_to(global_position) if cam else 0.0
		if dist_sq > 3600.0:
			return
		# Asleep in a room that is not being drawn: nobody can see the swaying. Once is enough, to be standing right.
		if _posed and _unseen():
			_missed = true
			return
		# Stagger distant idle skeleton updates on WebGL. Movement, perception
		# and combat still run on every physics tick.
		if Game.is_web() and _posed and not _missed and dist_sq > 144.0 and flying == 0.0 and flash == 0.0 and recoil == 0.0:
			_idle_pose_dt += dt
			var interval := 6 if dist_sq > 625.0 else 3
			if (Engine.get_physics_frames() + get_instance_id()) % interval != 0:
				return
			dt = _idle_pose_dt
	_idle_pose_dt = 0.0
	_posed = true
	rig.rotation.y = facing
	pose(dt)
	if _missed:
		_missed = false
		rig.apply(10.0)  # straight to where the swaying would have got to
	if state == FALTER:
		var p := 0.55 + 0.45 * sin(t * 14.0)
		set_glow(Color(1.0, 0.72, 0.25), 0.5 + 1.5 * p)
	elif state == STUN:
		set_glow(Color(0.3, 0.85, 1.0), 0.9 + sin(t * 40.0) * 0.5)
		if randf() < 0.1:
			Fx.burst("spark_cyan", centre() + Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * radius, Vector3.UP, 0.5)
	rig.apply(dt)
	if flash > 0.0 or _glow != flash:
		_glow = flash
		rig.param("hit_flash", flash * 0.55)


## Asleep in a room that is not being drawn. It does not walk in its sleep, so the room is only looked up once.
func _unseen() -> bool:
	if _room == "":
		var r: Builder.Room = Game.level.b.room_at(global_position)
		_room = r.id if r else "-"
	return _room != "-" and not Game.level.in_sight(_room)


func set_glow(c: Color, k: float) -> void:
	rig.param("glow", Vector4(c.r, c.g, c.b, k))


# ------------------------------------------------------------------ being hurt

## Change the damage before it lands: armour, shutters.
func filter(amount: float, _info: Dictionary) -> float:
	return amount


func hurt(amount: float, info: Dictionary) -> void:
	if state == DEAD:
		return
	var by: Variant = info.get("by")
	if state == ARRIVE:
		amount *= 0.5
	amount = filter(amount, info)
	if amount <= 0.0:
		return
	var mine: bool = by == Game.player
	var real := minf(amount, hp)
	hp -= amount
	flash = 1.0
	recoil = minf(recoil + amount / maxf(top_hp, 1.0) * 2.0, 1.0)
	var dir: Vector3 = info.get("dir", Vector3.UP)
	shove += dir * info.get("force", 1.0) * weight
	if info.has("pos") and info.kind != "blast":
		Fx.burst(burst_kind, info.pos, -dir, 0.9 if amount > 20 else 0.6)
		Fx.burst("inkmist", info.pos, -dir, 0.6 if amount > 20 else 0.35)
		Sfx.at("impact_paper", info.pos, -2.0)
	if mine:
		Game.player.dealt(real, centre().distance_to(Game.player.centre()) < 6.0)
	if state == SLEEP:
		wake()
	if by is Enemy and by != self and (by as Enemy).kind != kind and not tough:
		target = by
		grudge = randf_range(5.0, 8.0)
	elif mine and randf() < 0.4:
		target = Game.player
	if hp <= 0.0:
		die(info)
		return
	hit(amount, info)
	if not tough and _falters <= 0.0 and hp <= top_hp * falter_at and state != FALTER and mine:
		buckle()
	elif randf() < 0.3 and state != FALTER:
		Sfx.at(kind + "_pain", centre(), -2.0)


## For reactions special to one enemy.
func hit(_amount: float, _info: Dictionary) -> void:
	pass


func buckle() -> void:
	to(FALTER)
	_pinned = false
	Sfx.at("falter", centre(), 1.0, 1.0, 1.3)
	Fx.burst("paper", centre(), Vector3.UP, 1.4)


## Held still for the stamp.
func pin() -> void:
	_pinned = true


func stun(secs: float) -> void:
	if state in [DEAD, FALTER, ARRIVE]:
		return
	if state == SLEEP:
		wake(false)
	if tough:
		secs *= 0.2
	to(STUN)
	_spawn_t = secs
	Sfx.at(kind + "_pain", centre())


func deny(dir: Vector3) -> void:
	var c := centre()
	Fx.burst("paper_big", c, Vector3.UP + dir, 1.0 + radius)
	Fx.burst("inkmist", c, dir, 1.6)
	Fx.burst("spark_red", c, dir, 1.4)
	Fx.flash(c, Color("ff3038"), 9.0, 8.0, 0.35)
	Fx.ring(c, -dir, 1.8 + radius, Color(1, 0.12, 0.14), 0.3)
	var n := clampi(int(3 + top_hp / 45.0), 3, 14)
	Mote.spill(c, n, 5.0)
	hp = 0.0
	Game.level.count("denied")
	die({"by": Game.player, "dir": dir, "kind": "deny", "force": 9.0})


func die(info: Dictionary) -> void:
	if state == DEAD:
		return
	release()
	state = DEAD
	var dir: Vector3 = info.get("dir", Vector3.UP)
	var kind_: String = info.get("kind", "bullet")
	var hard: bool = kind_ in ["blast", "deny", "bind"] or info.get("force", 0.0) > 6.0
	var c := centre()
	Sfx.at(kind + "_death", c, 1.0, 1.0, 1.2)
	Fx.burst("paper_big" if hard or top_hp > 100 else burst_kind, c, Vector3.UP + dir * 0.6, 0.8 + radius * 0.6)
	Fx.burst("inkmist", c, Vector3.UP, 1.2 + radius)
	var g := _ground()
	Fx.decal("ink_%d" % (randi() % 2), g, Vector3.UP, 1.4 + radius * 1.6)
	var back := Combat.ray(self, c, c + dir * 3.0)
	if not back.is_empty() and hard:
		Fx.decal("ink_%d" % (randi() % 2), back.position, back.normal, 1.3 + radius)
	rig.scatter(dir * (7.0 if hard else 2.2) + velocity * 0.4, 4.5 if hard else 1.3, 4.0 if hard else 1.4, c)
	fell_apart(info)
	Game.level.enemy_died(self, info)
	gone.emit(self)
	queue_free()


func fell_apart(_info: Dictionary) -> void:
	pass


# ------------------------------------------------------------------ helpers for poses

## Legs and arms for anything with two of each.
func walk_cycle(swing := 0.6, arms := 0.45, lean := 0.12) -> void:
	var v := Vector2(velocity.x, velocity.z).length()
	var k := clampf(v / maxf(speed, 0.1), 0.0, 1.2)
	var fwd := signf(velocity.dot(forward()) + 0.01)
	var s := sin(phase) * swing * k * fwd
	var c := cos(phase) * k * fwd
	rig.turn("leg_l", -s)
	rig.turn("leg_r", s)
	rig.turn("shin_l", maxf(c, 0.0) * swing * 1.5 + 0.08 * k)
	rig.turn("shin_r", maxf(-c, 0.0) * swing * 1.5 + 0.08 * k)
	rig.turn("foot_l", -maxf(c, 0.0) * 0.3 + s * 0.4)
	rig.turn("foot_r", -maxf(-c, 0.0) * 0.3 - s * 0.4)
	rig.shift("hips", Vector3(0, -absf(sin(phase)) * 0.05 * k, 0))
	rig.turn("hips", 0.0, sin(phase) * 0.1 * k, cos(phase) * 0.04 * k)
	rig.turn("torso", lean * k + recoil * -0.5, -sin(phase) * 0.12 * k, 0)
	if arms > 0.0:
		rig.turn("arm_l", s * arms / maxf(swing, 0.01), 0, 0.08)
		rig.turn("arm_r", -s * arms / maxf(swing, 0.01), 0, -0.08)
		rig.turn("fore_l", -0.25 - 0.2 * k)
		rig.turn("fore_r", -0.25 - 0.2 * k)


## Angle to look at the target with the head: x up and down, y side to side.
func head_aim(limit := 0.9) -> Vector2:
	if not is_instance_valid(target) or state == SLEEP:
		return Vector2.ZERO
	var to_ = target.centre() + Vector3.UP * 0.5 - (centre() + Vector3.UP * height * 0.35)
	var y := wrapf(atan2(to_.x, to_.z) - facing, -PI, PI)
	var x := -atan2(to_.y, Vector2(to_.x, to_.z).length())
	return Vector2(clampf(x, -limit, limit), clampf(y, -limit, limit))


func slump() -> void:
	## Buckled: on the way down, held up by habit.
	var j := sin(t * 19.0) * 0.03
	rig.turn("torso", 0.55 + j, 0, 0.12)
	rig.turn("head", 0.5, j * 3.0, -0.2)
	rig.turn("arm_l", -0.35 + j, 0, 0.25)
	rig.turn("arm_r", -0.2 - j, 0, -0.3)
	rig.turn("fore_l", -0.3)
	rig.turn("fore_r", -0.15)
	rig.turn("leg_l", -0.75)
	rig.turn("leg_r", -0.45)
	rig.turn("shin_l", 1.3)
	rig.turn("shin_r", 1.15)
	rig.shift("hips", Vector3(0, -0.24 * height * 0.5, 0))


func jitter() -> void:
	for n: String in ["arm_l", "arm_r", "head", "torso"]:
		rig.turn(n, randf_range(-0.3, 0.3), randf_range(-0.3, 0.3), randf_range(-0.3, 0.3))


## Lead a moving target a little. skill 0 is where it is, 1 is where it will be.
func lead(from: Vector3, shot_speed: float, skill: float) -> Vector3:
	var p = target.centre()
	var v: Vector3 = target.velocity if target is CharacterBody3D else Vector3.ZERO
	v.y = 0.0
	return p + v * (from.distance_to(p) / shot_speed) * skill


func strike(reach: float, dmg: float, arc := 0.4) -> bool:
	var to_ = target.centre() - centre()
	if to_.length() - target.girth() > reach or Vector3(to_.x, 0, to_.z).normalized().dot(forward()) < arc:
		return false
	target.hurt(dmg, {"by": self, "pos": target.centre(), "dir": to_.normalized(), "kind": "melee", "force": 4.0})
	return true
