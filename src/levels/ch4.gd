extends Level
## IV. The Underwriting Floor. Walnut, marble and good manners, sixty storeys up in the rain.
## The table comes apart. So does the man who runs it.

const WARM := Color("ffcf94")
const GREEN := Color("bfe8c8")
const NIGHT := Color("8fb0e0")

var _boss: Enemy
var _rising := false
var _called := false  ## the talking is over, and the meeting only waits for you to be in the room


func plan() -> void:
	look = {"sky": Color("0b1019"), "fog": 0.009, "fog_color": Color("d9c6a8"), "ambient": Color("a99a86"), "ambient_energy": 0.3, "exposure": 1.42, "fill_color": Color("d8c0a0"), "fill": 0.11, "saturation": 1.1}
	b.room("lift", [-4, -2, 0, 2], 0, 3.6, "exec", {"bare": true})
	b.room("hall", [0, -6, 28, 6], 0, 5.0, "exec")
	b.room("pool", [2, -24, 26, -6], 0, 4.0, "exec", {"floor": "carpet"})
	b.room("trophy", [26, -17, 34, -8], 0, 3.2, "exec", {"floor": "carpet_red"})
	b.room("lounge", [4, 6, 24, 20], 0, 4.2, "exec", {"floor": "carpet_red"})
	b.room("terrace", [4, 20, 46, 32], 0, 11, "yard", {"parapet": 1.15, "floor": "terrazzo", "wall": "concrete_dark"})
	b.room("legal", [28, 4, 44, 20], 0, 4.6, "exec", {"floor": "carpet"})
	b.room("ante", [28, -4, 46, 4], 0, 5.0, "exec")
	b.room("cell", [38, -9, 44, -4], 0, 2.8, "exec", {"floor": "carpet_red"})
	b.room("board_n", [[46, -5], [46, -10], [54, -18], [72, -18], [80, -10], [80, -5]], 0, 8.0, "exec")
	b.room("board_s", [[46, 5], [80, 5], [80, 10], [72, 18], [54, 18], [46, 10]], 0, 8.0, "exec")
	b.room("board_w", [46, -5, 58, 5], 0, 8.0, "exec")
	b.room("board_e", [68, -5, 80, 5], 0, 8.0, "exec")
	b.room("shaft", [58, -5, 68, 5], -14, 22.0, "exec", {"wall": "concrete_dark", "floor": "steel_dark", "bare_ceiling": true})
	b.room("balcony", [80, -10, 88, 10], 0, 11, "yard", {"parapet": 1.15, "floor": "terrazzo", "wall": "concrete_dark"})
	for q: Array in [["board_n", "board_w"], ["board_n", "board_e"], ["board_n", "shaft"], ["board_s", "board_w"], ["board_s", "board_e"], ["board_s", "shaft"], ["board_w", "shaft"], ["board_e", "shaft"]]:
		b.link(q[0], q[1])

	set_meta("d", {
		"in": b.door("lift", "hall", Vector2(0, 0), 2.6, 2.8, {"frame": "brass"}),
		"pool": b.door("hall", "pool", Vector2(14, -6), 2.4, 2.8, {"frame": "brass"}),
		"trophy": b.door("pool", "trophy", Vector2(26, -12.4), 2.2, 2.4, {"casing": 0.0}),
		"lounge": b.door("hall", "lounge", Vector2(14, 6), 2.4, 2.8, {"frame": "brass"}),
		"terrace": b.door("lounge", "terrace", Vector2(14, 20), 2.4, 2.8, {"frame": "brass"}),
		"legal": b.door("terrace", "legal", Vector2(36, 20), 2.4, 2.8, {"frame": "brass"}),
		"back": b.door("legal", "ante", Vector2(36, 4), 2.4, 2.8, {"frame": "brass"}),
		"ante": b.door("hall", "ante", Vector2(28, 0), 2.8, 3.2, {"frame": "brass"}),
		"cell": b.door("ante", "cell", Vector2(41, -4), 1.6, 2.4, {"casing": 0.0}),
		"board": b.door("ante", "board_w", Vector2(46, 0), 3.0, 3.6, {"frame": "brass"}),
		"bal_n": b.door("board_n", "balcony", Vector2(80, -7.5), 2.4, 3.0, {"frame": "brass"}),
		"bal_s": b.door("board_s", "balcony", Vector2(80, 7.5), 2.4, 3.0, {"frame": "brass"}),
	})
	for q: Array in [["lounge", "terrace", 8.6], ["lounge", "terrace", 19.4], ["legal", "terrace", 31.4], ["legal", "terrace", 40.8]]:
		b.window(q[0], q[1], Vector2(q[2], 20), 5.0, 2.7, 0.5, {"frame": "brass_dark"})
	b.window("board_e", "balcony", Vector2(80, 0), 8.0, 5.4, 0.5, {"frame": "brass_dark", "bars": 5, "opens": "rage"})

	# The rim of the pit.
	for q: Array in [[57.9, -5.1, 68.1, -4.98], [57.9, 4.98, 68.1, 5.1], [57.9, -5, 58.02, 5], [67.98, -5, 68.1, 5]]:
		b.block("shaft", q, -0.5, 0.012, "brass")
	# Beams across the boardroom, over the columns.
	for z: float in [-9.0, 9.0]:
		b.block("board_n" if z < 0 else "board_s", [49.0, z - 0.3, 77.0, z + 0.3], 7.5, 8.0, "walnut")
	for z: float in [-13.4, 13.4]:
		b.block("board_n" if z < 0 else "board_s", [52.0, z - 0.3, 74.0, z + 0.3], 7.5, 8.0, "walnut")

	start_pos = Vector3(-1.8, 0.05, 0)
	start_yaw = deg_to_rad(-90)
	music_id = "ch4"
	objective = "Find the boardroom"


