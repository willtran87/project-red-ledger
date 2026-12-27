extends Level
## II. Total Loss. A flooded salvage hall, full of wrecks from next year.
## You cross it on the quays. Then you let the water out, and find you were walking on the roof.

const SODIUM := Color("ffb562")
const COLD := Color("bfe0e8")
const DOWN := -5.0


func plan() -> void:
	look = {"fog": 0.016, "fog_color": Color("b7c3b4"), "ambient": Color("8fa6a2"), "ambient_energy": 0.42, "exposure": 1.6}
	b.room("shaft", [-4, 8, 0, 12], 0, 5, "service", {"bare": true})
	b.room("intake", [0, 2, 13, 18], 0, 4.6, "service")
	b.room("bureau", [0, -7, 13, 2], 0, 3.1, "office", {"floor": "tile_green"})
	b.room("hall", [13, -14, 53, 30], DOWN, 14, "plant", {"columns": "red"})
	b.room("press", [13, -32, 35, -14], 0, 6.5, "plant")
	b.room("culvert", [37, -20, 42, -14], -1.2, 2.5, "service", {"bare": true})
	b.room("store", [53, -8, 73, 12], 0, 5.6, "service")
	b.room("sump", [53, 14, 75, 34], DOWN, 4.7, "service")
	b.room("cell", [75, 20, 80, 27], DOWN, 2.9, "service")
	b.room("pit", [45, 34, 77, 62], DOWN, 12, "plant", {"columns": "red"})
	b.room("lift2", [77, 46, 81, 50], DOWN, 5, "service", {"bare": true})

	set_meta("d", {
		"in": b.door("shaft", "intake", Vector2(0, 10), 3.0, 3.0, {"frame": "paint_yellow"}),
		"bureau": b.door("intake", "bureau", Vector2(4, 2), 1.6, 2.3),
		"hall": b.door("intake", "hall", Vector2(13, 12), 2.6, 2.8),
		"press": b.door("press", "hall", Vector2(16, -14), 2.6, 2.8),
		"culvert": b.door("culvert", "hall", Vector2(39.5, -14), 2.6, 2.0, {"casing": 0.0, "frame": "rust"}),
		"store": b.door("hall", "store", Vector2(53, 2), 2.6, 2.8),
		"sump": b.door("hall", "sump", Vector2(53, 23), 3.0, 3.0),
		"cell": b.door("sump", "cell", Vector2(75, 25.4), 1.6, 2.2),
		"pit": b.door("sump", "pit", Vector2(64, 34), 3.0, 3.0),
		"lift2": b.door("pit", "lift2", Vector2(77, 48), 3.0, 3.0, {"frame": "paint_yellow"}),
	})
	b.window("bureau", "hall", Vector2(13, -3), 6.0, 1.7, 0.85, {"bars": 4})
	b.window("intake", "hall", Vector2(13, 6), 3.0, 1.4, 1.1, {"glass": "glass_dirty"})

	# Quays, a pier, an island. Nothing under the pier but water.
	b.block("hall", [13.15, -13.85, 19, 29.85], DOWN, 0, "concrete", "concrete_floor")
	b.catwalk("hall", [19, 6, 31, 9], 0, "ns")
	b.block("hall", [31, 1, 41, 14], DOWN, 0, "concrete", "concrete_floor")
	b.block("hall", [47, -13.85, 52.85, 17], DOWN, 0, "concrete", "concrete_floor")
	b.catwalk("hall", [47, 17, 52.85, 29.85], 0, "")
	b.rail("hall", Vector3(47.1, 0, 17), Vector3(47.1, 0, 18.7), "paint_yellow")
	b.rail("hall", Vector3(47.1, 0, 21.3), Vector3(47.1, 0, 29.8), "paint_yellow")
	b.stairs("hall", Vector3(38.4, DOWN, 20), Vector3(47, 0, 20), 2.4, "concrete", "hazard", "")
	b.stairs("hall", Vector3(27.6, DOWN, 24), Vector3(19, 0, 24), 2.4, "concrete", "hazard", "")
	for z: float in [-9.0, 5.0, 14.0]:
		for x: float in [21.0, 26.5]:
			if z == 5.0:
				b.block("hall", [x - 0.15, 6.2, x + 0.15, 6.5], DOWN, -0.1, "steel_dark")
				b.block("hall", [x - 0.15, 8.5, x + 0.15, 8.8], DOWN, -0.1, "steel_dark")
	# The crane that runs the length of the hall.
	for z: float in [-6.0, 22.0]:
		b.block("hall", [13.2, z - 0.3, 52.8, z + 0.3], 7.4, 8.1, "paint_yellow")
	b.block("hall", [35.4, -13.8, 36.6, 29.8], 8.1, 8.7, "paint_yellow")
	b.pipe("hall", [Vector3(13.5, 6.4, -13.4), Vector3(52.5, 6.4, -13.4)], 0.28, "rust")
	b.pipe("hall", [Vector3(52.4, 5.6, -13.5), Vector3(52.4, 5.6, 29.5)], 0.22, "steel_dark")

	# The press: a gallery you can only climb to.
	b.catwalk("press", [31.4, -31.6, 34.8, -14.4], 3.1, "")
	b.rail("press", Vector3(31.5, 3.1, -31.6), Vector3(31.5, 3.1, -21.0), "paint_yellow")
	b.block("press", [21, -30, 27, -25], 0, 0.7, "paint_dark", "steel_dark")
	b.block("press", [21.2, -29.8, 26.8, -25.2], 3.9, 5.6, "paint_red")
	for x: float in [20.6, 27.4]:
		for z: float in [-29.6, -25.4]:
			b.block("press", [x - 0.35, z - 0.35, x + 0.35, z + 0.35], 0, 6.4, "paint_yellow")
	for x: float in [22.4, 25.6]:
		b.pipe("press", [Vector3(x, 5.6, -27.5), Vector3(x, 6.4, -27.5)], 0.3, "chrome")

	# Below.
	for x: float in [59.0, 69.0]:
		b.pillar("sump", x, 24, 0.9, "concrete", "hazard")
	b.pipe("sump", [Vector3(53.4, -1.2, 15.2), Vector3(74.6, -1.2, 15.2)], 0.3, "rust")
	b.pipe("sump", [Vector3(74.2, -1.4, 14.4), Vector3(74.2, -1.4, 33.6)], 0.24, "steel_dark")
	b.block("pit", [45.15, 34.15, 51, 61.85], DOWN, -2.2, "concrete", "concrete_floor")
	b.stairs("pit", Vector3(56.0, DOWN, 58), Vector3(51, -2.2, 58), 2.4, "concrete", "hazard", "")
	b.stairs("pit", Vector3(56.0, DOWN, 38), Vector3(51, -2.2, 38), 2.4, "concrete", "hazard", "")
	b.block("pit", [59, 45, 67, 52], DOWN, -4.1, "steel_dark", "steel_dark")
	for x: float in [59.4, 66.6]:
		for z: float in [45.4, 51.6]:
			b.block("pit", [x - 0.4, z - 0.4, x + 0.4, z + 0.4], -4.1, 5.0, "paint_yellow")
	b.block("pit", [59.2, 45.2, 66.8, 51.8], 1.4, 4.2, "paint_red")

	start_pos = Vector3(-1.6, 0.05, 10)
	start_yaw = deg_to_rad(-90)
	music_id = "ch2"
	objective = "Find a way down"


