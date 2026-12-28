extends Level
## V. The Uninsurable. Inside the calculation.
## Three gates, one page, and a stamp with two sides.

const BONE := Color("ffe6c8")
const RED := Color("ff4a30")
const WAX := Color("ff7a3a")

var boss: Uninsurable
var _gears: Array = []


func plan() -> void:
	look = {"sky": Color("120605"), "fog": 0.0075, "fog_color": Color("d8c4b4"), "ambient": Color("b8b4b4"), "ambient_energy": 0.34, "exposure": 1.2, "contrast": 1.45, "fill_color": Color("cfd0d8"), "fill": 0.10, "saturation": 1.08}
	b.room("chute", [-5, -5, 5, 5], 0, 14, "machine", {"bare": true, "floor": "steel_dark"})
	b.room("throat", [5, -4, 21, 4], 0, 7, "machine")
	b.room("works", [21, -18, 57, 18], 0, 13, "machine")
	b.room("rolls", [29, -30, 49, -18], 4, 7, "machine")
	b.room("wax", [29, 18, 49, 32], -3, 8, "machine", {"wall": "concrete_dark"})
	b.room("nave", [57, -7, 85, 7], 0, 12, "machine", {"floor": "marble_black"})
	b.room("heart", [[85, -9], [94, -21], [113, -21], [121, -9], [121, 9], [113, 21], [94, 21], [85, 9]], 0, 19, "machine")

	set_meta("d", {
		"in": b.door("chute", "throat", Vector2(5, 0), 4.0, 4.0, {"casing": 0.0}),
		"works": b.door("throat", "works", Vector2(21, 0), 4.0, 4.0),
		"rolls": b.door("works", "rolls", Vector2(39, -18), 3.0, 3.0),
		"wax": b.door("works", "wax", Vector2(39, 18), 3.4, 3.2),
		"ledger": b.door("works", "nave", Vector2(57, 0), 4.4, 5.0),
		"heart": b.door("nave", "heart", Vector2(85, 0), 5.0, 6.0),
	})

	# The gallery over the works, and the way up to it.
	b.catwalk("works", [24.4, -17.7, 53.6, -14.6], 4.0, "e")
	b.rail("works", Vector3(24.4, 4.0, -17.7), Vector3(24.4, 4.0, -14.6), "brass")
	b.rail("works", Vector3(27.2, 4.0, -14.6), Vector3(37.0, 4.0, -14.6), "brass")
	b.rail("works", Vector3(41.0, 4.0, -14.6), Vector3(50.8, 4.0, -14.6), "brass")
	b.stairs("works", Vector3(25.8, 0, -7.6), Vector3(25.8, 4.0, -14.6), 2.4, "steel_dark", "brass", "brass")
	b.stairs("works", Vector3(52.2, 0, -7.6), Vector3(52.2, 4.0, -14.6), 2.4, "steel_dark", "brass", "brass")
	for x: float in [30.0, 37.0, 41.0, 48.0]:
		b.block("works", [x - 0.14, -14.9, x + 0.14, -14.62], 0, 3.9, "brass_dark")
	b.stairs("wax", Vector3(39, -3, 24.4), Vector3(39, 0, 18.2), 3.6, "steel_dark", "brass", "brass")
	# The dais in the middle.
	b.block("works", [35.4, -3.4, 42.6, 3.4], 0, 0.36, "marble_black")
	b.block("works", [36.6, -2.2, 41.4, 2.2], 0.36, 0.7, "brass_dark")
	# Balconies in the heart.
	for s: float in [-1.0, 1.0]:
		var z0 := -20.7 if s < 0 else 17.7
		b.catwalk("heart", [96.6, z0, 111.6, z0 + 3.0], 3.4, "e")
		var edge := z0 + 3.0 if s < 0 else z0
		b.rail("heart", Vector3(99.4, 3.4, edge), Vector3(111.6, 3.4, edge), "brass")
		b.stairs("heart", Vector3(98.0, 0, edge - s * 6.0), Vector3(98.0, 3.4, edge), 2.2, "steel_dark", "brass", "brass")
		for x: float in [102.0, 111.0]:
			b.block("heart", [x - 0.14, edge - 0.14, x + 0.14, edge + 0.14], 0, 3.3, "brass_dark")
	for q: Array in [["works", [22, 9, -17.4], [56, 9, -17.4]], ["works", [22, 9.6, 17.3], [56, 9.6, 17.3]], ["heart", [94, 13, -20.4], [113, 13, -20.4]], ["heart", [94, 13, 20.4], [113, 13, 20.4]]]:
		for k in 3:
			var o := Vector3(0, k * 0.55, 0)
			b.pipe(q[0], [Vector3(q[1][0], q[1][1], q[1][2]) + o, Vector3(q[2][0], q[2][1], q[2][2]) + o], 0.16, ["brass", "steel_dark", "brass_dark"][k])

	start_pos = Vector3(-1.5, 0.45, 0)
	start_yaw = deg_to_rad(-90)
	music_id = "ch5"
	objective = "Find the first page"


