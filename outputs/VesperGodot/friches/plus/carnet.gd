extends "res://friches/plus/ajout.gd"
## Colombe's notebook, key N. Twelve watercolours of the valley: stand where the easel stood, look where the
## painter looked, and the page comes back to life over the real view. Second tab: the beasts photographed (photo.gd).

const Pages := preload("res://friches/plus/vues/pages.gd")
const NEAR := 7.5                      # metres from the easel
const AIM := 0.965                     # cosine between the two gazes
const STARE := 0.6                     # seconds of looking the right way
const GIFTS := {4: "douze touches de couleur : +25 PV maximum", 8: "un regard plus juste : points faibles ×0,15 de plus"}

var stare := 0.0
var look := 0.0
var scene := {}                        # the page coming back: {page, t, from, fov}
var cam := Camera3D.new()
var sheet := TextureRect.new()
var full := -1                         # page shown large in the notebook
const ACROSS := 7                       # portraits side by side
var beasts: Array = []                 # [key of the portrait, name, line, species or -1 for the quiet animals]
var pictures := {}


func setup() -> void:
	cam.near = 0.05
	cam.far = 3000.0
	add_child(cam)
	var layer := CanvasLayer.new()
	layer.layer = 0
	add_child(layer)
	sheet.set_anchors_preset(Control.PRESET_FULL_RECT)
	sheet.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	sheet.stretch_mode = TextureRect.STRETCH_SCALE
	sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sheet.material = ShaderMaterial.new()
	sheet.material.shader = preload("res://friches/plus/lavis.gdshader")
	sheet.hide()
	layer.add_child(sheet)
	if not kept.has("found"):
		kept.found = []
	if game.species_table:
		for id in game.species_table:
			beasts.append(["b%d" % int(id), String(game.species_table[id].name), String(game.species_table[id].get("title", "")), int(id)])
	if "fauna" in game and game.fauna:
		for f in game.fauna.PORTRAITS:
			beasts.append([f[0], f[1], f[2], -1])
	if game.auto.has("pages"):         # captures: so many pages already found
		for i in int(game.auto.pages):
			kept.found.append(Pages.PAGES[i].id)
	if game.auto.has("held"):
		kept.held = String(game.auto.held)


func found(id: String) -> bool:
	return id in kept.found


func picture(id: String, pencil := false) -> Texture2D:
	return game.world.texture("res://friches/plus/vues/%s%s.webp" % [id, "_trait" if pencil else ""])


## The last page waits for the eleven others.
func sealed(p: Dictionary) -> bool:
	return p.has("spawn") and kept.found.size() < Pages.PAGES.size() - 1


func tally() -> Array:
	return [["Aquarelles retrouvées", kept.found.size(), Pages.PAGES.size()], ["Bêtes photographiées", shots().size(), beasts.size()]]


func held() -> Dictionary:
	for p in Pages.PAGES:
		if p.id == kept.get("held", "") and not found(p.id):
			return p
	return {}


func gestures() -> Array:
	return [["carnet", ["N"], "Le carnet de Colombe : douze vues à retrouver", not game.hunting and game.guide.walked > 110.0, game.guide.opened.has("plus_carnet")]]


# ---------------------------------------------------------------- finding a page

func update(delta: float) -> void:
	if not scene.is_empty():
		play(delta)
		return
	look -= delta
	if look > 0.0:
		return
	look = 0.12
	if not game.input_enabled or game.menu != "" or game.player == null or game.player.state in ["down", "fainted"]:
		return
	var eye: Vector3 = game.cam.global_position
	var gaze: Vector3 = -game.cam.global_basis.z
	for p in Pages.PAGES:
		if found(p.id) or sealed(p) or Vector2(eye.x, eye.z).distance_to(place(p)) > NEAR:
			continue
		var easel: Vector3 = Pages.eye(p, game.world)
		if absf(easel.y - eye.y) > 4.0 or gaze.dot(facing(p)) < AIM or game.guide.danger():
			continue
		stare += 0.12
		if stare > STARE:
			stare = 0.0
			begin(p)
		return
	stare = 0.0


