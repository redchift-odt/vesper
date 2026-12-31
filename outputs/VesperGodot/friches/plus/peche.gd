extends "res://friches/plus/ajout.gd"
## Fishing. Wherever there is water: a split cane rod, a cork float, silence, and fourteen fish nobody has drawn yet.
## peche/table.gd says who lives where; peche/poissons.gd builds them; peche/canne.gd is the rod in the hands.
## Everything it needs from the weapon in hand is `viewmodel.gd: guest`.

const Table := preload("res://friches/plus/peche/table.gd")
const Fish := preload("res://friches/plus/peche/poissons.gd")
const Hand := preload("res://friches/arms_hand.gd")
const Rod := preload("res://friches/plus/peche/canne.gd")
const PLATES := "res://friches/plus/peche/planches/"
const CREAM := Color("efe6d0")
const LEFT := 40.0                     # where words are written: the rod fills the right side
const WIDE := 640.0

const NEAR := 4.5                      # shortest and longest cast, metres
const FAR := 19.0
const LOAD := 1.15                     # seconds of click for the longest one
const BITE := 1.7                      # time to answer when the float goes down
const LANDED := 2.7                    # the fish is at the feet of the hunter
const PATIENCE := 0.40                 # a movement key held that long puts the rod away

var state := ""                        # "", ready, load, cast, wait, bite, fight, leap, show, stow
var t := 0.0                           # seconds in this state
var clock := 0.0
var spot := {}                         # water at hand: {at, level, kind}
var probe := 0.0
var still := 0.0
var pressing := false                  # left button
var moving := 0.0
var hurry := false                     # the rod goes down at once
var origin := Vector3.ZERO
var health := 0.0
var first := false                     # still learning: words on the screen

var rod: Rod
var up := 0.0                          # 0 out of sight, 1 in place
var pitch := 0.3
var goal_pitch := 0.3
var hip := Vector3(0.150, -0.150, -0.36)
var goal_hip := Vector3(0.150, -0.150, -0.36)
var aim_now := Vector2.ZERO
var crank_w := 0.0                     # left hand on the crank
var free_w := 0.0                      # left hand away
var pitch_v := 0.0

var bobber: Node3D
var pearl: MeshInstance3D
var glow: OmniLight3D
var line: MeshInstance3D
var target: MeshInstance3D             # where the line would fall
var rings: Array = []
var ring_next := 0
var shoal: Array = []                  # fish seen under the water: {node, way, r, speed, deep}
var level := -1.6
var kind := "riviere"

var power := 0.0
var reach := NEAR
var aside := 0                         # images before looking for water beside the gaze again
var fall := Vector3.ZERO               # where the float falls
var cast_from := Vector3.ZERO
var at := Vector3.ZERO                 # the float
var dip := 0.0                         # how deep it is pulled
var tilt := Vector2.ZERO
var plan: Array = []                   # what the fish does before it bites: [[second, "nibble"|"bite"], ...]
var tries := 0

var prey := {}                         # {key, cm, rare}
var tension := 0.0
var strength := 1.0
var run := false
var phase := 0.0
var slipping := 0.0
var bearing := 0.0
var drift := 0.0
var distance := 0.0
var idle := 0.0
var tick := 0.0
var sing := 0.0

var hero: MeshInstance3D               # the fish out of the water
var leap_from := Vector3.ZERO
var trophy: MeshInstance3D             # the fish in the hands
var shown := 0.0
var gone := 0.0                        # it is being let go
var card := {}
var pool: GradientTexture2D             # soft shade under the words
var beat := 0.0
var flap := 0.0

var pictures := {}


func setup() -> void:
	kept.get_or_add("fish", {})        # key -> {n, best, day}
	kept.get_or_add("luck", {})        # water -> catches since the last rare one
	kept.get_or_add("casts", 0)
	if game.auto.has("peche"):         # captures: peche=ready|wait|fight|show:<fish>
		game.later(2.0, func(): pose_for(String(game.auto.peche)))


# ---------------------------------------------------------------- where, when, who

## What kind of water this is.
func water_kind(x: float, z: float) -> String:
	var p := Vector2(x, z)
	var places: Dictionary = game.world.atlas.places
	if places.has("carriere") and p.distance_to(places.carriere.at) < 190.0:
		return "carriere"
	if places.has("refuge") and p.distance_to(places.refuge.at) < 165.0:
		return "refuge"
	if game.world.atlas.share("marsh", x, z) > 0.35:
		return "serres"
	if game.world.atlas.share("coast", x, z) > 0.35 or p.length() > 940.0:
		return "azur"
	return "riviere"


static func moment(hour: float) -> String:
	if hour < 4.8 or hour >= 21.0:
		return "nuit"
	if hour < 8.5:
		return "aube"
	return "jour" if hour < 17.8 else "soir"


## Does it bite here and now?
static func awake(f: Dictionary, water: String, when: String, sky: String) -> bool:
	if not water in f.where:
		return false
	var hour_ok: bool = f.when.is_empty() or when in f.when
	var sky_ok: bool = f.sky.is_empty() or sky in f.sky
	if f.get("either", false):
		return (not f.when.is_empty() and when in f.when) or (not f.sky.is_empty() and sky in f.sky)
	return hour_ok and sky_ok


func choose(far := 0.0) -> Dictionary:
	var light = game.world.light
	var when := moment(light.hour)
	var common := []
	var rare := []
	for f: Dictionary in Table.FISH:
		if awake(f, kind, when, light.weather):
			(rare if f.rare else common).append(f)
	var luck := int(kept.luck.get(kind, 0))
	var f: Dictionary
	if not rare.is_empty() and randf() < minf(0.05 + 0.025 * luck, 0.40):
		f = rare.pick_random()
	elif common.is_empty():
		f = Table.find("truite")
	else:
		# One not met yet comes a little more easily.
		var fresh := common.filter(func(q): return not kept.fish.has(q.key))
		f = (fresh if not fresh.is_empty() and randf() < 0.45 else common).pick_random()
	return size_up(f, far)


func size_up(f: Dictionary, far := 0.0) -> Dictionary:
	var k := pow(randf(), 2.1 - 0.7 * far)
	return {"key": f.key, "cm": snappedf(lerpf(f.size[0], f.size[1], k), 1.0), "rare": f.rare, "force": float(f.force), "data": f}


## Water in front of the hunter: a place to cast, or {}.
func look_for_water() -> Dictionary:
	var eye: Vector3 = game.cam.global_position
	var gaze: Vector3 = -game.cam.global_basis.z
	var flat := Vector2(gaze.x, gaze.z)
	if flat.length() < 0.15 or gaze.y > 0.30:
		return {}
	flat = flat.normalized()
	var feet: Vector3 = game.here()
	# The bank: water has to begin close by.
	var bank := INF
	for d in [1.6, 3.0, 4.6, 6.4]:
		if game.world.water_at(feet.x + flat.x * d, feet.z + flat.y * d) > -INF:
			bank = d
			break
	if bank == INF:
		return {}
	var d := maxf(bank + 2.6, 5.0)
	var p := Vector2(feet.x, feet.z) + flat * d
	var top: float = game.world.water_at(p.x, p.y)
	if top == -INF or feet.y - top > 7.0 or feet.y - top < -0.6 or game.world.terrain.height(p.x, p.y) > top - 0.35:
		return {}
	var to := Vector3(p.x, top + 0.15, p.y)
	if not game.player.ray(eye, to).is_empty():
		return {}
	return {"at": to, "level": top, "kind": water_kind(p.x, p.y)}


func allowed() -> bool:
	var p = game.player
	if p == null or game.hunting or not game.input_enabled or game.menu != "" or game.journey.travelling:
		return false
	if p.state != "ground" or not p.is_on_floor() or game.guide.danger():
		return false
	var race = game.plus.find("vent")
	return race == null or race.run.is_empty()


# ---------------------------------------------------------------- every frame

func update(delta: float) -> void:
	clock += delta
	if state == "":
		probe -= delta
		var p = game.player
		still = still + delta if p and p.velocity.length() < 1.6 else 0.0
		if probe <= 0.0:
			probe = 0.25
			spot = look_for_water() if still > 0.2 and allowed() else {}
			if not spot.is_empty():
				Rod.warm()
		return
	t += delta
	beat += delta
	game.player.control_lock = 0.2     # the hunter stands still, weapon away
	watch(delta)
	if state == "":
		return
	match state:
		"ready": ready_to_cast()
		"load": load_up(delta)
		"cast": fly()
		"wait": wait(delta)
		"bite": bite(delta)
		"fight": fight(delta)
		"leap": leap(delta)
		"show": show_it(delta)
		"stow": put_away()
	if state == "":
		return
	float_and_line(delta)
	swim_around(delta)
	for r: Dictionary in rings:
		if r.node.visible:
			r.age += delta
			r.node.material_override.set_shader_parameter("age", r.age)
			r.node.visible = r.age < 2.4


