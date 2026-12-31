extends "res://friches/sites/site.gd"
## Le Refuge, the village of the hunters, built along its canal with pieces of the dead city. Ten houses
## on two quays, three bridges, a clock tower over the water, a mill wheel, a market, an orangery and a tea
## house. The models are made by outputs/Blender/friches/village_*.py and set down once and for all by
## village_plan.py (plan.json, pose.bin); this script brings them in, a few milliseconds at a time, and
## runs what moves: wheel, clock, boats, lanterns, fires, smoke, and the owls (refuge/people.gd).

const FOLDER := "res://friches/models/village/"
const Look := preload("res://friches/sites/refuge/look.gd")
const Lamps := preload("res://friches/sites/refuge/lamps.gd")
const People := preload("res://friches/sites/refuge/people.gd")
const LAYER := 1 << 10             # drawn on its own layer, see lamps.gd
const FACES := 4500                # collision triangles are handed over in small parcels (vertices)
const RELICS := [                  # id, title, text; where they lie: marks "relique"
	["refuge_registre", "Registre de la première barque", "Onze passagers, une horloge, quatre poules, un vitrail emballé dans des rideaux de théâtre. Destination : « là où l’eau tourne ». Signature illisible, mais une plume est restée collée."],
	["refuge_boussole", "Boussole du dernier tramway", "Taillée dans une roue de la ligne 7. Elle n’indique pas le nord, elle indique l’arrêt le plus proche. Elle ne s’est encore jamais trompée ; il n’y a plus qu’un arrêt."],
	["refuge_partition", "Partition trempée", "Berceuse pour quatre lanternes et une rivière. En marge, au crayon : « ralentir quand les enfants dorment, reprendre quand ils font semblant »."],
]
## Trees (x, z, size) and bushes behind the houses and along the banks, from the centre of the village.
const TREES := [[-52.0, 6.0, 0.9], [-57.0, -8.0, 0.75], [-30.0, -46.0, 0.8], [-52.0, -46.0, 0.95], [-29.0, -62.0, 0.7], [-54.0, -66.0, 1.0], [-42.0, 38.0, 0.9], [-36.0, 52.0, 0.8], [-48.0, 26.0, 0.7],
	[14.0, -30.0, 0.8], [12.5, -48.0, 0.95], [38.0, -24.0, 0.9], [15.0, 2.5, 0.7], [40.0, 34.0, 0.95], [21.0, 45.0, 0.85], [15.0, 57.0, 0.75], [-19.0, 62.0, 0.8], [44.0, -2.0, 0.8], [6.0, -62.0, 0.9], [-7.0, -78.0, 0.8]]
const BUSHES := [[-33.0, -45.0, 1.0], [-36.5, 34.0, 1.1], [-33.0, 20.0, 0.9], [-40.0, 14.0, 1.0], [-36.0, 7.0, 0.9], [-31.0, 46.0, 1.0], [-28.0, 55.0, 0.9], [13.0, -15.0, 1.0], [11.5, -24.0, 0.9], [12.0, 32.0, 1.0],
	[16.0, 38.0, 0.9], [13.5, 50.0, 1.1], [-49.0, -52.0, 1.0], [-33.0, -66.0, 1.1], [-48.0, -70.0, 0.9], [8.0, -52.0, 1.0], [-2.0, -66.0, 1.1], [3.0, 62.0, 1.0], [-22.0, 73.0, 1.0], [37.0, 10.0, 0.9]]
const WEAPONS := ["Field0", "Field1", "Field2", "Field5", "Field6", "Field7"]

var people: Array = []             # {name, role, at, lines, node, ...}: who can be spoken to
var title_view := {}               # {eye, target} for the title screen
var doc := {}
var shift := Vector3.ZERO          # origin of the village axes
var axis := PackedVector2Array()   # middle of the canal, world: (x, z)
var look
var lights
var crowd
var night := 0.0
var lit := 0.0                     # lanterns
var wheel: Node3D
var hands: Array = []              # [hour hand, minute hand] of the four dials
var boats: Array = []
var fires: Array = []              # {light, power}
var sparks: MultiMeshInstance3D    # burst of a hammer blow
var spark_age := 1.0
var gleam: MultiMeshInstance3D     # lanterns mirrored in the canal
var rack_jobs: Array = []
var since_clock := 9.0
var garden_dice := 0
var flicker := FastNoiseLite.new()


# ---------------------------------------------------------------- lay out

