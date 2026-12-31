extends "res://friches/sites/chemins/lieu.gd"
## Les Roulottes: the caravans of the Oriel family, star showmen. They leave tomorrow, as they have been saying
## for a century. Their fire is cold, but the wood is dry: light it, the paper lanterns follow, and one may sit
## down for a tale. Models: outputs/Blender/friches/chemin_roulottes.py.

const Evening := preload("res://friches/sites/chemins/veillee.gd")
const TALES := [
	["Le grand-père Oriel vendait la Grande Ourse au détail.", "Une étoile par famille, payée d’avance, livrée la nuit même.", "Personne ne s’est jamais plaint de la livraison."],
	["On montrait Saturne pour deux sous.", "Les gens regardaient dans le tuyau, puis regardaient le grand-père, puis de nouveau dans le tuyau.", "« C’est peint, disaient-ils. — Bien sûr, disait-il. Mais par qui ? »"],
	["La tante Zélie avait peur du noir.", "C’est pour ça qu’elle a épousé un montreur d’étoiles :", "elle voulait quelqu’un qui sache où sont les lampes."],
	["Un soir de pluie, il a fallu rembourser tout un village.", "Le grand-père a rendu les pièces, puis il a fait asseoir le monde sous la tente.", "Il a raconté le ciel pendant trois heures.", "Le lendemain, chacun est revenu payer."],
	["L’ours en bois, sur la table, n’est pas un jouet.", "C’est le comptable.", "On lui posait la recette entre les pattes, et jamais il n’en a manqué une pièce."],
	["La roulotte rouge n’a pas de porte à clef.", "« Un voleur, disait Zélie, c’est un visiteur qui n’ose pas demander. »", "Une fois, on leur a pris une casserole.", "Elle est revenue au printemps, étamée de neuf."],
	["Quand les villes se sont tues, on a mieux vu les étoiles.", "Les gens n’avaient plus besoin des Oriel pour les trouver.", "« Tant mieux, a dit le grand-père. Il en restera pour les noms. »", "Et il a passé dix ans à en donner."],
	["Il y a une étoile qui s’appelle Marthe.", "Elle est juste au-dessus du sémaphore, un peu à gauche, pas très brillante.", "La vraie Marthe non plus ne l’était pas, disait-on.", "Mais on la voyait de partout."],
	["Le cerf-volant du pin, c’est le petit dernier qui l’a fabriqué.", "Il voulait décrocher une étoile pour sa mère.", "La ficelle était trop courte de peu, d’après lui."],
	["« Nous partons demain. »", "Ils l’ont écrit sur le panneau, un matin, il y a cent ans.", "Tous les soirs, quelqu’un relisait la phrase et disait :", "« Vous voyez bien que ce n’est pas encore demain. »"],
	["On met toujours six assiettes. Ils étaient cinq.", "La sixième est pour celui qui passera quand la soupe sera chaude.", "Voilà. Tu sais où est ta chaise."],
]

const TONGUES := [[0.0, 0.0, 0.62, 0.62], [0.20, -0.10, 0.44, 0.50], [-0.20, 0.08, 0.42, 0.46], [0.04, 0.20, 0.40, 0.40]]     # x, z, width, height

var pull := 0.0
var fire: Array = []               # what burns
var glow: OmniLight3D
var blaze := 0.0
var lit_at := -1.0                 # seconds since the flint
var seat
var next_star := 6.0
var act := {}


func plan() -> void:
	super()
	dormant = offers()
	if offers():
		act = {"at": spot("feu"), "text": "Rallumer le feu", "do": kindle, "reach": 2.8}
		acts.append(act)


func dress_up() -> void:
	if not offers():
		return
	var m := mark("feu")
	for q in TONGUES:
		var tongue := QuadMesh.new()
		tongue.size = Vector2.ONE
		tongue.center_offset = Vector3(0, 0.5, 0)
		var skin: ShaderMaterial = world.shader("fire")
		skin.set_shader_parameter("weather", look.weather)
		skin.set_shader_parameter("power", 1.15)
		skin.set_shader_parameter("speed", 0.9 + 0.13 * fire.size())
		var n := put(tongue, Transform3D(Basis.from_scale(Vector3(q[2], q[3], 1.0)), m.at + Vector3(q[0], 0.0, q[1])), skin, 90.0, false)
		n.extra_cull_margin = 1.0
		n.visible = false
		fire.append(n)
		await breath()
	fire.append(embers(m.at + Vector3(0, 0.25, 0), 26, 0.0))
	doc.smoke = [[m.at.x - shift.x, m.at.y - shift.y + 1.2, m.at.z - shift.z]]
	var before := host.get_child_count()
	plumes()
	fire.append(host.get_child(before))
	glow = OmniLight3D.new()
	glow.light_color = Color(1.0, 0.50, 0.20)
	glow.omni_range = 11.0
	glow.omni_attenuation = 1.3
	glow.shadow_enabled = world.quality >= 2
	glow.shadow_caster_mask = 0xFFFFF & ~LAYER
	glow.light_cull_mask = 0xFFFFF & ~LAYER       # the caravans know this fire from their map of lights
	glow.visible = false
	host.add_child(glow)
	glow.global_position = m.at + Vector3(0, 0.75, 0)
	for n in fire:
		n.visible = false
	seat = Evening.new()
	host.add_child(seat)
	seat.risen.connect(func() -> void:
		if voices.has("veillee"):
			voices.veillee.create_tween().tween_property(voices.veillee, "volume_db", -40.0, 5.0)
			later(5.2, func() -> void:
				if not seat.sitting():
					voices.veillee.stop()))


