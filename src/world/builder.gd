class_name Builder
extends RefCounted
## Turns a plan of rooms into architecture.
##
## Rooms are polygons on a grid, in metres, seen from above: x runs right, z runs down the page.
## Rooms that share an edge get a wall between them. link() removes it, door() cuts a doorway in it.

const WALL := 0.15  ## half the thickness of a wall between two rooms

class Room:
	var id: String
	var poly: PackedVector2Array  ## corners on the grid, clockwise on the page
	var y: float
	var h: float
	var style: String
	var floor_mat: String
	var wall_mat: String
	var ceil_mat: String
	var opt: Dictionary
	var node: Node3D
	var geo := Geo.new()
	var props := Geo.new()
	var layer := 1
	var edges: Array = []  ## {a, b, other, open, holes}
	var aabb: Rect2
	func centre() -> Vector3:
		var c := aabb.get_center()
		return Vector3(c.x, y, c.y)

const STYLES := {
	"office": {"floor": "carpet", "wall": "drywall", "ceil": "acoustic"},
	"lobby": {"floor": "terrazzo", "wall": "drywall", "ceil": "acoustic"},
	"wash": {"floor": "tile_white", "wall": "tile_white", "ceil": "acoustic"},
	"service": {"floor": "concrete_floor", "wall": "concrete", "ceil": "concrete_dark"},
	"plant": {"floor": "concrete_floor", "wall": "concrete", "ceil": "corrugated"},
	"archive": {"floor": "concrete_floor", "wall": "paper_stack", "ceil": "concrete_dark"},
	"exec": {"floor": "marble_black", "wall": "walnut", "ceil": "drywall_grey"},
	"machine": {"floor": "bone_paper", "wall": "paper_stone", "ceil": "paper_stone"},
	"yard": {"floor": "asphalt", "wall": "concrete", "ceil": ""},
}

var root: Node3D
var rooms := {}
var order: Array[Room] = []
var links: Array = []
var doors: Array = []
var pillars: Array = []
var _stumps := {}  ## made once for each size of pillar, while the chapter loads
var occ_v := PackedVector3Array()
var occ_i := PackedInt32Array()


func _init(parent: Node3D) -> void:
	root = parent


## Rooms point at their neighbours, and those point back, so nobody would ever let go of them.
func forget() -> void:
	for r in order:
		r.edges.clear()
		r.geo.bins.clear()
		r.props.bins.clear()
	order.clear()
	rooms.clear()
	links.clear()
	doors.clear()
	pillars.clear()
	for n: Node3D in _stumps.values():
		n.free()
	_stumps.clear()


## box: [x0, z0, x1, z1], or a list of points for anything else.
func room(id: String, shape: Array, y: float, h: float, style: String, opt := {}) -> Room:
	var r := Room.new()
	r.id = id
	var pts := PackedVector2Array()
	if shape.size() == 4 and not (shape[0] is Array or shape[0] is Vector2):
		pts = PackedVector2Array([Vector2(shape[0], shape[1]), Vector2(shape[2], shape[1]), Vector2(shape[2], shape[3]), Vector2(shape[0], shape[3])])
	else:
		for p: Variant in shape:
			pts.append(p if p is Vector2 else Vector2(p[0], p[1]))
	var area := 0.0
	for i in pts.size():
		area += pts[i].cross(pts[(i + 1) % pts.size()])
	if area < 0.0:
		pts.reverse()
	r.poly = pts
	r.y = y
	r.h = h
	r.style = style
	r.opt = opt
	r.floor_mat = opt.get("floor", STYLES[style].floor)
	r.wall_mat = opt.get("wall", STYLES[style].wall)
	r.ceil_mat = opt.get("ceil", STYLES[style].ceil)
	r.aabb = Rect2(pts[0], Vector2.ZERO)
	for p in pts:
		r.aabb = r.aabb.expand(p)
	r.node = Node3D.new()
	r.node.name = id
	root.add_child(r.node)
	rooms[id] = r
	order.append(r)
	r.layer = 1 << ((order.size() - 1) % 16)
	return r


## Two rooms become one space along their shared edge.
func link(a: String, b: String) -> void:
	links.append([a, b])


## A doorway between two rooms. at: a point near the middle of it.
func door(a: String, b: String, at: Vector2, w := 1.6, h := 2.4, opt := {}) -> Dictionary:
	var d := {"a": a, "b": b, "at": at, "w": w, "h": h, "opt": opt, "sill": opt.get("sill", 0.0)}
	doors.append(d)
	return d


