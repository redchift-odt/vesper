extends "res://friches/plus/ajout.gd"
## The winds. Columns of warm air rise from the open places of the valley, each under a mast and its sock:
## jump into one, keep the glider open, and it carries the hunter sixty metres up. Chained together they
## cross the country. From seven of them a wind can be followed: rings of leaves, one note each, against time.

const WIDE := 9.0                      # radius of a column
const LIFT := 11.0                     # how fast the air rises, metres per second
const SHOWN := 620.0                   # a column is drawn up to there
const GAP := 36.0                      # metres between two rings
const CATCH := 6.4                     # radius in which a ring is taken
const RINGS := 6                       # rings shown ahead
const MISS := 3.0                      # seconds lost with a ring
const GRADES := ["Feuille", "Plume", "Vent"]
const PAY := [80, 120, 200]
const SONG := [0, 4, 7, 9, 7, 12, 9, 14, 12, 16, 14, 19, 16, 21, 19, 24]

## way: x, z of the turns after the column; best / good: seconds for the two higher grades.
const WELLS := [
	{"key": "jardins", "name": "Le vent des jardins", "at": Vector2(80, 520), "tint": "7f9a3a",
		"way": [Vector2(20, 610), Vector2(110, 690), Vector2(40, 745)], "best": 20.5, "good": 26.5},
	{"key": "porte", "name": "La Porte Sud", "at": Vector2(35, 155), "tint": "8a9a3c"},
	{"key": "marais", "name": "Le tour de la Grande Serre", "at": Vector2(-445, 620), "tint": "d59ab4",
		"way": [Vector2(-560, 650), Vector2(-650, 560), Vector2(-560, 470), Vector2(-470, 510)], "best": 32.5, "good": 41.0},
	{"key": "verger", "name": "Le Verger", "at": Vector2(-350, 740), "tint": "e6c3cf"},
	{"key": "clairiere", "name": "Par-dessus les cimes", "at": Vector2(-735, -300), "tint": "9fb04a",
		"way": [Vector2(-650, -280), Vector2(-610, -170), Vector2(-640, -60), Vector2(-540, -20)], "best": 30.0, "good": 38.0},
	{"key": "cabanes", "name": "Les Cabanes", "at": Vector2(-520, -20), "tint": "93a848"},
	{"key": "lande", "name": "La Lande", "at": Vector2(-320, -600), "tint": "b79ccc"},
	{"key": "beffroi", "name": "Le vent de l’horloge", "at": Vector2(-40, -605), "tint": "c7a8d6",
		"way": [Vector2(-90, -690), Vector2(-190, -660), Vector2(-230, -560), Vector2(-150, -500)], "best": 27.5, "good": 35.0},
	{"key": "coupole", "name": "La Coupole", "at": Vector2(285, -710), "tint": "bda4cf"},
	{"key": "carriere", "name": "Le fil de rouille", "at": Vector2(670, -505), "tint": "d98f35",
		"way": [Vector2(560, -480), Vector2(540, -380), Vector2(640, -320), Vector2(740, -350)], "best": 30.0, "good": 38.0},
	{"key": "triage", "name": "Le Triage", "at": Vector2(560, -310), "tint": "d9a03f"},
	{"key": "relais", "name": "Le Relais", "at": Vector2(680, 110), "tint": "a4a848"},
	{"key": "phare", "name": "L’embrun", "at": Vector2(800, 420), "tint": "e8e4d6",
		"way": [Vector2(900, 440), Vector2(890, 560), Vector2(800, 580), Vector2(700, 630)], "best": 29.5, "good": 37.0},
	{"key": "greve", "name": "La Grève", "at": Vector2(590, 600), "tint": "e6dcc0"},
	{"key": "theatre", "name": "Le Théâtre de verdure", "at": Vector2(400, 310), "tint": "9aac44"},
	{"key": "cloche", "name": "Les Coquelicots", "at": Vector2(140, 770), "tint": "cf5a3a"},
	{"key": "place", "name": "Le vent des toits", "at": Vector2(35, 60), "tint": "a9ad4c",
		"way": [Vector2(60, -28), Vector2(20, -66), Vector2(-24, -58), Vector2(-24, 10), Vector2(0, 72)], "best": 20.5, "good": 26.5},
	{"key": "roue", "name": "La Fête foraine", "at": Vector2(-130, 860), "tint": "d9b04a"},
]

