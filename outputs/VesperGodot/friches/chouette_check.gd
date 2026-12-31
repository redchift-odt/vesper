extends "res://friches/beast_check.gd"
## Checks for the owl (plus/chouette.gd). Render with --position 9000,9000.
##   … -s res://friches/chouette_check.gd -- studio <dir> [names]     her attitudes, in a studio
##   … -- cout      milliseconds of the graphics card, near and far
##   … -- monde <dir> [names]      the real game: on a branch, a wall, against the sky, at night, on the fist, diving
## Without a window (--headless --fixed-fps 60), in the real game; each prints CHOUETTE PASS or FAIL:
##   … -- suit      perches, feet on them, follows a walk      … -- parle     tells of a page, keeps quiet in a wind race
##   … -- arbres <dir>     the trees of the game as plain files, for beast_chouette_perches.py (run both when a tree changes)
##   … -- chasse    circles, dives, drops one seed             … -- poing     comes to the fist, caress, sleep
class Wind extends "res://friches/plus/ajout.gd":
	var run := {"x": 1}

const Bird := preload("res://friches/plus/chouette/oiseau.gd")


func _initialize() -> void:
	args = OS.get_cmdline_user_args()
	match args[0] if args.size() > 0 else "suit":
		"studio": studio_shots.call_deferred()
		"monde": seen_in_the_world.call_deferred()
		"cout": cost.call_deferred()
		"arbres": trees_out.call_deferred()
		_: life.call_deferred()


## <tree>.bin: for the wood then the leaves, count of points, count of indices, points (3 floats), part of the wind, indices.
func trees_out() -> void:
	var flora = load("res://friches/flora.gd").new()
	for tree: String in flora.TREES:
		flora.meshes = {}
		flora.read_meshes(tree)
		var file := FileAccess.open(args[1].path_join(tree + ".bin"), FileAccess.WRITE)
		for part in ["_wood0", "_leaf0"]:
			var points := PackedVector3Array()
			var sway := PackedFloat32Array()
			var faces := PackedInt32Array()
			var mesh: Mesh = flora.meshes[tree + part]
			for i in mesh.get_surface_count():
				var a := mesh.surface_get_arrays(i)
				for f in a[Mesh.ARRAY_INDEX]:
					faces.append(f + points.size())
				points.append_array(a[Mesh.ARRAY_VERTEX])
				if a[Mesh.ARRAY_COLOR]:
					for c: Color in a[Mesh.ARRAY_COLOR]:
						sway.append(c.g)
				sway.resize(points.size())
			file.store_32(points.size())
			file.store_32(faces.size())
			file.store_buffer(points.to_byte_array())
			file.store_buffer(sway.to_byte_array())
			file.store_buffer(faces.to_byte_array())
	print("arbres : ", ", ".join(flora.TREES.keys()))
	if flora is Node:
		flora.free()
	quit()