func _wreck(room: String, kind: String, x: float, z: float, deg: float, up := 0.0, when := "") -> void:
	var n := prop(room, "car_%s_wreck" % kind if kind != "half" else "car_half", x, z, deg, {"up": up, "nav": up < 0.5})
	if when != "":
		# The date is chalked on the glass, the way a yard does it.
		var l := text(room, when, n.position + Vector3.UP * 1.62, deg, 0.34, Color("f2e24a"), {"tilt": -18.0, "shaded": false})
		(n.get_meta("body") as Breakable).marks.append(l)


func furnish() -> void:
	var d: Dictionary = get_meta("d")
	door("in", d["in"], {"look": "service", "stay": true})
	door("bureau", d.bureau)
	door("hall", d.hall)
	door("press", d.press)
	door("store", d.store, {"locked": true, "say": "No power on this side of the hall"})
	door("sump", d.sump, {"look": "shutter", "locked": true, "say": "Held shut by the water"})
	door("cell", d.cell, {"look": "service"})
	door("pit", d.pit, {"look": "shutter"})
	door("lift2", d.lift2, {"look": "service", "locked": true, "say": "The lift is held until the pit is clear"})

	water("hall", -0.55)

	# Arrival.
	prop("shaft", "lift_cage", -1.9, 10, 90, {"solid": "mesh", "nav": false})
	bulb("shaft", -1.6, 10, 2.5, Color("ffe8c8"), 1.8, 6.0, true)
	sign_("intake", "RECOVERIES", Vector3(6.6, 3.5, 17.78), 180, 0.62, "paint_dark")
	prop("intake", "forklift", 9.2, 15.4, 200, {"solid": "box"})
	prop("intake", "crate_stack", 2.0, 16.6, 6)
	prop("intake", "crate_stack", 3.5, 16.4, 80)
	prop("intake", "pallet", 5.4, 16.2, 12)
	prop("intake", "engine_block", 5.4, 16.2, 40, {"up": 0.14})
	_wreck("intake", "sedan", 8.2, 6.4, 62, 0.0, "MARCH 3")
	prop("intake", "tool_chest", 1.0, 5.6, 90)
	prop("intake", "tyre_stack", 11.8, 3.3, 30)
	paper("intake", 2.0, 15.9, 0.94, 20, "manifest")
	spot("intake", Vector3(8.2, 4.4, 8.4), Vector3(8.2, 0.4, 6.2), SODIUM, 9.0, 9.0, 52.0)
	bulb("intake", 3.0, 13.8, 3.6, SODIUM, 1.8, 8.0)

	# Their office. A good view of it all.
	prop("bureau", "desk", 9.8, -3.6, -90)
	prop("bureau", "desk_clutter_b", 9.8, -3.6, -90, {"up": 0.755, "solid": ""})
	prop("bureau", "office_chair", 9.0, -3.4, 100, {"solid": ""})
	for x: float in [1.0, 1.5, 2.0, 2.5]:
		wall("bureau", "filing_cabinet", "n", x)
	wall("bureau", "coffee_station", "n", 7.6)
	wall("bureau", "notice_board", "w", -2.0, {"up": 1.65, "solid": ""})
	wall("bureau", "vending_machine", "w", -4.4)
	prop("bureau", "paper_pile_c", 3.4, -5.0, 60, {"solid": ""})
	troffer("bureau", 6.4, -2.6, COLD, 2.2, {"mode": Lamp.FLICKER})
	phone("bureau", 9.7, -2.95, 0.75, -90, ["i_201", "i_202"], {"flag": "iris2", "now": true})

	# The hall, above the water.
	# Shoot one, or what holds it, and it comes down. It has to miss the stairs, and leave a way past.
	for q: Array in [[24.0, -6.0, 5.2, "hatch", 30.0, [23.4, -5.8, 74.0, 2.0, -4.0]], [44.0, 22.0, 4.6, "wagon", 110.0, [43.9, 24.7, 95.0, -2.0, 3.0]]]:
		prop("hall", "gantry_hook", q[0], q[1], 0, {"up": 12.4, "solid": "", "nav": false})
		prop("hall", "car_%s_wreck" % q[3], q[0], q[1], q[4], {"up": 5.0 + q[2] - 1.7, "tilt": 14.0, "nav": false, "hangs": {"lands": q[5], "chain": [q[2] - 0.3, 8.1]}})
	_gear()
	for q: Array in [[16.0, -8.0], [16.0, 6.0], [16.0, 20.0], [50.0, -8.0], [50.0, 10.0]]:
		prop("hall", "work_lamp", q[0] + (2.1 if q[0] < 30 else -2.0), q[1], 90 if q[0] < 30 else -90, {"up": 5.0, "solid": ""})
	for q: Array in [[17.8, -8.0, 26.0, -9.0], [17.8, 14.0, 26.0, 16.0], [36.0, 7.5, 36.0, 7.5], [49.0, -4.0, 42.0, -6.0], [49.0, 24.0, 42.0, 22.0]]:
		spot("hall", Vector3(q[0], 7.0 if q[0] == 36.0 else 5.4, q[1]), Vector3(q[2], -3.0, q[3]), SODIUM if q[0] < 40 else COLD, 26.0, 20.0, 56.0, q[0] == 36.0)
	for q: Array in [[14.6, 20.6, 0], [51.6, 14.6, 40], [14.2, -4.0, 10]]:
		prop("hall", "drum_cluster", q[0], q[1], q[2], {"up": 5.0})
	for q: Array in [[14.4, 16.0], [32.4, 12.6], [51.6, -11.6], [39.8, 2.2]]:
		_barrel("hall", q[0], q[1], 5.0)
	prop("hall", "sandbags", 38.6, 7.6, 90, {"up": 5.0})
	prop("hall", "jersey_barrier", 33.0, 3.6, 20, {"up": 5.0})
	prop("hall", "crate_stack", 18.0, 28.6, 0, {"up": 5.0})
	prop("hall", "pallet_racking", 14.0, 26.0, 90, {"up": 5.0})

	# And below it: what nobody was meant to see until spring.
	var n := 0
	for q: Array in [[22.5, -10.5, 20, "sedan", "MARCH 3"], [28.0, -8.0, 95, "wagon", "JUNE 19"], [33.5, -9.0, 160, "hatch", "TOMORROW"], [43.5, -9.5, 10, "sedan", "APRIL 8"], [23.0, 0.5, 80, "hatch", "MAY 2"], [44.0, -2.0, 0, "wagon", "MARCH 19"],
			[22.8, 14.5, 130, "sedan", "JULY 30"], [29.0, 17.0, 20, "wagon", "AUGUST 4"], [34.0, 18.0, 88, "hatch", "MARCH 11"], [36.0, 26.0, 0, "sedan", "JANUARY 9"], [44.0, 26.5, 95, "hatch", "FEBRUARY 2"], [31.5, 27.5, 60, "wagon", "MAY 30"]]:
		_wreck("hall", q[3], q[0], q[1], q[2], 0.0, q[4])
		if n % 3 == 0:
			prop("hall", "car_%s_wreck" % ["hatch", "sedan", "wagon"][n % 3], q[0] + 0.2, q[1] + 0.1, q[2] + 14.0, {"up": 1.42, "tilt": 3.0, "nav": false})
		n += 1
	for q: Array in [[26.4, 3.0], [44.6, 8.0], [21.0, 26.8]]:
		prop("hall", "tyre_stack", q[0], q[1], q[0] * 20.0)
	for q: Array in [[25.0, -3.6], [44.4, 15.8]]:
		barrel("hall", q[0], q[1])
	for q: Array in [[24.0, -4.0], [44.0, 4.0], [25.0, 21.0], [39.0, 24.0]]:
		bulb("hall", q[0], q[1], 1.6, Color("c23a28"), 1.6, 7.5)

	# The bridge, and the power that brings it down.
	var br := mover("bridge", "hall", 44, 7.5, 5.0 + 4.6, 0.0, false)
	br.box("grate", Vector3(6.1, 0.1, 2.6), Vector3(0, -0.05, 0))
	for z: float in [-1.3, 1.3]:
		br.box("paint_yellow", Vector3(6.1, 0.18, 0.08), Vector3(0, -0.08, z), 0.01, false)
		br.box("paint_yellow", Vector3(6.1, 0.05, 0.05), Vector3(0, 1.0, z), 0.01)
		for x: float in [-2.9, -1.0, 1.0, 2.9]:
			br.box("paint_yellow", Vector3(0.05, 1.0, 0.05), Vector3(x, 0.5, z), 0.01, false)
	for x: float in [-2.7, 2.7]:
		var g := Geo.new()
		g.tube("steel_dark", Vector3(44 + x, 9.0, 6.25), Vector3(0, -4.4, 0), 0.03, 6)
		g.tube("steel_dark", Vector3(44 + x, 9.0, 8.75), Vector3(0, -4.4, 0), 0.03, 6)
		g.build(b.rooms["hall"].node, b.rooms["hall"].layer)
	way("bridge", Vector3(40.4, 0, 7.5), Vector3(47.6, 0, 7.5), true, false)

	# The press.
	prop("press", "vehicle_lift", 17.4, -26.0, 0, {"live": true, "solid": "mesh"})
	prop("press", "car_sedan_wreck", 17.4, -26.0, 90, {"up": 1.85})
	prop("press", "car_half", 24.0, -27.4, 90, {"up": 0.7})
	# The way up to the walkway. Someone has to be able to climb them.
	prop("press", "crate_stack", 30.4, -19.6, 0, {"steady": true})
	prop("press", "crate_stack", 30.4, -18.4, 0, {"steady": true})
	prop("press", "crate_stack", 30.4, -18.4, 8, {"up": 0.91, "steady": true})
	prop("press", "pallet_racking", 14.0, -20.6, 90)
	(prop("press", "generator", 28.8, -30.6, 0).get_meta("body") as Breakable).need = "power"    # it has something to do first
	prop("press", "tool_chest", 20.0, -14.8, 180)
	wall("press", "pipe_manifold", "n", 15.6)
	barrel("press", 29.4, -23.6)
	barrel("press", 19.4, -18.4)
	spot("press", Vector3(24, 6.2, -21.0), Vector3(24, 0, -23.4), SODIUM, 14.0, 12.0, 62.0)
	bulb("press", 16.4, -17.0, 4.4, SODIUM, 1.8, 8.0)
	bulb("press", 33.0, -29.0, 5.0, Color("ff7a4a"), 1.4, 7.0)
	switch_("press", "control_panel", 24.0, -31.8, 0, "Restore power", "power", {"up": 0.6, "point": 0.6, "out": 0.5, "solid": ""})
	beacon("press", 24.0, -31.6, 2.9)

	# The culvert: you have to be in the water to notice it.
	water("culvert", -0.55)
	bulb("culvert", 39.5, -17.6, 1.9, Color("ffc53a"), 1.2, 5.0)
	b_ledge()
	item("culvert", "cat_suit", 39.5, -18.8, {"up": 1.1, "jump": true})
	item("culvert", "goodwill_token", 38.2, -18.9, {"up": 1.1, "jump": true})
	item("culvert", "goodwill_token", 40.8, -18.9, {"up": 1.1, "jump": true})
	secret("culvert", [37.2, -19.8, 41.8, -14.6])

	# Cold store.
	for z: float in [-4.6, 0.0, 6.6]:
		for x: float in [59.0, 61.8, 66.4]:
			prop("store", "pallet_racking", x, z + (0.0 if x < 66 else 0.6), 0)
	for q: Array in [[71.6, -6.6, 0], [71.4, 10.4, 30], [55.0, 10.6, 80]]:
		prop("store", "crate_stack", q[0], q[1], q[2])
	for z: float in [-3.0, -1.0, 5.0, 7.0]:
		prop("store", "evidence_cage", 70.0, z, 90)
	var pump := switch_("store", "flood_pump", 71.4, 2.0, -90, "Open the drain", "drained", {"point": 1.0, "out": 1.0, "turn": Vector3(0, 0, 5.0), "sound": "switch"})
	pump.need = "power"
	paper("store", 70.4, 3.8, 0.95, -90, "pump", {"model": "props/claimant_file"})
	prop("store", "crate_stack", 70.4, 3.8, 0)
	for q: Array in [[56.0, 2.0], [64.2, 2.6], [64.2, -6.4], [70.6, 2.0]]:
		bulb("store", q[0], q[1], 4.2, COLD, 2.0, 8.0, q[0] == 64.2)
	barrel("store", 57.0, -6.6)
	barrel("store", 64.4, 9.6)

	# The sump.
	flat_water("sump", DOWN + 0.12)
	wall("sump", "pipe_manifold", "e", 17.6)
	wall("sump", "pipe_manifold", "n", 66.0)
	prop("sump", "generator", 55.0, 32.4, 90)
	prop("sump", "crate_stack", 64.0, 22.0, 10)
	prop("sump", "sandbags", 58.6, 28.6, 0)
	prop("sump", "drum_cluster", 71.4, 30.6, 0)
	prop("sump", "pallet_racking", 73.6, 22.4, 90)
	prop("sump", "crate_stack", 73.8, 27.2, 0)
	barrel("sump", 62.4, 17.0)
	barrel("sump", 70.4, 27.0)
	for q: Array in [[57.0, 19.0, COLD], [64.0, 28.0, SODIUM], [71.6, 18.0, COLD]]:
		bulb("sump", q[0], q[1], 3.4, q[2], 2.2, 9.0, q[0] == 64.0)
	item("sump", "catastrophe_launcher", 64.0, 22.0, {"up": 0.91, "flag": "launcher"})
	bulb("cell", 77.4, 23.4, 2.4, Color("ff9a5a"), 1.4, 5.0)
	item("cell", "emergency_reserve", 78.4, 21.6)
	item("cell", "canister_crate", 76.4, 21.4)
	prop("cell", "tool_chest", 79.4, 24.6, -90)
	secret("cell", [75.3, 20.3, 79.7, 26.8])

	# The pit.
	for q: Array in [[54.6, 47.0, 10, "wagon"], [71.0, 40.0, 70, "sedan"], [71.4, 56.6, 120, "hatch"], [60.0, 57.4, 95, "sedan"]]:
		_wreck("pit", q[3], q[0], q[1], q[2])
		prop("pit", "car_%s_wreck" % ["hatch", "wagon", "sedan"][int(q[0]) % 3], q[0], q[1], q[2] + 9.0, {"up": 1.42, "nav": false})
	prop("pit", "car_half", 63.0, 48.6, 0, {"up": 0.9})
	for q: Array in [[57.2, 42.0], [69.0, 48.0], [64.0, 60.0], [48.0, 48.0]]:
		_barrel("pit", q[0], q[1], 2.8 if q[0] == 48.0 else 0.0)
	for q: Array in [[54.0, 41.0], [72.0, 48.0], [56.0, 54.0]]:
		spot("pit", Vector3(q[0], 5.6, q[1]), Vector3(q[0], DOWN, q[1] + 1.0), SODIUM, 18.0, 15.0, 58.0, q[0] == 72.0)
	bulb("pit", 48.0, 40.0, 6.0, COLD, 2.0, 9.0)
	bulb("pit", 48.0, 56.0, 6.0, COLD, 2.0, 9.0)
	beacon("pit", 63.0, 45.1, 5.6)
	var lift := prop("lift2", "lift_cage", 78.9, 48, -90, {"solid": "mesh", "nav": false})
	bulb("lift2", 78.6, 48, 2.5, Color("ffe8c8"), 1.8, 6.0, true)
	sign_("pit", "RECORDS", Vector3(76.7, -1.4, 48), -90, 0.42, "paint_yellow", Color("111214"))
	way_out("lift2", [77.4, 46.6, 80.6, 49.4], {"model": lift})

	# Supplies.
	for q: Array in [["intake", "staples_large", 1.2, 3.6], ["intake", "bandage", 11.6, 16.6], ["bureau", "medical_case", 11.8, -6.2], ["bureau", "fasteners_large", 5.4, -5.8], ["bureau", "staples_large", 1.0, -0.4],
			["press", "fasteners_large", 14.4, -30.6], ["press", "staples_large", 28.6, -28.4], ["press", "medical_case", 33.6, -15.4], ["press", "bandage", 20.4, -31.0],
			["store", "staples_large", 55.0, -6.6], ["store", "fasteners_large", 64.2, -3.4], ["store", "medical_case", 64.0, 10.6], ["store", "vest", 71.8, -2.0], ["store", "bandage", 72.0, 7.4],
			["sump", "canister_crate", 66.0, 21.6], ["sump", "staples_large", 57.0, 32.6], ["sump", "medical_case", 55.0, 15.6], ["sump", "fasteners_large", 72.8, 32.8],
			["pit", "canister_crate", 56.8, 60.4], ["pit", "staples_large", 74.8, 36.0], ["pit", "medical_case", 75.0, 60.4], ["pit", "bandage", 63.0, 36.0], ["pit", "bandage", 69.0, 60.6]]:
		item(q[0], q[1], q[2], q[3])
	for q: Array in [["staples_large", 15.0, 28.4], ["bandage", 14.4, -12.6], ["fasteners_small", 40.0, 12.8], ["medical_case", 51.6, 16.0], ["staples_large", 51.8, -5.8]]:
		item("hall", q[0], q[1], q[2], {"up": 5.0})
	for q: Array in [["medical_case", 42.6, 17.0], ["canister_crate", 26.0, -11.6], ["staples_large", 21.4, 18.2], ["fasteners_large", 45.4, -11.8], ["bandage", 39.4, -11.0], ["vest", 24.6, 27.8]]:
		item("hall", q[0], q[1], q[2], {"need": "drained"})
	for q: Array in [["fasteners_large", 48.4, 36.0], ["canister", 48.4, 44.0], ["medical_case", 48.4, 60.6]]:
		item("pit", q[0], q[1], q[2], {"up": 2.8})
	item("hall", "audit_repeater", 36.0, 7.5, {"up": 5.0, "flag": "repeater", "load": 100})
	item("press", "goodwill_token", 33.2, -24.0, {"up": 3.1, "jump": true})
	item("press", "goodwill_token", 33.2, -26.0, {"up": 3.1, "jump": true})
	item("press", "rapid_authority", 33.2, -30.2, {"up": 3.1, "jump": true})
	secret("press", [31.6, -31.4, 34.6, -20.0])


