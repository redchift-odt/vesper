extends RefCounted
## Farms that the meadows took back: a few stone walls, a gable, a chimney, by the side of the old roads. They give
## the plains something to walk to between two places. Seen as a place by flora.mark_places (footprints, clearings).

const APART := 165.0          # metres between two farms
const MOST := 16

var key := "remains"
var world
var terrain
var footprints: Array = []
var clearings: Array = []
var anchors: Array[Vector3] = []
var farms: Array = []         # {at: Vector2, yaw, size: Vector2, seed}
var house := Basis()          # axes of the farm being built
var rng := RandomNumberGenerator.new()
var batch = preload("res://friches/batch.gd").new()


## Pick the spots along the roads, always the same ones.
func plan(owner) -> void:
	world = owner
	terrain = owner.terrain
	rng.seed = 1311
	var atlas = owner.atlas
	for line: Array in atlas.plan.roads + atlas.plan.trails:
		for k in range(1, line.size()):
			var a := Vector2(line[k - 1][0], line[k - 1][1])
			var c := Vector2(line[k][0], line[k][1])
			var run := a.distance_to(c)
			for step in range(1, maxi(2, int(run / 24.0))):
				if farms.size() >= MOST:
					return
				var way := (c - a) / maxf(run, 0.1)
				var side := 1.0 if rng.randf() < 0.5 else -1.0
				var at := a + way * step * 24.0 + way.orthogonal() * side * rng.randf_range(17.0, 34.0)
				if not fits(at, atlas):
					continue
				var yaw := roundf(way.angle() / (PI * 0.5)) * PI * 0.5 + rng.randf_range(-0.12, 0.12)
				var size := Vector2(rng.randf_range(9.0, 13.0), rng.randf_range(5.6, 7.2))
				farms.append({"at": at, "yaw": yaw, "size": size, "seed": rng.randi()})
				var wide := Vector2(absf(cos(yaw)) * size.x + absf(sin(yaw)) * size.y, absf(sin(yaw)) * size.x + absf(cos(yaw)) * size.y)
				footprints.append(Rect2(at - wide * 0.5, wide))
				clearings.append([Vector3(at.x, at.y, 11.0), 0.3])


func fits(at: Vector2, atlas) -> bool:
	if maxf(absf(at.x), absf(at.y)) > 940.0 or maxf(absf(at.x), absf(at.y)) < 210.0:
		return false
	if atlas.share("meadow", at.x, at.y) + atlas.share("highland", at.x, at.y) * 0.6 < 0.7:
		return false
	for f in farms:
		if f.at.distance_to(at) < APART:
			return false
	for p in atlas.plan.places:
		if p.at.distance_to(at) < float(p.radius) + 75.0:
			return false
	var low := INF
	var high := -INF
	for k in 9:
		var q := at + Vector2.from_angle(k * TAU / 8.0) * (7.0 if k < 8 else 0.0)
		var h: float = terrain.height(q.x, q.y)
		low = minf(low, h)
		high = maxf(high, h)
	return high - low < 1.7 and low > terrain.WATER + 1.6


func build() -> void:
	var stone: ShaderMaterial = world.shader("masonry")
	for name in ["skin", "skin_n"]:
		stone.set_shader_parameter(name, terrain.skin.get_shader_parameter(name))
	var cube := BoxMesh.new()
	batch.define("stone", cube, stone, {"custom": true, "chunk": 64.0, "range": 900.0})
	batch.define("rubble", cube, stone, {"custom": true, "chunk": 64.0, "range": 160.0})
	batch.define("beam", cube, world.materials.wood, {"range": 260.0, "chunk": 64.0})
	for f in farms:
		farm(f)
	var root := Node3D.new()
	root.name = "Remains"
	world.add_child(root)
	batch.flush(root)
	world.flora.flush(root)
	print("remains: %d fermes %s" % [farms.size(), farms.slice(0, 9).map(func(f: Dictionary) -> Vector2: return f.at.round())])


