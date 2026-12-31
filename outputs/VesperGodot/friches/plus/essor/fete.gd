extends "res://friches/sites/chemins/lieu.gd"
## What the Refuge gives itself, one thing after the other: pennants over the canal, a stall, the pole of the hunts,
## quays in flower, three children, the market boat, a band in the evening, lanterns on the water and in the sky.
## It borrows the matter and the lamps of the village, which knows nothing about it. Axes: those of the village.
## Models: outputs/Blender/friches/chemin_essor.py. Known to plus/essor.gd alone.

const STAGES := ["fanions", "etal", "mat", "quais", "enfants", "barque", "bal", "lanternes"]
const FOLK := {
	"pia": {"name": "Pia", "role": "Sept ans et demi", "size": 0.66, "wide": 1.05, "iris": Color(0.98, 0.72, 0.18), "deep": Color(0.40, 0.18, 0.02), "lines": [
		"On joue à la bête et au chasseur. La bête gagne presque toujours, elle a demandé.",
		"Noé court moins vite que moi, mais il court plus longtemps. C’est agaçant.",
		"Un jour j’irai voir la mer. J’ai déjà le seau.",
	]},
	"noe": {"name": "Noé", "role": "Neuf ans, bientôt dix", "size": 0.74, "wide": 1.10, "iris": Color(0.50, 0.78, 0.42), "deep": Color(0.08, 0.20, 0.04), "lines": [
		"Je m’entraîne à voler. Le début est au point. La fin, c’est le pavé.",
		"Tu peux me signer la main ? Non, pas l’encre. Raconte, et je m’en souviendrai.",
		"Quand on sera grands, le mât n’aura plus de place pour les rubans.",
	]},
	"zelie": {"name": "Zélie", "role": "Cinq ans", "size": 0.58, "wide": 1.0, "iris": Color(0.66, 0.60, 0.94), "deep": Color(0.16, 0.10, 0.30), "lines": [
		"Je suis la bête.",
		"Je suis toujours la bête.",
		"Attention, je mords. Mais demain.",
	]},
	"gaspard": {"name": "Gaspard", "role": "Accordéon", "size": 1.06, "wide": 1.18, "iris": Color(0.94, 0.58, 0.16), "deep": Color(0.32, 0.12, 0.02), "lines": [
		"J’étais parti jouer trois jours, il y a six ans. On ne m’a pas encore dit que c’était fini.",
		"Cet accordéon respire mieux que moi. Dans les côtes, il m’attend.",
		"Celle-ci s’appelle « Le Pont penche ». On la joue penchés.",
	]},
	"odile": {"name": "Odile", "role": "Miel le jour, violon le soir", "size": 0.98, "wide": 0.92, "iris": Color(0.40, 0.70, 0.86), "deep": Color(0.05, 0.15, 0.26), "lines": [
		"Le miel de tilleul pour la gorge, celui de lande pour le courage. Pour l’amour, ça ne marche pas, j’ai tout essayé.",
		"Mes abeilles habitent dans une boîte aux lettres. Le courrier arrive un peu collé, mais il sent bon.",
		"Les bougies brûlent huit heures. Neuf, si on ne les regarde pas.",
	]},
	"bruno": {"name": "Bruno", "role": "Tambour", "size": 1.04, "wide": 1.12, "iris": Color(0.92, 0.46, 0.12), "deep": Color(0.32, 0.08, 0.01), "lines": [
		"On compte jusqu’à six, et on recommence. La vie, c’est pareil, mais en désordre.",
		"Je tape doucement. C’est le plus difficile, demande au forgeron.",
		"Tu danses ? Personne ne danse le premier soir. Le deuxième, personne ne s’arrête.",
	]},
	"perrine": {"name": "Perrine", "role": "Batelière", "size": 1.02, "wide": 1.06, "iris": Color(0.98, 0.76, 0.22), "deep": Color(0.38, 0.20, 0.03), "lines": [
		"Les salades voyagent assises, les citrouilles debout. Ne me demande pas pourquoi, elles se sont mises comme ça.",
		"Le canal a deux courants : celui qui descend, et celui qui remonte quand on ne regarde pas.",
		"Je passe sous le pont en baissant la tête depuis que je suis petite. Je n’ai jamais eu besoin.",
	]},
}
const BAND := {"gaspard": 0, "odile": 1, "bruno": 2}          # their places on the stage
const OPENS := 18.4                # the band comes, the stall closes
const CLOSES := 23.7
## Flower boxes, measured against the real edge of the quays: x, z, yaw. Not where one climbs, moors or lands.
const BOXES := [[-16.67, -40.20, 1.319], [-17.26, -37.77, 1.334], [-18.29, -32.71, 1.405], [-18.68, -30.21, 1.435], [-19.38, -24.22, 1.481], [-19.58, -21.81, 1.491], [-19.86, -6.76, 1.597],
	[-19.78, -4.34, 1.611], [-19.51, 0.51, 1.640], [-19.33, 2.90, 1.648], [-18.84, 8.10, 1.676], [-18.57, 10.53, 1.692], [-17.03, 21.05, 1.736], [-16.62, 23.44, 1.744], [-15.68, 28.59, 1.762],
	[-14.75, 33.34, 1.771], [-14.25, 35.73, 1.779], [-13.20, 40.51, 1.795], [-12.65, 42.88, 1.799], [-12.09, 45.26, 1.806], [-10.90, 50.04, 1.821], [-9.36, 55.96, 1.835],
	[-7.87, -31.87, -1.750], [-8.30, -29.31, -1.723], [-8.80, -25.45, -1.677], [-9.06, -22.87, -1.654], [-9.39, -18.28, -1.632], [-9.53, -13.50, -1.580], [-9.54, -11.25, -1.560], [-9.42, -5.66, -1.531],
	[-9.32, -3.35, -1.523], [-9.04, 1.21, -1.495], [-8.85, 3.47, -1.479], [-8.35, 8.41, -1.457], [-8.07, 10.72, -1.450], [-6.82, 19.05, -1.406], [-6.44, 21.36, -1.398], [-5.59, 25.99, -1.385],
	[-5.15, 28.31, -1.380], [-4.21, 32.92, -1.362], [0.70, 53.29, -1.306]]
