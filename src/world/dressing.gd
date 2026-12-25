class_name Dressing
## What makes a wall belong to a place: skirting, rails, panels, pipes, frames, beams.


static func _spans(e: Dictionary, y0: float, y1: float) -> Array:
	## Lengths of wall with nothing cut out of them between two heights.
	var len: float = e.ia.distance_to(e.ib)
	var cuts := []
	for q: Dictionary in e.holes:
		if q.y0 < y1 and q.y1 > y0:
			cuts.append([q.x0 - 0.1, q.x1 + 0.1])
	cuts.sort_custom(func(p: Array, q: Array) -> bool: return p[0] < q[0])
	var out := []
	var x := 0.0
	for c: Array in cuts:
		if c[0] > x + 0.05:
			out.append([x, c[0]])
		x = maxf(x, c[1])
	if len > x + 0.05:
		out.append([x, len])
	return out


static func walls(b: Builder, r: Builder.Room) -> void:
	if r.opt.get("bare", false):
		return
	for i in r.edges.size():
		var e: Dictionary = r.edges[i]
		if e.open or e.ia.distance_to(e.ib) < 0.25:
			continue
		var dir: Vector2 = (e.ib - e.ia).normalized()
		var ctx := {
			"a": e.ia, "d": dir, "u": Builder.v3(dir, 0), "n": Builder.v3(Vector2(-dir.y, dir.x), 0),
			"len": e.ia.distance_to(e.ib), "e": e, "bs": Basis(Builder.v3(dir, 0), Vector3.UP, Builder.v3(Vector2(-dir.y, dir.x), 0)),
			"rng": RandomNumberGenerator.new(),
		}
		ctx.rng.seed = hash(r.id) + i * 77
		match r.style:
			"office", "lobby": _office(r, ctx)
			"wash": _wash(r, ctx)
			"service": _service(r, ctx)
			"plant": _plant(r, ctx)
			"archive": _archive(r, ctx)
			"exec": _exec(r, ctx)
			"machine": _machine(r, ctx)
			"yard": _yard(r, ctx)


static func _at(r: Builder.Room, c: Dictionary, x: float, y: float, out := 0.0) -> Vector3:
	return Builder.v3(c.a, r.y + y) + c.u * x + c.n * out


static func _run(r: Builder.Room, c: Dictionary, mat: String, y0: float, y1: float, profile: Array) -> void:
	for s: Array in _spans(c.e, y0, y1):
		r.props.sweep(mat, _at(r, c, s[0], 0), _at(r, c, s[1], 0), c.n, PackedVector2Array(profile))


static func _bar(r: Builder.Room, c: Dictionary, mat: String, x: float, y: float, w: float, h: float, d: float, bevel := 0.006) -> void:
	r.props.box(mat, Transform3D(c.bs, _at(r, c, x, y + h * 0.5, d * 0.5)), Vector3(w, h, d), bevel, "", "-z")


static func _posts(c: Dictionary, gap: float, y0: float, y1: float) -> Array:
	## Evenly spaced positions that miss the openings.
	var out := []
	var n := maxi(int(round(c.len / gap)), 1)
	for i in n + 1:
		var x: float = clampf(c.len * i / n, 0.06, c.len - 0.06)
		var ok := true
		for q: Dictionary in c.e.holes:
			if x > q.x0 - 0.22 and x < q.x1 + 0.22 and q.y0 < y1 and q.y1 > y0:
				ok = false
		if ok:
			out.append(x)
	return out


static func _office(r: Builder.Room, c: Dictionary) -> void:
	_run(r, c, "rubber", 0.0, 0.1, [Vector2(0.014, 0), Vector2(0.014, 0.095), Vector2(0.006, 0.104), Vector2(0, 0.104)])
	# The company line: one red stripe at hand height, in every branch, everywhere.
	var stripe: String = r.opt.get("stripe", "paint_red")
	if stripe != "":
		_run(r, c, stripe, 1.12, 1.24, [Vector2(0, 1.12), Vector2(0.012, 1.125), Vector2(0.014, 1.13), Vector2(0.014, 1.225), Vector2(0.012, 1.23), Vector2(0, 1.235)])
		_run(r, c, "steel", 1.08, 1.12, [Vector2(0, 1.09), Vector2(0.02, 1.092), Vector2(0.022, 1.096), Vector2(0.022, 1.116), Vector2(0.02, 1.12), Vector2(0, 1.121)])
	_run(r, c, "paint_white", r.h - 0.05, r.h, [Vector2(0, r.h - 0.035), Vector2(0.022, r.h - 0.035), Vector2(0.022, r.h)])
	if r.h > 3.6:
		_run(r, c, "drywall_grey", 2.95, 3.05, [Vector2(0, 2.96), Vector2(0.03, 2.965), Vector2(0.034, 2.97), Vector2(0.034, 3.03), Vector2(0.03, 3.035), Vector2(0, 3.04)])


