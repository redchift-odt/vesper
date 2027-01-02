extends Control
## First-person HUD and menus of Les Friches, drawn on the 1280x720 canvas. Menu input
## arrives through friches.gd; everything else is read from the game every frame.

const INK := Color(0.04, 0.06, 0.05, 0.78)
const INK_SOFT := Color(0.04, 0.06, 0.05, 0.5)
const LINE := Color(0.95, 0.9, 0.75, 0.16)
const CREAM := Color("f3ead2")
const MUTED := Color(0.74, 0.74, 0.66)
const GOLD := Color("e9c27a")
const LEAF := Color("9fd46c")
const SAP := Color("7fe3c4")
const BLOOD := Color("e2654f")
const HEALTH := Color("86d064")
const SKY := Color("8fc6e8")
const TONES := {"info": CREAM, "good": LEAF, "warn": GOLD, "danger": BLOOD}
const PAPER := Color("e2d6ba")
const PEN := Color("3a2d20")
const RUST := Color("9c3f22")
const SIDE := 930.0                  # left edge of the side panel of the map
const Village := preload("res://friches/village.gd")
const CENTER := Vector2(640, 360)

var game
var font := SystemFont.new()
var bold := SystemFont.new()
var serif := SystemFont.new()
var boxes := {}
var notes: Array = []
var numbers: Array = []
var hits: Array = []
var label_spots: Array = []            # x of the distances already written on the compass this frame
var label_frame := -1
var banner := {}
var fade := 0.0
var index := 0
const TABS := 100                    # hotspots from this number on are the tabs of a menu
var page := 0
var hot: Array = []
var confirm := false
var show_help := false
var scroll := 0
var spoken := 0.0                    # letters already said in a conversation
var land := {}                       # name of the region just entered
var view_at := Vector2.ZERO          # centre of the map view, metres
var view_zoom := 0.55                # canvas pixels per metre
var view_set := false
var dragging := false
var clock := 0.0
var cast: Texture2D
var map_tex: Texture2D
var vignette: Texture2D
var veil: Texture2D                # horizontal band fading out at the top and bottom
var hurt_flash := 0.0
var last_hp := -1.0
var hp_ghost := 0.0                 # slow trailing health, shows the last wound
var hurt_dir := Vector3.ZERO


func setup(owner) -> void:
	game = owner
	font.font_names = PackedStringArray(["Segoe UI", "Arial"])
	font.font_weight = 500
	bold.font_names = PackedStringArray(["Segoe UI", "Arial"])
	bold.font_weight = 700
	serif.font_names = PackedStringArray(["Georgia", "Times New Roman"])
	for f in [font, bold, serif]:
		f.oversampling = 1.5
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	process_mode = PROCESS_MODE_ALWAYS
	var img := Image.load_from_file(ProjectSettings.globalize_path("res://cast.png"))
	if img:
		cast = ImageTexture.create_from_image(img)
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 0))
	g.set_color(1, Color(1, 1, 1, 1))
	g.set_offset(0, 0.58)
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.5)
	gt.fill_to = Vector2(1.08, 1.08)
	gt.width = 256
	gt.height = 144
	vignette = gt
	var vg := Gradient.new()
	vg.offsets = PackedFloat32Array([0.0, 0.25, 0.5, 0.75, 1.0])
	vg.colors = PackedColorArray([Color(1, 1, 1, 0), Color(1, 1, 1, 0.6), Color(1, 1, 1, 1), Color(1, 1, 1, 0.6), Color(1, 1, 1, 0)])
	var vt := GradientTexture2D.new()
	vt.gradient = vg
	vt.fill_from = Vector2(0, 0)
	vt.fill_to = Vector2(0, 1)
	vt.width = 4
	vt.height = 256
	veil = vt
	var drawn := Image.load_from_file(ProjectSettings.globalize_path("res://friches/atlas/map.jpg"))
	if drawn:
		drawn.generate_mipmaps()
		map_tex = ImageTexture.create_from_image(drawn)


func notify(text: String, tone := "info") -> void:
	notes.append({"text": text, "tone": tone, "age": 0.0})
	if notes.size() > 5:
		notes.pop_front()


func show_banner(text: String, sub := "", tone := "good") -> void:
	banner = {"text": text, "sub": sub, "tone": tone, "age": 0.0}


## Large, slow title when a new region is entered.
func show_region(text: String, sub: String) -> void:
	land = {"text": text, "sub": sub, "age": 0.0}


func damage_number(at: Vector3, amount: int, weak: bool) -> void:
	numbers.append({"at": at + Vector3(randf_range(-0.25, 0.25), 0.2, randf_range(-0.25, 0.25)), "amount": amount, "weak": weak, "age": 0.0})
	if numbers.size() > 24:
		numbers.pop_front()
	hits.append({"weak": weak, "age": 0.0})
	if hits.size() > 4:
		hits.pop_front()


func _process(delta: float) -> void:
	var real := delta / maxf(Engine.time_scale, 0.001) if not get_tree().paused else delta
	clock += real
	for list in [notes, numbers, hits]:
		for n in list:
			n.age += real
	notes = notes.filter(func(n): return n.age < 4.6)
	numbers = numbers.filter(func(d): return d.age < 1.0)
	hits = hits.filter(func(h): return h.age < 0.2)
	if not banner.is_empty() and land.is_empty():      # one title at a time
		banner.age += real
		if banner.age > 3.8:
			banner = {}
	if not land.is_empty():
		land.age += real
		if land.age > 5.5:
			land = {}
	spoken += real * 48.0
	if game.menu != "map":
		view_set = false
	var p = game.player
	if p:
		if last_hp >= 0.0 and p.hp < last_hp - 0.5:
			hurt_flash = minf(1.0, hurt_flash + 0.35 + (last_hp - p.hp) / maxf(p.max_hp, 1.0) * 2.0)
			hurt_dir = pv("last_hurt_from", Vector3.ZERO)
		last_hp = p.hp
	hurt_flash = move_toward(hurt_flash, 0.0, real * 1.4)
	if p and hurt_flash < 0.35:
		hp_ghost = move_toward(hp_ghost, clampf(p.hp / maxf(p.max_hp, 1.0), 0.0, 1.0), real * 0.35)
	queue_redraw()


# ---------------------------------------------------------------- drawing helpers

func pv(name: String, default):
	var p = game.player
	if p and name in p:
		var v = p.get(name)
		return default if v == null else v
	return default


func plate(r: Rect2, color := INK, radius := 9, border := Color(0, 0, 0, 0)) -> void:
	var key := "%s|%d|%s" % [color.to_html(), radius, border.to_html()]
	if not boxes.has(key):
		var sb := StyleBoxFlat.new()
		sb.bg_color = color
		sb.set_corner_radius_all(radius)
		if border.a > 0.0:
			sb.border_color = border
			sb.set_border_width_all(1)
		sb.anti_aliasing = true
		boxes[key] = sb
	draw_style_box(boxes[key], r)


func text(s: String, pos: Vector2, size: int, color := CREAM, f: Font = null, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0) -> void:
	draw_string(f if f else font, pos, s, align, width, size, color)


func outlined(s: String, pos: Vector2, size: int, color: Color, f: Font = null, align := HORIZONTAL_ALIGNMENT_CENTER, width := 240.0) -> void:
	var use: Font = f if f else bold
	draw_string_outline(use, pos, s, align, width, size, 5, Color(0, 0, 0, color.a * 0.7))
	draw_string(use, pos, s, align, width, size, color)


func bar(r: Rect2, fraction: float, color: Color, back := Color(0, 0, 0, 0.5)) -> void:
	draw_rect(r, back)
	draw_rect(Rect2(r.position, Vector2(r.size.x * clampf(fraction, 0.0, 1.0), r.size.y)), color)


func diamond(center: Vector2, radius: float, color: Color, filled := true) -> void:
	var pts := PackedVector2Array([center + Vector2(0, -radius), center + Vector2(radius, 0), center + Vector2(0, radius), center + Vector2(-radius, 0)])
	if filled:
		draw_colored_polygon(pts, color)
	else:
		pts.append(pts[0])
		draw_polyline(pts, color, 1.5, true)


func keycap(r: Rect2, key: String, color := GOLD) -> void:
	plate(r, Color(color, 0.2), 4, Color(color, 0.8))
	text(key, Vector2(r.position.x, r.position.y + r.size.y * 0.5 + 5), 13, color, bold, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)


func hotspot(r: Rect2, i: int) -> void:
	hot.append([r, i])


func clock_text(seconds: float) -> String:
	var s := int(seconds)
	return "%02d:%02d" % [s / 60, s % 60]


func cast_rect(i: int) -> Rect2:
	var cell := cast.get_size() / Vector2(5, 2)
	return Rect2(Vector2(i % 5, i / 5) * cell, cell).grow(-3.0)


## Portrait of a Vesper hero from cast.png, cropped to the shape of dest; "head" tightens on the face.
func portrait(i: int, dest: Rect2, head := false, tint := Color.WHITE) -> void:
	if cast == null:
		draw_rect(dest, Color(0.2, 0.25, 0.2))
		return
	var src := cast_rect(i)
	var ratio := dest.size.x / dest.size.y
	var part := Vector2(src.size.x, src.size.x / ratio)
	if part.y > src.size.y:
		part = Vector2(src.size.y * ratio, src.size.y)
	if head:
		part *= 0.78
	src = Rect2(src.position + Vector2((src.size.x - part.x) * 0.5, (src.size.y - part.y) * (0.12 if head else 0.2)), part)
	draw_texture_rect_region(cast, dest, src, tint)


func heading(v: Vector3) -> float:
	return atan2(v.x, -v.z)


func cam_heading() -> float:
	return heading(-game.cam.global_basis.z)


# ---------------------------------------------------------------- frame

func _draw() -> void:
	hot.clear()
	var menu: String = game.menu
	if menu == "title":
		draw_title()
	elif menu == "heroes":
		draw_rack(true)
	elif game.plus.holds():
		game.plus.draw(self)
	else:
		var playing: bool = not game.cinematic and game.player != null and menu in ["", "talk"]
		if playing:
			draw_damage()
			if menu == "":
				draw_boss_bars()
			draw_numbers()
			if menu == "":
				draw_crosshair()
				draw_prompt()
			draw_sky_dial()
			draw_errands()
			if menu == "":               # nothing but the voice while someone speaks
				draw_compass()
				draw_target()
				draw_quest()
				draw_goal()
				draw_gesture()
				draw_vitals()
				draw_weapon()
				draw_quick()
				game.plus.draw(self)
		draw_notes()
		draw_banner()
		# The name of the beast faces the hunter: the name of the country steps aside.
		if menu != "talk" and (not game.spotted or not is_instance_valid(game.target)):
			draw_land()
	if fade > 0.001:
		draw_rect(Rect2(0, 0, 1280, 720), Color(0, 0, 0, fade))
	if game.plus.of_menu():
		game.plus.of_menu().draw_menu(self)
	match menu:
		"board":
			draw_board()
		"forge":
			draw_forge()
		"chest":
			draw_chest()
		"rack":
			draw_rack()
		"results":
			draw_results()
		"relic":
			draw_relic()
		"vespers":
			draw_vespers()
		"pause":
			draw_pause()
		"map":
			draw_big_map()
		"talk":
			draw_talk()
		"rest":
			draw_rest()
		"kitchen":
			draw_kitchen()
		"herbs":
			draw_herbs()
		"library":
			draw_library()
	if show_help:
		draw_help()