const PETALS := [16, 14, 6, 3, 11, 12]         # tints of village_kit.py that suit a flower
## The round of the children, on the square.
const ROUND := [[-33.6, -19.3], [-32.3, -18.4], [-31.7, -16.9], [-29.9, -15.7], [-28.8, -14.2], [-28.9, -12.6], [-30.6, -11.75], [-34.0, -11.75], [-37.4, -11.8], [-38.9, -13.4], [-38.9, -16.6], [-37.2, -19.2]]
const ROUTE := [399.5, 431.0]      # the reach of the canal the market boat works, between two bridges
const DOCK := Vector2(409.2, -3.5) # z, distance to the middle: the steps of the square
const RIBBONS := [11, 6, 9, 7, 14, 12, 16, 10]
const FLOATS := 60
const FLYERS := 46

var home                           # the village itself
var up := {}                       # stage -> its node, once it stands
var folk := {}                     # key -> who
var hunts := 0
var hour := 12.0
var beat := 0.0                    # of the music, in bars of six
var track := Curve3D.new()
var run := {"left": 14.0, "on": false, "way": 1.0, "u": 0.0, "pace": 0.0}
var tools := {}
var ferry: AnimatableBody3D
var reach := {"z": 409.2, "d": -3.5, "yaw": PI, "to": 1, "rest": 20.0, "speed": 0.0}
var knots: MultiMesh
var lotus: MultiMesh
var ripples: MultiMesh
var drift: Array = []
var flyers: Array[ShaderMaterial] = []
var heart: ShaderMaterial          # of the lotuses
var glows: Array = []              # {light, power, stage}
var laughs := 0
var playing := false


func plan() -> void:
	home = world.sites.find("refuge")
	super()
	axis = home.axis


func origin() -> Vector3:
	return home.shift


func far(_node: Node3D) -> void:
	pass


## Called once the village stands: its matter is on the card, only our meshes are to be read.
func build() -> void:
	if doc.is_empty():
		return
	look = home.look
	if not folder in look.folders:
		look.folders.append(folder)
	var paths := []
	for list in [doc.moving.map(func(m): return m[0]), doc.loose]:
		for n in list:
			var p: String = look.find(n)
			if p != "":
				paths.append(p)
				ResourceLoader.load_threaded_request(p)
			await breath()
	await until(func() -> bool: return paths.all(loaded))
	var held := []
	for p in paths:
		held.append(ResourceLoader.load_threaded_get(p))
		await breath()
	crowd = People.new()
	crowd.setup(self)
	for p in ROUND.size() + 1:
		var n := ROUND.size()
		var at := func(i: int) -> Vector3: return Vector3(ROUND[posmod(i, n)][0], 0, ROUND[posmod(i, n)][1]) + shift + Vector3(0, 1.07, 0)
		var lean: Vector3 = (at.call(p + 1) - at.call(p - 1)) / 6.0
		track.add_point(at.call(p), -lean, lean)
	host.visible = true


# ---------------------------------------------------------------- one more thing

