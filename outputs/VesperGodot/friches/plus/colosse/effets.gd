extends Node3D
## What the walk of the Berce-Colline does to the valley: weight of its steps, dust and water, birds, the
## breath and the song, the shade under it from far away, the air that rises behind it.

const Marche := preload("res://friches/plus/colosse/marche.gd")
const SONS := "res://friches/plus/colosse/sons/"
const AIR := 8.5                    # radius of the column that follows it
const TALL := 54.0

var game
var march
var sounds := {}
var puffs: Array = []               # one per leg: {node, mat, age}
var beats := [INF, INF, INF, INF]
var speakers := {}
var shade: Decal
var column: Node3D
var leaves: ShaderMaterial
var threads: ShaderMaterial
var inside := false
var ring := 0.0                     # tremor of the pond


func build(owner_game, owner_march) -> void:
	game = owner_game
	march = owner_march
	for f in ["pas_1", "pas_2", "pas_3", "eau_1", "eau_2", "bois_1", "bois_2", "bois_3", "chant_1", "chant_2", "chant_3", "souffle", "ruisseau", "cloche"]:
		sounds[f] = AudioStreamOggVorbis.load_from_file(SONS + f + ".ogg")
	sounds.souffle.loop = true
	sounds.ruisseau.loop = true
	for k in 4:
		speakers["pas%d" % k] = voice(30.0, 620.0, 2.0)
	speakers.bois = voice(16.0, 240.0, -6.0)
	speakers.chant = voice(75.0, 2400.0, 3.0)
	speakers.souffle = voice(9.0, 90.0, -11.0)
	speakers.ruisseau = voice(6.0, 70.0, -13.0)
	speakers.cloche = voice(18.0, 300.0, -3.0)
	speakers.chant.attenuation_filter_cutoff_hz = 1400.0
	var card := QuadMesh.new()
	card.size = Vector2(2, 2)
	for k in 4:
		var m := ShaderMaterial.new()
		m.shader = load("res://friches/plus/colosse/pas.gdshader")
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = card
		mm.instance_count = 72
		for i in 72:
			mm.set_instance_transform(i, Transform3D())
			mm.set_instance_custom_data(i, Color(fposmod(i * 0.618034, 1.0), randf(), randf(), randf()))
		var node := MultiMeshInstance3D.new()
		node.multimesh = mm
		node.material_override = m
		node.custom_aabb = AABB(Vector3(-14, -2, -14), Vector3(28, 16, 28))
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		node.visible = false
		add_child(node)
		puffs.append({"node": node, "mat": m, "age": 100.0})
	shade = Decal.new()
	shade.texture_albedo = blot()
	shade.modulate = Color(0.02, 0.03, 0.02, 0.0)
	shade.size = Vector3(46, 60, 84)
	shade.upper_fade = 0.02
	shade.lower_fade = 0.02
	shade.cull_mask = 1
	add_child(shade)
	air()


func voice(unit: float, far: float, db: float) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.bus = &"FrichesWorld" if AudioServer.get_bus_index(&"FrichesWorld") >= 0 else &"Master"
	p.unit_size = unit
	p.max_distance = far
	p.volume_db = db
	p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	p.attenuation_filter_cutoff_hz = 2600.0
	p.attenuation_filter_db = -22.0
	add_child(p)
	return p


func say(who: String, what: String, at: Vector3, pitch := 1.0, db := 0.0) -> void:
	var p: AudioStreamPlayer3D = speakers[who]
	if not p.has_meta("db"):
		p.set_meta("db", p.volume_db)
	p.stream = sounds[what]
	p.volume_db = float(p.get_meta("db")) + db
	p.pitch_scale = pitch
	p.global_position = at
	p.play()


## Soft dark patch: what is left of its shade past the reach of the real one.
func blot() -> Texture2D:
	var image := Image.create(64, 128, true, Image.FORMAT_RGBA8)
	for y in 128:
		for x in 64:
			var d := Vector2((x - 31.5) / 32.0, (y - 63.5) / 64.0)
			var neck := 1.0 - smoothstep(0.0, 0.16, absf(d.x)) if d.y < -0.4 else 0.0
			var a := 1.0 - smoothstep(0.35, 0.92, Vector2(d.x, maxf(absf(d.y) - 0.12, 0.0) * 1.6).length())
			image.set_pixel(x, y, Color(1, 1, 1, clampf(maxf(a, neck * 0.6 * (1.0 - smoothstep(0.7, 0.95, -d.y))), 0.0, 1.0)))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


## The warm air it drags behind: a glider can ride it up to the back.
func air() -> void:
	column = Node3D.new()
	add_child(column)
	var wind = load("res://friches/plus/vent.gd")
	var card := QuadMesh.new()
	card.size = Vector2(0.20, 0.20)
	var leaf: Texture2D = game.world.texture("res://friches/tex/leaf.png")
	var maker = wind.new()
	var swarm: MultiMeshInstance3D = maker.swarm(card, leaf, Color("8a9a3c"), 110, false)
	leaves = swarm.material_override
	leaves.set_shader_parameter("tall", TALL)
	leaves.set_shader_parameter("wide", AIR)
	column.add_child(swarm)
	var strokes := MeshInstance3D.new()
	strokes.mesh = maker.threads()
	threads = ShaderMaterial.new()
	threads.shader = load("res://friches/plus/filets.gdshader")
	strokes.material_override = threads
	strokes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	strokes.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	strokes.scale = Vector3(1, TALL / 62.0, 1)
	column.add_child(strokes)
	maker.free()


