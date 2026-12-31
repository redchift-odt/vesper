extends SceneTree
## Checks the places of Le Berceau and Les Serres one by one on their real relief: they load, they build in
## thin slices, and a body of the player's size reaches every service, relic, find and high point on foot,
## by mantling (3 m) and by climbing ivy or ladders, without glider nor grapple.
## godot --headless --path outputs/VesperGodot -s res://friches/sites/wilds/wilds_check.gd [-- key ...]

const PLACES := ["mere", "cabanes", "autoroute", "chapelle", "clairiere", "orangerie", "pontons", "noria", "verger", "tunnels", "roue", "theatre", "bassins", "bains"]
const SERVICES := {"cabanes": ["tent", "maps"], "pontons": ["tent", "maps"]}
const ARENAS := ["clairiere", "tunnels"]
const CELL := 0.5
const SLICE := 5.0                # milliseconds of building allowed in one frame
const WEIGHT := 35.0              # megabytes: 2.5 for each of the fourteen places
const MANTLE := 2.9

var failures: PackedStringArray = []
var space: PhysicsDirectSpaceState3D
var ray := PhysicsRayQueryParameters3D.new()
var stand := PhysicsShapeQueryParameters3D.new()
var seen := {}                    # Vector3i -> true
var columns := {}                 # Vector2i -> [Vector3]
var queue: Array[Vector3] = []
var center := Vector2.ZERO
var limit := 0.0


func _initialize() -> void:
	run.call_deferred()


func fail(text: String) -> void:
	failures.append(text)
	print("    ÉCHEC : ", text)


func run() -> void:
	var start := Time.get_ticks_msec()
	var body := CapsuleShape3D.new()
	body.radius = 0.32
	body.height = 1.75
	stand.shape = body
	stand.collision_mask = 1
	ray.collision_mask = 1
	ray.hit_back_faces = true
	var asked := OS.get_cmdline_user_args()
	for key in PLACES:
		if asked.is_empty() or key in asked:
			await check(key)
	weigh()
	print("%s : %d lieux, %d échecs, %.0f s" % ["WILDS PASS" if failures.is_empty() else "WILDS FAIL", PLACES.size() if asked.is_empty() else asked.size(), failures.size(), (Time.get_ticks_msec() - start) / 1000.0])
	for f in failures:
		print("  - ", f)
	quit(0 if failures.is_empty() else 1)


func check(key: String) -> void:
	var script = load("res://friches/sites/%s.gd" % key)
	if script == null or not script.can_instantiate():
		fail(key + " : script illisible")
		return
	var world = load("res://friches/sites/preview.gd").new()
	root.add_child(world)
	var atlas = preload("res://friches/atlas.gd").new()
	atlas.open()
	var place: Dictionary = atlas.places[key]
	center = place.at
	limit = float(place.radius) + 45.0
	world.open(center, limit + 6.0)
	var site = script.new()
	site.begin(world, place)
	var t := Time.get_ticks_usec()
	site.plan()
	var planning := (Time.get_ticks_usec() - t) / 1000.0
	site.far(site.host)
	# Built like in the game: a slice per frame, each frame timed.
	var state := {"done": false}
	var work := func() -> void:
		await site.build()
		state.done = true
	await process_frame
	# What the city already holds when one gets here: its stone, its cloth, its objects.
	for k in ["wall", "wood"]:
		site.skins.material(k)
	for k in ["lanterne", "caisse_a"]:
		site.skins.props().box(k)
	site.clock = Time.get_ticks_usec()
	work.call()
	var frames := 0
	while not state.done and frames < 6000:
		await process_frame
		frames += 1
	if not state.done:
		fail(key + " : construction inachevée")
	for i in 3:
		await physics_frame
	var slow: Array = site.slices.filter(func(s): return s[0] > SLICE)
	slow.sort_custom(func(a, b): return a[0] > b[0])
	var late := slow.size()
	var worst: float = slow[0][0] if late else 0.0
	space = world.get_world_3d().direct_space_state
	print("%s : plan %.1f ms, %d tranches, la plus longue %.1f ms, %d au-delà de %.0f ms" % [key, planning, frames, worst, late, SLICE])
	if planning > 12.0:
		fail("%s : plan() dure %.1f ms" % [key, planning])
	if late > frames * 0.03 + 2:
		fail("%s : %d tranches trop longues (jusqu'à %.1f ms) : %s" % [key, late, worst, ", ".join(slow.slice(0, 9).map(func(s): return "%s %.0f" % [s[1], s[0]]))])
	explore(site, atlas)
	verdict(key, site)
	PhysicsServer3D.free_rid(site.body)
	world.free()
	await process_frame


