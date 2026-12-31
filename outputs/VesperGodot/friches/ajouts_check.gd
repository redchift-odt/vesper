extends SceneTree
## The hunter's home, the pedlar and the growing village, played in the true game without a window:
##   godot --headless --fixed-fps 60 --path outputs/VesperGodot -s res://friches/ajouts_check.gd -- shot faire=logis,colporteur,essor,gestes
## gestes: the thing to do in each of the five places of the paths. Each addition is loaded even when its name is not in plus.gd LIST. Says what does not hold, then AJOUTS PASS or FAIL.
## With a window and images=<folder>, also photographs their menus. "shot" keeps the player's save untouched.

const NAMES := ["logis", "colporteur", "essor", "gestes"]
const LONGEST := {"logis": 6000, "colporteur": 6000, "essor": 6000}       # microseconds the game may lose at once

var game
var bad := 0
var good := 0
var images := ""


func _initialize() -> void:
	run.call_deferred()


func check(ok: bool, what: String) -> bool:
	if ok:
		good += 1
		print("  ok  ", what)
	else:
		bad += 1
		print("  FAIL ", what)
	return ok


func frames(n: int) -> void:
	for i in n:
		await physics_frame
		await process_frame


func until(test: Callable, seconds: float) -> bool:
	for i in int(seconds * 60.0):
		if test.call():
			return true
		await process_frame
	return test.call()


func run() -> void:
	var asked := []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("faire="):
			asked = Array(a.substr(6).split(","))
		elif a.begins_with("images="):
			images = a.substr(7)
			DirAccess.make_dir_recursive_absolute(images)
	if asked.is_empty():
		asked = NAMES
	game = load("res://friches/friches.tscn").instantiate()
	root.add_child(game)
	check(await until(func() -> bool: return game.is_processing(), 90.0), "le jeu démarre")
	game.start_game()
	await frames(20)
	game.pending.clear()
	for n in asked:
		if n != "gestes":
			join(n)
	for n in asked:
		print(n)
		await call(n)
	print("AJOUTS %s : %d vérifications, %d fautes" % ["PASS" if bad == 0 else "FAIL", good + bad, bad])
	quit(1 if bad else 0)


## As plus.gd does it for the names of its LIST.
func join(n: String) -> void:
	if game.plus.find(n):
		return
	var m = game.module("res://friches/plus/%s.gd" % n)
	m.name = n
	m.key = n
	m.game = game
	m.process_mode = Node.PROCESS_MODE_PAUSABLE
	game.plus.add_child(m)
	m.setup()
	game.plus.list.append(m)


## The hunter at a point, looking at another one.
func stand(p: Vector3, target: Vector3, inside := false) -> void:
	var way := target - p
	game.player.spawn_at(p + Vector3(0, 0.05, 0), atan2(-way.x, -way.z))
	if inside:                         # under the level of the ground: a boat, a cellar
		game.player.global_position = p + Vector3(0, 0.05, 0)
	game.player.pitch = atan2(way.y - 1.62, Vector2(way.x, way.z).length())
	await frames(12)


func offered(text: String) -> int:
	var out := []
	game.plus.prompts(out)
	for i in out.size():
		if String(out[i][3]).begins_with(text):
			return i
	return -1


func picture(name: String) -> void:
	if images == "" or DisplayServer.get_name() == "headless":
		return
	for i in 8:
		await process_frame
	root.get_texture().get_image().save_jpg(images.path_join(name + ".jpg"), 0.92)