func plan() -> void:
	shift = Vector3(place.at.x, 0, place.at.y)
	var text := FileAccess.get_file_as_string(FOLDER + "plan.json")
	if text == "":
		push_error("refuge : plan.json absent")
		return
	doc = JSON.parse_string(text)
	for a in doc.axis:
		axis.append(Vector2(a[0] + shift.x, a[1] + shift.z))
	for f in doc.footprints:
		var turn := Transform2D(-f[2], Vector2(f[0] + shift.x, f[1] + shift.z))
		var r := Rect2(-f[3] * 0.5, f[5] - f[4] * 0.5, f[3], f[4])
		footprints.append(turn * r)
	for r in doc.paving:
		footprints.append(Rect2(r[0] + shift.x, r[1] + shift.z, r[2], r[3]))
	for i in range(0, axis.size(), 2):
		clearings.append([Vector3(axis[i].x, axis[i].y, 15.0), 0.9])
	for c in [[-36.0, -10.0, 17.0], [-51.0, -24.0, 9.0], [-41.0, -59.0, 12.0], [-41.0, -42.0, 5.0], [-41.0, -31.0, 5.0], [29.0, 21.0, 12.0], [26.0, -37.0, 11.0], [40.0, 7.0, 7.0], [-40.0, 20.0, 9.0], [-8.0, 66.0, 8.0], [-26.0, 28.0, 6.0], [-36.0, 24.0, 6.0]]:
		clearings.append([Vector3(c[0] + shift.x, c[1] + shift.z, c[2]), 0.9])
	for key in ["board", "forge", "chest", "rack", "tent", "kitchen", "herbs", "maps", "library", "fire"]:
		var m := mark(key)
		if not m.is_empty():
			spots[key] = m.at + Vector3(0, 0.03, 0)
	# The first look: from the crown of the Pont des Lanternes, up the canal to the clock tower.
	var c := on_axis(436.6)
	spots.spawn = Vector3(c.x - 0.1, 2.24, 436.6)
	var ahead := Vector2(shift.x - 10.5, 377.0) - Vector2(spots.spawn.x, spots.spawn.z)
	spots.spawn_yaw = atan2(-ahead.x, -ahead.y)
	var t := on_axis(467.6)
	title_view = {"eye": Vector3(t.x + 0.9, 3.7, 467.6), "target": Vector3(shift.x - 11.2, 5.9, 400.0)}
	for a in doc.anchors:
		anchors.append(vec(a))
	for w in doc.climb:
		climb_walls.append({"center": vec(w.p), "normal": People.vec(w.n), "side": People.vec(w.x), "half_w": w.w, "half_h": w.h})
	vistas.append({"at": mark("vue_beffroi").get("at", shift), "name": "Le beffroi du Refuge"})
	vistas.append({"at": mark("vue_poste").get("at", shift), "name": "La volière de la Poste des cimes"})
	for m in marks_of("relique"):
		var r: Array = RELICS[int(m.i)]
		relics.append({"id": r[0], "at": m.at, "title": r[1], "text": r[2]})
	for m in marks_of("jardin"):
		for q in [[-4.5, 3.0], [3.8, 6.0], [-3.2, 9.0]]:
			gather.append({"kind": "herb", "item": "herbe_soin", "at": ground_at(m.at.x + q[0], m.at.z + q[1])})
	var bench := mark("lavoir")
	if not bench.is_empty():
		gather.append({"kind": "mushroom", "item": "champignon_bleu", "at": ground_at(bench.at.x + 3.4, bench.at.z + 3.6)})
		gather.append({"kind": "mushroom", "item": "champignon_bleu", "at": ground_at(bench.at.x + 4.6, bench.at.z + 2.4)})


func vec(a) -> Vector3:
	return People.vec(a) + shift


func ground_at(x: float, z: float) -> Vector3:
	return Vector3(x, atlas.height(x, z), z)


## Middle of the canal at a given z.
func on_axis(z: float) -> Vector3:
	for i in range(1, axis.size()):
		if axis[i].y >= z:
			var k := clampf((z - axis[i - 1].y) / (axis[i].y - axis[i - 1].y), 0.0, 1.0)
			return Vector3(lerpf(axis[i - 1].x, axis[i].x, k), 0, z)
	return Vector3(axis[-1].x if axis.size() else shift.x, 0, z)


## Places noted by the models: {kind, at, yaw, ...}, world.
func marks_of(kind: String) -> Array:
	var out := []
	for m in doc.get("marks", []):
		if m.kind == kind:
			var e: Dictionary = m.duplicate()
			e.at = vec(m.p)
			e.yaw = m.get("yaw", 0.0)
			out.append(e)
	return out


func mark(kind: String) -> Dictionary:
	var all := marks_of(kind)
	return all[0] if not all.is_empty() else {}


func frame_of(m: Dictionary) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, m.yaw), m.at)


