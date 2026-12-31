extends RefCounted
## Vegetation of Les Friches, built from CC0 scans prepared in Blender (see models/plants, tex/plants and
## outputs/Blender/friches/plants_*.py). Trees, bushes, ivy and undergrowth are instanced in chunks with
## cross-fading levels of detail; grass, seed heads, dead leaves and pebbles are laid by cover.gd.
## The architecture calls tree, bush, strand, curtain, roof_garden, ivy_carpet, trunk_ivy and wall_ivy.

const Pix := preload("res://friches/pix.gd")
const TEX := "res://friches/tex/plants/"
const CELL := 2.0
const CAST := GeometryInstance3D.SHADOW_CASTING_SETTING_ON
const SHADE := GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
const HALF := 1024                   # half-width of the great map
const SIDE := 1024                   # cells of the occupancy grid across it
const TOWN := 180                    # half-width of the old city, planted once and for all at loading
const MAP := 720                     # its land maps: half a metre per pixel
const LANES := "res://friches/tex/ground/lanes.png"       # roads and trails, drawn by plants_world.py
const CROWNS := "res://friches/tex/ground/crowns.png"     # cover of the woods, same script
const WOODS := "res://friches/models/plants/woods.bin"    # every tree of the country, same script
## Order of the layers in the undergrowth texture array (written in UV2.x by plants_under.py).
const UNDER := ["fern", "nettle", "hogweed", "amaranth", "dock", "celandine", "dandelion", "sorrel", "empodium", "periwinkle"]
## The next layers, for the regions of the great map (plants_wild.py): [end of the scanned mesh, end of its
## picture (0: none), throws a shadow, glow in the dark: colour and where on the plant it starts].
const WILD_UNDER := {
	"heather": [Vector2(13, 17), Vector2(80, 100), true, null],
	"gorse": [Vector2(20, 26), Vector2(160, 190), true, null],
	"marram": [Vector2(16, 21), Vector2(105, 130), true, null],
	"sedge": [Vector2(14, 18), Vector2(85, 105), true, null],
	"cattail": [Vector2(18, 23), Vector2(85, 105), true, null],
	"lily": [Vector2(70, 90), Vector2.ZERO, false, Color(0.10, 0.34, 0.30, 0.55)],
	"mushroom": [Vector2(18, 24), Vector2.ZERO, false, Color(0.16, 0.62, 0.52, 0.5)],
	"daisy": [Vector2(10, 14), Vector2(48, 62), false, Color(0.42, 0.24, 0.06, 0.9)],
	"gazania": [Vector2(10, 14), Vector2(48, 62), false, Color(0.40, 0.17, 0.04, 0.7)],
	"bluebell": [Vector2(12, 16), Vector2(56, 72), false, null],
	"foxglove": [Vector2(17, 22), Vector2(95, 115), true, null],
	"lupin": [Vector2(14, 19), Vector2(90, 110), true, null],
	"thrift": [Vector2(24, 32), Vector2.ZERO, false, null],
	"wrack": [Vector2(46, 58), Vector2.ZERO, false, null],
	"shell": [Vector2(14, 18), Vector2.ZERO, false, null],
	"poppy": [Vector2(11, 15), Vector2(70, 90), false, null],
	"cornflower": [Vector2(11, 15), Vector2(60, 78), false, null],
	"meadowsweet": [Vector2(13, 17), Vector2(80, 100), false, null],
	"iris": [Vector2(15, 20), Vector2(70, 90), true, null],
	"clover": [Vector2(20, 27), Vector2.ZERO, false, null],
	"goldenrod": [Vector2(14, 19), Vector2(90, 110), true, null],
	"plume": [Vector2(18, 24), Vector2(120, 145), true, null],
	"hydrangea": [Vector2(16, 21), Vector2(110, 135), true, null],
	"sunflower": [Vector2(22, 28), Vector2(110, 135), true, null],
	"bindweed": [Vector2(22, 30), Vector2.ZERO, false, null],
}
## Most of them share the layers "posy", "verge" and "glade".
const WILD_LAYERS := ["heather", "gorse", "cattail", "lily", "mushroom", "daisy", "gazania", "glade", "posy", "verge"]
## height: metres at size 1; trunk: its radius; hook: height of the limb a rope can hold; far: where the
## picture takes over; leaf, bark: textures borrowed from another tree; crown: radius of the shade.
## of: the tree whose bark and leaves another shape borrows. supple: metres its hanging stems swing.
const TREES := {
	"plane": {"height": 15.0, "trunk": 0.55, "hook": 5.0, "crown": 7.4, "glass": 0.95, "tint": Vector3(1.0, 1.0, 0.92), "moss": 0.6, "limb": Vector3(0.080, 0.070, 0.056)},
	"plane_b": {"of": "plane", "height": 13.0, "trunk": 0.55, "hook": 4.0, "crown": 7.8, "glass": 0.95, "tint": Vector3(1.0, 1.0, 0.92), "moss": 0.6, "limb": Vector3(0.080, 0.070, 0.056)},
	"plane_c": {"of": "plane", "height": 17.0, "trunk": 0.48, "hook": 7.0, "crown": 5.6, "glass": 0.95, "tint": Vector3(1.0, 1.0, 0.92), "moss": 0.6, "limb": Vector3(0.080, 0.070, 0.056)},
	"ash": {"height": 12.5, "trunk": 0.36, "hook": 6.0, "crown": 4.8, "glass": 1.0, "tint": Vector3(1.0, 1.0, 0.92), "moss": 0.45, "limb": Vector3(0.091, 0.077, 0.063)},
	"ash_b": {"of": "ash", "height": 11.0, "trunk": 0.42, "hook": 5.0, "crown": 4.8, "glass": 1.0, "tint": Vector3(1.0, 1.0, 0.92), "moss": 0.45, "limb": Vector3(0.091, 0.077, 0.063)},
	"ash_c": {"of": "ash", "height": 14.0, "trunk": 0.30, "hook": 7.0, "crown": 3.4, "glass": 1.0, "tint": Vector3(1.0, 1.0, 0.92), "moss": 0.45, "limb": Vector3(0.091, 0.077, 0.063)},
	"fig": {"height": 9.0, "trunk": 0.45, "hook": 5.0, "crown": 3.8, "tint": Vector3(1.0, 1.0, 0.95), "moss": 0.7, "limb": Vector3(0.065, 0.058, 0.043)},
	"giant": {"height": 20.0, "trunk": 1.3, "hook": 12.0, "crown": 15.0, "tint": Vector3(1.0, 1.0, 0.95), "moss": 0.85, "limb": Vector3(0.067, 0.061, 0.050)},
	"beech": {"height": 31.0, "trunk": 0.85, "hook": 13.0, "crown": 8.5, "glass": 1.1, "tint": Vector3(1.08, 1.02, 0.70), "moss": 0.8, "limb": Vector3(0.070, 0.066, 0.052)},
	"beech_b": {"of": "beech", "height": 28.0, "trunk": 0.85, "hook": 11.0, "crown": 8.8, "glass": 1.1, "tint": Vector3(1.08, 1.02, 0.70), "moss": 0.8, "limb": Vector3(0.070, 0.066, 0.052)},
	"beech_c": {"of": "beech", "height": 33.0, "trunk": 0.62, "hook": 15.0, "crown": 6.0, "glass": 1.1, "tint": Vector3(1.08, 1.02, 0.70), "moss": 0.7, "limb": Vector3(0.070, 0.066, 0.052)},
	"birch": {"height": 16.0, "trunk": 0.2, "hook": 7.0, "crown": 3.2, "glass": 0.9, "tint": Vector3(1.0, 1.0, 1.0), "moss": 0.15, "limb": Vector3(0.20, 0.18, 0.15), "variety": 0.7},
	"birch_b": {"of": "birch", "height": 14.5, "trunk": 0.3, "hook": 6.0, "crown": 3.4, "glass": 0.9, "tint": Vector3(1.0, 1.0, 1.0), "moss": 0.15, "limb": Vector3(0.20, 0.18, 0.15), "variety": 0.7},
	"birch_c": {"of": "birch", "height": 17.0, "trunk": 0.16, "hook": 8.0, "crown": 2.6, "glass": 0.9, "tint": Vector3(1.0, 1.0, 1.0), "moss": 0.15, "limb": Vector3(0.20, 0.18, 0.15), "variety": 0.7},
	"pine": {"height": 12.0, "trunk": 0.32, "hook": 6.0, "crown": 5.0, "glass": 0.45, "tint": Vector3(1.0, 1.0, 1.0), "moss": 0.1, "limb": Vector3(0.115, 0.078, 0.052)},
	"pine_b": {"of": "pine", "height": 9.0, "trunk": 0.32, "hook": 4.0, "crown": 5.0, "glass": 0.45, "tint": Vector3(1.0, 1.0, 1.0), "moss": 0.1, "limb": Vector3(0.115, 0.078, 0.052)},
	"pine_c": {"of": "pine", "height": 15.0, "trunk": 0.34, "hook": 8.0, "crown": 4.4, "glass": 0.45, "tint": Vector3(1.0, 1.0, 1.0), "moss": 0.1, "limb": Vector3(0.115, 0.078, 0.052)},
	"weeper": {"height": 11.0, "trunk": 0.5, "hook": 5.0, "crown": 5.5, "glass": 1.1, "supple": 0.34, "tint": Vector3(1.0, 1.0, 0.95), "moss": 0.5, "limb": Vector3(0.075, 0.065, 0.045)},
	"weeper_b": {"of": "weeper", "height": 8.6, "trunk": 0.5, "hook": 3.5, "crown": 5.0, "glass": 1.1, "supple": 0.34, "tint": Vector3(1.0, 1.0, 0.95), "moss": 0.5, "limb": Vector3(0.075, 0.065, 0.045)},
	"weeper_c": {"of": "weeper", "height": 13.0, "trunk": 0.46, "hook": 6.0, "crown": 4.6, "glass": 1.1, "supple": 0.34, "tint": Vector3(1.0, 1.0, 0.95), "moss": 0.5, "limb": Vector3(0.075, 0.065, 0.045)},
	"thorn": {"height": 5.5, "trunk": 0.22, "hook": 3.0, "crown": 2.4, "glass": 0.8, "tint": Vector3(0.95, 1.0, 0.95), "moss": 0.5, "limb": Vector3(0.072, 0.066, 0.056)},
	"apple": {"height": 5.5, "trunk": 0.2, "hook": 3.0, "crown": 2.6, "glass": 0.9, "tint": Vector3(1.0, 1.0, 0.95), "moss": 0.45, "limb": Vector3(0.075, 0.066, 0.052)},
}
## Kinds of woods.bin, in the order of plants_world.py. TALL: those that are trees.
const WILD := ["beech", "plane", "ash", "fig", "giant", "birch", "pine", "weeper", "thorn", "apple", "laurel", "willow", "elder",
	"rock0", "rock1", "rock2", "rock3", "rock4", "rock5", "stone0", "stone1", "stone2", "stone3", "stone4", "stone5", "stone6",
	"log0", "pole0", "stump0", "stub0", "gorse"]
