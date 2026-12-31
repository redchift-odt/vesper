extends RefCounted
## What the inhabitants left in the streets: lamp posts and tram wires given over to creepers,
## stranded cars, a last checkpoint, a quay with an empty sofa facing the flood. Scanned objects
## (props.gd) laid out by hand around the squares, by rule along the streets. Also spreads the
## loose stones over the heaps and keeps a few views free of trees.

var world
var ruins
var props
var flora
var terrain
var batch
var rng := RandomNumberGenerator.new()
var wires: SurfaceTool
var pier_end := Vector3.ZERO        # last board of the pontoon, facing the clock tower
var wrecks = preload("res://friches/plus/epaves.gd").new()
var glades: Array[Vector3] = []      # crowded() marks in flora.trees, cleared once the trees stand


func setup(owner) -> void:
	world = owner
	ruins = owner.ruins
	props = ruins.props
	flora = owner.flora
	terrain = owner.terrain
	batch = owner.batch
	rng.seed = 2024


func build() -> void:
	wires = SurfaceTool.new()
	wires.begin(Mesh.PRIMITIVE_TRIANGLES)
	glades_open()
	lamps()
	tramway()
	cars()
	checkpoint()
	square()
	market()
	quay()
	banks()
	courtyard()
	viaduct_yard()
	facades()
	fire_escape(Transform3D(Basis.IDENTITY, Vector3(37.4, 0, 15.0)), 23.62)
	var cable := StandardMaterial3D.new()
	cable.albedo_color = Color(0.09, 0.09, 0.085)
	cable.roughness = 0.8
	var node := MeshInstance3D.new()
	node.name = "Wires"
	wires.generate_normals()
	node.mesh = wires.commit()
	node.material_override = cable
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	ruins.root.add_child(node)


# ---------------------------------------------------------------- helpers

func ground(x: float, z: float, y := 0.0) -> Vector3:
	return Vector3(x, terrain.height(x, z) + y, z)


## An object repeated over the city: drawn by batch.gd, blocked by a box.
func stand(name: String, frame: Transform3D, solid := 1.0) -> Transform3D:
	var key := "prop_" + name
	if not batch.groups.has(key):
		var size: float = props.box(name).size.length()
		batch.define(key, props.mesh(name), null, {"chunk": 60.0, "range": clampf(size * 42.0, 38.0, 230.0), "shadow": size > 0.7})
	batch.add(key, frame)
	if solid > 0.0:
		props.block(name, frame, solid)
	return frame


## On the ground at x, z, turned by `degrees`, leaning by `tilt` (degrees around x and z).
func leave(name: String, x: float, z: float, degrees := 0.0, tilt := Vector2.ZERO, sink := 0.0, scale := 1.0, solid := 1.0) -> Transform3D:
	var b := Basis.from_euler(Vector3(deg_to_rad(tilt.x), 0, deg_to_rad(tilt.y))) * Basis(Vector3.UP, deg_to_rad(degrees))
	return stand(name, Transform3D(b.scaled(Vector3.ONE * scale), ground(x, z, -sink)), solid)


func on(frame: Transform3D, name: String, p: Vector3, degrees := 0.0, solid := 0.0, tilt := Vector2.ZERO) -> Transform3D:
	return stand(name, frame.orthonormalized() * Transform3D(Basis.from_euler(Vector3(deg_to_rad(tilt.x), deg_to_rad(degrees), deg_to_rad(tilt.y))), p), solid)


func clear_of_walls(x: float, z: float, margin: float) -> bool:
	return ruins.free_at(Vector2(x, z), margin) and Vector2(x, z).distance_to(terrain.CAMP) > 28.0


