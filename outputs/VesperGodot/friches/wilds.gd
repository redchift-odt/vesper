extends RefCounted
## Wild plants of the country, outside the old city. Trees, bushes, rocks and dead wood were placed
## beforehand (models/plants/woods.bin, see plants_world.py); ferns, flowers, heather and reeds are sown
## by meadow.gd. Both are worked out sector by sector on the worker threads, long before the player
## arrives, then handed to the graphics card a few at a time. Beyond a hundred metres every tree of the
## map is a picture lit like a real one (impostor.gdshader), so a forest never turns into a bare hill.

const SECTOR := 64.0
const ACROSS := 32                   # sectors across the map
const HALF := 1024.0
const STRIDE := 12                   # floats of a transform
## A plant is filed in cells matching how far its level of detail is seen: [largest reach, cells across a sector].
const TIERS := [[56.0, 4], [150.0, 2], [1000.0, 1]]
const AHEAD := 60.0                  # metres of notice given to the worker threads
const SOLID := 96.0                  # trunks and rocks are solid within this distance
const BUDGET := 1500                 # microseconds a frame spent on new plants
const LEAVE := 24                    # batches handed back each frame
const JOBS := 6                      # sectors being worked out at the same time
const FAR_CHUNK := 4                 # sectors across one block of distant trees

var world
var terrain
var flora
var meadow = preload("res://friches/meadow.gd").new()
var scenario: RID
var space: RID
var sectors := {}                    # Vector2i -> sector (see open)
var order: Array = []                # sectors close enough to matter, nearest first
var eye := Vector2(INF, INF)
var reach := 230.0                   # how far the plants of a sector are seen
var turn := 0                        # round-robin over `order`
var starts := PackedInt32Array()     # first seed of every sector
var seeds := PackedByteArray()       # 8 bytes each: x u16, z u16, kind, size, turn, chance
var stock := {}                      # kind -> levels: {mesh, reach, from, shadow, tier}
var shapes := {}                     # collision shapes by size
var hulls := {}                      # rock kinds -> points of their hull
var distant: Array = []              # nodes of the far trees
var leaving: Array = []              # batches of the sectors left behind, handed back a few at a time
var landed := {}                     # sectors whose trunks and grapple points are filed


func setup(owner) -> void:
	world = owner
	terrain = owner.terrain
	flora = owner.flora
	scenario = owner.get_world_3d().scenario
	space = owner.get_world_3d().space
	meadow.setup(owner)
	for key in flora.kinds:
		learn(key)
	# Rocks are costly to wrap: do it while the curtain is down.
	for key: String in stock:
		if key.begins_with("rock") or key in ["log0", "pole0", "stump0", "stub0"]:
			hulls[key] = stock[key][-1].mesh.create_convex_shape(true, false).points


## Levels of detail of a plant, as flora.kind() declared them.
func learn(key: String) -> void:
	var levels := []
	var name := key.trim_suffix("_wood").trim_suffix("_leaf")
	var tree: bool = flora.TREES.has(name) and (key.ends_with("_wood") or key.ends_with("_leaf"))
	for l in flora.kinds[key].lods:
		if tree and flora.pictures and l.from.x >= flora.far_range(name).x - 1.0:
			continue          # beyond, the trees of the country are pictures
		var tier := 0
		while l.to.y > TIERS[tier][0]:
			tier += 1
		levels.append({"mesh": l.mesh, "reach": l.to.y, "from": l.from.x, "shadow": l.shadow, "tier": tier, "tall": l.mesh.get_aabb().get_center().length() * 1.3})
	stock[key] = levels


func read_seeds() -> void:
	if not FileAccess.file_exists(flora.WOODS):
		push_warning("wilds: woods.bin manque (outputs/Blender/friches/plants_world.py)")
		return
	var raw := FileAccess.get_file_as_bytes(flora.WOODS)
	var data := raw.slice(4).decompress(raw.decode_s32(0), FileAccess.COMPRESSION_DEFLATE)
	var head := 4 + (ACROSS * ACROSS + 1) * 4
	starts = data.slice(4, head).to_int32_array()
	seeds = data.slice(head)


