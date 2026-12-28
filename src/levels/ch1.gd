extends Level
## I. First Notice. The branch office, before and after 11:58.

const WARM := Color("fff0dc")
const DAY := ["office", "claims", "conf", "hall", "brk", "wash", "lobby", "corr", "mail", "sort", "dock"]


func _needs_big_nav() -> bool:
	return false


func plan() -> void:
	look = {"fog": 0.010, "ambient_energy": 0.24, "exposure": 1.35}
	b.room("office", [0, 0, 7, 6], 0, 2.9, "office")
	b.room("claims", [7, -10, 29, 8], 0, 3.3, "office")
	b.room("conf", [0, -10, 7, 0], 0, 2.9, "office", {"floor": "carpet_red", "stripe": ""})
	b.room("street", [4, -20, 36, -10], -0.15, 11, "yard")
	b.room("hall", [29, -2, 37, 2], 0, 2.9, "lobby")
	b.room("brk", [29, -10, 37, -2], 0, 2.9, "office", {"floor": "tile_white"})
	b.room("wash", [29, 2, 37, 8], 0, 2.9, "wash")
	b.room("closet", [29, 8, 34, 11], 0, 2.6, "service")
	b.room("lobby", [37, -11, 57, 9], 0, 6.0, "lobby")
	b.room("front", [57, -14, 70, 12], -0.15, 13, "yard")
	b.room("corr", [43, 9, 49, 17], 0, 2.9, "office", {"floor": "terrazzo"})
	b.room("mail", [31, 17, 49, 31], 0, 4.2, "service", {"wall": "concrete"})
	b.room("sort", [13, 14, 31, 31], 0, 7.0, "plant")
	b.room("back", [16, 8, 20, 14], 0, 2.7, "service")
	b.room("dock", [1, 14, 13, 31], 0, 5.0, "service")
	b.room("shaft", [-4, 20, 1, 25], 0, 5.0, "service", {"bare": true})

	set_meta("d", {
		"office": b.door("office", "claims", Vector2(7, 3), 1.5, 2.3),
		"conf": b.door("conf", "claims", Vector2(7, -3), 1.5, 2.3),
		"hall": b.door("claims", "hall", Vector2(29, 0), 1.8, 2.4),
		"brk": b.door("hall", "brk", Vector2(31.5, -2), 1.6, 2.3),
		"wash": b.door("hall", "wash", Vector2(34.5, 2), 1.5, 2.3),
		"lobby": b.door("hall", "lobby", Vector2(37, 0), 2.0, 2.4),
		"front": b.door("lobby", "front", Vector2(57, -1), 2.8, 2.8, {"frame": "steel"}),
		"red": b.door("lobby", "corr", Vector2(46, 9), 2.0, 2.4),
		"mail": b.door("corr", "mail", Vector2(46, 17), 2.0, 2.4),
		"sort": b.door("mail", "sort", Vector2(31, 24), 2.4, 2.8),
		"back1": b.door("claims", "back", Vector2(18, 8), 2.0, 2.3),
		"back2": b.door("back", "sort", Vector2(18, 14), 2.0, 2.3),
		"dock": b.door("sort", "dock", Vector2(13, 27), 2.4, 2.8),
		"shaft": b.door("dock", "shaft", Vector2(1, 22.5), 3.0, 3.0, {"frame": "paint_yellow"}),
		"panel": b.door("wash", "closet", Vector2(31, 8), 1.4, 2.15, {"casing": 0.0, "frame": "tile_white"}),
	})
	# Glass: into the supervisor's office, the break room, and out to the weather.
	b.window("conf", "claims", Vector2(7, -7), 3.4, 1.5, 0.95)
	b.window("office", "claims", Vector2(7, 5), 1.2, 1.4, 1.0)
	b.window("claims", "brk", Vector2(29, -6), 4.2, 1.5, 0.95)
	for x: float in [10.0, 15.4, 20.6, 26.0]:
		b.window("claims", "street", Vector2(x, -10), 4.0, 1.8, 0.85)
	b.window("conf", "street", Vector2(5.4, -10), 2.2, 1.7, 0.85)
	for z: float in [-7.6, 5.4]:
		b.window("lobby", "front", Vector2(57, z), 5.2, 4.2, 0.4, {"bars": 3, "frame": "steel"})
	b.window("lobby", "front", Vector2(57, -1), 2.8, 1.5, 3.2, {"bars": 2, "frame": "steel"})
	b.window("mail", "sort", Vector2(31, 28.5), 3.0, 1.4, 1.1, {"glass": "glass_dirty"})

	# Lobby mezzanine and its stairs.
	b.block("lobby", [37.15, -10.85, 52, -7.4], 2.9, 3.2, "drywall", "terrazzo")
	b.stairs("lobby", Vector3(55.2, 0, -1.8), Vector3(55.2, 3.2, -7.4), 2.2, "terrazzo")
	b.block("lobby", [52, -10.85, 56.6, -7.4], 2.9, 3.2, "drywall", "terrazzo")
	b.rail("lobby", Vector3(37.2, 3.2, -7.5), Vector3(54.0, 3.2, -7.5))
	for x: float in [41.0, 46.0, 51.0]:
		b.pillar("lobby", x, -7.6, 0.45)
	for x: float in [14.4, 21.6]:
		b.pillar("claims", x, -1, 0.5)

	# Sorting hall: a gallery round two sides, and a machine through the middle.
	b.catwalk("sort", [13.3, 14.4, 16.0, 19.0], 3.0, "w")
	b.rail("sort", Vector3(16.0, 3.0, 16.8), Vector3(16.0, 3.0, 19.0))
	b.catwalk("sort", [16.0, 14.4, 28.4, 16.8], 3.0, "s")
	b.stairs("sort", Vector3(14.65, 0, 24.6), Vector3(14.65, 3.0, 19.0), 2.2, "steel_dark", "hazard", "paint_yellow")
	b.block("sort", [19.2, 21.0, 28.0, 22.6], 0, 0.95, "paint_dark", "rubber")
	b.block("sort", [19.2, 26.4, 28.0, 28.0], 0, 0.95, "paint_dark", "rubber")
	for x: float in [19.6, 23.6, 27.6]:
		for z: float in [21.8, 27.2]:
			b.block("sort", [x - 0.25, z - 1.0, x + 0.25, z + 1.0], 1.9, 2.2, "paint_red")
			for s: float in [-0.92, 0.92]:
				b.block("sort", [x - 0.08, z + s - 0.08, x + 0.08, z + s + 0.08], 0.9, 1.9, "steel_dark")
	b.pipe("sort", [Vector3(13.6, 5.2, 18), Vector3(22, 5.2, 18), Vector3(22, 5.2, 30.6)], 0.16, "glass")
	b.pipe("sort", [Vector3(13.6, 5.6, 20), Vector3(30.6, 5.6, 20)], 0.16, "brass")
	b.pipe("mail", [Vector3(31.3, 3.6, 19), Vector3(48.7, 3.6, 19)], 0.12, "glass")
	b.pipe("mail", [Vector3(31.3, 3.6, 19.5), Vector3(48.7, 3.6, 19.5)], 0.12, "brass")
	# Loading platform.
	b.block("dock", [1.15, 14.15, 5.2, 19.0], 0, 1.1, "concrete", "concrete_floor")
	b.stairs("dock", Vector3(7.0, 0, 17.6), Vector3(5.2, 1.1, 17.6), 2.0, "concrete", "hazard", "")

	start_pos = Vector3(3.9, 0.05, 2.4)
	start_yaw = deg_to_rad(28)


