extends "res://friches/plus/ajout.gd"
## The Berce-Colline: a hill that got up one morning with a halt on its back, and has been walking round the
## valley ever since. It never fights. Where it is follows from the day and the hour alone (colosse/marche.gd);
## what it does when somebody comes near is a mood laid over that, and what it has lost on the way it makes up
## for afterwards. Seen from everywhere (corps.gd), climbed by its ivy, by the hook, by the air it drags behind
## or, once it knows you, by its head (monture.gd). Its steps, its voice, its shade: effets.gd.

const Marche := preload("res://friches/plus/colosse/marche.gd")
const Corps := preload("res://friches/plus/colosse/corps.gd")
const Monture := preload("res://friches/plus/colosse/monture.gd")
const Effets := preload("res://friches/plus/colosse/effets.gd")
const Banc := preload("res://friches/plus/colosse/banc.gd")
const NAME := "Le Berce-Colline"
const FIRST := "Il s’est levé un matin avec la halte sur le dos, et il marche depuis, doucement, pour ne réveiller personne."
const PLAQUE := "Un matin d’avril, à 8 h 12, ce n’est pas le train qui est parti : c’est la colline. Personne n’est tombé. J’ai sifflé, par habitude, et elle a attendu que tout le monde descende. Je suis resté pour tenir l’horaire. Elle n’a jamais eu une minute de retard, puisque la gare, c’est elle. Sonnez si vous montez : elle aime savoir.\n— Le chef de halte"
const THOUGHTS := [
	["D’ici, la vallée passe comme un train très lent.", "On cherche des yeux l’endroit d’où l’on vient. On le trouve. Il a l’air tranquille sans nous.", "Le banc est usé de deux places."],
	["Les oiseaux qui dorment dans le hêtre n’ont jamais eu besoin de migrer.", "Un pas. Les cuillères tintent quelque part dans l’abri.", "Un pas."],
	["Il paraît que le 8 h 12 attend encore, à la Halte.", "Il paraît aussi qu’elle passe exprès devant, certains soirs, pour qu’il ne s’inquiète pas."],
	["Sous le quai, on entend quelque chose battre, si lentement qu’on croit d’abord à la mer."],
]
const REWARD := 260
const TRUST := 40.0                    # on foot, a friend is seen from there
const VESPERS := Vector2(70, 805)      # the Grande Cloche
const TOP := 1.5                       # usual pace, metres per second

class Tick extends Node:
	var act: Callable
	func _physics_process(delta: float) -> void:
		act.call(delta)

var march = Marche.new()
var body: Node3D
var ride: Node3D
var fx: Node3D
var seat
var ready_ := false
var s := 0.0                           # way really covered
var s_old := 0.0
var speed := 0.0
var clock := 0.0                       # breath
var close := 9999.0                    # hunter to the body
var mood := {"bow": 0.0, "floor": 0.0, "look": Vector2.ZERO, "sleep": 0.0, "ears": 0.0, "sing": 0.0, "flick": 0.0, "which": 0, "shut": 0.0, "gaze": Vector2.ZERO, "eye": Vector2.ZERO, "follow": 0.0, "wide": 0.5}
var bones: Array[Transform3D] = []
var pictures: Array[Transform3D] = []
var hold_until := {}                   # reason -> clock until which it stays where it is
var hold_at := INF                     # place where it comes to rest
var bow := 0.0
var bow_wish := 0.0
var bow_floor := 0.0
var on_head := 0.0
var shots := -1
var stared := 0.0
var glance := Vector2.ZERO
var next_glance := 4.0
var next_blink := 3.0
var blink := 1.0
var singing := 0.0
var song_left := 0.0
var sung_day := -1
var rung := -100.0
var ring_swing := 0.0
var swing_speed := 0.0
var saved := 0.0
var top_time := 0.0
var free := -1.0                       # tests: the clock of the round is given by hand
var step_dt := 1.0 / 120.0