static func _wash(r: Builder.Room, c: Dictionary) -> void:
	_run(r, c, "tile_green", 0.0, 0.16, [Vector2(0.03, 0), Vector2(0.03, 0.12), Vector2(0.0, 0.15)])
	_run(r, c, "steel", 1.4, 1.45, [Vector2(0, 1.4), Vector2(0.015, 1.402), Vector2(0.015, 1.438), Vector2(0, 1.44)])


static func _service(r: Builder.Room, c: Dictionary) -> void:
	_run(r, c, "paint_yellow", 0.0, 0.14, [Vector2(0.05, 0), Vector2(0.05, 0.1), Vector2(0.03, 0.13), Vector2(0, 0.13)])
	var rng: RandomNumberGenerator = c.rng
	if c.len > 2.5:
		var top := r.h - 0.35
		for i in 3:
			var rad: float = [0.055, 0.035, 0.022][i]
			var y: float = top - [0.0, 0.17, 0.27][i]
			var m: String = ["paint_red", "steel_dark", "paint_grey"][i]
			for s: Array in _spans(c.e, y - 0.05, y + 0.05):
				r.props.tube(m, _at(r, c, s[0], y, 0.12), c.u * (s[1] - s[0]), rad, 10, false)
		for x: float in _posts(c, 2.0, top - 0.4, top + 0.1):
			_bar(r, c, "steel_dark", x, top - 0.36, 0.05, 0.46, 0.2)
		for x: float in _posts(c, 5.0, 0.1, r.h):
			if rng.randf() < 0.6 and x > 0.4 and x < c.len - 0.4:
				r.props.tube("steel", _at(r, c, x + 0.25, 0.9, 0.03), Vector3.UP * (r.h - 0.9), 0.016, 8, false)
				_bar(r, c, "paint_grey", x + 0.25, 0.9, 0.22, 0.3, 0.1, 0.01)


static func _plant(r: Builder.Room, c: Dictionary) -> void:
	_run(r, c, "hazard", 0.0, 0.2, [Vector2(0.05, 0), Vector2(0.05, 0.15), Vector2(0.03, 0.18), Vector2(0, 0.18)])
	# Sheet metal above head height, hung on rails.
	if r.h > 3.6:
		for s: Rect2 in Builder.solid_rects(c.len, r.h, c.e.holes):
			var y0 := maxf(s.position.y, 2.7)
			if s.end.y - y0 > 0.3:
				r.props.rect("corrugated", _at(r, c, s.position.x, y0, 0.07), c.u * s.size.x, Vector3.UP * (s.end.y - y0), Vector2(c.a.dot(c.d) + s.position.x, -y0))
				r.props.rect("steel_dark", _at(r, c, s.position.x, y0, 0.0), c.u * s.size.x, c.n * 0.07)
		for x: float in _posts(c, 5.0, 0.0, r.h):
			_ibeam(r, _at(r, c, x, 0, 0.16), c.bs, r.h, 0.26, "paint_red" if r.opt.get("columns", "") == "red" else "paint_grey")


static func _ibeam(r: Builder.Room, at: Vector3, bs: Basis, h: float, w: float, mat: String) -> void:
	var up := Vector3.UP * h * 0.5
	r.props.box(mat, Transform3D(bs, at + up + bs.z * w * 0.45), Vector3(w * 0.8, h, 0.022), 0.004)
	r.props.box(mat, Transform3D(bs, at + up - bs.z * w * 0.45), Vector3(w * 0.8, h, 0.022), 0.004)
	r.props.box(mat, Transform3D(bs, at + up), Vector3(0.016, h, w * 0.88), 0.003)
	r.props.box("steel_dark", Transform3D(bs, at + Vector3.UP * 0.015), Vector3(w * 1.5, 0.03, w * 1.6), 0.006)
	r.props.col_box("metal", Transform3D(bs, at + up), Vector3(w * 0.8, h, w))