func _pod(x: float, z: float, seed_: int) -> void:
	for s: float in [-0.82, 0.82]:
		prop("claims", "cubicle_wall", x + s, z, 0)
		prop("claims", "cubicle_wall", x, z + s, 90)
	var k := 0
	for q: Array in [[-1, -1, 0], [1, -1, -90], [1, 1, 180], [-1, 1, 90]]:
		prop("claims", "cubicle_desk", x + q[0] * 0.92, z + q[1] * 0.92, q[2] + 180.0, {"solid": [1.6, 0.76, 1.6]})
		var a := (seed_ * 37 + k * 71) % 60 - 30.0
		prop("claims", "office_chair", x + q[0] * 1.95, z + q[1] * 1.6, a + (90.0 if q[0] < 0 else -90.0), {"solid": "", "until": "blackout", "id": "pod%d_%d" % [seed_, k]})
		prop("claims", "office_chair", x + q[0] * (2.2 + 0.3 * (k % 2)), z + q[1] * 1.9, a * 5.0, {"solid": "", "when": "blackout", "tilt": 90.0 if k % 2 else 0.0, "up": 0.3 if k % 2 else 0.0, "id": "pod%d_%d" % [seed_, k]})
		k += 1


func furnish() -> void:
	var d: Dictionary = get_meta("d")
	door("office", d.office, {"stay": true})
	door("conf", d.conf)
	door("hall", d.hall)
	door("brk", d.brk)
	door("wash", d.wash)
	door("lobby", d.lobby)
	door("front", d.front, {"locked": true, "say": "It will not open. It has been marked as lost"})
	door("red", d.red, {"key": "red"})
	door("mail", d.mail)
	door("sort", d.sort, {"look": "service"})
	door("back1", d.back1, {"look": "shutter", "locked": true, "say": "Shuttered from the other side"})
	door("back2", d.back2, {"look": "shutter", "locked": true, "say": "Shuttered until the sorting hall is clear"})
	door("dock", d.dock, {"look": "service", "locked": true, "say": "Held shut until the sorting hall is clear"})
	door("panel", d.panel, {"look": "service"})

	# Your office.
	prop("office", "desk", 3.2, 1.35, 0)
	prop("office", "desk_clutter_a", 3.2, 1.35, 0, {"up": 0.755, "solid": ""})
	prop("office", "office_chair", 3.3, 0.72, 10, {"solid": ""})
	wall("office", "filing_cabinet", "w", 1.2)
	wall("office", "filing_cabinet", "w", 1.75)
	wall("office", "filing_cabinet", "w", 2.3)
	wall("office", "tube_station", "w", 4.2, {"live": true, "solid": "mesh"})     # not a box: the file lies on its shelf
	wall("office", "notice_board", "s", 3.4, {"up": 1.65, "solid": ""})
	wall("office", "framed_award", "n", 5.2, {"up": 1.75, "solid": ""})
	wall("office", "potted_plant", "s", 6.1)
	prop("office", "paper_pile_a", 1.6, 5.2, 40, {"solid": ""})
	_clock("office", "n", 1.2, 2.2)
	b_tray()
	paper("office", 0.34, 4.2, 0.86, 90, "notice", {"flag": "notice", "model": "props/claimant_file"}).hide()
	troffer("office", 3.6, 3.0, WARM, 2.0)
	bulb("office", 3.8, 1.3, 1.25, Color("ffcf8a"), 0.8, 3.2)

	# Claims.
	for p: Array in [[11.5, -5.6, 1], [18.0, -5.6, 2], [24.6, -5.6, 3], [11.5, 3.0, 4], [24.6, 3.4, 5]]:
		_pod(p[0], p[1], p[2])
	for x: float in [20.5, 21.0, 21.5, 22.0]:
		wall("claims", "filing_cabinet", "s", x)
	wall("claims", "water_cooler", "s", 12.5)
	wall("claims", "copier", "s", 14.6)
	wall("claims", "potted_plant", "w", -9.2)
	wall("claims", "potted_plant", "e", 6.6)
	wall("claims", "tube_station", "e", 3.2, {"live": true})
	wall("claims", "notice_board", "w", 0.4, {"up": 1.65, "solid": ""})
	wall("claims", "fire_extinguisher", "e", -1.6, {"up": 0.3, "solid": ""})
	prop("claims", "trash_bin", 16.4, 7.2, 20)
	_clock("claims", "s", 26.5, 2.6)
	prop("claims", "exit_sign", 27.6, 0, 90, {"up": 3.3, "solid": ""})
	for q: Array in [[11.4, -5.0], [24.6, -5.0], [11.4, 3.4], [24.6, 3.4]]:
		troffer("claims", q[0], q[1], WARM, 8.0)
	for q: Array in [[18.0, -5.0], [18.0, 3.4], [18.0, -9.2], [11.4, -9.2], [24.6, -9.2], [18.0, 6.9]]:
		dummy_troffer("claims", q[0], q[1])
	paper("claims", 17.1, -4.7, 0.78, 20, "memo")
	# ... and what becomes of it.
	for q: Array in [[8.6, 6.4, 90], [27.4, -8.9, -90], [16.0, -9.0, 0], [10, 7.0, 180]]:
		prop("claims", "paper_drift", q[0], q[1], q[2], {"when": "blackout", "solid": [2.6, 0.9, 1.0], "kind": "paper"})
	for q: Array in [[14.6, -1.6], [21.6, 0.4], [27, 2], [8.8, -2.4], [21.4, -8.4], [15, 6.2]]:
		prop("claims", ["paper_pile_b", "paper_pile_c"][int(q[0]) % 2], q[0], q[1], q[0] * 40.0, {"when": "blackout", "solid": ""})

	# Supervisor.
	prop("conf", "desk", 3.4, -7.0, 0)
	prop("conf", "desk_clutter_c", 3.4, -7.0, 0, {"up": 0.755, "solid": ""})
	prop("conf", "office_chair", 3.4, -7.8, 0, {"solid": ""})
	prop("conf", "armchair", 2.2, -4.6, 160)
	prop("conf", "armchair", 4.6, -4.6, 200)
	wall("conf", "sofa", "w", -2.4)
	wall("conf", "filing_cabinet", "w", -8.8)
	wall("conf", "filing_cabinet", "w", -8.3)
	for z: float in [-7.0, -6.3, -5.6]:
		wall("conf", "framed_award", "w", z, {"up": 1.7, "solid": ""})
	troffer("conf", 3.5, -5.2, WARM, 4.0)
	item("conf", "card_red", 3.4, -5.7, {"flag": "card"})

	# Hall, break room, washroom.
	troffer("hall", 33, 0, WARM, 1.8)
	wall("hall", "vending_machine", "n", 35.4)
	wall("hall", "notice_board", "s", 31.2, {"up": 1.65, "solid": ""})
	wall("hall", "trash_bin", "n", 34.2)
	wall("brk", "coffee_station", "n", 32.0)
	wall("brk", "vending_machine", "e", -8.6)
	wall("brk", "vending_machine", "e", -7.5)
	prop("brk", "coffee_table", 32.6, -5.4, 12)
	wall("brk", "sofa", "e", -4.4)
	prop("brk", "armchair", 31.0, -5.6, 70)
	troffer("brk", 33, -6, WARM, 1.8)
	_clock("brk", "s", 34.6, 2.3)
	troffer("wash", 33, 5, Color("e6f2ff"), 1.8)
	b_sinks()
	# Flush with the raised service panel, clear of the hazard stripe and the seam.
	sign_("wash", "OUT OF\nORDER", Vector3(-0.02, 1.72, 0.061), 0, 0.15, "paint_yellow", Color("111214"), doors.panel.leaf(0))

	# Lobby.
	prop("lobby", "reception_counter", 46.5, -3.4, 0, {"solid": "mesh"})
	prop("lobby", "office_chair", 46.2, -4.6, 0, {"solid": ""})
	for x: float in [41.5, 44.0]:
		prop("lobby", "sofa", x, 6.9, 180)
	prop("lobby", "coffee_table", 42.8, 5.2, 0)
	prop("lobby", "armchair", 40.4, 4.6, 80)
	for z: float in [1.2, -0.4]:
		for x: float in [44.0, 45.6, 47.2]:
			prop("lobby", "queue_barrier", x, z, 0, {"solid": [1.5, 1.0, 0.2]})
	wall("lobby", "potted_plant", "s", 48.8)
	prop("lobby", "potted_plant", 38.2, -6.4, 0)
	prop("lobby", "potted_plant", 55.8, 7.8, 0)
	var mark := text("lobby", "RED LEDGER MUTUAL", Vector3(46.5, 4.85, -10.8), 0, 0.62, Color("d9232e"))
	mark.outline_size = 0
	text("lobby", "Every loss is adjusted.", Vector3(46.5, 4.25, -10.8), 0, 0.3, Color("3a3d42"))
	_clock("lobby", "w", 4.6, 3.4, 2.2)
	for q: Array in [[42, 3.0], [51, 3.0], [46.5, -3.4]]:
		troffer("lobby", q[0], q[1], WARM, 4.2)
	for q: Array in [[42, -3.4], [51, -3.4], [46.5, 3.0], [46.5, 7.2], [42, 7.2], [51, 7.2]]:
		dummy_troffer("lobby", q[0], q[1])
	bulb("lobby", 44, -9.2, 2.3, WARM, 1.4, 6.0)
	bulb("lobby", 49, -9.2, 2.3, WARM, 1.4, 6.0)
	for q: Array in [[39.4, 7.6, 180], [52, -9.4, 0]]:
		prop("lobby", "paper_drift", q[0], q[1], q[2], {"when": "blackout", "solid": "", "up": 3.2 if q[1] < -8 else 0.0})
	for q: Array in [[50, 1.5], [41, -2.6], [54, 5]]:
		prop("lobby", "paper_pile_c", q[0], q[1], q[0] * 31.0, {"when": "blackout", "solid": ""})
	item("lobby", "staple_driver", 45.3, -3.2, {"up": 0.75, "need": "blackout", "flag": "armed", "load": 60})

	# Beyond the red door.
	troffer("corr", 46, 13, WARM, 1.5, {"mode": Lamp.FLICKER})
	wall("corr", "filing_cabinet", "w", 11.0)
	wall("corr", "filing_cabinet", "w", 11.5)
	wall("corr", "mail_cart", "e", 14.6)
	for z: float in [20.5, 22.7, 27.6, 29.6]:
		wall("mail", "pigeonholes", "e", z)
	for x: float in [33.0, 35.2, 37.4]:
		wall("mail", "pigeonholes", "s", x)
	prop("mail", "pigeonholes", 40, 24.6, 0)
	prop("mail", "pigeonholes", 40, 24.6, 180)
	prop("mail", "pigeonholes", 37.9, 24.6, 0)
	prop("mail", "pigeonholes", 37.9, 24.6, 180)
	wall("mail", "tube_station", "n", 36, {"live": true})
	wall("mail", "tube_station", "n", 38, {"live": true})
	for q: Array in [[43.4, 28.8, 30], [35, 21.4, 80], [33.2, 26.4, 10]]:
		prop("mail", "mail_cart", q[0], q[1], q[2])
	for q: Array in [[44.6, 29.6, 0], [41, 29.9, 60], [42.1, 29.5, 140], [32.4, 18.6, 40], [47.8, 25.2, 200]]:
		prop("mail", "mail_sack", q[0], q[1], q[2], {"kind": "soft"})
	prop("mail", "desk", 44.6, 21.6, 90)
	prop("mail", "desk_clutter_b", 44.6, 21.6, 90, {"up": 0.755, "solid": ""})
	paper("mail", 44.5, 22.1, 0.78, 100, "sticky")
	troffer("mail", 44, 22, WARM, 2.6)
	troffer("mail", 36, 26, Color("e6f2ff"), 2.4, {"mode": Lamp.FLICKER})
	item("mail", "twin_bore_riveter", 42.2, 26.6, {"flag": "riveter"})

	for q: Array in [[14.4, 30.2, 0], [29.6, 18.0, 90], [28.6, 30.3, 20], [18, 19.2, 70]]:
		prop("sort", "mail_sack", q[0], q[1], q[2], {"kind": "soft"})
	for x: float in [20.5, 22.2, 25.0, 26.8]:
		prop("sort", "mail_sack", x, 21.8, x * 50.0, {"up": 0.95, "solid": "", "scale": 0.8})
		prop("sort", "paper_pile_b", x + 0.5, 27.2, x * 50.0, {"up": 0.95, "solid": ""})
	for q: Array in [[17.2, 23.4], [30.0, 24.6]]:
		barrel("sort", q[0], q[1])
	spot("sort", Vector3(19, 6.6, 24.5), Vector3(19, 0, 24.5), Color("ffe2b8"), 9.0, 11.0, 58.0)
	spot("sort", Vector3(27, 6.6, 24.5), Vector3(27, 0, 24.5), Color("ffe2b8"), 9.0, 11.0, 58.0)
	beacon("sort", 22, 17.6, 2.8)

	for q: Array in [[9.5, 16, 0], [11.2, 17.4, 40], [3.2, 29.4, 10], [4.8, 28.6, 70]]:
		prop("dock", "crate_stack" if ResourceLoader.exists("res://assets/models/props/crate_stack.glb") else "mail_cart", q[0], q[1], q[2])
	for q: Array in [[8.0, 24.6], [11.6, 21.5], [2.4, 17.9]]:
		barrel("dock", q[0], q[1])
	spot("dock", Vector3(6.6, 4.6, 22.6), Vector3(4.0, 0, 22.6), Color("ffd9a0"), 9.0, 10.0, 60.0)
	bulb("dock", 9.5, 28.4, 3.2, Color("ffd9a0"), 1.6, 7.0)
	var lift := prop("shaft", "lift_cage", -1.5, 22.5, 90, {"solid": "mesh", "nav": false})
	bulb("shaft", -1.5, 22.5, 2.5, Color("ffe8c8"), 1.8, 6.0, true)
	sign_("dock", "FREIGHT", Vector3(1.2, 3.45, 22.5), 90, 0.42, "paint_yellow", Color("111214"))
	way_out("shaft", [-3.2, 21.2, 0.0, 23.8], {"model": lift})

	# Out there.
	for r: String in ["street", "front"]:
		storm(r, {"shadow": r == "front"})
	b_street()

	# Supplies.
	for q: Array in [["lobby", "staples_small", 49.5, -3.0], ["lobby", "bandage", 40.4, 6.2], ["hall", "staples_small", 30.4, 1.2], ["brk", "bandage", 30.4, -8.9], ["brk", "staples_large", 35.8, -9.2],
			["wash", "bandage", 36.0, 7.0], ["claims", "staples_small", 8.4, -8.2], ["claims", "staples_small", 28.0, 7.0], ["claims", "medical_case", 21.4, 6.2], ["conf", "staples_large", 1.4, -9.0],
			["corr", "staples_small", 47.8, 11.0], ["mail", "fasteners_large", 41.4, 27.6], ["mail", "fasteners_small", 34, 29.0], ["mail", "medical_case", 47.4, 18.2], ["mail", "staples_large", 32.4, 22.0],
			["sort", "fasteners_small", 20.0, 24.5], ["sort", "fasteners_large", 29.4, 15.6], ["sort", "staples_large", 26.4, 24.5], ["sort", "bandage", 15, 18.4], ["dock", "fasteners_small", 12.0, 29.6], ["dock", "bandage", 7.4, 30.0]]:
		item(q[0], q[1], q[2], q[3])
	item("sort", "vest", 14.6, 15.6, {"up": 3.0})
	item("closet", "vest", 30.2, 9.6)
	item("closet", "goodwill_token", 32.0, 9.8)
	item("closet", "goodwill_token", 32.8, 9.4)
	item("lobby", "goodwill_token", 38.2, -9.6, {"up": 3.2})
	item("lobby", "goodwill_token", 38.9, -8.7, {"up": 3.2})
	item("lobby", "staples_large", 40.2, -9.4, {"up": 3.2})
	item("dock", "medical_case", 2.4, 15.4, {"up": 1.1})
	bulb("closet", 31.6, 9.5, 2.2, Color("ff9a5a"), 1.4, 5.0)
	secret("closet", [29.2, 8.4, 33.8, 10.8])
	secret("lobby", [37.2, -10.8, 40.6, -7.6])
	secret("dock", [1.2, 14.2, 3.6, 16.4])

	# Who is waiting. None of them until the clock stops.
	set_meta("cast", [["hall", "mail", 30.6, 0.4, 90, 0], ["brk", "mail", 33.4, -7.4, 200, 0], ["brk", "mail", 30.4, -7.6, 160, 1], ["wash", "mail", 31.0, 6.4, 90, 0],
		["claims", "mail", 25.6, -1.4, 60, 0], ["claims", "mail", 21.4, 5.4, 80, 0], ["claims", "mail", 15.0, 1.4, 90, 0], ["claims", "mail", 14.6, -7.8, 90, 1], ["claims", "mail", 9.0, 1.2, 90, 2],
		["claims", "warden", 9.2, -0.6, 90, 0], ["claims", "warden", 21.2, -8.0, 60, 0], ["claims", "warden", 27.4, 5.6, 150, 3], ["conf", "warden", 3.4, -8.6, 20, 0]])


