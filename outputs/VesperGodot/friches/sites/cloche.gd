extends "res://friches/sites/works/place.gd"
## La Grande Cloche: the bell that called the whole country home, on its side in the tall grass, facing the
## sea. Brambles hold its breach until the Couronne-Ronce is chased. Inside, a nave of bronze, a mirror of
## water, the scaffold of the last founders, and the clapper they hoisted without daring to let go: the
## hunter releases the brake, the bell rings, and every quarter answers (vespers.gd).
## Models: outputs/Blender/friches/works_bell.py.

const BRONZE := {"moss": 0.86, "rust": -99.0}
const EARTH := {"moss": 2.8}
const WATER := 3.2                 # height of the mirror above the grass
const HOIST := 8.6                 # degrees between the ball at rest and the ball held by the rope
const SLIT_POWER := 0.34

enum {HELD, FALLING, SWINGING, HOISTING}

var clapper: Node3D
var limb: AnimatableBody3D
var ropes: Array[MeshInstance3D] = []
var spray: GPUParticles3D
var pin := Vector3.ZERO
var axis := Vector3.RIGHT          # from the head towards the mouth
var up := Vector3.UP
var side := Vector3.FORWARD
var rest := 27.0
var collar := Vector3.ZERO
var ball := Vector3.ZERO
var block := Vector3.ZERO
var state := HELD
var since := 0.0
var clicks := 0
var player_game                    # friches.gd, once the brake has been touched

var living: Node3D                 # brambles that close the breach
var dry: Node3D                    # the same, let go
var gate: RID
var opened := true
var wait := 0.0

var slits: Array = []              # {p, n, w} in the world
var shafts: MultiMeshInstance3D
var shaft_mat: ShaderMaterial
var lit := Vector3.ZERO
var turn := 0
var petals: Mesh
var clear: Shader
var warm := ShaderMaterial.new()    # holds `clear` from the start: reading a shader takes 7 ms, better while the game loads


func base() -> Transform3D:
	return Transform3D(Basis(), at(0, 0))


## Point of the nave: metres from the mouth, height above the grass, metres to the north.
func nave(l: float, y: float, q: float) -> Vector3:
	var psi := deg_to_rad(14.0)
	return base() * Vector3(13.4 - cos(psi) * l - sin(psi) * q, y, 0.66 + sin(psi) * l - cos(psi) * q)


## What costs a shader or a mesh is made while the game loads.
func begin(owner, data: Dictionary) -> void:
	super(owner, data)
	petals = wild_rose()
	# The water of the bell has no duckweed, and a roof over it instead of the sky.
	clear = Shader.new()
	clear.code = load("res://friches/water.gdshader").code.replace("smoothstep(0.66, 0.76, raft)", "0.0").replace("float open = (1.0 - hit) * (1.0 - shut);", "float open = (1.0 - hit) * (1.0 - shut) * 0.22;")
	warm.shader = clear
	shaft_mat = ShaderMaterial.new()
	shaft_mat.shader = load("res://friches/sites/works/shaft.gdshader")
	spray = GPUParticles3D.new()
	var how := ParticleProcessMaterial.new()
	how.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	how.emission_ring_axis = Vector3.UP
	how.emission_ring_radius = 1.9
	how.emission_ring_inner_radius = 1.1
	how.emission_ring_height = 0.1
	how.direction = Vector3.UP
	how.spread = 32.0
	how.initial_velocity_min = 3.0
	how.initial_velocity_max = 8.5
	how.gravity = Vector3(0, -9.8, 0)
	how.scale_min = 0.5
	how.scale_max = 1.6
	var drop := QuadMesh.new()
	drop.size = Vector2(0.10, 0.16)
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_PER_VERTEX
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.albedo_color = Color(0.86, 0.95, 0.94, 0.55)
	look.albedo_texture = drop_picture()
	look.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	look.cull_mode = BaseMaterial3D.CULL_DISABLED
	drop.material = look
	spray.process_material = how
	spray.draw_pass_1 = drop
	spray.amount = 420
	spray.lifetime = 1.7
	spray.explosiveness = 0.92
	spray.one_shot = true
	spray.emitting = false
	spray.visibility_aabb = AABB(Vector3(-9, -3, -9), Vector3(18, 12, 18))
	host.add_child(spray)


static func drop_picture() -> Texture2D:
	var g := Gradient.new()
	g.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0.7), Color(1, 1, 1, 0)])
	g.offsets = PackedFloat32Array([0.0, 0.55, 1.0])
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(0.5, 0.0)
	t.width = 32
	t.height = 32
	return t


