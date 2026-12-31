extends RefCounted
## A quarrel over territory: two great beasts meet while they roam, size each other up, circle, charge and
## strike with their real moves, until one gives way and runs. The hunter may watch from afar or from close by;
## a shot, or a blow, breaks it off. To take quarrels out of the game: ON := false.
##
## Each beast in a quarrel carries `duel` (beast.gd): its prey is then the other one.

const ON := true
const NEAR := 45.0                     # they have seen each other
const REST := 430.0                    # seconds of play between two quarrels
const FIRST := 150.0                   # none before that
const SHOWN := 230.0                   # and none so far that nobody would know
const KEEP := 0.72                     # share of health a quarrel always leaves
## What flies when a creature is struck.
const CHIPS := {"broussard": "leaf", "couronne": "leaf", "verrelame": "spark", "mange_pierre": "rock", "porte_epave": "rock", "braisard": "ember"}

static var last := -1e9
static var called := -1e9

var a                                  # the one who came
var b
var game
var act := "meet"                      # meet, circle, clash, blow, yield, triumph
var clock := 0.0                       # since the beginning
var since := 0.0                       # in this act
var score := {}
var hits := {}
var turn_of
var both := true                       # they rush at each other
var pause := 0.0
var rounds := 0
var length := 30.0
var winner
var loser
var roars: Array = []                  # [when, who]
var cries: Array = []                  # [when, who]: the voice comes a little after the gesture
var over := false
var why := ""
var fired := 0
var closest := INF                     # checks
var deepest := 0.0
var pressed := 0.0                     # how much their bodies overlap now


# ---------------------------------------------------------------- when

## Asked by a great beast that roams, about once a second.
static func seek(me, dt: float) -> void:
	me.look_round -= dt
	if not ON or me.look_round > 0.0:
		return
	me.look_round = 0.9
	var g = me.game
	var now: float = g.journey.clock if "journey" in g and g.journey else me.age
	if now < last:
		last = -1e9                    # another game
	if now < FIRST or now - last < REST or not idle(me) or in_fight(g):
		return
	for o in g.beasts:
		if o == me or not is_instance_valid(o) or not idle(o):
			continue
		var d := Vector2(o.position.x - me.position.x, o.position.z - me.position.z).length()
		var middle: Vector3 = (o.position + me.position) * 0.5
		var seen: float = middle.distance_to(me.hunter())
		if d < NEAR and seen < SHOWN:
			last = now
			start(me, o)
			return
		if d < 330.0 and seen < SHOWN and seen > 30.0 and now - called > 70.0:      # they will walk towards the same place
			called = now
			var c: Vector3 = me.country(middle, 0.0, 24.0)
			if c.distance_to(middle) < 30.0 and ("journey" not in g or g.journey.home_at(c, 70.0) == ""):
				for w in [me, o]:
					w.goal = w.around(c, 10.0)
					w.tryst = true
					w.rig.base = {}
			return


static func idle(x) -> bool:
	return x.state == "roam" and not x.small and x.duel == null and not x.aloft and x.fall <= 0.0 and x.jump.is_empty() and x.hidden < 0.1 \
		and x.hp > x.max_hp * 0.8 and not x.limping and not ("target" in x.game and x.game.target == x)


static func in_fight(g) -> bool:
	return g.beasts.any(func(x): return is_instance_valid(x) and x.duel == null and x.state in ["alert", "combat", "attack", "flinch", "topple"])


static func start(one, two):
	var d = load("res://friches/beast_duel.gd").new()
	d.a = one
	d.b = two
	d.game = one.game
	d.length = randf_range(24.0, 31.0)
	d.score = {one: 0.0, two: 0.0}
	d.hits = {one: 0, two: 0}
	d.turn_of = one if randf() < 0.5 else two
	d.roars = [[0.5, one], [2.9, two]]
	d.fired = d.shots()
	for x in [one, two]:
		x.duel = d
		x.tryst = false
		x.prey_last = Vector3.INF
		x.prey_vel = Vector3.ZERO
		x.enter("combat")
	if "journey" in d.game and one.hunter_gap() < 190.0:
		d.game.notify("%s et %s se disputent le terrain" % [one.species.name, two.species.name], "info")
	return d


