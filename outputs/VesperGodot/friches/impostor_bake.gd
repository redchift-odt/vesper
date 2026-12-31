extends SceneTree
## Takes the pictures of the trees that stand for them in the distance (impostor.gdshader):
## godot --path outputs/VesperGodot --position 9000,9000 -s res://friches/impostor_bake.gd -- [out=<folder>] [tree ...]
## Writes work/cc0/bake/far_<tree>_{color,normal,shade,depth}.png and models/plants/pictures.json; then
## `python outputs/Blender/friches/pack_plants.py far` turns them into tex/plants/far_<tree>.webp.

const AROUND := 8
const ABOVE := 3
const RISE := 32.0
const TILE := 480
const MODELS := "res://friches/models/plants/"
const TEX := "res://friches/tex/plants/"

var flora = preload("res://friches/flora.gd")
var view: SubViewport
var stage: Node3D
var cam: Camera3D


func _initialize() -> void:
	call_deferred("run")


func run() -> void:
	var out := ProjectSettings.globalize_path("res://").path_join("../../work/cc0/bake").simplify_path()
	var trees := []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("out="):
			out = a.substr(4)
		else:
			trees.append(a)
	if trees.is_empty():
		trees = flora.TREES.keys()
	view = SubViewport.new()
	view.size = Vector2i(TILE, TILE)
	view.own_world_3d = true
	view.transparent_bg = true
	view.msaa_3d = Viewport.MSAA_DISABLED
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	stage = Node3D.new()
	view.add_child(stage)
	cam = Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.near = 0.1
	cam.far = 400.0
	view.add_child(cam)
	cam.current = true
	var path := MODELS + "pictures.json"
	var book := {"around": AROUND, "above": ABOVE, "rise": RISE, "trees": {}}
	if FileAccess.file_exists(path):
		book.trees = JSON.parse_string(FileAccess.get_file_as_string(path)).trees
	for name: String in trees:
		if FileAccess.file_exists(MODELS + name + ".res") or FileAccess.file_exists(MODELS + name + ".glb"):
			book.trees[name] = await shoot(name, out)
			print("photo ", name, " ", book.trees[name])
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(JSON.stringify(book, "\t"))
	file.close()
	quit()


func texture(name: String) -> Texture2D:
	var image := Image.load_from_file(TEX + name + ".webp")
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


func paint(color: String, options: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://friches/impostor_bake.gdshader")
	if color:
		m.set_shader_parameter("atlas", texture(color))
		m.set_shader_parameter("atlas_n", texture(color + "_n"))
	for k in options:
		m.set_shader_parameter(k, options[k])
	return m


func shoot(name: String, out: String) -> Array:
	var spec: Dictionary = flora.TREES[name]
	for c in stage.get_children():
		c.free()
	var meshes := {}
	if FileAccess.file_exists(MODELS + name + ".res"):
		var box: Resource = load(MODELS + name + ".res")
		for piece in box.get_meta_list():
			meshes[String(piece)] = box.get_meta(piece)
	else:
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		doc.append_from_file(MODELS + name + ".glb", state)
		var scene: Node = doc.generate_scene(state)
		for piece in scene.find_children("*", "MeshInstance3D", true, false):
			meshes[String(piece.name)] = piece.mesh
		scene.free()
	var wear: String = flora.look(name)
	var skins := [paint(wear, {"tint": spec.tint, "leaf": true}), paint(wear + "_trunk", {"leaf": false, "tint": Vector3(0.60, 0.62, 0.56)}), paint("", {"leaf": false, "plain": true, "tint": spec.limb})]
	if name.begins_with("weeper"):          # behind its curtain the wood stands in the dark
		skins[0].set_shader_parameter("cut", 0.32)
		for m in [skins[1], skins[2]]:
			m.set_shader_parameter("veil", 0.30)
	var box := AABB()
	# The middle level of detail is what the picture takes over from.
	for part in ["_wood1", "_leaf1"]:
		var node := MeshInstance3D.new()
		node.mesh = meshes[name + part]
		for s in node.mesh.get_surface_count():
			node.set_surface_override_material(s, skins[0] if part == "_leaf1" else skins[1 + mini(s, 1)])
		stage.add_child(node)
		box = box.merge(node.mesh.get_aabb()) if box.size.y > 0.0 else node.mesh.get_aabb()
	var middle := Vector3(0, maxf(box.position.y, -0.3) * 0.5 + box.end.y * 0.5, 0)
	var half := 0.0
	for k in 8:
		var p := box.get_endpoint(k)
		p.y = maxf(p.y, -0.3)
		half = maxf(half, Vector2(p.x, p.z).length() * 0.86)
	half = maxf(half, box.end.y - middle.y) * 1.03
	cam.size = half * 2.0
	for show in 4:
		for m in skins:
			m.set_shader_parameter("half_size", half)
			m.set_shader_parameter("show", show)
		var sheet := Image.create_empty(TILE * AROUND, TILE * ABOVE, false, Image.FORMAT_RGBA8)
		for row in ABOVE:
			for column in AROUND:
				var yaw := column * TAU / AROUND
				var up := deg_to_rad(row * RISE)
				var to := Vector3(sin(yaw) * cos(up), sin(up), cos(yaw) * cos(up))
				cam.look_at_from_position(middle + to * 150.0, middle, Vector3.UP)
				await process_frame
				await RenderingServer.frame_post_draw
				var shot := view.get_texture().get_image()
				shot.convert(Image.FORMAT_RGBA8)
				sheet.blit_rect(shot, Rect2i(0, 0, TILE, TILE), Vector2i(column * TILE, row * TILE))
		sheet.save_png(out.path_join("far_%s_%s.png" % [name, ["color", "normal", "shade", "depth"][show]]))
	return [snappedf(middle.y, 0.001), snappedf(half, 0.001), 0, 0]
