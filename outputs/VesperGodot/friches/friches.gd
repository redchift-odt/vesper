extends Node3D
## Les Friches — first-person monster hunting in the overgrown ruins of the old city.
## Keeps Vesper's heroes (classes and their first-person weapons) and its shop items (now
## talismans forged from trophies). Game loop: title, camp, hunt board, hunts, gathering,
## relics, vistas, carving, forge, satchel and saving. Modules (player, classes, beast,
## species, audio) are loaded when present; see CONTRAT.md.
##
## Command line (after "--"): play · quest=q0 · menu=forge · class=2 · at=x,z,yaw,pitch (degrees) · near=<m> (with quest)
## hour=<0..24> · weather=clair|voile|brume|pluie|orage · go=<place key> · shot=<file.jpg> · after=<s>

const Pix := preload("res://friches/pix.gd")
const Tune := preload("res://friches/tune.gd")
const PLAYER_PATH := "res://friches/player.gd"
const CLASSES_PATH := "res://friches/classes.gd"
const BEAST_PATH := "res://friches/beast.gd"
const SPECIES_PATH := "res://friches/species.gd"
const AUDIO_PATH := "res://friches/audio.gd"
const FALLBACK_SPECIES := {
	0: {"id": 0, "name": "Broussard", "title": "Bête de mousse", "zone": "plaza"},
	1: {"id": 1, "name": "Verrelame", "title": "Fauve de verre", "zone": "court"},
	2: {"id": 2, "name": "Couronne-Ronce", "title": "Cerf ancestral", "zone": "viaduct"},
	3: {"id": 3, "name": "Vouivre des toits", "title": "Volante d’orage", "zone": "lake"},
	4: {"id": 4, "name": "Mange-Pierre", "title": "Fouisseur cuirassé", "zone": "viaduct"},
}
const COMBAT_STATES := ["alert", "combat", "attack", "flinch", "topple"]
const Village := preload("res://friches/village.gd")
## Services: words of the prompt and distance at which they can be used.
const SERVICES := {
	"board": ["Tableau des chasses", 3.0], "forge": ["Forge · talismans et armes", 3.0],
	"chest": ["Réserves et sacoche", 2.6], "tent": ["Se reposer", 3.2],
	"rack": ["Râtelier des classes", 2.8], "kitchen": ["S’attabler à l’auberge", 3.0],
	"herbs": ["Échoppe de l’herboriste", 3.0], "maps": ["Table des cartes · voyager", 3.0],
	"library": ["Relire les récits trouvés", 3.0],
}
const VISTA_RADIUS := 7.0

var world = preload("res://friches/world.gd").new()
var progress = preload("res://friches/progress.gd").new()
var hud = preload("res://friches/hud.gd").new()
var journey = preload("res://friches/journey.gd").new()
var bells = preload("res://friches/vespers.gd").new()
var guide = preload("res://friches/guide.gd").new()
var fauna = preload("res://friches/fauna.gd").new()
var plus = preload("res://friches/plus.gd").new()
var talking := {}                  # {who, line, errand, step}
var player = null
var audio = null
var cam: Camera3D
var title_cam := Camera3D.new()
var beasts: Array = []
var target = null
var classes: Array = []
var species_table = null
var stats := {}
var bag := {}
var input_enabled := false
var menu := "title"
var beast_script: Resource           # read behind the curtain, for the first creature to appear without a hitch
var anew := false                      # title: "new game" was asked once, a second time confirms it
var cinematic := true
var prompt := ""
var prompt_action := ""
var quest := {}
var hunting := false
var hunt_time := 0.0
var faints := 0
var spotted := false
var results := {}
var loot := {}
var reading := {}
var harvested: Array = []
var busy_left := 0.0
var busy_done := Callable()
var end_timer := -1.0
var title_time := 0.0
var hitstop_until := 0
var fade_target := 0.0
var pending: Array = []
var fallback_cam := false
var tune := Tune.new()
var look := Vector2(0.0, -0.1)
var auto := {}
var music_mood := ""


