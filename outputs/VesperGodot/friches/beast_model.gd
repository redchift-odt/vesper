extends Node3D
## Body of a creature: loads the GLB, maps and JSON made by outputs/Blender/friches/beast_*.py
## (raw files, no editor import) and rebuilds a skeleton whose rest rotations are identity, so
## the procedural rig only deals with positions in model space. Faces -Z, y up, metres.

const Pix := preload("res://friches/pix.gd")
const DIR := "res://friches/models/beasts/"
const TEX := "res://friches/tex/beasts/"
## Where horns break: share of their length left on the head.
const LOP := {"antler_l": 0.34, "antler_r": 0.34}      # branches: COLOR.r grows to the tips
const SNAP := {"tusks": 0.46, "tusks_up": 0.46, "horns": 0.55, "mandible_l": 0.5, "mandible_r": 0.5}
const SHELLS := [6, 9, 12]          # moss layers per quality level

static var scenes := {}             # key -> {info, meshes: [[name, mesh, bind names]]}
static var textures := {}
static var shaders := {}            # kept for good: forgotten with the last creature, they would be compiled again
static var ahead := {}              # key -> {task, box}: species being read by a worker thread

var key := ""
var info := {}
var skel := Skeleton3D.new()
var bones := {}                     # name -> index
var parent := PackedInt32Array()
var origin := PackedVector3Array()  # joint positions of the rest pose, model space
var rest := PackedVector3Array()    # offset from the parent joint
var meshes := {}                    # name -> MeshInstance3D
var skins: Array[ShaderMaterial] = []      # hide and its shells (breath, rage, flash, dead)
var mats := {}                      # name -> ShaderMaterial
var eyes: Array[MeshInstance3D] = []
var eye_mats: Array[ShaderMaterial] = []
var eye_rest: Array[Transform3D] = []
var plants := {}                    # kind -> Array of MultiMeshInstance3D
var plant_mats := {}                # kind -> ShaderMaterial
var holds := {}                     # bone -> the plants it carries
var lamp: OmniLight3D = null        # a light that only shows at night

const PLANTS := {
	"fern_a": "fern2", "fern_b": "fern2", "bush_a": "shrub2", "bush_b": "shrub2", "sorrel_a": "shrub_sorrel",
	"sorrel_b": "shrub_sorrel", "star_a": "flower_empodium", "star_b": "flower_empodium", "herb_a": "shrub3", "sprig": "sprig",
	"oyat_a": "shore", "oyat_b": "shore", "wrack_a": "shore", "wrack_b": "shore", "ulva_a": "shore", "anem_a": "shore", "anem_b": "shore", "mussel_a": "shore",
}


static func texture(path: String, _normal := false) -> Texture2D:
	if not textures.has(path):
		var image := Pix.read(path)
		if image == null:
			push_error("missing texture " + path)
			return null
		textures[path] = ImageTexture.create_from_image(image)
	return textures[path]


static func material(shader: String, params := {}) -> ShaderMaterial:
	if not shaders.has(shader):
		shaders[shader] = load("res://friches/%s.gdshader" % shader)
	var m := ShaderMaterial.new()
	m.shader = shaders[shader]
	for k in params:
		m.set_shader_parameter(k, params[k])
	return m


static func read(k: String) -> Dictionary:
	if not scenes.has(k):
		scenes[k] = parse(k)
	return scenes[k]


## Before a creature is born far away: true once its model and pictures are in memory. Until then a worker
## thread reads them, and each call hands one picture to the graphics card.
static func warm(k: String) -> bool:
	if scenes.has(k) or DisplayServer.get_name() == "headless":
		return true
	if not ahead.has(k):
		var paths := []
		for f in DirAccess.get_files_at(TEX):
			if (f.begins_with(k + "_") or f.begins_with("d_") or f in ["strands.webp", "shell.png"]) and not textures.has(TEX + f):
				paths.append(TEX + f)
		var known := shaders.keys()
		var box := {}
		ahead[k] = {"box": box, "task": WorkerThreadPool.add_task(func():
			var images := []
			for path: String in paths:
				var image := Pix.read(path)
				if image:
					images.append([path, image])
			box.images = images
			box.shaders = {}
			for f in DirAccess.get_files_at("res://friches"):
				var n := f.trim_suffix(".gdshader")
				if f.ends_with(".gdshader") and f.begins_with("beast_") and not n in known:
					box.shaders[n] = load("res://friches/" + f)
			box.scene = parse(k), false, "beast " + k)}
		return false
	if not WorkerThreadPool.is_task_completed(ahead[k].task):
		return false
	var got: Dictionary = ahead[k].box
	shaders.merge(got.shaders)
	if not got.images.is_empty():
		var pair: Array = got.images.pop_back()
		if not textures.has(pair[0]):
			textures[pair[0]] = ImageTexture.create_from_image(pair[1])
		return false
	WorkerThreadPool.wait_for_task_completion(ahead[k].task)
	ahead.erase(k)
	scenes[k] = got.scene
	return true


