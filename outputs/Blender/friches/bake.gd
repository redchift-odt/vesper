extends SceneTree
## Turns the raw meshes of ruins_models.py and props.py into compressed .res meshes with levels
## of detail. The game loads them directly, without any import step.
## godot --headless --path outputs/VesperGodot -s <this file> -- <raw folder> <output folder> [name ...]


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


func bake(path: String, target: String) -> void:
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path + ".json"))
	var blob := FileAccess.get_file_as_bytes(path + ".bin")
	var imp := ImporterMesh.new()
	for s in doc.surfaces:
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = read(blob, s.pos)
		arrays[Mesh.ARRAY_NORMAL] = read(blob, s.nrm)
		arrays[Mesh.ARRAY_TANGENT] = read(blob, s.tan)
		arrays[Mesh.ARRAY_TEX_UV] = read(blob, s.uv)
		arrays[Mesh.ARRAY_COLOR] = read(blob, s.col)
		arrays[Mesh.ARRAY_INDEX] = read(blob, s.idx)
		imp.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, null, s.name, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	# Light models keep every triangle: simplification only pays on the big houses.
	if doc.surfaces.any(func(q: Dictionary) -> bool: return read(blob, q.idx).size() > 90000):
		imp.generate_lods(25.0, 60.0, [])
	var mesh := imp.get_mesh()
	mesh.resource_name = path.get_file()
	var meta: Dictionary = revive(doc.get("meta", {}))
	for k in meta:
		mesh.set_meta(k, meta[k])
	if doc.has("solid"):
		mesh.set_meta("solid", read(blob, doc.solid))
	var err := ResourceSaver.save(mesh, target, ResourceSaver.FLAG_COMPRESS)
	var lods := []
	for i in imp.get_surface_count():
		lods.append(imp.get_surface_lod_count(i))
	print("%s: %s, %d surfaces, lods %s, %.2f MB" % [target.get_file(), error_string(err), mesh.get_surface_count(), lods, FileAccess.get_file_as_bytes(target).size() / 1048576.0])