static func _archive(r: Builder.Room, c: Dictionary) -> void:
	## Steel racking pushed against a solid wall of files.
	var d := 0.09
	for x: float in _posts(c, 1.25, 0.0, r.h):
		_bar(r, c, "paint_dark", x, 0.0, 0.05, r.h, d, 0.004)
	var y := 0.1
	while y < r.h - 0.2:
		_run(r, c, "paint_dark", y - 0.02, y + 0.03, [Vector2(0, y - 0.015), Vector2(d - 0.01, y - 0.015), Vector2(d - 0.01, y + 0.018), Vector2(0, y + 0.018)])
		y += 0.52
	var rng: RandomNumberGenerator = c.rng
	for s: Array in _spans(c.e, 0.0, r.h):
		var x: float = s[0] + 0.2
		while x < s[1] - 0.3:
			var lvl := rng.randi_range(0, int((r.h - 0.4) / 0.52) - 1)
			var w := rng.randf_range(0.18, 0.36)
			if rng.randf() < 0.7:
				var tilt: Basis = Basis(c.n, rng.randf_range(-0.05, 0.05)) * c.bs
				var m: String = ["cardboard", "paint_red", "cardboard", "paper_stack", "paint_grey"][rng.randi() % 5]
				r.props.box(m, Transform3D(tilt, _at(r, c, x + w * 0.5, 0.12 + lvl * 0.52 + 0.14, 0.05)), Vector3(w, 0.27, 0.12), 0.006, "", "-z")
			x += w + rng.randf_range(0.1, 0.9)


static func _exec(r: Builder.Room, c: Dictionary) -> void:
	_run(r, c, "marble_black", 0.0, 0.24, [Vector2(0.05, 0), Vector2(0.05, 0.2), Vector2(0.044, 0.212), Vector2(0.02, 0.22), Vector2(0, 0.22)])
	_run(r, c, "brass", 0.22, 0.25, [Vector2(0.03, 0.22), Vector2(0.032, 0.224), Vector2(0.032, 0.236), Vector2(0.03, 0.24), Vector2(0, 0.24)])
	var top := minf(r.h - 0.3, 3.4)
	for x: float in _posts(c, 1.2, 0.25, top):
		_bar(r, c, "brass", x, 0.24, 0.018, top - 0.24, 0.012, 0.002)
	_run(r, c, "brass", top - 0.05, top, [Vector2(0, top - 0.02), Vector2(0.03, top - 0.018), Vector2(0.032, top - 0.012), Vector2(0.032, top + 0.02), Vector2(0, top + 0.022)])
	# Cove: a lip with light behind it.
	_run(r, c, "walnut", top + 0.02, top + 0.16, [Vector2(0, top + 0.022), Vector2(0.16, top + 0.022), Vector2(0.17, top + 0.032), Vector2(0.17, top + 0.13), Vector2(0.16, top + 0.14)])
	_run(r, c, "lamp_white", top + 0.02, top + 0.2, [Vector2(0.05, top + 0.09), Vector2(0.09, top + 0.09)])


static func _machine(r: Builder.Room, c: Dictionary) -> void:
	var rng: RandomNumberGenerator = c.rng
	for x: float in _posts(c, 3.2, 0.0, r.h):
		_bar(r, c, "brass_dark", x, 0.0, 0.34, r.h, 0.26, 0.02)
		_bar(r, c, "brass", x, 0.0, 0.48, 0.5, 0.36, 0.03)
		_bar(r, c, "glow_red", x, 1.0, 0.03, minf(r.h - 1.6, 3.4), 0.27, 0.0)
		for k in 4:
			var y: float = 0.9 + k * (r.h - 1.2) / 4.0
			_bar(r, c, "brass", x, y, 0.42, 0.07, 0.31, 0.012)
	# Ledges where the strata have slipped.
	for s: Array in _spans(c.e, 0.0, r.h):
		var x: float = s[0]
		while x < s[1] - 0.5:
			var w := rng.randf_range(0.5, 1.8)
			var h := rng.randf_range(0.08, 0.5)
			var y := rng.randf_range(0.0, r.h - h)
			r.props.box("paper_stone", Transform3D(c.bs, _at(r, c, minf(x + w * 0.5, s[1] - w * 0.5), y + h * 0.5, 0.0)), Vector3(w, h, rng.randf_range(0.1, 0.42)), 0.02, "", "-z")
			x += w * rng.randf_range(0.35, 0.9)


