extends RefCounted
## The bridges of the great map, where its roads and trails meet the water (atlas/plan.json): a concrete
## road bridge that the ivy is pulling down, and boards laid on the mud along the trail of Les Serres. The
## footbridge over the gorge is a model of Le Barrage (sites/barrage.gd, barrage_pont of works_dam.py): here is
## only what carries the feet, because beasts and hunters cross it whether the place is built or not.

const WIDE := 7.6             # the old road
const BOARD := 0.27           # metres from one plank to the next
# Deck of the footbridge, from ledge to ledge, and its sag: the numbers of footbridge() in works_dam.py.
const DECK := [Vector3(34.15, 12.96, -687.13), Vector3(59.35, 16.69, -702.84), 1.05]

var world
var terrain
var rng := RandomNumberGenerator.new()
var batch = preload("res://friches/batch.gd").new()     # what stands far from the city and stays in sight
var marshes := {}             # trails whose boards are already laid


func build(owner) -> void:
	world = owner
	terrain = owner.terrain
	rng.seed = 733
	var cube := BoxMesh.new()
	batch.define("plank", cube, world.materials.wood, {"range": 190.0, "chunk": 32.0})
	for b in world.atlas.plan.bridges:
		var from := Vector3(b.from[0], b.y[0], b.from[1])
		var to := Vector3(b.to[0], b.y[1], b.to[1])
		var bed := INF
		for k in 9:
			var p := from.lerp(to, k / 8.0)
			bed = minf(bed, terrain.height(p.x, p.z))
		if bed > minf(from.y, to.y) - 1.2:
			boards(int(b.line))
		elif b.kind == "road":
			road(from, to)
		else:
			deck(DECK[0], DECK[1], DECK[2])
	var root := Node3D.new()
	root.name = "Spans"
	world.add_child(root)
	batch.flush(root)


## Frame looking along a span: x across, y up, z ahead.
func heading(from: Vector3, to: Vector3) -> Basis:
	var z := (to - from).normalized()
	var x := Vector3.UP.cross(z).normalized()
	return Basis(x, z.cross(x), z)


func block(key: String, at: Vector3, basis: Basis, size: Vector3, custom := Color(0, 0, 0, 0)) -> void:
	world.batch.add(key, Transform3D(basis * Basis.from_scale(size), at), custom)


# ---------------------------------------------------------------- the road bridge (goes with the old city)

func road(from: Vector3, to: Vector3) -> void:
	var flat := Vector3(to.x - from.x, 0, to.z - from.z).normalized()
	from -= flat * 2.4
	to += flat * 2.4
	from.y = terrain.height(from.x, from.z) + 0.03
	to.y = terrain.height(to.x, to.z) + 0.03
	var length := from.distance_to(to)
	var top := func(t: float) -> Vector3: return from.lerp(to, t) + Vector3.UP * 0.45 * sin(t * PI)
	var count := 5
	for k in count:
		# Each slab has settled in its own way, by a few centimetres.
		var a: Vector3 = top.call(k / float(count))
		var c: Vector3 = top.call((k + 1) / float(count))
		var b := heading(a, c) * Basis(Vector3.BACK, rng.randf_range(-0.012, 0.012))
		var size := Vector3(WIDE, 0.7, a.distance_to(c) + 0.04)
		var middle := (a + c) * 0.5 - b.y * 0.35
		block("concrete", middle, b, size, Color(0.52, 0.5, 0.46, 1.25))
		world.solid(middle, b, size)
		for side in [-1.0, 1.0]:
			var edge: Vector3 = middle + b.x * side * (WIDE * 0.5 - 0.14) + b.y * 0.35
			# Girder under the edge, kerb, then a parapet that has lost pieces.
			block("concrete", middle + b.x * side * (WIDE * 0.5 - 0.5) - b.y * 0.8, b, Vector3(0.5, 1.0, size.z), Color(0.5, 0.48, 0.45, 1.2))
			block("concrete", edge + b.y * 0.1, b, Vector3(0.28, 0.2, size.z), Color(0.55, 0.53, 0.5, 0.2))
			var z := -size.z * 0.5
			while z < size.z * 0.5 - 0.5:
				var piece := minf(rng.randf_range(1.6, 3.0), size.z * 0.5 - z)
				if rng.randf() < 0.74:
					var tall := rng.randf_range(0.72, 0.92)
					var at: Vector3 = edge + b.z * (z + piece * 0.5) + b.y * (0.2 + tall * 0.5)
					block("concrete", at, b * Basis(Vector3.BACK, rng.randf_range(-0.05, 0.05)), Vector3(0.2, tall, piece - 0.08), Color(0.56, 0.54, 0.5, 1.3))
					world.solid(at, b, Vector3(0.22, tall, piece))
				z += piece
			var out: Vector3 = b.x * side
			world.flora.curtain(edge + out * 0.2 + b.y * 0.1, out, size.z * rng.randf_range(0.5, 0.95), rng.randf_range(1.6, 3.4))
		world.flora.roof_garden(middle + b.y * 0.35, WIDE * 0.5 - 0.5, size.z * 0.48, b, 0.55)
		if k > 0:
			var foot: float = terrain.height(a.x, a.z) - 0.8
			var tall: float = a.y - 0.7 - foot
			if tall > 1.0:
				var at := Vector3(a.x, foot + tall * 0.5, a.z)
				var pier := heading(Vector3(from.x, 0, from.z), Vector3(to.x, 0, to.z))
				block("concrete", at, pier, Vector3(WIDE - 1.2, tall, 1.1), Color(0.5, 0.48, 0.44, 2.3))
				block("concrete", at + Vector3.UP * (tall * 0.5 - 0.3), pier, Vector3(WIDE - 0.3, 0.6, 1.6), Color(0.52, 0.5, 0.46, 1.2))
				world.solid(at, pier, Vector3(WIDE - 1.2, tall, 1.1))
	print("spans: pont routier de %d m" % roundi(length))


