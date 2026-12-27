class_name PackLoader
extends RefCounted
## Downloads and mounts on-demand chapter `.pck` packs for Web builds.

static var _manifest: Dictionary = {}
static var _manifest_loaded := false
static var _loaded: Dictionary = {}


static func ensure_chapter(host: Node, ch: int, step := Callable()) -> void:
	if not Game.is_web() or ch < 1 or host == null:
		return
	var base := _page_base_url()
	if not _manifest_loaded:
		var raw := await _download(host, base + "packs.json", 0, Callable())
		if not raw.is_empty():
			var parsed: Variant = JSON.parse_string(raw.get_string_from_utf8())
			if parsed is Dictionary:
				_manifest = parsed
			else:
				push_error("PackLoader: invalid packs.json")
		_manifest_loaded = true

	var need: Array[Dictionary] = []
	var total_size := 0
	for key: String in ["late_shared", "ch%d" % (ch + 1)]:
		if _loaded.has(key) or not _manifest.has(key):
			continue
		var entry: Variant = _manifest[key]
		if entry is Dictionary and entry.has("file"):
			var sz := maxi(int(entry.get("size", 0)), 1)
			need.append({"key": key, "file": String(entry["file"]), "size": sz})
			total_size += sz

	if need.is_empty():
		if step.is_valid():
			step.call(1.0)
		return

	var done_bytes := 0
	for item: Dictionary in need:
		var key: String = item["key"]
		var fname: String = item["file"]
		var sz: int = item["size"]
		var url := base + fname
		var progress_cb := func(got: int) -> void:
			if step.is_valid():
				var cur := clampf(float(done_bytes + mini(got, sz)) / float(maxi(total_size, 1)), 0.0, 1.0)
				step.call(cur)
		var data := await _download(host, url, sz, progress_cb)
		done_bytes += sz
		if data.is_empty():
			push_error("PackLoader: failed to download %s" % url)
			continue
		# Mount from Emscripten MEMFS (/tmp) so packs stay in RAM and do not bloat IndexedDB;
		# keep the file alive because Godot reads pack entries lazily after load_resource_pack().
		var mount_path := "/tmp/" + fname
		var f := FileAccess.open(mount_path, FileAccess.WRITE)
		if f == null:
			mount_path = "user://" + fname
			f = FileAccess.open(mount_path, FileAccess.WRITE)
		if f == null:
			push_error("PackLoader: could not open %s for writing (%s)" % [mount_path, error_string(FileAccess.get_open_error())])
			continue
		f.store_buffer(data)
		f.close()
		if not ProjectSettings.load_resource_pack(mount_path, true):
			push_error("PackLoader: load_resource_pack failed for %s" % mount_path)
			continue
		_loaded[key] = true

	if step.is_valid():
		step.call(1.0)


static func _page_base_url() -> String:
	var href := str(JavaScriptBridge.eval("window.location.href"))
	var q := href.find("?")
	if q != -1:
		href = href.substr(0, q)
	var h := href.find("#")
	if h != -1:
		href = href.substr(0, h)
	var slash := href.rfind("/")
	return href.substr(0, slash + 1) if slash != -1 else ""


static func _download(host: Node, url: String, expected_size: int, on_bytes: Callable) -> PackedByteArray:
	var req := HTTPRequest.new()
	req.process_mode = Node.PROCESS_MODE_ALWAYS
	req.use_threads = false
	var tree := host.get_tree()
	tree.root.add_child(req)
	var box := {"done": false, "result": HTTPRequest.RESULT_CANT_CONNECT, "code": 0, "body": PackedByteArray()}
	req.request_completed.connect(func(result: int, code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
		box["done"] = true
		box["result"] = result
		box["code"] = code
		box["body"] = body)
	var err := req.request(url)
	if err != OK:
		req.queue_free()
		push_error("PackLoader: HTTPRequest failed for %s (%s)" % [url, error_string(err)])
		return PackedByteArray()
	while not box["done"]:
		await tree.process_frame
		if on_bytes.is_valid() and expected_size > 0:
			on_bytes.call(req.get_downloaded_bytes())
	req.queue_free()
	if int(box["result"]) != HTTPRequest.RESULT_SUCCESS or int(box["code"]) < 200 or int(box["code"]) >= 300:
		push_error("PackLoader: HTTP %d (result=%d) for %s" % [int(box["code"]), int(box["result"]), url])
		return PackedByteArray()
	return box["body"]