## Raises a stage, for good. count: how many hunts have been won.
func raise_stage(name: String, count: int) -> void:
	hunts = count
	if up.has(name):
		return
	var node := Node3D.new()
	node.name = name.capitalize()
	host.add_child(node)
	up[name] = node
	match name:
		"fanions":
			lay(node, "fanions", Transform3D(Basis(), shift), 240.0, false)
		"etal":
			lay(node, "etal", Transform3D(Basis(), shift), 150.0)
			fittings(node, name)
			await breath()
			await guest("odile", mark("marchande"), "tenir")
			home.people.append(folk.odile)
		"mat":
			lay(node, "mat", Transform3D(Basis(), shift), 260.0)
			await breath()
			ribbons(node)
		"quais":
			boxes(node)
		"enfants":
			for k in ["pia", "noe", "zelie"]:
				await guest(k, {"at": track.sample_baked(0.0), "yaw": 0.0}, "courir")
				folk[k].node.collision_layer = 0
				home.people.append(folk[k])
		"barque":
			await boat_market(node)
		"bal":
			lay(node, "estrade", Transform3D(Basis(), shift), 150.0)
			fittings(node, "estrade")
			var places := marks_of("musicien")
			glow(node, places[1].at + Vector3(0, 2.3, 0) + Basis(Vector3.UP, places[1].yaw) * Vector3(0, 0, 0.9), 7.0, 1.7)
			for k: String in BAND:
				if not folk.has(k):
					await guest(k, places[BAND[k]], "musique")
					home.people.append(folk[k])
				instrument(k)
				await breath()
		"lanternes":
			await lanterns(node)
	await breath()


func lay(node: Node3D, name: String, f: Transform3D, range: float, shadow := true) -> MeshInstance3D:
	var mesh: ArrayMesh = look.model(name)
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.transform = f
	n.layers = LAYER
	n.visibility_range_end = range
	if not shadow:
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.add_child(n)
	if mesh.has_meta("solid"):
		hull(mesh.get_meta("solid"), f)
	return n


## Its lanterns, its light, and what one bumps into.
func fittings(node: Node3D, stage: String) -> void:
	for kind in ["lanterne", "lampion"]:
		for m in marks_of(kind):
			if m.etape != stage:
				continue
			var n := MeshInstance3D.new()
			n.mesh = look.part(kind)
			n.transform = Transform3D(Basis(Vector3.UP, m.yaw).scaled(Vector3.ONE * m.s), m.at)
			n.layers = LAYER
			n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			n.visibility_range_end = 150.0
			node.add_child(n)
			if kind == "lanterne":
				glow(node, m.at - Vector3(0, 0.30, 0), 5.5, 1.3)
	for m in marks_of("corps"):
		if m.etape == stage:
			solid(m.at, Basis(Vector3.UP, m.yaw), Vector3(m.w, m.h, m.d))


## A lantern the walls do not know of: one real light, for the village as for the hunter.
func glow(node: Node3D, p: Vector3, range: float, power: float) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.light_color = Color(1.0, 0.64, 0.33)
	l.omni_range = range
	l.omni_attenuation = 1.3
	l.light_specular = 0.25
	l.distance_fade_enabled = true
	l.distance_fade_begin = 55.0
	l.distance_fade_length = 15.0
	l.position = p
	node.add_child(l)
	glows.append({"light": l, "power": power, "chance": rng.randf() * 9.0})
	return l


func guest(key: String, m: Dictionary, job: String) -> void:
	var one: Dictionary = crowd.welcome(key, {"who": FOLK[key], "at": m.at, "yaw": m.yaw, "job": job, "path": []}, Vector3.ZERO)
	one.post = m.duplicate()
	one.here = true
	folk[key] = one
	await breath()


## One ribbon for each hunt: they are tied where there is room, the oldest ones do not move.
func ribbons(node: Node3D) -> void:
	knots = MultiMesh.new()
	knots.transform_format = MultiMesh.TRANSFORM_3D
	knots.use_custom_data = true
	knots.mesh = look.model("ruban")
	knots.instance_count = 24
	var c: Vector3 = mark("noeuds").at
	for i in 24:
		var a := i * 2.39996
		var b := Basis(Vector3.UP, a)
		knots.set_instance_transform(i, Transform3D(b.scaled_local(Vector3(1.5, 0.80 + 0.32 * fposmod(i * 0.37, 1.0), 0.75 + 0.6 * fposmod(i * 0.71, 1.0))), c + b * Vector3(0, 0.02, 0.62)))
		knots.set_instance_custom_data(i, Color(RIBBONS[i % RIBBONS.size()] * 8.0 / 255.0, 0, 0, 1))
	var n := MultiMeshInstance3D.new()
	n.multimesh = knots
	n.layers = LAYER
	n.visibility_range_end = 220.0
	node.add_child(n)


