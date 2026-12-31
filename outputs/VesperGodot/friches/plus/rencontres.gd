extends "res://friches/plus/ajout.gd"
## What happens on the road. Every few minutes of wandering, one of these: a star falls (night), a wisp
## offers to show the way to something not found yet (night, mist), or the village sends a parcel down on a
## small parachute, with a letter (day). Never during a hunt, near a fight, or at home.

const FIRST := 95.0                    # seconds of wandering before the first one
const EVERY := [150.0, 290.0]
const STAR_LIFE := 210.0
const FALL := 3.4                      # metres per second, a parcel under its parachute

const LETTERS := [
	{"who": "Mira", "text": "Tu pars toujours sans rien. Voilà de quoi revenir.", "bag": {"potion": 2}},
	{"who": "Éloi", "text": "Du miel. J’en avais mis trois rayons. Le facteur est un ours.", "items": {"miel_sauvage": 2}},
	{"who": "Basile", "text": "Ne la jette pas sur n’importe quoi. Enfin, si.", "bag": {"bomb": 2}},
	{"who": "Sol", "text": "Il est l’heure. Je ne sais pas de quoi, mais il est l’heure.", "shards": 90},
	{"who": "Anouk", "text": "J’ai dessiné à l’avance l’endroit où cette caisse tomberait. Je te joins la feuille, dis-moi si j’avais raison.", "shards": 30, "reveal": 260.0},
	{"who": "Salomé", "text": "Un livre s’est ouvert tout seul à la page des absents. Rentre un soir, qu’on le referme.", "shards": 110},
	{"who": "Tao", "text": "J’avais mis un la dans cette boîte. Si tu ne l’entends pas, c’est qu’il est sorti.", "items": {"cristal_eau": 2}},
	{"who": "Lison", "text": "De l’herbe de mes bacs. Elle s’ennuyait. Montre-lui du pays avant de la boire.", "items": {"herbe_soin": 4}},
	{"who": "Mira", "text": "Dors. Mange. Bois ceci. Dans cet ordre, ou dans un autre.", "bag": {"grande_potion": 1}, "items": {"herbe_soin": 1}},
	{"who": "Le Refuge", "text": "On a allumé une lanterne de plus sur le quai. Personne ne dit pour qui. Voilà, tu sais.", "shards": 150},
]

var wait := FIRST
var now := {}                          # what is under way: {kind, at, node, age, ...}
var letter := {}
var soft: QuadMesh                     # a round glow
var clock := 0.0


func setup() -> void:
	soft = game.world.fx.dot_mesh(1.0)
	kept.get_or_add("letters", 0)
	if game.auto.has("meet"):          # captures and checks
		game.later(1.5, func(): begin(String(game.auto.meet)))


func update(delta: float) -> void:
	clock += delta
	if not now.is_empty():
		now.age += delta
		call(now.kind, delta)
		if game.auto.has("meet") and not now.is_empty() and game.player.has_method("look_at_point"):       # captures face it
			var it: Vector3 = now.at + Vector3.UP * 3.0
			if now.kind == "wisp" or not now.down:
				it = now.head.global_position if now.has("head") else now.node.global_position + Vector3.UP
			game.player.look_at_point(it)
		return
	if game.hunting or not game.input_enabled or game.journey.travelling or game.journey.home_at(game.here(), 60.0) != "" or game.guide.danger():
		return
	var racing = game.plus.find("vent")
	if racing and not racing.run.is_empty():
		return
	wait -= delta
	if wait <= 0.0:
		var light = game.world.light
		var kinds := []
		if light.night > 0.6:
			kinds = ["star", "wisp"] if light.weather in ["clair", "voile"] else ["wisp"]
		elif light.weather == "brume":
			kinds = ["wisp", "parcel"]
		else:
			kinds = ["parcel"]
		begin(kinds.pick_random())


func begin(kind: String) -> void:
	finish()
	call("begin_" + kind)
	if now.is_empty():                 # nowhere to do it: soon again, elsewhere
		wait = 20.0


func finish() -> void:
	if now.has("node") and is_instance_valid(now.node):
		now.node.queue_free()
	now = {}
	wait = randf_range(EVERY[0], EVERY[1])


