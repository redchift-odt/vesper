extends Node3D
## A creature of Les Friches: senses, moods, hunting behaviour, attacks, parts and carving.
## The body lives in beast_model.gd, its motion in beast_rig.gd, the attack tables in
## beast_moves.gd and everything thrown or stirred up in beast_fx.gd. No physics body: the
## creature follows the terrain and world.walkable, and exposes hit spheres.

const Species := preload("res://friches/species.gd")
const Model := preload("res://friches/beast_model.gd")
const Looks := preload("res://friches/beast_looks.gd")
const Rig := preload("res://friches/beast_rig.gd")
const Moves := preload("res://friches/beast_moves.gd")
const Fx := preload("res://friches/beast_fx.gd")
const Duel := preload("res://friches/beast_duel.gd")

signal died
signal part_broken(label: String)
signal enraged_changed(on: bool)
signal struck(attack: String)            # an attack touched the hunter (checks)

const RAGE_TIME := 42.0
const TIRED_TIME := 9.0
const FLEE_AT := [0.64, 0.34, 0.13]      # shares of health; the last one leads to the nest

var game = null
var world = null
var fx = null
var species := {}
var key := ""
var hp := 1.0
var max_hp := 1.0
var state := "roam"
var enraged := false
var limping := false
var small := false

var model: Model
var rig: Rig
var moves: Array = []
var clock := 0.0                          # time in the current state
var age := 0.0
var speed := 0.0
var path := PackedVector3Array()
var path_goal := Vector3.INF
var path_age := 0.0
var goal := Vector3.INF
var zone := ""
var den := Vector3.ZERO                 # where it was first seen: its territory is around
var rest := 0.0                           # pause before the next attack
var cooldowns := {}
var attack := {}
var last_attack := ""
var turned := 0.0
var fired := 0                            # events of the attack already played
var struck_player := {}                   # hit windows that already touched
var crash_left := 0.0
var jump := {}
var damaged := {}                         # damage taken per part
var broken := {}
var severed := false
var stagger := 0.0
var flinches := 0
var leg_damage := 0.0
var topples := 0
var anger := 0.0
var rage_left := 0.0
var tired := 0.0
var flee_step := 0
var lost := 0.0
var nap := 0.0
var strafe := 1.0
var strafe_t := 0.0
var slow := 0.0                           # conditions laid by the hunter's techniques
var slow_left := 0.0
var root_left := 0.0
var frozen := 0.0
var marked := 0.0
var burning := 0.0
var burn_level := 0.0
var wards := {"root": 0.0, "slow": 0.0, "freeze": 0.0}      # resistance built up by a large creature
var frost := 0.0                          # rime shown on the hide
var opened := 0.0                         # after a parry: every blow bites deeper
var flash := 0.0
var heat := 0.0                           # rage shown on the hide
var boxes: Array = []
var carve_left := {}
var tail_at := Vector3.INF
var tail_left := 0
var hidden := 0.0                         # 1 when under the ground
# flight
var aloft := false
var alt := 0.0
var air_time := 0.0
var ground_time := 0.0
var air_damage := 0.0
var fall := 0.0
var drift := Vector3.ZERO
var phase := 0                            # step of a scripted attack
var mark_t := 0.0
var spot := Vector3.INF
var spread_until := 0.0
var gloom := 0.0                        # night, as the eyes show it
var lag := 0.0                          # time owed to a distant creature
var held = null
var prey_last := Vector3.INF
var prey_vel := Vector3.ZERO
var seen_once := false
var chirp := 3.0
var breath_wait := 0.0
var inside := 0.0                         # seconds spent on forbidden ground
var way_out := Vector3.INF
var shut := false                         # barricaded in its shell: only the door lets blows through
var gone := {}                            # bones whose piece fell off
var spout_t := 0.0
var toll := 0.0                           # damage already taken at the door when it closed
var quench := 0.0                         # 1 when the rain has put the Braisard's embers out
var furnace := 0.0                        # fire gathered in its throat
var furnace_goal := 0.0
var kindling := 0.0                       # charge gathered by the filings of the Grésillon
var bristling := 0.0
var trail_left := 0.0                     # seconds during which it still drops embers behind it
var trail_from := Vector3.INF
var breath_ember := 0.0
var swing := 0.0                          # turn that brings the tail onto the prey
var flame: MeshInstance3D = null
var jets_on: Array = []                   # flames held at the mouth
var fin := false                          # only the crest shows above the molten ground
var duel = null                           # quarrel with another great beast (beast_duel.gd): its prey is the rival
var look_round := 0.0                     # before it looks for a rival again
var tryst := false                        # walks to a place where a rival comes too
var shoved := Vector3.ZERO                # pushed back by a rival's blow
var distracted := 0.0                     # seconds during which something else holds its eyes
var lure := Vector3.INF                   # where that thing is


func setup(g, species_id: int, spawn: Vector3) -> void:
	game = g
	world = g.world
	fx = Fx.of(g)
	species = Species.by_id(species_id)
	key = species.key
	small = species.small
	max_hp = species.hp
	hp = max_hp
	zone = species.zone
	model = Model.new()
	var quality := 1
	if "quality" in world:
		quality = int(world.quality)
	model.build(key, quality)
	if not fx.quiet:
		Looks.dress(model, quality)
	add_child(model)
	model.veil()
	if model.meshes.has("heart") and species.parts.has("heart") and species.parts.heart.has("hidden"):
		model.meshes.heart.visible = false
	position = grounded(spawn if passable(spawn) else nearest_free(spawn))
	den = position
	rotation.y = randf() * TAU
	rig = Rig.new()
	rig.setup(model, self, ground_y)
	rig.footfall.connect(_on_footfall)
	moves = Moves.of(key)
	for c in model.info.carve:
		carve_left[c.id] = 1
	enter("roam")
	rest = 1.0
	place_boxes()


## Far from the hunter the creature thinks and moves by larger steps. It never needs a physics
## body under its feet: heights come from the terrain, free ground from world.walkable.
func _process(delta: float) -> void:
	if game == null or has_meta("manual"):
		return
	var d := hunter_gap()
	if d < 120.0:
		lag = 0.0
		tick(minf(delta, 0.05))
		return
	lag += delta
	if lag >= (0.06 if d < 260.0 else 0.18):
		tick(minf(lag, 0.2))
		lag = 0.0


func ground_y(x: float, z: float) -> float:
	return world.terrain.height(x, z)


func grounded(p: Vector3) -> Vector3:
	return Vector3(p.x, ground_y(p.x, p.z), p.z)


func pose(name: String) -> Dictionary:
	var p = Moves.POSES[key].get(name, {})
	return p if p is Dictionary else {}


# ---------------------------------------------------------------- the prey

func prey() -> Vector3:
	if duel and is_instance_valid(duel.other(self)):
		return duel.other(self).position
	return hunter()


func hunter() -> Vector3:
	var p = game.player
	return p.global_position if p != null and is_instance_valid(p) else Vector3.INF


func prey_body() -> Vector3:
	if duel and is_instance_valid(duel.other(self)):
		return duel.other(self).focus_point()
	var c: Array = fx.capsule()
	return (c[0] + c[1]) * 0.5 if not c.is_empty() else prey()


func prey_safe() -> bool:
	var p := prey()
	if duel:
		return false
	if p == Vector3.INF:
		return true
	return Vector2(p.x, p.z).distance_to(world.terrain.CAMP) < 27.0


func gap() -> float:
	var p := prey()
	if p == Vector3.INF:
		return INF
	return Vector2(p.x - position.x, p.z - position.z).length()


## How far the hunter is, whoever the prey may be.
func hunter_gap() -> float:
	var p := hunter()
	return INF if p == Vector3.INF else Vector2(p.x - position.x, p.z - position.z).length()


## Signed angle from the nose to a point (0 straight ahead, > 0 to the left).
func angle_to(p: Vector3) -> float:
	return wrapf(atan2(-(p.x - position.x), -(p.z - position.z)) - rotation.y, -PI, PI)


func sees() -> bool:
	var d := gap()
	if d == INF or prey_safe():
		return false
	var far := 13.0 if small else 26.0
	if d < (3.5 if small else 8.0):
		return true
	return d < far and absf(angle_to(prey())) < 1.25


# ---------------------------------------------------------------- moods

func enter(s: String) -> void:
	if state == "dead":
		return
	state = s
	clock = 0.0
	attack = {}
	spread_until = 0.0
	match s:
		"roam":
			goal = Vector3.INF
			nap = randf_range(1.0, 4.0)
			rig.stop()
			rig.base = {}
		"alert":
			rig.base = pose("combat")
		"combat":
			rig.base = pose("combat")
		"flee":
			rig.stop()
			rig.base = {}
		"sleep":
			rig.stop()
			rig.base = pose("sleep")
	rig.look = Vector3.INF


func tick(dt: float) -> void:
	age += dt
	clock += dt
	var p := prey()
	if p != Vector3.INF:
		if prey_last != Vector3.INF and dt > 0.0:
			prey_vel = prey_vel.lerp(((p - prey_last) / dt).limit_length(20.0), 1.0 - exp(-6.0 * dt))
		prey_last = p
	conditions(dt)
	if frozen > 0.0 and state != "dead" and jump.is_empty() and fall <= 0.0:
		frozen -= dt                      # everything stops, down to the breath
		place_boxes()
		show_mood(dt)
		return
	stagger = maxf(0.0, stagger - dt * 9.0)
	for k in cooldowns:
		cooldowns[k] = maxf(0.0, cooldowns[k] - dt)
	var sdt := dt * (1.0 - slow) if state != "dead" else dt     # a slowed creature lives in slower time
	if rig.tumble != 0.0 and state != "attack":
		rig.tumble = move_toward(wrapf(rig.tumble, -PI, PI), 0.0, dt * 5.0)
	if state != "dead":
		moods(sdt)
		match state:
			"roam": tick_roam(sdt)
			"alert": tick_alert(sdt)
			"combat":
				if duel:
					duel.think(self, sdt)
				else:
					tick_combat(sdt)
			"attack": tick_attack(sdt)
			"flinch": tick_flinch(sdt)
			"topple": tick_topple(sdt)
			"flee": tick_flee(sdt)
			"sleep": tick_sleep(sdt)
	else:
		speed = 0.0
		if fall > 0.0:
			drop_down(dt)
	if duel:
		duel.after(self, sdt)
	escape(sdt)
	settle(sdt)
	if species.get("ember", false):
		embers(dt)
		if (flame or not jets_on.is_empty()) and attack.get("id", "") != "breath":      # cut short by a fright or a fall
			close_jets()
	elif key == "gresillon":
		sparkle(dt)
	rig.exertion = clampf(maxf(heat * 0.7, maxf(0.9 if tired > 0.0 else 0.0, 0.8 * (1.0 - hp / max_hp) if state != "sleep" else 0.0)), 0.0, 1.0) if state != "dead" else 0.0
	rig.update(sdt)
	place_boxes()
	show_mood(dt)


## Wears off what the hunter laid on the creature. Resistance fades in about a minute.
func conditions(dt: float) -> void:
	if slow_left > 0.0:
		slow_left -= dt
		if not small:
			wards.slow = minf(wards.slow + dt / 9.0, 4.0)
		if slow_left <= 0.0:
			slow = 0.0
	if frozen <= 0.0 and root_left <= 0.0 and slow <= 0.0:
		for k in wards:
			wards[k] = maxf(0.0, wards[k] - dt / 45.0)
	root_left = maxf(0.0, root_left - dt)
	marked = maxf(0.0, marked - dt)
	opened = maxf(0.0, opened - dt)
	if burning > 0.0:
		burning -= dt
		if state != "dead" and randf() < dt * 1.5 * burn_level:
			rig.shiver = maxf(rig.shiver, 0.5 * burn_level)      # shakes at the flames


## The filings glimmer in blue while the charge rises, and a little in the dark.
func sparkle(dt: float) -> void:
	bristling = move_toward(bristling, 0.0 if state == "dead" else kindling, dt * (1.6 if kindling > bristling else 3.0))
	if not fx.quiet and model.mats.has("crest"):
		model.mats.crest.set_shader_parameter("glow", bristling * bristling * (1.2 + 0.9 * sin(clock * 47.0) * sin(clock * 31.0)) + 0.05 * darkness())


## Fire animals: the rain cools them patch after patch, embers fall behind a run.
func embers(dt: float) -> void:
	var air = world.get("light")
	var rain: float = float(air.rain) if air != null and "rain" in air else 0.0
	var bath := 1.0 if position.y < world.terrain.WATER - 0.25 else 0.0
	quench = move_toward(quench, clampf(maxf(rain * 1.15, bath), 0.0, 1.0), dt * (0.035 if rain + bath > 0.05 else 0.012))
	furnace = move_toward(furnace, furnace_goal * (1.0 - 0.5 * quench), dt * (2.2 if furnace_goal > furnace else 3.5))
	if trail_left > 0.0:
		trail_left -= dt
		var tail_end := grounded(rig.at("pelvis", Vector3(0, 0.4, 1.6)))
		if trail_from == Vector3.INF or trail_from.distance_to(tail_end) > 2.3:
			trail_from = tail_end
			fx.cloud(tail_end, 1.45, 6.5 * (1.0 - 0.6 * quench), 24.0 * power(), Vector3.ZERO, "fire")
	if fx.quiet or hunter_gap() > 90.0 or state == "dead":
		return
	breath_ember -= dt
	if breath_ember <= 0.0:
		breath_ember = lerpf(0.55, 0.12, heat) if quench < 0.6 else 0.35
		var b: String = model.info.spine[randi() % 3]
		var at := rig.at(b, model.origin[model.bones[b]] + Vector3(randf_range(-0.9, 0.9), 0.7, randf_range(-0.8, 0.8)))
		if quench > 0.12:
			fx.burst("steam", at, Vector3.UP, 0.5 + 0.7 * quench)
		if quench < 0.7 and state != "sleep":
			fx.burst("ember", at, Vector3.UP, 0.25 + 0.5 * heat)


func darkness() -> float:
	var air = world.get("light")
	return float(air.night) if air != null and "night" in air else 0.0


func moods(dt: float) -> void:
	if enraged:
		rage_left -= dt
		if rage_left <= 0.0:
			enraged = false
			enraged_changed.emit(false)
			tired = TIRED_TIME
			anger = 0.0
	elif tired > 0.0:
		tired -= dt
	limping = not small and hp < max_hp * 0.25
	rig.limp = move_toward(rig.limp, 1.0 if limping else 0.0, dt)
	if limping and rig.limp_leg < 0:
		rig.limp_leg = randi() % rig.legs.size()


func wrath() -> void:
	enraged = true
	rage_left = RAGE_TIME
	anger = 0.0
	tired = 0.0
	enraged_changed.emit(true)


## Position on the ground, jumps, flight, burrowing depth.
func settle(dt: float) -> void:
	if not jump.is_empty():
		jump.t += dt
		var k := clampf(jump.t / jump.dur, 0.0, 1.0)
		position = jump.from.lerp(jump.to, k)
		position.y = lerpf(jump.from.y, ground_y(jump.to.x, jump.to.z), k) + 4.0 * jump.h * k * (1.0 - k)
		if k >= 1.0:
			jump = {}
			rig.airborne = false
			rig.kick({"y": -2.2 * rig.S, "pitch": -0.8})
			position = grounded(position)
	elif fall <= 0.0:
		position.y = ground_y(position.x, position.z) + alt


