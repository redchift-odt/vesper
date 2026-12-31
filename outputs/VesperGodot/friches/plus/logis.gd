extends "res://friches/plus/ajout.gd"
## The hunter's home: a houseboat moored in Le Refuge, one room, a stove, a window on the canal. Bare on the first
## evening; every great beast, every watercolour, every portrait and a few neighbours furnish it as the game goes.
## The boat itself: plus/logis/peniche.gd. Everything here goes away with its name in plus.gd LIST.

const Boat := preload("res://friches/plus/logis/peniche.gd")
const Pages := preload("res://friches/plus/vues/pages.gd")
const Classes := preload("res://friches/classes.gd")
const Evening := preload("res://friches/sites/chemins/veillee.gd")
const BUILD := 260.0               # metres from which it is built, then kept
const LARGE := 7                   # great species, ids 0 to 6

## What is engraved, more or less, under each trophy.
const WORDS := [
	"Défense de Broussard. La mousse a tenu à venir avec.",
	"Lames de Verrelame. Ne pas ranger avec les verres.",
	"Rameau de la Couronne-Ronce. Il fleurit quand il veut, surtout en hiver.",
	"Aile de Vouivre. Les jours d’orage, elle fait de l’air toute seule.",
	"Pierre goûtée par un Mange-Pierre. Visiblement, il a trouvé mieux.",
	"Pince de Porte-Épave. Elle tenait déjà la perle. On n’a pas insisté.",
	"Scorie du Braisard. Elle est encore tiède. Très bien pour les mains.",
]
## Said once, the first time one comes in after the neighbours have been by.
const NEWS := ["",
	"Salomé a cousu des rideaux. « Des chutes », dit le mot. Il y en a sept mètres.",
	"Mira a pendu ses herbes, Basile a laissé trois casseroles. Personne n’avoue pour les livres.",
	"Lison a mis des plantes, Tao une banderole, Éloi un auvent sur le toit. La péniche s’est remplie toute seule."]
const THOUGHTS := [
	["Le canal passe sous la fenêtre sans rien demander.", "Il va à la mer. Il a tout son temps, et le tien."],
	["Un bateau rentre à la perche.", "On ne voit que la lanterne, puis la main, puis plus rien."],
	["En face, quelqu’un ferme un volet, puis le rouvre.", "Il devait manquer un bout de la soirée."],
	["L’eau écrit sur le plafond.", "Tu n’as jamais su lire cette écriture-là, et c’est très bien."],
	["Demain, il y aura une bête, une piste, du vent.", "Ce soir il y a un poêle."],
	["Les gens d’avant avaient des horloges partout.", "Ici, c’est l’ombre du pont qui dit l’heure. Elle n’est jamais pressée."],
	["Une bouilloire, deux tasses.", "Tu n’attends personne. Mais on ne sait jamais, avec ce quai."],
]

var boat
var building := false
var clock := 0.0
var level := 0
var seat
var caption := ""
var caption_left := 0.0
var looked := -1
var home := Vector3.ZERO           # the foot of the stair on the quay


func setup() -> void:
	boat = Boat.new()
	boat.begin(game.world, {"key": "logis", "name": "L’Entre-deux", "at": Boat.AT, "radius": 7.0, "region": "", "kind": "home", "y": 0.0})
	boat.plan()
	home = boat.mark("marche").at if not boat.doc.is_empty() else Vector3(Boat.AT.x, 1.06, Boat.AT.y)
	seat = Evening.new()
	add_child(seat)


func _exit_tree() -> void:
	if boat and boat.body.is_valid():
		PhysicsServer3D.free_rid(boat.body)


func build() -> void:
	building = true
	boat.clock = Time.get_ticks_usec()
	await boat.build()
	boat.built = true
	building = false
	settle()


## How much of a home it is: bare, then after one, three and six victories.
func reach() -> int:
	if game.auto.has("foyer"):
		return int(game.auto.foyer)
	var hunts := 0
	for id in game.progress.cleared:
		hunts += int(game.progress.cleared[id])
	var kinds := beaten().size()
	return 3 if hunts >= 6 or kinds >= 5 else (2 if hunts >= 3 or kinds >= 3 else (1 if hunts >= 1 or kinds >= 1 else 0))


## Ids of the great beasts already beaten.
func beaten() -> Array:
	if game.auto.has("trophees"):
		return range(int(game.auto.trophees))
	var out := []
	for id in LARGE:
		if int(game.progress.slain.get(str(id), 0)) > 0:
			out.append(id)
	return out


## Puts on the shelves and the walls what belongs there today.
func settle() -> void:
	if not boat.built or boat.doc.is_empty():
		return
	level = reach()
	boat.furnish(beaten(), level)
	var book = game.plus.find("carnet")
	var paths := []
	for i in Pages.PAGES.size():
		var id: String = Pages.PAGES[i].id
		var got: bool = (book != null and book.found(id)) or i < int(game.auto.get("aquarelles", 0))
		paths.append("res://friches/plus/vues/%s.webp" % id if got else "")
	boat.hang("tableaux", paths)
	var camera = game.plus.find("photo")
	var portraits := []
	if camera:                         # the best ones first: names given by photo.gd (b0, f_stag...)
		var shots: Dictionary = camera.kept.get("shots", {})
		var best := shots.keys()
		best.sort_custom(func(a, b) -> bool: return int(shots[a]) > int(shots[b]) if int(shots[a]) != int(shots[b]) else String(a) < String(b))
		for id in best:
			var p: String = camera.portrait_path(id)
			if portraits.size() < 8 and FileAccess.file_exists(p):
				portraits.append(p)
	for i in int(game.auto.get("portraits", 0)):       # captures
		portraits.append("res://friches/plus/vues/%s.webp" % Pages.PAGES[11 - i].id)
	while portraits.size() < 8:
		portraits.append("")
	boat.hang("portraits", portraits)
	var hero: Dictionary = Classes.CLASSES[game.progress.class_index]
	boat.rest_weapon(hero.model, game.player.weapon_tier() if game.player else 0)