## Where the tube drops what it brings.
func b_tray() -> void:
	var r: Builder.Room = b.rooms["office"]
	var g := Geo.new()
	g.box("walnut", Transform3D(Basis(), Vector3(0.32, 0.835, 4.2)), Vector3(0.44, 0.03, 0.56), 0.006)
	for s: float in [-1.0, 1.0]:
		g.box("brass", Transform3D(Basis(), Vector3(0.32, 0.87, 4.2 + s * 0.27)), Vector3(0.44, 0.04, 0.012), 0.003)
		g.box("brass_dark", Transform3D(Basis(), Vector3(0.12, 0.74, 4.2 + s * 0.2)), Vector3(0.03, 0.17, 0.03), 0.003)
		g.box("brass_dark", Transform3D(Basis(Vector3.BACK, 0.72), Vector3(0.26, 0.74, 4.2 + s * 0.2)), Vector3(0.36, 0.018, 0.018), 0.003)
	g.build(r.node, r.layer)


func b_sinks() -> void:
	var r: Builder.Room = b.rooms["wash"]
	var g := Geo.new()
	for x: float in [30.4, 31.6, 32.8]:
		g.box("tile_white", Transform3D(Basis(), Vector3(x, 0.82, 2.42)), Vector3(0.6, 0.16, 0.46), 0.05, "stone")
		g.tube("chrome", Vector3(x, 0.9, 2.26), Vector3(0, 0.16, 0), 0.014)
		g.tube("chrome", Vector3(x, 1.06, 2.26), Vector3(0, 0, 0.16), 0.012)
		g.box("chrome", Transform3D(Basis(), Vector3(x, 1.6, 2.17)), Vector3(0.7, 0.8, 0.015), 0.004)
	for i in 3:
		var z := 5.2 + i * 1.05
		g.box("paint_red" if i == 1 else "paint_grey", Transform3D(Basis(), Vector3(36.0, 1.1, z - 0.5)), Vector3(1.6, 1.8, 0.04), 0.006, "metal")
		g.box("paint_grey", Transform3D(Basis(Vector3.UP, [0.0, 0.9, 0.3][i]), Vector3(35.2, 1.1, z)), Vector3(0.04, 1.8, 0.9), 0.006)
		# Feet and a rail, so the partitions stand on something.
		for fx: float in [35.24, 36.7]:
			g.tube("chrome", Vector3(fx, 0.0, z - 0.5), Vector3(0, 0.22, 0), 0.02)
		g.tube("chrome", Vector3(35.24, 1.98, z - 0.5), Vector3(0, 0.06, 0), 0.02)
		g.tube("tile_white", Vector3(36.42, 0.0, z), Vector3(0, 0.26, 0), 0.12, 16, true, 0.1)
		g.tube("tile_white", Vector3(36.38, 0.2, z), Vector3(0, 0.2, 0), 0.13, 20, true, 0.21)
		g.tube("plastic_dark", Vector3(36.38, 0.4, z), Vector3(0, 0.03, 0), 0.215, 20)
		g.box("tile_white", Transform3D(Basis(), Vector3(36.72, 0.6, z)), Vector3(0.2, 0.4, 0.42), 0.03, "stone")
		g.box("chrome", Transform3D(Basis(), Vector3(36.61, 0.72, z + 0.13)), Vector3(0.03, 0.02, 0.07), 0.004)
	g.tube("chrome", Vector3(35.24, 2.04, 4.68), Vector3(0, 0, 3.2), 0.022)
	g.build(r.node, r.layer)
	g.build_body(r.node)


