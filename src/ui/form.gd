class_name Form
extends Control
## A printed company form. Documents, and the tally at the end of a chapter.

var data := {}
var marks: Array = []  ## filled in as the tally counts up
var stamp_k := -1.0:
	set(v):
		if stamp_k != v:
			stamp_k = v
			queue_redraw()
var grade := ""
var pad := 64.0


static func make(d: Dictionary, wide := 760.0) -> Form:
	var f := Form.new()
	f.data = d
	f.custom_minimum_size = Vector2(wide, 200)
	return f


func _ready() -> void:
	custom_minimum_size.y = measure()
	size = custom_minimum_size
	pivot_offset = size * 0.5


func measure() -> float:
	var y := pad
	if data.form != "":
		y += 40
	if data.title != "":
		y += 66
	y += data.rows.size() * 46 + (18 if data.rows.size() > 0 else 0)
	if data.get("body", "") != "":
		y += Type.face(400, true).get_multiline_string_size(data.body, 0, size.x - pad * 2 if size.x > 100 else custom_minimum_size.x - pad * 2, 21).y + 30
	if data.get("stamp", "") != "":
		y += 96  # room for the word, so it never lands on a sentence
	return y + pad + float(data.get("extra", 0))


func refresh() -> void:
	queue_redraw()


func _draw() -> void:
	var w := size.x
	var h := size.y
	draw_rect(Rect2(14, 18, w, h), Color(0, 0, 0, 0.45))
	draw_rect(Rect2(0, 0, w, h), Color("efebe0"))
	# Paper is never quite clean.
	for i in 26:
		var r := fposmod(sin(i * 91.7) * 4375.3, 1.0)
		var q := fposmod(sin(i * 37.1) * 8231.7, 1.0)
		draw_line(Vector2(r * w, q * h), Vector2(r * w + 18, q * h + 3 * sin(i)), Color(0.4, 0.34, 0.2, 0.05), 1.0, true)
	var y := pad
	var ink := Type.INK
	var soft := Color("6b675e")
	if data.form != "":
		draw_string(Type.face(700, false, 2), Vector2(pad, y + 12), data.form, 0, -1, 17, Type.RED)
		draw_string(Type.face(600), Vector2(w - pad - 190, y + 12), "Red Ledger Mutual", HORIZONTAL_ALIGNMENT_RIGHT, 190, 17, soft)
		y += 26
		draw_rect(Rect2(pad, y, w - pad * 2, 3), Type.RED)
		y += 14
	if data.title != "":
		draw_string(Type.face(800), Vector2(pad, y + 42), data.title, 0, w - pad * 2, 40, ink)
		y += 66
	for r: Array in data.rows:
		draw_string(Type.face(500), Vector2(pad, y + 27), r[0], 0, -1, 19, soft)
		draw_string(Type.face(400, true), Vector2(pad + (w - pad * 2) * 0.36, y + 27), str(r[1]), 0, (w - pad * 2) * 0.64, 21, ink)
		draw_line(Vector2(pad, y + 40), Vector2(w - pad, y + 40), Color(0, 0, 0, 0.22), 1.5, true)
		y += 46
	if data.rows.size() > 0:
		y += 18
	if data.get("body", "") != "":
		draw_multiline_string(Type.face(400, true), Vector2(pad, y + 24), data.body, 0, w - pad * 2, 21, -1, ink)
	var word: String = data.get("stamp", "")
	if stamp_k >= 0.0:
		word = grade
	if word != "":
		var k := 1.0 if stamp_k < 0.0 else clampf(stamp_k, 0.0, 1.0)
		var sc := lerpf(2.4, 1.0, ease(k, 3.0))
		var f := Type.face(800, false, 4)
		var tw := f.get_string_size(word, 0, -1, 64).x
		draw_set_transform(Vector2(w - pad - tw * 0.5 - 20, h - 96), -0.13, Vector2.ONE * sc)
		var c := Color(0.83, 0.07, 0.12, 0.85 * k)
		if word in ["APPROVED"]:
			c = Color(0.07, 0.5, 0.23, 0.85 * k)
		draw_rect(Rect2(-tw * 0.5 - 24, -48, tw + 48, 84), c, false, 7.0)
		draw_string(f, Vector2(-tw * 0.5, 18), word, 0, -1, 64, c)
		draw_set_transform(Vector2.ZERO)
