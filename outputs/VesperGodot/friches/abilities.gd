extends RefCounted
## The eighteen techniques of the hunters, and what sets each class apart in a fight:
##   ROOK   point-blank blasts that shove, a blow that grows with the hits he soaked up
##   WISP   sparks jump from part to part, charge them, and every dash feeds the carbine
##   VICAR  patience behind the scope, marks that open the weak points, a circle of candles
##   BRIAR  every third arrow makes the thorns burst; vines pin the legs and feed her
##   CINDER flames that pile up, blasts she rides
##   RIME   frost that builds up shot after shot until the beast stands still, then shatters
##
## Beasts may implement apply_status(name, strength, seconds) with name in "root", "slow",
## "freeze", "mark", "burn"; without it only the damage and the visuals apply.

const Shapes := preload("res://friches/fx_shapes.gd")
const ICE := preload("res://friches/fx_ice.gdshader")
const VINE := preload("res://friches/fx_vine.gdshader")
const Viewmodel := preload("res://friches/viewmodel.gd")

const WARM := Color(1.0, 0.80, 0.50)
const FIRE := Color(1.0, 0.55, 0.22)
const VOLT := Color(0.72, 0.68, 1.0)
const FROST := Color(0.74, 0.90, 1.0)
const LEAF := Color(0.27, 0.34, 0.13)
const BURN_DPS := 9.0
const BURN_TIME := 5.0
const FREEZE_TIME := 2.4

static var meshes := {}

var p = null
var fx = null
var rng := RandomNumberGenerator.new()
var key := "rook"
var zones: Array = []            # lasting areas: vines, fire, ice, candles
var marks := {}                  # beast id -> its conditions
var delayed: Array = []          # [seconds, Callable]
var ice_mat: ShaderMaterial
var vine_mat: ShaderMaterial

var iron := 0.0
var absorbed := 0.0
var absorbed_left := 0.0
var leap := ""                   # sunburst rising / slamming, backdraft
var leap_time := 0.0
var overdrive := 0.0
var judgment := 0
var judgment_left := 0.0
var graft := 0.0
var skate := 0.0
var skate_dir := Vector3.FORWARD
var skate_trail := 0.0
var skate_struck := {}
var wave := {}
var spark_count := 0
var ice_time := 0.0              # > 0 while the hunter stands on ice
var renew_near := 0.0
var glow := 0.0                  # weapon aura level
var clock := 0.0


func setup(player) -> void:
	p = player
	fx = player.fx
	rng.randomize()
	if not fx.quiet:
		prepare()


func on_class() -> void:
	key = p.kit.key
	for z in zones:
		drop_zone(z)
	zones.clear()
	delayed.clear()
	iron = 0.0
	absorbed = 0.0
	leap = ""
	overdrive = 0.0
	judgment = 0
	graft = 0.0
	skate = 0.0
	wave = {}
	ice_time = 0.0
	renew_near = 0.0


## Everything heavy is grown while loading, never in the middle of a fight, and shown once,
## smaller than a pixel, so that no shader is left to compile at the first cast.
func prepare() -> void:
	if not meshes.has("patch"):
		meshes["patch"] = Shapes.brambles(4.6, 34, 1.7, 0.0, 4)
		meshes["grove"] = Shapes.brambles(9.5, 54, 2.3, 0.45, 9)
		meshes["burst"] = Shapes.brambles(0.9, 7, 0.8, 0.0, 2)
	if not meshes.has("ice0"):
		for i in 4:
			meshes["ice%d" % i] = Shapes.crystals(5 + i, 31 + i)
	ice_mat = ShaderMaterial.new()
	ice_mat.shader = ICE
	ice_mat.set_shader_parameter("noise", fx.noise_tex)
	vine_mat = ShaderMaterial.new()
	vine_mat.shader = VINE
	vine_mat.set_shader_parameter("grain", Viewmodel.tex("wood_c"))
	vine_mat.set_shader_parameter("relief", Viewmodel.tex("wood_n"))
	var sheet := Shapes.ice_sheet(Vector3.ZERO, 1.0, func(_q): return 0.0, 1, 12)
	fx.warm([[meshes.ice0, ice_mat], [sheet, ice_mat], [meshes.burst, vine_mat], [Viewmodel.rod(0.045, 0.4, 0.038, 12), wax()]])


# ---------------------------------------------------------------- answers to the player

func ult_active() -> bool:
	return overdrive > 0.0 or judgment > 0 or not wave.is_empty() or leap in ["rise", "slam"]

func taken_scale() -> float:
	return 0.3 if iron > 0.0 else 1.0

func absorb(x: float) -> void:
	absorbed = minf(absorbed + x, 300.0)
	absorbed_left = 14.0
	fx.sparks(p.vm.muzzle_global(), -p.aim_dir(), 8)

func unshakable() -> bool:
	return iron > 0.0 or leap in ["rise", "slam"]

func dash_recharge_mult() -> float:
	return 1.35 if key == "wisp" else 1.0

func regen() -> float:
	return (20.0 if renew_near > 0.0 else 0.0) + (9.0 if graft > 0.0 else 0.0) + grove_heal()

func speed_mult() -> float:
	return (1.12 if overdrive > 0.0 else 1.0) * (1.22 if ice_time > 0.0 and key == "rime" else 1.0)

func on_ice() -> float:
	return ice_time

func iframe_mult() -> float:
	return 1.0 + (float(p.stat("speed", 1.0)) - 1.0) * 1.2

func free_dash() -> bool:
	return overdrive > 0.0

func fire_rate() -> float:
	return 1.7 if overdrive > 0.0 else 1.0

func free_ammo() -> bool:
	return overdrive > 0.0

func reload_speed() -> float:
	return 1.6 if renew_near > 0.0 else 1.0

func lifesteal(beast) -> float:
	if key != "briar" or graft <= 0.0:
		return 0.0
	return 0.14 if state_of(beast).root > 0.0 else 0.05

func damage_scale(beast, _info: Dictionary) -> float:
	var s := state_of(beast)
	return s.brittle if s.frozen > 0.0 else 1.0

func weak_scale(beast) -> float:
	return 1.35 if state_of(beast).mark > 0.0 else 1.0


func grove_heal() -> float:
	for z in zones:
		if z.kind == "grove" and flat(z.at, p.global_position) < z.radius:
			return 16.0
	return 0.0


static func flat(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x - b.x, a.z - b.z).length()


## Weapon aura shown while a technique is active: [colour with strength, style].
func aura() -> Array:
	if iron > 0.0:
		return [Color(0.50, 0.50, 0.47, minf(iron, 1.0)), 3.0]
	if overdrive > 0.0:
		return [Color(VOLT, minf(overdrive, 1.0)), 2.0]
	if judgment > 0:
		return [Color(WARM, 0.9), 0.0]
	if skate > 0.0 or ice_time > 0.0 and key == "rime":
		return [Color(FROST, 0.6), 1.0]
	return [Color(0, 0, 0, 0), 0.0]


# ---------------------------------------------------------------- conditions of the beasts

func state_of(beast) -> Dictionary:
	var id: int = beast.get_instance_id()
	if not marks.has(id):
		marks[id] = {"beast": beast, "frost": 0.0, "frozen": 0.0, "brittle": 1.0, "ice": [], "root": 0.0, "mark": 0.0, "burn": 0, "burn_left": 0.0,
			"tick": 0.0, "charges": {}, "thorns": 0, "part": "body", "fx": 0.0, "calm": 0.0}
	return marks[id]


func status(beast, name: String, strength: float, seconds: float) -> void:
	if beast.has_method("apply_status"):
		beast.apply_status(name, strength, seconds)


func alive(beast) -> bool:
	return is_instance_valid(beast) and beast.state != "dead"


func burn(beast, stacks: int) -> void:
	var s := state_of(beast)
	s.burn = mini(int(s.burn) + stacks, 4)
	s.burn_left = BURN_TIME
	status(beast, "burn", s.burn / 4.0, BURN_TIME)


func add_frost(beast, amount: float) -> void:
	var s := state_of(beast)
	if s.frozen > 0.0 or s.calm > 0.0:
		return
	s.frost += amount
	if s.frost >= 100.0:
		freeze(beast, FREEZE_TIME, 1.25)
	elif s.frost > 40.0:
		status(beast, "slow", s.frost / 200.0, 1.5)


