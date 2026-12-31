extends RefCounted
## Meshes grown by the techniques: brambles, ice sheets, ice crystals. Built once and reused.

const CUSTOM := Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT


## Patch of thorny vines arching out of the ground inside `radius`.
static func brambles(radius: float, stems: int, height: float, blossom: float, seed_value: int) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var v := PackedVector3Array()
	var nrm := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var col := PackedColorArray()
	var cus := PackedFloat32Array()
	var idx := PackedInt32Array()
	var tan := PackedFloat32Array()     # along the stem: never cancels out between two vertices
	var sides := 6
	for s in stems:
		var a := TAU * (s + rng.randf() * 0.8) / stems * 2.618
		var r := radius * sqrt((s + 0.5) / stems) * rng.randf_range(0.85, 1.05)
		var root := Vector3(cos(a) * r, -0.12, sin(a) * r)
		var heading := a + rng.randf_range(1.0, 2.3) * (1.0 if rng.randf() < 0.5 else -1.0)
		var length := height * rng.randf_range(1.5, 2.6)
		var up := height * rng.randf_range(0.55, 1.0)
		var thick := rng.randf_range(0.030, 0.062) * (0.7 + height * 0.35)
		var rings := 13
		var wave := rng.randf() * TAU
		var pts := PackedVector3Array()
		for i in rings + 1:
			var t := float(i) / rings
			var arch := sin(minf(t * 1.12, 1.0) * PI * 0.86) * up
			var turn := heading + sin(t * 5.0 + wave) * 0.45
			pts.append(root + Vector3(cos(turn), 0, sin(turn)) * length * t * 0.62 + Vector3(0, arch, 0)
				+ Vector3(sin(t * 9.0 + wave), cos(t * 7.0 + wave) * 0.5, cos(t * 8.0 + wave)) * 0.10 * height * t)
		var bark := Color(0.23, 0.19, 0.11).lerp(Color(0.20, 0.26, 0.10), rng.randf())
		var start := v.size()
		for i in rings + 1:
			var t := float(i) / rings
			var dir := (pts[mini(i + 1, rings)] - pts[maxi(i - 1, 0)]).normalized()
			var x := dir.cross(Vector3(0.2, 0.9, 0.35)).normalized()
			var y := x.cross(dir)
			var w := thick * (1.0 - 0.86 * t) * (1.0 + 0.12 * sin(t * 40.0))
			for k in sides + 1:
				var b := TAU * k / sides
				var n := x * cos(b) + y * sin(b)
				v.append(pts[i] + n * w)
				nrm.append(n)
				uv.append(Vector2(float(k) / sides, t * length * 1.6))
				uv2.append(Vector2.ZERO)
				col.append(bark.lerp(Color(0.24, 0.34, 0.11), t * 0.8))
				cus.append_array([pts[i].x, pts[i].y, pts[i].z, t])
				tan.append_array([dir.x, dir.y, dir.z, 1.0])
		for i in rings:
			for k in sides:
				var o := start + i * (sides + 1) + k
				idx.append_array([o, o + sides + 1, o + 1, o + 1, o + sides + 1, o + sides + 2])
		for i in range(1, rings):
			var t := float(i) / rings
			var dir := (pts[i + 1] - pts[i]).normalized()
			# Thorns.
			for q in 2:
				var b := rng.randf() * TAU
				var x := dir.cross(Vector3(0.2, 0.9, 0.35)).normalized()
				var out := (x * cos(b) + x.cross(dir) * sin(b)).normalized()
				var w := thick * (1.0 - 0.86 * t)
				var size := (0.05 + 0.05 * rng.randf()) * (0.6 + 0.35 * height)
				var at := pts[i].lerp(pts[i + 1], rng.randf())
				var tip := at + out * (w + size) + dir * size * 0.35
				var side := out.cross(dir).normalized() * size * 0.17
				var ahead := dir * size * 0.24
				var o := v.size()
				for e in [at + side + out * w * 0.6, at - side * 0.6 + ahead + out * w * 0.6, at - side * 0.6 - ahead + out * w * 0.6, tip]:
					v.append(e)
					nrm.append((e - at).normalized())
					uv.append(Vector2(0.5, 0.5))
					uv2.append(Vector2.ZERO)
					col.append(Color(0.34, 0.20, 0.11) if e != tip else Color(0.50, 0.34, 0.20))
					cus.append_array([at.x, at.y, at.z, t])
					tan.append_array([dir.x, dir.y, dir.z, 1.0])
				idx.append_array([o, o + 1, o + 3, o + 1, o + 2, o + 3, o + 2, o, o + 3])
			# Leaves, and flowers near the tips.
			var flower: bool = blossom > 0.0 and t > 0.45 and rng.randf() < blossom
			for q in (5 if flower else 2):
				var b := TAU * q / 5.0 if flower else rng.randf() * TAU
				var x := dir.cross(Vector3(0.2, 0.9, 0.35)).normalized()
				var out := (x * cos(b) + x.cross(dir) * sin(b)).normalized()
				if flower:
					out = (out + Vector3.UP * 0.35).normalized()
				else:
					out = (out + Vector3.UP * 0.25 + dir * 0.4).normalized()
				var size := rng.randf_range(0.10, 0.19) * (0.6 + 0.3 * height) * (0.62 if flower else 1.0)
				var c := Color(0.21, 0.31, 0.10).lerp(Color(0.36, 0.42, 0.14), rng.randf())
				if flower:
					c = Color(0.78, 0.66, 0.60).lerp(Color(0.74, 0.44, 0.42), rng.randf())
				leaf_card(v, nrm, uv, uv2, col, cus, idx, pts[i] + out * 0.02, out, dir, size, c, t)
				# Across the leaf: along the stem it could line up with the normal and break the shading.
				var across := out.cross(dir).normalized()
				for e in 15:
					tan.append_array([across.x, across.y, across.z, 1.0])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = nrm
	arrays[Mesh.ARRAY_TANGENT] = tan
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_TEX_UV2] = uv2
	arrays[Mesh.ARRAY_COLOR] = col
	arrays[Mesh.ARRAY_CUSTOM0] = cus
	arrays[Mesh.ARRAY_INDEX] = idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, CUSTOM)
	return mesh