## Open ground in front of the hunter, dry, away from the houses; INF when there is none.
func clearing(near: float, far: float) -> Vector3:
	var me: Vector3 = game.here()
	var ahead: Vector3 = -game.cam.global_basis.z
	var way := atan2(ahead.z, ahead.x)
	for i in 14:
		var p := Vector2(me.x, me.z) + Vector2.from_angle(way + randf_range(-0.9, 0.9)) * randf_range(near, far)
		if absf(p.x) > 960.0 or absf(p.y) > 960.0:
			continue
		var at: Vector3 = game.ground(p)
		if at.y < game.world.water_at(p.x, p.y) + 0.4 or game.world.terrain.normal(p.x, p.y).y < 0.88 or game.journey.home_at(at, 10.0) != "":
			continue
		var spot: Vector3 = game.open_spot(at, 1.6, 9.0)
		if game.world.walkable(spot):
			return spot
	return Vector3.INF


# ---------------------------------------------------------------- lights

func glow(color: Color, size: float, power := 1.0) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = soft
	var mat: StandardMaterial3D = soft.material.duplicate()
	mat.albedo_color = Color(color.r * power, color.g * power, color.b * power)
	mat.vertex_color_use_as_albedo = false
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_DISABLED
	mat.disable_fog = true
	m.material_override = mat
	m.scale = Vector3.ONE * size
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return m


func lamp(color: Color, energy: float, reach: float) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.light_color = color
	l.light_energy = energy
	l.omni_range = reach
	l.omni_attenuation = 1.4
	l.light_specular = 0.3
	l.light_volumetric_fog_energy = 1.6
	return l


func trail(color: Color, amount: int, life: float, size: float, spread: float) -> GPUParticles3D:
	var g := GPUParticles3D.new()
	g.amount = amount
	g.lifetime = life
	g.local_coords = false
	g.visibility_aabb = AABB(Vector3.ONE * -60.0, Vector3.ONE * 120.0)
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE
	m.emission_sphere_radius = spread
	m.gravity = Vector3(0, -0.25, 0)
	m.initial_velocity_min = 0.05
	m.initial_velocity_max = 0.4
	m.spread = 180.0
	m.scale_min = 0.4
	m.scale_max = 1.2
	m.color = color
	m.color_ramp = game.world.fx.fade_ramp(Color.WHITE)
	g.process_material = m
	g.draw_pass_1 = game.world.fx.dot_mesh(size)
	g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return g


# ---------------------------------------------------------------- the star

func begin_star() -> void:
	var at := clearing(110.0, 210.0)
	if not at.is_finite():
		return
	var node := Node3D.new()
	add_child(node)
	var side: Vector3 = game.cam.global_basis.x * (1.0 if randf() < 0.5 else -1.0)
	var head := Node3D.new()
	head.add_child(glow(Color(0.75, 0.88, 1.0), 7.0, 2.4))
	head.add_child(glow(Color(1.0, 1.0, 1.0), 2.4, 4.0))
	head.add_child(lamp(Color(0.75, 0.86, 1.0), 9.0, 90.0))
	head.add_child(trail(Color(0.75, 0.88, 1.0), 420, 1.9, 2.6, 0.9))
	var tail := MeshInstance3D.new()
	var band := PlaneMesh.new()
	band.size = Vector2(1, 1)
	band.subdivide_depth = 12
	tail.mesh = band
	tail.material_override = ShaderMaterial.new()
	tail.material_override.shader = preload("res://friches/plus/trainee.gdshader")
	tail.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	tail.custom_aabb = AABB(Vector3.ONE * -160.0, Vector3.ONE * 320.0)
	head.add_child(tail)
	node.add_child(head)
	now = {"kind": "star", "at": at, "node": node, "age": 0.0, "head": head, "tail": tail, "from": at + side * 210.0 + Vector3.UP * 260.0 - game.cam.global_basis.z * 60.0, "down": false}
	head.global_position = now.from
	game.sfx("star_fall")


func star(_delta: float) -> void:
	if not now.down:
		var head: Node3D = now.head
		var k: float = clampf(now.age / 1.9, 0.0, 1.0)
		var was := head.global_position
		head.global_position = (now.from as Vector3).lerp(now.at + Vector3.UP * 0.4, k * k)
		now.tail.material_override.set_shader_parameter("back", (now.from - now.at as Vector3).normalized() * minf(130.0, was.distance_to(now.from)))
		if k >= 1.0:
			land_star()
		return
	var left: float = STAR_LIFE - now.age
	var far := Vector2(game.cam.global_position.x - now.at.x, game.cam.global_position.z - now.at.z).length()
	now.beam.material_override.set_shader_parameter("power", 1.5 * smoothstep(0.0, 2.0, now.age - 1.9) * smoothstep(0.0, 40.0, left) * smoothstep(4.0, 60.0, far))
	now.beam.material_override.set_shader_parameter("wide", 5.0 + far * 0.03)
	now.light.light_energy = (2.4 + 0.5 * sin(clock * 3.0)) * smoothstep(0.0, 20.0, left)
	if left <= 0.0:
		game.notify("L’étoile s’est éteinte", "info")
		finish()


