extends SceneTree
## Plays the whole loop of the game without a window and says what does not hold:
## godot --headless --fixed-fps 60 --path outputs/VesperGodot -s res://friches/loop_check.gd -- hunt|land|village|guide|carnet|vent [wells=0-17]|road|echos [scenes=0-13]|suites|hameaux|pistes shot
## hunt: accept, kill, carve, results, forge, class. land: discovery, travel, faint, roamers, save.
## village: talk, errands, meals, trades, rest, contracts. ("shot" keeps the player's save untouched.)

var game
var bad := 0
var good := 0
var ended := false                     # a script error stops a part before its last line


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


func run() -> void:
	var part := OS.get_cmdline_user_args()[0]
	game = load("res://friches/friches.tscn").instantiate()
	root.add_child(game)
	check(await until(func(): return game.is_processing(), 60.0), "le jeu démarre")
	check(game.menu == "title", "écran titre")
	game.start_game()
	await frames(20)
	check(game.input_enabled and game.menu == "", "la partie commence")
	# Room for the end of the capture options: "shot" would quit the game after a few seconds.
	game.pending.clear()
	await call(part)
	check(ended, "le contrôle va jusqu’au bout")
	print("LOOP %s %s : %d vérifications, %d fautes" % [part, "PASS" if bad == 0 else "FAIL", good, bad])
	quit(1 if bad else 0)


func hunt() -> void:
	var p = game.progress
	game.open_menu("board")
	check(paused, "le tableau met en pause")
	game.board_accept()
	check(game.hunting and game.target != null, "chasse acceptée")
	check(not paused and game.input_enabled, "le jeu reprend")
	await frames(30)
	var b = game.target
	if b == null:
		return
	var spot: Vector3 = b.global_position
	check(spot.distance_to(game.zone_center("plaza")) < 40.0, "la bête est sur son territoire")
	game.player.spawn_at(game.open_spot(spot + Vector3(18, 0, 0), 0.6), 0.0)
	await frames(60)
	check(game.spotted, "bête repérée")
	# Hit its parts the way weapons do, until it falls.
	for i in 400:
		if b.state == "dead":
			break
		game.player.hp = game.player.max_hp
		var zones: Array = b.hitboxes()
		var h: Dictionary = zones[i % zones.size()]
		b.take_hit(h.part, b.max_hp * 0.006, h.center, {})
		await frames(1)
	check(b.state == "dead", "la bête tombe (état %s, %d PV)" % [b.state, int(b.hp)])
	check(game.end_timer > 0.0, "temps de dépeçage")
	var stood := 0
	for c in b.carve_points():
		game.player.spawn_at(c.at + Vector3(0, 0.3, 0), 0.0)
		while int(c.left) > 0 and stood < 40:
			stood += 1
			game.prompt_action = "carve:%d:%s" % [game.beasts.find(b), c.id]
			game.interact()
			await until(func(): return game.busy_left <= 0.0, 3.0)
			for again in b.carve_points():
				if again.id == c.id:
					c = again
	check(stood > 0 and not game.loot.is_empty(), "trophées dépecés : %s" % str(game.loot))
	check(await until(func(): return game.menu == "results", 100.0), "écran de résultats")
	check(game.results.get("won", false), "chasse gagnée")
	check(p.cleared.has("q0") and p.shards >= 600, "récompense versée")
	await game.accept_results()
	check(await until(func(): return game.input_enabled and game.menu == "", 6.0), "retour au village")
	check(game.quest.is_empty() and game.target == null, "chasse close")
	check(p.unlocked(p.QUESTS[1]), "chasse suivante ouverte")
	check(p.contracts().size() == 3, "trois contrats du jour")
	# Forge and class.
	for id in p.TALISMANS[0].cost:
		p.add(id, 9)
	p.shards += 1000
	game.open_menu("forge")
	game.hud.index = 0
	game.forge_accept()
	check("hellfire" in p.equipped and float(game.stats.damage) > 1.2, "talisman forgé et porté")
	# The other trade of the forge: the weapon of the class in hand, up to its last state.
	game.turn_page(1)
	var own: String = game.classes[p.class_index].key
	var plain := float(game.player.stat("damage", 1.0))
	for u in p.Classes.UPGRADES[own]:
		for id in u.cost:
			p.add(id, int(u.cost[id]))
		p.shards += int(u.price)
		check(p.can_improve(own), "refonte payable : " + String(u.name))
		game.forge_accept()
	check(int(p.arms.get(own, 0)) == 2 and p.next_arm(own).is_empty(), "arme au sommet")
	check(game.player.weapon_tier() == 2 and float(game.player.stat("damage", 1.0)) > plain * 1.1, "l’arme refaite frappe plus fort")
	game.close_menu()
	for i in game.classes.size():
		p.class_index = i
		game.player.set_class(i)
		await frames(8)
	check(true, "classes")
	ended = true


