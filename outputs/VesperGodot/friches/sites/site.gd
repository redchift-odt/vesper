extends RefCounted
## Base of every place of the great map. A place lives in sites/<key>.gd (key of plan.json) and
## extends this script. sites.gd creates it, calls plan() while loading, far() once, then build()
## in the background, a few milliseconds per frame, nearest places first.

const BUDGET := 3000              # microseconds of building per frame

var world                         # world.gd (or sites/preview.gd): shader(), texture(), terrain, flora, atlas
var atlas
var key := ""
var place := {}                   # {key, name, region, kind, at: Vector2, radius, y}
var host: Node3D                  # everything built goes under it; its origin stays at the world's origin
var batch = preload("res://friches/batch.gd").new()
var rng := RandomNumberGenerator.new()
var body: RID
var built := false
var quick := false                # true: build in one go (loading screen, checks)
var clock := 0

# What the game reads. Fill these in plan() when they do not need the meshes, or in build().
var footprints: Array[Rect2] = []       # ground taken by buildings: no plant grows there, beasts walk around
var clearings: Array = []               # [Vector3(x, z, radius), strength 0..1]: ground kept short and bare
var climb_walls: Array = []             # {center, normal, side, half_w, half_h}
var climb_trunks: Array = []            # {base: Vector3, radius, height}
var anchors: Array[Vector3] = []        # grapple points
var gather: Array = []                  # {kind, item, at}
var relics: Array = []                  # {id, at, title, text}
var vistas: Array = []                  # {at, name}
var spots := {}                         # services: "board", "forge", "chest", "tent", "rack", "kitchen", "maps", "herbs", "spawn", "spawn_yaw"
var lairs: Array = []                   # {at: Vector3, radius}: open ground where a large beast can fight
var acts: Array = []                    # {at, text, do: Callable(game), reach (2.8)}: a bell to ring, a spring to bathe in


func begin(owner, data: Dictionary) -> void:
	world = owner
	atlas = owner.atlas
	place = data
	key = data.key
	rng.seed = hash(key)
	host = Node3D.new()
	host.name = key.capitalize().replace(" ", "")
	owner.add_child(host)
	body = PhysicsServer3D.body_create()
	PhysicsServer3D.body_set_mode(body, PhysicsServer3D.BODY_MODE_STATIC)
	PhysicsServer3D.body_set_space(body, owner.get_world_3d().space)
	PhysicsServer3D.body_set_collision_layer(body, 1)


# ---------------------------------------------------------------- to override

## Lay the place out: footprints, clearings, services, lairs. No mesh, under 5 ms.
func plan() -> void:
	pass


## Permanent silhouette for the horizon (a few hundred triangles, no shadow), for tall places only.
func far(_node: Node3D) -> void:
	pass


## The place itself. Call `await breath()` between pieces; never hold more than 5 ms.
func build() -> void:
	pass


## Every frame while the player is within 250 m: wheels, lamps, inhabitants.
func update(_camera: Camera3D, _delta: float) -> void:
	pass


# ---------------------------------------------------------------- helpers

func breath() -> void:
	if quick:
		return
	if Time.get_ticks_usec() - clock > BUDGET:
		await world.get_tree().process_frame
		clock = Time.get_ticks_usec()


## Point of the ground, from an offset to the centre of the place (x east, z south).
func at(x: float, z: float, up := 0.0) -> Vector3:
	var p: Vector2 = place.at + Vector2(x, z)
	return Vector3(p.x, atlas.height(p.x, p.y) + up, p.y)


## Collision box.
func solid(center: Vector3, basis: Basis, size: Vector3) -> void:
	var shape := PhysicsServer3D.box_shape_create()
	PhysicsServer3D.shape_set_data(shape, size.abs() * 0.5)
	PhysicsServer3D.body_add_shape(body, shape, Transform3D(basis.orthonormalized(), center))


## Collision triangles (world space once `frame` is applied), for arches, hulls and stairs.
func hull(faces: PackedVector3Array, frame: Transform3D) -> void:
	var shape := PhysicsServer3D.concave_polygon_shape_create()
	PhysicsServer3D.shape_set_data(shape, {"faces": frame * faces, "backface_collision": true})
	PhysicsServer3D.body_add_shape(body, shape, Transform3D())


## Meshes of a .glb by node name, without the editor's import.
static func glb(path: String) -> Dictionary:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var out := {}
	if doc.append_from_file(path, state) != OK:
		push_error("site: " + path)
		return out
	var root: Node = doc.generate_scene(state)
	for piece in root.find_children("*", "MeshInstance3D", true, false):
		out[String(piece.name)] = piece.mesh
	root.free()
	return out


func put(mesh: Mesh, frame: Transform3D, material: Material = null, reach := 0.0, shadow := true) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.mesh = mesh
	n.transform = frame
	n.material_override = material
	if reach > 0.0:
		n.visibility_range_end = reach
		n.visibility_range_end_margin = reach * 0.12
		n.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	if not shadow:
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	host.add_child(n)
	return n
