class_name Rig
extends Node3D
## A model made of rigid parts, posed from code. Parts ease towards where they are told to be.
## Merges non-special limb meshes onto a single posed ArrayMesh per enemy type
## (preserving authored attributes and exact scatter-on-death chunks) to cut draw calls 85-90%.

const WebPose = preload("res://src/enemies/web_pose.gd")
const WebShadow = MeshMerge.WebShadow
const KEEP_SEPARATE := {
	"eye": true, "visor": true, "lamp": true, "core": true,
	"cage": true, "gate_0": true, "gate_1": true, "gate_2": true, "page": true,
}

static var _skin_cache := {}  ## key -> {"mesh": ArrayMesh, "skin": Skin, "order": Array[String], "parents": Array[int], "rests": Array[Transform3D], "aabb": AABB}

var parts := {}
var rest := {}
var rate := 14.0
var meshes: Array[MeshInstance3D] = []
var _cur := {}
var _want := {}
var _off := {}
var _off_want := {}
var _size := {}
var _fresh := {}  ## parts that were put somewhere directly and have not been drawn there yet
var _skel: Skeleton3D
var _web_pose: WebPose
var _skin_mi: MeshInstance3D
var _dissolving := false
var _bone_of := {}  ## part name -> bone index
var _orig_parts := {}  ## part name -> [Mesh, Array[Material], int cast_shadow, optional shadow mesh]


static func forget() -> void:
	_skin_cache.clear()


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE and _web_pose:
		_web_pose.release()


func _init(model: Node3D, web_pose := Game.is_web() and Game.chapter == 2) -> void:
	add_child(model)
	_collect(model)
	var use_skin := not parts.has("gate_0") and model.has_meta("_model_key")
	if use_skin:
		_build_skinned(model, web_pose and parts.size() <= WebPose.JOINTS and WebPose.available())
	if _skin_mi == null:
		var compat := RenderingServer.get_current_rendering_method() == "gl_compatibility"
		for mi: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
			mi.layers = 1 << 16
			mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
			if compat and mi.mesh and mi.mesh.get_aabb().size.length() < 0.55:
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			meshes.append(mi)


func _collect(n: Node) -> void:
	for c in n.get_children():
		if c is Node3D:
			parts[String(c.name)] = c
			rest[String(c.name)] = c.transform
			_collect(c)


func _build_skinned(model: Node3D, web_pose: bool) -> void:
	var key := String(model.get_meta("_model_key", ""))
	if key == "":
		return
	if web_pose:
		key += ":web_pose"
	var data: Dictionary
	if _skin_cache.has(key):
		data = _skin_cache[key]
	else:
		data = _compile_skin_data(model, web_pose)
		if data.is_empty():
			return
		_skin_cache[key] = data

	var order: Array = data.order
	var parents: Array = data.parents
	var rests: Array = data.rests
	for bi in order.size():
		_bone_of[order[bi]] = bi

	var skin_mi := MeshInstance3D.new()
	skin_mi.name = "_rig_skinned"
	skin_mi.mesh = data.mesh
	if web_pose:
		_web_pose = WebPose.new(data)
		skin_mi.skeleton = NodePath("")
		skin_mi.set_meta("web_pose", true)
		# Zero is reserved for regular unskinned meshes in the dissolve shader.
		skin_mi.set_instance_shader_parameter("rig_row", _web_pose.row + 1)
	else:
		_skel = Skeleton3D.new()
		_skel.name = "_rig_skel"
		for bi in order.size():
			_skel.add_bone(order[bi])
			_skel.set_bone_parent(bi, parents[bi])
			_skel.set_bone_rest(bi, rests[bi])
			_skel.set_bone_pose(bi, rests[bi])
		model.add_child(_skel)
		skin_mi.skin = data.skin
		skin_mi.skeleton = NodePath("..")
	skin_mi.layers = 1 << 16
	skin_mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
	skin_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	skin_mi.custom_aabb = (data.aabb as AABB).grow(0.6)
	(model if web_pose else _skel).add_child(skin_mi)

	_skin_mi = skin_mi
	meshes.append(skin_mi)

	var merged_set: Dictionary = data.merged_names
	# Prepare the detached parts now too. A death must not read or repack
	# mesh buffers, and repeated enemies share the same shadow meshes.
	var batch_shadows := web_pose and int(Game.settings.quality) > 0
	if batch_shadows:
		if not data.has("shadows"):
			data.shadows = {"_rig": WebShadow.pack(skin_mi, true)}
			for part: String in merged_set:
				data.shadows[part] = WebShadow.pack(parts[part])
		WebShadow.attach(skin_mi, data.shadows._rig, _web_pose.row + 1)
	for nm: String in parts:
		var node: Node3D = parts[nm]
		if not (node is MeshInstance3D):
			continue
		var mi := node as MeshInstance3D
		if merged_set.has(nm):
			var sc := mi.mesh.get_surface_count() if mi.mesh else 0
			var ovs: Array = []
			for si in sc:
				ovs.append(mi.get_surface_override_material(si))
			_orig_parts[nm] = [mi.mesh, ovs, mi.cast_shadow, data.shadows[nm] if batch_shadows else null]
			mi.mesh = null
		else:
			mi.layers = 1 << 16
			mi.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
			meshes.append(mi)


