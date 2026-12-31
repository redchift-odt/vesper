extends "res://friches/plus/ajout.gd"
## The track. On the way to a hunted beast the hunter finds what it left behind: footprints, a scarred trunk, a piece
## of itself, the hollow where it slept. Each trace read tells something true of the species, once and for all,
## and wakes the golden pollen that hangs behind the beast: it leads to the next trace, then to the beast itself.
## A species whose four secrets are known starts its fights a tenth weaker.

const Pix := preload("res://friches/pix.gd")
const Model := preload("res://friches/beast_model.gd")
const NEAR := 330.0                    # the trail is laid when the hunter comes this close
const GAPS := [56.0, 104.0, 150.0, 196.0]      # metres left to the beast, along its way
const KINDS := ["mue", "gite", "tronc", "pas"] # in the same order: the fresher, the rarer
const PAY := 15
const KNOWN := 0.10                    # share of its strength a well known beast loses
const EARTH := Vector3(0.98, 0.84, 0.68)
const SHOW := 8.0                      # seconds a card stays

## What each trace tells, by species.
const FACTS := {
	"broussard": {
		"pas": ["Sabots de Broussard", "Enfoncés d’une main, et bien plus à l’avant : tout son poids est dans la tête. Une fois lancé, il ne tourne plus."],
		"tronc": ["Écorce labourée", "Il aiguise ses défenses de bas en haut. Elles craignent les explosions plus que les balles."],
		"mue": ["Motte de jardin", "Un pan de son dos, fougères comprises. Sous le buisson bat un cœur de sève : défrichez d’abord, visez ensuite."],
		"gite": ["Bauge de mousse", "La mousse est encore tiède. Une bête qui dort encaisse le double : choisissez bien le premier coup."],
	},
	"verrelame": {
		"pas": ["Griffes et coussinets", "Les pas s’arrêtent net : d’ici, il a bondi. Cherchez les suivants beaucoup plus loin, et ne vous croyez jamais à l’abri de la distance."],
		"tronc": ["Cinq entailles", "Nettes comme au rasoir : c’est la queue qui coupe ainsi. De près, à l’arme blanche, elle se tranche."],
		"mue": ["Peigne de cristal", "Tombé de son dos, encore tiède. Ces cristaux éclatent au souffle d’une bombe."],
		"gite": ["Couche de verre pilé", "Il dort la tête entre les pattes. C’est son point faible ; la crête qui la couvre se brise aux explosifs."],
	},
	"couronne": {
		"pas": ["Pas fleuris", "Des pousses sortent déjà des empreintes. Où il piétine, les ronces jaillissent : ne restez pas sur un sol qui frémit."],
		"tronc": ["Écorce en rubans", "Il se frotte jusqu’au bois clair. Ses deux ramures se brisent l’une après l’autre."],
		"mue": ["Ramure tombée", "Les fleurs n’ont pas fané. Pendant qu’il redresse la tête, le cœur ambré se voit sous le poitrail."],
		"gite": ["Lit de pétales", "Tout sent le pollen. Il inspire longuement avant de le souffler : c’est le moment d’aller sur son flanc."],
	},
	"vouivre": {
		"pas": ["Serres et poignets", "Au sol elle marche sur ses ailes, lentement, et elle déteste ça. Brisez-les pour l’y garder."],
		"tronc": ["Arbre foudroyé", "Les serres en haut, la foudre en dessous. Quand sa gorge se gonfle d’orage, rien n’est plus tendre."],
		"mue": ["Lambeau de voilure", "La lumière passe au travers. Une membrane usée cède vite : visez toujours la même aile."],
		"gite": ["Aire effondrée", "Des branches descendues des toits, de l’herbe roussie en cercle. Elle revient toujours dormir au même endroit."],
	},
	"mange_pierre": {
		"pas": ["Pattes de terrassier", "Cinq griffes en éventail et le ventre qui traîne. Quand le sol gronde, il est dessous : bougez, ne tirez pas."],
		"tronc": ["Morsure en croissant", "Il a goûté l’arbre et l’a recraché. Ses mandibules cassent aux explosifs, comme le reste de sa pierre."],
		"mue": ["Dalle de carapace", "Les balles n’y ont laissé que des étoiles. Une fissure à la bombe vaut un chargeur entier ; dessous, il y a de l’ambre."],
		"gite": ["Terre retournée", "Il a dormi le ventre au frais. Ce ventre n’a pas de pierre : on le voit quand la bête bascule."],
	},
	"porte_epave": {
		"pas": ["Pointes de crabe", "Huit pointes, et le sillon d’une coque. Il marche de côté : quand vous le croyez de profil, il vous fait face."],
		"tronc": ["Tronc pincé", "Un seul coup, des deux côtés à la fois. Derrière cette pince rien ne passe : tournez autour, ou brisez-la."],
		"mue": ["Tôle de timonerie", "Un morceau du bateau qu’il porte. Le cuivre avale les balles, pas les explosions. Dessous, il est mou comme une huître."],
		"gite": ["Souille salée", "Du sable et des algues, loin de la plage. La nuit, une vitre s’allume sur son dos : on le voit venir."],
	},
	"braisard": {
		"pas": ["Terre cuite", "Le sol a durci sous ses doigts. Quand il court, il sème des braises : jamais dans son sillage."],
		"tronc": ["Tronc charbonneux", "Il s’y est adossé pour dormir. Il sort au crépuscule ; de jour, on le surprend couché."],
		"mue": ["Plaque de laitier", "Mouillée, elle casse comme du sucre. Attendez la pluie, ou venez avec des bombes."],
		"gite": ["Cercle de cendres", "Rien n’y poussera avant le printemps. Sa chair de braise ne se découvre que sous les plaques du dos."],
	},
}

