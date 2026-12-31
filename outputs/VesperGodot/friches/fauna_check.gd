extends "res://friches/beast_check.gd"
## Checks for the quiet animals (fauna.gd). Render with --position 9000,9000.
##   … -s res://friches/fauna_check.gd -- sheet <dir> <model ...>     eight moments of each model, side view, in the studio
##   … -- land <dir> <place or x,z> [hour=17] [kind=deer] [far=22] [run]    a herd in the real country, seen by the hunter
##   … -- cost <place>        what the animals add to a frame, processor and graphics card (run alone on the machine)
## Headless: … -- herd      births, fright, flight, sleep in six countries and what an update costs: FAUNA PASS

const Fauna := preload("res://friches/fauna.gd")


func _initialize() -> void:
	args = OS.get_cmdline_user_args()
	match args[0] if args.size() > 0 else "herd":
		"sheet": sheet.call_deferred()
		"land": land.call_deferred()
		"herd": herd.call_deferred()
		"cost": cost.call_deferred()


class Empty extends Node3D:
	var world
	var player = null
	var beasts := []
	var journey = null
	var cam: Camera3D
	var at := Vector3.ZERO
	func here() -> Vector3:
		return at
	func sfx(_n: String, _p := Vector3.INF, _v := 0.0) -> void:
		pass


class Flat:
	var atlas = preload("res://friches/atlas.gd").new()
	var terrain = self
	var light = null
	func height(_x: float, _z: float) -> float:
		return 0.0
	func walkable(_p: Vector3) -> bool:
		return true


func sheet() -> void:
	var cam := studio()
	cam.fov = 30.0
	var g := Empty.new()
	g.world = Flat.new()
	root.add_child(g)
	var f := Fauna.new()
	g.add_child(f)
	f.setup(g)
	# phase, pace, head, lying (birds in flight: beat)
	var poses_ := [[0.0, 0.0, 0.0, 0.0], [0.12, 1.0, 0.0, 0.0], [0.62, 1.0, 0.0, 0.0], [0.10, 2.0, 0.3, 0.0], [0.55, 2.0, 0.3, 0.0], [0.0, 0.0, -1.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]]
	var wings := [[0.0, 0, 0, 0.1], [0.12, 0, 0, 1.0], [0.25, 0, 0, 1.0], [0.4, 0, 0, 1.0], [0.55, 0, 0, 1.0], [0.75, 0, 0, 1.0], [0.9, 0, 0, 1.0], [0.0, 0, 0, 0.0]]
	for key in args.slice(2):
		for k in f.nodes:
			f.nodes[k].visible = k == key
		var info: Dictionary = Fauna.read(Fauna.MODELS[key].mesh).info
		var l: float = info.length * 1.35
		var mm: MultiMesh = f.nodes[key].multimesh
		f.nodes[key].custom_aabb = AABB(Vector3(-20, -2, -20), Vector3(40, 8, 40))
		var up: float = 1.0 if info.fly else 0.0
		if info.fly:
			l = 1.5 if key.begins_with("heron") else 1.1
		for i in Fauna.ROOM:
			mm.set_instance_transform(i, Fauna.HIDDEN)
		for i in 8:
			var p: Array = (wings if info.fly else poses_)[i]
			var col := i % 4
			var line := i / 4
			mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, PI * 0.5 + (0.9 if info.fly else 0.0)), Vector3((col - 1.5) * l * 1.05, up, line * -maxf(l * 1.6, 1.0))))
			mm.set_instance_custom_data(i, Color(p[0], p[1], p[2], p[3]))
			mm.set_instance_color(i, Color.WHITE)
		var h: float = maxf(info.height, 0.3)
		cam.position = Vector3(0, h * 1.6 + l * 1.3 + up, l * 6.6)
		cam.look_at(Vector3(0, h * 0.45 + up, -l * 0.8))
		await snap(args[1].path_join("fauna_%s.jpg" % key), 5)
	quit()


func spot_of(text: String) -> Vector3:
	var p: Vector2
	if "," in text:
		p = Vector2(float(text.get_slice(",", 0)), float(text.get_slice(",", 1)))
	else:
		p = stage.world.atlas.places[text].at
	return Vector3(p.x, stage.world.terrain.height(p.x, p.y), p.y)


