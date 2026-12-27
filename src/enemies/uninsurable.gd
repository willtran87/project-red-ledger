class_name Uninsurable
extends Node3D
## The Model, in person. It cannot be destroyed. It is only money that was not paid.
## Three gates stand between you and the page. Behind them, one line needs a different answer.

signal gate_gone(left: int)
signal jammed(at: Vector3)
signal refused  ## you stamped it DENIED again
signal paid

enum { ASLEEP, FIGHT, PAGE, DONE }

const GATE_HP := 1600.0
const LAND := [Vector3(2.25, 0, 3.35), Vector3(3.8, 0, 4.0), Vector3(-2.25, 0, 3.35), Vector3(-3.8, 0, 4.0)]
const ORDER := [
	["strike", "stamps", "line", "strike", "vent"],
	["beam", "strike", "fan", "line", "stamps", "vent"],
	["all", "fan", "lines", "beam", "stamps", "strike", "vent"],
]

var stage := ASLEEP
var hp := GATE_HP * 3.0
var top_hp := GATE_HP * 3.0
var gates: Array[Gate] = []
var pens: Array[Pen] = []
var rig: Rig
var act := ""
var t := 0.0
var cool := 2.0
var vent := 0.0  ## seconds the gates stand open
var gone := 0
var page_body: Page
var _arms: Array = []
var _step := 0
var _spin := 0.0
var _hit := 0.0
var _beam: MeshInstance3D
var _beam_light: OmniLight3D
var _beam_loop: AudioStreamPlayer3D
var _beam_a := 0.0
var _beam_hit := 0.0
var _side := 1.0
var _idle: AudioStreamPlayer3D
var _glow: OmniLight3D


## Something you can shoot off.
class Gate extends StaticBody3D:
	var boss: Uninsurable
	var part := ""
	var hp := GATE_HP
	var _mid := Vector3.ZERO
	var _r := 1.0

	func centre() -> Vector3:
		return global_position + boss.forward() * (_r + 0.4)

	func girth() -> float:
		return _r

	func tall() -> float:
		return _r * 2.0

	func dead() -> bool:
		return hp <= 0.0 or boss.stage != FIGHT

	func open() -> bool:
		return false

	func hurt(amount: float, info: Dictionary) -> void:
		boss.gate_hurt(self, amount, info)


## A nib that has stuck in the floor. Stamp it.
class Pen extends StaticBody3D:
	var boss: Uninsurable
	var arm := 0
	var radius := 0.8
	var height := 2.4
	var used := false

	func centre() -> Vector3:
		return global_position + Vector3.UP * 1.1

	func girth() -> float:
		return radius

	func tall() -> float:
		return height

	func dead() -> bool:
		return used

	func open() -> bool:
		return not used

	func hurt(amount: float, info: Dictionary) -> void:
		boss.pen_hurt(self, amount, info)

	func stamped(_yes: bool) -> void:
		boss.jam(self)


