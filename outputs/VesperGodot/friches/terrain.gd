extends RefCounted
## Ground of Les Friches, 2 km x 2 km. The relief comes from the atlas; this script turns it into
## a collision shape, a mesh whose detail follows the eye, and the maps every ground shader reads.
## The mesh is five square rings around the camera (1, 2, 4, 8 and 16 m quads) lifted by the height
## texture; each ring melts into the next one before its edge, so there is neither crack nor pop.

const HALF := 1024           # the ground spans [-HALF, HALF] metres on x and z
const WATER := -1.6          # surface of the flood: sea, river, canal, marsh
const LAKE := Vector2(96, -6)
const CAMP := Vector2(0, 128)
const PLAZA := Vector2(0, 40)
const CITY := 128.0          # streets and blocks of the old city inside this square
const TOWN := 180            # the old city keeps its own finer land maps inside this square

const LEVELS := 5
const RIM := 128             # quads from the middle of a ring to its edge
const HOLE := 60             # quads from the middle to the hole filled by the finer ring
const BLOCK := 32            # metres, cells of the coarse table of lowest and highest points

var atlas
var heights := PackedFloat32Array()   # 1 m grid, (2*HALF+1)^2 samples, rows along z
var width := 2 * HALF + 1
var low := PackedFloat32Array()       # per BLOCK cell
var high := PackedFloat32Array()
var blocks := 2 * HALF / BLOCK
## Scanned layers of the ground, in the order ground.gdshader names them.
const TEX := "res://friches/tex/ground/"
const LAYERS := ["asphalt", "plates", "pavers", "cobble", "meadow", "path", "leaves", "mud", "moss", "rock", "sand", "cliff", "gold"]
var maps := {}      # land maps read by land.gdshaderinc
var single := {}
## Overgrowth map shared by the ground shader and the scattering: 0 tended, 1 wild. It covers the
## old city and repeats beyond it, mirrored so that no seam shows.
const GROWTH_SIZE := 512
var growth: Image
var growth_data := PackedByteArray()
var rings: Array = []                 # [{quad, center, pieces: [[node, offset, size]]}]
var skin: ShaderMaterial              # material of the ground mesh
var job := -1
var arenas := PackedVector4Array()    # x, z, radius, ground (flora.mark_places)
var lift: Image                       # heights, for the graphics card
var lean: Image                       # normals


func generate() -> void:
	if atlas == null:
		atlas = load("res://friches/atlas.gd").new()
		atlas.open()
	heights = atlas.heights
	carve()
	atlas.heights = heights          # the places stand on the same ground
	var k := 2.0 * TOWN / GROWTH_SIZE
	var wild := FastNoiseLite.new()
	wild.seed = 23
	wild.fractal_octaves = 3
	wild.frequency = 0.03 * k
	wild.offset = Vector3(-TOWN / k, -TOWN / k, 0)
	growth = wild.get_image(GROWTH_SIZE, GROWTH_SIZE, false, false, true)
	growth_data = growth.get_data()
	job = WorkerThreadPool.add_task(prepare, true, "relief")


## Dunes, strand, fords and trails cut into the slopes (outputs/Blender/friches/plants_world.py).
func carve() -> void:
	var path := "res://friches/models/plants/carve.bin"
	if not FileAccess.file_exists(path):
		return
	var raw := FileAccess.get_file_as_bytes(path)
	var data := raw.slice(4).decompress(raw.decode_s32(0), FileAccess.COMPRESSION_DEFLATE)
	var runs := data.decode_s32(0)
	var o := 4 + runs * 8
	for r in runs:
		var from := data.decode_s32(4 + r * 8)
		for k in range(from, from + data.decode_s32(8 + r * 8)):
			heights[k] += data.decode_s16(o) * 0.01
			o += 2