const TALL := ["beech", "plane", "ash", "fig", "giant", "birch", "pine", "weeper", "thorn", "apple"]
## The tree a place gets when it asks for one: [tree, size against the plane tree].
const LOCAL := {"forest": ["beech", 0.75], "rust": ["birch", 0.95], "coast": ["pine", 1.1], "marsh": ["weeper", 1.15], "highland": ["thorn", 1.5]}
## What covers the arena of each region: moss and clover, wet meadow, heather, tawny grass, sand; then two
## places with a ground of their own: a playing field in flower, tall grass (land.gdshaderinc).
const ARENAS := {"berceau": 1, "serres": 2, "beffroi": 3, "fonderies": 4, "azur": 5, "velodrome": 6, "cloche": 7}
const LEANING := ["pine", "thorn"]     # grown under the wind: they all lie the same way
## Who grows instead of a plant whose model is missing: [plant, size].
const STAND_IN := {"beech": ["giant", 1.35], "birch": ["ash", 1.1], "pine": ["plane", 0.75], "weeper": ["ash", 0.9],
	"thorn": ["fig", 0.5], "apple": ["fig", 0.55], "gorse": ["elder", 0.8]}

var world
var terrain
var batch
var rng := RandomNumberGenerator.new()
var patches := FastNoiseLite.new()
var occupancy := PackedByteArray()   # 2 m cells blocked by buildings
var trees: Array[Vector3] = []       # x, z, radius: the whole city while it is built, then what is near the player
var anchors: Array[Vector3] = []     # grapple points in the bigger crowns, until world.gd files them
var planted: Array[Vector3] = []     # trunks set since world.gd last filed them
var flower_spots: Array[Vector3] = []
var materials := {}
var kinds := {}                      # key -> {lods, chunk, xforms}
var images := {}
var textures := {}
var meshes := {}
var girth := {}                      # outline of the great trunk (models/plants/giant.json)
var cover = preload("res://friches/cover.gd").new()
var walls: Image
var shade: Image
var yards: Image                     # country: buildings, their surroundings, clearings (1 m per pixel)
var crowns: Image                    # country: cover of the trees (2 m per pixel)
var lanes: Image
var lanes_side := 8
var stained := false                 # a place has planted trees since the maps were sent
var yard_data := PackedByteArray()   # the same maps for the sowing: read by the worker threads, never written
var cover_data := PackedByteArray()
var lane_data := PackedByteArray()
var species: Array = []              # trees whose model is there
var shapes := {}                     # tree -> the shapes it comes in
var standing: Array = []             # [tree, foot, size, yaw] of the city, for their distant pictures
var pictures = null                  # {mesh, material, trees: {name: {layer}}}: trees seen from afar
var under_count := {}
var layers: Array = UNDER.duplicate()         # textures of the undergrowth, in the order of the array
var followers: Array[ShaderMaterial] = []     # plants bending away from the hunter and the beasts (world.update_fx)
var variants := {}                   # material with its fading distances -> copy
var blot: Image                      # round_blot()
var stains: Array = []               # leaf litter asked for before the map exists
var blots := {}


func setup(owner) -> void:
	world = owner
	terrain = owner.terrain
	batch = owner.batch
	rng.seed = 99
	patches.seed = 3
	patches.frequency = 0.03
	occupancy.resize(SIDE * SIDE)
	cover.reach = [0.65, 0.85, 1.0][world.quality]
	species = TREES.keys().filter(func(t: String) -> bool: return FileAccess.file_exists("res://friches/models/plants/%s.res" % t) or FileAccess.file_exists("res://friches/models/plants/%s.glb" % t))
	for t: String in species:
		shapes.get_or_add(look(t), []).append(t)
	if FileAccess.file_exists("res://friches/models/plants/wild.glb"):
		layers.append_array(WILD_LAYERS)
	read_images()
	for file in species + ["bushes", "under", "ivy", "deadwood"]:
		read_meshes(file)
	if layers.size() > UNDER.size():
		read_meshes("wild")
	girth = JSON.parse_string(FileAccess.get_file_as_string("res://friches/models/plants/giant.json"))
	under_count = JSON.parse_string(FileAccess.get_file_as_string("res://friches/models/plants/under.json")).plants
	if layers.size() > UNDER.size():
		under_count.merge(JSON.parse_string(FileAccess.get_file_as_string("res://friches/models/plants/wild.json")).plants)
	define_materials()
	open_pictures()
	define_kinds()
	world.stream.wilds.read_seeds()


# ---------------------------------------------------------------- resources

## Decode every image on the worker threads: the slowest part of the loading, and it splits perfectly.
func read_images() -> void:
	var names := []
	for t in shapes:
		names.append_array([t, t + "_n", t + "_trunk", t + "_trunk_n"])
	for t in ["bush", "ivy", "under", "ivyleaf", "furrow", "laurel", "willow", "hogweed", "log", "pole", "stump", "stub", "branch", "rock", "stone"]:
		names.append_array([t, t + "_n"])
	names.append_array(["blades", "seeds", "litter"])
	if layers.size() > UNDER.size():
		names.append_array(["wild", "wild_n"])
	for t in layers:
		for n in [t, t + "_n"]:
			if not n in names:
				names.append(n)
	var paths := []
	for n in names:
		paths.append(TEX + n + ".webp")
	for n in terrain.LAYERS:
		paths.append(terrain.TEX + n + ".webp")
		paths.append(terrain.TEX + n + "_n.webp")
	for path in [LANES, CROWNS]:
		if FileAccess.file_exists(path):
			paths.append(path)
	var out := []
	out.resize(paths.size())
	var job := func(i: int) -> void:
		if i >= names.size() and not paths[i] in [LANES, CROWNS]:
			out[i] = Pix.read(paths[i], Pix.AUTO, true)      # the ground: colour and height, direction and roughness
			return
		var image := Image.load_from_file(paths[i])
		for again in 20:
			# Another tool may be writing the file at this very moment.
			if image and not image.is_empty():
				break
			OS.delay_msec(100)
			image = Image.load_from_file(paths[i])
		if image == null or image.is_empty():
			push_error("flora: image illisible " + paths[i])
			image = Image.create_empty(1024, 1024, false, Image.FORMAT_RGBA8)
			image.fill(Color(0.2, 0.25, 0.12, 0.0) if not paths[i].ends_with("_n.webp") else Color(0.5, 0.5, 1.0))
		if not paths[i] in [LANES, CROWNS]:
			image.generate_mipmaps()
			if not names[i] in ["blades", "seeds", "litter"]:
				squeeze(image, String(names[i]).ends_with("_n"), names[i] in layers)
				image = Pix.trim(image)
		out[i] = image
	WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(job, paths.size()))
	for i in paths.size():
		images[String(paths[i]).get_file().get_basename() if i < names.size() else paths[i]] = out[i]


## Four times less video memory: leaves, barks and distant trees in the blocks of the graphics card. Reliefs of
## leaves and barks only use two directions, so each keeps a whole channel. The ground goes through pix.gd.
static func squeeze(image: Image, relief: bool, stacked: bool) -> void:
	if image.get_width() % 4 or image.get_height() % 4:
		return
	if relief:
		image.convert(Image.FORMAT_RGB8)
	elif image.get_format() == Image.FORMAT_RGB8:
		pass
	else:
		image.convert(Image.FORMAT_RGBA8)
	# Where the engine has no compressor the picture stays as it is.
	if stacked and not relief:
		image.compress_from_channels(Image.COMPRESS_S3TC, Image.USED_CHANNELS_RGBA)        # one format for the whole stack
	else:
		image.compress(Image.COMPRESS_S3TC, Image.COMPRESS_SOURCE_NORMAL if relief else Image.COMPRESS_SOURCE_SRGB)


func tex(name: String) -> Texture2D:
	if not textures.has(name):
		textures[name] = ImageTexture.create_from_image(images[name])
	return textures[name]


func stack(names: Array, format: Image.Format) -> Texture2DArray:
	var list: Array[Image] = []
	for n in names:
		var image: Image = images[n]
		if not image.is_compressed() and image.get_format() != format:
			image.convert(format)
		list.append(image)
	# One layer in another format and the whole stack is refused: then none of them is compressed.
	var kinds_of := {}
	for image in list:
		kinds_of[[image.get_format(), image.get_size()]] = true
	if kinds_of.size() > 1:
		for image in list:
			if image.is_compressed():
				image.decompress()
			image.convert(format)
	var t := Texture2DArray.new()
	t.create_from_images(list)
	return t


## The tree whose bark and leaves this one wears.
static func look(tree: String) -> String:
	return TREES[tree].get("of", tree)


func read_meshes(file: String) -> void:
	var packed := "res://friches/models/plants/%s.res" % file
	if ResourceLoader.exists(packed):        # plants_pack.gd: compressed, several times faster to read
		var box: Resource = load(packed)
		for name in box.get_meta_list():
			meshes[String(name)] = box.get_meta(name)
		return
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file("res://friches/models/plants/%s.glb" % file, state) != OK:
		push_error("flora: %s.glb" % file)
		return
	var root: Node = doc.generate_scene(state)
	for piece in root.find_children("*", "MeshInstance3D", true, false):
		meshes[String(piece.name)] = piece.mesh
	root.free()


