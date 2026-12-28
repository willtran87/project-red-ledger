extends Level
## III. Records Retention. The archive. The shelves run on rails, and somebody else has the controls.
## Everything here leads to one file.

const LAMP := Color("ffd9a0")
const GREEN := Color("bfe8c8")
const UNIT := 3.2  ## one bay of shelving


func _enter_tree() -> void:
	if Game.is_web():
		JavaScriptBridge.eval("window.__rlArchiveBindings?.(true)")
		tree_exiting.connect(_restore_bindings, CONNECT_ONE_SHOT)


func _restore_bindings() -> void:
	JavaScriptBridge.eval("window.__rlArchiveBindings?.(false)")


func plan() -> void:
	look = {"fog": 0.014, "fog_color": Color("d8ccb0"), "ambient": Color("b5a98c"), "ambient_energy": 0.3, "exposure": 1.5, "fill_color": Color("cfc4a8"), "fill": 0.17}
	b.room("lift", [-4, -2, 0, 2], 0, 4.6, "service", {"bare": true})
	b.room("desk", [0, -9, 16, 9], 0, 4.6, "archive", {"floor": "tile_green", "wall": "drywall_grey"})
	b.room("index", [3, -17, 13, -9], 0, 3.4, "archive")
	b.room("stacks", [16, -24, 56, 24], 0, 6.8, "archive")
	b.room("fiche", [26, -38, 46, -24], 0, 4.2, "archive", {"wall": "concrete"})
	b.room("evidence", [26, 24, 46, 38], 0, 4.2, "archive", {"wall": "concrete"})
	b.room("reading", [[56, -6], [63, -13], [73, -13], [80, -6], [80, 6], [73, 13], [63, 13], [56, 6]], 0, 9.5, "archive", {"floor": "marble_black"})
	b.room("nook", [63, 13, 73, 19], 0, 3.0, "archive")
	b.room("file", [80, -5, 90, 5], 0, 3.0, "office", {"stripe": ""})
	b.room("up", [90, -2, 94, 2], 0, 3.6, "exec", {"bare": true})

	set_meta("d", {
		"in": b.door("lift", "desk", Vector2(0, 0), 2.6, 2.8, {"frame": "paint_yellow"}),
		"index": b.door("desk", "index", Vector2(5, -9), 1.6, 2.2),
		"stacks": b.door("desk", "stacks", Vector2(16, 0), 2.4, 2.6),
		"fiche": b.door("stacks", "fiche", Vector2(36, -24), 2.4, 2.6),
		"evidence": b.door("stacks", "evidence", Vector2(36, 24), 2.4, 2.6),
		"reading": b.door("stacks", "reading", Vector2(56, 0), 2.6, 2.8),
		"nook": b.door("reading", "nook", Vector2(68, 13), 2.2, 2.4, {"casing": 0.0, "frame": "paper_stack"}),
		"file": b.door("reading", "file", Vector2(80, 0), 1.6, 2.4),
		"up": b.door("file", "up", Vector2(90, 0), 2.0, 2.5, {"frame": "brass"}),
	})
	b.window("desk", "stacks", Vector2(16, -5.4), 3.6, 1.6, 1.0, {"glass": "glass_dirty"})
	b.window("desk", "stacks", Vector2(16, 5.4), 3.6, 1.6, 1.0, {"glass": "glass_dirty"})

	# A gallery round the reading room, with the light coming down the middle.
	for q: Array in [[63.4, -12.8, 72.6, -10.6, -10.6], [63.4, 10.6, 72.6, 12.8, 10.6]]:
		b.catwalk("reading", [q[0], q[1], q[2], q[3]], 3.4, "e")
		b.rail("reading", Vector3(65.8, 3.4, q[4]), Vector3(72.6, 3.4, q[4]), "brass")
	b.stairs("reading", Vector3(62.2, 0, -5.4), Vector3(64.6, 3.4, -10.7), 1.8, "steel_dark", "brass", "brass")
	b.stairs("reading", Vector3(62.2, 0, 5.4), Vector3(64.6, 3.4, 10.7), 1.8, "steel_dark", "brass", "brass")
	for x: float in [65.0, 71.0]:
		for z: float in [-10.7, 10.7]:
			b.block("reading", [x - 0.12, z - 0.12, x + 0.12, z + 0.12], 0, 3.3, "brass_dark")
	# Piers, so the long rows run from wall to wall.
	for z: float in [-6.0, 6.0]:
		b.block("stacks", [53.9, z - 0.8, 55.9, z + 0.8], 0, 6.8, "concrete")
	# Tracks in the ceiling that the big lamps hang from.
	for z: float in [-15.0, 0.0, 15.0]:
		b.block("stacks", [16.2, z - 0.1, 55.8, z + 0.1], 6.3, 6.5, "steel_dark")

	start_pos = Vector3(-1.8, 0.05, 0)
	start_yaw = deg_to_rad(-90)
	music_id = "ch3"
	objective = "Find the way up"


