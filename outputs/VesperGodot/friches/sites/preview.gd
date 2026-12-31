extends Node3D
## Small stand-in for world.gd: the relief around one place, its water, the real light and sky.
## Lets every place be designed on its own while the engine of the great map is being written.

var atlas = preload("res://friches/atlas.gd").new()
var light = preload("res://friches/light.gd").new()
var flora = preload("res://friches/sites/quiet.gd").new()
var terrain                        # the atlas answers height(), normal(), WATER
var env := Environment.new()
var sun := DirectionalLight3D.new()
var quality := 2
var materials := {}
var textures := {}


func texture(path: String) -> Texture2D:
	if not textures.has(path):
		var image := Image.load_from_file(path)
		image.generate_mipmaps()
		textures[path] = ImageTexture.create_from_image(image)
	return textures[path]


func shader(name: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://friches/%s.gdshader" % name)
	return m


func open(center: Vector2, reach: float, level := 2) -> void:
	quality = level
	atlas.open()
	terrain = atlas
	# Fine grid under the place, coarse one up to the horizon.
	ground(center, reach, 1)
	ground(center, 1024.0, 8, reach - 4.0)
	var water := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(4000, 4000)
	water.mesh = plane
	water.position = Vector3(center.x, atlas.WATER, center.y)
	water.material_override = shader("water")
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	materials.water = water.material_override
	add_child(water)
	light.setup(self)
	light.haze.position = Vector3(center.x, atlas.height(center.x, center.y) + 10.0, center.y)


func ground(center: Vector2, reach: float, step: int, hole := 0.0) -> void:
	var x0 := maxi(int(center.x - reach), -1024)
	var x1 := mini(int(center.x + reach), 1024)
	var z0 := maxi(int(center.y - reach), -1024)
	var z1 := mini(int(center.y + reach), 1024)
	var nx := (x1 - x0) / step + 1
	var nz := (z1 - z0) / step + 1
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var index := PackedInt32Array()
	for j in nz:
		for i in nx:
			var x := x0 + i * step
			var z := z0 + j * step
			points.append(Vector3(x, atlas.height(x, z) - (0.6 if hole > 0.0 else 0.0), z))
			normals.append(Vector3(atlas.height(x - step, z) - atlas.height(x + step, z), 2.0 * step, atlas.height(x, z - step) - atlas.height(x, z + step)).normalized())
	for j in nz - 1:
		for i in nx - 1:
			var c := Vector2(x0 + (i + 0.5) * step, z0 + (j + 0.5) * step) - center
			if maxf(absf(c.x), absf(c.y)) < hole - step:
				continue
			var a := j * nx + i
			index.append_array([a, a + 1, a + nx, a + 1, a + nx + 1, a + nx])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var node := MeshInstance3D.new()
	node.mesh = mesh
	if not materials.has("preview"):
		var m := shader("sites/preview")
		var images: Array[Image] = []
		for name in ["meadow", "path", "moss", "rock", "mud", "leaves", "asphalt"]:
			var image := Image.load_from_file("res://friches/tex/ground/%s.webp" % name)
			image.convert(Image.FORMAT_RGBA8)
			image.generate_mipmaps()
			images.append(image)
		var stack := Texture2DArray.new()
		stack.create_from_images(images)
		m.set_shader_parameter("skin", stack)
		m.set_shader_parameter("regions", ImageTexture.create_from_image(atlas.regions))
		m.set_shader_parameter("regions2", ImageTexture.create_from_image(atlas.regions2))
		m.set_shader_parameter("ways", ImageTexture.create_from_image(atlas.ways))
		materials.preview = m
	node.material_override = materials.preview
	add_child(node)
	if hole == 0.0:
		var shape := ConcavePolygonShape3D.new()
		var faces := PackedVector3Array()
		for k in index:
			faces.append(points[k])
		shape.set_faces(faces)
		var holder := StaticBody3D.new()
		var c := CollisionShape3D.new()
		c.shape = shape
		holder.add_child(c)
		add_child(holder)
