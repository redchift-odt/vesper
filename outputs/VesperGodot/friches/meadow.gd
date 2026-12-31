extends RefCounted
## What grows at the foot of the trees and in the open country: ferns, flowers, heather, reeds, water
## lilies, mushrooms. Sown sector by sector by wilds.gd on the worker threads, always the same for the
## same place. Nothing here may touch the scene or anything that another thread could be writing.

const STEP := 4.0            # one handful of seeds every four metres
const ACROSS := 16           # handfuls across a sector
const HALF := 1024.0
enum { TOWN, FOREST, MARSH, COAST, HIGHLAND, RUST, VILLAGE, MEADOW }

var world
var terrain
var atlas
var flora
var wide := FastNoiseLite.new()        # which flower owns this part of the meadow
var drift := FastNoiseLite.new()       # tongues and clearings, some twenty metres across
var tuft := FastNoiseLite.new()        # handfuls
var many := {}                         # plant -> number of its variants, for those that exist


func setup(owner) -> void:
	world = owner
	terrain = owner.terrain
	atlas = owner.atlas
	flora = owner.flora
	for n in [[wide, 0.0065, 31], [drift, 0.024, 32], [tuft, 0.085, 33]]:
		n[0].seed = n[2]
		n[0].frequency = n[1]
		n[0].fractal_octaves = 3
	# "fern0", "fern1"... are variants of one plant.
	for key: String in flora.kinds:
		var name := key.rstrip("0123456789")
		many[name] = many.get(name, 0) + 1


## The same noise as a picture of the whole map, for the ground to wear the colour of its flowers.
func picture(noise: FastNoiseLite, side: int) -> Image:
	var step := 2.0 * HALF / side
	var n: FastNoiseLite = noise.duplicate()
	n.frequency = noise.frequency * step
	n.offset = Vector3(0.5 - HALF / step, 0.5 - HALF / step, 0)
	return n.get_image(side, side, false, false, false)


## One seed: position, height of the ground, and whether anything may grow there.
class Hand:
	var rng := RandomNumberGenerator.new()
	var put: Callable
	var sower
	var terrain
	var flora
	var arena := 0                 # the ground of the arena being sown, 0 elsewhere

	func ground(x: float, z: float, wall := 0.35) -> bool:
		return absf(x) < 1012.0 and absf(z) < 1012.0 and not (flora.built(x, z) if arena else flora.taken(x, z, false)) and flora.off_road(x, z) > wall

	func plant(name: String, x: float, z: float, size: float, sink := 0.03, flat := 1.0) -> void:
		# "lupin" is any of its variants, "lupin1" that one.
		var key := name
		if not flora.kinds.has(name):
			var n: int = sower.many.get(name, 0)
			if n == 0:
				return
			key = name + str(rng.randi() % n)
		put.call(key, Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(size, size * flat, size)), Vector3(x, terrain.height(x, z) - sink, z)))

	## A drift of one species: dense in the middle, a few outliers.
	func sweep(name: String, x: float, z: float, radius: float, count: int, lo: float, hi: float, flat := 1.0) -> void:
		if not sower.many.has(name) and not flora.kinds.has(name):
			return
		for i in count:
			var o := Vector2.from_angle(rng.randf() * TAU) * radius * pow(rng.randf(), 0.7)
			if ground(x + o.x, z + o.y) and terrain.height(x + o.x, z + o.y) > terrain.WATER + 0.15:
				plant(name, x + o.x, z + o.y, rng.randf_range(lo, hi) * (1.1 - 0.35 * o.length() / radius), 0.03, flat)

	## Lying flat on the slope.
	func lay(name: String, x: float, z: float, size: float, sink := 0.0) -> void:
		var n: int = sower.many.get(name, 0)
		if n == 0 or not ground(x, z):
			return
		var up: Vector3 = terrain.normal(x, z)
		var b := Basis(Quaternion(Vector3.UP, up)) * Basis(Vector3.UP, rng.randf() * TAU)
		put.call(name + str(rng.randi() % n), Transform3D(b.scaled(Vector3.ONE * size), Vector3(x, terrain.height(x, z) - sink, z)))


