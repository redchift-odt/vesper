extends SceneTree
## Where the long slices of build() are spent: key...
func _initialize() -> void:
	run.call_deferred()
func run() -> void:
	for key in OS.get_cmdline_user_args():
		var data = load("res://friches/atlas.gd").new()
		data.open()
		var world = load("res://friches/sites/preview.gd").new()
		root.add_child(world)
		world.open(data.places[key].at, 60.0, 0)
		var site = load("res://friches/sites/%s.gd" % key).new()
		site.begin(world, world.atlas.places[key])
		site.plan()
		site.far(site.host)
		for skin in ["steel", "wall", "glass", "cloth"]:
			site.skins.material(skin)
		site.skins.props()
		await process_frame
		var first = load("res://friches/sites/%s.gd" % key).new()
		first.begin(world, world.atlas.places[key])
		first.quick = true
		first.plan()
		await first.build()
		await process_frame
		site.trace = true
		site.clock = Time.get_ticks_usec()
		await site.build()
		print(key, " fin ", (Time.get_ticks_usec() - site.clock) / 1000.0)
	quit()
