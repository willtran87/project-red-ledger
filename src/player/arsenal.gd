class_name Arsenal
extends Node3D
## Six tools and a stamp: what they do, and how they look in your hands.

const LIST := ["staple_driver", "twin_bore_riveter", "audit_repeater", "catastrophe_launcher", "plasma_copier", "binding_engine"]
const DEFS := {
	"staple_driver": {"name": "Staple Driver", "ammo": "staples", "cost": 1, "wait": 0.15, "alt": "Hold: bulk staple", "hold": Vector3(0.16, -0.20, -0.40), "kick": 0.5, "back": 0.035},
	"twin_bore_riveter": {"name": "Twin-Bore Riveter", "ammo": "fasteners", "cost": 2, "wait": 0.92, "alt": "Tape measure", "hold": Vector3(0.18, -0.27, -0.50), "kick": 2.0, "back": 0.13},
	"audit_repeater": {"name": "Audit Repeater", "ammo": "staples", "cost": 1, "wait": 0.1, "alt": "Plant your feet", "hold": Vector3(0.20, -0.29, -0.52), "kick": 0.35, "back": 0.03},
	"catastrophe_launcher": {"name": "Catastrophe Launcher", "ammo": "canisters", "cost": 1, "wait": 0.72, "alt": "Set it off", "hold": Vector3(0.21, -0.29, -0.52), "kick": 2.2, "back": 0.12},
	"plasma_copier": {"name": "Plasma Copier", "ammo": "toner", "cost": 1, "wait": 0.075, "alt": "Flash scan", "hold": Vector3(0.19, -0.30, -0.52), "kick": 0.22, "back": 0.02},
	"binding_engine": {"name": "Binding Engine", "ammo": "toner", "cost": 40, "wait": 1.4, "alt": "", "hold": Vector3(0.12, -0.33, -0.52), "kick": 3.5, "back": 0.2},
}
const AMMO := {"staples": 300, "fasteners": 60, "canisters": 40, "toner": 300}
const AMMO_NAMES := {"staples": "Staples", "fasteners": "Fasteners", "canisters": "Canisters", "toner": "Toner"}
const VIEW_FOV := 62.0

signal fired(weapon: String)
signal landed(kill: bool, weak: bool)

var player: Player
var have := {}
var ammo := {"staples": 0, "fasteners": 0, "canisters": 0, "toner": 0}
var now := ""
var _prey: Node3D  ## something that is not an enemy but can be stamped
var approved := false  ## which way the band on the stamp is turned
var tape_cd := 0.0
var charge := 0.0

var _next := ""
var _last := ""
var _raise := 0.0
var _wait := 0.0
var _models := {}
var _holder := Node3D.new()
var _fist := Node3D.new()
var _stamp: Node3D
var _stamp_t := -1.0
var _stamp_done := false
var _victim: Node3D
var _sway := Vector2.ZERO
var _rec := Vector3.ZERO  ## back, up, roll
var _rec_v := Vector3.ZERO
var _spin := 0.0
var _spin_v := 0.0
var _parts := {}
var _view_meshes: Array[MeshInstance3D] = []
var _last_power := -1.0
var _barrel := 0
var _tape: Node3D
var _tape_line: MeshInstance3D
var _tape_t := -1.0
var _tape_from := Vector3.ZERO
var _tape_to := Vector3.ZERO
var _tape_on: Node3D
var _loop: AudioStreamPlayer
var _loop_name := ""
var _flash := 0.0
var _lid := 0.0
var _heat := 0.0
var _down := false
var _hop := 0.0


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(_holder)
	add_child(_fist)
	_stamp = _load_view("claim_stamp")
	_fist.add_child(_stamp)
	_fist.visible = false
	_loop = AudioStreamPlayer.new()
	_loop.bus = "Effects"
	add_child(_loop)
	_tape_line = MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = Vector3(0.028, 0.004, 1.0)
	_tape_line.mesh = bm
	_tape_line.material_override = Mats.get_mat("paint_yellow", "local")
	_tape_line.top_level = true
	_tape_line.visible = false
	_tape_line.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_tape_line)
	turn_band(approved)


func _load_view(id: String) -> Node3D:
	var m := Mats.model("weapons/" + id, "view")
	for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if mi.layers != (1 << 19):
			mi.layers = 1 << 17
		mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
		mi.extra_cull_margin = 2.0
	return m


