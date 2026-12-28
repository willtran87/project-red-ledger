class_name Mats
## Every material in the game, by name. Models from Blender use the same names.

const TILE := {
	"drywall": 3.0, "acoustic": 1.2, "carpet": 2.0, "terrazzo": 2.4, "tile_white": 1.2, "walnut": 2.4,
	"marble_black": 3.0, "concrete": 3.0, "concrete_floor": 4.0, "asphalt": 3.0, "steel": 1.0, "paint": 2.0,
	"corrugated": 2.0, "rust": 2.0, "brass": 1.0, "perforated": 0.5, "grate": 1.0, "paper_stack": 1.0,
	"paper_stone": 3.0, "bone_paper": 2.0, "cardboard": 1.0, "leather": 0.6, "cloth": 0.4, "rubber": 0.5,
	"plastic": 0.5, "char": 1.0, "wax": 1.0, "hazard": 2.0,
}

## name: [texture, {shader parameters}]
const DEFS := {
	"drywall": ["drywall", {}],
	"drywall_grey": ["drywall", {"tint": Color("8d9194")}],
	"drywall_red": ["drywall", {"tint": Color("8e1a23")}],
	"acoustic": ["acoustic", {"macro": 0.15}],
	"carpet": ["carpet", {}],
	"carpet_red": ["carpet", {"tint": Color(2.6, 0.55, 0.6)}],
	"terrazzo": ["terrazzo", {"macro": 0.15}],
	"tile_white": ["tile_white", {}],
	"tile_green": ["tile_white", {"tint": Color("7fa698")}],
	"walnut": ["walnut", {"macro": 0.2, "spec": 0.55}],
	"marble_black": ["marble_black", {"macro": 0.1, "spec": 0.6}],
	"concrete": ["concrete", {}],
	"concrete_dark": ["concrete", {"tint": Color("7a7d80")}],
	"concrete_floor": ["concrete_floor", {}],
	"asphalt": ["asphalt", {}],
	"steel": ["steel", {"tint_metal": 1.0, "wear_amount": 0.35}],
	"steel_dark": ["steel", {"tint": Color("5b6066"), "tint_metal": 1.0, "rough_add": 0.08, "wear_amount": 0.8}],
	"gunmetal": ["steel", {"tint": Color("3a3e44"), "tint_metal": 1.0, "rough_add": 0.1, "wear_amount": 0.9}],
	"chrome": ["steel", {"tint": Color("e8ebee"), "tint_metal": 1.0, "rough_mul": 0.45}],
	"paint_white": ["paint", {}],
	"paint_grey": ["paint", {"tint": Color("7d8388")}],
	"paint_dark": ["paint", {"tint": Color("2c2f34")}],
	"paint_black": ["paint", {"tint": Color("131417")}],
	"paint_red": ["paint", {"tint": Color("b3141f")}],
	"paint_yellow": ["paint", {"tint": Color("d9a21f")}],
	"paint_green": ["paint", {"tint": Color("3e6a5e")}],
	"paint_blue": ["paint", {"tint": Color("2f4a63")}],
	"car_red": ["paint", {"tint": Color("7a0f18"), "rough_mul": 0.4}],
	"car_blue": ["paint", {"tint": Color("1f3850"), "rough_mul": 0.4}],
	"car_white": ["paint", {"tint": Color("c9cac6"), "rough_mul": 0.4}],
	"car_green": ["paint", {"tint": Color("33544a"), "rough_mul": 0.4}],
	"corrugated": ["corrugated", {}],
	"rust": ["rust", {}],
	"brass": ["brass", {"tint_metal": 1.0, "wear_color": Color("f0cd86"), "wear_amount": 0.6}],
	"brass_dark": ["brass", {"tint": Color("7a6446"), "tint_metal": 1.0, "wear_color": Color("d9ae62"), "wear_amount": 0.8}],
	"perforated": ["perforated", {}],
	"grate": ["grate", {"_shader": "cut"}],
	"paper_stack": ["paper_stack", {"wear_color": Color("f1eadb"), "wear_metal": 0.0, "wear_amount": 0.4}],
	"paper_stone": ["paper_stone", {"wear_color": Color("cfc6b0"), "wear_metal": 0.0, "wear_amount": 0.5}],
	"paper": ["bone_paper", {"tint": Color(1.1, 1.1, 1.08), "wear_amount": 0.0, "rough_add": 0.05}],
	"bone_paper": ["bone_paper", {"wear_color": Color("e2d9c5"), "wear_metal": 0.0, "wear_amount": 0.5}],
	"envelope": ["cardboard", {"tint": Color(1.35, 1.35, 1.3), "wear_color": Color("e8d6b4"), "wear_metal": 0.0, "wear_amount": 0.6}],
	"cardboard": ["cardboard", {"wear_color": Color("c9ab82"), "wear_metal": 0.0, "wear_amount": 0.6}],
	"leather": ["leather", {"wear_color": Color("7b5a45"), "wear_metal": 0.0, "wear_amount": 0.5}],
	"leather_red": ["leather", {"tint": Color(4.4, 0.75, 0.75), "wear_metal": 0.0, "wear_amount": 0.3}],
	"cloth_white": ["cloth", {"wear_amount": 0.0}],
	"cloth_grey": ["cloth", {"tint": Color("5a5e63"), "wear_amount": 0.0}],
	"cloth_black": ["cloth", {"tint": Color("1a1b1e"), "wear_amount": 0.0}],
	"cloth_red": ["cloth", {"tint": Color("a01420"), "wear_amount": 0.0}],
	"rubber": ["rubber", {"wear_amount": 0.25}],
	"plastic": ["plastic", {"wear_metal": 0.0, "wear_color": Color("c9c2ae"), "wear_amount": 0.4}],
	"plastic_dark": ["plastic", {"tint": Color("2b2d31"), "wear_metal": 0.0, "wear_color": Color("6c6f74"), "wear_amount": 0.5}],
	"plastic_grey": ["plastic", {"tint": Color("8b8f92"), "wear_metal": 0.0, "wear_amount": 0.4}],
	"plastic_red": ["plastic", {"tint": Color("b3141f"), "wear_metal": 0.0, "wear_amount": 0.4}],
	"char": ["char", {"_shader": "ember", "emission_energy": 5.0, "wear_amount": 0.0, "ink_amount": 0.0}],
	"char_cold": ["char", {"wear_amount": 0.0}],
	"wax": ["wax", {"wear_amount": 0.0, "spec": 0.6, "ink_amount": 0.0}],
	"hazard": ["hazard", {}],
	"void": ["rubber", {"tint": Color(0.05, 0.05, 0.05), "wear_amount": 0.0, "ink_amount": 0.0, "macro": 0.0}],
	# Emitters. Vertex alpha scales them.
	"lamp_white": ["plastic", {"emission": Color("fff1dc"), "emission_energy": 9.0, "wear_amount": 0.0, "ink_amount": 0.0}],
	"lamp_cool": ["plastic", {"emission": Color("dcecff"), "emission_energy": 7.0, "wear_amount": 0.0, "ink_amount": 0.0}],
	"lamp_dead": ["plastic", {"tint": Color("b7bbb8"), "wear_amount": 0.0, "ink_amount": 0.0}],
	"glow_red": ["plastic", {"tint": Color("300406"), "emission": Color("ff1a24"), "emission_energy": 6.0, "wear_amount": 0.0, "ink_amount": 0.0}],
	"glow_amber": ["plastic", {"tint": Color("302004"), "emission": Color("ffab2e"), "emission_energy": 6.0, "wear_amount": 0.0, "ink_amount": 0.0}],
	"glow_cyan": ["plastic", {"tint": Color("042228"), "emission": Color("38d6f5"), "emission_energy": 5.0, "wear_amount": 0.0, "ink_amount": 0.0}],
	"glow_green": ["plastic", {"tint": Color("04280e"), "emission": Color("4dff83"), "emission_energy": 4.0, "wear_amount": 0.0, "ink_amount": 0.0}],
	"glow_white": ["plastic", {"emission": Color("ffffff"), "emission_energy": 7.0, "wear_amount": 0.0, "ink_amount": 0.0}],
}