func other(x):
	return b if x == a else a


func shots() -> int:
	var p = game.player
	return int(p.weapons.shots_fired) if p != null and "weapons" in p and p.weapons else 0


# ---------------------------------------------------------------- the quarrel

## Called by each of them, every tick, while neither strikes.
func think(me, dt: float) -> void:
	var him = other(me)
	if over or not is_instance_valid(him):
		stop()
		return
	var d: float = Vector2(him.position.x - me.position.x, him.position.z - me.position.z).length()
	me.rig.look = me.prey_body()
	var turn: float = me.species.turn
	if roaring(me) and act in ["meet", "circle", "triumph"]:      # roaring
		me.speed = move_toward(me.speed, 0.0, dt * 9.0)
		me.face(him.position, turn * 0.7, dt)
		return
	if him.state == "attack" and act == "clash" and pressed > -9.0:      # stands its ground
		me.speed = move_toward(me.speed, 0.0, dt * 8.0)
		me.face(him.position, turn * 1.2, dt)
		if not (both and me.rest <= 0.0):
			return
	match act:
		"meet":
			if d > room() + 6.0:
				me.travel(him.position, lerpf(me.pace("walk"), me.pace("run"), 0.25), dt, room() + 5.0)
			else:
				me.speed = move_toward(me.speed, 0.0, dt * 6.0)
				me.face(him.position, turn, dt)
		"circle":
			wheel(me, d, dt, 0.95)
		"clash":
			if me == turn_of and pause <= 0.0 or both and pause <= 0.0 and me.rest <= 0.0:
				if strike(me, d):
					me.rest = 9.0
				else:
					close_in(me, d, dt)
			else:
				wheel(me, d, dt, 0.7)
		"blow":
			if me == winner:
				if not strike(me, d, true):
					close_in(me, d, dt)
			elif pressed > -7.0 and him.state == "attack":
				me.speed = move_toward(me.speed, 0.0, dt * 9.0)
				me.face(him.position, turn, dt)
			else:                      # already half beaten: backs away, head low
				me.face(him.position, turn, dt)
				me.speed = 0.0
				me.rig.base = me.pose("combat").merged({"neck_p": -0.25, "head_p": -0.1}, true)
				me.advance(me.global_basis.z, me.pace("walk") * 0.6 * dt)
		"triumph":
			me.speed = move_toward(me.speed, 0.0, dt * 6.0)
			me.face(him.position, turn * 0.6, dt)


func roaring(x) -> bool:
	return not x.rig.clip.is_empty() and x.rig.clip_t < x.rig.clip[-1][0]


## Room they leave between them, from nose to nose of their middles.
func room() -> float:
	return (float(a.model.info.length) + float(b.model.info.length)) * 0.5 + 2.5


## Round and round, flank half shown.
func wheel(me, d: float, dt: float, share: float) -> void:
	var like := room() + 1.0
	me.speed = move_toward(me.speed, 0.0, dt * 6.0)
	if d > like + 9.0:
		me.travel(other(me).position, me.pace("walk") * 1.6, dt, like)
		return
	if me.face(other(me).position, me.species.turn, dt) < 0.8 and me.key != "sauteur":
		var way: Vector3 = me.global_basis.x - me.global_basis.z * clampf((d - like) * 0.25, -0.8, 0.8)
		me.advance(way, me.pace("walk") * share * dt)


func close_in(me, d: float, dt: float) -> void:
	if pressed < -0.6 and d > 3.0:
		me.travel(other(me).position, lerpf(me.pace("walk"), me.pace("run"), 0.55), dt, 3.0)
	else:
		me.face(other(me).position, me.species.turn * 1.2, dt)