func _ready() -> void:
	get_window().title = "les friches TESST"
	process_mode = Node.PROCESS_MODE_ALWAYS
	set_process(false)
	set_process_unhandled_input(false)
	read_args()
	var curtain := loading_screen()
	# Two frames so that the curtain is on screen before the valley is built.
	await get_tree().process_frame
	await get_tree().process_frame
	if auto.has("shot") or get_tree().get_script() != null:
		progress.path = "user://friches_essai.cfg"     # pictures and check scripts never touch the player's own save
		DirAccess.remove_absolute(progress.path)
	progress.load_save()
	var played: bool = get_tree().get_script() == null and not auto.has("shot") or auto.has("tune")
	if played and not progress.tuned:
		progress.quality = Tune.guess()
	bag = progress.bag
	stats = progress.stats()
	if ResourceLoader.exists(BEAST_PATH):
		beast_script = load(BEAST_PATH)
	if ResourceLoader.exists(SPECIES_PATH):
		species_table = load(SPECIES_PATH).SPECIES
	if ResourceLoader.exists(CLASSES_PATH):
		classes = load(CLASSES_PATH).CLASSES
	if auto.has("class"):
		progress.class_index = int(auto["class"])
	progress.class_index = clampi(progress.class_index, 0, maxi(classes.size() - 1, 0))
	world.process_mode = Node.PROCESS_MODE_PAUSABLE
	await first_launch(curtain.get_child(0).get_child(1))
	add_child(world)
	await world.build(int(get_tree().get_meta("quality", progress.quality)))
	Tune.sharpen(get_viewport(), progress.sharp)
	journey.setup(self)
	add_child(bells)
	bells.setup(self)
	guide.setup(self)
	if auto.has("known"):                # everything discovered, for captures of the map
		journey.reveal(Vector2.ZERO, 3000.0)
		progress.regions_found = journey.atlas.plan.regions.map(func(r): return r.key)
		progress.places_found = journey.atlas.places.keys()
	if auto.has("rich"):                 # plenty of everything, for captures of the forge
		for id in progress.LABELS:
			progress.add(id, 5)
		progress.shards += 2400
	if auto.has("won"):                  # every hunt won once, for captures of the board
		for q in progress.QUESTS:
			progress.cleared[q.id] = 1
	if "hour" in world.light:
		world.light.set_hour(float(auto.get("hour", progress.hour)))
		if auto.has("weather"):
			world.light.set_weather(String(auto["weather"]), true)
		world.light.bolt = thunder
	audio = module(AUDIO_PATH)
	if audio:
		add_child(audio)
		audio.setup(self)
		if audio.has_method("set_volume"):
			audio.set_volume(progress.volume)
	player = module(PLAYER_PATH)
	if player:
		player.process_mode = Node.PROCESS_MODE_PAUSABLE
		add_child(player)
		player.setup(self)
		player.fainted.connect(_on_fainted)
		if "sensitivity" in player:
			player.sensitivity = progress.sensitivity
		if "tiers" in player:
			player.tiers = progress.arms          # one and the same: the forge writes, the weapon reads
		if player.has_method("set_class") and not classes.is_empty():
			player.set_class(progress.class_index)
		if "camera" in player and player.camera:
			cam = player.camera
		respawn_player()
	if cam == null:
		fallback_cam = true
		cam = Camera3D.new()
		cam.fov = 75
		cam.near = 0.05
		cam.far = 3000
		add_child(cam)
		cam.position = camp_point("spawn") + Vector3(0, 1.7, 0)
	add_child(fauna)
	fauna.setup(self)
	add_child(plus)
	plus.setup(self)
	title_cam.fov = 62
	title_cam.near = 0.05
	title_cam.far = 3000
	add_child(title_cam)
	var layer := CanvasLayer.new()
	layer.process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(layer)
	layer.add_child(hud)
	hud.setup(self)
	enter_title()
	if auto.has("play") or auto.has("quest") or auto.has("menu"):
		start_game()
		if auto.has("go"):
			await journey.place_player(journey.arrival(String(auto["go"])))
		if auto.has("at") and player:
			var n: PackedStringArray = String(auto["at"]).split(",")
			if world.has_method("prepare"):
				await world.prepare(ground(Vector2(float(n[0]), float(n[1]))))
			player.spawn_at(ground(Vector2(float(n[0]), float(n[1]))), deg_to_rad(float(n[2])))
			if n.size() > 3 and "pitch" in player:
				player.pitch = deg_to_rad(float(n[3]))
		if auto.has("quest"):
			for q in progress.QUESTS:
				if q.id == auto["quest"]:
					start_quest(q)
			if auto.has("near") and player and target:      # face the beast, that many metres away
				var away := float(auto["near"])
				for k in 16:
					var dir := Vector3.FORWARD.rotated(Vector3.UP, TAU * k / 16.0)
					var spot := ground(Vector2(target.global_position.x + dir.x * away, target.global_position.z + dir.z * away))
					var ray := PhysicsRayQueryParameters3D.create(spot + Vector3.UP * 1.7, target.global_position + Vector3.UP * 2.0)
					if get_world_3d().direct_space_state.intersect_ray(ray).is_empty():
						player.spawn_at(spot, atan2(dir.x, dir.z))
						break
					elif k == 0:
						player.spawn_at(spot, atan2(dir.x, dir.z))
		if auto.has("talk"):
			later(1.0, meet.bind(String(auto["talk"])))
		if auto.has("vespers"):
			later(1.0, func(): vespers(here()))
		if auto.has("menu"):             # once the weapon has found its place in the hands
			later(1.2, func():
				open_menu(String(auto["menu"]))
				hud.page = int(auto.get("page", 0)))
	if auto.has("bare"):                 # the world alone, for pictures
		hud.modulate.a = 0.0
		if player:
			player.vm.hide()
			player.show_reticle = false
	if auto.has("shot"):
		later(float(auto.get("after", 6.0)), take_shot)
	set_process(true)
	set_process_unhandled_input(true)
	var tween := create_tween()
	tween.tween_interval(0.4)
	tween.tween_property(curtain.get_child(0), "modulate:a", 0.0, 0.9)
	tween.tween_callback(curtain.queue_free)
	if played:
		tune.game = self
		add_child(tune)
		if not progress.tuned:
			tune.measure()


## Instance of an optional module, or null (with an error) when it is missing or broken.
func module(path: String):
	if not ResourceLoader.exists(path):
		push_error("Module absent : " + path)
		return null
	var script: GDScript = load(path)
	if script == null or not script.can_instantiate():
		push_error("Module inutilisable : " + path)
		return null
	return script.new()


func loading_screen() -> CanvasLayer:
	var layer := CanvasLayer.new()
	layer.layer = 50
	var back := ColorRect.new()
	back.color = Color("10150f")
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	var serif := SystemFont.new()
	serif.font_names = PackedStringArray(["Georgia", "Times New Roman"])
	for line in [["Les Friches", 64, -40.0, Color("f3ead2")], ["La forêt reprend la ville…", 18, 50.0, Color("9aa088")]]:
		var label := Label.new()
		label.text = line[0]
		label.add_theme_font_override("font", serif)
		label.add_theme_font_size_override("font_size", line[1])
		label.add_theme_color_override("font_color", line[3])
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		label.set_anchors_preset(Control.PRESET_FULL_RECT)
		label.offset_top = line[2]
		label.offset_bottom = line[2]
		back.add_child(label)
	layer.add_child(back)
	add_child(layer)
	return layer


## The very first time, some pictures are squeezed for the graphics card and kept (pix.gd).
func first_launch(line: Label) -> void:
	var list: Array = Pix.missing()
	if list.is_empty():
		return
	var before := line.text
	var task := WorkerThreadPool.add_group_task(func(i: int) -> void: Pix.read(list[i]), list.size(), -1, false, "pictures")
	while not WorkerThreadPool.is_group_task_completed(task):
		line.text = "Premier lancement : préparation des images, une seule fois… %d %%" % (100 * WorkerThreadPool.get_group_processed_element_count(task) / list.size())
		await get_tree().process_frame
	WorkerThreadPool.wait_for_group_task_completion(task)
	line.text = before


func read_args() -> void:
	for a in OS.get_cmdline_user_args():
		var kv: PackedStringArray = a.split("=", true, 1)
		auto[kv[0]] = kv[1] if kv.size() > 1 else true


func take_shot() -> void:
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	var path := String(auto["shot"])
	if path.get_extension().to_lower() == "png":
		img.save_png(path)
	else:
		img.save_jpg(path, 0.9)
	print("shot ", path)
	get_tree().quit()


# ---------------------------------------------------------------- game API (CONTRAT.md)

func notify(text: String, tone := "info") -> void:
	hud.notify(text, tone)


func damage_number(at: Vector3, amount: int, weak: bool) -> void:
	hud.damage_number(at, amount, weak)


func shake(strength: float) -> void:
	if player and player.has_method("add_trauma"):
		player.add_trauma(strength)


func hitstop(seconds: float) -> void:
	if seconds <= 0.0 or get_tree().paused:
		return
	Engine.time_scale = 0.05
	hitstop_until = maxi(hitstop_until, Time.get_ticks_msec() + int(minf(seconds, 0.09) * 1000.0))