func _portrait(room: String, side: String, along: float, plate: String, roll := 0.0) -> void:
	wall(room, "portrait_frame", side, along, {"up": 2.25, "solid": "", "roll": roll})
	var r: Rect2 = b.rooms[room].aabb
	var z := r.position.y + 0.19 if side == "n" else r.end.y - 0.19
	text(room, plate, Vector3(along, 1.02, z), 0 if side == "n" else 180, 0.055, Color("d8b26a"))


## A half of the floor, with half a table on it, hinged at the edge of the pit.
func _leaf(id: String, s: float) -> Mover:
	var m := mover(id, "shaft", 63, s * 5.0, 14.0)
	m.box("marble_black", Vector3(9.98, 0.24, 4.99), Vector3(0, -0.12, -s * 2.5), 0.01)
	m.box("brass", Vector3(9.98, 0.03, 0.05), Vector3(0, -0.012, -s * 4.96), 0.004, false)
	m.model("props/boardroom_table_" + ("l" if s < 0 else "r"), Vector3(0, 0, -s * 4.35))
	for i in 5:
		var c := m.model("props/exec_chair", Vector3(-3.0 + i * 1.5, 0, -s * 3.1 + randf_range(-0.1, 0.25) * s), (0.0 if s > 0 else 180.0) + randf_range(-14, 14), false)
		c.set_meta("chair", true)
	return m