func _gear(room: String, name: String, pos: Vector3, deg: float, size: float, speed: float) -> void:
	var g := prop(room, name, pos.x, pos.z, deg, {"up": pos.y - b.rooms[room].y, "live": true, "solid": "", "scale": size})
	_gears.append([g, speed, g.basis])


func _press(room: String, x: float, z: float, deg: float, off: float, every := 3.6) -> void:
	var p := Press.new()
	p.offset = off
	p.every = every
	p.position = at(room, x, z)
	p.rotation.y = deg_to_rad(deg)
	add_child(p)


## A pool of sealing wax, always lit.
func _pool(room: String, x: float, z: float) -> void:
	prop(room, "wax_pool_rim", x, z, x * 40.0, {"solid": ""})
	Hazard.pool(null, at(room, x, z, 0.05), 1.25, 99999.0, 16.0)


func furnish() -> void:
	var d: Dictionary = get_meta("d")
	door("works", d.works, {"look": "machine"})
	door("rolls", d.rolls, {"look": "machine"})
	door("wax", d.wax, {"look": "machine"})
	door("ledger", d.ledger, {"look": "machine", "locked": true, "say": "Two governors hold this door"})
	door("heart", d.heart, {"look": "machine"})

	b_lift()
	bulb("chute", 0, 0, 9.0, BONE, 3.0, 16.0, true)
	spot("chute", Vector3(0, 13.4, 0), Vector3(0.4, 0, 0), BONE, 18.0, 17.0, 24.0)
	for q: Array in [[-3.6, -3.4, 20], [3.2, 3.8, 200], [-3.8, 2.6, 110]]:
		prop("chute", "paper_drift", q[0], q[1], q[2], {"solid": ""})
	prop("chute", "paper_stalagmite", -4.2, -0.9, 30)
	prop("chute", "paper_column", -4.1, 4.1, 0)
	prop("chute", "paper_pile_b", 3.6, -3.9, 60, {"solid": ""})
	prop("chute", "claimant_file", -2.2, -4.1, 25, {"solid": "", "up": 0.35})

	# The throat. It teaches you to jump.
	for q: Array in [[9.0, -2.7, 0, 0.0], [13.0, 2.7, 180, 1.2], [17.0, -2.7, 0, 2.4]]:
		_press("throat", q[0], q[1], q[2], q[3])
	bulb("throat", 11.0, 0, 5.4, WAX, 2.4, 11.0, true)
	bulb("throat", 18.0, 1.6, 4.4, RED, 1.6, 8.0)

	# The works.
	for q: Array in [[29.0, 9.4, 20], [49.0, 9.4, 200]]:
		prop("works", "calculator_engine", q[0], q[1], q[2], {"live": true})
	for q: Array in [[27.4, -2.0, 30], [51.0, 1.6, 100], [32.4, -9.6, 70]]:
		prop("works", "paper_roll_giant", q[0], q[1], q[2], {"up": 1.46})
	_press("works", 33.0, 14.6, 180, 0.6, 4.6)
	_press("works", 45.0, 14.6, 180, 2.9, 4.6)
	_press("works", 45.4, -9.4, 0, 1.6, 4.6)
	for q: Array in [["brass_gear_l", 27.0, 6.6, 17.55, 180, 1.8, 0.35], ["brass_gear_s", 30.2, 8.1, 17.55, 180, 1.8, -0.88], ["brass_gear_l", 51.2, 7.2, 17.55, 180, 2.0, -0.3], ["brass_gear_l", 21.5, 8.4, -9.5, 90, 2.2, 0.25], ["brass_gear_s", 21.5, 6.0, -6.4, 90, 2.2, -0.63], ["brass_gear_l", 56.5, 8.2, -10.4, -90, 2.2, -0.28], ["brass_gear_l", 56.5, 8.4, 10.6, -90, 2.0, 0.3]]:
		_gear("works", q[0], Vector3(q[1], q[2], q[3]), q[4], q[5], q[6])
	for q: Array in [[24.0, 6.0], [54.4, -4.8], [54.4, 6.6], [23.2, -13.0]]:
		prop("works", "ledger_pylon", q[0], q[1], q[0] * 9.0)
	for q: Array in [[23.0, 16.0, 210], [55.4, 15.4, 150], [48.8, -6.0, 40]]:
		prop("works", "paper_drift", q[0], q[1], q[2], {"solid": ""})
	for q: Array in [[24.4, 10.8], [53.6, 11.6], [47.6, -4.4], [29.8, -5.6]]:
		barrel("works", q[0], q[1])
	spot("works", Vector3(39, 12.4, 0.2), Vector3(39, 0, 0), BONE, 46.0, 20.0, 46.0)
	for q: Array in [[29.0, 6.0, 6.5, true], [49.0, 6.0, 6.5, false], [39.0, -11.0, 8.0, true]]:
		bulb("works", q[0], q[1], q[2], WAX, 3.8, 16.0, q[3])
	for q: Array in [[22.0, -8.0], [56.0, -14.0], [56.0, 14.0], [22.4, 14.0]]:
		bulb("works", q[0], q[1], 3.4, RED, 2.0, 9.0)
	item("works", "binding_engine", 39, 0, {"up": 0.7, "flag": "engine", "load": 120})
	for q: Array in [[-3.4, 0, 0], [3.4, 0, 1]]:
		_gate_lock(56.72, q[0], ["left_gov", "right_gov"][q[2]])

	# Rolls: paper, a great deal of it.
	for q: Array in [[32.4, -26.6, 90], [32.4, -23.0, 90], [45.6, -26.6, 90], [45.6, -23.0, 90]]:
		prop("rolls", "paper_roll_giant", q[0], q[1], q[2], {"up": 1.46})
	prop("rolls", "calculator_engine", 39.0, -27.4, 0, {"live": true})
	for q: Array in [[30.2, -19.6, 40], [47.8, -19.6, 300]]:
		prop("rolls", "paper_stalagmite", q[0], q[1], q[2])
	bulb("rolls", 39, -24, 5.4, BONE, 3.0, 13.0, true)
	bulb("rolls", 31, -28.4, 3.0, RED, 1.6, 8.0)
	bulb("rolls", 47, -28.4, 3.0, RED, 1.6, 8.0)
	switch_("rolls", "control_panel", 48.8, -24.8, -90, "Release the left governor", "left_gov", {"up": 0.6, "point": 0.6, "out": 0.5, "solid": ""})
	_gear("rolls", "brass_gear_l", Vector3(39, 8.4, -29.55), 0, 2.0, 0.4)

	# Wax.
	for q: Array in [[33.0, 26.8], [45.0, 26.6], [37.4, 29.6], [31.8, 21.8], [46.4, 21.6]]:
		_pool("wax", q[0], q[1])
	for q: Array in [[34.4, 31.2, 180], [43.4, 31.2, 180]]:
		barrel("wax", q[0], q[1], "wax%d" % int(q[0]))
		barrel("wax", q[0] + 0.6, q[1], "wax%db" % int(q[0]))
	prop("wax", "bronze_mark", 39, 31.7, 180, {"up": 4.0, "solid": ""})
	bulb("wax", 39, 26, 5.6, WAX, 3.0, 14.0, true)
	switch_("wax", "control_panel", 30.2, 26.0, 90, "Release the right governor", "right_gov", {"up": 0.6, "point": 0.6, "out": 0.5, "solid": ""})
	clog("wax", 47.6, 29.8, 90)
	item("wax", "emergency_reserve", 48.0, 31.0)

	# The nave. Nothing here wants to hurt you.
	for x: float in [61.5, 67.5, 73.5, 79.5]:
		for z: float in [-4.9, 4.9]:
			prop("nave", "ledger_pylon", x, z, x * 13.0)
	for s: float in [-1.0, 1.0]:
		for x: float in [64.5, 76.5]:
			wall("nave", "organ_pipes", "n" if s < 0 else "s", x)
	prop("nave", "desk", 70.5, 1.9, 180)
	prop("nave", "desk_lamp", 71.0, 1.9, 200, {"up": 0.75, "solid": ""})
	prop("nave", "office_chair", 70.4, 2.8, 170, {"solid": ""})
	phone("nave", 70.0, 1.85, 0.75, 180, ["i_501"], {"flag": "told", "now": true})
	paper("nave", 70.55, 1.75, 0.78, 180, "page_one")
	bulb("nave", 71.0, 1.7, 1.25, Color("ffcf8a"), 1.8, 6.0, true)
	for x: float in [61.0, 80.5]:
		spot("nave", Vector3(x, 11.6, 0.1), Vector3(x, 0, 0), BONE, 26.0, 16.0, 40.0, x < 70)
	for x: float in [58.4, 83.6]:
		bulb("nave", x, 0, 6.4, RED, 2.0, 10.0)

	# The heart of it.
	boss = Uninsurable.new()
	boss.position = Vector3(117.7, 0, 0)
	boss.rotation.y = deg_to_rad(-90)
	add_child(boss)
	for q: Array in [[93.4, -8.6], [93.4, 8.6], [100.6, -4.6], [100.6, 4.6], [105.0, -12.4], [105.0, 12.4]]:
		prop("heart", "ledger_pylon", q[0], q[1], q[0] * 21.0 + q[1])
	for q: Array in [[89.0, 0.0, 9.0], [103.0, -13.0, 9.5], [103.0, 13.0, 9.5]]:
		bulb("heart", q[0], q[1], q[2], WAX, 4.0, 19.0, q[0] < 90)
	spot("heart", Vector3(104, 18, 0.1), Vector3(102, 0, 0), BONE, 30.0, 26.0, 46.0)
	# The machine is lit like a monument, coldly.
	for z: float in [-9.0, 9.0]:
		spot("heart", Vector3(108.5, 12.0, z), Vector3(117.0, 5.0, 0), Color("dfeaff"), 46.0, 20.0, 44.0, z < 0)
	for q: Array in [["brass_gear_l", 103.5, 10.6, -20.5, 0, 3.0, 0.22], ["brass_gear_l", 103.5, 10.6, 20.5, 180, 3.0, -0.22], ["brass_gear_s", 109.0, 12.8, -20.5, 0, 3.0, -0.56], ["brass_gear_s", 98.0, 12.8, 20.5, 180, 3.0, 0.56]]:
		_gear("heart", q[0], Vector3(q[1], q[2], q[3]), q[4], q[5], q[6])

	for q: Array in [["chute", "staples_large", -2.6, 3.0], ["chute", "medical_case", -2.6, -3.0], ["throat", "toner_cell", 19.4, 3.0],
			["works", "staples_large", 23.0, 2.6], ["works", "fasteners_large", 55.0, -2.8], ["works", "toner_pack", 39.0, 12.0], ["works", "canister_crate", 39.0, -7.0], ["works", "medical_case", 23.4, -4.4], ["works", "medical_case", 54.8, 3.0], ["works", "bandage", 33.0, 4.6], ["works", "vest", 39.0, 16.4], ["works", "staples_large", 45.0, 5.0],
			["rolls", "toner_pack", 36.0, -20.0], ["rolls", "medical_case", 42.0, -20.0], ["rolls", "staples_large", 30.4, -28.8], ["rolls", "fasteners_large", 47.6, -28.8], ["rolls", "goodwill_token", 35.4, -29.0], ["rolls", "goodwill_token", 42.6, -29.0],
			["wax", "canister_crate", 41.8, 30.6], ["wax", "medical_case", 30.2, 30.6], ["wax", "toner_pack", 48.0, 19.4], ["wax", "staples_large", 30.0, 19.4],
			["nave", "cat_suit", 82.6, 0.0], ["nave", "medical_case", 82.6, -3.4], ["nave", "medical_case", 82.6, 3.4], ["nave", "staples_large", 79.6, -2.0], ["nave", "fasteners_large", 79.6, 2.0], ["nave", "toner_pack", 77.0, -3.0], ["nave", "canister_crate", 77.0, 3.0],
			["heart", "toner_pack", 90.0, -11.6], ["heart", "toner_pack", 90.0, 11.6], ["heart", "staples_large", 87.4, -6.4], ["heart", "staples_large", 87.4, 6.4]]:
		item(q[0], q[1], q[2], q[3])
	for q: Array in [["works", "rapid_authority", 47.0, -16.2, 4.0], ["works", "canister_crate", 31.0, -16.2, 4.0], ["heart", "emergency_reserve", 110.0, -19.2, 3.4], ["heart", "binder", 110.0, 19.2, 3.4], ["heart", "canister_crate", 104.0, -19.2, 3.4], ["heart", "fasteners_large", 104.0, 19.2, 3.4]]:
		item(q[0], q[1], q[2], q[3], {"up": q[4]})
	secret("wax", [47.0, 30.3, 48.8, 31.8])