func turn_band(yes: bool) -> void:
	approved = yes
	var a := _stamp.find_child("plate_approved", true, false) as Node3D
	var d := _stamp.find_child("plate_denied", true, false) as Node3D
	if a:
		a.visible = yes
	if d:
		d.visible = not yes


func part(name: String) -> Node3D:
	return _parts.get(name)


# ------------------------------------------------------------------ carrying

## Has every weapon ready, so picking one up never makes the game wait. show_: hold them all up at once.
func fetch(show_: bool) -> void:
	for id: String in DEFS:
		if not _models.has(id):
			_models[id] = _load_view(id)
			_holder.add_child(_models[id])
			_models[id].visible = false
		if id != now:
			_models[id].visible = show_
			_models[id].position = Vector3(0, 0, -0.9) if show_ else Vector3.ZERO
	_fist.visible = show_


func fetch_one(id: String) -> void:
	if DEFS.has(id) and not _models.has(id):
		_models[id] = _load_view(id)
		_holder.add_child(_models[id])
		_models[id].visible = false


func add(id: String, load := 0) -> bool:
	var fresh := not have.has(id)
	have[id] = true
	if not _models.has(id):
		var m := _load_view(id)
		_models[id] = m
		m.visible = false
		_holder.add_child(m)
	if load > 0:
		give(DEFS[id].ammo, load)
	if fresh and (Game.settings.autoswitch or now == ""):
		select(id)
	return fresh


func give(what: String, n: int) -> bool:
	if ammo[what] >= AMMO[what]:
		return false
	ammo[what] = mini(ammo[what] + int(ceilf(n * Game.rules().supply)), AMMO[what])
	return true


func select(id: String) -> void:
	if not have.has(id) or id == now and _next == "":
		return
	if id == _next:
		return
	_next = id
	charge = 0.0
	Sfx.play("weapon_switch")


func cycle(step: int) -> void:
	var own := LIST.filter(func(x: String) -> bool: return have.has(x))
	if own.size() < 2:
		return
	var cur := _next if _next != "" else now
	select(own[posmod(own.find(cur) + step, own.size())])


func best() -> String:
	for id: String in ["audit_repeater", "plasma_copier", "twin_bore_riveter", "staple_driver", "catastrophe_launcher"]:
		if have.has(id) and ammo[DEFS[id].ammo] >= DEFS[id].cost:
			return id
	return now


func drop() -> void:
	_down = true
	_stop_loop()


func pack() -> Dictionary:
	return {"have": have.keys(), "ammo": ammo.duplicate(), "now": now if _next == "" else _next}


func unpack(d: Dictionary) -> void:
	if d.is_empty():
		return
	for k: String in d.ammo:
		ammo[k] = int(d.ammo[k])
	for id: String in d.have:
		add(id)
	_next = ""
	now = ""
	if d.now != "":
		_next = d.now


# ------------------------------------------------------------------ using

func look_scale() -> float:
	return 0.75 if player.planted else 1.0


func zoom() -> float:
	return clampf(charge, 0.0, 1.0) * 0.6 if now == "staple_driver" else (0.5 if player.planted else 0.0)


func tick(dt: float) -> void:
	_wait -= dt
	tape_cd = maxf(tape_cd - dt, 0.0)
	_heat = maxf(_heat - dt * 1.5, 0.0)
	if _down:
		return
	_tick_tape(dt)
	_tick_stamp(dt)
	if player.frozen:
		charge = 0.0
		player.planted = false
		_stop_loop()
		return
	if Input.is_action_just_pressed("stamp"):
		stamp()
	for i in 6:
		if Input.is_action_just_pressed("weapon_%d" % (i + 1)):
			select(LIST[i])
	if Input.is_action_just_pressed("next_weapon"):
		cycle(1)
	if Input.is_action_just_pressed("prev_weapon"):
		cycle(-1)
	if Input.is_action_just_pressed("last_weapon") and _last != "":
		select(_last)
	if _next != "":
		_raise -= dt / 0.13
		if _raise <= 0.0:
			_swap()
	elif now != "":
		_raise = minf(_raise + dt / 0.16, 1.0)
	if now == "":
		if Input.is_action_just_pressed("fire"):
			stamp()
		return
	if _raise < 0.85 or _stamp_t >= 0.0:
		player.planted = false
		_stop_loop()
		return
	_use(dt)