## The first page.
class Page extends StaticBody3D:
	var boss: Uninsurable

	func stamped(yes: bool) -> void:
		boss.answer(yes)


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	rig = Rig.new(Mats.model("enemies/uninsurable", "local"))
	rig.rate = 9.0
	add_child(rig)
	for i in 4:
		_arms.append({"s": 0, "t": 0.0, "wait": 0.0, "line": 0, "pen": null})
	# What stops you and what stops bullets.
	var shell := StaticBody3D.new()
	shell.collision_layer = Combat.WORLD
	shell.collision_mask = 0
	shell.set_meta("kind", "metal")
	for n: String in ["base", "core", "roll_l", "roll_r"]:
		if rig.parts.has(n) and rig.parts[n] is MeshInstance3D:
			var cs := CollisionShape3D.new()
			cs.shape = (rig.parts[n] as MeshInstance3D).mesh.create_trimesh_shape()
			shell.add_child(cs)
			cs.transform = global_transform.affine_inverse() * (rig.parts[n] as Node3D).global_transform
	shell.add_to_group("navmesh")
	add_child(shell)
	for i in 3:
		var part := "gate_%d" % i
		var mi := rig.parts[part] as MeshInstance3D
		var box := global_transform.affine_inverse() * mi.global_transform * mi.mesh.get_aabb()
		var g := Gate.new()
		g.boss = self
		g.part = part
		g.collision_layer = Combat.ENEMY
		g.collision_mask = 0
		g.position = box.get_center()
		g._r = maxf(box.size.x, box.size.y) * 0.45
		var cs := CollisionShape3D.new()
		var sh := BoxShape3D.new()
		sh.size = box.size + Vector3(0.1, 0.1, 0.5)
		cs.shape = sh
		g.add_child(cs)
		add_child(g)
		gates.append(g)
	page_body = Page.new()
	page_body.boss = self
	page_body.collision_layer = 0
	page_body.collision_mask = 0
	page_body.set_meta("kind", "paper")
	var pc := CollisionShape3D.new()
	var ps := BoxShape3D.new()
	ps.size = Vector3(1.3, 0.5, 1.1)
	pc.shape = ps
	page_body.add_child(pc)
	add_child(page_body)
	page_body.global_position = rig.spot("page_spot")
	_beam = MeshInstance3D.new()
	var cy := CylinderMesh.new()
	cy.top_radius = 1.0
	cy.bottom_radius = 1.0
	cy.height = 1.0
	cy.radial_segments = 10
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	if compat:
		m.disable_receive_shadows = true
	m.albedo_color = Color(6.0, 0.35, 0.3)
	cy.material = m
	_beam.mesh = cy
	_beam.layers = (1 << 19) if compat else (1 << 18)  # outside Decal.cull_mask (0xFFFF)
	_beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_beam.top_level = true
	_beam.visible = false
	add_child(_beam)
	_beam_light = OmniLight3D.new()
	_beam_light.light_color = Color("ff3a28")
	_beam_light.light_energy = 6.0
	_beam_light.omni_range = 7.0
	if compat:
		_beam_light.light_cull_mask = 0x7FFFF
	_beam_light.top_level = true
	_beam_light.visible = false
	add_child(_beam_light)
	_glow = OmniLight3D.new()
	_glow.light_color = Color("ff4a30")
	_glow.light_energy = 4.0
	_glow.omni_range = 13.0
	if compat:
		_glow.light_cull_mask = 0x7FFFF
	_glow.position = Vector3(0, 4.4, 2.6)
	add_child(_glow)
	_idle = Sfx.loop("uninsurable_idle_loop", self, 2.0, 3.0)
	_idle.play()


func forward() -> Vector3:
	return Vector3(sin(global_rotation.y), 0, cos(global_rotation.y))


func centre() -> Vector3:
	return to_global(Vector3(0, 4.0, 1.4))


func dead() -> bool:
	return stage in [PAGE, DONE]


func wake() -> void:
	stage = FIGHT
	cool = 1.6
	Sfx.at("uninsurable_alert", centre(), 6.0, 1.0, 4.0)
	Fx.jolt(centre(), 0.8, 60.0)
	for g in gates:
		Game.level.extra_targets.append(g)


# ------------------------------------------------------------------ being hurt

func gate_hurt(g: Gate, amount: float, info: Dictionary) -> void:
	if g.dead():
		return
	var mine: bool = info.get("by") == Game.player
	if not mine:
		return
	var k := 2.0 if vent > 0.0 else 0.7
	var real := minf(amount * k, g.hp)
	g.hp -= real
	hp -= real
	_hit = 1.0
	rig.part_param(g.part, "hit_flash", 0.8 if vent > 0.0 else 0.25)
	if info.has("pos") and info.get("kind") != "blast":
		Fx.burst("spark_red" if vent > 0.0 else "spark", info.pos, forward(), 0.9)
		if vent <= 0.0 and randf() < 0.3:
			Sfx.at("rivet_ricochet", info.pos, -4.0)
	Game.player.dealt(real, g.centre().distance_to(Game.player.centre()) < 9.0)
	if g.hp <= 0.0:
		_tear_off(g)