## The Director's lift, at the bottom.
func b_lift() -> void:
	b.rooms["chute"]
	var g := Geo.new()
	g.box("concrete_floor", Transform3D(Basis(), Vector3(0, 0.18, 0)), Vector3(8.6, 0.34, 8.6), 0.02, "metal")
	for s: float in [-1.0, 1.0]:
		g.box("hazard", Transform3D(Basis(), Vector3(0, 0.355, s * 4.1)), Vector3(8.6, 0.01, 0.36), 0.0)
	g.build(b.rooms["chute"].node, b.rooms["chute"].layer)
	g.build_body(b.rooms["chute"].node)


## One of the two bolts on the ledger door. Lets go when its governor does.
func _gate_lock(x: float, z: float, flag: String) -> void:
	var n := prop("works", "binding_gate_lock", x, z, -90, {"up": 2.8, "live": true, "solid": ""})
	var l := OmniLight3D.new()
	l.light_color = RED
	l.omni_range = 4.0
	l.light_energy = 1.6
	l.position = Vector3(0, 0, 1.0)
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		l.light_cull_mask = 0x7FFFF
	n.add_child(l)
	on(flag, func(instant: bool) -> void:
		l.light_color = Color("fff0d0")
		if instant:
			return
		var dial := n.find_child("dial", true, false) as Node3D
		if dial:
			create_tween().tween_property(dial, "rotation:z", TAU * 1.5, 2.2).set_trans(Tween.TRANS_CUBIC)
		for i in 4:
			var bolt := n.find_child("bolt_%d" % i, true, false) as Node3D
			if bolt:
				var away := Vector3(bolt.position.x, bolt.position.y, 0).normalized() * 0.3
				create_tween().tween_property(bolt, "position", bolt.position + away, 0.5).set_delay(1.2 + i * 0.2).set_trans(Tween.TRANS_BACK)
		Sfx.at("valve", at("works", x, z, 2.8), 4.0, 0.8, 2.0))


