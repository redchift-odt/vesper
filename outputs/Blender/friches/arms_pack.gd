extends SceneTree
## Packs the baked weapons and hands for the game: compressed meshes in .scn scenes, sheets in WebP.
## godot --headless --path outputs/VesperGodot -s <this file> -- <work/arms/bake> <name> [...] [texonly] [meshonly]

## `out=<res folder>` sends the scene and the sheets elsewhere (the fishing rod: plus/peche).
var OUT := "res://friches/models/arms/"
var TEX := "res://friches/tex/arms/"
## Size of the sheets: colour, matter, relief.
var SIZES := {"A": [2048, 1024, 2048], "B": [1024, 1024, 1024], "H": [1024, 512, 1024]}

var src := ""


func _initialize() -> void:
	var args := Array(OS.get_cmdline_user_args())
	src = args.pop_front()
	var meshes := not "texonly" in args
	var sheets := not "meshonly" in args
	args.erase("texonly")
	args.erase("meshonly")
	for a: String in args.duplicate():
		if a.begins_with("out="):
			OUT = a.trim_prefix("out=")
			TEX = OUT
			SIZES.B = [1024, 512, 1024]
			args.erase(a)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	for n: String in args:
		if meshes:
			pack(n)
		if sheets:
			paint(n)
	quit()


func pack(name: String) -> void:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file(src.path_join(name + ".glb"), state, 8) != OK:
		push_error("arms_pack: %s" % name)
		return
	var scene: Node = doc.generate_scene(state)
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(src.path_join(name + ".json")))
	var root := Node3D.new()
	root.name = name.capitalize().replace(" ", "")
	if name.begins_with("hand_"):
		hand(scene, root, info)
	else:
		weapon(scene, root, info, name)
	scene.free()
	var packed := PackedScene.new()
	packed.pack(root)
	var path := OUT + name + ".scn"
	ResourceSaver.save(packed, path, ResourceSaver.FLAG_COMPRESS)
	root.free()
	print("%s %d Ko" % [path, FileAccess.get_file_as_bytes(path).size() / 1024])


func shrink(mesh: Mesh, name: String) -> ArrayMesh:
	var imp := ImporterMesh.new()
	for s in mesh.get_surface_count():
		var a := mesh.surface_get_arrays(s)
		var b := []
		b.resize(Mesh.ARRAY_MAX)
		for k in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TANGENT, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_BONES, Mesh.ARRAY_WEIGHTS, Mesh.ARRAY_INDEX]:
			b[k] = a[k]
		imp.add_surface(Mesh.PRIMITIVE_TRIANGLES, b, [], {}, null, "s%d" % s, 0 if b[Mesh.ARRAY_BONES] != null else Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	var out := imp.get_mesh()
	out.resource_name = name
	return out


func vec(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func weapon(scene: Node, root: Node3D, info: Dictionary, name: String) -> void:
	var parts := {}
	for piece: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		var bits := String(piece.name).split("__")
		if not parts.has(bits[0]):
			var n := Node3D.new()
			n.name = bits[0]
			n.position = vec(info.pivots[bits[0]])
			root.add_child(n)
			n.owner = root
			parts[bits[0]] = n
		var m := MeshInstance3D.new()
		m.name = "%s_%s_%s" % [bits[0], bits[1], bits[2]]
		m.mesh = shrink(piece.mesh, m.name)
		m.set_meta("tiers", bits[1])
		m.set_meta("matter", bits[2])
		parts[bits[0]].add_child(m)
		m.owner = root
	var marks := {}
	for k in info.marks:
		var q: Dictionary = info.marks[k]
		marks[k] = Transform3D(Basis(vec(q.x), vec(q.y), vec(q.z)), vec(q.at))
	root.set_meta("marks", marks)
	var holds := {}
	var path := src.path_join(name + "_holds.json")
	if FileAccess.file_exists(path):
		var list: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
		for k in list:
			var q: Dictionary = list[k]
			holds[k] = {"hand": q.hand, "part": q.part, "at": Transform3D(Basis(vec(q.x), vec(q.y), vec(q.z)), vec(q.at)), "pose": PackedFloat32Array(q.pose)}
	root.set_meta("holds", holds)


func hand(scene: Node, root: Node3D, info: Dictionary) -> void:
	var from: Skeleton3D = scene.find_children("*", "Skeleton3D", true, false)[0]
	var piece: MeshInstance3D = scene.find_children("*", "MeshInstance3D", true, false)[0]
	var rig := Skeleton3D.new()
	rig.name = "Rig"
	for b in from.get_bone_count():
		rig.add_bone(from.get_bone_name(b))
	for b in from.get_bone_count():
		rig.set_bone_parent(b, from.get_bone_parent(b))
		rig.set_bone_rest(b, from.get_bone_rest(b))
	rig.reset_bone_poses()
	root.add_child(rig)
	rig.owner = root
	var m := MeshInstance3D.new()
	m.name = "Skin"
	m.mesh = shrink(piece.mesh, "Hand")
	m.skin = piece.skin
	rig.add_child(m)
	m.owner = root
	m.skeleton = NodePath("..")
	root.set_meta("scale", float(info.scale))


func paint(name: String) -> void:
	for sheet in ["A", "B"]:
		var size: Array = SIZES["H" if name.begins_with("hand_") else sheet]
		for k in 3:
			var path := src.path_join("%s_%s_%s.png" % [name, sheet, ["COLOR", "ORM", "LOOK"][k]])
			if not FileAccess.file_exists(path):
				continue
			var im := Image.load_from_file(path)
			im.convert(Image.FORMAT_RGB8)
			if im.get_width() > size[k]:
				im.resize(size[k], size[k], Image.INTERPOLATE_LANCZOS if k < 2 else Image.INTERPOLATE_BILINEAR)
			var to := TEX + "%s_%s_%s.webp" % [name, sheet.to_lower(), ["c", "m", "n"][k]]
			im.save_webp(to, true, [0.86, 0.80, 0.92][k])
			print("%s %d Ko" % [to, FileAccess.get_file_as_bytes(to).size() / 1024])
