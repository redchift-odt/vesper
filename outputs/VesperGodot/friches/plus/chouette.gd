extends "res://friches/plus/ajout.gd"
## Vêpre, the owl who goes along. She flies ahead, sits on what stands out, turns her head, joins the hunter
## again when the road goes on. She sees before he does: a page left somewhere, a lookout, a rare plant; one low
## call and a look are all she says. In a hunt she wheels over the beast, now and then throws herself at its eyes,
## and drops a seed that heals, once, when things go badly. Key B: she comes to the fist; B again: a caress.
##
## The bird herself (plumage, flight, landing) is in plus/chouette/oiseau.gd; the branches she may sit on were
## measured on the trees by outputs/Blender/friches/beast_chouette_perches.py.

const Bird := preload("res://friches/plus/chouette/oiseau.gd")
const Hand := preload("res://friches/arms_hand.gd")
const Model := preload("res://friches/beast_model.gd")
const PERCHES := "res://friches/models/beasts/chouette_perches.json"
const NAME := "Vêpre"
const HEAL := 45.0
const DIVE_FIRST := 14.0               # seconds of fight before she dares
const DIVE_EVERY := 52.0
const DIVE_LONG := 2.0                 # how long the beast forgets the hunter
const TELL_NEAR := 46.0                # she notices what lies this close
const TELL_REST := 55.0                # and keeps quiet that long afterwards
const RARE := ["crystal", "honey"]     # kinds of explore.gd worth a call

var bird
var will := "follow"                   # follow, tell, hunt, dive, seed, call, fist, sleep, race
var clock := 0.0
var since := 0.0                       # in this mood
var thought := 0.0
var light: Node
var branches := {}                     # tree -> perches of the model
var groves := {}                       # sector of wilds.gd -> [[tree, foot, size, yaw], ...]
var props := {}                        # sector -> tops of rocks, stumps, poles: where they stand
var jobs := {}                         # sector -> task under way
var city := {}                         # cell of 32 m -> trees of the city
var city_count := -1
var found: Array = []                  # perches seen since she last chose: [perch, score]
var me := Vector3.ZERO
var eye := Vector3.ZERO
var ahead := Vector3.FORWARD
var last := Vector3.INF
var pace := 0.0
var stroll := Vector3.ZERO             # where the hunter is heading
var idle := 0.0                        # how long he has not moved
var stray := 0.0                       # how long she has been left behind
var sat := 0.0                         # how long she will stay there
var watch_left := 0.0
var target := {}                       # what she tells: {key, at, name}
var told := {}                         # key -> clock
var quiet := 24.0
var calls := 0
var next_call := 0.0
var beast = null
var dive_wait := DIVE_FIRST
var fight := 0.0
var harry := -1.0
var turn := 0.0
var seed_used := false
var seed_node: Node3D
var seed_fall := 0.0
var seed_left := 0.0
var was_hunting := false
var word := 0.0                        # « hou » written near her
var hour := -1.0
var rays := 0
var spent := 0.0                       # microseconds, smoothed (checks)
var took := 0.0                        # microseconds, this frame
# the fist
var arm: Node3D                        # in the space of the weapon (viewmodel.gd)
var left_hand
var right_hand
var raised := 0.0
var wanted := false
var from_air := Transform3D()
var arrive := -1.0
var stroke := -1.0
var dressed := ""
var fired := -1
var glow: MeshInstance3D


func setup() -> void:
	kept.get_or_add("met", false)
	kept.get_or_add("strokes", 0)
	branches = JSON.parse_string(FileAccess.get_file_as_string(PERCHES))
	for tree in branches.keys():
		if branches[tree].is_empty():
			branches.erase(tree)
	bird = Bird.new()
	add_child(bird)
	bird.hide()
	bird.ceiling = func(p: Vector3) -> float: return maxf(game.world.terrain.height(p.x, p.z), game.world.terrain.WATER)
	bird.landed.connect(func() -> void: say("owl_land", bird.perch.at, -10.0))
	bird.left.connect(func() -> void: say("owl_wings", bird.global_position, -12.0))


func _exit_tree() -> void:
	for k in jobs:
		WorkerThreadPool.wait_for_task_completion(jobs[k][0])
	jobs.clear()
	if is_instance_valid(arm):
		arm.queue_free()


func say(sound: String, at: Vector3, db := 0.0) -> void:
	if not racing():
		game.sfx(sound, at, db)


func racing() -> bool:
	var winds = game.plus.find("vent") if game.plus else null
	return winds != null and not winds.run.is_empty()


func be(mood: String) -> void:
	if will == mood:
		return
	will = mood
	since = 0.0
	stray = 0.0
	if mood != "sleep":
		bird.drowse = 0.0


# ---------------------------------------------------------------- every frame

func update(delta: float) -> void:
	var p = game.player
	if p == null:
		return
	var t0 := Time.get_ticks_usec()
	clock += delta
	since += delta
	me = game.here()
	eye = game.cam.global_position
	ahead = -game.cam.global_basis.z
	if not last.is_finite() or last.distance_to(me) > 60.0:              # a journey, or the first step
		last = me
		meet()
	var step := (me - last) / maxf(delta, 1e-4)
	last = me
	pace = lerpf(pace, Vector2(step.x, step.z).length(), minf(delta * 3.0, 1.0))
	stroll = stroll.lerp(Vector3(step.x, 0, step.z).limit_length(12.0), minf(delta * 2.0, 1.0))
	idle = idle + delta if pace < 0.4 else 0.0
	bird.dark = game.world.light.night
	if hour >= 0.0 and absf(wrapf(game.world.light.hour - hour, -12.0, 12.0)) > 1.0 and idle > 0.5 and game.journey.home_at(me) != "":
		if will != "fist":                                                # the hunter has slept: so has she
			sit_near(9.0)
			be("sleep")
	hour = game.world.light.hour
	bird.space = game.world.get_world_3d().direct_space_state
	thought -= delta
	if thought <= 0.0:
		thought = 0.25
		think()
	act(delta)
	fists(delta)
	seeds(delta)
	bird.seen = will == "fist" or arrive >= 0.0 or eye.distance_to(bird.global_position) < 4.0 or on_screen()
	if arrive < 0.0 and will != "fist":
		var far := eye.distance_to(bird.global_position)
		var lens: Camera3D = get_viewport().get_camera_3d()
		var close := minf(far, lens.global_position.distance_to(bird.global_position)) if lens else far
		bird.detail(0 if close < (8.0 if bird.shown == 0 else 7.0) else 1)
		bird.grown = lerpf(bird.grown, Bird.SIZE * (1.0 + 0.40 * smoothstep(5.0, 16.0, far)), minf(delta * 2.5, 1.0))
	bird.tick(delta)
	word = maxf(word - delta, 0.0)
	took = Time.get_ticks_usec() - t0
	spent = lerpf(spent, took, 0.05)