# ------------------------------------------------------------------ what happens

func story() -> void:
	Sfx.prepare_web_loops(self, ["music/hold", "music/boss_final_1", "music/boss_final_2"])
	Sfx.ambience("machine", -4.0)
	RenderingServer.global_shader_parameter_set("ink_level", 0.42)
	zone("chute", [-4.6, -4.6, 4.6, 4.6], func() -> void: Sfx.say("m_501"))
	zone("works", [22, -8, 30, 8], func() -> void: goal("Two governors hold the ledger door. One up, one down"))
	on("left_gov", func(_i: bool) -> void: _governor())
	on("right_gov", func(_i: bool) -> void: _governor())
	on("engine", func(i: bool) -> void:
		if not i:
			after(1.6, func() -> void: Sfx.say("m_502")))
	zone("nave", [58, -6.6, 66, 6.6], func() -> void:
		Sfx.quiet()
		Sfx.music("hold")
		goal("Answer it"))
	on("told", func(i: bool) -> void:
		goal("Go in")
		if not i:
			after(9.0, func() -> void: Sfx.music("")))
	zone("heart", [90, -14, 112, 14], func() -> void: do("begin"))
	on("begin", _begin)
	ink("throat", "PLEASE WIPE YOUR FEET", Vector3(20.8, 5.4, 0), -90, 0.42, 0.0, 18.0)
	ink("works", "IT ALL ADDS UP   IT ALL ADDS UP", Vector3(56.7, 6.2, 0), -90, 0.5, 0.0, 26.0)
	ink("rolls", "CARRIED FORWARD", Vector3(39, 9.0, -18.3), 180, 0.4)
	ink("wax", "SIGNED AND SEALED", Vector3(39, 3.6, 18.3), 0, 0.4, 0.0, 12.0)
	ink("nave", "41,309,226 OPEN", Vector3(84.7, 8.4, 0), -90, 0.6, 0.0, 30.0)

	foes("throat", [["mail", 19.0, -1.0, -90], ["mail", 19.4, 1.6, -90, {"many": 1}]], "")
	foes("works", [["officer", 45.6, 0.0, -90], ["mail", 31.0, 2.6, -90], ["mail", 31.6, -2.6, -90], ["clerk", 34.0, -16.4, 0, {"up": 4.0}], ["clerk", 47.6, -16.4, 0, {"up": 4.0}], ["warden", 50.0, 5.6, -90], ["hound", 37.0, 8.4, -90, {"many": 1}]], "works")
	foes("rolls", [["warden", 39.0, -23.0, 0], ["mail", 35.4, -21.4, 0], ["mail", 42.8, -21.4, 0], ["counsel", 39.0, -25.2, 0], ["drone", 36.0, -26.6, 0, {"many": 1}]], "rolls")
	foes("wax", [["mass", 39.0, 28.6, 180], ["clerk", 42.8, 24.0, 180], ["mail", 35.0, 24.6, 180], ["mail", 41.6, 28.6, 180, {"many": 1}]], "wax")
	checkpoint("works", [22, -4, 30, 4])
	checkpoint("works", [22, -16, 56, 16], {"after": "engine_clear"})
	checkpoint("nave", [60, -6, 66, 6])
	checkpoint("nave", [78, -6, 84.6, 6])

	arena("engine", "works", [34, -5, 44, 5], ["rolls", "wax"], [
		[["mail", 26, 13], ["mail", 52, 13], ["mail", 26, -5.6], ["mail", 52, -5], ["hound", 39, 15.6], ["hound", 39, -12.0], ["warden", 23.4, 0], ["warden", 55, 0]],
		[["officer", 29, 0], ["officer", 47.6, 1.6], ["mass", 39, 12.6], ["drone", 32, 0, 4], ["drone", 46, 0, 4], ["mail", 23, 10], ["mail", 55, 9], ["mail", 39, -10]],
		[["mass", 24, 0], ["mass", 54.4, 0], ["clerk", 31, -16.2, 4], ["clerk", 47, -16.2, 4], ["counsel", 39, 10.6], ["mail", 28, 4], ["mail", 50, 4.4], ["mail", 28, -12.4], ["mail", 49.6, -12], ["hound", 39, -11, 0, {"many": 1}], ["officer", 39, 15.8, 0, {"many": 2}]],
	], {"after": "engine"})


