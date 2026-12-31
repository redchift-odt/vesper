extends RefCounted
## Exploration layer of Les Friches: things to gather, keepsakes telling how the city was left,
## lookouts marked by a cairn and a pennant, and small lights growing in damp corners. Models
## come from outputs/Blender/friches/finds.py; keepsakes and lookouts are set by hand, each in
## its own little scene, and world_check.gd proves that a hunter can walk or climb to them.

const KINDS := {
	"herb": {"item": "herbe_soin", "count": 18, "model": "herbe"},
	"mushroom": {"item": "champignon_bleu", "count": 14, "model": "champignon"},
	"copper": {"item": "cuivre_rouille", "count": 12, "model": "cuivre"},
	"crystal": {"item": "cristal_eau", "count": 12, "model": "cristal"},
	"honey": {"item": "miel_sauvage", "count": 9, "model": "ruche"},
}

# [x, highest y, z, degrees, objects around, title, text]. Objects: [name, x, z, degrees, height].
const KEEPSAKES := [
	[59.72, 0.6, 9.49, 128.0, [],
		"Carnet de l’éclusier", "14 mars. L’eau a passé la troisième marche du quai. On me dit que les vannes tiendront. Je les ai graissées quand même, par habitude, et parce qu’il faut bien faire quelque chose de ses mains."],
	[5.3, 1.6, 64.3, 170.0, [["caisse_b", 0.0, 0.0, 90.0, 0.0], ["valise", 0.95, 0.35, 20.0, 0.0]],
		"Ordre d’évacuation", "Quartiers bas : départ ce soir, un bagage par personne. Les trains partent du Viaduc jusqu’à nouvel ordre. — Au dos, une autre écriture : « On a laissé les valises. On a pris le chien. »"],
	[1.0, 1.9, -1.0, 15.0, [],
		"Ardoise de la marchande", "Poireaux, pommes, pain de la veille. — Dessous, à la craie plus fine : « Servez-vous. Laissez la clé sous la caisse quand vous partirez les derniers. »"],
	[40.6, 25.4, -9.4, 200.0, [["tonneau", 0.0, 0.0, 0.0, 0.0], ["chaise", -0.9, 0.7, 130.0, 0.0], ["seau", 0.9, 0.4, 0.0, 0.0], ["panier", 1.0, -0.5, 60.0, 0.0], ["caisse_b", -0.4, -1.3, 85.0, 0.0]],
		"Cahier du jardinier des toits", "Les tomates prennent bien au huitième. Le lierre aussi, trop bien : il monte d’un étage par saison. Cet automne il frappera à ma porte, et je crois que je lui ouvrirai."],
	[-84.0, 7.0, -55.5, 100.0, [["caisse_a", 0.0, 0.0, 80.0, 0.0], ["valise", -0.8, 0.5, 110.0, 0.0], ["chaise", 1.3, 0.6, 250.0, 0.0]],
		"Dessin d’enfant", "Trois tours, un soleil, et des poissons qui nagent entre les fenêtres. — Au dos, au crayon : « Quand l’eau sera partie, on reviendra jouer dans la cour. »"],
	[-9.2, 14.0, -38.0, 60.0, [["tablette", 0.0, 0.0, 90.0, 0.0], ["chaise", -0.85, 0.2, 80.0, 0.0], ["chaise", 0.95, 0.1, 265.0, 0.0], ["lanterne", 0.1, 0.32, 0.0, 0.53], ["valise", 0.5, 1.4, 20.0, 0.0]],
		"Carte jamais postée", "Ma Lise, la voiture a calé au dernier niveau et nous avons dormi là-haut, sous les étoiles. De ma vie je n’avais entendu la ville se taire. C’était presque doux."],
	[38.0, 1.4, 39.0, 250.0, [["buffet", 0.0, 0.0, 90.0, 0.0], ["fauteuil", -1.6, 1.2, 140.0, 0.0], ["valise", -0.9, -0.9, 20.0, 0.0]],
		"Registre de l’Hôtel des Bains", "Chambre 12 : M. et Mme Delorme, deux nuits. Chambre 14 : un voyageur sans nom, paie d’avance, demande la vue sur les tours. — Dernière ligne, d’une encre pâle : « Complet. De roseaux. »"],
	[-40.5, 16.0, -102.4, 12.0, [["caisse_b", 0.0, 0.0, 20.0, 0.0], ["lit_camp", -2.4, 1.0, 90.0, 0.0], ["poele", 1.5, 0.9, 200.0, 0.0], ["tabouret", 0.4, -1.1, 0.0, 0.0], ["bidon", 2.2, 0.2, 40.0, 0.0], ["lanterne", 0.0, 0.42, 0.0, 0.46]],
		"Journal du dernier gardien", "Plus de train depuis neuf ans. J’allume encore la lanterne à l’heure du 21 h 10. En bas, les bêtes lèvent la tête, puis se remettent à brouter."],
]
# Engraved plates: [from, towards, title, text]; the plate is screwed where the ray meets a wall.
const PLATES := [
	[Vector3(10.0, 2.1, -90.0), Vector3(10.0, 2.1, -100.0),
		"Plaque du Viaduc", "Viaduc des Écluses. Quinze arches, sept ans de travaux, quatre hommes perdus. Que ce pont porte nos enfants plus loin que nous."],
	[Vector3(79.0, -0.1, -3.6), Vector3(75.0, -0.5, -7.5),
		"Trait de crue", "Gravé dans la pierre : « Ici l’eau est montée. Ici nous l’avons regardée redescendre. » Un troisième trait, plus haut, ne porte pas de date."],
]
# Lookouts: [x, highest y, z, name, what the eye falls on].
const LOOKOUTS := [
	[36.6, 25.0, -12.6, "Terrasse du jardinier", Vector3(6, 4, -70)],
	[-14.5, 15.0, -96.75, "Tablier du Viaduc", Vector3(4, 6, 20)],
	[86.0, 27.0, 35.6, "Phare du Bassin", Vector3(98, 2, -20)],
	[-86.6, 40.6, -7.5, "Toit de la Cour des Tours", Vector3(-88, 12, -52)],
	[-94.0, 7.0, -55.5, "Passerelle de la Cour", Vector3(-46, 20, -36)],
]

