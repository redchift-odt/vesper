extends Node3D
## Sitting by a fire. The eye comes down to the height of a log, the evening goes by a little faster, and one
## tale is told. F, Escape or a step: one gets up. Belongs to roulottes.gd, may serve other fires.

signal risen

const DOWN := 1.6                  # seconds to sit
const HOURS := 0.030               # hours that pass for each second spent here

var game
var eye := Camera3D.new()
var seat := Transform3D()
var from := Transform3D()
var fov := 75.0
var age := -1.0
var leaving := -1.0
var turn := Vector2.ZERO
var wish := Vector2.ZERO
var tale: Array = []               # its lines
var line := -1
var clock := 0.0
var sheet := CanvasLayer.new()
var words := Label.new()
var hint := Label.new()


func _init() -> void:
	eye.near = 0.05
	eye.far = 3000.0
	add_child(eye)
	sheet.layer = 3
	sheet.visible = false
	add_child(sheet)
	for l in [words, hint]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.75))
		l.add_theme_constant_override("shadow_offset_x", 0)
		l.add_theme_constant_override("shadow_offset_y", 2)
		l.add_theme_constant_override("shadow_outline_size", 9)
		sheet.add_child(l)


## place: where the eye rests, looking at the fire.
func sit(p_game, place: Transform3D, story: Array) -> void:
	game = p_game
	seat = place
	from = game.cam.global_transform
	fov = game.cam.fov
	tale = story
	line = -1
	clock = -2.4
	age = 0.0
	leaving = -1.0
	turn = Vector2.ZERO
	wish = Vector2.ZERO
	game.input_enabled = false
	game.player.vm.hide()
	game.hud.hide()
	game.plus.view = eye
	eye.fov = fov
	eye.global_transform = from
	eye.current = true
	var tall := float(get_viewport().get_visible_rect().size.y)
	for l in [words, hint]:
		l.add_theme_font_override("font", game.hud.serif)
		l.offset_left = tall * 0.22
		l.offset_right = -tall * 0.22
	words.add_theme_font_size_override("font_size", int(tall * 0.032))
	words.add_theme_color_override("font_color", Color(0.98, 0.93, 0.80))
	words.offset_top = -tall * 0.24
	words.offset_bottom = -tall * 0.10
	hint.add_theme_font_size_override("font_size", int(tall * 0.017))
	hint.add_theme_color_override("font_color", Color(0.98, 0.93, 0.80, 0.55))
	hint.text = "F  se lever"
	hint.offset_top = -tall * 0.055
	hint.offset_bottom = -tall * 0.02
	words.modulate.a = 0.0
	hint.modulate.a = 0.0
	sheet.visible = true


func sitting() -> bool:
	return age >= 0.0


func rise() -> void:
	if age >= 0.0 and leaving < 0.0:
		leaving = 0.0


func _unhandled_input(event: InputEvent) -> void:
	if age < 0.0:
		return
	if event is InputEventMouseMotion:
		wish = (wish - event.relative * 0.0016).clamp(Vector2(-1.25, -0.42), Vector2(1.25, 0.95))
		get_viewport().set_input_as_handled()
	elif event is InputEventKey and event.pressed and not event.echo and event.physical_keycode in [KEY_F, KEY_ESCAPE, KEY_SPACE, KEY_W, KEY_A, KEY_S, KEY_D]:
		if age > 0.8:
			rise()
		get_viewport().set_input_as_handled()


func _process(delta: float) -> void:
	if age < 0.0 or game == null:
		return
	age += delta
	if leaving >= 0.0:
		leaving += delta
	# A hunt or a wound calls: up at once.
	if game.hunting or game.player.state in ["down", "fainted"] or game.guide.danger():
		rise()
	var k := smoothstep(0.0, DOWN, age) * (1.0 - smoothstep(0.0, 0.9, leaving))
	turn = turn.lerp(wish, 1.0 - exp(-delta * 7.0))
	var here := seat
	here.basis = Basis(Vector3.UP, turn.x) * seat.basis * Basis(Vector3.RIGHT, turn.y)
	here.origin.y += 0.006 * sin(age * 1.4)
	eye.global_transform = from.interpolate_with(here, k)
	eye.fov = lerpf(fov, 62.0, k)
	if leaving > 0.95:
		over()
		return
	if leaving < 0.0 and age > DOWN:
		var light = game.world.light
		light.set_hour(light.hour + delta * HOURS)
		game.player.hp = minf(game.player.hp + delta * 3.0, game.player.max_hp)
	tell(delta)
	hint.modulate.a = k * smoothstep(3.0, 5.0, age)


## One line after the other, each as long as it takes to be read.
func tell(delta: float) -> void:
	clock += delta
	if line < 0:
		if clock > 0.0 and not tale.is_empty():
			line = 0
			clock = 0.0
			words.text = tale[0]
		return
	if line >= tale.size():
		return
	var lasts := 2.6 + words.text.length() * 0.062
	words.modulate.a = smoothstep(0.0, 0.9, clock) * (1.0 - smoothstep(lasts - 0.8, lasts, clock)) * (1.0 - smoothstep(0.0, 0.5, leaving))
	if clock > lasts + 0.5:
		line += 1
		clock = 0.0
		words.text = tale[line] if line < tale.size() else ""


## True once the whole tale has been heard.
func told() -> bool:
	return line >= tale.size()


func over() -> void:
	age = -1.0
	leaving = -1.0
	sheet.visible = false
	if game.plus.view == eye:
		game.plus.view = null
	game.cam.current = true
	game.player.vm.show()
	game.hud.show()
	game.set_playing(true)
	risen.emit()


func _exit_tree() -> void:
	if age >= 0.0 and game and is_instance_valid(game):
		over()
