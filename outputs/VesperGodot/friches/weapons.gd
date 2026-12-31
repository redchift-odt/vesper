extends RefCounted
## Guns, bow, flares, copper bombs and rifle butt of the hunter. One instance, driven by
## player.gd (tick at 120 Hz). Every point of damage, techniques included, goes through strike().
##
## Extra keys passed to beast.take_hit in `info` (a beast may ignore them): stagger (how hard
## the blow pushes), gun (true for the class weapon), tech (true for a technique).

const Viewmodel := preload("res://friches/viewmodel.gd")
## What flies off the hide of each species (species.id), see fx.flesh().
const HIDES := {1: "glass", 2: "bark", 4: "stone"}
const COIL_DAMAGE := 55.0
const MELEE_DAMAGE := 60.0
const MELEE_TIME := 0.62
const BOMB_DAMAGE := 160.0
const BOMB_RADIUS := 4.5
const ULT_PER_DAMAGE := 0.018
const PERFECT := 0.22            # seconds after a full draw during which an arrow bites deeper
const ARROWS := 14               # arrows left standing in the scenery and in the beasts

var p = null
var fx = null
var rng := RandomNumberGenerator.new()

var ads := 0.0
var draw := 0.0
var drawing := false
var full_time := 0.0             # seconds the bow has been held at full draw
var fire_hold := 0.0
var cool := 0.0
var cycle_time := 1.0
var bloom := 0.0
var focus := 0.0                 # VICAR: patience behind the scope, 0..1
var reload_left := -1.0
var reload_total := 1.0
var reload_given := false
var idle := 0.0
var melee_anim := 0.0
var melee_cool := 0.0
var melee_hit := 0.0
var coil := 0
var hit_sound := 0.0
var flying: Array = []           # projectiles in the air
var stuck: Array = []            # arrows planted somewhere
var pending: Array = []          # [seconds, Callable]
var shots_fired := 0


func setup(player) -> void:
	p = player
	fx = player.fx
	rng.randomize()


func on_class() -> void:
	cancel_reload()
	cancel_draw()
	cool = 0.0
	bloom = 0.0
	focus = 0.0
	ads = 0.0
	coil = 0


# ---------------------------------------------------------------- frame

func tick(dt: float) -> void:
	for i in range(pending.size() - 1, -1, -1):
		pending[i][0] -= dt
		if pending[i][0] <= 0.0:
			var action: Callable = pending[i][1]
			pending.remove_at(i)
			action.call()
	cool = maxf(0.0, cool - dt)
	melee_cool = maxf(0.0, melee_cool - dt)
	melee_anim = maxf(0.0, melee_anim - dt / 0.5)
	fire_hold = maxf(0.0, fire_hold - dt)
	hit_sound = maxf(0.0, hit_sound - dt)
	bloom = move_toward(bloom, 0.0, dt * (1.5 + bloom * 5.0))
	if melee_hit > 0.0:
		melee_hit -= dt
		if melee_hit <= 0.0:
			land_melee()
	var g: Dictionary = p.gun
	var want: bool = p.aiming and reload_left < 0.0 and melee_anim < 0.35
	ads = move_toward(ads, 1.0 if want else 0.0, dt / (0.24 if g.get("scope", false) else 0.17))
	var still := clampf(1.0 - Vector2(p.velocity.x, p.velocity.z).length() / 5.0, 0.0, 1.0)
	if p.kit.key == "vicar" and ads > 0.9:
		focus = move_toward(focus, 1.0, dt * (0.35 + 0.65 * still) / 1.1)
	else:
		focus = move_toward(focus, 0.0, dt * 3.0)
	reload_tick(dt)
	trigger(dt)
	fly(dt)
	follow_stuck(dt)