func b_ledge() -> void:
	var r: Builder.Room = b.rooms["culvert"]
	var g := Geo.new()
	g.box("concrete", Transform3D(Basis(), Vector3(39.5, -0.65, -18.9)), Vector3(4.6, 1.1, 1.7), 0.03, "stone")
	g.build(r.node, r.layer)
	g.build_body(r.node)


## Barrels up on something.
func _barrel(room: String, x: float, z: float, up: float) -> void:
	barrel(room, x, z)
	barrels[-1].position.y += up


func _gear() -> void:
	## Chains and cables, so the hanging cars hang from something.
	var r: Builder.Room = b.rooms["hall"]
	var g := Geo.new()
	for q: Array in [[24.0, -6.0], [44.0, 22.0]]:
		g.box("paint_yellow", Transform3D(Basis(), Vector3(q[0], 8.35, q[1])), Vector3(1.6, 0.5, 1.2), 0.03)
		for i in 2:
			g.tube("steel_dark", Vector3(q[0] - 0.2 + i * 0.4, 8.1, q[1]), Vector3(0, -2.4, 0), 0.018, 6)
	g.build(r.node, r.layer)


# ------------------------------------------------------------------ what happens

func story() -> void:
	Sfx.ambience("salvage", -6.0)
	hum("press", "pump_loop", 28.8, -30.6)
	hum("sump", "pump_loop", 55.0, 32.4)
	hum("bureau", "electric_loop", 0.8, -4.4, -14.0)
	RenderingServer.global_shader_parameter_set("ink_level", 0.22)
	zone("intake", [0.4, 4, 6, 16], func() -> void: Sfx.say("m_201"))
	on("repeater", _repeater)
	on("power", _power)
	on("drained", _drained)
	on("launcher", _launcher)
	ink("intake", "PLEASE KEEP THE AISLES CLEAR", Vector3(0.2, 2.2, 5.2), 90, 0.26)
	ink("bureau", "THEY SIGNED FOR THESE IN DECEMBER", Vector3(6.4, 2.6, 1.8), 180, 0.26)
	ink("store", "NOBODY IS HURT YET", Vector3(63.0, 3.4, -7.8), 0, 0.5)
	ink("sump", "NOT FINISHED", Vector3(53.2, -2.4, 29.0), 90, 0.5)
	ink("pit", "AN ACCIDENT IS ONLY A COST NOBODY PLANNED", Vector3(63.0, 0.4, 61.8), 180, 0.62, 0.0, 26.0)
	ink("hall", "HOLD FOR SPRING", Vector3(33.0, -2.6, -13.7), 0, 0.9, 0.0, 22.0)

	foes("intake", [["mail", 9.6, 11.0, -90], ["mail", 11.4, 8.8, -90, {"many": 1}]], "intake")
	foes("bureau", [["warden", 11.0, -5.4, 0], ["mail", 3.4, -2.6, 0]], "bureau")
	foes("hall", [["hound", 16.4, 0.6, 160, {"up": 5.0}], ["warden", 16.6, 25.4, 180, {"up": 5.0}], ["mail", 15.4, 21.8, 180, {"up": 5.0}], ["hound", 17.0, -6.6, 20, {"up": 5.0, "many": 2}], ["clerk", 35.0, 11.6, -90, {"up": 5.0}], ["clerk", 38.0, 3.6, -90, {"up": 5.0, "many": 1}]], "quay")
	foes("press", [["hound", 24.0, -20.0, 0], ["clerk", 27.6, -17.4, -60], ["warden", 16.0, -29.4, 30], ["clerk", 33.0, -28.0, -60, {"up": 3.1}], ["hound", 29.8, -26.0, -30, {"many": 1}], ["warden", 33.0, -17.0, -90, {"up": 3.1, "many": 2}]], "press")
	foes("store", [["warden", 56.8, 7.0, -110], ["hound", 63.8, 1.6, -90], ["hound", 63.8, 5.0, -90, {"many": 1}], ["clerk", 69.0, -5.6, -80], ["warden", 72.0, 9.0, -120], ["mail", 57.0, -2.4, -90], ["mail", 64.4, -6.0, -90]], "store")
	checkpoint("hall", [13.4, 9.6, 18.6, 14.6])
	checkpoint("hall", [13.4, -13.4, 18.6, -10.0], {"after": "power"})
	checkpoint("hall", [47.4, -6.0, 52.6, 6.0], {"after": "drained"})
	checkpoint("sump", [60.0, 29.0, 68.0, 33.6], {"after": "launcher"})

	arena("crusher", "pit", [54, 37, 74, 60], ["pit"], [
		[["hound", 72, 44, DOWN], ["hound", 72, 53, DOWN], ["clerk", 48.4, 42, -2.2], ["clerk", 48.4, 54, -2.2], ["mail", 57, 50, DOWN, {"many": 1}]],
		[["drone", 63, 40, -1.0], ["drone", 63, 56, -1.0], ["mass", 72, 60, DOWN], ["mail", 57, 56, DOWN], ["mail", 69, 37, DOWN], ["warden", 48.2, 50.4, -2.2, {"many": 2}]],
		[["mass", 73, 37, DOWN], ["mass", 57, 53, DOWN, {"many": 2}], ["hound", 57, 44, DOWN], ["hound", 73.6, 51, DOWN], ["drone", 58, 48, -0.6], ["drone", 69, 48, -0.6, {"many": 1}], ["clerk", 48.4, 58, -2.2], ["warden", 48.4, 38, -2.2]],
	])
	on("crusher_clear", func(i: bool) -> void:
		doors["lift2"].unlock(i)
		if not i:
			goal("Take the lift down to Records")
			Sfx.say("m_204"))
	zone("pit", [54, 36, 74, 60], func() -> void: Sfx.say("m_203"))


