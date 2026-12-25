class_name Combat
## Rays, bullets and blasts. Anything that can be hurt has hurt(amount, info).

const WORLD := 1
const PLAYER := 2
const ENEMY := 4
const PICKUP := 8
const DEBRIS := 16
const SOFT := 32  ## light things: chairs, lamps, pictures. Shots find them, people and looks do not
const FENCE := 64  ## stops bodies and nothing else: an empty shelf, the rail behind a window
const SOLID := WORLD | ENEMY


static func ray(at: Node3D, from: Vector3, to: Vector3, mask := WORLD, skip: Array[RID] = []) -> Dictionary:
	var q := PhysicsRayQueryParameters3D.create(from, to, mask, skip)
	return at.get_world_3d().direct_space_state.intersect_ray(q)


static func clear(at: Node3D, from: Vector3, to: Vector3) -> bool:
	# Glass stops bullets but not looks. What is behind the glass still counts.
	var skip: Array[RID] = []
	for i in 6:
		var h := ray(at, from, to, WORLD, skip)
		if h.is_empty():
			return true
		if (h.collider as Node).get_meta("kind", "") != "glass":
			return false
		skip.append(h.rid)
	return false


static func spread(dir: Vector3, deg: float) -> Vector3:
	if deg <= 0.0:
		return dir
	var b := Basis.looking_at(dir, Vector3.UP if absf(dir.y) < 0.99 else Vector3.RIGHT)
	var r := deg_to_rad(deg) * sqrt(randf())
	var a := randf() * TAU
	return (b * Vector3(cos(a) * tan(r), sin(a) * tan(r), -1.0)).normalized()


## One shot along a line. Returns where it stopped. opt: pierce, big, kind, force, range, mask.
static func bullet(by: Node3D, from: Vector3, dir: Vector3, dmg: float, opt := {}) -> Dictionary:
	var reach: float = opt.get("range", 90.0)
	var mask: int = opt.get("mask", SOLID | SOFT)
	var skip: Array[RID] = []
	if by is CollisionObject3D:
		skip.append(by.get_rid())
	var to := from + dir * reach
	var out := {"end": to, "hit": null, "normal": -dir}
	for i in 16:
		var h := ray(by, from, to, mask, skip)
		if h.is_empty():
			return out
		out.end = h.position
		out.normal = h.normal
		var c: Object = h.collider
		if c.has_method("hurt"):
			if out.hit == null or out.hit is Breakable:
				out.hit = c
			var info := {"by": by, "pos": h.position, "dir": dir, "normal": h.normal, "kind": opt.get("kind", "bullet"), "force": opt.get("force", 2.0)}
			c.hurt(dmg, info)
			if not opt.get("pierce", false) and not (dmg > 0.0 and c is Breakable and c.lets_through() and not c.held()):
				return out
			skip.append(h.rid)
			continue
		if not opt.get("silent", false):
			Fx.impact(h.position, h.normal, c.get_meta("kind", "stone"), opt.get("big", false))
		return out
	return out


## Damage that falls off with distance and needs a clear line.
static func blast(by: Node3D, pos: Vector3, radius: float, dmg: float, opt := {}) -> void:
	var lv: Node3D = Game.level
	if lv == null:
		return
	if not opt.get("quiet", false):
		Fx.explosion(pos, radius, opt.get("normal", Vector3.UP))
	for e: Node3D in lv.targets():
		if e == opt.get("skip"):
			continue
		var mid: Vector3 = e.centre()
		var d := maxf(mid.distance_to(pos) - e.girth() * 0.8, 0.0)
		if d > radius or not clear(lv, pos + (mid - pos).normalized() * 0.1, mid):
			continue
		var k := 1.0 - 0.75 * (d / radius)
		var self_hit: bool = e == by
		e.hurt(dmg * k * (0.35 if self_hit else 1.0), {"by": by, "pos": mid, "dir": (mid - pos).normalized(), "kind": "blast", "force": 9.0 * k, "self": self_hit})
	wreck(by, pos, radius, dmg)


## What a blast does to the room.
static func wreck(by: Node3D, pos: Vector3, radius: float, dmg: float) -> void:
	var lv: Level = Game.level
	for k: Breakable in lv.breakables:
		if k.gone or not k.there:
			continue
		var near := k.nearest(pos)
		var d := near.distance_to(pos)
		# The nearest point can be just behind a window bar or a door frame, so look for a little more of it than that.
		if d > radius or (d > 0.35 and _walled(lv, pos, near) and _walled(lv, pos, near.lerp(k.centre(), 0.5))):
			continue
		k.hurt(dmg * (1.0 - 0.75 * (d / radius)), {"by": by, "pos": near, "dir": (k.centre() - pos).normalized(), "kind": "blast", "force": 6.0})


## Is there something in between that a blast cannot go through? Furniture does not count.
static func _walled(at: Node3D, from: Vector3, to: Vector3) -> bool:
	var skip: Array[RID] = []
	for i in 6:
		var h := ray(at, from, to, WORLD, skip)
		if h.is_empty():
			return false
		if not h.collider is Breakable:
			return h.position.distance_to(to) > 0.08
		skip.append(h.rid)
	return false