func b_street() -> void:
	for q: Array in [["street", Rect2(4, -19.6, 32, 1.0), true], ["front", Rect2(68.4, -14, 1.0, 26), false]]:
		var r: Builder.Room = b.rooms[q[0]]
		var g := Geo.new()
		var a: Rect2 = q[1]
		var n := 7
		for i in n:
			for k in 3:
				var lit := (i * 7 + k * 5) % 6 == 0
				var u := (i + 0.5) / n
				var p := Vector3(a.position.x + a.size.x * u, 2.2 + k * 3.0, a.end.y - 0.4) if q[2] else Vector3(a.position.x + 0.7, 2.2 + k * 3.0, a.position.y + a.size.y * u)
				g.box("lamp_white" if lit else "marble_black", Transform3D(Basis(), p), Vector3(1.7, 1.6, 0.1) if q[2] else Vector3(0.1, 1.6, 1.7), 0.0, "", "")
		g.build(r.node, r.layer, false)
	for q: Array in [["street", 12.0, -14.5], ["street", 28.0, -14.5], ["front", 62.5, -6.0], ["front", 62.5, 6.0]]:
		var r: Builder.Room = b.rooms[q[0]]
		var g := Geo.new()
		g.tube("steel_dark", Vector3(q[1], r.y, q[2]), Vector3(0, 6.0, 0), 0.07, 10)
		g.tube("steel_dark", Vector3(q[1], r.y + 6.0, q[2]), Vector3(0, 0.1, 1.2), 0.05, 8)
		g.box("lamp_white", Transform3D(Basis(), Vector3(q[1], r.y + 6.0, q[2] + 1.3)), Vector3(0.24, 0.05, 0.5), 0.0)
		g.build(r.node, r.layer)
		spot(q[0], Vector3(q[1], r.y + 5.9, q[2] + 1.3), Vector3(q[1], 0, q[2] + 1.6), Color("ffb060"), 14.0, 12.0, 62.0, false)