## Dark gables on the horizon, drawn only while the real village is away.
func far(node: Node3D) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)
	for h in doc.get("skyline", []):
		house(st, Transform3D(Basis(Vector3.UP, h[3]), vec(h)), h[4], h[5], h[6] * 0.52, h[6])
	for m in doc.get("models", []):
		if m[0] == "beffroi":
			var f := Transform3D(Basis(Vector3.UP, m[4]), Vector3(m[1], m[2], m[3]) + shift)
			house(st, f * Transform3D(Basis(), Vector3(0, 0, 3.0)), 18.0, 6.0, 5.4, 5.6)
			house(st, f * Transform3D(Basis(), Vector3(0, 0, 2.6)), 5.2, 5.2, 17.0, 28.0)
	st.generate_normals()
	var n := MeshInstance3D.new()
	n.mesh = st.commit()
	var skin := StandardMaterial3D.new()
	skin.vertex_color_use_as_albedo = true
	skin.vertex_color_is_srgb = true
	skin.cull_mode = BaseMaterial3D.CULL_DISABLED
	skin.roughness = 0.95
	n.material_override = skin
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.visibility_range_begin = 480.0
	node.add_child(n)


func house(st: SurfaceTool, f: Transform3D, w: float, d: float, wall: float, top: float) -> void:
	var c := [Vector3(-w / 2, 0, 0), Vector3(w / 2, 0, 0), Vector3(w / 2, 0, -d), Vector3(-w / 2, 0, -d)]
	var ridge := [Vector3(0, top, 0.3), Vector3(0, top, -d - 0.3)]
	var up := Vector3(0, wall, 0)
	st.set_color(Color("8f8672"))
	for i in 4:
		quad(st, f, c[i], c[(i + 1) % 4], c[(i + 1) % 4] + up, c[i] + up)
	for q in [[c[1] + up, c[0] + up, ridge[0]], [c[3] + up, c[2] + up, ridge[1]]]:
		for p in [q[1], q[2], q[0]]:
			st.add_vertex(f * p)
	st.set_color(Color("4a4c50"))
	quad(st, f, c[1] + up, c[2] + up, ridge[1], ridge[0])
	quad(st, f, c[3] + up, c[0] + up, ridge[0], ridge[1])