## What puts the rod away: a beast, a blow, a fall, the wish to walk.
func watch(delta: float) -> void:
	var p = game.player
	if not game.input_enabled or game.hunting or game.journey.travelling or p.state in ["fainted", "down", "swim"] or p.global_position.distance_to(origin) > 3.5:
		finish()
		return
	if state == "stow":
		return
	if game.guide.danger() or p.hp < health - 0.5:
		if state != "show":
			game.notify("On vous a entendu : la ligne attendra", "warn")
		stow(true)
		return
	health = p.hp
	moving = moving + delta if p._move_input().length() > 0.4 else 0.0
	if moving > PATIENCE * (2.5 if state == "fight" else 1.0) and state != "leap":
		if state == "show":
			answer(true)
		stow()


func go(next: String) -> void:
	state = next
	t = 0.0


func begin() -> void:
	if state != "" or spot.is_empty():
		return
	if rod == null:
		furnish()
	origin = game.player.global_position
	health = game.player.hp
	level = spot.level
	kind = spot.kind
	var light = game.world.light
	Fish.prepare(Table.FISH.filter(func(f): return awake(f, kind, moment(light.hour), light.weather)).map(func(f): return f.key))
	first = int(kept.casts) < 4
	pressing = false
	hurry = false
	moving = 0.0
	up = 0.0
	pitch = 0.9
	goal_pitch = 0.30
	goal_hip = Vector3(0.150, -0.150, -0.36)
	game.player.vm.lens.add_child(rod)
	game.player.vm.guest = self
	rod.hide()
	game.player.show_reticle = false
	game.sfx("reel_in")
	go("ready")


## Rod, float, line, rings: made once, the first time.
func furnish() -> void:
	rod = Rod.new()
	bobber = rod.bobber
	add_child(bobber)
	bobber.top_level = true
	bobber.hide()
	pearl = MeshInstance3D.new()
	var ball := SphereMesh.new()
	ball.radius = 0.0056
	ball.height = 0.0112
	ball.radial_segments = 10
	ball.rings = 6
	pearl.mesh = ball
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(1.0, 0.72, 0.30)
	m.emission_enabled = true
	m.emission = Color(1.0, 0.62, 0.22)
	m.roughness = 0.1
	pearl.material_override = m
	pearl.position = Vector3(0, 0.112, 0)
	bobber.add_child(pearl)
	glow = OmniLight3D.new()
	glow.light_color = Color(1.0, 0.70, 0.35)
	glow.omni_range = 2.6
	glow.light_energy = 0.0
	glow.position = Vector3(0, 0.15, 0)
	bobber.add_child(glow)
	line = MeshInstance3D.new()
	line.mesh = strip(40)
	line.material_override = ShaderMaterial.new()
	line.material_override.shader = preload("res://friches/plus/peche/ligne.gdshader")
	line.material_override.render_priority = 3
	line.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	line.custom_aabb = AABB(Vector3.ONE * -60.0, Vector3.ONE * 120.0)
	add_child(line)
	line.hide()
	target = sheet_on_water(1.7)
	target.material_override.set_shader_parameter("aim", 1.0)
	for i in 6:
		rings.append({"node": sheet_on_water(1.0), "age": 9.0})
	for i in 3:
		var node := MeshInstance3D.new()
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)
		node.hide()
		shoal.append({"node": node, "way": randf() * TAU, "r": 1.4 + 0.7 * i, "speed": 0.5, "deep": 0.42 + 0.12 * i, "key": "", "size": 0.3})


static func strip(n: int) -> ArrayMesh:
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var index := PackedInt32Array()
	for i in n + 1:
		for s in 2:
			v.append(Vector3(i, s, 0))
			uv.append(Vector2(float(i) / n, s))
		if i < n:
			index.append_array([i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2])
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return mesh


func sheet_on_water(size: float) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = Vector2(size, size) * 2.0
	n.mesh = q
	n.material_override = ShaderMaterial.new()
	n.material_override.shader = preload("res://friches/plus/peche/onde.gdshader")
	n.material_override.render_priority = 2
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(n)
	n.hide()
	return n


func ring(p: Vector3, size := 1.0, strong := 1.0) -> void:
	var r: Dictionary = rings[ring_next]
	ring_next = (ring_next + 1) % rings.size()
	r.age = 0.0
	r.node.global_position = Vector3(p.x, level + 0.025, p.z)
	r.node.scale = Vector3.ONE * size
	r.node.material_override.set_shader_parameter("power", minf(strong, 1.2) / maxf(size, 0.7))
	r.node.material_override.set_shader_parameter("thin", 0.016 / size)
	r.node.show()


func plop(p: Vector3, strong := 1.0) -> void:
	var here := Vector3(p.x, level, p.z)
	game.player.fx.ripple = Vector4(here.x, here.y, here.z, 0.0)
	game.player.fx.splash(here, strong)
	ring(here, 0.9 + 0.8 * strong)


# ---------------------------------------------------------------- gestures

## Before the cast: the circle on the water shows where the line would fall.
func ready_to_cast() -> void:
	goal_pitch = 0.30
	goal_hip = Vector3(0.150, -0.150, -0.36)
	bobber.visible = false
	place_target(0.0)
	if pressing and up > 0.9:
		power = 0.0
		go("load")


func load_up(delta: float) -> void:
	power = minf(power + delta / LOAD, 1.0)
	var k := smoothstep(0.0, 0.5, power + 0.12)
	goal_pitch = lerpf(0.42, 1.28, k)
	goal_hip = Vector3(0.150, -0.150, -0.36).lerp(Vector3(0.200, -0.100, -0.33), k)
	place_target(power)
	if not pressing:
		if fall == Vector3.INF:
			game.notify("Il faut viser l’eau", "info")
			go("ready")
			return
		kept.casts = int(kept.casts) + 1
		target.hide()
		pitch_v = 0.0
		go("cast")


## Where the float would fall for this strength: on water deep enough, in sight of the hunter. When a pile or
## the bank is in the way, a little to one side.
func place_target(k: float) -> void:
	var eye: Vector3 = game.cam.global_position
	var gaze: Vector3 = -game.cam.global_basis.z
	var flat := Vector2(gaze.x, gaze.z).normalized()
	var want := lerpf(NEAR, FAR, k)
	fall = Vector3.INF
	aside -= 1
	for turn: float in ([0.0, 0.16, -0.16, 0.32, -0.32, 0.50, -0.50] if aside <= 0 or not pressing else [0.0]):
		fall = water_along(eye, flat.rotated(turn), want)
		if fall != Vector3.INF:
			break
	if fall == Vector3.INF and aside <= 0:
		aside = 8                      # nothing at all: no need to look again at every image
	var d := Vector2(fall.x - eye.x, fall.z - eye.z).length() if fall != Vector3.INF else 0.0
	target.visible = fall != Vector3.INF and up > 0.6
	if target.visible:
		reach = d
		var to := fall + Vector3.UP * 0.03
		target.global_position = to if not target.has_meta("on") else target.global_position.lerp(to, 0.35)
		target.set_meta("on", true)
		target.scale = Vector3.ONE * (0.42 + 0.030 * d)
		target.material_override.set_shader_parameter("power", 0.55 + 0.45 * k)
	else:
		target.remove_meta("on")


func water_along(eye: Vector3, flat: Vector2, want: float) -> Vector3:
	var d := want
	while d >= 2.4:
		var x := eye.x + flat.x * d
		var z := eye.z + flat.y * d
		var top: float = game.world.water_at(x, z)
		if top > -INF and absf(top - level) < 0.6 and game.world.terrain.height(x, z) < top - 0.30:
			var p := Vector3(x, top, z)
			if game.player.ray(eye, p + Vector3.UP * 0.12).is_empty():
				return p
		d -= 0.7
	return Vector3.INF