static func _yard(r: Builder.Room, c: Dictionary) -> void:
	if c.e.other == null and r.opt.has("parapet"):
		var t: float = r.opt.parapet
		_run(r, c, "marble_black", t, t + 0.1, [Vector2(-0.4, t), Vector2(0.06, t), Vector2(0.06, t + 0.09), Vector2(-0.4, t + 0.1)])
		_bar(r, c, "brass_dark", c.len * 0.5, t + 0.32, c.len, 0.05, 0.05, 0.02)
		for x: float in _posts(c, 2.4, t, t + 0.4):
			_bar(r, c, "brass_dark", x, t + 0.08, 0.05, 0.26, 0.05, 0.01)
		return
	_run(r, c, "concrete_dark", 0.0, 0.3, [Vector2(0.12, 0), Vector2(0.12, 0.22), Vector2(0.09, 0.26), Vector2(0, 0.26)])
	_run(r, c, "steel_dark", r.h - 0.1, r.h, [Vector2(-0.02, r.h - 0.02), Vector2(0.06, r.h - 0.01), Vector2(0.06, r.h + 0.05), Vector2(-0.3, r.h + 0.06)])


# ------------------------------------------------------------------ overhead

static func _clip(r: Builder.Room, a: Vector2, b: Vector2) -> Array:
	return Geometry2D.intersect_polyline_with_polygon(PackedVector2Array([a, b]), r.opt["_floor"])


static func ceiling(b: Builder, r: Builder.Room) -> void:
	if r.opt.get("bare_ceiling", false) or r.ceil_mat == "":
		return
	var top := r.y + r.h
	var box := r.aabb
	if r.ceil_mat == "acoustic":
		# Tee-bar grid, 120 by 60.
		for axis in 2:
			var step := 1.2 if axis == 0 else 0.6
			var lo: float = box.position.x if axis == 0 else box.position.y
			var hi: float = box.end.x if axis == 0 else box.end.y
			var k := ceilf((lo + 0.05) / step) * step
			while k < hi - 0.05:
				var p := Vector2(k, box.position.y) if axis == 0 else Vector2(box.position.x, k)
				var q := Vector2(k, box.end.y) if axis == 0 else Vector2(box.end.x, k)
				for seg: PackedVector2Array in _clip(r, p, q):
					var m := (seg[0] + seg[1]) * 0.5
					var l := seg[0].distance_to(seg[1])
					var sz := Vector3(0.024, 0.012, l) if axis == 0 else Vector3(l, 0.012, 0.024)
					r.props.box("paint_white", Transform3D(Basis(), Builder.v3(m, top - 0.004)), sz, 0.0, "", "+y")
				k += step
	elif r.style == "plant":
		var along := box.size.x > box.size.y
		var span: float = box.size.x if along else box.size.y
		var n := maxi(int(span / 5.0), 1)
		for i in range(0, n + 1):
			var k := (box.position.x if along else box.position.y) + span * (i + 0.0) / n
			k = clampf(k, (box.position.x if along else box.position.y) + 0.2, (box.end.x if along else box.end.y) - 0.2)
			var p := Vector2(k, box.position.y) if along else Vector2(box.position.x, k)
			var q := Vector2(k, box.end.y) if along else Vector2(box.end.x, k)
			for seg: PackedVector2Array in _clip(r, p, q):
				_truss(r, Builder.v3(seg[0], top), Builder.v3(seg[1], top))
	elif r.style == "service" or r.style == "archive":
		var k := ceilf((box.position.x + 0.8) / 2.5) * 2.5
		while k < box.end.x - 0.5:
			for seg: PackedVector2Array in _clip(r, Vector2(k, box.position.y), Vector2(k, box.end.y)):
				var m := (seg[0] + seg[1]) * 0.5
				r.props.box("concrete_dark", Transform3D(Basis(), Builder.v3(m, top - 0.1)), Vector3(0.24, 0.2, seg[0].distance_to(seg[1])), 0.015, "", "+y")
			k += 2.5


static func _truss(r: Builder.Room, a: Vector3, b: Vector3) -> void:
	var u := (b - a).normalized()
	var l := a.distance_to(b)
	var bs := Basis(u, Vector3.UP, u.cross(Vector3.UP))
	var dep := 0.7
	r.props.box("paint_grey", Transform3D(bs, (a + b) * 0.5 - Vector3.UP * 0.05), Vector3(l, 0.1, 0.12), 0.006)
	r.props.box("paint_grey", Transform3D(bs, (a + b) * 0.5 - Vector3.UP * dep), Vector3(l, 0.1, 0.12), 0.006)
	var n := maxi(int(l / 1.1), 2)
	for i in n:
		var p := a + u * (l * i / n)
		var q := a + u * (l * (i + 1) / n)
		var s := p if i % 2 == 0 else q
		var t := q if i % 2 == 0 else p
		var from := s - Vector3.UP * 0.05
		r.props.tube("paint_grey", from, (t - Vector3.UP * dep) - from, 0.028, 6, false)
