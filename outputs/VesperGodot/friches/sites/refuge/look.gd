extends RefCounted
## Matter of Le Refuge: its texture arrays, one material per kind of surface, its models and scanned
## objects, and the map of its lanterns that lights every wall at night without a single real lamp.

const Pix := preload("res://friches/pix.gd")
const HERE := "res://friches/sites/refuge/"
const MODELS := "res://friches/models/village/"
const TEX := "res://friches/tex/"
## Layers of the texture arrays, in the order of the constants of village_kit.py.
const LAYERS := ["village/00", "village/01", "village/02", "walls/17", "camp/00", "village/05", "village/06", "village/07", "village/08", "village/09",
	"camp/07", "walls/13", "camp/03", "village/13", "camp/05", "camp/02", "village/16", "village/17", "", "walls/15"]
const LEATHER := "res://surfaces/brown_leather"
const SHADERS := ["village", "etoffe", "vitre", "verre", "vitrail", "verdure", "tuile", "oeil", "bassin", "fumee", "flamme", "objet", "reflet", "braise"]
const SIZE := 1024

var world
var folders := [MODELS]            # where the models are looked for; what comes from another place is copied before it is dressed
var lamp_folder := TEX + "village/"
var years := {}                    # {age, level} of an abandoned place
var more := {}                     # pictures of its own: key -> path
var borrowed := false              # the big arrays are already on the card
var skins := {}                    # surface name -> material
var flames := {}                   # part name -> material of its glass
var models := {}
var shapes := {}
var images := {}                   # surface name (and "in" for the rooms) -> material
var objects := {}
var raw := {}                      # path -> mesh of a scanned object, ours alone
var worn_out := {}                 # those already dressed once
var scans: Texture2DArray
var reliefs: Texture2DArray
var shaders := {}
var weather: Texture2D
var lamplight: Texture2DArray
var lamp_zone := Vector4(0, 0, 0.005, 0.005)
var picture: Texture2D
var worn: Array[ShaderMaterial] = []   # every material that knows the lanterns
var lit := -1.0
var tasks: Array[int] = []
var stacks := [[], []]
var pictures := {}
var stock := {}                    # folder -> its files, read once
var box_lock := Mutex.new()


func setup(owner) -> void:
	world = owner


## Starts decoding the texture arrays on the worker threads.
func fetch_stacks(quality: int, rest: Callable) -> void:
	for s in SHADERS:
		ResourceLoader.load_threaded_request(HERE + s + ".gdshader")
		await rest.call()
	var own := {"lamps0": lamp_folder + "lampes_0.webp", "lamps1": lamp_folder + "lampes_1.webp"}
	own.merge(more)
	if world.has_meta("village_matter"):       # one copy in memory for the village and the places that borrow its matter
		borrowed = true
		var m: Dictionary = world.get_meta("village_matter")
		scans = m.scans
		reliefs = m.reliefs
		pictures.weather = m.weather
		pictures.stain = m.stain
		fetch_pictures(own)
		return
	var size := SIZE if quality > 0 else SIZE / 2
	var count := LAYERS.size()
	for kind in 2:
		stacks[kind].resize(count)
	var work := func(n: int) -> void:
		var kind := n / count
		var name: String = LAYERS[n % count]
		var path: String = leather(kind) if name == "" else TEX + name + ("_a.webp" if kind == 0 else "_n.jpg")
		var image := Pix.read(path, Pix.FINE, true, size)
		if image == null:
			push_error("refuge : image illisible " + path)
			image = Image.create_empty(size, size, false, Image.FORMAT_RGBA8)
			image.fill(Color(0.5, 0.5, 0.7, 0.5))
			image.generate_mipmaps()
			Pix.squeeze(image, Pix.FINE, true)
		stacks[kind][n % count] = image
	tasks.append(WorkerThreadPool.add_group_task(work, count * 2, crew(), false))
	own.merge({"weather": TEX + "walls/noise.png", "stain": TEX + "village/vitrail.webp"})
	fetch_pictures(own)


## list: key -> path. The lamplight keeps its exact numbers: no mipmaps. Everything reaches the graphics card
## from the worker threads.
func fetch_pictures(list: Dictionary) -> void:
	var keys := list.keys()
	if keys.is_empty():
		return
	var work := func(n: int) -> void:
		var ready: Variant
		if String(keys[n]).begins_with("lamps"):
			ready = Image.load_from_file(list[keys[n]])
			if ready:
				ready.convert(Image.FORMAT_RGBA8)
		else:
			ready = Pix.texture(list[keys[n]])
		if ready == null:
			return
		box_lock.lock()
		pictures[keys[n]] = ready
		box_lock.unlock()
	tasks.append(WorkerThreadPool.add_group_task(work, keys.size(), crew(), false))


## Half of the processor decodes the pictures: the game keeps the other half.
func crew() -> int:
	return maxi(2, OS.get_processor_count() / 2)