## The rod whips forward, the float flies, the line unrolls behind it.
func fly() -> void:
	goal_hip = Vector3(0.150, -0.150, -0.36)
	goal_pitch = -0.06 if t < 0.20 else 0.24
	const OUT := 0.13
	var time := 0.45 + 0.045 * reach
	if t < OUT:
		return
	if not bobber.visible:
		cast_from = tip_in_world()
		sound("cast_whip", "wing_flap", cast_from, -4.0)
		bobber.show()
		line.show()
	var k := clampf((t - OUT) / time, 0.0, 1.0)
	at = cast_from.lerp(fall, k)
	at.y += 4.0 * k * (1.0 - k) * (0.6 + 0.10 * reach)
	if k >= 1.0:
		at = fall
		dip = 0.16
		plop(at, 0.35)
		sound("float_plop", "drip", at, 2.0)
		game.sfx("splash", at, -15.0)
		arrange()


## A fish has seen it: when will it come?
func arrange() -> void:
	prey = choose(inverse_lerp(NEAR, FAR, reach))
	tries = 0
	plan_bites(randf_range(4.0, 10.0))
	for i in shoal.size():
		var s: Dictionary = shoal[i]
		var f: Dictionary = prey.data if i == 0 else choose().data
		s.key = f.key
		s.size = prey.cm / 100.0 if i == 0 else lerpf(f.size[0], f.size[1], 0.25) / 100.0
		Fish.dress(s.node, s.key)
		s.way = randf() * TAU
		s.near = 0.0
	go("wait")


func plan_bites(first_in: float) -> void:
	plan = []
	var when := first_in
	for i in randi_range(1, 3):
		plan.append([when, "nibble"])
		when += randf_range(0.7, 1.7)
	plan.append([when + randf_range(0.0, 0.8), "bite"])
	t = 0.0


func wait(_delta: float) -> void:
	goal_pitch = 0.22
	if t < 1.0:
		strike_guard()
		return
	var next: Array = plan[0]
	# The fish of the plan comes close as its time comes.
	shoal[0].near = smoothstep(2.6, 0.4, float(next[0]) - t)
	if t >= next[0]:
		if next[1] == "nibble":
			plan.pop_front()
			dip = 0.030
			tilt = Vector2.from_angle(randf() * TAU) * 0.35
			ring(at, 0.55, 0.8)
			game.sfx("drip", at, -6.0)
		else:
			plop(at, 0.4)
			game.sfx("splash", at, -9.0)
			game.sfx("drip", at, 3.0)
			go("bite")
			pressing = false
	elif clicked():
		if next[0] - t < 1.2:          # too soon: it backs off, nothing is lost
			dip = -0.05
			ring(at, 0.6)
			game.sfx("drip", at)
			plan_bites(randf_range(2.6, 4.5))
			game.notify("Trop tôt. Elle va revenir", "info")
		else:
			reel_back()


var was_pressing := false

func clicked() -> bool:
	var now := pressing and not was_pressing
	was_pressing = pressing
	return now


func strike_guard() -> void:
	was_pressing = pressing


## The float comes back for another cast.
func reel_back() -> void:
	bobber.hide()
	line.hide()
	hide_shoal()
	game.sfx("reel_in", Vector3.INF, -3.0)
	ring(at, 0.6)
	was_pressing = true
	pressing = false
	go("ready")


func bite(delta: float) -> void:
	goal_pitch = 0.17
	dip = lerpf(dip, 0.34 + 0.06 * sin(clock * 17.0), 1.0 - exp(-delta * 14.0))
	if fposmod(t, 0.45) < delta:
		ring(at, 0.7)
	if clicked():
		hook()
	elif t > BITE:
		tries += 1
		dip = -0.04
		if tries >= 3:
			prey = choose(inverse_lerp(NEAR, FAR, reach))
			tries = 0
		plan_bites(randf_range(2.4, 4.2))
		state = "wait"


func hook() -> void:
	game.sfx("hook_set", Vector3.INF, -2.0)
	game.sfx("splash", at, -3.0)
	plop(at, 0.9)
	rod.bend_v += Vector2(0, -9.0)
	pitch_v = 5.0
	tension = 0.45
	strength = 1.0
	run = true
	phase = 0.9
	slipping = 0.0
	idle = 0.0
	var me: Vector3 = game.here()
	distance = Vector2(at.x - me.x, at.z - me.z).length()
	bearing = atan2(at.z - me.z, at.x - me.x)
	drift = randf_range(-0.2, 0.2)
	go("fight")


## Click held: the line comes in. Released: the fish runs with it. Nothing ever breaks for good.
func fight(delta: float) -> void:
	var force: float = prey.force * (0.35 + 0.65 * strength)
	phase -= delta
	if phase <= 0.0:
		run = not run and strength > 0.12
		phase = randf_range(0.8, 1.5) * (0.7 + prey.force) if run else randf_range(1.4, 2.4)
		if run:
			drift = randf_range(0.25, 0.55) * (1.0 if randf() < 0.5 else -1.0) * (0.5 + force)
			plop(at, 0.5 + 0.7 * force)
			game.sfx("splash", at, -6.0 + 4.0 * force)
	var pull := pressing
	if pull:
		idle = 0.0
		tension += ((0.55 + 1.05 * force) if run else (0.10 + 0.22 * force - 0.35 * maxf(tension - 0.5, 0.0))) * delta
		distance -= (0.30 if run else 2.6 - 1.0 * prey.force) * (1.0 + 0.9 * (1.0 - strength)) * delta
		strength -= delta * (0.085 if run else 0.110) / (0.55 + 0.75 * prey.force)
		rod.reel(delta * (3.0 if run else 9.5))
		crank_w = move_toward(crank_w, 1.0, delta * 6.0)
		click(delta, 0.085 if not run else 0.19)
	else:
		idle += delta
		tension = move_toward(tension, 0.42 * force if run else 0.10, delta * 1.5)
		strength -= delta * (0.10 if run else 0.0) / (0.55 + 0.75 * prey.force)
		if run:
			distance += 2.3 * force * delta
			rod.reel(-delta * 16.0 * force)
			click(delta, 0.05)
	if t > 26.0:                       # long enough: it gives up, whatever the hand does
		strength -= delta * 0.12
	strength = maxf(strength, 0.0)
	# Too much: the reel gives line by itself, with a cry.
	if tension > 1.0:
		slipping = 0.55
		tension = 0.62
		run = strength > 0.12          # a tired fish comes, even to a hand that never lets go
		phase = 0.6
		sound("reel_drag", "grapple_fire", Vector3.INF, -6.0)
	if slipping > 0.0:
		slipping -= delta
		distance += 5.0 * delta
		rod.reel(-delta * 34.0)
		click(delta, 0.03)
	distance = minf(distance, FAR + 7.0)
	# Still lively, it sees the bank and dashes off one more time: even a short cast gives a true fight.
	if strength > 0.45 and distance < LANDED + 0.7:
		distance = LANDED + 0.7
		if not run:
			run = true
			phase = randf_range(0.8, 1.2)
			drift = randf_range(0.35, 0.6) * (1.0 if randf() < 0.5 else -1.0)
			plop(at, 0.6 + 0.5 * force)
			game.sfx("splash", at, -5.0 + 4.0 * force)
	sing -= delta
	if tension > 0.48 and sing <= 0.0 and game.audio:
		sing = 0.42
		sound("line_sing", "wind_note", Vector3.INF, -19.0 + 11.0 * tension, 0.85 + 0.75 * tension)
	# It goes sideways, stays in its water, and swirls near the surface.
	var me: Vector3 = game.here()
	var next := bearing + drift * delta * (1.0 if run else 0.35) * 6.0 / maxf(distance, 4.0)
	var p := Vector2(me.x, me.z) + Vector2.from_angle(next) * distance
	if wet(p):
		bearing = next
	else:
		drift = -drift
		round_the_bank(Vector2(me.x, me.z), pull and not run)
		p = Vector2(me.x, me.z) + Vector2.from_angle(bearing) * distance
	var now := Vector3(p.x, level, p.y)
	at = at.lerp(now, 1.0 - exp(-delta * 7.0))
	dip = lerpf(dip, 0.26 + 0.10 * sin(clock * (9.0 if run else 4.0)) - 0.14 * (1.0 - strength), 1.0 - exp(-delta * 9.0))
	tick -= delta
	if tick <= 0.0:
		tick = 0.24 if run else 0.55
		ring(at, 0.6 + 0.7 * force, 0.9)
		if run or strength < 0.25:
			game.player.fx.splash(at, 0.18 + 0.4 * force)
			if randf() < 0.45:
				game.sfx("splash", at, -15.0 + 5.0 * force)
	goal_pitch = 0.36 + 0.16 * smoothstep(0.2, 0.9, tension) + (0.06 if not pull else 0.0)
	if distance <= LANDED or (distance <= LANDED + 1.6 and strength <= 0.0):
		take_out()
	elif idle > 16.0:
		game.notify("Elle s’est décrochée. Ce n’est que partie remise", "info")
		plop(at, 0.6)
		reel_back()