## One of its real blows, among those that touch with the body.
func strike(me, d: float, hard := false) -> bool:
	if absf(me.angle_to(other(me).position)) > 0.7:
		return false
	var best := {}
	var most := 0.0
	for m: Dictionary in me.moves:
		if not m.has("hit") or m.has("script") or m.get("air", false) or m.get("behind", false) or m.get("part", "") != "" and me.broken.has(m.part):
			continue
		if m.near > d + 2.0 or -pressed > 0.8 + carry(m) or m.get("rage", false) and not hard:      # it would beat the air
			continue
		var far_one: bool = m.far > 13.0 and m.get("push", []).size() > 0
		var worth := randf() + (0.8 if both and far_one else 0.0) + (float(m.hit[0][5]) * 0.03 if hard else 0.0) - (0.8 if m.id == me.last_attack else 0.0)
		if worth > most or best.is_empty():
			most = worth
			best = m
	if best.is_empty() or d > 24.0:
		return false
	me.begin(best)
	return true


## How far a move carries the creature forward.
func carry(m: Dictionary) -> float:
	var far := 0.0
	for q in m.get("push", []):
		match q[3]:
			"leap":
				far += m.far - 6.0
			"side":
				far += q[2] * (q[1] - q[0]) * 0.4
			"back":
				far -= q[2] * (q[1] - q[0])
			_:
				far += q[2] * (q[1] - q[0]) * 0.75
	return far


## The clock of the quarrel; run by the first of the two.
func after(me, dt: float) -> void:
	if over:
		return
	apart(me, dt)
	if me != (a if is_instance_valid(a) and a.duel == self else b):
		return
	clock += dt
	since += dt
	pause -= dt
	if not is_instance_valid(a) or not is_instance_valid(b) or a.state == "dead" or b.state == "dead" or a.gap() > 85.0 and act != "triumph":
		stop()
		return
	if shots() != fired and minf(a.hunter_gap(), b.hunter_gap()) < 150.0:
		stop()
		return
	for r in roars.duplicate():
		if clock >= r[0]:
			roars.erase(r)
			if r[1].state == "combat":
				r[1].bellow(1.05)
				cries.append([clock + 0.62, r[1]])
	for c in cries.duplicate():
		if clock >= c[0]:
			cries.erase(c)
			c[1].roar()
	match act:
		"meet":
			if clock > 4.8 and a.gap() < room() + 9.0 or clock > 12.0:
				go("circle")
				roars.append([clock + 2.3, turn_of])
				if randf() < 0.6:
					roars.append([clock + 4.6, other(turn_of)])
		"circle":
			if since > 5.8 and not roaring(a) and not roaring(b):
				go("clash")
				both = true
				pause = 0.0
				a.rest = 0.0
				b.rest = 0.35
		"clash":
			var busy: bool = a.state != "combat" or b.state != "combat"
			if not busy and (a.rest > 0.0 and b.rest > 0.0 and both or not both and turn_of.rest > 0.0) and since > 0.5:      # the exchange is over
				rounds += 1
				both = rounds % 3 == 0
				turn_of = other(turn_of)
				pause = randf_range(0.3, 1.2)
				a.rest = 0.0
				b.rest = 0.0
				since = 0.0
			if clock > length - 6.0 and rounds >= 2 and not busy:
				decide()
				go("blow")
			elif clock > length + 3.0 and not busy:
				decide()
				go("blow")
		"blow":
			if since > 6.5 and winner.state == "combat" and loser.state == "combat":
				give_way()
		"yield":
			if loser.state == "combat":
				give_way()
		"triumph":
			if since > 5.5 and not roaring(winner) and winner.state == "combat":
				stop("fini")


func go(to: String) -> void:
	act = to
	since = 0.0


## Strength, wounds, and what has been given and taken.
func decide() -> void:
	var worth := {}
	for x in [a, b]:
		worth[x] = float(x.species.threat) * 0.35 + 3.0 * x.hp / x.max_hp + 0.02 * score[x] + randf() * 1.4
	winner = a if worth[a] > worth[b] else b
	loser = other(winner)


## The beaten one runs; the other calls after it.
func give_way() -> void:
	go("triumph")
	roars = [[clock + 0.9, winner]]
	var from: Vector3 = winner.position
	loser.duel = null
	game.sfx("beast_flinch", loser.position + Vector3.UP * 2.0, -3.0)
	run_off(loser, from)