func leather(kind: int) -> String:
	for f in DirAccess.get_files_at("res://surfaces"):
		if f.begins_with("brown_leather") and not f.ends_with(".import"):
			var low := f.to_lower()
			var bump := "nor" in low or "_n." in low
			var other := "rough" in low or "disp" in low or "arm" in low or "_ao" in low
			if (kind == 1 and bump) or (kind == 0 and not bump and not other):
				return "res://surfaces/" + f
	return LEATHER


func ready() -> bool:
	return tasks.all(func(t: int) -> bool: return WorkerThreadPool.is_group_task_completed(t))


func finish() -> void:
	for t in tasks:
		WorkerThreadPool.wait_for_group_task_completion(t)
	tasks.clear()


## Both big arrays sent to the graphics card, from the worker threads: over a hundred megabytes each, the
## game must not wait for them. Done once ready() says so.
func upload() -> void:
	# The shaders are born there too: eight milliseconds for the longest, if the game had to wait for it.
	for s in SHADERS:
		shaders[s] = ResourceLoader.load_threaded_get(HERE + s + ".gdshader")
	if pictures.has("ecrits"):               # the abandoned places have no stained glass, but writings
		shaders["ecrit"] = load("res://friches/sites/chemins/ecrit.gdshader")
	var born := shaders.values()
	tasks.append(WorkerThreadPool.add_group_task(func(n: int) -> void: born[n].get_rid(), born.size(), crew(), false))
	lamplight = Texture2DArray.new()
	if borrowed:
		var pair: Array[Image] = [pictures.lamps0, pictures.lamps1]
		lamplight.create_from_images(pair)
		return
	scans = Texture2DArray.new()
	reliefs = Texture2DArray.new()
	stacks.append([pictures.lamps0, pictures.lamps1])
	var work := func(kind: int) -> void:
		var typed: Array[Image] = []
		typed.assign(stacks[kind])
		[scans, reliefs, lamplight][kind].create_from_images(typed)
		stacks[kind] = []
	tasks.append(WorkerThreadPool.add_group_task(work, 3, -1, false))


## One material per kind of surface. rest: lets the game breathe between two of them.
func dress(zone: Rect2, rest: Callable) -> void:
	weather = pictures.weather
	picture = pictures.stain
	if not borrowed:
		world.set_meta("village_matter", {"scans": scans, "reliefs": reliefs, "weather": weather, "stain": picture})
	lamp_zone = Vector4(zone.position.x, zone.position.y, 1.0 / zone.size.x, 1.0 / zone.size.y)
	for k in ["weather", "stain", "lamps0", "lamps1"]:
		pictures.erase(k)
	for s in [["wall", "village"], ["wood", "village", {"indoor": 1.0}], ["cloth", "etoffe"], ["pane", "vitre"], ["glass", "verre"], ["stain", "vitrail", {"picture": picture}],
			["leaf", "verdure"], ["tile", "tuile"], ["eye", "oeil"], ["water", "bassin"], ["hung", "village", {"swing": 1.0}], ["smoke", "fumee"]]:
		skins[s[0]] = skin(s[1], s[2] if s.size() > 2 else {})
		await rest.call()
	if shaders.has("ecrit"):
		skins.stain = skin("ecrit", {"photo": pictures.ecrits})
		await rest.call()
	flames = {
		"lanterne": skin("flamme", {"swing": 1.0}), "lampion": skin("flamme", {"swing": 1.0, "tint": Color(1.0, 0.70, 0.36)}),
		"dedans": skin("flamme", {"swing": 0.0, "always": 1.0}),
	}
	await rest.call()


func skin(name: String, values := {}) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shaders[name] if shaders.has(name) else load(HERE + name + ".gdshader")
	m.set_shader_parameter("scans", scans)
	m.set_shader_parameter("reliefs", reliefs)
	m.set_shader_parameter("weather", weather)
	m.set_shader_parameter("lamplight", lamplight)
	m.set_shader_parameter("lamp_zone", lamp_zone)
	m.set_shader_parameter("lit", maxf(lit, 0.0))
	for k in years:
		m.set_shader_parameter(k, years[k])
	for k in values:
		m.set_shader_parameter(k, values[k])
	worn.append(m)
	return m


## Lanterns lit (1) or out (0), everywhere at once.
func light_up(value: float) -> void:
	if absf(value - lit) < 0.004 and not (value != lit and (value == 0.0 or value == 1.0)):
		return
	lit = value
	for m in worn:
		m.set_shader_parameter("lit", value)


## The lanterns of a place light one after the other, from a point outwards. radius < 0: no wave.
func sweep(from: Vector3, radius: float) -> void:
	for m in worn:
		m.set_shader_parameter("kindled", Vector4(from.x, from.z, radius, 0.0))


