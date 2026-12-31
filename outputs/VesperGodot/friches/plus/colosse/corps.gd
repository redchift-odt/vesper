extends Node3D
## What is seen of the Berce-Colline: the sculpted body, the country it carries, its veils, eyes and water.
## build() once, then place() with the bones of marche.gd every frame. All children live in the coordinates
## of the resting body, under the node of the bone that carries them.

const Marche := preload("res://friches/plus/colosse/marche.gd")
const Greffe := preload("res://friches/plus/colosse/greffe.gd")
const DIR := "res://friches/plus/colosse/"
const POND := Vector4(-4.4, 11.0, 4.3, 6.2)          # same numbers as colosse_forme.py
const POND_Y := 36.05
const SPILL := Vector2(-11.4, 10.2)
const MIDDLE := Vector3(0, 30, 0)
## kind, x, z, height, turn
const TREES := [
	["beech", -6.6, -14.5, 15.5, 0.10], ["ash", -2.8, -9.6, 11.0, 0.45], ["beech", -7.4, -7.2, 12.0, 0.70], ["birch", 2.9, -12.6, 10.5, 0.20],
	["ash", 5.6, -16.2, 12.5, 0.85], ["birch", -9.0, -2.2, 9.0, 0.33], ["apple", 0.4, -5.6, 5.0, 0.60], ["birch", 7.9, -13.0, 8.0, 0.52],
	["thorn", -4.4, -19.4, 6.5, 0.05], ["weeper", -9.1, 16.6, 9.5, 0.75], ["apple", 2.6, 15.4, 5.4, 0.15], ["beech", 6.4, 18.6, 11.5, 0.40],
	["thorn", -1.6, 21.6, 6.0, 0.90], ["birch", 9.2, 14.2, 8.0, 0.27],
]

var world
var book: Resource                   # models/colosse/corps.res
var greffe
var nodes: Array[Node3D] = []        # one per bone
var hide: ShaderMaterial
var hide_head: ShaderMaterial
var eyes: Array[ShaderMaterial] = []
var veils: Array = []                # [MultiMeshInstance3D, bone]
var pond: ShaderMaterial
var fall: ShaderMaterial
var rows := PackedVector4Array()
var rng := RandomNumberGenerator.new()
var ground_mesh: ArrayMesh
var surface := {}                    # heights of the back, on a grid of 0.5 m
var trail: Array = []                # what each bone was doing, for the veils
var sparks: ShaderMaterial
var halt: Node3D                     # the station: its own frame, x along the line, z towards the valley
var spots := {}                      # its named places, in the coordinates of the body
var solids: Array = []               # its shapes, in the coordinates of the body
var bell: Node3D
var clapper: Node3D
var hands: Array = []
var lamps: Array[OmniLight3D] = []
var bulbs: ShaderMaterial
var fine: Array = []                 # [piece, camera distance past which it cannot show]
var fine_at := 0                     # the next one to look at
var seen_from := -1.0                # camera to the body, last picture


func build(owner) -> void:
	world = owner
	book = load("res://friches/models/colosse/corps.res")
	greffe = Greffe.new(world.flora)
	rng.seed = 77
	rows.resize(72)
	for i in Marche.BONES:
		var n := Node3D.new()
		n.name = book.get_meta("bones")[i]
		add_child(n)
		nodes.append(n)
		trail.append([Vector3.ZERO, Vector3.ZERO, false])
	measure()
	body()
	look()
	woods()
	meadow()
	ivy()
	curtains()
	roots()
	water()
	station()
	fireflies()
	sort_pieces()


# ---------------------------------------------------------------- the back

## Reads the sculpted ground of the back into a grid: height(x, z) for whatever is planted there.
func measure() -> void:
	var faces: PackedVector3Array = book.get_meta("solids").torse
	for i in range(0, faces.size(), 3):
		var a := faces[i]
		var b := faces[i + 1]
		var c := faces[i + 2]
		if maxf(a.y, maxf(b.y, c.y)) < 32.0:
			continue
		var n := (b - a).cross(c - a)
		if absf(n.y) < 0.35 * n.length():
			continue
		var low := a.min(b).min(c)
		var high := a.max(b).max(c)
		for x in range(ceili(low.x * 2.0), floori(high.x * 2.0) + 1):
			for z in range(ceili(low.z * 2.0), floori(high.z * 2.0) + 1):
				var p := Vector2(x * 0.5, z * 0.5)
				var u := Geometry2D.point_is_inside_triangle(p, Vector2(a.x, a.z), Vector2(b.x, b.z), Vector2(c.x, c.z))
				if u:
					var y := a.y - (n.x * (p.x - a.x) + n.z * (p.y - a.z)) / n.y
					var k := Vector2i(x, z)
					surface[k] = maxf(surface.get(k, -INF), y)


func height(x: float, z: float) -> float:
	var i := floori(x * 2.0)
	var j := floori(z * 2.0)
	var u := x * 2.0 - i
	var v := z * 2.0 - j
	var a: float = surface.get(Vector2i(i, j), -INF)
	var b: float = surface.get(Vector2i(i + 1, j), a)
	var c: float = surface.get(Vector2i(i, j + 1), a)
	var d: float = surface.get(Vector2i(i + 1, j + 1), b)
	if a == -INF or b == -INF or c == -INF or d == -INF:
		return maxf(maxf(a, b), maxf(c, d))
	return lerpf(lerpf(a, b, u), lerpf(c, d, u), v)


func pond_at(x: float, z: float) -> float:
	return Vector2((x - POND.x) / POND.z, (z - POND.y) / POND.w).length()


## Room taken by the platform, the house and the rails.
func built_at(x: float, z: float, more := 0.0) -> bool:
	return x > 3.6 - more and x < 10.0 + more and z > -9.8 - more and z < 8.8 + more


