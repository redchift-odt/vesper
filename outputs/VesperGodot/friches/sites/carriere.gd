extends "res://friches/sites/works/place.gd"
## La Carrière: the hill cut in white cubes down to a pool the colour of glass. A bucket-wheel excavator
## stands where it stopped, its wheel still in the stone; tongues of rock lean over the water. The model
## has the heights of the map (works_pit.py, carriere): every cube stands above the ground it hides.
## On the shore the quarrymen hung five slabs that sing (works_deeds.py). Struck from the large to the small,
## they wake the echo of the whole pit; afterwards the evening wind plays them by itself.

const CUT := {"moss": 0.42, "rust": 0.6}
const NOTES := [0.5, 0.5946, 0.6674, 0.7492, 0.8909]     # five notes of the same scale, for pierre.ogg (A4)
const NAMES := ["Frapper la grande pierre", "Frapper la deuxième pierre", "Frapper la troisième pierre", "Frapper la quatrième pierre", "Frapper la petite pierre"]
const FAR_WALL := Vector3(0, 14, -48)                      # where the echo comes from

var stones: Array = []             # [node, frame, strength of its swing, seconds since the blow]
var tune := 0                      # stones struck in order so far
var later_: Array = []             # [seconds, stone, dB, from the far wall]
var wind_ := 6.0
var lake: MeshInstance3D
var shiver := 0.0
var birds: MultiMeshInstance3D
var gone := -1.0
const LEVEL := 5.35                # depth over the cut floor: 3.2 m


func plan() -> void:
	var c: Vector2 = place.at
	for r in [Rect2(-28, -76, 52, 16), Rect2(-52, -60, 108, 16), Rect2(-68, -44, 136, 24), Rect2(-76, -20, 152, 46), Rect2(-32, 26, 104, 12), Rect2(-26, 38, 40, 14)]:
		footprints.append(Rect2(c + r.position, r.size))
	clearings.append([Vector3(c.x + 4, c.y + 54, 9), 0.6])


