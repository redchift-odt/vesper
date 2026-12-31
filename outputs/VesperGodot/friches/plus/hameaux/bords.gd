extends RefCounted
## What stands along the roads between two places: ten hamlets of broken houses, the telegraph poles that follow
## every road, the cars left where they stopped, and the old viaduct that ends above the river. Built with the
## models of the drowned city (ruins.gd, street.gd). Only there when "hameaux" is on the LIST of plus.gd.
## The houses were set by hand, then moved to the flattest ground around (relief under two metres).

const CREAM := Color(0.60, 0.55, 0.46)
const CHALK := Color(0.57, 0.57, 0.54)
const BLUE := Color(0.44, 0.50, 0.53)
const SAGE := Color(0.45, 0.50, 0.43)
const ROSE := Color(0.58, 0.47, 0.42)
const OCHRE := Color(0.60, 0.49, 0.34)
const TEAL := Color(0.36, 0.49, 0.48)
const STONE := Color(0.60, 0.58, 0.52)

## at: middle of the hamlet, on its road; way: heading of the road there; houses: [model, x, z, degrees, paint, moss];
## garden: what grows around it.
const HAMLETS := [
	{"id": "lanternes", "name": "Faubourg des Lanternes", "at": Vector2(-4, 207), "way": 1.18, "garden": ["foxglove", "daisy"], "houses": [
		["ancien_b", -26.4, 186.9, 105.8, OCHRE, 1.1],
		["ancien_a", -19.7, 210.8, 292.4, CREAM, 1.0],
		["brique", 11.5, 196.9, 22.4, ROSE, 1.1],
		["ossature", 19.7, 221.3, 103.6, CHALK, 1.3]]},
	{"id": "vents", "name": "Les Quatre-Vents", "at": Vector2(-194, 500), "way": 3.11, "garden": ["lupin", "daisy"], "houses": [
		["ancien_a", -179.9, 472.8, 193.0, ROSE, 1.0],
		["ancien_b", -176.4, 513.0, 186.5, SAGE, 1.0],
		["brique", -203.6, 516.4, 91.8, CREAM, 1.2],
		["bureaux_b", -209.7, 479.6, 271.8, BLUE, 1.1]]},
	{"id": "presnoyes", "name": "Pré-Noyé", "at": Vector2(-222, 723), "way": 2.49, "garden": ["lupin", "poppy"], "houses": [
		["ancien_b", -213.3, 701.5, 33.2, TEAL, 1.3],
		["brique", -212.7, 736.2, 127.4, OCHRE, 1.3],
		["ossature", -242.2, 718.0, 215.0, CHALK, 1.4],
		["ancien_a", -234.8, 751.0, 28.8, CREAM, 1.3]]},
	{"id": "chantemerle", "name": "Chantemerle", "at": Vector2(370, 562), "way": 0.07, "garden": ["poppy", "daisy"], "houses": [
		["ancien_a", 335.9, 577.6, 358.2, CREAM, 1.0],
		["brique", 363.0, 577.5, 86.1, ROSE, 1.0],
		["bureaux_b", 350.7, 538.2, 90.7, BLUE, 1.0],
		["ancien_b", 377.0, 548.6, 356.1, OCHRE, 1.0],
		["barre_b", 391.2, 582.6, 357.2, SAGE, 1.1],
		["tour_b", 403.4, 534.8, 184.7, CHALK, 1.0]]},
	{"id": "barriere", "name": "La Barrière", "at": Vector2(597, 374), "way": -1.86, "garden": ["daisy", "poppy"], "houses": [
		["barre_a", 618.7, 391.9, 100.3, TEAL, 1.0],
		["ancien_b", 587.3, 401.0, 277.5, CREAM, 1.0],
		["brique", 581.7, 378.9, 196.3, OCHRE, 1.1],
		["tour_a", 614.7, 351.7, 18.2, ROSE, 1.0],
		["ossature", 569.8, 351.7, 108.1, CHALK, 1.2]]},
	{"id": "borne", "name": "Haute-Borne", "at": Vector2(583, 97), "way": -1.26, "garden": ["lupin", "poppy"], "houses": [
		["ancien_a", 592.7, 118.0, 71.8, OCHRE, 1.0],
		["penchee", 549.7, 91.2, 251.8, CHALK, 1.0],
		["ancien_b", 601.5, 89.3, 252.5, BLUE, 1.0],
		["brique", 574.8, 69.3, 346.3, CREAM, 1.1]]},
	{"id": "rougemont", "name": "Rougemont", "at": Vector2(309, -120), "way": -1.04, "garden": ["foxglove", "daisy"], "houses": [
		["brique", 311.8, -92.3, 152.8, OCHRE, 0.9],
		["ancien_b", 284.4, -119.8, 63.4, ROSE, 0.9],
		["bureaux_b", 337.6, -121.8, 329.1, CHALK, 1.0],
		["ossature", 287.1, -145.8, 239.1, CHALK, 1.0]]},
	{"id": "dormant", "name": "Bois-Dormant", "at": Vector2(-398, -47), "way": -2.83, "garden": ["bluebell", "foxglove"], "houses": [
		["tour_a", -388.6, -73.6, 162.1, SAGE, 1.4],
		["ancien_a", -393.2, -22.7, 338.9, CREAM, 1.4],
		["barre_b", -430.9, -22.9, 347.0, TEAL, 1.4],
		["brique", -408.7, -81.8, 256.3, CHALK, 1.4]]},
	{"id": "retour", "name": "Le Retour", "at": Vector2(-94, -390), "way": -2.52, "garden": ["heather", "foxglove"], "houses": [
		["ancien_b", -78.8, -399.3, 324.2, CREAM, 1.0],
		["brique", -90.2, -369.0, 58.3, SAGE, 1.0],
		["ancien_a", -93.8, -419.4, 138.1, ROSE, 1.0]]},
	{"id": "sept", "name": "Les Sept-Fontaines", "at": Vector2(-562, 286), "way": -1.36, "garden": ["bluebell", "lupin"], "houses": [
		["ancien_a", -551.9, 306.4, 75.2, CHALK, 1.2],
		["ancien_b", -578.8, 290.6, 258.1, OCHRE, 1.2],
		["ossature", -581.8, 262.5, 83.2, CHALK, 1.3],
		["tour_b", -520.7, 275.8, 173.2, BLUE, 1.2]]},
]
## The line that crossed the valley, along x: its rail level over the sea, first and last arch, spans that the river took.
const LINE_Z := 620.0
const LINE_Y := 3.0
const LINE := [-148, 272]              # the two paths that cross it pass between its piers
const LOST := [112, 132]
const DECK := 14.35                    # from the level of the line to its ballast
const POLE_GAP := 39.0
const BUS_ASIDE := 2.7                 # metres from the middle of the road to the middle of a coach
const JAMS := [[2, 418.0, 502.0, 1.0], [6, 62.0, 168.0, -1.0]]     # road, from, to, direction: everybody drove to the boats