func click(_delta: float, every: float) -> void:
	if clock - float(get_meta("clicked", -1.0)) > every:
		set_meta("clicked", clock)
		sound("reel_tick", "ui_move", Vector3.INF, -6.0, randf_range(0.95, 1.06))


## The sound made for this gesture if the game has it, a near one otherwise.
func sound(own: String, near: String, where := Vector3.INF, db := 0.0, tone := 1.0) -> void:
	if game.audio == null:
		return
	var name := own if game.audio.library.has(own) else near
	if name != "":
		game.audio.play(name, where, db, tone)


## The bank or a pile in its way: it goes to the nearest water beside it. Never further out while it is
## being brought in, or the far bank would hold it for ever.
func round_the_bank(me: Vector2, coming: bool) -> void:
	var best := INF
	var to := Vector2(bearing, distance)
	for d: float in ([0.0, -0.5, -1.2, -2.2] if coming else [0.0, -0.5, -1.2, -2.2, 0.5, 1.2]):
		for turn: float in [0.0, 0.07, -0.07, 0.16, -0.16, 0.30, -0.30]:
			var cost := absf(d) + absf(turn) * distance
			if cost < best and wet(me + Vector2.from_angle(bearing + turn) * (distance + d)):
				best = cost
				to = Vector2(bearing + turn, distance + d)
	bearing = to.x
	distance = to.y


func wet(p: Vector2) -> bool:
	var top: float = game.world.water_at(p.x, p.y)
	return top > -INF and absf(top - level) < 0.6 and game.world.terrain.height(p.x, p.y) < top - 0.12


# ---------------------------------------------------------------- the catch

func take_out() -> void:
	hide_shoal()
	leap_from = at
	if hero == null:
		hero = MeshInstance3D.new()
		add_child(hero)
		trophy = MeshInstance3D.new()
	Fish.dress(hero, prey.key)
	Fish.dress(trophy, prey.key)
	trophy.layers = 2
	trophy.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if trophy.get_parent() == null:
		game.player.vm.lens.add_child(trophy)
	trophy.hide()
	hero.show()
	plop(at, 1.3 + prey.force)
	game.sfx("splash", at, 0.0)
	shown = 0.0
	gone = 0.0
	flap = 1.0
	go("leap")


## It comes out of the water in a shower, towards the hands.
func leap(delta: float) -> void:
	const TIME := 0.95
	var k := clampf(t / TIME, 0.0, 1.0)
	var eye: Vector3 = game.cam.global_position
	var ahead: Vector3 = -game.cam.global_basis.z
	var to := eye + ahead * 0.75 + Vector3.DOWN * 0.30
	var p := leap_from.lerp(to, k * k * (1.6 - 0.6 * k))
	p.y = lerpf(leap_from.y - 0.25, to.y, smoothstep(0.0, 0.85, k)) + 0.55 * sin(k * PI)
	var way := (p - hero.global_position).normalized() if t > delta * 1.5 else Vector3.UP
	var side := way.cross(Vector3.UP).normalized()
	if side.length() < 0.5:
		side = game.cam.global_basis.x
	var size := clampf(prey.cm / 100.0, 0.20, 1.1) * lerpf(1.0, 0.72, k)
	var turn := Basis(side, side.cross(way) * -1.0, -way).orthonormalized()
	hero.global_transform = Transform3D(turn * Basis(Vector3.BACK, sin(t * 13.0) * 0.5), p).scaled_local(Vector3.ONE * size)
	Fish.put(hero, "swim", 1.5)
	Fish.put(hero, "beat", t * 26.0)
	Fish.put(hero, "flutter", 1.0)
	at = p
	dip = 0.0
	if fposmod(t, 0.045) < delta:
		game.player.fx.spray("drop", 5, p, -way + Vector3.UP * 0.3, 0.5, Vector2(0.4, 2.2), Color(0.70, 0.78, 0.80, 0.7), Vector2(0.008, 0.024), Vector2(0.4, 0.8), 0.12 * size)
	# The eye follows it by itself.
	var d := (leap_from.lerp(to, 0.35) + Vector3.UP * 0.5) - eye
	var pull := 1.0 - exp(-delta * 5.0)
	game.player.yaw = lerp_angle(game.player.yaw, atan2(-d.x, -d.z), pull)
	game.player.pitch = lerpf(game.player.pitch, clampf(atan2(d.y, Vector2(d.x, d.z).length()), -0.55, 0.1), pull)
	goal_pitch = 0.75
	if k >= 0.86:
		up = move_toward(up, 0.0, delta * 8.0)
	if k >= 1.0:
		hero.hide()
		bobber.hide()
		line.hide()
		up = 0.0
		record()
		go("show")


func record() -> void:
	var f: Dictionary = kept.fish.get_or_add(prey.key, {"n": 0, "best": 0.0})
	card = {"new": int(f.n) == 0, "record": prey.cm > float(f.best) and int(f.n) > 0, "before": float(f.best)}
	f.n = int(f.n) + 1
	f.best = maxf(float(f.best), prey.cm)
	kept.luck[kind] = 0 if prey.rare else int(kept.luck.get(kind, 0)) + 1
	game.progress.save()
	game.sfx("vista" if prey.rare else ("relic" if card.new else "gather"))


func show_it(delta: float) -> void:
	if gone <= 0.0:
		shown = move_toward(shown, 1.0, delta * 1.9)
	else:
		gone += delta
		shown = 1.0 - smoothstep(0.0, 0.55, gone)
		if gone > 0.62:
			trophy.hide()
			up = 0.0
			was_pressing = true
			pressing = false
			go("ready")
			return
	trophy.show()
	flap = move_toward(flap, 0.0, delta * 0.55)
	if t > 2.4 and fposmod(t, 3.7) < delta:
		flap = 0.85
		sound("fish_flap", "", Vector3.INF, -6.0)
		if randf() < 0.6:
			game.sfx("drip", Vector3.INF, -8.0)
	# Water runs off it, less and less.
	if gone <= 0.0 and randf() < delta * 26.0 * exp(-t * 0.35):
		var low: Vector3 = game.player.vm.world_point(trophy.to_global(Vector3(0.0, -0.10, randf_range(-0.32, 0.30))))
		game.player.fx.spray("drop", 1, low, Vector3.DOWN, 0.1, Vector2(0.1, 0.5), Color(0.72, 0.80, 0.82, 0.75), Vector2(0.004, 0.009), Vector2(0.5, 0.7), 0.01)


## Kept or given back to the water.
func answer(keep: bool) -> void:
	if gone > 0.0 or state != "show":
		return
	gone = 0.001
	var f: Dictionary = prey.data
	if keep:
		for id: String in f.items:
			game.progress.add(id, int(f.items[id]))
		game.progress.shards += int(f.shards)
		game.sfx("gather")
	else:
		kept.luck[kind] = int(kept.luck.get(kind, 0)) + 2
		var p: Vector3 = game.here()
		var ahead: Vector3 = -game.cam.global_basis.z
		ahead.y = 0.0
		game.later(0.45, func():
			var there := p + ahead.normalized() * 2.4
			if wet(Vector2(there.x, there.z)):
				plop(there, 0.8)
				game.sfx("splash", there, -5.0))
	game.progress.save()


# ---------------------------------------------------------------- the end

func stow(fast := false) -> void:
	if state in ["", "stow"]:
		return
	hurry = fast
	target.hide()
	bobber.hide()
	line.hide()
	hide_shoal()
	if hero:
		hero.hide()
	if trophy:
		trophy.hide()
	game.sfx("reel_in", Vector3.INF, -2.0)
	go("stow")


func put_away() -> void:
	goal_pitch = 0.9
	if up <= 0.01 or t > 0.9:
		finish()