## Whatever camera is looking: the hunter's, the photographer's.
func on_screen() -> bool:
	var c: Camera3D = get_viewport().get_camera_3d()
	if c == null:
		return true
	var at: Vector3 = bird.global_position
	return c.global_position.distance_to(at) < 4.0 or c.is_position_in_frustum(at) or absf((-c.global_basis.z).dot((at - c.global_position).normalized())) > 0.55


## She is there before he looks: on something close, or coming over the roofs.
func meet() -> void:
	found.clear()
	drop_fist()
	bird.show()
	be("follow")
	var a := randf() * TAU
	bird.global_position = me + Vector3(cos(a) * 26.0, 13.0, sin(a) * 26.0)
	bird.global_position.y = maxf(bird.global_position.y, bird.ceiling.call(bird.global_position) + 9.0)
	bird.mode = Bird.FREE
	bird.perch = {}
	bird.spread = 1.0
	bird.velocity = (me - bird.global_position).normalized() * 5.0
	bird.heading = atan2(-bird.velocity.x, -bird.velocity.z)
	bird.roam(me + Vector3.UP * 5.0)


# ---------------------------------------------------------------- what she wants, four times a second

func think() -> void:
	var winds := racing()
	if game.hunting and not was_hunting:
		seed_used = false
		dive_wait = DIVE_FIRST
	was_hunting = game.hunting
	learn_trees()
	look_for_perches()
	beast = foe()
	# told once, on the road, the first time she sits where he is looking
	if not kept.met and not game.hunting and beast == null and game.menu == "" and game.guide.walked > 320.0 and bird.mode == Bird.PERCH \
			and eye.distance_to(bird.global_position) < 24.0 and ahead.dot((bird.global_position - eye).normalized()) > 0.8:
		kept.met = true
		game.notify("Une chouette vous suit. Elle n’a pas dit pourquoi.", "warn")
	fight = fight + 0.25 if beast else 0.0
	if will == "fist" or will == "call":
		if beast or winds or fled():
			let_go()
		return
	if will in ["dive", "seed"]:
		return
	if winds:
		be("race")
		return
	if will == "race":
		be("follow")
	var p = game.player
	if beast:
		be("hunt")
		if not seed_used and game.hunting and p.hp > 0.0 and p.hp < p.max_hp * 0.30 and since > 0.4:
			seed_used = true
			be("seed")
		elif fight > dive_wait and beast.state == "combat" and beast.has_method("distract") and not beast.get("aloft"):
			be("dive")
			harry = -1.0
			fight = 0.0
			dive_wait = DIVE_EVERY
			say("owl_screech", bird.global_position, 0.0)
		return
	if will == "hunt":
		be("follow")
		sat = 0.0
	if will == "sleep":
		if me.distance_to(bird.global_position) > 26.0 or pace > 5.5 or bird.dark > 0.45:
			be("follow")
			bird.rouse = 0.0
			sat = 2.0
		return
	if will == "tell":
		telling()
		return
	# by day, when he stops for a while, she closes her eyes
	if idle > 16.0 and bird.dark < 0.35 and bird.mode == Bird.PERCH and me.distance_to(bird.global_position) < 24.0 and since > 12.0:
		be("sleep")
		return
	quiet -= 0.25
	if quiet <= 0.0 and not game.hunting and pace < 8.0 and game.player.state != "glide" and game.menu == "":
		quiet = 2.5
		target = secret()
		if not target.is_empty():
			told[target.key] = clock
			calls = 0
			next_call = 0.0
			be("tell")
			found.clear()


func fled() -> bool:
	var p = game.player
	var n: int = p.weapons.shots_fired if p.weapons else 0
	return fired >= 0 and n > fired or p.state in ["swim", "climb", "glide", "down", "fainted", "slide"] or pace > 7.5


## The great beast the hunter is fighting, if she can do something about it.
func foe():
	var best = null
	var near := 62.0
	for b in game.beasts:
		if is_instance_valid(b) and b.state in game.COMBAT_STATES and not game.is_small(b) and not b.get("duel"):
			var d: float = b.global_position.distance_to(me)
			if d < near:
				near = d
				best = b
	return best


## Something close that he has not found: a page, a lookout, a rare plant.
func secret() -> Dictionary:
	var best := {}
	var near := TELL_NEAR
	var done = game.progress
	for r in game.world.relics:
		if not String(r.id) in done.relics_found:
			var d := me.distance_to(r.at)
			if d < near and d > 6.0 and fresh("r" + String(r.id)):
				near = d
				best = {"key": "r" + String(r.id), "at": r.at, "kind": "relic"}
	for v in game.world.vistas:
		if not String(v.name) in done.vistas_found:
			var d := me.distance_to(v.at)
			if d < near and d > 9.0 and fresh("v" + String(v.name)):
				near = d
				best = {"key": "v" + String(v.name), "at": v.at, "kind": "vista"}
	if best.is_empty():
		near = 28.0
		for i in game.world.gather_nodes.size():
			var g: Dictionary = game.world.gather_nodes[i]
			if g.kind in RARE and g.get("ready", true) and absf(g.at.x - me.x) < near and absf(g.at.z - me.z) < near:
				var d := me.distance_to(g.at)
				if d < near and d > 6.0 and fresh("g%d" % i):
					near = d
					best = {"key": "g%d" % i, "at": g.at, "kind": "plant", "index": i}
	return best


