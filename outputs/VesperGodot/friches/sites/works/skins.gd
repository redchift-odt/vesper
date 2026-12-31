extends RefCounted
## Materials and models shared by the places of the port, the steelworks and the moors. One per world.

const Pix := preload("res://friches/pix.gd")
const FOLDER := "res://friches/tex/works/"
const LAYERS := 14

var world
var models := {}
var steel: ShaderMaterial
var masonry: ShaderMaterial
var glass: ShaderMaterial
var cloth: ShaderMaterial
var timber: ShaderMaterial
var fall: ShaderMaterial
var job := -1
var albedos: Array[Image] = []
var reliefs: Array[Image] = []
var things                        # props.gd


static func of(owner):
	if not owner.has_meta("works_skins"):
		var s = load("res://friches/sites/works/skins.gd").new()
		owner.set_meta("works_skins", s)
		s.world = owner
		s.start()
	return owner.get_meta("works_skins")


## Decoding and mipmaps go to the worker threads as soon as the first place is planned.
func start() -> void:
	steel = ShaderMaterial.new()
	steel.shader = load("res://friches/sites/works/steel.gdshader")
	albedos.resize(LAYERS)
	reliefs.resize(LAYERS)
	job = WorkerThreadPool.add_group_task(decode, LAYERS * 2, -1, true)


func decode(i: int) -> void:
	var color := i < LAYERS
	var image := Pix.read(FOLDER + ("%02d_a.webp" % i if color else "%02d_n.jpg" % (i - LAYERS)), Pix.AUTO, true)
	if color:
		albedos[i] = image
	else:
		reliefs[i - LAYERS] = image


func ready() -> void:
	if job >= 0:
		while not WorkerThreadPool.is_group_task_completed(job):
			await world.get_tree().process_frame
		upload()


func upload() -> void:
	if job < 0:
		return
	WorkerThreadPool.wait_for_group_task_completion(job)
	job = -1
	var a := Texture2DArray.new()
	a.create_from_images(albedos)
	var n := Texture2DArray.new()
	n.create_from_images(reliefs)
	albedos.clear()
	reliefs.clear()
	steel.set_shader_parameter("skins", a)
	steel.set_shader_parameter("grains", n)
	var w := walls()
	for key in ["scans", "reliefs", "weather"]:
		steel.set_shader_parameter(key, w.get_shader_parameter(key))


## The masonry of the city (made by ruins.gd), or our own copy when a place is previewed alone.
func walls() -> ShaderMaterial:
	if masonry == null:
		if world.materials.has("ruin"):
			masonry = world.materials.ruin
		else:
			masonry = world.shader("ruin")
			masonry.set_shader_parameter("scans", stack("walls", "a", "webp", 19))
			masonry.set_shader_parameter("reliefs", stack("walls", "n", "jpg", 19))
			masonry.set_shader_parameter("weather", world.texture("res://friches/tex/walls/noise.png"))
			masonry.set_shader_parameter("water_level", -1.6)
	return masonry


func stack(folder: String, kind: String, extension: String, layers: int) -> Texture2DArray:
	var images: Array[Image] = []
	images.resize(layers)
	var work := func(i: int) -> void:
		images[i] = Pix.read("res://friches/tex/%s/%02d_%s.%s" % [folder, i, kind, extension], Pix.AUTO, true)
	WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(work, layers, -1, true))
	var t := Texture2DArray.new()
	t.create_from_images(images)
	return t


func material(skin: String) -> Material:
	match skin:
		"steel":
			upload()
			return steel
		"glass":
			if glass == null:
				glass = ShaderMaterial.new()
				glass.shader = load("res://friches/sites/works/vitre.gdshader")
			return glass
		"fall":
			if fall == null:
				fall = ShaderMaterial.new()
				fall.shader = load("res://friches/sites/works/fall.gdshader")
				fall.set_shader_parameter("weather", walls().get_shader_parameter("weather"))
			return fall
		"cloth", "wood":
			if cloth == null:
				var camp = world.get("camp")
				if camp and camp.get("skins") and camp.skins.has("cloth"):
					cloth = camp.skins.cloth
					timber = camp.skins.timber
				else:
					cloth = world.shader("cloth")
					timber = world.shader("timber")
					var fabrics := stack("camp", "a", "webp", 8)
					var weaves := stack("camp", "n", "jpg", 8)
					for m: ShaderMaterial in [cloth, timber]:
						m.set_shader_parameter("fabrics", fabrics)
						m.set_shader_parameter("weaves", weaves)
						m.set_shader_parameter("weather", walls().get_shader_parameter("weather"))
			return cloth if skin == "cloth" else timber
	return walls()


## Scanned objects of the city (props.gd), or our own copy in a preview.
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
			things.glass = material("glass")
	return things


class Stand extends RefCounted:
	var ruins := {}
	func solid(_c: Vector3, _b: Basis, _s: Vector3) -> void:
		pass