## The piece it lost: meshes of its body, the bone they hang from, how they lie, size, share buried,
## and `rest`, the place that lays them so on the ground (measured once: reading the meshes back is slow).
const SHED := {
	"broussard": {"meshes": [], "bone": "chest", "turn": Vector3(0, 40, 4), "size": 0.85, "sink": 0.0, "rest": Vector3(0, 0.16, 0), "clod": true},
	"verrelame": {"meshes": ["crystals"], "bone": "spine", "turn": Vector3(10, 30, 9), "size": 0.72, "sink": 0.14, "rest": Vector3(0.534, 0.076, 0.859)},
	"couronne": {"meshes": ["antler_l", "bloom_l"], "bone": "head", "turn": Vector3(-20, 20, 62), "size": 1.0, "sink": 0.05, "rest": Vector3(1.715, 0.694, -0.362)},
	"vouivre": {"meshes": ["vane"], "bone": "tail6", "turn": Vector3(-68, 30, 12), "size": 1.25, "sink": 0.12, "rest": Vector3(0.013, 0.265, -0.058)},
	"mange_pierre": {"meshes": ["shell_b"], "bone": "spine", "turn": Vector3(6, 25, -5), "size": 0.95, "sink": 0.30, "rest": Vector3(-0.008, -0.18, 0.146)},
	"porte_epave": {"meshes": ["shell_a"], "bone": "roof", "turn": Vector3(14, 50, 20), "size": 0.75, "sink": 0.12, "rest": Vector3(0.005, 0.757, -0.104)},
	"braisard": {"meshes": ["shell_b", "thorns_b"], "bone": "spine", "turn": Vector3(12, 15, -16), "size": 0.95, "sink": 0.14, "rest": Vector3(-0.05, -0.077, 0.428)},
}

var traces: Array = []                 # {kind, at, node, read, body}: from the farthest to the closest to the beast
var beast = null
var whose := 0                         # its instance, kept to know when it is gone
var laid := false
var tick := 0.0
var way := {}                          # the pollen in the air: {node, front, power, length, to, mats}
var fading: Array = []
var card := {}                         # what the last trace said: {title, text, count, age}
var grid: ArrayMesh
var bark: ArrayMesh
var images := {}                       # path -> Image: read aside while the hunter walks, so that laying the trail never holds a frame
var work := -1


func setup() -> void:
	kept.get_or_add("lore", {})


func lore(key: String) -> Array:
	return kept.lore.get(key, [])


