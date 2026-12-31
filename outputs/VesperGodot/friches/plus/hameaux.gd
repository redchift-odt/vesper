extends "res://friches/plus/ajout.gd"
## The round. Ten hamlets fell asleep along the roads of the valley (hameaux/bords.gd builds them); in each,
## a pillar box still holds the letter that nobody came to collect on the last Sunday. A hunter who passes takes
## it where it was going: the next hamlet, then the next one, all the way round. The letter is only read there.

const Edges := preload("res://friches/plus/hameaux/bords.gd")
const Enamel := preload("res://friches/plus/hameaux/email.gdshader")
const PAY := 80
const SPEED := 0.06

## In the order of the round: who it is for, what the envelope says, what it says inside, who signed.
const LETTERS := {
	"lanternes": {"to": "vents", "for": "Madame Orsel, au 4", "text": "Vous avez oublié votre parapluie chez nous il y a trois ans. Je ne l’ai dit à personne, mais il ne s’ouvre plus que par beau temps. Dois-je vous le rendre ?", "from": "L’allumeur"},
	"vents": {"to": "presnoyes", "for": "Josse, la dernière ferme", "text": "La pompe marche. Pour la première fois ton champ est sec et le mien est plein. Et si on déplaçait la clôture plutôt que l’eau ?", "from": "M. Orsel"},
	"presnoyes": {"to": "sept", "for": "Rose, à côté des fontaines", "text": "J’ai recompté. Il n’y en a que six. Dis-moi où est la septième, ou dis-moi que tu m’attendais à côté.", "from": "Josse"},
	"sept": {"to": "dormant", "for": "Le gardien de la tour", "text": "Vos arbres avancent. Mardi, le hêtre était derrière la grille. Je ne me plains pas. Je demande s’il faut lui mettre un couvert.", "from": "Rose"},
	"dormant": {"to": "retour", "for": "Maman", "text": "Je suis au douzième. On voit la mer, et le soir toutes les vitres s’allument à la fois. Je ne connais encore personne. Quelqu’un chante, juste en dessous.", "from": "Ta petite"},
	"retour": {"to": "rougemont", "for": "Mon fils, équipe de nuit", "text": "Il reste de la soupe. Il en reste toujours, j’en fais pour trois. La clé est où tu sais.", "from": "Maman"},
	"rougemont": {"to": "borne", "for": "Le cantonnier", "text": "Votre tour penche. On l’a mesurée du haut du fourneau, avec le pouce, trois soirs de suite. Mettez au moins un panneau.", "from": "L’équipe de nuit"},
	"borne": {"to": "barriere", "for": "Le guichet numéro 2", "text": "Je passe chaque matin sans ticket pour que vous me demandiez où je vais. Un jour, je vous répondrai.", "from": "Le cantonnier"},
	"barriere": {"to": "chantemerle", "for": "Mon frère", "text": "On a levé la barrière pour de bon, tout le monde passe. Un homme sans ticket m’a demandé où j’allais, moi. Garde la maison. Je prends le bateau avec lui.", "from": "Lise, guichet 2"},
	"chantemerle": {"to": "lanternes", "for": "L’allumeur", "text": "Pour une fois, laissez-les éteintes. On part tous dimanche, et on voudrait voir les étoiles depuis la route. Merci pour toutes les autres nuits.", "from": "Tout Chantemerle"},
}

var boxes := {}                        # id -> {data, at, node, letter}
var here := ""                         # hamlet around the hunter
var reading := {}                      # what the card shows
var look := 0.0