func sow(key: Vector2i, corner: Vector2, put: Callable, flowers: Array[Vector3]) -> void:
	var hand := Hand.new()
	hand.rng.seed = hash(key) + 17
	hand.put = put
	hand.sower = self
	hand.terrain = terrain
	hand.flora = flora
	var rng := hand.rng
	var share := PackedFloat32Array()
	share.resize(8)
	for j in ACROSS:
		for i in ACROSS:
			var x := corner.x + (i + rng.randf()) * STEP
			var z := corner.y + (j + rng.randf()) * STEP
			if maxf(absf(x), absf(z)) < 176.0 or maxf(absf(x), absf(z)) > 1010.0:
				continue
			var h: float = terrain.height(x, z)
			var over: float = h - terrain.WATER
			if over < -2.6:
				continue
			# A seed belongs to one region, drawn by lot where two of them meet.
			var k: int = atlas.pixel(x, z)
			var sum := 0.0
			for c in 8:
				share[c] = atlas.region_data[k + c] if c < 4 else atlas.region2_data[k + c - 4]
				sum += share[c]
			var pick := rng.randf() * sum
			var region := 0
			while region < 7 and pick > share[region]:
				pick -= share[region]
				region += 1
			var n := drift.get_noise_2d(x, z)
			var t := tuft.get_noise_2d(x, z)
			if over < 0.45:
				shore(hand, region, x, z, over, n, t)
				continue
			hand.arena = arena_at(x, z)
			if not hand.ground(x, z):
				continue
			if hand.arena and hand.arena != 5:
				den(hand, x, z, n, t)
				continue
			var steep: float = 1.0 - terrain.normal(x, z).y
			if steep > 0.30:
				cliff(hand, x, z, steep)
				continue
			var off: float = flora.off_road(x, z)
			if off < 4.6 and verge(hand, region, x, z, off, over, t):
				continue
			if rng.randf() < 0.5 and region != HIGHLAND and hand.arena == 0 and flora.beside(x, z):
				hand.sweep(["hydrangea", "bindweed", "hydrangea", "foxglove"][rng.randi() % 4], x, z, 0.8, rng.randi_range(1, 2), 0.8, 1.2)
			match region:
				FOREST:
					forest(hand, x, z, n, t)
				MARSH:
					marsh(hand, x, z, over, n, t)
				COAST:
					coast(hand, x, z, over, n, t)
				HIGHLAND:
					highland(hand, x, z, n, t)
				RUST:
					rust(hand, x, z, n, t)
				VILLAGE:
					village(hand, x, z, n, t, flowers)
				_:
					meadow(hand, x, z, n, t, flowers)


## Ledges of the cliffs, 1 in their middle: the same beds as ledge_at in land.gdshaderinc.
static func ledge(y: float, n: float, t: float) -> float:
	return sin(y * 0.80 + n * 7.0) * 0.6 + sin(y * 0.31 + 2.0 + n * 3.0) * 0.4 + t * 0.7