func boxes(node: Node3D) -> void:
	for half in 4:                     # four bands, so that what is behind the eye costs nothing
		var rows := BOXES.filter(func(b: Array) -> bool: return (b[1] < 6.0) == (half % 2 == 0) and (b[2] > 0.0) == (half < 2))
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = look.model("cascade")
		mm.instance_count = rows.size()
		for i in rows.size():
			var b: Array = rows[i]
			var turned := Basis(Vector3.UP, b[2]).scaled_local(Vector3(1.0, rng.randf_range(0.85, 1.25), rng.randf_range(0.9, 1.15)))
			mm.set_instance_transform(i, Transform3D(turned, Vector3(b[0], 1.0, b[1]) + shift))
			mm.set_instance_custom_data(i, Color(PETALS[rng.randi() % PETALS.size()] * 8.0 / 255.0, rng.randf(), 0, 1))
		var n := MultiMeshInstance3D.new()
		n.multimesh = mm
		n.layers = LAYER
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		n.visibility_range_end = 95.0
		node.add_child(n)


# ---------------------------------------------------------------- the market boat

func boat_market(node: Node3D) -> void:
	ferry = AnimatableBody3D.new()
	ferry.sync_to_physics = false
	ferry.collision_layer = 1
	ferry.collision_mask = 0
	var shape := BoxShape3D.new()
	shape.size = Vector3(1.3, 0.62, 4.6)
	var holder := CollisionShape3D.new()
	holder.shape = shape
	ferry.add_child(holder)
	node.add_child(ferry)
	var hull_mesh := MeshInstance3D.new()
	hull_mesh.mesh = look.model("barque_m")
	hull_mesh.layers = LAYER
	hull_mesh.visibility_range_end = 170.0
	ferry.add_child(hull_mesh)
	var m := {}
	for e in marks_of("lanterne"):
		if e.etape == "barque":
			m = e
	var n := MeshInstance3D.new()
	n.mesh = look.part("lanterne")
	n.layers = LAYER
	n.transform = Transform3D(Basis.from_scale(Vector3.ONE * m.s), m.at - shift)
	n.visibility_range_end = 150.0
	ferry.add_child(n)
	glow(ferry, m.at - shift - Vector3(0, 0.3, 0.1), 5.5, 1.2)
	await guest("perrine", {"at": Vector3.ZERO, "yaw": 0.0}, "percher")
	home.people.append(folk.perrine)
	var staff: Node3D = crowd.pivot(folk.perrine.hips, Vector3.ZERO)
	crowd.mesh(staff, "gens_perche")
	tools.perrine = staff
	sail(0.0)


## By day it goes up and down between the two bridges and rests at the steps; in the evening it stays there.
func sail(delta: float) -> void:
	var work: bool = hour > 7.5 and hour < 18.2 and not home.lit > 0.6
	var goal := Vector2(ROUTE[1] if reach.to == 1 else ROUTE[0], 0.0)
	if not work or reach.to == 0:
		goal = DOCK
	var here := Vector2(reach.z, reach.d)
	var gap := goal.distance_to(here)
	var want := 0.0
	if gap > 0.15:
		want = minf(0.62, 0.12 + gap * 0.22)
	elif work:
		reach.rest -= delta
		if reach.rest < 0.0:           # up, down, then the steps
			reach.to = {1: -1, -1: 0, 0: 1}[reach.to]
			reach.rest = 26.0 if reach.to == 0 else 5.0
	reach.speed = move_toward(reach.speed, want, delta * 0.12)
	var way := (goal - here).normalized() if gap > 0.01 else Vector2.ZERO
	here += way * minf(reach.speed * delta, gap)
	reach.z = here.x
	reach.d = here.y
	var c := on_axis(here.x)
	var along := (on_axis(here.x + 1.0) - on_axis(here.x - 1.0)).normalized()
	var out := Vector3(-along.z, 0, along.x) * -1.0       # towards the east bank
	var p: Vector3 = c + out * here.y
	p.y = atlas.WATER
	if gap > 1.2:
		var heading := along * way.x + out * way.y
		var face := atan2(heading.x, heading.z)
		reach.yaw = lerp_angle(reach.yaw, face, 1.0 - exp(-delta * 0.55))
	var t := Time.get_ticks_msec() * 0.001
	ferry.global_transform = Transform3D(Basis(Vector3.UP, reach.yaw) * Basis.from_euler(Vector3(0.010 * sin(t * 0.8), 0, 0.022 * sin(t * 0.63))), p + Vector3(0, 0.015 * sin(t * 0.9), 0))


# ---------------------------------------------------------------- evening

func instrument(k: String) -> void:
	var p: Dictionary = folk[k]
	if tools.has(k):
		return
	var t: Node3D = crowd.pivot(p.hips, Vector3.ZERO)
	tools[k] = t
	match k:
		"gaspard":
			crowd.mesh(t, "gens_accordeon")
		"odile":
			crowd.mesh(t, "gens_violon")
			var bow: Node3D = crowd.pivot(p.hips, Vector3.ZERO)
			crowd.mesh(bow, "gens_archet")
			tools.archet = bow
		"bruno":
			crowd.mesh(t, "gens_tambour")


