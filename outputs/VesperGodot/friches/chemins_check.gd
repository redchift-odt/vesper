extends "res://friches/village_check.gd"
## One of the abandoned places along the paths, set down in the true world with its trees and its grass.
##   godot --path outputs/VesperGodot --position 9000,9000 --resolution 320x180 --fixed-fps 120 -s res://friches/chemins_check.gd -- ecole
## Times each slice of its building, weighs it, floods it with a body the size of the player, sends real bodies to its
## rooms, its lookout, its relic and its finds, counts the ways up, rings the bell of the school. Prints LIEU PASS or FAIL.

const LONGEST := 25000             # microseconds: the longest slice a place may take from the game
const HEAVIEST := 6.0e6            # bytes, models and lamplight of the place alone
const KEYS := ["relais", "lilas", "ecole", "terminus", "roulottes"]


func run() -> void:
	var t0 := Time.get_ticks_msec()
	Engine.max_fps = 0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var key := ""
	for a in OS.get_cmdline_user_args():
		if a in KEYS:
			key = a
	if key == "":
		print("LIEU FAIL : dire lequel, parmi ", KEYS)
		quit(1)
		return
	world = load("res://friches/world.gd").new()
	root.add_child(world)
	world.build(2)
	var place: Dictionary = world.atlas.places[key]
	center = place.at
	REACH = Vector2(place.radius + 7.0, place.radius + 7.0)
	var cam := Camera3D.new()
	root.add_child(cam)
	cam.current = true
	cam.global_position = world.atlas.on_ground(center) + Vector3(place.radius + 8.0, 9.0, place.radius + 8.0)
	cam.look_at(world.atlas.on_ground(center) + Vector3(0, 3, 0))
	site = stopwatch(key).new()
	site.begin(world, place)
	var t := Time.get_ticks_usec()
	site.plan()
	var spent := Time.get_ticks_usec() - t
	say(spent < 5000, "plan en %.1f ms" % (spent / 1000.0))
	for i in 3:
		await process_frame
	site.clock = Time.get_ticks_usec()
	t = Time.get_ticks_msec()
	await site.build()
	site.note()
	site.built = true
	timing((Time.get_ticks_msec() - t) / 1000.0)
	contents()
	for i in 6:
		await physics_frame
	space = root.get_world_3d().direct_space_state
	trunk.radius = RADIUS + 0.03
	trunk.height = TALL - STEP
	trial.shape = trunk
	trial.collision_mask = 1
	ray.collision_mask = 1
	var start: Vector3 = site.marks_of("depart")[0].at
	flood(start)
	print("  %d appuis atteints" % nodes.size())
	ways_up(start)
	var paths := targets()
	await walk(paths)
	await bell()
	for i in 20:
		await process_frame
	print("  de loin : %.2f M triangles, %d appels, tout le monde compris" % [RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
	for a in OS.get_cmdline_user_args():
		if a.begins_with("map="):
			draw(a.substr(4))
	print("LIEU %s %s (%d défauts, %d s)" % [key, "PASS" if failures == 0 else "FAIL", failures, (Time.get_ticks_msec() - t0) / 1000])
	quit(1 if failures else 0)


## The script of the place, with a stopwatch on each of its pauses.
func stopwatch(key: String) -> GDScript:
	var s := GDScript.new()
	s.source_code = """extends "res://friches/sites/%s.gd"
var slices: Array = []

func note() -> void:
	var spent := Time.get_ticks_usec() - clock
	var line := "?"
	for f in get_stack():
		var file := String(f.source)
		if file.begins_with("res://") and not file.ends_with("_check.gd"):
			line = "%%s:%%d" %% [file.get_file().get_basename(), f.line]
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
""" % key
	s.reload()
	return s


func timing(seconds: float) -> void:
	var worst := {}
	for s in site.slices:
		worst[s[1]] = maxi(worst.get(s[1], 0), s[0])
	var lines := worst.keys()
	lines.sort_custom(func(a: String, b: String) -> bool: return worst[a] > worst[b])
	var text := ""
	for l in lines.slice(0, 5):
		text += "  %s %.1f ms" % [l, worst[l] / 1000.0]
	say(worst[lines[0]] < LONGEST, "construction par tranches en %.1f s, les plus longues :%s" % [seconds, text])


func contents() -> void:
	var weight := 0
	for folder in ["res://friches/models/chemins/" + site.key, "res://friches/tex/chemins/" + site.key]:
		for f in DirAccess.get_files_at(folder):
			if not f.ends_with(".import"):
				weight += FileAccess.get_file_as_bytes(folder + "/" + f).size()
	say(weight < HEAVIEST, "poids %.1f Mo (6 au plus)" % (weight / 1e6))
	say(site.relics.size() >= 1 and site.vistas.size() >= 1 and site.gather.size() >= 3 and site.anchors.size() >= 2, "%d reliques, %d panoramas, %d récoltes, %d prises de grappin, %d murs à grimper" % [site.relics.size(), site.vistas.size(), site.gather.size(), site.anchors.size(), site.climb_walls.size()])
	var kept: Array = site.doc.lamps.filter(func(l: Array) -> bool: return l[4] == 1)
	say(kept.size() == 1, "%d lampe allumée" % kept.size())
	say(site.doc.skyline.size() >= 1, "silhouette de loin : %d volumes" % site.doc.skyline.size())


## At least two ways to the high point: on foot, by a ladder or by the ivy, with the grappling hook.
func ways_up(start: Vector3) -> void:
	for v in site.vistas:
		var ways := []
		var first := [nodes, cells]
		var ladders: Array = site.climb_walls
		var none: Array = []
		nodes = []
		cells = {}
		site.climb_walls = none
		flood(start)
		if find(v.at, 1.6, 1.2) >= 0:
			ways.append("à pied")
		site.climb_walls = ladders
		nodes = first[0]
		cells = first[1]
		for w in ladders:
			var head: Vector3 = w.center - w.normal * 0.62
			var y := floor_at(head.x, head.z, w.center.y + w.half_h, 0.6, 1.4)
			if w.half_w < 0.8 and y != INF and find(Vector3(head.x, y, head.z), 0.9) >= 0:
				ways.append("échelle en (%.0f, %.0f)" % [w.center.x - center.x, w.center.z - center.y])
			elif w.half_w >= 0.8 and w.center.distance_to(v.at) < 9.0:
				ways.append("lierre")
		for a in site.anchors:
			if a.distance_to(v.at) < 9.0:
				ways.append("grappin")
				break
		say(find(v.at, 1.6, 1.2) >= 0 and ways.size() >= 2, "panorama « %s » à %.1f m : %s" % [v.name, v.at.y - start.y, ", ".join(ways)])


func targets() -> Array:
	var goals := []
	for m in site.marks_of("but"):
		goals.append([m.name, m.at])
	for v in site.vistas:
		goals.append([v.name, v.at])
	for a in site.acts:
		var k := find(a.at, a.get("reach", 2.8) * 0.8, 2.0)
		say(k >= 0, "geste « %s » à portée" % a.text)
	for r in site.relics:
		say(find(r.at, 1.3, 1.6) >= 0, "relique « %s » à portée de main" % r.title)
	for g in site.gather:
		if find(g.at, 1.3, 1.2) < 0:
			say(false, "récolte %s hors d'atteinte en (%.1f, %.1f, %.1f)" % [g.item, g.at.x - center.x, g.at.y, g.at.z - center.y])
	var paths := []
	for g in goals:
		var k := find(g[1], 1.0, 0.7)
		if k < 0:
			var around := find(g[1], 6.0, 3.0)
			var here := Vector3(center.x, 0, center.y)
			say(false, "%s : aucun chemin vers %s%s%s" % [g[0], (g[1] - here).snappedf(0.1), "" if around < 0 else ", on s'arrête en " + str((nodes[around].p - here).snappedf(0.1)), gap(g[1])])
		else:
			paths.append([g[0], path_to(k)])
	return paths


## A gesture must be seen: the bell swings, then comes back to rest.
func bell() -> void:
	for a in site.acts:
		if not site.moving.has("cloche"):
			continue
		var rest: Vector3 = site.moving.cloche.global_basis.y
		a.do.call(null)
		var most := 0.0
		for i in 240:
			site.move(1.0 / 60.0, i / 60.0)
			most = maxf(most, rest.angle_to(site.moving.cloche.global_basis.y))
		for i in 1500:
			site.move(1.0 / 60.0, 4.0 + i / 60.0)
		say(most > 0.4 and rest.angle_to(site.moving.cloche.global_basis.y) < 0.05, "« %s » : balancement de %.0f degrés, puis repos" % [a.text, rad_to_deg(most)])
	await process_frame