## Cliffs: grass and ferns lean out of the ledges, ivy falls from them and spreads where the rock is damp.
func cliff(hand: Hand, x: float, z: float, steep: float) -> void:
	var rng := hand.rng
	# The steeper the wall, the more rock under each handful.
	for k in clampi(roundi(8.0 / (1.05 - steep)), 10, 30):
		var a := x + rng.randf_range(-2.2, 2.2)
		var b := z + rng.randf_range(-2.2, 2.2)
		var y: float = terrain.height(a, b)
		var out: Vector3 = terrain.normal(a, b)
		if y < terrain.WATER + 0.5 or out.y > 0.80 or not hand.ground(a, b, 1.5):
			continue
		var n := drift.get_noise_2d(a, b)
		var shelf := ledge(y, n, tuft.get_noise_2d(a, b))
		var across := Vector3.UP.cross(out).normalized()
		var fall := out.cross(across).normalized()          # up along the slope
		if shelf > 0.42:
			var lean := out.lerp(Vector3.UP, 0.62).normalized()
			var b1 := Basis(Quaternion(Vector3.UP, lean)) * Basis(Vector3.UP, rng.randf() * TAU)
			var pick := rng.randf()
			var name := "sedge" if pick < 0.55 else ("fern" if pick < 0.82 else ("heather" if terrain.height(a, b) > 6.0 else "sedge"))
			hand.put.call(name + str(rng.randi() % int(many[name])), Transform3D(b1.scaled(Vector3.ONE * rng.randf_range(0.8, 1.5)), Vector3(a, y, b) - out * 0.05))
			if shelf < 0.75 and rng.randf() < 0.36:
				var turn := Basis(out, rng.randf_range(-0.12, 0.12)) * Basis(across, fall, out)
				hand.put.call("ivy_strand%d" % (rng.randi() % 3), Transform3D(turn.scaled_local(Vector3(rng.randf_range(0.9, 1.5), rng.randf_range(0.8, 1.35), 1.0)), Vector3(a, y, b) + out * 0.10))
		if n > 0.17 and shelf < 0.7 and out.y < 0.58 and tuft.get_noise_2d(a * 1.7, y * 2.6) > -0.12:
			# Sheets of ivy, whole in their middle, in rags towards their edges.
			var thick := smoothstep(0.17, 0.36, n)
			if rng.randf() < 0.30 + 0.75 * thick:
				for patch in 2 + roundi(2.0 * thick):
					var wide := 0.9 + 0.9 * (1.0 - thick)
					var c := a + rng.randf_range(-wide, wide)
					var d := b + rng.randf_range(-wide, wide)
					# Each sheet leans its own way, so that the leaves do not take the sun like a poster.
					var turn := Basis(across, rng.randf_range(-0.22, 0.16)) * Basis(fall, rng.randf_range(-0.22, 0.22)) * Basis(out, rng.randf_range(-0.7, 0.7)) * Basis(across, fall, out)
					var key: String = ("ivy_dense%d" if n > 0.27 else "ivy_loose%d") % (rng.randi() % 2)
					hand.put.call(key, Transform3D(turn.scaled_local(Vector3.ONE * rng.randf_range(0.7, 1.15 + 0.45 * thick)), Vector3(c, terrain.height(c, d), d) + out * rng.randf_range(0.03, 0.20)))
				if thick < 0.6 and rng.randf() < 0.5:
					hand.put.call("ivy_strand%d" % (rng.randi() % 3), Transform3D((Basis(out, rng.randf_range(-0.15, 0.15)) * Basis(across, fall, out)).scaled_local(Vector3(rng.randf_range(0.9, 1.4), rng.randf_range(0.7, 1.3), 1.0)), Vector3(a, y, b) + out * 0.12))


## Which living ground an arena wears here (flora.ARENAS), 0 outside.
func arena_at(x: float, z: float) -> int:
	for a: Vector4 in terrain.arenas:
		if a.w > 0.0 and Vector2(x - a.x, z - a.y).length_squared() < a.z * a.z * 1.05:
			return int(a.w)
	return 0


