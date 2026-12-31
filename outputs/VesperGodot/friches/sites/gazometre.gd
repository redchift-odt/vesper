extends "res://friches/sites/works/place.gd"
## Le Gazomètre: sixteen columns of cast iron round a bell that never came down again. Under it, an arena
## where the light falls in lozenges. Stairs, a fallen girder and the ivy lead to the three crowns; from the
## second one, catwalks follow the dome to its top. Models: works_pit.py (gazometre).

const IRON := {"moss": 0.6, "rust": 0.62}

var jets: MultiMeshInstance3D       # ninety burners, in the order they catch
var around: Array = []              # lights they throw in the arena
var wheel: Node3D
var hinge := Transform3D()
var gas := 0.0                      # share of the burners alight
var open_ := false


func base() -> Transform3D:
	return Transform3D(Basis(), at(0, 0))


func plan() -> void:
	var c: Vector2 = place.at
	footprints.append(Rect2(c + Vector2(13.6, -37.2), Vector2(8, 6)))
	footprints.append(Rect2(c + Vector2(24, -16), Vector2(7, 12)))
	footprints.append(Rect2(c + Vector2(-44, -1.5), Vector2(18, 3)))
	clearings.append([Vector3(c.x, c.y, 27), 0.85])
	lairs.append({"at": at(0, 0), "radius": 20.0})


func far(node: Node3D) -> void:
	outline(node, "gazometre_loin", base(), IRON)