func _clock(room: String, side: String, along: float, up: float, scale_ := 1.0) -> void:
	var c := wall(room, "wall_clock", side, along, {"up": up, "solid": "", "scale": scale_, "live": true})
	var h := c.find_child("hand_h", true, false) as Node3D
	var m := c.find_child("hand_m", true, false) as Node3D
	var show_ := func(mins: float) -> void:
		if h and m:
			m.rotation.z = -TAU * mins / 60.0
			h.rotation.z = -TAU * (11.0 + mins / 60.0) / 12.0
	show_.call(52.0)
	on("blackout", func(_i: bool) -> void: show_.call(58.0))
	zone("hall", [29.2, -1.8, 36.8, 1.8], func() -> void: show_.call(57.0), {"id": "clk" + room})


# ------------------------------------------------------------------ what happens

func story() -> void:
	Sfx.prepare_web_loops(self, ["amb/office_lost", "amb/warehouse", "music/ch1_calm", "music/ch1_fight"])
	if Game.is_web():
		# The blackout brings a dozen enemies on screen in the same frame.
		for c: Array in get_meta("cast"):
			if c[5] <= Game.rules().many:
				prepare_foe(c[1])
		Mats.model("props/desk_phone", "local").free()
	objective = "Finish up"
	Sfx.ambience("office_night", -7.0)
	hum("brk", "electric_loop", 36.2, -8.0, -15.0)
	music_id = ""
	on("tube", _tube)
	on("notice", func(_i: bool) -> void:
		if not done("blackout"):
			goal("Go home"))
	on("blackout", _blackout)
	on("armed", _armed)
	on("answered", func(_i: bool) -> void:
		goal("Get to the freight elevator. The way is behind the red door"))
	on("card", _card)
	on("riveter", func(i: bool) -> void:
		if not i:
			for q: Array in [["clerk", 33.5, 23.0], ["mail", 35, 28], ["mail", 46.5, 19.5], ["mail", 33, 20]]:
				summon(q[0], at("mail", q[1], q[2])))
	if Game.resume.get("flags", []).is_empty():
		after(1.2, func() -> void: Sfx.say("m_101"))
		after(6.5, func() -> void: do("tube"))
	whole("hall", func() -> void: do("tube"))
	zone("lobby", [50.0, -6, 56.8, 8.8], "blackout")
	ink("claims", "NO ONE WAS HERE", Vector3(18, 2.35, 7.8), 180, 0.5, 0.0, 0.0).visible = false
	_red_words()
	checkpoint("claims", [24, -9.8, 28.8, 7.8], {"after": "armed"})
	checkpoint("corr", [43.2, 9.4, 48.8, 16.8])
	checkpoint("dock", [9.6, 25, 12.8, 30])

	arena("sorting", "sort", [22, 17.2, 30.2, 30.6], ["sort"], [
		[["mail", 17, 20], ["mail", 17, 26], ["mail", 22, 29.6], ["mail", 29.6, 20.0, 0, {"many": 1}], ["clerk", 15, 17, 3.05]],
		[["warden", 24, 15.6, 3.05], ["clerk", 17.6, 24.6], ["warden", 14.6, 17.5, 3.05], ["mail", 29.5, 30, 0, {"many": 2}], ["mail", 22, 19]],
		[["clerk", 26, 15.6, 3.05], ["clerk", 17.4, 18], ["mail", 17, 29], ["mail", 24, 24.5], ["mail", 29.6, 19], ["warden", 29.6, 27.4], ["clerk", 23, 29.8, 0, {"many": 2}], ["warden", 20, 15.6, 3.05, {"many": 3}]],
	])
	on("sorting_clear", func(i: bool) -> void:
		for k: String in ["back1", "back2", "dock"]:
			doors[k].unlock(i)
		if not i:
			goal("Take the freight elevator down")
			Sfx.say("m_103"))
	zone("dock", [1.2, 19, 12.8, 30.8], func() -> void:
		Sfx.ambience("warehouse", -5.0)
		wake_group("dock"))
	foes("dock", [["clerk", 3.4, 16.2, 45, {"up": 1.1}], ["warden", 3.0, 26.6, 90], ["mail", 9.0, 19.0, 60], ["mail", 6.0, 29.0, 90], ["mail", 11.0, 15.4, 0], ["clerk", 6.4, 21, 90, {"many": 1}], ["warden", 4.4, 15.0, 45, {"many": 2, "up": 1.1}]], "dock", "sorting_clear")
	zone("dock", [1.2, 20.5, 4.5, 24.5], func() -> void: Sfx.say("m_105"))


