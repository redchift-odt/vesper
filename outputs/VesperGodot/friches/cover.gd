extends RefCounted
## Ground cover of Les Friches: blades, seed heads, dead leaves and pebbles. One small MultiMesh per layer
## is shared by every tile around the eye; grass.gdshader places, sizes and culls each tuft on the graphics
## card, so a continuous meadow costs nothing at load time. Every layer has its own tile size and range.

var layers: Array = []       # tiles moving with the eye (lay, follow)
var rng := RandomNumberGenerator.new()
var reach := 1.0


## Blade tufts. Heights are fractions of the local grass height (1 = the tallest blade).
func blades(count: int, radius: float, width: Vector2, rows: int, fades: Array, seed: int, short := 0.45) -> ArrayMesh:
	rng.seed = seed
	var b := Builder.new()
	for k in count:
		var root := Vector2.from_angle(rng.randf() * TAU) * radius * sqrt(rng.randf())
		var dir := Vector2.from_angle(rng.randf() * TAU)
		var flat := dir.rotated(PI * 0.5 + rng.randf_range(-0.6, 0.6))
		var h := lerpf(short, 1.0, pow(rng.randf(), 0.8))
		var lean := rng.randf_range(0.1, 0.55) * h
		var droop := rng.randf_range(0.0, 0.3)
		var half := rng.randf_range(width.x, width.y) * 0.5
		var tag := (k + rng.randf()) / count
		var own := rng.randf()
		var normal := Vector3(-dir.x, 0.45, -dir.y).normalized()
		for j in rows:
			for t in ([j / float(rows), (j + 1) / float(rows)]):
				var w := half * (1.0 - pow(t, 1.7)) * (0.75 + 0.5 * minf(t * 3.0, 1.0))
				var p := Vector3(dir.x * lean * t * t, h * (t - droop * t * t * t * 0.6), dir.y * lean * t * t)
				for s in [-1.0, 1.0]:
					b.vertex(p, root, flat * w * s, normal, Vector2(tag, t), fades, (s + 1.0) * 0.5, own)
			b.quad(j == rows - 1)
	return b.commit()


## Seed heads: narrow cards standing above the grass, two crossed ones for each stem.
func plumes(count: int, radius: float, fades: Array, seed: int) -> ArrayMesh:
	rng.seed = seed
	var b := Builder.new()
	for k in count:
		var root := Vector2.from_angle(rng.randf() * TAU) * radius * sqrt(rng.randf())
		var dir := Vector2.from_angle(rng.randf() * TAU)
		var h := rng.randf_range(0.65, 1.1)
		var lean := rng.randf_range(0.05, 0.3) * h
		var tag := rng.randf()
		for c in 2:
			var flat := Vector2.from_angle(c * PI * 0.5 + tag * 9.0) * rng.randf_range(0.02, 0.034)
			for j in 2:
				for t in [j * 0.5, (j + 1) * 0.5]:
					var p := Vector3(dir.x * lean * t * t, h * t, dir.y * lean * t * t)
					for s in [-1.0, 1.0]:
						b.vertex(p, root, flat * s, Vector3(-dir.x * 0.4, 0.9, -dir.y * 0.4), Vector2(tag, t), fades, (s + 1.0) * 0.5, tag)
				b.quad(false)
	return b.commit()


## Dead leaves lying on the ground, folded along the midrib and slightly curled.
func leaves(count: int, radius: float, fades: Array, seed: int) -> ArrayMesh:
	rng.seed = seed
	var b := Builder.new()
	for k in count:
		var root := Vector2.from_angle(rng.randf() * TAU) * radius * sqrt(rng.randf())
		var size := rng.randf_range(0.05, 0.1)
		var tilt := Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randf_range(-0.35, 0.35)) * Basis(Vector3.BACK, rng.randf_range(-0.35, 0.35))
		var curl := rng.randf_range(0.1, 0.4)
		var tag := (k + rng.randf()) / count
		for half in [-1.0, 1.0]:
			for t in [0.0, 1.0]:
				for s in [0.0, half]:
					var p: Vector3 = tilt * Vector3(s * 0.5 * size, absf(s) * curl * size * 0.6 + sin(t * PI * 0.8) * curl * size * 0.3, (t - 0.5) * size)
					b.vertex(p + Vector3(0, 0.012 + size * 0.12, 0), root, Vector2.ZERO, tilt * Vector3(-s * curl, 1, 0).normalized(), Vector2(tag, t), fades, 0.5 + s * 0.5, 0.5)
			b.quad(false)
	return b.commit()


## Broken stone: small angular chips with flat facets.
func pebbles(count: int, radius: float, fades: Array, seed: int) -> ArrayMesh:
	rng.seed = seed
	var b := Builder.new()
	for k in count:
		var root := Vector2.from_angle(rng.randf() * TAU) * radius * sqrt(rng.randf())
		var size := rng.randf_range(0.007, 0.02) * (1.9 if k == 0 else 1.0)
		var tag := (k + rng.randf()) / count
		var turn := Basis.from_euler(Vector3(rng.randf_range(-0.6, 0.6), rng.randf() * TAU, rng.randf_range(-0.6, 0.6)))
		var corner := []
		for i in 8:
			var c := Vector3(1 if i & 1 else -1, 1 if i & 2 else -1, 1 if i & 4 else -1) * Vector3(1.0, 0.55, 0.75)
			corner.append(turn * (c * size * rng.randf_range(0.55, 1.15)) + Vector3(0, size * 0.3, 0))
		for f in [[0, 1, 2, 3], [4, 6, 5, 7], [0, 4, 1, 5], [2, 3, 6, 7], [0, 2, 4, 6], [1, 5, 3, 7]]:
			var normal: Vector3 = ((corner[f[1]] + corner[f[3]] - corner[f[0]] - corner[f[2]]) as Vector3).cross(corner[f[2]] + corner[f[3]] - corner[f[0]] - corner[f[1]]).normalized()
			if normal.dot(corner[f[0]] + corner[f[3]] - Vector3(0, size * 0.6, 0)) < 0.0:
				normal = -normal
			for i in f:
				b.vertex(corner[i], root, Vector2.ZERO, normal, Vector2(tag, 0.0), fades, 0.5, 0.5)
			b.quad(false)
	return b.commit()