func finish() -> void:
	if state == "":
		return
	state = ""
	spot = {}
	probe = 0.6
	up = 0.0
	for n in [target, bobber, line, hero, trophy, rod]:
		if n:
			n.hide()
	hide_shoal()
	for r: Dictionary in rings:
		r.node.hide()
	if rod.get_parent():
		rod.get_parent().remove_child(rod)
	if game.player:
		game.player.control_lock = 0.0
		if game.player.vm.guest == self:
			game.player.vm.guest = null
			game.player.vm.lower = 0.0
		game.player.show_reticle = true


func trophy_visible() -> bool:
	return trophy != null and trophy.visible


func hide_shoal() -> void:
	for s: Dictionary in shoal:
		s.node.hide()


# ---------------------------------------------------------------- float, line, fish under the water

func tip_in_world() -> Vector3:
	return game.player.vm.world_point(rod.to_global(rod.tip()))


func float_and_line(delta: float) -> void:
	if not bobber.visible:
		line.visible = false
		return
	var eye: Vector3 = game.cam.global_position
	var far := eye.distance_to(at)
	var size := clampf(1.15 + far * 0.26, 1.6, 5.2)
	var night: float = game.world.light.night
	if state in ["wait", "cast"]:
		dip = lerpf(dip, 0.0, 1.0 - exp(-delta * 7.0))
	tilt = tilt.lerp(Vector2.ZERO, 1.0 - exp(-delta * 3.0))
	var lean := Vector3(tilt.x + 0.05 * sin(clock * 1.3), 0, tilt.y + 0.05 * sin(clock * 1.1 + 1.0))
	if state == "cast":
		lean = Vector3(clock * 9.0, 0, 0.6)
	elif state in ["bite", "fight"]:
		lean += Vector3(0.35 * sin(clock * 11.0), 0, 0.30 * cos(clock * 9.0))
	var bob := 0.006 * sin(clock * 2.1) + 0.004 * sin(clock * 3.3 + 1.0)
	var p := at + Vector3(0, bob - dip * 0.42 * maxf(size * 0.4, 1.0) if state != "cast" and state != "leap" else 0.0, 0)
	bobber.global_transform = Transform3D(Basis.from_euler(lean), p).scaled_local(Vector3.ONE * size)
	bobber.visible = state != "leap" or t < 0.1
	pearl.material_override.emission_energy_multiplier = lerpf(0.5, 3.4, night)
	glow.light_energy = 0.55 * night
	line.visible = true
	var m: ShaderMaterial = line.material_override
	# On pale misty water a dark line and a dark red float are what one sees; elsewhere silk and white paint.
	var pale := (1.0 - night) if game.world.light.weather == "brume" else 0.0
	rod.float_paint.emission_energy_multiplier = lerpf(1.0 - pale, 0.06, night)
	rod.float_paint.albedo_color = Color.WHITE.lerp(Color(0.42, 0.13, 0.10), pale)
	m.set_shader_parameter("tint", Color(0.86, 0.84, 0.74).lerp(Color(0.10, 0.11, 0.10), pale))
	var from := tip_in_world()
	var end := p + bobber.global_basis.y.normalized() * 0.034 * size
	if state in ["bite", "fight"]:
		end = Vector3(at.x, level - 0.02, at.z)
	var slack := 0.0
	match state:
		"cast": slack = 0.25
		"wait": slack = 0.35 + 0.05 * far
		"bite": slack = 0.25
		"fight": slack = 0.55 * (1.0 - smoothstep(0.05, 0.45, tension))
	line.global_position = from        # only for the culling: the strip is laid out in the space of the world
	m.set_shader_parameter("from", from)
	m.set_shader_parameter("to", end)
	m.set_shader_parameter("sag", slack)
	m.set_shader_parameter("loop_out", (0.9 * (1.0 - smoothstep(0.2, 0.9, t))) if state == "cast" else 0.0)
	m.set_shader_parameter("shiver", 0.010 * smoothstep(0.45, 1.0, tension) if state == "fight" else 0.0)
	m.set_shader_parameter("level", level if state != "cast" else -1000.0)


## Fish turn under the float: the one that will bite is really there.
func swim_around(delta: float) -> void:
	var on: bool = state in ["wait", "bite", "fight"]
	for i in shoal.size():
		var s: Dictionary = shoal[i]
		s.node.visible = on and (i == 0 or state == "wait")
		if not s.node.visible:
			continue
		if state == "fight":
			# It pulls away from the line.
			var out := Vector2.from_angle(bearing)
			var side := out.orthogonal() * clampf(-drift * 2.0, -1.0, 1.0)
			var d := (out + side * (1.0 if run else 0.4)).normalized()
			var p := at + Vector3(d.x, 0, d.y) * float(s.size) * 0.45
			p.y = level - 0.14 - 0.10 * strength
			point_fish(s, p, Vector3(d.x, 0, d.y), 1.0 if run else 0.6, delta)
			continue
		var close: float = s.get("near", 0.0) if i == 0 else 0.0
		if state == "bite":
			close = 1.0
		var r: float = lerpf(float(s.r) * (1.0 + 0.2 * sin(clock * 0.4 + i)), 0.16 + float(s.size) * 0.4, close)
		var speed: float = lerpf(0.34, 1.1, close) / maxf(r, 0.5) * (1.0 if i != 1 else -1.0)
		s.way += speed * delta
		var c := Vector3(cos(s.way), 0, sin(s.way))
		var p := at + c * r
		p.y = level - lerpf(s.deep, 0.16, close)
		var ground: float = game.world.terrain.height(p.x, p.z)
		p.y = maxf(p.y, ground + 0.08)
		s.node.visible = p.y < level - 0.05
		var ahead := Vector3(-c.z, 0, c.x) * signf(speed)
		if state == "bite":
			ahead = (ahead - c * 0.8 + Vector3.DOWN * 0.25).normalized()
		point_fish(s, p, ahead, 0.35 + 0.5 * close, delta)


func point_fish(s: Dictionary, p: Vector3, ahead: Vector3, eager: float, delta: float) -> void:
	var node: MeshInstance3D = s.node
	var b := Basis.looking_at(ahead, Vector3.UP)
	if node.has_meta("b"):
		b = Basis((node.get_meta("b") as Basis).get_rotation_quaternion().slerp(b.get_rotation_quaternion(), 1.0 - exp(-delta * 6.0)))
	node.set_meta("b", b)
	node.global_transform = Transform3D(b, p).scaled_local(Vector3.ONE * clampf(s.size, 0.24, 1.3))
	s.beat = float(s.get("beat", 0.0)) + delta * (4.0 + 12.0 * eager)
	Fish.put(node, "beat", s.beat)
	Fish.put(node, "swim", 0.5 + 0.8 * eager)


# ---------------------------------------------------------------- in the hands (viewmodel.gd, space of the lens)

