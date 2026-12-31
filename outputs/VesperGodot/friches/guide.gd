extends RefCounted
## First steps. Two quiet helpers, both silent for who does not need them:
## - the thread: one line saying what to do next, with its mark on the compass (never during a hunt);
## - the gestures: one short card the first time a movement or a blow would be useful, gone as soon as
##   it has been done. What was learned is kept in progress.lessons; the pause menu can turn all this off.

const LAST := 12.0             # seconds a card stays
const REST := 5.0              # quiet time between two cards
const TRIES := 3               # shown that many times without being done: the hunter does not want it

var game
var now := {}                  # card on screen: {id, keys, text, age, out}
var quiet := 6.0
var shown := {}                # id -> times shown
var looked := 0.0
var walked := 0.0
var last_at := Vector3.INF
var hits := 0
var last_hit_at := -10.0
var opened := {}               # menus opened since the start


func setup(owner) -> void:
	game = owner


func on() -> bool:
	return game.progress.tips


# ---------------------------------------------------------------- the thread

## What to do next: {text, at (Vector3, INF for none)}. Empty during a hunt or when everything is done.
func goal() -> Dictionary:
	var p = game.progress
	if not on() or game.hunting or not game.quest.is_empty() or game.bells.playing:
		return {}
	var spots: Dictionary = game.world.camp_points
	if p.cleared.is_empty():
		return {"text": "Lire le tableau des chasses", "at": spots.get("board", Vector3.INF)}
	if p.owned_talismans.is_empty():
		for t in p.TALISMANS:
			if p.can_forge(t.id):
				return {"text": "Forger un premier talisman", "at": spots.get("forge", Vector3.INF)}
	for c in game.classes:
		if c == game.class_data() and p.can_improve(c.key) and int(p.arms.get(c.key, 0)) == 0:
			return {"text": "Faire refaire son arme à la forge", "at": spots.get("forge", Vector3.INF)}
	for q in p.QUESTS:
		if p.unlocked(q) and not p.cleared.has(q.id):
			return {"text": "Au tableau : « %s »" % q.title, "at": spots.get("board", Vector3.INF)}
	if p.cleared.has("q4") and not p.vespers:
		return {"text": "Au sud, les ronces de la Grande Cloche ont séché", "at": game.zone_center("cloche")}
	return {}


# ---------------------------------------------------------------- the gestures

func danger() -> bool:
	for b in game.beasts:
		if is_instance_valid(b) and b.state in game.COMBAT_STATES and game.here().distance_to(b.global_position) < 26.0:
			return true
	return false


## Order matters: what saves a life first, what is pleasant last.
func gestures() -> Array:
	var p = game.player
	var fight := danger()
	var names := []
	for a in p.kit.abilities:
		names.append(String(a.name))
	var high: float = p.global_position.y - game.world.terrain.height(p.global_position.x, p.global_position.z)
	return game.plus.gestures() + [
		["potion", ["1"], "Boire une potion", p.hp < p.max_hp * 0.45 and int(game.bag.get("potion", 0)) > 0, p.drink_left > 0.0],
		["dash", ["Maj"], "Esquiver : rien ne vous touche pendant l’élan", fight, p.dash_left > 0.0],
		["ultimate", ["F"], "Ultime prêt : " + String(p.kit.ultimate.name), p.ultimate >= 100.0, p.ultimate < 100.0 and shown.has("ultimate")],
		["weak", ["Clic"], "Viser la tête et ce qui brille : les coups y comptent bien plus", hits >= 5, p.last_hit.weak],
		["abilities", ["A", "E"], "Techniques : " + " et ".join(names), fight, p.cooldowns[0] > 0.0 or p.cooldowns[1] > 0.0],
		["parry", ["X"], "Parer juste avant le coup : la bête chancelle", fight and has("dash"), p.parry_left > 0.0],
		["glide", ["Espace"], "Maintenir en tombant : planer", p.state == "air" and p.velocity.y < -4.0 and high > 7.0, p.state == "glide"],
		["climb", [], "Avancer contre le lierre pour l’escalader", ivy_near(), p.state == "climb"],
		["grapple", ["G"], "Lancer le grappin vers ce que l’on vise", walked > 60.0 and not fight and bool(p.grapple_target().get("anchor", false)), p.hook.state == "attached"],
		["map", ["Tab"], "Ouvrir la carte : les avant-postes découverts servent au voyage", not game.quest.is_empty() and walked > 25.0, opened.has("map")],
		["jump", ["Espace"], "Sauter, puis encore une fois en l’air", walked > 30.0, p.state == "air" and p.air_jumps == 0],
		["slide", ["C"], "Glisser en pleine course", p.sprint_time > 5.0, p.state == "slide"],
	]


func has(id: String) -> bool:
	return id in game.progress.lessons


func ivy_near() -> bool:
	var at: Vector3 = game.here()
	var ahead: Vector3 = -game.cam.global_basis.z
	for w in game.world.climb_walls:
		var to: Vector3 = w.center - at
		if absf(to.x) < 14.0 and absf(to.z) < 14.0 and absf(to.dot(w.normal)) < 5.0 and absf(to.dot(w.side)) < w.half_w and ahead.dot(w.normal) < -0.5:
			return true
	return false


func learn(id: String) -> void:
	if not has(id):
		game.progress.lessons.append(id)
		game.progress.save()


func update(delta: float) -> void:
	var p = game.player
	if p == null or not on() or not "kit" in p:
		now = {}
		return
	var at: Vector3 = game.here()
	if last_at.is_finite() and at.distance_to(last_at) < 3.0:
		walked += at.distance_to(last_at)
	last_at = at
	if p.last_hit.time > last_hit_at:
		last_hit_at = p.last_hit.time
		hits = 0 if p.last_hit.weak else hits + 1
	if not now.is_empty():
		now.age += delta
		if now.out > 0.0:
			now.out += delta
			if now.out > 0.6:
				now = {}
				quiet = REST
			return
	quiet -= delta
	looked -= delta
	if looked > 0.0:
		return
	looked = 0.15
	if game.menu != "" or not game.input_enabled:
		return
	var list := gestures()
	for g in list:
		if g[4]:                                  # done, asked or not
			learn(g[0])
	if not now.is_empty():
		if has(now.id) or now.age > LAST:
			now.out = 0.01
			if not has(now.id) and int(shown.get(now.id, 0)) >= TRIES:
				learn(now.id)
		return
	if quiet > 0.0:
		return
	for g in list:
		if g[3] and not has(g[0]):
			shown[g[0]] = int(shown.get(g[0], 0)) + 1
			now = {"id": g[0], "keys": g[1], "text": g[2], "age": 0.0, "out": 0.0}
			return