static func parse(k: String) -> Dictionary:
	var file := FileAccess.get_file_as_string(DIR + k + ".json")
	var data: Dictionary = JSON.parse_string(file)
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err := doc.append_from_file(DIR + k + ".glb", state)
	assert(err == OK, "cannot read " + k)
	var root := doc.generate_scene(state)
	var list := []
	for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
		var names := PackedStringArray()
		if mi.skin:
			var sk := mi.get_node(mi.skeleton) as Skeleton3D
			for i in mi.skin.get_bind_count():
				var n := String(mi.skin.get_bind_name(i))
				if n == "" and sk:
					n = sk.get_bone_name(mi.skin.get_bind_bone(i))
				names.append(n)
		list.append([String(mi.name), mi.mesh, names])
	root.free()
	var broken := {}
	if DisplayServer.get_name() != "headless":
		for e in list:
			if SNAP.has(e[0]) and e[1].get_surface_count() == 1:
				var short := snapped_mesh(e[1], SNAP[e[0]])
				if short:
					broken[e[0]] = short
			elif LOP.has(e[0]) and e[1].get_surface_count() == 1:
				var stump := lopped_mesh(e[1], LOP[e[0]])
				if stump:
					broken[e[0]] = stump
	return {"info": data, "meshes": list, "broken": broken}


static func vec(a) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func build(k: String, quality := 2) -> void:
	key = k
	var src := read(k)
	info = src.info
	add_child(skel)
	for b in info.bones:
		var i := skel.get_bone_count()
		skel.add_bone(b.n)
		var p := int(b.p)
		var at := vec(b.at)
		if p >= 0:
			skel.set_bone_parent(i, p)
		var off := at - (origin[p] if p >= 0 else Vector3.ZERO)
		skel.set_bone_rest(i, Transform3D(Basis(), off))
		skel.set_bone_pose_position(i, off)
		bones[b.n] = i
		parent.append(p)
		origin.append(at)
		rest.append(off)
	for entry in src.meshes:
		var mi := MeshInstance3D.new()
		mi.name = entry[0]
		mi.mesh = entry[1]
		var skin := Skin.new()
		for n in entry[2]:
			skin.add_named_bind(n, Transform3D(Basis(), -origin[bones[n]]))
		skel.add_child(mi)
		mi.skin = skin
		mi.skeleton = NodePath("..")
		var reach := float(info.length) * 1.2
		mi.custom_aabb = AABB(Vector3(-reach, -4.0, -reach), Vector3(2.0 * reach, float(info.height) * 2.0 + 8.0, 2.0 * reach))
		meshes[entry[0]] = mi
	for e in info.eyes:
		add_eye(e)
	add_plants(quality)


## A new body stays out of every picture for a moment, while the graphics card prepares its materials:
## drawn at once, it would hold up the whole game.
func veil(frames := 14) -> void:
	if DisplayServer.get_name() == "headless":
		return
	var parts := find_children("*", "GeometryInstance3D", true, false)
	var was := parts.map(func(g): return g.layers)
	for g in parts:
		g.layers = 0
	for i in frames:
		if not is_inside_tree():
			break
		await get_tree().process_frame
	for i in parts.size():
		if is_instance_valid(parts[i]):
			parts[i].layers = was[i]


## Baked hide on `mesh_name`, with moss shells above it when `moss` is not empty.
func dress_skin(mesh_name: String, params: Dictionary, moss := {}, quality := 2, maps := "") -> ShaderMaterial:
	var base := TEX + (maps if maps != "" else key)
	var common := {"color_map": texture(base + "_color.webp"), "normal_map": texture(base + "_normal.jpg", true)}
	var m := material("beast_skin", common)
	m.set_shader_parameter("mask_map", texture(base + "_mask.webp"))
	for p in params:
		m.set_shader_parameter(p, params[p])
	var last := m
	skins.append(m)
	if not moss.is_empty():
		var n: int = SHELLS[clampi(quality, 0, 2)]
		for i in n:
			var s := material("beast_shell", common)
			s.set_shader_parameter("shell_map", texture(TEX + "shell.png"))
			s.set_shader_parameter("layer", (i + 1.0) / n)
			for p in moss:
				s.set_shader_parameter(p, moss[p])
			last.next_pass = s
			last = s
			skins.append(s)
	meshes[mesh_name].material_override = m
	mats[mesh_name] = m
	return m


