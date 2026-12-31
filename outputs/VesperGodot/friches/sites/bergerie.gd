extends "res://friches/sites/works/outpost.gd"
## La Bergerie: a sheepfold of dry stone on the shoulder of the moor, with its pen, its trough and a corbelled
## hut across the road. Hunters sleep beside the wool, the stove is always lit. Models: works_fold.py (bergerie).

const STONE := {"moss": 0.6, "rust": 0.5}

var clarine: Node3D                # the bell of the ewes, on the gate stone
var hook_ := Transform3D()
var rung := -1.0                   # seconds since somebody shook it
var came := 0                      # flocks that heard it


func plan() -> void:
	var c: Vector2 = place.at
	footprints.append(Rect2(c + Vector2(-26.6, -5.6), Vector2(14.8, 8.4)))
	footprints.append(Rect2(c + Vector2(12.4, 1.2), Vector2(5.6, 5.6)))
	clearings.append([Vector3(c.x - 15, c.y + 12, 11), 0.8])
	clearings.append([Vector3(c.x + 1, c.y + 10, 8), 0.7])
	spots.tent = at(-17.0, 10.6)
	spots.maps = at(-15.2, -1.0, 0.1)


func build() -> void:
	var f := Transform3D(Basis(), at(0, 0))
	var m: Resource = await piece("bergerie", f, STONE)

	# Inside: bed by the mangers, stove, map table under the hole of the roof.
	var bed := Transform3D(Basis(), spot_of(m, f, "bed"))
	thing("lit_camp", bed, Vector3.ZERO, 0.0, 0.9)
	thing("caisse_b", bed, Vector3(1.5, 0, 0.1), 12.0, 1.0)
	thing("lanterne", bed, Vector3(1.5, 0.43, 0.1), 0.0)
	kit.lantern_lights.append(lamp(bed * Vector3(1.4, 1.0, 0.3), Color(1.0, 0.72, 0.42), 0.8, 4.4))
	camp("tapis_b", bed * Transform3D(Basis(Vector3.UP, 1.5), Vector3(0.3, 0, 1.3)), false, 60.0)
	await breath()
	var stove := Transform3D(Basis(), spot_of(m, f, "stove"))
	thing("poele", stove, Vector3.ZERO, 0.0, 0.8)
	kit.fire_light = lamp(stove * Vector3(-0.2, 0.55, 0.7), Color(1.0, 0.50, 0.20), 1.5, 5.0)
	thing("seau", stove, Vector3(-0.8, 0, 0.2), 60.0)
	thing("tabouret", stove, Vector3(-0.9, 0, 1.1), 20.0)
	await breath()
	await maps(Transform3D(Basis(Vector3.UP, PI), spot_of(m, f, "table")))
	lantern(spot_of(m, f, "table") + Vector3(-1.9, 1.85, -1.4), 30.0, 0.9, 5.5)
	await breath()

	# In the pen: a fire for the evenings, blankets on the line.
	await breath()
	await fire(frame_at(-14.6, 11.4, 25.0))
	await breath()
	camp("rondin_b", frame_at(-14.2, 14.0, 4.0))
	camp("rondin_a", frame_at(-17.2, 12.0, 78.0))
	camp("rondin_c", frame_at(-11.9, 10.6, -70.0))
	await breath()
	camp("tapis_a", frame_at(-16.2, 9.4, 40.0), false)
	camp("linge", frame_at(-21.6, 14.6, 62.0))
	camp("buches", frame_at(-20.0, 4.6, 2.0))
	await breath()
	for q in [["tonneau", -12.0, 4.0, 0.0], ["panier", -11.2, 4.4, 40.0], ["souche", -22.4, 7.6, 20.0], ["seau", -7.4, 7.0, 0.0],
			["roc_c", 8.0, 19.0, 70.0], ["roc_a", -30.0, 10.0, 200.0], ["roc_b", 21.0, 9.0, 130.0], ["caillou_a", 11.0, 1.0, 0.0]]:
		thing(q[0], frame_at(q[1], q[2], q[3], -0.03), Vector3.ZERO, 0.0, 0.8)
		await breath()
	thing("lanterne", frame_at(-5.0, 18.0), Vector3(0, 1.72, 0), 0.0)
	kit.lantern_lights.append(lamp(at(-5.0, 18.0, 2.1), Color(1.0, 0.72, 0.42), 0.7, 5.0))
	await breath()
	# One old tree shelters the house from the north, another marks the gate.
	for q in [[-29.0, -8.0, 1.1], [-3.4, 21.0, 0.8], [20.0, -4.0, 0.85], [-20.0, 28.0, 0.9]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	for q in [[-27.6, 5.0], [7.0, 11.0], [12.0, -9.0], [18.8, 8.4]]:
		world.flora.bush(at(q[0], q[1], -0.05), rng.randf_range(0.6, 0.95))
	await breath()
	await gate_bell()
	await breath()
	await settle()
	await hear(["sheep_bell-1", "sheep_bell-3", "sheep_bell-5", "fauna_sheep-1", "fauna_sheep-2", "fauna_sheep-4"])

	acts.append({"at": hook_.origin - Vector3(0, 0.4, 0), "text": "Secouer la clarine", "do": shake, "reach": 2.4})
	relics.append({"id": "bergerie", "at": spot_of(m, f, "vista") + Vector3(0.12, 0.05, 0.1), "title": "Ardoise de comptage",
		"text": "Cent quarante-deux au printemps. Cent quarante et une à la descente. J’ai ouvert l’enclos et je leur ai dit : la montagne est à vous, je n’ai plus personne pour qui compter. Elles m’ont suivi quand même jusqu’au pont."})
	vistas.append({"at": spot_of(m, f, "vista"), "name": "Toit de la capitelle"})


func gate_bell() -> void:
	var post := frame_at(-4.72, 14.6, 8.0, 1.42)
	var m: Resource = await piece("bergerie_potence", post, {"moss": 0.1, "rust": 0.6, "solid": false, "marks": false, "plants": false})
	hook_ = Transform3D(post.basis, spot_of(m, post, "ring"))
	var before := host
	clarine = Node3D.new()
	clarine.transform = hook_
	before.add_child(clarine)
	host = clarine
	await piece("bergerie_clarine", Transform3D(), {"moss": 0.0, "rust": 0.2, "solid": false, "marks": false, "plants": false})
	host = before


## The flocks of the moor know this sound: those who are not too far come down to the gate.
func shake(game) -> void:
	if rung >= 0.0 and rung < 20.0:
		return
	rung = 0.0
	came = 0
	voice("sheep_bell-1", hook_.origin, 6.0, 120.0, false, 0.86)
	var fauna = game.get("fauna") if game is Object else null
	if fauna == null or fauna.get("herds") == null:
		return
	var fold := at(1.0, 13.0)
	for pass_ in 2:
		for h in fauna.herds:
			if h.recipe.key == "sheep" and h.centre.distance_to(fold) < 280.0 and not h.leaving:
				h.centre = fold
				h.drift = 150.0
				for a in h.members:
					a.timer = rng.randf_range(0.0, 2.5)
					a.lie_goal = 0.0
				came += 1
		if came > 0 or not fauna.has_method("settle"):
			return
		# None about: a few were behind the shoulder of the hill.
		var recipe: Array = fauna.HERDS.filter(func(r: Dictionary) -> bool: return r.key == "sheep")
		for d in [Vector2(20.0, 58.0), Vector2(48.0, 26.0), Vector2(-20.0, 62.0), Vector2(36.0, -40.0)]:
			var count: int = fauna.herds.size()
			fauna.settle(recipe[0], at(d.x, d.y), game.here(), false, 9)
			if fauna.herds.size() > count:
				break


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if rung < 0.0 or clarine == null:
		return
	var before := rung
	rung += delta
	clarine.transform = hook_ * Transform3D(Basis(Vector3.RIGHT, 0.75 * exp(-rung * 0.75) * sin(rung * 7.4)), Vector3.ZERO)
	# The moor answers, from further and further down.
	for q in [[1.9, "sheep_bell-3", 24.0, 62.0], [2.8, "fauna_sheep-2", 46.0, 30.0], [3.9, "sheep_bell-5", -18.0, 58.0], [5.2, "fauna_sheep-1", 20.0, 44.0], [7.0, "sheep_bell-3", 30.0, 34.0], [9.5, "fauna_sheep-4", 14.0, 36.0]]:
		if before < q[0] and rung >= q[0]:
			voice(q[1], at(q[2], q[3], 1.0), 6.0, 150.0, false, rng.randf_range(0.94, 1.06))
	if before < 6.0 and rung >= 6.0:
		gift("called", "Elles se souvenaient du chemin", 50)
	if rung > 20.0:
		rung = -1.0