func _swap() -> void:
	if now != "":
		_models[now].visible = false
		_last = now
	now = _next
	_next = ""
	_raise = 0.0
	_spin_v = 0.0
	_stop_loop()
	player.planted = false
	var m: Node3D = _models[now]
	m.visible = true
	_parts.clear()
	_view_meshes.clear()
	_last_power = -1.0
	for n: Node in m.find_children("*", "Node3D", true, false):
		if n is MeshInstance3D:
			_view_meshes.append(n)
		_parts[String(n.name)] = n
		if not n.has_meta("rest"):
			n.set_meta("rest", (n as Node3D).transform)
	_rec = Vector3.ZERO
	_rec_v = Vector3.ZERO


func _enough(cost: int) -> bool:
	return ammo[DEFS[now].ammo] >= cost


func _spend(cost: int) -> void:
	if player.rapid > 0.0 and randf() < 0.5:
		return
	ammo[DEFS[now].ammo] -= cost


func _empty() -> void:
	if Input.is_action_just_pressed("fire") or Input.is_action_just_pressed("alt_fire"):
		Sfx.play("dry", -6.0)
	var b := best()
	if b != now and _wait <= 0.0:
		select(b)
	elif Input.is_action_just_pressed("fire"):
		stamp()


func _rate() -> float:
	return 0.62 if player.rapid > 0.0 else 1.0


func _use(dt: float) -> void:
	var fire := Input.is_action_pressed("fire")
	var alt := Input.is_action_pressed("alt_fire")
	var d: Dictionary = DEFS[now]
	match now:
		"staple_driver":
			if alt and _enough(10) and _wait <= 0.0:
				if charge == 0.0:
					Sfx.play("staple_charge", -5.0, 1.0, 0.0)
				charge = minf(charge + dt / (0.7 * _rate()), 1.0)
				if fire and charge >= 1.0:
					_bulk()
			elif charge > 0.0:
				if charge >= 0.6:
					_bulk()
				charge = 0.0
			elif fire and _wait <= 0.0:
				if not _enough(1):
					return _empty()
				_spend(1)
				_wait = d.wait * _rate()
				_shot(14.0, 0.5 + _heat * 1.3, 1)
				_heat = minf(_heat + 0.22, 1.0)
				_kick(d, "staple_fire")
		"twin_bore_riveter":
			if Input.is_action_just_pressed("alt_fire") and tape_cd <= 0.0:
				_throw_tape()
			if fire and _wait <= 0.0:
				if not _enough(2):
					return _empty()
				_spend(2)
				_wait = d.wait * _rate()
				_shot(11.5, 5.2, 12, 3.4)
				_kick(d, "riveter_fire", 3.0)
				var tw := create_tween()
				tw.tween_interval(0.34)
				tw.tween_callback(func() -> void: Sfx.play("riveter_pump", -5.0))
		"audit_repeater":
			player.planted = alt and player.is_on_floor()
			var spin := fire or alt
			_spin_v = move_toward(_spin_v, (34.0 if player.planted else 22.0) if spin else 0.0, dt * 70.0)
			if spin:
				_start_loop("repeater_spin_loop", -13.0, 0.75 + _spin_v / 50.0)
			else:
				_stop_loop()
			if fire and _wait <= 0.0 and _spin_v > 12.0:
				if not _enough(1):
					return _empty()
				_spend(1)
				_wait = (0.052 if player.planted else d.wait) * _rate()
				_shot(12.0, 1.0 if player.planted else 2.1, 1, 1.0)
				_kick(d, "repeater_fire", -2.0)
		"catastrophe_launcher":
			if Input.is_action_just_pressed("alt_fire"):
				var any := false
				for p: Node in get_tree().get_nodes_in_group("projectile"):
					if p is Projectile and p.from_player and p.look == "canister":
						p.detonate()
						any = true
				if any:
					Sfx.play("launcher_det", -2.0)
			if fire and _wait <= 0.0:
				if not _enough(1):
					return _empty()
				_spend(1)
				_wait = d.wait * _rate()
				var dir := _aimed(0.0)
				Projectile.launch(player, "canister", _from(), dir * 34.0 + Vector3.UP * 0.8, 45.0, {"gravity": 5.0, "splash": 125.0, "radius": 4.6, "kind": "blast"})
				_kick(d, "launcher_fire", 1.0)
				_barrel += 1
		"plasma_copier":
			if Input.is_action_just_pressed("alt_fire") and _wait <= 0.0:
				if _enough(30):
					_scan()
				else:
					Sfx.play("dry", -6.0)
			elif fire and _wait <= 0.0:
				if not _enough(1):
					return _empty()
				_spend(1)
				_wait = d.wait * _rate()
				Projectile.launch(player, "toner", _from(), _aimed(1.1) * 46.0, 21.0, {"kind": "plasma", "life": 2.0})
				_kick(d, "copier_fire", -3.0)
		"binding_engine":
			if charge > 0.0:
				charge = minf(charge + dt / 1.05, 1.0)
				_spin_v = charge * 40.0
				Fx.shake = maxf(Fx.shake, charge * 0.35)
				if charge >= 1.0:
					charge = 0.0
					_spend(40)
					_settle_everything()
			elif fire and _wait <= 0.0:
				if not _enough(40):
					return _empty()
				charge = 0.01
				Sfx.play("binder_charge", 0.0, 1.0, 0.0)
			else:
				_spin_v = move_toward(_spin_v, 3.0, dt * 30.0)


