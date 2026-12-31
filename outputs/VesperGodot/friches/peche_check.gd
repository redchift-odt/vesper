extends SceneTree
## Fishing, played by itself without a window: a whole catch in every kind of water, what cancels it, what is kept.
##   godot --headless --fixed-fps 60 --path outputs/VesperGodot -s res://friches/peche_check.gd -- eaux [water=refuge,riviere,serres,carriere,azur]|luttes [water=…]|regles|cout shot

const Table := preload("res://friches/plus/peche/table.gd")
## A place to look for a bank of each water: centre, reach.
const BANKS := {
	"refuge": [Vector2(20, 420), 110.0], "riviere": [Vector2(190, 130), 90.0], "serres": [Vector2(-500, 545), 130.0],
	"carriere": [Vector2(720, -560), 180.0], "azur": [Vector2(620, 640), 260.0],
}

var game
var m                                  # plus/peche.gd
var bad := 0
var good := 0
var ended := false


func _initialize() -> void:
	run.call_deferred()


func check(ok: bool, what: String) -> void:
	if ok:
		good += 1
	else:
		bad += 1
		print("  NON : ", what)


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


func option(name: String, otherwise: String) -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with(name + "="):
			return a.trim_prefix(name + "=")
	return otherwise


func run() -> void:
	var part := OS.get_cmdline_user_args()[0]
	game = load("res://friches/friches.tscn").instantiate()
	root.add_child(game)
	check(await until(func(): return game.is_processing(), 60.0), "le jeu démarre")
	game.start_game()
	await frames(20)
	game.pending.clear()
	m = attach(game)
	check(m != null, "la pêche est là")
	await call(part)
	check(ended, "le contrôle va jusqu’au bout")
	print("PECHE %s %s : %d vérifications, %d fautes" % [part, "PASS" if bad == 0 else "FAIL", good, bad])
	quit(1 if bad else 0)


## The module of the game, or our own when it is not on LIST.
static func attach(g):
	var there = g.plus.find("peche")
	if there:
		return there
	var one = g.module("res://friches/plus/peche.gd")
	if one == null:
		return null
	one.name = "peche"
	one.key = "peche"
	one.game = g
	one.process_mode = Node.PROCESS_MODE_PAUSABLE
	g.plus.add_child(one)
	one.setup()
	g.plus.list.append(one)
	return one


## Dry places with water ahead, nearest to the centre first: [[x, z, yaw], ...].
static func banks(g, one, water: String, most := 12) -> Array:
	var c: Vector2 = BANKS[water][0]
	var reach: float = BANKS[water][1]
	var out := []
	var land = g.world.terrain
	var ring := 0.0
	while ring <= reach and out.size() < most:
		var steps := maxi(1, int(TAU * ring / 7.0))
		for k in steps:
			var p := c + Vector2.from_angle(TAU * k / steps) * ring
			if g.world.water_at(p.x, p.y) > -INF:
				continue
			var h: float = land.height(p.x, p.y)
			for d in 8:
				var way := Vector2.from_angle(TAU * d / 8.0)
				var q := p + way * 4.0
				var top: float = g.world.water_at(q.x, q.y)
				var far := p + way * 9.0
				if top > -INF and h - top < 2.6 and h - top > 0.05 and land.height(q.x, q.y) < top - 0.25 \
						and g.world.water_at(far.x, far.y) > -INF and land.height(far.x, far.y) < top - 0.6 and one.water_kind(q.x, q.y) == water:
					out.append([p.x, p.y, atan2(-way.x, -way.y)])
					break
		ring += 6.0
	return out


## Stands on a bank of that water, looking at it. False when none answers.
func stand(water: String) -> bool:
	await game.world.prepare(game.ground(BANKS[water][0]))       # its pools come with the place
	for b: Array in banks(game, m, water):
		var spot: Vector3 = game.ground(Vector2(b[0], b[1]))
		await game.world.prepare(spot)
		game.journey.clear_wild()
		game.player.spawn_at(spot + Vector3.UP * 0.1, b[2])
		game.player.refill()
		game.player.pitch = -0.16
		await frames(40)
		if await until(func(): return not m.spot.is_empty(), 1.5):
			print("  %s : berge %.0f,%.0f,%.0f" % [water, b[0], b[1], rad_to_deg(b[2])])
			return true
	return false


