extends SceneTree
## Drives the real player inside the real valley (stage.gd) and measures him.
##   godot --headless --path outputs/VesperGodot -s res://friches/player_check.gd -- [move] [city] [fight [class ids]] [rules]
##   (add --fixed-fps 120 before -s to run faster than real time)
## Without argument every case runs. Prints one line per measure, then PLAYER PASS or FAIL.

const Stage := preload("res://friches/stage.gd")
const Player := preload("res://friches/player.gd")
const Classes := preload("res://friches/classes.gd")

var stage
var p
var failures: Array = []
var pad := Vector3.ZERO          # open test ground built above the city


## Stand-in for a large monster: a body with a weak head, no reaction.
class Dummy extends Node3D:
	var state := "combat"
	var species := {"id": 0, "parts": {"head": {"weak": true}, "body": {}, "legs": {}, "tail": {}}}
	var total := 0.0
	var by_kind := {}
	var weak_hits := 0
	var hits := 0
	var statuses := {}

	func hitboxes() -> Array:
		var g := global_position
		return [{"part": "body", "center": g + Vector3(0, 2.0, 0), "radius": 1.5}, {"part": "body", "center": g + Vector3(0, 2.0, 1.8), "radius": 1.4},
			{"part": "head", "center": g + Vector3(0, 2.6, -1.9), "radius": 0.75}, {"part": "legs", "center": g + Vector3(1.0, 0.7, -0.8), "radius": 0.5},
			{"part": "legs", "center": g + Vector3(-1.0, 0.7, -0.8), "radius": 0.5}, {"part": "tail", "center": g + Vector3(0, 1.8, 3.6), "radius": 0.6}]

	func take_hit(part: String, damage: float, _point: Vector3, info: Dictionary) -> Dictionary:
		var weak := part == "head"
		var d := damage * (float(info.get("weak_mult", 1.0)) if weak else 1.0)
		total += d
		hits += 1
		weak_hits += int(weak)
		by_kind[info.get("weapon", "?")] = by_kind.get(info.get("weapon", "?"), 0.0) + d
		return {"damage": roundi(d), "weak": weak, "broken": "", "severed": false}

	func apply_status(name: String, _strength: float, seconds: float) -> void:
		statuses[name] = seconds

	func focus_point() -> Vector3:
		return global_position + Vector3(0, 2.2, 0)


func _initialize() -> void:
	call_deferred("run")


func note(label: String, value, ok := true) -> void:
	print("%s %-34s %s" % ["  ok " if ok else "FAIL ", label, value])
	if not ok:
		failures.append(label)


func ticks(n: int) -> void:
	for i in n:
		await physics_frame


## Runs until `test` is true or `limit` seconds pass; returns the seconds spent.
func until(test: Callable, limit: float) -> float:
	var n := int(limit * 120.0)
	for i in n:
		await physics_frame
		if test.call():
			return i / 120.0
	return limit


func box(at: Vector3, size: Vector3, turn := Vector3.ZERO) -> StaticBody3D:
	var b := StaticBody3D.new()
	var c := CollisionShape3D.new()
	var s := BoxShape3D.new()
	s.size = size
	c.shape = s
	b.add_child(c)
	stage.add_child(b)
	b.global_transform = Transform3D(Basis.from_euler(turn), at)
	return b


func place(at: Vector3, yaw := 0.0) -> void:
	release()
	p.spawn_at(at, yaw)
	p.refill()
	await ticks(20)


func release() -> void:
	p.sim_move = Vector2.ZERO
	p.sim_held.clear()
	p.queued.clear()


func speed() -> float:
	return Vector2(p.velocity.x, p.velocity.z).length()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	set_meta("quality", 0)
	Engine.max_fps = 0
	stage = Stage.new()
	root.add_child(stage)
	p = Player.new()
	stage.player = p
	stage.add_child(p)
	p.setup(stage)
	# A clean slab far above the roofs, in the same physics space as the valley.
	pad = Vector3(0, 220, 0)
	box(pad + Vector3(0, -0.5, 0), Vector3(400, 1, 400))
	await ticks(5)
	if args.is_empty() or "move" in args:
		await moves()
	if args.is_empty() or "city" in args:
		await city()
	if args.is_empty() or "fight" in args:
		await fight(args)
	if args.is_empty() or "rules" in args:
		await rules()
	print("PLAYER PASS" if failures.is_empty() else "PLAYER FAIL %s" % ", ".join(failures))
	quit(0 if failures.is_empty() else 1)


