extends RefCounted
## Everything of the great map that keeps up with the eye: the ground mesh, the land maps the grass
## reads, the ground cover, the water, the wild plants, and the short lists of trunks and grapple
## points the game looks through. The ground itself is solid everywhere from the start (terrain.gd).

const SHEET := 2048          # pixels of the land maps drawn around the eye
const SPAN := 256.0          # metres they cover; they repeat, so moving on only draws the new strip
const TILE := 16.0           # metres of a strip
const ROUND := 16            # tiles across
const CELL := 32.0           # metres, cells of the trunk and grapple point lists
const LEAP := 60.0           # a move longer than this in one frame is a journey, not a run

var world
var terrain
var flora
var cover
var wilds = preload("res://friches/wilds.gd").new()      # wild plants of the regions
var views: Array = []        # [SubViewport, Painter]
var readers: Array = []      # materials reading the land maps
var middle := Vector2i(99999, 99999)
var last := Vector3(INF, 0, INF)
var listed := Vector2(INF, INF)
var hooks := {}              # Vector2i -> Array[Vector3]: grapple points
var trunks := {}             # Vector2i -> Array[Vector3]: x, z, radius
var blooms := {}             # Vector2i -> Array[Vector3]: flower patches, for the butterflies
var primed := false


func setup(owner) -> void:
	world = owner
	terrain = owner.terrain
	flora = owner.flora
	cover = flora.cover
	wilds.flora = flora


# ---------------------------------------------------------------- land maps around the eye

## The graphics card draws what grows where, once for each new strip of land (see land_bake.gdshader).
func open_sheets(skin: Texture2DArray, materials: Array) -> void:
	readers = materials
	for part in 2:
		var m: ShaderMaterial = world.shader("land_bake")
		terrain.share(m)
		m.set_shader_parameter("skin", skin)
		m.set_shader_parameter("part", part)
		var painter := Painter.new()
		painter.material = m
		var view := SubViewport.new()
		view.name = "LandMap%d" % part
		view.size = Vector2i(SHEET, SHEET)
		view.disable_3d = true
		view.transparent_bg = true
		view.render_target_clear_mode = SubViewport.CLEAR_MODE_NEVER
		view.render_target_update_mode = SubViewport.UPDATE_DISABLED
		view.add_child(painter)
		world.add_child(view)
		views.append([view, painter])
		for g: ShaderMaterial in materials:
			g.set_shader_parameter(["map_a", "map_b"][part], view.get_texture())


func draw_sheets(eye: Vector3) -> void:
	var c := Vector2i((Vector2(eye.x, eye.z) / TILE).round())
	if c == middle or views.is_empty():
		return
	var half := ROUND / 2
	var pixels := SHEET / ROUND
	var fresh: Array[Rect2] = []
	for j in range(c.y - half, c.y + half):
		for i in range(c.x - half, c.x + half):
			if i >= middle.x - half and i < middle.x + half and j >= middle.y - half and j < middle.y + half:
				continue
			fresh.append(Rect2(posmod(i, ROUND) * pixels, posmod(j, ROUND) * pixels, pixels, pixels))
	middle = c
	var at := Vector2(c) * TILE
	for v in views:
		v[1].material.set_shader_parameter("land_center", at)
		v[1].paint(fresh)
		v[0].render_target_update_mode = SubViewport.UPDATE_ONCE
	for g: ShaderMaterial in readers:
		g.set_shader_parameter("land_center", at)


class Painter extends Node2D:
	var rects: Array[Rect2] = []
	var frame := -1

	## Strips asked for during the same frame are drawn together.
	func paint(list: Array[Rect2]) -> void:
		var now := Engine.get_process_frames()
		if now != frame:
			rects.clear()
			frame = now
		rects.append_array(list)
		queue_redraw()

	func _draw() -> void:
		for r in rects:
			draw_rect(r, Color.WHITE)


# ---------------------------------------------------------------- short lists for the game

static func cell(x: float, z: float) -> Vector2i:
	return Vector2i(floori(x / CELL), floori(z / CELL))


func file(store: Dictionary, x: float, z: float, v: Vector3) -> void:
	var key := cell(x, z)
	if not store.has(key):
		var list: Array[Vector3] = []
		store[key] = list
	store[key].append(v)


## Remember grapple points, flower patches (world positions) and trunks (x, z, radius).
func keep(points: Array, stems: Array, flowers := []) -> void:
	for p: Vector3 in points:
		file(hooks, p.x, p.z, p)
	for t: Vector3 in stems:
		file(trunks, t.x, t.y, t)
	for f: Vector3 in flowers:
		file(blooms, f.x, f.z, f)
	listed = Vector2(INF, INF)


## The game walks through world.anchors and flora.trees at every frame: only hand it what is near.
func list_near(eye: Vector3) -> void:
	var p := Vector2(eye.x, eye.z)
	if p.distance_squared_to(listed) < 256.0:
		return
	listed = p
	near(hooks, p, 72.0, world.anchors)
	near(trunks, p, 48.0, flora.trees)
	near(blooms, p, 60.0, flora.flower_spots)


func near(store: Dictionary, p: Vector2, reach: float, out: Array[Vector3]) -> void:
	out.clear()
	var a := cell(p.x - reach, p.y - reach)
	var b := cell(p.x + reach, p.y + reach)
	for j in range(a.y, b.y + 1):
		for i in range(a.x, b.x + 1):
			var list = store.get(Vector2i(i, j))
			if list != null:
				out.append_array(list)


# ---------------------------------------------------------------- every frame

func update(camera: Camera3D, _delta: float) -> void:
	var eye := camera.global_position
	var far := Vector2(eye.x - last.x, eye.z - last.z).length() > LEAP
	last = eye
	follow(eye, far)
	if far:
		if primed:
			world.ready_at.emit(eye)
		primed = true


## Bring everything to a point. at_once: finish now instead of a little every frame.
func follow(eye: Vector3, at_once := false) -> void:
	terrain.follow(eye)
	draw_sheets(eye)
	cover.follow(eye)
	list_near(eye)
	wilds.follow(eye, at_once)