func leaf(atlas: String, options := {}) -> ShaderMaterial:
	var m: ShaderMaterial = world.shader("foliage")
	m.set_shader_parameter("atlas", tex(atlas))
	m.set_shader_parameter("atlas_n", tex(atlas + "_n"))
	for k in options:
		m.set_shader_parameter(k, options[k])
	return m


func bark(name: String, options := {}) -> ShaderMaterial:
	var m: ShaderMaterial = world.shader("bark")
	if name:
		m.set_shader_parameter("albedo", tex(name))
		m.set_shader_parameter("normal_tex", tex(name + "_n"))
	m.set_shader_parameter("detail", tex("furrow"))
	m.set_shader_parameter("detail_n", tex("furrow_n"))
	m.set_shader_parameter("moss", terrain.layer_texture("moss", images))
	for k in options:
		m.set_shader_parameter(k, options[k])
	return m


func grass(atlas: String, mode: int, options := {}) -> ShaderMaterial:
	var m: ShaderMaterial = world.shader("tuft" if mode in [1, 2] else "grass")
	if atlas:
		m.set_shader_parameter("atlas", tex(atlas))
	m.set_shader_parameter("mode", mode)
	m.set_shader_parameter("reach", cover.reach)
	terrain.share(m)
	for k in options:
		m.set_shader_parameter(k, options[k])
	return m


func define_materials() -> void:
	materials.grass = grass("blades", 0, {"spacing": 0.3})
	materials.lawn = grass("blades", 0)
	materials.flowers = grass("seeds", 1, {"spacing": 0.8})
	materials.litter = grass("litter", 2, {"spacing": 0.6})
	materials.pebbles = grass("", 3, {"spacing": 0.9})
	materials.roof_grass = grass("blades", 0, {"field": false, "stature": 0.42, "wind_strength": 1.3, "dryness": 0.75})
	materials.reed = grass("blades", 0, {"field": false, "stature": 1.7, "dryness": 0.45})
	materials.reed_head = grass("seeds", 1, {"field": false, "stature": 1.35, "dryness": 0.8})
	var m: ShaderMaterial = world.shader("under")
	var normals := []
	var glows := PackedVector4Array()
	glows.resize(24)
	glows.fill(Vector4(0, 0, 0, 1))
	for i in layers.size():
		normals.append(layers[i] + "_n")
		var glow = WILD_UNDER[layers[i]][3] if WILD_UNDER.has(layers[i]) else null
		if glow is Color:
			glows[i] = Vector4(glow.r, glow.g, glow.b, glow.a)
	m.set_shader_parameter("glows", glows)
	m.set_shader_parameter("atlas", stack(layers, Image.FORMAT_RGBA8))
	m.set_shader_parameter("atlas_n", stack(normals, Image.FORMAT_RGB8))
	var options := {"bend": 0.1, "flutter": 0.012, "pushed": true, "translucency": 0.65, "gloss": 0.3, "variety": 0.3}
	for o in options:
		m.set_shader_parameter(o, options[o])
	materials.fern = m
	followers = [materials.lawn, materials.roof_grass, materials.reed, materials.reed_head]


## Pictures of the trees, taken all around by impostor_bake.gd: a grid of views in one layer per tree.
func open_pictures() -> void:
	var book := "res://friches/models/plants/pictures.json"
	if not FileAccess.file_exists(book):
		return
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(book))
	var color: Array[Image] = []
	var normal: Array[Image] = []
	var trees_of := {}
	var frames := PackedVector4Array()
	for name: String in data.trees:
		if not name in species:
			continue
		var a := Image.load_from_file(TEX + "far_%s.webp" % name)
		var b := Image.load_from_file(TEX + "far_%s_n.webp" % name)
		a.convert(Image.FORMAT_RGBA8)
		b.convert(Image.FORMAT_RGBA8)
		a.generate_mipmaps()
		b.generate_mipmaps()
		a.compress_from_channels(Image.COMPRESS_S3TC, Image.USED_CHANNELS_RGBA)
		b.compress_from_channels(Image.COMPRESS_S3TC, Image.USED_CHANNELS_RGBA)
		trees_of[name] = {"layer": color.size()}
		color.append(a)
		normal.append(b)
		var f: Array = data.trees[name]
		frames.append(Vector4(f[0], f[1], f[2], f[3]))
	if color.is_empty():
		return
	var sheets := Texture2DArray.new()
	sheets.create_from_images(color)
	var reliefs := Texture2DArray.new()
	reliefs.create_from_images(normal)
	var m: ShaderMaterial = world.shader("impostor")
	m.set_shader_parameter("sheets", sheets)
	m.set_shader_parameter("reliefs", reliefs)
	m.set_shader_parameter("around", int(data.around))
	m.set_shader_parameter("above", int(data.above))
	m.set_shader_parameter("rise", float(data.rise))
	while frames.size() < 32:
		frames.append(Vector4(1, 1, 1, 1))
	m.set_shader_parameter("frames", frames)
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	pictures = {"mesh": quad, "material": m, "trees": trees_of}


## Register a plant. lods: [{mesh, materials, from, to, shadow, follow}] with from/to = (start, end) of the fades in metres.
func kind(key: String, lods: Array, chunk: float) -> void:
	var reach: float = [0.6, 0.8, 1.0][world.quality]
	var levels := []
	for i in lods.size():
		var l: Dictionary = lods[i]
		var from: Vector2 = l.get("from", Vector2.ZERO) * reach
		var to: Vector2 = l.to * (reach if i < lods.size() - 1 else 1.0)
		var mesh: Mesh = l.mesh.duplicate()
		for s in mesh.get_surface_count():
			var m: ShaderMaterial = l.materials[mini(s, l.materials.size() - 1)]
			if not m in [materials.roof_grass, materials.reed, materials.reed_head]:
				var id := [m, from, to]
				if not variants.has(id):
					variants[id] = m.duplicate()
					variants[id].set_shader_parameter("fade_in", from)
					variants[id].set_shader_parameter("fade_out", to)
					if l.get("follow", false):
						followers.append(variants[id])
				m = variants[id]
			mesh.surface_set_material(s, m)
		levels.append({"mesh": mesh, "from": from, "to": to, "shadow": l.get("shadow", GeometryInstance3D.SHADOW_CASTING_SETTING_OFF)})
	kinds[key] = {"lods": levels, "chunk": chunk, "xforms": []}


