extends "res://friches/plus/ajout.gd"
## Ulysse the pedlar. Every morning his cart stands by another road of the valley; a kite with two eyes flies over it
## and is seen from one hill to the next. Three goods a day, one of them rare and dear, a cone of chestnuts for
## whoever looks cold, and a donkey about which one had better say nothing.
## The cart: plus/colporteur/etape.gd. Everything here goes away with its name in plus.gd LIST.

const Cart := preload("res://friches/plus/colporteur/etape.gd")
const BUILD := 520.0               # metres from which it is built, then kept
const NEAR := 16.0

## at, yaw: middle of the cart and the way its counter looks (towards the road). Flat, dry and clear, chosen by
## measuring the roads of the atlas. The order is the one of the days: never twice on the same side.
const SPOTS := [
	{"at": Vector2(11.9, 281.6), "yaw": -1.817, "name": "sur la route de la Porte Sud",
		"word": "Deux heures que je surveille cette route. Elle n’a pas bougé. C’est du sérieux, comme route."},
	{"at": Vector2(586.6, 324.1), "yaw": -1.265, "name": "sur la route de la côte",
		"word": "Tout ce qui sent le sel est à moitié prix. C’est-à-dire tout, donc rien. Je garde mes prix."},
	{"at": Vector2(-162.3, 241.5), "yaw": -0.346, "name": "sur le chemin du Vélodrome",
		"word": "J’ai fait un tour de piste avec la charrette. On m’a dit troisième. Je courais seul."},
	{"at": Vector2(436.9, -307.1), "yaw": 0.943, "name": "sur la route des Fonderies",
		"word": "Ici la terre est encore tiède. Les marrons cuisent tout seuls, et moi je me fais payer pour attendre."},
	{"at": Vector2(228.4, 541.7), "yaw": 2.614, "name": "près de la Rue des Lilas",
		"word": "Quelqu’un arrose ces lilas. Je passe depuis neuf ans, je n’ai jamais vu qui. J’ai laissé un arrosoir neuf."},
	{"at": Vector2(-51.5, -199.1), "yaw": 1.361, "name": "sur la route du Beffroi",
		"word": "On monte vers les landes ? Prends des forces. Là-haut, même le vent s’assied de temps en temps."},
	{"at": Vector2(-594.3, 457.1), "yaw": -1.298, "name": "près des Tunnels de verre",
		"word": "Ne fais pas de bruit avec les bouteilles. Les vitres d’en face croient reconnaître la famille."},
	{"at": Vector2(603.3, -35.9), "yaw": -1.409, "name": "au-dessus du Relais du carrefour",
		"word": "Quatre routes, et tout le monde me demande la cinquième. Je leur vends une corde et je dis « tout droit »."},
	{"at": Vector2(-143.4, 670.1), "yaw": -2.564, "name": "sur le chemin de la Fête foraine",
		"word": "La grande roue tourne toute seule, certains soirs. Je ne vends rien contre ça. J’ai seulement des marrons."},
	{"at": Vector2(-171.1, -4.4), "yaw": 0.402, "name": "sur la route de l’École",
		"word": "J’ai encore du retard sur ma rédaction. Sujet : « Racontez un voyage. » Je n’ai pas fini."},
	{"at": Vector2(-615.8, 126.0), "yaw": 2.093, "name": "près de l’Autoroute avalée",
		"word": "Ils allaient très vite, à ce qu’il paraît. Personne n’a pu me dire ce qu’il y avait au bout."},
	{"at": Vector2(-732.7, -68.4), "yaw": 0.614, "name": "à l’ombre de l’Arbre-mère",
		"word": "Je lui ai proposé un tuteur. L’Arbre n’a pas répondu. Il a poussé d’un doigt, je crois que c’est non."},
]