var world
var terrain
var flora
var ruins
var props
var rng := RandomNumberGenerator.new()
var slots: Array = []       # the model of each gather node, same order as world.gather_nodes
var glow_mat: ShaderMaterial
var lights: Array[OmniLight3D] = []


func setup(owner) -> void:
	world = owner
	terrain = owner.terrain
	flora = owner.flora
	ruins = owner.ruins
	props = ruins.props
	rng.seed = 4242
	glow_mat = world.shader("glow")
	glow_mat.set_shader_parameter("weather", ruins.masonry.get_shader_parameter("weather"))
	# The trees are planted: drop the marks that kept the views clear (street.gd).
	flora.trees.assign(flora.trees.filter(func(t: Vector3) -> bool: return t.z > 0.0))


func build(quality: int) -> void:
	ruins.settle_shapes()
	place_gather()
	place_relics()
	place_vistas()
	place_growths(quality)


# ---------------------------------------------------------------- helpers

func mesh_for(name: String) -> ArrayMesh:
	var m: ArrayMesh = ruins.model(name)
	for s in m.get_surface_count():
		var kind := m.surface_get_name(s)
		m.surface_set_material(s, glow_mat if kind == "glow" else world.camp.skins.get(kind, ruins.masonry))
	return m


## One node per object: each fades out on its own beyond `reach` metres.
func instances(name: String, xforms: Array, shadow := false, reach := 75.0) -> Array:
	var mesh := mesh_for(name)
	return xforms.map(func(f: Transform3D) -> MeshInstance3D:
		var node := MeshInstance3D.new()
		node.name = "explore_" + name
		node.mesh = mesh
		node.transform = f
		node.visibility_range_end = reach
		node.visibility_range_end_margin = reach * 0.12
		node.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		world.add_child(node)
		return node)


func ground(x: float, z: float) -> Vector3:
	return Vector3(x, terrain.height(x, z), z)


## The first floor met below a point.
func rest(x: float, y: float, z: float) -> Vector3:
	var h: Dictionary = ruins.hit(Vector3(x, y, z), Vector3(x, y - 40.0, z))
	return h.position if not h.is_empty() else ground(x, z)


func open_spot(x: float, z: float) -> bool:
	return not flora.blocked(x, z) and terrain.height(x, z) > terrain.WATER + 0.3 and Vector2(x, z).distance_to(terrain.CAMP) > 26.0


## Free ground: nothing overhead closer than 2.2 m, no stone in the way.
func bare(x: float, z: float) -> bool:
	return rest(x, terrain.height(x, z) + 2.2, z).y < terrain.height(x, z) + 0.12


## Away from the curtains of ivy that can be climbed: things would drown in the leaves.
func no_ivy(p: Vector3) -> bool:
	for w in ruins.climb_walls:
		var d: Vector3 = p - w.center
		if absf(d.dot(w.normal)) < 1.4 and absf(d.dot(w.side)) < w.half_w + 3.0:
			return false
	return true


func upright(p: Vector3, s := 1.0) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * s), p)


func apart(list: Array, p: Vector3, gap: float) -> bool:
	for t: Transform3D in list:
		if t.origin.distance_to(p) < gap:
			return false
	return true