## A run of shelving, two bays deep, from x0. Every so often one is empty.
func _bank(room: String, x0: float, z: float, n: int) -> void:
	for i in n:
		for s: float in [-1.0, 1.0]:
			var k := (int(x0) * 7 + i * 5 + int(z) * 3 + int(s)) % 9
			prop(room, "archive_shelf_empty" if k == 4 else "archive_shelf", x0 + UNIT * (i + 0.5), z + s * 0.38, 0.0 if s > 0 else 180.0)


## The same, on wheels.
func _shelf(id: String, x: float, z: float) -> Mover:
	var m := mover(id, "stacks", x, z)
	m.sound = "shelf_move_loop"
	m.stop_sound = "shelf_stop"
	var bays := []
	for i in 2:
		for s: float in [-1.0, 1.0]:
			bays.append(m.model("props/archive_shelf", Vector3((i - 0.5) * UNIT, 0.05, s * 0.38), 0.0 if s > 0 else 180.0, false))
	# All four bays move together. Merge in carriage space so they retain
	# their materials and shadow passes without a new instanced shader.
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		var panels := MeshMerge.merge_nodes(m, bays, "shelf_bay")
		MeshMerge.batch_archive_shadows(panels)
	m._box(Vector3(6.4, 3.45, 1.5), Vector3(0, 1.72, 0))
	m.box("paint_yellow", Vector3(6.4, 0.06, 1.54), Vector3(0, 0.03, 0), 0.01, false)
	var l := OmniLight3D.new()
	l.light_color = Color("ff3a28")
	l.omni_range = 4.0
	l.light_energy = 0.8
	l.position = Vector3(0, 3.7, 0)
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		l.light_cull_mask = 0x7FFFF
	m.add_child(l)
	return m