## Calls back (kind name, x, z, size, yaw, chance) for each seed of a sector that may stand there.
func each(sector: int, call: Callable) -> void:
	if starts.is_empty():
		return
	for i in range(starts[sector], starts[sector + 1]):
		var o := i * 8
		var x := seeds.decode_u16(o) / 32.0 - HALF
		var z := seeds.decode_u16(o + 2) / 32.0 - HALF
		var kind: String = flora.WILD[seeds[o + 4]]
		if flora.taken(x, z, kind in flora.TALL):
			continue
		call.call(kind, x, z, seeds[o + 5] / 100.0, seeds[o + 6] / 255.0 * TAU, seeds[o + 7] / 255.0)


## Every tree of the country: x, z, radius (navigation), and its picture for the distance.
func survey() -> Array[Vector3]:
	var out: Array[Vector3] = []
	var blocks := {}
	for s in ACROSS * ACROSS:
		var block := Vector2i(s % ACROSS / FAR_CHUNK, s / ACROSS / FAR_CHUNK)
		each(s, func(kind: String, x: float, z: float, size: float, yaw: float, chance: float) -> void:
			if not kind in flora.TALL:
				return
			var t: Array = flora.tree_of(kind, chance)
			out.append(Vector3(x, z, size * t[1] * flora.TREES[t[0]].trunk + 0.8))
			file_far(blocks, block, t[0], Vector3(x, terrain.height(x, z) - 0.15, z), size * t[1], yaw, chance, flora.far_range(t[0])))
	raise_far(blocks)
	raise_standing()
	return out


# ---------------------------------------------------------------- trees of the distance

func file_far(blocks: Dictionary, block: Vector2i, name: String, foot: Vector3, size: float, yaw: float, chance: float, from: Vector2) -> void:
	if flora.pictures == null:
		return
	var spec: Dictionary = flora.pictures.trees.get(name, {})
	if spec.is_empty():
		return
	if not blocks.has(block):
		blocks[block] = PackedFloat32Array()
	var c := cos(yaw) * size
	var s := sin(yaw) * size
	blocks[block].append_array([c, 0, s, foot.x, 0, size, 0, foot.y, -s, 0, c, foot.z,
		spec.layer, chance, from.x, from.y])


## Trees set by the city and the places: they keep their own meshes much further, then turn to pictures too.
func raise_standing() -> void:
	var blocks := {}
	for t in flora.standing:
		var block := Vector2i(floori((t[1].x + HALF) / SECTOR / FAR_CHUNK), floori((t[1].z + HALF) / SECTOR / FAR_CHUNK))
		file_far(blocks, block, t[0], t[1], t[2], t[3], 0.5, Vector2(380.0, 440.0))
	flora.standing.clear()
	raise_far(blocks)


func raise_far(blocks: Dictionary) -> void:
	if flora.pictures == null:
		return
	for block in blocks:
		var list: PackedFloat32Array = blocks[block]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = flora.pictures.mesh
		mm.instance_count = list.size() / 16
		mm.buffer = list
		var node := MultiMeshInstance3D.new()
		node.multimesh = mm
		node.material_override = flora.pictures.material
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		var low := Vector3.INF
		var high := -Vector3.INF
		for i in range(0, list.size(), 16):
			var p := Vector3(list[i + 3], list[i + 7], list[i + 11])
			low = low.min(p)
			high = high.max(p)
		node.custom_aabb = AABB(low, high - low).grow(4.0).merge(AABB(low - Vector3(20, 2, 20), high - low + Vector3(40, 48, 40)))
		world.add_child(node)
		distant.append(node)


# ---------------------------------------------------------------- sectors

func key_of(p: Vector2) -> Vector2i:
	return Vector2i(floori((p.x + HALF) / SECTOR), floori((p.y + HALF) / SECTOR))


func middle(key: Vector2i) -> Vector2:
	return (Vector2(key) + Vector2(0.5, 0.5)) * SECTOR - Vector2(HALF, HALF)


## Metres from a point to the nearest side of a sector.
func gap(key: Vector2i, p: Vector2) -> float:
	var d := (p - middle(key)).abs() - Vector2(SECTOR, SECTOR) * 0.5
	return Vector2(maxf(d.x, 0.0), maxf(d.y, 0.0)).length()


func follow(at: Vector3, at_once := false) -> void:
	var p := Vector2(at.x, at.z)
	var first := eye == Vector2(INF, INF)
	if first or p.distance_squared_to(eye) > 64.0:
		eye = p
		choose()
	if at_once or first:
		finish_near(p)
		return
	harvest()
	for k in mini(LEAVE, leaving.size()):
		release(leaving.pop_back())
	show(p, BUDGET, false)