## An opening with glass in it. The glass breaks; nobody can climb through, and rails show it where the hole is tall enough to try.
## opt.opens: a flag. Until then the glass holds, and after it the way through is clear.
func window(a: String, b: String, at: Vector2, w: float, h: float, sill: float, opt := {}) -> Dictionary:
	opt["window"] = true
	opt["sill"] = sill
	return door(a, b, at, w, h, opt)


func build() -> void:
	_split_edges()
	_match_edges()
	for r in order:
		_inset(r)
	for r in order:
		_cut_holes(r)
	for r in order:
		_shell(r)
		Dressing.walls(self, r)
		Dressing.ceiling(self, r)
	for d: Dictionary in doors:
		_tunnel(d)
	for q: Dictionary in pillars:
		_pillar(q)
	for r in order:
		var shell := r.geo.build(r.node, r.layer)
		MeshMerge.batch_archive_shadows(shell)
		r.props.build(r.node, r.layer, false)
		_merge_faces(r)
		r.geo.build_body(r.node)
	_occluders()


func _merge_faces(r: Room) -> void:
	for k: String in r.props.faces:
		if r.geo.faces.has(k):
			r.geo.faces[k].append_array(r.props.faces[k])
		else:
			r.geo.faces[k] = r.props.faces[k]


## Corners of one room that touch the side of another become corners of both.
func _split_edges() -> void:
	for r in order:
		var out := PackedVector2Array()
		for i in r.poly.size():
			var a := r.poly[i]
			var b := r.poly[(i + 1) % r.poly.size()]
			var hits := []
			for o in order:
				if o == r:
					continue
				for p in o.poly:
					if p.distance_to(a) < 0.01 or p.distance_to(b) < 0.01:
						continue
					var q := Geometry2D.get_closest_point_to_segment(p, a, b)
					if q.distance_to(p) < 0.01:
						var t := (p - a).length()
						if not hits.any(func(x: Array) -> bool: return absf(x[0] - t) < 0.01):
							hits.append([t, p])
			hits.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0])
			out.append(a)
			for x: Array in hits:
				out.append(x[1])
		r.poly = out


func _match_edges() -> void:
	for r in order:
		for i in r.poly.size():
			r.edges.append({"a": r.poly[i], "b": r.poly[(i + 1) % r.poly.size()], "other": null, "open": false, "holes": []})
	for r in order:
		for e: Dictionary in r.edges:
			for o in order:
				if o == r:
					continue
				for f: Dictionary in o.edges:
					if f.a.distance_to(e.b) < 0.02 and f.b.distance_to(e.a) < 0.02:
						# Rooms can be stacked: only the ones that overlap in height are neighbours.
						if o.y < r.y + r.h - 0.1 and o.y + o.h > r.y + 0.1:
							e.other = o
	for l: Array in links:
		var hit := false
		for pair: Array in [[l[0], l[1]], [l[1], l[0]]]:
			for e: Dictionary in rooms[pair[0]].edges:
				if e.other and e.other.id == pair[1]:
					e.open = true
					hit = true
		if not hit:
			push_error("link(%s, %s): these rooms do not touch" % l)


## Pulls walls in by half their thickness. Open edges stay on the line.
func _inset(r: Room) -> void:
	var n := r.edges.size()
	var path := PackedVector2Array()
	for i in n:
		var e: Dictionary = r.edges[i]
		var p: Dictionary = r.edges[(i - 1 + n) % n]
		var de: Vector2 = (e.b - e.a).normalized()
		var dp: Vector2 = (p.b - p.a).normalized()
		var ne := Vector2(-de.y, de.x)
		var np := Vector2(-dp.y, dp.x)
		var oe := 0.0 if e.open else WALL
		var op := 0.0 if p.open else WALL
		if absf(de.cross(dp)) < 0.01:
			e["ia"] = e.a + ne * oe
			p["ib"] = e.a + np * op
		else:
			var a1: Vector2 = p.a + np * op
			var a2: Vector2 = e.a + ne * oe
			var hit: Variant = Geometry2D.line_intersects_line(a1, dp, a2, de)
			e["ia"] = hit
			p["ib"] = hit
	for i in n:
		var e: Dictionary = r.edges[i]
		if path.is_empty() or path[path.size() - 1].distance_to(e.ia) > 0.001:
			path.append(e.ia)
		if path[path.size() - 1].distance_to(e.ib) > 0.001:
			path.append(e.ib)
	if path[0].distance_to(path[path.size() - 1]) < 0.001:
		path.remove_at(path.size() - 1)
	r.opt["_floor"] = path