func sfx(name: String, at := Vector3.INF, volume_db := 0.0) -> void:
	if audio:
		audio.play(name, at, volume_db)


func camp_point(key: String) -> Vector3:
	if "camp_points" in world and world.camp_points.has(key) and world.camp_points[key] is Vector3:
		return world.camp_points[key]
	var c: Vector2 = world.terrain.CAMP
	return Vector3(c.x, world.terrain.height(c.x, c.y), c.y)


func has_camp_point(key: String) -> bool:
	return "camp_points" in world and world.camp_points.has(key) and world.camp_points[key] is Vector3


## Nearest beast hitbox crossed by the segment from → to.
func ray_beasts(from: Vector3, to: Vector3) -> Dictionary:
	var best := {}
	var dir := to - from
	var length := dir.length()
	if length < 0.001:
		return best
	dir /= length
	for b in beasts:
		if not is_instance_valid(b) or b.state == "dead":
			continue
		for h in b.hitboxes():
			var oc: Vector3 = from - h.center
			var bq := oc.dot(dir)
			var c: float = oc.length_squared() - h.radius * h.radius
			var disc := bq * bq - c
			if disc < 0.0:
				continue
			var t := -bq - sqrt(disc)
			if t < 0.0:
				t = 0.0 if c < 0.0 else -1.0
			if t >= 0.0 and t <= length and (best.is_empty() or t < best.distance):
				best = {"beast": b, "part": h.part, "point": from + dir * t, "distance": t}
	return best


## One entry per beast with a hitbox inside the sphere: its closest part.
func beasts_near(center: Vector3, radius: float) -> Array:
	var out := []
	for b in beasts:
		if not is_instance_valid(b) or b.state == "dead":
			continue
		var pick := {}
		var best := INF
		for h in b.hitboxes():
			var d: float = center.distance_to(h.center) - h.radius
			if d < radius and d < best:
				best = d
				pick = {"beast": b, "part": h.part, "point": h.center + (center - h.center).normalized() * h.radius}
		if not pick.is_empty():
			out.append(pick)
	return out


func consume(item_id: String) -> bool:
	if int(bag.get(item_id, 0)) <= 0:
		return false
	bag[item_id] = int(bag[item_id]) - 1
	return true


# ---------------------------------------------------------------- lookups

func species_data(id: int) -> Dictionary:
	if species_table is Dictionary and species_table.has(id):
		return species_table[id]
	if species_table is Array:
		for e in species_table:
			if e is Dictionary and int(e.get("id", -1)) == id:
				return e
		if id >= 0 and id < species_table.size() and species_table[id] is Dictionary:
			return species_table[id]
	return FALLBACK_SPECIES.get(id, {"id": id, "name": "?", "title": "", "zone": "plaza"})


func species_name(id: int) -> String:
	return String(species_data(id).get("name", "?"))


func small_species() -> Array:
	var ids := []
	var entries: Array = []
	if species_table is Dictionary:
		entries = species_table.values()
	elif species_table is Array:
		entries = species_table
	for e in entries:
		if e is Dictionary and e.get("small", false):
			ids.append(int(e.get("id", -1)))
	return ids


## The species entry of a beast, whether beast.species holds the entry or the id.
func beast_species(b) -> Dictionary:
	var s = b.species
	if s is Dictionary:
		return s
	return species_data(int(s))


func is_small(b) -> bool:
	return bool(beast_species(b).get("small", false))


func zone_label(key: String) -> String:
	return journey.label(key)


func zone_center(key: String) -> Vector3:
	return journey.centre(key)


## Nearest place around `from` where a body of that radius stands clear of walls and trunks.
func open_spot(from: Vector3, room: float, reach := 24.0) -> Vector3:
	var ball := SphereShape3D.new()
	ball.radius = room
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = ball
	var space := get_world_3d().direct_space_state
	var ring := 0.0
	while ring <= reach:
		var steps := 1 if ring == 0.0 else 10
		for k in steps:
			var at := ground(Vector2(from.x, from.z) + Vector2.from_angle(TAU * k / steps + ring) * ring)
			q.transform = Transform3D(Basis(), at + Vector3.UP * (room + 0.7))
			if space.intersect_shape(q, 1).is_empty():
				return at
		ring += 3.0
	return from


func zone_name(p: Vector3) -> String:
	return journey.name_at(p)


func ground(p: Vector2) -> Vector3:
	return Vector3(p.x, world.terrain.height(p.x, p.y), p.y)


func here() -> Vector3:
	return player.global_position if player else cam.global_position


func class_data() -> Dictionary:
	if classes.is_empty():
		return {}
	return classes[clampi(progress.class_index, 0, classes.size() - 1)]


# ---------------------------------------------------------------- flow

func enter_title() -> void:
	menu = "title"
	cinematic = true
	input_enabled = false
	title_cam.current = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	music("explore")


func start_game() -> void:
	menu = ""
	cinematic = false
	cam.current = true
	respawn_player()
	sfx("ui_select")
	set_playing(true)
	music("camp")
	if not progress.seen_intro and not auto.has("at") and not auto.has("go"):
		hud.show_banner("Le Refuge", "Un village tient encore, au bord du canal. On y cherche des chasseurs.", "warn")
		progress.seen_intro = true
		progress.save()
	else:
		notify("Bon retour au Refuge", "info")


func set_playing(on: bool) -> void:
	input_enabled = on
	capture_mouse(on)


## Automated captures (shot=...) never grab the mouse.
func capture_mouse(on: bool) -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if on and not auto.has("shot") else Input.MOUSE_MODE_VISIBLE


func open_menu(name: String) -> void:
	menu = name
	guide.opened[name] = true
	hud.index = 0
	hud.page = 0
	hud.confirm = false
	hud.scroll = 0
	if name == "rack":
		hud.index = progress.class_index
	input_enabled = false
	if player and player.get("reticle"):
		player.reticle.hide()          # the paused tree no longer refreshes it
	get_tree().paused = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	sfx("ui_select")


func close_menu() -> void:
	menu = ""
	hud.confirm = false
	reading = {}
	talking = {}
	get_tree().paused = false
	set_playing(true)
	sfx("ui_back")


func respawn_player() -> void:
	if player == null:
		return
	var yaw := float(world.camp_points.get("spawn_yaw", 0.0)) if "camp_points" in world else 0.0
	player.spawn_at(camp_point("spawn"), yaw)
	player.refill()


