extends "res://friches/sites/works/place.gd"
## Le Barrage: an arch dam that gave way in its middle. Its gallery opens on the breach, a valve tower joins
## the gallery to the crest, a fallen girder leads from one half to the other, and the old flume pours its
## stream into the gorge. Downstream, the footbridge of the trail (what carries the feet on
## it is in spans.gd). Models: works_dam.py (barrage).
## The winch of the valve tower still holds: turned one way it lets a white jet out of the foot of the dam,
## turned the other it gives the gorge back its quiet. The river stays as it was left (works_deeds.py).

const WALL := {"moss": 0.9, "rust": 0.65}
const TURN := 4.4                  # seconds at the winch (treuil.ogg)
const FALL := 1.35                 # and the water takes so long to come down

var vapour: GPUParticles3D
var mist: GPUParticles3D           # at the foot of the jet
var jet: Node3D
var jet_skin: ShaderMaterial
var mouth := Vector3.ZERO
var foot := Vector3.ZERO
var flow := 0.0                    # 0 shut, 1 open
var way := 0                       # +1 opening, -1 closing
var at_work := 0.0
var rush: AudioStreamPlayer3D


func plan() -> void:
	var c: Vector2 = place.at
	footprints.append(Rect2(c + Vector2(-15, -14), Vector2(36, 40)))
	footprints.append(Rect2(c + Vector2(19, -16), Vector2(26, 18)))
	clearings.append([Vector3(c.x - 19, c.y + 27, 7), 0.6])
	clearings.append([Vector3(c.x + 26, c.y - 15, 7), 0.6])


func begin(owner, data: Dictionary) -> void:
	super(owner, data)
	vapour = spray(34, 0.9, 2.2)
	mist = spray(80, 1.6, 4.6)