## Slack wire of four faces between two points; creepers hang from it here and there.
func wire(a: Vector3, b: Vector3, sag := 0.6, radius := 0.014, green := 0.0) -> void:
	var n := maxi(5, int(a.distance_to(b) / 2.2))
	var side := (b - a).cross(Vector3.UP).normalized()
	var points := PackedVector3Array()
	for i in n + 1:
		var t := i / float(n)
		points.append(a.lerp(b, t) - Vector3.UP * sag * 4.0 * t * (1.0 - t))
	var ring := [side, Vector3.UP, -side, Vector3.DOWN]
	for i in n:
		for k in 4:
			var u: Vector3 = ring[k] * radius
			var v: Vector3 = ring[(k + 1) % 4] * radius
			for p in [points[i] + u, points[i + 1] + v, points[i + 1] + u, points[i] + u, points[i] + v, points[i + 1] + v]:
				wires.add_vertex(p)
		if green > 0.0 and rng.randf() < green:
			flora.strand(points[i].lerp(points[i + 1], rng.randf()), rng.randf_range(0.7, 2.6), side * (1.0 if rng.randf() < 0.5 else -1.0))


## Creepers climbing around a post.
func creepers(foot: Vector3, up: Vector3, height: float, radius := 0.10) -> void:
	var y := 0.1
	while y < height:
		var a := rng.randf() * TAU
		var out := Vector3(cos(a), 0, sin(a))
		flora.patch("clump", foot + up * y + out * radius, Basis(Vector3.UP, atan2(out.x, out.z)), rng.randf_range(0.55, 0.9) * (1.15 - 0.5 * y / height), 0.6)
		y += rng.randf_range(0.16, 0.30)


## Marks read by flora.crowded(): no tree is planted within 4 to 6 m of them. Radius 0 leaves
## navigation alone; explore.gd removes them as soon as the trees are planted.
func glade(shape: PackedVector2Array) -> void:
	var box := Rect2(shape[0], Vector2.ZERO)
	for p in shape:
		box = box.expand(p)
	var x := box.position.x
	while x <= box.end.x:
		var z := box.position.y
		while z <= box.end.y:
			if Geometry2D.is_point_in_polygon(Vector2(x, z), shape):
				var mark := Vector3(x, z, 0.0)
				glades.append(mark)
				flora.trees.append(mark)
			z += 4.0
		x += 4.0


func glades_open() -> void:
	glade([Vector2(33, -73), Vector2(22, -73), Vector2(-15, -90), Vector2(-15, -116), Vector2(34, -116), Vector2(36, -84)])
	glade([Vector2(-60, -24), Vector2(-66, -24), Vector2(-104, -44), Vector2(-104, -66), Vector2(-66, -62)])
	glade([Vector2(56, 22), Vector2(66, 26), Vector2(84, 12), Vector2(84, -30), Vector2(58, -8)])
	glade([Vector2(15.5, 14), Vector2(24.5, 14), Vector2(23, -92), Vector2(17, -92)])
	glade([Vector2(-36, -13), Vector2(-22, -13), Vector2(-22, 13), Vector2(-36, 13)])
	glade([Vector2(-66, 8), Vector2(-52, 8), Vector2(-52, 22), Vector2(-66, 22)])
	glade([Vector2(-15, 68), Vector2(16, 68), Vector2(22, 60), Vector2(22, 22), Vector2(-20, 22), Vector2(-20, 60)])


# ---------------------------------------------------------------- streets

func lamps() -> void:
	var flip := false
	for line in [-100, -60, -20, 20, 60]:
		for axis in 2:
			var along := -118.0 + (11.0 if axis else 0.0)
			while along < 118.0:
				along += rng.randf_range(23.0, 29.0)
				flip = not flip
				var side := 5.7 if flip else -5.7
				var x: float = along if axis == 0 else line + side
				var z: float = line + side if axis == 0 else along
				var crossing := absf(fposmod(along + 20.0, 40.0) - 20.0) < 7.0
				if crossing or not clear_of_walls(x, z, 0.8) or Vector2(x, z).distance_to(terrain.PLAZA) < 24.0 or rng.randf() < 0.18:
					continue
				var y: float = terrain.height(x, z)
				if y < terrain.WATER - 1.2 or absf(z + 100.0) < 6.5:
					continue
				var bent := rng.randf()
				var tilt := Vector2(rng.randfn(0, 1.6), rng.randfn(0, 1.6))
				if bent > 0.8:
					tilt += Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(7.0, 19.0)
				if Vector2(x, z).distance_to(Vector2(-65.5, -30.0)) < 5.0:
					x = line - side        # it stood in the middle of the view of the towers
				lamp(x, z, 90.0 if axis == 0 else 0.0, tilt, rng.randf() < 0.45)