func freeze(beast, seconds: float, brittle: float) -> void:
	var s := state_of(beast)
	s.frost = 0.0
	s.frozen = maxf(s.frozen, seconds)
	s.brittle = maxf(brittle, s.brittle)
	status(beast, "freeze", 1.0, seconds)
	p.game.sfx("crystal_shatter", beast.global_position, -4.0)
	if fx.quiet or not s.ice.is_empty():
		return
	var boxes: Array = beast.hitboxes()
	if boxes.is_empty():
		return
	# Ice breaks out of both flanks, wherever the hunter stands, and grips the ground.
	var step := maxi(1, boxes.size() / 9)
	var across: Vector3 = beast.global_transform.basis.x.normalized()
	for i in range(0, boxes.size(), step):
		var h: Dictionary = boxes[i]
		for side in [-1.0, 1.0]:
			var out: Vector3 = (across * side + Vector3(rng.randf_range(-0.5, 0.5), rng.randf_range(-0.1, 0.9), rng.randf_range(-0.5, 0.5))).normalized()
			ice_on(s, i, h.center, out, h.radius * 0.98, clampf(h.radius * 1.15, 0.45, 1.5))
		fx.spray("mist", 2, h.center, Vector3.UP, 0.8, Vector2(0.4, 1.4), Color(0.86, 0.92, 0.95, 0.5), Vector2(0.4, 0.8), Vector2(0.8, 1.6), h.radius)
	var feet: Vector3 = fx.ground_under(beast.global_position + Vector3.UP)
	if feet.y > -INF and absf(feet.y - beast.global_position.y) < 2.0:
		var girth := 0.0
		for h in boxes:
			girth = maxf(girth, Vector2(h.center.x - feet.x, h.center.z - feet.z).length() * 0.62)
		for k in 9:
			var a := TAU * (k + rng.randf() * 0.7) / 9.0
			var ring := Vector3(cos(a), 0, sin(a))
			ice_on(s, -1, feet + ring * girth * rng.randf_range(0.75, 1.1) - Vector3.UP * 0.08, (Vector3.UP + ring * rng.randf_range(0.1, 0.6)).normalized(), 0.0, rng.randf_range(0.55, 1.15))
		fx.mark("frost", feet, Vector3.UP, girth * 1.3, seconds + 5.0)


## Cluster of crystals growing along `out`, carried by hitbox `index` (-1: rooted in the ground).
func ice_on(s: Dictionary, index: int, center: Vector3, out: Vector3, depth: float, size: float) -> void:
	var node := piece(meshes.get("ice%d" % (rng.randi() % 4), Shapes.crystals(5, 3)), ice_mat)
	var x := out.cross(Vector3(0.3, 0.1, 0.9)).normalized()
	var turn := Basis(x, out, x.cross(out))
	fx.add_child(node)
	node.global_transform = Transform3D(turn * Basis.from_scale(Vector3.ONE * size * 0.02), center + out * depth)
	node.set_instance_shader_parameter("grow", 1.0)
	s.ice.append({"node": node, "index": index, "at": center, "offset": out * depth, "size": size, "basis": turn, "age": -rng.randf() * 0.12})


func shatter(s: Dictionary) -> void:
	for c in s.ice:
		if is_instance_valid(c.node):
			var at: Vector3 = c.node.global_position
			fx.spray("shard", 9, at, Vector3.UP * 0.4, 1.5, Vector2(2.0, 7.0), Color(0.76, 0.88, 0.92), Vector2(0.04, 0.13), Vector2(0.6, 1.4), 0.3)
			fx.spray("mist", 2, at, Vector3.UP, 1.0, Vector2(0.5, 1.5), Color(0.88, 0.93, 0.96, 0.5), Vector2(0.3, 0.7), Vector2(0.6, 1.2), 0.3)
			c.node.queue_free()
	s.ice.clear()


func conditions(dt: float) -> void:
	for id in marks.keys():
		var s: Dictionary = marks[id]
		if not alive(s.beast):
			shatter(s)
			marks.erase(id)
			continue
		s.root = maxf(0.0, s.root - dt)
		s.mark = maxf(0.0, s.mark - dt)
		s.calm = maxf(0.0, s.calm - dt)
		if s.frozen > 0.0:
			s.frozen -= dt
			var boxes: Array = s.beast.hitboxes() if not s.ice.is_empty() else []
			for c in s.ice:
				if c.index < boxes.size() and is_instance_valid(c.node):
					c.age += dt
					var k := smoothstep(0.0, 0.22, float(c.age))
					var root: Vector3 = c.at if c.index < 0 else boxes[c.index].center
					c.node.global_transform = Transform3D(Basis(c.basis) * Basis.from_scale(Vector3.ONE * c.size * maxf(k, 0.02)), root + c.offset)
			if s.frozen <= 0.0:
				s.calm = 1.5         # a beast cannot be frozen twice in a row
				shatter(s)
				var burst_scale: float = s.brittle
				s.brittle = 1.0
				p.game.sfx("crystal_shatter", s.beast.global_position)
				p.strike(s.beast, s.part, 150.0 * burst_scale / 1.25, s.beast.focus_point() if s.beast.has_method("focus_point") else s.beast.global_position + Vector3.UP * 1.5,
					{"kind": "ability", "weapon": "Éclats de givre", "weak_mult": 1.0, "tech": true, "stagger": 40.0})
		elif s.frost > 0.0:
			s.frost = maxf(0.0, s.frost - dt * 6.0)
		if s.burn > 0:
			s.burn_left -= dt
			s.tick += dt
			if s.tick >= 0.5:
				s.tick = 0.0
				tick_damage(s.beast, s.part, s.burn * BURN_DPS * 0.5, "Brûlure")
			s.fx += dt
			if s.fx > 0.10 and alive(s.beast):
				s.fx = 0.0
				var at := skin_point(s.beast)
				for k in s.burn:
					fx.emit("flame", at + jitter(0.25), Vector3(0, rng.randf_range(0.8, 1.8), 0), Color.WHITE, rng.randf_range(0.35, 0.75), rng.randf_range(0.35, 0.6))
				fx.emit("smoke", at + Vector3.UP * 0.4, Vector3(0, 1.4, 0), Color(0.24, 0.22, 0.20, 0.4), 0.4, 1.3)
			if s.burn_left <= 0.0:
				s.burn = 0


## Random point on the hide of a beast.
func skin_point(beast) -> Vector3:
	var boxes: Array = beast.hitboxes()
	if boxes.is_empty():
		return beast.global_position
	var h: Dictionary = boxes[rng.randi() % boxes.size()]
	return h.center + Vector3(rng.randf_range(-1, 1), rng.randf_range(-0.2, 1), rng.randf_range(-1, 1)).normalized() * h.radius * 0.9


func jitter(r: float) -> Vector3:
	return Vector3(rng.randf_range(-r, r), rng.randf_range(-r, r), rng.randf_range(-r, r))


## Damage over time: quiet, no impact, no hit marker.
func tick_damage(beast, part: String, amount: float, label: String) -> void:
	if not alive(beast):
		return
	var at: Vector3 = beast.focus_point() if beast.has_method("focus_point") else beast.global_position + Vector3.UP * 1.5
	p.strike(beast, part, amount, at + jitter(0.4), {"kind": "ability", "weapon": label, "weak_mult": 1.0, "tech": true, "silent": true, "stagger": 0.0, "dot": true})


## Called for every bullet, arrow or pellet group that bit.
func on_gun_hit(beast, part: String, point: Vector3, result: Dictionary) -> void:
	if not alive(beast):
		return
	var s := state_of(beast)
	s.part = part
	match key:
		"wisp":
			spark_count += 1
			if spark_count >= 8:
				spark_count = 0
				var next := next_box(beast, part, point, {}, 7.0)
				if not next.is_empty():
					fx.arc(point, next.point, VOLT, 0.026, 0.16, 1)
					s.charges[next.part] = true
					p.strike(beast, next.part, 34.0, next.point, {"kind": "ability", "weapon": "Étincelle", "weak_mult": 1.0, "tech": true, "silent": true})
					p.hp = minf(p.max_hp, p.hp + 3.0)
		"vicar":
			if result.weak:
				# A weak point struck gives the cartridge back.
				p.ammo = mini(p.weapons.magazine_size(), p.ammo + 1)
		"briar":
			s.thorns += 1
			if s.thorns >= 3:
				s.thorns = 0
				delayed.append([0.16, func(): burst_thorns(beast, part, point)])
		"rime":
			add_frost(beast, float(p.gun.get("frost", 12.0)))
			fx.spray("snow", 4, point, -p.aim_dir(), 0.8, Vector2(0.5, 2.5), Color(0.86, 0.93, 0.98, 0.8), Vector2(0.014, 0.03), Vector2(0.4, 0.9))


