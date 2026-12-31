extends RefCounted
## The owls of Le Refuge: puts together the parts of village_people.py and gives them life. They breathe,
## blink, turn their heads by fits and starts as owls do, work at their trade, stroll along the quays, and
## look up when the hunter comes near.

const HIP := 0.30
const NECK := 0.50
const SHOULDER := Vector3(0.185, 0.395, 0.0)
const EYE := Vector3(0.088, 0.205, 0.158)
const LID := 0.069
const GRIP := Vector3(0.030, -0.335, 0.115)
const NEAR := 4.6                  # they notice the hunter
const FAR := 70.0                  # beyond, they hold still

# key: name, trade, size, width of the coat (as in village_people.py), colour of the eyes, and what they say.
const CAST := {
	"mira": {"name": "Mira", "role": "Herboriste", "size": 1.0, "wide": 1.0, "iris": Color(0.93, 0.62, 0.16), "deep": Color(0.32, 0.14, 0.02), "lines": [
		"Doucement près des bacs, la menthe a dormi dehors.",
		"Rapporte-moi de l’herbe de soin tant qu’elle a sa rosée. Après midi, elle boude.",
		"Le Broussard ne mord pas les jardins. Il les emporte. Nuance.",
		"Tu saignes ? Non ? Alors assieds-toi quand même, on ne vient jamais me voir pour le plaisir.",
		"Cette glycine tenait la façade d’une banque. Elle est mieux payée ici.",
	]},
	"basile": {"name": "Basile", "role": "Armurier", "size": 1.08, "wide": 1.20, "iris": Color(0.95, 0.42, 0.08), "deep": Color(0.35, 0.07, 0.01), "lines": [
		"Recule d’un pas. Pas pour toi, pour mes étincelles.",
		"Une lame, ça se raconte. Dis-moi quelle bête, je te dirai quel acier.",
		"Le verre de la Verrelame coupe encore trois jours après. J’ai les gants pour le prouver.",
		"Rapporte des écailles entières. Les miettes, j’en ai plein la moustache.",
		"Tu as nettoyé ton arme ? Mes oreilles me disent que non.",
	]},
	"sol": {"name": "Sol", "role": "Messagère", "size": 0.98, "wide": 0.88, "iris": Color(0.98, 0.78, 0.22), "deep": Color(0.40, 0.22, 0.03), "lines": [
		"Du courrier pour Port Azur, pour les Pontons, et une carte pour personne. Je garde celle-là.",
		"Par les toits, on gagne une heure. Par les toits et la Vouivre, on perd son chapeau.",
		"La Tour des bouleaux répond de nouveau. Un message par jour, toujours le même : « Bon vent ».",
		"Tu cours bien. Moins bien que moi, mais bien.",
		"Si tu passes au Beffroi, regarde l’heure et reviens me la dire.",
	]},
	"anouk": {"name": "Anouk", "role": "Cartographe", "size": 0.98, "wide": 0.95, "iris": Color(0.42, 0.72, 0.80), "deep": Color(0.05, 0.16, 0.24), "lines": [
		"Pose tes bottes hors de la carte, merci. Voilà. Maintenant la ville a un lac de moins.",
		"Tout ce que tu as vu de tes yeux, je peux t’y renvoyer. Le reste, il faudra marcher.",
		"J’ai dessiné la Dent trois fois. Elle bouge. Ou c’est moi.",
		"Le blanc sur une carte n’est pas un oubli. C’est une invitation.",
		"Monte au beffroi quand la brume se lève. On y comprend le canal d’un seul coup d’œil.",
	]},
	"eloi": {"name": "Éloi", "role": "Aubergiste", "size": 1.10, "wide": 1.24, "iris": Color(0.90, 0.52, 0.14), "deep": Color(0.30, 0.10, 0.02), "lines": [
		"Essuie tes pieds, ou n’essuie pas, je balaie de toute façon.",
		"Ce soir, soupe d’oignons doux et pain au miel. Demain, la même, mais meilleure.",
		"On chasse mal le ventre vide. On chasse mal le ventre trop plein aussi. J’ai la mesure.",
		"Le lit près de la cheminée est pour toi. Le chat a l’autre, ne discute pas avec lui.",
		"Le soir, on raconte sa bête. Celui qui ment paie la tournée.",
	]},
	"salome": {"name": "Salomé", "role": "Bibliothécaire", "size": 1.0, "wide": 0.98, "iris": Color(0.72, 0.62, 0.90), "deep": Color(0.18, 0.10, 0.28), "lines": [
		"Parle à voix basse, les plus vieux livres ont le sommeil léger.",
		"Tes trouvailles vont sur l’étagère du haut, à hauteur d’avenir.",
		"Quelqu’un a écrit dans cette marge : « tenir encore un hiver ». Il a tenu.",
		"La rosace vient de l’église du quartier noyé. Il a fallu onze barques et beaucoup de paille.",
		"Je prête sans délai. Rends-le seulement avec une histoire de plus.",
	]},
	"tao": {"name": "Tao", "role": "Luthier", "size": 0.95, "wide": 0.92, "iris": Color(0.55, 0.80, 0.35), "deep": Color(0.10, 0.22, 0.03), "lines": [
		"Écoute le pont : au milieu, il donne un la. Un peu bas, mais juste.",
		"Cette table d’harmonie était la porte d’un tramway. Elle chantait déjà, avant.",
		"Il me faudrait du crin de Couronne-Ronce. Tombé, hein. Pas arraché.",
		"Je joue pour les carpes. Elles ne disent jamais rien, mais elles reviennent.",
		"Quand les lanternes s’allument, je change de morceau. Reste, tu verras.",
	]},
	"lison": {"name": "Lison", "role": "Jardinière", "size": 0.90, "wide": 0.90, "iris": Color(0.96, 0.66, 0.30), "deep": Color(0.36, 0.14, 0.03), "lines": [
		"Trois poires pour l’auberge, deux pour la forge, une pour toi si tu portes le panier.",
		"Les potagers sont derrière la forge. Évite les fraises, elles me connaissent par mon nom.",
		"L’eau du canal est bonne, et il y a des échelles partout. Je le sais, je suis tombée partout.",
		"Un Sauteur de lierre m’a volé un arrosoir. Il l’arrose, son lierre, maintenant. C’est touchant.",
		"L’orangerie sent le citron dès qu’il fait froid. Vas-y le matin.",
	]},
}