func lamp(x: float, z: float, yaw: float, tilt := Vector2.ZERO, green := false) -> void:
	var f := leave("lampadaire", x, z, yaw, tilt, 0.05, 1.0, 0.0)
	world.solid(f * Vector3(0, 2.8, 0), f.basis.orthonormalized(), Vector3(0.18, 5.6, 0.18))
	ruins.anchors.append(f * Vector3(0, 5.7, 0))
	if green:
		creepers(f.origin, f.basis.y.normalized(), rng.randf_range(2.2, 5.4))
		for k in 3:
			flora.strand(f * Vector3(rng.randf_range(-0.45, 0.45), 5.45, 0), rng.randf_range(0.6, 1.8), Vector3(1 if k % 2 else -1, 0, 0))


## Poles of the old tramway along the canyon street and the southern avenue, wires still up.
func tramway() -> void:
	var lines := [
		[[Vector2(26.0, 58.0), Vector2(26.3, 27.5), Vector2(26.0, 3.0), Vector2(26.2, -22.0), Vector2(25.8, -51.0), Vector2(26.0, -72.0)], 0.0],
		[[Vector2(-88.0, 53.8), Vector2(-62.0, 54.2), Vector2(-33.0, 66.0), Vector2(27.0, 66.2), Vector2(54.0, 66.0)], 90.0],
	]
	for l in lines:
		var tops := []
		for i in l[0].size():
			var p: Vector2 = l[0][i]
			var lean := Vector2(rng.randfn(0, 1.8), rng.randfn(0, 1.8))
			var f := leave("poteau_a" if i % 2 else "poteau_b", p.x, p.y, l[1], lean, 0.1, 1.0, 0.0)
			world.solid(f * Vector3(0, 4.0, 0), f.basis.orthonormalized(), Vector3(0.24, 8.0, 0.24))
			ruins.anchors.append(f * Vector3(0, 8.1, 0))
			tops.append(f)
			creepers(f.origin, f.basis.y.normalized(), rng.randf_range(3.0, 7.0), 0.14)
		for i in tops.size() - 1:
			for k in 3:
				var arm := Vector3((k - 1) * 0.68, 7.72, 0)
				var a: Vector3 = tops[i] * arm
				var b: Vector3 = tops[i + 1] * arm
				if i == 1 and k == 2 or i == 3 and k == 0:
					# A broken wire trails down to the pavement.
					b = a.lerp(b, 0.42)
					b.y = terrain.height(b.x, b.z) + 0.02
					wire(a, b, -0.5)
				else:
					wire(a, b, rng.randf_range(0.7, 1.5), 0.014, 0.20 if k == 1 else 0.07)
	# Cross spans hooked to the facades: garlands of creepers over the street.
	for z in [9.0, -16.0, -34.0, -47.0, -64.0]:
		var west := Vector3(13.4 if z > -28.0 else 12.6, 9.6 + rng.randf_range(-1.0, 1.5), z)
		var east := Vector3(34.0 if z > -28.0 else 32.5, 9.8 + rng.randf_range(-0.6, 2.2), z + rng.randf_range(-3.0, 3.0))
		wire(west, east, rng.randf_range(0.9, 1.7), 0.013, 0.95)
		wire(west + Vector3(0, -0.5, 0.4), east + Vector3(0, -0.3, 0.3), rng.randf_range(1.2, 2.2), 0.011, 0.8)