func land() -> void:
	var j = game.journey
	var p = game.progress
	await frames(60)
	var before: float = j.explored()
	j.reveal(Vector2(-560, 560), 300.0)
	check(j.explored() > before, "la carte se découvre")
	for key in ["tunnels", "greve", "gazometre", "lande", "clairiere", "plaza"]:
		var at: Vector3 = j.centre(key)
		check(j.label(key) != key, "nom de " + key)
		check(at.y > j.atlas.WATER - 0.5 or key == "greve", "%s au sec (%.1f)" % [key, at.y])
	for key in ["quai", "bergerie", "triage", "pontons", "cabanes", "porte"]:
		if not key in p.places_found:
			p.places_found.append(key)
	check(game.hud.outposts().filter(func(o): return o.open).size() == 7, "sept abris ouverts")
	for key in ["quai", "bergerie", "porte", "refuge"]:
		var t := Time.get_ticks_msec()
		await j.travel(key)
		var at: Vector3 = game.here()
		var goal: Vector2 = j.atlas.places[key].at
		check(Vector2(at.x, at.z).distance_to(goal) < float(j.atlas.places[key].radius) + 20.0, "arrivée à %s" % key)
		await frames(60)
		check(absf(game.here().y - at.y) < 2.5, "%s : le sol porte (%.1f → %.1f)" % [key, at.y, game.here().y])
		check(game.input_enabled, "%s : la main est rendue" % key)
		print("  voyage %s : %d ms" % [key, Time.get_ticks_msec() - t])
	# A territory has its master, who leaves once the hunter is far.
	var lair: Vector3 = j.centre("clairiere")
	game.player.spawn_at(game.open_spot(lair + Vector3(0, 0, 150), 0.6), 0.0)
	check(await until(func(): return j.roamers.has("clairiere"), 6.0), "une bête rôde dans la clairière")
	game.player.spawn_at(game.ground(Vector2(30, 420)), 0.0)
	check(await until(func(): return not j.roamers.has("clairiere"), 6.0), "elle est oubliée de loin")
	# Fainting.
	game.player.spawn_at(game.ground(Vector2(-140, -470)), 0.0)
	await frames(10)
	game._on_fainted()
	check(await until(func(): return game.input_enabled and not j.travelling, 12.0), "réveil après évanouissement")
	check(j.home_at(game.here(), 25.0) == "bergerie", "réveil à l’abri le plus proche (%s)" % j.home_at(game.here(), 25.0))
	# The map, then the save.
	game.open_menu("map")
	await frames(5)
	check(paused, "la carte met en pause")
	game.close_menu()
	p.save()
	var again = load("res://friches/progress.gd").new()
	again.path = p.path
	again.load_save()
	check(again.places_found.size() == p.places_found.size() and again.seen == j.seen or again.seen.size() == j.seen.size(), "sauvegarde relue")
	ended = true


## First steps: the next goal follows the progress, a gesture is shown once and forgotten when done.
func guide() -> void:
	var p = game.progress
	var g = game.guide
	var me = game.player
	check(g.goal().text.contains("tableau"), "premier but : le tableau")
	check(g.goal().at.is_finite() and g.goal().at.distance_to(game.camp_point("board")) < 0.1, "le but est au tableau")
	p.tips = false
	check(g.goal().is_empty(), "conseils coupés")
	p.tips = true
	me.hp = me.max_hp * 0.3
	check(await until(func(): return g.now.get("id", "") == "potion", 14.0), "blessé : la potion est proposée (%s)" % g.now.get("id", "rien"))
	me.use_item("potion")
	check(await until(func(): return g.has("potion"), 4.0), "potion bue : le geste est retenu")
	check(await until(func(): return g.now.is_empty(), 3.0), "la carte s’en va")
	p.save()
	var again = load("res://friches/progress.gd").new()
	again.path = p.path
	again.load_save()
	check("potion" in again.lessons, "le geste est gardé")
	p.cleared["q0"] = 1
	for id in p.LABELS:
		p.add(id, 6)
	p.shards = 4000
	check(g.goal().text.contains("talisman"), "puis le premier talisman (%s)" % g.goal().get("text", ""))
	p.forge(p.TALISMANS[0].id)
	check(g.goal().text.contains("arme"), "puis l’arme (%s)" % g.goal().get("text", ""))
	p.improve(game.class_data().key)
	check(g.goal().text.contains("«"), "puis la chasse suivante (%s)" % g.goal().get("text", ""))
	for q in p.QUESTS:
		p.cleared[q.id] = 1
	p.vespers = false
	check(g.goal().text.contains("Cloche"), "enfin la Grande Cloche")
	p.vespers = true
	check(g.goal().is_empty(), "plus de but : la vallée est à soi")
	game.start_quest(p.QUESTS[0])
	check(g.goal().is_empty(), "silence pendant une chasse")
	ended = true