var site
var look
var host: Node3D
var folk: Array = []
var rng := RandomNumberGenerator.new()
var clock := 0.0
var on_strike := Callable()        # called with the position of the anvil at every blow of the hammer


func setup(owner) -> void:
	site = owner
	look = owner.look
	host = owner.host
	rng.seed = 77


## One inhabitant. data: {at, yaw, job, path} of plan.json, in village axes; shift: origin of the village.
func welcome(key: String, data: Dictionary, shift: Vector3) -> Dictionary:
	var who: Dictionary = data.get("who", CAST.get(key, {}))         # a guest brings their own card
	var root := AnimatableBody3D.new()
	root.name = who.name
	root.sync_to_physics = false
	root.collision_layer = 1
	root.collision_mask = 0
	var shape := CapsuleShape3D.new()
	shape.radius = 0.30 * who.wide
	shape.height = 1.25
	var holder := CollisionShape3D.new()
	holder.shape = shape
	holder.position.y = 0.625
	root.add_child(holder)
	host.add_child(root)
	root.position = vec(data.at) + shift
	root.rotation.y = data.yaw
	var figure := Node3D.new()
	figure.scale = Vector3.ONE * who.size
	root.add_child(figure)
	var hips := pivot(figure, Vector3(0, HIP, 0))
	mesh(hips, "gens_%s_corps" % key)
	var head := pivot(hips, Vector3(0, NECK, 0))
	var face := mesh(head, "gens_%s_tete" % key)
	var eye: ShaderMaterial = look.skins.eye.duplicate()
	eye.set_shader_parameter("iris", who.iris)
	eye.set_shader_parameter("depth", who.deep)
	for s in face.mesh.get_surface_count():
		if face.mesh.surface_get_name(s) == "pane":
			face.set_surface_override_material(s, eye)
	var lids := []
	var arms := []
	var legs := []
	for side in [1.0, -1.0]:                      # left, then right: they look towards +z
		var axis := Vector3(side * 0.30, 0.03, 1).normalized()
		var u := Vector3.UP.cross(axis).normalized()
		var v := axis.cross(u)
		var lid := pivot(head, EYE * Vector3(side, 1, 1) + v * LID)
		lid.basis = Basis(u, v, axis)
		mesh(lid, "gens_paupiere", false)
		lids.append([lid, lid.basis])
		var arm := pivot(hips, SHOULDER * Vector3(side * who.wide, 1, 1))
		mesh(arm, "gens_%s_bras_%s" % [key, "g" if side > 0 else "d"])
		arms.append(arm)
		var leg := pivot(figure, Vector3(side * 0.078 * who.wide, HIP, 0))
		mesh(leg, "gens_jambe")
		legs.append(leg)
	var stops := PackedVector3Array()
	for p in data.path:
		stops.append(vec(p) + shift)
	var one := {"key": key, "name": who.name, "role": who.role, "lines": who.lines, "at": root.position, "node": root, "home": root.position, "yaw": float(data.yaw), "job": data.job, "stops": stops, "stop": 0, "way": 1,
		"rest": 1.0, "figure": figure, "hips": hips, "head": head, "lids": lids, "arms": arms, "legs": legs, "eye": eye, "tool": null, "phase": rng.randf() * 10.0, "step": 0.0, "speed": 0.0,
		"blink": rng.randf_range(1.0, 5.0), "shut": 0.0, "gaze": Vector2.ZERO, "aim": Vector2.ZERO, "glance": 0.0, "tilt": 0.0, "roll": 0.0, "care": 0.0, "met": -100.0, "wave": 9.0, "blow": 0}
	equip(one)
	folk.append(one)
	return one


