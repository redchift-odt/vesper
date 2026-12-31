extends SceneTree
## Packs the raw models of works_lib.py into one compressed .res each: meshes cut in cells with levels
## of detail, light collision shapes, and the marks the game reads (metadata).
## godot --headless --path outputs/VesperGodot -s res://friches/sites/works/bake.gd -- <raw folder> <output folder> [name ...]


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	DirAccess.make_dir_recursive_absolute(args[1])
	var names := Array(args.slice(2))
	if names.is_empty():
		for f in DirAccess.get_files_at(args[0]):
			if f.ends_with(".json"):
				names.append(f.get_basename())
	for n in names:
		bake(args[0].path_join(n), args[1].path_join(n + ".res"))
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


## Collision shapes to the nearest four millimetres: their floats then compress to half their size.
func tidy(points: PackedVector3Array) -> PackedVector3Array:
	for i in points.size():
		points[i] = (points[i] * 256.0).round() / 256.0
	return points


## Shade (g) and wear (b) in 64 and 32 steps, which no eye tells from 256 on a scanned surface; r and a are tables.
func calm(colors: PackedColorArray) -> PackedColorArray:
	for i in colors.size():
		var c := colors[i]
		colors[i] = Color(c.r, roundf(c.g * 63.75) / 63.75, roundf(c.b * 31.875) / 31.875, c.a)
	return colors


func bake(path: String, target: String) -> void:
	var doc: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path + ".json"))
	var blob := FileAccess.get_file_as_bytes(path + ".bin")
	var out := Resource.new()
	var cells := []
	var tris := 0
	for c in doc.cells:
		var imp := ImporterMesh.new()
		var big := false
		for s in c.surfaces:
			var arrays := []
			arrays.resize(Mesh.ARRAY_MAX)
			arrays[Mesh.ARRAY_VERTEX] = read(blob, s.pos)
			arrays[Mesh.ARRAY_NORMAL] = read(blob, s.nrm)
			arrays[Mesh.ARRAY_TANGENT] = read(blob, s.tan)
			arrays[Mesh.ARRAY_TEX_UV] = read(blob, s.uv)
			arrays[Mesh.ARRAY_COLOR] = calm(read(blob, s.col))
			arrays[Mesh.ARRAY_INDEX] = read(blob, s.idx)
			tris += arrays[Mesh.ARRAY_INDEX].size() / 3
			big = big or arrays[Mesh.ARRAY_INDEX].size() > 9000
			imp.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, null, s.name, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
		if big and c.reach == 0.0:
			imp.generate_lods(25.0, 60.0, [])
		cells.append({"mesh": imp.get_mesh(), "reach": c.reach})
	out.set_meta("cells", cells)
	out.set_meta("solids", doc.solids.map(func(q: Array) -> PackedVector3Array: return tidy(read(blob, q))))
	var marks: Dictionary = revive(doc.meta)
	for k in marks:
		out.set_meta(k, marks[k])
	var err := ResourceSaver.save(out, target, ResourceSaver.FLAG_COMPRESS)
	print("%s: %s, %d triangles, %d cellules, %d formes, %.2f Mo" % [target.get_file(), error_string(err), tris, cells.size(), doc.solids.size(), FileAccess.get_file_as_bytes(target).size() / 1048576.0])