# [x, z, degrees, tilt, sink]
const CARS := [
	[23.4, -10.5, 6.0, Vector2(0, -1.5), 0.14],
	[16.5, -27.0, 187.0, Vector2(1, 2), 0.16],
	[24.4, 21.0, 152.0, Vector2(0, 2), 0.12],
	[22.8, -57.0, -14.0, Vector2(-1, 0), 0.16],
	[-22.9, -14.0, 12.0, Vector2(0, 2), 0.14],
	[-16.4, -44.0, 178.0, Vector2(0, 0), 0.16],
	[-26.0, 60.8, 84.0, Vector2(2, 0), 0.14],
	[41.0, 57.4, 95.0, Vector2(0, 1), 0.14],
	[-57.2, 17.0, 170.0, Vector2(0, -2), 0.14],
	[-63.0, -13.0, 4.0, Vector2(1, 0), 0.16],
	[66.8, 13.2, 118.0, Vector2(4, -9), 0.25],
	[-97.0, 22.0, 82.0, Vector2(0, 1), 0.14],
	[63.4, -57.0, 20.0, Vector2(0, 0), 0.14],
]


func cars() -> void:
	wrecks.setup(world)
	for i in CARS.size():
		var c: Array = CARS[i]
		var tilt: Vector2 = c[3]
		var b := Basis.from_euler(Vector3(deg_to_rad(tilt.x), 0, deg_to_rad(tilt.y))) * Basis(Vector3.UP, deg_to_rad(c[2]))
		var kind := "epave_camionnette" if i in [2, 5, 10] else "epave_berline"
		var f := Transform3D(b, ground(c[0], c[1], -0.4 * c[4]))
		wrecks.place(kind, f)
		wrecks.overgrow(flora, kind, f)
		var a := deg_to_rad(c[2])
		var r := Vector2(absf(sin(a)) * 2.2 + absf(cos(a)) * 0.9, absf(cos(a)) * 2.2 + absf(sin(a)) * 0.9)
		ruins.footprints.append(Rect2(c[0] - r.x, c[1] - r.y, r.x * 2, r.y * 2))
		for k in 16:                       # what follows was laid out with these dice
			rng.randf()


## Two cars left on the top deck of the car park.
func parked() -> void:
	var y: float = ruins.hit(Vector3(-4, 20, -40), Vector3(-4, 0, -40)).position.y
	for c in [[-4.6, -39.2, 92.0], [3.2, -36.4, 81.0]]:
		wrecks.place("epave_berline", Transform3D(Basis(Vector3.UP, deg_to_rad(c[2])), Vector3(c[0], y, c[1])))
	wrecks.flush(ruins.root)


