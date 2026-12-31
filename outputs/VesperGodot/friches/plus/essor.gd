extends "res://friches/plus/ajout.gd"
## The Refuge grows. Eight things come one after the other as the hunter wins, helps and rings the great bell, and
## stay for good. Nothing is announced on the spot: one comes back, and the village has put something up.
## What is built: plus/essor/fete.gd. Everything goes away with the name "essor" in plus.gd LIST.

const Feast := preload("res://friches/plus/essor/fete.gd")
## key, what calls for it, how many, what is said on coming back.
const STEPS := [
	["fanions", "hunts", 1, "Au Refuge, on a tendu des fanions d’une rive à l’autre. Quelqu’un a raconté ta chasse."],
	["etal", "errands", 1, "Une marchande de miel s’est installée sur la place. Elle s’appelle Odile."],
	["mat", "hunts", 2, "Un mât peint se dresse sur la place. Un ruban par grande chasse, et il reste de la place."],
	["quais", "errands", 2, "Les quais sont en fleurs. Personne n’avoue."],
	["enfants", "hunts", 3, "Des enfants courent sur la place. L’un d’eux joue ton rôle, assez mal."],
	["barque", "errands", 4, "Une barque de marché remonte le canal, avec beaucoup de salades."],
	["bal", "hunts", 5, "Le soir, il y a de la musique sur la place. Trois musiciens, une estrade, et des planches qui tiennent."],
	["lanternes", "vespers", 1, "Depuis les vêpres, on pose une lanterne sur l’eau pour chaque absent, et on en lâche une pour chaque retour."],
]
const AWAY := 115.0                # what is new is put up while the hunter is out of sight

var feast
var building := false
var rising := false
var day := -1
var wait := 2.0
var tell := 0.0


func setup() -> void:
	kept.get_or_add("told", [])
	kept.get_or_add("up", [])
	day = game.progress.day
	var home = game.world.sites.find("refuge")
	if home == null:
		return
	feast = Feast.new()
	feast.begin(game.world, {"key": "essor", "name": "Le Refuge", "at": home.place.at, "radius": home.place.radius, "region": "", "kind": "village", "y": 0.0})
	feast.plan()


func _exit_tree() -> void:
	if feast and feast.body.is_valid():
		PhysicsServer3D.free_rid(feast.body)


## What the hunter has done so far.
func score(what: String) -> int:
	match what:
		"hunts":
			var n := 0
			for id in 7:
				n += int(game.progress.slain.get(str(id), 0))
			return n
		"errands":
			return game.progress.errands.values().filter(func(e) -> bool: return e is Dictionary and e.get("state", "") == "done").size()
	return 1 if game.progress.vespers else 0


func earned() -> Array:
	if game.auto.has("essor"):         # essor=8: all; essor=35: only the third and the fifth
		var a := str(game.auto.essor)
		return STEPS.filter(func(s: Array) -> bool: return a == "8" or str(STEPS.find(s) + 1) in a)
	return STEPS.filter(func(s: Array) -> bool: return s[0] in kept.up or score(s[1]) >= s[2])


func update(delta: float) -> void:
	if feast == null or feast.doc.is_empty() or not feast.home.built:
		return
	var eye: Vector3 = game.cam.global_position
	var d := Vector2(eye.x, eye.z).distance_to(feast.home.place.at)
	if not feast.built:
		if not building:
			build()
		return
	feast.hide_all(d > 520.0)
	if d < 260.0:
		feast.update(game.cam, delta)
	wait -= delta
	if wait > 0.0 or rising:
		return
	wait = 1.0
	var new_day: bool = game.progress.day != day
	var hunts := score("hunts")
	feast.hunts = hunts if not game.auto.has("essor") else maxi(hunts, 9)
	for s in earned():
		if not feast.up.has(s[0]) and (d > AWAY or new_day or s[0] in kept.up):
			rise(s[0])
			return
	day = game.progress.day
	announce(d)


func build() -> void:
	building = true
	feast.clock = Time.get_ticks_usec()
	await feast.build()
	for s in earned():                 # what stood yesterday still stands
		if s[0] in kept.up or game.auto.has("essor"):
			await feast.raise_stage(s[0], score("hunts"))
	feast.built = true


func rise(name: String) -> void:
	rising = true
	feast.clock = Time.get_ticks_usec()
	await feast.raise_stage(name, score("hunts"))
	if not name in kept.up:
		kept.up.append(name)
		game.progress.save()
	rising = false


## One line on coming back, never two at a time.
func announce(d: float) -> void:
	tell -= 1.0
	if d > 62.0 or tell > 0.0 or game.hunting or game.menu != "" or game.auto.has("essor"):
		return
	for s in STEPS:
		if feast.up.has(s[0]) and not s[0] in kept.told:
			kept.told.append(s[0])
			game.notify(s[3], "good")
			game.progress.save()
			tell = 16.0
			return


func tally() -> Array:
	return [["Le Refuge s’embellit", kept.up.size(), STEPS.size()]]
