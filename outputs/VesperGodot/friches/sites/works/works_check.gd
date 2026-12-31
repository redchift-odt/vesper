extends SceneTree
## Checks the seventeen places of the port, the steelworks, the moors and the paths, without a window:
##   godot --headless --path outputs/VesperGodot -s res://friches/sites/works/works_check.gd -- [part=1/4] [key ...]
## Each place must load, be built in short slices, stay within its budgets, and offer a tent and maps if it is
## an outpost, a relic, high points and things to gather. A body as tall as the hunter then looks for its way:
## it walks, steps, jumps, pulls itself up and climbs with the limits of player.gd, against the true
## collisions, from the surroundings of the place to every service, relic and high point.
## "cloche:fermee" is the great bell before the Couronne-Ronce is chased: nobody may get in.
## What can be done there is then done, at full speed, in a game that is only a stand-in: every gesture must end,
## be remembered, and give its reward once. The columns of rising air (plus/vent.gd) must stay clear.
## Prints one line per fault, then WORKS PASS or WORKS FAIL.

const KEYS := ["cargo", "fonderie", "beffroi", "quai", "triage", "bergerie", "barrage", "carriere", "gazometre", "criee", "phare", "coupole", "lande", "greve",
	"cloche", "cloche:fermee", "velodrome", "halte"]
const OUTPOSTS := ["quai", "triage", "bergerie"]
const ARENAS := ["greve", "gazometre", "lande", "velodrome"]
const SLICE := 5.0                 # ms
const TRIANGLES := 2.0e6
const CALLS := 400
const WEIGHT := 30.0               # MB, for all the places together

const GRIDS := [0.5, 0.3]           # step of the search; the finer one for narrow stairs
const RADIUS := 0.33
const HEIGHT := 1.74
const STEP := 0.52
const PULL := 3.0                  # jump and pull up
const EFFORT := 45000              # positions looked at before giving up
# Tall places are climbed stage by stage: points of the place's own model, in order.
const STAGES := {"cloche": ["sill", "inside", "deck", "loft", "attic", "crest"]}
# What each gesture leaves in the save, and the seconds it may take.
const DEEDS := {"halte": ["passed", 20.0], "velodrome": ["won", 60.0], "phare": ["lit", 45.0], "cargo": ["horn", 40.0], "quai": ["lustre", 14.0], "fonderie": ["cast", 90.0],
	"carriere": ["tune", 14.0], "barrage": ["valve", 10.0], "coupole": ["stars", 60.0], "beffroi": ["wound", 40.0], "greve": ["whale", 50.0], "criee": ["sold", 60.0], "gazometre": ["gas", 14.0], "lande": ["whistled", 30.0], "triage": ["clear", 12.0], "bergerie": ["called", 24.0]}

var CELL := 0.5
var faults := 0
var verbose := false
var world
var space: PhysicsDirectSpaceState3D
var capsule := CapsuleShape3D.new()
var fit := PhysicsShapeQueryParameters3D.new()
var beam := PhysicsRayQueryParameters3D.new()


func _initialize() -> void:
	run.call_deferred()


func fault(key: String, text: String) -> void:
	faults += 1
	print("  FAUTE %s : %s" % [key, text])


func run() -> void:
	var keys: Array = []
	var part := [1, 1]
	for a in OS.get_cmdline_user_args():
		if a.begins_with("part="):
			var p := a.substr(5).split("/")
			part = [int(p[0]), int(p[1])]
		elif a == "detail":
			verbose = true
		else:
			keys.append(a)
	if keys.is_empty():
		for i in KEYS.size():
			if i % part[1] == part[0] - 1:
				keys.append(KEYS[i])
	capsule.radius = RADIUS
	capsule.height = HEIGHT
	fit.shape = capsule
	fit.margin = 0.0
	beam.hit_back_faces = true
	beam.hit_from_inside = false
	weigh()
	for key in keys:
		await check(key)
	print("WORKS %s (%s, %d faute%s)" % ["PASS" if faults == 0 else "FAIL", ", ".join(keys), faults, "s" if faults > 1 else ""])
	quit(0 if faults == 0 else 1)


