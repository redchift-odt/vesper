extends SceneTree
## Follows the Berce-Colline without a window and says what does not hold:
## godot --headless --fixed-fps 60 --path outputs/VesperGodot -s res://friches/colosse_check.gd -- boucle|lierre|grappin|air|tete|dos|retour|haut shot
## boucle: the whole round, every foot against places, walls, roads and tall trees, feet still while they stand.
## lierre, grappin, air, tete: the four ways up. dos: one minute standing, running, jumping on the back.
## retour: same place after a reload. haut: bench, bell, plaque, reward. ("shot" keeps the player's save untouched.)

const Marche := preload("res://friches/plus/colosse/marche.gd")

var game
var it                                 # plus/colosse.gd
var me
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


func run() -> void:
	var part := OS.get_cmdline_user_args()[0]
	game = load("res://friches/friches.tscn").instantiate()
	root.add_child(game)
	check(await until(func(): return game.is_processing(), 90.0), "le jeu démarre")
	game.start_game()
	await frames(10)
	game.pending.clear()
	it = game.plus.find("colosse")
	if it == null:                     # not in the list of plus.gd: bring it in by hand
		it = load("res://friches/plus/colosse.gd").new()
		it.name = "colosse"
		it.key = "colosse"
		it.game = game
		it.process_mode = Node.PROCESS_MODE_PAUSABLE
		game.plus.add_child(it)
		it.setup()
		game.plus.list.append(it)
	me = game.player
	check(it.ready_, "le Berce-Colline est là")
	var t0 := Time.get_ticks_msec()
	await call(part)
	check(ended, "le contrôle va jusqu’au bout")
	print("COLOSSE %s %s : %d vérifications, %d fautes (%.0f s)" % [part, "PASS" if bad == 0 else "FAIL", good, bad, (Time.get_ticks_msec() - t0) * 0.001])
	quit(1 if bad else 0)


## At that hour of an even day (0) or an odd one (1), the hunter at a place of the resting body.
func set_clock(day: int, hour: float) -> void:
	game.progress.day = day
	game.world.light.set_hour(hour)
	it.kept.lag = 0.0
	it.place_from_clock()


func put(rest_at: Vector3, yaw_from_front := 0.0) -> void:
	var p: Vector3 = it.bones[0] * rest_at
	await game.world.prepare(p)
	me.spawn_at(p, it.march.heading(it.s) + yaw_from_front)
	me.state = "air"
	it.close = 0.0


# ---------------------------------------------------------------- the round

