extends SceneTree
## Packs the sculpt of outputs/Blender/friches/colosse_corps.py for the game: one mesh with its levels of
## detail, the collision of every bone, and the points of the skin where things grow.
## godot --headless --path outputs/VesperGodot -s res://friches/plus/colosse/bake.gd -- <raw folder>

const OUT := "res://friches/models/colosse/"

var blob := PackedByteArray()


func _initialize() -> void:
	var from: String = OS.get_cmdline_user_args()[0]
	DirAccess.make_dir_recursive_absolute(OUT)
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(from + "/corps.json"))
	blob = FileAccess.get_file_as_bytes(from + "/corps.bin")
	var out := Resource.new()
	var pivots := PackedVector3Array()
	var names := PackedStringArray()
	for b in doc.bones:
		names.append(b.n)
		pivots.append(Vector3(b.at[0], b.at[1], b.at[2]))
	out.set_meta("bones", names)
	out.set_meta("pivots", pivots)
	out.set_meta("eye", Vector3(doc.eye[0], doc.eye[1], doc.eye[2]))
	out.set_meta("eye_radius", doc.eye_r)
	for p in doc.parts:
		out.set_meta(p.name, mesh(p))
	var solids := {}
	for s in doc.solids:
		solids[s.bone] = vectors(s.tri)
	out.set_meta("solids", solids)
	var sown := {}
	for k in doc.sow:
		var q: Dictionary = doc.sow[k]
		sown[k] = {"at": vectors(q.at), "n": vectors(q.n), "bone": blob.slice(int(q.bone[0]), int(q.bone[0]) + int(q.bone[1]) * 4).to_int32_array()}
	out.set_meta("sown", sown)
	out.set_meta("columns", columns(solids, pivots))
	print("corps.res : ", error_string(ResourceSaver.save(out, OUT + "corps.res", ResourceSaver.FLAG_COMPRESS)), " ", FileAccess.get_file_as_bytes(OUT + "corps.res").size() / 1024, " Ko")
	quit()


func floats(at: Array, width: int) -> PackedFloat32Array:
	return blob.slice(int(at[0]), int(at[0]) + int(at[1]) * width * 4).to_float32_array()


func vectors(at: Array) -> PackedVector3Array:
	var f := floats(at, 3)
	var out := PackedVector3Array()
	out.resize(f.size() / 3)
	for i in out.size():
		out[i] = Vector3(f[i * 3], f[i * 3 + 1], f[i * 3 + 2])
	return out


func mesh(p: Dictionary) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vectors(p.pos)
	arrays[Mesh.ARRAY_NORMAL] = vectors(p.nrm)
	var c := floats(p.col, 4)
	var colors := PackedColorArray()
	colors.resize(c.size() / 4)
	for i in colors.size():
		colors[i] = Color(c[i * 4], c[i * 4 + 1], c[i * 4 + 2], c[i * 4 + 3])
	arrays[Mesh.ARRAY_COLOR] = colors
	var bone := floats(p.bone, 4)
	var weight := floats(p.weight, 4)
	var a := PackedByteArray()
	var b := PackedByteArray()
	a.resize(bone.size())
	b.resize(weight.size())
	for i in bone.size():
		a[i] = int(bone[i])
		b[i] = roundi(weight[i] * 255.0)
	arrays[Mesh.ARRAY_CUSTOM0] = a
	arrays[Mesh.ARRAY_CUSTOM1] = b
	arrays[Mesh.ARRAY_INDEX] = blob.slice(int(p.idx[0]), int(p.idx[0]) + int(p.idx[1]) * 4).to_int32_array()
	# Blender and Godot turn their triangles the other way round.
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var n: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var same := 0
	for t in range(0, 3000, 3):
		var cross := (v[index[t + 2]] - v[index[t]]).cross(v[index[t + 1]] - v[index[t]])
		same += 1 if cross.dot(n[index[t]]) > 0.0 else -1
	if same < 0:
		for t in range(0, index.size(), 3):
			var k := index[t + 1]
			index[t + 1] = index[t + 2]
			index[t + 2] = k
		arrays[Mesh.ARRAY_INDEX] = index
	var tool := ImporterMesh.new()
	var flags := (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
	tool.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, null, p.name, flags)
	tool.generate_lods(25.0, 60.0, [])
	print(p.name, " : ", index.size() / 3, " triangles, niveaux ", range(tool.get_surface_lod_count(0)).map(func(i): return tool.get_surface_lod_indices(0, i).size() / 3))
	return tool.get_mesh()


## The ivy of each leg as a wall that can be climbed: an axis from the sole to the back, and the distance of
## the skin around it, by height (one row a metre) and by direction (24, from the outside towards the front).
const ROWS := 38
const TURNS := 24

