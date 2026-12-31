extends "res://friches/plus/ajout.gd"
## The camera, key P: time holds its breath, the eye leaves the hunter (16 m at most), the light is chosen,
## the picture is kept in Images/Les Friches. A beast well framed enters the notebook (carnet.gd).

const REACH := 16.0
const FRAMES := ["Plein cadre", "Cinéma", "Carte postale"]
const STYLES := ["Naturel", "Aquarelle", "Crayon", "Plaque ancienne", "Nuit bleue"]
const BLURS := ["Net partout", "Fond adouci", "Fond très flou"]
const SKIES := ["clair", "voile", "brume", "pluie", "orage"]
const ROWS := ["hour", "sky", "blur", "frame", "style"]

var on := false
var cam := Camera3D.new()
var lens := CameraAttributesPractical.new()
var bath := ColorRect.new()
var from := Vector3.ZERO
var yaw := 0.0
var pitch := 0.0
var fov := 60.0
var speed := Vector3.ZERO
var row := 0
var frame := 0
var style := 0
var blur := 0
var panel := true
var clean := false                     # nothing over the picture while it is taken
var flash := 0.0
var before := {}                       # hour and weather to give back
var note := ""
var note_left := 0.0


func setup() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	cam.near = 0.05
	cam.far = 3000.0
	cam.attributes = lens
	add_child(cam)
	var layer := CanvasLayer.new()
	layer.layer = 0                    # under the display
	add_child(layer)
	bath.set_anchors_preset(Control.PRESET_FULL_RECT)
	bath.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bath.material = ShaderMaterial.new()
	bath.material.shader = preload("res://friches/plus/rendu.gdshader")
	bath.hide()
	layer.add_child(bath)
	if game.auto.has("photo"):         # captures: photo=<style>,<frame>,<blur>
		var v := (String(game.auto.photo) + ",0,0,0").split(",")
		game.later(2.0, func():
			enter()
			style = int(v[0])
			frame = int(v[1])
			blur = int(v[2])
			panel = not game.auto.has("nopanel")
			settle())


func gestures() -> Array:
	return [["photo", ["P"], "Le temps retient son souffle : prendre une photo", not game.hunting and game.world.light.golden > 0.5 and game.guide.walked > 260.0, on]]


func input(event: InputEvent) -> bool:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_P and game.input_enabled:
		enter()
		return true
	return false


func enter() -> void:
	if on or game.player == null or game.player.state in ["down", "fainted"]:
		return
	on = true
	game.open_menu("plus_photo")
	game.capture_mouse(true)
	cam.global_transform = game.cam.global_transform
	from = cam.global_position
	yaw = cam.global_rotation.y
	pitch = cam.global_rotation.x
	fov = game.cam.fov
	speed = Vector3.ZERO
	panel = true
	game.player.vm.hide()
	var light = game.world.light
	before = {"hour": light.hour, "weather": light.weather, "cover": light.cover, "thick": light.thick, "rain": light.rain,
		"wind": light.wind, "wet": light.wet, "running": light.running, "next": light.next_change}
	light.running = false
	cam.current = true
	game.plus.view = cam
	settle()


func leave() -> void:
	on = false
	bath.hide()
	game.plus.view = null
	game.cam.current = true
	game.player.vm.show()
	var light = game.world.light
	for k in ["weather", "cover", "thick", "rain", "wind", "wet", "running"]:
		light.set(k, before[k])
	light.next_change = before.next
	light.set_hour(before.hour)
	game.close_menu()


## The settings reach the picture.
func settle() -> void:
	bath.visible = style > 0
	bath.material.set_shader_parameter("style", style)
	bath.material.set_shader_parameter("border", 0.0)
	lens.dof_blur_far_enabled = blur > 0
	lens.dof_blur_near_enabled = blur > 1
	lens.dof_blur_amount = [0.0, 0.06, 0.13][blur]


