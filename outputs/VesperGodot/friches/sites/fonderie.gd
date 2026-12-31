extends "res://friches/sites/works/place.gd"
## Le Haut Fourneau: the great steelworks of the rust valley. A furnace in its tower of seven platforms,
## an inclined hoist whose stair climbs to the sixth, four stoves, chimneys, and a casting hall open to
## the evening sun where gold trees have grown. Models: outputs/Blender/friches/works_rust.py (fonderie).
## Behind the clay of the taphole the iron is still the colour of an apricot: who breaks it sees the last cast
## run down the hall and fill the moulds. Embers stay under the crust, every night, from then on.

const IRON := {"moss": 1.0, "rust": 0.72}
# The runners, as works_rust.py digs them: axis, mouth of the furnace, end; moulds every 3.1 m, right then left.
const AXIS := 14.0
const MOUTH := -4.6
const END := 35.0
const FED := 17.0

var iron: ShaderMaterial
var tide: Array = []               # [light, metres from the hole]
var sparks: GPUParticles3D
var fumes: GPUParticles3D
var poured := -1.0                  # seconds since the hole was opened
var cooled := 0.0


func begin(owner, data: Dictionary) -> void:
	super(owner, data)
	sparks = breathe({"amount": 520, "life": 1.5, "streak": 4.2, "box": Vector3(0.35, 0.1, 0.3), "way": Vector3(0, 0.95, 1.0), "spread": 42.0, "speed": Vector2(3.0, 11.0), "damp": 0.8,
		"fall": Vector3(0, -8.0, 0), "quad": 0.07, "size": Vector2(0.5, 1.3), "glow": 7.0, "room": 14.0,
		"colors": [Color(1.0, 0.85, 0.5, 1.0), Color(1.0, 0.55, 0.16, 1.0), Color(1.0, 0.2, 0.03, 0.0)]})
	fumes = breathe({"amount": 60, "life": 7.0, "box": Vector3(0.6, 0.1, 15.0), "way": Vector3.UP, "spread": 12.0, "speed": Vector2(0.8, 1.9), "damp": 0.1,
		"fall": Vector3(0.05, 0.15, 0.05), "swirl": 0.4, "turn": 15.0, "quad": 3.4, "size": Vector2(0.7, 1.4), "grow": Vector2(0.4, 1.8), "room": 26.0,
		"colors": [Color(1.0, 0.62, 0.34, 0.0), Color(0.86, 0.60, 0.44, 0.10), Color(0.7, 0.66, 0.62, 0.0)]})


func base() -> Transform3D:
	return Transform3D(Basis(), at(0, 0))


func plan() -> void:
	var c: Vector2 = place.at
	for r in [Rect2(3, -21, 25, 22), Rect2(0, 0, 28, 46), Rect2(-32, -38, 40, 16), Rect2(32, -26, 11, 11), Rect2(44, -8, 8, 8), Rect2(-48, -41, 10, 10), Rect2(-60, -13, 9, 6), Rect2(-52.5, 14.5, 11, 11)]:
		footprints.append(Rect2(r.position + c, r.size))
	clearings.append([Vector3(c.x - 24, c.y + 8, 24), 0.8])
	clearings.append([Vector3(c.x + 14, c.y + 50, 12), 0.7])


func far(node: Node3D) -> void:
	outline(node, "fonderie_loin", base(), IRON)