## The arenas: thick and low, so that nothing hides the beast. Pools and slabs follow `tuft`, as the ground does.
func den(hand: Hand, x: float, z: float, n: float, t: float) -> void:
	var rng := hand.rng
	match hand.arena:
		1:
			hand.sweep("clover", x, z, 2.7, rng.randi_range(8, 12), 0.95, 1.6)
			if n > 0.05:
				hand.sweep("daisy", x, z, 2.4, rng.randi_range(9, 15), 0.5, 0.8)
			elif n < -0.03:
				hand.sweep("bluebell" if t > -0.2 else "periwinkle", x, z, 2.4, rng.randi_range(14, 20), 0.75, 1.1)
			elif t > 0.2:
				hand.sweep("celandine", x, z, 1.6, rng.randi_range(3, 6), 0.6, 0.85)
		2:
			if t < -0.05 and t > -0.17:
				hand.sweep("iris", x, z, 1.5, rng.randi_range(4, 7), 0.6, 0.85)
				if rng.randf() < 0.4:
					hand.sweep("reed", x, z, 1.2, 3, 0.3, 0.45)
			elif t > 0.0:
				hand.sweep("clover", x, z, 2.5, rng.randi_range(4, 7), 0.9, 1.5)
				if n > 0.05:
					hand.sweep("daisy" if t > 0.15 else "celandine", x, z, 2.2, rng.randi_range(5, 9), 0.55, 0.85)
		3:
			if t > 0.3:
				hand.lay("stone", x + 1.2, z, rng.randf_range(0.25, 0.5), 0.12)
			elif n > -0.28:
				hand.sweep("heather", x, z, 3.0, rng.randi_range(22, 28), 1.45, 2.05, 0.48)
			else:
				hand.sweep("clover", x, z, 2.6, rng.randi_range(8, 12), 0.9, 1.5)
				hand.sweep("fern", x, z, 1.8, rng.randi_range(2, 4), 0.4, 0.65)
				hand.sweep("sedge", x, z, 2.6, 2, 0.45, 0.7)
		4:
			if t > 0.28 and rng.randf() < 0.4:
				hand.lay("stone", x + 1.0, z, rng.randf_range(0.2, 0.45), 0.1)
			elif t < -0.12 and t > -0.26:
				hand.sweep("reed", x, z, 1.4, rng.randi_range(2, 5), 0.25, 0.42)
				hand.sweep("dock", x, z, 1.4, rng.randi_range(2, 4), 0.6, 0.9)
			elif n > 0.0:
				hand.sweep("sorrel", x, z, 2.2, rng.randi_range(5, 9), 0.55, 0.85)
			else:
				hand.sweep("clover", x, z, 2.4, rng.randi_range(3, 6), 0.8, 1.3)
		6:
			hand.sweep("clover", x, z, 2.7, rng.randi_range(5, 8), 0.95, 1.6)
			var name: String = "daisy" if n > 0.16 else ("poppy" if n > 0.0 else ("cornflower" if n > -0.18 else "celandine"))
			hand.sweep(name, x, z, 2.6, rng.randi_range(6, 10) if t > -0.15 else 2, 0.6, 0.9)
		7:
			# The great bell fell in the hay: poppies in long drifts, plumes between them.
			if n > -0.12:
				hand.sweep("poppy", x, z, 2.6, rng.randi_range(9, 14), 1.35, 1.8)
				if t > 0.15:
					hand.sweep("daisy", x, z, 2.2, rng.randi_range(3, 6), 1.4, 1.8)
			elif t > -0.1:
				hand.sweep("plume", x, z, 2.4, rng.randi_range(2, 4), 0.75, 1.1)
			else:
				hand.sweep("cornflower", x, z, 2.4, rng.randi_range(6, 10), 1.2, 1.6)


## Nobody has mown the roadsides for thirty summers. Every stretch has its own flower, drawn from those of
## the region ("" leaves it to the grass), and the next stretch another: no plant follows the traveller.
const VERGES := {
	FOREST: ["foxglove", "", "hydrangea", "", "bluebell", "", "meadowsweet"],
	MARSH: ["meadowsweet", "hogweed", "", "iris", "", "hogweed"],
	COAST: ["thrift", "", "plume", "", "bindweed", "daisy", ""],
	HIGHLAND: ["gorse", "", "", "foxglove", "", "gorse", "", "daisy"],
	RUST: ["plume", "", "goldenrod", "", "", "bindweed"],
	VILLAGE: ["poppy", "daisy", "", "hydrangea", "cornflower", "", "sunflower", "bindweed"],
}
const PLAIN := ["poppy", "", "daisy", "hogweed", "", "plume", "cornflower", "", "bindweed", "goldenrod", ""]
const WATERSIDE := ["meadowsweet", "", "hogweed", "iris", ""]
# Reach of a handful, how many (from, to), size (from, to).
const HANDFULS := {
	"foxglove": [1.7, 2, 4, 0.8, 1.2], "hydrangea": [1.2, 1, 3, 0.8, 1.35], "bluebell": [2.2, 8, 13, 0.85, 1.25],
	"meadowsweet": [1.9, 3, 6, 0.8, 1.25], "hogweed": [1.9, 2, 4, 0.8, 1.35], "iris": [1.5, 3, 6, 0.8, 1.15],
	"thrift": [1.7, 5, 9, 1.4, 2.2], "plume": [1.8, 2, 4, 0.7, 1.1], "bindweed": [1.9, 3, 5, 0.9, 1.4],
	"daisy": [2.2, 6, 11, 1.0, 1.6], "gorse": [1.6, 1, 2, 0.7, 1.2], "goldenrod": [1.8, 2, 4, 0.7, 1.05],
	"poppy": [2.2, 5, 9, 1.0, 1.5], "cornflower": [2.2, 5, 9, 0.95, 1.4], "sunflower": [1.8, 1, 3, 0.75, 1.1],
}

