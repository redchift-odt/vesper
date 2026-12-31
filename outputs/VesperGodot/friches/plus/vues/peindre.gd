extends SceneTree
## Paints the pages of the notebook from the world itself:
## godot --path outputs/VesperGodot -s res://friches/plus/vues/peindre.gd -- <dossier> [page ...]
## For each page: <id>.webp (watercolour), <id>_trait.webp (pencil) and <id>.jpg (the plain view, not kept in the game).
## A page may be tried without touching pages.gd: nom=x,z,eye,yaw,pitch,fov,hour[,weather]

const Pages := preload("res://friches/plus/vues/pages.gd")


func _initialize() -> void:
	run.call_deferred()


func run() -> void:
	var a := OS.get_cmdline_user_args()
	var out := a[0]
	var todo := []
	for n in a.slice(1):
		if "=" in n:
			var v := n.get_slice("=", 1).split(",")
			todo.append({"id": n.get_slice("=", 0), "at": Vector2(float(v[0]), float(v[1])), "eye": float(v[2]), "yaw": float(v[3]),
				"pitch": float(v[4]), "fov": float(v[5]), "hour": float(v[6]), "weather": v[7] if v.size() > 7 else "clair"})
	for p in Pages.PAGES:
		if a.size() == 1 or p.id in a:
			todo.append(p)
	var w = load("res://friches/world.gd").new()
	root.add_child(w)
	await w.build(2)
	var cam := Camera3D.new()
	cam.near = 0.05
	cam.far = 3000
	root.add_child(cam)
	cam.current = true
	var layer := CanvasLayer.new()
	root.add_child(layer)
	var bath := ColorRect.new()
	bath.set_anchors_preset(Control.PRESET_FULL_RECT)
	bath.material = ShaderMaterial.new()
	bath.material.shader = preload("res://friches/plus/rendu.gdshader")
	layer.add_child(bath)
	for n in [w.fx.motes, w.fx.leaves, w.fx.giant_leaves]:      # no speck of dust on the paper
		if n:
			n.hide()
	for p in todo:
		var g := Vector3(p.at.x, 0, p.at.y)
		g.y = maxf(w.terrain.height(g.x, g.z), w.terrain.WATER)
		await w.prepare(g)
		cam.global_position = Pages.eye(p, w)
		cam.rotation = Vector3(deg_to_rad(p.pitch), deg_to_rad(p.yaw), 0.0)
		cam.fov = p.fov
		w.light.set_weather(p.get("weather", "clair"), true)
		w.light.set_hour(p.hour)
		w.light.running = false
		w.light.haze.position.y = cam.global_position.y + 6.0
		bath.hide()
		for i in 120:
			w.update_fx(cam, 1.0 / 60.0)
			await process_frame
		for style in [0, 1, 2]:
			bath.visible = style > 0
			bath.material.set_shader_parameter("style", style)
			bath.material.set_shader_parameter("border", 1.0)
			await process_frame
			await RenderingServer.frame_post_draw
			var img := root.get_viewport().get_texture().get_image()
			img.convert(Image.FORMAT_RGB8)
			if style == 0:
				img.save_jpg("%s/%s.jpg" % [out, p.id], 0.9)
			else:
				img.resize(1280, 720, Image.INTERPOLATE_LANCZOS)
				img.save_webp("%s/%s%s.webp" % [out, p.id, "" if style == 1 else "_trait"], true, 0.86)
	quit()
