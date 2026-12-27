class_name Geo
extends RefCounted
## Collects geometry by material, then turns it into one mesh per material.
## UVs are in metres. Vertex colour: r edge wear, g occlusion, b grime, a emission.

class Bin:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var t := PackedFloat32Array()
	var uv := PackedVector2Array()
	var c := PackedColorArray()
	var i := PackedInt32Array()

const CLEAN := Color(0, 1, 0, 1)
const EDGE := Color(1, 1, 0, 1)

var bins := {}
var faces := {}  ## collision triangles by surface kind


func bin(mat: String) -> Bin:
	if not bins.has(mat):
		bins[mat] = Bin.new()
	return bins[mat]


func _vert(b: Bin, p: Vector3, nrm: Vector3, tan: Vector3, uv: Vector2, col: Color) -> void:
	b.v.append(p)
	b.n.append(nrm)
	b.t.append(tan.x)
	b.t.append(tan.y)
	b.t.append(tan.z)
	b.t.append(1.0)
	b.uv.append(uv)
	b.c.append(col)


## A rectangle seen from its front: o is the bottom left corner, u goes right, v goes up.
## cols are for bottom left, bottom right, top right, top left.
func rect(mat: String, o: Vector3, u: Vector3, v: Vector3, uv0 := Vector2.ZERO, cols: Array = []) -> void:
	var b := bin(mat)
	var k := b.v.size()
	var tan := u.normalized()
	var nrm := u.cross(v).normalized()
	var ul := u.length()
	var vl := v.length()
	var c0: Color = cols[0] if cols.size() else CLEAN
	var c1: Color = cols[1] if cols.size() else CLEAN
	var c2: Color = cols[2] if cols.size() else CLEAN
	var c3: Color = cols[3] if cols.size() else CLEAN
	_vert(b, o, nrm, tan, uv0, c0)
	_vert(b, o + u, nrm, tan, uv0 + Vector2(ul, 0), c1)
	_vert(b, o + u + v, nrm, tan, uv0 + Vector2(ul, -vl), c2)
	_vert(b, o + v, nrm, tan, uv0 + Vector2(0, -vl), c3)
	b.i.append_array([k, k + 3, k + 2, k, k + 2, k + 1])


## A quad with its own normals, for bevels and curves. a, b, c, d run anticlockwise from the front.
func quad_n(mat: String, a: Vector3, b2: Vector3, c: Vector3, d: Vector3, na: Vector3, nb: Vector3, nc: Vector3, nd: Vector3, tan: Vector3, uvs: Array, col: Color) -> void:
	var b := bin(mat)
	var k := b.v.size()
	_vert(b, a, na, tan, uvs[0], col)
	_vert(b, b2, nb, tan, uvs[1], col)
	_vert(b, c, nc, tan, uvs[2], col)
	_vert(b, d, nd, tan, uvs[3], col)
	b.i.append_array([k, k + 3, k + 2, k, k + 2, k + 1])


## Flat polygon in the xz plane.
func poly(mat: String, pts: PackedVector2Array, y: float, up: bool, col := CLEAN) -> void:
	var tri := Geometry2D.triangulate_polygon(pts)
	if tri.is_empty():
		push_error("Could not triangulate a floor at y=%s: %s" % [y, pts])
		return
	var b := bin(mat)
	var k := b.v.size()
	var nrm := Vector3.UP if up else Vector3.DOWN
	for p in pts:
		_vert(b, Vector3(p.x, y, p.y), nrm, Vector3.RIGHT, p if up else Vector2(p.x, -p.y), col)
	for j in range(0, tri.size(), 3):
		var i0 := tri[j]
		var i1 := tri[j + 1]
		var i2 := tri[j + 2]
		var cw := (pts[i1] - pts[i0]).cross(pts[i2] - pts[i0]) > 0.0
		if cw == up:
			b.i.append_array([k + i0, k + i1, k + i2])
		else:
			b.i.append_array([k + i0, k + i2, k + i1])


func col_tri(kind: String, a: Vector3, b: Vector3, c: Vector3) -> void:
	if not faces.has(kind):
		faces[kind] = PackedVector3Array()
	faces[kind].append_array([a, b, c])