# ---------------------------------------------------------------- the footbridge

## Solid planks and hand ropes, nothing to see.
func deck(from: Vector3, to: Vector3, sag: float) -> void:
	var parts := 12
	var at := func(t: float) -> Vector3: return from.lerp(to, t) - Vector3.UP * sag * 4.0 * t * (1.0 - t)
	for k in parts:
		var a: Vector3 = at.call(k / float(parts))
		var c: Vector3 = at.call((k + 1) / float(parts))
		var b := heading(a, c)
		var size := Vector3(1.76, 0.1, a.distance_to(c) + 0.06)
		world.solid((a + c) * 0.5 - b.y * 0.05, b, size)
		for side in [-1.0, 1.0]:
			world.solid((a + c) * 0.5 + b.x * side * 0.95 + Vector3.UP * 0.5, b, Vector3(0.06, 1.0, size.z))


# ---------------------------------------------------------------- boards on the mud

## Wherever the trail comes down to the level of the marsh. The ground carries the walker, not the wood.
func boards(line: int) -> void:
	if marshes.has(line):
		return
	marshes[line] = true
	var way: Array = world.atlas.plan.trails[line]
	var left := 0.0
	for k in way.size() - 1:
		var a := Vector2(way[k][0], way[k][1])
		var c := Vector2(way[k + 1][0], way[k + 1][1])
		var along := (c - a).normalized()
		var length := a.distance_to(c)
		while left < length:
			var p := a + along * left
			left += BOARD * 1.12
			var h: float = terrain.height(p.x, p.y)
			if h > terrain.WATER + 0.72 or h < terrain.WATER + 0.1 or rng.randf() < 0.13:
				continue
			var up: Vector3 = terrain.normal(p.x, p.y)
			var ahead := Vector3(along.x, 0, along.y)
			ahead = (ahead - up * ahead.dot(up)).normalized()
			var b := Basis(up.cross(ahead), up, ahead) * Basis(Vector3.UP, rng.randf_range(-0.09, 0.09)) * Basis(Vector3.BACK, rng.randf_range(-0.05, 0.05))
			var size := Vector3(rng.randf_range(1.25, 1.6), 0.05, rng.randf_range(0.2, 0.26))
			batch.add("plank", Transform3D(b * Basis.from_scale(size), Vector3(p.x, h + rng.randf_range(0.0, 0.025), p.y)))
		left -= length