func burst_thorns(beast, part: String, point: Vector3) -> void:
	if not alive(beast):
		return
	p.strike(beast, part, 95.0, point, {"kind": "ability", "weapon": "Épines", "weak_mult": 1.0, "tech": true, "stagger": 18.0})
	if fx.quiet:
		return
	var out: Vector3 = (p.eye_point() - point).normalized()
	var x := out.cross(Vector3.UP).normalized()
	var node := piece(meshes.burst, vine_mat)
	node.transform = Transform3D(Basis(x, out, x.cross(out)), point - out * 0.12)
	fx.keep(node, 1.5, func(n, t):
		n.set_instance_shader_parameter("grow", smoothstep(0.0, 0.16, t))
		n.set_instance_shader_parameter("wilt", smoothstep(0.6, 1.0, t)))
	fx.spray("leaf", 9, point, out, 0.9, Vector2(1.5, 4.5), LEAF, Vector2(0.05, 0.09), Vector2(1.0, 2.2))
	fx.spray("chip", 8, point, out, 0.7, Vector2(2.0, 6.0), Color(0.34, 0.24, 0.13), Vector2(0.012, 0.03), Vector2(0.4, 0.9))


## Closest other hit zone around a point (used by every arc).
func next_box(beast, part: String, from: Vector3, seen: Dictionary, reach: float) -> Dictionary:
	var best := {}
	var near := reach
	for h in beast.hitboxes():
		if h.part == part or seen.has(h.part):
			continue
		var d: float = from.distance_to(h.center) - h.radius
		if d < near:
			near = d
			best = {"beast": beast, "part": h.part, "point": h.center + (from - h.center).normalized() * h.radius * 0.9}
	return best


## What the hunter aims at: the zone under the reticle, else the closest one to the line.
func aim_target(reach: float, cone: float) -> Dictionary:
	var eye: Vector3 = p.eye_point()
	var dir: Vector3 = p.aim_dir()
	var hit: Dictionary = p.weapons.trace(eye, dir, reach)
	if hit.beast != null:
		return {"beast": hit.beast, "part": hit.part, "point": hit.point}
	var best := {}
	var score := cos(deg_to_rad(cone))
	for b in p.game.beasts:
		if not alive(b):
			continue
		for h in b.hitboxes():
			var to: Vector3 = h.center - eye
			var d := to.length()
			if d > reach + h.radius:
				continue
			var c: float = to.normalized().dot(dir) + h.radius / maxf(d, 1.0) * 0.4
			if c > score and p.ray(eye, h.center - to.normalized() * h.radius).is_empty():
				score = c
				best = {"beast": b, "part": h.part, "point": h.center - to.normalized() * h.radius}
	return best


## Weak points shown by the mark of VICAR (drawn by the reticle).
func revealed() -> Array:
	var out := []
	for id in marks:
		var s: Dictionary = marks[id]
		if s.mark <= 0.0 or not alive(s.beast) or not "species" in s.beast:
			continue
		var species = s.beast.species
		var parts: Dictionary = species.get("parts", {}) if species is Dictionary else {}
		for h in s.beast.hitboxes():
			if parts.get(h.part, {}).get("weak", false):
				out.append(h.center)
	return out


# ---------------------------------------------------------------- casting

func use(slot: int) -> bool:
	var a: Dictionary = p.kit.ultimate if slot == 2 else p.kit.abilities[slot]
	p.vm.cast_style = "push"
	if a.id in ["overdrive", "judgment", "graft", "skate"]:
		return kindle(a.id, a)
	return call(a.id, a)


func blow(e: Dictionary, amount: float, label: String, weak := 1.3, stagger := 60.0) -> Dictionary:
	return p.strike(e.beast, e.part, amount, e.point, {"kind": "ability", "weapon": label, "weak_mult": weak, "tech": true, "stagger": stagger,
		"dir": (e.point - p.eye_point()).normalized()})


func ground(at: Vector3) -> Vector3:
	return fx.ground_under(at)


func piece(mesh: Mesh, material: Material) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.material_override = material
	n.top_level = true
	n.layers = 2
	return n


# --- ROOK

func shockwave(a: Dictionary) -> bool:
	var airborne: bool = not p.is_on_floor()
	var bonus := minf(absorbed * 0.9, 220.0)
	var power: float = a.power * (1.6 if airborne else 1.0) + bonus
	absorbed = 0.0
	p.vm.cast_style = "slam"
	if airborne:
		p.velocity.y = minf(p.velocity.y, -15.0)
	delayed.append([0.13, func():
		var fwd: Vector3 = p._forward()
		var feet: Vector3 = p.global_position
		p.add_trauma(0.5)
		p.vm.punch(Vector3(2.5, 0, 0))
		var hit := {}
		for step in [2.0, 4.5, 7.0, 9.5]:
			for e in p.game.beasts_near(feet + fwd * step + Vector3.UP * 1.0, 1.2 + step * 0.34):
				if not hit.has(e.beast):
					hit[e.beast] = true
					blow(e, power, a.name, 1.3, 140.0)
		if not hit.is_empty():
			p.game.hitstop(0.05)
		quake(feet, fwd, 10.0, 1.0 + bonus / 220.0)])
	return true


## A front of dust and broken stone running along the ground.
func quake(feet: Vector3, fwd: Vector3, reach: float, power: float) -> void:
	if fx.quiet:
		return
	var side := fwd.cross(Vector3.UP).normalized()
	fx.shock_ring(feet + fwd * 1.6 + Vector3.UP * 0.5, reach * 0.62, 0.42)
	fx.dust_ring(feet + fwd * 1.2, 2.0, 12)
	var steps := 9
	for i in steps:
		var d := lerpf(1.4, reach, float(i) / (steps - 1))
		fx.later(0.022 * i, func():
			for lane in [-0.8, -0.28, 0.26, 0.82]:
				var at := ground(feet + fwd * d + side * lane * d * 0.48 + jitter(0.25) + Vector3.UP * 1.2)
				if is_inf(at.y):
					continue
				var out: Vector3 = (fwd + side * lane * 0.5).normalized()
				fx.emit("dust", at + Vector3.UP * 0.2, out * rng.randf_range(3.0, 6.0) + Vector3.UP * rng.randf_range(1.0, 3.2), Color(fx.DUST, 0.75), rng.randf_range(0.35, 0.65) * power, rng.randf_range(0.8, 1.7))
				fx.spray("chip", 4, at, (out + Vector3.UP * 1.6).normalized(), 0.45, Vector2(3.0, 7.5), Color(0.50, 0.47, 0.40), Vector2(0.02, 0.085), Vector2(0.6, 1.2)))
	for k in 3:
		var at := ground(feet + fwd * (1.8 + k * 2.7) + Vector3.UP * 1.2)
		if not is_inf(at.y):
			fx.mark("crack", at, Vector3.UP, 1.3 + k * 0.45, 16.0)


func iron_skin(a: Dictionary) -> bool:
	p.vm.cast_style = "raise"
	iron = a.power
	absorbed = 0.0
	fx.shock_ring(p.global_position + Vector3.UP, 2.2, 0.3, Vector3.UP, 0.5)
	fx.sparks(p.vm.hand_global(), p.aim_dir(), 14)
	return true


func sunburst(_a: Dictionary) -> bool:
	p.vm.cast_style = "raise"
	leap = "rise"
	leap_time = 0.0
	var fwd: Vector3 = p._forward()
	p.velocity = fwd * 8.0 + Vector3.UP * 12.5
	p.launched()
	p.iframes = maxf(p.iframes, 1.6)
	fx.dust_ring(p.global_position, 2.2, 14)
	return true