func setup() -> void:
	kept.get_or_add("lag", 0.0)
	body = Corps.new()
	body.name = "corps"
	add_child(body)
	body.build(game.world)
	march.open(JSON.parse_string(FileAccess.get_file_as_string("res://friches/plus/colosse/parcours.json")), body.book.get_meta("pivots"))
	march.ground = game.world.terrain.height
	ride = Monture.new()
	add_child(ride)
	ride.build(body, march, game.world)
	fx = Effets.new()
	add_child(fx)
	fx.build(game, march)
	seat = Banc.new()
	add_child(seat)
	for q in [[before, -100], [after, 100]]:
		var t := Tick.new()
		t.act = q[0]
		t.process_physics_priority = q[1]
		add_child(t)
	place_from_clock()
	ready_ = true


# ---------------------------------------------------------------- where it is

func moment() -> float:
	return free if free >= 0.0 else march.moment(game.progress.day, game.world.light.hour)


## Straight to its place in the round: at loading, and when the clock has leapt while nobody was looking.
func place_from_clock() -> void:
	s = float(march.plan(moment())[0]) + float(kept.lag)
	s_old = s
	speed = 0.0
	hold_at = INF
	bones = march.pose(s, clock, moods(0.0)).duplicate()
	ride.old = bones
	ride.now = bones
	fx.beats = [INF, INF, INF, INF]


## Shortest way from a to b along the round.
func gap(a: float, b: float) -> float:
	return fposmod(b - a + march.total * 0.5, march.total) - march.total * 0.5


func advance(dt: float) -> void:
	var want: Array = march.plan(moment())
	var late := gap(s, want[0])
	if absf(late) > 60.0 and close > 260.0 and not ride.riding() or absf(late) > 900.0 and not ride.riding():
		kept.lag = 0.0
		place_from_clock()
		return
	var goal: float = want[1]
	if absf(late) > 0.02:
		goal = clampf(goal + clampf(late * 0.05, -0.4, 0.5), 0.0, 2.3)
	var held := false
	for k in hold_until:
		held = held or hold_until[k] > clock
	if held:
		if not is_finite(hold_at):
			hold_at = march.footing(s)
			if hold_at - s < speed * speed / 0.8:
				hold_at = march.footing(hold_at + 0.5)
		var left := hold_at - s
		goal = minf(maxf(goal, 0.9), sqrt(maxf(left, 0.0) * 0.8)) if left > 0.01 else 0.0
		if left > 0.01:
			goal = maxf(goal, 0.10)
			speed = minf(move_toward(speed, goal, dt * 0.6), left / dt)
		else:
			speed = 0.0
	else:
		hold_at = INF
		speed = move_toward(speed, goal, dt * 0.35)
		if goal < 0.03 and absf(late) < 0.05:
			speed = clampf(late / dt, 0.0, 0.05)
	s_old = s
	s += speed * dt
	kept.lag = -gap(s, want[0])


func before(dt: float) -> void:
	if not ready_:
		return
	step_dt = dt
	clock += dt
	if ride.me != game.player:
		ride.take(game.player)
	advance(dt)
	close = game.here().distance_to(bones[0] * Vector3(0, 30, 0)) if bones else 9999.0
	if close < Monture.NEAR + 60.0 or ride.riding():
		bones = march.pose(s, clock, moods(dt)).duplicate()
		ride.march_s = s
		ride.march_v = speed
		ride.bowing = bow
		ride.before(bones, dt)
	else:
		if ride.awake:
			ride.rouse(false)
		moods(dt)
	fx.steps(s, speed)


func after(dt: float) -> void:
	if ready_ and (close < Monture.NEAR + 60.0 or ride.riding()):
		ride.after(dt)


# ---------------------------------------------------------------- moods

## What the stop where it stands makes of it: 0..1, from the clock alone.
func at_stop(what: String, rise := 7.0) -> float:
	var t := moment()
	for q in march.stops:
		if q[3] == what and absf(gap(s, q[0])) < 1.5:
			var w: float = t if t >= float(q[1]) - 1.0 else t + march.day * 2.0
			return smoothstep(float(q[1]), float(q[1]) + rise, w) * (1.0 - smoothstep(float(q[2]) - rise, float(q[2]), w))
	return 0.0


