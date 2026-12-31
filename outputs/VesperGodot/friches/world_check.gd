extends SceneTree
## Headless check of the Les Friches world, in three parts that can run side by side (about half a minute each):
##   godot --headless --path outputs/VesperGodot -s res://friches/world_check.gd -- part=nav      ways, services, finds
##   ... part=city       what a hunter reaches on foot in the old city, from the old camp
##   ... part=village    the same in Le Refuge, from where the hunter wakes up
## Without part=, all three in a row. [q=0|1|2]. The rest of the great map: stream_check.gd.

var world
var failures: PackedStringArray = []


func _initialize() -> void:
	call_deferred("run")


## Places a hunter can stand on, on a 1 m grid: Vector3i(x, z, y in half metres) -> Vector3.
var reached := {}
var grid := {}           # Vector2i -> [Vector3]
var climbed := {}        # ivy wall -> where it leads (null: nowhere)
var summit := 0.0
var middle := Vector2.ZERO      # the flood stays around this point
var reach_limit := 150.0


func flood(space: PhysicsDirectSpaceState3D, start: Vector3) -> void:
	var body := CapsuleShape3D.new()
	body.radius = 0.3
	body.height = 1.7
	var stand := PhysicsShapeQueryParameters3D.new()
	stand.shape = body
	stand.collision_mask = 1
	var ray := PhysicsRayQueryParameters3D.new()
	ray.collision_mask = 1
	var foot := {}       # cells in front of an ivy wall -> walls
	for w in world.climb_walls:
		if Vector2(w.center.x, w.center.z).distance_to(middle) > reach_limit * 1.5:
			continue
		for k in range(-2, 3):
			var p: Vector3 = w.center + w.normal * 0.7 + w.side * w.half_w * 0.4 * k
			for c in [Vector2i(floori(p.x), floori(p.z)), Vector2i(floori(p.x + w.normal.x * 0.6), floori(p.z + w.normal.z * 0.6))]:
				foot.get_or_add(c, {})[w] = true
	var queue := [start]
	reached[key(start)] = start
	var i := 0
	while i < queue.size():
		var p: Vector3 = queue[i]
		i += 1
		var cell := Vector2i(floori(p.x), floori(p.z))
		grid.get_or_add(cell, []).append(p)
		summit = maxf(summit, p.y)
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var x := cell.x + d.x + 0.5
			var z := cell.y + d.y + 0.5
			if maxf(absf(x - middle.x), absf(z - middle.y)) > reach_limit:
				continue
			for reach: float in [1.85, 0.7]:
				ray.from = Vector3(x, p.y + reach, z)
				ray.to = Vector3(x, p.y - 12.0, z)
				var h := space.intersect_ray(ray)
				if h.is_empty() or h.normal.y < 0.55:
					continue
				var q: Vector3 = h.position
				if reached.has(key(q)):
					continue
				var level := maxf(p.y, q.y) + 1.0
				ray.from = Vector3(p.x, level, p.z)
				ray.to = Vector3(x, level, z)
				if not space.intersect_ray(ray).is_empty():
					continue
				stand.transform = Transform3D(Basis(), q + Vector3(0, 1.25 - 0.3 * h.normal.y, 0))
				if space.intersect_shape(stand, 1).is_empty():
					reached[key(q)] = q
					queue.append(q)
		for w in foot.get(cell, {}):
			var top: float = w.center.y + w.half_h
			if p.y > top or p.y < w.center.y - w.half_h - 1.8:
				continue
			foot[cell].erase(w)
			if climbed.get(w) != null:
				continue
			climbed[w] = null
			for inside: float in [0.7, 1.3, 2.0]:
				ray.from = w.center + Vector3.UP * (w.half_h + 1.6) - w.normal * inside
				ray.to = ray.from + Vector3.DOWN * 7.0
				var h := space.intersect_ray(ray)
				if h.is_empty():
					continue
				stand.transform = Transform3D(Basis(), h.position + Vector3(0, 0.95, 0))
				if space.intersect_shape(stand, 1).is_empty():
					climbed[w] = h.position
					if not reached.has(key(h.position)):
						reached[key(h.position)] = h.position
						queue.append(h.position)


func key(p: Vector3) -> Vector3i:
	return Vector3i(floori(p.x), floori(p.z), roundi(p.y * 2.0))


func near(at: Vector3, distance: float) -> bool:
	for dx in range(-3, 4):
		for dz in range(-3, 4):
			for p: Vector3 in grid.get(Vector2i(floori(at.x) + dx, floori(at.z) + dz), []):
				if p.distance_to(at) < distance:
					return true
	return false


func check(ok: bool, what: String) -> void:
	if not ok:
		failures.append(what)
		print("  FAIL ", what)


## The finds of the world around the point of the current flood.
func here(at: Vector3) -> bool:
	return maxf(absf(at.x - middle.x), absf(at.z - middle.y)) < reach_limit


