extends "res://friches/sites/works/place.gd"
## La Lande aux vents: an arena ringed with standing stones and three wind turbines. One lies whole in the
## heather and makes a road of its tower, one was snapped by the storms, the last still turns: ladders
## climb inside it up to the roof of its machine house. Models: works_fold.py (lande, eolienne_rotor).

const WHITE := {"moss": 0.5, "rust": 0.42}
const TURN := 0.42                # radians per second in a steady wind

var rotor: Node3D
var axis := Vector3.RIGHT
var rest := Basis()
var angle := 0.4
var gust := FastNoiseLite.new()
var called := -1.0                # seconds since somebody whistled for the wind
var seeds: GPUParticles3D


func begin(owner, data: Dictionary) -> void:
	super(owner, data)
	seeds = breathe({"amount": 520, "life": 6.5, "box": Vector3(34.0, 3.5, 3.0), "way": Vector3(0, 0.10, 1.0), "spread": 9.0, "speed": Vector2(11.0, 19.0), "damp": 0.8,
		"fall": Vector3(0, -0.35, 0), "swirl": 0.9, "turn": 220.0, "quad": 0.075, "streak": 3.0, "size": Vector2(0.5, 1.4), "room": 110.0,
		"colors": [Color(1, 1, 1, 0.0), Color(1, 1, 1, 0.95), Color(1, 1, 1, 0.9), Color(1, 1, 1, 0.0)],
		"hues": [Color(0.86, 0.84, 0.76), Color(0.58, 0.32, 0.52), Color(0.74, 0.52, 0.66), Color(0.90, 0.88, 0.82), Color(0.66, 0.58, 0.30)]})

func base() -> Transform3D:
	return Transform3D(Basis(), at(0, 0))


func plan() -> void:
	var c: Vector2 = place.at
	footprints.append(Rect2(c + Vector2(-32.6, -33.6), Vector2(7.2, 7.2)))
	footprints.append(Rect2(c + Vector2(29.4, -35.6), Vector2(7.2, 7.2)))
	clearings.append([Vector3(c.x, c.y, 27), 0.65])
	lairs.append({"at": at(0, 2), "radius": 25.0})
	gust.frequency = 0.05


func far(node: Node3D) -> void:
	outline(node, "lande_loin", base(), WHITE)


func build() -> void:
	var f := base()
	var m: Resource = await piece("lande", f, WHITE)
	# The rotor is a model of its own, whose axis is +x.
	var before := host
	rotor = Node3D.new()
	rotor.position = spot_of(m, f, "hub")
	axis = (m.get_meta("spots").hub_x as Vector3).normalized()
	rest = Basis(axis, Vector3.UP, axis.cross(Vector3.UP))
	rotor.basis = rest.rotated(axis, angle)
	before.add_child(rotor)
	host = rotor
	await piece("eolienne_rotor", Transform3D(), {"moss": 0.2, "rust": 0.3, "solid": false, "marks": false, "plants": false, "seed": 2.0})
	host = before
	await breath()
	var shelter := Transform3D(Basis(), spot_of(m, f, "dolmen"))
	thing("panier", shelter, Vector3(-0.5, 0, -0.7), 30.0, 0.0)
	thing("bol", shelter, Vector3(0.3, 0.0, -0.6), 0.0, 0.0)
	await breath()
	for q in [["roc_a", -40.0, -14.0, 20.0], ["roc_c", 38.0, 6.0, 130.0], ["roc_d", -19.0, 37.0, 250.0], ["roc_b", 20.0, -29.0, 310.0], ["caillou_b", 9.0, 26.0, 0.0]]:
		thing(q[0], frame_at(q[1], q[2], q[3], -0.12), Vector3.ZERO, 0.0, 0.85)
	await breath()
	for q in [[-41.0, 26.0, 0.6], [44.0, -10.0, 0.55]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	for q in [[-22.0, 26.0], [30.0, 24.0], [22.0, 33.0], [-34.0, -10.0], [14.0, -31.0]]:
		world.flora.bush(at(q[0], q[1], -0.05), rng.randf_range(0.5, 0.8))
	await settle()
	# It blows into the rotor: from its nose to the arena behind it.
	var flat := Vector3(-axis.x, 0, -axis.z).normalized()
	seeds.transform = Transform3D(Basis(Vector3.UP.cross(flat), Vector3.UP, flat), at(-flat.x * 58.0, -flat.z * 58.0, 3.5))
	host.add_child(seeds)
	await hear(["vent"])

	acts.append({"at": at(0.0, 23.7, 1.3), "text": "Siffler le vent", "do": whistle, "reach": 2.8})
	relics.append({"id": "lande", "at": shelter * Vector3(0.3, 0.35, -0.9), "title": "Galet gravé",
		"text": "Trois traits pour les trois tours, un cercle pour les pierres, et cette phrase au dos : « Les anciens arrêtaient le soleil, nous avons attelé le vent. Lequel des deux s’est arrêté le premier ? »"})
	vistas.append({"at": spot_of(m, f, "vista"), "name": "Nacelle de la dernière éolienne"})
	vistas.append({"at": spot_of(m, f, "log") + Vector3(0, 2.1, 0), "name": "Le mât couché"})


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if rotor:
		var wind := 0.75 + 0.45 * gust.get_noise_1d(Time.get_ticks_msec() * 0.001)
		angle = fmod(angle + delta * TURN * wind * (1.0 + 5.5 * blowing(called - 1.5)), TAU)
		rotor.basis = rest.rotated(axis, angle)
	if called < 0.0:
		return
	called += delta
	var force := blowing(called)
	seeds.emitting = called > 2.6 and called < 11.0
	world.light.wind = maxf(world.light.wind, 1.35 * force)        # heard and seen all over the country; the weather takes it back
	# The gust crosses the arena twice, laying the heather down.
	if called > 2.8 and called < 12.5:
		var k := fposmod(called - 2.8, 4.85) * 17.0 - 42.0
		var flat := Vector3(-axis.x, 0, -axis.z).normalized()
		stir(at(flat.x * k, flat.z * k, 0.2), 13.0 * smoothstep(42.0, 24.0, absf(k)))
	elif called > 12.5 and called - delta <= 12.5:
		stir(Vector3(0, -100, 0), 3.0)
		gift("whistled", "Le vent est venu. Il n’attendait qu’un air connu", 50)
	if called > 26.0:
		called = -1.0


## Strength of the wind so long after the whistle.
func blowing(t: float) -> float:
	return smoothstep(2.4, 5.0, t) * (1.0 - smoothstep(10.0, 22.0, t))


func whistle(_game) -> void:
	if called >= 0.0:
		return
	called = 0.0
	voice("vent", at(0, 10, 4.0), 5.0, 220.0)