## The rusted fire escape of the block of flats: a ladder, then five flights that can really be
## walked up, from the street to the garden on its roof. x runs along the wall, z away from it.
func fire_escape(v: Transform3D, top: float) -> void:
	const PITCH := 4.0
	const FLIGHTS := 5
	const HALF := 3.3          # half length of a landing
	const DEEP := 1.80         # its depth
	const LANE := 0.86         # the walkway along the wall; the flights fill the rest
	const HOLE := 1.92         # half length of the opening above a flight
	var stretch := Vector3(1.1, 1.0, 1.3)
	var plate := func(x0: float, x1: float, z0: float, z1: float, y: float) -> void:
		world.solid(v * Vector3((x0 + x1) * 0.5, y - 0.05, (z0 + z1) * 0.5), v.basis, Vector3(x1 - x0, 0.1, z1 - z0))
	var rail := func(x0: float, x1: float, y: float) -> void:
		world.solid(v * Vector3((x0 + x1) * 0.5, y + 0.5, DEEP + 0.04), v.basis, Vector3(x1 - x0, 1.0, 0.06))
	for i in FLIGHTS:
		var y := top - PITCH * i
		stand("escalier_fer", Transform3D(v.basis.scaled_local(stretch), v * Vector3(0, y, 0)), 0.0)
		plate.call(-HALF, HALF, 0.0, LANE, y)
		plate.call(-HALF, -HOLE, LANE, DEEP, y)
		plate.call(HOLE, HALF, LANE, DEEP, y)
		rail.call(-HALF, HALF, y)
		# The flight: a plain ramp under the treads.
		var low := Vector3(-2.12, y - PITCH, 0)
		var high := Vector3(1.92, y, 0)
		var along := (high - low).normalized()
		var up := Vector3(0, 0, 1).cross(along)
		world.solid(v * ((low + high) * 0.5 - up * 0.05 + Vector3(0, 0, (LANE + DEEP) * 0.5)),
			v.basis * Basis(along, up, Vector3(0, 0, 1)), Vector3(low.distance_to(high), 0.1, DEEP - LANE))
	var first := top - PITCH * FLIGHTS
	stand("escalier_bas", Transform3D(v.basis.scaled_local(stretch), v * Vector3(0, first, 0)), 0.0)
	plate.call(-HALF, HALF, 0.0, DEEP, first)
	rail.call(-HALF, 1.9, first)
	# The ladder down to the street, on the outside of the lowest landing.
	var rung := v * Vector3(2.6, 0, DEEP + 0.06)
	var foot := terrain.height(rung.x, rung.z) as float
	var climb := first - foot
	stand("echelle_fer", Transform3D(v.basis.scaled_local(Vector3(1.0, (climb + 1.0) / 6.47, 1.0)), Vector3(rung.x, foot, rung.z)), 0.0)
	world.solid(Vector3(rung.x, foot + climb * 0.5, rung.z), v.basis, Vector3(0.8, climb, 0.08))
	ruins.climb_walls.append({"center": Vector3(rung.x, foot + climb * 0.5, rung.z) + v.basis.z * 0.04, "normal": v.basis.z, "side": v.basis.x, "half_w": 0.55, "half_h": climb * 0.5})
	world.anchors.append(v * Vector3(-2.6, top + 1.4, DEEP))


# ---------------------------------------------------------------- places

## The last checkpoint of the evacuation, between the camp trail and the Grand-Place.
func checkpoint() -> void:
	for b in [[-8.6, 69.5, 4.0], [-6.7, 69.9, -7.0], [-3.7, 68.2, 22.0], [4.6, 66.8, -6.0], [6.5, 66.4, 8.0], [8.5, 67.6, 40.0]]:
		leave("bloc_a" if int(b[0]) % 2 else "bloc_b", b[0], b[1], b[2], Vector2(rng.randfn(0, 2), rng.randfn(0, 2)), 0.08)
	var bench := leave("banc", 7.4, 64.0, 168.0, Vector2.ZERO, 0.04)
	on(bench, "valise", Vector3(-0.85, 0, 0.12), 80.0, 0.8)
	on(bench, "valise", Vector3(-1.08, 0.0, 0.2), 74.0, 0.8)
	on(bench, "valise", Vector3(0.30, 0.13, 0.62), 25.0, 0.0, Vector2(-90, 0))
	leave("poubelle", 9.6, 64.9, 160.0, Vector2(0, 3), 0.04)
	leave("coffret_b", -10.8, 67.0, 95.0, Vector2(0, 2), 0.04)
	lamp(5.6, 70.6, 90.0, Vector2(-3, 2), true)
	lamp(-7.0, 62.5, 90.0, Vector2(2, -4), true)