## Where shots leave from: the muzzle you can see, not the one in the model's own field of view.
func muzzle() -> Vector3:
	var c := player.cam
	var m := part("muzzle")
	var p := Vector3(0.12, -0.12, -0.8)
	if m and m.is_inside_tree():
		p = c.global_transform.affine_inverse() * m.global_position
	var k := tan(deg_to_rad(c.fov) * 0.5) / tan(deg_to_rad(VIEW_FOV) * 0.5)
	return c.global_transform * Vector3(p.x * k, p.y * k, p.z)


func _from() -> Vector3:
	## Projectiles start beside the eye, unless a wall is in the way.
	var c := player.cam
	var at := c.global_position + c.global_basis * Vector3(0.12, -0.12, -0.5)
	return at if Combat.clear(player, c.global_position, at) else c.global_position


func _aimed(deg: float) -> Vector3:
	var dir := player.aim()
	if Game.using_pad and Game.settings.aim_assist:
		var e: Node3D = Game.level.nearest_to_aim(player.eye(), dir, 4.0, 45.0)
		if e:
			dir = dir.slerp((e.centre() - player.eye()).normalized(), 0.55)
	return Combat.spread(dir, deg)


func _shot(dmg: float, deg: float, n: int, force := 1.5) -> void:
	var a := player.cam.global_position
	var m := muzzle()
	var any := false
	var kill := false
	var group := n > 1 and Game.is_web()
	if group:
		Sfx.group_impacts(true)
	for i in n:
		var dir := _aimed(deg)
		var h := Combat.bullet(player, a, dir, dmg, {"force": force})
		if n == 1 or i % 2 == 0:
			Fx.tracer(m + (h.end - m).normalized() * 0.4, h.end, Color(1, 0.86, 0.66), 0.022, 0.06)
		if h.hit is Enemy:
			any = true
			kill = kill or h.hit.dead()
	if group:
		Sfx.group_impacts(false)
	if any:
		landed.emit(kill, false)


func _bulk() -> void:
	charge = 0.0
	_wait = 0.4
	_spend(10)
	var a := player.cam.global_position
	var h := Combat.bullet(player, a, _aimed(0.0), 95.0, {"pierce": true, "force": 7.0, "big": true})
	Fx.tracer(muzzle(), h.end, Color(1, 0.25, 0.22), 0.09, 0.22)
	Fx.ring(h.end, h.normal, 0.9, Color(1, 0.3, 0.25))
	if h.hit is Enemy:
		landed.emit(h.hit.dead(), false)
	_kick({"kick": 3.0, "back": 0.1}, "staple_bulk", 2.0)


func _kick(d: Dictionary, snd: String, db := 0.0) -> void:
	Sfx.play(snd, db)
	_rec_v += Vector3(d.back * 46.0, d.kick * 1.6, randf_range(-1, 1) * d.kick * 0.8)
	Fx.kick += Vector2(d.kick * 0.34, randf_range(-0.12, 0.12) * d.kick)
	_flash = 1.0
	_hop = 1.0
	var cool := now in ["plasma_copier", "binding_engine"]
	Fx.flash(muzzle(), Color("66dcff") if cool else Color("ffc27a"), 2.2 + d.kick * 1.4, 6.0 + d.kick * 1.5, 0.09)
	Game.rumble(0.12 + d.kick * 0.1, d.kick * 0.22, 0.06 + d.kick * 0.03)
	if d.kick > 1.5:
		Fx.burst("smoke", muzzle() + player.aim() * 0.3, player.aim(), 0.16)
	fired.emit(now)
	Game.level.noise(player.global_position, 26.0)