static func run_off(x, from: Vector3) -> void:
	x.release()
	x.prey_last = Vector3.INF
	x.enter("flee")
	var dir: Vector3 = x.position - from
	dir.y = 0.0
	x.goal = x.country(x.position, 85.0, 125.0, dir.normalized())
	x.path_age = 9.0


## Breaks off. `hit`: the one that was just struck by the hunter, if any.
func stop(reason := "", hit = null) -> void:
	if over:
		return
	over = true
	why = reason if reason != "" else "interrompue"
	var them: Array = [a, b].filter(func(x): return is_instance_valid(x) and x.duel == self)
	var cross = hit
	for x in them:
		x.duel = null
		x.prey_last = Vector3.INF
		x.prey_vel = Vector3.ZERO
		x.rest = 1.0
		if reason == "" and cross == null and x.hunter_gap() < 55.0 and x.state != "dead" and (them.size() < 2 or x.hunter_gap() <= other(x).hunter_gap()):
			cross = x
	for x in them:
		if x.state in ["dead", "topple", "flinch"]:
			continue
		if reason == "fini":
			x.enter("roam")
			x.nap = 5.0
			continue
		x.release()
		if x == cross:
			x.notice()
		elif x.hunter_gap() < 90.0:
			run_off(x, x.hunter())
		else:
			x.enter("roam")


# ---------------------------------------------------------------- bodies

## Does this blow land on the other one?
func touch(me, at: Vector3, radius: float) -> bool:
	var him = other(me)
	for h in him.boxes:
		if h.center.distance_to(at) < radius + h.radius * 1.15 + 0.25:
			return true
	return false


func blow(me, damage: float, knock: int, at: Vector3) -> void:
	var him = other(me)
	if him.state == "dead":
		return
	score[me] += damage
	hits[me] += 1
	him.hp = maxf(him.hp - him.max_hp * 0.00042 * damage * me.power() / him.power(), minf(him.hp, him.max_hp * KEEP))
	var dir: Vector3 = him.position - me.position
	dir.y = 0.0
	dir = dir.normalized()
	him.shoved = dir * (2.4 + 1.7 * knock)
	him.flash = minf(1.0, him.flash + 0.3)
	him.rig.hit(dir, 0.75)
	var chips: String = CHIPS.get(him.key, "dust")
	him.fx.burst(chips, at, dir + Vector3.UP * 0.5, 1.7)
	him.fx.burst("dust", at, dir, 1.4)
	game.sfx("duel_clash" if knock > 0 else "beast_bite", at, 2.0)
	game.shake(0.35 * clampf(1.0 - him.hunter_gap() / 40.0, 0.0, 1.0))
	if act == "blow" and me == winner:
		var before: int = him.topples
		him.topple(2.9)
		him.topples = before
		go("yield")
	elif him.state == "combat" or knock > 1 and randf() < 0.45:
		him.flinch(0.75)


## Two bodies never share the same ground: the overlap pushes both back, the one that was struck most.
func apart(me, dt: float) -> void:
	if me.shoved.length() > 0.1:
		me.advance(me.shoved, me.shoved.length() * dt)
		me.shoved = me.shoved.move_toward(Vector3.ZERO, dt * 11.0)
	var him = other(me)
	if not is_instance_valid(him) or him.aloft or me.aloft:
		return
	var deep := -99.0
	for p: Vector3 in me.body_circles():
		for q: Vector3 in him.body_circles():
			deep = maxf(deep, p.z + q.z - Vector2(p.x - q.x, p.y - q.y).length())
	closest = minf(closest, me.gap())
	deepest = maxf(deepest, deep) if clock > 1.0 else deepest
	pressed = deep
	if deep > 0.0:
		var out: Vector3 = me.position - him.position
		out.y = 0.0
		out = out.normalized() * minf(deep * 0.5, (6.0 + 12.0 * deep) * dt)
		if me.jump.is_empty():
			if me.passable(me.position + out):
				me.position += out
		else:
			me.jump.to += out * 1.5
