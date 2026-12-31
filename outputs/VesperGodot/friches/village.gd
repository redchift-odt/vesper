extends RefCounted
## What the inhabitants of Le Refuge ask for and offer: errands, dishes, trades, the hours of rest.
## Data and rules only; friches.gd plays them, hud.gd draws them.

## need: items to bring {id: n}, or place / vistas / relics / explored / slain {species: n}.
const ERRANDS := [
	{"id": "e_mira", "who": "mira", "title": "La rosée de l’herbier",
		"ask": "Il me faudrait cinq herbes de soin cueillies dehors. Celles de mes bacs sont trop polies, elles n’ont jamais eu peur de rien.",
		"thanks": "Celles-là ont du caractère. Tiens, j’ai cousu deux poches de plus à ta sacoche.",
		"need": {"items": {"herbe_soin": 5}}, "shards": 120, "perk": "potions", "gain": "La sacoche porte 2 potions de plus"},
	{"id": "e_sol", "who": "sol", "title": "Quelle heure est-il au Beffroi ?",
		"ask": "Monte au Beffroi, sur les landes du nord. Regarde l’heure et reviens me la dire. J’ai un pari avec Basile.",
		"thanks": "Arrêtée, tu dis ? Alors on a raison tous les deux, une fois par jour. Prends ma part.",
		"need": {"place": "beffroi"}, "shards": 260},
	{"id": "e_anouk", "who": "anouk", "title": "Le blanc de la carte",
		"ask": "Trois belvédères, c’est tout ce que je demande. Monte, regarde, et laisse tes yeux travailler pour moi.",
		"thanks": "Voilà. Le vide a reculé d’un bon doigt. J’ai recopié mes relevés sur ta carte.",
		"need": {"vistas": 3}, "shards": 200, "perk": "survey", "gain": "Les lieux de la carte sont tous indiqués"},
	{"id": "e_eloi", "who": "eloi", "title": "Un dessert pour vingt",
		"ask": "Du miel sauvage, trois rayons. Et des champignons bleus, trois aussi. Ne demande pas ce que j’en fais, tu voudrais m’aider.",
		"thanks": "Goûte. Non, pas tout. Bon, si, tout.",
		"need": {"items": {"miel_sauvage": 3, "champignon_bleu": 3}}, "shards": 150, "perk": "dessert", "gain": "Nouveau plat à l’auberge : gâteau de nuit"},
	{"id": "e_salome", "who": "salome", "title": "L’étagère du haut",
		"ask": "Les gens d’avant ont laissé des mots partout. Trouve-m’en six. Les livres ont horreur des séries incomplètes.",
		"thanks": "Six voix de plus. Écoute comme la pièce est moins vide.",
		"need": {"relics": 6}, "shards": 300},
	{"id": "e_basile", "who": "basile", "title": "Deux écailles entières",
		"ask": "Verrelame. Deux écailles prismatiques, entières. J’ai une idée, et une idée, ça refroidit vite.",
		"thanks": "Regarde-moi cette lumière. La forge te fera un prix, désormais. Parole d’armurier.",
		"need": {"items": {"verrelame_ecaille": 2}}, "shards": 180, "perk": "forge", "gain": "La forge coûte un quart d’éclats en moins"},
	{"id": "e_tao", "who": "tao", "title": "La corde qui manque",
		"ask": "Deux morceaux de bois fleuri de Couronne-Ronce. Pour le chevalet. Un arbre qui marche, imagine ce qu’il doit savoir de la musique.",
		"thanks": "Écoute… Tu entends ? C’est la forêt, mais elle compte les temps.",
		"need": {"items": {"ronce_bois": 2}}, "shards": 400},
	{"id": "e_lison", "who": "lison", "title": "L’affaire de l’arrosoir",
		"ask": "Les Sauteurs de lierre ont encore pris un arrosoir. Fais-en fuir six pour de bon. Et si tu vois l’arrosoir… non, laisse, il doit être heureux.",
		"thanks": "Plus un bruit dans les haricots ! Tiens, c’est de la part des fraises.",
		"need": {"slain": {"10": 6}}, "shards": 160},
]

