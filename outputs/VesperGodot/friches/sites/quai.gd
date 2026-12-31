extends "res://friches/sites/works/outpost.gd"
## Le Quai des Grues: the sea has left this basin. Boats lie in the grass under the coping, containers sink
## under the ivy, and two cranes still wait. Hunters sleep between the open boxes; the jib of the western
## crane is a gangway above the trees. Models: works_port.py (quai).
## In the grass under its hook lies the lamp of the port, all net floats and hoops: the winch at the foot of the
## crane lifts it, and it shines there every night, seen from the sea and the hills (works_deeds.py).

const QUAY := 0.95
const HOOK := Vector3(3.68, 18.05, 15.03)   # end of the hook, from the foot of the quay
const LOW := 11.6                  # metres of rope when the lamp rests on the skiff
const HIGH := 1.3
const LIFT := 8.8                  # seconds of winding: twice the sound of the winch
const IRON := {"moss": 0.85, "rust": 0.55}


var lustre: Node3D
var floats_: MultiMeshInstance3D
var rope: MeshInstance3D
var wheel: Node3D
var shine: Array = []
var hoist := 0.0                   # 0 in the grass, 1 under the hook
var going := 0                     # +1 up, -1 down
var clicks := 0.0
var sway := 0.0


func base(x := 0.0, z := 0.0, degrees := 0.0, up := QUAY) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(degrees)), at(0, 0, up) + Vector3(x, 0, z))


func plan() -> void:
	var c: Vector2 = place.at
	footprints.append(Rect2(c + Vector2(-42, -18), Vector2(86, 28.4)))
	footprints.append(Rect2(c + Vector2(-28, 15), Vector2(16, 11)))
	footprints.append(Rect2(c + Vector2(17, 19), Vector2(14, 10)))
	clearings.append([Vector3(c.x - 5, c.y + 15, 17), 0.75])
	clearings.append([Vector3(c.x + 6, c.y - 24, 9), 0.9])
	spots.tent = base(6.4, -3.6).origin
	spots.maps = base(-3.3, -5.0).origin


func far(node: Node3D) -> void:
	outline(node, "quai_loin", base(0, 0, 0, 0), IRON)