func fresh(key: String) -> bool:
	return clock - float(told.get(key, -1e9)) > 420.0


func still_hidden() -> bool:
	match target.kind:
		"relic":
			return not target.key.substr(1) in game.progress.relics_found
		"vista":
			return not target.key.substr(1) in game.progress.vistas_found
	return game.world.gather_nodes[target.index].get("ready", true)


## She sits near it, calls low, looks at it, looks at him.
func telling() -> void:
	if not still_hidden():                                  # he has it: she shakes herself, pleased
		bird.watch = null
		bird.rouse = 0.0
		bird.hoot([0.25, 0.40, 0.55])
		say("owl_trill", bird.global_position, -4.0)
		quiet = TELL_REST
		be("follow")
		sat = 6.0
		return
	if since > 48.0 or me.distance_to(target.at) > 75.0:
		bird.watch = null
		quiet = TELL_REST
		be("follow")
		sat = 3.0
		return
	if bird.mode == Bird.PERCH and bird.global_position.distance_to(target.at) < 15.0 and since > 0.6:
		next_call -= 0.25
		var beat := fmod(since, 7.0)
		bird.watch = target.at + Vector3.UP * 0.4 if beat < 3.4 else eye
		if next_call <= 0.0 and calls < 4 and me.distance_to(target.at) > 5.0:
			calls += 1
			next_call = 7.5 + 2.0 * calls
			call_out()
	elif bird.mode != Bird.COURSE and bird.mode != Bird.LEAP:
		bird.watch = null
		if not take_perch(target.at, 13.0):
			bird.roam(target.at + Vector3(cos(clock * 0.8) * 3.2, 4.6, sin(clock * 0.8) * 3.2), 6.0)
			next_call -= 0.25
			if since > 4.0 and next_call <= 0.0 and calls < 3 and bird.global_position.distance_to(target.at) < 11.0:
				calls += 1
				next_call = 8.0
				call_out()


func call_out() -> void:
	bird.hoot()
	say("owl_hoot", bird.eye(), 0.0)
	word = 2.6


# ---------------------------------------------------------------- what she does, every frame

func act(delta: float) -> void:
	watch_left -= delta
	turn += delta
	match will:
		"follow":
			follow(delta)
		"tell":
			if bird.mode == Bird.FREE and found.is_empty():
				bird.goal = target.at + Vector3(cos(clock * 0.8) * 3.2, 4.6, sin(clock * 0.8) * 3.2)
		"sleep":
			bird.watch = null
			bird.alarm = 0.0
			bird.drowse = move_toward(bird.drowse, smoothstep(2.0, 7.0, since), delta * 0.5)
			if bird.mode == Bird.FREE and not take_perch(me, 20.0):
				bird.goal = me + Vector3(cos(turn * 0.5) * 7.0, 6.0, sin(turn * 0.5) * 7.0)
		"fist":
			if watch_left <= 0.0:
				watch_left = randf_range(1.2, 3.8)
				bird.watch = eye if randf() < 0.6 else null
				bird.tilt_goal = randf_range(-0.5, 0.5) if randf() < 0.35 else 0.0
		"race":
			bird.watch = me
			bird.roam(me + stroll * 1.1 + Vector3(cos(turn * 0.4) * 9.0, 24.0, sin(turn * 0.4) * 9.0), 19.0)
		"hunt":
			if beast and is_instance_valid(beast):
				var c: Vector3 = beast.focus_point()
				var wide := 9.0 + 2.0 * sin(turn * 0.31)
				bird.watch = c
				bird.roam(c + Vector3(cos(turn * 0.72) * wide, 7.5 + 1.5 * sin(turn * 0.9), sin(turn * 0.72) * wide), 10.5)
		"dive":
			dive(delta)
		"seed":
			var to := eye + Vector3(ahead.x, 0, ahead.z).normalized() * 1.7 + Vector3.UP * 1.5
			bird.watch = eye
			bird.roam(to, 17.0)
			if bird.global_position.distance_to(to) < 1.1 or since > 5.0:
				drop_seed()
				be("hunt")
		"call":
			var hand := eye + ahead * 1.2 - Vector3.UP * 0.25
			bird.watch = eye
			bird.roam(hand, 13.0)
			if bird.global_position.distance_to(eye) < 2.3 and since > 0.35:
				to_fist()
			elif since > 9.0:
				let_go()


func follow(delta: float) -> void:
	var at: Vector3 = bird.global_position
	var far := me.distance_to(at)
	bird.alarm = move_toward(bird.alarm, 0.0, delta)
	if bird.mode == Bird.PERCH:
		sat -= delta
		var behind := ahead.dot((at - eye).normalized()) < 0.25
		stray = stray + delta if far > 13.0 and behind or far > 26.0 else maxf(stray - delta, 0.0)
		if watch_left <= 0.0:
			look_about(far)
		var close := far < 2.4 and pace > 1.0
		if far > 34.0 or stray > 1.4 or sat < 0.0 or close:
			var hurried := pace > 5.4 or far > 34.0
			if hurried or not take_perch(INF_POINT, 0.0):
				if hurried or stray > 3.0 or close:
					bird.watch = null
					bird.roam(escort(), 9.0)
				elif sat < 0.0:
					sat = 3.0
	elif bird.mode == Bird.FREE:
		bird.watch = null
		bird.goal = escort()
		bird.cruise = clampf(7.0 + (far - 12.0) * 0.5, 7.0, 17.0) if game.player.state != "glide" else 19.0
		if pace < 4.6 and since > 0.8 and game.player.state != "glide":
			take_perch(INF_POINT, 0.0)