func lanterns(node: Node3D) -> void:
	# On the water: they come from under the stone bridge and take the evening to go.
	heart = ShaderMaterial.new()
	heart.shader = load("res://friches/plus/essor/lotus.gdshader")
	lotus = MultiMesh.new()
	lotus.transform_format = MultiMesh.TRANSFORM_3D
	lotus.mesh = look.model("lanterne_eau")
	lotus.instance_count = FLOATS
	ripples = MultiMesh.new()
	ripples.transform_format = MultiMesh.TRANSFORM_3D
	ripples.use_custom_data = true
	ripples.mesh = QuadMesh.new()
	ripples.instance_count = FLOATS
	var pack := {}
	for i in FLOATS:                   # in little fleets of six, the way hands let them go
		if i % 6 == 0:
			pack = {"z": lerpf(345.0, 500.0, (i / 6 + rng.randf_range(0.2, 0.8)) / (FLOATS / 6)), "d": rng.randf_range(-1.6, 1.6), "v": rng.randf_range(0.10, 0.15)}
		drift.append({"z": pack.z + rng.randf_range(-4.5, 4.5), "d": clampf(pack.d + rng.randfn(0.0, 1.1), -3.4, 3.4), "s": rng.randf_range(1.05, 1.9), "v": pack.v + rng.randf_range(-0.004, 0.004), "a": rng.randf() * TAU})
		ripples.set_instance_custom_data(i, Color(0.55, rng.randf(), 0, 1))
	var n := MultiMeshInstance3D.new()
	n.multimesh = lotus
	n.material_override = heart
	n.layers = LAYER
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.custom_aabb = AABB(shift + Vector3(-45, -3, -80), Vector3(70, 6, 165))
	node.add_child(n)
	var r := MultiMeshInstance3D.new()
	r.multimesh = ripples
	var skin: ShaderMaterial = look.skin("reflet", {"level": atlas.WATER})
	skin.render_priority = 4
	r.material_override = skin
	r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	r.custom_aabb = n.custom_aabb
	node.add_child(r)
	await breath()
	# In the sky: let go from the square, the bridges and the quays.
	var rise := MultiMesh.new()
	rise.transform_format = MultiMesh.TRANSFORM_3D
	rise.use_custom_data = true
	rise.mesh = paper()
	rise.instance_count = FLYERS
	for i in FLYERS:
		var p := Vector3(rng.randf_range(-41.0, -29.0), 2.1, rng.randf_range(-20.0, -6.0))
		if i % 3 == 1:
			var z := rng.randf_range(388.0, 470.0)
			p = on_axis(z) - shift + Vector3([-1.0, 1.0][i % 2] * 6.6, 2.1, 0)
			p.z = z - shift.z
		elif i % 3 == 2:
			p = on_axis(437.0) - shift + Vector3(rng.randf_range(-3.0, 3.0), 3.4, 17.0 + rng.randf_range(-1.0, 1.0))
			p.z = 17.0 + rng.randf_range(-1.0, 1.0)
		rise.set_instance_transform(i, Transform3D(Basis(), p + shift))
		rise.set_instance_custom_data(i, Color((i + rng.randf() * 0.8) / FLYERS, rng.randf(), rng.randf_range(0.62, 0.86), 1))
	var glowing := MultiMesh.new()
	glowing.transform_format = MultiMesh.TRANSFORM_3D
	glowing.use_custom_data = true
	glowing.mesh = QuadMesh.new()
	glowing.instance_count = FLYERS
	for i in FLYERS:
		glowing.set_instance_transform(i, rise.get_instance_transform(i))
		glowing.set_instance_custom_data(i, rise.get_instance_custom_data(i))
	for pair in [[rise, "ciel"], [glowing, "ciel_halo"]]:
		var m := ShaderMaterial.new()
		m.shader = load("res://friches/plus/essor/%s.gdshader" % pair[1])
		flyers.append(m)
		var q := MultiMeshInstance3D.new()
		q.multimesh = pair[0]
		q.material_override = m
		q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		q.custom_aabb = AABB(shift + Vector3(-60, 0, -60), Vector3(190, 110, 180))
		node.add_child(q)
		await breath()