func stand(x: float, z: float, s: float, turn := INF, sink := 0.04) -> Transform3D:
	return Transform3D(Basis(Vector3.UP, rng.randf() * TAU if turn == INF else turn).scaled(Vector3.ONE * s), Vector3(x, height(x, z) - sink, z))


# ---------------------------------------------------------------- body

func body() -> void:
	hide = ShaderMaterial.new()
	hide.shader = load(DIR + "peau.gdshader")
	var f = world.flora
	var land: ShaderMaterial = world.materials.ground
	hide.set_shader_parameter("skin", land.get_shader_parameter("skin"))
	hide.set_shader_parameter("skin_n", land.get_shader_parameter("skin_n"))
	hide.set_shader_parameter("bark", f.tex("furrow"))
	hide.set_shader_parameter("bark_n", f.tex("furrow_n"))
	hide_head = hide.duplicate()
	hide_head.set_shader_parameter("head", 1.0)
	for part in [["corps", hide], ["tete", hide_head]]:
		var node := MeshInstance3D.new()
		node.mesh = book.get_meta(part[0])
		node.material_override = part[1]
		node.custom_aabb = AABB(Vector3(-24, -12, -86), Vector3(48, 74, 122))
		node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		nodes[Marche.TORSO].add_child(node)


func look() -> void:
	var at: Vector3 = book.get_meta("eye")
	var r: float = book.get_meta("eye_radius")
	var ball := SphereMesh.new()
	ball.radius = r
	ball.height = r * 2.0
	ball.radial_segments = 40
	ball.rings = 24
	for side in [-1.0, 1.0]:
		var m := ShaderMaterial.new()
		m.shader = load(DIR + "oeil.gdshader")
		m.set_shader_parameter("skin", world.flora.tex("furrow"))
		var node := MeshInstance3D.new()
		node.mesh = ball
		node.material_override = m
		var out := Vector3(0.93 * side, 0.06, -0.36).normalized()
		var x := Vector3.UP.cross(out).normalized()
		node.transform = Transform3D(Basis(x, out.cross(x), out), Vector3(at.x * side, at.y, at.z))
		node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		nodes[Marche.HEAD].add_child(node)
		eyes.append(m)


# ---------------------------------------------------------------- what grows on it

func woods() -> void:
	var far := []
	var specs: Dictionary = world.flora.TREES
	var stand_in: Dictionary = world.flora.STAND_IN
	for q in TREES:
		var name: String = q[0]
		if not name in world.flora.species:
			name = stand_in[name][0]
		var s: float = q[3] / specs[name].height
		var t := Transform3D(Basis(Vector3.UP, q[4] * TAU).scaled(Vector3.ONE * s), Vector3(q[1], height(q[1], q[2]) - 0.15, q[2]))
		for part in ["_wood", "_leaf"]:
			greffe.plant(name + part, [t], nodes[Marche.TORSO], 1000.0, 300.0)
		if world.flora.pictures and world.flora.pictures.trees.has(name):
			far.append([name, t])
	greffe.pictures(far, nodes[Marche.TORSO], Vector2(250.0, 290.0))
	# The little garden of the head: an apple tree in blossom behind the left ear.
	var head: Node3D = nodes[Marche.HEAD]
	var sown: Dictionary = book.get_meta("sown")
	var top: PackedVector3Array = sown.front.at
	var best := top[0]
	for p in top:
		if p.distance_to(Vector3(-1.4, 46.2, -48.6)) < best.distance_to(Vector3(-1.4, 46.2, -48.6)):
			best = p
	var crown := Transform3D(Basis(Vector3.UP, 1.0).scaled(Vector3.ONE * (4.6 / specs.apple.height)), best - Vector3.UP * 0.15)
	for part in ["_wood", "_leaf"]:
		greffe.plant("apple" + part, [crown], head, 1000.0, 300.0)
	if world.flora.pictures:
		greffe.pictures([["apple", crown]], head, Vector2(250.0, 290.0))


