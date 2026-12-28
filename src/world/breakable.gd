class_name Breakable
extends StaticBody3D
## Anything in a room that gives way: glass, furniture, columns, shelves, whatever hangs on the walls.
##
## Level.prop() uses one of these for every prop named in TABLE, and Builder for window panes and pillars.
## What is broken stays broken: each step is kept in the checkpoint under the thing's own place in the room,
## so a chapter can gain or lose furniture without upsetting old saves.

## hp: a staple does 14, the stamp 38, a close riveter shot about 130, a canister 125 at its centre.
## ends: how it finishes.
##   "gone"   in pieces, and out of the way. Paper leaves a litter you can walk over
##   "bare"   what is on it falls out and the frame stands: shots and looks pass, bodies do not
##   "worn"   pieces come off and a smaller thing is left standing
##   "falls"  off the wall in one piece
##   "crash"  down from the ceiling onto whoever is under it
## light: shots go on through it, and people walk through it, as they always could
## firm: bits come off, but what you bump into and hide behind stays as it was
## fits: how big what is left is at each step, [wide, high, deep], where the model spreads out too far to go by
## shell: firm, but with its panels gone things roll off it and not off thin air: boxes stood on each other, [wide, high, deep, x, z]
## keeps: nothing happens to it while there is something to pick up or read anywhere inside it
## boom: goes up, [how far, how hard], and leaves a fire
## puff: how much bigger than usual its cloud is. sound: one more noise it makes
const TABLE := {
	"desk": {"hp": 70, "kind": "wood"},
	"cubicle_desk": {"hp": 70, "kind": "metal", "fx": ["splinter", "paper"]},
	"reading_table": {"hp": 90, "kind": "wood", "fx": ["splinter", "paper"], "glass": true},
	"coffee_table": {"hp": 40, "kind": "wood", "fx": ["splinter", "paper"]},
	"office_chair": {"hp": 24, "kind": "soft", "light": true},
	"armchair": {"hp": 60, "kind": "soft"},
	"sofa": {"hp": 90, "kind": "soft"},
	"cubicle_wall": {"hp": 45, "kind": "soft", "fx": ["dust"]},
	"filing_cabinet": {"hp": 90, "kind": "metal", "fx": ["paper_big", "spark"]},
	"credenza": {"hp": 90, "kind": "wood", "glass": true},
	"crate_stack": {"hp": 80, "kind": "wood", "fx": ["splinter", "paper"]},
	"crate_files": {"hp": 45, "kind": "paper", "fx": ["paper_big"]},
	"copier": {"hp": 90, "kind": "metal", "fx": ["paper_big", "spark_cyan"], "glass": true},
	"vending_machine": {"hp": 110, "kind": "metal", "fx": ["spark_cyan", "spark"], "glass": true},
	"microfiche_reader": {"hp": 50, "kind": "metal", "fx": ["spark_cyan", "paper"], "glass": true},
	"trophy_case": {"hp": 40, "kind": "wood", "glass": true},
	"coffee_station": {"hp": 80, "kind": "wood", "fx": ["splinter", "spark"], "glass": true},
	"water_cooler": {"hp": 35, "kind": "metal", "fx": ["paper"], "glass": true},
	"potted_plant": {"hp": 24, "kind": "soft", "fx": ["dust", "splinter"]},
	"mail_sack": {"hp": 40, "kind": "soft", "fx": ["paper_big"]},
	"mail_cart": {"hp": 50, "kind": "metal", "fx": ["paper_big", "spark"]},
	"step_cart": {"hp": 50, "kind": "metal", "fx": ["paper", "spark"]},
	"queue_barrier": {"hp": 20, "kind": "metal", "fx": ["spark"]},
	"trash_bin": {"hp": 20, "kind": "metal", "fx": ["paper"]},
	"pallet": {"hp": 40, "kind": "wood"},
	"globe_bar": {"hp": 50, "kind": "wood", "glass": true},
	"floor_lamp_brass": {"hp": 20, "kind": "metal", "fx": ["spark"], "glass": true, "lit": true},
	"work_lamp": {"hp": 20, "kind": "metal", "fx": ["spark"], "glass": true, "light": true, "lit": true},
	"desk_lamp": {"hp": 8, "kind": "metal", "fx": ["spark"], "glass": true, "light": true, "lit": true},
	"desk_clutter_a": {"hp": 10, "kind": "metal", "fx": ["paper", "spark_cyan"], "light": true},
	"desk_clutter_b": {"hp": 10, "kind": "metal", "fx": ["paper", "spark"], "light": true},
	"desk_clutter_c": {"hp": 10, "kind": "metal", "fx": ["paper", "spark_cyan"], "light": true},
	"archive_shelf": {"hp": 80, "kind": "paper", "fx": ["paper_big"], "ends": "bare", "left": ["props/archive_shelf_empty"]},
	"pallet_racking": {"hp": 130, "kind": "metal", "fx": ["paper", "spark"], "ends": "bare", "left": ["wreck/pallet_racking"]},
	"pigeonholes": {"hp": 70, "kind": "wood", "fx": ["paper_big", "splinter"], "ends": "worn", "left": ["wreck/pigeonholes"]},
	"card_catalogue": {"hp": 90, "kind": "wood", "fx": ["paper_big", "splinter"], "ends": "worn", "left": ["wreck/card_catalogue"]},
	"paper_column": {"hp": 120, "kind": "paper", "fx": ["paper_big"], "ends": "worn", "left": ["wreck/paper_column"]},
	"marble_column": {"hp": 190, "kind": "stone", "fx": ["chips", "dust"], "ends": "worn", "left": ["wreck/marble_column_1", "wreck/marble_column_2"], "core": [0.56, 0.3]},
	"ledger_pylon": {"hp": 170, "kind": "stone", "fx": ["chips", "paper_big"], "ends": "worn", "left": ["wreck/ledger_pylon_1", "wreck/ledger_pylon_2"], "fits": [[0.62, 4.0, 0.62], [0.84, 1.45, 0.84]], "foot": 1.24},
	"paper_roll_giant": {"hp": 150, "kind": "paper", "fx": ["paper_big", "paper_big"], "ends": "worn", "left": ["wreck/paper_roll_giant_1", "wreck/paper_roll_giant_2"], "fits": [[2.2, 1.86, 1.9], [2.4, 0.72, 0.8]]},
	"paper_stalagmite": {"hp": 70, "kind": "paper", "fx": ["paper_big"], "ends": "worn", "left": ["wreck/paper_stalagmite"], "fits": [[1.3, 0.6, 1.3]]},
	"calculator_engine": {"hp": 170, "kind": "metal", "fx": ["spark", "paper_big", "spark_cyan"], "ends": "worn", "left": ["wreck/calculator_engine"], "fits": [[4.1, 1.05, 2.1, 0.0, 0.1]], "sound": "table_split"},
	"organ_pipes": {"hp": 140, "kind": "metal", "fx": ["dust", "spark"], "ends": "worn", "left": ["wreck/organ_pipes"], "fits": [[6.0, 1.9, 1.3, 0.0, 0.65]], "sound": "collapse"},
	"reception_counter": {"hp": 130, "kind": "wood", "fx": ["splinter", "paper"], "ends": "worn", "left": ["wreck/reception_counter_1", "wreck/reception_counter_2"], "keeps": true, "glass": true},
	"tube_station": {"hp": 40, "kind": "metal", "fx": ["paper", "spark"], "ends": "worn", "left": ["wreck/tube_station"], "firm": true, "keeps": true, "glass": true},
	"car_sedan_wreck": {"hp": 90, "kind": "metal", "fx": ["spark"], "ends": "worn", "left": ["wreck/car_sedan_wreck"], "firm": true, "shell": [[1.8, 0.95, 4.0, 0.0, -0.35], [1.3, 0.45, 1.7, 0.0, -0.35]], "glass": true},
	"car_hatch_wreck": {"hp": 90, "kind": "metal", "fx": ["spark"], "ends": "worn", "left": ["wreck/car_hatch_wreck"], "firm": true, "shell": [[1.8, 0.95, 3.8, 0.0, 0.0], [1.3, 0.25, 1.9, 0.0, -0.55]], "glass": true},
	"car_wagon_wreck": {"hp": 90, "kind": "metal", "fx": ["spark"], "ends": "worn", "left": ["wreck/car_wagon_wreck"], "firm": true, "shell": [[1.8, 0.95, 4.6, 0.0, 0.0], [1.3, 0.5, 2.6, 0.0, -0.8]], "glass": true},
	"car_half": {"hp": 90, "kind": "metal", "fx": ["spark"], "ends": "worn", "left": ["wreck/car_half"], "firm": true, "shell": [[1.8, 0.95, 2.2, 0.0, 0.0], [1.3, 0.45, 1.0, 0.0, 0.6]], "glass": true},
	"generator": {"hp": 80, "kind": "metal", "fx": ["spark_cyan", "spark", "smoke"], "ends": "worn", "left": ["wreck/generator"], "firm": true, "sound": "power_down"},
	"drum_cluster": {"hp": 45, "kind": "metal", "fx": [], "boom": [4.2, 90.0]},
	"fire_extinguisher": {"hp": 12, "kind": "metal", "fx": ["dust", "dust", "smoke"], "light": true, "puff": 2.6, "sound": "valve"},
	"exit_sign": {"hp": 10, "kind": "metal", "fx": ["spark"], "light": true, "glass": true},
	"paper_pile_a": {"hp": 12, "kind": "paper", "fx": ["paper"], "left": ["wreck/paper_pile_a"], "light": true},
	"paper_pile_b": {"hp": 20, "kind": "paper", "fx": ["paper_big"], "left": ["wreck/paper_pile_b"], "light": true},
	"paper_pile_c": {"hp": 30, "kind": "paper", "fx": ["paper_big"], "left": ["wreck/paper_pile_c"], "light": true},
	"paper_drift": {"hp": 40, "kind": "paper", "fx": ["paper_big", "paper_big"], "left": ["wreck/paper_drift"]},
	"portrait_frame": {"hp": 16, "kind": "wood", "ends": "falls", "light": true},
	"framed_award": {"hp": 8, "kind": "wood", "ends": "falls", "light": true},
	"notice_board": {"hp": 12, "kind": "paper", "ends": "falls", "light": true},
	"wall_clock": {"hp": 8, "kind": "glass", "ends": "falls", "light": true, "glass": true},
	"chandelier": {"hp": 26, "kind": "metal", "ends": "crash", "light": true, "glass": true, "lit": true},
	# Made by Builder and Lamp.
	"pane": {"hp": 8, "kind": "glass", "glass": true, "thin": true},
	"pillar": {"hp": 190, "kind": "stone", "fx": ["chips", "dust"], "ends": "worn", "left": ["", ""]},
	"fitting": {"hp": 8, "kind": "glass", "glass": true, "light": true},
}