## One leaf folded along its rib, outline drawn by the geometry.
static func leaf_card(v: PackedVector3Array, nrm: PackedVector3Array, uv: PackedVector2Array, uv2: PackedVector2Array, col: PackedColorArray, cus: PackedFloat32Array, idx: PackedInt32Array, at: Vector3, out: Vector3, dir: Vector3, size: float, color: Color, along: float) -> void:
	var side := out.cross(dir).normalized()
	var face := side.cross(out).normalized()
	var o := v.size()
	var half := [0.0, 0.30, 0.34, 0.22, 0.0]
	for i in 5:
		var t := i / 4.0
		var rib := at + out * size * t - face * size * 0.28 * t * t
		for s in [0.0, -1.0, 1.0]:
			v.append(rib + side * s * half[i] * size + face * absf(s) * 0.12 * size)
			nrm.append((face - side * s * 0.35).normalized())
			uv.append(Vector2(0.5 + 0.5 * s, t))
			uv2.append(Vector2(1, 0))
			col.append(color * (0.85 if s == 0.0 else 1.0))
			cus.append_array([at.x, at.y, at.z, along])
	for i in 4:
		var k := o + i * 3
		idx.append_array([k, k + 1, k + 3, k + 1, k + 4, k + 3, k, k + 3, k + 2, k + 2, k + 3, k + 5])