# ---------------------------------------------------------------- movement

func moves() -> void:
	print("-- mouvements")
	await place(pad)
	# Run: time to 90 % of the run speed, sprint speed, stopping distance.
	p.sim_move = Vector2(0, 1)
	var t := await until(func(): return speed() > 5.5, 1.0)
	note("course : 0 -> 5,5 m/s", "%.2f s" % t, t < 0.22)
	await ticks(120)
	note("vitesse de sprint", "%.2f m/s" % speed(), speed() > 8.0)
	var from: Vector3 = p.global_position
	p.sim_move = Vector2.ZERO
	await until(func(): return speed() < 0.05, 1.0)
	note("distance d'arrêt", "%.2f m" % p.global_position.distance_to(from), p.global_position.distance_to(from) < 1.4)
	# Jumps: tap, held, double.
	var tap := await jump_height(0.03, false)
	var full := await jump_height(0.6, false)
	var twice := await jump_height(0.6, true)
	note("saut bref / tenu / double", "%.2f / %.2f / %.2f m" % [tap, full, twice], tap < full - 0.3 and full > 1.1 and twice > full + 0.7)
	# Ledge grace: walk off an edge, jump 80 ms later. The jump keeps its height.
	var ledge := box(pad + Vector3(40, 1.5, 0), Vector3(8, 3, 8))
	await place(pad + Vector3(40, 3.0, -2.0))
	p.sim_move = Vector2(0, 1)
	await until(func(): return not p.is_on_floor(), 2.0)
	await ticks(9)
	var y0: float = p.global_position.y
	p.air_jumps = 0
	p.sim_press("jump")
	p.sim_hold("jump", true)
	await ticks(40)
	note("tolérance de bord (75 ms)", "%.2f m gagnés" % (p.global_position.y - y0), p.global_position.y > y0 + 0.7)
	# Jump buffer: press 90 ms before landing.
	await place(pad + Vector3(60, 2.0, 0))
	p.air_jumps = 0
	await until(func(): return p.global_position.y - pad.y < 0.55, 2.0)
	p.air_jumps = 0
	p.sim_press("jump")
	p.sim_hold("jump", true)
	await until(func(): return p.velocity.y > 3.0, 0.4)
	note("mémoire de saut", "%.1f m/s" % p.velocity.y, p.velocity.y > 3.0)
	ledge.queue_free()
	# Dash.
	await place(pad)
	p.sim_move = Vector2(1, 0)
	await ticks(4)
	from = p.global_position
	p.sim_press("dash")
	await ticks(2)
	var hurt: bool = p.hurt(50.0, pad + Vector3(3, 0, 0), 1)
	note("esquive invulnérable", "coup ignoré", not hurt and p.hp == p.max_hp)
	await ticks(24)
	note("distance d'esquive", "%.2f m en 0,2 s" % p.global_position.distance_to(from), p.global_position.distance_to(from) > 3.4)
	p.sim_press("dash")
	await ticks(30)
	p.sim_press("dash")
	await ticks(4)
	note("charges d'esquive", "%d restante" % p.dash_charges, p.dash_charges == 0)
	t = await until(func(): return p.dash_charges == 2, 5.0)
	note("recharge des deux esquives", "%.1f s" % t, t < 3.5)
	# Slide on the flat, then down a slope.
	await place(pad)
	p.sim_move = Vector2(0, 1)
	await ticks(90)
	from = p.global_position
	p.sim_press("slide")
	p.sim_hold("slide", true)
	await ticks(6)
	var top := speed()
	await until(func(): return p.state != "slide", 4.0)
	note("glissade à plat", "%.1f m/s, %.1f m" % [top, p.global_position.distance_to(from)], top > 10.0 and p.global_position.distance_to(from) > 8.0)
	var ramp := box(pad + Vector3(-60, 6, 0), Vector3(12, 1, 60), Vector3(deg_to_rad(-20), 0, 0))
	await place(pad + Vector3(-60, 15.2, 22))
	p.sim_move = Vector2(0, 1)
	await ticks(60)
	p.sim_press("slide")
	p.sim_hold("slide", true)
	await ticks(110)
	note("glissade dans la pente (20°)", "%.1f m/s" % speed(), speed() > 14.0)
	ramp.queue_free()
	# Slide jump keeps its speed.
	await place(pad)
	p.sim_move = Vector2(0, 1)
	await ticks(90)
	p.sim_press("slide")
	p.sim_hold("slide", true)
	await ticks(14)
	var before := speed()
	p.sim_press("jump")
	await ticks(30)
	note("saut de glissade", "%.1f -> %.1f m/s" % [before, speed()], speed() > before - 0.6)
	await stairs()
	await walls()
	await hooks()


