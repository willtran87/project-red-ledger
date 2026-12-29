class_name PackLoader
extends RefCounted
## Downloads and mounts on-demand chapter `.pck` packs for Web builds.

static var _manifest: Dictionary = {}
static var _manifest_loaded := false
static var _loaded: Dictionary = {}
static var _in_flight := false

const MANIFEST_TIMEOUT_SEC := 15.0
const PACK_TIMEOUT_SEC := 30.0


static func ensure_chapter(host: Node, ch: int, step := Callable()) -> bool:
	if not Game.is_web() or ch < 1:
		return true
	if host == null or not is_instance_valid(host) or host.get_tree() == null:
		push_error("PackLoader: invalid host node")
		return false
	if _in_flight:
		push_warning("PackLoader: pack load already in progress")
		return false
	_in_flight = true
	var ok := await _ensure_chapter_inner(host, ch, step)
	_in_flight = false
	return ok


static func _ensure_chapter_inner(host: Node, ch: int, step: Callable) -> bool:
	var base := _page_base_url()
	if not _manifest_loaded:
		var raw := await _download(host, base + "packs.json", 0, Callable(), MANIFEST_TIMEOUT_SEC)
		if raw.is_empty():
			push_error("PackLoader: failed to download packs.json")
			return false
		var parsed: Variant = JSON.parse_string(raw.get_string_from_utf8())
		if parsed is not Dictionary:
			push_error("PackLoader: invalid packs.json")
			return false
		_manifest = parsed
		_manifest_loaded = true

	var need: Array[Dictionary] = []
	var total_size := 0
	for key: String in ["late_shared", "ch%d" % (ch + 1)]:
		if _loaded.has(key) or not _manifest.has(key):
			continue
		var entry: Variant = _manifest[key]
		if entry is not Dictionary or not entry.has("file"):
			push_error("PackLoader: malformed manifest entry for %s" % key)
			return false
		var fname := _sanitize_pack_filename(String(entry["file"]))
		if fname.is_empty():
			push_error("PackLoader: rejected unsafe pack filename for %s" % key)
			return false
		var sz := maxi(int(entry.get("size", 0)), 1)
		need.append({"key": key, "file": fname, "size": sz})
		total_size += sz

	if need.is_empty():
		if step.is_valid():
			step.call(1.0)
		return true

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
		var data := await _download(host, url, sz, progress_cb, PACK_TIMEOUT_SEC)
		done_bytes += sz
		if data.is_empty():
			push_error("PackLoader: failed to download %s" % url)
			return false
		# Mount from Emscripten MEMFS (/tmp) so packs stay in RAM and do not bloat IndexedDB;
		# keep the file alive because Godot reads pack entries lazily after load_resource_pack().
		var mount_path := _write_pack_file(fname, data)
		if mount_path.is_empty():
			return false
		if not ProjectSettings.load_resource_pack(mount_path, true):
			push_error("PackLoader: load_resource_pack failed for %s" % mount_path)
			return false
		_loaded[key] = true

	if step.is_valid():
		step.call(1.0)
	return true


static func _sanitize_pack_filename(raw_name: String) -> String:
	var clean := raw_name.strip_edges().replace("\\", "/").get_file()
	if clean.is_empty() or clean == "." or clean == ".." or not clean.ends_with(".pck"):
		return ""
	return clean


static func _write_pack_file(fname: String, data: PackedByteArray) -> String:
	var safe_name := _sanitize_pack_filename(fname)
	if safe_name.is_empty():
		push_error("PackLoader: refused to write unsafe filename %s" % fname)
		return ""
	for candidate: String in ["/tmp/" + safe_name, "user://" + safe_name]:
		var f := FileAccess.open(candidate, FileAccess.WRITE)
		if f == null:
			continue
		f.store_buffer(data)
		var err := f.get_error()
		f.close()
		if err == OK:
			return candidate
		push_error("PackLoader: write error for %s (%s)" % [candidate, error_string(err)])
	push_error("PackLoader: could not write pack %s (%s)" % [safe_name, error_string(FileAccess.get_open_error())])
	return ""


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


static func _download(host: Node, url: String, expected_size: int, on_bytes: Callable, timeout_sec := PACK_TIMEOUT_SEC) -> PackedByteArray:
	if host == null or not is_instance_valid(host):
		return PackedByteArray()
	var tree := host.get_tree()
	if tree == null or tree.root == null:
		return PackedByteArray()
	var req := HTTPRequest.new()
	req.process_mode = Node.PROCESS_MODE_ALWAYS
	req.use_threads = false
	req.timeout = timeout_sec
	tree.root.add_child.call_deferred(req)
	while is_instance_valid(req) and not req.is_inside_tree():
		await tree.process_frame
	if not is_instance_valid(req):
		return PackedByteArray()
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
		if not is_instance_valid(req):
			return PackedByteArray()
		if on_bytes.is_valid() and expected_size > 0:
			on_bytes.call(req.get_downloaded_bytes())
	req.queue_free()
	if int(box["result"]) != HTTPRequest.RESULT_SUCCESS or int(box["code"]) < 200 or int(box["code"]) >= 300:
		push_error("PackLoader: HTTP %d (result=%d) for %s" % [int(box["code"]), int(box["result"]), url])
		return PackedByteArray()
	return box["body"]
