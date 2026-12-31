extends RefCounted
## Where creatures may walk on the great map, and the way from one point to another.
## A 4 m grid over the 2 km, plus a 16 m one for long journeys: the search then never holds a frame.
## Cells carry the number of the open country they belong to, so a place out of reach is known at once.

const CELL := 4.0
const SIDE := 512
const HALF := 256
const WIDE := 4                    # small cells across a wide one
const ROOM := 128                  # wide cells across the map
const NOWHERE := Vector2i(9999, 9999)
const WADE := 1.5                  # metres of water a beast still walks through
const LONG := 60                   # small cells: beyond, the wide grid leads the way

var grid := AStarGrid2D.new()
var wide := AStar2D.new()
var solid := PackedByteArray()     # 1: nobody walks there
var part := PackedInt32Array()     # open country of every cell, 0 where solid
var post := PackedInt32Array()     # small cell standing for each wide one, -1 when closed
var terrain
var job := -1
var rects: Array = []              # buildings, already enlarged
var discs: Array = []              # [x, z, radius]: trunks, forbidden rounds


func setup(owner) -> void:
	terrain = owner
	grid.region = Rect2i(-HALF, -HALF, SIDE, SIDE)
	grid.cell_size = Vector2(CELL, CELL)
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	grid.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE


## Start working the map out on another thread, once buildings and trunks are known.
func start() -> void:
	job = WorkerThreadPool.add_task(survey, true, "nav")


func ready() -> void:
	if job >= 0:
		WorkerThreadPool.wait_for_task_completion(job)
		job = -1


func survey() -> void:
	solid.resize(SIDE * SIDE)
	part.resize(SIDE * SIDE)
	post.resize(ROOM * ROOM)
	var h: PackedFloat32Array = terrain.heights
	var row: int = terrain.width
	var drowned: float = terrain.WATER - WADE
	var wet: float = terrain.WATER - 0.5
	var last := SIDE - 3
	for j in SIDE:
		for i in SIDE:
			var c := j * SIDE + i
			if i < 2 or j < 2 or i > last or j > last:
				solid[c] = 1
				continue
			var k := (j * 4 + 2) * row + i * 4 + 2
			if h[k] < drowned:
				solid[c] = 1
				continue
			var a := h[k + 2] - h[k - 2]
			var b := h[k + 2 * row] - h[k - 2 * row]
			solid[c] = 1 if a * a + b * b > 12.0 else 0
	for r: Rect2 in rects:
		var x0 := maxi(ceili(r.position.x / CELL - 0.5) + HALF, 0)
		var x1 := mini(floori(r.end.x / CELL - 0.5) + HALF, SIDE - 1)
		for j in range(maxi(ceili(r.position.y / CELL - 0.5) + HALF, 0), mini(floori(r.end.y / CELL - 0.5) + HALF, SIDE - 1) + 1):
			for i in range(x0, x1 + 1):
				solid[j * SIDE + i] = 1
	for d in discs:
		var reach: float = d[2]
		var x0 := maxi(ceili((d[0] - reach) / CELL - 0.5) + HALF, 0)
		var x1 := mini(floori((d[0] + reach) / CELL - 0.5) + HALF, SIDE - 1)
		for j in range(maxi(ceili((d[1] - reach) / CELL - 0.5) + HALF, 0), mini(floori((d[1] + reach) / CELL - 0.5) + HALF, SIDE - 1) + 1):
			for i in range(x0, x1 + 1):
				if Vector2((i - HALF + 0.5) * CELL - d[0], (j - HALF + 0.5) * CELL - d[1]).length() < reach:
					solid[j * SIDE + i] = 1
	label()
	grid.update()
	for j in SIDE:
		var from := -1
		for i in SIDE + 1:
			var closed: bool = i < SIDE and solid[j * SIDE + i] == 1
			if closed and from < 0:
				from = i
			elif not closed and from >= 0:
				grid.fill_solid_region(Rect2i(from - HALF, j - HALF, i - from, 1), true)
				from = -1
		# They would rather keep their bellies dry.
		var bath := -1
		for i in SIDE + 1:
			var deep: bool = i < SIDE and solid[j * SIDE + i] == 0 and h[(j * 4 + 2) * row + i * 4 + 2] < wet
			if deep and bath < 0:
				bath = i
			elif not deep and bath >= 0:
				grid.fill_weight_scale_region(Rect2i(bath - HALF, j - HALF, i - bath, 1), 2.5)
				bath = -1
	posts()


## Number the open countries: cells that touch by a side share a number.
func label() -> void:
	var up := PackedInt32Array([0])
	for j in SIDE:
		for i in SIDE:
			var c := j * SIDE + i
			if solid[c] == 1:
				part[c] = 0
				continue
			var a := part[c - 1] if i > 0 else 0
			var b := part[c - SIDE] if j > 0 else 0
			if a == 0 and b == 0:
				part[c] = up.size()
				up.append(up.size())
			elif a == 0 or b == 0 or a == b:
				part[c] = maxi(a, b)
			else:
				while up[a] != a:
					a = up[a]
				while up[b] != b:
					b = up[b]
				up[maxi(a, b)] = mini(a, b)
				part[c] = mini(a, b)
	# Roots always have the lowest number, so one pass settles them all.
	for k in up.size():
		up[k] = up[up[k]]
	for c in SIDE * SIDE:
		part[c] = up[part[c]]


