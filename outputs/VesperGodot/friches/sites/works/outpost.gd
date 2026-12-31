extends "res://friches/sites/works/place.gd"
## A place where hunters live: fire, tent, map table, lamps. The flames, embers and lamps are those of the
## camp (camp.gd, used here as a box of tools), so that every fire of the country burns the same way.

var kit                           # camp.gd: flame(), ember_bed(), rising(), lamp(), update()
var nursery := Node3D.new()


func begin(owner, data: Dictionary) -> void:
	super(owner, data)
	kit = load("res://friches/camp.gd").new()
	kit.world = Stage.new(owner, skins)
	# Sparks and smoke are slow to prepare: they are made while the game loads, and wait for the fire.
	kit.root = nursery
	kit.rising(Vector3.ZERO, 2 if owner.get("quality") == null else int(owner.quality))
	kit.root = host
	kit.rng.seed = hash(key) + 1
	kit.flicker.frequency = 2.0


## A model of the camp (canvas, blankets, logs) with its collisions; returns its frame.
func camp(name: String, frame: Transform3D, blocks := true, reach := 160.0) -> Transform3D:
	var mesh: ArrayMesh = kit.world.ruins.model(name)
	var node := MeshInstance3D.new()
	node.mesh = mesh
	for s in mesh.get_surface_count():
		node.set_surface_override_material(s, skins.material(mesh.surface_get_name(s)))
	node.transform = frame
	node.visibility_range_end = reach
	node.visibility_range_end_margin = reach * 0.12
	node.visibility_range_fade_mode = GeometryInstance3D.VISIBILITY_RANGE_FADE_SELF
	host.add_child(node)
	if blocks and mesh.has_meta("solid"):
		hull(mesh.get_meta("solid"), frame)
	return frame


## The fire, with its tripod and pot.
func fire(frame: Transform3D, pot := true) -> void:
	thing("foyer", frame)
	if pot:
		camp("trepied", frame, false)
		thing("marmite", frame, Vector3(0, 0.70, 0), 30.0)
	await breath()
	solid(frame.origin + Vector3(0, 0.25, 0), frame.basis, Vector3(1.6, 0.5, 1.6))
	await breath()
	kit.ember_bed(frame * Vector3(0, 0.16, 0), 0.42)
	await breath()
	kit.flame(frame * Vector3(0, 0.12, 0), 1.0, 1.25, 2.3)
	await breath()
	kit.flame(frame * Vector3(0.14, 0.10, -0.1), 0.7, 0.85, 2.0)
	await breath()
	kit.fire_light = lamp(frame.origin + Vector3(0, 0.75, 0), Color(1.0, 0.55, 0.25), 2.6, 9.0, int(world.quality) >= 2)
	for n: Node3D in nursery.get_children():
		nursery.remove_child(n)
		host.add_child(n)
		n.position += frame.origin
	nursery.free()


## A tent and what a hunter keeps in it. It opens towards +z of the frame.
func shelter(frame: Transform3D) -> void:
	camp("tente", frame)
	thing("lit_camp", frame, Vector3(-1.35, 0.02, -0.9), 90.0, 0.9, 60.0)
	thing("caisse_a", frame, Vector3(1.45, 0.02, -1.7), 82.0, 1.0, 60.0)
	thing("panier", frame, Vector3(1.5, 0.02, -0.7), 30.0, 0.0, 60.0)
	thing("valise", frame, Vector3(-0.4, 0.02, -2.2), 8.0, 0.0, 60.0)
	camp("couchage", frame * Transform3D(Basis(Vector3.UP, 1.4), Vector3(1.35, 0.02, 0.3)), false, 60.0)
	lantern(frame * Vector3(0, 1.98, 0.5), 25.0)
	spots.tent = frame * Vector3(0, 0, 4.0)


## Table with the great map: the hunter stands on its +z side.
func maps(frame: Transform3D) -> void:
	await piece("table_cartes", frame, {"moss": 0.0, "rust": 0.4, "plants": false})
	thing("lanterne", frame, Vector3(-0.78, 0.845, -0.3), 25.0, 0.0, 60.0)
	kit.lantern_lights.append(lamp(frame * Vector3(-0.78, 1.15, -0.25), Color(1.0, 0.72, 0.42), 0.6, 3.6))
	thing("tabouret", frame, Vector3(0.75, 0, 0.85), 40.0, 0.0, 60.0)
	spots.maps = frame * Vector3(0, 0.05, 1.15)


## Hanging wooden lantern (p = its foot), lit at every hour.
func lantern(p: Vector3, degrees := 0.0, energy := 0.9, reach := 4.6) -> void:
	thing("lanterne_bois", Transform3D(Basis(), p), Vector3.ZERO, degrees, 0.0, 80.0)
	kit.lantern_lights.append(lamp(p - Vector3(0, 0.12, 0), Color(1.0, 0.70, 0.40), energy, reach))


## Rope with lanterns from a to b.
func garland(a: Vector3, b: Vector3, sag: float, lanterns: int) -> void:
	var before := a
	for k in range(1, 13):
		var t := k / 12.0
		var p := a.lerp(b, t) - Vector3(0, sag * 4.0 * t * (1.0 - t), 0)
		kit.pole(before, p, 0.009)
		before = p
	for k in lanterns:
		var t := (k + 1.0) / (lanterns + 1.0)
		lantern(a.lerp(b, t) - Vector3(0, sag * 4.0 * t * (1.0 - t) + 0.42, 0), rng.randf() * 360.0, 0.55, 3.8)


## Nobody sees embers from the next valley.
func settle() -> void:
	await super()
	for n in host.get_children():
		if n is GPUParticles3D:
			n.visibility_range_end = 150.0


func update(camera: Camera3D, delta: float) -> void:
	super(camera, delta)
	if built:
		kit.update(delta)


## What camp.gd asks of the world, whether it is the great one or the preview.
class Stage extends RefCounted:
	var owner
	var ruins

	func _init(world, skins) -> void:
		owner = world
		var full = world.get("ruins")
		ruins = full if full else Shelf.new(skins.walls())

	func shader(name: String) -> ShaderMaterial:
		return owner.shader(name)


class Shelf extends RefCounted:
	var masonry: ShaderMaterial
	var meshes := {}

	func _init(walls: ShaderMaterial) -> void:
		masonry = walls

	func model(name: String) -> ArrayMesh:
		if not meshes.has(name):
			meshes[name] = load("res://friches/models/props/" + name + ".res")
		return meshes[name]