func define_kinds() -> void:
	var skins := {}                      # the shapes of a tree share their materials
	for t in species:
		var spec: Dictionary = TREES[t]
		var size: float = spec.height
		var wear := look(t)
		if not skins.has(wear):
			var silhouette: ShaderMaterial = world.shader("leaf_shade")
			silhouette.set_shader_parameter("atlas", tex(wear))
			silhouette.set_shader_parameter("bend", 0.02 * size)
			silhouette.set_shader_parameter("supple", spec.get("supple", 0.0))
			var outline: ShaderMaterial = world.shader("leaf_solid")
			outline.set_shader_parameter("bend", 0.02 * size)
			outline.set_shader_parameter("supple", spec.get("supple", 0.0))
			skins[wear] = [leaf(wear, {"tint": spec.tint, "bend": 0.02 * size, "flutter": 0.035, "supple": spec.get("supple", 0.0), "translucency": spec.get("glass", 0.6), "gloss": 0.35, "thin": 1.0, "variety": spec.get("variety", 0.35)}),
				[bark(wear + "_trunk", {"bend": 0.02 * size, "mossy": spec.moss, "detail_amount": 0.75 if t == "giant" else 0.45}),
				bark("", {"bend": 0.02 * size, "mossy": spec.moss * 0.5, "projected": true, "tint": spec.limb})], silhouette, outline]
		var leaves: ShaderMaterial = skins[wear][0]
		var wood: Array = skins[wear][1]
		var shade: ShaderMaterial = skins[wear][2]
		var plain: ShaderMaterial = skins[wear][3]
		var scan: bool = t in ["fig", "giant"]
		var near := Vector2(40, 50) * (1.8 if t == "giant" else 1.0)
		var fine := near if scan else Vector2(27, 35)          # the fine sprays only show from close by
		var far := Vector2(105, 125) * (1.6 if t == "giant" else 1.0)
		kind(t + "_wood", [
			{"mesh": meshes[t + "_wood0"], "materials": wood, "to": near},
			{"mesh": meshes[t + "_wood1"], "materials": wood, "from": near, "to": far},
			{"mesh": meshes[t + "_wood1"], "materials": wood, "to": far, "shadow": SHADE},
			{"mesh": meshes[t + "_wood2"], "materials": wood, "from": far, "to": Vector2(420, 460)}], 20.0)
		# Crowns throw the shadow of a lighter level: nobody can tell, and it halves the cost of the sun.
		kind(t + "_leaf", [
			{"mesh": meshes[t + "_leaf0"], "materials": [leaves], "to": fine},
			{"mesh": meshes[t + "_leaf1"], "materials": [leaves], "from": fine, "to": far},
			{"mesh": meshes[t + "_leaf1"], "materials": [shade], "to": Vector2(16, 16), "shadow": SHADE},
			{"mesh": meshes[t + "_shade1"], "materials": [plain], "from": Vector2(16, 16), "to": Vector2(56, 56), "shadow": SHADE},
			{"mesh": meshes[t + "_shade2"], "materials": [plain], "from": Vector2(56, 56), "to": Vector2.ONE * (far.x + far.y) * 0.5, "shadow": SHADE},
			{"mesh": meshes[t + "_leaf2"], "materials": [leaves], "from": far, "to": Vector2(420, 460)}], 20.0)
	for b in ["laurel", "willow", "elder"]:
		var near_mat := leaf("hogweed" if b == "elder" else b, {"bend": 0.12, "flutter": 0.012, "pushed": true, "gloss": 0.4})
		var card := leaf("bush", {"bend": 0.12, "flutter": 0.012})
		kind(b, [
			{"mesh": meshes[b + "_near"], "materials": [near_mat], "to": Vector2(15, 19), "shadow": CAST, "follow": true},
			{"mesh": meshes[b + "_mid"], "materials": [card], "from": Vector2(15, 19), "to": Vector2(60, 74), "shadow": CAST},
			{"mesh": meshes[b + "_far"], "materials": [card], "from": Vector2(60, 74), "to": Vector2(190, 220)}], 20.0)
	var under_card := leaf("under", {"bend": 0.1, "flutter": 0.0})
	for p in UNDER:
		for i in int(under_count[p]):
			var small: bool = p in ["dock", "celandine", "dandelion", "sorrel", "empodium"]
			var near := Vector2(9, 12) if small else Vector2(14, 18)
			kind("%s%d" % [p, i], [
				{"mesh": meshes["%s%d_near" % [p, i]], "materials": [materials.fern], "to": near, "shadow": GeometryInstance3D.SHADOW_CASTING_SETTING_OFF if small else CAST, "follow": true},
				{"mesh": meshes["%s%d_far" % [p, i]], "materials": [under_card], "from": near, "to": Vector2(34, 44) if small else Vector2(70, 90)}], 16.0)
	if layers.size() > UNDER.size():
		var wild_card := leaf("wild", {"bend": 0.1, "flutter": 0.0})
		for p: String in WILD_UNDER:
			var how: Array = WILD_UNDER[p]
			for i in int(under_count.get(p, 0)):
				var lods := [{"mesh": meshes["%s%d_near" % [p, i]], "materials": [materials.fern], "to": how[0], "shadow": CAST if how[2] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "follow": true}]
				if how[1] != Vector2.ZERO:
					lods.append({"mesh": meshes["%s%d_far" % [p, i]], "materials": [wild_card], "from": how[0], "to": how[1]})
				kind("%s%d" % [p, i], lods, 16.0)
		# Places drawn before the bluebells still ask for the flower they replaced.
		for i in int(under_count.get("bluebell", 0)):
			var same: Dictionary = kinds["bluebell%d" % i]
			kinds["heliophila%d" % i] = {"lods": same.lods, "chunk": same.chunk, "xforms": []}
			under_count["heliophila"] = i + 1
	var ivy := leaf("ivyleaf", {"sheen": 0.45, "tint": Vector3(0.84, 0.84, 0.9), "bend": 0.06, "flutter": 0.006, "gloss": 0.55, "translucency": 0.6, "variety": 0.3})
	var hang := leaf("ivyleaf", {"tint": Vector3(0.84, 0.84, 0.9), "bend": 0.35, "flutter": 0.01, "gloss": 0.55, "translucency": 0.85, "variety": 0.3})
	var ivy_card := leaf("ivy", {"sheen": 0.22, "tint": Vector3(0.80, 0.88, 0.80), "bend": 0.0, "flutter": 0.0, "gloss": 0.5, "translucency": 0.4, "variety": 0.25})
	var hang_card := leaf("ivy", {"sheen": 0.22, "tint": Vector3(0.80, 0.88, 0.80), "bend": 0.35, "flutter": 0.0, "gloss": 0.5, "translucency": 0.8, "variety": 0.25})
	for p in ["dense0", "dense1", "loose0", "loose1", "clump"]:
		kind("ivy_" + p, [
			{"mesh": meshes[p + "_near"], "materials": [ivy], "to": Vector2(17, 23)},
			{"mesh": meshes[p + "_far"], "materials": [ivy_card], "to": Vector2(300, 340)}], 16.0)
	for p in ["strand0", "strand1", "strand2"]:
		kind("ivy_" + p, [
			{"mesh": meshes[p + "_near"], "materials": [hang], "to": Vector2(24, 30), "shadow": CAST},
			{"mesh": meshes[p + "_far"], "materials": [hang_card], "from": Vector2(24, 30), "to": Vector2(220, 260), "shadow": CAST}], 20.0)
	for d in ["log0", "pole0", "stump0", "stub0", "branch0", "branch1", "branch2", "rock0", "rock1", "rock2", "rock3", "rock4", "rock5", "stone0", "stone1", "stone2", "stone3", "stone4", "stone5", "stone6"]:
		var dead := bark(d.left(-1), {"bend": 0.0, "detail_amount": 0.0, "mossy": 0.8 if d.left(-1) in ["log", "stump", "stub"] else 0.45, "wooded": d.left(-1) in ["rock", "stone", "log", "stump", "stub"]})
		var small: bool = d.begins_with("branch")
		kind(d, [
			{"mesh": meshes[d + "_0"], "materials": [dead], "to": Vector2(16, 20) if small else Vector2(34, 42), "shadow": CAST},
			{"mesh": meshes[d + "_1"], "materials": [dead], "from": Vector2(16, 20) if small else Vector2(34, 42), "to": Vector2(50, 60) if small else Vector2(170, 200)}], 24.0)
	# Driftwood: the same dead branches, bleached by the salt.
	var bleached := bark("branch", {"bend": 0.0, "detail_amount": 0.0, "mossy": 0.0, "tint": Vector3(3.0, 2.85, 2.6)})
	for i in 3:
		kind("drift%d" % i, [
			{"mesh": meshes["branch%d_0" % i], "materials": [bleached], "to": Vector2(20, 26), "shadow": CAST},
			{"mesh": meshes["branch%d_1" % i], "materials": [bleached], "from": Vector2(20, 26), "to": Vector2(80, 95)}], 24.0)
	if species.has("beech"):
		var skin := bark("beech_trunk", {"bend": 0.0, "detail_amount": 0.4, "mossy": 0.95})
		for i in 3:
			kind("root%d" % i, [
				{"mesh": rootage(i, 9, 6), "materials": [skin], "to": Vector2(26, 32), "shadow": CAST},
				{"mesh": rootage(i, 6, 4), "materials": [skin], "from": Vector2(26, 32), "to": Vector2(64, 78)}], 24.0)
	var none := [0.0, 0.0]
	kind("roof_grass", [
		{"mesh": cover.blades(26, 0.3, Vector2(0.006, 0.013), 3, none + [15.0, 24.0], 61), "materials": [materials.roof_grass], "to": Vector2(15, 24)},
		{"mesh": cover.blades(11, 0.34, Vector2(0.02, 0.04), 2, [15.0, 24.0, 110.0, 150.0], 62), "materials": [materials.roof_grass], "from": Vector2(13, 20), "to": Vector2(110, 180)}], 24.0)
	kind("reed", [
		{"mesh": cover.blades(16, 0.28, Vector2(0.012, 0.024), 4, none + [30.0, 45.0], 63, 0.6), "materials": [materials.reed], "to": Vector2(30, 52), "shadow": CAST},
		{"mesh": cover.blades(9, 0.3, Vector2(0.03, 0.05), 2, [30.0, 45.0, 120.0, 150.0], 64, 0.6), "materials": [materials.reed], "from": Vector2(24, 40), "to": Vector2(120, 180)}], 24.0)
	kind("reed_head", [
		{"mesh": cover.plumes(4, 0.25, none + [90.0, 120.0], 65), "materials": [materials.reed_head], "to": Vector2(90, 140)}], 24.0)


func add(key: String, xform: Transform3D) -> void:
	kinds[key].xforms.append(xform)


func upright(p: Vector3, s: float, yaw := INF) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, rng.randf() * TAU if yaw == INF else yaw).scaled(Vector3.ONE * s), p)


## Lying on the slope of the terrain (logs, stones, low rosettes).
func settled(x: float, z: float, s: float, sink := 0.0) -> Transform3D:
	var n: Vector3 = terrain.normal(x, z)
	var b := Basis(Quaternion(Vector3.UP, n)) * Basis(Vector3.UP, rng.randf() * TAU)
	return Transform3D(b.scaled(Vector3.ONE * s), Vector3(x, terrain.height(x, z) - sink, z))


# ---------------------------------------------------------------- calls from the architecture

func bush(p: Vector3, s: float) -> void:
	var wet: bool = Vector2(p.x, p.z).distance_to(terrain.LAKE) < 62.0 or (maxf(absf(p.x), absf(p.z)) > TOWN and p.y < terrain.WATER + 2.2)
	var pick := rng.randf()
	add("willow" if (wet and pick < 0.6) or pick < 0.22 else ("laurel" if pick < 0.75 else "elder"), upright(p, s * rng.randf_range(0.9, 1.15)))


func tree(p: Vector3, s: float, giant := false, ground := true) -> void:
	var name := "giant"
	if not giant:
		var near_lake: bool = Vector2(p.x, p.z).distance_to(terrain.LAKE) < 64.0
		var pick := rng.randf()
		if s < 0.55:
			name = "ash" if pick < 0.6 else "fig"
		elif near_lake:
			name = "fig" if pick < 0.5 else "ash"
		else:
			name = "plane" if pick < 0.46 else ("ash" if pick < 0.82 else "fig")
		if maxf(absf(p.x), absf(p.z)) > TOWN:
			# In the country every region has its own tree; s keeps meaning "about fifteen metres tall".
			var local: Array = LOCAL.get(terrain.atlas.region(p.x, p.z), [])
			if local and pick < 0.7 and local[0] in species:
				name = local[0]
				s *= local[1]
	if not giant:
		name = shape(name, fposmod(p.x * 0.37 + p.z * 0.73, 1.0))
	# The great trunk keeps its orientation: ivy and collisions follow its outline.
	var x := upright(p, s, 0.0 if giant else (rng.randf_range(-0.8, -0.27) if look(name) in LEANING else INF))
	add(name + "_wood", x)
	add(name + "_leaf", x)
	if ground:
		standing.append([name, p, s, x.basis.get_euler().y])
	stamp(p.x, p.z, s * TREES[name].crown, 0.8 if s > 0.4 else 0.0)
	var radius: float = s * TREES[name].trunk
	if s > 0.4 and ground:
		world.solid(p + Vector3.UP * 2.0, Basis(), Vector3(radius * 1.5, 4.0, radius * 1.5))
		trees.append(Vector3(p.x, p.z, radius + 0.8))
		planted.append(trees[-1])
		if s > 0.9 or giant:
			anchors.append(p + Vector3.UP * (TREES[name].hook * s))