func weigh() -> void:
	var bytes := 0
	for folder in ["res://friches/models/works/", "res://friches/tex/works/", "res://friches/sites/works/sfx/"]:
		for f in DirAccess.get_files_at(folder):
			bytes += FileAccess.open(folder + f, FileAccess.READ).get_length()
	print("poids du lot : %.1f Mo" % (bytes / 1048576.0))
	if bytes > WEIGHT * 1048576.0:
		fault("lot", "plus de %d Mo" % WEIGHT)


func check(name: String) -> void:
	var key := name.get_slice(":", 0)
	var shut := name.ends_with(":fermee")
	var data = preload("res://friches/atlas.gd").new()
	data.open()
	world = load("res://friches/sites/preview.gd").new()
	world.set_meta("cloche", "closed" if shut else "open")
	var game := Game.new()
	game.world = world
	root.add_child(game)
	game.add_child(world)
	world.open(data.places[key].at, 60.0, 0)
	space = world.get_world_3d().direct_space_state
	var site = load("res://friches/sites/%s.gd" % key).new()
	site.begin(world, world.atlas.places[key])
	var t := Time.get_ticks_usec()
	site.plan()
	var planned := (Time.get_ticks_usec() - t) / 1000.0
	if planned > 8.0:
		fault(key, "plan() dure %.1f ms" % planned)
	site.far(site.host)
	# The game makes these while it loads (sites.setup(), ruins.gd, camp.gd); the preview has to make its own.
	for skin in ["steel", "wall", "glass", "cloth"]:
		site.skins.material(skin)
	site.skins.props()
	await process_frame

	# Scans and scripts are read from the disk once, whatever the place: a rehearsal pays for it. The machine is
	# shared, so a slice that was only held up by another program gets two more chances.
	await time(key, true)
	var best := INF
	for i in 3:
		best = minf(best, await time(key, false))
		if best <= SLICE:
			break
	if best > SLICE:
		fault(key, "une tranche de %.1f ms, plus de %.0f ms" % [best, SLICE])
	# And the one that is visited.
	var state := {"done": false}
	var job := func() -> void:
		await site.build()
		site.slices.append((Time.get_ticks_usec() - site.clock) / 1000.0)
		state.done = true
	site.clock = Time.get_ticks_usec()
	job.call()
	var frames := 0
	while not state.done:
		await process_frame
		frames += 1
		if frames > 6000:
			fault(key, "build() ne finit pas")
			break
	var slices: PackedFloat32Array = site.slices
	await physics_frame
	await physics_frame

	var tris := 0
	var calls := 0
	for n: MeshInstance3D in site.host.find_children("*", "MeshInstance3D", true, false):
		if n.mesh is ArrayMesh:
			for s in n.mesh.get_surface_count():
				tris += n.mesh.surface_get_array_index_len(s) / 3
				calls += 1
	print("%s : %d tranches (pire %.1f ms), %.2f M triangles et %d surfaces en tout, %d prises, %d murs, %d récoltes" % [key, slices.size(), best, tris / 1e6, calls, site.anchors.size(), site.climb_walls.size(), site.gather.size()])
	if tris > TRIANGLES:
		fault(key, "%.2f M triangles" % (tris / 1e6))
	if calls > CALLS:
		fault(key, "%d surfaces, au-delà de %d appels" % [calls, CALLS])
	contents(key, site)
	if shut:
		sealed(name, site)
	else:
		ways(key, site)
		gestures(key, site)
		await deeds(key, site, game)
	columns(key, site)
	for g in site.gather:
		if g.at.y < world.atlas.height(g.at.x, g.at.z) - 0.4:
			fault(key, "récolte %s enterrée en %s" % [g.kind, local(site, g.at)])
	PhysicsServer3D.free_rid(site.body)
	game.queue_free()
	await process_frame


## Builds the place and takes it away: its longest slice, in ms (place.gd notes how long each one held the game).
func time(key: String, quick: bool) -> float:
	var site = load("res://friches/sites/%s.gd" % key).new()
	site.begin(world, world.atlas.places[key])
	site.quick = quick
	site.trace = verbose
	site.plan()
	site.clock = Time.get_ticks_usec()
	await site.build()
	site.slices.append((Time.get_ticks_usec() - site.clock) / 1000.0)
	PhysicsServer3D.free_rid(site.body)
	site.host.free()
	await process_frame
	var worst := 0.0
	for s: float in site.slices:
		worst = maxf(worst, s)
	return worst