func build() -> void:
	var f := origin()
	var m: Resource = await piece("carriere", f, CUT)
	basins.append({"center": f * Vector3(0, LEVEL, 3), "radius": 61.0, "level": LEVEL})
	lake = pool(f * Vector3(0, LEVEL, 3), Vector2(108, 114), 0.0,
		{"shallow": Color(0.60, 0.93, 0.88), "deep": Color(0.045, 0.36, 0.37), "weed": Color(0.30, 0.42, 0.24), "choppy": 0.05})
	var hut := Transform3D(Basis(Vector3.UP, 0.16), spot_of(m, f, "hut"))
	thing("lit_camp", hut, Vector3(1.5, 0, -1.2), 0.0, 0.9, 70.0)
	thing("poele", hut, Vector3(-0.2, 0, -1.3), 0.0, 0.8, 70.0)
	thing("tablette", hut, Vector3(1.9, 0, 1.0), 90.0, 0.8, 70.0)
	thing("lanterne", hut, Vector3(1.9, 0.53, 1.1), 0.0, 0.0, 70.0)
	lamp(hut * Vector3(1.6, 1.1, 0.8), Color(1.0, 0.70, 0.40), 0.8, 5.0)
	await breath()
	var engine := Transform3D(Basis(), spot_of(m, f, "engine"))
	thing("bidon", engine, Vector3(0.0, 0, 0.0), 30.0, 0.0, 70.0)
	lamp(engine * Vector3(0, 1.8, 0), Color(1.0, 0.74, 0.46), 0.6, 6.0)
	await breath()
	await hang_stones()
	for q in [[-18.0, 60.0, 0.95], [30.0, 58.0, 1.0], [40.0, 48.0, 0.8], [-34.0, 44.0, 0.9]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	for q in [[-20.0, 52.0], [16.0, 58.0], [26.0, 50.0], [0.0, 60.0]]:
		world.flora.bush(at(q[0], q[1], -0.05), rng.randf_range(0.6, 1.0))
	await settle()

	relics.append({"id": "carriere", "at": spot_of(m, f, "cab") + Vector3(0, 0.4, 0), "title": "Carnet de la machiniste",
		"text": "La roue s’est arrêtée d’elle-même à seize heures dix. Dans la coupe, juste derrière la dent : une empreinte. Cinq doigts, longue comme ma cabine. J’ai coupé le contact, j’ai noté l’heure et je suis allée me baigner. Que faire d’autre ?"})
	vistas.append({"at": spot_of(m, f, "vista"), "name": "Mât de l’excavatrice"})
	if m.get_meta("spots").has("dive"):
		vistas.append({"at": spot_of(m, f, "dive"), "name": "Le grand plongeoir"})


func hang_stones() -> void:
	var foot := Transform3D(Basis(Vector3.UP, 0.05), at(-4.6, 58.2))
	var m: Resource = await piece("carriere_portique", foot, {"moss": 0.4, "rust": 0.4})
	for i in 5:
		var t := foot * Transform3D(Basis(), m.get_meta("spots")["stone_%d" % i])
		var node := Node3D.new()
		node.transform = t
		host.add_child(node)
		var before := host
		host = node
		await piece("carriere_pierre_%d" % i, Transform3D(), {"moss": 0.15, "rust": 0.2, "solid": false, "marks": false, "plants": false})
		host = before
		stones.append([node, t, 0.0, 9.0])
		acts.append({"at": t * Vector3(0, -1.25, 0.1), "text": NAMES[i], "do": hit.bind(i), "reach": 2.3})
	var perches := []
	for i in 22:
		perches.append(at(0, 0) + Vector3(rng.randf_range(-40, 40), 15.0 + rng.randf_range(-2.0, 4.0), rng.randf_range(-52, -40)))
	birds = flock(perches, at(0, 0) + Vector3(0, 14, -8), Color(0.90, 0.90, 0.88))
	await hear(["pierre"])


func ring(i: int, loud: float, far_ := false) -> void:
	voice("pierre", origin() * FAR_WALL if far_ else stones[i][0].global_position - Vector3(0, 1.2, 0), loud, 260.0 if far_ else 130.0, false, NOTES[i])


func hit(_game, i: int) -> void:
	stones[i][2] = 1.0
	stones[i][3] = 0.0
	ring(i, 2.0)
	later_.append([1.35, i, -9.0, true])
	tune = tune + 1 if i == tune else (1 if i == 0 else 0)
	if tune == 5:
		tune = 0
		# The pit gives the whole tune back, from wall to wall, and what slept in it gets up.
		for k in 5:
			later_.append([2.6 + k * 0.42, 4 - k, -2.0, true])
			later_.append([5.6 + k * 0.30, k, -8.0, true])
		later_.append([7.4, 0, -4.0, true])
		later_.append([7.4, 2, -5.0, true])
		later_.append([7.4, 4, -6.0, true])
		shiver = 9.0
		gone = 0.0
		birds.visible = true
		if not kept().has("tune"):
			later_.append([8.6, -1, 0.0, false])


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if stones.size() < 5 or birds == null:
		return
	for s in stones:
		if s[2] > 0.0:
			s[3] += delta
			var a: float = s[2] * 0.16 * exp(-s[3] * 0.55) * sin(s[3] * 4.6)
			s[0].transform = s[1] * Transform3D(Basis(Vector3.RIGHT, -a), Vector3.ZERO)
			if s[3] > 8.0:
				s[2] = 0.0
	for e in later_.duplicate():
		e[0] -= delta
		if e[0] <= 0.0:
			later_.erase(e)
			if e[1] < 0:
				gift("tune", "Les cinq pierres ont réveillé l’écho de la Carrière", 60)
			else:
				ring(e[1], e[2], e[3])
	if shiver > 0.0:
		shiver = maxf(shiver - delta, 0.0)
		lake.material_override.set_shader_parameter("choppy", 0.05 + 0.40 * sin(clampf(shiver / 9.0, 0.0, 1.0) * PI))
	if gone >= 0.0:
		gone += delta
		birds.material_override.set_shader_parameter("since", gone)
		if gone > 34.0:
			gone = -1.0
			birds.visible = false
	# The wind has learnt it.
	if kept().has("tune") and gone < 0.0 and camera.global_position.distance_to(stones[2][0].global_position) < 110.0:
		wind_ -= delta
		if wind_ < 0.0:
			wind_ = rng.randf_range(4.0, 13.0)
			var i := rng.randi() % 5
			if stones[i][2] == 0.0:
				stones[i][2] = 0.35
				stones[i][3] = 0.0
			ring(i, -13.0)
