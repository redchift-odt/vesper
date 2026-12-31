extends SceneTree
## Walks Le Refuge from end to end and tells whether everything holds.
##   godot --path outputs/VesperGodot --position 9000,9000 --resolution 320x180 --fixed-fps 120 -s res://friches/village_check.gd
##   (--headless works too, without the lights nor the time of the texture uploads; "-- map=<file.png>" draws what can be reached)
## 1. builds the village by slices and times each of them; 2. floods it with a body the size of the player
## (step 0.52 m, slope 48 degrees, ladders) from the point where the game begins; 3. sends real bodies along
## the paths found; 4. looks for a way out of the water every few metres; 5. counts lights, people, weight.
## Prints VILLAGE PASS or FAIL.

const CELL := 0.34
const RADIUS := 0.36
const TALL := 1.8
const STEP := 0.52
const RISE := 0.42                 # what a path may climb at once: less than the player can
const DROP := 0.85
const SPEED := 5.0
const SLICE := 6000                # microseconds: aim at 5, whatever else the machine is doing
var REACH := Vector2(74, 96)       # half size of the flooded ground


## The village, with a stopwatch on each of its pauses.
class Timed extends "res://friches/sites/refuge.gd":
	var slices: Array = []

	func note() -> void:
		var spent := Time.get_ticks_usec() - clock
		var line := "?"
		for f in get_stack():
			if not String(f.source).ends_with("village_check.gd"):
				line = "%s:%d" % [String(f.source).get_file().get_basename(), f.line]
				break
		slices.append([spent, line])

	func breath() -> void:
		note()
		await super()

	func turn() -> void:
		note()
		await super()

	func until(test: Callable) -> void:
		note()
		await super(test)


var world
var site
var space: PhysicsDirectSpaceState3D
var trunk := CapsuleShape3D.new()
var trial := PhysicsShapeQueryParameters3D.new()
var ray := PhysicsRayQueryParameters3D.new()
var center := Vector2.ZERO
var nodes: Array = []              # {p, from, link}: places where the body can stand
var cells := {}                    # Vector2i -> indices into nodes
var failures := 0


func _initialize() -> void:
	run.call_deferred()


func say(ok: bool, text: String) -> void:
	print(("  ok   " if ok else "  FAIL ") + text)
	failures += 0 if ok else 1


func run() -> void:
	var t0 := Time.get_ticks_msec()
	Engine.max_fps = 0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	world = load("res://friches/sites/preview.gd").new()
	root.add_child(world)
	var data = load("res://friches/atlas.gd").new()
	data.open()
	center = data.places.refuge.at
	world.open(center, 130.0)
	var cam := Camera3D.new()
	root.add_child(cam)
	cam.current = true
	cam.global_position = Vector3(center.x, 30, center.y + 90)
	site = Timed.new()
	site.begin(world, world.atlas.places.refuge)
	var t := Time.get_ticks_usec()
	site.plan()
	say(Time.get_ticks_usec() - t < SLICE, "plan en %.1f ms" % ((Time.get_ticks_usec() - t) / 1000.0))
	await process_frame
	site.clock = Time.get_ticks_usec()
	t = Time.get_ticks_msec()
	await site.build()
	site.note()
	site.built = true
	timing((Time.get_ticks_msec() - t) / 1000.0)
	contents()
	for i in 4:
		await physics_frame
	space = root.get_world_3d().direct_space_state
	trunk.radius = RADIUS + 0.03         # paths keep a hand's breadth from the walls
	trunk.height = TALL - STEP
	trial.shape = trunk
	trial.collision_mask = 1
	ray.collision_mask = 1
	t = Time.get_ticks_msec()
	flood(site.spots.spawn)
	print("  %d appuis atteints en %.1f s" % [nodes.size(), (Time.get_ticks_msec() - t) / 1000.0])
	var paths := targets()
	await walk(paths)
	water()
	await lights(cam)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("map="):
			draw(a.substr(4))
	print("VILLAGE %s (%d défauts, %d s)" % ["PASS" if failures == 0 else "FAIL", failures, (Time.get_ticks_msec() - t0) / 1000])
	quit(1 if failures else 0)


# ---------------------------------------------------------------- construction