## One group of vines falling from a ledge.
func strand(top: Vector3, length: float, out: Vector3) -> void:
	var native := [1.5, 2.8, 4.8]
	var pick := 0 if length < 2.05 else (1 if length < 3.7 else 2)
	var b := Basis(Vector3.UP, atan2(out.x, out.z) + rng.randf_range(-0.4, 0.4))
	b = b * Basis.from_scale(Vector3(rng.randf_range(0.85, 1.2), clampf(length / native[pick], 0.6, 1.6), rng.randf_range(0.85, 1.2)))
	add("ivy_strand%d" % pick, Transform3D(b, top + out * 0.08))


## Curtain of ivy hanging from a ledge: vines side by side, longest in the middle, with ragged ends.
func curtain(top: Vector3, out: Vector3, width: float, length: float) -> void:
	var across := Vector3(out.z, 0, -out.x)
	var n := maxi(1, roundi(width / 0.42))
	var room: float = top.y - terrain.height(top.x, top.z) - 0.15
	for i in n:
		var u := (i + rng.randf_range(0.2, 0.8)) / n - 0.5
		var l := minf(length * rng.randf_range(0.4, 1.0) * (1.0 - absf(u) * 0.8), room)
		if l > 0.7:
			strand(top + across * u * width + out * rng.randf_range(-0.06, 0.1), l, out)


## Grass, weeds, bushes and hanging vines on a roof or a broken slab.
func roof_garden(center: Vector3, half_x: float, half_z: float, frame: Basis, rich: float) -> void:
	var area := half_x * half_z * 4.0
	for i in mini(roundi(area * 1.5 * rich), 260):
		# Soil gathers in drifts: denser towards one side of the slab.
		var u := rng.randf_range(-1.0, 1.0)
		var v := rng.randf_range(-1.0, 1.0)
		if patches.get_noise_2d((center.x + u * half_x) * 9.0, (center.z + v * half_z) * 9.0 + center.y) < -0.12:
			continue
		add("roof_grass", upright(center + frame * Vector3(u * half_x, 0, v * half_z), rng.randf_range(0.5, 1.35)))
	for i in roundi(area * 0.05 * rich + rng.randf()):
		var p := center + frame * Vector3(rng.randf_range(-half_x, half_x) * 0.9, -0.02, rng.randf_range(-half_z, half_z) * 0.9)
		add(plant(["fern", "hogweed", "amaranth", "nettle", "dock", "empodium"][rng.randi() % 6]), upright(p, rng.randf_range(0.7, 1.15)))
	if rng.randf() < 0.6 * rich:
		bush(center + frame * Vector3(rng.randf_range(-half_x, half_x) * 0.7, -0.03, rng.randf_range(-half_z, half_z) * 0.7), rng.randf_range(0.5, 1.0))


func patch(key: String, at: Vector3, frame: Basis, s: float, roll := 0.12) -> void:
	add("ivy_" + key, Transform3D((frame * Basis(Vector3.BACK, rng.randf_range(-roll, roll))).scaled(Vector3.ONE * s), at))


## Dense ivy over a climbable wall, thinning into loose stems at the top and on the sides.
func ivy_carpet(center: Vector3, out: Vector3, width: float, height: float) -> void:
	var b := Basis(Vector3.UP, atan2(out.x, out.z))
	var across := b * Vector3.RIGHT
	var rows := maxi(1, roundi(height / 1.15))
	var cols := maxi(1, roundi(width / 1.15))
	for r in rows:
		for c in cols:
			var u := ((c + 0.5 + rng.randf_range(-0.2, 0.2)) / cols - 0.5) * width
			var v := ((r + 0.5 + rng.randf_range(-0.2, 0.2)) / rows - 0.5) * height
			var edge := r == rows - 1
			var key := "loose%d" % (rng.randi() % 2) if edge and rng.randf() < 0.6 else "dense%d" % (rng.randi() % 2)
			patch(key, center + across * u + Vector3.UP * v + out * rng.randf_range(0.0, 0.05), b, rng.randf_range(0.9, 1.12))
	# Stems that wander past the edges.
	for k in roundi((height * 2.0 + width) * 0.3):
		var side := rng.randi() % 3
		var u := width * (rng.randf_range(-0.5, 0.5) if side == 0 else (0.62 if side == 1 else -0.62))
		var v := height * (0.5 if side == 0 else rng.randf_range(-0.5, 0.35)) + (0.5 if side == 0 else 0.0)
		patch("loose%d" % (rng.randi() % 2), center + across * u + Vector3.UP * v + out * 0.01, b, rng.randf_range(0.7, 1.0), 0.45)


## Ivy climbing a wall from the ground, taller in places, open enough to show the stone.
func wall_ivy(center: Vector3, out: Vector3, width: float, height: float) -> void:
	var b := Basis(Vector3.UP, atan2(out.x, out.z))
	var across := b * Vector3.RIGHT
	var floor_y: float = maxf(center.y - height * 0.5, terrain.height(center.x, center.z) - 0.2)
	var cols := maxi(1, roundi(width / 1.0))
	for c in cols:
		var u := (c + 0.5) / cols - 0.5
		var top := (center.y + height * 0.5 - floor_y) * (1.0 - 1.1 * u * u) * rng.randf_range(0.5, 1.05)
		var y := 0.55
		while y < top:
			var t := y / maxf(top, 0.1)
			var key := ("dense%d" if rng.randf() > t * 0.8 else "loose%d") % (rng.randi() % 2)
			patch(key, Vector3(center.x, floor_y + y, center.z) + across * (u * width + rng.randf_range(-0.2, 0.2)) + out * rng.randf_range(0.0, 0.03), b, rng.randf_range(0.8, 1.1), 0.25)
			y += rng.randf_range(0.95, 1.2)


## Ivy wrapped around a trunk (the climbable great tree): clumps set on its real outline.
func trunk_ivy(base: Vector3, radius: float, height: float) -> void:
	var s := 1.35
	var rings: Array = girth.rings
	var y := 0.3
	while y < height:
		var row: Array = rings[clampi(int(y / s / girth.step), 0, rings.size() - 1)]
		var around := maxi(8, roundi(TAU * radius / 0.62))
		for k in around:
			if rng.randf() < 0.5 * y / height:
				continue
			var a := (k + rng.randf_range(0.2, 0.8)) * TAU / around - PI
			# The outline was measured in Blender: x stays, y becomes -z.
			var r: float = radius
			if not row.is_empty():
				r = float(row[clampi(int((a + PI) / TAU * 24.0), 0, 23)]) * s
			if r < 0.2:
				continue
			var out := Vector3(cos(a), 0, -sin(a))
			patch("clump", base + out * (r - 0.03) + Vector3.UP * (y + rng.randf_range(-0.15, 0.15)), Basis(Vector3.UP, atan2(out.x, out.z)), rng.randf_range(0.85, 1.15), 0.5)
		y += 0.55