func land() -> void:
	set_meta("quality", 2)
	stage = preload("res://friches/stage.gd").new()
	root.add_child(stage)
	bot = Bot.new()
	bot.game = stage
	stage.add_child(bot)
	stage.player = bot
	var kind := "deer"
	var far := 22.0
	for w in args:
		if w.begins_with("hour="):
			stage.world.light.running = false
			stage.world.light.set_hour(float(w.substr(5)))
		elif w.begins_with("kind="):
			kind = w.substr(5)
		elif w.begins_with("far="):
			far = float(w.substr(4))
	seed(7)
	var at := spot_of(args[2])
	bot.global_position = at
	await stage.world.prepare(at)
	filmed = true
	var f := Fauna.new()
	stage.add_child(f)
	f.setup(stage)
	f.rng.seed = 5
	f.listen(at)
	f.last = at
	var recipe: Dictionary = Fauna.HERDS.filter(func(r): return r.key == kind)[0]
	for i in 60:
		if not f.herds.is_empty():
			break
		var o := Vector2.from_angle(f.rng.randf() * TAU) * f.rng.randf_range(31, 60)
		f.settle(recipe, f.ground(at.x + o.x, at.z + o.y), at, true, 20)
	if f.herds.is_empty():
		print("  no ground for them here")
		quit()
		return
	f.births = 1e9
	var h = f.herds[0]
	var cam: Camera3D = stage.cam
	cam.fov = 60.0
	cam.near = 0.05
	var way: Vector3 = (at - h.centre)
	way.y = 0.0
	var eye: Vector3 = h.centre + way.normalized() * far
	eye.y = maxf(stage.world.terrain.height(eye.x, eye.z), -1.6) + 1.7
	bot.global_position = eye + way.normalized() * 60.0
	f.last = bot.global_position
	for i in 40:
		await process_frame
	var t := 0.0
	var shots_ := [3.0, 7.0] if not "run" in args else [1.0, 1.9, 3.2, 5.0]
	var i := 0
	while i < shots_.size():
		f.update(STEP)
		t += STEP
		if "run" in args and t > 0.4 and t < 0.4 + STEP * 1.5:
			f.scare(eye, 200.0)
		await process_frame
		var mid := Vector3.ZERO
		for a in h.members:
			mid += a.pos
		mid /= h.members.size()
		cam.global_position = eye
		cam.look_at(mid + Vector3.UP * 0.6)
		if t >= shots_[i]:
			await snap(args[1].path_join("land_%s_%s_%d.jpg" % [kind, args[2].replace(",", "_"), i]), 2)
			i += 1
	quit()


## The same view with and without its animals, turn about, so that the drift of the clocks cancels out.
func cost() -> void:
	set_meta("quality", 2)
	stage = preload("res://friches/stage.gd").new()
	root.add_child(stage)
	bot = Bot.new()
	bot.game = stage
	stage.add_child(bot)
	stage.player = bot
	var at := spot_of(args[1])
	bot.global_position = at
	await stage.world.prepare(at)
	filmed = true
	var f := Fauna.new()
	stage.add_child(f)
	f.setup(stage)
	f.rng.seed = 5
	f.listen(at)
	f.last = at
	var eye := at + Vector3.UP * 1.7
	var cam: Camera3D = stage.cam
	cam.fov = 75.0
	for k in 80:                                   # a full country: three herds in front of the hunter
		if f.count() >= 20:
			break
		var o := Vector2.from_angle(f.rng.randf_range(-0.5, 0.5) - PI * 0.5) * f.rng.randf_range(14, 45)
		f.settle(Fauna.HERDS[k % 3], f.ground(at.x + o.x, at.z + o.y), at, true, 22 - f.count())
	f.births = 1e9
	f.last = at
	var rid := root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(rid, true)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	cam.global_position = eye
	cam.look_at(at + Vector3(0, 0.8, -26))
	for k in 60:
		f.update(STEP)
		await process_frame
	var gpu := [[], []]
	var cpu := [[], []]
	var work := []
	for turn in 16:
		var on := turn % 2
		f.visible = on == 1
		for k in 45:
			var t0 := Time.get_ticks_usec()
			if on == 1:
				f.update(STEP)
				work.append((Time.get_ticks_usec() - t0) / 1000.0)
			await process_frame
			if k >= 12:                             # the first frames still carry the other state
				gpu[on].append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
				cpu[on].append(RenderingServer.viewport_get_measured_render_time_cpu(rid) + RenderingServer.get_frame_setup_time_cpu())
	var mid := func(l: Array) -> float:
		l.sort()
		return l[l.size() / 2]
	print("FAUNA COST %s : %d animaux ; carte graphique %.2f ms sans, %.2f ms avec, soit %+.2f ms ; preparation du rendu %+.2f ms ; script %.3f ms" % [args[1], f.count(), mid.call(gpu[0]), mid.call(gpu[1]), mid.call(gpu[1]) - mid.call(gpu[0]), mid.call(cpu[1]) - mid.call(cpu[0]), mid.call(work)])
	await snap(args[2] if args.size() > 2 else "user://fauna_cost.jpg", 2)
	quit()


