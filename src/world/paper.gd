class_name Paper
extends Usable
## A document worth reading. Lies there with a small light on it.

var doc := ""
var room_layer := 0xFFFF


func _ready() -> void:
	prompt = "Read"
	var n: Node3D
	if opt.has("model"):
		n = Mats.model(opt.model, "local")
	else:
		n = Node3D.new()
		var g := Geo.new()
		g.box("plastic_dark", Transform3D(Basis(), Vector3(0, 0.006, 0)), Vector3(0.24, 0.012, 0.33), 0.003)
		g.box("paper", Transform3D(Basis(Vector3.UP, 0.04), Vector3(0, 0.0165, 0.008)), Vector3(0.21, 0.004, 0.29), 0.0)
		g.box("chrome", Transform3D(Basis(), Vector3(0, 0.02, -0.15)), Vector3(0.1, 0.014, 0.03), 0.004)
		g.build(n, 1 << 16, false)
		var t := Label3D.new()
		t.text = "NOTICE OF LOSS\n\n--------------------\n------------\n----------------\n\n-----------------\n---------"
		t.font = load("res://assets/fonts/DejaVuSansMono.woff2")
		t.font_size = 40
		t.pixel_size = 0.00035
		t.outline_size = 0
		t.double_sided = false
		t.alpha_cut = Label3D.ALPHA_CUT_DISABLED
		t.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
		var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
		t.modulate = Color(0.1, 0.1, 0.12)
		t.shaded = not compat
		t.rotation.x = -PI * 0.5
		t.position = Vector3(0, 0.022, 0.0)
		t.layers = (1 << 19) if compat else (1 << 16)
		n.add_child(t)
	add_child(n)
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		mi.layers = 1 << 16
	var l := OmniLight3D.new()
	l.light_color = Color("fff0d8")
	l.light_energy = 0.7
	l.omni_range = 1.4
	l.position.y = 0.45
	l.light_specular = 0.1
	l.light_cull_mask = room_layer | ((0x7 if RenderingServer.get_current_rendering_method() == "gl_compatibility" else 0xF) << 16)
	l.distance_fade_enabled = true
	l.distance_fade_begin = 18.0
	l.distance_fade_length = 4.0
	add_child(l)


func can_use() -> bool:
	return visible and (not opt.has("need") or Game.level.done(opt.need))


func use(_p: Player) -> void:
	Sfx.play("impact_paper", -4.0, 1.2)
	Game.level.take(id)
	Game.level.get_parent().read_document(doc)
	if opt.has("flag"):
		Game.level.do(opt.flag)


func spent() -> void:
	pass