func model(name: String) -> ArrayMesh:
	if not models.has(name):
		var path := find(name)
		if path == "":
			push_error("refuge : modèle absent " + name)
			return null
		var mesh: ArrayMesh = load(path)
		if not path.begins_with(folders[0]):
			mesh = mesh.duplicate()
		for s in mesh.get_surface_count():
			mesh.surface_set_material(s, skins.get(mesh.surface_get_name(s), skins.wall))
		models[name] = mesh
	return models[name]


## Its own folder first, then those it borrows from.
func find(name: String) -> String:
	for f in folders:
		if not stock.has(f):
			stock[f] = ResourceLoader.list_directory(f)
		if name + ".res" in stock[f]:
			return f + name + ".res"
	return ""


## A shared piece. variant: "jour" = real glass, "dedans" = a lamp that never goes out.
func part(name: String, variant := "") -> ArrayMesh:
	var key := name + "@" + variant
	if models.has(key):
		return models[key]
	var mesh := model(name)
	if mesh == null:
		return null
	var hung := name in ["lanterne", "lampion"] or name.begins_with("enseigne")
	if name == "tuile" or variant != "" or hung:
		mesh = mesh.duplicate()
		for s in mesh.get_surface_count():
			var surf := mesh.surface_get_name(s)
			if name == "tuile":
				mesh.surface_set_material(s, skins.tile)
			elif surf == "pane":
				mesh.surface_set_material(s, skins.glass if variant == "jour" else (flames.dedans if variant == "dedans" else flames.get(name, skins.pane)))
			elif surf == "wall" and hung and variant != "dedans":
				mesh.surface_set_material(s, skins.hung)
	models[key] = mesh
	return mesh


# ---------------------------------------------------------------- scanned objects

func object_path(name: String) -> String:
	for folder in ["res://friches/models/village/props/", "res://friches/models/props/"]:
		if not stock.has(folder):
			stock[folder] = ResourceLoader.list_directory(folder)
		if name + ".res" in stock[folder]:
			return folder + name + ".res"
	return ""


## Pictures needed by a list of objects whose meshes are already loaded.
func pictures_of(names: Array) -> Dictionary:
	var out := {}
	for name in names:
		var path := object_path(name)
		if path == "":
			continue
		var mesh: ArrayMesh = raw_mesh(path)
		var own := path.begins_with("res://friches/models/village")
		for s in mesh.get_surface_count():
			var surf := mesh.surface_get_name(s)
			for kind in ["_a", "_n"]:
				for folder in ([TEX + "village/props/", TEX + "props/"] if own else [TEX + "props/", TEX + "village/props/"]):
					var hit := false
					for ext in [".webp", ".jpg", ".png"]:
						if not hit and FileAccess.file_exists(folder + surf + kind + ext):
							out[surf + kind] = folder + surf + kind + ext
							hit = true
					if hit:
						break
	return out


func raw_mesh(path: String) -> ArrayMesh:
	if not raw.has(path):
		raw[path] = load(path).duplicate()     # the ruins may have dressed the same file already
	return raw[path]


## Mesh of a scanned object; a second look, for the rooms, goes on a copy.
func object(name: String, inside := false) -> ArrayMesh:
	var key := name + ("@in" if inside else "")
	if not objects.has(key):
		var path := object_path(name)
		if path == "":
			push_error("refuge : objet absent " + name)
			objects[key] = null
			return null
		var mesh := raw_mesh(path)
		if worn_out.has(path):
			mesh = mesh.duplicate()
		worn_out[path] = true
		for s in mesh.get_surface_count():
			mesh.surface_set_material(s, cover(mesh.surface_get_name(s), inside))
		objects[key] = mesh
	return objects[key]


## The material of an object of one single matter, seen in a room.
func inside(name: String) -> Material:
	var path := object_path(name)
	if path == "" or raw_mesh(path).get_surface_count() > 1:
		return null
	return cover(raw_mesh(path).surface_get_name(0), true)


func cover(name: String, inside: bool) -> Material:
	var key := name + ("@in" if inside else "")
	if images.has(key):
		return images[key]
	var m: Material
	var low := name.to_lower()
	if "glass" in low:
		m = skins.glass
	elif "bulb" in low or "flame" in low:
		m = flames.dedans
	elif skins.has(name):
		m = skins[name]
	elif not pictures.has(name + "_a"):
		push_error("refuge : texture absente " + name)
		m = skins.wood if inside else skins.wall
	else:
		m = skin("objet", {"photo": pictures[name + "_a"], "grain": pictures.get(name + "_n"), "indoor": 1.0 if inside else 0.0})
	images[key] = m
	return m


func box(name: String) -> AABB:
	var path := object_path(name)
	if path == "":
		return AABB()
	var mesh := raw_mesh(path)
	if mesh.has_meta("low"):
		return AABB(mesh.get_meta("low"), mesh.get_meta("high") - mesh.get_meta("low"))
	return mesh.get_aabb()
