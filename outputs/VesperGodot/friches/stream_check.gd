extends SceneTree
## Does the great map keep up with the hunter? Cases, each about half a minute, the first two on their own
## (they measure time), the others side by side:
##   godot --path outputs/VesperGodot --position 9000,9000 --resolution 1920x1080 -s res://friches/stream_check.gd -- case=glide [way=forest]
##   ... case=hook [way=...]      the same crossing at 30 m/s, low between the trees
##   godot --headless --path outputs/VesperGodot -s res://friches/stream_check.gd -- case=roads
##   ... case=ground              the ground is solid all over the map, and where the picture shows it
##   ... case=nav                 the beasts' ways, their cost, what they reach
## Ends with STREAM PASS or STREAM FAIL and its reasons.

const WAYS := {
	"forest": [Vector2(-300, 60), Vector2(-560, -40), Vector2(-700, -230), Vector2(-820, -60)],
	"marsh": [Vector2(-330, 640), Vector2(-520, 640), Vector2(-680, 560), Vector2(-820, 640)],
	"coast": [Vector2(420, 470), Vector2(600, 520), Vector2(760, 560), Vector2(840, 420)],
	"highland": [Vector2(-60, -430), Vector2(-120, -600), Vector2(-300, -680), Vector2(-420, -560)],
	"rust": [Vector2(400, -240), Vector2(560, -340), Vector2(700, -440), Vector2(800, -300)],
	"village": [Vector2(0, 230), Vector2(30, 420), Vector2(160, 520), Vector2(300, 460)],
}

var world
var args := {}
var faults: PackedStringArray = []


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	call_deferred("run")


func run() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var clock := Time.get_ticks_msec()
	world = load("res://friches/world.gd").new()
	root.add_child(world)
	world.build(int(args.get("q", "2")))
	world.light.running = false
	var loaded := (Time.get_ticks_msec() - clock) / 1000.0
	print("chargement du monde : %.1f s" % loaded)
	expect(loaded < 12.0, "chargement %.1f s (12 au plus)" % loaded)
	await physics_frame
	await physics_frame
	match args.get("case", "ground"):
		"glide":
			await cross(15.0, 24.0, 22.0)
		"hook":
			await cross(30.0, 9.0, 20.0)
		"roads":
			await roads()
		"nav":
			await ways()
		_:
			await ground()
	print("STREAM %s %s" % ["PASS" if faults.is_empty() else "FAIL", args.get("case", "ground")])
	for f in faults:
		print("  - ", f)
	world.queue_free()
	await process_frame
	quit(0 if faults.is_empty() else 1)


func expect(ok: bool, text: String) -> void:
	if not ok:
		faults.append(text)


# ---------------------------------------------------------------- crossing the map

## Along the points of a way, there and back if the time allows.
func place_on(way: Array, s: float) -> Vector2:
	var total := 0.0
	for k in way.size() - 1:
		total += way[k].distance_to(way[k + 1])
	s = pingpong(s, total)
	for k in way.size() - 1:
		var d: float = way[k].distance_to(way[k + 1])
		if s <= d:
			return way[k].lerp(way[k + 1], s / d)
		s -= d
	return way[-1]