func timing(seconds: float) -> void:
	var worst := {}
	for s in site.slices:
		worst[s[1]] = maxi(worst.get(s[1], 0), s[0])
	var lines := worst.keys()
	lines.sort_custom(func(a: String, b: String) -> bool: return worst[a] > worst[b])
	var over := lines.filter(func(l: String) -> bool: return worst[l] > SLICE)
	var text := ""
	for l in lines.slice(0, 6):
		text += "  %s %.1f ms" % [l, worst[l] / 1000.0]
	say(over.is_empty(), "construction par tranches en %.1f s, les plus longues :%s" % [seconds, text])


func contents() -> void:
	var weight := 0
	for folder in ["res://friches/models/village", "res://friches/models/village/props", "res://friches/tex/village", "res://friches/tex/village/props"]:
		for f in DirAccess.get_files_at(folder):
			if not f.ends_with(".import"):
				weight += FileAccess.get_file_as_bytes(folder + "/" + f).size()
	say(weight < 25e6, "poids %.1f Mo (25 au plus)" % (weight / 1e6))
	for key in ["board", "forge", "chest", "rack", "tent", "kitchen", "herbs", "maps", "library", "spawn", "spawn_yaw"]:
		if not site.spots.has(key):
			say(false, "service absent : " + key)
	say(site.title_view.has("eye") and site.title_view.has("target"), "vue de l'écran titre")
	say(site.relics.size() == 3 and site.vistas.size() == 2, "%d reliques, %d panoramas, %d récoltes, %d prises de grappin, %d échelles" % [site.relics.size(), site.vistas.size(), site.gather.size(), site.anchors.size(), site.climb_walls.size()])
	var good: bool = site.people.size() == 8
	for p in site.people:
		good = good and p.has_all(["name", "role", "at", "lines", "node"]) and p.lines.size() >= 3 and p.lines.size() <= 6 and is_instance_valid(p.node)
	say(good, "%d habitants avec nom, métier et répliques" % site.people.size())


# ---------------------------------------------------------------- where can one go

## Height of the floor under a point, or INF.
func floor_at(x: float, z: float, y: float, up := 0.95, down := DROP + 0.05) -> float:
	ray.from = Vector3(x, y + up, z)
	ray.to = Vector3(x, y - down, z)
	var hit := space.intersect_ray(ray)
	if hit.is_empty() or hit.normal.y < 0.66:
		return INF
	return hit.position.y


func free_at(p: Vector3) -> bool:
	trial.transform = Transform3D(Basis(), p + Vector3(0, STEP + trunk.height * 0.5 + 0.02, 0))
	return space.intersect_shape(trial, 1).is_empty()


## Nothing at knee height either.
func roomy(p: Vector3) -> bool:
	trial.transform = Transform3D(Basis(), p + Vector3(0, 0.22 + trunk.height * 0.5, 0))
	return space.intersect_shape(trial, 1).is_empty()


func cell_of(p: Vector3) -> Vector2i:
	return Vector2i(roundi((p.x - center.x) / CELL), roundi((p.z - center.y) / CELL))


func find(p: Vector3, reach: float, lift := 0.6) -> int:
	var c := cell_of(p)
	var n := ceili(reach / CELL)
	var best := -1
	var near := reach
	for i in range(-n, n + 1):
		for j in range(-n, n + 1):
			for k in cells.get(c + Vector2i(i, j), []):
				var q: Vector3 = nodes[k].p
				var d := Vector2(q.x - p.x, q.z - p.z).length()
				if absf(q.y - p.y) < lift and d < near:
					near = d
					best = k
	return best


func add(p: Vector3, from: int, link := false) -> void:
	var c := cell_of(p)
	for k in cells.get(c, []):
		if absf(nodes[k].p.y - p.y) < 0.45:
			return
	if not cells.has(c):
		cells[c] = []
	cells[c].append(nodes.size())
	nodes.append({"p": p, "from": from, "link": link})