func music(mood: String) -> void:
	if mood == music_mood:
		return
	music_mood = mood
	if audio and audio.has_method("music"):
		audio.music(mood)


func spawn_beast(species_id: int, at: Vector3):
	var b = module(BEAST_PATH)
	if b == null:
		return null
	b.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(b)
	b.setup(self, species_id, at)
	beasts.append(b)
	b.died.connect(_on_beast_died.bind(b))
	if b.has_signal("part_broken"):
		b.part_broken.connect(func(label: String):
			if b == target:
				notify("Partie brisée : " + label, "good"))
	if b.has_signal("enraged_changed"):
		b.enraged_changed.connect(func(on: bool):
			if on and b == target:
				notify(species_name(species_id) + " entre en rage !", "danger"))
	return b


func start_quest(q: Dictionary) -> void:
	clear_target()
	quest = q.duplicate()
	hunting = true
	hunt_time = 0.0
	faints = 0
	spotted = false
	loot = {}
	end_timer = -1.0
	var sp := species_data(int(q.species))
	var zone: String = q.get("zone", sp.get("zone", "plaza"))
	journey.roam()                     # the usual master of the place makes room
	target = spawn_beast(int(q.species), open_spot(zone_center(zone), 3.0))
	if q.has("hour"):
		world.light.set_hour(float(q.hour))
	if q.has("weather"):
		world.light.set_weather(String(q.weather))
	if menu != "":
		close_menu()
	var land: String = journey.region_label(zone)
	hud.show_banner("Chasse acceptée", "%s · %s%s" % [q.title, zone_label(zone), ", " + land if land != "" else ""], "warn")
	sfx("quest_start")
	music("explore")


func clear_target() -> void:
	if target and is_instance_valid(target):
		beasts.erase(target)
		target.queue_free()
	target = null


func finish_hunt(won: bool, reason := "") -> void:
	if quest.is_empty():
		return
	results = {"won": won, "title": quest.title, "time": hunt_time, "reward": int(quest.reward) if won else 0, "reason": reason, "species": int(quest.species)}
	if won:
		progress.shards += int(quest.reward)
		progress.cleared[quest.id] = int(progress.cleared.get(quest.id, 0)) + 1
		progress.day += 1
		var sp := species_data(int(quest.species))
		var mats: Array = sp.get("materials", [])
		if not mats.is_empty():
			give(String(mats[0].id), int(quest.get("loot", 1)))
		if target and is_instance_valid(target) and target.has_method("parts_status"):
			var breaks: Dictionary = sp.get("breaks", {})
			for part in target.parts_status():
				if part.broken and breaks.has(part.name):
					give(String(breaks[part.name]))
	results.loot = loot.duplicate()
	progress.save()
	hunting = false
	end_timer = -1.0
	sfx("quest_clear" if won else "quest_fail")
	music("victory" if won else "camp")
	open_menu("results")


func give(id: String, amount := 1) -> void:
	progress.add(id, amount)
	loot[id] = int(loot.get(id, 0)) + amount


func accept_results() -> void:
	clear_target()
	quest = {}
	results = {}
	faints = 0
	menu = ""
	get_tree().paused = false
	fade_target = 1.0
	input_enabled = false
	regrow_all()
	await journey.travel("refuge", false)
	if player:
		player.refill()
	music("camp")
	notify("De retour au Refuge", "info")


func later(seconds: float, action: Callable) -> void:
	pending.append([seconds, action])


func regrow_all() -> void:
	if world.has_method("regrow"):
		for i in harvested:
			world.regrow(i)
	harvested.clear()


func _on_beast_died(b) -> void:
	var kind := str(int(beast_species(b).get("id", -1)))
	progress.slain[kind] = int(progress.slain.get(kind, 0)) + 1
	if is_small(b):
		later(0.35, func():
			if not is_instance_valid(b):
				return
			var got := {}
			for c in b.carve_points():
				for n in int(c.left):
					for id in b.carve(c.id):
						progress.add(id)
						if hunting:
							loot[id] = int(loot.get(id, 0)) + 1
						got[id] = int(got.get(id, 0)) + 1
			for id in got:
				notify("+ %s ×%d" % [progress.label(id), got[id]], "good")
			progress.save())
		later(6.0, func():
			if is_instance_valid(b):
				beasts.erase(b)
				b.queue_free())
		return
	if b == target:
		spotted = true
		end_timer = 90.0
		hud.show_banner("Chasse réussie !", "Dépecez la bête avant de rentrer · 90 s", "good")
		music("victory")
	else:
		# A master of the land met on the way: no reward but its trophies.
		hud.show_banner(species_name(int(kind)), "Vaincu · dépecez la bête", "good")
		later(120.0, func():
			if is_instance_valid(b):
				beasts.erase(b)
				b.queue_free())


func _on_fainted() -> void:
	if hunting:
		faints += 1
	sfx("faint")
	input_enabled = false
	busy_left = 0.0
	fade_target = 1.0
	later(1.8, func():
		if hunting and faints >= 3:
			fade_target = 0.0
			finish_hunt(false, "Trois évanouissements")
			return
		var refuge: String = journey.shelter(here())
		await journey.travel(refuge, false)
		player.refill()
		var where: String = journey.label(refuge)
		if hunting:
			notify("Évanoui·e (%d/3) · ramené·e à l’abri : %s" % [faints, where], "danger")
		else:
			notify("Ramené·e à l’abri : " + where, "danger"))


# ---------------------------------------------------------------- frame