func cross(speed: float, up: float, seconds: float) -> void:
	var names: Array = [args.way] if args.has("way") else ["forest", "coast"]
	var camera := Camera3D.new()
	camera.fov = 75
	camera.near = 0.05
	root.add_child(camera)
	camera.current = true
	var space: PhysicsDirectSpaceState3D = world.get_world_3d().direct_space_state
	for name: String in names:
		var way: Array = WAYS[name]
		var frames := PackedFloat32Array()
		var works := PackedFloat32Array()
		var holes := 0
		var s := 0.0
		var y := INF
		var spent := 0.0
		var last := Time.get_ticks_usec()
		var before := pipelines()
		var warm := 2.5                     # shaders are compiled during the first seconds
		while spent < seconds / names.size() + warm:
			await process_frame
			var now := Time.get_ticks_usec()
			var delta := minf((now - last) / 1e6, 0.1)
			if spent > warm:
				frames.append((now - last) / 1000.0)
				if (now - last) > 40000:
					print("  à-coup %.0f ms à %s (%.0f s), lieux à bâtir ou à charger : %s ; %d pipelines compilées depuis le départ" % [(now - last) / 1000.0, place_on(way, s).round(), spent, world.sites.get("busy"), pipelines() - before])
			last = now
			spent += delta
			if spent > warm:
				s += speed * delta
			var p := place_on(way, s)
			var ahead := place_on(way, s + 12.0)
			var floor_y: float = maxf(world.terrain.height(p.x, p.y), world.terrain.WATER)
			y = floor_y + up if y == INF else lerpf(y, floor_y + up, 1.0 - exp(-delta * 1.5))
			camera.position = Vector3(p.x, y, p.y)
			camera.look_at(Vector3(ahead.x, y - 2.0, ahead.y))
			var t := Time.get_ticks_usec()
			world.update_fx(camera, delta)
			if spent > warm:
				works.append((Time.get_ticks_usec() - t) / 1000.0)
			# A second ahead of the hunter the ground must already bear weight.
			var q := place_on(way, s + speed)
			var h: float = world.terrain.height(q.x, q.y)
			var ray := PhysicsRayQueryParameters3D.create(Vector3(q.x, h + 0.6, q.y), Vector3(q.x, h - 1.5, q.y), 1)
			if space.intersect_ray(ray).is_empty():
				ray.from += Vector3(0.03, 0, 0.02)          # not along the very edge of two triangles
				ray.to += Vector3(0.03, 0, 0.02)
				if space.intersect_ray(ray).is_empty():
					holes += 1
		report(name, speed, frames, works, holes)
	camera.queue_free()


func report(name: String, speed: float, frames: PackedFloat32Array, works: PackedFloat32Array, holes: int) -> void:
	var sorted := frames.duplicate()
	sorted.sort()
	var n := sorted.size()
	var mean := 0.0
	for f in frames:
		mean += f / n
	# A hitch is a frame that lasts much longer than the ones around it.
	var hitch := 0.0
	for i in range(3, n - 3):
		var around := frames.slice(i - 3, i) + frames.slice(i + 1, i + 4)
		around.sort()
		hitch = maxf(hitch, frames[i] - around[3])
	works.sort()
	var tail: float = sorted[int(n * 0.99)]
	print("%s à %d m/s : %d images, moyenne %.2f ms (%d i/s), 99e centile %.2f, pire %.2f, à-coup %.2f ; suivi du monde médiane %.2f, 99e %.2f, pire %.2f ms ; trous %d" % [
		name, speed, n, mean, 1000.0 / mean, tail, sorted[-1], hitch, works[works.size() / 2], works[int(works.size() * 0.99)], works[-1], holes])
	expect(mean < 16.6, "%s à %d m/s : %.1f ms par image" % [name, speed, mean])
	expect(tail < 16.6, "%s à %d m/s : 99e centile %.1f ms" % [name, speed, tail])
	expect(hitch <= 8.0, "%s à %d m/s : à-coup de %.1f ms" % [name, speed, hitch])
	expect(holes == 0, "%s à %d m/s : sol absent %d fois" % [name, speed, holes])


# ---------------------------------------------------------------- solid ground