## What he says of what he sells. n: how many in one lot; price of the lot.
const GOODS := {
	"herbe_soin": [3, 48, "Cueillie par une dame qui ne ment jamais."],
	"champignon_bleu": [2, 50, "Ils brillent dans le noir. Le noir ne s’en plaint pas."],
	"miel_sauvage": [2, 72, "Le pot n’est pas compris. Bon, si."],
	"cuivre_rouille": [3, 62, "Il a cent ans d’avance sur le neuf."],
	"fibre_lierre": [4, 54, "Ça tient tout, sauf les promesses."],
	"os_leger": [2, 58, "Trouvés comme ça, bien rangés. Je n’ai pas demandé."],
	"cristal_eau": [2, 74, "Tiens-le à l’oreille. Voilà, une rivière."],
	"broussard_cuir": [1, 85, "La mousse repart si tu l’arroses."],
	"verrelame_ecaille": [1, 95, "Trois arcs-en-ciel garantis, un quatrième possible."],
	"verrelame_eclat": [2, 90, "Emballé dans neuf chaussettes. Les chaussettes, je les reprends."],
	"ronce_ecorce": [1, 90, "Elle sent la pluie d’avant-hier."],
	"ronce_bois": [1, 95, "Une fleur s’est ouverte ce matin, dans la caisse."],
	"vouivre_membrane": [1, 105, "Avant l’orage, elle se plie toute seule."],
	"carapace_pierre": [1, 105, "C’est Baudet qui l’a portée. Il en parle encore."],
	"porte_epave_carapace": [1, 110, "On entend la mer dedans, mais loin."],
	"braisard_cuir": [1, 115, "Ne le range pas près du beurre."],
	"seve_vive": [1, 330, "Une seule goutte, et ma canne a fait des feuilles."],
	"prisme_pur": [1, 340, "Je l’ai regardé un soir entier. J’ai raté le dîner."],
	"coeur_ronce": [1, 360, "Il bat une fois par jour. Il faut être là."],
	"oeil_orage": [1, 370, "Il cligne quand le temps va changer. Moi aussi."],
	"ambre_fossile": [1, 370, "Il y a un été entier là-dedans."],
	"perle_brume": [1, 360, "Le matin, elle fait une petite brume pour elle toute seule."],
	"coeur_fourneau": [1, 390, "C’est lui qui chauffe les marrons. Ne le répète pas."],
}
const PLAIN := ["herbe_soin", "champignon_bleu", "miel_sauvage", "cuivre_rouille", "fibre_lierre", "os_leger", "cristal_eau"]
const FINE := {0: "broussard_cuir", 1: "verrelame_ecaille", 2: "ronce_bois", 3: "vouivre_membrane", 4: "carapace_pierre", 5: "porte_epave_carapace", 6: "braisard_cuir"}
const STOCK := [3, 2, 1]           # how many lots of each he has in a day

const CHESTNUTS := [
	"Marrons brûlants. Tu gardes les mains au chaud encore un kilomètre.",
	"Il en a glissé un de plus. Il en glisse toujours un de plus.",
	"Le cornet est fait d’une vieille carte. On y lit encore « mer ».",
]
const DONKEY := [
	"Baudet accepte la caresse. Baudet dit « bêê ». Ulysse tousse très fort.",
	"« C’est un âne, dit Ulysse. Il est timide sur la question. »",
	"Baudet a de la paille sur le chapeau, ou un chapeau de paille. Il ne tranche pas.",
	"Sous la laine, il y a une clochette, un nœud, et une très bonne opinion de soi.",
]

var cart
var building := false
var spot := -1
var day := -1
var shelf: Array = []              # today's goods: {item, n, price, text, left}
var clock := 0.0
var bought := -10.0                # when, for a small flourish
var wrong := -10.0
var said := ""


func setup() -> void:
	cart = Cart.new()
	cart.begin(game.world, {"key": "colporteur", "name": "Ulysse", "at": Vector2.ZERO, "radius": 6.0, "region": "", "kind": "cart", "y": 0.0})
	cart.plan()
	settle()


func _exit_tree() -> void:
	if cart and cart.body.is_valid():
		PhysicsServer3D.free_rid(cart.body)


## Where he is today, and with what.
func settle() -> void:
	day = game.progress.day
	spot = int(game.auto.colporteur) % SPOTS.size() if game.auto.has("colporteur") else posmod(day, SPOTS.size())
	var s: Dictionary = SPOTS[spot]
	cart.place.at = s.at
	cart.carry(Cart.ground_frame(game.world.atlas, s.at, s.yaw))
	if cart.slate:
		cart.slate.text = notice()
	stock()


