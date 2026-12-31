extends CanvasLayer
## A few words over the view while a gesture goes on: the stopwatch of the velodrome, what the telescope shows.
## Drawn on a sheet of 1280 x 720 like the rest of the display (hud.gd), in its colours.

const CREAM := Color(0.96, 0.93, 0.84)
const GOLD := Color(0.98, 0.80, 0.44)
var title := make(17, CREAM)
var figure := make(30, GOLD)
var note := make(15, CREAM)
var left := 0.0                    # seconds before it fades; below zero: stays


func make(size: int, color: Color) -> Label:
	var l := Label.new()
	var f := SystemFont.new()
	f.font_names = PackedStringArray(["Georgia", "Times New Roman"])
	l.add_theme_font_override("font", f)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0.03, 0.05, 0.04, 0.55))
	l.add_theme_constant_override("outline_size", 5)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _init() -> void:
	layer = 3
	for l in [title, figure, note]:
		add_child(l)
	place_at(92.0)
	hide()


func place_at(y: float) -> void:
	for q in [[title, 0.0], [figure, 24.0], [note, 64.0]]:
		q[0].position = Vector2(290, y + q[1])
		q[0].size = Vector2(700, 40)


func write(a: String, b: String, c := "", seconds := -1.0) -> void:
	title.text = a
	figure.text = b
	note.text = c
	left = seconds
	for l in [title, figure, note]:
		l.modulate.a = 1.0
	show()


func _process(delta: float) -> void:
	scale = get_viewport().get_visible_rect().size / Vector2(1280, 720)
	if left < 0.0 or not visible:
		return
	left -= delta
	for l in [title, figure, note]:
		l.modulate.a = clampf(left / 0.8, 0.0, 1.0)
	if left <= 0.0:
		left = -1.0
		hide()