func tally() -> Array:
	var had := 0
	for k in kept.lore:
		had += kept.lore[k].size()
	return [["Secrets des grandes bêtes", had, FACTS.size() * KINDS.size()]]


func gestures() -> Array:
	return [["traces", ["F"], "La bête a laissé une trace : lisez-la, son pollen vous mènera plus loin", not nearest(9.0).is_empty() and not nearest(9.0).read, traces.any(func(t): return t.read)]]


## Closest trace within `reach` of the hunter, or {}.
func nearest(reach: float) -> Dictionary:
	var best := {}
	for t in traces:
		var d: float = t.at.distance_to(game.here())
		if d < reach:
			reach = d
			best = t
	return best


## The trace the hunter should look for: the one after the closest to the beast that was read.
func next() -> int:
	var i := 0
	for k in traces.size():
		if traces[k].read:
			i = k + 1
	return i


func searching() -> bool:
	return laid and game.hunting and is_instance_valid(beast) and beast.state != "dead" and not game.spotted


func update(delta: float) -> void:
	if not card.is_empty():
		card.age += delta
		if card.age > SHOW:
			card = {}
	air(delta)
	tick -= delta
	if tick > 0.0:
		return
	tick = 0.4
	var target = game.target if game.hunting and is_instance_valid(game.target) else null
	var id: int = target.get_instance_id() if target else 0
	if id != whose:
		clear()
		beast = target
		whose = id
		if beast:
			weaken()
			if FACTS.has(beast.key) and work < 0:
				fetch()
	if beast == null or not FACTS.has(beast.key):
		return
	if not laid and work < 0 and not game.spotted and beast.state != "dead":
		var a: Vector3 = game.here()
		if Vector2(a.x - beast.global_position.x, a.z - beast.global_position.z).length() < NEAR:
			lay()
	if laid and not searching():
		hush()
	if searching() and way.has("chase") and way.to.distance_to(beast.global_position) > 14.0:
		lead(traces.size() - 1)        # it moved on: so does the pollen
	bare()
	embers()


## The trunk against which the Braisard slept still burns inside.
func embers() -> void:
	if not laid or beast.key != "braisard" or randf() > 0.28:
		return
	for t in traces:
		if t.kind == "tronc" and t.at.distance_to(game.here()) < 16.0:
			game.sfx("ember_crack", t.at + Vector3.UP * randf_range(0.4, 1.6), randf_range(-6.0, 0.0))


func weaken() -> void:
	if beast.hp == beast.max_hp and FACTS.has(beast.key) and lore(beast.key).size() == KINDS.size():
		beast.max_hp *= 1.0 - KNOWN
		beast.hp = beast.max_hp


## Lays the grass down where the closest trace is.
func bare() -> void:
	var t := nearest(130.0)
	var spot := Vector4.ZERO
	if not t.is_empty():
		spot = Vector4(t.at.x, t.at.z, {"pas": 2.0, "gite": 3.1, "tronc": 0.75, "mue": 1.25}[t.kind], 0.0)
	for m in ["grass", "lawn", "flowers", "litter"]:
		game.world.flora.materials[m].set_shader_parameter("hollow", spot)


func clear() -> void:
	for t in traces:
		t.node.queue_free()
	traces.clear()
	hush()
	laid = false
	beast = null
	whose = 0
	bare()


# ---------------------------------------------------------------- laying the trail

func lay() -> void:
	var from: Vector3 = game.ground(Vector2(game.here().x, game.here().z))
	var road: PackedVector3Array = game.world.nav.route(from, beast.global_position)
	if road.size() < 2:
		return
	laid = true
	var total := 0.0
	for i in road.size() - 1:
		total += road[i].distance_to(road[i + 1])
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([beast.key, int(road[-1].x), game.progress.day])
	var squeeze := clampf((total - 12.0) / float(GAPS[-1]), 0.0, 1.0)      # started close to it: a shorter trail
	var list := []
	for i in GAPS.size():
		var left: float = GAPS[i] * squeeze
		if left < 34.0:
			continue
		var on := along(road, total - left)
		var at := spot(on[0], on[1], {"pas": 1.9, "gite": 3.0, "tronc": 1.4, "mue": 1.8}[KINDS[i]], rng)
		if at == Vector3.INF or list.any(func(t): return t.at.distance_to(at) < 22.0):
			continue
		list.push_front({"kind": KINDS[i], "at": at, "head": on[1], "read": false})
	var who = beast
	for t in list:
		t.node = Node3D.new()
		add_child(t.node)
		t.node.global_position = t.at
		traces.append(t)
	for t in list:                     # one at a time: the hunter must not feel it
		for i in 3:
			await get_tree().process_frame
		if beast != who or not is_instance_valid(t.node):
			return
		call("make_" + t.kind, t, rng)