func land_star() -> void:
	now.down = true
	now.head.queue_free()
	game.sfx("crystal_shatter", now.at, 4.0)
	if game.audio:
		game.audio.play("wind_note", Vector3.INF, 0.0, 0.5)
	if game.here().distance_to(now.at) < 170.0:
		game.shake(0.25)
	game.notify("Une étoile est tombée", "warn")
	var beam := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	beam.mesh = quad
	var m := ShaderMaterial.new()
	m.shader = preload("res://friches/beam.gdshader")
	m.set_shader_parameter("tint", Color(0.62, 0.80, 1.0))
	m.set_shader_parameter("tall", 320.0)
	m.set_shader_parameter("power", 0.0)
	beam.material_override = m
	beam.custom_aabb = AABB(Vector3(-20, 0, -20), Vector3(40, 320, 40))
	beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	now.node.add_child(beam)
	beam.global_position = now.at
	now.beam = beam
	var ice := StandardMaterial3D.new()
	ice.albedo_color = Color(0.62, 0.78, 0.95)
	ice.roughness = 0.12
	ice.metallic_specular = 0.9
	ice.emission_enabled = true
	ice.emission = Color(0.45, 0.70, 1.0)
	ice.emission_energy_multiplier = 1.3
	ice.rim_enabled = true
	var rng := RandomNumberGenerator.new()
	rng.seed = int(now.at.x * 13.0 + now.at.z)
	for i in 9:
		var c := CylinderMesh.new()
		var tall := rng.randf_range(0.35, 0.8) if i else 1.15
		c.top_radius = 0.0
		c.bottom_radius = tall * 0.17
		c.height = tall
		c.radial_segments = 6
		c.rings = 1
		var s := MeshInstance3D.new()
		s.mesh = c
		s.material_override = ice
		now.node.add_child(s)
		var out := Vector2.from_angle(TAU * i / 8.0) * (0.0 if i == 0 else rng.randf_range(0.14, 0.3))
		s.global_position = now.at + Vector3(out.x, tall * 0.34, out.y)
		s.rotation = Vector3(out.y * 2.1, rng.randf() * TAU, -out.x * 2.1)
	now.light = lamp(Color(0.62, 0.80, 1.0), 2.4, 13.0)
	now.node.add_child(now.light)
	now.light.global_position = now.at + Vector3.UP * 1.3
	var dust := trail(Color(0.70, 0.86, 1.0), 40, 3.2, 0.09, 1.2)
	dust.process_material.gravity = Vector3(0, 0.35, 0)
	now.node.add_child(dust)
	dust.global_position = now.at + Vector3.UP * 0.6


func pick_star() -> void:
	var rare: String = game.progress.RARE.pick_random()
	game.progress.shards += 160
	kept.stars = int(kept.get("stars", 0)) + 1
	game.give(rare)
	game.progress.save()
	game.notify("Étoile tombée · %s · +160 éclats" % game.progress.label(rare), "warn")
	game.sfx("relic")
	finish()


# ---------------------------------------------------------------- the wisp

## Something of the valley not found yet, not too far.
func secret() -> Dictionary:
	var me: Vector3 = game.here()
	var list := []
	for r in game.world.relics:
		if not String(r.id) in game.progress.relics_found:
			list.append(r.at)
	for v in game.world.vistas:
		if not String(v.name) in game.progress.vistas_found:
			list.append(v.at)
	var book = game.plus.find("carnet")
	if book:
		for p in book.Pages.PAGES:
			if not book.found(p.id) and not book.sealed(p):
				list.append(game.ground(book.place(p)))
	var winds = game.plus.find("vent")
	if winds:
		for w in winds.wells:
			if not w.data.key in winds.kept.seen:
				list.append(w.foot)
	for key in game.journey.atlas.places:
		if not game.journey.found(key):
			list.append(game.ground(game.journey.atlas.places[key].at))
	list = list.filter(func(a): return me.distance_to(a) > 60.0 and me.distance_to(a) < 330.0)
	if list.is_empty():
		return {}
	list.sort_custom(func(a, b): return me.distance_squared_to(a) < me.distance_squared_to(b))
	list = list.slice(0, 7)
	var near := list.slice(0, 3)
	near.shuffle()
	for at in near + list.slice(3):                # one that can be walked to, and not by the other end of the valley
		var way: PackedVector3Array = game.world.route(me, at)
		var long := 0.0
		for i in way.size() - 1:
			long += way[i].distance_to(way[i + 1])
		if way.size() > 1 and long < 430.0 and Vector2(way[-1].x - at.x, way[-1].z - at.z).length() < 13.0:
			return {"at": at, "way": way}
	return {}