func _process(delta: float) -> void:
	var real := delta if get_tree().paused else delta / maxf(Engine.time_scale, 0.001)
	if hitstop_until > 0 and Time.get_ticks_msec() >= hitstop_until:
		Engine.time_scale = 1.0
		hitstop_until = 0
	hud.fade = move_toward(hud.fade, fade_target, real * 1.8)
	for i in range(pending.size() - 1, -1, -1):
		pending[i][0] -= real
		if pending[i][0] <= 0.0:
			var action: Callable = pending[i][1]
			pending.remove_at(i)
			action.call()
	plus.always(real)
	var view: Camera3D = title_cam if menu in ["title", "heroes"] else (plus.view if plus.view else cam)
	if world.has_method("update_fx"):
		world.update_fx(view, real)
	if audio and audio.has_method("update"):
		audio.update(view.global_position if menu in ["title", "heroes"] else here(), real)
	if menu in ["title", "heroes"]:
		title_time += real
		title_shot()
		return
	if menu == "board":                  # the hunt being read is the one that may start: its prey gets ready
		var offers: Array = progress.board()
		journey.Model.warm(species_data(int(offers[clampi(hud.index, 0, offers.size() - 1)].species)).get("key", ""))
	if get_tree().paused:
		return
	if fallback_cam:
		fly(real)
	journey.update(delta)
	bells.update(delta)
	guide.update(delta)
	fauna.update(delta)
	plus.update(delta)
	digest(delta)
	if menu == "talk" and not talking.is_empty():
		face_speaker(delta)
		if here().distance_to(talking.who.at) > 7.0:
			close_menu()
	if busy_left > 0.0:
		busy_left -= delta
		if busy_left <= 0.0 and busy_done.is_valid():
			var done := busy_done
			busy_done = Callable()
			done.call()
	if hunting:
		hunt_time += delta
		track_target()
		if hunt_time > float(quest.limit) and (target == null or target.state != "dead"):
			finish_hunt(false, "Temps écoulé")
	else:
		var near_camp: bool = journey.home_at(here()) != ""
		var danger := false
		for b in beasts:
			if is_instance_valid(b) and b.state in COMBAT_STATES and here().distance_to(b.global_position) < 40.0:
				danger = true
		music("combat" if danger else ("camp" if near_camp else "explore"))
	if end_timer > 0.0:
		end_timer -= delta
		var left := 0
		if target and is_instance_valid(target):
			for c in target.carve_points():
				left += int(c.left)
		if end_timer <= 0.0 or (left == 0 and busy_left <= 0.0):
			end_timer = -1.0
			later(1.4, func(): finish_hunt(true))
	discover_vistas()
	update_prompt()


## The view behind the title: the village seen from the canal, else the great tree of the square.
func title_shot() -> void:
	var t := title_time
	var site = world.sites.find("refuge") if "sites" in world else null
	if site and "title_view" in site and not site.title_view.is_empty() and site.built:
		var eye: Vector3 = site.title_view.eye
		var aim: Vector3 = site.title_view.target
		title_cam.global_position = eye + Vector3(sin(t * 0.09) * 1.6, sin(t * 0.13) * 0.35, cos(t * 0.07) * 0.8)
		title_cam.look_at(aim + Vector3(sin(t * 0.05) * 2.0, 0.0, 0.0))
		return
	var a := t * 0.035 + 0.6
	var center := ground(Vector2(world.terrain.PLAZA))
	title_cam.global_position = center + Vector3(cos(a) * 32.0, 3.4 + 0.8 * sin(t * 0.13), sin(a) * 32.0)
	title_cam.look_at(center + Vector3(0, 9.5, 0))


## The great bell rings, and every quarter answers (vespers.gd). Called by the place where it lies.
func vespers(at: Vector3) -> void:
	bells.ring(at)


## A hot spring: a little time goes by, every wound closes. Called by the places that have one.
func bathe(text := "L’eau chaude efface la route : santé restaurée") -> void:
	if hunting:
		notify("Pas pendant une chasse", "warn")
		return
	input_enabled = false
	fade_target = 1.0
	later(1.0, func():
		world.light.set_hour(world.light.hour + 0.75)
		player.refill()
		progress.save()
		sfx("rest")
		fade_target = 0.0
		set_playing(true)
		notify(text, "good"))


## The last meal wears off; the hour is kept for the save.
func digest(delta: float) -> void:
	if "hour" in world.light:
		if world.light.hour < progress.hour - 12.0:
			progress.day += 1
		progress.hour = world.light.hour
	if progress.meal_left > 0.0:
		progress.meal_left -= delta
		if progress.meal_left <= 0.0:
			progress.meal_left = 0.0
			stats = progress.stats()
			notify("L’effet du repas s’estompe", "info")


func thunder(delay: float) -> void:
	later(delay, func(): sfx("thunder", Vector3.INF, -2.0 - delay * 2.0))


func track_target() -> void:
	if target == null or not is_instance_valid(target) or player == null:
		return
	var d: float = here().distance_to(target.global_position)
	if not spotted and (target.state in COMBAT_STATES or d < 42.0):
		spotted = true
		notify(species_name(int(quest.species)) + " repéré !", "danger")
	if target.state != "dead":
		var near_camp: bool = journey.home_at(here()) != ""
		music("combat" if target.state in COMBAT_STATES and d < 80.0 else ("camp" if near_camp else "explore"))


func discover_vistas() -> void:
	if not "vistas" in world:
		return
	for v in world.vistas:
		var key := String(v.name)
		if key in progress.vistas_found:
			continue
		if here().distance_to(v.at) < VISTA_RADIUS:
			progress.vistas_found.append(key)
			progress.shards += 30
			progress.save()
			journey.reveal(Vector2(v.at.x, v.at.z), journey.LOOKOUT)
			hud.show_banner("Point de vue", "%s · +30 éclats · la carte s’étend" % key, "warn")
			sfx("vista")


## Picks the interaction under the player's gaze: carving, gathering, relics, camp spots.
func update_prompt() -> void:
	prompt = ""
	prompt_action = ""
	if player == null or menu != "" or not input_enabled or busy_left > 0.0:
		return
	if "busy" in player and player.busy:
		return
	var feet := here()
	var eye := cam.global_position
	var fwd := -cam.global_basis.z
	var best := INF
	var candidates := []
	for bi in beasts.size():
		var b = beasts[bi]
		if is_instance_valid(b) and b.state == "dead" and not is_small(b):
			for c in b.carve_points():
				if int(c.left) > 0:
					candidates.append([c.at, 3.4, -0.4, "Dépecer (%d)" % int(c.left), "carve:%d:%s" % [bi, c.id]])
	if "gather_nodes" in world:
		for i in world.gather_nodes.size():
			var g: Dictionary = world.gather_nodes[i]
			if feet.distance_squared_to(g.at) < 7.0 and g.get("ready", true):
				candidates.append([g.at, 2.6, 0.35, "Récolter · " + progress.label(String(g.item)), "gather:%d" % i])
	if "relics" in world:
		for i in world.relics.size():
			var r: Dictionary = world.relics[i]
			if feet.distance_squared_to(r.at) > 7.0:
				continue
			var read: bool = String(r.id) in progress.relics_found
			candidates.append([r.at, 2.6, 0.3, ("Relire · " if read else "Lire · ") + String(r.title), "relic:%d" % i])
	if "sites" in world:
		for s in world.sites.list:
			if s.built and not s.acts.is_empty():
				for i in s.acts.size():
					candidates.append([s.acts[i].at, float(s.acts[i].get("reach", 2.8)), 0.1, String(s.acts[i].text), "act:%s:%d" % [s.key, i]])
	for s in journey.services(feet):
		var known: Array = SERVICES[s.key]
		candidates.append([s.at, known[1], -0.3, known[0], "%s@%s" % [s.key, s.home]])
	for who in people():
		if who.at.distance_to(feet) < 3.2:
			var mark := ""
			var e := errand_for(who.key)
			if not e.is_empty() and errand_state(e) == "ready":
				mark = " · rapporter"
			candidates.append([who.at + Vector3.UP * 0.9, 3.0, 0.35, "Parler à %s, %s%s" % [who.name, String(who.role).to_lower(), mark], "talk:" + who.key])
	plus.prompts(candidates)
	for c in candidates:
		var at: Vector3 = c[0]
		var d := feet.distance_to(at)
		if d > c[1]:
			continue
		var facing := fwd.dot((at - eye).normalized())
		if facing < c[2]:
			continue
		var score := d - 2.0 * facing
		if score < best:
			best = score
			prompt = c[3]
			prompt_action = c[4]