## [point, direction] after `d` metres on a line.
func along(road: PackedVector3Array, d: float) -> Array:
	for i in road.size() - 1:
		var step := road[i].distance_to(road[i + 1])
		if d <= step and step > 0.01:
			return [road[i].lerp(road[i + 1], maxf(d, 0.0) / step), (road[i + 1] - road[i]).normalized()]
		d -= step
	return [road[-1], (road[-1] - road[-2]).normalized()]


## A clear, rather flat place beside the way.
func spot(on: Vector3, ahead: Vector3, room: float, rng: RandomNumberGenerator) -> Vector3:
	var land = game.world.terrain
	var best := Vector3.INF
	var score := -INF
	var stems: Array[Vector3] = []         # the trunks around: x, z, radius
	game.world.stream.near(game.world.stream.trunks, Vector2(on.x, on.z), 32.0, stems)
	for i in 70:                       # close to the way first, then wider if nothing suits
		if i >= 26 and best != Vector3.INF:
			break
		var wide := 8.0 + maxf(i - 26, 0.0) * 0.25
		var p := on + Vector3(ahead.z, 0, -ahead.x) * rng.randf_range(-wide, wide) + ahead * rng.randf_range(-wide, wide)
		p.y = land.height(p.x, p.z)
		var up: Vector3 = land.normal(p.x, p.z)
		if p.y < land.WATER + 0.35 or up.y < 0.90 or game.world.flora.blocked(p.x, p.z):
			continue
		var free := not stems.any(func(e): return Vector2(e.x - p.x, e.y - p.z).length() < e.z + room)
		for k in 8:
			var q := p + Vector3.RIGHT.rotated(Vector3.UP, TAU * k / 8.0) * room
			free = free and game.world.nav.walkable(q) and absf(land.height(q.x, q.z) - p.y) < room * 0.45
		if not free:
			continue
		var s: float = up.y * 6.0 - 0.10 * p.distance_to(on) + 1.6 * game.world.flora.cover_at(p.x, p.z) + rng.randf() * 0.4
		if s > score:
			score = s
			best = p
	return best


# ---------------------------------------------------------------- the four kinds of traces

const SHEET := "res://friches/tex/pistes/%s.jpg"
const GROUND := "res://friches/tex/ground/%s.webp"
const BARK := "res://friches/tex/plants/ash_trunk.webp"


func sheet(name: String) -> Texture2D:
	return picture(SHEET % name)


func ground_image(name: String) -> Texture2D:
	return picture(GROUND % name)


func picture(path: String) -> Texture2D:
	if images.has(path):
		Model.textures[path] = ImageTexture.create_from_image(images[path])
		images.erase(path)
	return Model.texture(path)


## What this trail will need is read by another thread.
func fetch() -> void:
	var list := [BARK, SHEET % ("pas_" + beast.key), SHEET % ("tronc_" + beast.key)]
	for n in ["mud", "mud_n", "leaves", "leaves_n", "moss", "moss_n"]:
		list.append(GROUND % n)
	list = list.filter(func(path): return not Model.textures.has(path) and not images.has(path))
	var bare_trunk := bark == null
	if list.is_empty() and not bare_trunk:
		return
	work = WorkerThreadPool.add_task(func():
		var found := {}
		for path in list:
			found[path] = Pix.read(path)
		var trunk = trunk_mesh() if bare_trunk else null
		fetched.call_deferred(found, trunk))


func fetched(found: Dictionary, trunk) -> void:
	images.merge(found)
	if trunk:
		bark = trunk
	WorkerThreadPool.wait_for_task_completion(work)
	work = -1