func _drop_in(list: Array) -> void:
	for q: Array in list:
		if int((q[4] if q.size() > 4 else {}).get("many", 0)) > Game.rules().many:
			continue
		summon(q[0], Vector3(q[1], q[2], q[3]))


func _repeater(instant: bool) -> void:
	goal("Restore power. The switch is through the north door")
	if instant:
		return
	after(0.6, func() -> void:
		_drop_in([["drone", 28, 3.0, -2], ["drone", 28, 3.0, 17], ["hound", 20.0, 0.05, 7.5], ["mail", 38, 0.05, 12.6], ["mail", 33, 0.05, 2.4, {"many": 1}]]))


func _power(instant: bool) -> void:
	doors["store"].unlock(instant)
	movers["bridge"].go(Vector3(0, -4.6, 0), 5.0, instant)
	open_way("bridge", true)
	goal("Cross to the east side and open the drain")
	if instant:
		return
	Sfx.play("power_down", -4.0, 1.5)
	after(1.0, func() -> void:
		_drop_in([["mail", 18, 0.05, -17], ["hound", 27.6, 0.05, -21.0], ["warden", 16, 0.05, -20.4], ["mail", 23, 0.05, -18, {"many": 1}]]))
	after(6.0, func() -> void:
		_drop_in([["drone", 42, 3.0, 0], ["drone", 42, 3.0, 16, {"many": 1}], ["warden", 50, 0.05, 6.4], ["clerk", 50, 0.05, -6]]))


