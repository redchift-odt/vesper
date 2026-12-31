extends RefCounted
## Scanned objects (CC0, Poly Haven) reduced by outputs/Blender/friches/props.py. Hands out meshes
## with their materials ready, and places single objects with an optional collision box.

const Pix := preload("res://friches/pix.gd")
const MODELS := "res://friches/models/props/"
const SCANS := "res://friches/tex/props/"
## Objects under a roof or used every day: no moss on them.
const CLEAN := ["wooden_crate_01", "wooden_crate_02", "wooden_military_crate", "wine_barrel_01", "wooden_barrels_01_barrel01",
	"barrel_stove", "bench_vice_01", "cross_pein_hammer", "sledgehammer_01", "wooden_axe", "woodentable_01", "small_wooden_table_01",
	"folding_wooden_stool", "wooden_ladder", "wooden_bucket_01", "wicker_basket_02", "brass_pot_01", "wooden_bowl_02",
	"metal_jerrycan_green", "lantern_01_brass", "wooden_lantern_01", "vintage_day_bed", "bull_head",
	"stone_fire_pit", "vintage_suitcase_01", "worn_metal_rack"]
## Scans too clean or too bright for a town left to the rain: [moss, gain, wash].
const TONES := {
	"concrete_road_barrier": [0.75, 0.55, Color(1.0, 0.98, 0.93)],
	"concrete_road_barrier_02": [0.75, 0.55, Color(1.0, 0.98, 0.93)],
	"painted_wooden_chair": [0.35, 0.42, Color(0.97, 0.96, 0.90)],
	"painted_wooden_bench": [0.6, 0.6, Color(0.92, 0.90, 0.86)],
	"sofa_01": [0.3, 0.6, Color(0.95, 0.96, 0.90)],
	"covered_car": [0.9, 2.8, Color(1.0, 0.97, 0.88)],
	"modular_fire_escape": [0.3, 2.6, Color(1.0, 0.80, 0.64)],
	"modular_wooden_pier": [0.32, 0.8, Color(1.0, 1.0, 1.0)],
}

var world
var shader: Shader
var images := {}
var materials := {}
var meshes := {}
var glass: Material
var lit: StandardMaterial3D        # flame behind a lantern glass


func setup(owner) -> void:
	world = owner
	shader = load("res://friches/prop.gdshader")
	lit = StandardMaterial3D.new()
	lit.albedo_color = Color(1.0, 0.72, 0.38)
	lit.emission_enabled = true
	lit.emission = Color(1.0, 0.6, 0.25)
	lit.emission_energy_multiplier = 2.6
	# Decode every texture on the worker threads.
	var files := []
	for f in DirAccess.get_files_at(SCANS):
		if f.ends_with(".webp") or f.ends_with(".jpg"):
			files.append(f)
	var decoded := []
	decoded.resize(files.size())
	var job := func(i: int) -> void:
		decoded[i] = Pix.read(SCANS + files[i])
	WorkerThreadPool.wait_for_group_task_completion(WorkerThreadPool.add_group_task(job, files.size(), -1, true))
	for i in files.size():
		images[files[i].get_basename()] = decoded[i]


func material(name: String) -> Material:
	if "glass" in name:
		return glass
	if "bulb" in name:
		return lit if name.begins_with("lantern") else glass
	if not materials.has(name):
		var m := ShaderMaterial.new()
		m.shader = shader
		m.set_shader_parameter("scan", ImageTexture.create_from_image(images[name + "_a"]))
		m.set_shader_parameter("relief", ImageTexture.create_from_image(images[name + "_n"]))
		m.set_shader_parameter("scans", world.ruins.masonry.get_shader_parameter("scans"))
		m.set_shader_parameter("weather", world.ruins.masonry.get_shader_parameter("weather"))
		m.set_shader_parameter("moss", 0.0 if name in CLEAN else 0.75)
		for key in TONES:
			if name.begins_with(key):
				m.set_shader_parameter("moss", TONES[key][0])
				m.set_shader_parameter("gain", TONES[key][1])
				m.set_shader_parameter("wash", TONES[key][2])
		images.erase(name + "_a")
		images.erase(name + "_n")
		materials[name] = m
	return materials[name]


func mesh(name: String) -> ArrayMesh:
	if not meshes.has(name):
		var m: ArrayMesh = load(MODELS + name + ".res")
		for s in m.get_surface_count():
			m.surface_set_material(s, material(m.surface_get_name(s)))
		meshes[name] = m
	return meshes[name]


func box(name: String) -> AABB:
	var m := mesh(name)
	return AABB(m.get_meta("low"), m.get_meta("high") - m.get_meta("low"))


## One object. `solid` is the share of its bounding box that blocks the hunter (0 = none).
func put(parent: Node3D, name: String, frame: Transform3D, solid := 1.0, distance := 0.0, shadow := true) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.name = name
	node.mesh = mesh(name)
	node.transform = frame
	if distance > 0.0:
		node.visibility_range_end = distance
		node.visibility_range_end_margin = distance * 0.12
		node.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	if not shadow:
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(node)
	if solid > 0.0:
		block(name, node.global_transform if node.is_inside_tree() else frame, solid)
	return node


func block(name: String, frame: Transform3D, share := 1.0) -> void:
	var b := box(name)
	var size := b.size * frame.basis.get_scale() * Vector3(share, 1.0, share)
	world.solid(frame * b.get_center(), frame.basis.orthonormalized(), size)