func place(p: Dictionary) -> Vector2:
	if p.has("spawn"):
		var s: Vector3 = game.world.camp_points.spawn
		return Vector2(s.x, s.z)
	return p.at


func facing(p: Dictionary) -> Vector3:
	return -Basis.from_euler(Vector3(deg_to_rad(p.pitch), deg_to_rad(p.yaw), 0.0)).z


func begin(p: Dictionary) -> void:
	scene = {"page": p, "t": 0.0, "from": game.cam.global_transform, "fov": game.cam.fov}
	game.input_enabled = false
	game.player.vm.hide()
	if game.player.reticle:
		game.player.reticle.hide()
	cam.global_transform = game.cam.global_transform
	cam.fov = game.cam.fov
	cam.current = true
	game.plus.view = cam
	sheet.texture = picture(p.id)
	sheet.material.set_shader_parameter("amount", 0.0)
	sheet.show()
	game.sfx("vista")
	game.sfx("brush_wash", Vector3.INF, 3.0)


## The eye walks to the easel, the page soaks into the view, stays, then dries away.
func play(delta: float) -> void:
	scene.t += delta
	var t: float = scene.t
	var p: Dictionary = scene.page
	var easel := Transform3D(Basis.from_euler(Vector3(deg_to_rad(p.pitch), deg_to_rad(p.yaw), 0.0)), Pages.eye(p, game.world))
	var there := smoothstep(0.0, 1.5, t) * (1.0 - smoothstep(9.0, 10.2, t))
	cam.global_transform = Transform3D(Basis(Quaternion(scene.from.basis.orthonormalized()).slerp(Quaternion(easel.basis), there)), scene.from.origin.lerp(easel.origin, there))
	cam.fov = lerpf(scene.fov, p.fov, there)
	sheet.material.set_shader_parameter("amount", smoothstep(1.3, 3.4, t) * (1.0 - smoothstep(7.2, 9.0, t)))
	if t > 3.0 and not found(p.id):
		kept.found.append(p.id)
		if kept.get("held", "") == p.id:
			kept.held = ""
		game.progress.shards += 60
		game.sfx("relic")
	if t >= 10.2:
		scene = {}
		sheet.hide()
		game.plus.view = null
		game.cam.current = true
		game.player.vm.show()
		game.set_playing(true)
		reward()


func reward() -> void:
	var n: int = kept.found.size()
	var sub := "%d sur %d · +60 éclats" % [n, Pages.PAGES.size()]
	if GIFTS.has(n):
		game.progress.perks.append("carnet%d" % n)
		game.stats = game.progress.stats()
		sub += " · " + GIFTS[n]
	elif n == Pages.PAGES.size() - 1:
		sub += " · la dernière page se décolle"
	elif n == Pages.PAGES.size():
		game.progress.shards += 1200
		sub = "Le carnet est complet · +1200 éclats"
	game.hud.show_banner("Page retrouvée" if n < Pages.PAGES.size() else "Le carnet de Colombe", sub, "warn")
	game.progress.save()


func holds() -> bool:
	return not scene.is_empty()


# ---------------------------------------------------------------- display

func draw(hud) -> void:
	if not scene.is_empty():
		var t: float = scene.t
		var a := smoothstep(3.4, 4.4, t) * (1.0 - smoothstep(7.4, 8.2, t))
		if a > 0.0:
			var p: Dictionary = scene.page
			var w: float = hud.serif.get_string_size(p.note, HORIZONTAL_ALIGNMENT_LEFT, -1, 21).x + 76.0
			var r := Rect2(640.0 - w * 0.5, 588.0, w, 74.0)
			hud.draw_rect(Rect2(r.position + Vector2(2, 4), r.size), Color(0, 0, 0, 0.18 * a))
			hud.draw_rect(r, Color(hud.PAPER.lightened(0.45), a))
			hud.text(p.title, Vector2(r.position.x, r.position.y + 25), 14, Color(hud.RUST, a), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, w)
			hud.text(p.note, Vector2(r.position.x, r.position.y + 54), 21, Color(hud.PEN, a), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, w)
		return
	var p := held()
	if p.is_empty() or game.hunting:
		return
	# The page held in the hand: its picture, and how near it feels.
	var me: Vector3 = game.here()
	var far := Vector2(me.x, me.z).distance_to(place(p))
	var words: String = "C’est ici. Regardez bien." if far < 26.0 else ("Tout près" if far < 130.0 else String(p.hint))
	hud.draw_set_transform(Vector2(36, 112), -0.022)
	hud.draw_rect(Rect2(3, 5, 216, 146), Color(0, 0, 0, 0.25))
	hud.draw_rect(Rect2(0, 0, 216, 146), hud.PAPER.lightened(0.45))
	hud.draw_texture_rect(picture(p.id), Rect2(6, 6, 204, 115), false)
	hud.text(words, Vector2(8, 137), 11, hud.RUST if far < 130.0 else Color(hud.PEN, 0.8), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 200)
	hud.draw_set_transform(Vector2.ZERO, 0.0)