## A lantern of paper: a wide bag closed on top, open below.
func paper() -> ArrayMesh:
	var profile := [Vector2(0.27, 0.0), Vector2(0.33, 0.30), Vector2(0.40, 0.66), Vector2(0.37, 0.86), Vector2(0.20, 0.98), Vector2(0.0, 1.0)]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	const N := 12
	for i in profile.size():
		for k in N + 1:
			var a := TAU * k / N
			st.set_uv(Vector2(float(k) / N, 1.0 - profile[i].y))
			st.add_vertex(Vector3(cos(a) * profile[i].x, profile[i].y, sin(a) * profile[i].x))
	for i in profile.size() - 1:
		for k in N:
			var q := i * (N + 1) + k
			for v in [q, q + 1, q + N + 2, q, q + N + 2, q + N + 1]:
				st.add_index(v)
	return st.commit()


# ---------------------------------------------------------------- every frame

func update(camera: Camera3D, delta: float) -> void:
	if crowd == null:
		return
	delta = minf(delta, 0.1)
	var sky = world.light
	night = float(sky.night) if sky and "night" in sky else 0.0
	hour = float(sky.hour) if sky and "hour" in sky else 12.0
	var rain := float(sky.rain) if sky and "rain" in sky else 0.0
	lit = home.lit
	var t := Time.get_ticks_msec() * 0.001
	for g in glows:
		var l: OmniLight3D = g.light
		l.visible = lit > 0.02
		l.light_energy = g.power * lit * lerpf(1.25, 0.85, night) * (1.0 + 0.05 * sin(t * 6.7 + g.chance) + 0.04 * sin(t * 11.3 + g.chance * 2.0))
	if knots:
		knots.visible_instance_count = clampi(hunts, 1, 24)
	var eye := camera.global_position
	var dance := up.has("bal") and hour > OPENS and hour < CLOSES and rain < 0.3
	music(dance, eye)
	if ferry:
		sail(delta)
	children(camera, delta, dance, rain)
	for k: String in BAND:
		if folk.has(k):
			attend(folk[k], camera, dance, rain)
	crowd.update(eye, delta, night)
	gestures(delta)
	if lotus:
		float_by(delta, rain)


func music(dance: bool, eye: Vector3) -> void:
	if not up.has("bal"):
		return
	var at: Vector3 = marks_of("musicien")[1].at + Vector3(0, 0.8, 0)
	var d := eye.distance_to(at)
	if dance and d < 95.0 and not playing:
		playing = true
		voice("bal", at, -5.0, 7.0, true)
	elif playing and (not dance or d > 120.0):
		playing = false
		voices.bal.stop()
	if playing:
		beat = voices.bal.get_playback_position() / 1.8
		if d < 45.0:
			hush(4.0)
	else:
		beat = Time.get_ticks_msec() * 0.001 / 1.8


## Where each one is at this hour. They only come and go while nobody looks.
func attend(p: Dictionary, camera: Camera3D, dance: bool, rain: float) -> void:
	var want := "scene" if dance else ("etal" if p.key == "odile" and up.has("etal") and hour > 7.5 and hour < OPENS and rain < 0.6 else "")
	if p.get("where", "?") == want or not unseen(p.node.global_position, camera, p.get("where", "?") == "?"):
		return
	p.where = want
	var m: Dictionary = marks_of("musicien")[BAND[p.key]] if want == "scene" else (mark("marchande") if want == "etal" else {})
	present(p, not m.is_empty())
	if m.is_empty():
		return
	p.node.global_position = m.at
	p.yaw = m.yaw
	p.node.rotation.y = m.yaw
	p.job = "musique" if want == "scene" else "tenir"
	if tools.has(p.key):
		tools[p.key].visible = want == "scene"
		if p.key == "odile":
			tools.archet.visible = want == "scene"


func present(p: Dictionary, on: bool) -> void:
	p.here = on
	p.node.visible = on
	p.node.collision_layer = 1 if on and not p.key in ["pia", "noe", "zelie"] else 0
	if not on:
		p.node.global_position.y = -500.0
		p.at = p.node.global_position


func unseen(p: Vector3, camera: Camera3D, first: bool) -> bool:
	return first or p.y < -400.0 or camera.global_position.distance_to(p) > 48.0 or not camera.is_position_in_frustum(p + Vector3(0, 0.7, 0))