## name: [camera (from the middle of the bird), field of view, what to do]
func studio_shots() -> void:
	var cam := studio()
	cam.fov = 26.0
	cam.near = 0.02
	var post := MeshInstance3D.new()
	var log := CylinderMesh.new()
	log.top_radius = 0.022
	log.bottom_radius = 0.026
	log.height = 1.6
	post.mesh = log
	var bark := StandardMaterial3D.new()
	bark.albedo_color = Color(0.21, 0.16, 0.12)
	bark.roughness = 0.95
	post.material_override = bark
	post.rotation.z = PI * 0.5
	post.position = Vector3(0, 2.0, 0)
	root.add_child(post)
	var b = Bird.new()
	root.add_child(b)
	var branch := {"at": Vector3(0, 2.023, 0), "up": Vector3.UP, "axis": Vector3.RIGHT, "radius": 0.023}
	b.stand(branch, 0.0)
	b.glance = Vector3(0, -0.05, -1)
	b.glance_left = 1e9
	b.blink_left = 1e9
	var mid := Vector3(0, 2.16, 0)
	var still := func(n: int) -> void:
		for i in n:
			b.tick(1.0 / 60.0)
	var fly := func(phase: float, effort: float, flare: float, lean: float) -> void:
		b.mode = b.FREE
		b.legs = flare
		b.spread = 1.0
		b.phase = phase
		b.effort = effort
		b.flare = flare
		b.lean = lean
		b.fan = lerpf(0.22, 0.52, flare)
		b.fluff = -0.5
		b.velocity = Vector3(0, 0, -6)
		b.global_transform = Transform3D(b.frame(0.0, lean, 0.0).scaled(Vector3.ONE * b.grown), mid)
		b.gaze = Vector3(0, -0.05, -1).normalized()
		b.show_joints()
	var shots_ := {
		"face": [Vector3(0.0, 0.05, -1.25), func() -> void: still.call(40)],
		"face_loin": [Vector3(0.5, 0.05, -1.25), func() -> void: still.call(40)],
		"dos_loin": [Vector3(-0.55, 0.25, 1.15), func() -> void: still.call(40)],
		"vol_loin": [Vector3(0.8, 0.2, -1.6), func() -> void: fly.call(0.27, 1.0, 0.0, 1.2)],
		"quart": [Vector3(0.85, 0.12, -0.95), func() -> void: still.call(40)],
		"profil": [Vector3(1.25, 0.05, 0.0), func() -> void: still.call(40)],
		"dos": [Vector3(-0.55, 0.25, 1.15), func() -> void: still.call(40)],
		"tete": [Vector3(0.10, 0.16, -0.62), func() -> void: still.call(40)],
		"nuque": [Vector3(-0.12, 0.20, 0.75), func() -> void: still.call(4)],
		"regard": [Vector3(-0.3, 0.15, 1.2), func() -> void:
			b.watch = mid + Vector3(-0.3, 0.15, 1.2)
			still.call(60)],
		"dort": [Vector3(0.45, 0.10, -1.15), func() -> void:
			b.watch = null
			b.gaze = Vector3.FORWARD
			b.drowse = 1.0
			still.call(120)],
		"plane": [Vector3(0.9, 0.75, -1.5), func() -> void:
			b.drowse = 0.0
			b.blink = 0.0
			fly.call(0.12, 0.0, 0.0, 1.38)],
		"dessous": [Vector3(0.25, -1.5, -0.7), func() -> void: fly.call(0.12, 0.0, 0.0, 1.38)],
		"dessus": [Vector3(0.1, 1.9, 0.5), func() -> void: fly.call(0.12, 0.0, 0.0, 1.38)],
		"haut": [Vector3(0.8, 0.2, -1.6), func() -> void: fly.call(0.0, 1.0, 0.0, 1.2)],
		"milieu": [Vector3(0.8, 0.2, -1.6), func() -> void: fly.call(0.27, 1.0, 0.0, 1.2)],
		"bas": [Vector3(0.8, 0.2, -1.6), func() -> void: fly.call(0.54, 1.0, 0.0, 1.2)],
		"remonte": [Vector3(0.8, 0.2, -1.6), func() -> void: fly.call(0.77, 1.0, 0.0, 1.2)],
		"freine": [Vector3(0.7, 0.0, -1.7), func() -> void: fly.call(0.2, 0.8, 1.0, 0.0)],
		"replie": [Vector3(1.0, 0.15, -1.0), func() -> void:
			b.stand(branch, 0.0)
			b.since = 0.3
			b.spread = 0.5
			b.fluff = 0.0
			b.show_joints()],
	}
	for name: String in shots_:
		if args.size() > 2 and not name in args.slice(2):
			continue
		(shots_[name][1] as Callable).call()
		cam.position = mid + shots_[name][0]
		cam.look_at(mid + (Vector3(0, 0.15, 0) if name in ["tete", "nuque"] else Vector3.ZERO))
		b.detail(1 if name.ends_with("_loin") else 0)
		await snap(args[1].path_join("chouette_%s.jpg" % name), 3)
	quit()


# ---------------------------------------------------------------- in the real game

var g                                  # friches.gd
var m                                  # plus/chouette.gd
var dear: Array = []                   # microseconds, frame by frame
var through := 0                       # frames where she went through a wall
var before := Vector3.INF


