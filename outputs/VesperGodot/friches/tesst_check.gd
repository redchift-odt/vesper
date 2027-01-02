extends SceneTree
## Run with --path outputs/VesperGodot --script res://friches/tesst_check.gd
## The game automatically isolates saves when launched via a SceneTree script.
var game

func _initialize() -> void:
	call_deferred("run")

func key(code: Key) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.pressed = true
	game.menu_input(event)

func shot(file: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_jpg(ProjectSettings.globalize_path("res://../../" + file + ".jpg"), 0.95)

func run() -> void:
	game = load("res://friches/friches.tscn").instantiate()
	# Skip the first-flight cinematic so the normal hunt HUD is active.
	game.auto["shot"] = "tesst.jpg"
	game.auto["after"] = "3600"
	root.add_child(game)
	while not game.is_processing():
		await process_frame
	await create_timer(1.6).timeout
	key(KEY_ENTER)
	assert(game.menu == "heroes")
	key(KEY_RIGHT)
	key(KEY_ESCAPE)
	assert(game.menu == "title" and game.progress.class_index == 0)
	key(KEY_ENTER)
	for i in game.classes.size():
		if i: key(KEY_RIGHT)
		for frame in 3: await process_frame
		assert(game.hud.hot.size() == game.classes.size())
		assert(game.hud.index == i)
		assert(game.hud.pick(game.hud.hot[i][0].get_center()) == i)
		if i == 3: await shot("tesst-selection")
	key(KEY_ENTER)
	assert(game.menu == "" and game.player.class_index == 5 and game.progress.class_index == 5)
	print("SELECTION PASS")
	var q: Dictionary = game.progress.QUESTS[0]
	await game.world.prepare(game.zone_center(q.zone))
	game.start_quest(q)
	var beast = game.target
	for i in 16:
		var dir := Vector3.FORWARD.rotated(Vector3.UP, TAU * i / 16.0)
		var spot: Vector3 = game.ground(Vector2(beast.position.x + dir.x * 17, beast.position.z + dir.z * 17))
		game.player.spawn_at(spot, atan2(dir.x, dir.z))
		await physics_frame
		await process_frame
		if game.hud.boss_anchor(beast, game.cam).is_finite(): break
	beast.hp = beast.max_hp * 0.63
	game.hud.banner.clear()
	await create_timer(0.35).timeout
	assert(not game.plus.holds())
	await shot("tesst-chasse")
	assert(game.hud.boss_anchor(beast, game.cam).is_finite())
	game.cam.rotate_y(PI)
	assert(not game.hud.boss_anchor(beast, game.cam).is_finite())
	print("BOSS PASS")
	quit()