func pen_hurt(p: Pen, amount: float, info: Dictionary) -> void:
	if info.get("by") == Game.player:
		Fx.burst("spark", info.get("pos", p.centre()), Vector3.UP, 0.7)
		Game.player.dealt(amount * 0.5, true)


## Stamped while it was stuck: the whole machine seizes, and the gates hang open.
func jam(p: Pen) -> void:
	if p.used:
		return
	p.used = true
	_stop_beam()
	act = ""
	cool = 6.6
	vent = 6.4
	Sfx.at("stamp_execute", p.centre(), 4.0, 0.9, 2.0)
	Sfx.at("uninsurable_pain", centre(), 5.0, 1.0, 4.0)
	Fx.explosion(p.centre(), 2.0)
	Fx.stamp_mark(p.global_position + Vector3.UP * 0.05, Vector3.UP, 2.4, false)
	Fx.burst("paper_big", p.centre(), Vector3.UP, 1.4)
	Fx.shake = maxf(Fx.shake, 0.7)
	Mote.spill(p.centre(), 8, 5.0)
	Game.level.hitstop(0.07)
	Game.player.stats.denied += 1
	var a: Dictionary = _arms[p.arm]
	a.s = 4
	a.t = 0.0
	jammed.emit(p.global_position)


func _tear_off(g: Gate) -> void:
	gone += 1
	g.collision_layer = 0
	Game.level.extra_targets.erase(g)
	_stop_beam()
	act = ""
	vent = 0.0
	cool = 3.4
	_step = 0
	Sfx.at("gate_break", g.global_position, 7.0, 1.0, 4.0)
	Sfx.at("uninsurable_pain", centre(), 6.0, 0.9, 4.0)
	Fx.explosion(g.centre(), 4.5)
	Fx.shake = 1.2
	Game.level.hitstop(0.12)
	rig.scatter(forward() * 9.0, 3.0, 5.0, g.global_position, 30.0, [g.part])
	for i in 3:
		Fx.burst("paper_big", g.centre() + Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)), forward(), 2.0)
	Mote.spill(g.centre() + forward() * 2.0, 10, 5.0)
	if gone >= 3:
		stage = PAGE
		page_body.collision_layer = Combat.WORLD
		for i in 4:
			_lift(i)
	gate_gone.emit(3 - gone)


# ------------------------------------------------------------------ the page

func answer(yes: bool) -> void:
	if stage != PAGE:
		return
	if not yes:
		# It agrees with you.
		Sfx.at("uninsurable_attack", centre(), 5.0, 1.0, 4.0)
		Hazard.wave(self, to_global(Vector3(0, 0, 3.0)), 24.0, 18.0, 13.0)
		Game.player.velocity = forward() * 17.0 + Vector3.UP * 6.0
		Fx.shake = 0.9
		refused.emit()
		return
	stage = DONE
	_stop_beam()
	_idle.stop()
	paid.emit()


# ------------------------------------------------------------------ what it does to you

func _physics_process(dt: float) -> void:
	_hit = maxf(_hit - dt * 5.0, 0.0)
	if stage == ASLEEP or Game.player == null:
		_pose(dt)
		return
	if stage == DONE:
		_pose(dt)
		return
	t += dt
	cool -= dt
	if vent > 0.0:
		vent -= dt
		if fmod(vent, 0.4) < dt:
			Fx.burst("smoke", gates[randi() % 3].global_position + forward() * 0.6, forward(), 0.7)
	if stage == FIGHT:
		if act == "" and cool <= 0.0:
			var plan: Array = ORDER[mini(gone, 2)]
			_begin(plan[_step % plan.size()])
			_step += 1
		elif act != "":
			_doing(dt)
	elif cool <= 0.0 and Game.player.global_position.distance_to(global_position) > 7.0:
		# Nothing left to hide behind. It still tries.
		cool = 4.2
		_strike(randi() % 4, 0.0, 0)
	_move_arms(dt)
	_pose(dt)