## The roots of a giant: they leave its foot like buttresses, run through the moss and dive again.
func rootage(which: int, rings: int, sides: int) -> ArrayMesh:
	var r := RandomNumberGenerator.new()
	r.seed = 700 + which
	var v := PackedVector3Array()
	var normals := PackedVector3Array()
	var uv := PackedVector2Array()
	var shades := PackedColorArray()
	var index := PackedInt32Array()
	var count := 7 + which
	for k in count:
		var a := (k + r.randf_range(-0.3, 0.3)) * TAU / count
		var long := r.randf_range(2.2, 4.4)
		var thick := r.randf_range(0.17, 0.30)
		var bow := r.randf_range(-0.5, 0.5)
		var waves := r.randf_range(4.0, 8.0)
		var phase := r.randf() * TAU
		var line := PackedVector3Array()
		for j in rings:
			var t := float(j) / (rings - 1)
			var turn := a + bow * t * t + 0.16 * sin(t * waves + phase) * t
			var y := 0.62 * exp(-t * 7.0) + 0.05 + 0.10 * sin(t * waves * 1.6 + phase) * t - 0.34 * t * t * t
			line.append(Vector3(cos(turn), 0, sin(turn)) * (0.45 + long * t) + Vector3.UP * y)
		for j in rings:
			var t := float(j) / (rings - 1)
			var ahead := (line[mini(j + 1, rings - 1)] - line[maxi(j - 1, 0)]).normalized()
			var side := ahead.cross(Vector3.UP).normalized()
			var over := side.cross(ahead)
			var w := thick * (1.0 - 0.80 * t)
			for q in sides + 1:
				var b := q * TAU / sides
				var out := side * cos(b) + over * sin(b)
				# Higher than wide near the trunk.
				v.append(line[j] + side * cos(b) * w + over * sin(b) * w * lerpf(1.5, 0.9, minf(t * 3.0, 1.0)))
				normals.append(out)
				uv.append(Vector2(float(q) / sides * 0.6, t * long * 0.45))
				shades.append(Color(0.55 + 0.45 * maxf(sin(b), 0.0), 0.0, 0.0))
		var base := v.size() - rings * (sides + 1)
		for j in rings - 1:
			for q in sides:
				var c := base + j * (sides + 1) + q
				index.append_array([c, c + 1, c + sides + 1, c + 1, c + sides + 2, c + sides + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_COLOR] = shades
	arrays[Mesh.ARRAY_INDEX] = index
	var tool := SurfaceTool.new()
	tool.create_from_arrays(arrays)
	tool.generate_tangents()
	return tool.commit()


# ---------------------------------------------------------------- land maps

func occupy(rects: Array) -> void:
	for r: Rect2 in rects:
		var shrunk: Rect2 = r.grow(-0.8)
		var x0 := clampi(int((shrunk.position.x + HALF) / CELL), 0, SIDE - 1)
		var x1 := clampi(int((shrunk.end.x + HALF) / CELL), 0, SIDE - 1)
		var z0 := clampi(int((shrunk.position.y + HALF) / CELL), 0, SIDE - 1)
		var z1 := clampi(int((shrunk.end.y + HALF) / CELL), 0, SIDE - 1)
		for z in range(z0, z1 + 1):
			for x in range(x0, x1 + 1):
				occupancy[z * SIDE + x] = 1


## The buildings of the old city.
func mark_footprints(rects: Array) -> void:
	occupy(rects)
	# Same footprints for the shaders, with a soft halo that tells how close the walls are.
	var solid := Image.create_empty(MAP, MAP, false, Image.FORMAT_RGB8)
	var halo := Image.create_empty(MAP, MAP, false, Image.FORMAT_RGB8)
	var k := MAP / (2.0 * TOWN)
	var corner := Vector2(TOWN, TOWN)
	for r in rects:
		if is_plaza(r):
			continue
		solid.fill_rect(Rect2i(Rect2((r.position + corner) * k, r.size * k)), Color(1, 0, 0))
		var wide: Rect2 = r.grow(1.6)
		halo.fill_rect(Rect2i(Rect2((wide.position + corner) * k, wide.size * k)), Color(0, 1, 0))
	halo.resize(MAP / 6, MAP / 6, Image.INTERPOLATE_TRILINEAR)
	halo.resize(MAP, MAP, Image.INTERPOLATE_CUBIC)
	var a := solid.get_data()
	var b := halo.get_data()
	var both := PackedByteArray()
	both.resize(MAP * MAP * 2)
	for i in MAP * MAP:
		both[i * 2] = a[i * 3]
		both[i * 2 + 1] = b[i * 3 + 1]
	walls = Image.create_from_data(MAP, MAP, false, Image.FORMAT_RG8, both)


## The places of the great map: nothing grows in their buildings, little in their clearings.
## A place that nobody has built yet still gets its open ground.
func mark_places(places: Array, sites: Array) -> void:
	terrain.arenas.resize(8)
	terrain.arenas.fill(Vector4.ZERO)
	var dens := 0
	for p in places:
		if (p.kind == "arena" or ARENAS.has(p.key)) and dens < 8:
			terrain.arenas[dens] = Vector4(p.at.x, p.at.y, p.radius, ARENAS.get(p.key, ARENAS.get(p.region, 0)))
			dens += 1
	yards = Image.create_empty(2 * HALF, 2 * HALF, false, Image.FORMAT_RGBA8)
	yards.fill(Color(0, 0, 0, 1))
	var known := {}
	var rects := []
	var rounds := []
	for s in sites:
		known[s.key] = true
		rects.append_array(s.footprints)
		rounds.append_array(s.clearings)
	for p in places:
		if not known.has(p.key) and p.region != "town" and p.key != "cargo" and not ARENAS.has(p.key):
			rounds.append([Vector3(p.at.x, p.at.y, float(p.radius) * (0.95 if p.kind == "arena" else 0.7)), 0.75 if p.kind == "arena" else 0.5])
	for c in rounds:
		var size := maxi(4, roundi(c[0].z * 2.0))
		var spot := round_spot(size, Color(0, 0, 1), clampf(c[1], 0.0, 1.0))
		yards.blend_rect(spot, Rect2i(0, 0, size, size), Vector2i(roundi(c[0].x) + HALF - size / 2, roundi(c[0].y) + HALF - size / 2))
	for step in [[1.9, 0.3], [1.2, 0.65], [0.5, 0.95]]:
		for r: Rect2 in rects:
			fill_yard(r.grow(step[0]), Color(0, step[1], 0.4))
	for r: Rect2 in rects:
		fill_yard(r, Color(1, 1, 0.4))
	occupy(rects)


func fill_yard(r: Rect2, color: Color) -> void:
	yards.fill_rect(Rect2i(roundi(r.position.x) + HALF, roundi(r.position.y) + HALF, maxi(1, roundi(r.size.x)), maxi(1, roundi(r.size.y))), color)


## A soft disc of one colour, opaque in the middle.
func round_spot(size: int, color: Color, strength: float) -> Image:
	var g := GradientTexture2D.new()
	g.gradient = Gradient.new()
	g.gradient.colors = PackedColorArray([Color(color, strength), Color(color, strength * 0.85), Color(color, 0)])
	g.gradient.offsets = PackedFloat32Array([0.0, 0.6, 1.0])
	g.fill = GradientTexture2D.FILL_RADIAL
	g.fill_from = Vector2(0.5, 0.5)
	g.fill_to = Vector2(1.0, 0.5)
	g.width = size
	g.height = size
	var image := g.get_image()
	image.convert(Image.FORMAT_RGBA8)
	return image


func is_plaza(r: Rect2) -> bool:
	return r.has_point(terrain.PLAZA)


## Soft round stain of dead leaves under a crown.
## A soft round stain, painted once while the country loads: stamp() only shrinks it.
func round_blot(n: int) -> Image:
	var bytes := PackedByteArray()
	bytes.resize(n * n * 4)
	bytes.fill(255)
	for j in n:
		for i in n:
			var r := Vector2(i + 0.5 - n * 0.5, j + 0.5 - n * 0.5).length() / (n * 0.5)
			var a := lerpf(0.9, 0.65, r / 0.45) if r < 0.45 else lerpf(0.65, 0.0, minf((r - 0.45) / 0.55, 1.0))
			bytes[(j * n + i) * 4 + 3] = roundi(a * 255.0)
	return Image.create_from_data(n, n, false, Image.FORMAT_RGBA8, bytes)


func stamp(x: float, z: float, radius: float, strength: float) -> void:
	if strength <= 0.0:
		return
	if shade == null:
		stains.append([x, z, radius, strength])
		return
	var inside := maxf(absf(x), absf(z)) < TOWN - 4.0
	var half := float(TOWN if inside else HALF)
	var map := shade if inside else crowns
	var k := map.get_width() / (2.0 * half)
	var size := maxi(4, roundi(radius * 2.0 * k))
	var key := size if inside else -size
	if not blots.has(key):
		var image: Image = blot.duplicate()
		image.resize(size, size, Image.INTERPOLATE_BILINEAR)
		image.convert(map.get_format())
		blots[key] = image
	map.blend_rect(blots[key], Rect2i(0, 0, size, size), Vector2i(roundi((x + half) * k) - size / 2, roundi((z + half) * k) - size / 2))
	stained = true


## Send the stains of the trees planted since the maps were made.
func stain() -> void:
	if not stained or not terrain.maps.has("crowns"):
		return
	stained = false
	terrain.maps.crowns.update(crowns)
	terrain.maps.shade.update(shade)
	world.stream.middle = Vector2i(99999, 99999)


func blocked(x: float, z: float) -> bool:
	var i := int((x + HALF) / CELL)
	var j := int((z + HALF) / CELL)
	if i < 0 or j < 0 or i >= SIDE or j >= SIDE:
		return true
	return occupancy[j * SIDE + i] == 1


func open_ground(p: Vector2) -> bool:
	# Keep the hunting grounds clear of trees.
	for z in world.ZONES:
		if z.key != "camp" and p.distance_to(z.center) < z.radius * 0.8:
			return false
	return true


func near_wall(x: float, z: float, r: float) -> bool:
	return blocked(x + r, z) or blocked(x - r, z) or blocked(x, z + r) or blocked(x, z - r)


func trail_distance(p: Vector2) -> float:
	var a: Vector2 = terrain.CAMP + Vector2(0, -8)
	var b: Vector2 = terrain.PLAZA + Vector2(0, 20)
	var t := clampf((p - a).dot(b - a) / (b - a).length_squared(), 0.0, 1.0)
	return p.distance_to(a.lerp(b, t))


# ---------------------------------------------------------------- composition

func plant(name: String) -> String:
	return "%s%d" % [name, rng.randi() % int(under_count[name])]


func free_spot(x: float, z: float) -> bool:
	return absf(x) < 1010.0 and absf(z) < 1010.0 and not blocked(x, z) and terrain.height(x, z) > terrain.WATER + 0.2


func seed_plant(name: String, x: float, z: float, s: float) -> void:
	add(plant(name), Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * s), Vector3(x, terrain.height(x, z) - 0.03, z)))


## A drift of one species: dense in the middle, a few outliers.
func drift(name: String, x: float, z: float, radius: float, count: int, lo: float, hi: float) -> void:
	for i in count:
		var o := Vector2.from_angle(rng.randf() * TAU) * radius * pow(rng.randf(), 0.7)
		if free_spot(x + o.x, z + o.y):
			seed_plant(name, x + o.x, z + o.y, rng.randf_range(lo, hi) * (1.1 - 0.35 * o.length() / radius))


func camp_clear(p: Vector2, r: float) -> bool:
	return p.distance_to(terrain.CAMP) > r


## Plant the old city, then lay the ground of the whole map. parent: where the plants of the city go.
func scatter(quality: int, parent: Node3D) -> void:
	var t0 := Time.get_ticks_msec()
	shade = Image.create_empty(MAP, MAP, false, Image.FORMAT_RGBA8)
	shade.fill(Color(0, 0, 0, 1))
	open_maps()
	blot = round_blot(64)
	for s in stains:
		stamp(s[0], s[1], s[2], s[3])
	plant_trees()
	plant_walls()
	plant_kerbs()
	plant_meadows()
	plant_shore()
	var sower = world.stream.wilds.meadow
	terrain.publish(walls, shade, yards, crowns, lanes, sower.picture(sower.drift, 1024), sower.picture(sower.wide, 512), sower.picture(sower.tuft, 1024))
	stained = false
	for m in [materials.grass, materials.lawn, materials.flowers, materials.litter, materials.pebbles, materials.roof_grass, materials.reed, materials.reed_head]:
		terrain.share(m)
	for m: ShaderMaterial in variants.values():
		if m.get_shader_parameter("wooded"):
			m.set_shader_parameter("regions", terrain.maps.regions)
	var soil: ShaderMaterial = terrain.material(world, images)
	terrain.build_mesh(world, soil)
	world.stream.open_sheets(soil.get_shader_parameter("skin"), [materials.grass, materials.lawn, materials.flowers, materials.litter, materials.pebbles])
	var plain: ShaderMaterial = world.shader("bounce")
	terrain.share(plain)
	terrain.build_bounce(world, plain)
	flush(parent)
	lay_cover(quality)
	images.clear()
	print("flora: %d ms" % (Time.get_ticks_msec() - t0))