func begin_wisp() -> void:
	var goal := secret()
	if goal.is_empty():
		return
	var me: Vector3 = game.here()
	var way: PackedVector3Array = goal.way
	var node := Node3D.new()
	add_child(node)
	var warm := Color(0.62, 0.95, 0.80)
	node.add_child(glow(warm, 0.75, 1.5))
	node.add_child(glow(Color(1, 1, 0.92), 0.22, 3.5))
	node.add_child(lamp(warm, 1.7, 11.0))
	node.add_child(trail(warm, 60, 1.9, 0.07, 0.12))
	now = {"kind": "wisp", "at": goal.at, "node": node, "age": 0.0, "way": way, "i": 1, "pos": me - game.cam.global_basis.z * 9.0, "speed": 0.0, "gone": 0.0, "note": 0.0}
	now.pos.y = game.world.terrain.height(now.pos.x, now.pos.z)
	game.notify("Un follet vous attend", "warn")
	game.sfx("wisp_near", now.pos + Vector3.UP)


## It goes ahead, waits for who follows, and goes out over what it wanted to show.
func wisp(delta: float) -> void:
	var me: Vector3 = game.here()
	var pos: Vector3 = now.pos
	var way: PackedVector3Array = now.way
	var far := me.distance_to(pos)
	var end: bool = now.i >= way.size()
	var pace := 0.0 if far > 17.0 or end else lerpf(10.5, 4.0, smoothstep(6.0, 15.0, far))
	now.speed = lerpf(now.speed, pace, 1.0 - exp(-delta * 2.5))
	if not end:
		var to := Vector2(way[now.i].x - pos.x, way[now.i].z - pos.z)
		if to.length() < 2.0:
			now.i += 1
		else:
			var step := to.normalized() * minf(now.speed * delta, to.length())
			pos.x += step.x
			pos.z += step.y
	var ground: float = maxf(game.world.terrain.height(pos.x, pos.z), game.world.water_at(pos.x, pos.z))
	pos.y = lerpf(pos.y, ground, 1.0 - exp(-delta * 4.0))
	now.pos = pos
	# Impatient when it waits, calm when it leads.
	var fret := 1.0 - clampf(now.speed / 5.0, 0.0, 1.0)
	var float_at := Vector3(sin(clock * 1.7) * 0.5 + sin(clock * 4.3) * 0.35 * fret, 1.55 + sin(clock * 2.3) * 0.28 + absf(sin(clock * 3.1)) * 0.35 * fret, cos(clock * 1.4) * 0.5)
	now.node.global_position = pos + float_at
	now.note -= delta
	if now.note < 0.0 and far < 40.0:
		now.note = randf_range(5.0, 9.0)
		game.sfx("wisp_near", now.node.global_position, -4.0)
	if now.gone > 0.0 or (end and far < 9.0):
		now.gone += delta
		var k := clampf(now.gone / 1.4, 0.0, 1.0)
		now.node.scale = Vector3.ONE * (1.0 + sin(k * PI) * 1.3) * (1.0 - k * k)
		if k >= 1.0:
			game.progress.shards += 70
			kept.wisps = int(kept.get("wisps", 0)) + 1
			game.progress.save()
			game.notify("Le follet s’éteint. Regardez autour de vous · +70 éclats", "good")
			finish()
	elif far > 75.0 or now.age > 300.0 or game.hunting:
		game.notify("Le follet est reparti", "info")
		finish()


# ---------------------------------------------------------------- the parcel

