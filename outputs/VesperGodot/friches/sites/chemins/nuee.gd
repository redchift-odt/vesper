extends RefCounted
## A flock hidden in a roof and a tree: fly() and it leaves, turns over the place, comes home. One draw.

const SHADER := preload("res://friches/sites/chemins/nuee.gdshader")

static var shape: ArrayMesh
var skin := ShaderMaterial.new()
var node := MultiMeshInstance3D.new()
var age := -1.0
var last := 26.0


## perches: where they come from. look: values of the shader (reach, size, back, belly, beat).
func _init(host: Node3D, perches: Array, middle: Vector3, count: int, seconds: float, look := {}) -> void:
	last = seconds
	skin.shader = SHADER
	skin.set_shader_parameter("last", last)
	skin.set_shader_parameter("middle", middle)
	for k in look:
		skin.set_shader_parameter(k, look[k])
	var dice := RandomNumberGenerator.new()
	dice.seed = count
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = bird()
	mm.instance_count = count
	for i in count:
		var p: Vector3 = perches[i % perches.size()]
		mm.set_instance_transform(i, Transform3D(Basis(), p + Vector3(dice.randf_range(-1.1, 1.1), dice.randf_range(0.0, 0.5), dice.randf_range(-1.1, 1.1))))
		mm.set_instance_custom_data(i, Color(dice.randf(), dice.randf(), dice.randf(), dice.randf()))
	node.multimesh = mm
	node.material_override = skin
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.custom_aabb = AABB(middle - Vector3(40, 12, 40), Vector3(80, 44, 80))
	node.visible = false
	host.add_child(node)


## They leave. Called again while they fly: the round only gets longer.
func fly() -> void:
	if age < 0.0:
		age = 0.0
	elif age > last * 0.35:
		return
	node.visible = true


func update(delta: float) -> void:
	if age < 0.0:
		return
	age += delta
	if age > last + 1.0:
		age = -1.0
		node.visible = false
	skin.set_shader_parameter("age", age)


## Thirteen centimetres of swallow: a spindle, a forked tail, two wings of two panels. Nose towards -z.
static func bird() -> ArrayMesh:
	if shape:
		return shape
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var tri := func(points: Array, wing: Array, belly: float) -> void:
		for i in 3:
			st.set_color(Color(wing[i], belly, 0.0))
			st.set_normal(Vector3.UP)
			st.add_vertex(points[i])
	var nose := Vector3(0, 0.0, -0.085)
	var tail := Vector3(0, 0.004, 0.07)
	var ring := [Vector3(0.018, 0, -0.02), Vector3(0, 0.017, -0.02), Vector3(-0.018, 0, -0.02), Vector3(0, -0.020, -0.02)]
	for i in 4:
		tri.call([nose, ring[i], ring[(i + 1) % 4]], [0, 0, 0], 1.0)
		tri.call([tail, ring[(i + 1) % 4], ring[i]], [0, 0, 0], 1.0)
	for s in [-1.0, 1.0]:
		tri.call([Vector3(0, 0.002, 0.05), Vector3(s * 0.006, 0.002, 0.06), Vector3(s * 0.034, 0.002, 0.145)], [0, 0, 0], 0.4)
		var a := Vector3(s * 0.010, 0.006, -0.045)
		var b := Vector3(s * 0.010, 0.006, 0.022)
		var c := Vector3(s * 0.085, 0.006, -0.058)
		var d := Vector3(s * 0.090, 0.006, 0.008)
		tri.call([a, c, b], [0.0, 0.45, 0.0], 0.8)
		tri.call([c, d, b], [0.45, 0.45, 0.0], 0.8)
		tri.call([c, Vector3(s * 0.205, 0.006, 0.030), d], [0.45, 1.0, 0.45], 0.7)
	shape = st.commit()
	return shape