## Slow tables, worked out beside the main thread while the city is being built.
func prepare() -> void:
	lift = Image.create_from_data(width, width, false, Image.FORMAT_RF, heights.to_byte_array())
	lean = lift.duplicate()
	lean.bump_map_to_normal_map(1.0)
	lean.convert(Image.FORMAT_RGB8)
	lean.generate_mipmaps()
	low.resize(blocks * blocks)
	high.resize(blocks * blocks)
	for b in blocks:
		for a in blocks:
			var lo := INF
			var hi := -INF
			for j in range(0, BLOCK + 1, 4):
				var row := (b * BLOCK + j) * width + a * BLOCK
				for i in range(0, BLOCK + 1, 4):
					var h := heights[row + i]
					lo = minf(lo, h)
					hi = maxf(hi, h)
			# Crags can stand between two samples.
			low[b * blocks + a] = lo - 3.0
			high[b * blocks + a] = hi + 3.0


func settle() -> void:
	if job >= 0:
		WorkerThreadPool.wait_for_task_completion(job)
		job = -1


## Lowest and highest ground of a rectangle (metres), a little generous.
func span(x0: float, z0: float, x1: float, z1: float) -> Vector2:
	var lo := INF
	var hi := -INF
	var i0 := clampi(floori((x0 + HALF) / BLOCK), 0, blocks - 1)
	var i1 := clampi(floori((x1 + HALF) / BLOCK), 0, blocks - 1)
	for j in range(clampi(floori((z0 + HALF) / BLOCK), 0, blocks - 1), clampi(floori((z1 + HALF) / BLOCK), 0, blocks - 1) + 1):
		for i in range(i0, i1 + 1):
			lo = minf(lo, low[j * blocks + i])
			hi = maxf(hi, high[j * blocks + i])
	return Vector2(lo, hi)


static func fold(v: float) -> int:
	var n := fposmod(v, 2.0 * GROWTH_SIZE)
	return clampi(int(n if n < GROWTH_SIZE else 2.0 * GROWTH_SIZE - n), 0, GROWTH_SIZE - 1)


## Overgrowth at a world point (0..1), same values the shaders read.
func wildness(x: float, z: float) -> float:
	var k := GROWTH_SIZE / (2.0 * TOWN)
	return growth_data[fold((z + TOWN) * k) * GROWTH_SIZE + fold((x + TOWN) * k)] / 255.0


## Bilinear height of the grid (matches the collision shape and the nearest ring of the mesh).
func height(x: float, z: float) -> float:
	var fx := clampf(x + HALF, 0.0, width - 1.001)
	var fz := clampf(z + HALF, 0.0, width - 1.001)
	var i := int(fx)
	var j := int(fz)
	var tx := fx - i
	var tz := fz - j
	var k := j * width + i
	# The same two triangles as the picture and the collision shape, exact even on a cliff.
	if tx + tz < 1.0:
		var h := heights[k]
		return h + (heights[k + 1] - h) * tx + (heights[k + width] - h) * tz
	var h := heights[k + width + 1]
	return h + (heights[k + width] - h) * (1.0 - tx) + (heights[k + 1] - h) * (1.0 - tz)


func normal(x: float, z: float) -> Vector3:
	return Vector3(height(x - 1, z) - height(x + 1, z), 2.0, height(x, z - 1) - height(x, z + 1)).normalized()


## Street mask of the old city, shared with ground.gdshader (1 on asphalt).
func street(x: float, z: float) -> float:
	var edge := maxf(absf(x), absf(z))
	if edge > CITY:
		return atlas.road(x, z) if atlas else 0.0
	var mx := fposmod(x - 20.0, 40.0)
	var mz := fposmod(z - 20.0, 40.0)
	var d := minf(minf(mx, 40.0 - mx), minf(mz, 40.0 - mz))
	return (1.0 - smoothstep(4.6, 5.4, d)) * (1.0 - smoothstep(CITY - 10.0, CITY, edge))


# ---------------------------------------------------------------- solid ground