var key := "hameaux"
var world
var terrain
var ruins
var street
var flora
var footprints: Array = []
var clearings: Array = []
var anchors: Array[Vector3] = []
var vistas: Array = []                 # joined to those of the world once explore.gd has set its own
var root: Node3D
var batch = preload("res://friches/batch.gd").new()
var rng := RandomNumberGenerator.new()
var wrecks = preload("res://friches/plus/epaves.gd").new()
var parked: Array = []                 # [place, heading, half length] of the wrecks
var cars := 0
var poles := 0


## Where the houses will stand: before anything is planted.
func plan(owner) -> void:
	world = owner
	terrain = owner.terrain
	ruins = owner.ruins
	street = owner.ruins.street
	flora = owner.flora
	rng.seed = 905
	for h in HAMLETS:
		for m in h.houses:
			for f in ruins.model(m[0]).get_meta("foot", [[-7.0, -7.0, 16.0, 14.0]]) if m[0] != "penchee" else [[-7.0, -7.0, 26.0, 14.0]]:
				footprints.append(ruins.world_rect(frame_of(m), f))
			clearings.append([Vector3(m[1], m[2], 17.0), 0.35])
		clearings.append([Vector3(h.at.x, h.at.y, 20.0), 0.45])
	for x in range(LINE[0], LINE[1] + 1, 20):
		if not x in LOST:
			clearings.append([Vector3(x, LINE_Z, 13.0), 0.3])
			footprints.append(Rect2(x + 8.2, LINE_Z - 5.0, 3.6, 10.0))