const INF_POINT := Vector3(INF, INF, INF)


## Ahead of him, a little aside, higher than the bushes.
func escort() -> Vector3:
	var way := stroll.normalized() if stroll.length() > 1.5 else Vector3(ahead.x, 0, ahead.z).normalized()
	var side := way.cross(Vector3.UP) * (4.0 + 3.0 * sin(turn * 0.37))
	return me + way * (8.0 + minf(pace, 8.0) * 0.7) + side + Vector3.UP * (4.4 + 1.3 * sin(turn * 0.6))


func look_about(far: float) -> void:
	watch_left = randf_range(1.2, 4.0)
	bird.watch = null
	for b in game.beasts:                                   # a great beast near: she grows thin and stares
		if is_instance_valid(b) and b.state != "dead" and not game.is_small(b) and b.global_position.distance_to(bird.global_position) < 85.0:
			bird.alarm = 1.0
			bird.watch = b.focus_point()
			watch_left = 2.5
			return
	var dice := randf()
	if dice < 0.42 and far < 26.0:
		bird.watch = eye
		bird.tilt_goal = randf_range(-0.5, 0.5) if randf() < 0.5 else 0.0
	elif dice < 0.55 and "fauna" in game and game.fauna:
		var list: Array = game.fauna.sitters(bird.global_position, 45.0)
		if not list.is_empty():
			bird.watch = list.pick_random()[2]
	elif dice > 0.94:
		bird.rouse = 0.0


## Between the eyes of the beast.
func brow() -> Vector3:
	var at := Vector3.ZERO
	var eyes: Array = beast.model.info.eyes
	for e in eyes:
		at += beast.rig.at(e.bone, Model.vec(e.at))
	return at / eyes.size()


## She throws herself at its face, beats her wings there for two seconds, then climbs away.
func dive(delta: float) -> void:
	if beast == null or not is_instance_valid(beast) or beast.state in ["dead", "topple", "sleep", "flee"] or since > 9.0:
		if harry < 0.0:                                       # missed it: another try soon
			dive_wait = 9.0
		be("hunt")
		return
	var head := brow()
	var front := (eye - head) * Vector3(1, 0, 1)
	front = front.normalized() if front.length() > 1.0 else Vector3(-ahead.x, 0, -ahead.z).normalized()
	bird.watch = head
	if harry < 0.0:
		var to: Vector3 = head + front * 1.0 + Vector3.UP * 0.4 + beast.rig.velocity * 0.22
		var behind: bool = (bird.global_position - head).dot(front) < -0.4                 # over its back first, never through it
		bird.roam(to + (Vector3.UP * 2.4 if behind else Vector3.ZERO), 21.0)
		if not behind and bird.global_position.distance_to(to) < 2.0 and beast.distract(DIVE_LONG):      # in the middle of a blow it does not see her: she tries again
			harry = 0.0
			say("owl_screech", head, 2.0)
			word = 0.0
		return
	harry += delta
	var a := turn * 5.2
	bird.roam(head + front * (1.45 + 0.35 * sin(a * 0.7)) + front.cross(Vector3.UP) * 1.15 * sin(a) + Vector3.UP * (0.45 + 0.35 * sin(a * 1.7)), 7.0)      # in front of its eyes, where the hunter sees her
	bird.effort = 1.0
	bird.flare = move_toward(bird.flare, 0.7, delta * 6.0)
	bird.legs = 0.7
	beast.lure = bird.global_position
	if harry > DIVE_LONG:
		be("hunt")


# ---------------------------------------------------------------- the seed

func drop_seed() -> void:
	if is_instance_valid(seed_node):
		seed_node.queue_free()
	seed_node = Node3D.new()
	var kernel := MeshInstance3D.new()
	var ball := SphereMesh.new()
	ball.radius = 0.035
	ball.height = 0.10
	ball.radial_segments = 12
	ball.rings = 6
	kernel.mesh = ball
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.55, 0.72, 0.28)
	m.emission_enabled = true
	m.emission = Color(0.55, 0.95, 0.35)
	m.emission_energy_multiplier = 1.6
	m.roughness = 0.35
	kernel.material_override = m
	kernel.rotation.z = 0.5
	seed_node.add_child(kernel)
	var halo := MeshInstance3D.new()
	halo.mesh = game.world.fx.dot_mesh(1.0)
	var soft: StandardMaterial3D = halo.mesh.material.duplicate()
	soft.albedo_color = Color(0.55, 1.0, 0.40)
	soft.vertex_color_use_as_albedo = false
	soft.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	soft.disable_fog = true
	halo.material_override = soft
	halo.scale = Vector3.ONE * 0.55
	halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	halo.layers = 4                                        # as in beast_fx.gd: marks of shots do not print on it
	seed_node.add_child(halo)
	add_child(seed_node)
	seed_node.global_position = bird.global_position + Vector3.DOWN * 0.15
	seed_fall = 0.0
	seed_left = 25.0
	say("owl_seed", seed_node.global_position, 0.0)
	game.notify("%s a laissé tomber une graine" % NAME, "good")