## The tide goes out.
func _drained(instant: bool) -> void:
	drain("hall", DOWN + 0.1, 13.0, instant)
	drain("culvert", -1.1, 5.0, instant)
	var tw := create_tween()
	tw.tween_method(func(y: float) -> void: RenderingServer.global_shader_parameter_set("wet_height", y), -0.4, DOWN + 0.6, 0.1 if instant else 90.0)
	doors["sump"].unlock(true)
	goal("Go down")
	foes("hall", [["mass", 37.0, 22.6, 90, {"group": ""}], ["hound", 24.0, -7.6, 60], ["hound", 41.0, -11.6, -120], ["mail", 29.6, -4.0, 40], ["mail", 43.4, 1.0, 20], ["mail", 26.0, 12.6, 60], ["warden", 30.6, 21.4, 90], ["warden", 43.6, -6.0, 0, {"many": 1}], ["clerk", 22.0, 21.4, 90], ["clerk", 41.6, 16.6, 0, {"many": 1}]], "wrecks")
	foes("sump", [["mail", 57.6, 25.6, -90], ["mail", 58.0, 21.0, -90], ["clerk", 67.0, 30.6, -90], ["warden", 70.6, 23.4, -90], ["hound", 66.4, 26.0, -90, {"many": 1}]], "sump")
	if instant:
		return
	Sfx.play("collapse", 0.0, 0.7)
	Sfx.burst("water_drain", 9.0, 0.0)
	Fx.shake = 0.5
	after(2.0, func() -> void: _drop_in([["hound", 60.6, 0.05, 2.2], ["mail", 64.2, 0.05, 8.4], ["mail", 57, 0.05, 1.4]]))
	after(9.0, func() -> void: Sfx.say("m_202"))


func _launcher(instant: bool) -> void:
	goal("Through the shutter to the south")
	if instant:
		return
	after(0.8, func() -> void:
		_drop_in([["mass", 71.0, DOWN + 0.05, 20.4], ["mail", 58, DOWN + 0.05, 17], ["mail", 57, DOWN + 0.05, 31], ["mail", 66, DOWN + 0.05, 31, {"many": 1}]]))