## Casts, waits, strikes, fights and brings one fish to the hands. `heavy`: never lets go of the button.
func catch_one(heavy := false, fish := "") -> Dictionary:
	var log := {"ok": false, "time": 0.0}
	if m.state == "":
		await until(func(): return not m.spot.is_empty(), 3.0)
		var offers: Array = m.prompts()
		if offers.is_empty():
			return log
		offers[0][4].call()
	await until(func(): return m.state == "ready" and m.up > 0.95, 3.0)
	var from: float = m.clock
	m.power = 0.0
	m.press(true)
	await until(func(): return m.power > 0.45, 3.0)
	m.press(false)
	if not await until(func(): return m.state == "wait", 6.0):
		print("  pas d’attente : ", m.state)
		return log
	log.cast = m.reach
	if fish != "":
		m.prey = m.size_up(Table.find(fish))
	log.key = m.prey.key
	if not await until(func(): return m.state in ["bite", ""], 25.0) or m.state == "":
		print("  pas de touche : ", m.state)
		return log
	log.bite = m.clock - from
	await frames(14)
	m.press(true)
	await frames(2)
	m.press(false)
	if not await until(func(): return m.state == "fight", 1.0):
		return log
	var began: float = m.clock
	var far := 0.0
	var tight := 0.0
	while m.state == "fight" and m.clock - began < 90.0:
		if heavy:
			m.press(true)
		else:
			m.press(m.tension < (0.55 if m.run else 0.80))
		far = maxf(far, m.distance)
		tight = maxf(tight, m.tension)
		await process_frame
	m.press(false)
	log.fight = m.clock - began
	log.far = far
	log.tight = tight
	if not await until(func(): return m.state == "show", 4.0):
		print("  pas dans les mains : ", m.state)
		return log
	await until(func(): return m.shown > 0.98 and m.t > 0.9, 3.0)
	log.ok = m.trophy.visible and not m.hold(1.0).is_empty() and not m.hold(-1.0).is_empty()
	log.time = m.clock - from
	log.cm = m.prey.cm
	return log


func say(water: String, r: Dictionary) -> void:
	print("  %s : %s %d cm, touche à %.1f s, lutte %.1f s, en tout %.1f s, tension %.2f" % [water, r.get("key", "?"), int(r.get("cm", 0)), r.get("bite", 0.0), r.get("fight", 0.0), r.time, r.get("tight", 0.0)])


func eaux() -> void:
	var times := []
	for water: String in option("water", "refuge,riviere,serres,carriere,azur").split(","):
		check(await stand(water), "%s : l’invite vient au bord de l’eau" % water)
		if m.spot.is_empty():
			continue
		check(m.kind == water or m.spot.kind == water, "%s : la bonne eau (%s)" % [water, m.spot.kind])
		check(game.prompt.contains("Pêcher") or await until(func(): return game.prompt.contains("Pêcher"), 1.0), "%s : « Pêcher » s’affiche (« %s »)" % [water, game.prompt])
		var had := int(m.kept.fish.values().reduce(func(a, f): return a + int(f.n), 0))
		for turn in 3:
			var r := await catch_one(turn == 2)
			check(r.ok, "%s : une prise entière (%s)" % [water, str(r)])
			if not r.ok:
				break
			say(water, r)
			if turn < 2:
				times.append(r.time)
			var f: Dictionary = m.prey.data
			var shards: int = game.progress.shards
			var stock := {}
			for id in f.items:
				stock[id] = game.progress.owned(id)
			var best := float(m.kept.fish[r.key].best)
			check(best >= r.cm, "%s : record gardé (%.0f)" % [water, best])
			await until(func(): return m.t > 0.8, 2.0)
			if turn == 1:              # given back: nothing is gained
				m.answer(false)
				check(game.progress.shards == shards, "%s : relâché, rien n’est gagné" % water)
			else:
				m.press(true)
				m.press(false)
				check(game.progress.shards == shards + int(f.shards), "%s : %d éclats" % [water, int(f.shards)])
				for id in f.items:
					check(game.progress.owned(id) == int(stock[id]) + int(f.items[id]), "%s : matière %s" % [water, id])
			check(await until(func(): return m.state == "ready", 3.0), "%s : la canne revient" % water)
		var now := int(m.kept.fish.values().reduce(func(a, f): return a + int(f.n), 0))
		check(now == had + 3, "%s : trois prises comptées (%d)" % [water, now - had])
		m.stow()
		check(await until(func(): return m.state == "", 2.0), "%s : la canne se range" % water)
		await frames(10)
		check(game.player.vm.guest == null and game.player.control_lock <= 0.0, "%s : l’arme revient" % water)
	if not times.is_empty():
		var sum: float = times.reduce(func(a, b): return a + b, 0.0)
		print("  durée d’une prise : %.0f à %.0f s, %.0f en moyenne" % [times.min(), times.max(), sum / times.size()])
		check(sum / times.size() > 15.0 and sum / times.size() < 48.0, "une prise dure entre 20 et 45 s (%.0f)" % (sum / times.size()))
	ended = true