## One meal at a time. "stat" adds to game.stats like a talisman; minutes of play.
const DISHES := [
	{"id": "soupe", "name": "Soupe d’oignons doux", "text": "+40 PV maximum", "stat": {"max_hp": 40.0}, "cost": {}, "minutes": 20},
	{"id": "pain", "name": "Pain au miel", "text": "Régénère 4 PV par seconde", "stat": {"regen": 4.0}, "cost": {"miel_sauvage": 1}, "minutes": 20},
	{"id": "poelee", "name": "Poêlée de champignons bleus", "text": "Techniques +18 % · recharge −10 %", "stat": {"ability": 0.18, "cooldown": -0.10}, "cost": {"champignon_bleu": 2}, "minutes": 20},
	{"id": "ragout", "name": "Ragoût du chasseur", "text": "+10 % de dégâts des tirs", "stat": {"damage": 0.10}, "cost": {"os_leger": 2, "herbe_soin": 1}, "minutes": 20},
	{"id": "carpe", "name": "Carpe au cresson", "text": "+10 % de vitesse", "stat": {"speed": 0.10}, "cost": {"cristal_eau": 1, "herbe_soin": 1}, "minutes": 20},
	{"id": "tourte", "name": "Tourte des grandes chasses", "text": "+70 PV · tirs +12 %", "stat": {"max_hp": 70.0, "damage": 0.12}, "cost": {"os_leger": 1, "herbe_soin": 1, "miel_sauvage": 1}, "minutes": 30, "perk": "tourte"},
	{"id": "gateau", "name": "Gâteau de nuit", "text": "+40 PV · tirs +8 % · ultime +25 %", "stat": {"max_hp": 40.0, "damage": 0.08, "ultimate": 0.25}, "cost": {"miel_sauvage": 1, "champignon_bleu": 1}, "minutes": 25, "perk": "dessert"},
]

const TRADES := [
	{"item": "herbe_soin", "price": 18}, {"item": "champignon_bleu", "price": 28}, {"item": "miel_sauvage", "price": 40},
	{"item": "cuivre_rouille", "price": 24}, {"item": "fibre_lierre", "price": 16},
]

const HOURS := [
	{"name": "Jusqu’à l’aube", "text": "6 h · la brume se lève sur le canal", "hour": 6.2},
	{"name": "Jusqu’à midi", "text": "12 h · pleine lumière", "hour": 12.0},
	{"name": "Jusqu’au soir", "text": "18 h 30 · la lumière devient dorée", "hour": 18.5},
	{"name": "Jusqu’à la nuit", "text": "22 h · lune et lucioles", "hour": 22.0},
]


static func errand_of(who: String) -> Dictionary:
	for e in ERRANDS:
		if e.who == who:
			return e
	return {}


## Progress of an errand as [have, need, words].
static func tally(e: Dictionary, progress) -> Array:
	var need: Dictionary = e.need
	if need.has("places"):                         # several places, and what to bring from them
		var been: int = need.places.filter(func(k): return k in progress.places_found).size()
		if been < need.places.size() or not need.has("items"):
			return [been, need.places.size() + int(need.has("items")), "Lieux trouvés %d / %d" % [been, need.places.size()]]
	if need.has("kept"):                           # what an addition of plus/ has counted: [name, list, how many, words]
		var had = progress.plus.get(need.kept[0], {}).get(need.kept[1], [])
		var n := mini(had.size(), need.kept[2])
		return [n, need.kept[2], "%s %d / %d" % [need.kept[3], n, need.kept[2]]]
	if need.has("regions"):
		var been := mini(progress.regions_found.size(), need.regions)
		return [been, need.regions, "Pays traversés %d / %d" % [been, need.regions]]
	if need.has("arms"):
		var made: int = progress.arms.values().filter(func(n): return int(n) > 0).size()
		return [mini(made, need.arms), need.arms, "Refaire une arme au râtelier" if made < need.arms else "Arme refaite, à montrer"]
	if need.has("vespers"):
		return [int(progress.vespers), 1, "Faire sonner la Grande Cloche"]
	if need.has("items"):
		var have := 0
		var all := 0
		var words := []
		for id in need.items:
			var n := int(need.items[id])
			var own := mini(progress.owned(id), n)
			have += own
			all += n
			words.append("%s %d / %d" % [progress.label(id), own, n])
		return [have, all, " · ".join(words)]
	if need.has("place"):
		var been := int(need.place in progress.places_found)
		return [been, 1, "Lieu trouvé, à raconter" if been else "Trouver le lieu"]
	if need.has("vistas"):
		return [mini(progress.vistas_found.size(), need.vistas), need.vistas, "Points de vue %d / %d" % [mini(progress.vistas_found.size(), need.vistas), need.vistas]]
	if need.has("relics"):
		return [mini(progress.relics_found.size(), need.relics), need.relics, "Récits %d / %d" % [mini(progress.relics_found.size(), need.relics), need.relics]]
	if need.has("slain"):
		var id: String = need.slain.keys()[0]
		var goal := int(need.slain[id])
		var since := int(progress.slain.get(id, 0)) - int(progress.errands.get(e.id, {}).get("from", 0))
		return [clampi(since, 0, goal), goal, "Bêtes chassées %d / %d" % [clampi(since, 0, goal), goal]]
	return [0, 1, ""]