func boucle() -> void:
	var w = game.world
	var march = it.march
	var rects: Array = []
	var discs: Array = []
	for s in w.sites.list:
		for r in s.footprints:
			rects.append([r, s.key])
		if s.place.radius > 0.0:
			discs.append(Vector3(s.place.at.x, s.place.at.y, s.place.radius))
	for r in w.remains.footprints:
		rects.append([r, "vestige"])
	for r in w.ruins.footprints:
		rects.append([r, "ville"])
	var trees: Array = []
	for s in 32 * 32:
		w.stream.wilds.each(s, func(kind, x, z, size, _yaw, chance):
			if kind in w.flora.TALL:
				var t: Array = w.flora.tree_of(kind, chance)
				var h: float = w.flora.TREES[t[0]].height * size * t[1]
				if h > 13.0:
					trees.append(Vector3(x, h, z)))
	var plan: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://friches/atlas/plan.json"))
	var worst := {"lieu": INF, "coeur": INF, "route": INF, "arbre": INF}
	var on_place := 0
	var hard := 0
	var ball := CylinderShape3D.new()
	ball.radius = 3.7
	ball.height = 7.0
	var q3 := PhysicsShapeQueryParameters3D.new()
	q3.shape = ball
	q3.collision_mask = 1
	var trodden := 0
	for k in 4:
		for n in march.steps:
			var at: Vector3 = march.print_of(k, n)[0]
			var p := Vector2(at.x, at.z)
			check(absf(at.y - w.terrain.height(at.x, at.z)) < 1.3, "pied %d.%d à %.1f m du sol" % [k, n, at.y - w.terrain.height(at.x, at.z)])
			for r in rects:
				var q: Vector2 = p.clamp(r[0].position, r[0].end)
				var gap: float = q.distance_to(p) - 4.1
				if gap < -0.15:
					on_place += 1
					print("  pied %d.%d dans %s de %.2f m en %s" % [k, n, r[1], -gap, p])
				worst.lieu = minf(worst.lieu, gap)
			q3.transform = Transform3D(Basis(), Vector3(at.x, w.terrain.height(at.x, at.z) + 6.0, at.z))
			for hit in w.get_world_3d().direct_space_state.intersect_shape(q3, 4):
				if not hit.collider.has_meta("bone") and hit.collider != me and hit.collider.name != "GroundBody":
					hard += 1
					print("  pied %d.%d touche %s en %s" % [k, n, hit.collider.name, p])
			for d in discs:
				worst.coeur = minf(worst.coeur, p.distance_to(Vector2(d.x, d.y)) - d.z)
			for line in plan.roads:
				for i in line.size() - 1:
					var c := Geometry2D.get_closest_point_to_segment(p, Vector2(line[i][0], line[i][1]), Vector2(line[i + 1][0], line[i + 1][1]))
					worst.route = minf(worst.route, c.distance_to(p))
			for t: Vector3 in trees:
				var d := Vector2(t.x - p.x, t.z - p.y).length()
				worst.arbre = minf(worst.arbre, d)
				if d < 4.2:
					trodden += 1
	check(on_place == 0, "%d pas dans un lieu" % on_place)
	check(hard == 0, "%d pas dans un objet solide" % hard)
	check(trodden == 0, "%d pas sur un grand arbre" % trodden)
	check(worst.route > 4.0, "route bâtie à %.1f m d’un pied" % worst.route)
	print("  %d pas ; au plus près : mur %.2f m, cercle d’un lieu %.1f m, axe de route %.1f m, tronc %.1f m (%d grands arbres)" % [march.steps * 4, worst.lieu, worst.coeur, worst.route, worst.arbre, trees.size()])
	# Two days, half a second at a time: feet still on the ground, knees within reach, never faster than it should.
	var mood := {"bow": 0.0, "floor": 0.0, "look": Vector2.ZERO, "sleep": 0.0, "ears": 0.0, "sing": 0.0}
	var slip := 0.0
	var stretch := 0.0
	var fast := 0.0
	var low := INF
	var bend := INF
	var was: Array = []
	var was_n: Array = [0, 0, 0, 0]
	var way := 0.0
	var before: float = march.plan(0.0)[0]
	var t := 0.0
	while t < march.day * 2.0:
		var s: float = march.plan(t)[0]
		var step: float = fposmod(s - before + march.total * 0.5, march.total) - march.total * 0.5
		way += step
		fast = maxf(fast, absf(step) / 0.5)
		before = s
		var b: Array = march.pose(s, t, mood)
		var now: Array = []
		for k in 4:
			var beat: Vector2 = march.beat(k, s)
			var toe: Vector3 = b[Marche.FOOT + k] * Vector3(march.rest[Marche.FOOT + k].x, 0, march.rest[Marche.FOOT + k].z - Marche.TOE)
			now.append(toe)
			if was.size() and was_n[k] == int(beat.x) and beat.y < march.duty and step < 4.0:
				slip = maxf(slip, toe.distance_to(was[k]))
			was_n[k] = int(beat.x)
			var hip: Vector3 = b[Marche.THIGH + k] * march.rest[Marche.THIGH + k]
			var ankle: Vector3 = b[Marche.FOOT + k] * march.rest[Marche.FOOT + k]
			stretch = maxf(stretch, hip.distance_to(ankle) / (march.upper + march.lower))
		was = now
		var belly: Vector3 = b[0] * Vector3(0, 21.0, 0)
		low = minf(low, belly.y - w.terrain.height(belly.x, belly.z))
		bend = minf(bend, stretch)
		t += 0.5
	check(slip < 0.02, "un pied posé glisse de %.3f m" % slip)
	check(stretch < 1.075, "une patte s’étire à %.1f %%" % (stretch * 100.0))
	check(fast > 1.2 and fast < 2.5, "allure %.2f m/s" % fast)
	check(absf(way - march.total) < 3.0, "la ronde se referme (%.0f m sur %.0f)" % [way, march.total])
	check(low > 9.0, "ventre à %.1f m du sol" % low)
	print("  ronde de %.0f m en deux jours (%.0f s) : allure %.2f m/s au plus, glissement %.4f m, patte tendue à %.1f %%, ventre à %.1f m au moins" % [way, march.day * 2.0, fast, slip, stretch * 100.0, low])
	ended = true