## Dog rose, five notched petals round a yellow heart; the light goes through it.
static func wild_rose() -> Mesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rim := [[-0.42, 0.62, 0.10], [-0.30, 0.95, 0.20], [0.0, 0.88, 0.13], [0.30, 0.95, 0.20], [0.42, 0.62, 0.10]]
	for k in 5:
		var a := k * TAU / 5.0
		var t := Basis(Vector3.BACK, a) * Basis(Vector3.RIGHT, 0.10 * (k % 2))
		var heart := t * Vector3(0, 0.06, 0.02)
		for i in 4:
			var p: Array = rim[i]
			var q: Array = rim[i + 1]
			for v in [[heart, Color(0.98, 0.93, 0.80)], [t * Vector3(q[0], q[1], q[2]), Color(0.93, 0.56, 0.62)], [t * Vector3(p[0], p[1], p[2]), Color(0.95, 0.62, 0.67)]]:
				st.set_color(v[1])
				st.set_normal(t * Vector3(v[0].x * 0.3, 0.2, 1.0).normalized())
				st.add_vertex(v[0] * 0.125)
	for k in 6:
		var a := k * TAU / 6.0
		for v in [Vector3(0, 0, 0.07), Vector3(cos(a), sin(a), 0.22) * 0.20, Vector3(cos(a + TAU / 6.0), sin(a + TAU / 6.0), 0.22) * 0.20]:
			st.set_color(Color(0.80, 0.56, 0.12))
			st.set_normal(Vector3.BACK)
			st.add_vertex(v * 0.125 + Vector3(0, 0, 0.012))
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.roughness = 0.75
	m.backlight_enabled = true
	m.backlight = Color(0.55, 0.32, 0.33)
	st.set_material(m)
	return st.commit()


func plan() -> void:
	for l in [1.5, 7.0, 12.5, 18.0, 23.5]:
		var c := nave(l, 0, 0)
		var w := 7.5 if l < 20.0 else 6.0
		footprints.append(Rect2(c.x - 2.9, c.z - w, 5.8, w * 2.0))
	var o: Vector2 = place.at
	for t in 9:
		var p := furrow(t / 8.0)
		clearings.append([Vector3(o.x + p.x, o.y + p.y, 8.5), 0.85])
	clearings.append([Vector3(o.x + 22, o.y - 3, 13), 0.6])
	# The village must see it: a glade without tall trees, flowers and all, runs up to its last walls.
	for ray in [[Vector2(-4.0, -48.0), Vector2(-92.0, -345.0)], [Vector2(-4.0, -48.0), Vector2(-124.0, -232.0)], [Vector2(-46.0, -30.0), Vector2(-128.0, -205.0)]]:
		for i in 14:
			var g: Vector2 = ray[0].lerp(ray[1], i / 13.0)
			clearings.append([Vector3(o.x + g.x, o.y + g.y, 23.0), 0.42])


## Middle of the trail it left, from the breach (0) to the path (1); works_bell.py has the same curve.
func furrow(t: float) -> Vector2:
	return Vector2(-4.2, -14.0) * (1.0 - t) * (1.0 - t) + Vector2(-10.5, -40.0) * 2.0 * t * (1.0 - t) + Vector2(0.5, -63.0) * t * t


func far(node: Node3D) -> void:
	outline(node, "cloche_loin", base(), BRONZE)