func draw_title() -> void:
	# Soft dark veil: strongest behind the title and along the bottom line.
	draw_texture_rect(vignette, Rect2(0, 0, 1280, 720), false, Color(0.02, 0.04, 0.03, 0.7))
	draw_texture_rect(veil, Rect2(0, 150, 1280, 400), false, Color(0.03, 0.05, 0.04, 0.62))
	draw_texture_rect(veil, Rect2(0, 610, 1280, 130), false, Color(0.03, 0.05, 0.04, 0.7))
	text("VESPER", Vector2(0, 268), 16, GOLD, bold, HORIZONTAL_ALIGNMENT_CENTER, 1280)
	text("les friches TESST", Vector2(0, 352), 78, CREAM, serif, HORIZONTAL_ALIGNMENT_CENTER, 1280)
	text("Chasses à la première personne dans le pays englouti", Vector2(0, 392), 20, Color(CREAM, 0.9), font, HORIZONTAL_ALIGNMENT_CENTER, 1280)
	var pulse := 0.9 + 0.1 * sin(clock * 2.4)
	if game.anew:
		outlined("Repartir du premier jour ?", Vector2(0, 470), 21, CREAM, bold, HORIZONTAL_ALIGNMENT_CENTER, 1280)
		outlined("La partie actuelle sera mise de côté, pas effacée.", Vector2(0, 502), 15, Color(CREAM, 0.9), font, HORIZONTAL_ALIGNMENT_CENTER, 1280)
		outlined("N  oui     Échap  non", Vector2(0, 536), 16, Color(CREAM, pulse), bold, HORIZONTAL_ALIGNMENT_CENTER, 1280)
	else:
		var begun: bool = game.progress.seen_intro
		outlined("Entrée  ·  Choisir son personnage", Vector2(0, 470), 21, Color(CREAM, pulse), bold, HORIZONTAL_ALIGNMENT_CENTER, 1280)
		if begun:
			outlined("N  ·  nouvelle partie", Vector2(0, 504), 15, Color(CREAM, 0.85), font, HORIZONTAL_ALIGNMENT_CENTER, 1280)
	text("F1  commandes     F7  qualité graphique     F11  plein écran     Échap  quitter", Vector2(0, 680), 14, Color(CREAM, 0.9), font, HORIZONTAL_ALIGNMENT_CENTER, 1280)


func draw_damage() -> void:
	var p = game.player
	var low: float = 1.0 - clampf(p.hp / maxf(p.max_hp, 1.0) / 0.3, 0.0, 1.0)
	var a: float = maxf(hurt_flash * 0.75, low * (0.35 + 0.2 * sin(clock * 6.0)))
	if a > 0.01:
		draw_texture_rect(vignette, Rect2(0, 0, 1280, 720), false, Color(0.75, 0.08, 0.04, a))
	if hurt_flash > 0.05 and hurt_dir != Vector3.ZERO:
		var to: Vector3 = hurt_dir - game.cam.global_position
		var ang := wrapf(heading(to) - cam_heading(), -PI, PI) - PI * 0.5
		draw_arc(CENTER, 92.0, ang - 0.35, ang + 0.35, 16, Color(BLOOD, hurt_flash), 5.0, true)