func _exit_tree() -> void:
	if work >= 0:
		WorkerThreadPool.wait_for_task_completion(work)


func soil(t: Dictionary, span: float, options: Dictionary) -> void:
	if grid == null:
		var plane := PlaneMesh.new()
		plane.size = Vector2.ONE
		plane.subdivide_width = 118
		plane.subdivide_depth = 118
		grid = ArrayMesh.new()
		grid.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, plane.get_mesh_arrays())
	var m := ShaderMaterial.new()
	m.shader = preload("res://friches/plus/pistes/sol.gdshader")
	game.world.terrain.share(m)
	m.set_shader_parameter("span", span)
	for k in options:
		m.set_shader_parameter(k, options[k])
	var mi := MeshInstance3D.new()
	mi.mesh = grid
	mi.material_override = m
	mi.custom_aabb = AABB(Vector3(-span, -4, -span), Vector3(span * 2, 8, span * 2))
	mi.rotation.y = atan2(-t.head.x, -t.head.z)
	mi.visibility_range_end = 140.0
	t.node.add_child(mi)


func make_pas(t: Dictionary, _rng: RandomNumberGenerator) -> void:
	var tint := {"braisard": Vector3(0.55, 0.40, 0.33), "porte_epave": Vector3(0.98, 0.92, 0.80)}
	soil(t, 3.7, {"sheet": sheet("pas_" + beast.key), "soil": ground_image("mud"), "soil_n": ground_image("mud_n"), "tint": tint.get(beast.key, EARTH)})


func make_tronc(t: Dictionary, rng: RandomNumberGenerator) -> void:
	if bark == null:
		bark = trunk_mesh()
	var m := ShaderMaterial.new()
	m.shader = preload("res://friches/plus/pistes/ecorce.gdshader")
	m.set_shader_parameter("sheet", sheet("tronc_" + beast.key))
	m.set_shader_parameter("bark", picture(BARK))
	m.set_shader_parameter("moss", ground_image("moss"))
	m.set_shader_parameter("seed", rng.randf() * 9.0)
	m.set_shader_parameter("ember", 1.0 if beast.key == "braisard" else 0.0)
	m.set_shader_parameter("burnt", 1.0 if beast.key == "vouivre" else 0.0)
	var mi := MeshInstance3D.new()
	mi.mesh = bark
	mi.material_override = m
	mi.custom_aabb = AABB(Vector3(-1, -0.6, -1), Vector3(2, 4.2, 2))
	# The marks (-Z) look at the hunter who comes along the way.
	mi.basis = Basis(Vector3.UP, atan2(t.head.x, t.head.z) + rng.randf_range(-0.4, 0.4)) * Basis(Vector3.RIGHT, rng.randf_range(-0.09, 0.03)) * Basis.from_scale(Vector3.ONE * 1.12)
	t.node.add_child(mi)
	block(t.node, 0.44, 2.7)


func block(node: Node3D, radius: float, tall: float) -> void:
	var body := StaticBody3D.new()
	var shape := CollisionShape3D.new()
	shape.shape = CylinderShape3D.new()
	shape.shape.radius = radius
	shape.shape.height = tall
	shape.position.y = tall * 0.5
	body.add_child(shape)
	node.add_child(body)


