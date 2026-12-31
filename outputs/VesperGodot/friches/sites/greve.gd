extends "res://friches/sites/works/place.gd"
## La Grève: an arena of grey sand between a fleet run aground and the bones of a beast older than the city.
## Its spine is a path that climbs out of the sand, its ribs are a nave, its skull looks at the sea.
## Models: works_coast.py (greve).

const WRECK := {"moss": 0.6, "rust": 0.6}
const HER := preload("res://friches/sites/works/baleine.gd")

const SPRAY := {"amount": 300, "life": 5.4, "box": Vector3(0.30, 0.1, 0.25), "way": Vector3(0.05, 1.0, 0.0), "spread": 7.0, "speed": Vector2(4.0, 11.0), "damp": 3.4,
		"fall": Vector3(0.45, -0.55, 0.25), "swirl": 0.35, "turn": 20.0, "quad": 3.4, "size": Vector2(0.7, 1.4), "grow": Vector2(0.45, 2.2), "room": 60.0,
		"colors": [Color(0.96, 0.97, 0.98, 0.0), Color(0.96, 0.97, 0.98, 0.30), Color(0.94, 0.95, 0.96, 0.14), Color(0.94, 0.95, 0.96, 0.0)]}

var her: Node3D                    # the one who answers from the open sea
var spray: GPUParticles3D
var sung := -1.0                   # seconds since somebody blew in the rib
var alone := false                 # she came by herself this time
var hour_before := -1.0


func begin(owner, data: Dictionary) -> void:
	super(owner, data)
	spray = breathe(SPRAY)


func base() -> Transform3D:
	return Transform3D(Basis(), at(0, 0))


func plan() -> void:
	var c: Vector2 = place.at
	footprints.append(Rect2(c + Vector2(-32, -48), Vector2(54, 18)))
	footprints.append(Rect2(c + Vector2(20, -40), Vector2(20, 24)))
	footprints.append(Rect2(c + Vector2(21, 12), Vector2(16, 14)))
	footprints.append(Rect2(c + Vector2(-34, 14), Vector2(10, 14)))
	footprints.append(Rect2(c + Vector2(-19, 33), Vector2(12, 6)))
	clearings.append([Vector3(c.x, c.y + 3, 32), 0.92])
	lairs.append({"at": at(0, 2), "radius": 24.0})


func build() -> void:
	var f := base()
	var m: Resource = await piece("greve", f, WRECK)
	for q in [[-9.0, 8.0, 7.0], [11.0, -8.0, 6.0], [4.0, 19.0, 8.0], [-19.0, -4.0, 6.0], [20.0, 6.0, 7.0], [-6.0, -16.0, 6.0], [22.0, 30.0, 8.0], [-24.0, 34.0, 7.0]]:
		puddle(q[0], q[1], q[2])
		await breath()
	for q in [["tonneau", 33.0, 11.5, 30.0], ["tonneau_b", -24.0, 27.5, 100.0], ["caisse_b", 23.0, 25.0, 55.0], ["pneu", 34.0, 27.0, 0.0], ["caillou_a", 27.0, 5.0, 70.0], ["caillou_b", -27.0, -9.0, 0.0], ["caillou_a", -7.0, 28.0, 200.0]]:
		thing(q[0], frame_at(q[1], q[2], q[3], -0.12), Vector3.ZERO, 0.0, 0.8)
	await breath()
	for q in [[-42.0, -26.0, 0.8], [-36.0, -44.0, 0.95], [8.0, -52.0, 0.85], [38.0, -40.0, 0.7]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	for q in [[-44.0, 6.0], [-33.0, -26.0], [26.0, -44.0], [-14.0, -49.0]]:
		world.flora.bush(at(q[0], q[1], -0.05), rng.randf_range(0.5, 0.8))
	await settle()
	await breath()
	her = HER.new()
	host.add_child(her)
	her.position = Vector3(place.at.x - 12.0, atlas.WATER, place.at.y + 90.0)
	await breath()
	await her.setup(self, spray)
	her.told = told
	await hear(["chant", "event", "queue"])

	acts.append({"at": spot_of(m, f, "ribs") + Vector3(0, 1.3, 0), "text": "Souffler dans la côte creuse", "do": sing, "reach": 3.0})
	relics.append({"id": "greve", "at": spot_of(m, f, "ribs") + Vector3(0, 0.4, 0), "title": "Éclat de côte gravé",
		"text": "Les pêcheurs ont compté les côtes : dix-huit de chaque côté. Puis ils ont compté leurs barques : dix-huit. Alors ils les ont tirées sur le sable et ils sont partis à pied. La mer est revenue en chercher onze. Elle n’a pas touché aux côtes."})
	vistas.append({"at": spot_of(m, f, "spine"), "name": "L’échine"})
	vistas.append({"at": spot_of(m, f, "skull"), "name": "Le crâne"})


func sing(_game) -> void:
	if sung >= 0.0 or her.visible:
		return
	sung = 0.0
	alone = false
	voice("chant", acts[0].at, 2.0, 200.0, false, 1.06)


## What she does out there, and when.
func told(what: String) -> void:
	if what == "breath":
		voice("event", her.breath.global_position, 9.0, 520.0)
	else:
		voice("queue", her.to_global(her.on(57.0).origin), 9.0, 520.0)
		if not alone:
			gift("whale", "Le crieur disait vrai : elle porte une forêt sur le dos", 80)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if her == null or acts.is_empty():
		return
	her.advance(delta)
	# Since then she passes by herself, at the hour when the lamps are lit.
	var hour: float = world.light.hour
	if sung < 0.0 and hour_before >= 0.0 and hour_before < 19.7 and hour >= 19.7 and hour < 20.0 and kept().has("whale"):
		sung = 7.0
		alone = true
	hour_before = hour
	if sung < 0.0:
		return
	var before := sung
	sung += delta
	if before < 8.6 and sung >= 8.6:
		# The same song, twice as slow and far away.
		voice("chant", her.global_position + Vector3(4, 0, 0), 10.0, 620.0, false, 0.52)
		her.rise()
		if not alone:
			tell("Quelque chose répond, du côté de la mer")
	if sung > 66.0:
		sung = -1.0