func frames(n: int) -> void:
	for i in n:
		await process_frame
		watch()


func until(test: Callable, seconds: float) -> bool:
	for i in int(seconds * 60.0):
		if test.call():
			return true
		await process_frame
		watch()
	return test.call()


func watch() -> void:
	if m == null or m.bird == null:
		return
	dear.append(m.took)
	var at: Vector3 = m.bird.global_position
	if m.bird.mode in [Bird.COURSE, Bird.FREE] and before.is_finite() and before.distance_to(at) < 2.0 and before.distance_to(at) > 0.001:
		var hit: Dictionary = g.world.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(before, at, 1))
		if not hit.is_empty() and at.distance_to(m.bird.perch.get("at", Vector3.INF)) > 0.6:
			through += 1
	before = at


func open_game() -> void:
	g = load("res://friches/friches.tscn").instantiate()
	root.add_child(g)
	await until(func(): return g.is_processing(), 60.0)
	var opening = g.plus.find("arrivee")                      # a new game begins in the air: not here
	if opening:
		opening.fresh = false
	g.start_game()
	await frames(20)
	g.pending.clear()
	m = g.plus.find("chouette")
	if m == null:
		m = g.module("res://friches/plus/chouette.gd")
		m.name = "chouette"
		m.key = "chouette"
		m.game = g
		m.process_mode = Node.PROCESS_MODE_PAUSABLE
		g.plus.add_child(m)
		m.setup()
		g.plus.list.append(m)
	await frames(3)


func stand_at(p: Vector3, yaw := 0.0) -> void:
	g.player.spawn_at(g.open_spot(p, 0.6), yaw)
	await frames(5)
	if g.world.has_method("prepare"):
		await g.world.prepare(g.here())


func life() -> void:
	await open_game()
	expect(m != null, "la chouette est la")
	await call(args[0] if args.size() > 0 else "suit")
	dear.sort()
	var mean := 0.0
	for x in dear:
		mean += x
	mean /= maxf(dear.size(), 1)
	print("  cout : moyenne %.0f us, mediane %.0f, 99 %% sous %.0f ; %d images ; a travers un mur %d fois" % [mean, dear[dear.size() / 2], dear[int(dear.size() * 0.99)], dear.size(), through])
	expect(mean < 300.0, "plus de 0,3 ms")
	expect(through <= dear.size() / 400, "traverse les murs")
	print("CHOUETTE %s %s" % ["PASS" if fails.is_empty() else "FAIL", args[0]])
	quit(0 if fails.is_empty() else 1)


const PLACES := {"place": Vector3(2, 0, 74), "viaduc": Vector3(0, 0, -60), "clairiere": Vector3(-330, 0, -180), "lande": Vector3(330, 0, -330), "refuge": Vector3(20, 0, 400)}