func trigger(dt: float) -> void:
	var g: Dictionary = p.gun
	var down: bool = p.held("fire") or p.queued.has("fire")
	if not p.can_shoot():
		if drawing:
			cancel_draw()
		p.queued.erase("fire")
		return
	if g.mode == "bow":
		draw_bow(dt, down)
		return
	if p.ammo <= 0:
		idle += dt
		if down and p.queued.has("fire"):
			p.take("fire")
			if reload_left < 0.0:
				p.game.sfx("dry_fire")
		if idle > 0.22 and reload_left < 0.0:
			start_reload()
		return
	idle = 0.0
	if not down or cool > 0.0 or melee_anim > 0.45:
		return
	p.take("fire")
	cancel_reload()
	fire()


func draw_bow(dt: float, down: bool) -> void:
	var g: Dictionary = p.gun
	if p.ammo <= 0:
		drawing = false
		draw = 0.0
		idle += dt
		if idle > 0.22 and reload_left < 0.0:
			start_reload()
		p.queued.erase("fire")
		return
	idle = 0.0
	if not drawing:
		draw = maxf(0.0, draw - dt * 6.0)
		if down and cool <= 0.0 and melee_anim < 0.45:
			p.take("fire")
			cancel_reload()
			drawing = true
			full_time = 0.0
			draw = maxf(draw, 0.02)
		return
	fire_hold = 0.25
	var speed: float = rate() / float(g.draw)
	draw = minf(1.0, draw + dt * speed)
	if draw >= 1.0:
		full_time += dt
	# A tap still looses a short arrow; holding the button lets it grow.
	if not p.held("fire") and draw > 0.28:
		loose()


func rate() -> float:
	return maxf(0.2, float(p.stat("fire_rate", 1.0)) * p.abilities.fire_rate())


func begin_cycle() -> void:
	cycle_time = float(p.gun.interval) / rate()
	cool = cycle_time
	fire_hold = maxf(0.28, minf(cycle_time * 0.9, 0.5))


func shot_cycle() -> float:
	return clampf(1.0 - cool / maxf(cycle_time, 0.01), 0.0, 1.0)


func magazine_size() -> int:
	return maxi(1, roundi(float(p.gun.magazine) * float(p.stat("magazine", 1.0))))


## Half-angle of the shot cone, in degrees (also drawn by the reticle).
func spread() -> float:
	var g: Dictionary = p.gun
	var base := lerpf(float(g.spread), float(g.ads_spread), ads)
	if g.mode == "bow":
		return base * (1.0 - 0.85 * draw)
	var run := clampf(Vector2(p.velocity.x, p.velocity.z).length() / 9.0, 0.0, 1.0)
	var loose_aim := 0.0 if p.kit.key == "wisp" or g.mode == "pellets" else run * 0.5
	if not p.is_on_floor() and p.kit.key != "wisp" and g.mode != "flare":
		loose_aim += 0.3
	return base * (1.0 + loose_aim * (1.0 - ads * 0.6)) + bloom


func scatter_dir(angle: float) -> Vector3:
	var b: Basis = p.aim_basis()
	var r := deg_to_rad(angle) * sqrt(rng.randf())
	var a := rng.randf() * TAU
	return (-b.z + b.x * cos(a) * tan(r) + b.y * sin(a) * tan(r)).normalized()


func spend() -> void:
	if not p.abilities.free_ammo():
		p.ammo = maxi(0, p.ammo - 1)
	shots_fired += 1


func kick_view(strength: float) -> void:
	var up := deg_to_rad(float(p.gun.kick)) * strength * (1.0 - 0.35 * ads) * 0.62 * float(p.stat("recoil", 1.0))
	p.recoil_pitch = minf(p.recoil_pitch + up, 0.16)
	p.recoil_yaw += up * rng.randf_range(-0.34, 0.34)
	p.vm.fire_kick(strength * float(p.stat("recoil", 1.0)))


# ---------------------------------------------------------------- guns

