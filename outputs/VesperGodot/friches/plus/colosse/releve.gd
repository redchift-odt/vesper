extends SceneTree
## Reads the real valley for colosse_parcours.py: heights, tall trees, footprints, obstacles of the walkers.
## godot --headless --path outputs/VesperGodot -s res://friches/plus/colosse/releve.gd -- <folder>

func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var w = load("res://friches/world.gd").new()
	root.add_child(w)
	await w.build(0)
	var f := FileAccess.open(out + "/heights.f32", FileAccess.WRITE)
	f.store_buffer(w.terrain.heights.to_byte_array())
	f.close()
	var trees := []
	for s in 32 * 32:
		w.stream.wilds.each(s, func(kind, x, z, size, _yaw, _chance):
			if kind in w.flora.TALL or String(kind).begins_with("rock"):
				var t: Array = w.flora.tree_of(kind) if kind in w.flora.TALL else [kind, 1.0]
				var h: float = w.flora.TREES[t[0]].height * size * t[1] if w.flora.TREES.has(t[0]) else size * 2.0
				trees.append([kind, snappedf(x, 0.1), snappedf(z, 0.1), snappedf(h, 0.1)]))
	var corners := func(r: Rect2) -> Array: return [r.position.x, r.position.y, r.end.x, r.end.y]
	var places := []
	for s in w.sites.list:
		places.append({"key": s.key, "at": [s.place.at.x, s.place.at.y], "radius": s.place.radius, "rects": s.footprints.map(corners)})
	places.append({"key": "remains", "at": [0, 0], "radius": 0, "rects": w.remains.footprints.map(corners)})
	var trunks := []
	for t in w.stream.trunks.values():
		for v in t:
			trunks.append([v.x, v.y, v.z])
	keep(out + "/world.json", {"trees": trees, "places": places, "trunks": trunks, "town": w.ruins.footprints.map(corners)})
	var discs := []
	for q in w.nav.discs:
		discs.append([q[0], q[1], q[2]])
	if w.hamlets:
		for q in w.hamlets.anchors:            # heads of the telegraph poles
			discs.append([q.x, q.z, 0.3])
	keep(out + "/discs.json", discs)
	print("relevé : %d arbres, %d lieux, %d troncs, %d obstacles" % [trees.size(), places.size(), trunks.size(), discs.size()])
	quit()


func keep(path: String, what) -> void:
	FileAccess.open(path, FileAccess.WRITE).store_string(JSON.stringify(what))