## The notebook and the camera: every page can be found from where it was painted.
func carnet() -> void:
	var c = game.plus.find("carnet")
	var p = game.progress
	var me = game.player
	var pages: Array = c.Pages.PAGES
	check(c.sealed(pages[-1]), "la dernière page attend les autres")
	for q in pages:
		var eye: Vector3 = c.Pages.eye(q, game.world)
		await game.world.prepare(eye)
		me.spawn_at(eye - Vector3.UP * float(q.eye), deg_to_rad(q.yaw))
		me.pitch = deg_to_rad(q.pitch)
		check(await until(func(): return not c.scene.is_empty(), 4.0), "« %s » : la page reconnaît l’endroit (à %.1f m)" % [q.title, game.cam.global_position.distance_to(eye)])
		check(not game.input_enabled, "« %s » : la main est prise" % q.title)
		if not c.scene.is_empty():
			c.scene.t = 3.1
			await frames(3)
			c.scene.t = 10.1
		check(await until(func(): return game.input_enabled, 3.0), "« %s » : la main est rendue" % q.title)
		check(game.cam.current, "« %s » : l’œil revient" % q.title)
	check(p.plus.carnet.found.size() == pages.size(), "carnet complet (%d)" % p.plus.carnet.found.size())
	check("carnet4" in p.perks and p.stats().max_hp >= 25.0, "le cadeau des quatre pages")
	var again = load("res://friches/progress.gd").new()
	again.path = p.path
	again.load_save()
	check(again.plus.get("carnet", {}).get("found", []).size() == pages.size(), "le carnet est gardé")
	# The camera, on the first beast.
	game.start_quest(p.QUESTS[0])
	var ph = game.plus.find("photo")
	var b = game.target
	await game.world.prepare(b.global_position)
	var light = game.world.light
	var hour: float = light.hour
	ph.enter()
	check(paused and ph.on and game.plus.view == ph.cam, "l’appareil photo arrête le temps")
	ph.row = 0
	ph.change(1)
	ph.change(1)
	ph.row = 1
	ph.change(1)
	ph.cam.global_position = b.global_position + Vector3(0, 2.2, 9)
	ph.cam.look_at(b.global_position + Vector3.UP * 1.7)
	await frames(2)
	ph.cam.global_position = b.global_position + Vector3(0, 2.2, 9)
	ph.cam.look_at(b.global_position + Vector3.UP * 1.7)
	ph.sitters(Image.create(160, 90, false, Image.FORMAT_RGB8))
	check(int(ph.kept.shots.get("b0", 0)) >= 1, "le portrait entre au carnet (%s)" % str(ph.kept.shots))
	ph.leave()
	check(not paused and game.input_enabled and absf(light.hour - hour) < 0.05 and light.weather == "clair", "le temps reprend où il était")
	ended = true