var wells: Array = []                  # {data, foot, tall, node, leaves, threads, sock}
var inside := {}                       # the column that carries the hunter
var gust := 0.0                        # a ring has just been taken: a push that lasts
var look := 0.0
var run := {}                          # the race: {well, rings: Array[Vector3], next, time, started, missed, down}
var before := Vector3.INF
var hoops: Array = []                  # nodes of the rings ahead
var spent: Array = []                  # rings flying apart: [node, age]
var ended := {}                        # what the end card says


func setup() -> void:
	kept.get_or_add("best", {})
	kept.get_or_add("seen", [])
	var card := QuadMesh.new()
	card.size = Vector2(0.24, 0.24)
	var leaf: Texture2D = game.world.texture("res://friches/tex/leaf.png")
	var strands := threads()
	for i in WELLS.size():
		var d: Dictionary = WELLS[i]
		var w := {"data": d, "tall": 62.0, "node": Node3D.new()}
		w.foot = Vector3(d.at.x, maxf(game.world.terrain.height(d.at.x, d.at.y), game.world.terrain.WATER), d.at.y)
		w.node.position = w.foot
		add_child(w.node)
		var tint := Color(String(d.tint))
		w.leaves = swarm(card, leaf, tint, 130, false)
		w.node.add_child(w.leaves)
		var air := MeshInstance3D.new()
		air.mesh = strands
		air.material_override = ShaderMaterial.new()
		air.material_override.shader = preload("res://friches/plus/filets.gdshader")
		air.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		air.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		w.node.add_child(air)
		w.threads = air
		w.node.add_child(mast(i))
		w.node.hide()
		wells.append(w)
	for i in RINGS + 2:
		var h := Node3D.new()
		var quad := QuadMesh.new()
		quad.size = Vector2(1, 1) * 5.2 * 2.0 / 0.8
		var face := MeshInstance3D.new()
		face.mesh = quad
		face.material_override = ShaderMaterial.new()
		face.material_override.shader = preload("res://friches/plus/filets.gdshader")
		face.material_override.set_shader_parameter("ring", 1.0)
		face.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		h.add_child(face)
		h.add_child(swarm(card, leaf, Color("e0b04a"), 34, true))
		h.hide()
		add_child(h)
		hoops.append(h)


## Leaves in the wind, moved by the shader alone.
func swarm(card: Mesh, leaf: Texture2D, tint: Color, count: int, ring: bool) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = card
	mm.instance_count = count
	var rng := RandomNumberGenerator.new()
	rng.seed = count
	for i in count:
		mm.set_instance_transform(i, Transform3D())
		mm.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), rng.randf()))
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.material_override = ShaderMaterial.new()
	node.material_override.shader = preload("res://friches/plus/souffle.gdshader")
	node.material_override.set_shader_parameter("leaf", leaf)
	node.material_override.set_shader_parameter("tint", tint)
	node.material_override.set_shader_parameter("ring", 1.0 if ring else 0.0)
	node.material_override.set_shader_parameter("wide", 5.2 if ring else WIDE)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb = AABB(Vector3(-14, -14, -14), Vector3(28, 28, 28)) if ring else AABB(Vector3(-12, 0, -12), Vector3(24, 66, 24))
	return node


## Strokes of wind: each one follows its own piece of a rising spiral.
func threads() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rng := RandomNumberGenerator.new()
	rng.seed = 41
	for k in 17:
		var steps := 34
		var low := 58.0 * pow(float(k) / 17.0, 1.1)
		var tall := rng.randf_range(13.0, 22.0)
		var turn := rng.randf_range(0.30, 0.62) * TAU
		var from := rng.randf() * TAU
		var wide := WIDE * rng.randf_range(0.45, 1.0) * (0.55 + 0.45 * minf(low / 30.0, 1.0))
		var sway := rng.randf_range(-0.28, 0.28)
		var ring: Array = []
		for i in steps + 1:
			var h := float(i) / steps
			var a := from + turn * h
			var r := wide * (1.0 + sway * sin(h * 4.4 + k) + 0.25 * h)
			ring.append(Vector3(cos(a) * r, low + tall * (0.35 * h + 0.65 * h * h), sin(a) * r))
		var thick := rng.randf_range(0.14, 0.30)
		var tone := Color(rng.randf(), rng.randf(), 0)
		for i in steps:
			var here := Vector3(0, thick * sin(PI * clampf(float(i) / steps, 0.02, 0.98)), 0)
			var next := Vector3(0, thick * sin(PI * clampf(float(i + 1) / steps, 0.02, 0.98)), 0)
			var quad := [[ring[i] - here, 0.0, i], [ring[i + 1] - next, 0.0, i + 1], [ring[i + 1] + next, 1.0, i + 1],
				[ring[i] - here, 0.0, i], [ring[i + 1] + next, 1.0, i + 1], [ring[i] + here, 1.0, i]]
			for q in quad:
				st.set_color(tone)
				st.set_uv(Vector2(q[1], float(q[2]) / steps))
				st.add_vertex(q[0])
	return st.commit()