## Lives an hour in six countries, in a few seconds.
func herd() -> void:
	set_meta("quality", 0)
	root.set_meta("quality", 0)
	stage = preload("res://friches/stage.gd").new()
	root.add_child(stage)
	bot = Bot.new()
	bot.game = stage
	stage.add_child(bot)
	stage.player = bot
	var f := Fauna.new()
	stage.add_child(f)
	f.setup(stage)
	f.rng.seed = 3
	stage.world.light.running = false
	var met := {}
	var posed := {}
	var names: Array = Fauna.PORTRAITS.map(func(p: Array) -> String: return p[0])
	for d: String in Fauna.MODELS:
		expect(Fauna.WHO.has(d.trim_suffix("_fly")), "pas de portrait pour " + d)
	var worst := 0.0
	var sum := 0.0
	var n := 0
	for place: Array in [["clairiere", 8.0], ["bergerie", 11.0], ["pontons", 18.0], ["quai", 13.0], ["triage", 19.5], ["porte", 7.0], ["ecole", 23.0]]:
		stage.world.light.set_hour(place[1])
		var at := spot_of(place[0]) + Vector3(70, 0, 40)
		bot.global_position = at
		var fled := 0
		var slept := 0
		var flown := 0
		var wet := 0
		var most := 0
		var kinds := {}
		var steps := 60 * 50
		var took := PackedInt64Array()                  # the middle value: the machine is busy with other checks
		took.resize(steps)
		for i in steps:
			var before := Time.get_ticks_usec()
			f.update(STEP)
			took[i] = Time.get_ticks_usec() - before
			most = maxi(most, f.count())
			if i == 60 * 25:                            # a gunshot
				f.scare(bot.global_position, 400.0)
			if i % 15 == 0:
				for m: Array in f.sitters(bot.global_position, 160.0):
					posed[m[0]] = true
					expect(m[0] in names and m[1] != "" and m[2].is_finite() and m[3] > 0.1 and m[3] < 3.0 and m[2].distance_to(bot.global_position) < 162.0, "portrait de travers : %s" % [m])
				for h in f.herds:
					kinds[h.recipe.key] = true
					met[h.recipe.key] = true
					for a in h.members:
						fled += int(a.task == Fauna.RUN)
						flown += int(a.task >= Fauna.FLY)
						slept += int(a.lie > 0.9 and a.task < Fauna.WAIT)
						if a.task < Fauna.WAIT and not h.recipe.has("sea") and a.pos.y < stage.world.atlas.WATER - 0.45:
							wet += 1
						expect(is_finite(a.pos.x) and is_finite(a.phase), "%s perdu" % h.recipe.key)
		took.sort()
		var spent := took[steps / 2]
		sum += spent
		n += 1
		worst = maxf(worst, spent)
		print("  %s, %d h : %s, %d animaux au plus, course %d, vol %d, couches %d, dans l'eau %d, %.3f ms par image" % [place[0], int(place[1]), ", ".join(kinds.keys()), most, fled, flown, slept, wet, spent / 1000.0])
		expect(most > 0, "personne a " + place[0])
		expect(fled + flown > 0 or place[1] > 22.0, "le coup de feu n'effraie personne a " + place[0])
		expect(wet < 40, "ils se noient a " + place[0])
	print("  especes vues : ", ", ".join(met.keys()))
	print("  posent pour l'appareil : ", ", ".join(posed.keys()))
	expect(posed.size() >= 7, "trop peu de portraits possibles")
	print("  %.3f ms par image en moyenne, %.3f au pire lieu" % [sum / 1000.0 / n, worst / 1000.0])
	expect(worst < 500.0, "plus de 0,5 ms")
	print("FAUNA PASS" if fails.is_empty() else "FAUNA FAIL : " + ", ".join(fails))
	quit()
