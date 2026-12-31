extends SceneTree
## Pictures of the fishing in the real valley, off screen:
##   godot --path outputs/VesperGodot --position 9000,9000 --resolution 1600x900 --fixed-fps 60 -s res://friches/peche_shots.gd -- <dir> [hour= weather= water= at=x,z,yaw class=] <pose>... shot
## Poses: prompt ready load cast ring wait close bite fight leap show:<fish> page page:<fish>
## `cout`: what the fishing costs per image against the weapon at rest, same place, turn by turn.

const Check := preload("res://friches/peche_check.gd")
const Table := preload("res://friches/plus/peche/table.gd")

var game
var m
var opt := {"hour": "17.5", "weather": "clair", "water": "riviere", "class": "0"}
var dir := ""


func _initialize() -> void:
	run.call_deferred()


func frames(n: int) -> void:
	for i in n:
		await process_frame


func until(test: Callable, seconds: float) -> bool:
	for i in int(seconds * 60.0):
		if test.call():
			return true
		await process_frame
	return test.call()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	dir = args[0]
	DirAccess.make_dir_recursive_absolute(dir)
	game = load("res://friches/friches.tscn").instantiate()
	root.add_child(game)
	await until(func(): return game.is_processing(), 60.0)
	game.start_game()
	await frames(10)
	game.pending.clear()
	m = Check.attach(game)
	for a in args.slice(1):
		if a == "shot":
			continue
		if a.contains("="):
			var q := a.split("=")
			opt[q[0]] = q[1]
			continue
		if a == "cout":
			await cost()
			continue
		if a == "cout_poissons":
			await cost_fish()
			continue
		await pose(a)
	quit()


## Graphics time of an image (and the time to order it), ms, median of n images.
func measure(n: int) -> float:
	var view := root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(view, true)
	await frames(30)
	var g := []
	for i in n:
		await process_frame
		g.append(RenderingServer.viewport_get_measured_render_time_gpu(view) + RenderingServer.viewport_get_measured_render_time_cpu(view))
	g.sort()
	return g[n / 2]


## Fishing, then the weapon at rest, with the very same gaze: a leap turns the head, and another view has its own cost.
func cost() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	await stand()
	var all := {"wait": [], "fight": [], "show": []}
	for turn in 5:
		for what: String in all:
			game.player.pitch = -0.13
			await throw(0.2)
			await until(func(): return m.state == "wait", 4.0)
			m.plan = [[99.0, "bite"]]
			if what != "wait":
				m.prey = m.size_up(Table.find("vitrail"))
				m.hook()
				if what == "show":
					m.take_out()
					await until(func(): return m.state == "show" and m.t > 1.0, 4.0)
				else:
					m.run = true
					m.phase = 99.0
			var gaze := Vector2(game.player.yaw, game.player.pitch)
			var busy := await measure(80)
			if m.state != what:
				print("pas de mesure : ", what, " devenu ", m.state)
			gaze = Vector2(game.player.yaw, game.player.pitch)
			m.finish()
			game.player.yaw = gaze.x
			game.player.pitch = gaze.y
			await frames(30)
			all[what].append(busy - await measure(80))
	for what: String in all:
		all[what].sort()
		print("image cout %s : rendu %+.2f ms (de %+.2f à %+.2f)" % [what, all[what][2], all[what][0], all[what][4]])


## What each fish costs in the hands: the same image with it and without it, then without the hunter's hands either.
func cost_fish() -> void:
	await stand()
	m.finish()
	await frames(40)
	var plain := await measure(90)
	for key: String in opt.get("fish", "vitrail,gardon,lanterne,ambre,embrun,orage,tanche,ardoise").split(","):
		await throw(0.2)
		await until(func(): return m.state == "wait", 4.0)
		m.plan = [[99.0, "bite"]]
		m.prey = m.size_up(Table.find(key))
		m.hook()
		m.take_out()
		await until(func(): return m.state == "show" and m.t > 1.0, 4.0)
		var all := await measure(90)
		m.trophy.layers = 0
		var bare := await measure(90)
		m.trophy.layers = 2
		print("image cout %s : en main %+.2f ms, dont le poisson %.2f ms" % [key, all - plain, all - bare])
		m.finish()
		await frames(30)
	var again_plain := await measure(90)
	print("image cout repos : %.2f puis %.2f ms" % [plain, again_plain])


var stood := ""