# ---------------------------------------------------------------- the ways up

func aim(at: Vector3) -> void:
	var d: Vector3 = at - me.eye_point()
	me.yaw = atan2(-d.x, -d.z)
	me.pitch = atan2(d.y, Vector2(d.x, d.z).length())


## Out of the hour of a stop, the creature walking.
func lierre() -> void:
	for k in 4:
		if game.auto.has("patte") and int(game.auto.patte) != k:
			continue
		set_clock(0, 17.6)
		var side: float = signf(it.march.rest[Marche.THIGH + k].x)
		var foot: Vector3 = it.march.rest[Marche.FOOT + k]
		await put(Vector3(foot.x + side * 9.0, 2.0, foot.z), side * PI * 0.5)
		await frames(30)
		var went := false
		var worst := 0.0
		for i in 60 * 90:
			var t: Vector3 = it.ride.spot(it.ride.now, k, 2.0)
			if it.ride.leg < 0 and it.ride.on < 0:
				aim(Vector3(t.x, me.global_position.y + 1.6, t.z))
			me.sim_move = Vector2(0, 1)
			if it.ride.leg < 0 and it.ride.on < 0 and i % 90 == 60:
				me.sim_press("jump")
			await process_frame
			went = went or it.ride.leg == k
			if it.ride.on >= 0 and me.state == "ground" and me.is_on_floor():
				break
			if i % int(game.auto.get("trace", 600)) == 0:
				tell(i)
		me.sim_move = Vector2.ZERO
		check(went, "patte %d : le lierre se prend" % k)
		check(it.ride.on >= 0, "patte %d : on arrive sur le dos (%s, os %d, patte %d, u %.1f)" % [k, me.state, it.ride.on, it.ride.leg, it.ride.u])
		await frames(60)
		check(it.ride.on >= 0 and me.state == "ground", "patte %d : on tient debout là-haut (%s)" % [k, me.state])
	ended = true


## One line on the hunter, in the coordinates of the resting body.
func tell(i: int) -> void:
	print("    %d %s os %d patte %d u %.1f corps %s vitesse %s, à %.1f m du sol, crochet %s" % [i, me.state, it.ride.on, it.ride.leg, it.ride.u, (it.bones[0].affine_inverse() * me.global_position).snapped(Vector3.ONE * 0.1), me.velocity.snapped(Vector3.ONE * 0.1), me.global_position.y - game.world.terrain.height(me.global_position.x, me.global_position.z), me.hook.state])


func grappin() -> void:
	set_clock(0, 17.6)
	var ok := 0
	for side in [-1.0, 1.0]:
		await put(Vector3(side * 24.0, 2.0, 4.0), side * PI * 0.5)
		await frames(40)
		var best := Vector3.INF
		for p: Vector3 in it.mine:
			if p.distance_to(me.eye_point()) < 44.0 and (best == Vector3.INF or p.distance_to(me.eye_point()) < best.distance_to(me.eye_point())):
				best = p
		check(best != Vector3.INF, "une prise de grappin à portée")
		if best == Vector3.INF:
			continue
		var shot := false
		for i in 60 * 14:
			best = it.mine.reduce(func(a, b): return a if a.distance_to(me.eye_point()) < b.distance_to(me.eye_point()) else b)
			var above: bool = (it.bones[0].affine_inverse() * me.global_position).y > 33.0
			me.sim_move = Vector2(0, 1) if above and me.hook.state == "none" else Vector2.ZERO
			if me.hook.state == "none" and it.ride.on < 0:
				aim(it.bones[0] * Vector3(0, 38, 4) if above else best)
				if i % 20 == 10 and not above:
					me.sim_press("grapple")
			shot = shot or me.hook.state == "attached"
			if i % int(game.auto.get("trace", 600)) == 0:
				tell(i)
			await process_frame
			if it.ride.on == 0 and me.state == "ground":
				break
		me.sim_move = Vector2.ZERO
		check(shot, "le grappin accroche")
		check(it.ride.on == 0, "le grappin mène sur le dos (%s, os %d, à %s du corps)" % [me.state, it.ride.on, it.bones[0].affine_inverse() * me.global_position])
		ok += 1
	ended = true


