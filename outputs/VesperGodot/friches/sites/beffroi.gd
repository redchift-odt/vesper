extends "res://friches/sites/works/place.gd"
## Le Beffroi: a clock tower alone on the high moor. Its stair winds round an open shaft and has lost two
## flights; the ivy of the western breach and the piers of the landings make up for them. Above, the
## stopped clock with its four skeleton dials, then the bell. Models: works_moor.py (beffroi).
## Its movement can be wound up: the hands then run to the true hour and keep it, the wheels turn, the pendulum
## crosses the whole shaft, the hours are struck and the dials shine at night over the moor.

const STONE := {"moss": 1.0, "rust": 0.55}
const STOPPED := 4.78              # 4 h 47
const DIALS := Vector2(5.5, 36.1)  # from the axis of the tower to the panes, and their height
const WIND := 4.6                  # seconds at the crank (treuil.ogg)
const RACE := 7.0                  # then the hands catch up
# Speed of each arbor against the first one (works_moor.py ARBORS).
const GEARS := [1.0, -1.77, 0.54, -1.18, 0.86]
const PIVOTS := [Vector2(-1.05, 1.15), Vector2(0.2, 1.42), Vector2(1.02, 1.36), Vector2(1.5, 2.12), Vector2(-0.35, 2.0)]

var hands_: Array = []             # [frame of the dial, hour hand, minute hand]
var arbors: Array = []             # [node, frame]
var pendulum: Node3D
var pivot := Vector3.ZERO
var bell := Vector3.ZERO
var works := Vector3.ZERO
var opal: MultiMeshInstance3D      # what shines behind the dials, seen from afar
var glow_: Array = []
var winding := -1.0                # seconds since the crank was taken
var shown := STOPPED
var turned := 0.0
var rest_ := 0.0                   # where the wheels stood when the clock was let go
var beat := 0.0
var tick_: AudioStreamPlayer3D
var strikes := 0                   # blows still to come
var gap := 0.0
var last_hour := -1


func base() -> Transform3D:
	return Transform3D(Basis(), at(0, 0))


func plan() -> void:
	var c: Vector2 = place.at
	footprints.append(Rect2(c - Vector2(7.6, 7.6), Vector2(15.2, 15.2)))
	clearings.append([Vector3(c.x, c.y, 15), 0.7])


func far(node: Node3D) -> void:
	outline(node, "beffroi_loin", base(), STONE)
	# The three dials that look over the moor: once the clock goes, they are seen from everywhere at night.
	var glass := QuadMesh.new()
	glass.size = Vector2.ONE * 2.55 * 2.0 * 2.4
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = glass
	mm.instance_count = 6
	for i in 6:
		var n: Vector3 = [Vector3.BACK, Vector3.RIGHT, Vector3.LEFT][i % 3]
		mm.set_instance_transform(i, base() * Transform3D(Basis(Vector3.UP.cross(n), Vector3.UP, n), n * (DIALS.x + (0.0 if i < 3 else 0.85)) + Vector3(0, DIALS.y, 0)))
		mm.set_instance_custom_data(i, Color(0.0 if i < 3 else 1.0, 0, 0, 0))
	opal = MultiMeshInstance3D.new()
	opal.multimesh = mm
	var skin := ShaderMaterial.new()
	skin.shader = load("res://friches/sites/works/opal.gdshader")
	opal.material_override = skin
	opal.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	opal.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	node.add_child(opal)
	skin.set_shader_parameter("lit", 1.0 if kept().has("wound") else 0.0)