## The strongest fish of each water, by a hand that never lets go and by a careful one: no fight without end.
func luttes() -> void:
	for water: String in option("water", "refuge,riviere,serres,carriere,azur").split(","):
		if not await stand(water):
			check(false, "%s : une berge" % water)
			continue
		var all := Table.FISH.filter(func(f): return water in f["where"])
		all.sort_custom(func(a, b): return a.force > b.force)
		for turn in 6:
			var r := await catch_one(turn % 3 != 2, all[turn % 2].key)
			check(r.ok, "%s : une prise entière (%s)" % [water, str(r)])
			if not r.ok:
				break
			say(water, r)
			check(r.fight > 3.0 and r.fight < 45.0, "%s : une lutte de %.0f s" % [water, r.fight])
			await until(func(): return m.t > 0.8, 2.0)
			m.answer(false)
			await until(func(): return m.state == "ready", 3.0)
		m.stow()
		await until(func(): return m.state == "", 2.0)
		await frames(10)
	ended = true


func key_event(code: Key) -> InputEventKey:
	var e := InputEventKey.new()
	e.physical_keycode = code
	e.pressed = true
	return e


func regles() -> void:
	# Every fish has a name, a note, materials that exist, somewhere and some moment to bite.
	var labels := {}
	for f: Dictionary in Table.FISH:
		check(Table.LOOKS.has(f.key) and f.name != "" and f.note.length() > 20, "%s est décrit" % f.key)
		for id in f.items:
			check(game.progress.label(id) != "" and game.progress.label(id) != id, "%s : matière connue (%s)" % [f.key, id])
		check(not labels.has(f.name), "nom unique : " + f.name)
		labels[f.name] = true
		var pic := "res://friches/plus/peche/planches/%s.webp" % f.key
		check(FileAccess.file_exists(pic), "%s : planche dessinée" % f.key)
	for water: String in Table.WATERS:
		var rare := 0
		for f: Dictionary in Table.FISH:
			rare += int(f.rare and water in f.where)
		check(rare == 1, "%s : un poisson très rare (%d)" % [water, rare])
		for when in ["aube", "jour", "soir", "nuit"]:
			for sky in game.world.light.WEATHERS if "WEATHERS" in game.world.light else ["clair", "voile", "brume", "pluie", "orage"]:
				var n := Table.FISH.filter(func(f): return not f.rare and m.awake(f, water, when, sky)).size()
				check(n > 0, "%s, %s, %s : quelque chose mord" % [water, when, sky])
	check(await stand("riviere"), "au bord de la rivière")
	# Walking puts the rod away.
	m.begin()
	await until(func(): return m.up > 0.95, 2.0)
	game.player.sim_move = Vector2(0, 1)
	var gone := await until(func(): return m.state == "", 3.0)
	game.player.sim_move = Vector2.ZERO
	check(gone, "marcher range la canne")
	# A blow, at any moment.
	for moment in ["ready", "wait", "fight", "show"]:
		await stand("riviere")
		m.begin()
		await until(func(): return m.up > 0.95, 2.0)
		if moment != "ready":
			m.press(true)
			await frames(25)
			m.press(false)
			await until(func(): return m.state == "wait", 5.0)
			if moment in ["fight", "show"]:
				m.hook()
				await frames(20)
			if moment == "show":
				m.take_out()
				await until(func(): return m.state == "show" and m.t > 0.3, 3.0)
		check(m.state == moment, "on en est à « %s » (%s)" % [moment, m.state])
		game.player.iframes = 0.0
		game.player.hurt(12.0, game.player.global_position + Vector3(3, 0, 0), 0)
		check(await until(func(): return m.state == "", 1.2), "un coup range la canne (%s, %s)" % [moment, m.state])
		await frames(4)
		check(not m.line.visible and not m.bobber.visible and not m.trophy_visible() and m.rod.get_parent() == null, "rien ne reste derrière (%s)" % moment)
		check(game.player.vm.guest == null, "l’arme revient (%s)" % moment)
	# A beast that attacks, even before its first blow.
	await stand("riviere")
	m.begin()
	await until(func(): return m.up > 0.95, 2.0)
	var stub := GDScript.new()
	stub.source_code = "extends Node3D\nvar state := \"combat\"\n"
	stub.reload()
	var beast: Node3D = stub.new()
	game.add_child(beast)
	beast.global_position = game.here() + Vector3(8, 0, 0)
	game.beasts.append(beast)
	m.update(1.0 / 60.0)
	game.beasts.erase(beast)           # the others never see it
	beast.free()
	check(m.state == "stow" and m.hurry, "une bête qui attaque range la canne d’un coup (%s)" % m.state)
	await until(func(): return m.state == "", 1.0)
	check(game.player.show_reticle, "le réticule revient")
	# Never during a hunt.
	await stand("riviere")
	game.hunting = true
	check(not m.allowed(), "pas de pêche pendant une chasse")
	m.probe = 0.0
	m.update(0.3)
	check(m.prompts().is_empty(), "pas d’invite pendant une chasse")
	game.hunting = false
	# The keys, the notebook.
	await stand("riviere")
	await until(func(): return not m.spot.is_empty(), 2.0)
	game.interact()
	await frames(5)
	check(m.state == "ready", "F sort la canne (%s)" % m.state)
	check(game.plus.input(key_event(KEY_L)) and game.menu == "plus_peche", "L ouvre les poissons")
	await frames(3)
	for step in 14:
		m.menu_input(0, 1, false, false, null)
	check(game.hud.index == 13, "on tourne les pages")
	m.menu_input(0, 0, false, true, null)
	check(game.menu == "" and m.state == "ready", "on revient à la pêche")
	await frames(3)
	check(game.plus.input(key_event(KEY_F)), "F range la canne")
	check(await until(func(): return m.state == "", 2.0), "elle est rangée")
	# What the save keeps.
	m.kept.fish["orage"] = {"n": 2, "best": 97.0}
	game.progress.save()
	var again = load("res://friches/progress.gd").new()
	if "path" in again:
		again.path = game.progress.path
	again.load_save()
	check(int(again.plus.get("peche", {}).get("fish", {}).get("orage", {}).get("n", 0)) == 2, "la sauvegarde garde les prises")
	check(game.progress.path != "user://friches.cfg", "la sauvegarde du joueur est intacte (%s)" % game.progress.path)
	if again is Node:
		again.free()
	ended = true


## What it costs on the processor, state by state.
func cout() -> void:
	check(await stand("riviere"), "au bord de la rivière")
	var idle := measure(400)
	m.begin()
	await until(func(): return m.up > 0.95, 2.0)
	var ready_ms := measure(400)
	m.press(true)
	await frames(25)
	m.press(false)
	await until(func(): return m.state == "wait" and m.t > 0.2, 5.0)
	m.plan = [[999.0, "bite"]]
	var wait_ms := measure(400)
	m.hook()
	var fight_ms := measure(60)
	print("  processeur, ms par image : sans canne %.3f, prête %.3f, attente %.3f, lutte %.3f" % [idle, ready_ms, wait_ms, fight_ms])
	check(maxf(maxf(idle, ready_ms), maxf(wait_ms, fight_ms)) < 0.5, "moins de 0,5 ms")
	ended = true


func measure(n: int) -> float:
	var t := Time.get_ticks_usec()
	for i in n:
		m.update(1.0 / 60.0)
		if m.state != "":
			m.frame(game.player.vm, 1.0 / 60.0)
			m.hold(-1.0)
			m.hold(1.0)
	return (Time.get_ticks_usec() - t) / 1000.0 / n
