extends "res://friches/plus/ajout.gd"
## Les suites. Two more chapters for each inhabitant of Le Refuge, once their first request is done, and what
## they have to say about what the hunter has lived. Same shape as Village.ERRANDS; "after": the chapter before.
## A chapter that needs another addition ("kept") is not offered when that one has been taken out of the game.

const ERRANDS := [
	{"id": "s_mira1", "who": "mira", "after": "e_mira", "title": "La menthe à l’envers",
		"ask": "Aux Bains du col, au-dessus du Berceau, la vapeur ferait pousser les plantes la tête en bas. Je n’y crois pas. Va voir, que je sache à quoi je ne crois pas.",
		"thanks": "Accrochées au plafond, vraiment ? Elles sont comme moi le lundi. Assieds-toi, raconte-moi leurs racines.",
		"need": {"place": "bains"}, "shards": 220},
	{"id": "s_mira2", "who": "mira", "after": "s_mira1", "title": "Un baume pour les vieilles bêtes",
		"ask": "Le plus vieux Broussard des jardins boite depuis l’hiver. Je lui laisse un baume à l’orée, le soir. Oui, à lui. On chasse, on n’est pas des sauvages. Il me manque six herbes, deux rayons de miel et quatre champignons bleus.",
		"thanks": "J’en ai fait trop. Garde ce pot, passes-en sur tes mains avant de sortir. Et si tu croises un vieux qui boite, laisse-lui le chemin.",
		"need": {"items": {"herbe_soin": 6, "miel_sauvage": 2, "champignon_bleu": 4}}, "shards": 260, "perk": "baume", "gain": "Le baume de Mira : +2 PV par seconde"},
	{"id": "s_sol1", "who": "sol", "after": "e_sol", "title": "Trois lettres en retard",
		"ask": "Trois lettres : la Bergerie sur la lande, le Triage aux Fonderies, les Pontons dans le marais. Passe-y, dis bonjour, je m’occupe du reste. Enfin, tu t’occupes du reste.",
		"thanks": "Livrées ! Celle de la Bergerie attendait depuis deux printemps. Elle disait : « Passez quand vous voulez. »",
		"need": {"places": ["bergerie", "triage", "pontons"]}, "shards": 280},
	{"id": "s_sol2", "who": "sol", "after": "s_sol1", "title": "Plus vite que le courrier",
		"ask": "Tu as vu les manches à air ? C’est moi qui les ai posées. Suis trois vents jusqu’au bout, et reviens me dire tes temps. Que je rie.",
		"thanks": "… Non. Recompte. … Bon. Prends mes semelles de rechange, elles s’ennuient avec moi.",
		"need": {"kept": ["vent", "best", 3, "Vents suivis"]}, "shards": 320, "perk": "semelles", "gain": "Les semelles de Sol : +5 % de vitesse"},
	{"id": "s_anouk1", "who": "anouk", "after": "e_anouk", "title": "Six pays dans une vallée",
		"ask": "On dit « la vallée », comme s’il n’y en avait qu’une. Moi j’en compte huit. Marche dans six d’entre elles, et dis-moi où le vent change d’odeur.",
		"thanks": "Le sel jusqu’aux pins, la rouille jusqu’au talus, et entre les deux, rien que des fleurs. Voilà. C’est ça, une frontière.",
		"need": {"regions": 6}, "shards": 260},
	{"id": "s_anouk2", "who": "anouk", "after": "s_anouk1", "title": "Les couleurs de Colombe",
		"ask": "Ce carnet que tu portes, c’est celui de Colombe. Elle a peint douze fois la vallée avant de poser la première pierre d’ici. Retrouve six de ses vues. Je voudrais savoir ce qu’elle cherchait.",
		"thanks": "Regarde-les côte à côte. Elle ne cherchait pas un beau paysage. Elle cherchait un endroit où l’on verrait venir les gens de loin.",
		"need": {"kept": ["carnet", "found", 6, "Aquarelles"]}, "shards": 420},
	{"id": "s_eloi1", "who": "eloi", "after": "e_eloi", "title": "La table mise",
		"ask": "Au Relais du carrefour, sur la route de l’est, la table est encore mise. Depuis cent ans. Va compter les assiettes, ça m’empêche de dormir.",
		"thanks": "Mises, et propres ? Alors on attendait quelqu’un. Ici, j’en ajoute une tous les soirs, au cas où. Ce soir, elle est pour toi.",
		"need": {"place": "relais"}, "shards": 240},
	{"id": "s_eloi2", "who": "eloi", "after": "s_eloi1", "title": "La tourte des grandes chasses",
		"ask": "Ma grand-mère faisait une tourte qui tenait au corps pendant trois jours et deux chasses. Quatre os légers pour le bouillon, quatre herbes, deux rayons de miel. Le reste est un secret, et le secret, c’est le beurre.",
		"thanks": "Elle est réussie. Je le sais, parce que le chat est assis devant. Elle reste à la carte, sous ton nom.",
		"need": {"items": {"os_leger": 4, "herbe_soin": 4, "miel_sauvage": 2}}, "shards": 200, "perk": "tourte", "gain": "Nouveau plat à l’auberge : tourte des grandes chasses"},
	{"id": "s_salome1", "who": "salome", "after": "e_salome", "title": "Ceux qu’on entend la nuit",
		"ask": "La nuit, dans les ruines, des lumières parlent. Je ne suis pas folle, je suis bibliothécaire. Écoute quatre d’entre elles, et rapporte-moi leurs mots exacts.",
		"thanks": "C’est toujours un dimanche, tu as remarqué ? Le même. Ils n’ont pas l’air tristes. Ils ont l’air de ranger avant de partir.",
		"need": {"kept": ["echos", "heard", 4, "Échos entendus"]}, "shards": 340},
	{"id": "s_salome2", "who": "salome", "after": "s_salome1", "title": "La série complète",
		"ask": "Quatorze récits sur l’étagère, et je pourrai relier le premier volume. J’ai déjà le titre. Non, je ne te le dirai pas, ça porte malheur aux reliures.",
		"thanks": "« Ce qu’ils ont laissé pour nous. » Et regarde la page de garde : j’ai mis ton nom. Au crayon, pour que tu puisses encore changer d’avis.",
		"need": {"relics": 14}, "shards": 500, "perk": "volume", "gain": "Le premier volume : techniques +8 %"},
	{"id": "s_basile1", "who": "basile", "after": "e_basile", "title": "Une lame qui a servi",
		"ask": "Une arme refaite, c’est une arme qui a une histoire. Refais-en une au râtelier, n’importe laquelle, et montre-moi le tranchant.",
		"thanks": "Hm. Hm ! Là, tu vois cette ligne bleue ? C’est la bête qui signe. On ne la polit jamais.",
		"need": {"arms": 1}, "shards": 260},
	{"id": "s_basile2", "who": "basile", "after": "s_basile1", "title": "Le douzième nom",
		"ask": "Mon marteau vient du Haut Fourneau. Onze noms dessus. Monte voir s’il reste une enclume, et rapporte-moi six cuivres rouillés : je veux refaire l’alliage de là-bas.",
		"thanks": "Même couleur. Couleur d’abricot, ils disaient. J’ai gravé le douzième nom. Le tien, tête de bois. Tiens-le un instant. Lourd, hein ? C’est les onze autres.",
		"need": {"places": ["fonderie"], "items": {"cuivre_rouille": 6}}, "shards": 320, "perk": "alliage", "gain": "L’alliage des Fonderies : +5 % de dégâts des tirs"},
	{"id": "s_tao1", "who": "tao", "after": "e_tao", "title": "Une scène sans personne",
		"ask": "Il y a un théâtre dehors, à l’est, avec des gradins d’herbe. Personne n’y a joué depuis… depuis eux. Va t’asseoir au premier rang et dis-moi si ça sonne encore.",
		"thanks": "Les lucioles font la rampe ? Alors il est ouvert. Il manque juste quelqu’un pour avoir le trac.",
		"need": {"place": "theatre"}, "shards": 260},
	{"id": "s_tao2", "who": "tao", "after": "s_tao1", "title": "La note du dessous",
		"ask": "Toutes mes chansons s’arrêtent un peu trop haut. Il leur manque une note dessous, très loin. Je crois que c’est celle de la Grande Cloche, au sud. Si un jour elle sonnait…",
		"thanks": "Je l’ai entendue du pont. J’ai tout réaccordé en pleurant, ce n’est pas pratique. Tiens. C’est la première corde qui sonne juste.",
		"need": {"vespers": true}, "shards": 600, "perk": "corde", "gain": "La corde de Tao : ultime chargé 15 % plus vite"},
	{"id": "s_lison1", "who": "lison", "after": "e_lison", "title": "Le poirier du milieu",
		"ask": "Au Verger clos, dans le marais, il y a un poirier que personne n’a planté. Enfin, que personne d’ici n’a planté. Va voir s’il donne encore.",
		"thanks": "Il donne ! Tu te rends compte ? Quelqu’un s’est mis à genoux pour nous, il y a cent ans. Je vais en planter un aussi. Pour après.",
		"need": {"place": "verger"}, "shards": 240},
	{"id": "s_lison2", "who": "lison", "after": "s_lison1", "title": "Portraits de monstres",
		"ask": "Je voudrais les voir de près sans qu’ils me voient de près. Tu as l’œil de verre, là. Rapporte-moi cinq portraits. De bêtes, hein, pas de Basile.",
		"thanks": "Oh, celle-là a les cils longs. Et lui, il boude ! Je les accroche au-dessus des haricots. Ça fera réfléchir les Sauteurs.",
		"need": {"kept": ["photo", "shots", 5, "Portraits"]}, "shards": 360},
]