func _begin(what: String) -> void:
	act = what
	t = 0.0
	_side = -_side
	match what:
		"strike":
			# The pen on your side of it.
			var x: float = to_local(Game.player.global_position).x
			var pair := [0, 1] if x > 0.0 else [2, 3]
			_strike(pair[randi() % 2], 0.0, 0)
			if gone > 0:
				_strike(pair[0] ^ 2, 0.9, 0)
		"line":
			_strike([0, 2][randi() % 2], 0.0, 1)
		"lines":
			_strike(1, 0.0, 3)
			_strike(3, 1.1, 3)
		"all":
			for i in 4:
				_strike([1, 0, 2, 3][i], i * 0.55, 0)
		"fan":
			Sfx.at("uninsurable_attack", centre(), 3.0, 1.1, 3.0)
		"beam":
			_beam_a = 0.0
			_beam_hit = 0.0
			Sfx.at("uninsurable_attack", centre(), 3.0, 1.0, 3.0)
		"vent":
			vent = 4.6
			Sfx.burst("steam_loop", 4.0, 2.0, centre(), 3.0)
			Sfx.at("settle", centre(), 3.0, 0.7, 3.0)


func _end(wait: float) -> void:
	act = ""
	cool = wait * (1.0 - 0.18 * gone)


func _at(s: float, dt: float) -> bool:
	return t >= s and t - dt < s


func _doing(dt: float) -> void:
	var p: Player = Game.player
	match act:
		"strike", "line":
			if t > 2.6:
				_end(0.7)
		"lines", "all":
			if t > 3.8:
				_end(0.8)
		"vent":
			if vent <= 0.0:
				_end(0.5)
		"stamps":
			var n := 6 + gone * 3
			for i in n:
				if _at(0.2 + i * 0.16, dt):
					var off := Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * (0.5 + (i % 4) * 1.5)
					_drop(p.global_position + p.velocity * Vector3(0.5, 0, 0.5) + off, 1.0)
			if t > 0.2 + n * 0.16 + 1.1:
				_end(0.6)
		"fan":
			var rounds := 3 + gone
			for r in rounds:
				if _at(0.7 + r * 0.62, dt):
					var from := rig.spot("eye") + forward() * 1.6
					var to := p.centre() - from
					var base := atan2(to.x, to.z)
					Sfx.at("uninsurable_fire", from, 2.0, 1.0, 2.0)
					Fx.flash(from, Color("ff3a2a"), 8.0, 12.0, 0.15)
					for i in 13:
						var a := base + deg_to_rad((i - 6 + (0.5 if r % 2 else 0.0)) * 9.0)
						var flat := Vector2(to.x, to.z).length()
						var d := Vector3(sin(a) * flat, to.y, cos(a) * flat).normalized()
						Projectile.launch(self, "ink", from, d * 14.0, 14.0, {"size": 0.3})
			if t > 0.7 + rounds * 0.62 + 0.4:
				_end(0.8)
		"beam":
			_sweep(dt)


func _strike(i: int, delay: float, line: int) -> void:
	var a: Dictionary = _arms[i]
	if a.s != 0:
		return
	a.s = 1
	a.t = -delay
	a.line = line


func _land(i: int) -> Vector3:
	return to_global(LAND[i]) + Vector3.UP * 0.03


func _lift(i: int) -> void:
	var a: Dictionary = _arms[i]
	if is_instance_valid(a.pen):
		pens.erase(a.pen)
		Game.level.extra_targets.erase(a.pen)
		a.pen.queue_free()
	a.pen = null
	if a.s in [2, 3]:
		a.s = 4
		a.t = 0.0