## Every column carries the glider to its top, every wind can be followed: a plain pilot flies them all.
func vent() -> void:
	var v = game.plus.find("vent")
	var me = game.player
	var span := String(game.auto.get("wells", "0-%d" % (v.wells.size() - 1))).split("-")
	for i in range(int(span[0]), int(span[-1]) + 1):
		var w: Dictionary = v.wells[i]
		var name: String = w.data.name
		await game.world.prepare(w.foot)
		game.journey.clear_wild()
		me.spawn_at(w.foot + Vector3.UP * 0.2, 0.0)
		me.refill()
		await frames(10)
		if w.data.has("way"):
			me.global_position = w.foot + Vector3(2.0, 0.3, 3.4)
			await frames(3)
			check(v.prompts().size() == 1, "« %s » : on peut suivre le vent" % name)
			v.start(w)
			me.spawn_at(w.foot + Vector3.UP * 0.2, 0.0)
			await frames(5)
		me.sim_press("jump")
		me.sim_hold("jump", true)
		var top: float = w.foot.y + w.tall - 7.0
		var up := await until(func(): return me.global_position.y > top, 14.0)
		if not up:
			for k in me.get_slide_collision_count():
				var hit = me.get_slide_collision(k)
				print("    contre ", hit.get_collider(), " en ", hit.get_position(), ", normale ", hit.get_normal())
			print("    lift ", me.lift_air, " vitesse ", me.velocity, " chasseur ", me.global_position, " pied ", w.foot)
		check(up, "« %s » : l’air monte jusqu’en haut (%.0f m sur %.0f, %s, %.1f m à côté)" % [name, me.global_position.y - w.foot.y, w.tall, me.state, Vector2(me.global_position.x - w.foot.x, me.global_position.z - w.foot.z).length()])
		if not w.data.has("way") or not up:
			me.sim_hold("jump", false)
			v.run = {}
			continue
		var t := 0.0
		while not v.run.is_empty() and t < 100.0:
			var r: Dictionary = v.run
			var to: Vector3 = r.rings[r.next] - (me.global_position + Vector3.UP)
			var flat := Vector2(to.x, to.z).length()
			me.yaw = lerp_angle(me.yaw, atan2(-to.x, -to.z), 0.12)
			# What the glider loses by itself over that distance; the nose does the rest.
			var need := -to.y / maxf(flat, 1.0) - 0.19
			me.pitch = lerpf(me.pitch, -clampf(need * 1.6, -0.5, 0.8), 0.15)
			await frames(1)
			t += 1.0 / 60.0
		me.sim_hold("jump", false)
		var e: Dictionary = v.ended
		check(not e.is_empty(), "« %s » : l’arrivée est atteinte (anneau %s)" % [name, "" if v.run.is_empty() else str(v.run.next)])
		if not e.is_empty():
			check(e.missed == 0, "« %s » : aucun anneau hors d’atteinte (%d)" % [name, e.missed])
			print("  %s : %s, %s, %d manqués, %d anneaux" % [w.data.key, v.seconds(e.time), v.GRADES[e.grade], e.missed, v.path(w).size()])
	ended = true


## What happens on the road: a star, a wisp, a parcel, each to its end.
func road() -> void:
	var r = game.plus.find("rencontres")
	var p = game.progress
	var me = game.player
	var spot: Vector3 = game.ground(Vector2(-60, 640))
	await game.world.prepare(spot)
	me.spawn_at(spot, PI)
	await frames(10)
	r.wait = 0.05
	game.world.light.set_hour(13.0)
	check(await until(func(): return r.now.get("kind", "") == "parcel", 3.0), "de jour, un colis descend")
	if not r.now.is_empty():
		check(await until(func(): return r.now.down, 40.0), "le colis se pose")
		me.spawn_at(game.open_spot(r.now.at + Vector3(1.5, 0, 0), 0.5), PI * 0.5)
		await frames(4)
		me.look_at_point(r.now.at + Vector3.UP * 0.4)
		check(await until(func(): return game.prompt.contains("colis"), 3.0), "on peut l’ouvrir (« %s »)" % game.prompt)
		var had: int = p.shards + int(game.bag.potion)
		game.interact()
		check(game.menu == "plus_rencontres" and r.letter.got != "", "la lettre s’ouvre (%s)" % r.letter.get("got", ""))
		check(p.shards + int(game.bag.potion) > had, "le colis contient quelque chose")
		game.close_menu()
	check(r.now.is_empty() and r.wait > 100.0, "puis la route est calme")
	game.world.light.set_hour(0.5)
	r.begin("star")
	check(await until(func(): return r.now.get("down", false), 4.0), "l’étoile tombe")
	if not r.now.is_empty():
		me.spawn_at(game.open_spot(r.now.at + Vector3(1.5, 0, 0), 0.5), PI * 0.5)
		await frames(4)
		me.look_at_point(r.now.at + Vector3.UP * 0.5)
		check(await until(func(): return game.prompt.contains("étoile"), 3.0), "on peut la ramasser")
		var rare := 0
		for id in p.RARE:
			rare += p.owned(id)
		game.interact()
		var after := 0
		for id in p.RARE:
			after += p.owned(id)
		check(after == rare + 1, "elle donne une matière rare")
	r.begin("wisp")
	check(r.now.get("kind", "") == "wisp", "un follet attend")
	if not r.now.is_empty():
		var goal: Vector3 = r.now.at
		var t := 0.0
		while not r.now.is_empty() and t < 120.0:       # followed step by step
			var to: Vector3 = r.now.pos - me.global_position
			to.y = 0.0
			if to.length() > 7.0:
				var next: Vector3 = me.global_position + to.normalized() * 0.16
				next.y = maxf(game.world.terrain.height(next.x, next.z), game.world.water_at(next.x, next.z)) + 0.05
				me.spawn_at(next, atan2(-to.x, -to.z))
			await frames(1)
			t += 1.0 / 60.0
		if not r.now.is_empty():
			print("    follet en ", r.now.pos, ", secret en ", goal, ", chasseur en ", me.global_position, ", ", me.state)
		check(r.now.is_empty(), "le follet va jusqu’à son secret")
		check(Vector2(me.global_position.x - goal.x, me.global_position.z - goal.z).length() < 16.0, "le secret est là (à %.0f m)" % me.global_position.distance_to(goal))
	ended = true