## Which sectors matter from here; forget the others.
func choose() -> void:
	var limit := reach + AHEAD
	var a := key_of(eye - Vector2(limit, limit)).clamp(Vector2i.ZERO, Vector2i(ACROSS - 1, ACROSS - 1))
	var b := key_of(eye + Vector2(limit, limit)).clamp(Vector2i.ZERO, Vector2i(ACROSS - 1, ACROSS - 1))
	order.clear()
	for j in range(a.y, b.y + 1):
		for i in range(a.x, b.x + 1):
			var key := Vector2i(i, j)
			var d := gap(key, eye)
			if d < limit:
				if not sectors.has(key):
					sectors[key] = {"key": key, "state": 0, "job": -1, "cells": [], "solid": [], "out": null, "body": RID(), "d": d}
				sectors[key].d = d
				order.append(sectors[key])
	order.sort_custom(func(m, n): return m.d < n.d)
	for key in sectors.keys():
		var s: Dictionary = sectors[key]
		if gap(key, eye) > limit + 70.0 and s.state != 1:
			drop(s)
			sectors.erase(key)
	turn = 0


## States: 0 wanted, 1 being worked out, 2 ready.
func harvest() -> void:
	var busy := 0
	var fed := false
	for s in order:
		if s.state == 1:
			# One sector a frame: its trees come with hooks and trunks to file.
			if not fed and WorkerThreadPool.is_task_completed(s.job):
				receive(s)
				fed = true
			else:
				busy += 1
	if busy >= JOBS:
		return
	for s in order:
		if s.state == 0:
			start(s)
			busy += 1
			if busy >= JOBS:
				break


func start(s: Dictionary) -> void:
	s.state = 1
	s.job = WorkerThreadPool.add_task(func() -> void: s.out = compose(s.key), false, "wilds")


func receive(s: Dictionary) -> void:
	WorkerThreadPool.wait_for_task_completion(s.job)
	s.job = -1
	s.state = 2
	var out: Dictionary = s.out
	s.out = null
	s.cells = out.cells
	s.solid = out.solid
	if not landed.has(s.key):
		landed[s.key] = true
		world.stream.keep(out.hooks, out.trunks, out.flowers)


## At a jump: everything within sight, now.
func finish_near(p: Vector2) -> void:
	for s in order:
		if s.state == 0 and s.d < 150.0:
			start(s)
	for s in order:
		if s.state == 1 and s.d < 150.0:
			receive(s)
	show(p, 1 << 30, true)


# ---------------------------------------------------------------- worker threads

## Positions of everything that grows in a sector, ready to be sent to the graphics card.
func compose(key: Vector2i) -> Dictionary:
	var heap := {}                    # [plant] -> {level cell -> transforms}
	var solid := []
	var hooks: Array[Vector3] = []
	var trunks: Array[Vector3] = []
	var flowers: Array[Vector3] = []
	var corner := Vector2(key) * SECTOR - Vector2(HALF, HALF)
	each(key.y * ACROSS + key.x, func(kind: String, x: float, z: float, size: float, yaw: float, chance: float) -> void:
		if kind in flora.TALL:
			var t: Array = flora.tree_of(kind, chance)
			var spec: Dictionary = flora.TREES[t[0]]
			var s: float = size * t[1]
			var foot := Vector3(x, terrain.height(x, z) - 0.12 - 0.12 * s, z)
			var basis := Basis(Vector3.UP, yaw).scaled(Vector3.ONE * s)
			put(heap, t[0] + "_wood", Transform3D(basis, foot))
			put(heap, t[0] + "_leaf", Transform3D(basis, foot))
			if t[0].begins_with("beech") and stock.has("root0"):
				var slope: Vector3 = terrain.normal(x, z)
				var lie := Basis(Quaternion(Vector3.UP, slope)) * Basis(Vector3.UP, yaw)
				put(heap, "root%d" % (int(chance * 9.0) % 3), Transform3D(lie.scaled(Vector3.ONE * s), Vector3(x, terrain.height(x, z), z)))
			var r: float = s * spec.trunk
			solid.append(["trunk" if s * spec.height < 14.0 else "mast", Transform3D(Basis(Vector3.UP, yaw), foot), r])
			trunks.append(Vector3(x, z, r + 0.8))
			if s * spec.height > 11.0:
				hooks.append(foot + Vector3.UP * (spec.hook * s))
			return
		var name := kind
		if stock.has(kind + "0"):
			name = kind + ("1" if chance > 0.5 and stock.has(kind + "1") else "0")
		elif not stock.has(kind):
			var other: Array = flora.STAND_IN[kind]
			name = other[0]
			size *= other[1]
		if kind.begins_with("rock") or kind.begins_with("stone") or kind.ends_with("0"):
			# Lying on the slope, a little sunk.
			var n: Vector3 = terrain.normal(x, z)
			var b := Basis(Quaternion(Vector3.UP, n.lerp(Vector3.UP, 0.35).normalized())) * Basis(Vector3.UP, yaw)
			var f := Transform3D(b.scaled(Vector3.ONE * size), Vector3(x, terrain.height(x, z) - 0.14 * size, z))
			put(heap, name, f)
			if size > 0.55 and not kind.begins_with("stone"):
				solid.append([name, Transform3D(b, f.origin), size])
		else:
			put(heap, name, Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3.ONE * size), Vector3(x, terrain.height(x, z) - 0.05, z))))
	meadow.sow(key, corner, func(name: String, f: Transform3D) -> void: put(heap, name, f), flowers)
	return {"cells": pack(heap, corner), "solid": solid, "hooks": hooks, "trunks": trunks, "flowers": flowers}