func _scan() -> void:
	_spend(30)
	_wait = 0.55
	_lid = 1.0
	_kick(DEFS["plasma_copier"], "copier_flash", 2.0)
	Fx.flash(muzzle(), Color("d8f6ff"), 14.0, 18.0, 0.4)
	Fx.ring(muzzle(), -player.aim(), 7.0, Color(0.6, 0.95, 1.0), 0.4)
	for e: Node3D in Game.level.targets():
		if e is Enemy:
			var to: Vector3 = e.centre() - player.eye()
			if to.length() < 16.0 and to.normalized().dot(player.aim()) > 0.62 and Combat.clear(player, player.eye(), e.centre()):
				e.stun(3.2)


func _settle_everything() -> void:
	_kick(DEFS["binding_engine"], "binder_fire", 3.0)
	_wait = DEFS["binding_engine"].wait
	Fx.shake = 1.4
	Fx.flash(muzzle(), Color("9defff"), 24.0, 30.0, 0.8)
	Fx.ring(player.centre(), Vector3.UP, 14.0, Color(0.5, 0.95, 1.0), 0.6)
	var m := muzzle()
	var list: Array = Game.level.targets().duplicate()
	list.sort_custom(func(a: Node3D, b: Node3D) -> bool: return a.centre().distance_to(m) < b.centre().distance_to(m))
	var n := 0
	for e: Node3D in list:
		if e == player:
			continue
		var to: Vector3 = e.centre() - player.eye()
		if to.length() < 45.0 and to.normalized().dot(player.aim()) > 0.3 and Combat.clear(player, player.eye(), e.centre()):
			n += 1
			var c: Vector3 = e.centre()
			var who: WeakRef = weakref(e)
			var tw := create_tween()
			tw.tween_interval(n * 0.05)
			tw.tween_callback(func() -> void:
				var x: Node3D = who.get_ref()
				if x:
					for i in 3:
						Fx.tracer(m, c + Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * 0.5, Color(0.5, 0.95, 1.0), 0.16, 0.5)
					Fx.flash(c, Color("7be9ff"), 10.0, 9.0, 0.5)
					Fx.burst("spark_cyan", c, Vector3.UP, 2.0)
					x.hurt(560.0, {"by": player, "pos": c, "dir": (c - m).normalized(), "kind": "bind", "force": 14.0}))
	if n == 0:
		var h := Combat.bullet(player, player.cam.global_position, player.aim(), 0.0, {"big": true})
		Fx.tracer(m, h.end, Color(0.5, 0.95, 1.0), 0.3, 0.5)
		Fx.explosion(h.end, 4.0, h.normal)
		Combat.wreck(player, h.end + h.normal * 0.1, 4.0, 140.0)
	landed.emit(true, true)


# ------------------------------------------------------------------ the tape

func _throw_tape() -> void:
	var a := player.cam.global_position
	var dir := player.aim()
	var goal: Node3D = null
	var best := 0.985
	for t: Node3D in Game.level.targets() + Game.level.anchors:
		if t == player or not is_instance_valid(t):
			continue
		var to: Vector3 = t.centre() - a
		if to.length() > 22.0 or to.length() < 1.5:
			continue
		var k := to.normalized().dot(dir) + clampf(t.girth() / to.length(), 0.0, 0.05)
		if k > best and Combat.clear(player, a, t.centre()):
			best = k
			goal = t
	Sfx.play("tape_launch")
	_tape_on = goal
	_tape_t = 0.0
	tape_cd = 0.6
	if goal == null:
		var h := Combat.ray(player, a, a + dir * 22.0)
		_tape_to = a + dir * 22.0 if h.is_empty() else h.position
	_hop = 1.0