## What a bullet hits, and what a foot lands on.
const KIND := {
	"carpet": "soft", "acoustic": "soft", "cloth": "soft", "leather": "soft", "paper": "paper", "cardboard": "paper",
	"steel": "metal", "gunmetal": "metal", "paint": "metal", "corrugated": "metal", "rust": "metal", "brass": "metal",
	"perforated": "metal", "grate": "metal", "hazard": "metal", "chrome": "metal", "car": "metal", "walnut": "wood",
	"bone": "paper", "envelope": "paper", "wax": "soft",
}

static var _cache := {}
static var _shaders := {}


static func kind(name: String) -> String:
	return KIND.get(name.get_slice("_", 0), "stone")


## variant: "" for things that stand still, "local" for things that move, "view" for what is in your hands.
static func get_mat(name: String, variant := "") -> Material:
	var key := name + ":" + variant
	if _cache.has(key):
		return _cache[key]
	if name.begins_with("glass"):
		_cache[key] = _glass(name, variant)
		return _cache[key]
	if not DEFS.has(name):
		print("No material called ", name)
		return get_mat("plastic_grey", variant)
	var tex: String = DEFS[name][0]
	var params: Dictionary = DEFS[name][1]
	var which: String = params.get("_shader", "")
	if which == "":
		which = variant
	# WebGL links a separate program for each lighting setup. Share the opaque
	# shader between scenery, actors and weapons, including the depth pass.
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	var compat_local := compat and which in ["local", "view"]
	var compat_ember := compat and which == "ember"
	if compat_local:
		which = ""
	elif compat_ember:
		# Keep burning surfaces opaque until an actor actually fades.
		which = "dissolve" if variant == "dissolve" else ""
	if variant == "skinned":
		# Keep pose fetches out of the ordinary world and weapon passes.
		which = "local"
	var path := "res://src/shaders/surface%s.gdshader" % ("" if which == "" else "_" + which)
	if not _shaders.has(path):
		_shaders[path] = load(path)
	var m := ShaderMaterial.new()
	m.resource_name = name
	m.shader = _shaders[path]
	if compat and variant in ["skinned", "dissolve"]:
		m.set_shader_parameter("rig_poses", Rig.WebPose.texture())
	if compat_local:
		m.set_shader_parameter("local_space", true)
		if variant == "view":
			m.set_shader_parameter("held", true)
	elif compat_ember:
		m.set_shader_parameter("local_space", true)
		m.set_shader_parameter("ember", true)
	m.set_shader_parameter("tex_a", load("res://assets/tex/%s_a.webp" % tex))
	m.set_shader_parameter("tex_n", load("res://assets/tex/%s_n.webp" % tex))
	m.set_shader_parameter("tile", TILE[tex])
	for k: String in params:
		if not k.begins_with("_"):
			m.set_shader_parameter(k, params[k])
	if variant == "view":
		m.set_shader_parameter("ink_amount", 0.0)
	_cache[key] = m
	return m


