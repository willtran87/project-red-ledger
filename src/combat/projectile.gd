class_name Projectile
extends Node3D
## Anything in flight. Moved by hand, tested along the line it covered, so nothing is ever skipped.

const LOOKS := {
	"fire": {"col": Color("ff7a28"), "size": 0.2, "light": 2.6, "trail": "fire", "loop": "fireball_loop"},
	"orb": {"col": Color("ff3a2a"), "size": 0.3, "light": 2.2, "trail": "wax", "loop": "orb_loop"},
	"slug": {"col": Color("ff3c3c"), "size": 0.07, "light": 0.9, "trail": "line"},
	"bolt": {"col": Color("ffd45a"), "size": 0.11, "light": 1.6, "trail": "line"},
	"lens": {"col": Color("49d8ff"), "size": 0.13, "light": 1.5, "trail": "line"},
	"writ": {"col": Color("ffb347"), "size": 0.16, "light": 1.4, "trail": "paper"},
	"toner": {"col": Color("55dcff"), "size": 0.12, "light": 1.3, "trail": "line"},
	"canister": {"col": Color("ff4a3a"), "size": 0.12, "light": 0.8, "trail": "smoke", "model": "pickups/canister"},
	"ink": {"col": Color("ff1e2c"), "size": 0.24, "light": 1.6, "trail": "wax"},
}

var vel := Vector3.ZERO
var gravity := 0.0
var dmg := 10.0
var splash := 0.0  ## damage at the centre of the burst
var radius := 0.0
var by: Node3D
var life := 6.0
var homing := 0.0  ## degrees a second
var look := "fire"
var size := 0.2
var from_player := false
var kind := "plasma"
var bounce := 0
var on_end := Callable()
var _core: MeshInstance3D
var _t := 0.0
var _trail_t := 0.0
var _last := Vector3.ZERO
var _done := false

static var _meshes := {}


static func launch(by_: Node3D, what: String, from: Vector3, velocity: Vector3, damage: float, opt := {}) -> Projectile:
	var p := Projectile.new()
	p.by = by_
	p.look = what
	p.vel = velocity
	p.dmg = damage
	for k: String in opt:
		p.set(k, opt[k])
	p.from_player = by_ == Game.player
	p.position = from
	p._last = from
	Game.level.add_child(p)
	return p


func _ready() -> void:
	add_to_group("projectile")
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var d: Dictionary = LOOKS[look]
	size = maxf(size, 0.0) if size != 0.2 else d.size
	if d.has("model"):
		var m := Mats.model(d.model, "local")
		add_child(m)
		m.scale = Vector3.ONE * 0.8
	else:
		_core = MeshInstance3D.new()
		if not _meshes.has(look):
			var sm := SphereMesh.new()
			sm.radius = 1.0
			sm.height = 2.0
			sm.radial_segments = 20
			sm.rings = 10
			var mat := ShaderMaterial.new()
			mat.shader = load("res://src/shaders/orb.gdshader")
			mat.set_shader_parameter("color", d.col)
			sm.material = mat
			_meshes[look] = sm
		_core.mesh = _meshes[look]
		_core.scale = Vector3.ONE * size
		_core.layers = (1 << 19) if RenderingServer.get_current_rendering_method() == "gl_compatibility" else (1 << 18)  # outside Decal.cull_mask (0xFFFF)
		_core.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(_core)
	var l := OmniLight3D.new()
	l.light_color = d.col
	l.light_energy = d.light
	l.omni_range = 5.0 + size * 6.0
	l.light_volumetric_fog_energy = 0.7
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		l.light_cull_mask = 0x7FFFF
	add_child(l)
	if d.has("loop"):
		Sfx.loop(d.loop, self, -4.0)