## True when the handful has been used.
func verge(hand: Hand, region: int, x: float, z: float, off: float, over: float, t: float) -> bool:
	var rng := hand.rng
	var list: Array = WATERSIDE if over < 2.2 and region != COAST else VERGES.get(region, PLAIN)
	# Stretches of some forty metres with ragged ends.
	var stretch := Vector2i(floori(x / 42.0 + t * 0.35), floori(z / 42.0 - t * 0.35))
	var name: String = list[absi(hash(stretch)) % list.size()]
	if name == "" or t < -0.12 or (off < 1.4 and not name in ["daisy", "thrift", "bluebell", "bindweed"]):
		return false
	var h: Array = HANDFULS[name]
	hand.sweep(name, x, z, h[0], rng.randi_range(h[1], h[2]), h[3], h[4])
	return true


## Reeds and bulrushes stand in the shallows, lilies float where the water is quiet.
func shore(hand: Hand, region: int, x: float, z: float, over: float, n: float, t: float) -> void:
	var rng := hand.rng
	if region == COAST or hand.flora.taken(x, z, false):
		return
	var quiet := region == MARSH
	if over > -0.85 and over < 0.4 and n > (-0.12 if quiet else 0.1):
		for k in (7 if quiet else 4):
			var a := x + rng.randf_range(-2.2, 2.2)
			var b := z + rng.randf_range(-2.2, 2.2)
			var deep: float = terrain.height(a, b) - terrain.WATER
			if deep < -0.9 or deep > 0.4 or hand.flora.taken(a, b, false):
				continue
			hand.plant("reed", a, b, rng.randf_range(0.7, 1.35 if quiet else 1.1), 0.05)
			if rng.randf() < 0.3:
				hand.plant("reed_head", a, b, rng.randf_range(0.95, 1.35), 0.05)
			if rng.randf() < (0.35 if t > 0.0 else 0.08):
				hand.plant("cattail", a + 0.3, b, rng.randf_range(0.85, 1.25), 0.05)
	elif over < -0.35 and over > -2.4 and t > (0.02 if quiet else 0.3):
		for k in (4 if quiet else 2):
			var a := x + rng.randf_range(-2.0, 2.0)
			var b := z + rng.randf_range(-2.0, 2.0)
			if terrain.height(a, b) < terrain.WATER - 0.25 and not hand.flora.taken(a, b, false) and hand.sower.many.has("lily"):
				hand.put.call("lily" + str(rng.randi() % int(many.lily)), Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.7, 1.4)), Vector3(a, terrain.WATER, b)))
	elif over > 0.1 and rng.randf() < 0.3:
		hand.plant(["dock", "hogweed", "nettle"][rng.randi() % 3], x, z, rng.randf_range(0.8, 1.2))