func stock() -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = hash("ulysse %d" % day)
	var known := []
	for id in 7:
		if int(game.progress.slain.get(str(id), 0)) > 0:
			known.append(id)
	var plain: Array = PLAIN.duplicate()
	var list := [plain.pop_at(dice.randi() % plain.size())]
	list.append(FINE[known[dice.randi() % known.size()]] if known.size() and dice.randf() < 0.65 else plain[dice.randi() % plain.size()])
	list.append(game.progress.RARE[known[dice.randi() % known.size()] if known.size() and dice.randf() < 0.7 else dice.randi() % 7])
	if int(kept.get("day", -1)) != day:
		kept.day = day
		kept.sold = [0, 0, 0]
		kept.met = false
		kept.cone = false
	shelf.clear()
	for i in 3:
		var g: Array = GOODS[list[i]]
		var price := int(round(g[1] * dice.randf_range(0.9, 1.12)))
		shelf.append({"item": list[i], "n": g[0], "price": price, "text": g[2], "left": STOCK[i] - int(kept.sold[i])})


func notice() -> String:
	return "Aujourd’hui\n%s\n%s\net une rareté" % [game.progress.label(shelf[0].item).to_lower(), game.progress.label(shelf[1].item).to_lower()] if shelf.size() == 3 else ""


func build() -> void:
	building = true
	cart.clock = Time.get_ticks_usec()
	await cart.build()
	cart.built = true
	building = false
	settle()


func update(delta: float) -> void:
	if cart == null or cart.doc.is_empty():
		return
	if game.progress.day != day:
		settle()
		kept.rumour = true
		game.later(6.0, rumour)
	var eye: Vector3 = game.cam.global_position
	var d := Vector2(eye.x, eye.z).distance_to(SPOTS[spot].at)
	if not cart.built:
		if d < BUILD and not building:
			build()
		return
	cart.hide_all(d > BUILD * 1.5)
	if d < BUILD * 1.5:
		cart.update(game.cam, delta)
	clock -= delta
	if clock > 0.0:
		return
	clock = 0.5
	if d < NEAR and not kept.met and not game.hunting:
		kept.met = true
		kept.known = true
		game.journey.reveal(SPOTS[spot].at, 30.0)
		game.notify("Ulysse a posé sa charrette %s." % SPOTS[spot].name, "good")
		game.progress.save()


## In the morning, somebody always has seen the kite.
func rumour() -> void:
	if game.hunting or game.menu != "":
		return
	var me: Vector3 = game.here()
	var to: Vector2 = SPOTS[spot].at - Vector2(me.x, me.z)
	if to.length() < 60.0:
		return
	var names := ["au sud", "au sud-est", "à l’est", "au nord-est", "au nord", "au nord-ouest", "à l’ouest", "au sud-ouest"]
	game.notify("Un cerf-volant s’est levé %s, %s." % [names[posmod(roundi(atan2(to.x, to.y) / (PI / 4.0)), 8)], "tout près" if to.length() < 300.0 else ("à bonne distance" if to.length() < 700.0 else "très loin")], "info")


func prompts() -> Array:
	if cart == null or not cart.built or game.hunting:
		return []
	if game.here().distance_squared_to(cart.frame.origin) > 80.0:
		return []
	var out := [[cart.frame * cart.mark("client").at, 2.3, 0.15, "Voir ce qu’Ulysse a déballé", open]]
	if not kept.get("cone", false):
		out.append([cart.frame * cart.mark("marrons").at, 1.7, 0.45, "Prendre un cornet de marrons", chestnuts])
	out.append([cart.frame * (cart.mark("baudet").at + Vector3(0, 0.8, 0)), 1.7, 0.45, "Caresser l’âne", pet])
	return out


func open() -> void:
	said = SPOTS[spot].word
	game.open_menu("plus_colporteur")
	game.sfx("talk", cart.owl.at)


func chestnuts() -> void:
	kept.cone = true
	var k := int(kept.get("cones", 0))
	kept.cones = k + 1
	game.notify(CHESTNUTS[k % CHESTNUTS.size()], "good")
	game.sfx("marrons", cart.frame * cart.mark("marrons").at)
	if game.player:
		game.player.heal_rate = 60.0
		game.player.heal_left = 1.5
	game.progress.save()