# ---------------------------------------------------------------- on foot

func fits(p: Vector3) -> bool:
	stand.transform.origin = p + Vector3.UP * 1.0
	return space.intersect_shape(stand, 1).is_empty()


func floor_at(x: float, z: float, high: float, low: float) -> Variant:
	ray.from = Vector3(x, high, z)
	ray.to = Vector3(x, low, z)
	var h := space.intersect_ray(ray)
	if h.is_empty() or h.normal.y < 0.66:
		return null
	return h.position


func reach(p: Vector3) -> void:
	var k := Vector3i(floori(p.x / CELL), floori(p.y * 2.0), floori(p.z / CELL))
	if seen.has(k) or not fits(p):
		return
	seen[k] = true
	columns.get_or_add(Vector2i(k.x, k.z), []).append(p)
	queue.append(p)


func explore(site, atlas) -> void:
	seen.clear()
	columns.clear()
	queue.clear()
	# Walls and trunks by the cells from which one grabs them.
	var grips := {}
	var holds: Array = []
	for w in site.climb_walls:
		var k := holds.size()
		holds.append([])
		for i in 7:
			var q: Vector3 = w.center + w.normal * 0.55 + w.side * w.half_w * (i / 3.0 - 1.0) * 0.85
			mark(grips, q, k, w.center.y - w.half_h - 1.7, w.center.y + w.half_h)
		var y: float = w.center.y - w.half_h
		while y <= w.center.y + w.half_h + 0.01:
			for i in 5:
				var s: Vector3 = w.side * (w.half_w + 0.45) * (i / 2.0 - 1.0)
				for d in [0.6, -0.5, -1.0, -1.6]:
					holds[k].append(Vector3(w.center.x, y, w.center.z) + s + w.normal * d)
			y += 1.2
	for t in site.climb_trunks:
		var k := holds.size()
		holds.append([])
		for i in 12:
			var o := Vector3(cos(i * TAU / 12.0), 0, sin(i * TAU / 12.0))
			mark(grips, t.base + o * (t.radius + 0.55), k, t.base.y - 1.0, t.base.y + t.height)
			for j in int(t.height / 1.2) + 1:
				holds[k].append(t.base + o * (t.radius + 0.7) + Vector3.UP * (j + 1) * 1.2)
	# Ivy laid in several pieces is climbed in one go.
	var next := {}
	for i in site.climb_walls.size():
		var a: Dictionary = site.climb_walls[i]
		for j in site.climb_walls.size():
			var b: Dictionary = site.climb_walls[j]
			var d: Vector3 = b.center - a.center
			if i != j and absf(d.y) < a.half_h + b.half_h + 0.5 and Vector2(d.x, d.z).length() < a.half_w + b.half_w + 0.3 and a.normal.dot(b.normal) > 0.4:
				next.get_or_add(i, []).append(j)
	var ways := lanes(site)
	var used := {}
	for i in 12:
		var a := i * TAU / 12.0
		for r in [limit - 40.0, limit - 25.0]:
			var x: float = center.x + cos(a) * r
			var z: float = center.y + sin(a) * r
			var g: float = atlas.height(x, z)
			if g > atlas.WATER - 1.0:
				reach(Vector3(x, g + 0.02, z))
	var n := 0
	while n < queue.size() and n < 160000:
		var p := queue[n]
		n += 1
		for d: Vector2 in [Vector2(CELL, 0), Vector2(-CELL, 0), Vector2(0, CELL), Vector2(0, -CELL)]:
			var x := p.x + d.x
			var z := p.z + d.y
			if Vector2(x, z).distance_to(center) > limit:
				continue
			# Along the floor or down a drop.
			var q: Variant = floor_at(x, z, p.y + 0.95, p.y - 14.0)
			if q != null:
				reach(q)
			# Over a ledge: room above the head first.
			q = floor_at(x + d.x * 0.4, z + d.y * 0.4, p.y + MANTLE, p.y + 0.5)
			if q != null and fits(Vector3(p.x, q.y + 0.05, p.z)):
				reach(q)
		# On a stair or a bridge: along it, as far as the body goes.
		for w: Array in ways.get(Vector2i(floori(p.x), floori(p.z)), []):
			if w[0].distance_to(p) < 0.9 and absf(w[0].y - p.y) < 0.7:
				for q: Vector3 in w[1]:
					reach(q)
				w[1].clear()
		for k in grips.get(Vector2i(floori(p.x / CELL), floori(p.z / CELL)), []):
			if used.has(k[0]) or p.y < k[1] or p.y > k[2]:
				continue
			var chain: Array = [k[0]]
			while not chain.is_empty():
				var w: int = chain.pop_back()
				if used.has(w):
					continue
				used[w] = true
				chain.append_array(next.get(w, []))
				for h: Vector3 in holds[w]:
					var q: Variant = floor_at(h.x, h.z, h.y + 1.9, h.y - 1.0)
					if q != null:
						reach(q)
	print("    %d points de passage, %d prises de lierre ou d'échelle sur %d" % [seen.size(), used.size(), holds.size()])