func _cut_holes(r: Room) -> void:
	for d: Dictionary in doors:
		if d.a != r.id and d.b != r.id:
			continue
		var want: String = d.b if d.a == r.id else d.a
		var best: Dictionary = {}
		var bd := 99.0
		for e: Dictionary in r.edges:
			if e.other == null or e.other.id != want:
				continue
			var q := Geometry2D.get_closest_point_to_segment(d.at, e.a, e.b)
			if q.distance_to(d.at) < bd:
				bd = q.distance_to(d.at)
				best = e
		if best.is_empty() or bd > 1.0:
			push_error("door(%s, %s) at %s: no shared wall there" % [d.a, d.b, d.at])
			continue
		var dir: Vector2 = (best.ib - best.ia).normalized()
		var t: float = (d.at - best.ia).dot(dir)
		var len: float = best.ia.distance_to(best.ib)
		if t - d.w * 0.5 < 0.02 or t + d.w * 0.5 > len - 0.02:
			push_error("door(%s, %s) at %s does not fit its wall" % [d.a, d.b, d.at])
		var base: float = maxf(rooms[d.a].y, rooms[d.b].y)
		# The door already points to this edge. A reference back would retain both rooms.
		best.holes.append({"x0": t - d.w * 0.5, "x1": t + d.w * 0.5, "y0": base + d.sill - r.y, "y1": base + d.sill + d.h - r.y, "window": d.opt.get("window", false)})
		d["side_" + ("a" if d.a == r.id else "b")] = best
		d["base"] = base + d.sill


static func v3(p: Vector2, y: float) -> Vector3:
	return Vector3(p.x, y, p.y)


func _shell(r: Room) -> void:
	var g := r.geo
	var path: PackedVector2Array = r.opt["_floor"]
	if r.floor_mat != "":
		g.poly(r.floor_mat, path, r.y, true)
		g.col_poly(Mats.kind(r.floor_mat), path, r.y, true)
	if r.ceil_mat != "":
		g.poly(r.ceil_mat, path, r.y + r.h, false)
		g.col_poly("stone", path, r.y + r.h, false)
	var n := r.edges.size()
	for i in n:
		var e: Dictionary = r.edges[i]
		var nx: Dictionary = r.edges[(i + 1) % n]
		if e.open:
			var o: Room = e.other
			var kind := Mats.kind(r.wall_mat)
			if o.y > r.y + 0.01:
				_plain(r, e.ia, e.ib, r.y, o.y, r.opt.get("riser", r.wall_mat), kind)
			if o.y + o.h < r.y + r.h - 0.01 and r.ceil_mat != "":
				_plain(r, e.ia, e.ib, o.y + o.h, r.y + r.h, r.wall_mat, kind)
		else:
			_wall(r, e)
		# The end of a wall where it meets an opening.
		if e.ib.distance_to(nx.ia) > 0.01:
			_plain(r, e.ib, nx.ia, r.y, r.y + r.h, r.wall_mat, Mats.kind(r.wall_mat))


func _plain(r: Room, a: Vector2, b: Vector2, y0: float, y1: float, mat: String, kind: String) -> void:
	var u := v3(b - a, 0.0)
	r.geo.rect(mat, v3(a, y0), u, Vector3.UP * (y1 - y0), Vector2(a.dot((b - a).normalized()), -y0))
	r.geo.col_rect(kind, v3(a, y0), u, Vector3.UP * (y1 - y0))


## A wall with holes in it, as a grid of rectangles.
func _wall(r: Room, e: Dictionary) -> void:
	var a: Vector2 = e.ia
	var dir: Vector2 = (e.ib - e.ia).normalized()
	var len: float = e.ia.distance_to(e.ib)
	var kind := Mats.kind(r.wall_mat)
	if e.other == null and r.opt.has("parapet"):
		var top: float = r.opt.parapet
		r.geo.rect(r.wall_mat, v3(a, r.y), v3(dir, 0.0) * len, Vector3.UP * top, Vector2(a.dot(dir), 0.0))
		r.geo.col_rect(kind, v3(a, r.y), v3(dir, 0.0) * len, Vector3.UP * r.h)
		return
	var spans := solid_rects(len, r.h, e.holes)
	for s: Rect2 in spans:
		var p := v3(a + dir * s.position.x, r.y + s.position.y)
		var u := v3(dir, 0.0) * s.size.x
		var g0 := Color(0, 0.72, 0.35, 1) if s.position.y < 0.05 else Geo.CLEAN
		var top := Color(0, 0.8, 0.12, 1) if s.end.y > r.h - 0.05 else Geo.CLEAN
		if s.size.y > 1.4:
			# Dirt gathers low and high, so split tall pieces to keep it there.
			var lo := 0.5 if s.position.y < 0.05 else 0.0
			var hi := 0.4 if s.end.y > r.h - 0.05 else 0.0
			if lo > 0.0:
				r.geo.rect(r.wall_mat, p, u, Vector3.UP * lo, Vector2(a.dot(dir) + s.position.x, -p.y), [g0, g0, Geo.CLEAN, Geo.CLEAN])
			r.geo.rect(r.wall_mat, p + Vector3.UP * lo, u, Vector3.UP * (s.size.y - lo - hi), Vector2(a.dot(dir) + s.position.x, -p.y - lo))
			if hi > 0.0:
				r.geo.rect(r.wall_mat, p + Vector3.UP * (s.size.y - hi), u, Vector3.UP * hi, Vector2(a.dot(dir) + s.position.x, -p.y - s.size.y + hi), [Geo.CLEAN, Geo.CLEAN, top, top])
		else:
			r.geo.rect(r.wall_mat, p, u, Vector3.UP * s.size.y, Vector2(a.dot(dir) + s.position.x, -p.y), [g0, g0, top, top])
		r.geo.col_rect(kind, p, u, Vector3.UP * s.size.y)
		if s.size.x > 0.8 and s.size.y > 1.0:
			var k := occ_v.size()
			occ_v.append_array([p, p + u, p + u + Vector3.UP * s.size.y, p + Vector3.UP * s.size.y])
			occ_i.append_array([k, k + 1, k + 2, k, k + 2, k + 3])