func light(p: Vector3, color: Color, energy: float, reach: float) -> void:
	var l := OmniLight3D.new()
	l.light_color = color
	l.light_energy = energy
	l.omni_range = reach
	l.omni_attenuation = 1.6
	l.position = p
	l.distance_fade_enabled = true
	l.distance_fade_begin = 40.0
	l.distance_fade_length = 12.0
	world.add_child(l)
	lights.append(l)


# ---------------------------------------------------------------- gathering

## A spot `off` metres in front of one of the walls of a house; `shaded` = north and east sides.
func beside_wall(shaded: bool, off: float) -> Vector2:
	var r: Rect2 = ruins.footprints[rng.randi() % ruins.CITY.size()]
	if rng.randf() < 0.5:
		return Vector2(r.end.x + off if shaded else r.position.x - off, rng.randf_range(r.position.y, r.end.y))
	return Vector2(rng.randf_range(r.position.x, r.end.x), r.position.y - off if shaded else r.end.y + off)


func place_gather() -> void:
	var spots := {}
	for kind in KINDS:
		spots[kind] = []
	var tries := 0
	# Sage: meadows off the streets, where the grass is tall.
	while spots.herb.size() < KINDS.herb.count and tries < 4000:
		tries += 1
		var x := rng.randf_range(-130, 130)
		var z := rng.randf_range(-130, 120)
		if open_spot(x, z) and terrain.street(x, z) < 0.3 and terrain.wildness(x, z) > 0.42 and bare(x, z) and apart(spots.herb, ground(x, z), 14.0):
			spots.herb.append(upright(ground(x, z), rng.randf_range(0.95, 1.25)))
	# Mushrooms: in the shade of the viaduct, then at the foot of the north and east walls.
	tries = 0
	while spots.mushroom.size() < KINDS.mushroom.count and tries < 1500:
		tries += 1
		var p := beside_wall(true, rng.randf_range(0.8, 1.6))
		if tries < 60 and spots.mushroom.size() < 5:
			p = Vector2(rng.randf_range(-130, 130), -100.0 + rng.randf_range(-3.6, 3.6))
		if open_spot(p.x, p.y) and bare(p.x, p.y) and no_ivy(ground(p.x, p.y)) and apart(spots.mushroom, ground(p.x, p.y), 12.0):
			spots.mushroom.append(upright(ground(p.x, p.y), rng.randf_range(0.9, 1.2)))
	# Copper: what fell from the roofs and the walls, at the foot of the south and west sides.
	tries = 0
	while spots.copper.size() < KINDS.copper.count and tries < 1500:
		tries += 1
		var p := beside_wall(false, rng.randf_range(0.6, 1.1))
		if open_spot(p.x, p.y) and bare(p.x, p.y) and no_ivy(ground(p.x, p.y)) and apart(spots.copper, ground(p.x, p.y), 14.0):
			spots.copper.append(upright(ground(p.x, p.y) + Vector3(0, 0.02, 0)))
	# Crystals: on the banks and in the shallows of the basin.
	tries = 0
	while spots.crystal.size() < KINDS.crystal.count and tries < 3000:
		tries += 1
		var q: Vector2 = terrain.LAKE + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(18.0, 50.0)
		var h: float = terrain.height(q.x, q.y)
		if h > terrain.WATER - 0.35 and h < terrain.WATER + 0.4 and not flora.blocked(q.x, q.y) and bare(q.x, q.y) and apart(spots.crystal, ground(q.x, q.y), 9.0):
			spots.crystal.append(upright(ground(q.x, q.y), rng.randf_range(0.9, 1.3)))
	# Honey: combs hanging from a low bough, within reach of the hand.
	var order := range(flora.trees.size())
	for i in range(order.size() - 1, 0, -1):
		var j := rng.randi() % (i + 1)
		var keep: int = order[i]
		order[i] = order[j]
		order[j] = keep
	for i in order:
		if spots.honey.size() >= KINDS.honey.count:
			break
		var t: Vector3 = flora.trees[i]
		if Vector2(t.x, t.y).distance_to(terrain.CAMP) < 26.0 or t.z < 1.05 or t.z > 2.0 or maxf(absf(t.x), absf(t.y)) > 135.0:
			continue
		var a := rng.randf() * TAU
		var out := Vector3(cos(a), 0, -sin(a))
		var p := ground(t.x, t.y) + out * (maxf(0.25, t.z - 0.8) + 0.45) + Vector3(0, 1.75, 0)
		if apart(spots.honey, p, 25.0) and terrain.height(p.x, p.z) > terrain.WATER + 0.3:
			spots.honey.append(Transform3D(Basis(Vector3.UP, a), p))
	for kind in KINDS:
		slots.append_array(instances(KINDS[kind].model, spots[kind], kind in ["honey", "copper", "crystal"], 65.0))
		for f: Transform3D in spots[kind]:
			world.gather_nodes.append({"kind": kind, "item": KINDS[kind].item, "at": f.origin, "ready": true})