func jump_height(hold: float, twice: bool) -> float:
	await place(pad)
	var top := 0.0
	p.sim_press("jump")
	p.sim_hold("jump", true)
	for i in 150:
		await physics_frame
		if i == int(hold * 120.0):
			p.sim_hold("jump", false)
		if twice and i == 40:
			p.sim_press("jump")
		top = maxf(top, p.global_position.y - pad.y)
	return top


## Stairs and rubble at a run: no stop, no camera jolt.
func stairs() -> void:
	var made: Array = []
	for i in 16:
		made.append(box(pad + Vector3(20, 0.09 + i * 0.18, -6.0 - i * 0.32), Vector3(4, 0.18, 0.32)))
		made.append(box(pad + Vector3(20, 0.09 + i * 0.18 - 0.09 - i * 0.09, -6.0 - i * 0.32), Vector3(4, maxf(i * 0.18, 0.01), 0.32)))
	made.append(box(pad + Vector3(20, 1.44, -16.2), Vector3(4, 2.88, 10)))
	await place(pad + Vector3(20, 0, 0))
	var r := await traverse(210)
	note("escalier 18 x 32 cm montée", "%.1f m/s mini, secousse %.0f mm" % [r.slow, r.jolt * 1000.0], r.slow > 4.0 and r.jolt < 0.035 and p.global_position.y > pad.y + 2.6)
	await place(pad + Vector3(20, 2.88, -14.5), PI)
	r = await traverse(150)
	note("escalier descente", "%.1f m/s mini, secousse %.0f mm" % [r.slow, r.jolt * 1000.0], r.slow > 4.0 and r.jolt < 0.035)
	for b in made:
		b.queue_free()
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	made.clear()
	for i in 130:
		var s := rng.randf_range(0.25, 0.9)
		made.append(box(pad + Vector3(30 + rng.randf_range(-2.0, 2.0), rng.randf_range(-0.12, 0.10), -4.0 - rng.randf() * 16.0), Vector3(s, s * 0.5, s * 0.8), Vector3(rng.randf_range(-0.4, 0.4), rng.randf() * 3.0, rng.randf_range(-0.4, 0.4))))
	await place(pad + Vector3(30, 0, 0))
	r = await traverse(330)
	note("gravats", "%.1f m/s mini, secousse %.0f mm, %.1f m" % [r.slow, r.jolt * 1000.0, r.gone], r.slow > 2.0 and r.jolt < 0.05 and r.gone > 17.0)
	for b in made:
		b.queue_free()
	# Vault over a chest-high wall without a key.
	var low := box(pad + Vector3(10, 0.5, -8), Vector3(6, 1.0, 0.6))
	await place(pad + Vector3(10, 0, 0))
	r = await traverse(200)
	note("franchissement d'un muret de 1 m", "%.1f m parcourus" % r.gone, r.gone > 10.5)
	low.queue_free()
	var high := box(pad + Vector3(10, 1.5, -8), Vector3(6, 3.0, 6))
	await place(pad + Vector3(10, 0, -2))
	p.sim_move = Vector2(0, 1)
	await ticks(30)
	p.sim_press("jump")
	p.sim_hold("jump", true)
	var t := await until(func(): return p.is_on_floor() and p.global_position.y > pad.y + 2.9, 3.0)
	note("rétablissement à 3 m (un saut)", "%.2f s" % t, t < 1.6)
	high.queue_free()


