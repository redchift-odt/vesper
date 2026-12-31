extends "res://friches/sites/works/place.gd"
## La Coupole: an observatory whose copper dome has split. A brass telescope still points north between the
## ribs, the inside of the dome is a painted sky, a stair winds up to the outer gallery and rungs lead on to
## the top. Models: works_dome.py (coupole).
## The telescope still works: by night one looks through it (works/lunette.gd), by day one may wait there for
## the dark.

const STONE := {"moss": 0.7, "rust": 0.5}

var lens                           # the eyepiece, while somebody looks through it


func base() -> Transform3D:
	return Transform3D(Basis(), at(0, 0))


func plan() -> void:
	var c: Vector2 = place.at
	footprints.append(Rect2(c + Vector2(-9, -9), Vector2(18, 18)))
	footprints.append(Rect2(c + Vector2(6.8, -3), Vector2(10.2, 7.4)))
	footprints.append(Rect2(c + Vector2(-17, -7.8), Vector2(5.6, 5.6)))
	clearings.append([Vector3(c.x, c.y, 17), 0.75])


func far(node: Node3D) -> void:
	outline(node, "coupole_loin", base(), STONE)


func build() -> void:
	var f := base()
	var m: Resource = await piece("coupole", f, STONE)
	# The library: shelves, the astronomer's desk, a bed for the nights without clouds.
	var room := Transform3D(Basis(), spot_of(m, f, "library"))
	thing("etagere", room, Vector3(-0.6, 0, -2.6), 0.0, 0.8, 70.0)
	thing("etagere", room, Vector3(3.6, 0, 1.2), -90.0, 0.8, 70.0)
	thing("buffet", room, Vector3(-3.0, 0, -2.5), 0.0, 0.8, 70.0)
	thing("tablette", room, Vector3(2.3, 0, -1.6), 90.0, 0.8, 70.0)
	thing("chaise", room, Vector3(1.4, 0, -1.5), 260.0, 0.0, 70.0)
	thing("lanterne", room, Vector3(2.3, 0.53, -1.9), 10.0, 0.0, 70.0)
	lamp(room * Vector3(2.1, 1.1, -1.5), Color(1.0, 0.72, 0.42), 0.9, 6.0)
	await breath()
	thing("fauteuil", room, Vector3(-2.6, 0, 1.6), 140.0, 0.8, 70.0)
	thing("coffret_b", room, Vector3(-3.0, 0.95, -2.5), 12.0, 0.0, 70.0)
	thing("valise", room, Vector3(3.4, 0, 2.6), 70.0, 0.0, 70.0)
	var hall := base()
	thing("caisse_a", hall, Vector3(-4.6, 0.06, 3.6), 30.0, 0.8, 70.0)
	thing("lanterne", hall, Vector3(-4.6, 0.43, 3.6), 0.0, 0.0, 70.0)
	lamp(hall * Vector3(-4.2, 1.2, 3.2), Color(1.0, 0.70, 0.40), 0.8, 7.0)
	thing("banc", hall, Vector3(1.0, 0.1, -17.0), 180.0, 0.9)
	await breath()
	for q in [["roc_a", 15.0, -13.0, 20.0], ["roc_c", -16.0, 9.0, 130.0], ["roc_d", 18.0, 9.0, 250.0], ["roc_b", -8.0, -17.0, 310.0]]:
		thing(q[0], frame_at(q[1], q[2], q[3], -0.15), Vector3.ZERO, 0.0, 0.85)
	await breath()
	for q in [[13.5, 12.5, 0.8], [-18.5, 3.0, 0.7], [-11.0, 14.0, 0.62], [19.0, -6.0, 0.6]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	for q in [[8.8, 13.0], [-12.0, -12.0], [11.5, -14.0], [-17.0, -12.0]]:
		world.flora.bush(at(q[0], q[1], -0.05), rng.randf_range(0.6, 0.95))
	await settle()

	relics.append({"id": "coupole", "at": room * Vector3(2.3, 0.56, -1.4), "title": "Carnet d’observation, nuit 4 012",
		"text": "Plus une lampe à l’horizon depuis trois semaines. On ne m’avait jamais dit qu’il y en avait autant : j’ai dû recommencer la carte. J’ai donné votre nom à l’une d’elles, vous qui lisez. Elle se lève au nord, derrière la troisième montagne."})
	vistas.append({"at": spot_of(m, f, "vista"), "name": "Sommet de la coupole"})
	vistas.append({"at": spot_of(m, f, "north"), "name": "Terrasse du nord"})
	acts.append({"at": spot_of(m, f, "eye"), "text": "Regarder les étoiles", "do": look, "reach": 2.8})
	await hear(["coupole", "glass_chime-2"])


func starry() -> bool:
	return world.light.night > 0.55 and float(world.light.rain) < 0.05


func look(game) -> void:
	if lens:
		return
	if threatened(game, acts[0].at, 45.0):
		game.notify("Pas pendant une chasse", "warn")
		return
	game.input_enabled = false
	voice("coupole", spots_of_dome(), 0.0, 60.0)
	if starry():
		gaze(game)
		return
	# A chair, a blanket, and the hours go by until the first clear night.
	game.fade_target = 1.0
	game.later(1.4, func() -> void:
		world.light.set_weather("clair", true)
		world.light.set_hour(22.4)
		game.fade_target = 0.0
		gaze(game))


func spots_of_dome() -> Vector3:
	return acts[0].at + Vector3(0, 6.0, -3.0)


func gaze(game) -> void:
	lens = load("res://friches/sites/works/lunette.gd").new()
	for i in kept().get("seen", []):
		lens.seen[int(i)] = true
	lens.on_found = func(_i: int) -> void:
		voice("glass_chime-2", acts[0].at, -8.0, 30.0)
		keep("seen", lens.seen.keys())
		if lens.seen.size() == 5:
			gift("stars", "Cinq lumières au carnet de la Coupole", 80)
	lens.on_leave = func() -> void:
		lens = null
		game.set_playing(true)
	host.add_child(lens)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if not acts.is_empty():
		acts[0].text = "Regarder les étoiles" if starry() else "Attendre une nuit claire à la lunette"
