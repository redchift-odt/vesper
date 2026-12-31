extends "res://friches/plus/ajout.gd"
## Les échos. At night (or in the mist), the people of before stand here and there in the ruins, held in
## amber; they move and speak when the hunter comes close. Fourteen moments of their last Sunday, in the order
## one likes; the last one only comes to who has heard all the others. scenes.gd tells them, figure.gd moves them.

const Scenes := preload("res://friches/plus/echos/scenes.gd")
const Figure := preload("res://friches/plus/echos/figure.gd")
const SHOWN := 125.0
const NEAR := 10.5
const AWAY := 24.0

var on := {}                           # scene id -> {data, node, figs, t, there, awake, light, motes, state}
var look := 0.0
var clock := 0.0
var words := ""                        # what is being said
var said := 0.0                        # opacity of the words
var card := {}                         # {data, age}: the hour just heard
var telling := false                   # a scene is playing close by: nothing else on the screen
var asleep := {}                       # id -> true: played, until the hunter has gone away


func setup() -> void:
	kept.get_or_add("heard", [])
	# One figure out of sight, so that the first real one costs nothing.
	var first := Figure.new()
	add_child(first)
	first.setup(game, {"at": Vector2.ZERO, "acts": [[0, "stand"]]}, 0)
	first.show_pose()
	first.light(0.02, 0.0)
	first.position = Vector3(0, -60, 0)
	if game.auto.has("echo"):
		game.later(1.2, func(): visit(String(game.auto.echo)))


func heard(id: String) -> bool:
	return id in kept.heard


func open(d: Dictionary) -> bool:
	return not d.has("after") or kept.heard.size() >= int(d.after) or heard(d.id)


## Darkness or mist: when they can be seen.
func veil() -> float:
	var light = game.world.light
	return maxf(smoothstep(0.12, 0.55, light.night), 0.8 if light.weather == "brume" else 0.0)


func update(delta: float) -> void:
	clock += delta
	look -= delta
	var me: Vector3 = game.here()
	var dark := veil()
	if look <= 0.0:
		look = 0.4
		for d in Scenes.SCENES:
			var flat := Vector2(me.x - d.at.x, me.z - d.at.y).length()
			if flat > SHOWN * 0.7:
				asleep.erase(d.id)
			if on.has(d.id):
				if flat > SHOWN + 15.0 or dark <= 0.0 and on[d.id].there <= 0.0:
					on[d.id].node.queue_free()
					on.erase(d.id)
			elif flat < SHOWN and dark > 0.0 and not asleep.has(d.id) and open(d) and not game.hunting:
				raise(d)
	var speaking := ""
	for id in on.keys():
		var s: Dictionary = on[id]
		play(s, delta, dark, me)
		if s.state == "over":
			on.erase(id)
		elif s.state == "alive":
			for l in s.data.lines:
				if s.t >= l[0] and s.t < l[0] + float(l[2] if l.size() > 2 else 4.2):
					speaking = l[1]
	telling = false
	for id in on:
		telling = telling or on[id].state == "alive" and on[id].t > 0.4
	telling = telling and not game.guide.danger()
	game.player.hushed = telling
	if speaking != "" and speaking != words and said <= 0.02:
		words = speaking
	said = move_toward(said, 1.0 if speaking == words and speaking != "" else 0.0, delta * 3.2)
	if not card.is_empty():
		card.age += delta
		if card.age > 9.0:
			card = {}