## The echoes: each one stands on its floor, wakes up, says its words to the end and is counted once.
func echos() -> void:
	var e = game.plus.find("echos")
	var p = game.progress
	var all: Array = e.Scenes.SCENES
	var span := String(game.auto.get("scenes", "0-%d" % (all.size() - 1))).split("-")
	game.world.light.set_hour(23.0)
	for i in range(int(span[0]), int(span[-1]) + 1):
		var d: Dictionary = all[i]
		game.world.light.set_hour(23.0)
		if d.has("after"):
			check(not e.open(d) or all.all(func(o): return o == d or e.heard(o.id)), "la dernière heure attend les autres")
			for o in all:
				if o != d and not e.heard(o.id):
					e.kept.heard.append(o.id)
		await e.visit(d.id)
		var back := {"x": game.player.global_position}
		game.player.global_position += Vector3.UP * 0.1
		await frames(3)
		game.world.light.set_hour(23.0)
		check(e.veil() > 0.5, "il fait nuit")
		var s := {}
		for k in 400:
			e.update(1.0 / 60.0)
			if e.on.has(d.id) and e.on[d.id].state == "alive":
				s = e.on[d.id]
				break
			if k % 20 == 0:
				await frames(1)
		check(not s.is_empty(), "« %s » s’éveille" % d.place)
		if s.is_empty():
			print("    chasseur en %s, scène %s" % [game.here(), [e.on[d.id].node.position, e.on[d.id].state, e.on[d.id].there] if e.on.has(d.id) else "absente"])
			continue
		var said := {}
		var low := 0.0
		var jump := 0.0
		var last: Array = s.figs.map(func(f): return f.position)
		var t := 0.0
		while s.state == "alive" and t < d.long + 3.0:
			for k in 6:
				e.update(1.0 / 60.0)
				t += 1.0 / 60.0
				if e.said > 0.9:
					said[e.words] = true
				for n in s.figs.size():
					if is_instance_valid(s.figs[n]):
						jump = maxf(jump, last[n].distance_to(s.figs[n].position))
						last[n] = s.figs[n].position
						low = maxf(low, absf(s.figs[n].ground))
			game.player.global_position = back.x
			game.player.velocity = Vector3.ZERO
			await frames(1)
		check(said.size() == d.lines.size(), "« %s » : tout est dit (%d sur %d)" % [d.place, said.size(), d.lines.size()])
		check(e.heard(d.id), "« %s » compte" % d.place)
		check(jump < 0.45, "« %s » : personne ne saute d’un endroit à l’autre (%.2f m)" % [d.place, jump])
		print("  %s : %d personnes, %d répliques, dénivelé %.2f m, plus grand pas %.2f m" % [d.id, d.cast.size(), said.size(), low, jump])
		if d.has("after"):
			check("echos" in p.perks and is_equal_approx(p.stats().cooldown, 0.9), "le dernier dimanche rend les techniques plus vives")
	ended = true


