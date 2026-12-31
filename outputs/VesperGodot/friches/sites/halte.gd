extends "res://friches/sites/works/place.gd"
## La Halte: a country station where two wooden carriages still wait, on a line that has turned into a bed of
## flowers. The crossing rings by itself when somebody walks up to it, and lowers what is left of its gates.
## Who announces the 8.12 sees it go by, or almost: a whistle, two rows of lamps, steam, petals and the grass
## lying down. The station clock then goes again, and the train comes back every morning at its hour.
## Models: outputs/Blender/friches/works_halt.py (drawn along x, turned here so that the platform faces the
## evening sun and the path).

const YAW := -127.0                # degrees
const WOOD := {"moss": 0.55, "rust": 0.30}
const RAISED := 78.0               # degrees of an open gate
const RAIL := 4.0                  # z of the line
const PACE := 21.0                 # m/s of the 8.12
const MIDDLE := 8.9                # it passes the platform so many seconds after the call (train.ogg)
const LENGTH := 34.0

var gates: Array = []              # {node, frame, side}
var gongs := Vector3.ZERO
var ringing := 0.0                 # seconds left to ring
var beat := 0.0
var shut := 0.0                    # 0 open, 1 lowered
var rested := 0.0                  # before it rings by itself again
var player_game
var hands_: Array = []             # [hours, minutes] of each face of the clock
var due := -1.0                    # seconds since the train was called, -1: none
var petals: GPUParticles3D
var steam: GPUParticles3D
var convoy: Node3D                 # what can be seen of the train: its lamps
var beam: OmniLight3D
var windows: MultiMeshInstance3D
var headlight: MultiMeshInstance3D
var glow: OmniLight3D              # what the lit windows throw on the flowers
var hour_before := -1.0
var night_lamps: Array = []


func base() -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(YAW)), at(0, 0))


## Point of the drawing in the world, laid on the ground.
func local(x: float, z: float, up := 0.0) -> Vector3:
	var p := base() * Vector3(x, 0, z)
	return at(p.x - place.at.x, p.z - place.at.y, up)


func begin(owner, data: Dictionary) -> void:
	super(owner, data)
	petals = breathe({"amount": 420, "life": 3.4, "box": Vector3(7.0, 0.35, 1.5), "way": Vector3(0.9, 0.75, 0.0), "spread": 48.0, "speed": Vector2(3.0, 9.5), "damp": 2.6,
		"fall": Vector3(0, -1.5, 0), "swirl": 0.5, "turn": 260.0, "quad": 0.085, "size": Vector2(0.6, 1.3), "room": 40.0,
		"colors": [Color(1, 1, 1, 0.0), Color(1, 1, 1, 0.95), Color(1, 1, 1, 0.0)],
		"hues": [Color(0.42, 0.24, 0.62), Color(0.74, 0.36, 0.56), Color(0.90, 0.84, 0.76), Color(0.86, 0.62, 0.20), Color(0.36, 0.38, 0.70), Color(0.52, 0.62, 0.24)]})
	steam = breathe({"amount": 150, "life": 5.5, "box": Vector3(0.9, 0.2, 0.25), "way": Vector3(0.40, 1.0, 0.0), "spread": 14.0, "speed": Vector2(2.2, 4.2), "damp": 1.1,
		"fall": Vector3(0.15, 0.12, 0.1), "swirl": 0.35, "turn": 25.0, "quad": 2.4, "size": Vector2(0.7, 1.3), "grow": Vector2(0.30, 2.2), "room": 60.0,
		"colors": [Color(0.92, 0.93, 0.94, 0.0), Color(0.93, 0.93, 0.93, 0.46), Color(0.94, 0.94, 0.94, 0.20), Color(0.95, 0.95, 0.95, 0.0)]})