## A larch pole, its iron and its sock.
func mast(i: int) -> Node3D:
	var root := Node3D.new()
	root.position = Vector3(2.6, 0, 1.6)
	var foot: Vector3 = Vector3(WELLS[i].at.x + 2.6, 0, WELLS[i].at.y + 1.6)
	root.position.y = game.world.terrain.height(foot.x, foot.z) - game.world.terrain.height(WELLS[i].at.x, WELLS[i].at.y) - 0.15
	root.rotation = Vector3(0.03 * sin(i * 3.0), i * 1.3, 0.035 * cos(i * 2.0))
	var wood := StandardMaterial3D.new()
	wood.albedo_color = Color(0.40, 0.31, 0.22)
	wood.roughness = 0.9
	var iron := StandardMaterial3D.new()
	iron.albedo_color = Color(0.30, 0.22, 0.16)
	iron.roughness = 0.55
	iron.metallic = 0.7
	for part in [[0.055, 0.085, 4.6, 2.3, wood], [0.10, 0.12, 0.30, 0.15, iron], [0.075, 0.075, 0.10, 4.35, iron], [0.018, 0.018, 0.5, 4.8, iron]]:
		var c := CylinderMesh.new()
		c.top_radius = part[0]
		c.bottom_radius = part[1]
		c.height = part[2]
		c.radial_segments = 12
		var m := MeshInstance3D.new()
		m.mesh = c
		m.position.y = part[3]
		m.material_override = part[4]
		root.add_child(m)
	var hoop := TorusMesh.new()
	hoop.inner_radius = 0.29
	hoop.outer_radius = 0.32
	hoop.rings = 24
	hoop.ring_segments = 6
	var rim := MeshInstance3D.new()
	rim.mesh = hoop
	rim.position.y = 5.0
	rim.material_override = iron
	root.add_child(rim)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for y in 18:
		for x in 18:
			for q in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]:
				var u := float(x + q[0]) / 18.0
				var v := float(y + q[1]) / 18.0
				var r := lerpf(0.30, 0.13, v)
				st.set_uv(Vector2(u, v))
				st.set_normal(Vector3(cos(u * TAU), 0.1, sin(u * TAU)))
				st.add_vertex(Vector3(cos(u * TAU) * r, 5.0 + v * 2.3, sin(u * TAU) * r))
	var sock := MeshInstance3D.new()
	sock.mesh = st.commit()
	sock.material_override = ShaderMaterial.new()
	sock.material_override.shader = preload("res://friches/plus/manche.gdshader")
	sock.material_override.set_shader_parameter("seed", i * 5.3)
	if WELLS[i].has("way"):            # a wind that can be followed wears saffron
		sock.material_override.set_shader_parameter("one", Color(0.86, 0.50, 0.08))
	root.add_child(sock)
	return root


func gestures() -> Array:
	return [["puits", ["Espace"], "Air montant : sauter dedans et garder Espace pour s’envoler", not inside.is_empty() and game.player.state != "glide", game.player.state == "glide" and not inside.is_empty()]]


func tally() -> Array:
	return [["Airs montants trouvés", kept.seen.size(), WELLS.size()],
		["Vents suivis jusqu’au bout", kept.best.size(), WELLS.filter(func(w): return w.has("way")).size()]]