func square() -> void:
	var c: Vector2 = terrain.PLAZA
	# Benches and bollards in a ring around the tree, half swallowed by its roots.
	for k in 5:
		var a := deg_to_rad([20.0, 68.0, 112.0, 160.0, 205.0][k])
		var p := c + Vector2(cos(a), sin(a)) * 11.6
		leave("banc", p.x, p.y, 90.0 - rad_to_deg(a), Vector2(rng.randfn(0, 2), rng.randfn(0, 2)), 0.05)
	for k in 6:
		var a := deg_to_rad(k * 60.0 + 24.0)
		var p := c + Vector2(cos(a), sin(a)) * 20.5
		if clear_of_walls(p.x, p.y, 1.2):
			lamp(p.x, p.y, rng.randf() * 360.0, Vector2(rng.randfn(0, 3), rng.randfn(0, 3)), k % 2 == 0)
	leave("cheval", -15.5, 27.5, 128.0, Vector2(0, 0), 0.0, 1.0, 0.0)


## Stalls of the last market day under the glass roof.
func market() -> void:
	var y: float = ruins.ground_mean(0, -1.0, 13, 9) + 0.08
	var goods := ["caisse_b", "panier", "tonneau", "caisse_a", "tonneau_b", "seau", "chaise", "valise", "marmite", "etagere"]
	for g in [
		["tonneau", -11.6, -6.6, 20.0], ["tonneau_b", -10.7, -7.2, 80.0], ["caisse_b", -9.6, -7.4, 85.0], ["panier", -9.6, -6.6, 10.0],
		["etagere", 11.7, 3.0, -90.0], ["caisse_b", 11.4, 1.2, 4.0], ["caisse_a", 11.4, 0.0, 80.0], ["chaise", 3.4, 2.6, 200.0],
		["buffet", 11.6, -4.6, -90.0], ["chaise", -2.6, 5.8, 40.0], ["poubelle", -11.8, 5.6, 90.0]]:
		stand(g[0], Transform3D(Basis(Vector3.UP, deg_to_rad(g[3])), Vector3(g[1], y + 0.1, g[2])), 0.9)
	stand("buste", Transform3D(Basis(Vector3.UP, -PI * 0.5), Vector3(11.6, y + 1.28, -4.6)), 0.0)


## The quay: a sofa and a dead television in front of the flood, and the pontoon that once led to
## the clock tower.
func quay() -> void:
	var a := Vector2(67.4, 8.9)
	var d := (Vector2(95.0, -13.5) - a).normalized()
	var yaw := atan2(d.x, d.y)
	var top := -1.02
	for k in 9:
		if k == 5:
			continue
		var p := a + d * (1.6 + k * 3.36)
		var drop: float = [0.0, 0.0, -0.03, 0.02, -0.10, 0, -0.16, -0.20, -0.42][k]
		var lean := Vector2([0.0, 0.5, -0.5, 1.0, 4.5, 0, -2.0, 1.5, 7.0][k], [0.0, 0.0, 0.8, -1.0, 2.0, 0, -2.5, 2.0, -6.0][k])
		var b := Basis.from_euler(Vector3(deg_to_rad(lean.x), yaw, deg_to_rad(lean.y)))
		pontoon(Transform3D(b, Vector3(p.x, top + drop, p.y)))
		if k == 4:
			pier_end = Vector3(p.x, top + drop, p.y)
	# Boards from the bank to the first section.
	var bank := a - d * 1.9
	var from := Vector3(bank.x, terrain.height(bank.x, bank.y) + 0.02, bank.y)
	var to := Vector3(a.x + d.x * 0.1, top + 0.02, a.y + d.y * 0.1)
	var z := (to - from).normalized()
	var x := Vector3.UP.cross(z).normalized()
	world.solid((from + to) * 0.5 - z.cross(x) * 0.04, Basis(x, z.cross(x), z), Vector3(2.2, 0.08, from.distance_to(to) + 0.5))
	for k in 5:
		batch.add("planche", Transform3D(Basis(x, z.cross(x), z) * Basis(Vector3.UP, rng.randfn(0, 0.03)), (from + to) * 0.5 + x * (k - 2) * 0.45 + z * rng.randfn(0, 0.12)))
	var sofa := leave("canape", 61.9, 11.4, rad_to_deg(yaw) + 6.0, Vector2(1, 1), 0.03, 1.0, 0.95)
	on(sofa, "fauteuil", Vector3(1.75, 0.04, 0.45), -38.0, 0.9)
	on(sofa, "tablette", Vector3(-0.1, 0.02, 1.35), 6.0, 0.9)
	on(sofa, "televiseur", Vector3(-0.1, 0.55, 1.35), 184.0)
	on(sofa, "lampadaire", Vector3(-1.9, -0.1, -0.3), 10.0, 0.0, Vector2(4, 5))
	on(sofa, "valise", Vector3(-1.15, 0.02, 0.35), 100.0)
	on(sofa, "tonneau_b", Vector3(2.9, -0.05, -0.2), 30.0, 0.8)