## Called by the view model each frame the weapon is out of sight, just before it asks for the hands.
func frame(vm, delta: float) -> void:
	if rod == null:
		return
	var want := 1.0
	if state in ["stow", "", "show"]:
		want = 0.0
	if state != "leap":
		up = move_toward(up, want, delta * (9.0 if hurry else 3.2))
	rod.visible = up > 0.002
	# A whip in the cast, a slow hand otherwise.
	var quick := 34.0 if state == "cast" and t < 0.24 else (16.0 if state in ["bite", "fight"] else 8.0)
	var before := pitch
	pitch_v = lerpf(pitch_v, (goal_pitch - pitch) * quick, 1.0 - exp(-delta * 30.0)) if state != "fight" or t > 0.18 else pitch_v
	pitch += pitch_v * delta
	hip = hip.lerp(goal_hip, 1.0 - exp(-delta * 9.0))
	# The rod looks at its float.
	var aim := Vector2.ZERO
	var k: float = vm.lens.scale.x / float(vm.SIZE)
	var to_float := Vector3.ZERO
	if bobber.visible and state in ["wait", "bite", "fight", "cast"]:
		to_float = game.cam.global_transform.affine_inverse() * at
		if to_float.z < -0.3:
			aim = Vector2(clampf(atan2(-to_float.x / k, -to_float.z), -0.42, 0.42), 0.0) * (0.35 if state == "cast" else 0.85)
	aim_now = aim_now.lerp(aim, 1.0 - exp(-delta * 7.0))
	var ease := 1.0 - pow(1.0 - up, 3.0)
	var p: Vector3 = hip + Vector3(0.03, -0.34, 0.06) * (1.0 - ease)
	p += Vector3(vm.drift.x + vm.sway.x * 0.2, vm.drift.y + vm.sway.y * 0.2 + 0.0016 * sin(clock * 1.7), 0)
	var tug := 0.0
	if state == "fight":
		tug = (0.010 if run else 0.004) * tension
		p += Vector3(sin(clock * 23.0), cos(clock * 19.0), 0.0) * tug * 0.5
	var r := Vector3(pitch + 0.010 * sin(clock * 0.9) + tug * sin(clock * 21.0) - vm.land * 0.4, 0.085 + aim_now.x, 0.0)
	r += Vector3(vm.sway.y * 0.6, vm.sway.x * 0.6, vm.sway.x * 0.4)
	rod.transform = Transform3D(Basis.from_euler(r), p)
	# Its bend: its own weight, the whip, the fish.
	var goal := Vector2(0, -0.05)
	goal.y += clampf(-(pitch - before) / maxf(delta, 0.001) * 0.055, -0.9, 0.9)
	if state == "bite":
		goal.y -= 0.20 + 0.10 * sin(clock * 16.0)
	elif state == "wait" and dip > 0.012:
		goal.y -= 0.07
	elif state == "fight":
		var there: Vector3 = Vector3(to_float.x / k, to_float.y / k, to_float.z) / float(vm.SIZE)
		var d: Vector3 = (rod.basis.inverse() * (there - rod.transform * rod.tip())).normalized()
		var load := 0.25 + 1.15 * tension + 0.10 * sin(clock * 13.0) * (1.0 if run else 0.3)
		goal += Vector2(d.x, d.y) * load
	rod.flex(goal, delta)
	if state != "fight":
		crank_w = move_toward(crank_w, 0.0, delta * 4.0)
	free_w = move_toward(free_w, 1.0 if state in ["load", "cast"] else 0.0, delta * (5.0 if state == "load" else 2.6))
	if trophy and trophy.visible:
		pose_trophy(vm)


## [transform, angles, elbow] of one hand; -1 left, 1 right.
func hold(side: float) -> Array:
	var from := []
	if trophy and trophy.visible:
		from = trophy_hand(side)
	elif rod == null or not rod.visible:
		return []
	elif side > 0.0:
		var g := rod.grasp("grip")
		from = [g[0], g[1], Vector3(0.34, -0.42, 0.14) + (rod.position - Vector3(0.150, -0.150, -0.36)) * 0.55]
	else:
		var a := rod.grasp("fore")
		var b := rod.grasp("crank")
		var w := smoothstep(0.0, 1.0, crank_w)
		var at_rod: Transform3D = (a[0] as Transform3D).interpolate_with(b[0], w)
		at_rod.origin += Vector3(-0.030, -0.014, 0.0) * sin(w * PI)
		var angles := Hand.blend(a[1], b[1], w)
		var away := Transform3D(Basis.from_euler(Vector3(0.35, -0.25, 0.0)), Vector3(-0.17, -0.30, -0.36))
		var f := smoothstep(0.0, 1.0, free_w)
		from = [at_rod.interpolate_with(away, f), Hand.blend(angles, PackedFloat32Array(Hand.REST), f), Vector3(-0.32, -0.44, 0.0)]
	return from


## Length shown of the fish, and how far it is held: small ones true to size, great ones a little shorter.
func trophy_size() -> float:
	var m: float = prey.cm / 100.0
	return maxf(m, 0.20) if m < 0.46 else 0.46 + (m - 0.46) * 0.16


## A small one lies on its side across both palms.
func in_palms() -> bool:
	var look: Dictionary = Table.LOOKS[prey.key]
	return trophy_size() < 0.34 and not look.get("disc", false) and not look.get("long", false)


func pose_trophy(vm) -> void:
	var look: Dictionary = Table.LOOKS[prey.key]
	var size := trophy_size()
	var ease := 1.0 - pow(1.0 - clampf(shown, 0.0, 1.0), 3.0)
	var far := lerpf(0.42, 0.72, inverse_lerp(0.19, 0.65, size))
	var p := Vector3(0.0, -0.030 - 0.02 * size, -far) + Vector3(0.02, -0.40, 0.10) * (1.0 - ease)
	if in_palms():
		p = Vector3(0.0, -0.034, -0.40 - 0.35 * (size - 0.20)) + Vector3(0.0, -0.30, 0.10) * (1.0 - ease)
	p += Vector3(vm.drift.x + vm.sway.x * 0.3, vm.drift.y + vm.sway.y * 0.3 + 0.003 * sin(clock * 1.6), 0)
	var turn := 0.24 * sin(clock * 0.55 + 0.6)
	var b: Basis
	if look.get("disc", false):            # the ray shows its back, wings open
		b = Basis.from_euler(Vector3(PI * 0.5 - 0.30, 0, 0.0)) * Basis(Vector3.BACK, 0.10 * sin(clock * 0.7))
		b = Basis(Vector3.UP, turn * 0.8) * b
		p.y += 0.045
	elif in_palms():                       # belly to the hunter, the flank up to the light
		b = Basis(Vector3.RIGHT, -0.62 + 0.10 * sin(clock * 0.6)) * Basis(Vector3.UP, PI * 0.5 + turn * 0.35) * Basis(Vector3.BACK, 0.06)
	else:
		b = Basis(Vector3.UP, PI * 0.5 + turn) * Basis(Vector3.BACK, 0.10 + 0.05 * sin(clock * 0.8)) * Basis(Vector3.RIGHT, 0.05)
	trophy.transform = Transform3D(b, p).scaled_local(Vector3.ONE * size)
	var kick := flap * flap
	Fish.put(trophy, "beat", beat * 5.0 + 14.0 * kick)
	Fish.put(trophy, "swim", 0.10 + 1.1 * kick * (0.6 + 0.4 * sin(clock * 21.0)))
	Fish.put(trophy, "flutter", 0.25 + kick)
	Fish.put(trophy, "sag", 0.55 if look.get("long", false) else 0.22)
	Fish.put(trophy, "dry", clampf((t - 6.0) / 40.0, 0.0, 0.6))


## A hand under the belly, a hand around the tail; both wings for the ray.
func trophy_hand(side: float) -> Array:
	var look: Dictionary = Table.LOOKS[prey.key]
	var size := trophy_size()
	var place: Vector3
	var fingers: Vector3
	var palm: Vector3
	var pose: Array = Hand.GRAB
	var elbow := Vector3(0.30 * side, -0.46, -0.10)
	if look.get("disc", false):
		place = Vector3(0.400 * side, 0.0, -0.10)
		fingers = Vector3(-0.72 * side, 0.52, -0.46)
		palm = Vector3(-0.30 * side, 0.16, 0.94)
	elif in_palms():
		return palm(side, size)
	elif side > 0.0:
		var s := 0.93 if not look.get("long", false) else 0.72
		place = Vector3(0, 0, -0.5 + s * float(look.body))
		fingers = Vector3(-0.10, 0.76, -0.64)
		palm = Vector3(0.0, -0.60, -0.80)
		pose = Hand.FIST if size < 0.40 else Hand.GRAB
	else:
		var s := 0.42 if not look.get("long", false) else 0.37
		place = Vector3(0, -Fish.curve(look.low, s) * 0.92, -0.5 + s * float(look.body))
		fingers = Vector3(0.34, 0.10, -0.93)
		palm = Vector3(0.05, 1.0, 0.12)
		pose = WRAP if look.get("long", false) else CRADLE
	var tz: float = place.z + 0.06
	place.y -= (0.55 if look.get("long", false) else 0.22) * tz * tz
	var hand = game.player.vm.right if side > 0.0 else game.player.vm.left
	var z := -fingers.normalized()
	var y := -palm
	y = (y - z * y.dot(z)).normalized()
	var b := Basis(y.cross(z), y, z)
	var grip: Vector3 = CUP if side < 0.0 and not look.get("disc", false) else HOLLOW
	if side > 0.0:
		grip.x = -grip.x
	return [Transform3D(b, trophy.transform * place - b * (grip * hand.size)), PackedFloat32Array(pose), elbow]