func _compile_skin_data(model: Node3D, web_pose: bool) -> Dictionary:
	var order: Array[String] = []
	var parents: Array[int] = []
	var rests: Array[Transform3D] = []
	var global_rests: Array[Transform3D] = []
	var idx_of := {}

	var walk := func(n: Node, parent_bi: int, self_fn: Callable) -> void:
		for c in n.get_children():
			if c is Node3D:
				var nm := String(c.name)
				if idx_of.has(nm):
					self_fn.call(c, parent_bi, self_fn)
					continue
				var bi := order.size()
				var lt := (c as Node3D).transform
				var gt: Transform3D = (global_rests[parent_bi] * lt) if parent_bi >= 0 else lt
				idx_of[nm] = bi
				order.append(nm)
				parents.append(parent_bi)
				rests.append(lt)
				global_rests.append(gt)
				self_fn.call(c, bi, self_fn)
	walk.call(model, -1, walk)

	var merged_names := {}
	var buckets := {}
	var total_aabb := AABB()
	var first_aabb := true
	var src_surf := 0

	for bi in order.size():
		var nm: String = order[bi]
		if KEEP_SEPARATE.has(nm):
			continue
		var node: Node3D = parts.get(nm)
		if not (node is MeshInstance3D):
			continue
		var mi := node as MeshInstance3D
		if mi.mesh == null or mi.skin != null or not mi.visible:
			continue
		var sc := mi.mesh.get_surface_count()
		if sc == 0:
			continue
		var skip := false
		for si in sc:
			if mi.mesh is ArrayMesh and (mi.mesh as ArrayMesh).surface_get_primitive_type(si) != Mesh.PRIMITIVE_TRIANGLES:
				skip = true
				break
			if mi.get_active_material(si) == null:
				skip = true
				break
		if skip:
			continue

		merged_names[nm] = true
		var xf: Transform3D = global_rests[bi]
		var normal_basis := xf.basis.inverse().transposed()
		var tan_basis := xf.basis
		var det_sign := 1.0 if xf.basis.determinant() >= 0.0 else -1.0
		var ma := xf * mi.mesh.get_aabb()
		total_aabb = ma if first_aabb else total_aabb.merge(ma)
		first_aabb = false

		for si in sc:
			src_surf += 1
			var mat := mi.get_active_material(si)
			var arr := mi.mesh.surface_get_arrays(si)
			var src_v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
			if src_v.is_empty():
				continue
			var mkey := mat.get_instance_id()
			if not buckets.has(mkey):
				buckets[mkey] = {
					"mat": mat,
					"v": PackedVector3Array(),
					"n": PackedVector3Array(),
					"t": PackedFloat32Array(),
					"uv": PackedVector2Array(),
					"joint": PackedVector2Array(),
					"c": PackedColorArray(),
					"b": PackedInt32Array(),
					"w": PackedFloat32Array(),
					"i": PackedInt32Array(),
					"has_n": true,
					"has_t": true,
					"has_uv": true,
				}
			var bk: Dictionary = buckets[mkey]
			var base_v: int = (bk.v as PackedVector3Array).size()
			var src_n = arr[Mesh.ARRAY_NORMAL]
			var src_t = arr[Mesh.ARRAY_TANGENT]
			var src_uv = arr[Mesh.ARRAY_TEX_UV]
			var src_c = arr[Mesh.ARRAY_COLOR]
			var src_i = arr[Mesh.ARRAY_INDEX]

			var v_out := bk.v as PackedVector3Array
			v_out.resize(base_v + src_v.size())
			for k in src_v.size():
				v_out[base_v + k] = xf * src_v[k]
			bk.v = v_out

			if src_n is PackedVector3Array and src_n.size() == src_v.size() and bk.has_n:
				var n_out := bk.n as PackedVector3Array
				n_out.resize(base_v + src_v.size())
				for k in src_v.size():
					n_out[base_v + k] = (normal_basis * src_n[k]).normalized()
				bk.n = n_out
			else:
				bk.has_n = false

			if src_t is PackedFloat32Array and src_t.size() == src_v.size() * 4 and bk.has_t:
				var t_out := bk.t as PackedFloat32Array
				t_out.resize((base_v + src_v.size()) * 4)
				for k in src_v.size():
					var o := k * 4
					var tv := (tan_basis * Vector3(src_t[o], src_t[o + 1], src_t[o + 2])).normalized()
					var dst_o := (base_v + k) * 4
					t_out[dst_o] = tv.x
					t_out[dst_o + 1] = tv.y
					t_out[dst_o + 2] = tv.z
					t_out[dst_o + 3] = src_t[o + 3] * det_sign
				bk.t = t_out
			else:
				bk.has_t = false

			if src_uv is PackedVector2Array and src_uv.size() == src_v.size() and bk.has_uv:
				(bk.uv as PackedVector2Array).append_array(src_uv)
			else:
				bk.has_uv = false

			if src_c is PackedColorArray and src_c.size() == src_v.size():
				(bk.c as PackedColorArray).append_array(src_c)
			else:
				var fill := PackedColorArray()
				fill.resize(src_v.size())
				fill.fill(Color(1, 1, 1, 1))
				(bk.c as PackedColorArray).append_array(fill)

			if web_pose:
				var joints := PackedVector2Array()
				joints.resize(src_v.size())
				joints.fill(Vector2(bi, 0))
				var ids: PackedVector2Array = bk.joint
				ids.append_array(joints)
				bk.joint = ids
			else:
				var b_out := bk.b as PackedInt32Array
				var w_out := bk.w as PackedFloat32Array
				b_out.resize((base_v + src_v.size()) * 4)
				w_out.resize((base_v + src_v.size()) * 4)
				for k in src_v.size():
					var o := (base_v + k) * 4
					b_out[o] = bi
					b_out[o + 1] = 0
					b_out[o + 2] = 0
					b_out[o + 3] = 0
					w_out[o] = 1.0
					w_out[o + 1] = 0.0
					w_out[o + 2] = 0.0
					w_out[o + 3] = 0.0
				bk.b = b_out
				bk.w = w_out

			var i_out := bk.i as PackedInt32Array
			if src_i is PackedInt32Array and src_i.size() > 0:
				var old_i := i_out.size()
				i_out.resize(old_i + src_i.size())
				if det_sign >= 0.0:
					for k in src_i.size():
						i_out[old_i + k] = base_v + src_i[k]
				else:
					for k in range(0, src_i.size(), 3):
						i_out[old_i + k] = base_v + src_i[k]
						i_out[old_i + k + 1] = base_v + src_i[k + 2]
						i_out[old_i + k + 2] = base_v + src_i[k + 1]
			else:
				var old_i := i_out.size()
				i_out.resize(old_i + src_v.size())
				if det_sign >= 0.0:
					for k in src_v.size():
						i_out[old_i + k] = base_v + k
				else:
					for k in range(0, src_v.size(), 3):
						i_out[old_i + k] = base_v + k
						i_out[old_i + k + 1] = base_v + k + 2
						i_out[old_i + k + 2] = base_v + k + 1
			bk.i = i_out

	if buckets.is_empty() or buckets.size() >= src_surf:
		return {}

	var am := ArrayMesh.new()
	var si := 0
	for bk: Dictionary in buckets.values():
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = bk.v
		if bk.has_n and (bk.n as PackedVector3Array).size() == (bk.v as PackedVector3Array).size():
			arr[Mesh.ARRAY_NORMAL] = bk.n
		if bk.has_t and (bk.t as PackedFloat32Array).size() == (bk.v as PackedVector3Array).size() * 4:
			arr[Mesh.ARRAY_TANGENT] = bk.t
		if bk.has_uv and (bk.uv as PackedVector2Array).size() == (bk.v as PackedVector3Array).size():
			arr[Mesh.ARRAY_TEX_UV] = bk.uv
		if (bk.c as PackedColorArray).size() == (bk.v as PackedVector3Array).size():
			arr[Mesh.ARRAY_COLOR] = bk.c
		if web_pose:
			arr[Mesh.ARRAY_TEX_UV2] = bk.joint
		else:
			arr[Mesh.ARRAY_BONES] = bk.b
			arr[Mesh.ARRAY_WEIGHTS] = bk.w
		arr[Mesh.ARRAY_INDEX] = bk.i
		am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		am.surface_set_material(si, Mats.get_mat(bk.mat.resource_name, "skinned") if web_pose else bk.mat)
		si += 1

	var skin := Skin.new()
	for bi in order.size():
		skin.add_bind(bi, (global_rests[bi] as Transform3D).affine_inverse())

	return {
		"mesh": am,
		"skin": skin,
		"order": order,
		"parents": parents,
		"rests": rests,
		"aabb": total_aabb,
		"merged_names": merged_names,
	}