func furnish() -> void:
	var d: Dictionary = get_meta("d")
	door("in", d["in"], {"look": "service", "stay": true})
	door("index", d.index, {"look": "service"})
	door("stacks", d.stacks, {"look": "service"})
	door("fiche", d.fiche, {"look": "service"})
	door("evidence", d.evidence, {"look": "service"})
	door("reading", d.reading, {"look": "exec", "key": "cyan"})
	door("file", d.file, {"look": "office", "locked": true, "say": "Locked while the reading room is in use"})
	door("up", d.up, {"look": "exec", "locked": true, "say": "Please read your file first"})

	# The desk where you ask.
	prop("lift", "lift_cage", -1.9, 0, 90, {"solid": "mesh", "nav": false})
	bulb("lift", -1.6, 0, 2.5, Color("ffe8c8"), 1.6, 6.0, true)
	prop("desk", "reception_counter", 10.4, 0, 90, {"solid": "mesh"})
	for x: float in [7.0, 9.2, 11.4]:
		wall("desk", "card_catalogue", "n", x + 0.8)
	for x: float in [2.0, 4.2]:
		wall("desk", "card_catalogue", "s", x)
	prop("desk", "reading_table", 6.0, 5.2, 0)
	prop("desk", "office_chair", 6.4, 6.2, 170, {"solid": ""})
	prop("desk", "step_cart", 13.4, 6.8, 40)
	prop("desk", "paper_stalagmite", 14.6, -7.6, 70)
	prop("desk", "paper_drift", 1.8, -8.6, 0, {"solid": ""})
	prop("desk", "paper_pile_c", 12.6, 4.0, 30, {"solid": ""})
	wall("desk", "tube_station", "s", 9.6, {"live": true})
	troffer("desk", 5.4, 0.0, LAMP, 3.4)
	bulb("desk", 6.0, 5.2, 1.5, GREEN, 1.3, 4.5)
	bulb("desk", 11.0, -1.0, 2.0, LAMP, 1.0, 5.0)
	phone("desk", 10.4, 1.3, 1.06, -90, ["i_301", "i_302"], {"flag": "ray", "now": true})
	paper("desk", 5.76, 5.35, 0.775, 0, "retained")
	sign_("desk", "RECORDS RETENTION", Vector3(15.78, 3.6, 0), -90, 0.5, "paint_dark")
	spot("desk", Vector3(13.9, 4.3, 0), Vector3(15.8, 3.55, 0), LAMP, 5.0, 4.0, 50.0, false)

	# Behind the catalogue.
	clog("index", 9.4, -13.0, 90)
	for x: float in [3.9, 7.0]:
		wall("index", "archive_shelf", "n", x + 0.9)
	prop("index", "evidence_cage", 9.4, -10.6, 90)
	prop("index", "evidence_cage", 9.4, -15.6, 90)
	bulb("index", 6.0, -12.4, 2.8, LAMP, 1.4, 6.0)
	bulb("index", 11.6, -13.0, 2.4, Color("ff9a5a"), 1.2, 5.0)

	# The stacks: three long aisles, and four places where they are not quite walls.
	_bank("stacks", 16.4, -6.0, 1)
	_bank("stacks", 25.6, -6.0, 3)
	_bank("stacks", 41.2, -6.0, 4)
	_bank("stacks", 16.4, 6.0, 4)
	_bank("stacks", 35.2, 6.0, 3)
	_bank("stacks", 50.8, 6.0, 1)
	_shelf("a", 38.2, -4.45)
	_shelf("b", 32.2, 4.45)
	_shelf("c", 22.6, -7.55)
	_shelf("d", 47.8, 7.55)
	for q: Array in [["a", 38.2, -6.0], ["b", 32.2, 6.0], ["c", 22.6, -6.0], ["d", 47.8, 6.0]]:
		way(q[0], Vector3(q[1], 0, q[2] - 3.4), Vector3(q[1], 0, q[2] + 3.4), true, false)
	for q: Array in [[20.0, -14.4, 2], [30.4, -16.6, 1], [40.0, -13.6, 2], [48.8, -17.4, 2], [19.6, 14.4, 2], [29.4, 17.2, 1], [38.8, 13.8, 2], [48.4, 17.0, 2]]:
		_bank("stacks", q[0], q[1], q[2])
	for x: float in [18.0, 24.0, 30.0, 36.0, 42.0, 48.0, 54.0]:
		for z: float in [-2.6, 2.6]:
			prop("stacks", "shelf_rail", x, z, 90, {"solid": "", "noshadow": true})
	for q: Array in [[23.6, 0.4, 10], [45.4, -0.6, 80]]:
		prop("stacks", "paper_column", q[0], q[1], q[2])
	for q: Array in [[30.0, 1.8, 20], [51.4, 2.2, 100], [27.4, -10.4, 30], [52.6, -10.2, 60], [22.6, 19.6, 0], [44.0, 20.6, 20]]:
		prop("stacks", "crate_files", q[0], q[1], q[2])
	for q: Array in [[35.4, -1.6, 200], [28.0, 11.0, 70], [44.6, -20.4, 30]]:
		prop("stacks", "step_cart", q[0], q[1], q[2])
	for q: Array in [[27.0, -7.35, 0], [43.4, 7.35, 180], [50.0, -7.35, 0]]:
		prop("stacks", "records_ladder", q[0], q[1] + (-0.6 if q[2] == 0 else 0.6), q[2] + 180.0, {"solid": ""})
	for q: Array in [[17.6, -22.6, 0], [54.0, -22.6, 0], [17.8, 22.8, 180], [54.2, 22.8, 180], [36.0, 9.6, 0]]:
		prop("stacks", "paper_drift", q[0], q[1], q[2], {"solid": ""})
	for q: Array in [[33.6, -21.0], [53.0, 12.0], [21.0, 11.0], [40.0, 2.4]]:
		barrel("stacks", q[0], q[1])
	for q: Array in [[26.0, 0.0, 0], [47.0, 0.0, 1], [30.0, -14.6, 0], [47.0, -12.4, 0], [26.0, 12.4, 0], [47.0, 12.4, 0]]:
		spot("stacks", Vector3(q[0], 6.2, q[1]), Vector3(q[0] + 0.4, 0, q[1]), LAMP, 20.0, 12.0, 64.0, true)
	for q: Array in [[36.0, -22.0], [36.0, 22.0], [18.4, -11.0], [18.4, 11.0]]:
		bulb("stacks", q[0], q[1], 3.2, GREEN, 1.6, 8.0)
	switch_("stacks", "control_panel", 55.8, -3.6, -90, "Move aisle A", "aisle_a", {"up": 0.6, "point": 0.6, "out": 0.5, "solid": "", "sound": "switch"})
	sign_("stacks", "AISLE CONTROL", Vector3(55.76, 2.4, -3.6), -90, 0.2, "paint_yellow", Color("111214"))

	# Microfiche.
	for x: float in [29.0, 32.0, 40.0, 43.0]:
		prop("fiche", "microfiche_reader", x, -30.4, 0 if int(x) % 2 else 180)
	for x: float in [27.8, 31.2, 40.8, 44.2]:
		wall("fiche", "archive_shelf", "n", x)
	prop("fiche", "copier", 36.0, -35.6, 0, {"live": true})
	prop("fiche", "crate_files", 34.4, -33.0, 20)
	prop("fiche", "paper_column", 27.6, -26.8, 0, {"scale": 0.9})
	for x: float in [30.4, 41.6]:
		bulb("fiche", x, -30.4, 1.7, Color("9fd8e8"), 1.8, 6.0)
	spot("fiche", Vector3(36, 4.0, -33.0), Vector3(36, 0, -34.6), Color("e6f2ff"), 14.0, 8.0, 50.0)
	item("fiche", "plasma_copier", 36.0, -33.6, {"flag": "copier", "load": 120})
	switch_("fiche", "control_panel", 45.8, -31.0, -90, "Move aisle B", "aisle_b", {"up": 0.6, "point": 0.6, "out": 0.5, "solid": ""}).need = "copier"
	sign_("fiche", "AISLE CONTROL", Vector3(45.76, 2.4, -31.0), -90, 0.2, "paint_yellow", Color("111214"))

	# Evidence.
	for z: float in [27.6, 29.6, 31.6, 33.6]:
		prop("evidence", "evidence_cage", 31.4, z, 90)
		prop("evidence", "evidence_cage", 40.6, z, 90)
	for x: float in [27.8, 44.2]:
		for z: float in [27.6, 34.4]:
			prop("evidence", "crate_files", x, z, x * 9.0 + z)
			prop("evidence", "crate_stack", x, z + 1.6, z * 4.0)
	wall("evidence", "archive_shelf", "s", 34.4)
	wall("evidence", "archive_shelf", "s", 37.6)
	prop("evidence", "reading_table", 36.0, 33.4, 0)
	spot("evidence", Vector3(36, 4.0, 32.0), Vector3(36, 0.8, 33.4), GREEN, 12.0, 7.0, 46.0)
	bulb("evidence", 29.0, 31.0, 3.0, LAMP, 1.4, 6.5)
	bulb("evidence", 43.0, 31.0, 3.0, LAMP, 1.4, 6.5)
	item("evidence", "card_cyan", 36.0, 32.0, {"flag": "card"})

	# The reading room.
	for q: Array in [[61.4, 0, 90], [74.6, 0, 90], [68, -6.6, 0], [68, 6.6, 0]]:
		prop("reading", "reading_table", q[0], q[1], q[2])
		bulb("reading", q[0], q[1], 1.5, GREEN, 1.4, 4.6)
	prop("reading", "paper_column", 68, 0, 0, {"scale": 1.3})
	prop("reading", "paper_drift", 69.6, 1.2, 60, {"solid": ""})
	for q: Array in [[64.4, -12.2], [68.0, -12.2], [71.6, -12.2], [64.4, 12.2], [71.6, 12.2]]:
		prop("reading", "archive_shelf", q[0], q[1], 0 if q[1] < 0 else 180, {"up": 0.0})
	for q: Array in [[66.0, -12.3], [70.0, -12.3], [66.0, 12.3], [70.0, 12.3]]:
		prop("reading", "archive_shelf", q[0], q[1], 0 if q[1] < 0 else 180, {"up": 3.42, "nav": false})
	for q: Array in [[77.6, -4.6], [77.6, 4.6], [62.0, 8.6]]:
		barrel("reading", q[0], q[1])
	spot("reading", Vector3(68, 9.2, 0.1), Vector3(68, 0, 0), Color("ffe6bf"), 40.0, 16.0, 62.0)
	clog("nook", 68, 14.2, 0)
	bulb("nook", 68, 16.6, 2.4, Color("ff9a5a"), 1.4, 6.0)
	for x: float in [64.8, 71.2]:
		wall("nook", "archive_shelf", "s", x)

	# The file. Your old desk.
	prop("file", "desk", 85.4, 0, -90)
	prop("file", "desk_lamp", 85.5, -0.55, -60, {"up": 0.75, "solid": ""})
	prop("file", "office_chair", 84.4, 0.1, 100, {"solid": ""})
	wall("file", "wall_clock", "n", 85.4, {"up": 2.1, "solid": "", "live": true})
	for z: float in [-3.6, -3.1, 3.2, 3.7]:
		wall("file", "filing_cabinet", "e", z)
	prop("file", "paper_pile_a", 82.6, -3.4, 0, {"solid": ""})
	bulb("file", 85.3, -0.35, 1.18, Color("ffcf8a"), 1.6, 5.0, true)
	troffer("file", 85, 0, LAMP, 0.7, {"mode": Lamp.DYING})
	paper("file", 85.4, 0.25, 0.78, -90, "iris", {"model": "props/claimant_file", "flag": "iris_read"})
	paper("file", 81.4, 4.0, 0.95, 180, "example", {"need": "forgiven"})
	prop("file", "crate_files", 81.4, 3.9, 0)
	var car := prop("up", "lift_cage" if not ResourceLoader.exists("res://assets/models/props/exec_lift.glb") else "exec_lift", 92.0, 0, -90, {"solid": "", "nav": false})
	bulb("up", 92, 0, 2.4, Color("ffe8c8"), 1.8, 5.0, true)
	way_out("up", [90.6, -1.6, 93.6, 1.6], {"model": car})

	for q: Array in [["desk", "staples_large", 14.8, 7.6], ["desk", "medical_case", 1.2, 7.6], ["desk", "bandage", 13.0, -1.2], ["index", "cat_suit", 11.6, -13.0], ["index", "goodwill_token", 11.4, -15.4], ["index", "goodwill_token", 11.4, -10.8], ["index", "staples_small", 5.0, -12.0],
			["stacks", "staples_large", 54.6, 3.6], ["stacks", "bandage", 17.6, 3.4], ["stacks", "fasteners_large", 17.4, -3.4], ["stacks", "medical_case", 54.4, -19.4], ["stacks", "canister_crate", 17.6, -19.6], ["stacks", "staples_large", 44.6, -10.0],
			["stacks", "fasteners_large", 25.0, -19.6], ["stacks", "medical_case", 18.0, 19.0], ["stacks", "toner_pack", 27.0, 20.6], ["stacks", "canister_crate", 54.4, 20.4], ["stacks", "staples_large", 41.6, 10.4], ["stacks", "bandage", 34.0, 10.4],
			["fiche", "toner_pack", 28.0, -35.0], ["fiche", "toner_cell", 38.0, -36.6], ["fiche", "medical_case", 44.6, -26.0], ["fiche", "vest", 27.4, -31.0], ["evidence", "medical_case", 29.4, 36.2], ["evidence", "toner_pack", 43.0, 36.2], ["evidence", "fasteners_large", 38.4, 36.4],
			["reading", "staples_large", 58.0, -3.4], ["reading", "fasteners_large", 58.0, 3.4], ["reading", "medical_case", 78.4, -2.8], ["reading", "canister_crate", 78.4, 2.8], ["reading", "toner_pack", 73.0, 8.6], ["reading", "bandage", 73.0, -8.6],
			["file", "medical_case", 88.4, 1.6], ["file", "staples_large", 88.4, -1.6]]:
		item(q[0], q[1], q[2], q[3])
	for q: Array in [["toner_pack", 68.0, -11.4], ["medical_case", 68.0, 11.4], ["vest", 70.6, -11.4]]:
		item("reading", q[0], q[1], q[2], {"up": 3.42})
	item("nook", "emergency_reserve", 68, 17.4, {"jump": true})
	item("nook", "goodwill_token", 66.4, 16.0, {"jump": true})
	item("nook", "goodwill_token", 69.6, 16.0, {"jump": true})
	item("stacks", "binder", 54.0, 14.6, {"need": "aisle_d"})
	secret("index", [10.2, -16.8, 12.8, -9.2])
	secret("nook", [63.2, 15.2, 72.8, 18.8])
	secret("stacks", [16.4, -23.6, 19.0, -20.6])


