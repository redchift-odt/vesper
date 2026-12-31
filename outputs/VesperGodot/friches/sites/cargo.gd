extends "res://friches/sites/works/place.gd"
## L'Échouée: an old freighter lying on her side in the bay, broken in two by the storms. You swim in
## through the gap, climb out of the holds over her slid containers, cross the sloping deck and go up
## the castle to the wheelhouse. Models: outputs/Blender/friches/works_port.py (cargo).
## Her fog horn still has a breath of steam: it sends the gulls up and lights the strings of lamps the last
## crew had hung for a feast. They come on again every night afterwards (works_deeds.py, cargo_guirlande).

const HULL := {"moss": 0.95, "rust": 0.62}
const FUNNEL := Vector3(12.0, 34.2, 0.0)     # in the frame of the stern half

var lamps_: MultiMeshInstance3D
var gulls: MultiMeshInstance3D
var feast: Array = []              # light of the strings on the decks
var lit := 0.0
var steam: GPUParticles3D
var blown := -1.0                  # seconds since the horn


func begin(owner, data: Dictionary) -> void:
	super(owner, data)
	steam = breathe({"amount": 150, "life": 5.5, "box": Vector3(0.35, 0.1, 0.35), "way": Vector3(0.1, 1.0, 0.0), "spread": 9.0, "speed": Vector2(5.0, 9.0), "damp": 2.2,
		"fall": Vector3(0.5, 0.25, 0.3), "swirl": 0.4, "turn": 25.0, "quad": 3.6, "size": Vector2(0.7, 1.4), "grow": Vector2(0.30, 2.3), "room": 40.0,
		"colors": [Color(0.96, 0.96, 0.96, 0.0), Color(0.96, 0.96, 0.95, 0.48), Color(0.96, 0.96, 0.96, 0.22), Color(0.96, 0.96, 0.96, 0.0)]})


func plan() -> void:
	# Two long shadows on the sea bed: nothing grows there.
	var c: Vector2 = place.at
	footprints.append(Rect2(c + Vector2(-2, 2), Vector2(66, 44)))
	footprints.append(Rect2(c + Vector2(-58, -22), Vector2(48, 36)))


func far(node: Node3D) -> void:
	outline(node, "cargo_loin", origin(), HULL)