func fire() -> void:
	var g: Dictionary = p.gun
	begin_cycle()
	spend()
	p.game.sfx(g.sound)
	var eye: Vector3 = p.eye_point()
	var muzzle := muzzle_point()
	var weight: float = g.recoil
	if p.abilities.holy_shot(eye, p.aim_dir()):
		kick_view(1.25)
		focus = 0.0
		return
	match g.mode:
		"flare":
			launch_flare(eye, muzzle)
		_:
			shoot_rays(eye, muzzle)
	kick_view(1.0)
	fx.muzzle(muzzle, p.aim_dir(), g.tracer, clampf(weight, 0.4, 2.0), p.kit.key)
	p.add_trauma(0.035 + 0.05 * weight * weight * 0.35)
	eject()
	if g.mode == "auto":
		bloom = minf(bloom + 0.16, 1.5)
	elif g.mode == "semi":
		bloom = minf(bloom + 0.35, 1.2)
	focus = 0.0


func muzzle_point() -> Vector3:
	# Behind a scope the weapon is out of sight: the shot leaves just under the eye.
	if p.vm.scoped and ads > 0.8:
		var b: Basis = p.aim_basis()
		return p.eye_point() - b.z * 1.4 - b.y * 0.16 + b.x * 0.05
	return p.vm.muzzle_global()


func eject() -> void:
	var g: Dictionary = p.gun
	var kind: String = {"pellets": "shell", "auto": "carbine", "semi": "rifle", "flare": "flare"}.get(g.mode, "rifle")
	var wait := cycle_time * 0.42 if g.mode in ["pellets", "flare"] or float(g.interval) > 0.6 else 0.02
	fx.later(wait, func():
		if ads < 0.8 or not p.vm.scoped:
			fx.casing(p.vm.port_global(), p.aim_basis().x, kind))


## First thing met along a line: scenery, water or beast.
func trace(from: Vector3, dir: Vector3, reach: float) -> Dictionary:
	var to := from + dir * reach
	var wall: Dictionary = p.ray(from, to)
	var out := {"point": to, "normal": -dir, "solid": false, "beast": null, "part": "", "water": false}
	if not wall.is_empty():
		out.point = wall.position
		out.normal = wall.normal
		out.solid = true
	var b: Dictionary = p.game.ray_beasts(from, out.point)
	if not b.is_empty():
		out.beast = b.beast
		out.part = b.part
		out.point = b.point
		out.normal = -dir
	elif "world" in p.game:
		var t = p.game.world.terrain
		var level: float = t.WATER
		if from.y > level and out.point.y < level:
			var at: Vector3 = from + dir * ((level - from.y) / dir.y)
			if t.height(at.x, at.z) < level - 0.06:
				out.point = at
				out.normal = Vector3.UP
				out.water = true
				out.solid = true
	out.distance = from.distance_to(out.point)
	return out


func falloff(distance: float) -> float:
	var f: Vector2 = p.gun.falloff
	return lerpf(1.0, 0.4, clampf((distance - f.x) / maxf(f.y - f.x, 0.1), 0.0, 1.0))


func shoot_rays(eye: Vector3, muzzle: Vector3) -> void:
	var g: Dictionary = p.gun
	var pellets := int(g.pellets)
	var groups := {}
	var angle := spread()
	for i in pellets:
		var dir := scatter_dir(angle)
		var from := eye
		var reach: float = g.range
		var left := 1 + int(g.get("pierce", 0))
		var end := eye + dir * reach
		var struck := {}
		while left > 0:
			var hit := trace(from, dir, reach)
			end = hit.point
			if hit.beast == null:
				if hit.solid:
					scenery(hit, dir, 0.55 if pellets > 1 else (0.7 if g.mode == "auto" else 1.5))
				break
			var key := "%d/%s" % [hit.beast.get_instance_id(), hit.part]
			if not struck.has(key):
				struck[key] = true
				left -= 1
				var amount := float(g.damage) * falloff(eye.distance_to(hit.point)) * (1.0 + 0.4 * focus)
				if not groups.has(key):
					groups[key] = {"beast": hit.beast, "part": hit.part, "point": hit.point, "amount": 0.0, "dir": dir, "n": 0}
				groups[key].amount += amount
				groups[key].n += 1
			from = hit.point + dir * 0.35
			reach = float(g.range) - eye.distance_to(from)
			if reach < 0.5:
				break
		if pellets == 1 or i % 2 == 0:
			fx.trail(muzzle, end, g.tracer, p.kit.key)
	for key in groups:
		var h: Dictionary = groups[key]
		var info := {"kind": "shot", "weapon": g.name, "weak_mult": g.weak_mult, "gun": true, "dir": h.dir,
			"stagger": float(g.recoil) * (10.0 if pellets > 1 else 8.0) * h.n / pellets, "pellets": h.n}
		if pellets > 1 and eye.distance_to(h.point) < 7.0:
			info.stagger *= 2.0      # point blank: ROOK moves mountains
		var r := strike(h.beast, h.part, h.amount, h.point, info)
		if not r.is_empty():
			p.abilities.on_gun_hit(h.beast, h.part, h.point, r)