func ground() -> void:
	var space: PhysicsDirectSpaceState3D = world.get_world_3d().direct_space_state
	var holes := 0
	var off := 0
	var rays := 0
	var lost := []
	var wrong := []
	for z in range(-1010, 1011, 10):
		for x in range(-1010, 1011, 10):
			var h: float = world.terrain.height(x + 0.3, z + 0.6)
			var ray := PhysicsRayQueryParameters3D.create(Vector3(x + 0.3, h + 0.4, z + 0.6), Vector3(x + 0.3, h - 2.0, z + 0.6), 1)
			ray.hit_from_inside = false
			var hit := space.intersect_ray(ray)
			rays += 1
			if hit.is_empty():
				holes += 1
				lost.append(Vector2i(x, z))
			elif absf(hit.position.y - h) > 0.35:
				off += 1
				wrong.append("%d,%d %+.2f" % [x, z, hit.position.y - h])
	print("sol : %d points, %d trous, %d écarts de plus de 35 cm" % [rays, holes, off])
	print("  trous : ", lost.slice(0, 20))
	print("  écarts : ", wrong.slice(0, 20))
	expect(holes == 0, "%d trous dans le sol" % holes)
	expect(off < rays / 500, "%d points où le sol n'est pas à sa hauteur" % off)
	# The country grows and leaves behind the eye without a trace.
	var before := Performance.get_monitor(Performance.OBJECT_COUNT)
	for k in 12:
		world.stream.follow(Vector3(-700 + k * 120, 0, -300 + (k % 3) * 300), true)
		await physics_frame
	var sectors: int = world.stream.wilds.sectors.size()
	print("secteurs gardés %d, objets %d -> %d" % [sectors, before, Performance.get_monitor(Performance.OBJECT_COUNT)])
	expect(sectors < 260, "%d secteurs restent en mémoire" % sectors)
	for p: Vector2 in [Vector2(1010, 0), Vector2(-1010, 0), Vector2(0, 1010), Vector2(0, -1010)]:
		var from := Vector3(p.x, world.terrain.height(p.x, p.y) + 6.0, p.y)
		var ray := PhysicsRayQueryParameters3D.create(from, from + Vector3(signf(p.x), 0, signf(p.y)) * 30.0, 1)
		expect(not space.intersect_ray(ray).is_empty(), "le bord de la carte est ouvert vers %s" % p)


# ---------------------------------------------------------------- on foot along the roads

func roads() -> void:
	var space: PhysicsDirectSpaceState3D = world.get_world_3d().direct_space_state
	var body := CapsuleShape3D.new()
	body.radius = 0.34
	body.height = 1.75
	var stand := PhysicsShapeQueryParameters3D.new()
	stand.shape = body
	stand.collision_mask = 1
	var plan: Dictionary = world.atlas.plan.duplicate()
	var laid := "res://friches/models/plants/ways.json"
	if FileAccess.file_exists(laid):
		plan.trails = JSON.parse_string(FileAccess.get_file_as_string(laid)).trails      # with the hairpins of the gorge
	for kind in ["roads", "trails"]:
		var number := 0
		for line: Array in plan[kind]:
			var walked := 0.0
			var falls := 0
			var steps := 0
			var walls := 0
			var wet := 0
			var where := []
			var last := NAN
			var since := 999.0
			for k in line.size() - 1:
				var a := Vector2(line[k][0], line[k][1])
				var c := Vector2(line[k + 1][0], line[k + 1][1])
				var n := maxi(1, ceili(a.distance_to(c)))        # a metre at most between two feet
				for i in n:
					var p := a.lerp(c, i / float(n))
					walked += a.distance_to(c) / n
					since += a.distance_to(c) / n
					if since > 40.0:
						since = 0.0
						world.stream.follow(Vector3(p.x, 0, p.y), true)
						await physics_frame
						await physics_frame
					var h: float = world.terrain.height(p.x, p.y)
					var from: float = maxf(h, last if not is_nan(last) else h) + 1.4
					var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(p.x, from, p.y), Vector3(p.x, h - 2.0, p.y), 1))
					if hit.is_empty():          # a ray that runs along the very edge of two triangles can slip through
						hit = space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(p.x + 0.03, from, p.y + 0.02), Vector3(p.x + 0.03, h - 2.0, p.y + 0.02), 1))
					if hit.is_empty():
						falls += 1
						where.append(p.round())
						continue
					var y: float = hit.position.y
					if not is_nan(last) and absf(y - last) > 1.0:
						steps += 1
						where.append(p.round())
					last = y
					if y < world.terrain.WATER - 1.1:
						wet += 1
						where.append(p.round())
					stand.transform = Transform3D(Basis(), Vector3(p.x, y + 1.4, p.y))
					if not space.intersect_shape(stand, 1).is_empty():
						# A step aside is enough to walk around a stone or a car.
						var free := false
						for side in [1.2, -1.2, 2.4, -2.4, 3.4, -3.4]:
							var q: Vector2 = p + (c - a).orthogonal().normalized() * side
							stand.transform.origin = Vector3(q.x, world.terrain.height(q.x, q.y) + 1.4, q.y)
							free = free or space.intersect_shape(stand, 1).is_empty()
						if not free:
							walls += 1
							where.append(p.round())
			var name := "%s %d" % ["route" if kind == "roads" else "sentier", number]
			print("%s : %d m, %d trous, %d marches, %d passages bouchés, %d m sous l'eau %s" % [name, walked, falls, steps, walls, wet, where.slice(0, 6)])
			expect(falls == 0 and steps == 0 and walls == 0 and wet == 0, "%s : %s" % [name, where.slice(0, 4)])
			number += 1