func dress(mesh_name: String, m: ShaderMaterial, shadow := true) -> void:
	if not meshes.has(mesh_name):
		return
	meshes[mesh_name].material_override = m
	mats[mesh_name] = m
	if not shadow:
		meshes[mesh_name].cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func hair_material(params := {}) -> ShaderMaterial:
	var m := material("beast_hair", params)
	m.set_shader_parameter("strands", texture(TEX + "strands.webp"))
	return m


func horn_material(scan: String, params := {}) -> ShaderMaterial:
	var m := material("beast_horn", params)
	m.set_shader_parameter("base_map", texture(TEX + "d_%s_c.webp" % scan))
	m.set_shader_parameter("base_normal", texture(TEX + "d_%s_n.jpg" % scan, true))
	return m


## The tusk, horn or mandible `n` breaks short.
func snap_horn(n: String) -> void:
	if not mats.has(n):
		return
	mats[n].set_shader_parameter("cut", SNAP[n])
	if scenes[key].broken.has(n):
		meshes[n].mesh = scenes[key].broken[n]


## A tube broken at the share `k` of its length, worked out when the creature is first read. The shader
## hides what is beyond; here the spurs that stood beyond go too, and a splintered face closes the tube.
static func snapped_mesh(mesh: ArrayMesh, k: float) -> ArrayMesh:
	var a: Array = mesh.surface_get_arrays(0)
	if a.is_empty() or a[Mesh.ARRAY_TEX_UV] == null or a[Mesh.ARRAY_INDEX] == null:
		return null
	var at: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
	var index: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var total := at.size()
	var root := PackedInt32Array(range(total))       # each tube is one island of triangles
	var top := func(i: int) -> int:
		while root[i] != i:
			root[i] = root[root[i]]
			i = root[i]
		return i
	for t in range(0, index.size(), 3):
		var r: int = top.call(index[t])
		root[top.call(index[t + 1])] = r
		root[top.call(index[t + 2])] = r
	var tubes := {}
	for i in at.size():
		var r: int = top.call(i)
		if not tubes.has(r):
			tubes[r] = PackedInt32Array()
		tubes[r].append(i)
	var gone := {}
	for r in tubes:
		var foot := Vector3.ZERO
		var count := 0
		for i in tubes[r]:
			if uv[i].y > 0.985:
				foot += at[i]
				count += 1
		if count == 0:
			continue
		foot /= count
		var best := 0.3
		var along := 0.0
		for other in tubes:
			if tubes[other].size() > tubes[r].size():
				for i in tubes[other]:
					if at[i].distance_to(foot) < best:
						best = at[i].distance_to(foot)
						along = 1.0 - uv[i].y
		if along > k - 0.04:
			gone[r] = true
	var kept := PackedInt32Array()
	for t in range(0, index.size(), 3):
		if not gone.has(top.call(index[t])):
			kept.append_array([index[t], index[t + 1], index[t + 2]])
	var made := []                   # [vertex it follows, place, normal, uv]
	for r in tubes:
		if gone.has(r):
			continue
		var level := -1.0
		for i in tubes[r]:
			if 1.0 - uv[i].y < k - 0.03:
				level = maxf(level, 1.0 - uv[i].y)
		var rim := []
		var back := Vector3.ZERO     # the ring just before, to know which way the tube runs
		var backs := 0
		for i in tubes[r]:
			var s := 1.0 - uv[i].y
			if absf(s - level) < 0.002:
				rim.append(i)
			elif s < level and s > level - 0.09:
				back += at[i]
				backs += 1
		if rim.size() < 5 or backs == 0:
			continue
		rim.sort_custom(func(p: int, q: int) -> bool: return uv[p].x < uv[q].x)
		var middle := Vector3.ZERO
		for i in rim:
			middle += at[i] / rim.size()
		var axis := (middle - back / backs).normalized()
		var wide := at[rim[0]].distance_to(middle)
		var base := total + made.size()
		var rows: Array[float] = [1.0, 0.72, 0.36, 0.0]
		for row in rows.size():
			for j in rim.size():
				var jut: float = 0.0 if row == 0 else wide * (0.55 * sin(j * 2.4 + row * 1.7 + r) * (0.4 + rows[row]) + 0.25 * sin(j * 5.1 + row))
				if j == rim.size() - 1 and row > 0:
					made.append(made[made.size() - rim.size() + 1].duplicate())    # the seam closes
					continue
				if row == 3:
					jut = wide * 0.1
				var p: Vector3 = middle.lerp(at[rim[j]], rows[row] * 0.985) + axis * jut
				made.append([rim[j], p, axis, Vector2(8.0 + float(j) / rim.size(), rows[row])])
		for row in rows.size() - 1:
			for j in rim.size() - 1:
				var p: int = base + row * rim.size() + j
				var quad := [p, p + 1, p + rim.size(), p + 1, p + rim.size() + 1, p + rim.size()]
				var u: Vector3 = made[p + 1 - total][1] - made[p - total][1]
				var v: Vector3 = made[p + rim.size() - total][1] - made[p - total][1]
				if u.cross(v).dot(axis) > 0.0:       # clockwise seen from outside
					quad = [p, p + rim.size(), p + 1, p + 1, p + rim.size(), p + rim.size() + 1]
				kept.append_array(quad)
				var flat := u.cross(v).normalized()
				flat = flat if flat.dot(axis) > 0.0 else -flat
				for q in [p, p + 1, p + rim.size(), p + rim.size() + 1]:
					made[q - total][2] += flat
	if made.is_empty() and gone.is_empty():
		return null
	for slot in Mesh.ARRAY_MAX:
		if a[slot] == null or slot == Mesh.ARRAY_INDEX:
			continue
		var each: int = a[slot].size() / total
		var list = a[slot]
		for e in made:
			match slot:
				Mesh.ARRAY_VERTEX: list.append(e[1])
				Mesh.ARRAY_NORMAL: list.append(e[2].normalized())
				Mesh.ARRAY_TEX_UV: list.append(e[3])
				_:
					for c in each:
						list.append(list[e[0] * each + c])
		a[slot] = list
	a[Mesh.ARRAY_INDEX] = kept
	var broken := ArrayMesh.new()
	broken.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return broken