func seeds(delta: float) -> void:
	if not is_instance_valid(seed_node):
		return
	seed_left -= delta
	var at := seed_node.global_position
	var low: float = maxf(game.world.terrain.height(at.x, at.z), me.y - 0.4 if Vector2(at.x - me.x, at.z - me.z).length() < 3.0 else -INF) + 0.35
	if at.y > low + 0.01:
		seed_fall = minf(seed_fall + 7.0 * delta, 5.0)
		at.y = maxf(at.y - seed_fall * delta, low)
		seed_node.global_position = at
	seed_node.rotation.y += delta * 1.6
	var p = game.player
	if Vector2(at.x - me.x, at.z - me.z).length() < 1.35 and absf(at.y - me.y) < 2.6 and p.hp > 0.0:
		p.hp = minf(p.max_hp, p.hp + maxf(HEAL, p.max_hp * 0.22))
		say("gather", at, 0.0)
		game.notify("Une graine de %s : la douleur recule" % NAME, "good")
		seed_node.queue_free()
		seed_node = null
	elif seed_left <= 0.0:
		seed_node.queue_free()
		seed_node = null


# ---------------------------------------------------------------- where she can sit

## Trees of the sectors around, listed on another thread the first time.
func learn_trees() -> void:
	var wilds = game.world.stream.wilds
	for k in jobs.keys():
		if WorkerThreadPool.is_task_completed(jobs[k][0]):
			WorkerThreadPool.wait_for_task_completion(jobs[k][0])
			groves[k] = jobs[k][1]
			props[k] = jobs[k][2]
			jobs.erase(k)
	if groves.size() > 60:
		groves.clear()
		props.clear()
	for x in [-20.0, 20.0]:
		for z in [-20.0, 20.0]:
			var i := clampi(int((me.x + x + wilds.HALF) / wilds.SECTOR), 0, wilds.ACROSS - 1)
			var j := clampi(int((me.z + z + wilds.HALF) / wilds.SECTOR), 0, wilds.ACROSS - 1)
			var k: int = j * wilds.ACROSS + i
			if groves.has(k) or jobs.has(k):
				continue
			var out := []
			var low := []
			jobs[k] = [WorkerThreadPool.add_task(func() -> void:
				wilds.each(k, func(kind: String, x_: float, z_: float, size: float, yaw: float, chance: float) -> void:
					if kind in wilds.flora.TALL:
						var t: Array = wilds.flora.tree_of(kind, chance)
						var s: float = size * t[1]
						out.append([t[0], Vector3(x_, wilds.terrain.height(x_, z_) - 0.12 - 0.12 * s, z_), s, yaw])
					elif kind.begins_with("rock") or kind in ["pole0", "stump0", "stub0", "log0"]:
						low.append(Vector3(x_, wilds.terrain.height(x_, z_), z_))), false, "chouette"), out, low]
	var flora = game.world.flora
	if flora.standing.size() != city_count:
		city_count = flora.standing.size()
		city.clear()
		for t in flora.standing:
			city.get_or_add(Vector2i(floori(t[1].x / 32.0), floori(t[1].z / 32.0)), []).append(t)


## Looks at a few holds each time: a tree near where she would like to be, or whatever stands in the hunter's view.
func look_for_perches() -> void:
	for i in 7 if bird.mode == Bird.FREE and will in ["follow", "tell", "sleep"] else 1:
		look_once()