## An open hand under the fish, fingers towards the far bank: its skin just touches the belly and the lower flank.
func palm(side: float, size: float) -> Array:
	var hand = game.player.vm.right if side > 0.0 else game.player.vm.left
	var fingers := Vector3(-0.20 * side, 0.16, -0.97)
	var up := Vector3(-0.12 * side, 0.95, 0.28)
	var z := -fingers.normalized()
	var y := -(up - z * up.dot(z)).normalized()
	var b := Basis(y.cross(z), y, z)
	var skin := Vector3(0.0, -0.0190, -0.078)      # what the fish rests on: the root of the fingers
	var look: Dictionary = Table.LOOKS[prey.key]
	var deep := Vector2(Fish.curve(look.low, 0.45) * 0.62, Fish.curve(look.wide, 0.45) * 0.80).length() * size
	var under: Vector3 = trophy.transform.origin + Vector3(clampf(size * 0.22, 0.048, 0.072) * side, 0, 0) + y * (deep + 0.003)
	return [Transform3D(b, under - b * (skin * hand.size)), PackedFloat32Array(PALM), Vector3(0.26 * side, -0.42, -0.02)]


const HOLLOW := Vector3(0.004, -0.030, -0.092)       # the middle of what a fist holds
const CUP := Vector3(0.002, -0.013, -0.092)          # what lies on an open hand
const PALM := [-0.06, 0.02, 0.02, 0.06, -0.06, 0.04, 0.04, 0.0, -0.02, 0.08, 0.05, -0.05, 0.06, 0.12, 0.08, -0.12, -0.15, 0.45, 0.20, -0.05, 0.0]
const CRADLE := [0.30, 0.38, 0.20, 0.06, 0.16, 0.28, 0.16, 0.0, 0.04, 0.16, 0.10, -0.04, -0.04, 0.06, 0.05, -0.10, -0.10, 0.25, 0.10, -0.05, 0.0]
const WRAP := [0.34, 0.42, 0.22, 0.06, 0.30, 0.42, 0.22, 0.0, 0.32, 0.42, 0.22, -0.04, 0.40, 0.44, 0.24, -0.10, -0.10, 0.25, 0.10, -0.05, 0.0]


# ---------------------------------------------------------------- answers to plus.gd

func prompts() -> Array:
	if state != "" or spot.is_empty():
		return []
	# Six metres ahead along the gaze: every other thing to do nearby comes first.
	var feet: Vector3 = game.here()
	var eye: Vector3 = game.cam.global_position
	var gaze: Vector3 = -game.cam.global_basis.z
	var k := 5.0
	while (eye + gaze * k).distance_to(feet) > 5.9 and k > 1.0:
		k -= 0.3
	return [[eye + gaze * k, 6.0, -1.0, "Pêcher", begin]]


func gestures() -> Array:
	return [
		["peche", ["F"], "L’eau est calme. Arme rangée, une ligne à lancer", state == "" and not spot.is_empty() and game.guide.walked > 60.0, int(kept.casts) > 0],
		["bourriche", ["L"], "Vos poissons, dessinés l’un après l’autre", state == "" and not kept.fish.is_empty(), game.guide.opened.has("plus_peche")],
	]


func tally() -> Array:
	return [["Poissons pris au moins une fois", kept.fish.size(), Table.FISH.size()]]


func input(event: InputEvent) -> bool:
	if event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_L and game.input_enabled and state in ["", "ready", "wait"]:
		game.open_menu("plus_peche")
		return true
	if state == "":
		return false
	if event is InputEventMouseButton:
		if event.button_index == MOUSE_BUTTON_LEFT:
			if event.pressed and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
				return false
			press(event.pressed)
			return true
		if event.button_index == MOUSE_BUTTON_RIGHT and event.pressed:
			if state == "show" and t > 0.7:
				answer(false)
			return true
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_F:
			if state == "show":
				answer(true)
			elif state != "leap":
				stow()
			return true
	return false


## The left button, or the check that plays by itself.
func press(on: bool) -> void:
	if state == "show":
		if on and t > 0.7:
			answer(true)
		return
	pressing = on
	if on and state in ["wait", "bite"]:
		was_pressing = false


func holds() -> bool:
	return state != "" and state != "stow"


# ---------------------------------------------------------------- display

func draw(hud) -> void:
	if state == "" or game.menu != "":
		return
	match state:
		"ready":
			words(hud, "Maintenir le clic et lâcher : plus c’est long, plus c’est loin" if first else "", "F ranger la canne     L vos poissons")
		"wait":
			words(hud, "Attendre que le bouchon plonge" if first and t < 6.0 else "", "Clic ramener     F ranger la canne" if t < 5.0 else "")
		"bite":
			words(hud, "Ferrez", "Clic", 34)
		"fight":
			draw_strain(hud)
		"show":
			draw_card(hud)


## Words on the water, left of the rod.
func words(hud, big: String, small: String, tall := 19) -> void:
	var a := smoothstep(0.2, 0.8, t) if tall < 30 else smoothstep(0.0, 0.10, t)
	calm(hud, a * (1.0 if big != "" else 0.7))
	for q in [[big, 640.0, tall, 0.95, hud.serif], [small, 672.0, 14, 0.95, hud.font]]:
		if q[0] != "":
			hud.shade(q[0], Vector2(LEFT, q[1]), q[2], Color(CREAM, q[3] * a), q[4], HORIZONTAL_ALIGNMENT_CENTER, WIDE)


## A little dusk under the words: they stay legible on water full of sun.
func calm(hud, a: float) -> void:
	if pool == null:
		pool = GradientTexture2D.new()
		pool.width = 128
		pool.height = 64
		pool.fill = GradientTexture2D.FILL_RADIAL
		pool.fill_from = Vector2(0.5, 0.5)
		pool.fill_to = Vector2(1.0, 0.5)
		pool.gradient = Gradient.new()
		pool.gradient.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
		pool.gradient.colors = PackedColorArray([Color(0.02, 0.04, 0.04, 0.50), Color(0.02, 0.04, 0.04, 0.30), Color(0.02, 0.04, 0.04, 0.0)])
	hud.draw_texture_rect(pool, Rect2(LEFT + WIDE * 0.5 - 270.0, 583.0, 540.0, 136.0), false, Color(1, 1, 1, a))


## The strain of the line: a thread bent like the rod, that turns from cream to rust.
func draw_strain(hud) -> void:
	calm(hud, 0.8)
	var c := Vector2(LEFT + WIDE * 0.5, 850)
	var a0 := deg_to_rad(-104.0)
	var a1 := deg_to_rad(-76.0)
	var r := 290.0
	var hot: Color = CREAM.lerp(Color("e0a24a"), smoothstep(0.45, 0.75, tension)).lerp(Color("d2542c"), smoothstep(0.75, 0.95, tension))
	hud.draw_arc(c, r, a0, a1, 40, Color(0.05, 0.05, 0.04, 0.35), 7.0, true)
	hud.draw_arc(c, r, a0, a1, 40, Color(CREAM, 0.35), 1.6, true)
	hud.draw_arc(c, r, a0, lerpf(a0, a1, clampf(tension, 0.0, 1.0)), 40, hot, 3.6, true)
	var notch := Vector2.from_angle(lerpf(a0, a1, 0.86))
	hud.draw_line(c + notch * (r - 7), c + notch * (r + 7), Color(CREAM, 0.75), 1.6, true)
	var far := maxf(distance - LANDED, 0.0)
	hud.shade("%d m" % ceili(far), Vector2(LEFT, 596), 14, Color(CREAM, 0.9), hud.font, HORIZONTAL_ALIGNMENT_CENTER, WIDE)
	var say := ""
	if tension > 0.80 or slipping > 0.0:
		say = "Laissez filer"
	elif first or idle > 2.5:
		say = "Elle fuit : laissez filer un peu" if run and tension > 0.6 else "Maintenir le clic pour ramener"
	if say != "":
		hud.shade(say, Vector2(LEFT, 640), 19, hot if tension > 0.80 else Color(CREAM, 0.9), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, WIDE)