func suit() -> void:
	for name: String in PLACES:
		if args.size() > 1 and not name in args.slice(1):
			continue
		await stand_at(PLACES[name] if name != "refuge" else g.camp_point("board"), randf() * TAU)
		m.last = Vector3.INF
		await frames(2)
		m.sat = 0.0
		var t0: float = m.clock
		var ok := await until(func(): return m.beast != null or m.bird.mode == Bird.PERCH and m.bird.since > 1.0, 28.0)
		if m.beast != null:                                    # a roaming beast came by: her place is above it
			await frames(30)
			print("  %s : %s est passe, elle est en %s" % [name, m.beast.key if m.beast else "une bete", m.will])
			expect(m.beast == null or m.will in ["hunt", "dive", "seed"], "n'accompagne pas la chasse")
			continue
		var b = m.bird
		var far: float = m.eye.distance_to(b.global_position)
		var off: float = rad_to_deg(m.ahead.angle_to(b.global_position - m.eye))
		var gap: float = 0.0
		if ok:
			var soles: float = (b.global_position - b.perch.at).dot(Vector3.UP) - Bird.HIPS * b.grown
			gap = absf(soles)
			if b.perch.radius == 0.0:
				var hit: Dictionary = g.world.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(b.perch.at + Vector3.UP, b.perch.at - Vector3.UP, 1))
				gap += 9.0 if hit.is_empty() else hit.position.distance_to(b.perch.at)
		print("  %s : %s en %.1f s, a %.1f m, %.0f degres, %.1f m plus haut que l'oeil, %s, pieds a %.3f m" % [name, "perchee" if ok else "NON perchee", m.clock - t0, far, off, b.global_position.y - m.eye.y, "branche" if ok and b.perch.radius > 0.0 else "pierre", gap] + (" ; %d couronnes devant" % m.leaves_between(b.global_position, Vector3(b.perch.bough.x, b.perch.bough.y, b.perch.bough.z) if b.perch.has("bough") else Vector3.INF) if ok else " ; vues : %s" % str(m.found)))
		expect(ok, "ne se perche pas (%s)" % name)
		expect(not ok or far > 3.0 and far < 30.0, "perchee trop loin ou trop pres (%s, %.0f m)" % [name, far])
		expect(gap < 0.03, "pieds en l'air (%s, %.3f m)" % [name, gap])
	if args.size() > 1:
		return
	# a walk of a minute through the woods
	await stand_at(PLACES.clairiere, 0.4)
	var from: Vector3 = g.here()
	var farthest := 0.0
	var landed := [0]
	m.bird.landed.connect(func(): landed[0] += 1)
	var dir := Vector3(0.6, 0, -0.8)
	var sum := 0.0
	for i in 60 * 45:
		var p: Vector3 = g.here() + dir * 4.2 / 60.0
		if not g.world.walkable(p):
			dir = dir.rotated(Vector3.UP, 0.12)
			continue
		p.y = g.world.terrain.height(p.x, p.z)
		g.player.global_position = p
		g.player.rotation.y = lerp_angle(g.player.rotation.y, atan2(-dir.x, -dir.z), 0.05)
		await frames(1)
		var d: float = m.me.distance_to(m.bird.global_position)
		farthest = maxf(farthest, d)
		sum += d
	print("  promenade de %.0f m : au plus loin %.0f m, en moyenne %.0f m, posee %d fois" % [from.distance_to(g.here()), farthest, sum / (60 * 45), landed[0]])
	expect(farthest < 60.0, "perdue en route (%.0f m)" % farthest)
	expect(landed[0] >= 1, "ne se pose jamais en route")


func parle() -> void:
	var tried := 0
	var told := 0
	for r in g.world.relics:
		if String(r.id) in g.progress.relics_found or tried >= 3:
			continue
		var spot: Vector3 = g.open_spot(r.at + Vector3(18, 0, 6), 0.6)
		if spot.distance_to(r.at) < 9.0 or spot.distance_to(r.at) > 34.0 or g.journey.home_at(spot, 30.0) != "":
			continue
		tried += 1
		await stand_at(spot, 0.0)
		m.last = Vector3.INF
		await frames(5)
		m.quiet = 0.0
		m.told.clear()
		var ok := await until(func(): return m.will == "tell" and m.calls > 0, 24.0)
		var near: float = m.bird.global_position.distance_to(m.target.get("at", Vector3.ZERO))
		print("  %s : %s, appelle a %.1f m de ce qu'elle montre (%s), %s" % [r.id, "signale" if ok else "se tait", near, m.target.get("key", "rien"), "posee" if m.bird.mode == Bird.PERCH else "en vol"])
		if ok:
			told += 1
			expect(near < 17.0, "montre de trop loin")
			if m.target.kind == "relic":
				g.progress.relics_found.append(String(m.target.key).substr(1))
			elif m.target.kind == "vista":
				g.progress.vistas_found.append(String(m.target.key).substr(1))
			else:
				g.world.gather_nodes[m.target.index].ready = false
			expect(await until(func(): return m.will == "follow", 3.0), "ne voit pas que c'est trouve")
			expect(m.quiet > 30.0, "bavarde")
	expect(told >= 2, "ne signale presque rien (%d sur %d)" % [told, tried])
	# a wind race: high and silent
	await stand_at(PLACES.clairiere)
	var wind := Wind.new()
	wind.key = "vent"
	wind.game = g
	var real = g.plus.find("vent")
	if real:
		g.plus.list.erase(real)
	g.plus.list.append(wind)
	m.quiet = 0.0
	await frames(60 * 9)
	var low := INF
	var highest: float = -INF
	for i in 60 * 6:
		await frames(1)
		low = minf(low, m.bird.global_position.y - m.me.y)
		highest = maxf(highest, m.bird.global_position.y - m.me.y)
	print("  course de vent : %s, entre %.0f et %.0f m au-dessus" % [m.will, low, highest])
	expect(m.will == "race" and low > 12.0, "reste basse pendant la course")
	g.plus.list.erase(wind)
	wind.free()
	if real:
		g.plus.list.append(real)
	expect(await until(func(): return m.will == "follow", 3.0), "ne revient pas")