## Le Berceau: a sea of ferns broken by bare litter, periwinkle, dead branches, mushrooms in the damp.
func forest(hand: Hand, x: float, z: float, n: float, t: float) -> void:
	var rng := hand.rng
	var cover: float = flora.cover_at(x, z)
	# `lane` cuts the wood across the drifts: nobody walks twenty metres without a bank of bracken.
	var lane := tuft.get_noise_2d(x * 0.42 + 311.0, z * 0.42 - 97.0)
	if n > 0.06 or lane > 0.16:
		hand.sweep("fern", x, z, 2.5, rng.randi_range(8, 12), 1.25, 2.15)
	elif n > -0.10 or lane > 0.08:
		hand.sweep("fern", x, z, 2.5, rng.randi_range(4, 6), 0.8, 1.35)
		if t < -0.05:
			hand.sweep("sedge", x, z, 2.2, rng.randi_range(2, 4), 0.7, 1.1)
		if t > 0.0:
			hand.sweep("bluebell", x, z, 2.3, rng.randi_range(4, 7), 0.9, 1.3)
	elif t > -0.14:
		# On the moss, sheets of blue under the first leaves.
		hand.sweep("bluebell", x, z, 2.6, rng.randi_range(12, 18), 0.95, 1.45)
	elif cover > 0.3 and t < -0.26:
		hand.sweep("periwinkle", x, z, 1.9, rng.randi_range(6, 11), 0.8, 1.25)
	if cover < 0.35:
		# Wells of light: everything that waited for the sun.
		if t > 0.16:
			hand.sweep("foxglove", x, z, 1.8, rng.randi_range(2, 5), 0.8, 1.25)
		elif t > 0.06:
			hand.sweep(["nettle", "hogweed", "meadowsweet", "dock"][rng.randi() % 4], x, z, 1.9, rng.randi_range(4, 8), 0.8, 1.3)
		else:
			hand.sweep("clover", x, z, 2.5, rng.randi_range(4, 7), 1.0, 1.6)
			hand.sweep("daisy" if n > 0.0 else "celandine", x, z, 2.3, rng.randi_range(4, 9), 0.6, 1.0)
	if rng.randf() < 0.16:
		hand.lay("branch", x + 0.7, z, rng.randf_range(0.8, 1.6), -0.02)
	if t > 0.16 and rng.randf() < 0.5:
		hand.sweep("mushroom", x, z, 0.8, rng.randi_range(2, 5), 0.6, 1.5)
	if rng.randf() < 0.13:
		# Humps of moss: a stone or a stump that nothing shows any more.
		hand.lay("stone", x, z + 0.8, rng.randf_range(0.3, 0.75), 0.10)


func marsh(hand: Hand, x: float, z: float, over: float, n: float, t: float) -> void:
	var rng := hand.rng
	if over < 1.3 and n > 0.05:
		for k in 3:
			hand.plant("reed", x + rng.randf_range(-1.8, 1.8), z + rng.randf_range(-1.8, 1.8), rng.randf_range(0.55, 0.95), 0.05)
	if t > 0.02:
		hand.sweep("hogweed" if n > 0.1 else ("dock" if n > -0.15 else "sorrel"), x, z, 1.8, rng.randi_range(3, 7), 0.8, 1.4)
	elif t < -0.22:
		hand.sweep("nettle" if n > 0.0 else "celandine", x, z, 1.6, rng.randi_range(4, 9), 0.8, 1.25)


## Marram holds the dunes; behind them, low flowers that do not mind the salt.
func coast(hand: Hand, x: float, z: float, over: float, n: float, t: float) -> void:
	var rng := hand.rng
	if over < 4.4:
		strand(hand, x, z, over, n, t)
	# The crests catch the sand, and the grass that holds it.
	var crest: float = terrain.height(x, z) - 0.25 * (terrain.height(x + 9.0, z) + terrain.height(x - 9.0, z) + terrain.height(x, z + 9.0) + terrain.height(x, z - 9.0))
	if over > 1.3 and (crest > 0.12 or n > 0.0):
		hand.sweep("marram", x, z, 2.5, rng.randi_range(5, 9) if crest > 0.12 else rng.randi_range(2, 5), 0.95, 1.75)
	if over > 2.2 and t > 0.15:
		hand.sweep("gazania" if n > 0.0 else "daisy", x, z, 1.5, rng.randi_range(4, 8), 0.75, 1.1)
	if over < 1.6 and rng.randf() < 0.22:
		hand.lay("drift", x, z, rng.randf_range(0.7, 1.7), -0.02)
	if over < 1.3 and rng.randf() < 0.2:
		hand.lay("stone", x + 1.0, z, rng.randf_range(0.15, 0.5), 0.05)