func put(heap: Dictionary, name: String, f: Transform3D) -> void:
	var list = heap.get(name)
	if list == null:
		list = []
		heap[name] = list
	list.append(f)


## File the plants by level of detail and cell. Each cell lists its batches, those seen from furthest first.
func pack(heap: Dictionary, corner: Vector2) -> Array:
	var cells := []
	for tier in TIERS.size():
		var n: int = TIERS[tier][1]
		var size := SECTOR / n
		for j in n:
			for i in n:
				cells.append({"at": corner + Vector2(i + 0.5, j + 0.5) * size, "half": size * 0.72, "lots": [], "shown": 0, "rids": []})
	var first := [0, 16, 20]
	for name in heap:
		var levels: Array = stock[name]
		var used := {}
		for l in levels:
			used[l.tier] = true
		for tier in used:
			var n: int = TIERS[tier][1]
			var size := SECTOR / n
			var shares := {}
			for f: Transform3D in heap[name]:
				var c := clampi(int((f.origin.z - corner.y) / size), 0, n - 1) * n + clampi(int((f.origin.x - corner.x) / size), 0, n - 1)
				if not shares.has(c):
					shares[c] = PackedFloat32Array()
				var b := f.basis
				shares[c].append_array([b.x.x, b.y.x, b.z.x, f.origin.x, b.x.y, b.y.y, b.z.y, f.origin.y, b.x.z, b.y.z, b.z.z, f.origin.z])
			for c in shares:
				for l in levels:
					if l.tier == tier:
						cells[first[tier] + c].lots.append([l, shares[c]])
	for c in cells:
		c.lots.sort_custom(func(m, n): return m[0].reach > n[0].reach)
	return cells


# ---------------------------------------------------------------- the graphics card and the physics

## Create what comes into sight, free what leaves it. A few sectors each frame, within a time budget.
func show(p: Vector2, budget: int, all: bool) -> void:
	if order.is_empty():
		return
	var clock := Time.get_ticks_usec()
	var rounds := order.size() if all else mini(14, order.size())
	for k in rounds:
		# The three nearest sectors are looked at every frame, the others in turn.
		var s: Dictionary
		if all or k < 3:
			s = order[k]
		else:
			turn = (turn + 1) % order.size()
			s = order[turn]
		if s.state != 2:
			continue
		var d := gap(s.key, p)
		firm(s, d)
		for i in s.cells.size():
			# Small cells only hold what is seen from close by.
			if (i < 16 and d > TIERS[0][0] + 24.0 and s.cells[i].shown == 0) or (i >= 16 and i < 20 and d > TIERS[1][0] + 30.0 and s.cells[i].shown == 0):
				continue
			var c: Dictionary = s.cells[i]
			var away: float = c.at.distance_to(p) - c.half
			var lots: Array = c.lots
			while c.shown > 0 and lots[c.shown - 1][0].reach + 22.0 < away:
				c.shown -= 1
				release(c.rids.pop_back())
			while c.shown < lots.size() and lots[c.shown][0].reach + 9.0 > away:
				c.rids.append(create(lots[c.shown], c.half))
				c.shown += 1
				if Time.get_ticks_usec() - clock > budget:
					return


