extends RefCounted
## Playable classes of Les Friches: six of Vesper's heroes, their first-person weapons
## (models/FieldN.glb) and their techniques reworked for hunting large monsters.
##
## gun.mode: "pellets" (hitscan cone), "auto" / "semi" (hitscan), "bow" (drawn arrow
## with drop), "flare" (explosive projectile). Damage values are per pellet / per shot
## before game.stats multipliers; the beast applies weak_mult itself on weak points.
## Ability "power" is the base damage (or heal) scaled by game.stats.ability.

const CLASSES := [
	{
		"key": "rook", "name": "ROOK", "portrait": 0, "model": "Field0", "role": "Avant-garde",
		"color": Color("69e5d6"), "hp": 340.0, "speed": 0.96,
		"text": "Colosse du corps à corps. Encaisse les charges et renverse les bêtes à bout portant.",
		"lore": "Ancien boxeur, dernier gardien de la fonderie.",
		"weapon": "Breakwater",
		"gun": {
			"name": "Breakwater", "label": "Fusil à pompe", "mode": "pellets", "sound": "shot_shotgun",
			"damage": 15.0, "pellets": 9, "interval": 0.72, "magazine": 6, "reload": 1.9,
			"spread": 5.2, "ads_spread": 3.4, "range": 38.0, "falloff": Vector2(9.0, 26.0),
			"weak_mult": 1.5, "recoil": 1.15, "stiffness": 20.0, "ads_fov": 62.0, "scope": false,
			"tracer": Color(1.0, 0.78, 0.45), "kick": 2.6,
		},
		"abilities": [
			{"id": "shockwave", "name": "Onde de choc", "cooldown": 9.0, "power": 150.0,
				"text": "Souffle en cône qui ébranle la bête. Sauter d'abord : +60 %."},
			{"id": "iron_skin", "name": "Peau de fer", "cooldown": 16.0, "power": 4.5,
				"text": "4,5 s : 70 % des dégâts bloqués, inébranlable. Les coups absorbés renforcent l'Onde."},
		],
		"ultimate": {"id": "sunburst", "name": "Soleil levant", "power": 380.0,
			"text": "Bond puis impact au sol : énormes dégâts et renversement autour de soi."},
	},
	{
		"key": "wisp", "name": "WISP", "portrait": 1, "model": "Field1", "role": "Duelliste",
		"color": Color("c49aff"), "hp": 220.0, "speed": 1.08,
		"text": "Toujours en mouvement. Chaque esquive rend 8 balles, une étincelle jaillit tous les 8 coups au but.",
		"lore": "Coursière qui a appris à distancer son propre fantôme.",
		"weapon": "Swift carbine",
		"gun": {
			"name": "Swift carbine", "label": "Carabine rapide", "mode": "auto", "sound": "shot_carbine",
			"damage": 13.5, "pellets": 1, "interval": 0.075, "magazine": 38, "reload": 1.45,
			"spread": 1.3, "ads_spread": 0.35, "range": 70.0, "falloff": Vector2(30.0, 60.0),
			"weak_mult": 1.6, "recoil": 0.42, "stiffness": 34.0, "ads_fov": 56.0, "scope": false,
			"tracer": Color(0.78, 0.62, 1.0), "kick": 0.55,
		},
		"abilities": [
			{"id": "chain_arc", "name": "Arc en chaîne", "cooldown": 8.0, "power": 60.0,
				"text": "Éclair qui saute entre 5 parties proches et les charge."},
			{"id": "siphon", "name": "Siphon", "cooldown": 12.0, "power": 22.0,
				"text": "Draine les charges : soin et technique A rechargée plus vite."},
		],
		"ultimate": {"id": "overdrive", "name": "Surrégime", "power": 7.0,
			"text": "7 s : cadence +70 %, munitions infinies, esquives illimitées."},
	},
	{
		"key": "vicar", "name": "VICAR", "portrait": 2, "model": "Field2", "role": "Tireur d'élite",
		"color": Color("ffbf70"), "hp": 250.0, "speed": 1.0,
		"text": "Tireur patient. Viser sans bouger renforce le tir de 40 %, un point faible touché rend la cartouche.",
		"lore": "Sonneur déchu qui traque la voix sous la ville.",
		"weapon": "Long watch",
		"gun": {
			"name": "Long watch", "label": "Carabine longue", "mode": "semi", "sound": "shot_rifle",
			"damage": 92.0, "pellets": 1, "interval": 0.9, "magazine": 6, "reload": 2.2,
			"spread": 2.2, "ads_spread": 0.0, "range": 160.0, "falloff": Vector2(120.0, 160.0),
			"weak_mult": 2.2, "recoil": 2.1, "stiffness": 14.0, "ads_fov": 24.0, "scope": true,
			"tracer": Color(1.0, 0.85, 0.55), "kick": 3.4, "pierce": 1,
		},
		"abilities": [
			{"id": "smite", "name": "Châtiment", "cooldown": 12.0, "power": 90.0,
				"text": "Marque la bête visée 10 s : points faibles révélés et +35 % sur eux."},
			{"id": "renew", "name": "Renouveau", "cooldown": 18.0, "power": 20.0,
				"text": "Cercle de soin 7 s : 20 PV/s, rechargement instantané puis accéléré."},
		],
		"ultimate": {"id": "judgment", "name": "Jugement", "power": 280.0,
			"text": "3 tirs sacrés qui transpercent toutes les parties alignées."},
	},
	{
		"key": "briar", "name": "BRIAR", "portrait": 5, "model": "Field5", "role": "Botaniste",
		"color": Color("afd987"), "hp": 245.0, "speed": 1.02,
		"text": "Archère des friches. Une flèche lâchée juste après la pleine tension mord plus fort, la troisième fait éclater des épines.",
		"lore": "Chirurgienne de terrain qui cultive les dernières graines de la ville.",
		"weapon": "Thorn bow",
		"gun": {
			"name": "Thorn bow", "label": "Arc d'épines", "mode": "bow", "sound": "shot_bow",
			"damage": 105.0, "min_damage": 30.0, "pellets": 1, "interval": 0.36, "magazine": 12, "reload": 1.3,
			"draw": 0.55, "speed": 90.0, "min_speed": 34.0, "gravity": 6.0,
			"spread": 1.4, "ads_spread": 0.0, "range": 140.0, "falloff": Vector2(200.0, 200.0),
			"weak_mult": 1.9, "recoil": 1.3, "stiffness": 16.0, "ads_fov": 54.0, "scope": false,
			"tracer": Color(0.75, 1.0, 0.6), "kick": 1.2,
		},
		"abilities": [
			{"id": "bramble", "name": "Ronces", "cooldown": 11.0, "power": 12.0,
				"text": "Graine lancée : un roncier de 4,5 m cloue les pattes 3 s et lacère."},
			{"id": "graft", "name": "Greffe", "cooldown": 15.0, "power": 30.0,
				"text": "8 s : soin immédiat, régénération et vol de vie sur les bêtes enracinées."},
		],
		"ultimate": {"id": "wild_bloom", "name": "Floraison sauvage", "power": 28.0,
			"text": "Un bosquet de 10 m pousse 10 s : il soigne et entrave tout ce qui y entre."},
	},
	{
		"key": "cinder", "name": "CINDER", "portrait": 6, "model": "Field6", "role": "Boutefeu",
		"color": Color("ff995d"), "hp": 330.0, "speed": 0.98,
		"text": "Capitaine des pompiers. Ses brûlures s'empilent jusqu'à quatre fois, et ses explosions la propulsent.",
		"lore": "Capitaine de secours qui trace un chemin à travers le brasier.",
		"weapon": "Flare cannon",
		"gun": {
			"name": "Flare cannon", "label": "Canon à fusées", "mode": "flare", "sound": "shot_cannon",
			"damage": 68.0, "blast": 112.0, "blast_radius": 3.8, "pellets": 1, "interval": 0.85,
			"magazine": 4, "reload": 2.2, "speed": 46.0, "gravity": 7.0,
			"spread": 0.9, "ads_spread": 0.3, "range": 120.0, "falloff": Vector2(200.0, 200.0),
			"weak_mult": 1.4, "recoil": 2.45, "stiffness": 12.0, "ads_fov": 60.0, "scope": false,
			"tracer": Color(1.0, 0.55, 0.25), "kick": 3.0,
		},
		"abilities": [
			{"id": "firebomb", "name": "Bombe incendiaire", "cooldown": 10.0, "power": 60.0,
				"text": "Bombe lobée : explosion et sol brûlant 6 s."},
			{"id": "backdraft", "name": "Contre-souffle", "cooldown": 9.0, "power": 130.0,
				"text": "Saut-fusée puis impact enflammé à l'atterrissage."},
		],
		"ultimate": {"id": "firebreak", "name": "Coupe-feu", "power": 320.0,
			"text": "Une vague de feu de 32 m déferle devant soi et embrase tout."},
	},
	{
		"key": "rime", "name": "RIME", "portrait": 7, "model": "Field7", "role": "Contrôleuse",
		"color": Color("a6e2eb"), "hp": 230.0, "speed": 1.04,
		"text": "Éclaireuse polaire. Chaque tir accumule le givre : la bête gèle sur place, puis la glace éclate.",
		"lore": "Éclaireuse polaire qui change les rues en patinoire.",
		"weapon": "Glacier rifle",
		"gun": {
			"name": "Glacier rifle", "label": "Fusil glacier", "mode": "semi", "sound": "shot_frost",
			"damage": 36.0, "pellets": 1, "interval": 0.2, "magazine": 16, "reload": 1.6,
			"spread": 1.6, "ads_spread": 0.15, "range": 110.0, "falloff": Vector2(70.0, 110.0),
			"weak_mult": 1.7, "recoil": 1.0, "stiffness": 17.0, "ads_fov": 36.0, "scope": true,
			"tracer": Color(0.7, 0.92, 1.0), "kick": 1.4, "frost": 12.0,
		},
		"abilities": [
			{"id": "ice_shelf", "name": "Banquise", "cooldown": 10.0, "power": 50.0,
				"text": "Banquise de 6 m au point visé 7 s : les bêtes ralentissent, on y patine."},
			{"id": "skate", "name": "Patin", "cooldown": 9.0, "power": 15.0,
				"text": "Glissade rapide et intouchable qui laisse une traînée gelante."},
		],
		"ultimate": {"id": "whiteout", "name": "Voile blanc", "power": 4.0,
			"text": "Gèle tout dans 15 m pendant 4 s ; les bêtes gelées subissent +50 %."},
	},
]