## Branching wood broken where COLOR.r passes `k`: the triangles are really cut there, and every open bough is
## closed by a splintered face.
static func lopped_mesh(mesh: ArrayMesh, k: float) -> ArrayMesh:
	var a: Array = mesh.surface_get_arrays(0)
	if a.is_empty() or a[Mesh.ARRAY_COLOR] == null or a[Mesh.ARRAY_INDEX] == null or a[Mesh.ARRAY_TEX_UV] == null:
		return null
	var at: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var tone: PackedColorArray = a[Mesh.ARRAY_COLOR]
	var index: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var total := at.size()
	var level := PackedFloat32Array()
	level.resize(total)
	for i in total:                  # an uneven line of fracture
		level[i] = tone[i].r + 0.012 * sin(at[i].x * 41.0 + at[i].y * 23.0) * cos(at[i].z * 37.0) - k
	var kept := PackedInt32Array()
	var made := []                   # [from, to, share, place, normal, uv]; the last three only for the faces
	var known := {}
	var next := {}                   # around each opening: place of a vertex -> [its rank, place of the following one]
	var out := {}                    # place -> which way the lost part went
	for t in range(0, index.size(), 3):
		var poly := PackedInt32Array()
		var door := PackedInt32Array()
		var inside := Vector3.ZERO
		var outside := Vector3.ZERO
		for e in 3:
			var i := index[t + e]
			var j := index[t + (e + 1) % 3]
			if level[i] < 0.0:
				poly.append(i)
				inside = at[i]
			else:
				outside = at[i]
			if (level[i] < 0.0) != (level[j] < 0.0):
				var p := mini(i, j)
				var q := maxi(i, j)
				var id := p * total + q
				if not known.has(id):
					known[id] = total + made.size()
					var share := level[p] / (level[p] - level[q])
					made.append([p, q, share, at[p].lerp(at[q], share)])
				poly.append(known[id])
				door.append(known[id] if level[i] < 0.0 else -known[id])
		for e in range(1, poly.size() - 1):
			kept.append_array([poly[0], poly[e], poly[e + 1]])
		if door.size() == 2:         # leaves the kept side at the first, comes back at the second
			var leave := maxi(door[0], door[1])
			var enter := -mini(door[0], door[1])
			var from := Vector3i((made[leave - total][3] * 4000.0).round())
			var to := Vector3i((made[enter - total][3] * 4000.0).round())
			if from != to:
				next[from] = [leave, to]
				out[from] = outside - inside
	var used := {}
	for start in next:
		if used.has(start):
			continue
		var rim := PackedInt32Array()
		var axis := Vector3.ZERO
		var here: Vector3i = start
		while next.has(here) and not used.has(here):
			used[here] = true
			rim.append(next[here][0])
			axis += out[here]
			here = next[here][1]
		if rim.size() < 4:
			continue
		rim.append(rim[0])
		axis = axis.normalized()
		var middle := Vector3.ZERO
		for i in rim.size() - 1:
			middle += made[rim[i] - total][3] / (rim.size() - 1)
		var wide := 0.0
		for i in rim.size() - 1:
			wide += made[rim[i] - total][3].distance_to(middle) / (rim.size() - 1)
		var base := total + made.size()
		var rows: Array[float] = [1.0, 0.74, 0.40, 0.0]
		for row in rows.size():
			for j in rim.size():
				if j == rim.size() - 1 and row > 0:
					made.append(made[base - total + row * rim.size()].duplicate())
					continue
				var edge: Array = made[rim[j] - total]
				var jut: float = 0.0 if row == 0 else wide * (0.50 * sin(j * 2.4 + row * 1.7) * (0.4 + rows[row]) + 0.32 * sin(j * 5.1 + row * 2.0) + 0.18)
				made.append([edge[0], edge[1], edge[2], middle.lerp(edge[3], rows[row]) + axis * jut, axis * 0.4, Vector2(8.0 + float(j) / rim.size(), rows[row])])
		for row in rows.size() - 1:
			for j in rim.size() - 1:
				var p := base + row * rim.size() + j
				var u: Vector3 = made[p + 1 - total][3] - made[p - total][3]
				var v: Vector3 = made[p + rim.size() - total][3] - made[p - total][3]
				if u.cross(v).dot(axis) > 0.0:
					kept.append_array([p, p + rim.size(), p + 1, p + 1, p + rim.size(), p + rim.size() + 1])
				else:
					kept.append_array([p, p + 1, p + rim.size(), p + 1, p + rim.size() + 1, p + rim.size()])
				var flat := u.cross(v).normalized()
				flat = flat if flat.dot(axis) > 0.0 else -flat
				for q in [p, p + 1, p + rim.size(), p + rim.size() + 1]:
					made[q - total][4] += flat
	if made.is_empty():
		return null
	for slot in Mesh.ARRAY_MAX:
		if a[slot] == null or slot == Mesh.ARRAY_INDEX:
			continue
		var each: int = a[slot].size() / total
		var list = a[slot]
		for e in made:
			match slot:
				Mesh.ARRAY_VERTEX: list.append(e[3])
				Mesh.ARRAY_NORMAL: list.append((e[4] if e.size() > 4 else list[e[0]].lerp(list[e[1]], e[2])).normalized())
				Mesh.ARRAY_TEX_UV: list.append(e[5] if e.size() > 4 else list[e[0]].lerp(list[e[1]], e[2]))
				Mesh.ARRAY_COLOR: list.append(list[e[0]].lerp(list[e[1]], e[2]))
				_:
					for c in each:
						list.append(list[e[0] * each + c])
		a[slot] = list
	a[Mesh.ARRAY_INDEX] = kept
	var broken := ArrayMesh.new()
	broken.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return broken