## Unit trunk: UV = turn and height; UV2.x = -1 on the bark, 1 to 0 from the rim to the heart of the broken face.
func trunk_mesh() -> ArrayMesh:
	var around := 128
	var rows := 96
	var rings := [1.0, 0.94, 0.86, 0.76, 0.64, 0.5, 0.34, 0.17, 0.0]
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	var at := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var index := PackedInt32Array()
	for j in rows + 1 + rings.size():
		for i in around + 1:
			var u := float(i) / around
			var bark_row := j <= rows
			at.append(Vector3(sin((u - 0.5) * TAU), minf(j, rows) / float(rows), -cos((u - 0.5) * TAU)))
			uv.append(Vector2(u, minf(j, rows) / float(rows)))
			uv2.append(Vector2(-1.0 if bark_row else rings[j - rows - 1], 0))
			if i < around and j < rows + rings.size() and j != rows:
				var p := j * (around + 1) + i
				index.append_array([p, p + 1, p + around + 1, p + 1, p + around + 2, p + around + 1])
	a[Mesh.ARRAY_VERTEX] = at
	a[Mesh.ARRAY_NORMAL] = at
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_TEX_UV2] = uv2
	a[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return mesh


## A piece of the very body of the beast, lying where it fell.
func make_mue(t: Dictionary, rng: RandomNumberGenerator) -> void:
	var d: Dictionary = SHED[beast.key]
	var body: Model = beast.model
	var piece := Node3D.new()
	for n in d.meshes:
		var mi := MeshInstance3D.new()
		mi.mesh = body.meshes[n].mesh
		if body.meshes[n].material_override:
			mi.material_override = body.meshes[n].material_override.duplicate()    # what it suffers must not show here
		mi.position = -body.origin[body.bones[d.bone]]
		piece.add_child(mi)
	for old: MultiMeshInstance3D in body.holds.get(d.bone, []):
		var plants := MultiMeshInstance3D.new()
		plants.multimesh = old.multimesh
		plants.material_override = old.material_override
		piece.add_child(plants)
	var yaw := Basis(Vector3.UP, rng.randf() * TAU)
	piece.transform = Transform3D(yaw * Basis.from_euler(d.turn * PI / 180.0) * Basis.from_scale(Vector3.ONE * float(d.size)), yaw * d.rest)
	t.node.add_child(piece)
	if d.has("clod"):
		soil(t, 2.6, {"nest": 2.0, "soil": ground_image("moss"), "soil_n": ground_image("moss_n"), "tint": Vector3(0.72, 0.86, 0.50)})
	else:
		soil(t, 3.4, {"sheet": sheet("pas_" + beast.key), "soil": ground_image("mud"), "soil_n": ground_image("mud_n"), "tint": EARTH})


## The bowl where it slept: branches laid round it, the litter pressed flat.
func make_gite(t: Dictionary, rng: RandomNumberGenerator) -> void:
	var ash: bool = beast.key == "braisard"
	soil(t, 6.4, {"nest": 1.0, "soil": ground_image("mud" if ash else "leaves"), "soil_n": ground_image("leaves_n"), "tile": 0.5,
		"tint": Vector3(0.36, 0.35, 0.36) if ash else (Vector3(0.78, 0.92, 0.55) if beast.key == "broussard" else Vector3.ONE)})
	var flora = game.world.flora
	var wood: ShaderMaterial = flora.bark("branch", {"bend": 0.0, "detail_amount": 0.0, "mossy": 0.2, "tint": Vector3(0.16, 0.15, 0.15) if ash else Vector3(1.25, 1.12, 0.95)})
	for kind in 3:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = flora.meshes["branch%d_0" % kind]
		mm.instance_count = 34
		for i in mm.instance_count:
			var a := rng.randf() * TAU
			var r := rng.randf_range(1.75, 2.55)
			var p: Vector3 = t.at + Vector3(cos(a) * r, 0, sin(a) * r)
			var h := 0.34 * exp(-pow((r / 3.2 - 0.66) / 0.17, 2.0))
			p.y = game.world.terrain.height(p.x, p.z) + h + rng.randf_range(-0.02, 0.16)
			var lie := Basis(Vector3.UP, -a + rng.randf_range(-0.55, 0.55)) * Basis(Vector3.RIGHT, rng.randf_range(-0.28, 0.28)) * Basis(Vector3.BACK, rng.randf() * TAU)
			mm.set_instance_transform(i, Transform3D(lie * Basis.from_scale(Vector3.ONE * rng.randf_range(0.75, 1.25)), p - t.at))
		var node := MultiMeshInstance3D.new()
		node.multimesh = mm
		node.material_override = wood
		node.visibility_range_end = 90.0
		t.node.add_child(node)


# ---------------------------------------------------------------- reading

func prompts() -> Array:
	var t := nearest(3.6)
	if t.is_empty() or t.read or not is_instance_valid(beast):
		return []
	return [[t.at + Vector3.UP * (1.2 if t.kind == "tronc" else 0.3), 3.8, 0.1, "Lire la trace", read.bind(t)]]


func read(t: Dictionary) -> void:
	var who = beast
	game.sfx("trace_read", t.at)
	game.begin_busy("gather", 0.7, func():
		if beast != who or not is_instance_valid(beast) or t.read:
			return
		t.read = true
		var key: String = beast.key
		var known: Array = lore(key)
		var fresh: bool = not t.kind in known
		if fresh:
			known.append(t.kind)
			kept.lore[key] = known
			game.progress.shards += PAY
			if known.size() == KINDS.size():
				weaken()
				game.hud.show_banner("%s n’a plus de secret" % game.species_name(int(beast.species.id)), "Vous savez où frapper : ses forces baissent d’un dixième", "warn")
				game.sfx("vista")
			game.progress.save()
		var fact: Array = FACTS[key][t.kind]
		card = {"title": fact[0], "text": fact[1], "key": key, "kind": t.kind, "fresh": fresh, "age": 0.0}
		game.sfx("trace_note", t.at)
		if searching():
			lead(traces.find(t)))


## Wakes the pollen from trace `i` to the next one, or to the beast after the last.
func lead(i: int) -> void:
	var last := i >= traces.size() - 1
	var to: Vector3 = beast.global_position if last else traces[i + 1].at
	var from: Vector3 = traces[i].at if i >= 0 else game.ground(Vector2(game.here().x, game.here().z))
	var road: PackedVector3Array = game.world.nav.route(from, to)
	if road.size() < 2:
		road = PackedVector3Array([from, to])
	road[0] = from
	road[-1] = to
	hush()
	way = pollen(road, last)
	way.to = to
	if last:
		way.chase = true
	game.sfx("pollen_rise", from + Vector3.UP)


func hush() -> void:
	if not way.is_empty():
		fading.append(way)
		way = {}


## Grains and haze along a road, a metre above the ground.
func pollen(road: PackedVector3Array, chase: bool) -> Dictionary:
	var curve := Curve3D.new()
	var left := 85.0
	for i in road.size():
		var p := road[i]
		if i > 0:
			var step := road[i - 1].distance_to(p)
			if step > left:
				p = road[i - 1].lerp(p, left / step)
			left -= step
		var before := road[maxi(i - 1, 0)]
		var after := road[mini(i + 1, road.size() - 1)]
		var bend := (after - before).limit_length(6.0) * 0.22
		curve.add_point(p, -bend, bend)
		if left <= 0.0:
			break
	var length := curve.get_baked_length()
	var node := Node3D.new()
	add_child(node)
	var land = game.world.terrain
	var lift := func(d: float) -> Vector3:
		var p := curve.sample_baked(d, true)
		return Vector3(p.x, maxf(land.height(p.x, p.z), land.WATER) + 1.05 + 0.30 * sin(d * 0.21) + 0.4 * smoothstep(length - 3.0, length, d) * float(not chase), p.z)
	var rng := RandomNumberGenerator.new()
	rng.seed = int(length * 10.0)
	var count := int(length * 36.0)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	var card_ := QuadMesh.new()
	card_.size = Vector2(2, 2)
	mm.mesh = card_
	mm.instance_count = count
	for i in count:
		var s := (i + rng.randf()) / count
		var spread := 0.16 + 0.75 * pow(rng.randf(), 2.0)
		var p: Vector3 = lift.call(s * length) + Vector3(rng.randfn(0, 0.6), rng.randfn(0, 0.45), rng.randfn(0, 0.6)) * spread
		mm.set_instance_transform(i, Transform3D(Basis(), p))
		mm.set_instance_custom_data(i, Color(s, rng.randf(), rng.randf(), rng.randf()))
	var grains := MultiMeshInstance3D.new()
	grains.multimesh = mm
	var strip := ArrayMesh.new()
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	var at := PackedVector3Array()
	var dir := PackedVector3Array()
	var uv := PackedVector2Array()
	var index := PackedInt32Array()
	var steps := maxi(4, int(length / 0.8))
	for i in steps + 1:
		var d := length * i / steps
		var p: Vector3 = lift.call(d)
		var q: Vector3 = lift.call(minf(d + 0.4, length)) - lift.call(maxf(d - 0.4, 0.0))
		for side in 5:
			at.append(p)
			dir.append(q.normalized())
			uv.append(Vector2(side / 4.0, float(i) / steps))
			if i < steps and side < 4:
				var k := i * 5 + side
				index.append_array([k, k + 1, k + 5, k + 1, k + 6, k + 5])
	a[Mesh.ARRAY_VERTEX] = at
	a[Mesh.ARRAY_NORMAL] = dir
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = index
	strip.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var haze := MeshInstance3D.new()
	haze.mesh = strip
	haze.extra_cull_margin = 3.0
	var mats := []
	for e in [[grains, "pollen"], [haze, "voile"]]:
		var m := ShaderMaterial.new()
		m.shader = load("res://friches/plus/pistes/%s.gdshader" % e[1])
		m.set_shader_parameter("length_m", length)
		e[0].material_override = m
		e[0].cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		e[0].gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		node.add_child(e[0])
		mats.append(m)
	return {"node": node, "front": 0.0, "power": 1.0, "length": length, "mats": mats}


func air(delta: float) -> void:
	var dark: float = game.world.light.night
	if not way.is_empty():
		way.front = minf(way.front + delta * 17.0 / way.length, 1.08)
		for m in way.mats:
			m.set_shader_parameter("front", way.front)
			m.set_shader_parameter("dark", dark)
	for i in range(fading.size() - 1, -1, -1):
		var w: Dictionary = fading[i]
		w.power -= delta * 0.7
		for m in w.mats:
			m.set_shader_parameter("power", maxf(w.power, 0.0))
		if w.power <= 0.0:
			w.node.queue_free()
			fading.remove_at(i)


# ---------------------------------------------------------------- display

## The mark of a claw, four strokes.
func claw(hud, at: Vector2, size: float, color: Color) -> void:
	for i in 3:
		var x := (i - 1) * size * 0.42
		var top := at + Vector2(x + size * 0.16, -size * (0.62 - 0.10 * absf(i - 1)))
		var foot := at + Vector2(x - size * 0.14, size * (0.62 - 0.16 * absf(i - 1)))
		var mid := (top + foot) * 0.5 + Vector2(size * 0.10, 0)
		hud.draw_colored_polygon(PackedVector2Array([top, mid + Vector2(size * 0.085, 0), foot, mid - Vector2(size * 0.085, 0)]), color)


func draw(hud) -> void:
	if searching() and next() < traces.size():
		var t: Dictionary = traces[next()]
		var d: float = game.here().distance_to(t.at)
		if d < 150.0 and d > 3.0:
			hud.compass_marker(t.at, Color("ffc24a"), "trace", hud.metres(d) if d > 12.0 else "")
	if card.is_empty():
		return
	var k: float = smoothstep(0.0, 0.35, card.age) * (1.0 - smoothstep(SHOW - 0.6, SHOW, card.age))
	var r := Rect2(-380 + 420 * k, 236, 352, 158)
	hud.draw_set_transform(r.position, -0.012)
	var page := Rect2(Vector2.ZERO, r.size)
	hud.draw_rect(Rect2(Vector2(4, 6), r.size), Color(0, 0, 0, 0.30))
	hud.draw_rect(page, hud.PAPER.lightened(0.30))
	hud.draw_rect(page.grow(-7), Color(hud.PEN, 0.16), false, 1.0)
	claw(hud, Vector2(33, 34), 20.0, hud.RUST)
	hud.text(card.title, Vector2(58, 33), 20, hud.PEN, hud.serif)
	var known: int = lore(card.key).size()
	hud.text("%s  ·  secret %d sur %d%s" % [game.species_table[int(beast.species.id)].name if is_instance_valid(beast) else "", known, KINDS.size(), "   +%d éclats" % PAY if card.fresh else ""], Vector2(58, 50), 11, hud.RUST, hud.bold)
	hud.draw_multiline_string(hud.serif, Vector2(22, 76), card.text, HORIZONTAL_ALIGNMENT_LEFT, 312, 15, 5, hud.PEN)
	hud.draw_set_transform(Vector2.ZERO, 0.0)