func flood_from(space: PhysicsDirectSpaceState3D, start: Vector3, center: Vector2, limit: float) -> void:
	reached.clear()
	grid.clear()
	climbed.clear()
	summit = 0.0
	middle = center
	reach_limit = limit
	var t := Time.get_ticks_msec()
	flood(space, start)
	print("  hunter's reach: %d places, up to %.0f m high (%d ms)" % [reached.size(), summit, Time.get_ticks_msec() - t])


func run() -> void:
	var quality := 1
	var part := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("q="):
			quality = int(a.substr(2))
		elif a.begins_with("part="):
			part = a.substr(5)
	var stage := Node3D.new()
	root.add_child(stage)
	world = load("res://friches/world.gd").new()
	stage.add_child(world)
	var t0 := Time.get_ticks_usec()
	world.build(quality)
	print("world build: %.0f ms (quality %d)" % [(Time.get_ticks_usec() - t0) / 1000.0, quality])
	# The village is built at once, but some places take a breath between two pieces.
	for i in 600:
		var home = world.sites.find(world.VILLAGE)
		if home == null or home.built:
			break
		await process_frame
	await physics_frame
	await physics_frame
	var space: PhysicsDirectSpaceState3D = stage.get_world_3d().direct_space_state
	if part in ["", "nav"]:
		ways_and_data(space)
	if part in ["", "city"]:
		city(space)
	if part in ["", "village"]:
		village(space)
	print("WORLD %s %s" % ["PASS" if failures.is_empty() else "FAIL (%d)" % failures.size(), part])
	quit(0 if failures.is_empty() else 1)


func ways_and_data(space: PhysicsDirectSpaceState3D) -> void:
	# Navigation: every pair of hunting zones is linked by streets; camp and village are forbidden.
	var zones := []
	for z in world.ZONES:
		if z.key != "camp":
			zones.append(z)
	for i in zones.size():
		for j in range(i + 1, zones.size()):
			var a: Vector2 = zones[i].center
			var b: Vector2 = zones[j].center
			var path: PackedVector3Array = world.route(Vector3(a.x, 0, a.y), Vector3(b.x, 0, b.y))
			print("  route %-8s -> %-8s %3d cells" % [zones[i].key, zones[j].key, path.size()])
			check(path.size() > 1, "route %s -> %s" % [zones[i].key, zones[j].key])
			for p in path:
				if Vector2(p.x, p.z).distance_to(world.terrain.CAMP) < 28.0:
					check(false, "route %s -> %s crosses the camp" % [zones[i].key, zones[j].key])
					break
	var camp: Vector2 = world.terrain.CAMP
	var home: Vector2 = world.atlas.places[world.VILLAGE].at
	for p: Vector2 in [camp, home]:
		check(not world.walkable(Vector3(p.x, 0, p.y)), "%s must be forbidden to monsters" % p)
		check(world.route(Vector3(p.x, 0, p.y), Vector3(0, 0, 40)).is_empty(), "no route out of %s" % p)

	# Services: present, on something solid, not inside a prop, at the village once it is built.
	var site = world.sites.find(world.VILLAGE)
	var built: bool = site != null and site.built
	check(world.porte_points.has("spawn"), "the old camp keeps its own points")
	for points: Dictionary in ([world.camp_points, world.porte_points] if built else [world.porte_points]):
		var label := "village" if points == world.camp_points and built else "old camp"
		for key in ["spawn", "board", "forge", "chest", "tent", "rack", "fire"]:
			check(points.has(key), "%s: point %s exists" % [label, key])
			if points.has(key):
				stand_there(space, points[key], "%s: point %s" % [label, key])
		check(points.has("spawn_yaw"), "%s: point spawn_yaw exists" % label)
		# The hunter wakes up with nothing tall in front.
		if points.has("spawn") and points.has("spawn_yaw"):
			var eye: Vector3 = points.spawn + Vector3(0, 1.65, 0)
			var ahead := Vector3(-sin(points.spawn_yaw), 0, -cos(points.spawn_yaw))
			var open := 0
			for k in range(-3, 4):
				var d := ahead.rotated(Vector3.UP, deg_to_rad(k * 6.0))
				open += int(space.intersect_ray(PhysicsRayQueryParameters3D.create(eye, eye + d * 22.0, 1)).is_empty())
			check(open >= (4 if label == "village" else 6), "%s: open view from the spawn point (%d/7)" % [label, open])

	# Water: the sea everywhere below its level, nothing on dry land.
	var lake: Vector2 = world.terrain.LAKE
	check(is_equal_approx(world.water_at(lake.x, lake.y), world.terrain.WATER), "water_at() in the basin")
	check(world.water_at(0.0, 40.0) == -INF, "water_at() on dry land")

	# Exploration data.
	check(world.ruins.climb_walls.size() >= 20, "ivy walls (%d)" % world.ruins.climb_walls.size())
	var climb_ok := 0
	for w in world.climb_walls:
		if world.climbable(w.center + w.normal * 0.3, w.normal):
			climb_ok += 1
	check(climb_ok == world.climb_walls.size(), "climbable() on every ivy wall (%d/%d)" % [climb_ok, world.climb_walls.size()])
	check(not world.climbable(Vector3(0, 1, 80), Vector3(0, 0, 1)), "open ground is not climbable")
	check(world.anchors.size() >= 60, "grapple anchors (%d)" % world.anchors.size())
	var items := {}
	for n in world.gather_nodes:
		items[n.item] = items.get(n.item, 0) + 1
	for item in ["herbe_soin", "champignon_bleu", "cuivre_rouille", "cristal_eau", "miel_sauvage"]:
		check(items.get(item, 0) >= 4, "gather nodes %s (%d)" % [item, items.get(item, 0)])
	for i in [0, world.gather_nodes.size() - 1]:
		world.harvest(i)
		check(not world.gather_nodes[i].ready, "harvest(%d) clears ready" % i)
		world.regrow(i)
		check(world.gather_nodes[i].ready, "regrow(%d) sets ready" % i)
	check(world.relics.size() >= 8, "relics (%d)" % world.relics.size())
	var ids := {}
	for r in world.relics:
		check(r.title != "" and r.text != "", "relic %s has a text" % r.id)
		check(not ids.has(r.id), "relic %s is there once" % r.id)
		ids[r.id] = true
	check(world.vistas.size() >= 5, "vistas (%d)" % world.vistas.size())
	print("  %d ivy walls, %d anchors, %d gather nodes, %d relics, %d vistas" % [
		world.climb_walls.size(), world.anchors.size(), world.gather_nodes.size(), world.relics.size(), world.vistas.size()])


