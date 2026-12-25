class_name Type
## The house style: two typefaces, five colours.

const RED := Color("d9232e")
const PAPER := Color("f4f1ea")
const INK := Color("111214")
const GREY := Color("9a9ea3")
const GOLD := Color("f0c56a")

static var _f := {}


static func face(weight := 400, mono := false, track := 0) -> Font:
	var k := weight * 1000 + track * 2 + int(mono)  # asked for ten times a frame
	if not _f.has(k):
		var v := FontVariation.new()
		v.base_font = load("res://assets/fonts/%s.woff2" % ("DejaVuSansMono" if mono else "Inter"))
		if not mono:
			v.variation_opentype = {TextServerManager.get_primary_interface().name_to_tag("wght"): weight}
		v.spacing_glyph = track
		_f[k] = v
	return _f[k]


static func label(words: String, size: int, weight := 400, col := PAPER, mono := false) -> Label:
	var l := Label.new()
	l.text = words
	l.add_theme_font_override("font", face(weight, mono))
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l