## Lay a layer: `per_side` x `per_side` tufts on every tile. The tiles are a square of nodes that moves with
## the eye (follow): the ones left behind jump ahead, and those without open ground are hidden.
func lay(parent: Node3D, terrain, name: String, mesh: Mesh, material: Material, tile: float, per_side: int, end: float, begin: float, open: Callable) -> void:
	var step := tile / per_side
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = per_side * per_side
	for j in per_side:
		for i in per_side:
			mm.set_instance_transform(j * per_side + i, Transform3D(Basis(), Vector3((i + 0.5) * step, 0, (j + 0.5) * step)))
	var pad := tile * 0.75
	var far := end * reach * 1.2 + pad
	var n := ceili(2.0 * far / tile) + 1
	var nodes: Array[MultiMeshInstance3D] = []
	var root := Node3D.new()
	root.name = name
	parent.add_child(root)
	for k in n * n:
		var node := MultiMeshInstance3D.new()
		node.set_meta("plant", name)
		node.multimesh = mm
		node.material_override = material
		node.visible = false
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		node.visibility_range_end = far
		node.visibility_range_begin = maxf(0.0, begin * reach * 0.8 - pad)
		root.add_child(node)
		nodes.append(node)
	var cells: Array[Vector2i] = []
	cells.resize(n * n)
	cells.fill(Vector2i(99999, 99999))
	layers.append({"tile": tile, "side": n, "nodes": nodes, "cells": cells, "first": Vector2i(99999, 99999), "open": open, "terrain": terrain})


## Move the tiles around the eye. Every layer steps on its own beat, a row at a time.
func follow(eye: Vector3) -> void:
	for l in layers:
		var tile: float = l.tile
		var n: int = l.side
		var first := Vector2i(floori(eye.x / tile) - n / 2, floori(eye.z / tile) - n / 2)
		if first == l.first:
			continue
		l.first = first
		for b in n:
			for a in n:
				var c := Vector2i(first.x + a, first.y + b)
				var k := posmod(c.y, n) * n + posmod(c.x, n)
				if l.cells[k] != c:
					l.cells[k] = c
					settle(l, l.nodes[k], c)


func settle(l: Dictionary, node: MultiMeshInstance3D, c: Vector2i) -> void:
	var tile: float = l.tile
	var terrain = l.terrain
	var x := c.x * tile
	var z := c.y * tile
	var low := 1e9
	var high := -1e9
	var free := false
	for b in 4:
		for a in 4:
			var px := x + tile * a / 3.0
			var pz := z + tile * b / 3.0
			var h: float = terrain.height(px, pz)
			low = minf(low, h)
			high = maxf(high, h)
			free = free or (h > terrain.WATER - 0.1 and l.open.call(px, pz))
	node.visible = free
	if free:
		node.position = Vector3(x, 0, z)
		node.custom_aabb = AABB(Vector3(-1, low - 0.5, -1), Vector3(tile + 2, high - low + 2.5, tile + 2))


## Short dense lawn around the camera: one grid that the shader wraps, so it needs neither tiles nor script.
func lay_near(parent: Node3D, mesh: Mesh, material: ShaderMaterial, size: float, per_side: int) -> void:
	var step := size / per_side
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = per_side * per_side
	for j in per_side:
		for i in per_side:
			mm.set_instance_transform(j * per_side + i, Transform3D(Basis(), Vector3((i + 0.5) * step, 0, (j + 0.5) * step)))
	material.set_shader_parameter("spacing", step)
	material.set_shader_parameter("wrap", size)
	var node := MultiMeshInstance3D.new()
	node.set_meta("plant", "Lawn")
	node.multimesh = mm
	node.material_override = material
	node.custom_aabb = AABB(Vector3(-1200, -60, -1200), Vector3(2400, 400, 2400))
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	parent.add_child(node)


class Builder:
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var colors := PackedColorArray()
	var custom := PackedFloat32Array()
	var index := PackedInt32Array()

	func vertex(p: Vector3, root: Vector2, side: Vector2, normal: Vector3, uv: Vector2, fades: Array, edge: float, own: float) -> void:
		points.append(p)
		normals.append(normal)
		uvs.append(uv)
		uv2.append(Vector2(fades[2], fades[3]))
		colors.append(Color(fades[0] / 100.0, fades[1] / 100.0, edge, own))
		custom.append_array([root.x, root.y, side.x, side.y])

	func quad(pointed: bool) -> void:
		var a := points.size() - 4
		index.append_array([a, a + 1, a + 2] if pointed else [a, a + 1, a + 2, a + 1, a + 3, a + 2])

	func triangle() -> void:
		var a := points.size() - 3
		index.append_array([a, a + 1, a + 2])

	func commit() -> ArrayMesh:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = points
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		arrays[Mesh.ARRAY_TEX_UV2] = uv2
		arrays[Mesh.ARRAY_COLOR] = colors
		arrays[Mesh.ARRAY_CUSTOM0] = custom
		arrays[Mesh.ARRAY_INDEX] = index
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		return mesh
