extends RefCounted
## Materials, textures and models shared by the places of Le Berceau and Les Serres. One per world.
## Every picture is decoded on the worker threads as soon as the first of these places is planned.

const Pix := preload("res://friches/pix.gd")
const MODELS := "res://friches/models/wilds/"
const HERE := "res://friches/sites/wilds/"
const PROPS := "res://friches/models/props/"
const OWN := "res://friches/tex/wilds/"
const PLANTS := "res://friches/tex/plants/"
const OBJECTS := "res://friches/tex/wilds/objets/"
const FILES := [
	OWN + "bark.webp", OWN + "bark_n.jpg", OWN + "fibre.webp", OWN + "fibre_n.jpg", OWN + "palmier.webp", OWN + "palmier_n.jpg", OWN + "moss.webp", OWN + "moss_n.jpg",
	OWN + "palm.webp", OWN + "palm_n.webp", OWN + "signs.webp", OWN + "enseignes.webp", OWN + "toiles.webp", OWN + "glycine.webp", OWN + "glycine_n.webp",
	PLANTS + "giant.webp", PLANTS + "giant_n.webp", PLANTS + "fig.webp", PLANTS + "fig_n.webp",
]
## Leaves: [atlas, colour, old leaf, translucency, bend]
const LEAVES := {
	"leaf": ["giant", Color(0.98, 1.10, 0.74), Color(1.45, 1.05, 0.50), 0.9, 0.34],
	"leaf_fig": ["fig", Color(0.95, 1.0, 0.95), Color(1.2, 1.05, 0.6), 0.8, 0.12],
	"leaf_citrus": ["fig", Color(0.62, 0.86, 0.52), Color(1.3, 1.1, 0.5), 0.5, 0.05],
	"glycine": ["glycine", Color(0.98, 0.98, 1.02), Color(1.06, 0.98, 0.96), 0.34, 0.16],
	"leaf_palm": ["palm", Color(0.62, 0.70, 0.66), Color(1.35, 1.1, 0.7), 0.55, 0.16],
}

var world
var grain: ParticleProcessMaterial      # never thrown away: its shader is the first state of every other one
var job := -1
var files: Array = []             # everything to decode
var images: Array[Image] = []
var textures := {}
var shaders := {}                 # by name; null until somebody needs them: they are read by other threads
var materials := {}
var models := {}
var woke := 0                     # when the last wait for a file ended
var stone: ShaderMaterial
var things                        # props.gd
var glee := 0.0                   # lanterns lit in broad day, 0..1: a roundabout that turns
var shown := -1.0
var mirrors: Array = []           # still waters: they borrow the picture of the sky made for the sea (world.gd)


static func of(owner):
	if not owner.has_meta("wilds_skins"):
		var s = load("res://friches/sites/wilds/skins.gd").new()
		owner.set_meta("wilds_skins", s)
		s.world = owner
		s.files = FILES.duplicate()
		if DirAccess.dir_exists_absolute(OBJECTS):
			for f in DirAccess.get_files_at(OBJECTS):
				if f.ends_with(".webp") or f.ends_with(".jpg"):
					s.files.append(OBJECTS + f)
		for f in DirAccess.get_files_at(HERE):
			if f.ends_with(".gdshader") and ResourceLoader.load_threaded_request(HERE + f) == OK:
				s.shaders[f.get_basename()] = null
		s.images.resize(s.files.size())
		s.job = WorkerThreadPool.add_group_task(s.decode, s.files.size(), -1, false, "wilds")
	return owner.get_meta("wilds_skins")


func decode(i: int) -> void:
	if not FileAccess.file_exists(files[i]):
		return
	images[i] = Pix.read(files[i])


## Waits for the pictures, then hands them to the graphics card one by one.
func ready(site) -> void:
	while job >= 0 and not WorkerThreadPool.is_group_task_completed(job):
		await world.get_tree().process_frame
		woke = Time.get_ticks_usec()
	for f in files:
		if not textures.has(f):
			texture(f)
			await site.breath()


func texture(path: String) -> Texture2D:
	if job >= 0:
		WorkerThreadPool.wait_for_group_task_completion(job)
		job = -1
	if not textures.has(path):
		var i := files.find(path)
		if i < 0 or images[i] == null:
			push_error("wilds: " + path)
			return null
		textures[path] = ImageTexture.create_from_image(images[i])
		images[i] = null
	return textures[path]


# ---------------------------------------------------------------- materials