## Painted places are drawn on the map once found.
func draw_map(hud) -> void:
	if hud.view_zoom < 0.7:
		return
	for p in Pages.PAGES:
		if found(p.id):
			var c: Vector2 = hud.on_map(place(p))
			hud.draw_rect(Rect2(c - Vector2(8, 5), Vector2(16, 10)), Color(hud.RUST, 0.8), false, 1.5)


func input(event: InputEvent) -> bool:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_N and game.input_enabled:
		game.open_menu("plus_carnet")
		full = -1
		return true
	return false


func menu_input(step: int, side: int, accept: bool, back: bool, event: InputEvent) -> void:
	var hud = game.hud
	if full >= 0:
		if accept or back:
			full = -1
			game.sfx("page_turn", Vector3.INF, -4.0)
		return
	if back or (event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_N):
		game.close_menu()
		return
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode in [KEY_Q, KEY_E]:
		game.turn_page(posmod(hud.page + (1 if event.physical_keycode == KEY_E else -1), 3))
		return
	if hud.page == 2:
		return
	if hud.page == 1:
		game.step_index(step * ACROSS + side, beasts.size())
		return
	game.step_index(step * 4 + side, Pages.PAGES.size())
	if accept:
		var p: Dictionary = Pages.PAGES[clampi(hud.index, 0, Pages.PAGES.size() - 1)]
		if found(p.id):
			full = hud.index
			game.sfx("page_turn")
		elif sealed(p):
			game.sfx("ui_back")
		else:
			kept.held = "" if kept.get("held", "") == p.id else p.id
			game.progress.save()
			game.sfx("letter")


func draw_menu(hud) -> void:
	hud.draw_rect(Rect2(0, 0, 1280, 720), hud.PAPER)
	if full >= 0:
		var p: Dictionary = Pages.PAGES[full]
		hud.draw_rect(Rect2(135, 38, 1014, 574), Color(hud.PEN, 0.16))
		hud.draw_texture_rect(picture(p.id), Rect2(132, 34, 1016, 571.5), false)
		hud.text(p.title, Vector2(0, 640), 17, hud.RUST, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 1280)
		hud.text(p.note, Vector2(0, 674), 23, hud.PEN, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 1280)
		return
	hud.text("Le carnet de Colombe", Vector2(58, 62), 32, hud.PEN, hud.serif)
	var names := ["Aquarelles  %d / %d" % [kept.found.size(), Pages.PAGES.size()], "Bêtes  %d / %d" % [shots().size(), beasts.size()], "La vallée"]
	for i in 3:
		var r := Rect2(664 + i * 188, 34, 180, 36)
		hud.hotspot(r, hud.TABS + i)
		hud.plate(r, Color(hud.PEN, 0.86 if hud.page == i else 0.08), 8, Color(hud.PEN, 0.5))
		hud.text(names[i], Vector2(r.position.x, r.position.y + 24), 14, hud.PAPER if hud.page == i else hud.PEN, hud.bold, HORIZONTAL_ALIGNMENT_CENTER, 180)
	if hud.page == 2:
		draw_valley(hud)
	elif hud.page == 1:
		draw_beasts(hud)
	else:
		draw_pages(hud)