func meadow() -> void:
	var grass := []
	var sown := {}
	var put := func(kind: String, t: Transform3D) -> void:
		if not sown.has(kind):
			sown[kind] = []
		sown[kind].append(t)
	var patches := FastNoiseLite.new()
	patches.seed = 5
	patches.frequency = 0.075
	var x := -16.5
	while x < 16.5:
		var z := -27.0
		while z < 27.5:
			var p := Vector2(x + rng.randf_range(-0.3, 0.3), z + rng.randf_range(-0.3, 0.3))
			z += 0.40
			var y := height(p.x, p.y)
			if y < 30.5 or y > 60.0:
				continue
			var wet := pond_at(p.x, p.y)
			if wet < 1.0 or (built_at(p.x, p.y) and rng.randf() < 0.94):
				continue
			var shade := wood_at(p)
			var n := patches.get_noise_2d(p.x * 3.0, p.y * 3.0)
			grass.append(stand(p.x, p.y, rng.randf_range(0.75, 1.3) * (1.0 + 0.6 * n) * lerpf(1.0, 0.6, shade)))
			var pick := rng.randf()
			var hue := patches.get_noise_2d(p.x * 1.4 + 40.0, p.y * 1.4)
			if wet < 1.45:
				if pick < 0.10:
					put.call("iris%d" % rng.randi_range(0, count("iris") - 1), stand(p.x, p.y, rng.randf_range(0.8, 1.2)))
				elif pick < 0.15:
					put.call("meadowsweet%d" % rng.randi_range(0, count("meadowsweet") - 1), stand(p.x, p.y, rng.randf_range(0.8, 1.2)))
			elif shade > 0.35:
				if pick < 0.13:
					put.call("bluebell%d" % rng.randi_range(0, count("bluebell") - 1), stand(p.x, p.y, rng.randf_range(0.8, 1.25)))
				elif pick < 0.175:
					put.call("fern%d" % rng.randi_range(0, count("fern") - 1), stand(p.x, p.y, rng.randf_range(0.7, 1.2)))
				elif pick < 0.183:
					put.call("mushroom%d" % rng.randi_range(0, count("mushroom") - 1), stand(p.x, p.y, rng.randf_range(0.8, 1.3)))
			elif pick < 0.21:
				var kind := "daisy" if hue > 0.12 else ("poppy" if hue > -0.05 else ("cornflower" if hue > -0.2 else "clover"))
				put.call("%s%d" % [kind, rng.randi_range(0, count(kind) - 1)], stand(p.x, p.y, rng.randf_range(0.8, 1.25)))
			elif pick < 0.232:
				put.call(["lupin", "foxglove", "goldenrod"][rng.randi() % 3] + "0", stand(p.x, p.y, rng.randf_range(0.8, 1.15)))
		x += 0.40
	greffe.plant("roof_grass", grass, nodes[Marche.TORSO], 9.0, 120.0)
	for m in greffe.coats:                 # deeper and greener than on the roofs
		if m == world.flora.materials.roof_grass:
			greffe.coats[m].set_shader_parameter("stature", 0.62)
			greffe.coats[m].set_shader_parameter("dryness", 0.30)
	# Reeds and lilies of the pond.
	for i in 34:
		var a := rng.randf_range(0.2, 2.6) + PI * 0.5
		var r := rng.randf_range(0.82, 1.02)
		var p := Vector2(POND.x + cos(a) * POND.z * r, POND.y + sin(a) * POND.w * r)
		put.call("cattail%d" % rng.randi_range(0, count("cattail") - 1), stand(p.x, p.y, rng.randf_range(0.7, 1.05)))
	for i in 9:
		var p := Vector2(POND.x + rng.randf_range(-0.6, 0.6) * POND.z, POND.y + rng.randf_range(-0.65, 0.65) * POND.w)
		put.call("lily%d" % rng.randi_range(0, count("lily") - 1), Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.8, 1.1)), Vector3(p.x, POND_Y + 0.01, p.y)))
	# A handful of bushes along the edge, and what fell in the wood.
	for q in [[-10.2, -10.5, "elder", 1.0], [-10.6, 4.0, "laurel", 0.9], [10.0, -17.5, "elder", 1.1], [-5.6, 20.5, "willow", 1.0], [8.8, 21.0, "elder", 0.9], [2.0, 23.0, "laurel", 0.8], [-9.6, 21.4, "willow", 0.8]]:
		put.call(q[2], stand(q[0], q[1], q[3]))
	put.call("log0", stand(-4.6, -12.2, 0.55, 0.7))
	put.call("stump0", stand(4.4, -11.0, 0.7))
	for q in [[-1.2, -16.6, "rock3", 0.55], [-9.4, 7.0, "rock1", 0.5], [-1.0, 17.8, "rock4", 0.6], [3.4, 20.8, "stone2", 0.9], [-7.9, 3.6, "stone4", 0.8]]:
		put.call(q[2], stand(q[0], q[1], q[3], INF, 0.12))
	for kind: String in sown:
		greffe.plant(kind, sown[kind], nodes[Marche.TORSO], 1000.0)
	# The garden of the head, and brows of moss.
	var head := {"daisy0": [], "clover0": [], "roof_grass": [], "thrift0": []}
	var front: Dictionary = book.get_meta("sown").front
	for i in front.at.size():
		var p: Vector3 = front.at[i]
		head.roof_grass.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.5, 0.9)), p - Vector3.UP * 0.05))
		var pick := rng.randf()
		if pick < 0.55:
			head[["daisy0", "clover0", "thrift0"][rng.randi() % 3]].append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.9, 1.4)), p - Vector3.UP * 0.04))
	var brow: Dictionary = book.get_meta("sown").sourcil
	for i in brow.at.size():
		var n: Vector3 = (brow.n[i] + Vector3(0, 0.5, 0)).normalized()
		head.roof_grass.append(Transform3D(Basis(Quaternion(Vector3.UP, n)) * Basis(Vector3.UP, rng.randf() * TAU) * Basis.from_scale(Vector3.ONE * rng.randf_range(0.45, 0.8)), brow.at[i] - n * 0.05))
	for kind: String in head:
		greffe.plant(kind, head[kind], nodes[Marche.HEAD], 1000.0, 120.0)


func count(kind: String) -> int:
	return maxi(1, int(world.flora.under_count.get(kind, 1)))


## Share of shade under the trees of the back.
func wood_at(p: Vector2) -> float:
	var k := 0.0
	for q in TREES:
		k += (1.0 - smoothstep(1.0, 0.34 * float(q[3]), p.distance_to(Vector2(q[1], q[2])))) * (0.8 if q[3] > 8.0 else 0.3)
	return minf(k, 1.0)


## Ivy up the legs, over the flanks and along the neck, laid on the skin.
func ivy() -> void:
	var sown: Dictionary = book.get_meta("sown")
	var per_bone := {}
	for part in [["lierre", 1.35], ["cou", 1.2], ["nuque", 0.9]]:
		var q: Dictionary = sown[part[0]]
		for i in q.at.size():
			var n: Vector3 = q.n[i]
			var bone: int = q.bone[i]
			var x := Vector3.UP.cross(n)
			if x.length() < 0.25:
				x = Vector3.RIGHT.cross(n)
			x = x.normalized()
			var b := Basis(x, n.cross(x), n) * Basis(Vector3.BACK, rng.randf_range(-0.5, 0.5))
			var pick := rng.randf()
			var kind := "ivy_dense%d" % (rng.randi() % 2) if pick < 0.52 else ("ivy_loose%d" % (rng.randi() % 2) if pick < 0.82 else "ivy_clump")
			var key := [bone, kind]
			if not per_bone.has(key):
				per_bone[key] = []
			per_bone[key].append(Transform3D(b.scaled(Vector3.ONE * rng.randf_range(0.9, 1.35) * part[1]), q.at[i] + n * 0.05))
	for key in per_bone:
		greffe.plant(key[1], per_bone[key], nodes[key[0]], 1000.0, INF, false)