static func vec(a) -> Vector3:
	return a if a is Vector3 else Vector3(a[0], a[1], a[2])


func pivot(parent: Node3D, at: Vector3) -> Node3D:
	var n := Node3D.new()
	n.position = at
	parent.add_child(n)
	return n


func mesh(parent: Node3D, name: String, shadow := true) -> MeshInstance3D:
	return dress(parent, look.model(name), shadow)


func dress(parent: Node3D, m: Mesh, shadow := true) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = m
	n.layers = site.LAYER
	n.visibility_range_end = 110.0
	if not shadow:
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(n)
	return n


## What each trade holds.
func equip(p: Dictionary) -> void:
	var right: Node3D = p.arms[1]
	var left: Node3D = p.arms[0]
	var grip_r := GRIP * Vector3(-1, 1, 1)
	match p.job:
		"marteler":
			p.tool = pivot(right, grip_r)
			p.tool.basis = Basis(Vector3.RIGHT, PI * 0.94)
			mesh(p.tool, "gens_marteau")
		"arroser":
			p.tool = pivot(right, grip_r)
			var can := dress(p.tool, look.object("arrosoir"))
			var b: AABB = look.box("arrosoir")
			can.position = Vector3(-b.get_center().x, -b.end.y * 0.96, -b.get_center().z)
		"tracer":
			p.tool = pivot(left, GRIP)
			p.tool.basis = Basis(Vector3.FORWARD, 0.5)
			mesh(p.tool, "gens_carte")
		"balayer":
			p.tool = pivot(p.hips, Vector3(-0.13, 0.24, 0.31))
			var b: AABB = look.box("balai")
			var broom := dress(p.tool, look.object("balai"))
			# Whatever the axis of the scan, the longest one stands up, bristles down.
			if b.size.y < maxf(b.size.x, b.size.z):
				broom.basis = Basis(Vector3.RIGHT, PI * 0.5) if b.size.z > b.size.x else Basis(Vector3.BACK, PI * 0.5)
			var t := broom.transform * b
			broom.position -= Vector3(t.get_center().x, t.position.y + 0.54, t.get_center().z)
		"lire":
			p.tool = pivot(p.hips, Vector3(0, 0.225, 0.30))
			mesh(p.tool, "gens_livre")
		"jouer":
			p.tool = pivot(p.hips, Vector3(0.02, 0.17, 0.285))
			var b: AABB = look.box("ukulele")
			var u := dress(p.tool, look.object("ukulele"))
			var long := b.get_longest_axis_index()
			u.basis = [Basis(), Basis(Vector3.BACK, PI * 0.5), Basis(Vector3.UP, PI * 0.5)][long]
			u.position = -(u.basis * b.get_center())
		"porter_panier":
			p.tool = pivot(p.hips, Vector3(0, 0.045, 0.36))
			var b: AABB = look.box("corbeille")
			var s := 0.40 / maxf(b.size.x, b.size.z)
			var basket := dress(p.tool, look.object("corbeille"))
			basket.scale = Vector3.ONE * s
			basket.position = Vector3(-b.get_center().x, -b.position.y, -b.get_center().z) * s
			var top := b.size.y * s * 0.55
			for q in [["pomme", -0.07, 0.03], ["pomme", 0.06, 0.06], ["citron", 0.0, -0.06], ["poires", 0.05, -0.03]]:
				if look.object_path(q[0]) != "":
					dress(p.tool, look.object(q[0]), false).position = Vector3(q[1], top, q[2])
		"porter_lettres":
			p.tool = pivot(right, grip_r)
			p.tool.basis = Basis(Vector3.RIGHT, PI * 0.5)
			mesh(p.tool, "gens_lettre")