func local(site, p: Vector3) -> String:
	return "(%.1f, %.1f, %.1f)" % [p.x - site.place.at.x, p.y - site.place.y, p.z - site.place.at.y]


func contents(key: String, site) -> void:
	if key in OUTPOSTS:
		for s in ["tent", "maps"]:
			if not site.spots.has(s):
				fault(key, "service %s absent" % s)
	if key in ARENAS and site.lairs.is_empty():
		fault(key, "pas d’arène")
	if site.relics.is_empty():
		fault(key, "pas de relique")
	for r in site.relics:
		if r.title.is_empty() or r.text.length() < 60 or r.id.is_empty():
			fault(key, "relique incomplète")
	if site.vistas.is_empty():
		fault(key, "pas de point haut")
	if site.gather.size() < 3:
		fault(key, "%d récoltes" % site.gather.size())
	if site.anchors.is_empty():
		fault(key, "aucune prise de grappin")


# ---------------------------------------------------------------- the body that looks for its way

func ways(key: String, site) -> void:
	var goals := []
	for s in site.spots:
		if site.spots[s] is Vector3:
			goals.append(["service " + s, site.spots[s]])
	for r in site.relics:
		goals.append(["relique", r.at])
	for v in site.vistas:
		goals.append(["panorama « %s »" % v.name, v.at])
	var starts := around(site)
	var reached := starts.duplicate()
	if STAGES.has(key):
		var marks: Dictionary = site.skins.models[key].get_meta("spots")
		for i in range(STAGES[key].size() - 1, -1, -1):
			goals.push_front(["étape " + STAGES[key][i], site.base() * (marks[STAGES[key][i]] as Vector3)])
	for g in goals:
		var found := seek(site, reached, g[1], true)
		if found.ok:
			reached.append(found.near)          # a place already reached is a good start for the next
		if not found.ok:
			fault(key, "%s en %s : pas de chemin (au plus près %s, à %.1f m, %d positions)" % [g[0], local(site, g[1]), local(site, found.near), found.gap, found.seen])
	# Two ways to the first high point: without the ivy, from the top of an ivy wall, by the hook.
	if site.vistas.is_empty():
		return
	var top: Vector3 = site.vistas[0].at
	var names := []
	if seek(site, starts, top, false).ok:
		names.append("à pied")
	for w in site.climb_walls:
		if not w.get("ivy", false):
			continue
		var heads := heads_of(w)
		if not heads.is_empty() and seek(site, heads, top, false).ok and seek(site, starts, foot_of(w), false, 1.8).ok:
			names.append("par le lierre")
			break
	for a: Vector3 in site.anchors:
		if a.distance_to(top) < 9.0 and a.y > top.y - 2.0:
			names.append("au grappin")
			break
	if names.size() < 2:
		fault(key, "une seule façon de monter (%s)" % (", ".join(names) if names.size() else "aucune"))
	else:
		print("  montée : " + ", ".join(names))


## Brambles alive: neither the breach, the hole of the crest nor the rose window lets a body through.
func sealed(name: String, site) -> void:
	var starts := around(site)
	for v in site.vistas:
		var up := seek(site, starts, v.at, true)
		if up.ok:
			starts.append(up.near)
	for goal in [["le geste", site.acts[0].at], ["la relique", site.relics[0].at]]:
		var found := seek(site, starts, goal[1], true)
		if found.ok:
			fault(name, "%s accessible malgré les ronces" % goal[0])
		else:
			print("  %s hors d’atteinte, au plus près %s à %.1f m (%d positions)" % [goal[0], local(site, found.near), found.gap, found.seen])


## What can be done there must be within reach, and the inside of the bell must have its roof (audio.gd listens for it).
func gestures(key: String, site) -> void:
	for a in site.acts:
		var found := seek(site, around(site), a.at, true)
		if not found.ok:
			fault(key, "geste « %s » hors d’atteinte (au plus près %s, à %.1f m)" % [a.text, local(site, found.near), found.gap])
		if key == "cloche":
			beam.from = a.at + Vector3.UP
			beam.to = a.at + Vector3.UP * 40.0
			beam.collision_mask = 1
			if space.intersect_ray(beam).is_empty():
				fault(key, "pas de bronze au-dessus de « %s »" % a.text)