func create(lot: Array, half: float) -> Array:
	var level: Dictionary = lot[0]
	var mm := RenderingServer.multimesh_create()
	RenderingServer.multimesh_allocate_data(mm, lot[1].size() / STRIDE, RenderingServer.MULTIMESH_TRANSFORM_3D)
	RenderingServer.multimesh_set_mesh(mm, level.mesh.get_rid())
	RenderingServer.multimesh_set_buffer(mm, lot[1])
	var node := RenderingServer.instance_create2(mm, scenario)
	RenderingServer.instance_geometry_set_cast_shadows_setting(node, level.shadow)
	RenderingServer.instance_geometry_set_flag(node, RenderingServer.INSTANCE_FLAG_USE_BAKED_LIGHT, false)
	# The engine measures from the middle of the cell, the shader from each plant.
	# Crown and roots are apart in height, not in distance: a sum of both would draw twice the trees, only to hide them.
	var pad: float = half + 6.0 + level.tall
	var end := Vector2(level.reach + half + 4.0, level.tall).length() + 1.0
	RenderingServer.instance_geometry_set_visibility_range(node, maxf(0.0, level.from - pad), end, 0.0, 0.0, RenderingServer.VISIBILITY_RANGE_FADE_DISABLED)
	return [node, mm]


func release(pair: Array) -> void:
	RenderingServer.free_rid(pair[0])
	RenderingServer.free_rid(pair[1])


## Trunks and rocks become solid when the player comes near.
func firm(s: Dictionary, d: float) -> void:
	if s.body.is_valid():
		if d > SOLID + 40.0:
			PhysicsServer3D.free_rid(s.body)
			s.body = RID()
		return
	if d > SOLID or s.solid.is_empty():
		return
	s.body = PhysicsServer3D.body_create()
	PhysicsServer3D.body_set_mode(s.body, PhysicsServer3D.BODY_MODE_STATIC)
	PhysicsServer3D.body_set_collision_layer(s.body, 1)
	for t in s.solid:
		PhysicsServer3D.body_add_shape(s.body, shape_of(t[0], t[2]), t[1])
	PhysicsServer3D.body_set_space(s.body, space)


## Shapes are shared: trunks by radius (5 cm steps), rocks by kind and size (15 % steps).
func shape_of(kind: String, size: float) -> RID:
	var stem := kind in ["trunk", "mast"]
	var step := maxi(1, roundi(size / (0.05 if stem else 0.15)))
	var id := [kind, step]
	if shapes.has(id):
		return shapes[id]
	var points := PackedVector3Array()
	if stem:
		# Eight sides, a little wider at the foot; tall enough for a hunter hanging from a rope.
		for k in 8:
			var a := Vector2.from_angle(k * TAU / 8.0) * step * 0.05
			points.append(Vector3(a.x * 1.15, -0.5, a.y * 1.15))
			points.append(Vector3(a.x * 0.85, 5.0 if kind == "trunk" else 15.0, a.y * 0.85))
	else:
		points = hulls[kind].duplicate()
		for i in points.size():
			points[i] *= step * 0.15
	var rid := PhysicsServer3D.convex_polygon_shape_create()
	PhysicsServer3D.shape_set_data(rid, points)
	shapes[id] = rid
	return rid


func drop(s: Dictionary) -> void:
	for c in s.cells:
		leaving.append_array(c.rids)
		c.rids.clear()
		c.shown = 0
	if s.body.is_valid():
		PhysicsServer3D.free_rid(s.body)
		s.body = RID()


## The world is closing (world.gd): hand everything back.
func close() -> void:
	for s in sectors.values():
		if s.state == 1:
			WorkerThreadPool.wait_for_task_completion(s.job)
		drop(s)
	sectors.clear()
	for pair in leaving:
		release(pair)
	leaving.clear()
	order.clear()
	for id in shapes:
		PhysicsServer3D.free_rid(shapes[id])
	shapes.clear()