func interact() -> void:
	var action := prompt_action
	if action == "":
		return
	if "@" in action:
		var home := action.get_slice("@", 1)
		action = action.get_slice("@", 0)
		if action == "chest":
			progress.resupply()
		if action == "maps":
			# The table shows the surroundings of its outpost.
			if journey.ready() and journey.atlas.places.has(home):
				journey.reveal(journey.atlas.places[home].at, journey.SURVEY)
			action = "map"
		if action == "tent":
			action = "rest"
		open_menu(action)
		return
	var parts := action.split(":")
	match parts[0]:
		"plus":
			plus.accept(int(parts[1]))
		"act":
			var site = world.sites.find(parts[1])
			if site and int(parts[2]) < site.acts.size():
				site.acts[int(parts[2])].do.call(self)
		"talk":
			talk(parts[1])
		"carve":
			var b = beasts[int(parts[1])] if int(parts[1]) < beasts.size() else null
			if b == null or not is_instance_valid(b):
				return
			var id := parts[2]
			begin_busy("carve", 1.1, func():
				if not is_instance_valid(b):
					return
				for item in b.carve(id):
					give(item)
					var rare: bool = item in progress.RARE
					notify(("Rare ! " if rare else "+ ") + progress.label(item), "warn" if rare else "good")
				sfx("carve")
				progress.save())
		"gather":
			var i := int(parts[1])
			var node: Dictionary = world.gather_nodes[i]
			begin_busy("gather", 0.7, func():
				world.harvest(i)
				var amount := 1 + int(randf() < 0.45)
				var item := String(node.item)
				progress.add(item, amount)
				if hunting:
					loot[item] = int(loot.get(item, 0)) + amount
				harvested.append(i)
				sfx("gather", node.at)
				notify("+ %s ×%d" % [progress.label(item), amount], "good")
				progress.save())
		"relic":
			var relic: Dictionary = world.relics[int(parts[1])]
			reading = relic
			if not (String(relic.id) in progress.relics_found):
				progress.relics_found.append(String(relic.id))
				progress.shards += 40
				progress.save()
				notify("Fragment de récit trouvé · +40 éclats", "warn")
			sfx("relic")
			open_menu("relic")
			reading = relic


# ---------------------------------------------------------------- inhabitants

func people() -> Array:
	var site = world.sites.find("refuge") if "sites" in world else null
	return site.people if site and "people" in site and site.built else []


## All the requests of the village, the later chapters of plus/suites.gd included.
func errands() -> Array:
	var more = plus.find("suites")
	return Village.ERRANDS + more.chapters() if more else Village.ERRANDS


## What someone asks for now: their first request, then the chapters that follow.
func errand_for(who: String) -> Dictionary:
	var e := Village.errand_of(who)
	var more = plus.find("suites")
	if more and (e.is_empty() or errand_state(e) == "done"):
		var next: Dictionary = more.next_errand(who)
		return next if not next.is_empty() else e
	return e


## "new", "open", "ready" or "done".
func errand_state(e: Dictionary) -> String:
	var kept: Dictionary = progress.errands.get(e.id, {})
	if kept.get("state", "") == "done":
		return "done"
	var t := Village.tally(e, progress)
	if kept.is_empty():
		return "new"
	return "ready" if t[0] >= t[1] else "open"


func talk(key: String) -> void:
	for who in people():
		if who.key != key:
			continue
		var e := errand_for(key)
		var state := errand_state(e) if not e.is_empty() else "done"
		var count := int(progress.errands.get("said_" + key, 0))
		progress.errands["said_" + key] = count + 1
		talking = {"who": who, "errand": e, "state": state, "line": String(who.lines[count % who.lines.size()]), "step": "chat"}
		var more = plus.find("suites")
		if more and state != "ready":
			var fresh: String = more.remark(key)
			talking.line = fresh if fresh != "" else talking.line
		if state == "ready":
			pay_errand(e)
		menu = "talk"
		hud.index = 0
		hud.spoken = 0.0
		input_enabled = false
		if player and player.get("reticle"):
			player.reticle.hide()
		sfx("talk", who.at)
		return


## The eyes of the hunter settle on the owl who speaks.
func face_speaker(delta: float) -> void:
	if player == null or cam == null:
		return
	var to: Vector3 = talking.who.at + Vector3(0, 1.0, 0) - cam.global_position
	var k := 1.0 - exp(-delta * 5.0)
	player.yaw = lerp_angle(player.yaw, atan2(-to.x, -to.z), k)
	player.pitch = lerpf(player.pitch, atan2(to.y, Vector2(to.x, to.z).length()), k)


## Stand before someone and speak (for captures).
func meet(key: String) -> void:
	for who in people():
		if who.key == key:
			var front: Vector3 = who.node.global_basis.z if who.get("node") else Vector3.BACK
			player.spawn_at(who.at + front * 1.9 + Vector3(0, 0.2, 0), atan2(front.x, front.z))
	talk(key)


func pay_errand(e: Dictionary) -> void:
	for id in e.need.get("items", {}):
		progress.materials[id] = progress.owned(id) - int(e.need.items[id])
	progress.errands[e.id] = {"state": "done"}
	progress.shards += int(e.shards)
	if e.has("perk"):
		progress.perks.append(e.perk)
		stats = progress.stats()
	progress.save()
	talking.line = e.thanks
	talking.state = "paid"
	talking.step = "paid"
	sfx("quest_clear")
	notify("+%d éclats%s" % [e.shards, " · " + e.gain if e.has("gain") else ""], "good")


