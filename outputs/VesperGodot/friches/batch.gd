extends RefCounted
## Collects instances per mesh/material and flushes them into MultiMeshInstance3D nodes.
## Large groups can be split into square chunks so the renderer culls them.

var groups := {}


func define(key: String, mesh: Mesh, material: Material, options := {}) -> void:
	groups[key] = {
		"mesh": mesh,
		"material": material,
		"xforms": [],
		"custom": PackedColorArray(),
		"use_custom": options.get("custom", false),
		"shadow": options.get("shadow", true),
		"range": options.get("range", 0.0),
		"chunk": options.get("chunk", 0.0),
		"layers": options.get("layers", 1),
	}


func add(key: String, xform: Transform3D, custom := Color(0, 0, 0, 0)) -> void:
	var g: Dictionary = groups[key]
	g.xforms.append(xform)
	if g.use_custom:
		g.custom.append(custom)


func count(key: String) -> int:
	return groups[key].xforms.size()


func flush(parent: Node3D) -> void:
	for key in groups:
		var g: Dictionary = groups[key]
		if g.xforms.is_empty():
			continue
		if g.chunk > 0.0:
			var buckets := {}
			for i in g.xforms.size():
				var o: Vector3 = g.xforms[i].origin
				var cell := Vector2i(floori(o.x / g.chunk), floori(o.z / g.chunk))
				if not buckets.has(cell):
					buckets[cell] = []
				buckets[cell].append(i)
			for cell in buckets:
				_emit(parent, g, buckets[cell], key)
		else:
			_emit(parent, g, range(g.xforms.size()), key)
		g.xforms.clear()
		g.custom.clear()


func _emit(parent: Node3D, g: Dictionary, indices: Array, key: String) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = g.use_custom
	mm.mesh = g.mesh
	mm.instance_count = indices.size()
	var buffer := PackedFloat32Array()
	var stride := 16 if g.use_custom else 12
	buffer.resize(indices.size() * stride)
	var w := 0
	for i in indices:
		var t: Transform3D = g.xforms[i]
		var b := t.basis
		buffer[w] = b.x.x
		buffer[w + 1] = b.y.x
		buffer[w + 2] = b.z.x
		buffer[w + 3] = t.origin.x
		buffer[w + 4] = b.x.y
		buffer[w + 5] = b.y.y
		buffer[w + 6] = b.z.y
		buffer[w + 7] = t.origin.y
		buffer[w + 8] = b.x.z
		buffer[w + 9] = b.y.z
		buffer[w + 10] = b.z.z
		buffer[w + 11] = t.origin.z
		if g.use_custom:
			var c: Color = g.custom[i]
			buffer[w + 12] = c.r
			buffer[w + 13] = c.g
			buffer[w + 14] = c.b
			buffer[w + 15] = c.a
		w += stride
	mm.buffer = buffer
	var node := MultiMeshInstance3D.new()
	node.name = key
	node.multimesh = mm
	node.material_override = g.material
	node.layers = g.layers
	if not g.shadow:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if g.range > 0.0:
		node.visibility_range_end = g.range
		node.visibility_range_end_margin = g.range * 0.15
		node.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	parent.add_child(node)
