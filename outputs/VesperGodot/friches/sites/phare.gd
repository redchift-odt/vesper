extends "res://friches/sites/works/place.gd"
## Le Phare: white stone on the white cliff. The keeper's house has lost half its slates; from it a stair of
## stone steps winds up to the watch room, where the great lens lies in pieces, and out onto the gallery.
## The ivy climbs outside to a high window. Models: works_coast.py (phare).
## Who lights the great lamp again gives the coast its beam back, every night, from one end of the map to the
## other; and something at sea answers three times, as the keeper wrote.

const STONE := {"moss": 0.55, "rust": 0.5}
const CATCH := 0.9                 # the gas takes so many seconds after the match (flamme.ogg)
const ANSWER := 13.0               # and the sea answers after so many

var shafts: MeshInstance3D
var since := -1.0                  # seconds since the lamp was lit, -1: long ago, or never
var core: MultiMeshInstance3D      # the flame in the lens
var hearth_: OmniLight3D           # its light on the watch room
var swell: MultiMeshInstance3D     # what answers
var told := false
var calm_ := 150.0
var voices_ := 0


func base() -> Transform3D:
	return Transform3D(Basis(), at(0, 0))


func plan() -> void:
	var c: Vector2 = place.at
	footprints.append(Rect2(c + Vector2(-8.6, -3.2), Vector2(14, 8.2)))
	footprints.append(Rect2(c + Vector2(4.4, -4.6), Vector2(11.4, 11.2)))
	clearings.append([Vector3(c.x + 4, c.y - 2, 17), 0.7])
	clearings.append([Vector3(c.x - 14, c.y - 8, 10), 0.6])          # the tower is seen from the path


func far(node: Node3D) -> void:
	outline(node, "phare_loin", base(), STONE)
	shafts = beam(base() * Vector3(10.1, 37.7, 1.0))
	shafts.material_override.set_shader_parameter("lit", 1.0 if kept().has("lit") else 0.0)
	shafts.visible = kept().has("lit")
	node.add_child(shafts)


## Two shafts of light that turn over the sea after dark, and the glare of the lens. The shader does it all, so
## that the light can be seen from the other end of the map, whether the lighthouse is built or not.
func beam(lens: Vector3) -> MeshInstance3D:
	var p := PackedVector3Array()
	var n := PackedVector3Array()
	var uv := PackedVector2Array()
	var way := PackedVector2Array()
	var tri := PackedInt32Array()
	const SIDES := 20
	const REACH := 190.0
	for side: float in [1.0, -1.0]:
		var first := p.size()
		for i in 7:
			var along: float = [0.0, 0.02, 0.08, 0.2, 0.42, 0.7, 1.0][i]
			var r := 0.55 + along * 8.5
			for k in SIDES + 1:
				var a := TAU * k / SIDES
				p.append(Vector3(side * along * REACH, sin(a) * r * 0.8 - along * 9.0, cos(a) * r))
				n.append(Vector3(0, sin(a), cos(a)))
				uv.append(Vector2(k / float(SIDES), along))
				way.append(Vector2(along, 0))
		for i in 6:
			for k in SIDES:
				var q := first + i * (SIDES + 1) + k
				tri.append_array([q, q + SIDES + 1, q + 1, q + 1, q + SIDES + 1, q + SIDES + 2])
	var g := p.size()
	for c: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
		p.append(Vector3.ZERO)
		n.append(Vector3.UP)
		uv.append(c)
		way.append(Vector2(0, 1))
	tri.append_array([g, g + 1, g + 2, g, g + 2, g + 3])
	var data := []
	data.resize(Mesh.ARRAY_MAX)
	data[Mesh.ARRAY_VERTEX] = p
	data[Mesh.ARRAY_NORMAL] = n
	data[Mesh.ARRAY_TEX_UV] = uv
	data[Mesh.ARRAY_TEX_UV2] = way
	data[Mesh.ARRAY_INDEX] = tri
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
	var look := ShaderMaterial.new()
	look.shader = load("res://friches/sites/works/beam.gdshader")
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = look
	node.position = lens
	node.custom_aabb = AABB(Vector3(-REACH, -40, -REACH), Vector3(REACH * 2.0, 80, REACH * 2.0))
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	return node