func moods(dt: float) -> Dictionary:
	var asleep := at_stop("dormir", 16.0)
	var drink := at_stop("boire", 8.0)
	var bath := at_stop("bain", 12.0)
	var listen := at_stop("ecouter", 9.0)
	var vesper := at_stop("vepres", 9.0)
	greet(dt)
	# How far down the head goes, and on what it rests.
	var down := maxf(maxf(bow, drink), bath * 0.72)
	mood.bow = down
	if down > 0.001:
		var front: Vector3 = march.middle(s) + Basis(Vector3.UP, march.heading(s)) * Vector3(0, 0, -47.0)
		var ground: float = maxf(game.world.terrain.height(front.x, front.z), game.world.terrain.WATER - (0.9 if drink > bow else 0.0))
		bow_floor = ground + 3.3 if bow_floor == 0.0 or down < 0.05 else move_toward(bow_floor, ground + 3.3, dt * 0.6)
		mood.floor = bow_floor
	mood.sleep = asleep
	# Where it looks.
	var goal := glance * (1.0 - asleep) * (1.0 - down)
	var face := face_of(game.here())
	stared = maxf(0.0, stared - dt)
	var curious: bool = (stared > 0.0 or bow_wish > 0.0 or (close < 75.0 and close > 8.0 and not ride.riding())) and asleep < 0.5
	if curious:
		goal = Vector2(clampf(face.x, -1.0, 1.0), clampf(face.y, -0.45, 0.35)) * (0.35 if bow > 0.2 else 1.0)
	elif maxf(listen, vesper) > 0.05:
		var f := face_of(Vector3(VESPERS.x, 20.0, VESPERS.y))
		goal = Vector2(clampf(f.x, -1.0, 1.0), 0.10) * maxf(listen, vesper)
	mood.look = (mood.look as Vector2).lerp(goal, 1.0 - exp(-dt * 0.55))
	# The eyes go first, the neck follows.
	var gaze := Vector2(clampf(face.x - mood.look.x, -0.5, 0.5), clampf(face.y, -0.4, 0.4)) if curious else Vector2(clampf((goal.x - mood.look.x) * 0.8, -0.4, 0.4), 0.0)
	mood.gaze = (mood.gaze as Vector2).lerp(gaze, 1.0 - exp(-dt * 5.0))
	mood.eye = Vector2(face.x - mood.look.x, face.y)
	mood.follow = move_toward(float(mood.follow), 1.0 if curious else 0.0, dt * 2.2)
	blink += dt
	next_blink -= dt
	if next_blink < 0.0:
		next_blink = 3.0 + fposmod(clock * 7.31, 5.5)
		blink = 0.0
	var wink := sin(PI * clampf(blink / 0.42, 0.0, 1.0))
	mood.shut = clampf(maxf(maxf(asleep * 0.86, singing * 0.72), wink), 0.0, 1.0)
	mood.wide = lerpf(0.25, 1.0, float(game.world.light.night))
	next_glance -= dt
	if next_glance < 0.0:
		next_glance = 9.0 + fposmod(clock * 3.17, 9.0)
		glance = Vector2(sin(clock * 1.9) * 0.55, sin(clock * 2.7) * 0.12)
	# Ears, and the voice.
	mood.ears = lerpf(mood.ears, 1.0 if curious or maxf(listen, vesper) > 0.3 else 0.0, 1.0 - exp(-dt * 1.4))
	mood.flick = maxf(0.0, float(mood.flick) - dt * 2.2)
	if fposmod(clock, 7.3) < dt:
		mood.flick = 1.0
		mood.which = 1 - int(mood.which)
	song_left = maxf(0.0, song_left - dt)
	singing = move_toward(singing, 1.0 if song_left > 3.5 else 0.0, dt / 1.8)
	mood.sing = singing
	if vesper > 0.55 and sung_day != game.progress.day and song_left <= 0.0 and ready_:
		sung_day = game.progress.day
		sing(2)
	return mood


## Bearing and height of a place seen from the head, against the way it walks (radians, right is negative).
func face_of(p: Vector3) -> Vector2:
	var head: Vector3 = bones[Marche.HEAD] * march.rest[Marche.HEAD] if bones else p
	var d := p - head
	return Vector2(angle_difference(march.heading(s), atan2(-d.x, -d.z)), atan2(d.y, Vector2(d.x, d.z).length()))