func flood(start: Vector3, most := 1000000) -> void:
	var ladders := []
	for w in site.climb_walls:
		var out: Vector3 = w.normal
		var foot: Vector3 = w.center + out * 0.62
		foot.y = w.center.y - w.half_h
		var head: Vector3 = w.center - out * 0.62
		head.y = w.center.y + w.half_h
		ladders.append([foot, head])
	add(start, -1)
	# Clear ground first: a path only brushes past a low thing when there is no other way.
	var clear := [0]
	var tight := []
	var a := 0
	var b := 0
	while (a < clear.size() or b < tight.size()) and a + b < most:
		var i: int
		if a < clear.size():
			i = clear[a]
			a += 1
		else:
			i = tight[b]
			b += 1
		var p: Vector3 = nodes[i].p
		var c := cell_of(p)
		for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]:
			var q: Vector2i = c + d
			var x := center.x + q.x * CELL
			var z := center.y + q.y * CELL
			if absf(x - center.x) > REACH.x or absf(z - center.y) > REACH.y:
				continue
			var known := false
			for k in cells.get(q, []):
				known = known or absf(nodes[k].p.y - p.y) < 0.45
			if known:
				continue
			var y := floor_at(x, z, p.y)
			if y == INF or y - p.y > RISE or y < world.atlas.WATER - 1.1:
				continue
			var to := Vector3(x, y, z)
			if not free_at(to) or not free_at((p + to) * 0.5 + Vector3(0, absf(y - p.y) * 0.5, 0)):
				continue
			var before := nodes.size()
			add(to, i)
			if nodes.size() > before:
				(clear if roomy(to) else tight).append(before)
		for l in ladders:
			if Vector2(l[0].x - p.x, l[0].z - p.z).length() < 0.9 and absf(l[0].y - p.y) < 1.0:
				var y := floor_at(l[1].x, l[1].z, l[1].y, 0.6, 1.4)
				if y != INF and free_at(Vector3(l[1].x, y, l[1].z)):
					var before := nodes.size()
					add(Vector3(l[1].x, y, l[1].z), i, true)
					if nodes.size() > before:
						tight.append(before)


## Starts again from the goal: where do the two floods come closest?
func gap(goal: Vector3) -> String:
	var y := floor_at(goal.x, goal.z, goal.y, 0.6, 1.2)
	if y == INF:
		return " ; pas de sol au but"
	var start := Vector3(goal.x, y, goal.z)
	if not free_at(start):
		trial.transform = Transform3D(Basis(), start + Vector3(0, STEP + trunk.height * 0.5 + 0.02, 0))
		var points := space.collide_shape(trial, 4)
		return " ; but encombré, contact en " + (str(points[0].snappedf(0.01)) if points.size() else "?")
	var first := [nodes, cells]
	nodes = []
	cells = {}
	flood(start, 6000)
	var mine := nodes
	nodes = first[0]
	cells = first[1]
	var best := INF
	var text := " ; %d appuis depuis le but" % mine.size()
	var pair := []
	for n in mine:
		var k := find(n.p, 2.4, 2.6)
		if k >= 0:
			var d: float = n.p.distance_to(nodes[k].p)
			if d < best:
				best = d
				pair = [nodes[k].p, n.p]
	if pair.is_empty():
		var top: Dictionary = mine[0]
		for n in mine:
			if n.p.y < top.p.y:
				top = n
		return text + ", point le plus bas " + str(top.p.snappedf(0.01))
	var mid: Vector3 = (pair[0] + pair[1]) * 0.5
	mid.y = maxf(pair[0].y, pair[1].y)
	trial.transform = Transform3D(Basis(), mid + Vector3(0, STEP + trunk.height * 0.5 + 0.02, 0))
	return text + ", coupé entre %s et %s, contacts %s" % [pair[0].snappedf(0.01), pair[1].snappedf(0.01), space.collide_shape(trial, 6)]


func path_to(k: int) -> Array:
	var out := []
	while k >= 0:
		out.push_front(k)
		k = nodes[k].from
	return out