func furnish() -> void:
	var d: Dictionary = get_meta("d")
	door("in", d["in"], {"stay": true})
	door("pool", d.pool)
	door("lounge", d.lounge)
	door("terrace", d.terrace, {"locked": true, "say": "Closed for the weather. The release is in the typing pool"})
	door("legal", d.legal)
	door("back", d.back, {"key": "yellow"})
	door("ante", d.ante, {"key": "yellow"})
	door("board", d.board)
	door("bal_n", d.bal_n, {"locked": true, "say": "Not in this weather"})
	door("bal_s", d.bal_s, {"locked": true, "say": "Not in this weather"})
	skyline(Vector3(44, 0, 10), 105.0)
	storm("terrace")
	storm("balcony")

	# The long hall.
	prop("lift", "lift_cage", -1.9, 0, 90, {"solid": "mesh", "nav": false})
	bulb("lift", -1.6, 0, 2.5, Color("ffe8c8"), 1.6, 6.0, true)
	for x: float in [4.6, 10.0, 18.0, 23.4]:
		for z: float in [-4.3, 4.3]:
			prop("hall", "marble_column", x, z)
	for x: float in [7.2, 20.8]:
		prop("hall", "chandelier", x, 0, x * 7.0, {"up": 5.0, "solid": ""})
		bulb("hall", x, 0, 3.7, WARM, 2.8, 12.0, true)
	prop("hall", "chandelier", 14.0, 0, 20, {"up": 5.0, "solid": ""})
	bulb("hall", 14, 0, 3.7, WARM, 1.6, 9.0)
	for q: Array in [["n", 2.6, "RETAINED 1974"], ["n", 7.3, "RETAINED 1981"], ["n", 20.7, "RETAINED 1987"], ["n", 25.8, "RETAINED 1990"], ["s", 2.6, "RETAINED 1996"], ["s", 7.3, "RETAINED 2003"], ["s", 20.7, "RETAINED 2008"], ["s", 25.8, "RETAINED TONIGHT"]]:
		_portrait("hall", q[0], q[1], q[2], 0.0 if q[1] < 25 else 3.0)
	for q: Array in [["n", 11.4], ["n", 16.6], ["s", 11.4], ["s", 16.6]]:
		wall("hall", "credenza", q[0], q[1] + (-0.3 if q[1] < 14 else 0.3))
	prop("hall", "bronze_mark", 27.7, -3.7, -90, {"up": 2.6, "scale": 0.7, "solid": ""})
	for z: float in [-5.0, 5.0]:
		prop("hall", "potted_plant", 0.9, z, z * 30.0)
	barrel("hall", 26.6, 5.0)

	# The typing pool.
	for x: float in [5.0, 8.6, 19.4, 23.0]:
		for z: float in [-9.6, -13.4, -17.2, -21.0]:
			var turned := x < 14
			prop("pool", "desk", x, z, 90 if turned else -90)
			prop("pool", "desk_clutter_" + ["a", "b", "c"][int(x + absf(z)) % 3], x, z, 90 if turned else -90, {"up": 0.755, "solid": ""})
			prop("pool", "office_chair", x + (-0.9 if turned else 0.9), z + 0.1, 90.0 + (0.0 if turned else 180.0) + sin(x * z) * 40.0, {"solid": ""})
	prop("pool", "calculator_engine", 14.0, -15.4, 0)
	for q: Array in [[14.0, -15.0], [6.8, -11.6], [21.2, -19.2]]:
		bulb("pool", q[0], q[1], 3.0, WARM, 3.2 if q[0] == 14.0 else 2.3, 10.0, q[0] == 14.0)
	for q: Array in [[8.6, -21.0], [5.0, -13.4], [19.4, -9.6], [23.0, -17.2]]:
		bulb("pool", q[0], q[1] + 0.2, 1.3, GREEN, 0.9, 3.4)
	for x: float in [4.0, 24.0]:
		wall("pool", "filing_cabinet", "n", x)
		wall("pool", "filing_cabinet", "n", x + 0.55)
	prop("pool", "paper_pile_c", 11.0, -20.6, 40, {"solid": ""})
	prop("pool", "paper_drift", 24.4, -7.6, 180, {"solid": ""})
	prop("pool", "paper_pile_b", 17.0, -10.0, 10, {"solid": ""})
	switch_("pool", "control_panel", 14.0, -23.78, 0, "Release the terrace doors", "released", {"up": 0.6, "point": 0.6, "out": 0.5, "solid": ""})
	sign_("pool", "TERRACE DOORS", Vector3(14, 2.45, -23.8), 0, 0.2, "brass_dark", Color("111214"))
	clog("trophy", 27.2, -12.4, 90)
	for z: float in [-15.4, -14.0, -10.8, -9.4]:
		wall("trophy", "trophy_case", "e", z)
	for x: float in [29.0, 31.6]:
		wall("trophy", "trophy_case", "n", x)
		wall("trophy", "framed_award", "s", x, {"up": 1.7, "solid": ""})
	bulb("trophy", 31, -12.4, 2.7, WARM, 1.6, 6.0, true)

	# The lounge.
	for q: Array in [[8.0, 10.6, 0], [8.0, 14.6, 180], [20.0, 10.6, 0], [20.0, 14.6, 180]]:
		prop("lounge", "sofa", q[0], q[1], q[2])
	for x: float in [8.0, 20.0]:
		prop("lounge", "coffee_table", x, 12.6, 0)
		prop("lounge", "armchair", x - 2.4, 12.6, 90)
		prop("lounge", "armchair", x + 2.4, 12.6, -90)
		prop("lounge", "floor_lamp_brass", x + 1.9, 10.3, x * 40.0)
		bulb("lounge", x + 1.9, 10.4, 1.5, WARM, 2.2, 7.0)
		bulb("lounge", x, 12.8, 3.0, WARM, 2.2, 9.5, x < 10)
	prop("lounge", "globe_bar", 22.6, 7.4, -120)
	wall("lounge", "credenza", "w", 9.0)
	wall("lounge", "credenza", "e", 16.6)
	for x: float in [7.0, 19.0]:
		prop("lounge", "chandelier", x + (1 if x < 10 else 1), 12.8, 0, {"up": 4.2, "solid": "", "scale": 0.8})
	for x: float in [6.4, 9.6, 18.4, 21.0]:
		_portrait("lounge", "n", x, "RETAINED")
	for x: float in [5.0, 23.0]:
		prop("lounge", "potted_plant", x, 19.0, x * 9.0)

	# The terrace, in the rain.
	for q: Array in [[10.0, 27.6], [22.0, 23.4], [30.0, 28.4], [41.0, 24.6]]:
		b_planter(q[0], q[1])
	for q: Array in [[17.6, 29.4, 90], [36.0, 29.8, 80]]:
		prop("terrace", "generator", q[0], q[1], q[2])
	for q: Array in [[25.8, 30.6], [6.2, 30.2], [44.4, 21.6]]:
		barrel("terrace", q[0], q[1])
	for q: Array in [[14, 20.4], [36, 20.4]]:
		spot("terrace", Vector3(q[0], 4.4, q[1]), Vector3(q[0], 0, q[1] + 3.0), WARM, 16.0, 11.0, 62.0, q[0] == 14)
	for q: Array in [[5.0, 31.2], [25.6, 31.4], [45.2, 31.2]]:
		bulb("terrace", q[0], q[1], 1.9, Color("ff4a3c"), 1.4, 7.0)
	bulb("terrace", 25.6, 25.8, 5.0, NIGHT, 1.6, 15.0)
	text("terrace", "RED LEDGER MUTUAL", Vector3(25.8, 7.6, 20.3), 0, 1.5, Color(2.2, 0.12, 0.1), {"shaded": false}).visibility_range_end = 0.0
	for x: float in [18.0, 33.6]:
		b_wall_block(x)

	# Legal.
	for z: float in [6.0, 9.4, 12.8, 16.2]:
		wall("legal", "archive_shelf", "w", z)
		wall("legal", "archive_shelf", "e", z)
	prop("legal", "reading_table", 36, 10.4, 0)
	prop("legal", "reading_table", 36, 14.6, 0)
	for q: Array in [[32.0, 12.4], [40.0, 12.4]]:
		prop("legal", "card_catalogue", q[0], q[1] - 0.4, 0)
		prop("legal", "card_catalogue", q[0], q[1] - 0.44, 180)
	for q: Array in [[36, 10.4], [36, 14.6]]:
		bulb("legal", q[0], q[1], 1.6, GREEN, 1.5, 5.5)
	prop("legal", "chandelier", 36, 12.5, 0, {"up": 4.6, "solid": "", "scale": 0.9})
	bulb("legal", 36, 12.5, 3.4, WARM, 2.0, 11.0, true)
	paper("legal", 35.76, 14.75, 0.775, 0, "minutes")
	item("legal", "card_yellow", 36.0, 7.0, {"flag": "card", "need": "legal_clear"})

	# The way in.
	for x: float in [31.4, 43.0]:
		for z: float in [-2.9, 2.9]:
			prop("ante", "marble_column", x, z)
	for x: float in [32.0, 42.0]:
		prop("ante", "chandelier", x, 0, x, {"up": 5.0, "solid": ""})
		bulb("ante", x, 0, 3.7, WARM, 2.2, 10.0, x > 40)
	for q: Array in [["n", 29.6, "RETAINED 1974"], ["n", 34.4, "RETAINED 1974"], ["s", 29.6, "RETAINED 1974"], ["s", 40.0, "RETAINED 1974"]]:
		_portrait("ante", q[0], q[1], q[2])
	wall("ante", "credenza", "n", 37.2)
	paper("ante", 37.2, -3.4, 1.07, 0, "vacancy")
	var panel := mover("panel", "ante", 41, -3.86)
	panel.box("walnut", Vector3(1.9, 2.6, 0.08), Vector3(0, 1.3, 0), 0.006)
	panel.model("props/portrait_frame", Vector3(0, 1.5, 0.045), 0.0, false).rotation.z = 0.06
	panel.on_stamp = func() -> void: do("portrait")
	ink("ante", "HE ALWAYS HATED THIS ONE", Vector3(41, 3.0, -3.8), 0, 0.16, 0.0, 4.0)
	bulb("cell", 41, -6.6, 2.4, Color("ff9a5a"), 1.4, 5.0)
	wall("cell", "archive_shelf", "n", 41)
	item("cell", "emergency_reserve", 41, -7.2, {"jump": true})
	item("cell", "rapid_authority", 43, -6.0)
	item("cell", "toner_pack", 39, -6.0)
	secret("cell", [38.2, -8.8, 43.8, -4.6])

	# The boardroom.
	_leaf("leaf_n", -1.0)
	_leaf("leaf_s", 1.0)
	var pf := mover("lift", "shaft", 63, 0, 0.6, 0.0, false)
	pf.box("steel_dark", Vector3(9.9, 0.4, 9.9), Vector3(0, -0.2, 0), 0.02)
	for s: float in [-1.0, 1.0]:
		pf.box("hazard", Vector3(9.9, 0.02, 0.4), Vector3(0, 0.004, s * 4.72), 0.0, false)
		pf.box("hazard", Vector3(0.4, 0.02, 9.1), Vector3(s * 4.72, 0.004, 0), 0.0, false)
	for q: Array in [[52, -9], [52, 9], [74, -9], [74, 9], [58, -13.4], [68, -13.4], [58, 13.4], [68, 13.4]]:
		prop("board_n" if q[1] < 0 else "board_s", "marble_column", q[0], q[1], 0, {"scale": 1.5})
	var all_mask := 0x7FFFF if RenderingServer.get_current_rendering_method() == "gl_compatibility" else 0xFFFFFFFF
	for q: Array in [["board_n", 56, -9, true], ["board_n", 70, -9, false], ["board_s", 56, 9, false], ["board_s", 70, 9, true]]:
		prop(q[0], "chandelier", q[1], q[2], q[1], {"up": 7.5, "solid": "", "scale": 1.5})
		bulb(q[0], q[1], q[2], 5.2, WARM, 6.0, 17.0, q[3]).light.light_cull_mask = all_mask
	spot("shaft", Vector3(63, 7.8, 0.2), Vector3(63, 0, 0), Color("ffe2b8"), 34.0, 18.0, 52.0).light.light_cull_mask = all_mask
	prop("board_e", "bronze_mark", 79.7, 0, -90, {"up": 6.9, "scale": 0.4, "solid": ""})
	for q: Array in [["board_n", "n", 58.0], ["board_n", "n", 63.0], ["board_n", "n", 68.0], ["board_s", "s", 58.0], ["board_s", "s", 63.0], ["board_s", "s", 68.0]]:
		wall(q[0], "portrait_frame", q[1], q[2], {"up": 3.0, "solid": "", "scale": 1.5})
	for q: Array in [["board_n", "n", 60.5], ["board_n", "n", 65.5], ["board_s", "s", 60.5], ["board_s", "s", 65.5]]:
		wall(q[0], "credenza", q[1], q[2])
	prop("board_w", "credenza", 46.24, 3.4, 90)
	phone("board_w", 46.55, 3.3, 1.07, 90, ["i_401", "i_402"], {"flag": "told", "now": true})
	bulb("balcony", 84, 0, 6.0, NIGHT, 2.0, 14.0)

	for q: Array in [["hall", "staples_large", 26.4, -4.8], ["hall", "medical_case", 1.4, 3.6], ["hall", "floor_plan", 12.6, -4.6], ["hall", "goodwill_token", 21.0, -4.9], ["hall", "goodwill_token", 21.0, 4.9],
			["pool", "fasteners_large", 3.2, -7.4], ["pool", "staples_large", 24.6, -22.8], ["pool", "toner_pack", 3.2, -22.6], ["pool", "canister_crate", 14.0, -19.6], ["pool", "medical_case", 11.4, -8.0], ["pool", "vest", 16.8, -22.6], ["pool", "bandage", 21.2, -15.2],
			["trophy", "cat_suit", 32.0, -12.4], ["trophy", "goodwill_token", 30.0, -9.6], ["trophy", "goodwill_token", 30.0, -15.0],
			["lounge", "medical_case", 5.0, 7.4], ["lounge", "staples_large", 14.0, 12.6], ["lounge", "fasteners_large", 23.0, 12.0], ["lounge", "toner_cell", 4.9, 17.2], ["lounge", "bandage", 14.0, 16.4],
			["terrace", "canister_crate", 5.4, 22.0], ["terrace", "staples_large", 25.6, 25.4], ["terrace", "fasteners_large", 33.0, 30.8], ["terrace", "medical_case", 17.6, 26.6], ["terrace", "medical_case", 44.6, 30.2], ["terrace", "toner_pack", 27.0, 21.4], ["terrace", "binder", 38.6, 30.8],
			["legal", "medical_case", 29.8, 18.8], ["legal", "staples_large", 42.4, 18.8], ["legal", "toner_pack", 42.4, 5.6], ["legal", "fasteners_large", 29.8, 5.6], ["legal", "canister", 36.0, 12.4],
			["ante", "medical_case", 45.0, 3.2], ["ante", "medical_case", 45.0, -3.2], ["ante", "staples_large", 43.0, 1.6], ["ante", "fasteners_large", 43.0, -1.6], ["ante", "canister_crate", 37.2, 3.2], ["ante", "toner_pack", 34.0, 3.2], ["ante", "vest", 34.0, -3.2],
			["board_w", "staples_large", 47.6, -6.4], ["board_n", "toner_pack", 63.0, -16.4], ["board_s", "fasteners_large", 63.0, 16.4], ["board_n", "medical_case", 77.8, -10.0], ["board_s", "medical_case", 77.8, 10.0], ["board_n", "canister_crate", 54.6, -15.6], ["board_s", "staples_large", 54.6, 15.6],
			["balcony", "emergency_reserve", 86.0, 0.0], ["balcony", "canister_crate", 86.0, -6.0], ["balcony", "toner_pack", 86.0, 6.0]]:
		item(q[0], q[1], q[2], q[3])
	secret("trophy", [28.4, -16.8, 33.8, -8.2])
	secret("terrace", [37.0, 29.6, 40.4, 31.8])


