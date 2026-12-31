extends SceneTree
## Pictures of one or several places of the great map, alone on their piece of land.
## godot --path outputs/VesperGodot --position 9000,9000 --resolution 1600x900 -s res://friches/site_check.gd -- <out dir> <key> [key...] [view=x,y,z,tx,ty,tz,name ...] [hour=18.5] [reach=220]
##   view: eye and target as offsets from the centre of the first place (x east, z south), y above the ground.
##   Without any view: four sides at eye level and one from above. Also prints building time and triangle count.

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var out := args[0]
	DirAccess.make_dir_recursive_absolute(out)
	var keys: Array = []
	var views: Array = []
	var reach := 220.0
	var hour := -1.0
	for a in args.slice(1):
		if a.begins_with("view="):
			views.append(a.substr(5).split(","))
		elif a.begins_with("reach="):
			reach = float(a.substr(6))
		elif a.begins_with("hour="):
			hour = float(a.substr(5))
		else:
			keys.append(a)
	var data = preload("res://friches/atlas.gd").new()
	data.open()
	var center: Vector2 = data.places[keys[0]].at if data.places.has(keys[0]) else Vector2.ZERO
	var world = load("res://friches/sites/preview.gd").new()
	root.add_child(world)
	world.open(center, reach)
	if hour >= 0.0 and world.light.has_method("set_hour"):
		world.light.set_hour(hour)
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
	var cam := Camera3D.new()
	cam.fov = 75.0
	cam.far = 3000.0
	root.add_child(cam)
	cam.current = true
	if views.is_empty():
		var r: float = maxf(world.atlas.places[keys[0]].radius, 24.0) * 1.15 if world.atlas.places.has(keys[0]) else 40.0
		for v in [["0", "1.7", str(r), "0", "4", "0", "sud"], ["0", "1.7", str(-r), "0", "4", "0", "nord"], [str(r), "1.7", "0", "0", "4", "0", "est"], [str(-r), "1.7", "0", "0", "4", "0", "ouest"], [str(r * 0.8), str(r * 0.75), str(r * 0.9), "0", "2", "0", "haut"]]:
			views.append(PackedStringArray(v))
	for v in views:
		var eye := Vector2(float(v[0]), float(v[2])) + center
		var target := Vector2(float(v[3]), float(v[5])) + center
		cam.global_position = Vector3(eye.x, maxf(world.atlas.height(eye.x, eye.y), world.atlas.WATER) + float(v[1]), eye.y)
		cam.look_at(Vector3(target.x, world.atlas.height(target.x, target.y) + float(v[4]), target.y))
		for i in 45:
			for s in sites:
				s.update(cam, 1.0 / 60.0)
			await process_frame
		var image := root.get_texture().get_image()
		image.save_jpg(out.path_join(v[6] + ".jpg"), 0.9)
		print("  %s : %.1f M triangles, %d appels" % [v[6], RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
	quit()