func dawn() -> void:
	var a: Dictionary = p.kit.ultimate
	var feet: Vector3 = p.global_position
	for e in p.game.beasts_near(feet + Vector3.UP, 9.0):
		blow(e, a.power, a.name, 1.2, 400.0)
	p.add_trauma(0.8)
	p.game.hitstop(0.08)
	p.game.sfx("explosion", feet)
	p.vm.punch(Vector3(4.0, 0, 0))
	if fx.quiet:
		return
	var hub := feet + Vector3.UP * 0.5
	fx.flash(hub + Vector3.UP * 1.5, Color(1.0, 0.80, 0.52), 5.0, 26.0, 0.7)
	fx.shock_ring(hub, 11.0, 0.6)
	fx.dust_ring(feet, 5.0, 26, Color(0.74, 0.64, 0.48))
	fx.mark("crack", feet, Vector3.UP, 4.6, 24.0)
	fx.mark("scorch", feet, Vector3.UP, 2.0, 24.0)
	for i in 15:
		# Rays of the rising sun: veils of light leaning outwards.
		var b := TAU * (i + rng.randf() * 0.6) / 15.0
		var d := Vector3(cos(b), rng.randf_range(0.55, 1.5), sin(b)).normalized()
		var from := hub + Vector3(cos(b), 0, sin(b)) * rng.randf_range(0.8, 1.6)
		fx.ribbon(PackedVector3Array([from, from + d * rng.randf_range(4.0, 9.0)]), Color(1.0, 0.88, 0.68, rng.randf_range(0.24, 0.44)), rng.randf_range(0.7, 1.9), rng.randf_range(0.5, 1.0), {"soft": 1.0, "heat": 0.2, "head": 2.2, "to": 0.0, "fade": 1.6})
	fx.spray("ember", 60, hub, Vector3.UP, 1.5, Vector2(2.0, 9.0), Color(1.0, 0.70, 0.32), Vector2(0.018, 0.045), Vector2(1.0, 3.0), 2.5)
	fx.spray("chip", 34, feet, Vector3.UP, 0.8, Vector2(4.0, 12.0), Color(0.36, 0.33, 0.27), Vector2(0.02, 0.07), Vector2(0.8, 1.6), 2.5)


# --- WISP

func chain_arc(a: Dictionary) -> bool:
	var t := aim_target(45.0, 14.0)
	if t.is_empty():
		p._notice("Aucune bête à portée")
		return false
	var seen := {}
	var from: Vector3 = p.vm.hand_global()
	var last := t
	for i in 5:
		var link := last
		seen[link.part] = true
		var start := from
		delayed.append([0.06 * i, func():
			if not alive(link.beast):
				return
			fx.arc(start, link.point, VOLT, 0.055, 0.3, 4)
			fx.spray("spark", 12, link.point, (start - link.point).normalized(), 0.9, Vector2(3.0, 9.0), Color(0.80, 0.80, 1.0), Vector2(0.005, 0.010), Vector2(0.15, 0.4))
			state_of(link.beast).charges[link.part] = true
			blow(link, a.power, a.name, 1.3, 14.0)])
		from = link.point
		last = next_box(link.beast, link.part, link.point, seen, 9.0)
		if last.is_empty():
			for e in p.game.beasts_near(link.point, 16.0):
				if e.beast != link.beast:
					last = e
					seen = {}
					break
		if last.is_empty():
			break
	p.add_trauma(0.12)
	return true


func siphon(a: Dictionary) -> bool:
	var pulled := []
	for b in p.game.beasts:
		if alive(b) and b.global_position.distance_to(p.global_position) < 40.0:
			var s := state_of(b)
			for h in b.hitboxes():
				if s.charges.has(h.part) and pulled.size() < 5:
					pulled.append({"beast": b, "part": h.part, "point": h.center})
					s.charges.erase(h.part)
			s.charges.clear()
	if pulled.is_empty():
		var t := aim_target(24.0, 20.0)
		if t.is_empty():
			p._notice("Aucune charge à drainer")
			return false
		pulled.append(t)
	p.vm.cast_style = "raise"
	for i in pulled.size():
		var e: Dictionary = pulled[i]
		delayed.append([0.07 * i, func():
			if not alive(e.beast):
				return
			blow(e, 36.0, a.name, 1.0, 6.0)
			p.hp = minf(p.max_hp, p.hp + a.power)
			p.cooldowns[0] = maxf(0.0, p.cooldowns[0] - 1.1)
			stream(e.point)])
	return true


## Light drawn out of a wound and into the left hand.
func stream(from: Vector3) -> void:
	if fx.quiet:
		return
	var hand: Vector3 = p.vm.hand_global()
	var mid := from.lerp(hand, 0.45) + Vector3(rng.randf_range(-1, 1), rng.randf_range(0.4, 1.8), rng.randf_range(-1, 1)) * from.distance_to(hand) * 0.12
	var pts := PackedVector3Array()
	for i in 15:
		var t := i / 14.0
		pts.append(from.lerp(mid, t).lerp(mid.lerp(hand, t), t))
	fx.ribbon(pts, Color(0.74, 0.70, 1.0, 0.35), 0.16, 0.55, {"soft": 1.0, "heat": 0.3, "head": 0.15, "fade": 1.2})
	fx.ribbon(pts, Color(0.82, 0.86, 1.0, 0.8), 0.018, 0.4, {"heat": 1.6, "head": 0.4, "fade": 1.4})
	for i in 14:
		var t := rng.randf() * 0.8
		var at := pts[int(t * 14)]
		var d := (hand - at)
		fx.emit("mote", at + jitter(0.12), d * rng.randf_range(1.2, 2.0), Color(0.80, 0.84, 1.0), rng.randf_range(0.014, 0.03), rng.randf_range(0.35, 0.6))


# --- VICAR

func smite(a: Dictionary) -> bool:
	var t := aim_target(130.0, 9.0)
	if t.is_empty():
		p._notice("Aucune bête à marquer")
		return false
	p.vm.cast_style = "raise"
	var s := state_of(t.beast)
	delayed.append([0.12, func():
		if not alive(t.beast):
			return
		s.mark = 10.0
		status(t.beast, "mark", 1.0, 10.0)
		blow(t, a.power, a.name, 1.5, 30.0)
		p.game.sfx("ultimate_ready", t.point, -6.0)
		column(t.point)])
	return true


## A shaft of evening light falls on the beast.
func column(at: Vector3) -> void:
	if fx.quiet:
		return
	var top := at + Vector3(rng.randf_range(-3, 3), 26.0, rng.randf_range(-3, 3))
	fx.ribbon(PackedVector3Array([top, at + (at - top).normalized() * 1.5]), Color(1.0, 0.82, 0.52, 0.34), 1.8, 1.1, {"soft": 1.0, "heat": 0.15, "tail": 0.5, "from": 0.0, "fade": 1.3})
	fx.ribbon(PackedVector3Array([top, at]), Color(1.0, 0.90, 0.68, 0.65), 0.28, 0.45, {"soft": 0.6, "heat": 0.9, "from": 0.0, "fade": 1.6})
	fx.flash(at + Vector3.UP, WARM, 5.0, 11.0, 0.7)
	fx.spray("mote", 26, at, Vector3.UP, 1.2, Vector2(0.6, 3.2), Color(1.0, 0.84, 0.54), Vector2(0.016, 0.04), Vector2(0.7, 1.8), 0.8)


func renew(a: Dictionary) -> bool:
	p.vm.cast_style = "raise"
	p.ammo = p.weapons.magazine_size()
	p.weapons.cancel_reload()
	var at := ground(p.global_position + Vector3.UP)
	var candles := []
	for i in 9:
		var b := TAU * i / 9.0
		var c := ground(at + Vector3(cos(b), 0, sin(b)) * 4.1 + Vector3.UP * 1.2)
		if not is_inf(c.y) and absf(c.y - at.y) < 1.5:
			candles.append(c + Vector3.UP * rng.randf_range(0.14, 0.30))
	var z := {"kind": "renew", "at": at, "radius": 4.6, "left": 7.0, "life": 7.0, "heal": a.power, "candles": candles, "fx": 0.0}
	if not fx.quiet:
		z.node = candle_ring(candles, at)
	zones.append(z)
	return true