## The later chapters of the village: offered in order, each one can be done, pays and gives what it says.
func suites() -> void:
	var s = game.plus.find("suites")
	var p = game.progress
	var folk: Array = game.people().map(func(w): return w.key)
	for e in game.Village.ERRANDS:
		check(s.next_errand(e.who).is_empty(), "rien de plus tant que la première requête court (%s)" % e.who)
		p.errands[e.id] = {"state": "done"}
	var paid := 0
	for who in folk:
		for n in 2:
			var e: Dictionary = game.errand_for(who)
			check(not e.is_empty() and game.errand_state(e) == "new", "%s : chapitre %d proposé" % [who, n + 2])
			game.talk(who)
			game.talk_next()
			check(game.talking.get("line", "") == e.ask, "%s demande : %s" % [who, e.title])
			game.talk_next()
			check(game.errand_state(e) == "open", "acceptée : " + e.title)
			var t: Array = game.Village.tally(e, p)
			check(t[0] < t[1] and t[2] != "", "%s : pas encore faite (%s)" % [e.title, t[2]])
			var need: Dictionary = e.need
			for id in need.get("items", {}):
				check(p.LABELS.has(id), "matière connue : " + id)
				p.add(id, int(need.items[id]))
			for k in need.get("places", []) + ([need.place] if need.has("place") else []):
				check(game.journey.atlas.places.has(k), "lieu connu : " + k)
				p.places_found.append(k)
			if need.has("regions"):
				p.regions_found = range(need.regions)
			if need.has("relics"):
				p.relics_found = range(need.relics).map(func(i): return str(i))
			if need.has("arms"):
				p.arms[game.classes[0].key] = 1
			if need.has("vespers"):
				p.vespers = true
			if need.has("kept"):
				var m = game.plus.find(need.kept[0])
				check(m != null and m.kept.has(need.kept[1]) or need.kept[1] == "shots", "%s compte bien %s" % need.kept.slice(0, 2))
				if need.kept[1] in ["best", "shots"]:
					m.kept[need.kept[1]] = {}
					for i in need.kept[2]:
						m.kept[need.kept[1]][str(i)] = {"grade": 0, "time": 1.0, "stars": 1}
				else:
					m.kept[need.kept[1]] = range(need.kept[2]).map(func(i): return str(i))
			check(game.errand_state(e) == "ready", "prête : " + e.title)
			var had: int = p.shards
			game.talk(who)
			check(game.errand_state(e) == "done" and p.shards == had + int(e.shards) and game.talking.line == e.thanks, "rendue et payée : " + e.title)
			game.talk_next()
			paid += 1
			if e.has("perk"):
				check(p.GIFTS.has(e.perk) or game.Village.DISHES.any(func(d): return d.get("perk", "") == e.perk), "l’avantage existe : " + e.perk)
	check(paid == 16, "seize chapitres (%d)" % paid)
	check(game.stats.damage > 1.04 and game.stats.speed > 1.04, "les avantages comptent tout de suite")
	var known := ["vespers", "echos1", "echos13", "echosfin", "carnet1", "carnet12", "vent1", "colis1", "star", "wisp", "photo1", "arme1", "riche", "blesse", "nuit", "aube", "pluie", "brume"]
	for who in s.REMARKS:
		check(who in folk, "habitant connu : " + who)
		for r in s.REMARKS[who]:
			var w: String = r[0]
			check(w in known or w.begins_with("@") and game.journey.atlas.places.has(w.substr(1)) or p.QUESTS.any(func(q): return q.id == w), "remarque possible : %s %s" % [who, w])
	p.vespers = true
	s.kept.said = []
	check(s.remark("tao") != "" and s.kept.said.size() == 1, "une remarque ne se dit qu’une fois")
	ended = true