## Does what can be done, twice, and looks at what it leaves behind.
func deeds(key: String, site, game) -> void:
	if not DEEDS.has(key):
		return
	var flag: String = DEEDS[key][0]
	site.built = true
	game.cam = Camera3D.new()
	world.add_child(game.cam)
	game.cam.global_position = site.acts[0].at + Vector3(0, 1.0, 1.0)
	world.light.running = false
	world.light.set_hour(23.0)
	for time_ in 2:
		var before: int = game.progress.shards
		if key == "velodrome":                       # somebody a little faster than Josse
			game.runner = func() -> Vector3: return site.track(maxf(site.ride, 0.0) * 9.6, 0.5).origin
		if key == "carriere":
			for a in site.acts:
				a.do.call(game)
		else:
			site.acts[1 if key == "velodrome" else 0].do.call(game)
		var t := 0.0
		while t < DEEDS[key][1]:
			t += 0.05
			game.pass_time(0.05)
			site.update(game.cam, 0.05)
			if key == "coupole" and site.lens:
				site.lens.aim = site.lens.MARKS[int(t / 3.0) % 5]
				site.lens._process(0.05)
				if t > 20.0:
					site.lens.leave()
		await process_frame
		var got: int = game.progress.shards - before
		var state: Dictionary = game.progress.plus.get("lieux", {}).get(key, {})
		if time_ == 0:
			if not state.has(flag) or got <= 0:
				fault(key, "le geste « %s » ne laisse rien (%s, %d éclats)" % [site.acts[0].text, state, got])
			else:
				print("  geste : %s, %d éclats, « %s »" % [state, got, game.said])
		elif got != 0:
			fault(key, "le geste donne deux fois sa récompense")
	if not game.input_enabled:
		fault(key, "la main n’est pas rendue")
	game.cam.queue_free()


## The columns of rising air are free of our walls and cranes, nine metres round their mast.
func columns(key: String, site) -> void:
	for w: Dictionary in load("res://friches/plus/vent.gd").WELLS:
		if w.at.distance_to(site.place.at) > float(site.place.radius) + 60.0:
			continue
		var pipe := CylinderShape3D.new()
		pipe.radius = 9.0
		pipe.height = 56.0
		var ask := PhysicsShapeQueryParameters3D.new()
		ask.shape = pipe
		ask.transform.origin = Vector3(w.at.x, ground(w.at.x, w.at.y) + 6.0 + 28.0, w.at.y)
		var held := space.intersect_shape(ask, 4).filter(func(h: Dictionary) -> bool: return h.rid == site.body)
		if not held.is_empty():
			fault(key, "l’air montant « %s » est gêné par nos murs" % w.name)


## Stands for the game: friches.gd as the gestures know it.
class Game extends Node:
	var world
	var cam: Camera3D
	var progress := Save.new()
	var hunting := false
	var beasts := []
	var input_enabled := true
	var fade_target := 0.0
	var runner := Callable()
	var said := ""
	var pending := []

	func sfx(_name: String, _at := Vector3.INF, _db := 0.0) -> void:
		pass
	func notify(text: String, _tone := "") -> void:
		said = text
	func shake(_k: float) -> void:
		pass
	func bathe(_text := "") -> void:
		pass
	func vespers(_at: Vector3) -> void:
		pass
	func is_small(_b) -> bool:
		return true
	func here() -> Vector3:
		return runner.call() if runner.is_valid() else cam.global_position
	func set_playing(on: bool) -> void:
		input_enabled = on
	func later(seconds: float, what: Callable) -> void:
		pending.append([seconds, what])
	func pass_time(delta: float) -> void:
		for p in pending.duplicate():
			p[0] -= delta
			if p[0] <= 0.0:
				pending.erase(p)
				p[1].call()


class Save extends RefCounted:
	var shards := 0
	var plus := {}
	var cleared := []
	func save() -> void:
		pass


func around(site) -> Array:
	var out := []
	var r: float = site.place.radius + 6.0
	for k in 16:
		var d := Vector2.from_angle(k * TAU / 16.0) * r
		var x: float = site.place.at.x + d.x
		var z: float = site.place.at.y + d.y
		out.append(Vector3(x, ground(x, z), z))
	return out


## Ground of the map; in deep water the swimmer floats.
func ground(x: float, z: float) -> float:
	return maxf(world.atlas.height(x, z), world.atlas.WATER - 1.3)