## A foot has come down when its number changes.
func steps(s: float, speed: float) -> void:
	for k in 4:
		var b: Vector2 = march.beat(k, s)
		if b.x != beats[k]:
			if is_finite(beats[k]) and b.x == beats[k] + 1.0 and speed > 0.02:
				landed(k, march.print_of(k, int(b.x)))
			beats[k] = b.x


func landed(k: int, spot: Array) -> void:
	var at: Vector3 = spot[0]
	var level: float = game.world.terrain.WATER
	var wet := at.y < level - 0.3
	var here: Vector3 = game.here()
	var far := here.distance_to(at)
	ring = 1.0
	var p: Dictionary = puffs[k]
	p.age = 0.0
	p.node.visible = far < 420.0
	p.node.position = Vector3(at.x, level if wet else at.y, at.z)
	p.mat.set_shader_parameter("water", 1.0 if wet else 0.0)
	p.mat.set_shader_parameter("dust", Color(0.46, 0.45, 0.38).lerp(Color(0.30, 0.30, 0.24), clampf(game.world.light.wet if "wet" in game.world.light else 0.0, 0.0, 1.0)))
	say("pas%d" % k, "eau_%d" % (1 + randi() % 2) if wet else "pas_%d" % (1 + randi() % 3), at, randf_range(0.92, 1.06))
	if far < 200.0 and randf() < 0.55:
		say("bois", "bois_%d" % (1 + randi() % 3), at + Vector3.UP * 14.0, randf_range(0.7, 0.95))
	if far < 90.0:
		game.shake(0.34 * pow(1.0 - far / 90.0, 1.4))
	if far < 300.0:
		get_tree().call_group("fauna", "scare", at, 34.0)


## Every picture. close: distance of the hunter to the body.
func update(delta: float, bones: Array[Transform3D], close: float) -> void:
	ring = maxf(0.0, ring - delta * 0.45)
	for p in puffs:
		if p.age < 6.0:
			p.age += delta
			p.mat.set_shader_parameter("age", p.age)
			if p.age >= 6.0:
				p.node.visible = false
	var head := bones[Marche.HEAD] * Vector3(0, 41.0, -56.0)
	hum("souffle", head, close < 120.0)
	hum("ruisseau", bones[0] * Vector3(-12.0, 34.0, 10.2), close < 100.0)
	speakers.chant.global_position = head
	# Shade.
	var light = game.world.light
	var sun: Vector3 = light.sun.global_basis.z if "sun" in light and light.sun else Vector3.UP
	var cam := get_viewport().get_camera_3d()
	var from := cam.global_position.distance_to(bones[0] * Vector3(0, 20, 0)) if cam else 0.0
	var strong := smoothstep(0.10, 0.35, sun.y) * smoothstep(150.0, 210.0, from) * (1.0 - smoothstep(1300.0, 1700.0, from)) * (1.0 - float(light.night))
	shade.visible = strong > 0.01
	if shade.visible:
		var m := bones[0] * Vector3(0, 27, -3)
		var slide := Vector3(sun.x, 0, sun.z) / maxf(sun.y, 0.1) * 24.0
		var foot := m - slide.limit_length(70.0)
		foot.y = game.world.terrain.height(foot.x, foot.z)
		shade.global_transform = Transform3D(Basis(Vector3.UP, atan2(bones[0].basis.z.x, bones[0].basis.z.z)), foot)
		shade.modulate.a = 0.55 * strong


func hum(who: String, at: Vector3, wanted: bool) -> void:
	var p: AudioStreamPlayer3D = speakers[who]
	p.global_position = at
	if wanted and not p.playing:
		p.stream = sounds[who]
		p.play()
	elif not wanted and p.playing:
		p.stop()


## The column under and behind the rump: lifts the glider of the hunter. After vent.gd, which resets these.
func lift(delta: float, bones: Array[Transform3D], me, close: float) -> void:
	var foot := bones[0] * Vector3(0, 0, 41.0)
	foot.y = maxf(game.world.terrain.height(foot.x, foot.z), game.world.terrain.WATER)
	column.visible = close < 520.0
	column.global_position = foot
	if column.visible:
		var k := 1.0 - smoothstep(380.0, 520.0, close)
		leaves.set_shader_parameter("power", k)
		threads.set_shader_parameter("power", 0.42 * (1.0 - smoothstep(160.0, 300.0, close)))
		threads.set_shader_parameter("day", 1.0 - float(game.world.light.night))
	var at: Vector3 = me.global_position
	var flat := Vector3(foot.x - at.x, 0, foot.z - at.z)
	var was := inside
	inside = flat.length() < AIR and at.y > foot.y - 2.0 and at.y < foot.y + TALL + 6.0
	if inside:
		var up := at.y - foot.y
		var force := 11.0 * (1.0 - smoothstep(TALL - 8.0, TALL + 3.0, up))
		me.lift_air = maxf(me.lift_air, force)
		me.lift_calm = me.lift_calm or force > 3.0
		if me.state == "glide":
			var pull := flat * 0.55 * (1.0 - smoothstep(TALL - 14.0, TALL, up))
			me.velocity.x += pull.x * delta * 3.0
			me.velocity.z += pull.z * delta * 3.0
	elif was:
		me.lift_air = 0.0
		me.lift_calm = false