func lop(n: String) -> void:
	if not mats.has(n):
		return
	if scenes[key].broken.has(n):
		meshes[n].mesh = scenes[key].broken[n]
	else:
		mats[n].set_shader_parameter("cut", LOP[n])


func add_eye(e: Dictionary) -> void:
	var ball := SphereMesh.new()
	ball.radius = float(e.r)
	ball.height = 2.0 * ball.radius
	ball.radial_segments = 28
	ball.rings = 16
	var mi := MeshInstance3D.new()
	mi.mesh = ball
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := material("beast_eye")
	mi.material_override = m
	var hold := BoneAttachment3D.new()
	hold.bone_name = e.get("bone", "head")
	skel.add_child(hold)
	hold.add_child(mi)
	var look := vec(e.look)
	mi.transform = Transform3D(Basis.looking_at(look, Vector3.UP), vec(e.at) - origin[bones[hold.bone_name]])
	eyes.append(mi)
	eye_mats.append(m)
	eye_rest.append(mi.transform)


## Scanned plants rooted on the back: one MultiMesh per kind and bone.
func add_plants(quality: int) -> void:
	var groups := {}
	var list: Array = info.get("plants", [])
	for i in list.size():
		if quality == 0 and i % 2 == 1:
			continue
		var k := "%s|%s" % [list[i].k, list[i].b]
		if not groups.has(k):
			groups[k] = []
		groups[k].append(list[i])
	for k in groups:
		var kind: String = k.get_slice("|", 0)
		var bone: String = k.get_slice("|", 1)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = plant_mesh(kind)
		if mm.mesh == null:
			continue
		mm.instance_count = groups[k].size()
		for i in groups[k].size():
			var e: Dictionary = groups[k][i]
			var up := vec(e.up).normalized()
			var side := up.cross(Vector3(sin(e.yaw), 0.05, cos(e.yaw))).normalized()
			var b := Basis(side, up, side.cross(up)).scaled_local(Vector3.ONE * float(e.s))
			mm.set_instance_transform(i, Transform3D(b, vec(e.at) - origin[bones[bone]]))
			mm.set_instance_color(i, Color(1.0, e.r, 1.0))
		if not plant_mats.has(kind):
			var tex: String = PLANTS[kind]
			var m := material("beast_plant", {"atlas": texture(TEX + "p_%s.webp" % tex), "tint": Color(0.88, 0.86, 0.86)})
			if tex == "shore":
				m.set_shader_parameter("saturation", 0.95)
				m.set_shader_parameter("translucency", 0.05 if kind.begins_with("mussel") or kind.begins_with("anem") else 0.45)
			plant_mats[kind] = m
			mats["plant_" + kind] = m
			plants[kind] = []
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = plant_mats[kind]
		var hold := BoneAttachment3D.new()
		hold.bone_name = bone
		skel.add_child(hold)
		hold.add_child(mi)
		plants[kind].append(mi)
		if not holds.has(bone):
			holds[bone] = []
		holds[bone].append(mi)