func quad(st: SurfaceTool, f: Transform3D, a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> void:
	for p in [a, c, b, a, d, c]:
		st.add_vertex(f * p)


# ---------------------------------------------------------------- build

## Waits for the worker threads: at once in the loading screen, frame after frame otherwise.
func until(test: Callable) -> void:
	while not quick and world.is_inside_tree() and not test.call():      # out of the tree: the valley is being left
		await world.get_tree().process_frame
		clock = Time.get_ticks_usec()


## The next piece has a frame of its own: the birth of a shader fills most of a slice.
func turn() -> void:
	if not quick and world.is_inside_tree():
		await world.get_tree().process_frame
		clock = Time.get_ticks_usec()


## Shorter bites than elsewhere: a mesh to dress may still come on top of what is already spent.
func breath() -> void:
	if not quick and Time.get_ticks_usec() - clock > 1600:
		await turn()


func build() -> void:
	if doc.is_empty():
		return
	var level: int = world.quality
	look = Look.new()
	look.setup(world)
	var names := {}
	for n in ["roue", "aiguille_h", "aiguille_m", "barque", "gens_jambe", "gens_paupiere", "gens_marteau", "gens_livre", "gens_carte", "gens_lettre"]:
		names[n] = true
	for k in doc.people:
		for part in ["corps", "tete", "bras_g", "bras_d"]:
			names["gens_%s_%s" % [k, part]] = true
	await raise(names, {"arrosoir": 1, "balai": 1, "ukulele": 1, "corbeille": 1, "pomme": 1, "citron": 1, "poires": 1, "coffre": 1, "coffre_couvercle": 1})
	machinery()
	await breath()
	for b in doc.boats:
		boat(b)
		await breath()
	await waters()
	await turn()
	await hearths(level)
	mirrors()
	await breath()
	plumes()
	await breath()
	await plants()
	lights = Lamps.new()
	var list := []
	for l in doc.lamps:
		if l[4] < 2:                   # the two hearths have their own light
			list.append({"p": vec(l), "e": l[3], "inside": l[4] > 0})
	await breath()
	await lights.setup(host, list, level, breath)
	crowd = People.new()
	crowd.setup(self)
	await breath()
	crowd.on_strike = strike
	for k in doc.people:
		people.append(crowd.welcome(k, doc.people[k], shift))
		await breath()
	await chest_and_rack()


## Everything plan.json speaks of, read, dressed and set down with its collisions. names: more models the
## place will ask for; things: more scanned objects.
func raise(names: Dictionary, things: Dictionary) -> void:
	await breath()
	await look.fetch_stacks(world.quality, breath)
	await breath()
	# Every mesh is read by the worker threads, objects first: their names say which pictures to open.
	for m in doc.models:
		names[m[0]] = true
	for g in doc.groups:
		if g.kind == "object":
			things[g.m] = 1
		else:
			names[g.m] = true
	var heaps := []
	for n in things:
		var path: String = look.object_path(n)
		if path != "":
			heaps.append(path)
		await breath()
	var paths := []
	for p in heaps:                    # copies of our own: the ruins may dress the same files otherwise
		ResourceLoader.load_threaded_request(p, "", false, ResourceLoader.CACHE_MODE_IGNORE)
		await breath()
	for q in names:
		var p: String = look.find(q)
		if p != "":
			paths.append(p)
			ResourceLoader.load_threaded_request(p)
		await breath()
	var pose := [PackedFloat32Array(), PackedVector3Array()]
	var unpack := WorkerThreadPool.add_task(read_pose.bind(pose))
	var held := []                    # keeps the meshes in memory until they are set down
	await until(func() -> bool: return heaps.all(loaded))
	for p in heaps:
		look.raw[p] = ResourceLoader.load_threaded_get(p)
		await breath()
	var wanted := {}
	for n in things:
		wanted.merge(look.pictures_of([n]))
		await breath()
	look.fetch_pictures(wanted)
	await until(func() -> bool: return paths.all(loaded) and look.ready())
	for p in paths:
		held.append(ResourceLoader.load_threaded_get(p))
		await breath()
	look.finish()
	look.upload()
	await until(look.ready)
	look.finish()
	var z: Array = doc.zone
	await look.dress(Rect2(z[0] + shift.x, z[1] + shift.z, z[2] - z[0], z[3] - z[1]), turn)

	for m in doc.models:
		var f := Transform3D(Basis(Vector3.UP, m[4]), Vector3(m[1], m[2], m[3]) + shift)
		var mesh: ArrayMesh = look.model(m[0])
		if mesh == null:
			continue
		var n := put(mesh, f)
		n.name = String(m[0]).capitalize().replace(" ", "")
		n.layers = LAYER
		if m[0].ends_with("_in"):          # the rooms: seen through doors and windows, not from the hills
			n.visibility_range_end = 62.0
			n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		await breath()
		if mesh.has_meta("solid"):
			await stand(mesh.get_meta("solid"), f)
	await until(func() -> bool: return WorkerThreadPool.is_task_completed(unpack))
	WorkerThreadPool.wait_for_task_completion(unpack)
	for g in doc.groups:
		var mesh: ArrayMesh
		var inside: Material = null
		if g.kind != "object":
			mesh = look.part(g.m, g.v)
		else:
			inside = look.inside(g.m) if g.v == "in" else null      # one material over the shared mesh: no copy
			mesh = look.object(g.m, g.v == "in" and inside == null)
		await breath()
		if mesh:
			instances(g, mesh, pose[0], inside)
			await breath()
	await stand(pose[1], Transform3D(Basis(), shift))
	for b in doc.blocks:
		var box: AABB = look.box(b[0])
		var turn := Basis(Vector3.UP, b[4])
		solid(vec([b[1], b[2], b[3]]) + turn * (box.get_center() * b[5]), turn, box.size * b[5] * Vector3(b[6], 1, b[6]))
		await breath()


static func loaded(path: String) -> bool:
	return ResourceLoader.load_threaded_get_status(path) != ResourceLoader.THREAD_LOAD_IN_PROGRESS


func read_pose(out: Array) -> void:
	var raw := FileAccess.get_file_as_bytes(look.folders[0] + "pose.bin").decompress(int(doc.size), FileAccess.COMPRESSION_DEFLATE)
	var floats := raw.to_float32_array()
	var cut := int(doc.instances) * 16
	out[0] = floats.slice(0, cut)
	var faces := PackedVector3Array()
	faces.resize((floats.size() - cut) / 3)
	for i in faces.size():
		faces[i] = Vector3(floats[cut + i * 3], floats[cut + i * 3 + 1], floats[cut + i * 3 + 2])
	out[1] = faces


## Collision triangles, in parcels small enough to never hold the game up.
func stand(faces: PackedVector3Array, f: Transform3D) -> void:
	for i in range(0, faces.size(), FACES):
		var shape := PhysicsServer3D.concave_polygon_shape_create()
		PhysicsServer3D.shape_set_data(shape, {"faces": faces.slice(i, mini(i + FACES, faces.size())), "backface_collision": true})
		PhysicsServer3D.body_add_shape(body, shape, f)
		await breath()


## Everything that grows in the ground, asked from the plant engine (nothing shows in the preview).
func plants() -> void:
	var flora = world.flora
	var dice = flora.get("rng")
	if dice:
		var was: int = dice.state
		dice.seed = 420                # always the same garden, whatever was planted before
		garden_dice = dice.state
		dice.state = was
	var tree := mark("arbre")
	await tend(func() -> void:
		if not tree.is_empty():
			flora.tree(tree.at + Vector3(0, 0.1, 0), 0.78)
		for t in TREES:
			flora.tree(ground_at(t[0] + shift.x, t[1] + shift.z) - Vector3(0, 0.12, 0), t[2])
		for b in BUSHES:
			flora.bush(ground_at(b[0] + shift.x, b[1] + shift.z) - Vector3(0, 0.05, 0), b[2]))
	await tend(func() -> void:
		for i in doc.get("ivy", []):
			flora.wall_ivy(vec(i.p), People.vec(i.n), i.w, i.h))
	if not "kinds" in flora:  # the preview only knows trees and bushes
		return
	await tend(func() -> void:
		for m in marks_of("pousse"):
			grow(m.what, m.at, m.s))
	# One species after the other: as many draws, in small bites.
	var drifts := {}
	for m in marks_of("semis"):
		if flora.under_count.has(m.what):
			drifts.get_or_add(m.what, []).append(m)
	for what in drifts:
		await tend(func() -> void:
			for m in drifts[what]:
				flora.drift(m.what, m.at.x, m.at.z, m.r, int(m.count), m.lo, m.hi))
	await tend(banks)


## Plants a share of the garden and sets it down at once: nobody else may plant in between.
func tend(job: Callable) -> void:
	var flora = world.flora
	var dice = flora.get("rng")
	var was: int = dice.state if dice else 0
	if dice:
		dice.state = garden_dice
	job.call()
	flora.flush(host)
	if dice:
		garden_dice = dice.state
		dice.state = was
	await breath()


## One tree of a given kind, whatever the region prefers.
func grow(what: String, p: Vector3, s: float) -> void:
	var flora = world.flora
	if not flora.kinds.has(what + "_wood"):
		flora.tree(p, s * 0.6)
		return
	var kind: Dictionary = flora.TREES[what]
	var x: Transform3D = flora.upright(p - Vector3(0, 0.08, 0), s)
	flora.add(what + "_wood", x)
	flora.add(what + "_leaf", x)
	flora.standing.append([what, p, s, x.basis.get_euler().y])
	flora.stamp(p.x, p.z, s * kind.crown, 0.5)
	var radius: float = maxf(s * kind.trunk, 0.14)
	world.solid(p + Vector3.UP * 1.6, Basis(), Vector3(radius * 1.5, 3.2, radius * 1.5))
	flora.trees.append(Vector3(p.x, p.z, radius + 0.8))
	flora.planted.append(flora.trees[-1])


## Reeds and cat-tails where the canal has no quay, ivy falling from its edges between the piles.
func banks() -> void:
	var flora = world.flora
	var z := 338.0
	while z < 509.0:
		for side: float in [-1.0, 1.0]:
			var free: bool = z > 485.0 or z < (354.0 if side < 0.0 else 363.0)
			var c := on_axis(z)
			if free and rng.randf() < 0.62 and Vector2(c.x + side * 7.0, z).distance_to(Vector2(22.0, 489.0)) > 5.0:
				var x := c.x + side * rng.randf_range(5.6, 7.4)
				if atlas.height(x, z) < atlas.WATER + 0.35 and flora.under_count.has("cattail"):
					flora.seed_plant("cattail", x, z, rng.randf_range(0.8, 1.2))
			elif not free and rng.randf() < 0.30 and (side > 0.0 or z < 402.0 or z > 413.0):
				var wide := rng.randf_range(0.8, 2.2)
				var long := rng.randf_range(0.9, 1.7)
				if side < 0.0 or z < 455.5 or z > 469.0:       # where a houseboat may be moored (plus/logis.gd)
					flora.curtain(Vector3(c.x + side * 5.16, 0.98, z), Vector3(-side, 0, 0), wide, long)
		z += 1.7


func instances(g: Dictionary, mesh: ArrayMesh, floats: PackedFloat32Array, over: Material) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = int(g.n)
	mm.buffer = floats.slice(int(g.at) * 16, int(g.at + g.n) * 16)
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.material_override = over
	n.position = shift
	n.layers = LAYER
	if not g.shadow:
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if g.far != 0:                     # from the middle of a square of 48 m; below zero for smaller groups
		n.visibility_range_end = (g.far + 26.0) * (0.6 if world.quality == 0 else 1.0)
	elif g.shadow is String:           # the light stand-in of a heavy shrub: its shadow, at any distance...
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	if g.has("from"):                  # ... and its picture, from afar only
		n.visibility_range_begin = (g.from + 26.0) * (0.6 if world.quality == 0 else 1.0)
	host.add_child(n)
	if g.shadow is bool and g.shadow and g.far > 0 and g.far <= 110:      # pots and flower beds: nobody sees their shadow across the square
		var shade: MultiMeshInstance3D = n.duplicate()
		shade.visibility_range_end = 58.0
		shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		host.add_child(shade)


# ---------------------------------------------------------------- what moves

func machinery() -> void:
	var w: Array = doc.wheel
	wheel = Node3D.new()
	wheel.transform = Transform3D(Basis(Vector3.UP, w[3]), vec(w))
	host.add_child(wheel)
	var disc := MeshInstance3D.new()
	disc.mesh = look.model("roue")
	disc.layers = LAYER
	wheel.add_child(disc)
	wheel = disc
	for m in marks_of("cadran"):
		var f := frame_of(m)
		var pair := []
		for name in ["aiguille_h", "aiguille_m"]:
			var pin := Node3D.new()
			pin.transform = f
			host.add_child(pin)
			var hand := MeshInstance3D.new()
			hand.mesh = look.model(name)
			hand.layers = LAYER
			pin.add_child(hand)
			pair.append(hand)
		hands.append(pair)


func boat(b: Dictionary) -> void:
	var mesh: ArrayMesh = look.part("barque")
	if mesh == null:
		return
	# The colour of a hull travels with its instance: a crowd of one.
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = 1
	mm.set_instance_transform(0, Transform3D(Basis.from_scale(Vector3.ONE * b.s), Vector3.ZERO))
	mm.set_instance_custom_data(0, Color(b.tint * 8.0 / 255.0, 0.5, 0, 1))
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.layers = LAYER
	var f := Transform3D(Basis(Vector3.UP, b.yaw), vec(b.at))
	n.transform = f
	host.add_child(n)
	boats.append([n, f, rng.randf() * 9.0])
	if mesh.has_meta("solid"):
		hull(Transform3D(Basis.from_scale(Vector3.ONE * b.s)) * (mesh.get_meta("solid") as PackedVector3Array), f)


## Basins of the fountain and of the wash-house, and the four jets of the owl.
func waters() -> void:
	for m in marks_of("bassin"):
		var points := PackedVector3Array()
		var index := PackedInt32Array()
		var f := frame_of(m)
		if m.get("s", 0.0) > 0.0:
			for i in 8:
				var a := (i + 0.5) * TAU / 8.0
				points.append(Vector3(sin(a), 0, cos(a)) * m.s)
		else:
			var x := People.vec(m.x)
			f = Transform3D(Basis(x, Vector3.UP, x.cross(Vector3.UP)), m.at)
			for q in [[-1, -1], [1, -1], [1, 1], [-1, 1]]:
				points.append(Vector3(q[0] * m.size[0] * 0.5, 0, q[1] * m.size[1] * 0.5))
		for i in range(1, points.size() - 1):
			index.append_array([0, i, i + 1])
		var normals := PackedVector3Array()
		normals.resize(points.size())
		normals.fill(Vector3.UP)
		put(surface(points, normals, index), f, look.skins.water, 90.0, false).layers = LAYER
		await breath()
	for m in marks_of("jet"):
		var out := People.vec(m.out)
		var side := out.cross(Vector3.UP)
		var points := PackedVector3Array()
		var normals := PackedVector3Array()
		var index := PackedInt32Array()
		for i in 9:
			var t := i / 8.0
			var c := out * 0.62 * t + Vector3.UP * (0.10 * t - 0.86 * t * t)
			var r := lerpf(0.016, 0.034, t)
			for k in 7:
				var a := k * TAU / 6.0
				var n := side * cos(a) + (out * 0.6 + Vector3.UP * 0.8) * sin(a)
				points.append(c + n * r)
				normals.append(n)
				if i < 8 and k < 6:
					var q := i * 7 + k
					index.append_array([q, q + 1, q + 8, q, q + 8, q + 7])
		put(surface(points, normals, index), Transform3D(Basis(), m.at), look.skins.water, 60.0, false).layers = LAYER
		await breath()


func surface(points: PackedVector3Array, normals: PackedVector3Array, index: PackedInt32Array) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## The lanterns in the canal: ribbons of light where the water shows them.
func mirrors() -> void:
	var rows := []
	for l in doc.lamps:
		var p := vec(l)
		if l[4] == 0 and p.y > -0.5 and absf(p.x - on_axis(p.z).x) < 9.5 and p.z > 340.0 and p.z < 500.0:
			rows.append([p, l[3]])
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = QuadMesh.new()
	mm.instance_count = rows.size()
	for i in rows.size():
		mm.set_instance_transform(i, Transform3D(Basis(), rows[i][0]))
		mm.set_instance_custom_data(i, Color(rows[i][1], rng.randf(), 0, 1))
	gleam = MultiMeshInstance3D.new()
	gleam.multimesh = mm
	var skin: ShaderMaterial = look.skin("reflet", {"level": atlas.WATER})
	skin.render_priority = 4
	gleam.material_override = skin
	gleam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	gleam.custom_aabb = AABB(shift + Vector3(-60, -3, -90), Vector3(120, 12, 180))
	host.add_child(gleam)


func hearths(level: int) -> void:
	flicker.frequency = 2.2
	for m in marks_of("feu"):
		for q in [[0.0, 0.0, 1.0, 1.0], [0.16, -0.06, 0.62, 0.72], [-0.17, 0.05, 0.55, 0.64]]:
			var tongue := QuadMesh.new()
			tongue.size = Vector2.ONE
			tongue.center_offset = Vector3(0, 0.5, 0)
			var skin: ShaderMaterial = world.shader("fire")
			await breath()
			skin.set_shader_parameter("weather", look.weather)
			skin.set_shader_parameter("power", 1.8)
			skin.set_shader_parameter("speed", rng.randf_range(0.85, 1.2))
			var f := frame_of(m) * Transform3D(Basis.from_scale(Vector3(0.80 * q[2], 0.72 * q[3], 1.0) * m.s), Vector3(q[0], 0, q[1]) * m.s)
			var n := put(tongue, f, skin, 60.0, false)
			n.extra_cull_margin = 1.0
			await breath()
		var light := OmniLight3D.new()
		light.light_color = Color(1.0, 0.52, 0.22)
		light.omni_range = 7.0
		light.omni_attenuation = 1.3
		light.shadow_enabled = level >= 2 and fires.is_empty()
		light.shadow_caster_mask = 0xFFFFF & ~LAYER
		light.position = m.at + Basis(Vector3.UP, m.yaw) * Vector3(0, 0.55, 0.35)
		light.distance_fade_enabled = true
		light.distance_fade_begin = 26.0
		light.distance_fade_length = 8.0
		host.add_child(light)
		fires.append({"light": light, "power": 1.7 * m.s})
	for m in marks_of("etincelles"):
		await turn()
		embers(m.at, 14 if level > 0 else 6, 0.0)
		await breath()
	sparks = embers(shift, 22, 1.0)
	await breath()


## Embers rising from a hearth, or the burst of a hammer blow: a handful of quads moved by their shader.
func embers(p: Vector3, count: int, burst: float) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = QuadMesh.new()
	mm.instance_count = count
	for i in count:
		mm.set_instance_transform(i, Transform3D())
		mm.set_instance_custom_data(i, Color((i + rng.randf()) / count, rng.randf(), rng.randf(), 1))
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.material_override = look.skin("braise", {"burst": burst})
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.custom_aabb = AABB(Vector3(-2, -1.5, -2), Vector3(4, 5, 4))
	n.visibility_range_end = 45.0
	n.position = p
	n.visible = burst < 0.5
	host.add_child(n)
	return n


func strike(p: Vector3) -> void:
	sparks.global_position = Vector3(p.x, mark("forge").at.y + 0.90, p.z)
	spark_age = 0.0
	sparks.visible = true


## Smoke of the chimneys, one crowd of soft puffs for the whole village.
func plumes() -> void:
	const PUFFS := 7
	var chimneys: Array = doc.get("smoke", [])
	if chimneys.is_empty():
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = QuadMesh.new()
	mm.instance_count = chimneys.size() * PUFFS
	for i in chimneys.size():
		var strength := rng.randf_range(0.55, 1.0)
		var phase := rng.randf()
		for k in PUFFS:
			mm.set_instance_transform(i * PUFFS + k, Transform3D(Basis(), vec(chimneys[i])))
			mm.set_instance_custom_data(i * PUFFS + k, Color(fposmod(phase + float(k) / PUFFS, 1.0), rng.randf(), strength, 1))
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.material_override = look.skins.smoke
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.custom_aabb = AABB(shift + Vector3(-70, 0, -90), Vector3(150, 45, 180))
	host.add_child(n)


## The chest, its lid open, and the weapons of the six classes in their cradles.
func chest_and_rack() -> void:
	var c := mark("coffre")
	if not c.is_empty():
		var f := frame_of(c)
		put(look.object("coffre"), f).layers = LAYER
		put(look.object("coffre_couvercle"), f * Transform3D(Basis(Vector3.RIGHT, deg_to_rad(-104.0)), Vector3.ZERO)).layers = LAYER
		var box: AABB = look.box("coffre")
		solid(f * box.get_center(), f.basis, box.size)
	var cradles := marks_of("arme")
	var scenes := []
	scenes.resize(cradles.size())
	var job := func(i: int) -> void:
		var path := "res://models/%s.glb" % WEAPONS[i % WEAPONS.size()]
		var gltf := GLTFDocument.new()
		var state := GLTFState.new()
		if gltf.append_from_file(path, state) == OK:
			scenes[i] = gltf.generate_scene(state)
	var task := WorkerThreadPool.add_group_task(job, cradles.size(), 2, false)
	await until(func() -> bool: return WorkerThreadPool.is_group_task_completed(task))
	WorkerThreadPool.wait_for_group_task_completion(task)
	for i in cradles.size():
		if scenes[i]:
			cradle(scenes[i], frame_of(cradles[i]))
			await breath()


## A weapon keeps only its own meshes and stands on its butt, muzzle up, leaning on the rail.
func cradle(scene: Node3D, f: Transform3D) -> void:
	for m in scene.find_children("*", "MeshInstance3D", true, false):
		if m.name in ["Bracer", "Grip"]:
			m.get_parent().remove_child(m)
			m.free()
	var bounds := AABB()
	var first := true
	for m in scene.find_children("*", "MeshInstance3D", true, false):
		var t: Transform3D = m.transform
		var up: Node = m.get_parent()
		while up != null and up != scene:
			if up is Node3D:
				t = up.transform * t
			up = up.get_parent()
		var a: AABB = t * m.get_aabb()
		bounds = a if first else bounds.merge(a)
		first = false
	if first:
		scene.free()
		return
	var s := clampf(1.05 / maxf(bounds.size[bounds.get_longest_axis_index()], 0.001), 0.2, 3.0)
	var turn := Basis(Vector3.RIGHT, deg_to_rad(-11.0)) * Basis(Vector3.UP, PI * 0.5) * Basis(Vector3.RIGHT, PI * 0.5)
	var c := bounds.get_center()
	var holder := Node3D.new()
	holder.transform = f
	holder.add_child(scene)
	scene.transform = Transform3D(turn.scaled(Vector3.ONE * s), Vector3.ZERO)
	scene.position = -(scene.transform.basis * Vector3(c.x, c.y, bounds.end.z))
	host.add_child(holder)


# ---------------------------------------------------------------- every frame

func update(camera: Camera3D, delta: float) -> void:
	if look == null or crowd == null:
		return
	var sky = world.light
	night = float(sky.night) if sky and "night" in sky else 0.0
	var hour := float(sky.hour) if sky and "hour" in sky else 12.0
	# Lit at dusk, all night, and whenever the rain darkens the day.
	var sun_height := float(sky.height) if sky and "height" in sky else 40.0
	var rain := float(sky.rain) if sky and "rain" in sky else 0.0
	lit = maxf(maxf(smoothstep(0.02, 0.4, night), 1.0 - smoothstep(4.0, 12.0, sun_height)), 0.85 * smoothstep(0.1, 0.6, rain))
	look.light_up(lit)
	if gleam:
		gleam.visible = lit > 0.02
	var eye := camera.global_position
	if wheel:
		wheel.rotate_z(-0.42 * delta)
	since_clock += delta
	if since_clock > 0.5:
		since_clock = 0.0
		for pair in hands:
			pair[0].rotation.z = -fposmod(hour, 12.0) / 12.0 * TAU
			pair[1].rotation.z = -fposmod(hour, 1.0) * TAU
	var t := Time.get_ticks_msec() * 0.001
	for b in boats:
		var f: Transform3D = b[1]
		b[0].transform = f * Transform3D(Basis.from_euler(Vector3(0.012 * sin(t * 0.9 + b[2]), 0.02 * sin(t * 0.31 + b[2]), 0.022 * sin(t * 0.7 + b[2] * 2.0))), Vector3(0, 0.018 * sin(t * 0.8 + b[2]), 0))
	if sparks.visible:
		spark_age = minf(spark_age + delta / 0.7, 1.0)
		sparks.material_override.set_shader_parameter("age", spark_age)
		sparks.visible = spark_age < 1.0
	for i in fires.size():
		fires[i].light.light_energy = fires[i].power * (1.0 + 0.28 * flicker.get_noise_1d(t * 5.0 + i * 50.0))
	lights.update(camera, delta, night, lit)
	crowd.update(eye, delta, night)