## Impact on the scenery with the matter it is made of.
func scenery(hit: Dictionary, dir: Vector3, power: float) -> void:
	var surface: String = "water" if hit.water else fx.surface_at(hit.point, hit.normal)
	fx.impact(surface, hit.point, hit.normal, dir, power)
	if int(p.gun.pellets) == 1:
		fx.signature(p.kit.key, hit.point, hit.normal)


# ---------------------------------------------------------------- projectiles

## Anything thrown: `on_hit(item, hit)` is called on the first contact, `opts.shown` is the
## place where it appears on screen before it joins its true path.
func launch(node: Node3D, from: Vector3, velocity: Vector3, gravity: float, on_hit: Callable, opts := {}) -> Dictionary:
	p.fx.add_child(node)
	node.top_level = true
	var item := {"node": node, "pos": from, "vel": velocity, "g": gravity, "age": 0.0, "life": opts.get("life", 5.0),
		"offset": Vector3(opts.get("shown", from)) - from, "hit": on_hit, "opts": opts, "spin": opts.get("spin", 0.0), "trail": 0.0}
	place(item)
	flying.append(item)
	return item


func place(item: Dictionary) -> void:
	var node: Node3D = item.node
	var at: Vector3 = item.pos + item.offset * exp(-item.age * 9.0)
	var dir: Vector3 = item.vel.normalized()
	var up := Vector3.UP if absf(dir.y) < 0.98 else Vector3.RIGHT
	var b := Basis.looking_at(dir, up)
	if item.spin != 0.0:
		b = b * Basis(Vector3.RIGHT, item.spin * item.age)
	node.global_transform = Transform3D(b, at)


func fly(dt: float) -> void:
	for i in range(flying.size() - 1, -1, -1):
		var item: Dictionary = flying[i]
		item.age += dt
		item.vel.y -= item.g * dt
		var dir: Vector3 = item.vel.normalized()
		var step: float = item.vel.length() * dt
		var hit := trace(item.pos, dir, step)
		if hit.beast != null or hit.solid or item.age > item.life:
			flying.remove_at(i)
			item.pos = hit.point
			hit.dir = dir
			item.hit.call(item, hit)
			if is_instance_valid(item.node) and not item.get("keep", false):
				item.node.queue_free()
			continue
		item.pos += item.vel * dt
		place(item)
		if item.opts.has("trail"):
			item.trail += dt
			if item.trail > 0.011:
				item.trail = 0.0
				item.opts.trail.call(item.node.global_position, item.vel, item.age)


## Initial velocity of a throw at the speed `v` so that it lands where the eye looks.
func lob(v: float, lift := 0.16) -> Vector3:
	return (p.aim_dir() + Vector3.UP * lift).normalized() * v + Vector3(p.velocity.x, maxf(p.velocity.y, 0.0) * 0.4, p.velocity.z) * 0.5