func build() -> void:
	var f := base()
	var m: Resource = await piece("phare", f, STONE)
	# The keeper's two rooms.
	var hearth := Transform3D(Basis(), spot_of(m, f, "hearth"))
	thing("poele", hearth, Vector3(0.3, 0, 0.2), 90.0, 0.8, 70.0)
	thing("lit_camp", hearth, Vector3(2.6, 0, -2.3), 0.0, 0.9, 70.0)
	thing("coffre", hearth, Vector3(4.4, 0, -2.4), 0.0, 1.0, 70.0)
	thing("seau", hearth, Vector3(0.5, 0, 1.6), 0.0, 0.0, 70.0)
	await breath()
	var room := Transform3D(Basis(), spot_of(m, f, "room"))
	thing("etagere", room, Vector3(-1.4, 0, -2.6), 0.0, 0.8, 70.0)
	thing("tablette", room, Vector3(0.6, 0, 2.1), 0.0, 0.8, 70.0)
	thing("chaise", room, Vector3(0.5, 0, 1.3), 175.0, 0.0, 70.0)
	thing("lanterne", room, Vector3(0.4, 0.53, 2.1), 25.0, 0.0, 70.0)
	lamp(room * Vector3(0.4, 1.1, 1.8), Color(1.0, 0.72, 0.42), 0.9, 6.0)
	thing("buffet", room, Vector3(0.6, 0, -2.6), 0.0, 0.8, 70.0)
	await breath()
	# Someone still lights a small lamp where the great one was.
	var watch := Transform3D(Basis(), spot_of(m, f, "watch"))
	thing("lanterne", watch, Vector3(0.95, 0, -1.55), 0.0, 0.0, 90.0)
	lamp(watch * Vector3(0.7, 0.8, -1.2), Color(1.0, 0.66, 0.34), 1.3, 9.0)
	thing("banc", f, Vector3(1.5, 0, 9.6), 180.0, 0.9)
	var lens := spot_of(m, f, "lens")
	core = bulbs([[lens - Vector3(0, 0.25, 0), 0.13, Color(1.0, 0.80, 0.50)], [lens, 0.16, Color(1.0, 0.88, 0.66)], [lens + Vector3(0, 0.27, 0), 0.11, Color(1.0, 0.76, 0.44)]], null, 0.55)
	hearth_ = lamp(lens, Color(1.0, 0.80, 0.52), 3.2, 12.0)
	lamps.pop_back()
	await breath()
	# Three great lights far out: a long back under the water.
	var sea := Vector3(lens.x + 520.0, atlas.WATER + 0.6, lens.z + 210.0)
	swell = bulbs([[sea, 5.0, Color(0.42, 0.80, 0.86)], [sea + Vector3(34, 0, 26), 6.5, Color(0.40, 0.78, 0.88)], [sea + Vector3(72, 0, 44), 4.4, Color(0.46, 0.84, 0.84)]], null, 0.45)
	swell.material_override.set_shader_parameter("lit", 0.0)
	burn(1.0 if kept().has("lit") else 0.0)
	await hear(["flamme", "corne"])
	for q in [["roc_a", -14.0, -9.0, 20.0], ["roc_c", 13.0, -13.5, 130.0], ["roc_d", -10.5, 13.5, 250.0], ["roc_b", 16.0, 9.5, 310.0]]:
		thing(q[0], frame_at(q[1], q[2], q[3], -0.15), Vector3.ZERO, 0.0, 0.85)
	await breath()
	for q in [[-17.0, 11.0, 0.8], [6.0, -21.0, 0.62], [-23.0, 12.0, 0.55]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	# The salt keeps the bushes low: a thick garrigue all over the head of the cliff.
	for i in 46:
		var a := rng.randf() * TAU
		var r := rng.randf_range(11.0, 30.0)
		var x := cos(a) * r
		var z := sin(a) * r
		if (x > -10.5 and x < 17.5 and z > -5.5 and z < 9.5) or (x < -9.0 and absf(z - 1.0) < 3.0) or atlas.normal(at(x, z).x, at(x, z).z).y < 0.78:
			continue
		world.flora.bush(at(x, z, -0.05), rng.randf_range(0.45, 0.95))
		await breath()
	await settle()

	relics.append({"id": "phare", "at": watch * Vector3(0.1, 0.35, -1.55), "title": "Registre du gardien",
		"text": "Nuit 11 : aucun navire. Nuit 12 : aucun navire. Nuit 200 : aucun navire, mais quelque chose de très grand a répondu à la lampe, au large, trois fois. Depuis, je laisse allumé. On ne sait jamais qui rentre."})
	vistas.append({"at": spot_of(m, f, "vista"), "name": "Galerie du phare"})
	acts.append({"at": lens + Vector3(-0.75, -0.9, -0.25), "text": "Rallumer la grande lampe" if not kept().has("lit") else "Saluer le large", "do": kindle, "reach": 3.0})


func kindle(_game) -> void:
	if since >= 0.0:
		return
	told = false
	voices_ = 0
	shafts.visible = true
	if kept().has("lit"):          # it burns already: a longer flash, for whoever is out there
		since = CATCH + 2.6
		return
	since = 0.0
	burn(0.0)
	voice("flamme", core.multimesh.get_instance_transform(1).origin, 4.0, 90.0)


## How strongly the lamp burns: its flame, its light in the room, its beam.
func burn(k: float) -> void:
	core.material_override.set_shader_parameter("lit", 1.15 * k)
	core.visible = k > 0.0
	hearth_.visible = k > 0.0
	hearth_.set_meta("k", k)
	if shafts:
		shafts.material_override.set_shader_parameter("lit", k)


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if core == null:
		return
	if hearth_.visible:
		hearth_.light_energy = 3.2 * float(hearth_.get_meta("k")) * lerpf(0.55, 1.0, world.light.night) * (0.95 + 0.05 * sin(Time.get_ticks_msec() * 0.011))
	if since >= 0.0:
		since += delta
		var k := smoothstep(CATCH, CATCH + 2.6, since)
		burn(maxf(k, 0.16 * smoothstep(0.1, 0.4, since)))
		shafts.material_override.set_shader_parameter("surge", k * (1.0 - smoothstep(26.0, 36.0, since)))
		if since > 5.0 and not kept().has("lit"):
			gift("lit", "La côte a retrouvé son phare", 80)
			acts[0].text = "Saluer le large"
		reply(since - ANSWER)
		if since > 40.0:
			since = -1.0
			calm_ = 170.0
	elif kept().has("lit") and world.light.night > 0.7:
		# On clear nights it greets the lamp now and then.
		calm_ -= delta
		if calm_ < -14.0:
			calm_ = 240.0
			voices_ = 0
		elif calm_ < 0.0:
			reply(-calm_)


## Three slow lights, three deep calls.
func reply(t: float) -> void:
	var lit := 0.0
	if t > 0.0 and t < 13.0:
		var n := int(t / 4.2)
		lit = pow(maxf(sin(fposmod(t, 4.2) / 4.2 * PI), 0.0), 1.5) if n < 3 else 0.0
		if n < 3 and voices_ == n:
			voices_ += 1
			var at_sea: Vector3 = swell.multimesh.get_instance_transform(0).origin
			var eye := host.get_viewport().get_camera_3d()
			if eye:                                  # as loud as such a voice would be, from its side
				at_sea = eye.global_position + (at_sea - eye.global_position).normalized() * 60.0
			voice("corne", at_sea, -7.0, 400.0, false, 0.42)
			if n == 2 and not told and since >= 0.0:
				told = true
				tell("Au large, quelque chose de très grand a répondu")
	swell.material_override.set_shader_parameter("lit", 1.15 * lit)