func kindle(_game) -> void:
	var m := mark("feu")
	lit_at = 0.0
	voice("allumage", m.at, 0.0, 7.0)
	wake(m.at)
	act.text = "S’asseoir près du feu"
	act.do = sit_down
	act.at = m.at + Vector3(0, 0.4, 0)
	later(5.0, func() -> void:
		if lit_at > 0.0:
			voice("poele", m.at + Vector3(0, 0.4, 0), 9.0, 5.0, true))


func sit_down(g) -> void:
	if g.hunting or g.guide.danger():
		g.notify("Pas maintenant.", "warn")
		return
	var log_: Vector3 = spot("assis")
	var hearth: Vector3 = mark("feu").at
	var eye := log_ + Vector3(0, 0.62, 0)
	var place := Transform3D(Basis(), eye).looking_at(Vector3(hearth.x, hearth.y + 0.62, hearth.z), Vector3.UP)
	var done: Dictionary = g.progress.plus.get_or_add("gestes", {})
	var k: int = int(done.get("recits", 0))
	done.recits = k + 1
	hush(120.0)
	voice("veillee", hearth + Vector3(-1.6, 0.9, 1.6), 0.0, 7.0, true)
	seat.sit(g, place, TALES[k % TALES.size()])
	g.progress.save()
	later(17.0, func() -> void: gift(130, "Le feu a pris du premier coup. Une chaise t’attendait, et la sixième assiette.", {"miel_sauvage": 2}))


func go_out() -> void:
	lit_at = -1.0
	act.text = "Rallumer le feu"
	act.do = kindle
	if voices.has("poele"):
		voices.poele.stop()


## The kite has never given up: each gust it tries again.
func move(delta: float, t: float) -> void:
	burn(delta, t)
	if not moving.has("cerf_volant"):
		return
	var gust := 0.5 + 0.5 * sin(t * 0.41) * sin(t * 0.173 + 1.0)
	pull = lerpf(pull, gust, 1.0 - exp(-delta * 1.6))
	var f: Transform3D = rest_pose.cerf_volant
	var lift := Basis(Vector3.RIGHT, -0.15 - 0.55 * pull + 0.05 * sin(t * 2.7)) * Basis(Vector3.BACK, 0.16 * sin(t * 1.31) * (0.4 + pull))
	moving.cerf_volant.transform = f * Transform3D(lift, Vector3.ZERO)


func burn(delta: float, t: float) -> void:
	if glow == null:
		return
	if lit_at >= 0.0:
		lit_at += delta
		if woken < 0.0:                    # dawn has put the lanterns out, and the fire with them
			go_out()
	blaze = move_toward(blaze, 1.0 if lit_at > 0.9 else 0.0, delta * (0.42 if lit_at > 0.0 else 0.15))
	for n in fire:
		n.visible = blaze > 0.02
	glow.visible = blaze > 0.02
	if blaze <= 0.02:
		return
	for i in TONGUES.size():
		var q: Array = TONGUES[i]
		fire[i].basis = Basis.from_scale(Vector3(q[2] * sqrt(blaze), q[3] * blaze, 1.0))
	var shiver := 1.0 + 0.10 * sin(t * 9.1) + 0.07 * sin(t * 14.7 + 1.0) + 0.05 * sin(t * 23.0)
	glow.light_energy = blaze * shiver * lerpf(1.6, 2.6, night)
	stars(delta)


## The sky of the Oriels pays its share: now and then a star lets go, over whoever is sitting.
func stars(delta: float) -> void:
	if seat == null or not seat.sitting() or night < 0.7:
		return
	next_star -= delta
	if next_star > 0.0:
		return
	next_star = randf_range(6.0, 15.0)
	var g = game()
	var fx = g.player.fx if g else null
	if fx == null or float(world.light.get("cover")) > 0.6:
		return
	var way := randf() * TAU
	var from: Vector3 = seat.eye.global_position + Vector3(cos(way) * 420.0, randf_range(190.0, 330.0), sin(way) * 420.0)
	var dir := Vector3(-sin(way), randf_range(-0.7, -0.3), cos(way)).normalized() * (1.0 if randf() < 0.5 else -1.0)
	dir.y = -absf(dir.y)
	var points := PackedVector3Array()
	for i in 9:
		points.append(from + dir * i * 14.0)
	fx.ribbon(points, Color(0.85, 0.92, 1.0), 0.7, 0.9, {"tail": 0.05, "head": 1.0, "from": 0.0, "to": 1.0, "heat": 3.0})