func loose() -> void:
	var g: Dictionary = p.gun
	var k := smoothstep(0.0, 1.0, draw)
	var perfect := draw >= 1.0 and full_time < PERFECT
	drawing = false
	draw = 0.0
	begin_cycle()
	spend()
	p.game.sfx(g.sound)
	var amount := lerpf(float(g.min_damage), float(g.damage), k) * (1.25 if perfect else 1.0)
	var eye: Vector3 = p.eye_point()
	var speed := lerpf(float(g.min_speed), float(g.speed), k)
	var dir := scatter_dir(lerpf(float(g.spread), 0.0, maxf(k, ads)))
	var node := Viewmodel.arrow_node()
	var shown: Vector3 = p.vm.muzzle_global()
	kick_view(0.4 + 0.6 * k)
	if k > 0.5:
		fx.spray("leaf", 2, shown, dir, 0.9, Vector2(0.5, 1.8), Color(0.46, 0.58, 0.26), Vector2(0.022, 0.034), Vector2(0.9, 1.7))
	p.add_trauma(0.03 + 0.04 * k)
	launch(node, eye, dir * speed, float(g.gravity), arrow_hit, {"shown": shown, "life": 4.0, "amount": amount, "full": k, "start": shown, "perfect": perfect, "gun": g})
	if perfect:
		fx.spray("mote", 5, shown, dir, 0.5, Vector2(1.0, 4.0), Color(0.85, 0.95, 0.55), Vector2(0.012, 0.022), Vector2(0.25, 0.5))
	full_time = 0.0


func arrow_hit(item: Dictionary, hit: Dictionary) -> void:
	var o: Dictionary = item.opts
	var dir: Vector3 = hit.dir
	# A breath of displaced air behind the arrow shows where it went.
	fx.ribbon(PackedVector3Array([item.pos - dir * minf(9.0, item.pos.distance_to(o.start) * 0.8), item.pos]), Color(0.86, 0.92, 0.72, 0.16 + 0.12 * o.full), 0.035, 0.22, {"tail": 0.1, "from": 0.0, "heat": 0.0, "soft": 1.0})
	if hit.beast != null:
		var g: Dictionary = o.gun
		var r := strike(hit.beast, hit.part, o.amount, hit.point, {"kind": "shot", "weapon": g.name, "weak_mult": 1.9, "gun": true, "dir": dir, "stagger": 10.0 * o.full})
		if not r.is_empty():
			plant(item, hit)
			p.abilities.on_gun_hit(hit.beast, hit.part, hit.point, r)
	elif hit.solid:
		scenery(hit, dir, 0.5 + 0.6 * o.full)
		if not hit.water:
			plant(item, hit)


## Leaves the arrow standing where it bit; on a beast it follows the hitbox it struck.
func plant(item: Dictionary, hit: Dictionary) -> void:
	item.keep = true
	var node: Node3D = item.node
	var at: Vector3 = hit.point + hit.dir * (0.16 if hit.beast != null else 0.07)
	var b := Basis.looking_at(hit.dir, Vector3.UP if absf(hit.dir.y) < 0.98 else Vector3.RIGHT)
	b = b * Basis.from_euler(Vector3(rng.randf_range(-0.05, 0.05), rng.randf_range(-0.05, 0.05), 0))
	# The head of the shaft is 0.55 m in front of its nock.
	node.global_transform = Transform3D(b, at - hit.dir * 0.55)
	var item2 := {"node": node, "left": 16.0, "beast": hit.beast, "index": -1, "offset": Vector3.ZERO}
	if hit.beast != null:
		var best := INF
		var boxes: Array = hit.beast.hitboxes()
		for i in boxes.size():
			var d: float = hit.point.distance_to(boxes[i].center) - boxes[i].radius
			if boxes[i].part == hit.part and d < best:
				best = d
				item2.index = i
				item2.offset = node.global_position - boxes[i].center
	stuck.append(item2)
	if stuck.size() > ARROWS:
		var old: Dictionary = stuck.pop_front()
		if is_instance_valid(old.node):
			old.node.queue_free()