func always(real: float) -> void:
	flash = maxf(flash - real * 2.6, 0.0)
	note_left = maxf(note_left - real, 0.0)
	if not on:
		return
	var way := Vector3.ZERO
	if game.get_window().has_focus():
		way = Vector3(float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)),
			float(Input.is_physical_key_pressed(KEY_SPACE)) - float(Input.is_physical_key_pressed(KEY_CTRL)),
			float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W)))
	var turn := Basis.from_euler(Vector3(pitch, yaw, 0.0))
	speed = speed.lerp(turn * way.limit_length(1.0) * 6.0, 1.0 - exp(-real * 7.0))
	var at := cam.global_position
	var to := from + (at + speed * real - from).limit_length(REACH)
	to.y = maxf(to.y, maxf(game.world.terrain.height(to.x, to.z), game.world.water_at(to.x, to.z)) + 0.2)
	if at.distance_to(to) > 0.0005:
		var ray := PhysicsRayQueryParameters3D.create(at, to + (to - at).normalized() * 0.2, 1)
		if get_world_3d().direct_space_state.intersect_ray(ray).is_empty():
			cam.global_position = to
		else:
			speed = Vector3.ZERO
	cam.global_basis = turn
	cam.fov = lerpf(cam.fov, fov, 1.0 - exp(-real * 9.0))
	if blur > 0:                       # what stands in the middle stays sharp
		var ray := PhysicsRayQueryParameters3D.create(cam.global_position, cam.global_position - turn.z * 90.0, 0xffffffff)
		var hit := get_world_3d().direct_space_state.intersect_ray(ray)
		var far: float = 90.0 if hit.is_empty() else maxf(cam.global_position.distance_to(hit.position), 1.0)
		lens.dof_blur_far_distance = lerpf(lens.dof_blur_far_distance, far * 1.25 + 0.6, 1.0 - exp(-real * 5.0))
		lens.dof_blur_far_transition = far * 0.9 + 1.0
		lens.dof_blur_near_distance = lens.dof_blur_far_distance * 0.45
		lens.dof_blur_near_transition = lens.dof_blur_near_distance * 0.7


func menu_event(event: InputEvent) -> bool:
	if clean:
		return true
	if event is InputEventMouseMotion:
		var k: float = 0.0022 * game.progress.sensitivity * (cam.fov / 70.0)
		yaw -= event.relative.x * k
		pitch = clampf(pitch - event.relative.y * k, -1.5, 1.5)
	elif event is InputEventMouseButton and event.pressed:
		match event.button_index:
			MOUSE_BUTTON_LEFT:
				take()
			MOUSE_BUTTON_WHEEL_UP:
				fov = clampf(fov * 0.92, 12.0, 95.0)
			MOUSE_BUTTON_WHEEL_DOWN:
				fov = clampf(fov * 1.087, 12.0, 95.0)
	elif event is InputEventKey and event.pressed:
		match event.physical_keycode:
			KEY_UP:
				row = posmod(row - 1, ROWS.size())
			KEY_DOWN:
				row = posmod(row + 1, ROWS.size())
			KEY_LEFT:
				change(-1)
			KEY_RIGHT:
				change(1)
			KEY_ENTER, KEY_KP_ENTER:
				if not event.echo:
					take()
			KEY_H:
				if not event.echo:
					panel = not panel
			KEY_O:
				if not event.echo:
					DirAccess.make_dir_recursive_absolute(folder())
					OS.shell_open(folder())
			KEY_ESCAPE, KEY_P:
				if not event.echo:
					leave()
	return true


func change(side: int) -> void:
	var light = game.world.light
	match ROWS[row]:
		"hour":
			light.set_hour(light.hour + side * 0.25)
		"sky":
			light.set_weather(SKIES[posmod(SKIES.find(light.weather) + side, SKIES.size())], true)
		"blur":
			blur = posmod(blur + side, BLURS.size())
		"frame":
			frame = posmod(frame + side, FRAMES.size())
		"style":
			style = posmod(style + side, STYLES.size())
	settle()
	game.sfx("ui_move")


func value(key: String) -> Array:
	var light = game.world.light
	match key:
		"hour":
			return ["Heure", light.clock_text()]
		"sky":
			return ["Ciel", String(light.WEATHERS[light.weather].name).trim_prefix("Ciel ").capitalize()]
		"blur":
			return ["Mise au point", BLURS[blur]]
		"frame":
			return ["Cadre", FRAMES[frame]]
	return ["Rendu", STYLES[style]]


## Captures never write in the player's pictures.
func folder() -> String:
	if game.auto.has("shot"):
		return ProjectSettings.globalize_path("user://photos_essai")
	return OS.get_system_dir(OS.SYSTEM_DIR_PICTURES).path_join("Les Friches")


func take() -> void:
	if clean:
		return
	clean = true
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	clean = false
	flash = 1.0
	game.sfx("shutter")
	if frame == 1:                     # the black bands are not part of the picture
		var h := int(img.get_width() / 2.39)
		img = img.get_region(Rect2i(0, (img.get_height() - h) / 2, img.get_width(), h))
	DirAccess.make_dir_recursive_absolute(folder())
	var path := folder().path_join("friches_%s.png" % Time.get_datetime_string_from_system().replace(":", "-").replace("T", "_"))
	img.convert(Image.FORMAT_RGB8)
	var ok := img.save_png(path) == OK
	note = "Photo rangée dans Images / Les Friches" if ok else "La photo n’a pas pu être enregistrée"
	note_left = 4.0
	sitters(img)


# ---------------------------------------------------------------- the beasts in the frame