func col_rect(kind: String, o: Vector3, u: Vector3, v: Vector3) -> void:
	col_tri(kind, o, o + v, o + u + v)
	col_tri(kind, o, o + u + v, o + u)


func col_poly(kind: String, pts: PackedVector2Array, y: float, up := true) -> void:
	var tri := Geometry2D.triangulate_polygon(pts)
	for j in range(0, tri.size(), 3):
		var a := pts[tri[j]]
		var b := pts[tri[j + 1]]
		var c := pts[tri[j + 2]]
		if ((b - a).cross(c - a) > 0.0) != up:
			var t := b
			b = c
			c = t
		col_tri(kind, Vector3(a.x, y, a.y), Vector3(b.x, y, b.y), Vector3(c.x, y, c.y))


## A box with softened, worn edges. size is full size; xf places its centre.
func box(mat: String, xf: Transform3D, size: Vector3, bevel := 0.008, solid := "", skip := "") -> void:
	var h := size * 0.5
	var bv: float = minf(bevel, minf(h.x, minf(h.y, h.z)) * 0.5)
	var bs := xf.basis
	var ax: Array[Vector3] = [bs.x.normalized(), bs.y.normalized(), bs.z.normalized()]
	var c := xf.origin
	# u, v, n axes for each face, right handed.
	var defs := [["+x", 2, -1, 1, 1, 0, 1], ["-x", 2, 1, 1, 1, 0, -1], ["+y", 0, 1, 2, -1, 1, 1], ["-y", 0, 1, 2, 1, 1, -1], ["+z", 0, 1, 1, 1, 2, 1], ["-z", 0, -1, 1, 1, 2, -1]]
	var hv: Array[float] = [h.x, h.y, h.z]
	for d: Array in defs:
		if skip.contains(d[0]):
			continue
		var u: Vector3 = ax[d[1]] * d[2]
		var v: Vector3 = ax[d[3]] * d[4]
		var n: Vector3 = ax[d[5]] * d[6]
		var hu := hv[d[1]] - bv
		var hw := hv[d[3]] - bv
		var o := c + n * hv[d[5]] - u * hu - v * hw
		rect(mat, o, u * hu * 2.0, v * hw * 2.0, Vector2(o.dot(u), -o.dot(v)))
	if bv > 0.0005:
		for e: Array in [[0, 1, 2], [1, 2, 0], [2, 0, 1]]:
			var l: Vector3 = ax[e[0]]
			var p: Vector3 = ax[e[1]]
			var q: Vector3 = ax[e[2]]
			var hl: float = hv[e[0]] - bv
			for sp: float in [-1.0, 1.0]:
				for sq: float in [-1.0, 1.0]:
					var np := p * sp
					var nq := q * sq
					var base := c + np * hv[e[1]] + nq * hv[e[2]]
					var a := base - nq * bv
					var b := base - np * bv
					# Wind so the normal points outwards.
					var along := l * (1.0 if sp * sq > 0.0 else -1.0)
					var a0 := a - along * hl
					var a1 := a + along * hl
					var b0 := b - along * hl
					var b1 := b + along * hl
					var uu := a0.dot(along)
					quad_n(mat, a0, b0, b1, a1, np, nq, nq, np, along,
						[Vector2(uu, 0), Vector2(uu, bv), Vector2(uu + hl * 2.0, bv), Vector2(uu + hl * 2.0, 0)], EDGE)
	if solid != "":
		col_box(solid, xf, size)


func col_box(kind: String, xf: Transform3D, size: Vector3) -> void:
	var x := xf.basis.x.normalized() * size.x
	var y := xf.basis.y.normalized() * size.y
	var z := xf.basis.z.normalized() * size.z
	var o := xf.origin - (x + y + z) * 0.5
	col_rect(kind, o + z, x, y)
	col_rect(kind, o + x, -x, y)
	col_rect(kind, o + x + z, -z, y)
	col_rect(kind, o, z, y)
	col_rect(kind, o + y + z, x, -z)
	col_rect(kind, o, x, z)