func follow_stuck(dt: float) -> void:
	if stuck.is_empty():
		return
	var boxes := {}
	for i in range(stuck.size() - 1, -1, -1):
		var a: Dictionary = stuck[i]
		a.left -= dt
		var gone: bool = a.left <= 0.0 or not is_instance_valid(a.node)
		if not gone and a.index >= 0:
			if not is_instance_valid(a.beast):
				gone = true
			else:
				var id: int = a.beast.get_instance_id()
				if not boxes.has(id):
					boxes[id] = a.beast.hitboxes()
				if a.index < boxes[id].size():
					a.node.global_position = boxes[id][a.index].center + a.offset
				else:
					gone = true
		if gone:
			if is_instance_valid(a.node):
				a.node.queue_free()
			stuck.remove_at(i)


# ---------------------------------------------------------------- flares, bombs, blasts

func glowing_ball(radius: float, color: Color, energy: float) -> Node3D:
	var root := Node3D.new()
	var ball := MeshInstance3D.new()
	var s := SphereMesh.new()
	s.radius = radius
	s.height = radius * 2.6
	s.radial_segments = 14
	s.rings = 7
	ball.mesh = s
	ball.rotation.x = PI * 0.5
	var m := StandardMaterial3D.new()
	m.albedo_color = color * 0.3
	m.emission_enabled = true
	m.emission = color
	m.emission_energy_multiplier = energy
	ball.material_override = m
	ball.layers = 2
	ball.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(ball)
	var l := OmniLight3D.new()
	l.light_color = color
	l.light_energy = 1.8
	l.omni_range = 7.0
	l.shadow_enabled = false
	root.add_child(l)
	return root


func launch_flare(eye: Vector3, muzzle: Vector3) -> void:
	var g: Dictionary = p.gun
	var dir := scatter_dir(spread())
	launch(glowing_ball(0.05, Color(1.0, 0.50, 0.20), 7.0), eye, dir * float(g.speed) + p.velocity * 0.25, float(g.gravity), flare_hit, {
		"shown": muzzle, "life": 4.0, "gun": g,
		"trail": func(at: Vector3, v: Vector3, age: float):
			fx.emit("smoke", at, -v * 0.02 + Vector3(rng.randf_range(-0.2, 0.2), 0.25, rng.randf_range(-0.2, 0.2)), Color(0.48, 0.45, 0.42, 0.42), 0.12, 0.9)
			if age > 0.04:
				fx.emit("ember", at, v * 0.1 + Vector3(rng.randf_range(-1, 1), rng.randf_range(-1, 1), rng.randf_range(-1, 1)), Color(1.0, 0.5, 0.2), rng.randf_range(0.012, 0.026), 0.4)})


func flare_hit(item: Dictionary, hit: Dictionary) -> void:
	var g: Dictionary = item.opts.gun
	var info := {"kind": "blast", "weapon": g.name, "weak_mult": g.weak_mult, "gun": true, "dir": hit.dir, "stagger": 24.0}
	if hit.beast != null:
		strike(hit.beast, hit.part, float(g.damage), hit.point, info.duplicate())
	explode(hit.point - hit.dir * 0.2, float(g.blast_radius), float(g.blast), info, 0.8)
	for e in p.game.beasts_near(hit.point, float(g.blast_radius)):
		p.abilities.burn(e.beast, 1)


## Blast: damage on the closest part of every beast around, and a push for the hunter.
func explode(at: Vector3, radius: float, damage: float, info: Dictionary, soot := 1.0) -> Array:
	p.game.sfx("explosion", at)
	fx.explosion(at, radius, soot)
	var far: float = at.distance_to(p.global_position + Vector3.UP)
	p.add_trauma(clampf(0.75 - far / 34.0, 0.0, 0.5))
	var out := []
	for e in p.game.beasts_near(at, radius):
		var k := lerpf(1.0, 0.5, clampf(at.distance_to(e.point) / radius, 0.0, 1.0))
		strike(e.beast, e.part, damage * k, e.point, info.duplicate())
		out.append(e.beast)
	if far < radius * 0.85 and p.kit.key == "cinder":
		# Flare jump: the captain rides her own blast.
		var away: Vector3 = (p.global_position + Vector3.UP * 1.1 - at).normalized()
		var push := lerpf(12.5, 6.0, far / radius)
		p.velocity.y = maxf(p.velocity.y, 0.0) + maxf(away.y, 0.35) * push
		p.velocity += Vector3(away.x, 0, away.z) * push * 0.8
		p.launched()
	return out


