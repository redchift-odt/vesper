extends RefCounted
## Hunter's progress for Les Friches (first person): materials, éclats, cleared hunts, the
## talismans forged from Vesper's original shop items, the satchel of consumables, the
## relics and vistas found, and settings. Saved in user://friches.cfg.

var path := "user://friches.cfg"       # automated captures use another file
const SLOTS := 3
const Village := preload("res://friches/village.gd")
const Classes := preload("res://friches/classes.gd")

const LABELS := {
	"broussard_cuir": "Cuir moussu",
	"broussard_defense": "Défense de Broussard",
	"seve_vive": "Sève vive",
	"verrelame_ecaille": "Écaille prismatique",
	"verrelame_eclat": "Éclat de verre",
	"verrelame_queue": "Queue tranchante",
	"prisme_pur": "Prisme pur",
	"ronce_ecorce": "Écorce ancienne",
	"ronce_bois": "Bois fleuri",
	"coeur_ronce": "Cœur de Ronce",
	"vouivre_membrane": "Membrane irisée",
	"vouivre_croc": "Croc de vouivre",
	"oeil_orage": "Œil d’orage",
	"carapace_pierre": "Carapace de pierre",
	"mandibule": "Mandibule",
	"ambre_fossile": "Ambre fossile",
	"porte_epave_carapace": "Carapace de cuivre",
	"porte_epave_pince": "Pince maîtresse",
	"perle_brume": "Perle de brume",
	"braisard_cuir": "Cuir de braise",
	"braisard_crete": "Crête de scories",
	"coeur_fourneau": "Cœur de fourneau",
	"fibre_lierre": "Fibre de lierre",
	"os_leger": "Os léger",
	"herbe_soin": "Herbe de soin",
	"champignon_bleu": "Champignon bleu",
	"cuivre_rouille": "Cuivre rouillé",
	"cristal_eau": "Cristal d’eau",
	"miel_sauvage": "Miel sauvage",
}
const RARE := ["seve_vive", "prisme_pur", "coeur_ronce", "oeil_orage", "ambre_fossile", "perle_brume", "coeur_fourneau"]

const CONSUMABLES := {
	"potion": {"name": "Potion", "text": "Rend 90 PV.", "cost": {"herbe_soin": 2}, "max": 10},
	"grande_potion": {"name": "Grande potion", "text": "Rend 200 PV.", "cost": {"herbe_soin": 1, "miel_sauvage": 1}, "max": 5},
	"bomb": {"name": "Bombe de cuivre", "text": "Lancée, explose pour 160 dégâts.", "cost": {"cuivre_rouille": 1, "champignon_bleu": 1}, "max": 5},
}
const QUICK := ["potion", "grande_potion", "bomb"]

## Hunts. "zone" is a world ZONES key (city) or a place of the great map (atlas/plan.json).
const QUESTS := [
	{
		"id": "q0", "species": 0, "requires": "", "zone": "plaza",
		"title": "La bête de la Grand-Place",
		"brief": "Un Broussard a pris ses quartiers sous le grand arbre de la place. Il retourne les pavés et charge tout ce qui bouge.",
		"reward": 600, "limit": 1500.0,
	},
	{
		"id": "q1", "species": 1, "requires": "q0", "zone": "tunnels",
		"title": "Verre et lames",
		"brief": "Dans les tunnels de verre des Serres, quelque chose tranche les lianes au ras des vitres. On parle d’un fauve fait de verre, qu’on ne voit que lorsqu’il bouge.",
		"reward": 850, "limit": 2100.0,
	},
	{
		"id": "q5", "species": 5, "requires": "q1", "zone": "greve",
		"title": "La timonerie qui marche",
		"brief": "À Port Azur, une cabine de navire change de place à chaque marée. Le soir, une lumière s’y promène derrière la vitre. Personne n’est à la barre.",
		"reward": 1000, "limit": 2100.0,
	},
	{
		"id": "q2", "species": 4, "requires": "q1", "zone": "gazometre",
		"title": "Ce qui ronge les Fonderies",
		"brief": "Le gazomètre penche d’un degré par semaine. Quelque chose de cuirassé creuse sous ses fondations et remonte au grand jour pour manger la pierre.",
		"reward": 1100, "limit": 2100.0,
	},
	{
		"id": "q6", "species": 6, "requires": "q2", "zone": "gazometre", "hour": 20.6,
		"title": "Le dernier feu des Fonderies",
		"brief": "Les hauts fourneaux sont froids depuis un siècle, et pourtant quelque chose y rougeoie la nuit. On dit que la pluie le met de mauvaise humeur, et qu’elle le rend plus tendre.",
		"reward": 1250, "limit": 2100.0,
	},
	{
		"id": "q3", "species": 3, "requires": "q2", "zone": "lande",
		"title": "L’orage sur la lande",
		"brief": "Une vouivre a pris les éoliennes pour perchoir. Ses ailes chantent avant chaque piqué : écoutez-les, et trouvez de quoi vous abriter.",
		"reward": 1400, "limit": 2100.0,
	},
	{
		"id": "q4", "species": 2, "requires": "q3", "zone": "clairiere",
		"title": "La Couronne-Ronce",
		"brief": "Au cœur du Berceau, la forêt avance d’un pas chaque nuit. Le vieux cerf qui la porte attend au milieu des pierres levées.",
		"reward": 2000, "limit": 2400.0,
	},
]