## The figures of a scene take their places, still.
func raise(d: Dictionary) -> void:
	var node := Node3D.new()
	add_child(node)
	var base := place(d)
	node.position = base
	node.rotation.y = deg_to_rad(d.get("yaw", 0.0))
	var s := {"data": d, "node": node, "figs": [], "t": 0.0, "there": 0.0, "awake": 0.0, "state": "still", "tick": 0}
	for i in d.cast.size():
		var f := Figure.new()
		node.add_child(f)
		f.setup(game, d.cast[i], i + 1)
		s.figs.append(f)
	settle(s, 1.0)
	for f in s.figs:
		f.show_pose()
	s.motes = motes(d.get("wide", 3.2))
	node.add_child(s.motes)
	var lamp := OmniLight3D.new()
	lamp.light_color = Color(1.0, 0.66, 0.32)
	lamp.omni_range = 10.0
	lamp.omni_attenuation = 1.3
	lamp.light_specular = 0.2
	lamp.light_energy = 0.0
	lamp.position = Vector3(0, 1.5, 0)
	node.add_child(lamp)
	s.light = lamp
	if d.has("fire"):                  # something burns in the scene: where, how large
		var spot := MeshInstance3D.new()
		spot.mesh = game.world.fx.dot_mesh(1.0)
		var mat: StandardMaterial3D = spot.mesh.material.duplicate()
		mat.albedo_color = Color(1.0, 0.45, 0.14)
		mat.vertex_color_use_as_albedo = false
		mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
		mat.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_DISABLED
		spot.material_override = mat
		spot.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		spot.position = d.fire
		node.add_child(spot)
		s.fire = spot
	on[d.id] = s


## Where a scene stands: its spot on the ground, or the look-out it is told from.
func place(d: Dictionary) -> Vector3:
	if d.has("vista"):
		for v in game.world.vistas:
			if v.name == d.vista and Vector2(v.at.x, v.at.z).distance_to(d.at) < 60.0:   # the baths have a diving board too
				return floor_at(v.at)
	return floor_at(Vector3(d.at.x, d.get("y", game.ground(d.at).y), d.at.y))


## The feet on whatever floor is there.
func settle(s: Dictionary, k: float) -> void:
	for f in s.figs:
		var at: Vector3 = s.node.to_global(Vector3(f.spot.x, f.ground, f.spot.y))
		var y: float = floor_at(at).y - s.node.position.y
		f.ground = lerpf(f.ground, y, k) if absf(y - f.ground) < 2.2 or k == 1.0 else f.ground