func harvest(i: int) -> void:
	show_node(i, false)


func regrow(i: int) -> void:
	show_node(i, true)


func show_node(i: int, ready: bool) -> void:
	if i >= 0 and i < slots.size():
		slots[i].visible = ready
		world.gather_nodes[i].ready = ready


# ---------------------------------------------------------------- keepsakes and lookouts

func relic(at: Vector3, title: String, text: String) -> void:
	world.relics.append({"id": "relic_%02d" % world.relics.size(), "at": at, "title": title, "text": text})


func place_relics() -> void:
	var books := []
	for k in KEEPSAKES:
		var foot := rest(k[0], k[1], k[2])
		var f := Transform3D(Basis(Vector3.UP, deg_to_rad(k[3])), foot)
		var top := 0.0
		for o in k[4]:
			var here := f * Transform3D(Basis(Vector3.UP, deg_to_rad(o[3])), Vector3(o[1], o[4], o[2]))
			props.put(world, o[0], here, 0.9 if o[0] in ["caisse_a", "caisse_b", "tonneau", "tablette", "buffet", "fauteuil", "lit_camp", "poele"] else 0.0, 70.0)
			if o[1] == 0.0 and o[2] == 0.0:
				top = props.box(o[0]).end.y
		var book := f * Transform3D(Basis(), Vector3(0, top + 0.005, 0))
		books.append(book)
		relic(book.origin, k[5], k[6])
		light(book * Vector3(0.2, 0.25, -0.05), Color(0.62, 1.0, 0.80), 0.22, 2.2)
	# On the lookout of the camp, by the lantern: the first one, and the most useful.
	var deck: Vector3 = world.vistas[0].at
	var page := Transform3D(Basis(Vector3.UP, 0.4), deck + Vector3(-0.55, 0.01, -0.45))
	books.append(page)
	relic(page.origin, "Traité de chasse, page 12", "Le Broussard ne voit pas plus loin que sa mousse. Approche face au vent, vise le flanc, et ne reste jamais entre lui et l’eau. Remercie-le ensuite : il était là avant toi.")
	light(page * Vector3(0.2, 0.25, -0.05), Color(0.62, 1.0, 0.80), 0.2, 2.0)
	instances("relique", books, true, 60.0)
	var plates := []
	for p in PLATES:
		var h: Dictionary = ruins.hit(p[0], p[1])
		if h.is_empty():
			continue
		var n := Vector3(h.normal.x, 0, h.normal.z).normalized()
		plates.append(Transform3D(Basis(Vector3.UP, atan2(n.x, n.z)), h.position + n * 0.012))
		relic(h.position + n * 0.05, p[2], p[3])
	instances("plaque", plates, false, 60.0)


func place_vistas() -> void:
	var marks := []
	for v in LOOKOUTS:
		var at := rest(v[0], v[1], v[2])
		world.vistas.append({"at": at, "name": v[3]})
		# The cairn stands behind the shoulder of whoever looks at the view.
		var away := Vector3(at.x - v[4].x, 0, at.z - v[4].z).normalized()
		var side := away.cross(Vector3.UP)
		for step: Vector3 in [away * 1.4 + side * 1.0, away * 1.4 - side * 1.0, side * 1.8, -side * 1.8, away * 1.0]:
			var q := at + step
			var foot := rest(q.x, at.y + 1.0, q.z)
			if absf(foot.y - at.y) < 0.4:
				marks.append(Transform3D(Basis(Vector3.UP, rng.randf_range(-0.6, 0.6)), foot))
				break
	# The end of the pontoon, facing the clock tower.
	var end: Vector3 = ruins.street.pier_end
	world.vistas.append({"at": end, "name": "Bout du ponton"})
	instances("jalon", marks, true, 220.0)


## Small lights in the shade: under the viaduct, at the foot of walls that never see the sun.
func place_growths(quality: int) -> void:
	var xforms := []
	var lit := []
	var tries := 0
	while xforms.size() < 44 and tries < 900:
		tries += 1
		var p := beside_wall(true, rng.randf_range(0.3, 0.9))
		if tries < 40:
			p = Vector2(rng.randf_range(-140, 140), -100.0 + rng.randf_range(-4.5, 4.5))
		if not open_spot(p.x, p.y) or not bare(p.x, p.y):
			continue
		var g := ground(p.x, p.y)
		xforms.append(upright(g, rng.randf_range(0.8, 1.5)))
		if xforms.size() % 3 == 0:
			lit.append(g)
	instances("lueur", xforms, false, 45.0)
	for p: Vector3 in lit.slice(0, [4, 10, 14][quality]):
		light(p + Vector3(0, 0.4, 0), Color(0.45, 0.95, 0.80), 0.32, 2.6)
