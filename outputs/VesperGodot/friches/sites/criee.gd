extends "res://friches/sites/works/place.gd"
## La Criée: the fish market of the port, glazed tiles and cast iron. The nave between its two quays holds
## the rain of many winters, a skiff floats among the marble slabs, and the auctioneer's turret looks at the
## sea over the roofs. Models: works_coast.py (criee).

const TILE := {"moss": 0.75, "rust": 0.5}
const POOL := Vector2(39.2, 8.36)

var shoal: MultiMeshInstance3D
var rung := -1.0                   # seconds since the bell


func base() -> Transform3D:
	return Transform3D(Basis(), at(0, 0))


func plan() -> void:
	var c: Vector2 = place.at
	footprints.append(Rect2(c + Vector2(-29.2, -25.5), Vector2(42.4, 21.7)))
	footprints.append(Rect2(c + Vector2(11.8, -25.4), Vector2(5.2, 5.6)))
	clearings.append([Vector3(c.x - 6, c.y + 2, 15), 0.6])


func build() -> void:
	var f := base()
	var m: Resource = await piece("criee", f, TILE)
	pool(spot_of(m, f, "nave"), POOL, 0.0, {"choppy": 0.045})
	var hall := base()
	for q in [["caisse_a", 8.2, 0.95, -21.4, 12.0], ["caisse_b", 8.4, 1.37, -21.5, 30.0], ["caisse_b", 7.0, 0.95, -22.4, 80.0], ["tonneau", -25.4, 0.95, -21.8, 0.0], ["tonneau_b", -24.2, 0.95, -22.6, 40.0],
			["caisse_a", -17.4, 0.95, -8.4, 4.0], ["panier", -8.0, 0.95, -21.2, 60.0], ["seau", 2.6, 0.95, -8.8, 0.0], ["panier", -3.6, 0.95, -8.6, 10.0]]:
		thing(q[0], hall, Vector3(q[1], q[2], q[3]), q[4], 0.8 if q[0] != "panier" and q[0] != "seau" else 0.0, 80.0)
	await breath()
	# The auctioneer's desk.
	var desk := Transform3D(Basis(), spot_of(m, f, "desk"))
	thing("tablette", desk, Vector3(0, 0, 0.6), 180.0, 0.8, 80.0)
	thing("chaise", desk, Vector3(0.1, 0, 1.3), 8.0, 0.0, 80.0)
	thing("lanterne", desk, Vector3(0.35, 0.53, 0.6), 30.0, 0.0, 80.0)
	lamp(desk * Vector3(0.3, 1.2, 0.2), Color(1.0, 0.70, 0.40), 0.9, 8.0)
	await breath()
	for q in [["roc_a", -33.0, -12.0, 40.0], ["roc_c", 18.0, -14.0, 130.0], ["roc_d", -14.0, 6.0, 250.0]]:
		thing(q[0], frame_at(q[1], q[2], q[3], -0.15), Vector3.ZERO, 0.0, 0.85)
	for q in [[-32.0, -2.0, 0.9], [20.0, -26.0, 0.85], [-10.0, -31.0, 0.95], [18.0, -8.0, 0.65]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	for q in [[-26.0, -1.5], [8.0, -28.0], [-20.0, -28.0], [14.6, -2.5], [-9.5, -1.6]]:
		world.flora.bush(at(q[0], q[1], -0.05), rng.randf_range(0.6, 1.0))
	await settle()
	fish(spot_of(m, f, "nave"), desk.origin)
	await breath()
	await hear(["tour", "banc"])

	acts.append({"at": desk * Vector3(0.0, 1.1, -0.2), "text": "Sonner la vente", "do": ring_, "reach": 2.6})
	relics.append({"id": "criee", "at": desk * Vector3(-0.25, 0.75, 0.6), "title": "Ardoise du crieur",
		"text": "Maquereau : deux sous. Sardine : un sou le panier. Aujourd’hui la mer n’a rien donné, alors nous avons vendu les histoires. La plus chère, celle du poisson qui portait une forêt sur le dos, n’a pas trouvé preneur : personne ne l’a crue."})
	vistas.append({"at": spot_of(m, f, "vista"), "name": "Tourelle du crieur"})


## The only customers left: they still come when the bell rings.
func fish(middle: Vector3, desk: Vector3) -> void:
	const RINGS := 7
	const SIDES := 6
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var tri := PackedInt32Array()
	for i in RINGS + 1:
		var t := i / float(RINGS)
		var fat := sin(PI * pow(t, 0.72)) * 0.94 + 0.06 * (1.0 - t)
		for j in SIDES:
			var a := TAU * j / SIDES + PI / 6.0
			v.append(Vector3(cos(a) * 0.026 * fat, sin(a) * 0.050 * fat, 0.17 - 0.28 * t))
			n.append(Vector3(cos(a) * 1.9, sin(a), 0.0).normalized())
			uv.append(Vector2(j / float(SIDES), t))
			if i < RINGS:
				var q := i * SIDES + j
				var r := i * SIDES + (j + 1) % SIDES
				tri.append_array([q, r, q + SIDES, r, r + SIDES, q + SIDES])
	# Tail and back fins, one blade each.
	for blade in [[Vector3(0, 0, -0.10), Vector3(0, 0.060, -0.19), Vector3(0, 0, -0.155), Vector3(0, -0.060, -0.19)], [Vector3(0, 0.044, 0.06), Vector3(0, 0.082, 0.0), Vector3(0, 0.060, -0.05), Vector3(0, 0.030, -0.03)]]:
		var o := v.size()
		for p: Vector3 in blade:
			v.append(p)
			n.append(Vector3.RIGHT)
			uv.append(Vector2(0.5, 0.5))
		tri.append_array([o, o + 1, o + 2, o, o + 2, o + 3])
	var data := []
	data.resize(Mesh.ARRAY_MAX)
	data[Mesh.ARRAY_VERTEX] = v
	data[Mesh.ARRAY_NORMAL] = n
	data[Mesh.ARRAY_TEX_UV] = uv
	data[Mesh.ARRAY_INDEX] = tri
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = 64
	for i in 64:
		mm.set_instance_transform(i, Transform3D())
		mm.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), rng.randf()))
	shoal = MultiMeshInstance3D.new()
	shoal.multimesh = mm
	var skin := ShaderMaterial.new()
	skin.shader = load("res://friches/sites/works/banc.gdshader")
	skin.set_shader_parameter("room", Vector2(POOL.x * 0.5 - 0.6, POOL.y * 0.5 - 0.5))
	skin.set_shader_parameter("bell", Vector3(clampf(desk.x - middle.x, -POOL.x * 0.5 + 3.5, POOL.x * 0.5 - 3.5), 0.0, POOL.y * 0.5 - 1.7))
	shoal.material_override = skin
	shoal.position = middle
	shoal.custom_aabb = AABB(Vector3(-POOL.x * 0.5, -0.5, -POOL.y * 0.5), Vector3(POOL.x, 2.5, POOL.y))
	shoal.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shoal.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	shoal.visibility_range_end = 70.0
	host.add_child(shoal)


func ring_(_game) -> void:
	if rung >= 0.0 and rung < 6.0:
		return
	rung = 0.0
	voice("tour", acts[0].at + Vector3(0, 1.2, 0), 2.0, 140.0, false, 1.12)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if rung < 0.0:
		return
	var before := rung
	rung += delta
	shoal.material_override.set_shader_parameter("come", smoothstep(0.6, 4.6, rung) * (1.0 - smoothstep(38.0, 52.0, rung)))
	for t in [3.4, 9.0, 15.5]:
		if before < t and rung >= t:
			voice("banc", shoal.position + shoal.material_override.get_shader_parameter("bell"), 2.0, 45.0, false, rng.randf_range(0.92, 1.08))
	if before < 5.0 and rung >= 5.0:
		gift("sold", "Ils viennent encore à la cloche. Personne n’a baissé les prix", 50)
	if rung > 53.0:
		rung = -1.0