func pet() -> void:
	var k := int(kept.get("caresses", 0))
	kept.caresses = k + 1
	cart.voice("baudet_%d" % (k % 3 + 1), cart.frame * cart.mark("baudet").at + Vector3(0, 1.1, 0), -2.0)
	game.notify(DONKEY[k % DONKEY.size()], "info")


func buy(i: int) -> void:
	var g: Dictionary = shelf[i]
	if g.left <= 0:
		said = "Plus rien dans cette caisse. Demain, ailleurs, peut-être."
		game.sfx("ui_back")
		return
	if game.progress.shards < g.price:
		said = "Il manque %d éclats. Je peux attendre, je suis très bon pour ça." % (g.price - game.progress.shards)
		wrong = Time.get_ticks_msec() * 0.001
		game.sfx("ui_back")
		return
	game.progress.shards -= g.price
	game.progress.add(g.item, g.n)
	g.left -= 1
	kept.sold[i] = int(kept.sold[i]) + 1
	kept.purchases = int(kept.get("purchases", 0)) + 1
	bought = Time.get_ticks_msec() * 0.001
	said = ["Bon choix. Je dis toujours ça, mais là je le pense.", "Je te l’emballe ? Non ? Tant mieux, je ne sais pas faire.", "Prends-en soin. Ou use-le. C’est pareil, au fond."][int(kept.purchases) % 3] if i < 2 else "Tu l’emportes ? Alors regarde-le bien d’abord. Voilà. Maintenant il est à toi."
	game.sfx("relic" if i == 2 else "gather")
	game.progress.save()


# ---------------------------------------------------------------- the counter

func menu_input(step: int, side: int, accept: bool, back: bool, _event: InputEvent) -> void:
	if back:
		game.close_menu()
		return
	if step + side != 0:
		game.step_index(signi(step + side), 3)
	if accept:
		buy(clampi(game.hud.index, 0, 2))


## The cart stays in sight behind; three labels lie on the cloth in front of it.
func draw_menu(hud) -> void:
	var now := Time.get_ticks_msec() * 0.001
	hud.index = clampi(hud.index, 0, 2)
	for i in 24:                       # the evening comes from below
		hud.draw_rect(Rect2(0, 250 + i * 19.6, 1280, 19.7), Color(0.05, 0.035, 0.025, 0.90 * smoothstep(0.0, 1.0, i / 15.0)))
	hud.text("Ulysse, colporteur", Vector2(96, 336), 30, hud.CREAM, hud.serif)
	hud.text(SPOTS[spot].name, Vector2(98, 358), 14, Color(hud.CREAM, 0.62), hud.serif)
	hud.draw_multiline_string(hud.serif, Vector2(430, 326), "« %s »" % said, HORIZONTAL_ALIGNMENT_LEFT, 560, 19, 3, Color(hud.CREAM, 0.95))
	var purse := "%d éclats" % game.progress.shards
	hud.text(purse, Vector2(1000, 336), 22, hud.GOLD if now - wrong > 0.6 else hud.RUST, hud.serif, HORIZONTAL_ALIGNMENT_RIGHT, 186)
	for i in 3:
		var g: Dictionary = shelf[i]
		var on: bool = i == hud.index
		var r := Rect2(96 + i * 370, 388 - (8 if on else 0), 348, 262)
		hud.hotspot(r, i)
		label(hud, r, g, i, on, now)
	hud.text("← → choisir     Entrée acheter     Échap repartir", Vector2(0, 694), 13, Color(hud.CREAM, 0.6), hud.font, HORIZONTAL_ALIGNMENT_CENTER, 1280)