func build() -> void:
	var f := base()
	var tower: Resource = await piece("beffroi", f, STONE)
	# The clockmaker's corner, facing the southern dial.
	var room := Transform3D(Basis(), spot_of(tower, f, "room"))
	thing("tablette", room, Vector3(0.5, 0, 0.8), 90.0, 0.8, 60.0)
	thing("tabouret", room, Vector3(-0.5, 0, 0.9), 20.0, 0.0, 60.0)
	thing("lanterne", room, Vector3(0.5, 0.33, 0.35), 0.0, 0.0, 60.0)
	thing("caisse_b", room, Vector3(-5.6, 0, 1.7), 75.0, 0.8, 60.0)
	thing("coffret_a", room, Vector3(-5.6, 0.42, 1.7), 60.0, 0.0, 60.0)
	await breath()
	lamp(at(0.4, -0.6, 33.6), Color(1.0, 0.72, 0.42), 0.9, 7.0)
	await breath()
	await clockwork(tower, f)
	# Leaning trees on the edge of the hill, standing stones of the old enclosure.
	for q in [["roc_a", 13.0, 18.0, 20.0], ["roc_c", -17.0, 9.5, 130.0], ["roc_d", 16.5, -13.0, 250.0], ["roc_b", -9.5, -13.0, 310.0]]:
		thing(q[0], frame_at(q[1], q[2], q[3], -0.15), Vector3.ZERO, 0.0, 0.85)
	await breath()
	for q in [[-15.0, -12.0, 0.95], [4.0, -17.0, 0.7], [33.0, -9.0, 0.85], [21.0, 19.0, 0.6]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	for q in [[9.0, -11.5], [-10.0, 6.0], [10.5, 13.5], [-14.0, -3.0], [31.0, 6.0]]:
		world.flora.bush(at(q[0], q[1], -0.05), rng.randf_range(0.7, 1.05))
	await settle()

	relics.append({"id": "beffroi", "at": spot_of(tower, f, "relic"), "title": "Carnet de l’horlogère",
		"text": "Arrêtée à 4 h 47, le matin du départ. J’ai la clé dans ma poche et de quoi la remonter pour cent ans. Mais à qui donner l’heure ? Je la laisse juste, deux fois par jour. C’est plus que bien des gens."})
	vistas.append({"at": spot_of(tower, f, "vista"), "name": "Chambre de la cloche"})
	acts.append({"at": spot_of(tower, f, "crank"), "text": "Remonter l’horloge", "do": wind_up, "reach": 2.8})


## A model that turns: node placed at `frame`, its cells under it.
func moving(name: String, frame: Transform3D) -> Node3D:
	var node := Node3D.new()
	node.transform = frame
	host.add_child(node)
	var before := host
	host = node
	await piece(name, Transform3D(), {"moss": 0.1, "rust": 0.35, "solid": false, "marks": false, "plants": false})
	host = before
	return node


func clockwork(m: Resource, f: Transform3D) -> void:
	works = spot_of(m, f, "works")
	bell = spot_of(m, f, "bell")
	pivot = spot_of(m, f, "pivot")
	for i in GEARS.size():
		var t := Transform3D(Basis(), works + Vector3(PIVOTS[i].x, PIVOTS[i].y, 0))
		arbors.append([await moving("beffroi_axe_%d" % i, t), t])
		await breath()
	pendulum = await moving("beffroi_balancier", Transform3D(Basis(), pivot))
	for q in [["s", Vector3.BACK], ["e", Vector3.RIGHT], ["w", Vector3.LEFT]]:
		var n: Vector3 = q[1]
		var face := Transform3D(Basis(Vector3.UP.cross(n), Vector3.UP, n), spot_of(m, f, "dial_" + q[0]))
		hands_.append([face, await moving("beffroi_aiguille_h", face), await moving("beffroi_aiguille_m", face)])
		var back := lamp(face.origin - n * 1.1, Color(1.0, 0.76, 0.44), 2.4, 6.5)
		lamps.pop_back()
		glow_.append(back)
		await breath()
	tell_time(world.light.hour if kept().has("wound") else STOPPED)
	alight(1.0 if kept().has("wound") else 0.0)
	await hear(["treuil", "cloche_loin.beffroi-1", "tictac:loop"])


func tell_time(h: float) -> void:
	shown = h
	for c in hands_:
		for i in 2:
			var a := (fposmod(h, 12.0) / 12.0 if i == 0 else fposmod(h, 1.0)) * TAU
			c[1 + i].transform = c[0] * Transform3D(Basis(Vector3.BACK, -a), Vector3(0, 0, [0.2, 0.28][i]))


func alight(k: float) -> void:
	if opal:
		opal.material_override.set_shader_parameter("lit", k)
	for l in glow_:
		l.visible = k > 0.0
		l.set_meta("k", k)


func wind_up(_game) -> void:
	if winding >= 0.0:
		return
	winding = 0.0
	voice("treuil", works + Vector3(0, 1.2, 0), 3.0, 60.0)


func turn_wheels(da: float) -> void:
	turned += da
	for i in arbors.size():
		arbors[i][0].transform = arbors[i][1] * Transform3D(Basis(Vector3.BACK, turned * GEARS[i]), Vector3.ZERO)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if glow_.size() < 3 or acts.is_empty():
		return
	var hour: float = world.light.hour
	var going: bool = kept().has("wound")
	if winding >= 0.0:
		winding += delta
		if winding < WIND:
			turn_wheels(-delta * 2.2 * smoothstep(0.0, 0.8, winding))
			return
		var k := clampf((winding - WIND) / RACE, 0.0, 1.0)
		if not kept().has("wound"):
			# From the morning of the departure to now, by the shortest way round the dial.
			var way := fposmod(hour - STOPPED, 12.0)
			var e := k * k * (3.0 - 2.0 * k)
			tell_time(STOPPED + way * e)
			turn_wheels(delta * 9.0 * sin(k * PI))
			alight(e)
		if k >= 1.0:
			winding = -1.0
			rest_ = turned
			beat = 0.0
			strike(hour)
			gift("wound", "L’horloge du Beffroi donne l’heure à la lande", 80)
			acts[0].text = "Donner un tour de clé à l’horloge"
		return
	for l in glow_:
		l.light_energy = 2.4 * float(l.get_meta("k")) * lerpf(0.10, 1.0, dusk())
	if not going:
		return
	if tick_ == null:
		tick_ = voice("tictac", works + Vector3(0, 1.3, 0), 0.0, 34.0, true)
		acts[0].text = "Donner un tour de clé à l’horloge"
	beat += delta
	tell_time(hour)
	# One tooth at a time, twice in two seconds, with a little recoil.
	var tooth := floorf(beat) + ease(minf(fposmod(beat, 1.0) * 7.0, 1.0), 0.4)
	turn_wheels(rest_ + tooth * 0.098 - turned)
	pendulum.transform = Transform3D(Basis(Vector3.BACK, deg_to_rad(2.5) * sin(beat * PI / 4.0) * smoothstep(0.0, 14.0, beat)), pivot)
	if last_hour >= 0 and int(hour) != last_hour and near(camera) < 240.0:
		strike(hour)
	last_hour = int(hour)
	if strikes > 0:
		gap -= delta
		if gap < 0.0:
			gap = 1.9
			strikes -= 1
			voice("cloche_loin.beffroi-1", bell, 6.0, 420.0)


func strike(h: float) -> void:
	strikes = int(fposmod(h - 1.0, 12.0)) + 1
	gap = 0.6