## Maps of the country drawn beforehand; without them the land is simply bare of roads and woods.
func open_maps() -> void:
	lanes = images.get(LANES)
	if lanes == null:
		push_warning("flora: lanes.png manque (outputs/Blender/friches/plants_world.py)")
		lanes = Image.create_empty(8, 8, false, Image.FORMAT_RGBA8)
		lanes.fill(Color(1, 1, 1, 0))
	lanes.convert(Image.FORMAT_RGBA8)
	lanes_side = lanes.get_width()
	lane_data = lanes.get_data()
	crowns = images.get(CROWNS)
	if crowns == null:
		crowns = Image.create_empty(HALF, HALF, false, Image.FORMAT_L8)
	crowns.convert(Image.FORMAT_L8)
	cover_data = crowns.get_data()
	crowns.convert(Image.FORMAT_LA8)
	yard_data = yards.get_data()
	world.stream.wilds.setup(world)


## Trunks of the country for the navigation: x, z, radius. Read by world.gd once at loading; the pictures
## of the distant trees are set up on the way.
func woods() -> Array[Vector3]:
	return world.stream.wilds.survey()


# ---------------------------------------------------------------- questions of the wild plants (any thread)

## The tree that really grows for a kind of woods.bin, and by how much to multiply its size.
func tree_of(kind: String, chance := 0.0) -> Array:
	return [shape(kind, chance), 1.0] if kind in species else STAND_IN[kind]


## One of the shapes of a tree. chance: 0..1, always the same for the same tree.
func shape(tree: String, chance: float) -> String:
	var list: Array = shapes[look(tree)]
	return list[int(chance * 997.0) % list.size()]


## Where the real tree has gone and its picture stands instead.
func far_range(name: String) -> Vector2:
	return Vector2(105, 125) * (1.6 if name == "giant" else 1.0) * float([0.6, 0.8, 1.0][world.quality])


## A building or a clearing of one of the places. Tall plants keep further away than small ones.
func taken(x: float, z: float, tall: bool) -> bool:
	var k := (clampi(int(z + HALF), 0, 2 * HALF - 1) * 2 * HALF + clampi(int(x + HALF), 0, 2 * HALF - 1)) * 4
	return yard_data[k] > 40 or yard_data[k + 2] > (60 if tall else 150) or (tall and yard_data[k + 1] > 60)


## At the foot of a wall, but not in it.
func beside(x: float, z: float) -> bool:
	var k := (clampi(int(z + HALF), 0, 2 * HALF - 1) * 2 * HALF + clampi(int(x + HALF), 0, 2 * HALF - 1)) * 4
	return yard_data[k] <= 40 and yard_data[k + 1] > 60


## Inside a building or against its walls: the only ground closed to the low plants of the arenas.
func built(x: float, z: float) -> bool:
	return yard_data[(clampi(int(z + HALF), 0, 2 * HALF - 1) * 2 * HALF + clampi(int(x + HALF), 0, 2 * HALF - 1)) * 4] > 40


## Metres to the edge of the nearest road or trail (negative on it, at most a few metres).
func off_road(x: float, z: float) -> float:
	if lane_data.is_empty():
		return 9.0
	var side := lanes_side
	var k := (clampi(int((z + HALF) * side / (2.0 * HALF)), 0, side - 1) * side + clampi(int((x + HALF) * side / (2.0 * HALF)), 0, side - 1)) * 4
	return minf(lane_data[k] / 20.0 - 3.5, lane_data[k + 2] / 40.0 - 0.8)


## Share of the sky hidden by the woods, 0..1.
func cover_at(x: float, z: float) -> float:
	return cover_data[clampi(int((z + HALF) * 0.5), 0, HALF - 1) * HALF + clampi(int((x + HALF) * 0.5), 0, HALF - 1)] / 255.0


func plant_trees() -> void:
	# The forest closes the valley: a ragged edge, then dense woods up the hills.
	for k in 2700:
		var x := rng.randf_range(-177, 177)
		var z := rng.randf_range(-177, 177)
		var p := Vector2(x, z)
		var edge := maxf(absf(x), absf(z)) + patches.get_noise_2d(x * 0.6, z * 0.6) * 22.0
		if edge < 124.0 or not free_spot(x, z) or not camp_clear(p, 19.0) or trail_distance(p) < 5.0 or on_way(x, z) or crowded(p, 4.6):
			continue
		# Leave the view open from the camp towards the city.
		if z > 90.0 and z < 128.0 and absf(x) < 26.0:
			continue
		tree(Vector3(x, terrain.height(x, z) - 0.15, z), rng.randf_range(0.75, 1.35))
		undergrowth(p, 3)
	# Groves in the lots between the buildings.
	for k in 420:
		var x := rng.randf_range(-126, 126)
		var z := rng.randf_range(-126, 126)
		var p := Vector2(x, z)
		if terrain.street(x, z) > 0.05 or not free_spot(x, z) or not open_ground(p) or not camp_clear(p, 24.0) or trail_distance(p) < 5.0:
			continue
		if patches.get_noise_2d(x * 1.3 + 300.0, z * 1.3) < 0.02 or near_wall(x, z, 3.2) or crowded(p, 5.0):
			continue
		tree(Vector3(x, terrain.height(x, z) - 0.15, z), rng.randf_range(0.6, 1.15))
		undergrowth(p, 4)
	# Trees that broke through the pavements lean over the streets and frame the views.
	for line in range(-100, 101, 40):
		for axis in 2:
			for side in [-1.0, 1.0]:
				var along := -112.0 + rng.randf() * 18.0
				while along < 112.0:
					var p := Vector2(along, line + side * 6.6) if axis == 0 else Vector2(line + side * 6.6, along)
					along += rng.randf_range(17.0, 40.0)
					if not free_spot(p.x, p.y) or not open_ground(p) or not camp_clear(p, 24.0) or trail_distance(p) < 6.5 or terrain.street(p.x, p.y) > 0.05 or crowded(p, 6.0) or near_wall(p.x, p.y, 1.2):
						continue
					tree(Vector3(p.x, terrain.height(p.x, p.y) - 0.15, p.y), rng.randf_range(0.55, 0.95))
					undergrowth(p, 2)


## Roads and trails of the country, with their verges.
func on_way(x: float, z: float) -> bool:
	return terrain.atlas.road(x, z) > 0.05 or terrain.atlas.trail(x, z) > 0.05 or terrain.atlas.near_way(x, z) > 0.7


func crowded(p: Vector2, gap: float) -> bool:
	for t in trees:
		if absf(t.x - p.x) < gap and absf(t.y - p.y) < gap:
			return true
	return false


## Ferns, bushes, dead wood and mossy stones gathered at the foot of a tree.
func undergrowth(p: Vector2, rich: int) -> void:
	for i in rng.randi_range(rich, rich * 2):
		var q := p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.8, 4.2)
		if not free_spot(q.x, q.y) or terrain.street(q.x, q.y) > 0.3 or not camp_clear(q, 11.0):
			continue
		seed_plant("fern", q.x, q.y, rng.randf_range(0.8, 1.35))
	if rng.randf() < 0.45:
		var o := p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(1.2, 3.6)
		if terrain.street(o.x, o.y) < 0.2 and camp_clear(o, 14.0):
			drift(["periwinkle", "dock", "nettle", "hogweed"][rng.randi() % 4], o.x, o.y, 1.3, rng.randi_range(4, 8), 0.7, 1.15)
	var pick := rng.randf()
	var q := p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(1.8, 4.5)
	if not free_spot(q.x, q.y) or not open_ground(q) or not camp_clear(q, 13.0) or trail_distance(q) < 3.0:
		return
	if pick < 0.42:
		bush(Vector3(q.x, terrain.height(q.x, q.y) - 0.06, q.y), rng.randf_range(0.7, 1.35))
	elif pick < 0.56:
		drift("nettle", q.x, q.y, 1.3, 7, 0.8, 1.2)
	elif pick < 0.64 and terrain.street(q.x, q.y) < 0.05:
		add("log0", settled(q.x, q.y, rng.randf_range(0.65, 1.0), 0.12))
	elif pick < 0.7:
		add(["stump0", "stub0"][rng.randi() % 2], settled(q.x, q.y, rng.randf_range(0.8, 1.1), 0.1))
	elif pick < 0.84:
		add("stone%d" % (rng.randi() % 7), settled(q.x, q.y, rng.randf_range(0.35, 0.8), 0.08))
	for i in rng.randi_range(0, 2):
		var o := p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(1.0, 4.0)
		if free_spot(o.x, o.y):
			add("branch%d" % (rng.randi() % 3), settled(o.x, o.y, rng.randf_range(0.7, 1.3), -0.02))


## Weeds and shrubs crowd the foot of every wall, where rain collects and nobody walks.
func plant_walls() -> void:
	var first := (HALF - TOWN) / int(CELL)
	for j in range(first + 2, first + TOWN - 2):
		for i in range(first + 2, first + TOWN - 2):
			if occupancy[j * SIDE + i] == 1:
				continue
			var beside := occupancy[j * SIDE + i + 1] + occupancy[j * SIDE + i - 1] + occupancy[(j + 1) * SIDE + i] + occupancy[(j - 1) * SIDE + i]
			if beside == 0:
				continue
			var x := (i + rng.randf()) * CELL - HALF
			var z := (j + rng.randf()) * CELL - HALF
			var p := Vector2(x, z)
			if not free_spot(x, z) or p.distance_to(terrain.PLAZA) < 9.5:
				continue
			var n := patches.get_noise_2d(x * 2.2 + 90.0, z * 2.2)
			var pick := rng.randf()
			if n > 0.12 and pick < 0.5:
				bush(Vector3(x, terrain.height(x, z) - 0.06, z), rng.randf_range(0.55, 1.2))
			elif n > -0.05 and pick < 0.45:
				drift("hogweed" if n > 0.05 else "nettle", x, z, 0.9, rng.randi_range(3, 6), 0.8, 1.2)
			elif pick < 0.42:
				drift("fern", x, z, 0.9, rng.randi_range(1, 3), 0.7, 1.15)
			elif pick < 0.5:
				drift("amaranth", x, z, 0.8, 4, 0.7, 1.1)