## Where to find the pieces, for things that share them.
const FOLDER := "broken/"
const KEEP := 13.0  ## seconds before the pieces fade
const LOUD := {"wood": "debris", "metal": "gate_break", "stone": "collapse", "paper": "debris", "soft": "debris", "glass": "glass_break"}

var id := ""
var what := ""
var def := {}
var hp := 1.0
var stage := 0
var gone := false  ## there is nothing more to break
var due := false  ## it has had enough, and goes in the next tick or two
var need := ""  ## cannot be hurt until this has happened
var box := AABB()  ## what it fills, in its own space
var there := true  ## some things only turn up later
var in_room := ""
var riders: Array = []  ## stands on this, so it goes too
var pinned := false  ## something heavy and unbreakable stands on it
var marks: Array = []  ## written on it, or sounding from it: gone when it first gives
var on_break := Callable()  ## for things that are more than a model: called with (stage, instant)

var _model: Node3D
var shape: CollisionShape3D
var _foot: CollisionShape3D
var _counter_shell: Level.MovementShell


static func can(name: String) -> bool:
	return TABLE.has(name)


func setup(name: String, model: Node3D, room: String) -> void:
	what = name
	def = TABLE[name]
	hp = def.hp
	_model = model
	in_room = room
	collision_mask = 0
	set_meta("kind", def.kind)
	collision_layer = _layer()