func build() -> void:
	var f := base(0, 0, 0, 0)
	var m: Resource = await piece("quai", f, IRON)

	# The hunters' corner, out of the wind between the open boxes and the cranes.
	await breath()
	await fire(base(2.6, -5.2, 12.0))
	await breath()
	shelter(base(10.6, -3.6, -92.0))
	await breath()
	camp("rondin_b", base(0.6, -4.2, 68.0))
	camp("rondin_a", base(2.4, -7.6, 8.0))
	camp("rondin_c", base(3.4, -2.8, -14.0))
	camp("tapis_a", base(6.6, -5.4, 78.0), false)
	camp("tapis_b", base(-0.9, -6.6, 20.0), false)
	await breath()
	var awning := camp("auvent", base(-5.0, -5.4, 90.0))
	camp("linge", base(4.4, 5.0, 8.0))
	await maps(awning * Transform3D(Basis(), Vector3(0.2, 0, -0.3)))
	thing("coffre", awning, Vector3(-2.0, 0, -1.2), 60.0, 1.0)
	thing("etagere", awning, Vector3(2.3, 0, -1.3), -90.0, 0.8)
	thing("tonneau", awning, Vector3(-2.1, 0, 0.6), 15.0, 0.8)
	thing("seau", awning, Vector3(1.5, 0, 1.3), 0.0)
	await breath()

	# In the two boxes: a store and a bunk.
	var store := base(13.6, -12.2, 196.0, QUAY + 0.15)
	thing("caisse_a", store, Vector3(-2.2, 0, 0.6), 4.0, 1.0)
	thing("caisse_b", store, Vector3(-2.3, 0, -0.5), 95.0, 1.0)
	thing("caisse_b", store, Vector3(-2.2, 0.42, 0.6), 12.0)
	thing("tonneau_b", store, Vector3(-1.1, 0, 0.75), 30.0, 0.8)
	thing("bidon", store, Vector3(-0.9, 0, -0.8), 70.0)
	lantern(store * Vector3(0.6, 1.85, 0), 0.0, 0.8, 4.2)
	var bunk := base(-2.6, -12.6, -24.0, QUAY + 0.15)
	thing("lit_camp", bunk, Vector3(-1.7, 0, -0.55), 0.0, 0.9)
	thing("poele", bunk, Vector3(-2.3, 0, 0.7), 90.0, 0.8)
	thing("tablette", bunk, Vector3(-0.8, 0, 0.75), 0.0, 0.8)
	thing("lanterne", bunk, Vector3(-0.8, 0.53, 0.75), 20.0)
	kit.lantern_lights.append(lamp(bunk * Vector3(-0.8, 1.1, 0.5), Color(1.0, 0.72, 0.42), 0.7, 3.8))
	camp("plaid_b", bunk * Transform3D(Basis(), Vector3(0.6, 0, -0.7)), false)
	thing("caisse_a", bunk, Vector3(0.6, 0, -0.7), 0.0, 1.0)
	await breath()

	# Things of the port left along the coping.
	for q in [["pneu", -9.4, 8.6, 0.0], ["pneu", -8.8, 8.9, 40.0], ["caisse_a", 16.4, 6.2, 24.0], ["tonneau", 29.0, 7.0, 0.0], ["tonneau_b", 28.2, 6.4, 80.0],
			["banc", -30.0, 6.4, 180.0], ["caisse_b", -4.6, 7.0, 60.0]]:
		thing(q[0], base(q[1], q[2], q[3]), Vector3.ZERO, 0.0, 0.8)
	await breath()
	garland(base(-7.6, -9.6, 0, QUAY + 7.6).origin, base(13.4, -10.8, 0, QUAY + 5.4).origin, 1.7, 5)
	await breath()
	await hang_lamp(f)
	for q in [[-46.0, 16.0, 0.9], [48.0, 12.0, 0.85], [-30.0, 31.0, 0.8], [6.0, 33.0, 0.75]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	for q in [[-12.0, 15.5], [34.0, 21.0], [15.0, 28.0], [-38.0, 13.0]]:
		world.flora.bush(at(q[0], q[1], -0.05), rng.randf_range(0.7, 1.1))
	await settle()

	relics.append({"id": "quai", "at": spot_of(m, f, "boat"), "title": "Cahier du grutier",
		"text": "La mer est partie la première : un matin, les bateaux étaient assis. On m’a dit de ranger le quai avant de m’en aller. J’ai mis deux jours. Tout est droit, tout est compté. Si quelqu’un passe, qu’il se serve : la liste est exacte."})
	vistas.append({"at": spot_of(m, f, "vista"), "name": "Flèche de la grue bleue"})


## The lamp, its rope, and the winch: who turns it has the lamp in front of them.
func hang_lamp(f: Transform3D) -> void:
	lustre = Node3D.new()
	host.add_child(lustre)
	var before := host
	host = lustre
	var m: Resource = await piece("quai_lustre", Transform3D(), {"moss": 0.25, "rust": 0.4, "solid": false, "marks": false, "plants": false})
	host = before
	await breath()
	floats_ = bulbs(m.get_meta("bulbs").map(func(b: Dictionary) -> Array: return [b.p, b.r, Color(b.c.x, b.c.y, b.c.z)]), lustre, 0.24)
	floats_.material_override.set_shader_parameter("halo", 0.30)
	for q in [[Vector3(1.6, -4.6, 0.6), Color(1.0, 0.72, 0.38)], [Vector3(-1.5, -4.4, -0.8), Color(0.55, 0.90, 0.72)]]:
		var light := lamp(q[0], q[1], 2.6, 17.0)
		lamps.pop_back()
		light.reparent(lustre, false)
		light.distance_fade_begin = 160.0
		light.distance_fade_length = 40.0
		shine.append(light)
	var cord := CylinderMesh.new()
	cord.top_radius = 0.03
	cord.bottom_radius = 0.03
	cord.height = 1.0
	cord.radial_segments = 6
	cord.rings = 0
	var hemp := StandardMaterial3D.new()
	hemp.albedo_color = Color(0.20, 0.16, 0.11)
	hemp.roughness = 0.95
	rope = MeshInstance3D.new()
	rope.mesh = cord
	rope.material_override = hemp
	host.add_child(rope)
	await breath()
	var foot := base(-7.4, 1.6, 204.0)
	await piece("quai_treuil", foot, {"moss": 0.4, "rust": 0.5})
	wheel = Node3D.new()
	wheel.transform = foot * Transform3D(Basis(), Vector3(0.56, 1.06, 0))
	host.add_child(wheel)
	host = wheel
	await piece("quai_manivelle", Transform3D(), {"moss": 0.0, "rust": 0.4, "solid": false, "marks": false, "plants": false})
	host = before
	hoist = 1.0 if kept().has("up") and kept().up else 0.0
	hang(f)
	await hear(["treuil"])
	acts.append({"at": foot * Vector3(0.2, 0.95, 0.55), "text": "Descendre le lustre des verriers" if hoist > 0.5 else "Hisser le lustre des verriers", "do": wind, "reach": 2.6})


func wind(_game) -> void:
	if going != 0:
		return
	going = 1 if hoist < 0.5 else -1
	clicks = 0.0


func hang(f: Transform3D) -> void:
	var length := lerpf(LOW, HIGH, hoist)
	var top := f * HOOK
	var lean := sway * sin(Time.get_ticks_msec() * 0.0016) * 0.05
	var b := Basis(Vector3.BACK, lean) * Basis(Vector3.RIGHT, lean * 0.6)
	lustre.transform = Transform3D(b * Basis(Vector3.UP, hoist * 2.4 + sin(Time.get_ticks_msec() * 0.00011) * 0.25), top - b.y * length)
	rope.transform = Transform3D(Basis(b.x, b.y * length, b.z), top - b.y * length * 0.5)
	# The floats light up one after the other as they leave the grass.
	floats_.material_override.set_shader_parameter("lit", 1.15 * smoothstep(0.08, 0.9, hoist))


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if lustre == null or wheel == null:
		return
	if going != 0:
		if clicks <= 0.0:
			clicks = LIFT * 0.5
			voice("treuil", wheel.global_position, 2.0, 70.0)
		clicks -= delta
		hoist = clampf(hoist + going * delta / LIFT, 0.0, 1.0)
		wheel.rotate_object_local(Vector3.RIGHT, -going * delta * 3.4)
		sway = minf(sway + delta * 0.4, 1.4)
		if hoist == 0.0 or hoist == 1.0:
			going = 0
			keep("up", hoist > 0.5)
			acts[-1].text = "Descendre le lustre des verriers" if hoist > 0.5 else "Hisser le lustre des verriers"
			if hoist > 0.5:
				gift("lustre", "Le port a rallumé son lustre", 60)
	else:
		sway = move_toward(sway, 0.22, delta * 0.12)
	hang(base(0, 0, 0, 0))
	for l in shine:
		l.light_energy = 4.4 * smoothstep(0.2, 0.9, hoist) * lerpf(0.10, 1.0, dusk())
