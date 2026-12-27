extends SceneTree
## Scans scripts and chapter definitions to emit conservative per-chapter asset lists.
## Usage:
##   godot --headless --path <project> --script res://tools/chapter_deps.gd -- out=<path.json>

const LATE_CHAPTERS := ["ch2", "ch3", "ch4", "ch5"]
const AMB_NAMES := ["archive", "exec", "flooded", "machine", "office_lost", "office_night", "salvage", "storm", "warehouse"]


func _init() -> void:
	var out_path := "user://chapter_deps.json"
	for arg: String in OS.get_cmdline_user_args():
		if arg.begins_with("out="):
			out_path = arg.substr(4)

	var models_all := _list_files("res://assets/models", [".glb"])
	var music_all := _list_files("res://assets/audio/music", [".ogg"])
	var amb_all := _list_files("res://assets/audio/amb", [".ogg"])
	var voice_all := _list_files("res://assets/audio/voice", [".wav"])
	var tex_all := _list_files("res://assets/tex", [".webp", ".png"])
	var sfx_all := _list_files("res://assets/audio/sfx", [".wav", ".ogg"])
	var fonts_all := _list_files("res://assets/fonts", [".woff2", ".ttf", ".otf"])

	var models_set := _to_set(models_all)
	var music_set := _to_set(music_all)
	var amb_set := _to_set(amb_all)
	var voice_set := _to_set(voice_all)

	var props_by_base := {}
	for m: String in models_all:
		if m.begins_with("assets/models/props/"):
			var base := m.get_file().get_basename()
			props_by_base[base] = m

	var brk_left := _parse_breakable_left("res://src/world/breakable.gd")

	var core := {}
	for p: String in sfx_all + fonts_all + tex_all:
		core[p] = true
	for m: String in models_all:
		if m.begins_with("assets/models/weapons/") or m.begins_with("assets/models/pickups/") or m.begins_with("assets/models/enemies/"):
			core[m] = true

	var src_files := _list_files("res://src", [".gd", ".json", ".gdshader"])
	for rel: String in src_files:
		if rel in ["src/levels/ch2.gd", "src/levels/ch3.gd", "src/levels/ch4.gd", "src/levels/ch5.gd"]:
			continue
		if rel == "src/story/lines.json":
			continue
		if rel == "src/world/breakable.gd":
			# Only desk_phone is spawned unconditionally outside a prop ref;
			# wreck/* and broken/* variants follow whichever chapter owns props/<name>.
			if models_set.has("assets/models/props/desk_phone.glb"):
				_expand_model("assets/models/props/desk_phone.glb", models_set, brk_left, core)
			continue
		var text := FileAccess.get_file_as_string("res://" + rel)
		if rel == "src/main.gd":
			# Epilogue music and phone call only play at the end of chapter 5.
			text = text.replace("\"c_601\"", "").replace("\"epilogue\"", "")
		var is_ch1 := rel == "src/levels/ch1.gd"
		_scan_text(text, rel, is_ch1, models_set, music_set, amb_set, voice_set, props_by_base, brk_left, core)

	# Explicitly ensure ch1 music & voice lines stay in core_ch1.
	for m: String in ["assets/audio/music/ch1_calm.ogg", "assets/audio/music/ch1_fight.ogg", "assets/audio/music/title.ogg", "assets/audio/music/tally.ogg"]:
		if music_set.has(m):
			core[m] = true
	for v: String in voice_all:
		var fn := v.get_file()
		if fn.length() == 9 and fn[1] == "_" and fn[2] == "1":
			core[v] = true

	var chapters := {}
	for k in range(2, 6):
		var cid := "ch%d" % k
		var s := {}
		var script_path := "res://src/levels/%s.gd" % cid
		if FileAccess.file_exists(script_path):
			var text := FileAccess.get_file_as_string(script_path)
			_scan_text(text, "src/levels/%s.gd" % cid, true, models_set, music_set, amb_set, voice_set, props_by_base, brk_left, s)
			_scan_dynamic_props(text, models_all, models_set, brk_left, s)
		for m: String in ["assets/audio/music/%s_calm.ogg" % cid, "assets/audio/music/%s_fight.ogg" % cid]:
			if music_set.has(m):
				s[m] = true
		if k == 4 and music_set.has("assets/audio/music/boss_director.ogg"):
			s["assets/audio/music/boss_director.ogg"] = true
		if k == 5:
			for m: String in ["assets/audio/music/boss_final_1.ogg", "assets/audio/music/boss_final_2.ogg", "assets/audio/music/epilogue.ogg", "assets/audio/music/hold.ogg"]:
				if music_set.has(m):
					s[m] = true
			if voice_set.has("assets/audio/voice/c_601.wav"):
				s["assets/audio/voice/c_601.wav"] = true
		for v: String in voice_all:
			var fn := v.get_file()
			if fn.length() == 9 and fn[1] == "_" and fn[2] == str(k):
				s[v] = true
		chapters[cid] = _sorted_keys(s)

	var result := {"core_ch1": _sorted_keys(core)}
	for cid: String in LATE_CHAPTERS:
		result[cid] = chapters[cid]

	var global_out := out_path
	if out_path.begins_with("user://") or out_path.begins_with("res://"):
		global_out = ProjectSettings.globalize_path(out_path)
	var parent := global_out.get_base_dir()
	if parent != "":
		DirAccess.make_dir_recursive_absolute(parent)
	var f := FileAccess.open(global_out, FileAccess.WRITE)
	if f == null:
		push_error("chapter_deps: failed to write %s (%s)" % [global_out, error_string(FileAccess.get_open_error())])
		quit(1)
		return
	f.store_string(JSON.stringify(result, "  "))
	f.close()
	print("chapter_deps: wrote %s (core_ch1=%d, ch2=%d, ch3=%d, ch4=%d, ch5=%d)" % [
		global_out,
		(result["core_ch1"] as Array).size(),
		(result["ch2"] as Array).size(),
		(result["ch3"] as Array).size(),
		(result["ch4"] as Array).size(),
		(result["ch5"] as Array).size(),
	])
	quit(0)