func begin_parcel() -> void:
	var at := clearing(70.0, 130.0)
	if not at.is_finite():
		return
	var node := Node3D.new()
	add_child(node)
	var sail := canopy()
	node.add_child(sail)
	node.add_child(crate())
	now = {"kind": "parcel", "at": at, "node": node, "age": 0.0, "sail": sail, "down": false, "tall": 74.0}
	node.global_position = at + Vector3.UP * now.tall
	game.sfx("sheep_bell", game.here() + (at - game.here()).normalized() * 18.0 + Vector3.UP * 14.0)
	game.notify("Un colis du Refuge descend du ciel", "warn")


## Eight gores, cream and saffron, and their cords.
func canopy() -> Node3D:
	var root := Node3D.new()
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var gores := 10
	for g in gores:
		var tint := Color(0.93, 0.87, 0.72) if g % 2 else Color(0.85, 0.48, 0.10)
		for x in 3:
			for y in 7:
				for q in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]:
					var u: float = (x + q[0]) / 3.0
					var v: float = (y + q[1]) / 7.0
					var a := TAU * (g + u) / gores
					var bulge := 1.0 + 0.07 * sin(u * PI) * v
					var up := cos(v * 1.45)
					st.set_color(tint)
					st.set_normal(Vector3(cos(a) * sin(v * 1.45), up, sin(a) * sin(v * 1.45)))
					st.add_vertex(Vector3(cos(a) * sin(v * 1.45) * 1.75 * bulge, 2.5 + up * 1.25 - 0.10 * v * sin(u * PI), sin(a) * sin(v * 1.45) * 1.75 * bulge))
	var cloth := StandardMaterial3D.new()
	cloth.vertex_color_use_as_albedo = true
	cloth.vertex_color_is_srgb = true
	cloth.roughness = 0.9
	cloth.cull_mode = BaseMaterial3D.CULL_DISABLED
	cloth.backlight_enabled = true
	cloth.backlight = Color(0.45, 0.36, 0.20)
	var dome := MeshInstance3D.new()
	dome.mesh = st.commit()
	dome.material_override = cloth
	root.add_child(dome)
	var cord := CylinderMesh.new()
	cord.top_radius = 0.008
	cord.bottom_radius = 0.008
	cord.radial_segments = 5
	var hemp := StandardMaterial3D.new()
	hemp.albedo_color = Color(0.55, 0.45, 0.30)
	for i in gores:
		var a := TAU * i / gores
		var from := Vector3(cos(a) * 1.73, 2.64, sin(a) * 1.73)
		var to := Vector3(cos(a) * 0.12, 0.85, sin(a) * 0.12)
		var c := MeshInstance3D.new()
		c.mesh = cord
		c.material_override = hemp
		c.transform = Transform3D(Basis(Quaternion(Vector3.UP, (from - to).normalized())).scaled_local(Vector3(1, from.distance_to(to), 1)), (from + to) * 0.5)
		root.add_child(c)
	return root


func crate() -> Node3D:
	var root := Node3D.new()
	var wood: Material = game.world.materials.wood
	var rope := StandardMaterial3D.new()
	rope.albedo_color = Color(0.52, 0.40, 0.24)
	rope.roughness = 1.0
	var tin := StandardMaterial3D.new()
	tin.albedo_color = Color(0.86, 0.66, 0.30)
	tin.metallic = 0.6
	tin.roughness = 0.4
	for p in [[Vector3(0.78, 0.50, 0.56), Vector3(0, 0.26, 0), wood], [Vector3(0.84, 0.07, 0.62), Vector3(0, 0.52, 0), wood], [Vector3(0.84, 0.06, 0.62), Vector3(0, 0.03, 0), wood],
			[Vector3(0.05, 0.56, 0.64), Vector3(0.22, 0.29, 0), rope], [Vector3(0.05, 0.56, 0.64), Vector3(-0.22, 0.29, 0), rope], [Vector3(0.10, 0.12, 0.03), Vector3(0, 0.42, 0.325), tin]]:
		var b := BoxMesh.new()
		b.size = p[0]
		var m := MeshInstance3D.new()
		m.mesh = b
		m.position = p[1]
		m.material_override = p[2]
		root.add_child(m)
	return root