## [when, words]: said once, the first time one speaks to them after it has become true; "when" is read by live().
const REMARKS := {
	"mira": [
		["q0", "Le Broussard de la Grand-Place ? Les pavés vont repousser. Enfin, l’herbe entre les pavés. C’est ce que je voulais dire."],
		["blesse", "Ne bouge pas. … Voilà. Tu sais que ça se boit aussi avant de tomber ?"],
		["pluie", "Quelle belle pluie. Va te mettre à l’abri, elle n’est pas pour toi, elle est pour les bacs."],
		["@mere", "Tu as vu l’Arbre-mère ? On dit que ses racines passent sous la ville. Moi je dis que c’est la ville qui est posée dessus."],
		["echos1", "Tu sens l’ambre et la poussière. Tu as croisé ceux de la nuit. Ils ne font pas de mal. Ils arrosent, des fois."],
		["vespers", "Quand la cloche a sonné, tous mes semis se sont levés le lendemain. Je ne l’explique pas. Je note."],
	],
	"basile": [
		["q0", "Une première bête, ça se fête. Une deuxième, ça se raconte. À partir de la troisième, on répare."],
		["q1", "Tu as cassé du verre qui court. Et tu as encore tes dix doigts. Respect."],
		["arme1", "Je la reconnais, celle-là. Elle ne fait plus le même bruit quand tu marches."],
		["q6", "Tu as éteint le dernier feu des Fonderies… Donne-moi une minute. … C’est bon. Beau travail."],
		["riche", "Tu tintes. Soit tu dépenses, soit tu apprends à marcher plus doucement."],
		["vespers", "Ce bronze-là, on ne sait plus le couler. J’ai essayé toute la semaine. J’ai fait une très belle casserole."],
	],
	"sol": [
		["vent1", "Alors, c’est comment, là-haut ? Moi je me tiens au courrier, ça fait contrepoids."],
		["colis1", "Tu as reçu mon colis ? Le parachute, c’est un rideau d’Éloi. Ne lui dis pas."],
		["@phare", "Tu es allé jusqu’au Phare ! Le gardien n’a jamais réclamé son courrier. Il en envoie, par contre. À personne."],
		["brume", "Par ce temps, je livre au son. Trois pas après la fontaine, un juron : c’est Basile."],
		["q3", "La Vouivre est tombée ? Alors la route du nord est à nous ! … J’avoue que j’aimais bien courir plus vite qu’elle."],
		["echosfin", "Tu les as vus partir ? … Moi aussi, une fois. J’avais une lettre pour eux. Je ne l’ai pas donnée, je l’ai lue tout haut."],
	],
	"anouk": [
		["carnet1", "Une page de Colombe ! Pose-la à plat, jamais au soleil. Et regarde les ombres : elle peignait toujours avant midi, ou après la pluie."],
		["carnet12", "Les douze… Alors tu sais. Elle a fini ici, au bord du canal, et elle a rangé ses pinceaux. Sa dernière page, c’est nous."],
		["@coupole", "De la Coupole, on voit ma carte en vrai. J’ai trouvé deux erreurs. Dans la vallée, pas dans la carte."],
		["nuit", "La nuit, je dessine ce qu’on entend. C’est une carte aussi. Là, il y a un hibou ; là, il n’y a rien, et c’est important."],
		["@cargo", "Tu as marché sur L’Échouée ? Compte les cabines, la prochaine fois. Moi, j’en trouve une de plus à chaque visite."],
		["q4", "La forêt a cessé d’avancer. J’ai effacé la flèche. Ça m’a fait quelque chose."],
	],
	"eloi": [
		["q0", "Un Broussard de moins, un convive de plus ! Assieds-toi, c’est toi qui racontes."],
		["q5", "Une cabine de bateau avec des pinces dessous. Et tu veux que je croie que tu n’as rien bu ?"],
		["aube", "Déjà debout ? Ou pas encore couché ? Dans les deux cas, il reste du pain."],
		["@velodrome", "Le Vélodrome ! Mon arrière-grand-oncle y a perdu une course contre un chevreuil. On n’en parle pas aux repas."],
		["blesse", "Toi, tu as besoin de bouillon. Ce n’est pas une question."],
		["vespers", "Le soir de la cloche, tout le monde est sorti avec sa cuillère à la main. Personne n’a parlé. La soupe a refroidi. C’était parfait."],
	],
	"salome": [
		["echos1", "Tu les as entendus ? Assieds-toi. Dis-moi les mots, n’arrange rien. … « Encore un banc ». Oui. C’est bien eux."],
		["echos13", "Treize heures sur quatorze. Il manque la dernière, celle du départ. Va au Quai des Grues. Avant l’aube. Et ne fais pas de bruit."],
		["echosfin", "Ils t’ont regardé ? … Alors ils savent. Tu te rends compte ? Quelqu’un, là-bas, sait que nous sommes là."],
		["carnet1", "Le carnet de Colombe devrait dormir ici, dans une boîte. Mais un livre qui marche, c’est encore mieux."],
		["pluie", "J’aime lire quand il pleut. Les gouttes tournent les pages un peu avant moi."],
		["q4", "La Couronne-Ronce est dans les plus vieux contes. À la fin, quelqu’un la salue et rentre chez lui. J’ai ajouté ton prénom dans la marge."],
	],
	"tao": [
		["q1", "La Verrelame chante en do quand elle court. Tu l’as entendue ? Et quand elle est tombée ? … Non. Garde-le."],
		["@theatre", "Tu es allé t’asseoir au théâtre ? On devrait y retourner tous. Avec des chaises, je me méfie de l’herbe."],
		["nuit", "Reste encore un morceau. Après, je joue celle que je ne joue à personne, et tu feras semblant de dormir."],
		["star", "Tu as touché une étoile tombée ? Elle est comment ? … Tiède. Je m’en doutais. Ça se joue en mineur."],
		["echos1", "Il y en a un, la nuit, qui a un violon. J’ai appris sa valse par cœur, de loin. Je crois qu’il le sait."],
		["vespers", "Maintenant, chaque soir, j’attends que les cloches aient fini avant de commencer. C’est elles, la première partie."],
	],
	"lison": [
		["q0", "C’est toi qui as eu le gros de la place ? Il me mangeait les courges par-dessus le mur. Bien fait. Un peu triste, mais bien fait."],
		["@orangerie", "Tu es passé par la Grande Serre ! Tu m’as rapporté un citron ? Non ? Ce n’est pas grave. Un peu."],
		["photo1", "Tu fais des portraits ? Fais les fraises, elles sont très photogéniques le matin."],
		["pluie", "Il pleut ! Vite, rentre les… ah non. C’est très bien, qu’ils restent dehors."],
		["wisp", "Un follet t’a pris par la main ? Moi il m’a menée jusqu’à l’arrosoir. Je l’ai laissé là-bas, il avait des têtards."],
		["vespers", "J’ai planté mon poirier le soir de la cloche. Reviens dans dix ans. Tu auras faim."],
	],
}