## Runs forward and records the slowest speed and the worst jolt of the camera
## (difference between its height and a smooth curve).
func traverse(n: int) -> Dictionary:
	p.sim_move = Vector2(0, 1)
	await ticks(20)
	var from: Vector3 = p.global_position
	var slow := INF
	var trail := []
	var jolt := 0.0
	var ys: Array = []
	for i in n:
		await physics_frame
		slow = minf(slow, speed() if p.state != "mantle" else 9.0)
		ys.append(p.global_position.y + p.lift)
		if OS.has_environment("TRACE"):
			trail.append("%.0f/%.0f/%s" % [(p.global_position.y - pad.y) * 1000.0, p.lift * 1000.0, p.state.left(1)])
		if ys.size() > 4:
			var k := ys.size()
			jolt = maxf(jolt, absf(ys[k - 1] - 2.0 * ys[k - 3] + ys[k - 5]))
	if not trail.is_empty():
		print(" ".join(trail))
	return {"slow": slow, "jolt": jolt, "gone": Vector2(p.global_position.x - from.x, p.global_position.z - from.z).length()}


func walls() -> void:
	# Wall run along a facade, then jump off.
	var wall := box(pad + Vector3(-20.9, 5, -20), Vector3(1, 10, 60))
	await place(pad + Vector3(-19.7, 0, 0))
	p.sim_move = Vector2(0, 1)
	await ticks(80)
	p.sim_move = Vector2(-0.35, 1)
	p.sim_press("jump")
	p.sim_hold("jump", true)
	var t := await until(func(): return p.state == "wallrun", 1.2)
	var from: Vector3 = p.global_position
	await until(func(): return p.state != "wallrun", 3.0)
	note("course murale", "%.1f m, départ en %.2f s" % [p.global_position.distance_to(from), t], p.global_position.distance_to(from) > 7.0)
	wall.queue_free()
	# Ivy: 6 m up and over the top.
	var ivy := box(pad + Vector3(-40, 3, -5), Vector3(6, 6, 4))
	p.climb_rule = func(_q, _n): return true
	await place(pad + Vector3(-40, 0, 0))
	p.sim_move = Vector2(0, 1)
	t = await until(func(): return p.is_on_floor() and p.global_position.y > pad.y + 5.9, 6.0)
	note("lierre : 6 m puis rétablissement", "%.2f s" % t, t < 4.0)
	p.climb_rule = Callable()
	ivy.queue_free()
	# Corridor narrower than the shoulders on both sides: never wedged for good.
	var a := box(pad + Vector3(-80.55, 2, 0), Vector3(1, 6, 4), Vector3(0, 0, 0.35))
	var b := box(pad + Vector3(-79.45, 2, 0), Vector3(1, 6, 4), Vector3(0, 0, -0.35))
	await place(pad + Vector3(-80, 6.5, 0))
	await ticks(200)
	p.sim_move = Vector2(0, 1)
	for i in 6:
		p.sim_press("jump")
		await ticks(40)
	await ticks(60)
	note("coincé entre deux blocs", "dégagé de %.1f m" % Vector2(p.global_position.x + 80.0, p.global_position.z).length(), Vector2(p.global_position.x + 80.0, p.global_position.z).length() > 2.0)
	a.queue_free()
	b.queue_free()


func hooks() -> void:
	var anchor := pad + Vector3(0, 16, -26)
	p.extra_anchors = [anchor]
	await place(pad)
	p.look_at_point(anchor)
	p.sim_press("grapple")
	var t := await until(func(): return p.hook.state == "attached", 1.0)
	note("grappin : accroche", "%.2f s" % t, t < 0.4)
	var top := 0.0
	var high := 0.0
	for i in 400:
		await physics_frame
		top = maxf(top, p.velocity.length())
		high = maxf(high, p.global_position.y - pad.y)
		if p.hook.state == "none":
			break
	note("grappin : vitesse, hauteur", "%.1f m/s, %.1f m" % [top, high], top > 12.0 and high > 9.0)
	# Glider: opens in the air, lands softly.
	p.sim_hold("jump", true)
	p.sim_move = Vector2(0, 1)
	p.pitch = 0.0
	await until(func(): return p.state == "glide", 2.0)
	var from: Vector3 = p.global_position
	await ticks(120)
	var fall: float = from.y - p.global_position.y
	note("planeur", "%.1f m/s à plat, chute %.1f m/s" % [speed(), fall], p.state == "glide" and fall < 3.4 and speed() > 8.0)
	p.extra_anchors = []