## Something the table calls solid, put where people always could walk through it.
func lighten() -> void:
	def = def.duplicate()
	def["light"] = true
	collision_layer = _layer()


## Something the table has standing on the floor, hung from the ceiling.
## opt: lands [x, z, facing, tilt, roll] where it will be lying afterwards, chain [from, to] how high up you can shoot what holds it
func hang(opt: Dictionary) -> void:
	def = def.duplicate()
	def.merge({"ends": "crash", "lands": opt.lands, "hp": opt.get("hp", 70)}, true)
	def.erase("firm")
	hp = def.hp
	var c := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = Vector3(0.5, opt.chain[1] - opt.chain[0], 0.5)
	c.shape = sh
	add_child(c)
	var at := _model.position
	c.transform = Transform3D(_model.basis.inverse(), _model.basis.inverse() * Vector3(0, (opt.chain[0] + opt.chain[1]) * 0.5 - at.y, 0))
	collision_layer = _layer()


## Where a hanging thing ends up.
func landing() -> Transform3D:
	var q: Array = def.lands
	var turn := Basis.from_euler(Vector3(deg_to_rad(q[3]), deg_to_rad(q[2]), deg_to_rad(q[4])))
	return Transform3D(turn, Vector3(q[0], Game.level.b.rooms[in_room].y + 0.05, q[1]))