func has(n: String) -> bool:
	return parts.has(n)


func turn(n: String, x := 0.0, y := 0.0, z := 0.0) -> void:
	_want[n] = Vector3(x, y, z)


func shift(n: String, v: Vector3) -> void:
	_off_want[n] = v


func size(n: String, k: float) -> void:
	if _size.get(n) != k:
		_size[n] = k
		_fresh[n] = true


## Straight there, no easing.
func set_now(n: String, x := 0.0, y := 0.0, z := 0.0) -> void:
	_want[n] = Vector3(x, y, z)
	_cur[n] = Vector3(x, y, z)
	_fresh[n] = true


func spot(n: String) -> Vector3:
	return parts[n].global_position if parts.has(n) and is_instance_valid(parts[n]) else global_position + Vector3.UP


func apply(dt: float) -> void:
	var k := 1.0 - exp(-rate * dt)
	for n: String in _want:
		if not parts.has(n):
			continue
		var c0: Vector3 = _cur.get(n, Vector3.ZERO)
		var o0: Vector3 = _off.get(n, Vector3.ZERO)
		var c := c0.lerp(_want[n], k)
		var o := o0.lerp(_off_want.get(n, Vector3.ZERO), k)
		if c == c0 and o == o0 and not _fresh.has(n):
			continue  # it has settled. Most of somebody standing still has
		_cur[n] = c
		_off[n] = o
		var r: Transform3D = rest[n]
		var b := Basis.from_euler(c)
		if _size.has(n):
			b = b.scaled(Vector3.ONE * _size[n])
		var t := Transform3D(r.basis * b, r.origin + o)
		parts[n].transform = t
		if _web_pose:
			_web_pose.set_bone_pose(_bone_of[n], t)
		elif _skel != null and _bone_of.has(n):
			_skel.set_bone_pose(_bone_of[n], t)
		_fresh.erase(n)