func pontoon(f: Transform3D) -> void:
	stand("ponton", f * Transform3D(Basis(), Vector3(0, -DECK, 0)), 0.0)
	world.solid(f * Vector3(0, -0.06, 0), f.basis, Vector3(2.4, 0.12, 3.42))

const DECK := 3.60       # height of the boards in the scan


## Rocks along the waterline, a horse of bronze up to its knees in the flood.
func banks() -> void:
	for r in [["roc_a", 58.2, 3.0, 30.0, 1.0], ["roc_c", 60.6, 0.4, 100.0, 0.8], ["roc_d", 57.4, -7.0, 200.0, 1.1], ["roc_b", 72.0, 22.4, 70.0, 0.9],
		["roc_c", 74.6, 20.4, 10.0, 0.7], ["roc_b", 61.6, -21.0, 140.0, 1.1], ["roc_a", 66.0, -27.0, 40.0, 0.8], ["roc_d", 96.0, 34.0, 80.0, 1.1],
		["roc_a", 132.0, -4.0, 0.0, 1.2], ["roc_c", 70.4, 5.6, 45.0, 0.55]]:
		leave(r[0], r[1], r[2], r[3], Vector2(rng.randfn(0, 6), rng.randfn(0, 6)), 0.35, r[4], 0.8)
	for k in 34:
		var p: Vector2 = terrain.LAKE + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(34.0, 46.0)
		var h: float = terrain.height(p.x, p.y)
		if h > terrain.WATER - 1.3 and h < terrain.WATER + 0.5 and clear_of_walls(p.x, p.y, 0.5):
			leave("caillou_a" if k % 2 else "caillou_b", p.x, p.y, rng.randf() * 360.0, Vector2(rng.randfn(0, 8), rng.randfn(0, 8)), 0.2, rng.randf_range(0.6, 1.3), 0.0)
	var base := Transform3D(Basis(Vector3.UP, 0.9) * Basis(Vector3.RIGHT, deg_to_rad(3.0)) * Basis(Vector3.BACK, deg_to_rad(-4.0)), Vector3(75.0, -1.75, -7.5))
	ruins.place("socle", base, ruins.STONE, 1.2)
	stand("cheval", base * Transform3D(Basis(), Vector3(0, 2.2, 0)), 0.0)
	for k in 4:
		flora.strand(base * Vector3([-1.2, 1.2, 0.4, -0.5][k], 2.15, [0.4, -0.3, 0.92, -0.92][k]), rng.randf_range(1.0, 2.2), base.basis * Vector3([-1, 1, 0, 0][k], 0, [0, 0, 1, -1][k]))


func courtyard() -> void:
	for p in [[-73.0, -46.5, 200.0], [-101.0, -38.0, 60.0]]:
		leave("banc", p[0], p[1], p[2], Vector2(rng.randfn(0, 3), 0), 0.05)
	for p in [[-76.5, -37.0], [-95.0, -47.0], [-99.0, -60.0]]:
		lamp(p[0], p[1], rng.randf() * 360.0, Vector2(rng.randfn(0, 6), rng.randfn(0, 6)), true)
	leave("pneu", -71.4, -47.4, 30.0, Vector2(-86, 0), -0.06, 1.0, 0.0)
	leave("poubelle", -75.0, -47.2, 190.0, Vector2(0, -4), 0.04)
	leave("coffret_a", -101.6, -30.0, 90.0, Vector2(0, 5), 0.04)
	leave("roc_c", -92.0, -40.0, 20.0, Vector2.ZERO, 0.6, 1.0, 0.8)