## Splits a wall into rectangles that avoid the holes.
static func solid_rects(len: float, h: float, holes: Array) -> Array[Rect2]:
	var xs := [0.0, len]
	for q: Dictionary in holes:
		xs.append(clampf(q.x0, 0, len))
		xs.append(clampf(q.x1, 0, len))
	xs.sort()
	var out: Array[Rect2] = []
	for i in xs.size() - 1:
		var x0: float = xs[i]
		var x1: float = xs[i + 1]
		if x1 - x0 < 0.001:
			continue
		var ys := [0.0]
		var mid := (x0 + x1) * 0.5
		var cuts := []
		for q: Dictionary in holes:
			if q.x0 < mid and q.x1 > mid:
				cuts.append(q)
		cuts.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return p.y0 < q.y0)
		var y := 0.0
		for q: Dictionary in cuts:
			if q.y0 > y + 0.001:
				out.append(Rect2(x0, y, x1 - x0, minf(q.y0, h) - y))
			y = maxf(y, q.y1)
		if y < h - 0.001:
			out.append(Rect2(x0, y, x1 - x0, h - y))
	return out


## The thickness of the wall, seen inside a doorway, and the frame around it.
func _tunnel(d: Dictionary) -> void:
	if not d.has("side_a") or not d.has("side_b"):
		return
	var e: Dictionary = d.side_a
	var r: Room = rooms[d.a]
	var dir: Vector2 = (e.ib - e.ia).normalized()
	var inward := Vector2(-dir.y, dir.x)
	var mid: Vector2 = Geometry2D.get_closest_point_to_segment(d.at, e.a, e.b)
	var u := v3(dir, 0)
	var n := v3(inward, 0)
	var c := v3(mid, d.base)
	d["centre"] = c
	d["basis"] = Basis(u, Vector3.UP, n)
	var hw: float = d.w * 0.5
	var t := WALL
	var frame: String = d.opt.get("frame", {"exec": "walnut", "machine": "brass_dark"}.get(r.style, "steel_dark"))
	var g := r.props
	var kind := Mats.kind(frame)
	# Sill, head and jambs.
	var fl: String = d.opt.get("threshold", "steel" if d.sill <= 0.0 else frame)
	g.rect(fl, c - u * hw + n * t, u * d.w, -n * t * 2.0, Vector2.ZERO)
	g.col_rect(kind, c - u * hw + n * t, u * d.w, -n * t * 2.0)
	g.rect(frame, c - u * hw + Vector3.UP * d.h - n * t, u * d.w, n * t * 2.0)
	g.rect(frame, c - u * hw + n * t, -n * t * 2.0, Vector3.UP * d.h)
	g.col_rect(kind, c - u * hw + n * t, -n * t * 2.0, Vector3.UP * d.h)
	g.rect(frame, c + u * hw - n * t, n * t * 2.0, Vector3.UP * d.h)
	g.col_rect(kind, c + u * hw - n * t, n * t * 2.0, Vector3.UP * d.h)
	g.col_rect(kind, c - u * hw + Vector3.UP * d.h - n * t, u * d.w, n * t * 2.0)
	# Casing on both faces.
	var fw: float = d.opt.get("casing", 0.09)
	if fw > 0.0:
		for s: float in [1.0, -1.0]:
			var f := c + n * s * (t + 0.012)
			g.box(frame, Transform3D(d.basis, f - u * (hw + fw * 0.5) + Vector3.UP * (d.h * 0.5)), Vector3(fw, d.h, 0.05), 0.008)
			g.box(frame, Transform3D(d.basis, f + u * (hw + fw * 0.5) + Vector3.UP * (d.h * 0.5)), Vector3(fw, d.h, 0.05), 0.008)
			g.box(frame, Transform3D(d.basis, f + Vector3.UP * (d.h + fw * 0.5)), Vector3(d.w + fw * 2.0, fw, 0.05), 0.008)
			if d.sill > 0.0:
				g.box(frame, Transform3D(d.basis, f - Vector3.UP * fw * 0.35), Vector3(d.w + fw * 2.0, fw * 0.7, 0.09), 0.008)
	if d.opt.get("window", false):
		var gm: String = d.opt.get("glass", "glass")
		var bars: int = d.opt.get("bars", int(round(d.w / 1.4)))
		for i in range(1, bars):
			g.box(frame, Transform3D(d.basis, c - u * hw + u * (d.w * i / bars) + Vector3.UP * d.h * 0.5), Vector3(0.05, d.h, 0.07), 0.006, kind)
		if root is Level:
			_glaze(d, r, gm, maxi(bars, 1))
		else:
			g.rect(gm, c - u * hw, u * d.w, Vector3.UP * d.h)
			g.col_box("glass", Transform3D(d.basis, c + Vector3.UP * d.h * 0.5), Vector3(d.w, d.h, 0.06))


