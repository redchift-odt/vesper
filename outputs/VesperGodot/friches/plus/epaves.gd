extends RefCounted
## Wrecks along the roads: a small saloon, a lorry still loaded, a coach one can walk through, a sidecar.
## Models: models/epaves/ (Blender/friches/works_wrecks.py), matter: plus/epaves/tole.gdshader.
##
##   var wrecks = load("res://friches/plus/epaves.gd").new()
##   wrecks.setup(world)
##   wrecks.place("epave_berline", frame, 3)      # frame on the ground, +z = the way it was going; tint: number or Color
##   wrecks.flush(parent)                          # once, when all are placed: draws them by groups
##
## Heights: put the frame on the ground, 0.03 m lower on a road, up to 0.12 m lower in a ditch (the tyres are flat already).
## The coach can be crossed on foot from the front door to the back one as long as it leans less than 3 degrees sideways.
## Every wreck chooses by itself, from where it stands, which door hangs open and which pieces are gone.
## points(kind) gives where things may grow, in the frame of the model: {k: moss, grass, fern, vine or flower, p, n, s}.

const FOLDER := "res://friches/models/epaves/"
const KINDS := ["epave_berline", "epave_camionnette", "epave_autobus", "epave_moto"]
const CELL := 26.0                     # metres of road drawn together
const NEAR := 42.0                     # the whole model, then the medium one, then the light one
const MIDDLE := 135.0
const FAR := 420.0
## Tint and second tone (SECONDS in tole.gdshader: 0 cream, 1 black, 2 night blue, 3 oxblood, 4 bottle green, 5 pale grey, 6 brown, 7 water green).
const TINTS := [
	[Color(0.125, 0.235, 0.195), 0], [Color(0.070, 0.125, 0.205), 0], [Color(0.215, 0.036, 0.028), 0],
	[Color(0.430, 0.355, 0.235), 6], [Color(0.360, 0.195, 0.045), 6], [Color(0.040, 0.100, 0.070), 7],
	[Color(0.215, 0.250, 0.255), 2], [Color(0.360, 0.130, 0.070), 0], [Color(0.155, 0.225, 0.310), 5]]

var world
var kinds := {}                        # kind -> {meshes: [near, medium, light], solids, boxes, seeds, climbs}
var waiting := {}                      # Vector2i cell + kind -> frames and tints
var count := 0


func setup(owner) -> void:
	world = owner
	for k in KINDS:
		if ResourceLoader.exists(FOLDER + k + ".res"):
			kinds[k] = read(k)


func read(kind: String) -> Dictionary:
	var out := {"meshes": []}
	var skin := ShaderMaterial.new()
	skin.shader = load("res://friches/plus/epaves/tole.gdshader")
	var works = load("res://friches/sites/works/skins.gd").of(world)
	var steel: ShaderMaterial = works.material("steel")
	for key in ["skins", "grains", "scans", "reliefs", "weather"]:
		skin.set_shader_parameter(key, steel.get_shader_parameter(key))
	for suffix in ["", "_m", "_l"]:
		var file: Resource = load(FOLDER + kind + suffix + ".res")
		var mesh: Mesh = file.get_meta("cells")[0].mesh
		for s in mesh.get_surface_count():
			var name: String = mesh.surface_get_name(s)
			mesh.surface_set_material(s, skin if name == "epave" else works.material(name))
		out.meshes.append(mesh)
		if suffix == "":
			for key in ["solids", "boxes", "seeds", "climbs", "size", "spots"]:
				out[key] = file.get_meta(key, [])
			var at := PackedVector4Array()
			var axis := PackedVector4Array()
			var odds := PackedVector4Array()
			for a: PackedVector4Array in [at, axis, odds]:
				a.resize(16)
			for h in file.get_meta("hinges", []):
				var i := int(h.part)
				at[i] = Vector4(h.p.x, h.p.y, h.p.z, h.lo)
				axis[i] = Vector4(h.axis.x, h.axis.y, h.axis.z, h.hi)
				odds[i] = Vector4(h.odds, h.lost, 0, 0)
			skin.set_shader_parameter("hinge_at", at)
			skin.set_shader_parameter("hinge_axis", axis)
			skin.set_shader_parameter("hinge_odds", odds)
			skin.set_shader_parameter("low_line", file.get_meta("low_line", 0.62))
			skin.set_shader_parameter("lined", file.get_meta("lined", 0.0))
	out.skin = skin
	return out


func points(kind: String) -> Array:
	return kinds[kind].seeds if kinds.has(kind) else []


## Width, height and length.
func size(kind: String) -> Vector3:
	return kinds[kind].size