func show_mood(dt: float) -> void:
	heat = move_toward(heat, 1.0 if enraged and state != "dead" else 0.0, dt * 0.8)
	if fx.quiet:
		return
	var rime := 1.0 if frozen > 0.0 else clampf(slow * 0.8, 0.0, 0.5)
	if rime != frost:
		frost = move_toward(frost, rime, dt * (6.0 if rime > frost else 0.9))
		model.set_all("frost", frost)
	var air = world.get("light")
	var dark: float = air.night if air != null and "night" in air else 0.0
	if absf(dark - gloom) > 0.02:
		gloom = dark
		model.set_eyes("night", gloom)
		model.set_all("night", gloom)
	if species.get("ember", false):
		model.set_all("quench", quench)
		model.set_all("furnace", furnace)
	if model.lamp:
		model.lamp.visible = gloom > 0.05 and not gone.has("house") and state != "dead" and hunter_gap() < 90.0
		model.lamp.light_energy = gloom * (0.85 + 0.08 * sin(age * 7.0 + sin(age * 3.1)))
		if species.get("ember", false):
			model.lamp.visible = state != "dead" and hunter_gap() < 90.0
			model.lamp.light_energy = (0.10 + 0.75 * gloom) * (0.55 + 1.2 * heat + 1.0 * furnace) * (0.8 + 0.2 * sin(age * (2.2 + 3.5 * heat))) * (1.0 - 0.85 * quench)
	if flash > 0.0 or heat > 0.0 or age < 0.2:
		flash = maxf(0.0, flash - dt * 7.0)
		model.set_all("flash", flash * 0.55)
		model.set_all("rage", heat)
		model.set_eyes("rage", heat)
	var v := global_basis.inverse() * rig.velocity
	if species.get("flying", false) and (rig.open > 0.0 or spread_until > 0.0):
		var up := not aloft and state in ["attack", "alert", "combat"] and clock * (tempo() if state == "attack" else 1.0) < spread_until
		rig.open = move_toward(rig.open, 1.0 if up else 0.0, dt * (3.2 if up else 2.2))
		if up:
			rig.flap_power = 0.9
	if not small and species.get("flying", false):
		for k in ["wing_l", "wing_r"]:
			model.mats[k].set_shader_parameter("folded", 1.0 - rig.wide())
			model.mats[k].set_shader_parameter("flutter", clampf(drift.length() * 0.05, 0.0, 1.0) * rig.flying + 0.6 * rig.open)
	for k in ["hair"]:
		if model.mats.has(k):
			model.mats[k].set_shader_parameter("inertia", Vector3(-v.x - rig.spin * 0.6, 0.0, -v.z).limit_length(12.0) * 0.014 * rig.S)
	if not small and world.get("flora") and world.flora and world.flora.materials.has("grass"):
		var c := rig.at(model.info.spine[1], model.origin[model.bones[model.info.spine[1]]])
		for kind in ["grass", "flowers"]:
			if world.flora.materials.has(kind):
				world.flora.materials[kind].set_shader_parameter("beast", Vector3(c.x, position.y, c.z))
				world.flora.materials[kind].set_shader_parameter("beast_radius", (rig.S * 1.5 if alt < 1.0 and hidden < 0.5 else 0.0))
	breath_wait -= dt
	if breath_wait <= 0.0 and not small and state != "dead" and hidden < 0.5:
		breath_wait = 1.2 if rig.exertion > 0.5 else 3.4
		if rig.exertion > 0.3 or state == "sleep":
			fx.burst("breath", mouth(), rig.facing("head") * Vector3(0, -0.2, -1), 1.0)


func mouth() -> Vector3:
	return rig.at("head", Model.vec(model.info.mouth))


# ---------------------------------------------------------------- walking

func pace(name: String) -> float:
	var v: float = species.pace[0 if name == "walk" else 1]
	if limping:
		v *= 0.62
	if tired > 0.0:
		v *= 0.75
	if enraged:
		v *= 1.12
	return v


func face(p: Vector3, rate: float, dt: float) -> float:
	var a := angle_to(p)
	rotation.y = wrapf(rotation.y + clampf(a, -rate * dt, rate * dt), -PI, PI)
	return absf(a)


func passable(p: Vector3) -> bool:
	return world.walkable(p)


func nearest_free(p: Vector3) -> Vector3:
	for ring in range(1, 26):
		for i in 8 + ring * 2:
			var q := p + Vector3(1.0, 0, 0).rotated(Vector3.UP, TAU * i / (8 + ring * 2)) * ring
			if passable(q):
				return grounded(q)
	return p


## Never left standing inside a wall (a leap cut short, a fall from the sky, a burst out of the ground).
func escape(dt: float) -> void:
	if aloft or fall > 0.0 or hidden > 0.1 or not jump.is_empty() or state == "dead" or passable(position):
		inside = 0.0
		return
	inside += dt
	if inside < 0.15:
		return
	if way_out == Vector3.INF or inside < 0.15 + dt:
		way_out = nearest_free(position)
	var d := way_out - position
	d.y = 0.0
	position += d.limit_length(dt * 4.0)


## Straight line clear of walls and of the camp?
func clear_line(a: Vector3, b: Vector3) -> bool:
	var d := Vector2(b.x - a.x, b.z - a.z).length()
	var n := int(d / 2.0) + 1
	for i in range(1, n + 1):
		if not passable(a.lerp(b, i / float(n))):
			return false
	return true


## Moves along dir if the ground allows it, sliding along obstacles. Returns false when blocked.
func advance(dir: Vector3, dist: float) -> bool:
	if root_left > 0.0 or dist <= 0.0:
		return true
	dir.y = 0.0
	dir = dir.normalized()
	var ahead: float = 1.0 if small else 2.6
	for a in [0.0, 0.5, -0.5, 1.0, -1.0]:
		var d := dir.rotated(Vector3.UP, a)
		if passable(position + d * (dist + ahead)) or (not passable(position) and passable(position + d * (dist + 6.0))):
			position += d * dist * cos(a)
			return absf(a) < 0.8
	return false


## Walks to a point through the streets. Returns true once there.
func travel(to: Vector3, v: float, dt: float, near := 2.5) -> bool:
	var d := Vector2(to.x - position.x, to.z - position.z).length()
	if d < near:
		speed = move_toward(speed, 0.0, dt * 12.0)
		return true
	path_age += dt
	if path_goal.distance_to(to) > 5.0 or path_age > 2.5:
		path_goal = to
		path_age = 0.0
		path = PackedVector3Array() if clear_line(position, to) else world.route(position, to)
		if path.size() > 0:
			path.remove_at(0)
	var next := to
	while path.size() > 0 and Vector2(path[0].x - position.x, path[0].z - position.z).length() < (2.0 if small else 4.0):
		path.remove_at(0)
	if path.size() > 0:
		next = path[0]
	var turn: float = species.turn * (1.0 + 0.4 * speed / maxf(species.pace[1], 1.0))
	if species.get("crab", false) and d > 6.0:
		sidle(next, v, turn, dt)
		return false
	var off := face(next, turn, dt)
	var want := v * clampf(1.25 - off * 0.8, 0.12, 1.0)
	speed = move_toward(speed, want, dt * (4.0 + v * 0.9))
	var fwd := -global_basis.z
	if key == "sauteur":
		hop(next, v, dt)
	elif not advance(fwd, speed * dt):
		path_age = 9.0
		speed *= 0.5
	return false


## Crabs run sideways, one flank forward and their eyes on what they flee or hunt.
func sidle(to: Vector3, v: float, turn: float, dt: float) -> void:
	var dir := to - position
	dir.y = 0.0
	dir = dir.normalized()
	var course := atan2(-dir.x, -dir.z)
	if speed < 0.8:                 # leads with the flank that is already nearest
		strafe = 1.0 if wrapf(course - rotation.y, -PI, PI) < 0.0 else -1.0
	var a := wrapf(course + strafe * 1.12 - rotation.y, -PI, PI)
	rotation.y = wrapf(rotation.y + clampf(a, -turn * dt, turn * dt), -PI, PI)
	speed = move_toward(speed, v * clampf(1.3 - absf(a) * 0.8, 0.15, 1.0), dt * (4.0 + v * 0.9))
	if not advance(dir, speed * dt):
		path_age = 9.0
		speed *= 0.5


## Frogs travel by leaps.
func hop(to: Vector3, v: float, dt: float) -> void:
	speed = 0.0
	nap -= dt
	if not jump.is_empty() or nap > 0.0 or root_left > 0.0:
		return
	var dir := to - position
	dir.y = 0.0
	if absf(angle_to(to)) > 0.6:
		return
	var land := position + dir.limit_length(clampf(v * 0.38, 0.7, 2.6))
	if passable(land):
		leap_to(land, 0.40, 0.32 + v * 0.03)
	nap = randf_range(0.08, 0.35) + 0.36


func leap_to(land: Vector3, dur: float, high: float) -> void:
	jump = {"from": position, "to": grounded(land), "t": 0.0, "dur": dur, "h": high}
	rig.airborne = true


func zone_of(k: String) -> Dictionary:
	for z in world.ZONES:
		if z.key == k:
			return z
	return {}


## Hunting grounds of the species within reach of its den. None: a creature of the wide map,
## which keeps to the country around its den instead of crossing it all.
func grounds() -> Array:
	return species.roam.filter(func(k): return near_den(zone_of(k)))


func near_den(z: Dictionary) -> bool:
	return not z.is_empty() and Vector2(z.center).distance_to(Vector2(den.x, den.z)) < 320.0


## A free place between `near` and `far` metres of `c`, away from the camp; `dir` first if given.
func country(c: Vector3, near: float, far: float, dir := Vector3.ZERO) -> Vector3:
	for i in 24:
		var a := randf() * TAU
		if dir != Vector3.ZERO:
			a = atan2(dir.z, dir.x) + (randf() - 0.5) * (0.5 + i * 0.25)
		var p := c + Vector3(cos(a), 0, sin(a)) * lerpf(near, far, randf())
		if passable(p) and Vector2(p.x, p.z).distance_to(world.terrain.CAMP) > 60.0:
			return grounded(p)
	return position


func spot_in(k: String, share := 0.7) -> Vector3:
	var z := zone_of(k)
	if not near_den(z):
		return country(den, 6.0, 55.0)
	for i in 14:
		var q: Vector2 = z.center + Vector2.from_angle(randf() * TAU) * z.radius * sqrt(randf()) * share
		var p := Vector3(q.x, 0, q.y)
		if passable(p):
			return grounded(p)
	return grounded(Vector3(z.center.x, 0, z.center.y))


# ---------------------------------------------------------------- quiet life

func tick_roam(dt: float) -> void:
	chirp -= dt
	if small and chirp <= 0.0:
		chirp = randf_range(5.0, 14.0)
		game.sfx(species.get("voice", "critter_chirp"), position, -14.0)
	if species.get("flying", false) and aloft:
		if goal == Vector3.INF:
			goal = spot_near(position)
		if land_at(goal, dt):
			goal = Vector3.INF
		return
	if goal == Vector3.INF:
		speed = move_toward(speed, 0.0, dt * 5.0)
		nap -= dt
		rig.base = chore(dt)
		if nap <= 0.0:
			if species.get("nocturnal", false) and clock > 25.0 and darkness() < 0.05 and gap() > 30.0 and position.distance_to(den) < 30.0:
				enter("sleep")
				return
			if not small and clock > 75.0:
				zone = species.roam[randi() % species.roam.size()]
				clock = 0.0
			goal = spot_in(zone) if not small else around(position if position.distance_to(den) < 40.0 else den, 9.0)
			rig.base = {}
	elif travel(goal, pace("walk"), dt):
		goal = Vector3.INF
		nap = 50.0 if tryst else randf_range(3.0, 8.0)
		tryst = false
	if not small:
		Duel.seek(self, dt)
		if duel:
			return
	if sees():
		if species.get("temper", "") == "skittish":
			enter("flee")
			goal = away()
		else:
			notice()


## What an animal does when nothing presses it: grazes, ploughs, crunches stones, sorts its sand.
func chore(dt: float) -> Dictionary:
	var head_down := fmod(clock, 9.0) > 3.5
	var near := gap() < 80.0
	chirp -= dt
	match key:
		"couronne", "glaneur":
			return {"neck_p": -0.42 if head_down else 0.05, "head_p": 0.12}
		"broussard":
			if not head_down:
				return {"neck_p": 0.05, "head_p": 0.12}
			if near and chirp <= 0.0:
				chirp = 1.5
				fx.burst("mud", grounded(mouth()), -global_basis.z, 0.7)
				fx.burst("dust", grounded(mouth()), Vector3.UP, 0.5)
				game.sfx("beast_step", mouth(), -14.0)
			return {"neck_p": -0.58 + 0.10 * sin(clock * 2.1), "head_p": -0.05 + 0.16 * sin(clock * 2.1 + 0.6), "neck_y": 0.16 * sin(clock * 1.05), "y": -0.12}
		"mange_pierre":
			if not head_down:
				return {"neck_p": 0.05, "head_p": 0.10}
			if near and chirp <= 0.0:
				chirp = 1.1
				fx.burst("rock", grounded(mouth()), Vector3.UP, 0.45)
				game.sfx("beast_bite", mouth(), -14.0)
			return {"neck_p": -0.40, "head_p": -0.05, "mand": 0.26 + 0.24 * sin(clock * 5.7), "jaw": 0.25 + 0.2 * sin(clock * 5.7 + 1.0)}
		"porte_epave":                # the small claw carries sand to the mouth, which sorts it
			var k := 0.5 + 0.5 * sin(clock * 2.3)
			if near and k < 0.08 and chirp <= 0.0:
				chirp = 1.0
				fx.burst("grit", grounded(rig.at("cl_ha_l", Vector3(-0.8, 1.1, -3.2))), Vector3.UP, 0.4)
			return {"y": -0.16, "cl_y": lerpf(-0.80, 0.20, k), "cl_z": lerpf(-0.05, 0.62, k), "cl_x": lerpf(0.0, 0.42, k), "cl_p": lerpf(-0.45, 0.35, k), "cl_w": lerpf(0.0, -0.5, k), "cl_o": 0.45 * (1.0 - k), "cr_y": -0.72, "cr_z": 0.15, "cr_o": 0.05}
	return {}


func around(c: Vector3, r: float) -> Vector3:
	for i in 10:
		var p := c + Vector3(randf_range(-r, r), 0, randf_range(-r, r))
		if passable(p):
			return grounded(p)
	return position


func away() -> Vector3:
	var d := (position - prey())
	d.y = 0.0
	d = d.normalized() if d.length() > 0.1 else Vector3.RIGHT
	for a in [0.0, 0.6, -0.6, 1.2, -1.2, 2.0]:
		for r in [22.0, 13.0]:
			var p: Vector3 = position + d.rotated(Vector3.UP, a) * r
			if passable(p):
				return grounded(p)
	return position