func _tube(instant: bool) -> void:
	for u: Node3D in usables:
		if u is Paper and u.doc == "notice":
			u.visible = true
	if instant:
		return
	Sfx.at("tube_arrive", at("office", 0.4, 4.2, 1.2), 5.0, 1.0, 1.6)
	goal("Read the claim in the tube")


## 11:58.
func _blackout(instant: bool) -> void:
	music_id = "ch1"
	doors["office"].hold_open(false)
	if instant:
		Sfx.music("ch1")
		Sfx.ambience("office_lost", -7.0)
		_night()
		return
	goal("")
	objective = ""
	Sfx.quiet()
	Sfx.play("power_down", 3.0, 1.0, 0.0)
	Fx.shake = 0.5
	var order := ["claims", "hall", "brk", "wash", "conf", "office", "corr", "lobby"]
	for i in order.size():
		after(0.1 + i * 0.12, func() -> void: dim([order[i]], 0.0))
	after(2.6, func() -> void:
		_night()
		Sfx.ambience("office_lost", -7.0)
		Sfx.say("m_102"))
	after(5.4, func() -> void:
		var e := summon("mail", at("lobby", 44.5, 3.4))
		e.gone.connect(func(_e: Enemy) -> void:
			after(0.5, func() -> void: Sfx.music("ch1"))
			after(1.0, func() -> void:
				for q: Array in [[39.5, 0.0], [48.5, 6.0]]:
					summon("mail", at("lobby", q[0], q[1]))))
		get_parent().hud.tip("stamp", "%s to stamp. When it buckles, stamp it again to deny it" % Game.key_name("stamp"), 9.0))