func chasse() -> void:
	g.open_menu("board")
	g.board_accept()
	await frames(20)
	var b = g.target
	expect(b != null, "une chasse")
	var p = g.player
	if args.has("pont"):                                       # the hard case: a deck between her and the beast
		b.global_position = b.grounded(Vector3(38, 0, 31))
	await stand_at(b.global_position + Vector3(12, 0, 0))
	b.notice()
	await until(func(): p.hp = p.max_hp; return m.will == "hunt", 6.0)
	expect(m.will in ["hunt", "dive"], "ne suit pas la chasse (%s)" % m.will)
	var low := INF
	var dived := false
	var dazed := 0
	var struck := 0
	var trace := []
	var t := 0.0
	var missed := 0
	var before := ""
	while t < 60.0 and not (dazed > 0 and b.distracted <= 0.0 and m.will == "hunt"):
		p.hp = p.max_hp
		await frames(1)
		t += 1.0 / 60.0
		if m.will == "dive":
			dived = true
		elif before == "dive" and dazed == 0:
			missed += 1
			trace.append("  RATE (%s)" % b.state)
		before = m.will
		if m.will == "dive" and m.harry < 0.0 and int(t * 60.0) % 30 == 0:
			var h: Vector3 = m.brow()
			var way: Vector3 = m.bird.global_position + m.bird.velocity * 0.75
			var hit: Dictionary = g.world.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(m.bird.global_position, h, 1))
			var hit2: Dictionary = g.world.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(m.bird.global_position, way, 1))
			for q in [hit, hit2]:
				if not q.is_empty():
					trace.append("      bute sur %s a %.1f m, normale %s, forme %s" % [(str(q.collider.get_path()).right(60) if q.collider else "un corps sans noeud en %s, haut de %.1f" % [q.position.snapped(Vector3.ONE * 0.1), q.position.y - g.world.terrain.height(q.position.x, q.position.z)]), q.position.distance_to(m.bird.global_position), q.normal.snapped(Vector3.ONE * 0.1), q.shape])
			trace.append("%.1f %s d %.1f m haut %+.1f vit %.1f bete %.1f" % [m.since, b.state, m.bird.global_position.distance_to(h), m.bird.global_position.y - h.y, m.bird.velocity.length(), b.rig.velocity.length()])
		if b.distracted > 0.0:
			dazed += 1
			struck += 1 if b.state == "attack" else 0
			low = minf(low, m.bird.global_position.distance_to(b.mouth()))
	print("  piqué apres %.0f s de combat, %d rate(s) : %d images de distraction, %d a attaquer, au plus pres %.1f m de la gueule" % [t, missed, dazed, struck, low])
	if missed:
		print("    ", "\n    ".join(trace))
	expect(dived and dazed > 90, "ne distrait pas la bete")
	expect(struck < dazed / 3, "la bete attaque quand meme")
	expect(m.dive_wait > 40.0, "recharge trop courte")
	var seeds := 0
	var healed := 0.0
	for n in 2:
		p.hp = p.max_hp * 0.2
		var got := await until(func():
			b.rest = 3.0                                       # one blow would kill him before the seed
			if p.hp <= 0.0 and not trace.has("mort"):
				trace.append("mort")
				print("  le chasseur est mort pendant l'attente")
			p.hp = minf(p.hp, p.max_hp * 0.2)
			return is_instance_valid(m.seed_node), 9.0)
		if got:
			seeds += 1
			var had: float = p.max_hp * 0.2
			p.hp = had
			for i in 80:                                       # it may fall straight on him
				await frames(1)
				if not is_instance_valid(m.seed_node):
					break
			if is_instance_valid(m.seed_node):
				p.hp = had
				p.global_position = m.seed_node.global_position
				await frames(4)
			healed = p.hp - had
		await frames(30)
	print("  graines : %d pour deux detresses, %.0f points rendus" % [seeds, healed])
	if seeds == 0:
		print("    bete %s a %.0f m, chouette %s, graine donnee %s, vie %.0f" % [b.state, b.global_position.distance_to(m.me), m.will, m.seed_used, p.hp])
	expect(seeds == 1, "une graine par chasse (%d)" % seeds)
	expect(healed > 30.0, "la graine ne soigne pas")