## Everywhere a body can walk from a point, steps of 0.3 m, not further than `far`.
func reach(from: Vector3, far: float, pace := 0.3) -> Array:
	var space: PhysicsDirectSpaceState3D = game.get_world_3d().direct_space_state
	var shape := CapsuleShape3D.new()
	shape.radius = game.player.RADIUS
	shape.height = 1.30
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = shape
	q.collision_mask = 1
	if game.player is CollisionObject3D:
		q.exclude = [game.player.get_rid()]
	var out := [from]
	var seen := {Vector3i(0, roundi(from.y / 0.5), 0): true}
	var line := [[0, 0, from.y]]
	while not line.is_empty() and out.size() < 40000:
		var c: Array = line.pop_front()
		for d in [[1, 0], [-1, 0], [0, 1], [0, -1]]:
			var i: int = c[0] + d[0]
			var k: int = c[1] + d[1]
			var p := Vector3(from.x + i * pace, c[2], from.z + k * pace)
			if Vector2(i, k).length() * pace > far:
				continue
			var ray := PhysicsRayQueryParameters3D.create(p + Vector3(0, 0.62, 0), p - Vector3(0, 0.75, 0), 1, q.exclude)
			var hit := space.intersect_ray(ray)
			var y: float = hit.position.y if hit else (game.world.terrain.height(p.x, p.z) if absf(game.world.terrain.height(p.x, p.z) - p.y) < 0.6 else -99.0)
			if y < -90.0 or y < game.world.atlas.WATER + 0.05:
				continue
			p.y = y
			var cell := Vector3i(i, roundi(y / 0.5), k)
			if seen.has(cell):
				continue
			seen[cell] = true
			q.transform = Transform3D(Basis(), p + Vector3(0, 0.65 + 0.42, 0))
			if not space.intersect_shape(q, 1).is_empty():
				continue
			out.append(p)
			line.append([i, k, y])
	return out


func near(points: Array, p: Vector3, r: float) -> bool:
	return points.any(func(q: Vector3) -> bool: return Vector2(q.x - p.x, q.z - p.z).length() < r and absf(q.y - p.y) < 1.7)


## The same place built again in slices, each one timed.
func slices(path: String, data: Dictionary, after := Callable()) -> void:
	var s := GDScript.new()
	s.source_code = """extends "%s"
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
""" % path
	s.reload()
	var twin = s.new()
	twin.begin(game.world, data)
	twin.plan()
	twin.clock = Time.get_ticks_usec()
	await twin.build()
	if after.is_valid():
		await after.call(twin)
	twin.note()
	var worst := {}
	for e in twin.slices:
		worst[e[1]] = maxi(worst.get(e[1], 0), e[0])
	var lines := worst.keys()
	lines.sort_custom(func(a: String, b: String) -> bool: return worst[a] > worst[b])
	var text := ""
	for l in lines.slice(0, 4):
		text += "  %s %.1f ms" % [l, worst[l] / 1000.0]
	var most: int = LONGEST[data.key]
	print("  tranches%s%s" % [text, "" if worst[lines[0]] < most else "   (au-dessus de %.0f ms)" % (most / 1000.0)])
	twin.host.queue_free()
	PhysicsServer3D.free_rid(twin.body)


# ---------------------------------------------------------------- the home