# ---------------------------------------------------------------- veils

## A strip of moss: nine rows, a little curved, one metre long and one metre wide.
func strip() -> ArrayMesh:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var g := PackedFloat32Array()
	var uv := PackedVector2Array()
	var index := PackedInt32Array()
	for r in 10:
		var t := r / 9.0
		for c in 3:
			var u := c - 1.0
			# It comes out of the turf, rolls over the edge, then falls.
			var root := pow(1.0 - smoothstep(0.0, 0.24, t), 1.6)
			v.append(Vector3(u * 0.5 * lerpf(1.0, 0.72, t), -t - 0.05 * root, 0.10 * (1.0 - u * u) * (1.0 - 0.5 * t) - 0.42 * root))
			n.append(Vector3(u * 0.6, 0.25, 1.0).normalized())
			g.append_array([1.0, 0.0, 0.0, 1.0])
			uv.append(Vector2(c * 0.5, t))
	for r in 9:
		for c in 2:
			var a := r * 3 + c
			index.append_array([a, a + 1, a + 3, a + 1, a + 4, a + 3])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = n
	arrays[Mesh.ARRAY_TANGENT] = g
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_INDEX] = index
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return m


func veil(at: Vector3, out: Vector3, wide: float, long: float) -> Transform3D:
	var flat := Vector3(out.x, 0, out.z)
	flat = flat.normalized() if flat.length() > 0.05 else Vector3.RIGHT.rotated(Vector3.UP, rng.randf() * TAU)
	return Transform3D(Basis(Vector3.UP, atan2(flat.x, flat.z) + rng.randf_range(-0.35, 0.35)) * Basis.from_scale(Vector3(wide, long, wide)), at)


func curtains() -> void:
	var m := ShaderMaterial.new()
	m.shader = load(DIR + "voile.gdshader")
	m.set_shader_parameter("atlas", world.texture("res://friches/tex/colosse/voile.webp"))
	var mesh := strip()
	mesh.surface_set_material(0, m)
	var sown: Dictionary = book.get_meta("sown")
	var per_bone := {}
	var hang := func(bone: int, t: Transform3D) -> void:
		if not per_bone.has(bone):
			per_bone[bone] = []
		per_bone[bone].append(t)
	var q: Dictionary = sown.bord
	var lengths := FastNoiseLite.new()        # the hem goes up and down by large folds
	lengths.seed = 9
	lengths.frequency = 0.09
	for i in q.at.size():
		var p: Vector3 = q.at[i]
		if p.z < -21.0 and absf(p.x) < 5.0:
			continue
		var fold := 0.5 + 0.9 * lengths.get_noise_3dv(p)
		for k in 2:
			if rng.randf() > 0.35 + fold * 0.8:
				continue
			var long := lerpf(2.5, 9.5, clampf(fold + rng.randf_range(-0.25, 0.25), 0.0, 1.0))
			if p.z > 21.0:              # the train behind
				long = rng.randf_range(9.0, 19.0)
			hang.call(Marche.TORSO, veil(p + Vector3(rng.randf_range(-0.6, 0.6), rng.randf_range(-0.2, 0.5), rng.randf_range(-0.6, 0.6)) + q.n[i] * 0.25, q.n[i], long * rng.randf_range(0.30, 0.44) + 0.5, long))
	q = sown.ventre
	for i in q.at.size():
		if rng.randf() < 0.5:
			var long := rng.randf_range(2.0, 7.5)
			hang.call(Marche.TORSO, veil(q.at[i] + Vector3.UP * 0.2, Vector3(rng.randf_range(-1, 1), 0, rng.randf_range(-1, 1)), long * 0.38 + 0.4, long))
	q = sown.gorge
	for i in q.at.size():
		var fold := 0.5 + 0.9 * lengths.get_noise_3dv(q.at[i])
		if rng.randf() < 0.35 + fold * 0.6:
			var long := lerpf(2.0, 8.5, clampf(fold + rng.randf_range(-0.2, 0.2), 0.0, 1.0))
			hang.call(q.bone[i], veil(q.at[i] + Vector3.UP * 0.25, Vector3(1.0 if q.at[i].x > 0.0 else -1.0, 0, rng.randf_range(-0.5, 0.5)), long * 0.36 + 0.4, long))
	q = sown.oreilles
	for i in q.at.size():
		if q.at[i].y < 45.5 and rng.randf() < 0.6:
			hang.call(q.bone[i], veil(q.at[i], q.n[i], rng.randf_range(0.8, 1.3), rng.randf_range(1.6, 3.8)))
	q = sown.nuque
	for i in q.at.size():
		if absf(q.n[i].y) < 0.75 and rng.randf() < 0.7:
			var long := rng.randf_range(2.0, 5.0)
			hang.call(q.bone[i], veil(q.at[i] + q.n[i] * 0.1, q.n[i], long * 0.36, long))
	# Roots and moss of the shoulders fall over the top of the legs.
	q = sown.lierre
	for i in q.at.size():
		var p: Vector3 = q.at[i]
		if p.y > 21.0 and rng.randf() < 0.35:
			var long := rng.randf_range(3.0, 9.0)
			hang.call(q.bone[i], veil(p + q.n[i] * 0.2, q.n[i], long * 0.36, long))
	for bone: int in per_bone:
		var node: MultiMeshInstance3D = greffe.crowd(mesh, per_bone[bone], nodes[bone])
		node.multimesh.mesh = mesh
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if bone == Marche.TORSO else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.extra_cull_margin = 8.0
		veils.append([node, bone])
	# Real ivy between the moss, for those who look closely.
	var vines := [[], [], []]
	q = sown.bord
	for i in q.at.size():
		if rng.randf() < 0.8 and not (q.at[i].z < -21.0 and absf(q.at[i].x) < 5.0):
			var out: Vector3 = q.n[i]
			var k := rng.randi() % 3
			vines[k].append(Transform3D(Basis(Vector3.UP, atan2(out.x, out.z)).scaled(Vector3.ONE * rng.randf_range(0.9, 1.6)), q.at[i] + out * 0.3 + Vector3.UP * 0.5))
	for k in 3:
		greffe.plant("ivy_strand%d" % k, vines[k], nodes[Marche.TORSO], 1000.0, INF, false)
	# Ferns, periwinkle and flowers lean over the edge, where the moss comes out of the turf.
	var hem := {}
	for i in q.at.size():
		var at: Vector3 = q.at[i]
		if at.z < -22.0 and absf(at.x) < 5.0:
			continue
		for n in 2:
			var pick := rng.randf()
			var kind := "fern" if pick < 0.42 else ("periwinkle" if pick < 0.62 else ("daisy" if pick < 0.74 else ("foxglove" if pick < 0.80 else ("clover" if pick < 0.90 else "heather"))))
			kind += "0" if kind == "foxglove" else str(rng.randi_range(0, count(kind) - 1))
			var out: Vector3 = q.n[i]
			var p := at - Vector3(out.x, 0, out.z) * rng.randf_range(0.0, 1.5) + Vector3(rng.randf_range(-0.8, 0.8), 0, rng.randf_range(-0.8, 0.8))
			var y := height(p.x, p.z)
			if y < 29.0 or built_at(p.x, p.z):
				continue
			var up := (Vector3.UP + out * Vector3(1, 0, 1) * rng.randf_range(0.2, 0.8)).normalized()
			var b := Basis(Quaternion(Vector3.UP, up)) * Basis(Vector3.UP, rng.randf() * TAU)
			if not hem.has(kind):
				hem[kind] = []
			hem[kind].append(Transform3D(b.scaled(Vector3.ONE * rng.randf_range(0.9, 1.6)), Vector3(p.x, y - 0.06, p.z)))
	for kind in hem:
		greffe.plant(kind, hem[kind], nodes[Marche.TORSO], 1000.0, 130.0, false)


