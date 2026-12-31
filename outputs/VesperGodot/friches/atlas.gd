extends RefCounted
## The great map of Les Friches (2 km x 2 km), drawn by outputs/Blender/friches/world_map.py and
## read from atlas/. Pure data, no node: relief, regions, roads, places. x east, z south, metres.

const FOLDER := "res://friches/atlas/"
const HALF := 1024
const WIDTH := 2 * HALF + 1
const WATER := -1.6
const REGIONS := ["town", "forest", "marsh", "coast", "highland", "rust", "village", "meadow"]

var heights := PackedFloat32Array()      # 1 m grid, WIDTH x WIDTH, rows along z
var regions: Image                       # r town, g forest, b marsh, a coast (2 m per pixel)
var regions2: Image                      # r highland, g rust, b village, a meadow
var ways: Image                          # r road, g trail, b near a way, a rock
var plan := {}                           # regions, places, roads, trails, river, bridges, vistas
var places := {}                         # key -> place {key, name, region, kind, at: Vector2, radius, y}
var region_data := PackedByteArray()
var region2_data := PackedByteArray()
var ways_data := PackedByteArray()
var pixels := HALF


func open() -> void:
	var raw := FileAccess.get_file_as_bytes(FOLDER + "height.bin")
	heights = raw.decompress(WIDTH * WIDTH * 4, FileAccess.COMPRESSION_DEFLATE).to_float32_array()
	assert(heights.size() == WIDTH * WIDTH)
	regions = read("regions.png")
	regions2 = read("regions2.png")
	ways = read("ways.png")
	pixels = regions.get_width()
	region_data = regions.get_data()
	region2_data = regions2.get_data()
	ways_data = ways.get_data()
	plan = JSON.parse_string(FileAccess.get_file_as_string(FOLDER + "plan.json"))
	for list in [plan.places, plan.regions, plan.vistas]:
		for p in list:
			p.at = Vector2(p.at[0], p.at[1])
	for p in plan.places:
		places[p.key] = p


func read(name: String) -> Image:
	var image := Image.load_from_file(ProjectSettings.globalize_path(FOLDER + name))
	image.convert(Image.FORMAT_RGBA8)
	return image


func height(x: float, z: float) -> float:
	var fx := clampf(x + HALF, 0.0, WIDTH - 1.001)
	var fz := clampf(z + HALF, 0.0, WIDTH - 1.001)
	var i := int(fx)
	var j := int(fz)
	var tx := fx - i
	var tz := fz - j
	var k := j * WIDTH + i
	return lerpf(lerpf(heights[k], heights[k + 1], tx), lerpf(heights[k + WIDTH], heights[k + WIDTH + 1], tx), tz)


func normal(x: float, z: float) -> Vector3:
	return Vector3(height(x - 1, z) - height(x + 1, z), 2.0, height(x, z - 1) - height(x, z + 1)).normalized()


func on_ground(p: Vector2, up := 0.0) -> Vector3:
	return Vector3(p.x, height(p.x, p.y) + up, p.y)


func pixel(x: float, z: float) -> int:
	var i := clampi(int((x + HALF) * pixels / (2.0 * HALF)), 0, pixels - 1)
	var j := clampi(int((z + HALF) * pixels / (2.0 * HALF)), 0, pixels - 1)
	return (j * pixels + i) * 4


## Share (0..1) of a region, by its name in REGIONS.
func share(region: String, x: float, z: float) -> float:
	var c := REGIONS.find(region)
	return (region_data[pixel(x, z) + c] if c < 4 else region2_data[pixel(x, z) + c - 4]) / 255.0


## Name of the strongest region at a point.
func region(x: float, z: float) -> String:
	var k := pixel(x, z)
	var best := 7
	var top := -1
	for c in 8:
		var v := region_data[k + c] if c < 4 else region2_data[k + c - 4]
		if v > top:
			top = v
			best = c
	return REGIONS[best]


func road(x: float, z: float) -> float:
	return ways_data[pixel(x, z)] / 255.0


func trail(x: float, z: float) -> float:
	return ways_data[pixel(x, z) + 1] / 255.0


func near_way(x: float, z: float) -> float:
	return ways_data[pixel(x, z) + 2] / 255.0


func rock(x: float, z: float) -> float:
	return ways_data[pixel(x, z) + 3] / 255.0


## The named place a point belongs to, or {} in open country.
func place_at(p: Vector2, margin := 8.0) -> Dictionary:
	var best := {}
	var near := INF
	for key in places:
		var d: float = p.distance_to(places[key].at) - places[key].radius
		if d < margin and d < near:
			near = d
			best = places[key]
	return best


## The region a point belongs to, for its name on screen ({} between regions).
func region_at(p: Vector2) -> Dictionary:
	var best := {}
	var near := 1.0
	for r in plan.regions:
		var d: float = p.distance_to(r.at) / (r.reach * 1.15)
		if d < near:
			near = d
			best = r
	return best