## Each pane between the bars is its own piece of glass.
func _glaze(d: Dictionary, r: Room, mat: String, n: int) -> void:
	var lv: Level = root
	var opens: String = d.opt.get("opens", "")
	var w: float = d.w / n
	var u: Vector3 = d.basis.x
	for i in n:
		var at: Vector3 = d.centre + u * (w * (i + 0.5) - d.w * 0.5) + Vector3.UP * d.h * 0.5
		var holder := Node3D.new()
		holder.transform = Transform3D(d.basis, at)
		r.node.add_child(holder)
		var g := Geo.new()
		g.rect(mat, Vector3(-w * 0.5, -d.h * 0.5, 0), Vector3.RIGHT * w, Vector3.UP * d.h)
		var pane := g.build(holder, r.layer, false)[0]
		var k := Breakable.new()
		k.setup("pane", holder, r.id)
		k.need = opens
		k.set_meta("window", d.a + "-" + d.b)
		k.fill(AABB(Vector3(-w * 0.5, -d.h * 0.5, -0.03), Vector3(w, d.h, 0.06)))
		lv.add_breakable(k, "pane@%.1f,%.1f,%.1f" % [at.x, at.z, at.y])
		k.on_break = func(_n: int, _instant: bool) -> void:
			pane.visible = false
			_teeth(holder, r.layer, "glass_broken", w, d.h, hash(k.id))
		holder.add_child(k)
	var stop := StaticBody3D.new()
	stop.collision_layer = Combat.FENCE
	stop.collision_mask = 0
	stop.transform = Transform3D(d.basis, d.centre + Vector3.UP * d.h * 0.5)
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = Vector3(d.w, d.h, 0.12)
	cs.shape = sh
	stop.add_child(cs)
	stop.add_to_group("navmesh")
	r.node.add_child(stop)
	if opens != "":
		lv.on(opens, func(_i: bool) -> void:
			stop.collision_layer = 0
			stop.remove_from_group("navmesh")
			lv.ground_changed())
	elif d.h >= 1.75 and w >= 0.76:
		var m := int(ceil(d.h / 0.62))
		for i in range(1, m):
			r.props.tube("steel", d.centre - u * d.w * 0.5 + Vector3.UP * (d.h * i / m) + d.basis.z * 0.05, u * d.w, 0.015, 8)