func sing(which: int) -> void:
	var length: float = [9.5, 11.0, 7.5][which - 1]
	song_left = length + 1.0
	fx.say("chant", "chant_%d" % which, bones[Marche.HEAD] * Vector3(0, 41.0, -56.0))


## Climbers, friends on foot, people who shoot: all the reasons to wait.
func greet(dt: float) -> void:
	var me = game.player
	if me == null or not ready_:
		return
	if ride.leg >= 0:
		hold_until.climb = clock + 2.5
	if shots < 0:
		shots = me.weapons.shots_fired
	if me.weapons.shots_fired != shots:
		shots = me.weapons.shots_fired
		if hit_by(me):
			hold_until.shot = clock + 9.0
			stared = 9.0
	var here: Vector3 = me.global_position
	var afoot: bool = not ride.riding() and me.state in ["ground", "slide", "air"]
	var head := march.middle(s) + Basis(Vector3.UP, march.heading(s)) * Vector3(0, 0, -44.0) as Vector3
	var flat := Vector2(here.x - head.x, here.z - head.z).length()
	var friend: bool = kept.has("climbed")
	var riding_head: bool = ride.on >= Marche.NECK + 3
	if riding_head:
		on_head += dt
	else:
		on_head = 0.0
	if friend and afoot and flat < TRUST and here.y < head.y - 12.0 and at_stop("dormir") < 0.1 and free_ground(head):
		bow_wish = 1.0
	elif flat > TRUST * 1.6 or not friend or at_stop("dormir") > 0.5:
		bow_wish = 0.0
	if riding_head and on_head > 1.1:
		bow_wish = 0.0                 # up we go
	elif ride.on == 0:
		bow_wish = 0.0
	if bow_wish > 0.0 or bow > 0.02:
		hold_until.bow = clock + 0.6
	var still := speed < 0.02
	bow = move_toward(bow, bow_wish if still else 0.0, dt / 8.0 * lerpf(0.35, 1.0, minf(1.0, sin(PI * clampf(bow, 0.0, 1.0)) * 1.6 + 0.08)))


var free_clock := -10.0
var free_was := true

## Is there room for its head on the grass? Asked twice a second.
func free_ground(p: Vector3) -> bool:
	if clock - free_clock < 0.5:
		return free_was
	free_clock = clock
	var ball := SphereShape3D.new()
	ball.radius = 3.4
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = ball
	q.collision_mask = 1
	free_was = true
	for z in [0.0, -5.0, -10.0]:
		var at := p + Basis(Vector3.UP, march.heading(s)) * Vector3(0, 0, z)
		q.transform = Transform3D(Basis(), Vector3(at.x, game.world.terrain.height(at.x, at.z) + 4.4, at.z))
		for hit in game.player.get_world_3d().direct_space_state.intersect_shape(q, 8):
			if not hit.collider.has_meta("bone") and hit.collider != game.player:
				free_was = false
	return free_was


func hit_by(me) -> bool:
	if close > 260.0:
		return false
	var from: Vector3 = me.eye_point()
	var to: Vector3 = from + me.aim_dir() * 260.0
	if ride.awake:
		var hit: Dictionary = me.ray(from, to)
		return not hit.is_empty() and hit.collider.has_meta("bone")
	return Geometry3D.segment_intersects_sphere(from, to, bones[0] * Vector3(0, 32, 0), 16.0).size() > 0


# ---------------------------------------------------------------- pictures

func update(delta: float) -> void:
	if not ready_ or game.player == null:
		return
	var f := Engine.get_physics_interpolation_fraction()
	if ride.awake or ride.riding():
		pictures = ride.between(f)
	else:
		pictures = march.pose(lerpf(s_old, s, f), clock - (1.0 - f) * step_dt, mood).duplicate()
		bones = pictures
	body.place(pictures, mood, delta)
	ride.turn_eyes(pictures)
	var me = game.player
	if ride.awake:
		var was: Array = me.extra_anchors.filter(func(a): return not a is Vector3 or not a in mine)
		mine = ride.hooks()
		me.extra_anchors = was + mine
	elif not mine.is_empty():
		me.extra_anchors = me.extra_anchors.filter(func(a): return not a in mine)
		mine = []
	fx.update(delta, pictures, close)
	fx.lift(delta, pictures, me, close)
	body.pond.set_shader_parameter("jolt", fx.ring)
	swing(delta)
	story(delta)
	if seat.sitting():
		seat.seat = place_of("bench", Vector3(0, 1.16, 0))
		me.global_position = pictures[0] * (body.spots.bench + Vector3(-0.55, 0.02, 0.0))

