extends SceneTree
## Pictures of the places of the port, the steelworks and the moors in the true world, off screen.
## godot --path outputs/VesperGodot --position 9000,9000 --resolution 1600x900 -s res://friches/sites/works/works_world.gd -- <out dir> <key> args...
##   A key starts a new place; the views that follow it are measured from its centre.
##   view=x,y,z,tx,ty,tz,name   heights above the ground under each point (or the water)
##   abs=x,y,z,tx,ty,tz,name    heights above the centre of the place (or the sea)
##   from=v0,yaw,pitch,name     standing at high point 0, relic (r0) or service (tent, maps); yaw 0 = north, 90 = east
##   hour=18.5  weather=orage   for the views that follow       frames=45        cost: prints who is drawn

var world
var cam: Camera3D
var last := 0


func _initialize() -> void:
	run.call_deferred()


func _process(delta: float) -> bool:
	if world and cam:
		world.update_fx(cam, delta)
	return false


func run() -> void:
	var args := OS.get_cmdline_user_args()
	DirAccess.make_dir_recursive_absolute(args[0])
	var stage := Node3D.new()
	root.add_child(stage)
	var w = load("res://friches/world.gd").new()
	stage.add_child(w)
	if "closed" in args or "open" in args:                 # the brambles of the great bell
		w.set_meta("cloche", "closed" if "closed" in args else "open")
	w.build(2)
	w.light.running = false
	cam = Camera3D.new()
	cam.fov = 75.0
	cam.near = 0.05
	stage.add_child(cam)
	cam.current = true
	if "perf" in args:
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps = 0
	var site = null
	create_timer(260.0).timeout.connect(func() -> void:      # never hold the graphics card for nothing
		print("    slot abandon : trop long")
		quit(1))
	var frames := 45
	for a in args.slice(1):
		if a.begins_with("hour="):
			w.light.set_hour(float(a.substr(5)))
		elif a.begins_with("weather="):
			w.light.set_weather(a.substr(8), true)
		elif a.begins_with("probe="):
			var n: Node3D = site.get(a.substr(6))
			if n is GPUParticles3D:                               # where its living particles are
				print("  sonde ERROR ", n.global_position, " émet ", n.emitting, " visible ", n.is_visible_in_tree(), " nuage ", n.capture_aabb(), " nombre ", n.amount, " couches ", n.layers)
				continue
			print("  sonde ERROR ", n.global_transform, " visible ", n.is_visible_in_tree(), " enfants ", n.get_children().map(func(c) -> String: return "%s %s %s %s" % [c, c.visible, c.global_transform, c.get_aabb() if c is MeshInstance3D else ""]))
		elif a.begins_with("done="):                           # done=velodrome:best:21.5   as if the save remembered it
			var q := a.substr(5).split(":")
			w.sites.find(q[0]).kept()[q[1]] = float(q[2])
		elif a.begins_with("red="):                            # is it the matter, or are there no particles?
			var plain := StandardMaterial3D.new()
			plain.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			plain.albedo_color = Color.RED
			plain.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
			site.get(a.substr(4)).draw_pass_1.material = plain
		elif a.begins_with("puffs="):                          # the steam under several matters, side by side
			var o := a.substr(6).split(",")
			var text: String = load("res://friches/sites/works/bouffee.gdshader").code
			var i := 0
			for edit in [[], ["* melt", ""], ["diffuse_lambert_wrap", "unshaded"], ["COLOR.a * k * melt", "0.5"], ["MODELVIEW_NORMAL_MATRIX = mat3(MODELVIEW_MATRIX);", ""], ["NORMAL = ", "vec3 unused = "]]:
				var g: GPUParticles3D = site.breathe({"amount": 90, "life": 3.0, "way": Vector3.UP, "spread": 10.0, "speed": Vector2(1.5, 2.5), "damp": 0.5, "turn": 20.0, "quad": 1.2, "size": Vector2(0.7, 1.2), "grow": Vector2(0.3, 2.0),
					"colors": [Color(1, 1, 1, 0.0), Color(1, 1, 1, 0.5), Color(1, 1, 1, 0.0)]})
				var sh := Shader.new()
				sh.code = text.replace(edit[0], edit[1]) if edit else text
				g.draw_pass_1.material.shader = sh
				w.add_child(g)
				g.global_position = site.at(float(o[0]) + 3.0 * i, float(o[1]), 0.5)
				g.emitting = true
				i += 1
		elif a in ["slices", "perf", "closed", "open"]:
			pass
		elif a == "limit":
			limit()
		elif a.begins_with("frames="):
			frames = int(a.substr(7))
		elif a.begins_with("aim="):                            # what the telescope of the Coupole looks at
			site.lens.aim = site.lens.MARKS[int(a.substr(4))]
			await create_timer(2.4).timeout
		elif a.begins_with("wait="):
			await create_timer(float(a.substr(5))).timeout
		elif a.begins_with("act="):                            # what the hunter does there, then so many seconds
			var how := a.substr(4).split(",")
			var who := Nobody.new()
			who.cam = cam
			if site.key == "velodrome":                           # somebody runs just behind the bicycle
				who.runner = func() -> Vector3: return site.track(maxf(site.covered(maxf(site.ride, 0.0)) - 4.0, 0.0), 0.4).origin
			site.acts[int(how[0])].do.call(who)
			await create_timer(float(how[1])).timeout
		elif not a.contains("="):
			site = w.sites.find(a)
			cam.position = Vector3(site.place.at.x, 60, site.place.at.y)
			if "slices" in args and not site.built:           # as the game does it, over the frames
				site.trace = true
				w.sites.busy = true
				var t0 := Time.get_ticks_msec()
				site.clock = Time.get_ticks_usec()
				await site.build()
				site.slices.append((Time.get_ticks_usec() - site.clock) / 1000.0)
				w.sites.finish(site)
				var worst := 0.0
				for s: float in site.slices:
					worst = maxf(worst, s)
				print("    slot %s : %d tranches, la pire %.1f ms, %d au-delà de 5 ms, en %d ms" % [a, site.slices.size(), worst, Array(site.slices).filter(func(s: float) -> bool: return s > 5.0).size(), Time.get_ticks_msec() - t0])
				continue
			await w.prepare(cam.position)
			while not site.built:
				await process_frame
			world = w
		else:
			if site == null:
				print("    slot abandon : aucun lieu avant les vues")
				quit(1)
				return
			var v: PackedStringArray = a.get_slice("=", 1).split(",")
			var name := v[v.size() - 1]
			if a.begins_with("from="):
				var p := Vector3.ZERO
				if site.spots.has(v[0]):
					p = site.spots[v[0]]
				else:
					p = (site.vistas if v[0][0] == "v" else site.relics)[int(v[0].substr(1))].at
				var yaw := deg_to_rad(float(v[1]))
				var pitch := deg_to_rad(float(v[2]))
				cam.position = p + Vector3(0, 1.62, 0)
				cam.look_at(cam.position + Vector3(sin(yaw) * cos(pitch), sin(pitch), -cos(yaw) * cos(pitch)))
			else:
				var c: Vector2 = site.place.at
				var eye := c + Vector2(float(v[0]), float(v[2]))
				var target := c + Vector2(float(v[3]), float(v[5]))
				var flat := a.begins_with("abs=")
				cam.position = Vector3(eye.x, float(v[1]) + level(w, c if flat else eye), eye.y)
				cam.look_at(Vector3(target.x, float(v[4]) + level(w, c if flat else target), target.y))
			for i in frames:
				await process_frame
			if "perf" in args:                               # no picture: how long a frame lasts here
				var t1 := Time.get_ticks_usec()
				for i in 90:
					await process_frame
				var each := (Time.get_ticks_usec() - t1) / 90000.0
				print("    slot %s : %.1f ms, %d i/s" % [name, each, roundi(1000.0 / each)])
				continue
			root.get_texture().get_image().save_jpg(args[0].path_join(name + ".jpg"), 0.9)
			print("  %s : %.1f M triangles, %d appels" % [name, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
	quit()


## Who fills the buffer of instance uniforms (4096 instances in all by default).
func limit() -> void:
	var by := {}
	var total := 0
	for n: GeometryInstance3D in root.find_children("*", "GeometryInstance3D", true, false):
		var mats := [n.material_override]
		if n is MeshInstance3D and n.mesh:
			for s in n.mesh.get_surface_count():
				mats.append(n.get_active_material(s))
		var uses := false
		for m in mats:
			if m is ShaderMaterial and m.shader and m.shader.code.contains("instance uniform"):
				uses = true
		if uses:
			total += 1
			var p: Node = n
			while p.get_parent() and p.get_parent().get_parent() and p.get_parent().get_parent().get_parent() != root:
				p = p.get_parent()
			by[str(p.name)] = by.get(str(p.name), 0) + 1
	var keys := by.keys()
	keys.sort_custom(func(a, b) -> bool: return by[a] > by[b])
	print("  réserve d'instances : %d ; " % total, ", ".join(keys.slice(0, 14).map(func(k) -> String: return "%s %d" % [k, by[k]])))


func level(w, p: Vector2) -> float:
	return maxf(w.terrain.height(p.x, p.y), w.water_at(p.x, p.y))


## Stands for the game when a place is asked to act.
class Nobody extends RefCounted:
	var progress = null
	var hunting := false
	var beasts := []
	var input_enabled := true
	var cam: Camera3D
	var runner := Callable()            # where the hunter is, for the pictures of a race
	var fade_target := 0.0
	func later(_seconds: float, what: Callable) -> void:
		what.call()
	func set_playing(_on: bool) -> void:
		pass
	func is_small(_b) -> bool:
		return true
	func here() -> Vector3:
		return runner.call() if runner.is_valid() else (cam.global_position if cam else Vector3.ZERO)
	func vespers(at: Vector3) -> void:
		print("    slot vepres ", at)
	func sfx(name: String, _at := Vector3.INF, _db := 0.0) -> void:
		print("    slot son ", name)
	func notify(text: String, _tone := "") -> void:
		print("    slot note ", text)
	func bathe(_text := "") -> void:
		pass
	func shake(_k: float) -> void:
		pass