# ---------------------------------------------------------------- the real valley

func city() -> void:
	print("-- vallée")
	var w = stage.world
	# Straight runs across the city in many directions: never stuck, never under the ground.
	var spots := [w.terrain.PLAZA, Vector2(0, 0), Vector2(-60, -40), Vector2(50, -70), Vector2(-40, 70), w.terrain.CAMP + Vector2(0, -20)]
	var stuck := 0
	var under := 0
	var jolt := 0.0
	var dist := 0.0
	var worst := ""
	for i in spots.size():
		for turn in 2:
			var c: Vector2 = spots[i]
			await place(Vector3(c.x, w.terrain.height(c.x, c.y) + 0.3, c.y), TAU * (i * 0.37 + turn * 0.5))
			p.sim_move = Vector2(0, 1)
			var last: Vector3 = p.global_position
			var still := 0
			for k in 300:
				await physics_frame
				if k % 60 == 59:
					if p.global_position.distance_to(last) < 0.6:
						# A hunter facing a wall turns and jumps.
						still += 1
						p.yaw += 1.1
						p.sim_press("jump")
						p.sim_hold("jump", true)
					else:
						dist += p.global_position.distance_to(last)
						still = 0
						p.sim_hold("jump", false)
					last = p.global_position
				if p.state != "swim" and p.global_position.y < w.terrain.height(p.global_position.x, p.global_position.z) - 0.5:
					under += 1
			if still >= 3:
				stuck += 1
				worst = str(p.global_position.snapped(Vector3.ONE * 0.1))
	note("12 traversées de la ville", "%.0f m, %d blocages %s" % [dist, stuck, worst], stuck == 0)
	note("jamais sous le sol", "%d pas" % under, under == 0)
	# Swimming.
	var lake: Vector2 = w.terrain.LAKE
	await place(Vector3(lake.x, w.terrain.WATER + 0.2, lake.y))
	await ticks(60)
	p.sim_move = Vector2(0, 1)
	await ticks(120)
	var depth: float = w.terrain.WATER - w.terrain.height(p.global_position.x, p.global_position.z)
	note("nage (fond à %.1f m)" % depth, "%s, %.1f m/s, yeux à %.2f m de l'eau" % [p.state, speed(), p.eye_point().y - w.terrain.WATER], p.state == "swim" and p.eye_point().y > w.terrain.WATER + 0.1)
	# Real anchors and ivy exist and answer.
	note("ancrages du monde", w.anchors.size(), w.anchors.size() > 10)
	var best := Vector3.INF
	for a in w.anchors:
		var g: float = w.terrain.height(a.x, a.z)
		if a.y - g > 6.0 and a.y - g < 20.0:
			for k in 8:
				var b := TAU * k / 8.0
				var q := Vector3(a.x + cos(b) * 14.0, 0, a.z + sin(b) * 14.0)
				q.y = w.terrain.height(q.x, q.z)
				if p._fits(q + Vector3.UP * 0.1) and p.ray(q + Vector3.UP * 1.6, a - (a - q).normalized() * 0.8).is_empty():
					best = a
					await place(q + Vector3.UP * 0.1)
					break
		if best != Vector3.INF:
			break
	p.look_at_point(best)
	await ticks(2)
	p.sim_press("grapple")
	await until(func(): return p.hook.state == "attached", 1.0)
	var y0: float = p.global_position.y
	var high := 0.0
	for i in 300:
		await physics_frame
		high = maxf(high, p.global_position.y - y0)
	note("grappin sur un vrai ancrage", "+%.1f m" % high, high > 4.0)


# ---------------------------------------------------------------- damage

func fight(args: PackedStringArray) -> void:
	print("-- dégâts")
	var picked := []
	for a in args:
		if a.is_valid_int():
			picked.append(int(a))
	for id in Classes.count():
		if picked.is_empty() or id in picked:
			await duel(id)