## Crooked roots that lean out over the rim, seven a side: the hook takes at their end.
func roots() -> void:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side in [-1.0, 1.0]:
		for z in [-19.0, -12.5, -6.0, 0.5, 7.0, 14.0, 21.0]:
			var edge := 16.0                   # the widest place, seen from above
			while edge > 6.0 and height(edge * side, z) < 24.0:
				edge -= 0.25
			var inner := edge
			while inner > 4.0 and height(inner * side, z) < 34.6:
				inner -= 0.25
			var from := Vector3((inner - 0.9) * side, height((inner - 0.9) * side, z) - 0.7, z + rng.randf_range(-0.8, 0.8))
			var tip := Vector3((edge + rng.randf_range(1.2, 1.9)) * side, height(inner * side, z) + rng.randf_range(1.5, 2.3), z)
			perches.append(tip + Vector3(0.1 * side, 0.12, 0))
			var bend := Vector3(rng.randf_range(-0.4, 0.4), rng.randf_range(0.9, 1.6), rng.randf_range(-0.9, 0.9))
			root(tool, from, from.lerp(tip, 0.45) + bend, tip, 0.30, 0.075)
			# A curl at the end, two rootlets on the way.
			root(tool, tip, tip + Vector3(0.45 * side, 0.30, 0.1), tip + Vector3(0.30 * side, 0.75, 0.25), 0.075, 0.02)
			for k in 2:
				var at := from.lerp(tip, 0.45 + 0.25 * k) + bend * (0.45 - 0.2 * k)
				root(tool, at, at + Vector3(0.5 * side, -0.1, rng.randf_range(-0.7, 0.7)), at + Vector3(0.6 * side, -rng.randf_range(0.9, 1.8), rng.randf_range(-0.7, 0.7)), 0.06, 0.012)
	tool.generate_tangents()
	var node := MeshInstance3D.new()
	node.mesh = tool.commit()
	var m := StandardMaterial3D.new()
	m.albedo_texture = world.flora.tex("furrow")
	m.normal_enabled = true
	m.normal_texture = world.flora.tex("furrow_n")
	m.albedo_color = Color(0.78, 0.70, 0.58)
	m.roughness = 0.9
	node.material_override = m
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	node.visibility_range_end = 420.0
	nodes[Marche.TORSO].add_child(node)
	var tufts := []
	for p in perches:
		for k in 3:
			tufts.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * rng.randf_range(0.5, 0.9)), (p as Vector3) + Vector3(-signf(p.x) * (0.4 + 0.7 * k), 0.05 + 0.18 * k, 0)))
	greffe.plant("ivy_strand0", tufts, nodes[Marche.TORSO], 1000.0, INF, false)


var perches: Array = []