func _governor() -> void:
	var n := int(done("left_gov")) + int(done("right_gov"))
	if n >= 2:
		doors["ledger"].unlock()
		goal("The ledger door is open")
	else:
		goal("One governor left. " + ("Down in the wax" if done("left_gov") else "Up on the gallery"))


func _begin(instant: bool) -> void:
	if instant:
		return
	goal("")
	doors["heart"].seal()
	music_id = ""
	Sfx.music("boss_final_1")
	boss.wake()
	seen_boss.emit(boss, "The Uninsurable")
	boss.gate_gone.connect(_gate)
	boss.refused.connect(func() -> void: Sfx.say("m_506"))
	boss.paid.connect(func() -> void: do("paid"))
	on("paid", _paid)
	on("turned", _turned)
	supply("heart", [[90, -11.6], [90, 11.6], [96, -16], [96, 16], [87.4, 0], [108, -16], [108, 16]], ["toner_pack", "medical_case", "fasteners_large", "canister_crate", "staples_large", "medical_case"], 6.0, "gates_open")
	boss.jammed.connect(_jammed)
	after(9.0, _staff)
	after(6.0, func() -> void: get_parent().hud.tip("pen", "The pens stick when they strike. Stamp one, and the gates fall open", 9.0))


## Whoever is left on the payroll.
func _staff() -> void:
	if done("gates_open") or not player.alive:
		return
	var n := 0
	for e in enemies:
		if is_instance_valid(e) and not e.dead() and e.global_position.x > 85.0:
			n += 1
	if n < 4:
		var sets := [
			[["mail", 91, -13], ["mail", 91, 13], ["mail", 88, 0]],
			[["mail", 91, -13], ["mail", 91, 13], ["hound", 88, 3], ["clerk", 106, 19.2, 3.45]],
			[["mail", 91, -13], ["mail", 91, 13], ["warden", 88, 0], ["hound", 96, 14], ["drone", 98, 0, 5.0], ["clerk", 106, -19.2, 3.45]],
		]
		for q: Array in sets[mini(boss.gone, 2)]:
			summon(q[0], Vector3(q[1], q[3] if q.size() > 3 else 0.0, q[2]))
	after(12.0, _staff)