## frame: on the ground, straight or leaning; +z is the front. tint: number in TINTS, a Color, or -1 to let it choose.
func place(kind: String, frame: Transform3D, tint: Variant = -1) -> void:
	if not kinds.has(kind):
		push_warning("épave inconnue : " + kind)
		return
	var o := frame.origin
	var own := fposmod(sin(o.x * 12.9898 + o.z * 78.233) * 43758.5453, 1.0) * 0.98 + 0.01
	var pair: Array = TINTS[int(own * 1000.0) % TINTS.size()]
	if tint is Color:
		pair = [tint, int(own * 777.0) % 8]
	elif int(tint) >= 0:
		pair = TINTS[int(tint) % TINTS.size()]
	var cell := Vector3i(floori(o.x / CELL), KINDS.find(kind), floori(o.z / CELL))
	if not waiting.has(cell):
		waiting[cell] = []
	waiting[cell].append([frame, Color(pair[0].r, pair[0].g, pair[0].b, pair[1] + own)])
	count += 1
	var k: Dictionary = kinds[kind]
	for b in k.boxes:
		var turn: Basis = frame.basis.orthonormalized()
		if b.size() > 2:
			turn = turn * Basis(b[2][0], b[2][1], b[2][2])
		world.solid(frame * (b[0] as Vector3), turn, b[1])
	# The ladder of the coach.
	if world.get("ruins") != null:
		for c in k.climbs:
			var turn: Basis = frame.basis.orthonormalized()
			world.ruins.climb_walls.append({"center": frame * (c.c as Vector3), "normal": turn * (c.n as Vector3), "side": turn * (c.s as Vector3), "half_w": c.hw, "half_h": c.hh})


## Draws what has been placed since the last call.
func flush(parent: Node3D) -> void:
	for cell: Vector3i in waiting:
		var k: Dictionary = kinds[KINDS[cell.y]]
		var list: Array = waiting[cell]
		var centre := Vector3.ZERO
		for q in list:
			centre += q[0].origin / list.size()
		# Distances are taken from the middle of the group: its width is added, so that no near wreck is simplified.
		var wide := 0.0
		for q in list:
			wide = maxf(wide, centre.distance_to(q[0].origin))
		for level in 3:
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.use_custom_data = true
			mm.mesh = k.meshes[level]
			mm.instance_count = list.size()
			for i in list.size():
				var f: Transform3D = list[i][0]
				mm.set_instance_transform(i, Transform3D(f.basis, f.origin - centre))
				mm.set_instance_custom_data(i, list[i][1])
			var node := MultiMeshInstance3D.new()
			node.name = "%s_%d_%d_%d" % [KINDS[cell.y], level, cell.x, cell.z]
			node.multimesh = mm
			node.position = centre
			node.extra_cull_margin = 1.2           # doors swing out of the box of the model
			node.visibility_range_begin = [0.0, NEAR + wide, MIDDLE + wide][level]
			node.visibility_range_end = [NEAR + wide, MIDDLE + wide, FAR][level]
			node.visibility_range_begin_margin = [0.0, 3.0, 8.0][level]
			node.visibility_range_end_margin = [3.0, 8.0, 40.0][level]
			if level == 2:
				node.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
			node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED if level > 0 else GeometryInstance3D.GI_MODE_STATIC
			parent.add_child(node)
	waiting.clear()


## Moss on the roof, ferns where the engine was, ivy through a window.
func overgrow(flora, kind: String, f: Transform3D) -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = hash(Vector2i(f.origin.x * 10.0, f.origin.z * 10.0))
	for s in points(kind):
		if dice.randf() < 0.22:
			continue
		var at: Vector3 = f * (s.p as Vector3)
		var out: Vector3 = (f.basis * (s.n as Vector3)).normalized()
		match s.k:
			"moss", "vine":
				var side := out.cross(Vector3.UP if absf(out.y) < 0.9 else Vector3.RIGHT).normalized()
				var stand := Basis(side, out.cross(side), out) * Basis(Vector3.BACK, dice.randf() * TAU)
				flora.patch("clump" if s.k == "moss" else "loose%d" % (dice.randi() % 2), at, stand, float(s.s) * dice.randf_range(0.45, 0.75), 0.3)
			_:
				var name: String = {"fern": "fern", "flower": "daisy"}.get(s.k, ["sedge", "dock", "daisy"][dice.randi() % 3])
				if int(flora.under_count.get(name, 0)) > 0:
					flora.add(flora.plant(name), Transform3D(Basis(Vector3.UP, dice.randf() * TAU).scaled(Vector3.ONE * float(s.s) * dice.randf_range(0.4, 0.62)), at - Vector3.UP * 0.04))