## A stone box with something dead in it.
func b_planter(x: float, z: float) -> void:
	var g := Geo.new()
	for q: Array in [[0, -0.62, 3.4, 0.16], [0, 0.62, 3.4, 0.16], [-1.62, 0, 0.16, 1.1], [1.62, 0, 0.16, 1.1]]:
		g.box("marble_black", Transform3D(Basis(), at("terrace", x + q[0], z + q[1], 0.4)), Vector3(q[2], 0.8, q[3]), 0.02, "stone")
	g.box("char", Transform3D(Basis(), at("terrace", x, z, 0.33)), Vector3(3.1, 0.66, 1.1), 0.0, "stone")
	g.build(b.rooms["terrace"].node, b.rooms["terrace"].layer)
	g.build_body(b.rooms["terrace"].node)
	for i in 2:
		prop("terrace", "potted_plant", x - 0.8 + i * 1.6, z, x * 50.0 + i * 130.0, {"up": 0.42, "solid": ""})


## Lift housings, so the long terrace is three places and not one.
func b_wall_block(x: float) -> void:
	var g := Geo.new()
	g.box("concrete", Transform3D(Basis(), at("terrace", x, 23.4, 1.5)), Vector3(3.0, 3.0, 2.4), 0.04, "stone")
	g.box("steel_dark", Transform3D(Basis(), at("terrace", x, 23.4, 3.06)), Vector3(3.3, 0.14, 2.7), 0.02, "metal")
	g.build(b.rooms["terrace"].node, b.rooms["terrace"].layer)
	g.build_body(b.rooms["terrace"].node)
	prop("terrace", "ceiling_vent", x, 24.62, 0, {"up": 1.6, "tilt": 90.0, "solid": "", "scale": 1.6})


