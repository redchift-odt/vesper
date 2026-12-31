extends Node3D
## The great map of Les Friches: relief, old city, places, vegetation, water, sky and light.
## The gameplay script (friches.gd) owns an instance of this node. stream.gd keeps whatever is
## around the eye ready; sites.gd builds the places; the old city stands as it always did.

## Sent after a jump (start, fast travel), once the surroundings of the point are there.
signal ready_at(point: Vector3)

const Pix := preload("res://friches/pix.gd")
const COURT := Vector2(-80, -40)
var ZONES := [
	{"key": "camp", "name": "Le Campement", "center": Vector2(0, 128), "radius": 16.0},
	{"key": "plaza", "name": "La Grand-Place", "center": Vector2(0, 40), "radius": 26.0},
	{"key": "lake", "name": "Le Bassin noyé", "center": Vector2(96, -6), "radius": 34.0},
	{"key": "viaduct", "name": "Le Viaduc", "center": Vector2(0, -84), "radius": 24.0},
	{"key": "court", "name": "La Cour des Tours", "center": COURT, "radius": 17.0},
]
const VILLAGE := "refuge"
const SIGHT := 3000.0          # the far plane every camera needs here
const TOWN_REACH := 620.0      # from the plaza; beyond, only the tall houses stay

var atlas = preload("res://friches/atlas.gd").new()
var terrain = preload("res://friches/terrain.gd").new()
var batch = preload("res://friches/batch.gd").new()
var flora = preload("res://friches/flora.gd").new()
var ruins = preload("res://friches/ruins.gd").new()
var camp = preload("res://friches/camp.gd").new()
var explore = preload("res://friches/explore.gd").new()
var fx = preload("res://friches/life.gd").new()
var light = preload("res://friches/light.gd").new()
var sites = preload("res://friches/sites.gd").new()
var stream = preload("res://friches/stream.gd").new()
var nav = preload("res://friches/nav.gd").new()
var spans = preload("res://friches/spans.gd").new()
var remains = preload("res://friches/remains.gd").new()
var hamlets                            # ruins along the roads (plus/hameaux/bords.gd), when plus.gd lists them
var textures := {}
var body: RID
var env := Environment.new()
var sun := DirectionalLight3D.new()
var quality := 2
var materials := {}
var town: Node3D               # the old city, hidden from afar
var skyline: Node3D            # its tall houses, always there
var glass: Camera3D            # looks at the sky for the water
## Where the player stands to use each service (the village once it exists, the camp before).
var camp_points := {}
## The old camp's own points, kept once the village took its services over: it stays an outpost.
var porte_points := {}
## Grapple points around the player: roof edges, tanks, masts, lamp posts, parapets, tree crowns.
var anchors: Array[Vector3] = []
## Gathering nodes {kind, item, at, ready}; harvest(i) / regrow(i) toggle them.
var gather_nodes: Array = []
## Lore fragments {id, at, title, text} and lookouts {at, name}.
var relics: Array = []
var vistas: Array = []
var climb_walls: Array = []
var climb_trunks: Array = []
var grounds: Array = []        # the shader of the ground: light, full
var climb_grid := {}           # Vector2i (16 m cells) -> indices into climb_walls
const CLIMB_CELL := 16.0


func texture(path: String) -> Texture2D:
	# Raw files, like the rest of Vesper: works from a fresh clone without an import step.
	if not textures.has(path):
		textures[path] = Pix.texture(path)
	return textures[path]


func surface(name: String) -> Array:
	return [
		texture("res://surfaces/%s_Diffuse.jpg" % name),
		texture("res://surfaces/%s_nor_gl.jpg" % name),
	]