func logis() -> void:
	var m = game.plus.find("logis")
	await stand(m.home, m.boat.mark("lit").at if not m.boat.mark("lit").is_empty() else m.home + Vector3(2, 0, 0))
	check(await until(func() -> bool: return m.boat.built, 30.0), "la péniche est construite")
	await frames(10)
	var feet := reach(m.home, 9.0, 0.15)
	print("  %d appuis depuis le quai" % feet.size())
	var bed: Vector3 = m.boat.mark("lit").at
	var below := feet.filter(func(q: Vector3) -> bool: return q.y < -0.6)
	if below.is_empty():
		check(false, "du quai, on n’entre pas dans la péniche")
		plan_of(m.boat)
		return
	below.sort_custom(func(x: Vector3, y: Vector3) -> bool: return x.distance_squared_to(bed) < y.distance_squared_to(bed))
	check(below[0].distance_to(bed) < 1.7, "on va du quai jusqu’au lit (%d appuis dans la pièce, à %.1f m)" % [below.size(), below[0].distance_to(bed)])
	var sunk := below.filter(func(q: Vector3) -> bool: return q.y < game.world.terrain.height(q.x, q.z) - 0.85)
	check(sunk.is_empty(), "nulle part le jeu ne croit le chasseur sous terre (%d)" % sunk.size())
	feet = below + feet.filter(func(q: Vector3) -> bool: return q.y >= -0.6)
	await stand(feet[0], bed, true)
	await frames(60)
	check(game.player.global_position.distance_to(feet[0]) < 0.6, "on tient debout dans la pièce, sous le niveau du quai")
	for o in m.prompts():
		check(near(feet, o[0], o[1] + 0.2), "à portée : " + String(o[3]))
	for want in ["Dormir", "Ouvrir le carnet", "S’asseoir"]:
		check(offered(want) >= 0, "proposé : " + want)
	await picture("logis_vide")
	if offered("Dormir") >= 0:
		game.plus.accept(offered("Dormir"))
	check(game.menu == "rest", "le lit ouvre le repos")
	game.close_menu()
	check(near(feet, m.boat.aboard(0.0, 0.8, 0.0), 2.2), "on monte sur le toit")
	# Bare at first, then a trophy for each great beast.
	var shown := func() -> int: return m.beaten().size()
	check(shown.call() == 0 and m.reach() == 0, "vide au début")
	for id in 7:
		game.progress.slain[str(id)] = 1
	m.settle()
	await frames(4)
	check(shown.call() == 7 and m.reach() == 3, "sept trophées après sept espèces")
	check(FileAccess.file_exists("res://friches/plus/vues/lilas.webp") or DirAccess.get_files_at("res://friches/plus/vues").size() > 0, "les aquarelles existent")
	await slices("res://friches/plus/logis/peniche.gd", {"key": "logis", "name": "L’Entre-deux", "at": m.Boat.AT, "radius": 7.0, "region": "", "kind": "home", "y": 0.0})
	for id in 7:
		game.progress.slain.erase(str(id))
	m.settle()


## Free floor of the room, seen from above: height where a body fits, # where it does not.
func plan_of(boat) -> void:
	var space: PhysicsDirectSpaceState3D = game.get_world_3d().direct_space_state
	var shape := CapsuleShape3D.new()
	shape.radius = game.player.RADIUS
	shape.height = 1.30
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = shape
	q.collision_mask = 1
	q.exclude = [game.player.get_rid()]
	for j in range(-10, 11):
		var row := ""
		for i in range(-28, 29):
			var p: Vector3 = boat.aboard(i * 0.25, 0.25, j * 0.25)
			var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(p, p - Vector3(0, 2.4, 0), 1, q.exclude))
			if hit.is_empty():
				row += "  "
				continue
			q.transform = Transform3D(Basis(), hit.position + Vector3(0, 1.07, 0))
			row += "%2d" % roundi(-hit.position.y * 10.0) if space.intersect_shape(q, 1).is_empty() else " #"
		print("CARTE %5.2f %s" % [j * 0.25, row])


# ---------------------------------------------------------------- the pedlar