func frame_of(m: Array) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, deg_to_rad(m[3])), Vector3(m[1], 0, m[2]))


## The city lends its hands: what it places goes to our own node and our own groups meanwhile.
func build() -> void:
	var t0 := Time.get_ticks_msec()
	root = Node3D.new()
	root.name = "Hameaux"
	world.add_child(root)
	var stone: Material = ruins.masonry
	batch.define("planche", ruins.model("planche"), stone, {"chunk": 60.0, "range": 140.0})
	for i in 5:
		batch.define("gravat%d" % i, ruins.model("gravat%d" % i), stone, {"chunk": 40.0, "range": 75.0, "shadow": i in [0, 3]})
	for i in 4:
		batch.define("bloc%d" % i, ruins.model("bloc%d" % i), stone, {"chunk": 60.0, "range": 150.0})
	for n in ["poteau_a", "poteau_b"]:
		batch.define("prop_" + n, ruins.props.mesh(n), null, {"chunk": 100.0, "range": 430.0})
	var lent := {"root": ruins.root, "batch": ruins.batch, "street": street.batch, "wires": street.wires, "climbs": ruins.climb_walls.size()}
	ruins.root = root
	ruins.batch = batch
	street.batch = batch
	for h in HAMLETS:
		hamlet(h)
	line()
	ruins.settle_shapes()
	for w in ruins.climb_walls.slice(lent.climbs):
		var foot: Vector3 = w.center - Vector3.UP * w.half_h
		if not [1.0, 2.4].all(func(v: float) -> bool: return not ruins.hit(foot + Vector3.UP * v + w.normal * 0.7, foot + Vector3.UP * v - w.normal * 0.9).is_empty()):
			ruins.climb_walls.erase(w)            # the wall is open there: nothing to hold on to
		elif w.get("ivy", false):
			ruins.trim(w)
			ruins.carpet(w)
			ruins.ragged(w)
	telegraph()
	wrecks.setup(world)
	traffic()
	wrecks.flush(root)
	batch.flush(root)
	flora.flush(root)
	ruins.root = lent.root
	ruins.batch = lent.batch
	street.batch = lent.street
	street.wires = lent.wires
	print("hameaux: %d hameaux, %d poteaux, %d voitures, %d ms" % [HAMLETS.size(), poles, cars, Time.get_ticks_msec() - t0])


# ---------------------------------------------------------------- the hamlets

func hamlet(h: Dictionary) -> void:
	for m in h.houses:
		if m[0] == "penchee":
			leaning(m)
			continue
		var f: Array = ruins.model(m[0]).get_meta("foot")[0]
		var r: Rect2 = ruins.world_rect(frame_of(m), f)
		var c := r.get_center()
		var y: float = ruins.ground_mean(c.x, c.y, r.size.x * 0.4, r.size.y * 0.4) + 0.05
		var frame := frame_of(m)
		frame.origin.y = y
		var known: int = ruins.climb_walls.size()
		ruins.place(m[0], frame, m[4], m[5])
		overgrow(m[0], frame, known)
		ruins.rubble(c, r.size * 0.5, int((r.size.x + r.size.y) * 1.8))
	var way := Vector2.from_angle(h.way)
	# Street lamps on alternate sides, one of them down on its knees.
	var turn := 90.0 - rad_to_deg(h.way)
	for i in 5:
		var side := 5.2 if i % 2 else -5.2
		var p: Vector2 = h.at + way * (i - 2) * 15.0 + way.orthogonal() * side
		if clear(p, 1.0):
			var tilt := Vector2(rng.randfn(0, 2.0), rng.randfn(0, 2.0))
			if i == 3:
				tilt += Vector2.from_angle(rng.randf() * TAU) * 14.0
			street.lamp(p.x, p.y, turn, tilt, rng.randf() < 0.6)
	# What was carried out and never loaded.
	for i in 3:
		var p: Vector2 = h.at + way * rng.randf_range(-24, 24) + way.orthogonal() * (4.6 if i % 2 else -4.6)
		if clear(p, 0.8):
			street.leave(["valise", "fauteuil", "televiseur", "chaise", "banc", "poubelle"][rng.randi() % 6], p.x, p.y, rng.randf() * 360.0, Vector2(rng.randfn(0, 4), rng.randfn(0, 4)), 0.03, 1.0, 0.0)
	for i in 9:
		var p: Vector2 = h.at + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(9.0, 30.0)
		if clear(p, 0.4) and flora.off_road(p.x, p.y) > 0.5:
			var name: String = h.garden[i % 2]
			if flora.under_count.has(name):
				flora.drift(name, p.x, p.y, rng.randf_range(1.6, 3.6), rng.randi_range(9, 18), 0.8, 1.3)