## 0 waiting, 1 raised, 2 falling, 3 stuck, 4 pulling out
func _move_arms(dt: float) -> void:
	for i in 4:
		var a: Dictionary = _arms[i]
		if a.s == 0:
			continue
		var before: float = a.t
		a.t += dt
		match a.s:
			1:
				if before <= 0.0 and a.t > 0.0:
					Hazard.mark(self, _land(i), 2.7, 0.95)
					Sfx.at("uninsurable_attack", rig.spot("nib_%d" % i), -2.0, 1.3, 2.0)
				if a.t > 0.82:
					a.s = 2
					a.t = 0.0
			2:
				if a.t > 0.13:
					a.s = 3
					a.t = 0.0
					_hit_floor(i, a.line)
			3:
				if a.t > (2.4 if gone < 2 else 1.8) or stage != FIGHT:
					_lift(i)
			4:
				_drop_pen(a)
				if a.t > 0.7:
					a.s = 0


func _drop_pen(a: Dictionary) -> void:
	if a.pen != null:
		if is_instance_valid(a.pen):
			pens.erase(a.pen)
			Game.level.extra_targets.erase(a.pen)
			a.pen.queue_free()
		a.pen = null


func _hit_floor(i: int, line: int) -> void:
	var at := _land(i)
	Sfx.at("stamp_execute", at, 6.0, 0.6, 3.0)
	Fx.jolt(at, 1.1, 34.0)
	Fx.burst("dust", at, Vector3.UP, 4.0)
	Fx.burst("inkmist", at + Vector3.UP * 0.5, Vector3.UP, 3.0)
	Fx.decal("ink_%d" % (randi() % 2), at, Vector3.UP, 4.5)
	var p: Player = Game.player
	if Vector2(p.global_position.x - at.x, p.global_position.z - at.z).length() < 2.6 and p.global_position.y < 2.5:
		p.hurt(32.0, {"by": self, "dir": (p.centre() - at).normalized(), "kind": "blast", "force": 12.0})
		p.velocity += forward() * 10.0
	Hazard.wave(self, at, 27.0, 18.0, 12.5 + gone * 1.5)
	if stage == FIGHT:
		var pen := Pen.new()
		pen.boss = self
		pen.arm = i
		pen.collision_layer = Combat.WORLD | Combat.ENEMY
		pen.collision_mask = 0
		pen.set_meta("kind", "metal")
		var cs := CollisionShape3D.new()
		var sh := CylinderShape3D.new()
		sh.radius = 0.55
		sh.height = 2.6
		cs.shape = sh
		cs.position.y = 1.3
		pen.add_child(cs)
		Game.level.add_child(pen)
		pen.global_position = at
		pens.append(pen)
		Game.level.extra_targets.append(pen)
		_arms[i].pen = pen
	for k in line:
		_write_line(at, (k - (line - 1) * 0.5) * 0.42)


## A line of red ink runs out across the floor, and then it comes due.
func _write_line(from: Vector3, off: float) -> void:
	var d: Vector3 = Game.player.global_position + Game.player.velocity * Vector3(0.4, 0, 0.4) - from
	var dir := Vector3(d.x, 0, d.z).normalized().rotated(Vector3.UP, off)
	for i in 17:
		var p := from + dir * (2.2 + i * 1.7)
		Game.level.after(i * 0.055, func() -> void:
			if not is_inside_tree():
				return
			var h := Combat.ray(self, p + Vector3.UP * 1.2, p + Vector3.DOWN * 1.5)
			if h.is_empty() or stage == DONE:
				return
			Hazard.mark(self, h.position, 1.35, 0.8)
			Game.level.after(0.8, func() -> void:
				if not is_inside_tree() or stage == DONE:
					return
				Fx.burst("fire" if i % 3 == 0 else "spark_red", h.position + Vector3.UP * 0.2, Vector3.UP, 1.3)
				Fx.burst("inkmist", h.position + Vector3.UP * 0.4, Vector3.UP, 1.2)
				if i % 3 == 0:
					Sfx.at("explosion", h.position, -8.0, 1.4)
				Combat.blast(self, h.position + Vector3.UP * 0.4, 1.7, 22.0, {"quiet": true, "skip": self})))