func colporteur() -> void:
	var m = game.plus.find("colporteur")
	var p = game.progress
	var world = game.world
	p.day = 0
	await frames(3)
	var names := {}
	var goods := {}
	for day in m.SPOTS.size():
		p.day = day
		await frames(3)
		var s: Dictionary = m.SPOTS[m.spot]
		names[s.name] = true
		var c := Vector3(s.at.x, world.terrain.height(s.at.x, s.at.y), s.at.y)
		await stand(m.cart.frame * Vector3(0, 0, 5.0) + Vector3(0, 0.4, 0), c + Vector3(0, 1.2, 0))
		await until(func() -> bool: return m.cart.built, 30.0)
		await frames(8)
		var feet := reach(m.cart.frame * Vector3(0.4, 0.05, 4.2), 9.0)
		var fine: bool = near(feet, m.cart.frame * m.cart.mark("client").at, 1.0) and near(feet, m.cart.frame * m.cart.mark("marrons").at, 1.3) and near(feet, m.cart.frame * m.cart.mark("baudet").at, 1.9)
		var dry: bool = c.y > world.atlas.WATER + 0.5
		check(fine and dry, "jour %d, %s : au sec, on approche du comptoir, des marrons et de l’âne (%d appuis)" % [day, s.name, feet.size()])
		for g in m.shelf:
			goods[g.item] = true
	check(names.size() == m.SPOTS.size(), "un endroit différent chaque jour pendant %d jours" % names.size())
	check(goods.size() >= 12, "%d marchandises différentes en %d jours" % [goods.size(), m.SPOTS.size()])
	var client: Vector3 = m.cart.frame * m.cart.mark("client").at
	await stand(client, m.cart.frame * Vector3(0, 1.1, 0))
	await frames(40)
	check(m.kept.met, "croisé dans la journée : marqué sur la carte")
	var i := offered("Voir ce qu")
	if check(i >= 0, "on peut voir ce qu’il a"):
		game.plus.accept(i)
		check(game.menu == "plus_colporteur", "le comptoir s’ouvre")
		await picture("comptoir")
		var g: Dictionary = m.shelf[0]
		p.shards = g.price - 1
		m.buy(0)
		check(p.shards == g.price - 1 and g.left == 3, "sans assez d’éclats, rien ne part")
		p.shards = 5000
		var had: int = p.owned(g.item)
		m.buy(0)
		check(p.shards == 5000 - g.price and p.owned(g.item) == had + g.n, "acheté : %s ×%d pour %d" % [p.label(g.item), g.n, g.price])
		m.buy(2)
		m.buy(2)
		check(m.shelf[2].left == 0 and p.shards == 5000 - g.price - m.shelf[2].price, "la rareté ne se vend qu’une fois (%s, %d éclats)" % [p.label(m.shelf[2].item), m.shelf[2].price])
		await picture("vendu")
		game.close_menu()
	i = offered("Prendre un cornet")
	check(i >= 0, "un cornet de marrons")
	if i >= 0:
		game.plus.accept(i)
		check(offered("Prendre un cornet") < 0, "un seul par jour")
	i = offered("Caresser")
	check(i >= 0, "l’âne se laisse caresser")
	if i >= 0:
		game.plus.accept(i)
	var left: Array = m.shelf.map(func(g): return g.left)
	m.settle()
	check(m.shelf.map(func(g): return g.left) == left, "ce qui est vendu reste vendu dans la journée")
	p.day += 1
	await frames(3)
	check(m.shelf[2].left == 1 and not m.kept.met and not m.kept.cone, "le lendemain, tout est neuf")
	await slices("res://friches/plus/colporteur/etape.gd", {"key": "colporteur", "name": "Ulysse", "at": Vector2.ZERO, "radius": 6.0, "region": "", "kind": "cart", "y": 0.0})


# ---------------------------------------------------------------- the village