## Cluster of hexagonal ice crystals leaning outwards, height 1, radius about 0.6.
static func crystals(count: int, seed_value: int) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in count:
		var a := TAU * (i + rng.randf() * 0.7) / count
		var lean := rng.randf_range(0.15, 0.75) if i > 0 else 0.08
		var axis := (Vector3.UP + Vector3(cos(a), 0, sin(a)) * lean).normalized()
		var foot := Vector3(cos(a), 0, sin(a)) * rng.randf_range(0.05, 0.34) * (1.0 if i > 0 else 0.0)
		var h := rng.randf_range(0.42, 0.85) if i > 0 else 1.0
		hex_prism(st, foot - axis * 0.1, axis, h, rng.randf_range(0.055, 0.12) * (1.35 if i == 0 else 1.0), rng)
	return st.commit()


static func hex_prism(st: SurfaceTool, foot: Vector3, axis: Vector3, h: float, r: float, rng: RandomNumberGenerator) -> void:
	var x := axis.cross(Vector3(0.31, 0.2, 0.93)).normalized()
	var z := x.cross(axis)
	var low := []
	var high := []
	var tip := foot + axis * h + (x * rng.randf_range(-0.5, 0.5) + z * rng.randf_range(-0.5, 0.5)) * r
	var spin := rng.randf() * TAU
	for k in 6:
		var b := spin + TAU * k / 6.0
		var d := x * cos(b) + z * sin(b)
		var w := r * rng.randf_range(0.85, 1.15)
		low.append(foot + d * w * 1.05)
		high.append(foot + d * w * 0.9 + axis * h * rng.randf_range(0.66, 0.80))
	for k in 6:
		var n := (k + 1) % 6
		face(st, [low[k], high[k], high[n]], 0.35)
		face(st, [low[k], high[n], low[n]], 0.35)
		face(st, [high[k], tip, high[n]], 0.15)


static func face(st: SurfaceTool, p: Array, milk: float) -> void:
	var n: Vector3 = (p[2] - p[0]).cross(p[1] - p[0]).normalized()
	for q in p:
		st.set_normal(n)
		st.set_color(Color(1, 1, 1, milk))
		st.set_uv(Vector2(q.x, q.y))
		st.set_uv2(Vector2(0, 1))      # y = 1: standing crystal, 0: sheet
		st.add_vertex(q)


## Sheet of ice draped on the ground. `ground` gives the height under (x, z), world metres.
static func ice_sheet(centre: Vector3, radius: float, ground: Callable, seed_value: int, segments := 26) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var rings := [0.0, 0.30, 0.58, 0.82, 1.0, 1.04]
	var edge := PackedFloat32Array()
	for k in segments:
		edge.append(rng.randf_range(0.80, 1.08))
	var pts := []
	for i in rings.size():
		var row := []
		for k in segments:
			var a := TAU * k / segments
			var r: float = radius * rings[i] * lerpf(1.0, edge[k], rings[i])
			var q := centre + Vector3(cos(a) * r, 0, sin(a) * r)
			var y: float = ground.call(q)
			if is_inf(y):
				y = centre.y
			y = clampf(y, centre.y - 0.45, centre.y + 0.30)
			q.y = y + (0.07 + 0.03 * rng.randf() if i < rings.size() - 1 else -0.12)
			row.append(q - centre)
		pts.append(row)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(0)
	for i in rings.size() - 1:
		for k in segments:
			var n := (k + 1) % segments
			for t in [[[i, k], [i + 1, k], [i + 1, n]], [[i, k], [i + 1, n], [i, n]]]:
				if i == 0 and t[0][1] == k and t[2] == [i, n]:
					continue
				for c in t:
					var q: Vector3 = pts[c[0]][c[1]]
					st.set_color(Color(1, 1, 1, 0.12 + 0.22 * rng.randf()))
					st.set_uv(Vector2(q.x, q.z))
					st.set_uv2(Vector2(minf(rings[c[0]], 1.0), 0))
					st.add_vertex(q)
	st.index()
	st.generate_normals()
	return st.commit()