## Spots the hunter: a look, then a roar.
func notice() -> void:
	enter("alert")
	if small:
		for b in game.beasts:       # the pack wakes together
			if b != self and is_instance_valid(b) and b.get("small") and b.state == "roam" and b.position.distance_to(position) < 14.0 and b.species.get("temper", "") != "skittish":
				b.enter("alert")


func tick_alert(dt: float) -> void:
	speed = move_toward(speed, 0.0, dt * 9.0)
	rig.look = prey_body()
	face(prey(), species.turn * 0.8, dt)
	if small:
		if clock > 0.5:
			enter("combat")
		return
	if clock > 0.7 and rig.clip.is_empty():
		bellow(1.0)
		phase = 0
	if clock > 1.35 and phase == 0:
		phase = 1
		roar()
	if clock > 3.0:
		rig.stop()
		enter("combat")
		rest = 0.5
		if species.get("flying", false) and can_fly():
			take_off()


## Pose of the roar; the winged one rears and opens its wings.
func bellow(rate: float) -> void:
	if species.get("flying", false) and not aloft and not small:
		rig.play(Moves.ROAR_WINGS, rate)
		ev_spread([0.0, clock + 1.75 / rate])
	else:
		rig.play(Moves.ROAR, rate)


func roar() -> void:
	get_tree().call_group("fauna", "scare", position, 150.0)
	game.sfx("beast_roar", position + Vector3.UP * 2.0, 3.0)
	game.shake(0.35 * clampf(1.0 - hunter_gap() / 40.0, 0.0, 1.0))
	if not fx.quiet:
		fx.burst("breath", mouth(), rig.facing("head") * Vector3(0, 0, -1), 2.0)
	if hunter_gap() < 11.0 and hunter().y - position.y < 6.0:
		game.player.hurt(0.0, position, 3)
	seen_once = true


func tick_sleep(dt: float) -> void:
	speed = 0.0
	if species.get("nocturnal", false) and flee_step < FLEE_AT.size() and clock > 8.0 and darkness() > 0.25:
		enter("roam")
		return
	chirp -= dt
	if chirp <= 0.0:
		chirp = 4.2
		game.sfx("beast_snore", position, -6.0)
	if hp < max_hp * (FLEE_AT[2] + 0.05):
		hp += max_hp * 0.0012 * dt
	if gap() < 5.0 and prey_vel.length() > 5.5:
		notice()


func tick_flee(dt: float) -> void:
	if small:
		if travel(goal, pace("run"), dt, 1.5) or clock > 5.0:
			if gap() < 9.0 and clock > 2.0:
				enter("combat")       # cornered
			elif gap() > 18.0:
				enter("roam")
			else:
				goal = away()
		return
	if species.get("flying", false) and (aloft or can_fly()):
		if not aloft:
			take_off()
		var d := fly_to(goal, 9.0, 13.0, dt)
		if d < 5.0:
			arrive()
		return
	if travel(goal, pace("run") * 0.9, dt, 5.0) or clock > 40.0:
		arrive()


func arrive() -> void:
	if flee_step >= FLEE_AT.size() and gap() > 16.0:
		if aloft:
			land_at(position, 0.0)
		enter("sleep")
	elif gap() < 30.0 and not prey_safe():
		enter("combat")
		rest = 1.2
	else:
		enter("roam")


func run_away() -> void:
	flee_step += 1
	enter("flee")
	if grounds().is_empty():
		var dir := position - prey() if prey() != Vector3.INF else Vector3.ZERO
		if position.distance_to(den) > 130.0:      # never led astray: the next flight brings it home
			dir = den - position
		dir.y = 0.0
		goal = country(position, 85.0, 125.0, dir.normalized())
	else:
		var to: String = species.nest if flee_step >= FLEE_AT.size() else species.roam[flee_step % species.roam.size()]
		if zone_at(position) == to:
			to = species.roam[(flee_step + 1) % species.roam.size()]
		zone = to
		goal = spot_in(to, 0.5)
	path_age = 9.0


func zone_at(p: Vector3) -> String:
	for z in world.ZONES:
		if Vector2(p.x, p.z).distance_to(z.center) < z.radius * 1.2:
			return z.key
	return ""


# ---------------------------------------------------------------- the fight

func tick_combat(dt: float) -> void:
	var d := gap()
	if distracted > 0.0 and not aloft:
		dazed(dt)
		return
	rig.look = prey_body()
	lost = lost + dt if d > 65.0 or prey_safe() else 0.0
	if lost > 7.0 or d == INF:
		lost = 0.0
		enter("roam")
		return
	if not small and flee_step < FLEE_AT.size() and hp < max_hp * FLEE_AT[flee_step] and jump.is_empty() and fall <= 0.0:
		run_away()
		return
	if not small and not enraged and tired <= 0.0 and anger > max_hp * 0.15 and not aloft:
		wrath()
		bellow(1.25)
		roar()
		rest = 1.7
	rest -= dt
	if species.get("flying", false):
		if aloft:
			tick_air(dt)
			return
		ground_time += dt
		if ground_time > (13.0 if enraged else 18.0) and can_fly() and rest < 0.4:
			take_off()
			return
	if small and species.get("temper", "") == "skittish" and clock > 4.0:
		enter("flee")
		goal = away()
		return
	if rest <= 0.0 and jump.is_empty():
		var a := pick(d)
		if not a.is_empty():
			begin(a)
			return
	if rest < 1.0 and not small and jump.is_empty():      # a hunter who lingers at its back does not wait for his turn
		for m in moves:
			if m.get("behind", false) and usable(m, d):
				begin(m)
				return
	stalk(d, dt)


## Something flies at its eyes for a while (the owl): it forgets the hunter, shakes its head, snaps at it.
## An attack that has not struck yet is given up; false when it cannot be stopped now.
func distract(seconds: float) -> bool:
	if small or state in ["dead", "topple", "sleep", "flee"] or aloft or shut or hidden > 0.1 or not jump.is_empty():
		return false
	if state == "attack":
		if attack.has("script"):
			return false
		var first := INF
		for h in attack.get("hit", []):
			first = minf(first, h[0])
		for e in attack.get("ev", []):
			if not e[1] in ["sound", "paw", "inhale", "rattle", "charge", "bristle", "stoke"]:
				first = minf(first, e[0])
		if clock * tempo() > first - 0.12:
			return false
		release()
		finish(0.3)
	distracted = seconds
	return true


func dazed(dt: float) -> void:
	var t := distracted
	distracted -= dt
	speed = move_toward(speed, 0.0, dt * 9.0)
	if lure != Vector3.INF:
		rig.look = lure
		face(lure, species.turn * 0.55, dt)
	for at in [1.55, 0.95, 0.35]:
		if t > at and distracted <= at:
			rig.kick({"neck_y": 2.6 * (1.0 if randf() < 0.5 else -1.0), "neck_p": 1.4, "head_r": randf_range(-2.0, 2.0), "jaw": 5.0})
			game.sfx("beast_flinch", mouth(), -9.0)
	if distracted <= 0.0:
		lure = Vector3.INF
		rest = maxf(rest, 0.5)


## Holds the distance it likes, circling, always turned to the hunter.
func stalk(d: float, dt: float) -> void:
	var like: float = species.like
	strafe_t -= dt
	if strafe_t <= 0.0:
		strafe_t = randf_range(1.8, 4.0)
		strafe = -strafe if randf() < 0.6 else strafe
	if tired > 0.0:
		speed = move_toward(speed, 0.0, dt * 6.0)
		face(prey(), species.turn * 0.55, dt)
		return
	if d > like + 3.0:
		travel(prey(), pace("run") if d > like + 9.0 else lerpf(pace("walk"), pace("run"), 0.45), dt, like)
	elif d < like * 0.45:
		face(prey(), species.turn, dt)
		speed = 0.0
		advance(global_basis.z, pace("walk") * 0.8 * dt)
	else:
		speed = move_toward(speed, 0.0, dt * 6.0)
		if face(prey(), species.turn, dt) < 0.9 and key != "sauteur":
			advance(global_basis.x * strafe - global_basis.z * clampf((d - like) * 0.2, -0.5, 0.5), pace("walk") * 0.75 * dt)


func usable(m: Dictionary, d: float) -> bool:
	if cooldowns.get(m.id, 0.0) > 0.0 or d < m.near or d > m.far:
		return false
	if m.get("air", false) != aloft and (m.get("air", false) or aloft):
		return false
	if m.get("rage", false) and not enraged:
		return false
	if root_left > 0.4 and (m.has("script") or m.get("push", []).any(func(q): return q[2] > 8.0 or q[3] == "leap")):
		return false
	var part: String = m.get("part", "")
	if part == "tail" and severed or part == "wing" and broken.has("wing_l") and broken.has("wing_r") or broken.has(part):
		return false
	var a := absf(angle_to(prey()))
	if m.get("behind", false):
		return a > PI - float(m.arc)
	if a > m.arc:
		return false
	# a hunter perched out of reach is answered with what flies
	var high := prey_body().y - ground_y(position.x, position.z)
	if high > 5.0 and not m.get("air", false):
		return m.id in ["uproot", "volley", "seeds", "arc", "hurl", "mirror", "roots", "sling", "geyser", "spew", "rain_slag"]
	return true


func pick(d: float) -> Dictionary:
	var list := []
	var total := 0.0
	for m in moves:
		if usable(m, d):
			var w: float = m.weight * (0.35 if m.id == last_attack else 1.0)
			total += w
			list.append([m, w])
	var r := randf() * total
	for e in list:
		r -= e[1]
		if r <= 0.0:
			return e[0]
	return {}


func begin(m: Dictionary) -> void:
	close_jets()
	state = "attack"
	clock = 0.0
	attack = m
	last_attack = m.id
	cooldowns[m.id] = m.cool * (0.75 if enraged else 1.0)
	fired = 0
	turned = 0.0
	phase = 0
	mark_t = 0.0
	crash_left = 0.0
	spread_until = 0.0
	struck_player = {}
	rig.play(m.clip, tempo())
	if m.id in ["volley"] and model.mats.has("crystals") and not fx.quiet:
		charge_glass(1.0)


func tempo() -> float:
	var k := 1.0
	if enraged:
		k = 1.14
	elif tired > 0.0:
		k = 0.88
	return k * (1.0 - 0.10 * quench)


func finish(pause := -1.0) -> void:
	charge_glass(0.0)
	close_jets()
	furnace_goal = 0.0
	kindling = 0.0
	fin = false
	hidden = 0.0
	shut = false
	rig.sunk = 0.0
	spread_until = 0.0
	if pause < 0.0:
		pause = randf_range(0.9, 1.9)
		if enraged:
			pause = randf_range(0.35, 0.9)
		elif tired > 0.0:
			pause = randf_range(1.8, 2.8)
		if small:
			pause = randf_range(1.4, 3.2)
	state = "combat"
	clock = 0.0
	attack = {}
	rest = pause
	rig.stop()
	rig.base = pose("combat")


func tick_attack(dt: float) -> void:
	var m := attack
	var rate := tempo()
	var t0 := (clock - dt) * rate
	var t := clock * rate
	dt *= rate
	rig.look = prey_body()
	if not m.has("script"):
		speed = move_toward(speed, 0.0, dt * 14.0)
	for f in m.get("face", []):
		if t >= f[0] and t0 < f[1]:
			face(prey(), f[2], dt)
	for q in m.get("spin", []):
		if t >= q[0] and turned < 1.0:
			var k := smoothstep(q[0], q[1], t)
			rotation.y += (k - turned) * q[2]
			turned = k
	for q in m.get("push", []):
		if t >= q[0] and t0 < q[1]:
			push(q, t0, dt, rate)
	var evs: Array = m.get("ev", [])
	while fired < evs.size() and t >= evs[fired][0]:
		call("ev_" + evs[fired][1], evs[fired][2])
		fired += 1
		if state != "attack":
			return
	for i in m.get("hit", []).size():
		var h: Array = m.hit[i]
		if t >= h[0] and t0 < h[1] and not struck_player.has("w%d" % roundi(h[0] * 10)):
			var at := rig.at(h[2], Vector3(h[3][0], h[3][1], h[3][2]))
			if fx.touches(at, h[4]):
				struck_player["w%d" % roundi(h[0] * 10)] = true
				hurt_prey(h[5] * (0.5 if duel else 1.0), h[6])
			if duel and not struck_player.has("d%d" % roundi(h[0] * 10)) and duel.touch(self, at, h[4]):
				struck_player["d%d" % roundi(h[0] * 10)] = true
				duel.blow(self, h[5], h[6], at)
				if state != "attack":
					return
	if m.has("script"):
		call("script_" + m.script, t, dt)
	elif t >= m.dur:
		if enraged and randf() < m.get("chain", 0.0) and gap() > m.near * 0.6:
			cooldowns[m.id] = 0.0
			var again := m
			finish(0.0)
			begin(again)
		else:
			finish()


func power() -> float:
	return (1.18 if enraged else 1.0) * float(species.get("power", 1.0)) * (1.0 - 0.22 * quench)


func hurt_prey(damage: float, knock: int) -> void:
	if fx.strike_player(damage * power(), position + Vector3.UP, knock):
		struck.emit(attack.get("id", ""))
		game.sfx("beast_bite" if knock == 0 else "beast_slam", prey_body(), -4.0)


func push(q: Array, t0: float, dt: float, rate: float) -> void:
	var fwd := -global_basis.z
	match q[3]:
		"leap":
			if t0 < q[0]:
				var aim := prey() + prey_vel * 0.32
				var d := Vector3(aim.x - position.x, 0, aim.z - position.z)
				d = d.limit_length(minf(attack.far, d.length() + 0.4))
				d -= d.normalized() * minf((1.4 if not duel else 5.0) if not small else 0.3, d.length() * 0.5)
				var land := position + d
				var k := 1.0 if root_left <= 0.0 else 0.0
				while k > 0.0 and not passable(position + d * k):
					k = maxf(k - 0.1, 0.0)
				land = position + d * k
				leap_to(land, (q[1] - q[0]) / rate, 0.6 + d.length() * (0.10 if not small else 0.12))
		"side":
			if t0 < q[0]:
				strafe = 1.0 if randf() < 0.5 else -1.0
			advance(global_basis.x * strafe + fwd * 0.45, q[2] * dt)
		"back":
			advance(-fwd, q[2] * dt)
		_:
			var ease_in := clampf((t0 - q[0]) / 0.25 + 0.25, 0.25, 1.0)
			if duel and duel.pressed > 0.3:                    # chest against chest: the charge spends itself
				ease_in *= 0.15
			if not advance(fwd, q[2] * ease_in * dt) and crash_left > 0.0 and t0 > q[0] + 0.3:
				crash()
	crash_left -= dt