func build() -> void:
	var f := base()
	var bell: Resource = await piece("cloche", f, {"moss": 0.86, "rust": f.origin.y + WATER})
	await piece("cloche_terre", f, EARTH)
	var window: Resource = await piece("cloche_rosace", f, {"moss": 0.4})
	await roses(window, f)
	await hang(bell, f)
	await breath()
	await mirror(bell, f)

	# Brambles of the breach, alive or let go, with their own leaves.
	opened = is_open()
	var ground := host
	dry = Node3D.new()
	dry.visible = opened
	ground.add_child(dry)
	host = dry
	await piece("cloche_seches", f, {"moss": 0.2, "marks": false, "plants": false})
	host = ground
	if not opened:
		living = Node3D.new()
		ground.add_child(living)
		await green()
		host = living
		var m: Resource = await piece("cloche_ronces", f, {"moss": 0.3, "solid": false})
		await green()
		host = ground
		close(m, f)

	# The founders' corner, as they left it.
	var bench := spot_of(bell, f, "bench")
	thing("lanterne", Transform3D(Basis(), bench), Vector3(-0.78, 0.84, 0.18), 20.0, 0.0, 60.0)
	thing("tonneau", Transform3D(Basis(), nave(24.9, 3.95, 1.9)), Vector3.ZERO, 40.0, 0.85)
	thing("caisse_a", Transform3D(Basis(), nave(23.6, 3.72, -2.9)), Vector3.ZERO, 25.0, 0.9)
	thing("caisse_b", Transform3D(Basis(), nave(19.9, 9.4, -2.6)), Vector3.ZERO, 70.0, 0.9)
	thing("seau", Transform3D(Basis(), nave(12.6, 3.62, 4.6)), Vector3.ZERO, 0.0, 0.0, 60.0)
	lamp(bench + Vector3(-0.78, 1.25, 0.18), Color(1.0, 0.66, 0.34), 1.5, 9.0)
	await breath()
	for q in [["roc_b", 26.0, -13.0, 30.0], ["roc_c", 31.0, 8.0, 200.0], ["roc_a", -31.0, 17.0, 90.0], ["roc_d", 15.5, -33.5, 140.0]]:
		thing(q[0], frame_at(q[1], q[2], q[3], -0.15), Vector3.ZERO, 0.0, 0.85)
	await breath()
	for q in [[-47.0, 12.0, 1.15], [-37.0, 34.0, 0.95], [-14.0, 40.0, 1.1], [16.0, 43.0, 0.9], [46.0, 30.0, 1.0]]:
		world.flora.tree(at(q[0], q[1], -0.1), q[2])
	await settle()

	for l in [[5.4, 5.0], [11.2, 3.4], [16.0, 3.2], [21.0, 2.8]]:
		basins.append({"center": nave(l[0], 3.2, 0.0), "radius": l[1], "level": nave(0, 3.2, 0).y})
	var winch := spot_of(bell, f, "winch")
	acts.append({"at": winch, "text": "Faire sonner la Grande Cloche", "do": let_go, "reach": 3.0})
	var palm := nave(15.6, 5.0, 7.2)
	acts.append({"at": nave(17.4, 4.4, 4.6), "text": "Poser la main sur le bronze", "do": func(game) -> void: game.sfx("bell_hum", palm, 2.0), "reach": 1.9})
	relics.append({"id": "cloche", "at": spot_of(bell, f, "relic"), "title": "Carnet des derniers fondeurs",
		"text": "Jour 1 : la fente fait dix-neuf pas. Jour 40 : sept agrafes posées, il en faudrait seize. Jour 61 : plus de bronze. Nous avons hissé le battant quand même, pour voir. Il pend droit. Personne n’a osé lâcher la corde : ce n’était pas à nous de sonner le soir. Le frein est serré, la manivelle graissée. Quand vous rentrerez."})
	vistas.append({"at": spot_of(bell, f, "vista"), "name": "Sur la lèvre de la Grande Cloche"})


# ---------------------------------------------------------------- the clapper

## The clapper is a body of its own: held by the rope, dropped, then swinging in the water.
func hang(bell: Resource, f: Transform3D) -> void:
	var m: Resource = await fetch("cloche_battant")
	var q: Dictionary = m.get_meta("frame")
	pin = f * (q.pin as Vector3)
	axis = -(q.k as Vector3)
	up = q.u
	side = q.n
	rest = q.rest
	collar = m.get_meta("spots").collar
	ball = m.get_meta("spots").ball
	block = spot_of(bell, f, "block")
	clapper = Node3D.new()
	host.add_child(clapper)
	limb = AnimatableBody3D.new()
	limb.sync_to_physics = false
	limb.collision_layer = 1
	limb.collision_mask = 0
	var shaft := CollisionShape3D.new()
	var long := CapsuleShape3D.new()
	long.radius = 0.42
	long.height = 26.0
	shaft.shape = long
	shaft.position = Vector3(0, -13.2, 0)
	var round_ := CollisionShape3D.new()
	var globe := SphereShape3D.new()
	globe.radius = 1.62
	round_.shape = globe
	round_.position = ball
	limb.add_child(shaft)
	limb.add_child(round_)
	clapper.add_child(limb)
	var before := host
	host = clapper
	await breath()
	for c in m.get_meta("cells"):
		show_cell(c, Transform3D(), {"moss": 0.25, "rust": 0.55})
		await breath()
	host = before
	var strand := CylinderMesh.new()
	strand.top_radius = 0.045
	strand.bottom_radius = 0.045
	strand.height = 1.0
	strand.radial_segments = 6
	strand.rings = 0
	var hemp := StandardMaterial3D.new()
	hemp.albedo_color = Color(0.30, 0.235, 0.15)
	hemp.roughness = 0.95
	strand.material = hemp
	for i in 4:
		var r := MeshInstance3D.new()
		r.mesh = strand
		r.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		host.add_child(r)
		ropes.append(r)
	spray.position = Vector3(0, 0, 0)
	pose(HOIST, 0.0)
	await breath()