func air() -> void:
	set_clock(0, 17.6)
	await put(Vector3(0, 9.0, 43.0), 0.0)
	me.sim_hold("jump", true)
	me.sim_press("jump")
	var top := 0.0
	var landed := false
	for i in 60 * 40:
		var rest: Vector3 = it.bones[0].affine_inverse() * me.global_position
		top = maxf(top, rest.y)
		if me.state != "glide" and i % 30 == 5 and it.ride.on < 0:
			me.sim_press("jump")
		aim(it.bones[0] * Vector3(0, rest.y + 1.0, 0) if rest.y > 41.0 else it.bones[0] * Vector3(0, rest.y, 200.0) if rest.z < 38.0 else it.bones[0] * Vector3(0, rest.y, 0.0))
		me.sim_move = Vector2(0, 1) if rest.y > 41.0 else Vector2.ZERO
		if rest.y > 38.0 and rest.z < 22.0:
			me.sim_hold("jump", false)
		await process_frame
		if it.ride.on == 0 and me.state == "ground":
			landed = true
			break
	me.sim_move = Vector2.ZERO
	me.sim_hold("jump", false)
	check(top > 40.0, "la colonne d’air monte au-dessus du dos (%.1f m)" % top)
	check(landed, "le planeur se pose sur le dos (%s, %s)" % [me.state, it.bones[0].affine_inverse() * me.global_position])
	ended = true


func tete() -> void:
	set_clock(0, 17.6)
	it.kept.climbed = true
	await put(Vector3(4.0, 2.0, -56.0), PI)
	check(await until(func(): return it.bow > 0.95, 30.0), "elle baisse la tête (%.2f, allure %.2f)" % [it.bow, it.speed])
	var chin: Vector3 = it.bones[Marche.HEAD] * Vector3(0, 41.0, -56.0)
	print("  menton à %.1f m du sol, chasseur à %.1f m" % [chin.y - game.world.terrain.height(chin.x, chin.z), chin.distance_to(me.global_position)])
	var offer: Array = it.prompts()
	check(offer.size() == 1 and offer[0][3].begins_with("Monter"), "on peut monter par la tête")
	if offer.size():
		var to: Vector3 = offer[0][0]
		me.spawn_at(Vector3(to.x, 0, to.z) + (me.global_position - to).slide(Vector3.UP).limit_length(3.0), 0.0)
		await frames(20)
		tell(-1)
		if game.auto.has("trace"):
			var over: Vector3 = it.bones[Marche.HEAD] * Vector3(0, 56.0, -53.0)
			var hit: Dictionary = me.ray(over, over + Vector3.DOWN * 16.0)
			print("  rayon ", over, " ", hit, " ", hit.collider.get_meta_list() if hit else "")
			print("  corps physique ", PhysicsServer3D.body_get_state(it.ride.rids[21], PhysicsServer3D.BODY_STATE_TRANSFORM), " os ", it.bones[21], " couche ", it.ride.solids[21].collision_layer, " formes ", PhysicsServer3D.body_get_shape_count(it.ride.rids[21]))
			for z in [-46.0, -50.0, -54.0, -58.0]:   # floor
				var q: Vector3 = it.bones[Marche.HEAD] * Vector3(0, 41.0, z)
				print("  tête z ", z, " à ", q.y, " sol ", game.world.terrain.height(q.x, q.z))
		it.mount()
		print("  museau à ", it.head_top(), " menton ", chin, " offre ", to)
		for i in 10:
			await frames(12)
			tell(i)
	check(await until(func(): return it.ride.on >= Marche.NECK and me.state == "ground", 4.0), "debout sur le museau (%s, os %d)" % [me.state, it.ride.on])
	check(await until(func(): return it.bow < 0.02, 30.0), "elle relève la tête")
	check(it.ride.on >= Marche.NECK, "on est resté dessus (%s, os %d)" % [me.state, it.ride.on])
	var reached := false
	for i in 60 * 40:
		aim(it.bones[0] * Vector3(0, 40.0, -8.0))
		me.sim_move = Vector2(0, 1)
		if i % 60 == 30:
			me.sim_press("jump")
		await process_frame
		if it.ride.on == 0 and (it.bones[0].affine_inverse() * me.global_position).z > -20.0:
			reached = true
			break
	me.sim_move = Vector2.ZERO
	check(reached, "la nuque mène au dos (%s, os %d, %s)" % [me.state, it.ride.on, it.bones[0].affine_inverse() * me.global_position])
	ended = true