func press(code: int) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = code
	e.pressed = true
	m.input(e)


func poing() -> void:
	await stand_at(PLACES.clairiere)
	m.last = Vector3.INF
	await frames(60 * 6)
	press(KEY_B)
	expect(m.will == "call", "ne vient pas (%s)" % m.will)
	var t0: float = m.clock
	expect(await until(func(): return m.will == "fist" and m.arrive >= 1.0, 10.0), "n'arrive pas au poing")
	print("  au poing en %.1f s" % (m.clock - t0))
	await frames(40)
	var vm = g.player.vm
	expect(m.bird.get_parent() == m.arm and m.arm.visible, "pas dans la main")
	expect(vm.left == null or vm.left.skin.layers == 0, "deux mains gauches")
	press(KEY_B)
	await frames(80)
	expect(m.bird.bliss > 0.6 and m.bird.blink > 0.4, "la caresse ne lui fait rien (%.2f, %.2f)" % [m.bird.bliss, m.bird.blink])
	await frames(150)
	expect(int(m.kept.strokes) >= 1 and m.stroke < 0.0, "caresse sans fin")
	g.player.weapons.shots_fired += 1
	await frames(30)
	expect(m.will == "follow" and m.bird.get_parent() == m, "reste au poing quand on tire")
	await frames(60)
	expect(vm.left == null or vm.left.skin.layers == 2, "la main gauche ne revient pas")
	print("  repartie, a %.1f m, taille %.2f" % [m.bird.global_position.distance_to(m.eye), m.bird.grown])
	# day sleep
	await frames(60 * 12)
	g.world.light.running = false
	g.world.light.set_hour(13.0)
	expect(await until(func(): return m.will == "sleep" and m.bird.drowse > 0.9, 60.0), "ne s'endort pas le jour (%s, %.1f s immobile)" % [m.will, m.idle])
	print("  endormie : paupieres %.2f" % m.bird.blink)
	expect(m.bird.blink > 0.9, "dort les yeux ouverts")
	await stand_at(g.here() + Vector3(34, 0, 0))
	expect(await until(func(): return m.will == "follow", 3.0), "ne se reveille pas")


# ---------------------------------------------------------------- pictures of the real game