func setup() -> void:
	kept.get_or_add("said", [])


func chapters() -> Array:
	return ERRANDS.filter(func(e): return not e.need.has("kept") or game.plus.find(e.need.kept[0]) != null)


func closed(id: String) -> bool:
	return game.progress.errands.get(id, {}).get("state", "") == "done"


## The next chapter of someone whose first request is done; {} when there is none.
func next_errand(who: String) -> Dictionary:
	var list := chapters()
	var ids := list.map(func(e): return e.id)
	for e in list:
		var before: String = e.after
		while before in ERRANDS.map(func(o): return o.id) and not before in ids:      # a chapter taken out does not close the road
			before = ERRANDS[ERRANDS.map(func(o): return o.id).find(before)].after
		if e.who == who and not closed(e.id) and closed(before):
			return e
	return {}


## Something to say about what has just been lived, once; "" otherwise.
func remark(who: String) -> String:
	for r in REMARKS.get(who, []):
		var id: String = who + ":" + r[0]
		if not id in kept.said and live(r[0]):
			kept.said.append(id)
			return r[1]
	return ""


func count(name: String, what: String) -> int:
	var m = game.plus.find(name)
	var v = m.kept.get(what, 0) if m else 0
	return v if v is int else int(v) if v is float else v.size()


func live(when: String) -> bool:
	var p = game.progress
	var light = game.world.light
	if when.begins_with("@"):
		return when.substr(1) in p.places_found
	if when.length() == 2 and when.begins_with("q"):
		return p.cleared.has(when)
	match when:
		"vespers": return p.vespers
		"echos1": return count("echos", "heard") >= 1
		"echos13": return count("echos", "heard") == 13
		"echosfin": return count("echos", "heard") >= 14
		"carnet1": return count("carnet", "found") >= 1
		"carnet12": return count("carnet", "found") >= 12
		"vent1": return count("vent", "best") >= 1
		"colis1": return count("rencontres", "letters") >= 1
		"star": return count("rencontres", "stars") >= 1
		"wisp": return count("rencontres", "wisps") >= 1
		"photo1": return count("photo", "shots") >= 1
		"arme1": return p.arms.values().any(func(n): return int(n) > 0)
		"riche": return p.shards >= 2500
		"blesse": return game.player.hp < game.player.max_hp * 0.45
		"nuit": return light.night > 0.7
		"aube": return light.hour > 4.8 and light.hour < 7.2
		"pluie": return light.weather in ["pluie", "orage"]
		"brume": return light.weather == "brume"
	return false


func tally() -> Array:
	return []