## Ran into a wall at full speed.
func crash() -> void:
	game.sfx("beast_slam", position, 2.0)
	game.shake(0.4 * clampf(1.0 - hunter_gap() / 30.0, 0.0, 1.0))
	fx.burst("rock", rig.at("head", Model.vec(model.info.mouth)), global_basis.z, 1.6)
	fx.burst("dust", rig.at("head", Model.vec(model.info.mouth)), Vector3.UP, 1.8)
	rig.kick({"z": 6.0, "pitch": 1.2, "neck_p": 4.0, "neck_y": 3.0})
	topple(3.2)


# ---------------------------------------------------------------- events of the attack tables

func ev_sound(n: String) -> void:
	if n == "critter_chirp":
		n = species.get("voice", n)
	game.sfx(n, position + Vector3.UP * 1.5, -8.0 if small else 0.0)


func ev_paw(i: int) -> void:
	var at := rig.legs[i].foot
	fx.burst("dust", at, global_basis.z, 1.0)
	fx.burst("mud", at, global_basis.z, 0.8)
	game.sfx("beast_step", at, -4.0)


func ev_crash_on(s: float) -> void:
	crash_left = s


func ev_skid(p: float) -> void:
	for i in 2:
		fx.burst("dust", rig.legs[i].foot, -global_basis.z, 1.6 * p)
		fx.burst("mud", rig.legs[i].foot, -global_basis.z, 1.2 * p)


func ev_land(p: float) -> void:
	fx.burst("dust", position, Vector3.UP, 1.4 * p)
	game.shake(0.25 * p * clampf(1.0 - hunter_gap() / 18.0, 0.0, 1.0))
	game.sfx("beast_step", position, -2.0)


func ev_wave(o: Dictionary) -> void:
	var at := grounded(global_transform * Vector3(o.at[0], 0, o.at[2]))
	fx.shockwave(at, o.reach, o.damage * power(), o.knock)
	fx.burst("dust", at, Vector3.UP, 2.4)
	fx.burst("rock", at, Vector3.UP, 1.2)
	game.sfx("shockwave", at, 0.0)
	game.shake(0.55 * clampf(1.0 - hunter_gap() / 34.0, 0.0, 1.0))


func ev_dig(i: int) -> void:
	var at: Vector3 = rig.legs[i].foot if key == "mange_pierre" else grounded(mouth())
	fx.burst("mud", at, global_basis.z, 1.3)
	fx.burst("dust", at, Vector3.UP, 1.0)
	game.sfx("burrow", at, -7.0)


## Velocity that lands a projectile on a moving target after `time` seconds.
func lob(from: Vector3, to: Vector3, time: float, g: float) -> Vector3:
	return (to - from) / time + Vector3.UP * 0.5 * g * time


func ev_clods(n: int) -> void:
	var from := mouth() + Vector3.UP * 0.4
	var body := prey_body()
	for i in n:
		var time := clampf(from.distance_to(body) / 19.0, 0.55, 1.5) + i * 0.04
		var spread := Vector3(randf_range(-1, 1), randf_range(-0.2, 0.5), randf_range(-1, 1)) * (0.5 if i == 0 else 1.0 + from.distance_to(body) * 0.10)
		fx.shot("clod", from, lob(from, body + prey_vel * time * 0.55 + spread, time, 14.0), 26.0 * power(), 1 if i == 0 else 0, {"burst": 1.2})
	fx.burst("mud", from, -global_basis.z, 2.0)
	fx.burst("leaf", from, -global_basis.z, 1.0)
	game.sfx("beast_swipe", from)


func charge_glass(v: float) -> void:
	if fx.quiet:
		return
	for k in ["crystals", "crest", "gem"]:
		if model.mats.has(k):
			model.mats[k].set_shader_parameter("charge", v)


func ev_rattle(_p: float) -> void:
	game.sfx("crystal_shot", position + Vector3.UP * 2.0, -8.0)
	rig.shiver = 1.1


func ev_shards(n: int) -> void:
	for i in n:
		var a := (i - (n - 1) * 0.5) / n
		var hold := func(): return rig.at("chest", Vector3(a * 2.6, 3.1 - absf(a) * 0.9, -0.5))
		var v := 25.0 + randf() * 2.0
		fx.shot("shard", hold.call(), Vector3(0, 0, -v), 22.0 * power(), 0, {"wait": 0.92 + i * 0.075, "aim": true, "carrier": hold, "life": 2.4, "stick": i % 2 == 0, "g": 0.6})


func ev_rain(o: Dictionary) -> void:
	var base := prey()
	for i in o.n:
		var at: Vector3
		if o.has("around"):
			var a: float = TAU * i / o.n
			at = position + Vector3(cos(a), 0, sin(a)) * float(o.around) * (1.0 if i % 2 == 0 else 1.55)
		elif o.get("chase", false):
			at = base + prey_vel * float(o.step) * i * 1.1 + (Vector3.ZERO if i == 0 else Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * float(o.spread) * 0.6)
		else:
			at = base + (Vector3.ZERO if i == 0 else Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * float(o.spread))
		fx.strike(o.kind, at, o.r, float(o.delay) + float(o.step) * i, o.damage * power(), o.get("knock", 0))


func ev_line(o: Dictionary) -> void:
	var dir := prey() - position
	dir.y = 0.0
	dir = dir.normalized() if absf(angle_to(prey())) < 0.8 else -global_basis.z
	for i in o.n:
		fx.strike(o.kind, position + dir * (float(o.get("from", 4.5)) + i * float(o.gap)), o.r, float(o.delay) + i * float(o.step), o.damage * power(), o.knock)


func ev_slam(p: float) -> void:
	var at := rig.legs[1].foot
	fx.burst("rock", at, Vector3.UP, 1.6 * p)
	fx.burst("dust", at, Vector3.UP, 2.0 * p)
	game.sfx("beast_slam", at, 0.0)
	game.shake(0.4 * clampf(1.0 - hunter_gap() / 22.0, 0.0, 1.0))


func ev_hoof(_p: float) -> void:
	ev_slam(0.7)
	game.sfx("roots", position, -4.0)


func ev_inhale(_n: int) -> void:
	game.sfx("pollen", mouth(), -4.0)


func ev_breath(o: Dictionary) -> void:
	for i in o.n:
		var a := lerpf(0.42, -0.42, i / float(o.n - 1))
		var dir := (-global_basis.z).rotated(Vector3.UP, a)
		fx.cloud(mouth() + dir * 1.5 - Vector3.UP * 1.2, 2.3, float(o.life) + i * 0.1, o.dps * power(), dir * float(o.speed) * (0.8 + 0.4 * randf()) + Vector3.DOWN * 1.4)
	game.sfx("pollen", mouth(), 0.0)


func ev_thorns(o: Dictionary) -> void:
	var skip := randf() * TAU            # one gap to run through, shifted from ring to ring
	for r in o.rings.size():
		var rad: float = o.rings[r]
		var n := int(rad * 1.5)
		for i in n:
			var a := TAU * i / n
			if absf(wrapf(a - skip - r * 0.9, -PI, PI)) < 0.62:
				continue
			fx.strike("root", position + Vector3(cos(a), 0, sin(a)) * rad, 1.75, 0.8 + float(o.step) * r, o.damage * power(), 1)


func ev_bloom(_n: int) -> void:
	game.sfx("pollen", position, -4.0)
	fx.burst("petal", rig.at("spine", Vector3(0, 3.8, 0.5)), Vector3.UP, 1.4)


func ev_seeds(n: int) -> void:
	for i in n:
		var from := rig.at("spine", Vector3(randf_range(-0.4, 0.4), 3.9, randf_range(-0.8, 1.4)))
		var up := Vector3(randf_range(-1, 1), 1.6, randf_range(-1, 1)).normalized()
		fx.shot("seed", from, up * 8.5, 30.0 * power(), 0, {"homing": 7.0, "life": 6.0, "wait": i * 0.12, "burst": 1.0, "blind": 4.8})


func ev_charge(_s: float) -> void:
	charge_glass(1.0)
	game.sfx("crystal_shot", mouth(), -6.0)
	if not fx.quiet:
		model.mats.body.set_shader_parameter("glow", 1.8)
		var t := create_tween()
		t.tween_interval(1.5)
		t.tween_callback(func(): if model.mats.has("body"): model.mats.body.set_shader_parameter("glow", 0.25))
		fx.flash(mouth(), Color(0.5, 0.75, 1.0), 3.0, 9.0, 1.0)


func ev_balls(o: Dictionary) -> void:
	for i in o.n:
		var hold := func(): return mouth()
		fx.shot("storm", mouth(), Vector3(0, 0, -float(o.speed)), o.damage * power(), 1, {"wait": 0.02 + i * float(o.step), "aim": true, "carrier": hold, "homing": o.homing, "life": 4.2, "burst": 1.6})


func ev_spread(o: Array) -> void:
	spread_until = o[1]
	rig.flap_phase = 0.222 if o[1] > 1.9 else 0.25     # the down strokes fall on the two gusts


func ev_gust(o: Dictionary) -> void:
	var fwd := -global_basis.z
	for i in 4:
		fx.burst("dust", position + fwd * (3.0 + i * 2.2), fwd * 2.0 + Vector3.UP * 0.2, 1.8)
	game.sfx("wing_flap", position + Vector3.UP * 2.0, 3.0)
	if gap() < o.reach and absf(angle_to(prey())) < 0.50 and prey_body().y - position.y < 7.0:
		hurt_prey(o.damage, 1)


func ev_grab(_n: int) -> void:
	held = true
	fx.burst("rock", grounded(mouth()), Vector3.UP, 1.4)
	var hold := func(): return rig.at("head", Vector3(0, 0.9, -4.0))
	fx.shot("boulder", hold.call(), Vector3.ZERO, 58.0 * power(), 2, {"wait": 9.0, "carrier": hold, "burst": 2.6, "life": 5.0})
	held = fx.shots.back()


func ev_hurl(_n: int) -> void:
	if held is Dictionary and held in fx.shots:
		var from: Vector3 = held.carrier.call()
		var to := prey_body()
		var time := clampf(from.distance_to(to) / 21.0, 0.6, 1.7)
		held.wait = 0.0
		held.v = lob(from, to + prey_vel * time * 0.6, time, 12.0)
		game.sfx("beast_swipe", from)
	held = null


func ev_shed(_p: float) -> void:
	fx.burst("rock", rig.at("spine", Vector3(0, 2.4, 0)), Vector3.UP, 2.4)
	fx.burst("dust", rig.at("spine", Vector3(0, 2.2, 0)), Vector3.UP, 2.4)


# ---------------------------------------------------------------- the borrowed wreck (Porte-Épave)

const TIP := Vector3(0.88, 1.09, -3.85)        # end of the great claw, rest pose
const SAND := Color(0.86, 0.76, 0.56)
const WATER_TINT := Color(0.62, 0.86, 0.90)
const TURN := 10.6                              # metres covered by one turn of the wheelhouse on itself


func ev_scoop(p: float) -> void:
	var at := grounded(rig.at("cl_ha_r", TIP))
	fx.burst("sand", at, -global_basis.z, 1.2 * p)
	fx.burst("grit", at, Vector3.UP, 1.4 * p)
	game.sfx("beast_step", at, -5.0)


func ev_smash(o: Dictionary) -> void:
	var at := grounded(rig.at("cl_ha_r", TIP))
	fx.shockwave(at, o.reach, o.damage * power(), o.knock, 13.0, SAND, 1.0, "sand")
	fx.burst("sand", at, Vector3.UP, 3.0)
	fx.burst("grit", at, Vector3.UP, 2.6)
	fx.burst("rock", at, Vector3.UP, 0.9)
	game.sfx("beast_slam", at, 2.0)
	game.shake(0.5 * clampf(1.0 - hunter_gap() / 26.0, 0.0, 1.0))


func ev_sling(n: int) -> void:
	var from := rig.at("cl_ha_r", TIP)
	var body := prey_body()
	var side := (body - from).cross(Vector3.UP).normalized()
	for i in n:
		var time := clampf(from.distance_to(body) / 19.0, 0.55, 1.5) + i * 0.05
		var off := Vector3.ZERO if i == 0 else side * (i * 0.5 + 0.5) * (1.0 if i % 2 == 0 else -1.0) * 1.35 + Vector3(randf_range(-1, 1), randf_range(-0.2, 0.6), randf_range(-1, 1))
		fx.shot("sand", from, lob(from, body + prey_vel * time * 0.5 + off, time, 14.0), 27.0 * power(), 1 if i == 0 else 0, {"burst": 1.2})
	fx.burst("sand", from, -global_basis.z, 2.6)
	fx.burst("grit", from, -global_basis.z, 2.4)
	game.sfx("beast_swipe", from)


## Small creatures: claws scraping the ground, a handful of sand in the face, filings that stand and spark.
func ev_scratch(p: float) -> void:
	fx.burst("sand" if key == "pinceur" else "dust", grounded(mouth()), Vector3.UP, p * 0.6)


func ev_flick(n: int) -> void:
	var from := rig.at("cl_ha_r", Vector3(0.30, 0.44, -1.30))
	var body := prey_body()
	var side := (body - from).cross(Vector3.UP).normalized()
	for i in n:
		var time := clampf(from.distance_to(body) / 13.0, 0.40, 1.0) + i * 0.04
		fx.shot("grains", from, lob(from, body + side * (i - (n - 1) * 0.5) * 0.7, time, 14.0), 8.0 * power(), 0, {"burst": 0.5})
	fx.burst("sand", from, -global_basis.z, 0.9)
	game.sfx("beast_swipe", from, -10.0)


func ev_bristle(p: float) -> void:
	rig.shiver = 0.5 * p
	kindling = 1.0
	fx.burst("spark", rig.at("spine", Vector3(0, 0.67, 0.08)), Vector3.UP, 0.35 * p)
	game.sfx("crystal_shot", position, -14.0)


func ev_crackle(o: Dictionary) -> void:
	kindling = 0.0
	fx.shockwave(position, o.reach, o.damage * power(), 0, 9.0, Color(0.55, 0.72, 1.0), 0.5, "spark")
	fx.burst("spark", rig.at("spine", Vector3(0, 0.67, 0.08)), Vector3.UP, 1.4)
	game.sfx("crystal_shatter", position, -10.0)


## Water kept in the hold, driven out through the funnel (or through the broken roof).
func ev_spout(p: float) -> void:
	var h: Dictionary = model.info.house
	var high := 1.6 if gone.has("roof") else 3.2
	var mouth_at := rig.at("house", Model.vec(h.floor) + Model.vec(h.axes[0]) * -0.64 + Model.vec(h.axes[1]) * high + Model.vec(h.axes[2]) * 0.74)
	for i in 3:
		fx.burst("spray", mouth_at + Vector3.UP * 1.6 * i, Vector3.UP, 3.2 * p)
		fx.burst("foam", mouth_at + Vector3.UP * 0.8 * i, Vector3.UP, 4.0 * p)
	game.sfx("splash", mouth_at, 2.0)
	rig.shiver = 0.8


