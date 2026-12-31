extends SceneTree
## Pictures of a place of the port, the steelworks or the moors, alone on its piece of land but with its true
## plants (flora.gd): ivy, trees, roof gardens, and a rough meadow around.
## godot --path outputs/VesperGodot --position 9000,9000 --resolution 1600x900 -s res://friches/sites/works/works_view.gd -- <out dir> <key> [key ...]
##   view=x,y,z,tx,ty,tz,name    eye and target from the centre of the first place, y above the ground under each
##   abs=x,y,z,tx,ty,tz,name     the same, y above the ground of the centre (or the sea)
##   from=v0,yaw,pitch,name      standing at high point 0 (v0, v1...), relic (r0) or service (tent, maps); yaw 0 = north, 90 = east
##   hour=18.5  weather=pluie  bare (no plants)  meadow=70 (radius)  frames=45

const Preview := preload("res://friches/sites/preview.gd")


var detail := false


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var out := args[0]
	DirAccess.make_dir_recursive_absolute(out)
	var keys := []
	var views := []
	var hour := -1.0
	var weather := ""
	var bare := false
	var meadow := 70.0
	var frames := 45
	for a in args.slice(1):
		if a.begins_with("view=") or a.begins_with("abs="):
			var v: Array = Array(a.get_slice("=", 1).split(","))
			v.append(a.begins_with("abs="))
			views.append(v)
		elif a.begins_with("from="):
			views.append(Array(a.substr(5).split(",")))
		elif a.begins_with("hour="):
			hour = float(a.substr(5))
		elif a.begins_with("weather="):
			weather = a.substr(8)
		elif a.begins_with("meadow="):
			meadow = float(a.substr(7))
		elif a.begins_with("frames="):
			frames = int(a.substr(7))
		elif a == "census":
			detail = true
		elif a == "bare":
			bare = true
		else:
			keys.append(a)
	var data = preload("res://friches/atlas.gd").new()
	data.open()
	var center: Vector2 = data.places[keys[0]].at
	var world := Preview.new()
	root.add_child(world)
	world.open(center, 220.0)
	world.light.running = false
	if weather:
		world.light.set_weather(weather, true)
	if hour >= 0.0:
		world.light.set_hour(hour)
	var stage := Stage.new()
	if not bare:
		stage.preview = world
		stage.terrain.atlas = world.atlas
		var flora = load("res://friches/flora.gd").new()
		flora.setup(stage)
		world.flora = flora
	var sites := []
	for key in keys:
		var site = load("res://friches/sites/%s.gd" % key).new()
		site.begin(world, world.atlas.places[key])
		site.plan()
		site.far(site.host)
		var t := Time.get_ticks_usec()
		site.quick = true
		await site.build()
		print("%s : %.0f ms, %d prises, %d murs à grimper, services %s" % [key, (Time.get_ticks_usec() - t) / 1000.0, site.anchors.size(), site.climb_walls.size(), site.spots.keys()])
		sites.append(site)
	if not bare and meadow > 0.0:
		grow(world, sites, center, meadow)
	var cam := Camera3D.new()
	cam.fov = 75.0
	cam.far = 3000.0
	root.add_child(cam)
	cam.current = true
	var level: float = maxf(world.atlas.height(center.x, center.y), world.atlas.WATER)
	for v in views:
		if v.size() == 4:
			await stand(cam, sites[0], v, frames, out)
			continue
		var eye := Vector2(float(v[0]), float(v[2])) + center
		var target := Vector2(float(v[3]), float(v[5])) + center
		var flat: bool = v[7]
		cam.global_position = Vector3(eye.x, float(v[1]) + (level if flat else maxf(world.atlas.height(eye.x, eye.y), world.atlas.WATER)), eye.y)
		cam.look_at(Vector3(target.x, float(v[4]) + (level if flat else world.atlas.height(target.x, target.y)), target.y))
		await shoot(cam, sites, frames, out, v[6])
	quit()


func shoot(cam: Camera3D, sites: Array, frames: int, out: String, name: String) -> void:
	for i in frames:
		for s in sites:
			s.update(cam, 1.0 / 60.0)
		await process_frame
	root.get_texture().get_image().save_jpg(out.path_join(name + ".jpg"), 0.9)
	if detail:
		census(cam)
	print("  %s : %.1f M triangles, %d appels" % [name, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])