## Weeds take the kerbs first: ragged borders of ferns and nettles that frame every street and the plaza.
func plant_kerbs() -> void:
	for line in range(-100, 101, 40):
		for axis in 2:
			for side in [-1.0, 1.0]:
				var along := -124.0
				while along < 124.0:
					along += rng.randf_range(1.2, 3.4)
					var off: float = line + side * rng.randf_range(4.7, 7.6)
					var p := Vector2(along, off) if axis == 0 else Vector2(off, along)
					var n := patches.get_noise_2d(p.x * 1.9 - 60.0, p.y * 1.9)
					if n < -0.08 or not free_spot(p.x, p.y) or terrain.street(p.x, p.y) > 0.7 or not camp_clear(p, 14.0) or trail_distance(p) < 2.5 or p.distance_to(terrain.PLAZA) < 14.0:
						continue
					kerb_plant(p, n)
	for k in 150:
		var a := rng.randf() * TAU
		var p: Vector2 = terrain.PLAZA + Vector2.from_angle(a) * rng.randf_range(11.0, 18.0)
		var n := patches.get_noise_2d(p.x * 1.9 - 60.0, p.y * 1.9) + sin(a * 5.0) * 0.12
		if n > 0.0 and free_spot(p.x, p.y) and terrain.street(p.x, p.y) < 0.5 and trail_distance(p) > 2.5:
			kerb_plant(p, n)


func kerb_plant(p: Vector2, n: float) -> void:
	var pick := rng.randf()
	if n > 0.2 and pick < 0.16 and open_ground(p):
		bush(Vector3(p.x, terrain.height(p.x, p.y) - 0.06, p.y), rng.randf_range(0.45, 0.85))
	elif pick < 0.3:
		drift("fern", p.x, p.y, 0.8, rng.randi_range(1, 3), 0.55, 1.0)
	elif pick < 0.42:
		drift("nettle", p.x, p.y, 0.6, rng.randi_range(2, 4), 0.6, 1.0)
	elif pick < 0.54:
		drift("hogweed", p.x, p.y, 0.6, rng.randi_range(1, 3), 0.6, 1.0)
	elif pick < 0.7:
		drift("dock", p.x, p.y, 0.8, rng.randi_range(2, 4), 0.8, 1.2)
	elif pick < 0.85:
		drift("celandine", p.x, p.y, 0.8, rng.randi_range(3, 6), 0.8, 1.2)
	else:
		drift("empodium", p.x, p.y, 0.7, rng.randi_range(2, 5), 0.8, 1.2)


## Flowers come in drifts; single weeds root in the joints of the pavements.
func plant_meadows() -> void:
	for k in 520:
		var x := rng.randf_range(-150, 150)
		var z := rng.randf_range(-150, 150)
		var p := Vector2(x, z)
		if not free_spot(x, z) or not camp_clear(p, 9.0) or trail_distance(p) < 2.0:
			continue
		var stone: float = terrain.street(x, z)
		if stone > 0.5 and terrain.wildness(x, z) < 0.55:
			if rng.randf() < 0.6:
				drift("dock" if rng.randf() < 0.5 else "dandelion", x, z, 1.4, 4, 0.7, 1.1)
			continue
		var n := patches.get_noise_2d(x * 0.8 + 700.0, z * 0.8)
		var name := "sorrel" if n < -0.18 else ("celandine" if n < -0.02 else ("dandelion" if n < 0.12 else ("empodium" if n < 0.24 else "amaranth")))
		drift(name, x, z, rng.randf_range(1.2, 2.8), rng.randi_range(9, 22), 0.75, 1.25)
		if name in ["celandine", "dandelion", "empodium"] and rng.randf() < 0.5:
			flower_spots.append(Vector3(x, terrain.height(x, z), z))
		if rng.randf() < 0.16:
			drift("periwinkle", x + 1.5, z, 0.9, 5, 0.8, 1.2)
	# Lone shrubs and mossy blocks give the open ground its middle distance.
	for k in 420:
		var x := rng.randf_range(-172, 172)
		var z := rng.randf_range(-172, 172)
		var p := Vector2(x, z)
		if not free_spot(x, z) or terrain.street(x, z) > 0.2 or not camp_clear(p, 14.0) or trail_distance(p) < 3.0 or p.distance_to(terrain.PLAZA) < 13.0:
			continue
		if patches.get_noise_2d(x * 1.1 - 200.0, z * 1.1) < 0.05:
			continue
		if rng.randf() < 0.82:
			bush(Vector3(x, terrain.height(x, z) - 0.06, z), rng.randf_range(0.5, 1.25))
		elif open_ground(p):
			add("rock%d" % (rng.randi() % 6), settled(x, z, rng.randf_range(0.35, 0.75), 0.15))


func plant_shore() -> void:
	var lake: Vector2 = terrain.LAKE
	for k in 5200:
		var a := rng.randf() * TAU
		var r := rng.randf_range(20.0, 66.0)
		var x := lake.x + cos(a) * r
		var z := lake.y + sin(a) * r
		if blocked(x, z) or absf(x) > 178.0 or absf(z) > 178.0:
			continue
		var h: float = terrain.height(x, z) - terrain.WATER
		# Beds of reeds with gaps that keep the water in sight.
		if h < -0.55 or h > 0.35 or patches.get_noise_2d(x * 1.6 + 40.0, z * 1.6) < 0.06:
			continue
		var p := Vector3(x, terrain.height(x, z) - 0.05, z)
		add("reed", upright(p, rng.randf_range(0.6, 1.1)))
		if rng.randf() < 0.3:
			add("reed_head", upright(p, rng.randf_range(0.9, 1.25)))
	for k in 60:
		var a := rng.randf() * TAU
		var x := lake.x + cos(a) * rng.randf_range(30.0, 60.0)
		var z := lake.y + sin(a) * rng.randf_range(30.0, 60.0)
		var h: float = terrain.height(x, z) - terrain.WATER
		if h > -0.4 and h < 0.7 and not blocked(x, z):
			add("stone%d" % (rng.randi() % 7), settled(x, z, rng.randf_range(0.4, 1.0), 0.12))


func lay_cover(quality: int) -> void:
	var open := func(x: float, z: float) -> bool: return not blocked(x, z)
	var none := [0.0, 0.0]
	var fine: int = [18, 28, 38][quality]
	cover.lay(world, terrain, "Blades0", cover.blades(fine, 0.24, Vector2(0.0045, 0.01), 4, none + [9.5, 14.5], 11), materials.grass, 7.2, 24, 14.5, 0.0, open)
	cover.lay(world, terrain, "Blades1", cover.blades(13, 0.3, Vector2(0.012, 0.024), 2, [8.5, 13.5, 36.0, 50.0], 12), materials.grass, 14.4, 36, 50.0, 8.5, open)
	cover.lay(world, terrain, "Blades2", cover.blades(8, 0.5, Vector2(0.04, 0.075), 2, [35.0, 49.0, 78.0, 105.0], 13), materials.grass, 36.0, 52, 105.0, 35.0, open)
	cover.lay(world, terrain, "Plumes", cover.plumes(5, 0.4, none + [45.0, 65.0], 14), materials.flowers, 24.0, 30, 65.0, 0.0, open)
	cover.lay(world, terrain, "Litter", cover.leaves(9, 0.4, none + [15.0, 24.0], 15), materials.litter, 12.0, 20, 24.0, 0.0, open)
	if quality > 0:
		cover.lay_near(world, cover.blades(30 if quality > 1 else 20, 0.13, Vector2(0.003, 0.0062), 2, none + [4.8, 7.4], 17, 0.3), materials.lawn, 15.4, 84)
		cover.lay(world, terrain, "Pebbles", cover.pebbles(14, 0.5, none + [11.0, 17.0], 16), materials.pebbles, 12.0, 13, 17.0, 0.0, open)


# ---------------------------------------------------------------- instancing

func flush(parent: Node3D) -> void:
	for key in kinds:
		var k: Dictionary = kinds[key]
		var buckets := {}
		for t: Transform3D in k.xforms:
			var cell := Vector2i(floori(t.origin.x / k.chunk), floori(t.origin.z / k.chunk))
			if not buckets.has(cell):
				buckets[cell] = []
			buckets[cell].append(t)
		for cell in buckets:
			var list: Array = buckets[cell]
			var low := Vector3.INF
			var high := -Vector3.INF
			for t: Transform3D in list:
				low = low.min(t.origin)
				high = high.max(t.origin)
			for l in k.lods:
				var mm := MultiMesh.new()
				mm.transform_format = MultiMesh.TRANSFORM_3D
				mm.mesh = l.mesh
				mm.instance_count = list.size()
				for i in list.size():
					mm.set_instance_transform(i, list[i])
				var node := MultiMeshInstance3D.new()
				node.set_meta("plant", key)
				node.multimesh = mm
				node.cast_shadow = l.shadow
				node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
				# The engine measures from the middle of the chunk, the shader from each plant.
				var aabb: AABB = l.mesh.get_aabb()
				var half := low.distance_to(high) * 0.5
				var tall := aabb.get_center().length() * 1.5
				var pad := half + tall + 1.0
				node.visibility_range_begin = maxf(0.0, l.from.x - pad)
				node.visibility_range_end = Vector2(l.to.y + half + 2.0, tall).length() + 1.0
				parent.add_child(node)
		k.xforms.clear()