## lift: degrees above the bronze; sway: degrees round the axis of the bell.
func pose(lift: float, sway: float) -> void:
	var t := deg_to_rad(rest - lift)
	var s := deg_to_rad(sway)
	var out := -up * cos(s) + side * sin(s)
	var down := (axis * cos(t) + out * sin(t)).normalized()
	var x := side.cross(down).normalized()
	clapper.transform = Transform3D(Basis(x, -down, x.cross(-down)), pin)
	var hook := clapper.transform * collar
	for i in ropes.size():
		var a := block + side * (0.16 if i % 2 else -0.16) + axis * (0.10 if i < 2 else -0.10)
		var b := hook + side * (0.12 if i % 2 else -0.12)
		var d := b - a
		var y := d.normalized()
		var z := y.cross(Vector3.RIGHT).normalized()
		ropes[i].transform = Transform3D(Basis(y.cross(z), d, z), (a + b) * 0.5)


## The hunter's gesture: release the brake; once the bell has rung, the same hand winds the rope back first.
func let_go(game) -> void:
	player_game = game
	if state == HELD:
		state = FALLING
		since = 0.0
		game.sfx("grapple_hit", spray.global_position + Vector3.UP * 3.0, 2.0)
	elif state == SWINGING and since > 9.0:
		state = HOISTING
		since = 0.0
		clicks = 0


func swing(delta: float) -> void:
	since += delta
	match state:
		FALLING:
			var fallen := HOIST * minf(1.0, pow(since / 1.05, 2.0))
			pose(HOIST - fallen, 0.0)
			if since >= 1.05:
				state = SWINGING
				since = 0.0
				struck()
		SWINGING:
			if since < 40.0:
				# It bounces twice on the bronze, then goes to and fro in the water like any pendulum.
				var hop := absf(sin(since * 5.2)) * 1.5 * exp(-since * 2.6)
				pose(hop, 11.0 * exp(-since / 11.0) * sin(since * TAU / 6.4))
		HOISTING:
			var h := smoothstep(0.0, 4.2, since)
			pose(HOIST * h, 0.0)
			if int(since / 0.33) > clicks and player_game:
				clicks = int(since / 0.33)
				player_game.sfx("grapple_hit", ropes[0].global_position, -8.0)
			if since >= 4.4:
				state = FALLING
				since = 0.0


func struck() -> void:
	spray.position = Vector3(clapper.transform * ball) * Vector3(1, 0, 1) + Vector3.UP * (nave(0, 3.2, 0).y)
	spray.restart()
	spray.emitting = true
	if player_game:
		player_game.vespers(clapper.transform * ball)
		player_game.sfx("splash", spray.position, 6.0)


# ---------------------------------------------------------------- water, roses

func mirror(bell: Resource, f: Transform3D) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var spots_: Dictionary = bell.get_meta("spots")
	var n := 0
	while spots_.has("water_a%02d" % n):
		for w in ["a", "b"]:
			st.set_normal(Vector3.UP)
			st.set_uv(Vector2(n, 0.0 if w == "a" else 1.0))
			st.add_vertex(f * (spots_["water_%s%02d" % [w, n]] as Vector3))
		if n > 0:
			var i := n * 2
			for k in [i - 2, i - 1, i, i, i - 1, i + 1]:
				st.add_index(k)
		n += 1
	await breath()
	var pond := pool(Vector3.ZERO, Vector2.ONE, 0.0, {"shallow": Color(0.62, 0.80, 0.68), "deep": Color(0.040, 0.165, 0.140), "choppy": 0.018})
	pond.mesh = st.commit()
	await breath()
	pond.material_override.shader = clear
	await breath()