func columns(solids: Dictionary, pivots: PackedVector3Array) -> Array:
	var out := []
	var legs := ["ag", "ad", "rg", "rd"]
	var back := {}                         # height of the back, 0.25 m grid
	var skin := []
	for bone in solids:
		var near := String(bone)
		if not (near == "torse" or near.begins_with("cuisse") or near.begins_with("jambe") or near.begins_with("pied")):
			continue
		var t: PackedVector3Array = solids[bone]
		for i in range(0, t.size(), 3):
			var n := (t[i + 1] - t[i]).cross(t[i + 2] - t[i])
			var steps := maxi(1, ceili(sqrt(n.length()) / 0.22))
			for a in steps + 1:
				for b in steps + 1 - a:
					var p := t[i] + (t[i + 1] - t[i]) * (float(a) / steps) + (t[i + 2] - t[i]) * (float(b) / steps)
					skin.append(p)
					if near == "torse" and p.y > 33.0 and absf(n.y) > 0.2 * n.length():
						var k := Vector2i(roundi(p.x * 4.0), roundi(p.z * 4.0))
						back[k] = maxf(back.get(k, -INF), p.y)
	var height := func(x: float, z: float) -> float:
		var best := -INF
		for dx in [0, -1, 1]:
			for dz in [0, -1, 1]:
				best = maxf(best, back.get(Vector2i(roundi(x * 4.0) + dx, roundi(z * 4.0) + dz), -INF))
				if best > -INF and dx == 0 and dz == 0:
					return best
		return best
	for k in 4:
		var hip := pivots[1 + k]
		var knee := pivots[5 + k]
		var ankle := pivots[9 + k]
		var side := signf(hip.x)
		var axis := PackedVector3Array()
		for u in ROWS:
			var p := ankle
			if u > ankle.y:
				p = ankle.lerp(knee, (u - ankle.y) / (knee.y - ankle.y)) if u < knee.y else knee.lerp(hip, minf((u - knee.y) / (hip.y - knee.y), 1.0))
			axis.append(Vector3(p.x, u, p.z))
		var r := PackedFloat32Array()
		r.resize(ROWS * TURNS)
		for p: Vector3 in skin:
			var u := roundi(p.y)
			for row in [u - 1, u, u + 1]:
				if row < 0 or row >= ROWS or absf(p.y - row) > 0.62:
					continue
				var d := Vector2((p.x - axis[row].x) * side, -(p.z - axis[row].z))
				if d.length() > 8.5:
					continue
				var s := posmod(roundi(d.angle() / TAU * TURNS), TURNS)
				if row > 24 and mini(s, TURNS - s) > 4:
					continue
				r[row * TURNS + s] = maxf(r[row * TURNS + s], d.length())
		# Where one can stand at the top.
		var tops := PackedFloat32Array()
		var lips := PackedFloat32Array()
		tops.resize(TURNS)
		lips.resize(TURNS)
		for s in TURNS:
			var a := (s if s <= TURNS / 2 else s - TURNS) * TAU / TURNS
			a = clampf(a, -PI / 4.0, PI / 4.0)
			var out_ := Vector2(cos(a) * side, -sin(a))
			var rho := 8.0
			while rho > 0.5:
				var y0: float = height.call(axis[-1].x + out_.x * rho, axis[-1].z + out_.y * rho)
				var y1: float = height.call(axis[-1].x + out_.x * (rho - 0.75), axis[-1].z + out_.y * (rho - 0.75))
				if y0 > 34.0 and absf(y1 - y0) < 0.40:
					break
				rho -= 0.1
			lips[s] = rho + 0.30
			tops[s] = height.call(axis[-1].x + out_.x * rho, axis[-1].z + out_.y * rho) - 0.15
		for row in ROWS:
			for s in TURNS:
				var i := row * TURNS + s
				if r[i] == 0.0:
					r[i] = r[i - TURNS] if row > 0 else 5.0
				if row > tops[s] - 1.4:
					r[i] = lips[s]
		var soft := r.duplicate()
		for turn in 2:
			for row in ROWS:
				for s in TURNS:
					var sum := 0.0
					for q in [[-1, 1.0], [0, 2.0], [1, 1.0]]:
						sum += r[row * TURNS + posmod(s + int(q[0]), TURNS)] * q[1] + r[clampi(row + int(q[0]), 0, ROWS - 1) * TURNS + s] * q[1]
					soft[row * TURNS + s] = maxf(sum / 8.0, (r[row * TURNS + s] - 0.25) if turn == 0 else 0.0)
			r = soft.duplicate()
		print(legs[k], " : dehors ", range(0, ROWS, 3).map(func(u): return snappedf(r[u * TURNS], 0.1)), " avant ", range(0, 25, 3).map(func(u): return snappedf(r[u * TURNS + 6], 0.1)), " haut ", snappedf(tops[0], 0.01), " ", snappedf(lips[0], 0.01), " ", snappedf(tops[2], 0.01), " ", snappedf(lips[2], 0.01))
		out.append({"axis": axis, "radius": r, "top": tops})
	return out