## Upright or lying cylinder. axis is its full length.
func tube(mat: String, from: Vector3, axis: Vector3, r: float, sides := 12, caps := true, r2 := -1.0) -> void:
	if r2 < 0.0:
		r2 = r
	var b := bin(mat)
	var l := axis.length()
	var w := axis / l
	var u := w.cross(Vector3.UP if absf(w.y) < 0.9 else Vector3.RIGHT).normalized()
	var v := w.cross(u)
	var k := b.v.size()
	for j in sides + 1:
		var a := TAU * j / sides
		var n := u * cos(a) + v * sin(a)
		var tan := v * cos(a) - u * sin(a)
		_vert(b, from + n * r, n, tan, Vector2(a * r, 0), CLEAN)
		_vert(b, from + axis + n * r2, n, tan, Vector2(a * r, -l), CLEAN)
	for j in sides:
		var q := k + j * 2
		b.i.append_array([q, q + 1, q + 3, q, q + 3, q + 2])
	if caps:
		for end: Array in [[from, r, -w], [from + axis, r2, w]]:
			var m := b.v.size()
			var nn: Vector3 = end[2]
			for j in sides:
				var a := TAU * j / sides
				var d := u * cos(a) + v * sin(a)
				_vert(b, end[0] + d * end[1], nn, u, Vector2(cos(a), sin(a)) * end[1], CLEAN)
			for j in range(1, sides - 1):
				if nn == w:
					b.i.append_array([m, m + j + 1, m + j])
				else:
					b.i.append_array([m, m + j, m + j + 1])


## Sweeps a profile of (out from wall, height) points along a wall from a to b.
func sweep(mat: String, a: Vector3, b: Vector3, inward: Vector3, profile: PackedVector2Array) -> void:
	var u := (b - a)
	var ul := u.length()
	if ul < 0.01:
		return
	var run := 0.0
	for j in profile.size() - 1:
		var p := profile[j]
		var q := profile[j + 1]
		var o := a + inward * p.x + Vector3.UP * p.y
		var v := inward * (q.x - p.x) + Vector3.UP * (q.y - p.y)
		if v.length() < 0.0005:
			continue
		var wear := EDGE if v.length() < 0.014 else CLEAN
		rect(mat, o, u, v, Vector2(a.dot(u / ul), -run), [wear, wear, wear, wear])
		run += v.length()


func build(parent: Node3D, layer := 1, cast := true) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	for name: String in bins:
		var b: Bin = bins[name]
		if b.v.is_empty():
			continue
		var arr := []
		arr.resize(Mesh.ARRAY_MAX)
		arr[Mesh.ARRAY_VERTEX] = b.v
		arr[Mesh.ARRAY_NORMAL] = b.n
		arr[Mesh.ARRAY_TANGENT] = b.t
		arr[Mesh.ARRAY_TEX_UV] = b.uv
		arr[Mesh.ARRAY_COLOR] = b.c
		arr[Mesh.ARRAY_INDEX] = b.i
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
		m.surface_set_material(0, Mats.get_mat(name))
		var mi := MeshInstance3D.new()
		mi.name = name
		mi.mesh = m
		mi.layers = (1 << 19) if (RenderingServer.get_current_rendering_method() == "gl_compatibility" and name.begins_with("glass")) else layer
		mi.gi_mode = GeometryInstance3D.GI_MODE_STATIC
		if not cast or name.begins_with("glass") or name.begins_with("lamp"):
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parent.add_child(mi)
		out.append(mi)
	return out


func build_body(parent: Node3D) -> void:
	for kind: String in faces:
		var body := StaticBody3D.new()
		body.name = "solid_" + kind
		body.collision_layer = 1
		body.collision_mask = 0
		body.set_meta("kind", kind)
		var shape := ConcavePolygonShape3D.new()
		shape.set_faces(faces[kind])
		shape.backface_collision = false
		var cs := CollisionShape3D.new()
		cs.shape = shape
		body.add_child(cs)
		body.add_to_group("navmesh")
		parent.add_child(body)