func essor() -> void:
	var m = game.plus.find("essor")
	var p = game.progress
	var c := Vector3(30, 0, 420)
	p.slain.clear()
	p.errands.clear()
	p.vespers = false
	await stand(Vector3(22, 1.3, 402), Vector3(-5, 2, 405))
	check(await until(func() -> bool: return m.feast.built, 60.0), "prêt une fois le village debout")
	await frames(80)
	check(m.feast.up.is_empty(), "rien au début")
	var calls := [["hunts", 1], ["errands", 1], ["hunts", 2], ["errands", 2], ["hunts", 3], ["errands", 4], ["hunts", 5], ["vespers", 1]]
	for k in calls.size():
		var w: Array = calls[k]
		match w[0]:
			"hunts": p.slain = {"0": w[1] - 1, "3": 1}
			"errands":
				for e in w[1]:
					p.errands[["e_mira", "e_sol", "e_anouk", "e_eloi"][e]] = {"state": "done", "from": 0}
			"vespers": p.vespers = true
		await frames(70)
		var early: bool = m.feast.up.has(m.STEPS[k][0])
		await stand(c + Vector3(260, 30, 0), c)
		await until(func() -> bool: return m.feast.up.has(m.STEPS[k][0]) and not m.rising, 6.0)
		check(m.feast.up.has(m.STEPS[k][0]) and not early and m.feast.up.size() == k + 1, "étape %d, %s : posée pendant l’absence, pas sous les yeux" % [k + 1, m.STEPS[k][0]])
		await stand(Vector3(-2, 1.3, 409), Vector3(-6, 2, 399))
	check(await until(func() -> bool: return m.kept.told.size() == 8, 160.0), "huit annonces, une à la fois (%d)" % m.kept.told.size())
	var f = m.feast
	var seven: Array = f.home.people.map(func(w): return w.name)
	check(["Pia", "Noé", "Zélie", "Odile", "Gaspard", "Bruno", "Perrine"].all(func(n: String) -> bool: return n in seven), "on peut parler aux sept nouveaux")
	# Walking: from the quay to the stall, to the front of the stage, and all round the pole.
	var feet := reach(Vector3(-2, 1.08, 409), 24.0)
	print("  %d appuis sur la place" % feet.size())
	check(near(feet, f.mark("client").at, 1.1), "on arrive à l’étal")
	var stage: Dictionary = f.marks_of("musicien")[1]
	check(near(feet, stage.at + Basis(Vector3.UP, stage.yaw) * Vector3(0, -0.2, 2.4), 0.8), "on arrive devant l’estrade")
	check(near(feet, f.mark("noeuds").at - Vector3(0, 7.0, 1.4), 0.6) and near(feet, f.mark("noeuds").at - Vector3(0, 7.0, -1.4), 0.6), "on fait le tour du mât")
	# The children never run through anything.
	var space: PhysicsDirectSpaceState3D = game.get_world_3d().direct_space_state
	var body := CapsuleShape3D.new()
	body.radius = 0.24
	body.height = 0.8
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = body
	q.collision_mask = 1
	q.exclude = [game.player.get_rid()]
	var knocks := []
	var u := 0.0
	while u < f.track.get_baked_length():
		var at: Vector3 = f.track.sample_baked(u, true)
		q.transform = Transform3D(Basis(), at + Vector3(0, 0.55, 0))
		if not space.intersect_shape(q, 1).is_empty():
			knocks.append("(%.1f, %.1f)" % [at.x - 30.0, at.z - 420.0])
		u += 0.4
	check(knocks.is_empty(), "la ronde des enfants est libre %s" % " ".join(knocks.slice(0, 6)))
	# Day and evening.
	var light = world_light()
	light.set_hour(11.0)
	await frames(30)
	game.player.spawn_at(Vector3(40, 1.3, 440), 0.0)
	await frames(30)
	check(f.folk.odile.where == "etal" and not f.folk.gaspard.here and f.folk.pia.where == "ronde", "le jour : Odile à l’étal, les enfants courent")
	light.set_hour(20.0)
	await frames(40)
	check(f.folk.odile.where == "scene" and f.folk.gaspard.here and f.folk.bruno.here and f.folk.pia.where == "public", "le soir : les trois musiciens jouent, les enfants écoutent")
	light.set_hour(2.0)
	await frames(40)
	check(not f.folk.odile.here and not f.folk.pia.here, "la nuit : tout le monde dort")
	light.set_hour(11.0)
	await frames(10)
	var went := {"lo": 999.0, "hi": -999.0, "d": 0.0}
	for i in 5200:                     # the market boat works: three minutes of it
		f.sail(1.0 / 20.0)
		went.lo = minf(went.lo, f.reach.z)
		went.hi = maxf(went.hi, f.reach.z)
		went.d = maxf(went.d, absf(f.reach.d))
	check(went.lo < 401.0 and went.hi > 429.0 and went.d < 3.7, "la barque va de %.0f à %.0f sans quitter le chenal (écart %.1f m)" % [went.lo, went.hi, went.d])
	check(m.tally()[0][1] == 8, "le carnet compte huit")
	await slices("res://friches/plus/essor/fete.gd", {"key": "essor", "name": "Le Refuge", "at": Vector2(30, 420), "radius": 60.0, "region": "", "kind": "village", "y": 0.0}, func(twin) -> void:
		for s in twin.STAGES:
			await twin.raise_stage(s, 9))


# ---------------------------------------------------------------- the five places of the paths