func _night() -> void:
	## Emergency power: what is left on, and what has started to show on the walls.
	dim(DAY, 0.0)
	for q: Array in [["claims", 1], ["brk", 0], ["conf", 0], ["mail", 0], ["mail", 1]]:
		var l: Lamp = lamps[q[0]][q[1]]
		l.level = 0.8
		l.mode = Lamp.FLICKER
	lamps["lobby"][3].level = 1.0
	lamps["lobby"][4].level = 0.6
	for r: String in ["sort", "dock", "shaft"]:
		dim([r], 1.0)
	for q: Array in [["lobby", 41, -5.5, 2.8], ["lobby", 53.5, 8.0, 3.6], ["claims", 27.8, -4.4, -1.0], ["claims", 8.4, 4.0, -1.0], ["hall", 33, 0, -1.0], ["wash", 33, 5.4, -1.0], ["corr", 46, 10.4, -1.0], ["office", 3.6, 4.6, -1.0]]:
		beacon(q[0], q[1], q[2], q[3])
	var tw := create_tween()
	tw.tween_method(func(k: float) -> void: RenderingServer.global_shader_parameter_set("ink_level", k), 0.0, 0.34, 6.0)
	for c: Array in get_meta("cast"):
		foe(c[1], c[2], c[3], 0.0, c[4], {"group": c[0], "many": c[5]})