## Blank walls do not stay blank: one more column of ivy, to be climbed like the others, on most of the sides that
## have none. ruins.trim() stops it where the masonry does.
func overgrow(name: String, frame: Transform3D, known: int) -> void:
	var f: Array = ruins.model(name).get_meta("foot")[0]
	var tall: float = ruins.model(name).get_aabb().end.y - 1.0
	var middle := Vector3(f[0] + f[2] * 0.5, 0, f[1] + f[3] * 0.5)
	for side in [[Vector3.RIGHT, f[2], f[3]], [Vector3.LEFT, f[2], f[3]], [Vector3.BACK, f[3], f[2]], [Vector3.FORWARD, f[3], f[2]]]:
		var n: Vector3 = frame.basis * side[0]
		var taken := false
		for w in ruins.climb_walls.slice(known):
			taken = taken or w.normal.dot(n) > 0.8
		if taken or rng.randf() < 0.3:
			continue
		var half := rng.randf_range(1.1, 2.1)
		var along: Vector3 = side[0].cross(Vector3.UP)
		var c: Vector3 = middle + side[0] * side[1] * 0.5 + along * rng.randf_range(-0.5, 0.5) * (side[2] - half * 2.0 - 1.0)
		var rise := tall * rng.randf_range(0.6, 1.0)
		ruins.climb_wall(frame * (c + Vector3.UP * rise * 0.5), n, frame.basis * along, half, rise * 0.5)


## Haute-Borne: the whole tower lies against its own heap, twenty-nine degrees off.
func leaning(m: Array) -> void:
	var turn := Basis(Vector3.UP, deg_to_rad(m[3]))
	var at := Vector3(m[1], terrain.height(m[1], m[2]), m[2])
	var b := turn * Basis(Vector3.BACK, deg_to_rad(-21.0))
	ruins.place("penchee", Transform3D(b, at - Vector3.UP * 1.5), m[4], m[5])
	for t in [["tas_a", 6.5, 1.0, 1.15], ["tas_b", 11.0, -3.0, 1.1], ["tas_a", 1.0, 8.0, 0.8], ["tas_c", -5.0, -7.0, 1.3]]:
		var p: Vector3 = at + turn * Vector3(t[1], 0, t[2])
		ruins.heap(t[0], p.x, p.z, rng.randf() * TAU, t[3], m[4])
	for y in [22.0, 36.0]:
		ruins.anchors.append(at + b * Vector3(-7.4, y, 0))


func clear(p: Vector2, margin: float) -> bool:
	for r: Rect2 in footprints + world.remains.footprints:
		if r.grow(margin).has_point(p):
			return false
	for s in world.sites.list:
		for r: Rect2 in s.footprints:
			if r.grow(margin).has_point(p):
				return false
	return terrain.height(p.x, p.y) > terrain.WATER + 0.3


# ---------------------------------------------------------------- the viaduct