func ev_surge(o: Dictionary) -> void:
	fx.shockwave(position, o.reach, o.damage * power(), o.knock, 13.0, WATER_TINT, 1.0, "spray")
	for i in 5:
		var at := grounded(position + Vector3(0, 0, 2.2).rotated(Vector3.UP, i * TAU / 5.0))
		fx.burst("spray", at, Vector3.UP, 1.6)
		fx.burst("foam" if i % 2 == 0 else "sand", at, Vector3.UP, 1.8)
	game.sfx("shockwave", position, 0.0)
	game.sfx("splash", position, 2.0)
	game.shake(0.55 * clampf(1.0 - hunter_gap() / 34.0, 0.0, 1.0))


## Heart of the wheelhouse, in the world.
func hold_center() -> Vector3:
	var h: Dictionary = model.info.house
	return rig.at("house", Model.vec(h.floor) + Model.vec(h.axes[1]) * float(h.half[1]))


## Draws its limbs in, then rolls over and over like a crate thrown down a beach.
func script_tumble(t: float, dt: float) -> void:
	var rate := tempo()
	match phase:
		0:
			if rig.clip.is_empty():
				rig.play(Moves.TUCK, rate)
			face(prey(), 3.2, dt)
			speed = 0.0
			if t > 0.95 and t - dt <= 0.95:
				rig.kick({"ho_p": 2.2})
				fx.burst("sand", position, Vector3.UP, 2.0)
				game.sfx("beast_slam", position, -4.0)
			if t > 1.35:
				phase = 1
				mark_t = 0.0
				toll = 0.0
				var turns := clampf(roundf((gap() + 4.5) / TURN), 1.0, 2.0)
				spot = Vector3(turns * TURN, 0, 0)
		1:
			var left := spot.x - mark_t
			speed = minf(move_toward(speed, 15.0 if enraged else 13.2, dt * 17.0), 1.6 + left * 3.0)
			if gap() > 4.0 and left > 5.0:
				face(prey(), 0.60, dt)
			var was := position
			if not advance(-global_basis.z, speed * dt) and mark_t > 1.5:
				crash()
				return
			mark_t += maxf(Vector2(position.x - was.x, position.z - was.z).length(), 0.3 * speed * dt)
			rig.tumble = TAU * mark_t / TURN
			toll -= dt
			if toll <= 0.0:
				toll = 0.10
				fx.burst("sand", grounded(position), global_basis.z, 1.7)
				fx.burst("grit", grounded(position), global_basis.z, 1.2)
			if fmod(mark_t, TURN * 0.25) < speed * dt:           # each side of the box hits the ground
				game.sfx("beast_slam", position, -3.0)
				game.shake(0.35 * clampf(1.0 - hunter_gap() / 20.0, 0.0, 1.0))
				fx.burst("rock", grounded(position), Vector3.UP, 0.6, Color(0.34, 0.17, 0.09))
			if speed > 3.5 and not struck_player.has("tumble") and fx.touches(hold_center(), 1.75):
				struck_player["tumble"] = true
				hurt_prey(60.0, 2)
			if left < 0.12:
				phase = 2
				rig.tumble = 0.0
				speed = 0.0
				mark_t = t
				rig.play([[0.35, Moves.SHUT], [1.1, {"y": -0.35, "roll": 0.10, "ears": -0.5, "cr_y": 0.2}], [1.5, {"y": -0.15, "roll": -0.09, "ears": -0.3}], [2.2, {}]], rate)
		2:              # giddy
			rig.base = pose("combat")
			if t > mark_t + 2.2:
				finish()


## Shuts itself in and spits water through the windows. What is seen of it at the door is soft:
## hit it there and it gives up early.
func script_bunker(t: float, dt: float) -> void:
	var rate := tempo()
	match phase:
		0:
			if rig.clip.is_empty():
				rig.play([[0.70, Moves.SHUT], [9.0, Moves.SHUT]], rate)
			face(prey(), 2.2, dt)
			if t > 0.85:
				phase = 1
				shut = true
				toll = damaged.get("under", 0.0)
				spout_t = 0.7
				fx.burst("sand", position, Vector3.UP, 1.8)
				game.sfx("beast_slam", position, -2.0)
		1:
			face(prey(), 0.5, dt)
			spout_t -= dt
			if spout_t <= 0.0:
				spout_t = 1.25
				jets(3)
			if damaged.get("under", 0.0) - toll > max_hp * 0.011:
				opened = 2.6
				anger += max_hp * 0.02
				flinch(2.3)
				return
			if t > 5.0:
				phase = 2
				mark_t = t
				game.sfx("beast_charge", position, 2.0)
				rig.play([[0.25, Moves.LOADED], [0.62, Moves.LOADED], [0.85, {"y": 0.30, "pitch": 0.15, "cr_x": 0.5, "cr_y": 0.7, "cr_w": -0.9, "cr_o": 1.0, "cl_x": -0.4, "cl_y": 0.6, "cl_w": 0.7, "ears": 1.0}], [1.3, {"y": -0.25}], [2.3, {}]], rate)
		2:
			rig.shiver = 0.9 if t < mark_t + 0.6 else rig.shiver
			if t > mark_t + 0.70 and shut:
				shut = false
				ev_surge({"reach": 11.0, "damage": 40.0, "knock": 2})
				if fx.touches(rig.at("chest", Vector3(0, 1.2, -0.6)), 3.0):
					hurt_prey(54.0, 2)
			if t > mark_t + 2.3:
				finish()


func jets(n: int) -> void:
	var h: Dictionary = model.info.house
	var from := rig.at("house", Model.vec(h.floor) + Model.vec(h.axes[1]) * 1.6 - Model.vec(h.axes[2]) * 1.5)
	var to := prey_body()
	for i in n:
		var off := Vector3.ZERO if i == 0 else (to - from).cross(Vector3.UP).normalized() * 2.2 * (1.0 if i == 1 else -1.0)
		var time := clampf(from.distance_to(to) / 17.0, 0.35, 1.2)
		fx.shot("jet", from, lob(from, to + prey_vel * time * 0.5 + off, time, 6.0), 21.0 * power(), 0, {"burst": 1.0, "life": 2.5, "wait": 0.02 + i * 0.12, "carrier": func(): return from})
	rig.kick({"ho_z": 1.5, "ho_p": 0.8})
	game.sfx("splash", from, 0.0)


# ---------------------------------------------------------------- the furnace (Braisard)

const HEAT := Color(1.0, 0.36, 0.08)
const KNOB := Vector3(0, 0.62, 5.40)           # slag boss of the tail, rest pose


func ev_sparks(p: float) -> void:
	fx.burst("ember", mouth(), rig.facing("head") * Vector3(0, 0.2, -1), p)


## The fire rises to its throat for `seconds`.
func ev_stoke(seconds: float) -> void:
	furnace_goal = 1.0
	charge_glass(0.8)
	fx.burst("ember", mouth(), Vector3.UP, 0.8)
	if not fx.quiet:
		get_tree().create_timer(seconds).timeout.connect(func(): if state != "attack" or attack.get("id", "") != "breath": furnace_goal = 0.0)


func ev_trail(seconds: float) -> void:
	trail_left = seconds
	trail_from = Vector3.INF


func ev_spew(o: Dictionary) -> void:
	var from := mouth()
	for i in 4:
		fx.burst("slag", from, rig.facing("head") * Vector3(randf_range(-0.2, 0.2), 0.6, -1), 1.6)
	fx.burst("flame", from, Vector3.UP, 1.2)
	fx.flash(from, HEAT, 4.0, 12.0, 0.6)
	game.sfx("erupt", from, -2.0)
	var base := prey()
	for i in o.n:
		var at: Vector3 = base + prey_vel * 0.25 * i + (Vector3.ZERO if i == 0 else Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * 5.0)
		fx.strike("slag", at, 1.8, 1.15 + 0.18 * i, float(o.damage) * power(), 1)


func ev_fournaise(o: Dictionary) -> void:
	furnace_goal = 0.0
	fx.shockwave(position, o.reach, o.damage * power(), 2, 13.0, HEAT, 1.0, "flame")
	for i in 8:
		var a := TAU * i / 8.0
		var at := grounded(position + Vector3(cos(a), 0, sin(a)) * 3.4)
		fx.burst("flame", at, Vector3(cos(a), 0.6, sin(a)), 1.8)
		fx.burst("slag", at, Vector3(cos(a), 1.0, sin(a)), 1.2)
	fx.burst("soot", focus_point(), Vector3.UP, 2.4)
	fx.flash(focus_point(), HEAT, 9.0, 22.0, 0.9)
	var skip := randf() * TAU
	for i in 7:
		var a := skip + TAU * i / 7.0
		fx.strike("slag", position + Vector3(cos(a), 0, sin(a)) * (6.5 if i % 2 == 0 else 10.0), 1.8, 0.95 + 0.10 * i, 34.0 * power(), 1)
	game.sfx("erupt", position, 3.0)
	game.shake(0.7 * clampf(1.0 - hunter_gap() / 34.0, 0.0, 1.0))


## Burnt out for a moment: dark, open to every blow.
func ev_spent(seconds: float) -> void:
	opened = maxf(opened, seconds)
	quench = maxf(quench, 0.45)
	fx.burst("steam", focus_point(), Vector3.UP, 1.6)
	game.sfx("pollen", mouth(), 0.0)


## Lifts the slag boss, whirls round and brings it down on the hunter.
func script_hammer(t: float, dt: float) -> void:
	var rate := tempo()
	match phase:
		0:
			if rig.clip.is_empty():
				strafe = 1.0 if angle_to(prey()) > 0.0 else -1.0
				rig.play([[0.55, {"y": -0.16, "pitch": -0.05, "tail_p": -1.5, "tail_c": -0.8, "neck_p": -0.08, "neck_y": 0.35 * strafe, "ears": 0.7}], [0.98, {"y": -0.24, "pitch": -0.08, "tail_p": -2.3, "tail_c": -1.2, "tail_y": -0.9 * strafe, "neck_y": 0.55 * strafe, "ears": 1.0, "jaw": 0.4}],
					[1.30, {"y": -0.10, "pitch": 0.05, "tail_p": -2.1, "tail_c": -0.8, "tail_y": 0.9 * strafe, "jaw": 0.8, "ears": 1.0}], [1.44, {"y": -0.22, "pitch": 0.10, "tail_p": 0.75, "tail_c": 0.5, "jaw": 1.0}], [2.3, {"y": -0.18, "pitch": 0.08, "tail_p": 0.70, "tail_c": 0.4, "neck_y": -0.4 * strafe}], [3.6, {}]], rate)
			if t < 0.95:
				rig.shiver = 0.3
			else:
				phase = 1
				turned = 0.0
				swing = wrapf(angle_to(prey() + prey_vel * 0.18) + PI, -PI, PI)      # the tail, not the head
				if absf(swing) < 0.5:
					swing = signf(swing if swing != 0.0 else 1.0) * absf(swing)
				spot = prey()
				game.sfx("beast_swipe", position, 2.0)
		1:
			var k := smoothstep(0.95, 1.40, t)
			rotation.y += (k - turned) * swing
			turned = k
			var d := clampf(Vector2(spot.x - position.x, spot.z - position.z).length(), 3.6, 9.0)
			advance(global_basis.z if t > 1.15 else Vector3.ZERO, clampf(d - 5.4, -2.0, 3.6) / 0.25 * dt)
			if not struck_player.has("sweep") and t > 1.10 and fx.touches(rig.at("tail6", KNOB), 1.0):
				struck_player["sweep"] = true
				hurt_prey(48.0, 2)
			if t > 1.42:
				phase = 2
				mark_t = 0.0
				var at := grounded(rig.at("tail6", KNOB))
				if not struck_player.has("sweep") and fx.touches(at + Vector3.UP * 0.6, 2.0):
					hurt_prey(62.0, 2)
				fx.shockwave(at, 9.0, 32.0 * power(), 2, 12.0, HEAT, 1.0, "ember")
				for i in 3:
					fx.burst("slag", at, Vector3.UP, 1.8)
				fx.burst("dust", at, Vector3.UP, 2.6)
				fx.burst("rock", at, Vector3.UP, 1.4)
				fx.cloud(at, 1.9, 5.0, 24.0 * power(), Vector3.ZERO, "fire")
				fx.scar(at, 2.2, Color(0.045, 0.035, 0.03))
				fx.flash(at + Vector3.UP, HEAT, 5.0, 13.0, 0.5)
				game.sfx("beast_slam", at, 3.0)
				game.shake(0.55 * clampf(1.0 - hunter_gap() / 26.0, 0.0, 1.0))
				rig.kick({"y": -1.6, "pitch": 0.8})
		2:              # the boss is stuck for a moment
			if t > attack.dur:
				finish()


## Breathes in, gills spread, then sweeps a tongue of flame from one side to the other.
func script_breath(t: float, dt: float) -> void:
	var rate := tempo()
	match phase:
		0:
			if rig.clip.is_empty():
				strafe = 1.0 if randf() < 0.5 else -1.0
				rig.play([[0.55, {"neck_p": 0.18, "pitch": 0.06, "z": 0.25, "jaw": 0.15, "ears": 1.1}], [1.10, {"neck_p": 0.26, "pitch": 0.10, "z": 0.45, "jaw": 0.25, "ears": 1.3, "chest_p": 0.05}], [1.32, {"neck_p": 0.24, "neck_y": 0.55 * strafe, "head_y": 0.15 * strafe, "z": 0.45, "jaw": 0.5, "ears": 1.3}],
					[1.50, {"neck_p": -0.12, "neck_y": 0.62 * strafe, "head_y": 0.20 * strafe, "z": -0.25, "jaw": 1.0, "ears": 1.0, "gaze": -1.0}], [2.95, {"neck_p": -0.12, "neck_y": -0.62 * strafe, "head_y": -0.20 * strafe, "z": -0.25, "jaw": 1.0, "ears": 1.0, "gaze": -1.0}], [3.2, {"neck_p": -0.05, "jaw": 0.4, "ears": 0.2}], [4.2, {}]], rate)
				furnace_goal = 1.0
			if t < 1.05:
				face(prey(), 1.9, dt)
			if t > 1.45:
				phase = 1
				spout_t = 0.0
				mark_t = 0.0
				toll = 0.0
				game.sfx("erupt", mouth(), 0.0)
				flame = fx.jet()
				jets_on = [fx.stream("ember", 70, 1.1, 15.0, 9.0, 0.04), fx.stream("soot", 26, 1.7, 11.0, 7.0, 0.8)]
		1:
			var k := clampf((t - 1.45) / 1.50, 0.0, 1.0)
			var a := lerpf(0.80, -0.80, k) * strafe
			var dir := (-global_basis.z).rotated(Vector3.UP, a)
			var long := 12.5 * (1.0 - 0.35 * quench) * smoothstep(0.0, 0.12, k)
			var from := mouth()
			spout_t -= dt
			var aim := Transform3D(Basis.looking_at(dir + Vector3.DOWN * 0.07, Vector3.UP), from + dir * 0.1)
			for j in jets_on:
				if j:
					j.global_transform = aim
			if flame:
				flame.global_transform = aim
				var fm := flame.material_override as ShaderMaterial
				fm.set_shader_parameter("reach", maxf(long, 0.5))
				fm.set_shader_parameter("power", 1.0 - 0.5 * quench)
				fm.set_shader_parameter("bend", 0.010 * strafe)
			if spout_t <= 0.0:
				spout_t = 0.09
				fx.flash(from + dir * randf_range(2.0, 7.0), HEAT, 1.7 - 1.1 * gloom, 13.0, 0.22)
			mark_t -= dt
			if mark_t <= 0.0 and k < 0.97:
				mark_t = 0.24
				toll += 1.0
				fx.cloud(grounded(position + dir * (6.0 + 2.6 * fmod(toll, 2.0))), 1.5, 4.5 * (1.0 - 0.5 * quench), 22.0 * power(), Vector3.ZERO, "fire")
			var to := prey_body() - from
			var flat := Vector3(to.x, 0, to.z)
			if flat.length() < long and absf(wrapf(atan2(-flat.x, -flat.z) - atan2(-dir.x, -dir.z), -PI, PI)) < 0.15 + 0.7 / maxf(flat.length(), 1.0) and absf(to.y) < 2.4 + flat.length() * 0.16:
				if not struck_player.has("fire"):
					struck_player["fire"] = true
					hurt_prey(46.0, 1)
			if k >= 1.0:
				phase = 2
				furnace_goal = 0.0
				close_jets()
		2:
			if t > attack.dur:
				finish()