func fits(p: Vector3) -> bool:
	fit.transform = Transform3D(Basis(), p + Vector3(0, HEIGHT * 0.5 + 0.08, 0))
	fit.motion = Vector3.ZERO
	return space.intersect_shape(fit, 1).is_empty()


## Where a body comes to rest over a floor: on the nose of the next step, it stands a little higher.
func rest(p: Vector3) -> Vector3:
	for lift: float in [0.0, 0.13, 0.26]:
		if fits(p + Vector3(0, lift, 0)):
			return p + Vector3(0, lift, 0)
	return Vector3.INF


func clear(a: Vector3, b: Vector3) -> bool:
	if a.distance_squared_to(b) < 1e-6:
		return true
	fit.transform = Transform3D(Basis(), a + Vector3(0, HEIGHT * 0.5 + 0.08, 0))
	fit.motion = b - a
	if space.cast_motion(fit)[0] < 0.995:
		return false
	# A capsule that already brushes a sheet is let through it: its spine must be free as well.
	var up := Vector3(0, HEIGHT - 0.1, 0) if b.y > a.y + 0.3 else Vector3(0, HEIGHT * 0.5, 0)
	beam.from = a + Vector3(0, HEIGHT * 0.5, 0)
	beam.to = b + up
	return space.intersect_ray(beam).is_empty()


## Floors of a column between two heights, from the top.
func floors(x: float, z: float, low: float, high: float) -> Array:
	var out := []
	var y := high
	var g := ground(x, z)
	for i in 8:
		beam.from = Vector3(x, y, z)
		beam.to = Vector3(x, maxf(low, g - 0.02), z)
		if beam.from.y <= beam.to.y + 0.01:
			break
		var hit := space.intersect_ray(beam)
		if hit.is_empty():
			break
		if absf(hit.normal.y) >= 0.68:
			var tilt := RADIUS * (1.0 / absf(hit.normal.y) - 1.0)
			out.append(hit.position.y + tilt)
		y = hit.position.y - 0.05
	if g >= low and g <= high:
		out.append(g)
	return out


func foot_of(w: Dictionary) -> Vector3:
	var p: Vector3 = w.center + w.normal * 0.6
	p.y = w.center.y - w.half_h
	return p


## Places where the climber can stand once over the top of a wall.
func heads_of(w: Dictionary) -> Array:
	var out := []
	var top: float = w.center.y + w.half_h
	for back in [0.55, 0.9, 1.3]:
		for s in [0.0, -0.45, 0.45]:
			var p: Vector3 = w.center - w.normal * back + w.side * s
			for y in floors(p.x, p.z, top - 0.9, top + 2.3):
				var q := rest(Vector3(p.x, y, p.z))
				if q != Vector3.INF:
					out.append(q)
	return out


func seek(site, starts: Array, goal: Vector3, ivy: bool, reach := 1.6) -> Dictionary:
	var found := {}
	for grid: float in GRIDS:
		CELL = grid
		var t := Time.get_ticks_msec()
		var tried := look(site, starts, goal, ivy, reach)
		if verbose:
			print("    maille %.1f : %s, %d positions, %d ms, au plus près %s à %.1f m" % [grid, tried.ok, tried.seen, Time.get_ticks_msec() - t, local(site, tried.near), tried.gap])
		if found.is_empty() or tried.ok or tried.gap < found.gap:
			found = tried
		if found.ok:
			break
	return found