func farm(f: Dictionary) -> void:
	rng.seed = f.seed
	var turn := Basis(Vector3.UP, -f.yaw)
	house = turn
	var half: Vector2 = f.size * 0.5
	var ground: float = terrain.height(f.at.x, f.at.y)
	var origin := Vector3(f.at.x, ground, f.at.y)
	var tint := Color(rng.randf_range(0.92, 1.12), rng.randf_range(0.88, 1.0), rng.randf_range(0.76, 0.92))
	var full := rng.randf_range(2.9, 3.7)
	var noise := FastNoiseLite.new()
	noise.seed = f.seed % 10000
	noise.frequency = 0.21
	# Four walls: long, gable, long, gable. One of them came down, another half.
	var fallen := rng.randi() % 4
	var broken := (fallen + 1 + rng.randi() % 2) % 4
	var corners := [Vector2(-half.x, -half.y), Vector2(half.x, -half.y), Vector2(half.x, half.y), Vector2(-half.x, half.y)]
	for w in 4:
		var a: Vector2 = corners[w]
		var c: Vector2 = corners[(w + 1) % 4]
		var gable: bool = w % 2 == 1
		var health := 0.28 if w == fallen else (0.62 if w == broken else 1.0)
		wall(origin, turn, a, c, full, gable, health, noise, w * 40.0, tint)
	if fallen % 2 == 0 or rng.randf() < 0.7:
		chimney(origin, turn, Vector2((half.x - 0.9) * (1.0 if fallen != 1 else -1.0), 0.0), full + rng.randf_range(2.6, 3.8), tint)
	# What fell lies around, half buried; a few beams remember the roof.
	for i in 34:
		var p := Vector2(rng.randf_range(-1.0, 1.0) * (half.x + 2.4), rng.randf_range(-1.0, 1.0) * (half.y + 2.4))
		stray(origin + turn * Vector3(p.x, 0, p.y), rng.randf_range(0.25, 0.75), tint)
	for i in rng.randi_range(2, 4):
		var p: Vector3 = origin + turn * Vector3(rng.randf_range(-0.7, 0.7) * half.x, 0, rng.randf_range(-0.3, 0.3) * half.y)
		p.y = terrain.height(p.x, p.z) + rng.randf_range(0.2, 0.9)
		var b := turn * Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randf_range(-0.42, 0.42))
		batch.add("beam", Transform3D(b * Basis.from_scale(Vector3(0.2, 0.22, rng.randf_range(3.0, 5.2))), p))
	# Nettles and brambles love old walls.
	var flora = world.flora
	for i in 5:
		var p: Vector3 = origin + turn * Vector3(rng.randf_range(-0.7, 0.7) * half.x, 0, rng.randf_range(-0.6, 0.6) * half.y)
		p.y = terrain.height(p.x, p.z) - 0.05
		if i < 2:
			flora.bush(p, rng.randf_range(0.6, 1.0))
		else:
			for k in 6:
				flora.seed_plant(["nettle", "fern", "hogweed"][i - 2], p.x + rng.randf_range(-1.4, 1.4), p.z + rng.randf_range(-1.4, 1.4), rng.randf_range(0.8, 1.35))