## Next page of the conversation: a remark, then what they need, then goodbye.
func talk_next() -> void:
	if talking.step == "chat" and talking.state in ["new", "open"]:
		talking.step = "ask"
		talking.line = talking.errand.ask if talking.state == "new" else Village.tally(talking.errand, progress)[2]
		hud.spoken = 0.0
		sfx("ui_move")
		return
	if talking.step == "ask" and talking.state == "new":
		var slain_from := 0
		if talking.errand.need.has("slain"):
			slain_from = int(progress.slain.get(talking.errand.need.slain.keys()[0], 0))
		progress.errands[talking.errand.id] = {"state": "open", "from": slain_from}
		progress.save()
		notify("Requête acceptée : " + talking.errand.title, "good")
		sfx("quest_start")
	close_menu()


func begin_busy(action: String, seconds: float, done: Callable) -> void:
	busy_left = seconds
	busy_done = done
	prompt = ""
	if player and player.has_method("play_action"):
		player.play_action(action, seconds)


func fly(delta: float) -> void:
	# Developer camera used only while player.gd is not available.
	var basis := Basis.from_euler(Vector3(look.y, look.x, 0))
	var move := Vector3(
		float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)), 0,
		float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_W)))
	var speed := 30.0 if Input.is_physical_key_pressed(KEY_SHIFT) else 9.0
	cam.global_position += basis * move.normalized() * speed * delta
	cam.global_basis = basis


# ---------------------------------------------------------------- input

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_F1:
				hud.show_help = not hud.show_help
				return
			KEY_F7:
				progress.quality = (progress.quality + 1) % 3
				world.apply_quality(progress.quality)
				progress.save()
				notify("Qualité graphique : " + Tune.NAMES[progress.quality], "info")
				return
			KEY_F11:
				var full := DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN
				DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED if full else DisplayServer.WINDOW_MODE_FULLSCREEN)
				return
	if menu != "":
		menu_input(event)
		return
	if plus.input(event):
		get_viewport().set_input_as_handled()
		return
	if fallback_cam and event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		look -= event.relative * 0.003
		look.y = clampf(look.y, -1.4, 1.4)
	if event is InputEventMouseButton and event.pressed and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED and input_enabled:
		capture_mouse(true)
	if event is InputEventKey and event.pressed and not event.echo:
		if event.physical_keycode == KEY_ESCAPE:
			open_menu("pause")
		elif event.physical_keycode in [KEY_TAB, KEY_M] and input_enabled:
			open_menu("map")
		elif event.physical_keycode == KEY_F and input_enabled and prompt != "":
			interact()


func menu_input(event: InputEvent) -> void:
	var move := 0
	var side := 0
	var accept := false
	var back := false
	if menu == "map" and hud.map_input(event):
		return
	if plus.of_menu() and plus.of_menu().menu_event(event):
		return
	if menu == "heroes" and event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var pos: Vector2 = hud.get_local_mouse_position()
		if hud.HERO_PLAY.has_point(pos):
			choose_hero()
		elif hud.HERO_BACK.has_point(pos):
			enter_title()
		else:
			var picked: int = hud.pick(pos)
			if picked >= 0 and picked < classes.size():
				hud.index = picked
				sfx("ui_move")
		return
	if event is InputEventMouseMotion:
		if menu == "heroes":
			return
		var i: int = hud.pick(hud.get_local_mouse_position())
		if i >= 0 and i < hud.TABS and i != hud.index:
			hud.index = i
			hud.confirm = false
		return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		var i: int = hud.pick(hud.get_local_mouse_position())
		if i >= hud.TABS:
			turn_page(i - hud.TABS)
		elif i >= 0:
			hud.index = i
			accept = true
		elif menu in ["title", "results", "relic", "talk", "vespers"]:
			accept = true
	if event is InputEventKey and event.pressed:
		match event.physical_keycode:
			KEY_UP, KEY_W:
				move = -1
			KEY_DOWN, KEY_S:
				move = 1
			KEY_LEFT, KEY_A:
				side = -1
			KEY_RIGHT, KEY_D:
				side = 1
			KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_F:
				accept = not event.echo
			KEY_ESCAPE, KEY_TAB:
				back = not event.echo
			KEY_M:
				back = not event.echo and menu == "map"
			KEY_Q, KEY_E:                          # A and E on a French keyboard, like the techniques
				if menu == "forge" and not event.echo:
					turn_page(1 - hud.page)
	if plus.of_menu():
		plus.of_menu().menu_input(move, side, accept, back, event)
		return
	match menu:
		"title":
			var again: bool = event is InputEventKey and event.pressed and not event.echo and event.physical_keycode == KEY_N and progress.seen_intro
			if again and anew:
				progress.start_over()
				get_tree().reload_current_scene()
			elif again:
				anew = true
			elif anew and (accept or back):
				anew = false
			elif accept:
				if classes.is_empty():
					start_game()
				else:
					hud.index = progress.class_index
					menu = "heroes"
					sfx("ui_select")
			elif back and event.physical_keycode == KEY_ESCAPE:
				get_tree().quit()
		"heroes":
			step_index(move * hud.rack_cols() + side, classes.size())
			if back:
				enter_title()
			elif accept:
				choose_hero()
		"board":
			step_index(move, progress.board().size())
			if back:
				close_menu()
			elif accept:
				board_accept()
		"forge":
			if hud.page == 1:
				step_index(move + side * 3, classes.size())
			else:
				step_index(move + side * 7, progress.TALISMANS.size())
			if back:
				close_menu()
			elif accept:
				forge_accept()
		"chest":
			step_index(move, progress.QUICK.size())
			if back:
				close_menu()
			elif accept:
				var item: String = progress.QUICK[clampi(hud.index, 0, progress.QUICK.size() - 1)]
				if progress.brew(item):
					sfx("forge")
					notify("Préparé : " + progress.CONSUMABLES[item].name, "good")
				else:
					sfx("ui_back")
		"rack":
			step_index(move * hud.rack_cols() + side, maxi(classes.size(), 1))
			if back:
				close_menu()
			elif accept and not classes.is_empty():
				progress.class_index = clampi(hud.index, 0, classes.size() - 1)
				progress.save()
				if player and player.has_method("set_class"):
					player.set_class(progress.class_index)
					player.refill()
				sfx("forge")
				notify("Classe : %s · %s" % [class_data().get("name", "?"), class_data().get("weapon", "")], "good")
				close_menu()
		"map":
			step_index(move, hud.outposts().size())
			if back:
				close_menu()
			elif accept:
				map_accept()
		"talk":
			if accept:
				if hud.spoken < String(talking.line).length():
					hud.spoken = 999.0         # first press: the whole sentence at once
				else:
					talk_next()
			elif back:
				close_menu()
		"rest":
			step_index(move, Village.HOURS.size())
			if back:
				close_menu()
			elif accept:
				rest(Village.HOURS[clampi(hud.index, 0, Village.HOURS.size() - 1)])
		"kitchen":
			step_index(move, dishes().size())
			if back:
				close_menu()
			elif accept:
				eat(dishes()[clampi(hud.index, 0, dishes().size() - 1)])
		"herbs":
			step_index(move, Village.TRADES.size())
			if back:
				close_menu()
			elif accept:
				var t: Dictionary = Village.TRADES[clampi(hud.index, 0, Village.TRADES.size() - 1)]
				if progress.shards >= int(t.price):
					progress.shards -= int(t.price)
					progress.add(t.item)
					progress.save()
					sfx("gather")
				else:
					sfx("ui_back")
		"library":
			step_index(move, hud.stories().size())
			if back:
				close_menu()
		"results":
			if accept:
				accept_results()
		"relic", "vespers":
			if accept or back:
				close_menu()
		"pause":
			step_index(move, hud.pause_rows().size())
			if back:
				close_menu()
			else:
				pause_action(accept, side)


