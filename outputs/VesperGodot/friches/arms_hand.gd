extends Node3D
## One articulated hand of the first-person view, with its glove and its sleeve.
## The model is a left hand (palm -Y, fingers -Z, thumb +X); the right one is its mirror.
## A pose is 21 angles: flexion of the three joints and spread of each finger, then the thumb.

const Store := preload("res://friches/arms_store.gd")
const FINGERS := ["index", "middle", "ring", "pinky"]
const SPREAD := [0.055, 0.005, -0.050, -0.130]
const THUMB := Vector3(0.47323, -0.74437, 0.47114)
const WRIST := Vector3(0, 0, 0.012)

## Free poses (angles relative to the relaxed hand of the model).
const REST := [0.10, 0.05, 0.0, 0.0, 0.14, 0.10, 0.0, 0.0, 0.20, 0.14, 0.05, 0.0, 0.26, 0.16, 0.05, 0.0, 0, 0, 0, 0.05, 0.05]
const OPEN := [-0.42, -0.50, -0.28, 0.16, -0.40, -0.52, -0.30, 0.03, -0.40, -0.50, -0.28, -0.08, -0.36, -0.44, -0.24, -0.20, -0.10, 0.34, 0.10, -0.12, -0.10]
const FIST := [1.12, 1.02, 0.50, 0.0, 1.14, 1.04, 0.52, 0.0, 1.16, 1.04, 0.52, 0.0, 1.18, 1.02, 0.52, 0.0, -0.10, -0.62, -0.42, 0.42, 0.48]
const GRAB := [0.62, 0.74, 0.40, 0.0, 0.62, 0.78, 0.42, 0.0, 0.62, 0.78, 0.42, 0.0, 0.62, 0.74, 0.40, 0.0, -0.18, -0.42, -0.30, 0.30, 0.35]
const POINT := [-0.36, -0.55, -0.32, 0.0, 0.95, 1.05, 0.50, 0.0, 1.05, 1.05, 0.52, 0.0, 1.10, 1.02, 0.52, 0.0, -0.10, -0.55, -0.40, 0.45, 0.50]
const HOOK := [0.35, 0.95, 0.55, 0.0, 0.35, 1.00, 0.58, 0.0, 0.38, 1.00, 0.58, 0.0, 0.42, 0.95, 0.55, 0.0, -0.10, 0.05, 0.0, 0.10, 0.10]

var side := Node3D.new()
var rig: Skeleton3D
var skin: MeshInstance3D
var mirror := false
var size := 1.0
var forearm := -1
var joints: Array = []           # [bone, rest rotation, axis in the bone, index in the pose]
var spreads: Array = []          # [bone, rest, axis Y in the bone, pose index]
var thumb := -1
var pose := PackedFloat32Array(REST)
var shown := PackedFloat32Array()
var elbow_now := Vector3.INF


func _init(right := false) -> void:
	mirror = right
	add_child(side)


## Puts on the glove and the sleeve of a class.
func wear(cls: String) -> void:
	if rig:
		rig.queue_free()
		rig = null
	var packed := Store.scene("hand_" + cls)
	if packed == null:
		return
	var root: Node3D = packed.instantiate()
	size = float(root.get_meta("scale"))
	rig = root.get_node("Rig")
	root.remove_child(rig)
	rig.owner = null
	root.free()
	side.add_child(rig)
	side.scale = Vector3(-size if mirror else size, size, size)
	skin = rig.get_node("Skin")
	skin.material_override = Store.matter("hand_" + cls, "skinA")
	skin.layers = 2
	skin.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	skin.extra_cull_margin = 0.5
	forearm = rig.find_bone("forearm")
	thumb = rig.find_bone("thumb1")
	joints.clear()
	spreads.clear()
	for k in 4:
		var axis := Vector3(cos(SPREAD[k]), 0, sin(SPREAD[k]))
		for i in 3:
			add_joint("%s%d" % [FINGERS[k], i + 1], axis, k * 4 + i)
		var b := rig.find_bone(FINGERS[k] + "1")
		spreads.append([b, up_of(b), k * 4 + 3])
	add_joint("thumb2", THUMB, 19)
	add_joint("thumb3", THUMB, 20)
	shown = PackedFloat32Array()
	elbow_now = Vector3.INF


func up_of(b: int) -> Vector3:
	return (rig.get_bone_global_rest(rig.get_bone_parent(b)).basis.inverse() * Vector3.UP).normalized()


func add_joint(name: String, axis: Vector3, at: int) -> void:
	var b := rig.find_bone(name)
	var world := rig.get_bone_global_rest(b).basis.orthonormalized()
	joints.append([b, rig.get_bone_rest(b).basis.get_rotation_quaternion(), (world.inverse() * axis).normalized(), at])


## Places the hand (space of the parent), bends the fingers and points the forearm at the elbow.
func place(at: Transform3D, elbow: Vector3) -> void:
	transform = at
	if rig == null or not visible:
		return
	if shown != pose:
		shown = pose.duplicate()
		for j in joints:
			rig.set_bone_pose_rotation(j[0], j[1] * Quaternion(j[2], -pose[j[3]]))
		for s in spreads:
			rig.set_bone_pose_rotation(s[0], Quaternion(s[1], -pose[s[2]]) * rig.get_bone_pose_rotation(s[0]))
		# The base of the thumb turns around the three axes of the hand.
		var rest := rig.get_bone_rest(thumb).basis.get_rotation_quaternion()
		var turn := Quaternion(Vector3.UP, pose[17]) * Quaternion(Vector3.RIGHT, pose[16]) * Quaternion(Vector3.BACK, pose[18])
		rig.set_bone_pose_rotation(thumb, turn * rest)
	var d := at.affine_inverse() * elbow - WRIST * size
	if mirror:
		d.x = -d.x
	d = d.normalized()
	if d.z < 0.35:           # a wrist only bends so far
		var flat := Vector2(d.x, d.y).normalized() * sqrt(1.0 - 0.35 * 0.35)
		d = Vector3(flat.x, flat.y, 0.35)
	if elbow_now == Vector3.INF or d.distance_squared_to(elbow_now) > 1e-7:
		elbow_now = d
		rig.set_bone_pose_rotation(forearm, Quaternion(Vector3.BACK, d) * rig.get_bone_rest(forearm).basis.get_rotation_quaternion())


## A point of the hand (space of the model) in the space of the parent.
func point(p: Vector3) -> Vector3:
	return transform * (side.transform * p)


static func blend(a: PackedFloat32Array, b: PackedFloat32Array, k: float) -> PackedFloat32Array:
	if k <= 0.0:
		return a
	if k >= 1.0:
		return b
	var out := PackedFloat32Array()
	out.resize(21)
	for i in 21:
		out[i] = lerpf(a[i], b[i], k)
	return out