func viaduct_yard() -> void:
	for b in [[14.2, -88.6, 12.0], [16.2, -88.0, 20.0], [25.0, -86.0, -20.0], [-13.0, -88.4, 160.0]]:
		leave("bloc_a", b[0], b[1], b[2], Vector2(rng.randfn(0, 3), rng.randfn(0, 3)), 0.08)
	leave("roc_b", -5.5, -85.0, 40.0, Vector2(4, 0), 0.5, 1.1, 0.8)
	leave("roc_a", 5.5, -113.0, 120.0, Vector2(0, 5), 0.5, 1.2, 0.8)
	leave("caillou_b", 10.5, -86.5, 0.0, Vector2.ZERO, 0.2, 1.0, 0.0)
	lamp(12.6, -84.0, 0.0, Vector2(4, -6), true)
	lamp(27.4, -90.5, 0.0, Vector2(-2, 11), true)


## Meters, bins, air conditioners and tyres at the foot of the walls.
func facades() -> void:
	var small := ["coffret_a", "coffret_b", "poubelle", "climatiseur", "pneu", "coffret_a", "chaise", "jante"]
	var houses: Array = ruins.footprints.slice(0, ruins.CITY.size())
	var k := 0
	for r: Rect2 in houses:
		for side in 4:
			if rng.randf() < 0.45:
				continue
			k += 1
			var name: String = small[k % small.size()]
			var t := rng.randf_range(0.12, 0.88)
			var p := Vector2(r.position.x + r.size.x * t, r.end.y + 0.55) if side == 0 else Vector2(r.position.x + r.size.x * t, r.position.y - 0.55) if side == 1 else Vector2(r.end.x + 0.55, r.position.y + r.size.y * t) if side == 2 else Vector2(r.position.x - 0.55, r.position.y + r.size.y * t)
			if terrain.height(p.x, p.y) < terrain.WATER - 0.4 or Vector2(p).distance_to(terrain.CAMP) < 30.0:
				continue
			var yaw: float = [0.0, 180.0, 90.0, -90.0][side] + rng.randfn(0, 7)
			var flat := name in ["pneu", "jante"]
			leave(name, p.x, p.y, yaw, Vector2(-84.0, 0) if flat else Vector2(rng.randfn(0, 2.5), rng.randfn(0, 2.5)), -0.07 if flat else 0.03, 1.0, 0.0 if flat else 0.9)


# ---------------------------------------------------------------- loose stones

## Broken stone over a heap: `scree` holds points of its surface (see ruinlib.Mesh.heap).
func scree(points: Array, frame: Transform3D) -> void:
	for p: Vector3 in points:
		var at := frame * p
		var big := rng.randf()
		if big < 0.09:
			var b := Basis.from_euler(Vector3(rng.randfn(0, 0.35), rng.randf() * TAU, rng.randfn(0, 0.35)))
			batch.add("bloc%d" % (rng.randi() % 4), Transform3D(b.scaled(Vector3.ONE * rng.randf_range(0.55, 1.15)), at))
			continue
		var s := rng.randf_range(0.45, 1.0) if big < 0.7 else rng.randf_range(1.0, 1.9)
		var b := Basis.from_euler(Vector3(rng.randfn(0, 0.45), rng.randf() * TAU, rng.randfn(0, 0.45)))
		batch.add("gravat%d" % [0, 0, 1, 1, 2, 3, 3, 4][rng.randi() % 8], Transform3D(b.scaled(Vector3.ONE * s), at + Vector3.UP * 0.02))
