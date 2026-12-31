extends RefCounted
## Plants of the works, laid through flora.gd but handed to the renderer our own way. These places are full
## of vines hung one above the other, so what is close is cut in small cubes of space and what is far in
## large ones; vines throw the shadow of their light picture, and the scanned leaves stop at a dozen metres.

const OURS := {"ivy_dense0": "works_dense0", "ivy_dense1": "works_dense1", "ivy_loose0": "works_loose0", "ivy_loose1": "works_loose1", "ivy_clump": "works_clump",
	"ivy_strand0": "works_strand0", "ivy_strand1": "works_strand1", "ivy_strand2": "works_strand2", "roof_grass": "works_grass"}
const LEAVES := Vector2(8, 12)
const VINES := Vector2(10, 14)

var flora
var sown := {}                    # kind -> Array of Transform3D, waiting for emit()


func _init(owner) -> void:
	flora = owner
	if flora.kinds.has("works_grass"):
		return
	for key: String in OURS:
		var lods: Array = flora.kinds[key].lods
		var near := {"mesh": lods[0].mesh, "materials": skins(lods[0].mesh)}
		var far := {"mesh": lods[1].mesh, "materials": skins(lods[1].mesh)}
		if key == "roof_grass":
			near.to = Vector2(14, 22)
			far = {"mesh": flora.cover.blades(6, 0.36, Vector2(0.03, 0.055), 2, [14.0, 22.0, 75.0, 100.0], 62), "materials": near.materials, "from": Vector2(12, 18), "to": Vector2(75, 105)}
		elif key.begins_with("ivy_strand"):
			near.to = VINES
			far.from = VINES
			far.to = Vector2(230, 270)
			far.shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		else:
			near.to = LEAVES
			far.to = Vector2(300, 340)
		flora.kind(OURS[key], [near, far], 24.0)


static func skins(mesh: Mesh) -> Array:
	var out := []
	for s in mesh.get_surface_count():
		out.append(mesh.surface_get_material(s))
	return out


## Collects what has just been planted. flora.gd keeps one list for everybody: never wait before this.
func take() -> void:
	for key in flora.kinds:
		var k: Dictionary = flora.kinds[key]
		if k.xforms.is_empty():
			continue
		var name: String = OURS.get(key, key)
		if sown.has(name):
			sown[name].append_array(k.xforms)
		else:
			sown[name] = k.xforms
		k.xforms = []


## Runs on a worker thread: sorts the plants in cells and writes the buffers. Returns [lod, buffer, count, pad].
func sort() -> Array:
	var out := []
	for key in sown:
		for l: Dictionary in flora.kinds[key].lods:
			var reach: float = l.to.y
			var side := 11.0 if reach < 32.0 else (24.0 if reach < 60.0 else 56.0)
			var cells := {}
			for t: Transform3D in sown[key]:
				var c := Vector3i((t.origin / Vector3(side, side if side < 20.0 else 1000.0, side)).floor())
				if cells.has(c):
					cells[c].append(t)
				else:
					cells[c] = [t]
			for c in cells:
				var list: Array = cells[c]
				var low := Vector3.INF
				var high := -Vector3.INF
				var buffer := PackedFloat32Array()
				buffer.resize(list.size() * 12)
				var w := 0
				for t: Transform3D in list:
					low = low.min(t.origin)
					high = high.max(t.origin)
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
					w += 12
				out.append([key, l, buffer, list.size(), low.distance_to(high) * 0.5])
	return out


func show(q: Array, parent: Node3D) -> void:
	var l: Dictionary = q[1]
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = l.mesh
	mm.instance_count = q[3]
	mm.buffer = q[2]
	var node := MultiMeshInstance3D.new()
	node.set_meta("plant", q[0])
	node.multimesh = mm
	node.cast_shadow = l.shadow
	node.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	# The engine measures from the middle of the cell, the shader from each plant.
	var pad: float = q[4] + l.mesh.get_aabb().get_center().length() * 1.5 + 1.0
	node.visibility_range_begin = maxf(0.0, l.from.x - pad)
	node.visibility_range_end = l.to.y + pad
	parent.add_child(node)