# ------------------------------------------------------------------ what happens

func story() -> void:
	Sfx.ambience("archive", -6.0)
	RenderingServer.global_shader_parameter_set("ink_level", 0.3)
	zone("desk", [1, -8.6, 15.6, 8.6], func() -> void: Sfx.say("m_301"))
	zone("stacks", [16.4, -5, 26, 5], func() -> void: goal("Reach the reading room, at the far end"))
	zone("stacks", [48, -5, 55.8, 5], func() -> void: goal("The reading room needs blue access. Try the aisle controls"))
	on("aisle_a", _aisle_a)
	on("copier", _copier)
	on("aisle_b", _aisle_b)
	on("card", _card)
	on("aisle_d", func(i: bool) -> void: _slide("d", Vector3(6.4, 0, 0), true, i))
	on("aisle_c", func(i: bool) -> void: _slide("c", Vector3(6.4, 0, 0), true, i))
	on("iris_read", _iris)
	on("forgiven", _forgiven)
	ink("desk", "PLEASE DO NOT READ YOUR OWN", Vector3(8.0, 2.9, 8.8), 180, 0.36)
	ink("stacks", "NOBODY HAS BEEN LET GO", Vector3(16.2, 4.6, 0), 90, 0.7, 0.0, 30.0)
	ink("fiche", "OKAFOR, R.   ON HOLD", Vector3(36, 3.4, -24.2), 180, 0.3)
	ink("evidence", "WE KEEP EVERYTHING", Vector3(36, 3.4, 24.2), 0, 0.34)
	ink("file", "4 MINUTES", Vector3(89.8, 2.3, -3.3), -90, 0.34, 0.0, 7.0)

	foes("desk", [["mail", 13.6, 3.0, -90], ["mail", 12.6, -5.0, -90]], "desk")
	foes("index", [["warden", 7.0, -14.6, 0]], "")
	foes("stacks", [["warden", 40.0, 1.6, -90], ["mail", 28.6, -1.6, -90], ["mail", 33.0, 1.4, -90], ["hound", 50.0, 0.6, -90], ["clerk", 42.6, -2.0, -90, {"many": 1}], ["mail", 48.6, -2.6, -90, {"many": 2}]], "main")
	foes("stacks", [["hound", 43.0, -10.6, -120], ["warden", 52.0, -14.0, -120], ["clerk", 29.0, -20.6, 60], ["mail", 37.6, -17.6, 0], ["mail", 33.0, -11.4, 90], ["clerk", 47.0, -21.0, -90, {"many": 1}], ["drone", 24.0, -11.0, 90], ["warden", 19.4, -17.0, 90, {"many": 2}]], "north", "aisle_a")
	foes("stacks", [["mass", 42.0, 17.8, -120], ["mail", 26.0, 10.6, 60], ["mail", 24.0, 17.0, 60], ["warden", 20.0, 20.6, 60], ["clerk", 50.0, 11.0, -120], ["drone", 44.0, 10.0, -90, {"many": 1}]], "south", "aisle_b")
	foes("fiche", [["mail", 30.4, -27.0, 0], ["mail", 42.6, -27.4, 0], ["clerk", 38.6, -34.4, 0], ["warden", 28.6, -33.6, 30, {"many": 1}]], "fiche", "aisle_a")
	foes("evidence", [["officer", 36.0, 30.4, 180], ["warden", 28.4, 25.6, 150, {"many": 1}]], "evidence", "aisle_b")
	checkpoint("desk", [12, -4, 15.8, 4])
	checkpoint("fiche", [32, -28, 40, -24.4])
	checkpoint("stacks", [28, -3, 36, 3], {"after": "aisle_b"})
	checkpoint("stacks", [50, -4, 55.8, 4], {"after": "aisle_clear"})
	checkpoint("file", [80.4, -4, 84, 4])

	arena("aisle", "stacks", [27, 15, 45, 23.8], [], [
		[["mail", 20, 10.4], ["mail", 52, 10.4], ["hound", 52, 21.6], ["warden", 19, 16.6], ["drone", 36, 10.4, 2.6]],
		[["officer", 24.6, 10.6], ["clerk", 52.0, 14.0], ["mail", 46.6, 21.0], ["mail", 27.0, 21.6], ["hound", 19, 21.0, 0, {"many": 1}], ["drone", 46, 11.0, 2.6, {"many": 2}]],
	], {"after": "card"})
	on("aisle_clear", func(i: bool) -> void:
		do("aisle_d") if not i else null
		goal("The reading room is open to you now"))
	arena("reading", "reading", [58.5, -8, 78, 8], ["reading"], [
		[["mail", 59.4, -5.4], ["mail", 73, -9.0], ["mail", 59.4, 5.4, 0, {"many": 1}], ["mail", 73, 9.0], ["warden", 68, -11.6, 3.45], ["warden", 68, 11.6, 3.45]],
		[["officer", 77.4, 0], ["clerk", 66, -11.4, 3.45], ["clerk", 70, 11.4, 3.45], ["drone", 62, 0, 4.0], ["hound", 72, -9.0, 0, {"many": 1}]],
		[["officer", 60.0, -3.6], ["officer", 72.4, 9.0, 0, {"many": 2}], ["mass", 77.0, 2.6], ["hound", 73.0, -8.8], ["hound", 70.4, 9.0], ["drone", 74, 4, 4.0], ["mail", 68, 9.0], ["mail", 68, -9.0]],
	])
	on("reading_clear", func(i: bool) -> void:
		doors["file"].unlock(i)
		if not i:
			goal("Read claim 0000001")
			after(1.6, func() -> void: Sfx.say("m_303")))