## Everything the brief wants to be reached on foot, with the name it is known by.
func targets() -> Array:
	var goals := []
	for key in ["board", "forge", "chest", "rack", "tent", "kitchen", "herbs", "maps", "library"]:
		if site.spots.has(key):
			goals.append([key, site.spots[key]])
	for kind in ["galerie", "vue_etoiles", "vue_poste", "vue_beffroi", "orangerie", "the", "lavoir", "jardin"]:
		for m in site.marks_of(kind):
			goals.append([kind, m.at])
	for m in site.doc.models:
		var f := Transform3D(Basis(Vector3.UP, m[4]), Vector3(m[1], m[2], m[3]) + site.shift)
		match m[0]:
			"pont_pierre":
				goals.append(["pont de pierre, rive ouest", f * Vector3(-7.6, 0.2, 0)])
				goals.append(["pont de pierre, rive est", f * Vector3(7.6, 0.2, 0)])
			"pont_lanternes":
				goals.append(["pont des lanternes", f * Vector3(0, 1.15, 0)])
			"beffroi":
				goals.append(["chemin du beffroi", f * Vector3(5.5, 5.5, 0)])
			"tram":
				goals.append(["serre du tram", f * Vector3(0, 0.63, 0)])
			"arche":
				goals.append(["arche du nord", Vector3(f.origin.x, world.atlas.height(f.origin.x, f.origin.z), f.origin.z)])
	for a in site.doc.anchors:                  # the footbridge hangs its hook 1.5 m above its boards
		var p: Vector3 = site.vec(a)
		if absf(p.y - (site.spots.board.y + 4.86)) < 0.35 and p.distance_to(site.on_axis(393.5) + Vector3(0, p.y, 0)) < 3.0:
			goals.append(["passerelle de fer", p - Vector3(0, 1.5, 0)])
	for q in [["route du nord-ouest", -22.0, 400.0], ["route de Port Azur", 82.0, 430.0], ["sentier du sud", -22.0, 440.0]]:
		goals.append([q[0], world.atlas.on_ground(Vector2(q[1], q[2]))])
	for r in site.relics:
		var k := find(r.at, 1.3, 1.6)
		say(k >= 0, "relique « %s » à portée de main" % r.title)
	for g in site.gather:
		var k := find(g.at, 1.2, 1.2)
		if k < 0:
			say(false, "récolte hors d'atteinte en (%.1f, %.1f, %.1f)" % [g.at.x, g.at.y, g.at.z])
	var paths := []
	for g in goals:
		var k := find(g[1], 1.0, 0.7)
		if k < 0:
			var around := find(g[1], 6.0, 3.0)
			say(false, "%s : aucun chemin vers (%.1f, %.1f, %.1f)%s%s" % [g[0], g[1].x, g[1].y, g[1].z, "" if around < 0 else ", on s'arrête en " + str(nodes[around].p.snappedf(0.1)), gap(g[1])])
		else:
			paths.append([g[0], path_to(k)])
	return paths


# ---------------------------------------------------------------- real bodies on these paths

func walker(at: Vector3) -> CharacterBody3D:
	var b := CharacterBody3D.new()
	var c := CollisionShape3D.new()
	var s := CapsuleShape3D.new()
	s.radius = RADIUS
	s.height = TALL
	c.shape = s
	c.position.y = TALL * 0.5
	b.add_child(c)
	b.collision_layer = 0
	b.collision_mask = 1
	b.floor_max_angle = deg_to_rad(48.0)
	b.floor_snap_length = 0.35
	root.add_child(b)
	b.global_position = at + Vector3(0, 0.05, 0)
	return b


func walk(paths: Array) -> void:
	var gang := []
	for p in paths:
		gang.append({"name": p[0], "path": p[1], "k": 0, "stuck": 0.0, "body": walker(nodes[p[1][0]].p), "done": false, "way": 0.0})
	var dt := 1.0 / Engine.physics_ticks_per_second
	var left := gang.size()
	for tick in 120 * 90:
		if left == 0:
			break
		await physics_frame
		for g in gang:
			if g.done:
				continue
			var b: CharacterBody3D = g.body
			var next: Dictionary = nodes[g.path[g.k]]
			if next.link:                       # a ladder: the player climbs it, this body does not
				b.global_position = next.p + Vector3(0, 0.05, 0)
				b.velocity = Vector3.ZERO
			var to: Vector3 = next.p - b.global_position
			to.y = 0
			if to.length() < 0.16:
				g.k += 1
				g.stuck = 0.0
				if g.k >= g.path.size():
					g.done = true
					left -= 1
					var gap := absf(b.global_position.y - next.p.y)
					say(gap < 0.6, "%s, à pied, %.0f m" % [g.name, g.way])
				continue
			var v := to.normalized() * minf(SPEED, to.length() / dt)
			if b.is_on_floor():
				step_up(b, v * dt)
			b.velocity = Vector3(v.x, b.velocity.y - 22.0 * dt if not b.is_on_floor() else -0.5, v.z)
			var before := b.global_position
			b.move_and_slide()
			var moved := Vector2(b.global_position.x - before.x, b.global_position.z - before.z).length()
			g.way += moved
			g.stuck += dt
			if g.stuck > 1.2:
				g.done = true
				left -= 1
				say(false, "%s : bloqué en %s après %.0f m, vers %s, contre %s" % [g.name, b.global_position.snappedf(0.01), g.way, next.p.snappedf(0.01), range(b.get_slide_collision_count()).map(func(i: int) -> Vector3: return b.get_slide_collision(i).get_position().snappedf(0.01))])
	for g in gang:
		if not g.done:
			say(false, "%s : trop long" % g.name)
		g.body.queue_free()