func wall(origin: Vector3, turn: Basis, a: Vector2, c: Vector2, full: float, gable: bool, health: float, noise: FastNoiseLite, shift: float, tint: Color) -> void:
	var length := a.distance_to(c)
	var way := (c - a) / length
	var basis := turn * Basis(Vector3(way.x, 0, way.y), Vector3.UP, Vector3(-way.y, 0, way.x))
	var count := maxi(3, roundi(length / 0.55))
	var wide := length / count
	var hole := rng.randi_range(3, count - 5) if count > 9 else -9
	var tops := PackedFloat32Array()
	for i in count:
		var u := (i + 0.5) / count
		var top := full + ((1.0 - absf(u * 2.0 - 1.0)) * 2.3 if gable else 0.0)
		var bite := smoothstep(-0.35, 0.5, noise.get_noise_1d(shift + u * length))
		var corner := smoothstep(0.32, 0.5, absf(u - 0.5))
		top *= clampf(health * lerpf(0.35, 1.05, maxf(bite, corner * health)), 0.12, 1.0)
		tops.append(top)
	# Stones fall in slopes, not in battlements.
	for pass_ in 2:
		for i in range(1, count):
			tops[i] = minf(tops[i], tops[i - 1] + 0.38)
		for i in range(count - 2, -1, -1):
			tops[i] = minf(tops[i], tops[i + 1] + 0.38)
	for i in count:
		tops[i] *= rng.randf_range(0.965, 1.0)
	for i in count:
		var top := tops[i]
		var from := 0.0
		if not gable and (i == hole or i == hole + 1):
			# A doorway: only its lintel, when both sides still carry it.
			if minf(tops[maxi(hole - 1, 0)], tops[mini(hole + 2, count - 1)]) > 2.5:
				from = 2.15
				top = maxf(top, 2.6)
			else:
				continue
		elif (i == hole - 2 or i == hole + 4) and top > 2.6 and not gable:
			course(origin, basis, a + way * wide * (i + 0.5), wide, 0.0, 1.05, tint)
			from = 1.95
		course(origin, basis, a + way * wide * (i + 0.5), wide, from, top, tint)
	# Ivy on the outside of the best walls.
	if health > 0.6:
		var middle := (a + c) * 0.5
		var out := basis.z if (turn * Vector3(middle.x, 0, middle.y)).dot(basis.z) > 0.0 else -basis.z
		var tall := full * health * 0.9
		var at: Vector3 = origin + turn * Vector3(middle.x, 0, middle.y) + out * 0.34 + basis.x * rng.randf_range(-0.25, 0.25) * length
		at.y += tall * 0.5
		if rng.randf() < 0.8:
			world.flora.wall_ivy(at, out, length * rng.randf_range(0.3, 0.55), tall)


## One column of the wall between two heights, in uneven blocks, solid as a whole.
func course(origin: Vector3, basis: Basis, at: Vector2, wide: float, from: float, top: float, tint: Color) -> void:
	if top - from < 0.15:
		return
	var turn := basis * Basis(Vector3.UP, rng.randf_range(-0.015, 0.015))
	var spot: Vector3 = origin + house * Vector3(at.x, 0, at.y)
	var ground: float = terrain.height(spot.x, spot.z)
	var y := from - (0.5 if from == 0.0 else 0.0)
	while y < top - 0.02:
		var tall := minf(rng.randf_range(0.6, 1.1), top - y)
		var deep := 0.56 + rng.randf_range(-0.03, 0.04)
		var p := Vector3(spot.x, ground + y + tall * 0.5, spot.z) + basis.z * rng.randf_range(-0.02, 0.02)
		batch.add("stone", Transform3D(turn * Basis.from_scale(Vector3(wide + 0.015, tall + 0.01, deep)), p), Color(tint, ground))
		y += tall
	world.solid(Vector3(spot.x, ground + (from + top) * 0.5 - 0.1, spot.z), basis, Vector3(wide, top - from + 0.2, 0.56))


func chimney(origin: Vector3, turn: Basis, at: Vector2, tall: float, tint: Color) -> void:
	var p: Vector3 = origin + turn * Vector3(at.x, 0, at.y)
	var ground: float = terrain.height(p.x, p.z)
	var y := -0.4
	while y < tall:
		var step := minf(rng.randf_range(0.7, 1.1), tall - y + 0.01)
		var wide := lerpf(1.7, 0.95, smoothstep(1.6, 3.2, y))
		batch.add("stone", Transform3D(turn * Basis.from_scale(Vector3(wide * 0.8, step + 0.01, wide)), Vector3(p.x, ground + y + step * 0.5, p.z)), Color(tint, ground))
		y += step
	batch.add("stone", Transform3D(turn * Basis.from_scale(Vector3(0.95, 0.16, 1.15)), Vector3(p.x, ground + tall, p.z)), Color(tint, ground))
	world.solid(Vector3(p.x, ground + tall * 0.5, p.z), turn, Vector3(0.95, tall, 1.15))
	anchors.append(Vector3(p.x, ground + tall, p.z))


func stray(p: Vector3, size: float, tint: Color) -> void:
	p.y = terrain.height(p.x, p.z) + size * 0.12
	var b := Basis.from_euler(Vector3(rng.randf_range(-0.6, 0.6), rng.randf() * TAU, rng.randf_range(-0.6, 0.6)))
	batch.add("rubble", Transform3D(b * Basis.from_scale(Vector3(size, size * rng.randf_range(0.5, 0.8), size * rng.randf_range(0.6, 1.0))), p), Color(tint, p.y - 0.6))