## Something solid right under the point, and room for a hunter.
func stand_there(space: PhysicsDirectSpaceState3D, p: Vector3, what: String) -> void:
	var under := space.intersect_ray(PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.5, 0), p - Vector3(0, 0.6, 0), 1))
	check(not under.is_empty(), what + " stands on something")
	if under.is_empty():
		return
	check(under.normal.y > 0.85, what + " on gentle ground")
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.35
	capsule.height = 1.6
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = capsule
	query.collision_mask = 1
	query.transform = Transform3D(Basis(), under.position + Vector3(0, 1.0, 0))
	var blocked := false
	for h in space.intersect_shape(query, 4):
		if not h.collider is StaticBody3D:   # the terrain is the only StaticBody3D node
			blocked = true
	check(not blocked, what + " is free of props")


## Relics, lookouts, ivy and finds around the flood can be reached on foot, by mantling or by climbing.
func finds(space: PhysicsDirectSpaceState3D) -> void:
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.35
	capsule.height = 1.6
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = capsule
	query.collision_mask = 1
	for r in world.relics:
		if here(r.at):
			check(near(r.at, 2.5), "relic within reach: %s %s" % [r.title, r.at])
	var count := 0
	for v in world.vistas:
		if here(v.at):
			count += 1
			check(near(v.at, 2.5), "vista within reach: %s %s" % [v.name, v.at])
			query.transform = Transform3D(Basis(), v.at + Vector3(0, 1.0, 0))
			check(space.intersect_shape(query, 1).is_empty(), "standing room at vista %s" % v.name)
	check(count <= 7, "no more than 7 vistas in one place (%d)" % count)
	# Every column of ivy starts within reach and ends on a floor.
	var dead := 0
	for w in world.climb_walls:
		if not here(w.center):
			continue
		var foot_ok: bool = climbed.has(w)
		if not foot_ok or climbed[w] == null:
			dead += 1
			print("    ivy wall %s at %s, %.0f m high" % ["ends nowhere" if foot_ok else "starts out of reach", w.center.snapped(Vector3.ONE * 0.1), w.half_h * 2.0])
	check(dead == 0, "ivy walls lead somewhere (%d do not)" % dead)
	var lost := 0
	for n in world.gather_nodes:
		if here(n.at) and not near(n.at, 2.5):
			lost += 1
			print("    out of reach: ", n.kind, " ", n.at)
	check(lost == 0, "gather nodes within reach (%d lost)" % lost)


func city(space: PhysicsDirectSpaceState3D) -> void:
	flood_from(space, world.porte_points.spawn, Vector2.ZERO, 150.0)
	finds(space)
	for l in world.explore.LOOKOUTS:
		for v in world.vistas:
			if v.name == l[3]:
				check(v.at.y > l[1] - 2.0, "vista %s stands on its roof (%.1f m, planned %.1f)" % [v.name, v.at.y, l[1]])
	for b in world.ruins.bridges:
		check(near(b[0], 2.0) and near(b[1], 2.0), "rooftop link within reach %s -> %s" % b)


func village(space: PhysicsDirectSpaceState3D) -> void:
	var site = world.sites.find(world.VILLAGE)
	if site == null or not site.built:
		print("  village not there yet")
		return
	flood_from(space, world.camp_points.spawn, site.place.at, float(site.place.radius) + 20.0)
	finds(space)
	for key in ["board", "forge", "chest", "tent", "rack", "fire"]:
		if world.camp_points.has(key):
			check(near(world.camp_points[key], 2.5), "%s on foot from the bed" % key)