## What the sea throws back, along the lines its tides have drawn (the same as on the sand of ground.gdshader):
## weed in heaps, shells, bleached wood; thrift and marram where nothing has moved for a season.
func strand(hand: Hand, x: float, z: float, over: float, n: float, t: float) -> void:
	var rng := hand.rng
	var fresh := absf(over - 0.75) < 0.4
	if fresh or minf(absf(n - 0.02), absf(n + 0.24)) < 0.055:
		for k in rng.randi_range(2, 4):
			hand.lay("wrack", x + rng.randf_range(-1.9, 1.9), z + rng.randf_range(-1.9, 1.9), rng.randf_range(0.8, 1.6))
		hand.lay("shell", x + rng.randf_range(-1.5, 1.5), z + rng.randf_range(-1.5, 1.5), rng.randf_range(0.9, 1.4))
		if rng.randf() < 0.45:
			hand.lay("drift", x, z, rng.randf_range(0.8, 1.7), -0.03)
		if rng.randf() < 0.16:
			hand.lay("pole", x + 0.8, z, rng.randf_range(0.35, 0.6), 0.02)
	elif rng.randf() < 0.3:
		hand.lay("shell", x, z, rng.randf_range(0.8, 1.3))
	if over > 1.2 and t > 0.10:
		hand.sweep("marram", x, z, 1.9, rng.randi_range(3, 6), 0.85, 1.6)
	elif over > 1.4 and t < -0.18:
		hand.sweep("thrift", x, z, 1.7, rng.randi_range(5, 9), 1.4, 2.3)


## Le Beffroi: heather in wide drifts, fescue between them, nothing taller than a knee.
func highland(hand: Hand, x: float, z: float, n: float, t: float) -> void:
	var rng := hand.rng
	var dip: float = 0.25 * (terrain.height(x + 16.0, z) + terrain.height(x - 16.0, z) + terrain.height(x, z + 16.0) + terrain.height(x, z - 16.0)) - terrain.height(x, z)
	if dip > 0.8 and t > -0.1:
		hand.sweep("fern", x, z, 2.0, rng.randi_range(3, 6), 0.8, 1.35)
	elif n > -0.2:
		hand.sweep("heather", x, z, 3.4, rng.randi_range(14, 20) if n > -0.04 else rng.randi_range(7, 11), 1.2, 2.0, 0.66)
	elif t > 0.2:
		hand.sweep("sorrel", x, z, 1.4, rng.randi_range(3, 6), 0.6, 0.95)
	if rng.randf() < 0.07:
		hand.lay("stone", x, z, rng.randf_range(0.25, 0.8), 0.08)


## Les Fonderies: what settles first on slag, red sorrel and dry amaranth, twigs of the birches.
func rust(hand: Hand, x: float, z: float, n: float, t: float) -> void:
	var rng := hand.rng
	if t > 0.05:
		hand.sweep("amaranth" if n > 0.05 else "sorrel", x, z, 1.8, rng.randi_range(3, 7), 0.75, 1.3)
	elif t < -0.25:
		hand.sweep("dock", x, z, 1.4, rng.randi_range(2, 5), 0.7, 1.1)
	if n > 0.2 and flora.cover_at(x, z) > 0.25:
		hand.sweep("fern", x, z, 1.8, rng.randi_range(1, 3), 0.7, 1.15)
	if rng.randf() < 0.1:
		hand.lay("branch", x, z, rng.randf_range(0.7, 1.3), -0.02)
	if rng.randf() < 0.08:
		hand.lay("stone", x, z, rng.randf_range(0.25, 0.7), 0.06)