# ---------------------------------------------------------------- up there

func rest_of() -> Vector3:
	return it.pictures[0].affine_inverse() * (me.camera.global_position - Vector3.UP * me.eye_now)


## Standing, running, jumping, gliding on a walking back: what the eye sees must not shiver nor drift.
func dos() -> void:
	set_clock(0, 17.6)
	await put(Vector3(2.0, 38.5, 10.0), 0.0)
	await frames(120)
	check(it.ride.on == 0 and me.state == "ground", "posé sur le dos (%s)" % me.state)
	var from := rest_of()
	var before := from
	var shiver := 0.0
	var world_from: Vector3 = me.global_position
	for i in 60 * 20:
		await process_frame
		var now := rest_of()
		shiver = maxf(shiver, (now - before).length())
		before = now
	var drift := Vector2(before.x - from.x, before.z - from.z).length()
	print("  20 s debout : dérive %.4f m, tremblement %.5f m par image, porté sur %.1f m" % [drift, shiver, world_from.distance_to(me.global_position)])
	check(drift < 0.03, "dérive de %.3f m debout" % drift)
	check(shiver < 0.012, "tremblement de %.4f m" % shiver)
	check(world_from.distance_to(me.global_position) > 15.0, "elle marche et nous porte")
	# Running back and forth along the spine.
	var fell := 0
	var jolt := 0.0
	var last_step := 0.0
	before = rest_of()
	for i in 60 * 20:
		var goal := Vector3(1.5, 40.0, 14.0 if (i / 300) % 2 == 0 else -12.0)
		aim(it.pictures[0] * goal)
		me.sim_move = Vector2(0, 1)
		if i == 0:
			me.sim_hold("sprint", true)
		await process_frame
		var now := rest_of()
		var step := Vector2(now.x - before.x, now.z - before.z).length()
		if i > 5:
			jolt = maxf(jolt, absf(step - last_step))
		last_step = step
		before = now
		if it.ride.on != 0:
			fell += 1
	me.sim_hold("sprint", false)
	print("  20 s de course : saccade %.3f m au plus, %d images hors du dos" % [jolt, fell])
	check(fell < 40, "la course quitte le dos (%d images)" % fell)
	me.sim_move = Vector2.ZERO
	await put(Vector3(2.0, 38.5, 10.0), 0.0)
	await frames(120)
	# Jumping on the spot: one lands where one took off.
	var worst := 0.0
	for n in 8:
		var at := rest_of()
		me.sim_press("jump")
		await frames(12)
		check(me.state == "air" or not me.is_on_floor(), "le saut décolle")
		await until(func(): return me.state == "ground" and me.is_on_floor(), 4.0)
		await frames(20)
		var back := rest_of()
		worst = maxf(worst, Vector2(back.x - at.x, back.z - at.z).length())
	print("  8 sauts sur place : %.3f m d’écart au plus" % worst)
	check(worst < 0.12, "le saut dérive de %.2f m" % worst)
	check(it.ride.on == 0, "toujours sur le dos")
	# Falling off is never the end.
	await put(Vector3(16.5, 40.0, 2.0), 0.0)
	me.velocity = Vector3.ZERO
	var hp: float = me.hp
	me.sim_move = Vector2.ZERO
	await until(func(): return me.state == "ground" and it.ride.on < 0, 12.0)
	check(me.state != "fainted" and me.hp > 0.0, "la chute n’est pas mortelle")
	print("  chute de 35 m : %.0f → %.0f points de vie, état %s" % [hp, me.hp, me.state])
	ended = true