func choose_hero() -> void:
	progress.class_index = hud.index
	if player and player.has_method("set_class"):
		player.set_class(progress.class_index)
	progress.save()
	start_game()


func step_index(step: int, count: int) -> void:
	if step == 0 or count <= 0:
		return
	hud.index = clampi(hud.index + step, 0, count - 1)
	hud.confirm = false
	sfx("ui_move")


func dishes() -> Array:
	return Village.DISHES.filter(func(d): return not d.has("perk") or d.perk in progress.perks)


func eat(d: Dictionary) -> void:
	if not progress.affordable(d.cost):
		sfx("ui_back")
		return
	progress.pay(d.cost)
	progress.meal = d.id
	progress.meal_left = float(d.minutes) * 60.0
	stats = progress.stats()
	if player:
		player.refill()
	progress.save()
	sfx("rest")
	notify("%s · %s" % [d.name, d.text], "good")
	close_menu()


func rest(choice: Dictionary) -> void:
	close_menu()
	input_enabled = false
	fade_target = 1.0
	later(0.9, func():
		if "hour" in world.light:
			if float(choice.hour) < world.light.hour:
				progress.day += 1
			world.light.set_hour(float(choice.hour))
			world.light.set_weather(world.light.pick_weather() if randf() < 0.5 else "clair", true)
			progress.hour = world.light.hour
		player.refill()
		regrow_all()
		progress.save()
		sfx("rest")
		fade_target = 0.0
		set_playing(true)
		notify("Repos : santé restaurée, cueillettes repoussées, partie sauvegardée", "good"))


func map_accept() -> void:
	var list: Array = hud.outposts()
	if list.is_empty():
		return
	var o: Dictionary = list[clampi(hud.index, 0, list.size() - 1)]
	var why: String = journey.can_travel()
	if not o.open or why != "" or o.here:
		sfx("ui_back")
		return
	sfx("ui_select")
	close_menu()
	journey.travel(o.key)


func board_accept() -> void:
	var offers: Array = progress.board()
	var q: Dictionary = offers[clampi(hud.index, 0, offers.size() - 1)]
	if not quest.is_empty():
		if quest.id == q.id:
			if hud.confirm:
				hud.confirm = false
				finish_hunt(false, "Chasse abandonnée")
			else:
				hud.confirm = true
		return
	if progress.unlocked(q):
		start_quest(q)
	else:
		sfx("ui_back")


func turn_page(n: int) -> void:
	if hud.page == n:
		return
	hud.page = n
	hud.index = progress.class_index if n == 1 and menu == "forge" else 0
	sfx("ui_move")


## A weapon is reworked with trophies: it changes its look and its strength for good.
func arm_accept() -> void:
	var c: Dictionary = classes[clampi(hud.index, 0, classes.size() - 1)]
	var u: Dictionary = progress.next_arm(c.key)
	if not progress.improve(c.key):
		sfx("ui_back")
		return
	notify("Arme refaite : " + String(u.name), "good")
	sfx("forge")
	if player and player.has_method("set_tier") and int(progress.class_index) == classes.find(c):
		player.set_tier(int(progress.arms[c.key]))


func forge_accept() -> void:
	if hud.page == 1:
		arm_accept()
		return
	var t: Dictionary = progress.TALISMANS[clampi(hud.index, 0, progress.TALISMANS.size() - 1)]
	if t.id in progress.owned_talismans:
		var was: bool = t.id in progress.equipped
		if progress.toggle_equip(t.id):
			notify(("Retiré : " if was else "Équipé : ") + t.name, "info" if was else "good")
			sfx("ui_select")
		else:
			notify("Trois talismans au plus · retirez-en un d’abord", "warn")
			sfx("ui_back")
	elif progress.forge(t.id):
		notify("Talisman forgé : " + t.name, "good")
		sfx("forge")
	else:
		sfx("ui_back")
	stats = progress.stats()
	if player:
		player.refill()


func pause_action(accept: bool, side: int) -> void:
	var rows: Array = hud.pause_rows()
	var key: String = rows[clampi(hud.index, 0, rows.size() - 1)][0]
	var step := side if side != 0 else (1 if accept else 0)
	if step == 0:
		return
	match key:
		"resume":
			if accept:
				close_menu()
			return
		"quality":
			progress.quality = posmod(progress.quality + step, 3)
			world.apply_quality(progress.quality)
		"sharp":
			progress.sharp = Tune.SHARP[posmod(Tune.SHARP.find(progress.sharp) + step, Tune.SHARP.size())]
			Tune.sharpen(get_viewport(), progress.sharp)
		"sens":
			progress.sensitivity = clampf(snappedf(progress.sensitivity + 0.1 * step, 0.1), 0.2, 3.0)
			if player and "sensitivity" in player:
				player.sensitivity = progress.sensitivity
		"volume":
			progress.volume = clampf(snappedf(progress.volume + 0.1 * step, 0.1), 0.0, 1.0)
			if audio and audio.has_method("set_volume"):
				audio.set_volume(progress.volume)
		"tips":
			progress.tips = not progress.tips
		"camp":
			if accept:
				close_menu()
				journey.travel("refuge")
			return
		"abandon":
			if accept:
				if hud.confirm:
					hud.confirm = false
					finish_hunt(false, "Chasse abandonnée")
				else:
					hud.confirm = true
			return
		"quit":
			if accept:
				progress.save()
				get_tree().quit()
			return
	progress.save()
	sfx("ui_move")