## Conditions a contract may come with.
const TWISTS := [
	{"title": "Contrat de jour", "brief": "La bête a pris un territoire qui n’est pas le sien. Rien de spécial, dit l’affiche. L’affiche ment souvent.", "pay": 1.0},
	{"title": "Chasse au clair de lune", "brief": "Elle ne se montre que la nuit. On partira au soir, à la lanterne et à l’oreille.", "pay": 1.35, "hour": 22.0},
	{"title": "Sous l’orage", "brief": "L’eau couvre les bruits et la boue garde les traces. La bête est nerveuse, le ciel aussi.", "pay": 1.4, "weather": "orage"},
	{"title": "Dans la brume", "brief": "On n’y voit pas à vingt pas. C’est vrai pour vous comme pour elle.", "pay": 1.3, "weather": "brume"},
	{"title": "Avant midi", "brief": "Le chemin doit rouvrir vite. Quinze minutes, pas une de plus, et double part de trophées.", "pay": 1.2, "limit": 1080.0, "loot": 2},
]

## Talismans: Vesper's original shop items, forged from hunt materials. "stat" keys match
## game.stats in CONTRAT.md; multipliers are added to 1.0, the others added to 0.
## Lasting gifts of the valley (names kept in perks).
const GIFTS := {
	"carnet4": {"max_hp": 25.0}, "carnet8": {"weak_point": 0.15}, "vents": {"glide": -0.18}, "echos": {"cooldown": -0.10},
	"baume": {"regen": 2.0}, "semelles": {"speed": 0.05}, "volume": {"ability": 0.08}, "alliage": {"damage": 0.05}, "corde": {"ultimate": 0.15}, "tournee": {"speed": 0.06},
}

