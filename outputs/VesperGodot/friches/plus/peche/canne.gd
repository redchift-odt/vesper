extends Node3D
## The rod in the hands (space of the lens, viewmodel.gd): model, bend, reel, and what the hands need to hold it.
## Made by outputs/Blender/friches/arms_canne.py; packed here by arms_pack.gd.

const Pix := preload("res://friches/pix.gd")
const HOME := "res://friches/plus/peche/"
const SKIN := preload("res://friches/player_arms.gdshader")
const LEAF := preload("res://friches/player_arms_leaf.gdshader")
const BEND := preload("res://friches/plus/peche/canne.gdshader")
const ROOT := 0.25                     # same numbers as canne.gdshader
const SPAN := 1.80
const KNOB := 0.030                    # arm of the crank

static var sheets := {}
static var jobs: Array = []

var parts := {}
var holds := {}
var marks := {}
var blank: ShaderMaterial
var float_paint: ORMMaterial3D
var bobber: Node3D                     # taken by peche.gd, floats in the world
var bend := Vector2.ZERO
var bend_v := Vector2.ZERO
var turned := 0.0                      # crank, radians


## Decodes the sheets ahead of time.
static func warm() -> void:
	if not jobs.is_empty() or not sheets.is_empty():
		return
	for k in ["c", "m", "n"]:
		jobs.append(WorkerThreadPool.add_task(decode.bind(k)))


static func decode(k: String) -> void:
	sheets[k] = Pix.read(HOME + "canne_b_%s.webp" % k)


static func ready_now() -> bool:
	return jobs.all(func(j): return WorkerThreadPool.is_task_completed(j)) and not jobs.is_empty()


func _init() -> void:
	warm()
	for j in jobs:
		WorkerThreadPool.wait_for_task_completion(j)
	jobs = []
	for k in ["c", "m", "n"]:
		if sheets[k] is Image:
			sheets[k] = ImageTexture.create_from_image(sheets[k])
	var root: Node3D = (load(HOME + "canne.scn") as PackedScene).instantiate()
	holds = root.get_meta("holds")
	marks = root.get_meta("marks")
	var plain := matter(SKIN)
	var leaf := matter(LEAF)
	blank = matter(BEND)
	for n: Node3D in root.get_children():
		root.remove_child(n)
		n.owner = null
		parts[String(n.name)] = n
		for piece: MeshInstance3D in n.get_children():
			var kind := String(piece.get_meta("matter"))
			piece.material_override = blank if n.name == "Blank" else (leaf if kind.begins_with("leaf") else plain)
			if n.name == "Float":
				if float_paint == null:
					float_paint = clear_paint()
				piece.material_override = float_paint
			else:
				piece.layers = 2
				piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if n.name == "Blank":
				piece.custom_aabb = AABB(Vector3(-1.6, -1.6, -2.2), Vector3(3.2, 3.2, 2.4))
		if n.name == "Float":
			bobber = n
			n.position = Vector3.ZERO
		else:
			add_child(n)
	root.free()


## The float has the same paint, but the mist never takes it: it is what one looks at.
func clear_paint() -> ORMMaterial3D:
	var m := ORMMaterial3D.new()
	m.albedo_texture = sheets.c
	m.orm_texture = sheets.m
	m.normal_enabled = true
	m.normal_texture = sheets.n
	m.disable_fog = true
	m.emission_enabled = true
	m.emission_texture = sheets.c
	m.emission = Color(0.22, 0.22, 0.22)
	m.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
	return m


func matter(shader: Shader) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shader
	m.set_shader_parameter("paint", sheets.c)
	m.set_shader_parameter("matter", sheets.m)
	m.set_shader_parameter("relief", sheets.n)
	return m


## Follows a load like a spring: it overshoots, then settles.
func flex(goal: Vector2, delta: float) -> void:
	var steps := clampi(ceili(delta * 120.0), 1, 8)
	var dt := delta / steps
	for i in steps:
		bend_v += ((goal - bend) * 420.0 - bend_v * 13.0) * dt
		bend += bend_v * dt
	bend = bend.limit_length(2.1)
	blank.set_shader_parameter("bend", bend)


## Tip of the rod, in its own space.
func tip() -> Vector3:
	var amount := bend.length()
	if amount < 0.0001:
		return marks.tip.origin
	var n := bend / amount
	var side := 0.0
	var ahead := 0.0
	for i in 8:
		var a := amount * pow((i + 0.5) / 8.0, 1.6)
		side += sin(a)
		ahead += cos(a)
	return Vector3(n.x * side * SPAN / 8.0, n.y * side * SPAN / 8.0, -ROOT - ahead * SPAN / 8.0)


## Winds the line in (angle > 0) or lets it run.
func reel(angle: float) -> void:
	turned += angle
	parts.Crank.rotation.x = -turned
	parts.Gear.rotation.x = turned * 15.0 / 14.0
	parts.Spool.rotation.x = -turned * 2.6


## Place of a hand on the rod, in the space of the lens: [transform, angles].
func grasp(name: String) -> Array:
	var h: Dictionary = holds[name]
	var part: Node3D = parts[h.part]
	var at: Transform3D = Transform3D(Basis.IDENTITY, part.position) * (h.at as Transform3D)
	if name == "crank":                # the hand goes round with the knob, without turning itself
		at.origin += Vector3(0, cos(turned) - 1.0, -sin(turned)) * KNOB
	return [transform * at, h.pose]