func line() -> void:
	for x in range(LINE[0], LINE[1] + 1, 20):
		if x in LOST:
			continue
		var broken: bool = x == LINE[0] or x == LINE[1]
		var at := Vector3(x, LINE_Y, LINE_Z)
		ruins.place("arche_rompue" if broken else "arche", Transform3D(Basis(), at), STONE, 1.1)
		if broken:
			continue
		for s: float in [-1.0, 1.0]:
			if rng.randf() < 0.8:
				flora.curtain(at + Vector3(rng.randf_range(-6, 6), 13.6, s * 4.62), Vector3(0, 0, s), rng.randf_range(2.0, 5.5), rng.randf_range(2.5, 8.5))
			flora.strand(at + Vector3(rng.randf_range(-7, 7), 13.7, s * 4.66), rng.randf_range(2, 6), Vector3(0, 0, s))
		flora.roof_garden(at + Vector3(0, DECK, 0), 9.0, 3.4, Basis(), 0.6)
		if x in [-88, -8, 52, 192]:
			flora.tree(at + Vector3(rng.randf_range(-4, 4), DECK - 0.1, rng.randf_range(-1.5, 1.5)), rng.randf_range(0.5, 0.75), false, false)
		if posmod((x - LINE[0]) / 20, 3) == 0:
			anchors.append(at + Vector3(0, 15.4, 4.4))
			anchors.append(at + Vector3(0, 15.4, -4.4))
	for x in range(LINE[0], LINE[1], 20):
		if x in LOST and x + 20 in LOST:
			# The pier left in the middle of the river, its two arches gone.
			ruins.place("pile", Transform3D(Basis(Vector3.BACK, 0.06), Vector3(x + 10, LINE_Y - 7.5, LINE_Z)), STONE, 1.4)
			continue
		var foot: float = terrain.height(x + 10, LINE_Z)
		ruins.place("pile", Transform3D(Basis(), Vector3(x + 10, LINE_Y, LINE_Z)), STONE, 1.1)
		if foot < LINE_Y - 2.6:
			ruins.place("pile", Transform3D(Basis(), Vector3(x + 10, LINE_Y - 10.0, LINE_Z)), STONE, 1.4, false)
		ruins.rubble(Vector2(x + 10, LINE_Z), Vector2(2.0, 5.0), 18)
	# Pieces of the fallen spans break the surface.
	for i in 26:
		var p := Vector2(rng.randf_range(102, 144), LINE_Z + rng.randf_range(-9, 9))
		var b := Basis.from_euler(Vector3(rng.randfn(0, 0.4), rng.randf() * TAU, rng.randfn(0, 0.4)))
		var s := rng.randf_range(1.2, 3.2)
		batch.add("bloc%d" % (rng.randi() % 4), Transform3D(b.scaled(Vector3.ONE * s), Vector3(p.x, maxf(terrain.height(p.x, p.y), terrain.WATER - 0.9) + 0.1, p.y)))
	vistas.append({"at": Vector3(98.5, LINE_Y + DECK + 0.1, LINE_Z), "name": "Le pont qui s’arrête"})


# ---------------------------------------------------------------- the roads

## [[metres from the start, point, heading], ...] every metre or so of a road of the plan.
func walk(way: Array) -> Array:
	var out := []
	var gone := 0.0
	for k in range(1, way.size()):
		var a := Vector2(way[k - 1][0], way[k - 1][1])
		var b := Vector2(way[k][0], way[k][1])
		var run := a.distance_to(b)
		for i in maxi(1, int(run)):
			out.append([gone + i, a.lerp(b, i / maxf(run, 1.0)), (b - a) / maxf(run, 0.01)])
		gone += run
	return out


