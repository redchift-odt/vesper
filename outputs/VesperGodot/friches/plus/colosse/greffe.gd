extends RefCounted
## Grafts what the game already has (trees, grass, ivy, steel, painted wood) onto something that moves.
## The shaders of the valley draw their chance from the place of each plant: on a walking back every leaf
## would twitch. Here the same shaders are read again with that chance taken from INSTANCE_CUSTOM instead,
## so any change made to the originals reaches the colossus too.

const CHANCE := {
	"hash13(floor(origin * 3.0) + 0.5)": "INSTANCE_CUSTOM.x",
	"hash22(origin.xz * 7.31 + origin.y * 0.37 * float(!field))": "INSTANCE_CUSTOM.xy",
	"hash12(tuft * 3.7 + 1.3)": "INSTANCE_CUSTOM.z",
	"hash12(tuft * 5.1 + 8.7)": "INSTANCE_CUSTOM.w",
	"vnoise(tuft * 0.7 + ground)": "INSTANCE_CUSTOM.y",
}
## Stained and rusted by the place where the thing stood: by the thing itself here.
const STILL := {"wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;": "wp = VERTEX;"}

var flora
var shaders := {}
var coats := {}
var rng := RandomNumberGenerator.new()


func _init(owner) -> void:
	flora = owner
	rng.seed = 4812


static func whole(code: String, seen := {}) -> String:
	var out := PackedStringArray()
	for line in code.split("\n"):
		if line.begins_with("#include"):
			var path := line.get_slice("\"", 1)
			if not seen.has(path):
				seen[path] = true
				out.append(whole(load(path).code, seen))
		else:
			out.append(line)
	return "\n".join(out)


func moving(m: Material, words := CHANCE) -> Material:
	if not m is ShaderMaterial:
		return m
	if coats.has(m):
		return coats[m]
	var key := [m.shader, words]
	if not shaders.has(key):
		var code := whole(m.shader.code)
		for w: String in words:
			code = code.replace(w, words[w])
		var s := Shader.new()
		s.code = code
		shaders[key] = s
	var c: ShaderMaterial = m.duplicate()
	c.shader = shaders[key]
	coats[m] = c
	return c


## Plants of one kind (flora.kinds) under a node. list: Transform3D in the coordinates of that node.
## reach: longest distance at which they are drawn; cell: size of the pieces the renderer can leave out.
func plant(kind: String, list: Array, under: Node3D, cell := 1000.0, reach := INF, shadow := true) -> void:
	if list.is_empty() or not flora.kinds.has(kind):
		return
	var cells := {}
	for t: Transform3D in list:
		var c := Vector3i((t.origin / cell).floor())
		if not cells.has(c):
			cells[c] = []
		cells[c].append(t)
	for l: Dictionary in flora.kinds[kind].lods:
		if l.from.x > reach:
			continue
		for c in cells:
			var node := crowd(l.mesh, cells[c], under)
			for s in l.mesh.get_surface_count():
				node.multimesh.mesh.surface_set_material(s, moving(l.mesh.surface_get_material(s)))
			node.cast_shadow = l.shadow if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			var pad: float = node.multimesh.get_aabb().size.length() * 0.5 + 1.0
			node.visibility_range_begin = maxf(0.0, l.from.x - pad)
			node.visibility_range_end = minf(l.to.y, reach) + pad


## A MultiMesh with four chances per plant.
func crowd(mesh: Mesh, list: Array, under: Node3D) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh.duplicate()
	mm.instance_count = list.size()
	for i in list.size():
		mm.set_instance_transform(i, list[i])
		mm.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), rng.randf()))
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	under.add_child(node)
	return node


## The pictures of trees seen from afar (impostor_bake.gd). list: [name, Transform3D].
func pictures(list: Array, under: Node3D, from: Vector2) -> void:
	if flora.pictures == null:
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = flora.pictures.mesh
	mm.instance_count = list.size()
	for i in list.size():
		mm.set_instance_transform(i, list[i][1])
		mm.set_instance_custom_data(i, Color(flora.pictures.trees[list[i][0]].layer, rng.randf(), from.x, from.y))
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.material_override = flora.pictures.material
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visibility_range_begin = maxf(0.0, from.x - 40.0)
	under.add_child(node)