# ---------------------------------------------------------------- life

func update(eye: Vector3, delta: float, night: float) -> void:
	clock += delta
	delta = minf(delta, 0.1)
	for p in folk:
		var root: Node3D = p.node
		var away: float = root.global_position.distance_to(eye)
		if away > FAR * 2.0:
			continue
		p.phase += delta
		notice(p, eye, away, delta)
		if not p.stops.is_empty():
			stroll(p, delta)
		if away < FAR:
			pose(p, eye, delta, night)
		p.at = root.global_position


## The hunter comes: work stops, a wing rises, and they turn a little to face them.
func notice(p: Dictionary, eye: Vector3, away: float, delta: float) -> void:
	var close := away < NEAR and absf(eye.y - 1.2 - p.node.global_position.y) < 2.5
	if close and p.care < 0.05 and clock - p.met > 45.0:
		p.wave = 0.0
	if close:
		p.met = clock
	p.care = move_toward(p.care, 1.0 if close else 0.0, delta * (2.2 if close else 0.6))
	p.wave += delta
	var to: Vector3 = eye - p.node.global_position
	var want: float = p.yaw
	if p.care > 0.3:
		var full := atan2(to.x, to.z)
		var turn := wrapf(full - p.yaw, -PI, PI)
		want = p.yaw + (turn if not p.stops.is_empty() else clampf(turn, -0.65, 0.65))
	if p.stops.is_empty() or p.care > 0.3:
		p.node.rotation.y = lerp_angle(p.node.rotation.y, want, 1.0 - exp(-delta * 3.0))


func stroll(p: Dictionary, delta: float) -> void:
	var goal := 0.0
	if p.care < 0.3:
		if p.rest > 0.0:
			p.rest -= delta
		else:
			goal = 0.62
	p.speed = move_toward(p.speed, goal, delta * 1.4)
	if p.speed <= 0.001:
		return
	var to: Vector3 = p.stops[p.stop] - p.node.global_position
	to.y = 0.0
	if to.length() < 0.25:
		p.rest = rng.randf_range(3.0, 8.0)
		if p.stop + p.way < 0 or p.stop + p.way >= p.stops.size():
			p.way = -p.way
		p.stop += p.way
		return
	p.yaw = atan2(to.x, to.z)
	p.node.rotation.y = lerp_angle(p.node.rotation.y, p.yaw, 1.0 - exp(-delta * 3.5))
	var ahead: Vector3 = p.node.global_basis.z
	p.node.global_position += ahead * p.speed * delta * clampf(ahead.dot(to.normalized()), 0.0, 1.0)
	p.step += p.speed * delta * 9.5