func param(name: String, v: Variant) -> void:
	var is_dissolve := name == "dissolve"
	var active := float(v) > 0.0 if is_dissolve else false
	var swap := is_dissolve and active != _dissolving
	if swap:
		_dissolving = active
	for m in meshes:
		if is_instance_valid(m):
			if swap:
				Mats.set_dissolve(m, active)
			m.set_instance_shader_parameter(name, v)


func part_param(n: String, name: String, v: Variant) -> void:
	if parts.has(n) and parts[n] is MeshInstance3D:
		if name == "dissolve":
			Mats.set_dissolve(parts[n], float(v) > 0.0)
		parts[n].set_instance_shader_parameter(name, v)


## Everything comes apart.
func scatter(vel: Vector3, out: float, up: float, mid: Vector3, keep := 8.0, only: Array = []) -> void:
	if only.is_empty():
		if _skin_mi != null and is_instance_valid(_skin_mi):
			_skin_mi.visible = false
		for nm: String in _orig_parts:
			if parts.has(nm) and is_instance_valid(parts[nm]) and parts[nm] is MeshInstance3D:
				var mi := parts[nm] as MeshInstance3D
				var orig: Array = _orig_parts[nm]
				mi.mesh = orig[0]
				var ovs: Array = orig[1]
				for si in ovs.size():
					if ovs[si] != null:
						mi.set_surface_override_material(si, ovs[si])
				mi.cast_shadow = orig[2]
	var list := []
	for n: String in parts:
		var p: Node3D = parts[n]
		if is_instance_valid(p) and p is MeshInstance3D and p.mesh != null and (only.is_empty() or n in only):
			list.append(p)
	# Take the leaves first, so nobody carries their children along.
	list.reverse()
	for p: Node3D in list:
		var dir: Vector3 = (p.global_position - mid).normalized() if p.global_position.distance_to(mid) > 0.05 else Vector3.UP
		p.set_instance_shader_parameter("glow", Vector4.ZERO)
		p.set_instance_shader_parameter("hit_flash", 0.0)
		var original: Array = _orig_parts.get(String(p.name), [])
		Fx.chunk(p, vel + dir * out * randf_range(0.5, 1.2) + Vector3.UP * up * randf_range(0.4, 1.2), 9.0, keep)
		if not original.is_empty() and original[3]:
			# Attach after Fx.chunk collects the actual collision and fade meshes.
			WebShadow.attach(p, original[3])
	if only.is_empty():
		_orig_parts.clear()
		parts.clear()
		meshes.clear()
