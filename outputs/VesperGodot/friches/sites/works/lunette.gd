extends CanvasLayer
## The eyepiece of the great telescope (sites/coupole.gd): the mouse or the keys that walk turn it, F or Échap
## leaves it. Nothing of the world is moved: it is a painted sky (lunette.gdshader) with five things to find.

const MARKS := [Vector2(-1.95, 0.30), Vector2(1.75, -0.42), Vector2(0.75, 0.86), Vector2(-0.72, -0.88), Vector2(0.10, 0.05)]
const NAMES := ["La lune", "La Cerclée", "Les Deux Sœurs", "La Fougère", "Votre étoile"]
const WORDS := [
	"Des mers partout, et personne ne s’y est jamais noyé.",
	"Elle a gardé tous ses anneaux.",
	"L’une est bleue, l’autre dorée. Elles tournent ensemble depuis toujours.",
	"Un brouillard où naissent les étoiles. Sept, ce soir.",
	"Nuit 4 012. Celle-ci porte votre nom, vous qui regardez."]

var seen := {}                     # index -> true: what this pair of eyes has already found
var on_found := Callable()         # (index)
var on_leave := Callable()
var aim := Vector2(-0.55, 0.42)
var drift := Vector2.ZERO
var open := 0.0
var leaving := false
var focus := -1
var held := 0.0                    # seconds with the same thing in the middle
var sky := ColorRect.new()
var skin := ShaderMaterial.new()
var name_ := label(26, Color(0.98, 0.84, 0.56))
var words := label(17, Color(0.93, 0.92, 0.86))
var help := label(13, Color(0.72, 0.72, 0.66))


func label(size: int, color: Color) -> Label:
	var l := Label.new()
	var f := SystemFont.new()
	f.font_names = PackedStringArray(["Georgia", "Times New Roman"])
	l.add_theme_font_override("font", f)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.7))
	l.add_theme_constant_override("outline_size", 5)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _init() -> void:
	layer = 40
	skin.shader = load("res://friches/sites/works/lunette.gdshader")
	skin.set_shader_parameter("marks", PackedVector2Array(MARKS))
	sky.material = skin
	sky.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(sky)
	for q in [[name_, 566.0], [words, 602.0], [help, 686.0]]:
		q[0].position = Vector2(140, q[1])
		q[0].size = Vector2(1000, 30)
		q[0].modulate.a = 0.0
		add_child(q[0])


func _input(event: InputEvent) -> void:
	if leaving:
		return
	if event is InputEventMouseMotion:
		drift += Vector2(event.relative.x, -event.relative.y) * 0.00040
		get_viewport().set_input_as_handled()
	elif event is InputEventKey and event.pressed and not event.echo:
		if open > 0.6 and event.physical_keycode in [KEY_F, KEY_ESCAPE, KEY_SPACE, KEY_ENTER]:
			leave()
		get_viewport().set_input_as_handled()
	elif event is InputEventMouseButton:
		if open > 0.6 and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
			leave()
		get_viewport().set_input_as_handled()


func leave() -> void:
	leaving = true


func _process(delta: float) -> void:
	var size := get_viewport().get_visible_rect().size
	scale = size / Vector2(1280, 720)
	sky.size = Vector2(1280, 720)
	skin.set_shader_parameter("aspect", size.x / size.y)
	open = move_toward(open, 0.0 if leaving else 1.0, delta * (1.6 if leaving else 0.8))
	if leaving and open <= 0.0:
		if on_leave.is_valid():
			on_leave.call()
		queue_free()
		return
	var keys := Vector2(
		float(Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT)) - float(Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT)),
		float(Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP)) - float(Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN)))
	drift += keys * delta * 0.11
	# So long a tube is heavy: it follows the hand and stops late.
	aim += drift * minf(delta * 6.0, 1.0)
	drift *= exp(-delta * 5.0)
	aim = aim.clamp(Vector2(-2.5, -1.25), Vector2(2.4, 1.25))
	skin.set_shader_parameter("aim", aim)
	skin.set_shader_parameter("open", smoothstep(0.0, 1.0, open))
	var best := -1
	for i in MARKS.size():
		if aim.distance_to(MARKS[i]) < (0.30 if i == 0 else 0.20):
			best = i
	held = held + delta if best == focus and best >= 0 else 0.0
	focus = best
	var show_ := focus >= 0 and held > 0.7
	if show_ and name_.text != NAMES[focus]:
		name_.text = NAMES[focus]
		words.text = WORDS[focus]
	if show_ and not seen.has(focus):
		seen[focus] = true
		if on_found.is_valid():
			on_found.call(focus)
	for l in [name_, words]:
		l.modulate.a = move_toward(l.modulate.a, float(show_) * open, delta * 1.6)
	help.text = "Souris ou touches de marche : viser      F : quitter      %d sur %d" % [seen.size(), MARKS.size()]
	help.modulate.a = 0.85 * smoothstep(0.7, 1.0, open)
