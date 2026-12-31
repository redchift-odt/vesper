extends SceneTree
## Paints the plates of the notebook of fish from their real models (run again when a fish changes):
##   godot --path outputs/VesperGodot --position 9000,9000 --audio-driver Dummy -s <this file> -- <keys|all> [out=<dir>]
## -> friches/plus/peche/planches/<fish>.webp, 768 x 384, transparent.

const Fish := preload("res://friches/plus/peche/poissons.gd")
const Table := preload("res://friches/plus/peche/table.gd")
const SIZE := Vector2i(1536, 768)
const WET := {"refuge": "8fb3a8", "riviere": "86aebd", "serres": "9db98a", "carriere": "6fb7b8", "azur": "7f9fc4"}


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var args := OS.get_cmdline_user_args()
	var out := "res://friches/plus/peche/planches"
	for a in args:
		if a.begins_with("out="):
			out = a.trim_prefix("out=")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(out))
	RenderingServer.global_shader_parameter_set("night", 0.0)
	var set_ := SubViewport.new()
	set_.size = SIZE
	set_.own_world_3d = true
	set_.transparent_bg = true
	set_.msaa_3d = Viewport.MSAA_8X
	set_.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(set_)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0, 0, 0, 0)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.95, 0.96, 1.0)
	env.environment.ambient_light_energy = 1.0
	env.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	set_.add_child(env)
	for l in [[Vector3(-58, -60, 0), 2.6, Color(1.0, 0.96, 0.88)], [Vector3(-10, -120, 0), 0.7, Color(0.85, 0.92, 1.0)]]:
		var sun := DirectionalLight3D.new()
		sun.rotation_degrees = l[0]
		sun.light_energy = l[1]
		sun.light_color = l[2]
		set_.add_child(sun)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.near = 0.01
	set_.add_child(cam)
	cam.current = true
	var desk := SubViewport.new()
	desk.size = SIZE
	desk.transparent_bg = true
	desk.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(desk)
	var page := ColorRect.new()
	page.size = Vector2(SIZE)
	page.material = ShaderMaterial.new()
	page.material.shader = load(get_script().resource_path.get_base_dir().path_join("peche_planche.gdshader"))
	desk.add_child(page)
	var keys: Array = Table.LOOKS.keys() if args[0] == "all" else Array(args[0].split(","))
	for key: String in keys:
		var f := Fish.fish(key)
		set_.add_child(f)
		Fish.put(f, "swim", 0.35)
		Fish.put(f, "beat", 1.0 if not Table.LOOKS[key].get("long", false) else 2.2)
		var box := f.get_aabb()
		var disc: bool = Table.LOOKS[key].get("disc", false)
		var aim := Vector3(0, (box.position.y + box.end.y) * 0.5, 0.0)
		var from := Vector3(3.0, 0.35, 0.25)
		var tall := maxf(box.size.y * 1.06, 1.14 * 0.5)
		if disc:                       # a ray is drawn from above
			aim = Vector3.ZERO
			from = Vector3(0.9, 3.0, 0.0)
			tall = maxf(box.size.x * 1.02, 0.57)
		cam.size = tall
		cam.look_at_from_position(aim + from, aim, Vector3.UP)
		for i in 6:
			await process_frame
		await RenderingServer.frame_post_draw
		var raw := set_.get_texture().get_image()
		raw.convert(Image.FORMAT_RGBA8)
		raw.generate_mipmaps()
		page.material.set_shader_parameter("shot", ImageTexture.create_from_image(raw))
		page.material.set_shader_parameter("wet", Color(WET[Table.find(key).where[0]]))
		page.material.set_shader_parameter("seed", float(hash(key) % 97))
		for i in 3:
			await process_frame
		await RenderingServer.frame_post_draw
		var im := desk.get_texture().get_image()
		im.convert(Image.FORMAT_RGBA8)
		im.resize(SIZE.x / 2, SIZE.y / 2, Image.INTERPOLATE_LANCZOS)
		im.save_webp(out.path_join(key + ".webp"), true, 0.88)
		# The same on the paper of the notebook, to look at it.
		var sheet := Image.create(SIZE.x / 2, SIZE.y / 2, false, Image.FORMAT_RGBA8)
		sheet.fill(Color("efe5cc"))
		sheet.blend_rect(im, Rect2i(Vector2i.ZERO, SIZE / 2), Vector2i.ZERO)
		if OS.has_environment("SHEETS"):
			sheet.convert(Image.FORMAT_RGB8)
			sheet.save_jpg(OS.get_environment("SHEETS").path_join(key + ".jpg"), 0.92)
		print("planche ", key)
		f.queue_free()
		await process_frame
	quit()