func stand() -> void:
	var want := str(opt)
	game.world.light.set_hour(float(opt.hour))
	game.world.light.set_weather(opt.weather, true)
	if stood == want:
		return
	stood = want
	m.finish()
	if game.player.has_method("set_class"):
		game.player.set_class(int(opt["class"]))
	var spots := []
	if opt.has("at"):
		var q: PackedStringArray = opt.at.split(",")
		spots = [[float(q[0]), float(q[1]), deg_to_rad(float(q[2]))]]
	else:
		var middle: Vector3 = game.ground(Check.BANKS[opt.water][0])
		await game.world.prepare(middle)       # its pools come with the place
		game.player.spawn_at(middle + Vector3.UP * 2.0, 0.0)
		await frames(60)
		spots = Check.banks(game, m, opt.water)
	for b: Array in spots:
		var at: Vector3 = game.ground(Vector2(b[0], b[1]))
		await game.world.prepare(at)
		game.journey.clear_wild()
		game.player.spawn_at(at + Vector3.UP * 0.1, b[2])
		game.player.pitch = -0.13
		await frames(50)
		if await until(func(): return not m.spot.is_empty(), 1.0):
			print("berge %s %.0f,%.0f,%.0f" % [m.spot.kind, b[0], b[1], rad_to_deg(b[2])])
			return
	print("pas de berge : ", opt.water)


func snap(name: String) -> void:
	await RenderingServer.frame_post_draw
	var im := root.get_texture().get_image()
	var file := "%s/%s.jpg" % [dir, name.replace(":", "_")]
	im.save_jpg(file, 0.92)
	print("image ", file.get_file())


## Back to a rod in the hands, nothing in the water.
func again() -> void:
	if m.state != "" and m.state != "ready":
		m.finish()
		await frames(4)
	if m.state == "":
		m.spot = m.look_for_water()
		if m.spot.is_empty():
			print("pas d’eau devant")
			return
		m.begin()
	await until(func(): return m.up > 0.99, 2.0)
	game.player.pitch = -0.13


func throw(power := 0.42) -> void:
	await again()
	m.power = 0.0
	m.press(true)
	await until(func(): return m.power > power, 3.0)
	m.press(false)


func pose(what: String) -> void:
	await stand()
	var bits := what.split(":")
	var name: String = what if opt.water == "riviere" else opt.water + "_" + what
	match bits[0]:
		"prompt":
			m.finish()
			await until(func(): return not m.spot.is_empty(), 2.0)
			await frames(20)
		"ready":
			await again()
			await frames(40)
		"load":
			await again()
			m.power = 0.0
			m.press(true)
			await until(func(): return m.power > 0.75, 3.0)
		"cast":
			await throw()
			await until(func(): return m.state == "cast" and m.t > 0.42, 3.0)
		"ring":
			await throw()
			await until(func(): return m.state == "wait" and m.t > 0.35, 4.0)
		"wait":
			await throw()
			await until(func(): return m.state == "wait", 4.0)
			m.plan = [[99.0, "bite"]]
			await until(func(): return m.t > 3.0, 5.0)
		"close":                       # the fish of the plan comes to look at the float
			await throw(0.10)
			await until(func(): return m.state == "wait", 4.0)
			m.plan = [[4.0, "bite"]]
			await until(func(): return m.t > 3.7, 5.0)
		"bite":
			await throw()
			await until(func(): return m.state == "wait", 4.0)
			m.plan = [[1.2, "bite"]]
			await until(func(): return m.state == "bite" and m.t > 0.25, 4.0)
		"fight":
			await throw()
			await until(func(): return m.state == "wait", 4.0)
			m.prey = m.size_up(Table.find(bits[1] if bits.size() > 1 else "orage"))
			m.hook()
			m.run = true
			m.phase = 3.0
			m.press(true)
			await until(func(): return m.tension > 0.72, 3.0)
			for i in 40:               # hand settled on the crank, line tight
				m.tension = 0.74
				await process_frame
		"leap", "show":
			await throw(0.10)
			await until(func(): return m.state == "wait", 4.0)
			m.prey = m.size_up(Table.find(bits[1] if bits.size() > 1 else "truite"))
			if bits.size() > 2:
				m.prey.cm = float(bits[2])
			m.hook()
			var me: Vector3 = game.here()
			var way: Vector3 = (m.at - me).normalized()
			m.at = Vector3(me.x + way.x * 3.4, m.level, me.z + way.z * 3.4)
			m.distance = 3.4
			await frames(20)
			m.take_out()
			if bits[0] == "leap":
				await until(func(): return m.t > 0.42, 2.0)
			else:
				await until(func(): return m.state == "show" and m.t > 2.0, 4.0)
		"page":
			for f: Dictionary in Table.FISH:
				if f.key != "embrun" and f.key != "ambre":
					m.kept.fish[f.key] = {"n": 1 + randi() % 5, "best": roundf(lerpf(f.size[0], f.size[1], 0.6))}
			game.open_menu("plus_peche")
			for i in Table.FISH.size():
				if bits.size() > 1 and Table.FISH[i].key == bits[1]:
					game.hud.index = i
			for i in 12:
				await process_frame
	await snap(name)
	if game.menu != "":
		game.close_menu()