## A chase round the brazier, wings out; then breath is short, one laughs, and it starts again the other way.
func children(camera: Camera3D, delta: float, dance: bool, rain: float) -> void:
	if not folk.has("pia"):
		return
	var mode := "ronde" if hour > 8.0 and hour < 18.3 and rain < 0.3 else ("public" if hour >= 18.3 and hour < 21.6 and rain < 0.3 else "")
	var long := track.get_baked_length()
	run.left -= delta
	if run.left < 0.0:
		run.on = not run.on
		run.left = rng.randf_range(16.0, 28.0) if run.on else rng.randf_range(6.0, 11.0)
		if run.on and rng.randf() < 0.5:
			run.way = -run.way
		if mode == "ronde":
			laughs += 1
			voice("enfants_%d" % (1 + laughs % 3), folk.pia.at + Vector3(0, 0.6, 0), -4.0, 6.0)
	run.pace = move_toward(run.pace, 2.35 if run.on else 0.0, delta * 2.6)
	run.u += run.pace * run.way * delta
	var i := 0
	for k in ["pia", "noe", "zelie"]:
		var p: Dictionary = folk[k]
		if p.get("where", "?") != mode:
			if unseen(p.node.global_position, camera, p.get("where", "?") == "?"):
				p.where = mode
				present(p, mode != "")
				if mode == "public":
					var m: Dictionary = marks_of("musicien")[1]
					var f := Transform3D(Basis(Vector3.UP, m.yaw), m.at)
					var q: Vector3 = f * (Vector3([-1.0, 0.15, 1.05][i], 0, [2.9, 3.4, 2.7][i]) if up.has("bal") else Vector3([-1.0, 0.15, 1.05][i], 0, 4.4))
					q.y = shift.y + 1.07
					p.node.global_position = q
					p.yaw = m.yaw + PI
					p.node.rotation.y = p.yaw
			else:
				i += 1
				continue
		if p.where == "ronde":
			# The one who runs ahead slows down, the last one cuts corners: the string stretches and shrinks.
			var gap: float = [0.0, 1.9, 3.6][i] + [0.0, 0.7, 0.9][i] * sin(run.u * 0.21 + i)
			var u := fposmod(run.u - gap * run.way, long)
			var at := track.sample_baked(u, true)
			var next := track.sample_baked(fposmod(u + 0.35 * run.way, long), true)
			var way := next - at
			var side: Vector3 = way.cross(Vector3.UP).normalized() * [0.0, 0.18, -0.20][i]
			p.speed = run.pace * 0.6
			p.step += run.pace * delta * [5.6, 5.2, 6.4][i]
			if run.pace > 0.05:
				p.yaw = atan2(way.x, way.z)
				p.node.rotation.y = lerp_angle(p.node.rotation.y, p.yaw, 1.0 - exp(-delta * 9.0))
			p.node.global_position = at + side + Vector3(0, absf(sin(p.step)) * 0.055 * minf(run.pace, 1.0), 0)
		else:
			p.speed = 0.0
		i += 1


## What people.gd does not know how to do: wings, bellows, bow, drum and pole.
func gestures(delta: float) -> void:
	var b := beat * TAU
	for k in folk:
		var p: Dictionary = folk[k]
		if not p.here:
			continue
		var left: Node3D = p.arms[0]
		var right: Node3D = p.arms[1]
		match p.job:
			"courir":
				var fast: float = clampf(run.pace / 2.0, 0.0, 1.0) if p.where == "ronde" else 0.0
				var flap := 0.22 * sin(p.phase * 7.0 + p.step)
				left.rotation = left.rotation.lerp(Vector3(0.25, 0, 1.38 + flap), fast)
				right.rotation = right.rotation.lerp(Vector3(0.25, 0, -1.38 - flap), fast)
				p.hips.rotation += Vector3(0.20, 0, 0.10 * sin(p.phase * 1.7)) * fast
				if p.where == "public":        # they clap, more or less in time
					var clap := maxf(0.0, sin(b * 2.0 + p.blink * 0.02)) if playing else 0.0
					left.rotation = Vector3(-1.25, 0, -0.10 - 0.42 * clap)
					right.rotation = Vector3(-1.25, 0, 0.10 + 0.42 * clap)
					p.hips.rotation.z += 0.09 * sin(b + p.step)
					p.hips.position.y += 0.025 * absf(sin(b))
				elif fast < 0.1 and p.key == "zelie":
					p.hips.position.y += 0.05 * maxf(0.0, sin(p.phase * 6.0))
			"tenir":
				left.rotation = left.rotation.lerp(Vector3(-0.72 + 0.10 * sin(p.phase * 0.9), 0, -0.12), 1.0 - p.care * 0.5)
				right.rotation = Vector3(-0.80 + 0.22 * sin(p.phase * 0.7), 0.35 * sin(p.phase * 0.47), 0.10)
			"musique":
				play(p, k, b, left, right)
			"percher":
				punt(p, left, right)