const TALISMANS := [
	{"id": "hellfire", "name": "Hellfire", "text": "+23 % de dégâts des tirs", "stat": {"damage": 0.23},
		"cost": {"broussard_defense": 2, "broussard_cuir": 2}, "price": 300},
	{"id": "escapement", "name": "Escapement", "text": "+28 % de cadence", "stat": {"fire_rate": 0.28},
		"cost": {"mandibule": 2, "cuivre_rouille": 3}, "price": 400},
	{"id": "sixth_chamber", "name": "Sixth chamber", "text": "+50 % de chargeur", "stat": {"magazine": 0.5},
		"cost": {"carapace_pierre": 2, "os_leger": 3}, "price": 260},
	{"id": "hawkeye", "name": "Hawkeye", "text": "Points faibles ×1,6 de plus", "stat": {"weak_point": 0.6},
		"cost": {"verrelame_eclat": 3, "cristal_eau": 2}, "price": 500},
	{"id": "iron_mantle", "name": "Iron mantle", "text": "+110 PV maximum", "stat": {"max_hp": 110.0},
		"cost": {"broussard_cuir": 3, "porte_epave_carapace": 2}, "price": 380},
	{"id": "blood_jade", "name": "Blood jade", "text": "Soigne de 11 % des dégâts de tir", "stat": {"lifesteal": 0.11},
		"cost": {"perle_brume": 1, "vouivre_croc": 2}, "price": 600},
	{"id": "fleetfoot", "name": "Fleetfoot", "text": "+20 % de vitesse, esquive plus longue", "stat": {"speed": 0.2},
		"cost": {"fibre_lierre": 4, "os_leger": 2}, "price": 240},
	{"id": "green_tonic", "name": "Green tonic", "text": "Régénère 7 PV par seconde", "stat": {"regen": 7.0},
		"cost": {"herbe_soin": 4, "ronce_ecorce": 2, "seve_vive": 1}, "price": 420},
	{"id": "grimoire", "name": "Grimoire", "text": "+40 % de dégâts des techniques", "stat": {"ability": 0.4},
		"cost": {"braisard_crete": 2, "verrelame_ecaille": 2}, "price": 480},
	{"id": "borrowed_time", "name": "Borrowed time", "text": "−25 % de recharge des techniques", "stat": {"cooldown": -0.25},
		"cost": {"vouivre_membrane": 2, "ambre_fossile": 1}, "price": 520},
	{"id": "storm_coil", "name": "Storm coil", "text": "Un tir sur cinq lance un arc de 55", "stat": {"storm_coil": true},
		"cost": {"oeil_orage": 1, "cuivre_rouille": 4}, "price": 700},
	{"id": "eclipse", "name": "Eclipse", "text": "+50 % de charge de l’ultime", "stat": {"ultimate": 0.5},
		"cost": {"coeur_ronce": 1, "prisme_pur": 1, "coeur_fourneau": 1}, "price": 650},
	{"id": "lodestone", "name": "Lodestone", "text": "Grappin : +10 m, prêt deux fois plus tôt", "stat": {"grapple": 10.0},
		"cost": {"limaille": 3, "ecaille_fer": 2, "cuivre_rouille": 2}, "price": 340},
	{"id": "low_tide", "name": "Low tide", "text": "−15 % de dégâts reçus, nage bien plus vite", "stat": {"defense": 0.15, "swim": 0.6},
		"cost": {"chitine": 3, "varech": 2}, "price": 360},
]

var materials := {}
var shards := 0
var cleared := {}
var owned_talismans: Array = []
var equipped: Array = []
var bag := {"potion": 5, "grande_potion": 1, "bomb": 2}
var class_index := 0
var relics_found: Array = []
var vistas_found: Array = []
var quality := 2
var sharp := 1.0                 # share of the screen's resolution the valley is drawn at
var tuned := false               # the settings of this machine were found (tune.gd)
var sensitivity := 1.0
var volume := 0.8
var seen_intro := false
var lessons: Array = []                # gestures learned (guide.gd)
var tips := true                       # show the next goal and the cards of guide.gd
var plus := {}                         # what each addition of plus/ keeps
var arms := {}                         # class key -> state of its weapon: 0 as found, 1, 2 (classes.gd UPGRADES)
var vespers := false                   # the great bell has been rung: the others answer every evening
var seen := PackedByteArray()          # discovery grid of journey.gd
var places_found: Array = []
var regions_found: Array = []
var slain := {}                        # species id (as text) -> count
var errands := {}                      # errand id -> {state: "open" | "done", from: slain count at the start}
var perks: Array = []
var meal := ""
var meal_left := 0.0                   # seconds of play
var day := 0                           # contracts change every morning
var hour := 16.4


func load_save() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(path) != OK:
		return
	materials = cfg.get_value("hunter", "materials", {})
	shards = cfg.get_value("hunter", "shards", 0)
	cleared = cfg.get_value("hunter", "cleared", {})
	owned_talismans = cfg.get_value("hunter", "talismans", [])
	equipped = cfg.get_value("hunter", "equipped", [])
	bag = cfg.get_value("hunter", "bag", bag)
	class_index = cfg.get_value("hunter", "class", 0)
	relics_found = cfg.get_value("hunter", "relics", [])
	vistas_found = cfg.get_value("hunter", "vistas", [])
	seen_intro = cfg.get_value("hunter", "seen_intro", false)
	vespers = cfg.get_value("journey", "vespers", false)
	arms = cfg.get_value("hunter", "arms", {})
	lessons = cfg.get_value("hunter", "lessons", [])
	tips = cfg.get_value("controls", "tips", true)
	plus = cfg.get_value("journey", "plus", {})
	seen = cfg.get_value("journey", "seen", seen)
	places_found = cfg.get_value("journey", "places", [])
	regions_found = cfg.get_value("journey", "regions", [])
	slain = cfg.get_value("journey", "slain", {})
	errands = cfg.get_value("journey", "errands", {})
	perks = cfg.get_value("journey", "perks", [])
	meal = cfg.get_value("journey", "meal", "")
	meal_left = cfg.get_value("journey", "meal_left", 0.0)
	day = cfg.get_value("journey", "day", 0)
	hour = cfg.get_value("journey", "hour", 16.4)
	quality = clampi(cfg.get_value("video", "quality", 2), 0, 2)
	sharp = clampf(cfg.get_value("video", "sharp", 1.0), 0.5, 1.0)
	tuned = cfg.get_value("video", "tuned", cfg.has_section_key("video", "quality"))
	sensitivity = cfg.get_value("controls", "sensitivity", 1.0)
	volume = cfg.get_value("audio", "volume", 0.8)
	equipped = equipped.filter(func(id): return id in owned_talismans).slice(0, SLOTS)