## One small cell stands for each wide one; neighbours are linked when they belong together.
func posts() -> void:
	wide.reserve_space(ROOM * ROOM)
	for b in ROOM:
		for a in ROOM:
			var best := -1
			var near := 99.0
			var free := 0
			for j in WIDE:
				for i in WIDE:
					var c := (b * WIDE + j) * SIDE + a * WIDE + i
					if solid[c] == 1:
						continue
					free += 1
					var d := absf(i - 1.5) + absf(j - 1.5)
					if d < near:
						near = d
						best = c
			post[b * ROOM + a] = best
			if best >= 0:
				# Crowded ground is a little longer to cross.
				wide.add_point(b * ROOM + a, Vector2(best % SIDE, best / SIDE), 1.0 + (WIDE * WIDE - free) * 0.06)
	for b in ROOM:
		for a in ROOM:
			var from := b * ROOM + a
			if post[from] < 0:
				continue
			for d: Vector2i in [Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1), Vector2i(-1, 1)]:
				var x := a + d.x
				var z := b + d.y
				if x < 0 or x >= ROOM or z >= ROOM:
					continue
				var to := z * ROOM + x
				if post[to] < 0 or part[post[to]] != part[post[from]]:
					continue
				if d.x != 0 and d.y != 0:
					if post[b * ROOM + x] < 0 or post[z * ROOM + a] < 0:
						continue
				elif not door(a, b, d):
					continue
				wide.connect_points(from, to)


## Can one step from this wide cell into the next one?
func door(a: int, b: int, d: Vector2i) -> bool:
	for k in WIDE:
		var i := a * WIDE + (WIDE - 1 if d.x else k)
		var j := b * WIDE + (k if d.x else WIDE - 1)
		if solid[j * SIDE + i] == 0 and solid[(j + d.y) * SIDE + i + d.x] == 0:
			return true
	return false


# ---------------------------------------------------------------- questions of the game

func cell(p: Vector3) -> Vector2i:
	return Vector2i(clampi(floori(p.x / CELL), -HALF, HALF - 1), clampi(floori(p.z / CELL), -HALF, HALF - 1))


func index(c: Vector2i) -> int:
	return (c.y + HALF) * SIDE + c.x + HALF


func walkable(p: Vector3) -> bool:
	if job >= 0:
		ready()
	return solid[index(cell(p))] == 0


## Closest free cell within `reach` cells (NOWHERE if none).
func free_cell(c: Vector2i, reach := 3) -> Vector2i:
	if solid[index(c)] == 0:
		return c
	for r in range(1, reach + 1):
		for dx in range(-r, r + 1):
			for dz in range(-r, r + 1):
				if maxi(absi(dx), absi(dz)) != r:
					continue
				var n := c + Vector2i(dx, dz)
				if grid.region.has_point(n) and solid[index(n)] == 0:
					return n
	return NOWHERE


## Path of world points from a to b (empty when unreachable). An end that falls on a blocked cell
## (a wall, the great tree) snaps to the nearest free cell within 12 m; the camp and the village are
## far wider than that, so they stay out of reach.
func route(a: Vector3, b: Vector3) -> PackedVector3Array:
	ready()
	var out := PackedVector3Array()
	var from := free_cell(cell(a))
	var to := free_cell(cell(b))
	if from == NOWHERE or to == NOWHERE or part[index(from)] != part[index(to)]:
		return out
	var stops := [from]
	if maxi(absi(from.x - to.x), absi(from.y - to.y)) > LONG:
		stops.append_array(stages(from, to))
	stops.append(to)
	for s in stops.size() - 1:
		var cells := grid.get_id_path(stops[s], stops[s + 1])
		for k in range(0 if s == 0 else 1, cells.size()):
			var x := (cells[k].x + 0.5) * CELL
			var z := (cells[k].y + 0.5) * CELL
			out.append(Vector3(x, terrain.height(x, z), z))
	return out


## Halts of a long journey, about a hundred metres apart.
func stages(from: Vector2i, to: Vector2i) -> Array:
	var out := []
	var a := room(from)
	var b := room(to)
	if a < 0 or b < 0:
		return out
	var way := wide.get_id_path(a, b)
	for k in range(6, way.size() - 4, 6):
		var c := post[way[k]]
		out.append(Vector2i(c % SIDE - HALF, c / SIDE - HALF))
	return out


func room(c: Vector2i) -> int:
	var k := (c.y + HALF) / WIDE * ROOM + (c.x + HALF) / WIDE
	return k if post[k] >= 0 and part[post[k]] == part[index(c)] else -1


## A trunk or a wall that appeared after the survey.
func close(x: float, z: float, radius: float) -> void:
	ready()
	var lo := cell(Vector3(x - radius, 0, z - radius))
	var hi := cell(Vector3(x + radius, 0, z + radius))
	for j in range(lo.y, hi.y + 1):
		for i in range(lo.x, hi.x + 1):
			if Vector2((i + 0.5) * CELL - x, (j + 0.5) * CELL - z).length() < radius:
				solid[index(Vector2i(i, j))] = 1
				grid.set_point_solid(Vector2i(i, j), true)