## A bent root, from thick to thin.
func root(tool: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, thick: float, thin: float) -> void:
	var rows := 9
	var turns := 8
	var start := tool_count
	var x := (b - a).cross(Vector3.UP).normalized()
	for i in rows:
		var t := i / float(rows - 1)
		var p := a.lerp(b, t).lerp(b.lerp(c, t), t)
		var d := (b - a).lerp(c - b, t).normalized()
		x = (x - d * x.dot(d)).normalized()
		var y := d.cross(x)
		var r := lerpf(thick, thin, pow(t, 0.8)) * (1.0 + 0.14 * sin(t * 17.0 + a.z))
		for k in turns + 1:
			var w := TAU * k / turns
			var n := x * cos(w) + y * sin(w)
			tool.set_normal(n)
			tool.set_uv(Vector2(k / float(turns), t * a.distance_to(c) * 0.7))
			tool.add_vertex(p + n * r)
			tool_count += 1
	for i in rows - 1:
		for k in turns:
			var q := start + i * (turns + 1) + k
			for v in [q, q + turns + 1, q + 1, q + 1, q + turns + 1, q + turns + 2]:
				tool.add_index(v)


var tool_count := 0


# ---------------------------------------------------------------- water

func water() -> void:
	pond = ShaderMaterial.new()
	pond.shader = load(DIR + "mare.gdshader")
	var w: ShaderMaterial = world.materials.water
	pond.set_shader_parameter("glass", w.get_shader_parameter("glass"))
	pond.set_shader_parameter("glass_size", w.get_shader_parameter("glass_size"))
	var v := PackedVector3Array([Vector3(POND.x, POND_Y, POND.y)])
	var uv := PackedVector2Array([Vector2.ZERO])
	var index := PackedInt32Array()
	for ring in 3:
		for k in 40:
			var a := k * TAU / 40.0
			var r: float = [0.5, 0.95, 1.32][ring]
			v.append(Vector3(POND.x + cos(a) * POND.z * r, POND_Y, POND.y + sin(a) * POND.w * r))
			uv.append(Vector2(r, 0))
	for k in 40:
		var n := (k + 1) % 40
		index.append_array([0, 1 + k, 1 + n])
		for ring in 2:
			var a := 1 + ring * 40
			index.append_array([a + k, a + 40 + k, a + n, a + n, a + 40 + k, a + 40 + n])
	# The brook to the edge.
	var from := v.size()
	for k in 9:
		var x := lerpf(-7.6, -13.3, k / 8.0)
		var mid := SPILL.y + 0.3 * sin(x * 0.9)
		var y := maxf(minf(POND_Y - 0.03 - 0.055 * maxf(-8.0 - x, 0.0), 99.0), height(x, mid) + 0.05) if x > -12.4 else 0.0
		if x <= -12.4:
			y = v[v.size() - 2].y - 0.35
		for side in [-0.75, 0.75]:
			v.append(Vector3(x, y, mid + side))
			uv.append(Vector2(0.4, 1.0))
		if k > 0:
			var a := from + (k - 1) * 2
			index.append_array([a, a + 2, a + 1, a + 1, a + 2, a + 3])
	add_mesh(v, uv, index, pond, nodes[Marche.TORSO])
	cascade(v[v.size() - 2].lerp(v[v.size() - 1], 0.5))


func add_mesh(v: PackedVector3Array, uv: PackedVector2Array, index: PackedInt32Array, m: Material, under: Node3D, colors := PackedColorArray()) -> MeshInstance3D:
	var n := PackedVector3Array()
	n.resize(v.size())
	n.fill(Vector3.UP)
	var g := PackedFloat32Array()
	for i in v.size():
		g.append_array([1.0, 0.0, 0.0, 1.0])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = n
	arrays[Mesh.ARRAY_TANGENT] = g
	arrays[Mesh.ARRAY_TEX_UV] = uv
	if colors.size() == v.size():
		arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = m
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	under.add_child(node)
	return node


## The overflow leaves the left flank and falls thirty metres, fraying into rain.
func cascade(lip: Vector3) -> void:
	fall = ShaderMaterial.new()
	fall.shader = load(DIR + "cascade.gdshader")
	if world.materials.has("ruin"):
		fall.set_shader_parameter("weather", world.materials.ruin.get_shader_parameter("weather"))
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var colors := PackedColorArray()
	var index := PackedInt32Array()
	var rows_ := 26
	for sheet in 2:
		var from := v.size()
		for k in rows_:
			var t := k / float(rows_ - 1) * 2.75
			var y := lip.y + 0.05 - 4.9 * t * t
			var out := lip.x - 0.9 * t - 0.25 * sheet * t
			var wide := (0.62 + 0.50 * t) * (1.0 if sheet == 0 else 0.7)
			for side in 3:
				var u := side - 1.0
				v.append(Vector3(out - 0.28 * (1.0 - u * u) * (1.0 + t * 0.4), y, lip.z + u * wide + sheet * 0.35))
				uv.append(Vector2((u * 0.5 + 0.5) * wide * 2.0 + sheet * 1.7, t * 6.0))
				colors.append(Color(u * 0.5 + 0.5, sheet, clampf(t / 2.75, 0.0, 1.0)))
			if k > 0:
				for side in 2:
					var a := from + (k - 1) * 3 + side
					index.append_array([a, a + 3, a + 1, a + 1, a + 3, a + 4])
	var node := add_mesh(v, uv, index, fall, nodes[Marche.TORSO], colors)
	node.extra_cull_margin = 6.0


# ---------------------------------------------------------------- the halt of Haut-Val

const FRAME := Transform3D(Basis(Vector3(0, 0, -1), Vector3(0, 1, 0), Vector3(1, 0, 0)), Vector3(0, 36.6, -0.5))