## Masonry of the city; our own copy when a place is seen alone.
func walls() -> ShaderMaterial:
	if stone == null:
		var ruins = world.get("ruins")
		if ruins and ruins.get("masonry"):
			stone = ruins.masonry
		elif world.materials.has("ruin"):
			stone = world.materials.ruin
		else:
			stone = world.shader("ruin")
			stone.set_shader_parameter("scans", stack("walls", "a", "webp", 19))
			stone.set_shader_parameter("reliefs", stack("walls", "n", "jpg", 19))
			stone.set_shader_parameter("weather", world.texture("res://friches/tex/walls/noise.png"))
			stone.set_shader_parameter("water_level", -1.6)
			world.materials.ruin = stone
	return stone


func stack(folder: String, kind: String, extension: String, layers: int) -> Texture2DArray:
	var pages: Array[Image] = []
	pages.resize(layers)
	var work := func(i: int) -> void:
		pages[i] = Pix.read("res://friches/tex/%s/%02d_%s.%s" % [folder, i, kind, extension], Pix.AUTO, true)
	WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(work, layers, -1, true))
	var t := Texture2DArray.new()
	t.create_from_images(pages)
	return t


func own(name: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	if shaders.get(name) == null:
		var path := HERE + name + ".gdshader"
		shaders[name] = ResourceLoader.load_threaded_get(path) if shaders.has(name) else load(path)
	m.shader = shaders[name]
	return m


## Material of a surface, by its name in the model.
func material(name: String) -> Material:
	if materials.has(name):
		return materials[name]
	var m: ShaderMaterial
	match name:
		"wall":
			return walls()
		"wood", "cloth":
			# Same scans as the camp of the city, borrowed when it is there; our wood has lived outside longer.
			var camp = world.get("camp")
			var there: bool = camp and camp.get("skins") and camp.skins.has("cloth")
			var fabrics: Texture2DArray = camp.skins.cloth.get_shader_parameter("fabrics") if there else stack("camp", "a", "webp", 8)
			var weaves: Texture2DArray = camp.skins.cloth.get_shader_parameter("weaves") if there else stack("camp", "n", "jpg", 8)
			for k in ["wood", "cloth"]:
				var q: ShaderMaterial = own("oldwood") if k == "wood" else world.shader("cloth")
				q.set_shader_parameter("fabrics", fabrics)
				q.set_shader_parameter("weaves", weaves)
				q.set_shader_parameter("weather", weather())
				materials[k] = q
			materials.wood.set_shader_parameter("moss", texture(OWN + "moss.webp"))
			return materials[name]
		"bark", "palm_bark":
			m = own("trunk")
			var scan := "bark" if name == "bark" else "palmier"
			m.set_shader_parameter("albedo", texture(OWN + scan + ".webp"))
			m.set_shader_parameter("relief", texture(OWN + scan + "_n.jpg"))
			m.set_shader_parameter("detail", texture(OWN + "fibre.webp"))
			m.set_shader_parameter("detail_n", texture(OWN + "fibre_n.jpg"))
			m.set_shader_parameter("moss", texture(OWN + "moss.webp"))
			m.set_shader_parameter("moss_n", texture(OWN + "moss_n.jpg"))
			m.set_shader_parameter("weather", weather())
			if name == "palm_bark":
				m.set_shader_parameter("tile", 1.3)
				m.set_shader_parameter("mossy", 0.35)
				m.set_shader_parameter("gain", 0.75)
				m.set_shader_parameter("rings", 0.17)
		"craft":
			m = own("craft")
			m.set_shader_parameter("fabrics", material("wood").get_shader_parameter("fabrics"))
			m.set_shader_parameter("weaves", material("wood").get_shader_parameter("weaves"))
			m.set_shader_parameter("moss", texture(OWN + "moss.webp"))
			m.set_shader_parameter("weather", weather())
			follow()
		"enseigne":
			m = own("sign")
			m.set_shader_parameter("sheet", texture(OWN + "enseignes.webp"))
			m.set_shader_parameter("weather", weather())
		"toile":
			m = own("toile")
			m.set_shader_parameter("sheet", texture(OWN + "toiles.webp"))
			m.set_shader_parameter("weather", weather())
		"glow":
			m = world.shader("glow")
			m.set_shader_parameter("weather", weather())
		_:
			if LEAVES.has(name):
				var l: Array = LEAVES[name]
				m = own("canopy")
				var folder := OWN if l[0] in ["palm", "glycine"] else PLANTS
				m.set_shader_parameter("atlas", texture(folder + l[0] + ".webp"))
				m.set_shader_parameter("atlas_n", texture(folder + l[0] + "_n.webp"))
				m.set_shader_parameter("tint", Vector3(l[1].r, l[1].g, l[1].b))
				m.set_shader_parameter("old_leaf", Vector3(l[2].r, l[2].g, l[2].b))
				m.set_shader_parameter("translucency", l[3])
				m.set_shader_parameter("bend", l[4])
			else:
				# pane, stain, veil... : one shader of the same name.
				m = own(name)
				m.set_shader_parameter("weather", weather())
				if name == "travertin":
					m.set_shader_parameter("moss", texture(OWN + "moss.webp"))
				if name == "sign":
					m.set_shader_parameter("sheet", texture(OWN + "signs.webp"))
	materials[name] = m
	return m


## The lanterns light up at nightfall, wherever the player stands: they are seen from very far.
func follow() -> void:
	if not world.get_tree().process_frame.is_connected(dusk):
		world.get_tree().process_frame.connect(dusk)


func mirror(m: ShaderMaterial) -> ShaderMaterial:
	mirrors.append(m)
	follow()
	return m


func dusk() -> void:
	if not is_instance_valid(world):
		return
	var sea = world.materials.get("water")
	if sea:
		for m in mirrors:
			for k in ["glass", "glass_size", "glass_view", "sky_gain"]:
				var v: Variant = sea.get_shader_parameter(k)
				if v != null:
					m.set_shader_parameter(k, v)
	if materials.has("craft") and world.get("light"):
		var n := maxf(world.light.night, glee)
		if absf(n - shown) > 0.004:
			shown = n
			materials.craft.set_shader_parameter("night", n)


## Same leaves with their own distances of appearance.
func leaf(name: String, fade_in := Vector2.ZERO, fade_out := Vector2.ZERO) -> ShaderMaterial:
	var key := "%s %s %s" % [name, fade_in, fade_out]
	if not materials.has(key):
		var m: ShaderMaterial = material(name).duplicate()
		m.set_shader_parameter("fade_in", fade_in)
		m.set_shader_parameter("fade_out", fade_out)
		materials[key] = m
	return materials[key]


func shade(name: String) -> ShaderMaterial:
	var key := "shade " + name
	if not materials.has(key):
		var m := own("canopy_shade")
		m.set_shader_parameter("atlas", (material(name) as ShaderMaterial).get_shader_parameter("atlas"))
		materials[key] = m
	return materials[key]


func weather() -> Texture2D:
	return walls().get_shader_parameter("weather")


# ---------------------------------------------------------------- models

## One of our models, loaded without holding the game.
func fetch(path: String, now: bool) -> Resource:
	if not models.has(path):
		if not ResourceLoader.exists(path):
			models[path] = null        # not drawn yet: the place does without
		elif now:
			models[path] = load(path)
		else:
			ResourceLoader.load_threaded_request(path)
			while ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
				await world.get_tree().process_frame
			woke = Time.get_ticks_usec()
			models[path] = ResourceLoader.load_threaded_get(path)
	return models[path]


## Scanned objects of the city, or our own copy in a preview.
func props():
	if things == null:
		var ruins = world.get("ruins")
		if ruins and ruins.get("props"):
			things = ruins.props
		else:
			things = load("res://friches/props.gd").new()
			var stand := Stand.new()
			stand.ruins = {"masonry": walls()}
			things.setup(stand)
			things.glass = world.shader("glass")
	return things


## Our own scanned objects (models/wilds/objets), dressed like those of the city.
func object(name: String) -> ArrayMesh:
	var path := MODELS + "objets/" + name + ".res"
	if not models.has(path):
		models[path] = null
		if not ResourceLoader.exists(path):
			return null
		var mesh: ArrayMesh = load(path)
		for s in mesh.get_surface_count():
			var skin := mesh.surface_get_name(s)
			if not materials.has(skin):
				var m: ShaderMaterial = world.shader("prop")
				if not files.has(OBJECTS + skin + "_a.webp"):
					return null
				m.set_shader_parameter("scan", texture(OBJECTS + skin + "_a.webp"))
				m.set_shader_parameter("relief", texture(OBJECTS + skin + "_n.jpg"))
				m.set_shader_parameter("scans", walls().get_shader_parameter("scans"))
				m.set_shader_parameter("weather", weather())
				m.set_shader_parameter("moss", 0.45)
				materials[skin] = m
			mesh.surface_set_material(s, materials[skin])
		models[path] = mesh
	return models[path]


class Stand extends RefCounted:
	var ruins := {}
	func solid(_c: Vector3, _b: Basis, _s: Vector3) -> void:
		pass