func _physics_process(dt: float) -> void:
	if _done:
		return
	if not is_instance_valid(by):
		by = null  # whoever threw this has gone
	_t += dt
	life -= dt
	if life <= 0.0:
		finish(global_position, Vector3.UP, radius > 0.0)
		return
	vel.y -= gravity * dt
	if homing > 0.0 and is_instance_valid(Game.player) and not from_player:
		var want: Vector3 = (Game.player.centre() - global_position).normalized()
		var axis := vel.cross(want)
		if axis.length() > 0.001 and _t < 2.4:
			vel = vel.rotated(axis.normalized(), minf(vel.angle_to(want), deg_to_rad(homing) * dt))
	var a := global_position
	var b := a + vel * dt
	var hit := Combat.ray(self, a, b, Combat.WORLD)
	var stop := a.distance_to(b) if hit.is_empty() else a.distance_to(hit.position)
	var dir := vel.normalized()
	# Light things break as it goes by and do not stop it.
	var brush := Combat.ray(self, a, a + dir * stop, Combat.SOFT)
	if not brush.is_empty() and dmg > 0.0 and brush.collider.has_method("hurt"):
		brush.collider.hurt(dmg, {"by": by, "pos": brush.position, "dir": dir, "normal": brush.normal, "kind": kind, "force": 3.0})
	# Things that can be hurt are found by distance, not by physics: cheaper and more forgiving.
	var best: Node3D = null
	var best_d := stop
	for e: Node3D in Game.level.targets():
		if e == by or (e == Game.player) == from_player:
			continue
		if not from_player and e != Game.player and (_t < 0.12 or (by is Enemy and e is Enemy and (by as Enemy).kind == (e as Enemy).kind)):
			continue
		var c: Vector3 = e.centre()
		var along := clampf((c - a).dot(dir), 0.0, stop)
		var at := a + dir * along
		var half: float = e.tall() * 0.5
		var dy := maxf(absf(at.y - c.y) - half, 0.0)
		var flat := Vector2(at.x - c.x, at.z - c.z).length()
		var reach: float = e.girth() + size * (0.9 if from_player else 0.45)
		if flat < reach and dy < size and along <= best_d:
			best = e
			best_d = along
	if best:
		var at := a + dir * maxf(best_d - 0.1, 0.0)
		if dmg > 0.0:
			best.hurt(dmg, {"by": by, "pos": at, "dir": dir, "normal": -dir, "kind": kind, "force": 3.0})
		finish(at, -dir, true, best)
		return
	if not hit.is_empty():
		var c: Object = hit.collider
		if c.has_method("hurt"):
			c.hurt(maxf(dmg, splash), {"by": by, "pos": hit.position, "dir": dir, "normal": hit.normal, "kind": kind, "force": 3.0})
		if bounce > 0:
			bounce -= 1
			vel = vel.bounce(hit.normal) * 0.62
			global_position = hit.position + hit.normal * 0.05
			return
		finish(hit.position + hit.normal * 0.04, hit.normal, true)
		return
	global_position = b
	if vel.length() > 0.5:
		look_at(b + vel, Vector3.UP if absf(dir.y) < 0.98 else Vector3.RIGHT)


func _process(dt: float) -> void:
	_trail_t -= dt
	var d: Dictionary = LOOKS[look]
	match d.trail:
		"line":
			if _last.distance_to(global_position) > 0.6:
				Fx.tracer(_last, global_position, d.col, size * 0.8, 0.14)
				_last = global_position
		"fire", "wax":
			if _trail_t <= 0.0:
				_trail_t = 0.05
				Fx.tracer(_last, global_position, d.col, size * 1.3, 0.22)
				_last = global_position
				if d.trail == "fire" and randf() < 0.5:
					Fx.burst("spark_red", global_position, -vel, 0.25)
		"smoke":
			if _trail_t <= 0.0:
				_trail_t = 0.045
				Fx.burst("dust", global_position, -vel, 0.3)
		"paper":
			if _trail_t <= 0.0:
				_trail_t = 0.12
				Fx.burst("paper", global_position, -vel, 0.4)


func finish(at: Vector3, normal: Vector3, bang: bool, hit: Node3D = null) -> void:
	if _done:
		return
	_done = true
	if not is_instance_valid(by):
		by = null
	var d: Dictionary = LOOKS[look]
	if bang:
		if radius > 1.6:
			Combat.blast(by, at + normal * 0.12, radius, splash, {"normal": normal, "skip": null if splash > dmg else hit})
		else:
			Fx.flash(at, d.col, 4.0, 4.5, 0.18)
			Fx.burst("spark_cyan" if look in ["toner", "lens"] else "spark_red", at, normal, 0.8)
			if look == "fire":
				Fx.burst("fire", at, normal, 0.3)
			if hit == null:
				Fx.decal("scorch", at, normal, size * 3.5)
			Sfx.at("copier_hit" if look == "toner" else "impact_soft", at, -3.0)
			if radius > 0.0:
				Combat.blast(by, at, radius, splash, {"quiet": true, "skip": hit})
	if on_end.is_valid():
		on_end.call(at, normal)
	queue_free()


## Shot out of the air, or set off on purpose.
func detonate() -> void:
	finish(global_position, Vector3.UP, true)