func update(delta: float) -> void:
	var me = game.player
	if me == null:
		return
	var at: Vector3 = me.global_position
	inside = {}
	look -= delta
	var tick := look <= 0.0
	if tick:
		look = 0.25
	var day: float = 1.0 - game.world.light.night
	for w in wells:
		var flat := Vector2(at.x - w.foot.x, at.z - w.foot.z).length()
		if tick:
			w.node.visible = flat < SHOWN
			if w.node.visible:
				w.threads.material_override.set_shader_parameter("day", day)
				var close := 1.0 - smoothstep(SHOWN * 0.75, SHOWN, flat)
				w.threads.material_override.set_shader_parameter("power", close)
				w.leaves.material_override.set_shader_parameter("power", close)
			if flat < 90.0 and not w.data.key in kept.seen:
				kept.seen.append(w.data.key)
				game.notify("Air montant : " + w.data.name, "good")
		if flat < WIDE and at.y > w.foot.y - 2.0 and at.y < w.foot.y + w.tall + 6.0:
			inside = w
			inside.off = Vector3(w.foot.x - at.x, 0.0, w.foot.z - at.z)
	gust = maxf(gust - delta, 0.0)
	var lift := 0.0
	if not inside.is_empty():
		var up: float = at.y - inside.foot.y
		lift = LIFT * (1.0 - smoothstep(inside.tall - 8.0, inside.tall + 3.0, up))
		# The air turns, and keeps in its middle who lets it carry them.
		if me.state == "glide":
			var pull: Vector3 = inside.off * 0.55 * (1.0 - smoothstep(inside.tall - 14.0, inside.tall, up))
			me.velocity.x += pull.x * delta * 3.0
			me.velocity.z += pull.z * delta * 3.0
	if gust > 0.0:
		lift = maxf(lift, 9.0)
	me.lift_air = lift
	me.lift_calm = not inside.is_empty() and lift > 3.0
	race(delta)
	before = at


# ---------------------------------------------------------------- following a wind

## The rings of a wind, computed from its turns: down from the top of the column to a last one near the ground.
func path(w: Dictionary) -> Array[Vector3]:
	var curve := Curve3D.new()
	var turns: Array = [w.data.at] + w.data.way
	for i in turns.size():
		var a: Vector2 = turns[maxi(i - 1, 0)]
		var b: Vector2 = turns[mini(i + 1, turns.size() - 1)]
		var t := (b - a) * 0.17
		curve.add_point(Vector3(turns[i].x, 0, turns[i].y), -Vector3(t.x, 0, t.y), Vector3(t.x, 0, t.y))
	var long := curve.get_baked_length()
	var count := int((long - 24.0) / GAP) + 1
	var top: float = w.foot.y + w.tall - 5.0
	var end: Vector2 = turns[-1]
	var low: float = maxf(game.world.terrain.height(end.x, end.y), game.world.terrain.WATER) + 9.0
	var out: Array[Vector3] = []
	for i in count:
		var p := curve.sample_baked(24.0 + i * GAP)
		p.y = lerpf(top, low, pow(float(i) / maxf(count - 1, 1), 1.15))
		p.y = maxf(p.y, maxf(game.world.terrain.height(p.x, p.z), game.world.terrain.WATER) + 9.0)
		out.append(p)
	return out


func prompts() -> Array:
	if not run.is_empty() or game.hunting:
		return []
	for w in wells:
		if w.data.has("way") and game.here().distance_to(w.foot + Vector3(2.6, 0, 1.6)) < 3.4:
			var had: int = int(kept.best.get(w.data.key, {}).get("grade", -1))
			var mark: String = "" if had < 0 else " · " + String(GRADES[had])
			return [[w.foot + Vector3(2.6, 1.4, 1.6), 3.4, 0.2, "Suivre « %s »%s" % [w.data.name, mark], start.bind(w)]]
	return []


func start(w: Dictionary) -> void:
	run = {"well": w, "rings": path(w), "next": 0, "time": 0.0, "started": false, "missed": 0, "down": 0.0}
	ended = {}
	game.sfx("vista")
	game.hud.show_banner(w.data.name, "Montez avec l’air, puis passez dans chaque anneau de feuilles", "warn")
	show_rings()