func _slide(id: String, by: Vector3, open_: bool, instant: bool) -> void:
	movers[id].go(by, 3.4, instant)
	open_way(id, open_)
	if not instant:
		Fx.shake = 0.4


func _aisle_a(instant: bool) -> void:
	_slide("a", Vector3(-6.4, 0, 0), true, instant)
	goal("Through the gap on the north side")
	if not instant:
		Sfx.say("m_302")


func _copier(instant: bool) -> void:
	goal("Use the aisle control on the east wall")
	if instant:
		return
	after(0.8, func() -> void:
		for q: Array in [["mail", 28.6, -28.6], ["mail", 43.4, -28.4], ["mail", 30.6, -33.0], ["mail", 41.6, -33.6], ["mail", 36.0, -27.0], ["mail", 33.6, -28.4]]:
			summon(q[0], at("fiche", q[1], q[2])))


func _aisle_b(instant: bool) -> void:
	_slide("b", Vector3(6.4, 0, 0), true, instant)
	_slide("c", Vector3(6.4, 0, 0), true, instant)
	goal("Aisle B is open, on the south side")
	if instant:
		return
	after(2.5, func() -> void:
		for q: Array in [["officer", 36.0, -20.4], ["mail", 30.0, -20.0], ["mail", 43.0, -20.0]]:
			summon(q[0], at("stacks", q[1], q[2])))


func _card(instant: bool) -> void:
	# The way you came in closes behind you.
	_slide("b", Vector3(-6.4, 0, 0), false, instant)
	goal("Get out of the south aisle")


func _iris(instant: bool) -> void:
	goal("")
	var p := phone("file", 85.5, 0.62, 0.75, -90, ["i_303", "i_304", "i_305"], {"flag": "forgiven"})
	if instant:
		if not done("forgiven"):
			p.ring()
		return
	Sfx.quiet()
	music_id = ""
	after(2.6, p.ring)
	after(45.0, func() -> void: do("forgiven"))


func _forgiven(instant: bool) -> void:
	doors["up"].unlock(instant)
	goal("Take the lift up")
	if not instant:
		after(17.0, func() -> void: Sfx.music("ch3"))