func throw_bomb() -> void:
	cancel_draw()
	p.vm.cast = 1.0
	p.vm.cast_style = "throw"
	pending.append([0.17, func():
		var node := Node3D.new()
		var ball: Node3D = p.vm.bomb.duplicate()
		ball.visible = true
		ball.transform = Transform3D(Basis.from_scale(Vector3.ONE * 1.3), Vector3.ZERO)
		node.add_child(ball)
		p.game.sfx("melee", p.global_position, -8.0)
		launch(node, p.eye_point() + p.aim_dir() * 0.3, lob(19.0), 14.0, func(_item, hit):
			explode(hit.point + Vector3.UP * 0.2, BOMB_RADIUS, BOMB_DAMAGE, {"kind": "blast", "weapon": "Bombe de cuivre", "weak_mult": 1.2, "dir": hit.dir, "stagger": 45.0}),
			{"shown": p.vm.hand_global(), "spin": -9.0, "trail": func(at: Vector3, _v: Vector3, _age: float):
				fx.emit("spark", at + Vector3.UP * 0.08, Vector3(rng.randf_range(-1, 1), 1.5, rng.randf_range(-1, 1)), Color(1.0, 0.7, 0.35), 0.005, 0.18)})])


# ---------------------------------------------------------------- reload, butt

func start_reload() -> void:
	if reload_left >= 0.0 or p.ammo >= magazine_size() or melee_anim > 0.4 or p.state == "fainted":
		return
	cancel_draw()
	reload_total = float(p.gun.reload) / (p.abilities.reload_speed() * float(p.stat("reload_speed", 1.0)))
	reload_left = reload_total
	reload_given = false
	p.reload_progress = 0.0
	p.game.sfx("reload")


func cancel_reload() -> void:
	reload_left = -1.0
	if p:
		p.reload_progress = -1.0


func reload_tick(dt: float) -> void:
	if reload_left < 0.0:
		return
	reload_left -= dt
	p.reload_progress = clampf(1.0 - reload_left / reload_total, 0.0, 1.0)
	# The cartridges count as soon as the magazine clicks in.
	if not reload_given and p.reload_progress >= 0.72:
		reload_given = true
		p.ammo = magazine_size()
	if reload_left <= 0.0:
		cancel_reload()


func cancel_draw() -> void:
	drawing = false
	draw = 0.0
	full_time = 0.0


func melee() -> void:
	if melee_cool > 0.0 or not p.can_shoot():
		return
	cancel_reload()
	cancel_draw()
	melee_cool = MELEE_TIME / rate()
	melee_anim = 1.0
	melee_hit = 0.13
	fire_hold = 0.4
	p.game.sfx("melee")
	# Closes the last metres when a beast is within reach.
	var eye: Vector3 = p.eye_point()
	var hit: Dictionary = p.game.ray_beasts(eye, eye + p.aim_dir() * 5.0)
	if not hit.is_empty() and hit.distance > 1.6 and p.is_on_floor():
		p.velocity += p._forward() * 5.5


func land_melee() -> void:
	var eye: Vector3 = p.eye_point()
	var dir: Vector3 = p.aim_dir()
	var hit := trace(eye, dir, 2.7)
	if hit.beast == null:
		var near: Array = p.game.beasts_near(eye + dir * 1.5, 1.0)
		if not near.is_empty():
			hit.merge({"beast": near[0].beast, "part": near[0].part, "point": near[0].point}, true)
	var heavy: float = 1.7 if p.kit.key == "rook" else 1.0
	if hit.beast != null:
		strike(hit.beast, hit.part, MELEE_DAMAGE * heavy, hit.point, {"kind": "melee", "weapon": "Crosse", "weak_mult": 1.3, "dir": dir, "stagger": 26.0 * heavy})
		p.add_trauma(0.18)
		p.game.hitstop(0.035)
		p.vm.punch(Vector3(-1.4, -1.0, 0.6))
	elif hit.solid:
		scenery(hit, dir, 0.7)
		p.add_trauma(0.1)
		p.game.sfx("hit_hard", hit.point, -8.0)
		p.vm.punch(Vector3(-1.4, -1.0, 0.6))