## Three states of each weapon: 0 de récup (as found), then these two. `stat` holds the whole
## multipliers of that state over the base weapon (they do not pile up); keys are those read by
## player.stat(). `cost` uses the material ids of progress.gd, `price` its shards.
const UPGRADES := {
	"rook": [
		{"name": "Breakwater d'étrave", "text": "Chêne ciré, émail refait, frettes de bronze neuf. +12 % de dégâts, une cartouche de plus.",
			"stat": {"damage": 1.12, "magazine": 1.17}, "cost": {"cuivre_rouille": 3, "broussard_cuir": 3}, "price": 350},
		{"name": "Breakwater aux défenses", "text": "Deux défenses de Broussard gardent la bouche. +25 % de dégâts, deux cartouches de plus.",
			"stat": {"damage": 1.25, "magazine": 1.34}, "cost": {"broussard_defense": 2, "broussard_cuir": 4, "seve_vive": 1}, "price": 900},
	],
	"wisp": [
		{"name": "Swift carbine montée", "text": "Navette de buis neuve, soie retendue. +12 % de dégâts, chargeur de 44.",
			"stat": {"damage": 1.12, "magazine": 1.16}, "cost": {"cuivre_rouille": 3, "fibre_lierre": 4}, "price": 350},
		{"name": "Swift carbine de vouivre", "text": "Une membrane de Vouivre tendue dans la harpe calme le recul. +18 % de dégâts, +6 % de cadence, chargeur de 48.",
			"stat": {"damage": 1.18, "fire_rate": 1.06, "magazine": 1.26, "recoil": 0.85}, "cost": {"vouivre_membrane": 3, "vouivre_croc": 2, "oeil_orage": 1}, "price": 900},
	],
	"vicar": [
		{"name": "Long watch réglée", "text": "Mouvement révisé, canon rebleui et damasquiné. +12 % de dégâts, points faibles +5 %.",
			"stat": {"damage": 1.12, "weak_point": 1.05}, "cost": {"cuivre_rouille": 3, "cristal_eau": 3}, "price": 350},
		{"name": "Long watch d'ambre", "text": "L'ambre du Mange-Pierre veille dans le clocheton. +25 % de dégâts, points faibles +10 %.",
			"stat": {"damage": 1.25, "weak_point": 1.10}, "cost": {"carapace_pierre": 3, "mandibule": 2, "ambre_fossile": 1}, "price": 900},
	],
	"briar": [
		{"name": "Thorn bow greffé", "text": "L'if a repris, les lames sont rebleuies et gravées. +12 % de dégâts, +5 % de vitesse de tension.",
			"stat": {"damage": 1.12, "fire_rate": 1.05}, "cost": {"fibre_lierre": 4, "os_leger": 3}, "price": 350},
		{"name": "Thorn bow en fleur", "text": "Les ronces de la Couronne courent sur les branches et fleurissent. +25 % de dégâts, +8 % de vitesse de tension.",
			"stat": {"damage": 1.25, "fire_rate": 1.08}, "cost": {"ronce_bois": 3, "ronce_ecorce": 3, "coeur_ronce": 1}, "price": 900},
	],
	"cinder": [
		{"name": "Flare cannon refondu", "text": "Cuivre rouge martelé, soufflet de cuir neuf. +12 % de dégâts, +8 % de vitesse de rechargement.",
			"stat": {"damage": 1.12, "reload_speed": 1.08}, "cost": {"cuivre_rouille": 5, "miel_sauvage": 2}, "price": 350},
		{"name": "Flare cannon du brasier", "text": "La crête d'un Braisard couronne la gueule, sa braise ne s'éteint plus. +25 % de dégâts, +15 % de vitesse de rechargement.",
			"stat": {"damage": 1.25, "reload_speed": 1.15}, "cost": {"braisard_crete": 3, "braisard_cuir": 3, "coeur_fourneau": 1}, "price": 900},
	],
	"rime": [
		{"name": "Glacier rifle soufflé", "text": "Verre resoufflé, argent repoli. +12 % de dégâts, ampoule de 18.",
			"stat": {"damage": 1.12, "magazine": 1.125}, "cost": {"cristal_eau": 4, "champignon_bleu": 2}, "price": 350},
		{"name": "Glacier rifle de verrelame", "text": "Des écailles de Verrelame dressées en nageoire. +25 % de dégâts, ampoule de 20.",
			"stat": {"damage": 1.25, "magazine": 1.25}, "cost": {"verrelame_ecaille": 3, "verrelame_eclat": 3, "prisme_pur": 1}, "price": 900},
	],
}

## Quick items of the bag in key order (1, 2, 3); key 4 uses the wheel selection.
const QUICK := ["potion", "grande_potion", "bomb"]
const QUICK_NAMES := {"potion": "Potion", "grande_potion": "Grande potion", "bomb": "Bombe"}


## Portrait of a class inside cast.png (index = Vesper hero index).
static func portrait_rect(hero: int) -> Rect2:
	return Rect2(334.4 * (hero % 5), 470.5 * (hero / 5), 334.4, 470.5).grow(-3.0)


static func count() -> int:
	return CLASSES.size()