static func _glass(name: String, variant: String) -> Material:
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		var sp := "res://src/shaders/glass_web.gdshader"
		if not _shaders.has(sp):
			_shaders[sp] = load(sp)
		var sm := ShaderMaterial.new()
		sm.resource_name = name
		sm.shader = _shaders[sp]
		if variant == "skinned":
			sm.set_shader_parameter("rig_poses", Rig.WebPose.texture())
		var col := Color(0.55, 0.63, 0.62, 0.10)
		var r := 0.04
		var em := Color.BLACK
		var em_e := 0.0
		if name == "glass_dirty":
			col = Color(0.5, 0.52, 0.5, 0.55)
			r = 0.38
		elif name == "glass_broken":
			col = Color(0.74, 0.86, 0.84, 0.42)
			r = 0.2
			em = Color(0.55, 0.68, 0.68)
			em_e = 0.05
		elif name == "glass_red":
			col = Color(0.6, 0.02, 0.04, 0.45)
			em = Color(0.5, 0.01, 0.02)
			em_e = 1.0
		sm.set_shader_parameter("albedo_color", col)
		sm.set_shader_parameter("rough", r)
		sm.set_shader_parameter("spec", 0.9)
		sm.set_shader_parameter("emission_color", em)
		sm.set_shader_parameter("emission_energy", em_e)
		sm.set_shader_parameter("held", variant == "view")
		return sm
	var m := StandardMaterial3D.new()
	if variant == "view":
		m.use_z_clip_scale = true
		m.z_clip_scale = 0.25
		m.use_fov_override = true
		m.fov_override = 62.0
	m.resource_name = name
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_color = Color(0.55, 0.63, 0.62, 0.10)
	m.metallic = 0.0
	m.metallic_specular = 0.9
	m.roughness = 0.04
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.emission_enabled = true
	m.emission = Color.BLACK
	m.emission_energy_multiplier = 0.0
	if name == "glass_dirty":
		m.albedo_color = Color(0.5, 0.52, 0.5, 0.55)
		m.roughness = 0.38
	elif name == "glass_broken":
		# Cloudy, and caught by the light along its edges, or nobody would see it on the floor.
		m.albedo_color = Color(0.74, 0.86, 0.84, 0.42)
		m.roughness = 0.2
		m.emission_enabled = true
		m.emission = Color(0.55, 0.68, 0.68)
		m.emission_energy_multiplier = 0.05
	elif name == "glass_red":
		m.albedo_color = Color(0.6, 0.02, 0.04, 0.45)
		m.emission_enabled = true
		m.emission = Color(0.5, 0.01, 0.02)
		m.emission_energy_multiplier = 1.0
	return m