## Stairs, bridges and limbs cut where a body cannot pass for more than a metre: [point, points of the stretch] by square metre.
func lanes(site) -> Dictionary:
	var out := {}
	for w in site.sheet.get("walks", []):
		var stretch: Array = []
		var hole := 0
		for i in w.points.size() - 1:
			var a: Vector3 = site.here(w.points[i])
			var b: Vector3 = site.here(w.points[i + 1])
			var n := maxi(1, ceili(a.distance_to(b) / 0.3))
			for j in n + (1 if i == w.points.size() - 2 else 0):
				var p := a.lerp(b, float(j) / n)
				var q: Variant = floor_at(p.x, p.z, p.y + 0.8, p.y - 1.1)
				if q == null or not fits(q):
					hole += 1
					if hole > 3:
						stretch = []
					continue
				hole = 0
				stretch.append(q)
				for u in [-1, 0, 1]:
					for v in [-1, 0, 1]:
						out.get_or_add(Vector2i(floori(q.x) + u, floori(q.z) + v), []).append([q, stretch])
	return out


func mark(grips: Dictionary, q: Vector3, k: int, low: float, high: float) -> void:
	for i in range(-1, 2):
		for j in range(-1, 2):
			var c := Vector2i(floori(q.x / CELL) + i, floori(q.z / CELL) + j)
			var list: Array = grips.get_or_add(c, [])
			if list.is_empty() or list[-1][0] != k:
				list.append([k, low, high])


## Closest standing point: within an arm's length, feet not much lower nor higher.
func near(p: Vector3, wide := 1.7, below := 1.9, above := 0.9) -> bool:
	var r := ceili(wide / CELL)
	var c := Vector2i(floori(p.x / CELL), floori(p.z / CELL))
	for i in range(-r, r + 1):
		for j in range(-r, r + 1):
			for q: Vector3 in columns.get(c + Vector2i(i, j), []):
				if Vector2(q.x - p.x, q.z - p.z).length() <= wide and p.y - q.y < below and q.y - p.y < above:
					return true
	return false


## How far one could get, to know what to mend.
func shy(p: Vector3) -> String:
	var best := Vector3.INF
	for q in queue:
		if (q - p).length_squared() < (best - p).length_squared():
			best = q
	return " (au plus près : %s, en %s)" % [(best - p).snapped(Vector3.ONE * 0.1), (best - Vector3(center.x, 0, center.y)).snapped(Vector3.ONE * 0.1)]