## Every model it can turn into or come apart as.
func parts() -> Array:
	var out: Array = (def.get("left", []) as Array).filter(func(q: String) -> bool: return q != "")
	for q: String in [FOLDER + what, FOLDER + what + "_2"]:
		if Mats.has(q):
			out.append(q)
	if ends() in ["falls", "crash"]:
		out.append("props/" + what)
	return out


func _layer() -> int:
	if not there or gone and ends() in ["gone", "falls", "crash"]:
		return 0
	if gone and ends() == "bare":
		return Combat.FENCE
	return Combat.SOFT if def.get("light", false) else Combat.WORLD


func ends() -> String:
	return def.get("ends", "gone")


## Bounced light is worked out once and does not look again, so what may go altogether must never have been in its way:
## its shadow would stay on the floor. Columns and shelves keep standing, more or less, and stay in.
func clear_of_light() -> void:
	if ends() == "bare" or def.has("core") or def.get("firm", false):
		return
	for mi: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
		mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC


## Shots and flying things carry on through it.
func lets_through() -> bool:
	return def.get("light", false) or def.get("thin", false)


## Turned on and off by the story.
func shown(yes: bool) -> void:
	there = yes
	collision_layer = _layer()
	if _counter_shell:
		_counter_shell.collision_layer = Combat.FENCE if yes else 0


func whole_box() -> AABB:
	return global_transform * box


func centre() -> Vector3:
	return global_transform * box.get_center()


## The nearest point of it to somewhere.
func nearest(p: Vector3) -> Vector3:
	var q := global_transform.affine_inverse() * p
	return global_transform * q.clamp(box.position, box.end)


## Somebody still has to pick up, read or answer what is lying on it.
func held() -> bool:
	if pinned or (need != "" and not Game.level.done(need)):
		return true
	if not _minds():
		return false
	var top := _on_it()
	for u: Variant in Game.level.usables + Game.level.pickups:
		if is_instance_valid(u) and top.has_point(u.global_position) and not _dealt_with(u):
			return true
	return false


## A telephone goes when the desk goes. A page that has been read can stay where it is, on a thing that does not move.
func _dealt_with(u: Node3D) -> bool:
	return u is Phone and u.used or u is Paper and def.get("firm", false) and Game.level._taken.has(u.id)


func _minds() -> bool:
	return def.get("keeps", false) or (ends() == "gone" and not lets_through())