func setup() -> void:
	for k in ["seen", "taken", "given"]:
		kept.get_or_add(k, [])
	var pillar := pillar_mesh()
	var paper := StandardMaterial3D.new()
	paper.albedo_color = Color(0.93, 0.89, 0.78)
	paper.roughness = 0.95
	paper.emission_enabled = true
	paper.emission = Color(1.0, 0.86, 0.62)
	paper.emission_energy_multiplier = 0.10
	for h in Edges.HAMLETS:
		var way := Vector2.from_angle(h.way)
		var p: Vector2 = h.at + way * 3.0 + way.orthogonal() * 4.9
		var at: Vector3 = game.ground(p)
		var node := Node3D.new()
		node.position = at - Vector3.UP * 0.05
		var front := -way.orthogonal()          # towards the road
		node.rotation = Vector3(0.02 * sin(p.x), atan2(front.x, front.y), 0.035 * cos(p.y))
		add_child(node)
		var body := part(node, pillar, enamel(Color("152c47"), 1.55), 170.0)
		body.name = "Boite"
		# The letter that sticks out of the slot.
		var sheet := QuadMesh.new()
		sheet.size = Vector2(0.16, 0.11)
		paper.cull_mode = BaseMaterial3D.CULL_DISABLED
		var letter := part(node, sheet, paper, 60.0)
		letter.position = Vector3(0.012, 1.185, 0.243)
		letter.rotation = Vector3(-1.15, 0.12, 0.10)
		game.world.solid(at + Vector3.UP * 0.75, Basis(), Vector3(0.44, 1.5, 0.44))
		boxes[h.id] = {"data": h, "at": at + Vector3.UP * 1.2, "node": node, "letter": letter}
		for s in [-1.0, 1.0]:
			board(h, way * s, h.at - way * s * 41.0 + (way * s).orthogonal() * 5.6)
	refresh()
	if game.auto.has("lettre"):            # captures: the envelope, or the letter once delivered
		var id := String(game.auto.lettre)
		game.later(2.0, (deliver if game.auto.has("ouverte") else take).bind(id))