# ------------------------------------------------------------------ what happens

func story() -> void:
	Sfx.prepare_web_loops(self, ["amb/exec", "amb/storm", "music/boss_director"])
	Sfx.ambience("exec", -6.0)
	RenderingServer.global_shader_parameter_set("ink_level", 0.26)
	zone("hall", [1, -5.6, 27.6, 5.6], func() -> void: Sfx.say("m_401"))
	zone("hall", [21, -5, 27.6, 5], func() -> void: goal("The boardroom needs yellow access. Legal has it, across the terrace"))
	on("released", _released)
	on("legal_clear", func(_i: bool) -> void: goal("Take the yellow card"))
	on("card", func(_i: bool) -> void: goal("Go to the boardroom"))
	on("portrait", func(i: bool) -> void: movers["panel"].go(Vector3(0, -2.75, 0), 1.6, i))
	on("meeting", _meeting)
	on("director_clear", _vacant)
	zone("terrace", [5, 20.6, 45, 31.6], func() -> void: Sfx.ambience("storm", -3.0))
	zone("legal", [29, 5, 43, 18.6], func() -> void: Sfx.ambience("exec", -6.0))
	zone("board_w", [50, -4.8, 57.8, 4.8], func() -> void: after(16.0 if not done("told") else 7.0, _call_in))
	on("told", func(i: bool) -> void:
		if not i:
			after(12.0, _call_in))
	ink("hall", "EXCLUDED: EVERYONE", Vector3(27.7, 4.3, 0), -90, 0.42)
	ink("pool", "TYPE NOTHING YOU WOULD NOT WANT TRUE", Vector3(14, 3.5, -6.3), 180, 0.26, 0.0, 14.0)
	ink("lounge", "PLEASE MAKE YOURSELF AT LOSS", Vector3(14, 3.6, 6.3), 0, 0.24)
	ink("legal", "WITHOUT PREJUDICE   WITHOUT PREJUDICE   WITHOUT", Vector3(36, 4.1, 4.3), 0, 0.2, 0.0, 12.0)

	foes("hall", [["mail", 12.0, -2.0, -90], ["mail", 13.4, 2.4, -90], ["officer", 22.0, 0.0, -90], ["clerk", 24.6, -3.0, -90, {"many": 1}]], "hall")
	foes("pool", [["mail", 6.8, -9.6, 0], ["mail", 21.2, -10.8, 0], ["warden", 11.0, -12.0, 20], ["clerk", 17.6, -20.6, -20], ["mail", 6.8, -18.4, 40], ["warden", 21.2, -21.4, -40, {"many": 1}]], "pool")
	foes("hall", [["hound", 8.0, 1.6, 90], ["officer", 14.0, 0.0, 180], ["mail", 20.0, -2.0, -90]], "return", "released")
	foes("lounge", [["mass", 14.0, 13.8, 180], ["mail", 5.6, 16.4, 150], ["mail", 22.4, 16.4, 210], ["warden", 22.0, 9.4, -90, {"many": 1}]], "lounge")
	checkpoint("hall", [8, -3, 20, 3], {"after": "released"})
	checkpoint("terrace", [32, 20.6, 40, 25], {"after": "terrace_clear"})
	checkpoint("ante", [38, -3.4, 45.6, 3.4])

	arena("pool", "pool", [9.5, -23.6, 18.5, -20.4], ["pool"], [
		[["mail", 4.0, -7.4], ["mail", 24.6, -8.6], ["warden", 14.0, -8.6], ["drone", 8.0, -12.0], ["drone", 20.4, -14.0]],
		[["officer", 14.0, -9.0], ["hound", 6.8, -20.0], ["hound", 21.2, -12.0], ["clerk", 21.2, -22.8, 0, {"many": 1}]],
	], {"after": "released"})
	arena("terrace", "terrace", [16, 21, 30, 31.6], ["terrace", "legal"], [
		[["drone", 10.0, 24.0], ["drone", 32.0, 26.0], ["drone", 25.0, 30.0], ["hound", 40.0, 27.6], ["hound", 7.0, 25.0]],
		[["officer", 38.4, 22.8], ["mass", 8.0, 23.0], ["clerk", 27.6, 31.0], ["drone", 41.0, 28.0], ["mail", 20.0, 31.0, 0, {"many": 1}]],
		[["officer", 11.0, 30.0], ["officer", 40.0, 30.0, 0, {"many": 1}], ["warden", 24.6, 22.0], ["drone", 16.0, 26.0], ["drone", 34.0, 25.6], ["hound", 44.0, 27.0]],
	])
	arena("legal", "legal", [29.4, 6, 42.6, 17.6], ["legal"], [
		[["mail", 31.0, 7.6], ["mail", 41.0, 7.6], ["warden", 36.0, 17.4], ["mail", 33.6, 17.4], ["counsel", 36.0, 6.0]],
		[["officer", 30.6, 17.6], ["clerk", 41.0, 17.0], ["mail", 31.0, 10.0], ["mail", 41.0, 10.0], ["counsel", 38.6, 6.0], ["hound", 36.0, 12.4, 0, {"many": 2}]],
	])
	foes("ante", [["officer", 40.0, -1.6, -90], ["officer", 40.0, 1.6, -90, {"many": 1}]], "ante", "card")