## The round: every hamlet can be reached and walked through, every letter taken and brought to the next one.
func hameaux() -> void:
	var m = game.plus.find("hameaux")
	var p = game.progress
	var me = game.player
	var nav = game.world.nav
	check(m.boxes.size() == m.LETTERS.size(), "une lettre par hameau")
	var id: String = m.boxes.keys()[0]
	var ring := []
	for n in m.boxes.size():
		ring.append(id)
		var b: Dictionary = m.boxes[id]
		var name: String = b.data.name
		var spot: Vector3 = b.at + b.node.global_basis.z * 1.5
		await game.world.prepare(spot)
		game.world.light.set_hour(12.0)
		me.spawn_at(game.open_spot(spot, 0.5), 0.0)
		await frames(26)
		check(id in m.kept.seen, "%s : le hameau est vu" % name)
		check(absf(me.global_position.y - game.world.terrain.height(me.global_position.x, me.global_position.z)) < 0.6, "%s : on se tient sur le sol" % name)
		me.look_at_point(b.at)
		await frames(4)
		if n > 0:
			check(game.prompt.begins_with("Glisser"), "%s : la lettre attendue se dépose (« %s »)" % [name, game.prompt])
			var had: int = p.shards
			game.interact()
			check(game.menu == "plus_hameaux" and p.shards == had + m.PAY, "%s : la lettre est lue et payée" % name)
			game.close_menu()
			await frames(3)
		check(game.prompt.begins_with("Prendre"), "%s : une lettre attend (« %s »)" % [name, game.prompt])
		game.interact()
		check(game.menu == "plus_hameaux" and not b.letter.visible, "%s : l’enveloppe est prise" % name)
		game.close_menu()
		await frames(2)
		check(m.carried() == [id], "une lettre à la fois dans la poche (%s)" % [m.carried()])
		# The road stays open through the hamlet.
		var way := Vector2.from_angle(b.data.way)
		check(nav.walkable(game.ground(b.data.at + way * 30.0)) or nav.walkable(game.ground(b.data.at + way * 36.0)), "%s : la route sort d’un côté" % name)
		check(nav.walkable(game.ground(b.data.at - way * 30.0)) or nav.walkable(game.ground(b.data.at - way * 36.0)), "%s : et de l’autre" % name)
		for h in b.data.houses:
			check(not nav.walkable(game.ground(Vector2(h[1], h[2]))), "%s : aucune bête dans %s" % [name, h[0]])
		var next: String = m.LETTERS[id].to
		var road: PackedVector3Array = nav.route(game.ground(b.data.at), game.ground(m.boxes[next].data.at))
		check(road.size() > 1, "on va à pied de %s à %s" % [name, m.boxes[next].data.name])
		id = next
	check(id == ring[0] and ring.size() == m.boxes.size(), "la tournée fait le tour")
	var home: Dictionary = m.boxes[id]
	await game.world.prepare(home.at)
	me.spawn_at(game.open_spot(home.at + home.node.global_basis.z * 1.5, 0.5), 0.0)
	await frames(26)
	me.look_at_point(home.at)
	await frames(4)
	game.interact()
	check("tournee" in p.perks and m.reading.get("last", false), "la dernière lettre finit la tournée")
	check(is_equal_approx(p.stats().speed, 1.0 + m.SPEED), "elle donne des jambes (%.2f)" % p.stats().speed)
	game.close_menu()
	# The viaduct: its deck carries, up to the broken edge.
	var end: Vector3 = game.world.vistas[-1].at
	for v in game.world.vistas:
		if v.name == "Le pont qui s’arrête":
			end = v.at
	await game.world.prepare(end)
	me.spawn_at(end + Vector3.UP * 0.4, 0.0)
	await frames(70)
	check(me.global_position.y > end.y - 0.5, "le tablier du viaduc porte (%.1f pour %.1f)" % [me.global_position.y, end.y])
	var climbs: int = game.world.climb_walls.filter(func(w): return absf(w.center.z - 620.0) < 7.0 and w.center.x > -170.0 and w.center.x < 290.0).size()
	check(climbs > 12, "ses piles se grimpent (%d)" % climbs)
	ended = true