func telegraph() -> void:
	var cable := StandardMaterial3D.new()
	cable.albedo_color = Color(0.09, 0.09, 0.085)
	cable.roughness = 0.8
	var roads: Array = world.atlas.plan.roads
	for n in roads.size():
		var side := 5.8 if n % 2 else -5.8
		var next := POLE_GAP * 0.5
		var before := {}                          # last pole still up: {frame, at}
		street.wires = SurfaceTool.new()
		street.wires.begin(Mesh.PRIMITIVE_TRIANGLES)
		var strung := 0
		for s in walk(roads[n]):
			if s[0] < next:
				continue
			var at: Vector2 = s[1] + s[2].orthogonal() * side
			if in_place(at) or not clear(at, 1.3) or absf(terrain.height(at.x, at.y) - terrain.height(s[1].x, s[1].y)) > 2.4:
				next = s[0] + 6.0                 # a little further
				if s[0] - before.get("s", -INF) > POLE_GAP * 1.7:
					before = {}
				continue
			next = s[0] + POLE_GAP
			var yaw := 90.0 - rad_to_deg(s[2].angle())
			var lean := Vector2(rng.randfn(0, 2.2), rng.randfn(0, 2.2))
			var fate := rng.randf()
			if fate < 0.13:                       # down, its wires with it
				lean = Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(24.0, 40.0)
			var f: Transform3D = street.leave("poteau_a" if poles % 2 else "poteau_b", at.x, at.y, yaw, lean, 0.12, 1.0, 0.0)
			poles += 1
			world.solid(f * Vector3(0, 4.0, 0), f.basis.orthonormalized(), Vector3(0.24, 8.0, 0.24))
			if fate >= 0.13:
				anchors.append(f * Vector3(0, 8.1, 0))
			if rng.randf() < 0.6:
				street.creepers(f.origin, f.basis.y.normalized(), rng.randf_range(2.0, 7.2), 0.14)
			if not before.is_empty():
				for k in 3:
					var arm := Vector3((k - 1) * 0.68, 7.72, 0)
					var a: Vector3 = before.frame * arm
					var b: Vector3 = f * arm
					if k == 1 or rng.randf() < 0.18:          # cut: the end lies in the grass
						if rng.randf() < 0.6:
							continue
						b = a.lerp(b, rng.randf_range(0.25, 0.42))
						b.y = terrain.height(b.x, b.z) + 0.03
						street.wire(a, b, -0.4)
					else:
						street.wire(a, b, rng.randf_range(0.8, 1.7), 0.016, 0.10 if k == 2 else 0.03)
					strung += 1
			before = {"frame": f, "s": s[0]}
			if strung > 11:
				hang(cable)
				strung = 0
		hang(cable)


## The wires strung since the last call, as one piece that can be put away.
func hang(cable: Material) -> void:
	street.wires.generate_normals()
	var mesh: ArrayMesh = street.wires.commit()
	street.wires = SurfaceTool.new()
	street.wires.begin(Mesh.PRIMITIVE_TRIANGLES)
	if mesh == null or mesh.get_surface_count() == 0:
		return
	var node := MeshInstance3D.new()
	node.name = "Fils"
	node.mesh = mesh
	node.material_override = cable
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	node.visibility_range_end = 340.0
	root.add_child(node)


## Inside a place that has its own furniture.
func in_place(p: Vector2) -> bool:
	if maxf(absf(p.x), absf(p.y)) < 150.0:
		return true
	for q in world.atlas.plan.places:
		if q.at.distance_to(p) < float(q.radius) * 0.9 + 3.0:
			return true
	return false


func traffic() -> void:
	var roads: Array = world.atlas.plan.roads
	for n in roads.size():
		var next := rng.randf_range(20.0, 90.0)
		for s in walk(roads[n]):
			if s[0] < next:
				continue
			next = s[0] + rng.randf_range(55.0, 150.0)
			var jam: bool = JAMS.any(func(j: Array) -> bool: return j[0] == n and s[0] > j[1] - 12.0 and s[0] < j[2] + 12.0)
			if jam or in_place(s[1]):
				continue
			var off := rng.randf_range(1.2, 2.4) if rng.randf() < 0.65 else rng.randf_range(4.6, 6.4)
			var side := -1.0 if rng.randf() < 0.5 else 1.0
			car(s[1] + s[2].orthogonal() * off * side, s[2].angle() + rng.randfn(0, 0.22) + (PI if side < 0.0 else 0.0), off > 4.0, s[1])
	for j in JAMS:
		var next := float(j[1])
		for s in walk(roads[j[0]]):
			if s[0] < next or s[0] > j[2]:
				continue
			next = s[0] + rng.randf_range(5.6, 9.5)
			if clear(s[1], 1.4):
				car(s[1] + s[2].orthogonal() * (1.7 + rng.randfn(0, 0.3)) * -j[3], (s[2] * j[3]).angle() + rng.randfn(0, 0.07), false, s[1])
			if rng.randf() < 0.4 and clear(s[1], 1.4):          # some tried the other lane
				car(s[1] + s[2].orthogonal() * (1.9 + rng.randfn(0, 0.4)) * j[3], (s[2] * j[3]).angle() + rng.randfn(0, 0.2), false, s[1])