func plan() -> void:
	for q in [[-7.6, -3.3, 2.6], [-2.8, -3.3, 2.6], [-7.6, -5.2, 1.6], [-2.8, -5.2, 1.6]]:
		var p := local(q[0], q[1])
		footprints.append(Rect2(p.x - q[2], p.z - q[2], q[2] * 2.0, q[2] * 2.0))
	for x in range(-24, 28, 5):
		var p := local(x, 3.4)
		clearings.append([Vector3(p.x, p.z, 5.0), 0.88 if absi(x) < 20 else 0.55])
	for q in [[15.2, 11.0, 3.5], [15.2, -6.0, 3.5], [-5.2, -9.0, 3.0]]:
		var p := local(q[0], q[1])
		clearings.append([Vector3(p.x, p.z, q[2]), 0.6])
	# Flowers but no tall tree between the line and the path: the red carriage shows from there.
	for i in 6:
		var g := Vector2(-11.0, -9.0).lerp(Vector2(-58.0, -46.0), i / 5.0)
		clearings.append([Vector3(place.at.x + g.x, place.at.y + g.y, 14.0), 0.30])
	for x in [-14.0, 2.0, 18.0]:
		var p := local(x, 13.0)
		clearings.append([Vector3(p.x, p.z, 9.0), 0.30])


func far(node: Node3D) -> void:
	outline(node, "halte_loin", base(), WOOD)


func build() -> void:
	var f := base()
	var m: Resource = await piece("halte", f, WOOD)
	gongs = spot_of(m, f, "gong")
	for i in 2:
		var side := 0.0 if i == 0 else 180.0
		var t := Transform3D(f.basis * Basis(Vector3.UP, deg_to_rad(side)), spot_of(m, f, "gate_%d" % i))
		var node := Node3D.new()
		host.add_child(node)
		var before := host
		host = node
		await piece("halte_barriere", Transform3D(), {"moss": 0.3, "rust": 0.4, "solid": false, "marks": false, "plants": false})
		host = before
		# One of the two has let go of its chain: it hangs half way for ever.
		gates.append({"node": node, "frame": t, "stuck": 0.0 if i == 0 else 0.35})
	swing_gates()
	await breath()
	var desk := Transform3D(f.basis, spot_of(m, f, "desk"))
	thing("lanterne", desk, Vector3(0.75, 0.0, 0.05), 20.0, 0.0, 60.0)
	thing("bol", desk, Vector3(-0.35, 0.0, 0.1), 0.0, 0.0, 40.0)
	thing("caisse_a", Transform3D(f.basis, spot_of(m, f, "van")), Vector3(-1.4, 0, 0.45), 15.0, 0.9)
	thing("panier", Transform3D(f.basis, spot_of(m, f, "van")), Vector3(0.9, 0, -0.9), 50.0, 0.0)
	lamp(desk * Vector3(0.75, 0.4, 0.05), Color(1.0, 0.68, 0.36), 1.4, 7.0)
	thing("lit_camp", Transform3D(f.basis, spot_of(m, f, "bed")), Vector3.ZERO, 90.0, 0.8)
	thing("valise", f * Transform3D(Basis(), Vector3(-9.0, 1.02, -5.5)), Vector3.ZERO, 25.0, 0.0, 60.0)
	thing("bol", f * Transform3D(Basis(), Vector3(-6.10, 1.30, -4.12)), Vector3.ZERO, 0.0, 0.0, 40.0)
	for k in ["lamp_a", "lamp_b", "lantern", "hall"]:
		night_lamps.append(lamp(spot_of(m, f, k), Color(1.0, 0.72, 0.42), 1.5, 9.0))
	await breath()
	clockwork(m, f)
	await breath()
	summon(f)
	await breath()
	await hear(["train", "gong"])
	for q in [[-23.0, -9.0, 1.05], [-14.0, -17.0, 1.1], [7.0, -16.0, 1.0], [27.0, -6.0, 0.9], [-29.0, 11.0, 0.95]]:
		world.flora.tree(local(q[0], q[1], -0.1), q[2])
	await settle()

	acts.append({"at": spot_of(m, f, "ringer"), "text": "Annoncer le 8 h 12", "do": pull, "reach": 2.4})
	relics.append({"id": "halte", "at": spot_of(m, f, "relic"), "title": "Registre de la Halte",
		"text": "Train de 8 h 12 : en retard. Train de 8 h 12 : en retard. La même ligne, tous les matins, pendant onze ans. Puis : « Semé des lupins sur la voie, pour voir. S’il arrive, il s’arrêtera pour les regarder. »"})
	vistas.append({"at": spot_of(m, f, "signal"), "name": "Mât du signal de la Halte"})
	vistas.append({"at": spot_of(m, f, "ridge"), "name": "Faîte de la petite gare"})


