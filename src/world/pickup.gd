class_name Pickup
extends Node3D
## Things to walk into. The shape says what it is, the light says you want it.

const GIVE := {
	"staples_small": ["ammo", "staples", 24, "Staples"], "staples_large": ["ammo", "staples", 80, "Carton of staples"],
	"fasteners_small": ["ammo", "fasteners", 6, "Fasteners"], "fasteners_large": ["ammo", "fasteners", 18, "Box of fasteners"],
	"canister": ["ammo", "canisters", 2, "Canister"], "canister_crate": ["ammo", "canisters", 7, "Crate of canisters"],
	"toner_cell": ["ammo", "toner", 30, "Toner cell"], "toner_pack": ["ammo", "toner", 90, "Toner pack"],
	"bandage": ["heal", "", 15, "Bandage"], "medical_case": ["heal", "", 35, "Medical case"], "goodwill_token": ["over", "", 5, "Goodwill"],
	"vest": ["armour", "1", 100, "Loss control vest"], "cat_suit": ["armour", "2", 200, "Catastrophe suit"],
	"emergency_reserve": ["over", "", 100, "Emergency reserve"],
	"card_red": ["key", "red", 0, "Red access"], "card_cyan": ["key", "cyan", 0, "Blue access"], "card_yellow": ["key", "yellow", 0, "Yellow access"],
	"binder": ["bound", "", 25, "Temporary binder: nothing can touch you"], "rapid_authority": ["rapid", "", 25, "Rapid authority"],
	"floor_plan": ["map", "", 0, "Floor plan"],
}
const TONE := {"ammo": Color("ffd08a"), "heal": Color("ffffff"), "over": Color("ff5a5a"), "armour": Color("8fe0c0"), "key": Color("ffffff"), "bound": Color("ff4040"), "rapid": Color("ffc53a"), "map": Color("7fd4ff"), "weapon": Color("ffe9c8")}

var what := "staples_small"
var id := ""
var opt := {}
var room_layer := 0xFFFF
var _spin: Node3D
var _t := randf() * 6.0
var _weapon := false
var _lift := 0.0


func counts() -> bool:
	return what in ["goodwill_token", "emergency_reserve", "cat_suit", "vest", "binder", "rapid_authority", "floor_plan"]


func _ready() -> void:
	_weapon = Arsenal.DEFS.has(what)
	_lift = 0.35 if what.begins_with("card") else 0.0
	# Only the ones worth showing off turn round.
	set_process(_weapon or what.begins_with("card") or what in ["emergency_reserve", "binder", "rapid_authority", "goodwill_token"])
	if opt.has("need"):
		visible = false
		Game.level.on(opt.need, func(_i: bool) -> void:
			if is_instance_valid(self):
				visible = true)
	_spin = Node3D.new()
	add_child(_spin)
	var m := Mats.model(("weapons/" if _weapon else "pickups/") + what, "local")
	_spin.add_child(m)
	if _weapon:
		for n: String in ["hand_l", "hand_r"]:
			var h := m.find_child(n, true, false) as Node3D
			if h:
				h.visible = false
				h.queue_free()
		m.scale = Vector3.ONE * 1.35
		m.rotation = Vector3(0.0, PI * 0.5, 0.25)
		m.position = Vector3(0, 0.75, 0)
	for mi: MeshInstance3D in m.find_children("*", "MeshInstance3D", true, false):
		mi.layers = 1 << 16
		mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		mi.visibility_range_end = 60.0
		# These turn all the time, and a turning thing makes every lamp near it draw its shadows again.
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var g: String = "weapon" if _weapon else GIVE[what][0]
	var c: Color = TONE[g]
	if g == "key":
		c = Door.TONES[GIVE[what][1]]
	if g != "ammo" or what.ends_with("large") or what.ends_with("crate") or what.ends_with("pack"):
		var l := OmniLight3D.new()
		l.light_color = c
		l.light_energy = 1.5 if g in ["key", "weapon", "bound", "over"] else 0.6
		l.omni_range = 3.4 if g in ["key", "weapon", "bound"] else 2.2
		l.position.y = 0.7
		l.light_specular = 0.08
		l.distance_fade_enabled = true
		l.distance_fade_begin = 22.0
		l.distance_fade_length = 6.0
		l.light_cull_mask = room_layer | ((0x7 if RenderingServer.get_current_rendering_method() == "gl_compatibility" else 0xF) << 16)
		add_child(l)


func _process(dt: float) -> void:
	if not is_visible_in_tree():
		return
	_t += dt
	_spin.rotation.y += dt * 1.3
	_spin.position.y = 0.12 + 0.05 * sin(_t * 2.0) + _lift


func collect(p: Player) -> bool:
	if not p.alive or not visible:
		return false
	var c := Color.WHITE
	var words := ""
	if _weapon:
		var fresh := p.arms.add(what, opt.get("load", {"staples": 40, "fasteners": 12, "canisters": 6, "toner": 60}[Arsenal.DEFS[what].ammo]))
		words = Arsenal.DEFS[what].name
		c = TONE.weapon
		Sfx.play("pickup_weapon" if fresh else "pickup_ammo")
		if fresh:
			Game.level.get_parent().new_weapon(what)
	else:
		var g: Array = GIVE[what]
		words = g[3]
		c = TONE[g[0]]
		match g[0]:
			"ammo":
				if not p.arms.give(g[1], g[2]):
					return false
				Sfx.play("pickup_ammo", -4.0)
			"heal":
				if not p.heal(g[2]):
					return false
				Sfx.play("pickup_health", -3.0)
			"over":
				if not p.heal(g[2], true):
					return false
				Sfx.play("pickup_big" if g[2] > 20 else "pickup_health", -3.0)
			"armour":
				if p.armour >= g[2]:
					return false
				p.armour = g[2]
				p.armour_kind = int(g[1])
				Sfx.play("pickup_armor", -3.0)
			"key":
				p.keys[g[1]] = true
				c = Door.TONES[g[1]]
				Sfx.play("pickup_key")
			"bound":
				p.bound = g[2]
				Sfx.play("pickup_big")
			"rapid":
				p.rapid = g[2]
				Sfx.play("pickup_big")
			"map":
				for r in Game.level.b.order:
					Game.level.visited[r.id] = true
				Sfx.play("pickup_key")
	if counts():
		Game.level.tally.items += 1
	p.picked.emit(words, c)
	if opt.has("flag"):
		Game.level.do(opt.flag)
	queue_free()
	return true