func floor_at(at: Vector3) -> Vector3:
	var q := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 1.3, at + Vector3.DOWN * 3.5, 1)
	if game.player:
		q.exclude = [game.player.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(q)
	return hit.position if not hit.is_empty() else at


func play(s: Dictionary, delta: float, dark: float, me: Vector3) -> void:
	var d: Dictionary = s.data
	var off: Vector3 = me - s.node.position
	var flat := Vector2(off.x, off.z).length()
	var goal := 0.0
	match s.state:
		"still":
			goal = 0.50 * dark
			if flat < d.get("near", NEAR) and absf(off.y) < 5.0 and dark > 0.3 and not game.hunting and s.there > 0.2:
				s.state = "alive"
				s.t = 0.0
				game.sfx("echo_wake", s.node.position + Vector3.UP)
				if d.has("music"):
					game.sfx(d.music, s.node.position + Vector3.UP * 1.4)
				if game.auto.has("moment"):            # captures: straight to a moment of the scene
					for i in int(float(game.auto.moment) * 30.0):
						s.t += 1.0 / 30.0
						for f in s.figs:
							f.live(1.0 / 30.0)
						if i % 6 == 0:
							settle(s, 0.5)
					s.there = 1.0
					s.awake = 1.0
		"alive":
			goal = 1.0
			s.t += delta
			if s.t > d.long:
				s.state = "gone"
				done(d)
			elif flat > maxf(AWAY, d.get("near", NEAR) + 12.0):
				s.state = "still"
				for f in s.figs:
					f.restart()
				settle(s, 1.0)
				for f in s.figs:
					f.show_pose()
		"gone":
			goal = 0.0
			if s.there <= 0.0:
				asleep[d.id] = true
				s.node.queue_free()
				s.state = "over"
				return
	s.there = move_toward(s.there, goal, delta * (0.45 if s.state == "gone" else 0.8))
	s.awake = move_toward(s.awake, 1.0 if s.state == "alive" else 0.0 if s.state == "still" else 1.0, delta * 0.9)
	s.tick += 1
	if s.state != "still":
		if s.tick % 4 == 0:
			settle(s, 0.45)
		for f in s.figs:
			f.live(delta * smoothstep(0.0, 1.0, s.awake))
			if d.has("hail") and s.t > d.hail:         # they have seen the hunter
				var to: Vector3 = s.node.to_local(me)
				var way := atan2(to.x - f.spot.x, to.z - f.spot.y)
				f.yaw = lerp_angle(f.yaw, way, 1.0 - exp(-delta * 2.0))
			f.show_pose()
	for i in s.figs.size():
		s.figs[i].light(clampf(s.there * 1.2 - 0.2 * float(i) / s.figs.size(), 0.0, 1.0) if s.state != "still" else s.there, s.awake)
	var flick := 0.88 + 0.12 * sin(clock * 5.3) * sin(clock * 3.1)
	s.light.light_energy = 1.5 * s.there * maxf(dark, 0.3) * flick
	s.motes.amount_ratio = 1.0 if s.state == "gone" else lerpf(0.18, 0.5, s.awake)
	if s.has("fire"):
		s.fire.scale = Vector3.ONE * 2.6 * s.there * (0.9 + 0.1 * sin(clock * 9.0))


func motes(wide: float) -> GPUParticles3D:
	var g := GPUParticles3D.new()
	g.amount = 170
	g.lifetime = 5.0
	g.preprocess = 4.0
	g.visibility_aabb = AABB(Vector3(-8, -1, -8), Vector3(16, 12, 16))
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(wide, 0.8, wide)
	m.emission_shape_offset = Vector3(0, 0.8, 0)
	m.gravity = Vector3(0, 0.10, 0)
	m.direction = Vector3.UP
	m.spread = 35.0
	m.initial_velocity_min = 0.05
	m.initial_velocity_max = 0.30
	m.turbulence_enabled = true
	m.turbulence_noise_strength = 0.35
	m.turbulence_noise_scale = 2.2
	m.turbulence_influence_min = 0.03
	m.turbulence_influence_max = 0.10
	m.scale_min = 0.5
	m.scale_max = 1.5
	m.color = Color(2.2, 1.35, 0.6)
	m.color_ramp = game.world.fx.fade_ramp(Color.WHITE)
	g.process_material = m
	g.draw_pass_1 = game.world.fx.dot_mesh(0.030)
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return g


func done(d: Dictionary) -> void:
	card = {"data": d, "age": 0.0}
	if heard(d.id):
		return
	kept.heard.append(d.id)
	game.progress.shards += 90
	if d.has("after") and not "echos" in game.progress.perks:
		game.progress.perks.append("echos")
		game.progress.shards += 500
		game.stats = game.progress.stats()
		game.later(6.0, func(): game.notify("Dimanche est fini. Vos techniques reviennent 10 % plus vite · +590 éclats", "good"))
	elif kept.heard.size() == Scenes.SCENES.size() - 1:
		game.later(9.5, func(): game.notify("Il manque une heure à ce dimanche. Le Quai des Grues, avant l’aube.", "good"))
	game.progress.save()


# ---------------------------------------------------------------- the player's side

func holds() -> bool:
	return telling


func gestures() -> Array:
	var close := false
	for id in on:
		close = close or on[id].state == "still" and on[id].there > 0.2 and Vector2(game.here().x - on[id].node.position.x, game.here().z - on[id].node.position.z).length() < 70.0
	return [["echo", [], "La nuit, les ruines se souviennent. Approchez-vous des silhouettes de lumière", close, not kept.heard.is_empty()]]


func tally() -> Array:
	return [["Heures du dernier dimanche", kept.heard.size(), Scenes.SCENES.size()]]


const SIDES := ["à l’est", "au sud-est", "au sud", "au sud-ouest", "à l’ouest", "au nord-ouest", "au nord", "au nord-est"]

## Where the nearest hour still unheard is waiting.
func hint() -> String:
	var me: Vector3 = game.here()
	var best := {}
	for d in Scenes.SCENES:
		if not heard(d.id) and open(d) and (best.is_empty() or d.at.distance_to(Vector2(me.x, me.z)) < best.at.distance_to(Vector2(me.x, me.z))):
			best = d
	if best.is_empty():
		return ""
	var way: Vector2 = best.at - Vector2(me.x, me.z)
	return "Il est %s quelque part %s, à %s." % [best.hour, SIDES[posmod(roundi(way.angle() / (TAU / 8.0)), 8)], "deux pas" if way.length() < 150.0 else "%d m" % (roundi(way.length() / 50.0) * 50)]


func draw(hud) -> void:
	if said > 0.0 and words != "":
		hud.outlined("« %s »" % words, Vector2(140, 548), 25, Color(1.0, 0.90, 0.72, said), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 1000)
	if card.is_empty():
		return
	var k: float = smoothstep(0.0, 1.2, card.age) * (1.0 - smoothstep(7.6, 9.0, card.age))
	var gold := Color(1.0, 0.80, 0.48, k)
	var cream := Color(0.98, 0.95, 0.88, k)
	hud.outlined("Le dernier dimanche", Vector2(340, 176), 15, Color(cream, 0.8 * k), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 600)
	hud.outlined("%s   ·   %s" % [card.data.hour, card.data.place], Vector2(340, 208), 27, gold, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 600)
	# The whole day on a thread, from the first coal to the last boat.
	var left := 440.0
	var wide := 400.0
	hud.draw_line(Vector2(left, 232), Vector2(left + wide, 232), Color(cream, 0.45 * k), 1.5, true)
	for d in Scenes.SCENES:
		var x: float = left + wide * inverse_lerp(6.0, 29.4, d.clock)
		if heard(d.id):
			hud.draw_circle(Vector2(x, 232), 6.5 if d.id == card.data.id else 4.0, gold)
		else:
			hud.draw_arc(Vector2(x, 232), 3.5, 0, TAU, 16, Color(cream, 0.6 * k), 1.3, true)
	var next := hint()
	if next != "":
		hud.outlined(next, Vector2(340, 262), 14, Color(cream, 0.85 * k * smoothstep(1.5, 2.6, card.age)), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 600)


func draw_map(hud) -> void:
	for d in Scenes.SCENES:
		if not heard(d.id):
			continue
		var c: Vector2 = hud.on_map(d.at)
		hud.draw_circle(c, 4.0, Color(0.80, 0.50, 0.16, 0.95))
		hud.draw_arc(c, 7.5, 0, TAU, 20, Color(0.80, 0.50, 0.16, 0.6), 1.4, true)
		if hud.view_zoom > 0.8:
			hud.pen_text(d.hour, c + Vector2(-60, 22), 11, hud.RUST, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 120)


# ---------------------------------------------------------------- captures and checks

## Stands the hunter in front of a scene. back: metres away.
func visit(id: String) -> void:
	for d in Scenes.SCENES:
		if d.id != id:
			continue
		if d.has("after"):
			for o in Scenes.SCENES:
				if o != d and not heard(o.id):
					kept.heard.append(o.id)
		var back := float(game.auto.get("back", 6.5))
		var way := Vector2.from_angle(PI * 0.5 - deg_to_rad(d.get("yaw", 0.0)) + float(game.auto.get("round", 0.0)))
		var p: Vector2 = d.at + way * back
		await game.world.prepare(Vector3(d.at.x, 0, d.at.y))
		var base := place(d)
		p = Vector2(base.x, base.z) + way * back
		var at := floor_at(Vector3(p.x, base.y + 0.5, p.y))
		game.player.spawn_at(at, atan2(way.x, way.y))
		return