func draw_pages(hud) -> void:
	hud.index = clampi(hud.index, 0, Pages.PAGES.size() - 1)
	for i in Pages.PAGES.size():
		var p: Dictionary = Pages.PAGES[i]
		var r := Rect2(58 + (i % 4) * 295, 92 + (i / 4) * 184, 279, 157)
		hud.hotspot(r.grow(6), i)
		if i == hud.index:
			hud.draw_rect(r.grow(7), Color(hud.RUST, 0.22))
			hud.draw_rect(r.grow(7), Color(hud.RUST, 0.8), false, 1.6)
		hud.draw_rect(Rect2(r.position + Vector2(2, 3), r.size), Color(hud.PEN, 0.2))
		if sealed(p):
			hud.draw_rect(r, hud.PAPER.lightened(0.45))
			hud.pen_text("collée aux autres pages", r.position + Vector2(30, 84), 14, Color(hud.PEN, 0.5), hud.serif)
		else:
			hud.draw_texture_rect(picture(p.id, not found(p.id)), r, false)
		var tied: bool = kept.get("held", "") == p.id
		hud.text(p.title if found(p.id) else ("— page tenue —" if tied else "?"), Vector2(r.position.x, r.end.y + 17), 13, hud.RUST if tied else Color(hud.PEN, 0.85), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)
	var q: Dictionary = Pages.PAGES[hud.index]
	hud.text(q.note if found(q.id) else String(q.hint).left(1).to_upper() + String(q.hint).substr(1), Vector2(58, 670), 19, hud.PEN, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 1164)
	var keys := "Entrée regarder" if found(q.id) else ("" if sealed(q) else ("Entrée lâcher la page" if kept.get("held", "") == q.id else "Entrée tenir cette page en marchant"))
	hud.text(keys + "     A E tourner     Échap fermer", Vector2(58, 700), 13, Color(hud.PEN, 0.6), hud.font, HORIZONTAL_ALIGNMENT_CENTER, 1164)


func shots() -> Dictionary:
	var camera = game.plus.find("photo")
	return camera.kept.get("shots", {}) if camera else {}


func portrait(id: String) -> Texture2D:
	if not pictures.has(id):
		var img := Image.load_from_file(ProjectSettings.globalize_path(game.plus.find("photo").portrait_path(id)))
		pictures[id] = ImageTexture.create_from_image(img) if img else null
	return pictures[id]


func draw_beasts(hud) -> void:
	hud.index = clampi(hud.index, 0, maxi(beasts.size() - 1, 0))
	var had := shots()
	for i in beasts.size():
		var b: Array = beasts[i]
		var r := Rect2(58 + (i % ACROSS) * 167, 100 + (i / ACROSS) * 176, 156, 88)
		var card := Rect2(r.position - Vector2(6, 6), Vector2(168, 148))
		hud.hotspot(card, i)
		if i == hud.index:
			hud.draw_rect(card, Color(hud.RUST, 0.16))
			hud.draw_rect(card, Color(hud.RUST, 0.7), false, 1.4)
		hud.draw_rect(Rect2(r.position + Vector2(2, 3), r.size), Color(hud.PEN, 0.2))
		hud.draw_rect(r, hud.PAPER.lightened(0.45))
		var seen := had.has(b[0])
		if seen and portrait(b[0]):
			hud.draw_texture_rect(portrait(b[0]), r.grow(-4), false)
		else:
			hud.text("?", Vector2(r.position.x, r.position.y + 57), 36, Color(hud.PEN, 0.25), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)
		var wild: bool = b[3] >= 0
		var count := int(game.progress.slain.get(str(b[3]), 0))
		hud.text(b[1] if seen or count > 0 else "Inconnue", Vector2(r.position.x, r.end.y + 20), 15, hud.PEN, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)
		var stars := int(had.get(b[0], 0))
		# The secrets its traces have told (pistes.gd), as strokes of a claw.
		var track = game.plus.find("pistes")
		var key := String(game.species_table[b[3]].get("key", "")) if wild else ""
		var told: bool = wild and track != null and track.FACTS.has(key)
		hud.text("★".repeat(stars) + "☆".repeat(3 - stars), Vector2(r.position.x - (34 if told else 0), r.end.y + 40), 13, Color(hud.RUST, 0.9 if stars else 0.35), hud.font, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)
		if told:
			for j in track.KINDS.size():
				track.claw(hud, Vector2(r.position.x + 90 + j * 15, r.end.y + 35), 9.0, Color(hud.RUST, 0.9) if j < track.lore(key).size() else Color(hud.PEN, 0.18))
	if beasts.is_empty():
		return
	var b: Array = beasts[hud.index]
	var line := "À photographier (P). Trois étoiles : de près, bien cadrée, en plein élan."
	if had.has(b[0]) or int(game.progress.slain.get(str(b[3]), 0)) > 0:
		line = String(game.species_table[b[3]].get("description", b[2])) if b[3] >= 0 else String(b[2])
	hud.draw_multiline_string(hud.serif, Vector2(140, 646), line, HORIZONTAL_ALIGNMENT_CENTER, 1000, 15, 2, hud.PEN)
	hud.text("A E tourner     Échap fermer", Vector2(58, 704), 13, Color(hud.PEN, 0.6), hud.font, HORIZONTAL_ALIGNMENT_CENTER, 1164)