func station() -> void:
	var skins = preload("res://friches/sites/works/skins.gd").of(world)
	halt = Node3D.new()
	halt.transform = FRAME
	nodes[Marche.TORSO].add_child(halt)
	var m: Resource = load("res://friches/models/colosse/haut_val.res")
	model(m, halt, skins)
	for k: String in m.get_meta("spots"):
		spots[k] = FRAME * (m.get_meta("spots")[k] as Vector3)
	for faces: PackedVector3Array in m.get_meta("solids"):
		var moved := PackedVector3Array()
		for p in faces:
			moved.append(FRAME * p)
		solids.append(moved)
	bell = Node3D.new()
	bell.transform = Transform3D(FRAME.basis, spots.bell)
	nodes[Marche.TORSO].add_child(bell)
	model(load("res://friches/models/colosse/haut_val_cloche.res"), bell, skins)
	clapper = Node3D.new()
	bell.add_child(clapper)
	model(load("res://friches/models/colosse/haut_val_battant.res"), clapper, skins)
	# What the halt lets grow.
	var sown := {"roof_grass": []}
	for t in m.get_meta("tufts"):
		sown.roof_grass.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * float(t.s)), t.p))
	for t in m.get_meta("blooms"):
		var kind: String = "%s%d" % [t.k, rng.randi_range(0, count(t.k) - 1)]
		if not sown.has(kind):
			sown[kind] = []
		sown[kind].append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * float(t.s)), t.p))
	for q in m.get_meta("strands"):
		var kind := "ivy_strand%d" % rng.randi_range(0, 2)
		if not sown.has(kind):
			sown[kind] = []
		sown[kind].append(Transform3D(Basis(Vector3.UP, atan2(q.n.x, q.n.z)).scaled(Vector3.ONE * 0.6), q.p))
	for q in m.get_meta("climb"):
		for i in int(q.hw * q.hh * 9.0):
			var kind := "ivy_dense%d" % (rng.randi() % 2)
			if not sown.has(kind):
				sown[kind] = []
			var n: Vector3 = q.n
			var up := n.cross(q.s)
			sown[kind].append(Transform3D(Basis(q.s, Vector3.UP, n) * Basis(Vector3.BACK, rng.randf_range(-0.5, 0.5)).scaled(Vector3.ONE * rng.randf_range(0.5, 0.8)), q.c + q.s * rng.randf_range(-q.hw, q.hw) + up * rng.randf_range(-q.hh, q.hh)))
	for kind: String in sown:
		greffe.plant(kind, sown[kind], halt, 1000.0, 70.0 if kind == "roof_grass" else INF)
	clockwork()
	# Lamps: three to see by, and the two signals that cross the valley at night.
	for q in [["hall", 5.5, 1.5], ["lamp_a", 7.0, 1.7], ["lamp_b", 7.0, 1.7]]:
		var light := OmniLight3D.new()
		light.light_color = Color(1.0, 0.70, 0.38)
		light.omni_range = q[1]
		light.omni_attenuation = 1.2
		light.set_meta("power", q[2])
		light.shadow_enabled = false
		light.distance_fade_enabled = true
		light.distance_fade_begin = 120.0
		light.distance_fade_length = 30.0
		light.position = spots[q[0]]
		light.visible = false
		nodes[Marche.TORSO].add_child(light)
		lamps.append(light)
	var glow = load("res://friches/sites/works/place.gd").new()
	var globes: MultiMeshInstance3D = glow.bulbs([[spots.hall, 0.055, Color(1.0, 0.72, 0.40)], [spots.lamp_a, 0.075, Color(1.0, 0.74, 0.42)], [spots.lamp_b, 0.075, Color(1.0, 0.74, 0.42)],
		[spots.signal + Vector3(0, 0, -0.08), 0.085, Color(0.35, 1.0, 0.62)], [spots.stop_lamp, 0.075, Color(1.0, 0.20, 0.10)]], nodes[Marche.TORSO], 0.10)
	bulbs = globes.material_override
	bulbs.set_shader_parameter("lit", 0.0)


func model(m: Resource, under: Node3D, skins) -> void:
	for c in m.get_meta("cells"):
		var node := MeshInstance3D.new()
		node.mesh = c.mesh
		for s in c.mesh.get_surface_count():
			node.set_surface_override_material(s, greffe.moving(skins.material(c.mesh.surface_get_name(s)), Greffe.STILL))
		node.set_instance_shader_parameter("paint", Color(0.62, 0.60, 0.54))
		node.set_instance_shader_parameter("mossy", 0.75)
		node.set_instance_shader_parameter("rusty", 0.45)
		node.set_instance_shader_parameter("seed", 2.4)
		node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
		node.visibility_range_end = c.reach if c.reach > 0.0 else 700.0
		under.add_child(node)


## The clock is right: somebody winds it.
func clockwork() -> void:
	var ink := StandardMaterial3D.new()
	ink.albedo_color = Color(0.03, 0.03, 0.035)
	ink.roughness = 0.5
	for side in ["a", "b"]:
		var n := FRAME.basis * Vector3(1.0 if side == "a" else -1.0, 0, 0)
		var face := Transform3D(Basis(Vector3.UP.cross(n), Vector3.UP, n), spots["clock_" + side])
		var pair := []
		for q in [Vector3(0.026, 0.10, 0.007), Vector3(0.015, 0.165, 0.007)]:
			var box := BoxMesh.new()
			box.size = q
			var arm := Node3D.new()
			arm.transform = face
			nodes[Marche.TORSO].add_child(arm)
			var node := MeshInstance3D.new()
			node.mesh = box
			node.material_override = ink
			node.position = Vector3(0, q.y * 0.42, 0.005 * pair.size())
			node.visibility_range_end = 60.0
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			arm.add_child(node)
			pair.append(arm)
		hands.append([face, pair])


func tell_time(h: float) -> void:
	for c in hands:
		for i in 2:
			var a := (fposmod(h, 12.0) / 12.0 if i == 0 else fposmod(h, 1.0)) * TAU
			c[1][i].transform = c[0] * Transform3D(Basis(Vector3.BACK, -a), Vector3.ZERO)