func _tick_tape(dt: float) -> void:
	if _tape_t < 0.0:
		_tape_line.visible = false
		return
	_tape_t += dt
	if _tape_on and is_instance_valid(_tape_on):
		_tape_to = _tape_on.centre()
	var o := part("tape_origin")
	var from := muzzle()
	if o:
		var c := player.cam
		var p := c.global_transform.affine_inverse() * o.global_position
		var k := tan(deg_to_rad(c.fov) * 0.5) / tan(deg_to_rad(VIEW_FOV) * 0.5)
		from = c.global_transform * Vector3(p.x * k, p.y * k, p.z)
	var out := clampf(_tape_t / 0.09, 0.0, 1.0)
	if _tape_t > 0.09 and _tape_t - dt <= 0.09:
		if _tape_on and is_instance_valid(_tape_on):
			Sfx.play("tape_hit")
			tape_cd = 2.6
			player.pulled = true
			player.pull_to = _tape_to
			_start_loop("tape_reel_loop", -4.0, 1.0)
			if _tape_on is Enemy:
				_tape_on.stun(0.9)
				_tape_on.hurt(6.0, {"by": player, "pos": _tape_to, "dir": player.aim(), "kind": "tape", "force": 0.0})
	if _tape_t > 0.09 and _tape_on and is_instance_valid(_tape_on) and player.pulled:
		player.pull_to = _tape_to + (Vector3.UP * 0.6 if not _tape_on is Enemy else Vector3.ZERO)
		if _tape_t > 1.3:
			player.pulled = false
	elif _tape_t > 0.09:
		out = clampf(1.0 - (_tape_t - 0.09) / 0.14, 0.0, 1.0)
		if out <= 0.0:
			_tape_t = -1.0
			player.pulled = false
			_stop_loop()
			Sfx.play("tape_snap", -6.0)
			return
	var to := from.lerp(_tape_to, out)
	if from.distance_to(to) > 0.05:
		_tape_line.visible = true
		var b := Basis.looking_at(to - from, Vector3.UP if absf((to - from).normalized().y) < 0.99 else Vector3.RIGHT)
		_tape_line.global_transform = Transform3D(b * Basis.from_scale(Vector3(1, 1, from.distance_to(to))), (from + to) * 0.5)


# ------------------------------------------------------------------ the stamp

func stamp() -> void:
	if _stamp_t >= 0.0 or _down:
		return
	_stamp_t = 0.0
	_stamp_done = false
	charge = 0.0
	player.planted = false
	_victim = null
	var best := 0.0
	for e: Node3D in Game.level.targets():
		if not e is Enemy:
			continue
		var to: Vector3 = e.centre() - player.eye()
		var d = to.length() - e.girth()
		var reach := 4.6 if e.open() else 2.7
		if d > reach:
			continue
		var k := to.normalized().dot(player.aim()) + (0.5 if e.open() else 0.0)
		if to.normalized().dot(player.aim()) > 0.55 and k > best and Combat.clear(player, player.eye(), e.centre()):
			best = k
			_victim = e
	if _victim and _victim.open():
		_victim.pin()
	_prey = null
	if _victim == null:
		for x: Node3D in Game.level.extra_targets:
			if is_instance_valid(x) and x.open() and x.has_method("stamped"):
				var to: Vector3 = x.centre() - player.eye()
				if to.length() - x.girth() < 4.2 and to.normalized().dot(player.aim()) > 0.55:
					_prey = x
	Sfx.play("stamp_swing", -2.0)


func _tick_stamp(dt: float) -> void:
	if _stamp_t < 0.0:
		return
	_stamp_t += dt
	var killing: bool = is_instance_valid(_victim) and _victim is Enemy and _victim.open()
	if killing and not _stamp_done:
		var to: Vector3 = _victim.global_position - player.global_position
		to.y = 0.0
		var gap: float = to.length() - _victim.girth() - 0.75
		if gap > 0.1:
			player.velocity = to.normalized() * minf(gap / 0.06, 26.0) + Vector3.UP * player.velocity.y
	if _stamp_t >= 0.12 and not _stamp_done:
		_stamp_done = true
		_strike(killing)
	if _stamp_t > 0.42:
		_stamp_t = -1.0
		_fist.visible = false