func close_jets() -> void:
	if flame and is_instance_valid(flame):               # the root goes out first, the rest flies on
		var last := flame
		var fm := last.material_override as ShaderMaterial
		fx.fade(last, 0.6, func(k: float): fm.set_shader_parameter("tail", 14.0 * (1.0 - k)))
	flame = null
	for j in jets_on:
		if j and is_instance_valid(j):
			j.emitting = false
			fx.fade(j, 2.5)
	jets_on = []


## Melts its way into the ground: only the crest is left, cutting across the slag, twice; then it bursts out.
func script_plunge(t: float, dt: float) -> void:
	var rate := tempo()
	match phase:
		0:
			if rig.clip.is_empty():
				rig.play([[0.50, {"y": -0.20, "neck_p": 0.15, "jaw": 0.8, "ears": 1.0}], [0.95, {"pitch": 0.14, "neck_p": 0.25, "jaw": 1.0, "ears": 1.0}], [1.35, {"pitch": -0.20, "neck_p": -0.24, "jaw": 0.3, "ears": -0.3, "tail_p": -0.7}], [2.2, {"pitch": -0.06, "neck_p": -0.05, "tail_p": 0.2, "ears": -0.6}], [14.0, {"neck_p": -0.02, "ears": -0.6}]], rate)
				furnace_goal = 0.8
				charge_glass(1.0)
				fx.cloud(position, 3.0, 3.6, 26.0 * power(), Vector3.ZERO, "fire")
			if t > 0.7 and t - dt <= 0.7:
				fx.scar(position, 4.2, Color(0.10, 0.028, 0.010))
				game.sfx("erupt", position, -4.0)
			if t > 1.15:
				rig.sunk = minf(rig.sunk + dt * 1.9, 1.62)
				advance(-global_basis.z, 1.2 * dt)
				spout_t -= dt
				if spout_t <= 0.0:
					spout_t = 0.12
					fx.burst("slag", grounded(position + Vector3(randf_range(-1.6, 1.6), 0, randf_range(-1.6, 1.6))), Vector3.UP, 0.9)
					fx.burst("soot", position, Vector3.UP, 0.7)
			fin = rig.sunk > 0.95
			if t > 2.35:
				phase = 1
				toll = 0.0
				mark_t = t
				speed = 0.0
				game.sfx("burrow", position, 0.0)
		1:              # turns under the crust until the prey is ahead
			fin = true
			var off := face(prey() + prey_vel * 0.35, 3.0, dt)
			speed = move_toward(speed, 4.0, dt * 8.0)
			glide(speed, dt)
			if (off < 0.16 and t > mark_t + 0.65) or t > mark_t + 1.8:
				phase = 2
				mark_t = 0.0
				spot = Vector3(clampf(gap() + 7.5, 11.0, 26.0), 0, 0)
				struck_player.erase("fin")
				trail_from = Vector3.INF
				trail_left = 9.0
				game.sfx("beast_swipe", position, 0.0)
		2:              # the fin cuts straight across
			fin = true
			speed = move_toward(speed, 15.5 if enraged else 13.8, dt * 24.0)
			if gap() > 6.0:
				face(prey(), 0.42, dt)
			var free := glide(speed, dt)
			mark_t += speed * dt
			if not struck_player.has("fin") and fx.touches(grounded(position) + Vector3.UP * 0.5 - global_basis.z * 1.4, 1.35):
				struck_player["fin"] = true
				hurt_prey(46.0, 2)
			if mark_t > spot.x or not free:
				trail_left = 0.0
				toll += 1.0
				mark_t = t
				speed *= 0.5
				phase = 1 if toll < 2.0 else 3
				if phase == 3:
					spot = prey() + prey_vel * 0.45
					fx.strike("slag", around_reach(spot, 9.0), 3.0, 0.95, 60.0 * power(), 2)
					spot = around_reach(spot, 9.0)
		3:              # one last bubble, then the whole beast comes out
			fin = true
			speed = move_toward(speed, 0.0, dt * 30.0)
			face(spot, 6.0, dt)
			if t > mark_t + 0.42:
				phase = 5
				mark_t = t
				fin = false
				furnace_goal = 0.3
				rig.play([[0.12, {"pitch": 0.50, "neck_p": 0.22, "jaw": 1.0, "ears": 0.6, "tail_p": 0.5, "fl_y": 0.5, "fr_y": 0.5, "fl_z": -0.4, "fr_z": -0.4}], [0.34, {"pitch": 0.20, "neck_p": 0.15, "jaw": 1.0, "ears": 1.0, "tail_p": 0.2, "fl_y": 0.4, "fr_y": 0.4}], [0.52, {"pitch": -0.10, "y": -0.42, "jaw": 0.2}], [1.2, {"y": -0.32, "neck_p": -0.10, "jaw": 0.5, "ears": -0.2}], [2.2, {}]])
				leap_to(spot, 0.53, 2.3)
				for i in 3:
					fx.burst("slag", grounded(position), Vector3.UP, 2.2)
				fx.burst("flame", grounded(position), Vector3.UP, 2.2)
				fx.flash(position + Vector3.UP, HEAT, 6.0, 16.0, 0.6)
				game.sfx("erupt", position, 3.0)
				game.shake(0.6 * clampf(1.0 - hunter_gap() / 26.0, 0.0, 1.0))
		5:
			rig.sunk = move_toward(rig.sunk, 0.0, dt * 7.0)
			if t > mark_t + 0.55 and t - dt <= mark_t + 0.55:
				furnace_goal = 0.0
				charge_glass(0.0)
				fx.shockwave(grounded(position), 9.0, 30.0 * power(), 2, 13.0, HEAT, 1.5, "ember")
				ev_slam(1.2)
			if t > mark_t + 2.5:
				rig.sunk = 0.0
				finish()


## The point to land on, at most `far` metres away and on free ground.
func around_reach(p: Vector3, far: float) -> Vector3:
	var d := Vector3(p.x - position.x, 0, p.z - position.z).limit_length(far)
	var k := 1.0
	while k > 0.05 and not passable(position + d * k):
		k -= 0.12
	return grounded(position + d * maxf(k, 0.0))


## Moves under the crust, a wake of slag on both sides of the crest. False when it meets a wall.
func glide(v: float, dt: float) -> bool:
	var ok := advance(-global_basis.z, v * dt)
	spout_t -= dt
	if spout_t <= 0.0 and v > 1.0:
		spout_t = 0.07
		var at := grounded(position - global_basis.z * 1.8)
		fx.burst("slag", at, global_basis.z * 0.5 + global_basis.x * randf_range(-0.8, 0.8) + Vector3.UP, 0.5 + v * 0.05)
		fx.burst("ember", at, Vector3.UP, 0.7)
		if randf() < 0.3:
			fx.burst("soot", at, Vector3.UP, 0.8)
		if randf() < 0.2:
			game.sfx("burrow", at, -8.0)
	return ok


# ---------------------------------------------------------------- flight (Vouivre)

func can_fly() -> bool:
	return not (broken.has("wing_l") and broken.has("wing_r")) and hp > 0.0


func take_off() -> void:
	aloft = true
	air_time = 0.0
	air_damage = 0.0
	drift = -global_basis.z * 3.0
	fx.burst("dust", position, Vector3.UP, 2.6)
	game.sfx("wing_flap", position, 2.0)
	rig.kick({"y": -3.0, "pitch": 2.0})


## Steers towards a point at a height above the ground. Returns the distance left.
func fly_to(to: Vector3, high: float, v: float, dt: float) -> float:
	var d := Vector3(to.x - position.x, 0, to.z - position.z)
	var want := d.limit_length(v)
	drift = drift.move_toward(want, dt * 9.0)
	drift.y = 0.0
	position += drift * dt
	alt = move_toward(alt, high, dt * (5.5 if high > alt else 4.0))
	rig.flying = move_toward(rig.flying, 1.0, dt * 1.6)
	rig.flap_power = clampf(0.35 + (0.9 if high > alt + 0.5 else 0.0) + 0.5 * (1.0 - drift.length() / 14.0), 0.15, 1.15)
	if drift.length() > 2.0:
		var a := wrapf(atan2(-drift.x, -drift.z) - rotation.y, -PI, PI)
		rotation.y += clampf(a, -1.7 * dt, 1.7 * dt)
		rig.bank = lerpf(rig.bank, clampf(a * 0.9, -0.65, 0.65), 1.0 - exp(-3.0 * dt))
	wing_beat(dt)
	return d.length()


func hover(high: float, dt: float) -> void:
	drift = drift.move_toward(Vector3.ZERO, dt * 11.0)
	position += drift * dt
	alt = move_toward(alt, high, dt * 5.0)
	rig.flying = move_toward(rig.flying, 1.0, dt * 1.6)
	rig.flap_power = 0.95
	rig.bank = lerpf(rig.bank, 0.0, 1.0 - exp(-4.0 * dt))
	face(prey(), 2.4, dt)
	wing_beat(dt)


var beat := 0.0


func wing_beat(_dt: float) -> void:
	if rig.flap_phase < beat and rig.flap_power > 0.3:
		game.sfx("wing_flap", global_position, -5.0)
		if alt < 5.0:
			fx.burst("dust", grounded(position), Vector3.UP, 1.5)
	beat = rig.flap_phase


func land_at(to: Vector3, dt: float) -> bool:
	fly_to(to, 0.0, 9.0, dt)
	if alt < 0.6:
		rig.flying = move_toward(rig.flying, 0.0, dt * 3.0)
	if alt <= 0.02:
		aloft = false
		alt = 0.0
		ground_time = 0.0
		rig.snap()
		rig.kick({"y": -3.0})
		ev_land(1.4)
		return true
	return false


func tick_air(dt: float) -> void:
	air_time += dt
	var tired_wing := 0.55 if broken.has("wing_l") or broken.has("wing_r") else 1.0
	if phase == 7 or air_time > (30.0 if enraged else 24.0) * tired_wing:
		phase = 7
		var side := (position - prey())
		side.y = 0.0
		if land_at(spot_near(prey() + side.normalized() * 9.0), dt):
			phase = 0
			rest = 0.8
		return
	if rest <= 0.0 and alt > 5.0 and rig.flying > 0.95:
		var a := pick(gap())
		if not a.is_empty():
			begin(a)
			return
	var out := position - prey()
	out.y = 0.0
	out = out.normalized().rotated(Vector3.UP, 0.85 * strafe) * 17.0
	fly_to(prey() + out, 8.5 + sin(age * 0.6) * 1.5, 12.0, dt)


func spot_near(p: Vector3) -> Vector3:
	if passable(p):
		return p
	for r in [4.0, 8.0, 13.0]:
		for i in 8:
			var q: Vector3 = p + Vector3(cos(i * TAU / 8.0), 0, sin(i * TAU / 8.0)) * r
			if passable(q):
				return q
	return position


func script_hover(t: float, dt: float) -> void:
	hover(8.0, dt)
	if t > attack.dur:
		charge_glass(0.0)
		finish()


func script_dive(t: float, dt: float) -> void:
	if t < 1.55:
		hover(11.0, dt)
		spot = prey() + prey_vel * 0.25
		return
	if phase == 0:
		phase = 1
		var to := spot - position
		to.y = 0.0
		drift = to.normalized()
		mark_t = maxf((position + Vector3.UP * 0.0).distance_to(spot), 1.0)
		game.sfx("dive_screech", global_position, 0.0)
	if phase == 1:            # down the line
		position += drift * 27.0 * dt * 0.92
		var left := (spot - position)
		left.y = 0.0
		var k := clampf(1.0 - left.length() / mark_t, 0.0, 1.0)
		if left.dot(drift) <= 0.0:
			k = 1.0
		alt = lerpf(11.0, 0.9, k)
		rig.flap_power = 0.05
		rig.bank = 0.0
		rig.base = {"pitch": -0.62, "fold": 0.8, "tail_p": 0.1}
		rotation.y = atan2(-drift.x, -drift.z)
		if k >= 1.0 or t > 3.4:
			phase = 2
			mark_t = t
			rig.base = pose("combat")
			fx.burst("dust", grounded(position), drift, 2.8)
	elif phase == 2:          # skims the street, then climbs or lands
		var v := lerpf(24.0, 9.0, clampf((t - mark_t) / 0.7, 0.0, 1.0))
		position += drift * v * dt
		alt = maxf(alt, 0.9)
		if t > mark_t + 0.7:
			phase = 3
			drift = drift * 9.0
			if not enraged or randf() < 0.4:
				alt = 0.0
				aloft = false
				ground_time = 0.0
				rig.flying = 0.0
				rig.snap()
				rig.kick({"y": -4.0, "pitch": -2.0})
				ev_skid(1.6)
				finish(1.9)
				return
	elif t > attack.dur or phase == 3 and t > mark_t + 1.7:
		finish()
		return
	else:
		fly_to(position + drift, 7.0, 12.0, dt)
	if phase in [1, 2] and not struck_player.has("dive"):
		if fx.touches(rig.at("chest", Vector3(0, 2.0, -0.6)), 1.7) or fx.touches(rig.at("head", Vector3(0, 3.2, -3.2)), 1.0) or fx.touches(rig.at("w_up_l", Vector3(-1.6, 2.4, -0.3)), 1.1) or fx.touches(rig.at("w_up_r", Vector3(1.6, 2.4, -0.3)), 1.1):
			struck_player["dive"] = true
			hurt_prey(56.0, 2)


func script_strafe(t: float, dt: float) -> void:
	if t < 1.5:
		hover(9.0, dt)
		var to := prey() - position
		to.y = 0.0
		drift = to.normalized() * 2.0
		return
	if phase == 0:
		phase = 1
		drift = drift.normalized() * 15.0
		mark_t = 0.0
	position += drift * dt
	alt = move_toward(alt, 8.5, dt * 3.0)
	rig.flap_power = 0.45
	rotation.y = lerp_angle(rotation.y, atan2(-drift.x, -drift.z), 1.0 - exp(-4.0 * dt))
	wing_beat(dt)
	mark_t -= dt
	if mark_t <= 0.0 and t < 4.0:
		mark_t = 0.17
		var ahead := position + drift * 0.45
		fx.strike("bolt", ahead + Vector3(randf_range(-2.6, 2.6), 0, randf_range(-2.6, 2.6)), 2.0, 0.85, 36.0 * power(), 1)
	if t > attack.dur - 0.6:
		charge_glass(0.0)
		finish()