func roses(window: Resource, f: Transform3D) -> void:
	var all: Array = window.get_meta("roses")
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = petals
	mm.instance_count = all.size()
	for i in all.size():
		var r: Dictionary = all[i]
		var z: Vector3 = (f.basis * r.n).normalized()
		var x := Vector3.UP.cross(z).normalized().rotated(z, rng.randf() * TAU)
		mm.set_instance_transform(i, Transform3D(Basis(x, z.cross(x), z).scaled(Vector3.ONE * float(r.s) * 2.3), f * r.p))
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	node.visibility_range_end = 170.0
	node.visibility_range_end_margin = 20.0
	node.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	host.add_child(node)
	await breath()


# ---------------------------------------------------------------- the breach

## Have the brambles dried? (`cloche` on the world is for the checks: "closed" or "open".)
func is_open() -> bool:
	if world.has_meta("cloche"):
		return world.get_meta("cloche") == "open"
	var game = world.get_parent()
	var p = game.get("progress") if game else null
	return p == null or p.cleared.has("q4")


func close(m: Resource, f: Transform3D) -> void:
	gate = PhysicsServer3D.body_create()
	PhysicsServer3D.body_set_mode(gate, PhysicsServer3D.BODY_MODE_STATIC)
	PhysicsServer3D.body_set_space(gate, world.get_world_3d().space)
	PhysicsServer3D.body_set_collision_layer(gate, 1)
	var before := body
	body = gate
	for faces: PackedVector3Array in m.get_meta("solids"):
		hull(faces, f)
	body = before


func unfold() -> void:
	opened = true
	dry.show()
	if living:
		living.queue_free()
		living = null
	if gate.is_valid():
		PhysicsServer3D.free_rid(gate)
		gate = RID()


# ---------------------------------------------------------------- light through the wounds

func open_slits(bell: Resource, f: Transform3D) -> void:
	for s in bell.get_meta("slits"):
		slits.append({"p": f * s.p, "n": (f.basis * s.n).normalized(), "w": s.w, "len": 0.0, "force": 0.0})
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	quad.material = shaft_mat
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = quad
	mm.instance_count = slits.size()
	shafts = MultiMeshInstance3D.new()
	shafts.multimesh = mm
	shafts.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shafts.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	shafts.custom_aabb = AABB(base().origin + Vector3(-25, 0, -25), Vector3(50, 36, 50))
	shafts.extra_cull_margin = 10.0
	host.add_child(shafts)
	for i in slits.size():
		aim(i)
	lit = world.light.to_sun


## Turns one shaft along the light of the hour, and stops it where it lands.
func aim(i: int) -> void:
	var s: Dictionary = slits[i]
	var to: Vector3 = world.light.to_sun
	var force := smoothstep(0.10, 0.55, to.dot(s.n)) * smoothstep(-0.01, 0.06, to.y)
	var length := 1.0
	if force > 0.0:
		var ray := PhysicsRayQueryParameters3D.create(s.p - to * 1.4, s.p - to * 46.0, 1)
		var hit: Dictionary = host.get_world_3d().direct_space_state.intersect_ray(ray)
		length = (hit.position - s.p).length() if hit else 30.0
		force *= smoothstep(1.5, 5.0, length)
	var y := -to * length
	var x := to.cross(Vector3.UP if absf(to.y) < 0.95 else Vector3.RIGHT).normalized()
	shafts.multimesh.set_instance_transform(i, Transform3D(Basis(x * float(s.w), y, x.cross(to).normalized()), s.p))
	shafts.multimesh.set_instance_custom_data(i, Color(fposmod(i * 0.37, 1.0), force, 0, 0))


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if not clapper:
		return
	if state != HELD:
		swing(delta)
	wait -= delta
	if wait < 0.0:
		wait = 1.0
		if not opened and is_open():
			unfold()
	if not shafts:
		if built:
			open_slits(skins.models["cloche"], base())
		return
	var close_ := near(camera) < 90.0
	shafts.visible = close_ and world.light.night < 0.9
	if not close_:
		return
	# A few shafts a frame follow the sun: nobody sees it move.
	if world.light.to_sun.distance_to(lit) > 0.004 or turn > 0:
		if turn == 0:
			lit = world.light.to_sun
		for k in 4:
			if turn < slits.size():
				aim(turn)
				turn += 1
		if turn >= slits.size():
			turn = 0
	var sun: DirectionalLight3D = world.light.sun
	var c := sun.light_color
	shaft_mat.set_shader_parameter("tint", Vector3(c.r, c.g * 0.88, c.b * 0.66))
	shaft_mat.set_shader_parameter("power", SLIT_POWER * clampf(sun.light_energy / 2.2, 0.0, 1.2) * (1.0 - world.light.cover * 0.85) * (1.0 - world.light.night))