## Every stair, bridge and limb, step after step.
func stroll(key: String, site) -> void:
	for w in site.sheet.get("walks", []):
		var stops := []
		var total := 0
		for i in w.points.size() - 1:
			var a: Vector3 = site.here(w.points[i])
			var b: Vector3 = site.here(w.points[i + 1])
			var n := maxi(1, ceili(a.distance_to(b) / 0.5))
			for j in n:
				var p := a.lerp(b, float(j) / n)
				var q: Variant = floor_at(p.x, p.z, p.y + 0.8, p.y - 1.1)
				total += 1
				if q == null:
					stops.append("vide en %s" % (p - Vector3(center.x, site.frame.origin.y, center.y)).snapped(Vector3.ONE * 0.1))
				elif not fits(q):
					stops.append("coincé en %s" % (q - Vector3(center.x, site.frame.origin.y, center.y)).snapped(Vector3.ONE * 0.1))
		var gone := 0
		for p in w.points:
			gone += 1 if near(site.here(p), 0.9, 0.8, 0.6) else 0
		if gone < w.points.size():
			print("    %s de %s à %s : à pied sur %d points de %d" % [w.name, w.points[0], w.points[-1], gone, w.points.size()])
		if not stops.is_empty():
			print("    %s : %d pas sur %d : %s" % [w.name, stops.size(), total, ", ".join(stops.slice(0, 3) + stops.slice(-3))])


func verdict(key: String, site) -> void:
	stroll(key, site)
	if site.vistas.is_empty() or site.relics.is_empty() or site.gather.is_empty():
		fail(key + " : point haut, relique ou récolte absents")
	if site.anchors.is_empty():
		fail(key + " : aucune prise de grappin")
	for s in SERVICES.get(key, []):
		if not site.spots.has(s):
			fail("%s : service %s absent" % [key, s])
	for s in site.spots:
		if site.spots[s] is Vector3 and not near(site.spots[s]):
			fail("%s : service %s hors d'atteinte%s" % [key, s, shy(site.spots[s])])
	for v in site.vistas:
		if not near(v.at, 1.2, 0.8, 0.8):
			fail("%s : point haut « %s » hors d'atteinte%s" % [key, v.name, shy(v.at)])
	for r in site.relics:
		if not near(r.at, 1.8, 2.0, 0.9):
			fail("%s : relique « %s » hors d'atteinte%s" % [key, r.title, shy(r.at)])
	for g in site.gather:
		if not near(g.at, 1.8, 2.2, 0.9):
			fail("%s : récolte %s hors d'atteinte%s" % [key, g.kind, shy(g.at)])
	if key in ARENAS:
		if site.lairs.is_empty():
			fail(key + " : aucune arène")
		for l in site.lairs:
			# Room for a large beast: nothing knee-high to six metres in the inner ring.
			var bulk := CylinderShape3D.new()
			bulk.height = 4.0
			bulk.radius = float(l.radius) * 0.65
			var q := PhysicsShapeQueryParameters3D.new()
			q.shape = bulk
			q.collision_mask = 1
			q.transform.origin = l.at + Vector3.UP * 3.0
			if not space.intersect_shape(q, 1).is_empty():
				fail(key + " : l'arène est encombrée")


# ---------------------------------------------------------------- weight

func weigh() -> void:
	var total := 0
	for folder in ["res://friches/models/wilds", "res://friches/models/wilds/objets", "res://friches/tex/wilds", "res://friches/tex/wilds/objets"]:
		for f in DirAccess.get_files_at(folder):
			if not f.ends_with(".import") and not f.ends_with(".uid"):
				total += FileAccess.get_file_as_bytes(folder.path_join(f)).size()
	var mb := total / 1048576.0
	print("Poids des modèles et textures : %.1f Mo" % mb)
	if mb > WEIGHT:
		fail("%.1f Mo de données, plus que les %.0f Mo prévus" % [mb, WEIGHT])