func _list_files(root: String, exts: Array) -> Array[String]:
	var out: Array[String] = []
	_walk(root, exts, out)
	out.sort()
	return out


func _walk(dir_path: String, exts: Array, out: Array[String]) -> void:
	var da := DirAccess.open(dir_path)
	if da == null:
		return
	da.list_dir_begin()
	while true:
		var name := da.get_next()
		if name == "":
			break
		if name.begins_with("."):
			continue
		var full := dir_path.path_join(name)
		if da.current_is_dir():
			_walk(full, exts, out)
		else:
			for ext: String in exts:
				if name.ends_with(ext):
					out.append(full.trim_prefix("res://"))
					break
	da.list_dir_end()


func _to_set(items: Array[String]) -> Dictionary:
	var d := {}
	for x: String in items:
		d[x] = true
	return d


func _sorted_keys(d: Dictionary) -> Array[String]:
	var arr: Array[String] = []
	for k: String in d:
		arr.append(k)
	arr.sort()
	return arr


func _parse_breakable_left(path: String) -> Dictionary:
	var out := {}
	if not FileAccess.file_exists(path):
		return out
	var key_re := RegEx.new()
	key_re.compile("^\\s*\"([a-z0-9_]+)\":\\s*\\{")
	var ref_re := RegEx.new()
	ref_re.compile("\"(props|wreck)/([a-z0-9_]+)\"")
	var text := FileAccess.get_file_as_string(path)
	for line: String in text.split("\n"):
		var km := key_re.search(line)
		if km == null:
			continue
		var name := km.get_string(1)
		var list: Array[String] = []
		for rm: RegExMatch in ref_re.search_all(line):
			list.append("assets/models/%s/%s.glb" % [rm.get_string(1), rm.get_string(2)])
		if not list.is_empty():
			out[name] = list
	return out


func _expand_model(path: String, models_set: Dictionary, brk_left: Dictionary, dest: Dictionary) -> void:
	dest[path] = true
	if path.begins_with("assets/models/props/"):
		var name := path.get_file().get_basename()
		for b: String in ["assets/models/broken/%s.glb" % name, "assets/models/broken/%s_2.glb" % name]:
			if models_set.has(b):
				dest[b] = true
		for extra: String in brk_left.get(name, []):
			if models_set.has(extra):
				dest[extra] = true