func play(p: Dictionary, k: String, b: float, left: Node3D, right: Node3D) -> void:
	var t: Node3D = tools[k]
	p.hips.rotation.z += 0.055 * sin(b)
	p.hips.position.y += 0.010 * absf(sin(b))
	match k:
		"gaspard":
			var open := 0.5 + 0.5 * sin(b * 0.5)
			t.transform = Transform3D(Basis.from_euler(Vector3(0.18, 0, 0.10 * sin(b * 0.5))).scaled_local(Vector3(0.92 + 0.62 * open, 1, 1)), Vector3(0, 0.245, 0.325))
			left.rotation = Vector3(-0.98, 0.05 + 0.30 * open, 0)
			right.rotation = Vector3(-0.98, -0.05 - 0.30 * open, 0)
		"odile":
			t.transform = Transform3D(Basis.from_euler(Vector3(0.10, -0.62, 0.05)), Vector3(0.115, 0.425, 0.235))
			left.rotation = Vector3(-1.42, 0.42, 0)
			var draw := sin(b * 1.0 + 0.4 * sin(b * 3.0))
			var bow: Node3D = tools.archet
			var contact: Vector3 = t.transform * Vector3(0.05, 0.055, 0)
			var line: Vector3 = (t.transform.basis * Vector3(0.10, 0.22, -1.0)).normalized()
			var x := Vector3.UP.cross(line).normalized()
			bow.transform = Transform3D(Basis(x, line.cross(x), line), contact - line * (0.17 + 0.13 * draw))
			right.rotation = Vector3(-1.46, 0.30 - 0.26 * draw, 0)
		"bruno":
			var hit := pow(maxf(0.0, cos(b)), 6.0) + 0.6 * pow(maxf(0.0, cos(b + PI)), 10.0)
			t.transform = Transform3D(Basis.from_euler(Vector3(-0.75, -0.55, 0)), Vector3(0.135, 0.265, 0.33))
			left.rotation = Vector3(-1.02, 0.12, 0)
			right.rotation = Vector3(-1.30 + 0.32 * hit, 0.55 + 0.12 * hit, 0)


## She plants the pole, leans, walks her hands up it, lifts it again.
func punt(p: Dictionary, left: Node3D, right: Node3D) -> void:
	var f := ferry.global_transform
	var m := mark("batelier")
	p.node.global_position = f * (m.at - shift)
	p.yaw = f.basis.get_euler().y
	if p.care < 0.3:
		p.node.rotation.y = p.yaw
	var going: float = clampf(reach.speed / 0.4, 0.0, 1.0)
	var u: float = fposmod(p.phase / 4.2, 1.0)
	var push := smoothstep(0.10, 0.62, u) * (1.0 - smoothstep(0.72, 0.98, u)) * going
	var lift := smoothstep(0.66, 0.78, u) * (1.0 - smoothstep(0.92, 1.0, u)) * going
	left.rotation = Vector3(-1.55 + 0.35 * push, -0.38, 0)
	right.rotation = Vector3(-0.95 + 0.40 * push, 0.10, -0.06)
	p.hips.rotation += Vector3(0.26 * push, -0.18 * push, 0)
	var t: Node3D = tools.perrine
	t.transform = Transform3D(Basis.from_euler(Vector3(0.10 + 0.42 * push, 0, 0.10)), Vector3(-0.24, 0.42 + 0.50 * lift - 0.25 * push, 0.30))


func float_by(delta: float, rain: float) -> void:
	var evening: float = lit * smoothstep(0.02, 0.3, night) * (1.0 - smoothstep(0.1, 0.5, rain))
	up.lanternes.visible = evening > 0.01
	if evening <= 0.01:
		return
	heart.set_shader_parameter("lit", evening)
	# The sky ones, from nightfall to eleven.
	var hours := smoothstep(18.8, 19.6, hour) * (1.0 - smoothstep(22.8, 23.5, hour))
	for m in flyers:
		m.set_shader_parameter("power", evening * hours)
	var t := Time.get_ticks_msec() * 0.001
	for i in FLOATS:
		var e: Dictionary = drift[i]
		e.z -= e.v * delta
		if e.z < 345.0:
			e.z = 500.0
		var c := on_axis(e.z)
		var p := Vector3(c.x + e.d + 0.5 * sin(t * 0.07 + e.a), atlas.WATER + 0.01 + 0.012 * sin(t * 1.1 + e.a), e.z)
		if ferry and p.distance_squared_to(ferry.global_position) < 12.0:         # it goes round the market boat
			p.x += 1.6 * (1.0 - p.distance_to(ferry.global_position) / 3.47) * signf(p.x - ferry.global_position.x + 0.01)
		var k: float = e.s * smoothstep(345.0, 350.0, e.z) * (1.0 - smoothstep(495.0, 500.0, e.z))
		lotus.set_instance_transform(i, Transform3D(Basis.from_euler(Vector3(0.05 * sin(t * 0.9 + e.a), e.a + t * 0.05, 0.05 * cos(t * 0.8 + e.a))).scaled_local(Vector3.ONE * maxf(k, 0.001)), p))
		ripples.set_instance_transform(i, Transform3D(Basis(), p + Vector3(0, 0.12, 0)))


func hide_all(on: bool) -> void:
	host.visible = not on
	if on and playing:
		playing = false
		voices.bal.stop()