## Who is drawn: triangles and calls per kind of plant and per model, from the visibility ranges.
func census(cam: Camera3D) -> void:
	var sums := {}
	for n in root.find_children("*", "GeometryInstance3D", true, false):
		var mesh: Mesh = n.multimesh.mesh if n is MultiMeshInstance3D else (n.mesh if n is MeshInstance3D else null)
		if mesh == null or not n.is_visible_in_tree():
			continue
		var box: AABB = n.global_transform * n.get_aabb()
		var d := cam.global_position.distance_to(box.get_center())
		if (n.visibility_range_end > 0.0 and d > n.visibility_range_end) or d < n.visibility_range_begin:
			continue
		var tris := 0
		for s in mesh.get_surface_count():
			tris += (mesh.surface_get_array_index_len(s) if mesh is ArrayMesh else 2) / 3
		var count: int = n.multimesh.instance_count if n is MultiMeshInstance3D else 1
		var key: String = n.get_meta("plant") if n.has_meta("plant") else n.get_class()
		if n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			key += " ombre"
		var seen := cam.is_position_behind(box.get_center()) == false
		var s: Array = sums.get(key, [0, 0, 0, 0])
		sums[key] = [s[0] + tris * count, s[1] + mesh.get_surface_count(), s[2] + (mesh.get_surface_count() if seen else 0), s[3] + (mesh.get_surface_count() if n.cast_shadow != 0 else 0)]
	var keys := sums.keys()
	keys.sort_custom(func(a, b) -> bool: return sums[a][0] > sums[b][0])
	for k in keys.slice(0, 16):
		print("    %s : %.2f M, %d surfaces, %d devant, %d d'ombre" % [k, sums[k][0] / 1e6, sums[k][1], sums[k][2], sums[k][3]])


func stand(cam: Camera3D, site, v: Array, frames: int, out: String) -> void:
	var p := Vector3.ZERO
	var which: String = v[0]
	if site.spots.has(which):
		p = site.spots[which]
	else:
		p = (site.vistas if which[0] == "v" else site.relics)[int(which.substr(1))].at
	cam.global_position = p + Vector3(0, 1.62, 0)
	var yaw := deg_to_rad(float(v[1]))
	var pitch := deg_to_rad(float(v[2]))
	cam.look_at(cam.global_position + Vector3(sin(yaw) * cos(pitch), sin(pitch), -cos(yaw) * cos(pitch)))
	await shoot(cam, [site], frames, out, v[3])


## Tufts and bushes on the open ground, so that the walls do not stand on a billiard table.
func grow(world, sites: Array, center: Vector2, reach: float) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for i in int(reach * reach * 1.1):
		var p := center + Vector2.from_angle(rng.randf() * TAU) * reach * sqrt(rng.randf())
		var y: float = world.atlas.height(p.x, p.y)
		if y < world.atlas.WATER + 0.3 or world.atlas.normal(p.x, p.y).y < 0.75:
			continue
		var taken := false
		var short := 1.0
		for s in sites:
			for r: Rect2 in s.footprints:
				taken = taken or r.has_point(p)
			for c in s.clearings:
				if Vector2(c[0].x, c[0].y).distance_to(p) < c[0].z:
					short = minf(short, 1.0 - c[1] * 0.75)
		if taken or rng.randf() > short + 0.25:
			continue
		if rng.randf() < 0.012 * short:
			world.flora.bush(Vector3(p.x, y - 0.05, p.y), rng.randf_range(0.5, 1.0))
		else:
			world.flora.add("roof_grass", world.flora.upright(Vector3(p.x, y - 0.02, p.y), rng.randf_range(0.7, 1.6) * lerpf(0.55, 1.0, short)))
	world.flora.flush(world)


## What flora.gd expects of the world.
class Stage extends RefCounted:
	var preview
	var terrain := Soil.new()
	var batch = preload("res://friches/batch.gd").new()
	var quality := 2
	var stream = Stream.new()

	func shader(name: String) -> ShaderMaterial:
		return preview.shader(name)

	func solid(_c: Vector3, _b: Basis, _s: Vector3) -> void:
		pass


class Stream extends RefCounted:
	var wilds = Wilds.new()


class Wilds extends RefCounted:
	func read_seeds() -> void:
		pass


class Soil extends RefCounted:
	const TEX := "res://friches/tex/ground/"
	const LAYERS := ["asphalt", "plates", "pavers", "cobble", "meadow", "path", "leaves", "mud", "moss", "rock"]
	const LAKE := Vector2(9000, 9000)
	const WATER := -1.6
	var atlas
	var single := {}

	func height(x: float, z: float) -> float:
		return atlas.height(x, z)

	func normal(x: float, z: float) -> Vector3:
		return atlas.normal(x, z)

	func share(_m: ShaderMaterial) -> void:
		pass

	func layer_texture(name: String, images: Dictionary) -> Texture2D:
		if not single.has(name):
			single[name] = ImageTexture.create_from_image(images[TEX + name + ".webp"])
		return single[name]