## Swaps the placeholder materials on an imported model for the real ones.
static func dress(root: Node, variant := "") -> void:
	var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
	var all: Array = root.find_children("*", "MeshInstance3D", true, false)
	if root is MeshInstance3D:
		all.append(root)
	for mi: MeshInstance3D in all:
		if mi.mesh == null:
			continue
		var glass_cnt := 0
		var non_glass := false
		for i in mi.mesh.get_surface_count():
			var src := mi.mesh.surface_get_material(i)
			if src and src.resource_name != "":
				var nm := src.resource_name.get_slice(".", 0)
				mi.set_surface_override_material(i, get_mat(nm, variant))
				if nm.begins_with("glass"):
					glass_cnt += 1
				else:
					non_glass = true
		if compat and glass_cnt > 0 and not non_glass:
			mi.layers = 1 << 19


static var _models := {}
static var _spares: Dictionary[String, Node3D] = {}

static func has(path: String) -> bool:
	return ResourceLoader.exists("res://assets/models/%s.glb" % path)


## Keep one unused instance per prepared model until its first use or level exit.
## This also saves the duplicates made to inspect the breakable meshes.
static func reserve(instance: Node3D) -> void:
	var key: String = instance.get_meta("_model_key")
	if _spares.has(key) or _spares.size() >= 64:
		instance.free()
	else:
		_spares[key] = instance


static func clear_spares() -> void:
	for instance: Node3D in _spares.values():
		instance.free()
	_spares.clear()


## A dressed copy of a model, or a plain box if it has not been made.
static func model(path: String, variant := "") -> Node3D:
	var key := path + ":" + variant
	if _spares.has(key):
		var ready := _spares[key]
		_spares.erase(key)
		return ready
	if not _models.has(key):
		var full := "res://assets/models/%s.glb" % path
		var n: Node3D
		if ResourceLoader.exists(full):
			n = (load(full) as PackedScene).instantiate()
			dress(n, variant)
		else:
			print("Missing model: ", path)
			n = Node3D.new()
			var mi := MeshInstance3D.new()
			var bm := BoxMesh.new()
			bm.size = Vector3(0.5, 0.5, 0.5)
			mi.mesh = bm
			mi.position.y = 0.25
			mi.material_override = get_mat("plastic_red", variant)
			n.add_child(mi)
		_models[key] = n
	var dup: Node3D = _models[key].duplicate()
	dup.set_meta("_model_key", key)
	return dup


static func forget() -> void:
	clear_spares()
	Rig.forget()
	for n: Node in _models.values():
		n.free()
	_models.clear()


## Swaps between the Early-Z-friendly opaque `local` shader and the discard-capable `dissolve` shader.
static func set_dissolve(mi: MeshInstance3D, active: bool) -> void:
	if not is_instance_valid(mi) or mi.mesh == null:
		return
	MeshMerge.WebShadow.set_dissolve(mi, active)
	var to_variant := "dissolve" if active else ("skinned" if mi.has_meta("web_pose") else "local")
	var matches := func(sh: Shader) -> bool:
		if sh == null:
			return false
		var p := sh.resource_path
		if active:
			return p.ends_with("surface_local.gdshader") or p.ends_with("surface.gdshader")
		return p.ends_with("surface_dissolve.gdshader")
	var ov := mi.material_override as ShaderMaterial
	if ov and ov.resource_name != "" and matches.call(ov.shader):
		mi.material_override = get_mat(ov.resource_name, to_variant)
	for i in mi.mesh.get_surface_count():
		var m := mi.get_active_material(i) as ShaderMaterial
		if m and m.resource_name != "" and matches.call(m.shader):
			mi.set_surface_override_material(i, get_mat(m.resource_name, to_variant))
