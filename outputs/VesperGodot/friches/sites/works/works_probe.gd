extends "res://friches/sites/works/works_check.gd"
## Follows a flight of steps given as points and says where a body would be stopped: key file.txt (x y z, from the centre of the place)

func run() -> void:
	var args := OS.get_cmdline_user_args()
	capsule.radius = RADIUS
	capsule.height = HEIGHT
	fit.shape = capsule
	fit.margin = 0.0
	beam.hit_back_faces = true
	var data = load("res://friches/atlas.gd").new()
	data.open()
	world = load("res://friches/sites/preview.gd").new()
	root.add_child(world)
	world.open(data.places[args[0]].at, 60.0, 0)
	space = world.get_world_3d().direct_space_state
	var site = load("res://friches/sites/%s.gd" % args[0]).new()
	site.begin(world, world.atlas.places[args[0]])
	site.quick = true
	site.plan()
	await site.build()
	await physics_frame
	await physics_frame
	var before := Vector3.INF
	for l in FileAccess.get_file_as_string(args[1]).split("\n", false):
		var n := l.split_floats(" ", false)
		var p := Vector3(n[0] + site.place.at.x, n[1] + site.place.y, n[2] + site.place.at.y)
		var at := floors(p.x, p.z, p.y - 0.8, p.y + 0.8)
		var text := ""
		var stand := Vector3.INF
		for y in at:
			var q := Vector3(p.x, y, p.z)
			fit.transform = Transform3D(Basis(), q + Vector3(0, HEIGHT * 0.5 + 0.08, 0))
			var hits := space.collide_shape(fit, 6)
			text += " sol %.2f%s" % [y - site.place.y, "" if hits.is_empty() else " BLOQUÉ"]
			for i in range(0, hits.size(), 2):
				text += " %s" % local(site, hits[i])
			if stand == Vector3.INF and rest(q) != Vector3.INF:
				stand = rest(q)
		if stand != Vector3.INF and before != Vector3.INF and not passes(before, stand):
			text += " MARCHE REFUSÉE (%.2f)" % (stand.y - before.y)
		if stand != Vector3.INF:
			before = stand
		if stand == Vector3.INF or text.contains("REFUS"):
			print("  %s :%s" % [l, text if at.size() else " pas de sol"])
	quit()