func build() -> void:
	var f := base()
	var furnace: Resource = await piece("fourneau", f, IRON)
	var cowpers: Resource = await piece("cowpers", f, {"moss": 0.95, "rust": 0.66})
	var hall: Resource = await piece("coulee", f, {"moss": 1.15, "rust": 0.7})

	# Control cabin: the last shift.
	var desk := spot_of(furnace, f, "relic")
	thing("chaise", Transform3D(Basis(), desk), Vector3(1.0, -1.0, 0.1), 250.0, 0.0, 60.0)
	thing("lanterne", Transform3D(Basis(), desk), Vector3(-0.1, 0.02, -0.7), 0.0, 0.0, 60.0)
	thing("valise", Transform3D(Basis(), desk), Vector3(2.2, -1.0, 0.7), 30.0, 0.0, 60.0)
	await breath()
	await runners(f)
	thing("masse", f, Vector3(AXIS + 2.2, 0.30, -0.4), 70.0, 0.0, 60.0)
	# What was left around the yard.
	for q in [["tonneau", -8.0, 14.0, 20.0], ["tonneau", -8.8, 13.2, 70.0], ["bidon", -7.4, 13.0, 0.0], ["caisse_a", -10.5, 15.5, 35.0], ["pneu", -14.0, 21.0, 0.0],
			["tonneau_b", 33.0, 9.0, 0.0], ["caisse_b", 32.2, 10.4, 15.0], ["roc_b", -34.0, 12.0, 80.0], ["roc_c", 36.0, 30.0, 200.0], ["roc_a", -40.0, 4.0, 140.0]]:
		thing(q[0], frame_at(q[1], q[2], q[3], -0.05), Vector3.ZERO, 0.0, 0.85)
	await breath()
	for q in [[-15.0, 26.0, 1.05], [-30.0, 17.0, 0.9], [38.0, 40.0, 1.1], [33.0, 22.0, 0.75], [-47.0, -14.0, 0.95], [20.0, -46.0, 1.0], [-2.0, -45.0, 0.8], [58.0, -26.0, 1.0], [-24.0, 42.0, 0.85]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	for q in [[-4.0, 12.0], [-20.0, 4.0], [30.0, 4.0], [-34.0, -20.0], [31.0, 48.0], [-6.0, 40.0], [45.0, -28.0], [-38.0, -28.0]]:
		world.flora.bush(at(q[0], q[1], -0.05), rng.randf_range(0.8, 1.25))
	# The batch of plants belongs to one place at a time: hand it over before the next wait.
	await settle()

	relics.append({"id": "fonderie", "at": desk, "title": "Cahier de la dernière coulée",
		"text": "6 h 10. Le fer est beau ce matin, couleur d’abricot. On nous a dit de laisser mourir le feu. On l’a nourri jusqu’au soir avec les bancs du vestiaire, pour le plaisir de le voir encore une fois. — Signé de onze noms."})
	vistas.append({"at": spot_of(furnace, f, "vista"), "name": "Gueulard du haut fourneau"})
	vistas.append({"at": spot_of(cowpers, f, "water"), "name": "Château d’eau"})
	acts.append({"at": f * Vector3(AXIS + 1.7, 1.1, 0.9), "text": "Percer le trou de coulée", "do": tap, "reach": 3.4})


## Bed of the iron: one ribbon down the hall, and nine moulds that leave it. UV.y counts the metres run.
func runners(f: Transform3D) -> void:
	var p := PackedVector3Array()
	var uv := PackedVector2Array()
	var tri := PackedInt32Array()
	var ribbon := func(points: Array, half: float, from: float) -> void:
		var first := p.size()
		var run := from
		for i in points.size():
			var a: Vector3 = points[i]
			if i > 0:
				run += a.distance_to(points[i - 1])
			var d: Vector3 = (points[mini(i + 1, points.size() - 1)] - points[maxi(i - 1, 0)]).normalized()
			var side := Vector3(-d.z, 0, d.x).normalized() * half
			for k in 5:
				p.append(a + side * (k - 2) * 0.5)
				uv.append(Vector2((k - 2) * 0.5, run))
		for i in points.size() - 1:
			for k in 4:
				var q := first + i * 5 + k
				tri.append_array([q, q + 5, q + 1, q + 1, q + 5, q + 6])
	var main := [Vector3(AXIS, 0.72, MOUTH), Vector3(AXIS, 0.60, MOUTH + 0.5), Vector3(AXIS, 0.24, MOUTH + 1.1)]
	var z := MOUTH + 1.6
	while z < END:
		main.append(Vector3(AXIS, 0.09, z))
		z += 0.8
	ribbon.call(main, 0.56, 0.0)
	for k in 9:
		var zk := 1.2 + 5.0 + k * 3.1 + 0.35
		var s := -1.0 if k % 2 else 1.0
		var arm := []
		for i in 11:
			arm.append(Vector3(AXIS + s * (0.45 + i * 0.84), 0.085, zk))
		ribbon.call(arm, 0.36, zk - MOUTH)
	var data := []
	data.resize(Mesh.ARRAY_MAX)
	data[Mesh.ARRAY_VERTEX] = p
	data[Mesh.ARRAY_TEX_UV] = uv
	data[Mesh.ARRAY_INDEX] = tri
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
	iron = ShaderMaterial.new()
	iron.shader = load("res://friches/sites/works/fonte.gdshader")
	var node := put(mesh, f, iron, 180.0, false)
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	node.visible = kept().has("cast")
	node.name = "Fonte"
	await breath()
	for q in [2.0, 12.0, 24.0, 36.0]:
		var light := lamp(f * Vector3(AXIS, 2.6, MOUTH + q + 0.8), Color(1.0, 0.42, 0.12), 0.0, 23.0)
		lamps.pop_back()
		light.visible = false
		tide.append([light, q])
	sparks.position = f * Vector3(AXIS, 0.8, MOUTH + 0.5)
	fumes.position = f * Vector3(AXIS, 0.6, 14.0)
	host.add_child(sparks)
	host.add_child(fumes)
	await hear(["coulee"])


func tap(game) -> void:
	if poured >= 0.0:
		return
	poured = 0.0
	host.get_node("Fonte").visible = true
	voice("coulee", sparks.position, 8.0, 150.0)
	game.shake(0.35)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if iron == null:
		return
	var glow: float = lerpf(0.35, 1.0, world.light.night) if kept().has("cast") else 0.0
	if poured < 0.0:
		iron.set_shader_parameter("embers", glow)
		for t in tide:
			t[0].visible = glow > 0.4
			t[0].light_energy = 0.9 * glow
		return
	poured += delta
	iron.set_shader_parameter("clock", poured)
	iron.set_shader_parameter("embers", glow * smoothstep(FED + 10.0, FED + 40.0, poured))
	sparks.emitting = poured > 0.2 and poured < FED
	fumes.emitting = poured > 3.0 and poured < FED + 20.0
	for t in tide:
		var under := poured - pow(float(t[1]) / 5.2, 1.11)
		var power: float = 9.0 * smoothstep(0.0, 1.2, under) * (1.0 - 0.86 * smoothstep(FED - 2.0, FED + 26.0, poured))
		t[0].visible = power > 0.02
		t[0].light_energy = power * (0.92 + 0.08 * sin(poured * 9.0 + float(t[1])))
	if poured > 11.0 and not kept().has("cast"):
		gift("cast", "Le fer était encore beau, couleur d’abricot", 80)
	if poured > FED + 62.0:
		poured = -1.0
		iron.set_shader_parameter("clock", -1.0)
