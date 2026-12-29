extends Node
## Regression checks for PackLoader sanitization, retryable manifest fetch, timeout config,
## and Main recovery from pack load failure.  godot --headless --path . res://test/pack_loader.tscn

var bad := 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	await get_tree().process_frame
	_same("accepts valid pack filename", PackLoader._sanitize_pack_filename("ch2.pck") == "ch2.pck")
	_same("strips POSIX path traversal", PackLoader._sanitize_pack_filename("../../etc/evil.pck") == "evil.pck")
	_same("strips Windows path traversal", PackLoader._sanitize_pack_filename("..\\..\\evil.pck") == "evil.pck")
	_same("rejects non-pck extension", PackLoader._sanitize_pack_filename("/etc/passwd") == "")
	_same("rejects dotdot", PackLoader._sanitize_pack_filename("..") == "")
	_same("rejects empty filename", PackLoader._sanitize_pack_filename("   ") == "")
	_same("HTTP timeouts configured", PackLoader.MANIFEST_TIMEOUT_SEC > 0.0 and PackLoader.PACK_TIMEOUT_SEC > 0.0)
	_same("refuses writing unsafe filename", PackLoader._write_pack_file("../escape.txt", PackedByteArray([1, 2, 3])) == "")

	# Failed manifest download must leave _manifest_loaded false so retries can re-fetch packs.json.
	PackLoader._manifest = {}
	PackLoader._manifest_loaded = false
	PackLoader._loaded = {}
	var failed_bytes: PackedByteArray = await PackLoader._download(self, "http://127.0.0.1:1/packs.json", 0, Callable(), 2.0)
	_same("failed download returns empty", failed_bytes.is_empty())
	_same("manifest remains unloaded after network failure", not PackLoader._manifest_loaded)

	# Malformed/unsafe manifest entry must fail cleanly and return false.
	PackLoader._manifest = {"ch2": {"file": "../not_a_pack.txt", "size": 16}}
	PackLoader._manifest_loaded = true
	var bad_entry_ok: bool = await PackLoader._ensure_chapter_inner(self, 1, Callable())
	_same("unsafe manifest entry fails pack load", not bad_entry_ok)
	PackLoader._manifest = {}
	PackLoader._manifest_loaded = false

	# Main._load_failed must clear busy and expose retry + title navigation instead of softlocking.
	var main := (load("res://src/main.tscn") as PackedScene).instantiate()
	add_child(main)
	await get_tree().process_frame
	main.busy = true
	main._load_failed(1)
	await get_tree().process_frame
	_same("busy reset to false on load failure", main.busy == false)
	_same("menu switches to load_failed screen", main.menu._screen == "load_failed")
	var labels: Array[String] = []
	for b in main.menu.find_children("*", "Button", true, false):
		labels.append((b as Button).text)
	_same("load_failed offers Try again and Leave to title", labels.has("Try again") and labels.has("Leave to title"))

	print("PACK_LOADER %s" % ("ok" if bad == 0 else "%d wrong" % bad))
	Mats.forget()
	get_tree().quit(bad)


func _same(what: String, ok: bool) -> void:
	print("%s  %s" % ["ok   " if ok else "WRONG", what])
	if not ok:
		bad += 1