## Where something would be, if it were lying on it.
func _on_it() -> AABB:
	var b := whole_box()
	if def.get("keeps", false):
		return b.grow(0.12)
	return AABB(Vector3(b.position.x - 0.1, b.end.y - 0.35, b.position.z - 0.1), Vector3(b.size.x + 0.2, 0.85, b.size.z + 0.2))


## A telephone that has said what it had to say goes the way of the desk.
func _hang_up(top: AABB, info: Dictionary, instant: bool) -> void:
	for u: Variant in Game.level.usables:
		if u is Phone and u.used and u.visible and top.has_point(u.global_position):
			u.visible = false
			if not instant:
				var n := Mats.model("props/desk_phone", "local")
				Fx.hold(n, u.global_transform)
				Fx.chunk(n, info.get("dir", Vector3.UP) + Vector3.UP * 1.5, 2.0, KEEP)


func hurt(amount: float, info: Dictionary) -> void:
	if gone or due or not there:
		return
	if info.get("kind", "") in ["bullet", "beam"] and info.has("pos"):
		Fx.impact(info.pos, info.get("normal", Vector3.UP), def.kind, amount > 60.0)
	if amount <= 0.0 or held():
		return
	hp -= amount
	if hp <= 0.0:
		Game.level.smash(self, info)


## One step further. The level calls this, a couple of things at a time.
func give(info: Dictionary, instant := false) -> void:
	due = false
	if gone:
		return
	var at := whole_box()
	if _minds():
		_hang_up(_on_it(), info, instant)
	stage += 1
	var left: Array = def.get("left", [])
	gone = stage >= maxi(left.size(), 1)
	hp = def.hp
	Game.level._dead[id if stage == 1 else "%s+%d" % [id, stage]] = true
	if on_break.is_valid():
		on_break.call(stage, instant)
	elif left.is_empty() or ends() == "crash":
		_model.visible = false
		_model.set_meta("gone", true)
		PropInstancer.set_node_visible(_model, false)
	else:
		_swap(left[stage - 1])
	collision_layer = _layer()
	if ends() != "bare" and not lets_through() and not def.get("firm", false):
		if gone and collision_layer == 0:
			remove_from_group("navmesh")
		if not Game.is_web():
			Game.level.ground_changed()
	for m: Variant in marks:
		if is_instance_valid(m):
			m.queue_free()
	marks.clear()
	if instant:
		if def.has("lands"):
			Game.level.set_down(self)
		return
	var dir: Vector3 = info.get("dir", Vector3.UP)
	match ends():
		"falls":
			_fall(dir)
		"crash":
			Crash.drop(self, info.get("by"))
		_:
			_scatter(at, dir, info.get("kind", "") == "blast")
	_noise(at, info)
	if gone and ends() == "gone":
		_let_go(at, info)
	if def.has("boom"):
		var by: Variant = info.get("by")
		Combat.blast(by if is_instance_valid(by) else null, at.get_center(), def.boom[0], def.boom[1])
		Hazard.pool(null, Vector3(at.get_center().x, maxf(at.position.y, Game.level.wet.get(in_room, -100.0)), at.get_center().z), 1.7, 6.5, 14.0)
	if def.get("lit", false):
		for l: Lamp in Game.level.lamps.get(in_room, []):
			var d := l.global_position - centre()
			if l.shell == null and Vector2(d.x, d.z).length() < 1.1 and absf(d.y) < 3.2:
				l.damage(0.3)


