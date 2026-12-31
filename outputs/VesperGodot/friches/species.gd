extends RefCounted
## Bestiary of Les Friches. SPECIES is keyed by id: 0..4 large quest monsters, 10+ small
## pack creatures (small = true). by_id(id) never fails (falls back to the Broussard).
##
## parts: hit zones. mult = damage multiplier for shots (blast/melee override it when given),
## weak = point faible (worth aiming at, shows the weak hit marker), brk = damage to break,
## sever = damage to cut off, hidden = only hittable once `reveal` part is broken.

const SPECIES := {
	0: {
		"id": 0, "key": "broussard", "name": "Broussard", "title": "bête de mousse", "small": false,
		"pace": [2.2, 8.5], "turn": 1.5, "like": 7.0, "poise": 260.0, "power": 1.0,
		"description": "Un sanglier colossal dont le dos est devenu un jardin : mousse, fougères et un jeune arbre y poussent. Placide tant qu’on ne l’approche pas, il charge tête baissée et fait trembler les pavés.",
		"hp": 82000, "threat": 1, "zone": "plaza", "roam": ["plaza", "lake"], "nest": "lake", "reward": 900,
		"materials": [
			{"id": "broussard_cuir", "label": "Cuir moussu", "weight": 60},
			{"id": "broussard_defense", "label": "Défense de Broussard", "weight": 28},
			{"id": "seve_vive", "label": "Sève vive", "weight": 6},
		],
		"rare": "seve_vive",
		"breaks": {"tusks": "broussard_defense", "bush": "seve_vive"},
		"parts": {
			"head": {"label": "Tête", "mult": 1.25, "weak": true},
			"tusks": {"label": "Défenses", "mult": 1.0, "blast": 1.3, "brk": 5700},
			"bush": {"label": "Buisson dorsal", "mult": 1.0, "brk": 6200},
			"heart": {"label": "Cœur de sève", "mult": 1.55, "weak": true, "hidden": "bush"},
			"body": {"label": "Corps", "mult": 0.85},
			"legs": {"label": "Pattes", "mult": 0.85, "leg": true},
			"tail": {"label": "Queue", "mult": 1.0},
		},
	},
	1: {
		"id": 1, "key": "verrelame", "name": "Verrelame", "title": "fauve de verre", "small": false,
		"pace": [3.0, 12.0], "turn": 3.0, "like": 7.5, "poise": 250.0, "power": 1.12,
		"description": "Un fauve élancé aux écailles prismatiques. Des cristaux lui hérissent le dos et sa queue finit en lame. Il bondit de très loin et crible le sol d’éclats coupants.",
		"hp": 80000, "threat": 3, "zone": "court", "roam": ["court", "viaduct", "plaza"], "nest": "viaduct", "reward": 1400,
		"materials": [
			{"id": "verrelame_ecaille", "label": "Écaille prismatique", "weight": 55},
			{"id": "verrelame_eclat", "label": "Éclat de verre", "weight": 35},
			{"id": "prisme_pur", "label": "Prisme pur", "weight": 5},
		],
		"rare": "prisme_pur",
		"breaks": {"crest": "prisme_pur", "crystals": "verrelame_eclat", "tail": "verrelame_queue"},
		"tail_materials": [
			{"id": "verrelame_queue", "label": "Queue tranchante", "weight": 75},
			{"id": "verrelame_ecaille", "label": "Écaille prismatique", "weight": 25},
		],
		"parts": {
			"head": {"label": "Tête", "mult": 1.25, "weak": true},
			"crest": {"label": "Crête", "mult": 1.1, "blast": 1.4, "brk": 6200},
			"crystals": {"label": "Cristaux dorsaux", "mult": 0.85, "blast": 1.4, "brk": 8100},
			"body": {"label": "Corps", "mult": 0.85},
			"legs": {"label": "Pattes", "mult": 0.85, "leg": true},
			"tail": {"label": "Queue", "mult": 1.05, "melee": 1.6, "sever": 8800},
		},
	},
	2: {
		"id": 2, "key": "couronne", "name": "Couronne-Ronce", "title": "cerf ancestral", "small": false,
		"pace": [2.6, 11.5], "turn": 1.9, "like": 10.0, "poise": 380.0, "power": 1.3,
		"description": "Le gardien des friches. Ses bois sont des branches en fleurs et des racines lui pendent du ventre. Il fait jaillir des ronces sous les pas de l’intrus et souffle un pollen qui brûle la gorge.",
		"hp": 102000, "threat": 5, "zone": "viaduct", "roam": ["viaduct", "lake", "plaza"], "nest": "court", "reward": 2600,
		"materials": [
			{"id": "ronce_ecorce", "label": "Écorce ancienne", "weight": 58},
			{"id": "ronce_bois", "label": "Bois fleuri", "weight": 34},
			{"id": "coeur_ronce", "label": "Cœur de Ronce", "weight": 5},
		],
		"rare": "coeur_ronce",
		"breaks": {"antler_l": "ronce_bois", "antler_r": "ronce_bois", "flowers": "coeur_ronce"},
		"parts": {
			"head": {"label": "Tête", "mult": 1.2, "weak": true},
			"heart": {"label": "Cœur ambré", "mult": 1.4, "weak": true},
			"antler_l": {"label": "Bois gauche", "mult": 1.0, "blast": 1.3, "brk": 8400},
			"antler_r": {"label": "Bois droit", "mult": 1.0, "blast": 1.3, "brk": 8400},
			"flowers": {"label": "Floraison dorsale", "mult": 0.95, "brk": 9400},
			"body": {"label": "Corps", "mult": 0.8},
			"legs": {"label": "Pattes", "mult": 0.85, "leg": true},
		},
	},
	3: {
		"id": 3, "key": "vouivre", "name": "Vouivre des toits", "title": "serpent ailé", "small": false,
		"pace": [2.4, 6.5], "turn": 1.9, "like": 8.0, "poise": 300.0, "power": 1.2,
		"description": "Un long serpent ailé qui guette depuis le sommet des tours. Elle crache des boules d’orage, rase les rues en piqué et plonge sur sa proie. Brisez-lui les ailes pour la clouer au sol.",
		"hp": 104000, "threat": 4, "zone": "lake", "roam": ["lake", "plaza", "court"], "nest": "court", "reward": 2000,
		"flying": true,
		"materials": [
			{"id": "vouivre_membrane", "label": "Membrane irisée", "weight": 55},
			{"id": "vouivre_croc", "label": "Croc de vouivre", "weight": 33},
			{"id": "oeil_orage", "label": "Œil d’orage", "weight": 5},
		],
		"rare": "oeil_orage",
		"breaks": {"wing_l": "vouivre_membrane", "wing_r": "vouivre_membrane", "head": "oeil_orage"},
		"parts": {
			"head": {"label": "Tête", "mult": 1.25, "weak": true, "brk": 8800},
			"throat": {"label": "Gorge d’orage", "mult": 1.5, "weak": true},
			"wing_l": {"label": "Aile gauche", "mult": 1.1, "brk": 9600, "wing": true},
			"wing_r": {"label": "Aile droite", "mult": 1.1, "brk": 9600, "wing": true},
			"body": {"label": "Corps", "mult": 0.85},
			"tail": {"label": "Queue", "mult": 0.9},
			"legs": {"label": "Serres", "mult": 0.85, "leg": true},
		},
	},
	4: {
		"id": 4, "key": "mange_pierre", "name": "Mange-Pierre", "title": "fouisseur cuirassé", "small": false,
		"pace": [1.9, 6.0], "turn": 1.25, "like": 8.0, "poise": 340.0, "power": 1.08,
		"description": "Une bête de roche qui creuse sous les rues : on la suit au sillon qu’elle trace et au grondement du sol. Sa carapace de pierre arrête les balles ; fendez-la aux explosifs pour atteindre le cœur d’ambre.",
		"hp": 72000, "threat": 2, "zone": "viaduct", "roam": ["viaduct", "plaza", "lake"], "nest": "lake", "reward": 2400,
		"burrows": true,
		"materials": [
			{"id": "carapace_pierre", "label": "Carapace de pierre", "weight": 56},
			{"id": "mandibule", "label": "Mandibule", "weight": 34},
			{"id": "ambre_fossile", "label": "Ambre fossile", "weight": 5},
		],
		"rare": "ambre_fossile",
		"breaks": {"shell": "carapace_pierre", "mandibles": "mandibule"},
		"parts": {
			"head": {"label": "Tête", "mult": 1.15, "weak": true},
			"mandibles": {"label": "Mandibules", "mult": 1.0, "blast": 1.3, "brk": 6200},
			"shell": {"label": "Carapace", "mult": 0.45, "blast": 1.6, "melee": 0.9, "brk": 8800},
			"core": {"label": "Cœur d’ambre", "mult": 1.7, "weak": true, "hidden": "shell"},
			"belly": {"label": "Ventre", "mult": 1.1, "weak": true},
			"body": {"label": "Corps", "mult": 0.7},
			"legs": {"label": "Pattes", "mult": 0.8, "leg": true},
		},
	},
	5: {
		"id": 5, "key": "porte_epave", "name": "Porte-Épave", "title": "bernard-l’ermite géant", "small": false,
		"pace": [2.1, 6.4], "turn": 1.8, "like": 7.0, "poise": 330.0, "power": 1.10,
		"description": "Un crabe de cuivre qui a pris pour coquille la timonerie d’un chalutier échoué. La nuit, une vitre y brille encore. Il marche de côté, se barricade derrière sa pince et charge en roulant : brisez l’épave pour atteindre son ventre mou.",
		"hp": 90000, "threat": 3, "zone": "greve", "roam": ["greve"], "nest": "greve", "reward": 1900,
		"crab": true,
		"materials": [
			{"id": "porte_epave_carapace", "label": "Carapace de cuivre", "weight": 58},
			{"id": "porte_epave_pince", "label": "Pince maîtresse", "weight": 32},
			{"id": "perle_brume", "label": "Perle de brume", "weight": 5},
		],
		"rare": "perle_brume",
		"breaks": {"pincer": "porte_epave_pince", "shell": "perle_brume", "antennas": "porte_epave_carapace"},
		"parts": {
			"head": {"label": "Tête", "mult": 1.2, "weak": true},
			"pincer": {"label": "Pince maîtresse", "mult": 0.75, "blast": 1.3, "brk": 7400},
			"antennas": {"label": "Antennes", "mult": 1.0, "melee": 1.4, "brk": 3600},
			"shell": {"label": "Timonerie", "mult": 0.42, "blast": 1.6, "melee": 0.8, "brk": 8600},
			"belly": {"label": "Abdomen mou", "mult": 1.6, "weak": true, "hidden": "shell"},
			"under": {"label": "Ventre", "mult": 1.15, "weak": true},
			"body": {"label": "Corps", "mult": 0.75},
			"legs": {"label": "Pattes", "mult": 0.8, "leg": true},
		},
	},
	6: {
		"id": 6, "key": "braisard", "name": "Braisard", "title": "salamandre des fourneaux", "small": false,
		"pace": [1.9, 7.0], "turn": 1.5, "like": 7.5, "poise": 330.0, "power": 1.12,
		"description": "Une salamandre géante née dans la fosse à laitier. Sous sa croûte de scories couve une braise qui s’avive avec sa colère. Elle dort le jour, sort au crépuscule, et n’aime pas la pluie : l’eau l’éteint par plaques et l’affaiblit.",
		"hp": 94000, "threat": 4, "zone": "gazometre", "roam": ["gazometre"], "nest": "gazometre", "reward": 2300,
		"nocturnal": true, "ember": true,
		"materials": [
			{"id": "braisard_cuir", "label": "Cuir de braise", "weight": 58},
			{"id": "braisard_crete", "label": "Crête de scories", "weight": 32},
			{"id": "coeur_fourneau", "label": "Cœur de fourneau", "weight": 5},
		],
		"rare": "coeur_fourneau",
		"breaks": {"crest": "braisard_crete", "plates": "coeur_fourneau", "tail": "braisard_cuir"},
		"tail_materials": [
			{"id": "braisard_cuir", "label": "Cuir de braise", "weight": 60},
			{"id": "braisard_crete", "label": "Crête de scories", "weight": 40},
		],
		"parts": {
			"head": {"label": "Tête", "mult": 1.2, "weak": true},
			"crest": {"label": "Crête de laitier", "mult": 1.0, "blast": 1.4, "brk": 6600},
			"plates": {"label": "Plaques dorsales", "mult": 0.45, "blast": 1.6, "melee": 0.9, "brk": 8400},
			"furnace": {"label": "Chair de braise", "mult": 1.6, "weak": true, "hidden": "plates"},
			"belly": {"label": "Ventre", "mult": 1.1, "weak": true},
			"body": {"label": "Corps", "mult": 0.8},
			"legs": {"label": "Pattes", "mult": 0.8, "leg": true},
			"tail": {"label": "Queue", "mult": 1.0, "melee": 1.5, "sever": 9000},
		},
	},

	10: {
		"id": 10, "key": "sauteur", "name": "Sauteur de lierre", "title": "petite bête en meute", "small": true,
		"pace": [2.4, 6.0], "turn": 6.0, "like": 4.0, "poise": 20.0, "power": 1.0,
		"description": "Une grenouille de lierre grande comme un chien. Les sauteurs chassent en bande et bondissent sur l’intrus.",
		"hp": 210, "zone": "plaza", "roam": ["plaza", "lake"], "pack": Vector2i(4, 6), "temper": "aggressive", "reward": 15,
		"materials": [{"id": "fibre_lierre", "label": "Fibre de lierre", "weight": 80}, {"id": "os_leger", "label": "Os léger", "weight": 20}],
		"rare": "", "breaks": {},
		"parts": {"head": {"label": "Tête", "mult": 1.5, "weak": true}, "body": {"label": "Corps", "mult": 1.0}},
	},
	11: {
		"id": 11, "key": "glaneur", "name": "Glaneur de brindilles", "title": "charognard craintif", "small": true,
		"pace": [1.4, 7.5], "turn": 5.0, "like": 2.0, "poise": 20.0, "power": 1.0,
		"description": "Un échassier fait de bois mort qui fouille les décombres. Il détale au moindre bruit et ne se bat qu’acculé.",
		"hp": 160, "zone": "viaduct", "roam": ["viaduct", "court"], "pack": Vector2i(3, 4), "temper": "skittish", "reward": 12,
		"materials": [{"id": "os_leger", "label": "Os léger", "weight": 75}, {"id": "fibre_lierre", "label": "Fibre de lierre", "weight": 25}],
		"rare": "", "breaks": {},
		"parts": {"head": {"label": "Tête", "mult": 1.5, "weak": true}, "body": {"label": "Corps", "mult": 1.0}},
	},
	12: {
		"id": 12, "key": "pinceur", "name": "Pinceur", "title": "crabe des algues", "small": true, "crab": true, "voice": "critter_crab",
		"pace": [1.3, 6.2], "turn": 5.0, "like": 2.8, "poise": 24.0, "power": 1.0,
		"description": "Un crabe large comme une roue de tracteur, qui porte son jardin d’algues sur le dos. Ses pinces coupent comme des sécateurs ; la bande court de côté et se referme sur l’intrus.",
		"hp": 230, "zone": "greve", "regions": ["coast"], "odds": 3, "pack": Vector2i(4, 6), "temper": "aggressive", "reward": 16,
		"materials": [{"id": "chitine", "label": "Plaque de chitine", "weight": 70}, {"id": "varech", "label": "Varech séché", "weight": 30}],
		"rare": "", "breaks": {},
		"parts": {"head": {"label": "Yeux", "mult": 1.5, "weak": true}, "body": {"label": "Carapace", "mult": 0.9}},
	},
	13: {
		"id": 13, "key": "gresillon", "name": "Grésillon", "title": "lézard à crête de limaille", "small": true, "voice": "critter_spark",
		"pace": [1.5, 7.4], "turn": 6.0, "like": 3.2, "poise": 18.0, "power": 1.0,
		"description": "Un lézard aimanté : la limaille des ateliers se dresse sur son échine. Quand elle se hérisse, il crépite ; mieux vaut reculer.",
		"hp": 190, "zone": "gazometre", "regions": ["rust"], "odds": 3, "pack": Vector2i(3, 5), "temper": "aggressive", "reward": 16,
		"materials": [{"id": "limaille", "label": "Limaille aimantée", "weight": 70}, {"id": "ecaille_fer", "label": "Écaille de fer", "weight": 30}],
		"rare": "", "breaks": {},
		"parts": {"head": {"label": "Tête", "mult": 1.5, "weak": true}, "body": {"label": "Corps", "mult": 1.0}},
	},
}


static func by_id(id: int) -> Dictionary:
	return SPECIES.get(id, SPECIES[0])


## Ids of the large quest monsters and of the pack creatures.
static func large_ids() -> Array:
	return SPECIES.keys().filter(func(k): return not SPECIES[k].small)


static func small_ids() -> Array:
	return SPECIES.keys().filter(func(k): return SPECIES[k].small)


## Every material id the bestiary can yield (for validation and the forge).
static func all_materials() -> Dictionary:
	var out := {}
	for s in SPECIES.values():
		for m in s.materials:
			out[m.id] = m.label
		for m in s.get("tail_materials", []):
			out[m.id] = m.label
	return out