var mine: Array = []


## A named place of the halt, looking out over the valley, in the world.
func place_of(name: String, up: Vector3) -> Transform3D:
	var at: Vector3 = pictures[0] * ((body.spots[name] as Vector3) + up)
	var out: Vector3 = pictures[0].basis * Vector3(1, -0.10, 0)
	return Transform3D(Basis(), at).looking_at(at + out, Vector3.UP)


## The bell and its clapper, two pendulums: pushed by the hand, rocked by the walk.
func swing(delta: float) -> void:
	var push := 0.35 * sin(s / march.stride * TAU * 2.0) * speed
	swing_speed += (-ring_swing * 26.0 - swing_speed * 0.55 + push) * delta
	ring_swing += swing_speed * delta
	body.bell.transform.basis = body.FRAME.basis * Basis(Vector3.BACK, ring_swing)
	body.clapper.rotation = Vector3(0, 0, -ring_swing * 0.8 + 0.25 * sin(clock * 5.0) * absf(ring_swing))


func ring_bell() -> void:
	swing_speed = 4.2
	rung = clock
	for i in 3:
		game.later(0.62 * i, func() -> void: fx.say("cloche", "cloche", pictures[0] * body.spots.bell, 1.0, -2.0 * i))
	if song_left <= 0.0:
		game.later(2.9, func() -> void: sing(1 if clock < 60.0 or int(clock) % 2 == 0 else 3))
	if not kept.has("rung"):
		kept.rung = true
		game.later(4.4, func() -> void: game.notify("Elle vous a répondu.", "good"))
		game.progress.save()


# ---------------------------------------------------------------- what is told, what is kept

func story(delta: float) -> void:
	if not kept.has("met") and close < 150.0 and game.menu == "" and game.input_enabled and in_sight():
		kept.met = true
		game.hud.show_banner(NAME, FIRST, "good")
		game.progress.save()
	if ride.on == 0 and game.player.is_on_floor():
		top_time += delta
	elif not ride.riding():
		top_time = 0.0
	if not kept.has("climbed") and top_time > 1.2 and game.menu == "":
		kept.climbed = true
		kept.met = true
		game.progress.shards += REWARD
		game.hud.show_banner("Halte de Haut-Val", "Terminus et point de départ. Elle vous reconnaîtra : à pied, devant elle, elle baisse la tête.", "good")
		game.notify("Un billet de quai de Haut-Val · %d éclats" % REWARD, "good")
		game.sfx("chapter" if game.audio and game.audio.library.has("chapter") else "quest_done")
		game.progress.save()


func in_sight() -> bool:
	var cam: Camera3D = game.cam
	var p := bones[0] * Vector3(0, 32, -6)
	return cam.global_basis.z.dot((cam.global_position - p).normalized()) > 0.55


func read_plaque() -> void:
	kept.read = true
	game.reading = {"id": "colosse", "title": "Aux voyageurs", "text": PLAQUE}
	game.open_menu("relic")


func sit() -> void:
	var k := int(kept.get("sat", 0))
	kept.sat = k + 1
	seat.sit(game, place_of("bench", Vector3(0, 1.16, 0)), THOUGHTS[k % THOUGHTS.size()])


## Onto the muzzle laid on the grass.
func mount() -> void:
	var me = game.player
	var top := head_top()
	if top == Vector3.INF:
		return
	me.mantle_from = me.global_position
	me.mantle_to = top
	me.mantle_dir = (top - me.global_position).slide(Vector3.UP).normalized()
	me.mantle_t = 0.0
	me.mantle_time = 1.15
	me.mantle_speed = 0.6
	me.velocity = Vector3.ZERO
	me.state = "mantle"
	ride.on = Marche.HEAD
	game.sfx("climb", me.global_position)