## The rule of player.gd (_step_up), so that a pass here is a pass in the game.
func step_up(b: CharacterBody3D, motion: Vector3) -> void:
	var length := motion.length()
	if length < 0.0004:
		return
	var dir := motion / length
	var here := b.global_transform
	var hit := KinematicCollision3D.new()
	if not b.test_move(here, dir * (length + 0.03), hit) or hit.get_normal().y > 0.67:
		return
	var up := STEP
	if b.test_move(here, Vector3.UP * STEP, hit):
		up = hit.get_travel().y
	if up < 0.03:
		return
	here.origin.y += up
	var ahead := dir * 0.17
	if b.test_move(here, ahead, hit):
		ahead = hit.get_travel()
		if ahead.length() < 0.05:
			return
	here.origin += ahead
	if not b.test_move(here, Vector3.DOWN * up, hit) or hit.get_normal().y < 0.55:
		return
	var rise := up + hit.get_travel().y
	if rise < 0.01 or rise > STEP:
		return
	ray.from = here.origin + dir * 0.12 + Vector3.UP * 0.3
	ray.to = here.origin + dir * 0.12 + Vector3.DOWN * (STEP + 0.3)
	var foot := space.intersect_ray(ray)
	if foot.is_empty() or foot.normal.y < 0.6:
		return
	b.global_position.y += rise + 0.004


# ---------------------------------------------------------------- water, lights, map

## Wherever the player falls in, a ladder or a flight of steps must be close and lead somewhere.
func water() -> void:
	var level: float = world.atlas.WATER
	var ways := []
	for w in site.climb_walls:
		if w.center.y - w.half_h > level + 0.2 or w.center.y + w.half_h < level + 1.5:
			continue
		var head: Vector3 = w.center - w.normal * 0.62
		var y := floor_at(head.x, head.z, w.center.y + w.half_h, 0.6, 1.4)
		var dry := y != INF and find(Vector3(head.x, y, head.z), 0.8) >= 0
		if dry:
			ways.append(w.center + w.normal * 0.6)
		else:
			say(false, "échelle qui ne mène nulle part en (%.1f, %.1f)" % [w.center.x, w.center.z])
	for n in nodes:                               # steps and beaches: a dry node right at the water's edge
		if n.p.y < level + 0.12 and n.p.y > level - 0.9:
			ways.append(n.p)
	var far := 0.0
	var where := 0.0
	for z in range(346, 506, 3):
		for d in [-3.8, 0.0, 3.8]:
			var p: Vector3 = site.on_axis(z) + Vector3(d, level, 0)
			var near := INF
			for w in ways:
				near = minf(near, Vector2(w.x - p.x, w.z - p.z).length())
			if near > far:
				far = near
				where = z
	say(far < 24.0, "sortir de l'eau : %d issues, la plus lointaine à %.0f m (z = %.0f)" % [ways.size(), far, where])


## Never more than twelve lights with a reach, day or night.
func lights(cam: Camera3D) -> void:
	var worst := 0
	for hour in [13.0, 23.0]:
		if world.light.has_method("set_hour"):
			world.light.set_hour(hour)
		for key in ["spawn", "board", "forge", "tent", "maps"]:
			cam.global_position = site.spots[key] + Vector3(0, 1.6, 0)
			for i in 90:
				site.update(cam, 1.0 / 60.0)
			var count := 0
			for l in site.host.find_children("*", "Light3D", true, false):
				if l.visible and l.light_energy > 0.0 and (not l.distance_fade_enabled or l.global_position.distance_to(cam.global_position) < l.distance_fade_begin + l.distance_fade_length):
					count += 1
			worst = maxi(worst, count)
		await process_frame
	say(worst <= 12 and worst > 0, "%d lumières à la fois au plus" % worst)


## Plan of what was reached: brighter = higher.
func draw(path: String) -> void:
	var w := int(REACH.x * 2.0 / CELL) + 2
	var h := int(REACH.y * 2.0 / CELL) + 2
	var image := Image.create_empty(w, h, false, Image.FORMAT_RGB8)
	for n in nodes:
		var c := cell_of(n.p) + Vector2i(w / 2, h / 2)
		var k := clampf((n.p.y + 2.0) / 12.0, 0.0, 1.0)
		if c.x >= 0 and c.y >= 0 and c.x < w and c.y < h:
			image.set_pixel(c.x, c.y, Color(0.25 + k, 0.45 + k * 0.4, 0.7 - k * 0.6))
	image.resize(w * 3, h * 3, Image.INTERPOLATE_NEAREST)
	image.save_png(path)