func _released(instant: bool) -> void:
	doors["terrace"].unlock(instant)
	goal("The terrace is open. Go through the lounge")
	if not instant:
		dim(["pool"], 0.25, 1.0)


func _call_in() -> void:
	_called = true
	if not done("meeting") and not _inside(player):
		goal("Go to the boardroom")


## The doors shut behind you, never in front of you. A dash can still beat them as they close, so whoever ends up
## on the wrong side is let back in.
func _mind_the_doors() -> void:
	var d: Door = doors["board"]
	if not done("meeting"):
		if _inside(player, 1.6):
			do("meeting")
	elif d.sealed:
		if not _inside(player):
			d.release()
	elif _inside(player, 1.6) and (not is_instance_valid(_boss) or _inside(_boss, 2.4)):
		d.seal()


## In the boardroom, and at least so far from its doors.
func _inside(who: Node3D, clear := 0.0) -> bool:
	var at: Vector3 = who.global_position - doors["board"].global_position
	return at.x > 0.0 and Vector2(at.x, at.z).length() > clear


## The floor of the boardroom is a lid.
func _meeting(instant: bool) -> void:
	var n: Mover = movers["leaf_n"]
	var s: Mover = movers["leaf_s"]
	var lift: Mover = movers["lift"]
	if instant:
		for m: Mover in [n, s]:
			m.go(Vector3.DOWN * 40.0, 0.1, true)
		lift.go(Vector3.UP * 13.4, 0.1, true)
		return
	goal("")
	doors["board"].seal()
	Sfx.quiet()
	Sfx.music("")
	Sfx.at("table_split", Vector3(63, 0, 0), 6.0, 1.0, 3.0)
	Fx.jolt(Vector3(63, 0, 0), 1.0, 40.0)
	var drop := func(m: Mover) -> void:
		m.go(Vector3.DOWN * 26.0, 1.3, false, Vector3.ZERO, func() -> void:
			m.visible = false
			m.collision_layer = 0)
	n.go(Vector3.ZERO, 1.7, false, Vector3(deg_to_rad(86), 0, 0), drop.bind(n))
	s.go(Vector3.ZERO, 1.7, false, Vector3(deg_to_rad(-86), 0, 0), drop.bind(s))
	after(1.0, func() -> void: Fx.burst("dust", Vector3(63, -1, 0), Vector3.UP, 5.0))
	after(2.6, func() -> void:
		Sfx.music("boss_director")
		for z: float in [-4.0, 0.0, 4.0]:
			Fx.burst("smoke", Vector3(63, -3, z), Vector3.UP, 2.0))
	after(3.2, func() -> void:
		_boss = foe("director", 63, 0, -13.2, -90)
		_boss.need = "risen"
		_rising = true
		lift.go(Vector3.UP * 13.4, 5.0, false, Vector3.ZERO, func() -> void:
			_rising = false
			do("risen")
			_boss.wake()
			seen_boss.emit(_boss, "The Regional Director")
			Sfx.say("d_401"))
		_boss.gone.connect(func(_e: Enemy) -> void: do("director_clear"))
		_boss.phase_two.connect(_rage)
		supply("board_w", [[48.0, 6.6], [48.0, -6.6], [63, -16.4], [63, 16.4], [78.4, 4.0], [78.4, -4.0]], ["staples_large", "fasteners_large", "medical_case", "toner_pack", "canister_crate"], 11.0, "director_clear"))
	after(20.0, _help)