func build() -> void:
	var f := base()
	var m: Resource = await piece("gazometre", f, IRON)
	for q in [[-6.0, 7.0, 9.0], [8.0, -5.0, 8.0], [-9.0, -8.0, 7.0], [5.0, 13.0, 7.0]]:
		puddle(q[0], q[1], q[2])
		await breath()
	var house := Transform3D(Basis(), spot_of(m, f, "house"))
	thing("tablette", house, Vector3(-2.5, 0, -0.6), 90.0, 0.8, 70.0)
	thing("chaise", house, Vector3(-1.8, 0, -0.5), 260.0, 0.0, 70.0)
	thing("lanterne", house, Vector3(-2.5, 0.53, -0.9), 0.0, 0.0, 70.0)
	lamp(house * Vector3(-2.1, 1.1, -0.7), Color(1.0, 0.70, 0.40), 0.9, 6.0)
	thing("etagere", house, Vector3(2.8, 0, 0.6), -90.0, 0.8, 70.0)
	thing("bidon", house, Vector3(-2.6, 0, 1.3), 40.0, 0.0, 70.0)
	await breath()
	for q in [["roc_a", -31.0, -8.0, 20.0], ["roc_c", 31.0, -22.0, 130.0], ["roc_d", 6.0, 32.0, 250.0], ["caillou_b", 17.0, 14.0, 60.0]]:
		thing(q[0], frame_at(q[1], q[2], q[3], -0.15), Vector3.ZERO, 0.0, 0.85)
	await breath()
	for q in [[-33.0, 22.0, 1.0], [-22.0, 34.0, 0.85], [36.0, -6.0, 0.9], [27.0, 32.0, 0.8], [-36.0, -30.0, 0.95], [4.0, -36.0, 0.8], [17.5, 7.5, 0.6]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	for q in [[-20.0, 15.5], [19.5, -14.0], [-28.0, 8.0], [12.0, 28.0], [9.0, -29.0]]:
		world.flora.bush(at(q[0], q[1], -0.05), rng.randf_range(0.6, 1.0))
	await burners(f)
	await settle()
	await hear(["gaz", "treuil"])

	acts.append({"at": hinge.origin, "text": "Fermer le gaz" if open_ else "Ouvrir le gaz", "do": turn_gas, "reach": 2.4})
	relics.append({"id": "gazometre", "at": house * Vector3(-2.5, 0.75, -0.4), "title": "Fiche de relevé",
		"text": "Pression à midi : zéro. Pression à minuit : zéro. Observation : la cloche monte quand même de deux doigts chaque printemps. Hypothèse du service : ce sont les racines. Hypothèse du gardien : elle respire."})
	vistas.append({"at": spot_of(m, f, "vista"), "name": "Sommet de la cloche"})
	vistas.append({"at": spot_of(m, f, "top"), "name": "Troisième couronne"})


func burners(f: Transform3D) -> void:
	var m: Resource = await piece("gazo_becs", f, {"moss": 0.2, "rust": 0.4})
	jets = flames(m.get_meta("bulbs").map(func(q: Dictionary) -> Vector3: return f * q.p - Vector3(0, 0.12, 0)))
	await breath()
	var n: Vector3 = (m.get_meta("spots").wheel_n as Vector3).normalized()
	hinge = Transform3D(Basis(Vector3.UP.cross(n), Vector3.UP, n), spot_of(m, f, "wheel"))
	var before := host
	wheel = Node3D.new()
	before.add_child(wheel)
	host = wheel
	await piece("gazo_volant", Transform3D(), {"moss": 0.0, "rust": 0.25, "solid": false, "marks": false, "plants": false})
	host = before
	for i in 6:
		var a := TAU * i / 6.0 + 0.3
		around.append(lamp(at(cos(a) * 16.0, sin(a) * 16.0, 11.5), Color(1.0, 0.60, 0.28), 0.0, 27.0))
		lamps.pop_back()
	open_ = kept().get("open", false)
	gas = 1.0 if open_ else 0.0
	shine()


## One draw for all of them: a flame and its halo at each burner, in the order they catch.
func flames(list: Array) -> MultiMeshInstance3D:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	var corners := [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]
	a[Mesh.ARRAY_VERTEX] = PackedVector3Array((corners + corners).map(func(c: Vector2) -> Vector3: return Vector3(c.x, c.y, 0)))
	a[Mesh.ARRAY_TEX_UV] = PackedVector2Array((corners + corners).map(func(c: Vector2) -> Vector2: return Vector2(c.x, -c.y) * 0.5 + Vector2(0.5, 0.5)))
	a[Mesh.ARRAY_TEX_UV2] = PackedVector2Array(range(8).map(func(i: int) -> Vector2: return Vector2(0, 1 if i > 3 else 0)))
	a[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3, 4, 5, 6, 4, 6, 7])
	var pair := ArrayMesh.new()
	pair.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = pair
	mm.instance_count = list.size()
	var box := AABB(list[0], Vector3.ZERO)
	for i in list.size():
		mm.set_instance_transform(i, Transform3D(Basis(), list[i]))
		mm.set_instance_custom_data(i, Color(1, 1, 1, i / maxf(list.size() - 1.0, 1.0)))
		box = box.expand(list[i])
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.material_override = ShaderMaterial.new()
	node.material_override.shader = load("res://friches/sites/works/flamme.gdshader")
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	node.custom_aabb = box.grow(6.0)
	host.add_child(node)
	return node


func turn_gas(_game) -> void:
	open_ = not open_
	keep("open", open_)
	acts[0].text = "Fermer le gaz" if open_ else "Ouvrir le gaz"
	if open_:
		voice("gaz", at(0, 0, 9.0), 6.0, 170.0)
	else:
		voice("treuil", hinge.origin, -8.0, 30.0, false, 1.5)


func shine() -> void:
	jets.material_override.set_shader_parameter("lit", 1.15 * gas)
	wheel.transform = hinge * Transform3D(Basis(Vector3.BACK, -gas * TAU * 1.6), Vector3.ZERO)
	var power := lerpf(0.12, 1.0, dusk())
	for i in 6:
		around[i].light_energy = 11.0 * power * (0.94 + 0.06 * sin(Time.get_ticks_msec() * 0.007 + i * 2.0)) * smoothstep(i * 0.05, 0.40 + i * 0.05, gas)
		around[i].visible = gas > 0.02


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if around.size() < 6:
		return
	var want := 1.0 if open_ else 0.0
	if gas != want:
		# The pipes cough for a second before the first one catches; the tap closes much faster.
		gas = move_toward(gas, want, delta / (8.5 if open_ else 1.6))
		if gas == 1.0:
			gift("gas", "Quatre-vingt-dix becs, une seule allumette", 60)
	if gas > 0.0 or want > 0.0:
		shine()
	elif around[0].visible:
		shine()