## Everything the valley holds, and how much of it has been found.
func valley() -> Array:
	var p = game.progress
	var j = game.journey
	var hunts: Array = p.QUESTS.filter(func(q): return p.cleared.has(q.id))
	var arms := 0
	for c in game.classes:
		arms += int(p.arms.get(c.key, 0))
	var served: Array = game.errands().filter(func(e): return p.errands.get(e.id, {}).get("state", "") == "done")
	var out := [["Grandes chasses", hunts.size(), p.QUESTS.size()], ["Armes refaites", arms, game.classes.size() * 2],
		["Talismans forgés", p.owned_talismans.size(), p.TALISMANS.size()], ["Services rendus au Refuge", served.size(), game.errands().size()],
		["Lieux trouvés", p.places_found.size(), j.atlas.places.size()], ["Belvédères", p.vistas_found.size(), game.world.vistas.size()],
		["Récits des gens d’avant", p.relics_found.size(), maxi(game.world.relics.size(), p.relics_found.size())]]
	for m in game.plus.list:
		out.append_array(m.tally())
	out.append(["Vêpres sonnées", int(p.vespers), 1])
	return out


func draw_valley(hud) -> void:
	var rows := valley()
	var half := int(ceil(rows.size() / 2.0))
	var sum := 0.0
	for i in rows.size():
		var r: Array = rows[i]
		var x := 78.0 + (i / half) * 580.0
		var y := 132.0 + (i % half) * 60.0
		var k := clampf(float(r[1]) / maxf(float(r[2]), 1.0), 0.0, 1.0)
		sum += k
		hud.text(r[0], Vector2(x, y), 19, hud.PEN, hud.serif)
		hud.text("%d / %d" % [mini(r[1], r[2]), r[2]], Vector2(x, y), 16, hud.RUST if k >= 1.0 else Color(hud.PEN, 0.75), hud.bold, HORIZONTAL_ALIGNMENT_RIGHT, 520)
		# A pen stroke, inked as far as the hunter has gone.
		hud.draw_line(Vector2(x, y + 14), Vector2(x + 520, y + 14), Color(hud.PEN, 0.18), 3.0)
		if k > 0.0:
			var ink := PackedVector2Array()
			for s in 41:
				var u: float = s / 40.0 * k
				ink.append(Vector2(x + 520.0 * u, y + 14.0 + sin(u * 60.0 + i) * 0.7))
			hud.draw_polyline(ink, Color(hud.RUST, 0.85), 3.0, true)
	hud.text("La vallée vous connaît à %d %%" % roundi(100.0 * sum / maxf(rows.size(), 1.0)), Vector2(58, 662), 24, hud.PEN, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 1164)
	hud.text("A E tourner     Échap fermer", Vector2(58, 700), 13, Color(hud.PEN, 0.6), hud.font, HORIZONTAL_ALIGNMENT_CENTER, 1164)