## The word itself, from a height.
func _drop(at: Vector3, secs: float) -> void:
	var h := Combat.ray(self, at + Vector3.UP * 2.0, at + Vector3.DOWN * 8.0)
	if h.is_empty():
		return
	var p: Vector3 = h.position
	Hazard.mark(self, p, 2.1, secs)
	Game.level.after(secs, func() -> void:
		if not is_inside_tree() or stage == DONE:
			return
		Fx.tracer(p + Vector3.UP * 13.0, p, Color("ff4a3a"), 0.35, 0.16)
		Fx.stamp_mark(p + Vector3.UP * 0.03, Vector3.UP, 2.6, false)
		Fx.jolt(p, 0.45, 14.0)
		Fx.burst("dust", p, Vector3.UP, 1.6)
		Sfx.at("stamp_execute", p, -1.0, 1.1, 1.5)
		Combat.blast(self, p + Vector3.UP * 0.4, 2.5, 24.0, {"quiet": true, "skip": self}))


## Underlining. Jump it, or put something solid in the way.
func _sweep(dt: float) -> void:
	var p: Player = Game.player
	var from := rig.spot("eye") + forward() * 0.6
	var flat := p.global_position - from
	var r := clampf(Vector2(flat.x, flat.z).length(), 7.0, 34.0)
	var mid := atan2(flat.x, flat.z)
	var turns := 1 if gone < 2 else 2
	var lead := 0.85
	var secs := 1.9
	if t > lead + secs * turns:
		_stop_beam()
		_end(0.7)
		return
	if t < lead:
		_beam_a = mid - _side * 0.95
	else:
		var n := int((t - lead) / secs)
		var dir := _side if n % 2 == 0 else -_side
		_beam_a += dir * 1.9 / secs * dt
	var to := from + Vector3(sin(_beam_a) * r, 0, cos(_beam_a) * r)
	to.y = 0.05
	var on := t >= lead
	var h := Combat.ray(self, from, from + (to - from) * 1.05, Combat.WORLD)
	if not h.is_empty():
		to = h.position
	_beam.visible = true
	var d := to - from
	var w := (0.10 + 0.03 * sin(Game.clock * 60.0)) if on else 0.015
	var y := d.normalized()
	var x := y.cross(Vector3.UP).normalized()
	_beam.global_transform = Transform3D(Basis(x * w, d, x.cross(y) * w), from + d * 0.5)
	_beam_light.visible = on
	_beam_light.global_position = to + Vector3.UP * 0.5
	if not on:
		return
	if _beam_loop == null:
		_beam_loop = Sfx.loop("beam_loop", _beam_light, 3.0, 2.0)
	if not _beam_loop.playing:
		_beam_loop.play()
	_beam_hit -= dt
	Fx.burst("spark_red", to, Vector3.UP, 0.7)
	if fmod(t, 0.09) < dt:
		Fx.decal("scorch", to, Vector3.UP, 1.1)
	if fmod(t, 0.28) < dt:
		Hazard.pool(self, to + Vector3.UP * 0.02, 0.9, 2.6, 14.0)
	var q := Geometry3D.get_closest_point_to_segment(p.centre(), from, to)
	var near := p.centre().distance_to(q) < 0.75 or (Vector2(p.global_position.x - to.x, p.global_position.z - to.z).length() < 1.0 and p.global_position.y < 0.7)
	if near and _beam_hit <= 0.0:
		_beam_hit = 0.5
		p.hurt(24.0, {"by": self, "dir": d.normalized(), "kind": "burn", "force": 3.0})