func wax() -> StandardMaterial3D:
	# No subsurface scattering: it would switch the whole scene to another render path.
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.78, 0.70, 0.56)
	m.roughness = 0.55
	m.emission_enabled = true
	m.emission = Color(0.55, 0.28, 0.10)
	m.emission_energy_multiplier = 0.5
	return m


func candle_ring(points: Array, at: Vector3) -> Node3D:
	var root := Node3D.new()
	root.top_level = true
	fx.add_child(root)
	root.global_position = at
	var candle := wax()
	for c in points:
		var h := 0.42
		var n := Viewmodel.part(Viewmodel.rod(0.045, h, 0.038, 12), candle, c - at - Vector3.UP * (h * 0.5 + 0.02))
		n.layers = 2
		root.add_child(n)
	var l := OmniLight3D.new()
	l.position = Vector3.UP * 1.1
	l.light_color = Color(1.0, 0.74, 0.42)
	l.light_energy = 1.7
	l.omni_range = 8.0
	l.shadow_enabled = false
	root.add_child(l)
	return root


## A holy shot runs through everything on its line. True when one was fired.
func holy_shot(eye: Vector3, dir: Vector3) -> bool:
	if judgment <= 0:
		return false
	judgment -= 1
	var wall: Dictionary = p.ray(eye, eye + dir * 170.0)
	var end: Vector3 = wall.position if not wall.is_empty() else eye + dir * 170.0
	var reach := eye.distance_to(end)
	for b in p.game.beasts:
		if not alive(b):
			continue
		var crossed := {}
		for h in b.hitboxes():
			var along: float = (h.center - eye).dot(dir)
			if along < 0.0 or along > reach + h.radius:
				continue
			var near: Vector3 = eye + dir * along
			if near.distance_to(h.center) < h.radius + 0.12 and not crossed.has(h.part) and crossed.size() < 4:
				crossed[h.part] = near - dir * h.radius * 0.8
		var n := 0
		for part in crossed:
			blow({"beast": b, "part": part, "point": crossed[part]}, float(p.kit.ultimate.power) * (1.0 if n == 0 else 0.6), p.kit.ultimate.name, 1.7, 60.0)
			n += 1
	if not wall.is_empty():
		p.weapons.scenery({"point": end, "normal": wall.normal, "water": false}, dir, 2.2)
	p.add_trauma(0.35)
	if not fx.quiet:
		var from: Vector3 = p.weapons.muzzle_point()
		fx.ribbon(PackedVector3Array([from, end]), Color(1.0, 0.84, 0.56, 0.42), 0.55, 0.75, {"soft": 1.0, "heat": 0.2, "tail": 0.35, "fade": 1.5})
		fx.ribbon(PackedVector3Array([from, end]), Color(1.0, 0.92, 0.74, 0.95), 0.07, 0.32, {"heat": 2.6, "fade": 1.6})
		fx.flash(end - dir, WARM, 6.0, 12.0, 0.35)
		fx.muzzle(from, dir, WARM, 2.0)
		for i in 34:
			var at := from.lerp(end, pow(rng.randf(), 1.6) * minf(1.0, 45.0 / reach))
			fx.emit("mote", at + jitter(0.16), jitter(0.5) + Vector3.UP * 0.3, Color(1.0, 0.84, 0.54), rng.randf_range(0.012, 0.032), rng.randf_range(0.6, 1.6))
	return true


# --- BRIAR

func bramble(a: Dictionary) -> bool:
	p.vm.cast_style = "throw"
	delayed.append([0.17, func():
		var pod := Node3D.new()
		var seed_mat := StandardMaterial3D.new()
		seed_mat.albedo_color = Color(0.32, 0.24, 0.12)
		seed_mat.roughness = 0.7
		var ball := SphereMesh.new()
		ball.radius = 0.055
		ball.height = 0.15
		pod.add_child(Viewmodel.part(ball, seed_mat))
		p.weapons.launch(pod, p.eye_point() + p.aim_dir() * 0.3, p.weapons.lob(24.0, 0.10), 13.0, func(_item, hit):
			sprout(hit.beast.global_position + Vector3.UP if hit.beast != null else hit.point - hit.dir * 0.3, a),
			{"shown": p.vm.hand_global(), "spin": 11.0, "trail": func(at: Vector3, _v: Vector3, _age: float):
				if rng.randf() < 0.4:
					fx.emit("leaf", at, jitter(0.6), LEAF, 0.05, 0.9)})])
	return true


func sprout(at: Vector3, a: Dictionary) -> void:
	var g := ground(at)
	if is_inf(g.y):
		return
	p.game.sfx("roots", g)
	var z := {"kind": "bramble", "at": g, "radius": 4.5, "left": 6.0, "life": 6.0, "every": 0.3, "tick": 0.0, "damage": a.power, "seen": {}, "fx": 0.0}
	if not fx.quiet:
		z.node = vines(g, "patch")
		fx.dust_ring(g, 3.0, 14, Color(0.40, 0.33, 0.23))
		fx.spray("leaf", 22, g, Vector3.UP, 1.0, Vector2(2.0, 6.0), LEAF, Vector2(0.05, 0.10), Vector2(1.2, 2.8), 3.0)
		fx.spray("chip", 16, g, Vector3.UP, 0.8, Vector2(2.0, 6.0), Color(0.18, 0.13, 0.085), Vector2(0.02, 0.06), Vector2(0.6, 1.2), 3.0)
	zones.append(z)


func vines(at: Vector3, id: String) -> MeshInstance3D:
	var node := piece(meshes[id], vine_mat)
	fx.add_child(node)
	var n: Vector3 = p.game.world.terrain.normal(at.x, at.z) if "world" in p.game else Vector3.UP
	var x := n.cross(Vector3.FORWARD).normalized()
	node.global_transform = Transform3D(Basis(x, n, x.cross(n)) * Basis(Vector3.UP, rng.randf() * TAU), at)
	node.set_instance_shader_parameter("grow", 0.0)
	return node


func wild_bloom(a: Dictionary) -> bool:
	p.vm.cast_style = "slam"
	var g := ground(p.global_position + Vector3.UP)
	if is_inf(g.y):
		return false
	var z := {"kind": "grove", "at": g, "radius": 10.0, "left": 10.0, "life": 10.0, "every": 0.5, "tick": 0.0, "damage": a.power, "seen": {}, "fx": 0.0}
	if not fx.quiet:
		z.node = vines(g, "grove")
		fx.dust_ring(g, 5.0, 24, Color(0.40, 0.33, 0.23))
		fx.shock_ring(g + Vector3.UP * 0.6, 10.0, 0.7, Vector3.UP, 0.6)
		fx.spray("leaf", 60, g, Vector3.UP, 1.2, Vector2(3.0, 9.0), LEAF, Vector2(0.05, 0.11), Vector2(1.6, 3.6), 6.0)
	p.game.sfx("roots", g)
	p.add_trauma(0.4)
	zones.append(z)
	return true


# --- CINDER

func firebomb(a: Dictionary) -> bool:
	p.vm.cast_style = "throw"
	delayed.append([0.17, func():
		var node: Node3D = p.weapons.glowing_ball(0.07, FIRE, 5.0)
		p.weapons.launch(node, p.eye_point() + p.aim_dir() * 0.3, p.weapons.lob(21.0), 14.0, func(_item, hit):
			var at: Vector3 = hit.point - hit.dir * 0.2
			p.weapons.explode(at, 3.8, a.power, {"kind": "blast", "weapon": a.name, "weak_mult": 1.2, "tech": true, "dir": hit.dir, "stagger": 30.0}, 0.6)
			for e in p.game.beasts_near(at, 4.0):
				burn(e.beast, 2)
			ignite(at, 3.9, 6.0),
			{"shown": p.vm.hand_global(), "spin": -8.0, "trail": func(at: Vector3, v: Vector3, _age: float):
				fx.emit("flame", at, v * 0.12 + Vector3.UP * 0.4, Color.WHITE, rng.randf_range(0.14, 0.26), 0.26)
				fx.emit("smoke", at, Vector3.UP * 0.5, Color(0.22, 0.20, 0.18, 0.35), 0.14, 0.8)})])
	return true