func show_rings() -> void:
	for h in hoops:
		if not spent.any(func(s): return s[0] == h):
			h.hide()
	if run.is_empty():
		return
	var rings: Array = run.rings
	var free: Array = hoops.filter(func(h): return not spent.any(func(s): return s[0] == h))
	for i in range(run.next, mini(run.next + RINGS, rings.size())):
		var k: int = i - run.next
		if k >= free.size():
			break
		var h: Node3D = free[k]
		var a: Vector3 = rings[i - 1] if i > 0 else run.well.foot + Vector3.UP * run.well.tall
		var b: Vector3 = rings[i + 1] if i + 1 < rings.size() else rings[i] * 2.0 - a
		h.global_position = rings[i]
		h.look_at(rings[i] + (b - a), Vector3.UP)
		var glow: Color = Color("ffd070") if k == 0 else Color("fff4dc")
		h.get_child(0).material_override.set_shader_parameter("tint", glow)
		h.get_child(0).material_override.set_shader_parameter("power", 1.5 if k == 0 else lerpf(0.62, 0.22, float(k) / RINGS))
		h.get_child(1).material_override.set_shader_parameter("power", 1.0)
		h.scale = Vector3.ONE
		h.show()


func race(delta: float) -> void:
	for i in range(spent.size() - 1, -1, -1):
		var s: Array = spent[i]
		s[1] += delta * 1.5
		s[0].get_child(0).material_override.set_shader_parameter("power", 2.0 * (1.0 - s[1]))
		s[0].get_child(1).material_override.set_shader_parameter("power", 1.0 + s[1])
		s[0].scale = Vector3.ONE * (1.0 + s[1] * 0.5)
		if s[1] >= 1.0:
			s[0].hide()
			s[0].scale = Vector3.ONE
			spent.remove_at(i)
	if run.is_empty():
		return
	var me = game.player
	var at: Vector3 = me.global_position + Vector3.UP * 1.0
	if game.hunting or game.journey.travelling or me.state == "fainted":
		stop("Le vent retombe")
		return
	if run.started:
		run.time += delta
	var ring: Vector3 = run.rings[run.next]
	var from: Vector3 = before + Vector3.UP if before.is_finite() else at
	var near := Geometry3D.get_closest_point_to_segment(ring, from, at)
	if near.distance_to(ring) < CATCH:
		take(true)
	elif run.next + 1 < run.rings.size() and run.started:
		var after: Vector3 = run.rings[run.next + 1]
		if at.distance_to(after) < at.distance_to(ring) * 0.8 or (at - ring).dot(after - ring) > GAP * GAP * 0.5:
			take(false)
	if run.is_empty():
		return
	# On the ground the wind waits a little, then gives up.
	run.down = run.down + delta if run.started and me.state in ["ground", "slide", "swim"] else 0.0
	if run.down > 4.0 or (not run.started and at.distance_to(run.well.foot) > 170.0):
		stop("Le vent retombe")


func take(caught: bool) -> void:
	var i: int = run.next
	if caught:
		gust = 0.55
		var me = game.player
		var way: Vector3 = (run.rings[mini(i + 1, run.rings.size() - 1)] - me.global_position)
		way.y = 0.0
		if way.length() > 1.0 and me.state == "glide":
			me.velocity += way.normalized() * 5.0
		if game.audio:
			game.audio.play("wind_note", Vector3.INF, 0.0, pow(2.0, float(SONG[i % SONG.size()] - 5) / 12.0))
		for h in hoops:
			if h.visible and h.global_position.distance_to(run.rings[i]) < 0.5 and not spent.any(func(s): return s[0] == h):
				spent.append([h, 0.0])
	else:
		run.missed += 1
		run.time += MISS
		game.sfx("ui_back")
	run.started = true
	run.next += 1
	if run.next >= run.rings.size():
		finish()
	else:
		show_rings()


func finish() -> void:
	var d: Dictionary = run.well.data
	var t: float = run.time
	var grade := 2 if t <= d.best else (1 if t <= d.good else 0)
	var had: Dictionary = kept.best.get(d.key, {"grade": -1, "time": INF})
	var pay := 0
	for g in range(int(had.grade) + 1, grade + 1):
		pay += PAY[g]
	game.progress.shards += pay
	var record: bool = t < float(had.time)
	kept.best[d.key] = {"grade": maxi(grade, int(had.grade)), "time": minf(t, float(had.time))}
	ended = {"name": d.name, "time": t, "grade": grade, "missed": run.missed, "record": record and had.grade >= 0, "pay": pay, "age": 0.0,
		"next": d.best if grade == 1 else (d.good if grade == 0 else 0.0)}
	run = {}
	show_rings()
	game.sfx("quest_clear" if grade == 2 else "relic")
	var all: Array = WELLS.filter(func(w): return w.has("way"))
	if not "vents" in game.progress.perks and all.all(func(w): return kept.best.has(w.key)):
		game.progress.perks.append("vents")
		game.later(4.0, func(): game.hud.show_banner("Les sept vents", "Le planeur tombe moins vite, pour toujours", "warn"))
	game.progress.save()