func save() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("hunter", "materials", materials)
	cfg.set_value("hunter", "shards", shards)
	cfg.set_value("hunter", "cleared", cleared)
	cfg.set_value("hunter", "talismans", owned_talismans)
	cfg.set_value("hunter", "equipped", equipped)
	cfg.set_value("hunter", "bag", bag)
	cfg.set_value("hunter", "class", class_index)
	cfg.set_value("hunter", "relics", relics_found)
	cfg.set_value("hunter", "vistas", vistas_found)
	cfg.set_value("hunter", "seen_intro", seen_intro)
	cfg.set_value("journey", "vespers", vespers)
	cfg.set_value("hunter", "arms", arms)
	cfg.set_value("hunter", "lessons", lessons)
	cfg.set_value("controls", "tips", tips)
	cfg.set_value("journey", "plus", plus)
	cfg.set_value("journey", "seen", seen)
	cfg.set_value("journey", "places", places_found)
	cfg.set_value("journey", "regions", regions_found)
	cfg.set_value("journey", "slain", slain)
	cfg.set_value("journey", "errands", errands)
	cfg.set_value("journey", "perks", perks)
	cfg.set_value("journey", "meal", meal)
	cfg.set_value("journey", "meal_left", meal_left)
	cfg.set_value("journey", "day", day)
	cfg.set_value("journey", "hour", hour)
	cfg.set_value("video", "quality", quality)
	cfg.set_value("video", "sharp", sharp)
	cfg.set_value("video", "tuned", tuned)
	cfg.set_value("controls", "sensitivity", sensitivity)
	cfg.set_value("audio", "volume", volume)
	cfg.save(path)


## A new game keeps the settings. The old save is never thrown away: it is set aside as friches_<date>.cfg.
func start_over() -> void:
	DirAccess.rename_absolute(path, path.replace(".cfg", "_%s.cfg" % Time.get_datetime_string_from_system().replace(":", "-")))
	var cfg := ConfigFile.new()
	cfg.set_value("controls", "tips", tips)
	cfg.set_value("controls", "sensitivity", sensitivity)
	cfg.set_value("video", "quality", quality)
	cfg.set_value("video", "sharp", sharp)
	cfg.set_value("video", "tuned", tuned)
	cfg.set_value("audio", "volume", volume)
	cfg.save(path)


## game.stats from the equipped talismans (CONTRAT.md).
func stats() -> Dictionary:
	var s := {
		"damage": 1.0, "fire_rate": 1.0, "magazine": 1.0, "weak_point": 1.0, "max_hp": 0.0,
		"lifesteal": 0.0, "speed": 1.0, "regen": 0.0, "ability": 1.0, "cooldown": 1.0,
		"storm_coil": false, "ultimate": 1.0, "glide": 1.0, "defense": 0.0, "grapple": 0.0, "swim": 1.0,
	}
	var bonuses := []
	for id in equipped:
		bonuses.append(talisman(id).get("stat", {}))
	if meal_left > 0.0:
		bonuses.append(dish(meal).get("stat", {}))
	for p in perks:
		bonuses.append(GIFTS.get(p, {}))
	for bonus: Dictionary in bonuses:
		for key in bonus:
			var v = bonus[key]
			if v is bool:
				s[key] = s[key] or v
			else:
				s[key] = float(s[key]) + float(v)
	return s


func dish(id: String) -> Dictionary:
	for d in Village.DISHES:
		if d.id == id:
			return d
	return {}


# ---------------------------------------------------------------- contracts