func look_once() -> void:
	if will in ["hunt", "dive", "seed", "race", "fist", "call"]:
		found.clear()
		return
	for i in range(found.size() - 1, -1, -1):              # what was seen a while ago no longer counts
		found[i][2] -= 0.25 if bird.mode != Bird.FREE else 0.09
		if found[i][2] <= 0.0:
			found.remove_at(i)
	if found.size() >= 7 or bird.mode == Bird.PERCH and sat > 4.0 and stray < 0.2 and will == "follow" and found.size() > 2:
		return
	var round_: Vector3 = target.at if will == "tell" else me + (stroll * 1.2 if pace > 2.0 else Vector3.ZERO)
	# ---- a branch
	var trees: Array = []
	for list in groves.values():
		trees.append_array(list)
	for x in [-16.0, 16.0]:
		for z in [-16.0, 16.0]:
			trees.append_array(city.get(Vector2i(floori((round_.x + x) / 32.0), floori((round_.z + z) / 32.0)), []))
	for i in mini(trees.size(), 14):
		var t: Array = trees.pick_random()
		var d := Vector2(t[1].x - round_.x, t[1].z - round_.z).length()
		if d < (2.0 if will == "tell" else 5.0) or d > (14.0 if will == "tell" else 24.0) or not branches.has(t[0]):
			continue
		var b: Array = branches[t[0]].pick_random()
		if will == "follow" and bird.since < 14.0 and ahead.dot((t[1] + Vector3.UP * 5.0 - eye).normalized()) < 0.45:
			continue
		var turned := Basis(Vector3.UP, t[3])
		var at: Vector3 = t[1] + turned * Vector3(b[0], b[1], b[2]) * t[2]
		var to := turned.inverse() * (eye - at)
		var side := posmod(roundi(atan2(to.z, to.x) / TAU * 12.0), 12)
		if not int(b[8]) & (1 << side):                     # leaves in between
			continue
		var bend: float = 0.02 * game.world.flora.TREES[t[0]].height * b[7]
		offer({"at": at, "up": Vector3.UP, "axis": (turned * Vector3(b[3], b[4], b[5])).normalized(), "radius": b[6] * t[2], "bough": Vector4(t[1].x, t[1].y, t[1].z, bend)}, 3.1)
		break
	# ---- nothing stands out here: the bare ground will do
	if bird.mode == Bird.FREE and bird.since > 14.0 and will == "follow" and found.is_empty():
		var p := eye + Vector3(ahead.x, 0, ahead.z).normalized().rotated(Vector3.UP, randf_range(-0.6, 0.6) * (1.0 + 0.5 * (bird.since - 14.0))) * randf_range(5.0, 11.0)
		p.y = game.world.terrain.height(p.x, p.z)
		var n := Vector3(game.world.terrain.height(p.x - 0.3, p.z) - game.world.terrain.height(p.x + 0.3, p.z), 0.6, game.world.terrain.height(p.x, p.z - 0.3) - game.world.terrain.height(p.x, p.z + 0.3)).normalized()
		if n.y > 0.9 and p.y > game.world.terrain.WATER + 0.3 and game.world.walkable(p):
			offer({"at": p, "up": n, "axis": Vector3.ZERO, "radius": 0.0}, 0.2)
			return
	# ---- the top of a wall, a post, a rock, a car
	var space: PhysicsDirectSpaceState3D = bird.space
	var over := Vector3.INF                                  # something stands there: how high does it go?
	var rise := 9.0
	rays += 1
	match rays % 3:
		0:
			var way := Vector3(ahead.x, 0, ahead.z).normalized().rotated(Vector3.UP, randfn(0.0, minf(0.42 + 0.06 * bird.since, 1.6) if bird.mode == Bird.FREE else 0.42))
			if will == "tell":
				way = ((target.at as Vector3) + Vector3(randf_range(-6, 6), randf_range(0.6, 2.0), randf_range(-6, 6)) - eye).normalized()
			else:
				way = (way + Vector3.UP * randf_range(-0.10, 0.22)).normalized()
			var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(eye, eye + way * (TELL_NEAR + 4.0 if will == "tell" else 25.0), 1))
			if hit.is_empty() or hit.normal.y > 0.85 and hit.position.y < game.world.terrain.height(hit.position.x, hit.position.z) + 0.7:
				return
			over = hit.position + Vector3(way.x, 0, way.z).normalized() * 0.12
			rise = 11.0
		1:                                                  # what a hook can hold: lamps, masts, parapets, roof edges
			for i in mini(game.world.anchors.size(), 8):
				var p: Vector3 = game.world.anchors.pick_random()
				if p.distance_to(round_) < (13.0 if will == "tell" else 24.0) and (will == "tell" or ahead.dot((p - eye).normalized()) > 0.3 or bird.since > 12.0):
					over = p
					rise = 1.6
					break
		2:                                                  # a rock, a stump, a dead trunk
			for list in props.values():
				for i in mini(list.size(), 5):
					var p: Vector3 = list.pick_random()
					if over == Vector3.INF and p.distance_to(round_) < (13.0 if will == "tell" else 21.0) and p.distance_to(eye) > 4.0:
						over = p
	if over == Vector3.INF:
		return
	var top := space.intersect_ray(PhysicsRayQueryParameters3D.create(over + Vector3.UP * rise, over - Vector3.UP * (0.4 if rise > 2.0 else 1.8), 1))
	if top.is_empty() or top.normal.y < 0.70:
		return
	var at_top: Vector3 = top.position
	var above: float = at_top.y - game.world.terrain.height(at_top.x, at_top.z)
	if above < 0.60 or above > 13.0:
		return
	for t: Vector3 in game.world.flora.trees:                 # the end of a trunk's collider is inside the tree
		if Vector2(t.x - at_top.x, t.y - at_top.z).length() < t.z + 0.3:
			return
	if not space.intersect_ray(PhysicsRayQueryParameters3D.create(at_top + Vector3.UP * 0.3, at_top + Vector3.UP * 7.0, 1)).is_empty():      # under a roof nobody would see her
		return
	offer({"at": at_top, "up": top.normal, "axis": Vector3.ZERO, "radius": 0.0}, 1.6)


## Crowns of leaves between the eye of the hunter and a point.
func leaves_between(at: Vector3, but := Vector3.INF) -> int:
	var n := 0
	var flora = game.world.flora
	for list in groves.values() + [city.get(Vector2i(floori(at.x / 32.0), floori(at.z / 32.0)), []), city.get(Vector2i(floori(eye.x / 32.0), floori(eye.z / 32.0)), [])]:
		for t: Array in list:
			var foot: Vector3 = t[1]
			if foot.distance_squared_to(but) < 1.0:
				continue
			var tree: Dictionary = flora.TREES[t[0]]
			var wide: float = tree.crown * t[2] * 0.85
			var tall: float = tree.height * t[2]
			var squeeze := Vector3(1.0 / wide, 1.0 / (tall * 0.34), 1.0 / wide)
			var c := (foot + Vector3.UP * tall * 0.66) * squeeze
			var a := eye * squeeze
			var b := at * squeeze
			if Geometry3D.get_closest_point_to_segment(c, a, b).distance_squared_to(c) < 0.75:
				n += 1
	return n


## Keeps a hold if it can be seen from where the hunter stands.
func offer(on: Dictionary, charm: float) -> void:
	var at: Vector3 = on.at + Vector3.UP * 0.28
	if at.y < game.world.terrain.WATER + 0.5 or not bird.perch.is_empty() and bird.mode == Bird.PERCH and at.distance_to(bird.perch.at) < 2.5:
		return
	var line := at - eye
	if not game.world.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(eye, at - line.normalized() * 0.15, 1)).is_empty():
		return
	found.append([on, charm - 1.3 * leaves_between(at, Vector3(on.bough.x, on.bough.y, on.bough.z) if on.has("bough") else Vector3.INF), 6.0])


## Chooses among what she has seen: in view, neither at his feet nor far away. `near`: must be close to that point.
func take_perch(near: Vector3, reach: float) -> bool:
	var best := -INF
	var pick := -1
	for i in found.size():
		var at: Vector3 = found[i][0].at
		var line := at - eye
		var far := line.length()
		var worth: float = found[i][1]
		if near.is_finite():
			if at.distance_to(near) > reach:
				continue
			worth += 3.0 - at.distance_to(near) * 0.25 - maxf(far - 30.0, 0.0) * 0.1
		else:
			if far < 4.0 or far > 27.0:
				continue
			var off := ahead.dot(line / far)
			var steep := line.y / far
			if ahead.dot(line / far) < 0.2 and bird.mode == Bird.FREE and bird.since < 14.0:
				continue
			if steep > 0.62:                                     # right overhead: he would never see her
				continue
			worth += 2.4 * smoothstep(0.45, 0.86, off) - 1.6 * smoothstep(0.35, -0.2, off) - 0.20 * absf(far - 8.0) - 5.0 * maxf(steep - 0.30, 0.0)
			if stroll.length() > 1.5:
				worth += 1.2 * stroll.normalized().dot(line / far)
		if worth > best:
			best = worth
			pick = i
	if pick < 0 or not near.is_finite() and best < 1.6 - 0.22 * bird.since:      # waits a little for something better
		return false
	var on: Dictionary = found[pick][0]
	found.remove_at(pick)
	if not bird.go(on, 7.5 if pace < 4.0 else 10.0):
		return false
	bird.watch = null
	sat = randf_range(16.0, 42.0)
	stray = 0.0
	return true