func ignite(at: Vector3, radius: float, seconds: float) -> void:
	var g := ground(at)
	if is_inf(g.y) or at.y - g.y > 6.0:
		return
	var z := {"kind": "fire", "at": g, "radius": radius, "left": seconds, "life": seconds, "every": 0.5, "tick": 0.3, "damage": 15.0, "fx": 0.0, "spots": []}
	if not fx.quiet:
		for i in int(10 + radius * 5):
			var b := rng.randf() * TAU
			var r := radius * sqrt(rng.randf())
			var s := ground(g + Vector3(cos(b) * r, 1.3, sin(b) * r))
			if not is_inf(s.y) and absf(s.y - g.y) < 1.6:
				z.spots.append(s)
		var l := OmniLight3D.new()
		l.top_level = true
		l.light_color = Color(1.0, 0.52, 0.22)
		l.omni_range = radius * 2.6
		l.shadow_enabled = false
		fx.add_child(l)
		l.global_position = g + Vector3.UP * 1.0
		z.node = l
	zones.append(z)


func backdraft(a: Dictionary) -> bool:
	p.vm.cast_style = "slam"
	leap = "backdraft"
	leap_time = 0.0
	var feet: Vector3 = p.global_position
	var fwd: Vector3 = p._forward()
	p.velocity = Vector3(p.velocity.x, 0, p.velocity.z) * 0.6 + fwd * 7.0 + Vector3.UP * 12.0
	p.launched()
	p.iframes = maxf(p.iframes, 0.35)
	p.game.sfx("explosion", feet, -4.0)
	fx.explosion(feet + Vector3.UP * 0.2, 2.4, 0.7)
	for e in p.game.beasts_near(feet + Vector3.UP, 3.5):
		blow(e, a.power * 0.4, a.name, 1.2, 30.0)
	return true


func backdraft_land() -> void:
	var a: Dictionary = p.kit.abilities[1]
	var feet: Vector3 = p.global_position
	p.weapons.explode(feet + Vector3.UP * 0.4, 5.2, a.power, {"kind": "blast", "weapon": a.name, "weak_mult": 1.2, "tech": true, "stagger": 70.0}, 0.7)
	p.velocity.y = 0.0
	for e in p.game.beasts_near(feet + Vector3.UP, 5.2):
		burn(e.beast, 2)
	if fx.quiet:
		return
	for i in 26:
		var b := TAU * i / 26.0
		var d := Vector3(cos(b), 0, sin(b))
		fx.emit("flame", feet + d * 2.2 + Vector3.UP * 0.1, d * rng.randf_range(5.0, 8.0) + Vector3.UP * 0.6, Color.WHITE, rng.randf_range(0.6, 1.1), rng.randf_range(0.35, 0.65))


func firebreak(a: Dictionary) -> bool:
	p.vm.cast_style = "push"
	var fwd: Vector3 = p._forward()
	wave = {"at": p.global_position + fwd * 1.5, "dir": fwd, "gone": 0.0, "power": a.power, "struck": {}, "fx": 0.0, "burnt": 0.0}
	if not fx.quiet:
		var l := OmniLight3D.new()
		l.top_level = true
		l.light_color = Color(1.0, 0.55, 0.25)
		l.light_energy = 5.0
		l.omni_range = 16.0
		l.shadow_enabled = false
		fx.add_child(l)
		wave.light = l
	p.add_trauma(0.5)
	p.game.sfx("explosion", p.global_position)
	return true


func run_wave(dt: float) -> void:
	if wave.is_empty():
		return
	var step := 23.0 * dt
	wave.gone += step
	wave.at += wave.dir * step
	var g := ground(wave.at + Vector3.UP * 2.0)
	if not is_inf(g.y):
		wave.at.y = lerpf(wave.at.y, g.y, 1.0 - exp(-dt * 14.0))
	var side: Vector3 = wave.dir.cross(Vector3.UP).normalized()
	var wide: float = 3.0 + wave.gone * 0.06
	for lane in [-0.75, 0.0, 0.75]:
		for e in p.game.beasts_near(wave.at + side * lane * wide + Vector3.UP * 1.3, 2.4):
			if not wave.struck.has(e.beast):
				wave.struck[e.beast] = true
				blow(e, wave.power, p.kit.ultimate.name, 1.3, 220.0)
				burn(e.beast, 4)
				p.game.hitstop(0.05)
	if not fx.quiet:
		wave.light.global_position = wave.at + Vector3.UP * 2.0
		wave.light.light_energy = rng.randf_range(4.2, 6.0)
		wave.fx += dt
		while wave.fx > 0.0:
			wave.fx -= 0.0032
			var u := rng.randf_range(-1, 1)
			var h := 1.0 - absf(u) * 0.45
			var at: Vector3 = wave.at + side * u * wide - wave.dir * rng.randf() * 0.9 + Vector3.UP * rng.randf_range(0.1, 0.7)
			fx.emit("flame", at, wave.dir * rng.randf_range(6.0, 13.0) + Vector3.UP * rng.randf_range(2.0, 5.5) * h, Color.WHITE, rng.randf_range(0.8, 1.6) * h, rng.randf_range(0.35, 0.75))
			if rng.randf() < 0.16:
				fx.emit("smoke", at + Vector3.UP * 1.6, wave.dir * 3.0 + Vector3.UP * rng.randf_range(1.5, 3.5), Color(0.15, 0.135, 0.12, 0.7), rng.randf_range(0.7, 1.2), rng.randf_range(1.2, 2.4))
			if rng.randf() < 0.30:
				fx.emit("ember", at + Vector3.UP, wave.dir * rng.randf_range(2.0, 8.0) + Vector3.UP * rng.randf_range(1.0, 6.0), Color(1.0, 0.55, 0.22), rng.randf_range(0.014, 0.038), rng.randf_range(0.8, 2.2))
	if wave.gone - wave.burnt > 4.0:
		wave.burnt = wave.gone
		ignite(wave.at + Vector3.UP, 3.0, 3.6)
	if wave.gone > 32.0:
		if wave.has("light"):
			wave.light.queue_free()
		wave = {}


# --- RIME

func ice_shelf(a: Dictionary) -> bool:
	p.vm.cast_style = "push"
	var eye: Vector3 = p.eye_point()
	var hit: Dictionary = p.weapons.trace(eye, p.aim_dir(), 26.0)
	var at := icy_ground(hit.point - p.aim_dir() * 0.4)
	if is_inf(at.y):
		p._notice("Aucun sol à geler")
		return false
	freeze_ground(at, 6.0, 7.0, 22.0, true)
	for e in p.game.beasts_near(at + Vector3.UP, 6.0):
		blow(e, a.power, a.name, 1.2, 30.0)
		add_frost(e.beast, 30.0)
	p.game.sfx("crystal_shot", at)
	return true


## Ground under a point, or the surface of the flood.
func icy_ground(at: Vector3) -> Vector3:
	var g := ground(at + Vector3.UP * 0.5)
	if "world" in p.game:
		var level: float = p.game.world.terrain.WATER
		if g.y < level and at.y > level - 0.5:
			g.y = level
	return g