## The tracks: every hunt lays a trail one can follow on foot, read to the end, and that leads to the beast.
func pistes() -> void:
	var m = game.plus.find("pistes")
	var p = game.progress
	var me = game.player
	var nav = game.world.nav
	for q in p.QUESTS:
		game.start_quest(q)
		var b = game.target
		var who: String = game.species_name(int(q.species))
		await frames(3)
		check(not m.laid, "%s : rien n’est posé loin de la bête" % who)
		var road: PackedVector3Array = nav.route(game.ground(Vector2(35, 320)), b.global_position)
		var total := 0.0
		for i in road.size() - 1:
			total += road[i].distance_to(road[i + 1])
		var on: Array = m.along(road, total - 235.0)
		await game.world.prepare(on[0])
		me.spawn_at(game.open_spot(on[0], 0.6), 0.0)
		check(await until(func(): return m.laid, 3.0), "%s : la piste se pose" % who)
		await frames(12)
		check(m.traces.size() >= 3, "%s : %d traces" % [who, m.traces.size()])
		var had := {}
		for i in m.traces.size():
			var t: Dictionary = m.traces[i]
			had[t.kind] = true
			check(t.node.get_child_count() > 0, "%s, %s : la trace existe" % [who, t.kind])
			check(absf(t.at.y - game.world.terrain.height(t.at.x, t.at.z)) < 0.05 and nav.walkable(t.at), "%s, %s : au sol, à l’air libre" % [who, t.kind])
			check(nav.route(on[0], t.at).size() > 1, "%s, %s : on y va à pied" % [who, t.kind])
			await game.world.prepare(t.at)
			me.hp = me.max_hp
			me.spawn_at(game.open_spot(t.at - t.head * 1.9, 0.5, 6.0), 0.0)
			await frames(8)
			me.look_at_point(t.at + Vector3.UP * 0.6)
			await frames(4)
			if game.spotted:                   # it came to meet us: the track is over, the trace may still be read
				check(await until(func(): return m.way.is_empty() or not game.spotted, 1.0), "%s : le pollen retombe quand la bête est là" % who)
			check(game.prompt == "Lire la trace", "%s, %s : elle se lit (« %s », à %.1f m%s)" % [who, t.kind, game.prompt, me.global_position.distance_to(t.at), ", bête en vue" if game.spotted else ""])
			game.interact()
			check(await until(func(): return t.read, 2.5), "%s, %s : elle est lue" % [who, t.kind])
			check(not m.card.is_empty() and String(m.card.text).length() > 40, "%s, %s : elle apprend quelque chose" % [who, t.kind])
			if m.searching():
				check(not m.way.is_empty() and m.way.length > 4.0, "%s, %s : le pollen se lève" % [who, t.kind])
				var goal: Vector3 = m.traces[i + 1].at if i + 1 < m.traces.size() else b.global_position
				check(m.way.to.distance_to(goal) < 16.0, "%s, %s : il mène à la suite" % [who, t.kind])
		check(m.lore(b.key).size() == had.size(), "%s : %d secrets notés" % [who, had.size()])
		game.finish_hunt(false, "contrôle")
		await game.accept_results()
		await until(func(): return game.input_enabled and game.menu == "", 6.0)
		await frames(40)
		check(m.traces.is_empty() and m.way.is_empty(), "%s : tout s’efface après la chasse" % who)
	m.kept.lore["broussard"] = m.KINDS.duplicate()
	game.start_quest(p.QUESTS[0])
	var full := float(game.target.max_hp)
	await frames(40)
	check(is_equal_approx(game.target.max_hp, full * 0.9) and game.target.hp == game.target.max_hp, "une bête bien connue est plus faible (%d pour %d)" % [game.target.max_hp, full])
	var row: Array = m.tally()[0]
	check(row[1] >= 24 and row[2] == 28, "les secrets se comptent (%d sur %d)" % [row[1], row[2]])
	ended = true


func village() -> void:
	var p = game.progress
	var folk: Array = game.people()
	check(folk.size() >= 8, "huit habitants (%d)" % folk.size())
	for who in folk:
		var e: Dictionary = game.Village.errand_of(who.key)
		check(not e.is_empty(), "requête de " + who.key)
		game.talk(who.key)
		check(game.menu == "talk" and not paused, "conversation avec " + who.name)
		game.talk_next()
		game.talk_next()
		check(game.menu == "" and game.input_enabled, "conversation finie")
		check(game.errand_state(e) == "open", "requête acceptée : " + e.title)
	for e in game.Village.ERRANDS:
		for id in e.need.get("items", {}):
			p.add(id, int(e.need.items[id]))
		if e.need.has("slain"):
			p.slain["10"] = 50
	p.places_found.append("beffroi")
	p.vistas_found = ["a", "b", "c"]
	p.relics_found = ["1", "2", "3", "4", "5", "6"]
	for who in folk:
		var e: Dictionary = game.Village.errand_of(who.key)
		game.talk(who.key)
		game.talk_next()
		check(game.errand_state(e) == "done", "requête rendue : " + e.title)
	check(p.perks.size() == 4, "quatre avantages (%d)" % p.perks.size())
	p.relics_found = []
	p.add("miel_sauvage", 3)
	p.add("champignon_bleu", 3)
	game.open_menu("kitchen")
	check(game.dishes().size() == 6, "six plats")
	game.eat(game.dishes()[5])
	check(float(game.stats.damage) > 1.05, "le repas compte")
	game.open_menu("rest")
	game.rest(game.Village.HOURS[3])
	check(await until(func(): return game.input_enabled, 6.0), "réveil")
	check(absf(game.world.light.hour - 22.0) < 1.0, "il fait nuit (%s)" % game.world.light.clock_text())
	for key in game.SERVICES:
		var at = game.world.camp_points.get(key)
		check(at is Vector3, "service " + key)
		if at is Vector3:
			var found: Array = game.journey.services(at)
			check(found.any(func(s): return s.key == key), "service %s à portée" % key)
	for name in ["herbs", "library", "chest", "board", "map", "rack", "pause"]:
		game.open_menu(name)
		await frames(2)
		game.close_menu()
	check(true, "menus")
	ended = true