func village(hand: Hand, x: float, z: float, n: float, t: float, flowers: Array[Vector3]) -> void:
	var rng := hand.rng
	if t > 0.2:
		hand.sweep("celandine" if n > 0.0 else "dandelion", x, z, 1.7, rng.randi_range(4, 9), 0.6, 0.95)
		if rng.randf() < 0.3:
			flowers.append(Vector3(x, terrain.height(x, z), z))


## Meadows: each flower has its own country, a hundred metres across, and paints it in long drifts.
func meadow(hand: Hand, x: float, z: float, n: float, t: float, flowers: Array[Vector3]) -> void:
	var rng := hand.rng
	var w := wide.get_noise_2d(x, z)
	var cover: float = flora.cover_at(x, z)
	if cover > 0.45:
		hand.sweep("fern" if n > 0.0 else "nettle", x, z, 1.9, rng.randi_range(2, 5), 0.75, 1.25)
		if rng.randf() < 0.1:
			hand.lay("branch", x, z, rng.randf_range(0.7, 1.3), -0.02)
		return
	if n > 0.03:
		var name: String = "poppy" if w > 0.2 else ("daisy" if w > 0.07 else ("cornflower" if w > -0.07 else ("meadowsweet" if w > -0.2 else "gazania")))
		if not many.has(name):
			name = {"poppy": "gazania", "meadowsweet": "hogweed"}.get(name, "dandelion")
		hand.sweep(name, x, z, 2.7, rng.randi_range(10, 16) if n > 0.13 else rng.randi_range(5, 8), 0.95, 1.45)
		if t > 0.05:
			# Never one flower alone: its neighbours stray in.
			hand.sweep({"poppy": "cornflower", "daisy": "poppy", "cornflower": "daisy", "meadowsweet": "cornflower"}.get(name, "daisy"), x, z, 2.7, rng.randi_range(3, 6), 0.9, 1.3)
		if n > 0.16 and rng.randf() < 0.25:
			flowers.append(Vector3(x, terrain.height(x, z), z))
	elif n < -0.20:
		# Tall sheets in the hollows between the drifts: silver plumes, or goldenrod.
		hand.sweep("plume" if w > -0.1 else "goldenrod", x, z, 2.4, rng.randi_range(2, 4) if w > -0.1 else rng.randi_range(4, 7), 0.75, 1.2)
		if t > 0.1:
			hand.sweep("lupin%d" % (int(w * 23.0 + 40.0) % 3), x, z, 2.3, rng.randi_range(2, 4), 0.9, 1.25)
	elif n < -0.06 and absf(t) < 0.17:
		# Lupins run along the drifts in ribbons, one colour to a hillside, with a few strays.
		var shade := int(w * 23.0 + 40.0) % 3
		hand.sweep("lupin%d" % (shade if rng.randf() < 0.85 else rng.randi() % 3), x, z, 2.5, rng.randi_range(4, 7), 0.85, 1.3)
	elif cover > 0.12 and t > 0.0:
		hand.sweep("foxglove", x, z, 1.8, rng.randi_range(2, 4), 0.8, 1.2)
	elif n < -0.06 and t > 0.0:
		hand.sweep("meadowsweet" if w > 0.0 else "goldenrod", x, z, 2.4, rng.randi_range(2, 4), 0.7, 1.05)
		hand.sweep("cornflower", x, z, 2.6, rng.randi_range(3, 6), 0.95, 1.35)
	elif t > 0.25:
		hand.sweep("dock" if w < 0.0 else "sorrel", x, z, 1.4, rng.randi_range(3, 6), 0.8, 1.2)
	elif t < -0.05:
		# Between the drifts, a sprinkling: no corner of a meadow is only grass.
		hand.sweep(["daisy", "poppy", "cornflower", "clover", "daisy"][(int(w * 40.0) + rng.randi() % 2 + 40) % 5], x, z, 2.7, rng.randi_range(5, 9), 0.9, 1.35)