# ---------------------------------------------------------------- beasts

func ways() -> void:
	var clock := Time.get_ticks_usec()
	world.nav.ready()
	print("attente de la carte des chemins : %.1f ms" % ((Time.get_ticks_usec() - clock) / 1000.0))
	var arenas := []
	for p in world.atlas.plan.places:
		if p.kind == "arena":
			arenas.append(p)
			var at: Vector2 = p.at
			var free := 0
			for k in 24:
				var q: Vector2 = at + Vector2.from_angle(k * 2.4) * p.radius * sqrt(k / 24.0) * 0.9
				if world.walkable(Vector3(q.x, 0, q.y)):
					free += 1
			print("%s : %d points libres sur 24" % [p.key, free])
			expect(free >= 14, "%s : trop encombré pour une bête (%d/24)" % [p.key, free])
	var worst := 0.0
	var cut := []
	for i in arenas.size():
		for j in range(i + 1, arenas.size()):
			var a := Vector3(arenas[i].at.x, 0, arenas[i].at.y)
			var c := Vector3(arenas[j].at.x, 0, arenas[j].at.y)
			var t := Time.get_ticks_usec()
			var way: PackedVector3Array = world.route(a, c)
			worst = maxf(worst, (Time.get_ticks_usec() - t) / 1000.0)
			if way.is_empty():
				cut.append("%s-%s" % [arenas[i].key, arenas[j].key])
			for k in range(0, way.size(), 3):
				if not world.walkable(way[k]):
					faults.append("chemin %s-%s à travers un obstacle" % [arenas[i].key, arenas[j].key])
					break
	print("traversée la plus lente à calculer %.2f ms ; sans chemin : %s" % [worst, cut])
	expect(worst < 8.0, "un chemin demande %.1f ms" % worst)
	# Around the old city nothing has changed: from every hunting ground to the next.
	for a in world.ZONES:
		for c in world.ZONES:
			if a.key != c.key and a.key != "camp" and c.key != "camp":
				var way: PackedVector3Array = world.route(Vector3(a.center.x, 0, a.center.y), Vector3(c.center.x, 0, c.center.y))
				expect(not way.is_empty(), "%s ne mène plus à %s" % [a.key, c.key])
	await process_frame


## Combien de pipelines le rendu a compilées : une compilation en plein vol fait un à-coup, une seule fois par machine.
func pipelines() -> int:
	var n := 0
	for kind in [RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_CANVAS, RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_MESH, RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SURFACE, RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_DRAW, RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SPECIALIZATION]:
		n += RenderingServer.get_rendering_info(kind)
	return n