## What is left in the frame.
static func _teeth(holder: Node3D, layer: int, mat: String, w: float, h: float, seed_: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_
	var g := Geo.new()
	var b := g.bin(mat)
	for q: Array in [[Vector3(-w, -h, 0), Vector3.RIGHT, w, Vector3.UP], [Vector3(w, -h, 0), Vector3.UP, h, Vector3.LEFT], [Vector3(w, h, 0), Vector3.LEFT, w, Vector3.DOWN], [Vector3(-w, h, 0), Vector3.DOWN, h, Vector3.RIGHT]]:
		var at := 0.0
		while at < q[2] - 0.05:
			var wide := minf(rng.randf_range(0.12, 0.42), q[2] - at)
			if rng.randf() < 0.8:
				var o: Vector3 = q[0] * 0.5 + q[1] * at
				var tip: Vector3 = o + q[1] * wide * rng.randf_range(0.1, 0.9) + q[3] * minf(rng.randf_range(0.04, 0.3), h * 0.3)
				var k := b.v.size()
				for p: Vector3 in [o, o + q[1] * wide, tip]:
					g._vert(b, p, Vector3.BACK, Vector3.RIGHT, Vector2(p.x, -p.y), Geo.CLEAN)
				b.i.append_array([k, k + 2, k + 1])
			at += wide
	if not b.v.is_empty():
		g.build(holder, layer, false)


func _occluders() -> void:
	if occ_v.is_empty() or Game.is_web():
		return
	var o := ArrayOccluder3D.new()
	o.set_arrays(occ_v, occ_i)
	var oi := OccluderInstance3D.new()
	oi.occluder = o
	oi.name = "Occluder"
	root.add_child(oi)


func room_at(p: Vector3) -> Room:
	for r in order:
		if p.y > r.y - 0.6 and p.y < r.y + r.h + 0.2 and r.aabb.grow(0.05).has_point(Vector2(p.x, p.z)):
			if Geometry2D.is_point_in_polygon(Vector2(p.x, p.z), r.poly):
				return r
	return null


# ------------------------------------------------------------------ things built into a room (call before build)

## Solid steps from the bottom centre to the top centre. Feet walk on a ramp, eyes see steps.
func stairs(room_id: String, from: Vector3, to: Vector3, width: float, mat := "concrete", nose := "steel", rail := "steel") -> void:
	var r: Room = rooms[room_id]
	var flat := Vector3(to.x - from.x, 0, to.z - from.z)
	var u := flat.normalized()
	var side := u.cross(Vector3.UP)
	var rise := to.y - from.y
	var n := maxi(int(round(rise / 0.17)), 1)
	var run := flat.length() / n
	var bs := Basis(side, Vector3.UP, -u)
	for i in n:
		var h := rise * (i + 1) / n
		var c := from + u * (run * (i + 0.5)) + Vector3.UP * h * 0.5
		r.props.box(mat, Transform3D(bs, c), Vector3(width, h, run + 0.004), 0.01, "", "-y")
		r.props.box(nose, Transform3D(bs, from + u * (run * i + 0.03) + Vector3.UP * (h + 0.003)), Vector3(width - 0.02, 0.012, 0.05), 0.003)
	var k := Mats.kind(mat)
	var a := from - side * width * 0.5 - u * 0.12
	var b := from + side * width * 0.5 - u * 0.12
	var c := to + side * width * 0.5
	var d := to - side * width * 0.5
	r.props.col_tri(k, a, b, c)
	r.props.col_tri(k, a, c, d)
	r.props.col_tri(k, a, c, b)
	r.props.col_tri(k, a, d, c)
	for s: float in [-1.0, 1.0]:
		var p := from + side * s * width * 0.5
		var q := to + side * s * width * 0.5
		var low := Vector3(q.x, from.y, q.z)
		r.props.col_tri(k, p, q, low)
		r.props.col_tri(k, p, low, q)
		if rail != "":
			_rail_bar(r, p + side * -s * 0.05, q + side * -s * 0.05, rail)
	# The face at the top end, for stairs that stand free.
	r.props.col_rect(k, Vector3(d.x, from.y, d.z), c - d, Vector3.UP * rise)
	r.props.col_rect(k, Vector3(c.x, from.y, c.z), d - c, Vector3.UP * rise)


func _rail_bar(r: Room, a: Vector3, b: Vector3, mat: String, solid := false) -> void:
	var l := a.distance_to(b)
	var n := maxi(int(round(l / 1.3)), 1)
	r.props.tube(mat, a + Vector3.UP * 1.0, b - a, 0.024, 10)
	r.props.tube(mat, a + Vector3.UP * 0.55, b - a, 0.014, 8)
	for i in n + 1:
		r.props.tube(mat, a.lerp(b, float(i) / n), Vector3.UP, 0.02, 8)
	if solid:
		var u := (b - a).normalized()
		var f := Vector3(u.x, 0, u.z).normalized()
		r.props.col_box("metal", Transform3D(Basis(f, Vector3.UP, f.cross(Vector3.UP)), (a + b) * 0.5 + Vector3.UP * 0.5), Vector3(l, 1.0, 0.06))


## A railing you cannot walk through.
func rail(room_id: String, a: Vector3, b: Vector3, mat := "steel") -> void:
	_rail_bar(rooms[room_id], a, b, mat, true)


## A solid block. box: [x0, z0, x1, z1]
func block(room_id: String, box: Array, y0: float, y1: float, mat: String, top := "", bevel := 0.02) -> void:
	var r: Room = rooms[room_id]
	var c := Vector3((box[0] + box[2]) * 0.5, (y0 + y1) * 0.5, (box[1] + box[3]) * 0.5)
	var s := Vector3(box[2] - box[0], y1 - y0, box[3] - box[1])
	r.props.box(mat, Transform3D(Basis(), c), s, bevel, Mats.kind(top if top != "" else mat))
	if top != "":
		r.props.rect(top, Vector3(box[0] + bevel, y1 + 0.002, box[3] - bevel), Vector3(s.x - bevel * 2.0, 0, 0), Vector3(0, 0, -s.z + bevel * 2.0), Vector2(box[0], box[1]))
		var e := 0.05
		for q: Array in [[Vector3(c.x, y1 - 0.03, box[1]), Vector3(s.x + 0.02, 0.08, 0.05)], [Vector3(c.x, y1 - 0.03, box[3]), Vector3(s.x + 0.02, 0.08, 0.05)],
				[Vector3(box[0], y1 - 0.03, c.z), Vector3(0.05, 0.08, s.z + 0.02)], [Vector3(box[2], y1 - 0.03, c.z), Vector3(0.05, 0.08, s.z + 0.02)]]:
			r.props.box("steel_dark", Transform3D(Basis(), q[0]), q[1], 0.008)
		e = e


## A steel walkway on brackets, thin enough to see under.
func catwalk(room_id: String, box: Array, y: float, rails := "nesw", mat := "grate") -> void:
	var r: Room = rooms[room_id]
	var w: float = box[2] - box[0]
	var d: float = box[3] - box[1]
	r.props.rect(mat, Vector3(box[0], y, box[3]), Vector3(w, 0, 0), Vector3(0, 0, -d), Vector2(box[0], box[1]))
	r.props.rect(mat, Vector3(box[0], y - 0.02, box[1]), Vector3(w, 0, 0), Vector3(0, 0, d), Vector2(box[0], box[1]))
	r.props.col_box("metal", Transform3D(Basis(), Vector3(box[0] + w * 0.5, y - 0.05, box[1] + d * 0.5)), Vector3(w, 0.1, d))
	for q: Array in [[Vector3(box[0] + w * 0.5, y - 0.07, box[1]), Vector3(w, 0.16, 0.06)], [Vector3(box[0] + w * 0.5, y - 0.07, box[3]), Vector3(w, 0.16, 0.06)],
			[Vector3(box[0], y - 0.07, box[1] + d * 0.5), Vector3(0.06, 0.16, d)], [Vector3(box[2], y - 0.07, box[1] + d * 0.5), Vector3(0.06, 0.16, d)]]:
		r.props.box("paint_yellow", Transform3D(Basis(), q[0]), q[1], 0.008)
	var a := Vector3(box[0], y, box[1])
	var b := Vector3(box[2], y, box[1])
	var c := Vector3(box[2], y, box[3])
	var e := Vector3(box[0], y, box[3])
	if "n" in rails:
		rail(room_id, a, b, "paint_yellow")
	if "e" in rails:
		rail(room_id, b, c, "paint_yellow")
	if "s" in rails:
		rail(room_id, c, e, "paint_yellow")
	if "w" in rails:
		rail(room_id, e, a, "paint_yellow")


func pillar(room_id: String, x: float, z: float, w: float, mat := "drywall", trim := "steel") -> void:
	pillars.append({"room": room_id, "x": x, "z": z, "w": w, "mat": mat, "trim": trim})


## Shot at long enough it comes down to the steel in the middle, and that holds.
func _pillar(q: Dictionary) -> void:
	var r: Room = rooms[q.room]
	var at := Vector3(q.x, r.y, q.z)
	var w: float = q.w
	var frail := root is Level
	var holder := Node3D.new()
	holder.position = at
	r.node.add_child(holder)
	var g := Geo.new()
	g.box(q.mat, Transform3D(Basis(), Vector3(0, r.h * 0.5, 0)), Vector3(w, r.h, w), 0.03, "" if frail else Mats.kind(q.mat))
	if r.style in ["office", "lobby"] and q.trim != "":
		g.box("paint_red", Transform3D(Basis(), Vector3(0, 1.18, 0)), Vector3(w + 0.02, 0.11, w + 0.02), 0.004)
	var whole := g.build(holder, r.layer)
	if q.trim != "":
		r.props.box(q.trim, Transform3D(Basis(), at + Vector3(0, 0.07, 0)), Vector3(w + 0.04, 0.14, w + 0.04), 0.008)
	if not frail:
		g.build_body(holder)
		return
	var k := Breakable.new()
	k.setup("pillar", holder, q.room)
	k.set_meta("kind", Mats.kind(q.mat))
	k.fill(AABB(Vector3(-w * 0.5, 0, -w * 0.5), Vector3(w, r.h, w)))
	for n in [1, 2]:
		_stump(w, r.h, n, q.mat)
	k.add_to_group("navmesh")
	(root as Level).add_breakable(k, "pillar@%.1f,%.1f" % [q.x, q.z])
	var worn: Array = [whole]
	k.on_break = func(n: int, _instant: bool) -> void:
		for mi: MeshInstance3D in worn[0]:
			mi.visible = false
		worn[0] = []
		for src: MeshInstance3D in _stump(w, r.h, n, q.mat):
			var mi: MeshInstance3D = src.duplicate()
			mi.layers = r.layer
			mi.rotation.y = PI * 0.5 * (hash(k.id) % 4)
			holder.add_child(mi)
			worn[0].append(mi)
		var core := w * (0.72 if n == 1 else 0.42)
		k.resize(AABB(Vector3(-core * 0.5, 0, -core * 0.5), Vector3(core, r.h, core)), w)
	holder.add_child(k)


## A pillar that has been through something: a broken end above and below, rough stuff round the middle, steel showing.
func _stump(w: float, h: float, n: int, skin: String) -> Array:
	var key := "%.2f %.2f %d %s" % [w, h, n, skin]
	if _stumps.has(key):
		return _stumps[key].get_children()
	var holder := Node3D.new()
	_stumps[key] = holder
	var rng := RandomNumberGenerator.new()
	rng.seed = 40 + n
	var g := Geo.new()
	var core := w * (0.62 if n == 1 else 0.36)
	var low := 0.55 if n == 1 else 0.3
	g.box("concrete", Transform3D(Basis(), Vector3(0, h * 0.5, 0)), Vector3(core, h, core), 0.02)
	for s: float in [-1.0, 1.0]:
		for t: float in [-1.0, 1.0]:
			g.tube("rust", Vector3(s, 0, t) * w * 0.33 + Vector3.UP * 0.05, Vector3(0, h - 0.1, 0), 0.013, 6)
	# Hoops round the bars.
	for i in int((h - low * 2.0) / 0.42):
		var up := Vector3.UP * (low + 0.2 + i * 0.42 + rng.randf_range(-0.05, 0.05))
		for q: Array in [[Vector3(-1, 0, -1), Vector3.RIGHT], [Vector3(1, 0, -1), Vector3.BACK], [Vector3(1, 0, 1), Vector3.LEFT], [Vector3(-1, 0, 1), Vector3.FORWARD]]:
			g.tube("rust", q[0] * w * 0.33 + up, q[1] * w * 0.66, 0.008, 5)
	for y: float in [low * 0.5, h - low * 0.5]:
		g.box(skin, Transform3D(Basis(), Vector3(0, y, 0)), Vector3(w, low, w), 0.02)
	# Broken lumps, thick near the ends and thinner towards the middle.
	var y := low
	while y < h - low:
		var mid := 1.0 - absf(y / h - 0.5) * 2.0
		for i in 3 if n == 1 else 2:
			var s := w * rng.randf_range(0.3, 0.62) * (1.0 - mid * (0.35 if n == 1 else 0.5))
			var a := rng.randf() * TAU
			var off := Vector3(cos(a), 0, sin(a)) * maxf(w * 0.5 - s * 0.55, 0.0) * rng.randf_range(0.3, 0.9) * (1.0 if n == 1 else 0.4)
			var bs := Basis.from_euler(Vector3(rng.randf_range(-0.5, 0.5), rng.randf() * TAU, rng.randf_range(-0.5, 0.5)))
			g.box("concrete" if rng.randf() < 0.75 else skin, Transform3D(bs, off + Vector3.UP * y), Vector3(s, s * rng.randf_range(0.6, 1.1), s), 0.015)
		y += w * rng.randf_range(0.2, 0.34)
	return g.build(holder)


func pipe(room_id: String, pts: Array, rad: float, mat := "steel") -> void:
	var r: Room = rooms[room_id]
	for i in pts.size() - 1:
		var d: Vector3 = pts[i + 1] - pts[i]
		r.props.tube(mat, pts[i], d, rad, 14)
		r.props.tube(mat, pts[i] + d.normalized() * 0.02, d.normalized() * 0.05, rad * 1.25, 14)
		if i > 0:
			r.props.tube(mat, pts[i] - Vector3.UP * rad, Vector3.UP * rad * 2.0, rad * 1.05, 14)