static func plant_mesh(kind: String) -> Mesh:
	if kind == "sprig":
		if not scenes.has("sprig"):
			scenes["sprig"] = sprig_mesh()
		return scenes["sprig"]
	var file := "shore" if PLANTS[kind] == "shore" else "plants"
	if not scenes.has(file):
		var doc := GLTFDocument.new()
		var state := GLTFState.new()
		if doc.append_from_file(DIR + file + ".glb", state) != OK:
			return null
		var root := doc.generate_scene(state)
		var found := {}
		for mi: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
			found[String(mi.name)] = mi.mesh
		root.free()
		scenes[file] = found
	return scenes[file].get(kind)


## Two crossed cards of the blossom sprig, 0.4 m high.
static func sprig_mesh() -> Mesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in 3:
		var side := Vector3.RIGHT.rotated(Vector3.UP, k * PI / 3.0) * 0.2
		var lean := side.cross(Vector3.UP) * 0.5
		for t in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]:
			st.set_color(Color(t[1], 1, 1))
			st.set_uv(Vector2(t[0], 1.0 - t[1]))
			st.set_normal(Vector3(0, 1, 0))
			st.set_tangent(Plane(1, 0, 0, 1))
			st.add_vertex(side * (t[0] * 2.0 - 1.0) + Vector3(0, 0.4 * t[1], 0) + lean * t[1])
	return st.commit()


## A rigid piece leaves the body: returns a copy of it where it stands, with its plants, and hides the original.
func detach(mesh_names: Array, bone: String) -> Node3D:
	var piece := Node3D.new()
	var at := skel.global_transform * skel.get_bone_global_pose(bones[bone])
	for n in mesh_names:
		if meshes.has(n) and meshes[n].visible:
			var mi := MeshInstance3D.new()
			mi.mesh = meshes[n].mesh
			mi.material_override = meshes[n].material_override
			mi.position = -origin[bones[bone]]
			piece.add_child(mi)
			meshes[n].visible = false
	for old: MultiMeshInstance3D in holds.get(bone, []):
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = old.multimesh
		mi.material_override = old.material_override
		piece.add_child(mi)
		old.visible = false
	piece.transform = at
	return piece


func set_all(param: String, value) -> void:
	for m in skins:
		m.set_shader_parameter(param, value)
	for k in mats:
		if not mats[k] in skins:
			mats[k].set_shader_parameter(param, value)


func set_eyes(param: String, value) -> void:
	for m in eye_mats:
		m.set_shader_parameter(param, value)