func drop_down(dt: float) -> void:
	fall += dt * 16.0
	alt -= fall * dt
	position += drift * dt * 0.5
	if alt <= 0.0:
		alt = 0.0
		fall = 0.0
		aloft = false
		rig.flying = 0.0
		position = grounded(position)
		rig.snap()
		fx.burst("dust", position, Vector3.UP, 3.2)
		fx.burst("rock", position, Vector3.UP, 1.4)
		game.sfx("beast_slam", position, 3.0)
		game.shake(0.5 * clampf(1.0 - hunter_gap() / 30.0, 0.0, 1.0))
	else:
		position.y = ground_y(position.x, position.z) + alt


# ---------------------------------------------------------------- burrowing (Mange-Pierre)

func script_burrow(t: float, dt: float) -> void:
	match phase:
		0:
			face(prey(), 0.8, dt)
			if t > 1.05:
				phase = 1
		1:
			rig.sunk = minf(rig.sunk + dt * 3.6, 3.7)
			advance(-global_basis.z, 1.6 * dt)
			mark_t -= dt
			if mark_t <= 0.0:
				mark_t = 0.14
				fx.burst("mud", position - global_basis.z * 1.5, Vector3.UP, 1.5)
				fx.burst("dust", position, Vector3.UP, 1.5)
			hidden = smoothstep(1.8, 3.2, rig.sunk)
			if rig.sunk >= 3.7:
				phase = 2
				mark_t = 0.0
				fx.scar(position, 2.6, Color(0.10, 0.075, 0.05))
		2:              # a furrow of dust betrays it
			hidden = 1.0
			rig.sunk = 3.7
			var to := prey() - position
			to.y = 0.0
			position += to.limit_length((11.5 if enraged else 9.5) * dt)
			if to.length() > 0.5:
				rotation.y = lerp_angle(rotation.y, atan2(-to.x, -to.z), 1.0 - exp(-4.0 * dt))
			mark_t -= dt
			if mark_t <= 0.0:
				mark_t = 0.10
				fx.burst("mud", grounded(position), Vector3.UP, 0.7)
				fx.burst("dust", grounded(position), Vector3.UP, 1.0)
				if randf() < 0.25:
					game.sfx("burrow", grounded(position), -6.0)
				game.shake(0.10 * clampf(1.0 - hunter_gap() / 14.0, 0.0, 1.0))
			if to.length() < 1.2 and t > 2.6 or t > 7.5:
				if not passable(position):
					position = grounded(spot_near(position))
				phase = 3
				mark_t = t
				fx.strike("rock", position, 3.5, 0.90, 58.0 * power(), 2)
				game.sfx("burrow", grounded(position), 2.0)
		3:
			hidden = 1.0
			game.shake(0.12 * dt * 30.0 * clampf(1.0 - hunter_gap() / 16.0, 0.0, 1.0))
			if t > mark_t + 0.90:
				phase = 4
				mark_t = t
				hidden = 0.0
				rig.sunk = 2.6
				rotation.y += angle_to(prey()) + 0.95 * strafe         # bursts out side-on: the flank and the jaws, not a wall of belly
				var behind := position + global_basis.z * 3.8          # the jaws come up on the marked spot, the body behind them
				if passable(behind):
					position = grounded(behind)
				rig.play([[0.10, {"pitch": 0.44, "jaw": 1.0, "mand": 0.8, "loose": 0.6, "fl_y": 0.8, "fr_y": 0.8, "neck_p": 0.3}], [0.42, {"pitch": 0.52, "jaw": 1.0, "mand": 0.9, "loose": 0.6, "fl_y": 1.2, "fr_y": 1.1, "neck_p": 0.35}], [0.75, {"pitch": 0.38, "jaw": 0.7, "fl_y": 0.9, "fr_y": 0.8}], [1.0, {"pitch": -0.06, "y": -0.35}], [2.0, {"y": -0.28, "jaw": 0.6, "neck_p": -0.15}], [2.7, {}]])
				game.sfx("erupt", position, 3.0)
				game.shake(0.7 * clampf(1.0 - hunter_gap() / 26.0, 0.0, 1.0))
				for i in 3:
					fx.burst("rock", position + Vector3(randf_range(-1.5, 1.5), 0.3, randf_range(-1.5, 1.5)), Vector3.UP, 2.4)
				fx.burst("dust", position, Vector3.UP, 3.4)
				fx.scar(position, 3.8, Color(0.10, 0.075, 0.05))
		4:
			rig.sunk = move_toward(rig.sunk, -0.35 if t < mark_t + 0.45 else 0.0, dt * 14.0)
			if t > mark_t + 0.98 and t - dt <= mark_t + 0.98:
				ev_slam(1.2)
			if t > mark_t + 2.9:
				rig.sunk = 0.0
				finish()


# ---------------------------------------------------------------- blows taken

func hitboxes() -> Array:
	return boxes


func place_boxes() -> void:
	boxes = []
	if hidden > 0.5:
		return
	if fin:                           # gliding under the slag: nothing but the crest to shoot at
		if not broken.has("crest"):
			boxes.append({"part": "crest", "center": grounded(position) + Vector3.UP * 0.55 - global_basis.z * 1.6, "radius": 0.85})
		return
	if shut:                          # the door, low in front, between the claw and the sand
		boxes.append({"part": "under", "center": rig.at("chest", Vector3(-0.42, 1.55, -1.75)), "radius": 0.62})
	for h in model.info.hits:
		var part: String = h.part
		if shut and part in ["under", "head", "antennas"]:
			continue
		var d: Dictionary = species.parts.get(part, {})
		if d.has("hidden") and not broken.has(d.hidden):
			continue
		if gone.has(h.bone) or broken.has(part) and part in ["shell", "bush", "crystals", "crest", "antennas", "plates"] or severed and part == "tail" and h.bone in ["tail3", "tail4", "tail5", "tail6"]:
			continue
		var c := rig.at(h.bone, Model.vec(h.at))
		if part.begins_with("wing") and rig.wide() < 0.5:      # folded: the spheres gather along the arm
			c = rig.at("w_lo_l" if part == "wing_l" else "w_lo_r", Vector3((-1.9 if part == "wing_l" else 1.9), 2.5, -0.4)).lerp(c, 0.35)
		boxes.append({"part": part, "center": c, "radius": float(h.r) * (1.0 if not part.begins_with("wing") or rig.wide() > 0.5 else 0.7)})


func body_circles() -> Array:
	var out := []
	if hidden > 0.5 or alt > 2.5 or state == "dead" and small:
		return out
	for c in model.info.circles:
		var p := rig.at(c.bone, Vector3(c.at[0], model.origin[model.bones[c.bone]].y, c.at[2]))
		out.append(Vector3(p.x, p.z, float(c.r)))
	return out


func focus_point() -> Vector3:
	if hidden > 0.5:
		return grounded(position)
	var b: String = model.info.spine[model.info.spine.size() - 1]
	return rig.at(b, model.origin[model.bones[b]])


func parts_status() -> Array:
	var out := []
	for k in species.parts:
		var d: Dictionary = species.parts[k]
		if d.has("brk") or d.has("sever"):
			out.append({"name": k, "label": d.label, "broken": broken.has(k) or k == "tail" and severed})
	return out


## Conditions laid by the techniques of the hunters (abilities.gd). Small creatures take them
## whole; a large one gets used to each of them, so that none can be chained for ever.
##   root    the feet stay where they are, it still bites and turns
##   slow    its whole time runs slower
##   freeze  it stops dead (and falls if it was flying)
##   mark    the shot opens its weak points; abilities.gd already multiplies those, so only the
##           blows elsewhere gain something here
##   burn    abilities.gd deals the damage; here the creature shakes and loses its temper
func apply_status(name: String, strength: float, seconds: float) -> void:
	if state == "dead" or hidden > 0.5 or seconds <= 0.0:
		return
	if duel:
		duel.stop("", self)
	var keep := 1.0
	if not small and wards.has(name):
		keep = pow(0.55, wards[name])
	match name:
		"root":
			var time := seconds * (1.0 if small else 0.7) * keep
			if aloft or time < 0.35 or root_left > 0.0:
				return
			root_left = time
			wards.root += 1.0
			speed = 0.0
		"slow":
			var k := clampf(strength, 0.0, 1.0) * (0.8 if small else 0.6 * maxf(keep, 0.25))
			slow = maxf(slow, k) if slow_left > 0.0 else k
			slow_left = maxf(slow_left, seconds)
		"freeze":
			var time := seconds * (1.0 if small else 0.65) * keep
			if time < 0.3 or frozen > 0.0:
				return
			wards.freeze += 1.0
			if aloft:                   # ice on the wings: it drops like a stone
				knock_down(3.5)
			else:
				frozen = time
		"mark":
			marked = maxf(marked, seconds)
		"burn":
			burning = maxf(burning, seconds)
			burn_level = clampf(strength, 0.0, 1.0)
			anger += max_hp * 0.002 * burn_level


## The hunter turned a blow aside: the creature reels, wide open.
func parried() -> void:
	if state == "dead" or state == "topple" or hidden > 0.5:
		return
	opened = 2.4
	if aloft:                          # its dive or its breath is spoiled, it climbs away
		release()
		rig.kick({"pitch": 2.5, "roll": 2.0 * strafe, "neck_y": 3.0 * strafe})
		phase = 0
		finish(2.2)
		return
	jump = {}
	rig.airborne = false
	position = grounded(position)
	flinch(1.9)


func poise() -> float:
	return float(species.poise) * (1.0 + 0.18 * mini(flinches, 8)) * (1.35 if enraged else 1.0)


func take_hit(part: String, damage: float, point: Vector3, info: Dictionary) -> Dictionary:
	var out := {"damage": 0, "weak": false, "broken": "", "severed": false}
	if state == "dead" or hidden > 0.5:
		return out
	if duel:
		duel.stop("", self)
	var d: Dictionary = species.parts.get(part, species.parts.body)
	var kind: String = info.get("kind", "shot")
	var mult: float = d.mult
	if d.has(kind):
		mult = d[kind]
	var weak: bool = d.get("weak", false)
	if weak:
		mult *= float(info.get("weak_mult", 1.6))
	var lingering: bool = info.get("dot", false)          # flames, thorns: no jolt, no cry
	if state == "sleep" and not lingering:
		mult *= 2.0
	elif state == "topple":
		mult *= 1.15
	if opened > 0.0:
		mult *= 1.25
	if marked > 0.0 and not weak:
		mult *= 1.12
	mult *= 1.0 + 0.22 * quench               # wet slag is brittle
	if shut and not weak:                    # rust and copper: it rings, nothing goes through
		mult *= 0.07
		weak = false
		if not lingering:
			fx.burst("spark", point, (prey_body() - point).normalized(), 0.6, Color(1.0, 0.72, 0.40))
	var amount := maxf(damage * mult, 1.0)
	out.damage = roundi(amount)
	out.weak = weak
	hp -= amount
	if not lingering:
		flash = minf(1.0, flash + clampf(amount / (max_hp * 0.006), 0.10, 0.7))
	anger += amount
	damaged[part] = damaged.get(part, 0.0) + amount
	var from: Vector3 = info.get("dir", (point - prey_body()).normalized())
	if hp <= 0.0:
		die(from)
		return out
	if not lingering:
		rig.hit(from, clampf(amount / (max_hp * 0.008) + float(info.get("stagger", 6.0)) * 0.004, 0.03, 0.8) if not small else 0.8)
	var need: float = d.get("brk", 0.0)
	if need > 0.0 and not broken.has(part):
		if part in ["shell", "plates"]:
			crack_shell(damaged[part] / need)
		if damaged[part] >= need:
			break_part(part, d, point, from)
			out.broken = d.label
	if d.has("sever") and not severed and damaged[part] >= d.sever:
		sever_tail()
		out.severed = true
		out.broken = d.label
	# reactions
	if small:
		if state in ["roam", "alert", "sleep"]:
			enter("flee" if species.get("temper", "") == "skittish" else "combat")
			goal = away() if state == "flee" else goal
		if amount > max_hp * 0.3 and not lingering and jump.is_empty() and state != "topple":
			flinch(0.7, info.get("silent", false))
		return out
	if d.get("leg", false) and not shut:
		leg_damage += amount
	if aloft:
		air_damage += amount
	if not lingering:
		stagger += float(info.get("stagger", 6.0)) * (1.25 if info.get("tech", false) else 1.0) + amount * 300.0 / max_hp
	if state in ["roam", "sleep"]:
		notice()
		clock = 0.65
	elif out.broken != "":
		if aloft and d.get("wing", false):
			knock_down()
		elif state != "topple" and jump.is_empty() and hidden < 0.1 and not aloft:
			if d.get("wing", false):
				topple(4.6)            # a wing is also a front leg
			else:
				flinch()
	elif aloft and air_damage > max_hp * 0.075:
		knock_down()
	elif not aloft and leg_damage > max_hp * (0.055 + 0.02 * topples) and jump.is_empty() and state != "topple" and phase != 4 and not shut and rig.tumble == 0.0:
		leg_damage = 0.0
		topple(5.2)
	elif stagger > poise() and state in ["combat", "attack", "alert"] and jump.is_empty() and not aloft and not shut and rig.tumble == 0.0:
		flinch(0.95, info.get("silent", false))
	return out


## Reels for `seconds`; the attack under way is lost.
func flinch(seconds := 0.95, quietly := false) -> void:
	if state == "topple" or state == "dead":
		return
	mark_t = seconds
	stagger = 0.0
	flinches += 1
	release()
	state = "flinch"
	clock = 0.0
	attack = {}
	var k := seconds / 0.95
	rig.play([[0.12, {"neck_p": 0.35, "head_r": 0.5 * strafe, "neck_y": 0.4 * strafe, "y": -0.18 * rig.S * 0.6, "pitch": 0.08, "jaw": 0.9, "z": 0.25 * rig.S * 0.6, "lid": 0.8}], [0.45 * k, {"neck_p": 0.1 - 0.35 * (k - 1.0), "neck_y": -0.3 * strafe, "head_r": -0.25 * strafe, "jaw": 0.5, "y": -0.1 * k * rig.S * 0.8, "z": 0.15, "lid": 0.4}], [seconds, {}]])
	if not quietly:
		game.sfx("beast_flinch" if not small else species.get("voice", "critter_chirp"), position, 0.0)


func release() -> void:
	charge_glass(0.0)
	close_jets()
	furnace_goal = 0.0
	kindling = 0.0
	trail_left = 0.0
	fin = false
	if held is Dictionary and held in fx.shots:
		held.wait = 0.0
		held.v = Vector3.DOWN
		held.damage = 0.0
	held = null
	shut = false
	rig.sunk = 0.0
	hidden = 0.0
	spread_until = 0.0


