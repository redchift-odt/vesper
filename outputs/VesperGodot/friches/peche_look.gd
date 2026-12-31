extends SceneTree
## Contact sheets of the fish and of the rod, in a neutral light.
##   godot --path outputs/VesperGodot --position 9000,9000 --resolution 1280x720 -s res://friches/peche_look.gd -- <dir> <keys|all> [turn=0] [near=1] [dusk]
## One picture per fish, seen from its side.

const Fish := preload("res://friches/plus/peche/poissons.gd")
const Table := preload("res://friches/plus/peche/table.gd")


func _initialize() -> void:
	call_deferred("run")


func studio(dusk: bool) -> void:
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	var sky := Sky.new()
	var mat := ProceduralSkyMaterial.new()
	mat.sky_top_color = Color(0.32, 0.46, 0.66) if not dusk else Color(0.03, 0.04, 0.08)
	mat.sky_horizon_color = Color(0.82, 0.84, 0.80) if not dusk else Color(0.10, 0.10, 0.13)
	mat.ground_horizon_color = Color(0.50, 0.50, 0.40) if not dusk else Color(0.05, 0.05, 0.05)
	mat.ground_bottom_color = Color(0.26, 0.27, 0.22) if not dusk else Color(0.02, 0.02, 0.02)
	sky.sky_material = mat
	env.environment.background_mode = Environment.BG_SKY
	env.environment.sky = sky
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.environment.glow_enabled = true
	env.environment.glow_intensity = 0.4
	root.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-46, -28, 0)
	sun.light_color = Color(1.0, 0.94, 0.85) if not dusk else Color(0.5, 0.6, 0.9)
	sun.light_energy = 2.4 if not dusk else 0.15
	sun.shadow_enabled = true
	root.add_child(sun)
	RenderingServer.global_shader_parameter_set("night", 1.0 if dusk else 0.0)


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var opt := {"turn": "0", "near": "1", "lift": "0.10"}
	for a in args.slice(2):
		var q := a.split("=")
		opt[q[0]] = q[1] if q.size() > 1 else "1"
	studio(opt.has("dusk"))
	var cam := Camera3D.new()
	cam.fov = 30
	cam.near = 0.01
	root.add_child(cam)
	cam.current = true
	DirAccess.make_dir_recursive_absolute(args[0])
	var keys: Array = Table.LOOKS.keys() if args[1] == "all" else Array(args[1].split(","))
	var made := []
	for key: String in keys:
		var t := Time.get_ticks_usec()
		var f := Fish.fish(key)
		root.add_child(f)
		var arrays := 0
		for s in f.mesh.get_surface_count():
			arrays += (f.mesh as ArrayMesh).surface_get_array_index_len(s) / 3
		print("poisson %s : %.0f ms, %d triangles" % [key, (Time.get_ticks_usec() - t) / 1000.0, arrays])
		Fish.put(f, "swim", 0.25)
		Fish.put(f, "beat", 1.0)
		var disc: bool = Table.LOOKS[key].get("disc", false)
		# Its left side to the eye, head to the left.
		var yaw := deg_to_rad(float(opt.turn))
		var from := Vector3(1.95 * cos(yaw), float(opt.lift) * 2.0 if not disc else 1.7, 1.95 * sin(yaw)) / float(opt.near)
		var aim := Vector3(0, 0, 0 if float(opt.near) < 1.5 else -0.28)
		f.visible = true
		cam.look_at_from_position(aim + from, aim, Vector3.UP)
		for i in (8 if made.is_empty() else 4):
			await process_frame
		await RenderingServer.frame_post_draw
		var im := root.get_texture().get_image()
		im.save_jpg(args[0].path_join(key + ("" if opt.near == "1" else "_pres") + ("_nuit" if opt.has("dusk") else "") + ".jpg"), 0.92)
		made.append(key)
		f.queue_free()
	quit()