## At once, without flying there (after a night's sleep).
func sit_near(reach: float) -> void:
	for i in 40:
		look_for_perches()
		for f in found:
			if f[0].at.distance_to(me) < reach + 8.0:
				bird.stand(f[0])
				found.clear()
				return
	found.clear()


# ---------------------------------------------------------------- on the fist

func input(event: InputEvent) -> bool:
	if not (event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_B and game.input_enabled):
		return false
	if will == "fist":
		caress()
	elif will != "call":
		summon()
	return true


func gestures() -> Array:
	return [["chouette", ["B"], "Appeler %s au poing ; encore B : la caresser" % NAME, kept.met and not game.hunting and clock > 70.0 and pace < 5.0 and me.distance_to(bird.global_position) < 24.0 and bird.mode == Bird.PERCH, will == "fist"]]


func summon() -> void:
	var p = game.player
	if p.state != "ground" or p.busy:
		return
	if beast or game.guide.danger() or racing() or will in ["dive", "seed"]:
		game.notify("%s ne descendra pas maintenant" % NAME, "info")
		return
	be("call")
	bird.drowse = 0.0
	fired = p.weapons.shots_fired if p.weapons else 0
	wanted = true
	say("owl_whistle", eye, 0.0)
	if bird.global_position.distance_to(eye) > 45.0:
		var back: Vector3 = eye + (bird.global_position - eye).normalized() * 34.0
		bird.global_position = Vector3(back.x, maxf(back.y, bird.ceiling.call(back) + 8.0), back.z)
		bird.mode = Bird.FREE


## The glove and the owl live in the space of the weapon, so that nothing trembles when he looks round.
func arms() -> bool:
	var vm = game.player.vm
	if vm == null or not "lens" in vm:
		return false
	if not is_instance_valid(arm):
		arm = Node3D.new()
		arm.name = "Chouette"
		vm.lens.add_child(arm)
		left_hand = Hand.new(false)
		right_hand = Hand.new(true)
		arm.add_child(left_hand)
		arm.add_child(right_hand)
		dressed = ""
	var cls: String = vm.Store.HANDS.get(vm.Store.ARMS.get(vm.model_id, "breakwater"), "rook")
	if cls != dressed:
		dressed = cls
		left_hand.wear(cls)
		right_hand.wear(cls)
	return true


## Where she stands on the glove, in the space of the weapon.
func seat() -> Transform3D:
	var sink := (1.0 - smoothstep(0.0, 1.0, raised)) * 0.30
	var p = game.player
	var bob := Vector3(sin(p.step_phase) * 0.004, absf(cos(p.step_phase)) * 0.005, 0) * minf(pace / 4.0, 1.0)
	return Transform3D(Basis.from_euler(Vector3(0.10, -0.62, 0.10)), Vector3(-0.185, -0.205 - sink, -0.50) + bob)


func fists(delta: float) -> void:
	raised = move_toward(raised, 1.0 if wanted else 0.0, delta * (3.2 if wanted else 2.6))
	var vm = game.player.vm
	if raised <= 0.0:
		if is_instance_valid(arm) and arm.visible:
			arm.hide()
			show_usual(vm, true)
		return
	if not arms():
		return
	arm.show()
	show_usual(vm, false)
	var s := seat()
	left_hand.pose = PackedFloat32Array(Hand.FIST)
	left_hand.place(s, Vector3(-0.34, -0.46, -0.20))
	right_hand.visible = stroke >= 0.0
	if arrive < 0.0:
		return
	# ---- her feet on the glove
	var hold: Vector3 = s * Vector3(0.0, 0.034, -0.052)
	var axis: Vector3 = (s.basis * Vector3(1, 0.05, 0.12)).normalized()
	arrive = minf(arrive + delta / 0.42, 1.0)
	bird.heading = 0.0
	bird.perch = {"at": hold, "up": Vector3.UP, "axis": axis, "radius": 0.0}
	var size := 0.53
	var turned := Basis(Vector3.UP, 2.35) * Basis(Vector3.RIGHT, -(bird.lean + bird.crouch * 5.0))
	var goal := Transform3D(turned.scaled(Vector3.ONE * size), hold + Vector3.UP * (Bird.HIPS * size - bird.crouch * size) )
	var k := smoothstep(0.0, 1.0, arrive)
	bird.grown = size
	bird.transform = goal if k >= 1.0 else Transform3D(Basis(from_air.basis.get_rotation_quaternion().slerp(turned.get_rotation_quaternion(), k)).scaled(Vector3.ONE * lerpf(from_air.basis.x.length(), size, k)), from_air.origin.lerp(goal.origin, k) + Vector3(0, 0.05 * sin(k * PI), 0))
	# ---- the caress
	bird.bliss = move_toward(bird.bliss, 1.0 if stroke > 0.12 and stroke < 0.92 else 0.0, delta * 2.4)
	if stroke >= 0.0:
		stroke += delta / 3.0
		var top: Vector3 = bird.transform * Vector3(0, 0.285 + 0.01 * bird.fluff, 0.0)
		var back: Vector3 = bird.transform * Vector3(0, 0.19, 0.075)
		var beat := fmod(clampf((stroke - 0.14) / 0.74, 0.0, 0.999) * 3.0, 1.0)
		var along := smoothstep(0.05, 0.75, beat)
		var lift := sin(smoothstep(0.75, 1.0, beat) * PI) * 0.035 if beat > 0.75 else 0.0
		var spot := top.lerp(back, along if beat <= 0.75 else 1.0 - smoothstep(0.75, 1.0, beat))
		var reach := smoothstep(0.0, 0.14, stroke) * (1.0 - smoothstep(0.90, 1.0, stroke))
		# the palm lies on her: fingers towards the left, over the crown, then down the nape
		var down := along if beat <= 0.75 else 1.0 - smoothstep(0.75, 1.0, beat)
		var fingers := Vector3(-0.90, 0.30, -0.12).lerp(Vector3(-0.72, 0.42, 0.10), down).normalized()
		var palm := Vector3(-0.10, -1.0, 0.05).lerp(Vector3(-0.80, -0.55, 0.25), down)
		palm = (palm - fingers * palm.dot(fingers)).normalized()
		var held := Basis((-palm).cross(-fingers), -palm, -fingers)
		var place := spot - fingers * 0.085 - palm * (0.016 + lift)
		right_hand.pose = Hand.blend(PackedFloat32Array(Hand.REST), PackedFloat32Array(Hand.GRAB), 0.30)
		right_hand.place(Transform3D(held, Vector3(0.26, -0.36, -0.34).lerp(place, reach)), Vector3(0.62, -0.30, -0.24))   # the elbow well out: a straight wrist
		bird.tilt_goal = 0.25 * sin(stroke * 9.0)
		bird.watch = eye
		if stroke >= 1.0:
			stroke = -1.0
			bird.rouse = 0.0
			bird.tilt_goal = 0.0