## Ten seconds of plain shooting, then twenty seconds with every technique, one shot out of
## three on the weak point and 30 % of the time lost to movement.
func duel(id: int) -> void:
	var dummy := Dummy.new()
	stage.add_child(dummy)
	stage.beasts.clear()
	stage.beasts.append(dummy)
	p.set_class(id)
	p.forced_invulnerable = true
	var range_m: float = [6.0, 13.0, 34.0, 20.0, 16.0, 26.0][id]
	dummy.global_position = pad + Vector3(100, 0, -20)
	var stand := dummy.global_position + Vector3(range_m * 0.8, 0, -range_m * 0.6)
	await place(stand)
	var ads: bool = id in [2, 3, 5]
	p.sim_hold("ads", ads)
	var gun := await shoot(dummy, 10.0, false)
	dummy.total = 0.0
	dummy.by_kind.clear()
	await place(stand)
	p.sim_hold("ads", ads)
	p.ultimate = 0.0
	var all := await shoot(dummy, 24.0, true)
	var name: String = Classes.CLASSES[id].name
	note("%s arme seule (corps)" % name, "%.0f /s" % gun, gun > 90.0)
	note("%s en jeu moyen" % name, "%.0f /s, ultime %.0f %%" % [all, p.ultimate], all > 145.0 and all < 265.0)
	var parts: Array = dummy.by_kind.keys()
	parts.sort_custom(func(a, b): return dummy.by_kind[a] > dummy.by_kind[b])
	print("       ", ", ".join(parts.map(func(k): return "%s %d" % [k, dummy.by_kind[k] / 24.0])))
	stage.beasts.clear()
	dummy.queue_free()
	p.forced_invulnerable = false
	release()
	await ticks(5)


func shoot(dummy, seconds: float, full: bool) -> float:
	var n := int(seconds * 120.0)
	var bow: bool = p.gun.mode == "bow"
	var home: Vector3 = p.global_position
	for i in n:
		# Average play: 0.7 s out of 2.4 s go to dodging, a third of the shots find the head.
		var busy: bool = full and fmod(i / 120.0, 2.4) > 1.7
		var head: bool = full and fmod(i / 120.0, 2.4) < 0.75
		var g: Vector3 = dummy.global_position
		var goal: Vector3 = g + (Vector3(0, 2.6, -1.9) if head else Vector3(0, 2.0, 0.2))
		if p.gun.mode == "flare":
			goal.y += 0.3
		if bow:
			goal.y += 0.12
		p.look_at_point(goal)
		p.recoil_pitch = 0.0
		p.recoil_yaw = 0.0
		if bow:
			p.sim_hold("fire", not busy and p.weapons.draw < 1.0)
		else:
			p.sim_hold("fire", not busy)
		if full:
			if i % 60 == 0:
				p.sim_press("ability_a")
			if i % 60 == 30:
				p.sim_press("ability_e")
			if p.ultimate >= 100.0 and i % 30 == 0:
				p.sim_press("ultimate")
			if busy and fmod(i, 288.0) == 210.0:
				p.sim_press("dash")
			# Keep the fighting distance.
			var away: Vector3 = home - p.global_position
			away.y = 0.0
			if away.length() > 1.5 and p.is_on_floor():
				p.global_position += away.normalized() * 0.06
		await physics_frame
	return dummy.total / seconds


# ---------------------------------------------------------------- rules of the contract