func freeze_ground(at: Vector3, radius: float, seconds: float, frost: float, big: bool) -> void:
	var z := {"kind": "ice", "at": at, "radius": radius, "left": seconds, "life": seconds, "every": 0.25, "tick": 0.0, "damage": 0.0, "frost": frost, "fx": 0.0, "grow": 0.5 if big else 0.2}
	var level: float = p.game.world.terrain.WATER if "world" in p.game else -INF
	if absf(at.y - level) < 0.02:
		# Frozen water carries the hunter.
		var body := StaticBody3D.new()
		var c := CollisionShape3D.new()
		var disc := CylinderShape3D.new()
		disc.radius = radius * 0.95
		disc.height = 0.4
		c.shape = disc
		body.add_child(c)
		body.top_level = true
		fx.add_child(body)
		body.global_position = at + Vector3.DOWN * 0.13
		z.body = body
	if not fx.quiet:
		var sheet := piece(Shapes.ice_sheet(at, radius, func(q): return icy_ground(q + Vector3.UP * 1.2).y, rng.randi() % 1000, 26 if big else 12), ice_mat)
		sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		fx.add_child(sheet)
		sheet.global_position = at
		z.node = sheet
		z.extra = []
		for i in (15 if big else 2):
			var b := TAU * (i + rng.randf() * 0.6) / (15.0 if big else 2.0)
			var r := radius * rng.randf_range(0.80, 0.98)
			var foot := icy_ground(at + Vector3(cos(b) * r, 1.2, sin(b) * r))
			if is_inf(foot.y) or absf(foot.y - at.y) > 1.5:
				continue
			var node := piece(meshes["ice%d" % (i % 4)], ice_mat)
			fx.add_child(node)
			var size := rng.randf_range(0.5, 1.25) if big else rng.randf_range(0.2, 0.42)
			node.global_transform = Transform3D(Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, 0.25) * Basis.from_scale(Vector3(0.9, 1.0, 0.9) * size), foot)
			node.set_meta("full", node.transform)
			z.extra.append(node)
		fx.spray("snow", 40 if big else 8, at + Vector3.UP * 0.3, Vector3.UP, 1.4, Vector2(0.8, 3.5), Color(0.88, 0.94, 0.98, 0.85), Vector2(0.012, 0.03), Vector2(0.9, 2.4), radius * 0.8)
		if big:
			fx.shock_ring(at + Vector3.UP * 0.3, radius, 0.4, Vector3.UP, 0.5)
			fx.spray("mist", 14, at + Vector3.UP * 0.2, Vector3.UP * 0.2, 1.6, Vector2(1.0, 4.0), Color(0.86, 0.92, 0.95, 0.5), Vector2(0.5, 1.0), Vector2(1.0, 2.4), radius * 0.7)
	zones.append(z)


func whiteout(a: Dictionary) -> bool:
	p.vm.cast_style = "raise"
	var at: Vector3 = p.global_position + Vector3.UP
	for e in p.game.beasts_near(at, 15.0):
		state_of(e.beast).calm = 0.0
		blow(e, 90.0, a.name, 1.2, 60.0)
		freeze(e.beast, a.power, 1.5)
	p.add_trauma(0.45)
	p.game.sfx("crystal_shatter", at)
	if fx.quiet:
		return true
	fx.shock_ring(at, 15.0, 0.8, Vector3.UP, 1.0)
	fx.flash(at + Vector3.UP * 2.0, Color(0.82, 0.92, 1.0), 6.0, 24.0, 0.7)
	for i in 5:
		fx.later(0.09 * i, func():
			var r := 2.0 + i * 3.0
			for k in 16:
				var b := TAU * (k + rng.randf()) / 16.0
				var d := Vector3(cos(b), 0, sin(b))
				fx.emit("mist", at + d * r + Vector3.UP * rng.randf_range(-0.6, 1.6), d * rng.randf_range(2.0, 6.0) + Vector3.UP * 0.6, Color(0.84, 0.89, 0.93, 0.30), rng.randf_range(0.8, 1.6), rng.randf_range(1.2, 2.4))
				fx.spray("snow", 6, at + d * r, (d + Vector3.UP * 0.3).normalized(), 1.0, Vector2(2.0, 8.0), Color(0.92, 0.96, 1.0, 0.9), Vector2(0.014, 0.036), Vector2(1.2, 3.4), 1.6)
			for k in 4:
				var b := TAU * (k + rng.randf()) / 4.0
				var g := ground(at + Vector3(cos(b), 0, sin(b)) * r)
				if not is_inf(g.y):
					fx.mark("frost", g, Vector3.UP, rng.randf_range(1.6, 2.8), 9.0))
	return true


# --- techniques that start a state of their own

func kindle(id: String, a: Dictionary) -> bool:
	match id:
		"overdrive":
			p.vm.cast_style = "raise"
			overdrive = a.power
			p.ammo = p.weapons.magazine_size()
			p.weapons.cancel_reload()
			fx.shock_ring(p.global_position + Vector3.UP, 4.0, 0.35, Vector3.UP, 0.6)
			for i in 6:
				var b := TAU * i / 6.0
				var out := Vector3(cos(b), rng.randf_range(-0.2, 0.9), sin(b)) * rng.randf_range(2.0, 3.6)
				fx.arc(p.vm.hand_global(), p.global_position + Vector3.UP + out, VOLT, 0.04, 0.32, 2)
		"judgment":
			p.vm.cast_style = "raise"
			judgment = 3
			judgment_left = 12.0
			p.ammo = p.weapons.magazine_size()
			p.weapons.cancel_reload()
			fx.flash(p.eye_point() + p._forward() * 1.0 + Vector3.UP, WARM, 3.0, 9.0, 0.8)
			fx.spray("mote", 26, p.vm.hand_global(), Vector3.UP, 1.1, Vector2(0.4, 2.2), Color(1.0, 0.84, 0.54), Vector2(0.008, 0.02), Vector2(0.8, 2.0), 0.3)
		"graft":
			p.vm.cast_style = "raise"
			graft = 8.0
			p.hp = minf(p.max_hp, p.hp + a.power)
			fx.burst("heal", p.global_position + Vector3.UP, Vector3.UP, 26)
			fx.spray("leaf", 14, p.global_position + Vector3.UP * 0.6, Vector3.UP, 1.3, Vector2(1.0, 3.2), LEAF, Vector2(0.03, 0.06), Vector2(1.2, 2.6), 0.9)
		"skate":
			skate = 0.95
			skate_trail = 9.0
			skate_struck = {}
			var raw: Vector2 = p._move_input()
			skate_dir = (p._forward() * raw.y + p._right() * raw.x).normalized() if raw.length() > 0.2 else p._forward()
			p.iframes = maxf(p.iframes, 1.0)
	return true


# ---------------------------------------------------------------- frame

func tick(dt: float) -> void:
	clock += dt
	for i in range(delayed.size() - 1, -1, -1):
		delayed[i][0] -= dt
	var ready := delayed.filter(func(d): return d[0] <= 0.0)
	delayed = delayed.filter(func(d): return d[0] > 0.0)
	for d in ready:
		d[1].call()
	iron = maxf(0.0, iron - dt)
	overdrive = maxf(0.0, overdrive - dt)
	graft = maxf(0.0, graft - dt)
	ice_time = maxf(0.0, ice_time - dt)
	renew_near = maxf(0.0, renew_near - dt)
	absorbed_left -= dt
	if absorbed_left <= 0.0 and iron <= 0.0:
		absorbed = 0.0
	if judgment > 0:
		judgment_left -= dt
		if judgment_left <= 0.0:
			judgment = 0
	if overdrive > 0.0 and not fx.quiet and rng.randf() < dt * 7.0:
		var at: Vector3 = p.vm.muzzle_global()
		fx.arc(at, at + jitter(0.5) - p.aim_dir() * 0.5, VOLT, 0.012, 0.12, 0)
	if graft > 0.0 and not fx.quiet and rng.randf() < dt * 9.0:
		fx.emit("mote", p.global_position + jitter(0.9) + Vector3.UP * 0.8, Vector3.UP * 0.8, Color(0.74, 0.90, 0.48), 0.018, 1.2)
	leaping(dt)
	skating(dt)
	run_wave(dt)
	for i in range(zones.size() - 1, -1, -1):
		var z: Dictionary = zones[i]
		z.left -= dt
		if z.left <= 0.0:
			drop_zone(z)
			zones.remove_at(i)
		else:
			zone_tick(z, dt)
	conditions(dt)


func leaping(dt: float) -> void:
	if leap == "":
		return
	leap_time += dt
	if leap == "rise" and (leap_time > 0.55 or p.velocity.y < 1.0):
		leap = "slam"
		p.velocity = Vector3(p.velocity.x * 0.6, -36.0, p.velocity.z * 0.6)
	elif leap == "slam":
		p.velocity.y = minf(p.velocity.y, -36.0)
		if p.is_on_floor():
			on_land(30.0)
	if leap_time > 4.0:
		leap = ""


func on_land(_fall: float) -> void:
	if leap == "slam":
		leap = ""
		dawn()
	elif leap == "backdraft" and leap_time > 0.12:
		leap = ""
		backdraft_land()


func on_dash() -> void:
	if key == "wisp":
		# Momentum feeds the carbine.
		p.ammo = mini(p.weapons.magazine_size(), p.ammo + 8)


