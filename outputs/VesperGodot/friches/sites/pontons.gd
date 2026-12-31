extends "res://friches/sites/wilds/kit.gd"
## Les Pontons: the outpost of Les Serres, a hamlet on stilts above the reeds. From its last planks one puts
## a lantern on the water; the others follow, and every night after that they are there.
## Drawn by outputs/Blender/friches/wilds_pontons.py.

const END := Vector3(38.0, 0.0, -2.6)
const COUNT := 42

var fleet: ShaderMaterial
var since := -1.0                 # seconds since the first one was put down; below 0: none yet
var out := false


func plan() -> void:
	super()
	if sheet.is_empty():
		return
	acts.append({"at": here([37.6, 0.95, -2.6]), "text": "Poser une lanterne sur l’eau", "do": put_down, "reach": 2.8})


func build() -> void:
	await furnish()
	var o := frame.origin
	# Breath of the lake under the decks.
	mist(o + Vector3(24, -1.0, 0), Vector3(46, 3.4, 44), 0.022, Color(0.92, 0.97, 1.0), RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID)
	await breath(600)
	motes(o + Vector3(16, 1.8, 0), Vector3(12, 1.6, 12), 70, Color(1.0, 0.96, 0.78))
	await breath()
	lanterns()


## A six-sided paper lantern on its little raft.
func lantern() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ring := func(r: float, y: float, k: int, c: Color) -> void:
		var a := TAU * k / 6.0
		st.set_color(c)
		st.set_normal(Vector3(cos(a), 0.15, sin(a)).normalized())
		st.add_vertex(Vector3(cos(a) * r, y, sin(a) * r))
	var wood := Color(0, 0, 0)
	for b in [[0.17, -0.02, 0.17, 0.025, wood, wood], [0.105, 0.025, 0.125, 0.17, Color(1, 0, 0), Color(1, 0.5, 0)], [0.125, 0.17, 0.098, 0.31, Color(1, 0.5, 0), Color(1, 1, 0)], [0.106, 0.31, 0.106, 0.325, wood, wood]]:
		for k in 6:
			for p in [[0, k], [1, k], [1, k + 1], [0, k], [1, k + 1], [0, k + 1]]:
				ring.call(b[2] if p[0] else b[0], b[3] if p[0] else b[1], p[1], b[5] if p[0] else b[4])
	for k in 6:
		for p in [[0.0, k], [0.17, k + 1], [0.17, k]]:
			ring.call(p[0], 0.025, p[1], wood)
	return st.commit()


func lanterns() -> void:
	step = "lanternes"
	var level: float = atlas.WATER
	var source := here([END.x + 0.9, 0, END.z])
	source.y = level
	var homes: Array[Vector3] = []
	for i in 900:
		if homes.size() >= COUNT:
			break
		var a := rng.randf_range(-1.25, 1.25)
		var r := rng.randf_range(3.0, 34.0)
		var p := source + Vector3(cos(a) * r, 0.0, sin(a) * r)
		if atlas.height(p.x, p.z) < level - 0.25 and homes.all(func(q): return q.distance_to(p) > 1.9):
			homes.append(p)
	if homes.is_empty():
		acts.clear()
		return
	homes.sort_custom(func(p, q): return p.distance_to(source) > q.distance_to(source))
	fleet = skins.own("flottante")
	fleet.set_shader_parameter("source", source)
	var mesh := lantern()
	mesh.surface_set_material(0, fleet)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = homes.size()
	var box := AABB(source, Vector3.ZERO)
	for i in homes.size():
		mm.set_instance_transform(i, Transform3D(Basis(), homes[i]))
		mm.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), float(i) / homes.size(), rng.randf()))
		box = box.expand(homes[i])
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.custom_aabb = box.grow(3.0)
	n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.visibility_range_end = 320.0
	host.add_child(n)
	out = the_game() == null or kept().has("lanternes")
	since = 400.0 if out else -100.0


func put_down(game) -> void:
	if fleet == null or since >= 0.0 and since < 25.0:
		return
	since = 0.0
	game.sfx("step_water", acts[0].at, 2.0)
	if not out:
		game.notify("Elle s’éloigne. Une autre suit, que personne n’a posée.")
	out = true
	var tree: SceneTree = world.get_tree()
	for i in 5:
		await tree.create_timer(1.7).timeout
		say("step_water", acts[0].at + Vector3(2.0 + i, -1.0, rng.randf_range(-3, 3)), -5.0 - i)
	await tree.create_timer(6.0).timeout
	say("bird_nightjar" if world.light.night > 0.5 else "frog", acts[0].at + Vector3(14, 0, 6), 0.0)
	gift("lanternes", "Les lanternes des Pontons reviendront chaque nuit")


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if fleet == null:
		return
	if out:
		since += delta
	fleet.set_shader_parameter("since", since)
	fleet.set_shader_parameter("night", world.light.night)