## Put a different model where the old one was.
func _swap(path: String) -> void:
	var layers: int = Game.level.b.rooms[in_room].layer if PropInstancer.has_instanced_mesh(_model) and Game.level and Game.level.b.rooms.has(in_room) else 1
	PropInstancer.set_node_visible(_model, false)
	for mi: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
		if mi.visible:
			layers = mi.layers
		mi.visible = false
	var n := Mats.model(path, "")
	_model.add_child(n)
	Level.fit(n, layers)
	if def.has("core"):
		var b := Level.bounds(n)
		var w: float = def.core[stage - 1]
		resize(AABB(Vector3(-w * 0.5, b.position.y, -w * 0.5), Vector3(w, b.size.y, w)), b.size.x)
	elif def.has("fits"):
		var f: Array = def.fits[stage - 1] + [0.0, 0.0]
		resize(AABB(Vector3(f[3] - f[0] * 0.5, Level.bounds(n).position.y, f[4] - f[2] * 0.5), Vector3(f[0], f[1], f[2])), def.get("foot", 0.0))
	elif def.has("shell"):
		if shape:
			shape.queue_free()
		shape = shell(self)
	elif ends() == "worn" and not def.get("firm", false):
		if shape == null:
			for c in get_children():
				c.queue_free()
			Game.level.mesh_shapes(self, n)
			if _counter_shell:
				# The old shell was queued with the old mesh shapes above.
				build_counter_shell()
		resize(Level.bounds(n))


## Seven panels on the same arc as reception_counter in art/props_office.py.
## The desktop is lower behind the lip. The two wrecks lose the centre first,
## then leave only the low ends. FENCE never participates in combat rays.
func build_counter_shell() -> void:
	_counter_shell = Level.MovementShell.new()
	_counter_shell.collision_layer = Combat.FENCE if there else 0
	add_child(_counter_shell)
	var arc := deg_to_rad(38.2 * 2.0 / 7.0)
	for i in range(-3, 4):
		var turn := Basis(Vector3.UP, i * arc)
		var middle := absi(i) <= 1
		var top := 1.112
		if stage == 1 and middle:
			top = 0.62
		elif stage >= 2:
			top = 0.10 if middle else 0.44
		_counter_panel(turn, arc, 2.4, 3.2, minf(top, 0.745))
		if top > 0.745:
			_counter_panel(turn, arc, 2.9, 3.34, top)


func _counter_panel(turn: Basis, arc: float, inner: float, outer: float, height: float) -> void:
	var size := Vector3(2.0 * outer * sin(arc * 0.5), height, outer - inner)
	var pos := Vector3(0.0, height * 0.5, -2.52) + turn.z * ((inner + outer) * 0.5)
	_counter_shell.panel(size, pos, turn)


## Boxes for a car without its bonnet. Gives the lowest.
func shell(to: StaticBody3D) -> CollisionShape3D:
	var low: CollisionShape3D
	var y := 0.0
	for q: Array in def.shell:
		var c := CollisionShape3D.new()
		var sh := BoxShape3D.new()
		sh.size = Vector3(q[0], q[1], q[2])
		c.shape = sh
		c.position = Vector3(q[3], y + q[1] * 0.5, q[4])
		to.add_child(c)
		y += q[1]
		low = low if low else c
	return low


## For things made on the spot: what it fills, and something to hit.
func fill(b: AABB) -> void:
	box = b
	shape = CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = b.size
	shape.shape = sh
	shape.position = b.get_center()
	add_child(shape)


## Shrinks what you bump into and hide behind. foot: how wide the stump round the bottom still is.
func resize(b: AABB, foot := 0.0) -> void:
	box = b
	if shape:
		var sh := BoxShape3D.new()
		sh.size = b.size.max(Vector3.ONE * 0.05)
		shape.shape = sh
		shape.position = b.get_center()
	if foot > 0.0 and _foot == null:
		_foot = CollisionShape3D.new()
		var sh := BoxShape3D.new()
		sh.size = Vector3(foot, 0.4, foot)
		_foot.shape = sh
		_foot.position = Vector3(0, b.position.y + 0.2, 0)
		add_child(_foot)


# ------------------------------------------------------------------ how it looks and sounds

func _scatter(at: AABB, dir: Vector3, hard: bool) -> void:
	var path := FOLDER + what
	if stage > 1 and Mats.has(path + "_%d" % stage):
		path += "_%d" % stage
	if not Mats.has(path):
		return
	var d := Mats.model(path, "local")
	Fx.throw(d, _model.global_transform, at.get_center(), dir, 5.5 if hard else 3.0, KEEP)