func label(hud, r: Rect2, g: Dictionary, i: int, on: bool, now: float) -> void:
	var gone: bool = g.left <= 0
	var ink: Color = Color(hud.PEN, 0.45 if gone else 1.0)
	var cut := 26.0
	var tag := PackedVector2Array([r.position + Vector2(cut, 0), Vector2(r.end.x - cut, r.position.y), Vector2(r.end.x, r.position.y + cut), r.end, Vector2(r.position.x, r.end.y), r.position + Vector2(0, cut)])
	var shade := PackedVector2Array()
	for p in tag:
		shade.append(p + Vector2(3, 7 if on else 4))
	hud.draw_colored_polygon(shade, Color(0, 0, 0, 0.42))
	hud.draw_colored_polygon(tag, hud.PAPER.lightened(0.10 if on else 0.0) if not gone else hud.PAPER.darkened(0.18))
	tag.append(tag[0])
	hud.draw_polyline(tag, Color(hud.RUST, 0.95) if on else Color(hud.PEN, 0.30), 2.0 if on else 1.2, true)
	var eyelet := Vector2(r.get_center().x, r.position.y + 15)
	hud.draw_circle(eyelet, 6.5, Color(hud.PEN, 0.75))
	hud.draw_circle(eyelet, 3.6, Color(0.08, 0.06, 0.04))
	hud.draw_line(eyelet + Vector2(0, -2), eyelet + Vector2(-9, -30), Color(0.80, 0.70, 0.50), 1.6, true)
	hud.draw_line(eyelet + Vector2(0, -2), eyelet + Vector2(8, -31), Color(0.80, 0.70, 0.50), 1.6, true)
	drawing(hud, Vector2(r.position.x + 62, r.position.y + 106), i, Color(ink, ink.a * 0.9))
	var x := r.position.x + 116
	hud.draw_multiline_string(hud.serif, Vector2(x, r.position.y + 66), game.progress.label(g.item), HORIZONTAL_ALIGNMENT_LEFT, 216, 23, 2, ink)
	var two: bool = hud.serif.get_string_size(game.progress.label(g.item), HORIZONTAL_ALIGNMENT_LEFT, -1, 23).x > 214.0
	var y := r.position.y + (118 if two else 92)
	hud.text(("rare" if i == 2 else ("par %d" % g.n if g.n > 1 else "à la pièce")) + "   ·   tu en as %d" % game.progress.owned(g.item), Vector2(x, y), 13, Color(hud.RUST if i == 2 else hud.PEN, 0.75 * ink.a), hud.font)
	hud.draw_multiline_string(hud.serif, Vector2(r.position.x + 28, r.position.y + 170), g.text, HORIZONTAL_ALIGNMENT_CENTER, r.size.x - 56, 16, 2, Color(hud.PEN, 0.85 * ink.a))
	hud.draw_line(Vector2(r.position.x + 28, r.end.y - 52), Vector2(r.end.x - 28, r.end.y - 52), Color(hud.PEN, 0.22), 1.0)
	if gone:
		hud.text("vendu", Vector2(r.position.x, r.end.y - 19), 24, Color(hud.RUST, 0.8), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)
		return
	var dear: bool = game.progress.shards < g.price
	hud.text("%d éclats" % g.price, Vector2(r.position.x + 28, r.end.y - 19), 24, Color(hud.RUST if dear else hud.PEN, 0.95), hud.serif)
	hud.text("il en reste %d" % g.left if g.left > 1 else "le dernier" if i < 2 else "un seul", Vector2(r.position.x + 28, r.end.y - 21), 13, Color(hud.PEN, 0.6), hud.font, HORIZONTAL_ALIGNMENT_RIGHT, r.size.x - 56)
	if on and now - bought < 0.5:
		hud.draw_rect(r, Color(1.0, 0.86, 0.55, 0.35 * (1.0 - (now - bought) / 0.5)))