func parcel(delta: float) -> void:
	if not now.down:
		now.tall = maxf(now.tall - FALL * delta, 0.0)
		var k: float = clampf(now.tall / 12.0, 0.0, 1.0)
		now.node.global_position = now.at + Vector3(sin(clock * 0.7) * 1.6 * k, now.tall, cos(clock * 0.5) * 1.3 * k)
		now.node.rotation = Vector3(sin(clock * 0.9) * 0.10 * k, clock * 0.12, cos(clock * 0.8) * 0.12 * k)
		if now.tall <= 0.0:
			now.down = true
			now.fold = 0.0
			game.sfx("land", now.at)
	elif now.fold < 1.0:
		now.fold = minf(now.fold + delta * 0.8, 1.0)
		var f: float = smoothstep(0.0, 1.0, now.fold)
		now.sail.scale = Vector3(1.0 + 0.25 * f, 1.0 - 0.90 * f, 1.0 + 0.15 * f)
		now.sail.rotation.z = -0.10 * f
		now.sail.position = Vector3(1.5 * f, 0.06 * f, 0.4 * f)
	if now.age > 420.0 or game.here().distance_to(now.at) > 420.0:
		finish()


func open_parcel() -> void:
	var n: int = int(kept.letters)
	letter = LETTERS[n % LETTERS.size()].duplicate(true)
	kept.letters = n + 1
	var p = game.progress
	var got := []
	for id in letter.get("bag", {}):
		var room: int = mini(p.room(id), int(letter.bag[id]))
		if room > 0:
			game.bag[id] = int(game.bag.get(id, 0)) + room
			got.append("%s ×%d" % [p.CONSUMABLES[id].name, room])
		else:                          # the bag is full: the village paid the post, not the potion
			p.shards += 60
			got.append("60 éclats")
	for id in letter.get("items", {}):
		p.add(id, int(letter.items[id]))
		got.append("%s ×%d" % [p.label(id), int(letter.items[id])])
	if letter.has("shards"):
		p.shards += int(letter.shards)
		got.append("%d éclats" % letter.shards)
	if letter.has("reveal"):
		game.journey.reveal(Vector2(now.at.x, now.at.z), float(letter.reveal))
		got.append("la carte des environs")
	letter.got = " · ".join(got)
	p.save()
	finish()
	game.sfx("parcel_open")
	game.sfx("relic", Vector3.INF, -4.0)
	game.open_menu("plus_rencontres")


# ---------------------------------------------------------------- the player's side

func prompts() -> Array:
	if now.is_empty():
		return []
	if now.kind == "star" and now.down:
		return [[now.at + Vector3.UP * 0.5, 2.8, 0.2, "Ramasser l’étoile tombée", pick_star]]
	if now.kind == "parcel" and now.down:
		return [[now.at + Vector3.UP * 0.4, 2.8, 0.2, "Ouvrir le colis", open_parcel]]
	return []


func draw(hud) -> void:
	if now.is_empty() or now.kind == "wisp" or (now.kind == "star" and not now.down):
		return
	var tint: Color = hud.SKY if now.kind == "star" else hud.GOLD
	hud.compass_marker(now.at, tint, "zone", hud.metres(game.here().distance_to(now.at)))


func menu_input(_step: int, _side: int, accept: bool, back: bool, _event: InputEvent) -> void:
	if accept or back:
		game.close_menu()


func draw_menu(hud) -> void:
	hud.draw_rect(Rect2(0, 0, 1280, 720), Color(0, 0, 0, 0.45))
	hud.draw_set_transform(Vector2(640, 350), -0.014)
	var r := Rect2(-300, -170, 600, 340)
	hud.draw_rect(Rect2(r.position + Vector2(5, 8), r.size), Color(0, 0, 0, 0.35))
	hud.draw_rect(r, hud.PAPER.lightened(0.35))
	hud.draw_rect(r.grow(-12), Color(hud.PEN, 0.18), false, 1.2)
	hud.text("Colis du Refuge", Vector2(-300, -118), 14, hud.RUST, hud.serif, HORIZONTAL_ALIGNMENT_CENTER, 600)
	hud.draw_multiline_string(hud.serif, Vector2(-235, -58), String(letter.get("text", "")), HORIZONTAL_ALIGNMENT_CENTER, 470, 23, 5, hud.PEN)
	hud.text("— " + String(letter.get("who", "")), Vector2(-235, 82), 19, hud.PEN, hud.serif, HORIZONTAL_ALIGNMENT_RIGHT, 470)
	hud.text(String(letter.get("got", "")), Vector2(-300, 132), 14, hud.RUST, hud.bold, HORIZONTAL_ALIGNMENT_CENTER, 600)
	hud.draw_set_transform(Vector2.ZERO, 0.0)
	hud.text("Entrée · reprendre la route", Vector2(0, 640), 15, hud.CREAM, hud.bold, HORIZONTAL_ALIGNMENT_CENTER, 1280)
