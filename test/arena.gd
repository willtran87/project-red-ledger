extends Level
# A box to fight in.  -- arena.tscn args
func plan() -> void:
	b.room("a", [0, 0, 24, 18], 0.0, 5.0, "lobby")
	b.room("b", [24, 4, 34, 12], 0.0, 3.2, "office")
	b.room("c", [34, 4, 46, 16], 0.0, 4.0, "service")
	set_meta("d1", b.door("a", "b", Vector2(24, 8), 1.8, 2.4))
	set_meta("d2", b.door("b", "c", Vector2(34, 8), 1.8, 2.4))
	start_pos = Vector3(3, 0.1, 9)
	start_yaw = -PI * 0.5
	music_id = "ch1"
	objective = "Test everything"
func furnish() -> void:
	for x: float in [6.0, 18.0]:
		for z: float in [5.0, 13.0]:
			troffer("a", x, z, Color("fff0dc"), 3.0)
	troffer("b", 29, 8)
	bulb("c", 40, 10, 3.4, Color("ffd9a8"), 4.0, 12.0, true)
	door("one", get_meta("d1"))
	door("two", get_meta("d2"), {"key": "red"})
	prop("a", "desk", 12, 6, 20, {"kind": "metal"})
	prop("a", "filing_cabinet", 1.0, 3, 90)
	barrel("a", 14, 12)
	item("a", "twin_bore_riveter", 5, 9)
	item("a", "card_red", 8, 15)
	item("a", "medical_case", 8, 3)
	phone("a", 12, 6, 0.77, 0, ["i_101"], {"now": true})
	player.arms.add("staple_driver", 200)
	foes("a", [["mail", 18, 4, -90], ["mail", 18, 9, -90], ["warden", 20, 14, -90], ["clerk", 21, 9, -90]])