func _stop_beam() -> void:
	_beam.visible = false
	_beam_light.visible = false
	if _beam_loop:
		_beam_loop.stop()


func _exit_tree() -> void:
	if stage != DONE:
		stage = ASLEEP


# ------------------------------------------------------------------ how it looks doing it

func _pose(dt: float) -> void:
	var c := Game.clock
	var wild := 1.0 if stage == PAGE else 0.0
	var alive := 0.0 if stage in [ASLEEP, DONE] else 1.0
	_spin += dt * (0.25 + alive * (0.5 + gone * 0.7 + (2.5 if act in ["fan", "beam"] else 0.0)))
	for i in 3:
		rig.set_now("ring_%d" % i, 0, 0, _spin * [1.0, -1.6, 2.3][i])
	rig.set_now("roll_l", _spin * 1.4)
	rig.set_now("roll_r", _spin * 1.4)
	for i in 4:
		var a: Dictionary = _arms[i]
		var s := 1.0 if i < 2 else -1.0
		var down := [Vector3(80, -60, -42), Vector3(70, -48, -28)][i % 2] as Vector3
		var arm := Vector3(-8 + 7 * sin(c * 0.7 + i * 1.7), 6 * sin(c * 0.9 + i), 0)
		match int(a.s):
			1:
				arm = Vector3(-30, 18, 10) if a.t > 0.0 else arm
			2, 3:
				arm = down
				if a.s == 3:
					arm.x += 1.2 * sin(c * 40.0) * clampf(1.0 - a.t, 0.0, 1.0)
			4:
				arm = Vector3(20, -20, 0)
		if stage == DONE:
			arm = Vector3(38 + i, 30, 14)
		elif wild > 0.0 and a.s == 0:
			arm = Vector3(-34 + 9 * sin(c * 5.0 + i * 2.0), 22 + 8 * sin(c * 6.0 + i), 0)
		elif vent > 0.0 and a.s == 0:
			arm = Vector3(22 + 3 * sin(c * 9.0 + i), 26, 10)
		rig.turn("arm_%d" % i, deg_to_rad(arm.x), deg_to_rad(3.0 * s * sin(c * 0.5 + i)) if a.s == 0 else 0.0)
		rig.turn("fore_%d" % i, deg_to_rad(arm.y))
		rig.turn("pen_%d" % i, deg_to_rad(arm.z))
	var fast := false
	for a: Dictionary in _arms:
		fast = fast or a.s == 2
	rig.rate = 26.0 if fast else (2.0 if stage == DONE else 9.0)
	# The gates stand ajar while it catches its breath.
	var k := 1.0 if vent > 0.0 else 0.0
	var shake := 0.03 * sin(c * 47.0) * k
	if rig.parts.has("gate_0"):
		rig.turn("gate_0", 0, 0.5 * k + shake)
	if rig.parts.has("gate_1"):
		rig.turn("gate_1", 0, -0.5 * k - shake)
	if rig.parts.has("gate_2"):
		rig.turn("gate_2", -0.35 * k + shake)
	var heat := 0.6 + 0.5 * gone + 1.4 * k + 0.4 * sin(c * (2.0 + gone * 2.0))
	if stage == DONE:
		heat = 0.1
	rig.part_param("core", "power", heat)
	rig.part_param("eye", "power", heat * (2.2 if act == "beam" else 1.2))
	rig.part_param("page", "power", 1.0 + (1.6 + sin(c * 5.0)) * wild)
	_glow.light_energy = 3.0 * heat + _hit * 2.0
	if stage == PAGE:
		_glow.light_color = Color("ffe2b8")
		_glow.position = Vector3(0, 2.6, 2.2)
	if _hit <= 0.05:
		for g in gates:
			if rig.parts.has(g.part):
				rig.part_param(g.part, "hit_flash", 0.0)
	rig.apply(dt)