func retour() -> void:
	for q in [[0, 16.7], [0, 23.0], [1, 3.0], [1, 9.5], [1, 14.4], [0, 19.5]]:
		set_clock(q[0], q[1])
		await put(Vector3(30, 1, 0))
		await frames(30)
		# Made late by the hunter, then left alone.
		it.hold_until.essai = it.clock + 5.0
		await frames(60 * 6)
		var hour: float = game.world.light.hour
		var here: float = it.s
		var lag: float = it.kept.lag
		var b: Array = it.bones.duplicate()
		var saved: Dictionary = it.kept.duplicate(true)
		var other = load("res://friches/plus/colosse.gd").new()
		other.key = "colosse_essai"
		other.game = game
		game.progress.plus["colosse_essai"] = saved
		game.plus.add_child(other)
		other.setup()
		var gap: float = absf(it.gap(here, other.s))
		check(gap < 0.05, "jour %d, %.1f h : retrouvé à %.3f m (retard %.2f m)" % [q[0], hour, gap, lag])
		print("  jour %d, %05.2f h : retard %.2f m, écart après rechargement %.4f m" % [q[0], hour, lag, gap])
		other.queue_free()
		game.progress.plus.erase("colosse_essai")
		await frames(3)
	ended = true


func haut() -> void:
	set_clock(0, 17.6)
	it.kept.clear()
	it.kept.lag = 0.0
	var shards: int = game.progress.shards
	await put(it.body.spots.bench + Vector3(-1.2, 1.5, 0))
	check(await until(func(): return it.kept.has("climbed"), 6.0), "première montée retenue")
	check(game.progress.shards == shards + it.REWARD, "récompense versée une fois")
	await frames(20)
	var texts: Array = it.prompts().map(func(o): return o[3])
	check(texts.size() == 3, "banc, cloche et plaque proposés : %s" % str(texts))
	it.sit()
	check(it.holds(), "le banc tient le regard")
	await frames(60 * 4)
	check(game.plus.view != null, "la caméra du banc")
	var last := Vector3.ZERO
	var shiver := 0.0
	for i in 300:
		await process_frame
		var now: Vector3 = it.pictures[0].affine_inverse() * it.seat.eye.global_position
		if i:
			shiver = maxf(shiver, now.distance_to(last))
		last = now
	check(shiver < 0.004, "le banc ne tremble pas (%.4f m)" % shiver)
	it.seat.rise()
	check(await until(func(): return not it.holds(), 4.0), "on se relève")
	await frames(30)
	check(it.ride.on == 0 and me.state == "ground", "debout à côté du banc (%s, %d)" % [me.state, it.ride.on])
	it.ring_bell()
	await frames(60 * 5)
	check(it.singing > 0.5 and it.kept.has("rung"), "elle répond à la cloche")
	it.read_plaque()
	check(game.menu == "relic" and paused, "la plaque se lit")
	await process_frame
	game.close_menu()
	# A shot: it stops and looks, nothing else.
	await put(Vector3(-40, 2, 0), -PI * 0.5)
	await frames(60)
	aim(it.bones[0] * Vector3(0, 30, 0))
	me.weapons.shots_fired += 1
	await frames(3)
	check(it.hold_until.has("shot"), "elle s’arrête quand on lui tire dessus")
	check(await until(func(): return it.speed < 0.01, 9.0), "arrêtée (%.2f m/s)" % it.speed)
	check(it.portrait().size() == 5, "elle se laisse photographier")
	ended = true