func show_usual(vm, on: bool) -> void:
	if vm == null or not "left" in vm:
		return
	for h in [vm.left, vm.right] if stroke >= 0.0 or on else [vm.left]:
		if h and h.skin:
			h.skin.layers = 2 if on else 0
	if not on and stroke < 0.0 and vm.right and vm.right.skin:
		vm.right.skin.layers = 2


func to_fist() -> void:
	if not arms():
		let_go()
		return
	be("fist")
	arrive = 0.0
	bird.mode = Bird.HAND
	bird.since = 0.0
	bird.crouch_v = 0.45
	bird.detail(0)
	bird.watch = null
	# the same place on the screen, in the space of the weapon
	var cam: Transform3D = game.cam.global_transform
	var lens: Transform3D = arm.global_transform
	var c: Vector3 = cam.affine_inverse() * bird.global_position
	var wide: float = lens.basis.x.length() / lens.basis.z.length()
	var turned: Basis = (cam.basis.inverse() * bird.global_basis).orthonormalized()
	from_air = Transform3D(turned.scaled(Vector3.ONE * bird.grown / wide), Vector3(c.x / wide, c.y / wide, c.z))
	bird.reparent(arm, false)
	bird.transform = from_air
	bird.body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	say("owl_land", eye, -6.0)


func caress() -> void:
	if stroke >= 0.0 or arrive < 1.0:
		return
	stroke = 0.0
	kept.strokes = int(kept.strokes) + 1
	game.player.play_action("rest", 3.0)
	say("owl_trill", eye, 0.0)


## Off the fist, or no longer coming.
func let_go() -> void:
	wanted = false
	stroke = -1.0
	bird.bliss = 0.0
	if will == "fist":
		free_bird()
		bird.leap(eye + ahead * 9.0 + Vector3.UP * 4.0, func() -> void:
			bird.mode = Bird.FREE
			bird.since = 0.0)
		bird.since = 0.12
	be("follow")
	sat = 0.0


func free_bird() -> void:
	if bird.get_parent() == self:
		return
	var cam: Transform3D = game.cam.global_transform
	var lens: Transform3D = arm.global_transform
	var wide: float = lens.basis.x.length() / lens.basis.z.length()
	var q: Vector3 = bird.position
	var size: float = bird.grown * wide
	bird.reparent(self, false)
	bird.grown = size
	bird.global_transform = Transform3D(cam.basis.orthonormalized() * Basis(Vector3.UP, PI * 0.1).scaled(Vector3.ONE * size), cam * Vector3(q.x * wide, q.y * wide, q.z))
	bird.heading = game.cam.global_rotation.y
	bird.perch = {}
	bird.body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	arrive = -1.0


func drop_fist() -> void:
	wanted = false
	stroke = -1.0
	if bird.get_parent() != self:
		free_bird()


# ---------------------------------------------------------------- display

func draw(hud) -> void:
	if word > 0.0 and will == "tell" and game.menu == "":
		var cam: Camera3D = game.cam
		var at: Vector3 = bird.eye() + Vector3.UP * 0.35
		var k := smoothstep(0.0, 0.5, word) * smoothstep(2.6, 2.2, word)
		var size: Vector2 = hud.get_viewport_rect().size
		var ratio := Vector2(1280.0 / size.x, 720.0 / size.y)
		if cam.is_position_in_frustum(at):
			var q := cam.unproject_position(at) * ratio
			hud.outlined("hou… hou", q + Vector2(-120, -14 - 10 * (2.6 - word)), 17, Color(hud.CREAM, 0.85 * k), hud.serif)
		else:                                               # out of sight: from which side the call comes
			var local: Vector3 = cam.global_transform.affine_inverse() * at
			var x := 90.0 if local.x < 0.0 else 1190.0
			hud.outlined("‹ hou" if local.x < 0.0 else "hou ›", Vector2(x - 120, 330), 17, Color(hud.CREAM, 0.7 * k), hud.serif)
	if will == "fist" and int(kept.strokes) < 3 and arrive >= 1.0 and stroke < 0.0:
		hud.outlined("B  caresser", Vector2(200, 640), 15, Color(hud.CREAM, 0.8), hud.font)