func tick_flinch(dt: float) -> void:
	speed = move_toward(speed, 0.0, dt * 14.0)
	if clock > mark_t:
		finish(randf_range(0.3, 0.8))


func topple(seconds: float) -> void:
	if state == "dead":
		return
	release()
	topples += 1
	state = "topple"
	clock = 0.0
	mark_t = seconds
	attack = {}
	speed = 0.0
	var s := 1.0 if strafe > 0.0 else -1.0
	lie_down(s, 0.75, {"jaw": 0.7, "neck_p": 0.15, "tail_y": 0.8 * s})
	game.sfx("beast_topple", position, 2.0)
	game.shake(0.3 * clampf(1.0 - hunter_gap() / 24.0, 0.0, 1.0))


## On its flank, legs off the ground.
func lie_down(s: float, seconds: float, more := {}) -> void:
	var side: Array = Moves.POSES[key].side
	var p := {"roll": side[0] * s, "y": side[1], "loose": 1.0, "fl_y": 0.12 * rig.S, "hr_y": 0.18 * rig.S, "hl_z": 0.12 * rig.S, "fr_z": -0.10 * rig.S, "neck_y": 0.2 * s, "gaze": -1.0}
	p.merge(more, true)
	var half := p.duplicate()
	half.roll *= 0.25
	half.y = side[1] * 0.6 - 0.1
	half.loose = 0.2
	rig.play([[seconds * 0.45, half], [seconds, p]])
	rig.base = p


func tick_topple(dt: float) -> void:
	if fall > 0.0:
		drop_down(dt)
		clock = 0.0
		return
	if clock > 0.7 and clock - dt <= 0.7:
		fx.burst("dust", focus_point(), Vector3.UP, 2.4)
		game.sfx("beast_slam", position, 0.0)
	var left := mark_t - clock
	if left > 0.8:                 # struggles to get up
		var k := sin(clock * 7.0)
		rig.kick({"fl_z": k * 5.0 * dt * rig.S, "hr_z": -k * 6.0 * dt * rig.S, "hl_y": cos(clock * 6.0) * 5.0 * dt * rig.S, "neck_p": sin(clock * 3.0) * 1.2 * dt, "roll": sin(clock * 5.0) * 1.0 * dt})
	elif not rig.base.is_empty() and rig.base.get("loose", 0.0) > 0.0:
		rig.stop()
		rig.base = pose("combat")
	if left <= 0.0:
		finish(0.6)


## Shot out of the sky.
func knock_down(seconds := 6.5) -> void:
	air_damage = 0.0
	fall = 0.1
	phase = 0
	topple(seconds)


func break_part(part: String, d: Dictionary, point: Vector3, from: Vector3) -> void:
	broken[part] = true
	var at := point
	match part:
		"tusks":
			for k in ["tusks", "tusks_up"]:
				model.snap_horn(k)
			fx.burst("rock", at, from, 1.4, Color(0.72, 0.64, 0.48))
		"bush":
			wither()
			if model.meshes.has("heart"):
				model.meshes.heart.visible = true
			fx.burst("leaf", at, Vector3.UP, 2.2)
			fx.burst("sap", at, Vector3.UP, 1.6)
		"crest", "crystals":
			hide_mesh(part)
			fx.burst("glass", at, Vector3.UP, 2.4)
			fx.burst("glass", at, from, 1.8)
		"antler_l", "antler_r":
			model.lop(part)
			cut("bloom_" + part[-1], 0.33)
			fx.burst("bark", at, from, 2.0)
			fx.burst("petal", at, Vector3.UP, 2.2)
		"flowers":
			wither()
			fx.burst("petal", at, Vector3.UP, 2.6)
			fx.burst("sap", at, Vector3.UP, 1.4)
		"wing_l", "wing_r":
			if model.mats.has(part):
				model.mats[part].set_shader_parameter("torn", 1.0)
			fx.burst("leaf", at, from, 1.6, Color(0.30, 0.36, 0.36))
			fx.burst("sap", at, from, 1.4, Color(0.30, 0.45, 0.60))
		"head":
			hide_mesh("gem")
			model.snap_horn("horns")
			fx.burst("glass", at, from, 1.8, Color(0.4, 0.65, 1.0))
			fx.flash(at, Color(0.5, 0.75, 1.0), 8.0, 14.0, 0.4)
		"mandibles":
			model.snap_horn("mandible_l")
			model.snap_horn("mandible_r")
			fx.burst("rock", at, from, 1.6, Color(0.55, 0.47, 0.36))
		"shell", "plates":
			crack_shell(1.0)
			fx.burst({"porte_epave": "spray", "braisard": "slag"}.get(key, "sap"), at, Vector3.UP, 1.8)
		"pincer":                      # the moving finger comes off
			rig.cuts.append(model.bones["cl_fi_r"])
			drop_limb(["cl_fi_r"], ["body", "hair"], from)
			fx.burst("rock", at, from, 1.6, Color(0.42, 0.20, 0.10))
			fx.burst("sap", at, from, 1.2, Color(0.30, 0.42, 0.44))
		"antennas":
			cut("whiskers", 0.21)
			fx.burst("bark", at, from, 1.6, Color(0.42, 0.18, 0.10))
	game.sfx("part_break", at, 3.0)
	part_broken.emit(d.label)


func hide_mesh(n: String) -> void:
	if model.meshes.has(n):
		model.meshes[n].visible = false


func cut(n: String, k: float) -> void:
	if model.mats.has(n):
		model.mats[n].set_shader_parameter("cut", k)


func wither() -> void:
	for kind in model.plants:
		for mi in model.plants[kind]:
			mi.visible = kind.begins_with("fern")
		if model.plant_mats.has(kind):
			model.plant_mats[kind].set_shader_parameter("wither", 1.0)


## A rigid piece falls off and stays on the ground. `upright`: turn that would set it straight again.
func shed(names: Array, bone: String, upright: Basis, low: float) -> void:
	if gone.has(bone):
		return
	gone[bone] = true
	var at := rig.at(bone, model.origin[model.bones[bone]])
	for i in 3:
		fx.burst("rock", at + Vector3(randf_range(-0.8, 0.8), 0.3, randf_range(-0.8, 0.8)), Vector3.UP, 1.5, Color(0.33, 0.16, 0.085))
	fx.burst("dust", at, Vector3.UP, 2.2)
	fx.burst("spray", at, Vector3.UP, 1.6)
	game.sfx("part_break", at, 0.0)
	if fx.quiet:
		return
	var piece := model.detach(names, bone)
	var out := global_basis * Vector3(0.9 * (1.0 if randf() < 0.5 else -1.0), 0, 1.0)
	var lying := Basis(Vector3.UP, rotation.y + randf_range(-0.7, 0.7)) * Basis(Vector3.RIGHT, randf_range(0.10, 0.24)) * Basis(Vector3.BACK, randf_range(-0.2, 0.2)) * upright
	fx.wreck(piece, out * 3.2 + Vector3.UP * 5.0, Vector3(randf_range(-1, 1), randf_range(-0.6, 0.6), randf_range(-1, 1)) * 1.6, lying, low)


## The end of a limb, from a copy of the body where everything else shrinks away.
func drop_limb(kept: Array, shown: Array, from: Vector3) -> void:
	if fx.quiet:
		return
	var i: int = model.bones[kept[0]]
	var at := rig.at(kept[0], model.origin[i])
	var copy := Model.new()
	copy.build(key, 0)
	Looks.dress(copy, 0)
	for e in copy.eyes:
		e.visible = false
	for bone in copy.holds:
		for mi in copy.holds[bone]:
			mi.visible = bone in kept
	if copy.lamp:
		copy.lamp.queue_free()
		copy.lamp = null
	for n in copy.meshes:
		copy.meshes[n].visible = n in shown
	for b in copy.origin.size():
		var inside: bool = copy.info.bones[b].n in kept
		copy.skel.set_bone_global_pose(b, Transform3D(Basis() if inside else Basis.from_scale(Vector3.ONE * 0.001), copy.origin[b] - copy.origin[i] if inside else Vector3.ZERO))
	copy.transform = Transform3D(rig.facing(kept[0]), at)
	fx.wreck(copy, from * 2.5 + Vector3.UP * 4.0, Vector3(1.5, 2.0, 1.0), Basis(Vector3.UP, rotation.y + 0.8) * Basis(Vector3.BACK, 1.2), 0.16)


## The slabs of the shell fall one block after the other.
func crack_shell(k: float) -> void:
	if key == "porte_epave":           # first the roof, then the whole wheelhouse: the soft belly is bare
		var a: Array = model.info.house.axes
		var straight := Basis(Model.vec(a[0]), Model.vec(a[1]), Model.vec(a[2])).transposed()
		if k >= 0.5:
			shed(["shell_a"], "roof", straight, 0.02)
		if k >= 1.0:
			shed(["shell_b", "panes"], "house", straight, -0.22)
		return
	for e in [["shell_b", 0.45], ["shell_c", 0.72], ["shell_a", 1.0]]:
		if k >= e[1] and model.meshes.has(e[0]) and model.meshes[e[0]].visible:
			var bone: String = {"shell_a": "chest", "shell_b": "spine", "shell_c": "pelvis"}[e[0]]
			var at := rig.at(bone, model.origin[model.bones[bone]] + Vector3.UP * 0.9)
			if fx.quiet:
				model.meshes[e[0]].visible = false
			else:                              # the block slides off the back and stays on the ground
				var side := 1.0 if randf() < 0.5 else -1.0
				var piece := model.detach([e[0], e[0].replace("shell", "thorns")], bone)
				fx.wreck(piece, global_basis * Vector3(side * 3.4, 0, 0.6) + Vector3.UP * 3.6, global_basis * Vector3(0.4, randf_range(-0.7, 0.7), -side * 1.5), Basis(Vector3.UP, rotation.y + randf_range(-0.9, 0.9)) * Basis(Vector3.BACK, side * randf_range(-0.30, -0.12)), -0.08 if key == "braisard" else 0.10)
			if key == "braisard":
				fx.burst("slag", at, Vector3.UP, 1.6)
				fx.burst("ember", at, Vector3.UP, 2.0)
			for i in 3:
				fx.burst("rock", at + Vector3(randf_range(-0.8, 0.8), 0, randf_range(-0.6, 0.6)), Vector3.UP, 2.6)
			fx.burst("dust", at, Vector3.UP, 2.4)
			game.sfx("part_break", at, 0.0)


## The scythe tail comes off and lies on the ground, to be carved.
func sever_tail() -> void:
	severed = true
	var bone: String = model.info.get("sever", "tail3")
	var i: int = model.bones[bone]
	var at := rig.at(bone, model.origin[i])
	tail_at = grounded(at)
	tail_left = 1
	var list: Array = model.info.tail
	var from: int = list.find(bone)
	if not fx.quiet:
		var stump := Model.new()
		stump.build(key, 0)
		Looks.dress(stump, 0)
		for e in stump.eyes:
			e.visible = false
		for n in stump.meshes:
			stump.meshes[n].visible = n in ["body", "tail_spikes", "tail_blade"]
		game.add_child(stump)
		stump.global_position = tail_at
		stump.global_rotation = Vector3(0, rotation.y + 0.6, 0)
		for b in stump.origin.size():       # everything but the tail shrinks into the cut
			var inside: bool = list.find(stump.info.bones[b].n) >= from
			var o := stump.origin[b] - stump.origin[i]
			stump.skel.set_bone_global_pose(b, Transform3D(Basis() if inside else Basis.from_scale(Vector3.ONE * 0.001), Vector3(o.x, o.y * 0.35 + 0.12, o.z) if inside else Vector3(0, 0.12, 0)))
		fx.fade(stump, 140.0)
	rig.info_cut = i
	for n in ["tail_blade", "tail_spikes"]:
		hide_mesh(n)
	fx.burst("glass" if key != "braisard" else "slag", at, Vector3.UP, 2.0)
	fx.burst("sap", at, Vector3.UP, 1.6, Color(0.35, 0.10, 0.09))
	game.sfx("tail_sever", at, 3.0)
	part_broken.emit(species.parts.tail.label)


# ---------------------------------------------------------------- death and carving

func die(from: Vector3) -> void:
	hp = 0.0
	release()
	jump = {}
	rig.airborne = false
	state = "dead"
	clock = 0.0
	attack = {}
	limping = false
	if enraged:
		enraged = false
		enraged_changed.emit(false)
	rig.dead = true
	rig.look = Vector3.INF
	if aloft:
		fall = 0.1
	var s := 1.0 if (global_basis.inverse() * from).x < 0.0 else -1.0
	var limp := {"jaw": 0.55, "neck_p": -0.25, "head_r": 0.3 * s, "tail_p": 0.25, "lid": 0.55, "ears": -0.3}
	limp.merge(pose("dead"), true)
	lie_down(s, 1.5 if not small else 0.6, limp)
	game.sfx("beast_die" if not small else "critter_die", position, 2.0 if not small else -4.0)
	if not fx.quiet:
		var t := create_tween()
		t.tween_method(func(v: float):
			model.set_all("dead", v)
			model.set_eyes("dead", v), 0.0, 1.0, 2.5)
		t.parallel().tween_callback(func(): fx.burst("dust", focus_point(), Vector3.UP, 2.6 if not small else 0.6)).set_delay(1.35 if not small else 0.5)
	died.emit()


func carve_points() -> Array:
	var out := []
	if tail_left > 0:
		out.append({"id": "tail", "at": tail_at + Vector3.UP * 0.4, "left": tail_left})
	if state != "dead":
		return out
	for c in model.info.carve:
		if carve_left[c.id] > 0:
			var p := rig.at(c.bone, Model.vec(c.at))
			p.y = maxf(p.y, ground_y(p.x, p.z) + 0.3)
			out.append({"id": c.id, "at": p, "left": carve_left[c.id]})
	return out


func carve(id: String) -> Array:
	if id == "tail":
		if tail_left <= 0:
			return []
		tail_left -= 1
		return [draw_from(species.get("tail_materials", species.materials))]
	if state != "dead" or carve_left.get(id, 0) <= 0:
		return []
	carve_left[id] -= 1
	return [draw_from(species.materials)]


func draw_from(list: Array) -> String:
	var total := 0.0
	for m in list:
		total += m.weight
	var r := randf() * total
	for m in list:
		r -= m.weight
		if r <= 0.0:
			return m.id
	return list[0].id


func _on_footfall(_i: int, at: Vector3, weight: float) -> void:
	if small:
		return
	var mass: float = rig.tune.step
	var wet: bool = at.y < world.terrain.WATER + 0.05
	if wet:
		fx.burst("spray", at, Vector3.UP, 0.8 * weight)
		game.sfx("splash", at, -10.0)
		return
	if hunter_gap() < 60.0:
		fx.burst("dust", at, Vector3.UP, 0.55 * mass * weight)
		game.sfx("beast_step", at, -13.0 + 7.0 * mass * minf(weight, 1.3))
	if mass > 0.9:
		game.shake(0.07 * weight * clampf(1.0 - hunter_gap() / 18.0, 0.0, 1.0))