## Everything alive the notebook wants: [key, name, middle, height, moment].
func models() -> Array:
	var out := []
	for b in game.beasts:
		if not is_instance_valid(b) or b.state == "dead":
			continue
		var s: Dictionary = game.beast_species(b)
		var tall: float = 0.9 if game.is_small(b) else 3.4
		out.append(["b%d" % int(s.id), String(s.name), b.global_position + Vector3.UP * tall * 0.5, tall, b.state in ["attack", "combat"]])
	if "fauna" in game and game.fauna and game.fauna.has_method("sitters"):
		out.append_array(game.fauna.sitters(cam.global_position, 60.0))
	return out


## Stars of a portrait: large enough, near the middle, caught in action.
func judge(m: Array) -> int:
	var at: Vector3 = m[2]
	var far := cam.global_position.distance_to(at)
	if far > 90.0 or cam.is_position_behind(at) or not cam.is_position_in_frustum(at):
		return 0
	var ray := PhysicsRayQueryParameters3D.create(cam.global_position, at, 1)
	if not get_world_3d().direct_space_state.intersect_ray(ray).is_empty():
		return 0
	var size := float(m[3]) / (2.0 * far * tan(deg_to_rad(cam.fov * 0.5)))      # share of the height of the picture
	if size < 0.09:
		return 0
	var screen := get_viewport().get_visible_rect().size
	var off := (cam.unproject_position(at) / screen - Vector2(0.5, 0.5)).length()
	return 1 + int(size > 0.24 and off < 0.3) + int(m[4] and size > 0.18)


func sitters(img: Image) -> void:
	var shots: Dictionary = kept.get_or_add("shots", {})
	for m in models():
		var stars := judge(m)
		var had := int(shots.get(m[0], 0))
		if stars <= had:
			continue
		shots[m[0]] = stars
		game.progress.shards += 40 * (stars - had)
		var small: Image = img.duplicate()
		small.resize(480, int(480.0 * img.get_height() / img.get_width()), Image.INTERPOLATE_LANCZOS)
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("user://carnet"))
		small.save_webp(portrait_path(m[0]), true, 0.85)
		note = "%s entre au carnet  %s  +%d éclats" % [m[1], "★".repeat(stars), 40 * (stars - had)]
		note_left = 5.0
		var book = game.plus.find("carnet")
		if book:
			book.pictures.erase(m[0])
	game.progress.save()


func portrait_path(id: String) -> String:
	return "user://carnet/%s%s.webp" % ["essai_" if game.auto.has("shot") else "", id]


# ---------------------------------------------------------------- display

func holds() -> bool:
	return on


func draw_menu(hud) -> void:
	if frame == 1:
		var band := (720.0 - 1280.0 / 2.39) * 0.5
		hud.draw_rect(Rect2(0, 0, 1280, band), Color.BLACK)
		hud.draw_rect(Rect2(0, 720.0 - band, 1280, band), Color.BLACK)
	elif frame == 2:
		for r in [Rect2(0, 0, 1280, 34), Rect2(0, 610, 1280, 110), Rect2(0, 0, 34, 720), Rect2(1246, 0, 34, 720)]:
			hud.draw_rect(r, Color("f4efe2"))
		hud.text(game.zone_name(from), Vector2(48, 662), 30, hud.PEN, hud.serif)
		hud.text("Les Friches, %s" % game.world.light.clock_text(), Vector2(48, 690), 15, Color(hud.PEN, 0.6), hud.serif)
	if clean:
		return
	if flash > 0.0:
		hud.draw_rect(Rect2(0, 0, 1280, 720), Color(1, 1, 1, flash * flash * 0.8))
	if note_left > 0.0:
		hud.outlined(note, Vector2(240, 96), 17, Color(hud.GOLD, minf(note_left, 1.0)), hud.bold, HORIZONTAL_ALIGNMENT_CENTER, 800)
	if not panel:
		return
	var r := Rect2(28, 28, 268, 40 + ROWS.size() * 30 + 14)
	hud.plate(r, Color(0.04, 0.06, 0.05, 0.62), 10)
	hud.text("Photo", Vector2(44, 58), 21, hud.CREAM, hud.serif)
	for i in ROWS.size():
		var v := value(ROWS[i])
		var y := 92.0 + i * 30.0
		if i == row:
			hud.plate(Rect2(36, y - 20, 252, 28), Color(hud.GOLD, 0.16), 6)
		hud.text(v[0], Vector2(46, y), 13, hud.GOLD if i == row else hud.MUTED)
		hud.text(("‹ %s ›" if i == row else "%s") % v[1], Vector2(130, y), 13, hud.CREAM, hud.bold, HORIZONTAL_ALIGNMENT_RIGHT, 150)
	hud.plate(Rect2(268, 688, 744, 26), Color(0.04, 0.06, 0.05, 0.62), 8)
	hud.text("Clic photo · ZQSD Espace Ctrl bouger · molette zoom · ↑ ↓ ← → régler · H masquer · O dossier · Échap", Vector2(240, 706), 13, hud.CREAM, hud.font, HORIZONTAL_ALIGNMENT_CENTER, 800)