## Break its pen and it spills what it was holding: whatever you are shortest of.
func _jammed(where: Vector3) -> void:
	var worst := "staples"
	var low := 9.0
	for k: String in Arsenal.AMMO:
		var full: float = float(player.arms.ammo.get(k, 0)) / Arsenal.AMMO[k]
		if full < low:
			low = full
			worst = k
	var what: String = {"staples": "staples_large", "fasteners": "fasteners_large", "canisters": "canister_crate", "toner": "toner_pack"}[worst]
	item("heart", what, where.x - 2.2, where.z)
	item("heart", "toner_cell", where.x - 2.0, where.z + (1.4 if where.z < 0 else -1.4))


func _gate(left: int) -> void:
	match left:
		2:
			Sfx.say("m_503")
			Sfx.say("i_502", 1.6)
		1:
			Sfx.music("boss_final_2")
			Sfx.say("m_504")
			RenderingServer.global_shader_parameter_set("ink_level", 0.95)
		0:
			do("gates_open")
			Sfx.say("i_503")
			Sfx.say("m_505", 1.2)
			goal("Turn the band on the stamp")
			for e in enemies.duplicate():
				if is_instance_valid(e) and not e.dead() and e.global_position.x > 85.0:
					e.die({"by": player, "dir": Vector3.UP, "kind": "blast"})
			_band()