## A place to stand on the muzzle, between the eyes and the nose.
func head_top() -> Vector3:
	var over: Vector3 = bones[Marche.HEAD] * Vector3(0, 56.0, -53.0)
	var hit: Dictionary = game.player.ray(over, over + Vector3.DOWN * 16.0)
	return hit.position + Vector3.UP * 0.06 if not hit.is_empty() and hit.collider.has_meta("bone") else Vector3.INF


func prompts() -> Array:
	var out := []
	if not ready_ or not ride.awake or seat.sitting():
		return out
	if ride.on == 0:
		var t := pictures[0]
		out.append([t * (body.spots.bench + Vector3(0, 0.55, 0)), 2.3, 0.2, "S’asseoir et regarder passer la vallée", sit])
		if clock - rung > 3.0:
			out.append([t * (body.spots.bell + Vector3(0, -0.55, 0)), 2.5, 0.2, "Sonner la cloche", ring_bell])
		out.append([t * body.spots.plaque, 2.4, 0.45, "Lire la plaque" if not kept.has("read") else "Relire la plaque", read_plaque])
	elif bow > 0.93 and not ride.riding():
		var chin := bones[Marche.HEAD] * Vector3(0, 41.0, -56.0)
		var me: Vector3 = game.here()
		var side := bones[Marche.HEAD] * Vector3(0, 41.0, clampf((bones[Marche.HEAD].affine_inverse() * me).z, -58.0, -48.0))
		out.append([Vector3(side.x, me.y + 1.4, side.z) if side.distance_to(me) < chin.distance_to(me) else Vector3(chin.x, me.y + 1.4, chin.z), 5.2, 0.2, "Monter sur son front", mount])
	return out


func gestures() -> Array:
	return [["colosse", ["Z", "Espace"], "Le lierre des pattes se grimpe : avancer vers la patte, puis monter", ready_ and ride.awake and not ride.riding() and close < 60.0 and not kept.has("climbed"), ready_ and (ride.leg >= 0 or ride.riding())]]


func tally() -> Array:
	return [["Le Berce-Colline : croisé, gravi, entendu", int(kept.has("met")) + int(kept.has("climbed")) + int(kept.has("rung")), 3]]


## For the camera of the hunter (plus/photo.gd): key, name, middle, height, does it know it already?
func portrait() -> Array:
	if not ready_:
		return []
	return ["colosse", NAME, pictures[0] * Vector3(0, 27.0, -10.0) if pictures else Vector3.ZERO, 50.0, true]


func holds() -> bool:
	return seat != null and seat.sitting()


## A back, four legs, a long neck, three trees: in pencil, where it stands now.
func draw_map(hud) -> void:
	if not ready_ or not kept.has("met"):
		return
	var m: Vector3 = march.middle(s)
	var c: Vector2 = hud.on_map(Vector2(m.x, m.z))
	var side := 1.0 if sin(march.heading(s)) < 0.0 else -1.0         # it looks the way it goes
	var ink: Color = Color(hud.PEN, 0.9)
	var at := func(x: float, y: float) -> Vector2: return c + Vector2(x * side, y) * 1.15
	var line := PackedVector2Array()
	for q in [[-11, -4], [-9, -9], [-3, -11], [4, -10.5], [8, -9], [11, -12], [14, -16], [18, -17.5], [20, -15.5], [17, -14], [14.5, -12], [11.5, -6.5], [8, -4]]:
		line.append(at.call(q[0], q[1]))
	hud.draw_polyline(line, ink, 1.7, true)
	for q in [[-9, -4, -9.6, 3], [-5.5, -4, -5, 3], [4.5, -4, 4, 3], [8, -4, 8.6, 3]]:
		hud.draw_line(at.call(q[0], q[1]), at.call(q[2], q[3]), ink, 1.7, true)
	hud.draw_polyline(PackedVector2Array([at.call(-11, -4), at.call(-3, -2.8), at.call(8, -4)]), ink, 1.3, true)
	for q in [[-6, -13.5, 2.6], [-1.5, -15, 3.2], [3.2, -13.4, 2.3]]:
		hud.draw_arc(at.call(q[0], q[1]), q[2], 0.0, TAU, 12, ink, 1.3, true)
	if hud.view_zoom > 0.8:
		hud.pen_text("le Berce-Colline", c + Vector2(-70, 20), 11, hud.PEN, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 140)