func build() -> void:
	var f := origin()
	var m: Resource = await piece("barrage", f, WALL)
	await piece("barrage_pont", f, {"moss": 0.5, "rust": 0.7})
	await piece("barrage_pierres", f, {"moss": 1.3, "rust": 0.7})              # its moorings and its thresholds
	vapour.position = spot_of(m, f, "fall") + Vector3(0, 0.3, 0)
	over(vapour, vapour.position.y - 0.3)
	host.add_child(vapour)
	vapour.emitting = true
	await breath()
	await valve(f)
	var room := Transform3D(Basis(), spot_of(m, f, "room"))
	thing("caisse_b", room, Vector3(0.3, 0, -1.2), 30.0, 0.8, 60.0)
	thing("lanterne", room, Vector3(0.3, 0.43, -1.2), 0.0, 0.0, 60.0)
	lamp(room * Vector3(0.2, 1.2, -0.9), Color(1.0, 0.72, 0.42), 0.6, 4.5)
	var deep := Transform3D(Basis(), spot_of(m, f, "gallery"))
	thing("lanterne", deep, Vector3(0.2, 0, 0.2), 0.0, 0.0, 60.0)
	lamp(deep * Vector3(0.2, 0.8, 0.2), Color(1.0, 0.68, 0.38), 0.8, 7.0)
	await breath()
	for q in [["roc_a", -4.0, 25.0, 20.0], ["roc_c", -22.0, 14.0, 130.0], ["roc_d", 24.0, -22.0, 250.0], ["roc_b", 31.0, 6.0, 310.0]]:
		thing(q[0], frame_at(q[1], q[2], q[3], -0.25), Vector3.ZERO, 0.0, 0.85)
	await breath()
	for q in [[-20.0, 34.0, 0.95], [-27.0, 20.0, 0.8], [25.0, -26.0, 1.0], [40.0, 0.0, 0.85], [-8.0, 34.0, 0.7]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	for q in [[-15.0, 30.0], [20.0, -20.0], [34.0, -18.0], [-30.0, 28.0]]:
		world.flora.bush(at(q[0], q[1], -0.05), rng.randf_range(0.7, 1.1))
	await settle()

	relics.append({"id": "barrage", "at": spot_of(m, f, "winch"), "title": "Consigne n° 1 du barragiste",
		"text": "Ouvrir les vannes à la fonte. Fermer à la Saint-Jean. Ne jamais tout fermer. — En dessous, au crayon : « Tout ouvert. La rivière se débrouillera mieux que nous. Elle a commencé avant. »"})
	vistas.append({"at": spot_of(m, f, "vista"), "name": "Tour des vannes"})
	vistas.append({"at": spot_of(m, f, "lip"), "name": "Bout du vieux canal"})
	acts.append({"at": spot_of(m, f, "winch"), "text": "Fermer la vanne" if flow > 0.5 else "Ouvrir la vanne", "do": wind, "reach": 2.6})


func valve(f: Transform3D) -> void:
	await piece("barrage_bouche", f, WALL)
	jet = Node3D.new()
	host.add_child(jet)
	var before := host
	host = jet
	var m: Resource = await piece("barrage_jet", f, {"solid": false, "marks": false, "plants": false})
	host = before
	# Its own copy of the falling water: it has a front when it comes, and a tail when it goes.
	jet_skin = skins.material("fall").duplicate()
	for n: MeshInstance3D in jet.get_children():
		n.set_surface_override_material(0, jet_skin)
	mouth = spot_of(m, f, "mouth")
	foot = spot_of(m, f, "foot")
	mist.position = foot + Vector3(0, 0.4, 0)
	over(mist, foot.y)
	host.add_child(mist)
	flow = 1.0 if kept().get("open", false) else 0.0
	pour(1.0, 0.0 if flow > 0.5 else 1.0)
	jet.visible = flow > 0.5
	mist.emitting = flow > 0.5
	await hear(["treuil", "amb_fall-1:loop"])


## The water shows from the fraction `tail` of its fall to the fraction `front`.
func pour(front: float, tail: float) -> void:
	jet_skin.set_shader_parameter("front", front)
	jet_skin.set_shader_parameter("tail", tail)


func wind(game) -> void:
	if way != 0:
		return
	way = -1 if flow > 0.5 else 1
	at_work = 0.0
	voice("treuil", acts[0].at, 2.0, 60.0)
	if way > 0:
		game.shake(0.12)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if jet == null or acts.is_empty():
		return
	if rush == null and (flow > 0.5 or way > 0):
		rush = voice("amb_fall-1", (mouth + foot) * 0.5, -40.0, 210.0, true, 0.82)
	if way != 0:
		at_work += delta
		var k := clampf((at_work - TURN * 0.7) / FALL, 0.0, 1.0)
		if way > 0:
			jet.visible = k > 0.0
			pour(k, 0.0)
			mist.emitting = k >= 1.0
		else:
			pour(1.0, k)
			mist.emitting = k < 1.0
			jet.visible = k < 1.0
		flow = k if way > 0 else 1.0 - k
		if k >= 1.0:
			acts[0].text = "Fermer la vanne" if way > 0 else "Ouvrir la vanne"
			keep("open", way > 0)
			if way > 0:
				gift("valve", "La rivière a retrouvé sa voix", 60)
			way = 0
	if rush:
		rush.volume_db = move_toward(rush.volume_db, lerpf(-40.0, 2.0, flow) if flow < 1.0 else 2.0, delta * 30.0)


## The spray where falling water meets the river. Slow to prepare: made while the game loads.
func spray(amount: int, wide: float, high: float) -> GPUParticles3D:
	return breathe({"amount": amount, "life": 4.4, "box": Vector3(wide, 0.15, wide), "way": Vector3.UP, "spread": 42.0, "speed": Vector2(high * 0.3, high), "damp": high * 0.42,
		"fall": Vector3(0.30, -0.16, 0.14), "swirl": 0.3, "turn": 14.0, "quad": 4.4, "size": Vector2(0.7, 1.35), "grow": Vector2(0.55, 1.75), "room": 14.0,
		"colors": [Color(0.90, 0.93, 0.94, 0.0), Color(0.90, 0.93, 0.94, 0.11), Color(0.92, 0.94, 0.95, 0.0)]})


## Its veils thin out before they touch the water.
func over(veil: GPUParticles3D, water: float) -> void:
	veil.draw_pass_1.material.set_shader_parameter("level", water)