func _physics_process(dt: float) -> void:
	super(dt)
	if _called and player.alive and not done("director_clear"):
		_mind_the_doors()
	if _rising and is_instance_valid(_boss):
		_boss.global_position.y = movers["lift"].global_position.y + 0.04
		_boss.velocity = Vector3.ZERO


## He never works alone. They are also where your health comes from.
func _help() -> void:
	if done("director_clear") or not player.alive:
		return
	var n := 0
	for e in enemies:
		if is_instance_valid(e) and not e.dead() and e != _boss and e.global_position.x > 46.0:
			n += 1
	if n < 3:
		var set_: Array = [["mail", 50, -11], ["mail", 50, 11], ["mail", 76, 0]] if not done("rage") else [["mail", 50, 11], ["mail", 50, -11], ["hound", 76, 0], ["warden", 63, 15.6]]
		for q: Array in set_:
			summon(q[0], Vector3(q[1], 0, q[2]))
	after(13.0, _help)


func _rage() -> void:
	do("rage")
	Sfx.say("d_402")
	doors["bal_n"].unlock()
	doors["bal_s"].unlock()
	doors["bal_n"].hold_open()
	doors["bal_s"].hold_open()
	Sfx.ambience("storm", -4.0)
	Sfx.play("thunder", 0.0)
	dim(["board_n", "board_s"], 0.35, 0.4)
	_blow_in()
	for q: Array in [["officer", 77.0, -8.0], ["officer", 77.0, 8.0]]:
		summon(q[0], Vector3(q[1], 0, q[2]))