## Three offers a day once the first hunt is won: a known beast, another territory, sometimes an hour.
func contracts() -> Array:
	var known := []
	for q in QUESTS:
		if cleared.has(q.id):
			known.append(q)
	if known.is_empty():
		return []
	var dice := RandomNumberGenerator.new()
	dice.seed = 9173 + day * 131
	var out := []
	var grounds := ["plaza", "lake", "court", "viaduct", "tunnels", "greve", "gazometre", "lande", "clairiere", "velodrome"]
	var twists := TWISTS.duplicate()
	for i in 3:
		var q: Dictionary = known[dice.randi() % known.size()]
		var zone: String = grounds[dice.randi() % grounds.size()]
		grounds.erase(zone)
		var twist: Dictionary = twists[dice.randi() % twists.size()]
		twists.erase(twist)
		var c := {"id": "c%d_%d" % [day, i], "species": q.species, "requires": "", "zone": zone, "contract": true,
			"title": twist.title, "brief": twist.brief, "limit": twist.get("limit", 2100.0),
			"reward": int(q.reward * float(twist.pay) * 0.7), "loot": int(twist.get("loot", 1))}
		for key in ["hour", "weather"]:
			if twist.has(key):
				c[key] = twist[key]
		out.append(c)
	return out


func board() -> Array:
	return QUESTS + contracts()


func label(id: String) -> String:
	return LABELS.get(id, id)


func add(id: String, amount := 1) -> void:
	materials[id] = int(materials.get(id, 0)) + amount


func owned(id: String) -> int:
	return int(materials.get(id, 0))


func unlocked(quest: Dictionary) -> bool:
	return quest.requires == "" or cleared.has(quest.requires)


func talisman(id: String) -> Dictionary:
	for t in TALISMANS:
		if t.id == id:
			return t
	return {}


func affordable(cost: Dictionary, price := 0) -> bool:
	if shards < price:
		return false
	for id in cost:
		if owned(id) < int(cost[id]):
			return false
	return true


func pay(cost: Dictionary, price := 0) -> void:
	shards -= price
	for id in cost:
		materials[id] = owned(id) - int(cost[id])


func can_forge(id: String) -> bool:
	var t := talisman(id)
	return not t.is_empty() and not (id in owned_talismans) and affordable(t.cost, price(t))


## Next state of the weapon of a class ({} when it has reached its best).
func next_arm(key: String) -> Dictionary:
	var steps: Array = Classes.UPGRADES.get(key, [])
	var now := int(arms.get(key, 0))
	return steps[now] if now < steps.size() else {}


func can_improve(key: String) -> bool:
	var u := next_arm(key)
	return not u.is_empty() and affordable(u.cost, price(u))


func improve(key: String) -> bool:
	if not can_improve(key):
		return false
	var u := next_arm(key)
	pay(u.cost, price(u))
	arms[key] = int(arms.get(key, 0)) + 1
	save()
	return true


## Price in éclats, once Basile owes you a favour.
func price(t: Dictionary) -> int:
	return int(t.price * (0.75 if "forge" in perks else 1.0))


func forge(id: String) -> bool:
	if not can_forge(id):
		return false
	var t := talisman(id)
	pay(t.cost, price(t))
	owned_talismans.append(id)
	if equipped.size() < SLOTS:
		equipped.append(id)
	save()
	return true


## Equip or unequip an owned talisman. Returns false when the slots are full.
func toggle_equip(id: String) -> bool:
	if id in equipped:
		equipped.erase(id)
		save()
		return true
	if not (id in owned_talismans) or equipped.size() >= SLOTS:
		return false
	equipped.append(id)
	save()
	return true


func room(item: String) -> int:
	return int(CONSUMABLES[item].max) + (2 if "potions" in perks and item != "bomb" else 0)


func can_brew(item: String) -> bool:
	var c: Dictionary = CONSUMABLES.get(item, {})
	return not c.is_empty() and int(bag.get(item, 0)) < room(item) and affordable(c.cost)


func brew(item: String) -> bool:
	if not can_brew(item):
		return false
	pay(CONSUMABLES[item].cost)
	bag[item] = int(bag.get(item, 0)) + 1
	save()
	return true


## Free top-up at the camp chest: potions back to 5 and one bomb, as a reward for coming home.
func resupply() -> void:
	bag["potion"] = maxi(int(bag.get("potion", 0)), 5)
	bag["bomb"] = maxi(int(bag.get("bomb", 0)), 1)
	save()