# ---------------------------------------------------------------- the central blow

## Applies talismans, class bonuses, effects, sound, life steal and ultimate charge.
## Returns the beast's answer {damage, weak, broken, severed}, or {} if nothing was hit.
func strike(beast, part: String, amount: float, point: Vector3, info: Dictionary) -> Dictionary:
	if beast == null or not is_instance_valid(beast) or beast.state == "dead":
		return {}
	var scale := 1.0
	if info.get("gun", false):
		scale *= float(p.stat("damage", 1.0))
	elif info.get("tech", false):
		scale *= float(p.stat("ability", 1.0))
	scale *= p.abilities.damage_scale(beast, info)
	info.weak_mult = float(info.get("weak_mult", 1.3)) * float(p.stat("weak_point", 1.0)) * p.abilities.weak_scale(beast)
	var answer = beast.take_hit(part, amount * scale, point, info)
	var r: Dictionary = answer if answer is Dictionary else {}
	r.merge({"damage": roundi(amount * scale), "weak": false, "broken": "", "severed": false})
	var damage := int(r.damage)
	if damage <= 0:
		return r
	var silent: bool = info.get("silent", false)
	p.game.damage_number(point, damage, r.weak)
	p.gain_ultimate(damage * ULT_PER_DAMAGE)
	if info.get("gun", false):
		p.hp = minf(p.max_hp, p.hp + damage * (float(p.stat("lifesteal", 0.0)) + p.abilities.lifesteal(beast)))
	if not silent:
		var species = beast.species if "species" in beast else {}
		var hide: String = HIDES.get(int(species.get("id", -1)) if species is Dictionary else -1, "flesh")
		var dir: Vector3 = info.get("dir", (point - p.eye_point()).normalized())
		fx.flesh(point, dir, hide, r.weak, clampf(damage / 90.0, 0.4, 2.2))
		if hit_sound <= 0.0:
			hit_sound = 0.045
			var hard: bool = not r.weak and hide in ["stone", "glass"]
			p.game.sfx("hit_weak" if r.weak else ("hit_hard" if hard else "hit_flesh"), point, clampf(-9.0 + damage * 0.05, -9.0, 1.0))
		p.last_hit = {"time": p.clock, "weak": r.weak, "damage": damage, "broken": r.broken}
		p.hit_landed.emit(r)
		if str(r.broken) != "" or r.severed:
			p.game.hitstop(0.07)
			p.add_trauma(0.25)
		elif r.weak and damage > 120:
			p.game.hitstop(0.028)
	if info.get("gun", false) and p.stat("storm_coil", false):
		coil += 1
		if coil >= 5:
			coil = 0
			storm(beast, part, point)
	return r


## Storm coil: one shot in five throws an arc at another part, or at the next beast.
func storm(beast, part: String, point: Vector3) -> void:
	var goal := {"beast": beast, "part": part, "point": point}
	for e in p.game.beasts_near(point, 14.0):
		if e.beast != beast:
			goal = e
			break
	if goal.beast == beast:
		for h in beast.hitboxes():
			if h.part != part:
				goal = {"beast": beast, "part": h.part, "point": h.center + (point - h.center).normalized() * h.radius}
				break
	fx.arc(point, goal.point, Color(0.62, 0.78, 1.0), 0.045, 0.24, 2)
	strike(goal.beast, goal.part, COIL_DAMAGE, goal.point, {"kind": "shot", "weapon": "Storm coil", "weak_mult": 1.0, "silent": true})