func _red_words() -> void:
	var list := [["lobby", "DATE OF LOSS: TONIGHT\nPERSONS ON PREMISES: 0", Vector3(37.2, 2.2, 5.6), 90, 0.3], ["hall", "STILL HERE?", Vector3(33.6, 1.75, -1.8), 0, 0.42], ["claims", "11:58 PM. TOTAL.", Vector3(7.2, 2.5, 6.2), 90, 0.36],
		["office", "ADJUSTER: NOT REQUIRED", Vector3(4.6, 2.3, 5.8), 180, 0.26], ["corr", "THANK YOU FOR YOUR PATIENCE", Vector3(43.2, 1.8, 13.8), 90, 0.24], ["dock", "GOING DOWN", Vector3(1.2, 2.6, 27.6), 90, 0.5]]
	# One stable zone per message, in the same order as the original room triggers.
	# This lets a checkpoint restore the writing even if the player left the room.
	for w: Array in list:
		ink(w[0], w[1], w[2], w[3], w[4], 0.0, 40.0, "blackout")


func _armed(instant: bool) -> void:
	var p := phone("lobby", 47.6, -3.25, 1.06, 0, ["i_101", "i_102", "i_103", "i_104"], {"flag": "answered"})
	if instant:
		if not done("answered"):
			p.ring()
		return
	after(3.0, p.ring)
	after(7.0, func() -> void:
		if not done("answered"):
			goal("Answer the phone"))
	after(40.0, func() -> void: do("answered"))


func _card(instant: bool) -> void:
	goal("Go through the red door in the lobby")
	# They come back for it. And there is company on the balcony now.
	foes("lobby", [["warden", 43.5, -8.6, 0, {"up": 3.2}], ["warden", 50.0, -8.6, 0, {"up": 3.2}], ["mail", 40.5, 2.0, -90], ["mail", 52, 4.5, -90], ["clerk", 46.5, 5.0, -90], ["mail", 48.5, -5.4, -90, {"many": 2}], ["mail", 43, 7.4, -90, {"many": 3}]], "balcony")
	foes("mail", [["clerk", 35.0, 24.0, 90], ["warden", 33.5, 28.5, 90], ["mail", 39, 22, 90], ["mail", 41, 21, 90, {"many": 1}], ["clerk", 47, 28.6, 0, {"many": 2}]], "mailroom")
	if instant:
		return
	Sfx.say("m_104")
	for q: Array in [["mail", 10.0, -1.6], ["mail", 17.0, -1.2], ["warden", 26.6, 0.0], ["mail", 13.6, 6.0], ["warden", 20.0, 6.0]]:
		summon(q[0], at("claims", q[1], q[2]))