func _band() -> void:
	var u := Band.new()
	u.prompt = "Turn the band"
	u.opt = {"flag": "turned"}
	u.position = boss.to_global(Vector3(0, 1.2, 2.6))
	add_child(u)
	usables.append(u)


class Band extends Usable:
	func use(_p: Player) -> void:
		used = true
		Game.level.do("turned")


func _turned(_instant: bool) -> void:
	player.arms.turn_band(true)
	Sfx.play("valve", 0.0, 1.2)
	Sfx.play("ui_stamp", 0.0)
	goal("Stamp the page")
	get_parent().hud.tip("page", "%s   Stamp the page" % Game.key_name("stamp"), 14.0)


## Everything it never paid.
func _paid(_instant: bool) -> void:
	over = false
	player.frozen = false
	goal("")
	Sfx.quiet()
	Sfx.music("")
	Fx.shake = 1.0
	hitstop(0.25)
	var page: Vector3 = boss.rig.spot("page_spot")
	Fx.stamp_mark(page + Vector3.UP * 0.06, Vector3.UP, 1.0, true)
	Fx.flash(page + Vector3.UP * 1.5, Color("fff2d8"), 40.0, 40.0, 2.4)
	Sfx.play("stamp_execute", 6.0, 0.8)
	after(1.6, func() -> void: Sfx.say("m_507"))
	after(7.0, func() -> void: Sfx.say("i_504"))
	after(0.6, func() -> void: Sfx.at("uninsurable_death", boss.centre(), 5.0, 1.0, 4.0))
	# The red goes out of the walls, the light comes up, and the word runs round the room.
	create_tween().tween_method(func(k: float) -> void: RenderingServer.global_shader_parameter_set("ink_level", k), 0.95, 0.0, 5.0)
	create_tween().tween_method(func(k: float) -> void:
		RenderingServer.global_shader_parameter_set("fill_light", Vector3(1.0, 0.86, 0.66) * k)
		env.environment.volumetric_fog_density = 0.0075 + k * 0.012, 0.1, 0.62, 10.0).set_trans(Tween.TRANS_SINE)
	var rng := RandomNumberGenerator.new()
	rng.seed = 41309226
	for i in 90:
		after(1.6 + 8.5 * pow(i / 90.0, 0.55), func() -> void:
			# Mostly where you are looking.
			var eye := player.eye()
			var a := player.yaw + (rng.randfn(0.0, 0.55) if i % 4 else rng.randf() * TAU)
			var to := eye + Vector3(-sin(a), rng.randf_range(-0.16, 0.42), -cos(a)) * 60.0
			var h := Combat.ray(self, eye, to)
			if not h.is_empty():
				var far: float = eye.distance_to(h.position)
				Fx.stamp_mark(h.position + h.normal * 0.02, h.normal, clampf(far * 0.26, 1.2, 5.5) * rng.randf_range(0.7, 1.2), true, 5.0)
				Sfx.at("stamp_execute" if i < 12 else "stamp_hit", h.position, -1.0, rng.randf_range(0.8, 1.2), 3.0)
				Fx.shake = maxf(Fx.shake, 0.12)
				if i % 3 == 0:
					Fx.burst("paper_big", h.position + h.normal * 0.4, h.normal, 1.6))
	for i in 14:
		after(1.0 + i * 0.6, func() -> void: Fx.burst("paper_big", boss.to_global(Vector3(rng.randf_range(-3, 3), rng.randf_range(3, 8), 2.0)), boss.forward() + Vector3.UP, 2.4))
	after(11.5, func() -> void: get_parent().hud.fade_out(2.4))
	after(14.2, complete)


func _process(dt: float) -> void:
	super(dt)
	for g: Array in _gears:
		if g[1] != 0.0:
			g[2] = (g[2] as Basis) * Basis(Vector3.BACK, g[1] * dt)
			g[0].basis = g[2]