func rules() -> void:
	print("-- règles")
	for id in Classes.count():
		p.set_class(id)
		await place(pad)
		p.ammo = 0
		p.sim_press("reload")
		await ticks(2)
		var started: bool = p.reload_progress >= 0.0
		var t := await until(func(): return p.ammo == p.magazine, 4.0)
		await until(func(): return p.reload_progress < 0.0, 2.0)
		note("%s rechargement" % p.kit.name, "%.2f s, %d coups" % [t, p.ammo], started and p.ammo == p.magazine)
	p.set_class(0)
	await place(pad)
	note("dégâts reçus", "%.0f PV" % p.max_hp, p.hurt(60.0, pad + Vector3(0, 0, -3), 0) and is_equal_approx(p.hp, p.max_hp - 60.0))
	p.sim_press("parry")
	await ticks(3)
	p.hurt(100.0, pad + Vector3(0, 0, -3), 2)
	note("parade", "%.0f PV perdus sur 100" % (p.max_hp - 60.0 - p.hp), p.hp > p.max_hp - 80.0 and p.state != "down")
	await place(pad)
	p.hurt(10.0, pad + Vector3(0, 0, -3), 2)
	await until(func(): return p.state == "down", 2.0)
	var t := await until(func(): return p.state != "down", 3.0)
	note("renversé puis debout", "%.2f s au sol" % t, t > 0.5 and t < 1.3)
	# Quick items.
	await place(pad)
	p.hp = 50.0
	p.red_hp = 50.0
	p.sim_press("item1")
	await ticks(130)
	note("potion (touche 1)", "+%.0f PV" % (p.hp - 50.0), absf(p.hp - 140.0) < 2.0)
	p.cycle_quick(1)
	p.cycle_quick(1)
	note("molette", p.quick_item, p.quick_item == "bomb")
	var dummy := Dummy.new()
	stage.add_child(dummy)
	dummy.global_position = pad + Vector3(0, 0, -9)
	stage.beasts.append(dummy)
	p.look_at_point(dummy.global_position + Vector3.UP * 1.5)
	p.sim_press("item4")
	await ticks(200)
	note("bombe (touche 4)", "%.0f dégâts, reste %d" % [dummy.total, stage.bag.bomb], dummy.total > 80.0 and stage.bag.bomb == 2)
	# A prompt on screen keeps the ultimate for later.
	p.ultimate = 100.0
	stage.prompt = "Dépecer"
	p.sim_press("ultimate")
	await ticks(10)
	var kept: bool = p.ultimate >= 100.0
	stage.prompt = ""
	p.sim_press("ultimate")
	await ticks(10)
	note("invite puis ultime", "gardé, puis lancé", kept and p.ultimate < 50.0)
	await ticks(240)
	# Input switched off: nothing moves.
	await place(pad)
	stage.input_enabled = false
	var at: Vector3 = p.global_position
	p.sim_move = Vector2(0, 1)
	await ticks(60)
	note("entrées coupées", "%.2f m" % p.global_position.distance_to(at), p.global_position.distance_to(at) < 0.05)
	stage.input_enabled = true
	release()
	# Actions of the camp and of the carcasses.
	p.play_action("carve", 1.0)
	await ticks(10)
	var tied: bool = p.busy
	await ticks(130)
	note("dépeçage", "occupé 1 s", tied and not p.busy)
	# Talismans.
	stage.stats.magazine = 1.5
	stage.stats.max_hp = 110.0
	p.set_class(1)
	p.refill()
	note("talismans chargeur, PV", "%d coups, %.0f PV" % [p.magazine, p.max_hp], p.magazine == 57 and is_equal_approx(p.max_hp, 330.0))
	stage.stats.storm_coil = true
	stage.stats.lifesteal = 0.11
	dummy.total = 0.0
	dummy.by_kind.clear()
	p.hp = 100.0
	p.look_at_point(dummy.global_position + Vector3.UP * 2.0)
	p.sim_hold("fire", true)
	await ticks(120)
	release()
	note("Storm coil, Blood jade", "%.0f dégâts d'arc, +%.0f PV" % [dummy.by_kind.get("Storm coil", 0.0), p.hp - 100.0], dummy.by_kind.get("Storm coil", 0.0) > 100.0 and p.hp > 112.0)
	stage.stats.merge({"magazine": 1.0, "max_hp": 0.0, "storm_coil": false, "lifesteal": 0.0}, true)
	stage.beasts.clear()
	dummy.queue_free()
	# Fainting, then waking up at the camp.
	p.set_class(0)
	await place(pad)
	var told := [0]
	p.fainted.connect(func(): told[0] += 1)
	p.hurt(9999.0, pad, 1)
	await ticks(60)
	var down: bool = told[0] == 1 and p.state == "fainted" and not p.hurt(10.0, pad, 0)
	p.spawn_at(stage.camp_point("spawn"), 0.0)
	p.refill()
	await ticks(30)
	note("évanouissement et réveil", "signal %d, %.0f PV, %s" % [told[0], p.hp, p.state], down and p.hp == p.max_hp and p.state == "ground")