## One height map for the whole country: solid everywhere at once, nothing to wait for.
func build_body(parent: Node3D) -> void:
	var shape := HeightMapShape3D.new()
	shape.map_width = width
	shape.map_depth = width
	shape.map_data = heights
	var holder := CollisionShape3D.new()
	holder.shape = shape
	var body := StaticBody3D.new()
	body.name = "GroundBody"
	body.add_child(holder)
	parent.add_child(body)


# ---------------------------------------------------------------- the mesh around the eye

## Flat grid of w x d quads of `quad` metres, laid from the origin towards +x and +z.
static func patch(w: int, d: int, quad: float) -> ArrayMesh:
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	points.resize((w + 1) * (d + 1))
	normals.resize(points.size())
	normals.fill(Vector3.UP)
	uvs.resize(points.size())
	uvs.fill(Vector2(quad, 0))
	for j in d + 1:
		for i in w + 1:
			points[j * (w + 1) + i] = Vector3(i, 0, j) * quad
	var index := PackedInt32Array()
	index.resize(w * d * 6)
	var k := 0
	for j in d:
		for i in w:
			# Same diagonal as the collision shape.
			var a := j * (w + 1) + i
			index[k] = a
			index[k + 1] = a + 1
			index[k + 2] = a + w + 1
			index[k + 3] = a + 1
			index[k + 4] = a + w + 2
			index[k + 5] = a + w + 1
			k += 6
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func build_mesh(parent: Node3D, material: ShaderMaterial) -> void:
	skin = material
	var root := Node3D.new()
	root.name = "Ground"
	parent.add_child(root)
	for level in LEVELS:
		var quad := float(1 << level)
		var pieces := []
		if level == 0:
			var mesh := patch(64, 64, quad)
			for j in 4:
				for i in 4:
					pieces.append(piece(root, mesh, Vector2(i * 64 - RIM, j * 64 - RIM), Vector2(64, 64), quad))
		else:
			var side := RIM - HOLE
			var wide := patch(64, side, quad)
			var tall := patch(side, HOLE, quad)
			for i in 4:
				pieces.append(piece(root, wide, Vector2(i * 64 - RIM, -RIM), Vector2(64, side), quad))
				pieces.append(piece(root, wide, Vector2(i * 64 - RIM, HOLE), Vector2(64, side), quad))
			for i in 2:
				pieces.append(piece(root, tall, Vector2(-RIM, i * HOLE - HOLE), Vector2(side, HOLE), quad))
				pieces.append(piece(root, tall, Vector2(HOLE, i * HOLE - HOLE), Vector2(side, HOLE), quad))
		rings.append({"quad": quad, "center": Vector2(INF, INF), "pieces": pieces})


func piece(root: Node3D, mesh: Mesh, offset: Vector2, size: Vector2, quad: float) -> Array:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = skin
	# Cliffs and banks throw shadows; beyond the reach of the sun's shadow maps it would be wasted.
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if quad < 3.0 else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	root.add_child(node)
	return [node, offset * quad, size * quad]


## Keep the rings around the eye. Call every frame, before rendering.
func follow(eye: Vector3) -> void:
	if rings.is_empty():
		return
	var e := Vector2(eye.x, eye.z)
	skin.set_shader_parameter("eye", e)
	for ring in rings:
		var step: float = ring.quad * 2.0
		var center := (e / step).round() * step
		if center == ring.center:
			continue
		ring.center = center
		for p in ring.pieces:
			var corner: Vector2 = center + p[1]
			var size: Vector2 = p[2]
			var y := span(corner.x, corner.y, corner.x + size.x, corner.y + size.y)
			p[0].position = Vector3(corner.x, 0, corner.y)
			p[0].custom_aabb = AABB(Vector3(-ring.quad, minf(y.x, -16.0) if maxf(absf(corner.x), absf(corner.y)) > HALF - size.x else y.x, -ring.quad),
				Vector3(size.x + ring.quad * 2.0, y.y - y.x + 20.0, size.y + ring.quad * 2.0))