func look(site, starts: Array, goal: Vector3, ivy: bool, reach := 1.6) -> Dictionary:
	var open := []                      # binary heap of [cost, position]
	var seen := {}
	var from := {}
	var best := INF
	var near: Vector3 = starts[0] if starts.size() else goal
	for s in starts:
		push(open, [cost(s, goal), s])
		seen[slot(s)] = true
	var walls := []
	for w in site.climb_walls:
		if ivy or not w.get("ivy", false):
			walls.append(w)
	var used := {}
	var count := 0
	while not open.is_empty() and count < EFFORT:
		var p: Vector3 = pop(open)[1]
		count += 1
		var gap := p.distance_to(goal)
		if gap < best:
			best = gap
			near = p
		if Vector2(p.x - goal.x, p.z - goal.z).length() < reach and p.y > goal.y - 1.7 and p.y < goal.y + 0.9:
			if verbose:
				trace(site, from, p)
			return {"ok": true, "near": p, "gap": gap, "seen": count}
		for i in walls.size():
			if used.has(i):
				continue
			var w: Dictionary = walls[i]
			var d: Vector3 = p - w.center
			var out: float = d.dot(w.normal)
			if out > 0.1 and out < 1.3 and absf(d.dot(w.side)) < w.half_w + 0.5 and p.y > w.center.y - w.half_h - 2.4 and p.y < w.center.y + w.half_h:
				used[i] = true
				for q in heads_of(w):
					if not seen.has(slot(q)):
						seen[slot(q)] = true
						from[slot(q)] = p
						push(open, [cost(q, goal), q])
		var edge := false
		for k in 8:
			var dir := Vector2([1, 1, 0, -1, -1, -1, 0, 1][k], [0, 1, 1, 1, 0, -1, -1, -1][k]) * CELL
			var x := p.x + dir.x
			var z := p.z + dir.y
			var nearest := false
			for y in floors(x, z, p.y - 14.0, p.y + PULL):
				var q := Vector3(x, y, z)
				if absf(y - p.y) < 0.9:
					nearest = true
				if seen.has(slot(q)):
					continue
				q = rest(q)
				if q == Vector3.INF or seen.has(slot(q)):
					continue
				if passes(p, q):
					seen[slot(q)] = true
					from[slot(q)] = p
					push(open, [cost(q, goal), q])
			edge = edge or not nearest
		if edge:                         # leap over a gap
			for k in 8:
				var way := Vector2.from_angle(k * TAU / 8.0)
				for far: float in [1.0, 1.5, 2.0, 3.0, 4.0]:
					var x := p.x + way.x * far
					var z := p.z + way.y * far
					for y in floors(x, z, p.y - 3.0, p.y + 0.9):
						var q := Vector3(x, y, z)
						if seen.has(slot(q)):
							continue
						q = rest(q)
						if q == Vector3.INF or seen.has(slot(q)):
							continue
						var a := p + Vector3(0, 1.0, 0)
						var b := Vector3(x, maxf(p.y, y) + 1.0, z)
						if clear(p, a) and clear(a, b) and clear(b, q):
							seen[slot(q)] = true
							from[slot(q)] = p
							push(open, [cost(q, goal), q])
	return {"ok": false, "near": near, "gap": best, "seen": count}


## Prints the last steps of a way that was found.
func trace(site, from: Dictionary, p: Vector3) -> void:
	var path := [local(site, p)]
	while from.has(slot(p)) and path.size() < 40:
		p = from[slot(p)]
		path.append(local(site, p))
	print("      chemin (à rebours) : ", " ".join(path))


func passes(p: Vector3, q: Vector3) -> bool:
	if not fits(q):
		return false
	var rise := q.y - p.y
	if absf(rise) <= STEP:
		var h := maxf(p.y, q.y)
		return clear(Vector3(p.x, h, p.z), Vector3(q.x, h, q.z))
	if rise > 0.0:
		var a := Vector3(p.x, q.y + 0.04, p.z)
		return clear(p, a) and clear(a, Vector3(q.x, a.y, q.z))
	var b := Vector3(q.x, p.y, q.z)
	return clear(p, b) and clear(b, q)


func slot(p: Vector3) -> Vector3i:
	return Vector3i(roundi(p.x / CELL), roundi(p.y / 0.35), roundi(p.z / CELL))


func cost(p: Vector3, goal: Vector3) -> float:
	return Vector2(p.x - goal.x, p.z - goal.z).length() + absf(p.y - goal.y) * 1.5


func push(heap: Array, item: Array) -> void:
	heap.append(item)
	var i := heap.size() - 1
	while i > 0:
		var up := (i - 1) >> 1
		if heap[up][0] <= heap[i][0]:
			break
		var t = heap[up]
		heap[up] = heap[i]
		heap[i] = t
		i = up


func pop(heap: Array) -> Array:
	var first: Array = heap[0]
	var last: Array = heap.pop_back()
	if heap.is_empty():
		return first
	heap[0] = last
	var i := 0
	while true:
		var c := i * 2 + 1
		if c >= heap.size():
			break
		if c + 1 < heap.size() and heap[c + 1][0] < heap[c][0]:
			c += 1
		if heap[i][0] <= heap[c][0]:
			break
		var t = heap[c]
		heap[c] = heap[i]
		heap[i] = t
		i = c
	return first