func fireflies() -> void:
	sparks = ShaderMaterial.new()
	sparks.shader = load(DIR + "lueurs.gdshader")
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	quad.material = sparks
	var list := []
	while list.size() < 150:
		var p := Vector2(rng.randf_range(-12, 11), rng.randf_range(-25, 25))
		var y := height(p.x, p.y)
		if y > 33.0:
			list.append(Transform3D(Basis(), Vector3(p.x, y + rng.randf_range(0.5, 3.5), p.y)))
	# Those of the meadow come up to it when it sleeps: round the legs, and round the head.
	for i in 170:
		list.append(Transform3D(Basis(), Vector3(rng.randf_range(4.0, 23.0) * (1.0 if i % 2 else -1.0), rng.randf_range(1.0, 5.0) + 14.0 * pow(rng.randf(), 3.0), rng.randf_range(-46.0, 36.0))))
	for i in 60:
		var a := rng.randf() * TAU
		list.append(Transform3D(Basis(), Vector3(sin(a) * rng.randf_range(5.0, 11.0), rng.randf_range(35.0, 49.0), -53.0 + cos(a) * rng.randf_range(6.0, 13.0))))
	var node: MultiMeshInstance3D = greffe.crowd(quad, list, nodes[Marche.TORSO])
	for i in range(150, list.size()):
		node.multimesh.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), rng.randf_range(0.45, 1.0)))
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.extra_cull_margin = 4.0


# ---------------------------------------------------------------- what is too small to show

## A thousand small pieces ride on the bones. Those out of reach are put to sleep: moving them would cost
## more than drawing the whole animal.
func sort_pieces() -> void:
	var todo: Array = []
	for n in nodes:
		todo.append_array(n.get_children())
	while not todo.is_empty():
		var n = todo.pop_back()
		if n is GeometryInstance3D and n.visibility_range_end > 0.0:
			var at: Vector3 = n.get_aabb().get_center()
			var up: Node3D = n
			while up != self:
				at = up.transform * at
				up = up.get_parent()
			fine.append([n, n.visibility_range_end + at.distance_to(MIDDLE) + 25.0])
		todo.append_array(n.get_children())


func wake_pieces(from: float) -> void:
	var many := fine.size() if absf(from - seen_from) > 10.0 else mini(80, fine.size())
	seen_from = from
	for i in many:
		fine_at = (fine_at + 1) % fine.size()
		var q: Array = fine[fine_at]
		var on: bool = from < q[1]
		if q[0].visible != on:
			q[0].visible = on


# ---------------------------------------------------------------- every frame

## bones: transforms from the resting body to the world. mood: see marche.gd, plus gaze, shut, wide.
func place(bones: Array[Transform3D], mood: Dictionary, delta: float) -> void:
	var cam := get_viewport().get_camera_3d() if is_inside_tree() else null
	if cam:
		wake_pieces(cam.global_position.distance_to(bones[0] * MIDDLE))
	var back := bones[0].affine_inverse()
	for i in Marche.BONES:
		var t := bones[i]
		nodes[i].global_transform = t
		var b := back * t
		rows[i * 3] = Vector4(b.basis.x.x, b.basis.y.x, b.basis.z.x, b.origin.x)
		rows[i * 3 + 1] = Vector4(b.basis.x.y, b.basis.y.y, b.basis.z.y, b.origin.y)
		rows[i * 3 + 2] = Vector4(b.basis.x.z, b.basis.y.z, b.basis.z.z, b.origin.z)
	hide.set_shader_parameter("bones", rows)
	hide_head.set_shader_parameter("bones", rows)
	for k in 2:
		eyes[k].set_shader_parameter("shut", mood.get("shut", 0.0))
		var g: Vector2 = mood.get("gaze", Vector2.ZERO)
		# Each eye looks out of its own side; to look at somebody they both turn as far as they can.
		var at: Vector2 = mood.get("eye", Vector2.ZERO)
		var out := 1.20 if k == 0 else -1.20
		var follow := Vector2(clampf(angle_difference(out, at.x), -0.62, 0.62), clampf(at.y, -0.45, 0.40))
		eyes[k].set_shader_parameter("gaze", g.lerp(follow, float(mood.get("follow", 0.0))))
		eyes[k].set_shader_parameter("wide", mood.get("wide", 0.5))
	drag(bones, delta)
	var dark: float = world.light.night
	var lit := smoothstep(0.25, 0.55, dark)
	if bulbs:
		bulbs.set_shader_parameter("lit", maxf(lit, 0.15))
		for l in lamps:
			l.visible = lit > 0.02
			l.light_energy = lit * float(l.get_meta("power"))
		sparks.set_shader_parameter("crowd", lerpf(0.4, 1.0, float(mood.get("sleep", 0.0))))
		tell_time(world.light.hour)
	pond.set_shader_parameter("glass_view", world.materials.water.get_shader_parameter("glass_view"))


## Veils stay behind what carries them, then catch up.
func drag(bones: Array[Transform3D], delta: float) -> void:
	if delta <= 0.0:
		return
	var pivots: PackedVector3Array = book.get_meta("pivots")
	for q in veils:
		var bone: int = q[1]
		var at := bones[bone] * (pivots[bone] + Vector3.DOWN * 3.0)
		var s: Array = trail[bone]
		if s[2]:
			var v: Vector3 = (at - s[0]) / delta
			if v.length() > 40.0:
				v = Vector3.ZERO
			s[1] = s[1].lerp(v, 1.0 - exp(-delta * 1.6))
		s[0] = at
		s[2] = true
		q[0].set_instance_shader_parameter("pull", (-s[1] * 0.55).limit_length(4.5))