func _strike(killing: bool) -> void:
	Game.level.noise(player.global_position, 12.0)
	if killing:
		var e: Enemy = _victim
		var c := e.centre()
		Sfx.play("stamp_execute", 2.0, 1.0, 0.02)
		Fx.shake = maxf(Fx.shake, 0.75)
		Fx.kick += Vector2(-1.6, 0.0)
		Game.level.hitstop(0.085)
		e.deny(player.aim())
		player.stats.denied += 1
		landed.emit(true, true)
		# The word lands on whatever is behind them.
		var d := player.aim()
		var h := Combat.ray(player, c, c + (d + Vector3.DOWN * 0.15).normalized() * 6.0)
		if h.is_empty():
			h = Combat.ray(player, c, c + Vector3.DOWN * 5.0)
		if not h.is_empty():
			Fx.stamp_mark(h.position, h.normal, 2.6, approved)
		return
	if is_instance_valid(_victim) and _victim is Enemy and not _victim.dead():
		Sfx.play("stamp_hit", 0.0)
		Fx.shake = maxf(Fx.shake, 0.35)
		_victim.hurt(38.0, {"by": player, "pos": _victim.centre() - player.aim() * 0.3, "dir": player.aim(), "kind": "melee", "force": 7.0})
		landed.emit(_victim.dead(), false)
		return
	if is_instance_valid(_prey) and _prey.open():
		_prey.stamped(approved)
		landed.emit(true, true)
		return
	var a := player.cam.global_position
	var h := Combat.ray(player, a, a + player.aim() * 2.4, Combat.WORLD | Combat.SOFT)
	if not h.is_empty():
		Sfx.play("stamp_hit", -3.0)
		Fx.stamp_mark(h.position, h.normal, 0.85, approved)
		Fx.burst("dust", h.position, h.normal, 0.5)
		Fx.shake = maxf(Fx.shake, 0.22)
		if h.collider.has_method("hurt"):
			h.collider.hurt(38.0, {"by": player, "pos": h.position, "dir": player.aim(), "kind": "melee", "force": 4.0})
		if h.collider.has_method("stamped"):
			h.collider.stamped(approved)


# ------------------------------------------------------------------ in your hands

func sway(rel: Vector2) -> void:
	_sway += rel * 0.00055
	_sway = _sway.limit_length(0.05)


func _start_loop(n: String, db: float, pitch: float) -> void:
	if _loop_name != n:
		_loop_name = n
		_loop.stream = Sfx.stream(n)
		_loop.volume_db = db
		if _loop.stream:
			_loop.play()
	_loop.pitch_scale = pitch


func _stop_loop() -> void:
	if _loop_name != "":
		_loop_name = ""
		_loop.stop()


func _slide(n: String, off: Vector3, turn := Vector3.ZERO) -> void:
	var p := part(n)
	if p:
		var r: Transform3D = p.get_meta("rest")
		p.transform = Transform3D(r.basis * Basis.from_euler(turn), r.origin + r.basis * off)


func show_frame(dt: float, walk: float, bob: float, vel: Vector3) -> void:
	dt = minf(dt, 0.033)
	_sway = _sway.lerp(Vector2.ZERO, minf(1.0, dt * 9.0))
	_rec_v += (-_rec * 210.0 - _rec_v * 21.0) * dt
	_rec += _rec_v * dt
	_flash = maxf(_flash - dt * 9.0, 0.0)
	_hop = maxf(_hop - dt * 7.0, 0.0)
	_lid = maxf(_lid - dt * 1.8, 0.0)
	_spin += _spin_v * dt
	var busy := _stamp_t >= 0.0
	var bk: float = Game.settings.bob
	var air := clampf(vel.y * 0.006, -0.05, 0.05)
	if now != "" and _models.has(now):
		var d: Dictionary = DEFS[now]
		var m: Node3D = _models[now]
		var low := 1.0 - ease(_raise, 0.4)
		if _down:
			low = 1.0
		var tuck := 0.0
		if busy:
			tuck = sin(clampf(_stamp_t / 0.42, 0.0, 1.0) * PI)
		var pos: Vector3 = d.hold
		pos += Vector3(_sway.x * -0.5 + cos(bob) * 0.011 * walk * bk, _sway.y * 0.5 - absf(sin(bob)) * 0.013 * walk * bk - air, 0)
		pos += Vector3(0.02 * tuck, -0.34 * low - 0.16 * tuck, 0.03 * tuck)
		pos.z += clampf(_rec.x, -0.02, 0.2)
		pos.y += sin(Game.clock * 1.7) * 0.0016
		if player.planted:
			pos += Vector3(-0.03, -0.03, 0.05)
		if charge > 0.0:
			pos += Vector3(randf_range(-1, 1), randf_range(-1, 1), 0) * 0.0025 * charge + Vector3(-0.02, 0.01, 0.03) * charge
		var rot := Vector3(clampf(_rec.y * 0.045, -0.1, 0.22) - low * 0.7 - tuck * 0.35 + _sway.y * 0.9, -_sway.x * 1.3 + 0.02, _rec.z * 0.02 - _sway.x * 1.1 + cos(bob) * 0.008 * walk)
		m.transform = Transform3D(Basis.from_euler(rot), pos)
		m.visible = low < 0.99
		_moving_parts()
	_show_stamp()