func pose(p: Dictionary, eye: Vector3, delta: float, night: float) -> void:
	var t: float = p.phase
	var still: float = 1.0 - p.care
	var walk: float = clampf(p.speed / 0.6, 0.0, 1.0)
	var arm_l := Vector3(0.05 * sin(t * 1.1), 0, 0.07)
	var arm_r := Vector3(0.05 * sin(t * 1.1 + 1.0), 0, -0.07)
	var lean := Vector3.ZERO
	var work := Vector2(0.0, -0.05)               # where the work keeps the eyes: yaw, pitch
	var hold := 0.0                               # share of the arms kept by the tool even while talking

	match p.job:
		"marteler":
			var beat := fposmod(t, 1.15) / 1.15
			var lift := smoothstep(0.0, 0.62, beat) * (1.0 - smoothstep(0.66, 0.76, beat))
			arm_r = Vector3(lerpf(-1.18, -2.55, lift * still), 0, -0.05)
			arm_l = Vector3(-0.85, 0, -0.10)
			lean = Vector3(0.12 - 0.10 * lift, 0.06 * lift, 0)
			work = Vector2(0.0, -0.45)
			hold = 0.75
			var count := int(t / 1.15 + 0.26)
			if count != p.blow and still > 0.6:
				p.blow = count
				if on_strike.is_valid():
					on_strike.call(p.node.global_position + p.node.global_basis.z * 0.72)
			p.blow = count
		"arroser":
			var pour := smoothstep(0.1, 0.5, sin(t * 0.55)) * still
			arm_r = Vector3(-1.02 - 0.12 * sin(t * 0.55), 0, -0.10 + 0.18 * sin(t * 0.23))
			lean = Vector3(0.10 * pour, 0.20 * sin(t * 0.23) * still, 0)
			work = Vector2(-0.25, -0.40)
			hold = 0.8
			p.tool.basis = Basis.from_euler(arm_r).inverse() * Basis(Vector3.RIGHT, 0.55 * pour) * Basis(Vector3.UP, -PI * 0.5)
		"balayer":
			var swing := sin(t * 1.7) * still
			arm_r = Vector3(-1.10, 0, 0.42 + 0.12 * swing)
			arm_l = Vector3(-0.72, 0, -0.48 + 0.12 * swing)
			lean = Vector3(0.10, 0.16 * swing, 0)
			work = Vector2(0.15 * swing, -0.45)
			p.tool.basis = Basis.from_euler(Vector3(0.16, 0, 0.42 + 0.24 * swing))
			hold = 1.0
		"tracer":
			arm_r = Vector3(-1.25 + 0.10 * sin(t * 1.9) * still, 0.10 * cos(t * 1.4) * still, 0.12)
			arm_l = Vector3(-0.62, 0, 0.12)
			lean = Vector3(0.14, 0, 0)
			work = Vector2(-0.12 + 0.18 * sin(t * 0.7), -0.50)
			hold = 0.6
		"lire":
			var turn := smoothstep(0.90, 0.95, fposmod(t / 9.0, 1.0)) * (1.0 - smoothstep(0.96, 1.0, fposmod(t / 9.0, 1.0)))
			arm_r = Vector3(-0.98, 0, 0.30 + 0.45 * turn)
			arm_l = Vector3(-0.98, 0, -0.30)
			lean = Vector3(0.05, 0, 0)
			work = Vector2(0.14 * sin(t * 0.9), -0.52)
			p.tool.basis = Basis(Vector3.RIGHT, 0.45)
			hold = 1.0
		"jouer":
			var beat := sin(t * 5.2)
			arm_r = Vector3(-0.92 + 0.10 * beat * still, 0, 0.55)
			arm_l = Vector3(-1.15, 0, 0.18 + 0.08 * sin(t * 1.3))
			lean = Vector3(0.0, 0.10 * sin(t * 1.3), 0.05 * sin(t * 2.6) * still)
			work = Vector2(0.30 + 0.25 * sin(t * 0.43), 0.06 * beat * still - 0.08)
			p.tool.basis = Basis(Vector3.BACK, 0.42)
			hold = 1.0
		"porter_panier":
			arm_r = Vector3(-1.05, 0, 0.34)
			arm_l = Vector3(-1.05, 0, -0.34)
			hold = 1.0
		"porter_lettres":
			arm_r = Vector3(-0.95, 0, 0.10)
			work = Vector2(0, -0.30 if p.rest > 0.0 else 0.0)
			hold = 0.6
	# Walking: arms swing against the legs, the whole body waddles.
	var s := sin(p.step)
	if hold < 0.9:
		arm_l.x += s * 0.42 * walk * (1.0 if p.job == "porter_lettres" else 0.0)
	lean += Vector3(0.05, 0, 0.055 * s) * walk
	# Greeting: the left wing goes up and shakes.
	var hello := smoothstep(0.0, 0.35, p.wave) * (1.0 - smoothstep(1.7, 2.2, p.wave))
	if hold < 1.0:
		arm_l = arm_l.lerp(Vector3(-0.15, 0, 2.45 + 0.28 * sin(p.wave * 11.0)), hello)
	elif hello > 0.0:
		lean.x += 0.16 * hello                      # both hands busy: a little bow
	p.arms[0].rotation = arm_l
	p.arms[1].rotation = arm_r
	p.legs[0].rotation.x = s * 0.55 * walk + (0.10 * maxf(0.0, sin(t * 5.2)) * still if p.job == "jouer" else 0.0)
	p.legs[1].rotation.x = -s * 0.55 * walk
	var breath := sin(t * 1.9)
	p.hips.position.y = HIP + 0.012 * absf(s) * walk + 0.003 * breath
	p.hips.rotation = lean
	p.hips.scale = Vector3(1.0 + 0.007 * breath, 1.0, 1.0 + 0.011 * breath)

	# Gaze: a new target only when it has moved enough, then a quick turn of the head.
	var aim := work
	if p.care > 0.25:
		var base: Transform3D = p.hips.global_transform.orthonormalized()
		var d: Vector3 = base.basis.inverse() * (eye - p.head.global_position)
		aim = Vector2(atan2(d.x, d.z), atan2(d.y, Vector2(d.x, d.z).length()))
	else:
		p.glance -= delta
		if p.glance < 0.0:
			p.glance = rng.randf_range(1.6, 5.0)
			p.aim_rest = Vector2(rng.randf_range(-0.9, 0.9), rng.randf_range(-0.12, 0.22)) if rng.randf() < (0.7 if p.job.begins_with("porter") else 0.28) else Vector2.INF
		if p.get("aim_rest", Vector2.INF) != Vector2.INF:
			aim = p.aim_rest
	aim = Vector2(clampf(aim.x, -1.75, 1.75), clampf(aim.y, -0.60, 0.65))
	if aim.distance_to(p.aim) > 0.10:
		p.aim = aim
	p.gaze = p.gaze.lerp(p.aim, 1.0 - exp(-delta * 11.0))
	p.tilt -= delta
	if p.tilt < 0.0:
		p.tilt = rng.randf_range(2.5, 7.0)
		p.roll_to = rng.randf_range(-0.38, 0.38) if rng.randf() < 0.3 + 0.5 * p.care else 0.0
	p.roll = lerpf(p.roll, p.get("roll_to", 0.0), 1.0 - exp(-delta * 7.0))
	p.head.rotation = Vector3(-p.gaze.y - lean.x * 0.6, p.gaze.x, p.roll)
	var rest: Vector2 = aim - p.gaze
	p.eye.set_shader_parameter("look", Vector2(clampf(rest.x * 1.6, -1, 1), clampf(rest.y * 1.6, -1, 1)))
	# Blinking, one long and one short.
	p.blink -= delta
	if p.blink < 0.0:
		p.blink = rng.randf_range(1.8, 6.5) if rng.randf() < 0.8 else 0.28
		p.shut = 1.0
	p.shut = maxf(0.0, p.shut - delta * 6.0)
	var lid := maxf(0.10 + 0.16 * night * still + 0.10 * hello, sin(minf(p.shut, 1.0) * PI))
	for l in p.lids:
		l[0].basis = l[1] * Basis.from_scale(Vector3(1.0, lid, 1.0))