## Comes off the wall in one piece.
func _fall(dir: Vector3) -> void:
	var n := Mats.model("props/" + what, "local")
	var xf := _model.global_transform
	Fx.hold(n, xf)
	Fx.chunk(n, xf.basis.z.normalized() * 1.1 + dir * 0.5, 0.8, KEEP)
	var h := maxf(centre().y - Game.level.b.rooms[in_room].y, 0.2)
	var c := centre()
	Game.level.after(sqrt(2.0 * h / 22.0), func() -> void: Sfx.at("impact_wood", c - Vector3.UP * h, 2.0, 0.7))


func _noise(at: AABB, info: Dictionary) -> void:
	var c := at.get_center()
	var size := clampf(at.size.length() * 0.45, 0.5, 2.2)
	var dir: Vector3 = (Vector3.UP + info.get("dir", Vector3.UP) * 0.6).normalized()
	if def.get("thin", false):
		Fx.shatter(global_transform * Transform3D(Basis(), box.get_center()), Vector2(box.size.x, box.size.y), info.get("dir", global_basis.z))
	else:
		var fx: Array = def.get("fx", ["splinter"] if def.kind == "wood" else ["dust"])
		for f: String in fx:
			Fx.burst(f, c, dir, clampf(size, 0.6, 1.8) * def.get("puff", 1.0))
			if at.size.y > 2.4:
				Fx.burst(f, c + Vector3.UP * at.size.y * 0.28, dir, clampf(size, 0.6, 1.8))
		if at.size.length() > 1.2:
			Fx.burst("dust", c - Vector3.UP * at.size.y * 0.3, Vector3.UP, size)
		if def.get("glass", false):
			Fx.burst("glass", c, dir, clampf(size, 0.4, 1.0))
	if def.get("glass", false):
		Sfx.at("glass_break", c, 0.0 if def.get("thin", false) else -5.0, 1.0, 1.2)
	if def.kind != "glass":
		var big := clampf(at.size.length() / 3.0, 0.0, 1.0)
		Sfx.at(LOUD[def.kind], c, -9.0 + 7.0 * big, 1.35 - 0.35 * big, 1.1)
	if def.has("sound"):
		Sfx.at(def.sound, c, 0.0, 1.0, 1.3)
	if at.size.length() > 1.6:
		Fx.jolt(c, 0.12 if def.kind != "stone" else 0.4, 10.0)
	if info.get("by") == Game.player:
		Game.level.noise(c, 10.0)


## Nothing holds up what was resting here any more.
func _let_go(at: AABB, info: Dictionary) -> void:
	for r: Variant in riders:
		if not is_instance_valid(r):
			continue
		if r is Breakable:
			if not r.gone and r.there:
				Game.level.smash(r, info)
		elif (r as Node3D).visible:
			var n := Mats.model("props/" + str(r.get_meta("prop")), "local")
			Fx.hold(n, r.global_transform)
			Fx.chunk(n, info.get("dir", Vector3.UP) + Vector3.UP, 1.0, KEEP)
			r.visible = false
			r.set_meta("gone", true)
			PropInstancer.set_node_visible(r, false)
	var over := at.grow(0.3)
	over.size.y += 1.6
	for e: Enemy in Game.level.enemies:
		if is_instance_valid(e) and over.has_point(e.global_position):
			e.velocity.y = minf(e.velocity.y, -0.8)  # asleep on top of it: they would hang there
	Fx.stir(over)


## What a checkpoint remembers. No noise, no pieces.
func recall(dead: Dictionary) -> void:
	var n := maxi((def.get("left", []) as Array).size(), 1)
	for i in n:
		if not gone and dead.has(id if i == 0 else "%s+%d" % [id, i + 1]):
			give({}, true)
	if gone and ends() == "gone":
		for r: Variant in riders:
			if not r is Breakable and is_instance_valid(r):
				r.visible = false
				r.set_meta("gone", true)
				PropInstancer.set_node_visible(r, false)


## The same thing stood somewhere else before or after something happened: if one is broken so is the other.
func vanish() -> void:
	if not gone:
		give({}, true)