func _moving_parts() -> void:
	match now:
		"staple_driver":
			_slide("slide", Vector3(0, 0, 0.045 * clampf(_hop * 1.4 - 0.2, 0.0, 1.0) + 0.02 * charge))
			_power(0.8 + _flash * 3.0 + charge * 4.0)
		"twin_bore_riveter":
			_slide("barrels", Vector3(0, 0, 0.05 * _hop))
			var since: float = DEFS[now].wait * _rate() - _wait
			var pump := 0.0
			if _wait > 0.0 and since > 0.3:
				pump = sin(clampf((since - 0.3) / 0.4, 0.0, 1.0) * PI)
			_slide("lever", Vector3.ZERO, Vector3(-0.9 * pump, 0, 0))
			_slide("gauge_needle", Vector3.ZERO, Vector3(0, 0, -1.6 * _hop))
			var tp := part("tape")
			if tp:
				tp.visible = _tape_t < 0.0
		"audit_repeater":
			_slide("drum", Vector3.ZERO, Vector3(0, 0, _spin))
			_slide("roll", Vector3.ZERO, Vector3(_spin * 0.18, 0, 0))
		"catastrophe_launcher":
			_slide("barrel", Vector3(0, 0, 0.07 * _hop))
			var turn := (_barrel - 1 + ease(clampf(1.0 - _wait / 0.5, 0.0, 1.0), 0.3)) * TAU / 5.0
			_slide("cylinder", Vector3.ZERO, Vector3(0, 0, turn))
		"plasma_copier":
			_slide("bar", Vector3(0, 0, -0.06 + 0.12 * absf(fmod(Game.clock * (3.0 if _heat > 0.0 or _flash > 0.0 else 0.4), 2.0) - 1.0)))
			_slide("lid", Vector3.ZERO, Vector3(0.9 * sin(_lid * PI), 0, 0))
			_power(0.7 + _flash * 1.6)
		"binding_engine":
			_slide("core", Vector3.ZERO, Vector3(0, 0, _spin))
			var open := 0.1 + charge * 0.7 + _flash * 0.6
			_slide("claw_l", Vector3.ZERO, Vector3(0, open, 0))
			_slide("claw_r", Vector3.ZERO, Vector3(0, -open, 0))
			_slide("wheel", Vector3.ZERO, Vector3(_spin * 0.2, 0, 0))
			_power(0.6 + charge * 4.0 + _flash * 6.0)


func _power(k: float) -> void:
	if k == _last_power:
		return
	_last_power = k
	for mi in _view_meshes:
		mi.set_instance_shader_parameter("power", k)


func _show_stamp() -> void:
	_fist.visible = _stamp_t >= 0.0
	if _stamp_t < 0.0:
		return
	# Up and back, slammed home, held for a beat, away.
	var t := _stamp_t
	var rest := Vector3(0.34, -0.42, -0.3)
	var back := Vector3(0.24, 0.02, -0.26)
	var hit := Vector3(0.015, -0.06, -0.62)
	var pos: Vector3
	var tip := 0.0
	var yawk := 0.0
	if t < 0.075:
		var k := ease(t / 0.075, 0.5)
		pos = rest.lerp(back, k)
		tip = 0.75 * k
		yawk = 0.5 * k
	elif t < 0.125:
		var k := ease((t - 0.075) / 0.05, 1.8)
		pos = back.lerp(hit, k)
		tip = lerpf(0.75, -0.04, k)
		yawk = lerpf(0.5, 0.05, k)
	elif t < 0.24:
		var k := (t - 0.125) / 0.115
		pos = hit + Vector3(0, 0, 0.02 * k)
		tip = -0.04
		yawk = 0.05
	else:
		var k := ease((t - 0.24) / 0.18, 2.0)
		pos = hit.lerp(rest + Vector3(0.1, -0.2, 0.1), k)
		tip = lerpf(-0.04, 0.5, k)
	_fist.transform = Transform3D(Basis.from_euler(Vector3(tip, yawk, 0.12)), pos)
	var pl := _stamp.find_child("plunger", true, false) as Node3D
	if pl:
		if not pl.has_meta("rest"):
			pl.set_meta("rest", pl.transform)
		var r: Transform3D = pl.get_meta("rest")
		pl.transform = r.translated_local(Vector3(0, 0, 0.035 if t > 0.11 and t < 0.24 else 0.0))