func build() -> void:
	var stern: Resource = await fetch("cargo_poupe")
	var bow: Resource = await fetch("cargo_proue")
	var a := stand(stern)
	var b := stand(bow)
	await piece("cargo_poupe", a, HULL)
	await piece("cargo_proue", b, HULL)
	await piece("cargo_epars", origin(), {"moss": 0.8, "rust": 0.6})

	# The wheelhouse, as the watch left it: everything has slid to the low side.
	var bridge := Transform3D(a.basis, spot_of(stern, a, "wheelhouse"))
	thing("chaise", bridge, Vector3(1.2, 0.0, -7.6), 40.0, 0.0, 60.0)
	thing("caisse_b", bridge, Vector3(-1.6, 0.0, -7.9), 12.0, 0.8, 60.0)
	thing("lanterne", bridge, Vector3(-2.8, 0.95, -6.4), 0.0, 0.0, 60.0)
	await breath()
	thing("tonneau", Transform3D(a.basis, spot_of(stern, a, "hatch")), Vector3(0.6, 0, -11.6), 0.0, 0.8)
	thing("tonneau", Transform3D(a.basis, spot_of(stern, a, "hatch")), Vector3(-0.5, 0, -12.4), 70.0, 0.8)
	thing("caisse_a", Transform3D(b.basis, spot_of(bow, b, "fore")), Vector3(1.4, 0, -4.4), 25.0, 0.8)
	relics.append({"id": "cargo", "at": spot_of(stern, a, "relic"), "title": "Journal de bord de L’Échouée",
		"text": "Vent d’ouest, 11. Nous avons mis le cap sur les lumières du port. Il n’y avait plus de lumières : c’étaient les incendies. — Page suivante, d’une main calme : « Équipage à terre, tous vivants. Le navire restera ici. Moi aussi, un peu. »"})
	vistas.append({"at": spot_of(stern, a, "vista"), "name": "Toit de la timonerie"})
	vistas.append({"at": spot_of(bow, b, "vista"), "name": "Gaillard d’avant"})
	await breath()
	var strings: Resource = await piece("cargo_guirlande", a, {"moss": 0.0, "rust": 0.5, "solid": false, "marks": false, "plants": false})
	var list: Array = strings.get_meta("bulbs").map(func(q: Dictionary) -> Array: return [a * q.p, q.r, Color(q.c.x, q.c.y, q.c.z)])
	if ResourceLoader.exists(FOLDER + "cargo_guirlande_b.res"):
		strings = await piece("cargo_guirlande_b", b, {"moss": 0.0, "rust": 0.5, "solid": false, "marks": false, "plants": false})
		list.append_array(strings.get_meta("bulbs").map(func(q: Dictionary) -> Array: return [b * q.p, q.r, Color(q.c.x, q.c.y, q.c.z)]))
	await breath()
	lamps_ = bulbs(list, null, 0.24)
	lamps_.visibility_range_end = 0.0
	for q in [a * Vector3(29.0, 18.0, 0.0), a * Vector3(58.0, 19.0, 0.0), b * Vector3(98.0, 18.5, 0.0), b * Vector3(124.0, 21.5, 0.0)]:
		feast.append(lamp(q, Color(1.0, 0.68, 0.36), 0.0, 24.0))
		lamps.pop_back()
	shine(1.0 if kept().has("horn") else 0.0)
	await breath()
	var perches := []
	for i in 34:
		perches.append(a * [Vector3(rng.randf_range(16.5, 25.0), 29.8, rng.randf_range(-8.0, 8.0)), Vector3(rng.randf_range(28.0, 76.0), 14.4, -10.5), Vector3(rng.randf_range(10.6, 13.4), 33.0, rng.randf_range(-1.5, 1.5))][i % 3])
	gulls = flock(perches, a * Vector3(24.0, 30.0, 0.0), Color(0.86, 0.87, 0.88))
	steam.position = a * FUNNEL
	host.add_child(steam)
	await hear(["corne", "fauna_gull-1"])
	await settle()
	acts.append({"at": a * Vector3(22.2, 27.9, 1.6), "text": "Tirer la corne de brume", "do": blow, "reach": 3.0})


## The lamps, and the light they leave on her decks.
func shine(k: float) -> void:
	lit = k
	lamps_.material_override.set_shader_parameter("lit", 1.15 * k)
	for i in feast.size():
		feast[i].light_energy = 5.5 * dusk() * smoothstep(i * 0.2, i * 0.2 + 0.4, k)
		feast[i].visible = feast[i].light_energy > 0.01


func blow(game) -> void:
	if blown >= 0.0:
		return
	blown = 0.0
	steam.emitting = true
	gulls.visible = true
	voice("corne", steam.global_position, 9.0, 600.0)
	game.shake(0.18)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if lamps_ and lit > 0.0:
		shine(lit)
	if blown < 0.0:
		return
	var before := blown
	blown += delta
	# Two notes, two columns of steam (works_sounds.py, corne).
	steam.emitting = blown < 2.6 or (blown > 3.0 and blown < 6.2)
	gulls.material_override.set_shader_parameter("since", blown)
	for t in [1.2, 2.6, 4.9, 8.0, 12.5]:
		if before < t and blown >= t:
			voice("fauna_gull-1", gulls.multimesh.get_instance_transform(int(t * 7.0) % 34).origin + Vector3(0, 8, 0), 0.0, 130.0, false, rng.randf_range(0.9, 1.12))
	if not kept().has("horn"):
		shine(clampf((blown - 6.6) / 6.4, 0.0, 1.0))
		if blown > 13.0:
			gift("horn", "L’Échouée a remis ses lumières de fête", 60)
	if blown > 34.0:
		blown = -1.0
		gulls.visible = false