func update(delta: float) -> void:
	if boat == null or boat.doc.is_empty():
		return
	var eye: Vector3 = game.cam.global_position
	var d := Vector2(eye.x, eye.z).distance_to(Boat.AT)
	boat.host.visible = d < BUILD * 1.3
	if not boat.built:
		if d < BUILD and not building:
			build()
		return
	if d < 110.0:
		boat.update(game.cam, delta)
		boat.listen(eye)
	clock -= delta
	if clock <= 0.0:
		clock = 2.0
		if d < 60.0:
			settle()
	greet(eye, d)
	read(eye, delta)


func greet(eye: Vector3, d: float) -> void:
	if not kept.has("vu") and d < 24.0 and eye.y < 6.0 and not game.hunting:
		kept.vu = true
		game.notify("Une péniche est amarrée là, avec ton nom sur la porte : « L’Entre-deux ».", "good")
		game.progress.save()
	if not boat.inside(eye):
		return
	if not kept.has("entre"):
		kept.entre = true
		kept.foyer = level
		game.hud.show_banner("L’Entre-deux", "Un lit, un poêle, une fenêtre. Le village l’a gardée pour toi, sans dire depuis quand.", "good")
		game.progress.save()
	elif level > int(kept.get("foyer", 0)):
		kept.foyer = level
		game.hud.show_banner("Du monde est passé", NEWS[level], "good")
		game.progress.save()


## Standing before the shelf, one reads the label of what one looks at.
func read(eye: Vector3, delta: float) -> void:
	caption_left = maxf(caption_left - delta, 0.0)
	if not boat.inside(eye):
		return
	var fwd: Vector3 = -game.cam.global_basis.z
	var best := 0.972
	var which := -1
	for i in LARGE:
		var n: Node3D = boat.moving["trophee_%d" % i]
		if not n.visible:
			continue
		var way: Vector3 = n.global_position + Vector3(0, 0.12, 0) - eye
		if way.length() < 2.4 and fwd.dot(way.normalized()) > best:
			best = fwd.dot(way.normalized())
			which = i
	if which >= 0:
		caption = WORDS[which]
		caption_left = 0.6


func draw(hud) -> void:
	if caption_left <= 0.0 or seat.sitting():
		return
	var a := clampf(caption_left / 0.4, 0.0, 1.0)
	hud.text(caption, Vector2(241, 561), 17, Color(0, 0, 0, 0.6 * a), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 800)
	hud.text(caption, Vector2(240, 560), 17, Color(hud.CREAM, a), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 800)


func prompts() -> Array:
	if boat == null or not boat.built or boat.doc.is_empty() or seat.sitting():
		return []
	var here: Vector3 = game.here()
	if here.distance_squared_to(boat.shift + Vector3(0, Boat.FLOOR, 0)) > 100.0 or here.y > 0.3:
		return []
	return [
		[boat.mark("lit").at + Vector3(0, -0.4, 0), 2.1, 0.25, "Dormir", func() -> void: game.open_menu("rest")],
		[boat.mark("table").at + Vector3(0, -0.5, 0), 2.0, 0.35, "Ouvrir le carnet", open_book],
		[boat.mark("assise").at + Vector3(0, -0.2, 0), 1.9, 0.35, "S’asseoir à la fenêtre", sit],
	]


func open_book() -> void:
	if game.plus.find("carnet"):
		game.open_menu("plus_carnet")


## The window by the door: one sits, the water goes by, and so does the hour.
func sit() -> void:
	if game.hunting or game.guide.danger():
		game.notify("Pas maintenant.", "warn")
		return
	var from: Vector3 = boat.mark("assise").at + Vector3(0, 0.60, 0)
	var to: Vector3 = boat.aboard(-14.0, 1.6, 12.0)
	var k := int(kept.get("fenetre", 0))
	kept.fenetre = k + 1
	seat.sit(game, Transform3D(Basis(), from).looking_at(to, Vector3.UP), THOUGHTS[k % THOUGHTS.size()])


func tally() -> Array:
	return [["Trophées à la péniche", beaten().size(), LARGE]]


func draw_map(hud) -> void:
	if not kept.has("vu"):
		return
	var c: Vector2 = hud.on_map(Boat.AT)
	hud.draw_polyline(PackedVector2Array([c + Vector2(-6, 1), c + Vector2(0, -6), c + Vector2(6, 1), c + Vector2(4.5, 1), c + Vector2(4.5, 6), c + Vector2(-4.5, 6), c + Vector2(-4.5, 1), c + Vector2(-6, 1)]), hud.RUST, 1.6, true)
	if hud.view_zoom > 0.8:
		hud.pen_text("chez toi", c + Vector2(-60, 20), 12, hud.RUST, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 120)
