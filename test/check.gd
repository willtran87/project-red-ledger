extends Node
## Loads every script so that mistakes show up at once.  godot --headless --path . res://test/check.tscn
func _ready() -> void:
	var n := 0
	var bad := 0
	var dirs := ["res://src", "res://test"]
	while not dirs.is_empty():
		var d: String = dirs.pop_back()
		for s in DirAccess.get_directories_at(d):
			dirs.append(d + "/" + s)
		for f in DirAccess.get_files_at(d):
			if f.ends_with(".gd") or f.ends_with(".gdshader"):
				n += 1
				var r := load(d + "/" + f)
				if r == null or (r is GDScript and not (r as GDScript).can_instantiate()):
					bad += 1
					print("BAD ", d + "/" + f)
	print("%d files, %d bad" % [n, bad])
	get_tree().quit(1 if bad else 0)