func seen_in_the_world() -> void:
	root.set_meta("quality", 2)
	await open_game()
	g.world.light.running = false
	g.hud.visible = false
	var want := args.slice(2)
	var wants := func(n: String) -> bool: return want.is_empty() or n in want
	var name := ""
	var shoot := func(n: String) -> void:
		await snap(args[1].path_join("monde_%s.jpg" % n), 2)
	# eye of the hunter turned to her
	var look := func(near := 0.0) -> void:
		var p = g.player
		var to: Vector3 = m.bird.global_position - g.cam.global_position
		p.rotation.y = atan2(-to.x, -to.z)
		if "pitch" in p:
			p.pitch = atan2(to.y, Vector2(to.x, to.z).length())
	var told_ := func(n: String) -> void:
		var q: Vector2 = g.cam.unproject_position(m.bird.global_position)
		print("  %s : sur l'image en %s, a %.1f m, niveau %d, visible %s, %s, %d couronnes" % [n, q.round(), m.eye.distance_to(m.bird.global_position), m.bird.shown, m.bird.is_visible_in_tree(), m.bird.mode, m.leaves_between(m.bird.global_position)])
	var perched := func(where: Vector3, hour: float, branch: bool) -> bool:
		g.world.light.set_hour(hour)
		await stand_at(where, randf() * TAU)
		for k in 90:
			await process_frame
		for i in 60 * 60:
			await process_frame
			if m.bird.mode == Bird.PERCH and m.bird.since > 1.5:
				if (m.bird.perch.radius > 0.0) == branch:
					return true
				m.sat = 0.0
		return false
	# close pictures use another eye, placed round the bird
	var lens := Camera3D.new()
	lens.near = 0.03
	g.add_child(lens)
	var close := func(n: String, off: Vector3, fov: float) -> void:
		var b = m.bird
		lens.fov = fov
		lens.global_position = b.global_position + Basis(Vector3.UP, b.heading) * off
		lens.look_at(b.global_position + Vector3.UP * 0.12)
		lens.make_current()
		b.detail(0)
		await shoot.call(n)
		g.cam.make_current()
	if wants.call("branche"):
		if await perched.call(PLACES.clairiere, 17.5, true):
			look.call()
			await frames(20)
			told_.call("branche")
			await shoot.call("branche_oeil")
			await close.call("branche_face", Vector3(0.5, 0.10, -1.5), 32.0)
			await close.call("branche_pieds", Vector3(-0.30, 0.02, -0.75), 26.0)
			await close.call("branche_dos", Vector3(0.8, 0.35, 1.5), 32.0)
	if wants.call("soleil"):                                   # white feathers in full sun, from the side it comes from
		for h in [8.0, 13.0, 17.5]:
			if await perched.call(PLACES.place, h, false):
				var sun: Vector3 = g.world.light.sun.global_basis.z
				m.bird.heading = atan2(-sun.x, -sun.z)
				await frames(4)
				await close.call("soleil_%02d" % int(h), Vector3(0.45, 0.25, -1.4), 32.0)
	if wants.call("contrejour"):
		if await perched.call(PLACES.lande, 18.6, true):
			var sun: Vector3 = -g.world.light.sun.global_basis.z if "sun" in g.world.light else Vector3.FORWARD
			var b = m.bird
			lens.fov = 28.0
			lens.global_position = b.global_position + Vector3(sun.x, 0, sun.z).normalized() * 1.9 + Vector3(0, 0.02, 0)
			lens.look_at(b.global_position + Vector3.UP * 0.12)
			lens.make_current()
			await shoot.call("contrejour")
			lens.make_current()
			b.stretch = 1.6
			b.since = 0.0
			await frames(10)
			await shoot.call("contrejour_ailes")
			g.cam.make_current()
	if wants.call("mur"):
		if await perched.call(PLACES.viaduc, 10.0, false):
			look.call()
			await frames(20)
			told_.call("mur")
			await shoot.call("mur_oeil")
			await close.call("mur_face", Vector3(-0.6, 0.10, -1.5), 32.0)
	if wants.call("nuit"):
		if await perched.call(PLACES.clairiere, 23.0, true):
			look.call()
			await frames(30)
			told_.call("nuit")
			await shoot.call("nuit_oeil")
			await close.call("nuit_face", Vector3(0.4, 0.05, -1.4), 32.0)
	if wants.call("vol"):
		g.world.light.set_hour(16.0)
		await stand_at(PLACES.place, 0.0)
		m.last = Vector3.INF
		for i in 9:
			for k in 11:
				await process_frame
			var b = m.bird
			lens.fov = 40.0
			lens.global_position = b.global_position + Basis(Vector3.UP, b.heading) * Vector3(1.3, 0.25, -2.0)
			lens.look_at(b.global_position)
			lens.make_current()
			await shoot.call("vol_%d" % i)
			g.cam.make_current()
	if wants.call("poing"):
		g.world.light.set_hour(16.5)
		await stand_at(PLACES.place + Vector3(3, 0, 2), 2.4)
		for i in 150:
			await process_frame
		press(KEY_B)
		for i in 16:
			for k in 5:
				await process_frame
			if m.will == "fist" and i < 13:
				await shoot.call("poing_%02d" % i)
		for i in 60:
			await process_frame
		await shoot.call("poing_pose")
		press(KEY_B)
		for i in 5:
			for k in 24:
				await process_frame
			await shoot.call("poing_caresse_%d" % i)
	if want.has("refuge"):
		await stand_at(PLACES.refuge, 0.0)
		m.last = Vector3.INF
		for i in 60 * 22:
			await process_frame
		var tries := {}
		for i in 400:
			m.look_once()
		print("  refuge : %s, %d ancres, %d vues, sol %.1f, moi %.1f, oiseau %s depuis %.0f s, volonte %s" % [m.me, g.world.anchors.size(), m.found.size(), g.world.terrain.height(m.me.x, m.me.z), m.me.y, m.bird.mode, m.bird.since, m.will])
		await shoot.call("refuge")
	if wants.call("chasse"):
		g.open_menu("board")
		g.board_accept()
		for i in 30:
			await process_frame
		var b = g.target
		await stand_at(b.global_position + Vector3(0, 0, 11), 0.0)
		b.notice()
		var n := 0
		for i in 60 * 40:
			g.player.hp = g.player.max_hp
			await process_frame
			if m.will == "dive" and m.harry >= 0.0 and i % 7 == 0:
				var head: Vector3 = m.brow()
				lens.fov = 58.0
				lens.global_position = head + (m.eye - head).normalized().rotated(Vector3.UP, 0.6) * 5.2 + Vector3.UP * 0.2
				lens.look_at(head.lerp(m.bird.global_position, 0.5))
				lens.make_current()
				await shoot.call("pique_%d" % n)
				g.cam.make_current()
				n += 1
			if n > 5:
				break
		g.player.hp = g.player.max_hp * 0.2
		for i in 500:
			await process_frame
			g.player.hp = minf(g.player.hp, g.player.max_hp * 0.2)
			if is_instance_valid(m.seed_node):
				break
		for i in 3:
			lens.fov = 60.0
			lens.global_position = m.eye
			lens.look_at(m.seed_node.global_position if is_instance_valid(m.seed_node) else m.bird.global_position)
			lens.make_current()
			await shoot.call("graine_%d" % i)
			g.cam.make_current()
			for k in 9:
				await process_frame
	quit()