## A wreck on the slope of the ground, with what has grown on it since (plus/epaves.gd). Its kind follows from the
## place alone, and what is drawn from `rng` does not depend on it: a new wreck never moves the others.
func car(p: Vector2, heading: float, ditch: bool, axis: Vector2) -> void:
	if not clear(p, 1.6):
		return
	var n: Vector3 = terrain.normal(p.x, p.y)
	if n.y < 0.93:
		return
	var b := Basis(Quaternion(Vector3.UP, n)) * Basis(Vector3.UP, PI * 0.5 - heading)
	if ditch:
		b = b * Basis(Vector3.BACK, rng.randf_range(-0.2, 0.2)) * Basis(Vector3.RIGHT, rng.randf_range(-0.1, 0.1))
	var own := fposmod(sin(p.x * 12.71 + p.y * 7.93) * 4153.7, 1.0)
	var kind := "epave_berline" if own < 0.50 else ("epave_camionnette" if own < 0.74 else ("epave_moto" if own < 0.86 else "epave_autobus"))
	if kind == "epave_autobus" and (ditch or not flat_for(p, heading, 4.6) or crowded(p, heading, 4.6)):
		kind = "epave_berline" if own < 0.94 else "epave_camionnette"
	if kind == "epave_autobus" and p.distance_to(axis) < BUS_ASIDE:      # one must be able to walk along the middle of the road
		p = axis + (p - axis).normalized() * BUS_ASIDE
	var long: float = {"epave_autobus": 4.5, "epave_moto": 1.1}.get(kind, 2.2)
	if not crowded(p, heading, long):
		parked.append([p, heading, long])
		var f := Transform3D(b, Vector3(p.x, terrain.height(p.x, p.y) - (0.11 if ditch else 0.03), p.y))
		wrecks.place(kind, f)
		var along := Vector2.from_angle(heading)
		for k in ([-2.6, 0.0, 2.6] if kind == "epave_autobus" else [0.0]):
			world.nav.discs.append([p.x + along.x * k, p.y + along.y * k, 2.2])
		cars += 1
		wrecks.overgrow(flora, kind, f)
	for k in 20:
		rng.randf()
	for k in 7:
		var a := rng.randf() * TAU
		var q := p + Vector2(cos(a), sin(a)) * rng.randf_range(1.3, 2.6)
		var name: String = ["fern", "dock", "nettle", "daisy"][rng.randi() % 4]
		if flora.under_count.has(name) and int(flora.under_count[name]) > 0:
			flora.seed_plant(name, q.x, q.y, rng.randf_range(0.7, 1.2))


## Is the ground a plane under something that long?
func flat_for(p: Vector2, heading: float, half: float) -> bool:
	var d := Vector2.from_angle(heading)
	var n: Vector3 = terrain.normal(p.x, p.y)
	if (n - Vector3.UP).slide(Vector3(d.x, 0, d.y)).length() > 0.045 or not clear(p, half):       # it must not lean sideways
		return false
	var y: float = terrain.height(p.x, p.y)
	for k: float in [-half, half]:
		var q := p + d * k
		if absf(terrain.height(q.x, q.y) - (y - (n.x * d.x + n.z * d.y) * k / n.y)) > 0.16:
			return false
	return true


func crowded(p: Vector2, heading: float, half: float) -> bool:
	for q in parked:
		var d := Vector2.from_angle(q[1])
		var v: Vector2 = q[0] - p
		var lean := absf(angle_difference(q[1], heading))
		var wide: float = 2.1 + sin(minf(lean, PI - lean)) * half
		if absf(v.dot(d)) < half + q[2] + 0.35 and absf(v.dot(d.orthogonal())) < wide:
			return true
	return false


## What the world adds once explore.gd has numbered its own look-outs.
func finish() -> void:
	world.vistas.append_array(vistas)
