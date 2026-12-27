extends Node3D
## Behind the title: one desk, still lit, and the rain on the window. The rest of the floor has gone home.

var _cam: Camera3D
var _t := 0.0
var _flash: OmniLight3D
var _next := 5.0
var _lamp: SpotLight3D
var _phone: Node3D


func _ready() -> void:
	var b := Builder.new(self)
	RenderingServer.global_shader_parameter_set("ink_level", 0.12)
	RenderingServer.global_shader_parameter_set("wet_height", -100.0)
	RenderingServer.global_shader_parameter_set("fill_light", Vector3(0.02, 0.026, 0.036))
	b.room("floor", [-7, -5, 9, 7], 0, 3.0, "office")
	b.room("out", [-7, -9, 9, -5], -0.4, 9.0, "yard", {"bare": true, "wall": "concrete_dark", "parapet": 0.4})
	b.window("floor", "out", Vector2(1.6, -5), 11.0, 2.0, 0.75, {"bars": 7, "glass": "glass"})
	add_child(Look.environment({"sky": Color("0b111b"), "ambient": Color("8fa4c0"), "ambient_energy": 0.16, "exposure": 1.35, "fog": 0.012, "gi": true}))
	b.build()
	var static_props: Array = []
	static_props.append(_put("props/desk", 1.7, -2.6, 180))
	static_props.append(_put("props/office_chair", 1.2, -1.5, 155))
	static_props.append(_put("props/desk_clutter_b", 1.7, -2.6, 180, 0.755))
	static_props.append(_put("props/desk_lamp", 2.25, -2.85, 200, 0.75))
	_phone = _put("props/desk_phone", 1.05, -2.5, 170, 0.75)
	static_props.append(_phone)
	var st := Mats.model("weapons/claim_stamp")
	for n: String in ["hand_r", "plate_approved"]:
		var h := st.find_child(n, true, false) as Node3D
		if h:
			h.visible = false
	add_child(st)
	st.position = Vector3(1.62, 0.9, -2.28)
	st.rotation = Vector3(0, 0.5, 0)
	static_props.append(st)
	static_props.append(_put("props/filing_cabinet", 4.2, -4.4, 0))
	static_props.append(_put("props/filing_cabinet", 4.75, -4.4, 0))
	static_props.append(_put("props/potted_plant", 5.8, -4.2, 0))
	static_props.append(_put("props/paper_pile_b", 3.4, -2.2, 30))
	static_props.append(_put("props/cubicle_desk", 6.0, -1.0, -90))
	static_props.append(_put("props/trash_bin", 0.5, -2.7, 0))
	static_props.append(_put("props/water_cooler", -1.8, -4.5, 0))
	MeshMerge.merge_nodes(self, static_props, "title_props")
	_lamp = SpotLight3D.new()
	_lamp.light_color = Color("ffcf8e")
	_lamp.light_energy = 9.0
	_lamp.spot_range = 5.0
	_lamp.spot_angle = 58.0
	_lamp.shadow_enabled = true
	_lamp.light_size = 0.04
	add_child(_lamp)
	_lamp.look_at_from_position(Vector3(2.15, 1.32, -2.7), Vector3(1.6, 0.7, -2.45))
	var bounce := OmniLight3D.new()
	bounce.light_color = Color("ffb870")
	bounce.light_energy = 0.7
	bounce.omni_range = 4.5
	bounce.position = Vector3(1.7, 1.25, -2.2)
	add_child(bounce)
	var night := DirectionalLight3D.new()
	night.light_color = Color("86a6dc")
	night.light_energy = 0.5
	night.shadow_enabled = true
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		night.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	night.rotation = Vector3(deg_to_rad(-32), deg_to_rad(196), 0)
	add_child(night)
	_flash = OmniLight3D.new()
	_flash.light_color = Color("b8d0ff")
	_flash.omni_range = 30.0
	_flash.shadow_enabled = true
	_flash.light_energy = 0.0
	_flash.visible = false
	_flash.position = Vector3(3, 5, -8)
	add_child(_flash)
	_city()
	_rain()
	_cam = Camera3D.new()
	_cam.fov = 38.0
	_cam.far = 400.0
	add_child(_cam)
	_cam.current = true
	if RenderingServer.get_current_rendering_method() != "gl_compatibility":
		var at := CameraAttributesPractical.new()
		at.dof_blur_far_enabled = true
		at.dof_blur_far_distance = 7.0
		at.dof_blur_far_transition = 8.0
		at.dof_blur_amount = 0.05
		_cam.attributes = at
	Sfx.ambience("office_night", -8.0)
	_move()


func _exit_tree() -> void:
	RenderingServer.global_shader_parameter_set("fill_light", Vector3.ZERO)


func _put(path: String, x: float, z: float, deg: float, up := 0.0) -> Node3D:
	var n := Mats.model(path)
	n.position = Vector3(x, up, z)
	n.rotation.y = deg_to_rad(deg)
	add_child(n)
	for mi: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		mi.gi_mode = GeometryInstance3D.GI_MODE_STATIC
	return n


func _city() -> void:
	var l := Level.new()
	l.look = {"sky": Color("0b111b")}
	add_child(l)
	l.set_process(false)
	l.set_physics_process(false)
	l.skyline(Vector3(0, 6, -10), 80.0, 90)


func _rain() -> void:
	var p := GPUParticles3D.new()
	p.amount = 900
	p.lifetime = 0.8
	p.preprocess = 1.0
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(9, 0.1, 2.0)
	m.direction = Vector3(0.1, -1, 0)
	m.spread = 1.0
	m.initial_velocity_min = 11.0
	m.initial_velocity_max = 13.0
	m.gravity = Vector3.ZERO
	p.process_material = m
	var q := QuadMesh.new()
	q.size = Vector2(0.01, 0.4)
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		var sm := ShaderMaterial.new()
		sm.shader = load("res://src/shaders/rain_web.gdshader")
		sm.set_shader_parameter("color", Color(0.65, 0.75, 0.9, 0.22))
		q.material = sm
	else:
		var s := StandardMaterial3D.new()
		s.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		s.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		s.albedo_color = Color(0.65, 0.75, 0.9, 0.22)
		s.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
		q.material = s
	p.draw_pass_1 = q
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.layers = (1 << 19) if RenderingServer.get_current_rendering_method() == "gl_compatibility" else (1 << 18)
	p.position = Vector3(1, 6.5, -7.4)
	p.visibility_aabb = AABB(Vector3(-10, -9, -4), Vector3(20, 10, 8))
	add_child(p)


func _move() -> void:
	var a := Vector3(-1.15 + 0.10 * sin(_t * 0.11), 1.42 + 0.03 * sin(_t * 0.17), 0.95 + 0.08 * cos(_t * 0.09))
	_cam.look_at_from_position(a, Vector3(0.18 + 0.03 * sin(_t * 0.07), 1.16, -2.6))


func _process(dt: float) -> void:
	_t += dt
	_move()
	_lamp.light_energy = 9.0 * (0.97 + 0.03 * sin(_t * 31.0) * sin(_t * 3.3))
	_next -= dt
	if _next < 0.0:
		var k := -_next
		_flash.visible = true
		_flash.light_energy = 14.0 * (exp(-k * 14.0) + 0.7 * exp(-pow((k - 0.2) * 14.0, 2.0)))
		if k > 1.0:
			_flash.light_energy = 0.0
			_flash.visible = false
			_next = randf_range(9.0, 20.0)
			Sfx.play("thunder", -14.0, 0.9, 0.1)
