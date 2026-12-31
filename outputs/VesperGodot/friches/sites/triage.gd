extends "res://friches/sites/works/outpost.gd"
## Le Triage: the marshalling yard of the rust valley. The camp is set under the southern platform, the map
## table upstairs in the signal box, among the levers; the water tower watches over the derailed wagons and
## the locomotive that the brambles are eating. Models: works_rail.py (triage).

const RUST := {"moss": 0.8, "rust": 0.7}
const CABIN := 3.71

var way: MultiMeshInstance3D       # lamps of the signals and of the tracks
var along := 0.0                   # how far the lights have run, 0..1
var thrown := -1.0                 # seconds since the levers were thrown


func base(x := 0.0, z := 0.0, degrees := 0.0, up := 0.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(degrees)), at(0, 0, up) + Vector3(x, 0, z))


func plan() -> void:
	var c: Vector2 = place.at
	for r in [Rect2(-13.6, -24.8, 18.6, 7.6), Rect2(-37, 1.8, 47, 7.4), Rect2(-30.8, -25.2, 7.4, 7.4), Rect2(-32, -9.6, 22, 3.2), Rect2(22, -9, 15, 7)]:
		footprints.append(Rect2(r.position + c, r.size))
	clearings.append([Vector3(c.x - 6, c.y + 17, 13), 0.85])
	clearings.append([Vector3(c.x + 20, c.y + 8, 9), 0.7])
	spots.tent = at(-8.4, 15.4)
	spots.maps = base(-8.0, -21.2, 0.0, CABIN).origin


func build() -> void:
	var f := base()
	var m: Resource = await piece("triage", f, RUST)

	await breath()
	await fire(frame_at(-3.6, 14.6, 40.0))
	await breath()
	shelter(frame_at(-12.4, 15.4, 90.0))
	await breath()
	camp("rondin_a", frame_at(-1.6, 13.0, -40.0))
	camp("rondin_b", frame_at(-4.6, 17.0, 14.0))
	camp("tapis_b", frame_at(-6.4, 13.6, 60.0), false)
	camp("linge", frame_at(2.6, 18.4, -24.0))
	thing("tablette", frame_at(-1.2, 16.2, 30.0), Vector3.ZERO, 0.0, 0.9)
	thing("bol", frame_at(-1.2, 16.2, 30.0), Vector3(0.12, 0.53, 0.0), 40.0)
	await breath()
	var deck := base(0, 0, 0, 0.96)
	thing("banc", deck, Vector3(-9.0, 0, 6.6), 0.0, 0.9)
	thing("banc", deck, Vector3(-19.6, 0, 4.2), 180.0, 0.9)
	thing("valise", deck, Vector3(-8.0, 0, 7.4), 24.0)
	thing("valise", deck, Vector3(-19.0, 0, 3.4), 80.0)
	thing("caisse_a", deck, Vector3(-14.2, 0, 7.4), 6.0, 1.0)
	thing("caisse_b", deck, Vector3(-14.1, 0.37, 7.4), 28.0)
	thing("tonneau", deck, Vector3(-13.0, 0, 7.6), 0.0, 0.8)
	lantern(deck * Vector3(-11.4, 2.35, 7.3), 0.0, 0.9, 5.0)
	lantern(deck * Vector3(-0.6, 2.35, 7.3), 0.0, 0.8, 5.0)
	await breath()

	# Upstairs, warm and dry: the whole yard through the panes.
	var cabin := base(-8.0, -22.4, 0.0, CABIN)
	await maps(cabin)
	thing("poele", cabin, Vector3(-3.2, 0, -0.75), 0.0, 0.8)
	thing("lit_camp", cabin, Vector3(4.0, 0, 0.2), 0.0, 0.9)
	thing("etagere", cabin, Vector3(2.4, 0, -1.4), 0.0, 0.8)
	thing("chaise", cabin, Vector3(-4.2, 0, 1.0), 120.0, 0.0)
	await breath()
	camp("tapis_b", cabin * Transform3D(Basis(Vector3.UP, 0.1), Vector3(1.9, 0, 1.0)), false, 60.0)
	lantern(cabin * Vector3(0.4, 1.95, 0.6), 10.0, 1.1, 6.5)
	await breath()

	# The sleeper of the covered wagon.
	var bunk := Transform3D(Basis(), spot_of(m, f, "bunk"))
	thing("lit_camp", bunk, Vector3(-3.0, 0, -0.3), 90.0, 0.9)
	thing("caisse_b", bunk, Vector3(2.9, 0, 0.6), 10.0, 1.0)
	thing("tonneau_b", bunk, Vector3(3.2, 0, -0.5), 0.0, 0.8)
	thing("lanterne", bunk, Vector3(2.9, 0.44, 0.6), 0.0)
	await breath()
	for q in [["pneu", 25.0, 6.0, 0.0], ["roc_b", -36.0, 24.0, 40.0], ["roc_c", 31.0, 22.0, 160.0], ["roc_a", 34.0, -26.0, 210.0], ["caisse_a", 15.6, -16.4, 40.0]]:
		thing(q[0], frame_at(q[1], q[2], q[3], -0.05), Vector3.ZERO, 0.0, 0.85)
	await breath()
	for q in [[-24.0, 18.0, 1.0], [-37.0, 10.0, 0.85], [4.0, 31.0, 0.95], [35.0, 13.0, 1.05], [4.0, -28.0, 0.9], [-18.0, -30.0, 1.0], [25.0, -30.0, 0.8]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	await breath()
	for q in [[-20.0, 11.6], [9.8, 11.0], [-1.0, -27.0], [18.0, -20.0], [-34.0, -18.0], [30.0, 4.6]]:
		world.flora.bush(at(q[0], q[1], -0.05), rng.randf_range(0.7, 1.15))
	await breath()
	var feux: Resource = await piece("triage_feux", f, {"moss": 0.2, "rust": 0.5, "solid": false})
	await breath()
	way = bulbs(feux.get_meta("bulbs").map(func(q: Dictionary) -> Array: return [f * q.p, q.r, Color(q.c.x * 0.25, q.c.y * 0.8, q.c.z * 0.55)]), null, 0.20)
	way.material_override.set_shader_parameter("halo", 1.6)
	along = 1.0 if kept().has("clear") else 0.0
	way.material_override.set_shader_parameter("lit", 1.15 * along)
	await settle()
	await hear(["leviers"])

	acts.append({"at": spot_of(m, f, "levers") + Vector3(0, 0.5, 0), "text": "Mettre les signaux à voie libre", "do": throw_, "reach": 2.6})
	relics.append({"id": "triage", "at": spot_of(m, f, "levers") + Vector3(2.8, 0.02, -0.1), "title": "Registre de l’aiguilleuse",
		"text": "Dernier convoi à 21 h 12, vers la mer. J’ai mis tous les signaux à voie libre, au cas où quelqu’un voudrait revenir. Ça ne coûte rien, une voie libre."})
	vistas.append({"at": spot_of(m, f, "vista"), "name": "Château d’eau du Triage"})


func throw_(_game) -> void:
	if thrown >= 0.0:
		return
	thrown = 0.0
	voice("leviers", acts[0].at, 2.0, 90.0)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if thrown < 0.0 or way == null:
		return
	thrown += delta
	# From the box to the sea, one after the other.
	along = smoothstep(1.4, 7.5, thrown)
	way.material_override.set_shader_parameter("lit", 1.15 * along)
	if thrown > 7.5:
		thrown = -1.0
		gift("clear", "Voie libre jusqu’à la mer. Ça ne coûtait rien", 50)