func _scan_text(
	text: String,
	_rel: String,
	is_level: bool,
	models_set: Dictionary,
	music_set: Dictionary,
	amb_set: Dictionary,
	voice_set: Dictionary,
	props_by_base: Dictionary,
	brk_left: Dictionary,
	dest: Dictionary
) -> void:
	var rx := RegEx.new()

	# Explicit asset paths.
	rx.compile("assets/audio/music/([A-Za-z0-9_]+\\.ogg)")
	for m: RegExMatch in rx.search_all(text):
		var p := "assets/audio/music/" + m.get_string(1)
		if music_set.has(p):
			dest[p] = true

	rx.compile("assets/audio/amb/([A-Za-z0-9_]+\\.ogg)")
	for m: RegExMatch in rx.search_all(text):
		var p := "assets/audio/amb/" + m.get_string(1)
		if amb_set.has(p):
			dest[p] = true

	rx.compile("assets/audio/voice/([A-Za-z0-9_]+\\.wav)")
	for m: RegExMatch in rx.search_all(text):
		var p := "assets/audio/voice/" + m.get_string(1)
		if voice_set.has(p):
			dest[p] = true

	rx.compile("assets/models/([A-Za-z0-9_/]+\\.glb)")
	for m: RegExMatch in rx.search_all(text):
		var p := "assets/models/" + m.get_string(1)
		if models_set.has(p):
			_expand_model(p, models_set, brk_left, dest)

	# Music IDs via Sfx.music("id") or music_id = "id".
	rx.compile("(?:Sfx\\.music\\(|music_id\\s*:?=\\s*)\"([A-Za-z0-9_]+)\"")
	for m: RegExMatch in rx.search_all(text):
		var mid := m.get_string(1)
		for cand: String in [
			"assets/audio/music/%s.ogg" % mid,
			"assets/audio/music/%s_calm.ogg" % mid,
			"assets/audio/music/%s_fight.ogg" % mid,
		]:
			if music_set.has(cand):
				dest[cand] = true

	# Ambience IDs via ambience("id") or quoted ambience names inside level scripts.
	rx.compile("ambience\\(\\s*\"([A-Za-z0-9_]+)\"")
	for m: RegExMatch in rx.search_all(text):
		var p := "assets/audio/amb/%s.ogg" % m.get_string(1)
		if amb_set.has(p):
			dest[p] = true

	# Voice IDs like "m_101", "i_202", "d_401", "c_601".
	rx.compile("\\b([a-z]_\\d{3})\\b")
	for m: RegExMatch in rx.search_all(text):
		var p := "assets/audio/voice/%s.wav" % m.get_string(1)
		if voice_set.has(p):
			dest[p] = true

	# Model references relative to res://assets/models/ without .glb extension.
	rx.compile("\"((?:props|wreck|broken|enemies|weapons|pickups)/[A-Za-z0-9_]+)\"")
	for m: RegExMatch in rx.search_all(text):
		var p := "assets/models/%s.glb" % m.get_string(1)
		if models_set.has(p):
			_expand_model(p, models_set, brk_left, dest)

	# Level scripts pass prop basenames to prop(...) and ambience names to helpers.
	if is_level:
		rx.compile("\"([A-Za-z0-9_]+)\"")
		for m: RegExMatch in rx.search_all(text):
			var tok := m.get_string(1)
			if props_by_base.has(tok):
				_expand_model(props_by_base[tok], models_set, brk_left, dest)
			if tok in AMB_NAMES:
				var ap := "assets/audio/amb/%s.ogg" % tok
				if amb_set.has(ap):
					dest[ap] = true


func _scan_dynamic_props(text: String, models_all: Array[String], models_set: Dictionary, brk_left: Dictionary, dest: Dictionary) -> void:
	# Match format patterns like "car_%s_wreck".
	var fmt_re := RegEx.new()
	fmt_re.compile("\"([a-z0-9_]+)%[sd]([a-z0-9_]*)\"")
	for m: RegExMatch in fmt_re.search_all(text):
		var pre := m.get_string(1)
		var suf := m.get_string(2)
		if pre.length() < 3:
			continue
		for p: String in models_all:
			if p.begins_with("assets/models/props/"):
				var base := p.get_file().get_basename()
				if base.begins_with(pre) and base.ends_with(suf):
					_expand_model(p, models_set, brk_left, dest)

	# Match concatenated prefixes like "props/boardroom_table_" + ...
	var cat_re := RegEx.new()
	cat_re.compile("\"props/([a-z0-9_]+_)\"\\s*\\+")
	for m: RegExMatch in cat_re.search_all(text):
		var pre := m.get_string(1)
		for p: String in models_all:
			if p.begins_with("assets/models/props/"):
				var base := p.get_file().get_basename()
				if base.begins_with(pre):
					_expand_model(p, models_set, brk_left, dest)