func draw_card(hud) -> void:
	var a := smoothstep(0.45, 1.1, t) * (1.0 - smoothstep(0.0, 0.3, gone))
	if a <= 0.0:
		return
	var f: Dictionary = prey.data
	var w := maxf(hud.serif.get_string_size(f.note, HORIZONTAL_ALIGNMENT_LEFT, -1, 17).x + 72.0, 470.0)
	var r := Rect2(640.0 - w * 0.5, 574.0 + 10.0 * (1.0 - a), w, 110.0)
	hud.draw_rect(Rect2(r.position + Vector2(2, 4), r.size), Color(0, 0, 0, 0.20 * a))
	hud.draw_rect(r, Color(hud.PAPER.lightened(0.42), 0.96 * a))
	hud.draw_line(r.position + Vector2(26, 70), Vector2(r.end.x - 26, r.position.y + 70), Color(hud.PEN, 0.18 * a), 1.0)
	hud.text(f.name, r.position + Vector2(28, 42), 27, Color(hud.PEN, a), hud.serif)
	var size := "%d cm" % int(prey.cm)
	var sub := "première prise" if card.new else ("record" if card.record else "record %d cm" % int(maxf(card.before, prey.cm)))
	hud.text(size, Vector2(r.position.x, r.position.y + 42), 27, Color(hud.RUST, a), hud.serif, HORIZONTAL_ALIGNMENT_RIGHT, w - 28)
	hud.text(sub, Vector2(r.position.x, r.position.y + 60), 12, Color(hud.RUST if card.new or card.record else hud.PEN, 0.85 * a), hud.font, HORIZONTAL_ALIGNMENT_RIGHT, w - 28)
	hud.text("très rare · " + Table.WATERS[kind] if prey.rare else Table.WATERS[kind], r.position + Vector2(29, 60), 12, Color(hud.RUST if prey.rare else hud.PEN, 0.75 * a), hud.font)
	hud.text(f.note, Vector2(r.position.x, r.position.y + 97), 17, Color(hud.PEN, 0.92 * a), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, w)
	var gift := gift_text(f)
	var keys := "Clic garder  (%s)          Clic droit relâcher" % gift
	hud.shade(keys, Vector2(0, 706), 14, Color(CREAM, 0.95 * a), hud.font, HORIZONTAL_ALIGNMENT_CENTER, 1280)


func gift_text(f: Dictionary) -> String:
	var out := []
	for id: String in f.items:
		out.append("%s ×%d" % [game.progress.label(id), int(f.items[id])])
	out.append("%d éclats" % int(f.shards))
	return " · ".join(out)


# ---------------------------------------------------------------- the notebook: "plus_peche"

func plate(key: String) -> Texture2D:
	if not pictures.has(key):
		var path := PLATES + key + ".webp"
		var im := Image.load_from_file(path) if FileAccess.file_exists(path) else null
		if im:
			im.generate_mipmaps()
		pictures[key] = ImageTexture.create_from_image(im) if im else null
	return pictures[key]


## When and where to look for it, in words.
static func habits(f: Dictionary) -> String:
	var places := []
	for w: String in f.where:
		places.append(Table.WATERS[w])
	var out := ", ".join(places)
	var hours := {"aube": "à l’aube", "jour": "le jour", "soir": "le soir", "nuit": "la nuit"}
	var skies := {"clair": "par temps clair", "voile": "sous un ciel voilé", "brume": "dans la brume", "pluie": "sous la pluie", "orage": "pendant l’orage"}
	var when := []
	for h: String in f.when:
		when.append(hours[h])
	if f.when.size() == 3 and not "nuit" in f.when:
		when = ["du lever au coucher du soleil"]
	var sky := []
	for s: String in f.sky:
		sky.append(skies[s])
	if f.sky.size() == 3:
		sky = ["quand il ne pleut pas"]
	if not when.is_empty() or not sky.is_empty():
		out += "\n" + (" ou " if f.get("either", false) else ", ").join([" et ".join(when), " ou ".join(sky)].filter(func(q): return q != ""))
	return out


func draw_menu(hud) -> void:
	hud.draw_rect(Rect2(0, 0, 1280, 720), hud.PAPER)
	hud.text("Poissons", Vector2(58, 62), 32, hud.PEN, hud.serif)
	hud.text("%d sur %d" % [kept.fish.size(), Table.FISH.size()], Vector2(200, 60), 17, Color(hud.PEN, 0.6), hud.serif)
	hud.index = clampi(hud.index, 0, Table.FISH.size() - 1)
	for i in Table.FISH.size():
		var f: Dictionary = Table.FISH[i]
		var r := Rect2(58 + (i % 3) * 252, 88 + (i / 3) * 119, 240, 108)
		hud.hotspot(r.grow(5), i)
		var had: bool = kept.fish.has(f.key)
		if i == hud.index:
			hud.draw_rect(r.grow(4), Color(hud.RUST, 0.16))
			hud.draw_rect(r.grow(4), Color(hud.RUST, 0.75), false, 1.4)
		hud.draw_rect(Rect2(r.position + Vector2(2, 3), r.size), Color(hud.PEN, 0.16))
		hud.draw_rect(r, hud.PAPER.lightened(0.45))
		var pic := plate(f.key)
		if pic:
			var h := 82.0
			var box := Rect2(r.position + Vector2(120.0 - h, 2), Vector2(h * 2.0, h))
			hud.draw_texture_rect(pic, box, false, Color.WHITE if had else Color(hud.PEN, 0.13))
		if not had:
			hud.text("?", Vector2(r.position.x, r.position.y + 56), 30, Color(hud.PEN, 0.38), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)
		hud.text(f.name if had else ("très rare" if f.rare else "—"), Vector2(r.position.x, r.end.y - 9), 13, Color(hud.RUST if f.rare else hud.PEN, 0.9 if had else 0.5), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, r.size.x)
	# The page of the one that is chosen.
	var f: Dictionary = Table.FISH[hud.index]
	var had: bool = kept.fish.has(f.key)
	var p := Rect2(836, 88, 392, 584)
	hud.draw_rect(Rect2(p.position + Vector2(3, 5), p.size), Color(hud.PEN, 0.18))
	hud.draw_rect(p, hud.PAPER.lightened(0.45))
	var pic := plate(f.key)
	if pic:
		hud.draw_texture_rect(pic, Rect2(p.position + Vector2(10, 26), Vector2(372, 186)), false, Color.WHITE if had else Color(hud.PEN, 0.14))
	hud.text(f.name if had else "Pas encore vue", Vector2(p.position.x, p.position.y + 254), 27, hud.PEN, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, p.size.x)
	if f.rare:
		hud.text("très rare", Vector2(p.position.x, p.position.y + 276), 13, hud.RUST, hud.font, HORIZONTAL_ALIGNMENT_CENTER, p.size.x)
	if had:
		hud.draw_multiline_string(hud.serif, p.position + Vector2(34, 318), f.note, HORIZONTAL_ALIGNMENT_CENTER, p.size.x - 68, 18, 4, hud.PEN)
		var q: Dictionary = kept.fish[f.key]
		hud.text("%d cm" % int(q.best), Vector2(p.position.x, p.position.y + 440), 34, hud.RUST, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, p.size.x)
		hud.text("la plus belle sur %d" % int(q.n) if int(q.n) > 1 else "une seule prise", Vector2(p.position.x, p.position.y + 462), 13, Color(hud.PEN, 0.65), hud.font, HORIZONTAL_ALIGNMENT_CENTER, p.size.x)
	hud.draw_line(p.position + Vector2(40, 496), Vector2(p.end.x - 40, p.position.y + 496), Color(hud.PEN, 0.2), 1.0)
	hud.draw_multiline_string(hud.serif, p.position + Vector2(24, 524), habits(f), HORIZONTAL_ALIGNMENT_CENTER, p.size.x - 48, 15, 3, Color(hud.PEN, 0.8))
	hud.text("Échap fermer", Vector2(58, 704), 13, Color(hud.PEN, 0.6), hud.font, HORIZONTAL_ALIGNMENT_CENTER, 1164)


func menu_input(step: int, side: int, _accept: bool, back: bool, event: InputEvent) -> void:
	if back or (event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_L):
		game.close_menu()
		return
	game.step_index(step * 3 + side, Table.FISH.size())


# ---------------------------------------------------------------- captures

## Jumps to a moment: ready, wait, bite, fight, show:<fish>.
func pose_for(what: String) -> void:
	spot = look_for_water()
	if spot.is_empty():
		push_warning("peche : pas d’eau devant")
		return
	begin()
	var bits := what.split(":")
	if bits[0] == "ready":
		return
	game.later(0.8, func():
		place_target(0.45)
		at = fall if fall != Vector3.INF else spot.at
		reach = 9.0
		bobber.show()
		line.show()
		target.hide()
		arrange()
		if bits.size() > 1:
			prey = size_up(Table.find(bits[1]))
			Fish.dress(shoal[0].node, bits[1])
		if bits[0] == "bite":
			plan = [[0.0, "bite"]]
		elif bits[0] == "fight":
			hook()
		elif bits[0] == "show":
			hook()
			take_out())