## Three small drawings in ink: a jar under its cloth, a parcel, a casket ajar.
func drawing(hud, c: Vector2, i: int, ink: Color) -> void:
	var line := func(points: Array, w := 1.8) -> void:
		var p := PackedVector2Array()
		for q in points:
			p.append(c + q)
		hud.draw_polyline(p, ink, w, true)
	var wash := func(points: Array, tint: Color) -> void:
		var p := PackedVector2Array()
		for q in points:
			p.append(c + q)
		hud.draw_colored_polygon(p, Color(tint, 0.55 * ink.a))
	match i:
		0:
			var jar := [Vector2(-19, -18), Vector2(-24, -8), Vector2(-24, 28), Vector2(-19, 35), Vector2(19, 35), Vector2(24, 28), Vector2(24, -8), Vector2(19, -18)]
			wash.call([Vector2(-23, 4), Vector2(-24, 28), Vector2(-19, 35), Vector2(19, 35), Vector2(24, 28), Vector2(23, 4)], Color("c9922f"))
			line.call(jar + [jar[0]])
			wash.call([Vector2(-26, -17), Vector2(-17, -31), Vector2(17, -31), Vector2(26, -17), Vector2(12, -21), Vector2(0, -16), Vector2(-12, -21)], hud.RUST)
			line.call([Vector2(-26, -17), Vector2(-17, -31), Vector2(17, -31), Vector2(26, -17), Vector2(12, -21), Vector2(0, -16), Vector2(-12, -21), Vector2(-26, -17)], 1.6)
			line.call([Vector2(-20, -21), Vector2(20, -21)], 1.2)
			line.call([Vector2(-23, 4), Vector2(-8, 6), Vector2(8, 3), Vector2(23, 4)], 1.1)
			line.call([Vector2(-16, 12), Vector2(-16, 26)], 1.0)
		1:
			wash.call([Vector2(-32, -10), Vector2(8, -20), Vector2(34, -8), Vector2(34, 22), Vector2(-4, 34), Vector2(-32, 20)], Color("a98a5c"))
			line.call([Vector2(-32, -10), Vector2(8, -20), Vector2(34, -8), Vector2(34, 22), Vector2(-4, 34), Vector2(-32, 20), Vector2(-32, -10), Vector2(-4, 2), Vector2(34, -8)])
			line.call([Vector2(-4, 2), Vector2(-4, 34)])
			line.call([Vector2(-14, -15), Vector2(14, -3), Vector2(14, 28)], 1.3)
			line.call([Vector2(-19, -4), Vector2(20, -14), Vector2(20, -14)], 1.3)
			line.call([Vector2(-19, -4), Vector2(-19, 26)], 1.3)
			line.call([Vector2(0, -10), Vector2(-10, -24), Vector2(-15, -14), Vector2(0, -10), Vector2(9, -26), Vector2(15, -17), Vector2(0, -10)], 1.4)
		2:
			wash.call([Vector2(-30, 2), Vector2(30, 2), Vector2(30, 32), Vector2(-30, 32)], Color("7a4a2c"))
			var t := Time.get_ticks_msec() * 0.001
			for k in 7:                # what shines inside
				var a := -PI * (k + 1) / 8.0
				var far := 30.0 + 5.0 * sin(t * 1.3 + k * 1.7)
				hud.draw_line(c + Vector2(0, 0) + Vector2.from_angle(a) * 14.0, c + Vector2.from_angle(a) * far, Color(0.86, 0.62, 0.20, 0.55 * ink.a), 2.0, true)
			hud.draw_circle(c + Vector2(0, -2), 9.0, Color(0.95, 0.76, 0.36, 0.85 * ink.a))
			line.call([Vector2(-30, 2), Vector2(30, 2), Vector2(30, 32), Vector2(-30, 32), Vector2(-30, 2)])
			line.call([Vector2(-30, 2), Vector2(-37, -14), Vector2(-33, -30), Vector2(22, -34), Vector2(30, 2)], 1.4)
			line.call([Vector2(-5, 2), Vector2(-5, 14), Vector2(5, 14), Vector2(5, 2)], 1.3)


# ---------------------------------------------------------------- on the map

func draw_map(hud) -> void:
	if not kept.get("met", false) or int(kept.get("day", -1)) != game.progress.day:
		return
	var c: Vector2 = hud.on_map(SPOTS[spot].at)
	var k := Vector2(5, -12)
	hud.draw_line(c, c + k * 0.6, hud.PEN, 1.2, true)
	var kite := PackedVector2Array([c + k + Vector2(0, -9), c + k + Vector2(6, -2), c + k + Vector2(0, 7), c + k + Vector2(-6, -2)])
	hud.draw_colored_polygon(kite, hud.RUST)
	hud.draw_circle(c + k + Vector2(-2, -2), 1.2, hud.PAPER)
	hud.draw_circle(c + k + Vector2(2, -2), 1.2, hud.PAPER)
	hud.draw_circle(c, 2.0, hud.PEN)
	if hud.view_zoom > 0.8:
		hud.pen_text("Ulysse, aujourd’hui", c + Vector2(-80, 16), 12, hud.RUST, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 160)