func skating(dt: float) -> void:
	if skate <= 0.0:
		return
	skate -= dt
	var raw: Vector2 = p._move_input()
	var wish: Vector3 = p._forward() * maxf(raw.y, 0.3) + p._right() * raw.x
	skate_dir = skate_dir.slerp(wish.normalized(), 1.0 - exp(-dt * 4.0)).normalized()
	p.velocity.x = skate_dir.x * 17.0
	p.velocity.z = skate_dir.z * 17.0
	p.iframes = maxf(p.iframes, 0.12)
	ice_time = maxf(ice_time, 0.1)
	skate_trail += 17.0 * dt
	if skate_trail > 1.7:
		skate_trail = 0.0
		var g := icy_ground(p.global_position + Vector3.UP * 0.6)
		if not is_inf(g.y) and p.global_position.y - g.y < 2.0:
			freeze_ground(g, 1.35, 4.5, 14.0, false)
	for e in p.game.beasts_near(p.global_position + Vector3.UP, 2.4):
		if not skate_struck.has(e.beast):
			skate_struck[e.beast] = true
			blow(e, 45.0, "Patin", 1.0, 20.0)
			add_frost(e.beast, 35.0)
	if skate <= 0.0:
		p.velocity.x *= 0.65
		p.velocity.z *= 0.65


func zone_tick(z: Dictionary, dt: float) -> void:
	var age: float = z.life - z.left
	z.fx += dt
	match z.kind:
		"renew":
			if flat(z.at, p.global_position) < z.radius and absf(p.global_position.y - z.at.y) < 3.0:
				renew_near = 0.1
			if not fx.quiet:
				if z.fx > 0.045:
					z.fx = 0.0
					var fade := clampf(z.left / 0.6, 0.0, 1.0)
					for c in z.candles:
						if rng.randf() < 0.55:
							fx.emit("flame", c + Vector3(rng.randf_range(-0.006, 0.006), 0.05, 0), Vector3(0, 0.22, 0), Color(1.0, 0.92, 0.78, 1.0), 0.085 * fade, 0.17)
					var b := rng.randf() * TAU
					fx.emit("mote", z.at + Vector3(cos(b), 0, sin(b)) * rng.randf_range(0.5, z.radius) + Vector3.UP * 0.1, Vector3.UP * rng.randf_range(0.5, 1.2), Color(1.0, 0.84, 0.54, 0.9), rng.randf_range(0.010, 0.024), rng.randf_range(1.0, 2.0))
				z.node.scale = Vector3.ONE * clampf(minf(age / 0.25, z.left / 0.4), 0.02, 1.0)
			return
		"bramble", "grove":
			if z.has("node"):
				z.node.set_instance_shader_parameter("grow", 1.0 - pow(1.0 - clampf(age / (0.6 if z.kind == "bramble" else 1.1), 0.0, 1.0), 2.2))
				z.node.set_instance_shader_parameter("wilt", smoothstep(1.0, 0.0, z.left))
				if z.kind == "grove" and z.fx > 0.03:
					z.fx = 0.0
					var b := rng.randf() * TAU
					var r: float = z.radius * sqrt(rng.randf())
					var at: Vector3 = z.at + Vector3(cos(b) * r, rng.randf_range(0.2, 2.4), sin(b) * r)
					if rng.randf() < 0.45:
						fx.emit("leaf", at, jitter(0.5) + Vector3.UP * 0.6, Color(0.76, 0.58, 0.54) if rng.randf() < 0.5 else LEAF, rng.randf_range(0.035, 0.06), rng.randf_range(1.8, 3.6))
					else:
						fx.emit("mote", at, Vector3.UP * 0.4 + jitter(0.3), Color(0.88, 0.92, 0.52, 0.9), rng.randf_range(0.010, 0.022), rng.randf_range(1.2, 2.6))
		"fire":
			if z.has("node"):
				var k := clampf(minf(age / 0.3, z.left / 0.9), 0.0, 1.0)
				z.node.light_energy = (1.7 + 0.5 * sin(clock * 23.0) + 0.4 * sin(clock * 37.0)) * k
				var rate: float = 0.15 / z.spots.size() if not z.spots.is_empty() else 1.0
				while z.fx > rate and not z.spots.is_empty():
					z.fx -= rate
					var at: Vector3 = z.spots[rng.randi() % z.spots.size()]
					var inner: float = 1.0 - flat(at, z.at) / z.radius * 0.55
					fx.emit("flame", at + jitter(0.16) * Vector3(1, 0, 1) + Vector3.UP * 0.06, Vector3(rng.randf_range(-0.3, 0.3), rng.randf_range(0.9, 2.0) * inner, rng.randf_range(-0.3, 0.3)), Color.WHITE, rng.randf_range(0.55, 1.35) * inner * k, rng.randf_range(0.45, 0.9))
					if rng.randf() < 0.10:
						fx.emit("smoke", at + Vector3.UP * 1.0, Vector3.UP * rng.randf_range(1.2, 2.2), Color(0.17, 0.155, 0.14, 0.45), rng.randf_range(0.4, 0.7), rng.randf_range(1.2, 2.2))
					if rng.randf() < 0.12:
						fx.emit("ember", at + Vector3.UP * 0.4, Vector3.UP * rng.randf_range(0.8, 2.4) + jitter(0.5), FIRE, rng.randf_range(0.010, 0.022), rng.randf_range(0.8, 1.8))
		"ice":
			if flat(z.at, p.global_position) < z.radius and absf(p.global_position.y - z.at.y) < 1.2 and key == "rime":
				ice_time = maxf(ice_time, 0.15)
			if z.has("node"):
				var g := 1.0 - pow(1.0 - clampf(age / z.grow, 0.0, 1.0), 2.0)
				var melt := smoothstep(0.0, 0.7, z.left)
				z.node.set_instance_shader_parameter("grow", g)
				z.node.set_instance_shader_parameter("fade", melt)
				for n in z.extra:
					var full: Transform3D = n.get_meta("full")
					var up := smoothstep(0.35, 1.0, g) * melt
					n.global_transform = Transform3D(full.basis * Basis.from_scale(Vector3.ONE * maxf(up, 0.01)), full.origin)
				if z.fx > 0.14 and z.radius > 3.0:
					z.fx = 0.0
					var b := rng.randf() * TAU
					fx.emit("mist", z.at + Vector3(cos(b), 0, sin(b)) * z.radius * sqrt(rng.randf()) + Vector3.UP * 0.12, jitter(0.4), Color(0.88, 0.93, 0.96, 0.32), rng.randf_range(0.5, 0.9), rng.randf_range(1.2, 2.4))
	# Beasts caught in the area.
	z.tick += dt
	if z.tick < z.every:
		return
	z.tick = 0.0
	for e in p.game.beasts_near(z.at + Vector3.UP * 0.6, z.radius):
		match z.kind:
			"bramble", "grove":
				var s := state_of(e.beast)
				var id: int = e.beast.get_instance_id()
				if clock - float(z.seen.get(id, -99.0)) > 5.0:
					z.seen[id] = clock
					status(e.beast, "root", 1.0, 3.0)
				s.root = maxf(s.root, 0.8 if z.kind == "grove" else 3.0 - age)
				s.root = maxf(s.root, 0.35)
				tick_damage(e.beast, e.part, z.damage, "Ronces" if z.kind == "bramble" else "Floraison sauvage")
				if alive(e.beast) and not fx.quiet:
					fx.spray("chip", 3, e.point, Vector3.UP, 0.9, Vector2(1.0, 3.0), Color(0.34, 0.24, 0.13), Vector2(0.01, 0.026), Vector2(0.3, 0.7))
			"fire":
				burn(e.beast, 1)
				tick_damage(e.beast, e.part, z.damage, "Brasier")
			"ice":
				status(e.beast, "slow", 0.45, 0.6)
				add_frost(e.beast, z.frost * z.every)


func drop_zone(z: Dictionary) -> void:
	if z.has("body") and is_instance_valid(z.body):
		z.body.queue_free()
	if z.has("node") and is_instance_valid(z.node):
		z.node.queue_free()
	for n in z.get("extra", []):
		if is_instance_valid(n):
			n.queue_free()