func enamel(tint: Color, tall: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = Enamel
	m.set_shader_parameter("paint", tint)
	m.set_shader_parameter("tall", tall)
	return m


func part(parent: Node3D, mesh: Mesh, material: Material, reach: float) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = material
	node.visibility_range_end = reach
	parent.add_child(node)
	return node


## A cast pillar box: foot, fluted drum, collar, dome and its knob; the slot and its lip on the +z side.
func pillar_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var profile := [[0.0, 0.250], [0.10, 0.250], [0.125, 0.232], [0.15, 0.212], [0.19, 0.205], [1.04, 0.205], [1.07, 0.222], [1.10, 0.226],
		[1.13, 0.215], [1.15, 0.208], [1.30, 0.208], [1.325, 0.238], [1.35, 0.246], [1.375, 0.242], [1.40, 0.215], [1.45, 0.155], [1.485, 0.085],
		[1.50, 0.050], [1.515, 0.046], [1.53, 0.052], [1.55, 0.040], [1.56, 0.0]]
	var sides := 48
	for i in profile.size() - 1:
		for k in sides:
			var quad := []
			for c in [[i, k], [i + 1, k], [i + 1, k + 1], [i, k + 1]]:
				var a: float = TAU * c[1] / sides
				var row: Array = profile[c[0]]
				var r: float = row[1]
				if row[0] > 0.18 and row[0] < 1.05:          # shallow flutes on the drum
					r += 0.006 * cos(a * 12.0)
				quad.append(Vector3(sin(a) * r, row[0], cos(a) * r))
			for v in [0, 1, 2, 0, 2, 3]:
				st.set_smooth_group(1 if i in [4, 10] else 0)
				st.add_vertex(quad[v])
	# Lip above the slot, the slot itself, the door and its keyhole plate.
	for b in [[Vector3(0, 1.225, 0.222), Vector3(0.25, 0.022, 0.07)], [Vector3(0, 1.165, 0.214), Vector3(0.23, 0.014, 0.05)],
		[Vector3(-0.122, 1.195, 0.205), Vector3(0.016, 0.07, 0.05)], [Vector3(0.122, 1.195, 0.205), Vector3(0.016, 0.07, 0.05)],
		[Vector3(0, 0.62, 0.196), Vector3(0.25, 0.50, 0.026)], [Vector3(0.085, 0.62, 0.212), Vector3(0.045, 0.075, 0.014)],
		[Vector3(-0.13, 0.78, 0.196), Vector3(0.03, 0.06, 0.05)], [Vector3(-0.13, 0.46, 0.196), Vector3(0.03, 0.06, 0.05)]]:
		block(st, b[0], b[1])
	st.generate_normals()
	return st.commit()


func block(st: SurfaceTool, c: Vector3, s: Vector3) -> void:
	st.set_smooth_group(-1)
	for f in [[Vector3.RIGHT, Vector3.UP], [Vector3.LEFT, Vector3.UP], [Vector3.UP, Vector3.BACK], [Vector3.DOWN, Vector3.BACK], [Vector3.BACK, Vector3.UP], [Vector3.FORWARD, Vector3.UP]]:
		var n: Vector3 = f[0]
		var u: Vector3 = f[1]
		var v := n.cross(u)
		var q := [n - u - v, n + u - v, n + u + v, n - u + v]
		for i in [0, 2, 1, 0, 3, 2]:
			st.add_vertex(c + q[i] * s * 0.5)


## The enamelled plate at the edge of a hamlet, facing whoever arrives.
func board(h: Dictionary, way: Vector2, p: Vector2) -> void:
	var node := Node3D.new()
	node.position = game.ground(p) - Vector3.UP * 0.1
	node.rotation = Vector3(0.05 * sin(p.x * 3.0), atan2(-way.x, -way.y), 0.09 * cos(p.y * 2.0))
	add_child(node)
	var font: Font = game.hud.serif
	var wide: float = font.get_string_size(h.name, HORIZONTAL_ALIGNMENT_LEFT, -1, 100).x * 0.0021 + 0.34
	var iron := enamel(Color("3b352c"), 1.0)
	for x in [-wide * 0.36, wide * 0.36]:
		var post := CylinderMesh.new()
		post.top_radius = 0.03
		post.bottom_radius = 0.035
		post.height = 2.1
		var leg := part(node, post, iron, 120.0)
		leg.position = Vector3(x, 1.05, -0.03)
	for layer in [[wide, 0.46, Color("2b4a68"), 0.0], [wide - 0.05, 0.41, Color("d9d0b8"), 0.006]]:
		var plate := BoxMesh.new()
		plate.size = Vector3(layer[0], layer[1], 0.022)
		var face := part(node, plate, enamel(layer[2], 9.0), 190.0)
		face.position = Vector3(0, 1.78, layer[3])
	var words := Label3D.new()
	words.text = h.name
	words.font = font
	words.font_size = 100
	words.pixel_size = 0.0021
	words.modulate = Color("1d2a38")
	words.outline_size = 0
	words.shaded = true
	words.double_sided = false
	words.alpha_cut = Label3D.ALPHA_CUT_OPAQUE_PREPASS
	words.position = Vector3(0, 1.775, 0.019)
	words.visibility_range_end = 120.0
	node.add_child(words)
	game.world.solid(node.position + Vector3.UP * 1.0, Basis(Vector3.UP, node.rotation.y), Vector3(wide * 0.8, 2.0, 0.12))


func refresh() -> void:
	for id in boxes:
		boxes[id].letter.visible = not id in kept.taken


func update(delta: float) -> void:
	look -= delta
	if look > 0.0:
		return
	look = 0.35
	var me := Vector2(game.here().x, game.here().z)
	var now := ""
	for id in boxes:
		if me.distance_to(boxes[id].data.at) < (46.0 if id == here else 36.0):
			now = id
	if now == here:
		return
	here = now
	if here == "" or game.hunting or game.guide.danger():
		return
	var h: Dictionary = boxes[here].data
	if not here in kept.seen:
		kept.seen.append(here)
		game.progress.shards += 25
		game.progress.save()
		game.hud.show_banner(h.name, "Hameau endormi · +25 éclats", "warn")
		game.sfx("relic")


func prompts() -> Array:
	if here == "" or game.hunting:
		return []
	var b: Dictionary = boxes[here]
	for id in LETTERS:
		if LETTERS[id].to == here and id in kept.taken and not id in kept.given:
			return [[b.at, 2.4, 0.3, "Glisser la lettre pour " + soft(LETTERS[id]["for"]), deliver.bind(id)]]
	if not here in kept.taken:
		return [[b.at, 2.4, 0.3, "Prendre la lettre qui dépasse", take.bind(here)]]
	return []


func soft(who: String) -> String:
	return who.left(1).to_lower() + who.substr(1) if who.begins_with("Le ") or who.begins_with("L’") or who.begins_with("Mon ") else who


func take(id: String) -> void:
	kept.taken.append(id)
	game.progress.save()
	refresh()
	game.sfx("mailbox", boxes[here].at)
	paper("letter")
	reading = {"id": id, "open": false}
	game.open_menu("plus_hameaux")


func deliver(id: String) -> void:
	kept.given.append(id)
	game.progress.shards += PAY
	reading = {"id": id, "open": true}
	if kept.given.size() == LETTERS.size() and not "tournee" in game.progress.perks:
		game.progress.perks.append("tournee")
		game.progress.shards += 420
		game.stats = game.progress.stats()
		reading.last = true
	game.progress.save()
	game.sfx("mailbox", boxes[here].at)
	paper("letter_in")
	if reading.get("last", false):
		game.sfx("relic")
	game.open_menu("plus_hameaux")


## The lid first, then the letter.
func paper(what: String) -> void:
	get_tree().create_timer(0.62).timeout.connect(game.sfx.bind(what))


func gestures() -> Array:
	return [["facteur", [], "Une lettre dépasse de la boîte. Quelqu’un l’attend peut-être au hameau suivant", here != "" and not here in kept.taken, not kept.taken.is_empty()]]


func tally() -> Array:
	return [["Hameaux endormis", kept.seen.size(), boxes.size()], ["Lettres portées à bon port", kept.given.size(), LETTERS.size()]]


# ---------------------------------------------------------------- display

func carried() -> Array:
	return kept.taken.filter(func(id: String) -> bool: return not id in kept.given)


func draw(hud) -> void:
	if game.hunting:
		return
	for id in carried():
		var goal: Dictionary = boxes[LETTERS[id].to]
		var far: float = game.here().distance_to(goal.at)
		if far > 6.0:
			hud.compass_marker(goal.at, Color("8fb7dd"), "zone", hud.metres(far))


func draw_map(hud) -> void:
	var goals := carried().map(func(id: String) -> String: return LETTERS[id].to)
	for id in boxes:
		var b: Dictionary = boxes[id]
		if not id in kept.seen and not id in goals:
			continue
		var c: Vector2 = hud.on_map(b.data.at)
		var ink := Color("2b4a68")
		var r := Rect2(c - Vector2(7, 5), Vector2(14, 10))
		if id in goals or not id in kept.taken:
			hud.draw_rect(r, Color("e9e0c8"))
			hud.draw_rect(r, ink, false, 1.5)
			hud.draw_polyline(PackedVector2Array([r.position, c + Vector2(0, 1), r.position + Vector2(14, 0)]), ink, 1.3, true)
			if id in goals:
				hud.draw_arc(c, 13.0, 0, TAU, 24, ink, 1.6, true)
		else:
			hud.draw_rect(Rect2(c - Vector2(3, 3), Vector2(6, 6)), Color(ink, 0.7))
		if hud.view_zoom > 0.8:
			hud.pen_text(b.data.name, c + Vector2(-90, 25), 12, ink, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 180)


func menu_input(_step: int, _side: int, accept: bool, back: bool, _event: InputEvent) -> void:
	if accept or back:
		reading = {}
		game.close_menu()


func draw_menu(hud) -> void:
	if reading.is_empty():
		return
	var l: Dictionary = LETTERS[reading.id]
	var goal: Dictionary = boxes[l.to].data
	hud.draw_rect(Rect2(0, 0, 1280, 720), Color(0, 0, 0, 0.45))
	if reading.open:
		sheet(hud, l, goal)
	else:
		envelope(hud, l, goal)
	hud.draw_set_transform(Vector2.ZERO, 0.0)
	hud.text("Entrée · reprendre la route", Vector2(0, 652), 15, hud.CREAM, hud.bold, HORIZONTAL_ALIGNMENT_CENTER, 1280)


## Sealed: an address, a stamp, a postmark that never got its date.
func envelope(hud, l: Dictionary, goal: Dictionary) -> void:
	var ink := Color("24384f")
	hud.draw_set_transform(Vector2(640, 340), -0.035)
	var r := Rect2(-290, -170, 580, 340)
	hud.draw_rect(Rect2(r.position + Vector2(6, 9), r.size), Color(0, 0, 0, 0.35))
	hud.draw_rect(r, Color("e8dcc0"))
	for i in 5:                                # folds and damp
		hud.draw_circle(Vector2(-250 + i * 131, 150 - (i * 97) % 60), 26.0 + i * 7.0, Color(0.55, 0.42, 0.22, 0.035))
	hud.draw_polyline(PackedVector2Array([r.position, Vector2(0, -34), r.position + Vector2(580, 0)]), Color(ink, 0.10), 1.5, true)
	hud.draw_rect(r, Color(ink, 0.25), false, 1.2)
	hud.draw_multiline_string(hud.serif, Vector2(-120, 22), l["for"] + "\n" + goal.name, HORIZONTAL_ALIGNMENT_LEFT, 380, 27, 3, ink)
	hud.draw_line(Vector2(-120, 68), Vector2(190, 68), Color(ink, 0.35), 1.2, true)
	hud.text("la vallée", Vector2(-120, 92), 17, Color(ink, 0.75), hud.serif)
	# Stamp: the clock tower in its frame, teeth all round.
	var s := Rect2(186, -148, 76, 92)
	hud.draw_rect(s, Color("f1ead8"))
	for i in 10:
		for e in [Vector2(s.position.x + 4 + i * 7.5, s.position.y), Vector2(s.position.x + 4 + i * 7.5, s.end.y)]:
			hud.draw_circle(e, 2.0, Color("e8dcc0"))
		for e in [Vector2(s.position.x, s.position.y + 5 + i * 9.0), Vector2(s.end.x, s.position.y + 5 + i * 9.0)]:
			hud.draw_circle(e, 2.0, Color("e8dcc0"))
	hud.draw_rect(s.grow(-8), Color("6d8fae"))
	hud.draw_circle(Vector2(240, -122), 8.0, Color("f0d9a0"))
	hud.draw_colored_polygon(PackedVector2Array([Vector2(214, -68), Vector2(214, -112), Vector2(222, -128), Vector2(230, -112), Vector2(230, -68)]), Color("33485e"))
	hud.draw_circle(Vector2(222, -106), 4.0, Color("f0d9a0"))
	hud.draw_colored_polygon(PackedVector2Array([Vector2(194, -64), Vector2(194, -72), Vector2(214, -80), Vector2(236, -74), Vector2(254, -80), Vector2(254, -64)]), Color("4d6b4a"))
	for k in 3:
		hud.draw_arc(Vector2(150, -92), 38.0 - k * 9.0, 0.2, TAU - 0.4, 40, Color(0.35, 0.12, 0.08, 0.35), 1.6, true)
	hud.text("pas de levée le dimanche", Vector2(-270, -120), 13, Color(0.45, 0.16, 0.10, 0.7), hud.serif)
	hud.draw_set_transform(Vector2.ZERO, 0.0)
	hud.outlined("Elle n’est pas pour vous. %s est %s." % [goal.name, whereabouts(goal.at)], Vector2(240, 590), 20, hud.CREAM, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 800)


func sheet(hud, l: Dictionary, goal: Dictionary) -> void:
	hud.draw_set_transform(Vector2(640, 340), 0.012)
	var r := Rect2(-300, -190, 600, 380)
	hud.draw_rect(Rect2(r.position + Vector2(6, 9), r.size), Color(0, 0, 0, 0.35))
	hud.draw_rect(r, hud.PAPER.lightened(0.35))
	for y in [-63.0, 63.0]:                    # it was folded in three
		hud.draw_line(Vector2(-300, y), Vector2(300, y), Color(hud.PEN, 0.07), 2.0)
	hud.text(l["for"] + ", " + goal.name, Vector2(-250, -140), 15, hud.RUST, hud.serif, HORIZONTAL_ALIGNMENT_LEFT, 500)
	hud.draw_multiline_string(hud.serif, Vector2(-250, -84), l.text, HORIZONTAL_ALIGNMENT_LEFT, 500, 23, 6, hud.PEN)
	hud.text("— " + l.from, Vector2(-250, 118), 19, hud.PEN, hud.serif, HORIZONTAL_ALIGNMENT_RIGHT, 500)
	hud.text("Lettre %d sur %d · +%d éclats" % [kept.given.size(), LETTERS.size(), PAY], Vector2(-300, 160), 14, hud.RUST, hud.bold, HORIZONTAL_ALIGNMENT_CENTER, 600)
	hud.draw_set_transform(Vector2.ZERO, 0.0)
	var words := "La boîte se referme. Une autre lettre y attend." if not l.to in kept.taken else "La boîte se referme."
	if reading.get("last", false):
		words = "La tournée est faite. Vos jambes la connaissent par cœur : vous courez 6 % plus vite · +420 éclats"
	hud.outlined(words, Vector2(140, 596), 20, hud.CREAM, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 1000)


const SIDES := ["à l’est", "au sud-est", "au sud", "au sud-ouest", "à l’ouest", "au nord-ouest", "au nord", "au nord-est"]

func whereabouts(at: Vector2) -> String:
	var way := at - Vector2(game.here().x, game.here().z)
	return "%s, à %d m" % [SIDES[posmod(roundi(way.angle() / (TAU / 8.0)), 8)], roundi(way.length() / 50.0) * 50]