## Goes there, does it as the F key would, waits, and hands the place back.
func gesture(key: String, hour: float) -> Object:
	var world = game.world
	world.light.set_hour(hour)
	var site = world.sites.find(key)
	var c: Vector2 = site.place.at
	await stand(Vector3(c.x, world.terrain.height(c.x, c.y) + 0.2, c.y + site.place.radius + 14.0), Vector3(c.x, world.terrain.height(c.x, c.y) + 1.0, c.y))
	if not site.built:
		await until(func() -> bool: return not world.sites.busy, 60.0)
		await world.sites.build_now(key)
	await frames(10)
	check(site.acts.size() == 1, "%s : un geste, « %s »" % [key, site.acts[0].text if site.acts.size() else ""])
	var a: Dictionary = site.acts[0]
	var feet := reach(site.marks_of("depart")[0].at + Vector3(0, 0.05, 0), 34.0)
	feet.sort_custom(func(x: Vector3, y: Vector3) -> bool: return x.distance_squared_to(a.at) < y.distance_squared_to(a.at))
	await stand(feet[0], a.at)
	game.update_prompt()
	check(game.prompt.contains(String(a.text)), "%s : la touche F le propose (« %s », à %.1f m)" % [key, game.prompt, feet[0].distance_to(a.at)])
	a.do.call(game)
	return site


func paid(key: String) -> bool:
	return game.progress.plus.get("gestes", {}).has(key)


func gestes() -> void:
	game.progress.plus.erase("gestes")
	var light = game.world.light
	var s = await gesture("relais", 21.0)
	await frames(60 * 11)
	check(s.woken > 0.0 and s.lit > 0.4, "relais : la maison s’est allumée (%.2f)" % s.lit)
	check(paid("relais"), "relais : récompense la première fois")
	s = await gesture("lilas", 16.0)
	var turned: float = s.turned
	await frames(60 * 8)
	check(s.strength > 0.5 and s.turned > turned + 6.0, "lilas : le disque tourne, les pétales valsent")
	await frames(60 * 46)
	check(paid("lilas"), "lilas : récompense à la fin de l’air")
	s = await gesture("ecole", 10.0)
	var most := 0.0
	var away := false
	for i in 200:
		await process_frame
		most = maxf(most, absf(s.swing))
		away = away or s.swallows.age >= 0.0
	check(most > 0.4 and away, "école : la cloche balance de %.0f degrés, les hirondelles sortent" % rad_to_deg(most))
	await frames(60 * 4)
	check(paid("ecole"), "école : récompense")
	s = await gesture("terminus", 15.0)
	await until(func() -> bool: return s.missing().size() > 0, 1.0)
	var next: Array = s.missing()
	await frames(60 * 6)
	check(s.board.shine > 0.5 and s.angle < -5.0, "terminus : la manivelle tourne, le tableau s’éclaire")
	check(next.is_empty() or game.journey.known(next[0].at), "terminus : le lieu annoncé est sur la carte (%s)" % (next[0].name if next.size() else "aucun"))
	check(paid("terminus"), "terminus : récompense")
	s = await gesture("roulottes", 21.5)
	await frames(60 * 6)
	check(s.blaze > 0.8 and s.lit > 0.4, "roulottes : le feu a pris, les lampions suivent")
	game.update_prompt()
	check(game.prompt.contains("S’asseoir"), "roulottes : on peut s’asseoir (« %s »)" % game.prompt)
	s.acts[0].do.call(game)
	await frames(60 * 4)
	check(s.seat.sitting() and not game.input_enabled, "roulottes : assis près du feu")
	await picture("feu")
	await frames(60 * 15)
	check(paid("roulottes"), "roulottes : récompense")
	var key := InputEventKey.new()
	key.physical_keycode = KEY_F
	key.keycode = KEY_F
	key.pressed = true
	Input.parse_input_event(key)
	await frames(60 * 4)
	check(not s.seat.sitting() and game.input_enabled and game.cam.current, "roulottes : la touche F relève, le jeu reprend")
	light.set_hour(12.0)


func world_light():
	return game.world.light