func draw_crosshair() -> void:
	if pv("draws_reticle", false):
		return
	var aiming: bool = pv("aiming", false)
	var gap := 4.0 if aiming else 7.0
	var length := 6.0 if aiming else 8.0
	var col := Color(CREAM, 0.92)
	var hit_target: Dictionary = game.ray_beasts(game.cam.global_position, game.cam.global_position - game.cam.global_basis.z * 120.0)
	if not hit_target.is_empty():
		col = Color(BLOOD, 0.95)
	for d in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)]:
		draw_line(CENTER + d * gap, CENTER + d * (gap + length), Color(0, 0, 0, 0.55), 4.0)
		draw_line(CENTER + d * gap, CENTER + d * (gap + length), col, 2.0)
	draw_circle(CENTER, 1.6, col)
	for h in hits:
		var t: float = h.age / 0.2
		var c := Color(GOLD if h.weak else CREAM, 1.0 - t)
		var r0 := 9.0 + 3.0 * t
		for d in [Vector2(1, 1), Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
			var n: Vector2 = d.normalized()
			draw_line(CENTER + n * r0, CENTER + n * (r0 + (8.0 if h.weak else 6.0)), c, 2.5 if h.weak else 2.0)
	var reload: float = pv("reload_progress", -1.0)
	if reload >= 0.0:
		draw_arc(CENTER, 22.0, -PI * 0.5, -PI * 0.5 + TAU * reload, 32, Color(GOLD, 0.9), 3.0, true)
		outlined("Rechargement", CENTER + Vector2(-80, 46), 12, Color(GOLD, 0.9), bold, HORIZONTAL_ALIGNMENT_CENTER, 160)


func draw_prompt() -> void:
	var p: String = game.prompt
	if p == "":
		return
	var w := bold.get_string_size(p, HORIZONTAL_ALIGNMENT_LEFT, -1, 17).x + 36
	var x := 640.0 - w * 0.5
	keycap(Rect2(x, 436, 26, 26), "F")
	shade(p, Vector2(x + 36, 455), 17, CREAM)


func draw_numbers() -> void:
	var cam: Camera3D = game.cam
	var ratio := Vector2(1280, 720) / get_viewport().get_visible_rect().size
	for d in numbers:
		if cam.is_position_behind(d.at):
			continue
		var p := cam.unproject_position(d.at) * ratio
		var t: float = d.age / 1.0
		var alpha := 1.0 - smoothstep(0.55, 1.0, t)
		var size := 22 if d.weak else 16
		var pop := 1.0 + 0.45 * (1.0 - smoothstep(0.0, 0.12, t))
		outlined(str(d.amount), p + Vector2(-60, -30 * t), int(size * pop), Color(GOLD if d.weak else CREAM, alpha), bold, HORIZONTAL_ALIGNMENT_CENTER, 120)


# ---------------------------------------------------------------- compass and target

func compass_x(bearing: float) -> float:
	return 640.0 + wrapf(bearing - cam_heading(), -PI, PI) / (PI * 0.5) * 250.0


func compass_marker(at: Vector3, color: Color, kind: String, label := "") -> void:
	var here: Vector3 = game.cam.global_position
	var x := compass_x(heading(at - here))
	if absf(x - 640.0) > 250.0:
		x = clampf(x, 392.0, 888.0)
		color.a *= 0.55
	var c := Vector2(x, 30)
	match kind:
		"beast":
			diamond(c, 7.0, color)
		"camp":
			draw_colored_polygon(PackedVector2Array([c + Vector2(0, -7), c + Vector2(7, 6), c + Vector2(-7, 6)]), color)
		"zone":
			draw_arc(c, 6.0, 0, TAU, 16, color, 2.0, true)
		_:
			draw_circle(c, 3.5, color)
	if label != "":
		if label_frame != Engine.get_process_frames():
			label_frame = Engine.get_process_frames()
			label_spots.clear()
		var y := 58.0
		if label_spots.any(func(s: float) -> bool: return absf(s - x) < 46.0):      # two goals the same way
			if absf(x - 640.0) < 80.0:
				return
			y = 71.0
		label_spots.append(x)
		outlined(label, Vector2(x - 40, y), 11, Color(color, color.a * 0.95), bold, HORIZONTAL_ALIGNMENT_CENTER, 80)


func draw_compass() -> void:
	var names := {0: "N", 45: "NE", 90: "E", 135: "SE", 180: "S", 225: "SO", 270: "O", 315: "NO"}
	for deg in range(0, 360, 15):
		var x := compass_x(deg_to_rad(deg))
		if absf(x - 640.0) > 240.0:
			continue
		var fade_edge := 1.0 - smoothstep(170.0, 240.0, absf(x - 640.0))
		if names.has(deg):
			var main: bool = deg % 90 == 0
			shade(names[deg], Vector2(x - 20, 36), 15 if main else 11, Color(GOLD if deg == 0 else CREAM, fade_edge * (1.0 if main else 0.75)), bold, HORIZONTAL_ALIGNMENT_CENTER, 40)
		else:
			draw_line(Vector2(x, 26), Vector2(x, 33), Color(0.02, 0.03, 0.02, 0.3 * fade_edge), 3.0)
			draw_line(Vector2(x, 26), Vector2(x, 33), Color(CREAM, 0.7 * fade_edge), 1.2)
	draw_line(Vector2(640, 12), Vector2(640, 18), GOLD, 2.0)
	var here: Vector3 = game.cam.global_position
	var shelter: String = game.journey.shelter(here)
	var camp: Vector3 = game.journey.arrival(shelter).at
	var t = game.target
	if Vector2(here.x, here.z).distance_to(Vector2(camp.x, camp.z)) > 45.0:
		# The shelter keeps quiet when its label would sit under the one of the hunt.
		var goal: Vector3 = camp
		if t and is_instance_valid(t):
			goal = t.global_position if game.spotted else game.zone_center(game.quest.get("zone", "plaza"))
		var apart := absf(clampf(compass_x(heading(goal - here)), 392.0, 888.0) - clampf(compass_x(heading(camp - here)), 392.0, 888.0))
		var crowded: bool = goal != camp and apart < 60.0
		compass_marker(camp, Color(GOLD, 0.9), "camp", "" if crowded else metres(here.distance_to(camp)))
	if t and is_instance_valid(t):
		if game.spotted and t.state != "dead":
			compass_marker(t.global_position, BLOOD, "beast", "%d m" % int(here.distance_to(t.global_position)))
		elif not game.spotted:
			var zone: String = game.quest.get("zone", "")
			if zone != "":
				var goal: Vector3 = game.zone_center(zone)
				compass_marker(goal, Color(LEAF, 0.9), "zone", metres(here.distance_to(goal)))
	if "vistas" in game.world:
		for v in game.world.vistas:
			if not (String(v.name) in game.progress.vistas_found) and here.distance_to(v.at) < 160.0:
				compass_marker(v.at, Color(SKY, 0.8), "vista")
	shade(game.zone_name(here), Vector2(390, 74), 12, Color(CREAM, 0.85), serif, HORIZONTAL_ALIGNMENT_CENTER, 500)


func metres(d: float) -> String:
	return "%d m" % (int(d / 5.0) * 5) if d < 1000.0 else "%.1f km" % (d / 1000.0)


## Sun or moon on its course, with the hour, in the corner.
func draw_sky_dial() -> void:
	var light = game.world.light
	if not "hour" in light:
		return
	var c := Vector2(58, 52)
	draw_arc(c, 22.0, PI, TAU, 32, Color(0.03, 0.05, 0.04, 0.4), 4.0, true)
	draw_arc(c, 22.0, PI, TAU, 32, Color(CREAM, 0.55), 1.3, true)
	var by_night: bool = light.night > 0.5
	var along: float = clampf((light.hour - light.RISE) / (light.FALL - light.RISE), 0.0, 1.0)
	if by_night:
		along = clampf(fposmod(light.hour - light.FALL, 24.0) / (24.0 - light.FALL + light.RISE), 0.0, 1.0)
	var at := c + Vector2.from_angle(PI + PI * along) * 22.0
	draw_circle(at, 7.0, Color(0.03, 0.05, 0.04, 0.45), true, -1.0, true)
	if by_night:
		draw_circle(at, 5.0, Color("dfe6f2"), true, -1.0, true)
		draw_circle(at + Vector2(2.4, -1.2), 4.2, Color(0.12, 0.15, 0.2), true, -1.0, true)
	else:
		draw_circle(at, 5.0, Color("ffdf9a"), true, -1.0, true)
	shade(light.clock_text(), Vector2(88, 46), 14, CREAM)
	shade(light.WEATHERS[light.weather].name, Vector2(88, 62), 12, Color(CREAM, 0.8), font)


## What was promised to the inhabitants, when no hunt takes the place.
func draw_errands() -> void:
	if not game.quest.is_empty():
		return
	var y := 38.0 if game.guide.goal().is_empty() else 88.0
	for e in game.errands():
		if game.progress.errands.get(e.id, {}).get("state", "") != "open":
			continue
		var t := Village.tally(e, game.progress)
		var ready: bool = t[0] >= t[1]
		shade(e.title, Vector2(950, y), 15, Color("ffdf9a"), serif, HORIZONTAL_ALIGNMENT_RIGHT, 300)
		shade("Prêt à rapporter" if ready else t[2], Vector2(850, y + 18), 12, LEAF if ready else Color(CREAM, 0.85), font, HORIZONTAL_ALIGNMENT_RIGHT, 400)
		y += 46.0
		if y > 140.0:
			return


func condition(b) -> Array:
	var f: float = b.hp / maxf(b.max_hp, 1.0)
	if b.state == "dead":
		return ["Vaincu", LEAF]
	if f > 0.66:
		return ["Vigoureux", CREAM]
	if f > 0.33:
		return ["Blessé", GOLD]
	if f > 0.15:
		return ["Épuisé", BLOOD]
	return ["À l’agonie", BLOOD]


# Use the animated hit volumes so the gauge follows flight, falls and burrowing.
func boss_anchor(b, cam: Camera3D) -> Vector2:
	var volumes: Array = b.hitboxes()
	if volumes.is_empty():
		return Vector2.INF
	var origin: Vector3 = b.global_position
	if cam.global_position.distance_squared_to(origin) > 100.0 * 100.0:
		return Vector2.INF
	var top := -INF
	var focus := Vector3.ZERO
	for h in volumes:
		top = maxf(top, h.center.y + h.radius)
		focus += h.center
	focus /= volumes.size()
	if cam.is_position_behind(focus):
		return Vector2.INF
	var ratio := Vector2(1280, 720) / get_viewport().get_visible_rect().size
	var center := cam.unproject_position(focus) * ratio
	if not Rect2(0, 0, 1280, 720).has_point(center):
		return Vector2.INF
	# A pillar can obscure the torso while the head or a wing is still in view.
	var space := cam.get_world_3d().direct_space_state
	var ray := PhysicsRayQueryParameters3D.create(cam.global_position, focus, 1)
	if not space.intersect_ray(ray).is_empty():
		var visible_part := false
		for h in volumes:
			if not cam.is_position_in_frustum(h.center):
				continue
			ray.to = h.center
			if space.intersect_ray(ray).is_empty():
				visible_part = true
				break
		if not visible_part:
			return Vector2.INF
	var peak := Vector3(focus.x, top, focus.z)
	var y := (cam.unproject_position(peak) * ratio).y - 19.0
	var ceiling := 192.0 if game.spotted and absf(center.x - 640) < 370 else 100.0
	return Vector2(clampf(center.x, 106, 1174), maxf(ceiling, y)).round()


func draw_boss_bars() -> void:
	var taken: Array[Rect2] = []
	for b in game.beasts:
		if not is_instance_valid(b) or b.state == "dead" or b.hp <= 0 or game.is_small(b):
			continue
		var p := boss_anchor(b, game.cam)
		if not p.is_finite():
			continue
		var r := Rect2(p - Vector2(100, 26), Vector2(200, 36))
		for other in taken:
			if r.intersects(other):
				r.position.y = other.end.y + 4
		taken.append(r)
		var hp := clampf(float(b.hp) / maxf(1.0, b.max_hp), 0.0, 1.0)
		var hue := BLOOD if b.enraged or hp <= 0.25 else GOLD
		plate(r, Color("0d1715e6"), 6, Color(hue, 0.55))
		text(String(game.beast_species(b).name), r.position + Vector2(9, 17), 13, CREAM, bold, HORIZONTAL_ALIGNMENT_LEFT, 139)
		text("%d %%" % ceili(100 * hp), r.position + Vector2(144, 17), 12, hue, bold, HORIZONTAL_ALIGNMENT_RIGHT, 47)
		var fill := Rect2(r.position + Vector2(9, 23), Vector2(182, 6))
		bar(fill, hp, hue, Color("4a4741"))
		for i in range(1, 4):
			draw_rect(Rect2(fill.position + Vector2(roundf(fill.size.x * i / 4.0), 0), Vector2(2, 6)), INK)


func draw_target() -> void:
	var b = game.target
	if b == null or not is_instance_valid(b) or not game.spotted:
		return
	var sp: Dictionary = game.beast_species(b)
	var title := String(sp.get("name", "?"))
	shade(title, Vector2(340, 112), 24, CREAM, serif, HORIZONTAL_ALIGNMENT_CENTER, 600)
	var half := serif.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 24).x * 0.5 + 16
	for side in [-1.0, 1.0]:
		for k in 8:
			draw_line(Vector2(640 + side * (half + k * 12), 104), Vector2(640 + side * (half + (k + 1) * 12), 104), Color(CREAM, 0.6 * (1.0 - k / 8.0)), 1.2)
	var cond := condition(b)
	var tags := []
	if b.enraged and b.state != "dead":
		tags.append(["RAGE", BLOOD])
	if b.limping and b.state != "dead":
		tags.append(["BOITE", GOLD])
	if b.state == "sleep":
		tags.append(["DORT", SAP])
	if b.state == "topple":
		tags.append(["À TERRE", LEAF])
	if b.state == "flee":
		tags.append(["FUIT", GOLD])
	# One centred line: title · condition · states, each in its own colour.
	var bits := [[String(sp.get("title", "")), Color(CREAM, 0.8), font], [cond[0], cond[1], bold]]
	for tag in tags:
		bits.append([tag[0], tag[1], bold])
	var total := -18.0
	for bit in bits:
		total += bit[2].get_string_size(bit[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x + 18.0
	var x := 640.0 - total * 0.5
	for k in bits.size():
		var bit: Array = bits[k]
		shade(bit[0], Vector2(x, 132), 13, bit[1], bit[2])
		x += bit[2].get_string_size(bit[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x + 18.0
		if k < bits.size() - 1:
			diamond(Vector2(x - 9, 127), 2.5, Color(CREAM, 0.6))
	if b.has_method("parts_status"):
		var parts: Array = b.parts_status()
		var line := ""
		for p in parts:
			line += ("✓ " if p.broken else "· ") + String(p.label) + "    "
		shade(line.strip_edges(), Vector2(340, 152), 12, Color(CREAM, 0.75), font, HORIZONTAL_ALIGNMENT_CENTER, 600)


## The thread (guide.gd): what to do next, where the hunt is written once it has begun.
func draw_goal() -> void:
	var g: Dictionary = game.guide.goal()
	if g.is_empty():
		return
	var x := 950.0
	shade("Prochain but", Vector2(x, 34), 12, Color(GOLD, 0.95), bold, HORIZONTAL_ALIGNMENT_RIGHT, 300)
	shade(g.text, Vector2(x - 60, 55), 15, CREAM, serif, HORIZONTAL_ALIGNMENT_RIGHT, 360)
	if g.at.is_finite():
		var far: float = game.here().distance_to(g.at)
		if far > 5.0:
			compass_marker(g.at, Color(LEAF, 0.95), "zone", metres(far))


## A gesture worth trying now: its keys, its use. Slides in, leaves as soon as it has been done.
func draw_gesture() -> void:
	var g: Dictionary = game.guide.now
	if g.is_empty():
		return
	var a: float = smoothstep(0.0, 0.35, g.age) * (1.0 - smoothstep(0.0, 0.5, g.out))
	var learned: bool = game.guide.has(g.id)
	var wide := bold.get_string_size(g.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
	var caps := 0.0
	for k: String in g.keys:
		caps += maxf(28.0, bold.get_string_size(k, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x + 18.0) + 6.0
	var w := caps + wide + 44.0
	var r := Rect2(640.0 - w * 0.5, 524.0 + 8.0 * (1.0 - a), w, 42.0)
	plate(r, Color(0.04, 0.06, 0.05, 0.62 * a), 10, Color(LEAF if learned else GOLD, 0.45 * a))
	var x := r.position.x + 18.0
	for k: String in g.keys:
		var kw := maxf(28.0, bold.get_string_size(k, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x + 18.0)
		keycap(Rect2(x, r.position.y + 8.0, kw, 26.0), k, Color(LEAF if learned else GOLD, a))
		x += kw + 6.0
	text(g.text, Vector2(x + 6.0, r.position.y + 27.0), 16, Color(LEAF if learned else CREAM, a), bold)


func draw_quest() -> void:
	var q: Dictionary = game.quest
	if q.is_empty():
		return
	var x := 950.0
	var w := 300.0
	shade(q.title, Vector2(x, 38), 17, Color("ffdf9a"), serif, HORIZONTAL_ALIGNMENT_RIGHT, w)
	shade("Chasser : " + game.species_name(int(q.species)), Vector2(x, 58), 13, CREAM, font, HORIZONTAL_ALIGNMENT_RIGHT, w)
	var left: float = maxf(0.0, float(q.limit) - game.hunt_time)
	shade(clock_text(left), Vector2(x, 80), 13, Color(CREAM, 0.8) if left > 300 else BLOOD, bold, HORIZONTAL_ALIGNMENT_RIGHT, w)
	for i in 3:
		var c := Vector2(1194 - i * 16, 75)
		diamond(c, 6.5, Color(0.02, 0.03, 0.02, 0.4))
		diamond(c, 5.0, BLOOD if i < game.faints else CREAM, i < game.faints)
	if game.end_timer > 0.0:
		shade("Dépeçage · %d s" % int(game.end_timer), Vector2(x, 102), 14, LEAF, bold, HORIZONTAL_ALIGNMENT_RIGHT, w)


# ---------------------------------------------------------------- vitals, weapon, items

## Text with a soft shadow instead of a plate, for everything shown while playing.
func shade(s: String, pos: Vector2, size: int, color := CREAM, f: Font = null, align := HORIZONTAL_ALIGNMENT_LEFT, width := -1.0) -> void:
	var use: Font = f if f else bold
	draw_string_outline(use, pos + Vector2(0, 1), s, align, width, size, 8, Color(0.03, 0.05, 0.04, color.a * 0.22))
	draw_string_outline(use, pos, s, align, width, size, 4, Color(0.03, 0.05, 0.04, color.a * 0.55))
	draw_string(use, pos, s, align, width, size, color)


func slim_bar(r: Rect2, fraction: float, color: Color) -> void:
	draw_rect(r.grow(1.0), Color(0.02, 0.03, 0.02, 0.45))
	draw_rect(Rect2(r.position, Vector2(r.size.x * clampf(fraction, 0.0, 1.0), r.size.y)), color)


## Round gauge used by the techniques and the ultimate: key in the middle, ring around it.
func dial(c: Vector2, radius: float, key: String, fraction: float, color: Color, label := "") -> void:
	var ready := fraction >= 1.0
	draw_circle(c, radius, Color(0.03, 0.05, 0.04, 0.42), true, -1.0, true)
	draw_arc(c, radius, 0.0, TAU, 48, Color(CREAM, 0.22), 1.5, true)
	if fraction > 0.0:
		draw_arc(c, radius, -PI * 0.5, -PI * 0.5 + TAU * minf(fraction, 1.0), 48, color if ready else Color(color, 0.6), 3.0, true)
	var shown := label if label != "" else key
	var size := int(radius * (0.95 if label == "" else 0.72))
	shade(shown, Vector2(c.x - radius, c.y + size * 0.36), size, color if ready else Color(CREAM, 0.85), bold, HORIZONTAL_ALIGNMENT_CENTER, radius * 2.0)


func draw_vitals() -> void:
	var p = game.player
	var cls: Dictionary = game.class_data()
	var col: Color = cls.get("color", GOLD)
	var pr := Rect2(30, 632, 52, 58)
	draw_rect(pr.grow(2.0), Color(0.02, 0.03, 0.02, 0.5))
	portrait(int(cls.get("portrait", 0)), pr, true)
	draw_rect(Rect2(pr.position.x - 2, pr.end.y + 2, pr.size.x + 4, 2), col)
	var x := 96.0
	var title := String(cls.get("name", "CHASSEUR"))
	shade(title, Vector2(x, 648), 15, CREAM)
	var max_hp: float = maxf(p.max_hp, 1.0)
	var frac: float = clampf(p.hp / max_hp, 0.0, 1.0)
	hp_ghost = maxf(hp_ghost, frac)
	var hb := Rect2(x, 658, 250, 7)
	slim_bar(hb, hp_ghost, Color(BLOOD, 0.8))
	var pulse := (0.5 + 0.5 * sin(clock * 8.0)) if frac < 0.3 else 0.0
	draw_rect(Rect2(hb.position, Vector2(hb.size.x * frac, hb.size.y)), Color("dfe6c8").lerp(BLOOD, pulse))
	shade("%d" % roundi(p.hp), Vector2(x, 688), 18, CREAM)
	var nw := bold.get_string_size("%d" % roundi(p.hp), HORIZONTAL_ALIGNMENT_LEFT, -1, 18).x
	shade("/ %d" % roundi(max_hp), Vector2(x + nw + 6, 688), 12, Color(CREAM, 0.7), font)
	var dash_max: int = pv("dash_max", 0)
	var dashes: int = pv("dash_charges", 0)
	for i in dash_max:
		var c := Vector2(hb.end.x - 6 - (dash_max - 1 - i) * 16, 682)
		diamond(c, 6.5, Color(0.02, 0.03, 0.02, 0.4))
		diamond(c, 5.0, CREAM if i < dashes else Color(CREAM, 0.5), i < dashes)
	var grapple: float = pv("grapple_cooldown", -1.0)
	if grapple >= 0.0:
		var gx := hb.end.x - 20 - dash_max * 16
		shade("G", Vector2(gx - 14, 688), 14, CREAM if grapple <= 0.0 else Color(CREAM, 0.35))
	var state := ""
	if pv("climbing", false):
		state = "Escalade"
	elif pv("gliding", false):
		state = "Vol plané"
	elif pv("swimming", false):
		state = "Nage"
	if game.progress.meal_left > 0.0:
		shade("%s · %d min" % [game.progress.dish(game.progress.meal).get("name", ""), ceili(game.progress.meal_left / 60.0)], Vector2(30, 618), 12, Color("ffdf9a"), font)
	if state != "":
		shade(state, Vector2(x + bold.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x + 12, 648), 12, Color(SAP, 0.95))


func draw_weapon() -> void:
	var cls: Dictionary = game.class_data()
	var cds: Array = pv("cooldowns", [0.0, 0.0])
	var cdm: Array = pv("cooldown_max", [1.0, 1.0])
	var keys := ["A", "E"]
	for i in 2:
		var cd: float = float(cds[i]) if i < cds.size() else 0.0
		var cm: float = maxf(float(cdm[i]) if i < cdm.size() else 1.0, 0.01)
		dial(Vector2(602 + i * 52, 664), 20.0, keys[i], 1.0 - clampf(cd / cm, 0.0, 1.0), SAP, "%d" % ceili(cd) if cd > 0.0 else "")
	var ult: float = clampf(float(pv("ultimate", 0.0)), 0.0, 100.0)
	var uc := Vector2(714, 661)
	dial(uc, 25.0, "F", ult / 100.0, GOLD, "" if ult >= 100.0 else "%d" % int(ult))
	if ult >= 100.0:
		draw_arc(uc, 30.0 + 1.5 * sin(clock * 5.0), 0, TAU, 48, Color(GOLD, 0.45), 2.0, true)
	var right := 1250.0
	shade(String(cls.get("weapon", "")), Vector2(right - 160, 640), 13, Color(CREAM, 0.85), serif, HORIZONTAL_ALIGNMENT_RIGHT, 160)
	var mag := "/ %d" % int(pv("magazine", 0))
	var mw := font.get_string_size(mag, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
	var low: bool = float(pv("ammo", 0)) <= maxf(1.0, float(pv("magazine", 0)) * 0.25)
	shade(mag, Vector2(right - mw, 686), 16, Color(CREAM, 0.7), font)
	shade(str(int(pv("ammo", 0))), Vector2(right - mw - 128, 686), 44, BLOOD if low else CREAM, bold, HORIZONTAL_ALIGNMENT_RIGHT, 120)


func draw_quick() -> void:
	var items: Array = game.progress.QUICK
	var selected: String = pv("quick_item", "")
	var step := 58.0
	var x0 := 400.0
	for i in items.size():
		var id: String = items[i]
		var count := int(game.bag.get(id, 0))
		var sel := id == selected
		var c := Vector2(x0 + i * step, 664)
		var a := (1.0 if sel else 0.75) * (1.0 if count > 0 else 0.35)
		draw_circle(c, 18.0, Color(0.03, 0.05, 0.04, 0.42 if sel else 0.28), true, -1.0, true)
		if sel:
			draw_arc(c, 18.0, 0.0, TAU, 40, Color(GOLD, 0.9), 2.0, true)
		draw_item(id, c, Color(1, 1, 1, a))
		shade(str(i + 1), Vector2(c.x - 26, c.y - 10), 10, Color(CREAM, 0.6))
		shade(str(count), Vector2(c.x + 8, c.y + 19), 13, Color(CREAM, a))


## Small drawn icons: a phial, a tall flask, a copper bomb with its fuse.
func draw_item(id: String, c: Vector2, tint: Color) -> void:
	var glass := Color(CREAM, 0.9 * tint.a)
	match id:
		"potion", "grande_potion":
			var big := id == "grande_potion"
			var liquid := Color(Color("a9c96a") if not big else Color("7fd3b8"), tint.a)
			var h := 9.0 if big else 6.0
			var w := 6.0
			var pts := PackedVector2Array([c + Vector2(-2, -9), c + Vector2(2, -9), c + Vector2(2, -h + 3), c + Vector2(w, 0), c + Vector2(w, 7), c + Vector2(3, 10), c + Vector2(-3, 10), c + Vector2(-w, 7), c + Vector2(-w, 0), c + Vector2(-2, -h + 3)])
			draw_colored_polygon(PackedVector2Array([c + Vector2(-w, 1), c + Vector2(w, 1), c + Vector2(w, 7), c + Vector2(3, 10), c + Vector2(-3, 10), c + Vector2(-w, 7)]), liquid)
			pts.append(pts[0])
			draw_polyline(pts, glass, 1.4, true)
			draw_line(c + Vector2(-3.5, -10), c + Vector2(3.5, -10), glass, 2.5, true)
		_:
			draw_circle(c + Vector2(-1, 2), 7.0, Color(Color("b9794a"), tint.a), true, -1.0, true)
			draw_arc(c + Vector2(-1, 2), 7.0, 0, TAU, 28, glass, 1.4, true)
			draw_polyline(PackedVector2Array([c + Vector2(3, -4), c + Vector2(6, -8), c + Vector2(9, -8)]), glass, 1.6, true)
			draw_circle(c + Vector2(9.5, -8), 1.8, Color(GOLD, tint.a))


func draw_notes() -> void:
	var y := 176.0 if land.is_empty() else 300.0
	for n in notes:
		var a := minf(1.0, n.age * 5.0) * (1.0 - smoothstep(3.8, 4.6, n.age))
		var w := bold.get_string_size(n.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x + 120
		var c: Color = TONES.get(n.tone, CREAM)
		shade(n.text, Vector2(640 - w * 0.5, y + 20), 16, Color(c, a), bold, HORIZONTAL_ALIGNMENT_CENTER, w)
		y += 32


func draw_banner() -> void:
	if banner.is_empty():
		return
	if not land.is_empty():
		return
	var t: float = banner.age
	var a := minf(1.0, t * 3.0) * (1.0 - smoothstep(3.0, 3.8, t))
	var c: Color = TONES.get(banner.tone, CREAM)
	shade(banner.text, Vector2(0, 262), 48, Color(c, a), serif, HORIZONTAL_ALIGNMENT_CENTER, 1280)
	var span := 260.0 * smoothstep(0.0, 0.7, t)
	for side in [-1.0, 1.0]:
		for k in 10:
			draw_line(Vector2(640 + side * span * k / 10.0, 280), Vector2(640 + side * span * (k + 1) / 10.0, 280), Color(c, 0.8 * a * (1.0 - k / 10.0)), 1.5)
	if banner.sub != "":
		shade(banner.sub, Vector2(0, 306), 17, Color(CREAM, a), font, HORIZONTAL_ALIGNMENT_CENTER, 1280)


func draw_land() -> void:
	if land.is_empty():
		return
	var t: float = land.age
	var a := smoothstep(0.0, 1.0, t) * (1.0 - smoothstep(4.2, 5.5, t))
	var name := String(land.text).to_upper()
	# Letters drift apart as the name settles.
	var gap := 6.0 + 3.0 * smoothstep(0.0, 5.0, t)
	var total := -gap
	for ch in name:
		total += serif.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, 46).x + gap
	var x := 640.0 - total * 0.5
	for ch in name:
		shade(ch, Vector2(x, 214), 46, Color(CREAM, a), serif)
		x += serif.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, 46).x + gap
	shade(String(land.sub), Vector2(0, 246), 18, Color("ffdf9a", a), serif, HORIZONTAL_ALIGNMENT_CENTER, 1280)


# ---------------------------------------------------------------- map

func on_map(p: Vector2) -> Vector2:
	return Vector2(SIDE * 0.5, 360) + (p - view_at) * view_zoom


## Village and outposts, in the order of the list beside the map.
func outposts() -> Array:
	var out := []
	var j = game.journey
	if not j.ready():
		return out
	var home: String = j.home_at(game.here())
	for p in j.atlas.plan.places:
		if p.kind in ["village", "outpost"]:
			out.append({"key": p.key, "name": p.name, "region": j.region_label(p.key), "at": p.at, "open": p.kind == "village" or j.found(p.key), "here": p.key == home})
	return out


## Wheel and drag on the map. Returns true when the event has been used.
func map_input(event: InputEvent) -> bool:
	if event is InputEventMouseButton:
		var at := get_local_mouse_position()
		if event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN] and event.pressed:
			var before := view_at + (at - Vector2(SIDE * 0.5, 360)) / view_zoom
			view_zoom = clampf(view_zoom * (1.18 if event.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / 1.18), 0.36, 2.2)
			view_at = before - (at - Vector2(SIDE * 0.5, 360)) / view_zoom
			keep_view()
			return true
		if event.button_index == MOUSE_BUTTON_LEFT:
			if event.pressed and at.x < SIDE and pick(at) < 0:
				dragging = true
				return true
			dragging = dragging and event.pressed
	if event is InputEventMouseMotion and dragging:
		view_at -= event.relative / view_zoom / (get_viewport().get_visible_rect().size.x / 1280.0) if get_viewport().get_visible_rect().size.x > 0.0 else Vector2.ZERO
		keep_view()
		return true
	return false


func keep_view() -> void:
	var half: float = game.journey.atlas.HALF
	# The edge of the sheet never comes inside the frame.
	var room := (Vector2.ONE * half - Vector2(SIDE * 0.5, 360) / view_zoom).max(Vector2.ZERO)
	view_at = view_at.clamp(-room, room)


func pen_text(s: String, pos: Vector2, size: int, color := PEN, f: Font = null, align := HORIZONTAL_ALIGNMENT_CENTER, width := 220.0) -> void:
	var use: Font = f if f else serif
	draw_string_outline(use, pos, s, align, width, size, 5, Color(PAPER, 0.75 * color.a))
	draw_string(use, pos, s, align, width, size, color)


func map_icon(kind: String, c: Vector2, color: Color, k := 1.0) -> void:
	match kind:
		"village":
			for off in [Vector2(-8, 1), Vector2(8, 2), Vector2(0, -3)]:
				var o: Vector2 = c + off * k
				draw_colored_polygon(PackedVector2Array([o + Vector2(-6, 7) * k, o + Vector2(-6, 0) * k, o + Vector2(0, -6) * k, o + Vector2(6, 0) * k, o + Vector2(6, 7) * k]), PAPER)
				draw_polyline(PackedVector2Array([o + Vector2(-6, 7) * k, o + Vector2(-6, 0) * k, o + Vector2(0, -6) * k, o + Vector2(6, 0) * k, o + Vector2(6, 7) * k, o + Vector2(-6, 7) * k]), color, 1.6, true)
		"outpost":
			var tent := PackedVector2Array([c + Vector2(-9, 7) * k, c + Vector2(0, -8) * k, c + Vector2(9, 7) * k])
			draw_colored_polygon(tent, PAPER)
			tent.append(tent[0])
			draw_polyline(tent, color, 1.8, true)
			draw_line(c + Vector2(0, -8) * k, c + Vector2(0, 7) * k, color, 1.4, true)
		"arena":
			draw_circle(c, 7.0 * k, Color(PAPER, 0.8), true, -1.0, true)
			for a in 3:
				var x := (a - 1) * 4.0
				draw_line(c + Vector2(x + 2.0, -7) * k, c + Vector2(x - 2.0, 7) * k, color, 1.8, true)
		"landmark":
			diamond(c, 9.0 * k, PAPER)
			diamond(c, 8.0 * k, color, false)
			diamond(c, 3.0 * k, color)
		"vista":
			draw_polyline(PackedVector2Array([c + Vector2(-8, 5) * k, c + Vector2(-2, -5) * k, c + Vector2(2, 1) * k, c + Vector2(4, -2) * k, c + Vector2(9, 5) * k]), color, 1.6, true)
		_:
			draw_circle(c, 4.5 * k, PAPER, true, -1.0, true)
			draw_arc(c, 4.5 * k, 0, TAU, 20, color, 1.6, true)


func draw_big_map() -> void:
	var j = game.journey
	draw_rect(Rect2(0, 0, 1280, 720), PAPER)
	if not j.ready():
		return
	var me: Vector3 = game.here()
	if not view_set:
		view_set = true
		view_at = Vector2(me.x, me.z)
		keep_view()
		var known: Array = outposts()
		for i in known.size():
			if known[i].here:
				index = i
	if j.fog_dirty:
		j.paint_fog()
	var half: float = j.atlas.HALF
	var sheet := Rect2(on_map(Vector2(-half, -half)), Vector2.ONE * half * 2.0 * view_zoom)
	if map_tex:
		draw_texture_rect(map_tex, sheet, false)
	draw_texture_rect(j.fog, sheet, false, Color(1, 1, 1, 0.965))
	draw_rect(sheet, Color(PEN, 0.5), false, 1.5)
	var all: bool = "survey" in game.progress.perks
	# Regions, in wide letters.
	for r in j.atlas.plan.regions:
		if not (r.key in game.progress.regions_found) and not all:
			continue
		var c := on_map(r.at + Vector2(0, -r.reach * 0.62))
		pen_text(" ".join(String(r.name).to_upper().split("")), c + Vector2(-220, 0), 17, Color(PEN, 0.72), serif, HORIZONTAL_ALIGNMENT_CENTER, 440)
	# Where the hunt is.
	var t = game.target
	if t and is_instance_valid(t) and t.state != "dead":
		var pulse := 1.0 + 0.15 * sin(clock * 4.0)
		if game.spotted:
			var bp := on_map(Vector2(t.global_position.x, t.global_position.z))
			draw_circle(bp, 11.0 * pulse, Color(RUST, 0.25), true, -1.0, true)
			diamond(bp, 7.0, RUST)
		else:
			var zp: Vector3 = game.zone_center(game.quest.get("zone", "plaza"))
			var z := on_map(Vector2(zp.x, zp.z))
			for k in 14:
				draw_arc(z, 30.0 * pulse, TAU * k / 14.0, TAU * (k + 0.6) / 14.0, 6, RUST, 2.5, true)
			pen_text(game.zone_label(game.quest.get("zone", "")), z + Vector2(-110, 50), 14, RUST, bold)
	# Places. A name that would cover another one goes above its icon, or to its side.
	var list: Array = outposts()
	var written: Array[Rect2] = []
	for p in j.atlas.plan.places:
		var c := on_map(p.at)
		if c.x > SIDE + 40.0 or c.x < -40.0 or c.y < -40.0 or c.y > 760.0:
			continue
		if not j.found(p.key) and p.key != "refuge":
			if all or (j.known(p.at) and p.kind != "arena"):
				pen_text("?", c + Vector2(-20, 6), 17, Color(PEN, 0.6), serif, HORIZONTAL_ALIGNMENT_CENTER, 40)
			continue
		var chosen := false
		for i in list.size():
			if list[i].key == p.key:
				chosen = i == index
				hotspot(Rect2(c - Vector2(16, 16), Vector2(32, 32)), i)
		if chosen:
			draw_circle(c, 18.0, Color(GOLD, 0.45), true, -1.0, true)
		map_icon(p.kind, c, RUST if chosen else PEN, 1.15)
		if view_zoom > 0.42 or p.kind in ["village", "outpost", "landmark"]:
			var long := serif.get_string_size(p.name, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x
			for base: Vector2 in [Vector2(-long * 0.5, 26), Vector2(-long * 0.5, -15), Vector2(16, 5), Vector2(-long - 16, 5)]:
				var place := Rect2(c + base + Vector2(-3, -12), Vector2(long + 6, 16))
				if written.any(func(o: Rect2): return o.intersects(place)) and base.x > -long - 16:
					continue
				written.append(place)
				pen_text(p.name, c + base, 13, RUST if chosen else PEN, serif, HORIZONTAL_ALIGNMENT_LEFT, -1)
				break
	for z in game.world.ZONES:
		if z.key != "camp" and view_zoom > 0.9 and j.known(z.center):
			pen_text(z.name, on_map(z.center) + Vector2(-110, 4), 13, Color(PEN, 0.85), serif)
	for v in game.world.vistas:
		if String(v.name) in game.progress.vistas_found:
			map_icon("vista", on_map(Vector2(v.at.x, v.at.z)), PEN)
	if view_zoom > 0.8:
		for rel in game.world.relics:
			if String(rel.id) in game.progress.relics_found:
				var c := on_map(Vector2(rel.at.x, rel.at.z))
				draw_rect(Rect2(c - Vector2(3, 4), Vector2(6, 8)), Color(PEN, 0.7), false, 1.4)
	game.plus.draw_map(self)
	# The hunter.
	var hp := on_map(Vector2(me.x, me.z))
	var fwd: Vector3 = -game.cam.global_basis.z
	var dir := Vector2(fwd.x, fwd.z).normalized()
	if dir == Vector2.ZERO:
		dir = Vector2(0, -1)
	var side := Vector2(-dir.y, dir.x)
	draw_circle(hp, 13.0, Color(PAPER, 0.7), true, -1.0, true)
	draw_colored_polygon(PackedVector2Array([hp + dir * 12, hp - dir * 8 + side * 8, hp - dir * 3.5, hp - dir * 8 - side * 8]), Color("1f3d2c"))
	map_panel(list)


func map_panel(list: Array) -> void:
	var j = game.journey
	var p = game.progress
	draw_rect(Rect2(SIDE, 0, 1280 - SIDE, 720), Color("1b2019"))
	for k in 12:
		draw_rect(Rect2(SIDE - 12 + k, 0, 1, 720), Color(0.06, 0.05, 0.03, 0.022 * k))
	var x := SIDE + 28.0
	var w := 1280.0 - x - 28.0
	text("Les Friches", Vector2(x, 56), 32, CREAM, serif)
	var light = game.world.light
	if "hour" in light:
		text("%s · %s" % [light.clock_text(), light.WEATHERS[light.weather].name], Vector2(x, 82), 14, GOLD, bold)
	var y := 114.0
	for row in [["Carte explorée", "%d %%" % roundi(j.explored() * 100.0)], ["Lieux", "%d / %d" % [p.places_found.size(), j.atlas.plan.places.size()]],
			["Points de vue", str(p.vistas_found.size())], ["Récits", str(p.relics_found.size())]]:
		text(row[0], Vector2(x, y), 14, MUTED)
		text(row[1], Vector2(x, y), 14, CREAM, bold, HORIZONTAL_ALIGNMENT_RIGHT, w)
		y += 21.0
	y += 14.0
	text("Voyager", Vector2(x, y), 13, GOLD, bold)
	y += 10.0
	index = clampi(index, 0, maxi(list.size() - 1, 0))
	for i in list.size():
		var o: Dictionary = list[i]
		var row := Rect2(x - 10, y, w + 20, 44)
		hotspot(row, i)
		row_plate(row, i == index)
		text(o.name if o.open else "Avant-poste inconnu", Vector2(x + 2, y + 19), 14, CREAM if o.open else MUTED, bold)
		text("Vous y êtes" if o.here else (o.region if o.open else "à découvrir en chemin"), Vector2(x + 2, y + 36), 12, LEAF if o.here else MUTED)
		y += 48.0
	var why: String = j.can_travel()
	var line := "Entrée ou clic · partir"
	if why != "":
		line = why + " · voyage impossible"
	elif not list.is_empty() and (list[index].here or not list[index].open):
		line = "Choisissez un avant-poste découvert"
	text(line, Vector2(x, 672), 14, LEAF if line.begins_with("Entrée") else MUTED, bold)
	text("Molette zoom · glisser déplacer · Tab fermer", Vector2(x, 696), 12, MUTED)


# ---------------------------------------------------------------- village

func draw_talk() -> void:
	var t: Dictionary = game.talking
	if t.is_empty():
		return
	var r := Rect2(230, 508, 820, 160)
	draw_texture_rect(veil, Rect2(0, 430, 1280, 330), false, Color(0.03, 0.05, 0.04, 0.72))
	text(t.who.name, Vector2(r.position.x, r.position.y + 14), 26, GOLD, serif)
	var nw := serif.get_string_size(t.who.name, HORIZONTAL_ALIGNMENT_LEFT, -1, 26).x
	text(t.who.role, Vector2(r.position.x + nw + 14, r.position.y + 13), 14, Color(CREAM, 0.75), font)
	var line := String(t.line)
	draw_multiline_string(serif, Vector2(r.position.x, r.position.y + 52), line.left(int(spoken)), HORIZONTAL_ALIGNMENT_LEFT, r.size.x, 20, 3, CREAM)
	if spoken < line.length():
		return
	var e: Dictionary = t.errand
	var tail := "F · au revoir"
	if t.step == "chat" and t.state in ["new", "open"]:
		tail = "F · « On m’a dit que vous cherchiez de l’aide ? »" if t.state == "new" else "F · « À propos de votre requête… »"
	elif t.step == "ask" and t.state == "new":
		var gain: String = "%d éclats" % e.shards + (" · " + e.gain if e.has("gain") else "")
		text("%s  —  %s" % [e.title, gain], Vector2(r.position.x, r.end.y - 28), 14, Color("ffdf9a"), bold)
		tail = "F · accepter        Échap · plus tard"
	text(tail, Vector2(r.position.x, r.end.y), 14, Color(LEAF, 0.8 + 0.2 * sin(clock * 3.0)), bold)


func draw_rest() -> void:
	var r := panel("Se reposer", "Un lit, un feu, et le temps qui passe · la partie est sauvegardée")
	index = clampi(index, 0, Village.HOURS.size() - 1)
	for i in Village.HOURS.size():
		var h: Dictionary = Village.HOURS[i]
		var row := Rect2(r.position.x + 220, r.position.y + 116 + i * 76, 500, 64)
		hotspot(row, i)
		row_plate(row, i == index)
		text(h.name, Vector2(row.position.x + 20, row.position.y + 28), 18, CREAM, serif)
		text(h.text, Vector2(row.position.x + 20, row.position.y + 50), 13, MUTED)
	footer(r, "↑ ↓ choisir     Entrée dormir     Échap se relever")


func draw_kitchen() -> void:
	var p = game.progress
	var r := panel("L’auberge d’Éloi", "Un seul repas à la fois · son effet dure vingt minutes de chasse")
	var list: Array = game.dishes()
	index = clampi(index, 0, list.size() - 1)
	for i in list.size():
		var d: Dictionary = list[i]
		var row := Rect2(r.position.x + 26, r.position.y + 98 + i * 66, 420, 58)
		hotspot(row, i)
		row_plate(row, i == index)
		text(d.name, Vector2(row.position.x + 16, row.position.y + 25), 16, CREAM, serif)
		text(d.text, Vector2(row.position.x + 16, row.position.y + 45), 13, LEAF if p.meal == d.id and p.meal_left > 0.0 else MUTED)
	var d: Dictionary = list[index]
	var x := r.position.x + 490
	var y := r.position.y + 126
	text(d.name, Vector2(x, y), 26, GOLD, serif)
	text(d.text, Vector2(x, y + 32), 16, CREAM, bold)
	if d.cost.is_empty():
		text("Offert par la maison", Vector2(x, y + 74), 14, LEAF)
	else:
		text("Ingrédients", Vector2(x, y + 74), 13, MUTED, bold)
		cost_lines(d.cost, 0, Vector2(x, y + 98), 400)
	if p.meal_left > 0.0:
		text("Repas en cours : %s · %d min" % [p.dish(p.meal).get("name", ""), ceili(p.meal_left / 60.0)], Vector2(x, r.end.y - 100), 13, MUTED)
	var can: bool = p.affordable(d.cost)
	text("Entrée · Manger" if can else "Il manque des ingrédients", Vector2(x, r.end.y - 72), 16, LEAF if can else MUTED, bold)
	footer(r, "↑ ↓ choisir     Entrée manger     Échap quitter la table")


func draw_herbs() -> void:
	var p = game.progress
	var r := panel("L’échoppe de Mira", "Ce qui pousse, ce qui rouille et ce qui colle aux doigts · Éclats : %d" % p.shards)
	index = clampi(index, 0, Village.TRADES.size() - 1)
	for i in Village.TRADES.size():
		var t: Dictionary = Village.TRADES[i]
		var row := Rect2(r.position.x + 180, r.position.y + 106 + i * 66, 580, 56)
		hotspot(row, i)
		row_plate(row, i == index)
		text(p.label(t.item), Vector2(row.position.x + 20, row.position.y + 34), 17, CREAM, serif)
		text("en réserve : %d" % p.owned(t.item), Vector2(row.position.x + 250, row.position.y + 34), 13, MUTED)
		text("%d éclats" % t.price, Vector2(row.position.x, row.position.y + 34), 15, LEAF if p.shards >= t.price else BLOOD, bold, HORIZONTAL_ALIGNMENT_RIGHT, row.size.x - 20)
	footer(r, "↑ ↓ choisir     Entrée acheter     Échap sortir")


## Every fragment found so far, in the order of discovery. Their texts are kept with the places.
func stories() -> Array:
	var out := []
	for id in game.progress.relics_found:
		for rel in game.world.relics:
			if String(rel.id) == id:
				out.append(rel)
	return out


func draw_library() -> void:
	var r := panel("La bibliothèque de Salomé", "Les récits retrouvés dans les Friches")
	var list := stories()
	if list.is_empty():
		text("L’étagère du haut est vide. Cherchez les récits laissés dans les ruines.", Vector2(r.position.x + 34, r.position.y + 140), 16, MUTED)
		footer(r, "Échap sortir")
		return
	index = clampi(index, 0, list.size() - 1)
	var first := clampi(index - 5, 0, maxi(list.size() - 11, 0))
	for i in range(first, mini(first + 11, list.size())):
		var row := Rect2(r.position.x + 26, r.position.y + 98 + (i - first) * 36, 320, 32)
		hotspot(row, i)
		row_plate(row, i == index)
		text(list[i].title, Vector2(row.position.x + 12, row.position.y + 22), 14, CREAM, serif, HORIZONTAL_ALIGNMENT_LEFT, 300)
	var x := r.position.x + 390
	text(list[index].title, Vector2(x, r.position.y + 124), 26, GOLD, serif, HORIZONTAL_ALIGNMENT_LEFT, 510)
	draw_multiline_string(serif, Vector2(x, r.position.y + 162), String(list[index].text), HORIZONTAL_ALIGNMENT_LEFT, 510, 16, 14, Color(CREAM, 0.92))
	footer(r, "↑ ↓ choisir     Échap sortir")


# ---------------------------------------------------------------- menus

func panel(title: String, sub := "") -> Rect2:
	var r := Rect2(170, 76, 940, 560)
	draw_rect(Rect2(0, 0, 1280, 720), Color(0, 0, 0, 0.38))
	plate(r, Color(0.04, 0.06, 0.05, 0.93), 14, Color(GOLD, 0.35))
	text(title, Vector2(r.position.x + 34, r.position.y + 52), 32, CREAM, serif)
	if sub != "":
		text(sub, Vector2(r.position.x + 34, r.position.y + 78), 14, MUTED)
	return r


func footer(r: Rect2, s: String) -> void:
	draw_line(Vector2(r.position.x + 30, r.end.y - 48), Vector2(r.end.x - 30, r.end.y - 48), LINE, 1.0)
	text(s, Vector2(r.position.x, r.end.y - 20), 14, MUTED, font, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)


func row_plate(row: Rect2, selected: bool) -> void:
	plate(row, Color(GOLD, 0.16) if selected else Color(1, 1, 1, 0.04), 8, Color(GOLD, 0.6) if selected else Color(0, 0, 0, 0))


func cost_lines(cost: Dictionary, price: int, pos: Vector2, width: float) -> float:
	var p = game.progress
	var y := pos.y
	for id in cost:
		var have: int = p.owned(id)
		var need: int = int(cost[id])
		text(p.label(id), Vector2(pos.x, y), 14, GOLD if id in p.RARE else CREAM)
		text("%d / %d" % [have, need], Vector2(pos.x, y), 14, LEAF if have >= need else BLOOD, bold, HORIZONTAL_ALIGNMENT_RIGHT, width)
		y += 22
	if price > 0:
		text("Éclats", Vector2(pos.x, y), 14, CREAM)
		text("%d / %d" % [p.shards, price], Vector2(pos.x, y), 14, LEAF if p.shards >= price else BLOOD, bold, HORIZONTAL_ALIGNMENT_RIGHT, width)
		y += 22
	return y


func draw_board() -> void:
	var r := panel("Tableau des chasses", "Éclats : %d" % game.progress.shards)
	var quests: Array = game.progress.board()
	index = clampi(index, 0, quests.size() - 1)
	var step := minf(70.0, 412.0 / quests.size())
	for i in quests.size():
		var q: Dictionary = quests[i]
		var row := Rect2(r.position.x + 26, r.position.y + 96 + i * step, 340, step - 6.0)
		hotspot(row, i)
		var open: bool = game.progress.unlocked(q)
		var tight := step < 52.0           # a long list: title and state share the line
		row_plate(row, i == index)
		var middle := row.position.y + row.size.y * 0.5
		text(q.title, Vector2(row.position.x + 14, middle + (5 if tight else -2)), 14 if tight else 15, (Color("ffdf9a") if q.get("contract", false) else CREAM) if open else MUTED, bold)
		var done := int(game.progress.cleared.get(q.id, 0))
		var status := "Verrouillée" if not open else ("Réussie ×%d" % done if done > 0 else "Disponible")
		if q.get("contract", false):
			status = ("" if tight else "Contrat du jour · ") + game.species_name(int(q.species))
		if not game.quest.is_empty() and game.quest.id == q.id:
			status = "En cours"
		var tint: Color = LEAF if done > 0 else (GOLD if open else MUTED)
		if tight:
			text(status, Vector2(row.position.x + 14, middle + 5), 12, tint, null, HORIZONTAL_ALIGNMENT_RIGHT, row.size.x - 28)
		else:
			text(status, Vector2(row.position.x + 14, middle + 16), 12, tint)
	var q: Dictionary = quests[index]
	var sp: Dictionary = game.species_data(int(q.species))
	var x := r.position.x + 390
	var y := r.position.y + 118
	text(String(sp.get("name", "?")), Vector2(x, y), 28, CREAM, serif)
	text(String(sp.get("title", "")), Vector2(x, y + 24), 14, MUTED)
	draw_multiline_string(font, Vector2(x, y + 62), q.brief, HORIZONTAL_ALIGNMENT_LEFT, 500, 15, 4, CREAM)
	var spot: String = q.get("zone", sp.get("zone", ""))
	var region: String = game.journey.region_label(spot)
	text("Terrain : " + game.zone_label(spot) + (" · " + region if region != "" else ""), Vector2(x, y + 160), 14, GOLD, bold)
	for k in int(sp.get("threat", 0)):
		diamond(Vector2(x + 410 + k * 18, y - 9), 6.0, BLOOD)
	text("Récompense : %d éclats     Durée : %s" % [q.reward, clock_text(q.limit)], Vector2(x, y + 184), 14, GOLD, bold)
	text("Matériaux", Vector2(x, y + 222), 13, MUTED, bold)
	var mats: Array = []
	for m in sp.get("materials", []):
		mats.append(game.progress.label(String(m.id)))
	draw_multiline_string(font, Vector2(x, y + 244), " · ".join(mats) if mats else "Inconnus", HORIZONTAL_ALIGNMENT_LEFT, 500, 14, 3, CREAM)
	var action := ""
	if not game.quest.is_empty():
		action = ("Entrée de nouveau pour confirmer l’abandon" if confirm else "Entrée · Abandonner la chasse en cours") if game.quest.id == q.id else "Une chasse est déjà en cours"
	elif not game.progress.unlocked(q):
		action = "Réussissez d’abord la chasse précédente"
	else:
		action = "Entrée · Accepter la chasse"
	text(action, Vector2(x, r.end.y - 72), 16, LEAF if action.begins_with("Entrée") else MUTED, bold)
	footer(r, "↑ ↓ choisir     Entrée valider     Échap fermer")


## The two trades of the forge, at the top right of its panel.
func forge_tabs(r: Rect2) -> void:
	for i in 2:
		var tab := Rect2(r.end.x - 34 - (2 - i) * 132, r.position.y + 26, 124, 34)
		hotspot(tab, TABS + i)
		row_plate(tab, i == page)
		text(["Talismans", "Armes"][i], Vector2(tab.position.x, tab.position.y + 23), 14, CREAM if i == page else MUTED, bold, HORIZONTAL_ALIGNMENT_CENTER, tab.size.x)


func draw_arms() -> void:
	var p = game.progress
	var r := panel("Forge des armes", "Chaque trophée laisse sa marque sur l’arme · Éclats : %d" % p.shards)
	forge_tabs(r)
	var list: Array = game.classes
	index = clampi(index, 0, list.size() - 1)
	for i in list.size():
		var c: Dictionary = list[i]
		var row := Rect2(r.position.x + 26, r.position.y + 98 + i * 66, 400, 58)
		hotspot(row, i)
		row_plate(row, i == index)
		var tint: Color = c.get("color", GOLD)
		portrait(int(c.get("portrait", i)), Rect2(row.position + Vector2(6, 6), Vector2(46, 46)), true, Color.WHITE if i == index else Color(0.75, 0.75, 0.75))
		var state := int(p.arms.get(c.key, 0))
		var steps: Array = p.Classes.UPGRADES[c.key]
		text(String(steps[state - 1].name) if state > 0 else String(c.weapon), Vector2(row.position.x + 64, row.position.y + 25), 15, CREAM, bold)
		var status: String = "Au sommet" if state >= steps.size() else ("Prête à refaire" if p.can_improve(c.key) else String(c.name).capitalize())
		text(status, Vector2(row.position.x + 64, row.position.y + 44), 12, LEAF if status != String(c.name).capitalize() else MUTED)
		for k in steps.size():
			diamond(Vector2(row.end.x - 42 + k * 20, row.position.y + 29), 6.5, tint if k < state else Color(CREAM, 0.35), k < state)
	var c: Dictionary = list[index]
	var x := r.position.x + 462
	var w := r.end.x - x - 34
	var y := r.position.y + 122
	var tint: Color = c.get("color", GOLD)
	var u: Dictionary = p.next_arm(c.key)
	var state := int(p.arms.get(c.key, 0))
	if u.is_empty():
		var best: Dictionary = p.Classes.UPGRADES[c.key][state - 1]
		text(best.name, Vector2(x, y), 28, tint, serif)
		draw_multiline_string(font, Vector2(x, y + 34), best.text, HORIZONTAL_ALIGNMENT_LEFT, w, 15, 4, CREAM)
		text("L’arme a trouvé sa forme", Vector2(x, r.position.y + 440), 16, LEAF, bold)
	else:
		text("Prochaine refonte", Vector2(x, y - 22), 12, MUTED, bold)
		text(u.name, Vector2(x, y + 8), 28, tint, serif)
		draw_multiline_string(font, Vector2(x, y + 40), u.text, HORIZONTAL_ALIGNMENT_LEFT, w, 15, 4, CREAM)
		text("Il faut", Vector2(x, y + 142), 13, MUTED, bold)
		cost_lines(u.cost, p.price(u), Vector2(x, y + 166), w)
		var ready: bool = p.can_improve(c.key)
		text("Entrée · Refaire l’arme" if ready else "Matériaux insuffisants", Vector2(x, r.position.y + 440), 16, LEAF if ready else MUTED, bold)
	footer(r, "↑ ↓ choisir     Entrée refaire     A / E talismans ou armes     Échap fermer")


func draw_forge() -> void:
	if page == 1:
		draw_arms()
		return
	var p = game.progress
	var r := panel("Forge des talismans", "Les objets de Vesper, refondus dans les trophées de chasse · Éclats : %d" % p.shards)
	forge_tabs(r)
	var list: Array = p.TALISMANS
	index = clampi(index, 0, list.size() - 1)
	for i in list.size():
		var t: Dictionary = list[i]
		var col := i / 7
		var row := Rect2(r.position.x + 26 + col * 222, r.position.y + 98 + (i % 7) * 52, 212, 48)
		hotspot(row, i)
		row_plate(row, i == index)
		var owned: bool = t.id in p.owned_talismans
		var worn: bool = t.id in p.equipped
		diamond(Vector2(row.position.x + 18, row.position.y + 25), 7, LEAF if worn else (GOLD if owned else Color(CREAM, 0.4)), owned)
		text(t.name, Vector2(row.position.x + 34, row.position.y + 22), 14, CREAM if owned else Color(CREAM, 0.8), bold)
		var status := "Équipé" if worn else ("Forgé" if owned else ("Prêt à forger" if p.can_forge(t.id) else "%d éclats" % p.price(t)))
		text(status, Vector2(row.position.x + 34, row.position.y + 41), 12, LEAF if worn or p.can_forge(t.id) else MUTED)
	var t: Dictionary = list[index]
	var x := r.position.x + 482
	var y := r.position.y + 122
	text(t.name, Vector2(x, y), 30, GOLD, serif)
	text(t.text, Vector2(x, y + 32), 16, CREAM, bold)
	var owned: bool = t.id in p.owned_talismans
	var worn: bool = t.id in p.equipped
	if owned:
		text("Talisman forgé", Vector2(x, y + 72), 14, LEAF, bold)
	else:
		text("Recette", Vector2(x, y + 72), 13, MUTED, bold)
		cost_lines(t.cost, p.price(t), Vector2(x, y + 96), 400)
	var action := ""
	if owned:
		action = "Entrée · Retirer" if worn else ("Entrée · Équiper" if p.equipped.size() < p.SLOTS else "Emplacements pleins · retirez-en un")
	else:
		action = "Entrée · Forger" if p.can_forge(t.id) else "Matériaux insuffisants"
	text(action, Vector2(x, r.position.y + 360), 16, LEAF if action.begins_with("Entrée") else MUTED, bold)
	text("Talismans équipés  %d / %d" % [p.equipped.size(), p.SLOTS], Vector2(x, r.position.y + 410), 13, MUTED, bold)
	for s in p.SLOTS:
		var slot := Rect2(x + s * 136, r.position.y + 422, 128, 34)
		plate(slot, Color(LEAF, 0.12) if s < p.equipped.size() else Color(1, 1, 1, 0.04), 6, Color(LEAF, 0.5) if s < p.equipped.size() else LINE)
		var label: String = p.talisman(p.equipped[s]).name if s < p.equipped.size() else "—"
		text(label, Vector2(slot.position.x, slot.position.y + 23), 13, CREAM, bold, HORIZONTAL_ALIGNMENT_CENTER, slot.size.x)
	footer(r, "↑ ↓ ← → choisir     Entrée forger ou équiper     A / E talismans ou armes     Échap fermer")


func draw_chest() -> void:
	var p = game.progress
	var r := panel("Réserves", "Potions complétées gratuitement au village · préparez le reste avec vos cueillettes")
	var items: Array = p.QUICK
	index = clampi(index, 0, items.size() - 1)
	for i in items.size():
		var id: String = items[i]
		var c: Dictionary = p.CONSUMABLES[id]
		var row := Rect2(r.position.x + 26, r.position.y + 98 + i * 92, 400, 82)
		hotspot(row, i)
		row_plate(row, i == index)
		text(c.name, Vector2(row.position.x + 16, row.position.y + 28), 17, CREAM, bold)
		text(c.text, Vector2(row.position.x + 16, row.position.y + 50), 13, MUTED)
		text("Sacoche  %d / %d" % [int(game.bag.get(id, 0)), p.room(id)], Vector2(row.position.x + 16, row.position.y + 71), 13, GOLD, bold)
		var ry := cost_lines(c.cost, 0, Vector2(row.position.x + 236, row.position.y + 28), 148)
		if ry > 0:
			pass
	var sel: String = items[index]
	text("Entrée · Préparer" if p.can_brew(sel) else ("Sacoche pleine" if int(game.bag.get(sel, 0)) >= p.room(sel) else "Ingrédients insuffisants"),
		Vector2(r.position.x + 26, r.position.y + 396), 16, LEAF if p.can_brew(sel) else MUTED, bold)
	var x := r.position.x + 470
	text("Matériaux", Vector2(x, r.position.y + 112), 13, MUTED, bold)
	var y := r.position.y + 136
	var shown := 0
	for id in p.materials:
		var n := int(p.materials[id])
		if n <= 0:
			continue
		var col := shown % 2
		var row := shown / 2
		if row > 13:
			break
		text("%s ×%d" % [p.label(id), n], Vector2(x + col * 220, y + row * 22), 14, GOLD if id in p.RARE else CREAM)
		shown += 1
	if shown == 0:
		text("Rien encore — chassez et cueillez dans les Friches.", Vector2(x, y), 14, MUTED)
	text("Éclats : %d" % p.shards, Vector2(x, r.end.y - 72), 15, GOLD, bold)
	footer(r, "↑ ↓ choisir     Entrée préparer     Échap fermer")


func rack_cols() -> int:
	return 3 if game.classes.size() <= 6 else 4


const HERO_PLAY := Rect2(628, 551, 478, 48)
const HERO_BACK := Rect2(163, 615, 174, 42)


func draw_rack(deploy := false) -> void:
	var r: Rect2
	if deploy:
		r = Rect2(138, 55, 1004, 610)
		draw_texture_rect(vignette, Rect2(0, 0, 1280, 720), false, INK)
		plate(r, Color("101e1cf5"), 15, Color(GOLD, 0.48))
		text("VESPER     /     LES FRICHES TESST", Vector2(174, 91), 13, GOLD, bold)
		text("Choisir son personnage", Vector2(172, 132), 34, CREAM, serif)
		draw_line(Vector2(598, 156), Vector2(598, 596), LINE)
		text("LA VALLÉE     /     DÉPART", Vector2(814, 110), 13, MUTED, bold, HORIZONTAL_ALIGNMENT_RIGHT, 292)
	else:
		r = panel("Râtelier des classes", "Les héros de Vesper reprennent leurs armes pour la chasse")
	var list: Array = game.classes
	if list.is_empty():
		text("Aucune classe disponible.", Vector2(r.position.x + 34, r.position.y + 130), 16, MUTED)
		footer(r, "Échap fermer")
		return
	index = clampi(index, 0, list.size() - 1)
	var cols := rack_cols()
	var rows := ceili(list.size() / float(cols))
	var th := minf(212.0 if deploy else 196.0, (454.0 if deploy else 430.0) / rows - 10.0)
	var tw := th * 0.62
	for i in list.size():
		var c: Dictionary = list[i]
		var tile := Rect2(r.position.x + 30 + (i % cols) * (tw + 10), r.position.y + 100 + (i / cols) * (th + 10), tw, th)
		hotspot(tile, i)
		var col: Color = c.get("color", GOLD)
		plate(tile.grow(3), Color(col, 0.3) if i == index else Color(1, 1, 1, 0.04), 8, col if i == index else Color(0, 0, 0, 0))
		portrait(int(c.get("portrait", i)), tile, false, Color.WHITE if i == index else Color(0.7, 0.7, 0.7))
		draw_rect(Rect2(tile.position.x, tile.end.y - 22, tile.size.x, 22), Color(0, 0, 0, 0.6))
		text(String(c.get("name", "?")), Vector2(tile.position.x, tile.end.y - 6), 13, col, bold, HORIZONTAL_ALIGNMENT_CENTER, tile.size.x)
		if not deploy and i == game.progress.class_index:
			diamond(tile.position + Vector2(12, 12), 6, LEAF)
	var c: Dictionary = list[index]
	var x := 628.0 if deploy else r.position.x + 30 + cols * (tw + 10) + 24
	var w := r.end.x - x - 30
	var y := r.position.y + 118
	var col: Color = c.get("color", GOLD)
	text(String(c.get("name", "?")), Vector2(x, y), 34, col, serif)
	text("%s  ·  %s  ·  %d PV" % [c.get("role", ""), c.get("weapon", ""), int(c.get("hp", 0))], Vector2(x, y + 26), 14, MUTED, bold)
	draw_multiline_string(font, Vector2(x, y + 58), String(c.get("text", "")), HORIZONTAL_ALIGNMENT_LEFT, w, 14, 3, CREAM)
	y += 128
	var keys := ["A", "E"]
	var abilities: Array = c.get("abilities", [])
	for i in mini(2, abilities.size()):
		var a: Dictionary = abilities[i]
		keycap(Rect2(x, y - 15, 22, 22), keys[i], SAP)
		text(String(a.get("name", "")), Vector2(x + 32, y + 1), 15, CREAM, bold)
		if a.has("cooldown"):
			text("%d s" % int(a.cooldown), Vector2(x, y + 1), 13, MUTED, font, HORIZONTAL_ALIGNMENT_RIGHT, w)
		draw_multiline_string(font, Vector2(x + 32, y + 21), String(a.get("text", "")), HORIZONTAL_ALIGNMENT_LEFT, w - 32, 13, 2, Color(CREAM, 0.8))
		y += 62
	var u: Dictionary = c.get("ultimate", {})
	if not u.is_empty():
		keycap(Rect2(x, y - 15, 22, 22), "F", GOLD)
		text(String(u.get("name", "")), Vector2(x + 32, y + 1), 15, GOLD, bold)
		draw_multiline_string(font, Vector2(x + 32, y + 21), String(u.get("text", "")), HORIZONTAL_ALIGNMENT_LEFT, w - 32, 13, 2, Color(CREAM, 0.8))
	if deploy:
		plate(HERO_PLAY, col.lightened(0.13) if HERO_PLAY.has_point(get_local_mouse_position()) else col, 7)
		text("Jouer avec " + String(c.name), HERO_PLAY.position + Vector2(0, 31), 17, Color("10201d"), bold, HORIZONTAL_ALIGNMENT_CENTER, HERO_PLAY.size.x)
		footer(r, "")
		text("Flèches ou clic   ·   Choisir                Entrée   ·   Confirmer", Vector2(595, 641), 14, MUTED, font, HORIZONTAL_ALIGNMENT_RIGHT, 511)
		text("Échap   /   Retour", HERO_BACK.position + Vector2(9, 26), 14, GOLD, bold)
		return
	var current: bool = index == game.progress.class_index
	text("Classe actuelle" if current else "Entrée · Prendre cette classe", Vector2(x, r.end.y - 72), 16, LEAF if not current else MUTED, bold)
	footer(r, "↑ ↓ ← → choisir     Entrée valider     Échap fermer")


func draw_results() -> void:
	var res: Dictionary = game.results
	var won: bool = res.get("won", false)
	var r := panel("Chasse réussie" if won else "Chasse échouée", res.get("title", ""))
	var x := r.position.x + 40
	var y := r.position.y + 126
	text("Durée  " + clock_text(res.get("time", 0.0)), Vector2(x, y), 16, CREAM, bold)
	if won:
		text("+%d éclats" % res.get("reward", 0), Vector2(x, y + 34), 18, GOLD, bold)
	else:
		text(res.get("reason", ""), Vector2(x, y + 34), 16, BLOOD, bold)
	text("Butin", Vector2(x, y + 82), 13, MUTED, bold)
	var loot: Dictionary = res.get("loot", {})
	var i := 0
	for id in loot:
		var col := i % 2
		var row := i / 2
		var rare: bool = id in game.progress.RARE
		text("%s  ×%d" % [game.progress.label(id), loot[id]], Vector2(x + col * 430, y + 112 + row * 28), 16, GOLD if rare else CREAM)
		i += 1
	if loot.is_empty():
		text("Aucun", Vector2(x, y + 112), 15, MUTED)
	footer(r, "Entrée · Retour au Refuge")


## The end of the road, if there is one: what was done, and an evening to go on walking in.
func draw_vespers() -> void:
	var p = game.progress
	var up := Color(0.05, 0.03, 0.02, 0.24)      # darker towards the bottom, where the words are
	var down := Color(up, 0.74)
	draw_polygon(PackedVector2Array([Vector2.ZERO, Vector2(1280, 0), Vector2(1280, 720), Vector2(0, 720)]), PackedColorArray([up, up, down, down]))
	text("VESPER", Vector2(0, 206), 14, GOLD, bold, HORIZONTAL_ALIGNMENT_CENTER, 1280)
	shade("La ville a sonné", Vector2(0, 268), 58, CREAM, serif, HORIZONTAL_ALIGNMENT_CENTER, 1280)
	draw_multiline_string(serif, Vector2(330, 322), "Un siècle de silence, puis une note, et sept autres pour lui répondre. Désormais, chaque soir à dix-huit heures, les cloches se cherchent d’un bout à l’autre du pays, et une lumière monte au-dessus de chacune.",
		HORIZONTAL_ALIGNMENT_CENTER, 620, 18, 5, Color(CREAM, 0.92))
	var wins := 0
	for key in p.slain:
		wins += 0 if game.species_data(int(key)).get("small", false) else int(p.slain[key])
	var facts := [["Grandes bêtes", str(wins)], ["Lieux", "%d / %d" % [p.places_found.size(), game.journey.atlas.plan.places.size()]],
		["Récits", str(p.relics_found.size())], ["Points de vue", str(p.vistas_found.size())], ["Matins au Refuge", str(p.day)]]
	for i in facts.size():
		var x := 240.0 + i * 160.0
		text(facts[i][1], Vector2(x, 486), 26, GOLD, serif, HORIZONTAL_ALIGNMENT_CENTER, 160)
		text(facts[i][0], Vector2(x, 512), 13, MUTED, bold, HORIZONTAL_ALIGNMENT_CENTER, 160)
	text("+1000 éclats", Vector2(0, 566), 15, LEAF, bold, HORIZONTAL_ALIGNMENT_CENTER, 1280)
	text("Entrée · reprendre la route", Vector2(0, 640), 15, CREAM, bold, HORIZONTAL_ALIGNMENT_CENTER, 1280)


func draw_relic() -> void:
	var rel: Dictionary = game.reading
	draw_rect(Rect2(0, 0, 1280, 720), Color(0, 0, 0, 0.45))
	var r := Rect2(300, 110, 680, 470)
	plate(r, Color(0.13, 0.12, 0.09, 0.95), 10, Color(GOLD, 0.45))
	plate(r.grow(-10), Color(0, 0, 0, 0), 6, Color(GOLD, 0.18))
	text("FRAGMENT DE RÉCIT", Vector2(r.position.x, r.position.y + 50), 12, Color(GOLD, 0.85), bold, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)
	text(String(rel.get("title", "")), Vector2(r.position.x, r.position.y + 96), 30, CREAM, serif, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)
	draw_multiline_string(serif, Vector2(r.position.x + 60, r.position.y + 150), String(rel.get("text", "")), HORIZONTAL_ALIGNMENT_LEFT, r.size.x - 120, 17, 12, Color(CREAM, 0.92))
	text("Entrée · refermer", Vector2(r.position.x, r.end.y - 26), 13, MUTED, font, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)


func pause_rows() -> Array:
	var rows := [["resume", "Reprendre"]]
	rows.append(["quality", "Qualité graphique : " + ["Rapide", "Équilibrée", "Haute"][game.progress.quality]])
	rows.append(["sharp", "Netteté de l’image : %d %%" % roundi(game.progress.sharp * 100)])
	rows.append(["sens", "Sensibilité de la souris : %.1f" % game.progress.sensitivity])
	rows.append(["volume", "Volume : %d %%" % roundi(game.progress.volume * 100)])
	rows.append(["tips", "Conseils et prochain but : " + ("oui" if game.progress.tips else "non")])
	if game.hunting:
		rows.append(["abandon", "Abandonner la chasse" if not confirm else "Confirmer l’abandon (Entrée)"])
	else:
		rows.append(["camp", "Rentrer au Refuge"])
	rows.append(["quit", "Quitter le jeu"])
	return rows


func draw_pause() -> void:
	var r := panel("Pause", "Les Friches")
	var rows := pause_rows()
	index = clampi(index, 0, rows.size() - 1)
	for i in rows.size():
		var row := Rect2(r.position.x + 260, r.position.y + 100 + i * 50, 420, 42)
		hotspot(row, i)
		row_plate(row, i == index)
		text(rows[i][1], Vector2(row.position.x, row.position.y + 29), 17, CREAM, bold, HORIZONTAL_ALIGNMENT_CENTER, row.size.x)
	footer(r, "↑ ↓ choisir     ← → régler     Entrée valider     Échap reprendre")


func draw_help() -> void:
	var r := Rect2(200, 84, 880, 552)
	plate(r, Color(0.04, 0.06, 0.05, 0.95), 14, Color(GOLD, 0.35))
	text("Commandes", Vector2(r.position.x + 30, r.position.y + 48), 28, CREAM, serif)
	var rows := [
		["ZQSD / WASD", "Se déplacer"], ["Souris", "Viser"], ["Clic gauche", "Tirer"],
		["Clic droit", "Viser à la lunette"], ["R", "Recharger"], ["A / E (Q / E)", "Techniques de la classe"],
		["F", "Ultime · ou interagir"], ["Espace", "Sauter, double saut, planer"], ["Maj", "Esquive (invulnérable)"],
		["C", "Glissade"], ["G", "Grappin"], ["V", "Coup de crosse"],
		["X", "Parade"], ["1 · 2 · 3 · molette", "Objets de la sacoche"], ["Tab ou M", "Carte et voyages"],
		["N · L", "Carnet de Colombe · poissons"], ["P · B", "Mode photo · siffler la chouette"], ["Échap · F7 · F11", "Pause · qualité · plein écran"],
	]
	for i in rows.size():
		var col := i / 6
		var row := i % 6
		var x := r.position.x + 30 + col * 285
		var y := r.position.y + 100 + row * 66
		text(rows[i][0], Vector2(x, y), 15, GOLD, bold)
		text(rows[i][1], Vector2(x, y + 22), 15, CREAM)
	text("Lierre : avancez contre un mur couvert de lierre pour grimper.  Points faibles : visez la tête et les parties qui brillent.", Vector2(r.position.x, r.end.y - 50), 13, Color(CREAM, 0.8), font, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)
	text("F1 · fermer", Vector2(r.position.x, r.end.y - 20), 13, MUTED, font, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)


## Returns the hotspot index under a canvas position, or -1.
func pick(pos: Vector2) -> int:
	for h in hot:
		if h[0].has_point(pos):
			return h[1]
	return -1