## The storm comes in through the big window, one pane after another.
func _blow_in() -> void:
	var i := 0
	for k in breakables:
		if k.get_meta("window", "") == "board_e-balcony":
			after(0.12 + i * 0.09, func() -> void: smash(k, {"by": null, "dir": Vector3(-1.0, 0.1, 0.0), "kind": "blast"}))
			i += 1
	after(0.2, func() -> void:
		Fx.jolt(player.global_position, 0.5)
		Fx.flash(Vector3(76.5, 3.4, 0), Color("cfe2ff"), 14.0, 20.0, 0.5)  # lightning, and it shows the glass
		for z: float in [-3.0, 0.0, 3.0]:
			Fx.burst("paper_big", Vector3(78.0, 1.6, z), Vector3.LEFT, 1.6))


func _vacant(instant: bool) -> void:
	doors["board"].release(instant)
	if instant:
		return
	Sfx.quiet()
	Sfx.music("")
	Sfx.say("d_403")
	for e in enemies.duplicate():
		if is_instance_valid(e) and not e.dead() and e.global_position.x > 46.0:
			e.die({"by": player, "dir": Vector3.UP, "kind": "deny"})
	after(5.0, func() -> void:
		Sfx.say("m_402")
		goal("Take his lift down"))
	way_out("shaft", [58.6, -4.4, 67.4, 4.4], {"after": "director_clear", "model": movers["lift"]})
	zone("shaft", [58.6, -4.4, 67.4, 4.4], func() -> void: movers["lift"].go(Vector3.DOWN * 13.0, 5.0), {"after": "director_clear"})
