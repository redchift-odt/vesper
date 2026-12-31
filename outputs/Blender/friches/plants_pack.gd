extends SceneTree
## Turns the grown trees (work/cc0/bake/<tree>.glb, from plants_grown.py) into compressed meshes the game
## loads at once: friches/models/plants/<tree>.res, one Resource whose metadata holds the meshes by name.
## godot --headless --path outputs/VesperGodot -s <this file> -- [src=<folder>] [out=<folder>] <tree> [...]


func _initialize() -> void:
	var src := ProjectSettings.globalize_path("res://").path_join("../../work/cc0/bake").simplify_path()
	var out := ProjectSettings.globalize_path("res://friches/models/plants")
	var names := []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("src="):
			src = a.substr(4)
		elif a.begins_with("out="):
			out = a.substr(4)
		else:
			names.append(a)
	for n: String in names:
		pack(n, src, out)
	quit()


func pack(name: String, src: String, out: String) -> void:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(src.path_join(name + ".glb"), state) != OK:
		push_error("plants_pack: %s" % name)
		return
	var scene: Node = doc.generate_scene(state)
	var box := Resource.new()
	var told := []
	for piece in scene.find_children("*", "MeshInstance3D", true, false):
		var from: Mesh = piece.mesh
		var mesh := ArrayMesh.new()
		var count := 0
		for s in from.get_surface_count():
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, from.surface_get_arrays(s), [], {}, Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
			count += from.surface_get_array_index_len(s) / 3
		box.set_meta(String(piece.name), mesh)
		told.append("%s %d" % [String(piece.name).trim_prefix(name + "_"), count])
		if String(piece.name).ends_with("_leaf1") or String(piece.name).ends_with("_leaf2"):
			var picture := out.path_join("../../tex/plants/%s.webp" % name.trim_suffix("_b").trim_suffix("_c")).simplify_path()
			if not FileAccess.file_exists(picture):
				picture = ProjectSettings.globalize_path("res://friches/tex/plants/" + picture.get_file())
			var level := String(piece.name).right(1)
			var shade := solid(from, picture, 3 if level == "2" else (1 if count > 9000 else 2))
			box.set_meta(name + "_shade" + level, shade)
			told.append("shade%s %d" % [level, shade.surface_get_array_index_len(0) / 3])
	scene.free()
	var path := out.path_join(name + ".res")
	ResourceSaver.save(box, path, ResourceSaver.FLAG_COMPRESS)
	print("%s : %d Ko, triangles : %s" % [name, FileAccess.get_file_as_bytes(path).size() / 1024, ", ".join(told)])


## The sprays of a far tree cut in small plain triangles, kept where the picture has leaves: the sun draws
## their shadow without reading a texture (leaf_solid.gdshader).
## N: cuts along the side of a triangle.
func solid(from: Mesh, picture: String, N: int) -> ArrayMesh:
	var image := Image.load_from_file(picture)
	image.convert(Image.FORMAT_RGBA8)
	var size := image.get_size() / 8
	image.resize(size.x, size.y, Image.INTERPOLATE_TRILINEAR)
	var points := PackedVector3Array()
	var colors := PackedColorArray()
	var pieces := []                   # [leaves under the piece, three corners]
	var cover := 0.0
	for s in from.get_surface_count():
		var a := from.surface_get_arrays(s)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var u: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
		var c: PackedColorArray = a[Mesh.ARRAY_COLOR]
		var index: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		for t in range(0, index.size(), 3):
			var i := index[t]
			var j := index[t + 1]
			var k := index[t + 2]
			var first := points.size()
			var at := {}
			for y in N + 1:
				for x in N + 1 - y:
					var p := float(x) / N
					var q := float(y) / N
					at[Vector2i(x, y)] = first + at.size()
					points.append(v[i] * (1.0 - p - q) + v[j] * p + v[k] * q)
					colors.append(c[i] * (1.0 - p - q) + c[j] * p + c[k] * q)
			for y in N:
				for x in N - y:
					for up in [true, false]:
						if not up and x + y >= N - 1:
							continue
						var mid := Vector2(x + 1.0 / 3.0, y + 1.0 / 3.0) if up else Vector2(x + 2.0 / 3.0, y + 2.0 / 3.0)
						var p := mid.x / N
						var q := mid.y / N
						var leaves := leaf_share(image, u[i] * (1.0 - p - q) + u[j] * p + u[k] * q)
						cover += minf(leaves * 1.15, 1.0)        # as much shade as there are leaves
						pieces.append([leaves, at[Vector2i(x, y)], at[Vector2i(x + 1, y)], at[Vector2i(x, y + 1)]] if up
							else [leaves, at[Vector2i(x + 1, y)], at[Vector2i(x + 1, y + 1)], at[Vector2i(x, y + 1)]])
	pieces.sort_custom(func(m, n): return m[0] > n[0])
	pieces.resize(ceili(cover))
	# Only the corners in use are kept.
	var renamed := {}
	var out_points := PackedVector3Array()
	var out_colors := PackedColorArray()
	var out_index := PackedInt32Array()
	for p in pieces:
		for corner in [p[1], p[2], p[3]]:
			if not renamed.has(corner):
				renamed[corner] = out_points.size()
				out_points.append(points[corner])
				out_colors.append(colors[corner])
			out_index.append(renamed[corner])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = out_points
	arrays[Mesh.ARRAY_COLOR] = out_colors
	arrays[Mesh.ARRAY_INDEX] = out_index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func leaf_share(image: Image, uv: Vector2) -> float:
	var total := 0.0
	for d: Vector2 in [Vector2.ZERO, Vector2(1.5, 0.5), Vector2(-1.5, -0.5), Vector2(0.5, -1.5), Vector2(-0.5, 1.5)]:
		var p := uv * Vector2(image.get_size()) + d
		total += image.get_pixel(posmod(int(p.x), image.get_width()), posmod(int(p.y), image.get_height())).a
	return total / 5.0