## What she costs to draw: medians with and without her, near and far level (add to a solo slot).
func cost() -> void:
	var cam := studio()
	cam.fov = 40.0
	var b = Bird.new()
	root.add_child(b)
	b.stand({"at": Vector3(0, 2.0, 0), "up": Vector3.UP, "axis": Vector3.RIGHT, "radius": 0.02}, 0.0)
	var v := root.get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(v, true)
	for shot in [["au poing (0,6 m)", 0.6, 0], ["a 3 m", 3.0, 0], ["a 12 m", 12.0, 1]]:
		cam.position = Vector3(0.3, 2.2, -shot[1])
		cam.look_at(Vector3(0, 2.18, 0))
		b.detail(shot[2])
		var out := []
		for on in [false, true, false, true]:
			b.visible = on
			var list := []
			for i in 70:
				await process_frame
				if on:
					b.tick(1.0 / 60.0)
				if i > 12:
					list.append(RenderingServer.viewport_get_measured_render_time_gpu(v))
			list.sort()
			out.append(list[list.size() / 2])
		print("  %s : %.3f ms sans elle, %.3f avec ; soit +%.3f ms" % [shot[0], (out[0] + out[2]) * 0.5, (out[1] + out[3]) * 0.5, (out[1] + out[3] - out[0] - out[2]) * 0.5])
	quit()
