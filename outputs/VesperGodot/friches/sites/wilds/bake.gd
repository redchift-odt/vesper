extends SceneTree
## Turns the raw meshes of outputs/Blender/friches/wilds_*.py into compressed .res meshes with
## levels of detail and collision triangles cut into light slices (metadata "solids").
## godot --headless --path outputs/VesperGodot -s res://friches/sites/wilds/bake.gd -- <raw folder> <output folder> [name ...]

const SLICE := 14.0        # metres: side of a slice of collision
const HEAVY := 4000        # triangles per slice at most


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var src := args[0]
	var dst := args[1]
	DirAccess.make_dir_recursive_absolute(dst)
	var names := Array(args.slice(2))
	if names.is_empty():
		for f in DirAccess.get_files_at(src):
			if f.ends_with(".json"):
				names.append(f.get_basename())
	for n in names:
		bake(src.path_join(n), dst.path_join(n + ".res"))
	quit()


func read(blob: PackedByteArray, at: Array) -> Variant:
	return bytes_to_var(blob.slice(int(at[0]), int(at[0]) + int(at[1])))


func revive(v: Variant) -> Variant:
	if v is Array and v.size() == 3 and (v[0] is float or v[0] is int):
		return Vector3(v[0], v[1], v[2])
	if v is Array:
		return v.map(revive)
	if v is Dictionary:
		var out := {}
		for k in v:
			out[k] = revive(v[k])
		return out
	return v


## Triangles grouped by square cells, then by packs of HEAVY.
func slices(faces: PackedVector3Array) -> Array:
	var cells := {}
	for i in range(0, faces.size(), 3):
		var c := (faces[i] + faces[i + 1] + faces[i + 2]) / 3.0
		var key := Vector3i((c / SLICE).floor())
		if not cells.has(key):
			cells[key] = [PackedVector3Array()]
		var pack: PackedVector3Array = cells[key][-1]
		if pack.size() >= HEAVY * 3:
			pack = PackedVector3Array()
			cells[key].append(pack)
		pack.append(faces[i])
		pack.append(faces[i + 1])
		pack.append(faces[i + 2])
		cells[key][-1] = pack
	var out := []
	for key in cells:
		out.append_array(cells[key])
	return out


## Same surface with about `keep` triangles, its unused points dropped.
func lighter(arrays: Array, keep: int) -> Array:
	if keep <= 0 or arrays[Mesh.ARRAY_INDEX].size() <= keep * 3:
		return arrays
	var tool := ImporterMesh.new()
	tool.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays)
	tool.generate_lods(25.0, 60.0, [])
	var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	for l in tool.get_surface_lod_count(0):
		var less := tool.get_surface_lod_indices(0, l)
		if absf(less.size() - keep * 3) > absf(idx.size() - keep * 3):
			break
		idx = less
	var at := {}
	var used := PackedInt32Array()
	var packed := PackedInt32Array()
	packed.resize(idx.size())
	for i in idx.size():
		var v := idx[i]
		if not at.has(v):
			at[v] = used.size()
			used.append(v)
		packed[i] = at[v]
	var out := arrays.duplicate()
	out[Mesh.ARRAY_INDEX] = packed
	for k in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2, Mesh.ARRAY_COLOR]:
		if arrays[k] == null:
			continue
		var list = arrays[k].duplicate()
		list.resize(used.size())
		for i in used.size():
			list[i] = arrays[k][used[i]]
		out[k] = list
	var tan := PackedFloat32Array()
	tan.resize(used.size() * 4)
	for i in used.size():
		for c in 4:
			tan[i * 4 + c] = arrays[Mesh.ARRAY_TANGENT][used[i] * 4 + c]
	out[Mesh.ARRAY_TANGENT] = tan
	return out


## Positions alone, points at the same place made one: a surface that simplifies much further.
func bare(arrays: Array) -> Array:
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var at := {}
	var list := PackedVector3Array()
	var same := PackedInt32Array()
	same.resize(points.size())
	for i in points.size():
		var key := Vector3i((points[i] * 1000.0).round())
		if not at.has(key):
			at[key] = list.size()
			list.append(points[i])
		same[i] = at[key]
	var idx := PackedInt32Array()
	var src: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	for k in range(0, src.size(), 3):
		var a := same[src[k]]
		var b := same[src[k + 1]]
		var c := same[src[k + 2]]
		if a != b and b != c and c != a:
			idx.append(a)
			idx.append(b)
			idx.append(c)
	var out := []
	out.resize(Mesh.ARRAY_MAX)
	out[Mesh.ARRAY_VERTEX] = list
	out[Mesh.ARRAY_INDEX] = idx
	return out


func bake(path: String, target: String) -> void:
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path + ".json"))
	var blob := FileAccess.get_file_as_bytes(path + ".bin")
	var imp := ImporterMesh.new()
	var heavy := false
	for s in doc.surfaces:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = read(blob, s.pos)
		arrays[Mesh.ARRAY_NORMAL] = read(blob, s.nrm)
		arrays[Mesh.ARRAY_TANGENT] = read(blob, s.tan)
		arrays[Mesh.ARRAY_TEX_UV] = read(blob, s.uv)
		if s.has("uv2"):
			arrays[Mesh.ARRAY_TEX_UV2] = read(blob, s.uv2)
		arrays[Mesh.ARRAY_COLOR] = read(blob, s.col)
		arrays[Mesh.ARRAY_INDEX] = read(blob, s.idx)
		arrays = lighter(arrays, int(doc.get("keep", 0)))
		heavy = heavy or arrays[Mesh.ARRAY_INDEX].size() > int(doc.get("lod_over", 30000)) * 3
		imp.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, null, s.name, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	if heavy:
		imp.generate_lods(25.0, 60.0, [])
	var mesh := imp.get_mesh()
	mesh.resource_name = path.get_file()
	var meta: Dictionary = revive(doc.get("meta", {}))
	for k in meta:
		mesh.set_meta(k, meta[k])
	var faces := PackedVector3Array()
	if doc.has("solid"):
		faces = read(blob, doc.solid)
	# Collision taken from a level of detail of the mesh itself (trunks, roots, limbs).
	var share := int(doc.get("solid_triangles", 0))
	if share > 0:
		for i in imp.get_surface_count():
			var arrays := bare(imp.get_surface_arrays(i))
			var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			var rough := ImporterMesh.new()
			rough.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays)
			rough.generate_lods(25.0, 60.0, [])
			for l in rough.get_surface_lod_count(0):
				var less: PackedInt32Array = rough.get_surface_lod_indices(0, l)
				if absf(less.size() - share * 3) > absf(idx.size() - share * 3):
					break
				idx = less
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			for k in idx:
				faces.append(points[k])
	if not faces.is_empty():
		mesh.set_meta("solids", slices(faces))
	var err := ResourceSaver.save(mesh, target, ResourceSaver.FLAG_COMPRESS)
	var lods := []
	for i in imp.get_surface_count():
		var l := [imp.get_surface_arrays(i)[Mesh.ARRAY_INDEX].size() / 3]
		for k in imp.get_surface_lod_count(i):
			l.append(imp.get_surface_lod_indices(i, k).size() / 3)
		lods.append(l)
	print("%s: %s, %d surfaces, triangles %s, collision %d, %.2f Mo" % [target.get_file(), error_string(err), mesh.get_surface_count(), lods, faces.size() / 3, FileAccess.get_file_as_bytes(target).size() / 1048576.0])