func stop(text: String) -> void:
	run = {}
	show_rings()
	game.notify(text, "info")


func always(real: float) -> void:
	if not ended.is_empty() and game.menu == "":
		ended.age += real
		if ended.age > 7.0:
			ended = {}


# ---------------------------------------------------------------- display

static func seconds(t: float) -> String:
	return "%d,%d s" % [int(t), int(fmod(t, 1.0) * 10.0)]


func draw(hud) -> void:
	if not run.is_empty():
		var ring: Vector3 = run.rings[run.next]
		hud.compass_marker(ring, hud.GOLD, "zone")
		pointer(hud, ring)
		hud.shade(run.well.data.name, Vector2(440, 108), 15, hud.CREAM, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 400)
		hud.shade("%s    %d / %d" % [seconds(run.time), run.next, run.rings.size()], Vector2(440, 134), 20, hud.GOLD, hud.bold, HORIZONTAL_ALIGNMENT_CENTER, 400)
	if not ended.is_empty():
		var a := smoothstep(0.0, 0.4, ended.age) * (1.0 - smoothstep(6.2, 7.0, ended.age))
		var r := Rect2(470, 150, 340, 132)
		hud.plate(r, Color(0.04, 0.06, 0.05, 0.72 * a), 12, Color(hud.GOLD, 0.4 * a))
		hud.text(ended.name, Vector2(470, 180), 18, Color(hud.CREAM, a), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 340)
		hud.text(GRADES[ended.grade], Vector2(470, 214), 28, Color([hud.LEAF, hud.SKY, hud.GOLD][ended.grade], a), hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 340)
		var line := seconds(ended.time) + (" · record" if ended.record else "") + (" · %d anneau%s manqué%s" % [ended.missed, "x" if ended.missed > 1 else "", "s" if ended.missed > 1 else ""] if ended.missed else "")
		hud.text(line, Vector2(470, 240), 14, Color(hud.CREAM, a), hud.bold, HORIZONTAL_ALIGNMENT_CENTER, 340)
		var more := ("+%d éclats" % ended.pay if ended.pay else "") + ("  ·  " if ended.pay and ended.next else "") + ("%s en %s" % [GRADES[ended.grade + 1], seconds(ended.next)] if ended.next else "")
		hud.text(more, Vector2(470, 264), 13, Color(hud.MUTED, a), hud.font, HORIZONTAL_ALIGNMENT_CENTER, 340)


## A small chevron at the edge of the view when the next ring is out of sight.
func pointer(hud, ring: Vector3) -> void:
	var cam: Camera3D = game.cam
	var local: Vector3 = cam.global_transform.affine_inverse() * ring
	var size := get_viewport().get_visible_rect().size
	var p: Vector2 = cam.unproject_position(ring) / size * Vector2(1280, 720)
	if local.z < 0.0 and Rect2(60, 60, 1160, 600).has_point(p):
		return
	var dir := Vector2(local.x, -local.y).normalized()
	if dir == Vector2.ZERO:
		dir = Vector2.DOWN
	var c: Vector2 = Vector2(640, 360) + dir * Vector2(330, 230)
	var side := Vector2(-dir.y, dir.x)
	hud.draw_colored_polygon(PackedVector2Array([c + dir * 16, c - dir * 6 + side * 11, c, c - dir * 6 - side * 11]), hud.GOLD)


func draw_map(hud) -> void:
	for w in wells:
		if not w.data.key in kept.seen:
			continue
		var c: Vector2 = hud.on_map(w.data.at)
		var ink: Color = hud.RUST if w.data.has("way") else Color(hud.PEN, 0.75)
		var line := PackedVector2Array()
		for i in 22:
			var k := i / 21.0
			line.append(c + Vector2.from_angle(k * TAU * 1.7) * (1.5 + 7.0 * k))
		hud.draw_polyline(line, ink, 1.8, true)
		if w.data.has("way") and hud.view_zoom > 0.8:
			var best: Dictionary = kept.best.get(w.data.key, {})
			if not best.is_empty():
				hud.pen_text(GRADES[int(best.grade)], c + Vector2(-60, 22), 11, hud.RUST, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 120)