func shader(name: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://friches/%s.gdshader" % name)
	return m


## Static collision box registered directly on the physics server.
func solid(center: Vector3, basis: Basis, size: Vector3) -> void:
	var shape := PhysicsServer3D.box_shape_create()
	PhysicsServer3D.shape_set_data(shape, size.abs() * 0.5)
	PhysicsServer3D.body_add_shape(body, shape, Transform3D(basis.orthonormalized(), center))


# ---------------------------------------------------------------- construction

func build(level: int) -> void:
	quality = level
	Pix.most = 1024 if level == 0 else 0
	var clock := Time.get_ticks_msec()
	body = PhysicsServer3D.body_create()
	PhysicsServer3D.body_set_mode(body, PhysicsServer3D.BODY_MODE_STATIC)
	PhysicsServer3D.body_set_space(body, get_world_3d().space)
	PhysicsServer3D.body_set_collision_layer(body, 1)
	atlas.open()
	terrain.atlas = atlas
	terrain.generate()
	terrain.build_body(self)
	edges()
	nav.setup(terrain)
	stream.setup(self)
	town = Node3D.new()
	town.name = "Town"
	add_child(town)
	define_batches()
	flora.setup(self)
	var from := get_child_count()
	ruins.setup(self)
	camp.setup(self)
	ruins.build()
	camp.build(quality)
	enclose(from)
	sites.setup(self)
	spans.build(self)
	remains.plan(self)
	if "hameaux" in load("res://friches/plus.gd").LIST:
		hamlets = load("res://friches/plus/hameaux/bords.gd").new()
		hamlets.plan(self)
	var extras: Array = [remains, hamlets] if hamlets else [remains]
	flora.mark_footprints(ruins.footprints)
	flora.mark_places(atlas.plan.places, sites.list + extras)
	flora.scatter(quality, town)
	remains.build()
	if hamlets:
		hamlets.build()
	batch.flush(town)
	water()
	from = get_child_count()
	explore.setup(self)
	explore.build(quality)
	if hamlets:
		hamlets.finish()
	enclose(from)
	survey()
	light.setup(self)
	pave(quality)
	hang_glass()
	fx.setup(self)
	fx.build(quality)
	anchors.append_array(ruins.anchors)
	anchors.append_array(flora.anchors)
	anchors.append_array(remains.anchors)
	if hamlets:
		anchors.append_array(hamlets.anchors)
	stream.keep(anchors, flora.trees, flora.flower_spots)
	flora.planted.clear()
	flora.anchors.clear()
	add_climbs(ruins.climb_walls, ruins.climb_trunks)
	raise_skyline()
	porte_points = camp_points.duplicate()
	print("world: %d ms" % (Time.get_ticks_msec() - clock))
	# The place where the hunter wakes up is there before the curtain rises.
	sites.build_now(VILLAGE)


## Whatever joined the world since child number `from` belongs to the old city.
func enclose(from: int) -> void:
	for child in get_children().slice(from):
		child.reparent(town, false)


## The tall houses can be seen from every hill: they stay when the rest of the city is put away.
func raise_skyline() -> void:
	skyline = Node3D.new()
	skyline.name = "Skyline"
	add_child(skyline)
	for node in ruins.root.get_children():
		if node is MeshInstance3D and node.visibility_range_end == 0.0 and node.mesh:
			var size: Vector3 = (node.transform * node.mesh.get_aabb()).size
			if size.y > 9.0:
				node.reparent(skyline, false)


## Invisible walls where the map ends.
func edges() -> void:
	var limit: float = terrain.HALF - 10.0
	for side in [-1.0, 1.0]:
		solid(Vector3(side * (limit + 4.0), 100, 0), Basis(), Vector3(8, 500, limit * 2.0 + 16.0))
		solid(Vector3(0, 100, side * (limit + 4.0)), Basis(), Vector3(limit * 2.0 + 16.0, 500, 8))


func define_batches() -> void:
	var concrete := shader("concrete")
	var plaster := surface("rough_plaster_03")
	concrete.set_shader_parameter("ivy", texture("res://friches/tex/ivy_wall.png"))
	concrete.set_shader_parameter("plaster", plaster[0])
	concrete.set_shader_parameter("plaster_n", plaster[1])
	concrete.set_shader_parameter("water_level", terrain.WATER)
	var rubble := concrete.duplicate()
	rubble.set_shader_parameter("mossiness", 1.5)
	rubble.set_shader_parameter("ivy_amount", 0.0)
	rubble.set_shader_parameter("bevel", 0.09)
	var car := concrete.duplicate()
	car.set_shader_parameter("mossiness", 0.7)
	car.set_shader_parameter("ivy_amount", 0.0)
	car.set_shader_parameter("base_tint", Color(0.42, 0.3, 0.22))
	var painted := concrete.duplicate()
	painted.set_shader_parameter("mossiness", 0.25)
	painted.set_shader_parameter("ivy_amount", 0.0)
	painted.set_shader_parameter("bevel", 0.02)
	var metal := shader("metal")
	var frame_mat := StandardMaterial3D.new()
	frame_mat.albedo_color = Color(0.16, 0.17, 0.16)
	frame_mat.roughness = 0.55
	frame_mat.metallic = 0.5
	var wood := StandardMaterial3D.new()
	wood.albedo_texture = texture("res://surfaces/wood_table_001_Diffuse.jpg")
	wood.albedo_color = Color(0.72, 0.62, 0.5)
	wood.roughness = 0.85
	wood.uv1_triplanar = true
	wood.uv1_world_triplanar = true
	wood.uv1_scale = Vector3(0.6, 0.6, 0.6)
	var rope := StandardMaterial3D.new()
	rope.albedo_color = Color(0.42, 0.36, 0.26)
	rope.roughness = 0.95
	materials.concrete = concrete
	materials.metal = metal
	materials.wood = wood
	materials.rope = rope
	var cube := BoxMesh.new()
	var prism := PrismMesh.new()
	prism.left_to_right = 0.0
	var pipe := CylinderMesh.new()
	pipe.top_radius = 0.5
	pipe.bottom_radius = 0.5
	pipe.height = 1.0
	pipe.radial_segments = 10
	pipe.rings = 1
	batch.define("concrete", cube, concrete, {"custom": true, "chunk": 64.0})
	batch.define("rubble", cube, rubble, {"custom": true, "chunk": 64.0})
	batch.define("car", cube, car, {"custom": true})
	batch.define("painted", cube, painted, {"custom": true, "range": 160.0, "shadow": false})
	batch.define("rust", cube, metal, {"custom": true, "chunk": 64.0, "range": 240.0})
	batch.define("pipe", pipe, metal, {"custom": true, "range": 240.0})
	batch.define("tank", pipe, metal, {"custom": true})
	batch.define("frame", cube, frame_mat, {"chunk": 48.0, "range": 220.0, "shadow": false})
	batch.define("glass", cube, shader("glass"), {"chunk": 48.0, "range": 260.0, "shadow": false})
	batch.define("shard", prism, materials.get("glass_mat", shader("glass")), {"chunk": 48.0, "range": 120.0, "shadow": false})
	batch.define("wood", cube, wood, {"range": 200.0})
	batch.define("rope", cube, rope, {"range": 120.0, "shadow": false})


## One level for the sea, the river, the canal and the marsh. Tiles without water are left out, so
## the picture is only copied for the reflections when there is water to look at.
func water() -> void:
	var m := shader("water")
	materials.water = m
	terrain.share(m)
	var root := Node3D.new()
	root.name = "Water"
	add_child(root)
	var tile := 128
	var half: int = terrain.HALF
	var sheet := PlaneMesh.new()
	sheet.size = Vector2(tile, tile)
	for z in range(-half, half, tile):
		for x in range(-half, half, tile):
			if terrain.span(x, z, x + tile - 1, z + tile - 1).x + 3.0 < terrain.WATER:
				pool(root, sheet, m, Vector2(x + tile * 0.5, z + tile * 0.5))
	# The open sea beyond the map.
	var reach := 2400
	var wide := PlaneMesh.new()
	wide.size = Vector2(half * 2 + reach * 2, reach)
	var tall := PlaneMesh.new()
	tall.size = Vector2(reach, half * 2)
	for side in [-1.0, 1.0]:
		pool(root, wide, m, Vector2(0, side * (half + reach * 0.5)))
		pool(root, tall, m, Vector2(side * (half + reach * 0.5), 0))
	var probe := ReflectionProbe.new()
	probe.size = Vector3(130, 40, 130)
	probe.position = Vector3(terrain.LAKE.x, terrain.WATER + 6.0, terrain.LAKE.y)
	probe.origin_offset = Vector3(0, -4.0, 0)
	probe.box_projection = true
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	probe.max_distance = 260
	probe.intensity = 1.0
	town.add_child(probe)
	var mist := FogVolume.new()
	mist.size = Vector3(110, 6, 110)
	mist.shape = RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID
	mist.position = Vector3(terrain.LAKE.x, terrain.WATER + 1.0, terrain.LAKE.y)
	var fm := FogMaterial.new()
	fm.density = 0.008
	fm.albedo = Color(0.9, 0.95, 0.95)
	fm.height_falloff = 0.6
	fm.edge_fade = 0.8
	mist.material = fm
	town.add_child(mist)


## The sky that the water mirrors: the camera turned upside down, in an empty world with the same sky.
func hang_glass() -> void:
	var view := SubViewport.new()
	view.size = Vector2i(480, 270)
	view.own_world_3d = true
	view.use_hdr_2d = true
	view.positional_shadow_atlas_size = 0
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var sky := Sky.new()
	sky.sky_material = light.env.sky.sky_material
	sky.radiance_size = Sky.RADIANCE_SIZE_32
	sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	var air := Environment.new()
	air.background_mode = Environment.BG_SKY
	air.sky = sky
	air.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	air.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	air.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	glass = Camera3D.new()
	glass.fov = 110.0
	glass.environment = air
	view.add_child(glass)
	add_child(view)
	glass.current = true
	materials.water.set_shader_parameter("glass", view.get_texture())
	var tall := tan(deg_to_rad(glass.fov * 0.5))
	materials.water.set_shader_parameter("glass_size", Vector2(tall * 480.0 / 270.0, tall))


func turn_glass(camera: Camera3D) -> void:
	var b := camera.global_basis.orthonormalized()
	glass.global_basis = Basis.looking_at(Vector3(-b.z.x, b.z.y, -b.z.z), Vector3(-b.y.x, b.y.y, -b.y.z))
	glass.environment.background_energy_multiplier = light.env.background_energy_multiplier
	materials.water.set_shader_parameter("glass_view", glass.global_basis.transposed())


func pool(root: Node3D, mesh: Mesh, m: Material, at: Vector2) -> void:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = m
	node.position = Vector3(at.x, terrain.WATER, at.y)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	root.add_child(node)


## Level of the water at a point: the sea, river and marsh, or a basin brought by a place
## (`pools`: [{center, radius, level}], world coordinates); -INF where there is none.
func water_at(x: float, z: float) -> float:
	var top := -INF
	for s in sites.list:
		if Vector2(x, z).distance_to(s.place.at) > float(s.place.radius) * 1.6 + 40.0:
			continue
		var pools = s.get("pools")
		if pools is Array:
			for basin: Dictionary in pools:
				if Vector2(x - basin.center.x, z - basin.center.z).length() < basin.radius:
					top = maxf(top, basin.level)
	if top == -INF and terrain.height(x, z) < terrain.WATER:
		top = terrain.WATER
	return top


# ---------------------------------------------------------------- ways

## Hand the buildings and trunks to the navigation; it works the map out on another thread.
func survey() -> void:
	for r: Rect2 in ruins.footprints:
		nav.rects.append(r.grow(1.8))
	for s in sites.list + ([remains, hamlets] if hamlets else [remains]):
		for r: Rect2 in s.footprints:
			nav.rects.append(r.grow(1.8))
	for t: Vector3 in flora.trees:
		nav.discs.append([t.x, t.y, t.z])
	for t: Vector3 in flora.woods():
		nav.discs.append([t.x, t.y, t.z])
	nav.discs.append([terrain.CAMP.x, terrain.CAMP.y, 30.0])
	# No beast walks among the houses of the village.
	var home: Dictionary = atlas.places[VILLAGE]
	nav.discs.append([home.at.x, home.at.y, float(home.radius) + 8.0])
	nav.start()


func walkable(p: Vector3) -> bool:
	return nav.walkable(p)


func route(a: Vector3, b: Vector3) -> PackedVector3Array:
	return nav.route(a, b)


# ---------------------------------------------------------------- places

## A place has just been built (sites.gd): its finds and holds join those of the city. The game
## knows them by their rank in the lists, so they are only ever added at the end.
func site_ready(site) -> void:
	add_climbs(site.climb_walls, site.climb_trunks)
	for g in site.gather:
		add_gather(g)
	relics.append_array(site.relics)
	vistas.append_array(site.vistas)
	if site.key == VILLAGE:
		porte_points = camp_points.duplicate()
		for key in site.spots:
			camp_points[key] = site.spots[key]
	# Trees set by the place joined flora's lists while it was being built.
	var points: Array[Vector3] = []
	points.append_array(site.anchors)
	points.append_array(flora.anchors)
	stream.keep(points, flora.planted)
	for t: Vector3 in flora.planted:
		nav.close(t.x, t.y, t.z)
	flora.planted.clear()
	flora.anchors.clear()
	flora.stain()
	stream.wilds.raise_standing()


## g: {kind, item, at} and, when the place brings its own model, node.
func add_gather(g: Dictionary) -> void:
	var node = g.get("node")
	if node == null and explore.KINDS.has(g.kind):
		var yaw := fposmod(g.at.x * 7.3 + g.at.z * 3.1, TAU)
		node = explore.instances(explore.KINDS[g.kind].model, [Transform3D(Basis(Vector3.UP, yaw), g.at)], g.kind in ["honey", "copper", "crystal"], 65.0)[0]
	elif node == null:
		node = Node3D.new()
		add_child(node)
	# Same rank in both lists: explore.gd hides the model of the one that was picked.
	while explore.slots.size() < gather_nodes.size():
		explore.slots.append(Node3D.new())
	explore.slots.append(node)
	gather_nodes.append({"kind": g.kind, "item": g.get("item", explore.KINDS.get(g.kind, {}).get("item", g.kind)), "at": g.at, "ready": true})


## Get a point ready before the player is moved there (start, fast travel): await world.prepare(p).
func prepare(point: Vector3) -> void:
	stream.follow(point, true)
	for s in sites.list:
		if not s.built and sites.gap(s, point) < 160.0:
			s.quick = true
	while sites.busy:
		await get_tree().process_frame
	for s in sites.list:
		if not s.built and sites.gap(s, point) < 160.0:
			sites.build_now(s.key)
	ready_at.emit(point)


# ---------------------------------------------------------------- every frame

func apply_quality(level: int) -> void:
	light.apply_quality(level)
	pave(level)


## The ground covers half of the screen: the fast setting reads it with a lighter version of the same shader.
func pave(level: int) -> void:
	if grounds.is_empty():
		var full: Shader = materials.ground.shader
		var lite := Shader.new()
		lite.code = full.code.replace("\nrender_mode", "\n#define LITE\nrender_mode")
		grounds = [lite, full]
	materials.ground.shader = grounds[mini(level, 1)]


## Called every frame by the game: whatever follows the camera, places, light, wildlife, camp fire.
func update_fx(camera: Camera3D, delta: float) -> void:
	if camera == null:
		return
	if camera.far < SIGHT:
		camera.far = SIGHT
	var eye := camera.global_position
	stream.update(camera, delta)
	sites.update(camera, delta)
	light.update(camera, delta)
	# What mirrors the sky undoes the gain the engine puts on it (twice at night), or the pools glow.
	for key in ["water", "ground"]:
		materials[key].set_shader_parameter("sky_gain", light.env.ambient_light_energy)
	turn_glass(camera)
	fx.update(camera, delta)
	var near := Vector2(eye.x, eye.z).length() < TOWN_REACH
	if town.visible != near:
		town.visible = near
	if near:
		camp.update(delta)
	# The hunter and the monsters push the grass; ferns and roof grass follow along.
	var grass: ShaderMaterial = flora.materials.grass
	var pusher = grass.get_shader_parameter("pusher")
	var beast = grass.get_shader_parameter("beast")
	for key in ["fern", "roof_grass", "reed"]:
		var m: ShaderMaterial = flora.materials[key]
		m.set_shader_parameter("pusher", pusher)
		m.set_shader_parameter("beast", beast)
	for m: ShaderMaterial in flora.followers:
		m.set_shader_parameter("pusher", pusher)
		m.set_shader_parameter("beast", beast)


func _exit_tree() -> void:
	stream.wilds.close()


# ---------------------------------------------------------------- climbing

func add_climbs(walls: Array, stems: Array) -> void:
	climb_trunks.append_array(stems)
	for w: Dictionary in walls:
		var i := climb_walls.size()
		climb_walls.append(w)
		var c: Vector3 = w.center
		var r: float = maxf(w.half_w, 1.0) + 1.0
		for cx in range(floori((c.x - r) / CLIMB_CELL), floori((c.x + r) / CLIMB_CELL) + 1):
			for cz in range(floori((c.z - r) / CLIMB_CELL), floori((c.z + r) / CLIMB_CELL) + 1):
				climb_grid.get_or_add(Vector2i(cx, cz), []).append(i)


## True when p touches an ivy-covered wall (or the ivy of the great tree, or the camp
## ladder) whose surface faces along `normal` (the wall normal seen by the player).
func climbable(p: Vector3, normal: Vector3) -> bool:
	var key := Vector2i(floori(p.x / CLIMB_CELL), floori(p.z / CLIMB_CELL))
	for i in climb_grid.get(key, []):
		var w: Dictionary = climb_walls[i]
		var n: Vector3 = w.normal
		if normal.dot(n) < 0.5:
			continue
		var d: Vector3 = p - w.center
		var depth := d.dot(n)
		if depth < -0.6 or depth > 1.2:
			continue
		if absf(d.dot(w.side)) > w.half_w or absf(d.y) > w.half_h + 0.4:
			continue
		return true
	for t in climb_trunks:
		var base: Vector3 = t.base
		if p.y < base.y - 0.5 or p.y > base.y + t.height:
			continue
		var radial := Vector2(p.x - base.x, p.z - base.z)
		var r := radial.length()
		if r < t.radius - 0.8 or r > t.radius + 1.2:
			continue
		if Vector2(normal.x, normal.z).dot(radial / maxf(r, 0.001)) > 0.3:
			return true
	return false


func harvest(i: int) -> void:
	explore.harvest(i)


func regrow(i: int) -> void:
	explore.regrow(i)