## Global illumination reads a plain floor laid just under the real one (see bounce.gdshader): the light
## bouncing off dead leaves in full sun, where the trees should shade them, turned trunks and grass orange.
## It never moves, so nothing has to be worked out again when the eye does.
func build_bounce(parent: Node3D, material: ShaderMaterial) -> void:
	var root := Node3D.new()
	root.name = "GroundBounce"
	parent.add_child(root)
	var tile := 128
	var mesh := patch(tile / 4, tile / 4, 4.0)
	for z in range(-HALF, HALF, tile):
		for x in range(-HALF, HALF, tile):
			var node := MeshInstance3D.new()
			var y := span(x, z, x + tile, z + tile)
			node.mesh = mesh
			node.material_override = material
			node.position = Vector3(x, 0, z)
			node.custom_aabb = AABB(Vector3(0, y.x - 1.0, 0), Vector3(tile, y.y - y.x + 2.0, tile))
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.gi_mode = GeometryInstance3D.GI_MODE_STATIC
			node.visibility_range_end = 380.0
			root.add_child(node)


# ---------------------------------------------------------------- land maps and materials

## Upload the maps that ground and grass share. walls, shade: the old city, half a metre per pixel.
## drifts, owners: the noises meadow.gd sows by, so the hills wear the colour of their flowers.
## yards: buildings and clearings of the country. crowns: leaf litter and shade of the woods.
func publish(walls: Image, shade: Image, yards: Image, crowns: Image, lanes: Image, drifts: Image, owners: Image, tufts: Image) -> void:
	settle()
	maps.drifts = ImageTexture.create_from_image(drifts)
	maps.owners = ImageTexture.create_from_image(owners)
	maps.tufts = ImageTexture.create_from_image(tufts)
	maps.growth = ImageTexture.create_from_image(growth)
	maps.heights = ImageTexture.create_from_image(lift)
	maps.relief = ImageTexture.create_from_image(lean)
	maps.walls = ImageTexture.create_from_image(walls)
	maps.shade = ImageTexture.create_from_image(shade)
	maps.yards = ImageTexture.create_from_image(yards)
	maps.crowns = ImageTexture.create_from_image(crowns)
	maps.lanes = ImageTexture.create_from_image(lanes)
	maps.regions = ImageTexture.create_from_image(atlas.regions)
	maps.regions2 = ImageTexture.create_from_image(atlas.regions2)
	maps.ways = ImageTexture.create_from_image(atlas.ways)
	lift = null
	lean = null


func share(m: ShaderMaterial) -> void:
	for key in maps:
		m.set_shader_parameter(key, maps[key])
	m.set_shader_parameter("half_size", float(HALF))
	m.set_shader_parameter("town_half", float(TOWN))
	m.set_shader_parameter("water_level", WATER)
	m.set_shader_parameter("plaza", PLAZA)
	m.set_shader_parameter("camp", CAMP)
	m.set_shader_parameter("arenas", arenas)
	m.set_shader_parameter("city_radius", CITY)


func layer_texture(name: String, images: Dictionary) -> Texture2D:
	if not single.has(name):
		single[name] = ImageTexture.create_from_image(images[TEX + name + ".webp"])
	return single[name]


## Material of the ground mesh. images: decoded files by path (flora.read_images).
func material(world, images: Dictionary) -> ShaderMaterial:
	var m: ShaderMaterial = world.shader("ground")
	for suffix in ["", "_n"]:
		var list: Array[Image] = []
		for name in LAYERS:
			var image: Image = images[TEX + name + suffix + ".webp"]
			if not image.is_compressed():
				image.convert(Image.FORMAT_RGBA8)
			list.append(image)
		var stack := Texture2DArray.new()
		stack.create_from_images(list)
		m.set_shader_parameter("skin" + suffix, stack)
	share(m)
	world.materials.ground = m
	return m