## Hands of the clock on its bracket: they are stopped at twelve past eight until the train has come.
func clockwork(m: Resource, f: Transform3D) -> void:
	var ink := StandardMaterial3D.new()
	ink.albedo_color = Color(0.03, 0.03, 0.035)
	ink.roughness = 0.5
	for side in ["a", "b"]:
		var n := f.basis * Vector3(1.0 if side == "a" else -1.0, 0, 0)
		var face := Transform3D(Basis(Vector3.UP.cross(n), Vector3.UP, n), spot_of(m, f, "clock_" + side))
		var pair := []
		for q in [Vector3(0.030, 0.13, 0.008), Vector3(0.018, 0.205, 0.008)]:
			var box := BoxMesh.new()
			box.size = q
			var arm := Node3D.new()
			arm.transform = face
			host.add_child(arm)
			var node := MeshInstance3D.new()
			node.mesh = box
			node.material_override = ink
			node.position = Vector3(0, q.y * 0.42, 0.006 * pair.size())
			node.visibility_range_end = 60.0
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			arm.add_child(node)
			pair.append(arm)
		hands_.append([face, pair])
	tell_time(8.2)


func tell_time(h: float) -> void:
	for c in hands_:
		for i in 2:
			var a := (fposmod(h, 12.0) / 12.0 if i == 0 else fposmod(h, 1.0)) * TAU
			c[1][i].transform = c[0] * Transform3D(Basis(Vector3.BACK, -a), Vector3.ZERO)


## The lamps of a train nobody has built: a headlight, then the lit windows of three carriages. They glide on
## either side of the two old ones that have stood on the line ever since.
func summon(f: Transform3D) -> void:
	convoy = Node3D.new()
	convoy.transform = f
	convoy.visible = false
	host.add_child(convoy)
	headlight = bulbs([[Vector3(0.6, 2.75, 0), 0.26, Color(1.0, 0.88, 0.64)], [Vector3(0.5, 1.35, -0.85), 0.09, Color(1.0, 0.70, 0.40)], [Vector3(0.5, 1.35, 0.85), 0.09, Color(1.0, 0.70, 0.40)]], convoy, 0.55)
	headlight.custom_aabb = AABB(Vector3(-4, 0, -4), Vector3(8, 7, 8))
	var pane := QuadMesh.new()
	pane.size = Vector2(2.0, 1.7)
	var row := MultiMesh.new()
	row.transform_format = MultiMesh.TRANSFORM_3D
	row.use_custom_data = true
	row.mesh = pane
	row.instance_count = 3 * 6 * 2
	var i := 0
	for car in 3:
		for w in 6:
			for side in [-1.0, 1.0]:
				row.set_instance_transform(i, Transform3D(Basis(Vector3.UP, 0.0 if side > 0.0 else PI), Vector3(-6.4 - car * 9.6 - w * 1.38, 2.42, side * 1.52)))
				var seated := 0.0 if (i * 7) % 5 < 2 else 0.2 + 0.6 * fposmod(i * 0.618, 1.0)
				row.set_instance_custom_data(i, Color(1.0, 0.60 + 0.08 * fposmod(i * 0.37, 1.0), 0.27, seated))
				i += 1
	windows = MultiMeshInstance3D.new()
	windows.multimesh = row
	var skin := ShaderMaterial.new()
	skin.shader = load("res://friches/sites/works/pane.gdshader")
	windows.material_override = skin
	windows.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	windows.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	windows.custom_aabb = AABB(Vector3(-36, 0, -3), Vector3(40, 6, 6))
	convoy.add_child(windows)
	for q in [[Vector3(4.0, 2.8, 0), 17.0], [Vector3(-17.0, 3.0, 0), 15.0]]:
		var l := OmniLight3D.new()
		l.light_color = Color(1.0, 0.78, 0.48)
		l.omni_range = q[1]
		l.omni_attenuation = 1.1
		l.light_volumetric_fog_energy = 0.0
		l.position = q[0]
		convoy.add_child(l)
		if beam == null:
			beam = l
		else:
			glow = l
	for p in [petals, steam]:
		p.transform = Transform3D(f.basis, f.origin)
		host.add_child(p)


func pull(game) -> void:
	player_game = game
	beat = 0.0
	if due >= 0.0:
		return
	ringing = 13.5
	due = 0.0
	voice("train", local(0.0, RAIL, 1.5), 5.0, 320.0)


## Where the head of the train is, along the line, and everything it moves.
func passing(camera: Camera3D, delta: float) -> void:
	due += delta
	var x := (due - MIDDLE) * PACE
	var here := x > -95.0 and x < 95.0 + LENGTH
	convoy.visible = here
	if here:
		var p := local(x, RAIL)
		convoy.global_position = Vector3(p.x, maxf(p.y, local(clampf(x, -26.0, 26.0), RAIL).y), p.z)
		# It comes out of the haze and goes back into it.
		var seen := smoothstep(-95.0, -40.0, x) * (1.0 - smoothstep(45.0, 100.0, x - LENGTH * 0.5))
		windows.material_override.set_shader_parameter("lit", seen)
		headlight.material_override.set_shader_parameter("lit", 1.15 * seen)
		beam.light_energy = 5.0 * seen
		glow.light_energy = 3.2 * seen
		var wake := local(x - 8.0, RAIL, 0.5)
		petals.global_position = wake
		petals.emitting = x > -70.0 and x < 80.0
		steam.global_position = local(x - 1.2, RAIL, 4.0)
		steam.emitting = x > -80.0 and x < 85.0
		stir(local(x - LENGTH * 0.35, RAIL, 0.3), 5.5 * seen)
		var near_ := camera.global_position.distance_to(p)
		if player_game and near_ < 14.0:
			player_game.shake(0.05)
	# The lamps of the platform falter as each carriage goes by.
	if absf(x - LENGTH * 0.5) < 24.0:
		for l in night_lamps:
			l.light_energy *= 0.75 + 0.45 * sin(due * 19.0) * sin(due * 7.3)
	if due > MIDDLE + 8.0:
		due = -1.0
		convoy.visible = false
		petals.emitting = false
		steam.emitting = false
		stir(Vector3(0, -100, 0), 3.0)
		if not kept().has("passed"):
			gift("passed", "Le 8 h 12 est passé. Il a sifflé pour les lupins", 60)


func swing_gates() -> void:
	for g in gates:
		var down := maxf(smoothstep(0.0, 1.0, shut), g.stuck)
		g.node.transform = g.frame * Transform3D(Basis(Vector3.BACK, deg_to_rad(RAISED * (1.0 - down))), Vector3.ZERO)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if gates.size() < 2:
		return
	# Who walks up to the line is announced, like a train.
	rested -= delta
	var close_: bool = camera.global_position.distance_to(gongs) < 15.0
	if close_ and rested < 0.0 and ringing <= 0.0:
		ringing = 5.0
	if close_:
		rested = 90.0
	var hour: float = world.light.hour
	if due < 0.0 and hour_before >= 0.0 and hour_before < 8.2 and hour >= 8.2 and hour < 8.4 and kept().has("passed"):
		var game = the_game()
		if game and not threatened(game, gongs):
			pull(game)
	hour_before = hour
	tell_time(hour if kept().has("passed") else 8.2)
	if due >= 0.0:
		passing(camera, delta)
	var want := 0.0
	if ringing > 0.0:
		ringing -= delta
		beat -= delta
		want = 1.0
		if beat < 0.0:
			beat = 0.52
			ding()
	var before := shut
	shut = move_toward(shut, want, delta / 2.6)
	if shut != before:
		swing_gates()


func ding() -> void:
	voice("gong", gongs, -3.0, 110.0, false, rng.randf_range(0.985, 1.01))
